"""Share of type 1 and 2 A&E attendances spending over 12 hours in the department, from arrival.

Input: NHS England "ECDS Performance Provisional October 2026" workbook (sheet "12 Hour Performance"), from
  https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/ae-attendances-and-emergency-admissions-2026-27/
  It is published only as XLSX (no CSV). It is saved unchanged under raw/ed12h/ and read here with the standard
  library (no openpyxl).
Output: raw/ed12h/ed12h_local_rows.csv (England row, the local trusts' total rows and their site rows, values unchanged)
        and ed12h.json.

This is NOT the "12+ hrs from decision to admit" column of the monthly A&E CSV (ae.py): that counts only admitted
patients and starts the clock at the decision to admit. Here the clock starts at arrival, for every attendance.
  % over 12 hours = attendances over 12 hours from arrival (type 1 & 2) / all type 1 & 2 attendances
Trust and site counts are rounded to the nearest 5 by the publisher; England is not rounded.

Run: python -I ed12h.py
"""
import csv
import datetime
import json
import pathlib
import re
import xml.etree.ElementTree as ET
import zipfile

HERE = pathlib.Path(__file__).parent
STEP = {"id": "ed12h", "label": "ed12h.py",
        "does": "12 Hour Performance sheet: keep England, the local trusts and their sites; two-tier header flattened to "
                "unique names ('Type 1 & 2 Attendances: Over 12 Hours'); % of type 1 & 2 attendances over 12 hours from arrival",
        "inputs": ["raw/ed12h/ECDS_Performance_Provisional_Oct_2026-11-05_053934_97BJA4.xlsx"],
        "rules": ["ed12h.py:ORGS"],
        "outputs": ["raw/ed12h/ed12h_local_rows.csv", "ed12h.json"]}
ORGS = {"RH5": "Somerset NHS Foundation Trust", "RD1": "Royal United Hospitals Bath NHS Foundation Trust",
        "RA7": "Bristol NHS Foundation Trust"}
IPR = {"ed_12h": 10.7}
SRC = "raw/ed12h/ECDS_Performance_Provisional_Oct_2026-11-05_053934_97BJA4.xlsx"
SOURCE_URL = ("https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/11/"
              "ECDS_Performance_Provisional_Oct_2026-11-05_053934_97BJA4.xlsx")
LANDING = ("https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/"
           "ae-attendances-and-emergency-admissions-2026-27/")
SHEET = "12 Hour Performance"
NUM, DEN = "Type 1 & 2 Attendances: Over 12 Hours", "Type 1 & 2 Attendances: Total"
ALL_NUM, ALL_DEN = "All Type Attendances: Over 12 Hours", "All Type Attendances: Total"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def read_sheet(path, name):
    """Rows of one worksheet as lists of strings (None for empty cells), standard library only."""
    z = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(NS + "si"):
            shared.append("".join(t.text or "" for t in si.iter(NS + "t")))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    sheet = next(s for s in ET.fromstring(z.read("xl/workbook.xml")).find(NS + "sheets") if s.get("name") == name)
    target = rels[sheet.get(RNS + "id")].lstrip("/")
    target = target if target.startswith("xl/") else "xl/" + target
    rows = []
    for row in ET.fromstring(z.read(target)).iter(NS + "row"):
        vals = {}
        for c in row.findall(NS + "c"):
            col = 0
            for ch in re.match(r"[A-Z]+", c.get("r")).group():
                col = col * 26 + ord(ch) - 64
            v, typ = c.find(NS + "v"), c.get("t")
            if typ == "inlineStr":
                vals[col - 1] = "".join(t.text or "" for t in c.iter(NS + "t"))
            elif v is not None:
                vals[col - 1] = shared[int(v.text)] if typ == "s" else v.text
        rows.append([vals.get(i) for i in range(max(vals) + 1)] if vals else [])
    return rows


def table(rows):
    """Header row is the one starting 'Parent Organisation'; the row above it holds the group labels."""
    h = next(i for i, r in enumerate(rows) if len(r) > 1 and r[1] == "Parent Organisation")
    group, sub = rows[h - 1], rows[h]
    cols, current = [], None
    for j in range(1, len(sub)):
        g = group[j] if j < len(group) else None
        current = g or current
        cols.append(sub[j] if j <= 3 else f"{current}: {sub[j]}")
    assert len(set(cols)) == len(cols), cols
    out = []
    for r in rows[h + 1:]:
        if len(r) > 3 and r[3]:
            out.append({c: ("" if (r[j + 1] if j + 1 < len(r) else None) is None else r[j + 1]) for j, c in enumerate(cols)})
    return cols, out


