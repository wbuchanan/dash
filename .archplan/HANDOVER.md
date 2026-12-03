# Hand-over: what the architecture consolidation means for the WP-52 to WP-60 plan

Date: 03dec2026.  Written for ARCH-8 (`.archplan/PLAN.md` TR-8.3).  Nothing under `.ultraplan/` was edited; updating that plan is a separate request.

Short names here: `U/` is `.ultraplan/`, `S/` is `.ultraplan/sections/`, `A/` is `.archplan/`.

For each part of the WP-52 plan the consolidation made out of date, this file gives what the plan says, what is now true, and what the update must decide.  Names that moved or went are in `A/names-moved.md`, generated from the commits by `scripts/arch/names.py`.

## 1. The state the plan now starts from

| Package | What is now true | Report |
|---|---|---|
| ARCH-1 | `dash serve` and `dash build, server` are refused; the served code is kept; served tests are off and live in `test_<x>_served.py`; one live page builder | `A/arch1-report.md`, `A/served-revival.md` |
| ARCH-2 | `dash.ado`'s long programs are staged programs; one graph-option list (`_dash_gk_list`); the longest program is 395 lines | `A/arch2-report.md` |
| ARCH-3 | Options, sub-options and plot types are rows in `tables/` (`options.tsv`, `suboptions.tsv`, `plot_types.tsv`); `scripts/gen_tables.py` writes 92 blocks between markers; nine consumers stay by hand | `A/arch3-report.md` |
| ARCH-4 | A rule the page recomputes has one definition: the page's JavaScript, which the build also runs through an embedded engine (`py_mini_racer`); one filter callback a page | `A/arch4-report.md` |
| ARCH-5 | 17 of 44 plot types are rows of a family skeleton in `GlyphMapper` | `A/arch5-report.md` |
| ARCH-6 | Test helpers live in `test/<x>_helpers.py` and `test/common_helpers.py`; none is written twice | `A/arch6-report.md` |
| ARCH-7 | The renderer is `dash_render.py` (guards and loader, 406 lines) plus 19 parts `dash_render_<name>.py`, run in one namespace | `A/arch7-report.md` |

Every anchor in the plan that gives a line number in `dash.ado`, `dash_parse.mata` or `dash_render.py` is stale (section 4).

## 2. Part by part

### 52-02: test speed and allowance

**The plan says**
- The everyday run is 284.6 s against a 300 s limit, about 15 s of room (`S/section-52-02`, lines 9 and 58).
- TS-1 cuts 30 s, raised to 45 s by P4-1, with an allowance of 9 s for WP-52 and 4 s for each later package (`S/index.md` P4-1, A-13; `U/PLAN.md:141`).  The section body and every outline still say 12 s and 6 s.
- The cuts depend on trial T-7's profile.

**Now true**
- The everyday run is 24,304 tests in 196 s (Python 3.14, 8 workers as `pyproject.toml` sets), about 104 s of room.  The served tests are out of the run.
- The whole-suite run (`test-all`) took 274 s at ARCH-5's close and 282 s to 327 s during ARCH-4, so its margin is thin.

**The update must decide**
- Whether the 45-second cut (TS-1) and T-7 are dropped.
- The allowance per package against the new room, and whether the allowance mechanism (TS-2) stays.
- Which run the limit is measured on (interpreter and worker count).
- Whether the whole-suite run needs its own rule.
- One figure for the allowance in place of the 12/6 s and 9/4 s texts.

### 52-03: new files, sibling loading, served-app emission

**The plan says**
- "dash is one Stata file, one Mata file and one Python file" (`S/section-52-03`, line 9).
- New families live in sibling files `dash_render_graph.py`, `dash_render_cmd.py`, `dash_render_extra.py` (PD-52.2), loaded by `_dash_load_sibling(stem)` into their own namespace, reaching the renderer through `host` and registering types with `_dash_register_types` (PD-52.3, A-5, TR-52-03.1 to .9).
- `_sibling_layer_lines` copies a sibling whole into the served app (PD-52.4, R2, TR-52-03.10 to .13).

