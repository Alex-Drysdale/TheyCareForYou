# Board-paper claim format

A **claim** is one performance figure stated in a trust's public board paper, captured exactly as written. It's set beside the official statistic for the same thing. Checked by `board_claims.problems()` and `tests/test_board_claims.py`.

Claims live in `board_claims/<trust>_<metric>.json` as `{"claims": [...]}`. Board papers are collected by hand into `raw/board_papers/`, with URL, date and sha256 recorded. There's no scraping.

## Fields
| Field | What it holds |
|---|---|
| `id` | `<trust>-<metric>-<period>-<n>`, e.g. `RH5-rtt_18w-2026-09-1` |
| `trust` | ODS code (`RH5`, `RD1`) |
| `metric` | Dossier metric id (`rtt_18w`) |
| `stated` | The figure **as written**, e.g. `"64.4%"` |
| `value` | That figure as a number (`64.4`). Never computed: if the paper doesn't state it, there's no claim. |
| `unit` | `%`, `count`, `weeks` |
| `period_stated` | The period **as written**, e.g. `"September 2026"`, `"M6"`, `"month to date"` |
| `period` | The month the figure is for, `YYYY-MM`, as best read. If unclear, say so in `notes` |
| `scope` | `trust-wide`, `site`, `specialty`, `other`, `unclear` |
| `document` | `title`, `url` (https), `path` (under `raw/board_papers/`), `sha256`, `meeting_date`, `page` |
| `quote` | The sentence or table row with the figure, word for word, at most 60 words. It must contain `stated`. |
| `extracted` | `by` (e.g. `"agent: claude-opus-5-5"` or `"Alex"`), `on` (date) |
| `status` | `pending` (always, when an agent writes it), `approved`, `rejected` |
| `approval` | Only on approved or rejected claims: `by` must be `"Alex"`, plus `on` (date) and an optional `note` |
| `official` | Filled when matched: `value`, `period`, `src` (the dossier source row id), `display` |
| `gap` | Filled when matched and different: `reason` from the fixed list, `explanation`, and `checked` (a list, required for "not yet explained") |
| `notes` | Anything uncertain: an ambiguous period, a figure that might be provisional |

## Gap reasons (fixed list)
`different period` · `provisional vs revised` · `scope` · `definition` · `rounding` · `not yet explained`

## Rules
- Agents only propose. Nothing an agent writes is ever `approved`.
- "Not yet explained" is a question about the data, never a charge. List what was checked.
- No claim about motive. A claim records what the paper says; the gap records how it differs from the statistic.
