# TheyCareForYou: refined plan

Agreed with Alex in Claude desktop on 2026-12-07. This replaces the scope in `00-decisions.md` where they differ (changes listed below). Claude Code builds from this file.

## What it is now
**Follow the number.** TheyWorkForYou tracks what MPs say. TheyCareForYou tracks what the NHS says about its own performance. It covers one metric at a time, in depth, for **Somerset NHS FT (RH5)** and **Royal United Hospitals Bath (RD1)**.

Each metric gets a **dossier** that follows the number through its chain:
**rule → recording → submission → publication → use** (NHS England board performance report, Oversight Framework league tables, each trust's board performance report). It shows where the story changes between steps.

The ontology is the shared model behind every dossier. It grows with each one, and the overview page shows the data ecosystem it maps.

**Alex is the first user.** A dossier must answer the questions he would come back for:
1. Does the trust's board-paper figure match the official statistic? If not, why?
2. How is this number made: what happens to the patient, what gets recorded where, and which return and publication does it go into?
3. What changed this month, and is it more than the usual month-to-month variation?
4. (Always shown) What can't open data tell you here, and who holds the data that could?

## Decisions (changes to 00-decisions.md)
| Topic | Was | Now |
|---|---|---|
| Product | Plain-English Q&A over all open NHS data | Metric dossiers, plus written gap reports |
| Organisations | South West first | RH5 and RD1 only. RA7 data may stay in the build but gets no dossier |
| Topics for v1 | Access, quality & safety, workforce & money | Three metrics: **RTT 18 weeks**, **A&E 4 hours (with 12-hour waits)**, **cancer 62 days**. Diagnostics is next |
| Chat agent | Public, with email sign-in | **Parked** until after launch. No sign-in, no spend cap, no server |
| Shared answers | Public | Not applicable (no user content) |
| AI use | Chat over tools | **Board-paper agent**: extracts performance claims from trust board papers, matches each to the official figure, drafts gap reports. Alex approves everything |
| Hosting | Hetzner VPS + Cloudflare | Static site on free hosting (Cloudflare Pages or GitHub Pages) |
| Map | Main feature | Kept, small, as a locator. Not the home page |
| 15 metric pages | Product | Raw material for dossiers. No new pages outside dossiers |
| GP, community/MH trusts, South West, NHS organisation explainer | In scope | Parked. The ontology overview page covers part of the explainer |
| Distribution | LinkedIn post | Gap reports published on Substack and LinkedIn. The site holds the version with full sources |
| Build method | Claude Code, Alex reviews daily | Plus Claude Code on a schedule overnight (see below) |
| Estimates | Week-by-week | Milestones with done checks, plus one date rule |

Unchanged: the name, open source, every number traced to raw rows, the model never produces a number, "can't answer" stated honestly.

## Dossier: definition of done
1. **Chain:** every step from rule to use, each linked to its source document. Ontology entries added for each step.
2. **Gap report** (written, Alex's voice): the latest board-paper figure for RH5 and RD1, set against the published statistic. Each gap has a reason from the fixed list: different period, provisional vs revised, scope (site / trust / department types), definition, rounding, or **not yet explained**. Every figure in the text links to its source row.
3. **This month:** the latest value against the range of the previous 12 months.
4. **Can't tell you:** what open data can't answer, and who holds it.
5. Figures recomputed from raw rows, with at least one published figure pinned in a test.

Metric-specific:
- **RTT:** unreported removals = list at start + clock starts − completed pathways − list at end, pinned against NHS England's published figures. First check that the RTT files already held have clock starts and completed pathways by provider.
- **A&E:** the 4-hour figure by department type (type 1 vs all), and 12 hours from arrival, in the same dossier.
- **Cancer:** how breaches on pathways shared between trusts are allocated. Check this in the cancer waiting times guidance.

## Ontology (first version, M1)
Types: `Metric`, `Rule` (definition, clock start/stop), `RecordingEvent`, `Dataset` (return/collection), `Publication` (statistic + file), `Use` (NOF metric, NHSE board report, trust board report), `Organisation`, `BoardClaim`, `Gap` (claim ↔ statistic + reason).
Every node has a source URL. Stored as files in the repo and checked by tests.

## Gap reports: wording rules (go into the template and agent instructions)
- Writing with a voice is fine. Be sharp, have opinions, ask questions **about metrics and NHS England's reporting**.
- About **named trusts**, describe what the numbers and documents show. Never suggest hiding, gaming or misleading unless a documented finding says so. Gaming discussion stays in the general part of each dossier, with documented cases cited.
- "Not yet explained" gaps are written as a question about the data ("we checked period, scope and definition and couldn't reconcile them"), never as a charge.
- Trusts are not contacted by default. Contact a trust only when a report's **main point** rests on an unexplained gap at that trust.
- Every report has a visible corrections link ("Spotted an error, or work at this trust? Tell us"). Fix quickly, and publish any trust response next to the report.
- Agents only propose. Alex approves every claim and every report before it goes live.

## Overnight agents (Claude Code on a schedule)
- `docs/queue.md`: small tasks, each with its own done check.
- One branch per task. Agents never merge, deploy, or mark a board claim approved.
- A task is done only when its tests pass. If they fail, the agent writes down why and moves to the next task.
- Each run ends with a **morning review pack** (`docs/review/YYYY-MM-DD.md`): what changed, claims and drafts waiting for a decision, anything blocked.
- Board papers are collected by hand into `raw/board_papers/` with source URL, date and hash recorded. No scraping at launch.

## Milestones to launch
| # | Milestone | Done when |
|---|---|---|
| M0 | Overnight setup | Scheduled task runs one queue task on a branch and writes a review pack |
| M1 | Ontology structure + dossier template | Types and links defined in one file, tests check it, an empty dossier page renders |
| M2 | RTT parts 1, 3, 4 | Chain fully sourced. Unreported removals computed and pinned in a test |
| M3 | Board-paper agent + RTT gap report | Agent has extracted the RTT claims from 3 months of board papers for RH5 and RD1. Alex has approved or rejected each one. Report drafted and edited |
| M4 | Site public with RTT | Public URL, OSM tiles replaced, libraries self-hosted, "not part of the NHS" footer, attributions, corrections link, no cookies |
| M5 | A&E dossier (with 12-hour waits) | Definition of done met |
| M6 | Cancer 62-day dossier | Definition of done met |
| M7 | Ontology overview page + launch | Overview live, every dossier passes the checklist, first report on Substack, LinkedIn post |

**Date rule:** launch on **2027-01-07** with whatever has passed its check. If M6 isn't done by 2027-01-04, cancer becomes the first post-launch dossier. Nothing half-finished goes public.

**Parking lot:** `docs/parking-lot.md`. Every new idea goes there. Nothing from it is built until the current milestone is done.

## After launch, in order
1. Cancer 62 days (if cut), then **diagnostics** (the step RTT and cancer share).
2. A monthly cycle: refresh data on release days, run the board-paper agent on new board papers, publish a "what changed" report.
3. More dossiers, one at a time, chosen from the NHS England board performance report.
4. Then, from the parking lot: the chat agent over the ontology, more trusts or regions, an automated data refresh.

## Design
Use the "Index" design system in `docs/design-system.md` (tokens in `docs/design/tokens.css`, reference in `docs/design/reference.html`). It fixes colour, type and components, not page structure. Every public page is added to `DESIGN_PAGES` in `tests/test_design_system.py` and `tests/e2e/test_design_layout.py`, and a page isn't done until both pass.

## Still open
- A lawyer review of the gap-report wording template before the LinkedIn post: yes or no?
- Who previews before launch (e.g. one NHS analyst)?
- Substack: a new publication under the TheyCareForYou name, or Alex's own?
- ODS register terms: not needed at launch (codes entered by hand with sources), but needed before adding regions.
- `docs/plan.md` and `CLAUDE.md` to be rewritten to match this file.
