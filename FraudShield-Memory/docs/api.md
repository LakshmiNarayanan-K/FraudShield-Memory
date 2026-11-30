# API reference — FraudShield Memory (FastAPI)

Base URL: `http://localhost:8000` (bind `0.0.0.0` for LAN/demo). Interactive OpenAPI docs at `/docs` (FastAPI default). Start: `PYTHONPATH=. uvicorn src.api.main:app --host 0.0.0.0 --port 8000`.
Source: `src/api/main.py`. All bodies JSON. No authentication in this prototype — see `security.md`.

| Method | Path | Purpose | Notes |
|---|---|---|---|
| GET | `/health` | Liveness + dependency status | `{db:{ok,engine}, meko:{ok,mode,tool_count}, mode, llm, service}`. DB down → `ok:false` in body (HTTP 200). Meko failure inside `client.health()` raises → 500. |
| GET | `/metrics/overview` | Counts for the console | cases, attacks, events, decisions, reviews, hypotheses written, last benchmark run |
| GET | `/events?case_id=&limit=` | Event listing | `limit` capped at 1000; `case_id` filter |
| GET | `/cases?ground_truth=` | Case list joined with latest decision | Optional `ground_truth` filter (`ATO`/`BENIGN`/`OTHER_FRAUD`) |
| GET | `/cases/{case_id}` | Full case bundle | case, events, persisted decision (or `null`), evidence_refs, graph_edges, review history |
| GET | `/cases/{case_id}/analysis?memory_enabled=true` | **Live recompute, read-only** | Re-runs the pipeline with `persist=False, record_meko=False`; nothing written. `404` unknown case; `503` Meko unavailable (live mode) |
| POST | `/cases/{case_id}/investigate?memory_enabled=true` | **Persist an investigation** | Writes decision (upsert), evidence refs, graph edges, audit row; deduped Meko hypothesis writes when `memory_enabled`. `404` unknown case; `503` Meko unavailable |
| POST | `/cases/{case_id}/review` | Analyst verdict (+ optional promotion) | Body: `{analyst, verdict, notes, promote=false}`. `verdict` ∈ `approve_hold`, `approve_step_up`, `clear`, `dispute`. `promote=true` promotes that case's recorded hypothesis IDs to collective memory (one-way) and writes a curated card to `fs-confirmed-patterns`. `404` unknown case; `409` nothing to promote; `503` Meko failure |
| GET | `/benchmark/latest` | Canonical benchmark results | Reads `benchmark_results`; returns latest `run_id` and all metrics for both modes |

## Failure semantics

- Live Meko + Meko down → **503** on `/analysis` and `/investigate` (never a silent fallback).
- Review promotion failure → **503** + audit entry; the review itself is not recorded as promoted.
- `/benchmark/latest` with an empty table → `{"run_id": null, "results": []}`.

## Example

```bash
curl -s "localhost:8000/cases/CASE-ATO-0007/analysis?memory_enabled=false" | jq '.risk_score, .recommended_action'   # 0.58, "step_up"
curl -s "localhost:8000/cases/CASE-ATO-0007/analysis?memory_enabled=true"  | jq '.risk_score, .retrieved_memory_ids'  # 0.88, ["2a42b4b7-…", ...]
```

`/analysis` is safe to call repeatedly: it never persists and never writes to Meko. The console's live risk-breakdown chart uses it.
