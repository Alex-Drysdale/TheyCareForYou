"""DM01 diagnostics: England figure matches the IPR, every org check recomputes from the local rows CSV."""
import json

import pytest

from conftest import ROOT, raw_rows, run_check

D = json.loads((ROOT / "diagnostics.json").read_text(encoding="utf-8"))
ORGS = [k for k in D if k != "_meta"]
PAGE = ROOT / "metrics" / "diag_6w.json"


def test_england_matches_ipr():
    assert D["_meta"]["england"]["diag_6w"] == D["_meta"]["ipr_england"]["diag_6w"] == 22.6


def test_england_recomputes_from_local_rows():
    e = D["_meta"]["england_detail"]["diag_6w"]
    rows = raw_rows(e["raw"])
    got, ok = run_check(e["check"], rows)
    assert ok, got
    # NHS England's published counts (DWTA September 2026 report, table 4)
    assert (e["num"], e["den"]) == (422997, 1874878)


def test_england_recomputes_from_zip():
    import diagnostics
    rows = [r for r in diagnostics.read_rows() if r["Commissioner Org Code"] != "NONC" and r["Diagnostic Tests"] == "TOTAL"]
    num, den, pct = diagnostics.ratio(rows)
    assert (int(num), int(den), pct) == (422997, 1874878, 22.6)


@pytest.mark.parametrize("code", ORGS)
def test_org_check_recomputes(code):
    f = D[code]["diag_6w"]
    rows = raw_rows(f["raw"])
    assert rows, f["raw"]["find"]
    assert len({r["Commissioner Org Code"] for r in rows}) == len(rows)  # one TOTAL row per commissioner
    got, ok = run_check(f["check"], rows)
    assert ok, (code, got, f["check"]["expect"])
    assert f["value"] == f["check"]["expect"]


def test_known_local_figures():
    assert D["RH5"]["diag_6w"]["value"] == 20.5
    assert D["RD1"]["diag_6w"]["value"] == 14.0
    assert D["RA7"]["diag_6w"]["value"] == 6.4


@pytest.mark.skipif(not PAGE.exists(), reason="no research page")
def test_research_page_sources_and_evidence():
    m = json.loads(PAGE.read_text(encoding="utf-8"))
    ids = {s["id"] for s in m["sources"]}
    cited = set()
    for sec in ("what", "counts", "recorded", "differs", "improve", "gaming"):
        for item in m.get(sec, []):
            assert item["src"] and set(item["src"]) <= ids, (sec, item)
            cited |= set(item["src"])
            text = item.get("text") or item.get("why", "")
            assert len(text.split()) <= 50, text
            if "evidence" in item:
                ev = item["evidence"]
                got, ok = run_check(ev["check"], raw_rows(ev["raw"]))
                assert ok, (ev["label"], got)
    assert cited == ids, ids - cited
    for g in m["gaming"]:
        assert g["kind"] in ("documented", "possible")
        if g["kind"] == "possible":
            assert "?" in g["text"] or "would allow" in g["text"]
