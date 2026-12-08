"""RTT 18-week dossier figures for RH5 and RD1: 13 months of the share waiting 18 weeks or less, and unreported removals.

Inputs: NHS England's monthly RTT "Full CSV data file" zips (raw/rtt/*.zip and raw/rtt_full_extract_sep26.zip),
listed with URL, download date and sha256 in raw/rtt/downloads.json.
Outputs:
  raw/rtt/rtt_dossier_rows.csv : one row per organisation, month and RTT part: the totals every figure is made from
  dossier_data/rtt_18w_figures.json : what dossier.py renders
Method:
  % within 18 weeks = Part_2 (incomplete pathways) weeks 0-18 bins / all week bins, rows for the provider with
                      Treatment Function C_999, summed over commissioners, leaving out rows with no commissioner
                      (Commissioner Org Code NONC), which reproduces NHS England's published provider summaries exactly.
  Unreported removals in month m = Part_2 list at end of m-1 + Part_3 clock starts in m
                                   - (Part_1A + Part_1B completed pathways in m) - Part_2 list at end of m,
                      every term from the "Total All" column (it includes patients with an unknown clock start).
Run: python rtt_dossier.py
"""
import csv
import io
import json
import pathlib
import zipfile

HERE = pathlib.Path(__file__).parent
RAW = HERE / "raw" / "rtt"
ORGS = {"RH5": "Somerset NHS FT", "RD1": "Royal United Hospitals Bath"}
BINS_18 = [f"Gt {i:02d} To {i + 1:02d} Weeks SUM 1" for i in range(18)]
OVERVIEW = {"path": "raw/rtt/RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Sep26-XLS-140K-ojyW5x.xlsx",
            "url": "https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/11/RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Sep26-XLS-140K-ojyW5x.xlsx"}
LANDING = "https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/"

STEP = {"id": "rtt_dossier", "label": "rtt_dossier.py",
        "does": "For RH5, RD1 and England, total each RTT part per month from 13 monthly NHS England files; work out the share within 18 weeks and unreported removals",
        "inputs": ["raw/rtt/downloads.json", "raw/rtt_full_extract_sep26.zip", "raw/rtt/RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Sep26-XLS-140K-ojyW5x.xlsx"],
        "outputs": ["raw/rtt/rtt_dossier_rows.csv", "dossier_data/rtt_18w_figures.json"]}


def manifest():
    return json.loads((RAW / "downloads.json").read_text(encoding="utf-8"))["files"]


def month_label(period):
    """'RTT-September-2026' -> 'Sep 2026'"""
    _, m, y = period.split("-")
    return f"{m[:3]} {y}"


def totals(path):
    """{org: {part: {'all': n, 'within18': n, 'binned': n}}} for RH5, RD1 and ENGLAND (every provider), plus the period."""
    z = zipfile.ZipFile(path)
    r = csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8-sig"))
    bins_all = [c for c in r.fieldnames if c.startswith("Gt ")]
    out, period = {}, None
    for row in r:
        if row["Treatment Function Code"] != "C_999" or row["Commissioner Org Code"] == "NONC":
            continue  # NHS England's provider summaries leave out rows with no commissioner (NONC); so do we
        period = row["Period"]
        part = row["RTT Part Type"]
        for org in ("ENGLAND", row["Provider Org Code"]):
            if org != "ENGLAND" and org not in ORGS:
                continue
            t = out.setdefault(org, {}).setdefault(part, {"all": 0, "within18": 0, "binned": 0})
            t["all"] += int(float(row["Total All"] or 0))
            if part == "Part_2":
                t["within18"] += sum(int(float(row[b] or 0)) for b in BINS_18)
                t["binned"] += sum(int(float(row[b] or 0)) for b in bins_all)
    return period, out


def overview():
    """{'RTT-September-2026': {pct_raw, pct_est, rem_raw, rem_est}} from NHS England's England timeseries (published cells)."""
    import datetime
    from ed12h import read_sheet
    rows = read_sheet(HERE / OVERVIEW["path"], "Full Time Series")
    out = {}
    for r in rows[12:]:
        if len(r) > 43 and r[2] and r[2].replace(".", "").isdigit() and r[42] not in (None, "-"):
            d = datetime.date(1899, 12, 30) + datetime.timedelta(days=int(float(r[2])))
            out[f"RTT-{d:%B}-{d.year}"] = {"pct_raw": round(100 * float(r[7]), 1), "pct_est": round(100 * float(r[8]), 1),
                                            "rem_raw": int(float(r[42])), "rem_est": round(float(r[43]))}
    return out


def pct(n, d, dp=1):
    return round(100 * n / d, dp) if d else None


