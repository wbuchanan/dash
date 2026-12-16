# Section 53-05: the pie engine and `dash pie` (PE-1..PE-4)

Status: DONE 09dec2026 on `wp53`.  Written out from the outline (section-53-00-outline.md) as the section was worked.

## Overview

`dash pie` draws Stata's `graph pie` in saved pages and notebooks: the slices are counted by the page's shape function (`dash_agg_shapes`, kind `pie`) at the build and after a filter move, drawn as wedges with tooltip, table, click and legend.  The pie's own options (`plabel()`, `ptext()`, `pie()`, `line()`, `intensity()`, `pcycle()`, `by()`) are noted and not drawn: they are 53-06.

## Risk: red - page script, a new first word, a frame that must stay round

## Dependencies

- Depends on: 53-01 (measurements), 53-02 (scheme keys `pie_*`), 53-03 (lands first: both add page script).
- Blocks: 53-06.
- Batch 53.2, before 53-04.

## User story

As a Stata user I type `dash pie, over(rep78)` as I type `graph pie, over(rep78)` and get the same pie in a saved page; I hover a slice for its numbers, click it to select its observations, and after a filter move see the same slices at the kept rows' sizes.

## Business requirements

- BR-1 The slices, their order, their labels and their colors are Stata's for every measured command (`pie_geometry_truth.json`, `pie_rules_truth.json`: 67 commands).
- BR-2 A slice's size is its exact share (D110); Stata's whole degrees agree after rounding.
- BR-3 A filter move keeps the build's slices, colors and keys; a slice with no row left is drawn at nothing (D107); the pie is marked only when a fresh build would show other slices.
- BR-4 Where Stata stops, `dash pie` stops with Stata's line and code; where Stata draws nothing and ends 0, so does dash.
- BR-5 The pie is round at every size, at Stata's radius.

## Technical requirements (as built)

