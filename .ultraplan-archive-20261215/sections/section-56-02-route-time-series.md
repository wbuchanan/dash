# Section 56-02: The route free of the data's first variable; the time-series commands

## Overview
`dash ac`, `pac`, `xcorr`, `pergram`, `cumsp`, `wntestb` and `xtline` on WP-55's stored-points route (A-74, A-80), and the route fault the trial run found behind 26 wrong pages.

## User stories
- A Stata user types `dash ac D.gnp96` on tsset data and gets Stata's correlogram as an interactive page.
- A user of panel data types `dash xtline calories` and gets Stata's panels, or one graph with `overlay`.

## Requirements
- BR: each command is Stata's own: refusals, printed results, r(), `generate()`.
- TR: a stored plot is written on variables whose formats are of the graph's own axes' kinds (`_dash_cmd_sp_var`); stored values on a date axis are placed as literal dates are; an axis the first plot is also on is labelled in its format.
- TR: after a filter the graphs are kept as built and marked, with a line that names no fitted model (Q-56.8; `ac`, `pac`, `xcorr` are counted again in 56-07).

## Tests
- `test/test_wp56_truth.cscript` S02: Q5602-1 (variables written on), Q5602-2 (15 cases store Stata's plots and points; r(); `generate()`; nothing left behind), Q5602-3 (18 refusals code for code; shortened words refused).
- `test/test_cmd_forms.py` TestStoredPoints::test_points_on_a_date_axis_stand_at_their_dates.
- Pairs `scripts/corpus/tsst_pairs.jsonl` (16).

## As built (11dec2026)
Commit `b64b36f9` on `wp56`.  All 16 pairs "cannot be seen (D89)", whole images looked at.  WP-55's truth script run again after its checks moved to `test/cert_points.do`: 26 cases pass.

Not built here, moved to the section whose command tests it: the `|| if ..., options` tail (`estat sbcusum`, `fcast graph`: 56-03), `by()` on variables not in memory and `irf graph, individual` (56-03), marker labels from the serset, `scheme pN*<k>` colours and the en dash in titles (56-04), `saving()` kept from `stcurve` (56-06).  Data with no numeric variable still stop with "the data hold no numeric variable" (`irf graph` needs none: 56-03).

## Lessons
- `sysuse gnp96` arrives tsset: `tsset, clear` for a not-tsset case.
- Stata's `xcorr` takes one variable and three: neither is a refusal.
- The panel function writes the later panels' plots itself: a change to the variables a plot is written on is made in both places.
- `dash ..., name()` registers and saves no page: a picture needs `saving()` and no `name()`.
