# Plan: an explorable ontology for Bath & Somerset health data

Goal: click any dot (e.g. Bathwick Pharmacy) and see what it is, what it is linked to, and exactly where every fact about it came from: which website, which file, which row and column, and what was done to it on the way. Built so new datasets plug into the same model. Later, model what each building does and the routes a patient takes through it.

## Where we are today (one dot, traced by hand)

**The Bathwick Pharmacy** (FQ484) is stitched together from **two sources and one rule of mine**:

| What the hover shows | Where it really comes from |
|---|---|
| Name, code FQ484, "PHARMACY", postcode BA2 4BQ, last changed 2024-01-09 | One row of an NHS register (ODS) API search for postcode district BA2 (fields `Name`, `OrgId`, `PrimaryRoleDescription`, `PostCode`, `LastChangeDate`), saved in `raw/estate_ods_records.json`. *Almost* unchanged: I add a merged `roles` field to each record |
| Ward "Bathwick", council "Bath and North East Somerset", the dot's position | A postcodes.io lookup of BA2 4BQ: the postcode is the join key. The position is the postcode's centre, not the shop. **This lookup is not saved anywhere**: `estate.py` uses it and throws it away, so today there is no raw file to point to |
| Tier "NHS-contracted primary care", category "Pharmacy" | **Not data: my rule** in `estate.py` (`CATEGORIES`: role RO182 → Pharmacy → that tier) |

Hospital dots go further: the waiting-times, A&E and complaints figures are **trust-wide numbers inherited by the site** through "this site is run by trust X". The hover does say "whole trust", but what's hidden is that the site → trust link for the 26 red hospital dots is **typed by hand** in `HOSPITALS` in `build.py`, not read from the register.

Today this knowledge lives in scripts and in my head. The plan turns it into data the page can show.

## The model: four layers, plus hand-made inputs

0. **Curated lists and rules** (their own node type, drawn differently): judgements I made, not data, e.g. `HOSPITALS`, `CATEGORIES`, `COMPLAINT_SITES`, `AREAS`, the postcode districts searched. The graph must show these as distinct from downloaded data.
1. **Sources**: a website or API (NHS England statistics page, ODS API, postcodes.io), with publisher, licence and update frequency.
2. **Raw snapshots**: the exact file or response we downloaded, unchanged, with time fetched, size, a fingerprint (hash) and what period it covers. *(Mostly exists already in `raw/`.)*
3. **Pipeline steps**: each script function that reads raw files or tables and writes a table (e.g. "sum A&E attendances per trust"). Each step declares its inputs and outputs.
4. **The ontology**: the things in the real world and how they connect.
   - **Object types**: Organisation (trust, practice, company), Site (a building), Area (ICB, sub-ICB, council, ward, postcode), Service (e.g. A&E, pharmacy, cardiology outpatients), later Pathway (a route a patient takes).
   - **Link types**: Site *run by* Organisation; Organisation *commissioned by* ICB; Site *located in* ward / council; Practice *member of* primary care network; Trust *provides* Service; later Area *refers patients to* Trust *for* specialty (this one comes from RTT).
   - **Observations** (the stats): object + measure + period + value, e.g. RD1 · % within 18 weeks · Sep 2026 · 69.56. Each one stores its level (trust or site), so the page can say "this is the trust's figure, shown here because this site is run by it".
   - **Every property and observation keeps a provenance pointer**: source → raw file → row/field → step(s). That pointer is what makes "where did this come from?" clickable.

Joins happen on shared keys: **ODS codes** (organisations and sites), **postcodes** (to geography), and later **ONS area codes** and **CQC location IDs**. Each join is recorded with its match rate, e.g. "89 of 94 practices found in the complaints file".

## The interface (in the Data provenance tab)

Three linked views, all drawn from files the pipeline writes, so they change when the data or code changes. Nothing is a static picture.

