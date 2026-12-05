"""Build a Leaflet map of GP practices and hospitals in historic Somerset:
Somerset Council, Bath and North East Somerset, and North Somerset.

Sources:
  - GP practices: NHS ODS ORD API. Organisations commissioned by each sub-ICB location that
    hold an active GP Practice role (RO76), kept only if their postcode lies in the area's
    local authority (the BSW and BNSSG sub-ICBs also cover Wiltshire, Swindon, Bristol, S Glos).
  - Hospitals: curated from ODS trust site lists (Somerset FT RH5, RUH Bath RD1, UHBW RA7)
    plus independent hospitals.
  - Coordinates and local authority: postcodes.io (postcode centroids).

Run: python build.py   -> writes index.html next to this file.
"""
import concurrent.futures as cf
import datetime
import json
import pathlib
import urllib.request

UA = {"User-Agent": "curl/8.0", "Accept": "application/json"}
ODS = "https://directory.spineservices.nhs.uk/ORD/2-0-0/organisations"
HERE = pathlib.Path(__file__).parent
RAW = HERE / "raw"  # verbatim snapshots of every source response, viewable from the provenance tab
RAW_GEO = {}  # every postcodes.io result seen in this build
RAW_FILES = {}  # source id -> [{"file", "label"}]

# sub-ICB location code -> local authorities (postcodes.io admin_district) to keep
AREAS = {
    "11X": ["Somerset"],
    "92G": ["Bath and North East Somerset"],
    "15C": ["North Somerset"],
}

# RTT is published per trust, so these figures cover every site of the trust
TRUSTS = {"RH5", "RD1", "RA7"}

# hospitals with their own row in the KO41a complaints site file; others use their trust's figure
COMPLAINT_SITES = {"Weston General Hospital": "RA7C2"}

HOSPITALS = [
    # name, postcode, kind, operator, note, RTT provider code (rtt.json)
    ("Musgrove Park Hospital", "TA1 5DA", "Acute", "Somerset NHS FT", "Major hospital with A&E", "RH5"),
    ("Yeovil District Hospital", "BA21 4AT", "Acute", "Somerset NHS FT", "Major hospital with A&E", "RH5"),
    ("Bridgwater Community Hospital", "TA6 4GU", "Community", "Somerset NHS FT", "Urgent Treatment Centre", "RH5"),
    ("Burnham-on-Sea War Memorial Hospital", "TA8 1ED", "Community", "Somerset NHS FT", "", "RH5"),
    ("Chard Hospital", "TA20 1NF", "Community", "Somerset NHS FT", "", "RH5"),
    ("Crewkerne Hospital", "TA18 8BG", "Community", "Somerset NHS FT", "", "RH5"),
    ("Frome Community Hospital", "BA11 2FH", "Community", "Somerset NHS FT", "", "RH5"),
    ("Minehead Community Hospital", "TA24 6DF", "Community", "Somerset NHS FT", "", "RH5"),
    ("Shepton Mallet Community Hospital", "BA4 4PG", "Community", "Somerset NHS FT", "", "RH5"),
    ("South Petherton Hospital", "TA13 5AR", "Community", "Somerset NHS FT", "", "RH5"),
    ("Wellington & District Cottage Hospital", "TA21 8QQ", "Community", "Somerset NHS FT", "", "RH5"),
    ("West Mendip Community Hospital", "BA6 8JD", "Community", "Somerset NHS FT", "Community urgent care", "RH5"),
    ("Williton Hospital", "TA4 4RA", "Community", "Somerset NHS FT", "", "RH5"),
    ("Wincanton Community Hospital", "BA9 9DQ", "Community", "Somerset NHS FT", "", "RH5"),
    ("Shepton Mallet Treatment Centre", "BA4 4LP", "Treatment centre", "Independent (NHS-funded)", "Planned surgery", "NTPH1"),
    ("Nuffield Health Taunton Hospital", "TA2 6AN", "Independent", "Nuffield Health", "", "NT238"),
    ("Trinity Hospital, Taunton", "TA1 3JG", "Independent", "Independent", "", ""),
    ("Wellesley Hospital, Wellington", "TA21 9FF", "Independent", "Independent", "", ""),
    ("Butleigh Hospital", "BA6 8TF", "Independent", "Independent", "", ""),
    # Bath and North East Somerset
    ("Royal United Hospital Bath", "BA1 3NG", "Acute", "Royal United Hospitals Bath NHS FT", "Major hospital with A&E; includes the Royal National Hospital for Rheumatic Diseases", "RD1"),
    ("Paulton Hospital", "BS39 7SB", "Community", "NHS", "", "RD1"),
    ("St Martin's Hospital, Bath", "BA2 5RP", "Community", "NHS", "", "RD1"),
    ("Sulis Hospital Bath", "BA2 8SF", "Independent", "Owned by RUH Bath NHS FT", "Private and NHS planned care", "G3Z1Q"),
    ("The Bath Clinic", "BA2 7BR", "Independent", "Circle Health Group", "", "NT402"),
    # North Somerset
    ("Weston General Hospital", "BS23 4TQ", "Acute", "Bristol NHS FT", "A&E (check opening hours)", "RA7"),
    ("Clevedon Hospital", "BS21 6BS", "Community", "Bristol NHS FT", "Outpatient clinics", "RA7"),
]


