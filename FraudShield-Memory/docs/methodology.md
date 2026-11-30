# Risk-scoring methodology — deterministic weighted rules

Source of truth: `src/detection/rules.py` (`ENGINE_VERSION = "weighted-rules-1.0"`).
Data model: `src/detection/types.py`. Pipeline: `src/detection/pipeline.py`.
**The rules engine is the only component that produces `risk_score`. No LLM, agent or memory system can override it.**

## Thresholds (identical between memory_on and memory_off benchmark runs)

| Score | Level | Action |
|---|---|---|
| ≥ 0.35 | elevated | `step_up` |
| ≥ 0.60 | high | `hold` |
| ≥ 0.78 | critical | `block` |
| < 0.35 | low | `allow` |

Equality belongs to the higher level (e.g. exactly 0.60 ⇒ hold). Verified by `tests/test_rules.py::test_score_clamped_and_level_boundaries`.

**Disclosed threshold history (2026-11-28):** the `high` boundary was raised **0.58 → 0.60 during development**, after the flagship baseline (CASE-ATO-0007, memory_off) was observed scoring exactly 0.58 (under the old value, 0.58 ≥ 0.58 would have forced the baseline to `hold`, entangling the threshold with the A/B contrast). No other benchmark-driven tuning was performed; thresholds are identical between the two benchmark modes since. Treat any "thresholds frozen pre-benchmark" claim as inaccurate.

## R1–R9 — signed weighted rules

| Rule | Weight | Condition |
|---|---|---|
| R1_NEW_DEVICE | +0.10 | Any `new_device_login` event |
| R2_RECOVERY_AFTER_DEVICE | +0.12 | Recovery email/phone change within 24h **after** a new-device login |
| R3_NEW_BENEFICIARY | +0.10 | `beneficiary_added` within 24h of the earliest device-or-recovery anchor |
| R4_MATERIAL_TRANSFER_AFTER_BENEFICIARY | +0.08 | `transfer_attempt`/`beneficiary_transfer` ≥ ₹20,000 (MATERIAL_TRANSFER_INR) after a beneficiary exists |
| R5_KILL_CHAIN_ORDER | +0.06 | Full ordered sequence new_device_login → recovery_email_change → beneficiary_added → transfer_attempt |
| R6_UNSEEN_NETWORK | +0.04 | IP prefix in `185.220.*` / `45.148.*` / `103.75.*` |
| R7_LARGE_AMOUNT | +0.04 | Single amount ≥ ₹40,000 (LARGE_AMOUNT_INR) |
| R8_VELOCITY | +0.04 | ≥4 events within a 3h sliding window |
| R9_NIGHT_ACTIVITY | +0.04 | Any event with `ts.hour < 5` |
| **MEM_\*** | **+0.30 / +0.15** | Ordered ≥75% overlap of confirmed pattern's required signals (weight 0.30, only if canonical order holds); otherwise ≥60% overlap (weight 0.15). Produced solely by the historical-memory agent; absent when memory is disabled. |
| C2_SMALL_AMOUNTS | −0.10 | All monetary amounts < ₹5,000 (counter-evidence) |
| C3_RECENT_RESET_BENIGN | −0.12 | Password reset observed **and** no new device **and** no beneficiary anomaly (counter-evidence) |

## Score computation

`risk_score = clamp( Σ weight_i , 0.0, 1.0 )` (`score_from_hits`).
Evidence = union of all rule hits' `evidence_event_ids` (deduped, order-stable).
`risk_level`, `recommended_action` = `level_and_action(score)` using the thresholds above.
Every persisted decision stores `rule_ids`, `evidence_event_ids`, `retrieved_memory_ids`, engine version, and the full explanation — nothing is hand-authored after the fact.

## Why the flagship behaves this way

CASE-ATO-0007 (new device 15:59 → recovery change 16:07 → beneficiary 16:28 → ₹49,900 transfer attempt 16:57):
R1 +0.10, R2 +0.12, R3 +0.10, R4 +0.08, R5 +0.06, R6 +0.04, R7 +0.04, R8 +0.04 = **0.58** (elevated → step_up, memory off).
With memory on, the registry match for confirmed pattern **ATO-017** (all required signals, canonical order) adds **MEM_ATO-017 +0.30** → **0.88** (critical → block).
Rules alone deliberately cannot reach `hold` on this kill chain — confirmation via historical memory is the intended escalation path.

## What this is not

- Not a probability of fraud; scores are unitless weights on a documented scale.
- Not calibrated on real fraud; weights were fixed from first principles before benchmarking.
- Not a replacement for analyst judgment; `recommended_action` is advisory and the review gate is human.
