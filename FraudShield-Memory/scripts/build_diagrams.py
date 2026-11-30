#!/usr/bin/env python3
"""Generate the six architecture diagrams into architecture/ as editable SVG + 1920x1080 PNG.
Deterministic; no external assets. Technical content mirrors src/ and docs/ — update both together."""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import matplotlib as mpl

OUT = Path(__file__).resolve().parents[1] / "architecture"
OUT.mkdir(exist_ok=True)

NAVY, NAVY2 = "#0f1b2d", "#16233a"
PANEL, PANEL2 = "#1c2a44", "#22314e"
TEAL, GOLD, RED, GREEN, BLUE, DIM, WHITE = "#2dd4bf", "#ffd43b", "#ff6b6b", "#51cf66", "#58a6ff", "#9aa7bd", "#e6e9ef"

mpl.rcParams["font.family"] = "DejaVu Sans"

def fig(title, subtitle=None):
    f, ax = plt.subplots(figsize=(12.8, 7.2))
    ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")
    ax.set_facecolor(NAVY); f.patch.set_facecolor(NAVY)
    ax.text(3, 94.5, title, color=WHITE, fontsize=19, fontweight="bold", va="center")
    ax.text(3, 89.3, subtitle or "", color=TEAL, fontsize=9.5, va="center")
    ax.plot([3, 97], [86.5, 86.5], color=GOLD, lw=2.5)
    return f, ax

def box(ax, x, y, w, h, text, fc=PANEL, ec=BLUE, lw=1.6, tc=WHITE, fs=8.5, bold=False, lines=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=1.6",
                                fc=fc, ec=ec, lw=lw))
    if lines:
        ax.text(x + w / 2, y + h / 2, lines, color=tc, fontsize=fs, ha="center", va="center",
                fontweight="bold" if bold else "normal", linespacing=1.25)
    else:
        ax.text(x + w / 2, y + h / 2, text, color=tc, fontsize=fs, ha="center", va="center",
                fontweight="bold" if bold else "normal", wrap=True, linespacing=1.25)

def arrow(ax, x1, y1, x2, y2, color=GOLD, lw=2.2, style="-|>", ms=18):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=ms,
                                 color=color, lw=lw, shrinkA=2, shrinkB=2))

def note(ax, x, y, text, color=DIM, fs=7.0, ha="left", style="italic"):
    ax.text(x, y, text, color=color, fontsize=fs, ha=ha, va="center", style=style, linespacing=1.3)

def save(f, name):
    f.savefig(OUT / f"{name}.svg", bbox_inches="tight", facecolor=NAVY)
    f.savefig(OUT / f"{name}.png", bbox_inches="tight", facecolor=NAVY, dpi=150)
    plt.close(f)
    print("wrote", name)

# ---------------- 1. overall architecture ----------------
f, ax = fig("FraudShield Memory — system architecture",
            "Deterministic agents + governed Meko memory · PostgreSQL system of record · fail-loud failure contract")
box(ax, 2, 58.5, 17, 20.5, "", fc=NAVY2, ec=DIM, lw=1.2); note(ax, 3.1, 74.6, "SYNTHETIC INPUT", GOLD, 7.5, style="normal")
box(ax, 3, 61.5, 15, 9, "Event stream\n(cases · events)", fs=8, ec=DIM, tc=DIM)
box(ax, 24, 60, 20, 6.5, "FastAPI gateway\n:8000 · /investigate", fs=8, ec=BLUE, bold=True)
box(ax, 50, 60, 46, 6.5, "PostgreSQL — system of record\ncustomers · accounts · devices · cases · events · patterns · decisions", fs=7.5, ec=GREEN)
arrow(ax, 18.6, 63, 23.5, 63); arrow(ax, 44.7, 63, 49.5, 63)
# agent layer
box(ax, 24, 34, 34, 17, "", fc=NAVY2, ec=TEAL, lw=1.4); note(ax, 25, 48.2, "AGENT LAYER (deterministic orchestrator)", TEAL, 7.5, style="normal")
agent_txt = "identity · device_session · payment\ngraph_correlation (networkx)\nhistorical_memory ──► Meko MCP"
box(ax, 26, 36, 30, 9.5, agent_txt, fs=8.5, ec=TEAL)
arrow(ax, 34, 59.5, 38, 51.5)
# meko
box(ax, 63, 34, 33, 17, "", fc=NAVY2, ec=GOLD, lw=1.4); note(ax, 64, 48.2, "MEKO (local, self-hosted 1.20261126.1)", GOLD, 7.0, style="normal")
box(ax, 65, 36.6, 14, 8.8, "fs-risk-signals\n(hypotheses,\nunverified)", fs=7.5, ec=GOLD)
box(ax, 82, 36.6, 12.5, 8.8, "fs-confirmed-\npatterns\n(playbooks)", fs=7.5, ec=GOLD)
arrow(ax, 60.5, 43, 64.5, 43, color=GOLD)
# rules + decision
box(ax, 24, 14, 34, 12, "WEIGHTED RULES ENGINE\nR1–R9 · MEM_* · C2/C3\nscore → level → action", fs=8.5, ec=RED, bold=True)
arrow(ax, 41, 35.5, 41, 26.5, color=GOLD)
box(ax, 63, 14, 33, 12, "DECISION + EXPLANATION\nallow / step_up / hold / block\ntemplate (LLM: 0 tokens)", fs=8.5, ec=RED)
arrow(ax, 58.7, 20, 62.5, 20, color=GOLD)
# console
box(ax, 24, 2.5, 34, 7.5, "STREAMLIT CONSOLE :8501\nboard · investigation · benchmark · gate", fs=8.5, ec=BLUE)
arrow(ax, 79.5, 13.5, 62, 10, color=GOLD)
box(ax, 76, 2.5, 20, 7.5, "ANALYST GATE\nreview + optional\none-way promote", fs=8, ec=GREEN)
note(ax, 3, 33.5, "Events are synthetic (n=24 · 10 ATO)\nMeko: MCP/HTTP JSON-RPC 2.0\nlive + Meko down ⇒ 503", DIM, 7)
save(f, "architecture")

