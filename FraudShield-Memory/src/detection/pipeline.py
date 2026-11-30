"""Investigation pipeline: events -> agents -> rules -> decision -> explanation.

Write paths:
- persist=True stores decisions / evidence refs / graph edges / audit rows.
- Meko hypothesis writes happen only when persist=True AND record_meko=True AND memory_enabled.
- Analyst promotion (to collective memory) is NOT part of this pipeline; see src/api review endpoint.
"""
import hashlib
import json
from datetime import datetime

from src.agents import device_session, graph_correlation, historical_memory, identity, payment
from src.agents.explanation import ExplanationAgent
from src.common.config import settings
from src.database.db import connect, fetch_all, fetch_one, aud, insert
from src.detection.rules import evaluate_rules, score_from_hits, level_and_action, ENGINE_VERSION
from src.detection.types import Decision, RuleHit
from src.memory.meko_client import get_memory_client, MekoUnavailable

def _loads(v):
    return json.loads(v) if isinstance(v, str) else v

def load_case_bundle(conn, case_id):
    case = fetch_one(conn, "SELECT * FROM cases WHERE case_id = %s", (case_id,))
    if not case:
        raise KeyError(f"case not found: {case_id}")
    case = dict(case)
    events = fetch_all(conn, "SELECT * FROM events WHERE case_id = %s ORDER BY ts, event_id", (case_id,))
    for e in events:
        e["metadata"] = _loads(e.get("metadata") or "{}")
        e["amount_inr"] = float(e["amount_inr"]) if e["amount_inr"] is not None else None
    avg_bg = fetch_one(conn, "SELECT avg(amount_inr) AS a FROM events WHERE customer_id = %s AND case_id IS NULL", (case["customer_id"],))
    case["avg_txn_inr"] = float(avg_bg["a"]) if avg_bg and avg_bg["a"] is not None else 1200.0
    patterns = fetch_all(conn, "SELECT * FROM fraud_patterns WHERE status = 'confirmed'")
    for p in patterns:
        p["required_signals"] = list(p["required_signals"]); p["optional_signals"] = list(p["optional_signals"])
        p["sequence"] = _loads(p["sequence"]); p["provenance"] = _loads(p["provenance"])
    return case, events, patterns

def _run_agents(case, events, ctx):
    results = [identity.IdentityAgent().run(case, events, ctx),
               device_session.DeviceSessionAgent().run(case, events, ctx),
               payment.PaymentAgent().run(case, events, ctx),
               graph_correlation.GraphCorrelationAgent().run(case, events, ctx),
               historical_memory.HistoricalMemoryRetrievalAgent().run(case, events, ctx)]
    return results

