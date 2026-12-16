# WP-53 outline: `box`, `hbox`, `pie`, `matrix`; family scheme entries

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

> Read `index.md`, "Phase 4 review (24nov2026)", first: it amends this file where they differ.

> Version at close: 0.3.0 · Depends on: WP-52 closed · Risk: red · Planned sections: 9 · Subset tested in a notebook: `dash pie` with `over()` (inline)

Sources: [S] = `../research/stata-commands.md`, [B] = `../research/bokeh.md`, [C] = `../research/codebase.md`.  Everything WP-52's trial run (`../research/trial-run-52.md`) measured overrides these where they differ; this outline is re-read against it when the WP is expanded.

## Overview

After WP-52, dash draws `graph bar`, `hbar` and `graph dot` through the family file set (`_dash_graph.ado`, `dash_graph.mata` and the renderer part `dash_render_graph.py`, A-28), the first-word table (`tables/first_words.tsv`, A-30), the shape rule `dash_agg_shapes` (page JavaScript, run by the build through the engine and by the page under a filter, A-32) with kinds `bar` and `dot`, the click, hover, table and filter machinery for aggregated shapes, and the bar and dot scheme entries of the default scheme only.

Still missing: Stata's box plots, pie charts and scatterplot matrices, and the family scheme entries of the other 25 shipped schemes.  A user who types `dash box`, `dash hbox`, `dash pie` or `dash matrix` is told the word is not a twoway plot type.

After WP-53 the four words are first words of `dash` (M1).  Each draws Stata's picture, measured with image pairs under all 26 shipped schemes (M6, M14); takes every option Stata takes (M5); gives Stata's return codes and messages (M7); works under `by()` (M9); refuses overlays (M9, PD-52.17).  Boxes and slices are clicked to highlight their rows elsewhere (M10); the matrix brushes across all its panels because every panel reads one data source ([B] 5).  `graph bar`, `hbar` and `graph dot` gain the other 25 schemes' entries.  `dash graph box`, `dash graph pie` and `dash graph matrix` stay refused (M2).

## Commands and types

