# Queue

Small tasks, each with its own done check. A task is done only when its check passes. Status: todo / doing / done / parked (with why).

## M1: ontology + dossier template (branch m1-ontology): done 2026-12-08
| Task | Done check | Status |
|---|---|---|
| Define the ontology types and links in one file | `tests/test_ontology.py` passes: every type from the plan exists, every node has a source URL, every link points to a real node of an allowed type | done |
| Empty dossier page renders from the template | `build.py` writes `site/dossiers/<id>.html`; it's listed in DESIGN_PAGES in both design test files, and both pass | done |

## M2: RTT dossier parts 1, 3, 4 (branch m2-rtt): done 2026-12-08
| Task | Done check | Status |
|---|---|---|
| Chain: rule → recording → submission → publication → use, each step sourced | Every chain step is an ontology node with an official source URL that was read; the test checks all five steps are present and sourced | done (13 nodes) |
| This month: latest RTT 18-week % vs previous 12 months for RH5 and RD1 | Recomputed from raw provider files; one month pinned against NHS England's published figure | done (Aug 2026 pinned for both trusts) |
| Can't tell you | Box on the page, naming who holds the data | done |
| Unreported removals for RH5 and RD1 | Computed with NHS England's formula; NHS England's published figure pinned | done (England, all 12 months, pinned; NHS England doesn't publish trust figures) |

## M3 groundwork (branch m3-groundwork): done 2026-12-08
| Task | Done check | Status |
|---|---|---|
| Board-paper claim format | `board_claims/FORMAT.md`, a validator and `tests/test_board_claims.py`; `approved` only by Alex | done |
| Extraction prompt | `board_claims/extract_prompt.md` follows the wording rules; no claims extracted from real papers | done |

## Next (for tomorrow night)
| Task | Done check | Status |
|---|---|---|
| M3: Alex collects 3 months of board papers for RH5 and RD1 into `raw/board_papers/` with `manifest.json` | Manifest has 6 papers with URL, date, sha256; a test checks each file's hash | done 2026-12-10 (11 PDFs, 3 meetings per trust; PDFs not in git) |
| M3: run the extraction prompt on each paper; write `board_claims/RH5_rtt_18w.json`, `RD1_rtt_18w.json` | Every claim passes `board_claims.problems()`; all `pending`; each quote found in the PDF text | done 2026-12-10 (RH5 5, RD1 4; 7 non-RUH figures in the group papers listed as excluded) |
| M3: match claims to the official statistic (period, scope) and propose a gap reason | Every claim has `official` with a dossier source id; gaps use the fixed list; "not yet explained" lists what was checked | done 2026-12-10 (matched in code; all 9 equal the official figure, so no gaps) |
| M3: review page listing pending claims for Alex | A static page in the design system, in DESIGN_PAGES, both design tests pass | done 2026-12-10 (`review/claims.html`, not public; page images made locally) |
| M0: scheduled overnight run | A scheduled task runs one queue task on a branch and writes a review pack | todo (needs Alex to set up the schedule) |
| M3: draft the RTT gap report for Alex to approve | Wording rules in CLAUDE.md; every figure sourced; corrections link | done 2026-12-10: approved by Alex (`docs/reports/2026-12-rtt-gap-report.md`), removals section included |
| Decide: should `rtt.py` (map card) leave out NONC rows too? | Alex decides; if yes, the pinned RD1 total changes from 42,853 to 42,822 | done 2026-12-10 (Alex: leave them out; recorded in 00-decisions.md) |

## M4: one platform in the design system (branch m4-platform)
| Task | Done check | Status |
|---|---|---|
| Shared shell: one nav (Home, Performance metrics, Reports) and footer on every page | Every page in site/ has the nav with one current item; `tests/test_platform.py` | done 2026-12-10 |
| Front page | In DESIGN_PAGES, both design tests pass; its figure counted from the claim files | first version 2026-12-10; Alex to react |
| Performance metrics page listing the dossiers | In DESIGN_PAGES; links resolve | done 2026-12-10 |
| Report pages from the approved markdown | Words identical to the approved file; every linked figure has data-source; only approved reports published | done 2026-12-10 |
| Restyle the provenance graph into the design system, as a page in site/ | Cytoscape and dagre self-hosted (nothing loaded from other sites); DESIGN_PAGES; both design tests | todo |
| Rebuild the old metric pages (17 in the parked map app) | Alex decides: restyle as pages, or replace with dossiers over time | waiting on Alex |
| Self-host the Inter font | Font files in site/assets; no font CDN | todo |
| Hosting | Alex decides (Cloudflare Pages, or DigitalOcean App Platform / Spaces); public URL serves site/ | waiting on Alex |
