# TheyCareForYou

Open NHS data for Somerset hospitals, with provenance for every number. Read `docs/plan.md` first; check new work against it.
Also follow `C:\Users\drysd\Documents\agent-learnings\LEARNINGS.md` where it applies (it was written for a desktop app).

## Run and test (from `somerset_health_map/`)

- Build: `python build.py` (rewrites index.html, lineage.json, places.json, provenance.json).
- Serve: `python chat_server.py` → http://127.0.0.1:8765. Restarting means restarting this process.
- Test: `python -m pytest` (~1 min, all). `-m "not e2e"` for the 2-second set. `UPDATE_BASELINE=1` only after an intended visible change. `RUN_LLM_TESTS=1` costs money.
- The pre-commit hook (`scripts/pre-commit`, install with `scripts/install-hooks.sh`) runs a secrets scan and the fast tests. Never use `--no-verify`.

## Decisions already made

- Hospitals first. Only NHS-run sites on the page and in the chat. No independent, primary-care or non-NHS sites.
- Text has to justify itself: no explanatory paragraphs, short labels, details on click.
- Every new dataset: a `STEP` dict in its script, raw file saved under `raw/`, fields with `path` / `raw` / `check`, and one published figure pinned in `tests/test_pipeline.py::test_known_published_figures`.
- Every card metric gets a page in `somerset_health_map/metrics/<id>.json` (schema in `metrics/SCHEMA.md`): every claim cites a source that was read; 'documented' gaming needs a source showing it happened, otherwise phrase it as a question; examples from our data carry an evidence check.
- Trust-level figures (RTT, A&E, corridor care, complaints) are marked trust-wide on site cards; never present them as the site's own.
- Lineage is read from `STEP` dicts with `ast`; scripts are never run to build the graph.
- Libraries: Cytoscape.js + dagre, Leaflet, pandas, pytest, Playwright with installed Chrome. No Kedro.
- Chat model: `deepseek/deepseek-v4-pro` via OpenRouter.

## Git

- Work on `dev`. Commit locally after every finished piece. Pushing to GitHub (public repo) needs Alex's go.
- Never commit `.secrets/`, keys, or patient-level data. Never read or print the OpenRouter key.

## Gotchas

- Windows: Python reads heredoc stdin as cp1252. Write patches containing non-ASCII (×, ·, ✓) to a script file and run that.
- ODS API: `Offset=0` returns 406, so omit it on page 1. Search shows only the primary role; search `NonPrimaryRoleId` separately. Merged trusts still say `Status: Active`: use the Legal date `End`.
- ODS lists organisations, not services: one hospital building has dozens of records (Musgrove 44).
- RTT can't split Musgrove from Yeovil (both RH5); A&E is per trust.
- A&E 4-hour % = 1 − over-4h / all attendances, all types including booked.
- MHSDS is long format: never sum across MEASURE_IDs.
