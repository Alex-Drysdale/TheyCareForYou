"""ambulance.json: England reproduces the IPR (Cat 2 mean 00:32:45, mean 999 call answer 8 s); SWAST recomputes from raw rows."""
import ast
import json

import pytest

from conftest import ROOT, raw_rows, run_check

D = json.loads((ROOT / "ambulance.json").read_text(encoding="utf-8")) if (ROOT / "ambulance.json").exists() else None
pytestmark = pytest.mark.skipif(D is None, reason="ambulance.json not built")
ORGS = [k for k in (D or {}) if k != "_meta"]
ENG = {"file": "raw/ambulance/ambulance_local_rows.csv", "format": "csv", "find": {"Org Code": "Eng", "Year": "2026", "Month": "10"}}


def test_england_matches_ipr():
    m = D["_meta"]
    assert m["england"]["amb_cat2"] == m["ipr_england"]["amb_cat2"] == 1965
    assert m["england_display"]["amb_cat2"] == "00:32:45"
    assert m["england"]["amb_999"] == m["ipr_england"]["amb_999"] == 8


def test_england_means_recompute_from_totals():
    (r,) = raw_rows(ENG)
    assert round(int(r["A30"]) / int(r["A10"])) == int(r["A31"]) == 1965
    assert round(int(r["A2"]) / int(r["A1"])) == int(r["A3"]) == 8


def test_swast_present():
    assert ORGS == ["RYF"]


@pytest.mark.parametrize("mid", ["amb_cat2", "amb_999"])
@pytest.mark.parametrize("org", ORGS)
def test_org_check_recomputes(org, mid):
    f = D[org][mid]
    rows = raw_rows(f["raw"])
    assert len(rows) == 1
    got, ok = run_check(f["check"], rows)
    assert ok, (org, mid, got)
    assert round(f["num"] / f["den"]) == f["value"]


def test_step_is_literal():
    tree = ast.parse((ROOT / "ambulance.py").read_text(encoding="utf-8"))
    step = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "STEP")
    assert step["id"] == "ambulance" and all((ROOT / p).exists() for p in step["inputs"] + step["outputs"])
