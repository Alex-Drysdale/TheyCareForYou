"""Replicate IPR metric: % adult acute MH admissions with no contact with MH
services in the previous year (3-month rolling).

Source: MHSDS monthly "MHSDS Data_<Mon>Perf_<YYYY>.csv" (zipped), measures
MHS106 (acute admissions, rolling quarter), MHS106b (of which no contact in
prior year), MHS107b (= MHS106b / MHS106 * 100). The published measure is
already a pooled 3-month rolling quarter, so pooled = num/den over the quarter.
Single-month counts are not published, so a "mean of 3 monthly %" cannot be
computed from public data. Published MHS107b equals MHS106b/MHS106 to 6 dp,
so the published figure is the pooled quarter.

Run from the nof_allocating_resources folder:  python -I scripts/mental_health.py
"""
import csv
import io
import json
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, "raw", "mental_health")
OUT = os.path.join(ROOT, "out", "mental_health.json")

FILES = {
    "Sep-26": ("MHSDS Data_SepPerf_2026.zip", "Performance Sep 2026, published 2026-11-12"),
    "Aug-26": ("MHSDS Data_AugPerf_2026.zip", "Performance Aug 2026, published 2026-10-08"),
    "Sep-25 (performance)": ("MHSDS Data_SepPerf_2025.zip", "Performance Sep 2025, published 2025-11-13"),
    "Sep-25 (final)": ("MHSDS Data_SepFinal__2025.zip", "End of Year Final 2025-26 version of Sep 2025 (on the Sep 2025 page; release date not established)"),
}
REPORT = {"Sep-26": 9.5, "Aug-26": 9.7, "Sep-25 (performance)": 11.1, "Sep-25 (final)": 11.1}
ICBS = {"QSL": "Somerset", "QOX": "Bath and North East Somerset, Swindon and Wiltshire",
        "QUY": "Bristol, North Somerset and South Gloucestershire"}
MEASURES = ("MHS106", "MHS106a", "MHS106b", "MHS107b")


def num(v):
    v = (v or "").strip()
    if v in ("", "*"):
        return None  # suppressed
    return float(v)


def extract(zpath):
    """Return {period, status, england:{m:v}, icb:{code:{m:v}}} for MHS106 family."""
    res = {"england": {}, "icb": {}}
    with zipfile.ZipFile(zpath) as z:
        name = [n for n in z.namelist() if n.lower().endswith(".csv")][0]
        with z.open(name) as fh:
            for row in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8-sig")):
                m = row["MEASURE_ID"]
                if m not in MEASURES:
                    continue
                bd = row["BREAKDOWN"].strip()
                if bd == "England":
                    res["england"][m] = num(row["MEASURE_VALUE"])
                    res["period"] = row["REPORTING_PERIOD_START"] + "-" + row["REPORTING_PERIOD_END"]
                    res["status"] = row["STATUS"].strip()
                elif bd.startswith("ICB") and ";" not in bd and row["PRIMARY_LEVEL"] in ICBS:
                    res["icb"].setdefault(row["PRIMARY_LEVEL"], {"breakdown": bd})[m] = num(row["MEASURE_VALUE"])
    return res


def pct(n, d):
    return None if n is None or not d else round(100.0 * n / d, 4)


def main():
    out = {"metric": "MHS107b: % adult and older adult acute admissions with no contact with MH "
                     "services in the prior year (rolling quarter)",
           "numerator": "MHS106b", "denominator": "MHS106",
           "notes": ["Published measure is already a pooled rolling quarter (3 months); "
                     "single-month counts are not published, so mean-of-monthly-% is not computable.",
                     "Age filter in metadata: 'All ages'; 'adult' comes from bed type "
                     "(adult and older adult acute); exact bed-type codes only in NHS England GitHub code (not checked).",
                     "ICB breakdown: 'ICB of GP Practice or Residence'. ICB counts rounded to nearest 5, "
                     "'*' suppressed; ICB % rounded to integer and computed from unrounded counts.",
                     "IPR Sep-25 value matches the Performance (first-published) file, not the End of Year Final refresh."],
           "periods": {}}
    for label, (fname, desc) in FILES.items():
        path = os.path.join(RAW, fname)
        if not os.path.exists(path):
            continue
        r = extract(path)
        e = r["england"]
        rec = {"file": fname, "publication": desc, "reporting_period": r.get("period"),
               "status": r.get("status"),
               "england": {"admissions_MHS106": e.get("MHS106"),
                           "with_contact_MHS106a": e.get("MHS106a"),
                           "no_contact_MHS106b": e.get("MHS106b"),
                           "published_pct_MHS107b": e.get("MHS107b"),
                           "pooled_pct": pct(e.get("MHS106b"), e.get("MHS106"))},
               "report_pct": REPORT[label], "icb": {}}
        rec["england"]["pooled_pct_1dp"] = (None if rec["england"]["pooled_pct"] is None
                                            else round(rec["england"]["pooled_pct"], 1))
        rec["match_1dp"] = rec["england"]["pooled_pct_1dp"] == REPORT[label]
        for code, v in sorted(r["icb"].items()):
            rec["icb"][code] = {"name": ICBS[code], "breakdown": v.get("breakdown"),
                                "admissions_MHS106_r5": v.get("MHS106"),
                                "no_contact_MHS106b_r5": v.get("MHS106b"),
                                "published_pct_MHS107b": v.get("MHS107b"),
                                "pct_from_rounded_counts_indicative_only": pct(v.get("MHS106b"), v.get("MHS106"))}
        out["periods"][label] = rec
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    for label, rec in out["periods"].items():
        e = rec["england"]
        print(f"{label:22} {rec['reporting_period']} {rec['status']:12} "
              f"{e['no_contact_MHS106b']}/{e['admissions_MHS106']} = {e['pooled_pct']} "
              f"(pub {e['published_pct_MHS107b']}) report {rec['report_pct']} match={rec['match_1dp']}")
        for code, v in rec["icb"].items():
            print(f"    {code} {v['no_contact_MHS106b_r5']}/{v['admissions_MHS106_r5']} "
                  f"pub {v['published_pct_MHS107b']}%")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
