# TheyCareForYou

Follow the number: metric dossiers for Somerset NHS FT (RH5) and RUH Bath (RD1), with provenance for every figure. Read `docs/plan.md` first; `docs/planning/05-refined-plan.md` wins where they differ. Also follow `C:\Users\drysd\Documents\agent-learnings\LEARNINGS.md` where it applies.

## Run and test (from `somerset_health_map/`)

- Build: `python build.py` (rewrites index.html, lineage.json, places.json, provenance.json, and the dossier pages).
- Test: `python -m pytest` (all, ~1 min). `-m "not e2e"` for the fast set. `UPDATE_BASELINE=1` only after an intended visible change. `RUN_LLM_TESTS=1` costs money.
- The local chat server (`python chat_server.py`) is parked; keep its tests passing, but don't extend it.
- The pre-commit hook (`scripts/pre-commit`) runs a secrets scan and the fast tests. Never use `--no-verify`.

## Decisions already made

- **Scope:** dossiers for RTT 18 weeks, A&E 4 hours (with 12-hour waits), cancer 62 days, for RH5 and RD1 only. Everything else goes in `docs/parking-lot.md`, not the build.
- **Ontology:** the types and links live in one file (`somerset_health_map/ontology/`), each node with a source URL, checked by tests.
- **Every figure is recomputed from raw rows**, with a source link, and at least one published figure is pinned in a test. The model never produces a number.
- **Every dataset:** a `STEP` dict literal in its script (lineage reads it with `ast`; scripts aren't run to build the graph), the raw file under `raw/` with its URL, download date and sha256 recorded.
- **Design:** the "Index" system (`docs/design-system.md`, `docs/design/tokens.css`). Tokens and components only. Every public page goes into `DESIGN_PAGES` in `tests/test_design_system.py` and `tests/e2e/test_design_layout.py`, and isn't done until both pass.
- **Gap-report wording:**
  - No first person ("I read", "I wanted"): "This report asks whether…", "From three months of board papers…". There will be many reports.
  - Every report says, near the top, that it was drafted with AI and approved by the editor, and has a "How this was done" section on data provenance. Every figure links to its source.
  - Voice and opinions are fine about metrics and NHS England's reporting.
  - About named trusts, describe what the figures and documents show. Never suggest hiding, gaming or misleading unless a documented finding says so. Gaming stays in the general part of a dossier, with documented cases cited.
  - A "not yet explained" gap is a question about the data, never a charge.
  - Every report has a corrections link. Agents only propose; Alex approves every claim and report. No board claim is ever marked approved by an agent.
- **Trust-level figures** are labelled trust-wide; never present them as one site's.
- Libraries: pandas, pytest, Playwright with installed Chrome, Leaflet (map as a small locator), Cytoscape.js + dagre. No Kedro.

## Overnight runs

- Work from `docs/queue.md`; each task has its own done check, and is done only when it passes.
- One branch per milestone or task. Commit on it after running the full suite. Push the branch; never merge, deploy or touch `main`.
- Never weaken or delete a test to get green. If stuck, write down why in the queue, park the task, move on.
- New ideas go in `docs/parking-lot.md`.
- End every run with `docs/review/YYYY-MM-DD.md`: done (with checks), decisions needed, blocked, branches and how to view them, next tasks.
- Board papers are collected by hand into `raw/board_papers/` (URL, date, hash). No scraping.

## Git

- Never commit `.secrets/`, keys or patient-level data. Never read or print the OpenRouter key.

## Gotchas

- Windows: Python reads heredoc stdin as cp1252. Write patches with non-ASCII (×, ·, ✓) to a script file and run that.
- ODS API: `Offset=0` returns 406; search shows only the primary role; merged trusts still say Active (use the legal End date).
- RTT can't split Musgrove from Yeovil (both RH5); A&E is per trust.
- A&E 4-hour % = 1 − over-4h / all attendances, all types including booked.
- MHSDS is long format: never sum across MEASURE_IDs.
- An unread `subprocess.PIPE` blocks a child process once full; log to a file.
- NHS England file links change with every release (random suffixes): record the landing page too.
