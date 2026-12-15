# Trial run 59 (section 59-01)

15dec2026; base `e5539b51` (branch `wp57`, WP-58 closed at 0.8.0); trial folder `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial59/` (`<T>`): `build.py` writes one hand-built Bokeh page a type, `probe.py` opens each in headless Chrome from disk.

Scope: the fourteen graph types Stata does not have (`.ultraplan/sections/section-59-00-outline.md`): hexbin (and the word sunflower), heatmap, ridgeline, violin, ellipse, strip, stackarea, streamgraph, donut, radialbar, treemap, waterfall, candlestick, parallel.  There is no Stata picture to compare with; what is measured is Bokeh in a browser and Stata's words for refusals.

## Environment

| Item | Value |
|---|---|
| Stata | 19.5, console binary (messages only) |
| Python and Bokeh | Python 3.14 with Bokeh 3.9.0; Python 3.13 with Bokeh 3.8.0 |
| Chrome | headless, pages opened from disk (`scripts/corpus/dash_run.CorpusProbe`) |
| Data | drawn in numpy with seed 59; nothing fetched |
| W0 | `test/test_wp59_truth.cscript` made from the template, block 100 of the runner, a shard row; CHANGELOG opens 0.9.0 |

## The finding

Every type draws on Bokeh 3.8 and on 3.9 with glyphs both versions have, with no optional package and no custom Bokeh extension (T-59.1; pictures `<T>/pages39/sheet_a.png`, `sheet_b.png`).  No type needs a Bokeh floor above 3.8 (BR-59.8).

Hit tests, asked of each glyph in the browser at a point inside its first shape (the same answers on 3.8 and 3.9):

| Type | Glyph | Point (hover, tap) | Box select | Lasso |
|---|---|---|---|---|
| hexbin | `hex_tile` | yes | yes | no |
| heatmap | `rect` | yes | yes | no |
| ridgeline, violin, ellipse | `patches` | yes | yes, a shape wholly inside the box | yes, a shape wholly inside |
| strip | `scatter` | yes | yes | yes |
| stackarea, streamgraph | `varea` | yes (the whole area) | no | no |
| donut, radialbar | `annular_wedge` | yes | no | no |
| treemap, waterfall | `quad` | yes | yes | no |
| candlestick | `vbar` (+ `segment`) | yes | yes | no |
| parallel | `multi_line` | yes | no | no |
| parallel's vertices | `scatter`, not painted | yes | yes | yes |

## Answers

- **T-59.2 heatmap.**  `rect` (centre, width, height), one row a cell, a `LinearColorMapper` and a `ColorBar`: the same pieces dash's `colorvar()` key uses.  It draws on two numeric binned axes and on two category axes (`FactorRange`); dash's own category axis (a numeric axis with labelled ticks, PD-52.8) fits the first form, so heatmap needs no factor range.  Printed cell values are a `text` glyph on the same source.  Nothing differs between 3.8 and 3.9; no package.
- **T-59.3 hexagon shape.**  Bokeh's pointy-top rule multiplies x by `aspect_scale`, so `size` is in y units.  Hexagons are regular on screen when `aspect_scale` = (y units a pixel) / (x units a pixel), which needs the frame's size in pixels: the figure is given `frame_width` and `frame_height`.  A hexagon's centre is x = size * sqrt(3) * (q + r/2) / aspect_scale, y = -1.5 * size * r.  After a zoom of one axis alone the hexagons stretch with the axes, as any glyph in data units does.
- **T-59.4 sizes** (Bokeh 3.9, the page with BokehJS inline is 1.27 MB empty; time until the document is idle):

  | Rows | strip | ellipse with its points | treemap (rows/20 rectangles) | parallel (5 variables) |
  |---|---|---|---|---|
  | 5,000 | 1.37 MB, 0.12 s | 1.54 MB, 0.12 s | 1.29 MB | 2.09 MB, 0.13 s |
  | 20,000 | 1.68 MB, 0.16 s | 2.29 MB, 0.17 s | 1.35 MB | 4.54 MB, 0.25 s |
  | 100,000 | 3.30 MB, 0.41 s | 6.29 MB, 0.45 s | 1.68 MB, 0.12 s (5,000 rectangles) | 17.6 MB, 0.79 s |

  The aggregated types (hexbin, heatmap, ridgeline, violin, stackarea, streamgraph, donut, radialbar, waterfall) do not grow with the rows.  Proposed `warn` rows: hexagons, cells, rectangles and bars 10,000 (as `bar_shapes`); parallel 20,000 lines; strip and candlestick under the existing marker limits.
