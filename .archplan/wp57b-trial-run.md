# Trial run 57b (section 57b-01)

13dec2026; base `59a87920` (branch `wp57`, WP-57a closed at 0.7.0); measuring script and fixture committed as `761b3438`; trial folder `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial57/20261211/c0/` (`<C>` below); removed at WP-57b's close.

Scope: WP-57b's commands (P4-2's split): the treatment-effect plots (`tebalance box`, `tebalance density`, `teffects overlap`, `teoverlap`, `lateoverlap`, `latebalance density`), the graphs after `didregress`, `xtdidregress`, `hdidregress` and `xthdidregress` (`estat trendplots`, `estat grangerplot`, `estat atetplot`, `estat aggregation, graph`), `estat effectsplot` after `mediate`, `categraph`, `irtgraph`, `bayesgraph`, `bmagraph`.

## Environment

| Item | Value |
|---|---|
| Stata | 19.5, console binary |
| Python and Bokeh (project) | Python 3.14, Bokeh 3.9 |
| Chrome | headless, through `scripts/corpus/pairs.py`, pages opened from disk |
| Data | `sysuse nlsw88`, `sysuse auto`; a typed panel of 40 groups by 10 periods and 400 people answering six items, both drawn with `set seed 57`; nothing fetched (`test/cert_teib_data.do`) |
| W0 | `test_wp57b_truth.cscript` S00 passed; `scripts/cert_shards.py check` rc 0; `test_cert_truth.py` 48 passed |

## The finding

Every command of WP-57b draws with twoway, `graph combine`, `by()`, `graph matrix` or `graph box`, and leaves its points in the graph's sersets: all can be built on WP-55's route (Stata computes, dash draws).  Measured with `scripts/extract_teib_truth.do` (253 cases: 143 of part S, 53 of part E, 57 of part W; no setup failed).  Of part S, 130 cases draw, 3 run and draw nothing (`estat aggregation` without `graph`, `estat ptrends`, `estat series`), 10 are refused by Stata.

A scratch copy of dash (`<C>/tree`) with fifteen first words pointed at the route was run on the 130 cases that draw (`<C>/r/r.log`, `route.json`):

| Result | Cases | Which |
|---|---|---|
| A page is built | 73 | `tebalance density` (9), `teffects overlap` and `teoverlap` (13), `lateoverlap` (2), `latebalance density` (1), `estat grangerplot` (5), `estat atetplot` (5), `estat effectsplot` (2), `categraph iateplot` and `gateplot` (3), `irtgraph icc`, `tcc`, `iif`, `tif` (24), `estat trendplots, omeans` (1), `bayesgraph ac` (2), `bayesgraph matrix` (3), `bayesgraph trace _all` (1), `bmagraph coefdensity` of two coefficients (1), `bmagraph pmp` after enumeration (1) |
| rc 0 and no page: "graph 'price' registered" | 10 | `bayesgraph trace` (one, by parameter, one chain, two chains, `sepchains`, `skip()`), `bayesgraph cusum` (3), `bayesgraph histogram` with two chains.  The cause is not determined; the graph's stored command carries `name(Graph__1, replace)` |
| rc 0 and no page: the note of a command without its graph option | 1 | `estat aggregation, graph(<options>)`: `graph()` with options is not read as `graph` |
| Refused: `nodraw` is not an option of the command | 14 | `estat aggregation, graph` (6), `estat trendplots` (3), `bayesgraph ac` with `byparm` or two chains (2), `bayesgraph kdensity` with two chains (1), `bayesgraph trace, combine` (1), `bmagraph coefdensity, combine` (1) |
| Refused: "option density not allowed" | 11 | `bayesgraph histogram` (3), `bayesgraph diagnostics` (6), `categraph histogram` (2): the stored command is `twoway (histogram ..., density start() bin())` |
| Refused: "option boundary not allowed" | 4 | `bayesgraph kdensity` (3), `bayesgraph diagnostics` with two chains (1): the stored command is `twoway (kdensity ..., boundary)` |
| Refused: "the graph's command does not hold its plots in parentheses" | 9 | `bmagraph pmp` (3), `bmagraph msize` (3), `bmagraph varmap` (3): the plots are joined with `\|\|` |
| Refused: "tebalance box drew no plot of its own" | 5 | `tebalance box`: a `graph box` with `by()` |
| Refused: "invalid graph name 'price?'" | 2 | `bmagraph coefdensity` of one coefficient |
| Refused: Stata's parameter message | 1 | `bayesgraph diagnostics` after `bmaregress`: not examined |

