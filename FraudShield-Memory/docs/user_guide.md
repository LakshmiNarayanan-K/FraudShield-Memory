# Console & API user guide

Audience: demo audience, judges, and new analysts. Everything below happens against the **real running application** (API :8000, console :8501).

## 1. Overview
Landing page: live counts from the API (cases, attacks, events, decisions, reviews, Meko hypotheses written, last benchmark run). Nothing here is hardcoded.

## 2. Event Stream
Raw newest-first events table (case ID, type, channel, amount, time UTC). Use it to eyeball the synthetic corpus before diving into a case.

## 3. Case Board
One row per case with scenario, ground truth, and the persisted decision (score/level/action) if one exists. Filter by `ground_truth` (ATO / BENIGN / OTHER_FRAUD). Pick **CASE-ATO-0007** for the flagship walkthrough.

## 4. Case Investigation
The heart of the console:

1. **Select case** (defaults to the flagship `CASE-ATO-0007`).
2. **Run investigation** — two buttons:
   - `▶ Investigate with memory ON (Meko)` → live Meko retrieval + registry match; persists decision (upsert), evidence refs, graph edges, audit row; deduped hypothesis writes; returns `0.88 / critical / block`.
   - `▶ Baseline with memory OFF` → identical code path with retrieval disabled; returns `0.58 / elevated / step_up`.
3. **Decision panel** — action chip, risk score metric, engine version (`weighted-rules-1.0`), rule IDs, evidence event IDs, and the Meko memory IDs retrieved (shown as copyable code blocks).
4. **Risk breakdown** — live recompute via `/analysis` (read-only), horizontal bar of per-rule weights (`MEM_*` positive teal, counter-evidence red).
5. **Timeline** — scatter of events over time (UTC), colored by type.
6. **Agent findings** — per-agent claims with confidence (from live `/analysis?memory_enabled=true`).
7. **Evidence graph** — networkx-built connected component: account ↔ device ↔ IP ↔ beneficiary ↔ customer.
8. **Decision explanation** — deterministic template text (LLM never scores). Source line says `template (set FS_LLM_API_KEY for an LLM rewrite)`.
9. **Analyst review** — verdict dropdown (`approve_hold` / `approve_step_up` / `clear` / `dispute`), notes, and the **default-unchecked** *Promote this case's hypotheses to shared Collective Memory (irreversible; analyst authority)* checkbox. Submitting records the review; promotion (if checked) is one-way and has never been executed in this project.

## 5. Benchmark
Reads `/benchmark/latest`: shows canonical `run_id`, the memory_off vs memory_on metric table (precision, recall, FPR, accuracy, cashout-stopped, delay, evidence completeness, retrieval hit rate, latency), a grouped bar chart, and the honesty notes box. All values come from `benchmark_results` — computed by code.

## 6. System Health
Live `/health`: database status/engine, Meko status/mode/tool count, LLM explanation status (`template` while no key is set), raw JSON, and the deployment honesty notes (PostgreSQL 17 tested; YugabyteDB unverified; local Meko only; 503-on-Meko-down failure contract).

## Typical review session

1. Open Case Board → pick a case → run **memory OFF** baseline (note score/action).
2. Re-run **memory ON** → compare score/action/retrieved IDs.
3. Read findings + evidence graph + explanation; check the decision trace (rule IDs + evidence IDs).
4. Submit a verdict (leave promotion unchecked unless you are the owner and mean it).

## API equivalents (for scripting)

```bash
# read-only recompute (safe to poll)
curl -s "localhost:8000/cases/CASE-ATO-0007/analysis?memory_enabled=true"
# persisted investigation (writes decision + evidence + audit)
curl -s -X POST "localhost:8000/cases/CASE-ATO-0007/investigate?memory_enabled=true"
# analyst verdict (promotion opt-in only)
curl -s -X POST "localhost:8000/cases/CASE-ATO-0007/review" \
  -H 'Content-Type: application/json' \
  -d '{"analyst":"demo.analyst","verdict":"approve_hold","notes":"Confirmed takeover pattern.","promote":false}'
```
