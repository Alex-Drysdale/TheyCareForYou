"""Build lineage.json: the graph of where every piece of data comes from.

Nodes
  source  a website or API we fetch from (SOURCES below)
  raw     a file in raw/, kept as downloaded (or a verbatim extract)
  rule    a list or rule written by hand in a script (e.g. build.py:HOSPITALS) -- judgement, not data
  step    a script that reads inputs and writes outputs
  table   a processed file the map or chat reads (rtt.json, estate.json, ...)
  object  a kind of thing on the map (Hospital, ...)
Edges come from the STEP declarations at the top of each script (read here with ast, never executed) and from
DOWNLOADS (files fetched by hand). Each file node carries live stats: size, rows, modified time and a content hash,
so the graph changes whenever the data or the code changes.

Run: python lineage.py   (build.py also calls it)
"""
import ast
import csv
import datetime
import hashlib
import io
import json
import pathlib
import zipfile

HERE = pathlib.Path(__file__).parent
SCRIPTS = ["estate.py", "rtt.py", "rtt_dossier.py", "ae.py", "corridor.py", "diagnostics.py", "cancer.py", "community.py", "ed12h.py", "ambulance.py", "mhaccess.py", "lda.py", "complaints.py", "mh.py", "build.py", "chat_server.py"]

SOURCES = {
    "src:ods-api": {"label": "NHS organisation register (ODS)", "url": "https://directory.spineservices.nhs.uk/ORD/2-0-0/organisations",
                    "card": "estate"},
    "src:postcodes": {"label": "postcodes.io", "url": "https://api.postcodes.io/", "card": "postcodes"},
    "src:rtt": {"label": "NHS England RTT waiting times", "url": "https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-data-2026-27/", "card": "rtt"},
    "src:ae": {"label": "NHS England A&E attendances", "url": "https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/ae-attendances-and-emergency-admissions-2026-27/", "card": "ae"},
    "src:corridor": {"label": "NHS England corridor care (UEC SitRep)", "url": "https://www.england.nhs.uk/statistics/statistical-work-areas/corridor-care-urgent-and-emergency-care-daily-situation-reports/", "card": "corridor"},
    "src:diagnostics": {"label": "NHS England diagnostic waiting times (DM01)", "url": "https://www.england.nhs.uk/statistics/statistical-work-areas/diagnostics-waiting-times-and-activity/monthly-diagnostics-waiting-times-and-activity/monthly-diagnostics-data-2026-27/", "card": "diagnostics"},
    "src:cancer": {"label": "NHS England cancer waiting times", "url": "https://www.england.nhs.uk/statistics/statistical-work-areas/cancer-waiting-times/monthly-data-and-summaries/2026-27-monthly-cancer-waiting-times-statistics/", "card": "cancer"},
    "src:community": {"label": "NHS England community health services waiting lists", "url": "https://www.england.nhs.uk/statistics/statistical-work-areas/community-health-services-waiting-lists/", "card": "community"},
    "src:ed12h": {"label": "NHS England ECDS 12 hours in A&E", "url": "https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/ae-attendances-and-emergency-admissions-2026-27/", "card": "ed12h"},
    "src:ambulance": {"label": "NHS England ambulance quality indicators", "url": "https://www.england.nhs.uk/statistics/statistical-work-areas/ambulance-quality-indicators/", "card": "ambulance"},
    "src:mhaccess": {"label": "NHS England Digital MHSDS referral waits", "url": "https://digital.nhs.uk/data-and-information/publications/statistical/mental-health-services-monthly-statistics/performance-september-2026", "card": "mhaccess"},
    "src:lda": {"label": "NHS England Digital learning disability services (Assuring Transformation)", "url": "https://digital.nhs.uk/data-and-information/publications/statistical/learning-disability-services-statistics/at-september-2026-mhsds-august-2026", "card": "lda"},
    "src:complaints": {"label": "NHS written complaints (KO41a/b)", "url": "https://digital.nhs.uk/data-and-information/publications/statistical/data-on-written-complaints-in-the-nhs/2025-26", "card": "complaints"},
    "src:mhsds": {"label": "NHS mental health statistics (MHSDS)", "url": "https://digital.nhs.uk/data-and-information/publications/statistical/mental-health-services-monthly-statistics", "card": "mhsds"},
}

# files fetched by hand, not by a script
DOWNLOADS = [
    ("src:rtt", "raw/rtt_full_extract_sep26.zip"),
    ("src:rtt", "raw/rtt/downloads.json"),
    ("src:rtt", "raw/rtt/RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Sep26-XLS-140K-ojyW5x.xlsx"),
    ("src:ae", "raw/ae/ae_oct26.csv"),
    ("src:ae", "raw/ae/ae_sep26.csv"),
    ("src:corridor", "raw/corridor/Corridor-Care-Publication-2026.10-October-prov-v1-csv.csv"),
    ("src:corridor", "raw/corridor/Corridor-Care-Publication-2026.09-September-final-v1-csv.csv"),
    ("src:corridor", "raw/corridor/Corridor-Care-Publication-2026.10-October-prov-v1.xlsx"),
    ("src:diagnostics", "raw/diagnostics/DM01-SEPTEMBER-2026-full-extract_BT5O0T.zip"),
    ("src:cancer", "raw/cancer/September-2026-Monthly-Combined-CSV-Provisional.csv"),
    ("src:community", "raw/community/Community-health-services-waiting-lists-2026-27-September.xlsx"),
    ("src:ed12h", "raw/ed12h/ECDS_Performance_Provisional_Oct_2026-11-05_053934_97BJA4.xlsx"),
    ("src:ambulance", "raw/ambulance/AmbSYS-to-Oct-2026-b34sa.csv"),
    ("src:mhaccess", "raw/mhaccess/MHSDS Data_4WW_SepPerf_2026.zip"),
    ("src:lda", "raw/lda/LD_AT_DataTables_Sep2026.xlsx"),
    ("src:complaints", "raw/complaints/Data on Written Complaints in the NHS 2025-26 CSV.zip"),
    ("src:mhsds", "raw/mh/mhsds_sep26_performance.zip"),
    ("src:mhsds", "raw/mh/mhsds-combined-metadata-11112026.xlsx"),
]


