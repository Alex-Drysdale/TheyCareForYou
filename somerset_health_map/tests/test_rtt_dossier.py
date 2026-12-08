"""RTT dossier figures: recomputed from NHS England's monthly files and pinned against NHS England's own published cells."""
import hashlib
import json
import pathlib

import pytest

from ed12h import read_sheet
import rtt_dossier

ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "raw" / "rtt" / "downloads.json").read_text(encoding="utf-8"))
FIG = json.loads((ROOT / "dossier_data" / "rtt_18w_figures.json").read_text(encoding="utf-8"))


def month(org, label):
    d = FIG["orgs"][org]
    return next(x for x in d["history"] + [d["latest"]] if x["period"] == label)


@pytest.mark.parametrize("f", MANIFEST["files"] + MANIFEST["published_summaries"], ids=lambda f: f["path"].split("/")[-1])
def test_raw_file_matches_its_recorded_hash(f):
    assert hashlib.sha256((ROOT / f["path"]).read_bytes()).hexdigest() == f["sha256"]


def test_manifest_records_url_and_download_date():
    for f in MANIFEST["files"] + MANIFEST["published_summaries"]:
        assert f["url"].startswith("https://www.england.nhs.uk/statistics/wp-content/uploads/")
        assert f["downloaded"] >= "2026-12-05"


def test_thirteen_consecutive_months():
    periods = [f["period"] for f in MANIFEST["files"]]
    assert periods[0] == "RTT-September-2025" and periods[-1] == "RTT-September-2026" and len(periods) == 13
    for org in ("RH5", "RD1"):
        assert len(FIG["orgs"][org]["history"]) == 12


def published(name, sheet, org, column):
    rows = read_sheet(ROOT / "raw" / "rtt" / name, sheet)
    head = rows[13]
    row = next(r for r in rows if len(r) > 4 and r[2] == org and r[4] == "C_999")
    return row[head.index(column)]


INCOMPLETE_AUG = "Incomplete-Provider-Aug26-XLSX-9M-vjgRdG.xlsx"
NEW_AUG = "New-Periods-Provider-Aug26-XLSX-390K-vjgRdG.xlsx"
NEW_SEP = "New-Periods-Provider-Sep26-XLSX-K-ojyW5x.xlsx"


@pytest.mark.parametrize("org,total,within,pct", [("RH5", 55374, 35493, 64.1), ("RD1", 43127, 30231, 70.1)])
def test_august_matches_nhs_englands_provider_summary(org, total, within, pct):
    """Pinned: NHS England, Incomplete Provider Aug26, published 8 October 2026."""
    m = month(org, "Aug 2026")
    assert int(published(INCOMPLETE_AUG, "Provider", org, "Total number of incomplete pathways")) == total == m["list"] == m["binned"]
    assert int(published(INCOMPLETE_AUG, "Provider", org, "Total within 18 weeks")) == within == m["within18"]
    assert round(100 * float(published(INCOMPLETE_AUG, "Provider", org, "% within 18 weeks")), 1) == pct == m["value"]


@pytest.mark.parametrize("org,label,name,starts", [("RH5", "Aug 2026", NEW_AUG, 12687), ("RD1", "Aug 2026", NEW_AUG, 10759),
                                                    ("RH5", "Sep 2026", NEW_SEP, 14291), ("RD1", "Sep 2026", NEW_SEP, 12187)])
def test_clock_starts_match_nhs_englands_new_periods_summary(org, label, name, starts):
    col = "Number of new RTT clock starts during the month"
    assert int(published(name, "Provider", org, col)) == starts == month(org, label)["starts"]


@pytest.mark.parametrize("org", ["RH5", "RD1", "ENGLAND"])
def test_removals_identity(org):
    d = FIG["orgs"][org] if org != "ENGLAND" else FIG["england_series"]
    for x in d["removals"]:
        assert x["removals"] == x["list_start"] + x["starts"] - x["completed"] - x["list"]
    prev = None
    for x in d["history"] + [d["latest"]]:
        if prev is not None:
            assert x["list_start"] == prev, x["period"]
        prev = x["list"]


def test_latest_figures_pinned():
    """RTT September 2026, published 12 November 2026. Recomputed from raw rows."""
    assert month("RH5", "Sep 2026")["value"] == 63.9 and month("RD1", "Sep 2026")["value"] == 69.6
    assert month("RH5", "Sep 2026")["removals"] == 1742 and month("RD1", "Sep 2026")["removals"] == 3364


def test_every_figure_has_a_source_row():
    ids = {s["id"] for s in FIG["sources"]}
    for org in ("RH5", "RD1"):
        for x in FIG["orgs"][org]["history"] + [FIG["orgs"][org]["latest"]]:
            assert x["src"] in ids
    for t in FIG["tables"]:
        for r in t["rows"]:
            for c in r:
                if isinstance(c, dict):
                    assert c["src"] in ids


def test_step_is_a_literal():
    import ast
    tree = ast.parse((ROOT / "rtt_dossier.py").read_text(encoding="utf-8"))
    step = next(n for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "STEP")
    assert ast.literal_eval(step.value)["id"] == "rtt_dossier"


def test_england_matches_nhs_englands_published_timeseries_every_month():
    """NHS England publishes unreported removals for England only (RTT Overview Timeseries, Sep26).
    Our sum over every provider's rows must equal its 'without estimates' column for all 12 months."""
    ov = rtt_dossier.overview()
    eng = FIG["england_series"]
    for x in eng["removals"]:
        assert x["removals"] == ov[x["raw_period"]]["rem_raw"], x["period"]
    for x in eng["history"] + [eng["latest"]]:
        assert x["value"] == ov[x["raw_period"]]["pct_raw"], x["period"]
    assert ov["RTT-September-2026"]["rem_raw"] == 377813 and ov["RTT-September-2026"]["rem_est"] == 302409
    assert ov["RTT-September-2026"]["pct_est"] == 65.8   # the figure in NHS England's board report, Nov 2026, p.27


def test_chain_has_all_five_steps_with_official_sources():
    import ontology
    steps = ontology.chain("rtt_18w")
    assert all(steps), [len(s) for s in steps]
    official = ("https://www.england.nhs.uk/", "https://www.gov.uk/", "https://www.legislation.gov.uk/",
                "https://www.somersetft.nhs.uk/", "https://www.ruh.nhs.uk/")
    for nodes in steps:
        for n in nodes:
            assert n["source"]["url"].startswith(official), n["id"]
            assert n.get("what"), n["id"]
    use = steps[-1]
    assert {n["kind"] for n in use} == {"nhse_board_report", "oversight_framework", "trust_board_report"}
    assert {l["to"] for n in use if n["kind"] == "trust_board_report" for l in n["links"] if l["rel"] == "made_by"} == {"org:RH5", "org:RD1"}
