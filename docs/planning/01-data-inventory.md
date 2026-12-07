# Open NHS and health data: what the site could use

Checked 2026-12-07. Most sources: I read the landing page or queried the API that day. The rest (mainly the series pages in sections 2 and 6, and the trust pages in section 9) were only checked to return HTTP 200, or were found by search. For those, every detail not shown on a page I read is marked **unconfirmed**. I downloaded nothing over 5 MB. File sizes come from the landing pages, the CKAN API, or files already in `somerset_health_map/raw/`.

Scope (from `00-decisions.md`): South West first, Somerset, BaNES and North Somerset leading. Every source therefore carries a **South West filter** note: the column or code that picks out South West rows.

## South West filter key

- NHS England South West region: ODS code **Y58**.
- Its seven ICBs, read live from the ODS ORD API (`organisations?RelTypeId=RE2&TargetOrgId=Y58&RelStatus=active`):

| ICB code | ICB |
|---|---|
| QSL | Somerset |
| QUY | Bristol, North Somerset and South Gloucestershire |
| QOX | Bath and North East Somerset, Swindon and Wiltshire |
| QR1 | Gloucestershire |
| QJK | Devon |
| QT6 | Cornwall and the Isles of Scilly |
| QVV | Dorset |

- Filter on codes, never names. A name search for "south west" also matches *NHS South West London ICB* (QWE).
- Get the ICB list from ODS on every run. Elsewhere in England, merged ICBs already carry non-Q codes in the September 2026 RTT and DM01 files (e.g. D7T5G Essex, S0E4D Thames Valley). All seven SW ICBs are present in both files.
- The ICB filter also brings in independent-sector providers (e.g. NT…, NVC… codes). `CLAUDE.md` excludes them, so keep only NHS trust codes after filtering.
- Some SW trust codes I expected (RVJ, RK9, RA9, RDZ) are not in the September 2026 RTT file. They may have merged (unconfirmed): check ODS succession records before building the trust list.
- If a file has only a trust code, map trust to ICB to region with ODS. Trusts link to their ICB through relationship RE5/RE8 (RH5 → QSL, checked). ICBs link to the region through RE2 (QSL → Y58).

Audiences in the tables: **N** = NHS staff, **P** = pharma, **S** = companies selling to or working with the NHS, **R** = researchers.

## Things that cut across sources

1. **Licences are mostly OGL v3, with conditions.**
   - NHS England Digital's terms (section 8, [terms and conditions](https://digital.nhs.uk/about-nhs-digital/terms-and-conditions)) release content under OGL. They require the line "Information from NHS England, licenced under the current version of the Open Government Licence" (or "Contains information from…" when the data is adapted).
   - england.nhs.uk statistics pages link to [OGL v3](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) in the footer.
