# Trial run 57 (section 57-01)

11dec2026; base `25df5b07` (branch `wp57`, cut from `wp56` at `90247b85`); trial folder `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial57/20261211/` (`<T>` below); removed at WP-57a's close.

Scope: WP-57a's commands (P4-2's split): the control charts, serrbar, cusum, the cluster dendrogram, the multivariate plots, the meta-analysis plots, the power, precision and group-sequential graphs, the lasso plots.  WP-57b's commands (treatment effects, irtgraph, bayesgraph, bmagraph) have their own trial run and were not measured.

## Environment

| Item | Value |
|---|---|
| Stata | 19.5, born 04 Nov 2026 |
| Python and Bokeh (project) | Python 3.14, Bokeh 3.9 |
| Chrome | headless, through `scripts/corpus/pairs.py`, pages opened from disk |
| Data | `sysuse auto`; typed rows (twenty inspection units, twelve studies, ten trials); twenty samples of five drawn with `set seed 57`; nothing fetched |
| W0 | `test_wp57_truth.cscript` S00 passed; `scripts/cert_shards.py check` rc 0 |

## The finding that changes the outline

The outline plans nine commands as calculations of dash's own (biplot, the dendrogram, the five control charts, serrbar, cusum) and was written before WP-55's route existed.  Measured (`scripts/extract_mvqc_truth.do`, 145 cases of part S): every form but one ends in a twoway graph, a `by()` graph or a combined graph, the three kinds the route reads.  The one exception is `loadingplot` and `scoreplot` with three or more components and no `combined`, which draw a `graph matrix`.

A scratch copy of dash with one word pointed at the route, given Stata's command by a global, was run on all 134 cases that draw, each beside Stata's picture (`<T>/route/pairs`; 18 pictures looked at, one or more a command that drew):

