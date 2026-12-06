"""Inpatients with a learning disability and autistic inpatients with the longest lengths of stay, by ICB.

Input: raw/lda/LD_AT_DataTables_Sep2026.xlsx, table 5.7, from NHS England Digital's Learning Disability Services
  Monthly Statistics (Assuring Transformation, AT: September 2026), published 15 Oct 2026:
  https://digital.nhs.uk/data-and-information/publications/statistical/learning-disability-services-statistics/at-september-2026-mhsds-august-2026
  (table 5.7 is only in the xlsx, not in the AT CSV).
Output: raw/lda/lda_local_rows.csv and lda.json

"Longest lengths of stay" (table 5.7 note 3): total length of stay, contiguous episodes combined into spells, of
  9+ months for under 18s, 2+ years for adults not under a restriction order, 5+ years for restricted adults
  (MHA s41 / s49). Proportion = people in hospital at month end meeting that / all inpatients at month end.
The sheet is flattened to one row per organisation x measure x month with its Numerator / Denominator / Proportion
cells copied as published (counts rounded to 5, '*' suppressed, proportions as whole numbers). Openpyxl is not
needed: the xlsx is read with zipfile + ElementTree.

Run: python lda.py
"""
import csv
import datetime
import json
import pathlib
import re
import xml.etree.ElementTree as ET
import zipfile

HERE = pathlib.Path(__file__).parent
SRC = "raw/lda/LD_AT_DataTables_Sep2026.xlsx"
OUT_CSV = "raw/lda/lda_local_rows.csv"
SHEET = "5.7"
STEP = {"id": "lda", "label": "lda.py",
        "does": "Flatten AT table 5.7 (longest lengths of stay) for England and the three local ICBs",
        "inputs": ["raw/lda/LD_AT_DataTables_Sep2026.xlsx"], "rules": ["lda.py:ORGS"],
        "outputs": ["raw/lda/lda_local_rows.csv", "lda.json"]}
ORGS = {"QSL": "NHS Somerset ICB", "QOX": "NHS Bath and North East Somerset, Swindon and Wiltshire ICB",
        "QUY": "NHS Bristol, North Somerset and South Gloucestershire ICB"}
MAIN = "Current inpatients with the longest lengths of stay"
MONTH = "2026-09"
IPR = {"lda_long_stay": 44.2}
IPR_SERIES = {"2026-04": 45.4, "2026-05": 44.8, "2026-06": 44.2, "2026-07": 44.7, "2026-08": 44.0, "2026-09": 44.2}
COLS = ["Org code", "Org name", "Measure", "Month", "Numerator", "Denominator", "Proportion"]
A = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def col_index(ref):
    letters = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def read_sheet(path, sheet):
    """{row number: {column number: text}} for one worksheet."""
    z = zipfile.ZipFile(path)
    ss = [''.join(t.text or '' for t in si.iter(A + 't')) for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall(A + 'si')]
    wb = ET.fromstring(z.read('xl/workbook.xml'))
    rel = {r.get('Id'): r.get('Target') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
    s = next(s for s in wb.find(A + 'sheets') if s.get('name') == sheet)
    target = rel[s.get(R + 'id')].lstrip('/')
    target = target if target.startswith('xl/') else 'xl/' + target
    out = {}
    for row in ET.fromstring(z.read(target)).iter(A + 'row'):
        cells = {}
        for c in row.findall(A + 'c'):
            v = c.find(A + 'v')
            if v is None:
                t = c.find('.//' + A + 't')
                val = t.text if t is not None else None
            else:
                val = ss[int(v.text)] if c.get('t') == 's' else v.text
            if val not in (None, ''):
                cells[col_index(c.get('r'))] = val.strip()
        out[int(row.get('r'))] = cells
    return out


def parse(cells):
    """Long rows: one per org x measure x month."""
    label_row = next(r for r, c in cells.items() if MAIN in c.values())
    month_row = next(r for r, c in cells.items() if c.get(1, "").startswith("Organisation"))
    labels = sorted((col, txt) for col, txt in cells[label_row].items())
    months = {col: (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(float(v)))).strftime("%Y-%m")
              for col, v in cells[month_row].items() if col > 1}
    measure_of = {col: next(txt for lc, txt in labels if lc >= col) for col in months}
    out, code, name = [], None, None
    for r in sorted(cells):
        c = cells[r]
        kind = next((v for k, v in c.items() if v in ("Numerator", "Denominator", "Proportion") and k <= 6), None)
        if not kind:
            continue
        if kind == "Numerator":
            code = c.get(1)
            texts = [v for k, v in c.items() if 1 < k < 6 and v != kind]
            name = texts[0] if texts else code
        for col, month in months.items():
            out.append((code, name, measure_of[col], month, kind, c.get(col, "")))
    rows = {}
    for code, name, measure, month, kind, val in out:
        rows.setdefault((code, measure, month), {"Org code": code, "Org name": name, "Measure": measure, "Month": month})[kind] = val
    return list(rows.values()), [t for _, t in labels]