def n(v):
    return int(float(v))


def main():
    rows = read_sheet(HERE / SRC, SHEET)
    meta_lines = [r[1] for r in rows[:12] if len(r) > 1 and r[1]]
    period = next(x for x in meta_lines if x.startswith("Period:")).split(":", 1)[1].strip()
    published = datetime.datetime.strptime(
        re.sub(r"(\d+)(st|nd|rd|th)", r"\1", next(x for x in meta_lines if x.startswith("Published:")).split(":", 1)[1].strip()),
        "%d %B %Y").date().isoformat()
    status = next(x for x in meta_lines if x.startswith("Status:")).split(":", 1)[1].strip()
    cols, data = table(rows)
    eng = [r for r in data if r["Organisation Code"] == "Eng"]
    assert len(eng) == 1
    trusts = {r["Organisation Code"]: r for r in data if r["Organisation Code"] in ORGS and r["Organisation"] == "Total"}
    missing = set(ORGS) - set(trusts)
    assert not missing, f"not in the data: {missing}"
    parents = {r["Parent Organisation"] for r in trusts.values()}
    sites = [r for r in data if r["Parent Organisation"] in parents and r["Organisation"] != "Total"]
    local = eng + [trusts[c] for c in sorted(trusts)] + sites
    out_csv = HERE / "raw" / "ed12h" / "ed12h_local_rows.csv"
    with open(out_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(local)

    def pct(r, num=NUM, den=DEN):
        return round(100 * n(r[num]) / n(r[den]), 1)

    e = eng[0]
    out = {"_meta": {
        "period": period, "status": status, "source_url": SOURCE_URL, "landing_page": LANDING, "published": published,
        "processed": datetime.datetime.now().isoformat(timespec="seconds"),
        "source_file": SRC, "sheet": SHEET,
        "england": {"ed_12h": pct(e)}, "ipr_england": dict(IPR),
        "england_counts": {"ed_12h": {"num": n(e[NUM]), "den": n(e[DEN])},
                           "all_types_pct": pct(e, ALL_NUM, ALL_DEN)},
        "method": {"ed_12h": "Type 1 & 2 attendances over 12 hours from arrival to admission, transfer or discharge, divided by "
                             "all type 1 & 2 attendances (ECDS, provisional), as a percentage to 1 dp."},
        "raw": [{"file": "raw/ed12h/ed12h_local_rows.csv",
                 "label": f"ECDS 12-hour performance {period}: England, {', '.join(sorted(ORGS))} and their sites; header flattened"},
                {"file": SRC, "label": f"ECDS Performance workbook {period} ({status}) as downloaded"}]}}
    for code in sorted(trusts):
        r = trusts[code]
        v = pct(r)
        note = f"all A&E types incl. UTCs/MIUs: {pct(r, ALL_NUM, ALL_DEN)}%; counts rounded to nearest 5; provisional"
        if code == "RA7":
            note += "; published under the old name University Hospitals Bristol and Weston, includes Southmead"
        out[code] = {"name": ORGS[code], "publisher_name": r["Parent Organisation"], "ed_12h": {
            "value": v, "num": n(r[NUM]), "den": n(r[DEN]), "period": period, "note": note,
            "raw": {"file": "raw/ed12h/ed12h_local_rows.csv", "format": "csv", "find": {"Organisation Code": code},
                    "columns": ["Organisation Code", DEN, NUM, "Type 1 & 2 Attendances: Percentage Over 12 Hours"]},
            "check": {"type": "ratio_pct", "num": [NUM], "den": [DEN], "dp": 1, "expect": v}}}
    (HERE / "ed12h.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"{period} ({status}): England {out['_meta']['england']['ed_12h']}% over 12h from arrival (IPR {IPR['ed_12h']}%)")
    for code in sorted(trusts):
        f = out[code]["ed_12h"]
        print(f"  {code}: {f['value']}% ({f['num']:,} of {f['den']:,})")


if __name__ == "__main__":
    main()
