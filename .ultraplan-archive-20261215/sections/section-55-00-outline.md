# WP-55 outline: graphs from a fitted model

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

> Read `index.md`, "Phase 4 review (24nov2026)", first: it amends this file where they differ.

> Version at close: 0.5.0 · Depends on: WP-54 closed · Risk: red · Planned sections: 11 · Subset tested in a notebook: `dash marginsplot` (inline, right after `margins` in the same cell)

Sources: [S] = `../research/stata-commands.md`, [C] = `../research/codebase.md`.  Every "how it draws" entry of [S] B is from the ado text, not a traced run; several commands of this WP were not examined beyond a file name ([S] B.13).  W0 traces each.

## Overview

After WP-54, dash draws Stata's data-only commands on the commands framework (`_dash_cmd`, keys `c_<command>`), with the panel grid, the label axis and the results route in place.  It draws nothing that depends on a fitted model: `dash rvfplot` or `dash marginsplot` is refused.

WP-55 adds the graphs Stata draws from estimation or `margins` results.  The rule is M8: **Stata computes the points, dash draws them, and under a filter the graph stays as drawn and is marked "not updated"**.  dash never re-fits a model (PRD section 7).  The mechanism exists for fits: Stata-side `_dash_fit_points` (`dash.ado`) writes the points into the plot's options at registration, Python draws them with `_fit_points_draw` (`dash_render_glyphs.py`), and `_frozen_layer_tag(kind="fit")` (`dash_render_renderer.py`) gives the cue ([C] 3.6).  This WP builds the general form of that route for whole commands, then the commands.

Two commands of the group are not model-based: `roctab` and `roccomp` draw from data (class T in [S] B.4) and are computed by dash, as WP-54's commands are.

The estimation results (or, for `marginsplot`, the results of `margins`) must be in memory when the dash command runs; when they are not, the user gets Stata's own error (M7).

## Commands and types

Keys follow PD-52.1.  "Named source" is what [S] names for getting the plotted numbers without drawing; "none named" means the route is a W0 measurement (T-55.1).

