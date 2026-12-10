# Public site: decisions

All decided by Alex on 2026-12-07, in answer to planning questions.

## Why
| Question | Answer |
|---|---|
| What it's for | Portfolio and career, first. Alex is a student. |
| Success in 6 months | Regular users from anywhere (the core goal), regular NHS users, commercial interest |
| Affiliation | Student, no other ties |

## Who and what
| Question | Answer |
|---|---|
| Audiences | NHS staff, pharma, companies working with the NHS, researchers |
| First real users | Alex's LinkedIn audience (people responding to the corridor care post) |
| Region | South West first, growing region by region |
| Topics for v1 | Waiting times & access; quality & safety; workforce & money |
| Hospital medicines data (for pharma) | Not a priority |
| Wider scope | Add GP practices, and community & mental health trusts. Independent hospitals were not chosen. |
| First thing to cut if the month is tight | GP practices |
| Site parts to keep | Map of hospitals, metric explainer pages, provenance graph, hospital scorecards. New: information on the NHS's organisation structure |

## Answers
| Question | Answer |
|---|---|
| Answer shape | A short answer plus a table, each figure linked to its source |
| What users can do with it | Download the data (CSV) |
| When open data can't answer | Say so, and point to where the answer might be (e.g. FOI, restricted data) |
| Commenting on gaming | Keep the metric pages as they are: documented cases cited, anything else phrased as a question |
| Answers about named organisations | Very careful: figures and documented findings only; never suggests a named trust games anything, and users can't push it to |

## Running it
| Question | Answer |
|---|---|
| Who pays for AI answers | Free; email sign-in required to ask |
| Reading a shared answer | Public, no sign-in needed |
| Monthly budget (hosting + AI) | £50–£200 |
| Live by | Within a month (about 2027-01-07) |
| "Launched" means | A public URL and a LinkedIn post announcing it |
| Name | Keep TheyCareForYou |
| Code | Stays open on GitHub |
| Alex's role | Daily: directs and reviews; Claude builds and tests |

## Things Alex wants challenged (in the Claude desktop review)
- Is a month realistic?
- Cost and running it alone
- Portfolio value: what would impress employers most
- Exactly what's being built, the requirements, and how to make it simpler

## Tensions already visible
- **Topics against time:** the architecture plan's phase 1 (03-architecture.md) launches with only the 12 datasets already built (access). Quality & safety and workforce & money in month 1 mean new datasets on top.
- **Region against time:** phase 1 covers Somerset, BaNES and North Somerset; the rest of the South West is phase 2.
- **GP practices:** in scope, but also the first cut. Treat it as post-launch.
- **Old docs:** `docs/plan.md` still says the site is for Alex only, and that going public is a stretch goal. `CLAUDE.md` says hospitals only. Both need updating once the plan is agreed.

## Decisions since the refined plan
| Date | Decision | Why |
|---|---|---|
| 2026-12-10 | **RTT figures leave out rows with no commissioner (`NONC`)** everywhere they're summed: the dossier (`rtt_dossier.py`) and the map card (`rtt.py`). The pinned RD1 September list changes from 42,853 to 42,822. | NHS England's provider summaries leave these rows out; leaving them out matches its published totals exactly. The parked chat server still answers raw-row queries with whatever filters are asked for. |
| 2026-12-10 | Board papers are collected by hand; PDFs, page text and page images stay out of git, with `manifest.json` (URL, date, sha256) committed. | They're the trusts' documents; the manifest lets anyone re-download and check. |
| 2026-12-10 | All 9 RTT board-paper claims approved by Alex (reasons in `somerset_health_map/board_claims/approvals.json`). | Reviewed against each page. |
| 2026-12-10 | Merge the milestone branches into `main`. | Needed before the site goes public (M4). |
| 2026-12-10 | Gap reports are written without the first person, say near the top that they were drafted with AI and approved by the editor, and end with a "How this was done" provenance section. Replaces "Alex's voice" in 05. | Many reports to come; the aim is clear AI use with every claim well sourced and provenance clear. |
| 2026-12-10 | RTT gap report approved by Alex (`docs/reports/2026-12-rtt-gap-report.md`), including the unreported-removals section. | Reviewed in full. |
| 2026-12-10 | Trust-level unreported removals are shown as counts (Somerset and RUH), with the caveats: derived with NHS England's formula, no published trust figure to check against, transfers count at trust level, single months move around. | Alex approved the report's removals section as written. |
