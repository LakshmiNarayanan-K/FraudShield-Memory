#!/usr/bin/env python3
"""Build submission/FraudShield_Memory_Final_Presentation.pptx
ContextCon Challenge 03 — Remember the Attacker. 16:9, dark professional theme.
Every number on these slides comes from the running system or docs/benchmark_results.json
(canonical run bench-20261128T131308-audit-final). Speaker notes included."""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
import copy

ROOT = Path("/home/user/FraudShield-Memory")
SUB = ROOT / "submission"
SUB.mkdir(exist_ok=True)
ARCH = SUB / "architecture.png"
OUT = SUB / "FraudShield_Memory_Final_Presentation.pptx"

BG      = RGBColor(0x0D, 0x11, 0x17)
PANEL   = RGBColor(0x16, 0x1B, 0x22)
PANEL2  = RGBColor(0x1C, 0x23, 0x30)
LINE    = RGBColor(0x2A, 0x31, 0x40)
TXT     = RGBColor(0xE6, 0xE9, 0xEF)
DIM     = RGBColor(0x9D, 0xA7, 0xB3)
TEAL    = RGBColor(0x2D, 0xD4, 0xBF)
GOLD    = RGBColor(0xFF, 0xD4, 0x3B)
RED     = RGBColor(0xFF, 0x4D, 0x4F)
GREEN   = RGBColor(0x3F, 0xB9, 0x50)
BLUE    = RGBColor(0x58, 0xA6, 0xFF)

F_TITLE = "Georgia"
F_BODY  = "Calibri"
F_MONO  = "Consolas"

TOTAL = 10

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

# ---------------- helpers ----------------
def new_slide():
    s = prs.slides.add_slide(BLANK)
    bg = s.background
    bg.fill.solid()
    bg.fill.fore_color.rgb = BG
    return s

def rect(s, x, y, w, h, fill=PANEL, line=LINE, line_w=1.0, round_=True, radius=None):
    shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if round_ else MSO_SHAPE.RECTANGLE,
                             Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line; shp.line.width = Pt(line_w)
    shp.shadow.inherit = False
    if round_ and radius is not None:
        try:
            shp.adjustments[0] = radius
        except Exception:
            pass
    return shp

def oval(s, x, y, w, h, fill=TEAL, line=None):
    shp = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
    shp.shadow.inherit = False
    return shp

def arrow_shape(s, x, y, w, h, fill=GOLD):
    shp = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = fill
    shp.line.fill.background(); shp.shadow.inherit = False
    return shp

def txt(s, x, y, w, h, runs, align=PP_ALIGN.LEFT, anchor="top", space_after=4, line_spacing=1.0):
    """runs: list of paragraphs; each paragraph = list of (text, size, color, bold, font)"""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = {"top": 1, "middle": 3, "bottom": 4}[anchor] if isinstance(anchor, str) else anchor
    from pptx.enum.text import MSO_ANCHOR
    tf.vertical_anchor = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE, "bottom": MSO_ANCHOR.BOTTOM}[anchor]
    first = True
    for para in runs:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = align
        p.space_after = Pt(space_after)
        p.line_spacing = line_spacing
        for (t, size, color, bold, font) in para:
            r = p.add_run(); r.text = t
            r.font.size = Pt(size); r.font.bold = bold; r.font.name = font; r.font.color.rgb = color
    return tb

def kicker_title(s, kicker, title, page_w=13.333):
    txt(s, 0.55, 0.32, 12.2, 0.3, [[(kicker.upper(), 12, TEAL, True, F_BODY)]])
    txt(s, 0.55, 0.62, 12.2, 0.85, [[(title, 27, TXT, True, F_TITLE)]], anchor="middle")
    rect(s, 0.55, 1.42, 1.35, 0.055, fill=GOLD, line=None, round_=False)

def footer(s, page):
    rect(s, 0.55, 7.06, 12.23, 0.012, fill=LINE, line=None, round_=False)
    txt(s, 0.55, 7.12, 8.6, 0.3,
        [[("FRAUDSHIELD MEMORY", 7.5, DIM, True, F_BODY),
           ("  ·  ContextCon Challenge 03 — Remember the Attacker  ·  Synthetic prototype, no real customer data", 7.5, DIM, False, F_BODY)]])
    txt(s, 11.6, 7.12, 1.2, 0.3, [[(f"{page:02d} / {TOTAL}", 8, DIM, True, F_MONO)]], align=PP_ALIGN.RIGHT)

def notes(s, text):
    s.notes_slide.notes_text_frame.text = text

def set_cell(tbl, r, c, text, size=10, color=TXT, bold=False, fill=None, align=PP_ALIGN.LEFT, font=F_BODY):
    cell = tbl.cell(r, c)
    if fill is not None:
        cell.fill.solid(); cell.fill.fore_color.rgb = fill
    tf = cell.text_frame
    tf.word_wrap = True
    tf.clear()
    p = tf.paragraphs[0]; p.alignment = align; p.space_after = Pt(2)
    for i, part in enumerate(text.split("\n")):
        if i > 0:
            p = tf.add_paragraph(); p.space_after = Pt(2); p.alignment = align
        rr = p.add_run(); rr.text = part
        rr.font.size = Pt(size); rr.font.bold = bold; rr.font.name = font; rr.font.color.rgb = color

def chip(s, x, y, w, text, fill=PANEL2, text_color=TEAL, size=9, bold=True, h=0.34):
    rect(s, x, y, w, h, fill=fill, line=LINE, radius=0.5)
    txt(s, x, y, w, h, [[(text, size, text_color, bold, F_BODY)]], align=PP_ALIGN.CENTER, anchor="middle", space_after=0)

# ================= SLIDE 1 — TITLE =================
s = new_slide()
# background flourish: big soft panel on right
rect(s, 8.35, 0, 4.98, 7.5, fill=PANEL, line=None, round_=False)
rect(s, 8.31, 0, 0.035, 7.5, fill=GOLD, line=None, round_=False)

