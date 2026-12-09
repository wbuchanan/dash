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

## 4. 01dec2026: the fit helpers are the page's own (ARCH-4 option B)

- **Not a bug fix.**  The maintainer chose option B on 01dec2026: a rule the page recomputes after a move is written once, in the page's JavaScript, and the build calls it through an engine embedded in Python.  The maintainer ruled on 28nov2026 that fitted-line numbers may change in insignificant digits; PLAN.md's BR-B2 bounds a changed number at 1e-9 of the largest magnitude in its column.
- **Change:** `dash_render.py`: `_stata_lowess`, `_fp_prepare`, `_fp_design`, `_qfit_design`, `_natural_cubic_spline`, `_stata_invsym_keep`, `_lpoly_kept_columns`, `_dash_lpoly_weights`, `_dash_invnormal`, `_dash_insert_breaks`, `_dash_fill_vertices` and `_dash_contour_points` call the page's own functions (`dash_lowess` ... `dash_contour_points`).  The thin-plate spline's solve (`_dash_tps_fit`) is not converted: the page's solver and numpy's least squares differ by up to 2.2e-7 of the largest weight, which moves `corpus/contour by() shared cuts` by 3.3e-8 of its scale, past BR-B2's bound; it awaits the maintainer's ruling.
- **What changes in a number:** old against new on the real calls of the 1,002 record entries: every function within 1e-9 (lowess at most 4.8e-17, the fp design 7.4e-17, invnormal 2.6e-15).

### Records that changed

| Check | Result |
|---|---|
| Drawn models and after a move, 1,002 entries, Bokeh 3.9 and 3.8, callback text masked | 991 identical under 3.9 (992 under 3.8); the rest differ in their last digits |
| The largest change in any drawn number of those entries, relative to the largest magnitude in its column (each entry drawn by the old tree and the new, every model paired) | 4.4e-15 |

| Entry | Part | Bokeh | Old digest | New digest |
|---|---|---|---|---|
| `move/arch4 weights: fpfit [aw=price], slider` (largest change 4.4e-15) | served after, callback text masked | 3.8 | `72d38c3339243b19` | `37c0a07d89fb2d5e` |
|  | served after, callback text masked | 3.9 | `7c0574902ab31fc3` | `4d55e2a3022d2371` |
| `move/fpfit [aw=weight] (plot grid rule), slider` (largest change 7.1e-16) | saved, callback text masked | 3.8 | `e276a61fdf591f31` | `f708ad3cf2d2baa1` |
|  | served, callback text masked | 3.8 | `93e58e201418b3a5` | `4209ad49d9658c41` |
|  | served after, callback text masked | 3.8 | `1e90c15ce4cb45e7` | `3104337b43b06d22` |
|  | saved, callback text masked | 3.9 | `501abfd74fcc1aea` | `b3d33ea3c746ae98` |
|  | served, callback text masked | 3.9 | `a86e568fb54ac6a8` | `9884d144cc0cbe0b` |
|  | served after, callback text masked | 3.9 | `c64533eeb9fc9244` | `cd54c6af06f01e72` |
| `move/fpfit with its own if emptied, slider to 10000` (largest change 4.3e-16) | saved, callback text masked | 3.8 | `eb973166e62b75af` | `f7c44ae26c6de5de` |
|  | served, callback text masked | 3.8 | `d0d04d1674fbd31d` | `ae9eb0e6b4cae9a9` |
|  | saved, callback text masked | 3.9 | `95245aa75af2a29b` | `7d872a55e37a53e2` |
|  | served, callback text masked | 3.9 | `7202361ccf2391cf` | `97a6ac7030112132` |
| `move/fpfit, range to 4500-11385` (largest change 4.8e-16) | served after, callback text masked | 3.8 | `8ea706f5d2289dcf` | `6a97a8972911b731` |
|  | served after, callback text masked | 3.9 | `e5c8b847d571e4d3` | `bc9b7007ca33d117` |
| `move/fpfit, slider to 4500` (largest change 4.8e-16) | served after, callback text masked | 3.8 | `5b7968cb7c8a159a` | `963296c3bb4362f3` |
|  | served after, callback text masked | 3.9 | `69915959e2c88238` | `b55b01dc6b37d0c7` |
| `move/fpfitci level(90), range` (largest change 6.2e-16) | served after, callback text masked | 3.8 | `a902e33af6f2a625` | `3bb8cd9f136424b0` |
|  | served after, callback text masked | 3.9 | `f12efdb8a7ca68c0` | `d9352d218ef0ba37` |
| `move/fpfitci, range to 4500-11385` (largest change 6.3e-16) | served after, callback text masked | 3.8 | `4c1c73e159e4e2e3` | `8fd71a89192b3f6c` |
|  | served after, callback text masked | 3.9 | `a4367dd41878d67f` | `40881ebff4caeefb` |
| `move/fpfitci, slider to 4500` (largest change 6.3e-16) | served after, callback text masked | 3.8 | `35095e6ee6bbc170` | `24a4bf065a070b21` |
|  | served after, callback text masked | 3.9 | `a31b420c9045aa66` | `30b95296d93588a6` |
| `move/lowess logit on a 0/1 y, dropdown` (largest change 1.0e-16) | saved, callback text masked | 3.8 | `a135031f6a92bd53` | `d71f25a80f9850fa` |
|  | served, callback text masked | 3.8 | `7a9d47ee03f1bc92` | `66f3fab65286bfa1` |
|  | saved, callback text masked | 3.9 | `a135031f6a92bd53` | `d71f25a80f9850fa` |
|  | served, callback text masked | 3.9 | `7a9d47ee03f1bc92` | `66f3fab65286bfa1` |
| `move/lpolyci degree(1) bwidth(400) pwidth(600) level(90), range` (largest change 1.2e-16) | saved, callback text masked | 3.8 | `b4f62873260df5d9` | `010c98a6fec42e49` |
|  | served, callback text masked | 3.8 | `049a1adac609bb38` | `a830069f19ee0619` |
|  | served after, callback text masked | 3.8 | `bf3f4a237c6a2f1c` | `07f2d3caabe45bb1` |
|  | saved, callback text masked | 3.9 | `b77bbaf9465de033` | `6aca84db9e855fa6` |
|  | served, callback text masked | 3.9 | `feb7d086be814bfd` | `c01e46cb6d7b1ca9` |
|  | served after, callback text masked | 3.9 | `43a25085e520c5cf` | `b50fb82ede95e4fb` |
| `move/lpolyci var(4) [aw=weight], slider` (largest change 2.2e-16) | saved, callback text masked | 3.9 | `285f4777817d5a64` | `e563e06db95f2da9` |
|  | served, callback text masked | 3.9 | `e17c3d126233905b` | `e3dc412457238dd2` |

The callback text of every page that carries the format writer changed in the commit before this one (`da11a102`: the generated-block markers of formats.text and dates.calendar dropped); the record was identical with callback text masked, and the `full` digests were not re-taken then.  Both model baselines are re-taken now, from the full runs above, so the `full` digests take that change too.

## 5. 01dec2026: the page's least squares takes the Python's rules

- **BUGS.md entry:** "The page's least squares kept every column of a nearly collinear design and solved the normal equations, off Stata's df and band" (closed).
- **Fix:** `dash_render.py`, the page's script (`_FILTER_JS`): `dash_wls` and `dash_fitci_se` take `_dash_wls`'s and `_dash_fitci_se`'s rules with a one-sided Jacobi SVD (`dash_svd`, new); the fp search fits the pairs `dash_fp_screen` (new, `_fp_screen`'s rule) keeps.  Only the page's refit after a move changes; the build's first draw is the Python's, as before.
- **Tests written first:** `test/test_page_least_squares.py` (12 tests; 3 failed before the fix: the df, the band and tc2's curve; the 6 screen tests name a function the page did not have).

### Records that changed

| Check | Result |
|---|---|
| Drawn models and after a move, 1,002 entries, Bokeh 3.9 and 3.8, callback text masked | 959 identical; the same 43 differ under both, each in its saved page's after-move models alone |
| The largest change in any drawn number of those 43 (each entry drawn by the old tree and the new, its documents in canonical form with the callback text masked, every model paired by type and shape) | 2.5e-14, in a data source (a number in a list against itself, a typed array's against its largest magnitude); a range end's 1.7e-14 |
| The page's functions on their recorded inputs (`scripts/arch/jsvec.py`) | `dash_wls` and `dash_fp_fit`: their held inputs kept, their results re-taken (a fit is now held in SVD form: `basis` and `meat` where `Ainv` was); `dash_fitci_se`: its 8 vectors re-taken from a new run (its input is such a fit); `dash_svd` and `dash_fp_screen` added; every other record unchanged |
| Trial 4-T1's fit pair (`test_py2js.py`) | held to the vectors the trial recorded, now in `scripts/arch/trial4t1/fit_record.json` |

| Entry | Part | Bokeh | Old digest | New digest |
|---|---|---|---|---|
| `move/P1.23a: a date second axis with a fit after a range move` (largest change 4.8e-16) | saved after, callback text masked | 3.8 | `0145b95b2b9e0cb3` | `4bd01e07e15f7271` |
|  | saved after, callback text masked | 3.9 | `0145b95b2b9e0cb3` | `4bd01e07e15f7271` |
| `move/WP-30 P1.15c: two layers under by(), range` (largest change 3.8e-16) | saved after, callback text masked | 3.8 | `e140ab59ccdb5a88` | `098737bf04d1a4c8` |
|  | saved after, callback text masked | 3.9 | `e140ab59ccdb5a88` | `098737bf04d1a4c8` |
| `move/a linked pair, dropdown` (largest change 1.8e-16) | saved after, callback text masked | 3.8 | `5ff6b642870d48a1` | `bfc856c37caaab33` |
|  | saved after, callback text masked | 3.9 | `5ff6b642870d48a1` | `bfc856c37caaab33` |
| `move/arch4 weights: fpfit [aw=price], slider` (largest change 3.6e-15) | saved after, callback text masked | 3.8 | `c139cd8463f2e167` | `7770144629ffca91` |
|  | saved after, callback text masked | 3.9 | `c139cd8463f2e167` | `7770144629ffca91` |
| `move/arch4 weights: lfit [aw=price], dropdown` (largest change 4.1e-16) | saved after, callback text masked | 3.8 | `e7f89feb925a7ed0` | `dc19dd74c198ec6b` |
|  | saved after, callback text masked | 3.9 | `e7f89feb925a7ed0` | `dc19dd74c198ec6b` |
| `move/arch4 weights: lfitci [fw=rep], range` (largest change 6.2e-16) | saved after, callback text masked | 3.8 | `6b9404456e524d74` | `494672e9e875e61d` |
|  | saved after, callback text masked | 3.9 | `6b9404456e524d74` | `494672e9e875e61d` |
| `move/arch4 weights: qfitci [aw=price], range` (largest change 9.2e-16) | saved after, callback text masked | 3.8 | `6ca003ed885519df` | `e854d6579b700a3b` |
|  | saved after, callback text masked | 3.9 | `6ca003ed885519df` | `e854d6579b700a3b` |
| `move/default axes after a range move` (largest change 3.0e-16) | saved after, callback text masked | 3.8 | `5875165382101437` | `c901af562ae4d132` |
|  | saved after, callback text masked | 3.9 | `5875165382101437` | `c901af562ae4d132` |
| `move/fpfit [aw=weight] (plot grid rule), slider` (largest change 1.6e-15) | saved after, callback text masked | 3.8 | `969a44d88e4119f7` | `21c8f220c77ac804` |
|  | saved after, callback text masked | 3.9 | `969a44d88e4119f7` | `21c8f220c77ac804` |
| `move/fpfit, dropdown` (largest change 4.7e-16) | saved after, callback text masked | 3.8 | `160a910a1c4d958c` | `065dc769f1647b42` |
|  | saved after, callback text masked | 3.9 | `160a910a1c4d958c` | `065dc769f1647b42` |
| `move/fpfit, dropdown to Foreign` (largest change 4.7e-16) | saved after, callback text masked | 3.8 | `1e4670a939d7b4c7` | `996b1ecc11dbb800` |
|  | saved after, callback text masked | 3.9 | `1e4670a939d7b4c7` | `996b1ecc11dbb800` |
| `move/fpfit, range to 4500-11385` (largest change 7.0e-15) | saved after, callback text masked | 3.8 | `2db91984d0c3b1bb` | `34965e411e8eb6d4` |
|  | saved after, callback text masked | 3.9 | `2db91984d0c3b1bb` | `34965e411e8eb6d4` |
| `move/fpfit, slider to 4500` (largest change 7.0e-15) | saved after, callback text masked | 3.8 | `14c9628b2961c908` | `8a116467db2a68d5` |
|  | saved after, callback text masked | 3.9 | `14c9628b2961c908` | `8a116467db2a68d5` |
| `move/fpfitci [fw=rep], dropdown` (largest change 1.1e-15) | saved after, callback text masked | 3.8 | `57fe9f6d83114190` | `e904c04ab85bac55` |
|  | saved after, callback text masked | 3.9 | `57fe9f6d83114190` | `e904c04ab85bac55` |
| `move/fpfitci level(90), range` (largest change 7.9e-15) | saved after, callback text masked | 3.8 | `699f9ddc1a68ef95` | `55701c0169fcec7b` |
|  | saved after, callback text masked | 3.9 | `699f9ddc1a68ef95` | `55701c0169fcec7b` |
| `move/fpfitci, dropdown to Foreign` (largest change 8.7e-16) | saved after, callback text masked | 3.8 | `39b24cd2c8c423f4` | `8a47dd7fa97a0866` |
|  | saved after, callback text masked | 3.9 | `39b24cd2c8c423f4` | `8a47dd7fa97a0866` |
| `move/fpfitci, range to 4500-11385` (largest change 8.2e-15) | saved after, callback text masked | 3.8 | `2480b15d84ca39ca` | `2fbf3dc39f13e489` |
|  | saved after, callback text masked | 3.9 | `2480b15d84ca39ca` | `2fbf3dc39f13e489` |
| `move/fpfitci, slider to 4500` (largest change 8.2e-15) | saved after, callback text masked | 3.8 | `fa4fc683595ce2cd` | `15c3fcb90e228546` |
|  | saved after, callback text masked | 3.9 | `fa4fc683595ce2cd` | `15c3fcb90e228546` |
| `move/legend(box margin(small)) with an lfit after a dropdown move (WP-43 LT-3)` (largest change 1.8e-16) | saved after, callback text masked | 3.8 | `1f7aa5cc5a4580bb` | `c6c46775d0c321a2` |
|  | saved after, callback text masked | 3.9 | `1f7aa5cc5a4580bb` | `c6c46775d0c321a2` |
| `move/legend(holes(1) cols(1)) with an lfit after a dropdown move (WP-43 LT-17)` (largest change 1.8e-16) | saved after, callback text masked | 3.8 | `8c258554584699a8` | `2cb481475383e77a` |
|  | saved after, callback text masked | 3.9 | `8c258554584699a8` | `2cb481475383e77a` |
| `move/lfit [aw=weight], slider` (largest change 9.4e-16) | saved after, callback text masked | 3.8 | `b24193921ba9afdf` | `8c30f14e32de6541` |
|  | saved after, callback text masked | 3.9 | `b24193921ba9afdf` | `8c30f14e32de6541` |
| `move/lfit emptied, slider to 10000` (largest change 3.9e-16) | saved after, callback text masked | 3.8 | `24ed762715e2f602` | `8574ec1ecc83e61d` |
|  | saved after, callback text masked | 3.9 | `24ed762715e2f602` | `8574ec1ecc83e61d` |
| `move/lfit on a date x, range` (largest change 3.2e-16) | saved after, callback text masked | 3.8 | `1264faf5575cd9ba` | `91ff53bb8a3164e1` |
|  | saved after, callback text masked | 3.9 | `1264faf5575cd9ba` | `91ff53bb8a3164e1` |
| `move/lfit under by(), range` (largest change 3.8e-16) | saved after, callback text masked | 3.8 | `6444be0fa9706445` | `1551f38b3867737a` |
|  | saved after, callback text masked | 3.9 | `6444be0fa9706445` | `1551f38b3867737a` |
| `move/lfit, dropdown` (largest change 1.8e-16) | saved after, callback text masked | 3.8 | `0aab344f8915ccab` | `785c8503a4b8548e` |
|  | saved after, callback text masked | 3.9 | `0aab344f8915ccab` | `785c8503a4b8548e` |
| `move/lfit, dropdown to Foreign` (largest change 1.8e-16) | saved after, callback text masked | 3.8 | `59bf3c533cd29460` | `ef21b6f7adeddd89` |
|  | saved after, callback text masked | 3.9 | `59bf3c533cd29460` | `ef21b6f7adeddd89` |
| `move/lfit, range to 4500-11385` (largest change 3.0e-16) | saved after, callback text masked | 3.8 | `f61c7eecb985c95f` | `fdbf12d6a7fbdc80` |
|  | saved after, callback text masked | 3.9 | `f61c7eecb985c95f` | `fdbf12d6a7fbdc80` |
| `move/lfit, slider to 4500` (largest change 3.0e-16) | saved after, callback text masked | 3.8 | `3861d48f4ed7281d` | `3d94900607da68d1` |
|  | saved after, callback text masked | 3.9 | `3861d48f4ed7281d` | `3d94900607da68d1` |
| `move/lfitci stdf, slider` (largest change 3.9e-16) | saved after, callback text masked | 3.8 | `cd3e9b14d2557cd9` | `cdb321266c10b561` |
|  | saved after, callback text masked | 3.9 | `cd3e9b14d2557cd9` | `cdb321266c10b561` |
| `move/lfitci, dropdown` (largest change 3.4e-16) | saved after, callback text masked | 3.8 | `bc6971dfdfb63ce3` | `9e1a5201ff10971e` |
|  | saved after, callback text masked | 3.9 | `bc6971dfdfb63ce3` | `9e1a5201ff10971e` |
| `move/lfitci, dropdown to Foreign` (largest change 3.4e-16) | saved after, callback text masked | 3.8 | `fe605aad9991eed8` | `abb3f219ca7747a7` |
|  | saved after, callback text masked | 3.9 | `fe605aad9991eed8` | `abb3f219ca7747a7` |
| `move/lfitci, range to 4500-11385` (largest change 4.4e-16) | saved after, callback text masked | 3.8 | `e3bfa43d4eeb8827` | `0a0aeb18eee34d38` |
|  | saved after, callback text masked | 3.9 | `e3bfa43d4eeb8827` | `0a0aeb18eee34d38` |
| `move/lfitci, slider to 4500` (largest change 4.4e-16) | saved after, callback text masked | 3.8 | `4d665dfa7a00dbfe` | `b1923baf87857d23` |
|  | saved after, callback text masked | 3.9 | `4d665dfa7a00dbfe` | `b1923baf87857d23` |
| `move/qfit emptied, slider to 10000` (largest change 4.1e-16) | saved after, callback text masked | 3.8 | `378d2286ab05413d` | `ab4ea8f03386c3a4` |
|  | saved after, callback text masked | 3.9 | `378d2286ab05413d` | `ab4ea8f03386c3a4` |
| `move/qfit with range(1500 5500) n(7), dropdown` (largest change 2.5e-14) | saved after, callback text masked | 3.8 | `f4bbf02f5f2b7aec` | `399e403ce01cb099` |
|  | saved after, callback text masked | 3.9 | `f4bbf02f5f2b7aec` | `399e403ce01cb099` |
| `move/qfit, dropdown to Foreign` (largest change 2.7e-16) | saved after, callback text masked | 3.8 | `ffa72c9a9a3f8144` | `d13b0ed22712c7f3` |
|  | saved after, callback text masked | 3.9 | `ffa72c9a9a3f8144` | `d13b0ed22712c7f3` |
| `move/qfit, range` (largest change 2.9e-16) | saved after, callback text masked | 3.8 | `3da400bd5c18f82a` | `772615078527bee1` |
|  | saved after, callback text masked | 3.9 | `3da400bd5c18f82a` | `772615078527bee1` |
| `move/qfit, range to 4500-11385` (largest change 2.9e-16) | saved after, callback text masked | 3.8 | `658e9b36a3ab3ee6` | `71b3ccbcbb1884a6` |
|  | saved after, callback text masked | 3.9 | `658e9b36a3ab3ee6` | `71b3ccbcbb1884a6` |
| `move/qfit, slider to 4500` (largest change 2.9e-16) | saved after, callback text masked | 3.8 | `a2ad9a21b07020d8` | `37a48270dfb17dbf` |
|  | saved after, callback text masked | 3.9 | `a2ad9a21b07020d8` | `37a48270dfb17dbf` |
| `move/qfitci level(90), range` (largest change 5.8e-16) | saved after, callback text masked | 3.8 | `54b816aad3132b75` | `4d84344a738ab343` |
|  | saved after, callback text masked | 3.9 | `54b816aad3132b75` | `4d84344a738ab343` |
| `move/qfitci, dropdown to Foreign` (largest change 4.0e-16) | saved after, callback text masked | 3.8 | `d980cb804c823c2c` | `a3c834fcf4e1e3e4` |
|  | saved after, callback text masked | 3.9 | `d980cb804c823c2c` | `a3c834fcf4e1e3e4` |
| `move/qfitci, range to 4500-11385` (largest change 7.6e-16) | saved after, callback text masked | 3.8 | `d897ec925dd4662e` | `522195b1c5a0e8d6` |
|  | saved after, callback text masked | 3.9 | `d897ec925dd4662e` | `522195b1c5a0e8d6` |
| `move/qfitci, slider to 4500` (largest change 7.6e-16) | saved after, callback text masked | 3.8 | `a1dab931dc947cee` | `81880b37b391725f` |
|  | saved after, callback text masked | 3.9 | `a1dab931dc947cee` | `81880b37b391725f` |

The model baselines of both Bokeh versions were re-taken after this check.

## 6. 01dec2026: least squares, the band and the fp search are the page's (ARCH-4 option B)

- **Not a bug fix.**  The maintainer chose option B on 01dec2026 and ruled on 28nov2026 that fitted-line numbers may change in insignificant digits; PLAN.md's BR-B2 bounds a changed number at 1e-9 of the largest magnitude in its column.
- **Change:** `dash_render.py`: `_dash_wls`, `_dash_fitci_se` and `GlyphMapper._fp_fit` call the page's `dash_wls`, `dash_fitci_se` and `dash_fp_fit`; `GlyphMapper._fp_screen` (with `_FP_SCREEN_MARGIN` and `_FP_SCREEN_COND`) and `GlyphMapper._fp_prepare` are deleted, no code that runs reaching them (the page's search screens and prepares x itself).  A fit no longer carries `cov`: the band is read from its SVD form, as before.
- **What changes in a number:** old against new on the record's real calls: least squares to 1.2e-15 (fitted values) and 4.4e-14 (band), the fp search's curve to 1.2e-15 and band to 3.1e-15, with the same powers, df and rank.

### Records that changed

| Check | Result |
|---|---|
| Drawn models and after a move, 1,002 entries, Bokeh 3.9 and 3.8, callback text masked | 946 identical; the same 56 differ under both, in their first draws (saved and served) and, for 30, the served after-move state |
| The largest change in any drawn number of those 56 (each entry drawn by the old tree and the new, its documents in canonical form with the callback text masked, every model paired by type and shape) | 5.3e-14, a range end against itself; in a data source 5.6e-15 |
| The page's functions on their recorded inputs | identical (the page's script did not change) |

