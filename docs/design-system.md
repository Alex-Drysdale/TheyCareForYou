# TheyCareForYou design system: "Index"

Approved by Alex on 2026-12-07. Tokens live in `docs/design/tokens.css`; a working reference is `docs/design/reference.html`. Checks are in `somerset_health_map/tests/test_design_system.py` (fast) and `tests/e2e/test_design_layout.py` (browser). A page isn't done until both pass.

This fixes the **system** (colour, type, components, rules). **Page structure is not fixed here**: decide each page's layout when building it, using these parts.

## Feel
A printed index: warm paper, black ink, thin rules, nothing decorative. Figures and sources are easy to scan. Calm: a gap is something to explain, never an alarm. Not NHS-looking: no NHS blue, no NHS logo, no blue-and-white. The footer says "Independent. Not part of the NHS."

## Rules
1. **Two tones.** Paper and ink, plus `--ink-muted` for secondary text and `--hair` for dividers. No other colours, including in charts.
2. **One font** (Inter, self-hosted, no font CDN in production), **two weights** (400, 500). Every number uses `font-variant-numeric: tabular-nums`.
3. **Square corners.** `--radius: 0` everywhere.
4. **Rules do the structure.** `--rule` (1px ink) for boxes and table heads; `--rule-soft` for table rows. No shadows, no fills except the ink band.
5. **Inversion is emphasis.** Only three things get an ink band: the page's key figure with its title, the "What open data can't tell you" box, and the footer. The current nav item is inverted too.
6. **Every figure has a source.** Mark it `data-figure` with `data-source="<provenance link>"`. Link text is "(source)" or the document's name, underlined.
7. **Tokens only.** No raw hex or rgb outside `tokens.css`.
8. **Base size on `body`, never `html`.** Sizes are in rem, so changing the root font size shrinks everything.
9. **Motion:** only press feedback (`scale(0.97)`, 160ms `--ease-out`) and hover colour. Nothing else animates. Respect `prefers-reduced-motion`.

## Components
| Component | Spec |
|---|---|
| **Nav** | Brand in 15px medium, left. Links 14px, 6px 10px padding. Current link inverted (ink background, paper text). |
| **Key-figure band** | Ink band, padding 28px 24px. Left: label in `--on-ink-muted` 13px, then title `--t-title` medium, `--tight`. Right: the figure at `--t-hero`, `--tight`, then its label and "(source)". Stacks on narrow screens. |
| **Figure columns** | A ruled box (`--rule`, no top border when under a band) split into equal columns by 1px ink lines. Each: label `--t-label` muted, value `--t-value`. Columns stack below 720px. |
| **Tag** | `--t-label`, 2px 8px, square. **Outline** (1px ink) = an explained gap reason: Different period, Provisional vs revised, Scope, Definition, Rounding. **Solid** (ink fill, paper text) = Not yet explained, or a "gap" marker. Always text, never colour alone. |
| **Sourced table** | Caption above in `--t-label` muted. Head: 12px medium muted, `--rule` underneath. Rows: `--rule-soft`. Numbers right-aligned, never wrapped. On phones, wrap in `.scroll` with a min-width so all columns stay. |
| **Chain** | The five steps (Rule, Recording, Submission, Publication, Use) as a sourced table: #, step, what happens, source. The step where the story changes gets a solid "gap" tag. |
| **This-month strip** | A sentence first ("Inside/outside its usual range for the past 12 months"). Then: `--hair` track, the 12-month range as a 10px ink bar, the latest value as a 3px ink tick with a paper outline, England as a dashed ink line. A text key underneath. |
| **Can't-tell-you box** | Ink band, padding 16px 20px. Label "What open data can't tell you" in `--on-ink-muted`, then the question and who holds the data. |
| **Button** | 1px ink border, transparent, 10px 16px, 14px. Hover inverts. Press `scale(0.97)`. Use for "Download CSV". |
| **Footer** | Ink band, full width: "Independent. Not part of the NHS." on the left; data licence, refresh date and "Corrections" on the right. |

## Writing on the page
Plain headings that say what's there ("How the number is made", "This month", "What open data can't tell you"). Sentence case. Named trusts: describe, don't accuse (wording rules in `docs/planning/05-refined-plan.md`).

## Checks (automated)
**Fast, in `test_design_system.py`:**
- Every text/background pairing in the tokens has contrast ≥ 4.5:1.
- No raw colours outside `tokens.css`; no NHS blue; font weights only 400 and 500; no border-radius other than 0 (999px is not allowed either).
- Every `data-figure` has a non-empty `data-source`.

**Browser, in `tests/e2e/test_design_layout.py` (marked `e2e`):**
- Each page at 360px and 1280px: no sideways scroll on the page, no script errors, no failed requests.
- No text smaller than 12px.
- Interactive elements have a visible focus style.

New pages get added to `DESIGN_PAGES` in both test files.
