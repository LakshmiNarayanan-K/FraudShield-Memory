# Memory governance & analyst workflow

FraudShield Memory's memory system is **governed, not autonomous**. The design splits memory into two trust tiers and puts a human at the boundary between them.

## Two trust tiers

1. **`fs-risk-signals` — hypotheses.** Written automatically (memory-ON, persisted runs only) for any finding with confidence ≥ 0.5. Content is always tagged `status hypothesis; NOT analyst-verified`. These are *claims*, useful as an organizational memory of what agents saw — never as evidence for a decision, never promoted by agents.
2. **`fs-confirmed-patterns` — confirmed playbooks.** Analyst-approved cards (e.g. ATO-017). Retrieved live during investigations; used for corroboration and to attach `retrieved_memory_ids` to the decision. The scoring weight still comes from the deterministic registry match (see `methodology.md`), not from Meko.

## The analyst gate

`POST /cases/{case_id}/review` (`src/api/main.py`) is the **only** path that can promote memories to Meko Collective Memory:

- Input: `analyst` (free-text identity), `verdict` (`approve_hold` | `approve_step_up` | `clear` | `dispute`), `notes`, `promote` (default **false**).
- If `promote=true`: fetches all recorded, non-null Meko hypothesis IDs for the case from `memory_ingestion_log`; if none exist → HTTP 409; else calls `memory_promote(ids, fs-risk-signals…)` as `fraudshield:analyst:<name>` and writes a curated analyst-approved card into `fs-confirmed-patterns`.
- Promotion failure → 503; the failure is audited; no silent success.
- Every review is recorded in `analyst_reviews` and `audit_log` (`governance` actor namespace).

**No agent can invoke `memory_promote`.** `src/detection/pipeline.py` documents this explicitly: promotion to collective memory is NOT part of the investigation pipeline. `tests/test_governance.py` enforces that the promotion path requires the analyst review endpoint.

## What "promote" means operationally

Promotion is **one-way and irreversible** in Meko — it copies verified hypotheses into the shared Collective Memory used across teams. Therefore:

- The UI checkbox (`Promote this case's hypotheses …`) defaults to **unchecked** in every screenshot, script and test in this repository.
- The promotion flow has been **wired and tested but deliberately never executed** against the live Meko instance. Executing it requires separate, explicit owner approval.
- Even with promotion, `fs-confirmed-patterns` curation remains manual (curated card text), keeping provenance (`memory_ingestion_log`) traceable.

## Kill-switch

The practical human kill-switch is the analyst review gate: every recommended action is advisory; `hold`/`block` do not touch any payment rail. An analyst can `clear` or `dispute` any decision; notes are mandatory in practice (free-text field, may be empty — tracked as a known sharp edge).

## Audit & observability

- `audit_log`: every decision recorded, hypothesis write (and failure), governance action, benchmark completion — actor-namespaced and timestamped.
- `evidence_refs`: kind-tagged (`event` | `memory` | `rule`) references backing each decision.
- `memory_ingestion_log`: what was written to Meko, when, from which case, which claim hash.
