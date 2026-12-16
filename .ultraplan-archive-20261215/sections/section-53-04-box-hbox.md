# Section 53-04: `dash box` and `dash hbox` (BH-1..BH-3)

Status: DONE 09dec2026 on `wp53`.  Written out from the outline (section-53-00-outline.md) as the section was worked.

## Overview

`dash box` and `dash hbox` draw Stata's `graph box` and `graph hbox` in saved pages and notebooks.  The boxes are counted by the page's shape function (`dash_agg_shapes`, kind `box`, section 53-03) at the build and after a filter move; this section adds the two first words, Stata's grammar and errors, the looks of every option Stata draws, the `(total)` categories, the value scale and the tests against Stata's pictures.

## Risk: yellow - a new first word on a built engine; page script touched for the total categories

## Dependencies

- Depends on: 53-02 (scheme keys `box_*`), 53-03 (the box kind), 53-05 (landed first: both add page script).
- Blocks: none.
- Batch 53.2, after 53-05.

## User story

As a Stata user I type `dash box price, over(rep78)` as I type `graph box price, over(rep78)` and get the same boxes in a saved page; I hover a box for its five numbers, click it to select its observations, click an outside value for that observation, and after a filter move the boxes are counted again in their places.

## Business requirements

- BR-1 Every measured command's boxes stand where Stata's do: within 12 of 5400 by 3240 units with one series, within 35 beside a legend (0.6% of the graph, D89) (`box_geometry_truth.json`, 38 pictures under stcolor and s2color).
- BR-2 Fills, outlines, whiskers, medians and outside markers are Stata's under all 26 schemes.
- BR-3 Every option Stata draws is drawn (D103); `capsize()` draws nothing because Stata's ticks cannot be seen (D89).
- BR-4 Where Stata stops, dash stops with Stata's line and code; where Stata draws nothing and ends 0 ("No observations to graph"), so does dash.
- BR-5 A filter move keeps the build's boxes, colors and keys.

## Technical requirements (as built)