| Entry | Part | Bokeh | Old digest | New digest |
|---|---|---|---|---|
| `corpus/bartype numkeys below noback zvarlabel (WP-47 basic:PT-11)` (largest change 7.2e-16) | saved, callback text masked | 3.8 | `87b265a7625bf4bd` | `e76886dddf1c608d` |
|  | saved, callback text masked | 3.9 | `f19ed9cdba72631d` | `81ca93ccf9073b97` |
|  | served, callback text masked | 3.8 | `159fd44ad12020a9` | `c7baa42841e11db9` |
|  | served, callback text masked | 3.9 | `3260d8d1f7aca8df` | `8967285d38c102b1` |
| `corpus/fpfit` (largest change 8.6e-16) | saved, callback text masked | 3.8 | `c5371343062410d2` | `10eeec4e6273cc91` |
|  | saved, callback text masked | 3.9 | `91deceef680ea098` | `1189b8fbc860a1ad` |
|  | served, callback text masked | 3.8 | `c5371343062410d2` | `10eeec4e6273cc91` |
|  | served, callback text masked | 3.9 | `91deceef680ea098` | `1189b8fbc860a1ad` |
| `corpus/fpfitci` (largest change 9.2e-16) | saved, callback text masked | 3.8 | `a1a9b8525da355b3` | `d99779f455ef97e4` |
|  | saved, callback text masked | 3.9 | `2a496c7fc3d44390` | `d766be8869477482` |
|  | served, callback text masked | 3.8 | `a1a9b8525da355b3` | `d99779f455ef97e4` |
|  | served, callback text masked | 3.9 | `2a496c7fc3d44390` | `d766be8869477482` |
| `corpus/fpfitci at level(90)` (largest change 1.0e-15) | saved, callback text masked | 3.8 | `4270202f5fff6b65` | `526ba7f57c32bdc6` |
|  | saved, callback text masked | 3.9 | `3e7554b06af694d5` | `0762872cfb461c7f` |
|  | served, callback text masked | 3.8 | `4270202f5fff6b65` | `526ba7f57c32bdc6` |
|  | served, callback text masked | 3.9 | `3e7554b06af694d5` | `0762872cfb461c7f` |
| `corpus/legend(order(1 "Group 2" 3 "Three"))` (largest change 2.4e-16) | saved, callback text masked | 3.8 | `8593460bc9caf147` | `99b46810eb527477` |
|  | saved, callback text masked | 3.9 | `ccef9063f0598e89` | `e2cb13c2692b44dd` |
|  | served, callback text masked | 3.8 | `b2580f5c779b8657` | `74c8277b5a8b7085` |
|  | served, callback text masked | 3.9 | `b135e245269ff522` | `75cd0c37e6a33424` |
| `corpus/lfitci` (largest change 7.2e-16) | saved, callback text masked | 3.8 | `06135723c12f1a9d` | `3fb3231ca8c35d3d` |
|  | saved, callback text masked | 3.9 | `40909875d605fab2` | `1aba665b220ae8a2` |
|  | served, callback text masked | 3.8 | `06135723c12f1a9d` | `3fb3231ca8c35d3d` |
|  | served, callback text masked | 3.9 | `40909875d605fab2` | `1aba665b220ae8a2` |
| `corpus/lfitci at level(90)` (largest change 7.1e-16) | saved, callback text masked | 3.8 | `0abfbf6b53416621` | `fc3fe0e279080630` |
|  | saved, callback text masked | 3.9 | `78938b424a18c2cb` | `044761b7d8720206` |
|  | served, callback text masked | 3.8 | `0abfbf6b53416621` | `fc3fe0e279080630` |
|  | served, callback text masked | 3.9 | `78938b424a18c2cb` | `044761b7d8720206` |
| `corpus/lfitci ciplot(bar) (WP-46 RH-3)` (largest change 3.2e-16) | saved, callback text masked | 3.8 | `74cfaf9722a415d2` | `f9559524b5f99988` |
|  | saved, callback text masked | 3.9 | `10e3a69b39d4f405` | `2090de19f5609d72` |
|  | served, callback text masked | 3.8 | `74cfaf9722a415d2` | `f9559524b5f99988` |
|  | served, callback text masked | 3.9 | `10e3a69b39d4f405` | `2090de19f5609d72` |
| `corpus/lfitci fitplot(scatter) ciplot(rcap) (WP-31 C4)` (largest change 3.2e-16) | saved, callback text masked | 3.8 | `bcaacf2c10071c1b` | `f73aaed3e3cbff71` |
|  | saved, callback text masked | 3.9 | `8144b22d2ed77759` | `f300b01db51ea5e0` |
|  | served, callback text masked | 3.8 | `bcaacf2c10071c1b` | `f73aaed3e3cbff71` |
|  | served, callback text masked | 3.9 | `8144b22d2ed77759` | `f300b01db51ea5e0` |
| `corpus/lfitci nofit (WP-31 C4)` (largest change 7.2e-16) | saved, callback text masked | 3.8 | `cad87db71a7c8f97` | `778f61cced20bfd2` |
|  | saved, callback text masked | 3.9 | `25fe3bd324e2daf4` | `19700a2839891ac2` |
|  | served, callback text masked | 3.8 | `cad87db71a7c8f97` | `778f61cced20bfd2` |
|  | served, callback text masked | 3.9 | `25fe3bd324e2daf4` | `19700a2839891ac2` |
| `corpus/lfitci nofit then scatter` (largest change 7.2e-16) | saved, callback text masked | 3.8 | `793e1a15fcb74821` | `fcfec71684a1167d` |
|  | saved, callback text masked | 3.9 | `d2983d85dd0aa4e6` | `e46e2e8947bf334a` |
|  | served, callback text masked | 3.8 | `19ef8d71405e3ede` | `707f41e4502881a5` |
|  | served, callback text masked | 3.9 | `48c06e6d41ff8f9c` | `fc53ed7713092253` |
| `corpus/lfitci under by()` (largest change 6.0e-16) | saved, callback text masked | 3.8 | `7af2fbaf7d4e545b` | `52a4ae1553e8ee5b` |
|  | saved, callback text masked | 3.9 | `8e4f35e4f2e3f4d3` | `5d17328386b19b7f` |
|  | served, callback text masked | 3.8 | `7af2fbaf7d4e545b` | `52a4ae1553e8ee5b` |
|  | served, callback text masked | 3.9 | `8e4f35e4f2e3f4d3` | `5d17328386b19b7f` |
| `corpus/lfitci with a per-plot level` (largest change 6.9e-16) | saved, callback text masked | 3.8 | `188cb2e1cd2274ea` | `03953b39fed095eb` |
|  | saved, callback text masked | 3.9 | `16fe9a797fe0cf4e` | `1c670f16c698cebd` |
|  | served, callback text masked | 3.8 | `188cb2e1cd2274ea` | `03953b39fed095eb` |
|  | served, callback text masked | 3.9 | `16fe9a797fe0cf4e` | `1c670f16c698cebd` |
| `corpus/lfitci, clcolor` (largest change 7.2e-16) | saved, callback text masked | 3.8 | `fde54ff4c67c73fe` | `89288a757b7fec3e` |
|  | saved, callback text masked | 3.9 | `41f105eaf7ff71fc` | `ed296d99fa131efa` |
|  | served, callback text masked | 3.8 | `fde54ff4c67c73fe` | `89288a757b7fec3e` |
|  | served, callback text masked | 3.9 | `41f105eaf7ff71fc` | `ed296d99fa131efa` |
| `corpus/lfitci, fintensity(150)` (largest change 7.2e-16) | saved, callback text masked | 3.8 | `90f76b7645c5b4e7` | `492ebb918a1c8a67` |
|  | saved, callback text masked | 3.9 | `1ccdff20468252b4` | `6c74083ce6886f3c` |
|  | served, callback text masked | 3.8 | `90f76b7645c5b4e7` | `492ebb918a1c8a67` |
|  | served, callback text masked | 3.9 | `1ccdff20468252b4` | `6c74083ce6886f3c` |
| `corpus/lfitci, stdf` (largest change 8.4e-16) | saved, callback text masked | 3.8 | `1a6f296b06e081cd` | `bd6c9ca81cc153ee` |
|  | saved, callback text masked | 3.9 | `1f8d4d5ad4e06b04` | `aa10b166cd99795a` |
|  | served, callback text masked | 3.8 | `1a6f296b06e081cd` | `bd6c9ca81cc153ee` |
|  | served, callback text masked | 3.9 | `1f8d4d5ad4e06b04` | `aa10b166cd99795a` |
| `corpus/named styles on a ci fit` (largest change 7.2e-16) | saved, callback text masked | 3.8 | `f9e7e9bba82b56ce` | `f3331209f70078bd` |
|  | saved, callback text masked | 3.9 | `5a8874702dcabf3c` | `02112bb30e7bb7da` |
|  | served, callback text masked | 3.8 | `f9e7e9bba82b56ce` | `f3331209f70078bd` |
|  | served, callback text masked | 3.9 | `5a8874702dcabf3c` | `02112bb30e7bb7da` |
| `corpus/qfit` (largest change 2.4e-16) | saved, callback text masked | 3.8 | `9e1559ff74cf2dab` | `e02a27e5a1974c2a` |
|  | saved, callback text masked | 3.9 | `ceb001fd2886dc9a` | `2b137846c4c2ad5e` |
|  | served, callback text masked | 3.8 | `9e1559ff74cf2dab` | `e02a27e5a1974c2a` |
|  | served, callback text masked | 3.9 | `ceb001fd2886dc9a` | `2b137846c4c2ad5e` |
| `corpus/qfitci` (largest change 7.3e-16) | saved, callback text masked | 3.8 | `6dc389b28a5e1ae2` | `371b897ec7037153` |
|  | saved, callback text masked | 3.9 | `1c8585c1dccf6cd2` | `2eff26ab52f68b14` |
|  | served, callback text masked | 3.8 | `6dc389b28a5e1ae2` | `371b897ec7037153` |
|  | served, callback text masked | 3.9 | `1c8585c1dccf6cd2` | `2eff26ab52f68b14` |
| `corpus/qfitci at level(90)` (largest change 6.6e-16) | saved, callback text masked | 3.8 | `30c2464cf1effbc7` | `5b4c3c06158bec8c` |
|  | saved, callback text masked | 3.9 | `0d02643138516b24` | `589ae5b817058f97` |
|  | served, callback text masked | 3.8 | `30c2464cf1effbc7` | `5b4c3c06158bec8c` |
|  | served, callback text masked | 3.9 | `0d02643138516b24` | `589ae5b817058f97` |
| `corpus/qfitci, stdr` (largest change 6.6e-16) | saved, callback text masked | 3.8 | `d4297973ebccd545` | `b8bcc0dfd2fed92c` |
|  | saved, callback text masked | 3.9 | `e083cf9993414bcf` | `8752880dec3a2015` |
|  | served, callback text masked | 3.8 | `d4297973ebccd545` | `b8bcc0dfd2fed92c` |
|  | served, callback text masked | 3.9 | `e083cf9993414bcf` | `8752880dec3a2015` |
| `corpus/vvvthin and none` (largest change 7.2e-16) | saved, callback text masked | 3.8 | `56fe96ef87e60024` | `e58a0a3a43d9e9ef` |
|  | saved, callback text masked | 3.9 | `96e5eb967d55806a` | `48c50b3a1bc533ab` |
|  | served, callback text masked | 3.8 | `79954c02d93056b8` | `0dd992c1cdc950ea` |
|  | served, callback text masked | 3.9 | `67f041b52a27c90c` | `8ac1e1c4bb358ad5` |
| `move/arch4 weights: fpfit [aw=price], slider` (largest change 6.1e-15) | saved, callback text masked | 3.8 | `189456af9d1b931c` | `c8350d5c1113e97a` |
|  | saved, callback text masked | 3.9 | `4b13da940d8fd050` | `e63fdccf79c20557` |
|  | served after, callback text masked | 3.8 | `37c0a07d89fb2d5e` | `f6a933e6ec9799b8` |
|  | served after, callback text masked | 3.9 | `4d55e2a3022d2371` | `ec9abaab62f27c36` |
|  | served, callback text masked | 3.8 | `e058fe0cea36dd59` | `c5d85c84ec244212` |
|  | served, callback text masked | 3.9 | `1322eef6d48ea815` | `b9641688ce6b5bf9` |
| `move/arch4 weights: lfitci [fw=rep], range` (largest change 8.2e-16) | saved, callback text masked | 3.8 | `3a38cd75dfd2d6c7` | `462c8f851d1aa240` |
|  | saved, callback text masked | 3.9 | `16af60b47f4721c7` | `c5f4a4f4462a1c79` |
|  | served after, callback text masked | 3.8 | `ac539500e216fb79` | `121d1c22ca741cbf` |
|  | served after, callback text masked | 3.9 | `3e8e687247782437` | `2c2da415b3b0e060` |
|  | served, callback text masked | 3.8 | `ef1f71137ecacc60` | `d29234ce7bbb0729` |
|  | served, callback text masked | 3.9 | `d986a02cb084ab93` | `07b4e3355dd7aa10` |
| `move/arch4 weights: qfitci [aw=price], range` (largest change 7.6e-16) | saved, callback text masked | 3.8 | `97095b6414f9c55f` | `ba8204ca42193197` |
|  | saved, callback text masked | 3.9 | `dafff674a3b1b8cb` | `13daeea7781db3b0` |
|  | served after, callback text masked | 3.8 | `d8b404e9e77e4f6f` | `1d76f6cbce4c347b` |
|  | served after, callback text masked | 3.9 | `6fef75731409c7a8` | `30c889cdcaa37ed8` |
|  | served, callback text masked | 3.8 | `b69f41a455e157e0` | `3f699750253e7b81` |
|  | served, callback text masked | 3.9 | `ae21e0083716ad63` | `d77caaa54ae29878` |
| `move/fpfit [aw=weight] (plot grid rule), slider` (largest change 2.1e-15) | saved, callback text masked | 3.8 | `f708ad3cf2d2baa1` | `fd097471b07a1798` |
|  | saved, callback text masked | 3.9 | `b3d33ea3c746ae98` | `1b07627736fa9ad6` |
|  | served after, callback text masked | 3.8 | `3104337b43b06d22` | `35b4aeea246479bb` |
|  | served after, callback text masked | 3.9 | `cd54c6af06f01e72` | `d776f6e11a1ce84a` |
|  | served, callback text masked | 3.8 | `4209ad49d9658c41` | `c76f6b37a94bb49c` |
|  | served, callback text masked | 3.9 | `9884d144cc0cbe0b` | `e18cef9e7e822a04` |
| `move/fpfit emptied, slider to 10000` (largest change 8.6e-16) | saved, callback text masked | 3.8 | `778ed09a959745fb` | `3ceb5c83ffa4fac8` |
|  | saved, callback text masked | 3.9 | `ac1dfe2a81c756ad` | `f9e43a87fe663834` |
|  | served after, callback text masked | 3.8 | `5e0c2299589846ba` | `e47a97278d2f75dc` |
|  | served after, callback text masked | 3.9 | `5e0c2299589846ba` | `e47a97278d2f75dc` |
|  | served, callback text masked | 3.8 | `7720e6a4cae7139a` | `ce09b424b5f0a590` |
|  | served, callback text masked | 3.9 | `af74c5b18d069fe0` | `1c14fad1a481d3ec` |
| `move/fpfit emptied, slider to 11385` (largest change 8.6e-16) | saved, callback text masked | 3.8 | `778ed09a959745fb` | `3ceb5c83ffa4fac8` |
|  | saved, callback text masked | 3.9 | `ac1dfe2a81c756ad` | `f9e43a87fe663834` |
|  | served, callback text masked | 3.8 | `7720e6a4cae7139a` | `ce09b424b5f0a590` |
|  | served, callback text masked | 3.9 | `af74c5b18d069fe0` | `1c14fad1a481d3ec` |
| `move/fpfit with its own if emptied, slider to 10000` (largest change 5.2e-16) | saved, callback text masked | 3.8 | `f7c44ae26c6de5de` | `ac8f1efb9cf564fe` |
|  | saved, callback text masked | 3.9 | `7d872a55e37a53e2` | `209a24efa49c38a6` |
|  | served, callback text masked | 3.8 | `ae9eb0e6b4cae9a9` | `7c88bc871895e5c7` |
|  | served, callback text masked | 3.9 | `97a6ac7030112132` | `e2483bf8fc72fd4c` |
| `move/fpfit, dropdown` (largest change 8.6e-16) | saved, callback text masked | 3.8 | `741613df5c0bc45e` | `51917632f25e304c` |
|  | saved, callback text masked | 3.9 | `5bc5b82e1543ce46` | `7de9054b5362aaff` |
|  | served after, callback text masked | 3.8 | `1aed9156c230ee5f` | `a2c5529535006321` |
|  | served after, callback text masked | 3.9 | `18fbd7121ef1ca46` | `ddb6f6d91e4b119e` |
|  | served, callback text masked | 3.8 | `db9dd67314565f34` | `66098878bae36202` |
|  | served, callback text masked | 3.9 | `6cde9d67d5a0bc3e` | `3e9f6a11db1e27a3` |
| `move/fpfit, dropdown to Foreign` (largest change 8.6e-16) | saved, callback text masked | 3.8 | `27c1f41a8666c8b0` | `fd56babc979103b4` |
|  | saved, callback text masked | 3.9 | `9ba4b4b12ce1eabb` | `ebc2bd21724f85fc` |
|  | served after, callback text masked | 3.8 | `5aa6ef12ecc249bf` | `325f911f36975e2e` |
|  | served after, callback text masked | 3.9 | `31de5d43853a54bc` | `732f0c2a6c5be249` |
|  | served, callback text masked | 3.8 | `01d216919a471533` | `33d9cbfbcda98c2b` |
|  | served, callback text masked | 3.9 | `4f2fb36c6467f302` | `257f0eefaac12b1a` |
| `move/fpfit, range to 4500-11385` (largest change 8.6e-16) | saved, callback text masked | 3.8 | `4da4a33ca4d0836a` | `6031cf2e0abb11ce` |
|  | saved, callback text masked | 3.9 | `1a97fcf09741a8d1` | `02bb271319e671de` |
|  | served after, callback text masked | 3.8 | `6a97a8972911b731` | `0002efc0a42d8178` |
|  | served after, callback text masked | 3.9 | `bc9b7007ca33d117` | `cffcb7bdffa643ee` |
|  | served, callback text masked | 3.8 | `94060825ecab6a11` | `5d73caf2713ae0d7` |
|  | served, callback text masked | 3.9 | `d3a0a4061b7571e2` | `2553f4244a0f3aa7` |
| `move/fpfit, slider to 4500` (largest change 8.6e-16) | saved, callback text masked | 3.8 | `778ed09a959745fb` | `3ceb5c83ffa4fac8` |
|  | saved, callback text masked | 3.9 | `ac1dfe2a81c756ad` | `f9e43a87fe663834` |
|  | served after, callback text masked | 3.8 | `963296c3bb4362f3` | `82542fe59fb8d3f8` |
|  | served after, callback text masked | 3.9 | `b55b01dc6b37d0c7` | `c085c887a55fdb47` |
|  | served, callback text masked | 3.8 | `7720e6a4cae7139a` | `ce09b424b5f0a590` |
|  | served, callback text masked | 3.9 | `af74c5b18d069fe0` | `1c14fad1a481d3ec` |
| `move/fpfitci [fw=rep], dropdown` (largest change 6.3e-16) | saved, callback text masked | 3.8 | `2dc81cd23c35291e` | `316c0d855e14d11d` |
|  | saved, callback text masked | 3.9 | `53e362735b4a29e9` | `fe1b6093d6787cec` |
|  | served after, callback text masked | 3.8 | `0a20fe33c84b478f` | `c127cce578c3028b` |
|  | served after, callback text masked | 3.9 | `572596601fab1aa8` | `4130def8d60c59e3` |
|  | served, callback text masked | 3.8 | `92305f366dfe663c` | `e8713035d0875392` |
|  | served, callback text masked | 3.9 | `dc59e1ba998b16c4` | `65eee5edbbf9da7a` |
| `move/fpfitci level(90), range` (largest change 1.0e-15) | saved, callback text masked | 3.8 | `6a77c1a22a1f663f` | `dcd6c336d513d9e5` |
|  | saved, callback text masked | 3.9 | `bed51801235063e1` | `1ca504df1b2b8df7` |
|  | served after, callback text masked | 3.8 | `3bb8cd9f136424b0` | `38b6bd04fb87a8c6` |
|  | served after, callback text masked | 3.9 | `d9352d218ef0ba37` | `7b201bac24432c8c` |
|  | served, callback text masked | 3.8 | `ef9ad1be17930925` | `3d863b34c3100615` |
|  | served, callback text masked | 3.9 | `9e1906297bd62a64` | `d5af16cc5bab2643` |
| `move/fpfitci, dropdown to Foreign` (largest change 9.2e-16) | saved, callback text masked | 3.8 | `0601b6fe16ab77c5` | `1d095e2c728a673e` |
|  | saved, callback text masked | 3.9 | `b2be3aa75febc635` | `a1b7d4f83f795ed0` |
|  | served after, callback text masked | 3.8 | `62a0b291e595ed33` | `59e981f444bfcb40` |
|  | served after, callback text masked | 3.9 | `be370e4a480331af` | `5a0ce211899d3b80` |
|  | served, callback text masked | 3.8 | `441be81fdafe9169` | `b38f921cd571cd33` |
|  | served, callback text masked | 3.9 | `e5299aab8628f2f3` | `12dd240de872fbd0` |
| `move/fpfitci, range to 4500-11385` (largest change 9.2e-16) | saved, callback text masked | 3.8 | `ead2c5af51c1aaa1` | `470cb07847b26bc8` |
|  | saved, callback text masked | 3.9 | `b983c1c71580936d` | `6c8c39800819d62d` |
|  | served after, callback text masked | 3.8 | `8fd71a89192b3f6c` | `14e0569c8d103463` |
|  | served after, callback text masked | 3.9 | `40881ebff4caeefb` | `0e7c9ff2d2dd57d4` |
|  | served, callback text masked | 3.8 | `97d674b79e3c0397` | `48d7e73b81d8969b` |
|  | served, callback text masked | 3.9 | `5c27ac56f5d605d0` | `1657ec5dfbc7b488` |
| `move/fpfitci, slider to 4500` (largest change 9.2e-16) | saved, callback text masked | 3.8 | `5a5663a95069b87a` | `ecf7992691eacb45` |
|  | saved, callback text masked | 3.9 | `d26b066fb6791469` | `a2990b964ddd9ae9` |
|  | served after, callback text masked | 3.8 | `24a4bf065a070b21` | `eee40c62a779d437` |
|  | served after, callback text masked | 3.9 | `30b95296d93588a6` | `f8f7115018057e05` |
|  | served, callback text masked | 3.8 | `41e87d2ebaf6b7a5` | `6d96212175718a0f` |
|  | served, callback text masked | 3.9 | `bc0ab415c9d4aaf6` | `82e41cd2f378fc0d` |
| `move/lfitci [fw=rep], dropdown` (largest change 1.0e-15) | saved, callback text masked | 3.8 | `c42c1ffc177219a6` | `8f92567baa20b719` |
|  | saved, callback text masked | 3.9 | `a81d2c2765230eb0` | `e9c963d92a66a185` |
|  | served after, callback text masked | 3.8 | `568619c79f41b45b` | `cd539e7614d808b5` |
|  | served after, callback text masked | 3.9 | `1b13fc99ebd504f2` | `70f24eb11c9d1859` |
|  | served, callback text masked | 3.8 | `f70b57a4d40ea8e0` | `3e8a4af498263522` |
|  | served, callback text masked | 3.9 | `cce98ac5ffabbe40` | `9450b0bbd1d39277` |
| `move/lfitci stdf, slider` (largest change 9.7e-16) | saved, callback text masked | 3.8 | `ddde1a4f738bda43` | `23cbcb11167cb144` |
|  | saved, callback text masked | 3.9 | `c58f59a772c55f17` | `c778b00bb9d8881a` |
|  | served after, callback text masked | 3.8 | `72e9bf63ad2d609e` | `3fb357a627048ec1` |
|  | served after, callback text masked | 3.9 | `6ad46fb3b59173f3` | `eda4410ae5bac987` |
|  | served, callback text masked | 3.8 | `df970b0b0348ddf8` | `7c788021a098f533` |
|  | served, callback text masked | 3.9 | `80d896ca4537b458` | `468c760bb0d8737b` |
| `move/lfitci, dropdown` (largest change 7.2e-16) | saved, callback text masked | 3.8 | `9c4816a68e496282` | `27af45db362ce93c` |
|  | saved, callback text masked | 3.9 | `d8770ad943a05abe` | `b3d33cd0fc91e1af` |
|  | served after, callback text masked | 3.8 | `a621a1e7e38c4cf6` | `65c1da9287dd1758` |
|  | served after, callback text masked | 3.9 | `d3e34bbe183063e1` | `7ede3ae49bc03e87` |
|  | served, callback text masked | 3.8 | `8d533e0dc6fa7781` | `108dc394c4501e92` |
|  | served, callback text masked | 3.9 | `be7192cb5edbc624` | `2a74c431058a9dc9` |
| `move/lfitci, dropdown to Foreign` (largest change 7.2e-16) | saved, callback text masked | 3.8 | `44c73d3d243e601c` | `b2e9f8c500eadf90` |
|  | saved, callback text masked | 3.9 | `79de5da73e192032` | `e4e4fcf50aae7569` |
|  | served after, callback text masked | 3.8 | `9734ffc3db96ff05` | `1e5d581130564d83` |
|  | served after, callback text masked | 3.9 | `9372402c6cfe2c07` | `66e53fc50f53f32a` |
|  | served, callback text masked | 3.8 | `20f9f4affb20eb2b` | `53737eac8dff7666` |
|  | served, callback text masked | 3.9 | `a10405531157b631` | `c10193c4981859be` |
| `move/lfitci, range to 4500-11385` (largest change 7.9e-16) | saved, callback text masked | 3.8 | `1a3a5f3de3b351d0` | `91f76605c2a1c8a7` |
|  | saved, callback text masked | 3.9 | `cde12ff9ba8a5f5b` | `827f496adf08a042` |
|  | served after, callback text masked | 3.8 | `b74b6f5cbe707740` | `42c94646840a4631` |
|  | served after, callback text masked | 3.9 | `4cf466227561be4f` | `6b8549b5ca9ee918` |
|  | served, callback text masked | 3.8 | `05f3bb30d9b6ec44` | `e48b489a0dfc462a` |
|  | served, callback text masked | 3.9 | `474117aed797e5bc` | `abd472ea49c25c2c` |
| `move/lfitci, slider to 4500` (largest change 7.9e-16) | saved, callback text masked | 3.8 | `8ebdfeb84440e64a` | `e772e28320b1a3a9` |
|  | saved, callback text masked | 3.9 | `f8eab776ae898afe` | `6f8b164b8fa26fc7` |
|  | served after, callback text masked | 3.8 | `501f468566944d71` | `3db20f01c9de112a` |
|  | served after, callback text masked | 3.9 | `725e0272629a3b60` | `31a25827479c65aa` |
|  | served, callback text masked | 3.8 | `795195f70524b98e` | `fa61046499fcb37e` |
|  | served, callback text masked | 3.9 | `5bb5f00ff885f0d7` | `39bee519d3d8b752` |
| `move/qfit emptied, slider to 10000` (largest change 2.4e-16) | saved, callback text masked | 3.8 | `6c09f8f44aef9736` | `ef55f89fe93a234a` |
|  | saved, callback text masked | 3.9 | `1f83938f3286357c` | `7adc78e9656ea520` |
|  | served after, callback text masked | 3.8 | `bec5b12e3470d10f` | `794388e9b4a57d7c` |
|  | served after, callback text masked | 3.9 | `ab6c23d19bb34ab6` | `e31b3df3807d9213` |
|  | served, callback text masked | 3.8 | `414e8b1167cc2f53` | `a2b6155d44814dba` |
|  | served, callback text masked | 3.9 | `6abc9a04482181ac` | `632d1f7e6462602b` |
| `move/qfit emptied, slider to 11385` (largest change 2.4e-16) | saved, callback text masked | 3.8 | `6c09f8f44aef9736` | `ef55f89fe93a234a` |
|  | saved, callback text masked | 3.9 | `1f83938f3286357c` | `7adc78e9656ea520` |
|  | served, callback text masked | 3.8 | `414e8b1167cc2f53` | `a2b6155d44814dba` |
|  | served, callback text masked | 3.9 | `6abc9a04482181ac` | `632d1f7e6462602b` |
| `move/qfit with its own if emptied, slider to 10000` (largest change 4.2e-16) | saved, callback text masked | 3.8 | `85db884d24d615cc` | `850308fa186a6b01` |
|  | saved, callback text masked | 3.9 | `852aa9af4860da2e` | `458c87049f914355` |
|  | served, callback text masked | 3.8 | `17be86f68717b7bb` | `709dc9a746b51553` |
|  | served, callback text masked | 3.9 | `e48c7cb503dd04ad` | `4a09e7938dc05bcf` |
| `move/qfit with range(1500 5500) n(7), dropdown` (largest change 5.3e-14) | saved, callback text masked | 3.8 | `72d6d81b50986d77` | `c0332fce578fcef1` |
|  | saved, callback text masked | 3.9 | `ceb076959bc426ad` | `34c4f203a08673b5` |
|  | served after, callback text masked | 3.8 | `190efe582e0d7fe8` | `f4266e719fcb8a94` |
|  | served after, callback text masked | 3.9 | `642d85586afc0161` | `f192b5b221977ca4` |
|  | served, callback text masked | 3.8 | `6f149958f6dfa9b6` | `fba812f8e2c477dd` |
|  | served, callback text masked | 3.9 | `09b7d5a4912ac582` | `37867f4ed96d7432` |
| `move/qfit, dropdown to Foreign` (largest change 3.6e-16) | saved, callback text masked | 3.8 | `0fed6f320126752d` | `6f1a83dc7d5738df` |
|  | saved, callback text masked | 3.9 | `8840d28e742d0219` | `661b383d09ad330f` |
|  | served after, callback text masked | 3.8 | `20b6df1cfe4c0576` | `830fc5e6f26e14e8` |
|  | served after, callback text masked | 3.9 | `36815935d1608285` | `1dbc48d587d287e9` |
|  | served, callback text masked | 3.8 | `26dc03c277dfbbe1` | `1d12a3e266c6dc29` |
|  | served, callback text masked | 3.9 | `d695efe7cd1a8d64` | `7c59b51ec097c18b` |
| `move/qfit, range` (largest change 3.6e-16) | saved, callback text masked | 3.8 | `0d231a43fc5a752b` | `cec512285aac89df` |
|  | saved, callback text masked | 3.9 | `0e1275defe0e3a2a` | `1401067a47da1542` |
|  | served after, callback text masked | 3.8 | `6dd65fafd5eacf3e` | `6420d4d25d12db76` |
|  | served after, callback text masked | 3.9 | `b6b2a806f1b94c4f` | `b5de80419f5d3604` |
|  | served, callback text masked | 3.8 | `935d66f108a2174a` | `0fefecd43e210e4a` |
|  | served, callback text masked | 3.9 | `8a123286fedc660c` | `e89cc370ec84bd05` |
| `move/qfit, range to 4500-11385` (largest change 3.6e-16) | saved, callback text masked | 3.8 | `9fe7b9e327473de9` | `ce3bc19c46a045a3` |
|  | saved, callback text masked | 3.9 | `79bef1752ca92e52` | `417c6f89a2b60e84` |
|  | served after, callback text masked | 3.8 | `010cdf183a5efc43` | `c64cf71459271dd6` |
|  | served after, callback text masked | 3.9 | `212dc3254595897f` | `7d98a5db93e6bc7d` |
|  | served, callback text masked | 3.8 | `7c6978fc03f005a3` | `1bd4ac77cd5ebb04` |
|  | served, callback text masked | 3.9 | `7ee70594d50e104e` | `95c0370e9d5d940c` |
| `move/qfit, slider to 4500` (largest change 3.6e-16) | saved, callback text masked | 3.8 | `6c09f8f44aef9736` | `ef55f89fe93a234a` |
|  | saved, callback text masked | 3.9 | `1f83938f3286357c` | `7adc78e9656ea520` |
|  | served after, callback text masked | 3.8 | `483bf269838aafe2` | `da3180c32fdf45ec` |
|  | served after, callback text masked | 3.9 | `54cc9f4b902e0539` | `e452dd3b5e860a08` |
|  | served, callback text masked | 3.8 | `414e8b1167cc2f53` | `a2b6155d44814dba` |
|  | served, callback text masked | 3.9 | `6abc9a04482181ac` | `632d1f7e6462602b` |
| `move/qfitci level(90), range` (largest change 8.8e-16) | saved, callback text masked | 3.8 | `2e66bb61c9ab2083` | `154fc761745704b6` |
|  | saved, callback text masked | 3.9 | `729a20a5e1a56dd5` | `07c08b5a5807e118` |
|  | served after, callback text masked | 3.8 | `55e9d6bcfe30b3c8` | `3271e32b71608754` |
|  | served after, callback text masked | 3.9 | `95603f139960a698` | `71edfdb98c4c50ac` |
|  | served, callback text masked | 3.8 | `7447370345708c19` | `5921a5949002c70d` |
|  | served, callback text masked | 3.9 | `76f9dc23746676d0` | `98311d2a2aa1a146` |
| `move/qfitci, dropdown to Foreign` (largest change 7.3e-16) | saved, callback text masked | 3.8 | `29c83671cad40eb7` | `4eace1d8d69b190b` |
|  | saved, callback text masked | 3.9 | `c6aa2c072ddf61b0` | `71baf7af47e6d94d` |
|  | served after, callback text masked | 3.8 | `47752e2e5201b579` | `1015cab350c26642` |
|  | served after, callback text masked | 3.9 | `2ecdd8dac75d3cd3` | `4a993f0c22346750` |
|  | served, callback text masked | 3.8 | `09322da6505338a5` | `8b8c640d1c363728` |
|  | served, callback text masked | 3.9 | `df3a88d7376c393c` | `9bfcaf3ef81968f1` |
| `move/qfitci, range to 4500-11385` (largest change 9.8e-16) | saved, callback text masked | 3.8 | `8183009d907fc43a` | `5b28d81ce7d2bed8` |
|  | saved, callback text masked | 3.9 | `a695229e8e8aa8d4` | `3c93c2b7cc587b07` |
|  | served after, callback text masked | 3.8 | `2f737cfe9b693db7` | `ec314a44c846cc59` |
|  | served after, callback text masked | 3.9 | `1220320cb0997ced` | `6ce1b2f8e4ff1e18` |
|  | served, callback text masked | 3.8 | `48f32e61e58d0751` | `bd1b4620faf0990a` |
|  | served, callback text masked | 3.9 | `83616122656856a8` | `68fd82521164f3af` |
| `move/qfitci, slider to 4500` (largest change 9.8e-16) | saved, callback text masked | 3.8 | `abbf7d5e8bafd117` | `738d5e13d32cd6da` |
|  | saved, callback text masked | 3.9 | `303df73126642e69` | `cabc71ae8111224a` |
|  | served after, callback text masked | 3.8 | `7317f1c8a027a736` | `4a9b1744a49be81a` |
|  | served after, callback text masked | 3.9 | `675c6596f926440b` | `744ee90c9447d91f` |
|  | served, callback text masked | 3.8 | `886c0b0b59c03e6f` | `dcf3cc51770fa8d9` |
|  | served, callback text masked | 3.9 | `6f764be694ffad4f` | `0246f21bbcc7d225` |

