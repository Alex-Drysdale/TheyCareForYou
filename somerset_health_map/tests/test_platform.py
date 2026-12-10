"""The public platform in site/: links resolve, nothing loads from other websites, report pages carry the approved words."""
import html
import pathlib
import re
from html.parser import HTMLParser

import pytest

import site_pages

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
PAGES = sorted(SITE.rglob("*.html"))


class _Refs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.ids, self.loads, self.text = [], set(), [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "a" and a.get("href"):
            self.refs.append(a["href"])
        if tag in ("script", "img", "iframe", "source", "video", "audio") and a.get("src"):
            self.loads.append(a["src"])
        if tag == "link" and a.get("href"):
            self.loads.append(a["href"])

    def handle_data(self, data):
        self.text.append(data)


def parse(path):
    p = _Refs()
    p.feed(path.read_text(encoding="utf-8"))
    return p


def test_platform_pages_exist():
    names = {p.relative_to(SITE).as_posix() for p in PAGES}
    assert {"index.html", "metrics/index.html", "reports/index.html", "dossiers/rtt_18w.html"} <= names


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.relative_to(SITE).as_posix())
def test_nothing_loads_from_other_websites(page):
    for src in parse(page).loads:
        assert not re.match(r"^(https?:)?//", src), f"{page.name} loads {src} from another website"


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.relative_to(SITE).as_posix())
def test_every_relative_link_and_fragment_resolves(page):
    p = parse(page)
    for ref in p.refs + p.loads:
        if re.match(r"^(https?:|mailto:)", ref):
            continue
        target, _, frag = ref.partition("#")
        f = (page.parent / target).resolve() if target else page
        assert f.is_file(), f"{page.name}: {ref} doesn't resolve"
        assert SITE.resolve() in f.parents, f"{page.name}: {ref} points outside site/"
        if frag and f.suffix == ".html":
            assert frag in parse(f).ids, f"{page.name}: #{frag} not found in {f.name}"


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.relative_to(SITE).as_posix())
def test_every_page_has_the_platform_nav(page):
    text = page.read_text(encoding="utf-8")
    assert 'aria-label="Main"' in text and text.count('aria-current="page"') == 1
    for label in ("Home", "Performance metrics", "Reports"):
        assert f">{label}</a>" in text
    assert "Independent. Not part of the NHS." in text and "Corrections" in text


def _plain_md(line):
    line = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
    line = line.replace("**", "").strip()
    line = re.sub(r"^(#+ |> |- )", "", line)
    return line.strip("*").strip()


@pytest.mark.parametrize("report", site_pages.reports(), ids=lambda r: r["slug"])
def test_report_page_carries_the_approved_words(report):
    md = (site_pages.REPORTS / f"{report['slug']}.md").read_text(encoding="utf-8")
    md = re.sub(r"^<!--.*?-->\s*", "", md, flags=re.S)
    page = SITE / "reports" / f"{report['slug']}.html"
    text = " ".join(html.unescape("".join(parse(page).text)).split())
    for line in md.split("\n"):
        if not line.strip() or re.fullmatch(r"\|[\s:|-]+\|", line.strip()):
            continue
        parts = [_plain_md(c) for c in line.strip().strip("|").split("|")] if line.startswith("|") else [_plain_md(line)]
        for part in parts:
            if part:
                assert " ".join(part.split()) in text, f"missing from the page: {part[:80]}"
    raw = page.read_text(encoding="utf-8")
    for leftover in ("](", "**", "\n|", "\n#"):
        assert leftover not in raw, f"markdown left in the page: {leftover!r}"


def test_only_approved_reports_are_published():
    for r in site_pages.reports():
        assert "DRAFT" not in r["slug"]
    for f in (SITE / "reports").glob("*.html"):
        if f.name != "index.html":
            md = site_pages.REPORTS / f"{f.stem}.md"
            assert md.exists() and "Approved by Alex" in md.read_text(encoding="utf-8")


def test_platform_pages_are_current():
    rs = site_pages.reports()
    assert (SITE / "index.html").read_text(encoding="utf-8") == site_pages.front_page(rs, site_pages.claims_summary())
    assert (SITE / "metrics" / "index.html").read_text(encoding="utf-8") == site_pages.metrics_index()
    assert (SITE / "reports" / "index.html").read_text(encoding="utf-8") == site_pages.reports_index(rs)


def test_front_page_figure_is_counted_from_the_claims():
    s = site_pages.claims_summary()
    assert f'{s["match"]} of {s["approved"]}' in (SITE / "index.html").read_text(encoding="utf-8")


def test_converter_refuses_markdown_it_does_not_handle():
    with pytest.raises(SystemExit):
        site_pages.md_to_html("# T\n\n1. a numbered list\n")
    with pytest.raises(SystemExit):
        site_pages.md_to_html("# T\n\n[x](../somewhere/else.html)\n")
