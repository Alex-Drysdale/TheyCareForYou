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

STEP = {"id": "build", "label": "build.py", "does": "Join everything onto hospitals and GP practices; write the map page",
        "inputs": ["src:ods-api", "src:postcodes", "estate.json", "rtt.json", "ae.json", "corridor.json", "complaints.json", "provenance.json"],
        "rules": ["build.py:HOSPITALS", "build.py:AREAS", "build.py:COMPLAINT_SITES", "build.py:TRUSTS"],
        "outputs": ["raw/postcodes.json", "raw/hospitals_curated.json", "raw/ods_gp_records.json", "obj:Hospital", "obj:GP practice",
                    "obj:NHS site", "places.json", "index.html"]}

HOSPITALS = [
    # name, postcode, kind, operator, note, trust/provider code (for RTT, A&E, complaints), register site code (picked by hand from estate.json)
    ("Musgrove Park Hospital", "TA1 5DA", "Acute", "Somerset NHS FT", "Major hospital with A&E", "RH5", "RH5A8"),
    ("Yeovil District Hospital", "BA21 4AT", "Acute", "Somerset NHS FT", "Major hospital with A&E", "RH5", "RH5O4"),
    ("Bridgwater Community Hospital", "TA6 4GU", "Community", "Somerset NHS FT", "Urgent Treatment Centre", "RH5", "RH5K6"),
    ("Burnham-on-Sea War Memorial Hospital", "TA8 1ED", "Community", "Somerset NHS FT", "", "RH5", "RH5F4"),
    ("Chard Hospital", "TA20 1NF", "Community", "Somerset NHS FT", "", "RH5", "RH5F2"),
    ("Crewkerne Hospital", "TA18 8BG", "Community", "Somerset NHS FT", "", "RH5", "RH5F9"),
    ("Frome Community Hospital", "BA11 2FH", "Community", "Somerset NHS FT", "", "RH5", "RH5G5"),
    ("Minehead Community Hospital", "TA24 6DF", "Community", "Somerset NHS FT", "", "RH5", "RH5F5"),
    ("Shepton Mallet Community Hospital", "BA4 4PG", "Community", "Somerset NHS FT", "", "RH5", "RH5F7"),
    ("South Petherton Hospital", "TA13 5AR", "Community", "Somerset NHS FT", "", "RH5", "RH5G1"),
    ("Wellington & District Cottage Hospital", "TA21 8QQ", "Community", "Somerset NHS FT", "", "RH5", "RH5F1"),
    ("West Mendip Community Hospital", "BA6 8JD", "Community", "Somerset NHS FT", "Community urgent care", "RH5", "RH5F8"),
    ("Williton Hospital", "TA4 4RA", "Community", "Somerset NHS FT", "", "RH5", "RH5F6"),
    ("Wincanton Community Hospital", "BA9 9DQ", "Community", "Somerset NHS FT", "", "RH5", "RH5G2"),
    ("Shepton Mallet Treatment Centre", "BA4 4LP", "Treatment centre", "Independent (NHS-funded)", "Planned surgery", "NTPH1", "NTPH1"),
    ("Nuffield Health Taunton Hospital", "TA2 6AN", "Independent", "Nuffield Health", "", "NT238", "NT238"),
    ("Trinity Hospital, Taunton", "TA1 3JG", "Independent", "Independent", "", "", "RH5T8"),
    ("Wellesley Hospital, Wellington", "TA21 9FF", "Independent", "Independent", "", "", "RH5T5"),
    ("Butleigh Hospital", "BA6 8TF", "Independent", "Independent", "", "", "RH5T9"),
    # Bath and North East Somerset
    ("Royal United Hospital Bath", "BA1 3NG", "Acute", "Royal United Hospitals Bath NHS FT", "Major hospital with A&E; includes the Royal National Hospital for Rheumatic Diseases", "RD1", "RD130"),
    ("Paulton Hospital", "BS39 7SB", "Community", "NHS", "", "RD1", "RD129"),
    ("St Martin's Hospital, Bath", "BA2 5RP", "Community", "NHS", "", "RD1", "RD132"),
    ("Sulis Hospital Bath", "BA2 8SF", "Independent", "Owned by RUH Bath NHS FT", "Private and NHS planned care", "G3Z1Q", "G3Z1Q"),
    ("The Bath Clinic", "BA2 7BR", "Independent", "Circle Health Group", "", "NT402", "NT402"),
    # North Somerset
    ("Weston General Hospital", "BS23 4TQ", "Acute", "Bristol NHS FT", "A&E (check opening hours)", "RA7", "RA7C2"),
    ("Clevedon Hospital", "BS21 6BS", "Community", "Bristol NHS FT", "Outpatient clinics", "RA7", "L5R7K"),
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
    for code in sorted({h[5] for h in HOSPITALS} & TRUSTS):
        resp = get(f"{ODS}?RelTypeId=RE6&TargetOrgId={code}&RelStatus=active&Limit=1000")
        files.append({"file": save_raw(f"ods_sites_{code}.json", resp),
                      "label": f"ODS: all active sites of trust {code} (hospitals hand-picked from these)"})
    cols = ["name", "postcode", "kind", "operator", "note", "trust_or_provider_code", "register_site_code"]
    files.insert(0, {"file": save_raw("hospitals_curated.json", [dict(zip(cols, h)) for h in HOSPITALS]),
                     "label": "Curated hospital list as used on the map (HOSPITALS in build.py)"})
    RAW_FILES["hospitals"] = files


def month_end(year, month):
    nxt = datetime.date(year + month // 12, month % 12 + 1, 1)
    return (nxt - datetime.timedelta(days=1)).isoformat()


def coverage(src, today):
    """The time span each source's data describes, for the provenance timeline."""
    sid = src["id"]
    if sid == "estate":
        day = (src.get("retrieved") or today)[:10]
        return {"type": "snapshot", "start": day, "end": day, "label": "Register as it stood when fetched",
                "frequency": "Live register, updated continuously", "evidence": "Retrieval time of the API calls (estate.py)"}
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
    if sid == "ae" and src.get("period"):
        d = datetime.datetime.strptime(src["period"], "%B %Y")
        return {"type": "month", "start": d.date().isoformat(), "end": month_end(d.year, d.month),
                "label": f"A&E attendances during {src['period']}",
                "frequency": "Monthly, published on the second Thursday of the following month",
                "evidence": "Period column of the CSV reads MSitAE-OCTOBER-2026 on every provider row (plus one TOTAL row); "
                            "file Last-Modified 12 Nov 2026; England 74.0% within 4 hours matches the NHS England board report (Nov 2026)"}
    if sid == "corridor" and src.get("period"):
        d = datetime.datetime.strptime(src["period"], "%B %Y")
        return {"type": "period", "start": d.date().isoformat(), "end": month_end(d.year, d.month),
                "label": f"Corridor care each day of {src['period']} (provisional)",
                "frequency": "Monthly, about 6 weeks after month end; previous month revised to final",
                "evidence": "Period column runs 01-Oct-26 to 31-Oct-26; file name says prov; England 2,718 per day matches the NHS England board report (Nov 2026)"}
    if sid == "mhsds":
        return {"type": "period", "start": "2025-10-01", "end": "2026-09-30",
                "label": "Mostly September 2026; some measures are rolling 3 months (Jul-Sep 2026) or 12 months (Oct 2025-Sep 2026)",
                "frequency": "Monthly; 'Performance' (provisional) file about 6 weeks after month end, revised in the next month's 'Final' file",
                "evidence": "REPORTING_PERIOD_START/END columns: 567,583 rows 01/09/2026-30/09/2026, 159,280 rows 01/07/2026-30/09/2026, "
                            "88,291 rows 01/10/2025-30/09/2026; STATUS column reads Performance; England MHS107b 9.52% matches the board report"}
    if sid == "ask-rtt":
        return {"type": "period", "start": "2025-04-01", "end": "2026-10-31",
                "label": "Whatever the loaded files cover: RTT Sep 2026, A&E Sep and Oct 2026, mental health Oct 2025-Sep 2026 (mostly Sep), complaints FY 2025-26, registers as fetched",
                "frequency": "Live queries; data changes only when the files are replaced",
                "evidence": "Period columns of each loaded file (see each source card)"}
    if sid == "basemap":
        return {"type": "live", "label": "Loaded live each time the page opens", "frequency": "Live"}
    return None


# ---- field-level provenance for hospitals ---------------------------------------------------------------
# Every field shown on a hospital card says: which lineage nodes it passed through (path), where its raw value
# lives (file + how to find the row), and a check the page and the tests re-run against that raw value.
BINS_18 = [f"Gt {i:02d} To {i + 1:02d} Weeks SUM 1" for i in range(18)]
BINS_ALL = BINS_18 + [f"Gt {i} To {i + 1} Weeks SUM 1" for i in range(18, 104)] + ["Gt 104 Weeks SUM 1"]
BINS_52 = BINS_ALL[52:]
RTT_MATCH = lambda code: {"Provider Org Code": code, "RTT Part Type": "Part_2", "Treatment Function Code": "C_999"}
RTT_EXCLUDE = {"Commissioner Org Code": "NONC"}  # no commissioner: left out, as in NHS England's provider summaries
AE_ATT = ["A&E attendances Type 1", "A&E attendances Type 2", "A&E attendances Other A&E Department",
          "A&E attendances Booked Appointments Type 1", "A&E attendances Booked Appointments Type 2", "A&E attendances Booked Appointments Other Department"]
AE_OVER = ["Attendances over 4hrs Type 1", "Attendances over 4hrs Type 2", "Attendances over 4hrs Other Department",
           "Attendances over 4hrs Booked Appointments Type 1", "Attendances over 4hrs Booked Appointments Type 2", "Attendances over 4hrs Booked Appointments Other Department"]


CORRIDOR_SRC = "raw/corridor/Corridor-Care-Publication-2026.10-October-prov-v1-csv.csv"
METRIC_OF = {"rtt_total": "rtt_18w", "rtt_pct18": "rtt_18w", "rtt_over52": "rtt_18w", "ae_pct4h": "ae_4h", "corridor_ed": "corridor_ed"}


def load_metrics():
    """metrics/<id>.json pages (files starting research_ are drafts and are skipped)."""
    out = []
    for f in sorted((HERE / "metrics").glob("*.json")):
        if not f.name.startswith("research_") and f.stem != "registry":
            out.append(json.loads(f.read_text(encoding="utf-8")))
    return out


def hospital_fields(p, estate):
    code, site = p["trust_code"], p["site_code"]
    reg = next((x for x in estate.get("sites", []) if x["code"] == site), None)
    here = [x for x in estate.get("sites", []) if x["postcode"] == p["postcode"] and x["code"] != site]
    curated = {"file": "raw/hospitals_curated.json", "format": "json", "find": {"name": p["name"]}}
    F = []

    def f(key, label, value, path, raw=None, check=None, scope="site", via=None):
        F.append({"key": key, "label": label, "value": value, "path": path, "raw": raw, "check": check, "scope": scope, "via": via,
                  "metric": METRIC_OF.get(key)})

    hosp = ["rule:build.py:HOSPITALS", "step:build", "obj:Hospital"]
    f("name", "Name", p["name"], hosp, {**curated, "columns": ["name"]}, {"type": "equals", "column": "name"})
    f("kind", "Type", p["kind"], hosp, {**curated, "columns": ["kind"]}, {"type": "equals", "column": "kind"})
    reg_path = ["src:ods-api", "step:estate", "file:raw/estate_ods_records.json", "step:estate", "file:estate.json", "step:build", "obj:Hospital"]
    if reg:
        f("register", "Register record", f"{reg['code']} · {reg['name'].title()}", reg_path,
          {"file": "raw/estate_ods_records.json", "format": "json", "list": "records", "find": {"OrgId": site},
           "columns": ["OrgId", "Name", "PrimaryRoleDescription", "PostCode", "LastChangeDate"]},
          {"type": "equals", "column": "OrgId", "expect": site}, via="register site code picked by hand in build.py:HOSPITALS")
        if reg.get("run_by_code"):
            closed = (reg.get("run_by_status") or "").startswith("legally")
            f("run_by", "Run by", f"{(reg['run_by'] or '').title()}" + (f" ({reg['run_by_status']})" if closed else ""),
              ["src:ods-api", "step:estate", "file:raw/estate_relationships.json", "step:estate", "file:estate.json", "step:build", "obj:Hospital"],
              {"file": "raw/estate_relationships.json", "format": "json", "list": "sites", "key": site,
               "columns": ["RE6_target", "target_name", "target_legal_status"]},
              {"type": "equals", "column": "RE6_target", "expect": reg["run_by_code"]})
    else:
        f("register", "Register record", None, reg_path, None, None)
    geo_raw = {"file": "raw/postcodes.json", "format": "json", "key": p["postcode"]}
    geo_path = ["src:postcodes", "step:build", "file:raw/postcodes.json", "step:build", "obj:Hospital"]
    f("postcode", "Postcode", p["postcode"], hosp, {**curated, "columns": ["postcode"]}, {"type": "equals", "column": "postcode"})
    f("place", "Ward, council", f"{p['town']}, {p['area']}", geo_path, {**geo_raw, "columns": ["admin_ward", "admin_district"]},
      {"type": "equals", "column": "admin_district", "expect": p["area"]}, via="joined on postcode")
    f("position", "Map position", f"{p['lat']:.5f}, {p['lon']:.5f}", geo_path, {**geo_raw, "columns": ["latitude", "longitude"]},
      {"type": "equals", "column": "latitude", "expect": p["lat"]}, via="postcode centre, not the building")
    f("at_address", "Other register records at this postcode", len(here),
      ["src:ods-api", "step:estate", "file:estate.json", "step:build", "obj:Hospital"],
      {"file": "estate.json", "format": "json", "list": "sites", "find": {"postcode": p["postcode"]}, "columns": ["code", "name", "category", "run_by"]},
      {"type": "count", "expect": len(here) + (1 if reg and reg["postcode"] == p["postcode"] else 0)}, scope="address")
    trust = f"whole trust {code}" if code in TRUSTS else None
    via_trust = f"whole trust: {p['operator']} ({code}), all its hospitals; trust code from build.py:HOSPITALS" if code else None
    r = p.get("rtt")
    rtt_path = ["src:rtt", "file:raw/rtt_full_extract_sep26.zip", "step:rtt", "file:raw/rtt_rows.csv", "step:rtt", "file:rtt.json", "step:build", "obj:Hospital"]
    if r:
        raw = {"file": "raw/rtt_rows.csv", "format": "csv", "find": RTT_MATCH(code), "exclude": RTT_EXCLUDE}
        f("rtt_total", f"Waiting list ({r['period']})", r["total"], rtt_path, {**raw, "columns": BINS_ALL}, {"type": "sum", "columns": BINS_ALL, "expect": r["total"]},
          scope="trust" if trust else "provider", via=via_trust)
        f("rtt_pct18", "Waiting under 18 weeks", f"{r['pct18']}%", rtt_path, {**raw, "columns": BINS_18},
          {"type": "ratio_pct", "num": BINS_18, "den": BINS_ALL, "dp": 1, "expect": r["pct18"]}, scope="trust" if trust else "provider", via=via_trust)
        f("rtt_over52", "Waiting over 52 weeks", r["over52"], rtt_path, {**raw, "columns": BINS_52}, {"type": "sum", "columns": BINS_52, "expect": r["over52"]},
          scope="trust" if trust else "provider", via=via_trust)
    a = p.get("ae")
    if a:
        f("ae_pct4h", f"A&E within 4 hours ({a['period']})", f"{a['pct4h']}%",
          ["src:ae", "file:raw/ae/ae_oct26.csv", "step:ae", "file:raw/ae/ae_local_rows.csv", "step:ae", "file:ae.json", "step:build", "obj:Hospital"],
          {"file": "raw/ae/ae_local_rows.csv", "format": "csv", "find": {"Org Code": code}, "columns": AE_ATT + AE_OVER},
          {"type": "one_minus_ratio_pct", "num": AE_OVER, "den": AE_ATT, "dp": 1, "expect": a["pct4h"]}, scope="trust", via=via_trust)
    cc = (p.get("corridor") or {}).get("ed")
    if cc and cc["avg"] is not None:
        f("corridor_ed", f"Corridor care in A&E, per day ({p['corridor']['period']})", cc["avg"],
          ["src:corridor", "file:" + CORRIDOR_SRC, "step:corridor", "file:raw/corridor/corridor_local_rows.csv", "step:corridor", "file:corridor.json", "step:build", "obj:Hospital"],
          {"file": "raw/corridor/corridor_local_rows.csv", "format": "csv", "find": {"Org Code": code, "Subject": "CorridorCare_ED", "Metric": "Daily"}, "columns": ["Period", "Value"]},
          {"type": "mean", "column": "Value", "dp": 0, "expect": cc["avg"]}, scope="trust", via=via_trust)
    c = p.get("complaints")
    if c:
        site_level = c.get("scope") == "site"
        file = "raw/complaints_hospital_site_rows.csv" if site_level else "raw/complaints_hospital_org_rows.csv"
        f("complaints", "Written complaints (2025-26)", c["new"],
          ["src:complaints", "file:raw/complaints/Data on Written Complaints in the NHS 2025-26 CSV.zip", "step:complaints", "file:" + file,
           "step:complaints", "file:complaints.json", "step:build", "obj:Hospital"],
          {"file": file, "format": "csv", "find": {"Site_Code": COMPLAINT_SITES[p["name"]]} if site_level else {"Organisation_Code": code},
           "columns": ["Complaints_Total_New", "Complaints_Number_Upheld", "Complaints_Number_Partially_Upheld", "Complaints_Number_Not_Upheld"]},
          {"type": "sum", "columns": ["Complaints_Total_New"], "expect": c["new"]}, scope="site" if site_level else "trust",
          via="site row picked in build.py:COMPLAINT_SITES" if site_level else via_trust)
    at = [{"code": x["code"], "name": x["name"], "category": x["category"], "run_by": x.get("run_by"),
           "closed": (x.get("run_by_status") or "").startswith("legally")} for x in here]
    return F, reg, at


def save_places_table(places):
    """One flat row per map dot, for the chat server's 'map_places' dataset."""
    rows = []
    for p in places:
        r, c, a = p.get("rtt") or {}, p.get("complaints") or {}, p.get("ae") or {}
        rows.append({"type": p["type"], "name": p["name"], "code": p.get("code") or p.get("trust_code") or "",
                     "kind": p.get("kind", "GP practice"), "operator": p.get("operator", ""), "address": p.get("address", ""),
                     "postcode": p["postcode"], "ward": p["town"], "council_area": p["area"], "lat": p["lat"], "lon": p["lon"],
                     "rtt_figures_are_trustwide": bool(p.get("trustwide")), "rtt_waiting": r.get("total"), "rtt_pct_within_18w": r.get("pct18"),
                     "rtt_median_weeks": r.get("median"), "rtt_over_52w": r.get("over52"),
                     "ae_pct_within_4h_trust": a.get("pct4h"), "ae_attendances_trust": a.get("attendances"),
                     "complaints_new": c.get("new"), "complaints_upheld": c.get("upheld"), "complaints_partly_upheld": c.get("partly"),
                     "complaints_not_upheld": c.get("not_upheld"), "complaints_scope": c.get("scope", "practice" if c else None)})
    (HERE / "places.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")


def update_provenance(places, rtt, comp, ae=None, estate=None, corridor=None):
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
        elif src["id"] == "estate" and estate:
            em = estate["_meta"]
            src.update(retrieved=em["fetched"], records=f"{sum(x['tier'] == 'NHS-run' for x in estate['sites']):,} NHS-run sites on the map; {sum(x['tier'] != 'NHS-run' for x in estate['sites']):,} independent records used only inside hospital cards",
                       raw=[{"file": "raw/estate_ods_records.json", "label": "ODS: search results in the 66 postcode districts with a listed role, before filtering to the three councils"},
                            {"file": "raw/estate_relationships.json", "label": "ODS: which body runs each site, and whether it still legally exists"},
                            {"file": "raw/estate_postcodes.json", "label": "postcodes.io: location and council for every postcode found"},
                            {"file": "raw/estate_outcodes.json", "label": "postcodes.io: the postcode districts searched and the councils each overlaps"}])
        elif src["id"] == "corridor" and corridor:
            cm = corridor["_meta"]
            src.update(period=cm["period"], processed=cm["processed"],
                       records=f"{sum(p['type'] == 'hospital' and p.get('corridor') is not None for p in places)} of {hosp} hospitals (trust-wide figures)")
        elif src["id"] == "ae" and ae:
            am = ae["_meta"]
            src.update(raw=am["raw"], period=am["period"], processed=am["processed"],
                       records=f"{sum(p['type'] == 'hospital' and p.get('ae') is not None for p in places)} of {hosp} hospitals (trust-wide figures)")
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
    rtt, comp, ae = load("rtt.json"), load("complaints.json"), load("ae.json")
    corridor = load("corridor.json")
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
                "rtt": rtt.get(code), "trustwide": code in TRUSTS, "ae": ae.get(code), "corridor": corridor.get(code), "trust_code": code, "site_code": site,
                "complaints": hospital_complaints(n, code)}
               for n, pc, k, op, note, code, site in HOSPITALS]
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
    estate = load("estate.json")
    for p in places:
        if p["type"] == "hospital":
            p["fields"], p["register"], p["at_address"] = hospital_fields(p, estate)
    prov = update_provenance(places, rtt, comp, ae, estate, corridor)
    save_places_table(places)
    html = (HERE / "template.html").read_text(encoding="utf-8")
    import lineage
    lin = lineage.build()
    estate_nhs = {**estate, "sites": [x for x in estate.get("sites", []) if x["tier"] == "NHS-run"]}
    html = (html.replace("__DATA__", json.dumps(places)).replace("__PROVENANCE__", json.dumps(prov))
            .replace("__ESTATE__", json.dumps(estate_nhs)).replace("__LINEAGE__", json.dumps(lin))
            .replace("__METRICS__", json.dumps(load_metrics())))
    (HERE / "index.html").write_text(html, encoding="utf-8")
    for area in sorted({p["area"] for p in places}):
        n = lambda t: sum(p["type"] == t and p["area"] == area for p in places)
        print(f"{area}: {n('gp')} GP practices, {n('hospital')} hospitals")
    import dossier
    dossier.main()
    import site_pages
    site_pages.main()


if __name__ == "__main__":
    main()
