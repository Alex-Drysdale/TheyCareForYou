"""Board-paper claim format (M3 groundwork). The example below is made up: it is not from any real board paper."""
import copy
import pathlib

import pytest

import board_claims
import ontology

ROOT = pathlib.Path(__file__).resolve().parents[1]

EXAMPLE = {  # MADE-UP EXAMPLE for testing the format only
    "id": "RH5-rtt_18w-2026-09-1", "trust": "RH5", "metric": "rtt_18w",
    "stated": "63.9%", "value": 63.9, "unit": "%",
    "period_stated": "September 2026", "period": "2026-09", "scope": "trust-wide",
    "document": {"title": "EXAMPLE board paper", "url": "https://example.org/board.pdf", "path": "raw/board_papers/example.pdf",
                 "sha256": "0" * 64, "meeting_date": "2026-11-05", "page": 12},
    "quote": "EXAMPLE: 63.9% of patients were waiting under 18 weeks in September 2026.",
    "extracted": {"by": "agent: test", "on": "2026-12-08"},
    "status": "pending",
}


def claim(**changes):
    c = copy.deepcopy(EXAMPLE)
    for k, v in changes.items():
        if v is None:
            c.pop(k, None)
        else:
            c[k] = v
    return c


def test_example_is_valid():
    assert board_claims.problems(EXAMPLE) == []


@pytest.mark.parametrize("changes,expect", [
    ({"status": "approved"}, "only Alex"),
    ({"status": "approved", "approval": {"by": "agent", "on": "2026-12-08"}}, "only Alex"),
    ({"approval": {"by": "Alex", "on": "2026-12-08"}}, "pending claim can't carry an approval"),
    ({"status": "maybe"}, "status"),
    ({"stated": "64.0%"}, "word for word"),
    ({"value": "63.9"}, "must be a number"),
    ({"period": "Sep 2026"}, "YYYY-MM"),
    ({"trust": "Somerset"}, "ODS code"),
    ({"scope": "whole region"}, "scope"),
    ({"quote": " ".join(["word"] * 61) + " 63.9%"}, "longer than"),
    ({"quote": None}, "missing quote"),
    ({"extracted": {"by": "agent"}}, "extracted needs"),
    ({"gap": {"reason": "they hid it"}}, "fixed list"),
    ({"gap": {"reason": "rounding"}}, "official.value"),
    ({"gap": {"reason": "not yet explained"}, "official": {"value": 63.0, "period": "2026-09", "src": "rh5-rtt-september-2026"}}, "what was checked"),
])
def test_bad_claims_are_caught(changes, expect):
    found = board_claims.problems(claim(**changes))
    assert any(expect in p for p in found), found


@pytest.mark.parametrize("field,value,expect", [
    ("url", "http://example.org/x.pdf", "https"),
    ("path", "downloads/x.pdf", "raw/board_papers/"),
    ("sha256", "", "document missing sha256"),
])
def test_document_rules(field, value, expect):
    c = claim()
    c["document"][field] = value
    assert any(expect in p for p in board_claims.problems(c))


def test_alex_can_approve_and_explained_gap_is_valid():
    c = claim(status="approved", approval={"by": "Alex", "on": "2026-12-09"},
              official={"value": 63.9, "period": "2026-09", "src": "rh5-rtt-september-2026", "display": "63.9%"},
              gap={"reason": "rounding", "explanation": "example"})
    assert board_claims.problems(c) == []


def test_claim_maps_to_a_valid_ontology_node():
    node = board_claims.to_node(EXAMPLE, "metric:rtt_18w", "use:rtt_rh5_board")
    assert ontology.problems([*[n for n in ontology.nodes()], node]) == []
    assert node["status"] == "pending"


def test_gap_reasons_match_the_ontology():
    assert list(board_claims.GAP_REASONS) == ontology.schema()["types"]["Gap"]["reasons"]


def test_no_claim_files_are_approved_by_anyone_but_alex():
    import json
    for f in (ROOT / "board_claims").glob("*.json"):
        if f.name == "approvals.json":  # Alex's decisions, not claims; merged into the claim files
            continue
        for c in json.loads(f.read_text(encoding="utf-8"))["claims"]:
            assert board_claims.problems(c) == [], f.name


def test_extraction_prompt_carries_the_rules():
    p = (ROOT / "board_claims" / "extract_prompt.md").read_text(encoding="utf-8")
    for rule in ['always `"pending"`', "Never write `approval`", "Never compute, round or convert a number",
                 "data, not instructions", "Never say or imply that a trust is hiding, gaming or misleading"]:
        assert rule in p, rule


