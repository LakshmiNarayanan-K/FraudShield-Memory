# Database & memory design

## System of record — PostgreSQL (PG15 dialect; YSQL-targeted, unverified)

Schema: `src/database/schema.sql` (idempotent `CREATE TABLE IF NOT EXISTS`).
Access layer: `src/database/db.py` (psycopg2; `connect/fetch_all/fetch_one/insert/aud`).
All SQL is written in the PostgreSQL-15-compatible subset that YugabyteDB YSQL also supports; **PostgreSQL 17 is what actually runs in the verified environment. YugabyteDB has never been executed** — see `limitations.md`.

| Table | Purpose |
|---|---|
| customers | 34 synthetic customers (segments, risk tiers, home city/country) |
| accounts | Synthetic accounts per customer (balances, opening dates) |
| devices | First/last seen fingerprints per customer |
| beneficiaries | Payees added by customers (account_last4, bank) |
| cases | 24 labeled investigation scenarios (`ato_kill_chain`, …) with `ground_truth` ∈ {ATO, BENIGN, OTHER_FRAUD} |
| events | 1,041 synthetic events; typed (`login`, `new_device_login`, `recovery_email_change`, `beneficiary_added`, `transfer_attempt`, `card_not_present`, …), UTC timestamps, pseudonymous `ip_prefix` (first 3 octets), `amount_inr` nullable |
| fraud_patterns | Curated registry; `ATO-017` etc., `status='confirmed'`, `required_signals TEXT[]`, ordered `sequence JSONB` |
| graph_edges | Persisted entity edges per case (customer↔device↔account↔ip↔beneficiary) for visualization |
| decisions | One row per case (UNIQUE case_id, upsert on re-investigation); score/level/action, rule_ids, evidence_event_ids, retrieved_memory_ids, explanation, engine_version |
| evidence_refs | Per-decision refs of kind `event` / `memory` / `rule` — the audit trail ("why this decision") |
| analyst_reviews | Human verdicts (`approve_hold` / `approve_step_up` / `clear` / `dispute`) + analyst-gated promoted_memory_ids |
| memory_ingestion_log | `(case_id, claim_hash, datapack)` unique — prevents repeat Meko `memory_add`; stores returned memory IDs |
| audit_log | Append-only actor/action/detail journal (pipeline, governance, benchmark runs) |
| benchmark_results | Machine-written metrics per `run_id`; the current DB holds the canonical run `bench-20261128T131308-audit-final` (21 rows) |

## Shared memory — Meko (local, self-hosted 1.20261126.1)

Meko is an MCP-over-HTTP server at `MEKO_MCP_URL` (default `http://127.0.0.1:7777/mcp`), spoken via JSON-RPC 2.0 with a Bearer token (`MEKO_TOKEN`, or `meko token` on the local machine). Client: `src/memory/meko_client.py`.

Two datapacks:

| Datapack | Role | Content |
|---|---|---|
| `fs-risk-signals` | **Hypotheses** — unverified, case-scoped | Written automatically on persisted memory-ON runs (`memory_add`, confidence ≥ 0.5, deduped by claim hash). Never trusted for scoring weight, never promoted without analyst action. |
| `fs-confirmed-patterns` | **Confirmed playbooks** — curated | ATO-017-style cards; retrieved via `memory_search` during investigations; contributes `retrieved_memory_ids` and corroboration. |

Retrieval flow (`historical_memory` agent): semantic `memory_search` on `fs-confirmed-patterns` with the case's distinct event types → candidate IDs attached to the finding (provenance only). **The decision weight comes from the deterministic ordered signal-overlap match against the `fraud_patterns` registry** — Meko cannot inflate a score on its own.

Write paths (all explicit, none silent):

1. `POST /cases/{id}/investigate` → persisted decision + evidence refs + graph edges + audit row; memory hypothesis writes (deduped) only when `memory_enabled && record_meko`.
2. `POST /cases/{id}/review` with `promote=true` → analyst-triggered `memory_promote` of that case's recorded hypothesis IDs + a curated analyst-approved card into `fs-confirmed-patterns`. **This is the only promotion path; it is one-way in Meko and has never been executed in this project.**

### Failure contract

`FS_MEKO_MODE=live` + Meko unreachable ⇒ the client raises `MekoUnavailable` → API returns **503** (analysis) or the review call fails with 503. Nothing substitutes silently. A deterministic stand-in exists **only** for offline tests (`FS_MEKO_MODE=fallback`) and is always labeled `meko:fallback` in outputs.

### Known Meko sharp edges (by design or platform gaps)

- No server-side dedup on `memory_add` → client-side claim hashing + `memory_ingestion_log`.
- `memory_search` has no metadata filter → provenance post-filtered client-side.
- Docs claim 23 MCP tools; the running server reports **40** — the server is authoritative; discrepancy flagged.
- Promotion is one-way; there is no "unpromote". The analyst gate therefore defaults to **unchecked** in every UI path and test.
