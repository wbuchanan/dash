# Section 54-08: probability plots

Batch 54.5.  Depends on 54-03 (`_dash_cmd_ride_two`), 54-07 (the label axis).  Risk: yellow.

## Overview

`dash qnorm`, `dash pnorm`, `dash qchi`, `dash pchi` (`_dash_cmd_k_c_<key>` over one grammar, `_dash_cmd_prob`): the points and the line y = x, with `grid`, `rlopts()`, `df()` (the chi-squared two), `plot()`, `addplot()`.

## User stories

- US-54-08.1 As a user I see Stata's quantile or probability plot, its titles and, with `grid`, its grid.
- US-54-08.2 As a user of a saved page I move a filter and the points are those of the kept rows (their own N, mean and sd).

## Technical requirements

- TR-54-08.1 **Arithmetic** (page function `dash_c_prob`, with `dash_invchi2`): values in order, P = i/(N+1); qnorm x = invnormal(float P) sd + mean; pnorm y = normal((v - mean)/sd); qchi x = invchi2(df, P); pchi y = chi2(df, v); every plotted number a float.  Equal to Stata's plotted values float for float on twelve cases (cmd_plotted_truth.json).  The line's column is the points' x.
- TR-54-08.2 **Refusals as measured:** string variable (qnorm r(120) "numeric %fmt required for numeric variables"; qchi r(109) "... is a string variable"; pnorm, pchi r(109) "type mismatch"); by() r(191); no observations r(2000), qnorm and pnorm also with one; qchi `df()` not above 0 r(499) (pchi has no such check); weights r(101); two variables r(103).  `df()` has no short spelling; `grid` may be `g`.
- TR-54-08.3 **Titles:** qnorm: the variable's label, "Inverse normal"; pnorm: "Normal F[(v-m)/s]", "Empirical P[i] = i/(N+1)"; qchi: the label, "Expected {&chi}{superscript:2} d.f. = #"; pchi: "{&chi}{superscript:2}(v) d.f. = #".  No legend unless plot()/addplot(); the line's name is "Reference".
- TR-54-08.4 **grid.** pnorm, pchi: `ylabel(0(.25)1, nogrid grid format(%4.2f))` and the same on x.  qnorm, qchi: the label axes: `yaxis(1 2)` labelled at p5, p50, p95 and ticked with grid lines at all seven percentiles (summarize, detail); `xaxis(1 2)` at the distribution's own (qnorm: invnormal(p) sd + mean, qchi: invchi2(df, p), written %9.0g), and the note "Grid lines are 5, 10, 25, 50, 75, 90, and 95 percentiles."

## Decisions

- D-54-08.a The grid's percentile values and the note are the build's; they are not written again after a filter move.
- D-54-08.b The probability axes are written `%4.2f` (Stata: 0.00, 0.25, ...); qchi's top labels `%9.0g`.

## Tests

- `test/test_cmd_forms.py` TestProbabilityPlots (twelve cases against Stata's plotted values; a subset and a missing value; the layers).
- `test/test_cmd_forms_chrome.py` `test_a_filter_move_counts_every_layer_again`, now a loop over quantile and the four.
- `test/test_wp54_truth.cscript` S08: Q5408-1 refusals, -2 stored layers and titles, -3 grid.  Q5403-4's "no drawing code yet" check now uses qqplot.
- Page function record: six new entries merged alone.
- Image pairs `docs/bugs/pairs/qn-*.png`, `pn-*.png`, `qc-*.png`, `pc-*.png` (twelve, all "cannot be seen").

## Left open

- The output record's pages with filters differ (the page's function library grew); re-taken only on the user's word.

## Lessons

- Stata holds P as a float before invnormal(): the double P gave Z one to two float units off.
- An `if` mixing a test of a string with a macro that may be empty fails to parse; nest it.
