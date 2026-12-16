# Section 55-09: marginsplot-options

## Overview

The rest of `dash marginsplot`: `graphdimension()` (several graphs from one command), `horizontal`, `noci`, `recast()`, `recastci()`, the plot option families (`plotopts()`, `plot#opts()`, `ciopts()`, `ci#opts()`), the label options, and `margins` with `dydx()`, `at()`, `contrast`, `pwcompare` and `post`.

## Risk: [red] - several graphs from one command is new to dash's one-graph-a-command registry

## Dependencies
- Depends on: 55-08
- Batch: 55.5

## Measured (11dec2026, probes x20, x21)

- Every option but `graphdimension()` is drawn by Stata as a twoway command the route of 55-08 already reads: `horizontal` writes `rcap ..., horizontal` and swaps the connected plot's variables, with `ylabel(..., angle(0)) ylabel(, valuelabels)`; `recast(bar)` writes `bar` before `rcap`; `recastci(rarea)` writes `rarea` before the line; `noci` only the connected plots; `pwcompare` adds `legend(... title("Reference category"))`.
- `graphdimension(v)`: Stata makes graphs `<name>1`, `<name>2`, ... (`_mp_1`, ... with no name) and none `<name>`; each a twoway graph with `subtitle(..., span)`.
- Refusals: `graphdimension(nosuch)` 322 "nosuch not a dimension in margins results"; `recast(nosuch)` 198 "option recast(nosuch) not allowed"; `recastci(nosuch)` the same.
- After `margins, post` marginsplot draws and e(cmd) stays `margins`.

## How

1. Several graphs (D119): the route reads graph `$dash__sp_pick` (the first when unset), leaves the count in `$dash__sp_many`, and writes the number after the name typed (`name(ab, replace)` -> `ab1`, `ab2`); `dash` calls the command form once a graph (Stata's command runs once a graph, quietly after the first); with no name each graph takes dash's next default name.
2. A stored layer is its own plot type wherever the renderer asks a plot's type: turned under `horizontal` (`_dash_is_horizontal`), and a bar's scale runs half a bar past every stored row's x (`_dash_rows_hull` on the bar's renderer).

## Tests

Truth block S09: Q5509-1 graphdimension (each graph's points against Stata's `<name>k`), Q5509-2 each option's layers against Stata's, Q5509-3 margins with dydx(), contrast, pwcompare, post, Q5509-4 the refusals.  Python: a horizontal layer is turned; a bar with no value spans its place.  Pairs: mp-horizontal, mp-noci, mp-area, mp-bar, mp-dydx, mp-contrast, mp-pwcompare.

## As built (11dec2026, `6ed90505`)

Built as planned.  Two bugs fixed (BUGS.md): `_dash_is_horizontal` reads a stored layer's own type; `_dash_cmd_points_layer` stamps a bar's renderer with `_dash_rows_hull`.  Open in BUGS.md, general to twoway: an empty plot's key; a legend title wider than its keys.  graphdimension() is checked by the truth block only.
