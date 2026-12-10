"""Alex's review page for board-paper claims: each claim beside its whole PDF page, with the quote highlighted.

    python board_claims/review_page.py    # writes review/claims.html (+ review/img/*.jpg if the PDFs are held)

Not part of the public site (it lives in review/, not site/). The page images are the trusts' documents, so like
the PDFs they stay out of git and are made locally; the HTML is the same either way. Decisions can't be saved
from a static page: the form builds text for Alex to paste into chat, and they are recorded in approvals.json.
"""
import html
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import dossier  # noqa: E402  (shared Index CSS)
from board_claims import pdf_text  # noqa: E402

OUT = ROOT / "review"
IMG = OUT / "img"
TRUSTS = {"RH5": "Somerset NHS FT", "RD1": "RUH Bath"}
E = html.escape

CSS = dossier.CSS + """
.claim{border-top:var(--rule);padding-top:var(--s6);margin-top:var(--s12)}
.claim h2{margin-top:0}
.grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr);gap:var(--s8);align-items:start}
.page img{display:block;width:100%;height:auto;border:var(--rule)}
blockquote{margin:0 0 var(--s4);padding-left:var(--s4);border-left:var(--rule)}
dl{margin:0;display:grid;grid-template-columns:max-content minmax(0,1fr);gap:var(--s2) var(--s4);font-size:var(--t-small)}
dt{color:var(--ink-muted)}dd{margin:0}
fieldset{border:var(--rule);margin:var(--s4) 0 0;padding:var(--s3) var(--s4)}
legend{font-size:var(--t-label);color:var(--ink-muted);padding:0 var(--s1)}
label{font-size:var(--t-small);margin-right:var(--s4);white-space:nowrap}
input:focus-visible,textarea:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
textarea{display:block;width:100%;margin-top:var(--s2);font:inherit;font-size:var(--t-small);border:var(--rule);border-radius:0;background:var(--paper);color:var(--ink);padding:var(--s2)}
#out{min-height:8rem}
dialog{border:var(--rule);border-radius:0;background:var(--paper);color:var(--ink);padding:0;width:min(1200px,96vw);max-width:96vw;max-height:94vh}
dialog::backdrop{background:var(--ink);opacity:.85}
.viewer-bar{position:sticky;top:0;display:flex;justify-content:space-between;align-items:center;gap:var(--s4);padding:var(--s2) var(--s4);background:var(--paper);border-bottom:var(--rule);font-size:var(--t-small)}
.viewer-body img{display:block;width:100%;height:auto}
@media (max-width:720px){.grid{grid-template-columns:1fr}}
"""