# ---------------- 2. seven-agent interaction ----------------
f, ax = fig("Seven agents — who feeds whom",
            "Five analysis agents emit findings · risk_aggregator produces the score · explanation renders it · agents never score")
y = 62
labels = [("identity", "recovery vs device\nminutes apart", BLUE),
          ("device_session", "first-seen device\nunseen /24 · velocity", BLUE),
          ("payment", "new beneficiary\n≥8× baseline · ≥₹20k", BLUE),
          ("graph_correlation", "shared device/IP/\nbeneficiary cluster ≥3", BLUE),
          ("historical_memory", "ordered match vs registry\n+ Meko retrieval (IDs)", GOLD)]
xs = [2.5 + i * 19.4 for i in range(5)]
for (nm, desc, ec), x in zip(labels, xs):
    box(ax, x, y, 16.5, 14, f"{nm}\n", fs=9, ec=ec, bold=True)
    ax.text(x + 8.25, y + 4.2, desc, color=DIM, fontsize=7.5, ha="center", va="center", linespacing=1.3)
    arrow(ax, x + 8.25, y - 1, 47, 45.5, color=ec, lw=1.6)
box(ax, 22, 27, 50, 16, "", fc=NAVY2, ec=RED, lw=1.6); note(ax, 23.5, 40.2, "RISK_AGGREGATOR = deterministic rules engine (weighted-rules-1.0)", RED, 8, style="normal")
box(ax, 24.5, 30.5, 45, 7, "R1–R9 + MEM_ATO-017 (+0.30) + C2/C3\nclamp 0–1 · level_and_action (≥0.35/≥0.60/≥0.78)", fs=8, ec=RED)
arrow(ax, 47, 26.5, 47, 20.5)
box(ax, 22, 8, 34, 11, "EXPLANATION AGENT\ntemplate by default\nLLM = optional rewriter only", fs=8, ec=GREEN)
box(ax, 62, 8, 34, 11, "ANALYST GATE\nverdict + optional\ndefault-OFF promote", fs=8, ec=GOLD)
arrow(ax, 56.8, 13.5, 61.5, 13.5, color=GOLD)
note(ax, 3, 52.5, "confidence ≠ weight — agent confidence (0–1) gates hypothesis ingestion (≥0.5) only;\nthe decision moves only on signed rule weights. Meko content never sizes the MEM_* weight.", DIM, 7.5)
save(f, "agents")

# ---------------- 3. detection workflow ----------------
f, ax = fig("Fraud-detection workflow — one investigation end to end",
            "persist=False ⇒ steps 6–7 are skipped (read-only). Analysis endpoint uses this; the console charts it live.")
