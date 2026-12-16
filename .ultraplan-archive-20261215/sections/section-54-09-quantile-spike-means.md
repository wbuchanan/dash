# Section 54-09: qqplot, symplot, spikeplot, grmeanby

Batch 54.5.  Depends on 54-03.  Risk: yellow.  (quantile of this section's row was built in 54-03.)

## Overview

`dash qqplot y x`, `dash symplot v`, `dash spikeplot v [fw aw iw] [, round(#) fraction root by()]`, `dash grmeanby varlist [aw fw], summarize(var) [median]`: grammars `_dash_cmd_k_c_<key>` in `_dash_cmd.ado`, page functions `dash_c_qqplot`, `dash_c_symplot`, `dash_c_spikeplot` (with `dash_round_to`), `dash_c_grmeanby`.

## User stories

- US-54-09.1 As a user I see Stata's picture of each command, its titles and refusals.
- US-54-09.2 As a user of a saved page I move a filter and the points, spikes or means are those of the kept rows.

## Technical requirements

- TR-54-09.1 **qqplot** (qqplot.ado read): each variable's values among the if/in rows in order as floats, paired by rank; the longer one read at the shorter's positions (place `(k-0.5)N/n+0.5`, whole part the lower neighbour, the rest as a float the upper's share).  Line y = x over the points' x.  Title "Quantile–quantile plot" (en dash, written as its bytes), axes the variables' labels.  Refusals: by() r(191), string r(109), no value r(2000).
- TR-54-09.2 **symplot**: point i of the first half: float(v(N+1-i) - median) against |float(v(i) - median)|; title the variable's label.  Refusals: by() r(191), string r(109), none r(2000).
- TR-54-09.3 **spikeplot**: one `spike` layer; the height the sum of weights of each distinct (rounded: Stata's round(x, #)) value, `fraction` over the total, `root` its square root; counted within each by() panel; session's scheme stands; legend entry named Frequency/Fraction/Root of frequency.  Refusals: root with fraction r(198), string r(109); no observations draws an empty graph.
- TR-54-09.4 **grmeanby**: Stata's one connected plot is two layers here: a line (part "line", `cmissing(n)`, a row of no value between two variables so only one variable's means are joined) and the labelled points (part "points", `mlabel()`); both `pstyle(p1)`.  The user's `lcolor lwidth lpattern lstyle lalign connect cmissing` go to the line, `color` and `pstyle` to both, the rest to the points.  Labels: Stata's text at the build per value (value label or string(), eight characters), text variables' own first eight.  Means as floats; weighted mean and Stata's weighted median (`dash_wpctl`, which the page had).  `yline()` at the overall mean/median, title, variable names along x, `xscale(range(.5 k+.5))`.  Refusals: by() r(191), plot()/addplot() r(198), no row or values above half of _N r(1001), no overall mean r(198) "invalid line argument, .".
- TR-54-09.5 `_dash_cmd_ride_two` takes one variable or two (qqplot's).  `_dash_cmd_data` (Python) sends a column that is not numbers as text.

## Decisions

- D-54-09.a grmeanby's line across (yline) is the build's value; it does not move with a filter.
- D-54-09.b A weight reaches the page only when it is one variable (as on histogram, kdensity, lpoly).
- D-54-09.c twoway's reading of yline() keeps twelve digits (as before this section).

## Tests

- `test/test_cmd_forms.py` TestQuantileSpikeMeans: 21 fixture cases equal to Stata's plotted values float for float (fixture `test/fixtures/data/auto_factors.csv`), a text variable, the layers.
- `test/test_cmd_forms_chrome.py`: the filter-move loop now also qqplot, symplot, spikeplot, grmeanby's labelled points.
- `test/test_wp54_truth.cscript` S09: Q5409-1 refusals (23 + 4 drawn), -2 stored layers, -3 grmeanby.  Q5403-4's "no drawing code yet" check now uses dotplot.
- Page function record: five new entries merged alone (317 functions with vectors, 2059 vectors).
- Fifteen pairs `docs/bugs/pairs/qq-*`, `sy-*`, `sp-*`, `gm-*`, all "cannot be seen".

## Lessons

- In an ado file Stata turns `–` into the character before Mata sees it; `ustrunescape()` then garbles it.  Write `char((226, 128, 147))`.
- A new page function's name must be searched for first: a second `dash_wpctl` overrode the first in the build and stopped the saved page ("already been declared"); the browser test caught it.
- Never put `graph set` in a probe: it changes a kept preference.
