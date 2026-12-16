# Section 54-06: the lowess and lpoly commands

Batch 54.4.  Depends on 54-03 (route, `_dash_cmd_ride_of`), 54-05 (the command's own layer).  Risk: yellow.  Landed `18e86edd` on `wp54`.

## Overview

`dash lowess yvar xvar` with `generate()`, `nograph`, `lineopts()`, `rlopts()`, `plot()` or `addplot()` is Stata's lowess command (`_dash_cmd_k_c_lowess`); `dash lpoly yvar xvar` with `ci`, `noscatter`, `at()`, `generate()`, `se()`, `nograph`, `level()`, `ciopts()`, `lineopts()`, `pwidth()`, `var()` or `addplot()` is Stata's lpoly command (`_dash_cmd_k_c_lpoly`).  With none of these typed, each stays twoway's plot type (A-33).

## User stories

- US-54-06.1 As a user I see the points with the smooth over them, under Stata's title and note, as the command draws them.
- US-54-06.2 As a user I get lpoly's r() and both commands' generated variables exactly as Stata leaves them; `nograph` draws and registers nothing.
- US-54-06.3 As a user of a saved page I move a filter and lpoly's smooth and band are those of the kept rows, with their weights.

## Business requirements

- BR-54-06.1 (D112, D116) Results and generated variables come from Stata's own command, run with `nograph`.
- BR-54-06.2 (D115) With `nograph` typed, Stata's command runs as typed; nothing is registered.
- BR-54-06.3 Whole-image match (D89) on seventeen pairs.

## Technical requirements

- TR-54-06.1 **lowess.** Layers: twoway's own scatter (`msymbol(none)` under `logit`) and twoway's own `lowess` with `bwidth()`, the calculation options, `pstyle(p2)` (`p1` under `logit`), `rlopts()`/`lineopts()`.  A bandwidth outside (0,1) is .8.  Title "Lowess smoother" ("Running mean smoother" with `mean`), subtitles for `logit` and `adjust`, note "bandwidth = #", legend off unless `plot()`/`addplot()`.  Under by() the texts go inside by(); by()'s own note stands for the command's.  `generate()` through Stata's `lowess ..., generate() nograph`.
- TR-54-06.2 **lpoly.** Stata's `lpoly ..., nograph` runs first (r(), refusals, generated and se() variables).  Layers: the band, the command's `rarea` layer (part ci: lo, hi over gx); twoway's own scatter, `pstyle(p1)`; the smooth, always the command's `line` layer (part at: s over gx, `cmissing(n)`), so it breaks where Stata's is missing.  Title "Local polynomial smooth", note "kernel = k, degree = d, bandwidth = b[, pwidth = p]", legend "<level>% CI" / "lpoly smooth" in one row, off with no band and no `addplot()`.  `plot()` and by() are Stata's refusals.
- TR-54-06.3 **Page.** `dash_c_lpoly` (parts at, ci).  The band's rows are ready for an area: each run of rows ends and begins on a zero-height row at the smooth and a null row stands at the missing grid point, so the fill does not bridge a gap.  A command layer's other variables (weight, at(), bandwidth and variance variables) are named in the stored layer ("also", "vars") and kept in its data (`_dash_option_columns`).
- TR-54-06.4 The x labels are written `%10.0g` when the first plot is on the grid (ci or noscatter, no at()), as Stata writes them; a typed `xlabel()` rule stands.

## Decisions

- D-54-06.a The lpoly smooth is the command's layer even without a band: twoway's `lpoly` type joins across missing grid points, the command does not.
- D-54-06.b With at() and if/in, dash's grid is at()'s values over the kept rows.
- D-54-06.c The note's bandwidth and n are the build's; they are not written again after a filter move.

## Tests

- `test/test_cmd_forms.py` TestLpoly (`test_the_smooth`, `test_the_band`), TestTheLayers `test_an_lpoly_commands_layers`.
- `test/test_cmd_forms_chrome.py` `test_an_lpoly_commands_band_and_smooth_follow_the_kept_rows`.
- `test/test_wp54_truth.cscript` S06: Q5406-1 refusals, -2 r() and generated variables against Stata's own commands, nograph, -3 stored layers and defaults, the bare forms.
- `test/test_by_text_browser.py` TestTheTitleRowIsAsTallAsTwoways.
- Page function record: `dash_c_lpoly` (eight vectors, merged alone).
- Image pairs `docs/bugs/pairs/lo-*.png`, `lp-*.png`, `kd-at-aw.png`, `by-title*.png`.

## Found and fixed (BUGS.md)

- by()'s title row nearly twice twoway's height (`_dash_by_chrome`).
- by()'s own boxes placed before the graph's size settled (`_DASH_SPAN_JS`).
- A command layer's weight and at() variables not sent to the page (weighted `kdensity, at()` drew nothing).

## Left open

- by()'s title sits some 9 px lower than twoway's at 720 px (inside D89).
- The output record's pages with filters or a by() title differ from the baseline (new page code, the title row); re-taken only on the user's word.

## Lessons

- A pair for a command form must type an option only the command takes, or it measures twoway's type.
- Bokeh's VArea ignores NaN rows; an area needs zero-height rows at a gap's two sides.