| Typed | Key (PD-52.1) | Who computes | How it is drawn | Results left behind | Hardest part |
|---|---|---|---|---|---|
| `dash box yvars [if] [in] [weight] [, options]` | `gbox` | dash; re-computed under filters (M8) | Shape engine kind `box`: one row per box (quartiles, median, adjacent values, row count, member row ids); box as a quad, whiskers and caps as segments, median as a segment or a marker ([B] 3: segments, not Bokeh's `Whisker`); outside values as a second table with one row per data row; WP-52's category axis (PD-52.8) and `over()` grammar | Not stated in [S]: measured (T-53.3) | The quartile and adjacent-value rule under each weight type ([S] A.3 marks it "known, measure"); box, group and outer gaps (`box_gap 33pct`, `box_groupgap 100pct`, `box_supgroupgap 200pct`, `box_outergap 20pct`) live in `b/boxgraph_g.class` and must be measured from SVG |
| `dash hbox ...` | `ghbox` | dash | As `gbox` with the axes swapped, as `ghbar` is to `gbar` (`h/hboxgraph_g.class`) | as box | Label placement on the category axis when horizontal |
| `dash pie varlist ...`; `dash pie varname ..., over(varname)`; `dash pie ..., over(varname)` | `gpie` | dash; re-computed under filters | Shape engine kind `pie`: one row per slice (sum or frequency, share, start and end angle, label position, member row ids); Bokeh `wedge` with angles computed by the shape rule (page JavaScript, A-32), clockwise from 90 degrees by default ([B] 4); a square frame fixed with `frame_width`/`frame_height`; no axes; legend always shown ([S] A.4) | Not stated in [S]: measured | Stata's radius, margins (`margin piegraph small`, `piegraph_region medsmall`) and label positions are in `p/piegraph_g.class`; slices take tap and hover only, never box or lasso ([B] 0.3) |
| `dash matrix varlist [if] [in] [weight] [, options]` | `gmatrix` | dash draws the data rows (no statistic); filters hide rows as for scatter | A grid of scatter panels on **one** shared data source, two range objects per variable (one for its column, one for its row), diagonal cells holding the variable label, axes alternating round the outside, fixed frame size per panel ([B] 5); `half` leaves the upper cells empty | Not stated in [S]: measured | Build time (144 panels took 4.8-6.1 s in Python, [B] 5) against the page-speed rule; text and marker shrink rule (`matrix_slope1 .3`, `matrix_knot1 4`, `matrix_slope2 1`); the unexplained `half` refusal of [S] A.5 |
| scheme entries for `gbar`, `ghbar`, `gdot`, `gbox`, `ghbox`, `gpie`, `gmatrix` under all 26 shipped schemes | -- | read from Stata's scheme and style files by the extract script | `scripts/extract_scheme_truth.py`, `test/fixtures/scheme_truth.json`, the 26 `dash-*.scheme` files, `SchemeParser._init_properties` (`dash_render_scheme.py`; [C] 5) | -- | The chain from `p#bar`/`p#box`/`p#pie` composite styles through `style/*.style` files to a colour and an intensity was not examined ([S] A.7) |

Errors already measured ([S] A.9) and reproduced as written: nothing after the word, r(198) "graph specification required"; a string variable, r(109); `iweight`, r(101); four `over()`, r(198); `dash pie price mpg, over(rep78)`, r(198) "option over() invalid with more than one variable"; `dash matrix price`, r(102) "too few variables specified"; an unknown option, r(198).  With no observations `box` prints "No observations to graph" and returns 0, `pie` prints "sum of pie wedges is not positive" and returns 0, `matrix` draws an empty graph and returns 0 (bar returns r(2000)).

## User stories

- US-53.1 As a Stata user with existing code, I want `graph box wage, over(union) over(race)` to run with `dash box` in place of `graph box`, so that my do-file moves to dash line by line.
- US-53.2 As a Stata user with existing code, I want every `medtype()`, `cwhiskers`, `alsize()`, `capsize()`, `nooutsides` and `marker()` choice to look as Stata draws it, so that reports made from the page match my earlier ones.
- US-53.3 As a dashboard builder, I want a click on a box or a slice to highlight that group's rows in the page's other graphs, so that readers see who is in the group without anything disappearing.
- US-53.4 As a dashboard builder, I want a scatterplot matrix whose brush in one panel highlights the same rows in every panel and in linked graphs, so that readers explore several variables at once.
- US-53.5 As a reader of dashboards, I want to hover over a box and read its median, quartiles and whisker ends, and over a slice and read its label, value and row count, so that I need no legend lookup.
- US-53.6 As a notebook user, I want `graph pie`, `graph box`, `graph hbox` and `graph matrix` drawn by dash under `%dash on`, so that the notebook is interactive throughout.
- US-53.7 As a Stata user with a house scheme set by `set scheme` or `scheme()`, I want bars, dots, boxes, slices and matrix markers to take that scheme's colours, intensities and gaps, so that the new graphs look like their Stata versions.
- US-53.8 As a dashboard builder with a 20-variable matrix, I want dash to tell me the page may be slow and draw it anyway, so that I decide.

## Business requirements

- BR-53.1 `dash box`, `dash hbox`, `dash pie` and `dash matrix` are accepted as first words; `dash graph box|hbox|pie|matrix` and `dash twoway ...` stay refused with today's message (M1, M2).
- BR-53.2 Every option in [S] A.3-A.5 is accepted with Stata's shortest spelling; one that is not drawn is named in a note and in the help's Unsupported part for the family (M5).
- BR-53.3 For each failing command line of the truth fixture, dash gives Stata's return code and one-line message; for each successful one, Stata's r() results plus `r(filename)` (M7).
- BR-53.4 Each type's picture is compared with Stata's as a whole-image pair under each of the 26 shipped schemes; every difference is fixed, closed under D88 or D89, or written into the help (M6, M14).
- BR-53.5 Box statistics (quartiles, median, adjacent values, outside values) equal Stata's for unweighted data and for `aweight`, `fweight` and `pweight`, to the precision the fixture records (M7).
- BR-53.6 `by()` works on all four types with the `by()` suboptions twoway's `by()` has today (M9, [S] A.6).  `||` and parenthesised plot groups are refused in Stata's words (M9, PD-52.17).
- BR-53.7 Under a filter a box plot and a pie are re-computed from the remaining rows, in saved pages and notebooks; the matrix hides the filtered rows as a scatter does (M8, M10).
- BR-53.8 A click on a box or slice selects its rows and filters nothing; a click or box select on outside values and on matrix points selects those rows; what each shape cannot do (slices: no box or lasso select) is stated in the help (M10, PD-52.10).
- BR-53.9 Default hover: box -- group label, median, quartiles, whisker ends, row count; slice -- label, the value with its statistic's name, share, row count; matrix point -- as twoway scatter (M11).  `table` lists one row per box or slice, and the data rows for the matrix (M11).
- BR-53.10 Above the measured `matrix_panels` threshold dash prints `dash: <n> panels may be slow in the browser (over <cap>)` and draws (M12, PD-52.12).  A measured slice cap is added only if T-53.9 finds one.
- BR-53.11 `graph bar`, `hbar` and `graph dot` drawn at WP-52's close draw the same under the default scheme at WP-53's close (A-33: the output record), and now read the other 25 schemes (M14).
- BR-53.12 The everyday run's time is recorded at the WP's start and close when the maintainer asks for the run, and a test that makes it slow goes to the batch or release tier (M16, U-4, A-27); help, gallery, guide, notebook rewriter, CHANGELOG and version 0.3.0 are done before close (M24).
- BR-53.13 Rows with missing values and the `missing`, `allcategories`, `nofill` and `cw` options choose the same rows and categories as Stata, as the fixture of T-53.14 records (M7).

## Technical requirements

- TR-53.1 **Entry.** Four rows added to `tables/first_words.tsv` (A-30): `box`, `hbox`, `pie`, `matrix`, each with its measured minimum spelling, key and the entry program `_dash_graph`; `scripts/gen_tables.py` writes from them `_dash_first_words()` in `dash_parse.mata`, the `Supported:` words and `dash_magic.py`'s word sets.  A row's `active` is set to 1 in the commit that lands its drawing code.
- TR-53.2 **Grammar.** `_dash_graph` gains the box, pie and matrix branches: varlist, `if`, `in`, weights (`aweight fweight pweight`; matrix weights size the markers as scatter's do), then the type's own `syntax` after `_dash_parse_graph_opts` (PD-52.7).  `over()` and its suboptions reuse WP-52's parser; box adds the suboption `total` ([S] A.3).  Option tables: rows in `tables/` written out by `scripts/gen_tables.py` (A-30), with the measured fixtures `test/fixtures/box_options_truth.json`, `pie_options_truth.json` and `matrix_options_truth.json` as their source, read the way WP-52 lands it for `gbar`.
- TR-53.3 **Shape engine.** `dash_agg_shapes` (page JavaScript; the build calls it through the engine, `_dash_js`; no Python twin, A-32) gains `kind` values `box` and `pie`.  Statistics come from the page's `dash_kpi_of` and `dash_kpi_moments` where T-53.1 shows their rule is Stata's box rule; a rule they lack is added to the page script once.  `box` returns the shape table of PD-52.9 with columns for the three quartiles, the two adjacent values, the box's left and right edges, the median's ends and the cap ends, and a **second table** of outside values (one row per data row, carrying the page's row id).  `pie` returns one row per slice with value, share, start and end angle, the exploded centre offset and label position.  The second table is an addition to the index's contract for `dash_agg_shapes`; it is listed under "Risks and rulings needed" as an amendment.
- TR-53.4 **Mappers.** All in the part `dash_render_graph.py` (A-28): no sibling loader, registry, `host` or `host.siblings`; the part runs in the renderer's one namespace.  `gbox`, `ghbox` and `gpie` are rows of `_SHAPE_ROWS`, drawn by the one skeleton `GlyphMapper._map_shapes` as `gbar`, `ghbar` and `gdot` are (A-29).  `gmatrix` draws data rows, not shapes: it is a mapper method of its own with the signature every twoway mapper has.  All four are entries of `_dash_family_dispatch(mapper)`.
- TR-53.5 **Pie.** Angles are columns of the slice rows `dash_agg_shapes` returns, so first draw and filter recount are the same code (A-32): by default `end = pi/2 - 2*pi*cumsum(share)`, direction clockwise; `angle0(#)` moves the start, `noclockwise` reverses the direction ([S] A.4, [B] 4).  A pie of one slice is drawn as a full disc, not a 2*pi wedge ([B] 4 pitfall).  Exploded slices move their centre along the mid-angle.  `plabel()` and `ptext()` are text glyphs at computed positions.  The frame is square at any legend or title size.
- TR-53.6 **Matrix.** One `ColumnDataSource`; one renderer per off-diagonal cell; the selection look set on every renderer; `half` leaves `None` cells; fixed frame width and height so inner and edge panels are the same size ([B] 5).  Linked selection to other graphs goes through the existing brush path because the rows are data rows.  `jitter()` and `jitterseed()` follow what twoway scatter does in dash today (to be read at expansion).  `scale()`, `iscale()`, `diagonal()`, `diagopts()`, `maxes()` and per-axis label options follow T-53.6 and T-53.7.
- TR-53.7 **Soft cap.** The `matrix_panels` row of kind `warn` created by WP-52 (PD-52.12) receives its measured threshold here.
- TR-53.8 **Filters.** `dash_agg_shapes` gains the box statistics and the slice sums, keeping categories and their order (cue kind `"groups"`, PD-52.11).  The same function draws the first picture at build time (through `_dash_js`) and recounts under a filter; the recount attaches to the one filter callback a page has (`_dash_filter_callback`, `dash_render_filters.py`).  There is no Python recompute (A-32).
- TR-53.9 **Schemes.** `scripts/extract_scheme_truth.py` and `scheme_truth.json` are extended with the entries [S] A.1-A.5 and A.7 list (gaps, intensities, `p#bar`, `p#box`, `p#boxmark`, `p#dot`, `p#dotmark`, `p#pie`, median, whisker, pie line, pie label, matrix entries); the 26 `dash-*.scheme` files are regenerated; `SchemeParser._init_properties` reads the new keys.  The third false help sentence PD-52.18 names is corrected if WP-52 left it (found by its text; see Notes).
- TR-53.10 **Results.** `_dash_graph` posts the r() results T-53.3 records, then `r(filename)` (PD-52.16).
- TR-53.11 **Lists (R6 as A-34 restates it).** In the commit that adds it: every new program has `version 19`; every new Python function an entry in `test/function_test_map.py`; every new file a line in `dash.pkg`; every new Mata function called from ado code a name in its file set's guard.  Tables are changed in `tables/*.tsv` and written out by `scripts/gen_tables.py`; a page function with a Python caller is an engine pair in `test/js_twins.py`.

## Planned sections

| Section | Slug | What it delivers | Depends on | Risk | Batch |
|---|---|---|---|---|---|
| 53-01 | trial-run-w0 | W0: truth script `test_wp53_truth.cscript` registered, CHANGELOG `## 0.3.0`, trials T-53.1..T-53.12, `../research/trial-run-53.md`, the three option fixtures, maintainer checkpoint | WP-52 | red | 53.0 |
| 53-02 | scheme-entries | Scheme truth, the 26 scheme files and `SchemeParser` for bar, dot, box, pie and matrix entries; bar and dot image pairs under the 25 other schemes | 53-01 | yellow | 53.1 |
| 53-03 | box-engine | Engine kind `box`: quartiles, adjacent values, outside values under each weight type; second table; JS recount; hover and table rows; click | 53-01 | red | 53.1 |
| 53-04 | box-hbox | `dash box`, `dash hbox`: entry rows, grammar, `over()` with `total`, `asyvars`, gaps, `medtype`/`medline`/`medmarker`, `cwhiskers`, `lines()`, `alsize`, `capsize`, `nooutsides`, `marker()`, `box()`, intensity, legend, axis options, errors, results, `by()` | 53-02, 53-03 | red | 53.2 |
| 53-05 | pie-engine | Engine kind `pie`: the three syntaxes, `missing`, `allcategories`, `cw`, `sort`, `descending`; wedge drawing, square frame, tap and hover, JS recount | 53-01 | red | 53.2 |
| 53-06 | pie-options | `angle0`, `noclockwise`, `pie(#, explode color)`, `plabel()`, `ptext()`, `intensity`, `line()`, `pcycle`, legend, `by()`, errors, results | 53-02, 53-05 | yellow | 53.3 |
| 53-07 | matrix-grid | `dash matrix`: shared source, ranges, panel grid, diagonal cells, alternating axes, `half`, marker options, weights, linked brushing, link to other graphs | 53-02 | red | 53.3 |
| 53-08 | matrix-options | `jitter`, `jitterseed`, `scale`, `iscale`, `diagonal()`, `diagopts()`, `maxes()`, per-axis labels, `by()`, the `matrix_panels` threshold, page-speed measurement | 53-07 | yellow | 53.4 |
| 53-09 | docs-notebook-close | Help sections and Differences entries, Unsupported parts, notebook rewriter (`graph box|hbox|pie|matrix`), gallery, guide, README, version 0.3.0, ROADMAP, WE | 53-04, 53-06, 53-08 | yellow | 53.5 |

Batches: 53.0 runs in the main checkout and ends at a maintainer checkpoint (trial-run report, option fixtures, rulings below).  53.1 runs 53-02 and 53-03 side by side (scheme files against engine code: disjoint).  53.2 lands 53-05 before 53-04 so the two JS-adding sections never overlap.  53.4 ends with the matrix speed record.  Each batch follows the index's steps (k.0)-(k.7).

53-03 and 53-05 both add JavaScript to the saved page; they land one after the other, each followed by the Chrome tests of the saved page.  Each adds functions to the page script, so the page-function record gains entries and every page's script text changes while its models do not; the baseline change is logged in `.archplan/BASELINE-CHANGES.md` (A-33).

Every section's verify runs `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` (A-33); the four types join the output record's inputs in the section that lands each.

## Measurements W0 must make

Each is a Stata batch run through `scripts/stata_slot.sh` unless it says otherwise; drawn facts come from exported SVG and are confirmed with a whole-image pair (`scripts/corpus/pairs.py`).

- T-53.1 **Box statistics.** Which percentile rule gives the quartiles and median, and which observations are the adjacent values, unweighted and under `aweight`, `fweight`, `pweight`; ties and groups of one or two rows.  Why: BR-53.5.  How: `graph box` exported to SVG beside `summarize, detail`, `_pctile` and `centile` on the same rows; the fixture records the rule that matches.
- T-53.2 **Box geometry.** Box width, `boxgap`, group gaps, `outergap`, whisker and cap lengths under `alsize()`/`capsize()`, the three `medtype()` looks, `cwhiskers`, outside-value markers, the `total` group, for one, two and three `over()` and for several yvars.  How: SVG coordinates; pairs.
- T-53.3 **Results and titles.** r() after each of box, hbox, pie, matrix; default axis title, legend labels and note text.  How: `return list` and SVG text runs.
- T-53.4 **Pie geometry.** Radius against the graph size, centre, margins, legend place, slice order under `sort`/`descending`, `missing`, explode distance (`explode` default 3.8), `plabel()` positions and `gap()`, `ptext()` angle and radius, behaviour of `angle0(400)`.  How: SVG paths; pairs.
- T-53.5 **Pie under by().** Panel layout and the shared legend.  How: SVG; pair.
- T-53.6 **Matrix layout.** Cell size, spacing, which axes are drawn on which side, the three-label rule, diagonal text size and box, marker and text shrink against the number of variables (2 to 12), `scale()` against `iscale()`.  How: SVG at each count; pairs at 2, 4 and 8 variables.
- T-53.7 **`half`.** Re-run `graph matrix price mpg, half`, `graph matrix price mpg weight, half`, and each with `diagonal(a b c)`, to explain the r(198) "option half not allowed" of [S] A.5.  Why: dash must refuse exactly when Stata does.  How: batch run, return codes and messages.
- T-53.8 **Matrix speed.** Python build and serialise time, page size, and in headless Chrome the time to first draw and the redraw time after a selection, for 4, 8, 12, 16 and 20 variables at 500 and 20,000 rows, on Bokeh 3.8 and 3.9.  Why: the `matrix_panels` threshold and BR-53.10; the WP's page-speed measurement.
- T-53.9 **Slice and box counts.** Whether a pie of 500 slices or a box plot of 2,000 boxes slows the page enough to need a threshold ([B] 12 gives estimates only).  How: headless Chrome timings.
- T-53.10 **Scheme chain.** For each of the 26 schemes, the resolved colour, intensity, line width and gap for the first 15 series of bar, box, dot and pie, the median and whisker lines, the pie line, the matrix marker.  How: the extract script reads the scheme and style files and is checked against SVG colours from one graph per family per scheme.
- T-53.11 **Words and refusals.** Stata's shortest spellings of `box`, `hbox`, `pie`, `matrix` after `graph` and of every option; what Stata says to `graph box ... || scatter ...` and to a parenthesised group (PD-52.17).
- T-53.12 **Click and hover in the browser.** A tap on a wedge and on a box selects its member rows and dims the rest in a linked scatter; a tap on an outside value selects that row.  How: headless Chrome through `test/range_probe.py`'s launcher on a page opened from disk.
- T-53.13 **by() on the four types.** Panel layout, shared or per-panel legends and axes, `by(, total missing)`, and the matrix under `by()` (a grid of grids).  How: SVG; pairs.
- T-53.14 **Missing values and `cw`.** Which rows each box and slice uses when yvars have different missing rows, with and without `cw`; the `missing` category's label and place.  How: batch run against hand counts.
- T-53.15 **Measuring tools.** If WP-52's trial run did not already show it for box, pie and matrix output: that `scripts/corpus/pairs.py`, the Stata-side runner and `test/cert_svg.do` read these graphs' SVG ([C] 7.2, 7.3 left this unchecked).  How: one pair per type.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| Box statistics per weight type and group size | pytest over fixture rows | `box_stats_truth.json` | everyday |
| Box, pie, matrix geometry and option looks | pytest on the built models (no page serialisation) over fixture rows | `box_geometry_truth.json`, `pie_geometry_truth.json`, `matrix_layout_truth.json` | everyday for a thin slice; the rest batch |
| Option acceptance, notes, shortest spellings | cscript over the three option fixtures' rows | `box|pie|matrix_options_truth.json` | cert |
| Return codes, messages, r() | cscript blocks in `test_graph_family.cscript` (R1) and `test_wp53_truth.cscript` | A.9 rows re-measured | cert |
| Scheme entries, 26 schemes by family | pytest over `scheme_truth.json` rows | `scheme_truth.json` | batch (26 x 5 rows), one scheme everyday |
| Image pairs per type and scheme | `scripts/corpus/pairs.py` | pair pages | by hand at each section's hand-back (D90) |
| Saved page: filter recount of boxes and slices; tap; a brush in one matrix panel selects the rows in every panel | headless Chrome | saved pages built by the test | release |
| Notebook: `dash pie, over()` inline | notebook tier | -- | `make test-notebook` |
| WP-52's bar, hbar and dot graphs unchanged (A-33) | `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` | the output record | every section's verify |
| Matrix speed and the cap's note | pytest (above the threshold the graph is drawn and the note given); Chrome timing by hand | T-53.8 record | everyday (note); by hand |

There is no time allowance (A-27).  Every type has at least one saved-page test in the everyday run; the 26-scheme loops and the Chrome tests sit in the batch or release tier.  All four types are tested as saved pages; only `pie` in a notebook; the served subset is in the list at the end (A-25).  No test checks help, CHANGELOG, README, gallery or guide wording, a file list or source text; a changed behaviour rewrites its existing test (A-26).

## Risks and rulings needed

Risks:

1. **Hidden layout.** The class files hold the spacing; measuring box and pie geometry may take as long as bar's did.  Mitigation: reuse WP-52's measuring scripts and category axis; a maintainer checkpoint on the first pairs of each type before the remaining options.
2. **Matrix build time.** A 12-variable matrix already costs 5-6 s in Python ([B] 5).  Mitigation: T-53.8 first; the threshold warns; inner panels carry no tools or axes of their own where Stata draws none.
3. **Percentiles in the page's JavaScript.** The page script computes quartiles and adjacent values by the rule T-53.1 finds, at build time (through the engine) and under a filter, so the first picture and the recount cannot disagree (A-32); the risk left is a mismatch with Stata.  Mitigation: the fixture of T-53.1 drives the test of the built graph.
4. **Uneven selection.** Slices take clicks only ([B] 0.3).  Mitigation: stated in the help; tested in Chrome.
5. **Scheme volume.** 26 schemes by five families of pairs.  Mitigation: the pairs are scripted; only differing pairs are looked at.
6. **Two JS-adding sections.** Mitigation: landed in sequence.

Rulings the maintainer must make:

- Q-53.1 If Stata's weighted quartile rule cannot be matched exactly for some weight type, is a documented difference acceptable, or must the WP stop (M6: a costly difference stops for a ruling)?
- Q-53.2 The page-speed rule against a large matrix: is "warn but draw" enough when a 20-variable matrix takes over 10 s to build, or should panels above the threshold be drawn with a lighter recipe (no per-panel tools)?
- Q-53.3 Amend the index contract of `dash_agg_shapes` to allow a second table (outside values)?
- Q-53.4 M14 names bar, box, dot and pie entries; the matrix entries (`color matrix`, `symbolsize matrix`, `gsize matrix_label`, the `matrix_*` specials) are needed to draw `dash matrix`.  Confirm they are read under all 26 schemes too.
- Q-53.5 Dash-only extras (M19): this outline plans none for the four types (a pie with a hole is WP-59's `donut`; a click filters nothing, M10).  Confirm none is wanted in this WP.
- Q-53.6 Under a filter, do the pie's slice colours and legend keep the unfiltered categories (as PD-52.11 rules for bars), including slices that fall to zero?

## Not in this WP

- Donut, violin, strip and ridgeline plots (WP-59: separate type names, DISCOVERY category 7).
- `tebalance box`, `loadingplot`, `scoreplot` and `bayesgraph matrix`, which call these families ([S] B.15.7): WP-57, on this WP's mappers.
- Overlays of any new type with other plots; `dash graph box|pie|matrix` (M2, M9; PRD section 7).
- Pattern fills, and anything about `graph combine`, `graph export`, `graph save`, `graph display` (PRD section 7).
- Changes to existing limits; the new thresholds only warn (M12).

## Notes

- To confirm at execution: the help sentence PD-52.18 listed as `dash.sthlp` line 8554; that line number no longer holds it (read 03dec2026), so it is found by its text.
- To confirm at execution: the name of the reader of a family's option table as WP-52 lands it (the plan of 24nov2026 called it `_dash_family_opts(key)`).
- To confirm at W0 (T-53.1): whether the percentile rule of the page's `dash_kpi_of` is Stata's box rule under each weight type.

## Deferred until the served application returns

- `dash box` with `over()` on a served page: boxes re-computed under a filter, and the click (the served half of BR-53.7 and TR-53.8, and its served test).
- `dash pie` on a served page: slices re-computed under a filter (the served half of BR-53.7 and TR-53.8).
- `dash matrix` on a served page: linked brushing across panels, and its served test.
- Served emission of the four types' drawing code (the served half of TR-53.4).
