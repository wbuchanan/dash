# WP-56 outline: time series, survival, epidemiology

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

> Read `index.md`, "Phase 4 review (24nov2026)", first: it amends this file where they differ.

> Version at close: 0.6.0 · Depends on: WP-55 closed · Risk: red · Planned sections: 13 · Subset tested in a notebook: `dash sts graph, by()` (inline, with the risk table)

Sources: [S] = `../research/stata-commands.md`, [C] = `../research/codebase.md`.  Every "how it draws" entry of [S] B is from the ado text; the commands of [S] B.13 were not examined beyond a file name and, where this outline cites a line, one `graph twoway` call.  W0 traces each.

## Overview

After WP-55, dash has both routes for a standalone command: dash computes and re-computes under filters (WP-54), or Stata computes and dash draws with the "not updated" cue (WP-55).  It has the panel grid with shared outer titles, the label axis, the forced aspect and the two-word entry rule.  It draws no time-series, survival or epidemiology graph.

WP-56 adds 38 command forms in three groups.

- **Time series.** `ac`, `pac`, `cumsp`, `pergram`, `xcorr`, `wntestb`, `xtline` are drawn from `tsset`/`xtset` data and computed by dash.  `fcast graph` draws variables that `fcast compute` left in the data.  The `irf` graphs draw from the active irf file.  `estat sbcusum`, `varstable`, `vecstable`, `estat aroots`, `estat acplot`, the `bayesirf`, `bayesfcast` and `bayesvarstable` graphs and the `lpirf`/`ivlpirf` graphs draw from estimation results: Stata computes.
- **Survival.** `sts graph` (curves computed by dash; its risk table needs new drawing code, [S] class C for that part), `ltable ..., graph`, and the model-based `stcurve`, `stphplot`, `stcoxkm`, `stintphplot`, `stintcoxnp`, `estat gofplot`, `estat phtest, plot()`.
- **Epidemiology.** `tabodds ..., graph|ciplot`, `strate ..., graph`, `stci ..., graph`, `pkexamine`: drawn from data.

Data that are not `tsset` or `stset` give Stata's own error (M7).  The new drawing pieces are step curves with step-shaped confidence bands and the risk table: rows of numbers under the x axis lined up with its ticks.

## Commands and types