steps = [
    ("1", "load_case_bundle\ncase · events\nconfirmed patterns", BLUE),
    ("2", "_run_agents (fixed order)\nidentity · device · payment\ngraph · historical_memory", TEAL),
    ("3", "map MEM_* hits\nweight_hint → RuleHit", GOLD),
    ("4", "evaluate_rules\nR1–R9 · C2/C3", RED),
    ("5", "clamp 0–1 → level/action\n0.35 / 0.60 / 0.78", RED),
    ("6", "explanation (template)\n0 tokens", GREEN),
    ("7", "persist (if enabled)\ndecision · evidence_refs\ngraph_edges · audit_log", BLUE),
    ("8", "hypotheses → fs-risk-signals\ndeduped claim-hash\n(confidence ≥ 0.5)", GOLD),
]
for i, (n, txt, ec) in enumerate(steps):
    x = 2.5 + (i % 4) * 24.8 if i < 4 else 2.5 + (7 - i) * 24.8
    yy = 56 if i < 4 else 26
    box(ax, x, yy, 21, 15, "", fc=PANEL2, ec=ec, lw=1.7)
    ax.text(x + 2.4, yy + 11.5, n, color=GOLD, fontsize=15, fontweight="bold", va="center")
    ax.text(x + 10.5, yy + 7.0, txt, color=WHITE, fontsize=7.4, ha="center", va="center", linespacing=1.35)
    if i < 3: arrow(ax, x + 21.6, yy + 7.5, x + 24.3, yy + 7.5)
    elif i == 3: arrow(ax, x + 10.5, yy - 0.6, x + 10.5, yy - 14.5)
    elif i >= 5: arrow(ax, x + 24.3, yy + 7.5, x + 21.6, yy + 7.5)
note(ax, 3, 8, "Read-only analysis: GET /cases/{id}/analysis?memory_enabled=… — used by the console's live risk breakdown.\nPersisted run: POST /cases/{id}/investigate — upsert decision, evidence refs (event/memory/rule), graph edges, audit_log; Meko hypotheses deduped via memory_ingestion_log.", DIM, 7.5)
save(f, "workflow")

# ---------------- 4. memory lifecycle ----------------
f, ax = fig("Meko memory lifecycle — analyst-gated promotion",
            "Two datapacks, two trust tiers. Promotion is one-way, analyst-only, and has never been executed in this project.")
box(ax, 2, 55, 22, 16, "", fc=NAVY2, ec=GOLD); note(ax, 3.2, 67.5, "fs-risk-signals (hypotheses)", GOLD, 8, style="normal")
box(ax, 4, 57, 18, 8, "memory_add per finding\nconfidence ≥ 0.5 · hypothesis\ndeduped claim-hash", fs=7.5, ec=GOLD)
box(ax, 33, 55, 22, 16, "", fc=NAVY2, ec=GREEN); note(ax, 34.2, 67.5, "ANALYST GATE (the only door)", GREEN, 8, style="normal")
box(ax, 35, 57, 18, 8, "review verdict + notes\ndefault-OFF promote checkbox\nfraudshield:analyst:<id>", fs=7.5, ec=GREEN)
box(ax, 64, 55, 33, 16, "", fc=NAVY2, ec=TEAL); note(ax, 65.2, 67.5, "fs-confirmed-patterns (playbooks)", TEAL, 8, style="normal")
box(ax, 66, 57, 28, 8, "memory_promote (one-way)\n+ curated analyst-approved card\ninto confirmed datapack", fs=7.5, ec=TEAL)
arrow(ax, 24.7, 62.5, 32.7, 62.5); arrow(ax, 55.7, 62.5, 64.3, 62.5, color=GOLD)
box(ax, 2, 22, 95, 16, "", fc=NAVY2, ec=BLUE); note(ax, 3.2, 34.2, "NEXT INVESTIGATION — same case shape returns", BLUE, 8, style="normal")
box(ax, 4, 24.5, 28, 6.5, "memory_search (semantic)\nconfirmed datapack only", fs=8, ec=BLUE)
box(ax, 39, 24.5, 25, 6.5, "registry ordered match\n+0.30 (full) · +0.15 (partial)", fs=8, ec=BLUE)
box(ax, 71, 24.5, 24, 6.5, "MEM_* into rules engine\n0.58 → 0.88 on the flagship", fs=8, ec=BLUE)
arrow(ax, 32.6, 27.7, 38.6, 27.7, color=BLUE); arrow(ax, 64.6, 27.7, 70.6, 27.7, color=BLUE)
note(ax, 3, 15.5, "failure contract: FS_MEKO_MODE=live + Meko down ⇒ 503, never silent. fallback mode exists for offline tests and is always labeled meko:fallback.", DIM, 7.5)
note(ax, 3, 10.5, "promotion status: WIRED + TESTED, NEVER EXECUTED (irreversible). Requires explicit owner approval.", RED, 8.5, style="normal")
save(f, "memory_lifecycle")

# ---------------- 5. governance workflow ----------------
f, ax = fig("Analyst approval & governance workflow",
            "Every recommended action is advisory · the analyst is the kill-switch · all paths write audit rows")