Twenty-five of the 73 were drawn beside Stata's picture (`<C>/p/out`, contact sheets `sheet0.png` to `sheet4.png`; all 25 looked at):

| Result | Pairs | Which |
|---|---|---|
| Looks like Stata's graph | 17 | `tebalance density` (two and three treatment levels), `teffects overlap` (two and three levels), `lateoverlap`, `latebalance density`, `estat grangerplot`, `categraph iateplot`, `categraph gateplot`, `irtgraph icc` (six items; `blocation`; a graded item's categories), `irtgraph tcc, thetalines()`, `irtgraph iif`, `bayesgraph ac`, `bayesgraph matrix` |
| A difference seen | 3 | `estat atetplot` (two pairs: the vertical dashed line at each cohort's first treated period is missing); `estat effectsplot` (the legend lists six entries under internal names where Stata lists NIE, NDE and TE, and the plot is narrowed by it); `irtgraph tif, se` (the standard-error curve on the second axis is drawn as a straight line named "th") |
| No page to draw | 5 | the `bayesgraph` trace, cusum and histogram cases of the second row above |

The renderer draws nothing for a key it does not know: the first build of the pairs left empty frames until the fifteen keys were added to `_DASH_CMD_KEYS` (`dash_render_cmd.py`).  A program name of `_dash_cmd_k_c_latebalance_density` is one letter over Stata's limit of 32: the key is `c_latebal_density`.

## Answers

| T | Question | Method | Observed | Answer |
|---|---|---|---|---|
| T-57.8 | `bayesgraph`: graphs a kind, names, chains | 35 cases of part S after `bayes: regress mpg weight` with one chain and two, and after `bmaregress` | One parameter, one chain: one graph, `Graph__1`, for every kind.  `_all` (three parameters): a graph a parameter (`Graph__1` to `Graph__3`); `diagnostics` a combined graph of four panels a parameter (trace `line`, histogram `rbar`, autocorrelation `rarea` and `dropline`, three density `line`s); `name(dg)` names them `dg1`, `dg2`.  `byparm`: one `by()` graph.  `combine`: one combined graph (`trace`); refused for `diagnostics` (198).  Two chains: one plot a chain in one graph (trace, cusum, histogram, kdensity); `ac` and `diagnostics` leave also a graph named `Graph`; `matrix` two graphs; `sepchains` a graph a chain.  Plot types: `line` (trace is `twoway tsline`), `rbar`, `dropline`, `rarea`, a `graph matrix` | the route; a graph a parameter is on the page as Stata leaves it (as `graphdimension()` of `power`) |
| T-57.8 | Page size at 10,000 draws | `bayes, mcmcsize(10000)`, then dash on the scratch copy (`<C>/z`) | `bayesgraph matrix _all`: **rc 920** (a macro longer than Stata allows); `bayesgraph ac`: 1.50 MB; trace does not draw yet; a plain `dash line` of 10,000 points: 1.71 MB | size is no obstacle; the route's passing of a matrix graph's points through a macro is (A-88) |
| T-57.9 | `bmagraph varmap`'s plot types | 3 cases | twoway, three `rbar ..., horizontal` plots (coefficient positive, negative, not in the model), y labels from value labels | as A-21: no WP-59 code |
| T-57.9 | The other `bmagraph` kinds | 12 cases | `pmp`: one or two `line`s; `msize`: two or three `line`s; `coefdensity`: one `line` graph a coefficient, at least one coefficient required (198 without); `coefdensity, combine` one combined graph, with `_1_dens`, `_2_dens` left in memory.  `bmaregress` with `rseed()` needs `sampling` | the route |
| T-57.12 | Commands not examined before | part S | `tebalance density` and `latebalance density`: a `by()` graph of two panels of `line`s; `tebalance box`: a `by()` graph of two box plots; overlap plots: a `line` a treatment level; `estat trendplots`: a combined graph of two panels (one twoway with `omeans`; `ptrends` is not an option); `estat grangerplot`: `rcap` and `scatter`; `estat atetplot`: a `by()` graph, a panel a cohort, `connected` and `rarea`; `estat aggregation, graph`: `connected` with `rarea` or `rcap`; `estat effectsplot`: three `rcap` and three `connected`; `categraph`: `rbar`, or `connected` with `rarea`; `irtgraph`: `line`s, `pcspike` for `blocation`, `plocation`, `thetalines()`, `scorelines()` | nothing needs a new kind of drawing; `graph box` under `by()` is read with WP-53's box plots |
| T-57.13 | `estat coefplot` after `hdidregress` | 2 cases | `estat coefplot` and `estat eventplot` after `hdidregress`: 321, "not allowed" | not a WP-57b form in this Stata |
| Overlays | part E | 53 probes | `\|\|` after a command: refused by every command probed (101, 111 or 198).  `by()`: 191 (`teffects overlap`, `irtgraph`, `bayesgraph`), 198 (`tebalance box`).  `addplot()` is **taken** by `teffects overlap`, `irtgraph icc` and `irtgraph tif`, refused by `tebalance density`, `bayesgraph`, `bmagraph` (198) | Stata's own, through the route |
| Words | part W | 57 probes | Taken whole only: `tebalance`, `teffects overlap`, `teoverlap`, `lateoverlap`, `latebalance`, `categraph`, `irtgraph` and its `icc`, `tcc`, `iif`, `tif`, `bayesgraph` and its `trace`, `ac`, `cusum`, `matrix`, `bmagraph` and its `pmp`, `varmap`, `tebalance box`, `estat grangerplot`, the option `graph` of `estat aggregation`.  Shortened forms taken: `tebalance den`, `latebalance densit`, `estat trendplot`, `estat atetplo`, `estat aggregatio`, `estat effectsplo`, `categraph hist`, `gateplo`, `iateplo`, `bayesgraph diag`, `hist`, `kdens`, `bmagraph coefdens`, `msiz`.  Refused: `estat trend`, `estat atet`, `estat agg`, `estat effects`, `categraph gate`, `categraph iate`.  `estat granger` is the test, not the plot | words as measured; the shortest form of each is measured in its section |
| Errors | part E | 53 probes | no estimates: 301 (322 for `tebalance`, `latebalance`); wrong estimates: 321, 322 or 301; `tebalance box` only after `psmatch` or `nnmatch`; `teffects overlap` not after `nnmatch` or `ra`; `tebalance` not after `ra`; `latebalance density` needs a variable (100); `latebalance box` is invalid; `categraph gateplot` needs `group()` at `cate`; `categraph iateplot` takes one variable (103); a command without its kind: 198 or 321 | Stata's own, and free on the route |

## Found on the way

1. `teffects overlap, if` is refused (101); `estat effectsplot, horizontal` is refused (198).
2. `kernel()`'s `bwidth()` of `tebalance density` and `latebalance density` takes `*#` only.
3. `lateffects` has the estimators `ipwra`, `kappa` and `balancing`.
4. `estat ptrends`, `estat granger` and `estat series` print and draw nothing.
5. `bayesgraph` with two chains leaves a graph named `Graph` beside the numbered ones for `ac` and `diagnostics`.
6. Every case ran in 5.2 s or less in Stata.

## Proposed amendments

| A | Proposal |
|---|---|
| A-87 | Every command of WP-57b is built on the route.  Fifteen first words: `tebalance box`, `tebalance density`, `teffects overlap`, `teoverlap`, `lateoverlap`, `latebalance density`, `estat trendplots`, `estat grangerplot`, `estat atetplot`, `estat aggregation` (with `graph`), `estat effectsplot`, `categraph`, `irtgraph`, `bayesgraph`, `bmagraph`. |
| A-88 | The route's refusals found here are fixed in the section of the first command that meets each: a command that refuses `nodraw` (`estat aggregation`, `estat trendplots`, `bayesgraph` and `bmagraph` forms; `graph(<options>)` read as `graph`); a stored `histogram` plot with `density`, `start()`, `bin()`; a stored `kdensity` plot with `boundary`; plots joined with `\|\|` and `twoway tsline`; a stored `name()` taken as the user's (the pages not shown); `graph box` under `by()`; the graph-name refusal of `bmagraph coefdensity`; the macro limit met by `bayesgraph matrix` at 10,000 draws. |
| A-89 | The three differences seen are fixed in their sections (D133): `estat atetplot`'s vertical lines, `estat effectsplot`'s legend, `irtgraph tif, se`'s second-axis curve. |
| A-90 | `estat coefplot` and `estat eventplot` after `hdidregress` leave the lists (Stata refuses them); `latebalance box` leaves them (invalid in Stata).  `estat ptrends`, `estat granger`, `estat series` are not dash commands (they draw nothing). |
| A-91 | Words as measured. |
| A-92 | Sections for WP-57b: 57b-02 the density and overlap plots (`tebalance density`, `tebalance box`, `teffects overlap`, `teoverlap`, `lateoverlap`, `latebalance density`) with the box-under-`by()` reading; 57b-03 the difference-in-differences, mediation and CATE graphs (`estat trendplots`, `grangerplot`, `atetplot`, `aggregation`, `effectsplot`, `categraph`) with the `nodraw` and histogram fixes; 57b-04 `irtgraph`; 57b-05 `bayesgraph` (the stored-name, `kdensity`, `tsline`, several-graph and macro-limit fixes); 57b-06 `bmagraph`; 57b-07 the graphs under a filter; 57b-08 documents, gallery, notebook words, close at 0.7.1. |

## Rulings asked

| Q | Found | Proposal |
|---|---|---|
| Q-57b.1 Under a filter | every WP-57b graph comes from a fitted model's results; the page's arithmetic reproduces none of them | all are kept as drawn and marked (D123); nothing is counted again |
| Q-57b.2 A graph a parameter | `bayesgraph` of several parameters and `bmagraph coefdensity` of several coefficients leave several graphs | as Stata and as `graphdimension()`: each graph is on the page; no ruling needed unless another layout is wanted |
| Q-57b.3 A command without its graph option | `estat aggregation` without `graph` prints and draws nothing | as D117 |

## Not done in this trial

Keyed pair measurements (the pairs carry one key colour for the tool's sake: the verdicts in `pairs.json` are not evidence, the 25 pictures were looked at); the cause of "graph 'price' registered" and of the `bmagraph coefdensity` name refusal; pictures of the 48 built pages not paired (`bayesgraph trace _all`, `bmagraph pmp` after enumeration and `coefdensity` of two coefficients among them); `telasso`, `stteffects` and `eteffects` beyond the `tebalance density` and overlap cases; `irtgraph` after a multiple-group model; the shortest form of each word; the notebook rewriter's words; no full suite, no cert tier, no arch-check.

## Files

- `scripts/extract_teib_truth.do` (parts S, E, W), `test/cert_teib_data.do` (data and models), `scripts/tsst_truth.py --prefix teib`.
- `test/fixtures/teib_cases_truth.json` (253 cases).
- In `<C>`: `m/` (the measuring log), `tree/` (the scratch copy), `r/` (`r.do`, `r.log`, `route.json`), `p/` (`spec.jsonl`, `out/` with 25 pairs and five contact sheets), `z/` (the 10,000-draw run).

## Rulings (13dec2026)

The maintainer's words: "Accept, start 57b.1".  A-87 to A-92 are accepted.  Q-57b.1: every WP-57b graph is kept as drawn and marked under a filter (D123), none counted again.  Q-57b.2: a graph a parameter, each on the page, as Stata leaves them.  Q-57b.3: as D117.
