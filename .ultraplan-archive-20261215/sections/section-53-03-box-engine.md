# Section 53-03: the box engine (BX-1..BX-3)

Status: DONE 09dec2026, commit `387f3f19` on `wp53`.  Written out from the outline (section-53-00-outline.md) as the section was worked.

## Overview

The page's shape function, `dash_agg_shapes`, counts boxes; `_dash_shape_layer` draws a box layer with tooltip, table, click and filter recount.  No command draws a box yet: `dash box` and `dash hbox` are 53-04.

## Risk: red - page script and statistics; held to 80 measured boxes

## Dependencies

- Depends on: 53-01 (T-53.1 statistics rule; D105 second table).
- Blocks: 53-04.
- Batch 53.1, beside 53-02.  Lands before 53-05 (both add page script).

## User story

As a reader of a saved page, I see each box's median, quartiles and adjacent values in a tooltip, click a box to select its rows or an outside value to select that row, and after a filter move see the boxes of the kept rows.

## Business requirements

- BR-1 A box's numbers equal Stata's under no weight, aweight, fweight and pweight.
- BR-2 An outside value is one data row: hover, click and selection act on that row (D105).
- BR-3 A filter move counts boxes and outside values again in the build's places.

## Technical requirements (as built)

- TR-1 `dash_box_stat(vals, ws, wkind, ids)` (page script): `{q1, med, q3, lo, hi, out_v, out_id}`; quartiles and median are `dash_stat_value`'s p25, median, p75 (summarize's rule; the weighted rule under a weight); adjacent values are the extreme rows within 1.5 (q3 - q1) of the box; the rest are outside.
- TR-2 `dash_shapes_table`: a box layer's record carries `box` (no other kind's record changes).
- TR-3 `dash_shapes_fill` for kind box: `base` = q1, `end` = q3, `value` = median, and columns `q1`, `med`, `q3`, `adj_lo`, `adj_hi` with `<name>_text`, `cap_lo`, `cap_hi` (geometry.cap percent of the box's width, 67 by default, centred), `n_out`, `out_lo`, `out_hi` (NaN under `flags.nooutsides`).
- TR-4 `dash_shapes_outside(shapes, table, spec)`: the second table, one row per outside value: `pos`, `value`, `text`, `series`, `key`, `slot`, `g1..g3`, `yvar`, `stat`, `n` = 1, `members` = [row id]; empty under `flags.nooutsides`.  `dash_agg_shapes` returns it as `outside`, at the build and at a recount (`spec.keep`).
- TR-5 `dash_shapes_reach`: a box's reach covers adjacent and outside values and does not force 0.  `dash_shapes_place_bar`: a box's default gaps are 33, 100, 200, 20 percent.
- TR-6 Python: `_dash_agg_shapes(frame, spec, outside=False)` returns the second table with `outside=True`; `_dash_shape_layer` draws kind box: quad (q1..q3), `_gbox_parts` (two whiskers, two caps, the median as segments on the boxes' source: `r._dash_box_lines`; the outside markers on their own source: `r._dash_box_outside`).  Look keys: `fill`, `line`, `line_width`, `median` (`color`, `width`), `markers` (per series `marker`, `size`, `fill_color`, `line_color`).
- TR-7 Tooltip and table: `_DASH_BOX_ROWS` (median, upper quartile, lower quartile, upper adjacent value, lower adjacent value, outside values, rows) after the group rows; an outside marker answers its groups and "outside value".
- TR-8 Click: one `TapTool` over boxes and markers (a figure has one active tap); both carry `_dash_bin_raw`.  Recount: the markers' renderer carries the boxes' config with `table: "outside"`; the filter callback writes `_sh.outside` to it.
- TR-9 `scripts/svg_truth.py`: `svg_boxes(path, horizontal)`, `svg_circles(path)` (A-55), used by the truth script.
- TR-10 Page-script text changed: `_SAVED_DIGEST` re-derived; `jsvec.json` gains the two functions (added by hand; `jsvec add` re-kinds four held functions and must not be used for this); model records not re-taken (`.archplan/BASELINE-CHANGES.md` entry 27).

## Tests (as built)

- `test/test_graph_shapes.py::TestBox`: `test_every_measured_box` (80 boxes of `box_stats_truth.json`, four weight forms, outside rows and reach), `test_recount_and_nooutsides`, `test_layer` (glyphs, caps, tooltips, table, recount configs).
- `test/test_graph_shapes_chrome.py::TestBox::test_click_and_recount` (saved page in headless Chrome).
- `test/test_svg_truth.py::TestBoxes` (Stata's box and hbox pictures: `svg_truth_box.svg`, `svg_truth_hbox.svg`).

## Tasks

<task type="auto" id="53-03-01"><name>Box statistics and second table in the page script</name><files>dash_render_filters.py, test/test_graph_shapes.py</files><action>TR-1..TR-5.</action><verify>TestBox::test_every_measured_box</verify><done>Done.</done></task>
<task type="auto" id="53-03-02"><name>Box layer: shapes, outside markers, tooltip, table, click, recount</name><files>dash_render_graph.py, dash_render_filters.py, test/test_graph_shapes.py, test/test_graph_shapes_chrome.py</files><action>TR-6..TR-8.</action><verify>TestBox::test_layer; chrome TestBox</verify><done>Done.</done></task>
<task type="auto" id="53-03-03"><name>SVG box reader</name><files>scripts/svg_truth.py, scripts/extract_graph_family53_truth.do, test/test_svg_truth.py</files><action>TR-9.</action><verify>test_svg_truth.py::TestBoxes</verify><done>Done.</done></task>

## Left for 53-04

- `_SHAPE_ROWS` rows `gbox`, `ghbox`, their compute function (scheme look from `box_*`, `swap_scaleaxis["box"]`), value axis margins, legend, `medtype`/`medline`/`medmarker`, `cwhiskers`, `lines()`, `alsize`, `capsize`, `total`, `cw` (rows with any missing y dropped; without it each variable keeps its own rows: `box_stats_truth.json` `missing.two`, `two_cw`).
- A click at the plot's very edge misses a marker drawn on the range's end; the value axis's margin in 53-04 gives it room.
