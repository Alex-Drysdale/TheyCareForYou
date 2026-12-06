"""Local web server for the map, plus an "Ask the data" chatbot over the project's NHS datasets (RTT, A&E, MHSDS, places, complaints, ODS roles).

Serves this folder (index.html, raw/, ...) and two JSON endpoints:
  POST /api/tool  {"name": ..., "args": {...}}           run one data tool directly (no LLM)
  POST /api/chat  {"messages": [{"role", "content"}...]} chat with an LLM that calls the data tools

The LLM is reached through OpenRouter (OpenAI-compatible chat completions API). The model never sees
the raw files; it calls the read-only tools below, which run pandas on the local copy and return
small JSON results. Only those results and your questions are sent to OpenRouter.

Key: OPENROUTER_API_KEY environment variable, or the file .secrets/openrouter_key (git-ignored).
Model: CHAT_MODEL environment variable, default deepseek/deepseek-v4-pro.

Run: python chat_server.py   then open http://127.0.0.1:8765/
"""
import http.server
import json
import math
import os
import pathlib
import socketserver
import time
import urllib.error
import urllib.request
import zipfile

import pandas as pd

HERE = pathlib.Path(__file__).parent
DATA_ZIP = HERE / "raw" / "rtt_full_extract_sep26.zip"
PORT = int(os.environ.get("PORT", "8765"))
MODEL = os.environ.get("CHAT_MODEL", "deepseek/deepseek-v4-pro")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MAX_TOOL_ROUNDS = 16
MAX_ROWS_OUT = 200

# ---------------------------------------------------------------- data

ROOT = HERE.parent
STEP = {"id": "chat", "label": "chat_server.py", "does": "Load the tables for the Ask the data tab; the AI queries them with read-only tools",
        "inputs": ["metrics/registry.json", "diagnostics.json", "cancer.json", "community.json", "ed12h.json", "ambulance.json", "mhaccess.json", "lda.json", "raw/rtt_full_extract_sep26.zip", "raw/ae/ae_sep26.csv", "raw/ae/ae_oct26.csv", "raw/corridor/Corridor-Care-Publication-2026.10-October-prov-v1-csv.csv", "raw/corridor/Corridor-Care-Publication-2026.09-September-final-v1-csv.csv", "raw/mh/mhsds_sep26_performance.zip",
                   "places.json", "estate.json", "raw/complaints_gp_rows.csv", "raw/complaints_hospital_site_rows.csv", "raw/complaints_hospital_org_rows.csv"],
        "outputs": ["view:Ask the data"]}
DATASETS = {}  # id -> {"df", "title", "file", "period", "notes", "default_columns"}


def _load(ds_id, title, file, period, notes, loader, default_columns=None):
    t = time.time()
    try:
        df = loader()
    except FileNotFoundError as e:
        print(f"  {ds_id}: skipped ({e})", flush=True)
        return
    DATASETS[ds_id] = {"df": df, "title": title, "file": file, "period": period, "notes": notes,
                       "default_columns": default_columns}
    print(f"  {ds_id}: {len(df):,} rows x {len(df.columns)} columns ({time.time() - t:.1f}s)", flush=True)


def _zip_csv(path, **kw):
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.endswith(".csv"))
        return name, pd.read_csv(z.open(name), **kw)


print("Loading datasets...", flush=True)
CSV_NAME, _rtt = _zip_csv(DATA_ZIP, low_memory=False)
WEEK_COLS = [c for c in _rtt.columns if c.startswith("Gt ") and c.endswith("SUM 1")]
_load("rtt", "Referral to treatment (RTT) waiting times, full national extract", CSV_NAME, str(_rtt["Period"].iloc[0]),
      f"""NHS England Consultant-led Referral to Treatment (RTT) waiting times, full CSV extract, {_rtt['Period'].iloc[0]}. England only.
Source: https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/
Each row = one provider (hospital trust or independent provider) x commissioner (sub-ICB / ICB) x RTT part x treatment function.
Providers are whole trusts, not hospital sites. GP practices do not appear (they refer patients; the clock starts when the referral is received).
RTT Part Type: Part_2 = incomplete pathways (people still waiting at month end, the headline waiting list);
Part_2A = incomplete pathways with a decision to admit; Part_1A = completed admitted pathways; Part_1B = completed non-admitted pathways;
Part_3 = new RTT periods (clock starts) in the month.
Treatment Function Code C_999 / name 'Total' is the all-specialties total row: exclude it when summing across specialties to avoid double counting.
The {len(WEEK_COLS)} columns 'Gt 00 To 01 Weeks SUM 1' ... 'Gt 104 Weeks SUM 1' count patients by completed weeks waited.
Use 'Total All' as the patient count for every part: it always equals the week bins plus unknown clock starts.
'Total' and 'Patients with unknown clock start date' are only filled for completed pathways (Part_1A, Part_1B) and are blank (NaN)
for Part_2, Part_2A and Part_3, so summing 'Total' gives 0 for the waiting list. Part_3 has no week bins at all, only 'Total All'.
Commissioner Org Code NONC = non-English commissioners; NHS England's published England total excludes them.
Within 18 weeks = sum of the first 18 week bins. Over 52 weeks = bins from 'Gt 52 To 53' upward.
RTT covers consultant-led elective care, including cancer patients on consultant-led pathways; obstetrics (maternity) is excluded.""",
      lambda: _rtt, default_columns=list(_rtt.columns[:13]) + ["Total All"])
