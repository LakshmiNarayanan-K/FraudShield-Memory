# Demo Script (3–5 minutes)

**Pre-requisites (this machine is already set up):** PostgreSQL 17 running; local Meko running (`meko start`); datapacks seeded (`scripts/seed_meko.py`); dataset generated (`scripts/generate_synthetic_data.py --reset`).

```bash
cd FraudShield-Memory
PYTHONPATH=. uvicorn src.api.main:app --port 8000 &      # backend
PYTHONPATH=. streamlit run dashboard/app.py               # console (:8501)
```

1. **Overview** (20s) — counts are read live from the API (as of 2026-11-28: 34 customers · 1,041 events · 24 labeled cases, 10 ATO).
2. **Case Board** (15s) — pick flagship `CASE-ATO-0007`.
3. **Timeline** (30s) — new device 15:59 → recovery-email change 16:07 → beneficiary added 16:28 → ₹49,900 transfer attempt 16:57.
4. **Run investigation (memory ON)** (45s) — watch risk jump to 0.88 (critical → block): the rules fire (R1–R8) **and** historical memory matches confirmed playbook **ATO-017** (3/3 signals, canonical order, corroborated by Meko retrieval). Show retrieved Meko memory IDs.
5. **Live risk breakdown** (15s) — MEM_ATO-017 contributes +0.30 on top of rules; counter-evidence considered.
6. **Baseline contrast** (30s) — flip "memory OFF": same agents/rules ⇒ only elevated/step_up (0.58). *"Rules see a suspicious sequence; memory knows it’s the confirmed playbook — and stops the cashout one event earlier."*
7. **Evidence graph** (20s) — account ↔ device ↔ IP ↔ beneficiary connected component.
8. **Analyst review** (20s) — approve hold; optionally promote hypotheses to Collective Memory (irreversible; analyst authority).
9. **Benchmark tab** (30s) — memory_off vs memory_on: cashout stopped 30%→100%, detection delay 4.0→3.0 events, evidence completeness, latency. Honesty notes to say out loud: recall is **1.0 in both modes — memory improves cashout interception and 1 event of delay, NOT recall**. Strict ATO lens: 1 FP under memory_on (CASE-CNP-0000, step_up 0.38 only — never held/blocked); any-fraud lens: 11/11 vs 10/12. FN under any-fraud lens: CASE-CNP-0001 both modes. Thresholds identical between modes (disclosed 0.58→0.60 `high`-boundary history in README — do not claim thresholds were frozen pre-benchmark).
10. Close: *"Traditional systems see four weak signals. FraudShield Memory remembers that this exact sequence is a confirmed account-takeover playbook."*

**Reset demo state:** regenerate data (`--reset`) then reseed Meko if you promoted during rehearsals (promotions are one-way; v1 rehearsal-proofing: promote only what you mean to).


## Benchmark numbers (canonical, from `docs/benchmark_results.json`)
`bench-20261128T131308-audit-final` (seed 20261128): off 1.0 P / 1.0 R / 0.0 FPR / 0.30 cashout-stopped / 4.0-event delay — on 0.9091 P / 1.0 R / 0.0714 FPR / 1.00 cashout-stopped / 3.0-event delay. Confusion matrices and per-case scores are in the JSON (computed by code, not hardcoded).
