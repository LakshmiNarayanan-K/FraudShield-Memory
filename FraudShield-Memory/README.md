# FraudShield Memory — Agentic Fraud Detection: Remember the Attacker

**An explainable, multi-agent account-takeover (ATO) investigation system with governed shared memory.**
Built for ContextCon Challenge 03 — *Remember the Attacker*.

> Status: **working synthetic prototype**, implemented and tested on this machine. GitHub publication is intentionally not done (see `docs/release_checklist.md` — nothing is pushed without explicit owner approval). Meko here is a **local self-hosted** install; the system of record runs on **PostgreSQL 17** with YSQL-compatible SQL.

![FraudShield Memory architecture](architecture/architecture.png)

## 1. Problem statement
Financial fraud rarely arrives as one suspicious transaction. Account takeover is a **sequence** — new device → recovery-email change → new beneficiary → material transfer — where each step looks ordinary in isolation. Per-transaction rules score rows; the attack lives in the order of events.

## 2. Proposed solution
A deterministic, explainable investigation desk that (a) reconstructs the sequence from the event stream, (b) corroborates it against **governed shared memory** of confirmed attack playbooks, and (c) escalates only when evidence — not language-model opinion — justifies it. Every decision is auditable end-to-end (rule IDs + evidence event IDs + retrieved memory IDs).

## 3. Main features
- Traces multi-stage ATO kill chains; ₹49,900 flagship transfer attempt stopped on the event before cashout.
- Seven specialized agents feeding **one deterministic, explainable weighted-rules engine** (R1–R9 + MEM_* + counter-evidence C2/C3).
- **Meko** governed shared memory: hypotheses in `fs-risk-signals`, analyst-promoted playbooks in `fs-confirmed-patterns`, live retrieval during investigations.
- Memory **ON vs OFF** reproducible A/B benchmark (canonical `bench-20261128T131308-audit-final`).
- Human-in-the-loop analyst review gate; promotion to collective memory is opt-in, default-unchecked, and **has never been executed** in this project.
- 100% offline-capable tests (Meko fallback, labeled); no external service required for the test suite.

## 4. Architecture overview
```
Synthetic events ──► FastAPI (:8000) ──► PostgreSQL (system of record)
                          │                     customers · accounts · events · cases
                          ▼                     fraud_patterns · decisions · evidence_refs
              Agent layer (deterministic orchestrator)
   identity · device/session · payment · graph(networkx) · historical_retrieval ──► Meko (MCP)
                          │
              Weighted rules engine  ── R1–R9 + MEM_* + C2/C3 ──► decision + evidence_refs
                          │
              Explanation (template; LLM optional rewriter) ──► Streamlit console (:8501)
```
Full detail: `docs/architecture.md` · visual set (6 diagrams, SVG+PNG): `architecture/`.

## 5. Seven agents

| Agent | Role |
|---|---|
| identity | Recovery-contact change correlated to the new-device login (minutes apart); standalone-reset heuristic |
| device_session | First-seen device, unseen network prefixes, ≥4 events in 3h |
| payment | New beneficiary mid-session; ticket size vs customer baseline (≥8×); material ≥ ₹20,000 |
| graph_correlation | networkx connected component over shared device/account/IP/customer/beneficiary |
| historical_memory | Ordered signal-overlap vs confirmed registry (weight) + Meko retrieval (corroboration, IDs) |
| risk_aggregator | Fuses rules + memory hits; weighted sum → clamped 0–1 score → level/action |
| explanation | Deterministic template report; optional LLM *rewrite only* — never scores |

See `docs/agents.md` for interfaces, weights, and the findings-vs-score separation.

## 6. Technology stack
Python 3.13 · FastAPI + Uvicorn · Streamlit + Plotly + networkx · PostgreSQL/psycopg2 (PG15-dialect, YSQL-targeted) · Meko 1.20261126.1 (MCP over HTTP, JSON-RPC 2.0) · pytest · Playwright (capture only).