del _rtt


def _ae():
    frames = []
    for f in sorted((HERE / "raw" / "ae").glob("ae_*26.csv")):
        d = pd.read_csv(f)
        frames.append(d[d["Org Code"] != "TOTAL"])
    d = pd.concat(frames, ignore_index=True)
    d.insert(1, "Month", d["Period"].str.replace("MSitAE-", "").str.title())
    return d


_load("ae", "A&E attendances and emergency admissions, every provider", "raw/ae/ae_sep26.csv + ae_oct26.csv", "September and October 2026",
      """NHS England monthly A&E Attendances and Emergency Admissions, one row per provider per month (September and October 2026). England only.
Source: https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/
Providers are trusts (not individual hospitals) plus some GP practices, walk-in centres and urgent treatment centres that run 'Other' (type 3) departments.
The publisher's England TOTAL row has been removed, so summing a column over one Month gives the England total. Filter on Month before summing.
Department types: Type 1 = major consultant-led 24-hour emergency department; Type 2 = single-specialty (e.g. eye hospital);
'Other A&E Department' = type 3 (urgent treatment centres, minor injury units, walk-in centres). 'Booked Appointments' columns are booked attendances.
The 4-hour standard: % within 4 hours = 1 - (sum of all 'Attendances over 4hrs ...' columns) / (sum of all 'A&E attendances ...' columns).
Use the ae_performance tool, which does this calculation. NHS England reported England as 74.0% within 4 hours in October 2026 and 74.4% in September.
'Patients who have waited 12+ hrs from DTA to admission' = trolley waits: 12+ hours from decision to admit to admission.""",
      _ae)


def _corridor():
    frames = [pd.read_csv(f, dtype=str) for f in sorted((HERE / "raw" / "corridor").glob("Corridor-Care-Publication-*-csv.csv"))]
    d = pd.concat(frames, ignore_index=True)
    d.insert(0, "Month", pd.to_datetime(d["Period"], format="%d-%b-%y").dt.strftime("%B-%Y"))
    d["VALUE"] = pd.to_numeric(d["Value"].str.replace(",", ""), errors="coerce")
    return d


_load("corridor", "Corridor care, every acute trust, daily", "raw/corridor/*-csv.csv", "September and October 2026 (October provisional)",
      """NHS England Corridor Care publication (UEC Daily SitRep), one row per organisation per subject per day, plus monthly averages.
Source: https://www.england.nhs.uk/statistics/statistical-work-areas/corridor-care-urgent-and-emergency-care-daily-situation-reports/
Subject: CorridorCare_ED = patients who received corridor care for more than 45 minutes in the emergency department that day (midnight to midnight; counts instances, a patient can count twice; excludes ambulance handover delays).
CorridorCare_bed_adult / _paeds / _total = patients on a ward outside a bed space for more than 45 minutes, snapshot at 8am.
Metric: 'Daily' rows or 'Monthly Average' rows. Never mix them. Org Code 'Total' = England, Y5x/Y6x = regions, ICB codes, then trusts (Provider Type set).
VALUE is numeric; NaN means the trust did not submit that day ('-' in Value). 0 means it reported zero.
A trust's monthly average is over the days it submitted. England's published average (2,718 in October 2026, 2,550 in September) is the mean of the England daily totals.
Experimental collection: NHS England says guidance may not be applied consistently between trusts.""",
      _corridor)


def _mhsds():
    _, d = _zip_csv(HERE / "raw" / "mh" / "mhsds_sep26_performance.zip", dtype=str)
    d["VALUE"] = pd.to_numeric(d["MEASURE_VALUE"], errors="coerce")
    for c in d.columns:
        if c not in ("VALUE", "MEASURE_VALUE"):
            d[c] = d[c].astype("category")
    return d


