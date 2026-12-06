"""Ambulance Quality Indicators (AmbSYS): Category 2 mean response time and mean 999 call answer time.

Input: NHS England "AmbSYS October 2018 to October 2026" CSV (one row per month per ambulance trust, region and England), from
  https://www.england.nhs.uk/statistics/statistical-work-areas/ambulance-quality-indicators/
Output: raw/ambulance/ambulance_local_rows.csv (the October 2026 rows for ORGS and England, all columns unchanged)
        and ambulance.json.

AmbSYS indicator codes (20260130 AmbSYS specification and indicator list):
  A10 C2 incidents with a response on scene;  A30 total C2 response time (seconds);  A31 mean C2 response time = A30 / A10
  A1 999 calls answered;  A2 total call answer time (seconds);  A3 mean call answer time = A2 / A1
The publisher rounds means to the nearest second. The IPR's "Mean 999 call response time in seconds" is A3 (call connect
to call answer), not the time for an ambulance to arrive.

Run: python -I ambulance.py
"""
import csv
import datetime
import json
import pathlib

HERE = pathlib.Path(__file__).parent
STEP = {"id": "ambulance", "label": "ambulance.py",
        "does": "Keep October 2026 AmbSYS rows for SWAST and England; Cat 2 mean response = A30/A10 (A31), mean 999 call answer = A2/A1 (A3), seconds",
        "inputs": ["raw/ambulance/AmbSYS-to-Oct-2026-b34sa.csv"],
        "rules": ["ambulance.py:ORGS"],
        "outputs": ["raw/ambulance/ambulance_local_rows.csv", "ambulance.json"]}
ORGS = {"RYF": "South Western Ambulance Service NHS Foundation Trust"}
YEAR, MONTH = "2026", "10"
IPR = {"amb_cat2": 1965, "amb_999": 8}  # IPR shows 00:32:45 and 8
SRC = "raw/ambulance/AmbSYS-to-Oct-2026-b34sa.csv"
SOURCE_URL = "https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/11/AmbSYS-to-Oct-2026-b34sa.csv"
LANDING = "https://www.england.nhs.uk/statistics/statistical-work-areas/ambulance-quality-indicators/"
PUBLISHED = "2026-11-12"  # AQI Statistical Note, 12 November 2026
METRICS = {"amb_cat2": {"total": "A30", "count": "A10", "mean": "A31"},
           "amb_999": {"total": "A2", "count": "A1", "mean": "A3"}}


def hms(s):
    s = int(s)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def figure(r, mid):
    m = METRICS[mid]
    total, count = int(r[m["total"]]), int(r[m["count"]])
    value = int(r[m["mean"]])
    assert round(total / count) == value, (mid, r["Org Code"], total, count, value)
    return value, total, count


def main():
    rows = list(csv.DictReader(open(HERE / SRC, encoding="utf-8-sig")))
    month = [r for r in rows if r["Year"] == YEAR and r["Month"] == MONTH]
    eng = [r for r in month if r["Org Code"] == "Eng"]
    orgs = {r["Org Code"]: r for r in month if r["Org Code"] in ORGS}
    assert len(eng) == 1 and set(orgs) == set(ORGS), (len(eng), set(orgs))
    local = eng + [orgs[c] for c in sorted(orgs)]
    with open(HERE / "raw" / "ambulance" / "ambulance_local_rows.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(local)
    period = datetime.date(int(YEAR), int(MONTH), 1).strftime("%B %Y")
    e = eng[0]
    out = {"_meta": {
        "period": period, "source_url": SOURCE_URL, "landing_page": LANDING, "published": PUBLISHED,
        "processed": datetime.datetime.now().isoformat(timespec="seconds"), "source_file": SRC,
        "england": {mid: figure(e, mid)[0] for mid in METRICS},
        "england_display": {"amb_cat2": hms(figure(e, "amb_cat2")[0]), "amb_999": f"{figure(e, 'amb_999')[0]} seconds"},
        "ipr_england": dict(IPR),
        "method": {"amb_cat2": "AmbSYS A31: total Category 2 response time (A30, seconds) divided by C2 incidents with a response on scene (A10), rounded to the nearest second.",
                   "amb_999": "AmbSYS A3: total 999 call answer time (A2, seconds from call connect to answer) divided by calls answered (A1), rounded to the nearest second."},
        "notes": ["The AQI Statistical Note (12 Nov 2026) says SWAST and NEAS advised their October 2026 response times may need correcting.",
                  "Region Y58 (South West) duplicates the RYF row; always select by Org Code."],
        "raw": [{"file": "raw/ambulance/ambulance_local_rows.csv", "label": f"AmbSYS {period}: England and {', '.join(sorted(ORGS))} rows, unchanged"},
                {"file": SRC, "label": "AmbSYS October 2018 to October 2026, full CSV as downloaded"}]}}
    for code in sorted(orgs):
        r = orgs[code]
        out[code] = {"name": ORGS[code]}
        for mid, m in METRICS.items():
            value, total, count = figure(r, mid)
            out[code][mid] = {
                "value": value, "display": hms(value) if mid == "amb_cat2" else f"{value} seconds",
                "num": total, "den": count, "period": period,
                "raw": {"file": "raw/ambulance/ambulance_local_rows.csv", "format": "csv",
                        "find": {"Org Code": code, "Year": YEAR, "Month": MONTH},
                        "columns": ["Org Code", m["count"], m["total"], m["mean"]]},
                "check": {"type": "equals", "column": m["mean"], "expect": value}}
        out[code]["amb_cat2"]["note"] = "SWAST told NHS England its October 2026 response times may need correcting"
    (HERE / "ambulance.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    me = out["_meta"]["england"]
    print(f"{period}: England C2 mean {me['amb_cat2']} s ({hms(me['amb_cat2'])}), 999 answer {me['amb_999']} s; IPR {IPR}")
    for code in sorted(orgs):
        print(f"  {code}: C2 {out[code]['amb_cat2']['value']} s ({out[code]['amb_cat2']['display']}), 999 answer {out[code]['amb_999']['value']} s")


if __name__ == "__main__":
    main()