The model baselines of both Bokeh versions were re-taken after this check.

## 7. 01dec2026: lpoly, the KPI statistic, rarea's stairs, the key levels layout and the dot positions are the page's (ARCH-4 option B, batch 1)

- **Not a bug fix.**  Option B (maintainer, 01dec2026), BR-B2's bound and its exception stated before the work: "the weighted degree-3 lpolyci (`[aw=price]`, agreement to about 7 significant digits) may change beyond that bound; each is shown as an image pair before its baseline row is written".
- **Change:** `dash_render.py`: `GlyphMapper._compute_lpoly_fit`, `_lpoly_se`, `DashRenderer._kpi_statistic`, `_dash_rarea_stairs`, `_dash_key_levels_layout` and `GlyphMapper._dot_positions` call the page's `dash_lpoly_fit`, `dash_lpoly_se`, `dash_kpi_value`, `dash_rarea_stairs`, `dash_key_levels_layout` and `dash_dot_positions`; `_lpoly_kernel_weights`, `_lpoly_local_wls`, `_LPOLY_DF_TOL` and `_dash_rarea_chain_at` are deleted (no caller left).  The page's script: the KPI statistic moves out of `dash_apply_kpis` into `dash_kpi_value` (the same code); `dash_dot_positions` also returns the ndots it used (the build's note reads it).  The help's lpoly round-off sentence says "at most 2e-14" where it said 1e-14 (the page's local fit: 1.04e-14 on the measured cases).
- **What changes in a number:** old against new on the record's real calls: the KPI statistic, the dot positions and the key levels layout identical (the layout's labels kept in tick order); lpoly's fit within 2.2e-9 (the named entry), its band's standard error equal where it is a number and rounding noise against rounding noise where the band pinches (largest |se| 7.7e-15 and 4.1e-6).

### Records that changed

| Check | Result |
|---|---|
| Drawn models and after a move, 1,002 entries, Bokeh 3.9 and 3.8, callback text masked | 989 identical; the same 13 differ under both, all lpoly and lpolyci entries: their first draws (saved and served), and 4 saved and 2 served after-move states |
| The largest change in any drawn number of those 13 (canonical form, callback text masked, every model paired by type and shape) | 1.7e-7 in the two weighted degree-3 gaussian lpolyci entries (BR-B2's named exception); every other entry at most 1.4e-11 (a range end against itself), data at most 1.5e-14 |
| Image pairs of the named exception (old and new page through headless Chrome, 1000 x 700) | `move/arch4 weights: lpolyci gaussian degree(3) [aw=price], dropdown` and `corpus/lpolyci, kernel(gaussian) degree(3) aweight`: 0 pixels differ (`.archplan/pairs/`) |
| The page's functions on their recorded inputs | `dash_dot_positions`: its held inputs kept, results re-taken (a third value, the ndots used); `dash_kpi_value` added (7 vectors); every other record unchanged |

| Entry | Part | Bokeh | Old digest | New digest |
|---|---|---|---|---|
| `corpus/lpoly degree(5) (WP-31 C10b)` (largest change 1.4e-11) | saved, callback text masked | 3.8 | `586a4c100d06bbaf` | `6711791b3487abed` |
|  | saved, callback text masked | 3.9 | `0c10af6baf7cc8c2` | `6711791b3487abed` |
|  | served, callback text masked | 3.8 | `586a4c100d06bbaf` | `6711791b3487abed` |
|  | served, callback text masked | 3.9 | `0c10af6baf7cc8c2` | `6711791b3487abed` |
| `corpus/lpoly kernel(gaussian) degree(1) (WP-31 C3)` (largest change 1.2e-12) | saved, callback text masked | 3.8 | `e69561f62264a5a3` | `a647acd4cfee129b` |
|  | saved, callback text masked | 3.9 | `894223f05422c43b` | `9c3759a9e1df5cbb` |
|  | served, callback text masked | 3.8 | `e69561f62264a5a3` | `a647acd4cfee129b` |
|  | served, callback text masked | 3.9 | `894223f05422c43b` | `9c3759a9e1df5cbb` |
| `corpus/lpoly, bwidth and degree` (largest change 1.2e-15) | saved, callback text masked | 3.8 | `8da8e6da10489e23` | `e9148ba731b436a7` |
|  | saved, callback text masked | 3.9 | `8b0f8ba64e1b2036` | `e9148ba731b436a7` |
|  | served, callback text masked | 3.8 | `8da8e6da10489e23` | `e9148ba731b436a7` |
|  | served, callback text masked | 3.9 | `8b0f8ba64e1b2036` | `e9148ba731b436a7` |
| `corpus/lpoly, kernel(biweight) degree(2)` (largest change 1.5e-14) | saved, callback text masked | 3.8 | `330d4e5d4137f097` | `5f2ac3a6af9f75e2` |
|  | saved, callback text masked | 3.9 | `ae66eadb2f68431a` | `e8f1ea884ea1f423` |
|  | served, callback text masked | 3.8 | `330d4e5d4137f097` | `5f2ac3a6af9f75e2` |
|  | served, callback text masked | 3.9 | `ae66eadb2f68431a` | `e8f1ea884ea1f423` |
| `corpus/lpolyci, kernel(gaussian) degree(3) aweight` (largest change 1.7e-07) | saved, callback text masked | 3.8 | `e401ff594afb503d` | `0c9723e18ed5f5ac` |
|  | saved, callback text masked | 3.9 | `cd8b362447376d64` | `3c20ff7b0820af4f` |
|  | served, callback text masked | 3.8 | `e401ff594afb503d` | `0c9723e18ed5f5ac` |
|  | served, callback text masked | 3.9 | `cd8b362447376d64` | `3c20ff7b0820af4f` |
| `corpus/selected rows: lpoly under an if` (largest change 1.5e-16) | saved, callback text masked | 3.8 | `fd36d4a9047afe03` | `6d828f0cfe0024fb` |
|  | saved, callback text masked | 3.9 | `06185baa06975188` | `6d828f0cfe0024fb` |
|  | served, callback text masked | 3.8 | `fd36d4a9047afe03` | `6d828f0cfe0024fb` |
|  | served, callback text masked | 3.9 | `06185baa06975188` | `6d828f0cfe0024fb` |
| `date/an lpoly over a date, bwidth() in days` (largest change 1.7e-16) | saved, callback text masked | 3.8 | `e8e4ea0096509b59` | `f2487fb082c10f6c` |
|  | saved, callback text masked | 3.9 | `4f28204fb6ff4864` | `f2487fb082c10f6c` |
|  | served, callback text masked | 3.8 | `1761e533b5c572dc` | `cd3593295ff05666` |
|  | served, callback text masked | 3.9 | `57ab89dc6ad637fd` | `cd3593295ff05666` |
| `move/arch4 weights: lpolyci gaussian degree(3) [aw=price], dropdown` (largest change 1.7e-07) | saved after, callback text masked | 3.8 | `8ae8e4e1be3892a4` | `6f21b5921a2405b5` |
|  | saved after, callback text masked | 3.9 | `2ec4bff21530fa1e` | `a19d18de23ae5ea3` |
|  | saved, callback text masked | 3.8 | `7f28a5bace13924e` | `498a6d7584586353` |
|  | saved, callback text masked | 3.9 | `eb3f02baaf5d88c5` | `8c67fe96ab46e54c` |
|  | served, callback text masked | 3.8 | `6275000da241b828` | `a5bedeb37c9bf340` |
|  | served, callback text masked | 3.9 | `878f52bac4bfdf50` | `38cf077da03c1a25` |
| `move/lpoly biweight degree 2, dropdown` (largest change 1.5e-14) | saved after, callback text masked | 3.8 | `17d440230160caf7` | `4109bd067bcbeca0` |
|  | saved after, callback text masked | 3.9 | `7a436319eaae886a` | `1aca3acde202a857` |
|  | saved, callback text masked | 3.8 | `acef866b99848b92` | `604f9e9e99391932` |
|  | saved, callback text masked | 3.9 | `d880a14d7690995e` | `c7929ac826092647` |
|  | served, callback text masked | 3.8 | `f9f6f210585f8d6a` | `26722d92b198df89` |
|  | served, callback text masked | 3.9 | `396d88ea43139e57` | `020505e41f0536f1` |
| `move/lpoly biweight degree(3) [aw=weight], slider` (largest change 8.4e-15) | saved after, callback text masked | 3.8 | `d863de55c51ae7f6` | `e4adb6683dc24a6f` |
|  | saved after, callback text masked | 3.9 | `17dd93e4952f5759` | `7d124c006a6b8bda` |
|  | saved, callback text masked | 3.8 | `2b42c3f957d51260` | `b79c88f78e3b7936` |
|  | saved, callback text masked | 3.9 | `996cfb799811d1a4` | `c0de56e51c422526` |
|  | served, callback text masked | 3.8 | `18247596f7e1f286` | `ca562a7641ace5cc` |
|  | served, callback text masked | 3.9 | `f1c1a14ab0cb8f03` | `6167c77a4bb4bd27` |
| `move/lpoly degree(1) bwidth(400) n(20), range` (largest change 1.2e-15) | saved, callback text masked | 3.8 | `013d957251b57e70` | `06efb7461fc6b0d0` |
|  | saved, callback text masked | 3.9 | `bc179592b5469737` | `06efb7461fc6b0d0` |
|  | served after, callback text masked | 3.8 | `b7d04fbcf432b8a2` | `d41dba102add4ff4` |
|  | served after, callback text masked | 3.9 | `c14c711b46d4d00f` | `d41dba102add4ff4` |
|  | served, callback text masked | 3.8 | `ee1145a9a25a57e6` | `0585d7b74873f44b` |
|  | served, callback text masked | 3.9 | `e664e77e7def6681` | `0585d7b74873f44b` |
| `move/lpolyci cosine [fw=rep], dropdown` (largest change 5.9e-16) | saved after, callback text masked | 3.8 | `12e864208b5f8866` | `e32bbb3acfe241f5` |
|  | saved after, callback text masked | 3.9 | `de9fbf9340861744` | `b699a8ea6221ad85` |
|  | saved, callback text masked | 3.8 | `a35b6d5596d5d807` | `8f7bd5940ab2446a` |
|  | saved, callback text masked | 3.9 | `0ac40145b8402376` | `a551860ff8695f41` |
|  | served, callback text masked | 3.8 | `930f6f2584fbb4fc` | `eaf741fbef495c85` |
|  | served, callback text masked | 3.9 | `3166f2d5f518d46c` | `25094512d69acb41` |
| `move/lpolyci degree(1) bwidth(400) pwidth(600) level(90), range` (largest change 7.4e-15) | saved, callback text masked | 3.8 | `010c98a6fec42e49` | `cac4601f56d4e8fb` |
|  | saved, callback text masked | 3.9 | `6aca84db9e855fa6` | `cac4601f56d4e8fb` |
|  | served after, callback text masked | 3.8 | `07f2d3caabe45bb1` | `359e42d5ccf80769` |
|  | served after, callback text masked | 3.9 | `b50fb82ede95e4fb` | `359e42d5ccf80769` |
|  | served, callback text masked | 3.8 | `a830069f19ee0619` | `c2360462c6be3e6c` |
|  | served, callback text masked | 3.9 | `c01e46cb6d7b1ca9` | `c2360462c6be3e6c` |

The model baselines of both Bokeh versions were re-taken after this check.

## 8. 01dec2026: the contour surface is the page's (ARCH-4 option B, batch 2)

- **Not a bug fix.**  The maintainer ruled on 01dec2026 that the contour surface's numbers may change beyond BR-B2's bound (the page's thin-plate solve differs from numpy's lstsq by up to 3.3e-8 of the scale in first draws and 2.9e-7 in the served state after a move; both rank-revealing, equally accurate), each changed entry listed here with image pairs.
- **Change:** `dash_render.py`: `_dash_contour_surface` calls the page's `dash_contour_surface`, and above `_DASH_CONTOUR_EXACT_MAX` distinct points the page's `dash_contour_values` on its seeded subsample and fallback grid (Python keeps the cap); `_dash_tps_kernel`, `_dash_tps_fit`, `_dash_tps_eval`, `_dash_shepard` and `_dash_contour_grid` are deleted (no caller left).  The page's script: the surface's grid values move into `dash_contour_values` (the same loops), which `dash_contour_surface` calls; its recorded results replay bit for bit.
- **Speed (for TR-B5):** the page's thin-plate solve is slower than numpy's: 0.07 s against 0.001 s at 100 points, 5.65 s against 0.10 s at 1,000 (the most the build fits exactly).  Shepard surfaces are faster in the page (1.64 s against 2.91 s at 1,000 points).

### Records that changed

| Check | Result |
|---|---|
| Drawn models and after a move, 1,002 entries, Bokeh 3.9 and 3.8, callback text masked | 981 identical; the same 21 contour and contourline entries differ under both: 20 in their first draws, 4 saved and 7 served after-move states |
| The largest change in any drawn number of those 21 (canonical form, callback text masked, models paired by type and shape) | 3.2e-7 in the served state after a move; 3.3e-8 in the first draws' contour renderers |
| Image pairs of the 21 entries' saved pages (old and new through headless Chrome, 1000 x 700) | 0 pixels differ in each (`.archplan/pairs/`) |
| The page's functions on their recorded inputs | identical; `dash_contour_values` added (4 vectors) |

| Entry | Part | Bokeh | Old digest | New digest |
|---|---|---|---|---|
| `corpus/LT-22 CL_cl: contourline colorlines level legend` (largest change 1.5e-10) | saved, callback text masked | 3.8 | `d6e81492e5925a1a` | `f1675cbfe136674a` |
|  | saved, callback text masked | 3.9 | `da35af65130713c9` | `f1675cbfe136674a` |
|  | served, callback text masked | 3.8 | `d6e81492e5925a1a` | `f1675cbfe136674a` |
|  | served, callback text masked | 3.9 | `da35af65130713c9` | `f1675cbfe136674a` |
| `corpus/TR-13a: contourline outlines` (largest change 1.5e-10) | saved, callback text masked | 3.8 | `710bd4fabe4d438b` | `82e81467c52937f1` |
|  | saved, callback text masked | 3.9 | `014bd9381062004b` | `82e81467c52937f1` |
|  | served, callback text masked | 3.8 | `710bd4fabe4d438b` | `82e81467c52937f1` |
|  | served, callback text masked | 3.9 | `014bd9381062004b` | `82e81467c52937f1` |
| `corpus/contour` (largest change 8.0e-10) | saved, callback text masked | 3.8 | `9d01e7aa2d5e7f8d` | `9bf200a834fd01f4` |
|  | saved, callback text masked | 3.9 | `697d44659f9bb7a1` | `9bf200a834fd01f4` |
|  | served, callback text masked | 3.8 | `9d01e7aa2d5e7f8d` | `9bf200a834fd01f4` |
|  | served, callback text masked | 3.9 | `697d44659f9bb7a1` | `9bf200a834fd01f4` |
| `corpus/contour alpattern(dash)` (largest change 8.0e-10) | saved, callback text masked | 3.8 | `5949cdd1dec71799` | `eb868f390e208a16` |
|  | saved, callback text masked | 3.9 | `0ae4baa222ff4a65` | `eb868f390e208a16` |
|  | served, callback text masked | 3.8 | `5949cdd1dec71799` | `eb868f390e208a16` |
|  | served, callback text masked | 3.9 | `0ae4baa222ff4a65` | `eb868f390e208a16` |
| `corpus/contour by() shared cuts` (largest change 3.3e-08) | saved, callback text masked | 3.8 | `065eeba644d7baa5` | `7a6c0b20d435964b` |
|  | saved, callback text masked | 3.9 | `2119c53538090c09` | `7a6c0b20d435964b` |
|  | served, callback text masked | 3.8 | `065eeba644d7baa5` | `7a6c0b20d435964b` |
|  | served, callback text masked | 3.9 | `2119c53538090c09` | `7a6c0b20d435964b` |
| `corpus/contour ccuts` (largest change 8.0e-10) | saved, callback text masked | 3.8 | `2de04bc7970aa423` | `e16291284e4563d0` |
|  | saved, callback text masked | 3.9 | `5f7eab26fe4918b3` | `e16291284e4563d0` |
|  | served, callback text masked | 3.8 | `2de04bc7970aa423` | `e16291284e4563d0` |
|  | served, callback text masked | 3.9 | `5f7eab26fe4918b3` | `e16291284e4563d0` |
| `corpus/contour crule(linear)` (largest change 8.0e-10) | saved, callback text masked | 3.8 | `26a4276fe3132d2d` | `d843d89628384a59` |
|  | saved, callback text masked | 3.9 | `5e6e67290399e3fb` | `d843d89628384a59` |
|  | served, callback text masked | 3.8 | `26a4276fe3132d2d` | `d843d89628384a59` |
|  | served, callback text masked | 3.9 | `5e6e67290399e3fb` | `d843d89628384a59` |
| `corpus/contour horizontal` (largest change 8.0e-10) | saved, callback text masked | 3.8 | `99053817420c12d7` | `1e0d785b1b56e3ca` |
|  | saved, callback text masked | 3.9 | `18878f9bafd02ecc` | `1e0d785b1b56e3ca` |
|  | served, callback text masked | 3.8 | `99053817420c12d7` | `1e0d785b1b56e3ca` |
|  | served, callback text masked | 3.9 | `18878f9bafd02ecc` | `1e0d785b1b56e3ca` |
| `corpus/contour key stata ticks` (largest change 8.0e-10) | saved, callback text masked | 3.8 | `e01411dc179a9f57` | `d28f1d8b68814a9d` |
|  | saved, callback text masked | 3.9 | `90ea987e8c2b0629` | `d28f1d8b68814a9d` |
|  | served, callback text masked | 3.8 | `e01411dc179a9f57` | `d28f1d8b68814a9d` |
|  | served, callback text masked | 3.9 | `90ea987e8c2b0629` | `d28f1d8b68814a9d` |
| `corpus/contour outlines` (largest change 8.0e-10) | saved, callback text masked | 3.8 | `62ae5bb8c1932686` | `c6a880309c74328c` |
|  | saved, callback text masked | 3.9 | `8dda916da6253243` | `c6a880309c74328c` |
|  | served, callback text masked | 3.8 | `62ae5bb8c1932686` | `c6a880309c74328c` |
|  | served, callback text masked | 3.9 | `8dda916da6253243` | `c6a880309c74328c` |
| `corpus/contour sort` (largest change 8.0e-10) | saved, callback text masked | 3.8 | `5949cdd1dec71799` | `eb868f390e208a16` |
|  | saved, callback text masked | 3.9 | `0ae4baa222ff4a65` | `eb868f390e208a16` |
|  | served, callback text masked | 3.8 | `5949cdd1dec71799` | `eb868f390e208a16` |
|  | served, callback text masked | 3.9 | `0ae4baa222ff4a65` | `eb868f390e208a16` |
| `corpus/contour zvarlabel (WP-47 basic:PT-11)` (largest change 8.0e-10) | saved, callback text masked | 3.8 | `e7da97e5811f8040` | `97835ff51223cc87` |
|  | saved, callback text masked | 3.9 | `246b16deac47ecb6` | `97835ff51223cc87` |
|  | served, callback text masked | 3.8 | `e7da97e5811f8040` | `97835ff51223cc87` |
|  | served, callback text masked | 3.9 | `246b16deac47ecb6` | `97835ff51223cc87` |
| `corpus/contourline` (largest change 1.5e-10) | saved, callback text masked | 3.8 | `710bd4fabe4d438b` | `82e81467c52937f1` |
|  | saved, callback text masked | 3.9 | `014bd9381062004b` | `82e81467c52937f1` |
|  | served, callback text masked | 3.8 | `710bd4fabe4d438b` | `82e81467c52937f1` |
|  | served, callback text masked | 3.9 | `014bd9381062004b` | `82e81467c52937f1` |
| `corpus/contourline colorlines` (largest change 1.5e-10) | saved, callback text masked | 3.8 | `f793720a16282fe6` | `dea8e8cb6f05e88d` |
|  | saved, callback text masked | 3.9 | `fa41d7c54bed7c88` | `dea8e8cb6f05e88d` |
|  | served, callback text masked | 3.8 | `f793720a16282fe6` | `dea8e8cb6f05e88d` |
|  | served, callback text masked | 3.9 | `fa41d7c54bed7c88` | `dea8e8cb6f05e88d` |
| `move/LT-22 contourline colorlines, dropdown to Foreign` (largest change 3.6e-08) | saved, callback text masked | 3.8 | `7e2d7c7f830f1e25` | `3947258e7c5b54bb` |
|  | saved, callback text masked | 3.9 | `4bdb6ee4873068f0` | `3947258e7c5b54bb` |
|  | served after, callback text masked | 3.8 | `83101227747f7876` | `5edc2f73df2f038a` |
|  | served after, callback text masked | 3.9 | `473d542fbbb84d5a` | `5edc2f73df2f038a` |
|  | served, callback text masked | 3.8 | `90f016a7f5d2273d` | `f2e8c6ea487e628d` |
|  | served, callback text masked | 3.9 | `8495b3dbeabdb046` | `f2e8c6ea487e628d` |
| `move/TR-13: contour from Stata's polygons, dropdown to Foreign` (largest change 2.9e-07) | served after, callback text masked | 3.8 | `51c0ce4d7f7447e4` | `0b0e1fdc16d9b350` |
|  | served after, callback text masked | 3.9 | `c1ab29e9c361f12a` | `0b0e1fdc16d9b350` |
| `move/TR-13a: contour outlines, dropdown to Foreign` (largest change 2.9e-07) | saved after, callback text masked | 3.8 | `b3442c8bd6e7435e` | `45f7f73dd9675f13` |
|  | saved after, callback text masked | 3.9 | `9d42bf8072bbfe6d` | `45f7f73dd9675f13` |
|  | saved, callback text masked | 3.8 | `dbcfa9c3b888cc63` | `c284cc214a5f5818` |
|  | saved, callback text masked | 3.9 | `b01e7fa3fdad4caa` | `c284cc214a5f5818` |
|  | served after, callback text masked | 3.8 | `976e788318dcd5ce` | `f8d3827fae58de78` |
|  | served after, callback text masked | 3.9 | `b6323ff3752d5574` | `f8d3827fae58de78` |
|  | served, callback text masked | 3.8 | `a8e3b4e7945df644` | `a2f9bfa7b14ce0f8` |
|  | served, callback text masked | 3.9 | `2d7d27c7b86c4e4a` | `a2f9bfa7b14ce0f8` |
| `move/contour alpattern after a move` (largest change 2.9e-07) | saved after, callback text masked | 3.8 | `bd47873568452dae` | `40f8bf37eebc6892` |
|  | saved after, callback text masked | 3.9 | `a8bc0b468c0eb530` | `40f8bf37eebc6892` |
|  | saved, callback text masked | 3.8 | `62ddef99ebc6b0bf` | `77fc02ca4e88089d` |
|  | saved, callback text masked | 3.9 | `91da3af26cbdd4ea` | `77fc02ca4e88089d` |
|  | served after, callback text masked | 3.8 | `8f9ef6cd6a7f12b2` | `29b619605c67fc7a` |
|  | served after, callback text masked | 3.9 | `de09988e0fdb3413` | `29b619605c67fc7a` |
|  | served, callback text masked | 3.8 | `32c37fe669bc6714` | `9473dca04252ff44` |
|  | served, callback text masked | 3.9 | `e284beb5b54918ce` | `9473dca04252ff44` |
| `move/contour outlines after a move` (largest change 2.9e-07) | saved after, callback text masked | 3.8 | `b3442c8bd6e7435e` | `45f7f73dd9675f13` |
|  | saved after, callback text masked | 3.9 | `9d42bf8072bbfe6d` | `45f7f73dd9675f13` |
|  | saved, callback text masked | 3.8 | `dbcfa9c3b888cc63` | `c284cc214a5f5818` |
|  | saved, callback text masked | 3.9 | `b01e7fa3fdad4caa` | `c284cc214a5f5818` |
|  | served after, callback text masked | 3.8 | `976e788318dcd5ce` | `f8d3827fae58de78` |
|  | served after, callback text masked | 3.9 | `b6323ff3752d5574` | `f8d3827fae58de78` |
|  | served, callback text masked | 3.8 | `a8e3b4e7945df644` | `a2f9bfa7b14ce0f8` |
|  | served, callback text masked | 3.9 | `2d7d27c7b86c4e4a` | `a2f9bfa7b14ce0f8` |
| `move/contour, dropdown to Foreign` (largest change 3.2e-07) | saved after, callback text masked | 3.8 | `846e7300982835ab` | `b264bc805f3d8ca7` |
|  | saved after, callback text masked | 3.9 | `2a9794ac4b04c714` | `b264bc805f3d8ca7` |
|  | saved, callback text masked | 3.8 | `6358b6293bdd33ba` | `661109e7c4265e12` |
|  | saved, callback text masked | 3.9 | `b814775f6619892f` | `661109e7c4265e12` |
|  | served after, callback text masked | 3.8 | `bf98e70e66f434dc` | `2d79dfe321e3e31f` |
|  | served after, callback text masked | 3.9 | `9e4403afc4870996` | `2d79dfe321e3e31f` |
|  | served, callback text masked | 3.8 | `ed0168ce5fed7a9f` | `00cc314250d354e6` |
|  | served, callback text masked | 3.9 | `bc17466b1eb1f228` | `00cc314250d354e6` |
| `move/contourline, dropdown to Foreign` (largest change 5.3e-08) | saved, callback text masked | 3.8 | `cf5fba6ce67552cb` | `d3127d67828043ab` |
|  | saved, callback text masked | 3.9 | `49d6a4b5dd9b02b6` | `d3127d67828043ab` |
|  | served after, callback text masked | 3.8 | `920f795039b25bfe` | `9b7278706e8801be` |
|  | served after, callback text masked | 3.9 | `6aab6bc787860884` | `9b7278706e8801be` |
|  | served, callback text masked | 3.8 | `d42fd25a8d92411f` | `1aeb4fdd99b0d4d6` |
|  | served, callback text masked | 3.9 | `f63ff470d7e8c5d2` | `1aeb4fdd99b0d4d6` |

The model baselines of both Bokeh versions were re-taken after this check.

## 9. 01dec2026: the generated blocks are the page's own (ARCH-4 option B, E4)

- **Not a bug fix.**  Within BR-B2's bound (1e-9); no ruling needed.
- **Change:** `dash_render.py`: the six blocks scripts/gen_twins.py generated (counts.percentile, counts.cuts, counts.minor, counts.key, fits.tdist, fits.helpers) are the page's own JavaScript, their markers gone; their Python definitions (27 functions, `_dash_r_div` among them) are deleted and the Python names callers keep (`_stata_percentile`, `_t_ppf`, `_dash_colorvar_cuts`, `_dash_colorvar_bins`, the key's `_dash_key_*`, the minor-tick rules, `_dash_stata_pick`, `_dash_contour_cuts`, `_dash_contour_fill_levels`, `_mband_default_bands`, `GlyphMapper._lpoly_grid_plan`) run the page's functions in the engine.
- **Why a number moved:** two of the blocks use exp, log and pow (their "libm" mark: the two languages agreed closely, not bit for bit).  The build now takes the page's answer: one log colour key's z axis starts at 3529.84708843206 where Python's log10 gave 3529.8470884320636.
- **Speed (for TR-B5):** `_stata_percentile` hands the sorted column to the page: the kernel bandwidth's two percentiles take 0.24 s on 1,000,000 rows and 2.3 s on 7,500,000 (microseconds before).

### Records that changed

| Check | Result |
|---|---|
| Drawn models and after a move, 1,002 entries, Bokeh 3.9 and 3.8, callback text masked | 1,001 identical; `corpus/colorvar() zscale(log)` differs under both, first draws saved and served |
| The largest change in any drawn number (canonical form, callback text masked) | 1.0e-15, one Range1d's start (the key cell's z axis) |
| The page's functions on their recorded inputs | identical |
| Three page digests holding script text | re-pinned: the old script constants spliced into the new tree give the old digests under both Pythons |

