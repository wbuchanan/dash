# Section index -- WP-52 to WP-60

Order of precedence: this index > `BRIEF.md` > a section file.  Written 24nov2026 from `../PRD.md` (approved), `../DISCOVERY.md` (51 answers, R1-R13) and `../RESEARCH.md` (C1-C7).

> **Read first:** the part "Update of 03dec2026: after the architecture consolidation" at the end of this file overrides everything before it (decisions A-25 to A-36, corrected interfaces, manifest).  The parts between here and there are kept as the record of 24nov2026.

## Overview

Ten work packages (WP-57 is split in two, P4-2), run in order.  **WP-52 is planned in full** (eight sections, below).  **WP-53 to WP-60 are planned as outlines** (one file each): user stories, requirements, test plan, section list, risks and open measurements.  Each outline is expanded into full sections by `/ultraplan update` when its turn comes, using what the earlier packages measured (maintainer, 24nov2026: "WP-52 in full, the rest outlined").

| WP | Name | Version at close | Plan state | File(s) |
|---|---|---|---|---|
| 52 | Groundwork; `graph bar`, `hbar`, `graph dot` | 0.2.0 | full | `section-52-01` .. `section-52-08` |
| 53 | `box`, `hbox`, `pie`, `matrix`; family scheme entries | 0.3.0 | outline | `section-53-00-outline.md` |
| 54 | Command forms of histogram, kdensity, lowess, lpoly; distribution commands | 0.4.0 | outline | `section-54-00-outline.md` |
| 55 | Graphs from a fitted model (diagnostics, ROC, marginsplot, ...) | 0.5.0 | outline | `section-55-00-outline.md` |
| 56 | Time series, survival, epidemiology | 0.6.0 | outline | `section-56-00-outline.md` |
| 57a | Remaining twoway-drawn commands, part 1 (control charts, multivariate, meta plots, power and design, lasso) | 0.7.0 | outline | `section-57-00-outline.md` |
| 57b | Part 2 (treatment effects, irtgraph, bayesgraph, bmagraph) | 0.7.1 | outline | `section-57-00-outline.md` |
| 58 | `meta forestplot`, `grmap` | 0.8.0 | outline | `section-58-00-outline.md` |
| 59 | Bokeh-only graph types | 0.9.0 | outline | `section-59-00-outline.md` |
| 60 | `network`, `map`, interaction tools, optional packages | 0.10.0 | outline | `section-60-00-outline.md` |

## Decision record (binding)

### Maintainer rulings (23-24nov2026)

| Id | Ruling | Source |
|---|---|---|
| M1 | New graph types are first words of `dash`, as `kpi` is: `dash pie`, `dash box`, `dash hbox`, `dash matrix`, `dash hbar`, `dash qnorm`, `dash marginsplot`, ... | DISCOVERY R1 |
| M2 | `graph` is kept for bar and dot alone: `dash graph bar`, `dash graph dot`; Stata's own shortenings of `graph` are taken there (`gr`), measured.  `dash bar` and `dash dot` stay twoway.  Every other `dash graph ...` and every `dash twoway ...` stays refused. | R3, R8 |
| M3 | No prefix command, companion command, option switch, or conversion of Stata's drawn graph as the user's way in. | R4 |
| M4 | histogram, kdensity, lowess, lpoly: the bare form draws twoway's picture, as today; any option only the Stata command accepts gives the command's picture; the bare-form difference is documented. | R5, R7, Core batch 1 |
| M5 | Every option Stata accepts is accepted; an option dash cannot draw is drawn without and named in a note and in the help's Unsupported list. | Core batch 2 |
| M6 | Parity standard as for twoway: measured against Stata with image pairs (D90); D88 and D89 differences are not fixed; others are fixed or documented.  A costly difference stops for a ruling. | Core batch 2, Preferences batch 2 |
| M7 | Stata's return codes, one-line messages, r() results and generated variables are reproduced; dash adds r(filename). | Edge batch 2 |
| M8 | Who computes: graphs drawn straight from data are computed by dash (and re-computed under filters); graphs drawn from a model's results are computed by Stata, drawn by dash, and marked "not updated" under a filter. | Integration batch 2, Users |
| M9 | by() on every new type.  No new type may be overlaid with other plots. | Edge batch 1 |
| M10 | Filters and linked selection as twoway for data-drawn types; a click on a bar, slice or box highlights its rows elsewhere and filters nothing. | Edge batch 1, UX |
| M11 | Default hover on aggregated shapes: group label, the statistic with its name, row count; boxes show median, quartiles, whisker ends.  `table` lists what is drawn (one row per shape). | UX |
| M12 | Size caps for new types are measured and **warn but draw**.  Existing limits (r(134)) are unchanged. | Edge batch 1, C7 |
| M13 | Code for the new types lives in new files, one set per group; existing files change as little as possible. | Patterns |
| M14 | New Stata types read every shipped scheme's bar, box, dot and pie entries, measured.  Bokeh-only types take colours, fonts and sizes from the active scheme. | Patterns |
| M15 | Testing: every graph type is tested as a saved page; a named subset per WP is tested served and/or in a notebook; types are not each tested in all three. | R13 |
| M16 | The everyday run stays under five minutes at every WP close.  WP-52 starts with speed work; every WP then holds to an allowance. | Quality |
| M17 | A type may need Bokeh 3.9 or later; it then says so on an older Bokeh.  Everything else works on 3.8 and 3.9. | R12 |
| M18 | Bokeh-only types: Stata-style syntax with dash's standard options; always their own type name (never an option on a Stata type); Stata's missing-value conventions and return codes. | Core batch 2, Preferences batch 2, Edge batch 2 |
| M19 | dash-only extra options on Stata types are allowed and documented as dash's own. | Preferences batch 2 |
| M20 | `dash sunflower` is another name for `dash hexbin`.  `dash heatmap` is an allowed Bokeh-only type. | R10, R11 |
| M21 | Optional Python packages through `dash_setup`; a type that needs one stops with a message saying how to install it. | Integration batch 1 |
| M22 | Maps read Stata's shape datasets only; tiles are off unless `tiles()` names a free, no-account service; the credit line is always drawn. | Integration batch 1, category 8 |
| M23 | Networks take four input forms with node and edge attributes (PRD section 4). | Integration follow-up |
| M24 | All help stays in `dash.sthlp`.  Gallery, guide, notebook rewriter, CHANGELOG and one version step are done by each WP before it closes.  Each closed WP is merged to local main; pushing is the maintainer's call. | Integration batch 2, Preferences |
| M25 | Out of scope: H2O graphs, community commands, `palette`, `ml graph`, `ml plot`, rreg's graph. | C4, C5, Users |
| M26 | Execution as WP-31 to WP-51: batches, worktree agents, tracking commits, rulings between batches. | Patterns |

New maintainer rulings made during execution are numbered from **D93** (the highest cited so far is D92) and recorded here and in the entry they close.

| D | Ruling (04dec2026, 52-01 checkpoint) | Closes |
|---|---|---|
| D93 | Route (a): `_dash_graph.ado` only parses and hands the pieces back; a short program in `dash.ado` runs the stages. | A-47, A-37 |
| D94 | `dash_agg_shapes` is written inside `_FILTER_JS`, outside the two slices the brush script copies. | A-48, A-32 |
| D95 | `bar_shapes` starts at 50,000 (T-8) and is measured again in 52-06 on real `graph bar` pages. | A-49, A-12 |
| D96 | 52-05 adds readers of bars and of category labels by level to `scripts/svg_truth.py`; 52-06 makes `scripts/corpus/extract.py` and `scripts/corpus/twoway_run.py` accept a graph-family pair. | A-50 |
| D97 | No time limit on a build-time shape call. | T-1b |
| D98 | `gra` and `grap` leave `_dash_prefix_word`'s list (Stata takes only `graph` and `gr`), and every refusal worded `<word> is not a twoway plot type` becomes `<word> is not a recognized plot type`, a deliberate difference from twoway's wording.  Owner: 52-04. | A-4 |
| D99 | The CHANGELOG heading stays `## 0.2.0, unreleased`. | W0 |
| D100 | The trial record is kept in git as `.archplan/wp52-trial-run.md`. | A-46 |

### Architect decisions (binding unless the WP-52 trial run amends them)