txt(s, 0.55, 0.55, 7.3, 0.4,
    [[("CONTEXTCON CHALLENGE 03", 13, TEAL, True, F_BODY), ("  ·  REMEMBER THE ATTACKER", 13, DIM, True, F_BODY)]])
txt(s, 0.55, 1.15, 7.6, 3.4, [
    [("FraudShield", 74, TXT, True, F_TITLE)],
    [("Memory", 74, TEAL, True, F_TITLE)],
], line_spacing=0.95)
txt(s, 0.55, 4.35, 7.15, 1.15, [
    [("Four weak signals become one confirmed", 17.5, TXT, False, F_BODY)],
    [("account-takeover playbook — ", 17.5, TXT, False, F_BODY), ("before the cashout.", 17.5, GOLD, True, F_BODY)],
], line_spacing=1.05)
rect(s, 0.55, 5.62, 2.1, 0.06, fill=GOLD, line=None, round_=False)
txt(s, 0.55, 5.78, 7.4, 0.85, [
    [("Explainable multi-agent ATO investigation on a ", 10.5, DIM, False, F_BODY),
     ("Meko-governed shared memory", 10.5, TXT, True, F_BODY),
     (" with a deterministic, auditable rules core.", 10.5, DIM, False, F_BODY)],
    [("Synthetic prototype · all data is synthetic · no real customer data was used.", 9, DIM, False, F_BODY)],
])

# right rail — the four steps condensed into a vertical kill-chain card
txt(s, 8.75, 0.6, 4.3, 0.35, [[("THE KILL CHAIN IT STOPS", 11, GOLD, True, F_BODY)]])
steps = [("15:59", "New device login", "R1 · +0.10"), ("16:07", "Recovery email change", "R2 · +0.12"),
         ("16:28", "New beneficiary added", "R3 · +0.10"), ("16:57", "₹49,900 transfer attempt", "R4 · +0.08")]
y = 1.12
for i, (t, label, note) in enumerate(steps):
    rect(s, 8.75, y, 4.05, 0.86, fill=PANEL2, line=LINE, radius=0.14)
    txt(s, 8.95, y + 0.05, 0.8, 0.75, [[(t, 15, GOLD, True, F_MONO)]], anchor="middle")
    txt(s, 9.75, y + 0.05, 3.0, 0.42, [[(label, 11.5, TXT, True, F_BODY)]], anchor="middle")
    txt(s, 9.75, y + 0.42, 3.0, 0.35, [[(note, 9.5, DIM, False, F_MONO)]], anchor="middle")
    if i < 3:
        txt(s, 9.05, y + 0.80, 0.5, 0.3, [[("↓", 12, DIM, True, F_BODY)]], align=PP_ALIGN.CENTER)
    y += 1.02
rect(s, 8.75, y + 0.05, 4.05, 0.95, fill=RGBColor(0x2A, 0x0F, 0x10), line=RED, line_w=1.5, radius=0.14)
txt(s, 8.95, y + 0.10, 3.7, 0.4, [[("WITH MEMORY:  ", 10, DIM, True, F_BODY), ("0.88 · BLOCK", 13, RED, True, F_MONO)]], anchor="middle")
txt(s, 8.95, y + 0.47, 3.7, 0.35, [[("cashout stopped, one event earlier", 9, DIM, False, F_BODY)]], anchor="middle")
notes(s, "Open with the one-liner. Do not rush slide 1. If the judges remember one sentence, it is this: four weak signals become one confirmed playbook when agents share memory. Everything after this is receipts — the rules, the memory, the benchmark, and the honest limits.")

# ================= SLIDE 2 — THE PROBLEM =================
s = new_slide()
kicker_title(s, "The problem", "The attack is a sequence. Fraud controls score rows.")

card = rect(s, 0.55, 1.75, 4.1, 2.35, fill=PANEL2, radius=0.12)
txt(s, 0.8, 1.95, 3.7, 0.35, [[("THE COSTLIEST FRAUD", 10, GOLD, True, F_BODY)]])
txt(s, 0.8, 2.32, 3.7, 0.95, [[("$15B+", 44, TXT, True, F_TITLE), ("  a year", 15, DIM, False, F_BODY)]], anchor="middle")
txt(s, 0.8, 3.35, 3.7, 0.62, [[("ATO losses fell ~4% yet remain the costliest fraud category — ~6M US victims.", 9.5, DIM, False, F_BODY)],
                               [("Javelin, 2026", 8, DIM, False, F_MONO)]])

card = rect(s, 0.55, 4.35, 4.1, 2.35, fill=PANEL2, radius=0.12)
txt(s, 0.8, 4.55, 3.7, 0.35, [[("THE INDIA PICTURE (RBI, FY25)", 10, GOLD, True, F_BODY)]])
txt(s, 0.8, 4.92, 3.7, 0.9, [[("23,953", 40, TXT, True, F_TITLE), ("  cases", 13, DIM, False, F_BODY)]], anchor="middle")
txt(s, 0.8, 5.95, 3.7, 0.7, [[("₹36,014 crore lost (AR 2024–25). Trend & Progress (Dec 2025) prints 23,879 / ₹34,771 cr — the RBI's two series diverge; both are cited honestly.", 9.5, DIM, False, F_BODY)]])

txt(s, 5.15, 1.75, 7.6, 0.35, [[("WHAT TRANSACTION SCORING SEES (each row, in isolation)", 10.5, RED, True, F_BODY)]])
rows = [
    ("ROW 1", "Login from unseen network — plausible travel", "score 0.10 · allow", GREEN),
    ("ROW 2", "Recovery email changed — self-service, common", "score 0.22 · allow", GREEN),
    ("ROW 3", "New payee beneficiary — ordinary maintenance", "score 0.35 · step_up", GOLD),
    ("ROW 4", "₹49,900 transfer — large, but under review", "score 0.58 · step_up", GOLD),
]
y = 2.2
for tag, line, score, col in rows:
    rect(s, 5.15, y, 1.15, 0.74, fill=PANEL2, radius=0.5, line=LINE)
    txt(s, 5.15, y, 1.15, 0.74, [[(tag, 10.5, DIM, True, F_MONO)]], align=PP_ALIGN.CENTER, anchor="middle")
    txt(s, 6.4, y + 0.02, 6.35, 0.42, [[(line, 11.5, TXT, False, F_BODY)]], anchor="middle")
    txt(s, 6.4, y + 0.38, 6.35, 0.32, [[(score, 9.5, col, True, F_MONO)]], anchor="middle")
    y += 0.9
