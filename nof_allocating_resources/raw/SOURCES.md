# Raw sources

Every file here was downloaded on **2026-12-05** and is kept unchanged. Licence for all NHS England / NHS Digital statistical files is the **Open Government Licence v3.0** unless stated. No logins or registration were needed for anything listed here.

`files.digital.nhs.uk` is NHS England's file host for publications that came over from NHS Digital, so it counts as an official domain.

## Report being replicated

| File | URL | Publisher | Notes |
|---|---|---|---|
| `../reference/ipr_november_2026.pdf` (+ `.txt`) | https://www.england.nhs.uk/wp-content/uploads/2026/11/board-paper-item-4-integrated-performance-report-november-2026.pdf | NHS England | Board 24 Nov 2026, pp.18–25 cover Allocating resources. Provided by the user; URL from a web search, not re-downloaded |
| `ipr_checkpoints/board-meeting-oct-26-item-5-integrated-performance-report.pdf` | https://www.england.nhs.uk/wp-content/uploads/2026/09/board-meeting-oct-26-item-5-integrated-performance-report.pdf | NHS England | October 2026 IPR, used as an earlier checkpoint (p.19 summary table) |

## Definitions (web pages, not downloaded; read 2026-12-05)

- NHS Oversight Framework 2026/27, Annex B metric list: https://www.england.nhs.uk/long-read/nhs-oversight-framework-2026-27/. Gives metric names only.
- NOF technical metric specification: https://www.england.nhs.uk/long-read/nhs-oversight-framework-technical-metric-specification-document-2025-26/. Still the 2025/26 version, and it says *"will be updated with 2026/27 metric details … in the interim please contact england.nhs.oversightandassessment@nhs.net"*. **The 2026/27 definitions are therefore not public.**
- NOF CSV metadata (Q1 2026/27): https://www.england.nhs.uk/long-read/nhs-oversight-framework-csv-metadata-file/. Trust-level only, with none of these ICB metrics.
- RTT user guidance (missing-data method): https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-statistics-user-guidance/

## rtt/ — Referral to Treatment waiting times (NHS England)

Data pages: https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-data-2026-27/ and …/rtt-data-2025-26/. URL prefix for all files: `https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/`

| File | URL suffix | Period | Published (folder) |
|---|---|---|---|
| Full-CSV-data-file-Sep26-ZIP-3M-ojyW5x.zip | 2026/11/… | Sep-26 | Nov 2026 (copied from `../reference/rtt_full_csv_sep26.zip`, identical bytes) |
| Full-CSV-data-file-Aug26-ZIP-3M-vjgRdG.zip | 2026/10/… | Aug-26 | Oct 2026 |
| Full-CSV-data-file-Jul26-ZIP-4M-97ylx5.zip | 2026/09/… | Jul-26 | Sep 2026. Base month for RNS estimate |
| Full-CSV-data-file-Jun26-ZIP-3M-6jPlxd.zip | 2026/08/… | Jun-26 | Aug 2026. Base month for RK9 estimate |
| Full-CSV-data-file-Mar26-ZIP-3M-revised.zip | 2026/07/… | Mar-26 (revised) | Jul 2026. Base month for RA9 estimate |
| Full-CSV-data-file-Sep25-ZIP-4M-revised.zip | 2026/02/… | Sep-25 (revised) | Feb 2026. Only the revised file is linked |
| Full-CSV-data-file-Jun25-ZIP-4M-revised.zip | 2026/02/… | Jun-25 (revised) | Feb 2026. Base month for RHQ estimate |
| RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Sep26-XLS-140K-ojyW5x.xlsx | 2026/11/… | Apr-07 to Sep-26 | Nov 2026 |
| Missing-data-adjustments-to-Sep26-XLSX-105K-ojyW5x.xlsx | 2026/11/… | provider estimates, Aug-07 to Sep-26 | Nov 2026 |
| Sep26-RTT-SPN-publication-PDF-391K-ojyW5x.pdf | 2026/11/… | Sep-26 statistical press notice | Nov 2026 |

## community/ — Community Services Statistics (CSDS), NHS England

Publication page: https://digital.nhs.uk/data-and-information/publications/statistical/community-services-statistics-for-children-young-people-and-adults