| Entry | Part | Bokeh | Old digest | New digest |
|---|---|---|---|---|
| `corpus/colorvar() zscale(log)` (largest change 1.0e-15) | saved, callback text masked | 3.8 | `f88bada56c380f6f` | `e3e3a705c7f4f69b` |
|  | saved, callback text masked | 3.9 | `f88bada56c380f6f` | `e3e3a705c7f4f69b` |
|  | served, callback text masked | 3.8 | `effe658e6d37b930` | `1bcb2a03ce44d6d6` |
|  | served, callback text masked | 3.9 | `effe658e6d37b930` | `1bcb2a03ce44d6d6` |

## 10. 01dec2026: the contour solve applies its rotations to vectors (the maintainer's choice of 01dec2026)

- **BUGS.md entry:** "The contour surface's solve formed every eigenvector" (closed).
- **Fix:** `dash_render.py`: `dash_symsolve(A, b)` replaces `dash_symeig(A)`; `dash_tps_fit` calls it.  The same Householder reduction and QL iteration, so the eigenvalues and the directions left out are bit for bit as before; the reflections and the iteration's rotations are applied to vectors alone, never to the matrix of eigenvectors.
- **Within BR-B2's bound (1e-9)** on the record.  The maintainer chose this solve over numpy at build (01dec2026), told it changes the surface: on a 1,000-point sample from 100,000 rows the surface moved by up to 5.5e-8 of its z range, the spread any two solvers of this system show (condition about 1e17); no record entry is that large.
- **Speed:** the solve on 1,000 points, 3.43 s to 0.78 s; contour on 100,000 rows, 3.9 s to about 1.3 s (0.56 s before option B).

