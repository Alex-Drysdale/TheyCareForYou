# Replicating the IPR "Allocating resources" metrics from open data

Target: NHS England Integrated Performance Report (IPR), board meeting 24 Nov 2026, pp.18–25 (`reference/ipr_november_2026.pdf`). Work done 2026-12-05. Downloads are listed in `raw/SOURCES.md`. Run scripts from this folder with `python -I scripts/<name>.py`; they write `out/*.json`. RTT, community, MH and GP scripts were re-run and re-checked on 2026-12-05.

**Definitions.** The NHS Oversight Framework 2026/27 (https://www.england.nhs.uk/long-read/nhs-oversight-framework-2026-27/, Annex B) gives metric names only. The technical specification (https://www.england.nhs.uk/long-read/nhs-oversight-framework-technical-metric-specification-document-2025-26/) is still the 2025/26 version, which has none of these ICB metrics; it says 2026/27 details are available from england.nhs.oversightandassessment@nhs.net. So every definition below comes from the source publication's own metadata. Choices confirmed only by numbers matching are marked *inferred*.

## Summary

| Metric | Replicated? | Ours vs report |
|---|---|---|
| RTT waiting list incl. estimates | Exact | 7,375,866 / 7,370,100 / 7,388,149 — identical |
| RTT ICB % change (20 ICBs, p21) | Exact, all 20 | needs two *inferred* steps |
| Attended community care contacts | Exact | 6,457,910 / 7,395,420 / 6,290,450 |
| Cancers at stage 1–2 (12 months) | Close | Jun-26 exact (59.31); Jul-26 ≈59.35; Jul-25 ≈58.37 |
| MH admissions with no prior contact | Exact at 1 dp | 9.52 / 9.71 / 11.07 |
| GP urgent same-day | Exact at 1 dp | 78.45 / 77.97 / 74.56 (earlier months read from the latest release's back series) |

## 1. RTT elective waiting list (incl. estimates for missing data) — `scripts/rtt.py`

**Definition** (RTT press notice Sep-26; RTT user guidance):
- Incomplete pathways (Part_2), all treatment functions (C_999), column `Total All`, which includes unknown clock starts. `Total` is blank for these rows.
- The England total excludes commissioner NONC (non-English commissioners). Sep-26: 7,104,965 − 30,641 = 7,074,324, the published raw figure.
- **Estimates:** each non-submitting trust's last-submitted incomplete total (adjustments xlsx; press notice note 2).
- **ICB metric:** % change vs the same month last year, including estimates, on a commissioner basis (the timeseries is labelled "Basis: Commissioner").

**Method:**
- **National:** raw total excluding NONC, plus that month's estimates.
- **ICB footprints:** sub-ICB codes mapped to their Sep-26 parent ICB, to handle the 2026 mergers.
- **ICB estimates:** estimate × (trust's base-month pathways for that ICB ÷ all its non-NONC pathways that month).
- NHS England commissioning hubs (27T, 85J, 14G and others) have no ICB parent, so they count nationally only.

**Missing trusts, Sep-26:** RHQ 91,256 (Jun-25), RA9 33,473 (Mar-26), RK9 47,271 (Jun-26), RNS 39,936 (Jul-26), RX1 86,339 (Aug-26), RW5 3,267 (Aug-26). Total 301,542. Aug-26 estimates total 211,936; Sep-25 is RHQ only.

| Month | Raw excl NONC | Estimates | Ours | Report |
|---|---|---|---|---|
| Sep-26 | 7,074,324 | 301,542 | 7,375,866 | 7,375,866 |
| Aug-26 | 7,158,164 | 211,936 | 7,370,100 | 7,370,100 |
| Sep-25 (revised file) | 7,296,893 | 91,256 | 7,388,149 | 7,388,149 |

**ICB:** all 20 values on p21 match on a commissioner basis. Provider basis matches 1 of 20 (mean error 5.3 ppt).
- **HIOW −20.8** reproduces only if the abolished Frimley sub-ICB D4U1Y (74,881 in Sep-25) is counted wholly in HIOW's Sep-25 base (*inferred*). Without it, HIOW is +9.6. This is a boundary artefact, not a real fall.
- **Thames Valley +24.0** is the mirror image: its new sub-ICB U2G6B, carved out of Frimley, has no Sep-25 base.
- **Devon (−5.5) and Cornwall (+27.3)** depend on the RA9 and RK9 estimates; without them, −49.0 and +4.0. Dividing by only ICB-mapped pathways gives −5.1 and +27.6; the hub-inclusive denominator matches (*inferred*).

| ICB | Report = ours | Raw, no estimates | Provider basis |
|---|---|---|---|
| Hampshire & IoW | −20.8 | +9.6 (no Frimley) | −0.1 |
| Norfolk & Suffolk | −12.6 | −12.6 | −15.3 |
| Cheshire & Merseyside | −7.8 | −7.8 | −7.8 |
| Coventry & Warwickshire | −6.7 | −6.8 | −8.3 |
| Lancs & S Cumbria | −5.8 | −7.1 | −3.3 |
| Devon | −5.5 | −49.0 | +0.9 |
| NE London | −4.2 | −4.2 | −5.8 |
| Greater Manchester | −3.9 | −3.9 | −3.6 |
| Essex | −3.2 | −3.3 | −5.2 |
| West & North London | −2.6 | −2.6 | −0.8 |
| Cornwall | +27.3 | +4.0 | +10.1 |
| Thames Valley | +24.0 | +23.9 | +1.2 |
| Shropshire T&W | +8.8 | +8.8 | +7.8 |
| Staffs & Stoke | +8.4 | +8.2 | +15.8 |
| BSW | +7.3 | +7.3 | +9.2 |
| Dorset | +7.2 | +7.2 | +8.3 |
| Gloucestershire | +6.8 | +6.8 | +5.9 |
| BNSSG | +6.7 | +6.6 | +2.3 |
| NE & N Cumbria | +6.5 | +6.5 | +14.0 |
| Surrey & Sussex | +6.3 | +6.3 | +3.4 |

**Checkpoint:** the October 2026 IPR's Jul-26 7,328,252, Jun-26 7,272,291 and Jul-25 7,390,279 all equal the "with estimates" column of the Sep-26 timeseries.

**Faithfulness:** exact, nationally and for all 20 ICBs. **Lag:** about 6 weeks to publication, about 8 weeks to the board.

**Plain English:** count everyone still waiting at month end, leaving out patients of non-English commissioners. Add each missing trust's last-submitted list. Assign pathways to the commissioning ICB on 2026 boundaries, spreading each missing trust's estimate by its last commissioner mix. Compare with a year earlier.

## 2. Attended community care contacts — `scripts/community.py`

**Definition** (CSDS metadata, `csds-exp-metadata-v3-2.xlsx`): measure CC04A, attended contacts (AttendanceStatus 5 or 6), all ages. Filters: DIMENSION AttendCode_Group, COUNT_OF CareContacts, MEASURE 1; national = the "All Submitters" row. Published rounded to the nearest 5.

| Month | Report | Ours | File |
|---|---|---|---|
| Aug-26 | 6,457,910 | 6,457,910 | Aug-26 refreshed (3 Nov 2026) |
| Jul-26 | 7,395,420 | 7,395,420 | Jul-26 refreshed (6 Oct 2026) |
| Aug-25 | 6,290,450 | 6,290,450 | Aug-25 refreshed (4 Nov 2025) |

The Aug-26 provisional figure is 6,422,770; the IPR did not use it. The month-on-month (−937,510, −12.7%) and year-on-year (+167,460, +2.7%) changes match.

**Faithfulness:** exact. **Lag:** the month before last; the 3 Nov file went to the 24 Nov board.

**Caveats:** ICB attribution is not documented (GP registration or residence is *inferred*). BSW's Aug-25 figure of 2,465 looks like a data gap (HCRG activity not attributed, *inferred*).

**Plain English:** the CSDS attended-contacts count for England, taken from each month's refreshed file, as published.

## 3. % of cancers diagnosed at stage 1 or 2 (12 months) — `scripts/cancer.py`

**Definition** (NDRS, https://digital.nhs.uk/ndrs/data/data-sets/rcrd/using-rcrd-to-measure-stage):
- Persons diagnosed at stage 1–2 ÷ all staged cancers. Unknown stage is excluded (complete-case), pooled over 12 months.
- 15 staged groups: bladder, breast, cervix, colon, kidney, lung, lymphoma, melanoma, oesophagus, ovary, pancreas, prostate, rectal, stomach, uterus. Non-melanoma skin cancer is excluded.
- The IPR's "all cancers" means all *staged* cancers.

**Access:** the IPR links https://nhsd-ndrs.shinyapps.io/rcrd/, which is not an NHS domain, so it was not scraped. Monthly and ICB downloads exist only there. The open source used is the NDRS technical document `using_rcrd_to_measure_ed_technical_document_cas2610.html` (October 2026 cut), which has national quarterly counts from 2018 Q1 to 2026 Q2, plus a "2026-3" row.

| 12 months to | Report | Ours | Stage 1–2 / staged |
|---|---|---|---|
| Jun-26 (exact quarters) | 59.3 | 59.31 | 138,185 / 232,998 |
| Jul-26 (approx.) | 59.3 | 59.35 | 136,073 / 229,287 |
| Jul-25 (approx.) | 58.4 | 58.37 | 137,811 / 236,094 |
| Jun-25 (exact) | – | 58.32 | 136,953 / 234,842 |

The July windows are built from quarters: ⅔ of Q3 plus the "2026-3" row, read as July only (*inferred*). Pooled vs mean of quarters: 59.31 vs 59.32. An all-cancer denominator can't be tested.

**Faithfulness:** close. Exact for Jun-26; the July values are estimates, and 59.35 sits on a rounding edge. **Lag:** about 3–4 months (dashboard updated 3 Dec 2026 to Aug-26). **Checkpoint:** the Oct IPR gives May-26 59.3%.

**Plain English:** of cancers in the 15 stageable groups diagnosed in the last 12 months with a recorded stage, the share found at stage 1 or 2, from the monthly rapid registration data.

## 4. % adult acute MH admissions with no contact in the previous year — `scripts/mental_health.py`

**Definition** (MHSDS metadata `mhsds-combined-metadata-11112026.xlsx`): MHS107b = MHS106b ÷ MHS106, counted in hospital spells over a 3-month rolling period. It is already pooled: MHS107b equals the ratio of the counts to 6 dp.
- "Adult" comes from the bed type (adult and older adult acute); the age field is "All ages".
- ICB = ICB of GP practice or residence.
- Bed codes, including PICU, are unverified.

| Month (quarter) | Report | Ours | File |
|---|---|---|---|
| Sep-26 (Jul–Sep) | 9.5 | 1,514 / 15,903 = 9.520 | Sep-26 performance (12 Nov 2026) |
| Aug-26 (Jun–Aug) | 9.7 | 1,575 / 16,220 = 9.710 | Aug-26 performance (8 Oct 2026) |
| Sep-25 (Jul–Sep) | 11.1 | 1,758 / 15,882 = 11.069 | Sep-25 performance (13 Nov 2025) |
| Sep-25 final | – | 10.950 | not used |

The report's −1.5 ppt also fits the first-published Sep-25 figure better than the final, so the IPR probably uses first-published files (*inferred*).

**Faithfulness:** exact at 1 dp. **Lag:** about 6 weeks. **Checkpoint:** the Oct IPR gives Jul-26 9.9%.

**Plain English:** over the last 3 months, the share of adult and older-adult acute MH admissions where the patient had no MH-service contact in the previous 12 months (MHS107b as published).

## 5. % clinically urgent GP appointments on the same day — `scripts/gp_same_day.py`

**Definition** (Appointments in General Practice, Sep-26 Summary xlsx, Table 1a note 11 and Table 3i note 1):
- Clinically urgent = National Category "General Consultation Acute".
- Numerator: time between booking and appointment = "Same Day".
- Denominator: all those appointments, every status, HCP type and mode, including "Unknown / Data Quality".
- GP practice systems only; ICB assigned via the practice.

| Month | Report | Ours | Notes |
|---|---|---|---|
| Sep-26 | 78.5 | 78.454 (5,323,545 / 6,785,592) | Oct-26 release revises it to 78.697 |
| Aug-26 | 78.0 | 77.972, read from Sep-26 Table 1a | Aug-26 release itself: 77.805 |
| Sep-25 | 74.6 | 74.559, read from Sep-26 Table 1a | Original Sep-25 crosstab: 72.727 |

Each release re-extracts its history; the IPR uses the latest release's back series (*inferred*). This is a new measure: no urgent table in Sep-25, and the back series starts Nov-24.

**Faithfulness:** exact at 1 dp, but read rather than recomputed for Aug-26 and Sep-25. **Lag:** about 4 weeks. **Checkpoint:** the Oct IPR gives Jul-26 77.0%.

**Plain English:** of "General Consultation Acute" appointments, the share booked and held on the same day, taken from the latest monthly release.

## Local ICB values

| Metric | Somerset QSL | BSW QOX | BNSSG QUY |
|---|---|---|---|
| RTT list Sep-26 incl. estimates | 68,784 | 116,941 | 96,787 |
| RTT list Sep-25 incl. estimates | 68,080 | 109,003 | 90,734 |
| RTT % change | +1.0 | +7.3 (report +7.3) | +6.7 (report +6.7) |
| Community contacts Aug-26 | 78,085 | 100,485 | 97,000 |
| Community contacts Jul-26 | 86,445 | 117,225 | 106,130 |
| Community contacts Aug-25 | 70,905 | 2,465 (data gap) | 112,220 |
| Cancer | not available on the metric definition | – | – |
| Cancer, 5-group proxy FY25/26 (not the metric) | 58.5% | 64.8% | 61.8% |
| MH no contact Sep-26 / Aug-26 / Sep-25 | 9 / 8 / 12% | 11 / 12 / 7% | 16 / 18 / 16% |
| GP urgent same day Sep-26 | 82.6% | 80.3% | 84.2% |
| GP urgent same day Aug-26 (own release) | 83.5% | 80.9% | 84.2% |
| GP urgent same day Sep-25 (original extract) | 76.2% | 74.5% | 76.4% |

MH ICB values are published integer percentages with counts rounded to 5 (local numbers are small, so these move a lot). GP Sep-25 ICB values are not on the revised basis.

## Blockers

1. The NOF 2026/27 technical definitions are not public (available by email only).
2. Cancer monthly and ICB data are only on shinyapps.io, not an NHS domain.
3. The RTT boundary mapping and estimate apportionment, and the GP and MH data vintages, are inferred from exact matches, not documented.
