"""Minimal standard-library .xlsx reader (openpyxl is not available under `python -I`).

read_xlsx(path) -> {sheet_name: [[cell, ...], ...]}  values are str, float or None.
Only reads values (shared strings, inline strings, numbers); ignores styles and formulas.
"""
import re
import zipfile
import xml.etree.ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def _col(ref):
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group():
        n = n * 26 + ord(ch) - 64
    return n - 1


def read_xlsx(path, sheets=None):
    z = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
            shared.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    target = {r.get("Id"): r.get("Target") for r in rels}
    out = {}
    for s in wb.find("m:sheets", NS):
        name = s.get("name")
        if sheets and name not in sheets:
            continue
        t = target[s.get(REL)].lstrip("/")
        t = t if t.startswith("xl/") else "xl/" + t
        rows = []
        for row in ET.fromstring(z.read(t)).iter("{%s}row" % NS["m"]):
            vals = []
            for c in row.findall("m:c", NS):
                i = _col(c.get("r"))
                while len(vals) < i:
                    vals.append(None)
                typ, v = c.get("t"), c.find("m:v", NS)
                if typ == "s" and v is not None:
                    val = shared[int(v.text)]
                elif typ == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter("{%s}t" % NS["m"]))
                elif v is None:
                    val = None
                elif typ in ("str", "e"):
                    val = v.text
                else:
                    try:
                        val = float(v.text)
                    except ValueError:
                        val = v.text
                vals.append(val)
            rows.append(vals)
        out[name] = rows
    return out


if __name__ == "__main__":
    import sys
    for name, rows in read_xlsx(sys.argv[1]).items():
        print(f"== {name}: {len(rows)} rows")
        for r in rows[: int(sys.argv[2]) if len(sys.argv) > 2 else 15]:
            print(r)
