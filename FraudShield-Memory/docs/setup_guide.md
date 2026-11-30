# Setup guide — fresh machine

Target: a clean Linux/macOS machine with Python ≥ 3.11 (developed on 3.13.18) and outbound package install allowed.

## 1. Prerequisites (external services)

| Component | Needed for | Notes |
|---|---|---|
| **PostgreSQL 14+** (15 recommended; developed/tested on 17) | system of record | Any reachable Postgres. YugabyteDB is a *design target*, never executed — see `limitations.md`. |
| **Meko** (local, self-hosted) | shared memory; `FS_MEKO_MODE=live` | Install per Meko docs; `meko start`; MCP endpoint defaults to `http://127.0.0.1:7777/mcp`. Without Meko, use `FS_MEKO_MODE=fallback` for offline work (clearly labeled `meko:fallback`; tests only). |
| **Git** | fork/clone | not required to run |

## 2. Install

```bash
git clone <this-repo> FraudShield-Memory && cd FraudShield-Memory
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt        # pinned versions; tested on Python 3.13.18
cp .env.example .env                   # then edit — never commit .env
```

`.env` keys (see `.env.example` for the safe template):

- `FRAUDSHIELD_DB_DSN` — `postgresql://user:pass@host:5432/dbname`. Used by the API, tests, generator, benchmark.
- `FS_MEKO_MODE` — `live` (default) | `fallback`.
- `MEKO_MCP_URL` / `MEKO_TOKEN` — local Meko endpoint; empty token ⇒ app tries `meko token` on this machine.
- `MEKO_RISK_DATAPACK(_ID)` / `MEKO_CONFIRMED_DATAPACK(_ID)` — datapack names/IDs (`fs-risk-signals`, `fs-confirmed-patterns`).
- `FS_API_URL` — where the Streamlit console reaches the API (default `http://127.0.0.1:8000`).
- `FS_LLM_API_KEY` / `FS_LLM_BASE_URL` / `FS_LLM_MODEL` — optional LLM rewrite of explanations (OpenAI-compatible). Empty key ⇒ deterministic template, 0 tokens.

## 3. Database

```bash
sudo -u postgres createdb fraudshield                 # or: psql -c 'CREATE DATABASE fraudshield'
export FRAUDSHIELD_DB_DSN=postgresql://user:pass@127.0.0.1:5432/fraudshield
psql "$FRAUDSHIELD_DB_DSN" -f src/database/schema.sql # idempotent DDL
```

## 4. Meko (local)

```bash
meko start                    # local self-hosted server on :7777
meko datapack create fs-risk-signals        # once; if not present
meko datapack create fs-confirmed-patterns  # once; if not present
PYTHONPATH=. python3 scripts/seed_meko.py   # seeds confirmed ATO-017 / CNP OTHER-001 playbooks
```

Check the result: `curl -s localhost:8000/health` → `meko.ok: true, tool_count: 40`.

## 5. Synthetic dataset

```bash
PYTHONPATH=. python3 scripts/generate_synthetic_data.py --reset   # drops & regenerates cases/events (synthetic only)
```

## 6. Run

```bash
PYTHONPATH=. uvicorn src.api.main:app --host 0.0.0.0 --port 8000 &
PYTHONPATH=. FS_API_URL=http://127.0.0.1:8000 streamlit run dashboard/app.py --server.port 8501
```

Console: `http://localhost:8501` · API: `http://localhost:8000` (`/docs` for OpenAPI).

## 7. Tests & benchmark

```bash
PYTHONPATH=. MEKO_LIVE=1 python3 -m pytest -q     # expect: 24 passed (1 benign starlette warning)
PYTHONPATH=. python3 scripts/run_benchmark.py     # seed 20261128; rewrites docs/benchmark_results.json
```

With Meko down, run tests without `MEKO_LIVE=1` — Meko-dependent tests skip/fallback cleanly (fallback mode is always labeled as such).

## 8. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `psycopg2.OperationalError: connection refused` | Postgres not running / wrong DSN | `pg_isready`; check `FRAUDSHIELD_DB_DSN`; confirm createdb done |
| `/health` shows `meko.ok=false`, mode `live` | Meko not started | `meko start`; confirm `MEKO_MCP_URL`; watch for 503s on investigate |
| Console pages all red | `FS_API_URL` wrong (or stale `secrets.toml` from older checkout) | export `FS_API_URL=http://127.0.0.1:8000`; restart streamlit; check the browser console, not just `/healthz` |
| `memory_add` loops forever on re-runs | none — deduped by claim hash in `memory_ingestion_log` | n/a (by design) |
| Benchmark metrics differ after code edits | you edited rules/weights | don't — thresholds/weights are frozen; see `methodology.md` threshold-history disclosure |
| Want YugabyteDB | not executed here | set `FRAUDSHIELD_DB_DSN` to `postgresql://…@host:5433/…`; verify `ON CONFLICT`, `FILTER`, `BIGSERIAL`, `JSONB` on YSQL yourself; publish results |

## 9. Demo assets

See `demo/` (narration script, storyboard, subtitles, rendered `FraudShield_Memory_Demo.mp4`) and `screenshots/` (real application captures). The silent screen-cast remains in `submission/` for the hackathon package.
