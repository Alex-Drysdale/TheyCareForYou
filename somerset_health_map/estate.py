"""NHS-run organisations and sites on the NHS organisation register (ODS) inside the map's three council areas,
plus the independent healthcare records that share a hospital's address (shown only inside that hospital's card).

Method
  1. raw/estate_outcodes.json: postcode districts that overlap the three councils (postcodes.io /outcodes).
  2. ODS ORD API: every active organisation with a postcode in each district, plus searches by the non-primary roles
     community diagnostic centre and elective surgical hub (search results only carry the primary role).
  3. postcodes.io: locate each postcode (saved to raw/estate_postcodes.json); keep only the three councils.
  4. categorise(): role -> category (CATEGORIES). Records with no listed role are dropped.

Run: python estate.py
"""
import concurrent.futures as cf
import datetime
import json
import pathlib
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).parent
ODS = "https://directory.spineservices.nhs.uk/ORD/2-0-0/organisations"
UA = {"User-Agent": "curl/8.0", "Accept": "application/json"}
COUNCILS = {"Somerset", "Bath and North East Somerset", "North Somerset"}

# role id -> (tier, category); the first role in this order that an organisation holds decides its category
CATEGORIES = [
    ("RO197", "NHS-run", "NHS trust (headquarters)"),
    ("RO317", "NHS-run", "Community diagnostic centre"),
    ("RO320", "NHS-run", "Elective surgical hub"),
    ("RO198", "NHS-run", "NHS trust site"),
    ("RO261", "NHS-run", "ICB / NHS strategic body"),
    ("RO176", "Independent", "Independent healthcare site"),
    ("RO172", "Independent", "Independent healthcare provider"),
    ("RO29", "Independent", "Treatment centre"),
]
NON_PRIMARY = ["RO317", "RO320", "RO29"]

# for the lineage graph (lineage.py reads this without running the script)
STEP = {"id": "estate", "label": "estate.py", "does": "Search the register by postcode district, locate, keep the three councils, categorise",
        "inputs": ["src:ods-api", "src:postcodes", "raw/estate_outcodes.json"], "rules": ["estate.py:CATEGORIES", "estate.py:COUNCILS"],
        "outputs": ["raw/estate_ods_records.json", "raw/estate_relationships.json", "raw/estate_postcodes.json", "estate.json"]}
OUTCODE_STEP = {"id": "outcodes", "label": "estate.py --outcodes", "does": "Find the postcode districts that overlap the three councils",
                "inputs": ["src:postcodes"], "rules": ["estate.py:COUNCILS", "estate.py:OUTCODE_CANDIDATES"], "outputs": ["raw/estate_outcodes.json"]}
OUTCODE_CANDIDATES = ([f"TA{i}" for i in range(1, 25)] + [f"BA{i}" for i in range(1, 23)] + [f"BS{i}" for i in range(1, 50)]
                      + ["DT9", "DT10", "EX13", "EX14", "EX15", "EX16", "SP8", "GL12"])


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.load(r)


def search(params):
    out, offset = [], 0
    while True:
        q = urllib.parse.urlencode({**params, "Status": "Active", "Limit": 1000, **({"Offset": offset} if offset else {})})  # 0-based, but 0 is rejected
        orgs = get(f"{ODS}?{q}").get("Organisations", [])
        out += orgs
        if len(orgs) < 1000:
            return out
        offset += 1000


def categorise(roles):
    """(tier, category) for a set of role ids, or None if none of them is listed."""
    order = {rid: i for i, (rid, _, _) in enumerate(CATEGORIES)}
    hit = sorted((r for r in roles if r in order), key=order.get)
    return CATEGORIES[order[hit[0]]][1:] if hit else None


def legal_status(org):
    """ODS keeps merged bodies 'Active'; the Legal date's End is when the body ceased to exist."""
    end = next((d.get("End") for d in org.get("Date", []) if d.get("Type") == "Legal"), None)
    return f"legally closed {end}" if end else "active"


def find_outcodes():
    keep = {}
    for oc in OUTCODE_CANDIDATES:
        try:
            r = get(f"https://api.postcodes.io/outcodes/{oc}")["result"]
        except Exception:
            continue
        ds = set(r.get("admin_district") or [])
        if ds & COUNCILS:
            keep[oc] = sorted(ds)
    (HERE / "raw" / "estate_outcodes.json").write_text(json.dumps(keep, indent=1), encoding="utf-8")
    print(f"{len(keep)} postcode districts")


