#!/usr/bin/env python3
"""Generate submission/architecture.png — the FraudShield Memory system diagram.
Dark theme, matches the console. All labels are accurate to the implementation."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

BG = "#0d1117"
PANEL = "#161b22"
PANEL2 = "#1c2330"
LINE = "#2a3140"
TXT = "#e6e9ef"
DIM = "#9da7b3"
TEAL = "#2dd4bf"
GOLD = "#ffd43b"
RED = "#ff4d4f"
BLUE = "#58a6ff"
GREEN = "#3fb950"

fig, ax = plt.subplots(figsize=(20, 12.5), dpi=100)
fig.patch.set_facecolor(BG)
ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")

def box(x, y, w, h, title, lines, edge=TEAL, fill=PANEL, title_size=13, body_size=10.5, title_color=TEAL, line_gap=3.1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=1.2",
                                linewidth=1.6, edgecolor=edge, facecolor=fill, zorder=3))
    ty = y + h - 2.2
    ax.text(x + w / 2, ty, title, ha="center", va="center", fontsize=title_size,
            fontweight="bold", color=title_color, zorder=4, family="DejaVu Sans")
    for i, ln in enumerate(lines):
        ax.text(x + w / 2, ty - (i + 1) * line_gap, ln, ha="center", va="center",
                fontsize=body_size, color=TXT, zorder=4, family="DejaVu Sans")

def arrow(x1, y1, x2, y2, color=DIM, lw=2.2, style="-"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=22,
                                 linewidth=lw, color=color, linestyle=style, zorder=2))

def label(x, y, text, color=DIM, size=10):
    ax.text(x, y, text, ha="center", va="center", fontsize=size, color=color, style="italic", zorder=4)

# ---------- title band ----------
ax.text(50, 97.5, "FRAUDSHIELD MEMORY — SYSTEM ARCHITECTURE", ha="center", va="center",
        fontsize=20, fontweight="bold", color=TXT)
ax.text(50, 93.2, "Explainable multi-agent ATO investigation · Meko-governed shared memory · deterministic rules · human-in-the-loop",
        ha="center", va="center", fontsize=11.5, color=DIM)

# ---------- top row: console + API ----------
box(3, 74, 27, 13, "FRAUD CONSOLE (Streamlit)", [
    "Overview · Event Stream · Case Board",
    "Case Investigation · Benchmark · System Health",
    "no fabricated numbers — live from the API",
], edge=BLUE, title_color=BLUE)
box(37, 74, 26, 13, "API (FastAPI)", [
    "/cases · /investigate · /analysis",
    "/review (analyst gate) · /benchmark/latest",
    "/health · /metrics/overview",
], edge=BLUE, title_color=BLUE)
arrow(30.2, 80.5, 36.8, 80.5, BLUE)
label(33.5, 83.5, "HTTPS", BLUE, 9)
box(66, 72.5, 31, 14.5, "ANALYST GATE  (human-in-the-loop)", [
    "via console → POST /cases/{id}/review",
    "verdict · override · explicit promote opt-in",
    "agents NEVER promote — memory_promote is one-way",
], edge=GREEN, title_color=GREEN, title_size=11, body_size=9, line_gap=2.75)

# ---------- agents row ----------
agent_w = 11.6
agents = [
    ("identity", "recovery-contact\nchange vs new device"),
    ("device_session", "unseen device,\nvelocity, geo"),
    ("payment", "new beneficiary,\namount vs ticket"),
    ("graph_correlation", "cluster: device↔IP\n↔beneficiary"),
    ("historical_memory", "Meko retrieval of\nconfirmed playbooks"),
    ("risk_aggregator", "signed weighted\nfusion of findings"),
    ("explanation", "plain-language trace;\nLLM never scores"),
]
ax_x = 3.5
for name, desc in agents:
    box(ax_x, 52, agent_w, 13.5, name.upper(), [desc], edge=TEAL,
        fill=PANEL2, title_size=9.5, body_size=8.7, title_color=TEAL)
    ax_x += agent_w + 1.75
arrow(50, 74, 50, 66.2, BLUE)
arrow(50, 51.8, 50, 46.5, TEAL)
label(33.5, 49.3, "agent findings → weighted rules", TEAL, 9)

# ---------- rules engine ----------
box(18, 33.5, 64, 12.5, "DETERMINISTIC RULES ENGINE  (src/detection/rules.py)", [
    "R1–R9 signed weights · counter-evidence C2 (−0.10) · C3 (−0.12)",
    "thresholds ≥0.35 step_up · ≥0.60 hold · ≥0.78 block   (equality inclusive)",
    "MEM_* hits only from analyst-validated Meko playbooks  ·  engine weighted-rules-1.0",
], edge=GOLD, title_color=GOLD)

# ---------- decision ----------
box(30, 17.5, 40, 10, "DECISION + EXPLANATION", [
    "allow / step_up / hold / block  ·  risk_score 0–1  ·  rule_ids · evidence_event_ids",
    "template explanation (LLM optional — never scores)  ·  fully auditable decision trace",
], edge=RED, title_color="#ff8787")
arrow(50, 33.4, 50, 27.9, GOLD)

# ---------- system of record (bottom-left) ----------
box(3, 1.5, 43, 15.2, "SYSTEM OF RECORD — PostgreSQL 17  (YSQL-compatible SQL)", [
    "customers · accounts · devices · beneficiaries",
    "events · cases · decisions · evidence_refs · graph_edges",
    "analyst_reviews · audit_log · memory_ingestion_log",
    "34 customers · 1,041 events · 24 cases (10 ATO, 12 BENIGN, 2 OTHER_FRAUD)",
], edge=BLUE, title_color=BLUE, line_gap=2.75)
arrow(36, 33.4, 28, 14.6, BLUE)
label(25.5, 24, "persist decisions", BLUE, 9)

# ---------- Meko (bottom-right) ----------
box(53, 1.5, 44, 15.2, "MEKO — GOVERNED SHARED MEMORY", [
    "datapack fs-risk-signals   · agent hypotheses (status=hypothesis, deduped)",
    "datapack fs-confirmed-patterns · ATO-017 · ATO-104 · OTHER-001",
    "promotion gate: analyst only (memory_promote · one-way · irreversible)",
], edge=GOLD, title_color=GOLD)
arrow(74, 33.4, 76, 14.6, GOLD)
label(78.5, 24, "read / write hypotheses", GOLD, 9)

# ---------- retrieval edge (historical_memory agent <-> meko) ----------
arrow(65, 52, 90, 14.8, TEAL, style="--", lw=1.8)
label(78.5, 33, "memory_search /", TEAL, 8.5)
label(78.5, 29.5, "context_search", TEAL, 8.5)

# ---------- benchmark harness (left side) ----------
box(3, 33.5, 12, 12.5, "BENCHMARK\nHARNESS", [
    "A/B memory", "on / off", "same seed", "code-generated",
], edge=DIM, title_color=TXT, title_size=11, body_size=9)
arrow(15.2, 40, 17.8, 40, DIM)

plt.tight_layout(pad=0.4)
plt.savefig("/home/user/FraudShield-Memory/submission/architecture.png", facecolor=BG, bbox_inches="tight")
plt.savefig("/home/user/FraudShield-Memory/submission/architecture.svg", facecolor=BG, bbox_inches="tight")
print("architecture.png + architecture.svg written")