**Now true**
- ARCH-1 chose no embedding route: the served application was suspended instead.  The hand-kept copy list (`_glyph_layer_lines`) is still in `dash_render_serve.py`; `A/served-revival.md` proposes the derived list for the return.
- The renderer already is a set of files `dash_render_<name>.py`, run in one namespace in the order of `_DASH_RENDER_PARTS`.  A part needs no `host` and no registry: a `map_<type>` method on `GlyphMapper` is found by the existing dispatch.
- **Name clash.**  `dash.ado` keys the loaded renderer on every `dash_render_*.py` beside it, and the loader, `dash.pkg`, `dash_setup`, lint and the release gate treat that pattern as "a part".  The plan's sibling names match it.
- A new part reaches the app text by the existing route (`_dash_source_of` reads the 20 files joined).  Whether a new part also needs entries in the hand-kept copy list was not verified.

**The update must decide**
- Whether a new family is a new part (a row in `_DASH_RENDER_PARTS`, with its place in the load order) or more functions in existing parts.  Either choice retires `_dash_load_sibling`, `_dash_register_types`, `host`, `_sibling_layer_lines`, A-5 and trial T-5.
- If separate sibling files are kept after all: other file names.
- Whether served emission (GW-2) is deferred while the application is suspended.
- The Stata and Mata side (`dash_graph.mata`, `_dash_graph.ado`, A-7) was not touched by the consolidation; only its anchors moved.

### 52-04: entry words and the `_dash_graph` skeleton

**The plan says**
- `_dash_plot` is about 1,400 inline lines (`dash.ado:10760-12158`) with lists kept in step in five places; "none of this is a callable unit today" (`S/section-52-04`, lines 25 and 101).
- Task 52-04-06 audits it; checkpoint 52-04-07 rules between route A (a private segment through `_dash_plot`) and route B (move a shared assembler out) (A-8).
- First words come from a hand Mata table `_dash_first_words()` (PD-52.6, A-1 to A-3).

**Now true**
- `_dash_plot` is 374 lines and calls 12 stages: `_dash_plot_split`, `_after_opts`, `_graph_checks`, `_axis_checks`, `_t_options`, `_fn_points`, `_validate`, `_by_panels`, `_saving_name`, `_gopts_json`, `_graph_json`, `_route` (each prefixed `_dash_plot_`).  `_dash_process_segment` is 361 lines with 8 `_dash_seg_*` stages.
- Stages hand locals over through `_dash_stg_put` and `_dash_stg_get`; `test/test_stage_interfaces.py` holds the rules.
- The graph-option list is one program, `_dash_gk_list`.
- A new option or plot type is a row in `tables/` plus a run of `scripts/gen_tables.py`.  After a row, six tests fail until the measurement, the help and four count pins are done (`A/arch3-report.md` section 5).

**The update must decide**
- Whether the audit and the two-route checkpoint are replaced by a choice among the existing stages.  Most of route B's "shared assembler" exists as `_dash_plot_gopts_json`, `_graph_json`, `_route`, `_by_panels` and `_saving_name`.
- Which stages `_dash_graph` calls, and how it obeys the stage-interface guard.
- Whether first words, family keys and family options go in `tables/` (new columns or a new table) or stay a hand Mata table, and whether `plot_types.tsv` stays the 44.

### 52-05: shape engine

**The plan says**
- The engine `_dash_agg_shapes` is Python; the saved page recounts with a new JavaScript `dash_agg_shapes` in `_FILTER_JS` (PD-52.9, PD-52.11).
- "Served pages recompute everything" in Python, through a hook in `ServerAppBuilder._generate_app_source_body` (D-52-05.i, TR-52-05.8).
- Click selection goes through `_wire_brush_callbacks`, `_BRUSH_JS`, `_linked_scatter_view` and `_brush_filter_views` (PD-52.10, A-10).
- Statistics come from the Python `_kpi_statistic` (D-52-05.c).

**Now true**
- A rule the page recomputes is written once, as the page's JavaScript; the build calls it through the engine (`_dash_js`, `_dash_js_map`, `_dash_js_on_models`).  A Python function with a page namesake must be registered as an engine pair (`test/test_js_twins.py`).  The plan's Python-and-JavaScript pair for shapes is exactly what ARCH-4 removed.
- One filter callback a page: `_dash_filter_callback`.
- The click-path names still exist; they are now in `dash_render_renderer.py` and `dash_render_filters.py`.
- The page functions have their own record (`scripts/arch/jsvec.py`).
- No served recompute is live.

