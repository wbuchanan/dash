# Trial run 56 (section 56-01)

11dec2026; base `bb775f86` (branch `wp56`, cut from `wp55` at `5c2d8fb6`); trial folder `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial56/20261211/` (`<T>` below); removed at WP-56's close.

## Environment

| Item | Value |
|---|---|
| Stata | 19.5, born 04 Nov 2026 |
| Python and Bokeh (project) | Python 3.14, Bokeh 3.9 |
| Chrome | headless, through `test/range_probe.py`, pages opened from disk |
| Data | `sysuse gnp96`, `uslifeexp`, `xtline1`, `cancer`, `auto`; twelve typed rows for `pkexamine`; nothing fetched |
| W0 | `test_wp56_truth.cscript` S00 passed; `scripts/cert_shards.py check` rc 0 |

## The finding that changes the outline

The outline was written before WP-55.  WP-55 built a general route: Stata's own command is run without its graph, and dash draws from the graph Stata made.  Every one of the command forms measured here ends in a twoway graph, a `by()` graph or a combined graph, which are the three kinds that route reads.  A scratch copy of dash with one word pointed at the route, given Stata's command by a global, was run on all 136 cases that draw:

| Result | Cases | Which |
|---|---|---|
| A page that looks like Stata's graph (32 pictures looked at, in `<T>/route/pairs`) | 39 | `xcorr`, `xtline`, `irf ograph`, `fcast graph` of one variable, `varstable`, `vecstable`, `ltable` (plain, `ci`, `by()`, `overlay`), `stphplot`, `stcoxkm`, `stci, emean graph`, `tabodds`, `strate`, `pkexamine`.  Small differences seen: the second y axis's number format (`xcorr`), date ticks (`xtline`), the spike's colour (`strate`) |
| `sts graph`: the curves are right, the title is not | 35 | the en dash of "Kaplan–Meier" and "Nelson–Aalen" shows as `{ch_endash}`.  Twelve of them differ further: with `ci` the band is grey (the colour `scheme p1*.15` is not read; the step shape is right); with `atrisk`, `lost`, `enter`, `censored(number)` the numbers are not drawn (the label variable is not in the data); `hazard ci` has another x range |
| A page that is wrong (one point drawn) | 26 | `ac`, `pac`, `pergram`, `cumsp`, `wntestb`, `estat sbcusum`, `estat aroots`, `estat acplot`: the plot carries `if` or `in` on variables of Stata's own working data |
| Return code 0, no page | 11 | `stcurve`: `saving()` is taken as Stata's option and dropped |
| Refused | 25 | `irf graph` and the `lpirf` form (9, "step not found"), `sts graph, risktable` (6: `xaxis()` over 2, and a title alignment rule), `fcast graph` of two variables (3: the line ends `|| if ..., by()`), `estat gofplot` (2), `irf cgraph` (2), `estat phtest, plot()` (2), `irf graph, individual` (1: it refuses `name()`) |

One cause covers most of the wrong and refused cases: the route was written for commands that draw from the data in memory, and it keeps the names and conditions of Stata's twoway line.  These commands draw from data of their own (a preserved copy, the irf file, temporary variables).  The plotted rows are all in the graph's sersets.

## Answers

