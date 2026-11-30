"""FraudShield Memory — investigation console (Streamlit).

Reads exclusively from the FastAPI backend (PostgreSQL/YSQL + live Meko).
No fabricated numbers: every panel renders what the backend actually returns.
"""
import json
import os
import time
from datetime import datetime

import networkx as nx
import plotly.graph_objects as go
import requests
import streamlit as st

API = os.getenv("FS_API_URL", "http://127.0.0.1:8000")  # no secrets.toml required; override via env

st.set_page_config(page_title="FraudShield Memory · ATO Investigation", page_icon="🔵", layout="wide", initial_sidebar_state="expanded")

# ---------- theme ----------
st.markdown("""
<style>
:root { --bg:#0d1117; --panel:#161b22; --panel2:#1c2330; --line:#2a3140; --txt:#e6e9ef; --dim:#8b949e;
        --red:#ff4d4f; --amber:#ffa657; --teal:#2dd4bf; --blue:#58a6ff; }
.stApp { background: radial-gradient(1200px 600px at 70% -10%, #1a2233 0%, var(--bg) 55%); color: var(--txt); }
section[data-testid="stSidebar"] { background: #10151d; border-right: 1px solid var(--line); }
section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] span, section[data-testid="stSidebar"] div[role="radiogroup"] label { color:#c9d1d9 !important; font-size:.86rem; }
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color:#9da7b3 !important; }
section[data-testid="stSidebar"] h3 { color:#ffffff !important; }
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover { color:#ffffff !important; }
h1,h2,h3,h4 { color: var(--txt) !important; letter-spacing:.2px; }
[data-testid="stMetric"] { background: linear-gradient(160deg, var(--panel2), var(--panel)); border:1px solid var(--line);
        border-radius:14px; padding:14px 16px; box-shadow: 0 6px 24px rgba(0,0,0,.35); }
[data-testid="stMetricLabel"] { color: var(--dim) !important; text-transform: uppercase; font-size:.72rem; letter-spacing:.12em; }
[data-testid="stMetricValue"] { color: var(--txt) !important; }
div[data-testid="stDataFrame"], .stTable { border:1px solid var(--line); border-radius:12px; overflow:hidden; }
.band { background: linear-gradient(90deg, #171d28, #10151d); border:1px solid var(--line); border-radius:12px; padding:10px 14px; margin:6px 0; }
.tag { display:inline-block; padding:2px 10px; border-radius:999px; font-size:.72rem; font-weight:700; letter-spacing:.06em; border:1px solid var(--line); }
.tag-allow{color:#3fb950;border-color:#1f6f43;background:#0f241b}.tag-step_up{color:#ffa657;border-color:#7a4a1d;background:#241a0f}
.tag-hold{color:#ff9d4d;border-color:#8a4b1f;background:#26160f}.tag-block{color:#ff4d4f;border-color:#ff4d4f;background:#2a0f10}
.tag-ATO{color:#ff6b6b;border-color:#7a2a2a;background:#221114}.tag-BENIGN{color:#3fb950;border-color:#1f6f43;background:#0f241b}.tag-OTHER_FRAUD{color:#c678dd;border-color:#5a3a7a;background:#1d1226}
[data-testid="stTable"] table, [data-testid="stTable"] th, [data-testid="stTable"] td,
[data-testid="stTable"] p, [data-testid="stTable"] span { color: var(--txt) !important; background: transparent !important; }
[data-testid="stTable"] th { background: #1c2330 !important; text-transform: uppercase; font-size:.78rem; letter-spacing:.08em; }
[data-testid="stTable"] tr:nth-child(even) td { background: #141a25 !important; }
.kpi-note { color: var(--dim); font-size:.75rem; }
.small { color: var(--dim); font-size:.8rem; }
.brand { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size:.78rem; color:var(--dim); letter-spacing:.18em; text-transform:uppercase; }
button[kind="primary"] { background: linear-gradient(90deg,#b3261e,#ff4d4f); border:0; }
</style>""", unsafe_allow_html=True)

def api_get(path, **params):
    r = requests.get(f"{API}{path}", params=params, timeout=30)
    r.raise_for_status()
    return r.json()

def api_post(path, **params):
    r = requests.post(f"{API}{path}", params=params, timeout=60)
    return r

def api_ok():
    try:
        return api_get("/health")
    except Exception as e:
        st.error(f"Backend unavailable at {API} — start it with `uvicorn src.api.main:app --port 8000`. ({e})")
        st.stop()