box(ax, 2, 55, 26, 14, "INVESTIGATION ENDS\ndecision 0.88/block (flagship)\nor 0.58/step_up (baseline)", fs=8.5, ec=RED)
box(ax, 36, 55, 28, 14, "ANALYST REVIEW FORM\nanalyst · verdict · notes\npromote checkbox (default OFF)", fs=8.5, ec=GOLD, bold=True)
box(ax, 72, 55, 25, 14, "VERDICTS\napprove_hold · approve_step_up\nclear · dispute", fs=8, ec=BLUE)
arrow(ax, 28.7, 62, 35.5, 62); arrow(ax, 64.7, 62, 71.5, 62)
box(ax, 72, 33, 25, 13, "ALWAYS\nanalyst_reviews row\n+ audit_log (review_*)", fs=8, ec=GREEN)
box(ax, 36, 33, 28, 13, "PROMOTE = true only\n1. read memory_ingestion_log\n    (none ⇒ HTTP 409)", fs=8, ec=RED)
box(ax, 2, 33, 26, 13, "NO PROMOTIONS BY AGENTS\npipeline never calls\nmemory_promote", fs=8.5, ec=RED, bold=True)
arrow(ax, 84.5, 54.5, 84.5, 46.5, color=GREEN); arrow(ax, 50, 54.5, 50, 46.5, color=RED)
box(ax, 36, 13, 28, 12, "2. memory_promote (one-way)\n+ curated card → fs-confirmed-patterns\nfailure ⇒ 503 + audit, never half-done", fs=7.5, ec=RED)
box(ax, 2, 13, 26, 12, "3. analyst_reviews records\npromoted_memory_ids[]\nfull provenance chain", fs=8, ec=GREEN)
arrow(ax, 50, 32.5, 50, 25.5, color=RED); arrow(ax, 35.5, 19, 28.7, 19, color=GOLD)
note(ax, 3, 6, "No payment rail is touched at any point. hold/block are recommendations; enforcement (if any) is a downstream responsibility.", DIM, 7.5)
save(f, "governance")

# ---------------- 6. memory off vs on ----------------
f, ax = fig("Memory OFF vs memory ON — the only difference is retrieval",
            "Same events, rules, thresholds, code path. Canonical artifact: bench-20261128T131308-audit-final (seed 20261128).")
box(ax, 2, 40, 44, 34, "", fc=NAVY2, ec=DIM, lw=1.5); note(ax, 3.2, 69.5, "MEMORY OFF (baseline)", DIM, 9, style="normal")
box(ax, 4.5, 57, 39, 8, "no Meko calls · no MEM_* hits\nR1–R8 fire: 0.10+0.12+0.10+0.08+0.06+0.04+0.04+0.04", fs=8, ec=DIM)
box(ax, 4.5, 44.5, 39, 9, "0.58 — elevated — STEP_UP\nrules see a suspicious sequence,\nnot a confirmed playbook", fs=9, ec=DIM, bold=True)
box(ax, 54, 40, 44, 34, "", fc=NAVY2, ec=TEAL, lw=1.5); note(ax, 55.2, 69.5, "MEMORY ON (Meko)", TEAL, 9, style="normal")
box(ax, 56.5, 57, 39, 8, "ATO-017 registry match (4/4, ordered) +0.30\nMeko corroboration · IDs 2a42b4b7… 2bc011ef… 6249251b…", fs=8, ec=TEAL)
box(ax, 56.5, 44.5, 39, 9, "0.88 — critical — BLOCK\nmemory knows the confirmed playbook:\ncashout stopped one event earlier", fs=9, ec=TEAL, bold=True)
arrow(ax, 46.5, 56, 53.5, 56, color=GOLD)
box(ax, 2, 8, 96, 22, "", fc=PANEL2, ec=GOLD, lw=1.5); note(ax, 3.2, 25.5, "CANONICAL BENCHMARK DELTAS (24 synthetic cases)", GOLD, 8, style="normal")
note(ax, 4, 19.5, "ato_cashout_stopped  0.30 → 1.00   ·   delay 4.0 → 3.0 events   ·   recall 1.0 → 1.0 (no recall claim)   ·   pattern_retrieval_hit_rate 1.0", WHITE, 7.4, style="normal")
note(ax, 4, 14.8, "strict-ATO FP: CASE-CNP-0000 (step_up 0.38; any-fraud → TP)   ·   thresholds ≥0.35/≥0.60/≥0.78 (high 0.58→0.60 disclosed)   ·   tokens 0 (template)", WHITE, 7.4, style="normal")
note(ax, 4, 9.8, "Memory is evidence, not magic — and it is measured, seeded, and reproducible. Synthetic prototype: mechanism, not production accuracy.", DIM, 7.5)
save(f, "memory_off_vs_on")

print("done →", OUT)