**The update must decide**
- Write the shape rule once as page JavaScript with the build calling it through the engine (this rewrites SE-1, SE-5, D-52-05.c and the test plan), or ask for a ruling on an exception.
- Drop or defer D-52-05.i, TR-52-05.8 and the served tests.
- How the recount attaches to the single callback, and the page-size guard.
- Run trial T-6 again against the moved code.
- Which part holds the new code.

### 52-06 to 52-08: bar, hbar, dot, documents

**The plan says**
- A saved-page test for every type; served tests for `graph bar` with `over()` and for `graph dot`; a notebook test for `graph bar` (M15, PD-52.15).
- `test/test_graph_bar_served.py` and `test/test_gdot_served.py` are named as tests that run.
- Mappers `map_gbar`, `map_ghbar`, `map_gdot` are registered callables in the sibling.
- Tests "copy" another file's helper (52-07).
- Help and CHANGELOG say "in saved pages, served dashboards and notebooks" (`S/section-52-08`, line 442).
- R9: pins are flipped, never deleted.

**Now true**
- A file named `test_<x>_served.py` is listed whole as served and is not collected, and no agent runs with the served switch on.  The plan's two served tests would never run, so AC-52-06.6 and AC-52-07.7 cannot be met as written.
- The mapper pattern is a family skeleton with a row table (`_map_fit` and `_FIT_ROWS`, `_map_fitci`, `_map_pc_arrow`, `_map_range_point`), with per-family tests and a row per type.
- No test file reads another test file and no helper is written twice (`test/test_helper_modules.py`).  The renderer's text is read through `common_helpers._render_text`; a renderer class's text through `dr._dash_source_of`.
- The function map stays keyed on every function (ruling of 03dec2026).  When behaviour changes, the existing test is rewritten, not joined by a new one (ruling of 03dec2026).
- Tests retire by the protocol of `A/PLAN.md` section 5.