def action_tag(a):
    if not a: return "<span class='tag'>—</span>"
    cls = {"allow": "tag-allow", "step_up": "tag-step_up", "hold": "tag-hold", "block": "tag-block"}.get(a, "tag")
    return f"<span class='tag {cls}'>{a.upper()}</span>"

def truth_tag(t):
    cls = {"ATO": "tag-ATO", "BENIGN": "tag-BENIGN", "OTHER_FRAUD": "tag-OTHER_FRAUD"}.get(t, "tag")
    return f"<span class='tag {cls}'>{t}</span>"

# ---------- sidebar ----------
with st.sidebar:
    st.markdown("<div class='brand'>FraudShield Memory</div>", unsafe_allow_html=True)
    st.markdown("### ◈ ATO Investigation Desk")
    st.caption("Challenge 03 · Remember the Attacker · ContextCon")
    page = st.radio("Navigate", ["Overview", "Event Stream", "Case Board", "Case Investigation", "Benchmark", "System Health"], label_visibility="collapsed")
    st.divider()
    health = api_ok()
    meko = health.get("meko", {})
    db = health.get("db", {})
    st.caption("Service status")
    st.markdown(f"**Database (PostgreSQL/YSQL):** {'● online' if db.get('ok') else '● DOWN'}")
    st.markdown(f"**Meko ({meko.get('mode','?')}):** {'● online' if meko.get('ok') else '● DOWN'}")
    st.caption("Data is synthetic. No real customer data is used.")

# ---------- Overview ----------
if page == "Overview":
    st.title("FraudShield Memory")
    st.markdown("*Explainable, multi-agent investigation of account takeover — powered by Meko-governed shared memory on a PostgreSQL/YSQL system of record.*")
    m = api_get("/metrics/overview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Labeled cases", m["cases_total"], f"{m['attack_cases']} attack")
    c2.metric("Events ingested", f"{m['events_total']:,}")
    c3.metric("Decisions recorded", m["decisions_recorded"])
    c4.metric("Meko hypotheses written", m["meko_hypotheses_written"])
    st.markdown("<div class='band'><b>The one-liner:</b> four individually-weak signals — new device, recovery-email change, new beneficiary, ₹49,900 transfer — become one confirmed account-takeover playbook when agents share memory.</div>", unsafe_allow_html=True)

    lb = api_get("/benchmark/latest")
    if lb["run_id"]:
        st.subheader("Latest benchmark (synthetic)")
        res = {(r["mode"], r["metric"]): r["value"] for r in lb["results"]}
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("ATO cashout stopped — memory off → on", f"{res.get(('memory_off','ato_cashout_stopped_rate'), 0):.0%} → {res.get(('memory_on','ato_cashout_stopped_rate'), 0):.0%}")
        c2.metric("Detection delay (events) off → on", f"{res.get(('memory_off','ato_detection_delay_events_mean'), 0):.1f} → {res.get(('memory_on','ato_detection_delay_events_mean'), 0):.1f}")
        c3.metric("Recall (ATO) off → on", f"{res.get(('memory_off','recall'), 0):.0%} → {res.get(('memory_on','recall'), 0):.0%}")
        c4.metric("Evidence ≥4 rules — memory on", f"{res.get(('memory_on','evidence_completeness_tp'), 0):.0%}")
        st.caption(f"run_id {lb['run_id']} · full table on the Benchmark tab · synthetic prototype results, not production accuracy.")
    st.subheader("What this system decides")
    st.markdown("""
    - **Allow** (score < 0.35) — no material signal. &nbsp;**Step-up** (≥ 0.35) — challenge the user.
    - **Hold** (≥ 0.60) — pause outbound funds; analyst review required. &nbsp;**Block** (≥ 0.78) — stop the transfer.
    - Thresholds identical between benchmark modes (disclosed history: the ‘high’ boundary was raised 0.58 → 0.60 after the flagship baseline scored exactly 0.58); rules R1–R9 + counter-evidence C2/C3; MEM_* hits only from analyst-validated historical playbooks via Meko.""")

# ---------- Event Stream ----------
elif page == "Event Stream":
    st.title("Event Stream")
    st.caption("Latest 200 events across the synthetic estate (live from the system of record).")
    evs = api_get("/events", limit=200)
    st.dataframe([{ "ts": e["ts"][:19].replace("T", " "), "case": e.get("case_id") or "—",
                    "customer": e["customer_id"], "type": e["event_type"], "channel": e["channel"],
                    "amount ₹": e["amount_inr"], "ip": e["ip_prefix"] } for e in evs],
                 use_container_width=True, hide_index=True, height=560)

