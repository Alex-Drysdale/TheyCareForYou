# TheyCareForYou: planning handoff

For a planning conversation in Claude desktop, which has access to the project folder. Nothing here has been built yet. Written 2026-12-07.

## Where to look
The project root is the folder containing `CLAUDE.md`.
- **Read first:** this file, then `docs/planning/00-decisions.md` (Alex's answers).
- **For detail, read when needed:** `docs/planning/01` to `04`. They're long (5,000–9,000 words each).
- **The project's current rules and plan:** `CLAUDE.md`, `docs/plan.md`. Both predate the public-site idea.
- **The code,** in `somerset_health_map/`:
  - `chat_server.py`: the chat agent and its tools;
  - `scorecard.py`: hospital verdicts against England;
  - `metrics/`: the explainer pages, with `SCHEMA.md` and `registry.json`;
  - `agent/`: the agent's instructions and skills;
  - one dataset script, such as `diagnostics.py`;
  - `tests/`.
- **Never open `.secrets/`.** It holds an API key.

## How to work with Alex
- This is a conversation to refine the plan, not to build. Don't edit code, run git or download data.
- Ask Alex questions one topic at a time. Give a recommendation each time, not a neutral list.
- **At the end,** write the agreed plan to `docs/planning/05-refined-plan.md`:
  - the decisions, and any changes to `00-decisions.md`;
  - what's in and out of the launch;
  - a week-by-week timeline to launch, each week with a check that shows it's done;
  - what comes after launch, in order;
  - questions still open.

  Claude Code builds from that file, so keep it short and concrete.

## What you're being asked to do
Help Alex refine the plan for a public site and fit it to a timeline. Alex has asked to be challenged on:
1. **Is a month realistic?**
2. **Cost, and running it alone.**
3. **Portfolio value:** what would impress employers most.
4. **The requirements themselves:** exactly what's being built, and how to make it simpler.

Push back. Cutting scope is a good outcome.

## The project in one paragraph
TheyCareForYou is open NHS data for Somerset-area hospitals, with provenance for every number: each figure links back to the published file, and the browser recomputes it from the raw rows. Today it runs only on Alex's laptop (Python, a static page with a Leaflet map, and a local chat server). The code is public on GitHub as Alex-Drysdale/TheyCareForYou. It has:
- a map of 19 NHS-run hospitals, with a card of figures for each;
- 15 metric explainer pages: what each metric is, what counts, how it's recorded, how recording differs, how to improve it, and how it gets gamed (documented cases cited, anything else phrased as a question);
- a provenance graph;
- an "Ask the data" chat agent with tools, including a per-hospital scorecard against England on the 14 "Access to services" metrics from NHS England's board performance report;
- 611 automated tests.

Alex is a student. Claude (Claude Code) does the building and testing; Alex directs and reviews daily.

## The goal
A public site where anyone can ask a plain-English question and get a short answer plus a table, every figure linked to its source and downloadable as CSV, drawn from open NHS data.

**Audiences:** NHS staff, pharma, companies working with the NHS, researchers.

**First users:** Alex's LinkedIn audience. A post about how corridor care is counted drew interest.

**Main motive:** portfolio and career. **Success in 6 months:** regular users, including NHS users, and commercial interest.

## Alex's decisions (full list in 00-decisions.md)
- **Region:** South West first, growing region by region.
- **Topics for v1:** waiting times and access, quality and safety, workforce and money. Hospital medicines data, for pharma, is not a priority.
- **Wider scope:** add GP practices, and community and mental health trusts. GP practices are the first cut if time is short.
- **Asking needs a free email sign-in.** Shared answers can be read without signing in.
- **Budget:** £50–£200 a month for hosting and AI combined.
- **Launch:** within a month, by about 2027-01-07. "Launched" means a public URL and a LinkedIn post.
- **The code stays open source.** The name TheyCareForYou stays.
- **Gaming commentary stays on metric pages.** Answers about named organisations must be very careful: figures and documented findings only.
- **When open data can't answer,** the site says so and points to where the answer might be.
- **Keep:** map, metric pages, provenance graph, scorecards. **Add:** a page explaining how the NHS is organised.

## What the research found
**Users and competitors (02):**
- What's new: nobody else offers per-number provenance, free plain-English questions over the official statistics, notes on what a metric misses, or an honest "can't answer that".
- What would duplicate: NHS England's own data site already has trust league tables, and OpenPrescribing already covers GP prescribing.
- Most pharma and supplier questions need data that isn't open (patient-level hospital records, procurement, contacts). NHS and researcher questions mostly fit open data.

**Architecture (03):**
- **Phase 1, about 20 working days:** wrap the existing code rather than rewriting it.
  - an API server with email sign-in, storing a hash of the email;
  - per-user limits (15 questions a day) and a daily spend cap that drops to a cheaper model at 80% and pauses answers at 100%;
  - conversations kept on the server, with a code check that every number in an answer came from a tool result, and a calculator tool so the model does no arithmetic;
  - a test set of about 40 questions;
  - three council areas and the 12 datasets already built.
- **Phase 2, about 6 weeks:** one spec file per dataset, raw files archived by hash, automatic layout checks, and the rest of the South West.
- **Hosting:** about £22–25 a month on Hetzner behind Cloudflare.
- **AI cost per question:** about 1.5–3.5p with the current model (DeepSeek V4 Pro), about 0.3p with Claude Haiku 5.5 if it passes the test set.

**Data (01):**
- The South West is region Y58, with seven ICBs. Every current dataset can be filtered to it by code.
- Suggested additions: hospital mortality (SHMI), workforce, CQC ratings, beds, NHS Oversight Framework league tables.
- NICE content can't be used with AI without a licence.
- NHSBSA prescribing data needs an AI disclaimer on every answer that uses it.
- The NHS organisation register's API (ODS) is "under review for deprecation", and its terms say it's for "the delivery of health and social care". It's unclear whether a public site qualifies, and it's the backbone for regional filtering.

**Legal and trust (04, not legal advice):**
- **Defamation:** as built, anyone can fake an AI answer about a named trust, so history must be kept on the server, and claims about named trusts must come only from reviewed documented items.
- **Small-number suppression:** the AI must not be able to work out counts the publisher has hidden.
- **Sign-in brings GDPR duties:**
  - a privacy notice and a delete-account button;
  - a fixed time limit for keeping question logs;
  - a data protection impact assessment;
  - the ICO fee (about £52);
  - a warning against typing patient details.
- **AI model:** DeepSeek's terms on keeping or training on questions are unclear, and NHS users may distrust it.
- **Looking official:** no NHS logo or blue-and-white style, and a "not part of the NHS" footer.
- **A lawyer is worth paying for one thing:** a review of the gaming wording before wide promotion.

## Conflicts to resolve
1. **Topics against the month.** Phase 1 launches with the waiting-times data already built. Quality and safety, and workforce and money, are new datasets on top. Launch with them, or add them soon after?
2. **Region against the month.** Phase 1 covers Somerset, Bath and North Somerset; the rest of the South West comes in phase 2. Is "South West first" satisfied by those three areas at launch?
3. **Public shared answers against the Online Safety Act.** The legal review advises private answer links, because public pages of user questions and AI answers may count as user content under the Act. One middle path: a shared link shows only the figures table and its sources, not free AI text.
4. **The ODS register's terms.** Can a public site use it? Is there an open, downloadable alternative?
5. **GP practices:** in scope, but also the first cut.
6. **The NHS organisation explainer:** new content not in any phase yet.
7. **The project's own docs** (`docs/plan.md`, `CLAUDE.md`) still say the site is for Alex only, and hospitals only. They need rewriting once the plan is agreed.

## Open questions for Alex
- Would you change the AI model or host, e.g. Claude Haiku, or DeepSeek on named non-China hosts?
- Would you launch with no visitor analytics, which means no cookie banner?
- Can you use a PO box or virtual office address for the privacy notice, rather than a home address?
- Do you have time and money for one lawyer review (defamation wording) before the LinkedIn launch?
- Should anyone outside LinkedIn see it before launch, e.g. one NHS analyst?

## The technical lead's suggested simplest launch (for debate)
Launch in four weeks with what already exists, made safe and public:
- **Area and data:** Somerset, Bath and North Somerset, with the 12 access datasets and scorecards, plus CQC ratings as the one quality dataset (low effort, recognisable).
- **Keep:** metric pages, the map and the provenance graph as they are.
- **Chat:** sign-in, limits, the spend cap, server-side history, the number check and a 40-question test set.
- **Shared links:** show the figures table only.
- **Legal must-haves** from 04: the footer, privacy notice, DPIA, ICO fee and attributions.
- **After launch,** in this order:
  1. the rest of the South West;
  2. workforce;
  3. the NHS organisation explainer;
  4. GP practices.

Why: the provenance and the "how this number is made" pages are what's distinctive and what employers will notice. Breadth can follow. One wrong number at launch costs more than three missing topics.

## Files in docs/planning
- `00-decisions.md`: every answer Alex gave, plus visible tensions
- `01-data-inventory.md`: about 60 open data sources, waves, South West filters
- `02-users-and-questions.md`: about 50 questions by audience, competitor review, user requirements
- `03-architecture.md`: architecture, phases, costs, risks, problems in the current code
- `04-legal-and-trust.md`: risks by area, launch checklist, what needs a lawyer