def module_assignments(path):
    """Top-level NAME = <expr> nodes of a script, without running it."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            out[node.targets[0].id] = node
    return out


def steps():
    found = []
    for name in SCRIPTS:
        p = HERE / name
        if not p.exists():
            continue
        for var, node in module_assignments(p).items():
            if var == "STEP" or var.endswith("_STEP"):
                found.append({**ast.literal_eval(node.value), "script": name, "line": node.lineno})
    return found


def rule_node(ref):
    script, var = ref.split(":")
    node = module_assignments(HERE / script).get(var)
    info = {"id": "rule:" + ref, "type": "rule", "label": ref, "script": script, "variable": var}
    if node is None:
        return {**info, "missing": True}
    info["line"] = node.lineno
    try:
        val = ast.literal_eval(node.value)
        info["entries"] = len(val) if hasattr(val, "__len__") else None
        info["preview"] = json.dumps(val if not isinstance(val, set) else sorted(val), ensure_ascii=False, default=list)[:600]
    except ValueError:
        info["preview"] = ast.unparse(node.value)[:600]
    return info


TEXT_SUFFIXES = {".csv", ".json", ".py", ".md", ".txt", ".html", ".css", ".js"}


def file_stats(rel):
    p = HERE / rel
    if not p.exists():
        return {"exists": False}
    b = p.read_bytes()
    # Text files are hashed with line endings normalised: git on Windows may check the same content out as CRLF or LF.
    hb = b.replace(b"\r\n", b"\n") if p.suffix.lower() in TEXT_SUFFIXES else b
    st = {"exists": True, "bytes": len(b), "modified": datetime.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds"),
          "sha256": hashlib.sha256(hb).hexdigest()[:12]}
    try:
        if rel.endswith(".csv"):
            text = b.decode("utf-8-sig", errors="replace")
            st["rows"] = max(0, sum(1 for _ in csv.reader(io.StringIO(text))) - 1)
            st["columns"] = len(next(csv.reader(io.StringIO(text)), []))
        elif rel.endswith(".json"):
            d = json.loads(b)
            for k in ("records", "sites", "results"):
                if isinstance(d, dict) and k in d:
                    d = d[k]
                    break
            st["rows"] = len(d) if isinstance(d, (list, dict)) else None
        elif rel.endswith(".zip"):
            st["contains"] = [{"name": i.filename, "bytes": i.file_size} for i in zipfile.ZipFile(p).infolist() if not i.is_dir()][:6]
    except Exception as e:  # stats are best effort; never block a build
        st["error"] = str(e)[:200]
    return st


def file_type(rel):
    return "raw" if rel.startswith("raw/") else "table"


def build():
    nodes, edges = {}, []

    def add(n):
        nodes.setdefault(n["id"], n)

    def ref(x):
        if x.startswith(("src:", "obj:", "view:")):
            return x
        if ":" in x and x.split(":")[0].endswith(".py"):
            add(rule_node(x))
            return "rule:" + x
        add({"id": "file:" + x, "type": file_type(x), "label": x.split("/")[-1], "path": x, **file_stats(x)})
        return "file:" + x

    for sid, s in SOURCES.items():
        add({"id": sid, "type": "source", **s})
    for src, f in DOWNLOADS:
        edges.append({"from": src, "to": ref(f), "how": "downloaded by hand"})
    for st in steps():
        sid = "step:" + st["id"]
        add({"id": sid, "type": "step", "label": st["label"], "does": st.get("does", ""), "script": st["script"], "line": st["line"]})
        for i in st.get("inputs", []):
            edges.append({"from": ref(i), "to": sid, "how": "read"})
        for r in st.get("rules", []):
            edges.append({"from": ref(r), "to": sid, "how": "rule"})
        for o in st.get("outputs", []):
            rid = ref(o)
            if o.startswith("obj:"):
                add({"id": o, "type": "object", "label": o[4:]})
            if o.startswith("view:"):
                add({"id": o, "type": "view", "label": o[5:]})
            edges.append({"from": sid, "to": rid, "how": "wrote"})
    missing = [e for e in edges if e["from"] not in nodes or e["to"] not in nodes]
    out = {"generated": datetime.datetime.now().isoformat(timespec="seconds"), "nodes": list(nodes.values()), "edges": edges,
           "problems": [f"edge {e['from']} -> {e['to']} has a missing end" for e in missing]
                       + [f"{n['id']}: file not found" for n in nodes.values() if n.get("exists") is False]
                       + [f"{n['id']}: rule not found in script" for n in nodes.values() if n.get("missing")]}
    (HERE / "lineage.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = build()
    print(f"{len(o['nodes'])} nodes, {len(o['edges'])} edges; problems: {o['problems'] or 'none'}")