_load("mhsds", "Mental health services monthly statistics (MHSDS), full national file", "raw/mh/mhsds_sep26_performance.zip", "September 2026 (performance)",
      """NHS England Mental Health Services Monthly Statistics (MHSDS), 'Performance' (provisional) file for September 2026. England only.
Source: https://digital.nhs.uk/data-and-information/publications/statistical/mental-health-services-monthly-statistics
LONG FORMAT: one row per BREAKDOWN x organisation (PRIMARY_LEVEL) x optional sub-group (SECONDARY_LEVEL) x measure (MEASURE_ID).
Always filter to ONE MEASURE_ID and ONE BREAKDOWN before comparing or summing; adding values across different measures or breakdowns is meaningless.
BREAKDOWN examples: 'England', 'Provider', 'Sub ICB - GP Practice or Residence', 'ICB of GP Practice or Residence', 'Provider; Age Band', 'Provider; Ethnicity'.
PRIMARY_LEVEL holds codes (e.g. RVN = Avon and Wiltshire MH Partnership, RH5 = Somerset NHS FT, QSL/QOX/QUY = Somerset/BSW/BNSSG ICBs, 'England').
MEASURE_VALUE is text (small numbers suppressed as '*'); VALUE is the numeric version (NaN where suppressed): use VALUE for maths.
Counts are rounded to the nearest 5 at sub-national level; percentages (e.g. measures ending in a rate/proportion like MHS107b) must not be summed.
REPORTING_PERIOD_START/END: most rows cover September 2026; some measures are rolling 3 months (01/07/2026-30/09/2026) or 12 months (01/10/2025-30/09/2026).
To find a measure, use unique_values on MEASURE_NAME with a 'contains' filter. Definitions: raw/mh/mhsds-combined-metadata-11112026.xlsx.
Common measures (MEASURE_ID: meaning):
  MHS01: people in contact with (with an open referral to) secondary mental health services at month end. Published by 'Provider' and by
         'Sub ICB - GP Practice or Residence' (sub-ICB codes 11X Somerset, 92G BSW, 15C BNSSG), not by ICB code. Sep 2026: England 2,434,789.
  MHS23: open referrals at month end; MHS32: new referrals in the month; MHS29: contacts in the month; MHS57: people discharged from a referral;
  MHS07: people in hospital (open spell) at month end; MHS21: open ward stays; MHS106: acute admissions; MHS107b: % of acute admissions
  with no contact in the previous year (3-month rolling; England 9.52%); MHS95: under-18s supported with at least one contact (12-month rolling);
  CYP23: open children and young people's referrals.
Not every measure is published for every breakdown: if a filter returns nothing, check which BREAKDOWN values exist for that MEASURE_ID.""",
      _mhsds, default_columns=["BREAKDOWN", "PRIMARY_LEVEL", "PRIMARY_LEVEL_DESCRIPTION", "SECONDARY_LEVEL_DESCRIPTION", "MEASURE_ID", "MEASURE_NAME", "MEASURE_VALUE"])

_load("map_places", "Every GP practice and hospital on the map, with its figures", "places.json", "as built",
      """One row per dot on the map: GP practices (from the NHS ODS register) and hospitals (curated list) in Somerset, Bath and North East Somerset and North Somerset.
Columns include type (gp/hospital), code (practice code, or the hospital's trust code), kind, operator, postcode, ward, council_area, lat/lon,
RTT figures (trust-wide for NHS hospitals, see rtt_figures_are_trustwide), A&E 4-hour % (trust-wide, October 2026) and written complaints 2025-26.
Complaints are counts, not rates (not adjusted for practice size). GP practices have no RTT or A&E figures (not published per practice).""",
      lambda: pd.read_json(HERE / "places.json"))

for _f, _t in [("complaints_gp_rows.csv", "GP practices (KO41b)"), ("complaints_hospital_site_rows.csv", "hospital sites (KO41a)"),
               ("complaints_hospital_org_rows.csv", "hospital trusts (KO41a)")]:
    _load("complaints_" + _f.split("_")[1] + ("_site" if "site" in _f else "_org" if "org" in _f else ""),
          f"Written complaints 2025-26, {_t}, local area", f"raw/{_f}", "financial year 2025-26",
          f"""NHS written complaints, financial year 2025-26, {_t}: the verbatim rows for the map's area (sub-ICBs 11X, 92G, 15C for GPs; trusts RH5, RD1, RA7 for hospitals).
Source: https://digital.nhs.uk/data-and-information/publications/statistical/data-on-written-complaints-in-the-nhs
Counts of new complaints received, resolved, and upheld / partly upheld / not upheld; hospital files also have subject areas. Counts, not rates.""",
          lambda _f=_f: pd.read_csv(HERE / "raw" / _f, encoding="utf-8"))


_load("area_sites", "Every NHS-run register site in the map's three council areas", "estate.json", "register as fetched",
      """Every active NHS organisation-register (ODS) organisation or site with a postcode in Somerset, Bath and North East Somerset or North Somerset councils.
All rows are tier 'NHS-run'. category: NHS trust site, NHS trust (headquarters), Community diagnostic centre, Elective surgical hub, ICB. run_by / run_by_code: the organisation operating an NHS trust or independent site;
run_by_status says 'legally closed <date>' when the register still attaches the site to a trust that no longer exists.
The register has no 'hospital' type: an NHS trust site can be a hospital, clinic or office. Located by postcode centre.""",
      lambda: pd.json_normalize([x for x in json.loads((HERE / "estate.json").read_text(encoding="utf-8"))["sites"] if x["tier"] == "NHS-run"]).assign(roles=lambda d: d["roles"].str.join(", ")))


DEFAULT_DATASET = "rtt"

FILTER_SCHEMA = {
    "type": "array",
    "description": "Optional row filters, all ANDed. Example: [{\"column\": \"RTT Part Type\", \"op\": \"==\", \"value\": \"Part_2\"}]",
    "items": {
        "type": "object",
        "properties": {
            "column": {"type": "string"},
            "op": {"type": "string", "enum": ["==", "!=", "in", "not in", "contains", ">", ">=", "<", "<="]},
            "value": {"description": "A value, or a list of values for 'in' / 'not in'."},
        },
        "required": ["column", "op", "value"],
    },
}


class ToolError(Exception):
    pass


def _ds(dataset):
    d = dataset or DEFAULT_DATASET
    if d not in DATASETS:
        raise ToolError(f"No dataset {d!r}. Available: {list(DATASETS)}")
    return DATASETS[d]["df"]


