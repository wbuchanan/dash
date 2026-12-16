# Section 55-06: rocplot, rocregplot

> Written 11dec2026.  Batch 55.3.  Depends on 55-02.  Risk: red (rocregplot's option surface).  Case-id prefix: Q5506.

## Overview

**After.** `rocfit ...` then `dash rocplot [, confband]`, and `rocreg ...` then `dash rocregplot [...]`, draw Stata's graph from Stata's numbers.

## How

Both through `_dash_cmd_stata_points`, every layer stored points, marked as a fitted model's (D123): the curves are a model's (rocfit's binormal fit, rocreg's estimates and bootstrap), so the page never counts them again.  Stata parses every option (`roc() invroc() at#() classvars() bfile() btype()`); its refusals are Stata's (A-73: `roc()`/`invroc()` need a parametric fit).  rocregplot's `function` plots are lines in the graph object.

The route removes its own `name()` and `nodraw` from the graph's command wherever Stata wrote them (npgraph and others write them in another order).

## Tests

Truth block S06: layers equal Stata's plots (cases `rocplot`, `rocplot, confband`, `rocregplot` after a bootstrap fit and after `probit ml`, two classifiers), notes and legend texts stored, refusals (301 rocplot; 198 rocregplot, own words).  Pairs `rocplot-band`, `rocregplot-ml`.

## As built (11dec2026, `8d776bc3`)

Built as planned through `_dash_cmd_stata_points`; checked by test_wp55_truth.cscript (S06: Q5506-1..3), test_cmd_forms.py TestStoredPoints and the pairs rocplot-band, rocregplot-ml (all within D89).  A sorted plot's tied rows fall in an order Stata's sort seed sets: the truth helper sets `set sortseed` before both runs.
