# Release checklist — GitHub publication (do NOT push without explicit owner approval)

## Files & hygiene

- [ ] `git status` from repo root — confirm only intended files; no `.env`, `.pytest_cache/`, `__pycache__/`, `*.pyc` tracked.
- [ ] Credential sweep: `grep -riEn "postgres://[^ ]*:[^ ]*@|MEKO_TOKEN=[A-Za-z0-9]|FS_LLM_API_KEY=[A-Za-z0-9]|sk-[A-Za-z0-9]{10}" .` → only `.env.example` placeholders may appear (and only with empty values).
- [ ] No `.env` in tree; `.env.example` committed instead.
- [ ] `requirements.txt` pinned; `python3 -m pytest -q` passes on a fresh venv.
- [ ] LICENSE present (MIT); README references it.
- [ ] No virtualenv (`venv/`, `.venv/`) or caches committed (enforced by `.gitignore`).
- [ ] Benchmark artifact `docs/benchmark_results.json` matches canonical run — do not hand-edit; regenerate only via `scripts/run_benchmark.py` and disclose the new run_id if you do.

## Demo video size

- `demo/FraudShield_Memory_Demo.mp4` (~1920×1080, H.264+AAC, ~2–3 min) is small enough (< 50 MB) for normal git hosting, and `.gitattributes` marks `*.mp4` for Git LFS. Choose one:
  1. **Git LFS** — `git lfs install && git lfs track "*.mp4"` (the `.gitattributes` here already declares it) then push normally; viewers need LFS enabled.
  2. **External hosting** — upload the MP4 to GitHub Releases / object storage / video host; link it in `README.md` (`## Demo video`) instead of committing the binary. Remove it from the tree first.
- Do not silently omit the video; whichever route you pick, the README must link a playable copy.

## Content accuracy gates (all must hold)

- [ ] Benchmark numbers in README/docs/deck/artifacts all match `bench-20261128T131308-audit-final`; latency is the only machine-dependent field.
- [ ] "Recall 1.0 in both modes" and "no recall improvement claimed" present.
- [ ] Strict-ATO FP disclosed: CASE-CNP-0000 (step_up 0.38; any-fraud → true positive).
- [ ] Threshold history disclosed: 0.58→0.60 `high` boundary; equality-inclusive thresholds.
- [ ] YugabyteDB stated as NOT executed; Meko Cloud stated as NOT tested; LLM stated as template/0 tokens; promotion stated as never executed.
- [ ] Screenshots (`screenshots/`) are real captures of the running app — no staged/generated imagery.
- [ ] `FINAL_DELIVERY_REPORT.md` present and statuses honest (VERIFIED / NOT VERIFIED / NOT IMPLEMENTED).

## Publication steps (owner only)

```bash
cd FraudShield-Memory
git init -b main && git add -A
git commit -m "FraudShield Memory — synthetic ATO investigation prototype (ContextCon 03)"
# create the empty repo on GitHub, then:
git remote add origin git@github.com:<owner>/<repo>.git
git push -u origin main
```

Or keep the existing private remote and push normally. **No push or repository creation has been performed as part of this work; it awaits your explicit instruction.**

---

## Audit outcome — 2026-11-30 (this tree, pre-publication)

Executed as part of the delivery QA pass; publication itself remains owner-only.

- [x] **Credential sweep** — `grep -riEn "postgres://[^ ]*:[^ ]*@|MEKO_TOKEN=[A-Za-z0-9]|FS_LLM_API_KEY=[A-Za-z0-9]|sk-[A-Za-z0-9]{10}" .` → **clean** (only `.env.example` placeholder `fraudshield:fraudshield@127.0.0.1` and docs examples with `user:pass`; no real secrets anywhere).
- [x] **No `.env` in tree**; `.env` is gitignored (`.gitignore` lines 71–77, `!.env.example` preserved).
- [x] **`requirements.txt` pinned** (13 entries, exact `==`); `python3 -m pytest` passes: **24/24 with `MEKO_LIVE=1` against live local Meko** (default run: 22 passed, 2 live-gated skips — `MEKO_LIVE` smoke tests by design).
- [x] **LICENSE** present (MIT); README references it.
- [x] **No virtualenv/caches in tree** (`.pytest_cache/`, `__pycache__/`, `*.pyc` removed 2026-11-30; `.gitignore` also enforces).
- [x] **Benchmark artifact intact** — `docs/benchmark_results.json` sha256 prefix `ddefe3443ff40a37`, `run_id = bench-20261128T131308-audit-final`, mtime 2026-11-28; never hand-edited.
- [x] **Video sizes** — `demo/FraudShield_Memory_Demo.mp4` 6.7 MB (<50 MB): small enough for git hosting; `.gitattributes` declares `*.mp4` for Git LFS if preferred (option 1 above) or attach to a GitHub Release and link it (option 2). Owner's choice; not executed here.
- [x] **Screenshots** — 13 files, all 1600×900, captured from the running app.
- [x] **Content accuracy gates** — benchmark numbers match canonical run; recall 1.0 both modes stated; strict-ATO FP disclosed (CASE-CNP-0000, step_up 0.38); threshold history disclosed (0.58→0.60, equality-inclusive); YugabyteDB NOT executed / Meko Cloud NOT tested / LLM = template (0 tokens) / promotion never executed — all stated in README + `docs/limitations.md`.
- [x] **`FINAL_DELIVERY_REPORT.md`** present at repo root; statuses are VERIFIED / NOT VERIFIED / NOT IMPLEMENTED.
- [ ] `git init` / commit / push — **not done; awaits explicit owner instruction.** Working tree is not a git repo locally.