### Records that changed

| Check | Result |
|---|---|
| Drawn models and after a move, 1,002 entries, Bokeh 3.9 and 3.8, callback text masked | 981 identical; the same 21 contour entries differ under both |
| The largest change in any drawn number (canonical form, callback text masked) | 1.4e-11, a ColumnDataSource column after a move |
| The page's functions on their recorded inputs | `dash_symeig` taken out and `dash_symsolve` recorded (2 vectors, captured from the record's runs); six vectors of `dash_contour_surface`, `dash_contour_values` and `dash_tps_fit` re-taken (largest change 6.8e-12 of the largest value); counts unchanged (206 functions with vectors, 1,358 vectors) |
| The saved-page digest holding script text | re-pinned: the old script constants spliced into the new tree give the old digest under both Pythons |

Both model baselines are written from this tree's full record (every entry's full digest holds the page's script); the digests with callback text masked change only in these 21 entries.

| Entry | Part | Bokeh | Old digest | New digest |
|---|---|---|---|---|
| `corpus/LT-22 CL_cl: contourline colorlines level legend` (largest change 1.3e-12) | saved, callback text masked | 3.8 | `f1675cbfe136674a` | `de8d91427480c163` |
|  | saved, callback text masked | 3.9 | `f1675cbfe136674a` | `de8d91427480c163` |
|  | served, callback text masked | 3.8 | `f1675cbfe136674a` | `de8d91427480c163` |
|  | served, callback text masked | 3.9 | `f1675cbfe136674a` | `de8d91427480c163` |
| `corpus/TR-13a: contourline outlines` (largest change 1.3e-12) | saved, callback text masked | 3.8 | `82e81467c52937f1` | `9f3290ac1cf1b9d7` |
|  | saved, callback text masked | 3.9 | `82e81467c52937f1` | `9f3290ac1cf1b9d7` |
|  | served, callback text masked | 3.8 | `82e81467c52937f1` | `9f3290ac1cf1b9d7` |
|  | served, callback text masked | 3.9 | `82e81467c52937f1` | `9f3290ac1cf1b9d7` |
| `corpus/contour` (largest change 4.0e-12) | saved, callback text masked | 3.8 | `9bf200a834fd01f4` | `444afb3012658228` |
|  | saved, callback text masked | 3.9 | `9bf200a834fd01f4` | `444afb3012658228` |
|  | served, callback text masked | 3.8 | `9bf200a834fd01f4` | `444afb3012658228` |
|  | served, callback text masked | 3.9 | `9bf200a834fd01f4` | `444afb3012658228` |
| `corpus/contour alpattern(dash)` (largest change 4.0e-12) | saved, callback text masked | 3.8 | `eb868f390e208a16` | `b8403e94d7b7043f` |
|  | saved, callback text masked | 3.9 | `eb868f390e208a16` | `b8403e94d7b7043f` |
|  | served, callback text masked | 3.8 | `eb868f390e208a16` | `b8403e94d7b7043f` |
|  | served, callback text masked | 3.9 | `eb868f390e208a16` | `b8403e94d7b7043f` |
| `corpus/contour by() shared cuts` (largest change 1.0e-11) | saved, callback text masked | 3.8 | `7a6c0b20d435964b` | `addf0b33de7ec512` |
|  | saved, callback text masked | 3.9 | `7a6c0b20d435964b` | `addf0b33de7ec512` |
|  | served, callback text masked | 3.8 | `7a6c0b20d435964b` | `addf0b33de7ec512` |
|  | served, callback text masked | 3.9 | `7a6c0b20d435964b` | `addf0b33de7ec512` |
| `corpus/contour ccuts` (largest change 4.0e-12) | saved, callback text masked | 3.8 | `e16291284e4563d0` | `c6bae78e26fc6187` |
|  | saved, callback text masked | 3.9 | `e16291284e4563d0` | `c6bae78e26fc6187` |
|  | served, callback text masked | 3.8 | `e16291284e4563d0` | `c6bae78e26fc6187` |
|  | served, callback text masked | 3.9 | `e16291284e4563d0` | `c6bae78e26fc6187` |
| `corpus/contour crule(linear)` (largest change 4.0e-12) | saved, callback text masked | 3.8 | `d843d89628384a59` | `0427924fa13ebd01` |
|  | saved, callback text masked | 3.9 | `d843d89628384a59` | `0427924fa13ebd01` |
|  | served, callback text masked | 3.8 | `d843d89628384a59` | `0427924fa13ebd01` |
|  | served, callback text masked | 3.9 | `d843d89628384a59` | `0427924fa13ebd01` |
| `corpus/contour horizontal` (largest change 4.0e-12) | saved, callback text masked | 3.8 | `1e0d785b1b56e3ca` | `680640a261b9b6b7` |
|  | saved, callback text masked | 3.9 | `1e0d785b1b56e3ca` | `680640a261b9b6b7` |
|  | served, callback text masked | 3.8 | `1e0d785b1b56e3ca` | `680640a261b9b6b7` |
|  | served, callback text masked | 3.9 | `1e0d785b1b56e3ca` | `680640a261b9b6b7` |
| `corpus/contour key stata ticks` (largest change 4.0e-12) | saved, callback text masked | 3.8 | `d28f1d8b68814a9d` | `3fdfdcdd0f280651` |
|  | saved, callback text masked | 3.9 | `d28f1d8b68814a9d` | `3fdfdcdd0f280651` |
|  | served, callback text masked | 3.8 | `d28f1d8b68814a9d` | `3fdfdcdd0f280651` |
|  | served, callback text masked | 3.9 | `d28f1d8b68814a9d` | `3fdfdcdd0f280651` |
| `corpus/contour outlines` (largest change 4.0e-12) | saved, callback text masked | 3.8 | `c6a880309c74328c` | `85186d4b6de46e08` |
|  | saved, callback text masked | 3.9 | `c6a880309c74328c` | `85186d4b6de46e08` |
|  | served, callback text masked | 3.8 | `c6a880309c74328c` | `85186d4b6de46e08` |
|  | served, callback text masked | 3.9 | `c6a880309c74328c` | `85186d4b6de46e08` |
| `corpus/contour sort` (largest change 4.0e-12) | saved, callback text masked | 3.8 | `eb868f390e208a16` | `b8403e94d7b7043f` |
|  | saved, callback text masked | 3.9 | `eb868f390e208a16` | `b8403e94d7b7043f` |
|  | served, callback text masked | 3.8 | `eb868f390e208a16` | `b8403e94d7b7043f` |
|  | served, callback text masked | 3.9 | `eb868f390e208a16` | `b8403e94d7b7043f` |
| `corpus/contour zvarlabel (WP-47 basic:PT-11)` (largest change 4.0e-12) | saved, callback text masked | 3.8 | `97835ff51223cc87` | `963baa73be1c7c8f` |
|  | saved, callback text masked | 3.9 | `97835ff51223cc87` | `963baa73be1c7c8f` |
|  | served, callback text masked | 3.8 | `97835ff51223cc87` | `963baa73be1c7c8f` |
|  | served, callback text masked | 3.9 | `97835ff51223cc87` | `963baa73be1c7c8f` |
| `corpus/contourline` (largest change 1.3e-12) | saved, callback text masked | 3.8 | `82e81467c52937f1` | `9f3290ac1cf1b9d7` |
|  | saved, callback text masked | 3.9 | `82e81467c52937f1` | `9f3290ac1cf1b9d7` |
|  | served, callback text masked | 3.8 | `82e81467c52937f1` | `9f3290ac1cf1b9d7` |
|  | served, callback text masked | 3.9 | `82e81467c52937f1` | `9f3290ac1cf1b9d7` |
| `corpus/contourline colorlines` (largest change 1.3e-12) | saved, callback text masked | 3.8 | `dea8e8cb6f05e88d` | `bc0b4cfab72b3b80` |
|  | saved, callback text masked | 3.9 | `dea8e8cb6f05e88d` | `bc0b4cfab72b3b80` |
|  | served, callback text masked | 3.8 | `dea8e8cb6f05e88d` | `bc0b4cfab72b3b80` |
|  | served, callback text masked | 3.9 | `dea8e8cb6f05e88d` | `bc0b4cfab72b3b80` |
| `move/LT-22 contourline colorlines, dropdown to Foreign` (largest change 3.8e-12) | saved after, callback text masked | 3.8 | `19ce452310b77282` | `d512392dc2fcf330` |
|  | saved after, callback text masked | 3.9 | `19ce452310b77282` | `d512392dc2fcf330` |
|  | saved, callback text masked | 3.8 | `3947258e7c5b54bb` | `679b5691d7376adc` |
|  | saved, callback text masked | 3.9 | `3947258e7c5b54bb` | `679b5691d7376adc` |
|  | served after, callback text masked | 3.8 | `5edc2f73df2f038a` | `222c3406608502d5` |
|  | served after, callback text masked | 3.9 | `5edc2f73df2f038a` | `222c3406608502d5` |
|  | served, callback text masked | 3.8 | `f2e8c6ea487e628d` | `3e4748734cbdc935` |
|  | served, callback text masked | 3.9 | `f2e8c6ea487e628d` | `3e4748734cbdc935` |
| `move/TR-13: contour from Stata's polygons, dropdown to Foreign` (largest change 1.4e-11) | saved after, callback text masked | 3.8 | `2284b495e733b32d` | `48d261b71611d7ba` |
|  | saved after, callback text masked | 3.9 | `2284b495e733b32d` | `48d261b71611d7ba` |
|  | served after, callback text masked | 3.8 | `0b0e1fdc16d9b350` | `28ffe88d7ef7a40d` |
|  | served after, callback text masked | 3.9 | `0b0e1fdc16d9b350` | `28ffe88d7ef7a40d` |
| `move/TR-13a: contour outlines, dropdown to Foreign` (largest change 1.4e-11) | saved after, callback text masked | 3.8 | `45f7f73dd9675f13` | `23f4ed49814d9fb4` |
|  | saved after, callback text masked | 3.9 | `45f7f73dd9675f13` | `23f4ed49814d9fb4` |
|  | saved, callback text masked | 3.8 | `c284cc214a5f5818` | `7411a56938192e84` |
|  | saved, callback text masked | 3.9 | `c284cc214a5f5818` | `7411a56938192e84` |
|  | served after, callback text masked | 3.8 | `f8d3827fae58de78` | `65b8dca9b6066f4d` |
|  | served after, callback text masked | 3.9 | `f8d3827fae58de78` | `65b8dca9b6066f4d` |
|  | served, callback text masked | 3.8 | `a2f9bfa7b14ce0f8` | `983c69a18db1093d` |
|  | served, callback text masked | 3.9 | `a2f9bfa7b14ce0f8` | `983c69a18db1093d` |
| `move/contour alpattern after a move` (largest change 1.4e-11) | saved after, callback text masked | 3.8 | `40f8bf37eebc6892` | `5a876f0c1eb2f679` |
|  | saved after, callback text masked | 3.9 | `40f8bf37eebc6892` | `5a876f0c1eb2f679` |
|  | saved, callback text masked | 3.8 | `77fc02ca4e88089d` | `78d36f320bec55d2` |
|  | saved, callback text masked | 3.9 | `77fc02ca4e88089d` | `78d36f320bec55d2` |
|  | served after, callback text masked | 3.8 | `29b619605c67fc7a` | `2728e4667503cdd8` |
|  | served after, callback text masked | 3.9 | `29b619605c67fc7a` | `2728e4667503cdd8` |
|  | served, callback text masked | 3.8 | `9473dca04252ff44` | `2cfd78b93853758d` |
|  | served, callback text masked | 3.9 | `9473dca04252ff44` | `2cfd78b93853758d` |
| `move/contour outlines after a move` (largest change 1.4e-11) | saved after, callback text masked | 3.8 | `45f7f73dd9675f13` | `23f4ed49814d9fb4` |
|  | saved after, callback text masked | 3.9 | `45f7f73dd9675f13` | `23f4ed49814d9fb4` |
|  | saved, callback text masked | 3.8 | `c284cc214a5f5818` | `7411a56938192e84` |
|  | saved, callback text masked | 3.9 | `c284cc214a5f5818` | `7411a56938192e84` |
|  | served after, callback text masked | 3.8 | `f8d3827fae58de78` | `65b8dca9b6066f4d` |
|  | served after, callback text masked | 3.9 | `f8d3827fae58de78` | `65b8dca9b6066f4d` |
|  | served, callback text masked | 3.8 | `a2f9bfa7b14ce0f8` | `983c69a18db1093d` |
|  | served, callback text masked | 3.9 | `a2f9bfa7b14ce0f8` | `983c69a18db1093d` |
| `move/contour, dropdown to Foreign` (largest change 1.4e-11) | saved after, callback text masked | 3.8 | `b264bc805f3d8ca7` | `c9664132d1bcc9cc` |
|  | saved after, callback text masked | 3.9 | `b264bc805f3d8ca7` | `c9664132d1bcc9cc` |
|  | saved, callback text masked | 3.8 | `661109e7c4265e12` | `811a3f8cdd12ff1b` |
|  | saved, callback text masked | 3.9 | `661109e7c4265e12` | `811a3f8cdd12ff1b` |
|  | served after, callback text masked | 3.8 | `2d79dfe321e3e31f` | `6452fe3c499285f5` |
|  | served after, callback text masked | 3.9 | `2d79dfe321e3e31f` | `6452fe3c499285f5` |
|  | served, callback text masked | 3.8 | `00cc314250d354e6` | `ed9a5000cc325647` |
|  | served, callback text masked | 3.9 | `00cc314250d354e6` | `ed9a5000cc325647` |
| `move/contourline, dropdown to Foreign` (largest change 3.9e-12) | saved after, callback text masked | 3.8 | `69e0801c1edf6c44` | `f4e1a2130c5e9735` |
|  | saved after, callback text masked | 3.9 | `69e0801c1edf6c44` | `f4e1a2130c5e9735` |
|  | saved, callback text masked | 3.8 | `d3127d67828043ab` | `7c86bc4762376c9b` |
|  | saved, callback text masked | 3.9 | `d3127d67828043ab` | `7c86bc4762376c9b` |
|  | served after, callback text masked | 3.8 | `9b7278706e8801be` | `09beb13d6c88eb7d` |
|  | served after, callback text masked | 3.9 | `9b7278706e8801be` | `09beb13d6c88eb7d` |
|  | served, callback text masked | 3.8 | `1aeb4fdd99b0d4d6` | `3ecfcb402d4b7088` |
|  | served, callback text masked | 3.9 | `1aeb4fdd99b0d4d6` | `3ecfcb402d4b7088` |