- TR-1 Stata side: `tables/first_words.tsv` rows `box` (key `gbox`) and `hbox` (`ghbox`); `tables/family_options.tsv` 99 `gbox` rows and the suboption tables `gbox.box`, `gbox.lines`, `gbox.medline`, `gbox.marker`, `gbox.medmarker` (`ghbox` reads `gbox`'s); `_dash_graph_k_gbox`, `_dash_graph_k_ghbox` and the box branch of `_dash_gbar_main` (`_dash_graph.ado`): every variable is stored as a median, string and repeated variables refused in Stata's words, `total` in two over() refused, no row left ends 0 with Stata's line and stores nothing.  `dash_graph.mata`: `_dash_gbar_values` reads `box(#, ...)` (as `bar` is read; "invalid bar number, X"), `lines()`, `medline()`, `medmarker()`, `marker(#, ...)`, `medtype()` (line, cline, marker; else Stata's medtypestyle note), `alsize()`, `capsize()`, `boxgap()`/`bargap()`, `outergap()`, `intensity()`, `lintensity()` (Stata's relsize and intensity notes on a bad value); `_dash_gbar_options` maps `nooutside` to `nooutsides` and `outside` takes it back; `_dash_gbar_levelopts` stores `total`.
- TR-2 Page script (`dash_render_filters.py`): `dash_shapes_total_value()` and `dash_shapes_total(frame, spec)`, called first by `dash_agg_shapes`: under an over()'s `total` every row a second time in the category "(total)" (last, after a missing category; a row missing the level only under `missing`: measured, Stata's total of `over(rep78, total)` holds 69 cars); under `spec.yvar.total` (`yvaroptions(total)`) the column `<prefix>_ytotal` of every y variable's values together, one copy of the rows a variable, cw applied there.  A box layer gains `wh_lo` and `wh_hi`: the whisker's end, none where the adjacent value is the box's own end (Stata draws no cap there).
- TR-3 Python (`dash_render_graph.py`): `_shapes_gbox` (graph bar's spec for kind box: scheme `box_*` gaps, `geometry.cap` from `alsize()`, `total`, the pooled statistic, names by variable label), `_gbox_look` (fill = p color at `intensity box`, outline = p color at `linewidth p`; `box(#, ...)` through `_dash_gbar_look(fam=...)`, a typed color filled at the family's intensity; outside markers `symbolsize p` in the series' color then `marker(#, ...)`; `cwhiskers` = `linestyle box_whiskers` then `lines()`; `medtype(cline)` = `linestyle box_median` then `medline()`; `medtype(marker)` = `markerstyle box_marker` then `medmarker()`), `_gbox_parts` (whiskers, caps, median line or marker, outside markers), `_gbox_names`, `_gbox_value_title` (one variable titles the scale, several title nothing), `_gbox_value_axis` (the scale holds natscale's end ticks: price is labelled from 0, mpg from 10; both ends keep the plot margin), `_SHAPE_ROWS` rows `gbox` and `ghbox`, `GlyphMapper.map_gbox`, `map_ghbox`.  by() and the family sites in `dash_render_by.py` and `dash_render_renderer.py` take the two types.
- TR-4 Schemes: `scripts/extract_scheme_truth.py` `FAMILY_BOX_KEYS` gains `linestyle box_whiskers`, `linestyle box_median`, `markerstyle box_marker`, `symbol refmarker`, `symbolsize refmarker`, `color refmarker` (and reads `color refmarkline`); the 26 `dash-*.scheme` files and `test/fixtures/scheme_truth.json` regenerated; `SchemeParser._init_box_family` reads them (`box_whisker_style`, `box_median_style`, `box_marker_symbol`, `box_marker_size`, `box_marker_fill`, `box_marker_line`).
- TR-5 Fixtures and tools: `scripts/extract_gbar_spec_samples.do` with `GS_SET=box` -> `test/fixtures/gbox_spec_samples.json` (45 stored commands: the 32 stcolor probes and 13 option looks); 44 `box-*` rows in `scripts/corpus/family_pairs.jsonl`, images in `docs/bugs/pairs/box-*.png`.
- TR-6 Page-script text changed: `_SAVED_DIGEST` re-derived; `jsvec.json` gains the two functions by hand (297 functions with vectors, 1,932 vectors); model records not re-taken (`.archplan/BASELINE-CHANGES.md` entry 29; `record check --set fast --allow code`: 191 entries, identical).

## Measured this section (09dec2026)

- Outline drawn inside the fill's edge; cap 67% of the box (`alsize()`), none on a box's own end; `capsize(50)` end ticks 0.8 to 1.0 of 3240 units.
- `cwhiskers`: whiskers and caps in `linestyle box_whiskers` (ci: #a0a0a0 under stcolor, #808080 under s2color); `lines()` without `cwhiskers` changes nothing.
- `medtype(cline)`: `linestyle box_median` (refline: black under stcolor, #2d6d66 under s2color); `medline()` without it changes nothing.  `medtype(marker)`: fill #c10534, ring #000000, diameter 72.8 units (medlarge), no median line.
- `box(1, color(green))` fills #80c080 (the family's intensity) and outlines #008000; the outside markers keep the series' p color.
- `yvaroptions(total)`: a last series "(total)" of all variables' values pooled, in the next p color, in sort(), relabel() and ascategory; graph bar ignores it.
- The value scale reaches natscale's end ticks (price 0, mpg 10, -price 0).

## Tests

- `test/test_graph_box.py` (9): places against Stata's rectangles under both schemes, outside values, scale ticks, both totals, colors, whiskers, medians, markers, titles, keys, the 26 schemes.
- `test/test_graph_shapes.py::TestBox` (segments read `wh_lo`, `wh_hi`); `test/test_graph_family.cscript` block S04B (Q5304-1 errors, Q5304-2 what is taken) and the `Also:` line; `test/test_arch_jsvec.py` counts; `test/test_served_resources.py` digest.
- Image pairs: 44 `box-*` pairs, every one "cannot be seen (D89)" and looked at whole for by(), totals and option looks.

## Found and closed

- BUGS.md: `capsize()` end ticks (Will not be fixed, D89); boxes up to 0.6% of the graph from Stata's beside a legend (Will not be fixed, D89).
- Fixed while building: total's rows missing the level; caps on a box's own end; a typed color's fill intensity; `yvaroptions(total)` drawn.
