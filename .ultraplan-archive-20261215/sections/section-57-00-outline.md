# WP-57 outline: The remaining twoway-drawn commands

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

> Read `index.md`, "Phase 4 review (24nov2026)", first: it amends this file where they differ.

> Version at close: 0.7.0 · Depends on: WP-56 closed · Risk: red · Planned sections: 15 (proposed as two work packages, 57a with 9 and 57b with 8, each gaining its own closing section and 57b its own W0; see "Risks and rulings needed", Q-57.1) · Subset tested in a notebook: `bayesgraph diagnostics` and `cluster dendrogram` (in headless Chrome on the saved page: `cchart` under a filter, `screeplot`'s "not updated" cue)

## Overview

After WP-56, dash draws Stata's graph families, the distribution commands, the graphs from a fitted model, and the time-series, survival and epidemiology commands.  What is still missing among the commands Stata draws through twoway: the multivariate plots, the control charts, the treatment-effect plots, the power, precision and group-sequential graphs, `irtgraph`, `bayesgraph`, `bmagraph`, the lasso plots and four of the five meta-analysis plots (PRD section 4, row 57).

After this WP each of them runs with `dash` in front (M1), takes every option Stata takes (M5), gives Stata's return codes, messages and results (M7), and is drawn from existing twoway plot types plus the layout pieces earlier WPs built.  Nine of the commands are drawn from data and are computed by dash, so a filter recomputes them (on a saved page by page JavaScript, or the command is marked "not updated" there where W0 so decides: TR-57.11, T-57.17); the rest are drawn from results Stata holds and stay as drawn, marked "not updated" under a filter (M8).

No command here needs a new kind of drawing.  The work is breadth: about 55 commands and kinds, several of them large ados (`bayesgraph` 4,398 lines, `irtgraph` 1,881, `lassograph` 723 [S] B.10).  Two commands reuse a graph family from WP-53: `tebalance box` calls `graph box`, and `loadingplot`, `scoreplot` and `bayesgraph matrix` call `graph matrix` ([S] B.8, B.10, B.15 item 7).

`bmagraph varmap` was held back under the old ban on cell maps and is planned here since R11/M20.  Read in Stata's source, it is drawn with twoway's `rbar` (`_/_bmagraph_varmap.ado` lines 292-305: horizontal `rbar` layers for positive, negative and zero coefficients).  So it is expected to need **no** part of WP-59's heatmap code and no ordering after WP-59; W0 confirms this with a traced run (T-57.9).

Every "how it draws" entry below is from [S], which read the ado text and made no traced runs ([S] D, RESEARCH section 3).  W0 traces each command before its section is written in full.

## Commands and types

Class is [S]'s: T = drawn from data, dash computes; S = Stata computes the points; `+combine` = panels joined by `graph combine`; `+by` = drawn through by().  "Route" in the last-but-one column means: the way WP-55 settled for getting Stata-computed points into the graph JSON (the stored-points path of [C] 3.6: `_fit_points_draw` in `dash_render_glyphs.py`, the layer tagged by `_frozen_layer_tag(kind="fit")` in `dash_render_renderer.py`).

### Multivariate

| Typed | Key | Who computes | How it is drawn | Results left | Hardest part |
|---|---|---|---|---|---|
| `dash screeplot` | `c_screeplot` | Stata (S) | connected line of eigenvalues; optional mean line; `ci` adds an rarea ([S] B.8) | r(eigvals), r(civals) | the list of estimation commands it follows |
| `dash loadingplot` | `c_loadingplot` | Stata (S) | 2 components: scatter with marker labels; more: `graph matrix` with labels (WP-53 `gmatrix`), or combined pairwise scatters with `combined` | to measure | marker labels inside a matrix panel |
| `dash scoreplot` | `c_scoreplot` | Stata (S; scores by predict) | as loadingplot | to measure | scores are per observation: row count may be large |
| `dash biplot` | `c_biplot` | dash (T) | `pcarrow` from the origin with labels + scatter of rows; forced aspect from the data ranges | to measure | the decomposition and `alpha()`, `stretch()`, `std`, `mahalanobis` rules; `separate` |
| `dash cabiplot` | `c_cabiplot` | Stata (S) | two labelled scatters (rows, columns) + supplementary points; `origin`; forced aspect | to measure | normalisation text in titles |
| `dash caprojection` | `c_caprojection` | Stata (S) +combine | one labelled scatter panel for rows, one for columns, shared title and note, `ycommon` | to measure | common y scale across combined panels |
| `dash mcaplot` | `c_mcaplot` | Stata (S) +combine | labelled scatter per variable, combined; or `overlay` in one graph | to measure | per-variable panels and `overlay` |
| `dash mcaprojection` | `c_mcaprojection` | Stata (S) +combine | as caprojection | to measure | as caprojection |
| `dash mdsconfig` | `c_mdsconfig` | Stata (S) | labelled scatter, title "MDS configuration", forced aspect (twoway call line not located by [S]) | to measure | aspect rule |
| `dash mdsshepard` | `c_mdsshepard` | Stata (S) +by | scatter + `function y=x`; `separate` draws through by() | to measure | by() over the first object id |
| `dash procoverlay` | `c_procoverlay` | Stata (S) | two labelled scatters (target, source), legend; a matrix-style branch for more than two variables (not examined by [S]) | to measure | the more-than-two branch |
| `dash cluster dendrogram` (also `cluster tree`) | `c_cluster_dendrogram` | dash (T), from the cluster variables `_clus_#_id/_ord/_hgt` | one `pcspike` layer of computed segments, `pstyle(dendrogram)`, leaf labels as axis labels ([S] B.8) | to measure | rebuilding Stata's segment table; `cutnumber()`, `cutvalue()`, `showcount`, `horizontal` |

### Control charts (all T)

| Typed | Key | Who computes | How it is drawn | Results left | Hardest part |
|---|---|---|---|---|---|
| `dash cchart` | `c_cchart` | dash | rline of limits + connected line; second y axis labelled at LCL, centre, UCL; note with the out-of-control count | r(cbar), r(lcl_c), r(ucl_c), r(N), r(out_c), r(below_c), r(above_c) | second axis used only for labels ([S] B.15 item 2) |
| `dash pchart` | `c_pchart` | dash | same with proportions; `stabilized`; `generate()` | r(pbar), r(lcl_p), r(ucl_p), ... | limits that vary with sample size |
| `dash rchart` | `c_rchart` | dash | rline + scatter of ranges | r(central_line), r(lcl_r), r(ucl_r), ... | the constants for the limits by subgroup size |
| `dash xchart` | `c_xchart` | dash | rline + scatter of means; `mean()`, `std()`, `lower()`, `upper()` | r(xbar), r(lcl_x), r(ucl_x), ... | as rchart |
| `dash shewhart` | `c_shewhart` | dash +combine | xchart over rchart in one column | rchart's | combined panels under a filter |
| `dash serrbar` | `c_serrbar` | dash | rcap + scatter; `scale()`, `mvopts()` | none | none known |
| `dash cusum` | `c_cusum` | dash | line of the cusum; `generate()`, `yfit()`, `nograph`, `nocalc` | r(cusuml), r(zl), r(P_zl), r(cusumq), r(zq), r(P_zq), r(prop1), r(N) | the two test statistics |

### Treatment effects (all S)

| Typed | Key | How it is drawn | Hardest part |
|---|---|---|---|
| `dash tebalance box` | `c_tebalance_box` | `graph box` of control and treated, by(raw / matched) with weights: WP-53 `gbox` | a family type fed weights Stata computed; by() titles |
| `dash tebalance density` | `c_tebalance_density` | one density line per treatment level, by(raw / matched or weighted); r(bw...), r(N...) | densities computed by Stata on the matched sample |
| `dash teffects overlap` | `c_teffects_overlap` | one density line per treatment level of the predicted propensity score; r(bwidth), r(n), r(scale), r(kernel) | predict runs in Stata |
| `dash lateoverlap`, `dash latebalance density` | `c_lateoverlap`, `c_latebalance_density` | as the two rows above ([S] B.13) | not examined beyond the file names |
| `dash estat trendplots`, `dash estat ptrends` (its graph), `dash estat grangerplot` | `c_estat_trendplots`, `c_estat_ptrends`, `c_estat_grangerplot` | group mean lines; lead and lag coefficients with intervals | not examined beyond the file names |
| `dash estat atetplot`, `dash estat aggregation, graph`, `dash estat coefplot` (after hdidregress, xthdidregress) | `c_estat_atetplot`, `c_estat_aggregation`, `c_estat_coefplot` | effects by cohort or time with intervals | `estat coefplot` is also WP-55's (after ivqregress): one first word, two drawings chosen by e(cmd) |
| `dash estat eventplot` | `c_estat_eventplot` | event-study coefficients with intervals | not examined |
| `dash estat effectsplot` (after mediate) | `c_estat_effectsplot` | effects with intervals | not examined |
| `dash categraph ...`, `dash estat series` (after cate) | `c_categraph`, `c_estat_series` | treatment-effect plots, several kinds (`iateplot`, `gateplot`, others) | the list of kinds is not in [S] |

### Power, precision, group-sequential (all S)

| Typed | Key | How it is drawn | Hardest part |
|---|---|---|---|
| `dash power ..., graph[()]` | `c_power` | connected lines of the result table r(pss_table); x = first varying parameter, a line per combination of the others, by() for further dimensions; title and notes built from the fixed parameters ([S] B.10) | the dimension rules (`xdimension()`, `plotdimension()`, `bydimension()`, `graphdimension()`), as marginsplot's in WP-55 |
| `dash ciwidth ..., graph[()]` | `c_ciwidth` | the same drawing program | as power |
| `dash gsdesign ..., graph`, `dash gsbounds ..., graph` | `c_gsdesign`, `c_gsbounds` | boundaries against information fraction; the drawing code was not located by [S] (`_/_gs_bygraph.ado` exists) | unknown until traced |

### IRT, Bayes, model averaging, lasso, meta-analysis (all S)

| Typed | Key | How it is drawn | Hardest part |
|---|---|---|---|
| `dash irtgraph icc\|tcc\|iif\|tif` | `c_irtgraph` | curves as `function` plots built from e(b); droplines for `blocation`, `thetas()`; `data()` saves the points; r(xvals), r(yvals) for tcc | per-kind titles and legends; function layers frozen as points |
| `dash bayesgraph diagnostics\|trace\|ac\|histogram\|kdensity\|cusum\|matrix` | `c_bayesgraph` | from the simulation draws: `diagnostics` = trace + histogram + ac + kdensity combined in two columns; `matrix` = `graph matrix` of draws; several chains overlaid; `byparm`, `combine`, `sep` | the largest ado here; number of draws drawn; which panels reuse WP-54 and WP-56 code |
| `dash bmagraph coefdensity\|pmp\|msize` | `c_bmagraph` | density lines; model-probability lines | not examined beyond file names |
| `dash bmagraph varmap` | `c_bmagraph` | horizontal `rbar` cells coloured by the coefficient's sign (read at `_/_bmagraph_varmap.ado` 292-305) | cell colours and the legend; many models |
| `dash coefpath` | `c_coefpath` | one line per coefficient against the L1 norm (or lambda), xline at the selected lambda; several lassos combined | many lines; log, reversed x axis |
| `dash cvplot`, `dash bicplot` | `c_cvplot`, `c_bicplot` | CV function or BIC against lambda (log, reversed), xlines, optional se bars | reversed log axis with reference lines |
| `dash meta funnelplot` | `c_meta_funnelplot` | scatter + pseudo-interval lines or contour areas + line at theta; reversed y axis; by(); r(theta), r(xmin), r(xmax), r(ymin), r(ymax), r(contours) | `contours()` areas; `metric()` choices |
| `dash meta labbeplot` | `c_meta_labbeplot` | two reference `function` lines + hollow markers sized by weight (`msize("scheme labbe")`); square axes | marker size from weights with a scheme size ([S] B.15 item 5) |
| `dash meta galbraithplot` | `c_meta_galbraithplot` | rarea band + regression `function` line + scatter + line at 0 | none known |
| `dash estat bubbleplot` (after meta regress) | `c_estat_bubbleplot` | rarea band + fit line + hollow markers sized by weight (`msize("scheme bubble")`) | as labbeplot |

## User stories

- **US-57.1** As a Stata user with existing code, I want `dash screeplot`, `dash biplot`, `dash cchart` and the other commands of this WP to accept the line I already have, so that a do-file moves to dash without retyping.
- **US-57.2** As a Stata user with existing code, I want the same return codes, messages, r() results and generated variables as Stata leaves, so that code after the graph command still works.
- **US-57.3** As a dashboard builder, I want a control chart on a saved page to be recomputed when a filter changes, so that the limits describe the rows shown.
- **US-57.4** As a reader of a dashboard, I want a graph that came from a fitted model to say that a filter did not update it, so that I do not misread it.
- **US-57.5** As a notebook user, I want `%dash on` to send these commands to dash, so that the notebook shows them interactive.
- **US-57.6** As a dashboard builder, I want `bayesgraph diagnostics` and the other combined pictures as one graph with shared titles, so that they can be placed in a layout as one item.

## Business requirements

- **BR-57.1** Each command in the tables runs with `dash` in front and the options Stata accepts; an option dash cannot draw gives a note and a line in the help's Unsupported list (M1, M5).
- **BR-57.2** Each command gives Stata's return code and one-line message where Stata fails, including "last estimates not found" style refusals when the required results are absent (M7).
- **BR-57.3** Each command leaves Stata's r() results and generated variables, plus r(filename) (M7, PD-52.16).
- **BR-57.4** The T commands (biplot, cluster dendrogram, the five control charts, serrbar, cusum) are computed by dash and recomputed under a filter (the dendrogram subject to Q-57.4; on a saved page each is recounted by page JavaScript or marked "not updated", decided per command at W0: A-11, T-57.17); every other command is computed by Stata and carries the "not updated" cue (M8).
- **BR-57.5** Each picture is compared with Stata's as an image pair; a difference is fixed, closed under D88/D89, or documented; a costly one stops for a ruling (M6).
- **BR-57.6** by() works wherever Stata allows it for the command; no command here can be overlaid with other plots, and the refusal uses Stata's words (M9, PD-52.17).  `addplot()` is accepted or noted as WP-54 to WP-56 ruled.
- **BR-57.7** Hover on the T commands shows what the point is (sample or unit, value, limits); on the S commands the plotted values with their names (M11).
- **BR-57.8** Large inputs warn and draw (M12): W0 measures caps for draws in `bayesgraph`, leaves in a dendrogram, lines in `coefpath` and rows in `scoreplot`.
- **BR-57.9** Every command is tested as a saved page; the named subset is tested in a notebook, and in headless Chrome for what only a browser shows (M15, A-26).  Nothing is built or tested for the served application (A-25).
- **BR-57.10** The everyday run stays under five minutes; a test that makes it slow goes to the batch or release tier (M16, U-4).  There is no per-package allowance (A-27).
- **BR-57.11** Help, gallery, guide, notebook rewriter, CHANGELOG and one version step are done before close (M24).

## Technical requirements

- **TR-57.1** Files: the commands file set `_dash_cmd.ado`, `dash_cmd.mata` and the renderer part `dash_render_cmd.py`, created by WP-54 (PD-52.2 as A-28 amends it).  `dash_render_cmd.py` is a row of `_DASH_RENDER_PARTS` in `dash_render.py`, loaded after `graph`; it runs in the renderer's one namespace, so it calls every earlier part's functions by name.  There is no sibling loader, registry, `host` or `host.siblings`.  Existing files change only where a first word is added.
- **TR-57.2** Entry: one row per first word in `tables/first_words.tsv`, from which `scripts/gen_tables.py` writes `_dash_first_words()` in `dash_parse.mata` (A-30; the row is switched on, `active` 1, in the commit that lands its drawing code).  `estat`, `meta`, `cluster`, `tebalance`, `teffects`, `power`, `ciwidth`, `gsdesign`, `gsbounds`, `irtgraph`, `bayesgraph`, `bmagraph`, `categraph` need the next word (or the `graph` option) read before a key is chosen; this WP uses the table's second-word column and whatever look-ahead WP-55 and WP-56 added for `estat` and `sts`, and adds rows, not a new mechanism.
- **TR-57.3** Keys: `c_<command>` with spaces as `_` (PD-52.1).  A command with kinds (`irtgraph`, `bayesgraph`, `bmagraph`, `categraph`) has one key; the kind is an option of the plot.
- **TR-57.4** A graph is plot-shaped (PD-52.5): the entry program writes the layers as existing twoway plot types where one exists, registered through `_dash_register_graph` (`dash.ado`, `dash_parse.mata`).
- **TR-57.5** Stata-computed points use the route WP-55 settled ([C] 3.6: points in the spec, `_fit_points_draw` in `dash_render_glyphs.py`, `_frozen_layer_tag(kind="fit")` in `dash_render_renderer.py`).  Where Stata offers the numbers without drawing they are taken from there: `irtgraph, data()`, r(pss_table) for power and ciwidth, `sts`-style generate options, e() matrices for screeplot ([S] B.8, B.10).  For each other command W0 records the source (T-57.2).
- **TR-57.6** Reused layout pieces, each built by an earlier WP and confirmed present at W0: combined panels with shared outer titles (first needed by gladder, WP-54); a second axis labelled at computed values (qnorm `grid`, WP-54); forced aspect from data ranges; marker size from weights.  Any piece W0 finds missing becomes the first task of the section that needs it.
- **TR-57.7** Family reuse: `tebalance box` uses the `gbox` row of `GlyphMapper._map_shapes` and the page function `dash_agg_shapes` with `kind="box"` (WP-53; A-29, A-32); `loadingplot`, `scoreplot` and `bayesgraph matrix` call `gmatrix` (WP-53).  They are called by name, not copied: `dash_render_graph.py` loads before `dash_render_cmd.py` in the one namespace (A-28), which settles the cross-file cases A-5 listed for this WP.
- **TR-57.8** Option tables: measured per command into `test/fixtures/cmd_<command>_options_truth.json` (PD-52.7), by a committed extract script (R7); the tables the code reads are rows in `tables/`, written out by `scripts/gen_tables.py`, with that fixture as their source (A-30).
- **TR-57.9** Truth script `test/test_wp57_truth.cscript` (PD-52.14).  No allowance row (A-27).
- **TR-57.10** Every new program has `version 19`; every new Python function a row in `test/function_test_map.py`; every new file a line in `dash.pkg` (R6 as A-34 restates it).
- **TR-57.11** Recount under a filter (A-32, A-11): anything recounted after a saved-page filter is page JavaScript, and the build calls the same JavaScript through the engine (`_dash_js`, `dash_render_engine.py`), so first draw and recount are one code with no Python twin; statistics come from the page's `dash_kpi_of` and `dash_kpi_moments` (`dash_render_filters.py`); the recount attaches to the page's one filter callback (`_dash_filter_callback`, `dash_render_filters.py`).  A command W0 marks "not updated" on a saved page is computed in Python at build.

## Planned sections

| Section | Slug | Delivers | Depends on | Risk | Batch |
|---|---|---|---|---|---|
| 57-01 | trial-run-w0 | W0: traced twoway call, point source and option table for every command; inventory of layout pieces; first image pairs for biplot, cchart, bayesgraph diagnostics, power; the split ruling | -- | red | 57.0 |
| 57-02 | control-charts | cchart, pchart, rchart, xchart, shewhart | 57-01 | yellow | 57.1 |
| 57-03 | serrbar-cusum-dendrogram | serrbar, cusum, cluster dendrogram | 57-01 | yellow | 57.1 |
| 57-04 | biplot-single-panel | biplot, screeplot, cabiplot, mdsconfig, mdsshepard, procoverlay | 57-01 | red | 57.2 |
| 57-05 | multivariate-combined | loadingplot, scoreplot, caprojection, mcaplot, mcaprojection | 57-04 | yellow | 57.3 |
| 57-06 | meta-plots | meta funnelplot, labbeplot, galbraithplot, estat bubbleplot | 57-01 | yellow | 57.2 |
| 57-07 | power-ciwidth-gs | power and ciwidth graphs, gsdesign and gsbounds graphs | 57-01 | red | 57.3 |
| 57-08 | lasso-plots | coefpath, cvplot, bicplot | 57-01 | yellow | 57.3 |
| 57-09 | balance-overlap | tebalance box and density, teffects overlap, lateoverlap, latebalance density | 57-01 | yellow | 57.4 |
| 57-10 | did-event-plots | the three didregress plots, atetplot, aggregation graph, coefplot, eventplot, effectsplot | 57-01 | yellow | 57.4 |
| 57-11 | cate-plots | categraph kinds, estat series | 57-10 | yellow | 57.5 |
| 57-12 | irtgraph | icc, tcc, iif, tif | 57-01 | yellow | 57.5 |
| 57-13 | bayesgraph-kinds | trace, ac, histogram, kdensity, cusum, matrix; chains | 57-01 | red | 57.6 |
| 57-14 | bayesgraph-diagnostics-bma | bayesgraph diagnostics, `byparm`, `combine`, `sep`; bmagraph coefdensity, pmp, msize, varmap | 57-13 | red | 57.7 |
| 57-15 | docs-notebook-close | help, Unsupported parts, rewriter, gallery, guide, version, WE | all | yellow | 57.8 |

If Q-57.1 is ruled as proposed: WP-57a = 57-01 to 57-08 (data-drawn commands, multivariate, meta, power, lasso) plus a closing section (9 sections), and WP-57b = 57-09 to 57-14 with its own W0 and its own closing section (8 sections).

## Measurements W0 must make

All Stata runs go through `scripts/stata_slot.sh` with the console binary; `global dash_nobrowser 1` first.

- **T-57.1 Traced twoway call per command.**  Why: [S] read the ado text only.  How: for each command a short do-file runs it on a shipped example dataset with `set trace on` restricted to the twoway call (or `graph describe` plus the logged command), and saves the call text and an SVG export; results go in `.ultraplan/research/trial-run-57.md`.
- **T-57.2 Where the points come from.**  For each S command: which of `data()`, a `generate()` option, an r() or e() matrix, or WP-55's route yields exactly the plotted numbers.  How: compare that source with the coordinates in the exported SVG.
- **T-57.3 Option tables.**  For each command, which options Stata's `syntax` takes and which pass through to twoway.  How: the extract script of TR-57.8.
- **T-57.4 Layout pieces present.**  Whether combined panels with shared titles and `ycommon`, the label-only second axis, forced aspect, and weight-sized markers exist in the tree at WP-57's base.  How: grep the commands file set and run one dash line per piece.
- **T-57.5 biplot arithmetic.**  The decomposition, scaling (`alpha()`), `std` and `stretch()` rules.  How: `biplot ..., table nograph` output against a numpy computation on the same data.
- **T-57.6 Dendrogram segments.**  Whether the segment table can be rebuilt from `_clus_#_ord` and `_clus_#_hgt` for every linkage, and under `cutnumber()`/`cutvalue()`.  How: copy Stata's generated frame in a traced run and compare.
- **T-57.7 Control-chart constants and second axis.**  Limits for each subgroup size against Stata's r() results; tick label positions on axis 2 from the SVG.
- **T-57.8 bayesgraph.**  The twoway or combine call for each of the seven kinds, with one and with several chains; how many draws are drawn; whether each panel equals what WP-54's histogram and kdensity command forms and WP-56's `ac` draw from the draws as data.  Also the page size and opening time at 10,000 and 100,000 draws (headless Chrome opening the saved file from disk) to set the soft cap.
- **T-57.9 varmap.**  Confirm by a traced run that `bmagraph varmap` is `rbar` layers only, its colours, legend and axis labels; an image pair of dash's `rbar` drawing against it.  If it is not, the dependency on WP-59 is reported at the checkpoint.
- **T-57.10 power dimension rules.**  How `_pss_graph` assigns parameters to x, plot, by and graph dimensions, and whether WP-55's marginsplot code covers it.  How: a grid of `power twomeans` calls with one, two and three varying parameters, traced.
- **T-57.11 gsdesign and gsbounds.**  Which program draws; what is typed; what is left in r().
- **T-57.12 The commands [S] did not examine.**  lateoverlap, latebalance density, the didregress, hdidregress and xthdidregress plots, eventplot, effectsplot, categraph kinds, estat series, bmagraph coefdensity/pmp/msize, procoverlay with more than two variables: syntax, twoway call, results.
- **T-57.13 First words that carry two commands.**  `estat coefplot` after ivqregress (WP-55) and after hdidregress: how Stata chooses, and that the same choice is made by e(cmd) in dash.
- **T-57.14 Weight-sized markers.**  The pixel size rule of `msize("scheme labbe")` and `msize("scheme bubble")` under analytic weights, from SVG, in every shipped scheme that sets them.
- **T-57.15 Stata's overlay refusals.**  The words Stata uses when `||` or a second plot follows each command (PD-52.17).
- **T-57.16** withdrawn (A-27): no test-time budget is measured per package.
- **T-57.17 Recount or mark, per data-drawn command.**  Why: a saved page recounts only through page JavaScript (A-32).  For biplot, the five control charts, serrbar, cusum and (subject to Q-57.4) the dendrogram: the script size and the build time added if the command's arithmetic is page JavaScript run by the engine, against marking it "not updated" on a saved page (A-11).  How: a trial page function per command, timed through the engine and in headless Chrome; the choice per command is put to the maintainer at the W0 checkpoint.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| Entry words, refusals, return codes, messages | cscript | measured in `test_wp57_truth.cscript` | cert, then cert-release at close |
| r() results and generated variables against Stata | cscript | same | cert |
| T commands: computed values against Stata | pytest over fixture rows | `cmd_qc_truth.json`, `cmd_biplot_truth.json`, `cmd_dendrogram_truth.json` | everyday |
| S commands: stored points equal the plotted numbers | pytest over fixture rows | `cmd_<area>_points_truth.json` | everyday for one command per area, the rest batch |
| Option tables: accepted, noted, refused | pytest | `cmd_<command>_options_truth.json` | everyday (one looped test per area) |
| Saved page per command: layers, titles, axes, hover fields | pytest on the built model | example lines in the corpus | everyday for one command per area, the rest batch |
| Same picture | image pair (`scripts/corpus/pairs.py`) | `docs/bugs/pairs/` | by hand, per section |
| Filter recount (where T-57.17 chose it) and click on `cchart`; the "not updated" cue on `screeplot` | headless Chrome on the saved page, files from disk; pytest on the built model for the cue | -- | release; everyday for the cue |
| Notebook inline: bayesgraph diagnostics, cluster dendrogram | notebook tier | -- | `make test-notebook` |
| Soft-cap notes | pytest | -- | everyday |

- **Tiers (M16, U-4):** with about 55 commands the everyday tier holds one looped test per area and one saved-page test per area; per-command saved-page tests go to the batch tier.  No allowance (A-27).
- **Subset (M15, A-26):** notebook: `bayesgraph diagnostics` (a combined picture inline) and `cluster dendrogram`.  Headless Chrome on the saved page: `cchart` (filter recount, linked selection of units) and `screeplot` (cue).
- **Not written (A-26):** tests of help, CHANGELOG, gallery or guide wording, of file lists, of source text.  A changed behaviour rewrites its existing test.
- **Verify:** each section's verify step runs `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` (A-33).

## Risks and rulings needed

Risks:

1. **Size.**  About 55 commands and kinds; three large ados.  Mitigation: the split of Q-57.1; W0 traces everything before any section is written in full.
2. **Unexamined commands.**  About 20 of the commands were not read beyond the file name ([S] B.13).  Mitigation: T-57.12; a command that turns out to need new drawing is reported at the W0 checkpoint, not built.
3. **Dependence on earlier layout pieces.**  Combined panels, the label-only second axis, forced aspect and weight-sized markers are assumed from WP-54 to WP-56.  Mitigation: T-57.4.
4. **bayesgraph page weight.**  Trace plots of long chains for many parameters.  Mitigation: measured soft cap (T-57.8, M12).
5. **Test time.**  Mitigation: tiers above.
6. **Results that only exist after another command.**  Tests need fitted models (teffects, irt, bayes, lasso, meta set): slow set-up in cert.  Mitigation: one fitted model per cscript block, shared by its cases; measured block seconds in the shard table.

Rulings needed from the maintainer:

- **Q-57.1 Split.**  Proposed, plainly: yes, make this two work packages.  WP-57a: control charts, serrbar, cusum, dendrogram, the multivariate plots, the meta plots, power/ciwidth/gsdesign/gsbounds, lasso (sections 57-01 to 57-08).  WP-57b: treatment effects, irtgraph, bayesgraph, bmagraph (57-09 to 57-14), with its own W0 and close.  To rule: the split itself; the version numbers (proposed 0.7.0 and 0.7.1, so WP-58 to WP-60 keep theirs).
- **Q-57.2 Computing commands with a `graph` option.**  `dash power ...` and `dash ciwidth ...` without `graph`, `dash gsdesign ...` without `graph`: refuse, or run Stata's command and draw nothing?  Proposed: the rule WP-55 and WP-56 set for `roctab` and `tabodds` without `graph`.
- **Q-57.3 Graphs with no data rows.**  power, ciwidth, gsdesign and gsbounds graphs come from no dataset.  Does the "not updated" cue show on them under a page filter, or nothing?  Proposed: nothing, since no row of the filtered data is behind them; documented.
- **Q-57.4 biplot and dendrogram under a filter.**  Recomputing a biplot is clear in rule; on a saved page it means the decomposition as page JavaScript, or the "not updated" mark (T-57.17).  A dendrogram is drawn from stored cluster variables: filtering rows does not re-cluster.  Proposed: the dendrogram is treated as Stata-computed (cue shown), although [S] classes its drawing as T.
- **Q-57.5 Costly parity.**  Any picture whose first pair shows a costly difference stops for a ruling (M6); candidates: `bayesgraph diagnostics` panel spacing, `power` titles and notes.

## Not in this WP

- `meta forestplot` and `grmap`: WP-58.
- H2O graphs, community-written commands, `palette`, `ml graph`, `ml plot`, rreg's graph (M25).
- Any new graph type or drawing kind: a command found at W0 to need one is reported, not built here.
- Re-fitting a model when a page is filtered (PRD section 7).
- Overlaying these commands with other plots (M9).
- The Bokeh-only `dash heatmap` (WP-59); `bmagraph varmap` does not wait for it unless T-57.9 shows otherwise.

## Notes

- to confirm at execution: A-11 names WP-54's computed commands and WP-59's types; this outline applies the same per-command choice (recount in page JavaScript, or the "not updated" mark) to WP-57's data-drawn commands (TR-57.11, T-57.17).
- to confirm at execution: `tables/first_words.tsv`, `dash_render_graph.py`, `dash_render_cmd.py`, `GlyphMapper._map_shapes`, `dash_agg_shapes` and `gmatrix` do not exist at `a744871a`; WP-52 to WP-54 create them, and their names are read again at W0.

## Deferred until the served application returns

- Served recompute of the data-drawn commands (biplot, the five control charts, serrbar, cusum; the dendrogram per Q-57.4) under a filter.
- Served test of `cchart`: filter recompute and linked selection of units.
- Served test of `screeplot`: the "not updated" cue.