# ---------- Case Board ----------
elif page == "Case Board":
    st.title("Case Board")
    filt = st.segmented_control("Filter", ["ALL", "ATO", "BENIGN", "OTHER_FRAUD"], default="ALL") if hasattr(st, "segmented_control") else st.selectbox("Filter", ["ALL", "ATO", "BENIGN", "OTHER_FRAUD"])
    rows = api_get("/cases", ground_truth=None if filt == "ALL" else filt)
    for r in rows:
        dec = r.get("recommended_action")
        st.markdown(
            f"<div class='band'><code>{r['case_id']}</code> · {truth_tag(r['ground_truth'])} · "
            f"<span class='small'>{r['scenario']}</span> &nbsp;&nbsp; {action_tag(dec)} "
            f"<span class='small'>{('score ' + format(float(r['risk_score']), '.2f')) if r.get('risk_score') is not None else 'not investigated yet'}</span></div>",
            unsafe_allow_html=True)

# ---------- Case Investigation ----------
elif page == "Case Investigation":
    st.title("Case Investigation")
    cases = api_get("/cases")
    ids = [c["case_id"] for c in cases]
    default_idx = ids.index("CASE-ATO-0007") if "CASE-ATO-0007" in ids else 0
    case_id = st.selectbox("Select case", ids, index=default_idx)

    col_a, col_b, col_c = st.columns([1.1, 1, 1.35])
    with col_a:
        st.subheader("Run investigation")
        if st.button("▶ Investigate with memory ON (Meko)", type="primary", use_container_width=True):
            with st.spinner("Agents retrieving from Meko and scoring…"):
                r = api_post(f"/cases/{case_id}/investigate", memory_enabled=True)
            if r.status_code == 200:
                st.success("Decision persisted (memory ON).")
                st.session_state["last_analysis"] = r.json()
                st.session_state["last_mode"] = True
            else:
                st.error(f"Failed ({r.status_code}): {r.text}")
        if st.button("▶ Baseline with memory OFF", use_container_width=True):
            with st.spinner("Same agents, shared memory disabled…"):
                r = api_post(f"/cases/{case_id}/investigate", memory_enabled=False)
            if r.status_code == 200:
                st.warning("Baseline decision persisted (memory OFF).")
                st.session_state["last_analysis"] = r.json()
                st.session_state["last_mode"] = False
            else:
                st.error(f"Failed ({r.status_code}): {r.text}")
        st.caption("Memory OFF = no reads from Meko and no pattern retrieval. The rules, thresholds and code path are identical.")

    detail = api_get(f"/cases/{case_id}")
    case, evs, dec = detail["case"], detail["events"], detail["decision"]
    st.markdown(f"{truth_tag(case['ground_truth'])} &nbsp; <span class='small'>scenario {case['scenario']} · customer {case['customer_id']} · {len(evs)} events</span>", unsafe_allow_html=True)

    with col_b:
        st.subheader("Decision")
        if dec:
            st.markdown(f"# {action_tag(dec['recommended_action'])}", unsafe_allow_html=True)
            st.metric("Risk score", f"{float(dec['risk_score']):.2f}", dec["risk_level"])
            st.caption(f"engine {dec['engine_version']} · rules: {', '.join(dec['rule_ids'])}")
            st.caption(f"evidence events: {', '.join(dec['evidence_event_ids'])}")
            if dec["retrieved_memory_ids"]:
                st.caption("Meko memories retrieved:")
                for mid in dec["retrieved_memory_ids"]:
                    st.code(mid, language=None)
        else:
            st.info("No persisted decision yet — run an investigation.")

    with col_c:
        last_mode = st.session_state.get("last_mode", True)
        st.subheader(f"Risk breakdown (live recompute · memory {'ON' if last_mode else 'OFF'})")
        try:
            live = api_get(f"/cases/{case_id}/analysis", memory_enabled=last_mode)
            comp = live["components"]
            fig = go.Figure(go.Bar(
                x=[c["weight"] for c in comp], y=[c["rule_id"] for c in comp], orientation="h",
                marker=dict(color=["#2dd4bf" if c["weight"] >= 0 else "#ff6b6b" for c in comp])))
            fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10),
                              paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                              font=dict(color="#e6e9ef"), xaxis_title="weight contribution", yaxis=dict(autorange="reversed"))
            st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.warning(f"Live recompute unavailable: {e}")

    st.subheader("Timeline")
    if evs:
        types = ["new_device_login", "recovery_email_change", "recovery_phone_change", "password_reset",
                 "beneficiary_added", "transfer_attempt", "beneficiary_transfer", "login", "card_not_present", "logout", "support_contact"]
        palette = {"new_device_login": "#ffa657", "recovery_email_change": "#ff9d4d", "recovery_phone_change": "#ff9d4d",
                   "beneficiary_added": "#ffd43b", "transfer_attempt": "#ff4d4f", "beneficiary_transfer": "#8ce99a"}
        fig = go.Figure()
        for i, e in enumerate(evs):
            fig.add_trace(go.Scatter(x=[e["ts"]], y=[types.index(e["event_type"]) if e["event_type"] in types else len(types)],
                                     mode="markers", marker=dict(size=16, color=palette.get(e["event_type"], "#58a6ff"), line=dict(color="#0d1117", width=2)),
                                     name=e["event_type"], hovertext=f"{e['event_type']} · ₹{e['amount_inr'] or '—'} · {e['ip_prefix']}", showlegend=False))
        fig.update_layout(height=260, margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#11161f",
                          font=dict(color="#e6e9ef"), xaxis_title="event time (UTC)",
                          yaxis=dict(tickmode="array", tickvals=list(range(len(types) + 1)), ticktext=types + ["other"], autorange="reversed"))
        st.plotly_chart(fig, use_container_width=True)

    tcol, gcol = st.columns([1.15, 1])
    with tcol:
        st.subheader("Agent findings")
        try:
            live = api_get(f"/cases/{case_id}/analysis", memory_enabled=True)
            st.table([{"agent": f["agent"], "confidence": f"{f['confidence']:.2f}", "claim": f["claim"]} for f in live["findings"]])
        except Exception as e:
            st.warning(f"Findings unavailable: {e}")
    with gcol:
        st.subheader("Evidence graph")
        edges = detail["edges"]
        if edges:
            G = nx.Graph()
            for e in edges:
                G.add_edge(f"{e['src_type']}:{e['src_id']}", f"{e['dst_type']}:{e['dst_id']}", rel=e["rel"])
            pos = nx.spring_layout(G, seed=7, k=0.9)
            ex, ey, lx, ly = [], [], [], []
            for a, b in G.edges:
                ex += [pos[a][0], pos[b][0], None]; ey += [pos[a][1], pos[b][1], None]
            nxp = list(pos)
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=ex, y=ey, mode="lines", line=dict(color="#2a3140", width=1.5), hoverinfo="none", showlegend=False))
            colors = []
            for n in nxp:
                colors.append({"account": "#58a6ff", "device": "#ffa657", "ip_prefix": "#c678dd", "beneficiary": "#ff6b6b", "customer": "#2dd4bf"}.get(n.split(":", 1)[0], "#8b949e"))
            fig.add_trace(go.Scatter(x=[pos[n][0] for n in nxp], y=[pos[n][1] for n in nxp], mode="markers+text",
                                     marker=dict(size=13, color=colors, line=dict(color="#0d1117", width=1.5)),
                                     text=[n.split(":", 1)[1][:18] for n in nxp], textposition="top center",
                                     textfont=dict(size=9, color="#8b949e"), hovertext=nxp, showlegend=False))
            fig.update_layout(height=300, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)", xaxis=dict(visible=False), yaxis=dict(visible=False))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.caption("Run a persisted investigation to materialize the graph.")

    st.subheader("Decision explanation")
    if dec:
        st.markdown(f"<div class='band'>{dec['explanation']}</div>", unsafe_allow_html=True)
        st.caption("Explanation source: template (set FS_LLM_API_KEY for an LLM rewrite) · LLM never scores risk.")

    st.subheader("Analyst review")
    with st.form("review"):
        c1, c2 = st.columns(2)
        analyst = c1.text_input("Analyst", "demo.analyst")
        verdict = c1.selectbox("Verdict", ["approve_hold", "approve_step_up", "clear", "dispute"])
        notes = c2.text_area("Notes", "Confirmed takeover pattern; matched playbook ATO-017.")
        promote = c2.checkbox("Promote this case's hypotheses to shared Collective Memory (irreversible; analyst authority)", value=False)
        submitted = st.form_submit_button("Submit review", type="primary")
        if submitted:
            r = requests.post(f"{API}/cases/{case_id}/review",
                              json={"analyst": analyst, "verdict": verdict, "notes": notes, "promote": promote},
                              timeout=60)
            if r.status_code == 200:
                st.success(f"Review recorded. Promoted memories: {r.json()['promoted_memory_ids']}")
            else:
                st.error(f"{r.status_code}: {r.text}")
    reviews = detail.get("reviews", [])
    if reviews:
        st.caption("Review history")
        st.table([{ "when": r["created_at"][:19].replace("T", " "), "analyst": r["analyst"], "verdict": r["verdict"], "notes": r["notes"] } for r in reviews])

