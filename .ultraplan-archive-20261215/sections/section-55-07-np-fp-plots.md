# Section 55-07: npgraph, fracplot, fp plot

> Written 11dec2026.  Batch 55.3.  Depends on 55-02.  Risk: yellow.  Case-id prefix: Q5507.

## Overview

**After.** `npregress kernel ...` then `dash npgraph`; `fracpoly ...` or `mfp ...` then `dash fracplot [varname]`; `fp ...` then `dash fp plot, residuals(none)`: Stata's graph from Stata's numbers.

## How

Through `_dash_cmd_stata_points`.  `fp plot` is the table's first two-word command of this route (`word2` = `plot`, key `c_fp_plot`).  D118: the points of `npgraph` and `fracplot` are marked `rows` only if the trial of this section shows their sersets hold one row an observation in the data's order; otherwise they stay (reported at hand-back).

## Tests

Truth block S07: layers equal Stata's plots, titles and notes stored, refusals (198 npgraph, 301 fracplot and fp plot; `fp plot, residuals(partial)` 198).  Pairs `npgraph`, `fracplot`, `fp-plot`.

## As built (11dec2026, `8d776bc3`)

Built as planned through `_dash_cmd_stata_points`; checked by test_wp55_truth.cscript (S07: Q5507-1, Q5507-2), test_cmd_forms.py TestStoredPoints and the pairs npgraph-mean, fracplot-fit, fp-plot-band (all within D89).  Trial: the sersets of npgraph's and fracplot's points are not in the data's order, so they are not marked `rows` and stay under a filter.
