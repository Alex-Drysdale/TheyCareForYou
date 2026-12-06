"""Cancer Waiting Times (cancer.py): England matches the IPR, every org check and research-page evidence recomputes from raw."""
import ast
import csv
import json

import pytest

from conftest import ROOT, raw_rows, run_check

DATA = json.loads((ROOT / "cancer.json").read_text(encoding="utf-8"))
META = DATA["_meta"]
ORGS = [k for k in DATA if k != "_meta"]
MIDS = ("cancer_fds28", "cancer_62d")
PAGES = [json.loads((ROOT / "metrics" / f"{m}.json").read_text(encoding="utf-8")) for m in MIDS]
SECTIONS = ("what", "counts", "recorded", "differs", "improve", "gaming")


@pytest.mark.parametrize("mid", MIDS)
def test_england_matches_ipr(mid):
    assert META["england"][mid] == META["ipr_england"][mid]


@pytest.mark.parametrize("mid,want", [("cancer_fds28", 76.2), ("cancer_62d", 70.7)])
def test_england_recomputes_from_local_rows(mid, want):
    sel = {"cancer_fds28": {"Standard_or_Item": "FDS"},
           "cancer_62d": {"Standard_or_Item": "62D", "Treatment_Modality": "ALL MODALITIES"}}[mid]
    rows = [r for r in csv.DictReader(open(ROOT / "raw/cancer/cancer_local_rows.csv", encoding="utf-8"))
            if r["Basis"] == "Provider" and r["Org_Code"] == "Total" and r["Cancer_Type"] == "ALL CANCERS"
            and r["Referral_Route_or_Stage"] == "ALL ROUTES" and all(r[k] == v for k, v in sel.items())]
    assert len(rows) == 1
    assert round(100 * float(rows[0]["Within"]) / float(rows[0]["Total"]), 1) == want


def test_step_and_orgs_are_literals():
    tree = ast.parse((ROOT / "cancer.py").read_text(encoding="utf-8"))
    names = {t.id: n.value for n in tree.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    step, orgs = ast.literal_eval(names["STEP"]), ast.literal_eval(names["ORGS"])
    assert step["id"] == "cancer" and set(orgs) == set(ORGS)


@pytest.mark.parametrize("code,mid", [(c, m) for c in ORGS for m in MIDS])
def test_org_check_recomputes(code, mid):
    f = DATA[code][mid]
    rows = raw_rows(f["raw"])
    assert len(rows) == 1
    got, ok = run_check(f["check"], rows)
    assert ok and got == f["value"], (code, mid, got)


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p["id"])
def test_page_sources(page):
    ids = {s["id"] for s in page["sources"]}
    assert all(s["url"].startswith("http") for s in page["sources"])
    used = set()
    for sec in SECTIONS:
        assert page[sec], sec
        for item in page[sec]:
            assert item["src"] and set(item["src"]) <= ids, (sec, item)
            used |= set(item["src"])
    assert used == ids
    assert 6 <= len(page["counts"]) <= 10
    assert {c["verdict"] for c in page["counts"]} <= {"counts", "does not count", "depends"}
    assert {g["kind"] for g in page["gaming"]} <= {"documented", "possible"}
    assert all("?" in g["text"] for g in page["gaming"] if g["kind"] == "possible")


EVIDENCE = [pytest.param(d["evidence"], id=f"{p['id']}:{i}") for p in PAGES for i, d in enumerate(p["differs"]) if "evidence" in d]


@pytest.mark.parametrize("ev", EVIDENCE)
def test_page_evidence_recomputes(ev):
    rows = raw_rows(ev["raw"])
    assert len(rows) == 1
    got, ok = run_check(ev["check"], rows)
    assert ok, (ev["label"], got)
