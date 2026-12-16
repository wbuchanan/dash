# Section 55-04: avplots

> Written 11dec2026 from `section-55-00-outline.md` (TR-55.9), the trial record and sections 55-02/55-03.  Batch 55.3.  Depends on 55-03.  Risk: yellow.  Case-id prefix: Q5504.

## Overview

**After.** `regress ...` then `dash avplots` draws one added-variable plot per regressor in a grid, each panel Stata's own points, line, titles and note.

## How

1. Stata's `avplots` is run by `_dash_cmd_stata_points` with `nodraw name()`.  Its graph is of the family `combine`: `.n` panels, each `.graphs[i]` a twoway graph the route already reads (plots, sersets, axis titles, `.command`), with its note in `.graphs[i].note.text[]`.
2. Every panel's plots become stored-points layers, numbered on through the panels.  The one twoway command dash rides is panel 1's (written by `_dash_cmd_sp_ride`) followed by the other panels' plots bare: the first panel's layer options stand on every panel's (WP-54's panel grid rule).
3. Each layer's member names its panel (`panel`) and the panel's own x title, y title and note (`g_xtitle`, `g_ytitle`, `g_note`); the first layer carries the grid's pairs (`pg_*`): graph combine's own options read from the combined graph's command (`rows() cols() holes() iscale() imargin() colfirst` as by()'s words, its titles as typed, `ycommon xcommon altshrink` as flags).  The renderer builds the grid from the members (`_dash_ladder_panels`), as it does a ladder's.
4. D118: each panel's points are one an observation, in the data's order (T-55.7), and are marked `rows`.

## Tests

| What | Where |
|---|---|
| Layers: every panel's points equal Stata's `.graphs[i]` sersets; panels, titles, notes; refusals 301 and Stata's own | `test_wp55_truth.cscript` block S04 |
| The grid is drawn: as many figures as regressors, each with its points | `test_cmd_forms.py::TestStoredPoints` (a row) |
| Picture | pair `avplots-grid` |

## As built (11dec2026, `8d776bc3`)

Built as planned through `_dash_cmd_stata_points`; checked by test_wp55_truth.cscript (S04: Q5504-1, Q5504-2), test_cmd_forms.py TestStoredPoints and the pairs avplots-grid (all within D89).  graph combine's `spacers()` is taken and not drawn (not measured).
