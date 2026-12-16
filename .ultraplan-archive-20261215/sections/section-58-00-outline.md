# WP-58 outline: `meta forestplot`, `grmap`

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

> Read `index.md`, "Phase 4 review (24nov2026)", first: it amends this file where they differ.

> Version at close: 0.8.0 · Depends on: WP-57 closed · Risk: red · Planned sections: 9 · Subset tested in a notebook: `meta forestplot` (in headless Chrome on the saved page: `grmap` choropleth: hover, click on an area, the filter rule ruled under Q-58.4)

## Overview

After WP-57 every Stata graph command that is drawn through twoway has a dash form.  Two commands remain, and neither can be assembled from existing plot types alone ([S] B.14 class C):

- **`meta forestplot`** is drawn by Stata's internal `graph fp` (`m/meta_cmd_forest.ado` is a 29-line wrapper; the drawing is `f/fpgraph_g.class`, 6,740 lines, with 33 `f/fpcolumn*.class` column classes).  The picture is a table: columns of text (study, counts, effect size with interval, weight) on either side of a plot column that holds an interval line and a weight-sized marker per study and a diamond per overall or subgroup effect.  dash has text at data coordinates but no table-like text columns ([C] 9).
- **`grmap`** draws maps from Stata's shape datasets (`_shp.dta`).  It composes one twoway graph of `area` polygons, lines, points, diagrams and labels with a hand-built legend and no axes (`g/g_spmap.ado`, 1,583 lines; [S] B.12).  dash has `patches` in two internal uses and no map code ([C] 9).

After this WP `dash meta forestplot` and `dash grmap` run with Stata's syntax, options, return codes and results.  The WP also leaves two reusable pieces: a text-column drawing piece, and a shape-dataset reader with polygon drawing that WP-60's `dash map` builds on.

