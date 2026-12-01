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
