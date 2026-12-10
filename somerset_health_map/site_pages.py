"""Build the platform pages around the dossiers: front page, Performance metrics, Reports, and each report page.

    python site_pages.py    (build.py runs it after dossier.py)

Report pages are made from the approved markdown in docs/reports/. The converter changes no words: it only turns
markdown into HTML, rewrites link targets to their place in site/, and drops the HTML comment at the top. Anything
it doesn't understand stops the build. Figures on the front page are counted in code from the claim files.
"""
import html
import json
import pathlib
import re

import dossier
import site_shell

HERE = pathlib.Path(__file__).parent
SITE = HERE / "site"
REPORTS = HERE.parent / "docs" / "reports"
E = html.escape
FIGURE = re.compile(r"^[+−-]?[\d,]+(\.\d+)?%?$")


# ---------- markdown (the subset the reports use) ----------
def site_link(url, depth_root):
    """Rewrite a report link (written relative to docs/reports/) to its target from a page in site/reports/."""
    if url.startswith(("https://", "http://")):
        return url
    if url.startswith("../../somerset_health_map/site/"):
        return depth_root + url[len("../../somerset_health_map/site/"):]
    if url.startswith("../../somerset_health_map/"):
        return f"{site_shell.REPO}/blob/main/somerset_health_map/" + url[len("../../somerset_health_map/"):]
    raise SystemExit(f"report link not understood: {url}")


def inline(text, root):
    out, pos = [], 0
    token = re.compile(r"\*\*(.+?)\*\*|\[([^\]]+)\]\(([^)\s]+)\)|\*([^*]+)\*")
    for m in token.finditer(text):
        out.append(E(text[pos:m.start()], quote=False))
        if m.group(1) is not None:
            out.append(f"<strong>{inline(m.group(1), root)}</strong>")
        elif m.group(2) is not None:
            label, url = m.group(2), site_link(m.group(3), root)
            fig = f' data-figure data-source="{E(url)}"' if FIGURE.match(label.strip()) else ""
            out.append(f'<a href="{E(url)}"{fig}>{inline(label, root)}</a>')
        else:
            out.append(f"<em>{inline(m.group(4), root)}</em>")
        pos = m.end()
    out.append(E(text[pos:], quote=False))
    return "".join(out)


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def md_to_html(md, root="../"):
    md = re.sub(r"^<!--.*?-->\s*", "", md, flags=re.S)
    lines = md.split("\n")
    out, i, title = [], 0, None
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("# "):
            title = line[2:].strip()
            i += 1
        elif line.startswith("## "):
            out.append(f"<h2>{inline(line[3:].strip(), root)}</h2>")
            i += 1
        elif line.startswith("> "):
            block = []
            while i < len(lines) and lines[i].startswith("> "):
                block.append(lines[i][2:])
                i += 1
            out.append(f"<blockquote><p>{inline(' '.join(block), root)}</p></blockquote>")
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(cells(lines[i]))
                i += 1
            if len(rows) < 2 or not all(re.fullmatch(r":?-{3,}:?", c) for c in rows[1]):
                raise SystemExit(f"table without a header separator near: {line}")
            head, body = rows[0], rows[2:]
            num = [all(FIGURE.match(re.sub(r"\*|\[|\]\([^)]*\)", "", r[k]).strip() or "x") for r in body) and k > 0
                   for k in range(len(head))]
            th = "".join(f'<th{" class=num" if num[k] else ""}>{inline(h, root)}</th>' for k, h in enumerate(head))
            trs = "".join("<tr>" + "".join(f'<td{" class=num" if num[k] else ""}>{inline(c, root)}</td>' for k, c in enumerate(r)) + "</tr>"
                          for r in body)
            out.append(f'<div class="scroll"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>')
        elif line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append(f"<li>{inline(lines[i][2:].strip(), root)}</li>")
                i += 1
            out.append(f"<ul>{''.join(items)}</ul>")
        elif re.match(r"^(#{3,}|\d+\.|```|<|\* |\+ )", line):
            raise SystemExit(f"markdown not handled by site_pages.md_to_html: {line[:60]}")
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#|> |\||- )", lines[i]):
                para.append(lines[i].strip())
                i += 1
            out.append(f"<p>{inline(' '.join(para), root)}</p>")
    if not title:
        raise SystemExit("report has no '# ' title")
    return title, "\n".join(out)


# ---------- data for the index pages ----------
def reports():
    out = []
    for f in sorted(REPORTS.glob("*.md"), reverse=True):
        if "DRAFT" in f.name:
            continue  # only approved reports are published
        md = f.read_text(encoding="utf-8")
        if "Approved by Alex" not in md:
            continue
        title, body = md_to_html(md)
        sub = re.search(r"^\*(.+)\*$", re.sub(r"^<!--.*?-->\s*", "", md, flags=re.S), re.M)
        out.append({"slug": f.stem, "title": title, "sub": sub.group(1) if sub else "", "body": body})
    return out


def claims_summary():
    """How many approved RTT board-paper claims equal the official figure (counted from the claim files)."""
    cs = [c for f in sorted((HERE / "board_claims").glob("*_rtt_18w.json"))
          for c in json.loads(f.read_text(encoding="utf-8"))["claims"] if c["status"] == "approved"]
    return {"approved": len(cs), "match": sum(c["value"] == c["official"]["value"] for c in cs)}


IN_PROGRESS = [("A&E: seen within 4 hours, and 12 hours from arrival", "In progress"),
               ("Cancer: treated within 62 days of urgent referral", "In progress")]


