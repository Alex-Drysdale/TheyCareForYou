"""Summarise NHS written complaints (KO41a hospitals, KO41b GP practices) for the map's areas.

Input: the "Data on Written Complaints in the NHS <year> CSV.zip" from
  https://digital.nhs.uk/data-and-information/publications/statistical/data-on-written-complaints-in-the-nhs
Output: complaints.json  {"_meta", "gp": {practice code: ...}, "site": {site code: ...}, "org": {trust code: ...}}
        raw/complaints_gp_rows.csv, raw/complaints_hospital_site_rows.csv, raw/complaints_hospital_org_rows.csv
        (verbatim rows for the local area, unchanged)

Run: python complaints.py path/to/zip
"""
import csv
import datetime
import io
import json
import pathlib
import sys
import zipfile

HERE = pathlib.Path(__file__).parent
STEP = {"id": "complaints", "label": "complaints.py", "does": "Keep local GP, hospital-site and trust rows; count outcomes",
        "inputs": ["raw/complaints/Data on Written Complaints in the NHS 2025-26 CSV.zip"], "rules": ["complaints.py:SUB_ICBS", "complaints.py:TRUSTS"],
        "outputs": ["raw/complaints_gp_rows.csv", "raw/complaints_hospital_site_rows.csv", "raw/complaints_hospital_org_rows.csv", "complaints.json"]}
SUB_ICBS = {"11X", "92G", "15C"}          # GP rows kept for these sub-ICB locations
TRUSTS = {"RH5", "RD1", "RA7"}            # hospital rows kept for these trusts


def read(z, part):
    name = next(n for n in z.namelist() if part in n and n.endswith(".csv"))
    raw = z.read(name)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:  # the KO41a files are Windows-1252
        text = raw.decode("cp1252")
    return name, list(csv.DictReader(io.StringIO(text)))


def save(rows, fname):
    (HERE / "raw").mkdir(exist_ok=True)
    with open(HERE / "raw" / fname, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return f"raw/{fname}"


def n(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


def outcome(new, resolved, upheld, partly, not_upheld):
    return {"new": n(new), "resolved": n(resolved), "upheld": n(upheld),
            "partly": n(partly), "not_upheld": n(not_upheld)}


def hospital_summary(r):
    s = outcome(r["Complaints_Total_New"], r["Complaints_Total_Resolved"], r["Complaints_Number_Upheld"],
                r["Complaints_Number_Partially_Upheld"], r["Complaints_Number_Not_Upheld"])
    subjects = [(k.replace("Subject_Area_", "").replace("_", " "), n(v)) for k, v in r.items()
                if k.startswith("Subject_Area_") and not k.endswith(("Sub_Total", "_Total")) and n(v)]
    s["subjects"] = [{"name": k, "count": v} for k, v in sorted(subjects, key=lambda x: -x[1])[:3]]
    s["name"] = r.get("Site_Name") or r["Organisation_Name"]
    s["trust"] = r["Organisation_Name"]
    return s


def main(zip_path):
    z = zipfile.ZipFile(zip_path)
    gp_name, gp_rows = read(z, "Practice Level")
    site_name, site_rows = read(z, "Site Level")
    org_name, org_rows = read(z, "Org Level")
    gp_rows = [r for r in gp_rows if r["Sub ICB Code"] in SUB_ICBS and r["Return"] == "GP"]
    site_rows = [r for r in site_rows if r["Organisation_Code"] in TRUSTS]
    org_rows = [r for r in org_rows if r["Organisation_Code"] in TRUSTS]
    year = gp_rows[0]["Year"]

    out = {"gp": {}, "site": {}, "org": {}}
    for r in gp_rows:
        out["gp"][r["Organisation Code"]] = outcome(
            r["1.4 Total New"], r["1.5 Total Resolved"], r["1.6 Number Upheld"],
            r["1.7 Number Partially Upheld"], r["1.8 Number Not Upheld"])
    for r in site_rows:
        if r["Site_Code"] != r["Organisation_Code"]:  # a real site, not the trust-level line
            out["site"][r["Site_Code"]] = hospital_summary(r)
    for r in org_rows:
        out["org"][r["Organisation_Code"]] = hospital_summary(r)

    raw = [
        {"file": save(gp_rows, "complaints_gp_rows.csv"),
         "label": f"KO41b {year}: GP practice rows for sub-ICBs {', '.join(sorted(SUB_ICBS))}, unchanged"},
        {"file": save(site_rows, "complaints_hospital_site_rows.csv"),
         "label": f"KO41a {year}: site rows for trusts {', '.join(sorted(TRUSTS))}, unchanged"},
        {"file": save(org_rows, "complaints_hospital_org_rows.csv"),
         "label": f"KO41a {year}: trust rows for {', '.join(sorted(TRUSTS))}, unchanged"},
    ]
    out["_meta"] = {"year": year, "source_file": pathlib.Path(zip_path).name,
                    "csv": [gp_name, site_name, org_name],
                    "processed": datetime.datetime.now().isoformat(timespec="seconds"), "raw": raw}
    (HERE / "complaints.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{year}: {len(out['gp'])} GP practices, {len(out['site'])} hospital sites, {len(out['org'])} trusts")


if __name__ == "__main__":
    main(sys.argv[1])