def main():
    files = manifest()
    months = []
    for f in files:
        path = HERE / f["path"]
        period, t = totals(path)
        assert period == f["period"], (f["path"], period)
        months.append({"period": period, "label": month_label(period), "file": f, "t": t})
    rows = []
    for m in months:
        for org, parts in m["t"].items():
            for part, v in sorted(parts.items()):
                rows.append([m["period"], org, part, v["all"], v["within18"] if part == "Part_2" else "", v["binned"] if part == "Part_2" else ""])
    out_csv = RAW / "rtt_dossier_rows.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Period", "Org", "RTT Part Type", "Total All", "Within 18 weeks (bins 0-18)", "All week bins"])
        w.writerows(rows)

    def series(org):
        s = []
        for i, m in enumerate(months):
            p = m["t"][org]
            p2 = p["Part_2"]
            v = pct(p2["within18"], p2["binned"])
            item = {"period": m["label"], "raw_period": m["period"], "value": v, "display": f"{v}%",
                    "within18": p2["within18"], "binned": p2["binned"], "list": p2["all"], "src": f"{org.lower()}-{m['period'].lower()}"}
            if i:
                prev = months[i - 1]["t"][org]["Part_2"]["all"]
                starts = p.get("Part_3", {}).get("all", 0)
                done = p.get("Part_1A", {}).get("all", 0) + p.get("Part_1B", {}).get("all", 0)
                item.update(list_start=prev, starts=starts, completed=done, removals=prev + starts - done - p2["all"])
            s.append(item)
        return s

    data_orgs, sources, csv_rows = {}, [], []
    for org, name in [*ORGS.items(), ("ENGLAND", "England")]:
        s = series(org)
        for it, m in zip(s, months):
            how = (f"Treatment function C_999, summed over commissioners (rows with no commissioner, NONC, left out, as NHS England does). Part_2 incomplete pathways: {it['within18']:,} in weeks 0-18 "
                   f"of {it['binned']:,} with a known clock start = {it['display']}.")
            if "removals" in it:
                how += (f" Unreported removals: list at end of last month {it['list_start']:,} + clock starts (Part_3) {it['starts']:,} "
                        f"- completed (Part_1A + Part_1B) {it['completed']:,} - list now {it['list']:,} = {it['removals']:,}.")
            sources.append({"id": it["src"], "what": f"{name}, {it['period']}",
                            "file": m["file"]["path"].split("/")[-1], "url": m["file"]["url"],
                            "how": how + (f" Org code {org}." if org != "ENGLAND" else " Every provider in the file.")})
            csv_rows.append([name, it["period"], "% waiting 18 weeks or less", it["value"], m["file"]["path"].split("/")[-1], m["file"]["url"]])
            if "removals" in it:
                csv_rows.append([name, it["period"], "unreported removals", it["removals"], m["file"]["path"].split("/")[-1], m["file"]["url"]])
        data_orgs[org] = {"latest": s[-1], "history": s[-13:-1], "unit": "%", "removals": [x for x in s if "removals" in x]}

    def removals_table(org, name):
        rows = []
        for x in data_orgs[org]["removals"]:
            f = lambda k: {"display": f"{x[k]:,}", "src": x["src"]}
            rows.append([x["period"], f("list_start"), f("starts"), f("completed"), f("list"), f("removals")])
        return {"title": f"Unreported removals: {name}", "caption": "List at start + clock starts - completed pathways - list at end",
                "columns": ["Month", "List at start", "Clock starts", "Completed", "List at end", "Unreported removals"], "rows": rows}

    tables = [removals_table(o, n) for o, n in ORGS.items()]
    # NHS England's England timeseries: the same month with and without estimates for trusts that didn't submit
    ov = overview()
    e_last = data_orgs["ENGLAND"]["latest"]
    o_last = ov[e_last["raw_period"]]
    sources.append({"id": "overview", "what": f"England, {e_last['period']}, as published by NHS England",
                    "file": OVERVIEW["path"].split("/")[-1], "url": OVERVIEW["url"],
                    "how": (f"Sheet 'Full Time Series', row for {e_last['period']}: % within 18 weeks {o_last['pct_raw']}% without estimates and "
                            f"{o_last['pct_est']}% with estimates for missing trusts; derived unreported removals {o_last['rem_raw']:,} without and "
                            f"{o_last['rem_est']:,} with estimates.")})
    tables.append({"title": "England: two versions of the same month",
                   "intro": ["NHS England publishes England figures from the trusts that submitted, and again with estimates for trusts that didn't. "
                             "The board performance report uses the version with estimates. NHS England publishes unreported removals for England only; "
                             "the trust figures above use its formula on each trust's own rows."],
                   "caption": f"{e_last['period']}",
                   "columns": ["Measure", "Submitted data (recomputed here)", "With estimates (NHS England)"],
                   "rows": [["% waiting 18 weeks or less", {"display": e_last["display"], "src": e_last["src"]}, {"display": f"{o_last['pct_est']}%", "src": "overview"}],
                            ["Unreported removals", {"display": f"{e_last['removals']:,}", "src": e_last["src"]}, {"display": f"{o_last['rem_est']:,}", "src": "overview"}]]})
    eng = data_orgs.pop("ENGLAND")
    rh5, rd1 = data_orgs["RH5"]["latest"], data_orgs["RD1"]["latest"]
    latest = months[-1]["label"]
    data = {
        "metric": "rtt_18w",
        "refreshed": months[-1]["file"]["published"],
        "headline": "How many people wait under 18 weeks, and how many leave the list without being counted",
        "key": {"display": rh5["display"], "period": latest, "src": rh5["src"],
                "label": f"Somerset NHS FT waiting 18 weeks or less, {latest} (trust-wide)"},
        "columns": [
            {"label": f"RUH Bath, {latest}", "display": rd1["display"], "src": rd1["src"]},
            {"label": f"England, {latest} (submitted data)", "display": eng["latest"]["display"], "src": eng["latest"]["src"]},
            {"label": "Standard, set in regulations", "display": "92%", "src": "standard"},
        ],
        "england": {"value": eng["latest"]["value"], "display": eng["latest"]["display"]},
        "orgs": data_orgs,
        "england_series": eng,
        "tables": tables,
        "sources": sources,
        "csv_rows": csv_rows,
    }
    (HERE / "dossier_data").mkdir(exist_ok=True)
    (HERE / "dossier_data" / "rtt_18w_figures.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    for org in ORGS:
        print(org, [(x["period"], x["value"], x.get("removals")) for x in [*data_orgs[org]["history"], data_orgs[org]["latest"]]])
    print("ENGLAND", [(x["period"], x["value"], x.get("removals")) for x in [*eng["history"], eng["latest"]]])


if __name__ == "__main__":
    main()
