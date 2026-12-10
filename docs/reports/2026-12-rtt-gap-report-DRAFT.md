<!--
DRAFT for Alex to edit and approve. Not published. Written by Claude in Alex's voice under the wording rules in
docs/planning/05-refined-plan.md: describe what the figures and documents show about named trusts; opinions only
about the metric and NHS England's reporting. Every figure links to its source: a row in the dossier's Sources
table (recomputed from NHS England's files) or a page of a board paper (claims approved by Alex 2026-12-10).
Day counts come from board_claims/*.json (meeting date minus the end of the month reported), worked out in code.
The removals section is held until Alex decides whether to show trust-level removals.
-->

# Waiting lists: what two Somerset-area boards were told, and what the official figures say

*RTT gap report, December 2026 · Somerset NHS Foundation Trust and Royal United Hospitals Bath · DRAFT*

Every month, NHS England publishes the share of each hospital trust's waiting list that has been waiting 18 weeks or less. The standard, set in regulations, is [92%](../../somerset_health_map/site/dossiers/rtt_18w.html#src-standard). These two trusts are at around two-thirds. Somerset was at [63.9%](../../somerset_health_map/site/dossiers/rtt_18w.html#src-rh5-rtt-september-2026) in September 2026 and RUH Bath at [69.6%](../../somerset_health_map/site/dossiers/rtt_18w.html#src-rd1-rtt-september-2026).

The same number also goes to each trust's board, in the papers it reads before its public meeting. I wanted to know whether the boards see the same figure the public does. So I read three months of public board papers from each trust, July to November 2026: eleven documents and about 3,000 pages. I took out every RTT 18-week figure each trust reported about itself, and set each one beside NHS England's published figure for the same trust and month.

## The short answer: the numbers match

All nine figures match NHS England's to the decimal place.

| Board meeting | Figure in the paper | Month | NHS England's figure |
|---|---|---|---|
| Somerset, 14 July | [65.6%](https://www.somersetft.nhs.uk/about-us/wp-content/uploads/sites/148/2026/07/Public-Board-Meeting-on-14-July-2026_FINAL-Boardbook-for-website.pdf#page=140) | May | [65.6%](../../somerset_health_map/site/dossiers/rtt_18w.html#src-rh5-rtt-may-2026) |
| Somerset, 8 September | [65.2%](https://www.somersetft.nhs.uk/about-us/wp-content/uploads/sites/148/2026/09/Public-Board-Meeting-on-8-September-2026_FINAL-Boardbook_Part1-1.pdf#page=143) | June | [65.2%](../../somerset_health_map/site/dossiers/rtt_18w.html#src-rh5-rtt-june-2026) |
| Somerset, 8 September | [64.9%](https://www.somersetft.nhs.uk/about-us/wp-content/uploads/sites/148/2026/09/Public-Board-Meeting-on-8-September-2026_FINAL-Boardbook_Part1-1.pdf#page=137) | July | [64.9%](../../somerset_health_map/site/dossiers/rtt_18w.html#src-rh5-rtt-july-2026) |
| Somerset, 10 November | [64.1%](https://www.somersetft.nhs.uk/about-us/wp-content/uploads/sites/148/2026/11/Public-Board-Meeting-on-10-November-2026_FINAL-Boardbook-for-website-Part-1.pdf#page=230) | August | [64.1%](../../somerset_health_map/site/dossiers/rtt_18w.html#src-rh5-rtt-august-2026) |
| Somerset, 10 November | [63.9%](https://www.somersetft.nhs.uk/about-us/wp-content/uploads/sites/148/2026/11/Public-Board-Meeting-on-10-November-2026_FINAL-Boardbook-for-website-Part-1.pdf#page=224) | September | [63.9%](../../somerset_health_map/site/dossiers/rtt_18w.html#src-rh5-rtt-september-2026) |
| RUH, 2 July | [71.1%](https://www.ruh.nhs.uk/about/trustboard/2026_07/documents/2026_07_02_BSW_Hospitals_Group_Board_PUBLIC_Agenda_and_Papers.pdf#page=146) | May | [71.1%](../../somerset_health_map/site/dossiers/rtt_18w.html#src-rd1-rtt-may-2026) |
| RUH, 3 September | [70.4%](https://www.ruh.nhs.uk/about/trustboard/2026_09/documents/2026_09_03_BSW_Hospitals_Group_Board_PUBLIC_Agenda_and_Papers.pdf#page=108) | June | [70.4%](../../somerset_health_map/site/dossiers/rtt_18w.html#src-rd1-rtt-june-2026) |
| RUH, 3 September (reading room) | [70.4%](https://www.ruh.nhs.uk/about/trustboard/2026_09/documents/2026_09_03_BSW_Hospitals_Group_Board_PUBLIC_Reading_Room.pdf#page=424) | June | [70.4%](../../somerset_health_map/site/dossiers/rtt_18w.html#src-rd1-rtt-june-2026) |
| RUH, 5 November | [70.1%](https://www.ruh.nhs.uk/about/trustboard/2026_11/documents/2026_11_05_BSW_Hospitals_Group_Board_PUBLIC_Agenda_and_Papers.pdf#page=68) | August | [70.1%](../../somerset_health_map/site/dossiers/rtt_18w.html#src-rd1-rtt-august-2026) |

There's no gap to explain for either trust. That's worth saying plainly. These figures reach the board in the same form that NHS England later publishes.

One detail shows how close the two are. Somerset's board saw September's figure on 10 November, two days before NHS England published it. The trust's own figure was 63.9%, and the published figure was 63.9%.

## What is different: how old the number is, and how clearly it's labelled

The figures match, but the board isn't looking at last month. Taking the latest figure in each paper:

- **Somerset**'s board saw data 44, 39 and 41 days after the end of the month it described.
- **RUH**'s board saw data 32 days old in July, then 65 and 66 days old at its September and November meetings.

The papers don't always say which month a figure is for. Somerset's July paper gives its RTT figure as ["current performance"](https://www.somersetft.nhs.uk/about-us/wp-content/uploads/sites/148/2026/07/Public-Board-Meeting-on-14-July-2026_FINAL-Boardbook-for-website.pdf#page=140). Only the rest of the paper shows that "current" means May. RUH's September reading room has a committee reviewing ["the July Integrated Performance Report"](https://www.ruh.nhs.uk/about/trustboard/2026_09/documents/2026_09_03_BSW_Hospitals_Group_Board_PUBLIC_Reading_Room.pdf#page=424). The RTT figure in it is June's.

None of this is wrong. RTT data takes time to validate, and NHS England itself publishes each month about six weeks after it ends. But it means a board meeting in September may be looking at June or July. A reader of the papers has to work out which month they're looking at. I think every figure in a board paper should carry its month next to it.

## A trap for anyone reading RUH's papers

RUH now reports through the BSW Hospitals Group Board, alongside Great Western Hospitals (GWH) and Salisbury. The group papers put the three trusts side by side, and Salisbury is abbreviated "SFT". To anyone in Somerset, SFT means Somerset NHS Foundation Trust.

In the November papers, one sentence says ["RTT performance reduced to 69.6%"](https://www.ruh.nhs.uk/about/trustboard/2026_11/documents/2026_11_05_BSW_Hospitals_Group_Board_PUBLIC_Agenda_and_Papers.pdf#page=256). That's Salisbury's August figure. It happens to equal RUH's own September figure exactly. Read carelessly, it looks like a perfect match for the wrong trust. RUH's figure for August, in the same pack, is [70.1%](https://www.ruh.nhs.uk/about/trustboard/2026_11/documents/2026_11_05_BSW_Hospitals_Group_Board_PUBLIC_Agenda_and_Papers.pdf#page=68). I left out seven figures from the group papers because they belonged to GWH or Salisbury, or to a single specialty. They're listed with my reasons in the [dossier's data](../../somerset_health_map/board_claims/RD1_rtt_18w.json).

## Where the story does change: England's own figure

The one place two versions of a figure appear is at the national level, in how NHS England reports England as a whole. Add up the trusts that submitted data for September 2026, and England is [65.9%](../../somerset_health_map/site/dossiers/rtt_18w.html#src-england-rtt-september-2026). NHS England's headline, the figure in its board performance report, is [65.8%](../../somerset_health_map/site/dossiers/rtt_18w.html#src-overview), because it includes estimates for trusts that didn't submit. That's a reasonable method, and NHS England says it's using it. But it means "England's figure" depends on which of NHS England's own files you open.

## [HELD until Alex decides] Patients who leave the list without being counted

*Alex wants to understand these figures before deciding whether to show them. Draft text below for when that's settled.*

Some patients leave the waiting list without a recorded treatment or decision. NHS England calls them unreported removals. It publishes the number for England only, and works it out as the list at the start of the month, plus new clock starts, minus completed pathways, minus the list at the end. Applying NHS England's own formula to each trust's published rows gives, for September 2026, [1,742](../../somerset_health_map/site/dossiers/rtt_18w.html#src-rh5-rtt-september-2026) at Somerset and [3,364](../../somerset_health_map/site/dossiers/rtt_18w.html#src-rd1-rtt-september-2026) at RUH. The formula matches NHS England's published England total in every one of the last 12 months, but there's no published trust figure to check these against. Open data can't say why a patient left the list.

## How this was done

- **Board papers:** the trusts' public board papers, downloaded by hand from each trust's website. Each file's address and fingerprint (sha256) are recorded, so anyone can check they have the same document.
- **Board figures:** each figure was taken word for word from its page and checked against the PDF's text. Every one was reviewed against its page and approved by me.
- **Official figures:** recomputed from NHS England's monthly provider files, leaving out rows with no commissioner, as NHS England's own provider summaries do. They're pinned against NHS England's published spreadsheets in automated tests.
- **The full chain** of rules, recording, submission, publication and use is in the [RTT dossier](../../somerset_health_map/site/dossiers/rtt_18w.html), with sources for every step.

*Spotted an error, or work at one of these trusts? [Tell us](https://github.com/Alex-Drysdale/TheyCareForYou/issues). Corrections are made quickly, and any response from a trust is published next to this report.*
