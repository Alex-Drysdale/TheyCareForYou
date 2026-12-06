"""Function tests: small pure functions, no network, no server."""
import json

import ae
import complaints
import estate
import lineage
import rtt


# ---- rtt.py
def test_rtt_summarise_basic():
    bins = [0] * 105
    bins[0], bins[17], bins[18], bins[60] = 50, 30, 15, 5   # 80 within 18 weeks, 5 over 52
    s = rtt.summarise(bins)
    assert s["total"] == 100 and s["pct18"] == 80.0 and s["over52"] == 5


def test_rtt_median_interpolates_inside_the_week():
    bins = [0] * 105
    bins[2] = 10  # everyone in week 2 -> median half way through it
    assert rtt.summarise(bins)["median"] == 2.5


def test_rtt_summarise_empty_is_none():
    assert rtt.summarise([0] * 105) is None


def test_rtt_bins_are_the_105_week_columns():
    assert len(rtt.BINS) == 105 and rtt.BINS[0] == "Gt 00 To 01 Weeks SUM 1" and rtt.BINS[-1] == "Gt 104 Weeks SUM 1"


# ---- ae.py
def _ae_row(**over):
    keys = ["A&E attendances Type 1", "A&E attendances Type 2", "A&E attendances Other A&E Department",
            "A&E attendances Booked Appointments Type 1", "A&E attendances Booked Appointments Type 2",
            "A&E attendances Booked Appointments Other Department", "Attendances over 4hrs Type 1", "Attendances over 4hrs Type 2",
            "Attendances over 4hrs Other Department", "Attendances over 4hrs Booked Appointments Type 1",
            "Attendances over 4hrs Booked Appointments Type 2", "Attendances over 4hrs Booked Appointments Other Department",
            "Patients who have waited 4-12 hs from DTA to admission", "Patients who have waited 12+ hrs from DTA to admission",
            "Emergency admissions via A&E - Type 1", "Emergency admissions via A&E - Type 2",
            "Emergency admissions via A&E - Other A&E department", "Other emergency admissions"]
    r = {k: "0" for k in keys}
    r.update({"Org name": "TEST TRUST"}, **over)
    return r


def test_ae_four_hour_uses_all_types():
    r = _ae_row(**{"A&E attendances Type 1": "800", "A&E attendances Other A&E Department": "200",
                   "Attendances over 4hrs Type 1": "300", "Attendances over 4hrs Other Department": "0"})
    s = ae.summary(r)
    assert s["attendances"] == 1000 and s["pct4h"] == 70.0      # 1 - 300/1000
    assert s["pct4h_type1"] == 62.5                             # 1 - 300/800


def test_ae_no_attendances_gives_none():
    assert ae.summary(_ae_row())["pct4h"] is None


def test_ae_number_parser_tolerates_blanks():
    assert ae.n("") == 0 and ae.n("12") == 12 and ae.n(None) == 0


# ---- complaints.py
def test_complaints_outcome_counts():
    o = complaints.outcome("10", "8", "2", "3", "3")
    assert o == {"new": 10, "resolved": 8, "upheld": 2, "partly": 3, "not_upheld": 3}


def test_complaints_blank_is_zero():
    assert complaints.n("") == 0 and complaints.n("4.0") == 4


# ---- estate.py
def test_categorise_picks_first_listed_role():
    assert estate.categorise({"RO198"}) == ("NHS-run", "NHS trust site")
    assert estate.categorise({"RO198", "RO317"}) == ("NHS-run", "Community diagnostic centre")  # CDC is listed before trust site


def test_categorise_drops_unlisted_and_non_nhs_roles():
    for role in ("RO182", "RO76", "RO269", "RO221"):  # pharmacy, GP, care home, school
        assert estate.categorise({role}) is None


def test_legal_status_reads_the_legal_end_date():
    assert estate.legal_status({"Date": [{"Type": "Operational", "Start": "1991-04-01"},
                                         {"Type": "Legal", "Start": "1991-04-01", "End": "2020-03-31"}]}) == "legally closed 2020-03-31"
    assert estate.legal_status({"Date": [{"Type": "Legal", "Start": "2020-04-01"}]}) == "active"


# ---- lineage.py
def test_steps_are_read_without_running_scripts():
    ids = {s["id"] for s in lineage.steps()}
    assert {"estate", "outcodes", "rtt", "ae", "complaints", "mh", "build", "chat"} <= ids


def test_rule_node_finds_variable_and_counts_entries():
    n = lineage.rule_node("build.py:HOSPITALS")
    assert n["type"] == "rule" and n["entries"] == 26 and n["line"] > 0 and not n.get("missing")


def test_rule_node_flags_missing_variable():
    assert lineage.rule_node("build.py:NO_SUCH_THING")["missing"] is True


def test_file_stats_counts_csv_rows(tmp_path, monkeypatch):
    (tmp_path / "x.csv").write_text("a,b\n1,2\n3,4\n", encoding="utf-8")
    monkeypatch.setattr(lineage, "HERE", tmp_path)
    st = lineage.file_stats("x.csv")
    assert st["rows"] == 2 and st["columns"] == 2 and len(st["sha256"]) == 12


def test_file_stats_missing_file(tmp_path, monkeypatch):
    monkeypatch.setattr(lineage, "HERE", tmp_path)
    assert lineage.file_stats("nope.json") == {"exists": False}
