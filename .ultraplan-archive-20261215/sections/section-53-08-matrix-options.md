# Section 53-08: graph matrix's options

## Overview
`dash matrix` (53-07) drew the grid and took the matrix's own options with a
note.  This section draws them: `jitter()`, `jitterseed()`, `scale()`,
`iscale()`, `diagonal()`, `diagopts()`, `maxes()`, the axis options typed
bare, `bmsymbol()` and `by()`.  It ends with the page-speed record of a
twelve-variable matrix.

## Risk: [yellow] - many small rules, each measured; Stata's random draws cannot be repeated

## Dependencies
- Depends on: 53-07 (matrix grid, D111 one figure)
- Blocks: 53-09 (documents, notebook, close)
- Batch: 53.4

## User stories
- US-1: I paste a `graph matrix` command with `jitter(5) jitterseed(1)` and see
  the same cloud every time I build the page.
- US-2: I type `diagonal("Cost" . "Mass", fcolor(yellow))` and the diagonal
  shows my texts and colours.
- US-3: I type `maxes(ylabel(#5) xlabel(, grid))` and every cell's axes follow.
- US-4: I type `by(foreign)` and get one matrix a group, as Stata draws.
- US-5: I type `scale(1.5)` or `iscale(*.5)` and texts, markers and lines
  resize as Stata's do.

## Business requirements
- BR-1: Every option Stata takes on `graph matrix` and Bokeh can draw is drawn
  (D103); what is left is named in a note and in BUGS.md.
- BR-2: A word Stata refuses is refused in Stata's words before anything is built.
- BR-3: A matrix with jitter is the same picture on every render when
  `jitterseed()` is typed.

## Measured rules (StataNow 19.5, stcolor, `graph matrix price mpg weight`; scratch probes 09dec2026)
| Option | Stata's rule |
| --- | --- |
| `diagonal([strings][, textbox])` | string j is variable j's text, on one line; `.` keeps the default; `""` draws none; extra strings ignored. Suboptions `color() size() fcolor()/bfcolor() bcolor() lcolor() lwidth() nobox bmargin() orientation()` act on the text and its box; `placement()` and `bexpand` change nothing. An unknown word: `option zz not allowed`, r(198). With `half`: `option half not allowed`. |
| `diagopts(textbox)` | the same suboptions, joined to `diagonal()`'s. |
| `scale(#)` | every text (titles too), marker and line times #; `scale(*#)` the same; a word is ignored; outline never under 3.0 units. Beside `by()` it is ignored; `by(, scale())` acts. |
| `iscale(#)` | the matrix's size factor IS #; `iscale(*#)` multiplies the automatic one; titles keep their size. Negative: r(198) `gm_linewidth must be between 0.000 and  1.0e+04`. |
| `jitter(#)` | uniform noise, half-width # x 0.30% of the graph's width across and # x 0.46% of its height down, one draw per observation per variable (shared by the cells of a column); 0, negative or a word: nothing. `jitterseed(#)` repeats the picture; alone it changes nothing. |
| `maxes(axis options)` | `ylabel() xlabel()` rule (`#n`, numlist with texts, `none`, `minmax`) on every y or x axis: `#n` is natscale's ticks, `#1` and `minmax` the data's ends; listed values widen the axis. Suboptions `angle() labsize() labcolor() nolabels` act on every label of the matrix, `format()` on every label, `grid glcolor() glwidth() glpattern()` on the cells of that direction. `ytick() xtick()` add ticks, `ymtick() xmtick()` minor ticks, `ymlabel() xmlabel()` minor labels; `yscale(off) xscale(off)` take the axes away. `ytitle() xtitle() yline() xline()` and unknown words: `option <name>() not allowed`. |
| axis options typed bare | the rule and `format()` act on the FIRST variable's axis alone (`ylabel` its y axis, `xlabel` and `tlabel` its x axis); style suboptions and grids act as under `maxes()`. `yvarlabel("a" ...)` renames the diagonal texts in order; `xvarlabel()` nothing; `yvarformat() xvarformat()` first format on every label. `tline(#)` a line in the first column's bottom cell; `ttitle()` a title under the first column. |
| `bmsymbol(s)` / `bsymbol(s)` | a second, black marker of symbol s on every point, at the markers' size; `bmsymbol(i)` none; `bmcolor() bmsize()` change nothing. |
| `by(varlist[, sub])` | one matrix a group, each under its label, ticks from the group's own data; `total`, `rows()`, `cols()`, `title()`, `note()`, `missing`, `iscale()`, `scale()` as on twoway's by. With `diagonal()` Stata stops (`option plegend() not allowed`, its fault); dash draws it. |
| default ticks | natscale's for `#3` (the group's data): Domestic's mpg 10 20 30, no 40. The .63-of-a-step rule of 53-07 was wrong and goes. |

