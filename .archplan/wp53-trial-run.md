# Trial run 53 (section 53-01)

08dec2026; base `ddb945de` (branch `wp53`, cut from `wp52` at `50cfa577`); trial folder `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial53/20261208-1354/` (`<T>` below); removed at WP-53's close.

## Environment

| Item | Value |
|---|---|
| Stata | 19.5, born 04 Nov 2026 |
| Python and Bokeh (project) | Python 3.14.5, Bokeh 3.9.0 |
| Python and Bokeh (Stata's) | Python 3.13.9, Bokeh 3.8.0 |
| Engine package | `mini-racer` 0.14.1 under both Pythons |
| Chrome | headless, through `test/range_probe.py`'s launcher, pages opened from disk |
| W0 | `test_wp53_truth.cscript` S00 passed; `scripts/cert_shards.py check` rc 0 |

## Answers

| T | Question | Method | Observed | Answer | Index |
|---|---|---|---|---|---|
| T-53.1 | Which rule gives the box's quartiles and adjacent values, under each weight type? | Part S: 80 drawn boxes (price over rep78, mpg, groups of one and two rows, a group of equal values; no weight, aw, fw, pw) read from SVG beside `summarize, detail`, `_pctile`, `centile`; `t1_js.py` runs the page's `dash_pctl`/`dash_wpctl` on the same rows | `quartiles compared: 240; differing: 0; largest difference 0` (both interpreters); every box within a quarter pixel of the `summarize, detail` candidate | Quartiles and median are `summarize, detail`'s (= `_pctile`'s), weighted by aw and fw as `summarize` weights them; pw as `_pctile`. Adjacent values are the most extreme rows within 1.5 IQR of the box. A group of one row, or of equal values, is drawn as the median line alone. The page's functions give the same numbers. | as planned; Q-53.1 is moot |
| T-53.2 | Box geometry | Part G: 42 graphs, stcolor and s2color | 5 groups: box width 0.101 of the plot width; gap between groups 1.0 box widths; between yvars 0.33; cap 0.67 of the box width | See "box_geometry_truth.json" below. `capsize()` changed no cap length. hbox lists categories top-down. | as planned |
| T-53.3 | r() results and default texts | Part W, `return list` after 11 commands; text runs of part G | `return_list: []` for all 11 | None of box, hbox, pie, matrix leaves anything in r(). dash posts `r(filename)` alone. Default texts are in the geometry fixtures' text runs: the value axis carries the variable label (one yvar) and no title with several; pie legend keys are variable labels or category values; `by()` adds "Graphs by <label>". | differs: A-52 |
| T-53.4 | Pie geometry | Part G: 37 graphs | radius 1509.81 px on a 5400 x 3240 stcolor graph; first slice from 90 degrees | See "pie_geometry_truth.json" below. | as planned |
| T-53.5 | Pie under by() | Part G: `p_by`, `p_by_noallcat`, `p_by_total` | two pies of radius 0.302 of the graph height, one legend at the right; `total` adds a third panel "Total" | One shared legend at the right holding every category of the sample, also those a panel lacks; `by(, total)` adds the panel "Total"; note "Graphs by <label>". | as planned |
| T-53.6 | Matrix layout | Part G: 2, 3, 4, 6, 8 and 12 variables, `half`, `scale`, `iscale`, `by()` | label size / graph height: .0295, .0278, .0269, .0179, .0134, .0090 | See "matrix_layout_truth.json" below. | as planned |
| T-53.7 | When is `half` refused? | 16 rows under `errors` | `option half not allowed` r(198) | Only together with `diagonal()`, in either order and for any count of texts. `half` alone and with `diagopts()`, `title()`, `msymbol()`, `scale()`, `maxes()`, `by()` is drawn. | differs: A-53 |
| T-53.8 | Matrix speed | `t8_matrix.py matrix`, both interpreters: k x k panels on one source, k = 4 to 20, 500 and 20,000 rows, three opens each | `"k": 12, "panels": 132, "rows": 500 ... "median_open_s": 1.582`; `"k": 20, "panels": 380, "rows": 20000 ... "median_open_s": 33.831` | The page's opening time is the cost, and it grows with panels and with panels x rows; Python build and write stay under 8.4 s at 20 variables; a selection redraws in under 80 ms at every size. Proposed threshold: 132 panels (more than 12 variables). | Q-53.2; A-56 |
| T-53.9 | Slice and box counts | `t8_matrix.py shapes`, both interpreters, five opens each | `"kind": "wedges", "n": 2000 ... "median_open_s": 0.0762`; `"kind": "boxes", "n": 10000 ... 0.1836` | No tested count is slow. No slice cap; boxes need no row of their own. | as planned (BR-53.10: no slice cap) |
| T-53.10 | Scheme chain | `t10_chain.py`: 130 SVGs (26 schemes x bar, box, dot, pie, matrix) | box fill `[0.499, 0.498, 0.5, 0.498]`, pie fill `[0.902, 0.9, 0.899, 0.898]` of the p colours (s2color) | Bars at 100% of the p colours. Box fill 50% and pie fill 90% in the 16 colour schemes; 100% in the 9 mono schemes (s1manual, s1mono, s2gmanual, s2manual, s2mono, sj, stmono1, stmono2, stsj). s1rcolor fits neither (it blends toward its black background, bars too). Pie line: width 6.00 in every scheme, in the slice's colour. Box line width varies by scheme (5.17 to 19.01). economist draws no dot guide. Matrix marker radius by scheme in `<T>/t10/chain.json`. | as planned; s1rcolor: A-54 |
| T-53.11 | Words and refusals | Part W | `option \| not allowed` r(198); `variable box not found` r(111) | `gr` and `graph` only. `box`, `hbox`, `pie` have no shortening; `matrix` shortens to `mat`. Overlays are refused as WP-52 found for bar. | differs: A-51 |
| T-53.12 | Click in the browser | `t12_tap.py`, both Bokeh versions | `tap on a wedge selects its rows yes`; `tap on a box selects its rows yes`; `tap on an outside value selects that row yes`; `js errors: 0` | Tap works on wedges, boxes and outside values through the existing wiring. Box select selects boxes, not wedges. Lasso selects neither. | as planned |
| T-53.13 | by() on the four types | Part G | box `by(foreign)`: two panels, value-axis labels on the left panel only; hbox: labels under each panel; matrix `by()`: one matrix per panel | `by(, total)` adds "Total" last; `by(, missing)` adds "(missing)" last; note "Graphs by <label>" bottom left. Matrix under `by(foreign)`: label size 0.0236 of the graph height against 0.0278 without. | as planned |
| T-53.14 | Missing values and `cw` | Part S (`pm`, `mm` missing in different rows) against `count if` | box row counts equal the hand counts in every cell | Box: without `cw` each yvar uses its own non-missing rows; with `cw` only complete rows. `missing` adds the category "." last (in `by()`: "(missing)"). `nofill` drops empty cells; `allcategories` keeps every label. Pie: `missing` adds a slice "." last; `allcategories` is refused on pie, r(198); `cw` on pie could not be told apart in these probes (slices are drawn at whole degrees): left to 53-05 with a probe made for it | as planned |
| T-53.15 | Do the measuring tools read these graphs? | `pairs.py` on four rows; each `svg_truth.py` reader on six SVGs | `pairs.py: works as is on all four`; `twin_mismatch` refuses the pair | `pairs.py` works as it is. No reader reads wedges, boxes as boxes, or matrix cells. The corpus tools write `dash graph box ...` and refuse the pair. | differs: A-55 |

