#!/usr/bin/env python3
"""Capture 13 real screenshots of the running app into screenshots/ (1600x900 viewport, consistent).
No mocking; one OFF + one ON investigation runs for real (persisted, deduped Meko hypothesis writes).
Analyst review is shown with the promotion checkbox UNCHECKED — it is never submitted here."""
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1] / "screenshots"
OUT.mkdir(exist_ok=True)
URL = "http://127.0.0.1:8501"

def shot(page, name):
    page.wait_for_timeout(2500)
    page.screenshot(path=str(OUT / name))   # viewport only — consistent 1600x900
    print("captured", name, (OUT / name).stat().st_size // 1024, "KB")

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1600, "height": 900})
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(9000)   # streamlit boot + first API fetch

    sb = page.locator('[data-testid="stSidebar"]')

    def nav(label, settle=4000):
        sb.get_by_text(label, exact=True).click()
        page.wait_for_timeout(settle)

    shot(page, "01_overview.png")
    nav("Event Stream", 3000)
    shot(page, "02_event_stream.png")
    nav("Case Board", 4000)
    shot(page, "03_case_board.png")

    nav("Case Investigation", 5000)
    shot(page, "04_flagship_case.png")

    page.get_by_role("button", name="Baseline with memory OFF").click()
    page.wait_for_timeout(9000)   # agents run, decision persists
    page.get_by_role("heading", name="Decision").first.scroll_into_view_if_needed()
    shot(page, "05_memory_off.png")

    page.get_by_role("button", name="Investigate with memory ON").click()
    page.wait_for_timeout(9000)
    page.get_by_role("heading", name="Decision").first.scroll_into_view_if_needed()
    shot(page, "06_memory_on.png")

    # risk score + decision trace: decision panel + risk breakdown are at the top
    page.get_by_text("Risk breakdown", exact=False).first.scroll_into_view_if_needed()
    shot(page, "07_decision_trace.png")

    page.get_by_text("Agent findings", exact=False).first.scroll_into_view_if_needed()
    shot(page, "08_agent_findings.png")

    page.get_by_text("Evidence graph", exact=False).first.scroll_into_view_if_needed()
    shot(page, "09_evidence_graph.png")

    page.get_by_text("Meko memories retrieved", exact=False).first.scroll_into_view_if_needed()
    shot(page, "10_memory_retrieval.png")

    nav("Benchmark", 7000)
    shot(page, "11_benchmark.png")

    nav("Case Investigation", 4000)
    page.get_by_text("Analyst review", exact=False).first.scroll_into_view_if_needed()
    page.wait_for_timeout(1500)
    shot(page, "12_analyst_review.png")   # promotion checkbox shown unchecked; form NOT submitted

    nav("System Health", 4000)
    shot(page, "13_system_health.png")

    b.close()
print("done →", OUT)