rect(s, 5.15, y + 0.12, 7.6, 0.62, fill=RGBColor(0x26, 0x16, 0x0F), line=GOLD, line_w=1.25, radius=0.12)
txt(s, 5.35, y + 0.12, 7.3, 0.62, [[("Every row is “fine”. The sequence is an account takeover.", 12.5, GOLD, True, F_BODY)]], anchor="middle")
footer(s, 2)
notes(s, "Land the asymmetry: attackers operate across events; control systems score events. Mention the RBI series divergence out loud — it costs nothing and signals rigor. Do not overclaim precision on the Javelin figures beyond what we cite.")

# ================= SLIDE 3 — SOLUTION =================
s = new_slide()
kicker_title(s, "The solution", "Meet FraudShield Memory — it remembers the attacker.")
pillars = [
    ("01", "DETERMINISTIC SCORING", TEAL, [
        "Weighted, signed rules R1–R9 with counter-evidence C2/C3",
        "Thresholds ≥0.35 step_up · ≥0.60 hold · ≥0.78 block — equality inclusive",
        "Every score is traceable to named rules and evidence events",
        "Deterministic explanation templates — LLM integration planned, not yet tested.",
    ]),
    ("02", "GOVERNED SHARED MEMORY", GOLD, [
        "Meko datapacks: fs-risk-signals (hypotheses) and fs-confirmed-patterns",
        "Hypotheses are status=hypothesis, deduped, confidence-gated — never “truth”",
        "Confirmed playbooks (ATO-017 · ATO-104 · OTHER-001) retrieved live",
        "memory_promote is analyst-only, same-datapack, one-way — by Meko design",
    ]),
    ("03", "HUMAN-IN-THE-LOOP", RED, [
        "Agents investigate; analysts decide — override always possible",
        "Analyst gate: verdict + optional explicit promote opt-in (default off)",
        "No agent can promote its own hypothesis to collective memory",
        "Full audit log: who did what, when, why — replayable decisions",
    ]),
]
x = 0.55
for num, title, accent, lines in pillars:
    rect(s, x, 1.75, 4.0, 4.15, fill=PANEL2, line=LINE, radius=0.1)
    rect(s, x, 1.75, 0.09, 4.15, fill=accent, line=None, round_=False)
    txt(s, x + 0.32, 1.95, 3.4, 0.3, [[(num, 11, DIM, True, F_MONO)]])
    txt(s, x + 0.32, 2.28, 3.4, 0.35, [[(title, 13.5, accent, True, F_BODY)]])
    yy = 2.78
    for ln in lines:
        txt(s, x + 0.32, yy, 3.5, 0.78, [[("▸  ", 10, accent, True, F_BODY), (ln, 9.3, TXT, False, F_BODY)]], line_spacing=0.98)
        yy += 0.78
    x += 4.17
rect(s, 0.55, 6.18, 12.23, 0.62, fill=PANEL, line=LINE, radius=0.12)
txt(s, 0.8, 6.18, 11.8, 0.62,
    [[("One line:  ", 11, GOLD, True, F_BODY),
       ("traditional systems see four weak signals — FraudShield Memory remembers that this exact sequence is a confirmed account-takeover playbook.", 11.5, TXT, False, F_BODY)]],
    anchor="middle")
footer(s, 3)
notes(s, "Three pillars, one sentence. If asked why no LLM is in the scoring path: \"Deterministic explanation templates — LLM integration planned, not yet tested.\" Say so if asked. If asked why memory helps: rules fire on events, memory fires on recognised campaigns.")

# ================= SLIDE 4 — ARCHITECTURE =================
s = new_slide()
kicker_title(s, "System architecture", "One API, seven agents, two stores of truth.")
# control plane row
def cplane(x, w, title, lines, border, title_color):
    rect(s, x, 1.60, w, 1.14, fill=PANEL2, line=border, line_w=1.4, radius=0.12)
    txt(s, x + 0.18, 1.68, w - 0.36, 0.28, [[(title, 11, title_color, True, F_BODY)]])
    yy = 2.00
    for ln, sz, col in lines:
        txt(s, x + 0.18, yy, w - 0.36, 0.24, [[(ln, sz, col, False, F_BODY)]])
        yy += 0.225
cplane(0.55, 3.55, "FRAUD CONSOLE — Streamlit", [
    ("Overview · Case Board · Investigation ·", 9, TXT),
    ("Benchmark · System Health — all read live", 9, TXT),
    ("from the API. No fabricated numbers.", 8.5, DIM),
], BLUE, BLUE)
arrow_shape(s, 4.16, 2.03, 0.32, 0.28, fill=LINE)
cplane(4.55, 3.9, "API — FastAPI", [
    ("/investigate · /analysis · /review", 9, TXT),
    ("/health · /benchmark/latest", 9, TXT),
    ("identical code path & rules for ON and OFF", 8.5, DIM),
], BLUE, BLUE)
arrow_shape(s, 8.51, 2.03, 0.32, 0.28, fill=LINE)
cplane(8.9, 3.88, "ANALYST GATE — human-in-the-loop", [
    ("POST /cases/{id}/review — verdict + notes", 9, TXT),
    ("promote = explicit opt-in (default off)", 9, TXT),
    ("agents NEVER self-promote — memory_promote is one-way", 8.5, DIM),
], GREEN, GREEN)

