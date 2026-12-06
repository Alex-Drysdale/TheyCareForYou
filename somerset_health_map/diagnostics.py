"""Diagnostic waits (DM01): share of patients waiting 6+ weeks for one of the 15 key tests, September 2026.

Input: the DM01 "full extract" CSV (zipped) from
  https://www.england.nhs.uk/statistics/statistical-work-areas/diagnostics-waiting-times-and-activity/monthly-diagnostics-waiting-times-and-activity/monthly-diagnostics-data-2026-27/
  One row per provider x commissioner x test, plus a "TOTAL" test row per provider x commissioner.
Output: diagnostics.json and raw/diagnostics/diagnostics_local_rows.csv

% waiting 6+ weeks = sum of the 06<07 ... 13+ week bands / Total WL, on the TOTAL test rows.
Rows with Commissioner Org Code "NONC" (non-English residents) are left out: the DM01 FAQs say they are
not aggregated into provider or commissioner totals, and leaving them out reproduces NHS England's published
England figures exactly (422,997 of 1,874,878 = 22.6%).

The extract has no England row, so the local rows CSV holds every provider's TOTAL test row (sum = England)
plus all 15 test rows for the local providers in ORGS, columns unchanged.

Run: python -I diagnostics.py
"""
import csv
import datetime
import io
import json
import pathlib
import zipfile

HERE = pathlib.Path(__file__).parent
STEP = {"id": "diagnostics", "label": "diagnostics.py",
        "does": "DM01 September 2026: % of patients waiting 6+ weeks for a key diagnostic test, England and local providers",
        "inputs": ["raw/diagnostics/DM01-SEPTEMBER-2026-full-extract_BT5O0T.zip"], "rules": ["diagnostics.py:ORGS"],
        "outputs": ["raw/diagnostics/diagnostics_local_rows.csv", "diagnostics.json"]}
ORGS = {"RH5", "RD1", "RA7", "G3Z1Q", "NT402", "NT238", "NTPH1"}

RAW = "raw/diagnostics/DM01-SEPTEMBER-2026-full-extract_BT5O0T.zip"
LOCAL = "raw/diagnostics/diagnostics_local_rows.csv"
SOURCE_URL = "https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/11/DM01-SEPTEMBER-2026-full-extract_BT5O0T.zip"
LANDING = "https://www.england.nhs.uk/statistics/statistical-work-areas/diagnostics-waiting-times-and-activity/monthly-diagnostics-waiting-times-and-activity/monthly-diagnostics-data-2026-27/"
PUBLISHED = "2026-11-12"
IPR = {"diag_6w": 22.6}
OVER6 = ["06 < 07 Weeks", "07 < 08 Weeks", "08 < 09 Weeks", "09 < 10 Weeks", "10 < 11 Weeks",
         "11 < 12 Weeks", "12 < 13 Weeks", "13+ Weeks"]
DEN = ["Total WL"]


def n(v):
    try:
        return float(str(v).replace(",", ""))
    except (TypeError, ValueError):
        return 0.0


def read_rows(path=HERE / RAW):
    with zipfile.ZipFile(path) as z:
        name = next(x for x in z.namelist() if x.lower().endswith(".csv"))
        text = z.read(name).decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(text)))


def ratio(rows):
    num = sum(n(r[c]) for r in rows for c in OVER6)
    den = sum(n(r[c]) for r in rows for c in DEN)
    return num, den, (round(100 * num / den, 1) if den else None)


def main():
    rows = [r for r in read_rows() if r["Commissioner Org Code"] != "NONC"]
    periods = {r["Period"] for r in rows}
    assert periods == {"DM01-SEPTEMBER-2026"}, periods
    month = "September 2026"
    totals = [r for r in rows if r["Diagnostic Tests"] == "TOTAL"]
    present = {r["Provider Org Code"] for r in rows}
    missing = sorted(ORGS - present)
    assert not missing, f"not in data: {missing}"
    local = totals + [r for r in rows if r["Provider Org Code"] in ORGS and r["Diagnostic Tests"] != "TOTAL"]
    (HERE / "raw" / "diagnostics").mkdir(parents=True, exist_ok=True)
    with open(HERE / LOCAL, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(local)

    e_num, e_den, e_pct = ratio(totals)
    out = {"_meta": {
        "period": month, "source_url": SOURCE_URL, "landing_page": LANDING, "published": PUBLISHED,
        "processed": datetime.datetime.now().isoformat(timespec="seconds"),
        "england": {"diag_6w": e_pct}, "ipr_england": IPR,
        "england_detail": {"diag_6w": {"num": int(e_num), "den": int(e_den),
                                       "raw": {"file": LOCAL, "format": "csv", "find": {"Diagnostic Tests": "TOTAL"}, "columns": OVER6 + DEN},
                                       "check": {"type": "ratio_pct", "num": OVER6, "den": DEN, "dp": 1, "expect": e_pct}}},
        "method": {"diag_6w": "Patients waiting 6 weeks or more (06<07 to 13+ week bands) divided by Total WL, summed over all providers' TOTAL test rows, excluding NONC (non-English commissioner) rows."},
        "notes": ["The DM01 extract has no England row; England is the sum of every provider's TOTAL row (all in the local rows CSV).",
                  "Provider figures cover all English commissioners; NONC rows are excluded as in NHS England's totals.",
                  "NT238 in the data is Nuffield Health, Taunton Hospital (not Bristol). Nuffield Bristol is NT206, not kept.",
                  "NT402 (3 waiting) and NT238 (1 waiting) have very small lists; their percentages mean little."],
    }}
    for code in sorted(ORGS):
        sel = [r for r in totals if r["Provider Org Code"] == code]
        num, den, pct = ratio(sel)
        find = {"Provider Org Code": code, "Diagnostic Tests": "TOTAL"}
        out[code] = {"name": sel[0]["Provider Org Name"].title().replace("Nhs", "NHS"),
                     "diag_6w": {"value": pct, "num": int(num), "den": int(den), "period": month,
                                 "raw": {"file": LOCAL, "format": "csv", "find": find, "columns": OVER6 + DEN},
                                 "check": {"type": "ratio_pct", "num": OVER6, "den": DEN, "dp": 1, "expect": pct}}}
    (HERE / "diagnostics.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"{month}: England {int(e_num):,} of {int(e_den):,} waiting 6+ weeks = {e_pct}% (IPR {IPR['diag_6w']}%)")
    for code in sorted(ORGS):
        d = out[code]["diag_6w"]
        print(f"  {code} {out[code]['name']}: {d['num']:,} / {d['den']:,} = {d['value']}%")


if __name__ == "__main__":
    main()