def _col(df, name):
    if name in df.columns:
        return name
    low = {c.lower(): c for c in df.columns}
    if name.lower() in low:
        return low[name.lower()]
    close = [c for c in df.columns if name.lower() in c.lower()][:8]
    elsewhere = [k for k, v in DATASETS.items() if v["df"] is not df and name.lower() in {c.lower() for c in v["df"].columns}]
    where = next((k for k, v in DATASETS.items() if v["df"] is df), "?")
    raise ToolError(f"No column named {name!r} in dataset {where!r}."
                    + (f" That column is in dataset(s) {elsewhere}: pass dataset=\"{elsewhere[0]}\"." if elsewhere else "")
                    + (f" Did you mean one of {close}?" if close else " Call list_columns to see them."))


def _filtered(df, filters):
    for f in filters or []:
        c, op, v = _col(df, f["column"]), f["op"], f.get("value")
        s = df[c]
        if op in ("in", "not in"):
            vals = v if isinstance(v, list) else [v]
            m = s.isin(vals)
            df = df[m if op == "in" else ~m]
        elif op == "contains":
            df = df[s.astype(str).str.contains(str(v), case=False, na=False, regex=False)]
        elif op in ("==", "!="):
            m = (s == v) if not (isinstance(v, str) and pd.api.types.is_numeric_dtype(s)) else (s == float(v))
            df = df[m if op == "==" else ~m]
        else:
            num = pd.to_numeric(s, errors="coerce")
            v = float(v)
            df = df[{">": num > v, ">=": num >= v, "<": num < v, "<=": num <= v}[op]]
    return df


def _vc(s):
    vc = s.value_counts(dropna=False)
    return vc[vc > 0]  # categoricals list unused categories with 0


def _mh_warning(df, dataset):
    if dataset != "mhsds":
        return None
    w = []
    if df["MEASURE_ID"].nunique() > 1:
        w.append(f"rows span {df['MEASURE_ID'].nunique()} different measures")
    if df["BREAKDOWN"].nunique() > 1:
        w.append(f"rows span {df['BREAKDOWN'].nunique()} breakdowns")
    return ("MHSDS is long format and " + " and ".join(w) + ": sums or averages across them are meaningless. Filter to one MEASURE_ID and one BREAKDOWN.") if w else None


def _clean(x):
    """Make pandas/numpy values JSON-safe."""
    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if hasattr(x, "item"):
        x = x.item()
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return None
    if isinstance(x, float):
        return round(x, 4)
    return x


def t_list_datasets():
    return {"datasets": [{"dataset": k, "title": v["title"], "period": v["period"], "rows": len(v["df"]), "columns": len(v["df"].columns),
                          "file": v["file"]} for k, v in DATASETS.items()],
            "note": "Pass dataset=<id> to every other tool. Call dataset_info(dataset) before working with a dataset for the first time."}


def t_dataset_info(dataset=None):
    _ds(dataset)  # validates the id
    d = DATASETS[dataset or DEFAULT_DATASET]
    return {"dataset": dataset or DEFAULT_DATASET, "title": d["title"], "period": d["period"], "file": d["file"],
            "rows": len(d["df"]), "columns": len(d["df"].columns), "notes": d["notes"]}


def t_list_columns(dataset=None):
    df = _ds(dataset)
    out = []
    for c in df.columns:
        s = df[c]
        out.append({"column": c, "dtype": str(s.dtype), "non_null": int(s.notna().sum()),
                    "nulls": int(s.isna().sum()), "distinct": int(s.nunique()),
                    "example": _clean(s.dropna().iloc[0]) if s.notna().any() else None})
    return {"dataset": dataset or DEFAULT_DATASET, "row_count": len(df), "columns": out}


def t_unique_values(column, filters=None, limit=50, dataset=None):
    df = _ds(dataset)
    c = _col(df, column)
    s = _filtered(df, filters)[c]
    vc = _vc(s)
    limit = max(1, min(int(limit), MAX_ROWS_OUT))
    return {"column": c, "distinct": int(len(vc)), "rows_considered": len(s),
            "values": [{"value": _clean(k), "rows": int(v)} for k, v in vc.head(limit).items()],
            "truncated": len(vc) > limit}


def t_value_counts(column, filters=None, top_n=10, weight_column=None, dataset=None):
    df0 = _ds(dataset)
    c = _col(df0, column)
    df = _filtered(df0, filters)
    if weight_column:
        w = _col(df0, weight_column)
        vc = df.groupby(c, dropna=False, observed=True)[w].sum().sort_values(ascending=False)
        label = f"sum of {w}"
    else:
        vc = _vc(df[c])
        label = "rows"
    top_n = max(1, min(int(top_n), MAX_ROWS_OUT))
    total = float(vc.sum()) or 1.0
    items = [{"value": _clean(k), label: _clean(v), "share_pct": round(100 * float(v) / total, 2)} for k, v in vc.head(top_n).items()]
    return {"column": c, "measure": label, "distinct": int(len(vc)), "rows_considered": len(df), "top": items,
            "warning": _mh_warning(df, dataset) if weight_column else None,
            "chart": {"type": "bar", "title": f"{c}: top {len(items)} by {label}",
                      "labels": [str(i["value"]) for i in items], "values": [i[label] for i in items]}}