# ---------- pages ----------
def report_page(r):
    body = (f'<p class="lab"><a href="index.html">Reports</a></p><h1 style="font-weight:var(--w-medium);font-size:var(--t-title);'
            f'line-height:1.1;letter-spacing:var(--tight);margin:0 0 var(--s2)">{E(r["title"])}</h1>'
            f'<article class="prose">{r["body"]}</article>')  # the report's own subtitle line is in the body
    return site_shell.page(r["title"], body, "reports", "../")


def reports_index(rs):
    items = "".join(f'<li><span><a class="title" href="{E(r["slug"])}.html">{E(r["title"])}</a><br>'
                    f'<span class="note">{E(r["sub"])}</span></span></li>' for r in rs)
    body = ('<h1 class="lab" style="font-size:var(--t-small)">Reports</h1>'
            '<p class="prose">Each report sets what NHS trusts tell their boards beside the official statistic, and explains any gap. '
            'Reports are drafted with AI and approved by the editor; every figure links to its source.</p>'
            f'<ul class="list">{items}</ul>')
    return site_shell.page("Reports", body, "reports", "../")


def metrics_index():
    rows = []
    for d in dossier.dossiers():
        data = dossier.load_data(d["id"])
        k = data["key"] if data else None
        fig = (f'<span class="val" data-figure data-source="../dossiers/{E(d["id"])}.html#src-{E(k["src"])}">{E(k["display"])}</span>'
               f'<br><span class="note">{E(k["label"])}</span>') if k else '<span class="note">Figures not built yet</span>'
        rows.append(f'<li><span><span class="lab">Dossier {E(d["number"])}</span><br><a class="title" href="../dossiers/{E(d["id"])}.html">'
                    f'{E(d["title"])}</a></span><span style="text-align:right">{fig}</span></li>')
    rows += [f'<li><span><span class="lab">Coming next</span><br><span class="title">{E(t)}</span></span>'
             f'<span class="note">{E(s)}</span></li>' for t, s in IN_PROGRESS]
    body = ('<h1 class="lab" style="font-size:var(--t-small)">Performance metrics</h1>'
            '<p class="prose">One dossier per metric, for Somerset NHS Foundation Trust and Royal United Hospitals Bath. Each shows how the '
            'number is made, from the rule to where it is used; the latest figures against the past 12 months; what open data can\'t tell you; '
            'and a source for every figure.</p>'
            f'<ul class="list">{"".join(rows)}</ul>')
    return site_shell.page("Performance metrics", body, "metrics", "../")


def front_page(rs, summary):
    latest = rs[0] if rs else None
    band_fig = ""
    if latest and summary["approved"]:
        band_fig = (f'<div><div class="fig" data-figure data-source="reports/{E(latest["slug"])}.html">'
                    f'{summary["match"]} of {summary["approved"]}</div>'
                    f'<div class="sub">waiting-list figures in the two trusts\' board papers matched NHS England\'s · '
                    f'<a href="reports/{E(latest["slug"])}.html">(report)</a></div></div>')
    report_block = (f'<ul class="list"><li><span><a class="title" href="reports/{E(latest["slug"])}.html">{E(latest["title"])}</a><br>'
                    f'<span class="note">{E(latest["sub"])}</span></span></li></ul>') if latest else '<p class="note">No reports yet.</p>'
    metrics = "".join(f'<li><span><a class="title" href="dossiers/{E(d["id"])}.html">{E(d["title"])}</a></span>'
                      f'<span class="note">Dossier {E(d["number"])}</span></li>' for d in dossier.dossiers())
    metrics += "".join(f'<li><span class="title">{E(t)}</span><span class="note">{E(s)}</span></li>' for t, s in IN_PROGRESS)
    body = f"""<section class="band"><div><p class="lab">Independent NHS performance data · Somerset and Bath</p>
<h1>Follow the number: how NHS performance figures are made, reported and used</h1></div>{band_fig}</section>
<div class="prose">
<h2>What this is</h2>
<p>TheyCareForYou follows NHS performance figures from the rule that defines them, through how hospitals record and submit them, to where they are published and used, including in each trust's own board papers. It covers two trusts: Somerset NHS Foundation Trust and Royal United Hospitals Bath.</p>
</div>
<h2>Latest report</h2>{report_block}
<h2>Performance metrics</h2><ul class="list">{metrics}</ul>
<p style="margin-top:var(--s4)"><a class="btn" href="metrics/index.html">All performance metrics</a></p>
<div class="prose">
<h2>How this is made</h2>
<p>The pages and reports are drafted with AI (Claude, made by Anthropic) and checked by the editor before publication. The AI doesn't produce any numbers: every figure is recomputed by code from NHS England's published files, or quoted from a page of a public document, and links to its source. The code and data are open on <a href="{site_shell.REPO}">GitHub</a>.</p>
<p>Spotted an error, or work at one of these trusts? <a href="{site_shell.CORRECTIONS}">Tell us</a>.</p>
</div>"""
    return site_shell.page("Follow the number", body, "home", "")


def main():
    rs = reports()
    (SITE / "reports").mkdir(parents=True, exist_ok=True)
    (SITE / "metrics").mkdir(parents=True, exist_ok=True)
    for r in rs:
        (SITE / "reports" / f"{r['slug']}.html").write_text(report_page(r), encoding="utf-8", newline="\n")
    (SITE / "reports" / "index.html").write_text(reports_index(rs), encoding="utf-8", newline="\n")
    (SITE / "metrics" / "index.html").write_text(metrics_index(), encoding="utf-8", newline="\n")
    (SITE / "index.html").write_text(front_page(rs, claims_summary()), encoding="utf-8", newline="\n")
    print(f"site: front page, performance metrics, {len(rs)} report(s)")


if __name__ == "__main__":
    main()
