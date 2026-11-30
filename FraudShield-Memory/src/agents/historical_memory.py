from src.agents.base import BaseAgent
from src.detection.types import AgentResult, Finding
from src.memory.meko_client import MekoUnavailable

STEP = 0.75   # required match ratio for the full pattern weight
PARTIAL = 0.60

class HistoricalMemoryRetrievalAgent(BaseAgent):
    """Two-channel retrieval (both are 'historical attack memory'):
       1. Meko semantic retrieval over confirmed-patterns datapack (human-facing cards).
       2. Deterministic ordered signal-overlap against the fraud_patterns registry
          (structured form of the same confirmed patterns).
    Weight is produced ONLY by the registry match; Meko supplies retrieved_memory_ids
    and corroboration/provenance. Outside of memory_enabled=True, does nothing.
    """
    name = "historical_memory"

    def run(self, case, events, ctx):
        if not ctx.get("memory_enabled", True):
            res = AgentResult(self.name, [], "memory DISABLED (baseline) — retrieval not performed")
            res.retrieved_memory_ids = []
            return res

        client = ctx.get("meko")
        patterns = ctx.get("patterns", [])
        present = [e["event_type"] for e in events]
        distinct = sorted(set(present))

        meko_hits, retrieved_ids = [], []
        if client is not None:
            query = "confirmed account takeover fraud pattern " + " ".join(distinct)
            meko_hits = client.memory_search(query, client.confirmed_datapack_id,
                                             "fraudshield:historical_memory", limit=5)
            retrieved_ids = [client.hit_id(h) for h in meko_hits if client.hit_id(h)]
        meko_blob = " ".join(client.hit_text(h) for h in meko_hits) if client else ""

        best = None
        for p in patterns:
            if p.get("status") != "confirmed":
                continue
            req = list(p["required_signals"])
            pos, matched, ok_order = -1, [], True
            for s in req:
                try:
                    idx = present.index(s, pos + 1)
                    pos = idx
                    matched.append(s)
                except ValueError:
                    ok_order = False
            ratio = len(matched) / len(req) if req else 0.0
            ordered = ok_order and len(matched) == len(req)
            if ratio >= PARTIAL:
                key = (ratio, 1 if ordered else 0)
                if best is None or key > (best[0], 1 if best[1] else 0):
                    best = (ratio, ordered, p, matched)

        findings = []
        if best:
            ratio, ordered, p, matched = best
            code = p["pattern_code"]
            full = ratio >= STEP and ordered
            weight = 0.30 if full else 0.15
            corroborated = code in meko_blob
            matched_ev = [e["event_id"] for e in events if e["event_type"] in set(matched)]
            findings.append(Finding(
                self.name,
                f"Matched confirmed historical pattern {code}: {len(matched)}/{len(p['required_signals'])} required signals"
                + (" in canonical order" if ordered else " (order inconclusive)")
                + ("; corroborated by Meko retrieval" if corroborated else "; Meko retrieval did not name the pattern"),
                weight, matched_ev, weight_hint=weight,
                meta={"pattern_code": code, "match_ratio": round(ratio, 3), "ordered": ordered,
                      "meko_corroborated": corroborated, "retrieved_memory_ids": retrieved_ids}))

        res = AgentResult(self.name, findings,
                          notes=f"registry candidates={len(patterns)} meko_hits={len(meko_hits)}")
        res.retrieved_memory_ids = retrieved_ids
        return res