def t_describe_column(column, filters=None, bins=12, dataset=None):
    df0 = _ds(dataset)
    c = _col(df0, column)
    s = _filtered(df0, filters)[c]
    if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
        d = s.describe(percentiles=[.05, .25, .5, .75, .95])
        stats = {k: _clean(v) for k, v in d.items()}
        stats.update(sum=_clean(s.sum()), nulls=int(s.isna().sum()), zeros=int((s == 0).sum()),
                     skew=_clean(s.skew()), distinct=int(s.nunique()))
        nn = s.dropna()
        chart = None
        if len(nn) and nn.max() > nn.min():
            if nn.min() >= 0 and (nn.skew() or 0) > 3:
                # skewed counts: 1-2-5 log bands (0, 1, 2-4, 5-9, 10-19, 20-49, ...)
                edges, k = [0, 1], 1
                while edges[-1] <= nn.max():
                    for m in (2, 5, 10):
                        edges.append(m * k)
                    k *= 10
                edges = sorted(set(edges))
                labels, values = [], []
                for lo, hi in zip(edges, edges[1:]):
                    n = int(((nn >= lo) & (nn < hi)).sum())
                    if lo > nn.max():
                        break
                    labels.append(f"{lo:,}" if hi - lo == 1 else f"{lo:,}–{hi - 1:,}")
                    values.append(n)
                title = f"Distribution of {c} ({len(nn):,} non-null rows, log-scale bands because it is highly skewed)"
            else:
                counts, edges = pd.cut(nn, bins=max(2, min(int(bins), 40)), retbins=True)
                hist = counts.value_counts(sort=False)
                labels = [f"{max(edges[i], nn.min()):,.1f}–{edges[i + 1]:,.1f}" for i in range(len(edges) - 1)]
                values = [int(v) for v in hist.values]
                title = f"Distribution of {c} ({len(nn):,} non-null rows)"
            chart = {"type": "bar", "title": title, "labels": labels, "values": values}
        return {"column": c, "kind": "numeric", "stats": stats, "chart": chart,
                "warning": _mh_warning(_filtered(df0, filters), dataset),
                "note": "Heavily skewed counts are common: most rows are small cells (e.g. provider x commissioner x specialty)."}
    vc = _vc(s)
    return {"column": c, "kind": "categorical", "rows": len(s), "distinct": int(len(vc)), "nulls": int(s.isna().sum()),
            "most_common": [{"value": _clean(k), "rows": int(v)} for k, v in vc.head(10).items()],
            "mean_length": _clean(s.dropna().astype(str).str.len().mean())}


def t_preview_rows(filters=None, columns=None, limit=10, sort_by=None, descending=True, dataset=None):
    df0 = _ds(dataset)
    df = _filtered(df0, filters)
    if sort_by:
        df = df.sort_values(_col(df0, sort_by), ascending=not descending)
    default = DATASETS[dataset or DEFAULT_DATASET]["default_columns"] or list(df0.columns[:14])
    cols = [_col(df0, c) for c in columns] if columns else default
    limit = max(1, min(int(limit), 50))
    return {"rows_matching": len(df), "columns": cols,
            "rows": [[_clean(v) for v in r] for r in df[cols].head(limit).itertuples(index=False)]}


def t_group_aggregate(group_by, value_column, func="sum", filters=None, top_n=20, ascending=False, dataset=None):
    df0 = _ds(dataset)
    gb = [_col(df0, g) for g in (group_by if isinstance(group_by, list) else [group_by])]
    v = _col(df0, value_column)
    if func not in ("sum", "mean", "median", "min", "max", "count", "nunique"):
        raise ToolError("func must be one of sum, mean, median, min, max, count, nunique")
    df = _filtered(df0, filters)
    res = df.groupby(gb, dropna=False, observed=True)[v].agg(func).sort_values(ascending=bool(ascending))
    top_n = max(1, min(int(top_n), MAX_ROWS_OUT))
    rows = [{"group": _clean(list(k) if isinstance(k, tuple) else k), "value": _clean(val)} for k, val in res.head(top_n).items()]
    warn = None
    if dataset == "mhsds":
        per_group = df.groupby(gb, observed=True)[["MEASURE_ID", "BREAKDOWN"]].nunique()
        if len(per_group) and (per_group.max() > 1).any() and func in ("sum", "mean", "median"):
            warn = "Some groups mix several MEASURE_IDs or BREAKDOWNs, so this aggregate is meaningless. Filter to one MEASURE_ID and one BREAKDOWN (or group by them)."
    return {"group_by": gb, "value": f"{func}({v})", "groups": int(len(res)), "rows_considered": len(df), "result": rows, "warning": warn,
            "chart": {"type": "bar", "title": f"{func} of {v} by {', '.join(gb)}",
                      "labels": [" / ".join(map(str, r["group"])) if isinstance(r["group"], list) else str(r["group"]) for r in rows],
                      "values": [r["value"] for r in rows]}}


