"""ed12h.json: England reproduces the IPR's 10.7% (12 hours from arrival, type 1 & 2); each trust recomputes from the raw rows."""
import ast
import json

import pytest

from conftest import ROOT, raw_rows, run_check

D = json.loads((ROOT / "ed12h.json").read_text(encoding="utf-8")) if (ROOT / "ed12h.json").exists() else None
pytestmark = pytest.mark.skipif(D is None, reason="ed12h.json not built")
ORGS = [k for k in (D or {}) if k != "_meta"]


def test_england_matches_ipr():
    m = D["_meta"]
    assert m["england"]["ed_12h"] == m["ipr_england"]["ed_12h"] == 10.7
    c = m["england_counts"]["ed_12h"]
    assert round(100 * c["num"] / c["den"], 1) == 10.7


def test_england_recomputes_from_local_rows():
    rows = raw_rows({"file": "raw/ed12h/ed12h_local_rows.csv", "format": "csv", "find": {"Organisation Code": "Eng"}})
    got, ok = run_check({"type": "ratio_pct", "num": ["Type 1 & 2 Attendances: Over 12 Hours"],
                         "den": ["Type 1 & 2 Attendances: Total"], "dp": 1, "expect": 10.7}, rows)
    assert len(rows) == 1 and ok, got


def test_all_local_trusts_present():
    assert set(ORGS) == {"RH5", "RD1", "RA7"}


@pytest.mark.parametrize("org", ORGS)
def test_org_check_recomputes(org):
    f = D[org]["ed_12h"]
    rows = raw_rows(f["raw"])
    assert len(rows) == 1
    got, ok = run_check(f["check"], rows)
    assert ok and got == f["value"], (org, got, f["value"])
    assert round(100 * f["num"] / f["den"], 1) == f["value"]


def test_step_is_literal():
    src = (ROOT / "ed12h.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    step = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "STEP")
    assert step["id"] == "ed12h" and all((ROOT / p).exists() for p in step["inputs"] + step["outputs"])
