"""Cancer Waiting Times (CWT), September 2026, provider and ICB figures for the map's organisations.

Input: NHS England "September 2026 Monthly Combined CSV (Provisional)" from
  https://www.england.nhs.uk/statistics/statistical-work-areas/cancer-waiting-times/monthly-data-and-summaries/2026-27-monthly-cancer-waiting-times-statistics/
Output: raw/cancer/cancer_local_rows.csv (publisher rows for ORGS + England 'Total' rows, unchanged) and cancer.json.

Measures (one row each in the CSV, Cancer_Type 'ALL CANCERS', Referral_Route_or_Stage 'ALL ROUTES'):
  cancer_fds28 = Within / Total for Standard_or_Item 'FDS' (28-day Faster Diagnosis Standard)
  cancer_62d   = Within / Total for Standard_or_Item '62D', Treatment_Modality 'ALL MODALITIES'
On the Provider basis, 62-day pathways shared between trusts after an inter-provider transfer are split
by the national breach-allocation rules (0, 0.5 or 1 of a patient to each trust), so Within/Total can end in .5.
Commissioner (ICB) basis rows count each patient once against the patient's ICB.

Run: python -I cancer.py
"""
import csv
import datetime
import json
import math
import pathlib

HERE = pathlib.Path(__file__).parent
STEP = {"id": "cancer", "label": "cancer.py",
        "does": "Keep local trusts' and ICBs' cancer waiting times rows; 28-day FDS and 62-day combined % = Within / Total",
        "inputs": ["raw/cancer/September-2026-Monthly-Combined-CSV-Provisional.csv"],
        "rules": ["cancer.py:ORGS"],
        "outputs": ["raw/cancer/cancer_local_rows.csv", "cancer.json"]}
# code -> basis used in the CSV. Independent providers on the map (G3Z1Q, NT402, NT238, NTPH1) do not appear.
ORGS = {"RH5": "Provider", "RD1": "Provider", "RA7": "Provider",
        "QSL": "Commissioner", "QOX": "Commissioner", "QUY": "Commissioner"}
SRC = "raw/cancer/September-2026-Monthly-Combined-CSV-Provisional.csv"
OUT_ROWS = "raw/cancer/cancer_local_rows.csv"
SOURCE_URL = "https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/11/September-2026-Monthly-Combined-CSV-Provisional.csv"
LANDING = "https://www.england.nhs.uk/statistics/statistical-work-areas/cancer-waiting-times/monthly-data-and-summaries/2026-27-monthly-cancer-waiting-times-statistics/"
IPR = {"cancer_fds28": 76.2, "cancer_62d": 70.7}
METRICS = {
    "cancer_fds28": {"Standard_or_Item": "FDS", "Cancer_Type": "ALL CANCERS", "Referral_Route_or_Stage": "ALL ROUTES"},
    "cancer_62d": {"Standard_or_Item": "62D", "Cancer_Type": "ALL CANCERS", "Referral_Route_or_Stage": "ALL ROUTES",
                   "Treatment_Modality": "ALL MODALITIES"},
}
METHOD = {
    "cancer_fds28": "Within / Total x 100 on the Provider-basis England 'Total' row, Standard_or_Item FDS, ALL CANCERS, ALL ROUTES.",
    "cancer_62d": "Within / Total x 100 on the Provider-basis England 'Total' row, Standard_or_Item 62D, ALL CANCERS, ALL ROUTES, ALL MODALITIES.",
}


def num(v):
    x = float(str(v).replace(",", ""))
    return int(x) if x.is_integer() else x


def pct(n, d, dp=1):
    """Round half up, matching the site's JavaScript Math.round; asserts Python's round agrees."""
    v = 100 * n / d
    js = math.floor(v * 10 ** dp + 0.5) / 10 ** dp
    assert js == round(v, dp), (n, d)
    return js


def pick(rows, find):
    hit = [r for r in rows if all(r.get(k) == v for k, v in find.items())]
    assert len(hit) == 1, (find, len(hit))
    return hit[0]


def main():
    rows = list(csv.DictReader(open(HERE / SRC, encoding="utf-8-sig")))
    cols = list(rows[0])
    for code, basis in ORGS.items():
        assert any(r["Org_Code"] == code and r["Basis"] == basis for r in rows), f"{code} not in data"
    local = [r for r in rows if r["Org_Code"] in ORGS or r["Org_Code"] == "Total"]
    with open(HERE / OUT_ROWS, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(local)

    england = {}
    for mid, sel in METRICS.items():
        r = pick(local, {"Basis": "Provider", "Org_Code": "Total", **sel})
        england[mid] = pct(num(r["Within"]), num(r["Total"]))
    out = {"_meta": {"period": "September 2026", "source_url": SOURCE_URL, "landing_page": LANDING,
                     "published": "2026-11-12", "processed": datetime.datetime.now().isoformat(timespec="seconds"),
                     "status": "Provisional",
                     "england": england, "ipr_england": IPR, "method": METHOD,
                     "basis_note": "Trust codes use the Provider basis (62-day shared pathways split 0/0.5/1 by breach-allocation rules); ICB codes use the Commissioner basis.",
                     "missing_orgs": {"G3Z1Q": "not in CWT data", "NT402": "not in CWT data",
                                      "NT238": "not in CWT data", "NTPH1": "not in CWT data"}}}
    for code, basis in ORGS.items():
        entry = {}
        for mid, sel in METRICS.items():
            find = {"Basis": basis, "Org_Code": code, **sel}
            r = pick(local, find)
            entry["name"] = r["Org_Name"]
            n, d = num(r["Within"]), num(r["Total"])
            v = pct(n, d)
            entry[mid] = {"value": v, "num": n, "den": d, "period": "September 2026",
                          "raw": {"file": OUT_ROWS, "format": "csv", "find": find, "columns": ["Within", "Total"]},
                          "check": {"type": "ratio_pct", "num": ["Within"], "den": ["Total"], "dp": 1, "expect": v}}
        out[code] = entry
    (HERE / "cancer.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("England", england, "IPR", IPR)
    for code in ORGS:
        print(code, out[code]["name"], {m: (out[code][m]["value"], out[code][m]["num"], out[code][m]["den"]) for m in METRICS})


if __name__ == "__main__":
    main()
