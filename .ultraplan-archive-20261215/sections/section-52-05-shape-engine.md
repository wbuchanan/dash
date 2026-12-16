# Section 52-05: The shape engine -- statistics, category axis, hover, table, click and filters for aggregated shapes

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

> Read `index.md`, "Update of 03dec2026: after the architecture consolidation", first: it overrides this file where they differ.  The "Phase 4 review (24nov2026)" still holds where the update does not replace it (P4-3, P4-4, A-10, A-11, A-12).

> Part of: WP-52 (Groundwork; `graph bar`, `hbar`, `graph dot`) · Items: SE-1, SE-2, SE-3, SE-4, SE-5 · Risk: red · Batch: 52.3 · Depends on: 52-04 (and through it 52-01, 52-03) · Blocks: 52-06, 52-07 · Tasks: 12, 5 commits · Case-id prefix: Q5205

## Overview

**What is missing today.**  dash draws only twoway layers.  Nothing in the renderer computes a statistic per group and draws one shape for it: the nearest things are the histogram (bins with member rows, `GlyphMapper.map_histogram` in `dash_render_glyphs.py`) and the KPI cards (the page's `dash_kpi_of` in `dash_render_filters.py`, which the build runs through `DashRenderer._kpi_statistic` in `dash_render_renderer.py`).  There is no category axis (no group labels at computed places, no second row of labels for an outer group), no hover that names a group and its statistic, no `table` that lists what is drawn, no click on a shape, and no recount of grouped shapes when a filter moves.  The part `dash_render_graph.py` exists (52-03) but holds no drawing code.

**What will be true after.**  One rule computes every aggregated family type of WP-52 and WP-53, and it is written once, as page JavaScript (A-32): the build calls it through the embedded engine (`_dash_js`, `dash_render_core.py`) and the saved page calls the same text after a filter move.  The drawing around it is Python in the part `dash_render_graph.py`.

- **SE-1.**  The page function `dash_agg_shapes(frame, spec)` computes Stata's `(stat)` list per group (up to three `over()` levels, several y variables, weights) and returns one row per drawn shape, with its coordinates, labels, statistic name and value, row count and member row ids, plus a description of the category axis.  Its statistics come from the page's `dash_kpi_of` family (`dash_kpi_kept`, `dash_kpi_value`, `dash_kpi_moments`).  The build reaches it through the Python name `_dash_agg_shapes(frame, spec)`, a call into the engine that holds no rule.
- **SE-2.**  `_dash_cat_axis(fig, axis, look)` draws that description on a numeric axis (PD-52.8): labelled ticks at the computed places, and one further label row per outer `over()` level; vertical and horizontal.
- **SE-3.**  `_dash_shape_layer(fig, source, spec, look, view=None, color_idx=0)` draws the shapes as one renderer, with the default hover of M11 (group labels, the statistic with its name, row count), and the graph's `table` option lists one row per drawn shape.
- **SE-4.**  A click on a shape (and a box drawn over shapes) selects the shape's rows through the path histogram bars already use; shapes with at least one row selected in another linked graph are drawn selected and the others dimmed (P4-4).  Nothing is filtered (M10).
- **SE-5.**  A saved page recounts the shapes when a filter moves: one branch of the page's one filter callback (`_dash_filter_callback`) calls the same `dash_agg_shapes`, keeping the categories and their order; the mark "(groups unfiltered)" shows only when a group emptied or the order would have changed (P4-3).

This holds for saved pages and notebooks.  Nothing is built for the served application (A-25); what it would need is listed at the end of this file.

No user-visible command exists at the end of this section: `dash graph bar` is still the skeleton of 52-04 until 52-06 lands the `gbar` row.  This section is tested through hand-built specs and a test-only type key.

**Test order and commit rule.**  Five commits, in item order, on `wp52-s05`.  Each item starts with a task that writes its failing tests (AttributeError on the missing name, or the engine's "failed in the engine" error for a missing page function, counts as red), saves the failure text and does not commit; its last task commits.  SE-1, SE-4 and SE-5 change page JavaScript: each ends with every Chrome test, the re-derived saved-page digest and the page functions' record (index R3, A-33).  52-05-12 hands back.

### Section decisions (binding on the executor)

Throughout, `P` is the per-spec column prefix dash already uses (`_DASH_RP`, `dash_render_core.py`); the part `dash_render_graph.py` runs in the renderer's one namespace (A-28) and uses every earlier name directly.  There is no `host` argument anywhere.

- **D-52-05.a The return value.**  The page function `dash_agg_shapes(frame, spec)` returns one object `{shapes: ..., axis: ...}`; the Python caller `_dash_agg_shapes(frame, spec)` returns the 2-tuple `(shapes, axis)` A-9 names, as dicts.
  - `shapes` is an object of equal-length arrays (in Python a dict of equal-length lists, ready for a `ColumnDataSource`).  Columns, in this order:

    | Column | Type | Meaning |
    |---|---|---|
    | `P_pos` | number | centre of the shape on the category axis |
    | `P_lo`, `P_hi` | number | the shape's two edges on the category axis (`pos -/+ width/2`) |
    | `P_base`, `P_end` | number | start and end on the value axis (a stacked segment starts where the one before it ended) |
    | `P_value` | number | the statistic's value (NaN = nothing drawn for this slot) |
    | `P_text` | text | the value as the page writes it: `dash_kpi_text(value, fmt, datekind, storage)` with the y variable's display format; `%9.0g` for `count`, `percent` and under `percentages` (to confirm at execution against Stata's bar labels) |
    | `P_stat` | text | the statistic with its name, as Stata words it: `mean of price` (from trial T-4; default `<stat> of <varname>`, `percent` and `frequency` alone for `(percent)`/`(count)` with no variable) |
    | `P_n` | whole number | rows behind the value (rows with a usable value and weight) |
    | `P_g1`, `P_g2`, `P_g3` | text | the group label at over level 1 (innermost), 2, 3; `""` for a level not used |
    | `P_yvar` | text | the y variable's label (legend text) |
    | `P_series` | whole number | 0-based index in the colour cycle |
    | `P_slot` | whole number | 0-based index of the shape's place on the category axis (shapes of one stack share a slot) |
    | `P_key` | text | the group's identity: the over values joined by U+001F, then the y index; stable under a filter |
    | `P_ci_lo`, `P_ci_hi` | number | only when a `meanci` statistic is present; NaN elsewhere |
    | `P_members` | array of row ids | the `_ROW_ID_COLUMN` values of the rows behind the shape (PD-52.9) |

  - `axis` is an object: `{orient: "v"|"h", levels: [{var, title, ticks: [number], labels: [text]}, ...] (innermost first), range: [lo, hi], width: number, slots: whole number, value_title: text, value_min: number, value_max: number, stale: boolean, notes: [text]}`.  `stale` is false at the build (D-52-05.h); `notes` is left empty by the page function (the size note is added in Python, TR-52-05.1).
- **D-52-05.b The inputs.**
  - `frame`: an object of equal-length columns, one per Stata variable the spec names (every y variable, every over variable, the weight) plus `_ROW_ID_COLUMN`.  Numbers are doubles with NaN for missing; a string variable is an array of texts with `""` for missing; a Stata date is in the units the source holds, with its kind in `spec.datekinds`.  At the build the caller sends the layer's rows; at a recount the page sends the rows the filters kept.
  - `spec`: a plain object.  The index's interface names `kind`, `stats`, `over`, `flags`, `weights`.  This section adds optional keys, each with a default, so the interface's five keys alone still work:
    - `kind`: `"bar"` or `"dot"`.
    - `stats`: an array of `[stat, var, label]`.
    - `over`: up to three `[var, options]`, with `options` an object: `sort` (`null` | `{by: "var", var: name}` | `{by: "index", k: whole number}` | `{by: "stat", stat: s, var: name}`), `descending`, `reverse`, `relabel` (object position -> text), `gap` (`null` | `["abs", pct]` | `["mul", factor]`), `labels` (object value -> text: the variable's value labels, written by the ado side).
    - `flags`: booleans `asyvars`, `stack`, `percentages`, `nofill`, `missing`, `cw`, `ascategory`, `allcategories`, `groupyvars`, `assecondcategory`.
    - `weights`: `null` or `{var, kind}` with kind `aweight`, `fweight` or `pweight` (`iweight` is refused upstream, [S] A.9).
    - `prefix` (default `_DASH_RP`; the Python caller always sends it); `orient` (`"v"`; `"h"` for hbar and dot);
    - `geometry` (object of gaps in percent of a bar's width: `bar_gap`, `group_gap`, `supgroup_gap`, `outer_gap`; default from `test/fixtures/graph_family_geometry_truth.json`, which trial T-4 writes; if a key is absent there, s2color's scheme values [S] A.1: 0, 67, 200, 20);
    - `row_id` (the name of the row-id column in `frame`);
    - `rows` (the row ids the layer may count, or `null` for all: a by() panel or an `if`);
    - `keep` (`null` at the build; the build's slots and axis when a recount must keep the categories, D-52-05.h);
    - `level` (confidence level for `meanci`, default 95);
    - `exclude0` (boolean, default false: the base is 0 and 0 is inside `value_min..value_max`);
    - `formats`, `storage`, `datekinds` (objects variable -> Stata display format, storage type, date kind, for `P_text`).
- **D-52-05.c** withdrawn (A-32): statistics no longer come from a Python function.  See D-52-05.m.
- **D-52-05.d Groups and order.**
  - A row belongs to a group by its over values.  A missing over value drops the row unless `flags.missing`; then missing is its own category, last (extended missings in Stata's order after `.`).
  - Groups at each level are in ascending order of the over variable's values (strings by Stata's `sort` order: code-point order), unless `sort`, `descending` or `reverse` says otherwise.  `sort(var)`: by the mean of `var` in the group (to confirm in the fixture: Stata documents "the mean of varname"); `sort(#)`: by the height of the #th y variable; `sort((stat) var)`: by that statistic.  Ties keep value order.
  - `nofill` (default behaviour is fill): with two or more over levels every combination of the levels' categories has a slot, empty when no row has it; under `nofill` only observed combinations have slots.  (Which of the two is Stata's default, and what `allcategories` adds, is read from the geometry fixture; default as written here, from the help's wording.)
  - `cw`: rows with a missing value in any y variable are dropped for every statistic; otherwise each statistic uses its own variable's non-missing rows.
  - Several y variables, or `asyvars` (the first over level becomes the series): shapes of one group sit side by side in y order with `bar_gap` between them, or on one slot when `stack`.  `ascategory` makes the y variables the innermost category level (one colour).
- **D-52-05.e Stack and percentages.**  `stack`: within a slot, positive values accumulate upward from the base and negative values downward, each in series order ([B] 2: Bokeh's `Stack` cannot do this; default rule, to confirm in the geometry fixture's `stack_negative` key).  `percentages`: each value is replaced by 100 * value / (sum of the values of its group across the series) before stacking; `P_stat` is unchanged and `P_value` holds the percentage.
- **D-52-05.f Positions (PD-52.8).**  The unit is one bar width (`axis.width` = 1.0).  Walking the slots in order from position `outer_gap/100 + 0.5`: the next slot in the same innermost group is `1 + bar_gap/100` further; a new level-1 group adds `group_gap/100`; a new level-2 or level-3 group adds `supgroup_gap/100`; an over level's own `gap()` replaces the scheme gap for that level (`*#` multiplies it).  `axis.range` is `[0, last centre + 0.5 + outer_gap/100]`.  A tick for a group is at the mean of its first and last slot centres.  For `orient == "h"` the same numbers are used and the range is drawn reversed so the first category is at the top (the axis's `flipped` property; from trial T-1, default `fig.y_range.flipped = True`).  Trial T-4's fixture overrides any of these rules; trial T-1 may replace the numeric axis by a `FactorRange`, in which case this decision is rewritten before 52-05-04 starts and the maintainer is told.
- **D-52-05.g Selection look and the echo rule (P4-4).**  A shape is drawn selected when at least one of its member rows is selected in the layer's own row source; when no row is selected every shape is drawn normally.  Unselected shapes take `_NONSELECTION_ALPHA` (0.15, `dash_render_renderer.py`), as markers do.  Bars take click and box select, not lasso or polygon select ([B] 0.3); the text for the help is fixed here for 52-08: "Bars can be clicked or box-selected; a lasso does not select bars."
  - **The echo rule.**  Two writes meet: a shape selection writes the row selection (forward), and a row selection writes the shape selection (reverse).  Without a rule, selecting three points inside one bar would highlight that bar, which would then select every row of the bar.  So the forward step does nothing when the shapes' selected list already equals what the reverse rule gives for the rows now selected (`dash_shape_picks`, TR-52-05.6): such a selection is the reverse step's own write.  Known edge, accepted unless trial T-6 or the Chrome test shows a better mechanism: a click on a bar whose shape is already the exact echo of a smaller row selection changes nothing until the selection is cleared.  The mechanism is checked in Chrome (52-05-08, 52-05-09) and reported at hand-back.
- **D-52-05.h Filters keep the categories (P4-3, PD-52.11).**  On a saved page the slots, positions, tick labels, colours and order are those of the build: the recount calls `dash_agg_shapes` with `spec.keep` set.  A shape whose group has no kept row gets `P_value` NaN, `P_text` `""`, `P_n` 0, an empty `P_members` and `P_base = P_end = NaN` (nothing drawn; its place stays).  The value axis follows the page's own re-finish of planned axes at the end of the filter script (`dash_axis_finish`, `dash_render_axes.py`); which columns of a shape layer that plan reads is to confirm at execution (the histogram stamps `_dash_tick_fields` and `_dash_span_fields` on its renderer).  The cue (PD-52.11): kind `"groups"`, legend suffix `" (groups unfiltered)"`.  It is shown **only while** the kept rows would give a different set or order of categories than the build's (a group emptied, or a `sort()` order changed): `axis.stale` from the recount, carried through the conditional mark dash already has (a frozen tag with `cond`; the page script's `_dash_unrefit[ac.mark]`, read where the stale marks are set).  If the conditional mark cannot carry this at execution, the fallback is the histogram's rule (marked whenever a filter removes a row of the layer) and the maintainer is told at hand-back.
- **D-52-05.i** withdrawn (A-25): no served recompute is built.  See "Deferred until the served application returns".
- **D-52-05.j How the existing parts learn of a shape layer.**  By attributes on the renderer, as the histogram does, never by type name:
  - `r._dash_agg_source`, `r._dash_agg_config` (`{"type": "shapes", ...}`, TR-52-05.7), `r._dash_agg_rows`: read unchanged by `DashRenderer.render` (`dash_render_renderer.py`), which hands every such renderer's source and config to the one filter callback;
  - `r._dash_bin_raw = source`: read unchanged by `DashRenderer._wire_brush_callbacks` (`dash_render_renderer.py`), which wires a bars' source whose row source is a link group's;
  - `r._dash_shape_table = {"columns": [...], "titles": [...]}`: new, read where the `table` option is built (SE-3);
  - `r._dash_shape_axes = [axis models]`, `r._dash_shape_spec = spec`: new; read by the frozen-tag branch (TR-52-05.7) and kept for the deferred served recompute.
  The changes outside `dash_render_graph.py` are then: the new page functions and one recount branch in `_FILTER_JS`, one fallback column name and the echo test in `_BRUSH_JS`, the block `_DASH_SHAPE_PICKS_JS` (all `dash_render_filters.py`); one entry in `_DASH_STALE_SUFFIX` (`dash_render_core.py`); the fourth suffix in `_DASH_STALE_STATUS_HTML`, one branch where the table is built, one branch where a layer's frozen tag is made, and the reverse callback's wiring (all `dash_render_renderer.py`).
- **D-52-05.k Reuse by WP-53.**  `kind` accepts `bar` and `dot` now; `dash_agg_shapes` throws `kind <k> is drawn from WP-53` for `box` and `pie`, and `kind <k> unknown` for any other word.  Grouping, order, positions, members, hover rows, the table and the click path contain no bar-only assumption: everything bar-only (width, base, stacking) is in the page function `dash_shapes_place_bar`, one function, so WP-53 adds `dash_shapes_place_box` and `dash_shapes_place_pie` beside it.
- **D-52-05.l Test-only type key.**  Tests of this section that need a whole page draw a plot of type `_t_shape`.  The key is put into the family table for one test's duration by a fixture `shape_probe` in the helper module `test/graph_shapes_helpers.py` (A-34: no test file reads another): it wraps `dash_render._dash_family_dispatch` (52-03, A-29) with pytest's `monkeypatch` so that the returned dict also holds `_t_shape`, bound to a probe mapper that calls `_dash_shape_layer`.  No shipped file names `_t_shape`.  To confirm at execution: that 52-03 landed `_dash_family_dispatch` and that the drawing code reads it at call time; if not, stop and report.
- **D-52-05.m Statistics (replaces D-52-05.c; A-32).**  One page function, `dash_shape_stat(vals, ws, stat, wkind, level)`, returns `{value, n, ci_lo, ci_hi}`.  It holds no arithmetic the cards already have: the kept pairs come by `dash_kpi_kept`'s rule and the value from `dash_kpi_value(vals, ws, wkind, stat, weighted)`, the two halves of `dash_kpi_of`; moments from `dash_kpi_moments`.  Checked against the code on 03dec2026, for every statistic `graph bar` and `graph dot` take ([S] A.1):

  | Statistic | In `dash_kpi_value` today? | Route |
  |---|---|---|
  | `mean` | yes | `dash_kpi_value` |
  | `median`, `p1` .. `p99` (`p50` = `median`) | yes (Stata's percentile rule; `dash_wpctl` when weighted) | `dash_kpi_value` |
  | `sum` | yes (weight times value under the raw weights) | `dash_kpi_value` |
  | `count` | yes (an fweight's sum, else the rows kept) | `dash_kpi_value` |
  | `min`, `max` | yes | `dash_kpi_value` |
  | `sd` | yes (N-1) | `dash_kpi_value` |
  | `semean` | yes (sd/sqrt(N)) | `dash_kpi_value` |
  | `iqr` | yes | `dash_kpi_value` |
  | `meanci` | the mean yes; the ends no | mean and sd from `dash_kpi_value` / `dash_kpi_moments`; ends = mean -/+ `dash_ci_t(level, n - 1)` * semean (`dash_ci_t` is in the page script; the formula is to confirm against the fixture) |
  | `percent` | no | computed in `dash_agg_shapes` over the whole table after the per-group counts: default 100 * count / total over every drawn shape of the same y variable (with `over()` and no y variable the percentages are of the over variable, [S] A.1; from the fixture) |
  | `rawsum` | no | Needs a ruling (Notes, R-1) |
  | `sebinomial`, `sepoisson` | no | Needs a ruling (Notes, R-1) |
  | `first`, `last`, `firstnm`, `lastnm` | no | Needs a ruling (Notes, R-1) |

  - `dash_kpi_value` also knows `dcount`, `range`, `var`, `cv`, `skewness` and `kurtosis`; `graph bar` does not take them, and `dash_shape_stat` refuses them with the same error as any other unknown word: it throws `(<word>) invalid statistic` (the ado side refuses first, with Stata's words, in 52-06).
  - **Weights.**  The cards' rule is `summarize`'s, for `aweight`, `fweight` and `iweight`; it has no `pweight` branch (any kind but `aweight` is used raw).  `graph bar` follows `collapse` and takes `aweight`, `fweight` and `pweight`.  Whether `collapse`'s answer equals the cards' for each statistic and weight kind is not known: `test/fixtures/gbar_stats_truth.json` (this section's truth) decides it, row by row.  What is done where they differ is part of R-1.
  - Until R-1 is ruled, this file's working rule is: a statistic or weight kind the cards' functions do not give is one more branch of `dash_shape_stat` in the page script, written by `collapse`'s documented definition and held by a fixture row; `dash_kpi_value` is not edited, so no card changes.
- **D-52-05.n One definition, and how the build calls it (A-32, A-34).**
  - The rule is the text of `dash_agg_shapes` and its helpers (`dash_shape_stat`, `dash_shapes_rows`, `dash_shapes_groups`, `dash_shapes_table`, `dash_shapes_sort`, `dash_shapes_place_bar`) in `_FILTER_JS` (`dash_render_filters.py`).  No Python function computes a statistic, a group, an order or a position for a shape.
  - `_dash_agg_shapes(frame, spec)` in `dash_render_graph.py` is the caller: it turns the frame's columns into what the engine takes (numbers as float arrays, texts as lists, row ids as positions so that whole-number ids come back whole, as `_dash_hist_bin_rows` in `dash_render_statistics.py` does), calls `_dash_js("dash_agg_shapes", frame, spec)` once, and returns `(out["shapes"], out["axis"])` with the member positions turned back into ids.
  - It is registered as an engine pair in `test/js_twins.py`: `"dash_agg_shapes": {"py": "_dash_agg_shapes", "route": "engine", "how": "values"}` (the script returns an object, the Python its values as a tuple).  What the registry's tests then require (`test/test_js_twins.py`, read 03dec2026): the key is in the page functions' record with vectors; the Python name resolves; its body after the docstring holds the text `"dash_agg_shapes"` and a `_dash_js(` call; a body of more than 12 code lines needs a `"keeps"` text saying what Python-only work it does; the registry's totals in `TestTheRegistryIsComplete::test_the_counts` are rewritten for the new row.  If the caller's conversions make `"values"` impossible on the recorded arguments, the row is `"how": "hand", "kind": "vectors", "tests": ["test_graph_shapes.py"]` instead and the commit body says why.
  - No Python function may be named after another new page function (`_dash_shape_stat`, `_shape_stat`, `_dash_shapes_rows` and so on): the registry treats a shared name as a pair.
- **D-52-05.o Page size.**  This section adds script to every page that carries the filter script, whether or not it draws a shape.  The added size is measured, reported and held by no test (U-2): see TR-52-05.10.

## Risk: [red] -- new page JavaScript in the filter and brush paths, and statistics that must equal Stata's

**Why.**  `_FILTER_JS` and `_BRUSH_JS` run on every saved page with a filter or a link; a mistake there breaks existing dashboards.  The rule's numbers are what every bar, dot, box and slice of WP-52 and WP-53 shows, and Stata's layout rules are not readable from its source ([S] A.8), only measurable.  The build now runs the same text, so a fault in it is a fault of the first draw as well.

**Risk factors.**
1. A syntax or scope error in the new page functions or the new branch stops every recount on every page (the script is one body inside one `try`).
2. `DashRenderer._wire_brush_callbacks` cuts the brush script out of `_FILTER_JS` by marker text (from `"// ---- KPI recompute, shared by"` to `"dash_apply_kpis(new_data,"`, and from `"function dash_pctl("` to `"// Stata's kernels ([R] kdensity)"`; re-read 03dec2026).  A function placed inside a slice goes into every brush script; one placed outside is not in the brush script's scope.
3. `collapse`'s weighted statistics differ from `summarize`'s in ways the cards' rule does not cover; `pweight` has no branch at all.
4. The numeric category axis may not reproduce Stata's gaps or outer label rows (PD-52.8's open trial T-1); the page's axis re-finish after a move may overwrite fixed ticks.
5. Selection loops: shape selection sets row selection, which sets shape selection (D-52-05.g).
6. The per-layer recount loop of `_FILTER_JS` skips a config that has neither `varname` nor both `xvar` and `yvar`: a shapes config has neither.
7. The build's first draw now crosses into the engine once per shape layer; a large frame costs time, and the engine stops a call at its memory limit.
8. Every page's script text changes: the saved-page digest, the page functions' record and every Chrome test see it.
9. The script grows on every page (D-52-05.o).

**Mitigation.**
1. 52-05-11 opens a page with a histogram and a shape layer together in headless Chrome and reads the console before the tests run; the build's own call fails loudly (`DashJsError`) on a syntax error, so 52-05-02 sees it first.
2. `dash_agg_shapes` and its helpers are placed directly before `function dash_hist_bin_rows(`, inside the `_FILTER_JS` body but outside both brush slices; the one function the brush script needs (`dash_shape_picks`) is a block of its own, `_DASH_SHAPE_PICKS_JS`, joined to the brush script only on a page that wires a shape layer.
3. `gbar_stats_truth.json` holds `collapse`'s answers per statistic and weight kind; one looped test compares every row; R-1 is asked before 52-05-02 writes a branch.
4. 52-05-04 reads trial T-1's answer first and stops for a ruling if it replaced PD-52.8; 52-05-10's Chrome test reads the category ticks after a move.
5. The echo rule of D-52-05.g, checked in Chrome on "three points inside one bar".
6. The shapes branch sits directly after `_pick` is defined in the loop and before the `varname` test, and ends with `continue`.
7. 52-05-03 times one build of a 5,000-shape layer (the starting value of `bar_shapes`, A-12) and reports it; no test holds the time.
8. 52-05-03, 52-05-09 and 52-05-11 each re-derive `_SAVED_DIGEST`, add to the page functions' record and run every Chrome test file (R3).
9. TR-52-05.10.

## Dependencies

- **Depends on:** 52-04 (the `_dash_graph` skeleton writes a plot of type `gbar` with the `gb_*` option keys this rule reads; the soft-cap rows of A-12: `_DASH_WARN_LIMITS`, `_dash_limits(..., kind="warn")`), 52-03 (the part `dash_render_graph.py` in `_DASH_RENDER_PARTS`, `_dash_family_dispatch`), 52-01 (trial answers T-1 category axis, T-4 geometry and option tables, T-6 the click path against today's code, in `.ultraplan/research/trial-run-52.md`; `test/fixtures/graph_family_geometry_truth.json`).  Re-read trial-run-52.md first: if T-1 amended PD-52.8, stop and report before 52-05-04; if T-6 names another object than TR-52-05.6 does, T-6 wins.
- **Blocks:** 52-06 (the rows `gbar`, `ghbar` of `GlyphMapper._map_shapes` call `_dash_shape_layer`), 52-07 (`gdot`).
- **Parallel batch:** none.  52.3 holds this section alone because it changes page JavaScript.
- **Can run with:** nothing; one Stata slot (`scripts/stata_slot.sh`) for the truth extract and the cscript block.

## Evidence

Re-read in the code at `a744871a` on 03dec2026.  Anchors are a name and its file; find one with `grep -n "<name>" dash.ado dash_parse.mata dash_render*.py`.

**How the build runs a page function** (`_dash_js`, `dash_render_core.py`):

```
def _dash_js(name, *args, arrays="list"):
    """Call the page's function *name* in the engine with *args* and return
    its result as Python (_dash_js_dec); one crossing to the engine (and
    one more for each large array the result holds)."""
    text = _dash_js_run("dashjs_call", name, args)
    return _dash_js_dec(json.loads(text, parse_int=float), arrays,
                        bufs=getattr(text, "bufs", ()))
```

- The engine's library is cut from the page's script blocks: `_dash_js_blocks` (`dash_render_engine.py`) takes every module constant whose name starts with `_` and ends with `_JS` and that declares a `function dash_<name>(`, unless its text is part of a longer block.  A function added to `_FILTER_JS`, or a new constant such as `_DASH_SHAPE_PICKS_JS`, is therefore callable from the build with no further step.
- A JavaScript exception reaches Python as `DashJsError`, text `dash: the page's <name> failed in the engine: <message>` (`_dash_js_run`, `dash_render_engine.py`).
- Whole numbers come back as floats (`parse_int=float`); `_dash_js_map` applies a per-value function to a column in one crossing; `_dash_js_on_models` runs a page function on the build's Bokeh models through stand-ins and copies back what it set (`dash_render_engine.py`; `.archplan/arch4-report.md`, "How a Python name runs the page's rule on the build's objects").

**The precedent for an engine caller that keeps row ids whole** (`_dash_hist_bin_rows`, `dash_render_statistics.py`):

```
    ids = list(row_ids)
    whole = [isinstance(v, (int, np.integer)) for v in ids]
    out = _dash_js("dash_hist_bin_rows", dict(ac),
                   np.asarray(xs, dtype=float),
                   np.arange(len(ids), dtype=float),
                   None if ws is None else np.asarray(ws, dtype=float),
                   float(n_bins))
    return [[int(ids[int(i)]) if whole[int(i)] else ids[int(i)] for i in b]
            for b in out]
```

Its registry row (`test/js_twins.py`): `"dash_hist_bin_rows": {"py": "_dash_hist_bin_rows", "route": "engine", "how": "same"}`.  The cards' row: `"dash_kpi_of": {"py": "DashRenderer._kpi_statistic", "route": "engine", "how": "hand", "kind": "vectors", "tests": ["test_kpi_format.py"], "keeps": "Python reads the column ..."}`; `"dash_kpi_moments": {"py": None, "route": "engine", "how": "hand", "kind": "vectors", "tests": []}`.

**The cards' statistics in the page script** (`dash_render_filters.py`):

```
function dash_kpi_of(col, wcol, qset, rids, stat, unitkind, wkind) {
    const [vals, ws] = dash_kpi_kept(col, wcol, qset, rids, stat, unitkind);
    return dash_kpi_value(vals, ws, wkind, stat, !!wcol);
}
```

- `dash_kpi_kept` drops a row outside `qset` (a Set of row ids), a missing value, and a row whose weight is missing or zero; a date is read in its Stata values under `unitkind`.
- `dash_kpi_value(vals, ws, wkind, stat, weighted)` knows `count`, `dcount`, `sum`, `mean`, `min`, `max`, `range`, `sd`, `var`, `cv`, `semean`, `skewness`, `kurtosis`, `median`, `iqr` and `p<number>`; anything else gives NaN.  Over no rows `count`, `dcount` and `sum` are 0 and every other statistic is NaN.
- `dash_kpi_moments(vals, ws, kind)` returns `{n, tot, bigW, mean, s2, s3, s4}`; an `aweight` is scaled to sum to the row count, every other kind is used raw.
- Also in the script: `dash_pctl`, `dash_wpctl`, `dash_ci_t(level, df)` (the t a confidence band is drawn with), `dash_kpi_text(result, fmt, datekind, storage)` (a card's text in a Stata format), `dash_weight_norm`, `dash_bin_members`, `dash_data_for(use)` (the rows a set of filters keeps).

**The page functions' record** (`scripts/arch/jsvec.py`, baseline `scripts/arch/baseline/jsvec.json`):

- `check` replays every held vector and lists a function `in the script, not recorded`; it is the last step of `make arch-check-fast`, so the check fails from the moment a page function is added until the record is added to.
- `add` records the functions the baseline does not hold and leaves every held record as it is; it is refused while a held record does not replay.  It runs every frozen move entry under node (`--jobs`, default 6), then the hand-written calls of `scripts/arch/jsdrive.py::calls()`, and takes more hand-written inputs from `--extra <file>`.
- No frozen move entry draws a shape layer before 52-06 (A-33), so `dash_agg_shapes` gets its vectors from hand-written calls: entries `(key, [arguments])` in `jsdrive.calls()`, arguments as tagged values (`NAN`, `INF`, `UNDEF`, `obj()` there).  The functions such a call reaches are recorded with the arguments the script hands them.  An argument text over 6,000 characters or a result over 20,000 is not kept (`MAX_ARGS`, `MAX_RET`), so the frames are small.
- A baseline change is logged in `.archplan/BASELINE-CHANGES.md`.

**The precedent for a recounted aggregate layer** (`GlyphMapper.map_histogram`, `dash_render_glyphs.py`):

```
        if _DASH_RP + "_bin_rows" in hist_source.data:
            r._dash_bin_raw = source
        ...
        # Tag renderer so DashRenderer can wire filter-callback recomputation.
        r._dash_agg_source = hist_source
        r._dash_agg_config = self._hist_agg_config(
            yvar, axis_edges, edges, i0, i1, ymode, options, wtype, discrete,
            start, h, nb, _hgap, _hoff)
        # The rows these bars count; DashRenderer hands them to the recount
        # when they are a subset of the data.
        r._dash_agg_rows = self._agg_member_ids(source, view)
```

`DashRenderer.render` (`dash_render_renderer.py`) collects every such renderer by attribute, not by type:

```
            for _r in _fig.renderers:
                if not (hasattr(_r, "_dash_agg_source")
                        and hasattr(_r, "_dash_agg_config")):
                    continue
                _cfg = dict(_r._dash_agg_config)
                # WP-31 C11b: the conditional mark the stale cue reads.
                _ft = getattr(_r, "_dash_frozen", None)
                if isinstance(_ft, dict) and "cond" in _ft:
                    _cfg["mark"] = int(_ft["cond"])
                _rows = getattr(_r, "_dash_agg_rows", None)
                if _rows is not None and len(_rows) < _n_rows:
                    _cfg["member_ids"] = _rows
```

**The one filter callback** (`_dash_filter_callback(source)`, `dash_render_filters.py`): a page holds one `CustomJS` whose code is `_FILTER_JS` and whose arguments include `agg_sources` and `agg_configs_json`; every filter widget hangs it on its own event.  The script's per-layer loop:

```
for (let ai = 0; ai < agg_configs.length; ai++) {
    const ac  = agg_configs[ai];
    const src = agg_sources[ai];
    if (!src) continue;
    ...
    const _ac_data = dash_data_for(ac.use);
    let _keep = null;
    if (ac.member_ids) { ... }
    const _pick = (c) => (_keep === null || !c) ? c : _keep.map(i => c[i]);
    ...
    if (!ac.varname) {
        if (!(ac.xvar && ac.yvar)) continue;
```

then dispatches on `ac.type`: `histogram`, `kdensity`, `lfit`, `qfit`, `lowess`, `lfitci`/`qfitci`, `lpoly`, `lpolyci`, `mband`/`mspline`, `fpfit`/`fpfitci`, `contour`/`contourline`.  There is no branch for grouped shapes.  `_FILTER_JS` is assembled twice more at the end of `dash_render_filters.py` (a `.replace(...)` and a wrap in one `try { ... } catch`): the new functions must be in the final string.

**The brush script** (`_BRUSH_JS`, `dash_render_filters.py`) reads one member-rows column:

```
const _bins = src_data.@@DASH_RP@@_bin_rows;

if (_bins && typeof raw_source !== "undefined" && raw_source) {
    ...
    const want = new Set();
    for (const b of idx) for (const r of (_bins[b] || [])) want.add(r);
    const rid = raw_source.data[ROW_ID] || [];
    const pos = [];
    for (let i = 0; i < rid.length; i++) if (want.has(rid[i])) pos.push(i);
    raw_source.selected.indices = pos;
```

and is wired for any renderer carrying `_dash_bin_raw` (`DashRenderer._wire_brush_callbacks`, `dash_render_renderer.py`):

```
        _bin_layers: list = []
        for _f in self.figures.values():
            for _r in getattr(_f, "renderers", []) or []:
                _raw = getattr(_r, "_dash_bin_raw", None)
                if _raw is not None:
                    _bin_layers.append((_r.data_source, _raw))
        if not cfg and not _bf:
            # No card follows a brush: only bars over a link group's
            # source, whose selection the group's other graphs show.
            _bin_layers = [(b, raw) for b, raw in _bin_layers
                           if getattr(raw, "_dash_link_source", False)]
            if not _bin_layers:
                return 0
```

So today a selection on histogram bars writes `selected.indices` of the layer's own row source, and when that source is a link group's the group's other graphs show it (the shared source's selection is the link: `DashRenderer._linked_scatter_view`; under `brush(filter)` the views of `DashRenderer._brush_filter_views` follow).  A-10 leaves the exact object to trial T-6.

**The stale cue.**  `_DASH_STALE_SUFFIX = {"fit": " (unfiltered)", "bins": " (bins unfiltered)", "grid": " (grid unfiltered)"}` (`dash_render_core.py`).  `_DASH_STALE_STATUS_HTML` (`dash_render_renderer.py`) names the three suffixes in fixed text.  `_dash_stale_kind(ptype, options)` returns None for any type outside `_DASH_COMPUTED_ONLY_TYPES` (a generated table).  A layer's tag is made in `DashRenderer._make_figure_body` by `DashRenderer._frozen_layer_tag(ptype, options, source, view, varnames, kind=None)`; the conditional mark is the tag's `cond`, numbered by `self._n_cond_marks`, and in the page `stale = stale && _dash_unrefit[c.cond] === true`.

**The `table` option today lists data rows.**  `_dash_table_spec(graph_opts, limits=None)` and `_dash_data_table(fig, columns, spec, source=None, mask=None)` are in `dash_render_renderer.py`; `_dash_table_vars(graph)` in `dash_render_core.py`; `_dash_table_text_frame` in `dash_render_text.py`; `DashRenderer._dash_table_columns`, `_dash_table_copy` and `_dash_add_table_text` in `dash_render_renderer.py`.  `_dash_data_table` binds a `DataTable` to the source that holds the text columns (`_DASH_TABLE_PREFIX + <name>`), through one `IndexFilter` of the first `rows` positions, and is called from `DashRenderer._build_sources_and_figures`.  The limit `table_rows` is `(1_000, 100_000, "dash_max_table_rows")` in `_DASH_LIMITS` (`dash_render_core.py`).

**Other names.**  `_ROW_ID_COLUMN = _DASH_RP + "_row__"` (`dash_render_core.py`); `GlyphMapper._agg_member_ids(source, view)` (`dash_render_glyphs.py`) returns the row ids a view selects; `_NONSELECTION_ALPHA = 0.15` and `_DASH_FIGURE_TOOLS = ("pan,wheel_zoom,box_zoom,box_select,lasso_select,"...` (`dash_render_renderer.py`); `TapTool` appears in no renderer file; `_dash_warn_once(key, message, ...)` and `_dash_limits(build_options)` (`dash_render_core.py`); `_dash_hover_row(col, label, fmt="", kind="", storage="", ...)` (`dash_render_renderer.py`); the family skeleton to copy for a row table is `GlyphMapper._map_fit` with `_FIT_ROWS` (`dash_render_glyphs.py`).

Facts read, not measured: [S] A.1 (statistic list, gaps `bar_gap 0pct`, `bar_groupgap 67pct`, `bar_supgroupgap 200pct`, `bar_outergap 20pct`, missing and `cw` rules, at most three over()); [B] 0.3 (bars: point and rect hit-tests, no poly), 0.4 (a selection is row indices of the glyph's own source), 0.5 (long form, one renderer), 1 (label overrides and numeric positions), 2 (percent and negative stacks are computed by the caller; replace `source.data` to update in place).  [B] 15: the arguments a `TapTool` callback receives were not re-read; this section listens on `source.selected` instead ([B] 10).

### Tests that hold today's behaviour (rewritten when the behaviour changes, A-26)

- `test/test_served_resources.py::TestTheSavedPageIsUnchanged::test_digest` (`_SAVED_DIGEST`): the digest of a saved page with a lowess layer, a filter and a card; its callback code is part of the digest, so it is re-derived after SE-1, SE-4 and SE-5, each time after `make arch-check-fast` showed the models unchanged.
- `test/test_js_twins.py::TestTheRegistryIsComplete::test_the_counts`: the registry's totals, rewritten with the new row.
- `test/test_saved_stale_cue.py` and `test/test_recast_refit.py` name the suffix texts: any assertion there that the fourth suffix breaks is rewritten in SE-5.
- `test/function_test_map.py`: new Python functions added (A-34).
- Histogram, brush, link and table behaviour must not move: `test/test_kpi_brush.py`, `test/test_link_groups_brush.py`, `test/test_brushed_copies.py`, `test/test_data_table.py` run green unchanged, and the output record (`make arch-check-fast`) is identical.

## User stories

- **US-52-05.1** As a Stata user with existing code, I want a bar's height to be the number Stata's `graph bar` shows for the same statistic, groups and weights, so that the interactive graph can replace the static one.
- **US-52-05.2** As a Stata user with existing code, I want the groups labelled under the bars, with the outer group's labels on a second row, as Stata draws them, so that I can read the graph the same way.
- **US-52-05.3** As a dashboard builder, I want hovering over a bar to show its group, its value with the statistic's name and how many rows are behind it, so that I do not have to look the number up.
- **US-52-05.4** As a dashboard builder, I want the fold-out table to list what is drawn, one line per bar, so that readers can copy the numbers.
- **US-52-05.5** As a dashboard builder, I want a click on a bar to highlight that group's rows in the page's other linked graphs, and a selection made elsewhere to highlight the bars it touches, with nothing filtered out.
- **US-52-05.6** As a dashboard builder, I want the bars to follow the page's filters, in saved pages and notebooks, so that the graph always describes the rows shown.

## Business requirements

- **BR-52-05.1** For every statistic in Stata's `(stat)` list and every weight kind Stata allows, the value drawn for each group equals Stata's to its display precision, on the measured cases (M6, M7).
- **BR-52-05.2** Groups, their order, the effect of `sort()`, `descending`, `missing`, `nofill` and `cw`, and the places of shapes and labels match Stata's on the measured cases, within D89.
- **BR-52-05.3** Hovering over a shape shows each group label, the statistic with its name, and the row count (M11).
- **BR-52-05.4** `table` on an aggregated graph lists one row per drawn shape, never the data rows (M11); `rows(#)` and `open` work as today.
- **BR-52-05.5** A click or a box selection on shapes selects their rows in every graph linked to this one, and removes no row from any graph or card (M10).  A shape is highlighted when at least one of its rows is selected elsewhere, and the others are dimmed (P4-4).  The help can state exactly which gestures select bars.
- **BR-52-05.6** After a filter move a saved page shows, for each group, the statistic of the kept rows; a group with no kept row shows nothing in its place; the page says so only when the set or order of groups is no longer what a fresh graph would show (P4-3).
- **BR-52-05.7** withdrawn (A-25): the served page's recompute.
- **BR-52-05.8** No existing graph, filter, selection or table behaves differently (index R10; proof by the output record, A-33).
- **BR-52-05.9** withdrawn (A-27): the seconds allowance.
- **BR-52-05.10** The first draw and the draw after a filter move come from one rule, so they cannot disagree (A-32).
- **BR-52-05.11** The size this section adds to a page that draws no shape is measured and reported to the maintainer at hand-back (D-52-05.o).

## Technical requirements

All new Python is in the part `dash_render_graph.py` (A-28), which may use the standard library, numpy, pandas, bokeh and the engine and every name of an earlier part.  All new page JavaScript is in `dash_render_filters.py`.

- **TR-52-05.1 The rule: page function `dash_agg_shapes(frame, spec)`** (index interface; SE-1).  Inputs D-52-05.b; returns D-52-05.a's `{shapes, axis}`.  Steps, each its own page function, each reached by a hand-written call in the page functions' record:
  1. `dash_shapes_rows(frame, spec)`: the positions kept: inside `spec.rows`; a missing over value dropped unless `missing`; `cw` applied; per statistic, the value and weight pairs by `dash_kpi_kept`'s rule (a missing value, a missing or zero weight dropped).  Whether `collapse` also drops a negative weight is read from the fixture.
  2. `dash_shapes_groups(frame, spec, rows)`: per over level the ordered categories `{value, label}`, with `relabel` and `labels` applied (D-52-05.d).
  3. `dash_shape_stat(vals, ws, stat, wkind, level)` (D-52-05.m).
  4. `dash_shapes_table(frame, spec, groups, rows)`: one record per (group combination, statistic), with value, n, members; `percent` and `percentages` applied.
  5. `dash_shapes_sort(table, groups, spec)`: `sort()`/`descending`/`reverse`.
  6. `dash_shapes_place_bar(table, groups, spec)`: slots, positions, stack bases (D-52-05.e, D-52-05.f).  For `kind == "dot"` the same slots with `P_base = P_end = P_value` and `P_lo = P_hi = P_pos` (52-07 draws markers there).
  - `spec.keep` given: steps 2 and 5 and the slot part of 6 are still run on the kept rows, but only to compare: the returned slots, positions, labels and order are `keep`'s (D-52-05.h), and `axis.stale` is true when the fresh run would give other slots or another order.
  - Throws for an unknown statistic (`(<word>) invalid statistic`), more than three over levels, and kinds other than `bar` and `dot` (D-52-05.k).
  - **The Python caller** `_dash_agg_shapes(frame, spec) -> (shapes, axis)` (`dash_render_graph.py`, D-52-05.n).  `frame` is a mapping of column name to values (a dict of arrays or a pandas frame's columns).  It holds no rule.
  - `_dash_shapes_keep(shapes, axis, prefix) -> dict`: the `keep` object for the recount: `{"axis": axis, "slots": {<the columns P_key, P_slot, P_series, P_pos, P_lo, P_hi, P_g1, P_g2, P_g3, P_yvar, P_stat>}}`.
  - Size note (PD-52.12, A-12): in `_dash_shape_layer`, when the number of shapes exceeds the `bar_shapes` threshold of `_dash_limits(build_options, kind="warn")`, the note `dash: <n> shapes may be slow in the browser (over <cap>)` is appended to `axis["notes"]` and printed through `_dash_warn_once`.  (The words and the threshold's value are 52-04's and 52-06's; here the rule is tested with a threshold of 3.  To confirm at execution: the Python name 52-04 landed for the soft cap.)
- **TR-52-05.2 `_dash_cat_axis(fig, axis, look)`** (SE-2).  Sets, on the category dimension (`x` for `"v"`, `y` for `"h"`):
  - the range to `axis["range"]` (a `Range1d`; flipped for `"h"`, D-52-05.f), with no further padding;
  - the main axis's ticker to `FixedTicker(ticks=axis["levels"][0]["ticks"])` and `major_label_overrides` to `{tick: label}` (the route `xlabel(..., valuelabel)` uses; which of `FixedTicker` with overrides or `CustomJSTickFormatter` that code uses today is to confirm at execution in `dash_render_axes.py`, and the same one is used here);
  - for each further level, one more `LinearAxis` on the same side (`fig.add_layout(axis_model, "below")`, `"left"` for `"h"`) with its own `FixedTicker` and overrides, no axis line, no tick marks, `major_label_standoff` from `look` (from trial T-1: if a second axis row cannot be placed as Stata places it, T-1's route is used and named in the commit body);
  - grid lines off on the category dimension; tick marks per `look` (Stata: `bar_group horizontal_notick`, [S] A.1).
  - `look`: dict with `label_size`, `label_color`, `label_angle`, `ticks` (bool), `standoff`, per level; 52-06 fills it from the scheme; this section's default is the figure's existing axis look.
  - Returns the list of axis models (innermost first), stored on the renderer as `_dash_shape_axes`.
  - To confirm at execution: that the page's axis re-finish after a move (`dash_axis_finish`) leaves these fixed ticks alone (the category axis is not a planned axis, or its plan keeps them).
- **TR-52-05.3 `_dash_shape_layer(fig, source, spec, look, view=None, color_idx=0)`** (SE-3; the one call a family row makes).  It:
  1. builds `frame` from `source` and `view`: the columns the spec names plus `_ROW_ID_COLUMN`, and `spec["rows"]` from `GlyphMapper._agg_member_ids(source, view)`;
  2. calls `_dash_agg_shapes`;
  3. makes one `ColumnDataSource(shapes)` and one renderer: `fig.quad(left=P_lo, right=P_hi, bottom=P_base, top=P_end, ...)` for `"v"`, `fig.quad(left=P_base, right=P_end, bottom=P_lo, top=P_hi, ...)` for `"h"`; fill and line from `look["fill"][series]`, `look["line"][series]` (default: the scheme's colour for the index); `nonselection_fill_alpha`/`nonselection_line_alpha` = `_NONSELECTION_ALPHA`;
  4. calls `_dash_cat_axis`;
  5. adds the hover (TR-52-05.4), the tags of D-52-05.j, the tap tool (TR-52-05.6), the recount config (TR-52-05.7);
  6. returns the renderer.  The legend, bar labels and titles are the family row's (52-06).
- **TR-52-05.4 Hover** (SE-3).  `_dash_shape_hover(axis, spec) -> list[(label, field)]`: one row per used over level, outermost first, titled with the over variable's label (else its name): `("<title>", "@P_g<k>")`; then, when there are several series, `("variable", "@P_yvar")`; then `("@P_stat", "@P_text")`, the value as the page function wrote it, so the hover after a filter move is in the same format as at the build; last `("rows", "@P_n")`.  A `HoverTool(renderers=[r], tooltips=...)` is added, or the rows are handed to dash's own hover builder if the figure already has one (to confirm at execution: follow what `GlyphMapper.map_histogram` does for its tooltip).  The user's `hover()` option, when given, replaces the default as it does for twoway.
- **TR-52-05.5 Table** (SE-3).  `_dash_shape_table(shapes, axis, spec) -> (columns, rows)`: columns = one per used over level (titled as in the hover), `variable` when several series, `statistic` (`P_stat`), `value` (`P_text`), `rows` (`P_n`); one row per shape whose `P_value` is finite, in slot order then series order, cut to `_dash_table_spec(...)["rows"]`.  The renderer carries `_dash_shape_table`.  In `DashRenderer._build_sources_and_figures` (`dash_render_renderer.py`; run `impact` first and report the risk), where `_dash_data_table` is called for a graph, one branch: when a renderer of the figure carries `_dash_shape_table`, the table is built from the shape source's columns (`_dash_data_table(fig, columns, spec, source=<shape source>)`) instead of from the data rows' text columns.  After a filter move the table follows by itself, because it is bound to the shape source the recount rewrites; that its `IndexFilter` then still lists only the finite shapes is to confirm at execution (if it cannot, the table lists every slot and an emptied one shows a blank value).
- **TR-52-05.6 Click and box select** (SE-4; PD-52.10, A-10, P4-4).  Trial T-6's answer is read first and wins where it differs.
  - The layer sets `r._dash_bin_raw = source` (the layer's own row source) so `DashRenderer._wire_brush_callbacks` picks it up as it does histogram bars.
  - `_BRUSH_JS`: the line `const _bins = src_data.@@DASH_RP@@_bin_rows;` becomes `const _bins = src_data.@@DASH_RP@@_bin_rows || src_data.@@DASH_RP@@_members;`, and its first branch gains the echo test of D-52-05.g, applied only when the column read is `_members` (a histogram's bars behave as today).
  - New page function in a block of its own, `_DASH_SHAPE_PICKS_JS` (`dash_render_filters.py`): `function dash_shape_picks(members, rid, idx)` returns, ascending, the positions of the shapes whose member list holds the id of at least one selected row (`rid[i]` for `i` in `idx`); `[]` when `idx` is empty.  `_wire_brush_callbacks` joins the block to the brush script only when a wired bars' source holds the `_members` column, so a page without a shape layer keeps its brush script.
  - A `TapTool(renderers=[r])` is added to the figure by `_dash_shape_layer` (default `behavior="select"`; shift-click adds, as Bokeh does).  `box_select` is already among `_DASH_FIGURE_TOOLS`; `lasso_select` does nothing on quads ([B] 0.3) and is left in place.
  - Reverse direction (P4-4): `_dash_shape_select_callback(shapes, raw) -> CustomJS` attached to the row source's selection (`raw.selected.js_on_change("indices", ...)`) with args `shapes`, `raw`, `ROW_ID`, `MEMBERS`; its code is `_DASH_SHAPE_PICKS_JS` plus a body that sets `shapes.selected.indices = dash_shape_picks(shapes.data[MEMBERS], raw.data[ROW_ID], raw.selected.indices)` only when that differs from the current list, wrapped by `_dash_js_guarded` (`dash_render_engine.py`) as the other callbacks are.
  - Under `brush(filter)` (WP-31 H2l) a shape selection behaves as a histogram bar selection does today; no new rule.
- **TR-52-05.7 Saved-page recount** (SE-5; A-32, P4-3).
  - `_dash_shape_config(spec, shapes, axis) -> dict`: `r._dash_agg_config = {"type": "shapes", "spec": <the build's spec>, "keep": _dash_shapes_keep(shapes, axis, prefix), "cols": [<the frame's column names>]}`; `r._dash_agg_source` = the shape source; `r._dash_agg_rows` = the member ids of the layer (`GlyphMapper._agg_member_ids`).  `DashRenderer.render` adds `use`, `member_ids` and `mark` as it does for every aggregate layer.
  - One branch in the per-layer loop of `_FILTER_JS`, placed directly after `_pick` is defined and before the `varname` test: `if (ac.type === 'shapes') { ...; continue; }`.  It builds `frame` from `_pick(_ac_data[c])` for each `c` of `ac.cols`, calls `dash_agg_shapes(frame, Object.assign({}, ac.spec, {keep: ac.keep, rows: null}))`, assigns the returned `shapes` to `src.data` whole, and sets `_dash_unrefit[ac.mark] = axis.stale` when the config has a mark.  This is the same function the build ran: there is no second copy to keep in step.
  - The cue: `_DASH_STALE_SUFFIX` gains `"groups": " (groups unfiltered)"`; `_DASH_STALE_STATUS_HTML`'s fixed text names the fourth suffix (and, since the served application is refused, whether its closing words "dash serve does" stay is R-5 in Notes).  The frozen tag for a shape layer is made in `DashRenderer._make_figure_body` by one branch beside the one that numbers a conditional mark today: a layer one of whose renderers carries `_dash_shape_spec` gets `_frozen_layer_tag(<key>, options, source, view, <the spec's variables>, kind="groups")` with `cond` taken from `self._n_cond_marks` (run `impact` on `_make_figure_body` and `_frozen_layer_tag` first; report the risk).  `_dash_stale_kind` is left returning None for the new keys (they are not in `_DASH_COMPUTED_ONLY_TYPES`); the cue comes from the tag alone.
- **TR-52-05.8** withdrawn (A-25): the served recompute `_dash_shapes_update`.  See "Deferred until the served application returns".
- **TR-52-05.9 Maps, registry and record (A-34).**
  - `test/function_test_map.py`: every new Python function: `_dash_agg_shapes`, `_dash_shapes_keep`, `_dash_cat_axis`, `_dash_shape_hover`, `_dash_shape_table`, `_dash_shape_layer`, `_dash_shape_select_callback`, `_dash_shape_config`.
  - `test/js_twins.py`: the engine pair of D-52-05.n.
  - `scripts/arch/jsdrive.py::calls()`: hand-written calls of `dash_agg_shapes` (SE-1) and `dash_shape_picks` (SE-4); then `/opt/homebrew/bin/python3.14 -m scripts.arch.jsvec add`; a row in `.archplan/BASELINE-CHANGES.md` for each addition.  The calls cover at least: one over level with `mean`; two over levels with two y variables and `stack`; `percent` with no y variable; an `aweight` with `median`; `kind: "dot"`; a `keep` with an emptied group; a `keep` whose `sort()` order changed.
  - No new ado program and no new shipped file (`dash_render_graph.py` exists from 52-03, which also gave it its line in `dash.pkg`, A-28).  New test files: `test/test_graph_shapes.py`, `test/test_graph_shapes_chrome.py`, `test/graph_shapes_helpers.py`.
- **TR-52-05.10 Page size (D-52-05.o).**  Measured twice, at the base of the section and at its last commit, and reported at hand-back; no test holds a size.
  - `/opt/homebrew/bin/python3.14 scripts/arch/metrics.py --out <scratch>/metrics-<base|after>.json` (static, nothing is run): the keys `javascript_lines` and `javascript_functions`.
  - The bytes of one saved page that draws no shape: the frozen entry `corpus/everything at once`, which `scripts/arch/metrics.py --guards` (the target `make arch-metrics`) reports as `saved_page_bytes`.  `--guards` also builds one served app in the process; whether that may run while the served application is suspended is R-3.  Until it is ruled, the bytes are taken by a scratch script that renders the same entry's saved page as `guard_metrics` does and prints `len(page.encode("utf-8"))`, written to `<scratch>`, not committed.
  - The bytes of the shape probe page with 10 and with 5,000 shapes (members included), for the record of what a shape layer itself costs.
  - The hand-back states: lines and functions added, bytes added to the frozen page (absolute and percent), bytes of the two probe pages.

## Boundaries

- Not here: the grammar, the options, bar looks, bar labels, legends, titles, scheme entries, the `gbar`/`ghbar` rows of `_SHAPE_ROWS` (52-06); the `gdot` row and dot looks (52-07); help text (52-08); `dash.ado`, `dash_parse.mata`, `_dash_graph.ado`, `dash_graph.mata` (52-04, 52-06); `tables/` (no table row is added here).
- Parts other than `dash_render_graph.py` change only at the places D-52-05.j lists.  No change to `map_histogram`, `map_bar`, `map_dot`, `DashRenderer._kpi_statistic`, `dash_kpi_value`, `dash_kpi_of`, `dash_kpi_moments`, `_dash_table_text_frame` or any twoway mapper.
- Nothing for the served application: no edit of `dash_render_serve.py`, no `test_<x>_served.py`, no run with the served switch on (A-25, U-1).
- No Python copy of any rule of TR-52-05.1 (A-32).
- No `FactorRange`, `vbar_stack`, `dodge` (PD-52.8, PD-52.9) unless trial T-1 amended the index.
- Nothing named `_t_shape` in a shipped file.  Lower case only; no web server; Chrome only through `test/range_probe.py`'s launcher (R14).
- No test of source text, of a size, of help or CHANGELOG wording, or of a count of tests (A-26, U-2).
- PRD section 7: no overlay of a shape layer with other plots; no change to an existing limit.

## Stata truth

- **Extract script** `scripts/extract_gbar_stats_truth.do` (new, committed; run through `scripts/stata_slot.sh <scratch> scripts/extract_gbar_stats_truth.do`; `global dash_nobrowser 1`; no persistent setting changed).  On `sysuse auto` and `sysuse nlsw88` it runs `collapse (<stat>) v = <var> [<weight>], by(<groups>)` and writes `test/fixtures/gbar_stats_truth.json` (`git add -f`), keys:
  - `_meta` (`stata_version`, `born_date`, `dash_commit`, `extracted`, `source`);
  - `stats`: one row per (dataset, variable, statistic, weight kind in none/aweight/fweight/pweight, by-variables): `{"data", "var", "stat", "wkind", "wvar", "by": [...], "groups": [{"key": [...], "value", "n"}]}`, for every statistic of D-52-05.m's table (percentiles: p1, p5, p25, p50, p75, p95, p99), with at least one row holding a zero weight and one holding a missing weight;
  - `percent`: `graph bar (percent)`, `(count)`, `(percent) var`, with one and two `over()`, values read from the graph (`serset` of the drawn graph or `blabel(bar)` text in the exported SVG, whichever trial T-4 used; to confirm);
  - `order`: for `sort(var)`, `sort(1)`, `sort((median) var)`, `descending`, `missing`, `nofill`, `allcategories`, `cw`: the category labels in drawn order, read from the exported SVG's axis text;
  - `meanci`: lower and upper ends for three groups at levels 90 and 95;
  - `filtered` (new, for the Chrome recount test): for `mean`, `median`, `count`, `percent`, `sum` of `price` over `rep78` on auto and a stacked `percentages` case, the same statistics under `if foreign == 0` and under `if foreign == 0 & price <= 6000` (a subset that empties at least one `rep78` group), with the drawn order of a fresh `graph bar ..., over(rep78, sort(1))` on each subset.
- **Geometry**: read from `test/fixtures/graph_family_geometry_truth.json` (52-01, trial T-4).  This section adds no geometry probe; if a key D-52-05.f needs is missing (`stack_negative`, `nofill`, three-level gaps, hbar order), it is added to `scripts/extract_graph_family_truth.do` and the fixture re-extracted in 52-05-04, named in the commit body.
- **Truth block** `S05` in `test/test_wp52_truth.cscript` (R1): the cases below.

## TDD test stubs

First, the regression tests that fail at the base (52-05-01, then one per later item).  File `test/test_graph_shapes.py` unless stated.  Every test builds shapes or a graph and holds it to Stata's measured answers; helpers live in `test/graph_shapes_helpers.py`.

SE-1 (through the Python caller `_dash_agg_shapes`, which runs the page function in the engine):
- Test: `::TestStats::test_every_fixture_row` -- loops `gbar_stats_truth.json["stats"]`; the value and `n` of every group equal Stata's to 1e-9 relative (red: AttributeError on `_dash_agg_shapes`).  Rows of statistics awaiting R-1 are in the loop; they stay red until R-1 is ruled and are named in the saved failure text.
- Test: `::TestStats::test_unknown_statistic_is_refused` -- `(foo)` raises `DashJsError` whose text holds `(foo) invalid statistic`.
- Test: `::TestGroups::test_order_rows` -- loops the fixture's `order` rows: categories in Stata's drawn order for sort, descending, missing, nofill, allcategories, cw.
- Test: `::TestShapes::test_members` -- for the fixture's first row of each dataset: `P_members` hold whole row ids from `_ROW_ID_COLUMN`, and their union is the kept rows of the statistic (Stata's `n` per group equals the list's length).
- Test: `::TestShapes::test_percent_and_percentages` -- fixture `percent` rows; `percentages` sums to 100 per group.
- Test: `::TestShapes::test_stack_bases` -- the geometry fixture's stack case: positive up, negative down; each segment's base is the previous end.
- Test: `::TestShapes::test_positions_from_geometry` -- loops the geometry fixture's bar cases: `P_pos`, `P_lo`, `P_hi`, tick places and `axis["range"]` in bar-width units within 1e-6.
- Test: `::TestShapes::test_keep_holds_slots` -- loops the fixture's `filtered` rows: with `keep`, the values equal Stata's on the subset, an emptied group keeps its slot with NaN value and `n` 0, and `axis["stale"]` is true exactly where Stata's fresh graph on the subset has another set or order of categories.
- Test: `::TestShapes::test_meanci_ends` -- fixture `meanci` rows: `P_ci_lo`, `P_ci_hi` at levels 90 and 95.
- Test: `::TestShapes::test_size_note` -- a layer of 4 shapes built with a threshold of 3 prints exactly `dash: 4 shapes may be slow in the browser (over 3)` (written in 52-05-06 with the layer; the words follow 52-04).

SE-2:
- Test: `::TestCatAxis::test_ticks_and_labels` -- vertical, one level, built from a geometry fixture case: tick places and label texts equal Stata's.
- Test: `::TestCatAxis::test_outer_rows` -- two and three levels: one further axis model per level on the same side, no axis line, no ticks, labels equal Stata's outer labels.
- Test: `::TestCatAxis::test_horizontal_first_on_top` -- `"h"`: the y range is flipped, first category has the smallest position.

SE-3:
- Test: `::TestHover::test_default_rows` -- a layer built for one level, two levels, several series: the hover rows of TR-52-05.4, and the source's `P_text` equals the fixture's value in the variable's format.
- Test: `::TestTable::test_one_row_per_shape` -- a page built from the probe type with `table`: the table's rows equal the finite shapes with Stata's values, columns as TR-52-05.5, cut at `rows(2)`.
- `test/test_data_table.py` runs unchanged (twoway tables still list data rows).

SE-4 (`test/test_graph_shapes_chrome.py`, `pytestmark = pytest.mark.release`, launcher from `test/range_probe.py`, pages opened from disk):
- Test: `::TestClick::test_click_selects_member_rows` -- a page of two linked graphs (probe bars of mean `price` over `rep78`; scatter `price mpg`): a click at the centre of bar 2 selects exactly its member rows in the scatter; a box over bars 1 and 2 selects exactly their rows; clearing restores all; no console error.
- Test: `::TestClick::test_rows_highlight_their_bars` -- selecting three scatter points that lie in one `rep78` group selects exactly that bar, and exactly those three rows stay selected (the echo rule); points in two groups select both bars; a lasso over the bars selects no bar.

SE-5 (`test/test_graph_shapes_chrome.py`):
- Test: `::TestRecount::test_values_follow_the_filter` -- a page with the probe bars, a histogram and a filter on `foreign` plus a slider on `price`: after each move of the fixture's `filtered` rows the shape source's values equal Stata's for the kept rows (1e-9), for mean, median, count, percent, sum and the stacked percentages case; the category ticks and labels are the build's; the histogram on the same page still recounts.
- Test: `::TestRecount::test_groups_mark` -- a move that empties a group draws nothing in its place and the legend gains ` (groups unfiltered)`; a move that empties nothing and keeps the order leaves the legend as built; moving the filter back removes the suffix.

Record and registry (no new test file; the existing checks run on the new rows):
- `test/test_js_twins.py::test_the_python_copy_gives_the_recorded_result` gains the `dash_agg_shapes` cases from the record by itself (how `"values"`).
- `make arch-check-fast` replays the new vectors of `dash_agg_shapes`, its helpers and `dash_shape_picks`.

cscript cases, block `S05 SE-1: shape engine against Stata` in `test/test_wp52_truth.cscript`:
- Q5205-1: `python:` calls the renderer's `_dash_agg_shapes` on auto for `(mean) price, over(foreign)`; values equal `collapse`'s in the same session to 1e-9.
- Q5205-2: the same for `(median) price (p90) mpg [aw=weight], over(rep78) over(foreign)`.
- Q5205-3: `(count)` and `(percent)` with `over(rep78), missing`: values and category count equal Stata's (`tabulate rep78, missing` for the counts).
- Q5205-4: `sort((mean) price) descending`: category order equals `collapse` then `gsort`.
(These add no page build.  How a `python:` block in a cscript reaches the loaded renderer's names is to confirm at execution from an existing truth script that calls a renderer function.)

Tests removed from the plan of 24nov2026: see "Notes", "Removed on 03dec2026".

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| statistics, groups, order, members, positions, keep, meanci | pytest `test/test_graph_shapes.py::TestStats/TestGroups/TestShapes` (the page function through the engine) | `gbar_stats_truth.json`, `graph_family_geometry_truth.json` | make test |
| category axis, hover rows | pytest `::TestCatAxis`, `::TestHover` (figures built in the test, no page) | geometry fixture, `gbar_stats_truth.json` | make test |
| table rows, size note (one probe page) | pytest `::TestTable`, `::TestShapes::test_size_note` | hand-built spec, `gbar_stats_truth.json` | make test |
| click, reverse highlight, recount, the groups mark in a browser | pytest `test/test_graph_shapes_chrome.py` | pages built in the test; `gbar_stats_truth.json["filtered"]` | release |
| the page functions on their recorded inputs; the Python caller on the same inputs | `make arch-check-fast`; `test/test_js_twins.py` | `scripts/arch/baseline/jsvec.json` | every commit; make test |
| today's commands unchanged | `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` | the output record | every commit (A-33) |
| every existing Chrome test, the saved-page digest | the release-marked `test/test_*_chrome.py` and `test/test_*_browser.py` files that are not `_served`; `test/test_served_resources.py` | -- | release / make test, after SE-1, SE-4, SE-5 (R3) |
| rule against the session's Stata | cscript `test_wp52_truth.cscript` S05 (Q5205-1..4) | -- | cert |

A test that proves slow in the everyday run moves to the batch or release tier (A-27, M16); no seconds are budgeted here.

Acceptance criteria:
- **AC-52-05.1** Every row of `gbar_stats_truth.json` is reproduced (values 1e-9 relative, counts exact, orders exact), bar the rows R-1 leaves open, which are listed at hand-back.
- **AC-52-05.2** Positions and ticks equal the geometry fixture's in bar-width units (1e-6) for one, two and three over levels, several series, stack, and horizontal.
- **AC-52-05.3** The hover rows and the table columns are those of TR-52-05.4 and TR-52-05.5, with Stata's values.
- **AC-52-05.4** In Chrome: click and box select on bars select exactly the member rows; a row selection elsewhere selects exactly the bars holding one of them and stays as made; a lasso selects no bar; no console error.
- **AC-52-05.5** In Chrome: after a filter move every shape's value equals Stata's for the kept rows; categories keep their places; the mark appears only when a group emptied or the order would differ.
- **AC-52-05.6** withdrawn (A-25): the served update.
- **AC-52-05.7** `make arch-check-fast` is identical after each commit, apart from the page functions the record gained (logged in `.archplan/BASELINE-CHANGES.md`); the histogram, brush, link and table tests named under Evidence pass unchanged; only `_SAVED_DIGEST`, the registry's totals and any assertion the fourth suffix breaks are rewritten.
- **AC-52-05.8** withdrawn (A-27): the allowance test.
- **AC-52-05.9** `dash_agg_shapes` is in the page functions' record with vectors and in `test/js_twins.py` as an engine pair; no Python function holds a copy of its rule.
- **AC-52-05.10** The hand-back states the page-size figures of TR-52-05.10.

## Tasks

**Commit boundary.**  SE-1: 52-05-01..03 (commit in 03).  SE-2: 52-05-04..05 (commit in 05).  SE-3: 52-05-06..07 (commit in 07).  SE-4: 52-05-08..09 (commit in 09).  SE-5: 52-05-10..11 (commit in 11).  52-05-12 hands back.  `<scratch>` is the session's scratch folder; `$WT` = `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/wp52-s05`.  `<chrome files>` is the output of `ls test/test_*_chrome.py test/test_*_browser.py | grep -v _served`, on one line.  Before the first Chrome run and the first `jsvec add`, tell the maintainer the job's size (number of files; that `add` replays every frozen move entry under node) and run one heavy job at a time.

```xml
<task type="auto" id="52-05-01">
  <name>Extract collapse truth and write SE-1 tests</name>
  <files>scripts/extract_gbar_stats_truth.do, test/fixtures/gbar_stats_truth.json, test/test_graph_shapes.py</files>
  <action><![CDATA[In $WT run `git pull --ff-only . wp52`. Read .ultraplan/research/trial-run-52.md (T-1, T-4, T-6); if T-1 replaced PD-52.8 stop and report. Record the page-size base of TR-52-05.10 (metrics.py --out <scratch>/metrics-base.json; the frozen page's bytes) before any edit. Create scripts/extract_gbar_stats_truth.do exactly as "Stata truth" describes (sets `global dash_nobrowser 1`, changes no persistent setting, writes _meta with stata_version, born_date, dash_commit, extracted, source; keys stats, percent, order, meanci, filtered) and run it with `scripts/stata_slot.sh <scratch> scripts/extract_gbar_stats_truth.do`; `git add -f test/fixtures/gbar_stats_truth.json`. Create test/graph_shapes_helpers.py (the fixture readers, a frame builder for auto and nlsw88 with _ROW_ID_COLUMN, the `shape_probe` fixture of D-52-05.l) and test/test_graph_shapes.py with the SE-1 tests of "TDD test stubs" (classes TestStats, TestGroups, TestShapes, without test_size_note); the tests call `dash_render._dash_agg_shapes`. Run the file against the unmodified tree, save the output to <scratch>/52-05-01-failure.txt. Do not commit.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_graph_shapes.py -q -n0 2>&1 | tail -3
Expected: every SE-1 test fails or errors with AttributeError naming _dash_agg_shapes (no test passes, none is skipped).
/opt/homebrew/bin/python3.14 -c "import json;d=json.load(open('test/fixtures/gbar_stats_truth.json'));print(sorted(d))"
Expected: ['_meta', 'filtered', 'meanci', 'order', 'percent', 'stats']]]></verify>
  <done>The collapse truth fixture was extracted, the page-size base was recorded and the SE-1 tests were red at the base with the failure text saved.</done>
</task>

<task type="auto" id="52-05-02">
  <name>Write the statistics and grouping page functions</name>
  <files>dash_render_filters.py, dash_render_graph.py, test/function_test_map.py</files>
  <action><![CDATA[Confirm R-1 (Notes) is ruled; if not, ask and write only the statistics D-52-05.m's table marks "yes", meanci and percent. In dash_render_filters.py, inside the _FILTER_JS literal directly before `function dash_hist_bin_rows(`, add the page functions dash_shape_stat(vals, ws, stat, wkind, level), dash_shapes_rows(frame, spec), dash_shapes_groups(frame, spec, rows), dash_shapes_table(frame, spec, groups, rows) and dash_shapes_sort(table, groups, spec) per TR-52-05.1 steps 1-5 and D-52-05.d, D-52-05.e, D-52-05.m: values through dash_kpi_kept's rule and dash_kpi_value, moments through dash_kpi_moments, the meanci ends through dash_ci_t; do not edit dash_kpi_value, dash_kpi_of or dash_kpi_moments. Add a first dash_agg_shapes(frame, spec) that runs steps 1-5 and returns the table's value, n and members per shape (positions follow in 52-05-03). In dash_render_graph.py add _dash_agg_shapes(frame, spec) per D-52-05.n: the engine call only. Check the final _FILTER_JS string holds the new functions (it is rebuilt twice at the end of the file). Add _dash_agg_shapes to test/function_test_map.py.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_graph_shapes.py -q -n0 -k "TestStats or TestGroups" 2>&1 | tail -1
Expected: all selected tests pass, 0 skipped (rows R-1 leaves open are the only failures allowed, each named in the report).
/opt/homebrew/bin/python3.14 -m pytest test/test_graph_shapes.py -q -n0 -k "TestStats or TestGroups" 2>&1 | tail -1
Expected: the same count passed.]]></verify>
  <done>Every statistic, group and order row of the collapse truth was reproduced by the page functions, run through the engine, on Bokeh 3.8 and 3.9.</done>
</task>

<task type="auto" id="52-05-03">
  <name>Place the shapes, record them, commit SE-1</name>
  <files>dash_render_filters.py, test/js_twins.py, scripts/arch/jsdrive.py</files>
  <action><![CDATA[Add the page function dash_shapes_place_bar(table, groups, spec) per D-52-05.e and D-52-05.f (geometry from the spec; defaults 0/67/200/20) and finish dash_agg_shapes(frame, spec) per TR-52-05.1: the columns of D-52-05.a in order, P_text through dash_kpi_text, keep and stale, the refusals of D-52-05.k. Add _dash_shapes_keep(shapes, axis, prefix) to dash_render_graph.py and to test/function_test_map.py. Register the engine pair of D-52-05.n in test/js_twins.py and rewrite the totals in test/test_js_twins.py::TestTheRegistryIsComplete::test_the_counts. Add the hand-written calls of TR-52-05.9 to scripts/arch/jsdrive.py::calls() (small frames: under 6,000 characters of arguments each) and run `/opt/homebrew/bin/python3.14 -m scripts.arch.jsvec add`; add a row to .archplan/BASELINE-CHANGES.md naming the functions the record gained. Re-derive _SAVED_DIGEST in test/test_served_resources.py after `make arch-check-fast` showed the models identical (one comment line: "re-derived at WP-52 SE-1: the filter callback's code gains the shape functions"). Run every Chrome test: `/opt/homebrew/bin/python3.14 -m pytest <chrome files> -q -n0 -m release`. Time one build of a 5,000-shape layer from <scratch> and note it for the hand-back. Append block `* ==== S05 SE-1: shape engine against Stata ====` with cases Q5205-1..4 above the marker in test/test_wp52_truth.cscript (BRIEF's block form) and run it with a two-line driver through `WP52_ONLY=S05 scripts/stata_slot.sh <scratch> <scratch>/run_wp52.do`. Add the CHANGELOG line under `### New in WP-52`: "One rule computes Stata's graph bar statistics per group and places one shape per value (WP-52, SE-1)". Run `node .gitnexus/run.cjs detect-changes --scope all --repo .`. Commit `Compute grouped statistics and place one shape per value (WP-52 SE-1)` with body lines: the saved failure text; `Regression: test/test_graph_shapes.py::TestStats::test_every_fixture_row -- failed at <base sha> with <text>`; `Fixture: test/fixtures/gbar_stats_truth.json (scripts/extract_gbar_stats_truth.do)`; one line per statistic or weight kind that took a branch of its own. Grep the message for the two banned vendor words (BRIEF) before and after.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_graph_shapes.py test/test_js_twins.py test/test_function_test_map.py test/test_served_resources.py -q -n0 2>&1 | tail -1
Expected: 0 failed, 0 skipped (TestCatAxis, TestHover, TestTable are not written yet).
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14 2>&1 | tail -1
Expected: jsvec: identical (exit status 0).
The Chrome command above: Expected: 0 failed, 0 skipped.
grep -c "Q5205-[1-4] ok" <scratch>/run_wp52.log
Expected: 4
git log -1 --format=%s
Expected: Compute grouped statistics and place one shape per value (WP-52 SE-1)]]></verify>
  <done>dash_agg_shapes returned Stata's values, orders and places for every measured case from the build, joined the page functions' record and the registry, and SE-1 was committed.</done>
</task>

<task type="auto" id="52-05-04">
  <name>Write the category axis tests</name>
  <files>test/test_graph_shapes.py</files>
  <action><![CDATA[Re-read trial T-1's answer in .ultraplan/research/trial-run-52.md: the route for outer label rows and for the reversed horizontal axis. If the geometry fixture lacks a key D-52-05.f needs (stack_negative, nofill, three-level gaps, hbar order), add its probe to scripts/extract_graph_family_truth.do, re-extract through scripts/stata_slot.sh and note it for the commit body. Add class TestCatAxis (three tests of "TDD test stubs") building a bokeh figure in the test. Run it, save the output to <scratch>/52-05-04-failure.txt. Do not commit.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_graph_shapes.py -q -n0 -k TestCatAxis 2>&1 | tail -1
Expected: 3 failed (AttributeError: _dash_cat_axis).]]></verify>
  <done>The category axis tests were red at the base with the failure text saved.</done>
</task>

<task type="auto" id="52-05-05">
  <name>Draw the category axis and commit SE-2</name>
  <files>dash_render_graph.py, test/function_test_map.py, CHANGELOG.md</files>
  <action><![CDATA[Add _dash_cat_axis(fig, axis, look) per TR-52-05.2: Range1d on the category dimension (flipped for "h"), FixedTicker and label overrides on the main axis, one further LinearAxis per outer level on the same side with no line and no ticks, category grid off; return the axis models innermost first. Use trial T-1's route where it differs and say so in the commit body. Map entry; CHANGELOG line "Group labels are drawn at computed places on a numeric axis, with one further row per outer group (WP-52, SE-2)". detect-changes; commit `Draw group labels at computed places with a row per outer group (WP-52 SE-2)`.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_graph_shapes.py -q -n0 -k TestCatAxis 2>&1 | tail -1
Expected: 3 passed
/opt/homebrew/bin/python3.14 -m pytest test/test_graph_shapes.py -q -n0 -k TestCatAxis 2>&1 | tail -1
Expected: 3 passed
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14 2>&1 | tail -1
Expected: jsvec: identical (exit status 0).]]></verify>
  <done>The category axis was drawn from the axis description, vertical and horizontal, and SE-2 was committed.</done>
</task>

<task type="auto" id="52-05-06">
  <name>Write hover and table tests</name>
  <files>test/test_graph_shapes.py, test/graph_shapes_helpers.py</files>
  <action><![CDATA[Add TestHover::test_default_rows, TestTable::test_one_row_per_shape and TestShapes::test_size_note. The table test builds one saved page through the `shape_probe` fixture: a hand-built spec with one plot of type `_t_shape` on auto (mean of price over foreign and rep78) and graph option table = "rows(2)"; the probe mapper calls _dash_shape_layer; the expected values are the fixture's. Run, save to <scratch>/52-05-06-failure.txt. Do not commit.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_graph_shapes.py -q -n0 -k "TestHover or TestTable or size_note" 2>&1 | tail -1
Expected: 3 failed (AttributeError: _dash_shape_hover / _dash_shape_layer).]]></verify>
  <done>The hover, table and size-note tests were red at the base with the failure text saved.</done>
</task>

<task type="auto" id="52-05-07">
  <name>Draw the layer, hover and table; commit SE-3</name>
  <files>dash_render_graph.py, dash_render_renderer.py, CHANGELOG.md</files>
  <action><![CDATA[Add _dash_shape_hover(axis, spec), _dash_shape_table(shapes, axis, spec) and _dash_shape_layer(fig, source, spec, look, view=None, color_idx=0) per TR-52-05.3..5 and the size note of TR-52-05.1 (one quad renderer, nonselection alphas, tags _dash_shape_table, _dash_shape_axes, _dash_shape_spec; no click or recount tags yet). In dash_render_renderer.py run `node .gitnexus/run.cjs impact "_build_sources_and_figures" --direction upstream --repo .` (and the same for _dash_data_table), report the risk, then add the one branch of TR-52-05.5 where _dash_data_table is called for a graph: a renderer carrying _dash_shape_table supplies the table from the shape source. Map entries; CHANGELOG line "Hover on a shape shows its groups, its statistic by name and its row count; table lists one row per shape (WP-52, SE-3)". Run test/test_data_table.py unchanged. detect-changes; commit `Show group, statistic and row count on hover and list shapes in the table (WP-52 SE-3)`.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_graph_shapes.py test/test_data_table.py -q -n0 2>&1 | tail -1
Expected: 0 failed, 0 skipped.
/opt/homebrew/bin/python3.14 -m pytest test/test_graph_shapes.py -q -n0 2>&1 | tail -1
Expected: 0 failed, 0 skipped.
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14 2>&1 | tail -1
Expected: jsvec: identical (exit status 0).]]></verify>
  <done>A shape layer was drawn with the default hover and a table of one row per shape, twoway tables unchanged, and SE-3 was committed.</done>
</task>

<task type="auto" id="52-05-08">
  <name>Write click and selection tests</name>
  <files>test/test_graph_shapes_chrome.py, test/graph_shapes_helpers.py</files>
  <action><![CDATA[Create test/test_graph_shapes_chrome.py (module pytestmark release, launcher from test/range_probe.py as test/test_default_axes_chrome.py uses it, pages opened from disk; shared page builders go in test/graph_shapes_helpers.py) with TestClick: a page of two linked graphs (probe bars of mean price over rep78; scatter price mpg; linked through build_options link), and the two tests of "TDD test stubs" (click and box select; rows highlight their bars, with the three-points-in-one-bar case and the lasso). Run the file, save to <scratch>/52-05-08-failure.txt. Do not commit.]]></action>
  <verify><![CDATA[/opt/homebrew/bin/python3.14 -m pytest test/test_graph_shapes_chrome.py -q -n0 -m release -k TestClick 2>&1 | tail -1
Expected: 2 failed (no TapTool, no selection change).]]></verify>
  <done>The click and selection tests were red at the base with the failure text saved.</done>
</task>

<task type="auto" id="52-05-09">
  <name>Wire click and highlight; commit SE-4</name>
  <files>dash_render_graph.py, dash_render_filters.py, dash_render_renderer.py</files>
  <action><![CDATA[In dash_render_filters.py add the block _DASH_SHAPE_PICKS_JS (function dash_shape_picks(members, rid, idx), TR-52-05.6) and change _BRUSH_JS: `const _bins = src_data.@@DASH_RP@@_bin_rows;` falls back to `src_data.@@DASH_RP@@_members`, and the first branch returns without writing when the column read is _members and the selected list equals dash_shape_picks(_bins, raw_source.data[ROW_ID], raw_source.selected.indices) (D-52-05.g). In dash_render_renderer.py run impact on _wire_brush_callbacks, report the risk, then join _DASH_SHAPE_PICKS_JS to the brush script only when a wired bars' source holds the _members column. In dash_render_graph.py add _dash_shape_select_callback(shapes, raw) and make _dash_shape_layer set r._dash_bin_raw = source, add TapTool(renderers=[r]) and attach the reverse callback to source.selected. Add dash_shape_picks calls to scripts/arch/jsdrive.py::calls(), run `/opt/homebrew/bin/python3.14 -m scripts.arch.jsvec add`, log it in .archplan/BASELINE-CHANGES.md. Re-derive _SAVED_DIGEST if it moved (its page has a brush card), after arch-check-fast showed the models identical. Run every Chrome test: `/opt/homebrew/bin/python3.14 -m pytest <chrome files> -q -n0 -m release`. Run test_kpi_brush.py, test_link_groups_brush.py, test_brushed_copies.py unchanged. Map entry; CHANGELOG line "A click or a box over shapes selects their rows in linked graphs, and rows selected elsewhere highlight their shapes (WP-52, SE-4)". detect-changes; commit `Select a shape's rows on click and highlight shapes from linked selections (WP-52 SE-4)`.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_graph_shapes.py test/test_kpi_brush.py test/test_link_groups_brush.py test/test_brushed_copies.py test/test_served_resources.py test/test_js_twins.py -q -n0 2>&1 | tail -1
Expected: 0 failed, 0 skipped.
The Chrome command above: Expected: 0 failed, 0 skipped (TestRecount is not written yet).
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14 2>&1 | tail -1
Expected: jsvec: identical (exit status 0).]]></verify>
  <done>Click, box select and reverse highlighting worked in Chrome with the echo rule, every Chrome test passed, and SE-4 was committed.</done>
</task>

<task type="auto" id="52-05-10">
  <name>Write the filter recount tests</name>
  <files>test/test_graph_shapes_chrome.py, test/graph_shapes_helpers.py</files>
  <action><![CDATA[Add TestRecount to test/test_graph_shapes_chrome.py with the two tests of "TDD test stubs": a page with the probe bars, a histogram and one filter on foreign plus a slider on price; the moves and the expected values, emptied groups and orders come from gbar_stats_truth.json["filtered"] (Stata's answers on the kept rows), never from a second computation in Python. Run, save to <scratch>/52-05-10-failure.txt. Do not commit.]]></action>
  <verify><![CDATA[/opt/homebrew/bin/python3.14 -m pytest test/test_graph_shapes_chrome.py -q -n0 -m release -k TestRecount 2>&1 | tail -1
Expected: 2 failed (the shapes keep the build's values after a move).]]></verify>
  <done>The recount tests were red at the base with the failure text saved.</done>
</task>

<task type="auto" id="52-05-11">
  <name>Add the saved-page recount; commit SE-5</name>
  <files>dash_render_filters.py, dash_render_graph.py, dash_render_renderer.py</files>
  <action><![CDATA[In dash_render_graph.py add _dash_shape_config(spec, shapes, axis) and make _dash_shape_layer set r._dash_agg_source, r._dash_agg_config and r._dash_agg_rows (TR-52-05.7). In dash_render_filters.py add the branch `if (ac.type === 'shapes') { ...; continue; }` in the per-layer loop of _FILTER_JS, directly after `_pick` is defined and before the varname test: frame from ac.cols, dash_agg_shapes with keep, src.data assigned whole, _dash_unrefit[ac.mark] = axis.stale. In dash_render_core.py add "groups": " (groups unfiltered)" to _DASH_STALE_SUFFIX. In dash_render_renderer.py (impact on _make_figure_body, _frozen_layer_tag and _stale_cue_args first; report the risk) name the fourth suffix in _DASH_STALE_STATUS_HTML and add the frozen-tag branch of TR-52-05.7 (kind "groups", cond from _n_cond_marks). Open the Chrome recount page in headless Chrome and read the console before running the tests. Rewrite any assertion in test/test_saved_stale_cue.py or test/test_recast_refit.py that the fourth suffix breaks (Flipped: lines). Re-derive _SAVED_DIGEST after arch-check-fast showed the models identical; if the record lists a function "in the script, not recorded", add its calls and run jsvec add as in 52-05-03. Run every Chrome test: `/opt/homebrew/bin/python3.14 -m pytest <chrome files> -q -n0 -m release`. Take the page-size figures of TR-52-05.10 (metrics.py --out <scratch>/metrics-after.json; the frozen page's bytes; the two probe pages). Map entry; CHANGELOG line "Shapes follow filters in saved pages and notebooks: recounted in the page with the groups kept (WP-52, SE-5)". detect-changes; commit `Recount shapes under filters in saved pages (WP-52 SE-5)` with the Flipped: lines.]]></action>
  <verify><![CDATA[/opt/homebrew/bin/python3.14 -m pytest test/test_graph_shapes_chrome.py -q -n0 -m release 2>&1 | tail -1
Expected: all passed, 0 skipped.
/opt/anaconda3/bin/python3 -m pytest test/test_graph_shapes.py test/test_saved_stale_cue.py test/test_recast_refit.py test/test_served_resources.py test/test_data_table.py test/test_js_twins.py -q -n0 2>&1 | tail -1
Expected: 0 failed, 0 skipped.
The Chrome command above: Expected: 0 failed, 0 skipped.
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14 2>&1 | tail -1
Expected: jsvec: identical (exit status 0).]]></verify>
  <done>The saved page recounted shapes for the kept rows through the build's own function, kept the categories, showed the groups mark only when the categories would differ, and SE-5 was committed.</done>
</task>

<task type="checkpoint" id="52-05-12">
  <name>Hand back the shape engine</name>
  <files>none</files>
  <action><![CDATA[Report to the maintainer: the five commits; each statistic and weight kind that took a branch of its own, and the rows R-1 left open; trial T-1's and T-6's routes as used; whether the groups mark is conditional (D-52-05.h) or fell back to the histogram's rule; how the echo rule behaved in Chrome and its known edge (D-52-05.g); the page-size figures of TR-52-05.10; the time of one 5,000-shape build; the functions the page functions' record gained; every item still marked "to confirm" that was settled, and how. Ask for approval of D-52-05.g and D-52-05.h, and for the rulings R-1 to R-5 still open. Name the next batch: 52.4 (section 52-06, graph bar and hbar).]]></action>
  <verify><![CDATA[git log --oneline wp52..wp52-s05 | wc -l
Expected: 5]]></verify>
  <done>The maintainer received the hand-back report, the page-size figures and the decisions for approval.</done>
</task>
```

## Section completion criteria

- Five commits `(WP-52 SE-1)` .. `(WP-52 SE-5)` on `wp52-s05`, each with its failure text, Regression, Fixture and Flipped lines; no tooling or vendor name in any message.
- AC-52-05.1 to .5, .7, .9 and .10 hold.
- Block S05 of `test/test_wp52_truth.cscript` passes under the console binary with no skip.
- `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` is identical after every commit; each addition to the page functions' record is logged in `.archplan/BASELINE-CHANGES.md` (A-33).
- Every Chrome test file passes after SE-1, after SE-4 and after SE-5; `_SAVED_DIGEST` is re-derived each time it moved (R3).
- Parts other than `dash_render_graph.py` changed only at the places of D-52-05.j; `impact` was run and reported for each edited function; `detect-changes` was run before each commit.
- Nothing was built or run for the served application.  No full suite was run.

## Notes

- **Needs a ruling.**
  - **R-1 Statistics the cards' functions do not give.**  A-32 says the statistics come from `dash_kpi_of` and `dash_kpi_moments`.  Read against the code, `dash_kpi_value` gives `mean`, `median`, `p1`..`p99`, `sum`, `count`, `min`, `max`, `sd`, `semean`, `iqr`; it does not give `percent`, `rawsum`, `sebinomial`, `sepoisson`, `first`, `last`, `firstnm`, `lastnm` or the ends of `meanci`; and it has no `pweight` rule, while its weighted answers are `summarize`'s, which may differ from `collapse`'s.  Which is wanted: (a) each missing statistic and each differing weight rule is a branch of the shape's own page function `dash_shape_stat`, and the cards are untouched (this file's working rule); or (b) they are added to `dash_kpi_value`, so `dash kpi` could take them too; or (c) WP-52 ships without some of them (which)?
  - **R-2 `_dash_shapes_update`.**  A-32 lists `_dash_shapes_update` among the Python helpers that stay; A-9 gave it one job, the served recompute, which A-25 defers.  This file does not write it and lists it as deferred.  Is that right?
  - **R-3 Page size.**  (a) Is the added size only reported (this file's rule), or is there a limit it must stay within (the consolidation's guard was 5% of `saved_page_bytes` per package)?  (b) `scripts/arch/metrics.py --guards` (`make arch-metrics`) also builds and draws one served app inside the process, with no server: may it be run while the served application is suspended?  Until ruled, only the static metrics are run and the page's bytes are taken by a scratch script.
  - **R-4 Three Chrome runs.**  R3 asks for every Chrome test after any change to page JavaScript, and this section changes it in three commits (SE-1, SE-4, SE-5).  May SE-1's run be dropped (its change adds functions no page calls yet), leaving two?
  - **R-5 The status line's last words.**  `_DASH_STALE_STATUS_HTML` ends "... a saved page does not recompute them; dash serve does."  This section must edit that text to name the fourth suffix.  Should the words about `dash serve` stay while it is refused?  (Not touched here unless ruled.)
- **Removed on 03dec2026** (ids of the plan of 24nov2026).
  - Requirements: D-52-05.c (replaced by D-52-05.m), D-52-05.i, BR-52-05.7, BR-52-05.9, TR-52-05.8, AC-52-05.6, AC-52-05.8.
  - Tasks: old 52-05-12 (digests, now part of each commit task) and old 52-05-13 (served hook); the rest renumbered 52-05-01 to 52-05-12.
  - Tests: `TestShapes::test_columns_and_lengths` and `test_reserved_kinds`; `TestClick::test_layer_is_wired`, `test_brush_js_reads_members`, `test_reverse_js_text`, `test_served_members`; `TestRecount::test_agg_config`, `test_filter_js_has_branch`, `test_groups_suffix`; `TestServed::test_update_recomputes`, `test_app_source_compiles`; the file `test/test_graph_shapes_select.py`; the Chrome comparison of the page's values with a Python computation (there is one definition now; the page is held to Stata's answers on the kept rows); the allowance line and the seconds column.
- **Deferred until the served application returns** (A-25; `.archplan/served-revival.md`).
  - The served recompute: `_dash_shapes_update(r, frame)`, which re-forms the groups in full on the kept rows with no mark (P4-3, old D-52-05.i and TR-52-05.8), reading `r._dash_shape_spec` and `r._dash_shape_axes`.
  - The served brush callback's fallback from `<P>_bin_rows` to `<P>_members`, and the reverse highlight (P4-4) in Python.
  - The part `dash_render_graph.py` in the served app's text, and the check that the app compiles with it.
  - The served tests: members through the served callback; the update against a fresh computation; `test_<x>_served.py` files for shapes.
  - The served wording of the stale status line for the kind `"groups"`.
- **Traps.**
  - `DashRenderer._wire_brush_callbacks` returns 0 and attaches nothing when no card follows a brush and no bars' row source is a link group's (`_dash_link_source`): the Chrome click test must link the two graphs, or it tests nothing.
  - The brush script is assembled from slices of `_FILTER_JS` found by marker text; do not move or reword `"// ---- KPI recompute, shared by"`, `"dash_apply_kpis(new_data,"`, `"function dash_pctl("` or `"// Stata's kernels ([R] kdensity)"`, and place nothing new between a slice's two markers.
  - `_FILTER_JS` is rebuilt twice at the end of `dash_render_filters.py` (a `.replace(...)`, then the wrap in one `try`): the new functions must survive both; the engine and the page read the final string.
  - Inside the `_FILTER_JS` literal a backslash is written twice (`\\d`), as the existing regular expressions are.
  - `P_members` is a column of lists: it serialises as text ([B] 12).  With many rows per bar it is the page's largest column; the size note of PD-52.12 counts shapes, not rows.  Do not add a second copy of the members anywhere (`keep` holds none).
  - The engine returns whole numbers as floats: `P_n`, `P_slot`, `P_series` and the member ids are turned back to whole numbers by the Python caller, or the source's columns change type between the build and the page.
  - A hand-written call in `scripts/arch/jsdrive.py` whose arguments exceed 6,000 characters is silently not kept as a vector.
  - Bokeh 3.8 and 3.9 both run the tests; nothing 3.9-only ([B] 13).
  - Percentile rule: Stata's, through the page's `dash_pctl` / `dash_wpctl`; never numpy's, and never a percentile computed in Python for a drawn value.
- **Merge rules touched.** R1 (block S05), R3 (page JavaScript three times), R7 (fixture), R10 through A-33 (the output record), A-34 (function map, engine pair, helper module, `_DASH_RENDER_PARTS` unchanged).
- **Commit-body line forms.** `Regression: test/test_graph_shapes.py::<Class>::<test> -- failed at <sha> with <text>`; `Fixture: test/fixtures/gbar_stats_truth.json (scripts/extract_gbar_stats_truth.do)`; `Flipped: test/test_served_resources.py::TestTheSavedPageIsUnchanged::test_digest -- the callback's code after <what>`.
- **Left "to confirm at execution"** (each is settled by reading the code or the fixture, and reported at hand-back):
  - that 52-03 landed `_dash_family_dispatch` and how a test adds a key for its duration (D-52-05.l); the Python names 52-04 landed for the soft cap;
  - whether per-group calls of `dash_kpi_of` are fast enough or `dash_kpi_kept` / `dash_kpi_value` are called on each group's own slice (same rule either way);
  - `collapse`'s rule per statistic under each weight kind, zero and negative weights included; the formula of the `meanci` ends; Stata's default between fill and `nofill`; the rule for negative values under `stack`; how percent values are read back from Stata;
  - the format `P_text` takes for `count`, `percent` and `percentages`;
  - label overrides against `CustomJSTickFormatter` for tick text; that the page's axis re-finish leaves the category ticks alone; which columns of a shape layer the value axis's plan reads;
  - how `map_histogram` hands its tooltip to the figure; whether the table's `IndexFilter` can follow the finite shapes after a move;
  - the exception class and text of a refused statistic as the engine raises it (`DashJsError` read on 03dec2026);
  - whether `"how": "values"` holds for the registry row or `"hand"` is needed;
  - whether a page with no filter carries the filter script at all (it decides which pages grow, D-52-05.o);
  - the time of `jsvec add` and of one run of every Chrome test;
  - how a `python:` block in a cscript reaches the loaded renderer's names;
  - whether synchronous change events make a simpler echo guard possible than D-52-05.g's comparison.
