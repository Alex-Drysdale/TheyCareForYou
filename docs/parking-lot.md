# Parking lot

New ideas go here, not into the build. Nothing here is built until the current milestone is done.

## Parked by the refined plan (2026-12-07)
- The chat agent over the ontology (sign-in, spend cap, server)
- GP practices; community and mental health trusts
- The rest of the South West; more trusts or regions (needs the ODS register terms checked)
- NHS organisation explainer (partly covered by the ontology overview page)
- Automated monthly data refresh
- New metric pages outside dossiers

## Added overnight
- (see entries below, dated)
- 2026-12-08: Show unreported removals as a rate (per 1,000 on the list), so RH5 and RD1 can be compared with each other and with England.
- 2026-12-08: Check NHS England's RTT dashboard (https://data.england.nhs.uk/dashboard/rtt) for provider-level removals; NHS England gives regions an unpublished provider "toolkit".
- 2026-12-08: The Sources table on a dossier is long (39 rows). Group it by organisation, or fold it, once the design system has a component for that.
- 2026-12-08: Self-host the Inter font (M4). Pages fall back to system fonts until then.
- 2026-12-08: England's raw September 2026 removals (377,813) are inflated by two trusts (RX1, RW5) that last submitted in August. A note on the page could explain why the "with estimates" figure is lower.
- 2026-12-08: The map card's RTT figures (rtt.py) include rows with no commissioner (NONC); NHS England's provider summaries leave them out.
- 2026-12-10: A document-checking tool for Alex: each claim beside its PDF page, highlighted, with approve/reject buttons and the surrounding tables (Alex: "I would need a tool to check through these documents on its own"). Folds into the M3 review page.
- 2026-12-10: Lag between data and board, for the 'Use' step: Somerset's July board called May's figure 'current'; RUH's September reading room reviewed a 'July' report holding June's figure. Show, for each board paper, which month it reports and how old that data is at the meeting.
- 2026-12-10: Line endings. Git's old autocrlf setting stored raw downloads (e.g. NHS England CSVs) with converted line endings, so the repo copy may not be byte-identical to the file downloaded. Decide whether raw/ files should be stored byte-for-byte (mark raw/ as binary in .gitattributes and re-commit from the original downloads). Lineage hashes now ignore line endings for text files, so this no longer breaks the tests.
- 2026-12-10: The map explorer (somerset_health_map/index.html: map, metric pages, provenance graph, 'Ask the data') is parked by Alex until the platform's shape is clearer. It stays in the repo with its tests, but isn't part of site/. The map comes back later, restyled.
- 2026-12-10: DigitalOcean object storage (Spaces) for large public raw files (NHS England zips) so they needn't live in git. Board-paper PDFs and page images stay off any public storage.
- 2026-12-10: Front-page layout ideas from TheyWorkForYou (structure only, not its look): a 'find your trust' box once there are more trusts; lists of the latest items.
