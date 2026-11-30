"""FraudShield Memory — FastAPI backend.

All endpoints read real data (PostgreSQL system of record + live Meko).
No endpoint fabricates metrics; /health reports actual reachability of both services.
"""
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from src.common.config import settings
from src.database import db
from src.detection import pipeline
from src.memory.meko_client import get_memory_client, MekoUnavailable, MekoError, MekoClient

app = FastAPI(title="FraudShield Memory API", version="0.1.0")

def _jsonify(row):
    out = {}
    for k, v in row.items():
        if isinstance(v, datetime):
            out[k] = v.isoformat()
        elif hasattr(v, "__float__") and type(v).__name__ == "Decimal":
            out[k] = float(v)
        else:
            out[k] = v
    return out

# ---------------- health & overview ----------------
@app.get("/health")
def health():
    db_ok, db_err = False, None
    try:
        with db.connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        db_ok = True
    except Exception as e:
        db_err = str(e)
    client = get_memory_client()
    try:
        meko = client.health()
    finally:
        client.close()
    return {"db": {"ok": db_ok, "engine": "postgresql/ysql-compatible", "error": db_err},
            "meko": meko, "mode": settings.meko_mode,
            "llm": ("configured" if settings.llm_api_key else "template (no LLM key set)"),
            "service": "fraudshield-api"}

@app.get("/metrics/overview")
def overview():
    with db.connect() as conn:
        cases = db.fetch_one(conn, "SELECT count(*) AS n, count(*) FILTER (WHERE is_attack) AS attacks FROM cases")
        events = db.fetch_one(conn, "SELECT count(*) AS n FROM events")
        decisions = db.fetch_one(conn, "SELECT count(*) AS n FROM decisions")
        reviews = db.fetch_one(conn, "SELECT count(*) AS n FROM analyst_reviews")
        memories = db.fetch_one(conn, "SELECT count(*) AS n, count(meko_memory_id) AS written FROM memory_ingestion_log")
        last_bench = db.fetch_one(conn, "SELECT max(created_at) AS last_run FROM benchmark_results")
    return {"cases_total": cases["n"], "attack_cases": cases["attacks"],
            "events_total": events["n"], "decisions_recorded": decisions["n"],
            "analyst_reviews": reviews["n"], "meko_hypotheses_written": memories["written"],
            "last_benchmark_run": last_bench["last_run"].isoformat() if last_bench and last_bench["last_run"] else None}

# ---------------- events & cases ----------------
@app.get("/events")
def events(case_id: str | None = None, limit: int = 200):
    with db.connect() as conn:
        if case_id:
            rows = db.fetch_all(conn, "SELECT * FROM events WHERE case_id = %s ORDER BY ts", (case_id,))
        else:
            rows = db.fetch_all(conn, "SELECT * FROM events ORDER BY ts DESC LIMIT %s", (min(limit, 1000),))
    return [_jsonify(r) for r in rows]

@app.get("/cases")
def cases(ground_truth: str | None = None):
    with db.connect() as conn:
        sql = """SELECT c.*, d.risk_score, d.risk_level, d.recommended_action
                  FROM cases c LEFT JOIN decisions d ON d.case_id = c.case_id"""
        params = ()
        if ground_truth:
            sql += " WHERE c.ground_truth = %s"; params = (ground_truth,)
        sql += " ORDER BY c.case_id"
        rows = db.fetch_all(conn, sql, params)
    return [_jsonify(r) for r in rows]

@app.get("/cases/{case_id}")
def case_detail(case_id: str):
    with db.connect() as conn:
        case = db.fetch_one(conn, "SELECT * FROM cases WHERE case_id = %s", (case_id,))
        if not case:
            raise HTTPException(404, f"case not found: {case_id}")
        evs = db.fetch_all(conn, "SELECT * FROM events WHERE case_id = %s ORDER BY ts", (case_id,))
        dec = db.fetch_one(conn, "SELECT * FROM decisions WHERE case_id = %s", (case_id,))
        refs = db.fetch_all(conn, "SELECT kind, ref, note FROM evidence_refs WHERE decision_id = (SELECT decision_id FROM decisions WHERE case_id = %s)", (case_id,)) if dec else []
        edges = db.fetch_all(conn, "SELECT src_type, src_id, dst_type, dst_id, rel FROM graph_edges WHERE case_id = %s", (case_id,))
        reviews = db.fetch_all(conn, "SELECT analyst, verdict, notes, created_at FROM analyst_reviews WHERE case_id = %s ORDER BY created_at DESC", (case_id,))
    return {"case": _jsonify(dict(case)),
            "events": [_jsonify(r) for r in evs],
            "decision": _jsonify(dict(dec)) if dec else None,
            "evidence_refs": [dict(r) for r in refs],
            "edges": [dict(r) for r in edges],
            "reviews": [_jsonify(r) for r in reviews]}