## 11. 01dec2026: task 5a's conversions, every rule held twice made the page's (ARCH-4 option B)

- **BUGS.md entries closed:** 13 of 01dec2026 found by task 5a's conversions, from "A one-value %tw to %ty axis outside pandas' years was widened by a day, not a period" to "A rarea's stair at x = 0 was left out on the first draw"; one left open ("The served app's contour key after a move ignored a graph zlabel()", the served app being suspended).
- **Conversions:** the commits from 6b74433c to 7ba5f5e4 on architecture-consolidation; each was checked against the record of the commit before it (identical, or the changes below, each measured then).
- **The maintainer's choices:** every copy converted ("Every copy", 01dec2026); lpoly's two round-off bands accepted (01dec2026).
- **Speed:** builds on 100,000 rows within 6% of before each conversion; the engine's columns cross in its own buffer (b4a1c446).

### Records that changed

| Check | Result |
|---|---|
| Drawn models and after a move, 1,002 entries, Bokeh 3.9 and 3.8, callback text masked | 184 entries differ from the baseline of 1e1b357d, the same under both Bokehs but one: `corpus/lfit n(1) (WP-31 C10a)` moves under 3.8 alone, as its old line (np.polyfit) differed between the two Pythons' numpy (`59363729` under 3.9, `9b25d88b` under 3.8) and the page's line is the same under both (`59363729`) |
| Of those, a change of drawn numbers | 135 (the families below); the other 49 move only through the mask or the transform's script |
| The page's functions on their recorded inputs | jsvec: 277 functions with vectors, 1,817 vectors; every recorded vector replays |
| The page digests holding script text | re-pinned at each commit with the splice proof under both Pythons |

