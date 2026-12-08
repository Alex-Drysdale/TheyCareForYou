"""Render metric dossier pages (static HTML, "Index" design system) from the ontology.

Inputs: ontology/schema.json, ontology/nodes/*.json, ontology/dossiers.json, and, if present,
dossier_data/<id>_figures.json (figures computed from raw rows by a metric script, e.g. rtt_dossier.py)
and dossier_data/<id>_text.json (hand-written: what open data can't tell you, extra sources).
Output: site/dossiers/<id>.html, site/dossiers/<id>.csv, site/assets/tokens.css (copied unchanged).
Every figure on a page is marked data-figure and links to its row in the page's Sources table.
Run: python dossier.py
"""
import csv
import html
import io
import json
import pathlib
import shutil

import ontology

HERE = pathlib.Path(__file__).parent
SITE = HERE / "site"
TOKENS = HERE.parent / "docs" / "design" / "tokens.css"
DATA = HERE / "dossier_data"

STEP = {"id": "dossier", "label": "dossier.py", "does": "Render each metric dossier page from the ontology and the figures computed for it",
        "inputs": ["ontology/schema.json", "ontology/dossiers.json"], "outputs": ["site/dossiers/rtt_18w.html"]}

E = html.escape

CSS = """
*{box-sizing:border-box;min-width:0}
html{background:var(--paper)}
body{margin:0;background:var(--paper);color:var(--ink);font:var(--w-regular) var(--t-body)/var(--leading) var(--font);font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}
a{color:inherit;text-underline-offset:3px;text-decoration-thickness:1px}
a:focus-visible,button:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.band a:focus-visible,.foot a:focus-visible,.cant a:focus-visible{outline-color:var(--on-ink)}
.wrap{max-width:var(--page-max);margin:0 auto;padding:var(--s8) var(--s6) var(--s12)}
header{display:flex;justify-content:space-between;align-items:center;gap:var(--s4);flex-wrap:wrap;margin-bottom:var(--s6)}
.brand{font-size:var(--t-body);font-weight:var(--w-medium);letter-spacing:-.01em;margin:0;text-decoration:none}
.nav{display:flex;gap:var(--s1);font-size:var(--t-small);flex-wrap:wrap}
.nav a{padding:6px 10px;text-decoration:none}
.nav a[aria-current]{background:var(--ink);color:var(--on-ink)}
.band{background:var(--ink);color:var(--on-ink);padding:28px var(--s6);display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:var(--s6);align-items:end}
.band .lab{font-size:13px;color:var(--on-ink-muted);margin:0 0 10px}
.band h1{font-weight:var(--w-medium);font-size:var(--t-title);line-height:1.1;letter-spacing:var(--tight);margin:0;text-wrap:balance}
.band .fig{font-size:var(--t-hero);line-height:.9;letter-spacing:-.03em;text-align:right}
.band .sub{font-size:13px;color:var(--on-ink-muted);text-align:right}
.band a,.cant a{color:var(--on-ink)}
.cols{display:grid;grid-template-columns:repeat(var(--n,3),minmax(0,1fr));border:var(--rule);border-top:0}
.cols>div{padding:var(--s4) var(--s5)}
.cols>div+div{border-left:var(--rule)}
.lab{font-size:var(--t-label);color:var(--ink-muted);margin:0 0 6px}
.val{font-size:var(--t-value);letter-spacing:var(--tight)}
.tag{display:inline-block;font-size:var(--t-label);padding:2px var(--s2);border:var(--rule)}
.tag.solid{background:var(--ink);color:var(--on-ink)}
h2{font-size:var(--t-small);font-weight:var(--w-medium);margin:var(--s12) 0 var(--s2)}
p.note{color:var(--ink-muted);font-size:var(--t-small);margin:var(--s2) 0}
.scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:var(--t-small)}
caption{text-align:left;font-size:var(--t-label);color:var(--ink-muted);padding-bottom:var(--s2)}
th{text-align:left;font-weight:var(--w-medium);font-size:var(--t-label);color:var(--ink-muted);border-bottom:var(--rule);padding:var(--s2) var(--s3) var(--s2) 0}
td{border-bottom:var(--rule-soft);padding:var(--s3) var(--s3) var(--s3) 0;vertical-align:top}
td.num,th.num{text-align:right;white-space:nowrap}
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:var(--s8)}
.strip{position:relative;height:26px;margin:10px 0 var(--s1)}
.strip .base{position:absolute;left:0;right:0;top:12px;height:2px;background:var(--hair)}
.strip .range{position:absolute;top:8px;height:10px;background:var(--ink)}
.strip .now{position:absolute;top:3px;width:3px;height:20px;background:var(--ink);outline:2px solid var(--paper)}
.strip .eng{position:absolute;top:0;height:26px;border-left:1px dashed var(--ink)}
.cant{background:var(--ink);color:var(--on-ink);padding:var(--s4) var(--s5);margin-top:var(--s12)}
.cant .lab{color:var(--on-ink-muted)}
.cant ul{margin:0;padding-left:var(--s5)}.cant li{margin:var(--s2) 0}
.btn{display:inline-block;border:var(--rule);background:transparent;color:var(--ink);padding:10px var(--s4);font:inherit;font-size:var(--t-small);cursor:pointer;text-decoration:none;transition:transform 160ms var(--ease-out),background-color 150ms ease,color 150ms ease}
.btn:active{transform:scale(.97)}
@media (hover:hover){.btn:hover{background:var(--ink);color:var(--on-ink)}}
.foot{background:var(--ink);color:var(--on-ink);padding:var(--s6);display:flex;justify-content:space-between;gap:var(--s4);flex-wrap:wrap;font-size:var(--t-small)}
.foot a{color:var(--on-ink)}
.src{word-break:break-word}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
@media (max-width:720px){
  .band,.two{grid-template-columns:1fr}
  .band .fig,.band .sub{text-align:left}
  .cols{grid-template-columns:1fr}.cols>div+div{border-left:0;border-top:var(--rule)}
  .scroll table{min-width:560px}
}
"""


