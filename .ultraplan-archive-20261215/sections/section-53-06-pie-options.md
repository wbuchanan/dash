# Section 53-06: pie options

> WP-53 · Batch 53.3 · Risk: yellow · Depends on: 53-02 (scheme keys), 53-05 (pie engine) · Expanded from `section-53-00-outline.md` on 09dec2026.

## Overview

53-05 drew `dash pie` with its three forms, `missing`, `cw`, `sort`, `descending`, `angle0()`, `noclockwise`, `allcategories` and the legend, and took `pie()`, `plabel()`, `ptext()`, `line()`, `intensity()`, `pcycle()` and `by()` with a note that they were not drawn.  This section draws them, as Stata does (D103), from measurements of Stata 19.5 made on 09dec2026 (130 probes: scratch runs `po`, `p2`, `p3`, `p4`; the rows the tests read are in `test/fixtures/pie_options_drawn_truth.json`).

## User stories

- US-53.6.1 As a Stata user with `graph pie ..., plabel(_all percent)`, I want each slice labelled as Stata labels it, so the page says what my report said.
- US-53.6.2 As a Stata user, I want `pie(2, explode color(red))` to pull slice 2 out and paint it, so an emphasised slice stays emphasised.
- US-53.6.3 As a dashboard builder, I want slice labels to follow the slices when a filter changes the shares, so the labels never lie.
- US-53.6.4 As a Stata user, I want `graph pie ..., by(foreign)` to give one pie a group with one legend, as Stata's does.

## Business requirements

- BR-53.6.1 Every option of `tables/family_options.tsv` under `gpie` is drawn or changes nothing in Stata's picture; none is "taken and not drawn".
- BR-53.6.2 Stata's refusals and notes for these options are dash's, word for word (rule table below).
- BR-53.6.3 Labels are re-computed under a filter with the slices (page script, one code path).
- BR-53.6.4 Each option has a whole-image pair with Stata's picture; differences are fixed or closed under D88/D89.

## Measured rules (Stata 19.5, stcolor unless said)

Units: a pie's sizes (`explode()`, `gap()`, `ptext()`'s radius) are percent of the **unexploded pie's diameter** (30.196 of Stata's units a percent at the default size; a size name is its relative-size number: `explode` alone is `gsize pie_explode` medium 3.819, `explode(large)` 4.861).

