# Plan

Check every feature against this before starting it. Full detail: `docs/planning/05-refined-plan.md` (agreed 2026-12-07). Where this file and that one differ, 05 wins.

## What it is

**Follow the number.** TheyCareForYou tracks what the NHS says about its own performance. It covers one metric at a time, in depth, for **Somerset NHS FT (RH5)** and **Royal United Hospitals Bath (RD1)**.

Each metric gets a **dossier** that follows the number through its chain: **rule → recording → submission → publication → use** (the NHS England board performance report, Oversight Framework league tables, each trust's board performance report). It shows where the story changes between steps. The **ontology** is the shared model behind every dossier, and grows with each one.

## Who it is for

Alex first. A dossier must answer:
1. Does the trust's board-paper figure match the official statistic? If not, why?
2. How is this number made, and which return and publication does it go into?
3. What changed this month, and is it more than the usual variation?
4. (Always shown) What can't open data tell you, and who holds the data that could?

Then the public, through gap reports on Substack and LinkedIn, with the full-source version on the site.

## In scope until launch (2027-01-07)

- Dossiers: **RTT 18 weeks**, **A&E 4 hours with 12-hour waits**, **cancer 62 days**. Diagnostics is next.
- RH5 and RD1 only. RA7 data may stay in the build, without a dossier.
- A board-paper agent that extracts claims and drafts gap reports. Alex approves everything.
- A static site on free hosting, in the "Index" design system (`docs/design-system.md`).

## Parked (see `docs/parking-lot.md`)

The chat agent (no sign-in, spend cap or server), GP practices, community and mental health trusts, the rest of the South West, the NHS organisation explainer, new metric pages outside dossiers.

## Milestones

| # | Milestone | Done when |
|---|---|---|
| M0 | Overnight setup | A scheduled run does one queue task on a branch and writes a review pack |
| M1 | Ontology + dossier template | Types and links in one file, checked by tests; an empty dossier page renders and passes both design tests |
| M2 | RTT parts 1, 3, 4 | Chain fully sourced; unreported removals computed and pinned in a test |
| M3 | Board-paper agent + RTT gap report | RTT claims extracted from 3 months of board papers for RH5 and RD1; Alex has approved or rejected each; report drafted |
| M4 | Site public with RTT | Public URL, OSM tiles replaced, libraries self-hosted, footer, attributions, corrections link, no cookies |
| M5 | A&E dossier | Definition of done met |
| M6 | Cancer 62-day dossier | Definition of done met |
| M7 | Ontology overview + launch | Overview live, every dossier passes the checklist, first report out |

**Date rule:** launch on 2027-01-07 with whatever has passed its check. If M6 isn't done by 2027-01-04, cancer moves to after launch. Nothing half-finished goes public.

## Dossier: definition of done

1. **Chain:** every step from rule to use, linked to its source document, with ontology entries.
2. **Gap report:** latest board-paper figure for RH5 and RD1 against the published statistic, each gap given a reason from the fixed list (different period, provisional vs revised, scope, definition, rounding, not yet explained). Every figure links to its source row.
3. **This month:** latest value against the previous 12 months' range.
4. **Can't tell you:** what open data can't answer, and who holds it.
5. Figures recomputed from raw rows, with at least one published figure pinned in a test.
