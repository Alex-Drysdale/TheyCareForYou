"""Corridor care from NHS England's monthly Corridor Care publication (UEC Daily SitRep).

Input: the monthly CSV from
  https://www.england.nhs.uk/statistics/statistical-work-areas/corridor-care-urgent-and-emergency-care-daily-situation-reports/
Output: corridor.json and raw/corridor/corridor_local_rows.csv (verbatim rows for the local trusts, South West and England)

ED: patients in corridor care for more than 45 minutes in A&E, counted per day (midnight to midnight).
Inpatient (bed_total): patients on a ward outside a bed space for more than 45 minutes, snapshot at 8am.
A trust's monthly average is over the days it submitted; England's is the mean of the national daily totals.

Run: python corridor.py raw/corridor/Corridor-Care-Publication-2026.10-October-prov-v1-csv.csv
"""
import csv
import datetime
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).parent
SRC = "raw/corridor/Corridor-Care-Publication-2026.10-October-prov-v1-csv.csv"
STEP = {"id": "corridor", "label": "corridor.py", "does": "Keep the local trusts' daily corridor care rows; monthly averages over days submitted",
        "inputs": ["raw/corridor/Corridor-Care-Publication-2026.10-October-prov-v1-csv.csv"], "rules": ["corridor.py:TRUSTS"], "outputs": ["raw/corridor/corridor_local_rows.csv", "corridor.json"]}
TRUSTS = {"RH5", "RD1", "RA7"}
KEEP = TRUSTS | {"Total", "Y58"}
SUBJECTS = {"CorridorCare_ED": "ed", "CorridorCare_bed_total": "bed_total"}


def num(v):
    """'2,718' -> 2718; '-' or blank (not submitted) -> None."""
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return None


def mean_submitted(values):
    vals = [x for x in map(num, values) if x is not None]
    return (round(sum(vals) / len(vals)), len(vals)) if vals else (None, 0)


def summarise(rows, code):
    out = {}
    for subj, key in SUBJECTS.items():
        mine = [r for r in rows if r["Org Code"] == code and r["Subject"] == subj]
        daily = [r["Value"] for r in mine if r["Metric"] == "Daily"]
        pub = next((num(r["Value"]) for r in mine if r["Metric"] == "Monthly Average"), None)
        avg, days = mean_submitted(daily)
        out[key] = {"published_avg": pub, "avg": avg, "days_submitted": days, "days": len(daily)}
        if mine:
            out["name"] = mine[0]["Org Name"]
    return out


def main(path):
    path = pathlib.Path(path)
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    first = min(datetime.datetime.strptime(r["Period"], "%d-%b-%y") for r in rows)
    month = first.strftime("%B %Y")
    out = {c: {**summarise(rows, c), "period": month} for c in TRUSTS}
    local = [r for r in rows if r["Org Code"] in KEEP and r["Subject"] in SUBJECTS]
    with open(HERE / "raw" / "corridor" / "corridor_local_rows.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(local)
    out["_meta"] = {"period": month, "provisional": "prov" in path.name, "source_file": path.name,
                    "england": summarise(rows, "Total"), "south_west": summarise(rows, "Y58"),
                    "processed": datetime.datetime.now().isoformat(timespec="seconds")}
    (HERE / "corridor.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    e = out["_meta"]["england"]["ed"]
    print(f"{month}: England corridor care in ED {e['published_avg']:.0f}/day published, {e['avg']} recomputed")
    for c in sorted(TRUSTS):
        s = out[c]["ed"]
        print(f"  {c} {out[c]['name']}: {s['avg']}/day over {s['days_submitted']} of {s['days']} days (published {s['published_avg']})")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else HERE / SRC)
