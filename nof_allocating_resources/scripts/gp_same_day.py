"""% of clinically urgent GP appointments that take place on the same day (NOF 2026/27, IPR Nov 2026).

Source: NHS England, Appointments in General Practice (Official Statistics in Development).
Definition used by the publication (Table 1a note 11 / Table 3i note 1):
  clinically urgent = NATIONAL_CATEGORY 'General Consultation Acute'
  numerator   = those with TIME_BETWEEN_BOOK_AND_APPT = 'Same Day'
  denominator = all of them (all appointment statuses, HCP types, modes; incl. 'Unknown / Data Quality')
  scope       = activity in GP practice appointment systems (PCN-system activity not included).

Inputs (raw/gp_appointments/, unchanged downloads):
  GP_Appointment_Publication_Summary_{September_2026,August_2026,October_2026}.xlsx  (Table 1a, Table 3i)
  Practice_Level_Crosstab_Sep_25.zip  (Sep-25 counts; Table 3i did not exist in the Sep-25 release)
  National_Overview_Sep26.csv          (cross-check of denominators)
Run from the nof_allocating_resources folder:  python -I scripts/gp_same_day.py
"""
import csv
import datetime as dt
import io
import json
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from xlsx_lite import read_xlsx  # noqa: E402

RAW = os.path.join(ROOT, "raw", "gp_appointments")
OUT = os.path.join(ROOT, "out", "gp_same_day.json")
ICBS = {"QSL": "Somerset", "QOX": "BSW", "QUY": "BNSSG"}
REPORT = {"2026-09": 78.5, "2026-08": 78.0, "2025-09": 74.6}


def excel_month(serial):
    d = dt.date(1899, 12, 30) + dt.timedelta(days=int(serial))
    return d.strftime("%Y-%m")


def table3i(path):
    rows = read_xlsx(path, ["Table 3i"])["Table 3i"]
    hdr = next(r for r in rows if r and r[0] == "Type" and "pct_same_day" in r)
    i_tot, i_same, i_pct = hdr.index("Total"), hdr.index("Same Day"), hdr.index("pct_same_day")
    out = {}
    for r in rows:
        if r and r[0] in ("National", "ICB") and len(r) > i_same and r[i_tot] is not None:
            out[r[1]] = {"name": r[3], "same_day": int(r[i_same]), "total": int(r[i_tot]),
                         "pct_published": round(100 * float(r[i_pct]), 3),
                         "pct": round(100 * r[i_same] / r[i_tot], 3)}
    return out


def table1a_series(path):
    rows = read_xlsx(path, ["Table 1a"])["Table 1a"]
    months = next(r for r in rows if len(r) > 3 and isinstance(r[2], float) and r[2] > 40000)
    pct = next(r for r in rows if len(r) > 1 and isinstance(r[1], str)
               and r[1].startswith("% Clinically Urgent"))
    return {excel_month(m): round(100 * float(v), 3)
            for m, v in zip(months[2:], pct[2:]) if m and v is not None}


def crosstab(zpath, member, mapping="Mapping.csv"):
    z = zipfile.ZipFile(zpath)
    icb_of = {}
    with z.open(mapping) as f:
        for r in csv.DictReader(io.TextIOWrapper(f, "utf-8-sig")):
            icb_of[r["GP_CODE"]] = r["ICB_CODE"]
    agg = {}
    with z.open(member) as f:
        for r in csv.DictReader(io.TextIOWrapper(f, "utf-8-sig")):
            if r["NATIONAL_CATEGORY"] != "General Consultation Acute":
                continue
            n = int(r["COUNT_OF_APPOINTMENTS"])
            same = n if r["TIME_BETWEEN_BOOK_AND_APPT"] == "Same Day" else 0
            for key in ("ENG", icb_of.get(r["GP_CODE"], "UNMAPPED")):
                a = agg.setdefault(key, [0, 0])
                a[0] += same
                a[1] += n
    return {k: {"same_day": s, "total": t, "pct": round(100 * s / t, 3)} for k, (s, t) in agg.items()}


def overview_denoms(path, months):
    tot = {m: 0 for m in months}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["NATIONAL_CATEGORY"] == "General Consultation Acute" and r["APPOINTMENT_MONTH"] in tot:
                tot[r["APPOINTMENT_MONTH"]] += int(r["APPOINTMENTS"])
    return tot


def pick(d):
    return {"national": d["ENG"], "icbs": {c: dict(d[c], short=ICBS[c]) for c in ICBS if c in d}}


def main():
    res = {"definition": __doc__.split("Inputs")[0].strip(), "months": {}}
    sep26 = table3i(os.path.join(RAW, "GP_Appointment_Publication_Summary_September_2026.xlsx"))
    aug26 = table3i(os.path.join(RAW, "GP_Appointment_Publication_Summary_August_2026.xlsx"))
    sep25 = crosstab(os.path.join(RAW, "Practice_Level_Crosstab_Sep_25.zip"), "Practice_Level_Crosstab_Sep_25.csv")
    res["months"]["2026-09"] = dict(pick(sep26), source="Sep-26 release (29 Oct 2026), Table 3i")
    res["months"]["2026-08"] = dict(pick(aug26), source="Aug-26 release (24 Sep 2026), Table 3i")
    res["months"]["2025-09"] = dict(pick(sep25), source="Sep-25 release (30 Oct 2025), practice crosstab")

    series = table1a_series(os.path.join(RAW, "GP_Appointment_Publication_Summary_September_2026.xlsx"))
    oct_path = os.path.join(RAW, "GP_Appointment_Publication_Summary_October_2026.xlsx")
    if os.path.exists(oct_path):
        res["table1a_series_oct26_release"] = table1a_series(oct_path)
        res["oct26_table3i_national"] = table3i(oct_path)["ENG"]
    res["table1a_series_sep26_release"] = series
    ov = os.path.join(RAW, "National_Overview_Sep26.csv")
    if os.path.exists(ov):
        res["national_overview_gca_denominators"] = overview_denoms(ov, ["SEP2026", "AUG2026", "SEP2025"])

    # The Sep-26 release re-extracts its whole back series: Sep-25 GCA denominator is 6,135,170 there
    # vs 5,765,328 in the original Sep-25 release. The IPR's 74.6% is the re-extracted figure, so the
    # headline Sep-25 value comes from Table 1a; numerator is implied (pct x National_Overview denominator).
    den = res.get("national_overview_gca_denominators", {}).get("SEP2025")
    if den:
        res["months"]["2025-09"]["national_revised_sep26_release"] = {
            "pct": series["2025-09"], "total": den, "same_day_implied": round(series["2025-09"] / 100 * den)}
        res["months"]["2025-09"]["note"] = ("national/icbs = original Sep-25 extract (crosstab); "
                                           "national_revised_sep26_release matches the IPR")
    res["comparison"] = {m: {"report": REPORT[m], "ours": res["months"][m]["national"]["pct"],
                             "ours_1dp": round(res["months"][m]["national"]["pct"], 1),
                             "table1a_sep26_release": series.get(m),
                             "match_1dp": round(series.get(m), 1) == REPORT[m]} for m in REPORT}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(res, f, indent=2)
    for m, c in res["comparison"].items():
        n = res["months"][m]["national"]
        print(m, c, n["same_day"], n["total"])
        for code, v in res["months"][m]["icbs"].items():
            print("   ", code, v["short"], v["pct"], v["same_day"], v["total"])


if __name__ == "__main__":
    main()