def down_arrow(x, y):
    shp = s.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(x), Inches(y), Inches(0.34), Inches(0.30))
    shp.fill.solid(); shp.fill.fore_color.rgb = GOLD; shp.line.fill.background(); shp.shadow.inherit = False
down_arrow(6.5, 2.76)

# agents strip
rect(s, 0.55, 3.14, 12.23, 0.84, fill=PANEL2, line=TEAL, line_w=1.2, radius=0.12)
txt(s, 0.78, 3.21, 11.8, 0.26, [[("SEVEN AGENTS — each emits evidence-cited findings with confidence; risk_aggregator fuses them into weighted-rules-1.0", 9.5, DIM, True, F_BODY)]])
txt(s, 0.78, 3.47, 11.8, 0.34, [[("identity · device_session · payment · graph_correlation · ", 11, TXT, False, F_BODY),
                                    ("historical_memory", 11, TEAL, True, F_MONO),
                                    (" (live Meko playbooks) · risk_aggregator · explanation", 11, TXT, False, F_BODY)]], anchor="middle")
down_arrow(6.5, 4.02)

# rules engine
rect(s, 0.55, 4.36, 12.23, 0.94, fill=PANEL2, line=GOLD, line_w=1.4, radius=0.12)
txt(s, 0.78, 4.43, 11.8, 0.26, [[("DETERMINISTIC RULES ENGINE — src/detection/rules.py · weighted-rules-1.0", 11, GOLD, True, F_BODY)]])
txt(s, 0.78, 4.71, 11.8, 0.30, [[("R1–R9 signed weights · C2 (−0.10) · C3 (−0.12) · thresholds ≥0.35 step_up · ≥0.60 hold · ≥0.78 block — equality inclusive", 10, TXT, False, F_BODY)]], anchor="middle")
txt(s, 0.78, 5.02, 11.8, 0.22, [[("MEM_* hits come only from analyst-validated Meko playbooks · the LLM never scores risk — explanation only", 8.5, DIM, False, F_BODY)]], anchor="middle")
down_arrow(6.5, 5.34)

# decision
rect(s, 0.55, 5.68, 12.23, 0.68, fill=PANEL2, line=RED, line_w=1.4, radius=0.12)
txt(s, 0.78, 5.74, 11.8, 0.24, [[("DECISION + EXPLANATION", 10.5, RGBColor(0xFF, 0x87, 0x87), True, F_BODY)]])
txt(s, 0.78, 5.99, 11.8, 0.28, [[("allow / step_up / hold / block  ·  risk_score + rule_ids + evidence_event_ids  ·  template explanation  ·  analyst can always override", 9.5, TXT, False, F_BODY)]], anchor="middle")

rect(s, 0.55, 6.42, 12.23, 0.46, fill=PANEL, line=LINE, radius=0.12)
txt(s, 0.78, 6.42, 12.0, 0.50, [[("System of record: ", 9, BLUE, True, F_BODY), ("PostgreSQL 17 (tested) · PG15/YSQL-compatible SQL   ", 9, DIM, False, F_BODY),
                                    ("Memory: ", 9, GOLD, True, F_BODY), ("Meko — fs-risk-signals → analyst gate → fs-confirmed-patterns   ", 9, DIM, False, F_BODY),
                                    ("YugabyteDB: ", 9, RED, True, F_BODY), ("NOT executed", 9, DIM, False, F_BODY)]], anchor="middle")
footer(s, 4)
notes(s, "Walk the layers top to bottom: control plane (console, API, analyst gate) → seven agents → deterministic rules engine → decision. Bottom strip: where truth persists (PostgreSQL 17, tested) vs where experience persists (Meko). Repeat the red sentence: YSQL-compatible SQL has not been executed on YugabyteDB. Full diagram source: submission/architecture.svg.")

# ================= SLIDE 5 — MEMORY LIFECYCLE & GOVERNANCE =================
s = new_slide()
kicker_title(s, "Memory lifecycle & governance", "From weak signal to confirmed playbook — a human gates the ladder.")
steps = [
    ("1", "DETECT", "Signals below hold-threshold\ncombine across agents", "R1..R9 fire"),
    ("2", "HYPOTHESISE", "Hypothesis written to Meko\nfs-risk-signals, deduped,", "status=hypothesis"),
    ("3", "REVIEW", "Analyst verdict + notes —\nhold / step_up / clear / dispute", "human gate"),
    ("4", "PROMOTE", "Analyst opts in explicitly —\none-way, same-datapack", "memory_promote"),
    ("5", "REUSE", "Confirmed playbook retrieved in\nlive investigation → +0.30", "MEM_ATO-017"),
]
x = 0.55
for i, (n, title, body, tag) in enumerate(steps):
    rect(s, x, 1.8, 2.05, 2.6, fill=PANEL2, line=LINE, radius=0.14)
    oval(s, x + 0.72, 1.95, 0.6, 0.6, fill=(GOLD if i == 3 else TEAL))
    txt(s, x + 0.72, 1.95, 0.6, 0.6, [[(n, 16, BG, True, F_BODY)]], align=PP_ALIGN.CENTER, anchor="middle")
    txt(s, x + 0.08, 2.62, 1.9, 0.3, [[(title, 11.5, TXT, True, F_BODY)]], align=PP_ALIGN.CENTER)
    txt(s, x + 0.10, 2.96, 1.85, 1.05, [[(body, 8.2, DIM, False, F_BODY)]], align=PP_ALIGN.CENTER, line_spacing=0.98)
    txt(s, x + 0.10, 3.96, 1.85, 0.3, [[(tag, 8.5, GOLD, True, F_MONO)]], align=PP_ALIGN.CENTER)
    if i < 4:
        arrow_shape(s, x + 2.06, 2.95, 0.42, 0.34, fill=LINE)
    x += 2.46

