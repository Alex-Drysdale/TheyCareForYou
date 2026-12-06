"""The hospital scorecard behind the Ask agent: figures only for the organisation actually measured, verdicts computed."""
import json
import pathlib

import pytest

import scorecard as sc
from conftest import ROOT, raw_rows, run_check

IPR_TXT = ROOT.parent / "nof_allocating_resources" / "reference" / "ipr_november_2026.txt"


def by_id(card):
    return {m["metric"]: m for m in card["metrics"]}


def test_registry_has_the_14_access_metrics_plus_corridor():
    ids = [m["id"] for m in sc.registry()["metrics"]]
    assert len(ids) == 15 and len(set(ids)) == 15


@pytest.mark.skipif(not IPR_TXT.exists(), reason="IPR text not available")
def test_registry_england_figures_appear_in_the_ipr():
    text = IPR_TXT.read_text(encoding="utf-8")
    for m in sc.registry()["metrics"]:
        shown = m.get("england_display") or (f"{m['england']:,}" if m["unit"] != "%" else f"{m['england']}%")
        assert shown in text, (m["id"], shown)


def test_sulis_uses_only_its_own_figures():
    c = by_id(sc.scorecard("Sulis"))
    assert c["rtt_18w"]["status"] == "reported" and c["rtt_18w"]["org"] == "G3Z1Q" and c["rtt_18w"]["value"] == 68.2
    assert c["rtt_18w"]["vs_england"] == "better than England"
    assert c["ae_4h"]["status"] == "not reported" and "value" not in c["ae_4h"]      # no A&E; never RUH's figure
    assert c["corridor_ed"]["status"] == "not reported"
    for m in c.values():
        if m.get("status") == "reported" and m["metric"] in ("rtt_18w", "rtt_52w", "ae_4h", "diag_6w", "cancer_fds28", "cancer_62d", "ed_12h", "corridor_ed"):
            assert m["org"] == "G3Z1Q", m


def test_ruh_a_and_e_is_worse_than_england_and_trust_wide():
    a = by_id(sc.scorecard("Royal United Hospital Bath"))["ae_4h"]
    assert a["value"] == 57.7 and a["vs_england"] == "worse than England" and a["whose"].startswith("trust-wide")


def test_area_metrics_are_never_called_the_hospitals_own():
    for h in sc.hospitals():
        for m in sc.scorecard(h["name"])["metrics"]:
            lvl = next(x["level"] for x in sc.registry()["metrics"] if x["id"] == m["metric"])
            if lvl != "provider" and m["status"] == "reported":
                assert "not this hospital's own" in m["whose"], (h["name"], m["metric"])


def test_corridor_is_not_compared_with_an_england_total():
    assert by_id(sc.scorecard("Royal United Hospital Bath"))["corridor_ed"]["vs_england"] is None


def test_ambiguous_name_returns_options():
    r = sc.scorecard("Hospital")
    assert "error" in r and len(r["options"]) > 1


def test_every_reported_figure_with_a_check_recomputes():
    for h in sc.hospitals():
        for m in sc.scorecard(h["name"])["metrics"]:
            if m.get("check"):
                got, ok = run_check(m["check"], raw_rows(m["raw"]))
                assert ok, (h["name"], m["metric"], got, m["check"].get("expect"))


def test_metric_page_tool_returns_cited_sources_only():
    p = sc.metric_page("ae_4h", ["gaming"])
    ids = {s["id"] for s in p["sources"]}
    assert p["gaming"] and all(set(g["src"]) <= ids for g in p["gaming"]) and not any("evidence" in g for g in p["gaming"])
    assert "error" in sc.metric_page("no_such_metric")