2. **NHSBSA asks for an AI disclosure.** Every NHSBSA dataset page and its [API page](https://opendata.nhsbsa.net/pages/api) say that analysis made with AI tools must:
   - credit NHSBSA,
   - disclose that AI was used,
   - state that NHSBSA has not reviewed or approved it.

   An AI answer site needs this on every answer that uses NHSBSA data.
3. **NICE content is not open for AI use.** The [NICE syndication API page](https://www.nice.org.uk/about/what-we-do/nice-syndication-api) says:
   - Any AI use of NICE content in a service must go through the API.
   - Access is for organisations only, with Cyber Essentials Plus, ISO 27001 or a DSPT, and a signed licence.
   - New users start on a 3–6 month test licence.
   - Training or fine-tuning models on NICE content is not allowed.
   - UK use is free.

   General reuse falls under the "NICE UK Open Content Licence" ([reusing our content](https://www.nice.org.uk/re-using-our-content)), not OGL.
4. **File URLs are not stable.**
   - NHS England and NHS England Digital file names carry random suffixes (e.g. `...Sep26-ZIP-3M-ojyW5x.zip`, `files.digital.nhs.uk/87/1DAA20/...`).
   - Only landing pages are stable, so ingest must scrape the landing page for the newest link. That is how the existing scripts already record `LANDING` and `SOURCE_URL`.
   - NHSBSA (CKAN), ODS, Fingertips, NIHR (Opendatasoft), ISRCTN and ClinicalTrials.gov have real APIs.
5. **Some series may change.**
   - NHS England ran a [statistical publications consultation](https://www.england.nhs.uk/long-read/statistical-publications-consultation/) from 9 September to 4 November 2026 on merging products and changing how often they are published. The outcome is unconfirmed. The PLACE page says it is in "a current public consultation on health and social care statistics". Whether that is this consultation is unconfirmed.
   - The ODS ORD API is "under review for deprecation" (see ODS below).
   - Publication dates: [12-month statistics calendar](https://www.england.nhs.uk/statistics/12-months-statistics-calendar/).
6. **Scope conflict to flag.** `CLAUDE.md` and `plan.md` say "Hospitals first… no primary-care sites" and "no new GP work". The new South West plan asks for sources down to GP practice. Prescribing (EPD), GP appointments, GP workforce and QOF are all practice-level. This document lists them but puts them in wave 2 until Alex settles it.

---

## 1. NHS England statistical work areas

Index of all areas: <https://www.england.nhs.uk/statistics/statistical-work-areas/>. Licence for all of them: OGL v3 (page footer). Suppression rules are **unconfirmed** for all of them unless stated.

| Source | Contains, level | Format, stable URL/API | Updates, size | Audiences: example question | Difficulty | South West filter |
|---|---|---|---|---|---|---|
| **RTT waiting times** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/), [2026-27 data](https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-data-2026-27/)) | Elective waiting list by weeks waited. Provider × commissioner × treatment function. Trust level only: one trust code covers all its sites (RH5 can't split Musgrove from Yeovil). | Full CSV zip plus xlsx. Hashed file URLs, no API. | Monthly. Full CSV zip about 3 MB (Sep 2026). | N, S: "How many Somerset FT ophthalmology patients have waited over 52 weeks?" | Low (already built) | `Provider Parent Org Code` is the provider's ICB (RH5 → QSL). Filter on the seven ICB codes. |
| **A&E attendances and emergency admissions** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/), [2026-27](https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/ae-attendances-and-emergency-admissions-2026-27/)) | Attendances and 4-hour breaches by A&E type. Trust level, plus some GP-run type 3 units. ECDS activity and performance xlsx (12-hour waits) alongside. | CSV (28 KB) and xls, ECDS xlsx (about 730 KB). | Monthly. Next publication 10 December 2026. | N: "What share of RUH Bath A&E patients were seen within 4 hours last month?" | Low (already built) | `Parent Org` = `NHS ENGLAND SOUTH WEST` |
| **Cancer waiting times** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/cancer-waiting-times/), [2026-27 monthly](https://www.england.nhs.uk/statistics/statistical-work-areas/cancer-waiting-times/monthly-data-and-summaries/2026-27-monthly-cancer-waiting-times-statistics/)) | 28-day faster diagnosis, 31-day and 62-day standards by cancer type and route. Provider and commissioner basis. | Combined CSV (about 4.6 MB). | Monthly, first released as provisional. | N, P, R: "How does North Bristol's 62-day performance for urology compare with the region?" | Low (already built) | `Parent_Org` = `South West` |
| **Diagnostics DM01** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/diagnostics-waiting-times-and-activity/)) | Waiting list and activity for 15 key tests. Provider × commissioner × test. | Full extract CSV zip (about 1.3 MB). | Monthly. | N, S (imaging and endoscopy suppliers): "Which South West trusts have the most patients waiting over 6 weeks for an MRI?" | Low (already built) | `Provider Parent Org Code` is the ICB |
| **Corridor care (UEC daily sitrep)** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/corridor-care-urgent-and-emergency-care-daily-situation-reports/)) | Patients in corridor care: monthly average and daily, by provider, ICB and region. Labelled experimental. Data is immature and guidance is applied unevenly. | xlsx and CSV (about 3 MB a month). | Monthly. Earliest file listed is May 2026. | N: "How many patients a day were in corridor care at Yeovil in October?" | Low (already built) | `Region` = `SOUTH WEST` on trust rows. The region total row has `Org Code` Y58. |
| **Ambulance Quality Indicators (AmbSYS/AmbCO)** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/ambulance-quality-indicators/)) | Response times, calls and clinical outcomes by ambulance trust. | One time-series CSV (1.5 MB) and xlsx. File names change with each release. | Monthly (AmbCO lags about 4 months). | N: "What was SWASFT's mean Category 2 response time in October?" | Low (already built) | `Region` = `Y58` (the column mixes codes and names). RYF (SWASFT) appears under Y58. |
| **Community health services waiting lists** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/community-health-services-waiting-lists/)) | Community waiting lists by service and weeks waited. Provider level. | xlsx (1.4 MB). | Monthly. | N: "How long are children waiting for community paediatrics in Somerset?" | Low (already built) | Region/ICB column unconfirmed. Map provider to ICB with ODS. |
| **Bed availability and occupancy (KH03)** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/bed-availability-and-occupancy/), [overnight](https://www.england.nhs.uk/statistics/statistical-work-areas/bed-availability-and-occupancy/bed-data-overnight/)) | Available and occupied beds by sector, specialty for some tables. Every NHS organisation with beds. Trust level. | xlsx per quarter, plus KH03 time-series CSVs (2024 files). | Quarterly (Q2 2026-27 is the latest). Size unconfirmed. | N, S: "What was Somerset FT's general and acute bed occupancy last quarter?" | Low–medium (xlsx layout) | Region column unconfirmed. Map with ODS. |
| **UEC daily sitrep** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/uec-sitrep/)) | General and acute beds, escalation beds, critical care, long-stay patients. Acute trusts. | xlsx (format of the 2026 files unconfirmed). | Frequency unconfirmed. | N: "How many escalation beds did RUH open this week?" | Medium | Unconfirmed |
| **Acute provider table** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/acute-provider-table/)) | 8 headline statistics (A&E, RTT, cancer, diagnostics) for every acute trust in one table. | xlsx, plus a time-series CSV. | Monthly. Earliest release July 2025. Since April 2026, A&E uses the acute-trust footprint. | N, S: "Rank SW acute trusts on the main access standards." Also a cross-check for our own sums. | Low | Unconfirmed |
| **Discharge delays** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/discharge-delays/)) | Discharge Ready Date metrics: delays from ready-for-discharge to actual discharge. Acute trusts. | Format unconfirmed. | Monthly. | N, S (social care and step-down providers): "How many days are patients delayed after being ready to leave?" | Medium | Unconfirmed |
| **Cancelled elective operations** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/cancelled-elective-operations/)) | Last-minute cancellations, and those not re-booked within 28 days. Trust level. | xls (unconfirmed) plus PDF commentary. | Quarterly. | N | Low | Unconfirmed |
| **Virtual ward** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/virtual-ward/)) | Capacity and occupancy. ICB level (unconfirmed). | xlsx, about 39 KB a month. | Monthly. | N, S (remote monitoring firms): "How full are Devon's virtual wards?" | Low | Unconfirmed |
| **Friends and Family Test** ([landing](https://www.england.nhs.uk/statistics/friends-and-family-test/)) | Patient recommend scores by setting. Trust and site (site level unconfirmed). | xlsx (unconfirmed). | Monthly. | N | Medium (many files per setting) | Unconfirmed |
| **PROMs** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/proms/)) | Health gain after hip and knee replacement. National monthly. Organisation-level and record-level data each quarter. | Format unconfirmed. | Monthly national, quarterly by organisation. | N, P, S (orthopaedic device firms), R | Medium | Unconfirmed |
| **VTE risk assessment** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/vte/)) | Share of admitted patients risk-assessed for VTE. Trust level. | Format unconfirmed. | Quarterly (Q1 2026/27 is the latest). | N, P | Low | Unconfirmed |
| **Diagnostic Imaging Dataset** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/diagnostic-imaging-dataset/)) | Imaging tests by modality, summarised from patient-level data. Provider level (unconfirmed). | xlsx tables. | Monthly provisional, finalised yearly. | S, R | Medium | Unconfirmed |
| **Patient safety (LFPSE, Never Events)** ([landing](https://www.england.nhs.uk/statistics/statistical-work-areas/patient-safety/)) | Incident reporting statistics (restarted April 2025 on LFPSE). Monthly Never Events. | Format unconfirmed. | Monthly. | N, S | Medium | Unconfirmed |
| **Others on the index** | Mixed-sex accommodation, Martha's Rule, intermediate care, community bed audit, continuing healthcare, urgent community response, screening, vaccinations, genomic testing, wheelchairs, IUC/NHS 111. Same index page. | Mostly xlsx. | Varies. | Mostly N | Low–medium | Unconfirmed |

Discontinued: Hospital Activity, Delayed Transfers of Care, Combined Performance Summary, Critical Care Capacity, Winter Daily Sitreps and others. The index marks them "(Discontinued)". Do not build on them.

## 2. NHS England Digital publications

Licence for all: OGL plus the attribution line (see above). Each series page lists its "Geographical granularity", quoted here.

| Source | Contains, level | Format | Updates, size | Licence, suppression | Audiences: example | Difficulty | South West filter |
|---|---|---|---|---|---|---|---|
| **MHSDS monthly** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/mental-health-services-monthly-statistics)) | Hundreds of mental health measures. Provider, ICB, sub-ICB, region. | Zipped long-format CSV (main file 4 MB, time series 31 MB). | Monthly (Sep 2026, published 12 Nov). | Small numbers shown as `*`. Sub-national counts rounded to the nearest 5 (this comes from the project's own handling in `chat_server.py`; confirm against the MHSDS metadata). Never sum across MEASURE_IDs. | N, R: "How many under-18s were in contact with Somerset mental health services?" | Medium (already partly built) | `BREAKDOWN` + `PRIMARY_LEVEL` codes (e.g. ICB or provider code). Filter on ICB or provider codes. |
| **Learning disability and autism (AT + MHSDS)** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/learning-disability-services-statistics)) | Inpatients with a learning disability or autism. Region, NHS trust. | xlsx (11 MB) plus CSV. | Monthly. | Unconfirmed | N, R | Low (already built) | Unconfirmed |
| **NHS workforce statistics** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/nhs-workforce-statistics), [Sep 2026](https://digital.nhs.uk/data-and-information/publications/statistical/nhs-workforce-statistics/september-2026)) | Hospital and community staff headcount and FTE by staff group. Trust and region. Turnover, reasons for leaving. | xlsx plus CSV zips (turnover 2 MB; trust tables size unconfirmed). | Monthly. | Rounding unconfirmed | N, S (staffing agencies), R: "How many nurses does North Bristol employ, and how fast are they leaving?" | Low–medium | Unconfirmed. Map with ODS. |
| **SHMI** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/shmi), [Nov 2026](https://digital.nhs.uk/data-and-information/publications/statistical/shmi/2026-11)) | Hospital mortality ratio. Trust and **hospital site**. | Data zip (4 MB). | Monthly (rolling 12 months). Accredited official statistics. | Unconfirmed | N, R: "Is Weston's mortality ratio higher than expected?" | Low | Unconfirmed |
| **Written complaints** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/data-on-written-complaints-in-the-nhs)) | Complaints by trust, **hospital site**, GP and dental practice. | Format unconfirmed. | Yearly. | Unconfirmed | N | Low (already built) | Unconfirmed |
| **ERIC (estates)** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/estates-returns-information-collection)) | Estates costs, backlog maintenance, energy. Trust and site (site level unconfirmed). | Format unconfirmed. | Yearly. | Unconfirmed | S (facilities, energy, construction): "What is RUH's high-risk backlog maintenance bill?" | Medium | Unconfirmed |
| **PLACE** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/patient-led-assessments-of-the-care-environment-place)) | Patient-led assessments of cleanliness, food and so on. Site level (unconfirmed). | Format unconfirmed. | Yearly (2025 is the latest). In the 2026 statistics consultation. | Unconfirmed | N, S | Low | Unconfirmed |
| **Hospital admitted patient care activity (HES annual)** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/hospital-admitted-patient-care-activity)) | Admissions by diagnosis and procedure. Provider and region. | xlsx (unconfirmed). | Yearly (2025-26). | HES rules round small numbers; detail unconfirmed. | P, R, S: "How many hip replacements did each SW trust do last year?" | Medium–high (big pivot tables) | Unconfirmed |
| **Hospital outpatient activity** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/hospital-outpatient-activity)) | Outpatient appointments. Provider level (unconfirmed). | Unconfirmed | Yearly | Unconfirmed | P, R, S | Medium–high | Unconfirmed |
| **Provisional monthly HES** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/provisional-monthly-hospital-episode-statistics-for-admitted-patient-care-outpatient-and-accident-and-emergency-data)) | Granularity: **Country only**. | — | Monthly | — | R | — | None: no use for a regional site |
| **Community services statistics** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/community-services-statistics-for-children-young-people-and-adults)) | Community care activity (CSDS). | Unconfirmed | Monthly (unconfirmed) | Unconfirmed | N | Medium | Unconfirmed |
| **NHS Talking Therapies** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/nhs-talking-therapies-monthly-statistics-including-employment-advisors)) | Access, waits, recovery. | Unconfirmed | Monthly | Unconfirmed | N, R | Medium | Unconfirmed |
| **Maternity services monthly** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/maternity-services-monthly-statistics)) | Maternity measures by provider (unconfirmed). | Unconfirmed | Monthly | Unconfirmed | N, R | Medium | Unconfirmed |
| **Out of area placements** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/out-of-area-placements-in-mental-health-services)) | Mental health out-of-area placements. Also in the MHSDS zips (6 MB). | Zip CSV | Monthly | Unconfirmed | N | Medium | Unconfirmed |
| **Mental Health Act annual** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/mental-health-act-statistics-annual-figures)) | Detentions | Unconfirmed | Yearly | Unconfirmed | N, R | Medium | Unconfirmed |
| **GP: appointments** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/appointments-in-general-practice), [Oct 2026](https://digital.nhs.uk/data-and-information/publications/statistical/appointments-in-general-practice/october-2026)) | Appointments by mode, wait and staff role. Region, ICB, sub-ICB, practice. "Official statistics in development". | CSV zips: regional 4 MB, practice 21 MB, daily 55 MB, PCN 65 MB. | Monthly | Unconfirmed | N, S | Medium | Regional file has ICB/region codes (columns unconfirmed) |
| **GP: workforce** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/general-and-personal-medical-services)) | GPs, nurses, other staff. ICB, sub-ICB, practice, region. | Unconfirmed | Monthly | Unconfirmed | N, S | Medium | Unconfirmed |
| **GP: patients registered** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/patients-registered-at-a-gp-practice)) | List sizes by age and sex. Practice, PCN, ICB, region. Tagged open data. | CSV (unconfirmed) | Monthly | Unconfirmed | All (denominators for per-head rates) | Low | Unconfirmed |
| **QOF** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/quality-and-outcomes-framework-achievement-prevalence-and-exceptions-data)) | Disease prevalence and achievement. Practice up to country. | Unconfirmed | Yearly | Unconfirmed | P, R: "How common is recorded diabetes in Somerset practices?" | Medium | Unconfirmed |
| **National Diabetes Audit** ([series](https://digital.nhs.uk/data-and-information/publications/statistical/national-diabetes-audit)) | Diabetes care processes and outcomes. | Unconfirmed | Varies | Unconfirmed | P, R | Medium | Unconfirmed |
| **Sickness absence, vacancies** ([absence](https://digital.nhs.uk/data-and-information/publications/statistical/nhs-sickness-absence-rates), [vacancies](https://digital.nhs.uk/data-and-information/publications/statistical/nhs-vacancies-survey)) | Staff absence and vacancy rates. Trust or region (unconfirmed). | Unconfirmed | Monthly / quarterly (unconfirmed) | Unconfirmed | N, S | Low–medium | Unconfirmed |

## 3. Prescribing and medicines (NHSBSA)

Portal: <https://opendata.nhsbsa.net/> (CKAN, 2,284 datasets). API: CKAN Action API at `https://opendata.nhsbsa.net/api/3/action/...`. I tested `package_show`, `datastore_search` and `datastore_search_sql`; the SQL call needs `resource_id` as well as `sql`, and no key. Licence: OGL 3.0, plus the copyright statement and AI disclosure above. Suppression: none mentioned on the pages.

| Source | Contains, level | Format, API | Updates, size | Audiences: example | Difficulty | South West filter |
|---|---|---|---|---|---|---|
| **English Prescribing Dataset with SNOMED** ([page](https://opendata.nhsbsa.net/dataset/english-prescribing-dataset-epd-with-snomed-code)) | Every primary-care prescription item dispensed in the community: items, quantity, NIC, actual cost, BNF and SNOMED codes, by **GP practice** (with ICB and region columns). Hospital cost-centre prescribing is included; PGDs and dental are not. The old [EPD](https://opendata.nhsbsa.net/dataset/english-prescribing-data-epd) (2014 to June 2025) is retired. | CSV and zip (zip links are pre-signed and expire after an hour). Datastore SQL works: I summed Somerset (QSL) items for Sep 2026 server-side. | Monthly, about the 20th, two-month lag. **About 7.7 GB of CSV a month** (CKAN `size`), about 17 million rows. | P, R, N: "How many items of apixaban were prescribed in BNSSG practices last month, and at what cost?" | Medium through the SQL API; high if downloading files | `REGIONAL_OFFICE_CODE` = `Y58`; `ICB_CODE` |
| **Prescription Cost Analysis, monthly** ([page](https://opendata.nhsbsa.net/dataset/prescription-cost-analysis-pca-monthly-data); [annual statistics](https://www.nhsbsa.nhs.uk/statistical-collections/prescription-cost-analysis-england)) | Items and NIC by product, supplier and dispenser type. **Region and ICB** level. | CSV, zip, datastore | Monthly, about 230 MB a month | P: "What is Devon ICB's monthly spend on a given inhaler brand?" | Low–medium | `REGION_CODE` = `Y58`; `ICB_CODE` |
| **Secondary Care Medicines Data (SCMD), provisional** ([page](https://opendata.nhsbsa.net/dataset/secondary-care-medicines-data-indicative-price)); **finalised** (CKAN id `finalised-secondary-care-medicines-data-scmd-with-indicative-price`) | Medicines issued from hospital pharmacy stock, by **NHS trust** and dm+d product (VMP SNOMED), with quantity and indicative cost. The indicative cost **overstates real spend** because confidential discounts are left out; some rows have a blank cost. Not official statistics. | CSV, datastore | Monthly, two-month lag, from April 2021. About 42 MB a month (provisional). | **P** (main hospital-medicines source), R, N: "Which SW trusts use the most adalimumab biosimilar, and is it rising?" | Low | `ODS_CODE` (trust only). Map with ODS. |
| **BNF / SNOMED reference** (CKAN `bnf-code-information-current-year`, `bnf-snomed-mapping`) | Code lookups | CSV | Varies | All (lookups) | Low | n/a |
| **Dispensing contractors' data** ([page](https://www.nhsbsa.nhs.uk/prescription-data/dispensing-data/dispensing-contractors-data)) | Pharmacy-level dispensing | Unconfirmed | Monthly (unconfirmed) | P, S | Medium | Out of scope (pharmacies) |
| **OpenPrescribing** ([site](https://openprescribing.net/), [API](https://openprescribing.net/api/)) | Bennett Institute tool built on NHSBSA data, practice to ICB. Search results say the code is MIT and the data is used under OGL (unconfirmed). | API (pages returned 403 Cloudflare to automated fetches; not read) | Unconfirmed | P, R | Use NHSBSA directly: it is the original source, which our provenance rule prefers. | As EPD |

## 4. Organisations: ODS

| Item | Detail |
|---|---|
| What | Every NHS organisation and site: codes, names, addresses, roles, parent and child relationships, open and close dates. The backbone for every South West filter. |
| URLs | [ODS service](https://digital.nhs.uk/services/organisation-data-service) · [ORD API page](https://digital.nhs.uk/developer/api-catalogue/organisation-data-service-ord) · API base `https://directory.spineservices.nhs.uk/ORD/2-0-0/` (open, no key) · Data Search and Export (CSV/Excel, linked from the service page) · bulk XML through TRUD (sign-up) |
| Licence | "ODS data is published under Open Government Licence" (service page). The ORD API page also says the API "can only be used to support the delivery of health and social care" and should stay under 5 requests a second. Whether a public information site counts is unconfirmed: ask ODS, or use the CSV/TRUD downloads for bulk. |
| Status | The ORD API is "under review for deprecation". The replacement named is the Organisation Data Terminology FHIR API (its catalogue URL was unconfirmed: my guess returned 404). |
| Size, updates | Changes daily. A region pull is a few hundred calls. |
| Audiences | All. S: "Which hospital sites does Royal United Hospitals Bath run?" |
| Difficulty | Low (already used in `estate.py`). Gotchas are in `CLAUDE.md`: `Offset=0` returns 406; merged trusts still say Active; one building can have dozens of records. |
| South West filter | Region Y58 → seven ICBs (RE2) → trusts (RE5/RE8) → sites. Relationship queries accept only RelTypeId, TargetOrgId, RelStatus, LastChangedDate, Limit, _format, Offset. |

## 5. Public health: OHID Fingertips

| Item | Detail |
|---|---|
| What | 38 profiles (Public Health Outcomes Framework, National General Practice Profiles, Cancer Services, Cardiovascular Disease, Diabetes, Mental Health and others). Indicators at many area types, including Acute Trust (14), General Practice (7), ICB (221), Sub-ICB (66), PCN (204), NHS regions (223), local authorities, MSOA/LSOA. |
| URLs | [Fingertips](https://fingertips.phe.org.uk/) · [API](https://fingertips.phe.org.uk/api) · Swagger spec `https://fingertips.phe.org.uk/swagger/docs/v1` (113 paths, including `/api/all_data/csv/by_profile_id`, `/api/all_data/csv/by_indicator_id`, `/api/indicator_metadata/csv/by_profile_id`, `/api/area_types`, `/api/profiles`). No key. |
| Licence | "All content is available under the Open Government Licence, except where otherwise stated". Suggested citation: "Office for Health Improvement and Disparities. Public health profiles. 2026". Suppression varies by indicator (unconfirmed). |
| Updates, size | Indicator by indicator (frequency unconfirmed). Size of a whole profile as CSV unconfirmed. |
| Audiences | P, R, N: "What is diagnosed hypertension prevalence across Somerset practices compared with England?" |
| Difficulty | Low–medium: a clean API, but each indicator has its own definition, period and confidence intervals. |
| South West filter | Parent area codes per area type. The exact South West region code is unconfirmed. Get it from `/api/areas/by_area_type` or `/api/areas/by_parent_area_code` (both are in the Swagger spec). |

## 6. Regulators and quality

| Source | Contains, level | Format, API | Updates, size | Licence | Audiences: example | Difficulty | South West filter |
|---|---|---|---|---|---|---|---|
| **CQC data** ([using CQC data](https://www.cqc.org.uk/about-us/transparency/using-cqc-data), [API portal](https://api-portal.service.cqc.org.uk/)) | Every registered provider and location (NHS trusts and hospital locations included). Latest ratings by key question, service types, inspection dates. | Directory CSV (18 MB) or zip (4.2 MB). "Care directory with ratings" ODS (26.75 MB). API needs sign-up and authentication; base URL and rate limits unconfirmed. | API daily. Ratings file usually monthly. Directory usually weekly (the page warns of delays from a system move). | OGL, and "acknowledge… that you are using CQC information" | N, S, R: "What is Musgrove Park's latest CQC rating for 'safe'?" | Medium (ODS spreadsheet format, location-to-ODS mapping) | Region/ICB column unconfirmed (I didn't download the file) |
| **NHS Oversight Framework segmentation and league tables** ([page](https://www.england.nhs.uk/nhsoversightframework/segmentation/), [dashboard](https://data.england.nhs.uk/nhs-oversight-framework/overview), [CSV metadata](https://www.england.nhs.uk/long-read/nhs-oversight-framework-csv-metadata-file/)) | Trust segments 1–5 and league-table ranks by service and overall. | CSV downloads plus a dashboard | Quarterly (Q1 2026/27 is the latest) | OGL (site) | N, S: "Which segment is Somerset FT in, and what drives its rank?" | Low–medium | Unconfirmed |
| **NHS Staff Survey** ([results](https://www.nhsstaffsurveys.com/results/), [NHSE page](https://www.england.nhs.uk/statistics/statistical-work-areas/nhs-staff-survey-in-england/)) | Staff experience by trust (level unconfirmed) | Unconfirmed | Unconfirmed | Unconfirmed | N, S | Medium | Unconfirmed |
| **GP Patient Survey** ([reports](https://gp-patient.co.uk/surveysandreports), [NHSE page](https://www.england.nhs.uk/statistics/statistical-work-areas/gp-patient-survey/)) | Patient experience by practice (level unconfirmed) | Unconfirmed | Unconfirmed | Unconfirmed | N | Medium | Out of current scope (primary care) |
| **National clinical audits (HQIP)** ([programmes](https://www.hqip.org.uk/national-programmes/)) | Hospital-level audit results (stroke, hip fracture and others). Each audit publishes on its own site. | Varies | Varies | Varies, unconfirmed | N, P, R | High (one format per audit) | Varies |
| **National Joint Registry** ([site](https://www.njrcentre.org.uk/)) | Joint replacement outcomes (hospital and implant level unconfirmed) | Unconfirmed | Unconfirmed | Unconfirmed | S (device firms), R | High | Unconfirmed |
| **MBRRACE-UK** ([site](https://www.npeu.ox.ac.uk/mbrrace-uk)) | Maternal and perinatal deaths (trust-level detail unconfirmed) | Unconfirmed | Unconfirmed | Unconfirmed | N, R | High | Unconfirmed |

## 7. NICE guidance

| Item | Detail |
|---|---|
| What | Guidelines, technology appraisals, quality standards ([published guidance list](https://www.nice.org.uk/guidance/published)) |
| Access | Web pages. The [syndication API](https://www.nice.org.uk/about/what-we-do/nice-syndication-api) needs a signed licence (free in the UK), is for organisations only, and needs cyber certification. Delivery formats: html, atom+xml, NICE json and xml. |
| Licence | The NICE UK Open Content Licence for UK reuse ([reusing our content](https://www.nice.org.uk/re-using-our-content)). **Any AI use in a service must go through the API.** No training or fine-tuning of generative AI. |
| Audiences | P (TA status), N, S: "Has NICE recommended drug X, and when?" |
| Difficulty | High because of the licensing process, not the tech. A test licence runs 3–6 months before live use. |
| South West filter | n/a (national) |

## 8. Research: trials and funding

| Source | Contains | Format, API | Licence | Audiences: example | Difficulty | South West filter |
|---|---|---|---|---|---|---|
| **ISRCTN** ([registry](https://www.isrctn.com/), [FAQs](https://www.isrctn.com/page/faqs), [terms](https://www.isrctn.com/page/terms)) | UK-heavy trial registrations: title, condition, sponsor, recruitment, sites | XML API: `https://www.isrctn.com/api/query/format/default?q=...` works without a key (a query for "Somerset" returned 190 trials). API documentation is a draft. No bulk download. | Study text is CC BY 4.0 and metadata CC0 (for records from 2019 on). The site terms forbid redistributing site content except what is marked open access. | R, P: "Which trials are recruiting at Somerset FT?" | Medium (XML, free-text site names) | Free text: match site names and postcodes to ODS |
| **ClinicalTrials.gov** ([API about](https://clinicaltrials.gov/data-api/about-api)) | Global registry, including UK sites | JSON API `https://clinicaltrials.gov/api/v2/studies` (works, no key) | Terms unconfirmed | R, P | Medium (location filter results looked loose) | Location city/postcode |
| **HRA research summaries** ([page](https://www.hra.nhs.uk/planning-and-improving-research/application-summaries/research-summaries/)) | Approved research summaries | Web pages; export unconfirmed | Unconfirmed | R | Medium–high | Unconfirmed |
| **NIHR Open Data** ([portal](https://nihr.opendatasoft.com/)) | 26 datasets, including Research and Training Awards (11,385: programme, amount, dates, abstract, link to fundingawards.nihr.ac.uk), Award Holders (13,025), Infrastructure Supported Projects (88,794: centre, PI name, postcode, lat/long). | Opendatasoft API `https://nihr.opendatasoft.com/api/explore/v2.1/catalog/datasets/{id}/records` (works, no key) | Mostly OGL v3.0 (some datasets say Public Domain or none) | R, P: "How much NIHR money went to Bristol trusts for cardiovascular research?" | Low | Postcode or lat/long |

Note: the NIHR datasets name individual researchers. Show organisation-level totals, not people.

## 9. Spending, contracts, governance papers

| Source | Contains | Format | Updates | Licence | Audiences: example | Difficulty | South West filter |
|---|---|---|---|---|---|---|---|
| **Trust spend over £25k** (e.g. [Somerset FT](https://www.somersetft.nhs.uk/about-us/about-us/publication-scheme/2248-2/our-spend-over-25000/)). Older files are on [data.gov.uk](https://www.data.gov.uk/). | Payments over £25k: supplier, amount, expense type | One page per trust, CSV/xlsx, formats differ by trust | Monthly (Somerset FT listing runs Sep 2023 to Sep 2026) | Usually OGL (per trust, unconfirmed) | **S**: "Who are Somerset FT's biggest suppliers of agency staff?" | High (a different page and format for each trust; the number of SW trusts comes from ODS) | It is per trust, so you pick SW trusts by hand |
| **NHS England payments over £25k** ([page](https://www.england.nhs.uk/contact-us/pub-scheme/spend/), [2025 reports](https://www.england.nhs.uk/publication/payments-over-25k-reports-2025/)) | NHSE's own payments | Format unconfirmed | "Periodically" | OGL (site) | S | Medium | National body |
| **Contracts Finder** ([site](https://www.contractsfinder.service.gov.uk/), [API help](https://www.contractsfinder.service.gov.uk/apidocumentation)) | Public contract notices (which thresholds it covers is unconfirmed) | OCDS search API (`Published/Notices/OCDS/Search`), v2 search. Some parts need OAuth. | Live | Licence unconfirmed on the API page | S: "What contracts has BNSSG ICB advertised this year?" | Medium | Buyer name or postcode. Map to ODS by name: fiddly. |
| **Find a Tender** ([site](https://www.find-tender.service.gov.uk/), [developer docs](https://www.find-tender.service.gov.uk/Developer/Documentation)) | Public procurement notices (threshold coverage unconfirmed) | OCDS release and record packages API, daily XML zips (also on data.gov.uk) | Live / daily | OGL v3 | S | Medium | Buyer fields. Procurement Act 2023 coverage unconfirmed. |
| **NHS England Board Integrated Performance Report** (e.g. [Nov 2026 IPR](https://www.england.nhs.uk/wp-content/uploads/2026/11/board-paper-item-4-integrated-performance-report-november-2026.pdf), [Oct 2026](https://www.england.nhs.uk/wp-content/uploads/2026/09/board-meeting-oct-26-item-5-integrated-performance-report.pdf)) | National headline metrics and targets (England only) | PDF; no stable index page found | Each board meeting | OGL (site) | N: the "England figure" the site compares against | Medium (PDF; already used in `metrics/registry.json`) | National only |
| **Trust board papers** (e.g. [Somerset FT board meetings](https://www.somersetft.nhs.uk/about-us/about-us/our-leadership-and-governance/trust-board-sub-committees/trust-board-meetings/)) | Integrated performance reports, finance, risk, ward-level staffing | Large PDFs, one site per trust | Every 1–2 months | Unconfirmed per trust | N, S: "What did RUH's board say about its financial plan?" | High (PDF, inconsistent, needs extracting text: risky for "every number traceable") | Per trust |
| **Trust accounts (TAC data)** ([page](https://www.england.nhs.uk/financial-accounting-and-reporting/nhs-providers-tac-data-publications/)) | Income, expenditure and balance sheet lines for every trust and FT | xlsx, one per year (2024/25 is the latest listed) | Yearly, about a year behind | OGL (site) | S, N: "What did Somerset FT spend on agency staff in 2024/25?" | Medium | Map trust codes with ODS |

## 10. Other useful context

| Source | Use | Notes |
|---|---|---|
| [UKHSA data dashboard](https://ukhsa-dashboard.data.gov.uk/) / [API](https://api.ukhsa-dashboard.data.gov.uk/) | Infectious disease, by region and local authority | JSON API (root returns `themes`). Licence unconfirmed. |
| [ONS Open Geography Portal](https://geoportal.statistics.gov.uk/) | ICB, local authority and LSOA boundaries and lookups for maps | Open, licence per dataset |
| [English indices of deprivation 2025](https://www.gov.uk/government/statistics/english-indices-of-deprivation-2025) | Deprivation context by LSOA | xlsx/CSV |
| [NHS website datasets](https://www.nhs.uk/about-us/nhs-website-datasets/) | Service directory (hospitals, GPs) | Format and licence unconfirmed |

---

## Recommendations

### First wave (about 10, for launch within a month)

**A. Already built for Somerset: widen to the South West.** This is the cheapest value: change `ORGS` to "every org whose ICB is one of the seven". The checks and pinned figures already exist.

| # | Source | Why | South West filter |
|---|---|---|---|
| 1 | RTT | Most-asked NHS question | `Provider Parent Org Code` in the seven ICBs |
| 2 | A&E + ECDS 12-hour | Urgent care headline | `Parent Org` = NHS ENGLAND SOUTH WEST |
| 3 | Cancer waiting times | Pharma and NHS interest | `Parent_Org` = South West |
| 4 | Diagnostics DM01 | Supplier interest (imaging, endoscopy) | ICB parent code |
| 5 | Corridor care, ambulance, community waits, MHSDS, LDA | Already have scripts and metric pages | `Region` / `Y58` / ICB codes |

**B. New, picked for value against effort.**

| # | Source | Why | Difficulty | South West filter |
|---|---|---|---|---|
| 6 | **ODS (ORD API, or the CSV export)** | The region → ICB → trust → site map that every filter needs. Ask ODS about the "delivery of health and social care" clause. | Low | Is the filter: Y58 → ICBs (RE2) → trusts (RE5/RE8) |
| 7 | **Secondary Care Medicines Data** | The only open hospital-medicines data at trust level. Main draw for pharma. CKAN API, about 42 MB a month. Show the indicative-cost caveat and the NHSBSA AI disclosure. | Low | Join `ODS_CODE` to the ODS South West trust list (no region column) |
| 8 | **SHMI** | Trust and site level, monthly, one 4 MB zip, accredited statistics | Low | Join the trust code to the ODS South West list (region column unconfirmed) |
| 9 | **NHS workforce statistics** | Trust-level staffing and turnover, monthly. Serves NHS staff and suppliers. | Low–medium | Join the trust code to the ODS South West list (region column unconfirmed) |
| 10 | **CQC ratings** | Location-level quality. Everyone asks for it. OGL plus an acknowledgement. | Medium | Join the provider or location ODS code to the ODS list (region column unconfirmed) |
| 11 | **KH03 beds + NOF league tables** | Capacity and the official league position, both trust level | Low–medium | Join the trust code to the ODS South West list (region columns unconfirmed) |

The **Acute provider table** is a free cross-check: NHS England's own monthly figures for the same 8 metrics. It can back the "recompute published figures" tests.

### Second wave

- **Prescribing at practice level (EPD with SNOMED)** through `datastore_search_sql`, plus **PCA** (ICB level), once Alex decides on primary care. Very high pharma value. Never download whole months (7.7 GB).
- **Fingertips**: practice, ICB and trust indicators for prevalence and outcomes context.
- **NIHR awards + ISRCTN**: research questions by place. Low–medium effort, clean APIs.
- **Contracts Finder + Find a Tender**: the supplier audience. Needs buyer-to-ODS matching.
- **More NHS England sets**: discharge delays, UEC sitrep, cancelled operations, virtual wards, FFT, VTE, PROMs.
- **NHS England Digital annual sets**: HES admitted and outpatient activity (procedure counts by trust), written complaints (already built for Somerset), ERIC, PLACE, staff survey.
- **GP practice sets**: appointments, workforce, list sizes, QOF. If primary care comes into scope, list sizes come first, as the denominator.
- **TAC trust accounts**: yearly finance.

### Avoid, or defer, and why

| Source | Reason |
|---|---|
| NICE guidance content in AI answers | Needs a signed syndication licence, cyber certification and an organisation applicant. AI use outside the API isn't allowed. Linking to NICE pages by URL is fine. Content inside answers is not, until a licence exists. |
| Provisional monthly HES | Country level only |
| Discontinued NHS England series | No future data |
| Trust board papers as a data source | PDFs in different formats on a separate website for each trust, and numbers can't be checked against a published file. Use them only as linked context. |
| Trust spend over £25k at launch | A different format per trust, so a lot of manual work. Revisit for the supplier audience after launch. |
| OpenPrescribing scraping | Blocked to automated fetches. NHSBSA is the original source anyway. |
| Whole-month EPD downloads | 7.7 GB a month. Use server-side SQL. |
| HES record-level or any data needing DARS approval | Not open data, and patient-level (`CLAUDE.md`: never). |
| Corridor care as a hard ranking | Experimental, applied unevenly. Show it with that warning (keep it, but caveat it). |

### Still to settle

- Primary-care scope: needed for EPD, GP appointments and QOF.
- Whether a public site meets the ORD API's "support the delivery of health and social care" condition, or whether to use ODS bulk downloads.
- The outcome of NHS England's 2026 statistical publications consultation: which series merge or change frequency.