| Id | Decision |
|---|---|
| PD-52.1 | **Internal type keys.** The user never sees them: `gbar`, `ghbar`, `gdot` (WP-52); `gbox`, `ghbox`, `gpie`, `gmatrix` (WP-53).  A command of WP-54..58 has the key `c_<command>` with spaces as `_` (`c_qnorm`, `c_sts_graph`); a Bokeh-only type has its own name (`hexbin`).  `bar` and `dot` remain twoway's keys. |
| PD-52.2 | **File sets (M13).** Families: `_dash_graph.ado`, `dash_graph.mata`, `dash_render_graph.py`.  Commands (WP-54..58): `_dash_cmd.ado`, `dash_cmd.mata`, `dash_render_cmd.py`.  Bokeh-only (WP-59..60): `_dash_extra.ado`, `dash_extra.mata`, `dash_render_extra.py`.  Each `.ado` defines one entry program of the file's name plus its helpers. |
| PD-52.3 | **Loading.** `dash_render.py` gains `_dash_load_sibling(stem)`: loads `<stem>.py` from beside itself by path under the fixed `sys.modules` key `_<stem>_export`, keyed by (realpath, size, mtime), with the same `sys.path` and bytecode rules as `_dash_xm_load`.  A sibling registers its mappers by calling `_dash_register_types(table)`; `_dash_glyph_dispatch` reads the registered table after its own.  Mata: each new `.mata` file is loaded and repaired by the same two blocks as `dash_parse.mata`, tested by `mata describe` of one named function per file. |
| PD-52.4 | **Served app.** `ServerAppBuilder` emits every registered sibling through one new method `_sibling_layer_lines(stem)` that copies the sibling's source whole (not class by class), so a sibling needs no hand-kept constant list.  A sibling may import only the standard library, numpy and bokeh, and reads `dash_render.py` names through one object handed to it at registration (`host`), never by module name. |
| PD-52.5 | **A new type is plot-shaped.** Its entry program writes a graph JSON with `plots` (one plot whose `type` is the internal key) and registers through `_dash_register_graph`, so build, serve, layout(), tabs(), link(), filter() and the notebook pick it up with no further registration. |
| PD-52.6 | **Entry.** `dash.ado` routes a first word found in the table `_dash_first_words()` (Mata, in `dash_parse.mata`; columns: word as typed, minimum spelling, internal key, entry program) before the plot fall-through.  `_dash_prefix_word()` lets `graph`/`gr` pass only when the next word is `bar` or `dot`.  The table also feeds the "is not a twoway plot type" refusal's `Supported:` list and `dash_magic.py`. |
| PD-52.7 | **Options of a new type.** Parsed by the entry program's own `syntax` (it is not full) for the type's own options, after the standard graph-wide options are peeled off by `_dash_parse_graph_opts`.  What Stata takes but dash does not draw comes from a measured table per family (`test/fixtures/<family>_options_truth.json`, generated block in the family's `.mata` file). |
| PD-52.8 | **Category axis.** A numeric axis with labelled ticks at computed positions (as `xlabel(..., valuelabel)` is drawn today), not a Bokeh `FactorRange`, unless trial T-1 of 52-01 shows the numeric route cannot reproduce Stata's gaps and labels.  Every existing axis option, range rule and filter script then keeps working. |
| PD-52.9 | **One row per drawn shape.** The aggregation engine `_dash_agg_shapes()` (in `dash_render_graph.py`) returns a long table: one row per bar segment, dot, box or slice, with its drawn coordinates, its group labels, its statistic name and value, its row count and its member row ids (column `<prefix>_members`, the form histogram's `<prefix>_bin_rows` has).  Bokeh's `vbar_stack` and `dodge` are not used. |
| PD-52.10 | **Click.** A `TapTool` on the shape renderer writes the shape's member row ids into the page's selection through the existing brush path (`_wire_brush_callbacks`); box select does the same where the shape supports it.  What each shape supports is stated in the type's help entry (research/bokeh.md, hit-testing). |
| PD-52.11 | **Filters.** Saved page: the shape table is recounted by a new aggregation kind in `_FILTER_JS`'s per-layer config; categories and their order are kept (cue kind `"groups"`, legend suffix `" (groups unfiltered)"`) unless the type's rule says otherwise.  Served page: recomputed in Python by the same `_dash_agg_shapes()`. |
| PD-52.12 | **Soft caps (M12).** `_dash_limit_table` gains rows of a second kind, `warn`, each with a measured threshold: above it a note `dash: <n> <things> may be slow in the browser (over <cap>)` and the graph is drawn.  First rows: `bar_shapes`, `matrix_panels`. |
| PD-52.13 | **Test-time allowance (M16).** `test/wp_allowance.json` holds, per WP, the seconds its test files may add to the everyday run (WP-52: 12 s; WP-53..60: 6 s each) and the file-name patterns that count.  `test/test_wp_allowance.py` sums test-seconds from the last `DASH_SUITE_TIMING` file per pattern and fails over the allowance.  Slower tests go to the batch or release tier. |
| PD-52.14 | **Truth scripts.** One per WP, `test/test_wpNN_truth.cscript`, as PD-6 of earlier plans; it joins `_cert_release` when its WP closes. |
| PD-52.15 | **Subset tested served and in notebooks (M15).** WP-52: `graph bar` with `over()` (served: filter recount and click; notebook: inline) and `graph dot` (served).  Each outline names its own subset. |
| PD-52.16 | **Results (M7).** An entry program is rclass; it posts the Stata command's r() results, computed by the same rule (data-drawn) or returned by Stata's command run `nodraw` (model-based), then dash's `r(filename)`. |
| PD-52.17 | **Refusing overlays (M9).** An entry program refuses `||` and parenthesised plot groups in the words Stata uses for that command (measured per family in 52-01). |
| PD-52.18 | **Docs.** New help sections go in `dash.sthlp` under a new marker per family; "Differences from twoway" gains a sibling list "Differences from Stata's other graph commands"; the Unsupported list gains a part per family.  `dash.pkg`'s description and the three false sentences (2629, 4090, 8554) are corrected in the WP that makes them false. |

## Interfaces (binding; later sections code against these names)

| Name | Where | Contract |
|---|---|---|
| `_dash_first_words()` | `dash_parse.mata` | string matrix, one row per first word: `(word, min, key, program)`.  WP-52 rows: `hbar`, and through the `graph` look-ahead `bar` and `dot`.  Later WPs append rows. |
| `_dash_first_word(string scalar typed)` | `dash_parse.mata` | sets locals `_fw_key`, `_fw_prog`, `_fw_rest` (the command after the word or words), empty when no row matches. |
| `_dash_graph` | `_dash_graph.ado` | `_dash_graph <key> <rest as typed>`; rclass; parses, checks, writes the graph JSON, registers or renders at once exactly as `_dash_plot` does (name(), saving(), nodraw, notebook). |
| `_dash_family_opts(key)` | `dash_graph.mata` | the family's measured option table: `(name, min, takes value, drawn 0/1)`. |
| `_dash_load_sibling(stem)` | `dash_render.py` | returns the loaded module; idempotent. |
| `_dash_register_types(table, host=None)` | `dash_render.py` | `table`: dict internal key -> callable with `_dash_add_glyph`'s mapper signature; raises on a key already present. |
| `ServerAppBuilder._sibling_layer_lines(stem)` | `dash_render.py` | the lines that put a sibling's source into the served app. |
| `_dash_agg_shapes(frame, spec)` | `dash_render_graph.py` | `spec`: dict with `kind` (`bar`, `dot`, later `box`, `pie`), `stats` (list of `(stat, var, label)`), `over` (up to three lists of `(var, options)`), `flags` (`asyvars`, `stack`, `percentages`, `nofill`, `missing`, `cw`), `weights`; returns the shape table of PD-52.9 and the axis description (tick positions and labels per level, gaps). |
| `map_gbar`, `map_ghbar`, `map_gdot` | `dash_render_graph.py` | mapper callables registered under the internal keys. |
| `dash_agg_shapes` (JS) | `_FILTER_JS` | the saved page's recount for a shape table. |
| limit rows of kind `warn` | `_dash_limit_table` (`dash.ado`), `_dash_limits` (`dash_render.py`) | PD-52.12. |
| `test/wp_allowance.json`, `test/test_wp_allowance.py` | new | PD-52.13. |

## Section manifest (WP-52)

| Section | Slug | Items | Batch | Depends on | Blocks | Risk | Owns (one editor per batch) |
|---|---|---|---|---|---|---|---|
| 52-01 | trial-run-w0 | W0, T-1..T-8 | 52.0 | -- | all | red | CHANGELOG `## 0.2.0` heading, `test/test_wp52_truth.cscript` + registration, `.ultraplan/research/trial-run-52.md`, `scripts/extract_graph_family_truth.do`, family fixtures |
| 52-02 | test-speed-allowance | TS-1, TS-2 | 52.1 | 52-01 | 52-05..08 | yellow | test files named by the profile, `test/test_suite_cases_kept.py`, `test/test_test_tiers.py`, `test/wp_allowance.json`, `test/test_wp_allowance.py` |
| 52-03 | files-loader-served | GW-1, GW-2, GW-3 | 52.1 | 52-01 | 52-04..08 | red | `dash_render.py` (`_dash_load_sibling`, `_dash_register_types`, `_sibling_layer_lines`), `dash.ado` Mata/Python load blocks, new empty file set of PD-52.2 (families), `dash.pkg`, closed file lists |
| 52-04 | entry-words | EN-1, EN-2, EN-3 | 52.2 | 52-03 | 52-05..08 | red | `dash_parse.mata` (`_dash_first_words`, `_dash_first_word`, `_dash_prefix_word`), `dash.ado:94-218` and the `Supported:` literal, `_dash_graph.ado` skeleton (standard options, by(), name(), overlay refusal, results), `_dash_limit_table` warn rows |
| 52-05 | shape-engine | SE-1..SE-5 | 52.3 | 52-04 | 52-06, 52-07 | red | `dash_render_graph.py` (`_dash_agg_shapes`, category axis, hover, table rows, click), `_FILTER_JS` shape recount, served recompute hook |
| 52-06 | graph-bar-hbar | GB-1..GB-6 | 52.4 | 52-05 | 52-07, 52-08 | red | `_dash_graph.ado` and `dash_graph.mata` (bar grammar and options), `map_gbar`, `map_ghbar`, bar scheme entries for the default scheme |
| 52-07 | graph-dot | GD-1..GD-3 | 52.5 | 52-06 | 52-08 | yellow | dot grammar and options, `map_gdot` |
| 52-08 | docs-notebook-close | DC-1..DC-5, WE | 52.6 | 52-06, 52-07 | -- | yellow | `dash.sthlp`, `dash_magic.py` + its fixtures, gallery and guide pages, README, `dash.pkg` text, version 0.2.0, ROADMAP entry |

Items: W0 = work-package start; T-n = trial runs; TS = test speed; GW = groundwork; EN = entry; SE = shape engine; GB = graph bar/hbar; GD = graph dot; DC = documentation and close.

## Batch execution order

Working branch: `wp52`, cut from local main after this plan is merged.  Each batch:

- **(k.0)** Record the base sha on `wp52`.
- **(k.1)** Cut one worktree per section: `git worktree add ../dash-wt/wp52-sMM -b wp52-sMM wp52`.
- **(k.2)** Run the batch's sections (at most three at once, each holding one Stata slot through `scripts/stata_slot.sh`; one heavy job at a time).
- **(k.3)** Land them in the listed order by cherry-pick (`../dash-wt/_tools/picks.sh`), union-merging CHANGELOG, `program_coverage_map.py` and `function_test_map.py`.
- **(k.4)** Only on the maintainer's request: `make test-all PYTHON=/opt/homebrew/bin/python3.14`.
- **(k.5)** If red: a stale fixture or reader is updated; a regression is fixed in the code; only the failed tests are rerun.
- **(k.6)** Re-index GitNexus (`gitnexus analyze --index-only --max-file-size 8192`).
- **(k.7)** Remove the worktrees.  The closing message names the next batch.

| Batch | Sections (merge order) | Note |
|---|---|---|
| 52.0 | 52-01 | In the main checkout, no worktree.  Ends at a maintainer checkpoint: the trial-run report, any amendments to this index, and the measured option tables. |
| 52.1 | 52-02, 52-03 | Disjoint: 52-02 touches tests only; 52-03 touches loading and packaging. |
| 52.2 | 52-04 | Alone: it edits `dash.ado`'s entry. |
| 52.3 | 52-05 | Alone: it adds JS to the saved page (all Chrome tests and digest pins after it). |
| 52.4 | 52-06 | Maintainer checkpoint on the first image pairs before the remaining options. |
| 52.5 | 52-07 | |
| 52.6 | 52-08 | Then WE. |

## WP start (W0) and end (WE)

**W0** is section 52-01: merge main if it moved; create and register `test/test_wp52_truth.cscript`; open `## 0.2.0` in CHANGELOG with `### New in WP-52`; run trials T-1..T-8; write `.ultraplan/research/trial-run-52.md`; maintainer checkpoint.

**WE**, after 52.6:

- (WE.1) Every item landed with its CHANGELOG line; every difference found is fixed, ruled (D-number) or in the help.
- (WE.2) `test/test_wp_allowance.py` green; the everyday run's time recorded.
- (WE.3) ROADMAP.md gains `## WP-52 · ... — DONE` with the user stories, the requirements by id and the gate line.
- (WE.4) On the maintainer's request: `make test-all PYTHON=/opt/homebrew/bin/python3.14`, then `make cert-release`.  Never `cert-all`.
- (WE.5) `test_wp52_truth.cscript` joins `_cert_release`; version 0.2.0 in `dash.ado`, `dash.pkg`, help.
- (WE.6) Commit `Close WP-52 (WP-52 WE)`; give the command `git checkout main && git merge --ff-only wp52`.
- (WE.7) Re-index GitNexus.  Run `/ultraplan update` to expand `section-53-00-outline.md` into WP-53's sections.

## Merge rules

- **R1 (truth script).** Blocks are appended above the marker line in section order, heads `S<MM> <item>: <what>`, case ids `Q52<MM>-<k>`.  Refusal, message and return-code checks for a family go in a new `test/test_graph_family.cscript` (52-04 creates and registers it).
- **R2 (served copy).** Code in a sibling file reaches the served app only through `_sibling_layer_lines`; nothing is added to the hand-kept constant list for it.
- **R3 (JS).** Any change to page JavaScript is followed by every Chrome test and re-derived digest pins, and is checked in headless Chrome by the section that makes it.
- **R6 (maps and lists).** Every new program has `version 19` and an entry in `test/program_coverage_map.py`; every new Python function an entry in `test/function_test_map.py`; every new file a line in `dash.pkg` and in the closed lists of research/codebase.md 3.10; every new Mata function called from ado code a name in `_dash_require_mata` or the new file's own guard.
- **R7 (fixtures).** Written by a committed extract script through `scripts/stata_slot.sh`; `_meta` complete; `git add -f`; named in a test.
- **R9 (pinned tests).** Flipped in place with a `Flipped:` line in the commit body; never deleted.  `test/test_suite_cases_kept.py`'s `FROZEN` moves only for a ruled change, with a `# old -> new` comment.
- **R10 (existing behaviour).** No command that works at the WP's base may draw differently at its close: 52-04 adds a replay test over the existing `bar` and `dot` fixtures; WP-54 adds one for histogram, kdensity, lowess, lpoly.
- **R14 (banned topics).** No Stata edition differences.  heatmap and sunflower are never listed as twoway plot types or twoway gaps; `dash heatmap` and `dash sunflower` exist only as WP-59 types (M20).  No matamatrix.  Tests drive only headless Chrome, opening files from disk; no local web server; nothing under `/` is listed or touched.

## Verification gates

- **G1 (section hand-back).** Each item's regression tests were red at the base (failure text saved) and are green; its cscript cases pass under the console binary; its image pairs are attached for every drawn difference (D90); new JS was checked in Chrome; commit messages carry no tooling or vendor names.
- **G2 (batch end, on request).** `make test-all` green with no skips.
- **G3 (WE).** Every item landed; allowance test green; ROADMAP written; version stepped; the maintainer has looked at the gallery pages for the WP's types.

## Phase 4 review (24nov2026): rulings, resolutions, accepted amendments

This part **overrides** everything above it and every section file where they differ.

### Maintainer rulings (P4-n)

| Id | Ruling |
|---|---|
| P4-1 | **Test time.** WP-52's speed work must find **45 seconds**, not 30.  Allowances in the everyday run, in wall seconds: WP-52 9 s; every later work package 4 s (ten packages after the split of P4-2: 9 + 9 x 4 = 45). |
| P4-2 | **WP-57 is split.**  57a: control charts, serrbar, cusum, cluster dendrogram, multivariate plots, meta-analysis plots, power, ciwidth, gsdesign and gsbounds graphs, lasso plots (version 0.7.0).  57b: treatment-effect plots, irtgraph, bayesgraph, bmagraph (version 0.7.1).  Each has its own W0, gate and close.  WP-58, 59 and 60 keep 0.8.0, 0.9.0, 0.10.0. |
| P4-3 | **Groups under a saved-page filter.** The groups and their order stay as first drawn and the values are re-counted.  The mark "(groups unfiltered)" shows only when a group emptied or the order would have changed.  A served dashboard re-forms the groups fully, with no mark. |
| P4-4 | **Highlight from elsewhere.** A bar, slice or box is highlighted when at least one of its member rows is in the selection; the others are dimmed. |
| P4-5 | **Model-based graphs: the numbers come from the serset of Stata's graph** ("Read the numbers from the serset from the graph").  dash runs Stata's own command with the graph not displayed, reads the plotted values from the graph's sersets, and draws them itself.  This is the standard source for every command Stata computes (M8); it is internal, so M3 is not touched.  WP-55's W0 measures the mechanism (serset names and order per command, labels, by() panels, several graphs from one command) and builds it once for WP-55 to WP-58. |
| P4-6 | **addplot() and plot()** are the command's own options: accepted and drawn as Stata draws them.  M9's no-overlay rule covers `||` and parenthesised plot groups only. |
| P4-7 | **Notebooks.** With `%dash on`, a cell holding `histogram v`, `kdensity v`, `lowess y x` or `lpoly y x` as Stata's command is drawn with the **command's** picture; `twoway histogram v` in a cell still gives twoway's.  The switch passes this to dash by an internal marker that users never type and the help does not offer as syntax (WP-54 chooses the marker; M3 stands). |

Earlier the same day (recorded in DISCOVERY R10-R13 and above as M15, M17, M20): sunflower = hexbin, heatmap allowed, Bokeh 3.9 allowed, saved-page tests for every type with a subset served or in notebooks.

### Architect resolutions (binding)

| Id | Replaces / adds | Resolution |
|---|---|---|
| A-1 | PD-52.6 | `_dash_first_words()` has columns `(word, second word or "", min of each, key, entry program, chooser)`.  Two-word commands (`sts graph`, `irf graph`, `fcast graph`, `fp plot`, `meta forestplot`, `cluster dendrogram`, `bmagraph <kind>`, `estat <sub>`) are rows with a second word.  `chooser` is empty or names a rule that picks the key from the model in memory (`estat coefplot`: ivqregress and sqreg in WP-55, hdidregress in WP-57b).  Commands whose graph is an option (`power`, `ciwidth`, `gsdesign`, `gsbounds`, `ltable`, `tabodds`, `strate`, `stci`, `varstable`, `roctab`) are rows too; what the command does without its graph option is ruled at that WP's W0. |
| A-2 | PD-52.6 | A row routes only while its key is in the active list `_dash_first_word_keys()`; a key becomes active in the commit that registers its drawing code.  Until then the word is refused as today.  52-04 ships with an empty list; tests switch keys on through the internal global `dash__fw_trial`. |
| A-3 | PD-52.6 | `dash_magic.py` cannot call Mata: it keeps its own word sets, and a test compares them with the table read from `dash_parse.mata`'s text.  For the families the rewriter **inserts** `dash ` before `graph bar`/`gr bar`/`graph dot` (the command reached is `dash graph bar`) and replaces the `graph` word for `hbar`; the guard that stops `twoway graph ...` becoming `dash graph ...` stays.  Family spellings are measured into `test/fixtures/wp52_command_words_truth.json` (trial T-3). |
| A-4 | M2 | `dash graph hbar` (and `dash graph box|hbox|pie|matrix`) is refused; `dash hbar` is the way in.  Which shortenings of `graph` count (`gr` only, or also `gra`, `grap`) follows trial T-3; `_dash_prefix_word`'s list is corrected to what Stata takes only by a ruling after T-3. |
| A-5 | PD-52.3, PD-52.4 | A registered mapper has the signature `(host, mapper, fig, source, yvar, xvar, options, view=None, color_idx=0)`, bound by the dispatch; the registry is per rendering namespace (each render is a fresh `__main__`).  `host` is built by `_dash_host()` and lists by name what siblings may use: `_kpi_statistic`, `_DASH_RP`, `_ROW_ID_COLUMN`, `_NONSELECTION_ALPHA`, `_DASH_MLABEL_TAG`, `_dash_warn_once`, `GlyphMapper._agg_member_ids`, the hover formatter, `_dash_legend_entries`, pandas, and **`host.siblings`**, through which one sibling reaches another's public helpers (commands -> families for `tebalance box` and `loadingplot`; extras -> families for donut, radialbar, waterfall; extras -> commands for the map shape reader).  Shared code lives in the earliest file set that needs it. |
| A-6 | PD-52.3 | `_dash_plot_type_names()` keeps returning the 44 twoway types; registered keys are returned only with `registered=True`.  `dash.pkg`'s "<n> twoway plot types" stays the twoway count. |
| A-7 | PD-52.3 | The Mata repair in `_dash_require_mata` drops every `_dash_*()` function, so the guard for a new Mata file (`_dash_require_graph_mata`) lives in that file set's `.ado` and reloads both files.  Where each new file installs (`_dash_graph.ado` probably under `PLUS/_/`) is measured by T-5; siblings are found on the ado-path, not "beside dash.ado". |
| A-8 | PD-52.5, PD-52.7 | How an entry program reuses `_dash_plot`'s graph-wide handling (about 1,400 inline lines) is decided at 52-04's audit checkpoint: route A, go through `_dash_plot` as one private segment (default), or route B, move a shared assembler out.  The family-program contract is `_dash_graph_k_<key>` taking four Mata string scalars by name.  A command of several layers is one graph with several plots; a grid of panels (`gladder`, `avplots`) is one graph whose panels use the by() panel machinery or a combine helper built in WP-54; several graphs from one command are registered under derived names, measured per command. |
| A-9 | PD-52.9 | `_dash_agg_shapes(frame, spec)` returns `(shapes, axis)`.  `spec` also takes `prefix`, `orient`, `geometry`, `rows`, `keep`, `level`, `exclude0` and the flags `ascategory`, `allcategories`, `groupyvars`, `assecondcategory`.  Kind `box` (WP-53) adds a second table of outside values, one row per data row.  Engine drawing interfaces: `_dash_cat_axis(fig, axis, look, host)`, `_dash_shape_layer(fig, source, spec, look, host, view=None, color_idx=0)`, `_dash_shapes_update(r, frame, host)`. |
| A-10 | PD-52.10 | The click writes member row ids to the object linked highlighting reads (`_linked_scatter_view` / `_brush_filter_views` over the row-id column), which T-6 names exactly; `_wire_brush_callbacks` is the KPI callback and is not the target.  P4-4 is the reverse rule. |
| A-11 | PD-52.11 | P4-3.  For computed commands (WP-54) and Bokeh-only aggregated types (WP-59) the outline's W0 decides per type between a saved-page recount and the "not updated" mark; each recount added to the page script falls under R3. |
| A-12 | PD-52.12 | Soft caps are not rows of `_dash_limit_table` (three tests read its `key=default,ceiling` form): they are a second local `key:cap:ceiling`, a second dict `_DASH_WARN_LIMITS`, `_dash_limits(..., kind="warn")` and `_dash_soft_cap` (ado and Python).  `bar_shapes` starts at 5,000 and is measured in 52-06; `graph dot`'s guide dots count toward it.  `matrix_panels` moves to WP-53's W0. |
| A-13 | PD-52.13 | P4-1.  The record of timings is kept in `test/wp_allowance.json`, written by `scripts/wp_allowance.py` (owned by 52-02), so the test runs anywhere.  Split of WP-52's 9 s: 52-05 3 s, 52-06 3.5 s, 52-07 1.5 s, 52-08 1 s; anything over goes to the batch or release tier. |
| A-14 | PD-52.16 | Before any guard or Mata call, `dash` holds the caller's r() and e() where the routed command needs them (marginsplot exits 301 unless r(cmd) is margins) and hands them to the entry program.  Data-drawn commands return r() values computed by dash to a stated tolerance; `generate()` variables and exact-value parity are measured at WP-54's W0.  A command that also prints a table prints Stata's own. |
| A-15 | PD-52.17 | The skeleton refuses `||` only; a leading parenthesis belongs to the family grammar (`graph bar (mean) mpg`). |
| A-16 | PD-52.2 | The commands file set is created by WP-54's first section, the extras set by WP-59's.  WP-60's interaction tools are options on existing graphs and on build/serve, so they add hooks in `dash.ado`, `dash_parse.mata` and `dash_render.py`. |
| A-17 | M14, manifest | 52-06 writes the default scheme's bar entries, 52-07 its dot entries (`dot_num_dots`, gaps, `dot_rectangle`, `color dot_area`, `extend_dots`, `p#dot`); the extractor writes them "for stcolor only" until WP-53 does all shipped schemes, and 52-08's help says the others fall back.  WP-53 also covers matrix entries; WP-56 the `sts_risktable` entries. |
| A-18 | manifest | Owns, added: 52-01: the hygiene and pin test files for `test_wp52_truth.cscript`, `test/test_graph_family_truth.py`, `test/fixtures/wp52_command_words_truth.json`, the T-7 handoff files.  52-02: `scripts/wp_allowance.py`, `test/conftest.py` (collection or fixture cuts).  52-04: `test/test_no_orphans.py` (the new files are unreachable until then).  52-05: `_BRUSH_JS`, the stale suffix and status text, the table branch, the served hook in `dash_render.py`.  52-06: the measured `bar_shapes` value. |
| A-19 | PD-52.18 | The gallery gets a families mode (`scripts/corpus/gallery.py --families`; pages `graphbar.html`, `hbar.html`, `graphdot.html`), leaving the twoway corpus and its pages untouched; later WPs reuse it. |
| A-20 | R7, R14 | A hash-list fixture that pins a scheme file is exempt from "written by an extract script".  No automated test contacts a map tile service. |
| A-21 | WP-57b | `bmagraph varmap` is drawn by Stata with twoway `rbar` layers (`_/_bmagraph_varmap.ado` 292-305, to confirm by trace); it needs no WP-59 code and stays in 57b. |
| A-22 | CHANGELOG | The WP's heading is `## 0.2.0, unreleased` until WE dates it, unless a test refuses an undated heading (then W0 uses the fallback 52-01 gives). |

### Sections these change

- 52-02: target 45 s (was 30); allowances per P4-1; record per A-13.
- 52-03: A-5, A-6, A-7.  52-04: A-1, A-2, A-4, A-8, A-12, A-15.  52-05: A-9, A-10, A-11 (P4-3, P4-4), A-13.  52-06, 52-07: A-13, A-17.  52-08: A-3, A-17, A-19, A-22.
- Outlines: 54 (P4-6, P4-7, A-14), 55 (P4-5), 56 (P4-5, A-17), 57 (P4-2, A-21), 59 and 60 (A-5, A-11, A-16, A-20).

Each file carries a pointer line to this part under its title.

## Phase 5 validation (24nov2026): two gaps closed

| Id | Gap | Resolution |
|---|---|---|
| A-23 | "A page with a new graph opens about as fast as a comparable twoway page, measured once per work package" (PRD section 8) had no task. | WE.2 of every WP also measures, with trial T-8's harness, the page-open time of one page per new type against a twoway page of the same rows, and records both in the ROADMAP entry.  For WP-52: `graph bar ..., over()` against `twoway bar` on the same data.  52-08's WE tasks include it. |
| A-24 | M17 (a type may need Bokeh 3.9) had no mechanism. | `_dash_register_types(table, host=None, min_bokeh=None)`: a table registered with `min_bokeh="3.9"` is routed only when the running Bokeh is at least that; otherwise the type stops with `dash: <type> needs Bokeh 3.9 or later; run dash_setup to update`, r(198).  No WP-52 type uses it; 52-03 adds the argument and one test. |

## Update of 03dec2026: after the architecture consolidation

This part **overrides** everything above it and every section file where they differ.  It applies `.archplan/HANDOVER.md` (the consolidation's hand-over) and the maintainer's rulings made between 25nov2026 and 03dec2026.  The section files and outlines were rewritten to agree with it on 03dec2026; where one still differs, this part wins.

Code state the plan now starts from: main at `a744871a` (pushed 03dec2026).  `dash.ado` is 18,366 lines, `dash_parse.mata` 17,318; the renderer is `dash_render.py` (guards and loader) plus 19 parts `dash_render_<name>.py` run in one namespace in the order of `_DASH_RENDER_PARTS`.  Anchors in this plan name a program or function and its file, never a line number; find one with `grep -n "<name>" dash.ado dash_parse.mata dash_render*.py`.

### Maintainer rulings since the plan was written

| Id | Ruling | Date |
|---|---|---|
| U-1 | **The served application is suspended.** `dash serve` and `dash build, server` are refused; the served code is kept and never removed; served tests live in `test_<x>_served.py`, are not collected, and are never run.  It returns only on the maintainer's word, by `.archplan/served-revival.md`. | 25nov2026, 01dec2026 |
| U-2 | **Tests cover graphs and statistical estimates only.**  No test of a document, a planning or tracking file, help wording, a file's size, housekeeping, the suite's own scripts, or source text.  Kept: the old-Python check, the secret-key check, and every test that holds a graph unchanged.  A test is never written twice; when behaviour changes the existing test is rewritten, not joined by a new one; a helper lives in a helper module. | 02-03dec2026 |
| U-3 | **The two time guards the consolidation missed are accepted** (`dash scatter` about 13% slower in a Stata session; a saved page's build at the 5% limit). | 03dec2026 |
| U-4 | **Full suites run only on the maintainer's request**; the everyday run must finish in under five minutes, and a run that does not is reported with its bottlenecks. | standing |

### Architect resolutions (binding; U-n above are the maintainer's, A-n here are the architect's and the maintainer may overrule any of them)

| Id | Replaces | Resolution |
|---|---|---|
| A-25 | PRD scope, M15, PD-52.4, PD-52.15, R2, GW-2 | **Scope while the served application is suspended (U-1).**  WP-52 to WP-60 deliver every type in saved pages and notebooks.  Nothing is built, hooked or tested for the served application: no served emission, no served recompute, no `test_<x>_served.py` file.  Each thing the served application would need is written once, as a line in the list "Deferred until the served application returns" at the end of the section or outline that would have built it, so the return can pick them up.  Help and CHANGELOG say "saved pages and notebooks". |
| A-26 | M15, M16, PD-52.13, PD-52.14, R6, R9, G1, G3, A-13, A-18, P4-1, TS-1, TS-2, T-7 | **Tests under U-2.**  Per type: saved-page tests that build the graph and hold it to Stata's measured answers (positions, sizes, labels, statistics, return codes and messages from a run), image pairs for every drawn difference (D90), certification cases in the WP's truth script, and for the named subset a notebook test and a headless-Chrome test of what only a browser shows (click, filter recount).  Not written: tests of help or CHANGELOG wording, of README, gallery or guide text, of file lists, of source text, of the suite's scripts; the allowance file and its test; `test_suite_cases_kept.py`, `test_test_tiers.py`, `test_no_orphans.py` and `test_program_coverage_map.py` (all deleted 03dec2026).  `test/function_test_map.py` still has its test, so every new Python function gets its entry there.  R9 is withdrawn: a changed behaviour rewrites its test. |
| A-27 | 52-02 whole, P4-1, PD-52.13 | **Test time.**  Section 52-02 is retired.  The speed cut and the per-package allowance were sized for an everyday run of 284.6 s; the run was 182 s at the consolidation's close and has since lost about 3,700 cases (not timed again).  What stays is M16 and U-4: the everyday run's time is recorded at each WP's start and close when the maintainer asks for the run, and a test that makes it slow goes to the batch or release tier.  Batch 52.1 is section 52-03 alone. |
| A-28 | PD-52.2 (Python files), PD-52.3, PD-52.4, A-5, A-24, R2, trial T-5 (Python half) | **A new family's Python code is a renderer part.**  `dash_render_graph.py` (families, WP-52), `dash_render_cmd.py` (commands, WP-54) and `dash_render_extra.py` (Bokeh-only, WP-59) are each a new entry in `_DASH_RENDER_PARTS`, loaded after `glyphs` and before `axes`, in that order.  A part runs in the renderer's one namespace: it uses every earlier name directly and later parts use its names.  There is no sibling loader, no registry, no `host` object and no `host.siblings`: `_dash_load_sibling`, `_dash_register_types`, `_dash_host` and `_sibling_layer_lines` are not written.  A part is covered by everything that already handles `dash_render_*.py` (the reload key in `dash.ado`, the loader, `dash.pkg`, `dash_setup`'s file check, lint, the release gate).  New code may use the standard library, numpy, pandas, bokeh and the engine (`py_mini_racer`, which `dash_setup` installs).  The Bokeh floor of M17 is a column of the first-word table (A-30), checked where the word is routed. |
| A-29 | PD-52.1, A-6, Interfaces (`map_gbar` ...) | **Drawing the new types.**  The twoway tables stay as they are: `tables/plot_types.tsv` keeps its 44 rows, `_dash_glyph_dispatch` its entries, and `_dash_plot_type_names()` its answer.  The families have their own table, `_dash_family_dispatch(mapper)` in `dash_render_graph.py`, read by the drawing code after the twoway tables.  `gbar`, `ghbar` and `gdot` (and WP-53's `gbox`, `ghbox`, `gpie`) are rows of one skeleton, `GlyphMapper._map_shapes` with the row table `_SHAPE_ROWS`, written the way `_map_fit` and `_FIT_ROWS` are; the mapper keeps the signature every twoway mapper has. |
| A-30 | PD-52.6, A-1, A-2, A-3 | **First words are a table.**  `tables/first_words.tsv` holds one row per first word: `word, second word, minimum of each, key, entry program, chooser, active, minimum Bokeh`.  `scripts/gen_tables.py` writes from it the Mata function `_dash_first_words()` in `dash_parse.mata`, the `Supported:` words of the refusal, and `dash_magic.py`'s word sets (so no test compares two hand copies).  A row is routed only when `active` is 1; a key is switched on in the commit that lands its drawing code.  The family option tables of PD-52.7 are rows in `tables/` as well, with the measured fixture as their source. |
| A-31 | A-8, tasks 52-04-06 and 52-04-07 | **`_dash_graph` calls the existing stages.**  `_dash_plot` is now 374 lines calling twelve `_dash_plot_*` stages, and `_dash_process_segment` eight `_dash_seg_*` stages.  The audit and the two-route checkpoint are replaced by this choice: `_dash_graph` parses its own grammar, then calls `_dash_plot_after_opts`, `_dash_plot_graph_checks`, `_dash_plot_axis_checks`, `_dash_plot_validate`, `_dash_plot_by_panels`, `_dash_plot_saving_name`, `_dash_plot_gopts_json`, `_dash_plot_graph_json` and `_dash_plot_route`, handing locals over with `_dash_stg_put` and `_dash_stg_get` as `_dash_plot` does.  52-04 confirms each stage takes a one-plot family graph unchanged; a stage that does not is the one place a ruling is asked for.  The graph-option list is `_dash_gk_list`. |
| A-32 | PD-52.9, PD-52.11, A-9, D-52-05.c, D-52-05.i, TR-52-05.8, SE-1, SE-5 | **The shape rule is written once, as page JavaScript.**  `dash_agg_shapes` is a function of the page script; the build calls it through the engine (`_dash_js`), so first draw and filter recount are the same code.  Statistics come from the page's `dash_kpi_of` and `dash_kpi_moments`, which the build already uses.  There is no Python `_dash_agg_shapes` beside it; if a Python name is kept as the caller, it is registered as an engine pair in `test/js_twins.py`.  The recount attaches to the one filter callback a page has (`_dash_filter_callback`).  The engine's drawing helpers of A-9 (`_dash_cat_axis`, `_dash_shape_layer`, `_dash_shapes_update`) are Python in `dash_render_graph.py` and take no `host`.  Trial T-6 is run against the code as it is now (the click path's names are in `dash_render_renderer.py` and `dash_render_filters.py`). |
| A-33 | R10 | **Proof that today's commands are unchanged** is the output record, not a replay test.  Every section's verify step runs `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` (186 entries under both Bokeh versions and the page functions, about 28 s).  The full check (`arch-check`, about 8 minutes) and the pictures (`arch-check-pixels`, about 10 minutes) run at a batch end on the maintainer's request.  Allowed to differ, stated in advance: 52-04 changes the refusal text of `dash graph bar`, `dash graph dot` and `dash hbar`; 52-05 adds functions to the page script, so the page-function record gains entries and every page's script text changes while its models do not.  Any other difference is a regression.  A baseline change is logged in `.archplan/BASELINE-CHANGES.md`.  The new types join the record's inputs in the section that lands them (52-06, 52-07). |
| A-34 | R3, R6 | **Guards the consolidation added**, which every section obeys: the stage hand-over (`_dash_stg_put`, `_dash_stg_get`); the tables (`tables/*.tsv` then `scripts/gen_tables.py`, never an edit between generated markers); helper modules (`test/<x>_helpers.py`, `test/common_helpers.py`; no test file reads another); `_DASH_RENDER_PARTS`; engine pairs (`test/js_twins.py`).  R6 now reads: every new program has `version 19`; every new Python function an entry in `test/function_test_map.py`; every new file a line in `dash.pkg`; every new Mata function called from ado code a name in its file set's guard. |
| A-35 | Batch steps, commands | **Commands.**  The whole-suite script allows 12 processes.  Batch step (k.3) no longer union-merges `program_coverage_map.py`.  (k.6) is `GITNEXUS_LBUG_BUFFER_POOL_SIZE=4294967296 node .gitnexus/run.cjs analyze --index-only --max-file-size 8192`.  The plan folder `.ultraplan/` is untracked, so local main is moved with `git fetch . <branch>:main`. |
| A-36 | PRD section 8, A-23 | **Speed per command.**  The starting figure for any per-command budget is `dash scatter` at 0.120 s in a Stata session (03dec2026).  A-23's page-open measurement stays, recorded in the ROADMAP entry; no test holds it. |

### What each file changed on 03dec2026

- `PRD.md`, `PLAN.md`: scope per A-25; architecture per A-28 to A-32; 52-02 retired.
- 52-01: trials T-5 (Python half) and T-7 dropped; T-6 re-aimed; W0 no longer creates hygiene or pin tests.
- 52-02: retired (A-27); the file is kept as a short record.
- 52-03: rewritten for A-28 and A-29; served emission deferred.
- 52-04: rewritten for A-30 and A-31.
- 52-05: rewritten for A-32; served recompute deferred.
- 52-06, 52-07: mappers per A-29; tests per A-26; served tests removed.
- 52-08: wording tests removed; "served dashboards" wording removed.
- Outlines 53 to 60: file route per A-28; anything recounted after a filter is page JavaScript run by the engine (A-32); served subsets moved to the deferred list (A-25); allowance lines removed (A-27).

### Corrected interfaces (replaces the Interfaces table's rows of the same name)

| Name | Where | Contract |
|---|---|---|
| `tables/first_words.tsv` | new | A-30. |
| `_dash_first_words()` | `dash_parse.mata`, generated | string matrix, one row per first word. |
| `_dash_graph` | `_dash_graph.ado` | as before; calls the stages of A-31. |
| `dash_render_graph.py` | new part in `_DASH_RENDER_PARTS` | A-28. |
| `_dash_family_dispatch(mapper)` | `dash_render_graph.py` | dict internal key -> bound mapper method. |
| `GlyphMapper._map_shapes`, `_SHAPE_ROWS` | `dash_render_graph.py` | A-29; `map_gbar`, `map_ghbar`, `map_gdot` are its rows. |
| `dash_agg_shapes` (JavaScript) | the page script (`dash_render_filters.py`) | A-32; `spec` and the returned `(shapes, axis)` as A-9 describes. |
| limit rows of kind `warn` | `_dash_limit_table` (`dash.ado`), `_dash_limits` (`dash_render_core.py`) | A-12. |

Withdrawn names: `_dash_load_sibling`, `_dash_register_types`, `_dash_host`, `ServerAppBuilder._sibling_layer_lines`, `test/wp_allowance.json`, `test/test_wp_allowance.py`, `scripts/wp_allowance.py`.

### Section manifest and batches (replaces the tables above)

| Section | Batch | Depends on | State |
|---|---|---|---|
| 52-01 trial runs and start | 52.0 | -- | done 04dec2026, ruled D93-D100 |
| 52-02 test speed and allowance | -- | -- | retired (A-27) |
| 52-03 the new part and the Stata file set | 52.1 | 52-01 | done 04dec2026: `9213df91` (GW-1), `a14c6289` (GW-3) on `wp52` |
| 52-04 entry words and the `_dash_graph` skeleton | 52.2 | 52-03 | done 05dec2026: `643e95e3` (EN-1), `e8c4c2dc` (EN-2), `072fc69f` (EN-3 soft caps), `b8209aa7` (EN-3 entry program) on `wp52`; N-2, N-3, N-5 ruled 04dec2026 |
| 52-05 the shape engine | 52.3 | 52-04 | done 06dec2026: `69e9fd15` on `wp52`, one commit and one Chrome run (ruling R-4); one statistics function for cards and graphs (R-1; a card's `sum` under analytic weights follows collapse, ruling of 06dec2026, second commit); page sizes reported, no limit (R-3); the served recompute hook deferred (R-2, R-5); block S05 passes; both model records re-taken (BASELINE-CHANGES 19) |
| 52-06 graph bar and hbar | 52.4 | 52-05 | done 07dec2026 on `wp52`: `5316ffb2` GB-1, `aedd55d3` GB-3, `e9931fae` GB-4, `db2d7b8e` and `ec824bb7` (pair fixes, baselines), `55fb7a4b` GB-2 (every option drawn, D103), `1c0f99ff` GB-5 (r(filename) alone; cap 10,000), `dce2a938` GB-6 (24 pairs inside D89, `docs/bugs/pairs/gbar-summary.md`; Chrome and notebook tests; output record group `family`).  Rulings D101, D102 (first pairs, will not be fixed), D103.  Open: model baselines' full digests stale since GB-2 (re-taken on the maintainer's word); `lalign()` not drawable; undocumented suboptions taken silently. |
| 52-07 `graph dot` | 52.5 | 52-06 | |
| 52-08 notebook rewriter, help, gallery, guide, version, close | 52.6 | 52-06, 52-07 | |

### Reconciliation after the section rewrites (03dec2026)

The sections were rewritten side by side; these points settle what they left open between them or found against the code.  They are part of the update and binding.

| Id | Point | Resolution |
|---|---|---|
| A-37 | **Can `_dash_graph.ado` call the stages of `dash.ado`?  Not verified, and the largest open risk.**  In Stata a program defined in an ado-file after the first is private to that file once the file is loaded from the ado-path; the certification scripts `run` the file, which would hide it. | Trial T-5 of 52-01 answers this first, with dash loaded from the ado-path: a second ado-file calls `_dash_plot_saving_name`.  If the call fails, A-31 changes shape and the maintainer rules among: (a) the family grammar stays in `_dash_graph.ado`, which only parses and hands the pieces back, and a short program in `dash.ado` runs the stages (the architect's proposal); (b) `_dash_graph` is defined in `dash.ado`; (c) each stage both files need moves to its own ado-file.  52-04 does not start before this is ruled. |
| A-38 | A-33 said 52-04 changes the refusal text of the three family words. | Wrong: every row of `tables/first_words.tsv` is inactive at 52-04's close, so nothing a user sees changes there.  The refusals change in 52-06 (`graph bar`, `hbar`) and 52-07 (`graph dot`), and the Stata units that type them differ in the full check from then on. |
| A-39 | A-30 said the table writes the refusal's `Supported:` words. | The `Supported:` literal (in `_dash_seg_plottype`) is left alone, because a test reads its words as twoway plot types.  The refusal gains a second line, `Also:`, printed from the generated `_dash_first_words()` for the active rows.  `scripts/gen_tables.py` gains `dash_magic.py` (one generated constant, `_FIRST_WORDS`) and `dash_graph.mata` in its file list. |
| A-40 | Which section owns `_map_shapes` and `_SHAPE_ROWS`, and where the family table is read. | 52-03 lands the empty `_dash_family_dispatch` and its lookup: in `_dash_add_glyph` (`dash_render_renderer.py`), only after the twoway tables miss.  52-05 lands the skeleton `GlyphMapper._map_shapes` and an empty `_SHAPE_ROWS`.  52-06 and 52-07 add rows.  `test/test_server.py::TestTheServerDispatchesThroughTheSharedTable::test_every_shipped_plot_type_has_a_mapper` is rewritten in 52-06 to read both tables. |
| A-41 | File names two sections gave differently. | The command-word fixture is `test/fixtures/wp52_command_words_truth.json`.  The family option table is `tables/family_options.tsv`.  The note for an option that is accepted and not drawn is printed by one program, written in 52-06 and used by 52-07. |
| A-42 | A-10 said `_wire_brush_callbacks` is the KPI callback and not the click's target. | It also wires histogram bars to the rows they count (`_dash_bin_raw`, the `<prefix>_bin_rows` column, the first branch of `_BRUSH_JS`).  That route exists today and is the click's first candidate; trial T-6 confirms it. |
| A-43 | A-32 listed `_dash_shapes_update` among the drawing helpers. | Its only use was the served recompute; it is not written and is on 52-05's deferred list. |
| A-44 | How the new types enter the output record while nothing served is built. | A family entry holds the saved parts only (`saved`, `saved_after`).  `scripts/arch/inputs.py` gains a group `family`. |
| A-45 | How a test switches an inactive first word on. | By replacing `_dash_first_words()` in memory for the script's session; shipped code reads no switch.  Grammar cases written before a key is active call `_dash_graph <key> ...` directly. |
| A-46 | Trial record. | `.ultraplan/research/trial-run-52.md` is on disk only, because the plan folder is untracked; the measured answers that code depends on are in the committed fixtures.  Ruled 04dec2026 (D100): also kept in git as `.archplan/wp52-trial-run.md`. |
| A-47 | A-37 said the call from `_dash_graph.ado` into `dash.ado`'s stages was not verified. | A second ado-file cannot call a program defined inside `dash.ado` (T-5, rc 199).  Route (a) (D93). |
| A-48 | A-32 did not say which block of the page script holds `dash_agg_shapes`. | Inside `_FILTER_JS`, outside the two slices the brush script copies (D94). |
| A-49 | A-12 started `bar_shapes` at 5,000. | 50,000, measured again in 52-06 (D95). |
| A-50 | G1 named no owner for graph-family picture pairs. | 52-05: `scripts/svg_truth.py` readers; 52-06: the corpus tools (D96). |
| A-51 | PD-52.17 gave the four WP-53 words no shortening. | `dash mat` to `dash matri` are accepted, as Stata accepts `graph mat`; `box`, `hbox`, `pie` in full only (D108). |
| A-52 | TR-53.10 posted the r() results T-53.3 records. | None of the four leaves any: `r(filename)` only. |
| A-53 | [S] A.5: `half` gives r(198). | Refused only with `diagonal()`, in Stata's words; drawn otherwise (D109). |
| A-54 | M14: scheme entries by the intensity rule. | s1rcolor's fills fit no intensity: 53-02 records them from its SVGs. |
| A-55 | D96 named owners for bar pairs only. | `svg_truth.py` readers: 53-03 (boxes), 53-05 (wedges), 53-07 (cells); corpus tools: 53-04, 53-05, 53-07. |
| A-56 | TR-53.7 took the soft-cap row `matrix_panels` as existing. | 53-07 adds it, threshold 132 panels (D104). |
| A-57 | TR-53.4 assumed Stata's slice angles are the shares. | Stata rounds each slice to a whole degree; dash draws the exact shares (D110, inside D89). |
| A-58 | TR-53.6 drew a matrix as a grid of n*n panel figures. | One figure a matrix on the graph's one source: place columns a variable, a scatter a cell (D111, section 53-07 "As built"). |

### Open for the maintainer (none blocks 52-01)

| # | Question | Where | Architect's proposal |
|---|---|---|---|
| 1 | A-37, if the trial shows a second ado-file cannot call the stages. | 52-01 checkpoint | option (a).  Ruled 04dec2026: (a) (D93) |
| 2 | Seven statistics `graph bar` takes that the page's statistic function does not compute (`rawsum`, `sebinomial`, `sepoisson`, `first`, `last`, `firstnm`, `lastnm`), and `pweight`. | 52-05 R-1 | compute them in the shape's own page function; `dash kpi` unchanged |
| 3 | Three inline pieces of `_dash_plot` that `_dash_graph` needs (the resets at its head, by()'s value check, the drop of `dash__g_by`): copy, or move into programs both call. | 52-04 N-2 | move.  Ruled 04dec2026: move (`_dash_plot_reset`, `_dash_plot_by_value`, `_dash_plot_qual_drop`) |
| 4 | An unknown option on a family graph reaches a message that names twoway. | 52-04 N-3 | the family grammar refuses unknown options before the stages run, in Stata's words for that command.  Ruled 04dec2026: so; built once, in `_dash_family`, before the stages |
| 5 | `over()` variables are not among the variables the data export finds. | 52-04 N-5 | add one key.  Ruled 04dec2026: one key, `"vars"`, blank-separated, written by `_dash_family` |
| 6 | Is added page-script size only reported, or limited? | 52-05 R-3 | reported |
| 7 | Bar labels and the dot guide after a filter recount may need page script outside 52-05. | 52-06, 52-07 | allow it, under R3 |
| 8 | `_DASH_STALE_STATUS_HTML` ends "dash serve does" while serve is refused. | 52-05 R-5, WP-55 | drop those words |
| 9 | `dash.pkg` and README still describe `dash serve` as working. | 52-08 | correct them in 52-08 |
| 10 | The example do-files' version lines (stepping them changes three record entries). | 52-08 | step them and log the baseline change |
| 11 | Tests of the gallery builder's new functions: CLAUDE.md rule 3 asks for them, U-2 reads against tests of scripts. | 52-08 | none, by U-2 |
| 12 | `test/test_packaging.py` keeps hand lists of shipped files; `test/test_js_twins.py` and `test/test_help_claims_8.py` keep count and wording tests that survived the 03dec2026 removal. | 52-03, 52-05, 52-08 | delete those tests under U-2 rather than update them |

## 53-01 checkpoint (09dec2026): maintainer rulings

Trial record: `research/trial-run-53.md` (in git as `.archplan/wp53-trial-run.md`).

| # | Ruling | Asked as |
|---|---|---|
| D104 | A large matrix is warned of and drawn; `matrix_panels` warns above 132 panels (more than 12 variables). | Q-53.2 |
| D105 | `dash_agg_shapes` returns a second table for kind `box`: outside values, one row per outlying data row with the page's row id; the filter recount refreshes both sources.  PD-52.9 is amended so; bar and dot keep one table. | Q-53.3 (option A) |
| D106 | The matrix scheme entries are read under all 26 schemes. | Q-53.4 |
| D107 | No dash-only extras in WP-53.  Under a filter a pie keeps the unfiltered categories' colours and legend keys, a slice at zero included. | Q-53.5, Q-53.6 |
| D108 | `dash mat` to `dash matrix` are accepted. | A-51 |
| D109 | `half` is refused only with `diagonal()`. | A-53 |
| D110 | Pie slices are drawn at their exact shares, not Stata's whole degrees. | A-57 |
| D111 | `dash matrix` is one figure, not a grid of figures: a brush marks every cell, zoom and pan move the whole matrix, the cells keep their build-time scales after a filter move.  Accepted by the user 09dec2026. | A-58 |

Q-53.1 needed no ruling (the quartile rule is matched exactly).  Next: batch 53.1, sections 53-02 and 53-03.

## Batch 53.1 (09dec2026): done

53-02 (`f76516c3`) and 53-03 (`387f3f19`) landed on `wp53`; their section files are section-53-02-scheme-entries.md and section-53-03-box-engine.md.  A-54 is withdrawn: s1rcolor's box and pie fills are intensity blends toward black and the one rule reproduces all 26 schemes.  Found and fixed: graph dot and hbar under economist (axis sides, grid, guide; BUGS.md).  Next: batch 53.2 (53-05, then 53-04).

## Batch 53.2 (09dec2026): done

53-05 (`76882ee6`) and 53-04 (`f5de4f0c`) landed on `wp53`; their section files are section-53-05-pie-engine.md and section-53-04-box-hbox.md.  `dash pie`, `dash box` and `dash hbox` are live first words.  Found and fixed while building 53-04: an over()'s total left out the rows missing the level; caps on a box's own end; a typed color's fill intensity; `yvaroptions(total)` is drawn.  Closed under D89: `capsize()` end ticks; boxes up to 0.6% of the graph from Stata's beside a legend.  Open: a graph family's legend swatches at four fifths of Stata's size (BUGS.md).  Next: batch 53.3 (53-06 pie options, 53-07 matrix grid).

## Batch 53.3 (09dec2026): done

53-06 (`4f5232a7`) and 53-07 (`7d06f9ed`) landed on `wp53`; their section files are section-53-06-pie-options.md and section-53-07-matrix-grid.md.  `dash matrix` is a live first word.  The matrix is one figure on one source, not TR-53.6's grid of figures (A-58 / D111, accepted by the user 09dec2026; section 53-07, "As built").  Twelve image pairs closed under D89.  Open (BUGS.md): two axes' ticks in a twelve-variable matrix; the options of 53-08 are noted, not drawn.  Next: batch 53.4 (53-08, matrix options): expand from the outline first.

## Batch 53.4 (09dec2026): done

53-08 (`d5540c09`) landed on `wp53`; its section file is section-53-08-matrix-options.md ("As built", and the speed record: twelve variables build in 0.73 s and draw in the browser by 1.2 s).  `dash matrix` draws diagonal(), diagopts(), maxes(), the bare axis options, scale(), iscale(), jitter(), jitterseed(), bmsymbol() and by().  Thirteen image pairs closed under D89.  Open (BUGS.md): trunk's ticks in a twelve-variable matrix (the natscale model); the small remainder of the axis options (minor labels' size, ttitle(), tick-moving suboptions).  Next: batch 53.5 (53-09, documents, notebook, close): expand from the outline first.

## Batch 53.5 (09dec2026): built, close pending

53-09's items DC-1 to DC-5 landed on `wp53` (`46901894`, `b3b42ba2`, `92be075c`, `7a0209ac`, `c38861ca`, `c196bade`); the section file is section-53-09-docs-notebook-close.md ("As built").  Version 0.3.0.  WE.1-WE.3 and WE.5 are done in the working tree (ROADMAP.md, Makefile, test/run_all_cscripts.do), not committed: the commit `Close WP-53 (WP-53 WE)` waits for the maintainer's word on the closing suites (WE.4).  After the close: WP-54, expand `section-54-00-outline.md`.

## WP-53 closed; batch 54.0 (10dec2026): trial run done, rulings pending

WP-53 closed at `bc5201ee` on `wp53` (the closing suites were not requested and not run).  Branch `wp54` cut from it.  Section 54-01 (section-54-01-trial-run-w0.md) ran: W0 `f70d89cf`, measuring scripts and six tables `1e5c3727`, record `b36f3f40` (`research/trial-run-54.md`, in git as `.archplan/wp54-trial-run.md`).  Proposed amendments A-59 to A-64 and the open questions Q-54.1, Q-54.3, Q-54.6, Q-54.7 wait for the maintainer; Q-54.2 and Q-54.4 are answered by P4-6 and P4-7, Q-54.5 by measurement.  Next: batch 54.1, section 54-02 (cmd-files-split), after the rulings.

## 54-01 checkpoint (10dec2026): maintainer rulings

| # | Ruling | Asked as |
|---|---|---|
| D112 | r() and `generate()` variables of kdensity, lowess and lpoly come from Stata's own command run with `nograph`; dash computes only the picture. | Q-54.1 |
| D113 | Under a saved page's filter every WP-54 command is computed again in the page from the kept rows, by the page function the build runs. | Q-54.3 |
| D114 | The forced-aspect layout piece moves to WP-56's first section. | Q-54.6 |
| D115 | `nograph`: no graph registered, no file, no `r(filename)`; r() and the variables are left. | Q-54.7 |
| D116 | Amendments A-59 to A-64 accepted as written in `research/trial-run-54.md`. | A-59..A-64 |

Q-54.2: P4-6 with A-62.  Q-54.4: P4-7.  Q-54.5: measured, A-59.  Next: batch 54.1, section 54-02.

## Batch 54.1 (10dec2026): done

Section 54-02 (section-54-02-cmd-files-split.md) landed at `cea453be` on `wp54`: `_dash_cmd.ado`, `dash_cmd.mata`, `dash_render_cmd.py`, `tables/cmd_options.tsv`, `_dash_cmd_word`, the split's call in `dash`.  Nothing draws differently.  A-65: `_dash_cmd_split` is reached as `_dash_cmd split`, and `_dash_cmd` is not rclass (the user's r() is kept).  A-66 was withdrawn 10dec2026: twoway's lowess takes `bw()`, `m`, `now` too, so no such spelling exists.  Next: batch 54.2, section 54-03 (cmd-framework).

## Batch 54.2 (10dec2026)

Section 54-03 (section-54-03-cmd-framework.md) landed at `b0208ad5` on `wp54`: the twelve first-word rows, `_dash_cmd_run`, the ride through twoway's stages, `_dash_cm_tag`, `_dash_cmd_data`/`_dash_cmd_layer`, the page's `dash_cmd_data` and the filter branch.  A-67: `quantile` moved forward from 54-09 as the framework's carrier and is a live first word; a command form is several plots, one a layer (D-54-03.a).  Deferred to their first users: the four type words' route (54-04), `generate()`, `nograph` and results through Stata's command (54-05).  quantile is not yet in the output record's inputs (D-54-03.e).  Found and fixed: a scatter after `dash matrix` was drawn as that matrix (BUGS.md).  Next: batch 54.3, sections 54-04 (histogram-command) and 54-05 (kdensity-command).

## Batch 54.3 (10dec2026)

Sections 54-04 (histogram command) and 54-05 (kdensity command) built on `wp54`.  The four type words' route is in (`_cw_active` rides the first-word family block); histogram and kdensity are active in `tables/cmd_options.tsv`.  Layers twoway already draws stay twoway's own plots; the command adds only what twoway cannot draw (D-54-04.a).  Truth script blocks S04 and S05; thirteen image pairs, twelve "cannot be seen".  Found and fixed: marker labels above or below a point drawn mirrored since WP-47 MS-15 (`_apply_mlabel_opts`, impact CRITICAL); a command layer scaling axes by its stand-in variables.  Open in BUGS.md: the bars' legend key under by() with addlabels; a top label cut by the page's edge.  Next: batch 54.4, sections 54-06 (lowess-lpoly-command) and 54-07 (layout-pieces).

## Batch 54.4 (10dec2026)

Sections 54-06 (section-54-06-lowess-lpoly-command.md, `18e86edd`) and 54-07 (section-54-07-layout-pieces.md) built on `wp54`: the lowess and lpoly commands; the panel grid with shared outer titles (a by() graph routed by `_dash_panel_grid_route`) and the label axis.  Three by()/command-layer bugs found and fixed (BUGS.md).  The output record's pages with filters or a by() title differ from the baseline; not re-taken.  Next: batch 54.5, section 54-08 (probability plots: qnorm, pnorm, qchi, pchi with grid).

## Batch 54.5 (10dec2026)

Sections 54-08 (section-54-08-probability-plots.md: `dash qnorm`, `pnorm`, `qchi`, `pchi` with `grid`) and 54-09 (section-54-09-quantile-spike-means.md: `dash qqplot`, `symplot`, `spikeplot`, `grmeanby`) built on `wp54`.  The plotted numbers equal Stata's float for float; 27 pairs "cannot be seen".  The output record's pages with filters differ (new page functions; 117 of 191 in the fast set); not re-taken.  Next: batch 54.6 (54-10 dotplot, 54-11 ladders).

## Batch 54.6 (10dec2026)

Sections 54-10 (section-54-10-dotplot.md: `dash dotplot`, b532dbfc) and 54-11 (section-54-11-ladders.md: `dash gladder`, `dash qladder` on the panel grid, 62edf0d1) built on `wp54`.  The plotted numbers equal Stata's; 16 pairs, 15 "cannot be seen", gl-fraction's title "can be seen" (open in BUGS.md with two more).  One bug found and fixed (a tick stepping onto zero).  The output record was not checked or re-taken.  Next: batch 54.7 (54-12 docs-notebook-close).  Fixes on the user's word (0155ded1): histogram start() ticks, the grid's title row, graph combine's options drawn; fifteen pairs, fourteen "cannot be seen"; four entries open in BUGS.md.

Batch 54.7 (54-12 docs-notebook-close) done 10dec2026 on `wp54`: `5e06e85d` (rewriter and marker), `2262ce8a` (help, guide), `b96b8572` (gallery), `69eda564` (0.4.0), close `99d093ea`.  WP-54 CLOSED; the closing suites were not requested and not run; the output record not re-taken.  Open in BUGS.md: imargin(large); plotregion(color()); by() title 9 px low; a ladder's columns stack on a narrow graph; dotplot average(); an own option with empty parentheses.  Next: expand `section-55-00-outline.md` (WP-55).

After the close, on the user's ruling (10dec2026): a panel grid keeps its columns however narrow (`72b8da91`; gallery pages rebuilt in the commit after it).  Head of `wp54` moved past `99d093ea`.

Batch 55.0 (55-01 trial run) measured 10dec2026 on `wp55` (cut from `wp54` at `4299349e`): W0 `8ca87fb3`, script and fixtures `58d689b1`, record `.archplan/wp55-trial-run.md`.  Proposed, awaiting the maintainer: A-68 (the route reads Stata's graph object: twoway line, layers, panels; marginsplot's rules not rewritten), A-69 (hold r() at dash's first line), A-70 (by() refused as Stata, but marginsplot), A-71 (status line for model layers), A-72 (page computes ROC curve and area only), A-73 (fracplot after fracpoly/mfp); questions Q-55.2, .3, .4, .6, .7 and new Q-55.8 (roccomp by() that never returns).  Batch 55.1 waits for the rulings.

Checkpoint of batch 55.0 closed 10dec2026: A-68 to A-73 accepted; D117 (Q-55.2: no `graph`, Stata's output and a note), D118 (Q-55.3: hide filtered-out rows' points), D119 (Q-55.4: Stata's names `<name>1`...), D120 (Q-55.6: let Stata print), D121 (Q-55.7: chooser reads e(cmd)), D122 (Q-55.8: refuse a one-outcome by() group of roccomp).  Next: batch 55.1 (55-02 stata-points-route; write the section first).

Batch 55.1 (55-02 stata-points-route) done 10dec2026 on `wp55` at `97b27efa`: `dash rvfplot`, `_dash_cmd_stata_points` (`_dash_cmd.ado`), the r() copy inside `_dash_require_stata` (A-69), the cue kind `model` with its status line (A-71), truth block S02, pair `rvf-points`.  D118 (hide filtered-out rows' points) is left to 55-03.  Ruled 11dec2026 (D123): a graph drawn from a fitted model keeps the status line, the caption and the fading under a filter, as built.  Suites not run.  Next: batch 55.2 (55-03 regression-diagnostics, 55-05 roc-logistic-data).

Batch 55.2 (55-03 regression-diagnostics, 55-05 roc-logistic-data) done 11dec2026 on `wp55` at `f0d018ea`: `dash rvpplot`, `lvr2plot`, `avplot`, `cprplot`, `acprplot`, `lroc`, `lsens`, `roctab`, `roccomp`.  The route writes each plot again from the graph object; D118 built (a scatter of one point an observation carries the page's row ids; `cprplot`/`acprplot` points are sorted and are not tied to rows); `roctab`/`roccomp` curves counted by the page function `dash_c_roc`, the area text follows a filter; `roccomp, binormal` stays stored points; `roccomp, separate` refused (198) until 55-04's panel route; D122 guard in `_dash_cmd_roc_parse`.  Checks: `test_wp55_truth.cscript` S00, S02, S03, S05 all pass; ten pairs "cannot be seen (D89)"; headless Chrome on two filtered pages, no errors.  Suites not run.  Next: batch 55.3 (55-04, 55-06, 55-07).

Batch 55.3 (55-04 avplots, 55-06 roc-fitted, 55-07 np-fp-plots) done 11dec2026 on `wp55` at `8d776bc3`: `dash avplots`, `rocplot`, `rocregplot`, `npgraph`, `fracplot`, `fp plot`.  The route reads a combined graph panel by panel (`.graphs[i]`): layers numbered on through the panels (global `dash__sp_off`), each member with its `panel`, a panel's first with its own graph options (`g_<name>`), the first with the grid's pairs (`pg_*`) from graph combine's own options; the renderer's ladder grid draws it unchanged (`_dash_cmd_sp_panel`, `_dash_cmd_sp_grid`).  The D118 mark is now by command (flag `rows`: rvfplot, rvpplot, lvr2plot, avplot, avplots).  A range plot's member holds `y2name`.  Checked: test_wp55_truth whole (17 cases), test_cmd_forms and eight more covering files, 16 pairs all "cannot be seen (D89)", avplots page in headless Chrome under a filter.  Suites not run.  Open: npgraph's and fracplot's points are not hidden under a filter (sersets not in the data's order, as cprplot's); `roccomp, separate` still refused (a by() graph, not a combined one); BUGS.md: a two-line title's lines are flush left of each other (every twoway title).  Next: batch 55.4 (55-08 marginsplot-core, 55-10 quantile-regression-plots).

Batch 55.4 (55-08 marginsplot-core, 55-10 quantile-regression-plots) done 11dec2026 on `wp55` at `34d915ea`: `dash marginsplot`, `dash estat coefplot`, `dash estat waldplot`.  The route reads a command written with `||` (`_dash_cmd_sp_bars`), writes the x axis's value labels from the graph object, keeps a by() graph panel by panel (`pg_by`, each member's `sub`), refuses several graphs from one command (graphdimension(), until 55-09).  Three bugs found and fixed with tests seen failing first (BUGS.md 11dec2026): dash.ado's own loading cleared the caller's r(); a refused command form cleared it; a stored interval's and line's legend keys of one pstyle were joined.  Checks: truth script whole 21 of 21 (S08, S10 new); 716 Python tests in ten covering files; all 22 pairs "cannot be seen (D89)"; headless Chrome on a filtered page, no errors.  Suites, Bokeh 3.8 and the output record not run.  Open: nothing new filed.  Next: batch 55.5 (55-09 marginsplot-options).

Batch 55.5 (55-09 marginsplot-options) done 11dec2026 on `wp55` at `6ed90505`: graphdimension() makes a graph a level (the route reads graph `$dash__sp_pick`, leaves the count in `$dash__sp_many`; `dash` calls the command form once a graph; names `<name>1`, `<name>2`, D119); horizontal, noci, recast(), recastci(), the option families, and margins with dydx(), contrast, pwcompare, post drawn from Stata's plots.  Two bugs fixed with tests seen failing first (a horizontal stored layer drawn upright; a stored bar with no value not widening the scale).  Two general legend differences logged open in BUGS.md (an empty plot has no key; a legend title wider than the keys widens the legend).  Checks: truth script whole, 25 cases (S09 new); 834 Python tests in thirteen covering files; all 29 pairs "cannot be seen (D89)" (mp-pwcompare with legend(off), for the open legend entry); headless Chrome on a filtered page, no errors.  graphdimension() has no image pair (pairs.py takes one graph a command).  Suites, Bokeh 3.8 and the output record not run.  Next: batch 55.6 (55-11 docs and close).

Batch 55.6 (55-11 docs-notebook-close) done and WP-55 CLOSED 11dec2026 on `wp55` at `a9258b31`: the notebook rewriter sends a line of the nineteen commands to dash where Stata would draw from it (`a9c0b9ac`; measured by `scripts/extract_wp55_words_truth.do`, fixture `wp55_command_words_truth.json`, rows `family55`, notebook cell `cmargins`); help sections `modelforms` and `differences_model`, 19 gallery pages (32 examples, 37.0 MB; the example list takes `fit:` lines), guide example `model.do` (`5bd4e383`); version 0.5.0, ROADMAP entry, the truth script in the release tier (`a9258b31`).  Checks: rewriter tests, notebook end-to-end file (46 passed), whole `test_wp55_truth.cscript` at 0.5.0, gallery/help/packaging tests, guide page filtered in headless Chrome.  Suites not run; output record not re-taken.  Open: twoway minor label texts (left open on the maintainer's word); `marginsplot, bydimension()` title foot when narrow (BUGS.md).  Next: WP-56 batch 56.0 (56-01 trial run; write the section first).

Batch 56.0 (56-01 trial run) measured 11dec2026 on `wp56` (cut from `wp55` at `5c2d8fb6`): W0 `bb775f86`, script and fixtures `22a7c5e5`, record `.archplan/wp56-trial-run.md`.  Found: every form draws a twoway, by() or combined graph, so WP-55's route reads them all; 111 of 136 cases return 0 through it today (39 pages like Stata's, 35 `sts graph` pages right but for the title's en dash and, in twelve, band colour or mark labels, 26 wrong for plot-level `if`/`in`, 11 `stcurve` with no page, 25 refused).  Proposed, awaiting the maintainer: A-74 to A-80, Q-56.1 to Q-56.8.

Checkpoint of batch 56.0 closed 11dec2026 ("I accept the proposals"): A-74 to A-80 accepted; D124 (Q-56.8: counted again under a filter: `sts graph`'s survivor, failure and cumulative-hazard curves with bands, at-risk numbers and risk table, and `ac`, `pac`, `xcorr`; everything else kept and marked), D125 (Q-56.1: no split, version 0.6.0), D126 (Q-56.2: irf graphs kept and marked; dash does not read the irf file), D127 (Q-56.3: without its graph option a command prints Stata's output and a note, as D117), D128 (Q-56.4: `stphplot` one rule, Stata computes), D129 (Q-56.5: the risk table's scheme entries measured in its own section), D130 (Q-56.6: risk-table numbers stay at the times first drawn), D131 (Q-56.7: the smoothed hazard kept and marked).  Sections as A-80: 56-02 to 56-08, one batch each (56.1 to 56.7).

Batch 56.1 (56-02) done 11dec2026 on `wp56` at `b64b36f9`: `dash ac`, `pac`, `xcorr`, `pergram`, `cumsp`, `wntestb`, `xtline`; a stored plot is written on variables of its axes' kinds (`_dash_cmd_sp_var`), stored dates placed as dates, a second axis in the first plot's format; the status line "computed by Stata when the page was built" for graphs from the data.  Suites not run.  Open in BUGS.md: date tick labels touch in a narrow by() panel.  The rest of A-75's route items move to 56-03, 56-04 and 56-06 with the commands that test them.

Batch 56.2 (56-03) done 11dec2026 on `wp56`: `dash fcast graph`, `irf graph`, `irf cgraph`, `irf ograph`, `estat sbcusum`, `estat aroots`, `estat acplot`, `varstable`, `vecstable`, `bayesfcast graph`, `bayesirf graph/cgraph/ograph` (lpirf through the irf words); the graph's own `if` after its plots dropped, a combined graph's panels given their own options, legend and heading, `individual` as D119, data with no numeric variable.  18 of 27 pairs cannot be seen; nine are three open margin entries in BUGS.md (two of them plain twoway's).  Suites not run.  `bayesvarstable` left out (Stata draws nothing).  Marker labels from the serset (`dlabel`, `modlabel`) go to 56-04.

Batch 56.3 (56-04) done 11dec2026 on `wp56`: `dash sts graph` and `dash sts` on the stored-points route; the titles' dash codes, `scheme p#` band colours, the numbers of `atrisk`/`lost`/`enter`/`censored(number)`, the hazard's x scale; a by() graph told from a combined one by its command.  S04 passes (Q5604-1, Q5604-2); 26 pairs, 23 cannot be seen.  Next: batch 56.4 (56-05: the risk table).

Batch 56.4 (56-05) done 11dec2026 on `wp56`: `dash sts graph, risktable` drawn as Stata builds it (rows = extra x axes; section file `section-56-05-risk-table.md`).  S05 passes (Q5605-1, Q5605-2); six pairs, none can be seen.  Open: `rowtitle(, justification(left))` (Stata refuses it under nodraw).  Next: batch 56.5 (56-06).

Batch 56.5 (56-06) done 11dec2026 on `wp56`: `dash ltable`, `stcurve`, `stphplot`, `stcoxkm`, `stintphplot`, `stintcoxnp`, `estat gofplot`, `estat phtest`, `tabodds`, `strate`, `stci`, `pkexamine` on the stored-points route (section file `section-56-06-survival-epi-graphs.md`).  S06 passes (Q5606-1, Q5606-2); 36 pairs, none can be seen.  Next: batch 56.6 (56-07: counting again under a filter, D124).

Batch 56.6 (56-07) done 11dec2026 on `wp56`: under a filter the page counts again `sts graph`'s survivor, failure and cumulative-hazard curves with bands, at-risk numbers and risk table, and `ac`, `pac`, `xcorr` (page functions `dash_c_sts`, `dash_c_corr`; a plot is counted only where the function's numbers are Stata's, else kept and marked; section file `section-56-07-counted-under-a-filter.md`).  S07 passes (Q5607-1); 31 fixture commands; five graphs checked in the browser after a move; 15 pairs, none can be seen.  Next: batch 56.7 (56-08: help, gallery, guide, notebook rewriter, version 0.6.0, close).

Batch 56.7 (56-08) done and WP-56 CLOSED 11dec2026 on `wp56`: rewriter 7a5d7ab7 (a notebook line of these commands goes to dash where Stata draws from it, measured in 198 lines; `dash stcurv`), version 0.6.0 and the risk table's titles kept whole in a larger graph 45428412, help, gallery (42 examples on 29 pages; no page for the four Bayesian graphs, whose `bayesirf create` empties the data in a frame other than the default), guide (`survival.do`) and ROADMAP 90247b85.  `test_wp56_truth.cscript` passes whole at 0.6.0 and is in the release tier.  Not merged or pushed; the closing suites and the notebook tier were not run; the output record was not re-taken.  Open in BUGS.md: `rowtitle(, justification(left))`, date tick labels of a narrow by() panel, xmlabel()/ymlabel() texts.  Next: WP-57a batch 57.0 (57-01: trial run).

Batch 57.0 (57-01, trial run) measured 11dec2026 on `wp57` (cut from `wp56`; W0 25df5b07, script, fixture and record fb04d4d7; record `.archplan/wp57-trial-run.md`): every WP-57a form draws a twoway, by() or combined graph that the route reads, but `loadingplot`/`scoreplot` with three components (a graph matrix); of 134 drawing cases 63 draw through the route today (25 with a difference seen) and 71 are refused for seven causes (nodraw outside graph()/graphbounds(), pcspike/pcarrow stored plots, bicplot's label rule, funnelplot's metric(), coefpath/cvplot's graph name, graph matrix).  Proposed: A-81 to A-86; rulings asked: Q-57.6 (count again under a filter: the control charts, serrbar, cusum) and Q-57.1 to Q-57.5.  No section starts before the rulings.  Next: batch 57.1 (57-02), after the rulings.

Checkpoint of batch 57.0 closed 12dec2026 ("Accept A-81 to A-86 and count again for Q-57.6"): A-81 to A-86 accepted; D132 (Q-57.6, Q-57.4: under a filter the page counts again `cchart`, `pchart`, `rchart`, `xchart`, `shewhart`, `serrbar`, `cusum`, each only where its numbers equal Stata's; all else kept and marked); D133 (the maintainer's rule: every graph Stata produces is produced by dash wherever Bokeh can draw it; a difference seen is fixed, not accepted).  Q-57.3 not ruled, asked before 57-06.  WP-57a sections (A-86): 57-02 the route's fixes with the control charts, `serrbar`, `cusum`, `screeplot` (batch 57.1; `section-57-02-route-fixes-control-charts.md`); 57-03 `shewhart`, `cluster dendrogram`, `biplot` (57.2); 57-04 the other multivariate plots (57.3); 57-05 the meta plots (57.4); 57-06 `power`, `ciwidth`, `gsdesign`, `gsbounds` (57.5); 57-07 the lasso plots (57.6); 57-08 counted again under a filter (57.7); 57-09 docs and close (57.8).  Next: batch 57.1 (57-02).

Batch 57.1 (57-02) done 12dec2026 on `wp57` at `2b71448c`: `dash cchart`, `pchart`, `rchart`, `xchart`, `serrbar`, `cusum`, `screeplot` (`scree`) on the route; six of the route's seven refusals fixed (graph()/graphbounds() hold nodraw and name(): flags ingraph, inbounds; paired-coordinate plots stored with x2; meta funnelplot's plot types; name(<name>,); a label rule of one empty text; contours()); the commands the fixes are proved on are entered early (`biplot`, `cluster dendrogram`, `cluster tree`, `meta funnelplot`, `power`, `ciwidth`, `gsdesign`, `gsbounds`, `coefpath`, `cvplot`, `bicplot`, `loadingplot`, `scoreplot`) and finished in 57-03 to 57-07.  NOT built: TR-57.2.6, a graph matrix on the route (loadingplot/scoreplot of three components), left to 57-04.  Truth S02 (Q5702-2 to -4) passes; WP-55 and WP-56 truth scripts pass whole; 18 pairs of the seven commands inside D89.  Open in BUGS.md (six): xlabel("") refused by dash's own twoway; {txt:}/{res:}/{bind:} drawn as typed; gsdesign's legend; biplot's arrow labels and key; the dendrogram's bottom margin; the matrix form.  Suites not run.  Next: batch 57.2 (57-03: `shewhart`, `cluster dendrogram`, `biplot`).

Batch 57.2 done 12dec2026 on `wp57`: the six differences left by 57-02 fixed first (`e5f6f64e`: xlabel("") as twoway takes it, {txt:}/{res:}/{bind:} text, gsdesign's legend order and room, biplot's label places, the dendrogram's axis line, and a graph matrix read on the route: `loadingplot`/`scoreplot` of three components, TR-57.2.6), then 57-03 at `a2500d15`: `dash shewhart` on the route (a combined graph's panel keeps its second y axis's rules apart: g_ylabel2, g_ytick2); every measured form of `cluster dendrogram`/`cluster tree` and `biplot` draws.  Differences found and fixed: a y axis's upright tick labels centred on their ticks (page script `dash_axis_label_mid`), a tick label of two quoted strings as two lines, pstyle(p#arrow), a stored layer keyed by its own type (arrow keys), a grid of graphs with their own aspectratio().  Truth S03 (Q5703-1 to -3) passes; the WP-55, WP-56 and WP-57 truth scripts pass whole; option validation and program coverage pass; twelve pairs and two control pairs inside D89.  Open in BUGS.md: a marker or arrow label past the plot region's edge is cut there.  Suites, notebook tier and output record not run.  Next: batch 57.3 (57-04: the other multivariate plots).

Batch 57.3 (57-04) done 12dec2026 on `wp57` at `0b6c4425`: `dash cabiplot`, `caprojection`, `mcaplot`, `mcaprojection`, `mdsconfig`, `mdsshepard`, `procoverlay` on the route (loadingplot/scoreplot forms certified); fixed: a graph combine with a common scale keeps each graph's axes, a combined graph's graph keeps its xscale(range()), a panel keeps every xline() and a title's suboptions, by() with aspectratio() fits the graph's box (plain twoway too), a stored by() panel is shaped once; open in BUGS.md: `mdsshepard, separate` array about 8% smaller, `procoverlay, autoaspect` plot region 18 px for 27; suites not run; section file `section-57-04-other-multivariate-plots.md`.  Next: batch 57.4 (57-05: the meta-analysis plots; section file to write first).

Fixes after batch 57.3, 12dec2026 on `wp57` at `db313a1c`: the two open issues of 57-04 (mdsshepard, separate array; procoverlay, autoaspect strip): aspectratio() is the shape of what the plot region's margins leave, margins up to 49% a side, the frame placed by its drawn sides; the by() fit measures the rows' own height.

Batch 57.4 (57-05) done 12dec2026 on `wp57` at `cb25314f`: `dash meta labbeplot`, `meta galbraithplot`, `estat bubbleplot` on the route (`meta funnelplot` finished: by(), n()); stored scatters sized by Stata's weights; truth S05; 14 pairs D89. Open: a by() panel's label stands low in its strip (BUGS.md). Next: batch 57.5 (57-06: power, ciwidth, gsdesign, gsbounds; ask Q-57.3 first; section file to write first).

Q-57.3 ruled 12dec2026 (D134, the maintainer's words: "Marked like other kept graphs"): under a filter the power, precision and group-sequential graphs (`power`, `ciwidth`, `gsdesign`, `gsbounds`) are kept as drawn with the status line and the mark every kept graph has (D123); the proposal of no line and no mark is not taken.

- Batch 57.5 (section 57-06, power/ciwidth/gsdesign/gsbounds graphs) done 12dec2026 at 41e55edc on wp57: truth block S06, 27 pair rows, D134 built, two fixes (zero-width lines not painted; a legend title's side room). Next: batch 57.6 (section 57-07, lasso plots: coefpath, cvplot, bicplot; section file to write first).

- Batch 57.6 (section 57-07, lasso plots coefpath/cvplot/bicplot) done 13dec2026 at 3d517dbf on wp57: truth block S07, 13 pair rows, one fix (bicplot after a cross-validated lasso). Next: batch 57.7 (section 57-08, counted again under a filter: cchart, pchart, rchart, xchart, shewhart, serrbar, cusum per D132; section file to write first).

- Batch 57.7 (section 57-08, counted again under a filter: cchart, pchart, rchart, xchart, shewhart, serrbar, cusum; D132) done 13dec2026 at 29fc4ece on wp57: page function dash_c_qc, 29 fixture cases, truth block S08. Next: batch 57.8 (section 57-09, docs and close of WP-57a; section file to write first).

- Batch 57.8 (57-09) done and WP-57a CLOSED 13dec2026 on `wp57`: rewriter dc358c48 (a notebook line of these commands goes to dash where Stata draws from it, measured in 162 lines; `dash meta galbr`), version 0.7.0 108c5dcb (truth script in the release tier, shards rebalanced), help, gallery (52 examples on 30 pages), guide (`quality.do`), README and ROADMAP 59a87920.  `test_wp57_truth.cscript` passes whole at 0.7.0.  Not merged or pushed; the closing suites and the notebook tier were not run; the output record and stored model/page records were not re-taken.  Open in BUGS.md: a label cut at the plot region's edge; a by() panel's label low in its strip.  Next: WP-57b batch 57b.0 (trial run: treatment-effect plots, irtgraph, bayesgraph, bmagraph).
- Batch 57b.0 (57b-01) done 13dec2026 on `wp57`: W0 and the measuring of WP-57b's commands `761b3438` (253 cases, `test/fixtures/teib_cases_truth.json`); record `.archplan/wp57b-trial-run.md`: every command can be built on the route; 73 of 130 drawing cases build a page in a scratch copy, 46 are refused in seven ways, 3 differences seen in 25 pairs; proposals A-87 to A-92, questions Q-57b.1 to Q-57b.3.  **Checkpoint: rulings awaited before 57b-02.**
- Batch 57b.1 (57b-02) done 13dec2026 on `wp57`: `762bd9b8` adds dash tebalance density and box, teffects overlap, teoverlap, lateoverlap, latebalance density (box plot under by() read from its serset; addplot() of the overlap plots; measured `||` refusals); truth S02 and WP-55/57/57b truth whole passed; 31 pairs within D89; one open BUGS.md entry (a by() panel's first x tick label cut).  Rulings 13dec2026: A-87 to A-92 accepted.  Next: batch 57b.2 (57b-03: estat trendplots, grangerplot, atetplot, aggregation, effectsplot, categraph).
- Batch 57b.2 (57b-03) done 13dec2026 on `wp57`: dash estat trendplots, grangerplot, atetplot, aggregation (graph), effectsplot and categraph on the stored-points route (flags goff, ingraphw; bar_size; per-panel lines; a combined graph's shared legend and common scales); truth block S03; 30 pairs; twoway label-merge fix (AD-10); three open differences in BUGS.md; next batch 57b.3 (section 57b-04, irtgraph).
- 13dec2026: the three differences of batch 57b.2 fixed on `wp57` (by() scale from Stata's graph; dash patterns in the width scale; lowered letters); open: a blank page for dash bar/rbar under by() (BUGS.md); next batch 57b.3 (section 57b-04, irtgraph).
- Batch 57b.3 (57b-04) done 13dec2026 on `wp57`: dash irtgraph icc, tcc, iif, tif on the stored-points route; a plot on a second y axis read from its own plot region (tif, se); truth block S04; 25 pairs agree; next batch 57b.4 (section 57b-05, bayesgraph).
- Batch 57b.4 (57b-05) done 13dec2026 on `wp57`: dash bayesgraph (seven kinds) on the stored-points route with graphics off; stored name, kdensity/fn_ options, per-plot bar widths, matrix series held once, a graph a chain; truth block S05; 34 pairs agree; open for a ruling: matrix of 4+ parameters at 10,000 draws refused r(920); next batch 57b.5 (section 57b-06, bmagraph).
- Batch 57b.5 (57b-06) done 14dec2026 on `wp57`: dash bmagraph pmp, msize, varmap, coefdensity on the stored-points route with graphics off (key c_bmagraph); route faults fixed: `||` between stored plots, `name(<name>, )`, value labels beside a list of values and on a horizontal plot's axis, a combined panel's own t2title/second axis/rule; Stata's working graphs dropped; truth block S06 (12 s); 16 pairs `bma-*` looked at, agree; before it 66c7e8dd: stored points kept off the macro (no size limit on a graph Stata draws; the r(920) refusal is gone, no ruling open) and two by() yrescale faults; suites not run, not merged; next batch 57b.6 (section 57b-07, graphs under a filter), then 57b-08 (documents, gallery, close at 0.7.1).
- Batch 57b.6 (57b-07) done 14dec2026 on `wp57`: under a filter every WP-57b graph is kept as drawn and marked (Q-57b.1), measured in headless Chrome on 24 filtered pages (data unchanged, caption and fitted-model status line, no script error); fixed: a bar's outline and an area's closing edges now fade with their layer (`_collect_frozen_layers`, all kept graphs), and `tebalance box` slivers (regression of 0d6ae649: Stata's 0-100 category scale on a box plot under by()); truth block S07 (11 s), Q57b02-2 extended; the kept-and-marked test covers the 15 WP-57b keys; suites not run, not merged; next batch 57b.7 (section 57b-08: documents, gallery, notebook words, close at 0.7.1; section file to write first).
- Batch 57b.7 (57b-08) done and WP-57b CLOSED 14dec2026 on `wp57` at 0.7.1: notebook rewriter 7c0e622f (151 lines measured, `scripts/extract_wp57b_words_truth.do`; subcommand spellings and what needs a parameter or variable), version 0.7.1 and help 94d72a4c (truth script in the release tier), gallery (38 examples on 14 pages, 32.8 MB), guide `effects.do`, README, ROADMAP in the commit after it; `test_wp57b_truth.cscript` passes whole at 0.7.1; not merged or pushed; closing suites and notebook tier not run; records not re-taken.  Next: WP-58 (see PLAN.md).
