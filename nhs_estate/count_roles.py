"""Count active ODS organisations for every role. Writes raw/ods_role_counts.json."""
import json, urllib.request, concurrent.futures, datetime, pathlib
HERE = pathlib.Path(__file__).parent
BASE = "https://directory.spineservices.nhs.uk/ORD/2-0-0/organisations"
roles = json.load(open(HERE / "raw/ods_roles.json"))["Roles"]
def count(r):
    p = "PrimaryRoleId" if r.get("primaryRole") == "true" else "NonPrimaryRoleId"
    req = urllib.request.Request(f"{BASE}?{p}={r['id']}&Status=Active&Limit=1", method="HEAD",
                                 headers={"User-Agent": "ods-role-count", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return {"id": r["id"], "name": r["displayName"], "primary": p == "PrimaryRoleId",
                "active": int(resp.headers.get("X-Total-Count", 0))}
with concurrent.futures.ThreadPoolExecutor(8) as ex:
    out = list(ex.map(count, roles))
out.sort(key=lambda x: -x["active"])
json.dump({"fetched": datetime.datetime.now().isoformat(timespec="seconds"), "source": BASE, "roles": out},
          open(HERE / "raw/ods_role_counts.json", "w"), indent=1)
for o in out:
    print(f"{o['active']:>7}  {o['id']:<6} {'P' if o['primary'] else ' '} {o['name']}")
