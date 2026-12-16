# Section 57b-02: the balance and overlap plots (batch 57b.1)

> Part of: WP-57b · Risk: yellow (a box plot under by() is new to the route) · Batch: 57b.1 · Depends on: 57b-01 (rulings 13dec2026: A-87 to A-92) · Blocks: 57b-07 (filter), 57b-08 (documents, close)

## Overview

`dash tebalance density`, `dash tebalance box`, `dash teffects overlap`,
`dash teoverlap`, `dash lateoverlap` and `dash latebalance density` run
Stata's own command after the treatment-effects estimators and draw its
graph from Stata's points on the stored-points route
(`_dash_cmd_stata_points`).  Rules: D123 (kept and marked under a filter:
a fitted model stands behind every one), D133 (a difference seen is
fixed), A-88 (the route's refusal met here, `graph box` under `by()`, is
fixed here), A-91 (words as measured).

## User stories

- After `teffects psmatch` or `teffects nnmatch` I type
  `dash tebalance box age` and get the raw and matched box plots side by
  side, as Stata's balance plot.
- After any estimator `tebalance` follows I type
  `dash tebalance density age` and get the raw and weighted (or matched)
  densities in two panels, a line a treatment level.
- After `teffects ipw`, `ipwra`, `aipw`, `psmatch`, `telasso` or
  `stteffects` I type `dash teffects overlap` (or `dash teoverlap`) and
  get the overlap plot, a density a treatment level.
- After `lateffects` I type `dash lateoverlap` or
  `dash latebalance density age`.
- Under a page filter each graph stays as drawn with the fitted-model
  line.

## Business requirements

- BR-57b-02.1 Every form of `test/fixtures/teib_cases_truth.json` that Stata draws for these commands is drawn (30 cases: `tebal-*`, `overlap-*`, `late-*`).
- BR-57b-02.2 Stata's refusals are dash's, code for code: no estimates (301, 322), an estimator the command does not follow (321, 322), `by()` (191, 198), `||` (101, 198), `if` (101), `latebalance density` without a variable (100), `latebalance box` (198).
- BR-57b-02.3 `addplot()` of `teffects overlap` is drawn, as Stata takes it; `tebalance density, addplot()` is Stata's 198.
- BR-57b-02.4 Words: `tebalance`, `teffects overlap`, `teoverlap`, `lateoverlap`, `latebalance`, `box` whole; `density` from `den` (`tebalance`); `latebalance`'s shortest `density` measured here.  `dash teffects <estimator>` is refused as not a graph command.
- BR-57b-02.5 Stata's e() and r() results are left as the command leaves them.
- BR-57b-02.6 A drawn difference is measured with a whole-image pair (D90) and fixed, or closed under D88/D89, or logged open in BUGS.md.

## Technical requirements

- TR-57b-02.1 Six rows of `tables/first_words.tsv` (keys `c_tebalance_box`, `c_tebalance_density`, `c_teffects_overlap`, `c_teoverlap`, `c_lateoverlap`, `c_latebal_density`: a key program's name fits Stata's 32 characters), generated blocks by `scripts/gen_tables.py`; programs `_dash_cmd_k_<key>` in `_dash_cmd.ado`; the keys in `_dc_own` and in `_DASH_CMD_KEYS` (`dash_render_cmd.py`); none in `_DASH_CMD_DATA_KEYS`.
- TR-57b-02.2 `tebalance box`: Stata's graph is `graph box <var> <weight>, by(<raw or matched>)`.  The route reads a stored box plot under `by()` into dash's box plot (WP-53) by panel.  Impact analysis before the route's functions are edited.
- TR-57b-02.3 `tebalance` refits the model ("refitting the model using the generate() option"): Stata's note is left on the screen.
- TR-57b-02.4 No baseline re-taken; no served code touched.

## Test plan

- Truth block S02 of `test/test_wp57b_truth.cscript` (data from `test/cert_teib_data.do`):
  - Q57b02-1: each drawn form through `cert_stored` (graphs, plot count, types, a title).
  - Q57b02-2: `tebalance box`: two panels, a box a panel with Stata's quartiles.
  - Q57b02-3: refusals code for code; words.
  - Q57b02-4: e(cmd) left.
- Python: a stored box plot under `by()` in `test/test_cmd_forms.py` (the existing stored-points class extended); the rewriter's words are 57b-08's.
- Pairs: a row a drawn form in `scripts/corpus/teib_pairs.jsonl`; each picture looked at.
- Covering checks only: the Python files touched, the WP-57b truth whole, WP-57 truth if the route changes, `gen_tables.py --check`, program coverage, shard check.

## Tasks

1. Table rows, key programs, key lists; generated blocks.
2. `tebalance box` on the route (test first).
3. Truth block S02; pairs; fix differences seen.
4. CHANGELOG; records.

## As built (13dec2026, commit 762bd9b8)

- Six rows of `tables/first_words.tsv`, key programs, `_dc_own`, `_DASH_CMD_KEYS`; the generated blocks.  `latebalance density` is taken from `den`, as Stata takes it (measured in Q57b02-3).
- `tebalance box`: `_dash_cmd_sp_box`, `_dash_cmd_sp_box_at`, `_dash_cmd_sp_box_put` (dash_cmd.mata) write each box as five twoway layers (rbar, rspike, two pcspike, scatter) from the serset's rows (`_box_sort` 1 median, 2 and 3 quartiles, 4 and 5 adjacent values, 9999 outside), the fill at 50 percent as the scheme's, a blank x title and an inner margin for graph box's layout; `_dash_cmd_sp_panel` writes a later panel's paired-coordinate plots on four variables.
- `teffects overlap, addplot()`: the graph's command is "addplot <plots> ||"; the route runs Stata's command again without `addplot()` and reads that command with the added plots after it.
- `||`: `_dash_family_overlay` holds the measured lines and a fourth element, the code when no comma comes before the `||` (101 for `teffects overlap`, `teoverlap`, `lateoverlap`).
- Checks: truth block S02 (25 s) and the WP-57b, WP-57 and WP-55 truth scripts whole and test_graph_family.cscript: all passed.  Python: test_cmd_forms, test_dash_magic_rewrite, test_cert_truth, test_dependency_guards, test_abbreviations, test_tables_generated, test_refusal_lines_p17, test_help_claims_notebooks, test_function_test_map, test_help_claims_1: passed.  31 pairs (`scripts/corpus/teib_pairs.jsonl`), every picture looked at: all within D89.
- Open: BUGS.md "Under by(), an x tick label at the axis's start is cut" (dash's own twoway too).
- Not done here (57b-08): help, gallery, guide, the notebook rewriter's measured words.  Not run: full suite, cert tiers, arch-check.
- Risk of the edits: `_dash_cmd`, `_dash_cmd_stata_points`, `_dash_cmd_sp_panel`, `_dash_family_overlay`: UNKNOWN in the index (Stata and Mata are not resolved); by text, `_dash_cmd_stata_points` is called by every route command.