- TR-1 Page script (`dash_render_filters.py`): `dash_shapes_pie(frame, spec)` (rows, groups, order, slots; with `spec.keep` the build's slots and `stale`), `dash_shapes_pie_fill(slots, table, spec, wsum)` (columns key, slot, series, value, text, n, share, pct, a0, a1, amid, cx, cy, rad, members; angles from `pie.angle0`, clockwise unless `pie.counter`), `dash_shapes_pie_over(frame, spec)` (over() of several variables: one joined column, labels "1 Domestic", ordered by the first variable then the next).
- TR-2 Measured rules carried: `cw` drops rows missing any variable; `sort` orders by size ascending, `sort descending` reverses, `descending` alone does nothing; `sort(v)` orders by v's mean in the slice (Stata's order is arbitrary when v varies within a slice); `sort(strvar)` is noted and the order kept; on a pie of variables `sort(v)` is `sort`; frequencies under an aweight are the weights scaled to sum to the rows (the engine's `percent` scaled by the weight sum), under fweight and pweight the weight sums; a zero slice keeps its key and has no wedge.
- TR-3 Python (`dash_render_graph.py`): `_gpie_engine_spec`, `_shapes_gpie`, `_gpie_wedges`, `_gpie_look` (fill = the p color at the scheme's pie intensity, outline 6.0 of 3240 units), `_gpie_rows` (tooltip and table rows), `_gpie_frame`, `_gpie_legend`; `_SHAPE_ROWS["gpie"]`; `GlyphMapper.map_gpie`.
- TR-4 Frame: wedges in data units (centre 0,0, radius 1); a CustomJS on the figure's inner and outer sizes sets both ranges (read from the figure at each call) so that one unit is half the frame's smaller side less 2.2% of the graph's smaller side; axes and grids hidden; the graph's margin is the scheme's pie margin (`_dash_graph_margin_pct(..., sides)`).
- TR-5 Legend: `_dash_gbar_legend`; a pie of one slice is keyed too (`fig._dash_legend_always`, read in `_dash_apply_legend`).
- TR-6 Stata side: `tables/first_words.tsv` row `pie` (key `gpie`); `tables/family_options.tsv` 48 `gpie` rows; `_dash_graph_k_gpie` (`_dash_graph.ado`); `_dash_gbar_weight`, `_dash_gpie_vars`, `_dash_gpie_sums` (`dash_graph.mata`).  Errors: "graph specification required" 198, "string variables not allowed in varlist;" 109, "option over() invalid with more than one variable" 198, a second over() "option over() not allowed" 198, a comma inside over() 198, "sum for a pie wedge is negative" 459, x and y axis options "option <name>() not allowed" 198, iweights 101.  "sum of pie wedges is not positive": nothing stored, rc 0 (`dash__fw_none`, read by the dispatcher in `dash.ado`).
- TR-7 Tools: `scripts/svg_truth.py::svg_wedges`; `scripts/extract_pie_rules_truth.do` -> `test/fixtures/pie_rules_truth.json`; `scripts/extract_gbar_spec_samples.do` with `GS_SET=pie` -> `test/fixtures/gpie_spec_samples.json`; pie rows in `scripts/corpus/family_pairs.jsonl`, key colors `stc3`, `s2c1` in `pairs.py`.
- TR-8 Page-script text changed: `_SAVED_DIGEST` re-derived; `jsvec.json` gains the three functions by hand; model records not re-taken (`.archplan/BASELINE-CHANGES.md` entry 28).
- TR-9 `test/conftest.py::make_data_json` marks a column of texts as a string variable (it marked none, so a string over() could not be drawn from a fixture).

## Tests (as built)

- `test/test_graph_pie.py`: `TestRules` (`test_slices_are_statas`, `test_values_are_statas`, `test_a_filtered_pie_keeps_its_slices`), `TestDraw` (`test_wedges_take_statas_colours`, `test_keys_tooltip_and_table`, `test_every_scheme_draws`).
- `test/test_graph_shapes_chrome.py::TestPie::test_round_click_and_recount` (headless Chrome: radius, click, D107 recount, stale mark).
- `test/test_svg_truth.py::TestWedges` (`svg_truth_pie.svg`).
- `test/test_graph_family.cscript` S05: Q5305-1 (errors), Q5305-2 (nothing drawn, the angle note, the stored pie).
- Image pairs (docs/bugs/pairs/pie-*.png): 10 of 11 cannot be seen (D89).  pie-s2color can be seen in its legend swatch only: BUGS.md "a graph family's legend swatches are drawn at four fifths of Stata's size" (open; shared with graph bar and hbar).

## Tasks

<task type="auto" id="53-05-01"><name>Pie kind in the page's shape function</name><files>dash_render_filters.py, scripts/arch/jsdrive.py, scripts/arch/baseline/jsvec.json</files><action>TR-1, TR-2, TR-8.</action><verify>TestRules; jsvec check</verify><done>Done.</done></task>
<task type="auto" id="53-05-02"><name>Wedges, frame, tooltip, table, legend</name><files>dash_render_graph.py, dash_render_core.py, dash_render_renderer.py, dash_render_legend.py</files><action>TR-3..TR-5.</action><verify>TestDraw; chrome TestPie</verify><done>Done.</done></task>
<task type="auto" id="53-05-03"><name>The word pie, its grammar and errors</name><files>tables/first_words.tsv, tables/family_options.tsv, _dash_graph.ado, dash_graph.mata, dash.ado</files><action>TR-6.</action><verify>test_graph_family.cscript S05</verify><done>Done.</done></task>
<task type="auto" id="53-05-04"><name>Wedge reader, corpus tools, pairs</name><files>scripts/svg_truth.py, scripts/extract_pie_rules_truth.do, scripts/extract_gbar_spec_samples.do, scripts/corpus/pairs.py, scripts/corpus/family_pairs.jsonl</files><action>TR-7.</action><verify>TestWedges; pairs.md</verify><done>Done.</done></task>

## Left for 53-06

- `plabel()`, `ptext()`, `pie()` (explode, color), `line()`, `intensity()`, `pcycle()`, `by()`: rows of `family_options.tsv` with drawn 0.
- A qualifier on `_n` is not read by the page, as for every type (the renderer says so); not changed here.