Keys follow PD-52.1 (`c_sts_graph`, `c_irf_graph`, ...).  "T" = dash computes; "S" = Stata computes (WP-55's route).

| Typed | Class in [S] | How it is drawn ([S] file, line) | Results, variables | Hardest part |
|---|---|---|---|---|
| `dash ac v [, lags() generate() level() fft nograph]` | T | `a/ac.ado` 176: `rarea` band (`pstyle(ci)`) + droplines; `yticks(0, grid gmin gmax notick)`; note "Bartlett's formula for MA(q) 95% confidence bands"; default lags min(floor(n/2)-2, 40) | `generate()`; no r() | Bartlett standard errors; gaps in the time variable; `addplot` uses `graph addplot ..., norescaling` (219) |
| `dash pac v [, lags() generate() level() yw srv]` | T | `p/pac.ado` 224: band + droplines + optional `srv` scatter (`pstyle(p2)`); note "95% Confidence bands [se = 1/sqrt(n)]" | `generate()` | Partial autocorrelations by regression (or Yule-Walker) computed by dash |
| `dash xcorr y x [, lags() generate() table noplot]` | T | `x/xcorr.ado` 126: droplines on `yaxis(1 2)`, labels `-1(.5)1` on both axes, title "Cross-correlogram" | `generate()` | `table` prints text; the label axis |
| `dash pergram v [, generate() nograph]` | T | `p/pergram.ado` 90: connected log periodogram for frequencies to .5, `yaxis(1 2)`, labels `-6(2)6`, title "Sample spectral density function" | `generate()` | The FFT scaling Stata uses |
| `dash cumsp v [, generate()]` | T | `c/cumsp.ado` 72: connected cumulative spectral distribution, labels `0(.2)1` on both y axes | `generate()` | As pergram |
| `dash wntestb v [, level() table]` | T | `w/wntestb.ado` 94: scatter + reference line + two limit lines (`pstyle(ci)`), note with Bartlett's B and its p-value | r(stat), r(p) | The statistic and p-value |
| `dash xtline varlist [, overlay i() t() ...]` | T (+by) | `x/xtline.ado` 139: `line yvars t, by(id)`; 127: with `overlay` one line per unit with a legend | none | Many panels: the existing `by_groups` limit refuses, unchanged (M12) |
| `dash fcast graph varlist [, noci observed differenced]` | T (+by) | `f/fcast_graph.ado` 188-192: CI `rarea`, forecast line (`p1line`), observed line (`p2line`), one `by()` panel per variable, data reshaped long | values already in the data | Finding the `fcast compute` variables; Stata's error when absent |
| `dash irf graph stat [, irf() impulse() response() noci level() lstep() ustep() individual iname() isaving() byopts()]` | S (file made by `irf create`); the drawing is T+by | `v/varirf_graph.ado` 638: CI `rarea`s + lines, `by(irfname impulse response)`, labels `#4`; `individual` draws separate graphs (683) | reads the active .irf dataset | Reading the irf file; `individual` makes several graphs |
| `dash irf cgraph (spec) (spec) ...` | S+combine | `v/varirf_cgraph.ado` 717-857: one panel per spec, `graph combine` | as above | The panel grid; spec parsing |
| `dash irf ograph (spec) ...` | S | `v/varirf_ograph.ado` 280-430: overlaid lines and bands in one graph | as above | Spec parsing; legend labels |
| `dash bayesirf graph|cgraph|ograph`, `dash lpirf`/`ivlpirf` irf graphs | S | "as irf"; `i/ivlpirf_estat.ado` 109: `rarea` band + line.  Otherwise not examined | not examined | Not examined |
| `dash bayesfcast graph` | S | via `_/_varfcast_graph.ado`; not examined | not examined | Not examined |
| `dash estat sbcusum [, generate() nograph ols]` | S | `s/sbcusum.ado` 235-239: band `rarea` ("95 % CI") + line | r(cusum), r(cvalues), r(statistic), r(level), r(df), r(tmins), r(tmaxs); `generate()` | Small on WP-55's route |
| `dash varstable, graph`, `dash vecstable, graph`, `dash estat aroots`, `dash bayesvarstable` | S | `_/_arma_grcroots.ado` 110, `_/_vec_grcroots.ado`: roots as a scatter with the unit circle drawn as `function y = sqrt(1-x*x)` halves, square aspect | not examined | The forced aspect; the circle |
| `dash estat acplot` (after arima, arfima) | S | `_/_estat_acplot.ado` 158: `rcap` intervals + points of the parametric autocorrelations | not examined | Not examined |
| `dash sts graph [, by() strata() failure cumhaz hazard survival ci risktable() atrisk censored() lost enter per() tmax() tmin() noorigin adjustfor() plot#opts() ciopts() ...]` (and `dash sts` if T-56.9 shows Stata takes it) | T for curves; **C** for `risktable` | `s/sts.ado` (5,393 lines) 3848: one `graph twoway` of step lines per group; CIs 3207-3238 as `rarea ..., connect(stairstep)` or `rline`; at-risk and lost labels 3108-3122 as invisible markers with labels at position 0; censor ticks; the risk table under the x axis (scheme `textboxstyle sts_risktable`, `gsize sts_risktable_tgap/lgap`); the graph is built in two passes when a risk table is asked for (2540-2600) | `sts generate` and `sts list` give every plotted number without drawing | Size; the risk table; the smoothed hazard's kernel and boundary rule |
| `dash ltable timevar [failvar], graph [survival failure hazard by() overlay ci ...]` | T (+by) | `l/ltable.ado` 343: CI `rcap` + connected line, `by()` panels; 406-418 overlay form | the printed table; `saving()` | Stata prints a table too (Q-56.3) |
| `dash stcurve [, survival hazard cumhaz cif at#() kernel() width() outfile() range()]` | S | `s/stcurve.ado` 1350-1421: one line per `at()` set, stairstep for some models, titles from the model | `outfile(filename)` saves the plotted points | Titles per estimator |
| `dash stphplot, by()|strata() [adjust() zero nonegative nolntime]` | S (T possible for plain `by()`, per [S]) | `s/stphplot.ado` 198-209: one connected line per group of -ln(-ln S) on ln(time) | none named | Fits `stcox` inside when adjusted |
| `dash stcoxkm, by() [ties() separate obs#opts() pred#opts()]` | S | `s/stcoxkm.ado` 229: observed stairstep + predicted line per group | none named | Fits `stcox` inside |
| `dash stintphplot`, `dash stintcoxnp` | S | `s/stintphplot.ado` 346, `s/stintcoxnp.ado` 296: interval-censored forms of the two above; both require `interval(var var)` | not examined | Not examined |
| `dash estat gofplot` (after streg, stintreg) | S | `s/st_gofplot.ado` (2,217 lines; twoway calls at 1497-1927), `s/stintreg_gofplot.ado`: Cox-Snell residuals' cumulative hazard against a 45-degree line | not examined | Size; `by` and several graph forms |
| `dash estat phtest, plot(varname)` | S | `s/stphtest.ado`: scaled Schoenfeld residuals + lowess | the test's r() | A graph that is an option of a test (Q-56.3) |
| `dash tabodds ..., graph` / `ciplot` | T | `t/tabodds.ado` 383: optional CI plot + connected odds (`pstyle(p1)`), y title "Odds" | not examined | Prints a table too |
| `dash strate ..., graph` | T | `s/strate.ado` 424: optional CI plot + scatter of rates | not examined | As tabodds |
| `dash stci ..., graph` | T | `s/stci.ado` 429: stairstep survivor line and further lines | not examined | Not examined |
| `dash pkexamine time conc [, ...]` | T | `p/pkexamine.ado` 307: connected concentration-time lines with markers `. none` | not examined | Not examined |

`corrgram` draws no graph ([S] B.5) and is not a dash word.

## User stories

- US-56.1 As a Stata user with existing code, I want `dash ac`, `dash pac` and `dash xcorr` to show the correlograms Stata draws, with its bands and notes, so that my time-series do-files move unchanged.
- US-56.2 As a Stata user with existing code, I want `dash sts graph, by(group) risktable ci` to show the curves, bands and the numbers at risk under the axis, so that I can publish the page in place of the picture.
- US-56.3 As a dashboard builder, I want survival curves, life tables and correlograms re-computed when a reader filters the page, so that the page stays truthful.
- US-56.4 As a dashboard builder, I want impulse-response, `stcurve` and stability graphs kept as drawn and marked under a filter, so that nobody reads them as re-estimated.
- US-56.5 As a reader of dashboards, I want hover on a survival curve to show the time, the estimate, its interval and the number at risk, so that I can read values off the step.
- US-56.6 As a Stata user, I want Stata's own message when my data are not `tsset` or `stset`, or no irf file is active, so that I recognise the problem.
- US-56.7 As a notebook user, I want these commands drawn by dash under `%dash on`.

## Business requirements

- BR-56.1 Each command form of the table is accepted with every option Stata accepts and Stata's shortest spellings; an undrawn option is noted and listed (M1, M5).
- BR-56.2 Data that are not `tsset`/`xtset` or `stset`, a time variable with gaps where Stata refuses them, a missing irf file, missing `fcast compute` variables and missing estimation results give Stata's return code and message (M7).
- BR-56.3 Class T commands are computed by dash and re-computed under a filter; class S commands are Stata's numbers, kept as drawn and marked (M8).
- BR-56.4 r() results, generated variables and saved files are what Stata's command leaves; `r(filename)` is added; the `tsset`/`stset` settings, the data, the sort order and e() are unchanged (M7).
- BR-56.5 Each picture is compared with Stata's as a whole-image pair, including step shapes, band shapes, the at-risk labels and the risk table's rows; differences are fixed, closed under D88/D89, or documented; a costly one stops for a ruling (M6).
- BR-56.6 `by()` works wherever Stata's command takes it; no overlays through `||` or parentheses (M9).
- BR-56.7 Hover and `table` list what is drawn: one row per lag, frequency, step or point (M11).
- BR-56.8 The risk table's numbers follow the curves under a filter, and stay lined up with the x axis when the reader zooms or pans.
- BR-56.9 The everyday run's time is recorded at the WP's start and close when the maintainer asks for the run, and a test that makes it slow goes to the batch or release tier (M16, U-4, A-27); help, gallery, guide, notebook rewriter, CHANGELOG and version 0.6.0 are done before close (M24).

## Technical requirements

- TR-56.1 **Files and entry.** `_dash_cmd.ado`, `dash_cmd.mata` and the renderer part `dash_render_cmd.py` (PD-52.2, A-28: one namespace, no sibling loader, registry or `host`); rows in `tables/first_words.tsv` (A-30) using its `second word` and `chooser` columns as WP-55 does (`sts graph`, `irf graph|cgraph|ograph`, `fcast graph`, `bayesirf ...`, `bayesfcast graph`, `estat sbcusum|aroots|acplot|gofplot|phtest`).
- TR-56.2 **Declared time and survival settings.** The entry program reads the `tsset`/`xtset` and `stset` settings Stata holds and puts what the calculation needs into the spec: the time variable, panel variable, delta and format; `_t`, `_t0`, `_d`, `_st`, weights and the `stset` id.  The check itself is Stata's (`a/ac.ado` 58 calls `_ts ..., sort onepanel`; `s/sts.ado` 9 calls `st_is 2 analysis`), so the message and code are Stata's.
- TR-56.3 **Time-series calculations**, one function per command (`cmd_ac_data`, `cmd_pac_data`, `cmd_xcorr_data`, `cmd_pergram_data`, `cmd_cumsp_data`, `cmd_wntestb_data`), ordered by the time variable with gaps treated as T-56.2 finds.  The rule under a filter is the one ruled at Q-54.3.  A calculation that is re-computed under a filter is written once, as a function of the page script that the build calls through the engine (`_dash_js`) and the page calls from its filter callback; it has no Python twin, and where the `cmd_<command>_data` name is kept in `dash_render_cmd.py` as its caller the pair is registered in `test/js_twins.py` (A-32).  A calculation ruled "kept and marked" is Python in `dash_render_cmd.py` (standard library, numpy, pandas; A-28).  Which is which is left to W0 (T-56.3, T-56.12).
- TR-56.4 **Survival calculations.** `cmd_sts_data` gives, per group, the step table: time, number at risk, failures, censored, lost, entered, the estimate (survivor, failure, Nelson-Aalen cumulative hazard), its standard error and interval by the method T-56.5 finds; the smoothed hazard is a kernel smooth of the hazard contributions.  `cmd_ltable_data` gives the life table.  One row per drawn step (PD-52.9's idea applied to steps), with member row ids for selection.  Where the curves are re-computed under a filter (BR-56.3; Q-56.7 for the smoothed hazard), the step table is built by a function of the page script run by the build through the engine too, as TR-56.3 states (A-32).
- TR-56.5 **Step curves and bands.** Step lines and step-shaped bands are drawn as Stata's `connect(stairstep)` draws them.  Whether dash's line and `rarea` mappers already take `connect(stairstep)` is T-56.6; if not, the step vertices are computed in the command's data function and drawn with the plain mappers.
- TR-56.6 **Risk table (new drawing piece).** Rows of text under the x axis, one row per group with a row title, a number at each requested time, lined up with the axis in data units so that zoom and pan keep them aligned; styled from the scheme's `sts_risktable` entries.  Its numbers are read from the step table of TR-56.4, so under a filter they are recounted by the same page function (BR-56.8).  Built as a reusable piece: [S] B.15 item 6 names forest-plot columns (WP-58) as the other user.  The design is settled by trial T-56.7.
- TR-56.7 **At-risk, lost, entered and censored marks** are text or tick layers at computed positions on the curves (existing marker-label and spike drawing).
- TR-56.8 **Stata-computed commands** use WP-55's `_dash_cmd_stata_points` and the cue.  Named sources where [S] gives one: `stcurve`'s `outfile()`, `estat sbcusum`'s `generate()` and r(), the .irf dataset for the irf graphs.  The rest follow the route ruled at Q-55.1.
- TR-56.9 **Root plots** use the forced aspect and draw the unit circle as stored points.
- TR-56.10 **irf cgraph** uses WP-54's panel grid.
- TR-56.11 **Results.** r() and generated variables by the route ruled at Q-54.1 (data-drawn) or from Stata's command (model-based) (PD-52.16).
- TR-56.12 **Scheme entries.** `sts_risktable` text and gap entries are added to the scheme truth for all 26 schemes (M14 names bar, box, dot and pie; this is an addition, Q-56.5).
- TR-56.13 **Lists.** The truth script per merge rule R1, fixtures per R7, and R6 as A-34 restates it: `version 19` in every new program, an entry in `test/function_test_map.py` for every new Python function, a `dash.pkg` line for every new file, the file set's guard for every new Mata function called from ado code; tables through `tables/*.tsv` and `scripts/gen_tables.py`.

## Planned sections

| Section | Slug | What it delivers | Depends on | Risk | Batch |
|---|---|---|---|---|---|
| 56-01 | trial-run-w0 | W0: `test_wp56_truth.cscript`, CHANGELOG `## 0.6.0`, trials T-56.1..T-56.12, `../research/trial-run-56.md`, maintainer checkpoint (including whether to split the WP, Q-56.1) | WP-55 | red | 56.0 |
| 56-02 | ts-settings-correlograms | Reading `tsset` settings and Stata's errors; `ac`, `pac`, `xcorr` with `generate()` and the label axis | 56-01 | red | 56.1 |
| 56-03 | spectral | `pergram`, `cumsp`, `wntestb` | 56-02 | yellow | 56.2 |
| 56-04 | xtline-fcast | `xtline` (panels and `overlay`), `fcast graph` | 56-02 | yellow | 56.2 |
| 56-05 | irf-graphs | `irf graph`, `irf cgraph`, `irf ograph`; then `bayesirf` and `lpirf`/`ivlpirf` graphs on the same recipes | 56-01 | red | 56.1 |
| 56-06 | ts-model-graphs | `estat sbcusum`, `varstable`, `vecstable`, `estat aroots`, `bayesvarstable`, `estat acplot`, `bayesfcast graph` | 56-01 | yellow | 56.2 |
| 56-07 | sts-curves | `stset` settings and errors; `sts graph` survivor, failure and cumulative hazard; `by()`, `strata()`, `ci`, `tmin`/`tmax`, `noorigin`, `per()`; steps and bands; filters and selection | 56-01 | red | 56.3 |
| 56-08 | sts-hazard-marks | Smoothed `hazard` with its kernel options; `atrisk`, `lost`, `enter`, `censored()` marks; `adjustfor()`; `plot#opts()`, `ciopts()` | 56-07 | red | 56.4 |
| 56-09 | risk-table | The risk-table piece and `risktable()` with its suboptions | 56-07 | red | 56.4 |
| 56-10 | ltable-stcurve-ph | `ltable ..., graph`; `stcurve`; `stphplot`; `stcoxkm` | 56-07 | yellow | 56.5 |
| 56-11 | st-interval-gof | `stintphplot`, `stintcoxnp`, `estat gofplot`, `estat phtest, plot()` | 56-10 | yellow | 56.6 |
| 56-12 | epidemiology | `tabodds ..., graph|ciplot`, `strate ..., graph`, `stci ..., graph`, `pkexamine` | 56-07 | yellow | 56.5 |
| 56-13 | docs-notebook-close | Help, Differences and Unsupported entries, notebook rewriter words (two-word commands), gallery, guide, version 0.6.0, ROADMAP, WE | all | yellow | 56.7 |

`sts graph` is three sections (56-07 to 56-09); T-56.4 decides whether 56-08 must itself be split.

Every section's verify runs `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` (A-33); each command form joins the output record's inputs in the section that lands it.

## Measurements W0 must make

Stata batch runs go through `scripts/stata_slot.sh`.

- T-56.1 **Traced twoway call of every command form**, with and without each option that adds a layer; titles, notes and legend labels from SVG text runs.  Why: [S] B.13 commands were not examined.
- T-56.2 **Errors and settings.** For each command: data not `tsset` / not `stset`; panel data where one panel is required; gaps in the time variable; no active irf file; no `fcast compute` variables; no estimates.  Return codes and messages.
- T-56.3 **Time-series numbers.** dash's values against `generate()` output for ac (with and without `fft`), pac (default and `yw`), xcorr, pergram, cumsp, and wntestb's r(stat), r(p): largest absolute difference, with gaps and with short series.
- T-56.4 **sts graph's full option list and its behaviour**, since [S] D left the list and the code around lines 3100-3900 unexamined: each option tried alone; which change the picture; the size of each part, to confirm or change the three-section split.
- T-56.5 **Survival numbers.** dash's step tables against `sts list` and `sts generate` (s, se(s), lb(s), ub(s), na, h, n, d) for weights, delayed entry, multiple records per subject, ties, `strata()`, `adjustfor()`; the interval method behind `ci`; the smoothed hazard's kernel, bandwidth and boundary rule against `sts graph, hazard` output.
- T-56.6 **Steps in dash today.** Do `dash line ..., connect(stairstep)` and `dash rarea ..., connect(stairstep)` draw Stata's steps?  How: image pairs on today's dash.
- T-56.7 **Risk table.** Geometry (row order, row titles, gaps, text size, where the rows sit against the axis title and legend), `risktable()` suboptions, the two-pass sizing; and a dash trial of text rows that stay lined up with the axis under zoom and pan.  How: SVG text positions; headless Chrome on a trial page; pair.
- T-56.8 **irf files.** The variables of an .irf dataset and how `irf graph` chooses panels, labels and the note; whether dash may read the file directly (it is a Stata dataset) or must go through Stata's command.
- T-56.9 **Words.** Shortest spellings of each command and second word; whether `sts` alone draws as `sts graph` does; Stata's refusal words for `||`.
- T-56.10 **Graphs that are options.** What Stata prints and draws for `ltable`, `tabodds`, `strate`, `stci`, `varstable`, `vecstable`, `estat phtest` with and without the graph option.  Why: Q-56.3.
- T-56.11 **Root plots.** Circle, aspect, labels and marker rules for `varstable, graph`, `vecstable, graph`, `estat aroots`.  How: SVG; pair.
- T-56.12 **Speed and size.** `sts graph` at 100,000 subjects and 20 groups; `xtline` at 200 panels; `ac` at 50,000 periods: build time and page-open time against twoway pages of the same rows; whether a soft cap (M12) is needed.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| Time-series values per command | pytest loops over fixture rows | `cmd_<command>_truth.json` from `scripts/extract_cmd_truth.do` | everyday (small series), batch (gaps, long series) |
| Survival step tables, intervals, hazard smooth | pytest loops over fixture rows | `cmd_sts_truth.json`, `cmd_ltable_truth.json` | everyday (one data set), batch (weights, entry, ties, strata) |
| Layers, titles, notes, step vertices, marks | pytest on built models, no page serialisation | the same fixtures | everyday |
| Stored-point commands: layers and cue | pytest from stored-point fixtures (no Stata at test time) | `cmd_<command>_truth.json` | everyday |
| Errors, r(), generated variables, settings unchanged | cscript blocks in `test_wp56_truth.cscript` | T-56.2, T-56.3, T-56.5 | cert |
| Risk-table rows and alignment | pytest on models; headless Chrome for alignment after zoom | `risktable_truth.json` | everyday; release |
| Image pairs per command form | `scripts/corpus/pairs.py` | pair pages | by hand at hand-back (D90) |
| Saved page under a filter: `ac` and the `sts graph, by()` curves re-computed (or marked, as Q-54.3 rules); `irf graph` as Q-56.2 rules | headless Chrome | built by the test | release |
| Notebook: `sts graph` with a risk table inline | notebook tier | -- | `make test-notebook` |

There is no time allowance (A-27).  For 38 command forms the everyday tests are fixture loops on built models with one small data set per command; the rest is batch or release.  Every command form is tested as a saved page; only `sts graph` in a notebook; the served subset is in the list at the end (A-25).  No test checks help, CHANGELOG, README, gallery or guide wording, a file list or source text; a changed behaviour rewrites its existing test (A-26).

## Risks and rulings needed

Risks:

1. **Size.** 38 command forms, one of them 5,393 lines of ado.  Mitigation: thirteen sections; T-56.4; the split asked at Q-56.1.
2. **The risk table** is new layout outside the plot.  Mitigation: its own section and trial; a cost report and ruling if pairs do not close.
3. **Survival numbers under weights, delayed entry and ties.** Mitigation: T-56.5's grid drives the code; Stata's `sts list` is the truth.
4. **Unexamined commands** (the Bayesian and local-projection graphs, `estat gofplot`, `stintphplot`, `stintcoxnp`, the epidemiology four).  Mitigation: T-56.1 first; any that turns out large is reported at the W0 checkpoint.
5. **Dependence on earlier rulings**: Q-54.1 (results), Q-54.3 (saved-page recompute), Q-55.1 (internal source of points), Q-55.2 (graph option absent).  Mitigation: the outline is re-read against them at expansion.
6. **Test time.** Mitigation: fixture loops; one small data set per command in the everyday run.

Rulings the maintainer must make:

- Q-56.1 **Split the WP?** Time series (sections 02-06) and survival with epidemiology (07-12) are separable.  One WP at 0.6.0, or two with a renumbering of the later versions?
- Q-56.2 **irf graphs under a filter.** They draw from a file, not from the data in memory, so a page filter cannot change them.  Marked "not updated" as model-based graphs are, or left unmarked?  And may dash read the .irf dataset directly?
- Q-56.3 **Graphs that are options of a table or test command** (`ltable, graph`, `tabodds, graph`, `strate, graph`, `stci, graph`, `varstable, graph`, `estat phtest, plot()`): as ruled at Q-55.2; and is Stata's printed table shown?
- Q-56.4 **stphplot with plain `by()`** can be computed by dash from Kaplan-Meier estimates ([S] B.6), so it would react to filters while the adjusted form would not.  One rule for the command (Stata computes), or two?
- Q-56.5 **Scheme entries beyond M14** (`sts_risktable` text and gaps) under all 26 schemes: confirm.
- Q-56.6 **Risk table under zoom.** Should the table's columns follow the axis when the reader zooms (numbers at the visible ticks re-computed), or stay at the times first drawn and only move with the axis?
- Q-56.7 **`sts graph, hazard` on a saved page under a filter**: re-computed in the page or marked, per Q-54.3's rule for costly calculations.

## Not in this WP

- `corrgram` (no graph).  `tsline` and `tsrline` are twoway types dash already draws.
- `sts list`, `sts test`, `sts generate` and every non-graph subcommand.
- `pksumm, graph` and `stmh` (not in the PRD's list).
- Control charts and `cusum` (WP-57); `meta forestplot`, which will reuse the risk table's text-row piece (WP-58).
- Re-fitting models or re-creating irf results under a filter (PRD section 7).
- Any change to existing limits: `xtline` with more panels than `by_groups` allows is refused as `by()` is today (M12).

## Deferred until the served application returns

- `dash ac` on a served page: re-computed under a filter, and its served test.
- `dash sts graph, by()` on a served page: curves and risk-table numbers re-computed under a filter, and its served test.
- `dash irf graph` on a served page: stays as drawn, and its served test.
- Served recompute of every class T command of this WP, and the served cue for every class S command (the served half of BR-56.3).
- Served emission of this WP's drawing code, the risk table included.
