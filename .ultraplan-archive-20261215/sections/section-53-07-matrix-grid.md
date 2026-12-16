# Section 53-07: matrix grid (`dash matrix`)

Expanded 09dec2026 from `section-53-00-outline.md` (rows 26, TR-53.2, TR-53.4, TR-53.6; rulings D104, D108, D109; amendments A-51, A-53, A-55, A-56).

## As built (09dec2026, commit 7d06f9ed) -- differs from TR-4 below

**Amendment A-58 / ruling D111, accepted by the user 09dec2026.**  PLAN.md TR-53.6 and TR-4 below name a grid of n*n panel figures.  What was built is ONE Bokeh figure a matrix:

- The frame is the grid (x and y run 0 to n).  Each variable has two place columns on the graph's source (`__dash_mx_x<j>`, `__dash_mx_y<j>`: its values scaled into column j and row j); a cell is `map_scatter` over two place columns; the cells are one quad renderer, their edges one segment renderer (each edge once), the diagonal one text renderer, the ticks four `LinearAxis` with fixed ticks.
- Why: every cell is on the one source, so a brush in one cell marks the rows in every cell with no linking code, and a twelve-variable page holds one figure, not 144.
- What the user sees differently from a grid of figures: zoom and pan move the whole matrix, not one cell; after a filter move the kept points stay at their places (the cells keep their build-time scales and ticks).
- TR-3 as built: `_dash_graph_k_gmatrix` (_dash_graph.ado) hands back `scatter v1 v2`; `_dash_family` runs it through `_dash_plot`; `_dash_gm_tag` (dash_parse.mata) retypes the stored plot `gmatrix` with `"gm":{"vars":[...],"half":0|1}`.
- TR-7 not needed: the truth fixture already holds the cells; no `svg_cells`.
- Open (BUGS.md): m12's trunk and foreign ticks; the 53-08 options are noted, not drawn.

## Overview

`dash matrix varlist [if] [in] [weight] [, options]` draws Stata's `graph matrix`: an n-by-n grid of scatter panels of n variables on one data source, the diagonal cells holding the variables' labels, the axes drawn alternately round the outside.  A brush in one panel selects the same rows in every panel and in linked graphs.

## Risk: red -- a new multi-figure graph beside by(), with a layout of its own

## Dependencies

- Depends on: 53-02 (the matrix scheme keys).  Blocks: 53-08 (matrix options), 53-09.  Batch 53.3.

## User stories

- US-1 (US-53.4) As a dashboard builder, I type `dash matrix price mpg weight` and get Stata's scatterplot matrix; I brush points in one panel and see the same cars in every panel and in a linked graph.
- US-2 As a Stata user, I get Stata's refusals in Stata's words (one variable, a string variable, `over()`, `xtitle()`, `connect()`, `half` with `diagonal()`).
- US-3 As a dashboard builder, filters hide rows in every panel, as for a scatter.

## Business requirements

- BR-1 `dash mat`, `matr`, `matri`, `matrix` are first words (D108); `dash graph matrix` and overlays stay refused.
- BR-2 The picture is Stata's, measured with image pairs (D90) on the whole image: cells touching, each outlined; alternating axes (columns 1, 3, ... below, 2, 4, ... above; rows 1, 3, ... right, 2, 4, ... left); no axis titles; the diagonal text; sizes shrunk by the number of variables.
- BR-3 `half` draws the lower triangle with its diagonal; refused with `diagonal()` in Stata's words (D109).
- BR-4 Marker options (`msymbol()`, `mcolor()`, `msize()`, `mlabel()` and the rest scatter takes) and weights are scatter's, on every panel.
- BR-5 Titles, note, caption, scheme, name, saving, xsize/ysize are the graph's, over the whole grid.
- BR-6 Above 132 panels (more than 12 variables) dash prints `dash: <n> panels may be slow in the browser (over 132)` and draws (D104).
- BR-7 The options of 53-08 (`jitter()`, `jitterseed()`, `scale()`, `iscale()`, `diagonal()`, `diagopts()`, `maxes()`, the axis label options, `by()`) are taken and noted as not yet drawn in this section.

## Technical requirements

