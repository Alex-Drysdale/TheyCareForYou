# Public site: architecture

Written 2026-12-07. Proposal, not yet agreed. It is shaped by the four decisions in `00-decisions.md`: South West first, growing one region at a time; a free email sign-in before anyone can ask the AI; £50–£200 a month for hosting and AI together; first public version live by about 2027-01-07, built by one developer working daily with a coding agent.

Prices come from the pages linked in sections 5 and 6, read on 2026-12-07. Everything marked **(estimate)** was not read from a source.

---

## 0. The recommendation in one screen

- **Phase 1 (by 2027-01-07): ship what already works, made safe to put in public.** That means the three current areas (Somerset, BaNES, North Somerset) and the 12 statistical datasets already verified (plus the ODS register and postcodes.io; `lineage.py:28-44`). Phase 1 does not rebuild ingestion or storage. It adds four things around the existing code: sign-in, per-user and global spend limits, answers that carry their evidence, and a check that every number in an answer appears in a tool result. It runs on one small VPS behind Cloudflare's free plan.
- **Phase 2 (about 6 weeks after launch): rebuild the data layer.** Ingestion becomes declarative dataset specs, a scheduled fetcher, a raw archive addressed by hash and schema fingerprints. Storage becomes Parquet queried by DuckDB, with an observation table where every value points at a file and its cells. Then add the rest of the South West. Adding a region means deriving its organisations from ODS and reviewing a short list, not writing code.
- **Model:** launch on the model the prompts were tuned on, `deepseek/deepseek-v4-pro` via OpenRouter. Pin it to named hosts whose data terms you have checked, with a hard spend cap. In week 3, run the eval set on **Claude Haiku 5.5** and **DeepSeek V4 Flash**, which cost roughly a fifth to a tenth as much per question. If one scores as well as V4 Pro, switch to it. A fixed eval decides the model, not opinion. **Price rule:** if the host you pin makes V4 Pro cost more than about $0.03 a typical question (DeepInfra's standard listing works out at ~$0.030, Azure at ~$0.044), launch on Haiku 5.5 as long as it passes the eval.
- **Hosting:** Hetzner CPX22, 2 vCPU and 4 GB, €19.99 a month in Nuremberg. Cloudflare's free plan in front gives TLS, caching, Turnstile and one rate-limit rule. Cloudflare R2 holds the raw-file archive. All in, about **£25 a month before AI (estimate)**, which leaves roughly £25–£175 for AI.
- **The rule that does not change:** the model never produces a number. Numbers come from tools. Each tool result carries an observation id that resolves to a file, cells and a check. Code compares the reply's numbers against those results and will not show a number it cannot trace. Comparison verdicts stay deterministic (`scorecard.py:compare`).

---

## 1. What the prototype gets right, and what won't carry over

### Keep these. They are the product.

| Strength | Where |
|---|---|
| Most fields carry `raw` (file + row filter + columns) and `check` (a typed recomputation with `expect`), and both browser and tests re-run it. Gaps: the scorecard's A&E and corridor rows return no `raw` or `check` (`scorecard.py:65-78`) | `diagnostics.py:98-100`, `tests/conftest.py:69-118` (`raw_rows`, `run_check`), `template.html:366-380` |
| Figures are recomputed from raw rows, and the method is written next to the data | `diagnostics.py:87` (`method`), `:57-60` (`ratio`) |
| Published figures are pinned in tests, so a processing change that drifts from NHS England fails | `tests/test_pipeline.py:99-107`, `tests/test_diagnostics.py:13-30` (422,997 / 1,874,878 = 22.6%) |
| Better or worse than England is computed in code, never judged by the LLM | `scorecard.py:87-94`, `agent/instructions.md` ("Report its verdict; do not re-judge it") |
| An organisation is only shown its own figure; the page says "trust-wide" or "body serving the area", and "not reported" is never filled with someone else's number | `scorecard.py:3-8, 115-150` |
| Metric pages are sourced claim by claim, and tests enforce that every item cites a source that was read | `metrics/SCHEMA.md`, `tests/test_metrics.py:27-56` |
| Lineage is read from declarations without running the code | `lineage.py:67-86` (`ast.literal_eval` on `STEP`) |
| Tool errors redirect the model ("that column is in dataset X") instead of failing silently | `chat_server.py:214-225` |

### What won't scale or go public as it is

| Problem | Where | Consequence |
|---|---|---|
| Every dataset loads into pandas when the process starts, including full national files (RTT CSV 83 MB, MHSDS 177 MB uncompressed, measured) | `chat_server.py:65-183` | Slow starts and GBs of RAM per process; one copy per worker |
| One process, `http.server` with threads, bound to 127.0.0.1; LLM calls block a thread for up to 180 s | `chat_server.py:594, 681-689` | No auth, no limits, no streaming; a handful of users can tie it up |
| Each month means editing code: hard-coded file names with random suffixes, period asserts, published dates, England values copied by hand | `diagnostics.py:26-37, 66`; `lineage.py:47-64` (`DOWNLOADS`, "downloaded by hand"); `metrics/registry.json` | 50 sources × 12 months = 600 hand edits a year |
| Organisations are curated by hand per area | `build.py:28-46` (`AREAS`, `TRUSTS`, `HOSPITALS`), `scorecard.py:14-22` (`AREA_ORGS`), `diagnostics.py:30` (`ORGS`) | Each new region is code, and a mistake maps the wrong body to a hospital |
| The scorecard special-cases dataset families | `scorecard.py:47-84` | Every new family touches it |
| Provenance stops at a derived CSV. For xlsx the published sheet is flattened into `*_local_rows.csv`, and the locator filters that file, not a cell of the publisher's file | `lda.py:12-13, 129-130` | "Traceable to the published cell" is not true yet for xlsx sources |
| The check logic exists twice, in JS and in Python | `template.html:380`, `tests/conftest.py:86` | They drift apart |
| The browser sends the whole conversation each time; the server keeps only user and assistant text, drops earlier tool results, accepts assistant turns the client wrote, and has no cap on history | `chat_server.py:603-606` | Follow-ups lose their evidence; a client can forge "what the assistant said" |
| The browser recomputes checks by fetching whole raw files | `template.html:366` | Fine for local extracts, impossible for national files |
| File hashes are cut to 12 hex characters and recomputed at every build, not recorded at fetch time | `lineage.py:111` | Can't prove "this is the file the publisher served on date X" |
| `chat()` returns `steps` (tool names and arguments) but not tool results, and the reply goes out unchecked | `chat_server.py:603-631` | The UI can't attach a source to each number; nothing catches an invented number |
| Generic tools (`preview_rows`, `group_aggregate`, `value_counts`) let the model compute any aggregate, with no check against a published figure | `chat_server.py:378-411` | Plausible numbers nobody has verified |
| Tool output is capped at 60,000 characters, with 16 rounds | `chat_server.py:34, 629` | Worst-case cost per question is unbounded in practice |
| One static 1.2 MB `index.html` with the data embedded; tiles straight from `{s}.tile.openstreetmap.org`; scripts from unpkg | `build.py:423-430`, `template.html:7-11, 266` | OSM's tile policy says access "may be blocked without prior notice" (https://operations.osmfoundation.org/policies/tiles/) |

Note that **region scope does not shrink the data**. RTT, DM01 and MHSDS are published as national files (`raw/` already holds them), so files of this size get downloaded, hashed and parsed whatever the region. What grows per region is hand curation: organisations, sites and area mappings. That is what the design must make cheap.

---

## 2. Ingestion: from 12 hand scripts to specs plus small parsers

### Recommendation: declarative specs for everything stable, code only for parsing quirks

Pure configuration fails on real NHS files: MHSDS is long format, LDA is an xlsx with labels in a row found by searching (`lda.py:78-90`), corridor care has provisional and final versions. Pure code is what exists now. The middle ground is a YAML spec per dataset, plus a parser chosen from a small library (`csv_wide`, `csv_long`, `xlsx_table`, `ods_api`). A dataset with a quirk adds one Python function, referenced by name.

```yaml
# datasets/dm01.yaml
id: dm01
publisher: NHS England
licence: OGL-3.0
cadence: monthly            # second Thursday (estimate; confirm from the publication calendar)
landing: https://www.england.nhs.uk/statistics/statistical-work-areas/diagnostics-waiting-times-and-activity/monthly-diagnostics-waiting-times-and-activity/monthly-diagnostics-data-{fy}/
discover:                   # file URLs carry random suffixes (_BT5O0T), so find them on the page; never template them
  link_text: "full extract"
  href_regex: "DM01-(?P<month>[A-Z]+)-(?P<year>\\d{4})-full-extract_[A-Z0-9]+\\.zip$"
parse: {kind: csv_wide, member_regex: "\\.csv$", encoding: utf-8-sig}
schema:                     # the fingerprint: if this changes, ingestion stops (see below)
  required: ["Period", "Provider Org Code", "Commissioner Org Code", "Diagnostic Tests", "Total WL", "13+ Weeks"]
  keys: ["Period", "Provider Org Code", "Commissioner Org Code", "Diagnostic Tests"]
filters: [{column: "Commissioner Org Code", op: "!=", value: "NONC", why: "DM01 FAQs: NONC rows are not in provider totals"}]
metrics:
  diag_6w:
    level: provider
    org_column: "Provider Org Code"
    rows: {"Diagnostic Tests": "TOTAL"}
    check: {type: ratio_pct, num: ["06 < 07 Weeks", "...", "13+ Weeks"], den: ["Total WL"], dp: 1}
pins:                       # published figures the processed data must reproduce, each with its source
  - {period: 2026-09, org: ENGLAND, metric: diag_6w, num: 422997, den: 1874878, value: 22.6,
     source: "https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/11/DWTA-September-2026-Report_BT5O0T.pdf", where: "table 4"}
```

The `STEP` idea survives: lineage is built from the specs, which are data, so "never run code to build the graph" still holds. The check vocabulary stays the one in `tests/conftest.py:83-110`, moved into one Python module used by ingestion, the API and the tests. The browser asks the server to run checks instead of keeping a JS copy.

### Pipeline (one run per dataset, nightly cron on the VPS; publishers release monthly, so nightly is enough)

1. **Discover.** Fetch the landing page and pick the link matching `discover`. Record the URL, the HTTP `Last-Modified`/`ETag` and the time. If nothing matches, raise a "layout changed" alert; a missing link is a signal, not a quiet skip.
2. **Fetch and archive.** Download, compute the full SHA-256 and store it unchanged as `raw/{sha256}` locally and in R2. Append a row to the `files` table: sha, URL, landing page, fetched_at, bytes, publisher's stated period, published date, status (provisional or final). Files are immutable and never overwritten; revised files get a new hash. This fixes the 12-character, build-time hash.
3. **Fingerprint.** Compare headers (and for xlsx, sheet names and the label-row position) with the spec. If a required column is missing, a key changes, or a column is renamed, **stop**: the last good version stays live and Alex gets an email. Extra columns produce a warning only.
4. **Parse to Parquet.** Write the rows with provenance columns added: `_file_sha`, `_member` (zip entry), `_sheet`, `_row` (the physical row number in the published file), and for xlsx a `_cells` map (column → A1 address). This makes "file and cell" literally true.
5. **Compute observations.** Apply the metric definitions and write `observations.parquet` (shape in section 3), each with its check spec and the row ids it used.
6. **Verify.** Re-run every observation's check against the stored rows, re-run **every pin, old and new**, and run sanity rules (value in range, row counts within ±20% of last month, every expected organisation present or listed as missing). Failure means no publish.
7. **Publish atomically.** Switch the "current" pointer to the new data version (a directory name). The API reads only versions that passed verification.

### What can and can't be automated about pins

Re-checking existing pins after each refetch is automatic: if September's file is revised, the September pin is re-run. A **new** month's published figure is not automatic. Someone must read the publisher's report and add the pin with its source. Keep that as a 5-minute monthly task per dataset, with a dashboard listing "datasets with a new period but no pin yet". Data without a pin is shown, but flagged "not yet cross-checked against the publisher's own total". This is honest and keeps the discipline that pinned figures give.

### Organisations and regions

Replace `HOSPITALS`, `TRUSTS`, `AREA_ORGS` and `ORGS` with an **org layer built from ODS**: trusts, sites, ICBs and sub-ICBs with their relationships (`build.py` already fetches ODS and saves raw responses). A region is a list of ICB codes. Its trusts, sites and serving bodies are derived, and a small `curation/{region}.yaml` holds the judgements code can't make, for example which ODS sites count as hospitals, or the BaNES/HCRG note in `scorecard.py:24-26`. A region is added by generating that file, reviewing it, and adding a region test that pins one figure per dataset for that region's largest trust.

---

## 3. Storage and query

### Recommendation: Parquet files + DuckDB (read-only) for data; SQLite for app state

- The data is written once a month and read many times. Parquet versioned per refresh plus DuckDB gives fast columnar queries with no database server, and a rollback just moves a pointer.
- App state (users, quotas, sessions, answer logs) is small and needs frequent writes: SQLite in WAL mode on the same box.
- Postgres is the answer if there are ever several app servers or user-facing writes to the data (annotations, saved queries). Neither is in sight. One VPS and one data directory are easier for one developer to keep right.

### Core tables

```
files(sha256 PK, url, landing, fetched_at, bytes, period, published, status, dataset)
rows_{dataset}(<publisher columns...>, _file_sha, _member, _sheet, _row, _cells)   -- one Parquet set per dataset per version
orgs(code PK, name, kind, parent, icb, region, valid_from, valid_to, _file_sha)     -- from ODS
observations(obs_id PK, dataset, metric_id, org_code, level, period, value, num, den, unit,
             file_sha, row_ids[], cells[], check_json, method, data_version, pinned bool)
```

`obs_id` is a stable hash of (dataset, metric, org, period, file_sha). Every number on the site and in the chat carries one. `GET /api/obs/{id}` returns the value, the source URL, the file hash, the rows (or cells) and the check re-run live on the server. That replaces the browser fetching whole CSVs (`template.html:366`).

### Size estimates

Measured from `raw/` today: the 12 sources come to about 50 MB on disk, including derived extracts. RTT, DM01 and MHSDS alone are 83 + 48 + 177 MB uncompressed per month.

| Item | South West, year 1 | National, 50 sources |
|---|---|---|
| Raw archive (compressed as published) | ~0.6–1 GB/yr: files are national whatever the region **(estimate)** | ~2–4 GB/yr **(estimate)** |
| Parquet rows (keep all rows, not just the region's) | ~0.3–0.6 GB/yr **(estimate)** | ~1–2 GB/yr **(estimate)** |
| Observations | ~50 sources × ~150 SW orgs × ~5 metrics × 12 ≈ 450k rows/yr | ~3–6M rows/yr |

All of it fits on the 80 GB disk of a CPX22 for years. R2 storage is $0.015/GB-month with 10 GB free and no egress charge (https://developers.cloudflare.com/r2/pricing/), so the archive costs close to nothing. Keep national rows even while showing only the South West: England totals need them, and adding a region then needs no refetch.

---

## 4. The question-answering agent

### Tools: structured first; documents only as sourced metric pages until phase 3

Most of what this audience asks is numeric: "how does RUH do on cancer 62-day?", "which SW trusts have the worst 52-week waits?". Structured tools answer these reliably. Retrieval over PDFs and board papers is valuable but is where numbers get invented. It belongs after the evidence guard has been proven.

**Phase 1 tool set** (reusing what exists, with outputs reshaped):
- `find_org(name)`: resolves a hospital, trust or ICB, with candidates when ambiguous (as `scorecard.py:find_hospital`).
- `hospital_scorecard(hospital)`: unchanged logic. Every row returns `obs_id`.
- `metric_page(id)` and `list_metrics()`: unchanged. These are the document layer for v1; they are already sourced claim by claim.
- The existing dataset tools stay, but every numeric value in their output is wrapped as `{value, obs_id | query_id}`. A `query_id` records the dataset version, filters and aggregation, so an ad-hoc aggregate is also reproducible on the server (`GET /api/query/{id}` re-runs it).

**Phase 2:** `get_metric(metric, orgs, periods)`, `rank(metric, region, period)` and `compare(metric, org)`, all reading `observations`, plus one constrained `sql(query)` over allow-listed DuckDB views (read-only connection, 5 s timeout, 200-row cap, results returned with `query_id`).

**Phase 3:** `search_documents(query, org?)` over board papers, guidance and quality accounts. Use BM25 first (SQLite FTS5 or DuckDB FTS) with page-level citations, and add embeddings only if recall is poor. Numbers quoted from documents are labelled "stated in [document, p. N]". They are never mixed into computed figures and never used in verdicts.

### Keeping the model from inventing numbers (works with any model)

1. **Return evidence.** `chat()` returns tool results (trimmed), not only `steps`. The UI renders each number as a chip that opens its observation or query trace.
2. **Number guard (code, after the model replies).** Pull every number out of the reply (integers, decimals, percentages, durations, "1 in 5"). Each must match, after rounding and formatting, a value in that conversation's tool results, or be a year, a count of items in the reply, or an echo of the question. If any number is unmatched, re-prompt once ("these numbers are not in any tool result: …; remove them or call a tool"). If it still fails, show the answer with those numbers struck through and a note. Log every failure: this is the most important quality metric.
3. **Citation format.** The prompt asks for `[obs:abc123]` after each figure. The guard checks that the cited id was returned in this conversation and that its value matches the number next to it. The UI swaps ids for chips.
4. **Verdicts and levels stay in code.** "Better or worse than England", "trust-wide" and "serving body" come from tool fields, as now. The guard also flags the words "better" or "worse" next to a metric when the matching scorecard row has `vs_england = null`.
5. **Arithmetic is a tool, not the model.** Differences, percentage-point gaps, ratios and ranks are often what people want ("how far behind England?"). Add `calc(op, a_id, b_id)`, which takes two evidence ids and returns the result with its own id. The guard then treats it like any tool value. Without it, the guard's 100% gate would block ordinary questions.
6. **The server keeps the conversation.** Store each conversation's messages and tool results server-side (SQLite, keyed by conversation id, kept 30 days). The browser sends only the new question. Earlier tool results stay available to the guard for follow-ups, assistant turns can't be forged, and history is capped (10 turns, then "start a new conversation").
7. **Bound the loop.** Allow at most 8 rounds (from 16), each tool result at most 8,000 characters (from 60,000, `chat_server.py:629`), at most 3 tool calls per round, **at most 24,000 characters of tool output per question in total**, and `max_tokens` 1,500. That keeps every single request under ~20k tokens (6k prompt plus 24k characters of results plus history), far from the 100k-token price jump on Haiku 5.5 (below). The cost table's high case (4k tokens a round) is the ceiling these caps allow.

**What an evidence id is in phase 1**, before the observation table exists: `obs:{dataset}:{org}:{metric}:{period}` for scorecard and dataset values. It resolves through the existing `raw` + `check` locators to the derived rows CSV, the publisher's URL and the archived file. Values with no locator yet (the scorecard's A&E and corridor rows, `scorecard.py:65-78`) need one added in phase 1 week 2, or the chip says "source: [dataset page], no row-level check yet". Ad-hoc tool results get `q:{hash}`, which stores the dataset, filters and aggregation and re-runs them on request. In phase 2 these ids map onto `observations.obs_id` and the cell-level locators.

### Questions open data can't answer

- Add a `coverage(org?, topic?)` tool that lists the datasets, metrics and periods held, and the known gaps with reasons (as `AREA_NOTES` does today). The prompt says: if coverage has nothing for the topic, say so in one line, name the closest thing that exists, and stop. No general-knowledge filler; that removes the "label it as general knowledge" allowance in `chat_server.py:566`.
- Log unanswerable questions (text only, after redaction; see section 5). That log is the roadmap for which dataset to add next.

### Evaluation: a fixed question set, run on every change

- `eval/questions.yaml` holds 40 questions at launch, growing to 150. Each lists the expected `obs_id`s and values, or the expected refusal, and which phrases must and must not appear (e.g. must say "trust-wide" for RTT at Musgrove; must not give a site-level A&E figure). The questions mix lookups, rankings, comparisons, trick questions (independent sites, non-NHS, wrong month), refusals and prompt-injection attempts.
- Scored in code, not by an LLM: did it call a tool returning the expected observation, does every number pass the guard, do the required and forbidden phrases appear, did it refuse when it should.
- Run on every prompt, tool or model change and nightly after data refreshes. At about $0.02 a question for V4 Pro (below), 40 questions cost about $1 a run. Keep the existing `RUN_LLM_TESTS=1` gate for local runs.
- Model choice is a run of this set. The winner is the cheapest model within 2 points of the best on guard pass rate and expected-observation recall.

---

## 5. Model choice and cost

### Prices read on 2026-12-07

Sources: OpenRouter model list API https://openrouter.ai/api/v1/models (per-token prices, multiplied out here) and model page https://openrouter.ai/deepseek/deepseek-v4-pro; Anthropic https://platform.claude.com/docs/en/about-claude/pricing; OpenRouter fees https://openrouter.ai/pricing.

| Model | Input $/MTok | Output $/MTok | Cache read $/MTok | Notes |
|---|---|---|---|---|
| DeepSeek V4 Pro (OpenRouter) | 0.6964 | 1.5357 | 0.21 | API price is the cheapest provider. The model page lists providers from $0.6964/$1.536 up to $1.95/$3.90, and Azure at $1.91/$3.83 |
| DeepSeek V4 Flash (OpenRouter) | 0.09 | 0.18 | 0.018 | |
| Claude Haiku 5.5 (Anthropic) | 0.10 | 0.50 | 0.01 | **Prompts over 100,000 tokens cost $0.50 / $2.50.** 5-minute cache write $0.125 |
| Gemini 3.6 Flash (OpenRouter) | 0.75 | 3.75 | 0.075 | |
| Claude Sonnet 5.5 (Anthropic) | 2.00 | 10.00 | 0.10 | 5-minute cache write $2.50 |
| Claude Opus 5.5 (Anthropic) | 4.00 | 20.00 | 0.20 | 5-minute cache write $5.00 |

**DeepSeek V4 Pro by host** (OpenRouter endpoints API, https://openrouter.ai/api/v1/models/deepseek/deepseek-v4-pro/endpoints; the response gave no data-retention fields, so each host's terms must be read before pinning):

| Host | Input | Output | Cache read | Typical question, cached, incl. 5.5% fee |
|---|---|---|---|---|
| Baidu | 0.6963 | 1.3926 | 0.0577 | ~$0.016 |
| Relace | 0.6964 | 1.5357 | 0.21 | ~$0.022 |
| SiliconFlow | 0.90 | 1.70 | 0.08 | ~$0.021 |
| DeepInfra (standard) | 1.30 | 2.60 | 0.10 | ~$0.030 |
| Alibaba | 1.416 | 2.832 | 0.118 | ~$0.032 |
| Azure (US) | 1.91 | 3.83 | 0.16 | ~$0.044 |

Restricting V4 Pro to hosts whose terms suit an NHS-facing service (likely the DeepInfra or Azure end, to be confirmed) puts it at **$0.03–0.045 a question**, not the $0.021 in the tables below.

OpenRouter adds a 5.5% fee on credit purchases. Anthropic's page says Claude 4.7 and later use a tokenizer that produces "approximately 30% more tokens for the same text", so Claude token counts below are scaled by 1.3.

### Cost per question (estimate)

There are no usage logs yet, so these token counts are estimates built from the code. The system prompt plus tool schemas is about 22k characters, roughly 6k tokens (`chat_server.py:65-200` dataset notes 11.8k characters, tool schemas 6.1k, prompt and `agent/` 4k). `call_llm` re-sends the whole history every round (`chat_server.py:608-629`), so input grows with each round.

| Scenario | Rounds | Tool result per round | Input tokens (non-Claude) | Output |
|---|---|---|---|---|
| Low | 3 | 1.5k | ~22k | 1k |
| Typical | 5 | 2k | ~50k | 2k |
| High (after the phase 1 caps) | 8 | 4k | ~160k over all calls | 3.5k |

The figures assume about 70% of input tokens are cache hits, since each round re-sends the previous prefix. **That rate is an estimate**: whether a given OpenRouter provider caches is per provider, and Anthropic needs `cache_control`.

| Model | Low | Typical | High | Typical, no cache |
|---|---|---|---|---|
| DeepSeek V4 Pro, cheapest provider | $0.010 | **$0.021** | $0.062 | $0.038 |
| DeepSeek V4 Pro at Azure's listed price, no cache | $0.047 | $0.103 | $0.319 | $0.103 |
| DeepSeek V4 Flash | $0.001 | **$0.002** | $0.007 | $0.005 |
| Claude Haiku 5.5 | $0.002 | **$0.004** | $0.012 | $0.008 |
| Gemini 3.6 Flash | $0.010 | $0.021 | $0.058 | $0.045 |
| Claude Sonnet 5.5 | $0.037 | $0.079 | $0.216 | $0.156 |
| Claude Opus 5.5 | $0.074 | $0.159 | $0.432 | $0.312 |

### A month at 1,000 / 10,000 / 100,000 questions (typical, cached; OpenRouter rows include the 5.5% fee)

| Model | 1,000 | 10,000 | 100,000 | Breaks a £175 AI budget at about |
|---|---|---|---|---|
| DeepSeek V4 Pro (cheapest provider) | $22 | $221 | $2,205 | 10,000 questions |
| DeepSeek V4 Pro (Azure price) | $109 | $1,089 | $10,890 | 2,000 |
| DeepSeek V4 Flash | $2.4 | $24 | $243 | 90,000 |
| Claude Haiku 5.5 | $4 | $42 | $420 | 53,000 |
| Gemini 3.6 Flash | $23 | $226 | $2,258 | 9,800 |
| Claude Sonnet 5.5 | $79 | $793 | $7,930 | 2,800 |
| Claude Opus 5.5 | $159 | $1,586 | $15,860 | 1,400 |

The currency conversion assumes £1 = $1.27 **(estimate; rate not fetched)**. £175 of AI budget is about $222: £200 minus ~£25 of hosting.

**The two ends of the budget:**

| Monthly AI budget | V4 Pro at $0.022 | V4 Pro at $0.044 (Azure) | Haiku 5.5 at $0.004 | V4 Flash at $0.0024 |
|---|---|---|---|---|
| £25 (£50 total budget) ≈ $32 | ~1,450 questions | ~730 | ~8,000 | ~13,000 |
| £175 (£200 total budget) ≈ $222 | ~10,000 | ~5,000 | ~53,000 | ~92,000 |

At the 150-question monthly cap, V4 Pro on Azure at the top budget covers about 33 heavy users; Haiku 5.5 covers about 350.

### What I recommend

1. **Launch on DeepSeek V4 Pro**, because the prompts and the `why_failing` skill were tuned on it and a model change in month 1 is avoidable risk. Set OpenRouter `provider.data_collection: "deny"` and an `only`/`order` list of named hosts, with `allow_fallbacks: false` (parameters from https://openrouter.ai/docs/features/provider-routing). Also set `max_price` so a routing change can't silently multiply cost. Apply the price rule from section 0: if the hosts you are willing to pin push the typical question above ~$0.03, launch on Haiku 5.5 instead, as long as it passes the eval.
2. **Week 3: run the eval set on Claude Haiku 5.5 and DeepSeek V4 Flash.** If either matches V4 Pro (within 2 points), switch. At $0.004 a question, Haiku would let the full budget cover about 50k questions. Calling Anthropic directly also gives one clear data processor instead of a router plus a host. Keep every request well under 100k prompt tokens (the caps in section 4 do this), or Haiku's price jumps fivefold.
3. **Sonnet and Opus are not affordable as the default** within £200 above about 2,000 questions a month. Use them only to draft eval answers offline, or not at all.

### Limits

- **Per user:** 15 questions a day and 150 a month at launch. Shown in the UI as "12 left today". At V4 Pro's typical cost, a user who maxes the monthly limit costs about $3.
- **Global:** a daily AI budget equal to the monthly AI budget divided by 30. At 80%, the app switches to the cheaper model; at 100%, AI answers pause until midnight with a notice, while the map, scorecards and metric pages keep working (they make no LLM calls). Also set a **credit limit on the API key** as the backstop if the app's own counter fails (OpenRouter and Anthropic both appear to offer key- or workspace-level spend limits; **not verified on their docs here, check before launch**), and keep only a small prepaid balance on the account.
- **Caching answers:** cache by (normalised question, data version, model) for the life of a data version. Popular questions such as "how is RUH doing" will repeat. The scorecard and metric pages are free deterministic answers; the chat should link to them rather than re-derive them.

---

## 6. Public hosting

### Recommendation: one VPS, Cloudflare free in front, R2 for the archive

| Item | Choice | Price (source) |
|---|---|---|
| App server | Hetzner CPX22: 2 vCPU, 4 GB, 80 GB NVMe, 20 TB traffic, Nuremberg | €19.99/mo incl. IPv4 (https://www.hetzner.com/cloud/regular-performance/) |
| Backups | Hetzner backups (7 slots) | "from €1.098/mo", depends on instance (same page); assume ~€4 **(estimate)** |
| Edge | Cloudflare Free: DNS, TLS, static caching, **1** rate-limit rule (IP only, 10 s period) | Free (https://developers.cloudflare.com/waf/rate-limiting-rules/) |
| Bot check | Turnstile on the sign-in form | Free, up to 20 widgets (https://developers.cloudflare.com/turnstile/plans/) |
| Raw archive | Cloudflare R2 | $0.015/GB-month, 10 GB free, no egress fees (https://developers.cloudflare.com/r2/pricing/) |
| Magic-link email | Resend Free: 3,000/month, **100/day**; Pro $20/mo for 50,000 | https://resend.com/pricing |
| Domain | any registrar | ~£1/mo **(estimate)** |

**Total before AI:** about €24 + ~£1, roughly **£22–25 a month (estimate, assuming €1 ≈ £0.86)**, or about £40 with Resend Pro.

Alternatives considered:
- **DigitalOcean London.** A Basic droplet with 2 vCPU and 4 GiB is $24/mo; backups are 20% (weekly) or 30% (daily) of the droplet price (https://www.digitalocean.com/pricing/droplets). Pick it if UK-located hosting matters to NHS buyers, or to reuse the existing DigitalOcean account and tools. It costs about £5 a month more. A reasonable swap that changes nothing else.
- **Fly.io.** shared-cpu-1x at 1 GB is $6.70/mo, extra RAM $6/GB, volumes $0.15/GB-month (https://docs.fly.io/about/pricing). This design wants about 4 GB of RAM (the phase 1 pandas extracts, later DuckDB; **estimate**) and a persistent volume, which lands around $25–30/mo **(estimate)**, with more moving parts than a VPS. No gain at one region.
- **Render, Cloudflare Workers/Pages, managed Postgres.** Not priced here **(not fetched)**. Workers are unlikely to suit a Python app holding pandas or DuckDB data in memory **(judgement, not checked against Workers' limits)**, and managed Postgres solves a problem we don't have.

### Process layout on the box

- Caddy (TLS from Cloudflare origin certificate) in front of uvicorn running a small **FastAPI** app with 2 workers. The app wraps the existing tool functions and `chat()`. Stream answers with server-sent events so a 30-second answer shows progress.
- In phase 1 the pandas datasets stay, but load **pre-filtered South West Parquet extracts** (England totals pre-computed), not whole national files. That cuts RAM enough for 2 workers on 4 GB **(estimate; measure with the current loaders before committing)**. In phase 2, DuckDB replaces pandas.
- A nightly cron runs ingestion (phase 2). A systemd timer handles backups: SQLite `.backup` and the data-version directories go to R2.

### Sign-in with minimum personal data

- **Magic link.** The user enters an email (with Turnstile). The server sends a one-time link valid for 15 minutes and sets a signed, HttpOnly, SameSite=Lax session cookie for 30 days.
- **Store no email address.** The user id is `HMAC-SHA256(server_secret, lowercased email)`. The plain address is used only to send the link, then dropped. That is enough to enforce limits and block abusers, and there is no address list to leak. The hash is still pseudonymised personal data under UK GDPR (anyone holding the secret can test an address), so the privacy notice must cover it, and the email sender (Resend) keeps its own delivery logs of addresses. Normalise addresses before hashing (lower-case, strip `+tag`, and dots for Gmail) so one person can't create unlimited accounts with plus-addressing; the global daily budget is the backstop for what this misses. The cost: you can't email users (no newsletter, no "we changed the terms"). If you want that later, add an explicit opt-in that stores the address separately.
- **Sign-in throttles** live in the app, not Cloudflare: Cloudflare Free has one IP rule over 10 s, which is too coarse. Allow 3 links per email-hash per hour and 10 per IP per hour. Watch the Resend Free 100-per-day cap: a launch spike would hit it, so buy Pro ($20) for launch week or keep a second sender ready.
- The `/api/tool` endpoint (no LLM, no cost) stays open but is rate-limited by IP. `/api/chat` requires a session.

### Logging without storing personal data

- **Access logs:** Caddy logs without the client IP (or truncated to /24), kept 14 days. Cloudflare sees IPs; say so in the privacy notice.
- **Answer logs** (needed for evals and for the guard-failure rate): user-hash, time, model, tokens, cost, tool calls, guard result, data version. The question and answer text is kept 30 days after a redaction pass (NHS numbers, emails, phone numbers, postcodes, names after "patient"/"Mr"/"Mrs"). The same redaction runs **before** the question goes to the model. The sign-in page states that questions are sent to an AI provider and must not contain patient details.
- **No analytics scripts.** Aggregate counts come from the app's own logs.

### Uptime

One VPS has no failover. That is acceptable for a free beta, and it is what the budget allows. To soften it: Cloudflare can cache the static pages (map, scorecards, metric pages) so they stay reachable for their cache life if the box dies. Cloudflare does not cache HTML by default as far as I know, so this needs a cache rule and possibly an "always online"-style setting **(not verified on Cloudflare's docs; check before relying on it)**. Add an external uptime check (e.g. a DigitalOcean uptime check, already available in the toolset) that alerts by email. Restore from backup is a documented 30-minute rebuild with a script, rehearsed once before launch.

---

## 7. Front end

**Keep:** the Leaflet map, hospital cards with "trust-wide" labels, the ✓ check on each field, the trace view (website → file → row → calculation), the Cytoscape provenance graph, the raw viewer, the metric pages, and the "text has to justify itself" style.

**Change:**
- **Split the 1.2 MB page.** Make it a static shell plus per-region JSON (`/data/{version}/{region}/places.json`) that the browser caches. The page loads only the region in view.
- **Checks run on the server.** The ✓ calls `GET /api/obs/{id}`, which returns the rows or cells and the re-run check. The browser no longer fetches raw CSVs, and the JS `runCheck` copy goes away. A "download the published file" link points at the publisher's URL plus our archived copy by hash.
- **Self-host the libraries.** Bundle Leaflet, Cytoscape and dagre instead of loading them from unpkg.
- **Tiles: stop using `{s}.tile.openstreetmap.org`.** Either serve a South West vector extract (Protomaps PMTiles) from R2, or use a hosted OSM-derived provider's free tier **(neither priced; check before launch)**. Keep the OSM attribution visible.
- **Chat panel:** sign-in prompt, remaining-questions counter, streamed answer, and a chip after each number that opens its trace. One line under each answer: "Figures from [datasets], data as of [period]". Answers whose numbers failed the guard show it plainly.
- **Region selector** (South West sub-areas first). Every page shows "data as of" and "last refreshed".
- **A short "What this can't tell you" page**, built from the discovery notes in `plan.md` and the unanswerable-question log.
- **Footer:** OGL attribution per publisher, "not medical advice", a contact address, and a "report a wrong number" link that files the obs_id.

---

## 8. Phased build plan

### Phase 1: public beta, three areas (now → about 2027-01-07, ~20 working days)

In:
- Existing 12 datasets and three areas, data as it is today plus the December refresh run by hand with the existing scripts (one monthly cycle).
- FastAPI wrapper, SSE streaming, magic-link sign-in with hashed ids, SQLite, per-user and global limits, spend kill switch, OpenRouter provider pinning, and caps on rounds, output and tokens.
- `chat()` returns evidence; observation ids on scorecard rows; the number guard; chips in the UI.
- 40-question eval set, run on V4 Pro, Haiku 5.5 and V4 Flash; model chosen by the result.
- Static split of `index.html`, self-hosted libraries, tile provider changed, privacy notice, footer.
- VPS, Cloudflare, backups, uptime check, restore rehearsal.

Out (said explicitly so it doesn't creep in): new datasets, the rest of the South West, the spec-driven ingestion, DuckDB, document retrieval, time series, accounts with saved history, a mobile-specific design.

| Week | Work |
|---|---|
| 1 | VPS + Cloudflare + Caddy; FastAPI around the existing tools; sign-in; SQLite; limits and kill switch |
| 2 | Evidence plumbing: obs ids, guard, chips; caps; SW Parquet extracts for the pandas loaders |
| 3 | Eval set and model bake-off; front-end split; tiles; privacy page; redaction |
| 4 | December refresh dry run; restore rehearsal; invite ~20 testers for 3–4 days; fix; open sign-ups |

To move on, all of these must be true: every eval question passes the guard at 100% (no unmatched numbers on the fixed set); all existing tests pass in CI on the deployed build; the spend cap has been tested by forcing it; a restore from backup has been done once; `plan.md` updated (below).

### Phase 2: data layer and the South West (about 6 weeks)

In: dataset specs for the existing 12, fetcher, R2 archive, fingerprints, verification and atomic publish; DuckDB `observations`; the org layer from ODS; `curation/{region}.yaml`; South West ICBs added one at a time; `get_metric`, `rank` and `compare` tools; a "datasets with no pin for the latest period" dashboard; the server check endpoint.

To move on: two unattended monthly refreshes have published correctly (or failed closed with an alert); every SW region has one pinned figure per dataset; adding a test region (not published) took under a day.

### Phase 3: breadth (about 2–3 months)

In: 20 → 50 datasets (CQC ratings, workforce, finance, NHS Oversight Framework segmentation, patient experience); time series and trend charts; a constrained `sql` tool; document search over board papers and quality accounts with page citations; eval set at 150; more regions.

To move on: guard pass rate ≥ 99% on live traffic for a month; cost per question within budget at real volumes; at least one other region's curation reviewed by someone outside the project.

### Phase 4: national

All 7 NHS England regions; probably a second box or a bigger one; a decision on paid tiers or funding if volume passes what £200 covers.

---

## 9. The five biggest technical risks

| # | Risk | How to reduce it |
|---|---|---|
| 1 | **A wrong number goes out under the site's name.** It could be invented by the model, attributed to the wrong body (trust vs site vs serving body), or computed by an ad-hoc aggregate. For this audience one public error costs more than any feature gains. | Number guard and citation ids from day 1; verdicts and levels in code; eval set with trick questions run on every change; "report a wrong number" link to the obs_id; a guard-failure rate tracked daily. |
| 2 | **Publishers change layouts, file names or landing pages, and a refresh silently produces nonsense or nothing.** NHS England URLs carry random suffixes and year-specific pages. | Link discovery with alerts when it finds nothing; schema fingerprints; fail closed and keep the last good version; re-run all pins; row-count and org-presence sanity checks; "data as of" shown everywhere so staleness is visible. |
| 3 | **Cost runaway or abuse**: scripted sign-ups, long loops, a routing change to a dearer provider. | Sign-in plus Turnstile; per-user and per-IP limits in the app; daily budget with automatic downgrade and pause; OpenRouter key credit limit; `max_price`; round, output and token caps; answer cache. |
| 4 | **The one-month deadline slips because phase 1 scope grows.** The temptation is to rebuild ingestion or add the South West first. | Phase 1 wraps the existing code and does not rewrite it. The out-of-scope list is written above. Each week has a demoable end state. If week 2 slips, cut the tiles change (keep OSM with attribution, low traffic) and the front-end split, never the guard or the limits. |
| 5 | **Organisation mapping errors as regions are added**: merged trusts still "Active" in ODS (CLAUDE.md gotcha), one building with dozens of ODS records, community providers that file one national return (HCRG). | ODS-derived org layer using legal end dates; per-region curation file reviewed by a person; a region test pinning one figure per dataset; "not mapped" or "not reported" over guessing, as `scorecard.py` does now. |

Close behind: data-protection exposure from free-text questions (handled by redaction, the notice and 30-day retention), and model or provider deprecation (handled by the eval set, which makes a swap a one-day job).

---

## 10. What would change my mind

- **If the eval shows the cheap models are as good as V4 Pro,** switch to Haiku 5.5 or V4 Flash before launch, not after.
- **If real usage is above ~10k questions a month,** V4 Pro breaks the budget. Move the default to a cheaper model, or tighten per-user limits, or seek funding. The answer cache's hit rate decides how urgent this is.
- **If NHS organisations ask where data is hosted,** move from Hetzner (Germany) to DigitalOcean London: about £5 a month more, nothing else changes.
- **If users mostly ask about documents** (strategy, board decisions) rather than figures, bring document search forward to phase 2 and accept the extra guard work for quoted numbers.
- **If phase 1 load testing shows the pandas extracts don't fit in 4 GB with 2 workers,** use one worker, or bring DuckDB forward: about 3 days, swapping launch-week polish for it.
- **If several people start curating regions,** move app and curation state to Postgres and add review workflows. Not before.

---

## 11. Project docs this conflicts with (not edited here)

- `docs/plan.md` says "Who it is for: Alex … Nobody else yet" and lists "going public" as out of scope or stretch. It needs updating to match `00-decisions.md` before phase 1 starts. The plan itself says to change that line if a public user appears.
- `CLAUDE.md` "Chat model: deepseek/deepseek-v4-pro via OpenRouter": still true at launch, but the eval may change it. Also add FastAPI, DuckDB and SQLite to the libraries line when they arrive.
- `CLAUDE.md` "Every new dataset: a `STEP` dict in its script …": in phase 2 this becomes "a spec in `datasets/`, a pin with its source".
