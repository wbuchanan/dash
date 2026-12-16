# Section 57-05: the meta-analysis plots (batch 57.4)

## Overview

`dash meta funnelplot` (entered in 57-02 as a proving command), `dash meta
labbeplot`, `dash meta galbraithplot` and `dash estat bubbleplot` run
Stata's own command and draw its graph from Stata's points, on the
stored-points route of WP-55 (`_dash_cmd_stata_points`).  `meta
forestplot` is not a twoway graph and stays in WP-58.  Accepted proposal
A-86; rule D133 (every graph Stata produces is produced by dash wherever
Bokeh can draw it; a difference seen is fixed).

## Risk: [yellow] - markers sized by the studies' weights; contour areas

## Dependencies

- Depends on: 57-02 (the route's fixes: `metric()`, the `meta_` plot types)
- Blocks: 57-08 (none of these is counted again under a filter, D132: kept as drawn and marked, D123), 57-09
- Batch: 57.4

## User stories

- After `meta set` or `meta esize` I type `dash meta funnelplot`, `dash
  meta labbeplot` or `dash meta galbraithplot` and get Stata's graph as an
  interactive page: the same studies, lines, bands, titles and legend.
- After `meta regress` I type `dash estat bubbleplot` and get the bubble
  plot, each study's circle sized by its weight as Stata sizes it.

## Business requirements

- BR-57.5.1 Every measured form draws (test/fixtures/mvqc_cases_truth.json, 14 cases that Stata draws: funnel plain, by(), contours(), level(), metric(), n(), random; galbraith plain, noci, noregline; labbe plain, noreweighted, random; bubble plain, noci, reweighted); none is refused that Stata takes.
- BR-57.5.2 Stata's refusals are dash's, code for code: data not meta set r(119); `meta labbeplot` on data that are not two-group binary r(198); `estat bubbleplot` with no estimates r(301), after the wrong estimates r(321), `noweight` r(198); `||` after the command r(198).
- BR-57.5.3 The shortest words Stata takes are taken (`meta funnel`, `meta galbraith`, `meta labbe`); shorter ones are refused as Stata refuses them (r(199)); lower case only.
- BR-57.5.4 A drawn difference from Stata is measured with a whole-image pair (D90) and fixed, or closed under D88/D89, or logged open in BUGS.md.
- BR-57.5.5 Under a filter the graph is kept as drawn and marked (D123, D132).

## Technical requirements

- TR-57.5.1 Rows in tables/first_words.tsv: `meta labbeplot` (shortest `labbe`), `meta galbraithplot` (`galbraith`), `estat bubbleplot` (whole word; check what Stata takes), key `c_meta_labbeplot`, `c_meta_galbraithplot`, `c_estat_bubbleplot`, file `_dash_cmd`; `scripts/gen_tables.py` run; programs `_dash_cmd_k_c_<key>` in `_dash_cmd.ado`, each `_dash_cmd_stata_points "<words>" "" ...`; keys in `_dc_own`, in `_DASH_CMD_KEYS` (dash_render_cmd.py) and in test/program_coverage_map.py.
- TR-57.5.2 A stored scatter drawn with `[aweight]` carries its weights: the route writes the weight series with the plot's points and the renderer sizes the markers as `dash scatter ... [aw=]` does, from the scheme's size (`msize("scheme labbe")`, `msize("scheme bubble")`).
- TR-57.5.3 The funnel's contour areas (`meta_funnel` with `contours()`) are drawn with their fill colours and intensity and their legend keys; `yscale(reverse)` held.
- TR-57.5.4 `function` reference lines stored by Stata (`y = x`, the estimate's line, the regression line, `y = 0`) are drawn from their stored points with their line styles (`lstyle(refline)`, `lp(dash)`).
- TR-57.5.5 Text tags in titles and legend texts (`{&theta}`, `{sub:IV}`, `{&sigma}`) are drawn as twoway draws them.
- TR-57.5.6 `meta galbraithplot` adds `_meta_weight` to the data as Stata's command does (the user's data change as under Stata); nothing else of the user's data, r() or e() changes beyond what Stata's command changes.

## Test plan

- Truth block S05 of test/test_wp57_truth.cscript:
  - Q5705-1: each of the 14 forms through `cert_stored` (dash's stored plots equal Stata's graph: plot count, types, points), data setups `mq_data meta`, `metareg`, `metabin`.
  - Q5705-2: the weighted scatter's weights reach the page (labbeplot, bubbleplot): the graph file's plot holds the weight series, equal to Stata's.
  - Q5705-3: refusals, code for code (BR-57.5.2), and the words (BR-57.5.3).
- Python: a renderer test for markers sized from a stored plot's weights (test_cmd_forms.py or the file that covers weighted markers), one test per behaviour; first-word rows in test_tables_generated.py / test_dash_magic_rewrite.py as they loop over the table.
- Pairs: one row per drawn form in scripts/corpus/mvqc_pairs.jsonl, key `plotregion(lcolor(magenta))`; each picture looked at.
- Covering checks: gen_tables --check; the pytest files touched; WP-57 truth whole; WP-55/56 truth whole if the route changes; program coverage; option validation; shard check.

## Tasks

1. Enter the three commands (TR-57.5.1); run the 14 forms and list what is refused or drawn differently.
2. Fix each difference, test first (TR-57.5.2 to TR-57.5.5).
3. Truth block S05, pair rows, covering checks.
4. Commit on wp57; records (As built here, index, STATE, MEMORY); incremental re-index.

## As built

Done 12dec2026 on `wp57` at `cb25314f` (the two open issues of 57-04 fixed first, `db313a1c`).

- Entered: `meta labbeplot` (shortest `meta labbe`), `meta galbraithplot` (`meta galbraith`), `estat bubbleplot` (`estat bubble`, measured: Stata takes `bubble` to `bubbleplot`); `meta funnelplot` was entered in 57-02. Data keys (`_DASH_CMD_DATA_KEYS`): the three `meta` commands; `estat bubbleplot` is a model graph.
- All 14 measured forms draw; pairs (scripts/corpus/mvqc_pairs.jsonl, 14 rows more, 90 in all) all "cannot be seen (D89)", every picture looked at.
- Fixed: markers sized by the studies' weights (the route reads the plot's `wvar` series and stores it as `"w"`; the renderer sets the weight clause on the stored scatter; `msize("scheme labbe")` and `msize("scheme bubble")` are `msize(vsmall)`, measured on twoway, held in `_DASH_CMD_SCHEME_SIZES`); `meta funnelplot, by()` and `, n()` were refused (range() and n() of the funnel plot types are now dropped).
- Not changed: `{sub:}` around letters (`θ{sub:IV}`, `se{sub:j}`) is drawn as plain letters with dash's note, the documented limit of WP-30 P1.11b.
- Left open in BUGS.md: a by() panel's label stands low in its grey strip (about 8 px at a 720 px graph; plain twoway by() too, present at 2b71448c).
- Truth block S05 of test/test_wp57_truth.cscript: Q5705-1 (18 forms through cert_stored), Q5705-2 (weights stored: 10 and 12; scheme size kept; none for galbraith), Q5705-3 (11 refusals, 4 shortened words). 15 s.
- Checks run: gen_tables --check; the Python tests of test_tables_generated, test_dash_magic_rewrite, test_cmd_forms, test_function_test_map, test_cert_truth, test_dependency_guards, test_version_floor, test_render_parts; WP-57, WP-56, WP-55 truth whole; program coverage; option validation; shard check. Not run: full suites, notebook tier, output record.
- The 57-04 fixes (`db313a1c`): aspectratio() is the shape of what the plot region's margins leave (`_dash_frame_ratio`; margins up to 49% a side, 98% in all); the by() fit takes the array box's spare row height out of its measure (mdsshepard, separate).