## 7. Installation
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt        # pinned; tested on Python 3.13.18
cp .env.example .env                   # edit locally; never commit
```

## 8. Environment configuration
`.env.example` documents every key (`FRAUDSHIELD_DB_DSN`, `FS_MEKO_MODE`, `MEKO_MCP_URL`, `MEKO_TOKEN`, datapack names/IDs, `FS_API_URL`, optional `FS_LLM_API_KEY`/`FS_LLM_BASE_URL`/`FS_LLM_MODEL`). No secret is required to run tests (`FS_MEKO_MODE` defaults work offline for tests; live runs need local Meko).

## 9. Database setup
```bash
sudo -u postgres createdb fraudshield
export FRAUDSHIELD_DB_DSN=postgresql://user:pass@127.0.0.1:5432/fraudshield
psql "$FRAUDSHIELD_DB_DSN" -f src/database/schema.sql     # idempotent
PYTHONPATH=. python3 scripts/generate_synthetic_data.py --reset
```

## 10. Meko setup (local)
```bash
meko start
PYTHONPATH=. python3 scripts/seed_meko.py   # seeds confirmed ATO-017 / OTHER-001 cards
```
Check: `curl -s localhost:8000/health` → `meko.ok: true · tool_count: 40`. Meko Cloud was **not** tested; local self-hosted only.

## 11. API startup
```bash
PYTHONPATH=. uvicorn src.api.main:app --host 0.0.0.0 --port 8000
# OpenAPI docs: http://localhost:8000/docs
```

## 12. Dashboard startup
```bash
PYTHONPATH=. FS_API_URL=http://127.0.0.1:8000 streamlit run dashboard/app.py --server.port 8501
# http://localhost:8501
```

## 13. Running tests
```bash
PYTHONPATH=. MEKO_LIVE=1 python3 -m pytest -q   # 24 passed (1 benign starlette warning); re-verified 2026-11-30
```

## 14. Reproducing the benchmark
```bash
PYTHONPATH=. python3 scripts/run_benchmark.py   # ~3 s; rewrites docs/benchmark_results.json (code-generated)
```
Canonical: `bench-20261128T131308-audit-final`, seed 20261128 — memory_off **0.30** cashout-stopped → memory_on **1.00**; recall 1.0 both modes (no recall claim); strict-ATO FP = CASE-CNP-0000 (step_up 0.38; any-fraud → TP). Full methodology, matrices, definitions and the disclosed **0.58→0.60 `high`-threshold history**: `docs/benchmark_results.md`.

## 15. Screenshots
Real captures of the running app (`screenshots/`, 1600×900, consistent browser chrome): overview · event stream · case board · flagship case · memory OFF · memory ON · decision trace · agent findings · evidence graph · benchmark · analyst review · system health. No mockups, no generated images.

## 16. Demo video
`demo/FraudShield_Memory_Demo.mp4` — ~2–3 min, 1920×1080, H.264/AAC, real screen capture with AI-generated English narration (Arena TTS) and subtitles (`demo/demo_subtitles.srt`). Script: `demo/demo_narration_script.md`; storyboard: `demo/demo_storyboard.md`. (The older silent cast in `submission/` remains as-is.)

## 17. Security considerations
No authn/authz in this prototype; honor-system analyst field; network-level trust only; `.env` never committed; `MEKO_TOKEN` grants promotion rights; synthetic data only; no payment rail touched. See `docs/security.md` — do not expose the console beyond localhost.

## 18. Limitations (honest)
Synthetic n=24 — mechanism, not production accuracy · recall 1.0 both modes · detection delay defined only on hold/block-reachable prefixes (7/10 ATO rules-only) · YugabyteDB **not executed** (PG15/YSQL-dialect target) · Meko local only (40 live tools; docs claim 23 — flagged) · LLM path never exercised (template, 0 tokens) · promotion to collective memory never executed · no payment-rail integration · no auth on console/API. Verbatim disclosures: `docs/limitations.md`, `submission/limitations.md`.

## 19. Future improvements
YugabyteDB retarget + published results → shadow mode on real streams → larger labeled corpus & red-team playbooks → owner-approved, audited batched promotion pipeline → LLM narrative eval vs template (never in scoring) → SSO/RBAC, signed traces, alerting (before any pilot).

## 20. License
MIT — see `LICENSE`.

---

## Verified flagship result (this machine)
`CASE-ATO-0007`: rules-only → elevated / step_up (0.58). With Meko retrieval → **0.88 critical → block**, playbook ATO-017 matched (3/3, canonical order, Meko-corroborated; retrieved IDs `2a42b4b7-…`, `2bc011ef-…`, `6249251b-…`).

## Benchmark summary (canonical)
`bench-20261128T131308-audit-final` (seed 20261128): ATO cashout stopped **30% → 100%**; mean detection delay **4.0 → 3.0** events; recall **1.0 in both modes**. Confusion matrices (code-computed):

| lens | mode | TP | FP | FN | TN |
|---|---|---|---|---|---|
| strict ATO | off / on | 10/10 | 0/1 | 0/0 | 14/13 |
| any-fraud | off / on | 10/11 | 0/0 | 2/1 | 12/12 |

Thresholds: ≥0.35 step_up · ≥0.60 hold · ≥0.78 block (equality-inclusive). `high` raised 0.58→0.60 during development (flagship baseline sat exactly on 0.58); identical across modes since — full disclosure in `docs/methodology.md` and `docs/benchmark_results.md`.

## Submission package
Hackathon deliverables live in `submission/` (deck, silent screencast, demo script/checklist, screenshots, architecture, manifest). Start with `submission/README.md`.

## Verification status
**Verified on this machine:** PostgreSQL 17 (all SQL really ran); local Meko 1.20261126.1 (real round-trips, 40 tools); 24/24 pytest; benchmark outcome-level metrics reproduced (2026-11-30 re-check, artifact untouched); API `/health` + console reachable; flagship via API. **NOT verified:** YugabyteDB; Meko Cloud; LLM narrative path; collective-memory promotion (never executed; one-way). See `FINAL_DELIVERY_REPORT.md` for per-item statuses.

## Repository layout
`src/agents` · `src/detection` · `src/memory` · `src/database` · `src/api` · `src/common` · `dashboard/` · `data/synthetic_snapshot.json` · `scripts/` · `tests/` · `docs/` · `architecture/` · `screenshots/` · `demo/` · `submission/`
