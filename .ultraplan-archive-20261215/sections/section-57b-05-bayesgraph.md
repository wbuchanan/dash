# Section 57b-05: bayesgraph (batch 57b.4)

Risk: red (seven kinds; several graphs from one command; five faults of the route named by the trial run, A-88).

## Overview

`dash bayesgraph trace | ac | cusum | histogram | kdensity | matrix | diagnostics` after a Bayesian estimator (`bayes:`, `bayesmh`) runs Stata's command with graphics off, reads the graphs Stata built and draws them from Stata's points (the stored-points route).  Depends on 57b-01 (55 measured cases in `test/fixtures/teib_cases_truth.json`).  Rulings: D133, D123, D119 (a graph a parameter, under Stata's names), A-87, A-88.

## User stories

- After `bayes: regress mpg weight` I type `dash bayesgraph diagnostics {mpg:weight}` and see Stata's four panels: trace, histogram, autocorrelation, density.
- `dash bayesgraph trace _all` gives a graph a parameter, named as Stata names them; `byparm` and `combine` give one graph of panels.
- After two chains each chain is a plot of its own; `sepchains` and `matrix` give a graph a chain.
- What Stata refuses, dash refuses with the same code.

## Business requirements

- BR-1: every measured form draws Stata's plots with Stata's points.
- BR-2: several graphs are dash's graphs under Stata's names (the name and a number), chain by chain as Stata numbers them.
- BR-3: a histogram's bars are as wide as the plot's own bins, for each chain and each by() panel.
- BR-4: Stata's working graph `Graph` (ac and diagnostics after two chains) is not left; a graph of the user's by that name is kept.
- BR-5: at Stata's default 10,000 draws the graphs draw; a matrix of more values than one graph's text holds is refused by name, r(920).
- BR-6: refusals code for code.

## Technical requirements

- TR-1: row `bayesgraph` in `tables/first_words.tsv` (key `c_bayesgraph`), `_dash_cmd_k_c_bayesgraph`, flag `goff` (byparm, combine and two chains refuse nodraw).
- TR-2: the ride takes out `name(<name>,replace)`; a `kdensity` plot's and a `fn_*` plot's own options are dropped (the curve is stored); `twoway tsline` is read as its `line`.
- TR-3: `"barw"` in a stored bar layer's member (`dash__sp_bw`), read by `_dash_cmd_points_layer`.
- TR-4: a graph matrix holds each series once (`"mx"`; the layer's own x and y empty, `dash__sp_mx`).
- TR-5: `_dash_cmd_bg_chains`: sepchains and matrix after several chains run once a chain with `chains(#)`; `$dash__sp_sfx` numbers the graphs.

## Test plan

- Cert: block S05 of `test/test_wp57b_truth.cscript`: Q57b05-1 25 one-graph forms (cert_stored); Q57b05-2 several graphs, matrix, bar widths, Graph, 10,000 draws; Q57b05-3 18 refusals.
- Pairs: 34 rows `bg-*`, every picture looked at.
- Not here (57b-08): help, gallery, guide, the notebook rewriter's words.

## Tasks

1. Wire; goff; stored name; kdensity and fn_ options.
2. Bar widths; matrix series once and the refusal; a graph a chain.
3. Truth block S05; pairs; records.

## As built (13dec2026, batch 57b.4)

- All of the above.  Fixed on the way (BUGS.md): the stored `name(<name>,replace)` taken as a variable ("graph 'price' registered", no page); histogram bars of two chains and of by() panels drawn with the first plot's width; `bayesgraph matrix` r(920) at 10,000 draws; one graph kept where Stata leaves a graph a chain.
- Open, for a ruling: a matrix of more than about 32,000 values (four or more parameters at 10,000 draws) is refused, r(920): Stata keeps a graph's text in one macro of 645,200 characters.
- Truth block S05 (50 s); 34 pairs agree.  Full suites not run.
