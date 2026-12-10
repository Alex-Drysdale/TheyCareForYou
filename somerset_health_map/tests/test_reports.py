"""Gap reports (docs/reports/): every dossier link points at a real Sources row; corrections link; drafts stay drafts."""
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
REPORTS = sorted((ROOT.parent / "docs" / "reports").glob("*.md"))
DOSSIER = (ROOT / "site" / "dossiers" / "rtt_18w.html").read_text(encoding="utf-8")


@pytest.mark.parametrize("report", REPORTS, ids=lambda p: p.name)
def test_every_dossier_link_has_a_source_row(report):
    text = report.read_text(encoding="utf-8")
    ids = re.findall(r"rtt_18w\.html#src-([a-z0-9-]+)", text)
    assert ids, "a report links its figures to the dossier's Sources rows"
    for i in ids:
        assert f'id="src-{i}"' in DOSSIER, i


@pytest.mark.parametrize("report", REPORTS, ids=lambda p: p.name)
def test_report_has_corrections_link_and_no_charges(report):
    text = report.read_text(encoding="utf-8")
    assert "Spotted an error" in text and "github.com/Alex-Drysdale/TheyCareForYou/issues" in text
    body = re.sub(r"<!--.*?-->", "", text, flags=re.S).lower()
    for word in ("hiding", "gaming", "misleading", "manipulat", "fiddl", "cover up", "cover-up"):
        assert word not in body, word


@pytest.mark.parametrize("report", [r for r in REPORTS if "DRAFT" in r.name], ids=lambda p: p.name)
def test_drafts_are_marked_and_not_approved(report):
    text = report.read_text(encoding="utf-8")
    assert "DRAFT" in text.split("\n## ")[0]
    assert "Approved by Alex" not in text


@pytest.mark.parametrize("report", REPORTS, ids=lambda p: p.name)
def test_report_is_impersonal_and_says_it_was_written_with_ai(report):
    text = report.read_text(encoding="utf-8")
    body = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    first_person = re.findall(r"\b(I|I've|I'm|I'd|my|me|we|our|us)\b", re.sub(r"\[[^\]]*\]\([^)]*\)", "", body))
    assert not first_person, f"first person in {report.name}: {first_person[:5]}"
    top = body.split("\n## ")[0]
    assert "drafted with AI" in top, "say near the top that the report was drafted with AI"
    assert "## How this was done" in body