| Family | Entries | Cause | Largest change |
|---|---|---|---|
| contour | 21 | the build cuts contours with the page's cutter (6726d2ea): each band one polygon of rings filled even-odd where contourpy gave outer rings and holes; lines differ in the last bits of the interpolation | 0 differing pixels at the plot's size; the drawn outline 0.29 px at most |
| lfit | 61 | lfit from the page's dash_lfit_line (dcdfcdae), every layer that draws one (fits beside a legend, a scheme, by()) | 7.2e-14 of a column's largest value |
| lpoly | 27 | lpoly's bandwidth exact on the page (8c01e14d) | 6.8e-14; two lpolyci gaussian degree(3) [aw] bands 1.37e-8 of their scale (round-off itself; the maintainer accepted it) |
| kdensity | 20 | the kernel density from the page (dcdfcdae) and its bandwidth in Stata's arithmetic (3cb59af8) | 9e-16 and 5.6e-16 |
| log | 6 | a log axis's padded range from the page's dash_axis_pad (6b74433c): V8's log10 and pow | 2.0e-15 of the range's largest end |
| minor | 2 | the ##N labels' plan carries the page's text spec in place of a formatter model (8869f52b) | no drawn value |
| transform | 4 | the date transform's script carries the civil calendar (f9f6dc83), text the old mask read as data | no drawn value |
| mask | 43 | the record's mask covers a CustomJSTransform's func and v_func (2b71fb14): only the masked digest moves | no drawn value |

Both model baselines are written from this tree's full record (7ba5f5e4).  The entries, by family:

- **contour:** `corpus/LT-22 CL_cl: contourline colorlines level legend`; `corpus/TR-13a: contourline outlines`; `corpus/contour`; `corpus/contour alpattern(dash)`; `corpus/contour by() shared cuts`; `corpus/contour ccuts`; `corpus/contour crule(linear)`; `corpus/contour horizontal`; `corpus/contour key stata ticks`; `corpus/contour outlines`; `corpus/contour sort`; `corpus/contour zvarlabel (WP-47 basic:PT-11)`; `corpus/contourline`; `corpus/contourline colorlines`; `move/LT-22 contourline colorlines, dropdown to Foreign`; `move/TR-13: contour from Stata's polygons, dropdown to Foreign`; `move/TR-13a: contour outlines, dropdown to Foreign`; `move/contour alpattern after a move`; `move/contour outlines after a move`; `move/contour, dropdown to Foreign`; `move/contourline, dropdown to Foreign`
- **lfit:** `ado_scheme/ado-path graph-level scheme(wp32own) beside scheme(wp32ado)`; `ado_scheme/ado-path scheme(wp32ado)`; `ado_scheme/ado-path scheme(wp32none), found nowhere`; `ado_scheme/ado-path set scheme wp32own`; `corpus/S08 legend size(5)`; `corpus/SMCL graph text (WP-30 P1.11b)`; `corpus/TeX pairs in every canvas text (WP-30 P1.11a)`; `corpus/WP-30 P1.15c: two layers under by()`; `corpus/by() fits in the shared scale`; `corpus/by() legend(off at(1))`; `corpus/default axes take natscale and the margin`; `corpus/everything at once`; `corpus/graph-level if under a fit`; `corpus/legend abbreviations`; `corpus/legend rows beat cols`; `corpus/legend with an unimplemented sub-option`; `corpus/legend(label(1 "Cars") cols(2))`; `corpus/legend(off)`; `corpus/legend(order(1 "Group 2" 3 "Three"))`; `corpus/legend(order(1 - "Note" 2))`; `corpus/legend(order(2 1) label(1 "Data"))`; `corpus/legend(order(2 1) lastlabel(2 "L"))`; `corpus/legend(order(2 1))`; `corpus/legend(position(3))`; `corpus/legend(position(6) ring(0))`; `corpus/legend(position(6) rows(1))`; `corpus/legend(rows(1)) with three series under s2color`; `corpus/legend(size(small))`; `corpus/lfit`; `corpus/lfit [aw=price]`; `corpus/lfit atobs (WP-31 C4)`; `corpus/lfit range(. 4000) (WP-31 C10a)`; `corpus/recast() (WP-30 P1.8b)`; `corpus/scatter with a fit, economist`; `corpus/scheme s1color with a legend and a KPI`; `corpus/scheme stcolor legend default placement`; `corpus/sttrans fits and ranges`; `date/a date fit on an axis shared with a number`; `date/a lone lfit over a date labels its numbers`; `date/a scatter and an lfit over a date`; `date/lfit first on date numbers`; `move/P1.23a: a date second axis with a fit after a range move`; `move/WP-30 P1.15c: two layers under by(), range`; `move/a linked pair, dropdown`; `move/a move that empties lfit keeps its title`; `move/a scatter and an lfit, each with its own in, dropdown`; `move/arch4 weights: lfit [aw=price], dropdown`; `move/default axes after a range move`; `move/legend(box margin(small)) with an lfit after a dropdown move (WP-43 LT-3)`; `move/legend(holes(1) cols(1)) with an lfit after a dropdown move (WP-43 LT-17)`; `move/lfit [aw=weight], slider`; `move/lfit emptied, slider to 10000`; `move/lfit emptied, slider to 11385`; `move/lfit on a date x, range`; `move/lfit recast scatter, dropdown (WP-30 P1.8b)`; `move/lfit under by(), range`; `move/lfit with its own if emptied, slider to 10000`; `move/lfit, dropdown`; `move/lfit, dropdown to Foreign`; `move/lfit, range to 4500-11385`; `move/lfit, slider to 4500`
- **lpoly:** `corpus/Fit, range, pc and scatteri keys (WP-30 P1.16)`; `corpus/lpoly`; `corpus/lpoly and lpolyci on the same data`; `corpus/lpoly kernel(gaussian) degree(1) (WP-31 C3)`; `corpus/lpoly, kernel(biweight) degree(2)`; `corpus/lpolyci`; `corpus/lpolyci at level(90)`; `corpus/lpolyci, kernel(gaussian) degree(3) aweight`; `move/arch4 weights: lpolyci gaussian degree(3) [aw=price], dropdown`; `move/lpoly biweight degree 2, dropdown`; `move/lpoly biweight degree(3) [aw=weight], slider`; `move/lpoly emptied, slider to 10000`; `move/lpoly emptied, slider to 11385`; `move/lpoly gaussian [fw=rep], dropdown`; `move/lpoly, dropdown`; `move/lpoly, dropdown to Foreign`; `move/lpoly, range to 4500-11385`; `move/lpoly, slider to 4500`; `move/lpolyci cosine [fw=rep], dropdown`; `move/lpolyci var(4) [aw=weight], slider`; `move/lpolyci, dropdown`; `move/lpolyci, dropdown to Foreign`; `move/lpolyci, dropdown to Foreign #2`; `move/lpolyci, range to 4500-11385`; `move/lpolyci, range to 4500-11385 #2`; `move/lpolyci, slider to 4500`; `move/lpolyci, slider to 4500 #2`
- **kdensity:** `corpus/Turned layers (WP-30 P1.9b)`; `corpus/by() kdensity range(var) per panel`; `corpus/kdensity`; `corpus/kdensity [fw=rep]`; `corpus/kdensity area(74) boundary`; `corpus/kdensity bwidth(0) (WP-31 C10a)`; `corpus/kdensity varlabels`; `corpus/kdensity with an explicit ytitle`; `corpus/kdensity, clpattern`; `date/a kdensity of a monthly date`; `date/kdensity date numbers`; `move/arch4 weights: kdensity [aw=price], range`; `move/arch4 weights: kdensity [fw=rep], dropdown`; `move/kdensity emptied, slider to 10000`; `move/kdensity emptied, slider to 11385`; `move/kdensity recast(area), range (WP-31 C16)`; `move/kdensity, dropdown to Foreign`; `move/kdensity, range to 4500-11385`; `move/kdensity, slider to 4500`; `move/omitanymiss kdensity after a move`
- **log:** `corpus/xlabel/xscale/xline/xtick axis(2) routed`; `corpus/yaxis(2) with ytitle2, ylabel2 and yscale2(log)`; `corpus/ylabel/yscale/yline/ytick axis(2) routed`; `date/xscale log on date`; `move/xscale log on date, dropdown`; `move/yaxis(2) with axis(2) options, dropdown`
- **minor:** `corpus/xmtick(##5) xmlabel(1500 2500) ymtick(20 30) (WP-31 D1)`; `move/xmtick(##5) after a dropdown move (WP-31 D1)`
- **transform:** `date/P1.23a: a date beside a number`; `date/P1.23a: a date beside a number under by()`; `date/function first on date numbers`; `move/P1.23a: a date beside a number after a range move`
- **mask:** `corpus/dot aweight (WP-31 C9)`; `corpus/histogram`; `corpus/histogram default outline inset`; `corpus/histogram discrete empty bins (WP-47 PIC-9)`; `corpus/histogram gap baroffset`; `corpus/histogram gap(20) baroffset(.5)`; `corpus/histogram horizontal mwidth`; `corpus/histogram horizontal ticks`; `corpus/histogram mwidth`; `corpus/histogram only, no legend (WP-31 C13)`; `corpus/histogram under by(, total)`; `corpus/histogram, bin()`; `corpus/histogram, discrete`; `corpus/histogram, fcolor(navy) fintensity(50)`; `corpus/histogram, fraction`; `corpus/histogram, frequency`; `corpus/histogram, frequency tooltip`; `corpus/histogram, percent`; `corpus/horizontal bar, rcap, histogram and pcarrow (WP-30 P1.9a)`; `corpus/lfit n(1) (WP-31 C10a)`; `corpus/per-plot if on a histogram`; `corpus/rpcap aweight`; `corpus/rscatter aweight (WP-31 C9)`; `corpus/scatter aweight (WP-31 C9)`; `corpus/two histograms, stcolor`; `corpus/weighted zero weights (WP-47 DG-12)`; `date/a histogram of a date, width() and start() in days`; `move/arch4 weights: histogram [fw=rep] discrete, slider`; `move/arch4 weights: histogram [fw=rep] frequency, dropdown`; `move/arch4 weights: histogram [fw=rep], range to 4099-5788`; `move/arch4 weights: scatter [aw=price], dropdown`; `move/histogram emptied, slider to 10000`; `move/histogram emptied, slider to 11385`; `move/histogram empty bins after a move`; `move/histogram horizontal mwidth after a move`; `move/histogram mid ticks after a range move`; `move/histogram mwidth after a move`; `move/histogram with its own if emptied, slider to 10000`; `move/histogram, dropdown to Foreign`; `move/histogram, range to 4500-11385`; `move/histogram, slider to 4500`; `move/rscatter aweight after a move (WP-31 C9)`; `move/scatter aweight after a move (WP-31 C9)`

## 12. 01dec2026: the fits' rules on typed arrays (ARCH-4 option B, task 6, `0856d16b`)

Both model baselines re-taken at `0856d16b` under Bokeh 3.9 and 3.8.  No drawn number moved: every entry's masked digest (callback code left out) and every note is the same under both, and the page functions' recorded vectors replay.  The full digests of the 653 mode records that carry the page's filter script (`_FILTER_JS`) moved, with its text: lpoly's and fpfit's rules on typed arrays, the quadratic design's columns, the median's sort.

### Records that changed

None in what is drawn (callback code text only).

## 13. 01dec2026: the Stata-surface and picture baselines re-taken at ARCH-4's close (`44f8f6af`)

`stata.json` (the merge of two runs) and `pixels.json` re-taken at `44f8f6af`.  They had stood since ARCH-1 (`274db527`, amended for row 3), so every page of theirs that carries script text had moved with ARCH-4's callback code, and the masked digests of pages with a transform with the record's wider mask (`2b71fb14`).  What changed in substance was measured against the tree of 27nov2026 (`a3692069`, before ARCH-4), both run on the same day with the same Stata, Chrome and record tools:

