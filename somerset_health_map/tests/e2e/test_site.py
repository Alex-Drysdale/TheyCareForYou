"""Browser tests: drive the real site in Chrome and check what a person would see.

Each test saves a screenshot to tests/e2e/screenshots/. test_page_snapshot compares a structured summary of the
page (counts, labels, field names) with tests/e2e/baseline.json, so any visible change shows up as a diff.
After an intended change:  UPDATE_BASELINE=1 python -m pytest tests/e2e
"""
import json
import os
import pathlib

import pytest

pw = pytest.importorskip("playwright.sync_api")
pytestmark = pytest.mark.e2e
HERE = pathlib.Path(__file__).parent
SHOTS = HERE / "screenshots"


@pytest.fixture(scope="module")
def page(server):
    SHOTS.mkdir(exist_ok=True)
    with pw.sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        pg = browser.new_page(viewport={"width": 1400, "height": 900})
        pg.errors = []
        pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        pg.on("response", lambda r: r.status >= 400 and pg.errors.append(f"{r.status} {r.url}"))
        pg.goto(server + "/", wait_until="networkidle")
        yield pg
        browser.close()


def shot(page, name):
    page.screenshot(path=str(SHOTS / f"{name}.png"))


def open_hospital(page, name):
    page.evaluate("""name => { const p = DATA.find(x => x.name === name); openCard(p); }""", name)
    page.wait_for_selector("#card:not([hidden])")


def test_map_loads_hospitals_only(page):
    assert page.evaluate("layers.hospital.getLayers().length") == 26
    assert page.evaluate("map.hasLayer(layers.gp)") is False          # GP practices off by default
    assert page.locator("#t-hospital").is_checked() and not page.locator("#t-gp").is_checked()
    assert "Not NHS" not in page.content()
    shot(page, "01_map")


def test_clicking_a_hospital_marker_opens_its_card(page):
    page.evaluate("""() => { layers.hospital.eachLayer(l => { if (l.getTooltip().getContent().includes('Royal United Hospital Bath')) l.fire('click'); }); }""")
    page.wait_for_selector("#card:not([hidden])")
    assert page.locator("#card h2").inner_text() == "Royal United Hospital Bath"
    shot(page, "02_card")


@pytest.mark.parametrize("label", ["Waiting under 18 weeks", "A&E within 4 hours", "Register record", "Ward, council", "Written complaints"])
def test_field_trace_recomputes_from_raw(page, label):
    open_hospital(page, "Royal United Hospital Bath")
    row = page.locator("table.fields tr", has_text=label).first
    row.locator("button.from").click()
    trace = page.locator("tr.trace").first
    trace.locator(".ok, .bad").wait_for(timeout=15000)
    assert trace.locator(".ok").count() == 1, trace.inner_text()
    assert trace.locator(".chip.source").count() == 1 or label in ("Name",)
    shot(page, "03_trace_" + label.split()[0].lower())
    row.locator("button.from").click()  # close again


def test_trust_wide_badge(page):
    open_hospital(page, "Paulton Hospital")
    assert page.locator("table.fields tr", has_text="Waiting list").locator(".scope").inner_text() == "trust-wide"


def test_show_in_graph_highlights_the_path(page):
    open_hospital(page, "Weston General Hospital")
    page.locator("table.fields tr", has_text="A&E within 4 hours").locator("button.from").click()
    page.locator("tr.trace [data-graph]").wait_for()
    page.locator("tr.trace [data-graph]").click()
    page.wait_for_selector("#provenance:not([hidden])")
    page.wait_for_timeout(400)
    hl = page.evaluate("cy.$('node.hl').map(n => n.id())")
    assert "src:ae" in hl and "step:ae" in hl and "obj:Hospital" in hl
    assert "src:rtt" not in hl
    shot(page, "04_graph_path")


def test_graph_node_details(page):
    page.evaluate("showView('provenance')")
    page.wait_for_timeout(300)
    page.evaluate("cy.getElementById('rule:build.py:HOSPITALS').emit('tap')")
    d = page.locator("#lin-detail").inner_text()
    assert "build.py line" in d and "26" in d
    page.evaluate("cy.getElementById('src:rtt').emit('tap')")
    assert "england.nhs.uk" in page.locator("#lin-detail").inner_text()
    shot(page, "05_graph_node")