rect(s, 0.55, 4.85, 5.95, 1.85, fill=PANEL, line=LINE, radius=0.1)
txt(s, 0.8, 4.98, 5.5, 0.3, [[("GUARDRAILS THAT KEEP IT HONEST", 9.5, GOLD, True, F_BODY)]])
guar = [
    "memory_add has no server-side dedup — we hash claims client-side (sha256 + ON CONFLICT DO NOTHING)",
    "memory_search has no metadata filter — we post-filter on returned provenance",
    "Live mode fails loud: Meko down ⇒ HTTP 503 — the labeled fallback never impersonates live memory",
    "Promotion is never autonomous; this build promoted nothing (awaits explicit approval)",
]
y = 5.35
for g in guar:
    txt(s, 0.8, y, 5.5, 0.34, [[("· ", 9, GOLD, True, F_BODY), (g, 8.4, TXT, False, F_BODY)]], line_spacing=0.97)
    y += 0.34
rect(s, 6.83, 4.85, 5.95, 1.85, fill=PANEL, line=LINE, radius=0.1)
txt(s, 7.08, 4.98, 5.5, 0.3, [[("LIFECYCLE STATUS IN THIS BUILD", 9.5, TEAL, True, F_BODY)]])
stat = [
    ("7", "hypothesis rows in memory_ingestion_log — stable across re-runs (dedup works)"),
    ("0", "promotions executed — memory_promote never called by any code path or demo"),
    ("3", "real Meko memory IDs corroborate ATO-017 on every live flagship run"),
    ("40", "live Meko MCP tools (docs claim 23 — server is authoritative; flagged)"),
]
y = 5.35
for n_, ln in stat:
    txt(s, 7.08, y, 0.5, 0.33, [[(n_, 13, TEAL, True, F_MONO)]], anchor="middle")
    txt(s, 7.6, y, 5.1, 0.38, [[(ln, 8.4, TXT, False, F_BODY)]], anchor="middle", line_spacing=0.97)
    y += 0.36
footer(s, 5)
notes(s, "Draw the ladder bottom-up if the room is cold. The gold middle step is the whole philosophy: going from hypothesis to collective memory is a human decision. Say explicitly: nothing in this demo promoted anything to Meko Collective Memory.")

# ================= SLIDE 6 — FLAGSHIP WALKTHROUGH =================
s = new_slide()
kicker_title(s, "Live flagship · CASE-ATO-0007", "₹49,900 stopped at the last mile.")
txt(s, 0.55, 1.62, 5.6, 0.3, [[("THE ATTACK, AS RECORDED (UTC)", 10, GOLD, True, F_BODY)]])
chain = [
    ("15:59", "new_device_login", "DEV-0007-B · unseen network", "EV-CASE-ATO-0007-1", "+0.10"),
    ("16:07", "recovery_email_change", "recovery email re-pointed (8 min after device)", "EV-CASE-ATO-0007-2", "+0.12"),
    ("16:28", "beneficiary_added", "new payee created mid-session", "EV-CASE-ATO-0007-3", "+0.10"),
    ("16:57", "transfer_attempt", "₹49,900 → new beneficiary", "EV-CASE-ATO-0007-4", "+0.08"),
]
y = 2.0
for i, (t, etype, detail, ev, w) in enumerate(chain):
    rect(s, 0.55, y, 6.0, 0.78, fill=PANEL2 if i < 3 else RGBColor(0x2A, 0x0F, 0x10), line=(LINE if i < 3 else RED), radius=0.16)
    txt(s, 0.72, y + 0.04, 0.85, 0.6, [[(t, 13.5, GOLD if i < 3 else RED, True, F_MONO)]], anchor="middle")
    txt(s, 1.6, y + 0.03, 3.6, 0.32, [[(etype, 10.5, TXT, True, F_MONO)]], anchor="middle")
    txt(s, 1.6, y + 0.34, 4.9, 0.3, [[(detail, 8.6, DIM, False, F_BODY)]], anchor="middle")
    txt(s, 5.35, y + 0.04, 1.1, 0.6, [[(w, 12, TEAL, True, F_MONO)]], anchor="middle", align=PP_ALIGN.RIGHT)
    y += 0.92

# memory OFF card
rect(s, 7.15, 1.62, 2.45, 3.6, fill=PANEL, line=LINE, radius=0.14)
txt(s, 7.32, 1.76, 2.1, 0.3, [[("MEMORY OFF", 10.5, DIM, True, F_BODY)]])
txt(s, 7.32, 2.1, 2.2, 1.0, [[("0.58", 52, TXT, True, F_TITLE)]], anchor="middle")
chip(s, 7.32, 3.12, 1.7, "STEP_UP · ELEVATED", fill=RGBColor(0x24, 0x1A, 0x0F), text_color=GOLD, size=9.5)
txt(s, 7.32, 3.6, 2.15, 1.5, [[("Rules see a suspicious sequence — enough to challenge the user, ", 9, DIM, False, F_BODY),
                                ("not to stop the cashout.", 9, GOLD, True, F_BODY)],
                               [("Identical code path, rules, thresholds.", 8, DIM, False, F_BODY)]], line_spacing=1.05)
# vs arrow
arrow_shape(s, 9.63, 3.2, 0.35, 0.45, fill=GOLD)
# memory ON card
rect(s, 10.0, 1.62, 2.8, 3.6, fill=PANEL, line=TEAL, line_w=1.6, radius=0.14)
txt(s, 10.17, 1.76, 2.4, 0.3, [[("MEMORY ON (MEKO)", 10.5, TEAL, True, F_BODY)]])
txt(s, 10.17, 2.1, 2.5, 1.0, [[("0.88", 52, TEAL, True, F_TITLE)]], anchor="middle")
chip(s, 10.17, 3.12, 1.15, "BLOCK · CRITICAL", fill=RGBColor(0x2A, 0x0F, 0x10), text_color=RED, size=9.5)
txt(s, 10.17, 3.6, 2.5, 1.5, [[("Playbook ", 9, DIM, False, F_BODY), ("ATO-017", 9, GOLD, True, F_MONO),
                                (" matched 3/3 in canonical order — corroborated by live Meko retrieval (+0.30):", 9, DIM, False, F_BODY)],
                               [("2a42b4b7… · 2bc011ef… · 6249251b…", 8.5, TEAL, False, F_MONO)]], line_spacing=1.05)

