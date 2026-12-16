# Section 56-07: counting again under a filter

> Batch 56.6 · Risk: yellow · Depends on: 56-02, 56-04, 56-05 · Done 11dec2026 on `wp56`

## What was built (D124, D131, BR-56.8, A-77, TR-56.3, TR-56.4)

- Two functions of the page script (`dash_render_filters.py`, no Python twin; the build calls them through the engine): `dash_c_sts` (Kaplan-Meier survivor and failure, Nelson-Aalen cumulative hazard, their log-log and log limits, the numbers of `atrisk`, the texts of the risk table with `failevents`; weights, delayed entry, several records a subject, `by()`, `tmin()`, `tmax()`, `noorigin`, `level()`) and `dash_c_corr` (`ac` with Bartlett's bands, `pac` by regression with `srv`, `pac, yw`, `xcorr`; gaps in the time index, `lags()`, `level()`).  Keys `c_sts_graph`, `c_sts`, `c_ac`, `c_pac`, `c_xcorr` in the page's command table.
- A stored plot of these commands carries both Stata's points and the function's keys with `"count":1` (`_dash_cmd_count` in `_dash_cmd.ado`; `_dash_cmd_sp_count_sts`, `_dash_cmd_sp_count_ts`, `_dash_cmd_sp_count_add` in `dash_cmd.mata`).  A time-series operator's values and the time index travel in the plot (`ser`) and become columns of the page's data (`DashRenderer._dash_page_column`).
- The renderer (`_dash_cmd_counted`) draws a plot from the function only where its numbers are the numbers Stata plotted (`_dash_cmd_same_points`: stairs compared as step functions, points row for row, labels too); otherwise the plot keeps Stata's points and is marked.  So a form the page has no rule for is never drawn wrong: it is kept.
- Kept and marked as built: the smoothed hazard (D131), `adjustfor()`, the numbers of `lost`, `enter`, `censored()`, and `pac ..., yw` with `if`/`in` (Stata's command reads every row there).
- The risk table follows its curve: each numbers axis takes its tick texts from the curve's recount, at the times first drawn (D130).
- Steps are written by the function (`stairs`: the corners as rows), so a recount replaces whole columns; the columns a type's mapper adds beside the function's (a dropline's base, a band's outline) are written again after a recount (`_dash_cmd_derived`, the callback's `derive`).

## Measured rules (reproduced to 1e-15 against Stata's stored plots)

- ac: over the time grid, r_j = sum of pairs both present / sum of squares; band z * sqrt((1 + 2 * sum r_i^2) / n); default lags min(floor(n/2) - 2, 40) (xcorr 20).
- pac: regression on a constant and j lags over rows with every lag present; band z / sqrt(n); srv = sse/(N-j-1) * (N-1)/SST.
- sts: an origin row for survivor and failure only (none with `noorigin` or `tmin()`); a row at `tmax()`; at-risk labels one an interval between failure times, at its middle, a thirtieth of the curves' range under the curve; the risk table counts t0 < time <= t, and at the first entry time those entering then.

## Tests

- `test/fixtures/cmd_counted_truth.json` (31 commands on sysuse cancer, gnp96, uslifeexp; `scripts/extract_counted_truth.do`, `scripts/counted_truth.py`): `test_cmd_forms.py::TestCountedAgain` -- each case's plots are counted (27 cases) or kept (4, as listed above).
- `test_cmd_forms_chrome.py::test_a_counted_stata_graph_follows_the_filter` (headless, release tier): after a filter move every counted layer and the risk table hold what the same command with the filter's condition as its `if` draws (five graphs).
- `test_wp56_truth.cscript` S07 (4 s): Q5607-1, 13 commands store the keys on the plots named, none on the smoothed hazard and `adjustfor()`.
- Page-function records: `dash_c_sts`, `dash_c_corr` (8 vectors each) in `scripts/arch/baseline/jsvec.json`.
- Pairs: 15 (sts graph with bands, at-risk numbers, risk tables; ac, pac srv, xcorr), none can be seen (D89), three looked at whole; before/after pictures of a filter move looked at for four pages.

## Left open

- Nothing found.  Help, gallery, guide, notebook rewriter and version: 56-08.