def test_graph_matches_lineage_file(page, lineage):
    n = page.evaluate("cy.nodes().length")
    e = page.evaluate("cy.edges().length")
    assert (n, e) == (len(lineage["nodes"]), len(lineage["edges"]))


def test_raw_viewer_opens_from_graph(page):
    page.evaluate("showView('provenance')")
    page.evaluate("cy.getElementById('file:raw/ae/ae_local_rows.csv').emit('tap')")
    page.locator("#ln-open").click()
    page.wait_for_selector("#viewer:not([hidden]) table")
    assert "4 of 4 rows" in page.locator("#v-status").inner_text()
    shot(page, "06_raw_viewer")
    page.locator("#v-close").click()


def test_ask_tab_quick_look(page):
    page.evaluate("showView('askdata')")
    page.locator('[data-view=askdata]').click()
    page.wait_for_function("document.querySelectorAll('#ask-ds option').length > 0", timeout=30000)
    page.select_option("#ask-ds", "area_sites")
    page.wait_for_function("[...document.querySelectorAll('#ask-col option')].some(o => o.value === 'tier')")
    page.select_option("#ask-col", "tier")
    page.locator("button[data-q=unique_values]").click()
    page.wait_for_function("document.querySelector('#ask-log').innerText.includes('Direct query')")
    assert "NHS-run" in page.locator("#ask-log").inner_text()
    shot(page, "07_ask")


def test_card_links_to_metric_page(page):
    page.evaluate("showView('mapview')")
    open_hospital(page, "Royal United Hospital Bath")
    page.locator("table.fields tr", has_text="Corridor care in A&E").locator("a.mlink").click()
    page.wait_for_selector("#metrics:not([hidden]) #m-page h2")
    assert page.locator("#m-page h2").inner_text() == "Corridor care in A&E"
    assert page.locator("#m-list a.on").inner_text() == "Corridor care in A&E"


def test_metric_page_sections_and_evidence(page):
    page.evaluate("location.hash = '#metric/corridor_ed'")
    page.wait_for_selector("#m-page h2")
    heads = page.locator("#m-page h3").all_inner_texts()
    assert [h.lower() for h in heads][:3] == ["what it is", "does it count?", "how it is recorded"]
    page.wait_for_function("[...document.querySelectorAll('#m-page .evid')].every(e => e.querySelector('.ok, .bad'))", timeout=20000)
    assert page.locator("#m-page .evid .bad").count() == 0
    assert page.locator("#m-page .evid .ok").count() == page.locator("#m-page .evid").count() >= 4
    assert page.locator("#m-page .kind.documented").count() >= 1
    shot(page, "08_metric_page")


def test_metric_citations_jump_to_sources(page):
    page.evaluate("location.hash = '#metric/corridor_ed'")
    href = page.locator("#m-page sup.s a").first.get_attribute("href")
    assert page.locator(href.replace("#", "#", 1)).count() == 1


def test_no_javascript_errors(page):
    assert page.errors == []


def test_page_snapshot(page):
    """A structured fingerprint of the page; differences from baseline.json mean something visible changed."""
    page.evaluate("showView('mapview')")
    open_hospital(page, "Musgrove Park Hospital")
    snap = page.evaluate("""() => ({
      title: document.title,
      tabs: [...document.querySelectorAll('.tabs button')].map(b => b.textContent),
      panel: [...document.querySelectorAll('.panel label')].map(l => l.textContent.trim()),
      hospitals: layers.hospital.getLayers().length,
      card_fields: [...document.querySelectorAll('table.fields tr')].map(r => r.cells[0].textContent),
      graph_types: Object.entries(LINEAGE.nodes.reduce((a, n) => (a[n.type] = (a[n.type] || 0) + 1, a), {})).sort(),
      provenance_sources: PROVENANCE.sources.map(s => s.id),
      metrics: METRICS.map(m => m.id),
    })""")
    base = HERE / "baseline.json"
    if os.environ.get("UPDATE_BASELINE") == "1" or not base.exists():
        base.write_text(json.dumps(snap, indent=1, ensure_ascii=False), encoding="utf-8")
        pytest.skip("baseline written")
    old = json.loads(base.read_text(encoding="utf-8"))
    diff = {k: {"was": old.get(k), "now": snap.get(k)} for k in set(old) | set(snap) if old.get(k) != snap.get(k)}
    assert not diff, "page changed:\n" + json.dumps(diff, indent=1, ensure_ascii=False)