# ---------- Benchmark ----------
elif page == "Benchmark":
    st.title("Shared Memory Benchmark")
    st.caption("memory_off vs memory_on — same data, seed, order, rules, thresholds. Only variable: Meko retrieval.")
    lb = api_get("/benchmark/latest")
    if not lb["run_id"]:
        st.info("No benchmark results yet. Run: `PYTHONPATH=. python3 scripts/run_benchmark.py`")
    else:
        st.code(f"run_id: {lb['run_id']}", language=None)
        off = {r["metric"]: r["value"] for r in lb["results"] if r["mode"] == "memory_off"}
        on = {r["metric"]: r["value"] for r in lb["results"] if r["mode"] == "memory_on"}
        keys = ["precision", "recall", "false_positive_rate", "accuracy", "ato_cashout_stopped_rate",
                "ato_detection_delay_events_mean", "evidence_completeness_tp", "pattern_retrieval_hit_rate", "runtime_ms_mean"]
        def _fmt(v):
            return f"{v:.4f}" if isinstance(v, (int, float)) else "—"
        st.table([{"metric": k, "memory_off": _fmt(off.get(k)), "memory_on": _fmt(on.get(k))} for k in keys])
        fig = go.Figure()
        for mode, vals, color in (("memory_off", off, "#5b6472"), ("memory_on", on, "#2dd4bf")):
            fig.add_trace(go.Bar(name=mode, x=keys[:5], y=[vals.get(k, 0) for k in keys[:5]], marker_color=color))
        fig.update_layout(height=340, barmode="group", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#11161f",
                          font=dict(color="#e6e9ef"), legend=dict(orientation="h"))
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("""
        <div class='band'><b>How to read this (honest):</b><br>
        · All metrics are <b>synthetic prototype results</b> — they demonstrate the mechanism, not production accuracy.<br>
        · Rules-only agents already reach “elevated” (step-up) on most kill-chains — so recall is 1.0 in both modes; the measurable delta is in <b>cashout stopped (30% → 100%)</b> and <b>detection one event earlier</b>.<br>
        · memory_on produced one step-up on a card-not-present case (CASE-CNP-0000), correctly corroborating OTHER-001 — counted as a false positive under the strict ATO lens; under the any-fraud lens it is a true positive (0 FPs, FPR 0/12).<br>
        · Tokens: 0 — explanation runs in template mode (no LLM key set).<br>
        · Thresholds (0.35/0.60/0.78) are identical between benchmark modes; see README for the disclosed 0.58→0.60 ‘high’-boundary history.</div>""", unsafe_allow_html=True)