def main():
    outcodes = json.loads((HERE / "raw" / "estate_outcodes.json").read_text())
    jobs = [({"PostCode": oc}, None) for oc in outcodes] + [({"PostCode": oc, "NonPrimaryRoleId": r}, r) for oc in outcodes for r in NON_PRIMARY]
    with cf.ThreadPoolExecutor(6) as ex:
        results = list(ex.map(lambda j: (j[1], search(j[0])), jobs))
    orgs = {}
    for role, found in results:
        for o in found:
            rec = orgs.setdefault(o["OrgId"], {**o, "roles": {o["PrimaryRoleId"]}})
            if role:
                rec["roles"].add(role)
    kept = {k: o for k, o in orgs.items() if categorise(o["roles"])}
    print(f"{len(orgs):,} active register entries in {len(outcodes)} postcode districts; {len(kept):,} with a listed role")

    pcs, geo = sorted({o["PostCode"] for o in kept.values() if o.get("PostCode")}), {}
    for i in range(0, len(pcs), 100):
        req = urllib.request.Request("https://api.postcodes.io/postcodes", json.dumps({"postcodes": pcs[i:i + 100]}).encode(),
                                     {**UA, "Content-Type": "application/json"})
        for r in json.load(urllib.request.urlopen(req, timeout=60))["result"]:
            geo[r["query"]] = r["result"]

    sites = []
    for o in kept.values():
        g = geo.get(o.get("PostCode"))
        if not g or g.get("admin_district") not in COUNCILS:
            continue
        tier, cat = categorise(o["roles"])
        sites.append({"code": o["OrgId"], "name": o["Name"], "tier": tier, "category": cat,
                      "primary_role": o["PrimaryRoleDescription"], "roles": sorted(o["roles"]),
                      "postcode": o["PostCode"], "council_area": g["admin_district"], "ward": g.get("admin_ward") or "",
                      "lat": g["latitude"], "lon": g["longitude"], "last_changed": o.get("LastChangeDate")})
    sites.sort(key=lambda s: (s["tier"], s["category"], s["name"]))

    need = [s for s in sites if s["primary_role"] in ("NHS TRUST SITE", "INDEPENDENT SECTOR H/C PROVIDER SITE")]

    def parent(s):
        try:
            rels = get(f"{ODS}/{s['code']}?_format=json")["Organisation"].get("Rels", {}).get("Rel", [])
        except Exception:
            return None
        return next((r["Target"]["OrgId"]["extension"] for r in rels if r["id"] == "RE6" and r.get("Status") == "Active"), None)
    with cf.ThreadPoolExecutor(6) as ex:
        parents = list(ex.map(parent, need))

    def info(code):
        try:
            o = get(f"{ODS}/{code}?_format=json")["Organisation"]
            return o["Name"], legal_status(o)
        except Exception:
            return code, None
    codes = sorted({p for p in parents if p})
    with cf.ThreadPoolExecutor(6) as ex:
        infos = dict(zip(codes, ex.map(info, codes)))
    for s, p in zip(need, parents):
        s["run_by_code"] = p
        s["run_by"], s["run_by_status"] = infos.get(p, (None, None)) if p else (None, None)

    now = datetime.datetime.now().isoformat(timespec="seconds")
    (HERE / "raw" / "estate_ods_records.json").write_text(json.dumps(
        {"fetched": now, "note": "ODS search results for records holding a role in CATEGORIES; 'roles' is added (primary role plus roles searched for)",
         "records": [{**o, "roles": sorted(o["roles"])} for o in kept.values()]}, indent=1), encoding="utf-8")
    (HERE / "raw" / "estate_relationships.json").write_text(json.dumps(
        {"fetched": now, "note": "From each site's own ODS record: the active RE6 ('operated by') relationship target, and that body's legal status",
         "sites": {s["code"]: {"RE6_target": s["run_by_code"], "target_name": s["run_by"], "target_legal_status": s["run_by_status"]} for s in need}},
        indent=1), encoding="utf-8")
    (HERE / "raw" / "estate_postcodes.json").write_text(json.dumps({"fetched": now, "results": geo}, indent=1), encoding="utf-8")
    counts = {}
    for s in sites:
        counts.setdefault(s["tier"], {}).setdefault(s["category"], 0)
        counts[s["tier"]][s["category"]] += 1
    (HERE / "estate.json").write_text(json.dumps({"_meta": {"fetched": now, "councils": sorted(COUNCILS), "counts": counts},
                                                  "sites": sites}, indent=1, ensure_ascii=False), encoding="utf-8")
    for t, cats in counts.items():
        print(f"{t}: " + ", ".join(f"{c} {n}" for c, n in sorted(cats.items(), key=lambda x: -x[1])))
    print("Sites whose parent body has legally closed:", sum(1 for s in need if (s.get("run_by_status") or "").startswith("legally")))


if __name__ == "__main__":
    import sys
    find_outcodes() if "--outcodes" in sys.argv else main()