| Typed | Key | Who computes ([S] class) | How it is drawn ([S] file, line) | Named source of points; results | Hardest part |
|---|---|---|---|---|---|
| `dash rvfplot` | `c_rvfplot` | Stata (S) | `r/rvfplot.ado` 22: scatter of residuals on fitted values; titles from the variable labels | `predict, resid` and `predict, xb` | Small; the pattern-setter for the route |
| `dash rvpplot varname` | `c_rvpplot` | Stata (S) | `r/rvpplot.ado` 48: scatter of residuals on the variable | `predict, resid` | Small |
| `dash avplot varname` | `c_avplot` | Stata (S) | `a/avplot.ado` 189: scatter of e(y\|X) on e(x\|X), line with `lstyle(refline)`, note "coef = , se = , t = " | two auxiliary regressions inside Stata on e(sample); r(coef), r(se) | Stata re-fits; e() must be as before afterwards |
| `dash avplots` | `c_avplots` | Stata (S+combine) | `a/avplots.ado` 42: `graph combine` of one avplot per regressor | as avplot, per regressor | WP-54's panel grid; factor-variable and interaction terms |
| `dash cprplot varname [, lowess mspline]` | `c_cprplot` | Stata (S) | `c/cprplot.ado` 102: scatter + line `b*x` + optional lowess or mspline layer | resid + b*x from `predict` and e(b) | The optional smooth layers: computed by Stata too, or by dash's existing lowess and mspline on Stata's points (T-55.3) |
| `dash acprplot varname [, lowess mspline]` | `c_acprplot` | Stata (S) | `a/acprplot.ado` 133: as cprplot; re-fits with x squared added | none named | The re-fit |
| `dash lvr2plot` | `c_lvr2plot` | Stata (S) | `l/lvr2plot.ado` 37: scatter of leverage on normalized residual squared, `yline` and `xline` at the means | `predict, hat`; residuals | Small |
| `dash lroc [depvar] [, beta() nograph]` | `c_lroc` | Stata (S) | `l/lroc.ado` 62: connected sensitivity on 1 - specificity, labels `0(.25)1` with grid, line y=x, note "Area under ROC curve = #" | none named for lroc; r(area), r(N) | The cutoff series: `lsens`'s `genprob() gensens() genspec()` give all three (candidate) |
| `dash lsens [, genprob() gensens() genspec() nograph]` | `c_lsens` | Stata (S) | `l/lsens.ado` 62: connected sensitivity and specificity on the probability cutoff | its own `gen*()` options; r(N) | Small |
| `dash roctab refvar classvar [fw], graph [lorenz summary ...]` | `c_roctab` | **dash** (T) | `r/roctab.ado` 391 (ROC form, read) and 215 (lorenz form): connected curve + reference line | r(area), r(se), r(lb), r(ub), r(N), r(gini), r(pietra), r(cutpoints) | The standard error and interval methods behind r(se), r(lb), r(ub) |
| `dash roccomp refvar classvar [classvars] [fw], graph [by() separate binormal norefline]` | `c_roccomp` | **dash** (T); Stata with `binormal`, which runs `rocfit` | `r/roccomp.ado` 328-344: one connected line per classifier or group + reference line; legend labels carry the ROC area | r(N_g), r(p), r(df), r(chi2), r(V) | The chi-squared test of equal areas (r(V)); legend label text unread |
| `dash rocplot [, confband level()]` | `c_rocplot` | Stata (S; e() of `rocfit`) | `r/rocplot.ado` 202: optional CI layer, scatter of TPF on FPF, fitted line, reference | none named; r(area), r(se), r(N) | Source of the fitted curve and band |
| `dash rocregplot [, at#() roc() invroc() classvars() bfile() btype() ...]` | `c_rocregplot` | Stata (S; e() of `rocreg`) | `r/rocregplot.ado` (3,856 lines) 1166: ROC lines, reference function, `rcap` CIs at `roc()`/`invroc()` points, scatter points | none named; bootstrap CIs read from `bfile()` | Size; option surface |
| `dash npgraph` | `c_npgraph` | Stata (S; after `npregress kernel`) | `l/lpoly_npreg.ado` 381: scatter + fitted line | none named | Not examined |
| `dash fracplot [varlist]`, `dash fp plot` | `c_fracplot`, `c_fp_plot` | Stata (S) | `f/fracplot.ado` 107: CI `rarea` (`pstyle(ci)`), scatter of partial residuals, fit line; `f/fp.ado` 245 | none named | Not examined beyond the call |
| `dash marginsplot [, xdimension() plotdimension() bydimension() graphdimension() horizontal noci recast() recastci() ...]` | `c_marginsplot` | Stata (S) | `m/marginsplot.ado` 551/554: per plot-dimension level a connected line of `_margin` and an `rcap` of the interval (order swapped when the CIs are areas); `by()` or separate graphs for the other dimensions; title by kind of margin | r(b), r(V), r(at), r(table) of the preceding `margins`; the ado checks `r(cmd)`/`r(cmd2)` is `margins` and exits 301 otherwise (lines 41-64) | The dimension rules (1,313 lines, not examined) |
| `dash estat coefplot` after `ivqregress` | `c_estat_coefplot` | Stata (S) | `i/ivqreg_coefplot.ado` 296: line, CI area, and a 2SLS reference | none named | Not examined; the key is shared with other `estat coefplot` forms |
| `dash estat waldplot` after `ivqregress` | `c_estat_waldplot` | Stata (S) | `i/ivqreg_waldplot.ado` 236 | none named | Not examined |
| `dash estat coefplot` after `sqreg` | `c_estat_coefplot` | Stata (S) | `s/sqreg_coefplot.ado` 293: line, CI area, and an OLS reference; reached through `s/sqreg_estat.ado` 16 | none named | Dispatch on `e(cmd)` |

## User stories

- US-55.1 As a Stata user with existing code, I want `regress ...` followed by `dash rvfplot` or `dash avplots` to show the picture Stata draws, so that my diagnostics move to dash unchanged.
- US-55.2 As a Stata user with existing code, I want `margins ...` followed by `dash marginsplot` with my `xdimension()` and `plotdimension()` choices to lay the results out as `marginsplot` does, so that I do not rebuild the graph by hand.
- US-55.3 As a Stata user, I want Stata's own error when no model or no `margins` result is in memory, so that I recognise the problem.
- US-55.4 As a dashboard builder, I want model graphs to stay as drawn and be clearly marked when a reader filters the page, so that nobody reads them as re-fitted.
- US-55.5 As a reader of dashboards, I want hover on a margin to show its level labels, its value and its interval, and on a residual point the row's values, so that I can read the graph.
- US-55.6 As a notebook user, I want `marginsplot` and the diagnostics drawn by dash under `%dash on`, so that model output in my notebook is interactive.
- US-55.7 As a Stata user, I want my estimation results, my data and my `r()` results to be exactly what Stata's command would have left, so that the code after the graph still works.

