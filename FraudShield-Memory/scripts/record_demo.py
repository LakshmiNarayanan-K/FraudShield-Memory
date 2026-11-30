#!/usr/bin/env python3
"""Real-time, paced recording of the live FraudShield Memory dashboard.
Captures a screen-cast of the actual app (no fakes). Silent — narration lives in demo_script.md."""
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8501"
VIDDIR = Path("/tmp/demo_video_raw")
shutil.rmtree(VIDDIR, ignore_errors=True)
VIDDIR.mkdir(parents=True)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1600, "height": 900},
                        record_video_dir=str(VIDDIR),
                        record_video_size={"width": 1600, "height": 900})
    pg = ctx.new_page()
    pg.goto(URL, wait_until="domcontentloaded", timeout=60000)
    pg.wait_for_timeout(10000)                       # Overview settles, metrics load

    def nav(label, settle=3500):
        pg.locator("section[data-testid='stSidebar']").get_by_text(label, exact=True).click()
        pg.wait_for_timeout(settle)

    # 0:00 Overview
    pg.wait_for_timeout(6000)
    # Case Board
    nav("Case Board", 8000)
    # Case Investigation (flagship CASE-ATO-0007 default)
    nav("Case Investigation", 6000)
    pg.wait_for_timeout(4000)
    # Baseline OFF
    pg.get_by_role("button", name="Baseline with memory OFF").click()
    pg.wait_for_timeout(9000)                       # agents run, decision persists
    pg.wait_for_timeout(9000)
    # Memory ON
    pg.get_by_role("button", name="Investigate with memory ON").click()
    pg.wait_for_timeout(9000)
    pg.wait_for_timeout(9000)
    # Walk the page: Timeline -> Findings/Graph -> Explanation -> Analyst review
    for label in ["Timeline", "Evidence graph", "Decision explanation", "Analyst review"]:
        pg.get_by_text(label, exact=False).first.scroll_into_view_if_needed()
        pg.wait_for_timeout(7500)
    # Benchmark
    nav("Benchmark", 7000)
    pg.wait_for_timeout(8000)
    # System Health (end card)
    nav("System Health", 7000)
    pg.wait_for_timeout(7000)

    video = pg.video
    ctx.close()      # flushes the video file
    vid_path = video.path()
    b.close()
print(vid_path)
