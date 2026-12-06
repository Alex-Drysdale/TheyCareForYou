"""Community health services waiting lists (IPR "community_18w" and "community_52w").

Input:  raw/community/Community-health-services-waiting-lists-2026-27-September.xlsx, unchanged, from
        https://www.england.nhs.uk/statistics/statistical-work-areas/community-health-services-waiting-lists/
        (CHS SitRep, provider basis, published 12/11/2026). No CSV is published; the xlsx is read with the stdlib.
Output: raw/community/community_local_rows.csv - the publisher's rows, values unchanged, as one long table:
          "Table 3" rows: the national overview (England, Adult services, CYP services, each service line);
          "Table 4-4h" rows: one row per local organisation and service line, the total from Table 4 and
          each weekly band from Tables 4a-4h. Column names are Table 3's headers.
        community.json - England and local figures with raw locators and checks.

England: the Table 3 "England" row. It includes the week bands of adult safeguarding, looked after children and
CYP safeguarding, which are suppressed below national level (so Table 4's service lines sum lower).
community_18w = waiting 0-18 weeks (bands 0-1 .. >12-18) / total waiting list.
community_52w = waiting over 52 weeks (bands >52-104 and >104) / total waiting list.
The total is the denominator because the publisher notes some providers report a total without week bands.
Run: python -I community.py
"""
import csv
import datetime
import json
import pathlib
import re
import xml.etree.ElementTree as ET
import zipfile

HERE = pathlib.Path(__file__).parent
STEP = {"id": "community", "label": "community.py",
        "does": "Keep the local community providers' and ICBs' rows (all service lines, total and week bands) plus the England overview; compute % waiting under 18 weeks and over 52 weeks",
        "inputs": ["raw/community/Community-health-services-waiting-lists-2026-27-September.xlsx"],
        "rules": ["community.py:ORGS"],
        "outputs": ["raw/community/community_local_rows.csv", "community.json"]}
ORGS = {
    "RH5": "Somerset NHS Foundation Trust",
    "NLX": "Sirona care & health",
    "NDA": "HCRG Care Services Ltd",
    "QSL": "NHS Somerset ICB",
    "QUY": "NHS Bristol, North Somerset and South Gloucestershire ICB",
    "QOX": "NHS Bath and North East Somerset, Swindon and Wiltshire ICB",
}
SCOPE = {"NDA": "One national return for all HCRG Care Services contracts in England; it is not in any South West ICB total and the file cannot show the BSW share."}
SRC = HERE / "raw" / "community" / "Community-health-services-waiting-lists-2026-27-September.xlsx"
OUT_CSV = HERE / "raw" / "community" / "community_local_rows.csv"
CSV_REL = "raw/community/community_local_rows.csv"
SOURCE_URL = "https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/11/Community-health-services-waiting-lists-2026-27-September.xlsx"
LANDING = "https://www.england.nhs.uk/statistics/statistical-work-areas/community-health-services-waiting-lists/"
PERIOD = "September 2026"
IPR = {"community_18w": 76.1, "community_52w": 7.0}

TOTAL = "Total waiting list"
BANDS = ["Waiting 0-1 weeks", "Waiting >1-2 weeks", "Waiting >2-4 weeks", "Waiting >4-12 weeks",
         "Waiting >12-18 weeks", "Waiting >18-52 weeks", "Waiting >52-104 weeks", "Waiting >104 weeks"]
UNDER18, OVER52 = BANDS[:5], BANDS[6:]
TABLES = ["Table 4"] + [f"Table 4{c}" for c in "abcdefgh"]  # total, then one table per week band
COLUMNS = ["Table", "Organisation Type", "Organisation Code", "Organisation Name", "Service", TOTAL] + BANDS
METHOD = {"community_18w": "Sum of the five week bands up to 18 weeks divided by the total waiting list (not the band sum), over all service lines; England from the Table 3 England row.",
          "community_52w": "Waiting >52-104 weeks plus >104 weeks divided by the total waiting list (not the band sum), over all service lines; England from the Table 3 England row."}

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def read_xlsx(path):
    """{sheet name: [list of cell strings per row]} using only the standard library."""
    z = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(NS + "si"):
            shared.append("".join(t.text or "" for t in si.iter(NS + "t")))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    out = {}
    for s in ET.fromstring(z.read("xl/workbook.xml")).iter(NS + "sheet"):
        target = rels[s.get(RNS + "id")].lstrip("/")
        target = target if target.startswith("xl/") else "xl/" + target
        rows = []
        for row in ET.fromstring(z.read(target)).iter(NS + "row"):
            cells = {}
            for c in row.iter(NS + "c"):
                col = 0
                for ch in re.match(r"[A-Z]+", c.get("r")).group():
                    col = col * 26 + ord(ch) - 64
                v, t = c.find(NS + "v"), c.get("t")
                if t == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter(NS + "t"))
                elif v is None:
                    continue
                else:
                    val = shared[int(v.text)] if t == "s" else v.text
                cells[col - 1] = val
            rows.append([cells.get(i, "") for i in range(max(cells) + 1)] if cells else [])
        out[s.get("name")] = rows
    return out


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return 0.0


