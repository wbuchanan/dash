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

## 2. The served application is suspended (25nov2026)

**Why.**  The maintainer suspended the served application: `dash serve` stops with r(199) and `dash build, server` with r(198).  No served code changed.

**What changed in the baselines.**  `scripts/arch/baseline/stata.json` only, in three of 1,264 units:

| Unit | Change |
|---|---|
| `help-dash-4652` | its `dash build, server` step records the refusal |
| `example-serve_dashboard` | the example stops at `dash build, server` with r(198) |
| `example-full_dashboard` | no change in dash: the example prints "Render time: N seconds", which differed between runs (3.00, then 4.00); the record now masks it |

**Unchanged.**  The drawn-model and after-move baselines, served layers included, in both Bokeh versions (the 186-entry check; `dash_render.py` was not touched).  The pixel baseline was not re-run: no page changed.

The re-taken baseline is the merge of two runs; only the unseeded `jitter()` example's page varies, as before.

## 3. 27nov2026: dash kpi and dash image take name() in full only

- **BUGS.md entry:** "dash kpi and dash image took nam() for name()" (closed), on the maintainer's ruling that nam() is always refused.
- **Fix:** `dash.ado`: `_dash_kpi` and `_dash_image` declare `NAME()`.
- **Test written first:** `test/test_abbreviations.cscript` A8 (failed before the fix: nam(zqk1) registered zqk1).

**What changed in the baselines.**  `scripts/arch/baseline/stata.json` only, in three of 1,264 units, each a frozen `dash kpi` command that typed `nam()`:

| Unit | Before | Now |
|---|---|---|
| `cert-06145f0ef8` | `KPI 'k10' registered (mean(mpg) = 21.30)`, rc 0 | `option name() required`, r(198) |
| `cert-11aace0e1d` | `KPI 'k10' registered (max(mpg) = 41)`, rc 0 | `option name() required`, r(198) |
| `cert-3b65b5db6a` | `KPI 'zqk1' registered`, rc 0 | `option name() required`, r(198) |

The three were recorded twice and agree.  The other 1,261 units are identical to the baseline (the full Stata check, run before the three were re-taken).  No page changed, so the model and pixel baselines stand.

## 2. 29nov2026: the t quantile has one definition (ARCH-4, fits.tdist)

- **Not a bug fix.**  The maintainer ruled on 28nov2026 that fitted-line numbers may change in insignificant digits so that the fit family can have one definition.  This row lists what changed, as that ruling asks.
- **Change:** `dash_render.py`: `_betacf`, `_betainc`, `_t_cdf` and the body of `_t_ppf` are replaced by the one definition `fits.tdist` (`_dash_r_lgamma`, `_dash_r_betacf`, `_dash_r_betainc`, `_dash_r_t_cdf`, `_dash_r_t_ppf`), from which the page's script is generated.  The Python used `math.lgamma`; the definition uses the Lanczos approximation the page's script always used, since a browser has no `lgamma`.
- **What changes in a number:** the Python t quantile, in its last digits.  Old against new on 7,449 (probability, degrees of freedom) pairs: 2,390 differ at all, the largest relative difference 1.5e-10.  The page's script gives exactly what it gave (0 of 7,449 differ).  The two languages now agree to 1.6e-12 where they agreed to 1.5e-10.

### Records that changed

| Check | Result |
|---|---|
| Drawn models and after a move, 1,002 entries, Bokeh 3.9 and 3.8, callback text masked | 1,001 identical; 1 differs |
| The one entry | `move/fpfitci [fw=rep], dropdown`, its drawn models (saved and served), not its after-move models |
| What differs in it | the y range's two ends, in the 15th and 16th significant digit: end 30.743639871761157 -> 30.743639871761125, start 9.356585038336526 -> 9.356585038336528 |

| Entry | Part | Bokeh | Old digest | New digest |
|---|---|---|---|---|
| `move/fpfitci [fw=rep], dropdown` | saved, callback text masked | 3.9 | `92b70ced08ce3557` | `53e362735b4a29e9` |
| | served, callback text masked | 3.9 | `45ac9c1d546d409b` | `dc59e1ba998b16c4` |
| | saved, callback text masked | 3.8 | `36b6177b67ed471e` | `2dc81cd23c35291e` |
| | served, callback text masked | 3.8 | `03c492d23535fd7f` | `92305f366dfe663c` |

The record's canonical form rounds a number before it is digested, which is why the other entries with a confidence band keep their digests although their quantile moved in its last digits.  The model baselines of both Bokeh versions were re-taken after this check.

