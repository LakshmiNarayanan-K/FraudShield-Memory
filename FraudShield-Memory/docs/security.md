# Security & privacy considerations

This is a **synthetic prototype**; it is not hardened for production. The list below states what exists, what does not, and what must happen before any real pilot.

## Secrets & configuration

- `.env` is git-ignored (`.env`, `.env.*` with `!.env.example`). `.env.example` is safe to publish (placeholder DSN, empty token/LLM key).
- `MEKO_TOKEN`: if empty, the app attempts `meko token` on the local machine (never logged). Meko tokens are Bearer tokens for the MCP endpoint; they grant full Meko read/write including **memory_promote** — treat them as root-equivalent for the memory layer.
- `FS_LLM_API_KEY`: optional; empty ⇒ no outbound LLM calls at all (template mode). Setting it sends the investigation summary (case ID, scenario, event-type list, score, action — **no PII beyond the synthetic corpus**) to the configured endpoint.
- Never commit DSNs, tokens, screenshots containing them, or `.env`. A credential sweep is part of the release checklist (`release_checklist.md`).
- DSN is referred to in docs/logs only as `FRAUDSHIELD_DB_DSN`; full DSNs never appear in this repository's documentation.

## Data protection

- **All data is synthetic.** No real customer data, PANs, or account numbers exist in `data/synthetic_snapshot.json`, the database, or the screenshots. IP prefixes are first-3-octet pseudonyms; beneficiary accounts are last-4.
- Timestamps are UTC; no locale-sensitive parsing.
- `data/generated/` (if used) and `*.db`/`*.sqlite` are git-ignored.

## Access control (gaps, stated)

- **No authentication/authorization** on the API or console in this prototype. Anyone who can reach `:8000` or `:8501` can run investigations, persist decisions, and submit analyst reviews.
- The `analyst` field is an honor-system string; there is no RBAC, SSO, or session.
- Audit log (`audit_log`) is append-only by convention in code but is ordinary DB rows — no tamper-evidence.
- Before any pilot: put the API behind SSO/RBAC, sign or hash-chain decision traces, alert on audit-log gaps, and scope the Meko token minimally.

## Memory-layer risks

- `memory_add` / `memory_promote` are powerful: a poisoned hypothesis that reaches collective memory can skew every future investigation *it matches*. Mitigations present: hypotheses are never auto-promoted; the registry match (not Meko content) drives the score weight; promotion is analyst-only, default-unchecked, and has never been executed here.
- A poisoned `fraud_patterns` registry row would likewise skew scores — it is ordinary DB data; protect it with least-privilege DB credentials.

## Failure behavior

- Meko down + `FS_MEKO_MODE=live` → HTTP 503, no silent degradation.
- DB down → `/health` reports `db.ok=false`; investigations fail loudly (connection error), never fabricated results.
- Review promotion failure → 503 + audit row; the review is not half-recorded as "promoted".

## What would be needed for production

SSO/RBAC on API+console · network isolation · secrets in a vault (not `.env`) · TLS everywhere · token scoping for Meko · DB least-privilege (app user without DDL rights) · encrypted backups · signed audit trail · retention policy · DPIA review · incident runbooks. None of these exist yet; see `limitations.md` roadmap items 2 and 6.
