# Trial run 55 (section 55-01)

10dec2026; base `8ca87fb3` (branch `wp55`, cut from `wp54` at `4299349e`); trial folder `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial55/20261210-1500/` (`<T>` below); removed at WP-55's close.  Measuring script and tables: commit `58d689b1`.

## Environment

| Item | Value |
|---|---|
| Stata | 19.5, born 04 Nov 2026 |
| Python and Bokeh (project) | Python 3.14, Bokeh 3.9 |
| Chrome | headless, through `test/range_probe.py`, pages opened from disk |
| Data | `sysuse auto`, `sysuse nlsw88`, the 109 ratings of Hanley and McNeil (1982) typed in the script; nothing fetched |
| W0 | `test_wp55_truth.cscript` S00 passed; `scripts/cert_shards.py check` rc 0 |

## Answers

| T | Question | Method | Observed | Answer | Index |
|---|---|---|---|---|---|
| T-55.1 | What does each command's graph hold, and what does running it change? | `scripts/extract_model_truth.do` part S: 52 cases, each with `nodraw name()`; sersets as %21x; the graph object's members; state digests before the command and after the graph is dropped | all 45 graph-making cases (46 graphs) leave sersets and a graph object that names, per layer, its type, its serset id and the positions of its variables in that serset; the object also holds the `twoway` line (`.command`), the titles and the axis titles.  A combined graph (`avplots`) and a by() graph (`marginsplot, bydimension()`, `roccomp, separate`) hold their panels as `.graphs[i]`.  Serset ids are not consecutive (`cprplot, mspline` uses 0, 1, 4).  Changed by Stata's command itself: `lsens` loses the data's sort order (and with `gen*()` adds two rows and its variables); `roccomp, by()` leaves e() of an internal `logistic`.  Nothing else changed in any case. | P4-5's route works for every command of the WP.  See "Route table". | A-68 |
| T-55.2 | Do r() and e() reach the route? | scratch copy of `dash.ado` printing `r(cmd)`, `e(cmd)`, `e(N)` at seven places; `margins` then `dash scatter`, `dash histogram`, `dash lfit` | e() is intact at every place.  r(cmd) is `margins` at the first line and empty after `_dash_require_stata`, the first program `dash` calls | The hold of A-14 is needed, for r() only, at the first line of `dash`. | A-69 |
| T-55.3 | The twoway call and text of every command | the graph object's `.command` (no trace is needed) and the exported SVG's text runs | every command ends in one `twoway` line (`avplots` in `graph combine` of one graph per regressor); the line carries the titles, notes, label rules, reference lines and legend orders as twoway options | dash can read the layers' options from a line in the syntax it already draws.  See `model_traced_calls_truth.json`. | A-68 |
| T-55.4 | Errors | part E: 101 probes | no estimates and the wrong estimator: 301 "last estimates not found" for all but `rocregplot` and `npgraph` (198, own words), `marginsplot` (301 "previous command was not margins") and `estat coefplot`/`waldplot` after regress (321 "not valid").  A dropped variable: 111.  Rows dropped after the fit: the command draws (rc 0).  `margins, post` then `marginsplot`: draws.  `marginsplot using` a missing file: 601.  `if`, `in`, weights, a varlist where none is taken: 101, 100, 103.  `lroc if/in/[fw]`: taken.  `||` after the command: refused (101 or 198) by every command.  `addplot()`: taken by all tried but `estat coefplot` (198); `plot()`: as `addplot()` but refused by `npgraph` | Stata's own check gives every message; running Stata's command first (TR-55.7) yields them without a copy.  See `model_errors_truth.json`. | A-70 |
| T-55.5 | marginsplot's dimension rules | part M: 21 `margins` calls (one to three factors, `at()`, `dydx()`, `over()`, contrasts, `pwcompare`, logit with two `predict()`s, mlogit) by the default and `xdimension()`, `plotdimension()`, `bydimension()`, `graphdimension()` over every dimension, `horizontal`, `noci`, `recast(line)`, `recastci(rarea)`, `recast(bar)`: 226 cases | all 226 draw.  Layer types met: `rcap`, `rarea`, `connected`, `line`, `bar`.  At most 12 sersets and 24 rows a case.  `bydimension()` gives a by() graph whose panels are `.graphs[i]` with the panel title as each one's subtitle and the outer titles as `l1title`, `b1title`, `title`.  `graphdimension()` gives two to five graphs named `<name>1`, `<name>2`, ... (25 cases) | The rules need not be written again: what Stata built says which variable is on x, which lines there are, their legend labels, the panels and the graphs.  See `marginsplot_rules_truth.json`. | A-68, Q-55.4 |
| T-55.6 | Do avplot and acprplot leave e() alone? | the e() digests of part S (every scalar at %21x, every macro, a hash of every matrix, the count of e(sample)) | equal before and after for `avplot`, `avplots`, `cprplot`, `acprplot` with every option | Yes. | as planned |
| T-55.7 | Can a point carry its row? | part S: `predict` values of the estimation sample against serset 0 | `rvfplot`, `rvpplot`, `lvr2plot`: the serset has one row per row of the data, in the data's order (74 rows for a model fitted on 69: five rows hold missing values); the values equal `predict`'s at float precision, row by row | Row k of the serset is observation k: a stored point's row id is its position.  Linked selection and hiding by filter are possible. | Q-55.3 |
| T-55.8 | The cue on a graph with no legend | a saved page of `scatter || qfit, estopts() legend(off)` and of the same with its legend, filter `foreign`, read in headless Chrome | before the filter moves: no status line.  After: the status line shows, and the legend entry reads "Fitted values (unfiltered)" on both graphs, but the first graph's legend is not visible, so nothing on that graph marks its layer.  No page error | On a legend-less graph the status line is the only mark, and it speaks of marks the reader cannot see and of `dash serve`. | A-71 |
| T-55.9 | by() | part E's by rows: 19 | `option by() not allowed` (191) for every command but `marginsplot`, whose `by(foreign)` draws | BR-55.7's "wherever Stata's command takes it" is marginsplot only. | A-70 |
| T-55.10 | roctab and roccomp against a calculation of dash's | part R: 16 cases with r() at %21x; `<scratch>/trial55/roc.py` (doubles, as the page's arithmetic) | curve points: the same six (hanley) and 22 (auto); area: within 6e-9 (Stata's area is summed from float points); DeLong standard error: within 2e-17; `r(V)` of roccomp: within 5e-18; chi2: within 1.1e-6; `bamber`: within 3e-9; `binomial` bounds: within 1e-15 with k = round(area x N); Gini and Pietra: within 3e-8; **`hanley`: 0.0325 against Stata's 0.0320, rule not found** | The curve and the area can be computed in the page.  Only the area is drawn (a note, or roccomp's legend labels); the other results are r() values, which Stata's own run returns. | A-72 |
| T-55.11 | Sizes and speed | timers around Stata's command with `nodraw`, five runs, and around reading its sersets | command: 0.08 to 0.23 s (`avplots` 0.94 s; plain `twoway scatter` 0.07 s); reading the sersets: 2 to 7 ms; largest serset 618 rows (`roccomp, binormal`), 306 (`rocplot`), 300 (`rocregplot` after `ml`); a 48-margin `marginsplot`: 12 sersets, 48 rows.  Page bytes were not measured | Registration costs about one more run of Stata's command; no size warning is needed. | as planned |

Not measured: whether the current graph changes (the cases start with no graph in memory); `rocregplot`'s `roc()` and `invroc()` (refused after a nonparametric fit: "last estimates are nonparametric"; not tried after `ml`); `fp plot` without `residuals()`; page bytes.

## Route table

"Layers" gives type@serset; the variables are read by position.  Every command took `nodraw` and `name()`.

| Command (model) | Sersets (rows) | Layers | Titles and notes in the line | Changed by Stata |
|---|---|---|---|---|
| `rvfplot` (regress) | 1 (data rows) | scatter@0 | axis titles "Residuals", "Fitted values" | nothing |
| `rvpplot mpg` | 1 | scatter@0 | axis titles | nothing |
| `avplot mpg` | 1, three variables | scatter@0, line@0 | axis titles `e( price \| X )`, note "coef = , se = , t = " | nothing |
| `avplots` | one per regressor | `graph combine` of three twoway graphs, each scatter + line | each panel's own | nothing |
| `cprplot mpg`, `acprplot mpg` | 2; 3 with `lowess`; 0, 1, 2, 4 with `mspline` (89 rows) | scatter@0, line@1, then line@2 or line@4 | axis titles | nothing |
| `lvr2plot` | 1 | scatter@0 | `yline()`, `xline()` at the means in the line | nothing |
| `lroc` (logistic) | 2 (76; 2) | connected@0, line@1 (the `function y=x`) | note "Area under ROC curve = 0.8934"; labels `0(.25)1, grid` | nothing |
| `lsens` | 1, three variables | connected@0 twice | legend "Sensitivity", "Specificity" | sort order lost; `gen*()` adds two rows |
| `roctab, graph` | 2 (8; 2) | connected@0, line@1 | note "Area under ROC curve = 0.8932"; `lorenz`: title "Lorenz curve" | nothing |
| `roccomp, graph` | one per classifier + 1 | connected per classifier, line (reference) | legend "mpg ROC area: 0.7286", "Reference" | with `by()`: e() replaced |
| `roccomp, graph separate` | six | by() graph of two panels, "Graphs by group" | as above | nothing |
| `roccomp, graph binormal` | five (618 rows) | connected + line per classifier, reference | as above | nothing |
| `rocplot` (rocfit) | 3 (306; 306; 2); 4 with `confband` | scatter@0, line@1, line@2; `confband` puts rarea@0 first | note "Area under curve = 0.9113  se(area) = 0.0295" | nothing |
| `rocregplot` (rocreg) | one per classifier + 1; after `ml` a 300-row fitted line | connected per classifier, line(s) | legend from the classifier's label | nothing |
| `npgraph` (npregress kernel) | 2 | scatter@0, line@1 | title "Mean function of mpg", two-line note | nothing |
| `fp plot, residuals(none)` (fp) | 1, four variables | rarea@0, line@0 | y title "Component" | nothing |
| `fracplot` (fracpoly or mfp; 301 after `fp`) | 1, five variables | rarea@0, scatter@0, line@0 | two-line title | nothing |
| `marginsplot` | one per plot level | rcap + connected per level (rarea, line, bar by `recast`) | title, legend order, `xlabel(, valuelabels)` | nothing |
| `estat coefplot` (sqreg, ivqregress) | 1, five variables | connected@0, rarea@0, line@0 | title "Coefficient plot for mpg", legend "sqreg"/"ivqregress", "95% pointwise CI", "OLS"/"2SLS" | nothing |
| `estat waldplot` (ivqregress) | 1 (30 rows) | connected@0, rarea@0 | title "Convergence diagnostic plot", subtitle "Quantile = .25" | nothing |

## Found on the way

- **Stata's `roccomp ..., by()` does not return** when a by-group holds one outcome only (`roccomp foreign mpg, by(rep78) graph` on auto ran at full CPU for ten minutes and was stopped).  dash must not pass such a call on unguarded.
- `graph export` refuses (693) a graph made with `nodraw` until it has been displayed; with graphics off the display draws nothing.  The route does not export, so this touches the measuring script only.
- A `python:` block in a do-file has its macro quotes expanded by Stata before Python sees them.

## Proposed amendments

| Id | Replaces | Proposal |
|---|---|---|
| A-68 | TR-55.3, TR-55.4, TR-55.10, sections 55-08 and 55-09 | The stored-points route reads Stata's graph object as well as its sersets: the `twoway` line (`.command`), each plot's type, serset and variable positions, the titles, and for a combined or by() graph its `.graphs[i]`.  dash stores the points per layer and draws the line's layers and options through its existing twoway mappers.  marginsplot's dimension rules are not written again; 55-08 becomes "marginsplot through the route (one graph, by() panels)", 55-09 "its options and several graphs". |
| A-69 | A-14 | `dash` holds the caller's r() at its first line (before `_dash_require_stata`) and gives it back before Stata's command runs; e() needs no hold. |
| A-70 | BR-55.7, TR-55.7 | by() is refused as Stata refuses it (191) on every command of the WP but `marginsplot`; `||` after a command is refused; `addplot()` and `plot()` are passed to Stata's command, which draws or refuses them.  Every refusal is Stata's own, from running its command. |
| A-71 | TR-55.5 | The status line for layers Stata computed from a model reads "This graph was drawn from a fitted model; it does not change when the page is filtered." (no legend suffix is relied on; the words "dash serve does" go, index item 8). |
| A-72 | TR-55.8 | The page computes roctab's and roccomp's curve and area (the only numbers drawn); r() is what Stata's own run returned at registration.  `roccomp, binormal` and every `summary`/`detail` table are Stata's. |
| A-73 | outline table | `fracplot` is after `fracpoly` or `mfp`; `fp plot` after `fp`.  `rocregplot`'s `roc()` and `invroc()` need a parametric fit. |

## Rulings asked

| Q | Found | Proposal |
|---|---|---|
| Q-55.1 | ruled by P4-5; measured to work for every command | none asked |
| Q-55.2 Graph option absent | `roctab y x` and `roccomp y x1 x2` without `graph` print their table and draw nothing; `lroc, nograph` and `lsens, nograph` likewise | dash does the same: Stata's output, no graph registered, and one note saying that `graph` was not typed |
| Q-55.3 Filters on per-observation diagnostics | each point's row is its position (T-55.7) | hide the points of filtered-out rows; the line layers and the cue stay |
| Q-55.4 Several graphs from one command | Stata names them `<name>1`, `<name>2`, ... | dash registers each under Stata's name, as if typed once each |
| Q-55.5 addplot() | ruled by P4-6; `estat coefplot` refuses it itself | none asked |
| Q-55.6 The text Stata prints | the route runs Stata's command, which prints it | let it print |
| Q-55.7 The chooser of `estat coefplot` | after sqreg and ivqregress the same word draws; after anything else Stata says 321 "estat coefplot not valid" | the chooser reads `e(cmd)`; any other model gets Stata's own refusal |
| Q-55.8 (new) `roccomp, by()` that never returns | see "Found on the way" | dash refuses, in its own words, a `by()` group that holds one outcome only, before calling Stata |

## Rulings (10dec2026, the maintainer: "Accept all")

| Id | Ruling |
|---|---|
| A-68 to A-73 | accepted as proposed |
| D117 (Q-55.2) | without `graph` (or with `nograph`): Stata's output, no graph registered, one note |
| D118 (Q-55.3) | under a filter the points of filtered-out rows are hidden; line layers and the cue stay |
| D119 (Q-55.4) | several graphs from one command are registered under Stata's names `<name>1`, `<name>2`, ... |
| D120 (Q-55.6) | Stata's printed text is let print |
| D121 (Q-55.7) | `estat coefplot`'s chooser reads `e(cmd)`; any other model gets Stata's own refusal |
| D122 (Q-55.8) | dash refuses, in its own words, a `roccomp, by()` group holding one outcome only, before calling Stata |
| D123 (batch 55.1, 11dec2026) | After a filter, a graph drawn from a fitted model keeps all three marks: the status line of A-71, the caption over the graph ("Marked layers were computed before the filter") and its layers faded.  Built so at `97b27efa`; nothing to change. |

## Files

- `scripts/extract_model_truth.do` (parts S, E, M, R; P writes the fixtures again from the logs).
- `test/fixtures/model_sersets_truth.json`, `model_traced_calls_truth.json`, `model_errors_truth.json`, `marginsplot_rules_truth.json`, `cmd_roc_truth.json`.
- In `<T>`: `cx/` (logs, sersets, SVGs), `t2/` (r() and e() trial), `t8/` (the cue page and its screenshot, the timings), `t10/agreement.json`, `x1/`, `x2/` (first probes).