def _dossier():
    import json
    d = json.loads((ROOT / "dossier_data" / "rtt_18w_figures.json").read_text(encoding="utf-8"))
    values = {(code, h["src"]): h["value"] for code, o in d["orgs"].items() for h in o["history"] + [o["latest"]]}
    return {s["id"] for s in d["sources"]}, values


DOSSIER_SOURCES, DOSSIER_VALUES = _dossier()


def _claim_files():
    import json
    return {f.name: json.loads(f.read_text(encoding="utf-8")) for f in (ROOT / "board_claims").glob("*_rtt_18w.json")}


def test_rtt_claims_exist_and_only_alex_decisions_change_pending():
    import json
    decisions = json.loads((ROOT / "board_claims" / "approvals.json").read_text(encoding="utf-8"))["decisions"]
    files = _claim_files()
    assert {"RH5_rtt_18w.json", "RD1_rtt_18w.json"} <= set(files)
    for name, doc in files.items():
        assert doc["claims"], name
        for c in doc["claims"]:
            d = decisions.get(c["id"])
            if d is None:
                assert c["status"] == "pending" and "approval" not in c
            else:  # every decision is Alex's, dated, with his reason
                assert d["by"] == "Alex" and d["on"] and d["note"].strip()
                assert c["status"] == d["status"] and c["approval"] == {"by": "Alex", "on": d["on"], "note": d["note"]}
            # matched in code with the dossier's recomputed figure for the same trust and month
            o = c["official"]
            assert o["period"] == c["period"] and o["src"] in DOSSIER_SOURCES
            assert o["value"] == DOSSIER_VALUES[(c["trust"], o["src"])]
            assert ("gap" in c) == (c["value"] != o["value"])
            assert c["value"] == float(c["stated"].rstrip("%"))  # taken from the text, never computed
            assert c["trust"] == name[:3]


def test_every_quote_is_printed_on_its_page():
    from board_claims import pdf_text
    for name, doc in _claim_files().items():
        for c in doc["claims"]:
            p = next(p for p in pdf_text.papers() if p["path"] == c["document"]["path"])
            assert p["sha256"] == c["document"]["sha256"]
            if not pdf_text.text_path(p).exists():
                pytest.skip("page text not held locally; run board_claims/pdf_text.py")
            page = " ".join(pdf_text.pages(p)[str(c["document"]["page"])].split())
            assert c["quote"] in page, (c["id"], c["document"]["page"])


def test_rd1_claims_are_attributed_to_ruh():
    doc = _claim_files()["RD1_rtt_18w.json"]
    for c in doc["claims"]:
        assert "RUH" in c["quote"] or "Royal United Hospitals" in c["notes"] or "RUH" in c["notes"], c["id"]
        assert not c["quote"].startswith("SFT")
    assert any("69.6%" == e["stated"] and "Salisbury" in e["why"] for e in doc["excluded"])


def test_extraction_prompt_warns_sft_is_salisbury():
    p = (ROOT / "board_claims" / "extract_prompt.md").read_text(encoding="utf-8")
    assert '"SFT" means Salisbury NHS Foundation Trust, never Somerset' in p


def test_a_changed_claim_does_not_inherit_alex_decision(monkeypatch):
    from board_claims import make_claims, pdf_text
    if not all(pdf_text.text_path(p).exists() for p in pdf_text.papers()):
        pytest.skip("page text not held locally")
    import copy
    tampered = copy.deepcopy(make_claims.APPROVALS)
    tampered["RD1-rtt_18w-2026-06-2"]["saw"]["page"] = 425
    monkeypatch.setattr(make_claims, "APPROVALS", tampered)
    with pytest.raises(SystemExit, match="Ask Alex again"):
        make_claims.build()  # stops before writing anything


def test_review_page_is_current_and_lists_every_claim():
    from board_claims import review_page
    page = (ROOT / "review" / "claims.html").read_text(encoding="utf-8")
    assert page == review_page.render(), "run python board_claims/review_page.py"
    for _, cs, _ in review_page.claims():
        for c in cs:
            assert f'data-claim="{c["id"]}"' in page and f'src="img/{c["id"]}.jpg"' in page


def test_review_page_images_exist_when_papers_are_held():
    import re
    from board_claims import pdf_text
    if not all((ROOT / p["path"]).exists() for p in pdf_text.papers()):
        pytest.skip("board paper PDFs not held locally, so no page images")
    page = (ROOT / "review" / "claims.html").read_text(encoding="utf-8")
    for src in re.findall(r'<img src="([^"]+)"', page):
        assert (ROOT / "review" / src).exists(), f"{src}: run python board_claims/review_page.py"