| T | Question | Method | Observed | Answer |
|---|---|---|---|---|
| T-56.1 | What each form draws | `scripts/extract_tsst_truth.do` part S (159 cases) and B (9): the graph object's family, panels, twoway line, titles, each plot's type, serset and connect style; the SVG's texts | every form is twoway, `by` or `combine`; plot types met: `rarea`, `rline`, `rcap`, `rspike`, `dropline`, `line`, `connected`, `scatter`, `function` (the unit circle is 20 `function` plots); steps are `connect(stairstep)` or `connect(J ...)` on `line`, `rarea`, `rline`, `connected` | see `tsst_cases_truth.json`; the Bayesian and interval-censored forms draw as their plain twins do |
| T-56.2 | Errors and settings | part E: 102 probes | not `tsset`: 111 "time variable not set" (`xtline` 459); several panels: 459; gaps: `ac`, `pac`, `xcorr` draw (ac prints a note), `pergram`, `cumsp` 198 and `wntestb` 459 "may not have gaps"; no irf file: 198; no forecast variables: 111 or 322; no estimates: 301; wrong estimator: 321 (or the command's own 198/498); not `stset`: 119 "data not st" (`ltable` needs no `stset`).  `sysuse cancer` arrives `stset`.  `by()`: 191 for `ac` and `irf graph`.  `if` is taken by the time-series commands and `sts graph`; `irf graph` refuses it (101) | Stata's own, and free on the route |
| T-56.3 | Time-series numbers | `<T>/compare.py` (doubles) against `generate()` | `ac` (plain and `fft`) within 3e-16; `pac` within 5e-14, `pac, yw` within 4e-16; `xcorr` within 4e-16; `pergram`'s variable is the squared modulus of the transform of the demeaned series (relative 1e-15) and `cumsp` its running share (2e-16).  With a gap, `ac` is the sum over pairs both present (3e-16).  **Not found:** `wntestb`'s statistic (two candidate formulas are 1 to 4% off) | a calculation in the page's arithmetic reproduces all but `wntestb` |
| T-56.4 | `sts graph`'s options | 42 cases | curves: `line` stairstep; `ci`: `rarea` + `rline` stairstep per group, colours `scheme pN*.15`; `atrisk`, `lost`, `enter`: an invisible `connected` plot with marker labels; `censored()`: `rspike` (+ labels for `number`); `separate`: a `by` graph; `risktable`: see T-56.7; `hazard`: a plain `line` on 101 points.  Refused by Stata: `cumhaz per()`, `hazard risktable`, `hazard atrisk`, `by() strata()`.  Shortest spellings in the fixture's W cases | the three-section split of `sts graph` is not needed on the route |
| T-56.5 | Survival numbers | `compare.py` against `sts generate`, four data sets (plain, frequency weights, delayed entry, two records a subject) | at risk, failures, survivor, Greenwood standard error, log-log limits, Nelson-Aalen, its standard error and log limits, with and without `by()`, at `level(90)`: all within 1.2e-15.  Smoothed hazard: the kernel is Epanechnikov of support root 5 widths; with `width(2)` the plotted values are met within 7e-18, `kernel(gaussian) width(4)` within 2e-17.  Stata returns the default width in `r(bwidth)`.  **Not found:** the default width's rule, and the boundary kernels (`kernel(biweight)` is 0.04 off) | the curves, bands and counts can be counted again in the page exactly; the smoothed hazard only for the default and Gaussian kernels with Stata's width |
| T-56.6 | Steps in dash today | the route's pictures | step lines and step-shaped bands are drawn as Stata draws them | nothing to build |
| T-56.7 | Risk table | SVG text positions; a Bokeh trial page (`<T>/risk_trial.py`), screenshots before and after a zoom | Stata builds the table as extra x axes (10, and 11 up, one a group) whose tick labels are the counts and whose title is a custom label left of the axis; rows are one text line apart, under the x title.  The trial page draws each row as an extra axis under the plot with its line and ticks hidden: the numbers stay under their ticks when the reader zooms or pans; the row titles need a wider left margin | build the table as Stata does: extra axes read from the twoway line |
| T-56.8 | irf files | part I | an .irf file is a Stata data set (23 variables: `irfname`, `impulse`, `response`, `step`, the statistics and their standard errors) with characteristics per result set.  `irf graph` draws `by(irfname impulse response)` from it | dash need not read the file: the route runs `irf graph`, and the rows are in its sersets |
| T-56.9 | Words | part W: 80 probes | `sts` alone and `sts, by()` draw.  `sts g`, `gr`, `grap`; `irf g`, `gr`, `grap`; `irf cg`, `cgr`; `irf og`, `ogr`; `fcast g`, `gr`; `estat pht`, `phtes` are taken.  `estat sbcusum`, `aroots`, `acplot`, `gofplot` and every one-word command are taken whole only.  Options: `ltable, g`; `tabodds, gr`, `cip`; `strate, gr`; `pkexamine, gr`; `varstable, graph` and `vecstable, graph` whole only.  `||`: refused by every command | table rows as measured |
| T-56.10 | Graphs that are options | the cases with and without the option | `ltable`, `tabodds`, `strate`, `varstable`, `vecstable`, `estat aroots`, `pkexamine` print the same table with and without the graph; `estat phtest` prints its test only without `plot()`; `xcorr, table` and `wntestb, table` print and draw nothing | as D117: without the option Stata's output and a note |
| T-56.11 | Root plots | the cases and pictures | the circle is 20 `function` plots, `aspect(1)`, labels `-1 -.5 0 .5 1`; `varstable` and `vecstable` are drawn right by the route today | nothing to build but the `if` rule for `estat aroots` |
| T-56.12 | Sizes and speed | part Z | Stata's own time at 50,000 periods: `ac` 0.5 s, `pac` 1.6 s, `pergram`, `cumsp`, `wntestb` 10.5 s each; `xtline` at 200 panels 14.6 s.  `sts graph, by()` at 100,000 subjects in 20 groups takes Stata 1.4 s (3.8 s with `ci`) and leaves 2,000,080 serset rows: one a subject a curve, not one a step.  **Not run:** dash's build and page-open times | stored rows must be cut to one a step before they are stored |

## Found on the way

1. Stata refuses some forms the outline lists: `stci, graph` without `emean` (198), `ltable, graph hazard` (198), `tabodds, or graph` (198), `fcast graph, differenced` (198: no such option), `stcurve` after `stcox, strata()` (198).
2. `bayesvarstable` draws nothing without `graph`.  `ivlpirf` was not probed.
3. A panel's `xtline` of two variables needs `xtset` data (459 on `tsset` data).
4. `estat gofplot` draws after `stcox` too.
5. `sts graph, hazard` returns `r(bwidth)`; the correlogram commands return nothing; `irf graph` returns its lists in r().
6. `scripts/graph_probe_helpers.do` now holds the probe programs that `extract_model_truth.do` and `extract_tsst_truth.do` share.

## Proposed amendments

| A | Proposal |
|---|---|
| A-74 | Every form of WP-56 is built on WP-55's route.  The outline's own calculations (TR-56.3, TR-56.4) are not the first build of any command. |
| A-75 | The first build section makes the route independent of the data in memory: rows only from the sersets; the plot's and the graph's `if` and `in` dropped; marker labels from the serset; `scheme pN*<k>` colours; the `|| if ..., by()` form; `by()` variables that are not in memory; `saving()` kept from `stcurve`; `irf graph, individual` without `name()`; the en dash in titles. |
| A-76 | The risk table is drawn as Stata builds it: extra x axes under the plot (TR-56.6 as trialled).  No separate text-row piece; WP-58's forest-plot columns are planned on their own. |
| A-77 | A stored curve keeps one row a step. |
| A-78 | The forms Stata refuses (found 1) are refused by Stata through dash; `fcast graph, differenced` leaves the list. |
| A-79 | Words as T-56.9 measured; `sts` alone is a dash word. |
| A-80 | Sections re-cut: 56-02 route (A-75) with `ac`, `pac`, `xcorr`, `pergram`, `cumsp`, `wntestb`, `xtline`; 56-03 `fcast graph`, the irf graphs, `estat sbcusum`, `varstable`, `vecstable`, `estat aroots`, `estat acplot` and the Bayesian and lpirf forms; 56-04 `sts graph` with bands and marks; 56-05 the risk table; 56-06 `ltable`, `stcurve`, `stphplot`, `stcoxkm`, `stintphplot`, `stintcoxnp`, `estat gofplot`, `estat phtest`, `tabodds`, `strate`, `stci`, `pkexamine`; 56-07 counting again under a filter, as ruled; 56-08 docs and close. |

## Rulings asked

| Q | Found | Proposal |
|---|---|---|
| Q-56.8 (new) What is counted again under a filter | on the route every graph is Stata's numbers, kept as drawn and marked (D123).  The trial reproduces `ac`, `pac`, `xcorr`, `pergram`, `cumsp` and `sts graph`'s curves, bands and counts exactly | count again in the page: `sts graph`'s survivor, failure and cumulative-hazard curves with their bands, at-risk numbers and risk table, and `ac`, `pac`, `xcorr`.  Everything else kept and marked |
| Q-56.1 Split the WP | on the route each command is small | no split; version 0.6.0 |
| Q-56.2 irf graphs under a filter | they draw from a file | kept as drawn and marked, as a graph from a fitted model is; dash does not read the file |
| Q-56.3 Graphs that are options | T-56.10 | as D117; Stata's table prints as Stata prints it |
| Q-56.4 `stphplot` | one command, two sources | one rule: Stata computes, kept and marked |
| Q-56.5 Scheme entries of the risk table | not measured under the 26 schemes | measured in the risk-table section, added to the scheme truth |
| Q-56.6 Risk table under zoom | T-56.7 | the numbers stay at the times first drawn and move with the axis |
| Q-56.7 `sts graph, hazard` under a filter | default width rule and boundary kernels not found | kept and marked |

## Not done in this trial

Keyed pair measurements (the pictures were looked at, 32 of the 111 that return 0); `ivlpirf`; dash's build and page-open times; `risktable()` suboptions beyond the cases' texts; the risk table's scheme entries; `wntestb`'s statistic; the default width of the smoothed hazard and its boundary kernels.

## Files

- `scripts/extract_tsst_truth.do` (parts S, B, E, W, I, N, Z), `scripts/tsst_truth.py` (reads the logs, writes the fixtures), `scripts/graph_probe_helpers.do`.
- `test/fixtures/tsst_cases_truth.json` (354 cases), `test/fixtures/tsst_numbers_truth.json`.
- In `<T>`: `m1/` (logs, sersets, SVGs, numbers), `route/` (the scratch copy `tree/`, `spec.jsonl`, `pairs/` with 136 pictures), `compare.py`, `pg.py`, `risk_trial.py`.
