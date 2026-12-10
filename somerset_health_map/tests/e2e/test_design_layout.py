"""Design-system layout checks in real Chrome. Spec: docs/design-system.md.

python -m pytest tests/e2e/test_design_layout.py
Add every new public page to DESIGN_PAGES (file paths now; URLs once the site is served).
"""
import pathlib

import pytest

pw = pytest.importorskip("playwright.sync_api")
pytestmark = pytest.mark.e2e
ROOT = pathlib.Path(__file__).resolve().parents[3]
DESIGN_PAGES = [
    (ROOT / "docs" / "design" / "reference.html").as_uri(),
    (ROOT / "somerset_health_map" / "site" / "dossiers" / "rtt_18w.html").as_uri(),
    (ROOT / "somerset_health_map" / "site" / "index.html").as_uri(),
    (ROOT / "somerset_health_map" / "site" / "metrics" / "index.html").as_uri(),
    (ROOT / "somerset_health_map" / "site" / "reports" / "index.html").as_uri(),
    (ROOT / "somerset_health_map" / "site" / "reports" / "2026-12-rtt-gap-report.html").as_uri(),
    (ROOT / "somerset_health_map" / "review" / "claims.html").as_uri(),
]
WIDTHS = [360, 1280]


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


@pytest.fixture(params=[(u, w) for u in DESIGN_PAGES for w in WIDTHS], ids=lambda x: f"{pathlib.Path(x[0]).name}@{x[1]}")
def page(browser, request):
    url, width = request.param
    pg = browser.new_page(viewport={"width": width, "height": 900})
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.on("response", lambda r: r.status >= 400 and pg.errors.append(f"{r.status} {r.url}"))
    pg.goto(url, wait_until="load")
    yield pg
    pg.close()


def test_no_errors(page):
    assert not page.errors, page.errors


def test_no_sideways_scroll(page):
    over = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    assert over <= 0, f"page is {over}px wider than the screen"


def test_no_text_below_12px(page):
    small = page.evaluate("""() => [...document.querySelectorAll('body *')]
        .filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()))
        .filter(e => parseFloat(getComputedStyle(e).fontSize) < 12)
        .map(e => e.tagName + ': ' + e.textContent.trim().slice(0, 30))""")
    assert not small, small[:5]


def test_focus_is_visible(page):
    hidden = page.evaluate("""() => [...document.querySelectorAll('a[href], button')].filter(el => {
        el.focus(); const s = getComputedStyle(el);
        return s.outlineStyle === 'none' || parseFloat(s.outlineWidth) === 0;
    }).map(el => el.textContent.trim().slice(0, 30))""")
    assert not hidden, f"no visible focus on: {hidden[:5]}"