- **A. Pipeline graph (the Kedro-style view)**: sources → raw files → steps → tables → object types. Click a node to see last run, row count, period covered, a sample of rows, the code that ran, and checks passed (e.g. "England 74.0% matches the board report"). Rerun the pipeline and the graph and numbers update.
- **B. Object card**: click a dot on the map. Every field has a small "from" link; click it and view A highlights the exact path, ending at the raw row. Inherited figures are badged "trust-wide via *run by*".
- **C. Link explorer (the Palantir-style view)**: the object in the middle with its neighbours around it (its trust, the trust's other sites, its ICB, its services, its stats). Click to walk the graph. A schema view shows the object and link types themselves.

`provenance.json` (hand-written today) stops being a second source of truth: its cards become the Source nodes and the file is generated by the pipeline.

The chatbot gets matching tools: `get_object`, `neighbours`, `explain(property)`, so "where does RUH's 69.6% come from?" is answered from the same lineage.

## How a new dataset gets added (the contract)

Every new source is one adapter file that declares:
1. **Source**: URL, publisher, licence, update frequency.
2. **Fetch**: download and save raw, unchanged.
3. **Parse**: turn it into a tidy table.
4. **Map to the ontology**: which object type it describes, which column is the key (ODS code, postcode…), which columns become properties or observations, and at what level (trust or site).
5. **Checks**: row counts, key match rate, and at least one figure compared with the publisher's own (as already done for RTT 65.8%, A&E 74.0%, MHSDS 9.52%).

The runner does the rest: lineage, provenance pointers and graph nodes appear automatically. That's what lets us "keep adding pieces".

## Phases

| Phase | Builds | You can then… |
|---|---|---|
| **1. Thin slice** (first) | One category of dot (pharmacies) traced end to end: source → raw row → rule → field, with the postcode lookup saved; clickable from the map into the provenance tab. A hand-written lineage file is fine here; Phase 2's runner replaces it | Your test passes for one kind of dot: click Bathwick Pharmacy and see where each field came from |
| **2. Pipeline graph** | A small step registry and runner in plain Python (no Kedro); existing scripts become steps; the runner writes `lineage.json`; view A | Click through sources → tables and see it update on every run |
| **3. Ontology core** | One local database (DuckDB or SQLite) holding objects, links, observations and provenance pointers, built by the pipeline; the map reads from it; view B | Click Bathwick Pharmacy and see each field's origin |
| **4. Explore links** | View C, search, chatbot ontology tools | Walk from a site to its trust, its ICB, its stats |
| **5. What buildings are and do** | Candidate sources, each to verify at the start of the phase (named from memory, not checked yet): adapters for the CQC care directory (location types, services, ratings), the NHS estates return (site types: acute, community, mental health; beds), NHS website service listings (services offered, opening hours). A photo of the front comes later and needs an image source whose terms allow it | Tell a hospital from a clinic from an office; see what services a building offers |
| **6. Patient routes** | Service and Pathway objects; flows from open data: RTT gives *area (sub-ICB) → trust → specialty* patient counts (checked: it has commissioner and provider columns); GP registered patients by area for practice catchments (to verify) | See, for example, which trusts Somerset's orthopaedic patients wait at and how long, with the evidence trail. Trust level only: RTT can't split Musgrove from Yeovil (both Somerset FT) |

## Honest limits to plan around

- **Practice-level referral routes are probably not public** (checked: RTT has no practice field; the restricted sources below are from memory). "This group of patients from *this* GP practice waits longer" needs patient-level hospital data (HES, e-Referral), which is restricted. Open data gets us to *area → trust → specialty* (RTT by commissioner), plus practice catchments. The ontology should show where a link is **measured** and where it is **inferred**, and never blur the two.
- **The register describes organisations, not services or buildings.** Phase 5 sources fill that gap.
- **Sources disagree and go stale** (e.g. 157 sites still attached to closed trusts). The model keeps both versions with dates, rather than silently "fixing" them.

## Technical choices (made; change any time)

- **Storage**: DuckDB, a single local file that can query the raw CSVs directly.
- **Graph drawing**: Cytoscape.js (interactive, automatic layout, free) for views A and C.
- **Lineage detail**: field-level for anything shown on an object; table-level for intermediate steps.
- **Hosting**: the local server (already needed for chat); a static export can come later.
