# Section 57-07: the lasso plots (batch 57.6)

## Overview

`dash coefpath`, `dash cvplot` and `dash bicplot` run Stata's own command
after `lasso`, `elasticnet` or `sqrtlasso` and draw its graph from Stata's
points on the stored-points route of WP-55 (`_dash_cmd_stata_points`).
The three were entered in 57-02 as proving commands (their `name(<name>,)`
and bicplot's empty label rule); this section certifies every measured
form and fixes what is drawn differently.  Rules: D117 does not apply
(the commands always draw), D123 (kept and marked under a filter: a
fitted model stands behind them), D133 (a difference seen is fixed).

## Risk: [green] - one twoway graph each; coefpath's many lines and its legend

## Dependencies

- Depends on: 57-02 (the route's fixes)
- Blocks: 57-08 (none of these is counted again, D132), 57-09
- Batch: 57.6

## User stories

- After `lasso linear ...` I type `dash coefpath` and get the
  coefficient paths as an interactive page, one line a variable.
- I type `dash cvplot` (or `dash bicplot`) and get the cross-validation
  function (the BIC function) with Stata's reference lines and their
  labels.
- Under a page filter the graph stays as drawn, marked as drawn from a
  fitted model.

## Business requirements

- BR-57.7.1 Every measured form that Stata draws is drawn (test/fixtures/mvqc_cases_truth.json): coefpath plain, `minmax`, `mono`, `rawcoefs`, `xunits(lnlambda)`, `lineopts()`, `data()`; cvplot plain, `minmax`, `se`, `xunits(rlnlambda)`; bicplot plain and `minmax` after selection(bic), and bicplot after a cross-validated lasso.
- BR-57.7.2 Stata's refusals are dash's, code for code: no lasso results r(301), results of another command r(301), cvplot after selection(bic) r(498), `||` after the command r(198), an unknown option.
- BR-57.7.3 `coefpath, data()` writes Stata's file as under Stata.
- BR-57.7.4 Under a filter the graph is kept and marked with the fitted-model line (D123).
- BR-57.7.5 A drawn difference from Stata is measured with a whole-image pair (D90) and fixed, or closed under D88/D89, or logged open in BUGS.md.
- BR-57.7.6 Stata's e() results are left as the command leaves them.

## Technical requirements

- TR-57.7.1 No new table rows: `coefpath`, `cvplot`, `bicplot` are rows of tables/first_words.tsv with programs `_dash_cmd_k_c_<word>` (57-02); they are not in `_DASH_CMD_DATA_KEYS`.
- TR-57.7.2 The reference lines (`xline()` with a label: the selected lambda, the minimum) and their texts are read from the stored graph.
- TR-57.7.3 cvplot's `se` band (a second plot) and its legend.
- TR-57.7.4 The reversed and logged x axis (`xscale(log reverse)`) with Stata's tick labels; the second x axis of the number of nonzero coefficients where Stata draws one.

## Test plan

- Truth block S07 of test/test_wp57_truth.cscript (data: lasso, lassobic, auto, pca):
  - Q5707-1: each drawn form through `cert_stored` (plot count, types, points, a text).
  - Q5707-2: `coefpath, data()` writes the file; e(cmd) is left.
  - Q5707-3: refusals code for code.
- Pairs: one row per drawn form in scripts/corpus/mvqc_pairs.jsonl; each picture looked at.
- Covering checks: the Python test files touched; WP-57 truth whole; WP-55/56 truth whole if the route or cert_points changes; program coverage; shard check.

## Tasks

1. Pairs of the 13 drawn forms; list differences.
2. Fix each difference, test first.
3. Truth block S07, pair rows, covering checks.
4. Commit on wp57; records (As built here, index, STATE, MEMORY); incremental re-index.

## As built

Done 13dec2026 at 3d517dbf on wp57.

- No new command: the three were entered in 57-02. 13 pairs, all "cannot be seen (D89)" after one fix, each picture looked at; truth block S07 (Q5707-1 ten forms by cert_stored, the plain three staying in Q5702-4; Q5707-2 the lone empty label rule, data(), e(cmd) left; Q5707-3 nine refusals), 8 s.
- Fixed (BUGS.md): dash bicplot after a cross-validated lasso drew an empty frame. _dash_cmd_sp_ride's rule for a label rule that is one empty text read ustrregexs() after a second ustrregexm() and asked a group the pattern does not have, so it wrote "(none)".
- Under a filter these graphs keep the fitted-model line (D123); nothing to build.
- Left as documented limits: {sub:BIC}, {sub:stop} drawn plain.
- Not run: full suites, notebook tier, option validation, output record; baselines not re-taken.
- Lessons: Mata's ustrregexs() holds the last ustrregexm()'s match only: read every part into a variable before another pattern is tried; a function's undeclared-looking spare variables (tmp, head, opts) may be relied on empty further down, so give a new rule variables of its own.