| Option | Rule |
|---|---|
| `pie(numlist\|_all, explode explode(#\|size) color(c))` | A number is the slice's drawn place (after `sort`).  The pie's radius shrinks by the largest explode distance; an exploded slice's centre moves its distance along the slice's middle angle.  `color()` is the fill (at the pie's intensity) and the outline; `c%50` and `c*.5` as twoway reads them; a later `pie()` of the same slice wins.  A number beyond the slices: `(9 exceeds number of pie wedges, ignored)`, rc 0.  `pie(zz, ...)`: `invalid wedge numbers in pie(), zz`, r(198).  `explode(-5)`: `invalid numlist`, r(121). |
| `plabel(#\|_all sum\|percent\|name\|"text" ["text" ...], format() gap() + textbox suboptions)` | Each `plabel()` adds labels (two on one slice are both drawn).  A label's centre is at 2/3 of the drawn radius (`position(outside)`: at the radius) plus `gap()`, from the slice's own (exploded) centre along its middle angle.  `sum` and `percent` are `%6.4g` of the value as a float (`123.45` reads `123.4`; `47741` reads `4.8e+04`), percent followed by `%`; `format()` replaces `%6.4g`.  `name` is the slice's legend text.  Several texts are lines.  Text: `textboxstyle` small_label (size `gsize small_label`, black).  `plabel(9 name)`: `9 larger than number of pie wedges, ignored`, rc 0; `plabel(0 name)`: `invalid syntax`, r(198); `plabel(1 zz)` and `plabel(1)`: `not a plabel() type , zz`, r(198); `plabel(zz)`: `invalid pie # in plabel(), zz`, r(198). |
| `ptext(#a #r "text" ["text" ...] [#a #r "text" ...], textbox suboptions)` | Text centred at angle #a (degrees counter-clockwise from three o'clock) and radius #r from the pie's centre; not moved by an explode.  Several texts after one point are lines; several points, and several `ptext()`, each draw.  Text: `gsize text_option` (medsmall), black.  `ptext(0 "t")`: `invalid point, 0 t`, r(198).  `position()` is refused, r(198). |
| textbox suboptions (both) | `size()`, `color()`, `tstyle()`, `orientation()`, `placement()` (compass point of the text from the place), `box` with `fcolor()`, `lcolor()`, `lwidth()`, `lpattern()`, `lstyle()`, `bcolor()`, `margin()`, `width()`, `height()`, `justification()`, `alignment()`, `linegap()` change the picture; `angle()`, `bexpand`, `bmargin()`, `nobox` and, without `box`, the box's own suboptions change nothing. |
| `intensity(#)` | The fills at #/100 of the slice colour (above 100 the colour is divided by #/100, as twoway's); the outlines keep the colour. |
| `intensity(*#)` | The fills at 0.8 x # (measured under stcolor, s2color and economist, whose `intensity pie` is 0.9: the multiplier's base is 0.8). |
| `line(lcolor() lwidth() lalign() lstyle())` | Without a colour (`lcolor()` or `lstyle()`) nothing changes, `lwidth()` included.  With one: every slice's outline in it, `lwidth()` or the scheme's `linewidth pie` wide.  Stata strokes twice that width and clips it to the slice (`lalign(center)`: once the width, not clipped). |
| `pcycle(#)` | The slice colours repeat after #. |
| `by(varlist, ...)` | One pie a group, each `gsize`d by `by()`'s rule, one legend for all; `total`, `missing`, `rows()`, `legend(off)`, `title()`, `note()` as twoway's `by()`. |

## Technical requirements

- TR-53.6.1 **Tables.** `gpie` rows `pie`, `plabel`, `ptext`, `line`, `intensity` become drawn with route `value`; `pcycle` and `by` drawn with route `graph` as `gbar`'s.  Four suboption families are added from `pie_options_truth.json`: `gpie.pie`, `gpie.plabel`, `gpie.ptext`, `gpie.line`.  `scripts/gen_tables.py` writes them out.
- TR-53.6.2 **Grammar.** `dash_graph.mata` gains `_dash_gpie_values(n)`: it reads the valued options of a pie into the JSON of `gb_opts` (`pie`: `[[#|0, [subs]], ...]`, 0 for `_all`; `plabel`: `[[#|0, "sum"|"percent"|"name"|"text", [texts], [subs]], ...]`; `ptext`: `[[[[a, r, [texts]], ...], [subs]], ...]`; `line`: `[subs]`; `intensity`: `["abs"|"mul", #]`) and gives Stata's refusals and notes; `_dash_gpie_sums` also counts the slices, for the two "ignored" notes.  `_dash_graph_k_gpie` calls it.
- TR-53.6.3 **Page script.** `dash_shapes_pie_fill` reads `spec.pie.explode` (`{all, by}`) and `spec.pie.labels` (`[{which, type, texts, fmt, gap, outside}]`): `rad`, `cx`, `cy` follow the explode; label k writes the columns `lx<k>`, `ly<k>`, `lt<k>`.  `pct` becomes `%6.4g` of the float.  Bookkeeping: digest, vectors, `.archplan/BASELINE-CHANGES.md` entry 30.
- TR-53.6.4 **Drawing.** `dash_render_graph.py`: `_gpie_engine_spec` writes the two keys; `_gpie_look` applies `pcycle`, `intensity`, `pie(, color())` and `line()`; the finish step `_gpie_texts` draws `plabel()` on the slices' source and `ptext()` on a source of its own through `_dash_shape_textbox`, the text-box code moved out of `_dash_gbar_labels` (no second copy).  `linegap()` is `text_line_height`.
- TR-53.6.5 **by().** The pie under `dash_render_by.py`'s panels: the frame callback a panel, one legend.
- TR-53.6.6 **Lists.** `test/function_test_map.py` entries for `_dash_shape_textbox` and `_gpie_texts`; help paragraph; CHANGELOG line.

## Test plan

| What | How | Where |
|---|---|---|
| Explode: radius, centres | built model against the fixture's rows | `test/test_graph_pie.py::TestOptions` |
| Label places and texts (`sum`, `percent`, `name`, text, `format()`, `gap()`, `position(outside)`, two `plabel()`) | built model against the fixture's rows | same |
| `ptext()` places | built model | same |
| Fill and outline colours under `intensity()`, `pie(, color())`, `line()`, `pcycle()` | built model against Stata's colours | same |
| Labels move under a filter | engine recount with `keep` | `test/test_graph_pie.py::TestRules` (rewritten row) |
| by(): one pie a panel, one legend | built model | `test/test_graph_pie.py::TestDraw` |
| Refusals and notes | cscript block S05B | `test/test_graph_family.cscript` |
| Whole-image pairs | `scripts/corpus/pairs.py` over new rows of `family_pairs.jsonl` | by hand (D90) |

## Tasks

1. Tables and generated lists; Mata reader; ado branch; cscript block.
2. Page script: explode and labels; vectors, digest, baseline entry 30.
3. Renderer: look, texts, by(); function map.
4. Fixture `pie_options_drawn_truth.json` (extractor `scripts/extract_pie_options_drawn_truth.do`), tests.
5. Pairs, BUGS.md closures, help, CHANGELOG, commit.
