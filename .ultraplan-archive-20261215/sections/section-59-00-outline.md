# WP-59 outline: Bokeh-only graph types

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

> Read `index.md`, "Phase 4 review (24nov2026)", first: it amends this file where they differ.

> Version at close: 0.9.0 · Depends on: WP-58 closed · Risk: red · Planned sections: 10 · Subset tested in a notebook: `treemap`, `heatmap` (in headless Chrome on the saved page: `hexbin` recount and click, `violin` under a filter, `parallel` selection through its vertex layer)

## Overview

After WP-58 dash draws every Stata graph command in the plan.  This WP adds fourteen graph types Stata does not have (PRD section 4, row 59): `hexbin` (also typed `sunflower`, M20), `heatmap`, `ridgeline`, `violin`, `ellipse`, `strip`, `stackarea`, `streamgraph`, `donut`, `radialbar`, `treemap`, `waterfall`, `candlestick`, `parallel`.

Each is typed Stata-style, `dash <type> varlist [if] [in] [weight], options`, with dash's standard graph options (M18); each is its own first word, never an option on a Stata type (M18); none can be overlaid with other plots and each takes by() (M9).  Each takes its colours, fonts and sizes from the active scheme (M14), follows Stata's missing-value conventions and return codes (M18), warns but draws above a measured size (M12), and is drawn from data, so dash computes it and recomputes it under a filter (M8); on a saved page W0 decides per aggregated type between a recount and the "not updated" mark (A-11, Q-59.3).

The code goes in the extras file set `_dash_extra.ado`, `dash_extra.mata`, `dash_render_extra.py` (PD-52.2 as A-28 amends it), which this WP creates in its first building section (59-02).  `dash_render_extra.py` is a new renderer part: a row `extra` in `_DASH_RENDER_PARTS` (`dash_render.py`) after `cmd`.  It runs in the renderer's one namespace, so it calls the earlier parts' functions by name; there is no sibling loader, registry, `host` or `host.siblings`.  Each type's internal key is its own name (PD-52.1).

**Nothing here is measured against Stata**: there is no Stata picture.  The syntax, option names and defaults below are proposals for the maintainer to approve at W0 (Q-59.1); the Bokeh facts are from [B], where nothing was drawn in a browser ([B] 15).  [B] did not research heatmap (the topic was closed when the research ran): W0 researches and tries it (T-59.2), and this outline asserts nothing about its Bokeh API beyond the direction given there.

Per [B] 13 and 14, no type below needs Bokeh 3.9 or an optional package: all models exist in 3.8, and densities, hex binning and the treemap layout are computed with numpy.  M17 and M21 come into play only if W0 finds otherwise (heatmap is the open case); a type that needs 3.9 has that floor in the `minimum Bokeh` column of its row in `tables/first_words.tsv`, checked where the word is routed (A-24 as A-28 and A-30 amend it).  Where a type is recounted in a saved page, the arithmetic named here is page JavaScript, not numpy (see "Filters" below).

## Commands and types