rect(s, 0.55, 5.75, 12.25, 0.95, fill=PANEL, line=LINE, radius=0.12)
txt(s, 0.8, 5.82, 11.8, 0.3, [[("DECISION TRACE (engine weighted-rules-1.0 · template explanation · LLM tokens: 0)", 8.5, GOLD, True, F_BODY)]])
txt(s, 0.8, 6.12, 11.8, 0.52, [
    [("R1_NEW_DEVICE · R2_RECOVERY_AFTER_DEVICE · R3_NEW_BENEFICIARY · R4_MATERIAL_TRANSFER_AFTER_BENEFICIARY · R5_KILL_CHAIN_ORDER · R6_UNSEEN_NETWORK · R7_LARGE_AMOUNT · R8_VELOCITY · ", 8, TXT, False, F_MONO),
     ("MEM_ATO-017", 8, GOLD, True, F_MONO),
     ("  →  0.88 ≥ 0.78 ⇒ BLOCK · evidence EV-CASE-ATO-0007-1…4", 8, TXT, False, F_MONO)],
], line_spacing=1.15)
footer(s, 6)
notes(s, "Click-path only — do not alt-tab to the terminal. Flip OFF: 0.58, step_up. Flip ON: 0.88, block. Point at the three memory IDs and say they are real records retrieved live from local Meko seconds ago. Then: the explanation cites the evidence events; the LLM wrote none of the facts.")

# ================= SLIDE 7 — BENCHMARK =================
s = new_slide()
kicker_title(s, "The build, measured honestly", "Same rules both sides — only memory differs.")

# left table
rows, cols = 9, 3
tbl_shape = s.shapes.add_table(rows, cols, Inches(0.55), Inches(1.75), Inches(7.1), Inches(3.6))
t = tbl_shape.table
t.columns[0].width = Inches(3.6); t.columns[1].width = Inches(1.72); t.columns[2].width = Inches(1.78)
set_cell(t, 0, 0, "METRIC (24 synthetic cases)", 10, DIM, True, PANEL2)
set_cell(t, 0, 1, "MEMORY OFF", 10, DIM, True, PANEL2, PP_ALIGN.CENTER)
set_cell(t, 0, 2, "MEMORY ON", 10, DIM, True, PANEL2, PP_ALIGN.CENTER)
bench_rows = [
    ("precision (strict ATO)", "1.0000", "0.9091"),
    ("recall (strict ATO)", "1.0000", "1.0000"),
    ("false-positive rate (strict ATO)", "0.0000", "0.0714"),
    ("accuracy", "1.0000", "0.9583"),
    ("ATO cashout stopped", "0.3000", "1.0000"),
    ("ATO detection delay (events)", "4.0", "3.0"),
    ("evidence completeness (TP)", "1.0000", "1.0000"),
    ("mean latency / case", "13.7 ms", "39.7 ms"),
]
for i, (m, a, b) in enumerate(bench_rows, start=1):
    zebra = PANEL if i % 2 else PANEL2
    set_cell(t, i, 0, m, 10, TXT, False, zebra)
    set_cell(t, i, 1, a, 11, TXT, False, zebra, PP_ALIGN.CENTER, F_MONO)
    set_cell(t, i, 2, b, 11, (TEAL if b != a else TXT), True, zebra, PP_ALIGN.CENTER, F_MONO)

txt(s, 0.55, 5.52, 7.1, 0.32, [[("Recall is 1.0 in BOTH modes — memory buys cashout interception, not recall.", 10.5, GOLD, True, F_BODY)]])
txt(s, 0.55, 5.78, 7.1, 0.55, [
    [("Canonical run ", 9.5, DIM, False, F_BODY), ("bench-20261128T131308-audit-final", 9.5, TEAL, False, F_MONO)],
    [("seed 20261128 · identical data, order, rules, thresholds · code-generated · reproduced in 4 runs", 9.5, DIM, False, F_BODY)],
])

# right — confusion matrices + honesty notes
txt(s, 8.0, 1.75, 4.8, 0.3, [[("CONFUSION MATRICES", 10, TEAL, True, F_BODY)]])
conf = s.shapes.add_table(4, 5, Inches(8.0), Inches(2.15), Inches(4.75), Inches(1.75)).table
conf.columns[0].width = Inches(1.55)
for j in range(1, 5):
    conf.columns[j].width = Inches(0.80)
for j, h in enumerate(["strict ATO", "TP", "FP", "FN", "TN"]):
    set_cell(conf, 0, j, h, 10, DIM, True, PANEL2, PP_ALIGN.CENTER)
set_cell(conf, 1, 0, "memory_off", 10, TXT, True, PANEL, PP_ALIGN.CENTER)
set_cell(conf, 1, 1, "10", 10.5, GREEN, True, PANEL, PP_ALIGN.CENTER, F_MONO)
set_cell(conf, 1, 2, "0", 10.5, TXT, False, PANEL, PP_ALIGN.CENTER, F_MONO)
set_cell(conf, 1, 3, "0", 10.5, TXT, False, PANEL, PP_ALIGN.CENTER, F_MONO)
set_cell(conf, 1, 4, "14", 10.5, TXT, False, PANEL, PP_ALIGN.CENTER, F_MONO)
set_cell(conf, 2, 0, "memory_on", 10, TEAL, True, PANEL2, PP_ALIGN.CENTER)
set_cell(conf, 2, 1, "10", 10.5, GREEN, True, PANEL2, PP_ALIGN.CENTER, F_MONO)
set_cell(conf, 2, 2, "1", 10.5, RED, True, PANEL2, PP_ALIGN.CENTER, F_MONO)
set_cell(conf, 2, 3, "0", 10.5, TXT, False, PANEL2, PP_ALIGN.CENTER, F_MONO)
set_cell(conf, 2, 4, "13", 10.5, TXT, False, PANEL2, PP_ALIGN.CENTER, F_MONO)
set_cell(conf, 3, 0, "any-fraud", 9.5, DIM, True, PANEL, PP_ALIGN.CENTER)
set_cell(conf, 3, 1, "11", 10.5, TEAL, True, PANEL, PP_ALIGN.CENTER, F_MONO)
set_cell(conf, 3, 2, "0", 10.5, TXT, False, PANEL, PP_ALIGN.CENTER, F_MONO)
set_cell(conf, 3, 3, "1", 10.5, GOLD, True, PANEL, PP_ALIGN.CENTER, F_MONO)
set_cell(conf, 3, 4, "12", 10.5, TXT, False, PANEL, PP_ALIGN.CENTER, F_MONO)
txt(s, 8.0, 4.22, 4.75, 0.3, [[("any-fraud = memory_on: 11 TP · 0 FP · 1 FN · 12 TN", 9.5, DIM, True, F_BODY)]])