| File | URL | Period | Published |
|---|---|---|---|
| csds-aug26-exp-core-data.zip | https://files.digital.nhs.uk/37/55BF36/csds-aug26-exp-core-data.zip | Aug-26 (refreshed/performance) | 3 Nov 2026 |
| csds-jul26-exp-core-data.zip | https://files.digital.nhs.uk/B6/9CDDEE/csds-jul26-exp-core-data.zip | Jul-26 (refreshed) | 6 Oct 2026 |
| csds-aug25-exp-core-data.zip | https://files.digital.nhs.uk/D7/F0791E/csds-aug25-exp-core-data.zip | Aug-25 (refreshed) | 4 Nov 2025 |
| csds-aug26-exp-prov-data.zip | https://files.digital.nhs.uk/FE/BE42B9/csds-aug26-exp-prov-data.zip | Aug-26 provisional (comparison only) | 6 Oct 2026 |
| csds-exp-metadata-v3-2.xlsx | https://files.digital.nhs.uk/6A/664A93/csds-exp-metadata-v3-2.xlsx | measure definitions | – |

## cancer/ — NDRS Rapid Cancer Registration Data

See the "cancer" section of `../FINDINGS.md` for the access route. The IPR links the dashboard at https://nhsd-ndrs.shinyapps.io/rcrd/, which is on shinyapps.io, not an NHS domain, so it was **not scraped**.

| File | URL | Notes |
|---|---|---|
| using_rcrd_to_measure_ed_technical_document_cas2610.html | https://digital.nhs.uk/binaries/content/assets/website-assets/national-disease-registration-service/rcrd/using_rcrd_to_measure_ed_technical_document_cas2610.html | NDRS (NHS England) technical document, October 2026 data cut. Embeds national quarterly staged / stage 1–2 counts for 2018 Q1 to 2026 Q2 plus a "2026-3" row, and ICB counts for 5 cancer groups by financial year. Publication date and licence not stated (OGL likely, unconfirmed) |

Definition page (read, not downloaded): https://digital.nhs.uk/ndrs/data/data-sets/rcrd/using-rcrd-to-measure-stage

## mental_health/ — Mental Health Services Monthly Statistics (MHSDS), NHS England

Publication page: https://digital.nhs.uk/data-and-information/publications/statistical/mental-health-services-monthly-statistics

| File | URL | Period | Published |
|---|---|---|---|
| MHSDS Data_SepPerf_2026.zip | https://files.digital.nhs.uk/6B/328D2A/MHSDS%20Data_SepPerf_2026.zip | Sep-26 performance (rolling Jul–Sep 2026) | 12 Nov 2026 |
| MHSDS Data_AugPerf_2026.zip | https://files.digital.nhs.uk/23/69941D/MHSDS%20Data_AugPerf_2026.zip | Aug-26 performance | 8 Oct 2026 |
| MHSDS Data_SepPerf_2025.zip | https://files.digital.nhs.uk/37/F09D35/MHSDS%20Data_SepPerf_2025.zip | Sep-25 performance | 13 Nov 2025 |
| MHSDS Data_SepFinal__2025.zip | https://files.digital.nhs.uk/52/1C0E1B/MHSDS%20Data_SepFinal__2025.zip | Sep-25 end-of-year final | not established |
| mhsds-combined-metadata-11112026.xlsx | https://digital.nhs.uk/binaries/content/assets/website-assets/data-and-information/datasets/mhsds/statistics-and-reports/mhsds-combined-metadata-11112026.xlsx | measure definitions | 11 Nov 2026 |

## gp_appointments/ — Appointments in General Practice, NHS England (Official Statistics in Development)

Publication page: https://digital.nhs.uk/data-and-information/publications/statistical/appointments-in-general-practice (Sep-26 release: …/september-2026)

| File | URL | Period | Published |
|---|---|---|---|
| GP_Appointment_Publication_Summary_September_2026.xlsx | https://files.digital.nhs.uk/D5/09D30A/GP_Appointment_Publication_Summary_September_2026.xlsx | Sep-26 (Table 1a back series to Nov-24) | 29 Oct 2026 |
| GP_Appointment_Publication_Summary_August_2026.xlsx | https://files.digital.nhs.uk/F6/B2E602/GP_Appointment_Publication_Summary_August_2026.xlsx | Aug-26 | 24 Sep 2026 |
| GP_Appointment_Publication_Summary_October_2026.xlsx | https://files.digital.nhs.uk/53/CC595C/GP_Appointment_Publication_Summary_October_2026.xlsx | Oct-26 (shows Sep-26 revision) | 26 Nov 2026 |
| GP_Appointment_Publication_Summary_September_2025.xlsx | https://files.digital.nhs.uk/48/34FC8B/GP_Appointment_Publication_Summary_September_2025.xlsx | Sep-25 (no urgent table yet) | 30 Oct 2025 |
| National_Overview_Sep26.csv | https://files.digital.nhs.uk/2D/896A7A/National_Overview_Sep26.csv | Apr-24 to Sep-26 | 29 Oct 2026 |
| Practice_Level_Crosstab_Sep_25.zip | https://files.digital.nhs.uk/8F/14C367/Practice_Level_Crosstab_Sep_25.zip | Jul–Sep 2025 | 30 Oct 2025 |
