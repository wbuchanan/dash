# Section 57b-04: irtgraph (batch 57b.3)

Risk: yellow (one command, four kinds; a plot on a second y axis, which the route did not read).

## Overview

`dash irtgraph icc | tcc | iif | tif` after `irt` runs Stata's own command without drawing, reads the graph Stata built and draws it from Stata's points (the stored-points route, `_dash_cmd_stata_points`): the curves, the lines of `blocation`, `plocation`, `thetalines()` and `scorelines()`, and `tif, se`'s standard-error curve on its second axis.  Depends on 57b-01 (31 measured cases in `test/fixtures/teib_cases_truth.json`).  Rulings: D133, D123, A-87, A-89 (`irtgraph tif, se`'s second-axis curve).

## User stories

- After `irt 2pl q1-q6` I type `dash irtgraph icc` and see the six item characteristic curves under Stata's legend; `dash irtgraph icc q1 q2, blocation` marks each item's difficulty.
- `dash irtgraph tcc, thetalines(-1 0 1)` draws the test characteristic curve with Stata's lines and the labels of their values.
- `dash irtgraph tif, se` draws the information curve and, on a second y axis, the standard error.
- After a graded response model `dash irtgraph icc r1` draws a curve a category (`bcc`, `ccc`).
- What Stata refuses, dash refuses with the same code.

## Business requirements

- BR-1: every measured form draws Stata's plots with Stata's points.
- BR-2: a plot on a second axis is read and drawn on it, under that axis's title.
- BR-3: the plot-by-plot form `irtgraph icc (q1, lcolor(red)) (q2, lpattern(dash))` is taken; `addplot()` is drawn; `data()` saves Stata's file.
- BR-4: refusals code for code: no kind 321, a kind cut short 321, no irt results 301, `by()` 191, `if` 101, `||` 111 (icc, iif) or 101 (tcc, tif), items after tcc or tif 101, an unknown item 111.

## Technical requirements

- TR-1: row `irtgraph` in `tables/first_words.tsv` (whole word, key `c_irtgraph`), program `_dash_cmd_k_c_irtgraph`, key in `_dc_own` and `_DASH_CMD_KEYS`.
- TR-2: the route finds each plot's own plot region (`plotregion<r>.plot<p>`: plots are numbered over the graph, a plot on axis 2 is held by plot region 2), where it read `plotregion1` alone; `test/cert_points.do` reads them the same way.
- TR-3: `_dash_graph_overlay` gives irtgraph's own `||` refusal by kind.
- TR-4: bare `irtgraph` is Stata's own r(321).

## Test plan

- Cert: `test/test_wp57b_truth.cscript` block S04.  Q57b04-1: the measured drawn forms through `cert_stored`.  Q57b04-2: the second-axis curve and its axis title, `data()`'s file, `addplot()`, the model's results left.  Q57b04-3: refusals code for code.
- Pairs: 25 rows in `scripts/corpus/teib_pairs.jsonl`, every picture looked at.
- Not here (57b-08): help, gallery, guide, the notebook rewriter's measured words.

## Tasks

1. Table row, program, keys, `||` refusal.
2. Route: a plot's own plot region.
3. Truth block S04; pairs; records.

## As built (13dec2026, batch 57b.3)

- `dash irtgraph icc | tcc | iif | tif` on the route (key `c_irtgraph`, `_dash_cmd_k_c_irtgraph`); bare `dash irtgraph` is Stata's r(321).
- The route and `cert_points` find a plot in the plot region that holds it (plotregion1..9): `tif, se`'s curve on axis 2 is Stata's (A-89 closed; BUGS.md).
- `_dash_graph_overlay`: irtgraph's `||` is "varlist not allowed" r(101) after tcc and tif, "variable <word> not found" r(111) after icc and iif.
- Truth block S04 (11 s): Q57b04-1 23 forms, Q57b04-2 second axis, data(), addplot(), Q57b04-3 17 refusals.  25 pair rows (`irt-*`), all looked at: agree.
- Checks: WP-57b, 57, 56, 55 truth scripts and test_graph_family pass; 330 covering Python tests pass.  Full suites not run.