def t_wait_distribution(filters=None, band_weeks=4):
    """Domain helper: sum the weekly bins over the filtered RTT rows and summarise waits."""
    df = _filtered(_ds("rtt"), filters)
    bins = df[WEEK_COLS].sum(min_count=1).fillna(0).astype(float).values
    total = bins.sum()
    if not total:
        raise ToolError("No week-bin data for these rows (Part_3 has none; try RTT Part Type == Part_2).")
    half, run, median = total / 2, 0.0, None
    for wk, n in enumerate(bins):
        if run + n >= half:
            median = wk + (half - run) / n
            break
        run += n
    p92 = None
    run = 0.0
    for wk, n in enumerate(bins):
        if run + n >= 0.92 * total:
            p92 = wk + (0.92 * total - run) / n
            break
        run += n
    bw = max(1, int(band_weeks))
    labels, values = [], []
    for i in range(0, 104, bw):
        labels.append(f"{i}–{min(i + bw, 104)} wk")
        values.append(float(bins[i:i + bw].sum()))
    labels.append("104+ wk")
    values.append(float(bins[104:].sum()))
    total_rows_c999 = int((df["Treatment Function Code"] == "C_999").sum())
    warn = None
    if total_rows_c999 and total_rows_c999 != len(df) and (df["Treatment Function Code"] != "C_999").any():
        warn = "Filtered rows mix the C_999 'Total' rows with individual specialties, so patients are double counted. Filter Treatment Function Code == C_999 (or != C_999)."
    return {"rows_considered": len(df), "patients": int(total), "within_18_weeks_pct": round(100 * bins[:18].sum() / total, 2),
            "over_52_weeks": int(bins[52:].sum()), "over_52_weeks_pct": round(100 * bins[52:].sum() / total, 2),
            "over_104_weeks": int(bins[104:].sum()), "median_weeks_interpolated": round(median, 2),
            "week_by_which_92pct_seen": round(p92, 2) if p92 is not None else None, "warning": warn,
            "chart": {"type": "bar", "title": f"Patients by weeks waited ({int(total):,} patients)", "labels": labels, "values": values}}


def t_ae_performance(filters=None, group_by=None, top_n=20, ascending=True):
    """A&E 4-hour performance (all types, and type 1 only) over the filtered rows, optionally per group."""
    df = _filtered(_ds("ae"), filters)
    if df["Month"].nunique() > 1 and not (group_by and "Month" in [g.title() for g in (group_by if isinstance(group_by, list) else [group_by])]):
        raise ToolError(f"Rows cover {df['Month'].nunique()} months; filter Month (e.g. 'October-2026') or include Month in group_by.")
    att = [c for c in df.columns if c.startswith("A&E attendances")]
    over = [c for c in df.columns if c.startswith("Attendances over 4hrs")]
    t1a = ["A&E attendances Type 1", "A&E attendances Booked Appointments Type 1"]
    t1o = ["Attendances over 4hrs Type 1", "Attendances over 4hrs Booked Appointments Type 1"]

    def summ(d):
        a, o, a1, o1 = d[att].sum().sum(), d[over].sum().sum(), d[t1a].sum().sum(), d[t1o].sum().sum()
        return {"attendances": int(a), "over_4h": int(o), "pct_within_4h": round(100 * (1 - o / a), 2) if a else None,
                "type1_attendances": int(a1), "type1_pct_within_4h": round(100 * (1 - o1 / a1), 2) if a1 else None,
                "waits_12h_from_decision_to_admit": int(d["Patients who have waited 12+ hrs from DTA to admission"].sum())}
    out = {"rows_considered": len(df), "overall": summ(df)}
    if group_by:
        gb = [_col(df, g) for g in (group_by if isinstance(group_by, list) else [group_by])]
        rows = [{"group": _clean(list(k) if isinstance(k, tuple) else k), **summ(g)} for k, g in df.groupby(gb)]
        rows = [r for r in rows if r["attendances"]]
        rows.sort(key=lambda r: (r["pct_within_4h"] is None, r["pct_within_4h"]), reverse=not ascending)
        top_n = max(1, min(int(top_n), MAX_ROWS_OUT))
        out["groups"] = rows[:top_n]
        out["chart"] = {"type": "bar", "title": "% within 4 hours (all types)",
                        "labels": [" / ".join(map(str, r["group"])) if isinstance(r["group"], list) else str(r["group"]) for r in rows[:top_n]],
                        "values": [r["pct_within_4h"] for r in rows[:top_n]]}
    return out


DS_PROP = {"dataset": {"type": "string", "enum": list(DATASETS), "description": "Which dataset to query (see list_datasets). Always pass it."}}


def _schema(props=None, required=None):
    return {"type": "object", "properties": {**DS_PROP, **(props or {})}, "required": ["dataset"] + (required or [])}


import scorecard as _sc


def t_list_metrics():
    reg = _sc.registry()
    have = {f.stem for f in (HERE / "metrics").glob("*.json")}
    return {"source": reg["ipr"], "metrics": [{"id": m["id"], "area": m["area"], "name": m["name"], "measured_at": m["measured_at"],
            "england": m.get("england_display") or m["england"], "period": m["period"], "page": m["page"] if m["page"] in have else None} for m in reg["metrics"]]}


def t_hospital_scorecard(hospital):
    r = _sc.scorecard(hospital)
    if "error" in r:
        raise ToolError(r["error"] + ". Options: " + ", ".join(r["options"][:30]))
    for m in r["metrics"]:
        m.pop("raw", None); m.pop("check", None)
    return r


def t_metric_page(metric_id, sections=None):
    r = _sc.metric_page(metric_id, sections)
    if "error" in r:
        raise ToolError(r["error"] + ". Pages: " + ", ".join(r["available"]))
    return r


