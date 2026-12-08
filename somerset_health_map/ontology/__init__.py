"""Load and check the ontology: schema.json (types and allowed links) plus nodes/*.json."""
import json
import pathlib
import re

HERE = pathlib.Path(__file__).parent


def schema():
    return json.loads((HERE / "schema.json").read_text(encoding="utf-8"))


def nodes():
    out = []
    for f in sorted((HERE / "nodes").glob("*.json")):
        for n in json.loads(f.read_text(encoding="utf-8"))["nodes"]:
            out.append({**n, "_file": f.name})
    return out


def by_id():
    return {n["id"]: n for n in nodes()}


def problems(ns=None):
    """Every way the nodes break the schema, as plain sentences. Empty list = valid."""
    s = schema()
    ns = nodes() if ns is None else [{"_file": "test", **n} for n in ns]
    out, seen = [], {}
    idx = {}
    for n in ns:
        where = f"{n.get('id', '?')} ({n['_file']})"
        for k in s["node_fields"]["required"]:
            if not n.get(k):
                out.append(f"{where}: missing {k}")
        if n.get("id") in seen:
            out.append(f"{where}: duplicate id, also in {seen[n['id']]}")
        seen[n.get("id")] = n["_file"]
        idx[n.get("id")] = n
        t = s["types"].get(n.get("type"))
        if not t:
            out.append(f"{where}: unknown type {n.get('type')!r}")
            continue
        src = n.get("source") or {}
        for k in s["node_fields"]["source_required"]:
            if not src.get(k):
                out.append(f"{where}: source missing {k}")
        if src.get("url") and not re.match(r"^https://", src["url"]):
            out.append(f"{where}: source url must be https")
        for k, allowed in (("kind", "kinds"), ("status", "statuses"), ("reason", "reasons")):
            if allowed in t and n.get(k) not in t[allowed]:
                out.append(f"{where}: {k} {n.get(k)!r} not in {t[allowed]}")
    for n in ns:
        for l in n.get("links", []):
            rule = s["links"].get(l.get("rel"))
            where = f"{n['id']} -{l.get('rel')}-> {l.get('to')}"
            if not rule:
                out.append(f"{where}: unknown link")
                continue
            if n["type"] not in rule["from"]:
                out.append(f"{where}: a {n['type']} can't have this link")
            target = idx.get(l.get("to"))
            if not target:
                out.append(f"{where}: target doesn't exist")
            elif target["type"] not in rule["to"]:
                out.append(f"{where}: target is a {target['type']}, needs {rule['to']}")
        if n["type"] == "BoardClaim" and n.get("status") == "approved":
            ap = n.get("approval") or {}
            if ap.get("by") != "Alex" or not ap.get("on"):
                out.append(f"{n['id']}: approved claims need approval.by = Alex and a date; agents never approve")
    return out


def chain(metric_id):
    """The chain nodes for one metric, in order Rule → RecordingEvent → Dataset → Publication → Use."""
    s, ns = schema(), nodes()
    mine = [n for n in ns if metric_id in n.get("metrics", [])]
    return [[n for n in mine if n["type"] == t] for t in s["chain"]]
