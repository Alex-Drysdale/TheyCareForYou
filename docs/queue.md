# Queue

Small tasks, each with its own done check. A task is done only when its check passes. Status: todo / doing / done / parked (with why).

## M1: ontology + dossier template (branch m1-ontology)
| Task | Done check | Status |
|---|---|---|
| Define the ontology types and links in one file | `tests/test_ontology.py` passes: every type from the plan exists, every node has a source URL, every link points to a real node of an allowed type | todo |
| Empty dossier page renders from the template | `build.py` writes `site/dossiers/<id>.html`; it's listed in DESIGN_PAGES in both design test files, and both pass | todo |

## M2: RTT dossier parts 1, 3, 4 (branch m2-rtt)
| Task | Done check | Status |
|---|---|---|
| Chain: rule → recording → submission → publication → use, each step sourced | Every chain step is an ontology node with an official source URL that was read; test checks all five steps are present and sourced | todo |
| This month: latest RTT 18-week % vs previous 12 months for RH5 and RD1 | Values recomputed from raw provider files; one month pinned against NHS England's published figure in a test | todo |
| Can't tell you | Box present on the page, naming who holds the data | todo |
| Unreported removals for RH5 and RD1 | Computed from list at start + clock starts − completed − list at end; NHS England's published figure pinned in a test | todo |

## M3 groundwork (branch m3-groundwork)
| Task | Done check | Status |
|---|---|---|
| Board-paper claim format | Schema file plus a test that validates an example claim; `approved` can only be set by Alex (default `pending`) | todo |
| Extraction prompt | Prompt file follows the wording rules; no claims extracted from real papers | todo |