rect(s, 8.0, 4.6, 4.75, 1.75, fill=PANEL2, line=LINE, radius=0.12)
txt(s, 8.2, 4.72, 4.4, 0.3, [[("THE DISCLOSED FALSE POSITIVE", 10.5, RED, True, F_BODY)]])
txt(s, 8.2, 5.05, 4.4, 1.2, [
    [("CASE-CNP-0000", 11, TXT, True, F_MONO), (" (card-not-present, not ATO): ", 9.5, DIM, False, F_BODY),
     ("step_up at 0.38 — never held, never blocked. Corroborated by confirmed CNP memory OTHER-001; a true positive under the any-fraud lens.", 9.5, TXT, False, F_BODY)],
], line_spacing=1.1)
rect(s, 0.55, 6.42, 12.23, 0.5, fill=PANEL, line=LINE, radius=0.1)
txt(s, 0.75, 6.42, 11.9, 0.5, [
    [("Definitions — cashout stopped: final action ∈ {hold, block} on ATO cases · delay: prefix index of first ≥hold decision · alert: action ≠ allow  ·  ", 9, DIM, False, F_BODY),
     ("Threshold history disclosed: “high” raised 0.58→0.60 during dev (flagship scored exactly 0.58); identical across modes since.", 9, GOLD, True, F_BODY)],
], anchor="middle", line_spacing=1.1)
footer(s, 7)
notes(s, "Judges will ask: did memory help? Answer: it stopped 100% of ATO cashouts vs 30% rules-only, one event earlier — with zero recall change. Then name the false positive before they do. Honesty here is the demo.")

# ================= SLIDE 8 — IMPLEMENTATION & VALIDATION =================
s = new_slide()
kicker_title(s, "Implementation & validation", "Built, run, and measured — on this machine, today.")
txt(s, 0.55, 1.72, 4.6, 0.3, [[("THE STACK", 10, TEAL, True, F_BODY)]])
stack = [
    ("Language / API", "Python 3.13 · FastAPI · Uvicorn"),
    ("Console", "Streamlit · Plotly · NetworkX"),
    ("Data", "PostgreSQL 17 (YSQL-compatible SQL) · psycopg2"),
    ("Memory", "Meko 1.20261126.1 · MCP over localhost:7777 · 40 live tools"),
    ("Tests", "pytest · 24/24 passing (1 deprecation warning)"),
    ("Benchmark", "scripts/run_benchmark.py · code-generated JSON"),
]
y = 2.1
for k, v in stack:
    txt(s, 0.55, y, 1.55, 0.62, [[(k.upper(), 9, DIM, True, F_BODY)]], anchor="middle")
    txt(s, 2.1, y, 3.15, 0.62, [[(v, 9.5, TXT, False, F_BODY)]], anchor="middle", line_spacing=1.0)
    y += 0.62

txt(s, 5.7, 1.72, 7.0, 0.3, [[("EXECUTED & VERIFIED (NOT ASSERTED)", 10, GREEN, True, F_BODY)]])
verified = [
    "24/24 pytest — including rules boundaries, governance, Meko client, pipeline, API",
    "Benchmark reproduced identically across 4 independent runs — code, not constants",
    "/health → 200 (db ok · Meko live · 40 tools) · dashboard /healthz → 200",
    "Live Meko round-trip today: 3 real memory IDs retrieved in flagship investigation",
    "Flagship verified via API and console: OFF 0.58/step_up → ON 0.88/block",
    "Secret sweep clean: token absent from repo; .env gitignored; DSN never logged",
    "Confusion matrices + FP disclosure computed by run_benchmark.py into the artifact",
]
y = 2.1
for v in verified:
    oval(s, 5.7, y + 0.055, 0.32, 0.33, fill=GREEN)
    txt(s, 5.7, y + 0.055, 0.32, 0.33, [[("✓", 11, BG, True, F_BODY)]], align=PP_ALIGN.CENTER, anchor="middle", space_after=0)
    txt(s, 6.18, y, 6.6, 0.46, [[(v, 10, TXT, False, F_BODY)]], anchor="middle", line_spacing=0.95)
    y += 0.46
txt(s, 5.7, y + 0.02, 6.9, 0.3, [[("NOT VERIFIED — SAID OUT LOUD", 10, RED, True, F_BODY)]])
notv = [
    "YugabyteDB (YSQL :5433) — never executed; SQL written for it, not proven on it",
    "Meko Cloud — local self-hosted only · LLM narrative — no key (template used, 0 tokens)",
    "Real-world fraud performance — synthetic corpus only; promotion to Collective Memory untested by design",
]
y = y + 0.33
for v in notv:
    oval(s, 5.7, y + 0.045, 0.32, 0.33, fill=RED)
    txt(s, 5.7, y + 0.045, 0.32, 0.33, [[("×", 13, BG, True, F_BODY)]], align=PP_ALIGN.CENTER, anchor="middle", space_after=0)
    txt(s, 6.18, y, 6.6, 0.42, [[(v, 9.5, TXT, False, F_BODY)]], anchor="middle", line_spacing=0.92)
    y += 0.42
