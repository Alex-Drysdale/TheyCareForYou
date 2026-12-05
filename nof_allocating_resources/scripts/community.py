"""Attended community care contacts (IPR "Number of attended community care contacts").

Input:  raw/community/csds-<mon><yy>-exp-core-data.zip (CSDS monthly core data, refreshed
        "performance" files) for Aug-26, Jul-26, Aug-25; raw/community/csds-aug26-exp-prov-data.zip
        (provisional Aug-26, from the July 2026 publication) for comparison.
Output: out/community.json - national and ICB attended contacts per month.
Source: NHS England, Community Services Statistics,
        https://digital.nhs.uk/data-and-information/publications/statistical/community-services-statistics-for-children-young-people-and-adults
Measure: CC04A (metadata csds-exp-metadata-v3-2.xlsx): DIMENSION=AttendCode_Group,
        COUNT_OF=CareContacts, MEASURE=1 (Attended = AttendanceStatus 5 or 6), MEASURE_VALUE (all ages).
        National = ORG_LEVEL "All Submitters". Values are published rounded to the nearest 5.
"""
import csv, io, json, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
RAW = HERE / "raw" / "community"
OUT = HERE / "out" / "community.json"
FILES = {
    "2026-08": "csds-aug26-exp-core-data.zip",
    "2026-07": "csds-jul26-exp-core-data.zip",
    "2025-08": "csds-aug25-exp-core-data.zip",
    "2026-08 provisional": "csds-aug26-exp-prov-data.zip",
}
REPORT = {"2026-08": 6457910, "2026-07": 7395420, "2025-08": 6290450}
FOCUS = ("QSL", "QOX", "QUY")


def attended(zpath):
    """Return (national, {icb_code: (name, value)}) for attended care contacts."""
    national, icbs = None, {}
    with zipfile.ZipFile(zpath) as z:
        with z.open(z.namelist()[0]) as f:
            for r in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                if (r["DIMENSION"], r["COUNT_OF"], r["MEASURE"]) != ("AttendCode_Group", "CareContacts", "1"):
                    continue
                v = int(float(r["MEASURE_VALUE"]))
                if r["ORG_LEVEL"] == "All Submitters":
                    national = v
                elif r["ORG_LEVEL"] == "ICB":
                    icbs[r["ORG_CODE"]] = (r["ORG_NAME"], v)
    return national, icbs


def main():
    res = {}
    for month, name in FILES.items():
        nat, icbs = attended(RAW / name)
        res[month] = {
            "file": name, "national": nat, "report": REPORT.get(month),
            "icb_sum": sum(v for _, v in icbs.values()),
            "icb": {c: {"name": n, "attended": v} for c, (n, v) in sorted(icbs.items())},
        }
        print(f"{month:20} national {nat:>10,}  report {REPORT.get(month) or '-':>10}  "
              f"ICB sum {res[month]['icb_sum']:>10,}  "
              + "  ".join(f"{c} {icbs[c][1]:,}" for c in FOCUS if c in icbs))
    a, j, p = (res[m]["national"] for m in ("2026-08", "2026-07", "2025-08"))
    res["change"] = {"mom": a - j, "mom_pct": round(100 * (a - j) / j, 1),
                     "yoy": a - p, "yoy_pct": round(100 * (a - p) / p, 1)}
    print("change", res["change"])
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
