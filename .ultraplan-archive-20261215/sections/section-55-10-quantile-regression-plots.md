# Section 55-10: estat coefplot, estat waldplot

> Written 11dec2026.  Batch 55.4.  Depends on 55-02.  Risk: yellow.  Case-id prefix: Q5510.

## Overview

**After.** `sqreg ...` or `ivqregress ...` then `dash estat coefplot [varname]`, and `ivqregress ...` then `dash estat waldplot`, draw Stata's graph from Stata's numbers.

## How

Two two-word rows of the command table (`estat` + `coefplot`, `estat` + `waldplot`), keys `c_estat_coefplot` and `c_estat_waldplot`, each through `_dash_cmd_stata_points "estat coefplot"`.  D121: the choice among the forms of `estat coefplot` is by `e(cmd)`; Stata's own `estat` makes it when dash runs the command, so the table's chooser column stays empty and any other model gets Stata's refusal (321 "estat coefplot not valid").  waldplot's command is written with `||` (55-08's `_dash_cmd_sp_bars`).  Any other `dash estat <word>` is refused as an unknown command is.

## Tests

Truth block S10: layers equal Stata's plots (coefplot after sqreg and after ivqregress, with a variable; waldplot), titles and legend texts stored; refusals 301, 321, 198 (`addplot()`).  Pairs `sq-coefplot`, `ivq-waldplot`.

## As built (11dec2026, `34d915ea`)

Built as planned: table rows `estat coefplot` and `estat waldplot` with no chooser (Stata's estat dispatches on e(cmd), D121); the `||` form of waldplot through `_dash_cmd_sp_bars`.  Tests: S10 Q5510-1..2; pairs sq-coefplot, ivq-waldplot.  Seen, within D89: the band's dotted outline on waldplot's sides.
