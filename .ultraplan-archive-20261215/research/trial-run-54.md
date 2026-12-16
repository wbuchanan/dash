# Trial run 54 (section 54-01)

10dec2026; base `f70d89cf` (branch `wp54`, cut from `wp53` at `bc5201ee`); trial folder `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial54/20261210-0353/` (`<T>` below); removed at WP-54's close.  Measuring scripts and tables: commit `1e5c3727`.

## Environment

| Item | Value |
|---|---|
| Stata | 19.5, born 04 Nov 2026 |
| Python and Bokeh (project) | Python 3.14.11, Bokeh 3.9.0 |
| Python and Bokeh (Stata's) | Python 3.13.9, Bokeh 3.8.0 |
| Chrome | headless, through `test/range_probe.py`, pages opened from disk |
| W0 | `test_wp54_truth.cscript` S00 passed; `scripts/cert_shards.py check` rc 0 |

## Answers

| T | Question | Method | Observed | Answer | Index |
|---|---|---|---|---|---|
| T-54.1 | Which options are the command's only? | `scripts/extract_cmd_only_truth.do`: 3,560 probes; every name of each command's `syntax` line, of its help and of twoway's option list, on the command and on `twoway <type>`; return code, first line, picture same or changed | histogram 9, kdensity 8, lowess 7, lpoly 11 command-only names | See "cmd_only_options_truth.json". The fixture replaces the outline's TR-54.3 list. | A-59 |
| T-54.2 | Traced twoway call of every command | `scripts/extract_cmd_truth.do` part C: 236 command forms, each run plain and under `set trace on` | every command ends in one `graph twoway` call (the twelve others as `version 8:`); gladder and qladder in `graph combine` of nine undrawn panels | See "cmd_traced_calls_truth.json". | as planned |
| T-54.3 | Can one plot type draw a scatter and a line through the existing mappers? | Scratch copy of the renderer with a part `trial54`, type `c_qnorm`; page read in Chrome under both Bokeh versions | two layers drawn; filter `foreign` = Domestic: points 74 -> 52 and Z computed again; no JavaScript error; build 0.5 s | Yes, with three things the command part must do itself. See "Mapper trial". | A-60 |
| T-54.4 | Bare command against today's dash | `scripts/corpus/pairs.py`, four pairs | histogram: bars' size differs 6.8%; kdensity: curve 14.8%; lowess 69.4%; lpoly 76.0%: all "can be seen" | The bare forms differ visibly: the commands add points (lowess, lpoly), a title and a note, and histogram and kdensity scale the axes otherwise. The help states it; the bare `dash <type>` stays twoway's picture (M4). | as planned |
| T-54.5 | Overlay scaling | traced calls of 30 histogram forms | `area(268.25)` under `frequency` (74 x 3.625), `area(3.625)` under `fraction`, `area(362.5)` under `percent`, none under `density`; `discrete frequency`: `area(74)`; `bin(5) frequency`: `area(429.2)` | The overlay is the density times N x width (frequency), width (fraction), 100 x width (percent). `horizontal` passes `horizontal` to each layer. `by()` with `frequency` and an overlay is refused, r(191). | as planned |
| T-54.6 | Results and variables | part C: r() dump, generated variables as %21x | see "cmd_results_truth.json" | kdensity: `r(bwidth) r(n) r(scale) r(kernel)`; lpoly: `r(N) r(bwidth) r(degree) r(ngrid) r(kernel)`, `r(pwidth)` with `ci` or `se()`; dotplot: `r(nx) r(ny)`; histogram: `r(N)` alone was left at the dump (read again in the histogram section); the eleven others and lowess: nothing of their own. | Q-54.1 |
| T-54.7 | Numerical agreement | `t7_agree.py`: the page's functions against the generated variables and plotted values | see "Numerical agreement" | Counts, fractions, symplot, pnorm, qchi, pchi, spikeplot, dotplot: exact. kdensity, lowess, lpoly: within 2 to 40 units in the last place, not bit-equal. qnorm Z: within 1 to 5 float units. | Q-54.1, A-61 |
| T-54.8 | The label axis | four pairs of `yaxis(1 2)` / `xaxis(1 2)` with labels, ticks and grid lines at given values | points within 2 px (6 px without the axis line); labels and grid lines at the same places | dash draws it today. `qnorm, grid` is: a second y axis labelled at the 5th, 50th and 95th percentiles with ticks at the 10th, 25th, 75th, 90th; a second x axis labelled at the same percentiles of the normal; grid lines at all seven; the note "Grid lines are 5, 10, 25, 50, 75, 90, and 95 percentiles." | as planned |
| T-54.9 | Combined grids | layout of 13 ladder graphs; `t9_grid.py` under both Bokeh versions | nine panels 260 x 180 with one left title, one bottom title and a note: same places under 3.8 and 3.9, no error | See "Ladders". A grid of figures with outer titles lays out as planned. | as planned |
| T-54.10 | dotplot rules | 22 dotplot forms; `t10_dot.py` replica | d_over, d_price, d_ny: every dot's x and y equal, `r(nx)` equal | See "dotplot". | as planned |
| T-54.11 | Words and refusals | part W: 393 probes | no word shortens but `hist` | See "wp54_command_words_truth.json". | A-62, A-63, A-64 |
| T-54.12 | Page speed | `t12_speed.py`: six pages at 10,000 rows, three opens each, both Bokeh versions | median open 0.07 to 0.10 s; pages 1.3 to 1.6 MB | No command of this WP needs a size warning. | as planned |

## Measured tables

### test/fixtures/cmd_only_options_truth.json

| Command | Command-only | Notes |
|---|---|---|
| histogram | `addlabels addlabopts() addplot() binrescale kdenopts() kdensity normal normopts() plot()` | `recast()` is twoway's only |
| kdensity | `addplot() at() generate() nograph normal normopts() plot() student()` | `stopts()` needs `student()`; `by()`, `horizontal`, `boundary` are twoway's only |
| lowess | `addplot() generate() lineopts() nograph plot() plotopts() rlopts()` | `adjust logit mean noweight bwidth()` are shared; `bw()`, `m`, `now` are taken by the command and by twoway's type alike (checked 10dec2026) |
| lpoly | `addplot() at() ci ciopts() generate() level() lineopts() nograph noscatter pwidth() var()` | `se()` needs `at()` or `generate()`; `degree() kernel() bwidth() n()` shared; `by()` twoway's only; `plot()` refused. `generatevar` in the fixture is a name of the syntax line, not an option a user types |

Marker and line options (`msymbol() mcolor() msize() mlabel() connect() jitter() recast()`): taken by both the command and twoway's type on all four.  On lowess and lpoly they change the command's points and twoway's line: shared, so they do not switch the picture.  `notitling` breaks all four commands (rc 4018).

### test/fixtures/wp54_command_words_truth.json

| Row | Stata |
|---|---|
| Shortening | none of the sixteen words; `hist` only |
| `twoway <word>` | works for the four type words; the twelve others "X is not a twoway plot type" r(198) |
| `... \|\| scatter` | r(198) "\| invalid name" (grmeanby "option \| not allowed") |
| `(qnorm mpg)` | r(199) |
| `addplot()` | refused by dotplot, gladder, qladder, grmeanby r(198); taken by the twelve others |
| `plot()` | as `addplot()`, and refused by lpoly |
| `by()` | taken by histogram, lowess, spikeplot; dotplot r(198); the others r(191) |
| Weights | histogram fw; kdensity fw aw iw; lpoly fw aw; spikeplot fw aw iw; grmeanby aw fw; the others "weights not allowed" r(101) |
| String variable | r(109); qnorm r(120) |
| No observations | r(2000); gladder, qladder r(2001); grmeanby r(1001); kdensity, lowess, quantile, spikeplot rc 0 with an empty graph |
| A second variable where one is taken | r(103); dotplot takes a varlist |
| `nodraw`, `name()` | taken by all sixteen |

### test/fixtures/cmd_traced_calls_truth.json

236 forms: the typed line, every traced `graph twoway` / `graph combine` / inner command line, and the picture's text runs.

| Command | Default texts |
|---|---|
| qnorm | y: variable label; x "Inverse normal"; reference line `function y=x`, `lstyle(refline)`, 2 points; no legend; no grid |
| pnorm | y "Normal F[(mpg-m)/s]"; x "Empirical P[i] = i/(N+1)"; both axes 0(.25)1 |
| qchi, pchi | as qnorm, pnorm with the chi-squared texts (in the fixture); `df()` |
| qqplot | title "Quantile-quantile plot" (en dash); y and x: the variables' labels |
| quantile | y "Quantiles of <label>"; x "Fraction of the data", 0(.25)1; reference line through the data's ends |
| symplot | title: the variable label; y "Distance above median"; x "Distance below median"; half the rows |
| spikeplot | y "Frequency"; x: variable label; `twoway spike`; default scheme (no `scheme` change) |
| dotplot | y: variable label; x: `over()`'s label with its value labels, or "Frequency" for one column; `msymbol(.)`; no grid |
| grmeanby | title "Means of mpg, <label>" ("Medians of" with `median`); `connected`, `connect(ascending)`, marker labels; `yline()` at the overall mean; x labels the variable names |
| kdensity | title "Kernel density estimate"; note "kernel = epanechnikov, bandwidth = 1.9746"; `normal` adds a legend ("Kernel density estimate", "Normal density") |
| lowess | title "Lowess smoother"; note "bandwidth = .8"; points `msymbol(.)`, line `pstyle(p2)`; no legend |
| lpoly | title "Local polynomial smooth"; note "kernel = epanechnikov, degree = 0, bandwidth = 70.64, pwidth = 105.96"; `ci` adds an area `pstyle(ci)` and a legend ("95% CI", the y label, "lpoly smooth") |
| histogram | y "Density" / "Fraction" / "Frequency" / "Percent"; `plotregion(margin(b=0))`; overlays `lstyle(refline)`; no legend |

The eleven distribution commands draw under `scheme(stcolor_alt)` when the session scheme is stcolor (the traced call names it).

### test/fixtures/cmd_results_truth.json

Per form: return code, displayed lines, r() scalars and macros (%21x), generated variables (name, type, format, label, values).

| Item | Measured |
|---|---|
| `kdensity, generate(a b)` | two doubles %10.0g; labels "<label>" and "density: <label>"; 50 rows filled |
| `lowess, generate(a)` | double, "lowess: <label>", one value a row |
| `lpoly, generate(a b) se(c)` | doubles; "lpoly smoothing grid", "lpoly smooth: <label>", "lpoly SEs"; 50 grid rows, fewer smooth and SE rows where no neighbour is in reach |
| `nograph` | kdensity, lowess, lpoly: no graph, r() and variables as with the graph; kdensity refuses `scheme()` with it |
| An existing variable name | r(110) "variable mpg already defined" |
| `kdensity, generate(a)` | r(198) "invalid syntax"; lpoly with one name r(198) unless `at()` |
| lowess r() | not its own: what its last inner command left |
| histogram | displays "(bin=8, start=12, width=3.625)" |

### Numerical agreement (`<T>t7/agreement.json`)

| Command | Compared | Largest difference |
|---|---|---|
| kdensity | bandwidth | 5 units in the last place; fweights equal when the page is told `fw` |
| kdensity | grid | 2 units in the last place |
| kdensity | density at Stata's grid and bandwidth | equal for epanechnikov, epan2, triangle; 1 to 2 units for the others |
| kdensity, rectangle | the grid point exactly one bandwidth from the last value | Stata 0, the page 0.0034 (one point) |
| kdensity, iweights | density | Stata's is the page's times the sum of the weights |
| lowess | smooth | 1 to 25 units in the last place (five forms) |
| lpoly | rule-of-thumb bandwidth | 2e-10 of the value; fweights equal on the raw weights |
| lpoly | grid | equal |
| lpoly | smooth at Stata's grid and bandwidth | 1 to 40 units in the last place (twelve forms) |
| lpoly | standard error | equal but at 4 of 45 points (degree 0) and 2 of 44 (degree 1), where Stata has 1e-5 to 1e-4 and the page 0 |
| qnorm | Z (float) | 1 to 2 float units; 5 on price with a float mean |
| pnorm, qchi, pchi, quantile, symplot, spikeplot | plotted values | equal |
| qqplot | equal counts | equal; unequal counts: the trial's candidate rule was wrong; the rule is in `qqplot.ado` (position `(i-0.5)*n_long/n_short+0.5` kept as an integer, linear between neighbours) and is pinned against the fixture in the section that builds qqplot |
| dotplot | dot places, `r(nx)` | equal |

### Mapper trial (`<T>t3`)

One plot of type `c_qnorm` was drawn by a function that calls `map_scatter` and `map_line` on a source the page function `dash_c_qnorm` fills, at build through `_dash_js` and in the page from the filter callback (a branch `ac.type === 'cmd'`).  Same result under Bokeh 3.8 and 3.9.

| Item | Observed |
|---|---|
| Layers | Scatter (74 rows) and Line |
| Filter | points recount to 52 with new Z; no error |
| Line under the filter | not recounted: `map_line` gave the line its own copy of the source |
| Legend | one entry (the variable label); none for the reference line |
| Hover | the y variable only |
| `table` | no table for the unknown type |
| Selecting points | selection set, no error |

### Ladders (cmd_layout_truth.json, 13 graphs)

| Item | Measured (5400 x 3240) |
|---|---|
| Build | nine undrawn graphs (`histogram ..., bin(9) normal density subtitle(Cubic)` or `qnorm ..., subtitle(Cubic)`) in `graph combine` with `l1title()`, `b1title()`, `note()` |
| Order | Cubic, Square, Identity / Square root, Log, 1/Square root / Inverse, 1/Square, 1/Cubic |
| A transformation not defined for the data | its panel is left out and the rest close up: values below zero give three panels (Cubic, Square, Identity) in two columns |
| Axes | each panel its own |
| Text sizes | tick labels 74.93 (a single graph: 112.56); subtitles 82.52; outer titles 123.69; note 89.94; with three panels 84.38 and 92.81 |
| gladder | left title "Density" (or the y scale's word); bottom title: the variable label; note "Histograms by transformation" |
| qladder | no left title; note "Quantile-normal plots by transformation" (en dash); `grid` adds the grid note as a second note line |

### dotplot

| Item | Measured |
|---|---|
| y | rounded to a unit: the smallest gap between values when (max - min)/ny is under it (then the values as they are), else (max - min)/ny rounded to that gap; `ny()` default 35; `exact_y` keeps the values; `bounded` uses `autocode()` |
| x | the column's place plus (k - 1)/nx x range for the k-th dot of a y value; `center` / `centre` spreads about the place and widens the x range (-.5 against -.25) |
| `nx()` default | `int(cols x (largest stack + cols^.3))`, returned in `r(nx)` |
| One column, no `over()` | x is the count in the stack, x title "Frequency" |
| Varlist | one column a variable, x labels the variable labels, no axis titles |
| `mean`, `median` | a `plus` marker; `bar` adds two rows of "-" labels (mean ± sd, or the quartiles) |
| `incr(2)` | every second x label |
| A missing `over()` value | Stata's table holds one row more than the rows with a value: to pin in the dotplot section |

## Proposed amendments

| # | Amendment | From |
|---|---|---|
| A-59 | The command-only names are the fixture's `command_only` lists (table above), less `generatevar`.  Marker and line options do not switch the picture. | T-54.1 |
| A-60 | A command plot's part registers every layer's source for the recount (one shared source, or one registration a layer), and builds its own legend entries, hover lines and table rows; none is inherited from the mappers. | T-54.3 |
| A-61 | The page's weight types are spelled `fw`, `aw`.  Three known differences from the commands are settled in their sections: iweights on kdensity (the density is not divided by the sum of the weights), the rectangle kernel's edge point, and lpoly standard errors of 1e-5 where the page has 0. | T-54.7 |
| A-62 | `addplot()` is refused where Stata refuses it: dotplot, gladder, qladder, grmeanby; `plot()` also on lpoly.  Elsewhere P4-6 holds. | T-54.11 |
| A-63 | `by()` is taken only on histogram, lowess and spikeplot; the others refuse it with Stata's code. | T-54.11 |
| A-64 | Weights per command as measured; no command word shortens but `hist`. | T-54.11 |

## Rulings asked

| # | Question | What the trials found | State |
|---|---|---|---|
| Q-54.1 | Where do r() and `generate()` values come from? | dash's arithmetic is within 1 to 40 units in the last place of Stata's for kdensity, lowess and lpoly, and 1 to 5 float units for qnorm: close, not equal.  kdensity, lowess and lpoly all have `nograph`. | open; proposed: run Stata's own command with `nograph` for r() and the variables, dash computes the picture |
| Q-54.2 | `addplot()` and `plot()` | four commands refuse `addplot()`, five `plot()` | answered by P4-6; A-62 for the refusals |
| Q-54.3 | Saved pages under a filter | the trial type was counted again in the page from the same function the build ran; pages of 10,000 rows open in 0.1 s | open; proposed: every command of this WP is computed again in the page |
| Q-54.4 | Notebook and the bare form | the bare forms differ visibly (T-54.4) | answered by P4-7; the marker's form is set in section 54-03 |
| Q-54.5 | Marker options on lowess and lpoly | shared with twoway's types | answered by measurement: they do not switch (A-59) |
| Q-54.6 | Forced aspect now or at first use | no command of this WP needs it | open; proposed: move to WP-56's first section |
| Q-54.7 | `nograph` | Stata draws nothing and leaves r() and the variables | open; proposed: no graph registered, no file, no `r(filename)` |