## Business requirements

- BR-55.1 Each command of the table is a first word (or first two words) of `dash` and accepts every option Stata's command accepts, with Stata's shortest spellings; an option not drawn is named in a note and in the help (M1, M5).
- BR-55.2 With no suitable results in memory, dash gives the return code and message Stata's command gives (M7).
- BR-55.3 After a dash command of this WP, e(), the data in memory, the sort order and Stata's graphs in memory are as before it, apart from the variables Stata's command itself would have created; r() holds Stata's results plus `r(filename)` (M7).
- BR-55.4 The plotted numbers are Stata's own, to the precision they are stored at registration (M8).
- BR-55.5 Under a filter a model-based graph is not re-computed; its layers carry the "not updated" cue and the status line dash uses today for fits from Stata's points (M8).  `roctab` and `roccomp` (without `binormal`) are re-computed (M8).
- BR-55.6 Each command's picture is compared with Stata's as a whole-image pair; differences are fixed, closed under D88/D89, or documented; a costly one stops for a ruling (M6).
- BR-55.7 `by()` works wherever Stata's command takes it; none of these commands can be overlaid through `||` or parentheses (M9).
- BR-55.8 Hover and `table` list what is drawn: one row per point, margin or curve point (M11).
- BR-55.9 The everyday run's time is recorded at the WP's start and close when the maintainer asks for the run, and a test that makes it slow goes to the batch or release tier (M16, U-4, A-27); help, gallery, guide, notebook rewriter, CHANGELOG and version 0.5.0 are done before close (M24).

## Technical requirements

- TR-55.1 **File set.** All code goes in `_dash_cmd.ado`, `dash_cmd.mata` and the renderer part `dash_render_cmd.py`, which WP-54 created (PD-52.2, A-28).  The part runs in the renderer's one namespace: it calls the existing mappers, the fit-point code and the family code by name; there is no sibling loader, registry or `host`.
- TR-55.2 **Entry.** Rows added to `tables/first_words.tsv` (A-30), written out by `scripts/gen_tables.py`.  `fp plot` and `estat coefplot|waldplot` are two-word commands: they use the table's `second word` column, and an `estat` row uses its `chooser` column to pick its key from `e(cmd)` as Stata's `estat` does (`s/sqreg_estat.ado` 6-17).  This WP writes the first chooser rule; what is still to rule is Q-55.7.
- TR-55.3 **The Stata-computes route.** One program, `_dash_cmd_stata_points`, in `_dash_cmd.ado`: it holds the user's r() and e() as needed, obtains the plotted series by the route T-55.1 selects for that command, writes them into the plot's options in the form `_dash_fit_points_json` uses ([C] 3.6; the private file route for large point sets and the 100,000-point cap of `_dash_fit_points_of` apply), and restores what it held.  Each command contributes a small recipe: which series, which layers, which titles and notes.
- TR-55.4 **Drawing.** The key's mapper draws each layer from the stored points with the existing mappers (scatter, line, connected, rarea, rcap, function lines as stored points), on WP-54's layer contract.  Every layer is tagged through `_frozen_layer_tag(..., kind="fit")`, so `_collect_frozen_layers` and `_stale_cue_args` give the cue.
- TR-55.5 **Cue text.** The saved page's cue is reused: the legend suffix `" (unfiltered)"` (`_DASH_STALE_SUFFIX`, `dash_render_core.py`) and the filter area's status line (`_DASH_STALE_STATUS_HTML`, `dash_render_renderer.py`).  That status line ends "a saved page does not recompute them; dash serve does", which is not true of a model-based graph (dash never re-fits) and names a suspended command: its wording for these layers, and whether the legend suffix fits a graph whose legend is not drawn (most diagnostics use `legend(nodraw)`), are T-55.8.
- TR-55.6 **Results.** r() comes from Stata's command (PD-52.16); `r(filename)` is added last.  Because `dash` runs programs of its own before it routes, the user's r() (needed by `marginsplot`) and e() must be shown to survive to the route, or be held at the first line of `dash` (T-55.2).
- TR-55.7 **Errors.** Stata's own check is run, not copied: the route lets Stata's command (or the same guard it uses) produce the message and code.
- TR-55.8 **roctab, roccomp.** Computed by dash as WP-54's commands are (TR-54.6).  Both are re-computed under a filter (BR-55.5), so each calculation is written once as a function of the page script, called by the build through the engine (`_dash_js`) and by the page from its filter callback; no Python twin, and where `cmd_roctab_data` or `cmd_roccomp_data` is kept as the Python caller the pair is registered in `test/js_twins.py` (A-32).  r() by the route WP-54's Q-54.1 ruled.  `roccomp, binormal` uses the Stata-computes route.  Everything else in this WP is computed once by Stata (P4-5) and is not page JavaScript.
- TR-55.9 **avplots.** WP-54's panel grid, one panel per regressor, each panel a stored-points recipe.
- TR-55.10 **marginsplot.** The recipe reads the result set of the preceding `margins`; the layout (which variable is on x, which makes the plots, which makes panels, which makes separate graphs; titles; axis labels; legend) follows the rules T-55.5 measures and stores as `test/fixtures/marginsplot_rules_truth.json`.  A `graphdimension()` yields several graphs from one command: how they are named and registered is Q-55.4.
- TR-55.11 **Lists.** The truth script per merge rule R1, fixtures per R7, and R6 as A-34 restates it: `version 19` in every new program, an entry in `test/function_test_map.py` for every new Python function, a `dash.pkg` line for every new file, the file set's guard for every new Mata function called from ado code; tables through `tables/*.tsv` and `scripts/gen_tables.py`.

