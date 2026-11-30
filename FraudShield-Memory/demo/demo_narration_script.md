# FraudShield Memory — Demo Narration Script (AI-narrated)

**Deliverable:** `demo/FraudShield_Memory_Demo.mp4` (2:28.4, 1920×1080, 30 fps, H.264/AAC + embedded English subtitles)

**Narration** is a synthetic AI voice (voice `voice-00`), synthesized with the Arena.ai text-to-speech pipeline. The requester auditioned two candidate voices and picked `voice-00` for its natural, calm delivery. It is not a human recording, and no human voice actor was used. The exact synthesis engine/vendor is managed by the Arena.ai environment and is not part of this repository.

**Format facts**

| Item | Value |
|---|---|
| Per-scene voice source | 8 MP3 segments, 44.1 kHz mono, ~64 kbps (`/tmp/narration/scene-01..08.mp3` during production) |
| Total voice duration | ~150.17 s, trimmed/fitted to the 147.37 s xfade timeline |
| Background pad | quiet 5-note ambient pad (~−44 dBFS, well below narration); **no licensed music was used** |
| Loudness | −16 LUFS (target), true peak −1.5 dBTP; measured input −17.85 LUFS, output −16.00 LUFS (dynamic loudnorm pass; two-pass `linear` could not be used because the filter reports `normalization_type: dynamic` on this chain) |
| Sync | Scene offsets = xfade 0.4 s offsets `[0.00, 18.52, 37.74, 58.88, 74.90, 92.17, 107.77, 129.46]`; `demo_subtitles.srt` entries use the same offsets |
| Subtitles | embedded as `mov_text` (English) in the MP4 and shipped as `demo/demo_subtitles.srt` |

Each scene's caption text in the SRT is byte-for-byte the narration below (line wrapping removed).

## Scene 1 — Introduction (0:00.00 – 0:18.52) · UI: Overview

> Financial fraud rarely happens through a single suspicious transaction. Attackers operate through a sequence of seemingly ordinary events. FraudShield Memory is designed to recognize these patterns by combining intelligent agents, deterministic risk analysis, and governed shared memory.

## Scene 2 — The attack (0:18.52 – 0:37.74) · UI: Case Investigation (CASE-ATO-0007)

> Consider an account takeover. A new device logs in. The recovery email changes. A new beneficiary is added. Finally, a transfer of forty-nine thousand nine hundred rupees is attempted. Individually, these events may appear ordinary. Together, they form a recognizable attack sequence.

## Scene 3 — Architecture (0:37.74 – 0:58.88) · UI: `architecture/architecture.png`, then `architecture/agents.png`

> FraudShield Memory uses seven specialized agents covering identity, device sessions, payments, graph correlation, historical memory, risk aggregation, and explanation. These agents contribute evidence to a deterministic scoring engine. Risk decisions remain auditable and independent of language-model judgment.

## Scene 4 — Memory OFF, baseline (0:58.88 – 1:14.90) · UI: Case Investigation, "Baseline with memory OFF" button

> First, we investigate the case without historical shared memory. The deterministic rules calculate a risk score of zero point five eight. The system recommends step-up authentication. The suspicious sequence is recognized, but the transfer is not blocked.

Live result on screen: **0.58 · elevated · step_up** (rules R1–R8, no MEM_* hit).

## Scene 5 — Memory ON (Meko) (1:14.90 – 1:32.17) · UI: Case Investigation, "Investigate with memory ON (Meko)" button

> Now we enable shared memory. FraudShield retrieves the previously confirmed account takeover playbook from Meko. The historical pattern contributes additional evidence. The risk score increases to zero point eight eight, and the system recommends blocking the transaction.

Live result on screen: **0.88 · critical · BLOCK**; rule hits shown with `MEM_ATO-017` contributing +0.30; three retrieved Meko memory IDs listed (opaque identifiers, e.g. `2a42b4b7-…`).

## Scene 6 — Explainability and governance (1:32.17 – 1:47.77) · UI: Case Investigation, scrolled: timeline → agent findings → evidence graph → decision explanation → analyst review

> Every decision is supported by named rules and evidence events. Hypotheses remain separate from confirmed patterns. An analyst must explicitly approve any promotion to collective memory. No agent can autonomously promote its own hypothesis.

On screen: decision explanation cites rule hits, evidence event IDs, Meko memory IDs, counter-evidence, and the `template` explanation source ("LLM never scores risk"). The **promote checkbox remains unchecked** and the review form is never submitted in the video.

## Scene 7 — Benchmark (1:47.77 – 2:09.46) · UI: Benchmark tab (real canonical data)

> In our reproducible benchmark of twenty-four synthetic cases, memory-enabled investigation stopped all ten account takeover cashouts, compared with three of ten without memory. Strict account takeover recall remained one point zero in both modes. These results demonstrate the mechanism, not proven real-world production performance.

On screen: `run_id = bench-20261128T131308-audit-final` — memory_off: P 1.0 / R 1.0 / FPR 0.0 / cashout-stopped 0.30 / delay 4.0 / latency 13.7 ms; memory_on: P 0.9091 / R 1.0 / FPR 0.0714 / cashout-stopped 1.00 / delay 3.0 / latency 39.7 ms (values read from `docs/benchmark_results.json` by the console, not hardcoded).

## Scene 8 — Closing (2:09.46 – 2:28.40) · UI: System Health

> FraudShield Memory demonstrates how defenders can recognize the attacker's sequence, not just individual transactions. By combining explainable agents, deterministic decisions, and governed shared memory, it creates a more context-aware approach to fraud investigation.

## Honest disclosures (what this demo does and does not show)

- **Synthetic data only** — n = 24 labeled cases (10 ATO), 1,041 events; no real customer data anywhere.
- **PostgreSQL 17 only** was executed. YugabyteDB (port 5433) is a design target and was **not** executed or verified.
- **Meko is real but local** (self-hosted, MCP/HTTP JSON-RPC 2.0). No Meko Cloud, no managed endpoint.
- **No promotion to Collective Memory was executed** — the analyst gate exists, is shown, and stays unticked. Zero promotions have ever run in this project.
- **LLM is never in the decision path** — explanations run in `template` mode (0 tokens); the LLM path was never exercised. Confidence scores gate hypothesis ingestion only (≥0.5); the decision moves only on signed rule weights.
- **Benchmark honesty** — recall is 1.0 in **both** modes; the measured delta is cashout interception (0.30 → 1.00) and one event of detection delay (4.0 → 3.0). One strict-ATO false positive under memory_on (CASE-CNP-0000, step_up 0.38) is disclosed in the UI and docs. Thresholds were not secretly retuned for the demo; the disclosed 0.58→0.60 `high`-boundary history is documented in the README.
- **Latency** ~13.7 → 39.7 ms is a sandbox measurement, not a production SLO.
- Videos are captured from the **real running application** (Streamlit console + FastAPI + local Meko + PostgreSQL) — no mockups, no re-created screens, no post-hoc compositing of fake UI.