## Measured tables

### test/fixtures/wp53_command_words_truth.json

| Row | Stata |
|---|---|
| `gr box ...`, `graph box ...` | accepted; `gra`, `grap` r(199) |
| prefixes of `box`, `hbox`, `pie` | refused; no shortening |
| `graph mat ...` up to `graph matrix ...` | accepted; `graph m`, `graph ma` refused |
| `... \|\| scatter mpg weight` | r(198) `option \| not allowed` or `\| invalid name` |
| `graph (box price)` | r(111) `variable box not found` |
| box, hbox: no variable r(198); string r(109); `(mean) price` r(111); iweight r(101); four `over()` r(198); two yvars with three `over()` r(198); `over(rep78) over(rep78)` r(5); `over(rep78 foreign)` r(103); `xtitle()` r(198) "xtitle(a) not allowed, xaxis1 does not exist"; a repeated variable r(198); `stack` r(198) | |
| box, hbox: no observations rc 0 "No observations to graph"; `medtype(zz)` rc 0 with a note | |
| pie: one variable rc 0; `over()` with two variables r(198); a negative sum r(459) "sum for a pie wedge is negative"; no observations rc 0 "sum of pie wedges is not positive"; two `over()` r(198); `pie(0, ...)` r(198); `pie(9, ...)` rc 0 with a note; `plabel(1 zz)` r(198); `xtitle()`, `ytitle()` r(198); `allcategories` r(198) | |
| matrix: one variable r(102); `over()` r(198); `xtitle()` r(198); `connect()` r(198); no observations rc 0 (diagonal only); a repeated variable rc 0; `half` with `diagonal()` r(198) | |
| r() after every command | empty |