| Result | Cases | Which |
|---|---|---|
| A page that looks like Stata's graph (judged by command, from the pictures looked at) | 38 | `cchart`, `pchart` (also `stabilized`, varying sample sizes), `rchart`, `xchart`, `serrbar`, `cusum`, `screeplot` (also `mean`, `ci`, after `factor`), `cabiplot`, `mdsconfig`, `mdsshepard` (plain), `procoverlay` (plain), `meta galbraithplot`.  The second y axis labelled at the limits (`cchart`) is drawn right.  Seen: a `{sub:}` in a note or legend text is drawn as plain letters |
| A page that draws, with a difference seen | 25 | `shewhart` (the two panels are flat and their second-axis labels overlap); `loadingplot` (labels at the right edge cut) and `scoreplot`, `caprojection`, `mcaplot`, `mcaprojection` (combined panels: other panel sizes, y labels and the note under `mcaplot` missing); `meta labbeplot` and `estat bubbleplot` (the markers are not sized by the studies' weights); `mdsshepard, separate` (a `by()` grid of 20 panels, other sizes); `procoverlay, autoaspect` (narrower) |
| Refused: `nodraw` is not an option of the command | 27 | `power` and `ciwidth` with `graph` (18), `gsdesign` and `gsbounds` with `graphbounds` (9): the graph's own options go inside `graph()` or `graphbounds()` |
| Refused: a plot of paired coordinates stored with too few variables | 21 | `biplot` (11, `pcarrow`), `cluster dendrogram` (10, `pcspike`) |
| Refused: an axis label rule dash's reader does not take | 3 | `bicplot`: `xlabel(516.68 "{&lambda}{sub:BIC}" "")` |
| Refused: `metric()` taken as a twoway option | 7 | `meta funnelplot` |
| Refused: "invalid graph name 'price?'" | 11 | `coefpath`, `cvplot`; cause not found in this trial |
| Refused: the graph is a `graph matrix` | 2 | `loadingplot` and `scoreplot` with `components(3)` |

So 63 of 134 cases draw today and 71 are refused for seven causes, none of which is a kind of drawing dash lacks.

## Answers

| T | Question | Method | Observed | Answer |
|---|---|---|---|---|
| T-57.1 | What each command draws | part S (145 cases): the graph object's family, panels, twoway line, titles, each plot's type, serset and connect style | plot types met: `rline`, `connected`, `scatter`, `rcap`, `line`, `pcspike`, `pcarrow`, `rarea`.  Combined graphs: `shewhart` (2 panels), `biplot, separate` (2), `caprojection` (2), `mcaplot` and `mcaprojection` (one a variable), `loadingplot` and `scoreplot` (a combined graph of one panel when plain; three panels with `components(3) combined`).  `by()` graphs: `meta funnelplot, by()`, `mdsshepard, separate`, `power ..., graph(bydimension())`.  `power ..., graph(graphdimension())` leaves several graphs (`_mp_1`, `_mp_2`) | see `test/fixtures/mvqc_cases_truth.json` |
| T-57.2 | Where the points come from | the sersets of each case | every plotted row is in the graph's sersets, as in WP-56 | the route; no `data()` or r() matrix is needed |
| T-57.4 | Layout pieces | the route's pictures | present and right: the label-only second axis (`cchart`), a forced aspect (`cabiplot`, `mdsconfig`).  Not right: combined panels with a second axis (`shewhart`), combined panels of labelled scatters (`caprojection`, `mcaplot`), markers sized by weight (`labbeplot`, `bubbleplot`) | three pieces to fix in the sections that need them |
| T-57.10 | power's dimensions | 17 cases | one line a combination of the other varying parameters; `bydimension()` is a `by()` graph; `graphdimension()` several graphs; `horizontal` scatters; all drawn by Stata's own program, with r(pss_table) left | no dimension code of dash's: the route reads the graph, once `nodraw` and `name()` are passed inside `graph()` |
| T-57.11 | gsdesign and gsbounds | 11 cases | the option is `graphbounds` (shortest `graphb`), with its options in `graphbounds()`; **`graph` is refused by Stata** (198, "To graph stopping boundaries, use option graphbounds").  The graph is `rarea` regions, `connected` boundaries and `scatter` points.  Without the option nothing is drawn | on the route, as power |
| T-57.12 | Commands not examined before | part S | `procoverlay` is two labelled scatters; nothing here needs a new kind of drawing | none to report |
| T-57.13 | `estat coefplot` after two models | not run | it is WP-57b's (hdidregress) | left to 57b's trial run |
| T-57.15 | Overlays | part E | `||` after a command: 198 "| invalid name" (`cchart`, `serrbar`, `biplot`, `meta funnelplot`), 111 (`screeplot`), 198 "option | not allowed" (`power`), 198 from `coefpath`'s own parser.  `by()`: 191 for `cchart`, `screeplot`, `biplot`.  `addplot()` is **taken** by `cchart` and `screeplot` and refused by `biplot` (198) | Stata's own, and free on the route; `addplot()` as WP-54 to WP-56 ruled |
| Words | Which spellings Stata takes | part W (59 probes) | every one-word command is taken whole only (`scree` is a second name of `screeplot`).  `cluster dend`, `cluster dendrogra`, `cluster tr`, `cluster tre` are taken (`cluster den` is not); `meta funnel`, `meta galbraith`, `meta labbe` are taken as the shortest forms; `estat bubble` is taken (`estat bubb` is not).  Options: `power ..., gr`; `ciwidth ..., gr`; `gsdesign ..., graphb`; `gsbounds, graphb` | table rows as measured |
| Errors | Refusals | part E (43 probes) | no estimates: 301; wrong estimates: 301 or 321; data not meta set: 119; `cluster dendrogram` without a hierarchical clustering: 198; `cusum` on a variable that is not 0/1: 459; too few variables: 102 | Stata's own, and free on the route |

## Found on the way

1. Stata refuses forms the outline lists: `cchart ... if` (101, "if not allowed"), `pchart, generate()` (198), `estat bubbleplot, noweight` (198), `meta labbeplot` on data that are not two-group binary (198), `cvplot` after `lasso, selection(bic)` (498).
2. `bicplot` after a cross-validated lasso draws (rc 0).
3. `gsbound` (a letter short) is taken by Stata.
4. `coefpath, data()` saves its file and draws.
5. `screeplot` leaves r() only with `ci`; `loadingplot`, `scoreplot`, `coefpath`, `cvplot`, `bicplot`, `mdsshepard`, `estat bubbleplot` leave none.
6. `inlist()` with strings takes ten arguments at most (rc 130 in the first run's setup).
7. `scripts/graph_probe_helpers.do` now holds the case runner (`mx_case`) that `extract_tsst_truth.do` and `extract_mvqc_truth.do` share.  `extract_tsst_truth.do` was not run again after the change.

## Proposed amendments

| A | Proposal |
|---|---|
| A-81 | Every command of WP-57a is built on the route (Stata computes, dash draws).  The outline's own calculations for biplot, the dendrogram, the control charts, serrbar and cusum (class T; T-57.5 to T-57.7) are not the first build of any command. |
| A-82 | The first build section fixes the route's seven refusals: `nodraw` and `name()` passed inside `graph()` or `graphbounds()`; paired-coordinate plots (`pcspike`, `pcarrow`) of stored points; the axis label rule of `bicplot`; `metric()` of `meta funnelplot`; the graph-name refusal of `coefpath` and `cvplot`; a `graph matrix` graph read through WP-53's `dash matrix`. |
| A-83 | The group-sequential option is `graphbounds`, as Stata's; `graph` is refused by Stata through dash. |
| A-84 | The forms Stata refuses (found 1) are refused by Stata through dash and leave the lists. |
| A-85 | Words as measured. |
| A-86 | Sections re-cut for WP-57a: 57-02 the route's fixes (A-82) with `cchart`, `pchart`, `rchart`, `xchart`, `serrbar`, `cusum`, `screeplot`; 57-03 `shewhart`, `cluster dendrogram`, `biplot`; 57-04 `cabiplot`, `mdsconfig`, `mdsshepard`, `procoverlay`, `loadingplot`, `scoreplot`, `caprojection`, `mcaplot`, `mcaprojection` (combined panels of labelled scatters; the matrix form); 57-05 the meta plots (markers sized by weight, `{sub:}` texts); 57-06 `power`, `ciwidth`, `gsdesign`, `gsbounds`; 57-07 `coefpath`, `cvplot`, `bicplot`; 57-08 counting again under a filter, as ruled; 57-09 docs and close. |

## Rulings asked

| Q | Found | Proposal |
|---|---|---|
| Q-57.6 (new) What is counted again under a filter | on the route every graph is Stata's numbers, kept as drawn and marked (D123).  Nothing was reproduced in the page's arithmetic in this trial | count again in the page: `cchart`, `pchart`, `rchart`, `xchart` (and `shewhart`'s two panels), `serrbar` and `cusum`, whose arithmetic is sums and published constants, each only where the page's numbers equal Stata's (as D124).  Everything else kept and marked, biplot included |
| Q-57.1 Split | each command is small on the route | keep P4-2's split; WP-57a closes at 0.7.0 |
| Q-57.2 Commands with a graph option | `power`, `ciwidth` without `graph`, `gsdesign`, `gsbounds` without `graphbounds` draw nothing | as D117: Stata's output is left and nothing is drawn |
| Q-57.3 Graphs with no data rows | power, ciwidth, gsdesign, gsbounds draw from no data set | no status line and no mark under a filter: no row of the data is behind them |
| Q-57.4 biplot and dendrogram under a filter | both on the route | kept as drawn and marked |
| Q-57.5 Costly parity | none of the differences seen needs a new kind of drawing | no ruling needed now; each is fixed or measured in its section |

## Rulings (12dec2026)

The maintainer's words: "All graphs Stata produces should be produced by dash whenever it is possible to generate the graph using Bokeh." and "Accept A-81 to A-86 and count again for Q-57.6".

| D | Ruling | From |
|---|---|---|
| D132 | Under a filter the page counts again `cchart`, `pchart`, `rchart`, `xchart`, `shewhart`'s two panels, `serrbar` and `cusum`, each only where the page's numbers equal Stata's (as D124).  Every other WP-57a graph is kept as drawn and marked (D123), `biplot` and `cluster dendrogram` included. | Q-57.6, Q-57.4 |
| D133 | Every graph Stata produces is produced by dash wherever Bokeh can draw it.  No form is left out for its cost, and a difference seen is fixed in its section, not accepted (D88 and D89 kept). | the maintainer's rule |

A-81 to A-86 are accepted.  Q-57.1 is settled by A-86 (WP-57a closes at 0.7.0), Q-57.2 by D117 (a command without its graph option draws nothing), Q-57.5 needs no ruling.  **Q-57.3 is not ruled** (no status line and no mark for the power, precision and group-sequential graphs, which have no data rows): it is asked before section 57-06.

## Not done in this trial

Keyed pair measurements (the 134 pairs carry no key colour: 18 pictures were looked at, the verdicts in `pairs.json` are not evidence); the cause of the `coefpath` and `cvplot` refusal; T-57.5 to T-57.7 (biplot's arithmetic, the dendrogram's segments, the control charts' constants: not needed for a first build on the route, needed for Q-57.6 if ruled as proposed); T-57.14 (the pixel rule of weight-sized markers); T-57.17 (trial page functions and their timing); sizes and speed; the option tables of T-57.3 (on the route every option is Stata's); everything of WP-57b, the first pair of `bayesgraph diagnostics` included.

## Files

- `scripts/extract_mvqc_truth.do` (parts S, E, W), `scripts/tsst_truth.py --prefix mvqc` (reads the log, writes the fixture), `scripts/graph_probe_helpers.do` (`mx_case`).
- `test/fixtures/mvqc_cases_truth.json` (247 cases).
- In `<T>`: `m1/` (the log, sersets, SVGs), `route/` (the scratch copy `tree/`, `spec.jsonl`, `pairs/` with 134 pictures, the contact sheets `sh1.png` to `sh3.png`).

Q-57.3 ruled 12dec2026 (D134, the maintainer's words: "Marked like other kept graphs"): under a filter the power, precision and group-sequential graphs (`power`, `ciwidth`, `gsdesign`, `gsbounds`) are kept as drawn with the status line and the mark every kept graph has (D123); the proposal of no line and no mark is not taken.