def fig(value, src_id, cls="val"):
    """A figure element: always data-figure with a data-source pointing at its Sources row."""
    return f'<div class="{cls}" data-figure data-source="#src-{E(src_id)}">{E(value)}</div>'


def src_link(src_id):
    return f'<a href="#src-{E(src_id)}">(source)</a>'


def chain_table(metric_id):
    s = ontology.schema()
    steps = ontology.chain(metric_id)
    rows = []
    n = 0
    for t, nodes in zip(s["chain"], steps):
        for node in nodes:
            n += 1
            tag = ' <span class="tag solid">gap</span>' if node.get("story_changes") else ""
            src = node["source"]
            rows.append(f'<tr><td>{n}</td><td>{E(s["chain_labels"][t])}{tag}</td><td>{E(node.get("what", node["label"]))}</td>'
                        f'<td class="src"><a href="{E(src["url"])}">{E(src["title"])}</a>{(" · " + E(src["section"])) if src.get("section") else ""}</td></tr>')
    if not rows:
        return '<p class="note">Not built yet: the chain for this metric has no ontology entries.</p>'
    return ('<div class="scroll"><table><caption>Every step links to the document it comes from</caption>'
            '<thead><tr><th style="width:40px">#</th><th>Step</th><th>What happens</th><th>Source</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def strip(org, d, eng):
    hist = [h["value"] for h in d["history"]]
    lo, hi, now = min(hist), max(hist), d["latest"]["value"]
    pts = hist + [now] + ([eng["value"]] if eng else [])
    a, b = min(pts), max(pts)
    pad = (b - a) * 0.15 or 1
    a, b = a - pad, b + pad
    pos = lambda v: round(100 * (v - a) / (b - a), 1)
    inside = lo <= now <= hi
    unit = d.get("unit", "")
    words = "Inside" if inside else ("Above" if now > hi else "Below")
    eng_html = f'<div class="eng" style="left:{pos(eng["value"])}%"></div>' if eng else ""
    key = f'Bar: range of the previous 12 months, {lo}{unit} to {hi}{unit} · tick: {d["latest"]["period"]}, {d["latest"]["display"]}'
    if eng:
        key += f' · dashed: England, {eng["display"]}'
    return (f'<section><p class="lab">{E(org["label"])}</p>'
            f'<p style="margin:0">{words} its range for the previous 12 months.</p>'
            f'<div class="strip" aria-hidden="true"><div class="base"></div>'
            f'<div class="range" style="left:{pos(lo)}%;width:{max(pos(hi) - pos(lo), 0.5)}%"></div>{eng_html}'
            f'<div class="now" style="left:{pos(now)}%"></div></div>'
            f'<p class="lab" style="margin:0">{E(key)}</p></section>')


def history_table(orgs, data):
    periods = [h["period"] for h in data["orgs"][orgs[0]["code"]]["history"]] + [data["orgs"][orgs[0]["code"]]["latest"]["period"]]
    head = "".join(f'<th class="num">{E(o["label"])}</th>' for o in orgs)
    rows = []
    for i, p in enumerate(periods):
        cells = ""
        for o in orgs:
            d = data["orgs"][o["code"]]
            h = (d["history"] + [d["latest"]])[i]
            cells += f'<td class="num"><span data-figure data-source="#src-{E(h["src"])}">{E(h["display"])}</span></td>'
        rows.append(f"<tr><td>{E(p)}</td>{cells}</tr>")
    return ('<div class="scroll"><table><caption>Recomputed from NHS England\'s monthly provider files</caption>'
            f'<thead><tr><th>Month</th>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def cell(c):
    if isinstance(c, dict):
        return f'<td class="num"><span data-figure data-source="#src-{E(c["src"])}">{E(c["display"])}</span></td>'
    return f"<td>{E(c)}</td>"


def table_html(t):
    head = "".join(f'<th{" class=num" if i else ""}>{E(c)}</th>' for i, c in enumerate(t["columns"]))
    body = "".join("<tr>" + "".join(cell(c) for c in r) + "</tr>" for r in t["rows"])
    intro = "".join(f'<p class="note">{E(x)}</p>' for x in t.get("intro", []))
    return (f'<h2>{E(t["title"])}</h2>{intro}<div class="scroll"><table><caption>{E(t["caption"])}</caption>'
            f'<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')


def render(dossier, data=None):
    idx = ontology.by_id()
    metric = idx[dossier["metric"]]
    orgs = [idx[o] for o in dossier["orgs"]]
    title = dossier["title"]
    parts = []
    if data:
        k = data["key"]
        parts.append(f'<section class="band"><div><p class="lab">Dossier {E(dossier["number"])} · {E(title)} · {E(k["period"])}</p>'
                     f'<h1>{E(data["headline"])}</h1></div>'
                     f'<div>{fig(k["display"], k["src"], "fig")}<div class="sub">{E(k["label"])} · {src_link(k["src"])}</div></div></section>')
        cols = "".join(f'<div><p class="lab">{E(c["label"])}</p>{fig(c["display"], c["src"])}</div>' for c in data["columns"])
        parts.append(f'<div class="cols" style="--n:{len(data["columns"])}">{cols}</div>')
    else:
        parts.append(f'<section class="band"><div><p class="lab">Dossier {E(dossier["number"])} · {E(title)}</p>'
                     f'<h1>{E(title)}</h1></div><div><div class="sub">Figures not built yet</div></div></section>')
    parts.append("<h2>How the number is made</h2>" + chain_table(dossier["id"]))
    if data and data.get("extra_sections"):
        for sec in data["extra_sections"]:
            parts.append(f'<h2>{E(sec["title"])}</h2>' + "".join(f'<p class="note">{E(p)}</p>' for p in sec.get("intro", [])) + sec["html"])
    parts.append("<h2>This month</h2>")
    if data:
        eng = data.get("england")
        parts.append('<div class="two">' + "".join(strip(o, data["orgs"][o["code"]], eng) for o in orgs) + "</div>")
        parts.append(history_table(orgs, data))
        for t in data.get("tables", []):
            parts.append(table_html(t))
    else:
        parts.append('<p class="note">Not built yet.</p>')
    cant = (data or {}).get("cant") or []
    items = "".join(f'<li>{E(c["question"])} <span style="color:var(--on-ink-muted)">Held by: {E(c["holder"])}.</span></li>' for c in cant)
    parts.append(f'<section class="cant"><p class="lab">What open data can\'t tell you</p>'
                 f'{f"<ul>{items}</ul>" if items else "<p style=margin:0>Not built yet.</p>"}</section>')
    if data:
        parts.append(f'<p style="margin-top:var(--s6)"><a class="btn" href="{E(dossier["id"])}.csv" download>Download CSV</a></p>')
        rows = "".join(f'<tr id="src-{E(s["id"])}"><td>{E(s["what"])}</td><td class="src"><a href="{E(s["url"])}">{E(s["file"])}</a></td>'
                       f'<td class="src">{E(s["how"])}</td></tr>' for s in data["sources"])
        parts.append('<h2>Sources</h2><div class="scroll"><table><caption>Every figure on this page links to a row here</caption>'
                     f'<thead><tr><th>Figure</th><th>File</th><th>How it was worked out</th></tr></thead><tbody>{rows}</tbody></table></div>')
    nav = "".join(f'<a href="{E(d["id"])}.html"{" aria-current=\"page\"" if d["id"] == dossier["id"] else ""}>{E(d["title"])}</a>'
                  for d in dossiers())
    refreshed = (data or {}).get("refreshed", "not yet")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)} · TheyCareForYou</title>
