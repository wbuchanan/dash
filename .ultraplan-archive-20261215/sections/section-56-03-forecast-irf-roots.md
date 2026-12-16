# Section 56-03: Forecast, impulse-response, cusum and root graphs

## Overview
`dash fcast graph`, `irf graph`, `irf cgraph`, `irf ograph`, `estat sbcusum`, `estat aroots`, `estat acplot`, `varstable, graph`, `vecstable, graph`, `bayesfcast graph`, `bayesirf graph`, `bayesirf cgraph` and `bayesirf ograph` on WP-55's stored-points route (A-74, A-80), with the route items A-75 moved here: the graph's own `if` after its plots, graphs on Stata's working data, `irf graph, individual`, data with no numeric variable.

## User stories
- After `var` and `fcast compute` a user types `dash fcast graph f_y1 f_y2, observed` and gets Stata's forecast panels as an interactive page.
- After `irf create` a user types `dash irf graph oirf` (or `cgraph`, `ograph`) and gets Stata's graph, with any data or none in memory.
- After `arima`, `var` or `vec` a user types `dash estat aroots` or `dash varstable, graph` and gets the roots in the unit circle.
- A user of `lpirf` or `bayes: var` gets the same graphs from the same words.

## Requirements
- BR: each command is Stata's own: refusals code for code, printed tables, r().  The short words are Stata's (`fcast g`, `irf g`, `irf cg`, `irf og`, `bayesirf g/cg/og`, `bayesfcast g`; `estat` subcommands whole).
- BR (D126): the irf graphs are kept and marked after a filter; dash does not read the irf file.
- BR (D127): `varstable` and `vecstable` without `graph`, and any command with `nograph`, print Stata's output and a note and draw nothing.
- BR (D119): `irf graph, individual` makes one dash graph a panel, `<name>1`..; Stata's `iname()` is dash's `name()`.
- TR: flag "graph" of `_dash_cmd_stata_points` (the graph is drawn only when asked).
- TR: `_dash_cmd_sp_ride` drops the graph's own `if`/`in` after its plots (the points are stored); `_dash_cmd_sp_grid` keeps one `scheme()`.
- TR: a panel of graph combine is a graph of its own: its plots hold their own options (`cm.popts`; the renderer lends them nothing), its legend is `g_legend` (drawn by by-word `ilegends`, at the panel's scale), its heading is stored once in the size the graph holds.
- TR: data with no numeric variable are lent a temporary one for the length of a `c_` command (dash.ado).
- Left out: `bayesvarstable` (no graph option in Stata: nothing to draw).

## Tests
- `test/test_wp56_truth.cscript` S03: Q5603-1 (22 cases store Stata's plots and points; data, graphs, frames unchanged; r()), Q5603-2 (a combined graph's panels, individual graphs, no data in memory, no numeric variable, no graph asked), Q5603-3 (25 refusals code for code; 8 words Stata does not take; 3 short words it takes).
- `test/test_panel_grid.py` test_a_ladder_is_parted_into_its_panels (a panel's own options and legend); `test/test_by_grid.py` test_every_numeric_size_is_scaled (a panel's legend scaled).
- Pairs `scripts/corpus/tsst_pairs.jsonl` (27 new).

## As built (11dec2026)
18 of 27 pairs "cannot be seen (D89)", whole images looked at.  Nine can be seen, all margins, all in BUGS.md as open: by() with an empty y title starts 21 px left (fcast-two, fcast-observed, fcast-noci, bayesirf-graph; plain twoway does the same), aspectratio() with a side legend 43 px right (aroots, aroots-dlabel; plain twoway does the same), `irf cgraph` panels 25 px short on the right (irf-cgraph, irf-cgraph-title, bayesirf-cgraph).  Also open: the labels of `dlabel`/`modlabel` are not drawn (marker labels from the serset: 56-04); `subtitle(, box bexpand)` is boxed round the text.

S03 23 s; S02 and WP-55's truth script (26 cases) pass after the route changes.

## Lessons
- A command whose only comma is inside parentheses (`irf cgraph (...) (... , noci)`) needs a comma of its own before a test helper appends `name()`.
- `irf graph, individual` refuses `name()`: run it with `iname()`.  One individual graph alone is still numbered (`<name>1`).
- `bayesirf create` needs the simulation saved: `bayes, saving(): var ...`.
- The pair tool reads a thin default-blue line as cyan in places: measure a band alone, or colour the line.
- `irf ograph`'s legend entries are yvarlabel()s, not titles: check a stored text that is in the twoway line.
