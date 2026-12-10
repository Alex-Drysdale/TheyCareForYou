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
import site_shell

HERE = pathlib.Path(__file__).parent
SITE = HERE / "site"
TOKENS = HERE.parent / "docs" / "design" / "tokens.css"
DATA = HERE / "dossier_data"

STEP = {"id": "dossier", "label": "dossier.py", "does": "Render each metric dossier page from the ontology and the figures computed for it",
        "inputs": ["ontology/schema.json", "ontology/dossiers.json"], "outputs": ["site/dossiers/rtt_18w.html"]}

E = html.escape

CSS = site_shell.CSS  # shared Index CSS (review_page.py also uses dossier.CSS)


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
    refreshed = (data or {}).get("refreshed", "not yet")
    return site_shell.page(title, "".join(parts), "metrics", "../",
                           footer_note=f"Data: NHS England, Open Government Licence v3.0. Refreshed {E(refreshed)}.")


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
