"""Scorecard: how a hospital (or the bodies serving its area) does on the IPR 'Access to services' metrics.

Deterministic: the comparison with England is computed here, never judged by the AI.
A figure is only ever taken for the organisation that is actually measured:
  - provider metrics use the hospital's own provider code (independents) or its trust (trust-wide);
  - ambulance / mental health / community / ICB metrics use the body that serves the hospital's council area,
    and are labelled as such: they are not the hospital's performance.
If the organisation is not in the data, the metric says "not reported"; it never borrows another organisation's figure.
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent
TRUSTS = {"RH5", "RD1", "RA7"}  # NHS trusts with several sites: their figures are trust-wide on a site

# which body serves each council area for area-level metrics (hand-written; codes verified in each dataset)
AREA_ORGS = {
    "Somerset": {"ambulance": "RYF", "mh": "RH5", "community": "RH5", "icb": "QSL"},
    "Bath and North East Somerset": {"ambulance": "RYF", "mh": "RVN", "community": None, "icb": "QOX"},
    "North Somerset": {"ambulance": "RYF", "mh": "RVN", "community": "NLX", "icb": "QUY"},
}
# where no body can be named, the reason (checked in the data)
AREA_NOTES = {
    ("Bath and North East Somerset", "community"): "BaNES community services are run by HCRG Care Group, which files one national return for all its contracts (NDA); there is no BaNES figure",
}
LEVEL_WORDS = {"ambulance": "ambulance service for the area", "mh": "mental health trust for the area",
               "community": "community services provider for the area", "icb": "integrated care board for the area"}


def _load(name):
    p = HERE / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def registry():
    return json.loads((HERE / "metrics" / "registry.json").read_text(encoding="utf-8"))


def hospitals():
    return [p for p in _load("places.json") or [] if p.get("type") == "hospital"]


BINS_18 = [f"Gt {i:02d} To {i + 1:02d} Weeks SUM 1" for i in range(18)]
BINS_ALL = BINS_18 + [f"Gt {i} To {i + 1} Weeks SUM 1" for i in range(18, 104)] + ["Gt 104 Weeks SUM 1"]


def org_figure(metric, org):
    """(found_family, figure dict or None) for one metric and one organisation code."""
    fam, mid = metric["family"], metric["id"]
    if fam == "rtt":
        d = _load("rtt.json")
        if d is None:
            return False, None
        r = d.get(org)
        if not r:
            return True, None
        raw = {"file": "raw/rtt_rows.csv", "format": "csv",
               "find": {"Provider Org Code": org, "RTT Part Type": "Part_2", "Treatment Function Code": "C_999"},
               "exclude": {"Commissioner Org Code": "NONC"}}  # as NHS England's provider summaries do
        if mid == "rtt_18w":
            return True, {"name": r["name"], "value": r["pct18"], "period": r["period"], "raw": {**raw, "columns": BINS_ALL},
                          "check": {"type": "ratio_pct", "num": BINS_18, "den": BINS_ALL, "dp": 1, "expect": r["pct18"]}}
        pct = round(100 * r["over52"] / r["total"], 2) if r["total"] else None
        return True, {"name": r["name"], "value": pct, "period": r["period"], "num": r["over52"], "den": r["total"],
                      "raw": {**raw, "columns": BINS_ALL}, "check": {"type": "ratio_pct", "num": BINS_ALL[52:], "den": BINS_ALL, "dp": 2, "expect": pct}}
    if fam == "ae":
        d = _load("ae.json")
        if d is None:
            return False, None
        r = d.get(org)
        return True, (r and {"name": r["name"], "value": r["pct4h"], "period": r["period"],
                             "note": f"type 1 (major A&E) only: {r['pct4h_type1']}%"})
    if fam == "corridor":
        d = _load("corridor.json")
        if d is None:
            return False, None
        r = d.get(org)
        return True, (r and r["ed"]["avg"] is not None and {"name": r["name"], "value": r["ed"]["avg"], "period": r["period"],
                                                           "note": f"submitted {r['ed']['days_submitted']} of {r['ed']['days']} days"}) or None
    d = _load(f"{fam}.json")  # files written by the dataset agents: {org: {metric_id: {value, period, ...}}}
    if d is None:
        return False, None
    r = d.get(org) or {}
    fig = r.get(mid)
    return True, (fig and {"name": r.get("name", org), **fig})


def compare(metric, value):
    if value is None or metric.get("not_comparable"):
        return None
    diff = value - metric["england"]
    if abs(diff) < 1e-9:
        return "same as England"
    better = diff > 0 if metric["better"] == "higher" else diff < 0
    return "better than England" if better else "worse than England"


def fmt(metric, v):
    if v is None:
        return None
    if metric["unit"] == "seconds" and v >= 60:
        return f"{int(v // 3600):02d}:{int(v % 3600 // 60):02d}:{int(v % 60):02d}"
    return f"{v}%" if metric["unit"] == "%" else f"{v:,}" if isinstance(v, int) else str(v)


def find_hospital(name):
    hs = hospitals()
    q = name.lower().strip()
    exact = [h for h in hs if h["name"].lower() == q]
    if exact:
        return exact[0], []
    hits = [h for h in hs if q in h["name"].lower() or all(w in h["name"].lower() for w in q.split())]
    return (hits[0], []) if len(hits) == 1 else (None, [h["name"] for h in hits] or [h["name"] for h in hs])


def scorecard(name):
    h, options = find_hospital(name)
    if not h:
        return {"error": f"No single hospital matches {name!r}", "options": options}
    reg = registry()
    code, area = h.get("code") or h.get("trust_code"), h.get("council_area") or h.get("area")
    rows = []
    for m in reg["metrics"]:
        lvl = m["level"]
        if lvl == "provider":
            org = code
            whose = "trust-wide (whole trust, all its sites)" if code in TRUSTS else "this provider's own figure"
        else:
            org = (AREA_ORGS.get(area) or {}).get(lvl)
            whose = f"{LEVEL_WORDS[lvl]}, not this hospital's own performance"
        row = {"metric": m["id"], "area": m["area"], "name": m["name"], "measured_at": m["measured_at"], "england": m["england"],
               "england_display": m.get("england_display") or fmt(m, m["england"]), "england_period": m["period"],
               "better": m["better"], "page": m["page"]}
        if lvl != "provider" and not org:
            row.update(status="not reported" if (area, lvl) in AREA_NOTES else "not mapped",
                       explain=AREA_NOTES.get((area, lvl)) or f"No {LEVEL_WORDS[lvl]} recorded for {area} yet")
        else:
            loaded, fig = org_figure(m, org)
            if not loaded:
                row.update(status="data not loaded yet", org=org)
            elif not fig or fig.get("value") is None:
                row.update(status="not reported", org=org,
                           explain=f"{org} has no figure in the published data for this metric (measured at {m['measured_at']})")
            else:
                row.update(status="reported", org=org, org_name=fig.get("name"), whose=whose, value=fig["value"],
                           display=fmt(m, fig["value"]), period=fig.get("period"), vs_england=compare(m, fig["value"]),
                           note=fig.get("note") or m.get("not_comparable"), raw=fig.get("raw"), check=fig.get("check"))
                if row["vs_england"] and fig.get("period") and fig["period"] != m["period"]:
                    row["note"] = ((row.get("note") or "") + f" Periods differ: this figure is {fig['period']}, England is {m['period']}.").strip()
        rows.append(row)
    return {"hospital": h["name"], "kind": h.get("kind"), "operator": h.get("operator"), "provider_code": code, "council_area": area,
            "source": reg["ipr"], "metrics": rows,
            "summary": {s: [r["metric"] for r in rows if r.get("vs_england") == s] for s in ("worse than England", "better than England")}
            | {"not reported or not loaded": [r["metric"] for r in rows if r["status"] != "reported"]}}


def metric_page(metric_id, sections=None):
    p = HERE / "metrics" / f"{metric_id}.json"
    if not p.exists():
        return {"error": f"No researched page for {metric_id!r} yet",
                "available": sorted(f.stem for f in (HERE / "metrics").glob("*.json") if f.stem != "registry" and not f.stem.startswith("research_"))}
    m = json.loads(p.read_text(encoding="utf-8"))
    keep = sections or ["what", "counts", "recorded", "differs", "improve", "gaming"]
    src = {s["id"]: s for s in m["sources"]}
    out = {"id": m["id"], "title": m["title"], "one_line": m["one_line"]}
    for k in keep:
        out[k] = [{kk: vv for kk, vv in it.items() if kk != "evidence"} for it in m.get(k) or []]
    used = {s for k in keep for it in out[k] for s in it.get("src", [])}
    out["sources"] = [{"id": i, "label": src[i]["label"], "url": src[i]["url"]} for i in sorted(used) if i in src]
    return out


if __name__ == "__main__":
    import sys
    print(json.dumps(scorecard(" ".join(sys.argv[1:]) or "Sulis"), indent=1)[:4000])