def main():
    rows, measures = parse(read_sheet(HERE / SRC, SHEET))
    assert measures[0] == MAIN and len(measures) == 4, measures
    local = [r for r in rows if r["Org code"] in ORGS or r["Org code"] == "England"]
    missing = sorted(set(ORGS) - {r["Org code"] for r in local})
    assert not missing, f"org codes not in data: {missing}"
    with open(HERE / OUT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(local)

    def get(code, measure, month=MONTH):
        return next(r for r in local if r["Org code"] == code and r["Measure"] == measure and r["Month"] == month)

    # the three groups make up the headline numerator
    e = get("England", MAIN)
    assert sum(int(get("England", m)["Numerator"]) for m in measures[1:]) == int(e["Numerator"])
    series = {m: round(100 * int(get("England", MAIN, m)["Numerator"]) / int(get("England", MAIN, m)["Denominator"]), 1) for m in IPR_SERIES}
    england = series[MONTH]
    out = {}
    for code, name in ORGS.items():
        r = get(code, MAIN)
        n = lambda v: float(v) if v not in ("", "*") else None
        out[code] = {"name": name, "lda_long_stay": {
            "value": n(r["Proportion"]), "num": n(r["Numerator"]), "den": n(r["Denominator"]), "period": "September 2026 (inpatients at 30/09/2026)",
            "raw": {"file": OUT_CSV, "format": "csv", "find": {"Org code": code, "Measure": MAIN, "Month": MONTH}, "columns": COLS},
            "check": {"type": "equals", "column": "Proportion", "expect": r["Proportion"]},
            "breakdown": {m.replace("Current ", ""): {k: get(code, m)[k] for k in ("Numerator", "Denominator", "Proportion")} for m in measures[1:]}}}
    meta = {"period": "September 2026",
            "source_url": "https://files.digital.nhs.uk/84/A3DE98/LD_AT_DataTables_Sep2026.xlsx",
            "landing_page": "https://digital.nhs.uk/data-and-information/publications/statistical/learning-disability-services-statistics/at-september-2026-mhsds-august-2026",
            "published": "2026-10-15", "processed": datetime.datetime.now().isoformat(timespec="seconds"),
            "england": {"lda_long_stay": england}, "ipr_england": IPR, "england_series": series,
            "method": {"lda_long_stay": "AT table 5.7: inpatients at month end with total length of stay of 9+ months (under 18), 2+ years (adults, not restricted) or 5+ years (restricted adults) / all inpatients at month end; England recomputed from the published (rounded) counts 935 / 2115."},
            "note": "Table 5.7 is the original monthly data cut. ICB = originating ICB; patients commissioned by hubs or provider collaboratives are only in the England total. "
                    "ICB counts are rounded to 5, so the published ICB proportion (from unrounded counts) is the figure to use."}
    (HERE / "lda.json").write_text(json.dumps({"_meta": meta, **out}, indent=1), encoding="utf-8")
    print(f"{len(local)} local rows -> {OUT_CSV}")
    print("England series:", series, "IPR:", IPR_SERIES)
    for c in ORGS:
        d = out[c]["lda_long_stay"]
        print(f"  {c}: {d['value']}% ({d['num']}/{d['den']})", d["breakdown"])


if __name__ == "__main__":
    main()
