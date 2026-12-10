"""Board papers collected by hand for M3: the manifest is complete and every file matches its recorded sha256."""
import hashlib
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DIR = ROOT / "raw" / "board_papers"
MANIFEST = json.loads((DIR / "manifest.json").read_text(encoding="utf-8"))["papers"]
FIELDS = ("path", "trust", "board", "meeting_date", "title", "url", "page_url", "downloaded", "collected_by", "bytes", "sha256")


@pytest.mark.parametrize("p", MANIFEST, ids=lambda p: p["path"].rsplit("/", 1)[-1])
def test_manifest_entry_is_complete(p):
    for k in FIELDS:
        assert p.get(k) not in (None, ""), k
    assert p["trust"] in ("RH5", "RD1")
    assert p["url"].startswith("https://") and p["page_url"].startswith("https://")
    assert p["path"].startswith("raw/board_papers/") and p["url"].endswith(p["path"].rsplit("/", 1)[-1])
    assert len(p["sha256"]) == 64


@pytest.mark.parametrize("p", MANIFEST, ids=lambda p: p["path"].rsplit("/", 1)[-1])
def test_file_matches_its_hash(p):
    f = ROOT / p["path"]
    if not f.exists():
        pytest.skip("PDF not held locally (not in git); re-download from the url and the hash must match")
    assert hashlib.sha256(f.read_bytes()).hexdigest() == p["sha256"]


def test_every_pdf_held_is_in_the_manifest():
    listed = {p["path"] for p in MANIFEST}
    for f in DIR.glob("*.pdf"):
        assert f"raw/board_papers/{f.name}" in listed, f.name


def test_three_meetings_per_trust():
    for trust in ("RH5", "RD1"):
        meetings = {p["meeting_date"] for p in MANIFEST if p["trust"] == trust}
        assert len(meetings) >= 3, (trust, sorted(meetings))