def header_index(rows, first):
    return next(i for i, r in enumerate(rows) if r and r[0] == first)


def build_rows(book):
    out = []
    t3 = book["Table 3"]
    h = next(i for i, r in enumerate(t3) if len(r) > 1 and r[1] == TOTAL)
    assert t3[h][1:10] == [TOTAL] + BANDS, t3[h]
    for r in t3[h + 1:]:
        if r and r[0]:
            r = r + [""] * (10 - len(r))
            out.append({"Table": "Table 3", "Organisation Type": "National", "Organisation Code": "",
                        "Organisation Name": "England", "Service": r[0], TOTAL: r[1], **dict(zip(BANDS, r[2:10]))})
    data, first_services = {}, None
    for t in TABLES:
        rows = book[t]
        h = header_index(rows, "Organisation Type")
        services = rows[h][3:]
        first_services = first_services or services
        assert services == first_services, t
        for r in rows[h + 1:]:
            if len(r) > 1 and r[1] in ORGS:
                data.setdefault(r[1], {})[t] = (r[0], r[2], r + [""] * (len(services) + 3 - len(r)))
    for code in sorted(ORGS):
        assert code in data and set(data[code]) == set(TABLES), f"{code} missing from the publication"
        otype, oname, _ = data[code]["Table 4"]
        for j, svc in enumerate(first_services, start=3):
            row = {"Table": "Table 4-4h", "Organisation Type": otype, "Organisation Code": code,
                   "Organisation Name": oname, "Service": svc, TOTAL: data[code]["Table 4"][2][j]}
            for band, t in zip(BANDS, TABLES[1:]):
                row[band] = data[code][t][2][j]
            out.append(row)
    return out


def pct(rows, numcols, dp=1):
    den = sum(num(r[TOTAL]) for r in rows)
    n = sum(num(r[c]) for r in rows for c in numcols)
    return (round(100 * n / den, dp) if den else None), n, den


def main():
    book = read_xlsx(SRC)
    cover = {r[0]: r[1] for r in book["Cover page"] if len(r) > 1}
    published = datetime.datetime.strptime(cover["Published:"], "%d/%m/%Y").date().isoformat()
    rows = build_rows(book)
    with open(OUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)

    eng = [r for r in rows if r["Table"] == "Table 3" and r["Service"] == "England"]
    england = {"community_18w": pct(eng, UNDER18)[0], "community_52w": pct(eng, OVER52)[0]}
    meta = {"period": PERIOD, "source_url": SOURCE_URL, "landing_page": LANDING, "published": published,
            "processed": datetime.datetime.now().isoformat(timespec="seconds"),
            "england": england, "ipr_england": IPR, "method": METHOD,
            "raw": [{"file": CSV_REL, "label": "NHS England CHS waiting lists, September 2026: Table 3 national rows and Tables 4-4h rows for the local organisations, values unchanged, reshaped to one row per organisation and service line"}],
            "england_raw": {"file": CSV_REL, "format": "csv", "find": {"Table": "Table 3", "Service": "England"}},
            "no_data": {},
            "notes": ["ICB rows appear to be sums of providers assigned to the ICB: QSL equals RH5 and QUY equals NLX in every cell.",
                      "Providers report once, irrespective of how many ICBs they serve; the BSW ICB (QOX) row is blank."]}
    out = {}
    for code, name in sorted(ORGS.items()):
        org_rows = [r for r in rows if r["Organisation Code"] == code]
        if not sum(num(r[TOTAL]) for r in org_rows):
            meta["no_data"][code] = f"{name}: row present in the publication but blank for every service line"
            continue
        entry = {"name": name}
        if code in SCOPE:
            entry["scope"] = SCOPE[code]
        for mid, cols in (("community_18w", UNDER18), ("community_52w", OVER52)):
            value, n, d = pct(org_rows, cols)
            entry[mid] = {"value": value, "num": int(n), "den": int(d), "period": PERIOD,
                          "raw": {"file": CSV_REL, "format": "csv", "find": {"Organisation Code": code}, "columns": [TOTAL] + cols},
                          "check": {"type": "ratio_pct", "num": cols, "den": [TOTAL], "dp": 1, "expect": value}}
        out[code] = entry
    (HERE / "community.json").write_text(json.dumps({"_meta": meta, **out}, indent=1), encoding="utf-8")
    print(f"England 18w {england['community_18w']} (IPR {IPR['community_18w']})  52w+ {england['community_52w']} (IPR {IPR['community_52w']})")
    for code, e in out.items():
        print(f"{code:5} {e['name'][:45]:45} <18w {e['community_18w']['value']}%  52w+ {e['community_52w']['value']}%  total {e['community_18w']['den']}")
    for code, note in meta["no_data"].items():
        print(code, note)


if __name__ == "__main__":
    main()
