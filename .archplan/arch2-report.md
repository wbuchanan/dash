# ARCH-2 report: the staged Stata side

26nov2026, branch `architecture-consolidation`.  First commit `bdd30d6a`, last code commit `3f8a906a`, tests `33c730af`, the commit that holds this report, and PC-39 on 27nov2026 (tests only; default certification PASS).  Nothing is merged to `main`.

## 1. What was done

| Plan item | Done | How |
|---|---|---|
| TR-2.1 one graph-option list | yes | `_dash_gk_list` (88 keys).  `_dash_plot`, `_dash_process_segment` and the plot parser's `s(g_*)` run read it. |
| TR-2.2 the five variable-list parsers become one | yes | `_dash_parse_varpart <kind> ...` (std, 1v, ts, 3v, 4v).  Three of the five declared the same list. |
| TR-2.2 the refuse trio becomes one | yes | `_dash_refuse_short {jit|nam|asp}` |
| TR-2.3 `sreturn` blocks become loops | yes | Mata `_dash_sret_copy(names, prefix)`, 16 runs; `_dash_varpart_ret()` |
| TR-2.4 one export run | as ruled on 25nov2026 | `_dash_export_frame` holds the run of the one-line form and of `dash build`.  The per-frame part of a build from several frames (`_dash_frames_one`, `_dash_frames_part`) is a different, shorter thing and stays (`arch2-export-diff.md`); the finish of such a build is the stage `_dash_spec_stack_export`. |
| TR-2.5 the long programs split into stages | yes | 36 stages in 8 programs (section 2).  `_dash_plot`'s per-segment loop is left whole, as ruled on 26nov2026. |
| Unit certification for the new programs | yes | PC-33 to PC-37 (the folds and the hand-over), PC-38 (12 stages called on their own) and PC-39 (the other 24, added 27nov2026: each is called with the locals a real command hands it, recorded from a run, and what it gives, writes or refuses is held).  All 36 stages are also held by their long program's cases (`test/program_coverage_map.py`) and by `test/test_stage_interfaces.py`. |

## 2. The stages

A stage is a program that holds a section of a long program as it stood.  It takes named locals and gives named locals, by value, through `_dash_stg_put` and `_dash_stg_get` (`dash_parse.mata`).

| Long program | Lines before | Lines now | Stages |
|---|---|---|---|
| `_dash_process_segment` | 1,754 | 361 | `_dash_seg_plottype`, `_dash_seg_varlist` (and its `_dash_seg_varlist_literal`), `_dash_seg_weight_checks`, `_dash_seg_options`, `_dash_seg_stat_sample`, `_dash_seg_weight_zero`, `_dash_seg_json`, `_dash_seg_fit_points` |
| `_dash_plot` | 1,359 | 374 | `_dash_plot_split`, `_dash_plot_after_opts`, `_dash_plot_graph_checks`, `_dash_plot_axis_checks`, `_dash_plot_t_options`, `_dash_plot_fn_points`, `_dash_plot_validate`, `_dash_plot_by_panels`, `_dash_plot_saving_name`, `_dash_plot_gopts_json`, `_dash_plot_graph_json`, `_dash_plot_route` |
| `_dash_prepare_spec` | 1,181 | 393 | `_dash_spec_checks`, `_dash_spec_vars`, `_dash_spec_filter_vars`, `_dash_spec_stack_export`, `_dash_spec_items_json`, `_dash_spec_master_json` |
| `_dash_validate_value` | 907 | 270 | `_dash_vv_styles`, `_dash_vv_lists`, `_dash_vv_vars`, `_dash_vv_scheme_format`, `_dash_vv_refuse` |
| `_dash_render_immediate` | 499 | 352 | `_dash_imm_saving`, `_dash_imm_vars` |
| `_dash_seg_varlist` | 419 | 319 | `_dash_seg_varlist_literal` |
| `_dash_parse_plot_opts` | 410 | 339 | `_dash_ppo_pending` |
| `_dash_kpi` | 408 | 327 | `_dash_kpi_name_checks` |

Changes to the moved text, all of them: explicit drops of the temporary variables a stage makes (three stages); one `c_local` moved from a stage to its caller (`_dash_seg_options`); in `_dash_validate_value` the caller keeps one head for a group of kinds and calls `_dash_vv_refuse` only when a branch found the value wrong.

## 3. The guard

`test/test_stage_interfaces.py`, reading the source through `test/ado_reads.py`, holds for every stage:

1. the lists at the call equal the stage's own lists;
2. a stage reads only what it takes or sets;
3. a stage gives every local its caller reads afterwards;
4. a stage takes any local it gives back but sets only inside a block;
5. no temporary name is given back, every temporary variable is dropped, no `preserve`;
6. no stage sets a local of its caller's caller.