- **Stata's side:** of the 1,264 units, every return code, every line of output, every r() and every global is the same.
- **Pages (796 written):** 214 pages of 106 units differ with callback code left out.  Their drawn numbers differ by at most 1.09e-10 of their column's scale (a contourline's level lines; everything else 1.5e-13 or less).  The plans the callbacks read differ in the ends of the ranges whose Stata ticks they hold (last digits: the page's arithmetic pads the range now) and, on the two `xmtick(##N)`/`xmlabel(##N)` help examples, by the two fixes of 01dec2026 (`8869f52b`, `c67c17d9`).  The filled contour's polygons have their new layout (rows 8 and 10).  The unseeded `jitter()` example differs from run to run, as before.
- **A regression found by this comparison and fixed first** (`44f8f6af`, BUGS.md): a by() graph's shared-scale rows were held twice in the first panel's plan and not in the others'.
- **Pictures (338 corpus pages through headless Chrome):** the old tree's pages exported today give the old baseline exactly, so Chrome has not moved.  The exported SVG is the same for 335 pages; the three that differ are the filled contour and the contourline (rows 8 and 10) and the unseeded `jitter()` example.  The dumps of the drawn views differ for 290 pages: 206 only in the ids Bokeh gave its models (fewer are made), 83 in numbers within 1e-9, and the `jitter()` example.

### Records that changed

In substance: `ex-plot_types_tour-0ae0bee7` (contour), `ex-plot_types_tour-efa27326` (contourline), `help-axis_label_options-045ec53a` and `help-axis_label_options-8d890e21` (the two fixes), and last digits as above.

## 14. 02dec2026: one filter callback a page (the maintainer's choice)

Every filter widget held a callback of its own, each with the whole filter script, and every one was handed the same arguments (GAPS2 E2); the widgets now hang the page's one callback on their own events (`_dash_filter_callback`).  A page with k filters held k identical callback models and holds one.

### Records that changed

- **Model baselines, Bokeh 3.9 and 3.8** (both re-taken): `corpus/everything at once`, `corpus/two filters, filterposition(left)` and `corpus/layout(bs) with a title, filters and tabs`, the three entries with two working filter widgets, in their saved layer (full and masked).  `record.py diff` against the tree before the change names one difference in each: `CustomJS: 2 differing models -> 0`, the two identical callbacks held once.  Their after-move layers and every other entry are unchanged.
- **Stata surface** (`stata.json`; the four units run twice, the same both times, their records replaced): `example-comprehensive_demo` (three filters), `example-feature_tour`, `example-full_dashboard` and `help-dash-3171`.  In each page, and in the three examples' own pages, the documents' canonical forms hold the same models, the callback the same and held once where it was held three or two times, and the page's shell is the same.  Every return code, output line, r() and global is the same; `check-stata` is identical against the updated baseline.
- **Pictures:** no corpus unit changed; `pixels.json` stands.

## 15. 02dec2026: ARCH-4's retirement list carried out (the maintainer's approval)

The page's unused `dash_solve` and `dash_fp_rss` leave the filter script; the build's unused extent pass leaves `_dash_count_axes`.  Both model baselines and `stata.json` (two runs merged) re-taken.  No drawn number, note, return code, output line, r() or global moved: the output record's 1,002 entries and the Stata surface's 1,264 units are identical with callback code left out, under Bokeh 3.9 and 3.8.  The full digests of the pages that carry the filter script moved with its text.  The pictures are identical to `pixels.json`, which stands, but for the unseeded `jitter()` example.

### Records that changed

None in what is drawn (callback code text only).

## 16. 03dec2026: the picture baseline re-taken after Chrome moved (ARCH-7)

No change of dash's.  At ARCH-7's close the picture check named 150 of 338 pages.  What was measured:

- **Exported SVG:** the same as the baseline for 337 pages; the one that differs is the unseeded `jitter()` example (`help-scatter-8ace7d1a`), as before.
- **Screenshots (`view`):** 150 pages differ.  The tree before the split (`89b80d32`, one-file renderer), its corpus pages exported the same day, gives 149 of those 150 differences with the same new digest; the 150th is the `jitter()` example.  So the pictures moved with Chrome (158.0.8127.107 today), not with the split.  That old-tree run was in a second checkout that lacked the untracked files, so 12 of its units did not run and 21 further screenshots of its own differed; those 21 are the same as the baseline in the split tree.
- **Stability:** the split tree's pages exported twice more give the same record both times (`record.py stable`: 338 entries, 0 values that vary).

`pixels.json` is that record.  The model baselines and `stata.json` stand: 1,002 entries and 1,264 units identical under Bokeh 3.9 and 3.8.

### Records that changed

`pixels.json`: the `view` digest of 150 pages, and the `svg` digest of the `jitter()` example.

## 17. 03dec2026: the baseline re-taken on main after the merge (ARCH-8)

No change of dash's.  The branch was merged to local main by fast-forward (`3a0d13ec`) and the whole record taken again from that tree.

- **Model records, Bokeh 3.9 and 3.8:** 1,002 entries each, identical to the baseline.
- **Stata surface (two runs merged):** 1,264 units, identical; the one value that varies is the unseeded `jitter()` example (`help-scatter-8ace7d1a`).
- **Pictures (338 pages, three exports):** the first and third exports are the same as the baseline but for the `jitter()` example.  The second differed on seven further pages (five of `comprehensive_demo`, one each of `feature_tour` and `geometry_responsive`) whose page files were the same as in the other runs; the third export, of those same files, gave the baseline's pictures again, so that was a passing fault of the export, not of dash.  `pixels.json` is the first and third merged.

### Records that changed

None.  The four files carry the merged tree's revision in their header, and `pixels.json` now marks the `jitter()` example's two digests as varying instead of holding one run's values.

## 18. 04dec2026: the plot-type refusal is reworded (WP-52 EN-2, D98)

A deliberate change of dash's (ruling D98).  Every refusal dash worded `<word> is not a twoway plot type` is now `<word> is not a recognized plot type`, and `gra` and `grap` left the list of command words refused before routing: they are refused by the plot route, so their refusal is now followed by the `Supported:` lines.

- **Model records and the page functions:** identical (the fast check, both Bokeh versions).
- **Stata surface:** not re-taken.  The units whose output holds the old wording (12 in `stata.json` at this date), and any unit that types `dash gra ...` or `dash grap ...`, differ in the full check until the Stata record is taken again.

### Records that changed

None yet: `stata.json` is to be re-taken on the maintainer's word.

## 19. 06dec2026: the shape engine's page functions (WP-52 section 52-05)

A deliberate change of dash's.  The page's filter script gains one statistics function, `dash_stat_value`, held to `collapse`'s measured answers (`test/fixtures/gbar_stats_truth.json`), and the graph families' shape functions (`dash_agg_shapes` and the twelve it calls, `dash_shape_picks`); the cards' `dash_kpi_value` now calls `dash_stat_value`.  The brush script gains the rule that maps selected rows to shapes, the status line names a fourth mark, "(groups unfiltered)", and the suffix table holds its kind.

- **One card value changed, a fault put right (BUGS.md):** the standard deviation and the standard error of the mean of one row with a frequency weight of 2 or more were missing on a card; they are 0, as `summarize` and `collapse` give.  No recorded vector held that case.
- **A card's `sum` under analytic weights is `collapse`'s (the maintainer's ruling, 06dec2026):** `collapse` scales the weights to sum to the observations kept, `summarize` does not, so the card shows `r(sum) * r(N) / r(sum_w)` where it showed `r(sum)`; `dash kpi` stores the same value (`dash.ado`).  Under frequency and importance weights the two agree.  No recorded entry holds such a card: both model records, re-taken after this change, are identical with the script's text left out.  The served application's own copy is left as it is (suspended).
- **Page functions (`jsvec.json`):** 14 functions added with 98 vectors (the record script's `add`; hand-written calls in `scripts/arch/jsdrive.py`); every record held before is as it was.  The add also found that `dash_lpoly_fit`, `dash_lpoly_kw`, `dash_lpoly_rot` and `dash_lpoly_se` can now be called alone; their records were left as held (kind `state`), to be re-taken with the next whole record.
- **Model records, Bokeh 3.9 and 3.8 (both re-taken, 1,002 entries each):** the full digests of the entries that carry the filter or brush script move with its text.  With the script's text left out, 22 entries differ under each version, all for one reason, shown by `record.py diff` on `move/lpoly, dropdown` against the base tree: the status line's text, which now names the fourth mark (pages with an lpoly, a recast fit, or a contour from Stata's polygons).  No drawn number moved.
- **Stata surface and pictures:** not re-taken; no existing graph type draws differently.

### Records that changed

`jsvec.json` (14 functions added); `model-bokeh3.9.json` and `model-bokeh3.8.json` (re-taken).

## 20. 07dec2026: the median's statistic text (WP-52 GB-3)

A deliberate change of dash's, a fault put right (BUGS.md).  The page function `dash_shapes_stat_text` wrote `median of <var>` where Stata writes `p 50 of <var>` (and `p <n> of <var>` for a percentile), measured against `graph bar` and held by row `hb2` of `test/fixtures/gbar_spec_samples.json`.

- **Page functions (`jsvec.json`):** four held vectors changed, each only by that text (`dash_shapes_stat_text`, and the three whose answer carries it: `dash_agg_shapes`, `dash_shapes_groups`, `dash_shapes_place_bar`); checked by putting the old text back into the new answer and comparing with the held one.
- **Model records:** with the script's text left out (`record.py check --set fast --allow code`, Bokeh 3.9) the 186 entries are identical.  The full digests of the entries that carry the filter script move with its text (115 of the 186), so `make arch-check-fast` names them until the model records are taken again.
- **Stata surface and pictures:** not re-taken; no existing graph type draws differently.

### Records that changed

`jsvec.json` (four vectors).  `model-bokeh3.9.json` and `model-bokeh3.8.json` were re-taken on the maintainer's word (07dec2026, 1,002 entries each, tree db2d7b8e): against the records held before, no entry differs with the script's text left out, under either version.

## 21. 07dec2026: graph bar's options in the shape functions (WP-52 GB-2)

A deliberate change of dash's (ruling D103: every option of graph bar is drawn).  The page functions that compute a graph family's shapes take the options' layouts: the y variables as a level of their own (ascategory, assecondcategory, groupyvars, showyvars, yvaroptions()), a level's label list and format, a mirrored axis, and each bar's centre.

- **Page functions (`jsvec.json`):** the 29 held vectors of `dash_agg_shapes`, `dash_shapes_groups`, `dash_shapes_fill` and `dash_shapes_place_bar` changed.  Each new answer holds the old one whole and adds fields, checked field by field; the one exception is seven vectors of `dash_shapes_place_bar`, whose recorded arguments were groups in the old form, without the y variables' texts the function now reads its series labels from.  The four functions' vectors were taken again from the same hand-written calls (`scripts/arch/jsdrive.py`), 29 as before; every other record is as held, and `jsvec check` is identical.
- **Model records:** with the script's text left out (`record.py check --set fast --allow code`, Bokeh 3.9) the 186 entries are identical: no existing graph type draws differently.  The full digests of the entries that carry the filter script move with its text (115 of the 186), so the fast architecture check names them until the model records are taken again on the maintainer's word.
- **Stata surface and pictures:** not re-taken.

### Records that changed

`jsvec.json` (29 vectors of four functions).

## 22. 07dec2026: graph bar and hbar join the frozen inputs (WP-52 GB-6)

An addition, not a change.  `scripts/arch/family_inputs.py` adds three entries built from the graphs dash stored for the bar commands (`test/fixtures/gbar_spec_samples.json`, samples b2 and h2): `family/graph bar price, over(rep78)`, `family/hbar price, over(rep78)` and `move/family: graph bar price, over(rep78), dropdown to Foreign`.  `inputs.py` gains the group `family` and `append_entries`, which `append_moves` now goes through.

- **Model records:** each entry was rendered twice under Bokeh 3.9 and twice under 3.8 (`record.py model --only <id>`, merged with `record.py stable`: 3 entries, 0 values that vary) and added to `model-bokeh3.9.json` and `model-bokeh3.8.json` (1,002 to 1,005 entries).  Every older entry's record is the same object as before (compared entry by entry as the files were written).
- **The served parts:** the served application does not draw a graph family, so the three entries' `served` and `served_after` parts hold the error it raises (`GlyphMapper` has no `_SHAPE_ROWS`).  dash serve is suspended; nothing was changed for it.
- **Page functions, Stata surface and pictures:** not touched.

### Records that changed

None; 3 entries added.


## 23. 07dec2026: the model records re-taken after graph bar's options (WP-52 GB-2)

A re-take on the maintainer's word (07dec2026), not a change of what dash draws.  Entry 21 left the full digests of the entries that carry the filter script stale; the drawing of graph bar's label placement, category grid, axis style and category range (tree be805907) changed no page function.

- **Model records:** every frozen entry was rendered twice under Bokeh 3.9 and twice under 3.8 (`record.py model --set all`, merged with `record.py stable`: 1,005 entries, 0 values that vary) and written to `model-bokeh3.9.json` and `model-bokeh3.8.json`.  Against the records held before, with the script's text left out (`record.py compare --allow code`), the 1,005 entries are identical under both versions: no graph draws differently.  The full digests of 337 entries moved with the script's text.
- **Page functions, Stata surface and pictures:** not touched.

### Records that changed

`model-bokeh3.9.json` and `model-bokeh3.8.json` (full digests of 337 entries).


## 24. 07dec2026: graph dot added to the output record (WP-52 GD-3)

An addition, not a change.  `scripts/arch/family_inputs.py` adds two entries built from the graph dash stored for `graph dot mpg, over(rep78)` (`test/fixtures/gdot_spec_samples.json`, sample d_base): `family/graph dot mpg, over(rep78)` and `move/family: graph dot mpg, over(rep78), dropdown to Foreign`.

- **Model records:** each entry was rendered twice under Bokeh 3.9 and twice under 3.8 (`record.py model --only <id>`, merged with `record.py stable`: 2 entries, 0 values that vary) and added to `model-bokeh3.9.json` and `model-bokeh3.8.json` (1,005 to 1,007 entries).  Every older entry's record is the same as before (compared as the files were written); 31 older entries (the bar family's, by(), dot and legend entries) were rendered again under 3.9 and equal their records.
- **The served parts:** as entry 22: the served application does not draw a graph family, so the parts hold the error it raises.  dash serve is suspended; nothing was changed for it.
- **Page functions, Stata surface and pictures:** not touched.

### Records that changed

None; 2 entries added.


## 25. 07dec2026: the page's shape function piles a dot graph's stack (WP-52 GD-2)

A change of one page function on the maintainer's word (07dec2026): `dash_shapes_fill` gives a dot under `flags.stack` the top of its pile as base and end.  No shipped path set that flag for a dot before, so no entry draws differently.

- **Model records:** not re-taken.  The fast set under Bokeh 3.9, with the script's text left out (`record.py check --set fast --allow code`): 191 entries, identical.  The full digests of the entries that carry the filter script are stale until the records are re-taken on the maintainer's word, as after entry 21.
- **Page functions:** `jsvec check`: identical (no recorded input stacks a dot).
- **Stata surface and pictures:** not touched.

### Records that changed

None written; the full digests of the entries carrying the filter script are stale.


## 26. 07dec2026: the model records re-taken after the dot stack change (WP-52 GD-2)

A re-take on the maintainer's word (07dec2026), not a change of what dash draws.  Entry 25 left the full digests of the entries that carry the filter script stale.

- **Model records:** every frozen entry was rendered twice under Bokeh 3.9 and twice under 3.8 (`record.py model --set all`, merged with `record.py stable`: 1,007 entries, 0 values that vary) and written to `model-bokeh3.9.json` and `model-bokeh3.8.json`.  Against the records held before, with the script's text left out (`record.py compare --allow code`), the 1,007 entries are identical under both versions: no graph draws differently.  The full digests of 339 entries (3.9) and 339 (3.8) moved with the script's text.
- **Page functions, Stata surface and pictures:** not touched.

### Records that changed

`model-bokeh3.9.json` and `model-bokeh3.8.json` (full digests only).


## 27. 09dec2026: the page's shape function counts boxes (WP-53 BX-1)

`dash_agg_shapes` takes kind `box` (it threw for it before): two new page functions, `dash_box_stat` and `dash_shapes_outside`, and box-only branches in `dash_shapes_table`, `dash_shapes_fill`, `dash_shapes_reach` and `dash_shapes_place_bar`.  No shipped command draws a box yet, so no entry draws differently.

- **Model records:** not re-taken.  The fast set under Bokeh 3.9, with the script's text left out (`record.py check --set fast --allow code`): 191 entries, identical.  The full digests of the entries that carry the filter script are stale until the records are re-taken on the maintainer's word.
- **Page functions:** the two new functions' recorded inputs (4 and 3, from three box layers added to `scripts/arch/jsdrive.py`) were added to `jsvec.json` by hand, every held entry left as it was (`jsvec add` would also have re-kinded four held functions); `jsvec check`: identical.
- **Stata surface and pictures:** not touched.

### Records that changed

`jsvec.json` (two functions added); the full digests of the entries carrying the filter script are stale.


## 28. 09dec2026: the page's shape function counts pie slices (WP-53 PE-1)

`dash_agg_shapes` takes kind `pie`: three new page functions, `dash_shapes_pie`, `dash_shapes_pie_fill` and `dash_shapes_pie_over`.  The one new command, `dash pie`, is in no frozen input, so no entry draws differently.

- **Model records:** not re-taken.  The fast set under Bokeh 3.9, with the script's text left out (`record.py check --set fast --allow code`): 191 entries, identical.  The full digests of the entries that carry the filter script are stale until the records are re-taken on the maintainer's word.
- **Page functions:** the three new functions' recorded inputs (3 each, from three pies added to `scripts/arch/jsdrive.py`) were added to `jsvec.json` by hand, every held entry left as it was; `jsvec check`: identical.
- **Stata surface and pictures:** not touched.

### Records that changed

`jsvec.json` (three functions added); the full digests of the entries carrying the filter script are stale.

## 29. 09dec2026: the page's shape function counts a total category (WP-53 BH-2)

`dash_agg_shapes` first passes its rows through the new `dash_shapes_total` (an over()'s `total`: every row a second time under the category `dash_shapes_total_value` names, which `dash_shapes_groups` puts last as "(total)"; `yvaroptions(total)`: a column of every y variable's values together), and a box layer gains the columns `wh_lo` and `wh_hi` (a whisker's end, none on a box's own end).  The two new commands, `dash box` and `dash hbox`, are in no frozen input, so no entry draws differently.

- **Model records:** not re-taken.  The fast set under Bokeh 3.9, with the script's text left out (`record.py check --set fast --allow code`): 191 entries, identical.  The full digests of the entries that carry the filter script are stale until the records are re-taken on the maintainer's word.
- **Page functions:** the two new functions' recorded inputs (8 and 1, from calls added to `scripts/arch/jsdrive.py`) were added to `jsvec.json` by hand, every held entry left as it was; `jsvec check`: identical.
- **Stata surface and pictures:** not touched.

### Records that changed

`jsvec.json` (two functions added); the full digests of the entries carrying the filter script are stale.

## 30. 09dec2026: a pie's slices are pulled out and labelled on the page (WP-53 PO-2)

`dash_shapes_pie_fill` gives every slice its own centre and radius (`pie.explode`: the radius shrinks by the largest distance, a pulled slice's centre moves along its middle angle) and, for each `pie.labels` entry, the columns `lx<k>`, `ly<k>`, `lt<k>` (and `la<k>` for a turned label): the label's place and text, counted afresh with the slices.  A slice's percent is now `%6.4g` of the value as a float, as Stata writes it.  The pie's options are in no frozen input, so no entry draws differently.

- **Model records:** not re-taken.  The fast set under Bokeh 3.9, with the script's text left out (`record.py check --set fast --allow code`): 191 entries, identical.  The full digests of the entries that carry the filter script are stale until the records are re-taken on the maintainer's word.
- **Page functions:** the recorded inputs of `dash_shapes_pie`, `dash_shapes_pie_fill` and `dash_shapes_pie_over` were taken again by hand (4 each, a pie with pulled slices and four labels added to `scripts/arch/jsdrive.py`; their outputs gained the centre columns), every other held entry left as it was; `jsvec check`: identical.
- **Stata surface and pictures:** not touched.

### Records that changed

`jsvec.json` (three functions re-taken, 1935 vectors); the saved page's digest in `test/test_served_resources.py`; the full digests of the entries carrying the filter script are stale.