<link rel="stylesheet" href="../assets/tokens.css">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
  <header><p class="brand">TheyCareForYou</p><nav class="nav" aria-label="Dossiers">{nav}</nav></header>
  {"".join(parts)}
</div>
<footer class="foot"><span>Independent. Not part of the NHS.</span><span>Data: NHS England, Open Government Licence v3.0. Refreshed {E(refreshed)}. <a href="https://github.com/Alex-Drysdale/TheyCareForYou/issues">Corrections</a></span></footer>
</body>
</html>
"""


def dossiers():
    return json.loads((HERE / "ontology" / "dossiers.json").read_text(encoding="utf-8"))["dossiers"]


def load_data(dossier_id):
    """Computed figures (<id>_figures.json, written by the metric script) plus hand-written text (<id>_text.json)."""
    fig, txt = DATA / f"{dossier_id}_figures.json", DATA / f"{dossier_id}_text.json"
    if not fig.exists():
        return None
    data = json.loads(fig.read_text(encoding="utf-8"))
    if txt.exists():
        text = json.loads(txt.read_text(encoding="utf-8"))
        data["sources"] = data.get("sources", []) + text.pop("sources", [])
        data["tables"] = data.get("tables", []) + text.pop("tables", [])
        data.update(text)
    return data


def write_csv(path, data):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["organisation", "period", "measure", "value", "source_file", "source_url"])
    for row in data.get("csv_rows", []):
        w.writerow(row)
    path.write_text(buf.getvalue(), encoding="utf-8", newline="")


def main():
    (SITE / "assets").mkdir(parents=True, exist_ok=True)
    (SITE / "dossiers").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(TOKENS, SITE / "assets" / "tokens.css")
    for d in dossiers():
        data = load_data(d["id"])
        (SITE / "dossiers" / f"{d['id']}.html").write_text(render(d, data), encoding="utf-8")
        if data:
            write_csv(SITE / "dossiers" / f"{d['id']}.csv", data)
        print("dossier:", d["id"], "with figures" if data else "(empty)")


if __name__ == "__main__":
    main()