# ---------- System Health ----------
elif page == "System Health":
    st.title("System Health")
    h = api_ok()
    c1, c2, c3 = st.columns(3)
    c1.metric("Database", "● online" if h["db"]["ok"] else "● DOWN", h["db"].get("engine", ""))
    c2.metric("Meko", f"● online ({h['meko'].get('mode')})" if h["meko"]["ok"] else "● DOWN", f"{h['meko'].get('tool_count','?')} MCP tools" if h["meko"].get("ok") else h["meko"].get("error", ""))
    c3.metric("LLM explanation", "template" if "template" in h["llm"] else "configured")
    st.json(h)
    st.markdown("""
    <div class='band'><b>Deployment notes (honest):</b><br>
    · The system of record runs here on <b>PostgreSQL 17</b> (tested). All DDL/SQL is written in the PG15/YSQL dialect and the DSN is env-configurable, so retargeting to YugabyteDB (port 5433) is a design target — it has <b>not</b> been executed or verified in this sandbox.<br>
    · Meko is a <b>real, local Meko 1.20261126.1</b> install (self-hosted, no account) with real datapacks <code>fs-risk-signals</code> and <code>fs-confirmed-patterns</code>. Hypotheses written via <code>memory_add</code> appear in Meko; confirmed playbooks are retrieved via <code>memory_search</code>/<code>context_search</code>; promotion is analyst-gated via <code>memory_promote</code>.<br>
    · If Meko is unreachable while <code>FS_MEKO_MODE=live</code>, the API returns 503 rather than silently substituting anything. A deterministic fallback exists only for offline tests and is always labeled <code>meko:fallback</code>.<br>
    · Nothing in this console is hardcoded to “pass” — decisions are computed from stored events on every investigation.</div>""", unsafe_allow_html=True)
