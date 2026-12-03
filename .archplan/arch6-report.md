# ARCH-6 report: test suite tidy (tests only)

02dec2026, branch `architecture-consolidation`.  Commits `706b53e5` (three seeded changes re-pointed), `121f7e36` (the tidy), then the commit that holds this report.  No product file changed.

## 1. What was done

| Plan item | Done | How |
|---|---|---|
| TR-6.1 one fixture-provenance test replaces the per-file checks | yes: the 36 per-file tests that asserted the stamp alone are retired (section 5) | `test/test_fixtures_are_committed.py::TestEveryFixtureHasMeta::test_every_fixture_has_meta` runs over every JSON fixture; it now also fails on a stamp key that holds nothing |
| TR-6.2 helpers imported from test files move to helper modules | yes | 122 modules `test/<x>_helpers.py`, one for each test file other files read from; `test/test_helper_modules.py` fails when a test file reads another test file again |
| TR-6.2 shared helpers replace the parallel sets | in part (section 3); no helper is written twice any more (section 8) | `test/common_helpers.py`: nine functions that stood word for word in four or more files (159 copies removed) |
| TR-6.3 function map keyed on public stages | not done, by the maintainer's ruling of 03dec2026: the map stays keyed on every function (section 4) | |
| TR-6.4 collection time before and after | yes (section 2) | |
| Tasks: re-freeze of `test_suite_cases_kept.py` at close, on approval | yes, 02dec2026 | the six retired tests in files it counts were taken out |

## 2. Measures

Before is `706b53e5`; after is `121f7e36`.  `test/serve_dashboard_app.py` (untracked, generated) is left out of every count.