**The update must decide**
- M15 and PD-52.15 restated: a saved-page test for every type, and what else (notebook, browser) while the served application is suspended; what becomes of each outline's served subset.
- Whether `gbar`, `ghbar` and `gdot` (and WP-53's box types) are rows of one skeleton.
- Every "copy its helper" becomes a helper module.
- Whether R9 yields to the retirement protocol.
- Help and CHANGELOG wording without "served dashboards".

### Index and outlines (WP-53 to WP-60)

**The plan says** (`S/index.md` and the outlines)
- PD-52.2 to .4 and R2 (siblings and served emission); PD-52.10 and .11 (click; "served page: recomputed in Python"); PD-52.13 (allowance); PD-52.15 (tests).
- The Interfaces table places `_dash_load_sibling`, `_dash_register_types`, `ServerAppBuilder._sibling_layer_lines` and `_dash_limits` in `dash_render.py`.
- Outlines: TR-53.4, TR-53.5, TR-53.8; TR-54.1, TR-54.2, TR-54.6; TR-55.5, TR-55.8; TR-58.7, Q-58.5; WP-59 and WP-60's served rows.  Every outline has a served subset and a "6 s" allowance.

**Now true**
- As above.  One namespace removes the cross-file problem of Q-58.5 if families are parts.  Anything recounted after a move is page JavaScript run by the engine.  There is no served worker.

**The update must decide**
- Rewrite PD-52.2 to .4, .9 to .11, .13, .15, R2, R3, R6, A-5, A-8, A-16, A-18 and the "Where" column of the Interfaces table.
- For each outline: the file route, "computed in Python" against page JavaScript, and the served subset.
- Add the consolidation's guards to R6: stage interfaces, the tables, helper modules, `_DASH_RENDER_PARTS`, engine pairs.

### Proof for existing commands

**The plan says**
- R10 is proven by a replay test over `bar` and `dot` fixtures and by "existing tests unchanged".  The plan never mentions the output record.

**Now true**
- The every-commit check (`arch-check-fast`): 186 entries under both Bokeh versions plus the page functions, about 28 s.
- The full check (`arch-check`): 1,002 model entries under both versions, the page functions and 1,264 Stata units, about 8 minutes on this machine at ARCH-7's close.
- The pictures (`arch-check-pixels`): 338 pages, about 10 minutes.
- Baselines are under `scripts/arch/baseline/`; a change to one is logged in `A/BASELINE-CHANGES.md`.

**The update must decide**
- The every-commit check in each section's verify step and the full check at each batch end.
- What is allowed to differ, stated before the work starts (52-05 adds page script; 52-04 changes the refusal of `dash graph bar`).
- Whether the new types join the record's inputs.
- Whether the R10 replay test is still needed beside the record.

## 3. Other contradictions

1. **Scope.**  `U/PRD.md` (lines 15, 42-43, 127) and `U/PLAN.md` (lines 7, 24, 29) promise every type in served dashboards.  The served application is refused.  The PRD needs a ruling on scope while it is suspended.
2. **A new dependency.**  PD-52.4 and TR-52-03.9 limit new code to the standard library, numpy and bokeh.  The build now needs `py_mini_racer`, which `dash_setup` installs.
3. **Commands.**  The plan's commands name 8 workers and line numbers in the Makefile that have moved; the whole-suite script now allows 12 processes.
4. **Planning files and tests.**  No test may open a file under `.ultraplan` (`A/FOLLOW-UPS.md` section 1).  52-02's allowance file names a timing file there; that name must stay a recorded string.
5. **Closed file lists.**  R6 and TR-52-03.19 name lists that ARCH-7 lengthened by the 19 parts (`dash.pkg`, lint, the installed-layout tests) and ARCH-1 by `test/served_suspended.json`.
6. **Time per command.**  `dash scatter` in a Stata session was measured at 0.106 to 0.119 s at ARCH-4 (0.106 s at the baseline) and was not measured again.  Any per-command budget in WP-52 starts from that.
7. **Open from ARCH-1.**  117 served-only comparisons have no saved-page half (`A/arch1-report.md` section 6b).  It matters only if M15 is re-defined.

## 4. Stale line anchors

`dash.ado` is 18,366 lines, `dash_parse.mata` 17,318 and `dash_render.py` 406.  Every `file:line` anchor to these three in the plan is stale:

- `U/DISCOVERY.md` lines 12 and 148 (the files' line counts).
- `S/index.md` line 104 (`dash.ado:94-218`); A-8 ("about 1,400 lines").
- `S/section-52-01`: lines 92, 101, 105, 109, 111, 115, 208, 355, 425.
- `S/section-52-03`: lines 22, 23, 28, 56, 66, 74, 76, 88, 90, 115, 168, 202, 315, 355, 386, 397, and E5.
- `S/section-52-04`: lines 9, 25, 30, 34, 39, 57, 74, 88, 90, 99, 101, 103, 160, 169, 170, 191, 195, 203, 224, 256, 288, 370, 381, 407, 442, 477, 520.
- `S/section-52-05`: lines 9, 57, 73, 76-77, 90, 100, 119, 153, 166, 181, 192, 226, 286, 563, 565.
- `S/section-52-06`: lines 114, 141, 143, 470.
- `S/section-52-07`: lines 9, 25, 59, 61, 78, 80, 94.
- `S/section-52-08`: lines 150 and 440 (`_DASH_VERSION` is now in `dash_render_serve.py`).
- `U/RESEARCH.md` (15 anchors) and `U/research/codebase.md` (68 anchors).

The outlines for WP-53 to WP-60 hold no anchors to the three files.

To find where a name is now: `grep -n "<name>" dash.ado dash_parse.mata dash_render*.py`, or `scripts/render_parts.py` for the renderer's files.

## 5. Tools the consolidation leaves for WP-52

| Need | Tool |
|---|---|
| Prove today's commands are unchanged | `scripts/arch/record.py` and the `arch-check` targets |
| Add an option or a plot type | a row in `tables/`, then `scripts/gen_tables.py` |
| Read the renderer's source in a script or test | `scripts/render_parts.py`; `test/common_helpers.py` |
| Run one part's tests | `scripts/render_parts.py --tests <part>` |
| Find a name the plan cites that has gone | `scripts/arch/names.py` and `A/names-moved.md` |
| Measure size and guard metrics | `scripts/arch/metrics.py` |
| Bring the served application back | `A/served-revival.md` |

## 6. Not verified

- Whether a new part needs entries in the served app's hand-kept copy list.
- Whether the brush script is still assembled by marker slices as the plan describes.
- Where the page-script digest pins the plan cites in `test/test_served_resources.py` now live.
- The closed file lists of `U/research/codebase.md` section 3.10 were not re-read item by item.