Each command is a candidate for a costly-parity ruling (M6; DISCOVERY category 7 names the forest plot's text columns as the example).  So each has a maintainer checkpoint on its first image pairs before the rest of its options are built; what those pairs must show is stated under "Planned sections" and "Risks and rulings needed".

## Commands and types

| Typed | Key | Who computes | How it is drawn | Results left | Hardest part |
|---|---|---|---|---|---|
| `dash meta forestplot [cols] [if] [in] [, subgroup() cumulative() leaveoneout() columnopts() cibind() sebind() nullrefline() esrefline() noghetstats nowmarkers crop() ...]` ([S] B.11) | `c_meta_forestplot` | Stata (S for the numbers: effect sizes, intervals, weights, overall and subgroup effects, heterogeneity statistics come from `meta`'s computation on `meta set` data); dash lays out and draws | **new**: text columns aligned to rows (a text-column piece), a plot column on a numeric x axis with `segment` intervals, `scatter` square markers sized by weight, diamonds as `patches`, reference lines, footer lines of heterogeneity and test text.  Scheme: `fp*` entries | to measure (T-58.3) | column widths and row spacing that follow text extents; about 366 scheme lines whose entry name starts with `fp` in `s/scheme-s2color.scheme` (counted by grep; [S] B.11 estimated about 80); subgroup and cumulative layouts |
| `dash grmap [attribute] [if] [in] [using shp.dta] [, id() clmethod() clnumber() clbreaks() fcolor() ocolor() osize() legend options polygon() line() point() diagram() arrow() label() scalebar() ...]` ([S] B.12) | `c_grmap` | dash: class breaks and colours are computed from the attribute variable in memory, so the map is data-drawn (M8); whether a filter recounts classes is Q-58.4 | **new**: shape reader (rings split on missing rows, grouped by `_ID`), holes found by signed ring area, drawn with `multi_polygons` ([B] 8); class colours stored per area; legend of class ranges built by hand; fixed aspect; no axes.  Supplementary layers: `patches`/`multi_line`/`scatter`/`wedge` or `quad`/`segment` + arrowheads/`text`/a drawn scale bar | to measure (T-58.9) | seven sub-syntaxes, each a small command; five class methods plus custom and unique; legend styles; `grmap, activate` |

grmap's inner syntax, read at `g/g_spmap.ado` lines 30-79: `[varname] [if] [in] using, id() area() split map() mfcolor() mocolor() mosize() mopattern() moalign() clmethod() clnumber() clbreaks() eirange() kmiter() ndfcolor() ndocolor() ndsize() ndpattern() ndalign() ndlabel() fcolor() ocolor() osize() opattern() oalign() legenda() legtitle() leglabel() legorder() legstyle() legjunction() legcount polygon() line() point() diagram() arrow() label() scalebar() polyfirst gsize() freestyle` and twoway options.  The outer `grmap` wrapper adds the `spset` route and `activate` (`g/grmap.ado` 88-143).

## User stories

- **US-58.1** As a Stata user with existing code, I want `dash meta forestplot` to draw my forest plot with the columns, subgroups and options I already use, so that a meta-analysis do-file moves to dash unchanged.
- **US-58.2** As a reader of a dashboard, I want to hover over a study's row and see its label, effect size, interval and weight, so that I can read exact values without the Stata output.
- **US-58.3** As a Stata user with existing code, I want `dash grmap` to draw my choropleth from the shape datasets I already have, with the same classes, colours and legend, so that I do not prepare the data again.
- **US-58.4** As a reader of a dashboard, I want to hover over an area for its name and value and click it to highlight its row in the page's other graphs, so that the map works with the rest of the page.
- **US-58.5** As a notebook user, I want `%dash on` to send both commands to dash, so that the notebook shows them interactive.
- **US-58.6** As a dashboard builder, I want a map with many detailed boundaries to draw with a note rather than be refused, so that I can decide whether to simplify the shapes.

## Business requirements

- **BR-58.1** Both commands run with `dash` in front and accept every option Stata accepts; an option dash cannot draw gives a note and a line in the help's Unsupported list (M1, M5).
- **BR-58.2** Stata's return codes and one-line messages are reproduced, including the forest plot's refusals when the data are not `meta set` and grmap's refusals for a missing or unmatched shape dataset (M7).
- **BR-58.3** Stata's r() results are left behind, plus r(filename) (M7).
- **BR-58.4** The forest plot's numbers are computed by Stata; under a page filter it stays as drawn and is marked "not updated" (M8).
- **BR-58.5** Each picture is compared with Stata's as an image pair in the default scheme first; differences are fixed, closed under D88/D89 or documented; a costly difference stops for a ruling before more is built (M6).
- **BR-58.6** by() works where Stata allows it for the command (measured); neither command can be overlaid with other plots (M9).
- **BR-58.7** Hover: a forest row shows study label, effect size, interval, weight; a diamond shows the group, the effect and its interval; a map area shows its id or label, the attribute value with its name and its class (M11).  `table` lists one row per study or per area.
- **BR-58.8** Click and selection: a map area takes tap, box and lasso selection and highlights its attribute row elsewhere; a forest row takes tap and box selection of its marker ([B] 0 item 3, M10).
- **BR-58.9** A map above a measured vertex count, and a forest plot above a measured row count, draws with a note (M12).
- **BR-58.10** grmap draws no tiles and contacts no service; nothing in this WP needs internet (M22 applies to WP-60's `map`).
- **BR-58.11** dash never runs `grmap, activate` and never writes to PERSONAL; what `dash grmap` does when grmap is not activated is ruled (Q-58.3).
- **BR-58.12** Both commands are tested as saved pages; `meta forestplot` in a notebook, and `grmap` in headless Chrome for what only a browser shows (M15, A-26); nothing is built or tested for the served application (A-25).  The everyday run stays under five minutes, with no per-package allowance (M16, U-4, A-27).
- **BR-58.13** Help, gallery, guide, rewriter, CHANGELOG and one version step before close (M24).

## Technical requirements

- **TR-58.1** Files: the commands file set `_dash_cmd.ado`, `dash_cmd.mata` and the renderer part `dash_render_cmd.py` (created by WP-54; a row of `_DASH_RENDER_PARTS` in `dash_render.py`, one namespace, no sibling loader, registry or `host`: A-28).  Keys `c_meta_forestplot`, `c_grmap` (PD-52.1).  First words are rows of `tables/first_words.tsv`, written out by `scripts/gen_tables.py` as `_dash_first_words()` in `dash_parse.mata` (A-30): `meta` already has a row from WP-57 (`meta funnelplot`); this WP adds the `forestplot` second word and a `grmap` row.
- **TR-58.2** Both are plot-shaped (PD-52.5): one plot whose `type` is the key, registered through `_dash_register_graph` (`dash.ado`, `dash_parse.mata`).
- **TR-58.3** Forest numbers reach the graph JSON by the route WP-55 settled for Stata-computed values ([C] 3.6).  W0 finds where Stata exposes them without drawing (T-58.3).
- **TR-58.4** New interface, proposed: `_dash_text_columns(fig_row, columns, rows, style)` in `dash_render_cmd.py`: lays out `columns` (each: header lines, cell text per row, alignment, text style) against `rows` (each: y position, kind = study / group header / group effect / overall / footer) and returns the drawn glyphs and each column's width.  Whether a column is a narrow figure sharing the y range with the plot column, or text glyphs in one figure outside the frame, is decided by T-58.4; the name and signature are confirmed at W0.
- **TR-58.5** New interface, proposed: `_dash_read_shapes(frame_or_path, id, x, y)` returns, per `_ID`, a list of polygons, each a list of rings with the exterior first, holes assigned by signed area and containment ([B] 8); and `_dash_draw_shapes(fig, shapes, source)` draws them with `multi_polygons`, one source row per `_ID`.  Coordinates are drawn as given with equal units on both axes (grmap draws planar coordinates as given, [B] 8).  Both live in `dash_render_cmd.py`, the earliest part that needs them; WP-60's `dash map` is in `dash_render_extra.py`, which loads later in the same namespace and calls both by name (A-28; this answers Q-58.5).
- **TR-58.6** The shape dataset is a second dataset (`using`, or the linked `_shp.dta` of `spset` data).  It is written into the page's data by the same writer as the main data ([C] 3.3; `_dash_write_data` in `dash.ado`) under prefixed names; the extension needed is found at W0 (T-58.8).
- **TR-58.7** Class breaks (`clmethod()`: quantile, eqint, boxplot, stdev, kmeans, custom, unique; [S] B.12) are stored as a class index and a colour per area; the legend is built from the class ranges, not a continuous colour bar ([B] 8).  Where they are computed follows Q-58.4 (A-32): if the breaks are kept under a filter (the proposal), they are computed in Python at build and only the recolouring of filtered-out areas is page JavaScript, attached to the page's one filter callback (`_dash_filter_callback`, `dash_render_filters.py`); if the ruling is a recount, the class arithmetic is page JavaScript that the build also calls through the engine (`_dash_js`), with no Python twin.
- **TR-58.8** Scheme: the `fp*` entries are added to `test/fixtures/scheme_truth.json`, the generator and the 26 shipped scheme files only as far as the forest plot reads them (list from T-58.2); `SchemeParser._init_properties` (`dash_render_scheme.py`) gains the attributes ([C] 5).
- **TR-58.9** Soft caps: `_dash_limit_table` (`dash.ado`) rows of kind `warn`, read by `_dash_limits` (`dash_render_core.py`) (PD-52.12): `map_vertices`, `forest_rows`, thresholds measured (T-58.11).
- **TR-58.10** Truth script `test/test_wp58_truth.cscript` (PD-52.14); no allowance row (A-27); `test/function_test_map.py` entries, `version 19` and `dash.pkg` lines per R6 as A-34 restates it; fixtures per R7.

## Planned sections

| Section | Slug | Delivers | Depends on | Risk | Batch |
|---|---|---|---|---|---|
| 58-01 | trial-run-w0 | W0: traced runs and SVG of both commands; the `fp*` entry list; where the forest numbers come from; text-column trial in a page; shape reader trial with a holed polygon; first two image pairs | -- | red | 58.0 |
| 58-02 | text-columns | the text-column piece (TR-58.4) with its own tests; no command yet | 58-01 | red | 58.1 |
| 58-03 | forest-default | default forest plot for each kind of effect size: default columns, intervals, weight-sized markers, overall diamond, heterogeneity and test lines, hover, table.  **Checkpoint: first pairs** | 58-02 | red | 58.2 |
| 58-04 | forest-groups-options | `subgroup()`, `cumulative()`, `leaveoneout()`, column specifications and `columnopts()`, `cibind()`, `sebind()`, reference lines, `crop()`, `nowmarkers`, the remaining options; `fp*` entries in every shipped scheme | 58-03 | red | 58.3 |
| 58-05 | shape-reader | shape reader and polygon drawing (TR-58.5, TR-58.6): rings, holes, multipart areas, aspect, second dataset in the page; no command yet | 58-01 | red | 58.1 |
| 58-06 | grmap-choropleth | `dash grmap`: entry, the `spset` and `using` routes, class methods, `fcolor()` palettes, outline options, missing-value class (`nd*`), legend styles, hover, click, table.  **Checkpoint: first pairs** | 58-05 | red | 58.2 |
| 58-07 | grmap-layers-a | `polygon()`, `line()`, `point()` sub-syntaxes, `polyfirst`, `label()` | 58-06 | yellow | 58.3 |
| 58-08 | grmap-layers-b | `diagram()`, `arrow()`, `scalebar()`, `freestyle`, `gsize()`, remaining options | 58-07 | yellow | 58.4 |
| 58-09 | docs-notebook-close | help sections, Unsupported parts, rewriter, gallery, guide, version 0.8.0, WE | all | yellow | 58.5 |

The two halves (58-02 to 58-04, 58-05 to 58-08) touch different functions and can run in the same batches; `dash_render_cmd.py` has one editor per batch, so each batch lands the forest section first, then the map section.

**What the first image pairs must show before the rest is built.**

- Forest (end of 58-03): one pair for a binary-outcome meta-analysis with Stata's default columns, and one for a continuous-outcome one, default scheme, default size.  Each must show, whole image against whole image: every column's text in the right place and alignment; row spacing; the plot column's axis and null line; markers sized by weight; the overall diamond; the heterogeneity and test lines.  The agent reports each difference with its measured size and what it would cost to remove.  The maintainer rules: go on, document, or stop.
- grmap (end of 58-06): one pair for a quantile choropleth with four classes and the default legend on a shape dataset with multipart areas and at least one hole, and one with `clmethod(custom)` and `ndfcolor()`.  Each must show: area outlines coinciding; holes empty; the same class for every area; legend text, keys and position; the same aspect and margins.

## Measurements W0 must make

All Stata runs through `scripts/stata_slot.sh`, console binary, `global dash_nobrowser 1`; pages opened by headless Chrome from disk, never through a local web server.

- **T-58.1 Forest: traced run and SVG.**  Why: nothing about `fpgraph_g.class` was read ([S] D).  How: `meta set` on a shipped example dataset, `meta forestplot` with defaults, then with `subgroup()`, `cumulative()`, `leaveoneout()`; export SVG; read text positions, row pitch, column gaps, marker sizes and diamond vertices from the SVG.
- **T-58.2 Forest: scheme entries read.**  Which of the `fp*` entries the default picture and each option read, and their resolved values in stcolor.  How: list from the scheme file, then change one entry at a time in a temporary scheme passed by `scheme()` and compare SVGs (no persistent setting is changed).
- **T-58.3 Forest: where the numbers come from.**  Whether `meta summarize` (and its `subgroup()`, `cumulative()`, `leaveoneout()` forms) returns every number the plot shows in r(), or whether the `_meta_*` variables plus r() are enough.  How: compare with the text in the SVG.  Also r() left by `meta forestplot` itself.
- **T-58.4 Text columns in the page.**  Whether text glyphs outside the plot frame are drawn, or each column must be its own narrow figure; how column width is found from text when the font is the reader's; behaviour on resize.  How: two small hand-built pages opened in headless Chrome, measured with the DOM and canvas readers in `test/range_probe.py`.  (WP-56 may have built an aligned text row for `sts graph`'s risk table, [S] B.15 item 6; if so its piece is the starting point.)
- **T-58.5 Forest: what by(), `if`, `in` and an overlay attempt do in Stata**, with the exact messages (M9, PD-52.17).
- **T-58.6 grmap: traced twoway call and SVG** for a choropleth, and for each of the seven sub-syntaxes on Stata's own example shape data (one already on disk or made with `spshape2dta` from a file in the repository's test data; none is downloaded without the maintainer's leave).
- **T-58.7 grmap: class arithmetic.**  Breaks for each `clmethod()` against a numpy computation, including ties, `eirange()`, `kmiter()` and missing values.  How: the legend labels and r() results of traced runs.
- **T-58.8 grmap: reading the shape data.**  How `dash grmap` finds the shape dataset under `spset` and under `using`; how a second dataset gets into the page data; how `if`/`in` on the attribute data select areas.
- **T-58.9 grmap: activation and results.**  The return code and message when grmap is not activated (`g/grmap.ado` 138-143 prints "grmap not yet activated"; the code is to be measured), whether this machine has it activated, and what grmap leaves in r().  The trial never runs `grmap, activate`.
- **T-58.10 Holes.**  That signed ring area separates exteriors from holes in `spshape2dta` output, on a file known to contain a hole; [B] 8 marks this as general knowledge, not verified.  Whether Stata's own `area` drawing leaves the hole empty (the pair must match Stata, not geography).
- **T-58.11 Size.**  Page size and opening time for shape data of about 10,000, 100,000 and 500,000 vertices (headless Chrome), with coordinates as given and rounded, to set `map_vertices`; forest plots of 50, 200 and 1,000 studies to set `forest_rows`.
- **T-58.12 Image-pair tooling.**  Whether `scripts/corpus/pairs.py` and the SVG readers handle a graph with no axes (grmap) and Stata's forest SVG ([C] 7.3 leaves this unchecked for non-twoway graphs).
- **T-58.13 Legend.**  grmap's legend positions and `legstyle()` forms from SVG; whether dash's existing legend can hold class ranges or a drawn legend is needed.
- **T-58.14** withdrawn (A-27): no test-time budget is measured per package.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| Entry, refusals, return codes, messages, r() results | cscript | `test_wp58_truth.cscript` | cert, then cert-release |
| Text-column layout: positions, alignment, widths for a fixed font metric | pytest | hand-made rows | everyday |
| Forest numbers equal Stata's | pytest over fixture rows | `cmd_forest_truth.json` | everyday |
| Forest saved page: columns, rows, markers, diamonds, hover fields, table rows | pytest on the built model | same | everyday (default layout), batch (subgroup, cumulative, leave-one-out, column options) |
| `fp*` scheme entries in each shipped scheme | pytest looped over schemes | `scheme_truth.json` | batch |
| Shape reader: rings, holes, multipart, bad input | pytest | small hand-made `_shp`-form tables | everyday |
| Class breaks per method | pytest over fixture rows | `cmd_grmap_classes_truth.json` | everyday |
| grmap saved page: polygons, colours, legend, hover, selection columns | pytest on the built model | `cmd_grmap_truth.json` | everyday (choropleth), batch (layers) |
| Text columns and polygons as drawn in the browser | headless Chrome, files from disk | -- | release |
| Same picture | image pairs | `docs/bugs/pairs/` | by hand; the checkpoint pairs first |
| grmap in the browser: click on an area highlights its row; filter rule of Q-58.4 | headless Chrome on the saved page, files from disk | -- | release |
| Notebook: forest plot inline | notebook tier | -- | `make test-notebook` |
| Soft-cap notes | pytest | -- | everyday |

- **Tiers (M16, U-4):** shape fixtures are kept to a few dozen vertices; scheme loops and option sweeps go to the batch tier.  No allowance (A-27).
- **Subset (M15, A-26):** notebook `meta forestplot`; headless Chrome on the saved page `grmap`.
- **Not written (A-26):** tests of help, CHANGELOG, gallery or guide wording, of file lists, of source text.  A changed behaviour rewrites its existing test.  No test contacts a map tile service (A-20); grmap draws no tiles.
- **Verify:** each section's verify step runs `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` (A-33).

## Risks and rulings needed

Risks:

1. **Forest layout follows text extents.**  Stata sizes columns from its own font metrics; a page is drawn with the reader's fonts.  Exact coincidence may be impossible.  Mitigation: T-58.4 first; the checkpoint pairs; a ruling under M6 on what is close enough.
2. **Size of the forest class.**  6,740 lines and 33 column classes, unread.  Mitigation: measure from SVG rather than read; 58-03 builds only the default before the checkpoint.
3. **Scheme entries.**  366 `fp*` lines per scheme against 26 schemes.  Mitigation: T-58.2 limits the work to the entries the pictures read.
4. **grmap breadth.**  Seven sub-syntaxes and four legend styles.  Mitigation: choropleth first with a checkpoint; layers in two later sections; Q-58.2.
5. **A piece shared across file sets.**  Settled by A-28: the shape reader lives in `dash_render_cmd.py`, and `dash_render_extra.py` (WP-60's `dash map`) loads after it in one namespace and calls it by name.  No risk remains.
6. **Page weight of geometry.**  Nested lists serialise as text ([B] 12).  Mitigation: measured cap, rounding rule from T-58.11; no shape simplification unless ruled.
7. **No test shape data in the repository** may exist.  Mitigation: T-58.6 finds or makes a small one; hand-made fixtures for unit tests.

Rulings needed from the maintainer:

- **Q-58.1 Forest parity (M6).**  After the 58-03 pairs: how close column positions must be, given reader fonts; fix, document or defer.
- **Q-58.2 grmap parity (M6) and scope of layers.**  After the 58-06 pairs.  Also whether `diagram()` (pies and bars placed on the map) and `arrow()` are built in full or accepted with a note if their first pairs are costly.
- **Q-58.3 Activation.**  When grmap is not activated in the user's Stata: does `dash grmap` give Stata's refusal (drop-in, M7) or draw anyway (dash does not call Stata's grmap to draw)?  And `dash grmap, activate`: refused, or told to type `grmap, activate`?  Proposed: draw regardless of activation, documented as a difference; refuse `dash grmap, activate` with a one-line message naming Stata's command.
- **Q-58.4 grmap under a filter.**  A filter on the attribute rows: recompute classes from the rows left (data-drawn rule, M8), keep classes and blank the areas filtered out, or keep the map as drawn with the cue?  Proposed: keep the class breaks (cue kind as histogram's kept bins, PD-52.11) and draw filtered-out areas in the no-data colour.
- **Q-58.5 Where shared drawing code lives.**  Answered by A-28, no ruling needed: shape reader and polygon drawing are in `dash_render_cmd.py`, the earliest part that needs them; later parts call them directly.  There is no `host` entry.
- **Q-58.6 Forest click.**  Whether a click on a study row highlights that study's row in other graphs (the rows are the `meta set` data rows, so the mapping exists) although the plot is Stata-computed.  Proposed: yes, highlight only.

## Not in this WP

- Tiles, Web Mercator, `tiles()` and `dash map`: WP-60 (M22).  grmap draws planar coordinates as given.
- Map files other than Stata's shape datasets; `spshape2dta` itself is not wrapped (PRD section 7).
- The other meta-analysis plots: WP-57.
- Any change to twoway types, graph families or existing limits.
- H2O graphs, community commands (including `spmap` under its own name), `palette`, `ml graph`, `ml plot`, rreg's graph (M25).
- Overlays with other plots (M9).

## Notes

- to confirm at execution: `tables/first_words.tsv` and `dash_render_cmd.py` do not exist at `a744871a`; WP-52 and WP-54 create them.
- to confirm at execution: the count of shipped schemes (26, TR-58.8) was not re-counted for this update.

## Deferred until the served application returns

- Served test of `grmap`: hover, click on an area, the filter rule of Q-58.4.
- Served recompute of grmap's classes under a filter, if Q-58.4 is ruled a recount.
- The "not updated" cue of `meta forestplot` on a served page.