| Measure | Before | After | Target |
|---|---|---|---|
| Tests collected (everyday run) | 38,331 | 38,462 (the same ids, plus the new guard's 131) | no id lost |
| Everyday run | 24,159 passed | 24,290 passed, 180 s on 12 processes | |
| Batch tier | not re-run whole since ARCH-5 | 8,228 passed and 1 failed in 160 s; the one (a test that reads its own file's text for code that had moved) was corrected and passes; the tier was not run whole again | |
| Imports of one test file by another | 1,571 from 366 files | 568 from 345 files, every one a served twin reading its base file or one of the 14 reads named in the guard | |
| Helper definitions inside test files | 5,847 | 4,991 | under 2,500: **missed** |
| Of those, a word-for-word repeat of another of the same name | 375 | 187 | |
| Lines in `test/test_*.py` | 342,619 | 328,688 | |
| Lines in every Python file of `test/` | 356,164 | 359,168 | down by about 18,000: **missed; up by 3,004** |
| Collection time | 22.3 s first run, 6.6 s second | 22.4 s first run, 6.1 s second (no change) | measured |

The plan counted 5,420 helper definitions; counted the same way at the start of ARCH-6 there were 5,847 (non-test functions and classes at module or class level in `test/test_*.py`).

## 3. Why the two targets were missed

The plan read the repeated names (`_spec` in 100 files, `_figs` in 52, `_truth` in 52) as parallel copies of one helper.  Measured, they are not: `_spec` has 95 different bodies in 100 files, `_figs` 49 in 52, `_saved` 42 in 46, `_write` 45 in 46.  Each builds a different spec, page or frame for its own file's tests.  Folding them into one helper would mean one function with as many arguments as there are files, and every fold would change what some test builds, which is the risk the plan names.

What was safe, and was done:

- every helper that another file reads was moved once, with its text unchanged, so there is one place to find it;
- the functions that really were one text in four or more files were made one (`_mls_select`, `_mls_center`, `_mls_all`, `_read`, `_between`, `_flat`, `_free_port`, `_newer_than`, `_bars`).

The lines went up because a moved helper keeps its lines and each test file gains the lines that import its helpers back (its own tests and its served twin still read them from it).

187 exact repeats remained after the tidy, in groups that stood in two or three files or whose copies read names their own file defines.  They were folded on the maintainer's instruction of 02dec2026 (section 8).

## 4. TR-6.3: the function map

`test/function_test_map.py` names one test for each function of `dash_render.py`, private ones included; `test/test_function_test_map.py` fails when a function has no entry.  That is how project rule 3 (every function has a unit test) is held.  Keying the map on public stages would mean a private function no longer needs a named test, so the map would stop holding rule 3 for it.  The plan's aim (merging two private functions without a map edit) and rule 3 pull against each other; nothing was changed.

## 5. Stamp tests retired (approved 02dec2026)

The plan's "388 per-file checks" was an estimate.  Measured: 208 tests read a fixture's `_meta`.  158 of them assert something else as well and stay.  50 assert the stamp alone; 14 of those assert more than the whole-folder test does (a particular Stata build, a status field, a named source) and stay.  The 36 below assert only that stamp keys are present or hold something, which `test_every_fixture_has_meta` now asserts for every fixture.  They were retired on the maintainer's approval of 02dec2026: 36 test functions and 201 lines removed (two classes that held nothing else went with their test); the six that stood in files `test_suite_cases_kept.py` counts were taken out of its frozen counts.  After it the everyday run is 24,260 passed (30 of the 36 ran there; the other six are batch tier, whose touched files pass).

| # | Test | Lines | Fixture(s) it reads |
|---|---|---|---|
| 1 | `test/test_arrowheads.py::TestTheFixture::test_meta_is_stamped` | 5 | `arrowhead_truth.json` |
| 2 | `test/test_ax15_residual.py::TestTheTruth::test_meta` | 4 | `ax15_residual_truth.json` |
| 3 | `test/test_axes_three_to_nine.py::TestTheFixture::test_meta` | 5 | `axes_n_truth.json` |
| 4 | `test/test_axis_look_options.py::TestTheFixture::test_meta` | 6 | `axis_look_truth.json` |
| 5 | `test/test_axis_suboptions.py::TestTheTruthFixture::test_meta_is_stamped` | 4 | `axis_subopt_truth.json` |
| 6 | `test/test_axis_titles_p9.py::TestTheFixture::test_meta` | 6 | `axis_title_truth.json` |
| 7 | `test/test_axisn_alternate.py::TestTheFixture::test_meta` | 5 | `axisn_alt_truth.json` |
| 8 | `test/test_axisn_dates.py::TestTheFixture::test_meta` | 5 | `axisn_date_truth.json` |
| 9 | `test/test_axisn_minor.py::TestTheFixture::test_meta` | 6 | `axisn_minor_truth.json` |
| 10 | `test/test_bar_range_geometry.py::TestTheFixture::test_meta_is_stamped` | 5 | `bar_geometry_truth.json`, `default_base_truth.json` |
| 11 | `test/test_by_layout.py::TestTheFixture::test_meta` | 4 | `by_layout_truth.json`, `figure_geometry_truth.json` |
| 12 | `test/test_colorvar_options.py::TestTheFixture::test_meta` | 5 | `colorvar_options_truth.json` |
| 13 | `test/test_colorvar_plegend.py::TestTheFixture::test_meta` | 5 | `colorvar_plegend_truth.json` |
| 14 | `test/test_colorvar_truth.py::TestAgainstTwoway::test_the_fixture_meta_carries_the_four_provenance_keys` | 4 | `colorvar_qualifier_truth.json`, `colorvar_truth.json` |
| 15 | `test/test_date_axis_residuals.py::TestTheKeyTextTruth::test_the_fixture_is_stamped` | 4 | `date_axis_truth.json`, `key_text_truth.json` |
| 16 | `test/test_dead_constants.py::TestTheFixture::test_meta` | 6 | `colour_width_edges_truth.json` |
| 17 | `test/test_default_axes.py::TestStataTruth::test_the_meta_stamp` | 4 | `default_axes_truth.json` |
| 18 | `test/test_distribution_odds.py::TestTheFixture::test_meta` | 5 | `kde_hist_fn_truth.json`, `lpoly_rot_truth.json` |
| 19 | `test/test_filter_exclusion_sets.py::TestAutoAgainstStata::test_the_fixture_meta_carries_the_four_provenance_keys` | 4 | `filter_truth.json` |
| 20 | `test/test_function_expr.py::TestTheFixture::test_meta_keys` | 4 | `function_expr_truth.json` |
| 21 | `test/test_legend_remainder.py::TestTheFixture::test_meta` | 5 | `legend_remainder_truth.json` |
| 22 | `test/test_named_styles.py::TestTheFixture::test_meta_is_stamped` | 4 | `named_style_truth.json` |
| 23 | `test/test_option_applicability.py::TestTheFixture::test_meta_is_stamped` | 6 | `applicability_truth.json` |
| 24 | `test/test_rarea_gap.py::TestTheFixture::test_meta` | 6 | `rarea_gap_truth.json` |
| 25 | `test/test_rbar_mwidth.py::TestTheFixture::test_meta_is_stamped` | 5 | `rbar_dot_truth.json` |
| 26 | `test/test_second_axis_moves.py::TestTheFixture::test_meta` | 6 | `axis2_move_truth.json` |
| 27 | `test/test_style_files.py::TestTheFixture::test_meta` | 4 | `style_files_truth.json` |
| 28 | `test/test_style_files_more.py::TestTheFixture::test_meta` | 4 | `style_leaf_truth.json` |
| 29 | `test/test_symbol_pattern.py::TestTheFixture::test_meta` | 6 | `symbol_pattern_truth.json` |
| 30 | `test/test_textbox_grammar.py::TestTheFixtureIsPinned::test_meta_carries_the_stata_build` | 3 | `text_truth.json` |
| 31 | `test/test_tick_label_options_p9.py::TestTheFixture::test_meta` | 4 | `tick_style_truth.json` |
| 32 | `test/test_title_boxes.py::TestTheFixture::test_meta_is_stamped` | 6 | `title_box_truth.json` |
| 33 | `test/test_title_boxes.py::TestTheQuoteFixture::test_meta_is_stamped` | 6 | `quote_truth.json` |
| 34 | `test/test_value_bounds.py::TestTheFixture::test_meta_is_stamped` | 6 | `value_bounds_truth.json` |
| 35 | `test/test_varlabel_options.py::TestTheFixture::test_meta` | 6 | `varlabel_mlabel_truth.json` |
| 36 | `test/test_yaxis_both.py::TestTheFixture::test_meta_is_stamped` | 6 | `parsed_values_truth.json` |

## 6. Proof no protection was lost

- **Collected ids.**  Every test id collected before is collected after.
- **Each file alone.**  Each of the 929 test files was collected in its own process, so no file imports only because another was imported first.  This found 18 suspended served files that read a module alias through their base file, and one file (`test_size_units.py`) that added two columns to a data frame after the frame had moved; all were corrected.
- **Seeded-change trial against the test suite** (the ten seeded changes of `scripts/arch/seeded.py`; three no longer applied after ARCH-4 and were re-pointed to where their rules now stand, `706b53e5`).  Each change was made in a scratch copy and the everyday run made, before and after the tidy.

| # | Seeded change | Tests failing before | After | Failing before, passing after |
|---|---|---|---|---|
| 1 | a default line width (an area's outline) | 12 | 12 | none |
| 2 | a tick rule (#n asks for one tick more) | 26 | 26 | none |
| 3 | one refusal's message | 0 | 0 | none |
| 4 | the order of two refusals (the first no longer stops the command) | 0 | 0 | none |
| 5 | a legend label (a fitted line's key) | 32 | 32 | none |
| 6 | a hover field's format | 1 | 1 | none |
| 7 | a JavaScript rounding step in the filter script | 3 | 3 | none |
| 8 | a filter mask (the page's range filter drops its end points) | 24 | 24 | none |
| 9 | a date format (a month's short name) | 0 | 0 | none |
| 10 | a KPI statistic (the mean) | 84 | 84 | none |

Every test that failed under a seeded change before the tidy fails under it after; the failing sets are identical.  Changes 3, 4 and 9 fail no Python test before or after: the ARCH-0 trial caught them with the output record and the Stata certification scripts, which this package does not touch.  (One test fails in the scratch copies with no change made, before and after alike: it looks for the untracked `test/serve_dashboard_app.py`, which a scratch copy does not have.  It is left out of the counts.)

## 7. Open questions for the maintainer

1. (Answered 02dec2026: the 36 stamp-only tests are retired.)
2. (Answered 03dec2026: the map stays keyed on every function.  Measured for the ruling: 109 public entries, 1,420 private, 260 nested; keying on public stages removes no test, only about 1,700 map lines; the 1,680 private and nested entries name 1,413 tests no public entry names, 18,926 lines, 917 of which name their function in their own text.)
3. (Answered 02dec2026: no helper may be written twice; done, section 8.)

## 8. No helper is written twice (02dec2026, commit `2dcf9a2b`)

The maintainer's rule: no function has a repeat.  Counted over `test/test_*.py` and `test/*_helpers.py` together (the 187 of section 2 counted test files alone), 127 name-and-body pairs stood in two or more places, 224 copies too many.  All are folded; the count is 0.

| How | What |
|---|---|
| One copy in a helper module, the rest import it | helpers that read nothing of their file but imports; 22 new helper modules |
| One reader in `test/common_helpers.py` | a repository file (`_repo_read`), `dash.ado` (`_ado`), the help (`_help`, `_differences`), `_validate_value_src`, a JSON fixture; every copy read the same file, or its own path, which it now hands over: `_truth = json_reader(_FIXTURE)`, `json_once`, `json_fixture`, `keyed` |
| One function of the file's own value, bound in each file | `_write_with`, `_svg_in`, `_div_cards`, `_stand_in_with`, `once_in_dir` |
| One fixture | `fig` is conftest's; `gm` in `common_helpers`; `wd`, `mapper`, `range_cds` in helper modules |
| One base class | helpers held in several classes of a file; the stand-in classes (`_Context`, `_Calls`, `_ViewportCalls`, `_HttpdStub`, `_OneFigureAndCss`, `_ParsesAScheme`) |
| The base file's class (`helpers_of`) | six classes of served twin files |
| Other (a same-meaning copy with wider defaults) | `_kpi`, `_sc`, `_free_port`, `_labelsets` |

Two folds change what a file hands over, with the same result: `_sc` and `_kpi` take the copy whose arguments have defaults, and `test_tick_label_options_p9.py` builds with the format table of `test_axis_titles_p9.py`, which adds a format for `price`, a variable it does not plot.

A helper that carries the mode (`saved`/`served`) is kept as a real function, never bound with `functools.partial`: `scripts/served_tests.py` cannot follow a partial and listed six files' mode-split tests as served whole (their saved-page cases would have been switched off).  That was caught by the list's own check and corrected before the commit; the list is as before but for the two new guard tests.

**Guard.**  `test/test_helper_modules.py::test_no_helper_is_written_twice` fails when a function that is no test stands under one name with one body in two places.

**Measures after.**

| Measure | After the tidy | Now |
|---|---|---|
| Exact repeats (test files and helper modules) | 0 |
| Helper definitions inside test files | 4,991 | 4,695 (target under 2,500: still missed) |
| Lines in every Python file of `test/` | 358,967 (after the retirement) | 358,706 |
| Helper modules | 145 |

**Proof.**  Every test id collected before is collected now, less the 36 retired, plus 24 of the guard.  Each of the 929 test files collects alone.  Everyday run: 24,284 passed.  Batch tier, whole: 8,223 passed.  The seeded-change trial was run again on a scratch copy of `2dcf9a2b`: for each of the ten changes the failing set is the one of section 6, test for test (12, 26, 0, 0, 32, 1, 3, 24, 0, 84).  The six served twin files that changed collect, and were not run (the served application is suspended).  Not run: the notebook tier and the Stata certification scripts.

The 4,695 definitions that remain are each the only one of their name and body.  Reaching 2,500 would mean merging helpers whose bodies differ, which changes what tests build (section 3).

## 9. Close (03dec2026)

The maintainer closed the package on 03dec2026 with the helper-definition target missed (4,695 against under 2,500; each remaining helper is the only one of its name and body) and TR-6.3 not done by ruling.  Closing metrics: `.archplan/arch_metrics-arch6.json`, against `arch_metrics-arch5.json`: no product count moved; test lines 343,059 to 327,630, test functions 14,356 to 14,267, test files 928 to 929; guards within 5% (saved page 2,691,999 bytes, the same, built in 0.174 s against 0.169 s; the generated app 4,152,707 bytes, the same, 0.716 s against 0.705 s).  Not run for the close: the notebook tier, the Stata certification scripts, the served tests.
