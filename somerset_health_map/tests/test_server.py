"""Integration tests against a running chat_server.py (started by the `server` fixture)."""
import os
import urllib.error
import urllib.request

import pytest

from conftest import get_json, post_json


def tool(server, name, **args):
    return post_json(server + "/api/tool", {"name": name, "args": args})


def test_status_lists_datasets(server):
    st = get_json(server + "/api/status")
    ids = {d["dataset"] for d in st["datasets"]}
    assert {"rtt", "ae", "mhsds", "map_places", "area_sites"} <= ids
    assert "ods_roles" not in ids


def test_rtt_ruh_bath_waits(server):
    code, r = tool(server, "wait_distribution", filters=[
        {"column": "Provider Org Code", "op": "==", "value": "RD1"},
        {"column": "RTT Part Type", "op": "==", "value": "Part_2"},
        {"column": "Treatment Function Code", "op": "==", "value": "C_999"}])
    assert code == 200 and r["patients"] == 42853 and r["within_18_weeks_pct"] == 69.56


def test_ae_england_october(server):
    code, r = tool(server, "ae_performance", filters=[{"column": "Month", "op": "==", "value": "October-2026"}])
    assert code == 200 and round(r["overall"]["pct_within_4h"], 1) == 74.0


def test_ae_refuses_mixed_months(server):
    code, r = tool(server, "ae_performance")
    assert code == 400 and "months" in r["error"]


def test_mhsds_check_value(server):
    code, r = tool(server, "preview_rows", dataset="mhsds", filters=[
        {"column": "BREAKDOWN", "op": "==", "value": "England"}, {"column": "MEASURE_ID", "op": "==", "value": "MHS107b"}])
    assert code == 200 and r["rows"][0][-1] == "9.520216"


def test_mhsds_warns_when_mixing_measures(server):
    code, r = tool(server, "group_aggregate", dataset="mhsds", group_by=["PRIMARY_LEVEL"], value_column="VALUE",
                   filters=[{"column": "PRIMARY_LEVEL", "op": "in", "value": ["QSL", "QOX"]}])
    assert code == 200 and r["warning"]


def test_area_sites_are_nhs_run_only(server):
    code, r = tool(server, "unique_values", dataset="area_sites", column="tier")
    assert code == 200 and [v["value"] for v in r["values"]] == ["NHS-run"]


def test_wrong_column_points_to_the_right_dataset(server):
    code, r = tool(server, "unique_values", dataset="rtt", column="MEASURE_NAME")
    assert code == 400 and "mhsds" in r["error"]


def test_unknown_tool_is_an_error(server):
    code, r = post_json(server + "/api/tool", {"name": "drop_tables", "args": {}})
    assert code == 400


@pytest.mark.parametrize("path", ["/.secrets/openrouter_key", "/%2Esecrets/openrouter_key", "/raw/../.secrets/openrouter_key", "/.gitignore"])
def test_hidden_files_are_never_served(server, path):
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(server + path, timeout=10)
    assert e.value.code == 404


@pytest.mark.parametrize("path", ["/", "/index.html", "/lineage.json", "/raw/rtt_rows.csv", "/raw/estate_relationships.json"])
def test_public_files_are_served(server, path):
    assert urllib.request.urlopen(server + path, timeout=30).status == 200


@pytest.mark.skipif(os.environ.get("RUN_LLM_TESTS") != "1", reason="calls the AI and costs money; set RUN_LLM_TESTS=1")
def test_chat_answers_with_tools(server):
    code, r = post_json(server + "/api/chat", {"messages": [{"role": "user", "content": "How many patients are waiting at RD1 in total (all specialties)?"}]})
    assert code == 200 and r["steps"] and "42,853" in r["reply"].replace(" ", "")


def test_scorecard_tool_for_sulis(server):
    code, r = tool(server, "hospital_scorecard", hospital="Sulis Hospital Bath")
    assert code == 200 and r["provider_code"] == "G3Z1Q"
    ae = next(m for m in r["metrics"] if m["metric"] == "ae_4h")
    assert ae["status"] == "not reported"


def test_metric_page_tool(server):
    code, r = tool(server, "metric_page", metric_id="corridor_ed", sections=["gaming"])
    assert code == 200 and r["gaming"] and r["sources"]


@pytest.mark.skipif(os.environ.get("RUN_LLM_TESTS") != "1", reason="calls the AI and costs money; set RUN_LLM_TESTS=1")
def test_agent_answers_sulis_failing_question(server):
    code, r = post_json(server + "/api/chat", {"messages": [{"role": "user", "content": "Why is Sulis hospital failing? Which metrics does it fail on?"}]})
    names = [s.get("tool") or s.get("name") for s in r["steps"]]
    assert code == 200 and "hospital_scorecard" in str(names)
    text = r["reply"]
    assert "68.2" in text and "57.7" not in text   # its own RTT figure; never RUH's A&E figure
