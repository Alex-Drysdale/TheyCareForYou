"""lda.json: England figure matches the NHS England IPR (Nov 2026); each ICB's check recomputes from the local rows CSV."""
import json

import pytest

from conftest import ROOT, raw_rows, run_check

D = json.loads((ROOT / "lda.json").read_text(encoding="utf-8"))
ORGS = [k for k in D if k != "_meta"]
CSV = "raw/lda/lda_local_rows.csv"
MAIN = "Current inpatients with the longest lengths of stay"
IPR_SERIES = {"2026-04": 45.4, "2026-05": 44.8, "2026-06": 44.2, "2026-07": 44.7, "2026-08": 44.0, "2026-09": 44.2}


def test_england_matches_ipr():
    assert D["_meta"]["england"]["lda_long_stay"] == D["_meta"]["ipr_england"]["lda_long_stay"] == 44.2


@pytest.mark.parametrize("month,ipr", IPR_SERIES.items())
def test_england_series_recomputes_from_raw(month, ipr):
    rows = raw_rows({"file": CSV, "format": "csv", "find": {"Org code": "England", "Measure": MAIN, "Month": month}})
    got, ok = run_check({"type": "ratio_pct", "num": ["Numerator"], "den": ["Denominator"], "dp": 1, "expect": ipr}, rows)
    assert len(rows) == 1 and ok, (month, got)


def test_org_codes():
    assert set(ORGS) == {"QSL", "QOX", "QUY"}


@pytest.mark.parametrize("code", ORGS)
def test_org_check_recomputes(code):
    f = D[code]["lda_long_stay"]
    rows = raw_rows(f["raw"])
    assert len(rows) == 1
    got, ok = run_check(f["check"], rows)
    assert ok and float(got) == f["value"], (code, got)
