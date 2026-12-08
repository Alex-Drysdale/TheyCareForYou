"""The ontology: schema.json defines types and links; every node must obey it. Spec: docs/planning/05-refined-plan.md."""
import json
import pathlib

import pytest

import ontology
import dossier

ROOT = pathlib.Path(__file__).resolve().parents[1]
PLAN_TYPES = ["Metric", "Rule", "RecordingEvent", "Dataset", "Publication", "Use", "Organisation", "BoardClaim", "Gap"]
GAP_REASONS = ["different period", "provisional vs revised", "scope", "definition", "rounding", "not yet explained"]


def test_schema_has_every_type_from_the_plan():
    assert sorted(ontology.schema()["types"]) == sorted(PLAN_TYPES)


def test_gap_reasons_are_the_fixed_list():
    assert ontology.schema()["types"]["Gap"]["reasons"] == GAP_REASONS


def test_chain_is_rule_to_use():
    assert ontology.schema()["chain"] == ["Rule", "RecordingEvent", "Dataset", "Publication", "Use"]


def test_links_only_name_real_types():
    s = ontology.schema()
    for rel, rule in s["links"].items():
        for t in rule["from"] + rule["to"]:
            assert t in s["types"], f"{rel} names unknown type {t}"


def test_every_node_obeys_the_schema():
    assert ontology.problems() == []


def test_every_node_has_an_https_source():
    for n in ontology.nodes():
        assert n["source"]["url"].startswith("https://"), n["id"]


def test_dossiers_point_at_real_nodes():
    idx = ontology.by_id()
    for d in dossier.dossiers():
        assert idx[d["metric"]]["type"] == "Metric"
        assert all(idx[o]["type"] == "Organisation" for o in d["orgs"])


# the checker itself must catch bad nodes
GOOD_ORG = {"id": "org:T", "type": "Organisation", "label": "T", "code": "T", "kind": "trust", "source": {"url": "https://x", "title": "x"}}


@pytest.mark.parametrize("bad,expect", [
    ({"id": "a", "type": "Nope", "label": "a", "source": {"url": "https://x", "title": "x"}}, "unknown type"),
    ({"id": "a", "type": "Metric", "label": "a", "source": {"url": "http://x", "title": "x"}}, "https"),
    ({"id": "a", "type": "Metric", "label": "a", "source": {"title": "x"}}, "source missing url"),
    ({"id": "a", "type": "Metric", "label": "a"}, "missing source"),
    ({"id": "a", "type": "Gap", "label": "a", "reason": "they hid it", "source": {"url": "https://x", "title": "x"}}, "reason"),
    ({"id": "a", "type": "Rule", "label": "a", "kind": "definition", "source": {"url": "https://x", "title": "x"},
      "links": [{"rel": "defines", "to": "org:T"}]}, "needs ['Metric']"),
    ({"id": "a", "type": "Rule", "label": "a", "kind": "definition", "source": {"url": "https://x", "title": "x"},
      "links": [{"rel": "defines", "to": "missing"}]}, "doesn't exist"),
    ({"id": "a", "type": "BoardClaim", "label": "a", "status": "approved", "source": {"url": "https://x", "title": "x"}}, "agents never approve"),
    ({"id": "a", "type": "BoardClaim", "label": "a", "status": "approved", "approval": {"by": "Claude", "on": "2026-12-08"},
      "source": {"url": "https://x", "title": "x"}}, "agents never approve"),
])
def test_checker_catches(bad, expect):
    found = ontology.problems([GOOD_ORG, bad])
    assert any(expect in p for p in found), found


def test_checker_passes_a_good_set():
    assert ontology.problems([GOOD_ORG]) == []


def test_no_board_claim_is_approved_except_by_alex():
    for n in ontology.nodes():
        if n["type"] == "BoardClaim" and n.get("status") == "approved":
            assert n["approval"]["by"] == "Alex"


def test_dossier_pages_are_built_and_current():
    for d in dossier.dossiers():
        f = ROOT / "dossier_data" / f"{d['id']}.json"
        data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
        page = ROOT / "site" / "dossiers" / f"{d['id']}.html"
        assert page.exists(), "run python dossier.py"
        assert page.read_text(encoding="utf-8") == dossier.render(d, data), f"{page.name} is stale: run python dossier.py"


def test_site_tokens_are_the_design_system_tokens():
    assert (ROOT / "site" / "assets" / "tokens.css").read_bytes() == dossier.TOKENS.read_bytes()


def test_empty_dossier_has_every_section():
    d = {"id": "x", "number": "99", "metric": "metric:rtt_18w", "title": "X", "orgs": ["org:RH5"]}
    page = dossier.render(d)
    for heading in ["How the number is made", "This month", "What open data can't tell you", "Independent. Not part of the NHS."]:
        assert heading in page
