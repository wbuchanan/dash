# Section 57-04: the other multivariate plots (batch 57.3)

## Overview

`dash cabiplot`, `dash caprojection`, `dash mcaplot`, `dash mcaprojection`,
`dash mdsconfig`, `dash mdsshepard` and `dash procoverlay` run Stata's own
command and draw its graph from Stata's points, on the stored-points route
of WP-55 (`_dash_cmd_stata_points`).  `dash loadingplot` and `dash
scoreplot`, entered in 57-02, are certified here in their two-component
and `combined` forms (their graph matrix: 57-02, Q5702-7).  Accepted
proposal A-86; rule D133 (every graph Stata produces is produced by dash
wherever Bokeh can draw it; a difference seen is fixed).

## Risk: [yellow] - combined panels and a by() array with aspectratio()

## Dependencies

- Depends on: 57-02 (the route's fixes), 57-03 (grid of graphs with own aspectratio())
- Blocks: 57-08 (none of these is counted again under a filter, D132), 57-09
- Batch: 57.3

## User stories

- After `ca`, `mca`, `mds`, `procrustes`, `pca` or `factor` I type the
  graph command I know with `dash` before it and get Stata's graph as an
  interactive page, with the same points, labels, panels and titles.

## Business requirements

- BR-57.4.1 Every measured form (28 cases of test/fixtures/mvqc_cases_truth.json) draws; none is refused that Stata takes.
- BR-57.4.2 Stata's refusals are dash's, code for code (no estimates r(301), the wrong estimates, an unknown option, addplot()).
- BR-57.4.3 A shortened command word Stata refuses is refused; lower case only.
- BR-57.4.4 A drawn difference from Stata is measured with a whole-image pair and fixed, or closed under D88/D89, or logged open in BUGS.md.

## Technical requirements

- TR-57.4.1 Seven rows in tables/first_words.tsv (key `c_<word>`, file `_dash_cmd`), `scripts/gen_tables.py` run; seven programs `_dash_cmd_k_c_<word>` in `_dash_cmd.ado`, each `_dash_cmd_stata_points "<word>" "" ...`; the keys in `_dc_own` and in `_DASH_CMD_KEYS` (not the data keys: the graphs come from a fitted model); test/program_coverage_map.py.
- TR-57.4.2 A graph combine with xcommon/ycommon keeps each graph's axes (by()'s ixaxes/iyaxes on the grid route).
- TR-57.4.3 A graph of a graph combine keeps its xscale(range())/yscale(range()); a by() panel on its own scale still drops it.
- TR-57.4.4 `_dash_cmd_sp_panel`: a reference line given again is a line more; an axis title given again holds with its suboptions.
- TR-57.4.5 by() with aspectratio(): the array fits the graph's box (page code `_DASH_BY_FIT_JS`); a stored by() graph's panel takes no shaping of its own.

## Test plan

- test/test_wp57_truth.cscript block S04: Q5704-1 (28 forms, `cert_stored`: Stata's plots, Stata's points, a text), Q5704-2 (the panel keeps both lines, the title's size, the range; mdsshepard, separate is by()'s compact array), Q5704-3 (13 refusals code for code, seven shortened words).
- test/test_panel_grid.py: `test_common_scales_keep_each_graphs_axes`, `test_a_combined_graph_keeps_its_own_scale_range`, `test_a_by_grids_panels_are_shaped_once`.
- test/test_by_layout.py: `TestFrameAspectInChrome::test_the_squares_shrink_to_the_graphs_height` (release tier, Chrome).
- Pairs: scripts/corpus/mvqc_pairs.jsonl (28 rows of the forms, 4 plain twoway by() controls).

## As built (12dec2026)

- Commands, table rows, keys and coverage entries as in TR-57.4.1.  All 28 forms drew through the route with no change to it.
- Seven differences found by pairs; six fixed (BUGS.md, 12dec2026): the graphs of a combined graph with a common scale had no axes; a combined graph's graph lost its xscale(range()); a panel kept one of two xline() options and lost its y title's size; by() with aspectratio() in more than one row overflowed the graph's box, which cut the lower rows, the x axis and the note (plain `dash scatter ..., by() aspectratio()` too); a stored by() graph with aspectratio() never settled (two page scripts shaped each panel in turn).
- Open in BUGS.md: `mdsshepard, separate` array about 8% smaller than Stata's; `procoverlay, autoaspect` (aspectratio(500)) plot region 18 px wide for Stata's 27.
- `cabiplot, by()` is taken by Stata (not a refusal) and by dash.
- New functions: `_dash_panel_own_range`, `_dash_panel_by_shaped` (dash_render_by.py).  `_dash_apply_scale_ranges` gains `own_range`.
- The page code `_DASH_BY_FIT_JS` changed: stored model/page records that hold its text differ until re-taken (not re-taken).
- Checks run: gen_tables --check; WP-57, WP-56, WP-55 truth scripts whole; program coverage; option validation; cert_shards check; 20 covering pytest files (incl. the by() layout release tier).  Not run: full suites, notebook tier, output record.
