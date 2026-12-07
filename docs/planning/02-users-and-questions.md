# Users, their questions, the tools they use now, and what they need

Written 2026-12-07, for the public-site planning in `00-decisions.md` (South West first, free with email sign-in, four audiences).

**Read this first: how much to trust each part**

- **Part A (questions)** is written from job roles. No users were interviewed. Treat every question as a guess to check with real people.
- **Part B (existing tools)** comes from product pages read on 2026-12-07. Each row says how good its evidence is:
  - **Read**: the product's own page was fetched and read.
  - **Snippet**: only a search-result summary was seen. The page itself was not read.
  - **Blocked**: the site refused automated fetches (HTTP 403). These were tried twice: once with WebFetch, once with curl.
- **Part C (requirements)** is inferred from A and B. It is a hypothesis to test, not findings.
- **Scope conflict.** `docs/plan.md` still says "Who it is for: Alex … Nobody else yet", with GP and independent-sector data out of scope. `00-decisions.md` (also 2026-12-07) adds four public audiences and the South West. This document follows `00-decisions.md`. Questions that need data outside the current scope (GP, prescribing, independent sector, people and contacts) are marked **[out of scope]**, not quietly assumed in. Either `plan.md` needs updating or these questions get dropped.

---

## Part A. Questions each audience would ask

### How to read the tables

- **Open data?** Can England's published open data answer the question in principle?
  - **Yes**: published, open, at the level the question needs.
  - **Partly**: published, but at the wrong level (trust, not site), incomplete, or a proxy.
  - **No**: needs licensed, record-level or private data.
- **Site today?** Can the current Somerset build answer it from data it already holds? It holds RTT, A&E, ED 12-hour, corridor care, cancer waits, diagnostics, community waits, ambulance, mental health (MHSDS), learning disability long stays, complaints and the ODS estate, for RH5 (Somerset FT), RD1 (RUH Bath) and RA7 (UH Bristol and Weston).
- **★** marks the five questions per audience that matter most.
- Where a "Data needed" entry names a dataset the project does not hold yet, what that dataset covers comes from general knowledge of NHS publications. It was **not checked in this session**. Confirm it before building on it.

Limits that come up again and again:

- **L1.** RTT, A&E, corridor care and complaints are trust-wide. They cannot split Musgrove from Yeovil.
- **L2.** Hospital medicines data (SCMD) is pharmacy stock issues, not prescriptions. Its £ value uses list-style prices, not what hospitals paid ([Bennett Institute explainer](https://bennett.ox.ac.uk/blog/2025/02/understanding-the-secondary-care-medicines-dataset), snippet).
- **L3.** Record-level Hospital Episode Statistics (HES) is licensed, not open. Only aggregate HES tables are published.
- **L4.** The full Model Health System is NHS staff only ([NHS England](https://www.england.nhs.uk/insights-platform/model-hospital/), read).
- **L5.** Named people and contact details are not open data in any usable form.
- **L6.** Data that needs a patient's diagnosis linked to their outcome (pathways, costs per patient) is not open.

### A1. People who work for the NHS

| # | Who and what decision | Question | Data needed | Open data? | Site today? |
|---|---|---|---|---|---|
| 1 ★ | Trust board member preparing for a board meeting | "How does our 18-week RTT performance compare with similar trusts in the South West, and is the gap closing?" | RTT monthly by provider; a peer group | Yes (trust level) | Partly: Somerset trusts only, no peer group yet |
| 2 ★ | Divisional general manager deciding where to send extra theatre lists | "Which specialties at our trust have the most people waiting over 52 weeks, and how fast has each grown?" | RTT by treatment function | Yes | Partly: holds RTT; specialty split not on cards yet |
| 3 ★ | ICB performance analyst writing the monthly report | "Show A&E 4-hour and 12-hour performance for every trust in our ICB for 12 months, with the England figure, and give me the source files." | A&E monthly; ED 12-hour | Yes | Partly: only RH5, RD1, RA7 held (not e.g. North Bristol, Salisbury, Great Western) and one or two months, not 12 |
| 4 | Cancer manager checking a commissioner query | "Is our 62-day miss concentrated in one tumour site?" | Cancer waiting times by cancer type | Yes | Partly: holds cancer data; tumour split not shown |
| 5 ★ | Non-executive director, quality committee | "Our trust says corridor care is improving. What does the published data actually show, and what does the measure miss?" | Corridor care data; metric explainer | Yes | Yes (metric page exists) |
| 6 | Diagnostics lead bidding for community diagnostic centre (CDC) capacity | "Which tests have the longest 6-week breaches at our trust versus the region?" | Diagnostics (DM01) by test | Yes | Partly |
| 7 | Mental health trust analyst | "How many children and young people have waited over 104 weeks for contact (pathway D), and how does our ICB compare?" | MHSDS | Yes, but long format (never sum across measures) | Yes |
| 8 | Workforce lead | "How have our nurse vacancies and sickness rates moved compared with peers?" | NHS workforce statistics; vacancy statistics | Yes (trust level) | No: not held |
| 9 | Finance director | "What is our cost per weighted activity unit compared with peers?" | National Cost Collection; Model Health System | Partly: cost collection is published, but the productivity benchmarks sit behind NHS login (L4) | No |
| 10 | Clinician (consultant surgeon) | "How does our hip-replacement length of stay compare with the national figure?" | Aggregate HES APC tables; Model Health / GIRFT | Partly: aggregate HES only; deeper benchmarks are licensed or NHS-only (L3, L4) | No |
| 11 | Estates director | "What is our backlog maintenance bill by site?" | ERIC (estates returns) | Yes, by trust and site | No: holds ODS sites, not ERIC |
| 12 | Patient experience lead | "How many written complaints did each of our sites get, and how many were upheld?" | Written complaints (KO41a) | Yes, partly by site | Yes |
| 13 ★ | Board secretary | "Where did the number on page 14 of our integrated performance report come from?" | Row-level lineage to the published file | Yes, if the board figure matches a published one | Yes for held metrics. This is the site's core strength. |

### A2. People at pharma companies

GP prescribing questions are **[out of scope]** under `plan.md` (primary care). Hospital medicines (SCMD) are trust-level hospital open data, so they are in scope but **not held yet**.

| # | Who and what decision | Question | Data needed | Open data? | Site today? |
|---|---|---|---|---|---|
| 1 ★ | Market access manager planning which ICBs to approach for a new oral anticoagulant | "Which South West ICBs prescribe the most DOACs per head, and how fast is uptake growing?" | English Prescribing Dataset (GP, monthly, NHSBSA); ICB populations | Yes | No [out of scope] |
| 2 ★ | Key account manager, hospital oncology drug | "Which trusts in the region issue the most of molecule X each month, and what is the trend?" | SCMD by trust | Partly: quantities are good; the £ is list price (L2) | No: not held yet |
| 3 ★ | Medical affairs lead sizing an unmet need | "How many people are on the hypertension register in each ICB, and how many are treated to target?" | QOF prevalence and achievement; Fingertips | Yes | No [out of scope: GP] |
| 4 ★ | Market access lead for a cancer drug | "Is the 62-day cancer wait for lung cancer at Somerset trusts worse than England, which would slow diagnosis for our eligible patients?" | Cancer waiting times by cancer type | Yes | Partly |
| 5 | Health economist building a budget impact model | "What does the NHS pay per admission for condition Y at this trust?" | National Cost Collection (national averages); PLICS | Partly: national unit costs only; trust patient-level costs are not open (L6) | No |
| 6 ★ | Commercial lead after NICE approval | "Has uptake of our drug in hospitals followed NICE approval, and which trusts lag?" | SCMD; NICE technology appraisal dates | Partly: no denominator of eligible patients (L6) | No: not held yet |
| 7 | Brand manager | "What share of the class does our product have at each trust?" | SCMD at product (VMP/AMP) level | Partly (L2) | No |
| 8 | Field medical team | "Which hospitals have the longest diagnostic waits for endoscopy, which delay our patients' diagnosis?" | DM01 by test | Yes | Partly |
| 9 | Market access, formulary | "Is drug Z on the formulary at Royal United Hospitals Bath?" | Trust or ICB formularies (published PDFs or web pages, not standard) | Partly: published but unstructured | No |
| 10 | Real-world evidence lead | "How many patients with condition Y get drug X after a hospital admission?" | Linked patient-level data | No (L3, L6) | No |
| 11 | Account planner | "Who is the chief pharmacist at this trust?" | Contacts | No (L5) | No |
| 12 | Market access lead | "Which ICBs are in financial deficit and likely to resist new spend?" | Trust and ICB accounts; NHS Oversight Framework | Yes (trust level) | No |

### A3. Companies trying to work with or sell to the NHS

| # | Who and what decision | Question | Data needed | Open data? | Site today? |
|---|---|---|---|---|---|
| 1 ★ | Medtech sales director choosing target trusts for a diagnostic device | "Which South West trusts have the worst diagnostic backlogs for the test our device speeds up?" | DM01 by test and provider | Yes | Partly |
| 2 ★ | Digital health founder pitching a patient-flow tool | "Which trusts have the most 12-hour A&E waits and corridor care, so the pain is obvious?" | ED 12-hour; corridor care | Yes | Yes (Somerset area) |
| 3 ★ | Consultancy partner writing a proposal | "Give me a one-page evidence pack for Somerset FT: waits, cancer, A&E, finances, CQC rating, each with a citation." | Several datasets; CQC ratings; accounts | Mostly yes | Partly: no finance or CQC |
| 4 ★ | Business development manager | "What has this trust bought in our category in the last two years, and when do contracts end?" | Contracts Finder / Find a Tender; trust spend over £25k | Partly: tender notices are open, but spend files are patchy and inconsistent | No [out of scope] |
| 5 | Medtech market access | "How many procedures of type P does each trust do a year?" | Aggregate HES (procedure, provider) | Partly (L3) | No |
| 6 ★ | Digital health product manager | "Which electronic patient record system does each trust run?" | Not in official open statistics; trade press or paid databases | No, or not confirmed | No |
| 7 | Consultancy analyst | "Which trusts are in NOF segment 3 or 4, so likely to buy improvement support?" | NHS Oversight Framework segmentation | Yes | No |
| 8 | Estates and facilities supplier | "Which sites have the highest high-risk backlog maintenance?" | ERIC | Yes | No |
| 9 | Workforce agency or tech supplier | "Where is agency spend highest?" | Trust accounts; workforce statistics | Partly | No |
| 10 | Investor doing due diligence | "Is the waiting list in this region growing or shrinking, and how reliable is the figure?" | RTT; validation notes | Yes | Yes (Somerset) |
| 11 | Sales | "Who is the CIO at each trust?" | Contacts | No (L5) | No |
| 12 | Digital health company | "How many patients does each GP practice in the ICB serve?" | GP registered patients (NHS England, monthly) | Yes | No [out of scope: GP] |

### A4. Interested researchers

| # | Who and what decision | Question | Data needed | Open data? | Site today? |
|---|---|---|---|---|---|
| 1 ★ | Health journalist on deadline | "Is it true that waits at Musgrove Park are the worst in the South West?" | RTT, A&E (trust level) | Partly: the trust is measured, not Musgrove alone (L1) | Yes. It must say "trust-wide, not Musgrove alone". |
| 2 ★ | Think-tank analyst | "How has the share waiting over 18 weeks changed in every South West trust since 2019, and did any definitions change?" | RTT time series; definition change notes | Yes | Partly: one month held, no time series yet |
| 3 ★ | Academic | "Can I download the exact rows behind this chart, with the file URL and date, so my paper can cite them?" | Lineage; raw files | Yes | Yes. This is the site's core strength. |
| 4 ★ | Journalist | "Which hospital in the region has the most upheld complaints per 1,000 patients?" | KO41a complaints; activity denominator | Partly: needs a denominator, and site attribution is uneven | Partly |
| 5 | Policy researcher | "Do areas with more deprivation have longer waits?" | RTT by provider; IMD by catchment | Partly: the provider-to-population mapping is approximate | No |
| 6 ★ | Academic | "How does the NOF league table rank our local trusts, and which metrics drive it?" | NOF dashboard and methodology | Yes | No |
| 7 | Data journalist | "Which numbers in the trust's press release don't match the official statistics?" | Official statistics; lineage | Yes | Partly |
| 8 | Researcher | "Mortality: is the trust's SHMI 'as expected'?" | SHMI (monthly, NHS England) | Yes | No |
| 9 | Think tank | "How does England's A&E performance compare with Scotland's and Wales's?" | Devolved statistics | Yes, but definitions differ | No [out of scope] |
| 10 | Local councillor or Healthwatch volunteer | "How long do ambulances take to reach patients in my area?" | Ambulance (trust level, regional) | Partly: South Western Ambulance covers a huge area | Yes, trust level |
| 11 | Academic | "Is the 4-hour figure inflated by booked appointments?" | A&E by type | Yes | Yes (method noted in `CLAUDE.md`) |
| 12 | Researcher | "What happened to patients after discharge?" | Linked data | No (L3, L6). The routes are OpenSAFELY or applying to NHS England's data access service. | No |

**What Part A suggests**

- The **★ questions that open data answers well are about performance**: waits, A&E, cancer, diagnostics, corridor care, complaints, league tables. These are where the site already works.
- The **★ questions pharma and suppliers care about most are about prescribing, procurement and people**. Those are out of scope, licensed, or not open. A site limited to hospital performance data serves NHS staff and researchers far better than pharma or sales teams.

---

## Part B. What these people use today

### B1. Free public tools

| Tool | Who it's for | Does well | Gaps | Price | Evidence |
|---|---|---|---|---|---|
| **NHS public data gateway** (NHS England, Alpha) [data.england.nhs.uk](https://data.england.nhs.uk/) | Public; audience not stated | One place for "key NHS data, visualisations and statistics". Has "Find your local provider" (a provider profile of key indicators, searchable by postcode), "Acute Provider performance comparison", NOF league tables, Workforce & Activity, and dashboards for RTT, SHMI, cancer survival, MHSDS and maternity equalities. | Labelled Alpha. The pages read do not show per-metric source or method, downloads, or update dates. No AI or search features are mentioned. Indicator list not confirmed. | No login; cost not stated | Read (landing, about and find-a-provider pages; dashboard contents not checked) |
| **RTT interactive dashboard** [data.england.nhs.uk/dashboard/rtt](https://data.england.nhs.uk/dashboard/rtt) | Statistics users | Official RTT figures. "From December 2025, the dashboard will be updated as part of, and immediately following, the main publication." | RTT only | No login; cost not stated | Read (on the [RTT statistics page](https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/)) |
| **NHS Oversight Framework league tables** [england.nhs.uk](https://www.england.nhs.uk/nhs-oversight-framework/segmentation-and-league-tables/), [dashboard about page](https://data.england.nhs.uk/nhs-oversight-framework/about) | Public, boards, regulators | Segments trusts 1 to 4, ranks within trust type, quarterly. Metric metadata is in a Reference section. | Method changed in 2026/27, so results cannot be compared with 2025/26 without recalculation. NHS England itself warns against reading segment moves as real change (snippet). A Health Foundation analysis (19 Nov 2026) calls the construction too complex (snippet; page blocked). | No login; cost not stated | Read (dashboard about page); snippet (rest) |
| **Open Model Health System** [open.model.nhs.uk](https://open.model.nhs.uk/) | "Anyone, whether inside or outside the NHS" | Aggregated benchmarking across "more than 20 specialties and domains" | The site is a JavaScript app, so its contents could not be read. Whether it is trust-level is unconfirmed. | No login; cost not stated | Read ([NHS England page](https://www.england.nhs.uk/applications/model-hospital/)); app not readable |
| **NHS Model Health System** [model.nhs.uk](https://model.nhs.uk/) | "Anyone working in the NHS"; arm's-length bodies and DHSC. Others only "in exceptional circumstances". | Productivity, quality and responsiveness benchmarks for acute, ambulance, mental health and community trusts, and Integrated Care Systems | Closed to pharma, suppliers, most researchers and the public | No price stated; needs NHS login | Read |
| **OpenPrescribing** (Bennett Institute, Oxford) [bennett.ox.ac.uk/openprescribing](https://www.bennett.ox.ac.uk/openprescribing) | Anyone interested in prescribing; "20,000 unique users every month" | GP prescribing down to practice, drug, dose and brand, monthly. Prespecified quality measures, custom analysis, alerts. | GP only (its hospital twin is the next row). Not a performance tool. | Free and open source according to search snippets; the Bennett page doesn't say | Read (Bennett page); openprescribing.net blocked |
| **OpenPrescribing Hospitals** [bennett.ox.ac.uk/openprescribing-hospitals](https://www.bennett.ox.ac.uk/openprescribing-hospitals/) | Hospital pharmacy, medicines optimisation | Open analytics on SCMD; measures such as safer potassium products and avacopan withdrawal; finalised data to March 2026 | SCMD limits (L2) | Described as "open access" | Read (blog index); SCMD details are snippet |
| **OHID Fingertips** [fingertips.phe.org.uk](https://fingertips.phe.org.uk/) | Public health teams, councils, researchers | Thematic profiles, indicator search, API, Open Government Licence | Population and area health, not hospital performance. The page says it is being replaced by "Find public health data". No date given. | Open Government Licence; cost not stated | Read |
| **QualityWatch** (Nuffield Trust, supported by the Health Foundation) [nuffieldtrust.org.uk/qualitywatch](https://www.nuffieldtrust.org.uk/qualitywatch/about-qualitywatch) | Policy, public, media | "More than 200" quality indicators per the about page (the indicators list page showed 73 results) with interactive charts and expert commentary. A [monthly performance dashboard](https://www.nuffieldtrust.org.uk/qualitywatch/nhs-performance-dashboard) follows NHS England's second-Thursday release. | Performance dashboard is England only, no trust breakdown. No downloads mentioned. | No fee mentioned | Read |
| **King's Fund, "NHS in a nutshell"** [kingsfund.org.uk](https://www.kingsfund.org.uk/projects/nhs-in-a-nutshell) | Public, policy | "Essential facts and figures" on budget, productivity, capital, with charts | National level (snippet). Could not verify. | Unconfirmed | Blocked; snippet only |
| **Institute for Government, Performance Tracker 2026** [instituteforgovernment.org.uk](https://www.instituteforgovernment.org.uk/publication/performance-tracker-2026/nhs) | Policy | Annual cross-service assessment with methodology PDF | Annual, national | Unconfirmed | Snippet only |
| **CQC data** [cqc.org.uk](https://www.cqc.org.uk/about-us/transparency/using-cqc-data) | Anyone | API (daily, needs a key) and data sheets (weekly or monthly) of locations and ratings, Open Government Licence | CQC says a system move is delaying some updates | Open Government Licence; cost not stated | Read |
| **NHS England statistics pages** [england.nhs.uk/statistics](https://www.england.nhs.uk/statistics/statistical-work-areas/) | Analysts | The primary source for most performance data. Monthly files with user guidance. | Spreadsheets and zips with many columns. No question answering. Hard for non-analysts. | No login; cost not stated | Read (RTT pages) |

### B2. Paid and commercial tools

| Tool | Who it's for | Does well | Gaps | Price | Evidence |
|---|---|---|---|---|---|
| **HSJ Intelligence (HSJi)** [hsj.co.uk/hsji](https://www.hsj.co.uk/hsji) | Industry suppliers. Separate solutions for "Pharma & Life Sciences" and "Health Tech & IT". "Trusted by 100+ industry suppliers". | News and analysis; stakeholder profiles ("430k+ HCP stakeholders"); "250+ organisation profiles"; "100+ data points"; financial intelligence; a document library of board papers, strategies and formularies from more than 1,000 NHS organisations; **"Ask HSJi AI Search"** (natural-language search). Modules: National, Systems, Organisations, Leadership, plus Documents and Spend add-ons ([platform features](https://digital.hsj.co.uk/hsj-intelligence/platform-features)). | What Ask HSJi searches, and whether it cites sources, is **unconfirmed**: no page read describes it. Data-point counts conflict between HSJ pages (100+ vs about 20,000 in a snippet). | Not listed ("Request a Demo"). The £549 on [HSJ's subscription page](https://www.hsj.co.uk/subs-packs) is the HSJ news "Insights (Premium)" price for NHS, education and government customers paying by invoice, **not** the HSJi price. Corporate HSJ News + HSJi: price on enquiry. | Read |
| **HSJ Information** (formerly Wilmington Healthcare and Binley's) [hsjinformation.co.uk](https://hsjinformation.co.uk/) | Pharma commercial and market access teams; medtech and health-tech sales | Stakeholder mapping, market intelligence, analytics, custom research. "Quantis" analytics on record-level, pseudonymised HES, diagnostic imaging (DIDs) and MHSDS data licensed from NHS England. | Price not public | Unconfirmed | Read (services list); Quantis, HES licensing and the Wilmington/Binley's rebrand history are snippet only |
| **IQVIA Trust NHS Dispensing Data** [factsheet PDF, 07.2024](https://www.iqvia.com/-/media/iqvia/pdfs/uk/fact-sheets/iqvia-trust-nhs-dispensing-data-factsheet-07-24.pdf) | Pharma | "A topline view of the secondary care medicines market in England, utilising the NHS Secondary Care Medicines Data (SCMD)". Trust level, cleaned and joined to IQVIA references, delivered "approximately 6 weeks delay-after-period", as CSV or in IQVIA's viewer. For "approximate market sizing … and identifying large trusts". | A paid, cleaned version of the free SCMD | "Minimal cost"; no figure | Read |
| **IQVIA Hospital Pharmacy Audit (HPA)** [IQVIA UK](https://www.iqvia.com/locations/united-kingdom/library/fact-sheets/iqvia-hospital-pharmacy-audit) | Pharma | Long-running UK hospital dispensing panel, more detailed than SCMD (factsheet: "how and where products are dispensed across UK hospital sites"). Coverage figures differ between sources (about 97% vs over 95%). | Proprietary | Unconfirmed | HPA details snippet only; one line read in the dispensing factsheet |
| **Carnall Farrar** [carnallfarrar.com](https://www.carnallfarrar.com/) | NHS systems, life sciences, investors | Consulting; claims "access to more healthcare data in the UK than any other consulting company". Part of the Palantir-led consortium for the NHS Federated Data Platform (snippet). | No named data products or prices on the homepage | Unconfirmed | Read (homepage); FDP and G-Cloud details snippet only |
| **Laing Buisson NHS databases** [laingbuisson.com](https://www.laingbuisson.com/shop/national-health-service/) | Suppliers | NHS contact databases | Contacts, not performance | A snippet cites £25,800 for a combined contact data store: **unconfirmed** | Snippet only |
| **Tussell** [tussell.com](https://www.tussell.com/) | Public-sector business development | Early opportunities, frameworks, spend, "over 80,000 key decision-makers", CRM integrations | The homepage doesn't mention the NHS | Not stated | Read |
| **Digital Health Intelligence** [digitalhealth.net/dh-intelligence](https://www.digitalhealth.net/dh-intelligence/) | Digital health suppliers | Unconfirmed | Unconfirmed | Unconfirmed | Blocked |
| **Definitive Healthcare** [definitivehc.com](https://www.definitivehc.com/) | US market | US hospital profiles on US federal data | **No UK NHS product found** | n/a | Snippet only |

### B3. AI question-answering over NHS data

| Tool | What is known | Evidence |
|---|---|---|
| **Ask HSJi** (inside HSJ Intelligence) | Listed as "Ask HSJi AI Search: natural-language search". Scope and citations unconfirmed. Paid. | Read (one line) |
| **Community MCP servers**: NHSBSA open data ([Glama listing](https://glama.ai/mcp/servers/ww2u71po4r)), [MCPBundles NHS Digital](https://www.mcpbundles.com/skills/nhs-digital), [nhsuk-mcp](https://pypi.org/project/nhsuk-mcp/), Katzilla "health / nhs england" ([Glama](https://glama.ai/mcp/servers/codeislaw101/katzilla/tools/health__nhs-england)) | Hobby or small-vendor connectors that let a chatbot fetch NHS datasets. Not official. Maintenance and accuracy unknown. They need the user to bring their own AI client. | Snippet only |
| **ODI "AI-ready National Data Library" prototype** ([PDF](https://theodi.hacdn.io/media/documents/Prototyping_an_AI-ready_National_Data_Library.pdf)) | 2026 research prototype exposing UK public data to AI agents. Not an NHS product. | Snippet only |
| **General chatbots** (ChatGPT, Claude, Gemini) | The obvious free substitute. No product page was read, so no feature claims are made here. In practice people will compare this site with them. | None read |

No official NHS England natural-language question tool was found. NHS England's gateway lists no AI features.

### B4. Where a provenance-first question site adds something, and where it duplicates

**Likely new.** None of the pages read describe these, which is not the same as "nobody does it":

1. **Row-level provenance on every number**: website, then file, then row, then calculation, with a live check. None of the free-tool pages read showed per-number lineage (the gateway's metric pages could not be read), and no paid-tool page read describes how its figures trace to sources. For board secretaries (A1-13), academics (A4-3) and journalists (A4-1, A4-7) this is the reason to come.
2. **Plain-English questions answered from official statistics, free and open to anyone.** The NHS gateway has no question answering. Model Health is closed. Ask HSJi is paid and its citation behaviour is unknown.
3. **Explaining what a metric misses.** The metric pages (`somerset_health_map/metrics/`) cover how a measure can be gamed and what it can't say, e.g. trust-wide versus site. None of the dashboard pages read showed this next to the figure.
4. **Stating what open data cannot answer.** Saying "this needs licensed HES; here's why" is useful in itself. Whether general chatbots do this was not tested here.

**Would duplicate something free and good:**

- **Trust performance dashboards and league tables.** NHS England's gateway, the RTT dashboard and the NOF league tables are official and need no login. The site should link to them, not copy their charts.
- **GP prescribing analysis.** OpenPrescribing is free, open, mature and well used. Pharma prescribing questions should be sent there, not rebuilt.
- **National trend commentary.** QualityWatch, King's Fund, Health Foundation and IfG do this with expert authors.
- **Public health area profiles.** Fingertips and its replacement.

**Cannot compete, and shouldn't try:** stakeholder and contact data, board-paper monitoring, procurement intelligence (HSJi, Tussell, Laing Buisson), record-level HES analytics (HSJ Information Quantis), and proprietary hospital dispensing panels (IQVIA HPA). These rest on licensed data or paid curation. This is why pharma and suppliers pay, and several of their ★ questions (A2-1 via OpenPrescribing, A3-4, A3-6) fall outside what this site can do.

**One observation worth testing:** IQVIA sells a cleaned, trust-level version of the free SCMD as an entry product. That suggests buyers pay for cleaning and joining open data. A free, provenance-checked SCMD view could matter to pharma. SCMD is hospital-level open data, so it fits `plan.md`; it is simply not held yet.

---

## Part C. Draft user requirements

These are inferences from A and B, to be tested with real users. No interviews took place.

### C1. What each audience needs to trust an answer

| Audience | Needs to see | Why (from A/B) |
|---|---|---|
| NHS staff | The exact published file, period and row; the trust or site level stated plainly; the same number their own integrated performance report shows; the official definition (e.g. 4-hour includes booked attendances) | Board figures get challenged. Model Health and NHS dashboards are their reference point, and any mismatch kills trust. |
| Pharma | Data source and its known bias (SCMD = stock issues at list price); time lag; coverage gaps (missing trusts); a clear "not open" when it isn't | They are used to IQVIA-grade cleaning and caveats. Compliance teams need defensible sources. |
| Suppliers and consultancies | A citation they can paste into a proposal; the date of the data; no overstated claims about a named trust | Their proposals go to the trust being described. An error is embarrassing. |
| Researchers | Method, raw rows, version and retrieval date, licence (Open Government Licence), and any definition changes over time | They must reproduce and cite. Journalists need a source a press office can't dispute. |
| All | Answers that refuse rather than guess when the data can't answer; numbers that never come from the language model's memory | The general-chatbot comparison. One invented number destroys a provenance site's reason to exist. |

### C2. What they'd do with an answer

| Action | Who | Requirement |
|---|---|---|
| **Cite** | Researchers, journalists, board papers | A stable URL per answer and per metric. A formatted citation (publisher, title, period, file URL, retrieved date, plus the site). |
| **Export** | Analysts (NHS, pharma, consultancy) | CSV of the rows used, with column names as published; a chart as an image |
| **Share** | Board members, sales teams, journalists | A shareable link that doesn't need the reader to sign in (decision: asking needs sign-in; whether reading a shared answer does is an **open question**) |
| **Check** | Everyone | One click from any number to its lineage, i.e. the existing card behaviour, carried into chat answers |
| **Monitor** | NHS managers, suppliers | Possibly alerts when a metric updates. Lower priority; HSJi (paid, watchlists) and OpenPrescribing (free, alerts) already offer this for their domains. |

### C3. How fresh the data must be

- Monthly performance statistics (RTT, A&E, cancer, diagnostics, ambulance) come out on a fixed schedule. Nuffield notes the second Thursday of each month; RTT for September 2026 came out on 12 November 2026.
- **Requirement:** a new month on the site within about a week of publication, with the period and publication date shown on every answer. NHS staff and journalists will check against the official release on the day. A stale month presented without a date is worse than no answer.
- Quarterly and annual sources (NOF, ERIC, complaints, staff survey) can follow within a month, still with the period shown.
- When a publisher revises a figure, the site should show the version it used.

### C4. What would make them stop using it

| Trigger | Most affected |
|---|---|
| One wrong or invented number, especially one that doesn't match the official file | All. Fatal for a provenance site. |
| Presenting a trust-wide figure as a hospital's own (L1) | NHS staff, journalists |
| A confident answer to a question open data can't answer (L3, L5, L6) | Researchers, pharma |
| Data older than the latest official release without saying so | NHS staff, journalists |
| Only Somerset or South West coverage when they need national peers | Pharma, suppliers, national researchers (a known limit of "South West first") |
| Sign-in friction for a one-off lookup, or a shared link that won't open | Journalists, board members |
| Slow or long answers. The decision on text is "text has to justify itself". | NHS managers |
| No export or citation | Analysts, academics |

### C5. Implications for the first public version

These follow from A to C. They are proposals for Alex to decide, not decisions.

1. **Lead with NHS staff and researchers.** Their ★ questions are about performance, which open data answers and the site already holds. Pharma and supplier ★ questions mostly need GP, procurement, contact or licensed data; the exception is hospital medicines (SCMD), which is in scope and would be the strongest pharma draw if added.
2. **Add peer comparison** (all South West trusts, plus England). Most ★ questions are comparisons, not single lookups.
3. **Add time series.** Several ★ questions ask about trends; the site holds single months.
4. **Make "can't answer, and why" a first-class answer type**, linking to the right free tool (OpenPrescribing, Fingertips, the NHS gateway) or naming the licensed route.
5. **Citation and CSV export on every answer** before any alerting features.
6. **Decide the scope conflict:** update `plan.md` for public users, or keep pharma and supplier prescribing and procurement questions out explicitly.

## Open questions from this note

- Can a shared answer be read without sign-in?
- Should SCMD (hospital medicines) be the next dataset? It fits the hospital scope, is the clearest pharma pull, and IQVIA sells a cleaned version.
- What do the NHS gateway's "Find your local provider" and "Acute Provider performance comparison" actually show? They could not be read beyond their landing text, and they are the closest free overlap.
- What do Ask HSJi and the Open Model Health System actually do? Both are unconfirmed. Worth a manual look in a browser.
