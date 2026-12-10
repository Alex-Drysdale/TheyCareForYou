"""Integration tests over the built outputs: lineage graph, hospital field provenance, and the page data."""
import json

import pytest

from conftest import ROOT, page_const, raw_rows, run_check


def test_lineage_has_no_problems(lineage):
    assert lineage["problems"] == []


def test_every_edge_joins_two_nodes(lineage):
    ids = {n["id"] for n in lineage["nodes"]}
    assert all(e["from"] in ids and e["to"] in ids for e in lineage["edges"])


def test_every_file_in_the_graph_exists(lineage):
    for n in lineage["nodes"]:
        if n["type"] in ("raw", "table"):
            assert (ROOT / n["path"]).exists(), n["path"]


def test_every_raw_file_has_a_maker(lineage):
    """No orphan raw files: each was downloaded by hand or written by a step."""
    made = {e["to"] for e in lineage["edges"]}
    orphans = [n["id"] for n in lineage["nodes"] if n["type"] in ("raw", "table") and n["id"] not in made
               and n["path"] not in ("provenance.json", "raw/estate_outcodes.json", "metrics/registry.json")]
    assert orphans == []


def test_lineage_is_current(lineage):
    """lineage.json matches the files on disk now (rerun build.py if this fails)."""
    import lineage as lin
    for n in lineage["nodes"]:
        if n["type"] in ("raw", "table") and n["path"] not in ("lineage.json", "index.html", "provenance.json"):
            assert lin.file_stats(n["path"]).get("sha256") == n.get("sha256"), f"{n['path']} changed since the last build"


def test_26_hospitals(hospitals):
    assert len(hospitals) == 26


def test_every_hospital_has_a_register_record(hospitals):
    missing = [h["name"] for h in hospitals if not next(f for f in h["fields"] if f["key"] == "register")["value"]]
    assert missing == []


def test_every_field_path_uses_real_nodes(hospitals, lineage):
    ids = {n["id"] for n in lineage["nodes"]}
    bad = [(h["name"], f["key"], x) for h in hospitals for f in h["fields"] for x in (f["path"] or []) if x not in ids]
    assert bad == []


def test_every_field_path_ends_at_the_hospital_object(hospitals):
    assert all(f["path"][-1] == "obj:Hospital" for h in hospitals for f in h["fields"] if f["path"])


def _field_cases():
    try:
        hs = [p for p in page_const("DATA") if p["type"] == "hospital"]
    except (AssertionError, FileNotFoundError):
        return []
    return [pytest.param(h, f, id=f"{h['name']}:{f['key']}") for h in hs for f in h["fields"] if f.get("raw") and f.get("check")]


@pytest.mark.parametrize("hospital,field", _field_cases())
def test_field_recomputes_from_raw(hospital, field):
    """The value on the card can be rebuilt from the raw file it points at."""
    rows = raw_rows(field["raw"])
    assert rows, f"no raw rows found for {field['raw']}"
    got, ok = run_check(field["check"], rows)
    assert ok, f"{hospital['name']} {field['label']}: card says {field['check'].get('expect', field['value'])}, raw gives {got}"


def test_trust_wide_fields_are_marked(hospitals):
    for h in hospitals:
        for f in h["fields"]:
            if f["key"].startswith(("rtt_", "ae_")) and h["trust_code"] in ("RH5", "RD1", "RA7"):
                assert f["scope"] == "trust", (h["name"], f["key"])


def test_page_has_only_nhs_run_register_sites():
    est = page_const("ESTATE")
    assert est["sites"] and {s["tier"] for s in est["sites"]} == {"NHS-run"}


def test_no_non_nhs_categories_anywhere_in_the_page():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    for word in ("Care home", "Police custody", "Not NHS (on the register)", "Pharmacy (", "Dental practice"):
        assert word not in html, word


def test_no_unfilled_placeholders():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert "__DATA__" not in html and "__LINEAGE__" not in html and "__ESTATE__" not in html and "__PROVENANCE__" not in html


def test_known_published_figures():
    """Our processed figures still match what the publishers say."""
    a = json.loads((ROOT / "ae.json").read_text(encoding="utf-8"))
    assert a["_meta"]["period"] == "October 2026" and a["_meta"]["england"]["pct4h"] == 74.0   # NHS England board report, Nov 2026
    r = json.loads((ROOT / "rtt.json").read_text(encoding="utf-8"))
    # NONC rows left out, as in NHS England's provider summaries (Alex, 2026-12-10): 42,822; was 42,853 with them
    assert r["RD1"]["total"] == 42822 and r["RD1"]["pct18"] == 69.6
    c = json.loads((ROOT / "corridor.json").read_text(encoding="utf-8"))
    assert c["_meta"]["england"]["ed"]["published_avg"] == 2718 and c["_meta"]["england"]["ed"]["avg"] == 2718   # board report, Nov 2026
    assert c["_meta"]["england"]["bed_total"]["published_avg"] == 840


def test_trust_averages_match_published(hospitals):
    c = json.loads((ROOT / "corridor.json").read_text(encoding="utf-8"))
    for code in ("RH5", "RD1", "RA7"):
        assert c[code]["ed"]["avg"] == c[code]["ed"]["published_avg"], code