Rules 4 and 6 were added on 26nov2026.  The reader also learned, each from a case it missed: a local read through a Mata function given its name; a family of locals a Mata function sets under built names; Python's `Macro.getLocal` and `Macro.setLocal`; a variable dropped inside a frame.

## 4. Regressions found on the branch, all fixed before or just after their commit

| Stage | What went wrong | Caught by |
|---|---|---|
| `_dash_plot_after_opts` | `_gund_acc` not handed back: a repeated undeclared option was drawn, not refused | default certification (`test_twoway_option_parity` TP-14f); fixed in `5f5fbf96` |
| `_dash_plot_by_panels` | `_at_panels` came back empty with no by(): six commands with added text returned r(198) | the Stata record; fixed before commit; rule 4 |

None reached `main`.

## 5. Proof that output did not change

| Check | Result |
|---|---|
| Stata record, 1,264 commands (codes, messages, results, pages) | identical after every fold and every stage |
| Pictures of the 338 corpus pages | identical to the ARCH-0 baseline (run at `33c730af`) |
| Default certification tier | PASS after every fold and every stage |
| Release certification tier | PASS (at `33c730af`) |
| Python suite, notebook tier, batch tier | see section 7 |

The served application's tests stay switched off (`project: served application suspended`).

## 6. Metrics against the plan

| Metric | Baseline | Target | Now | Met |
|---|---|---|---|---|
| Copies of the graph-option list | 8 (7 by the counter) | 1 | 1 list of the 88 keys; the counter reads 2 because the graph parser's own list of the 44 options it returns starts with the same nine words | yes for the 88-key list |
| Copies of the export run | 3 | 1 | 1 full run; the per-frame part stays, as ruled; the counter still reads 3 because it counts `_dash_frame_put`, the frame copy each caller still makes | as ruled |
| `dash.ado` code lines | 10,528 | down 1,000 to 1,500 | 10,425 (down 103) | **no** |
| Longest program | 1,762 | under 400 | 393 (`_dash_prepare_spec`) | yes |
| List sites in `dash.ado` naming a graph-wide text option | 12 | at most 6 | 5 | yes |
| Time of one graph command | 0.104 s | within 5% | 0.108 s (+4%); three plots with options 0.145 s to 0.151 s (+4%) | yes, narrowly |

**Why the code-line target is not met.**  The folds removed about 400 lines.  Each stage adds about eight (its `program define`, `version`, the two hand-over lines on each side, `end`), so 36 stages gave about 290 back.  The plan's two targets pull against each other: shorter programs cost lines.  The plan's estimate of 1,000 to 1,500 lines assumed more text was duplicated than the diffs found.

**Timing.**  Measured 26nov2026 by alternating runs of the tree before the stages and the tree after, three rounds, 120 and 45 timings each; medians given.  The cost is the hand-over of the `g_*` family (88 locals) to the stages of `_dash_plot` that read it.

## 7. The suites at the close

Run on 26nov2026 at `33c730af` plus the three batch-tier test fixes named below.

| Gate | Result |
|---|---|
| `make test-all` | green: 22,393 Python and 148 notebook tests passed; default certification PASS |
| `make test-batch` | green: 7,040 passed |
| `make cert-release` | PASS |
| `make arch-check-pixels` | 338 pages identical |

- **The batch tier** is not part of `make test-all`, so it had not run during the architecture work.  Its first run showed three failures, all tests that pin source text: one from the export fold of 25nov2026 (`test_dependency_guards`, which did not read `capture _dash_xm_load` as the loader) and two from `_dash_ppo_pending` (`test_tracking_documents`).  Fixed; the tier then passed.  From here the batch tier is run with the others at a package's close.
- **One unexplained result.**  The `make test-all` that ran straight after that first batch run reported 4 Python failures in a run that took 333 s where it takes 145 s.  The names were not kept.  The same suite passed before it and twice after it with no change to any default-tier file in between, so I read it as the machine under load; it is recorded here because it is not proven.

## 8. Left open

- The two counters in `scripts/arch/metrics.py` (section 6) counted markers that no longer meant what they did.  **Fixed 27nov2026**: `graph_option_list_copies` counts statements holding the full list (7 at the baseline, 1 now); `export_run_copies` counts a line each run writes once (3 at the baseline, 2 now: the full run and the per-frame part kept by ruling).  Both were run on the baseline commit to give those baselines.
- The code-line target stays unmet (10,480 lines against 10,528 at the baseline).  It cannot be met with the stages in place: each stage costs about eight lines and the folds found about 400 duplicated lines, not 1,000 to 1,500.  Meeting it would mean undoing stages, which the longest-program target forbids.
- The four Python failures of one loaded run (section 7) did not recur in five more whole runs of the suite on 27nov2026; still unexplained.
- GitNexus's text search did not rebuild (its repair command crashes); graph queries work.
- Nothing is merged: `git checkout main && git merge --ff-only architecture-consolidation`.
