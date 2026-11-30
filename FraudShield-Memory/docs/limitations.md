# Known limitations & roadmap

This project is a **working synthetic prototype**. The same disclosures appear in the README, the architecture doc, the console's System Health tab, and the deck.

## VERIFIED (by execution)

- PostgreSQL 17 (local, Debian): all schema DDL and queries executed for real.
- Local Meko 1.20261126.1 (self-hosted): real `memory_add` / `memory_search` / `memory_get_by_id` round-trips; real memory IDs retrieved during investigations (flagship IDs `2a42b4b7-…`, `2bc011ef-…`, `6249251b-…`).
- 24/24 pytest passing (2026-11-28 and re-verified 2026-11-30).
- Canonical benchmark `bench-20261128T131308-audit-final`; outcome-level metrics reproduced bit-identically (2026-11-30 re-check; latency excluded) without touching the artifact.
- API `/health` (db ok · Meko live · 40 tools) and console HTTP 200; console rendered in headless Chromium.

## NOT VERIFIED — do not claim otherwise

1. **YugabyteDB / YSQL (port 5433) was never executed.** Schema/queries are written for the PG15 dialect YSQL speaks; compatibility is a design target, not a measurement. Unverified: `ON CONFLICT … DO UPDATE`, `count(*) FILTER (WHERE …)`, `BIGSERIAL`, `JSONB`, `TEXT[]`, `now()`, concurrent transaction behavior.
2. **Meko Cloud was never tested** — local self-hosted only. (Server reports 40 MCP tools; docs claim 23; the server is authoritative.)
3. **The LLM explanation path was never exercised** — no API key; explanations are the deterministic template, **0 LLM tokens**; the template never fabricates facts.
4. **Real-world fraud performance is unproven** — synthetic corpus, n = 24 (10 ATO).
5. **Recall parity 1.0/1.0** — no recall gain from memory on this corpus; the gains are cashout interception (0.30→1.00) and one event of detection delay (4.0→3.0).
6. **Detection delay is conditional** — undefined for ATO cases that never reach hold/block (7/10 under memory_off).
7. **Promotion to Meko Collective Memory was never executed** — wired, tested, deliberately gated (one-way, irreversible); requires separate explicit owner approval.
8. **No payment-rail integration** — `hold`/`block` are advisory; nothing is enforced downstream in this prototype.
9. **No API/console authentication** — the analyst identity is an honor-system form field; network-level trust only.

## Known defects found & fixed (disclosed)

- 2026-11-28: `StreamlitSecretNotFoundError` crashed every console page load (`/healthz` still returned 200, masking it). Found via headless-Chromium render; fixed by reading `FS_API_URL` from the environment. Scoring logic unchanged.

## Known sharp edges

- `memory_search` has no metadata filter (provenance post-filtered client-side); `memory_add` has no server-side dedup (claim-hash + `memory_ingestion_log`).
- `/cases/{id}/review?promote=true` promotes **all** recorded hypothesis IDs for the case (coarse, explicit gate — no per-ID selection).
- Detection delay = prefix index to first hold/block, not wall-clock.
- Strict-ATO FPR delta (0.0 → 0.0714) is exactly CASE-CNP-0000 at step_up; disclosed everywhere.
- `high` threshold raised 0.58 → 0.60 during development; disclosed.
- The demo video delivers real narration; the older screen-cast in `submission/` is silent.

## Roadmap (ordered)

1. Retarget to YugabyteDB (YSQL :5433): `FRAUDSHIELD_DB_DSN`, re-run suite + benchmark, publish results.
2. Shadow mode on a real ATO stream (log decisions, enforce nothing, analysts grade).
3. Larger labeled corpus + adversarial red-team playbooks (device farms, mule chains, MFA fatigue).
4. Analyst-verified, batched, audited promotion pipeline (owner-approved `memory_promote`).
5. LLM narrative-quality eval vs template — never in the scoring path.
6. Operator hardening: SSO/RBAC, signed decision traces, alerting — before any pilot.
