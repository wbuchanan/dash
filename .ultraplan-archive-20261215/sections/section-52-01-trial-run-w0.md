# Section 52-01: W0 and the trial runs

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

> Read `index.md`, "Update of 03dec2026", first, then "Phase 4 review (24nov2026)": they amend this file where they differ.

> Part of: WP-52 (Groundwork; `graph bar`, `hbar`, `graph dot`) · Items: W0, T-1..T-6, T-8 (T-7 withdrawn, A-27) · Risk: red · Batch: 52.0 · Depends on: -- · Blocks: 52-03 .. 52-08 · Tasks: 16, 2 commits · Case-id prefix: Q5201 (no case; S00's Q5200-1 comes from the template)

## Overview

**What is missing today.** WP-52 has no truth script and no CHANGELOG heading. Nothing of Stata's `graph bar`, `graph hbar` or `graph dot` has been measured for dash: not the spellings Stata accepts, not the option lists, not the geometry.

**What is unknown today.** The index's design rests on seven things nobody has run: whether a category axis can be a numeric axis with labelled ticks (PD-52.8), and whether a page-script function called from the build can return the table a bar graph needs, and how long that takes (A-32); whether the image-pair and SVG-truth tools read a graph that is not a twoway graph; Stata's own words for the entry and for refused overlays (M2, PD-52.17); the families' option tables and default geometry (PD-52.7); whether an installed dash loads a new renderer part, and where a new `_*.ado` file and a new Mata file install and how they are found (A-28, A-7); whether a click on a bar can reach the page's selection in both Bokeh versions (PD-52.10, A-10); and how many bar shapes a page can hold before it opens slowly (PD-52.12, A-12). [C §10], [S §D] and [B §15] list each as not determined.

**After this section.** W0 is committed: the output record's every-commit check (`make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14`) was recorded passing at the base; `test/test_wp52_truth.cscript` is made from the template and registered in the default certification tier; `## 0.2.0, unreleased` is open in CHANGELOG.md with `### New in WP-52`. The measured tables are committed as fixtures written by `scripts/extract_graph_family_truth.do`. The answers are in `.ultraplan/research/trial-run-52.md` in a fixed table; each answer that contradicts the index is a proposed amendment `A-n`; the maintainer has ruled on every amendment before batch 52.1 starts.

**What the 03dec2026 update removed from this section.** Trial T-7 (the everyday run's profile) and its hand-off files (A-27). The Python half of T-5 as it was (a sibling loader and a served copy; A-28, A-25): it is replaced by a smaller trial of a new renderer part on an installed layout. Every hygiene, pin and fixture-shape test W0 used to write or edit (A-26): `test/test_cscript_hygiene.py`, `test/test_cert_shards.py`, `test/test_cert_verdict.py`, `test/test_fixtures_are_committed.py`, `test/test_tracking_documents.py`, `test/test_pkg_metadata.py` and `test/test_no_orphans.py` no longer exist, and `test/test_graph_family_truth.py` is not written.

**Test order and commit rule.** W0 and the trial runs are not items that change dash: there is no failing-test-first step (BRIEF "Failing test first" applies from 52-03 on). Two commits: W0's files `(WP-52 W0)`; the measured fixtures and their extract script `(WP-52 T-4)`. The trial record `.ultraplan/research/trial-run-52.md` is written on disk and is not committed: the plan folder is untracked (A-35; see Notes, "Needs a ruling"). Trial scripts, pages and screenshots never enter git, except the image pairs T-2 keeps as its evidence under `docs/bugs/pairs/` only if the maintainer asks for them.

### Section decisions (binding on the executor)

- **D-52-01.a Where things live.** Throwaway scripts: `<scratch>/trial52/`. Run folder `<T>` = `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial52/<yyyymmdd-hhmm>/`, outside the repository, so the maintainer can open pages and pairs after the session ends; WE.7 removes it. Committed: `test/test_wp52_truth.cscript`, `test/run_all_cscripts.do`, `CHANGELOG.md`, `scripts/extract_graph_family_truth.do` and the four fixtures of "Stata truth". Written, not committed (A-35): `.ultraplan/research/trial-run-52.md`.
- **D-52-01.b One Stata at a time, through the slot.** Every Stata run of this section is `sh scripts/stata_slot.sh <dir> <file>.do` (CLAUDE.md rule 9); the do-file's first lines are `global dash_nobrowser 1` and `adopath ++ "<repo>"` (T-5's do-file is the one exception to the second line: it runs the installed copy, TR-52-01.12). No pystata, no notebook kernel in this section. No run starts while `pgrep -fl 'stata-mp|run_cert_suite|run_all_tests|-m pytest'` prints anything (one heavy job at a time). No do-file contains `set ... , permanently`, `graph set` or `set scheme`; a scheme is chosen with the command's own `scheme()` option.
- **D-52-01.c Probes record an effect, not only a return code.** A prefix of an option name can be taken as another option and return 0. Every option probe therefore records three things: the return code, the first line Stata printed, and, for an accepted spelling, whether the exported SVG differs from the same command without the option (byte comparison after `graph export ..., as(svg)`); a flag option whose SVG never differs is recorded `effect: "unseen"` and its minimum spelling is taken from the refusal boundary alone and marked `"by_rc_only": true`.
- **D-52-01.d Minimum spelling rule.** For a name of n letters, the probe tries every prefix of length 1..n, bare and with its value. The minimum spelling is the shortest prefix p such that p and every longer prefix are accepted with the same effect as the full name. A shorter prefix that is accepted with a different effect is recorded in `clashes` with the option it resolved to (or `"unknown"`). Lower case only (BRIEF "Banned").
- **D-52-01.e The candidate list.** The names probed on each family are the union of: (1) every option and sub-option name printed in [S] A.1 and A.2; (2) every `{opt ...}`/`{opth ...}`/`{cmdab:...}` name in Stata's own `graph_bar.sthlp`, `graph_dot.sthlp`, `blabel_option.sthlp`, `cat_axis_label_options.sthlp`, `cat_axis_line_options.sthlp`, found with `findfile` and read by a Python reader inside the extract script; (3) every option name in `test/fixtures/unknown_option_truth.json` (twoway's options: the keys of its `probes` object, read 03dec2026; its other keys are `_meta`, `orders` and `types`), so that a twoway option `graph bar` refuses is recorded with Stata's refusal line.
- **D-52-01.f Geometry is stored as ratios.** Lengths read from an SVG are stored in px and as a ratio: to the plot region's width (or height for hbar and dot) and, for gaps, to the bar's own width, so that they can be set against the scheme's `bar_gap 0pct`, `bar_groupgap 67pct`, `bar_supgroupgap 200pct`, `bar_outergap 20pct` ([S] A.1) and reused at any graph size.
- **D-52-01.g Results format.** `.ultraplan/research/trial-run-52.md` has exactly: a header line (date, base sha, `<T>`, and the words `removed at WE.7`); `## Environment` (table `| Item | Value |`: Stata version and born date, both Python and Bokeh versions, the version of the engine package `py_mini_racer` under each Python, Chrome version, and the row `arch-check-fast at the base` with `passed` and its seconds); `## Answers` (table `| T | Question | Method | Observed | Answer | Index |`, one row per trial in the order T-1, T-1b, T-2, T-3, T-4, T-5, T-6, T-8; the id T-7 is not reused; Observed is the verbatim line(s), at most 300 characters, in backticks; Index is `agrees` or `differs: A-<n>`); `## Measured tables` (one sub-heading per fixture: its path, its row counts, and the ten rows 52-04 to 52-07 will need first); `## Proposed amendments` (`- **A-<n> (T-<k>).** The index says "<quote>" (<id>); the trial shows "<observed>"; proposed: "<new text>".`; the numbers follow the index's last, A-36); `## Files` (each file of `<T>` with its size). No test opens this file or any other under `.ultraplan` (HANDOVER section 3, item 4): what a later test needs from the trials is in the four fixtures.
- **D-52-01.h** withdrawn (A-27): this section makes no whole-suite run.
- **D-52-01.i T-1's pass rule.** The numeric route of PD-52.8 stands if all five hold on Bokeh 3.8 and 3.9: (1) every bar's left and right edge is within D89 (2% of the graph's width, or 2 px) of Stata's in an image pair of the same size; (2) one, two and three rows of category labels (one per `over()`) are drawn under the axis at Stata's places within D89; (3) no numeric tick, grid line or minor tick appears on the category axis; (4) after a zoom, a pan and a reset the labels are still at their bars; (5) a script run in the saved page can move the tick positions and labels in place (the trial sets the ticker's `ticks` and the axis's `major_label_overrides` from the browser and reads the redrawn labels back). If any fails and cannot be mended inside the new part `dash_render_graph.py` (no edit to an existing axis function), T-1 lists every existing function that raised or drew wrongly under a `FactorRange` and proposes the amendment.
- **D-52-01.j T-8's proposed rule.** `bar_shapes` = the largest tested count, rounded down to one significant figure, whose median page-open time is no more than 1.0 s above the 100-shape page's on both Bokeh versions. The number and the rule are proposals set beside A-12's starting figure of 5,000; the maintainer sets the threshold at the checkpoint (M12 says "measured", not how), and 52-06 measures it again on real `graph bar` pages (A-12).
- **D-52-01.k Scratch copies of the renderer.** T-1b and T-5 need a renderer with one more part. Neither edits the repository: each works on a copy of `dash_render.py` and of every `dash_render_*.py` under `<T>`, in which the line `    "trial52",` is added to the tuple `_DASH_RENDER_PARTS` after the line `    "glyphs",` (the place A-28 gives a new family part: after `glyphs`, before `axes`), and a throwaway `dash_render_trial52.py` is put beside them. The throwaway file never exists in the repository.

## Risk: [red] -- every later section codes against these answers

**Why.** 52-03 to 52-07 are built on PD-52.7, .8, .10 and .12 and on A-28 and A-32. A wrong premise found after 52-05 (the shape engine) would undo the category axis, the click path or the one-definition rule for shapes.

**Risk factors.**
1. Thousands of `graph bar` probes in one batch session; a hang (a modal state cannot occur in the console binary, a runaway loop can) blocks a Stata slot.
2. A probe that reads only the return code records a wrong minimum spelling.
3. W0 edits the certification runner and the shard table through which every certification script runs.
4. A dash call in a trial do-file could open the browser.
5. `_dash_graph.ado` would install to `PLUS/_/`, not `PLUS/d/` (Stata files a package's files by first letter; `_dash_skip.ado` is the precedent to check): a lookup "beside `dash.ado`" may miss it.
6. T-5 moves `PLUS` and the ado-path for one Stata session.
7. The engine is one a process, keyed on the renderer files' paths, sizes and times (`_dash_js_shared`, dash_render_engine.py): a trial that edits a scratch part between calls in one process could time a stale library.

**Mitigation.**
1. The extract script runs in parts (`GF_ONLY=W|O|G`), prints `GF <part> <i>/<n>` every 200 probes, and every probe is `capture noisily` with `nodraw` where no SVG is needed; `scripts/stata_slot.sh` holds one slot only.
2. D-52-01.c and D-52-01.d.
3. `scripts/cert_shards.py check` after the edit (52-01-02's verify) and S00 run through the slot (52-01-04).
4. D-52-01.b's first line; every dash call in a trial do-file carries `saving()`.
5. T-5 lists the installed tree and records where each of the three new file kinds lands.
6. T-5's do-file follows `scripts/release_gate.do`: it holds `c(sysdir_plus)` and `$S_ADO` in locals first and puts both back in its last lines; every step between is `capture noisily`; nothing is set permanently, and a batch session ends with its do-file.
7. Each timing of T-1b is a fresh interpreter process per scratch copy; the scratch part is not edited between calls.

## Dependencies

- **Depends on:** nothing. Branch `wp52` is cut from local main (`a744871a` or later). The plan folder `.ultraplan/` is untracked and is neither committed nor checked by this section (A-35).
- **Blocks:** 52-03 (T-5), 52-04 (T-3, T-4 options), 52-05 (T-1, T-1b, T-2, T-6), 52-06 (T-4, T-8), 52-07 (T-4), 52-08. Section 52-02 is retired (A-27) and waits on nothing here.
- **Parallel batch:** none; 52.0 runs in the main checkout on branch `wp52`, no worktree (index, batch table).

## Evidence

Names and files re-read at `a744871a` (03dec2026). No line numbers are given: find a name with `grep -n "<name>" dash.ado dash_parse.mata dash_render*.py tables/* scripts/gen_tables.py`.

**W0's frame.** WP-51's W0 is the model. `test/templates/wp_truth_template.cscript` holds `@@WP@@` for the number, S00's one case `Q@@WP@@00-1`, the marker line `* ==== append new blocks above this line ====` and the closing text `test_wp@@WP@@_truth: ALL CHECKS PASSED`.

The runner, `test/run_all_cscripts.do`: blocks are numbered in comments; `// 86. test_wp51_truth.cscript` is the model block; the last three are `// 88. test_served_suspended.cscript`, `// 89. test_qualifier_basic.cscript` and `// 90. test_option_validation_basic.cscript`, then `// Summary`. The shard table (between the `shards: begin` and `shards: end` comments) has 89 rows; its row for the model is `test_wp51_truth.cscript 16.2 0  2 1 3 5 6 6 8`. Under it are `local _cert_release ...` (the closed work packages' truth scripts; it must NOT gain wp52 until WE.5) and `local _cert_suspended ...` (the five served scripts). The block-seconds block (between `block seconds: begin` and `block seconds: end`) ends with `// secs test_wp51_truth.cscript S00 1 S03 15 S04 1`. `scripts/cert_shards.py add <script>` refuses a script the runner does not register (`... is not a script the runner runs (register its block first)`), prints `cert_shards: added <script> at 1.0 s and placed the table's <n> scripts again`, and does not write the `// secs` line (WP-51 IA-51-01.1); `scripts/cert_shards.py check` prints each problem and exits 1, or exits 0.

No test reads the runner's count of scripts, the shard table or the truth scripts' block heads any more (the three files that did were deleted under U-2). Block heads stay a convention of merge rule R1 (`S<MM> <item>: <what>`); nothing checks them.

CHANGELOG.md: the newest release heading is `## 0.1.0, 19nov2026`; `### New in WP-51` is under it; no `## 0.2.0` exists. Two test files still read CHANGELOG.md today: `test/test_version_floor.py` (the flattened text, for the Python floor's statement) and `test/test_help_claims_notebooks.py` (the WP-51 heading). 52-01-03 runs both after the edit; A-22's fallback applies only if one refuses the new heading.

**The output record (A-33).** The Makefile's `arch-check-fast` target runs `scripts/arch/record.py check --set fast` under each interpreter of `ARCH_PYTHONS` (`/opt/homebrew/bin/python3.14`, `/opt/anaconda3/bin/python3`) and then `scripts.arch.jsvec check` (the page script's functions on their recorded inputs). The index gives it as 186 entries and about 28 s. Nothing W0 commits touches a file the record reads; its verify runs the check all the same (A-33).

**The entry today (T-3).** `_dash_prefix_word()` (dash_parse.mata):

```
w = (ustrregexm(st_local("0"), "^[a-zA-Z][a-zA-Z0-9_]*") ? ustrregexs(0) : "")
if (!anyof(("twoway", "tw", "two", "twow", "twowa", "graph", "gr",
            "gra", "grap"), strlower(w))) w = ""
st_local("_pf_word", w)
```

and `dash.ado`, in the program `dash` straight after `mata: _dash_prefix_word()`, prints `<word> is not a twoway plot type` and exits 198. The list holds `gra` and `grap`, while WP-51 measured that Stata takes `gr` and `graph` only ([C §1]; `dash_magic.py` `_GRAPH_WORDS = frozenset({"gr", "graph"})`). T-3 re-measures the four spellings before `bar`, `hbar` and `dot`; `_dash_prefix_word`'s list is corrected only by a ruling after T-3 (A-4). [S] A.1 gives `gr:aph bar` and `gr:aph hbar`; it gives no shortening of `bar`, `hbar` or `dot`, and no overlay refusal text. From 52-04 on the first words are rows of `tables/first_words.tsv` written out by `scripts/gen_tables.py` (A-30); T-3's fixture is the measured source of that table's `minimum` columns.

**Measured so far ([S] A.9, batch run, auto data), to re-measure:** `graph bar` alone -> `graph specification required` r(198); `graph bar make` -> r(109); `over(nosuch)` -> r(111); `(foo) price` -> `(foo) invalid statistic` r(198); `[iw=]` -> `iweights not allowed` r(101); `(meanci) ... [pw=]` -> r(198); four `over()` -> `may not specify more than 3 over() options` r(198); two yvars and three `over()` -> r(198); `option junk not allowed` r(198); `graph hbar price if price<0` -> `no observations` r(2000).

**The category axis (T-1).** `DashRenderer._make_figure_body(self, graph_spec, source, facet_view=None, rescale=frozenset())` (dash_render_renderer.py) reads `xvar`/`yvar` from the first plot layer and builds numeric ranges; `FactorRange` and `TapTool` have no hit in `dash_render.py` or any `dash_render_*.py` (grep, 03dec2026). Labelled ticks at fixed positions exist: `FixedTicker` in dash_render_axes.py, and `major_label_overrides` is used in dash_render_by.py. `_dash_limit_ranges_to_primary` (dash_render_renderer.py) and the tick generators assume numbers ([C §9]). [B §1]: a FactorRange puts factor i at `0.5 + i*(1 + factor_padding)`, the gap between groups is `group_padding` synthetic units (not a share of bar width), an unknown factor is silently not drawn, and a duplicate factor throws in the browser.

**A page function called from the build (T-1b, A-32).** `_dash_js(name, *args, arrays="list")` (dash_render_core.py) calls the page's function `name` in the engine and returns its result as Python; `_dash_js_map` and `_dash_js_on_models` (dash_render_engine.py) are its siblings. The engine's library is cut from the renderer namespace's script blocks by `_dash_js_blocks(ns)` (dash_render_engine.py): every module-level string whose name starts `_` and ends `_JS` and which holds a header `function dash_<name>(`, unless it is contained in a longer block. So a part that defines such a string adds its functions to the library without any registration. The head comment of dash_render_engine.py gives a call's crossing cost as about 0.1 ms "whatever it computes" (measured 01dec2026) and the heap stop `_DASH_JS_HARD_LIMIT` (a call too large fails as a dash error, not a crash). The page's statistics are `dash_kpi_moments(vals, ws, kind)` and `dash_kpi_of(col, wcol, qset, rids, stat, unitkind, wkind)`, both inside `_FILTER_JS` (dash_render_filters.py). Not measured anywhere: a call that returns a table of shapes with a list of member row ids per shape, and whether a function in a block of its own can call `dash_kpi_of` (which lives in `_FILTER_JS`'s block).

**The pair and SVG tools (T-2).** `scripts/corpus/pairs.py`: a spec row has `twoway` (the Stata command), optional `dash` (default `extract.to_dash(r["twoway"])`, which strips a twoway prefix and writes `dash <rest>`; `to_dash` is in scripts/corpus/extract.py), `kind`, and `keys` (objects found by the colour magenta or cyan); its options are `--spec`, `--out`, `--only`, `--stata-only`, `--chrome-only`, `--measure-only`. The Stata half runs the row's command, then exports `<id>-twoway.svg` and a big PNG. `scripts/corpus/twoway_run.py` runs corpus examples and refuses pairs whose commands "differ beyond twoway/dash" (D57, `invalid_pairs`). `test/cert_svg.do` offers `cert_svg_export`, `cert_svg_texts`, `cert_svg_has_text`, `cert_svg_fills`, `cert_svg_extent`, `cert_graph_scale` over `scripts/svg_truth.py`, whose readers include `svg_texts`, `svg_fills`, `svg_rects`, `svg_lines`, `svg_plotregion`, `svg_axis_reading`, `svg_axis_extent`, `svg_marker_fills` and `normalise_text`. All were written for twoway's SVG; none was run on a `graph bar` SVG.

**Loading and installing (T-5).** The renderer is `dash_render.py` (guards and loader) plus the parts its tuple names:

```
_DASH_RENDER_PARTS = (
    "engine", "core", "formats", "statistics", "options", "scheme", "glyphs",
    "axes", "text", "legend", "by", "layout", "key", "filters", "expression",
    "renderer", "notebook", "serve", "main",
)
```

(nineteen names, one per line in the file). `_dash_render_files()` gives the paths `dash_render_<name>.py` beside `dash_render.py`; `_dash_render_load(ns)` runs each part's compiled code in the one namespace, in that order; `_dash_render_part_code(path)` keeps compiled parts in `sys._dash_part_code`, keyed `(path, real path, SHA-256 of the bytes)`. `_dash_xm_load` (dash.ado) finds `dash_render.py` beside `dash.ado` (`findfile dash.ado`), else through `_dash_find_render` (`findfile dash_render.py`, then beside `dash.ado`), and keys the loaded renderer on the path, size and time of `dash_render.py` and of every `dash_render_*.py` beside it. `dash_setup_lib.py`'s `render_files(path)` reads the tuple from the text. `dash.pkg` has one `f` line per part, and `f _dash_skip.ado`. Installed layout (test/test_installed_layout.py's head comment, measured): `PLUS/d/dash.ado dash.sthlp dash_parse.mata dash_setup.ado ...`, `PLUS/py/dash_render.py`, `PLUS/py/dash_setup_lib.py`. `scripts/release_gate.do` is the model of an install into a scratch `PLUS`: it holds `c(sysdir_plus)` and `$S_ADO`, runs `sysdir set PLUS "<work>/plus/"`, `net from "<src>"`, `net install dash, replace`, sets `S_ADO` to `BASE;SITE;PLUS`, checks each shipped file with `findfile`, and puts both back; `scripts/run_release_gate.sh` stages `<src>` as exactly `dash.pkg`'s `f` lines plus `dash.pkg` and `stata.toc`. The Stata and Mata side was not touched by the consolidation (HANDOVER, 52-03): `_dash_require_mata` (dash.ado) names every Mata function dash.ado calls; where `_dash_graph.ado` and `dash_graph.mata` would install and how they are found is A-7's open measurement.

**The selection path (T-6).** `DashRenderer._linked_scatter_view`, `_brush_filter_views` and `_wire_brush_callbacks` are in dash_render_renderer.py; `_BRUSH_JS`, `_FILTER_JS` and `_dash_filter_callback` in dash_render_filters.py; `_ROW_ID_COLUMN = _DASH_RP + "_row__"` in dash_render_core.py. Read 03dec2026:

- Graphs in `link()` draw from one shared source, "whose selection IS the link" (`_linked_scatter_view`'s docstring).
- `_wire_brush_callbacks(self, kpis)` attaches one `CustomJS` to `selected` `indices` of each brushable source. Its docstring names the `update(brush|both)` KPI cards, but it wires two more things: under `brush(filter)` every view of a link group (`_brush_filter_views`), and **histogram bars**: `GlyphMapper.map_histogram` (dash_render_glyphs.py) puts the column `<prefix>_bin_rows` (the row ids each bar counts, from `_dash_hist_bin_rows`) on the bars' source and marks the renderer `_dash_bin_raw = <the layer's own source>`; the first branch of `_BRUSH_JS` unions the selected bars' ids and writes `raw_source.selected.indices`. With no brush card and no `brush(filter)`, only bars over a link group's source (`_dash_link_source`) are wired. So a bar-to-rows route exists today, through `_wire_brush_callbacks`, for box and lasso selection on histogram bars; A-10's "`_wire_brush_callbacks` is the KPI callback and is not the target" is narrower than the code (IA-52-01.1).
- The brush script is still assembled by marker slices (HANDOVER section 6 listed this as not verified): `code = 'const ROW_ID = ...' + 'const kpi_config = JSON.parse(kpi_config_json);' + _DASH_FMT_JS + _helpers + _pctl + _BRUSH_JS`, where `_helpers` is `_FILTER_JS` from the text `// ---- KPI recompute, shared by` up to `dash_apply_kpis(new_data,` and `_pctl` is `_FILTER_JS` from `function dash_pctl(` up to `// Stata's kernels ([R] kdensity)`. T-6 confirms this at its base and records the four marker texts, because 52-05's additions to the page script must not fall inside a slice or move a marker.
- A page has one filter callback, `_dash_filter_callback(source)`, whose code is `_FILTER_JS`.
- The figure's tools are `_DASH_FIGURE_TOOLS` (dash_render_renderer.py), which starts `pan,wheel_zoom,box_zoom,box_select,lasso_select,`; there is no tap tool.
- `GlyphMapper._agg_member_ids(source, view)` (dash_render_glyphs.py) gives the row ids behind an aggregated renderer.

[B §0.3]: Quad/VBar/HBar answer tap, hover and box select, not lasso or polygon select; [B §10]: listen on `source.selected` `indices`, which catches tap and box alike; the contents of a TapTool callback's `cb_data` were not re-read in Bokeh's source ([B §15]).

**Limits (T-8).** `_dash_limit_table` (dash.ado) holds ten `key=default,ceiling` rows (`graphs=100,1000` .. `table_rows=1000,100000`); each refuses or truncates today; `_dash_limits(build_options)` is in dash_render_core.py. Soft caps are a second local and a second dict, not rows of this table, and `bar_shapes` starts at 5,000 (A-12). The saved page is `file_html(..., INLINE)` (dash_render_renderer.py's comment "Everything in it is inline"). [B §12] estimates 5,000 to 10,000 bars as comfortable, "estimates with no source".

### Tests that pin today's behaviour

None is rewritten by this section. The count pins and the block reader the 24nov2026 text moved no longer exist (A-26).

## User stories

- **US-52-01.1** As the maintainer, I want the design's open questions measured on this machine before any code is written, so that no section is built on a guess.
- **US-52-01.2** As a section author, I want WP-52's truth script, CHANGELOG heading and measured option tables in place, so that my section appends its block and reads its table without touching the frame.
- **US-52-01.3** As a Stata user with existing code (PRD §3), I want dash to accept exactly the spellings and options Stata accepts for `graph bar`, `graph hbar` and `graph dot`, so that my lines run unchanged; that starts with measuring them.

## Business requirements

- **BR-52-01.1** `test/test_wp52_truth.cscript` exists, equals the template with `@@WP@@` replaced by `52`, runs in the default certification tier, and its S00 case passes.
- **BR-52-01.2** withdrawn (A-26): no test checks a block head; R1's head form is a convention.
- **BR-52-01.3** CHANGELOG.md has a `0.2.0` release heading with `### New in WP-52` and one lead sentence.
- **BR-52-01.4** Every question T-1, T-1b, T-2 to T-6 and T-8 has one recorded answer from a run on this machine; every answer that differs from the index is a proposed amendment; every amendment carries the maintainer's ruling before batch 52.1.
- **BR-52-01.5** For each of `graph bar`, `graph hbar`, `graph dot`: every option Stata accepts is in a committed fixture with its minimum spelling, whether it takes a value, and Stata's refusal line and return code for a wrong form (M5, M7).
- **BR-52-01.6** The default geometry of the three families (bar width, each gap, label places, the dot chart's guide lines) is in a committed fixture read from Stata's own exported graphs.
- **BR-52-01.7** No trial opens a browser window, starts a web server, changes a persistent Stata setting or leaves a file in the repository other than those named in D-52-01.a.
- **BR-52-01.8** Today's commands draw as before W0: the output record's every-commit check passes at the base and after each of the two commits (A-33).

## Technical requirements

- **TR-52-01.1 (W0) The script.** `sed 's/@@WP@@/52/g' test/templates/wp_truth_template.cscript > test/test_wp52_truth.cscript`; nothing else is edited in it.
- **TR-52-01.2 (W0) The runner.** In test/run_all_cscripts.do, after the block `// 90. test_option_validation_basic.cscript` and before `// Summary`, add `// 91. test_wp52_truth.cscript (WP-52: the one certification script for every Stata-measured answer WP-52's sections need; S00's scaffold and one block per item, above its "append new blocks above this line" marker -- .ultraplan/sections/index.md PD-52.14).  It runs whole in the one shard its row names (scripts/cert_shards.py's split rule).`, then the body of block 86 (from its `// ------` rule to the line before `// 87. test_notebook.cscript`) with every `test_wp51_truth.cscript` replaced by `test_wp52_truth.cscript`. Then `/opt/homebrew/bin/python3.14 scripts/cert_shards.py add test_wp52_truth.cscript` (expected `cert_shards: added test_wp52_truth.cscript at 1.0 s and placed the table's 90 scripts again`: 89 rows today and this one), and add `// secs test_wp52_truth.cscript S00 1` after the `// secs test_wp51_truth.cscript ...` line. `_cert_release` and `_cert_suspended` are not edited (the script joins `_cert_release` at WE.5).
- **TR-52-01.3** withdrawn (A-26): the three count pins' test files were deleted; nothing is moved.
- **TR-52-01.4** withdrawn (A-26): the block reader's test file was deleted; `_W52_HEAD`, `WP52_ITEMS` and `_WP_OWN` are not written.
- **TR-52-01.5 (W0) CHANGELOG.** Above `## 0.1.0, 19nov2026` add `## 0.2.0, unreleased`, a blank line, `### New in WP-52`, a blank line, `Stata's graph bar, graph hbar and graph dot, drawn by dash in saved pages and notebooks: dash graph bar, dash hbar, dash graph dot.`, a blank line (A-22; wording "saved pages and notebooks" per A-25). Then run the two test files that read CHANGELOG.md today (Evidence). If one fails because of the new top heading, do not change the test: move `### New in WP-52` and its lead sentence to be the first `### ` list under `## 0.1.0, 19nov2026`, rerun, and record the failing node id and its message as amendment material (A-22's fallback).
- **TR-52-01.6 (T-3) Words.** Part `W` of `scripts/extract_graph_family_truth.do` runs, on `sysuse auto`, each row below with `capture noisily ... , nodraw` and records `{"cmd", "rc", "line"}` (line = the first non-blank line Stata printed, read from the log between `##GF BEGIN <id>` and `##GF RC <id> <rc>` markers by the script's Python reader):
  1. `<g> bar price, over(rep78)` for `<g>` in `g gr gra grap graph`; the same before `hbar` and `dot`; and `<g> twoway scatter mpg weight` as the control (WP-51 measured `gr` and `graph` only).
  2. `graph <w> price, over(rep78)` for every prefix `<w>` of `bar` (`b ba bar`), of `hbar` (`h hb hba hbar`) and of `dot` (`d do dot`).
  3. Overlays: `graph bar price, over(rep78) || scatter mpg weight`; `graph bar price || bar mpg`; `graph bar (mean) price (bar mpg)`; `graph bar price, over(rep78) || , title("x")`; the same four for `hbar` and `dot`. For each: rc, the line, and whether a graph was drawn (an SVG export after it succeeds and holds the second plot's marks).
  4. Every row of [S] A.9 that names bar, hbar or dot, for all three families.
  Output: `test/fixtures/wp52_command_words_truth.json` (the name A-3 gives; the 24nov2026 text of this file called it `graph_family_words_truth.json`) with keys `graph_words` (list of accepted spellings of `graph`), `type_words` (`{"bar": {"min": ..., "accepted": [...]}, "hbar": ..., "dot": ...}`), `overlay` (list of rows), `errors` (list of rows), `_meta`.
- **TR-52-01.7 (T-4) Options.** Part `O` runs D-52-01.e's candidates under D-52-01.c and D-52-01.d on the base commands `graph bar price mpg, over(rep78)`, `graph hbar price mpg, over(rep78)`, `graph dot price mpg, over(rep78)`. For each name: bare, with a plausible value (the value table is in the script: a number for size and count options, `"t"` for text options, `red` for colour options, a varname for variable options), and with a wrong value (`zz_bad`). Sub-options are probed inside their parent: `over(rep78, <sub>)`, `yvaroptions(<sub>)`, `blabel(bar, <sub>)`, `bar(1, <sub>)`, `marker(1, <sub>)`, `dots(<sub>)`, `lines(<sub>)`, `rectangles(<sub>)`, `ciline(<sub>)` (with `(meanci)`). Output `test/fixtures/gbar_options_truth.json` (families `bar` and `hbar`) and `test/fixtures/gdot_options_truth.json`:

  ```
  {"_meta": {"stata_version", "born_date", "dash_commit", "extracted", "source"},
   "families": {"bar": {"options": [{"name", "min", "takes_value": "never|optional|required",
                                      "rc_bare", "line_bare", "rc_value", "rc_bad", "line_bad",
                                      "effect": "seen|unseen", "by_rc_only": false,
                                      "clashes": [{"prefix", "resolved_to"}]}],
                        "subopts": {"over": [...same row...], "blabel": [...], "bar": [...], "yvaroptions": [...], "ciline": [...]},
                        "refused": [{"name", "rc", "line"}]}}}
  ```

  `refused` holds the candidates Stata does not take on that family, with its line (`option <name> not allowed`, r(198), or whatever it prints). These two fixtures are the measured source of the family option rows that 52-06 and 52-07 put in `tables/` and write out with `scripts/gen_tables.py` (A-30); the `drawn 0/1` column is dash's, added there, and is NOT in the fixture.
- **TR-52-01.8 (T-4) Geometry.** Part `G` exports, at Stata's default size under `scheme(stcolor)` and again under `scheme(s2color)`, the SVG of each command in the table below and reads it with `scripts/svg_truth.py`'s `svg_rects`, `svg_plotregion`, `svg_texts`, `svg_lines` (or the reader T-2 says is needed). Output `test/fixtures/graph_family_geometry_truth.json`: per command id and scheme, `graph_px` (w, h), `plotregion_px` (x0, y0, x1, y1), `bars` (one row per bar in drawing order: x0, y0, x1, y1, fill), `bar_width_ratio`, `gap_between_bars_ratio`, `gap_between_groups_ratio`, `gap_between_supergroups_ratio`, `outer_gap_ratio` (each to the bar's width, D-52-01.f), `category_labels` (text, x, y, level), `value_axis` (title text, tick labels, whether 0 is included), `legend` (labels in order, or `none`), and for dot: `dots` (cx, cy, r, fill), `guide` (kind `dot|line|rectangle`, count per line, first and last x, spacing), `linegap_ratio`.

  | id | Command (auto data) |
  |---|---|
  | b1 | `graph bar price` |
  | b2 | `graph bar price, over(rep78)` |
  | b3 | `graph bar price, over(foreign) over(rep78)` |
  | b4 | `graph bar price mpg, over(rep78)` |
  | b5 | `graph bar price, over(foreign) over(rep78) asyvars` |
  | b6 | `graph bar price weight, over(rep78) stack` |
  | b7 | `graph bar (sum) price weight, over(rep78) stack percentages` |
  | b8 | `graph bar price, over(foreign) over(rep78) over(headroom5)` (`headroom5 = headroom > 3`) |
  | b9 | `graph bar price, over(rep78) blabel(bar)` |
  | b10 | `graph bar, over(rep78)` (the `(percent)` default) |
  | h1..h5 | `graph hbar` forms of b1..b5 |
  | d1 | `graph dot price` |
  | d2 | `graph dot price, over(rep78)` |
  | d3 | `graph dot price mpg, over(rep78)` |
  | d4 | `graph dot price mpg, over(rep78) linegap(20)` |
  | d5 | `graph dot price, over(foreign) over(rep78)` |
  | d6 | `graph dot price, over(rep78) linetype(line)` and `linetype(rectangle)` |

- **TR-52-01.9** withdrawn (A-26): `test/test_graph_family_truth.py` checked the fixtures' own shape, not a graph. The fixtures are first named in a test by the sections whose graphs they hold to Stata's answers (52-04 to 52-07); R7's "named in a test" is met there.
- **TR-52-01.10 (T-2) Tools.** With a three-row spec `<T>/t2/spec.jsonl` (ids `t2-bar`, `t2-hbar`, `t2-dot`; `twoway` = `graph bar price, over(rep78) bar(1, color(magenta))`, `graph hbar ...`, `graph dot price, over(rep78) marker(1, mcolor(magenta))`; `dash` = `scatter price rep78, mcolor(magenta)` as a stand-in, since `dash graph bar` does not exist yet; `kind` `image`; `keys` `[{"name": "bars", "colour": "magenta", "measure": "box"}]`; the other keys a row must have are read from `scripts/corpus/pairs.py`'s row check: `id`, `title`, `setup`, `twoway`, `kind`), run `/opt/homebrew/bin/python3.14 scripts/corpus/pairs.py --spec <T>/t2/spec.jsonl --out <T>/t2/out --stata-only`, then without the flag. Record for each stage (Stata half, size from SVG, PNG resize, Chrome half, measuring half) whether it ran, and the first error line if not. Separately call each `scripts/svg_truth.py` reader named in Evidence on `<T>/t2/out/t2-bar-twoway.svg` and record what it returns against a hand count (5 bars for rep78; 5 category labels; the plot region). Record whether `scripts/corpus/twoway_run.py`'s D57 rule (`invalid_pairs`) would refuse a `graph bar` / `dash graph bar` pair and whether `extract.to_dash("graph bar price")` gives `dash graph bar price` (call it from a three-line script file). The answer lists, per tool, `works as is` or the exact function and change needed, and which later section should own the change (proposal: 52-05 for readers, 52-06 for the corpus).
- **TR-52-01.11 (T-1) Category axis.** `<scratch>/trial52/t1_axis.py <repo> <T>`, run under both interpreters, imports the renderer as test files do (`import dash_render as dr` with the repository root first on `sys.path`) and draws geometry rows b2, b3 and b8 of TR-52-01.8 twice: (a) numeric route: a twoway-`bar`-shaped spec whose x is the computed positions from the fixture's ratios, with the first label row as labelled ticks (`xlabel(<pos> "<text>" ...)` in the spec's form) and the second and third rows drawn by the smallest means found (first try: a second `LinearAxis` below with a `FixedTicker` and `major_label_overrides`, no line and no ticks; second: `Label`/`Text` in screen units below the frame); (b) FactorRange route: the same figure from `_make_figure_body` with `x_range` replaced by a nested `FactorRange`, catching and listing every exception and every wrong drawing by function name and file. Each page is saved to `<T>/t1/` and judged by D-52-01.i with a headless Chrome screenshot set beside Stata's PNG of the same command (the measuring half of pairs.py, or by hand from the two PNGs if T-2 found it cannot). Zoom, pan and reset are driven through `test/range_probe.py`'s `RangeProbe`.
- **TR-52-01.16 (T-1b) A page function called from the build (A-32).** In a scratch copy of the renderer (D-52-01.k) at `<T>/t1b/render/`, the throwaway part `dash_render_trial52.py` holds one string `_T52_SHAPES_JS` with one function `dash_t52_shapes(cols, spec)`: `cols` is an object of arrays (up to two value columns, up to three category columns, the row-id column), `spec` gives the statistic (`mean`), the category columns in order and the gap ratios of D-52-01.f; it groups the rows by the category columns, takes the statistic of each value column in each group (first by its own loop; second, in a variant of the file, by calling the page's `dash_kpi_moments`), and returns `{shapes: {left, right, bottom, top, fill, level1, level2, level3, members}, axis: {ticks, labels, level}}`: one entry per bar in each array of `shapes`, `members` a list of row ids per bar, one entry per label in `axis` (the `(shapes, axis)` of A-9, as page JavaScript). `<scratch>/trial52/t1b_engine.py <T>`, run under both interpreters, each case in a fresh process, puts `<T>/t1b/render` first on `sys.path`, imports `dash_render`, and calls `dr._dash_js("dash_t52_shapes", cols, spec)` and the same with `arrays="numpy"`. Record:
  1. whether the function was found (the part's string joined the library through `_dash_js_blocks`) and whether the variant that calls `dash_kpi_moments` ran or raised (a function in a block of its own reaching a function of `_FILTER_JS`'s block);
  2. that the returned table has the size asked for and equals a pandas `groupby(...).mean()` of the same data to 1e-9, for these cases: auto's 74 rows as b2 (5 bars), b4 (10 bars) and b8 (the bars of three `over()`); and made data of 1,000, 100,000 and 1,000,000 rows grouped into 100, 5,000 (A-12's starting `bar_shapes`) and 50,000 bars;
  3. seconds: the first call of a process (engine start and library build), then the median of 20 calls, per case and per `arrays` mode; beside them the same data's `groupby` in pandas, and A-36's figure (`dash scatter` at 0.120 s in a Stata session);
  4. whether the 1,000,000-row case returns, or stops with the engine's own error (`_DASH_JS_HARD_LIMIT`), and its text.
  The answer row reads `callable: yes|no; kpi function reachable: yes|no; 5 bars <s> s; 5,000 bars of 100,000 rows <s> s; largest case that returned`. The index sets no time a build-time call must meet: the numbers go to the checkpoint (Notes, "Needs a ruling").
- **TR-52-01.12 (T-5) A new part and the new Stata files on an installed layout (A-28, A-7).** One Stata session through a slot, modelled on `scripts/release_gate.do`.
  - **First question of T-5 (index A-37).** With dash loaded from the ado-path (not by `run`), a throwaway second ado-file calls `_dash_plot_saving_name`, one of `dash.ado`'s stage programs. Record the return code and message. If the call fails, a program of `dash.ado` cannot be reached from `_dash_graph.ado`; the trial then tries the three shapes A-37 lists and records which work, and the checkpoint asks the maintainer to rule before 52-04 starts.
  1. *Stage the source.* `<T>/t5/src/` = every file of `dash.pkg`'s `f` lines, `dash.pkg` and `stata.toc` (as `scripts/run_release_gate.sh` stages them), with three throwaway files added and one `f` line for each appended to the copy of `dash.pkg`: `dash_render_trial52.py` (D-52-01.k: the copy of `dash_render.py` in `<T>/t5/src/` gets the `"trial52",` line; the part's body is `_T52_PART = "loaded"` and `_T52_SEES = GlyphMapper.__name__`, which reads a name the `glyphs` part defines), `dash_trial52.mata` (one function `_dash_t52()` returning 52) and `_dash_trial52.ado` (`program define _dash_trial52` / `version 19` / `display "T5 ado ran"` / `end`).
  2. *Install.* The do-file `<T>/t5/t5.do` (first line `global dash_nobrowser 1`; no `adopath ++` of the repository) holds `c(sysdir_plus)` and `$S_ADO` in locals, then `sysdir set PLUS "<T>/t5/plus/"`, `capture noisily net from "<T>/t5/src"`, `capture noisily net install dash, replace`, `mata: st_global("S_ADO", "BASE;SITE;PLUS")`. It lists the installed tree (`mata: dir(...)` of each sub-folder of the scratch PLUS, printed with a `T5 tree` prefix) and records the folder each throwaway landed in (expected: `py/`, `d/`, `_/`).
  3. *The Python half: is the part loaded?* Run `sysuse auto` and `dash scatter mpg weight, saving("<T>/t5/p1.html") replace` from the install; record its rc. Then, in single-line `python:` statements, print with a `T5` prefix: the keys of `sys._dash_part_code` whose path ends `dash_render_trial52.py` and whether that path is inside `<T>/t5/plus`; and whether the loaded renderer holds `_T52_PART` and `_T52_SEES` (read from `sys.modules["_dash_render_export"]`, the key `_dash_xm_load`'s comment and WP-51's trial M4 name; if the name is not there, say where the renderer's namespace is reached from). Then change one byte of the installed part (append a comment line through `python:` file writing), run the dash command again and record whether `sys._dash_part_code` gained a second key for the part (the reload key of `dash.ado` and the part cache saw the change). Last, call `dash_setup_lib.render_files("<installed dash_render.py>")` (import by path) and record whether its list holds the throwaway part.
  4. *The Stata and Mata half.* `findfile _dash_trial52.ado` and `findfile dash_trial52.mata`: rc and `r(fn)` for each. `capture noisily _dash_trial52` (does a `_*.ado` under `PLUS/_/` autoload?). `capture noisily run "<r(fn) of the mata file>"`, then `mata: _dash_t52()`. Then the question A-7 rests on. `_dash_require_mata` (dash.ado) repairs a library in which a function it names is missing: `capture mata: mata drop _dash_*()` and then `run` of the `dash_parse.mata` it found (read 03dec2026). So: `mata: mata drop _dash_json_escape()` (one of the names in its list), run the dash command of step 3 again (rc 0 shows the repair ran), then `capture mata: mata describe _dash_t52()` and record whether the throwaway function survived (A-7 expects it gone).
  5. *Put back.* `sysdir set PLUS "<held>"`, `mata: st_global("S_ADO", st_local("<held>"))`, and a printed line confirming both.
  The answer row reads: `part loaded from the install: yes|no; reload on change: yes|no; setup lists it: yes|no; folders: py/ d/ _/ (as measured); _*.ado autoloads: yes|no; mata found by findfile: yes|no; survives the Mata repair: yes|no`.
- **TR-52-01.13** withdrawn (A-27): trial T-7, the everyday run's profile and the ranked cuts, with the hand-off files `.ultraplan/handoff/wp52-profile.txt` and `.ultraplan/handoff/wp52-make-test-timing.json`.
- **TR-52-01.14 (T-6) Click, against the code as it is now (A-32, A-10).**
  1. *Read first, and write into `<T>/t6/answer.txt`:* the object a link group's graphs read their selection from; what `_wire_brush_callbacks` wires (cards, `brush(filter)` views, histogram bars) and under which conditions; the two attributes and the column the histogram route needs (`_dash_bin_raw`, `_dash_link_source`, `<prefix>_bin_rows`); and how the brush script is assembled, with the four marker texts of Evidence as they stand at the base (HANDOVER section 6's open item) and one line saying whether a function added to `_FILTER_JS` after `function dash_pctl(` and before `// Stata's kernels ([R] kdensity)` would be copied into every brush callback.
  2. *The existing route, tapped.* `<scratch>/trial52/t6_tap.py <repo> <T>` under both interpreters renders, through the renderer imported as test files do, a two-graph page in one `link()` group: a `histogram` and a `scatter` of auto (specs built with the helpers of `test/link_groups_brush_helpers.py` and the form `test/test_link_groups_brush.py` uses; the exact helper is to confirm at execution). Before the page is written it adds `TapTool(renderers=[<the histogram's bar renderer>])` to the histogram's figure and nothing else: no new script. This asks whether the route that exists for box selection on bars also carries a tap.
  3. *A grouped-bar stand-in.* The same script adds to the scatter graph's figure one quad renderer over its own `ColumnDataSource` of five bars (auto grouped by rep78) carrying the column `<prefix>_bin_rows` (each cell the list of `_ROW_ID_COLUMN` values behind the bar) and the renderer attribute `_dash_bin_raw` = the link group's source, plus a `TapTool` for it, and records whether `_wire_brush_callbacks` wires it as it stands (the attribute must be set before that function runs; if the trial cannot place it there without editing the renderer, it attaches its own `CustomJS` to `bars.selected` `indices` whose code is the first branch of `_BRUSH_JS`, and says so).
  4. *Drive it.* Save with the renderer's own page writer; open from disk in headless Chrome through `RangeProbe`; send a real click at a bar's centre (CDP `Input.dispatchMouseEvent` pressed then released; `RangeProbe` has no click method today, so the trial's subclass adds one) and read back: the bar source's `selected.indices`, the shared source's `selected.indices`, and the non-selected alpha of a glyph in the other graph. Then: a second click on the same bar (toggle), a click on empty space (cleared), shift-click on a second bar, a box-select drag over two bars, a lasso drag over a bar ([B §0.3] expects nothing selected on quads; the histogram comment in `map_histogram` says box or lasso). Record `Runtime.exceptionThrown` and console errors (`RangeProbe.js_errors`).
  The answer states, per Bokeh version and for each of the two bar kinds: tap works or not, box works or not, lasso works or not, the object written to, whether the route was the existing wiring or the trial's own callback, and whether adding `TapTool` changed the toolbar (it adds a tool button). The reverse rule (P4-4: a bar is highlighted when one of its member rows is selected elsewhere) is not tried here; 52-05 builds it.
- **TR-52-01.15 (T-8) Soft cap.** `<scratch>/trial52/t8_cap.py <repo> <T>` under both interpreters writes saved pages (Bokeh `file_html` with inline resources, the mode dash's saved page uses) each holding one figure with one quad renderer of N bars, a `HoverTool` with three fields and a `TapTool`, for N in 100, 500, 1,000, 2,000, 5,000, 10,000, 20,000, 50,000, and, for comparison (PRD §8 "about as fast as a comparable twoway page"), a scatter page of N points. For each page, five loads from disk in headless Chrome: seconds from `Page.navigate` to `_READY_JS` (test/range_probe.py) true and one canvas painted; record the median, the file's bytes, and the seconds a wheel-zoom redraw takes at N = 5,000 and 50,000. Output `<T>/t8/cap.json` and a table in trial-run-52.md; the proposed `bar_shapes` by D-52-01.j. A copy of the script is kept at `<T>/t8/t8_cap.py`: WE.2 measures page-open time "with trial T-8's harness" (A-23), and 52-06 measures `bar_shapes` again (A-12).

## Boundaries

- No edit to `dash.ado`, `dash_parse.mata`, `dash_render.py` or any `dash_render_*.py`, `tables/*`, `scripts/gen_tables.py`, `dash_magic.py`, `dash.sthlp`, `dash.pkg`, the Makefile, `test/conftest.py`, `scripts/corpus/*`, `scripts/svg_*.py`, `scripts/arch/*` or `test/cert_svg.do`: T-1b, T-2 and T-5 report what must change; 52-03, 52-05 and 52-06 change it.
- No new file of PD-52.2's Stata file set and no `dash_render_graph.py` (52-03 creates them). The only renderer part this section writes is the throwaway one, in scratch copies under `<T>` (D-52-01.k).
- No new pytest file and no edit to one (A-26). No test of a document, a file list, source text, a count or the suite's scripts.
- No test, fixture or script opens a file under `.ultraplan` (HANDOVER section 3, item 4).
- No edit to `.ultraplan/sections/index.md`: accepted amendments are written there by the orchestrator.
- Nothing for the served application (A-25): no served emission, no served recompute, no `test_<x>_served.py`, no run with the served switch on.
- No web server, no browser but headless Chrome through `test/range_probe.py`'s launcher opening files from disk, nothing under `/` but the slot folders `scripts/stata_slot.sh` already uses.
- No pystata, no notebook, no pip, no `dash_setup`. No whole-suite run.
- Banned topics (index R14): no Stata edition differences; no heatmap, sunflower or matamatrix in any file or message; lower case only.

## Stata truth

- Script: `scripts/extract_graph_family_truth.do` (new), parts `W` (TR-52-01.6), `O` (TR-52-01.7), `G` (TR-52-01.8), chosen by the environment variable `GF_ONLY` (empty = all). It follows the house pattern of `scripts/extract_abbrev_truth.do` (markers in the log; a `python:` block at the end that parses them and writes the JSON with `_meta` by `json.dump(doc, fh, indent=2, sort_keys=True)`). `_meta.source` = `scripts/extract_graph_family_truth.do`.
- Fixtures (all `git add -f`; `.git/info/exclude` holds `*.json`): `test/fixtures/wp52_command_words_truth.json`, `test/fixtures/gbar_options_truth.json`, `test/fixtures/gdot_options_truth.json`, `test/fixtures/graph_family_geometry_truth.json`.
- Run: `printf 'global dash_nobrowser 1\nadopath ++ "%s"\ndo "%s/scripts/extract_graph_family_truth.do"\n' "$PWD" "$PWD" > <T>/gf/run_gf.do`, then `GF_ONLY=W sh scripts/stata_slot.sh <T>/gf <T>/gf/run_gf.do` (then `O`, then `G`), reading `<T>/gf/run_gf.log` after each.
- The truth script `test/test_wp52_truth.cscript` holds only the template's S00 (Q5200-1) after this section.

## TDD test stubs

- pytest: none. W0 and the trials change no behaviour of dash, and a test of the truth script's frame, of the runner's counts or of a fixture's own shape is not written (A-26).
- cscript: Q5200-1 (template S00) in test/test_wp52_truth.cscript -- PASS.
- Tests to rewrite: none.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| today's commands unchanged | `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` at the base and after each commit | scripts/arch/baseline | none (the output record) |
| registration and shards | `/opt/homebrew/bin/python3.14 scripts/cert_shards.py check` | test/run_all_cscripts.do | none (the shard tool) |
| the two tests that read CHANGELOG.md | pytest test_version_floor.py, test_help_claims_notebooks.py, both interpreters | CHANGELOG.md | make test (existing tests, unchanged) |
| S00 | cscript Q5200-1 via stata_slot.sh | -- | cert (default) |
| T-1, T-1b, T-6, T-8 | throwaway scripts under both interpreters, headless Chrome | `<T>` | none |
| T-2, T-3, T-4 | Stata batch through the slot | `<T>`, fixtures | none (extract) |
| T-5 | one Stata batch session through the slot, scratch PLUS | `<T>/t5` | none |

No test is added to the everyday run by this section.

Acceptance criteria:
- **AC-52-01.1** `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` passes at the base and after each commit; `scripts/cert_shards.py check` exits 0; S00's log ends `test_wp52_truth: ALL CHECKS PASSED`; `test/test_version_floor.py` and `test/test_help_claims_notebooks.py` pass under `/opt/anaconda3/bin/python3` and `/opt/homebrew/bin/python3.14`.
- **AC-52-01.2** The four fixtures exist with complete `_meta`; `gbar_options_truth.json` has families `bar` and `hbar`, `gdot_options_truth.json` has `dot`; every option of [S] A.1's and A.2's tables appears in `options`, `subopts` or `refused` of its family; the geometry fixture has 21 command ids under two schemes.
- **AC-52-01.3** trial-run-52.md's Answers table has eight rows in the order of D-52-01.g, each with an Observed value; every `differs` names an `A-n` that exists; every `A-n` carries a ruling after 52-01-16.
- **AC-52-01.4** `git status --short` after the last commit shows nothing but the untracked plan folder; no `dash_render_trial52.py`, `dash_trial52.mata`, `_dash_trial52.ado` or other throwaway in the repository.

## Tasks

**Commit boundary.** Commit 1 `Add the WP-52 truth script and open 0.2.0 in the changelog (WP-52 W0)`: 52-01-01..04. Commit 2 `Measure graph bar, hbar and dot: words, options and default geometry (WP-52 T-4)`: 52-01-05..08 (the extract script and four fixtures). 52-01-09..16 commit nothing: the trial record is in the untracked plan folder (A-35).

```xml
<task type="auto" id="52-01-01">
  <name>Record the base and the output record</name>
  <files>none</files>
  <action><![CDATA[In the main checkout confirm the branch is `wp52` (`git branch --show-current`); if it does not exist, stop and ask the orchestrator to cut it from local main (index, "Batch execution order"). Run `git merge --ff-only main` and record `git rev-parse HEAD` in <scratch>/52-01-base.txt. FIRST measurement of the section (A-33): run `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14 > <scratch>/52-01-arch-base.log 2>&1` (about half a minute; it is the output record's every-commit check, not a test suite) after `pgrep -fl 'stata-mp|run_cert_suite|run_all_tests|-m pytest'` prints nothing; record its exit status and seconds. If it fails at the base, stop and report: nothing of WP-52 starts on a base whose record does not pass. Run `df -h "$TMPDIR"` and stop under 20 GB free. Create <T> (D-52-01.a) with sub-folders gf t1 t1b t2 t5 t6 t8.]]></action>
  <verify><![CDATA[`git branch --show-current` -> wp52; <scratch>/52-01-base.txt holds a 40-hex sha; the make command exited 0 and <scratch>/52-01-arch-base.log holds no line with `FAIL` or `differs` (the exact pass line is to confirm at execution and is copied into the trial record's Environment table); <T> exists]]></verify>
  <done>The base was recorded and the output record passed on it.</done>
</task>

<task type="auto" id="52-01-02">
  <name>Create and register the truth script</name>
  <files>test/test_wp52_truth.cscript, test/run_all_cscripts.do</files>
  <action><![CDATA[Apply TR-52-01.1, then TR-52-01.2 in its order (the runner block first: `cert_shards.py add` refuses a script the runner does not register). Run the shard tool as `/opt/homebrew/bin/python3.14 scripts/cert_shards.py ...` (it imports its sibling scripts/cert_verdict.py; never with `-I`). Do not add the script to `_cert_release` or `_cert_suspended`. No test file is edited: the count pins of the 24nov2026 plan no longer exist (A-26).]]></action>
  <verify><![CDATA[`sed 's/@@WP@@/52/g' test/templates/wp_truth_template.cscript | diff - test/test_wp52_truth.cscript` -> no output; `/opt/homebrew/bin/python3.14 scripts/cert_shards.py check` -> exit 0, no output; `grep -c "test_wp52_truth.cscript" test/run_all_cscripts.do` -> 9 or more (block 86 names its script 12 times in the file today, table row and seconds line included); `grep -n "^local _cert_release" test/run_all_cscripts.do | grep -c wp52` -> 0; `grep -c "^// secs test_wp52_truth.cscript S00 1$" test/run_all_cscripts.do` -> 1]]></verify>
  <done>The WP-52 script existed and was registered in the default tier with a shard row and a seconds line.</done>
</task>

<task type="auto" id="52-01-03">
  <name>Open 0.2.0 in the changelog</name>
  <files>CHANGELOG.md</files>
  <action><![CDATA[Apply TR-52-01.5 exactly. Run test/test_version_floor.py and test/test_help_claims_notebooks.py (the two test files that read CHANGELOG.md today) under both interpreters. If one fails because of the new top heading, do not edit the test: move `### New in WP-52` and its lead sentence to be the first `### ` list under `## 0.1.0, 19nov2026`, rerun, and write the failing node id and its message into <scratch>/52-01-changelog.txt as amendment material for 52-01-14 (A-22's fallback; the index's "open `## 0.2.0`" then waits for a ruling). Grep the new text for heatmap|sunflower|matamatrix|edition|served: none.]]></action>
  <verify><![CDATA[`grep -n "^### New in WP-52$" CHANGELOG.md` -> one line; `/opt/anaconda3/bin/python3 -m pytest test/test_version_floor.py test/test_help_claims_notebooks.py -q -n0` and the same under `/opt/homebrew/bin/python3.14` -> passed, 0 failed]]></verify>
  <done>CHANGELOG carried WP-52's heading and lead sentence under the 0.2.0 release heading, or under 0.1.0 with the blocking test recorded.</done>
</task>

<task type="auto" id="52-01-04">
  <name>Run S00 and the record; commit W0</name>
  <files>none</files>
  <action><![CDATA[Run S00: `printf 'cd "%s/test"\nglobal dash_nobrowser 1\ndo "%s/test/%s"\n' "$PWD" "$PWD" test_wp52_truth.cscript > <scratch>/run_wp52.do`, then `WP52_ONLY=S00 sh scripts/stata_slot.sh <scratch> <scratch>/run_wp52.do`, and read <scratch>/run_wp52.log. Run `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` (A-33). Run `node .gitnexus/run.cjs detect-changes --scope all --repo .` (rerun on partial or truncated). Stage exactly: test/test_wp52_truth.cscript, test/run_all_cscripts.do, CHANGELOG.md. Commit `Add the WP-52 truth script and open 0.2.0 in the changelog (WP-52 W0)` with the body line `Record: arch-check-fast passed at <base sha> and at this commit`. Grep the message for claude|anthropic before and after committing.]]></action>
  <verify><![CDATA[the log ends with "test_wp52_truth: ALL CHECKS PASSED" and holds no `r(` line; `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` -> exit 0; `git show --stat HEAD` lists the three paths; `git log -1 --format=%B | grep -ciE "claude|anthropic"` -> 0]]></verify>
  <done>W0's files were committed on wp52.</done>
</task>

<task type="auto" id="52-01-05">
  <name>Measure Stata's words (T-3)</name>
  <files>scripts/extract_graph_family_truth.do, test/fixtures/wp52_command_words_truth.json</files>
  <action><![CDATA[Create scripts/extract_graph_family_truth.do with its frame (version 19; header naming its parts and GF_ONLY; `sysuse auto, clear`; the marker lines `##GF BEGIN <id>` / `##GF RC <id> <rc>`; the `python:` block at the end that parses the run's own log markers into JSON with `_meta`, modelled on the `python:` block and the `"_meta": {` dictionary of scripts/extract_abbrev_truth.do) and part W (TR-52-01.6, all four probe groups). No `set ... , permanently`, `graph set` or `set scheme` anywhere in it. Run part W as "Stata truth" says (`GF_ONLY=W`). Read the log for any probe with no RC line (a probe that ended the do-file) and fix the probe, not the result.]]></action>
  <verify><![CDATA[`grep -c "permanently\|graph set\|set scheme" scripts/extract_graph_family_truth.do` -> 0; <T>/gf/run_gf.log ends without `r(` after the last marker; a three-line script file run with /opt/homebrew/bin/python3.14 that loads test/fixtures/wp52_command_words_truth.json and prints its sorted keys -> ['_meta', 'errors', 'graph_words', 'overlay', 'type_words']; `graph_words` holds one row per spelling g, gr, gra, grap, graph with its rc; `overlay` holds 12 rows, each with rc and line]]></verify>
  <done>Stata's accepted spellings, its overlay refusals and its error lines for the three families were measured into a fixture.</done>
</task>

<task type="auto" id="52-01-06">
  <name>Check the pair and SVG tools (T-2)</name>
  <files>none</files>
  <action><![CDATA[Apply TR-52-01.10 in <T>/t2: write spec.jsonl, run pairs.py `--stata-only` then whole (it takes its own Stata slot through scripts/stata_slot.sh), call each scripts/svg_truth.py reader on the three SVGs from a short script file under /opt/homebrew/bin/python3.14, and call `extract.to_dash` and `twoway_run.invalid_pairs` on a `graph bar` row. Change no tool. Write <T>/t2/answer.txt: per tool and stage `works as is` or the first error line and the function it came from; the readers' returns against the hand counts; the list of changes needed and the proposed owner section.]]></action>
  <verify><![CDATA[<T>/t2/out holds t2-bar-twoway.svg, t2-hbar-twoway.svg, t2-dot-twoway.svg; <T>/t2/answer.txt has one line per tool (pairs.py Stata half, size, PNG, Chrome half, measuring half; twoway_run.py; extract.to_dash; cert_svg.do's six programs by way of their svg_truth.py readers) and a "changes needed" list; `git status --short scripts test` shows only the files of 52-01-05]]></verify>
  <done>It was known which image-pair and SVG-truth tools read a graph bar, hbar or dot graph and what each of the others needs.</done>
</task>

<task type="auto" id="52-01-07">
  <name>Measure the families' option tables (T-4)</name>
  <files>scripts/extract_graph_family_truth.do, test/fixtures/gbar_options_truth.json, test/fixtures/gdot_options_truth.json</files>
  <action><![CDATA[Add part O (TR-52-01.7) to the extract script: the candidate list built by D-52-01.e (the help files found with `findfile graph_bar.sthlp` and the four others; a missing file is printed and skipped, never guessed), the value table, the prefix loop of D-52-01.d, the three-way record of D-52-01.c (rc, first line, SVG differs or not; export SVGs into <T>/gf/svg and compare bytes in the Python reader), the sub-option probes inside their parents. Print `GF O <i>/<n>` every 200 probes. Run `GF_ONLY=O` through the slot. Expect a long run (thousands of probes); do not start a second Stata beside it. Afterwards list every row with `clashes` or `by_rc_only` into <T>/gf/review.txt for the checkpoint.]]></action>
  <verify><![CDATA[the log's last `GF O` line reads <n>/<n>; the two fixtures load as JSON with `_meta` complete; `families` keys are ["bar","hbar"] and ["dot"]; a short script file run with /opt/homebrew/bin/python3.14 prints, for each name in [S] A.1's and A.2's option tables (over nofill missing allcategories groupyvars ascategory assecondcategory asyvars percentages stack cw outergap bargap intensity lintensity pcycle bar cilevel ciline nolabel yvaroptions showyvars blabel yalternate xalternate exclude0 yreverse; and for dot linegap marker linetype ndots dots lines rectangles rwidth extendline noextendline lowextension highextension), the family row it was found in, with none missing; over's row for bar has min "o"]]></verify>
  <done>Every option Stata accepts on graph bar, hbar and dot was in a fixture with its minimum spelling, value rule and refusal line.</done>
</task>

<task type="auto" id="52-01-08">
  <name>Measure default geometry; commit the truth</name>
  <files>scripts/extract_graph_family_truth.do, test/fixtures/graph_family_geometry_truth.json</files>
  <action><![CDATA[Add part G (TR-52-01.8): the 21 commands under scheme(stcolor) and scheme(s2color), each exported as SVG into <T>/gf/geo, read by the readers T-2 (52-01-06) found to work; where T-2 found a reader does not read a family's SVG, read the rects, circles and texts in the extract script's own Python reader and say so in `_meta.reader`. Compute the ratios of D-52-01.f. Run `GF_ONLY=G` through the slot. Check the four fixtures with a short script file under /opt/homebrew/bin/python3.14 (the lines of the verify); no test file is written (TR-52-01.9 withdrawn). `git add -f` the four fixtures; stage the extract script; run `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` and `node .gitnexus/run.cjs detect-changes --scope all --repo .`; commit `Measure graph bar, hbar and dot: words, options and default geometry (WP-52 T-4)` with body lines `Fixture: test/fixtures/<name>.json (scripts/extract_graph_family_truth.do)` for each of the four. Grep the message for claude|anthropic.]]></action>
  <verify><![CDATA[the check script prints, for each of the four fixtures, `_meta` with the five keys stata_version, born_date, dash_commit, extracted, source; the geometry fixture's ids are b1..b10, h1..h5, d1..d6 under both schemes; b2 under stcolor has 5 bars and `gap_between_groups_ratio` is a number; `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` -> exit 0; `git show --stat HEAD` lists the extract script and the four fixtures]]></verify>
  <done>The measured words, option tables and default geometry were committed with the script that writes them.</done>
</task>

<task type="auto" id="52-01-09">
  <name>Try the category axis both ways (T-1)</name>
  <files>none</files>
  <action><![CDATA[Write <scratch>/trial52/t1_axis.py (TR-52-01.11) and run it under `/opt/anaconda3/bin/python3` and `/opt/homebrew/bin/python3.14`, pages into <T>/t1/<bokeh version>/. Judge the numeric route by D-52-01.i's five points, each with its measured number (bar edges in px against the geometry fixture scaled to the page; label places; a screenshot before and after zoom, pan, reset; for point 5 the ticks and labels set from the browser and read back). For the FactorRange route list every function of the renderer that raised or drew wrongly, by name and file (`dash_render_<name>.py`), with the exception's first line. Write <T>/t1/answer.txt: `numeric route: pass|fail` with the five results, the way rows two and three of labels were drawn, and the FactorRange list.]]></action>
  <verify><![CDATA[<T>/t1 holds, per Bokeh version, the numeric and FactorRange pages for b2, b3 and b8 (or the exception text where a page could not be made) and their screenshots; answer.txt states pass or fail for each of the five points on each version; no file under the repository changed (`git status --short` shows only the untracked plan folder)]]></verify>
  <done>It was measured whether a numeric axis with labelled ticks reproduces Stata's bar positions and label rows, and what a FactorRange would break.</done>
</task>

<task type="auto" id="52-01-10">
  <name>Call a page function from the build (T-1b)</name>
  <files>none</files>
  <action><![CDATA[Make the scratch copy <T>/t1b/render (D-52-01.k) and the throwaway part with `_T52_SHAPES_JS` and `dash_t52_shapes(cols, spec)`; make the second copy <T>/t1b/render-kpi whose function calls the page's `dash_kpi_moments` instead of its own loop (TR-52-01.16). Write <scratch>/trial52/t1b_engine.py and run every case as its own process under `/opt/anaconda3/bin/python3` and `/opt/homebrew/bin/python3.14`, with no other heavy job running (pgrep line of D-52-01.b). Write <T>/t1b/times.json (per interpreter, copy, case and arrays mode: found, table size, equal to pandas, first-call seconds, median of 20) and <T>/t1b/answer.txt with TR-52-01.16's answer line and the four recorded points. Do not edit any file of the repository; do not add the function to a real part.]]></action>
  <verify><![CDATA[times.json has, for both interpreters, the three auto cases and the nine made-data cases (3 row counts by 3 bar counts) or, for a case that did not return, the engine's error text; answer.txt has the line beginning `callable: ` and names the largest case that returned; `ls dash_render_trial52.py` in the repository root -> No such file; `git status --short` shows only the untracked plan folder]]></verify>
  <done>It was measured that the build can call a page-script function through `_dash_js` and get back a bar graph's table, at what sizes and in how many seconds.</done>
</task>

<task type="auto" id="52-01-11">
  <name>Install a new part and Stata files (T-5)</name>
  <files>none</files>
  <action><![CDATA[Stage <T>/t5/src and write <T>/t5/t5.do exactly as TR-52-01.12's five steps say; its first line is `global dash_nobrowser 1`, PLUS is set by `sysdir set PLUS` (a session setting, not a permanent one), and its last lines put PLUS and S_ADO back and print both. Run it once: `sh scripts/stata_slot.sh <T>/t5 <T>/t5/t5.do`. Read <T>/t5/t5.log and write <T>/t5/answer.txt: the folder each of the `.py`, `.mata` and `_*.ado` throwaways installed into; the `T5` lines of step 3 (part loaded from the install, both names present, the second key after the change, `render_files` lists it); `findfile`'s results, whether `_dash_trial52` autoloaded, whether `_dash_t52()` ran, and whether it survived the Mata repair; and TR-52-01.12's answer line. Leave the throwaway files only under <T>.]]></action>
  <verify><![CDATA[answer.txt holds the three install folders and every `yes|no` of TR-52-01.12's answer line; t5.log's last lines show PLUS and S_ADO back at their held values; `c(sysdir_plus)` printed by a fresh one-line do-file run through the slot is the machine's usual PLUS; `git status --short` shows no throwaway; `ls dash_render_trial52.py dash_trial52.mata _dash_trial52.ado` in the repository root -> No such file, three times]]></verify>
  <done>It was shown on an installed layout whether a new renderer part is loaded as A-28 says, and where a new Mata file and a new `_*.ado` file install and how they are found.</done>
</task>

<task type="auto" id="52-01-12">
  <name>Click a bar in headless Chrome (T-6)</name>
  <files>none</files>
  <action><![CDATA[Read `_linked_scatter_view`, `_brush_filter_views` and `_wire_brush_callbacks` in dash_render_renderer.py, `_BRUSH_JS`, `_FILTER_JS`'s assembly and `_dash_filter_callback` in dash_render_filters.py, and `map_histogram` in dash_render_glyphs.py, and write TR-52-01.14 step 1's five points into <T>/t6/answer.txt before running anything. Write <scratch>/trial52/t6_tap.py (TR-52-01.14 steps 2 to 4); run it under both interpreters; drive each page through the gestures listed (click, second click, empty click, shift-click, box, lasso) on the histogram's bars and on the stand-in bars, recording after each step the three read-backs and the JS errors.]]></action>
  <verify><![CDATA[answer.txt has the five points of step 1 (with the four marker texts quoted) and, per Bokeh version and bar kind, one line per gesture with the bar indices, the shared source's indices and the other graph's non-selected alpha; `tap: yes|no`, `box: yes|no`, `lasso: yes|no`; the name of the object written to; `route: existing wiring|trial's own callback`; `js errors: <n>`; whether the toolbar gained a button]]></verify>
  <done>It was measured which gestures on a bar reach the page's selection in both Bokeh versions, through which object, and whether the existing bar-to-rows wiring carries them.</done>
</task>

<task type="auto" id="52-01-13">
  <name>Measure page-open time by bar count (T-8)</name>
  <files>none</files>
  <action><![CDATA[Write <scratch>/trial52/t8_cap.py (TR-52-01.15); run it under both interpreters with no other heavy job running (pgrep line of D-52-01.b). Write <T>/t8/cap.json and <T>/t8/answer.txt: the table N | bytes | median open s (bars) | median open s (scatter) per Bokeh version, the two zoom-redraw times, and the proposed `bar_shapes` by D-52-01.j with the arithmetic shown, beside A-12's 5,000. Copy the script to <T>/t8/t8_cap.py (A-23, A-12).]]></action>
  <verify><![CDATA[cap.json has 8 bar rows and 8 scatter rows per Bokeh version, each with 5 timings; answer.txt names one proposed integer for bar_shapes and the rule that gave it; <T>/t8/t8_cap.py exists]]></verify>
  <done>Page-open time against the number of bar shapes was measured and a threshold proposed.</done>
</task>

<task type="auto" id="52-01-14">
  <name>Write the trial record</name>
  <files>.ultraplan/research/trial-run-52.md</files>
  <action><![CDATA[Write .ultraplan/research/trial-run-52.md in D-52-01.g's format from the answer files of 52-01-05..13 (the file is not committed: the plan folder is untracked, A-35). For each row compare with the index and write `agrees` or an A-n (numbers from A-37): T-1 with PD-52.8; T-1b with A-32 (the build calls the page's function through `_dash_js`; statistics from `dash_kpi_of` / `dash_kpi_moments`; where the function must live to reach them) and A-36; T-2 with BRIEF's image-pair rule and index G1 (what must be extended, owner section); T-3 with M2, A-30 (the `minimum` columns of `tables/first_words.tsv`), A-4 (`_dash_prefix_word`'s `gra`/`grap`) and PD-52.17 (Stata's overlay words and code); T-4 with PD-52.7 and A-30 (the family option rows in `tables/`); T-5 with A-28 (a part is loaded, reloaded and listed without further code) and A-7 (where an `_*.ado` and a Mata file install; the Mata repair); T-6 with PD-52.10, A-10 and A-32 (the object written to, tap and box, the toolbar, the marker slices) and R3; T-8 with PD-52.12 and A-12 (the `bar_shapes` threshold). Add the amendment material of 52-01-03 if any, and the "Proposed index amendments" of this file's Notes that the trials confirmed.]]></action>
  <verify><![CDATA[the Answers table has the rows T-1, T-1b, T-2, T-3, T-4, T-5, T-6, T-8 in that order; every `differs: A-n` has its entry under Proposed amendments; `grep -ciE "heatmap|sunflower|matamatrix|spike" .ultraplan/research/trial-run-52.md` -> 0; `git status --short` shows only the untracked plan folder]]></verify>
  <done>The answers, the measured tables' summaries and the proposed amendments were recorded.</done>
</task>

<task type="checkpoint" id="52-01-15">
  <name>Maintainer rules on answers and amendments</name>
  <files>none</files>
  <action><![CDATA[Report to the maintainer, in plain words and at most one screen: the eight answers, one line each; the proposed amendments A-n, each with the index's words and the proposed words; the measured tables' sizes and the rows of <T>/gf/review.txt that need a human eye (clashing or rc-only spellings); T-1b's times beside 0.120 s; the proposed `bar_shapes`. Give the paths of <T>/t1 and <T>/t6 pages and <T>/t2/out pairs for them to open. Ask for: accept, change or reject on each A-n; the `bar_shapes` threshold; whether a build-time shape call needs a time limit and what it is; whether `gra` and `grap` leave `_dash_prefix_word`'s list (A-4); whether `## 0.2.0, unreleased` is the heading they want; and whether the trial record should also be kept in git (Notes, "Needs a ruling").]]></action>
  <verify><![CDATA[the maintainer's ruling on every A-n, the threshold, the time limit, the two spellings, the heading and the record's place, quoted with the date]]></verify>
  <done>The maintainer ruled on every amendment and on the open choices of the trials.</done>
</task>

<task type="auto" id="52-01-16">
  <name>Record the rulings; close 52.0</name>
  <files>.ultraplan/research/trial-run-52.md</files>
  <action><![CDATA[Write each ruling after its amendment (`Ruled <date>: accepted | changed to "<text>" | rejected`), the threshold under T-8's row and the time limit (or `none set`) under T-1b's. New maintainer rulings take numbers from D93 (index, Decision record) and are listed for the orchestrator, who writes the accepted amendments and D-numbers into index.md (this section does not edit it). Nothing is committed unless the maintainer ruled that the record goes into git, in which case it is copied to the place they named and committed alone as `Record the WP-52 trial runs (WP-52 W0)`, the message grepped for claude|anthropic. Delete <scratch>/trial52; leave <T> (removed at WE.7). Re-index: `GITNEXUS_LBUG_BUFFER_POOL_SIZE=4294967296 node .gitnexus/run.cjs analyze --index-only --max-file-size 8192` (A-35). The closing message names the next batch: 52.1, which is section 52-03 alone (the new part and the Stata file set).]]></action>
  <verify><![CDATA[no amendment lacks a `Ruled` line; `git status --short` shows only the untracked plan folder; `git log --oneline main..wp52` lists the two commits of this section (three if the record was ruled into git)]]></verify>
  <done>Batch 52.0 was closed and batch 52.1 could start on the ruled index.</done>
</task>
```

## Section completion criteria

- Two commits on `wp52`: W0's files; the measured truth.
- `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` passed at the base and after each commit.
- `test_wp52_truth.cscript` registered (runner block 91, shard row, seconds line, default tier) with S00 passing; the CHANGELOG heading and lead sentence.
- Four fixtures with complete `_meta`, written by `scripts/extract_graph_family_truth.do`.
- trial-run-52.md answers T-1, T-1b, T-2 to T-6 and T-8 in the fixed format, with a ruling on every amendment.
- No throwaway file in the repository; `<T>` kept for the maintainer until WE.7, with T-8's script in it.

## Notes

- **Traps.** (1) `cert_shards.py` imports its sibling `cert_verdict`: run it as `/opt/homebrew/bin/python3.14 scripts/cert_shards.py`, never with `-I`. (2) `add` rebalances every row of the shard table; the large diff is expected. (3) `graph bar` with a bad option may still leave a graph in memory from the previous probe: every SVG comparison of D-52-01.c exports from a fresh `graph drop _all` state and names the graph. (4) A prefix such as `no` in front of an option (`noextendline`, `nolabel`, `nofill`) is its own word: probe the `no` forms as separate names. (5) `over()` is repeatable; a sub-option probe uses one `over()` so that the "more than 3 over()" refusal cannot mask it. (6) Text read from Stata's SVG has U+00A0 for runs of spaces (test/cert_svg.do head): compare labels through `svg_truth.normalise_text`. (7) The hook that guards Python and `make` reads heredocs and refuses `make` without `PYTHON=`: put scripts in files and always type `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14`. (8) Trial Python scripts are files run by full interpreter path; no bare `python3`. (9) `_dash_graph.ado` begins with an underscore: T-5's install folder is recorded before 52-03 writes its guard. (10) A part's helper programs in an autoloaded ado-file are private to it (WP-51 trial, deviation 2): T-5 calls `_dash_trial52` as its own file's main program, and reaches dash's own subroutines only through a dash command. (11) The engine is shared by every run of the same renderer files in a process and refuses to work after a fork (`_dash_js_engine`): T-1b's cases are separate processes, never `multiprocessing` children of a process that already called the engine. (12) The throwaway part's string must be named `_<NAME>_JS` and its function `dash_<name>`, or `_dash_js_blocks` does not see it.
- **Merge rules touched:** R1 (W0 creates and registers the script), R7 (fixtures by a committed extract script, `git add -f`; first named in a test by 52-04 to 52-07), R14 (banned topics; Chrome only). R9 is withdrawn (A-26). A-33 (the output record in each committing task's verify), A-34 (`_DASH_RENDER_PARTS`: touched only in scratch copies), A-35 (the re-index command; the untracked plan folder).
- **Commit-body line forms:** `Record: arch-check-fast passed at <base sha> and at this commit`; `Fixture: test/fixtures/gbar_options_truth.json (scripts/extract_graph_family_truth.do)`.

### Needs a ruling

- **The trial record and git.** The 24nov2026 plan committed `.ultraplan/research/trial-run-52.md` (and force-added hand-off files). The plan folder is now untracked (A-35), so this file writes the record on disk and commits nothing. Should a copy be kept in git, and where (for example under `docs/`)? Asked at 52-01-15.
- **A time limit for a build-time shape call.** A-32 has the build call `dash_agg_shapes` through the engine; A-36 gives 0.120 s for `dash scatter` as the starting figure of any per-command budget; neither says what a shape call may cost. T-1b records the times; the maintainer is asked at 52-01-15 whether a limit is set.

### Proposed index amendments (for the orchestrator; not applied here)

- **IA-52-01.1 (A-10's reading of `_wire_brush_callbacks`).** A-10 says "`_wire_brush_callbacks` is the KPI callback and is not the target". Read 03dec2026, that function also wires histogram bars to the rows they count (`_dash_bin_raw` on the renderer, the column `<prefix>_bin_rows` on the bars' source, the first branch of `_BRUSH_JS` writing `raw_source.selected.indices`), with or without a card. Proposed: "a shape's click and box selection write its member row ids to the link group's source by the route histogram bars use today (`_wire_brush_callbacks`, `_BRUSH_JS`'s bin-rows branch), which T-6 confirms for tap; KPI cards that follow a brush then follow a click as well". T-6 confirms or corrects.
- **IA-52-01.2 (W0's owned files).** A-18's list for 52-01 ("the hygiene and pin test files for `test_wp52_truth.cscript`, `test/test_graph_family_truth.py`, ..., the T-7 handoff files") is overtaken by A-26 and A-27. 52-01 owns: `test/test_wp52_truth.cscript`, its block in `test/run_all_cscripts.do`, the CHANGELOG heading, `scripts/extract_graph_family_truth.do`, and the four fixtures `test/fixtures/wp52_command_words_truth.json`, `gbar_options_truth.json`, `gdot_options_truth.json`, `graph_family_geometry_truth.json`.
- **IA-52-01.3** resolved by A-7 (ado and Mata files are found on the ado-path; T-5 measures the folders).
- **IA-52-01.4** resolved by A-12 (`matrix_panels` moves to WP-53's W0).
- **IA-52-01.5** resolved by A-4 (`_dash_prefix_word`'s list changes only by a ruling after T-3; asked at 52-01-15).
- **IA-52-01.6** resolved by A-22 (`## 0.2.0, unreleased`, with the fallback of TR-52-01.5).
- **IA-52-01.7 (guards named by A-34 that have no test now).** A-34 lists the stage hand-over and the helper modules among "guards the consolidation added"; HANDOVER names their tests as `test/test_stage_interfaces.py` and `test/test_helper_modules.py`, and neither file exists at `a744871a` (removed with the tests of source text). The rules stand as rules for an executor; the index should not send one to those tests.

### Deferred until the served application returns

- T-5's emission step: whether a new renderer part reaches a generated server app, and whether `ServerAppBuilder._glyph_layer_lines`'s hand-kept list (dash_render_serve.py) needs entries for it (HANDOVER section 6, not verified; `.archplan/served-revival.md`).
- T-1's fifth point as first written: a served recompute moving the category axis's tick positions and labels in place.
- T-6 on a served page: a tap on a bar reaching the server-side selection callback (`_make_brush_cb`).

### To confirm at execution

The exact pass line `make arch-check-fast` prints (52-01-01); the keys a `pairs.py` spec row needs beyond those named and whether `extract.to_dash` and D57 accept a `graph bar` row (T-2 measures it); the helper of `test/link_groups_brush_helpers.py` that builds a linked two-graph page, and how the trial reaches the built document before the page is written (TR-52-01.14); whether `sys.modules["_dash_render_export"]` is where a Stata session's loaded renderer is read from (TR-52-01.12 step 3); whether `py_mini_racer` is installed under both interpreters at the versions the Environment table records (the output record's check under both suggests so); the index's figures for `arch-check-fast` (186 entries, about 28 s), which were not re-run for this update.