def get(url, data=None):
    headers = dict(UA)
    if data is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(data).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=30))


def save_raw(name, obj):
    RAW.mkdir(exist_ok=True)
    (RAW / name).write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding="utf-8")
    return f"raw/{name}"


def geocode(postcodes):
    pcs, geo = sorted(set(postcodes)), {}
    for i in range(0, len(pcs), 100):
        for r in get("https://api.postcodes.io/postcodes", {"postcodes": pcs[i:i + 100]})["result"]:
            geo[r["query"]] = r["result"]
    RAW_GEO.update(geo)
    return geo


def gp_detail(link):
    d = get(link + "?_format=json")["Organisation"]
    return d


def gp_record(d):
    if not any(r["id"] == "RO76" and r.get("Status") == "Active" for r in d["Roles"]["Role"]):
        return None
    loc = d["GeoLoc"]["Location"]
    addr = ", ".join(loc[k].title() for k in ("AddrLn1", "AddrLn2", "AddrLn3", "Town") if loc.get(k))
    phone = next((c["value"] for c in d.get("Contacts", {}).get("Contact", []) if c["type"] == "tel"), "")
    return {"type": "gp", "name": d["Name"].title().replace("'S ", "'s "), "code": d["OrgId"]["extension"],
            "address": addr, "postcode": loc["PostCode"], "phone": phone}


def gp_practices():
    candidates, files = [], []
    for code, districts in AREAS.items():
        resp = get(f"{ODS}?RelTypeId=RE4&TargetOrgId={code}&RelStatus=active&Limit=1000")
        files.append({"file": save_raw(f"ods_commissioned_by_{code}.json", resp),
                      "label": f"ODS: all organisations commissioned by sub-ICB {code} (before filtering)"})
        candidates += [(o, districts) for o in resp["Organisations"] if o["PrimaryRoleId"] == "RO177"]
    geo = geocode(o["PostCode"] for o, _ in candidates)
    keep = [o["OrgLink"] for o, ds in candidates
            if geo.get(o["PostCode"]) and geo[o["PostCode"]]["admin_district"] in ds]
    with cf.ThreadPoolExecutor(8) as ex:
        details = list(ex.map(gp_detail, keep))
    files.append({"file": save_raw("ods_gp_records.json", details),
                  "label": "ODS: full records of organisations in the three council areas (GP role checked after this)"})
    RAW_FILES["ods-gp"] = files
    return [p for p in map(gp_record, details) if p]


def hospital_raw():
    files = []
    for code in sorted({c for *_, c in HOSPITALS} & TRUSTS):
        resp = get(f"{ODS}?RelTypeId=RE6&TargetOrgId={code}&RelStatus=active&Limit=1000")
        files.append({"file": save_raw(f"ods_sites_{code}.json", resp),
                      "label": f"ODS: all active sites of trust {code} (hospitals hand-picked from these)"})
    cols = ["name", "postcode", "kind", "operator", "note", "rtt_provider_code"]
    files.insert(0, {"file": save_raw("hospitals_curated.json", [dict(zip(cols, h)) for h in HOSPITALS]),
                     "label": "Curated hospital list as used on the map (HOSPITALS in build.py)"})
    RAW_FILES["hospitals"] = files