### test/fixtures/box_stats_truth.json

80 boxes, four weight forms. Every box is explained by `summarize, detail` quartiles and adjacent values at the most extreme rows inside 1.5 IQR; tolerance a quarter pixel of the value axis. Outside counts agree with `count if`. Groups of one row or of equal values: a median line, no rectangle.

### test/fixtures/box_geometry_truth.json

42 graphs. Lengths in box widths unless said.

| Item | Measured |
|---|---|
| Box width, 5 groups, one yvar | 0.101 of the plot width |
| Gap between groups | 1.0 |
| Gap between yvars of one group | 0.33; `boxgap(50)` 0.5 |
| Two `over()` | 2.0 between groups, 4.0 between supergroups; `gap(200)` 2.0 and 5.0 |
| Outer gap | 0.24 to 0.92, by layout (in the fixture per graph) |
| Cap | 0.67 of the box width; `alsize(30)` 0.30; `alsize(0)` none; `capsize(5)` no change |
| Box | a filled rectangle and an outline rectangle |
| Median | a line of the box's width; `medtype(cline)` and `medtype(marker)` in the fixture |
| Outside values | circles written twice (fill, outline); radius 21.74 px (stcolor), 26.35 (s2color) on the default graph size |
| `nooutsides` | adds the note "excludes outside values" |
| `total` | adds "(total)" last |
| hbox | categories top-down |
| Three `over()` | 11 boxes; outer gaps differ left and right |

### test/fixtures/pie_geometry_truth.json

37 graphs.

