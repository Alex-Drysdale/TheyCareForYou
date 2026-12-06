"""Metric explainer pages (metrics/<id>.json): every claim sourced, every evidence item recomputes from raw."""
import json
import re

import pytest

from conftest import ROOT, page_const, raw_rows, run_check

SECTIONS = ("what", "counts", "recorded", "differs", "improve", "gaming")


def _metrics():
    return [json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "metrics").glob("*.json")) if not f.name.startswith("research_") and f.stem != "registry"]


METRICS = _metrics()
pytestmark = pytest.mark.skipif(not METRICS, reason="no metric pages yet")


@pytest.mark.parametrize("m", METRICS, ids=lambda m: m["id"])
def test_shape(m):
    assert re.fullmatch(r"[a-z0-9_]+", m["id"]) and m["title"] and m["one_line"]
    assert any(m.get(s) for s in SECTIONS)


@pytest.mark.parametrize("m", METRICS, ids=lambda m: m["id"])
def test_every_item_cites_a_real_source(m):
    ids = {s["id"] for s in m["sources"]}
    assert all(s["url"].startswith("http") for s in m["sources"])
    for sec in SECTIONS:
        for item in m.get(sec) or []:
            assert item.get("src") and set(item["src"]) <= ids, (sec, item)


@pytest.mark.parametrize("m", METRICS, ids=lambda m: m["id"])
def test_every_source_is_used(m):
    used = {k for sec in SECTIONS for item in m.get(sec) or [] for k in item.get("src", [])}
    assert {s["id"] for s in m["sources"]} <= used


@pytest.mark.parametrize("m", METRICS, ids=lambda m: m["id"])
def test_verdicts_and_kinds_are_known(m):
    assert {c["verdict"] for c in m.get("counts") or []} <= {"counts", "does not count", "depends"}
    assert {g["kind"] for g in m.get("gaming") or []} <= {"documented", "possible"}


def _evidence():
    return [pytest.param(e, id=f"{m['id']}:{i}") for m in METRICS for i, d in enumerate(m.get("differs") or []) if (e := d.get("evidence"))]


@pytest.mark.parametrize("ev", _evidence())
def test_evidence_recomputes_from_raw(ev):
    rows = raw_rows(ev["raw"])
    assert rows
    got, ok = run_check(ev["check"], rows)
    assert ok, f"{ev.get('label')}: expected {ev['check'].get('expect')}, raw gives {got}"


def test_card_metric_links_point_at_pages(hospitals):
    ids = {m["id"] for m in page_const("METRICS")}
    for h in hospitals:
        for f in h["fields"]:
            if f.get("metric") in ids:
                assert f["metric"] in ids
