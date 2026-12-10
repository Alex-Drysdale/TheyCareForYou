"""The shared page shell for every public page in site/: head, platform nav, footer, and the Index design CSS.

Pages sit at different depths (site/index.html, site/metrics/index.html, site/dossiers/x.html), so every link
to the stylesheet or between pages is built from `root`, the relative path from the page back to site/.
"""
import html

E = html.escape

NAV = [("home", "Home", "index.html"),
       ("metrics", "Performance metrics", "metrics/index.html"),
       ("reports", "Reports", "reports/index.html")]

CORRECTIONS = "https://github.com/Alex-Drysdale/TheyCareForYou/issues"
REPO = "https://github.com/Alex-Drysdale/TheyCareForYou"

CSS = """
*{box-sizing:border-box;min-width:0}
html{background:var(--paper)}
body{min-height:100vh;display:flex;flex-direction:column;margin:0;background:var(--paper);color:var(--ink);font:var(--w-regular) var(--t-body)/var(--leading) var(--font);font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}
a{color:inherit;text-underline-offset:3px;text-decoration-thickness:1px}
a:focus-visible,button:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.band a:focus-visible,.foot a:focus-visible,.cant a:focus-visible,.nav a[aria-current]:focus-visible{outline-color:var(--ink);outline-offset:3px}
.wrap{flex:1 0 auto;width:100%;max-width:var(--page-max);margin:0 auto;padding:var(--s8) var(--s6) var(--s12)}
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
.foot a:focus-visible{outline-color:var(--on-ink)}
.src{word-break:break-word}
.prose{max-width:44rem}
.prose p,.prose li{margin:var(--s3) 0}
.prose h2{font-size:var(--t-body)}
.prose blockquote{margin:var(--s6) 0;padding:var(--s4) var(--s5);border:var(--rule)}
.prose blockquote p{margin:0}
.prose .scroll{margin:var(--s4) 0}
.list{list-style:none;margin:0;padding:0;border-top:var(--rule)}
.list li{border-bottom:var(--rule-soft);padding:var(--s4) 0;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:var(--s4);align-items:baseline}
.list .title{font-weight:var(--w-medium)}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
@media (max-width:720px){
  .band,.two{grid-template-columns:1fr}
  .band .fig,.band .sub{text-align:left}
  .cols{grid-template-columns:1fr}.cols>div+div{border-left:0;border-top:var(--rule)}
  .scroll table{min-width:560px}
  .list li{grid-template-columns:1fr}
}
"""


def nav(current, root):
    return "".join(f'<a href="{root}{href}"{" aria-current=\"page\"" if key == current else ""}>{E(label)}</a>'
                   for key, label, href in NAV)


def page(title, body, current, root, footer_note="Data: NHS England, Open Government Licence v3.0.", extra_css=""):
    """A whole public page. `root` is the relative path back to site/ ('' for site/index.html, '../' one level down)."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)} · TheyCareForYou</title>
<link rel="stylesheet" href="{root}assets/tokens.css">
<style>{CSS}{extra_css}</style>
</head>
<body>
<div class="wrap">
  <header><a class="brand" href="{root}index.html">TheyCareForYou</a><nav class="nav" aria-label="Main">{nav(current, root)}</nav></header>
  {body}
</div>
<footer class="foot"><span>Independent. Not part of the NHS.</span><span>{footer_note} <a href="{CORRECTIONS}">Corrections</a></span></footer>
</body>
</html>
"""