| Typed | Key | Who computes | How it is drawn ([B]) | Results left (proposed) | Hardest part |
|---|---|---|---|---|---|
| `dash hexbin y x`, `dash sunflower y x` | `hexbin` (both words) | dash | `hex_tile`, one row per hexagon; dash bins with `cartesian_to_axial` + `np.unique` | r(N), r(n_bins), r(binwidth), r(max) | hexagon shape under unequal axis units ([B] 6) |
| `dash heatmap [z] y x` | `heatmap` | dash | to research (T-59.2): rectangles on two category or binned axes, colour mapper, colour bar | r(N), r(n_cells) | not researched; the category axis (PD-52.8) |
| `dash ridgeline varlist, over()` | `ridgeline` | dash | `patches`, one row per ridge, numeric coordinates | r(N), r(bwidth), r(n_groups) | overlap and draw order |
| `dash violin varlist, over()` | `violin` | dash | `patches` (mirrored density) + `segment`/`scatter` inner box | r(N), r(bwidth), r(n_groups) | scaling of widths between groups |
| `dash ellipse y x` | `ellipse` | dash | parametric polygon in `patches`, one row per group; optional scatter | r(N), r(level) | which quantile defines the ellipse |
| `dash strip varlist, over()` | `strip` | dash | `scatter` with offsets computed in Python (seeded) | r(N) | stable jitter under filters |
| `dash stackarea yvars x` | `stackarea` | dash | one `varea` per series + invisible `line` per series for hover | r(N), r(k) | hover and selection on areas |
| `dash streamgraph yvars x` | `streamgraph` | dash | as stackarea with a computed baseline | r(N), r(k) | baseline and smoothing |
| `dash donut ...` (graph pie's three forms) | `donut` | dash | `annular_wedge`, one row per slice; square frame | r(N) | sharing WP-53's pie arithmetic across file sets |
| `dash radialbar [(stat)] y, over()` | `radialbar` | dash | `annular_wedge` bars, hand-drawn rings and rotated `text` | r(N), r(k) | hand-drawn radial axis |
| `dash treemap [(stat)] y, over()` | `treemap` | dash | `quad`, one row per rectangle, squarified layout; `text` | r(N), r(k) | labels that fit their rectangle |
| `dash waterfall [(stat)] y, over()` | `waterfall` | dash | `quad` per step + `segment` connectors | r(N), r(total) | totals and negative steps |
| `dash candlestick open high low close [t]` | `candlestick` | dash (no aggregation) | `segment` wick + `vbar` body, one row per period | r(N) | gaps for non-trading days |
| `dash parallel varlist` | `parallel` | dash (rescaling) | `multi_line`, one row per observation; invisible vertex `scatter` | r(N), r(k) | box selection ([B] 9) |

### Rules common to all fourteen (proposed once, not repeated per type)

- **Standard options:** titles, `scheme()`, `name()`, `saving()`, `nodraw`, sizes, regions, `legend()`, axis options where the type has axes, `by()`, `table`, `hover()` (PD-52.7).
- **Missing values:** a row with a missing value in any variable the type reads is left out; a group whose rows are all left out is not drawn; `missing` keeps a missing `over()` category as its own group (M18, DISCOVERY 4 batch 2).
- **Return codes:** 198 for a syntax error or bad option value, 111 variable not found, 109 a string variable where a number is needed, 102/103 too few or too many variables, 101 a weight type the type does not take, 2000 no observations, each with a one-line message in Stata's wording for the same fault.
- **Overlay:** `||` or a parenthesised plot group is refused, r(198) (M9).
- **by():** one panel per group, each computed from its own rows, through the existing by() grid (M9).
- **Filters:** a saved page recounts through page JavaScript, with the structure kept (bins, grid, categories) and the cue of PD-52.11; the build calls the same JavaScript through the engine (`_dash_js`), so first draw and recount are one code with no Python twin, and the recount attaches to the page's one filter callback (`_dash_filter_callback`) (A-32).  W0 decides per aggregated type between that recount and the "not updated" mark (A-11, Q-59.3).  Wherever a table below says "computed in Python" or names numpy, that holds for a type marked "not updated" and for a type that is a view over rows; a recounted type has that arithmetic in page JavaScript.
- **Click:** a tap on a shape selects its member rows (PD-52.10); nothing is filtered (M10).
- **Hover on aggregated shapes:** group label, the statistic with its name, row count (M11).  `table` lists one row per drawn shape.
- **Scheme (M14):** series colours from `color p#` through `default_color(index, plot_type)`; background, fonts, title, axis, legend and grid as any dash figure; the type-specific entries are named per type and approved at W0 (T-59.5).

### hexbin (and sunflower)

| | Proposed |
|---|---|
| Syntax | `dash hexbin yvar xvar [if] [in] [fweight aweight] [, options]`; `dash sunflower` is the same command |
| Own options | `binwidth(#)` hexagon width in x units (name as Stata's sunflower; default so that about 30 fit across x, to settle at W0); `binar(#)` hexagon aspect (default: regular on screen at the drawn size); `orientation(pointytop\|flattop)`; `statistic(stat zvar)` colour by a statistic of a third variable instead of the count; `mincount(#)` (1); the colour-key options dash already has for `colorvar()` (levels, cuts, colours, `zlabel()`, `ztitle()`, `clegend()`) |
| Drawn with | `hex_tile` on axial `q`, `r`; `LinearColorMapper` + colour bar ([B] 6); centre x, y columns for hover |
| Hover / selection | count (or statistic with its name), centre, rows; tap and box select, no lasso ([B] 0) |
| Filters / by() | recount with the hexagon grid kept |
| Scheme | the ramp `colorvar()` uses; outline from the scheme's bar outline entries |
| Cap / needs | soft cap on hexagons (estimate 10,000-20,000, [B] 12; measure); Bokeh 3.8; no package (dash bins itself, [B] 0 item 2) |

Petal options of Stata's sunflower (`light()`, `dark()`, `petalweight()` and the like) have no meaning for hexagons.  Q-59.2 asks whether they are accepted with a note or refused.  The petal picture is not drawn (PRD section 7).

### heatmap

| | Proposed (API to be researched at W0) |
|---|---|
| Syntax | `dash heatmap [zvar] yvar xvar [if] [in] [fweight aweight] [, options]` |
| Own options | `statistic(stat)` cell statistic (count without zvar, mean with); `xbins(#)`, `ybins(#)` for a continuous axis; `xdiscrete`, `ydiscrete` one cell per distinct value; `values` prints the statistic in each cell; `missing`; the colour-key options as hexbin |
| Drawn with | rectangles, one row per cell, a colour mapper and a colour bar; reuse of dash's existing colour-key code for `colorvar()` and contour: all to be confirmed by T-59.2 |
| Hover / selection | cell labels, statistic with its name, rows; selection as the rectangle glyph allows (T-59.2) |
| Filters / by() | recount with the cells kept |
| Scheme | as hexbin |
| Cap / needs | soft cap on cells (measure); Bokeh version and packages unknown until T-59.2 |

heatmap is never a twoway plot type or a twoway gap (R14); it exists only as this type.

### ridgeline and violin

| | ridgeline | violin |
|---|---|---|
| Syntax | `dash ridgeline varname [if] [in] [fweight aweight], over(groupvar) [options]`; or `dash ridgeline varlist` (one ridge per variable) | `dash violin varlist [if] [in] [fweight aweight] [, over(groupvar) options]` |
| Own options | `overlap(#)` height of a ridge in rows (default 1.5, to settle); `kernel()`, `bwidth()`, `n()` as kdensity; `common` one bandwidth for all groups; `descending`, `sort(stat)`; `missing` | `kernel()`, `bwidth()`, `n()`; `scale(area\|count\|width)`; `horizontal`; `nobox`, `nomedian`; `side(both\|left\|right)`; `missing` |
| Drawn with | `patches`, one row per ridge, numeric y = row position + scaled density, drawn back to front ([B] 3) | `patches` mirrored polygon, one row per group; inner box by `segment`, median by `scatter` |
| Hover / selection | group, n, bandwidth, median; tap, box and lasso select the group's rows | as ridgeline, plus quartiles (M11's box list) |
| Filters / by() | density recomputed, grid kept (as kdensity's cue kind `"grid"`) | same |
| Scheme | fills as twoway area reads them; outline `linewidth p` | fill as area; inner box from the box entries WP-53 added |
| Cap / needs | soft cap on groups; 3.8; numpy kernels (as `map_kdensity`) | same |

Both reuse dash's existing kernel density code and its bandwidth rule ([C] 3.4), so a ridge equals what `dash kdensity` draws for the same rows.

### ellipse and strip

| | ellipse | strip |
|---|---|---|
| Syntax | `dash ellipse yvar xvar [if] [in] [fweight aweight] [, over(groupvar) options]` | `dash strip varlist [if] [in] [, over(groupvar) options]` |
| Own options | `level(#)` (default `c(level)`); `mean` ellipse for the mean instead of the data; `noscatter`; `nofill`; `n(#)` vertices (100) | `jitter(#)`, `jitterseed(#)` (Stata's names); `stack` (dots piled, no randomness); `horizontal`; `mean`, `median` marks; `missing` |
| Drawn with | parametric polygon from the covariance, in `patches`, one row per group; the points as `scatter` beneath; never the `Ellipse` glyph ([B] 3) | `scatter`; offsets computed in Python with the seed, not Bokeh's `jitter` ([B] 1) |
| Hover / selection | ellipse: group, n, level, means; tap, box, lasso select the group's rows.  Points: as twoway scatter | each point is a data row: hover, box and lasso exactly as twoway scatter |
| Filters / by() | recomputed from the rows left | a view over rows; offsets kept |
| Scheme | line and fill as twoway's `ci` look; markers as scatter | markers as scatter |
| Cap / needs | none new; 3.8 | existing marker limits; 3.8 |

### stackarea and streamgraph

| | stackarea | streamgraph |
|---|---|---|
| Syntax | `dash stackarea yvars xvar [if] [in] [, options]`; or `dash stackarea yvar xvar, over(groupvar)` | the same two forms |
| Own options | `percent` (shares of each x total); `sort` (x sorted, default on); `reverse` series order; `missing` | `baseline(silhouette\|wiggle)` (default silhouette, to settle); `smooth`; `sort` |
| Drawn with | one `varea` per series with y1, y2 computed in Python; negatives stacked downward from zero ([B] 2) | the same with the baseline formulas of [B] 2; `smooth` interpolates on a denser grid in Python |
| Hover / selection | an invisible `line` per series with a vertical-line hover: series, x, value, share; areas are not selectable ([B] 0); a tap on an area selects that series' rows (whole-glyph hit) | same |
| Filters / by() | sums recomputed per x; the x grid kept | same; baseline recomputed |
| Scheme | fills as twoway area | same |
| Cap / needs | soft cap on series x points; 3.8 | same |

Repeated x values are summed within a series (a note says so).  Whether a row-level selection layer (invisible vertices, as parallel's) is wanted is Q-59.4.

### donut and radialbar

| | donut | radialbar |
|---|---|---|
| Syntax | graph pie's three forms: `dash donut varlist`, `dash donut varname, over()`, `dash donut, over()`, each with `[if] [in] [weight]` | `dash radialbar [(stat)] yvar [if] [in] [weight], over(catvar) [options]` |
| Own options | every `graph pie` option of WP-53 (`over()`, `sort`, `descending`, `angle0()`, `noclockwise`, `pie()`, `plabel()`, `ptext()`, `missing`) plus `hole(#)` inner radius as a percent of the outer (default 50, to settle) and `total[(text)]` text in the hole | `(stat)` as graph bar's list (default mean); `inner(#)` (percent, default 30); `group(var)` outer band; `scale(linear\|sqrt\|log)`; `sort`, `descending`; `angle0()`; `missing` |
| Drawn with | `annular_wedge`, one row per slice, angles computed in Python, square frame by `frame_width`/`frame_height` ([B] 4) | `annular_wedge` per bar in equal angular slots; rings by `annulus`/`arc`; labels by rotated `text` |
| Hover / selection | slice label, value with its name, share, rows; tap only ([B] 0) | bar label, statistic, rows; tap only |
| Filters / by() | recount; slices kept | recount; slots kept |
| Scheme | the pie entries WP-53 added (`p#pie`, `intensity pie`, `pieline`) | the bar entries WP-52 added |
| Cap / needs | WP-53's pie cap; 3.8 | soft cap on bars; 3.8 |

### treemap and waterfall

| | treemap | waterfall |
|---|---|---|
| Syntax | `dash treemap [(stat)] varname [if] [in] [weight], over(var) [over(var2)]`; `dash treemap, over(var)` for counts | `dash waterfall [(stat)] yvar [if] [in] [weight], over(stepvar) [options]` |
| Own options | `(stat)` default sum; two `over()` nest; `labels(name\|value\|percent\|none)`; `pad(#)`; `sort` is fixed (largest first); `missing` | `(stat)` default sum; `total[(text)]`, `nototal`; `subtotal(values)`; `sort(#)`; `horizontal`; `noconnect`; `blabel()` as graph bar |
| Drawn with | `quad`, one row per rectangle, squarified layout in Python ([B] 9); `text` labels hidden when the rectangle is too small at the drawn size | `quad` per step from the running total, colour by sign, total bars from zero, `segment` connectors; category axis as PD-52.8 |
| Hover / selection | labels, value with its name, share, rows; tap and box | step, change, running total, rows; tap and box |
| Filters / by() | per Q-59.3: sums and layout recounted by page JavaScript, or the "not updated" mark | recount; steps kept |
| Scheme | `color p#` per top-level group; bar outline entries | bar entries; rise and fall colours from `p1`, `p2`, total `p3` (to settle) |
| Cap / needs | soft cap on rectangles; 3.8 (`quad`, not `Block`, [B] 0 item 7); zero and negative values left out with a note | soft cap on steps; 3.8 |

### candlestick and parallel

| | candlestick | parallel |
|---|---|---|
| Syntax | `dash candlestick open high low close [timevar] [if] [in] [, options]`; the time variable comes from `tsset` when not typed | `dash parallel varlist [if] [in] [, over(groupvar) options]` |
| Own options | `ohlc` (bars with ticks instead of bodies); `nogaps` (periods evenly spaced, dates as tick labels); `barwidth(#)`; `upcolor()`, `downcolor()` | `standardize(range\|z\|none)` (default range); `over()` colours lines by group; `alpha(#)`; `reverse(varlist)`; `order(varlist)` |
| Drawn with | `segment` high-low + `vbar` open-close, one row per period ([B] 9) | `multi_line`, one row per observation; one extra axis per variable; an invisible `scatter` of vertices ([B] 9) |
| Hover / selection | date, open, high, low, close; each period is a data row: tap and box select rows | all variables of the line; tap on a line; box and lasso through the vertices, turned into selected rows by a page script |
| Filters / by() | a view over rows | a view over rows; ranges kept |
| Scheme | up and down from `p1`, `p2` (to settle); bar outline entries | lines as twoway line reads them |
| Cap / needs | existing limits; 3.8 | soft cap on rows x variables (estimate 5,000-10,000 lines, [B] 12; measure); 3.8; no custom Bokeh extension |

r(198) when high is below low or a price is negative is not proposed: such rows are drawn as given.  More than one row per period is refused, r(459) wording to settle (Q-59.1).

## User stories

- **US-59.1** As a dashboard builder, I want to type `dash violin price, over(foreign)` in the style of the Stata commands I know, so that I get graph kinds Stata lacks without learning another syntax.
- **US-59.2** As a dashboard builder, I want these graphs to pick up my scheme, so that a page mixing them with Stata's types looks like one family.
- **US-59.3** As a reader of a dashboard, I want hover text on a hexagon, cell, ridge or rectangle to name its group, value and row count, so that I can read the graph without the data.
- **US-59.4** As a reader of a dashboard, I want a click on a shape to highlight its rows in the page's other graphs, and filters to update these graphs, so that they take part in the page like any other.
- **US-59.5** As a Stata user with existing code, I want `dash sunflower y x` to run and draw a hexbin, so that my sunflower lines give an equivalent picture.
- **US-59.6** As a notebook user, I want `%dash on` to pass these commands through to dash, so that they draw inline.

## Business requirements

- **BR-59.1** Each of the fourteen types (and the word `sunflower`) is a first word of `dash` with the approved syntax, options and defaults (M1, M18, M20).
- **BR-59.2** Each type follows the common rules above for missing values, return codes and messages (M18).
- **BR-59.3** No type can be overlaid; each takes by() (M9).
- **BR-59.4** Each type is recomputed under filters, and a click on a shape highlights its rows; what selection each shape supports is stated in its help entry (M8, M10, PD-52.10).
- **BR-59.5** Hover and `table` follow M11.
- **BR-59.6** Each type reads the active scheme; a change of scheme changes its colours and text as it does a twoway graph's (M14).
- **BR-59.7** Each type warns and draws above its measured cap (M12).
- **BR-59.8** Every type passes on Bokeh 3.8 and 3.9; one that W0 finds to need 3.9 stops on 3.8 with a message saying how to update (M17; the floor is a column of `tables/first_words.tsv`, A-30).
- **BR-59.9** Every type is tested as a saved page; the named subset in a notebook, and in headless Chrome for what only a browser shows (M15, A-26); nothing is built or tested for the served application (A-25).  The everyday run stays under five minutes, with no per-package allowance (M16, U-4, A-27).
- **BR-59.10** Help (one entry per type in `dash.sthlp`), gallery, guide, rewriter, CHANGELOG and one version step before close (M24).  The help never lists heatmap or sunflower as twoway types (R14).

## Technical requirements

- **TR-59.1** Create the extras file set (PD-52.2): `_dash_extra.ado`, `dash_extra.mata` and the renderer part `dash_render_extra.py`, entered as the row `extra` in `_DASH_RENDER_PARTS` (`dash_render.py`) after `cmd` (A-28).  PD-52.3's loader and registration and PD-52.4's served emission are not written.  Add the files to `dash.pkg` (R6 as A-34 restates it); the part is covered by everything that already handles `dash_render_*.py`.
- **TR-59.2** Fifteen rows in `tables/first_words.tsv`, written out by `scripts/gen_tables.py` as `_dash_first_words()` in `dash_parse.mata` (A-30): fourteen types and `sunflower` with key `hexbin`.  Minimum spellings: none (the full word), unless ruled.  The own-option tables of PD-52.7 are rows in `tables/` as well.
- **TR-59.3** Entry program `_dash_extra <key> <rest>`, rclass, modelled on `_dash_graph` as A-31 leaves it (it parses its own grammar, then calls the existing `_dash_plot_*` stages of `dash.ado`): standard options peeled by `_dash_parse_graph_opts` (`dash.ado`), own options by its own `syntax` (PD-52.7), overlay refusal (PD-52.17), results (PD-52.16).
- **TR-59.4** Each type is one plot whose `type` is its key (PD-52.5); mappers `map_<key>` in `dash_render_extra.py`, with the signature every twoway mapper has, found by the drawing code the way WP-54 settles for the commands part (a table read after the twoway tables and `_dash_family_dispatch`, A-29).  There is no `_dash_register_types`.
- **TR-59.5** One row per drawn shape with a `<prefix>_members` column (PD-52.9) for the aggregated types; the category axis of PD-52.8 for violin, strip, ridgeline, waterfall and heatmap's discrete axes.
- **TR-59.6** Reuse by name, in the one namespace (A-28): kernel density and its bandwidth rule (`map_kdensity`, `dash_render_glyphs.py`), the colour-key code of `colorvar()` and contour, `(stat)` from the page's `dash_kpi_of` and `dash_kpi_moments` (which the build's `_kpi_statistic` in `dash_render_renderer.py` already calls through the engine), `dash_agg_shapes` where a type is a bar or pie variant.  donut, radialbar and waterfall need WP-53's and WP-52's shape code, which is in `dash_render_graph.py`, an earlier part: they call it directly (this answers Q-59.5).
- **TR-59.7** Filters: an aggregation kind per aggregated type in the saved page's per-layer config (PD-52.11), written as page JavaScript that the build runs through the engine too (A-32), or the "not updated" mark, per Q-59.3; every script change follows R3.
- **TR-59.8** Soft caps as `warn` rows of `_dash_limit_table` (`dash.ado`; PD-52.12), one per type that needs one, thresholds from T-59.4.
- **TR-59.9** `test/test_wp59_truth.cscript` holds syntax, refusals, return codes and r() results (there is no Stata drawing to compare); no allowance row (A-27); `test/function_test_map.py` entries (R6 as A-34 restates it).

## Planned sections

| Section | Slug | Delivers | Depends on | Risk | Batch |
|---|---|---|---|---|---|
| 59-01 | trial-run-w0 | W0: syntax and option lists put to the maintainer; heatmap research and trial; each type drawn once in headless Chrome on 3.8 and 3.9; caps; scheme entry list | -- | red | 59.0 |
| 59-02 | extras-groundwork | file set (the part `dash_render_extra.py` and its row in `_DASH_RENDER_PARTS`), entry program, common rules (missing, codes, overlay, by), first-word rows | 59-01 | red | 59.1 |
| 59-03 | hexbin-heatmap | hexbin, sunflower, heatmap; colour key reuse | 59-02 | red | 59.2 |
| 59-04 | ridgeline-violin | ridgeline, violin | 59-02 | yellow | 59.2 |
| 59-05 | ellipse-strip | ellipse, strip | 59-02 | yellow | 59.3 |
| 59-06 | stackarea-streamgraph | stackarea, streamgraph | 59-02 | yellow | 59.3 |
| 59-07 | donut-radialbar | donut, radialbar | 59-02 | yellow | 59.4 |
| 59-08 | treemap-waterfall | treemap, waterfall | 59-02 | yellow | 59.4 |
| 59-09 | candlestick-parallel | candlestick, parallel with its vertex selection | 59-02 | red | 59.5 |
| 59-10 | docs-notebook-close | help, rewriter, gallery, guide, version 0.9.0, WE | all | yellow | 59.6 |

Two sections share a batch only if they add no page script in the same batch; `dash_render_extra.py` has one editor per batch, so the second section of a batch is rebased on the first.

## Measurements W0 must make

No Stata picture exists; Stata runs (through `scripts/stata_slot.sh`) are needed only for wording of messages.  Pages are opened by headless Chrome from disk.

- **T-59.1 Each type in a browser.**  Why: [B] drew nothing.  How: one hand-built page per type from [B]'s sketches, on Bokeh 3.8 and 3.9, opened in headless Chrome; record that it draws, that hover and the selection kinds of [B]'s table work, and a screenshot for the maintainer.
- **T-59.2 heatmap research and trial.**  Which Bokeh glyph draws the cells on two category axes, two binned numeric axes, and one of each; whether the numeric-axis-with-labelled-ticks route of PD-52.8 works for it; which colour mapper and colour bar; which hit tests the glyph has; whether dash's colour-key code for `colorvar()` and contour can be called as it is; whether anything differs between 3.8 and 3.9 or needs a package.  How: read the installed Bokeh sources of both versions, then a trial page in headless Chrome.
- **T-59.3 Hexagon shape.**  The `aspect_scale` and size rule that keeps hexagons regular at dash's frame sizes, and what happens on zoom and resize.
- **T-59.4 Caps.**  For each type, page size and opening time at three sizes around [B] 12's estimates, to set `warn` thresholds.
- **T-59.5 Scheme entries.**  For each type, the scheme entries proposed above resolved in stcolor and two contrasting shipped schemes; screenshots for approval.
- **T-59.6 Words for refusals.**  Stata's messages for the common faults (string variable, too few variables, no observations, weights not allowed) from `graph pie`, `graph bar` and `histogram`, to copy.
- **T-59.7 Text fit.**  How treemap labels are hidden when too small, and what happens on resize.
- **T-59.8 Parallel selection.**  That the invisible vertex layer gives box and lasso selection turned into line selection in a saved page.
- **T-59.9** withdrawn (A-28): donut and radialbar call WP-53's and WP-52's shape code by name in the one namespace.
- **T-59.10 Saved-page recomputation cost.**  Script size and build time (through the engine) added per aggregated type if each is recounted in the saved page; input to Q-59.3.
- **T-59.11** withdrawn (A-27): no test-time budget is measured per package.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| Syntax, refusals, codes, messages, r() | cscript | `test_wp59_truth.cscript` | cert, then cert-release |
| Each type's arithmetic (bins, densities, ellipse points, stacks, baselines, angles, layout, running totals, rescaling) | pytest against hand-computed or numpy reference values (a recounted type's page function is called through the engine) | `extra_<type>_cases.json` | everyday |
| Saved page per type: glyphs, one row per shape, hover fields, member rows, table rows, scheme colours | pytest on the built model, looped over a table of types | corpus lines | everyday |
| Missing values, `missing`, empty groups | pytest looped over types | -- | everyday |
| Both Bokeh versions | the same files under `/opt/anaconda3/bin/python3` and `/opt/homebrew/bin/python3.14` | -- | everyday (`make test`) and `test-dev` |
| Page scripts: `hexbin` recount and click, `violin` under a filter, `parallel` vertex selection | headless Chrome on the saved page, files from disk | -- | release |
| Notebook: treemap, heatmap inline | notebook tier | -- | `make test-notebook` |
| Soft-cap notes; scheme loop over 26 schemes | pytest | -- | everyday; batch |
| Looks | screenshots for the maintainer; gallery pages | -- | by hand |

- **Tiers (M16, U-4):** fourteen types fit the everyday run only as looped tests over small data; per-type option sweeps go to the batch tier.  No allowance (A-27).
- **Subset (M15, A-26):** notebook `treemap`, `heatmap`; headless Chrome on the saved page `hexbin`, `violin`, `parallel`.
- **Not written (A-26):** tests of help, CHANGELOG, gallery or guide wording, of file lists, of source text.  A changed behaviour rewrites its existing test.
- **Verify:** each section's verify step runs `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` (A-33).

## Risks and rulings needed

Risks: (1) unapproved syntax built too early: nothing past 59-02 starts before Q-59.1; (2) heatmap unresearched: T-59.2, and it is last in 59-03; (3) page script growth and R3's Chrome reruns: Q-59.3; (4) appearance judged by eye, with no Stata truth: screenshots at W0 and gallery review at close; (5) test time for fourteen types: looped tests; (6) cross-file reuse: settled by A-28 (one namespace), no risk remains.

Rulings needed from the maintainer:

- **Q-59.1 Syntax, option names and defaults of all fourteen types** as tabled above, type by type, including: the variable order of `hexbin`, `heatmap` and `candlestick`; `(stat)` grammar for radialbar, treemap, waterfall; default `binwidth()`, `overlap()`, `hole()`, `inner()`, `baseline()`; which quantile `ellipse` uses; r() names; minimum spellings.
- **Q-59.2 sunflower's own options** under `dash sunflower`: noted and ignored, or refused.
- **Q-59.3 Saved pages under a filter.**  Recount every aggregated type in the page script, or only the cheap ones (hexbin, heatmap, donut, radialbar, waterfall, stackarea) and mark ridgeline, violin, ellipse, treemap and streamgraph "not updated" there.  Each recount is page JavaScript run by the build as well (A-32).
- **Q-59.4 Row selection on areas** (stackarea, streamgraph): series only, or an invisible vertex layer for box select.
- **Q-59.5 Reuse across file sets** (donut from pie, radialbar and waterfall from bar).  Answered by A-28, no ruling needed: the three stay in the extras part and call the families part's code by name.
- **Q-59.6 Colours with meaning** (waterfall rise/fall, candlestick up/down): scheme `p1`/`p2`, or fixed green/red with options.

## Not in this WP

- `network`, `map`, tiles, interaction tools, optional packages: WP-60.
- Stata's petal sunflower picture (PRD section 7).
- Any of these types as an option on a Stata type, or overlaid with other plots (M18, M9).
- twoway contour's behaviour and the existing colour-key options: read, not changed.
- Community commands of the same names (`violinplot`, `heatplot` and the like) and their option lists (M25).

## Notes

- to confirm at execution: `tables/first_words.tsv`, `dash_render_graph.py`, `dash_render_cmd.py`, `_dash_graph`, `_dash_family_dispatch` and `dash_agg_shapes` do not exist at `a744871a`; WP-52 to WP-54 create them, and TR-59.3, TR-59.4 and TR-59.6 are read against them at W0.
- to confirm at execution: how the drawing code finds the extras part's mappers (TR-59.4) follows what WP-54 builds for the commands part; the index names only the families' table.
- to confirm at execution: `dash kdensity`'s existing recount under a filter (cue kind `"grid"`) is the starting point for ridgeline and violin if Q-59.3 rules a recount for them.

## Deferred until the served application returns

- Served emission of the extras part.
- Served recompute, in a Python callback, of every aggregated type (hexbin, heatmap, ridgeline, violin, ellipse, stackarea, streamgraph, donut, radialbar, treemap, waterfall).
- hexbin: the colour mapper's top reset after a served recount.
- parallel: box and lasso selection through the vertex layer by a served callback.
- Served tests: `hexbin` recount and click, `violin` recompute, `parallel` selection.