def month_end(year, month):
    nxt = datetime.date(year + month // 12, month % 12 + 1, 1)
    return (nxt - datetime.timedelta(days=1)).isoformat()


def coverage(src, today):
    """The time span each source's data describes, for the provenance timeline."""
    sid = src["id"]
    if sid in ("ods-gp", "postcodes", "hospitals"):
        day = (src.get("retrieved") or today)[:10]
        what = {"ods-gp": "Register as it stood when fetched", "postcodes": "Postcode directory as served when fetched",
                "hospitals": "List curated by hand on this date"}[sid]
        return {"type": "snapshot", "start": day, "end": day, "label": what,
                "frequency": {"ods-gp": "Live register, updated continuously",
                              "postcodes": "Follows the ONS Postcode Directory, released quarterly",
                              "hospitals": "Manual"}[sid],
                "evidence": {"ods-gp": "Retrieval time of the API calls in this build",
                             "postcodes": "Retrieval time only: postcodes.io does not say which ONS Postcode Directory release it serves (not verified)",
                             "hospitals": "Date the list was put together in this project"}[sid]}
    if sid == "rtt" and src.get("period"):
        d = datetime.datetime.strptime(src["period"], "%B %Y")
        return {"type": "month", "start": d.date().isoformat(), "end": month_end(d.year, d.month),
                "label": f"Waiting list as at {month_end(d.year, d.month)} (people still waiting at month end; their waits began earlier)",
                "frequency": "Monthly, published about 6 weeks after month end",
                "evidence": "Period column of the CSV (every row reads RTT-September-2026) and file name 20260930-...; "
                            "publication date 12 Nov 2026 from GOV.UK release page and file Last-Modified header"}
    if sid == "complaints" and src.get("period"):
        y = int(src["period"][:4])
        return {"type": "period", "start": f"{y}-04-01", "end": f"{y + 1}-03-31",
                "label": f"Complaints received in financial year {src['period']}",
                "frequency": "Annual (financial year), published about 6 months after year end",
                "evidence": "Year column of all four CSVs reads 2025-26; metadata workbook says 'Reporting period - Financial year (2025-26)'; "
                            "publication page says complaints received between 1 April 2025 and 31 March 2026, published 15 Oct 2026"}
    if sid == "ask-rtt":
        return {"type": "month", "start": "2026-09-01", "end": "2026-09-30",
                "label": "Same September 2026 RTT extract as the waiting-times source, queried live",
                "frequency": "Live queries; data changes only when the extract file is replaced",
                "evidence": "Period column of raw/rtt_full_extract_sep26.zip (every row RTT-September-2026)"}
    if sid == "basemap":
        return {"type": "live", "label": "Loaded live each time the page opens", "frequency": "Live"}
    return None


def update_provenance(places, rtt, comp):
    """Refresh the automated fields in provenance.json and log this build."""
    path = HERE / "provenance.json"
    prov = json.loads(path.read_text(encoding="utf-8"))
    now = datetime.datetime.now().isoformat(timespec="seconds")
    gps = sum(p["type"] == "gp" for p in places)
    hosp = sum(p["type"] == "hospital" for p in places)
    meta = rtt.get("_meta", {})
    for src in prov["sources"]:
        if src["id"] in RAW_FILES:
            src["raw"] = RAW_FILES[src["id"]]
        if src["id"] == "rtt":
            src["raw"] = meta.get("raw", [])
        if src["id"] == "complaints":
            cm = comp.get("_meta", {})
            src.update(raw=cm.get("raw", []), period=cm.get("year"), processed=cm.get("processed"),
                       records=f"{sum(p['type'] == 'gp' and p['complaints'] is not None for p in places)} of {gps} GP practices; "
                               f"{sum(p['type'] == 'hospital' and p['complaints'] is not None for p in places)} of {hosp} hospitals")
        if src["id"] == "ods-gp":
            src.update(retrieved=now, records=gps)
        elif src["id"] == "postcodes":
            src.update(retrieved=now, records=len({p["postcode"] for p in places}))
        elif src["id"] == "hospitals":
            src["records"] = hosp
        elif src["id"] == "rtt":
            src.update(period=meta.get("period"), records=len(meta.get("providers", [])),
                       processed=meta.get("processed"))
    for src in prov["sources"]:
        src["coverage"] = coverage(src, now)
    prov["builds"].append({"built": now, "gp_practices": gps, "hospitals": hosp,
                           "rtt_period": meta.get("period"),
                           "complaints_year": comp.get("_meta", {}).get("year")})
    path.write_text(json.dumps(prov, indent=1, ensure_ascii=False), encoding="utf-8")
    return prov


def main():
    places = gp_practices()
    hospital_raw()
    load = lambda f: json.loads((HERE / f).read_text(encoding="utf-8")) if (HERE / f).exists() else {}
    rtt, comp = load("rtt.json"), load("complaints.json")
    for p in places:
        p["complaints"] = comp.get("gp", {}).get(p["code"])
    def hospital_complaints(name, code):
        site = COMPLAINT_SITES.get(name)
        if site and site in comp.get("site", {}):
            return {**comp["site"][site], "scope": "site"}
        if code in comp.get("org", {}):
            return {**comp["org"][code], "scope": "trust"}
        return None
    places += [{"type": "hospital", "name": n, "postcode": pc, "kind": k, "operator": op, "note": note,
                "rtt": rtt.get(code), "trustwide": code in TRUSTS,
                "complaints": hospital_complaints(n, code)}
               for n, pc, k, op, note, code in HOSPITALS]
    geo = geocode(p["postcode"] for p in places)
    for p in places:
        g = geo.get(p["postcode"])
        p["lat"], p["lon"] = (g["latitude"], g["longitude"]) if g else (None, None)
        p["town"] = g["admin_ward"] if g else ""
        p["area"] = g["admin_district"] if g else ""
    missing = [p["name"] for p in places if p["lat"] is None]
    if missing:
        print("No location for:", missing)
    places = [p for p in places if p["lat"] is not None]
    RAW_FILES["postcodes"] = [{"file": save_raw("postcodes.json", RAW_GEO),
                               "label": "postcodes.io: full lookup result for every postcode used"}]
    prov = update_provenance(places, rtt, comp)
    html = (HERE / "template.html").read_text(encoding="utf-8")
    html = html.replace("__DATA__", json.dumps(places)).replace("__PROVENANCE__", json.dumps(prov))
    (HERE / "index.html").write_text(html, encoding="utf-8")
    for area in sorted({p["area"] for p in places}):
        n = lambda t: sum(p["type"] == t and p["area"] == area for p in places)
        print(f"{area}: {n('gp')} GP practices, {n('hospital')} hospitals")


if __name__ == "__main__":
    main()
