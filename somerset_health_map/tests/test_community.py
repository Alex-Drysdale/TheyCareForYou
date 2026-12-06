"""Community health services waiting lists: England matches the IPR, local figures and page evidence recompute from raw."""
import ast
import json

import pytest

from conftest import ROOT, raw_rows, run_check

DATA = json.loads((ROOT / "community.json").read_text(encoding="utf-8"))
META = DATA["_meta"]
ORGS = {k: v for k, v in DATA.items() if k != "_meta"}
METRIC_IDS = ("community_18w", "community_52w")
PAGES = [json.loads((ROOT / "metrics" / f"{m}.json").read_text(encoding="utf-8")) for m in METRIC_IDS]
SECTIONS = ("what", "counts", "recorded", "differs", "improve", "gaming")
UNDER18 = ["Waiting 0-1 weeks", "Waiting >1-2 weeks", "Waiting >2-4 weeks", "Waiting >4-12 weeks", "Waiting >12-18 weeks"]
OVER52 = ["Waiting >52-104 weeks", "Waiting >104 weeks"]


@pytest.mark.parametrize("mid,cols", [("community_18w", UNDER18), ("community_52w", OVER52)])
def test_england_matches_ipr_from_raw_rows(mid, cols):
    rows = raw_rows({"file": "raw/community/community_local_rows.csv", "format": "csv", "find": {"Table": "Table 3", "Service": "England"}})
    assert len(rows) == 1
    got, _ = run_check({"type": "ratio_pct", "num": cols, "den": ["Total waiting list"], "dp": 1}, rows)
    assert got == META["ipr_england"][mid] == META["england"][mid]


@pytest.mark.parametrize("code,mid", [(c, m) for c in ORGS for m in METRIC_IDS])
def test_org_check_recomputes(code, mid):
    f = ORGS[code][mid]
    rows = raw_rows(f["raw"])
    assert rows
    got, ok = run_check(f["check"], rows)
    assert ok and got == f["value"], (code, mid, got)


def test_orgs_literal_matches_output():
    tree = ast.parse((ROOT / "community.py").read_text(encoding="utf-8"))
    lit = {t.targets[0].id: ast.literal_eval(t.value) for t in tree.body if isinstance(t, ast.Assign) and getattr(t.targets[0], "id", "") in ("STEP", "ORGS")}
    assert set(ORGS) | set(META["no_data"]) == set(lit["ORGS"])
    assert lit["STEP"]["id"] == "community"


@pytest.mark.parametrize("m", PAGES, ids=lambda m: m["id"])
def test_page_sources_cited_and_used(m):
    ids = {s["id"] for s in m["sources"]}
    assert all(s["url"].startswith("http") for s in m["sources"])
    used = set()
    for sec in SECTIONS:
        for item in m.get(sec) or []:
            assert item.get("src") and set(item["src"]) <= ids, (sec, item)
            used |= set(item["src"])
    assert ids == used
    assert {c["verdict"] for c in m["counts"]} <= {"counts", "does not count", "depends"}
    assert {g["kind"] for g in m["gaming"]} <= {"documented", "possible"}


@pytest.mark.parametrize("ev", [pytest.param(d["evidence"], id=f"{m['id']}:{i}") for m in PAGES for i, d in enumerate(m["differs"]) if "evidence" in d])
def test_page_evidence_recomputes(ev):
    rows = raw_rows(ev["raw"])
    assert rows
    got, ok = run_check(ev["check"], rows)
    assert ok, f"{ev['label']}: expected {ev['check']['expect']}, raw gives {got}"
