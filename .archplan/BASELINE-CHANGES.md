# Changes to the output record's baseline

The baseline was taken at `965e20a2` (ARCH-0, commit `894c3d2b`).  It changes only for a logged bug fix or when main moves (`PLAN.md` section 3.1).  One row per change.

## 1. 25nov2026: a page's four run-dependent lists are written in a fixed order

- **BUGS.md entry:** "A page lists some of its models in an order that differs from one run to the next" (S3; closed).
- **Fix:** `dash_render.py`: `_dash_made_order`, `_dash_tool_order`, the plots and by() panel borders in `_dash_width_scale`, the three `gridplot()` sites of the saved build and the one in the served app's text, and the served app's `all_vars` (a dict, for its order).
- **Tests written first:** `test/test_page_order_is_fixed.py` (11 tests; 7 failed before the fix, all pass after).

### What the fix was shown to change, and not to change

| Check | Against | Result |
|---|---|---|
| Drawn models and after a move, 989 entries, Bokeh 3.9 and 3.8 | the ARCH-0 baseline, the four lists still compared as bags | identical |
| Stata units, 1,264 | the ARCH-0 baseline, the same way | identical |
| Three runs of the 989 entries in 6, 4 and 3 processes, every list's order compared | each other | identical (153 entries differed between runs before the fix) |
| Pictures of the 338 corpus pages through headless Chrome | the ARCH-0 pixel baseline | identical |
| Covering tests (`test_mode_parity.py` and the six other files that name the changed functions, the function map, the page digest tests) | | 11,728 passed; the two failures are not this fix's (see below) |

So the only thing that changed in what dash writes is the order of the four lists, now the same every run.

### What changed in the baseline

The record's four bag rules were removed (`scripts/arch/normalise.py`: `UNORDERED` is empty), so every list of a document is now compared with its order.  That changes the canonical form of every document, so every document digest was re-taken; nothing else in the baseline changed.

| Baseline file | Values re-taken | Values unchanged |
|---|---|---|
| `model-bokeh3.9.json`, `model-bokeh3.8.json` | the `full` and `nocode` digests of all 2,584 documents each | every note |
| `stata.json` | the `full` and `nocode` digests of the 430 pages written | every return code, displayed line, `return list`, globals digest and page shell |
| `pixels.json` | none | all |
| `inputs.json`, `stata_units.json` | none (the inputs are the same) | all |

Each re-taken baseline is again the merge of two runs: no value varies in the model baselines; in `stata.json` only the unseeded `jitter()` example's page does, as before.

### Not this fix's

`test/test_help_claims_notebooks.py` fails in this working tree on two tests because `.ultraplan/research/trial-run.md` was moved to `.ultraplan-archive-20261124/` when the WP-52 plan was written (an uncommitted change of 24nov2026).  It is reported to the maintainer and left as it is: `.ultraplan/` is not to be changed by the architecture work.
