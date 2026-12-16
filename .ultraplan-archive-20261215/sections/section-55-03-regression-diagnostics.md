# Section 55-03: regression diagnostics

> Written 11dec2026 from `section-55-00-outline.md`, the trial record (`.archplan/wp55-trial-run.md`) and section 55-02 as built.  Batch 55.2.  Depends on 55-02.  Blocks 55-04.  Risk: yellow.  Case-id prefix: Q5503.

## Overview

**Today.** Of Stata's regression diagnostics only `dash rvfplot` is drawn.

**After.** `dash rvpplot v`, `dash lvr2plot`, `dash avplot v`, `dash cprplot v [, lowess mspline]` and `dash acprplot v [, lowess mspline]` draw Stata's pictures from Stata's own numbers.  Under a filter, the points that are one-to-one with the data's rows are hidden for rows the filter leaves out (D118); lines and the marks of D123 stay.

## What the measured graphs need of the route (fixtures `model_traced_calls_truth.json`, `model_sersets_truth.json`)

| Found | Rule |
|---|---|
| Plots carry `if <temporary>` (avplot, cprplot, acprplot) | The ride is rebuilt plot by plot from the graph object: `(<object's type> v v[ v], <options>)`.  A plot's own `if`, `in` and weight are not written: the serset holds its rows. |
| `sort` on cprplot's and acprplot's plots | The serset is already in the drawn order; `sort` and `sort()` are not written. |
| `lowess`, `mspline`, `function y=x` are `line` plots in the object | Written as the object's type; the options only the typed type takes are not written (`bwidth() mean noweight logit adjust`; `bands() n()`; `range() n() droplines() base()`). |
| One parenthesis group may hold two y variables (`lsens`, 55-05) | A group gives one plot per y variable; each plot gets the group's options. |
| Legend names come from variable labels | Each plot gets `yvarlabel("<the serset variable's label>")` before the group's own options. |
| Text after the command's own plots (`||  || addplot`, `, graph options`) | Kept as typed, temporaries replaced, as in 55-02. |

## D118: rows

A plot of type `scatter` whose serset has as many rows as the data, and which is not sorted, is one point per observation in the data's order (T-55.7; measured for rvfplot, rvpplot, lvr2plot, avplot).  Its member carries `"rows":1`; the renderer then gives the layer's source the page's row ids and a view the page's filter moves, as an ordinary scatter has.  A sorted plot (cprplot, acprplot) or a serset of fewer rows carries none: Stata's sort does not say which row a point came from.  Those points stay under a filter (reported at hand-back).

## Commands

Each is a row of `tables/first_words.tsv` and a one-line grammar on `_dash_cmd_stata_points`.  No option of dash's own.

## Tests

| What | Where |
|---|---|
| Each command: rc 0, layers' types and count, points equal to the fixture's sersets, titles/note, refusals as Stata's (301, 198 varlist), session unchanged | `test_wp55_truth.cscript` block S03, loop over cases |
| Stored layers drawn for a line and a row-carrying scatter; the view follows the filter | `test_cmd_forms.py::TestStoredPoints` (rewritten to loop over fixture cases) |
| Pictures | pairs in `scripts/corpus/model_pairs.jsonl`, one a command |
| Filter in the page | headless Chrome by hand |

## Boundaries

No `avplots` (55-04).  No served code.  Baselines not re-taken.


## As built (11dec2026, `f0d018ea`)

- `_dash_cmd_sp_ride` writes each plot again from the graph object (`_dash_cmd_sp_pl`, one row a plot): the object's type; no if, in, weight, `sort`; a typed type's own options dropped where the object's type differs; a group of several y variables kept as one group (a style list is then its plots'); each plot's legend entry `legend(label(# "..."))` from its y variable's label.
- D118: `"rows":1` on a scatter that is not sorted and whose serset has the data's row count; `_dash_cmd_points_rows` (dash_render_cmd.py) gives the layer the page's row ids, so the page's filter keeps the kept rows' points.  `rvfplot`, `rvpplot`, `lvr2plot`, `avplot` are marked; `cprplot` and `acprplot` are not (sorted).
- Truth block S03 (Q5503-1, Q5503-2); pairs `rvp-points`, `lvr-points`, `avp-points`, `cpr-lowess`, `acpr-mspline`: cannot be seen (D89).