- TR-1 **Word.** `tables/first_words.tsv`: `matrix`, min `mat`, key `gmatrix`, program `_dash_graph`, active 1; `scripts/gen_tables.py` writes the lists.
- TR-2 **Grammar** (`_dash_graph_k_gmatrix`, `_dash_graph.ado`): the varlist (r(198) "graph specification required" for none, r(102) "too few variables specified" for one, r(109) for a string variable, `-syntax-`'s refusals for the weight), the options read against the table `gmatrix` of `tables/family_options.tsv` (shortest spellings measured against the full name's picture, never taken from the W0 record); Stata's refusals `option over() not allowed`, `xtitle() not allowed`, `connect() not allowed`, `option half not allowed` (with `diagonal()`).  It hands back the matrix's own facts (variables, `half`) and the options scatter and the graph read.
- TR-3 **Stages.** `_dash_family` (dash.ado) runs a `gmatrix` hand-back through twoway's own stages as `scatter v1 v2 [if] [in] [weight], <options>`, so every marker option, the weight and the graph options are read by the code that reads a scatter's; `_dash_plot_graph_json` then stores the plot as type `gmatrix` with `"vars"` (all variables) and `"gm": {"vars": [...], "half": 0|1}`; the stored command is the one typed.
- TR-4 **Renderer** (`dash_render_graph.py`, `dash_render_renderer.py`, `dash_render_layout.py`): a `gmatrix` graph is n*n (half: n(n+1)/2) panel figures `name__mx__<r>_<c>` on the graph's one `ColumnDataSource`; an off-diagonal cell is the plot drawn as a scatter of (row variable, column variable) by `_make_figure`; a diagonal cell holds the variable's label (its name when it has none), wrapped as Stata wraps it, and no glyph.  Every variable has one x range (its column) and one y range (its row), shared down the column and along the row.  The cells are a `gridplot` with no spacing, every frame the same size; an axis is visible only on the outer cell of its column or row on the alternating side.  The size factor is `.875 + .375/k` for k <= 4 and `3.875/k` beyond, k the number of variables (one less under `half`), applied to texts, markers, ticks and lines (measured: matrix_layout_truth.json m2..m12, m*_half).
- TR-5 **Selection and filters.** One source: Bokeh's selection reaches every panel; the dimmed look is set on every panel; link groups and filters see the source as a scatter's.
- TR-6 **Soft cap.** `matrix_panels` (kind warn, 132) in `_DASH_WARN_LIMITS` and dash.ado's twin.
- TR-7 **Tools.** `scripts/svg_truth.py` gains `svg_cells(path)` (A-55): the outlined cells of a matrix with their row and column; `scripts/corpus/pairs.py` reads a matrix page.

## Measured rules (matrix_layout_truth.json, stcolor, 5400 x 3240 units)

| n | cell w x h | grid x | grid y | tick label | diagonal text | marker r | cell line |
|---|---|---|---|---|---|---|---|
| 2 | 2238.5 x 1296.2 | 365.7..4842.7 | 323.8..2916.2 | 95.68 | 114.75 | 25.22 | 5.51 |
| 3 | 1505.9 x 872.4 | 350.8..4868.6 | 311.3..2928.6 | 89.94 | 108.0 | 23.63 | 5.18 |
| 4 | 1122.2 x 657.3 | 392.9..4881.8 | 305.3..2934.7 | 87.24 | 104.63 | 23.0 | 5.02 |
| 6 | 786.2 x 459.5 | 299.7..5016.8 | 241.3..2998.7 | 58.05 | 69.69 | 15.34 | 3.35 |
| 8 | 604.0 x 352.7 | 253.1..5084.3 | 209.2..3030.8 | 43.54 | 52.31 | 11.5 | 3.0 |
| 12 | 409.9 x 240.5 | 233.0..5151.6 | 177.4..3062.7 | 29.03 | 34.93 | 7.91 | 3.0 |

Half: n = 2 uses the factor of 1 (1.25), n = 3 of 2, n = 6 of 5; the grid starts at the top margin (y 113.4) and ends at the right margin, the upper cells empty; x axes all below?  (read from the half probes when the grid is built).

## Test plan

- cscript (`test_graph_family.cscript`, block S07M): the words `mat`..`matrix`; Stata's refusals and codes; what is stored (type, vars, half, marker options as a scatter's); the size note above 132 panels.
- pytest (`test/test_graph_matrix.py`): the cells (count, which hold glyphs, half), one source, shared ranges per variable, the alternating axes, the diagonal texts, the size factor per n against matrix_layout_truth.json, marker options and weights on every panel, the dimmed look.
- Chrome (release tier, `test_graph_shapes_chrome.py`): a brush in one panel selects the rows in every panel and in a linked scatter; a filter hides rows in every panel.
- Image pairs: m2, m3, m4, m6, m3 half, m3 with marker options, with a weight, with a title, s2color and economist.

## Tasks

1. MG-1 word, table, grammar, stages, cscript block.
2. MG-2 renderer cells, ranges, axes, diagonal, sizes; pytest.
3. MG-3 layout, selection, soft cap, Chrome test, pairs, help, CHANGELOG, commit.