footer(s, 8)
notes(s, "This slide is the receipts drawer. If they check one fact, it is this page: tests, benchmark reproducibility, live endpoints, and the three explicit not-verified items. Volunteer the ✗ items before the judges probe them.")

# ================= SLIDE 9 — LIMITATIONS & NEXT STEPS =================
s = new_slide()
kicker_title(s, "Limitations & next steps", "What this prototype does not prove — and exactly what comes next.")
rect(s, 0.55, 1.72, 5.95, 4.6, fill=PANEL, line=LINE, radius=0.1)
txt(s, 0.8, 1.85, 5.4, 0.3, [[("LIMITATIONS (UNVERIFIED OR ABSENT)", 9.5, RED, True, F_BODY)]])
lims = [
    "Synthetic n=24 (10 ATO) — mechanism, not production accuracy",
    "Recall 1.0 in both modes — memory cannot be credited with recall gains here",
    "Detection delay: only hold/block-reachable prefixes count; rules-only, 7/10 ATO cases never get there",
    "YSQL on YugabyteDB unverified — ON CONFLICT, FILTER, BIGSERIAL, JSONB untested",
    "Meko Cloud untested · docs say 23 tools, 40 live — server wins",
    "LLM explanation path untested (no key) · promotion flow wired but deliberately never executed",
    "No payment-rail integration — hold/block is advisory until the analyst approves",
]
y = 2.3
for l in lims:
    txt(s, 0.8, y, 5.45, 0.55, [[("· ", 10, RED, True, F_BODY), (l, 9.5, TXT, False, F_BODY)]], line_spacing=0.97)
    y += 0.52
rect(s, 6.83, 1.72, 5.95, 4.6, fill=PANEL, line=LINE, radius=0.1)
txt(s, 7.08, 1.85, 5.4, 0.3, [[("NEXT STEPS (IN ORDER)", 9.5, TEAL, True, F_BODY)]])
nxt = [
    ("1", "Execute against YugabyteDB (YSQL :5433): retarget FRAUDSHIELD_DB_DSN, re-run suite + benchmark, publish results"),
    ("2", "Shadow mode on a real ATO stream — decisions logged, no auto-blocking, analysts grade every verdict"),
    ("3", "Larger labeled corpus + adversarial red-team playbooks (device farms, mule chains, MFA fatigue)"),
    ("4", "Analyst-verified promotion pipeline — owner-approved, batched, fully audited memory_promote"),
    ("5", "LLM narrative quality eval vs template (never in the scoring path) + per-decision token budget"),
    ("6", "Operator hardening: SSO/RBAC, signed decision traces, alerting — before any pilot claim"),
]
y = 2.3
for n_, l in nxt:
    txt(s, 7.08, y, 0.38, 0.55, [[(n_, 12, TEAL, True, F_MONO)]], anchor="middle")
    txt(s, 7.5, y, 5.1, 0.62, [[(l, 9.5, TXT, False, F_BODY)]], anchor="middle", line_spacing=0.97)
    y += 0.62
footer(s, 9)
notes(s, "Do not linger. One limitation list, one ordered plan. End with: nothing here asks you to take our word for it — every number on this deck was executed this week on this machine, and every ✗ is printed on purpose.")

# ================= SLIDE 10 — CLOSING =================
s = new_slide()
rect(s, 0, 0, 13.333, 7.5, fill=BG, line=None, round_=False)
rect(s, 0, 0.0, 13.333, 0.09, fill=GOLD, line=None, round_=False)
txt(s, 0.55, 0.75, 12, 0.35, [[("CLOSING", 12, TEAL, True, F_BODY)]])
txt(s, 0.55, 1.25, 12.2, 2.15, [
    [("The attacker already has", 40, TXT, True, F_TITLE)],
    [("sequence memory. ", 40, TXT, True, F_TITLE), ("Defenders do now, too.", 40, TEAL, True, F_TITLE)],
], line_spacing=1.02)
txt(s, 0.55, 3.65, 12.2, 0.75, [
    [("FraudShield Memory remembers that this exact sequence is a confirmed account-takeover playbook —", 15, DIM, False, F_BODY)],
    [("and it stops the Rs. 49,900 transfer one event earlier, with an audit trail a regulator can read.", 15, TXT, True, F_BODY)],
], line_spacing=1.15)

metrics = [("0.58 → 0.88", "risk score with memory"), ("30% → 100%", "ATO cashout stopped"),
           ("4.0 → 3.0", "detection delay (events)"), ("1.0 / 1.0", "recall — both modes")]
x = 0.55
for big, small in metrics:
    rect(s, x, 4.75, 2.95, 1.35, fill=PANEL2, line=LINE, radius=0.12)
    txt(s, x + 0.18, 4.92, 2.6, 0.6, [[(big, 23, TEAL if x > 1 else GOLD, True, F_MONO)]], anchor="middle")
    txt(s, x + 0.18, 5.5, 2.6, 0.45, [[(small, 8.5, DIM, False, F_BODY)]], anchor="middle")
    x += 3.1
rect(s, 0.55, 6.35, 12.23, 0.55, fill=RGBColor(0x2A, 0x1F, 0x0F), line=GOLD, line_w=1.4, radius=0.12)
txt(s, 0.8, 6.35, 11.8, 0.55,
    [[("DEMO  →  ", 11, GOLD, True, F_BODY),
       ("watch it stop Rs. 49,900 in real time — memory OFF, then memory ON.", 11.5, TXT, True, F_BODY)]],
    anchor="middle")
footer(s, 10)
notes(s, "Pause for one full second before speaking. Then deliver the two lines slowly. End the talk by switching to the live console — do not summarize after the demo starts.")

OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(str(OUT))
print("saved", OUT)
