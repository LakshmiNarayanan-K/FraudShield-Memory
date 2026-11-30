# FraudShield Memory — Demo Checklist & Recovery Guide

All commands assume cwd = `/home/user/FraudShield-Memory` and `PYTHONPATH=.`.
**Never paste `.env` contents into slides, logs, screenshots or chat.** Reference `.env.example` instead.

## T-30 minutes · pre-demo setup

1. **PostgreSQL 17 running** (local service, db `fraudshield`):
   ```bash
   set -a; . ./.env; set +a        # loads FRAUDSHIELD_DB_DSN etc. locally — never echo it
   psql "$FRAUDSHIELD_DB_DSN" -c "select count(*) from cases;"   # expect 24
   ```
   (Uses the DSN from your own `.env` — never print or share it.)

2. **Meko running** (self-hosted, not systemd):
   ```bash
   meko status        # expect: engine ready
   curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:7777/mcp   # expect 4xx/200 (MCP endpoint; GET ≠ 200 is normal)
   ```
   If Meko is down: **do not** flip to fallback for the main demo — fix Meko first, or the demo loses its point. (`FS_MEKO_MODE=fallback` exists only for offline tests and is always labeled.)

3. **API up** (started with `PYTHONPATH=. uvicorn src.api.main:app --host 0.0.0.0 --port 8000`):
   ```bash
   curl -s http://127.0.0.1:8000/health
   # expect db.ok=true, meko.ok=true, meko.tool_count=40, mode=live, llm=template (no LLM key set)
   ```

4. **Console up** (started with `PYTHONPATH=. streamlit run dashboard/app.py --server.port 8501 --server.address 0.0.0.0`):
   ```bash
   curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8501/healthz   # expect 200
   ```

5. **Browser check (important — HTTP 200 is NOT proof the page runs):** open `http://127.0.0.1:8501`, confirm no red Streamlit exception is rendered. (On 2026-11-28 a latent crash — `st.secrets.get()` with no secrets.toml — was found and fixed via this exact check; the console now reads `FS_API_URL` with a localhost default. If you see a red traceback: restart the console, as in step 4.)

6. **Benchmark is pre-run.** The console's Benchmark tab shows `bench-20261128T131308-audit-final`. Do not re-run it live unless you want the room to wait ~3 s.

7. **Reset demo impressions if you rehearsed:** every rehearsal re-persists decisions (count grows). That is normal and harmless; `decisions` table will show more rows; `memory_ingestion_log` stays at 7 (deduped). If you want a pristine-looking board for the judges, do not delete rows — just say "decision history includes my rehearsal runs."

## T-5 minutes · smoke test (silent, before judges sit down)

```bash
curl -s -X POST "http://127.0.0.1:8000/cases/CASE-ATO-0007/investigate?memory_enabled=false&persist=false" | python3 -c "import json,sys; d=json.load(sys.stdin); print('OFF:', d['recommended_action'], d['risk_score'])"
# OFF: step_up 0.58
curl -s -X POST "http://127.0.0.1:8000/cases/CASE-ATO-0007/investigate?memory_enabled=true&persist=false" | python3 -c "import json,sys; d=json.load(sys.stdin); print('ON :', d['recommended_action'], d['risk_score'], d['retrieved_memory_ids'])"
# ON : block 0.88  ['2a42b4b7-…', '2bc011ef-…', '6249251b-…']
```

If OFF ≠ step_up/0.58 or ON ≠ block/0.88: stop and investigate — do not demo.

## Live demo click-path
Overview → Case Board → Case Investigation → Baseline OFF → Memory ON → Timeline/Findings/Graph/Explanation → Analyst review (promote checkbox UNCHECKED) → Benchmark → System Health.

## Expected results (all verified 2026-11-28)

| Step | Expected |
|---|---|
| Overview load | 24 cases · 12 attack-tagged · 1,041 events · 12→ grows per persisted investigation; benchmark run_id `bench-20261128T131308-audit-final` |
| Case Board | CASE-ATO-0007 row shows BLOCK · 0.88 |
| Memory OFF investigate | STEP_UP · 0.58 · elevated · rules R1–R8 only, no MEM_* bar |
| Memory ON investigate | BLOCK · 0.88 · critical · MEM_ATO-017 +0.30 · 3 Meko memory IDs listed |
| Recall anywhere | 1.0 in both modes — do NOT say "memory improves recall" |
| Benchmark tab | cashout stopped 0.30 → 1.00 · delay 4.0 → 3.0 · disclosed FP CASE-CNP-0000 |
| System Health | db ok · Meko live (40 tools) · template LLM · honest deployment notes render |
| Analyst review form | Promotion checkbox stays UNCHECKED; submitting is optional (see script) |

## Failure & recovery playbook

| Symptom | Likely cause | Recovery (do not improvise metrics) |
|---|---|---|
| Console shows red Streamlit traceback | missing dependency / bad code edit | Check terminal; revert last edit; restart console (step 4). The known class of crash here (secrets.toml) is already fixed. |
| "Backend unavailable at http://127.0.0.1:8000" banner | API down | Restart API: `PYTHONPATH=. uvicorn src.api.main:app --host 0.0.0.0 --port 8000` (step 3). |
| Investigate returns HTTP 503 | Meko died mid-run (live mode is fail-loud by design) | Say it out loud — *this is the designed behavior*. Restart Meko (`meko start`), re-check `meko status`, retry the click. Do not silently switch to fallback. |
| Memory ON returns 0.58 like OFF | Meko token stale / wrong datapack env | `meko status`; confirm `~/.local/bin/meko token` works; restart API; re-check `/health` shows tool_count=40. |
| Numbers in the room disagree with slides | Judge is looking at the Benchmark tab vs your verbal claim | The artifact is the truth: `docs/benchmark_results.json` (regenerated code) — read it aloud; the run_id is printed on the tab and in the docs. |
| Projector wrong resolution | — | Console is responsive dark UI; 1600×900 screenshots in `submission/demo_screenshots/` are the fallback visual aid. |
| Full service collapse | — | Fall back to the screenshots + inscribed walkthrough; every screenshot is a real capture from the running app (13:24–13:31, 2026-11-28), listed in `submission_manifest.md`. |

## Post-demo

- If you submitted a review row by accident: `psql ... -c "DELETE FROM analyst_reviews WHERE analyst='<your-id>';"` and say so.
- Decisions persisted during the demo stay — they are legitimate rehearsed runs; no cleanup needed.
- **Promotion to Meko Collective Memory: still not done.** Requires explicit, separate approval from the project owner — `memory_promote` is one-way and irreversible. Do not click it during or after the demo to "make the story complete".

## Clean-terminal cold start (full rehearsal from scratch)

```bash
cd /home/user/FraudShield-Memory
pip install -r requirements.txt
# one-time local infra (as provisioned 2026-11-28): PostgreSQL 17 db 'fraudshield'; local Meko via `meko start`; datapacks seeded via scripts/seed_meko.py
PYTHONPATH=. python3 scripts/generate_synthetic_data.py --reset     # regenerates dataset (scores unchanged — rules frozen)
PYTHONPATH=. python3 scripts/seed_meko.py                           # reseeds confirmed playbooks
PYTHONPATH=. python3 scripts/run_benchmark.py                        # rewrites docs/benchmark_results.json (deterministic)
PYTHONPATH=. uvicorn src.api.main:app --host 0.0.0.0 --port 8000 &   # backend  → :8000
PYTHONPATH=. streamlit run dashboard/app.py --server.port 8501       # console  → :8501
PYTHONPATH=. MEKO_LIVE=1 python3 -m pytest -q                        # 24 passed
```
