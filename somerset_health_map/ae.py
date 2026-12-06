"""Summarise NHS England monthly A&E attendances for the map's trusts.

Input: the monthly "A&E Attendances and Emergency Admissions" CSV from
  https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/
Output: ae.json  {"_meta", "<trust code>": {...}}  and raw/ae/ae_local_rows.csv (verbatim local rows + England TOTAL row)

The 4-hour figure follows NHS England's published definition:
  % within 4 hours = 1 - (attendances over 4 hrs, all types incl. booked) / (attendances, all types incl. booked)
Type 1 = major consultant-led 24-hour emergency departments.

Run: python ae.py raw/ae/ae_sep26.csv
"""
import csv
import datetime
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).parent
STEP = {"id": "ae", "label": "ae.py", "does": "Keep the local trusts' rows; % within 4 hours across all A&E types",
        "inputs": ["raw/ae/ae_oct26.csv"], "rules": ["ae.py:TRUSTS"], "outputs": ["raw/ae/ae_local_rows.csv", "ae.json"]}
TRUSTS = {"RH5", "RD1", "RA7"}


def n(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


def summary(r):
    att = [k for k in r if k.startswith("A&E attendances")]
    over = [k for k in r if k.startswith("Attendances over 4hrs")]
    total, total_over = sum(n(r[k]) for k in att), sum(n(r[k]) for k in over)
    t1 = n(r["A&E attendances Type 1"]) + n(r["A&E attendances Booked Appointments Type 1"])
    t1_over = n(r["Attendances over 4hrs Type 1"]) + n(r["Attendances over 4hrs Booked Appointments Type 1"])
    pct = lambda over_, all_: round(100 * (1 - over_ / all_), 1) if all_ else None
    return {"name": r["Org name"], "attendances": total, "pct4h": pct(total_over, total),
            "type1": t1, "pct4h_type1": pct(t1_over, t1),
            "waits_12h_dta": n(r["Patients who have waited 12+ hrs from DTA to admission"]),
            "emergency_admissions": sum(n(r[k]) for k in r if k.startswith("Emergency admissions via A&E")) + n(r["Other emergency admissions"])}


def main(path):
    path = pathlib.Path(path)
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    periods = {r["Period"] for r in rows if r["Org Code"] != "TOTAL"}
    assert len(periods) == 1, periods
    period = periods.pop()  # e.g. MSitAE-SEPTEMBER-2026
    month = datetime.datetime.strptime(period.split("-", 1)[1].title(), "%B-%Y").strftime("%B %Y")
    out = {r["Org Code"]: {**summary(r), "period": month} for r in rows if r["Org Code"] in TRUSTS}
    eng = next(r for r in rows if r["Org Code"] == "TOTAL")
    local = [r for r in rows if r["Org Code"] in TRUSTS] + [eng]
    (HERE / "raw" / "ae").mkdir(parents=True, exist_ok=True)
    with open(HERE / "raw" / "ae" / "ae_local_rows.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(local)
    out["_meta"] = {"period": month, "period_code": period, "source_file": path.name,
                    "england": summary(eng),
                    "processed": datetime.datetime.now().isoformat(timespec="seconds"),
                    "raw": [{"file": "raw/ae/ae_local_rows.csv",
                             "label": f"A&E {month}: rows for {', '.join(sorted(TRUSTS))} plus the England TOTAL row, unchanged"},
                            {"file": f"raw/ae/{path.name}", "label": f"A&E {month}: full national CSV as downloaded"}]}
    (HERE / "ae.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    e = out["_meta"]["england"]
    print(f"{month}: England {e['attendances']:,} attendances, {e['pct4h']}% within 4h")
    for c in sorted(TRUSTS):
        s = out.get(c)
        print(f"  {c} {s['name']}: {s['attendances']:,} attendances, {s['pct4h']}% within 4h (type 1 {s['pct4h_type1']}%), 12h DTA waits {s['waits_12h_dta']}")


if __name__ == "__main__":
    main(sys.argv[1])