TOOLS = {
    "list_metrics": (t_list_metrics, "The NHS England performance report's 'Access to services' metrics (plus corridor care): id, who is measured, England figure and period, and whether a researched explainer page exists.",
                     {"type": "object", "properties": {}}),
    "hospital_scorecard": (t_hospital_scorecard, "For one hospital on the map: every access metric with the hospital's (or its trust's, or its area body's) figure, England's figure, and a computed verdict (better/worse than England). Says when a metric is not reported for that provider. Use for 'how is X doing' and 'why is X failing'.",
                           {"type": "object", "properties": {"hospital": {"type": "string", "description": "Hospital name, e.g. 'Sulis Hospital Bath' or 'Musgrove'"}}, "required": ["hospital"]}),
    "metric_page": (t_metric_page, "Researched, sourced explainer for one metric: what it is, what counts, how it is recorded, how recording differs between places, how it can be gamed (documented vs possible) and how to improve it. Every item has source ids; sources listed with URLs.",
                    {"type": "object", "properties": {"metric_id": {"type": "string", "description": "Page id from list_metrics / hospital_scorecard (e.g. ae_4h, rtt_18w, corridor_ed)"},
                     "sections": {"type": "array", "items": {"type": "string", "enum": ["what", "counts", "recorded", "differs", "improve", "gaming"]}}}, "required": ["metric_id"]}),
    "list_datasets": (t_list_datasets, "List every dataset you can query, with its id, period and size.", {"type": "object", "properties": {}}),
    "dataset_info": (t_dataset_info, "What a dataset is, where it comes from, and how to read its columns (pitfalls included). Call this before first using a dataset.",
                     _schema()),
    "list_columns": (t_list_columns, "All columns of a dataset with dtype, null count, distinct count and an example value.", _schema()),
    "unique_values": (t_unique_values, "Distinct values of one column with row counts (most frequent first).",
                      _schema({"column": {"type": "string"}, "filters": FILTER_SCHEMA, "limit": {"type": "integer", "default": 50}}, ["column"])),
    "value_counts": (t_value_counts, "Most common values of a column by number of rows, or by the sum of a weight column (e.g. weight_column='Total All' to count RTT patients instead of rows).",
                     _schema({"column": {"type": "string"}, "filters": FILTER_SCHEMA, "top_n": {"type": "integer", "default": 10},
                              "weight_column": {"type": "string"}}, ["column"])),
    "describe_column": (t_describe_column, "Summary statistics and a histogram for a numeric column, or frequency summary for a text column.",
                        _schema({"column": {"type": "string"}, "filters": FILTER_SCHEMA, "bins": {"type": "integer", "default": 12}}, ["column"])),
    "preview_rows": (t_preview_rows, "Show raw rows matching filters, optionally sorted, with chosen columns.",
                     _schema({"filters": FILTER_SCHEMA, "columns": {"type": "array", "items": {"type": "string"}},
                              "limit": {"type": "integer", "default": 10}, "sort_by": {"type": "string"},
                              "descending": {"type": "boolean", "default": True}})),
    "group_aggregate": (t_group_aggregate, "Group rows by one or more columns and aggregate a value column (sum, mean, median, min, max, count, nunique). Sorted by the result.",
                        _schema({"group_by": {"type": "array", "items": {"type": "string"}}, "value_column": {"type": "string"},
                                 "func": {"type": "string", "enum": ["sum", "mean", "median", "min", "max", "count", "nunique"]},
                                 "filters": FILTER_SCHEMA, "top_n": {"type": "integer", "default": 20},
                                 "ascending": {"type": "boolean", "default": False}}, ["group_by", "value_column"])),
    "wait_distribution": (t_wait_distribution, "RTT dataset only: add up the weekly wait bins over the filtered rows and return % within 18 weeks, median wait, 52+/104+ week counts and a banded distribution. Usually filter RTT Part Type == Part_2 and Treatment Function Code == C_999.",
                          {"type": "object", "properties": {"filters": FILTER_SCHEMA, "band_weeks": {"type": "integer", "default": 4}}}),
    "ae_performance": (t_ae_performance, "A&E dataset only: % of attendances within 4 hours (all types, NHS England's headline), type 1 only, and 12-hour trolley waits, over the filtered rows; optionally per group (e.g. group_by ['Org name'] or ['Parent Org']), sorted worst first by default. Filter Month to one month unless grouping by Month.",
                       {"type": "object", "properties": {"filters": FILTER_SCHEMA, "group_by": {"type": "array", "items": {"type": "string"}},
                                                         "top_n": {"type": "integer", "default": 20}, "ascending": {"type": "boolean", "default": True}}}),
}


def run_tool(name, args):
    if name not in TOOLS:
        raise ToolError(f"Unknown tool {name!r}")
    fn = TOOLS[name][0]
    return _clean(fn(**(args or {})))


# ---------------------------------------------------------------- LLM