## Planned sections

| Section | Slug | What it delivers | Depends on | Risk | Batch |
|---|---|---|---|---|---|
| 55-01 | trial-run-w0 | W0: `test_wp55_truth.cscript`, CHANGELOG `## 0.5.0`, trials T-55.1..T-55.11, `../research/trial-run-55.md`, the per-command route table, maintainer checkpoint (Q-55.1 before any other section) | WP-54 | red | 55.0 |
| 55-02 | stata-points-route | `_dash_cmd_stata_points`, storage, r()/e() holding, cue on every layer, two-word and `estat` entry rule, Stata's errors, state-unchanged tests; `rvfplot` as the first command | 55-01 | red | 55.1 |
| 55-03 | regression-diagnostics | `rvpplot`, `lvr2plot`, `avplot`, `cprplot`, `acprplot` with their optional smooth layers | 55-02 | yellow | 55.2 |
| 55-04 | avplots | `avplots` on the panel grid | 55-03 | yellow | 55.3 |
| 55-05 | roc-logistic-data | `lroc`, `lsens` (Stata computes); `roctab`, `roccomp` (dash computes; `binormal` through Stata) | 55-02 | yellow | 55.2 |
| 55-06 | roc-fitted | `rocplot`, `rocregplot` | 55-02 | red | 55.3 |
| 55-07 | np-fp-plots | `npgraph`, `fracplot`, `fp plot` | 55-02 | yellow | 55.3 |
| 55-08 | marginsplot-core | Result reading for plain `margins`; default dimension choice; `xdimension()`, `plotdimension()`, `bydimension()`; titles, axis labels, legend; CIs | 55-02 | red | 55.4 |
| 55-09 | marginsplot-options | `graphdimension()`, `horizontal`, `noci`, `recast()`, `recastci()`, `plotopts()`, `plot#opts()`, `ciopts()`, `ci#opts()`, label options, `margins` with `dydx()`, `at()`, `contrast`, `pwcompare`, `post` | 55-08 | red | 55.5 |
| 55-10 | quantile-regression-plots | `estat coefplot` and `estat waldplot` after ivqregress; `estat coefplot` after sqreg | 55-02 | yellow | 55.4 |
| 55-11 | docs-notebook-close | Help, Differences and Unsupported entries, notebook rewriter words, gallery, guide, version 0.5.0, ROADMAP, WE | all | yellow | 55.6 |