| Item | Measured |
|---|---|
| Radius | half the plot region's smaller side less 2.2% of the graph height (stcolor 1509.81 px of 3240; s2color 1074.27 of 2880) |
| Centre | the plot region's centre; stcolor's legend at the right moves it left (x at 0.448 of the width with five keys, 0.5 with `legend(off)`); s2color's legend is below |
| First slice | from 90 degrees (twelve o'clock), clockwise; `noclockwise` counter-clockwise from 90 |
| `angle0(45)` | from 45; `angle0(400)` from 40 (mod 360) |
| Order | variable or category order; `sort` ascending by size; `sort descending` |
| Slice | path `M cx cy L x y A r r 0 large sweep x y Z`, written three times; line width 6.0 in the slice's own colour; `line(lcolor(black) lwidth(thick))` 51.84 |
| `pie(1, explode)` | the slice moves 3.8 units along its mid-angle and every radius shrinks by the same; one unit is 1% of the unexploded diameter (30.19 px); `explode(10)` 301.9 px |
| `plabel(_all ...)` | centred at about two thirds of the radius on the slice's mid-angle (0.646 to 0.680, text baseline included); `gap(10)` adds 0.2 of the radius (one unit = 1% of the diameter); size 89.94 px (legend text 112.56) |
| `plabel()` texts | `percent` "2.899%", `sum` "2", `name` the key, a string as given |
| `ptext(angle radius "t")` | radius in units of 1% of the diameter: `ptext(90 40)` at 0.774 of the radius (baseline included), `ptext(0 20)` at 0.40 |
| `missing` | a slice "." last |
| Weights | aw and fw change the sums as expected |
| `by(foreign)` | two pies, radius 0.302 of the graph height, one legend at the right with all five keys (the sample's categories; `allcategories` is refused, r(198)); `by(, total)` adds "Total" (radius 0.171, three panels in a 2 x 2 grid) |
| `title()`, `note()` | shrink the plot region; the radius rule holds (1347.30 px) |

### test/fixtures/matrix_layout_truth.json

29 graphs.

| Item | Measured |
|---|---|
| Cells | k x k stroked rectangles touching each other, all the same size (3 variables, stcolor: 1505.9 x 872.4 px); the diagonal cells hold the variable label, broken into lines at spaces |
| Axes | drawn on alternating outer sides: for 3 variables, row 1 at the right, row 2 at the left, row 3 at the right; column 1 at the bottom, column 2 at the top, column 3 at the bottom |
| `half` | lower triangle only; all axes at the left and bottom; `half` with k variables is scaled as a full matrix of k-1 |
| Label size / graph height by k | 2: .02953; 3: .02776; 4: .02693; 6: .01792; 8: .01344; 12: .00896 (from 6 up: 0.1075 / k); diagonal text 1.2 times the tick-label size |
| Marker radius | 0.2204 of the tick-label size at every k (stcolor 3 variables: 19.74 px outline, 23.63 fill) |
| `scale(1.5)`, `iscale(*1.5)` | the same picture: sizes x 1.5; `iscale(1.5)` sets the size itself (168.75 px) |
| `diagonal("a" "b" "c")` | replaces the labels; `diagopts(size(large))` 126.06 px |
| `maxes(ylabel(, grid))` | grid lines in every cell (22 more lines) |
| Missing values | each panel uses the rows complete for its own two variables |
| Weights | aw sizes the markers |
| No observations | the diagonal labels alone, rc 0 |
| `by(foreign)` | one matrix per panel, one note |
| 12 variables | 9,658 markers; 168 cells of 410 x 240 px |

### Option fixtures (part O)

38,619 probes (32,358 + 1,505 + 4,756), SVG compared byte for byte with the plain command's. `<T>/gfo/review.txt` lists 513 rows for a human eye (a clashing prefix, a minimum found by return code only, or a minimum that differs from the help's: 23 rows).

| Fixture | Family | Options taken | Names refused | Sub-option tables | Value form not found |
|---|---|---|---|---|---|
| `box_options_truth.json` | box | 98 | 156 | 9 | 28 |
| `box_options_truth.json` | hbox | 98 | 156 | 9 | 28 |
| `pie_options_truth.json` | pie | 48 | 212 | 5 | 4 |
| `matrix_options_truth.json` | matrix | 130 | 133 | 3 | 13 |

### Speed (T-53.8, T-53.9)

Matrix, median seconds to open in headless Chrome (Bokeh 3.9 / 3.8), and Python seconds to build + write (3.9):

| Variables | Panels | 500 rows: open | 20,000 rows: open | build + write |
|---|---|---|---|---|
| 4 | 12 | 0.14 / 0.14 | 0.80 / 0.84 | 0.4 |
| 8 | 56 | 0.48 / 0.48 | 3.5 / 3.6 | 1.3 |
| 12 | 132 | 1.6 / 1.6 | 8.8 / 9.0 | 3.0 |
| 16 | 240 | 5.2 / 5.3 | 18.0 / 19.0 | 5.3 |
| 20 | 380 | 12.9 / 13.2 | 33.8 / 35.4 | 8.3 |

Redraw after selecting a tenth of the rows: 13 to 76 ms at every size. Page size: 1.3 MB (4 variables, 500 rows) to 7.0 MB (20 variables, 20,000 rows).

Shapes, median seconds to open (3.9 / 3.8): wedges 10: 0.05; 500: 0.06; 2,000: 0.08 / 0.07. Boxes 100: 0.06; 2,000: 0.09; 10,000: 0.18 / 0.19.

## Proposed amendments

| # | The outline said | Measured | Proposal |
|---|---|---|---|
| A-51 | PD-52.17: the four words have no shortening | `graph mat` to `graph matri` are accepted by Stata | `dash mat` ... `dash matrix` accepted; `box`, `hbox`, `pie` in full only |
| A-52 | TR-53.10: `_dash_graph` posts the r() results T-53.3 records | none of the four leaves any | `r(filename)` only |
| A-53 | [S] A.5: `half` gives r(198) | only with `diagonal()` | dash refuses `half` with `diagonal()` in Stata's words, r(198), and draws `half` otherwise |
| A-54 | M14: scheme entries read under all 26 schemes | s1rcolor's fills fit no intensity of its p colours (blended toward the black background, bars included) | 53-02 measures s1rcolor's fills directly from its SVGs and records them as that scheme's entries |
| A-55 | G1 / D96 named owners for bar pairs only | no reader of boxes, wedges or matrix cells; the corpus tools refuse the pair | `svg_truth.py` readers: 53-03 (boxes), 53-05 (wedges), 53-07 (cells); corpus tools: 53-04 (box, hbox), 53-05 (pie), 53-07 (matrix) |
| A-57 | TR-53.4 assumed slice angles are the shares | every slice edge in Stata's SVG is at a whole degree (rep78 counts 2, 8, 30, 18, 11 of 69 are drawn as 10, 42, 157, 94, 57 degrees) | dash draws the exact shares; the difference is at most half a degree (D89) and the trial record says so |
| A-56 | TR-53.7: WP-52 created the soft-cap row `matrix_panels` | `dash.ado` has `local warn bar_shapes:10000:1000000` only | 53-07 adds the row `matrix_panels` with the threshold T-53.8 gives |

## Rulings asked

| Q | Question | What the trials found | Proposal |
|---|---|---|---|
| Q-53.1 | Is a documented difference acceptable if Stata's weighted quartile rule cannot be matched? | It is matched exactly for no weight, aw, fw and pw, by the page's own functions. | Moot; no ruling needed. |
| Q-53.2 | Large matrix: warn but draw, or a lighter recipe above the threshold? | Opening, not building, is slow: 12 variables open in 1.6 s at 500 rows and 8.8 s at 20,000; 20 variables in 13 s and 34 s. Selection stays fast. The panels in the trial already carry no per-panel tools. | Warn but draw. `matrix_panels` at 132 (more than 12 variables). The threshold counts panels only; rows also slow the page (panels x rows), which the note does not measure. |
| Q-53.3 | May `dash_agg_shapes` return a second table (outside values)? | A tap on an outside-value marker drawn from its own table selects that row (T-53.12); Stata draws outside values as separate markers. | Yes. |
| Q-53.4 | Are the matrix scheme entries read under all 26 schemes? | The matrix marker's colour and size differ by scheme (radius 13.36 to 25.22 px; `<T>/t10/chain.json`). | Yes, read under all 26. |
| Q-53.5 | Any dash-only extras in this WP? | Nothing in the trials calls for one. | None. |
| Q-53.6 | Under a filter, do the pie's colours and legend keep the unfiltered categories? | Stata's `by()` legend keeps every category of the sample, also for a panel that lacks some. | Yes, as PD-52.11 for bars; a slice at zero keeps its key. |
| (new) | A-51: accept `dash mat` to `dash matri`? | Stata accepts them. | Yes. |
| (new) | A-57: whole-degree slices. | Stata rounds each slice to a whole degree. | Draw exact shares (D89). |

## Files

- `scripts/extract_graph_family53_truth.do` (parts W, O, S, G; `GF_ONLY` picks parts)
- `test/fixtures/wp53_command_words_truth.json`, `box_stats_truth.json`, `box_geometry_truth.json`, `pie_geometry_truth.json`, `matrix_layout_truth.json`, `box_options_truth.json`, `pie_options_truth.json`, `matrix_options_truth.json`
- `<T>/gf`, `<T>/gfo` (logs and SVGs), `<T>/t1`, `<T>/t8`, `<T>/t9`, `<T>/t10`, `<T>/t12`, `<T>/t15`

## Rulings given (09dec2026)

| # | Ruling |
|---|---|
| D104 | Q-53.2: warn but draw; `matrix_panels` at 132 panels. |
| D105 | Q-53.3: a second table of outside values from `dash_agg_shapes` for kind `box` (option A of three: second table; separate function; show or hide data rows). |
| D106 | Q-53.4: matrix scheme entries read under all 26 schemes. |
| D107 | Q-53.5: no dash-only extras.  Q-53.6: a filtered pie keeps the unfiltered categories' colours and keys. |
| D108 | A-51: `dash mat` to `dash matrix` accepted. |
| D109 | A-53: `half` refused only with `diagonal()`. |
| D110 | A-57: exact shares, not whole degrees. |

