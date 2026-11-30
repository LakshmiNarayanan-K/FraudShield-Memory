#!/usr/bin/env python3
"""Capture real screenshots of the live FraudShield Memory dashboard (localhost:8501).
No mocking: every pixel comes from the actual running application."""
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path("/home/user/FraudShield-Memory/submission/demo_screenshots")
OUT.mkdir(parents=True, exist_ok=True)
URL = "http://127.0.0.1:8501"

def shot(page, name, full_page=True):
    page.wait_for_timeout(2500)
    path = OUT / name
    page.screenshot(path=str(path), full_page=full_page)
    print("captured", path.name, path.stat().st_size // 1024, "KB")

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1600, "height": 1000})
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(6000)  # streamlit boot + first API fetch

    # 01 Overview (sidebar shows service status)
    shot(page, "01_overview.png")

    sb = page.locator('[data-testid="stSidebar"]')

    def nav(label):
        sb.get_by_text(label, exact=True).click()
        page.wait_for_timeout(3500)

    # 02 Case Board
    nav("Case Board")
    shot(page, "02_case_board.png")

    # 03 Case Investigation — flagship CASE-ATO-0007 (default selection)
    nav("Case Investigation")
    page.wait_for_timeout(3000)
    shot(page, "03_flagship_initial.png")

    # 04 Memory OFF baseline (button is real; persist is the app's designed demo action)
    page.get_by_role("button", name="Baseline with memory OFF").click()
    page.wait_for_timeout(9000)   # API investigate + rerender + plotly
    shot(page, "04_flagship_memory_off.png")

    # 05 Memory ON (Meko) — retrieved playbook, 0.88, BLOCK
    page.get_by_role("button", name="Investigate with memory ON").click()
    page.wait_for_timeout(9000)
    shot(page, "05_flagship_memory_on.png")

    # 06 Risk breakdown region (scroll into view, viewport capture)
    page.get_by_text("Risk breakdown", exact=False).first.scroll_into_view_if_needed()
    page.wait_for_timeout(2000)
    page.screenshot(path=str(OUT / "06_risk_breakdown.png"), full_page=False)
    print("captured 06_risk_breakdown.png")

    # 07 Benchmark
    nav("Benchmark")
    page.wait_for_timeout(3000)
    shot(page, "07_benchmark.png")

    # 08 System Health
    nav("System Health")
    shot(page, "08_system_health.png")

    browser.close()
print("done")
