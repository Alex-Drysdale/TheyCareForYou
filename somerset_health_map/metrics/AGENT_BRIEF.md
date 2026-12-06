# Brief for metric data + research agents

Project: C:\Users\drysd\OneDrive\Documents\ontology\somerset_health_map (Python 3.12, pandas; run scripts with `python -I`).
Goal: for your metrics from the NHS England Integrated Performance Report (IPR, Nov 2026, "Access to services"),
(1) get the published open data, (2) reproduce the IPR's England figure, (3) extract the figures for our local organisations,
(4) research a metric explainer page.

## Hard rules
- Only CREATE new files: `<family>.py`, `<family>.json`, `raw/<family>/...`, `metrics/research_<metric_id>.json`, `tests/test_<family>.py`.
  Do NOT edit any existing file. Do NOT git commit. Do not touch `.secrets/`.
- Downloads: from official publisher pages only (england.nhs.uk, digital.nhs.uk, gov.uk, ons.gov.uk). Save the raw file you used under `raw/<family>/` unchanged.
  Prefer CSV; keep total raw size under ~60 MB (no single file over 50 MB; if a zip is bigger, keep only the extracted CSV you need).
- Never invent numbers. If you cannot reproduce the IPR England figure, say so and show what you got.

## The script `<family>.py`
- Top-level literal `STEP = {"id": "<family>", "label": "<family>.py", "does": "...", "inputs": ["raw/<family>/<file>"], "rules": ["<family>.py:ORGS"], "outputs": ["raw/<family>/<family>_local_rows.csv", "<family>.json"]}` (literals only, it is read with ast.literal_eval).
- `ORGS = {...}` literal: the org codes you keep (verify each code appears in the data).
- Writes `raw/<family>/<family>_local_rows.csv`: the publisher's rows for ORGS plus the England row(s), columns unchanged.
- Writes `<family>.json`:
  {"_meta": {"period": "September 2026", "source_url": "...", "landing_page": "...", "published": "YYYY-MM-DD", "processed": iso,
             "england": {"<metric_id>": value}, "ipr_england": {"<metric_id>": value from IPR}, "method": {"<metric_id>": "how computed, one sentence"}},
   "<org code>": {"name": "...", "<metric_id>": {"value": x, "num": n, "den": d, "period": "...",
                                                "raw": {"file": "raw/<family>/<family>_local_rows.csv", "format": "csv", "find": {col: val, ...}, "columns": [...]},
                                                "check": {"type": "ratio_pct"|"one_minus_ratio_pct"|"sum"|"equals"|"mean", ...same shape as below..., "expect": x}}}}
  Check types (the site recomputes these from the raw rows): equals {column}; sum {columns}; ratio_pct {num:[cols], den:[cols], dp}; one_minus_ratio_pct {num, den, dp}; mean {column, dp}; count_values {column}.
  The `find` must select exactly the rows the check needs from the local rows CSV (string-equal matching on CSV values).
- `tests/test_<family>.py`: pytest; assert England figure == IPR figure (to the IPR's rounding), and each org's check recomputes from the CSV.

## Local organisations (verify codes in the data; drop any that are not present and say so)
- Acute trusts: RH5 Somerset NHS FT, RD1 Royal United Hospitals Bath NHS FT, RA7 Bristol NHS FT (merged UHBW + North Bristol in 2026).
- Independent providers on our map (only if they report): G3Z1Q Sulis Hospital Bath (owned by RUH), NT402 Bath Clinic, NT238 Nuffield Bristol?, NTPH1 Shepton Mallet Treatment Centre.
- Ambulance: South Western Ambulance Service NHS FT (find its code).
- Mental health / community providers serving Somerset, BaNES, North Somerset: Somerset NHS FT (RH5, also MH + community), Avon and Wiltshire Mental Health Partnership (find code), community providers for BaNES and North Somerset (find them; e.g. HCRG Care Group, Sirona care & health).
- ICBs: Somerset, BSW (Bath and North East Somerset, Swindon and Wiltshire), BNSSG (Bristol, North Somerset and South Gloucestershire) — find codes as the data uses them.

## Research pages `metrics/research_<metric_id>.json`
Follow `metrics/SCHEMA.md` exactly; look at `metrics/corridor_ed.json` and `metrics/ae_4h.json` as finished examples.
Sections: what, counts (6-10 scenarios with verdicts from the official guidance), recorded, differs, improve, gaming.
Every item cites a source you actually fetched and read. "documented" gaming only when a source reports it happening (audit, inquiry, regulator, peer-reviewed study, reputable journalism); otherwise "possible", phrased as a question. Errors are not gaming: put them in differs.
Include in `differs` 1-3 items from YOUR local data with an "evidence" block {"label", "raw", "check"} (same raw/check shape as above) that recomputes from your local rows CSV.
Every listed source must be cited at least once. Items under ~45 words. Paraphrase.

## Report back (under 15 lines)
Files written; England figure vs IPR; org codes kept and missing; anything you could not get; items per page section.
