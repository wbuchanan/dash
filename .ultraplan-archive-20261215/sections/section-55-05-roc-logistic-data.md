# Section 55-05: lroc, lsens, roctab, roccomp

> Written 11dec2026 from `section-55-00-outline.md`, the trial record and sections 55-02/55-03.  Batch 55.2.  Depends on 55-02.  Risk: yellow.  Case-id prefix: Q5505.

## Overview

**After.** `logistic ...` then `dash lroc` or `dash lsens` draws Stata's graph from Stata's numbers.  `dash roctab ref class, graph` and `dash roccomp ref class1 class2, graph` draw the ROC curves, which the page counts again when a filter moves (A-72); everything Stata prints and returns is Stata's.

## lroc, lsens (Stata computes)

Through `_dash_cmd_stata_points`, as 55-03.  `nograph`: Stata's command is run as typed, nothing is drawn, one note says so (D117).  `lsens`'s `genprob() gensens() genspec()` are Stata's and create its variables (BR-55.3's exception).  Stata's printed text is Stata's (D120).  `lsens` loses the data's sort order in Stata; dash puts it back.

## roctab, roccomp (dash counts the curve, A-72, TR-55.8)

1. Stata's own command is run first, as typed, with `nodraw` and a temporary `name()` when `graph` is typed: its table, its refusals and its r() are Stata's.  Without `graph`: nothing more; one note (D117).
2. With `graph`: the graph object gives the twoway line (titles, the note with the area, label rules, options) as for the route; but the command's layers are not stored points.  They are counted by one page function, `dash_c_roc`, over the rows of the reference and classification variables: the curve's points (1 - specificity, sensitivity, from (0,0) to (1,1)) and the reference line; `lorenz`: the Lorenz curve.  The build calls it through the engine; the page calls it again after a filter move (the framework of WP-54).
3. The note "Area under ROC curve = #" and roccomp's legend "… ROC area: #" are the build's (Stata's numbers); after a filter move the page writes the recounted area into them.
4. `roccomp, binormal`: the stored-points route (Stata's `rocfit` curves cannot be counted by the page).  `roccomp, separate` and `by()`: see Decisions.
5. D122: before Stata's `roccomp ..., by(g)` is called, dash counts the reference variable's values within each group of the sample; a group holding one outcome only is refused: "dash: roccomp: group <value> of <g> holds one outcome only" (198).

## Decisions

- **D-55-05.a** Weights (`[fw]`), `if` and `in`: the page function reads the weight; the rows are the plot's.
- **D-55-05.b** `roccomp, separate` is a by() graph in Stata: refused with a note until the panel route of 55-04 exists (reported at hand-back), unless it proves a small addition.
- **D-55-05.c** `roctab`'s `summary`, `detail`, `table`, `bamber`, `hanley`, `binomial`, `level()` change only what Stata prints and returns: passed to Stata.

## Tests

| What | Where |
|---|---|
| `dash_c_roc` against Stata's sersets (`model_sersets_truth.json` cases `roctab`, `roctab_lorenz`, `roccomp`, `roccomp_by`) and areas (`cmd_roc_truth.json`) | `test_cmd_forms.py`, loop over fixture rows |
| End to end: stored layers, r() equal to Stata's own run, no `graph`, refusals, D122, session unchanged, lsens's sort order | `test_wp55_truth.cscript` block S05 |
| Pictures | pairs `lroc`, `lsens`, `roctab`, `roccomp` |
| Recount under a filter | headless Chrome by hand |


## As built (11dec2026, `f0d018ea`)

- `lroc`, `lsens`: the route; flag `sort` puts lsens's rows back; `nograph` note.
- `roctab`, `roccomp`: the route with flag `roc`.  `graph` is found among the typed options (`g` at the least; Stata takes `nodraw name()` only with it).  With `graph` the route builds Stata's graph as for any command, then `_dash_cmd_sp_roc` makes each connected curve a counted layer (`dash_c_roc`: kinds roc, spec, lorenz; `need`, `wvar`, the plot's own if/in/by group) and marks the reference line `fixed`.  Not converted (stored points, marked as a fitted model's): `binormal`, a weight that is no variable, a string by() variable.
- The area: `_dash_cmd_area_follow` (a CustomJS on the curve's source) rewrites the last number of the note or the legend entry, four decimals.
- With `graph` and no `summary` Stata prints nothing and returns nothing in r(): so does dash.
- D-55-05.b: `separate` refused (198), to revisit with 55-04's panel route.
- Truth block S05 (Q5505-1..3); pairs `lroc-curve`, `lsens-curves`, `roctab-curve`, `roccomp-curves`: cannot be seen (D89); the page record `scripts/arch/baseline/jsvec.json` holds `dash_c_roc` (merged alone).
