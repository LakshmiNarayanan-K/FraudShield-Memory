# Seven-agent architecture — responsibilities & interfaces

All agents implement `BaseAgent.run(case, events, ctx) -> AgentResult` (`src/agents/base.py`, `src/detection/types.py`).
An `AgentResult` carries `findings: list[Finding]`; a `Finding` carries `agent`, `claim`, `confidence` (0–1), `evidence_event_ids`, optional `weight_hint`, and `meta`.
Agents never write to the database or Meko directly; persistence is owned by `src/detection/pipeline.py` and the API layer.
Findings are advisory inputs — the **weighted rules engine** (`src/detection/rules.py`) is the only component that produces the risk score.

| # | Agent | Module | Emits | What it does |
|---|---|---|---|---|
| 1 | identity | `src/agents/identity.py` | findings | Recovery-contact change (email/phone) correlated against the first new-device login; flags standalone password resets with no contact-change escalation (0.30). |
| 2 | device_session | `src/agents/device_session.py` | findings | First-seen device on the account (0.80); events from synthetic foreign/unseen /24 prefixes `185.220.*`, `45.148.*`, `103.75.*` (0.72); velocity ≥4 events within 3h of case span (0.60). |
| 3 | payment | `src/agents/payment.py` | findings | New payee beneficiary created mid-session (0.78); transfer ≥ 8× customer baseline ticket (0.81); material transfer ≥ ₹20,000 (0.55). Baseline comes from the customer's non-case average (`avg_txn_inr`, default ₹1,200). |
| 4 | graph_correlation | `src/agents/graph_correlation.py` | findings + edges | Builds a networkx graph of events linked by shared device/account/IP/customer/beneficiary; a connected component of ≥3 suspicious-type events is one cluster (0.83). Also produces persistable entity edges (`customer→device`, `account→device`, `account→ip_prefix`, `account→beneficiary`) written to `graph_edges` on persisted runs. |
| 5 | historical_memory | `src/agents/historical_memory.py` | findings (+ retrieved memory IDs) | Two channels: (i) Meko `memory_search` over the confirmed-patterns datapack (`fs-confirmed-patterns`); (ii) deterministic **ordered** signal-overlap match against the `fraud_patterns` registry (`status='confirmed'`). Weight comes **only** from the registry match: ratio ≥ 0.75 **and** canonical order → +0.30 (`MEM_<code>`); ratio ≥ 0.60 → +0.15. Meko supplies corroboration (`meko_corroborated`) and `retrieved_memory_ids` — it never sizes the weight. No confirmed match ⇒ no memory hit. With `memory_enabled=False` it returns an empty result labeled `memory DISABLED (baseline)`. |
| 6 | risk_aggregator | `src/detection/rules.py` (`evaluate_rules`) | rule hits | Fuses agent-informed memory hits with R1–R9 + counter-evidence C2/C3 into signed weights; see `methodology.md`. Surfaced as the `risk_aggregator` stage in the pipeline; `agent_results` ordering `[identity, device_session, payment, graph_correlation, historical_memory]` is fixed in `pipeline._run_agents`. |
| 7 | explanation | `src/agents/explanation.py` | human-readable report | Renders the investigation summary. **Deterministic template by default** — no LLM call, 0 tokens. If `FS_LLM_API_KEY` is set, it POSTs a rewrite request to an OpenAI-compatible `/chat/completions` endpoint (temperature 0.2) asking to preserve every fact and ID verbatim; any failure falls back to the template with a `[LLM unavailable …]` suffix labeled `"template-fallback"`. The LLM never sees a blank canvas and never touches scoring — the decision is already computed before it runs. |

## Pipeline order

`investigate()` (`src/detection/pipeline.py`): load case bundle (case, events, confirmed patterns) → run the five analysis agents → map historical-memory findings with `weight_hint` into `MEM_*` rule hits → `evaluate_rules` → clamp score to [0,1] → `level_and_action` → build explanation → (optionally) persist decision + evidence refs + graph edges + audit row → (optionally) write deduped Meko **hypotheses** to `fs-risk-signals` (never promotion).

## Confidence vs weight

Agent `confidence` is a self-reported plausibility used for hypothesis ingestion (only findings with confidence ≥ 0.5 become Meko hypotheses, deduped via `memory_ingestion_log` claim hashes). Rule `weight` is what actually moves the decision score. The two are deliberately separate so a confident-sounding finding cannot move money without passing the rules engine.