SYSTEM_PROMPT = """You are a careful data analyst helping someone explore NHS open datasets loaded on their computer.
You can only see the data through the tools; always use them rather than guessing, and never invent numbers.
Datasets (pass dataset=<id> to the tools; call dataset_info(dataset) before first using one, because each has pitfalls):
""" + "\n".join(f"- {k}: {v['title']} ({v['period']}, {len(v['df']):,} rows)" for k, v in DATASETS.items()) + """
How to answer:
- Pick the dataset(s) that fit the question; you may combine several (e.g. look up a trust code in map_places, then query rtt or ae).
- Answer the question asked, concisely, in plain English with the key numbers. Use a small markdown table when listing several values.
- Say which dataset and filters you used.
- Point out data pitfalls when relevant: double counting (RTT C_999 Total rows; MHSDS mixing measures or breakdowns), rows vs patients, trust-level not site-level, one month only, provisional data.
- If a tool returns a warning, take it seriously and fix the query.
- If a question can't be answered from these datasets, say so and say what data would be needed. Facts about the NHS that are not in the data should be labelled as general knowledge, not presented as coming from the data.
- Charts returned by tools are shown to the user automatically; refer to them rather than repeating every value.

""" + (HERE / "agent" / "instructions.md").read_text(encoding="utf-8") + 2 * chr(10) + (2 * chr(10)).join(
    f.read_text(encoding="utf-8") for f in sorted((HERE / "agent" / "skills").glob("*.md")))


def openrouter_key():
    k = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if k:
        return k
    p = HERE / ".secrets" / "openrouter_key"
    if p.exists():
        return p.read_text(encoding="utf-8").strip()
    return None


def call_llm(messages):
    key = openrouter_key()
    if not key:
        raise RuntimeError("No OpenRouter key found. Put it in the OPENROUTER_API_KEY environment variable or in "
                           f"{HERE / '.secrets' / 'openrouter_key'} and restart the server.")
    body = {"model": MODEL, "messages": messages,
            "tools": [{"type": "function", "function": {"name": n, "description": d, "parameters": p}} for n, (_, d, p) in TOOLS.items()],
            "tool_choice": "auto", "max_tokens": 4000}
    req = urllib.request.Request(OPENROUTER_URL, json.dumps(body).encode(), {
        "Authorization": f"Bearer {key}", "Content-Type": "application/json", "X-Title": "NHS data explorer"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"OpenRouter HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:400]}") from None
    if "error" in data:
        raise RuntimeError(f"OpenRouter error: {json.dumps(data['error'])[:400]}")
    return data


def chat(history):
    """Run the tool loop. history: [{role: user|assistant, content: str}] from the browser."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += [{"role": m["role"], "content": str(m["content"])} for m in history if m.get("role") in ("user", "assistant")]
    steps, charts, usage = [], [], {"prompt_tokens": 0, "completion_tokens": 0}
    for _ in range(MAX_TOOL_ROUNDS):
        data = call_llm(messages)
        for k in usage:
            usage[k] += (data.get("usage") or {}).get(k, 0) or 0
        msg = data["choices"][0]["message"]
        calls = msg.get("tool_calls") or []
        if not calls:
            return {"reply": msg.get("content") or "", "steps": steps, "charts": charts, "model": data.get("model", MODEL), "usage": usage}
        messages.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": calls})
        for call in calls:
            name = call["function"]["name"]
            try:
                args = json.loads(call["function"].get("arguments") or "{}")
                result = run_tool(name, args)
                if result.get("chart"):
                    charts.append(result["chart"])
                content = json.dumps({k: v for k, v in result.items() if k != "chart"} | ({"chart": "shown to user"} if result.get("chart") else {}))
                steps.append({"tool": name, "args": args, "ok": True})
            except (ToolError, KeyError, ValueError, TypeError, json.JSONDecodeError) as e:
                content = json.dumps({"error": str(e)})
                steps.append({"tool": name, "args": call["function"].get("arguments"), "ok": False, "error": str(e)})
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": content[:60000]})
    return {"reply": "I stopped after too many tool calls without reaching an answer. Try a narrower question.",
            "steps": steps, "charts": charts, "model": MODEL, "usage": usage}


# ---------------------------------------------------------------- HTTP

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(HERE), **kw)

    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def translate_path(self, path):
        # never serve hidden files or folders (e.g. .secrets/, .git), however the URL is encoded
        real = super().translate_path(path)
        rel = pathlib.Path(real).resolve().relative_to(HERE.resolve()) if pathlib.Path(real).resolve().is_relative_to(HERE.resolve()) else None
        if rel is None or any(part.startswith(".") for part in rel.parts):
            return str(HERE / "__not_found__")
        return real

    def do_GET(self):
        if self.path == "/api/status":
            return self._json(200, {"model": MODEL, "key_present": bool(openrouter_key()),
                                    "datasets": t_list_datasets()["datasets"], "default": DEFAULT_DATASET})
        return super().do_GET()

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            req = json.loads(self.rfile.read(n) or b"{}")
            if self.path == "/api/tool":
                return self._json(200, run_tool(req.get("name"), req.get("args") or {}))
            if self.path == "/api/chat":
                return self._json(200, chat(req.get("messages") or []))
            return self._json(404, {"error": "unknown endpoint"})
        except ToolError as e:
            return self._json(400, {"error": str(e)})
        except Exception as e:  # report, don't crash the server
            return self._json(500, {"error": f"{type(e).__name__}: {e}"})

    def log_message(self, fmt, *args):
        if args and "/api/" in str(args[0]):
            super().log_message(fmt, *args)


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    print(f"Model: {MODEL} via OpenRouter | key {'found' if openrouter_key() else 'NOT found'}", flush=True)
    print(f"Serving {HERE} on http://127.0.0.1:{PORT}/", flush=True)
    Server(("127.0.0.1", PORT), Handler).serve_forever()
