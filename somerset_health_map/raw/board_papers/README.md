# Board papers

Collected **by hand** (no scraping), one file per paper, keeping the filename from the download link so each file traces back to its URL.

The PDFs are **not in git** (about 160 MB of the trusts' documents). `manifest.json` is: it records each file's URL, download date and sha256, so anyone can re-download and check. `tests/test_board_papers.py` checks every held file against its hash.

For each paper, add an entry to `manifest.json` in this folder:

```json
{"papers": [
  {"path": "raw/board_papers/RH5_2026-11-05_performance-report.pdf", "trust": "RH5",
   "title": "Integrated performance report", "meeting_date": "2026-11-05",
   "url": "https://...", "page_url": "https://www.somersetft.nhs.uk/about-us/about-us/our-leadership-and-governance/trust-board-sub-committees/trust-board-meetings/",
   "downloaded": "2026-12-09", "sha256": "..."}
]}
```

Where to find them:
- Somerset NHS FT: https://www.somersetft.nhs.uk/about-us/about-us/our-leadership-and-governance/trust-board-sub-committees/trust-board-meetings/
- RUH Bath: https://www.ruh.nhs.uk/about/trustboard/index.asp

M3 needs three months of papers for each trust. The extraction prompt is `board_claims/extract_prompt.md`, and the claim format is `board_claims/FORMAT.md`.

**RUH's papers are BSW Hospitals Group Board papers** covering GWH, RUH and SFT. In them **SFT means Salisbury**, not Somerset. Only figures the page attributes to RUH are used.