Every section's verify runs `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` (A-33); each command joins the output record's inputs in the section that lands it.

## Measurements W0 must make

Stata batch runs go through `scripts/stata_slot.sh`.

- T-55.1 **Where the points come from, per command.** For each command, try the candidates and record which give exactly the plotted numbers:
  (a) the command's own generate or saved-results options, where [S] names one (`lsens`'s `gen*()`; `predict` for rvfplot, rvpplot, lvr2plot; r(table), r(at) for marginsplot);
  (b) running Stata's command with `nodraw` and a temporary `name()`, then reading the plotted data out of the graph Stata holds in memory (the series, the titles and notes, the axis labels), and dropping the graph;
  (c) re-deriving with the statements the ado uses (`predict`, auxiliary regressions) inside dash's program.
  Why: [S] names no source for lroc, acprplot, rocplot, rocregplot, npgraph, fracplot, fp plot and the quantile-regression plots.  How: for (b), a batch run that draws with `nodraw`, lists what is readable, and compares it with an exported SVG of the same graph; record also what (b) changes (the current graph, graphs in memory, r(), e(), the data, the sort order, `c()` settings).  M3 excludes conversion of Stata's drawn graph as the *user's* way in; it does not speak of an internal source of points.  The choice is Q-55.1.
- T-55.2 **Do r() and e() survive to the route?** After `margins`, call `dash marginsplot` in a trial tree where the route prints `r(cmd)`; the same for e() after `regress`.  Why: `dash.ado` runs guard programs first, and `_dash_fit_points` runs estimations for fits with `estopts()` ([C] 3.6).  How: batch run.
- T-55.3 **Traced twoway call of every command** with and without each option that adds a layer; titles, notes and legend labels from SVG text runs (roccomp's legend text and several titles are unread in [S]).
- T-55.4 **Errors.** For each command: no estimates; the wrong estimator; estimates whose data have changed; `marginsplot` when the last command was not `margins`; `margins, post` then `marginsplot`; `marginsplot using`.  Return codes and messages recorded.
- T-55.5 **marginsplot's dimension rules.** Over a grid of `margins` calls (one factor; two and three factors; a continuous `at()` with several values; `dydx()` of one and several variables; `over()`; `contrast`; `pwcompare`; several outcomes or equations), record for the default and for each dimension option: the x variable and its ticks and labels, the lines and their legend labels, the panels and their titles, the number of graphs, the title, the y title, the CI form.  How: traced twoway call plus SVG text runs; one fixture row per call.  Why: the rules are 1,313 lines of unexamined ado.
- T-55.6 **avplot and acprplot leave e() unchanged?** `ereturn list` digests before and after Stata's command; the same after dash's route.
- T-55.7 **Per-observation points and row identity.** For rvfplot, rvpplot, lvr2plot, cprplot: can each stored point carry the page's row id, so that linked selection works on them?  Why: Q-55.3.
- T-55.8 **The cue on a legend-less graph.** What a reader sees on a filtered saved page for a graph with no legend, and what the status line should say for layers Stata computed from a model (TR-55.5).  How: headless Chrome on a saved page.
- T-55.9 **by().** Which commands take `by()` (through their twoway options) and what Stata draws.
- T-55.10 **roctab and roccomp numbers.** dash's computed curve, area, standard error and bounds against Stata's for each `roctab` method option; roccomp's test.  Largest differences recorded.
- T-55.11 **Sizes and speed.** rocregplot and marginsplot with many levels: stored-point counts, registration time (Stata runs the command once more than the user typed), page size against a twoway page.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| Stored points drawn as the right layers, titles, notes, cue tag | pytest on built models from stored-point fixtures (no Stata at test time) | `cmd_<command>_truth.json` written by `scripts/extract_cmd_truth.do` | everyday |
| marginsplot layout over the rule grid | pytest loop over fixture rows | `marginsplot_rules_truth.json` | everyday (a slice), batch (the grid) |
| Points equal Stata's; r(), e(), data, sort order and graphs in memory unchanged; errors | cscript blocks in `test_wp55_truth.cscript` | T-55.1, T-55.4, T-55.6 | cert |
| roctab, roccomp computed values | pytest over fixture rows | `cmd_roctab_truth.json`, `cmd_roccomp_truth.json` | everyday |
| Image pairs per command | `scripts/corpus/pairs.py` | pair pages | by hand at hand-back (D90) |
| Saved page: `rvfplot` keeps its points and shows the cue under a filter; `roctab` is re-computed; hover fields | headless Chrome | built by the test | release |
| Notebook: `margins` then `marginsplot` in one cell | notebook tier | -- | `make test-notebook` |

There is no time allowance (A-27).  Python tests never start Stata; they read stored points from fixtures.  Every command is tested as a saved page; only `marginsplot` in a notebook; the served subset is in the list at the end (A-25).  No test checks help, CHANGELOG, README, gallery or guide wording, a file list or source text; a changed behaviour rewrites its existing test (A-26).

## Risks and rulings needed

Risks:

1. **No clean source of points for several commands.** Mitigation: T-55.1 before any section; Q-55.1 at the W0 checkpoint.
2. **Running Stata's command changes the user's session** (current graph, r(), possibly e()).  Mitigation: T-55.1 records every side effect; BR-55.3 is tested in the truth script for every command.
3. **marginsplot's rules.** Mitigation: the fixture grid of T-55.5 drives the code; two sections; a maintainer checkpoint on the first pairs.
4. **rocregplot's size (3,856 lines).** Mitigation: if route (b) is ruled in, the option surface costs little, since Stata parses it; if not, expect a cost report and a ruling (DISCOVERY: stop and ask).
5. **r() lost before the route.** Mitigation: T-55.2; a hold at the top of `dash` if needed (A-14), covered by the existing r() tests.
6. **Registration is slower**: each model graph runs a Stata command.  Mitigation: T-55.11.

Rulings the maintainer must make:

- Q-55.1 **Internal source of points.** May dash run Stata's own command with `nodraw` and read the plotted data from the graph in memory, as an internal source only (never offered to users, M3)?  If yes, for all model-based commands or only those with no named source?  If no, the commands with no named source need re-derivation from the ado's statements, command by command.
- Q-55.2 **Graph option absent.** `roctab` and `roccomp` draw only with `graph`; `lroc` and `lsens` take `nograph`.  What does `dash roctab y x` without `graph` do: Stata's table and no dash graph, Stata's table and the graph, or a refusal?  The same question recurs in WP-56 (`ltable`, `tabodds`, `strate`, `stci`, `varstable`).
- Q-55.3 **Filters on per-observation diagnostics.** The points of rvfplot and its kin are one per data row.  Under a filter: keep all points with the cue (M8 as written), or hide the filtered-out rows' points (each remaining point is still correct for the full-sample model)?
- Q-55.4 **Several graphs from one command** (`marginsplot, graphdimension()`): how are they named, saved and registered, given PD-52.5's one graph per entry?
- Q-55.5 **`addplot()`** on these commands: as ruled for WP-54 (Q-54.2).
- Q-55.6 **The text Stata prints** (lroc's and roctab's tables and summary lines): reproduce by letting Stata's command print, or leave out?
- Q-55.7 **Amend the index**: `_dash_first_words()`'s contract for two-word commands and for `estat` words that dispatch on `e(cmd)`; `c_estat_coefplot` is one key serving ivqregress and sqreg here and hdidregress in WP-57.

## Not in this WP

- Re-fitting any model under a filter (PRD section 7).
- `estat sbcusum`, `estat acplot`, `estat aroots`, `stcurve` and the other time-series and survival graphs from models (WP-56).
- `screeplot`, `tebalance`, `irtgraph`, `power`, the lasso plots, `estat coefplot` after hdidregress and the rest of WP-57; `meta forestplot` (WP-58).
- `rreg`'s graph, `ml graph`, `ml plot` (M25); community commands such as `coefplot` (PRD section 7).
- Conversion of Stata's drawn graph as something the user asks for (M3).

## Notes

- To confirm at W0 (T-55.8): the status line's wording for model-based layers (TR-55.5).

## Deferred until the served application returns

- `dash rvfplot` on a served page: stays as drawn and shows the "not updated" cue under a filter, and its served test.
- `dash roctab ..., graph` on a served page: re-computed under a filter, and its served test (the same for `roccomp` without `binormal`).
- The served status text for layers Stata computed (the served half of TR-55.5 and T-55.8).
- Served emission of the stored-point drawing code of this WP (the served half of TR-55.4).
