#!/usr/bin/env python3
"""Record the real FraudShield Memory app + architecture diagrams as raw webm for the narrated demo.
Logs scene-boundary timestamps (stdout JSON) used to cut segments that are then fit to the TTS audio.
Scene 6 scrolls through findings → graph → explanation → analyst review; the promote checkbox is
NEVER touched (stays unchecked) and the review form is NEVER submitted."""
import json, shutil, time
from pathlib import Path
from playwright.sync_api import sync_playwright

VIDDIR = Path("/tmp/demo_raw_1920")
shutil.rmtree(VIDDIR, ignore_errors=True)
VIDDIR.mkdir(parents=True)
APP = "http://127.0.0.1:8501"
ARCH = "file:///home/user/FraudShield-Memory/architecture/architecture.png"
AGENTS = "file:///home/user/FraudShield-Memory/architecture/agents.png"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1920, "height": 1080},
                        record_video_dir=str(VIDDIR),
                        record_video_size={"width": 1920, "height": 1080})
    pg = ctx.new_page()
    t0 = time.time()
    marks = {}
    def mark(name):
        marks[name] = round(time.time() - t0, 2)
        print("mark", name, marks[name], flush=True)

    def slow_scroll(dy_total, steps=8, delay=0.55):
        dy = dy_total / steps
        for _ in range(steps):
            pg.mouse.wheel(0, dy)
            pg.wait_for_timeout(int(delay * 1000))

    sb = pg.locator('[data-testid="stSidebar"]')
    def nav(label, settle=4000):
        sb.get_by_text(label, exact=True).click()
        pg.wait_for_timeout(settle)

    # ---------- SCENE 1 — overview ----------
    pg.goto(APP, wait_until="domcontentloaded", timeout=60000)
    pg.wait_for_timeout(5000)          # console boots, counters load
    mark("s1")
    pg.wait_for_timeout(7000)
    slow_scroll(650, steps=6, delay=0.7)   # reveal "What this system decides"
    pg.wait_for_timeout(3500)
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(1500)
    mark("s2")

    # ---------- SCENE 2 — the ATO case ----------
    nav("Case Investigation", 4500)
    pg.wait_for_timeout(2500)
    slow_scroll(700, steps=6, delay=0.65)  # down to the timeline
    pg.wait_for_timeout(5500)
    mark("s3")

    # ---------- SCENE 3 — architecture diagrams ----------
    pg.goto(ARCH)
    pg.wait_for_timeout(10500)
    pg.goto(AGENTS)
    pg.wait_for_timeout(11000)
    mark("s4")

    # ---------- SCENE 4 — memory OFF ----------
    pg.goto(APP, wait_until="domcontentloaded")
    pg.wait_for_timeout(3500)
    nav("Case Investigation", 1500)
    pg.wait_for_timeout(2500)
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(500)
    pg.get_by_role("button", name="Baseline with memory OFF").click()
    pg.wait_for_timeout(9000)          # agents run + persist
    pg.wait_for_timeout(5000)
    mark("s5")

    # ---------- SCENE 5 — memory ON ----------
    pg.get_by_role("button", name="Investigate with memory ON").click()
    pg.wait_for_timeout(9500)
    pg.wait_for_timeout(7500)
    mark("s6")

    # ---------- SCENE 6 — explainability & governance ----------
    slow_scroll(1000, steps=7, delay=0.5)   # findings + graph
    pg.wait_for_timeout(2600)
    slow_scroll(650, steps=4, delay=0.5)    # decision explanation
    pg.wait_for_timeout(2200)
    slow_scroll(650, steps=4, delay=0.5)    # analyst review — do not touch the form
    pg.wait_for_timeout(2800)
    mark("s7")

    # ---------- SCENE 7 — benchmark ----------
    nav("Benchmark", 6000)
    pg.wait_for_timeout(2000)
    slow_scroll(1300, steps=7, delay=0.6)   # table → chart → honesty band
    pg.wait_for_timeout(6500)
    mark("s8")

    # ---------- SCENE 8 — closing (System Health) ----------
    nav("System Health", 4500)
    pg.wait_for_timeout(12000)
    mark("end")

    video = pg.video
    ctx.close()
    b.close()
    print("video:", video.path())
    print("marks:", json.dumps(marks))