- **T-59.6 Stata's words** (`<T>/words/w.log`): a string variable r(109) "string variables not allowed in varlist;" then "make is a string variable"; no variable r(100) "varlist required" (histogram), r(198) "graph specification required" (graph pie, graph bar), r(102) "too few variables specified", r(103) "too many variables specified"; no observations r(2000) "no observations"; a weight not taken r(101) "pweights not allowed"; a variable not found r(111) "variable nosuch not found"; an unknown option r(198) "option nosuchoption not allowed"; a plot after `||` r(198) "| invalid name"; no time variable r(111) "time variable not set, use tsset varname ...".  `sunflower` takes `binwidth(-1)` and its petal options with rc 0 and prints a table of bins.
- **T-59.7 text fit.**  Treemap labels are drawn only in rectangles larger than their text at the drawn size (the trial hides those under 12 x 6 of 100 units); the rule needs the text's size in pixels, which the page has, so the hiding is a page rule that follows a resize.
- **T-59.8 parallel selection.**  The lines answer a tap but no box or lasso; an unpainted `scatter` of the vertices on the same axes answers all three.  A page script turns the selected vertices into selected lines (to write in 59-09).
- **T-59.10 cost of a recount.**  Each aggregated type's arithmetic is short (bins by rounding, sums by group, a kernel sum over a grid, a 2 x 2 covariance, the squarified layout in about 40 lines).  Not measured as script bytes: nothing is written yet.

## Found on the way

- A figure given `frame_width`/`frame_height` must not also be given `width`/`height`.
- `patches` answers a box or lasso only for a shape wholly inside it.
- The gallery lays a graph wider than half a page under Stata's picture (`STACKED_PAGES`, WP-58); these types have no Stata picture, so their gallery pages need a form of their own (59-10).

## Proposed amendments

- **A-93.**  heatmap is drawn with `rect` on dash's numeric axes with labelled ticks; no factor range.
- **A-94.**  hexbin's figure is sized by its frame, and its hexagons are regular at the size drawn; `binar()` is not built (a hexagon's shape is not the user's to set).
- **A-95.**  The refusals' words and codes are Stata's as measured above, the varlist ones from `histogram` and `sunflower`.
- **A-96.**  Soft caps as proposed under T-59.4.
- **A-97.**  59-02 (the file set, the entry program, the common rules) is built before the rulings below; nothing past it is.

## Rulings asked

- **Q-59.1 Syntax, option names and defaults**: the outline's tables as they stand, with these defaults: `binwidth()` a thirtieth of x's range; heatmap bins a variable of more than 20 distinct values into 10 and gives every other variable a cell a value; `overlap(1.5)`; violin `scale(area)`; ellipse the data ellipse at `c(level)` (chi-squared with 2 degrees of freedom); `baseline(silhouette)`; `hole(50)`; `inner(30)`; parallel `standardize(range)`; the r() names of the outline's table; no short spellings.
- **Q-59.2 sunflower's petal options under `dash sunflower`**: taken and named in a note (recommended, so an existing sunflower line runs), or refused.
- **Q-59.3 Under a filter**: every aggregated type counted again in the page (recommended, as D113 rules for WP-54's commands), or only the cheap ones with the rest kept and marked.
- **Q-59.4 Selection on stackarea and streamgraph**: a tap selects a series' rows and nothing more (recommended), or an unpainted vertex layer for box select.
- **Q-59.6 Colours with meaning** (waterfall's rise and fall, candlestick's up and down): green and red with options to change them (recommended), or the scheme's `p1` and `p2`.

## Not done in this trial

- T-59.5 (scheme entries resolved under three schemes): the types are not built, so there is nothing to draw under a scheme; each building section shows its type under stcolor and two others.
- Zoom and resize behaviour was not exercised by hand.

## Files

- `<T>/build.py`, `<T>/probe.py`; pages `<T>/pages39/`, `<T>/pages38/` with `report.json`; sizes `<T>/cap5000/`, `cap20000/`, `cap100000/`; Stata's words `<T>/words/w.do`, `w.log`.

## Groundwork (section 59-02, 15dec2026)

Built before the rulings, as A-97 proposes: `_dash_extra.ado` (the entry program `_dash_extra` and the guard of its Mata library), `dash_extra.mata`, the renderer part `dash_render_extra.py` (row `extra` after `cmd`; its table is read after the command forms'), fifteen rows of `tables/first_words.tsv`, none routed.  `sunflower` has its own key in the table, which takes a key once, and `_dash_extra_type()` makes it hexbin.  A type's grammar gets Stata's words and codes for a string variable, too few or too many variables, a variable not found and a weight not taken from `-syntax-`; the rule for missing values and "no observations" is written with the first type (59-03).  Truth block S02 (Q5902-1 to -3).

## Rulings (15dec2026)

- **D135 (Q-59.1).** The syntax, options and defaults stand as proposed, full words only, with one change: heatmap is `dash heatmap y x [z]`, the value last.
- **D136 (Q-59.2).** `dash sunflower` takes sunflower's petal options and says in a note that each is not drawn.
- **D137 (Q-59.3).** Every aggregated type is counted again in the page under a filter.
- **D138 (Q-59.4).** On stackarea and streamgraph a click selects a series' rows; box and lasso select nothing there, and the help says so.
- **D139 (Q-59.6).** No graph has red and green as default colours.  A default colour dash picks itself must be told apart by every viewer whatever their colour vision: waterfall's rise and fall and candlestick's up and down are blue `#0072B2` and orange `#E69F00` (the Okabe-Ito pair), with options to change them.
