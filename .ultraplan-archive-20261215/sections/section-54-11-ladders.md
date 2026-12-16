# Section 54-11: gladder, qladder

Batch 54.6.  Depends on 54-04 (histogram), 54-07 (panel grid), 54-08 (qnorm).  Risk: yellow.  Commit 62edf0d1 (10dec2026).

## Overview

`dash gladder varname [if] [in] [, bin() density|fraction|frequency|percent nonormal ...]`, `dash qladder varname [if] [in] [, grid ...]`: the first user commands that write a panel grid.  No new page function: each panel is drawn by `c_histogram` / `c_qnorm`.

## User stories

- US-54-11.1 As a user I see Stata's ladder of powers: every transformation the values allow, in one grid under Stata's titles and note.
- US-54-11.2 As a user of a saved page I move a filter and each panel is counted again from the kept rows.

## Technical requirements

- TR-54-11.1 **Grammar** `_dash_cmd_ladder` (`_dash_cmd.ado`): Stata's syntax and refusals (width() r198, two types r198, by() r191, plot()/addplot() r198, under three observations r2001); the transformations as gladder.ado chooses them; default `bin()` from `_N`.  graph combine's options (`_get_gropts`' list) are parted with `_dash_cmd_take`.
- TR-54-11.2 **Each panel by its own command's grammar** on a float temporary copy (`_dash_cmd_k_c_histogram`, `_dash_cmd_prob qnorm`): while `dash__cm_hold` names a panel, `_dash_cmd_ride_of`/`_dash_cmd_ride_two` keep their layers (`_dash_cmd_held`, matrix `_dash_cmd_acc`) and `_dash_cmd_layer` numbers its globals after the panels before (`dash__cm_off`).
- TR-54-11.3 **One ride** `_dash_cmd_lad_ride`: every panel's layers on the variable itself under the user's if/in; each member gains `panel`, `lad`, `ladvar`, `sub`, `key`; a histogram's `start()` rides as `hstart` (twoway refuses a start above the variable's minimum); a panel's own second-axis labels and ticks as `g_ylabel2` etc.; the grid's values on the first member as `pg_*` (`pg_raw_<title>` as typed, `pg_words` by()'s words).
- TR-54-11.4 **Renderer** `_dash_ladder_panels` (before `_dash_panel_grid_route`): parts the plots into `graph_options["panels"]`, renames each panel's variable to its column `__dash_lad_<code>_<var>`, sets the type to `key`, copies the first panel's typed options onto every panel's matching layer, fills `panel_grid` (`raw`, `words`, `derive`).  `_dash_ladder_columns` (end of `_load_data`) makes the columns as Stata generates them (float; missing out of domain).
- TR-54-11.5 **Route**: `panel_grid["words"]` and `["raw"]` are written into by(); a typed `iscale()` replaces the grid's own.  **Margin**: a panel's margin in a grid is 3.5 units times `iscale` (`_dash_by_combine_margin`; 54-07's 1.76 was by(, style(combine))'s).

## Decisions

- D-54-11.a The stored spec names the variable itself, so the data export needs nothing new; the transformations are columns of the page only.
- D-54-11.b altshrink, copies, commonscheme, spacers(), plotregion() print a line and are not drawn (BUGS.md, open).

## Tests

- `test/test_panel_grid.py`: six gladder and two qladder fixture cases (bars, curves, points equal Stata's), the values' domain, the parting, the margin.
- `test/test_cmd_forms_chrome.py` test_a_ladders_panels_are_counted_again (both commands).
- `test/test_wp54_truth.cscript` S11: Q5411-1 (22 refusals, 11 drawn, nothing left behind), Q5411-2 stored.  Q5403-4 now refuses a key that is no command's (every key has code).
- `test/test_stata_ticks.py` test_a_step_onto_zero_is_zero (bug found here, fixed).
- Eight pairs `docs/bugs/pairs/gl-*`, `ql-*`: seven "cannot be seen"; gl-fraction's title "can be seen".

## Fixes after the build (0155ded1, 10dec2026)

- A histogram with start() is ticked from its start to its last bar's middle (twoway's rule, 45 graphs; `_dash_tick_consts`).  Stata's histogram command always gives start(), so this reaches `dash histogram` too.
- The grid's title row: no panel margin under it, text lifted 11.2 px at the width scale's 1.
- graph combine's options measured and drawn: altshrink (`_dash_panel_grid_altshrink`), imargin() (`_dash_by_combine_sides`, `_dash_by_grid_edge_moves`, `_dash_by_grid_foot_gap`), plotregion() (by()'s words); copies and commonscheme draw nothing in Stata; spacers() refused as Stata refuses it.  D-54-11.b no longer holds: no "not drawn" line.
- Fifteen pairs, fourteen "cannot be seen".

## Left open (BUGS.md)

- imargin(large): the panels' bottom 31 of 432 px high (the bottom title's row cannot take back more than its height).
- plotregion(color()) paints the whole graph; Stata the band round the panels.
- by()'s title() 9 of 432 px low on every by() graph (pair by-title-place); not changed.
- A grid of five columns stacks into one on a 1200 px page (`_dash_reflow`).
- From 54-07, still open: whether the text scale's k follows the panel count or cols(); plot regions align down a column; a grid under link().

## Lessons

- Stata hands a histogram's normal curve its area in %9.0g: under 1e-4 that is three digits, so Stata's own curve is up to 0.02% off its bars' scale (gl_fraction, 1/Cubic).  dash draws the bars' scale; the test's tolerance says so.
- A grammar's Mata scratch name (`_dash_cmd_p`) is dropped by the grammar it calls: a caller's own vector needs its own name (`_dash_cmd_pg`).
- A test reader's name must be searched for before adding one to a file (`_READ_L` was lpoly's).
- The full-suite guard reads a heredoc plus a pytest call in one command as a full run: write files and run tests in separate commands.
- The page's width scale (`--dash-by-k`) is 1.786 on the 1200 px pair page: a px constant measured in the page is divided by it.
- Check `docs/bugs/pairs/` for a name before copying a picture in (by-title.png existed).