def claims():
    out = []
    for f in sorted((ROOT / "board_claims").glob("*_rtt_18w.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        out.append((f.name[:3], doc["claims"], doc.get("excluded", [])))
    return out


def month(period):
    y, m = period.split("-")
    return f"{['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][int(m) - 1]} {y}"


def page_url(c, page=None):
    return f'{c["document"]["url"]}#page={page or c["document"]["page"]}'


def find_quote(page, quote, stated):
    """Rectangles for the quote on the page: the whole quote, else the words around the figure (never the bare figure)."""
    hits = page.search_for(quote)
    if hits:
        return hits
    words = quote.split()
    i = next(n for n, w in enumerate(words) if stated in w)
    for width in range(8, 2, -1):
        for start in range(max(0, i - width + 1), i + 1):
            chunk = " ".join(words[start:start + width])
            if stated in chunk and len(chunk.split()) >= 3:
                hits = page.search_for(chunk)
                if hits:
                    return hits
    return []


def images():
    """Render each claim's whole page with the quote highlighted. Needs the PDFs; fails if a quote can't be found."""
    import pymupdf
    IMG.mkdir(parents=True, exist_ok=True)
    made = 0
    for _, cs, _ in claims():
        for c in cs:
            pdf = ROOT / c["document"]["path"]
            if not pdf.exists():
                return made
            with pymupdf.open(pdf) as doc:
                page = doc[c["document"]["page"] - 1]
                rects = find_quote(page, c["quote"], c["stated"])
                if not rects:
                    raise SystemExit(f"{c['id']}: quote not found on p.{c['document']['page']} for highlighting")
                for r in rects:
                    page.add_highlight_annot(r)
                page.get_pixmap(dpi=110, annots=True).save(IMG / f"{c['id']}.jpg")
                made += 1
    return made


def claim_html(n, c):
    d = c["document"]
    o = c["official"]
    same = c["value"] == o["value"]
    result = "Same as the official figure" if same else f'Differs from the official figure <span class="tag">{E(c["gap"]["reason"])}</span>'
    ap = c.get("approval")
    status = (f'{E(c["status"].capitalize())} by {E(ap["by"])} on {E(ap["on"])}: {E(ap["note"])}' if ap else "Pending: not yet reviewed")
    extra = ""
    if c["id"] == "RH5-rtt_18w-2026-05-1":
        extra = f' · <a href="{E(page_url(c, 106))}">p.106</a>, where the paper refers to May 2026'
    current = c["status"]
    radios = "".join(
        f'<label><input type="radio" name="d-{E(c["id"])}" value="{v}"{" checked" if v == current else ""}> {lab}</label>'
        for v, lab in (("approved", "Approve"), ("rejected", "Reject"), ("pending", "Leave pending")))
    return f"""<section class="claim" id="{E(c['id'])}" data-claim="{E(c['id'])}">
<h2>{n}. {E(TRUSTS[c['trust']])}: {E(c['stated'])} for {E(month(c['period']))}</h2>
<div class="grid">
<div>
<blockquote>{E(c['quote'])}</blockquote>
<dl>
<dt>Board paper</dt><dd>{E(d['title'])}, page {d['page']} · <a href="{E(page_url(c))}">open the PDF at this page</a>{extra}</dd>
<dt>Figure as printed</dt><dd><span data-figure data-source="{E(page_url(c))}">{E(c['stated'])}</span></dd>
<dt>Month as printed</dt><dd>{E(c['period_stated'])}</dd>
<dt>Read as</dt><dd>{E(month(c['period']))}</dd>
<dt>Why</dt><dd>{E(c.get('notes', ''))}</dd>
<dt>Official figure</dt><dd><span data-figure data-source="{E(o['url'])}">{E(o['display'])}</span> · NHS England, <a href="{E(o['url'])}">{E(o['file'])}</a></dd>
<dt>Result</dt><dd>{result}</dd>
<dt>Status</dt><dd>{status}</dd>
</dl>
<fieldset><legend>Your decision</legend>{radios}
<textarea name="r-{E(c['id'])}" rows="2" aria-label="Reason for claim {n}">{E(ap['note']) if ap else ''}</textarea></fieldset>
</div>
<div class="page"><a href="img/{E(c['id'])}.jpg"><img src="img/{E(c['id'])}.jpg" alt="Page {d['page']} of {E(d['title'])}, with the quote highlighted" loading="lazy"></a><p class="note">Click the page to see it full size.</p></div>
</div>
</section>"""


SCRIPT = """
var viewer = null;
function openViewer(src, alt) {
  if (!viewer) {  // made on first use: Close button, Escape key, or a click outside the page closes it
    viewer = document.createElement('dialog');
    viewer.setAttribute('aria-label', 'Board paper page, full size');
    viewer.innerHTML = '<div class="viewer-bar"><span></span><button class="btn" type="button">Close</button></div>'
      + '<div class="viewer-body"><img alt=""></div>';
    document.body.appendChild(viewer);
    viewer.querySelector('button').addEventListener('click', function () { viewer.close(); });
    viewer.addEventListener('click', function (e) { if (e.target === viewer) { viewer.close(); } });
  }
  viewer.querySelector('img').src = src;
  viewer.querySelector('img').alt = alt;
  viewer.querySelector('.viewer-bar span').textContent = alt;
  viewer.showModal();
}
document.querySelectorAll('.page a').forEach(function (a) {
  a.addEventListener('click', function (e) {
    if (!window.HTMLDialogElement) { return; }  // very old browsers: just follow the link
    e.preventDefault();
    openViewer(a.getAttribute('href'), a.querySelector('img').alt);
  });
});
""" + """
document.getElementById('copy').addEventListener('click', function () {
  var lines = [];
  document.querySelectorAll('[data-claim]').forEach(function (s, i) {
    var id = s.getAttribute('data-claim');
    var pick = s.querySelector('input[type=radio]:checked');
    var why = s.querySelector('textarea').value.trim();
    lines.push((i + 1) + '. ' + id + ': ' + (pick ? pick.value : 'pending') + (why ? ' (' + why + ')' : ''));
  });
  var out = document.getElementById('out');
  out.value = 'Decisions on board-paper claims:\\n' + lines.join('\\n');
  out.select();
  if (navigator.clipboard) { navigator.clipboard.writeText(out.value).catch(function () {}); }
});
"""


def render():
    groups = claims()
    sections, excluded_rows, n = [], [], 0
    for trust, cs, ex in groups:
        for c in cs:
            n += 1
            sections.append(claim_html(n, c))
        for e in ex:
            url = next(c["document"]["url"] for c in cs if c["document"]["meeting_date"] == e["meeting_date"]
                       and c["document"]["title"].endswith(e["title"])) if any(
                c["document"]["meeting_date"] == e["meeting_date"] and c["document"]["title"].endswith(e["title"]) for c in cs) else None
            link = f'<a href="{E(url)}#page={e["page"]}">p.{e["page"]}</a>' if url else f'p.{e["page"]}'
            fig = f'<span data-figure data-source="{E(url)}#page={e["page"]}">{E(e["stated"])}</span>' if url else E(e["stated"])
            excluded_rows.append(f'<tr><td>{E(TRUSTS[trust])}, {E(e["meeting_date"])}, {E(e["title"])}</td><td>{link}</td>'
                                 f'<td class="num">{fig}</td><td>{E(e["why"])}</td></tr>')
    total = n
    approved = sum(c["status"] == "approved" for _, cs, _ in groups for c in cs)
    matched = sum(c["value"] == c["official"]["value"] for _, cs, _ in groups for c in cs)
    excluded = ('<h2>Figures left out</h2><p class="note">Figures in RUH\'s group board papers that belong to another trust or '
                'one specialty. In those papers SFT means Salisbury, not Somerset.</p><div class="scroll"><table>'
                '<caption>Each links to its page</caption><thead><tr><th>Paper</th><th>Page</th><th class="num">Figure</th>'
                f'<th>Why it was left out</th></tr></thead><tbody>{"".join(excluded_rows)}</tbody></table></div>')
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Board-paper claims: review · TheyCareForYou</title>
<link rel="stylesheet" href="../site/assets/tokens.css">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
  <header><p class="brand">TheyCareForYou</p><nav class="nav" aria-label="Review"><a href="claims.html" aria-current="page">Claim review</a></nav></header>
  <section class="band"><div><p class="lab">For Alex's review · not public</p>
  <h1>RTT figures stated in board papers, beside the official figure</h1></div>
  <div><div class="sub">{total} claims · {matched} same as the official figure · {approved} approved</div></div></section>
  <p class="note">Each claim shows its whole page with the quote highlighted. If the page image is missing, open the PDF from the link.
  Choose a decision for each claim, then use the button at the bottom and paste the text into chat.</p>
  {"".join(sections)}
  {excluded}
  <h2>Send your decisions</h2>
  <p><button class="btn" id="copy" type="button">Copy my decisions</button></p>
  <textarea id="out" aria-label="Your decisions, to paste into chat" readonly></textarea>
</div>
<footer class="foot"><span>Independent. Not part of the NHS.</span><span>Board papers: the trusts' public documents. Official figures: NHS England, Open Government Licence v3.0.</span></footer>
<script>{SCRIPT}</script>
</body>
</html>
"""


def main():
    OUT.mkdir(exist_ok=True)
    (OUT / "claims.html").write_text(render(), encoding="utf-8")
    print(f"review/claims.html written; {images()} page images")


if __name__ == "__main__":
    main()