@app.get("/cases/{case_id}/analysis")
def case_analysis(case_id: str, memory_enabled: bool = True):
    """Recompute the current decision live (read-only; no DB or Meko writes)."""
    try:
        return pipeline.investigate(case_id, memory_enabled=memory_enabled, persist=False, record_meko=False)
    except KeyError as e:
        raise HTTPException(404, str(e))
    except MekoUnavailable as e:
        raise HTTPException(503, f"Meko unavailable (live mode): {e}")

@app.post("/cases/{case_id}/investigate")
def investigate_case(case_id: str, memory_enabled: bool = True):
    """Persist a fresh investigation: decisions row, evidence refs, graph edges, audit log,
    plus Meko hypothesis writes (deduped) when memory is enabled."""
    try:
        result = pipeline.investigate(case_id, memory_enabled=memory_enabled, persist=True, record_meko=True)
    except KeyError as e:
        raise HTTPException(404, str(e))
    except MekoUnavailable as e:
        raise HTTPException(503, f"Meko unavailable (live mode): {e}")
    return result

# ---------------- analyst governance ----------------
class ReviewIn(BaseModel):
    analyst: str
    verdict: str          # approve_hold | approve_step_up | clear | dispute
    notes: str = ""
    promote: bool = False  # analyst-controlled promotion to shared Collective Memory

@app.post("/cases/{case_id}/review")
def review_case(case_id: str, body: ReviewIn):
    with db.connect() as conn:
        case = db.fetch_one(conn, "SELECT case_id FROM cases WHERE case_id = %s", (case_id,))
        if not case:
            raise HTTPException(404, f"case not found: {case_id}")
        promoted_ids: list[str] = []
        if body.promote:
            rows = db.fetch_all(conn, "SELECT meko_memory_id FROM memory_ingestion_log WHERE case_id = %s AND meko_memory_id IS NOT NULL", (case_id,))
            ids = [r["meko_memory_id"] for r in rows]
            if not ids:
                raise HTTPException(409, f"no Meko hypothesis memories recorded for {case_id}; nothing to promote")
            client = get_memory_client()
            try:
                client.memory_promote(ids, client.risk_datapack_id, agent_id=f"fraudshield:analyst:{body.analyst}")
            except MekoError as e:
                client.close()
                raise HTTPException(503, f"Meko promotion failed: {e}")
            # curated, analyst-approved pattern card into the confirmed datapack
            card = (f"ANALYST-CONFIRMED pattern from {case_id} ({body.verdict}, notes: {body.notes[:280]}). "
                    "Signals: new device + recovery change + new beneficiary + material transfer. "
                    "Provenance: promoted from fs-risk-signals hypotheses; see memory_ingestion_log.")
            try:
                res = client.memory_add(card, client.confirmed_datapack_id,
                                        agent_id=f"fraudshield:analyst:{body.analyst}",
                                        metadata={"case_id": case_id, "verdict": body.verdict,
                                                  "analyst": body.analyst, "status": "confirmed",
                                                  "source_memory_ids": ids})
                promoted_ids = ids + [(res.get("results") or [{}])[0].get("id")] if res else ids
            except MekoError as e:
                promoted_ids = ids
                db.aud(conn, "governance", "curated_card_failed", {"case_id": case_id, "error": str(e)})
            client.close()
        db.insert(conn, "INSERT INTO analyst_reviews(case_id, analyst, verdict, notes, promoted_memory_ids) VALUES (%s,%s,%s,%s,%s)",
                  (case_id, body.analyst, body.verdict, body.notes, promoted_ids))
        db.aud(conn, f"analyst:{body.analyst}", f"review_{body.verdict}",
               {"case_id": case_id, "promoted_memory_ids": promoted_ids})
        conn.commit()
    return {"ok": True, "case_id": case_id, "verdict": body.verdict, "promoted_memory_ids": promoted_ids}

# ---------------- benchmark (read-only here; run via scripts/run_benchmark.py) ----------------
@app.get("/benchmark/latest")
def benchmark_latest():
    with db.connect() as conn:
        last = db.fetch_one(conn, "SELECT max(created_at) AS t FROM benchmark_results")
        if not last or not last["t"]:
            return {"run_id": None, "results": []}
        run = db.fetch_one(conn, "SELECT run_id FROM benchmark_results ORDER BY created_at DESC LIMIT 1")
        rows = db.fetch_all(conn, "SELECT mode, metric, value, detail FROM benchmark_results WHERE run_id = %s ORDER BY mode, metric", (run["run_id"],))
        run_id = run["run_id"]
    return {"run_id": run_id,
            "results": [{"mode": r["mode"], "metric": r["metric"], "value": float(r["value"]), "detail": r["detail"]} for r in rows]}