## Technical requirements
- TR-1 Stata side: `_dash_gm_options()` (dash_graph.mata) reads the family
  reader's value options into the matrix's JSON member:
  `"gm":{"vars":[...],"half":0|1,"jitter":"","seed":"","iscale":"","bms":"",
  "diag":[strings],"dopt":[[name,value]...],"maxes":[[name,value]...],
  "ax":[[name,value]...]}`; refusals in Stata's words. Suboption tables
  `gmatrix.diag` and `gmatrix.maxes` in tables/family_options.tsv.
  `scale()` and `by()` go to the scatter's own stages (route `graph`).
- TR-2 Renderer (dash_render_graph.py): `_gmatrix_axes()` turns `maxes` and
  `ax` into each variable's x and y ticks, texts, minor ticks, grid and the
  shared label style; `_gmatrix_diagonal()` the texts and box of the diagonal;
  `_gmatrix_jitter()` the seeded noise on the place columns; `_map_gmatrix`
  uses them, draws `bms` as a second scatter a cell, and keeps one place
  column set a panel under `by()`. `_gmatrix_factor` takes `iscale`.
- TR-3 No page JavaScript changes.
- TR-4 Speed: a twelve-variable matrix (132 cells, 74 rows) is built and
  opened in headless Chrome; build time, file size and time to first draw are
  recorded in this file.

## Test plan
- test/test_graph_matrix.py (rewritten classes, one test a behaviour, looping
  over fixture samples): ticks under `maxes()` and bare axis options against
  Stata's texts; diagonal texts, colours and box; factor under `scale()` and
  `iscale()`; jitter seeded twice the same, half-width as measured, shared
  down a column; `bmsymbol`; `by()` panels and their ticks.
- test/test_graph_family.cscript block S08M: refusals in Stata's words; the
  stored member.
- Image pairs mx-* for each option against Stata (whole image, D89).

## Tasks
1. Tables and Stata grammar (tables/family_options.tsv, dash_graph.mata, _dash_graph.ado).
2. Renderer (dash_render_graph.py), function-map entries.
3. Samples (scripts/extract_gbar_spec_samples.do, GS_SET=matrix), tests, cscript block.
4. Image pairs, speed record, dash.sthlp, CHANGELOG.md, BUGS.md.

## As built (09dec2026)
- Stata side: `_dash_gm_options()` and `_dash_gmatrix_subopts()` in dash_graph.mata; tables `gmatrix.diag` (27 rows) and `gmatrix.maxes` (10 rows); `scale()` and `by()` go to the scatter's stages.
- Renderer: `_gmatrix_ticks` (rules), `_gmatrix_axes` (plan), `_gmatrix_jitter`, `_gmatrix_diagonal`, `_gmatrix_factor(…, iscale)`, `_dash_gmatrix_scale(fig, scale)` (one sizing pass: factor x scale, titles by scale alone), `_map_gmatrix`. No page JavaScript changed.
- Corrections to the measured table: a label's style suboptions act on the axes of their own direction only (not on every label); `maxes(xscale(off))` takes the x axes alone.
- Default ticks are natscale's for #3 as they are; the .63 rule is gone; foreign's ticks in m12 are Stata's now, trunk's stay open (the natscale model).
- Jittered points are kept inside their cell (Stata piles them on the edge).
- Left open (BUGS.md, "the small remainder of its axis options"): minor labels' size, ttitle(), tick-moving suboptions, two refusal lines' "()", by() with diagonal(), tline() outside the range.
- Tests: test/test_graph_matrix.py 43 (TestOptions new: axes, diagonal, jitter, bmsymbol, by); cscript Q5308-1, Q5308-2; 17 new samples; 13 image pairs, all D89.

## Speed record (TR-4, 09dec2026, headless Chrome from disk, auto's 74 rows)
| Matrix | Build | File | Drawn in the browser by | Renderers |
| --- | --- | --- | --- | --- |
| 3 variables (6 cells) | 0.46 s | 1,596 KB | 0.16 s | 9 |
| 12 variables (132 cells) | 0.73 s | 2,081 KB | 1.19 s | 135 |
The cap `matrix_panels` (132) stays where it is: at the cap the page opens in about a second.