def investigate(case_id, memory_enabled=True, persist=True, record_meko=True):
    conn = connect()
    try:
        case, events, patterns = load_case_bundle(conn, case_id)
        client = get_memory_client() if memory_enabled else None
        ctx = {"memory_enabled": memory_enabled, "meko": client, "patterns": patterns}
        agent_results = _run_agents(case, events, ctx)
        findings = [f for r in agent_results for f in r.findings]

        hist = agent_results[-1]
        memory_hits = [RuleHit(f"MEM_{f.meta['pattern_code']}", f.weight_hint,
                               f"Confirmed historical pattern {f.meta['pattern_code']} (ratio {f.meta['match_ratio']})",
                               f.evidence_event_ids)
                       for f in hist.findings if f.weight_hint]
        retrieved_memory_ids = getattr(hist, "retrieved_memory_ids", [])

        hits = evaluate_rules(events, memory_hits=memory_hits)
        score = score_from_hits(hits)
        level, action = level_and_action(score)
        evidence = list(dict.fromkeys(eid for h in hits for eid in h.evidence_event_ids))

        partial = {"risk_score": score, "risk_level": level, "recommended_action": action}
        explanation, expl_source = ExplanationAgent().run(case, events, partial, findings)

        dec = Decision(case_id=case_id, risk_score=round(score, 4), risk_level=level,
                       recommended_action=action,
                       rule_ids=[h.rule_id for h in hits],
                       evidence_event_ids=evidence,
                       retrieved_memory_ids=retrieved_memory_ids,
                       explanation=explanation, components=hits)
        dec_dict = dec.to_dict()
        dec_dict["explanation_source"] = expl_source
        dec_dict["memory_mode"] = (client.mode if client else "disabled")
        dec_dict["findings"] = [f.to_dict() for f in findings]

        if persist:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO decisions(case_id, risk_score, risk_level, recommended_action,
                        rule_ids, evidence_event_ids, retrieved_memory_ids, explanation, engine_version)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT (case_id) DO UPDATE SET
                        risk_score=EXCLUDED.risk_score, risk_level=EXCLUDED.risk_level,
                        recommended_action=EXCLUDED.recommended_action, rule_ids=EXCLUDED.rule_ids,
                        evidence_event_ids=EXCLUDED.evidence_event_ids,
                        retrieved_memory_ids=EXCLUDED.retrieved_memory_ids,
                        explanation=EXCLUDED.explanation, engine_version=EXCLUDED.engine_version,
                        created_at=now()
                    RETURNING decision_id
                """, (case_id, dec.risk_score, level, action, [h.rule_id for h in hits],
                       evidence, retrieved_memory_ids, explanation, ENGINE_VERSION))
                decision_id = cur.fetchone()[0]
                cur.execute("DELETE FROM evidence_refs WHERE decision_id = %s", (decision_id,))
                for h in hits:
                    for eid in h.evidence_event_ids:
                        cur.execute("INSERT INTO evidence_refs(decision_id, kind, ref, note) VALUES (%s,'event',%s,%s)",
                                    (decision_id, eid, h.rule_id))
                for mid in retrieved_memory_ids:
                    cur.execute("INSERT INTO evidence_refs(decision_id, kind, ref, note) VALUES (%s,'memory',%s,%s)",
                                (decision_id, mid, "retrieved_historical_pattern"))
                for h in hits:
                    cur.execute("INSERT INTO evidence_refs(decision_id, kind, ref, note) VALUES (%s,'rule',%s,%s)",
                                (decision_id, h.rule_id, h.note))
                # graph edges for visualization
                cur.execute("DELETE FROM graph_edges WHERE case_id = %s", (case_id,))
                ge = graph_correlation.GraphCorrelationAgent().edges(events)
                for src, st, dst, dt, rel in ge:
                    cur.execute("INSERT INTO graph_edges(case_id, src_id, src_type, dst_id, dst_type, rel) VALUES (%s,%s,%s,%s,%s,%s)",
                                (case_id, src, st, dst, dt, rel))
            aud(conn, "pipeline", "decision_recorded",
                {"case_id": case_id, "action": action, "score": dec.risk_score,
                 "memory_enabled": memory_enabled, "memory_mode": dec_dict["memory_mode"]})
            if record_meko and memory_enabled and client is not None:
                _write_hypotheses(conn, client, case_id, findings)
            conn.commit()
        return dec_dict
    finally:
        conn.close()

def _write_hypotheses(conn, client, case_id, findings):
    """Unverified, case-scoped memories in the risk-signals datapack. Deduped via memory_ingestion_log."""
    for f in findings:
        if f.confidence < 0.5:
            continue
        claim = f"[{case_id}] {f.agent}: {f.claim}"
        claim_hash = hashlib.sha256(claim.encode()).hexdigest()
        existing = fetch_one(conn, "SELECT 1 FROM memory_ingestion_log WHERE case_id=%s AND claim_hash=%s AND datapack='fs-risk-signals'",
                             (case_id, claim_hash))
        if existing:
            continue
        try:
            res = client.memory_add(
                text=claim + f" (confidence {f.confidence:.2f}; status hypothesis; NOT analyst-verified)",
                datapack_id=client.risk_datapack_id,
                agent_id=f"fraudshield:{f.agent}",
                metadata={"case_id": case_id, "agent": f.agent,
                          "evidence_event_ids": f.evidence_event_ids,
                          "confidence": f.confidence, "status": "hypothesis"})
            mid = None
            if isinstance(res, dict):
                mid = res.get("memory_id") or res.get("id")
                if not mid and isinstance(res.get("results"), list) and res["results"]:
                    mid = (res["results"][0] or {}).get("id") or (res["results"][0] or {}).get("memory_id")
        except MekoUnavailable as e:
            aud(conn, "pipeline", "meko_hypothesis_failed", {"case_id": case_id, "claim": claim, "error": str(e)})
            continue   # audit the failure; do NOT write a fake id into the log
        if mid:
            insert(conn, "INSERT INTO memory_ingestion_log(case_id, claim_hash, meko_memory_id, datapack) VALUES (%s,%s,%s,'fs-risk-signals') ON CONFLICT DO NOTHING",
                   (case_id, claim_hash, mid))

def decision_delay_prefixes(case_id, memory_enabled):
    """Re-run the decision on growing event prefixes (for the benchmark's detection-delay metric)."""
    conn = connect()
    try:
        case, events, patterns = load_case_bundle(conn, case_id)
    finally:
        conn.close()
    seq = []
    for i in range(1, len(events) + 1):
        prefix = events[:i]
        # lightweight in-memory evaluation (no persistence, no Meko writes)
        client = get_memory_client() if memory_enabled else None
        ctx = {"memory_enabled": memory_enabled, "meko": client, "patterns": patterns}
        res = _run_agents(case, prefix, ctx)
        hist = res[-1]
        mhits = [RuleHit(f"MEM_{f.meta['pattern_code']}", f.weight_hint, "prefix match",
                         f.evidence_event_ids) for f in hist.findings if f.weight_hint]
        hits = evaluate_rules(prefix, memory_hits=mhits)
        s = score_from_hits(hits)
        seq.append((i, len(prefix), s, level_and_action(s)[1]))
        if client is not None:
            client.close()
    return seq
