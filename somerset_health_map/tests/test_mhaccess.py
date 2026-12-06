"""mhaccess.json: England figures match the NHS England IPR (Nov 2026); each org's check recomputes from the local rows CSV."""
import json

import pytest

from conftest import ROOT, raw_rows, run_check

D = json.loads((ROOT / "mhaccess.json").read_text(encoding="utf-8"))
ORGS = [k for k in D if k != "_meta"]
METRICS = ["cyp_mh_104w", "adult_mh_paired", "cyp_mh_paired"]


@pytest.mark.parametrize("metric", METRICS)
def test_england_matches_ipr(metric):
    m = D["_meta"]
    assert m["england"][metric] == m["ipr_england"][metric] == {"cyp_mh_104w": 26.9, "adult_mh_paired": 15.2, "cyp_mh_paired": 25.2}[metric]


def test_england_rows_recompute():
    """England proportion = numerator / denominator, from the raw rows (long format: one row per measure)."""
    for metric, (n, d, bd, lvl) in {"cyp_mh_104w": ("MRS09a", "MRS09", "England; Pathway", "d"),
                                    "adult_mh_paired": ("MHS161", "MHS160", "England", "England"),
                                    "cyp_mh_paired": ("MHS112", "MHS110", "England", "England")}.items():
        get = lambda mid: float(raw_rows({"file": "raw/mhaccess/mhaccess_local_rows.csv", "format": "csv",
                                           "find": {"BREAKDOWN": bd, "PRIMARY_LEVEL": lvl, "MEASURE_ID": mid}})[0]["MEASURE_VALUE"])
        assert round(100 * get(n) / get(d), 1) == D["_meta"]["england"][metric]


def test_org_codes():
    assert set(ORGS) == {"QSL", "QOX", "QUY", "RH5", "RVN"}


@pytest.mark.parametrize("code,metric", [(c, m) for c in ORGS for m in METRICS])
def test_org_check_recomputes(code, metric):
    f = D[code][metric]
    rows = raw_rows(f["raw"])
    assert len(rows) == 1
    got, ok = run_check(f["check"], rows)
    assert ok, (code, metric, got)
    assert float(got) == f["value"]
