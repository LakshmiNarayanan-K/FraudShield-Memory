# FraudShield Memory — Demo Storyboard & Production Log

**Deliverable:** `demo/FraudShield_Memory_Demo.mp4` · 2:28.4 · 1920×1080 · 30 fps · H.264 (yuv420p) + AAC-LC stereo 192 kbps + embedded English `mov_text` subtitles · ~6.9 MB · 16:9

This storyboard maps each scene to the exact footage that was recorded, the on-screen caption, and the narration window. All footage was captured from the real, running application — PostgreSQL 17 + local Meko + FastAPI (:8000) + Streamlit console (:8501) — plus two static diagrams from `architecture/` (real output of `scripts/build_diagrams.py`). No frames were synthesized or staged.

**Capture pipeline (executed 2026-11-30):** `scripts/record_narration_demo.py` (Playwright, Chromium, viewport 1920×1080, `record_video_dir`) records the console at 30 fps and logs scene-boundary timestamps. Scene segments are cut to the TTS durations, fitted into an xfade timeline (`fadeblack`, 0.4 s) by `/tmp/demo_build/build_video.py`-derived commands, narration + −44 dBFS ambient pad are mixed in `/tmp/demo_build/build_audio2.py` (numpy float64 master → AAC), loudness-normalized to −16 LUFS / −1.5 dBTP, muxed with the SRT subtitle track.

| # | Timecode | Duration | On-screen caption chip | Footage (source) | What the viewer sees | Narration |
|---|----------|----------|------------------------|------------------|-----------------------|-----------|
| 1 | 0:00.00–0:18.52 | 18.5 s | `01 · INTRODUCTION` | Console Overview page | Live counters (24 labeled cases / 1,041 events / 1 decision / 7 Meko hypotheses), benchmark preview strip (30%→100%, 4.0→3.0, 100%→100%), "What this system decides" threshold list | Scene 1 |
| 2 | 0:18.52–0:37.74 | 19.2 s | `02 · THE ATTACK` | Console Case Investigation (CASE-ATO-0007) | Case picker, ATO badge (`ato_kill_chain · CUST-0007 · 4 events`), investigation history, live recompute of risk breakdown; bars animate in | Scene 2 |
| 3 | 0:37.74–0:58.88 | 21.2 s | `03 · ARCHITECTURE` | `architecture/architecture.png` → `architecture/agents.png` (fixed MEKO header layout, re-recorded 2026-11-30) | System architecture diagram (deterministic agents + Meko + PostgreSQL), then seven-agent interaction diagram | Scene 3 |
| 4 | 0:58.88–1:14.90 | 16.4 s | `04 · MEMORY OFF (baseline)` | Console Case Investigation → **Baseline with memory OFF** click | Decision persisted banner, RISK SCORE **0.58 · elevated · STEP_UP**, rule contribution bars (R1…R8 only) | Scene 4 |
| 5 | 1:14.90–1:32.17 | 17.7 s | `05 · MEMORY ON (Meko)` | Console Case Investigation → **Investigate with memory ON (Meko)** click | Decision persisted banner, RISK SCORE **0.88 · critical · BLOCK**, bar chart with `MEM_ATO-017` (+0.30) dominant, three retrieved Meko memory IDs listed | Scene 5 |
| 6 | 1:32.17–1:47.77 | 16.0 s | `06 · EXPLAINABILITY & GOVERNANCE` | Console Case Investigation, scrolled | Timeline of the 4-event kill chain, agent findings table (identity 0.86 … historical_memory 0.30), evidence graph (account↔device↔IP↔beneficiary), decision explanation text (template source, "LLM never scores risk"), **Analyst review** form — promote checkbox **unchecked**, never submitted | Scene 6 |
| 7 | 1:47.77–2:09.46 | 22.1 s | `07 · BENCHMARK` | Console Benchmark tab | Canonical benchmark table for `bench-20261128T131308-audit-final` (OFF vs ON: precision 1.0/0.9091, recall 1.0/1.0, FPR 0.0/0.0714, cashout-stopped 0.30/1.00, delay 4.0/3.0, latency 13.7/39.7 ms), OFF/ON bar chart, honest "How to read this" disclosure box | Scene 7 |
| 8 | 2:09.46–2:28.40 | 17.9 s | `08 · CLOSING` | Console System Health | Database online (postgresql/ysql-compatible), Meko online (live, 40 MCP tools), LLM `template`, deployment notes (PG 17 tested; YugabyteDB not executed; Meko local; Meko-down ⇒ 503; console computes decisions live) | Scene 8 |

**Cuts & timeline (actual, from `/tmp/demo_build/cuts.json`):**

raw offsets → segment fits: scene 1 `4.50–22.35 s → 18.92 s`; scene 2 `22.35–38.98 s → 19.62 s`; scene 3 `38.98–60.85 s → 21.54 s` (re-recorded, new marks `…→ 20.26 s / 38.58 s`, re-fitted to 21.54 s); scene 4 `67.54–83.96 s → 16.42 s` (cut starts at `b − 16.42 = 67.54 s` to keep the click + result); scene 5 `83.96–101.00 s → 17.67 s`; scene 6 `101.00–116.20 s → 16.00 s`; scene 7 `116.20–134.97 s → 22.09 s`; scene 8 `134.97–151.50 s → 17.91 s`. Sum of fits − 7 × 0.4 s xfades ≈ **147.37 s**.

**Transitions:** `fadeblack`, 0.4 s duration, offsets `18.52 / 37.74 / 58.88 / 74.90 / 92.17 / 107.77 / 129.46 s`; global 0.6 s fade-in, 0.9 s fade-out. No strobing; no loud music; ambient pad sits under narration throughout.

**Subtitles:** `demo/demo_subtitles.srt` — one entry per scene, aligned to the xfade offsets; last entry ends at `00:02:26.969` (the final 0.4 s is the fade-out). Embedded in the MP4 as `mov_text` (`eng`, titled "English (AI-generated narration, synced)"); sidecar SRT also shipped.

**Verification performed (2026-11-30):**
- Audio: `volumedetect` at 2/14/24/36/50/66/80/99/114/136/146 s — narration present in every window (mean ≈ −20 dB, max ≈ −2 dB); no silent regions; digital silence confirmed absent (the earlier silent-after-22 s defect in the ffmpeg `amix` chain was replaced by a numpy-summed master; re-verified).
- Frames extracted and visually inspected at 1, 8, 23, 30, 38–58, 64, 72, 78, 88, 96, 105, 112, 126, 133, 143, and scene-3 re-checks at 38/44 s — every scene shows the real UI/diagram with its correct chip; scene-1 starts on the console (no white frames); the re-recorded scene 3 shows the corrected architecture diagram (MEKO note no longer clipped/overlapping).
- Subtitle stream read back out of the MP4 with ffmpeg and spot-checked (all 8 entries, correct times).
- Checksum/size: 7,024,056 bytes.

**Not shown / caveats:** the promote checkbox is never ticked and the review is never submitted in this edit — by design. Real-world fraud performance is not claimed; benchmark numbers are synthetic-prototype results from `bench-20261128T131308-audit-final` (n=24). Recall is 1.0 in both modes; the disclosed memory_on false positive (CASE-CNP-0000, step_up 0.38) is shown on the Benchmark tab and in the README. YugabyteDB is not executed; Meko Cloud is not claimed; LLM path is never exercised.
