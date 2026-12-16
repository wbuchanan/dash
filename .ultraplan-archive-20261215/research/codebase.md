# Codebase research for WP-52 onward: where new graph types plug in

> **Note of 03dec2026: read this first.**  This file is a record of research at commit `965e20a2`, written 24nov2026 **before the architecture consolidation** (ARCH-0 to ARCH-8, merged to main; main at `a744871a`).  It was not rewritten.  **Every `file:line` anchor in it to `dash.ado`, `dash_parse.mata` or `dash_render.py` is stale**, and so are the sizes and counts it quotes.  What it says a piece of code does is still a guide; where it says the code is, is not.
>
> To find a name now:
>
> - `grep -n "<name>" dash.ado dash_parse.mata dash_render*.py tables/* scripts/gen_tables.py`
> - `scripts/render_parts.py` for the renderer's files (`--joined` writes the whole renderer's text; `--tests <part>` names one part's tests).
> - `.archplan/names-moved.md` for a name that no longer exists: it lists each name the consolidation took away and the commit that removed it.
> - `.archplan/HANDOVER.md` for what the consolidation means for each part of this plan; `sections/index.md`, "Update of 03dec2026", for the decisions made from it (binding).

What changed structurally since this file was written:

| What | At `965e20a2` (as this file describes) | Now (main at `a744871a`) |
|---|---|---|
| The renderer | one file, `dash_render.py`, 95,036 lines | `dash_render.py` (guards and loader, 406 lines) plus 19 parts `dash_render_<name>.py`, run in one namespace in the order of `_DASH_RENDER_PARTS` |
| The served application | `dash serve` and `dash build, server` work; the served app is a copy of the source | both are refused (suspended 25nov2026); the served code is kept; served tests are in `test_<x>_served.py`, not collected and never run; one live page builder |
| `dash.ado`'s long programs | `_dash_plot` about 1,400 inline lines; 17,903 lines in all | staged programs: `_dash_plot` is 374 lines calling twelve `_dash_plot_*` stages, `_dash_process_segment` 361 lines calling eight `_dash_seg_*` stages; locals pass through `_dash_stg_put` and `_dash_stg_get`; one graph-option list, `_dash_gk_list`; 18,366 lines in all (`dash_parse.mata` 17,318) |
| Options, sub-options, plot types | hand-kept lists in several places | rows in `tables/` (`options.tsv`, `suboptions.tsv`, `plot_types.tsv`), written into the code by `scripts/gen_tables.py` between markers |
| A rule the page recomputes | written twice, in Python and in page JavaScript | written once, as the page's JavaScript, which the build also runs through an embedded engine (`py_mini_racer`; `_dash_js`); one filter callback a page (`_dash_filter_callback`) |
| Mappers | 44 separate `map_*` methods | 17 of the 44 plot types are rows of a family skeleton in `GlyphMapper` (for example `_map_fit` with `_FIT_ROWS`) |
| Test helpers | some written in more than one test file | in `test/<x>_helpers.py` and `test/common_helpers.py`; none is written twice |
| Tests of documents, wording, file lists, source text, the suite's scripts | present (`test_no_orphans.py`, `test_program_coverage_map.py`, `test_suite_cases_kept.py`, `test_test_tiers.py` and others) | deleted 03dec2026 (ruling U-2) |
| Required Python packages | no JavaScript engine | bokeh, numpy, pandas and `py_mini_racer` (the engine), all installed by `dash_setup` |

Sections 3.5 (the served app is a copy of the source), 3.9 (how Python is loaded), 3.10 (closed file lists) and 7.5 (count guard and the five-minute rule) describe mechanisms the consolidation or ruling U-2 changed most.  The record of 24nov2026 follows unchanged, apart from a note in section 3.10.

---

Researched 24nov2026 on branch `wp52-graph-families-plan` (head `965e20a2`). Read-only pass, time-boxed to about 25 minutes. Anchors are `file:line` as of that head; they were read with grep/sed (literal lookups), not with the code-graph index. Nothing was run (no Stata, no tests). Section 10 lists what was not determined.

Sizes: `dash.ado` 17,903 lines (167 programs), `dash_parse.mata` 17,131, `dash_render.py` 95,036 (1,053 top-level defs/classes), `dash.sthlp` 8,987, `dash_magic.py` 1,148.

---

## 1. Command entry and dispatch (`dash.ado`)

| What | Where |
|---|---|
| Mata library load at ado load (run only when `_dash_dp_format()` is not in memory) | `dash.ado:47-92` |
| `program define dash, rclass` | `dash.ado:94` |
| Guards, in order: `_dash_require_stata`, `version 19`, `_dash_require_mata`, `_dash_require_deps` (skipped for `clear`) | `dash.ado:98-115` |
| Refusal of `twoway`/`graph` words | `dash.ado:125-129` calls Mata `_dash_prefix_word()` (`dash_parse.mata:2182-2190`) |
| Subcommand word read (regex `^[a-zA-Z][a-zA-Z0-9_]*` on `0`, by value in Mata) | `dash.ado:160-163` |
| Routes: `kpi` 165, `image` 169, `build` 174, `clear` 183, `serve` 187, `notebook` 193 | `dash.ado:165-197` |
| Fall-through: everything else is a plot: `capture noisily _dash_plot \`macval(0)'`, then `_dash_pn_flush`, `_dash_py_tidy`, `_dash_result`, `return add` | `dash.ado:207-218` |

Facts:

- There is no `table` subcommand: `table` is a plot option (see §3.8). DISCOVERY R1's "the `dash kpi` / `dash table` form" has only `kpi`, `image`, `build`, `serve`, `clear`, `notebook` as real first words today.
- `_dash_prefix_word()` sets local `_pf_word` when the first word, lower-cased, is one of `twoway tw two twow twowa graph gr gra grap`; `dash.ado:127` then prints `<word> is not a twoway plot type`, r(198). This runs before any routing, so `dash graph bar` is refused here today.
- A word that is not a plot type is refused later, per segment, in `_dash_process_segment` (`dash.ado:7285`): `gettoken plottype rest : seg_text, parse(" ,[")` (7326), `mata: _dash_expand_plottype(...)` (7327), and when empty the line `<word> is not a twoway plot type` plus dash's own `Supported:` list (7338-7347), exit 198. The `Supported:` list is a literal in the ado file.
- The plot route is twoway-shaped throughout: `_dash_plot` (`dash.ado:10760-12202`) splits `||`/`()` segments in Mata (`_dash_split_segs`), reads graph-wide options (`_dash_parse_graph_opts`, 1012), loops `_dash_process_segment`, builds JSON from `g_*` locals (11921 on), then either registers (`_dash_register_graph`, 14230) or renders at once (`_dash_render_immediate`, 14417).

What must change to accept new first words:

1. `dash.ado:160-197`: add routes for the new words (`hbar box hbox pie matrix`, then the WP-53 commands and WP-54 types) before the plot fall-through, each calling a program in a new ado/Mata file, as `kpi`/`image` do. The same word list has to reach three other places that hold "dash's own first words": `dash_magic.py:125` `_DASH_SUBCOMMANDS`, the `Supported:` literal at `dash.ado:7341-7347` (if it is to name them), and the help.
2. `dash graph bar` / `dash graph dot`: `_dash_prefix_word()` must let `graph` (R3 names the full word; whether `gr` is also taken needs a ruling. Measured for WP-51: Stata takes `gr` and `graph` only, `dash_magic.py:80` `_GRAPH_WORDS`; `gra twoway ...` is r(199), `test/fixtures/dash_magic_rewrite.tsv` row refused-2) pass when the next word is `bar` or `dot`, and keep refusing every other `graph ...`. The refusal is by value in Mata, so the look-ahead belongs in that function or directly after it at `dash.ado:126`.
3. `_dash_require_mata` (`dash.ado:509-600`) names every Mata function dash.ado calls in one list; `test/test_program_coverage_map.py` fails a call the list does not name. New Mata functions called from ado code must be added there (or a second guard written for the new Mata file).
4. `r()`: `dash` is rclass and posts only `r(filename)` through `_dash_result` (264). DISCOVERY wants the Stata command's own r() results kept "plus dash's r(filename)", so each new route needs `return add` of the computed results before `_dash_result`.
5. The Mata library is loaded from one file found by `findfile dash_parse.mata` (`dash.ado:47-92`, repair path in `_dash_require_mata` 588 on). A second Mata file needs its own load and repair lines; the "already loaded" test is `mata describe _dash_dp_format()`.

## 2. The parser

### 2.1 Plot types and abbreviations

- `_dash_expand_plottype_str()` `dash_parse.mata:4044-4150`: a 44-row table `(full name, minimum abbreviation)` (4064-4107); any prefix at least as long as the minimum is taken; lower case only. Minimums are twoway's, recorded in `test/fixtures/abbrev_truth.json`. Wrapper `_dash_expand_plottype()` at 4152.
- Type families that choose the varlist parser: `_dash_plottype_families` `dash.ado:6925-6941` (`_pt_univar "histogram kdensity"`, `_pt_range`, `_pt_pc`, `_pt_rangept`, `_pt_contour`, `_pt_literal`, `_pt_imm`, `_pt_ts`, `_pt_onefit`). Varpart parsers: `_dash_parse_varpart_std/ts/1v/3v/4v/any` `dash.ado:1932-2171`.
- `bar` and `dot` in the table are the twoway types; nothing reads a second word after them, so `dash graph bar` cannot reuse this table without a separate family key (suggest internal names such as `gbar`, `gdot` that never reach the user).

### 2.2 Declared options

- Plot options: one big `syntax [, ... *]` in `_dash_parse_plot_opts` `dash.ado:1306-1931` (declaration 1349-1420 or so). Graph-wide options: `_dash_parse_graph_opts` `dash.ado:1012-1274`. Both are edited by hand; a NOTE says `scripts/regen_option_surface.py` must not be run over them.
- **`syntax` is full.** `dash.ado:1338-1341`: "the syntax below holds as many options as -syntax- takes". Options that did not fit are peeled off first, by value, by `_dash_contour_split` (3210) and `_dash_label_split` (3305-3368), which try each top-level token alone against a small `syntax` and hand the rest back as typed. Any new option on histogram/kdensity (normal, normopts(), kdensity, kdenopts(), addlabels, addlabopts(), student(), stopts(), at(), generate(), cumulative, ...) must go through a third split of this kind or a new program; it cannot be added to the main declaration.
- Histogram's declared options today: `BIN() BINS() Width() START() GAP() BAROFFset() DISCrete PERCENT FREQuency DENsity FRACtion HORizontal BARWidth() BASE()` (`dash.ado:1371-1382`); kdensity's: `BWIdth() Kernel() N() RAnge() AREA() BOUNDARY Width()`. Folding and checks: `_dash_fold_bw` (2208), `_dash_fold_stat_words` (2305), `_dash_fold_range` (3113), `_dash_refuse_kernel` (13941), `_dash_kernel_full`/`_dash_kernel_clash` in Mata.
- Value rules: `_dash_option_rules` `dash.ado:4782-4930`: a `plot` list of `option=kind[,lo,hi][@type|type]` rows (e.g. `bin=int,1,1000 width=pos start=num`), `onevalue` rows, and the generated `applies` block (4904-4919: `bin@histogram`, `width@kdensity|histogram`, `start@histogram`, `kernel@lpoly|lpolyci|kdensity`, ...). Checked by `_dash_validate_value` (4990) and `_dash_validate_opts` (6176). `test/test_option_validation.py` reads the table out of dash.ado.

### 2.3 The catch-all and its generated tables

Undeclared words fall into `syntax`'s `*`. Mata decides what each is:

| Table | Where | Generator | Fixture |
|---|---|---|---|
| `_dash_tw_takes_tab()` (name, min abbrev, takes value, types or `*`, after-comma flag) | `dash_parse.mata:10653` (block `BEGIN tw_takes`) | `scripts/gen_twoway_takes_table.py` | `test/fixtures/unknown_option_truth.json` |
| `tw_refuses` | `dash_parse.mata:10926` | same script | `test/fixtures/noted_option_truth.json` |
| `tw_silent`, `tw_silent_sub`, `tw_silent_after` | `dash_parse.mata:11401, 11463, 11494` | same script | `noted_option_truth.json` |
| `tw_value` (value refusals, messages and codes) | `dash_parse.mata:11658` | `scripts/gen_value_refusal_table.py` | `value_truth.json`, `value_codes_truth.json` |
| `applies` | `dash.ado:4904` | `scripts/gen_applicability_table.py` | `applicability_truth.json` |

`_dash_tw_takes()` (`dash_parse.mata:10806`) answers "twoway takes this word on this type". Unknown words are refused by `_dash_refuse_unknown` (`dash.ado:14097`) with twoway's line; accepted-but-undrawn words are named once by `_dash_report_ignored` (`dash.ado:10704`): `dash: ignoring unsupported option(s): ...`. Other generators in `scripts/`: `gen_string_varlists_cscript.py`, `gen_utf8_cases.py`, `merge_value_truth.py`, `regen_option_surface.py`, `wire_option_reporting.py`.

Every table above is keyed by **twoway plot type**. The graph families have their own option grammars (`over()`, `asyvars`, `stack`, `percentages`, `blabel()`, `bar(#, ...)`, `box(#, ...)`, `pie(#, ...)`, `plabel()`, `half`, `diagonal()`, ...) and their own refusal lines, so they need their own measured tables; the generators take the fixture name as input and can be pointed at new fixtures, but the block names and the 5-column shape are fixed in the scripts (not read in this pass).

### 2.4 Nested option strings

- Tokens at depth 0: `_dash_opt_tokens()` and `_dash_comma_pos()` (Mata); quote stepping `_dash_quote_step`.
- Sub-option check: `_dash_subopt_check` (`dash.ado:4492`), `_dash_subopt_colour_check` (3862), `_dash_subreq_check/_accept` (Mata).
- by(): `_dash_by_parts` (6954), `_dash_by_check` (7012), `_dash_by_panels` (7171); Mata `_dash_by_scan`, `_dash_seg_by`; Python `_dash_parse_by` (`dash_render.py:42868`) with tables `_DASH_BY_SUPPORTED`, `_DASH_UNSAFE_BY`.
- Fit sub-options (`estopts() predopts() estcmd() ciplot() fitplot() smoothplot() ciopts() lineopts() fitopts()`): declared `dash.ado:1378-1385`, checked `_dash_fit_opts_check` (13365), Mata `_dash_fit_opt_bad`, `_dash_lpolyci_opts`; recast targets `_dash_recast_opt` (4124), `_dash_recast_canon`.
- Text options with boxes: `_dash_at_opts` (12592), `_dash_added_text` (12708); style lists `_dash_stylelist_check` (3884).
- User text is always read by value in Mata (`_dash_text_args`, `_dash_say`, `_dash_note`, `_dash_json_escape`); new code must never put user text inside compound quotes or on a command line (many measured failures recorded at `dash.ado:142-158`, 7287-7297).

### 2.5 Truth fixtures

`test/fixtures/` holds about 150 `*_truth.json` files, each made by a committed `scripts/extract_*.do` (or `.py`) and carrying `_meta`; `make truth` regenerates all (hours), `make truth-check` runs `test/test_fixtures_are_committed.py`. New measurements for the graph families should follow the pattern: `scripts/extract_<area>_truth.do` run through `scripts/stata_slot.sh`, fixture `test/fixtures/<area>_truth.json`.

## 3. The renderer (`dash_render.py`)

### 3.1 Classes

| Class | Line | Role |
|---|---|---|
| `OptionTranslator` | 9110 | Stata option values to Bokeh values (colours, sizes, patterns) |
| `SchemeParser` | 10285 | scheme files and Stata style lookups (§5) |
| `GlyphMapper` | 16585 | the 44 `map_*` methods (21141-30740 and on) |
| `FilterBuilder` | 41947 | filter widgets |
| `DashRenderer` | 82305 | saved page (standalone HTML with CustomJS) |
| `ServerAppBuilder` | 87485 | writes the served app's `.py` source |
| `main()` | 93937 | CLI entry: `--spec --data --output --mode [--private-output]` |

### 3.2 Dispatch: the one place a plot type is named

- `_dash_glyph_dispatch(mapper)` `dash_render.py:81219-81277`: dict type name to `mapper.map_<type>` (plus `range_dispatch`). Its docstring: "Adding a plot type means adding a line here and nothing else: both render modes read this table." `_dash_pc_dispatch` 81280; literal types by name through `_DASH_LITERAL_TYPES` (42578).
- `_dash_add_glyph(mapper, fig, source, plot_type, yvar, xvar, options, y2var=, view=, color_idx=, order=, marker_view=, y3var=, zvar=)` `dash_render.py:82030` is the call both modes use; `DashRenderer._add_glyph` (84462) wraps it.
- `_dash_plot_type_names()` (81296) derives the full type set for the guards `test/test_every_plot_type_draws.py`, `test_mode_parity.py::TestTheCorpusIsComplete` and the help-file checks: a type added to the table without a corpus entry turns those red.
- Type sets used all over: `_DASH_COMPUTED_ONLY_TYPES` (2637), `_DASH_JS_REFIT_TYPES` (2644), `_DASH_RANGE_TYPES` (42552), `_DASH_UNIVARIATE_TYPES` (42556), `_DASH_CONTOUR_TYPES` (42571), `_DASH_FIT_TYPES` (75783), `_DASH_CI_TYPES` (75790), `_DASH_PLAIN_TYPES` (80953).

### 3.3 What a mapper receives

Signature pattern (`map_scatter` 21141): `(self, fig, source, yvar, xvar, options, view=None, color_idx=0, ...)`. `source` is a shared `ColumnDataSource` whose columns are the Stata variable names; `options` is the plot's translated option dict from the spec; `view` restricts rows (if/in, by() panel); `color_idx` is the plot's index in the scheme's p# cycle. Missing values are NaN; aggregating mappers must drop NaN rows themselves (class docstring 16586-16598). Univariate mappers take `(fig, source, yvar, options, xvar=None, view=None, color_idx=0)` (`map_histogram` 25327, `map_kdensity` 25947).

Spec shape (written by Stata): single graph `{"graphs":[<graph json>], "_dash_prefix":..., "build_options":{...}}` (`dash.ado:14935`); build `{"graphs":[...], "kpis":[...], "images":[...], "_dash_prefix":..., "build_options":{layout, link, filter, theme, scheme, session_scheme, scheme_dirs, title, subtitle, registry, tabs, filter_position, csv, level, dp, formats, limits, ...}}` (`dash.ado:17261`). Data: `_dash_write_data` (`dash.ado:9397`) calls Python `_dash_write_stata_data(path, varnames)` (`dash_render.py:3187`), which reads through `sfi` in jsonio's layout. Working columns dash adds carry the per-spec prefix `_DASH_RP` / `_dash_prefix_of(spec)`.

### 3.4 Histogram and kdensity

- `map_histogram` 25327-25650: bins from `bin()/width()/start()/discrete`, y mode from `_dash_histogram_ymode(options)`; the renderer is tagged `dash_hist_<mode>` (25355, read back by `_dash_hist_measure` 16543); helper `_dash_hist_restyle` 25652 (recast); bin member rows in `<prefix>_bin_rows`.
- `map_kdensity` 25947-26195; bandwidth rule constant `_KDE_BANDWIDTH_RULE`; truth in `test/fixtures/kde_hist_fn_truth.json`.
- Saved page under a filter: the JavaScript in `_FILTER_JS` (`dash_render.py:37988-41829`) recounts each aggregated layer from an "agg config" (`ac`) per layer; histogram branch at 41023 on (`dash_hist_bin_rows` 38956). The **bin edges are kept** (cue kind `"bins"`), and a kdensity keeps its **grid** (cue kind `"grid"`) unless `range()` was given: `_dash_stale_kind` `dash_render.py:2851-2885`.
- Served page: Python `on_change` callbacks in the generated app recompute every computed layer; the generator is `ServerAppBuilder._generate_app_source_body` (89632-93680), worker `_dash_recompute_worker` (90609).

### 3.5 The served app is a copy of the source (largest structural risk)

`ServerAppBuilder._glyph_layer_lines` (87640) writes `GlyphMapper`, `SchemeParser` and the helpers into the app file with `inspect.getsource`, and lists by name every module constant those classes use (87685 on; `_supply_missing_constants` 93681). The app imports nothing from the package ("self-contained", promised in dash.sthlp). Consequences for "new Python files, one per group":

- Any mapper or helper in a new module must also be emitted into the app, and every constant it reads added to the name list, or the served app raises `NameError`. A new module therefore needs either its own emitter hooked into `_generate_app_source_body` or to be written so the existing emitter can copy it.
- `_dash_class_for` / `_dash_module_for` (79161, 79089) pick the class by the spec's `_dash_prefix` module (WP-35 DT-19); read before subclassing either renderer.
- `test_mode_parity.py` (batch tier) holds the two modes together per corpus entry.

### 3.6 Fits from Stata's own points and the "not updated" cue

- Stata side: `_dash_fit_points` (`dash.ado:13481`) runs Stata's own estimation at registration for a fit with `estopts()/predopts()/estcmd()` and writes the points into the plot's options (Mata `_dash_fit_points_json`, panel keys `_dash_fit_panel_key/_add`); function layers the same way through `_dash_fn_points` (13258) and the private file `_dash_fpts_*`.
- Python side: `_dash_fit_points_of(options, n_cap=100_000)` (31270), drawn by `GlyphMapper._fit_points_draw` (23243), called first in each fit mapper (e.g. 23365).
- Cue: `DashRenderer._frozen_layer_tag(ptype, options, source, view, varnames, kind=None)` (83085; `kind="fit"` forces it for Stata-computed points), `_collect_frozen_layers` (83129), `_stale_cue_args` (86499). Constants 2650-2681: `_DASH_STALE_ALPHA = 0.3`, legend suffixes `" (unfiltered)"`, `" (bins unfiltered)"`, `" (grid unfiltered)"`, caption `"Marked layers were computed before the filter"`, status HTML for saved (`_DASH_STALE_STATUS_HTML`) and served (`_DASH_STALE_SERVED_HTML`: "computed by Stata when the dashboard was registered, and dash serve does not recompute them").
- This is the mechanism DISCOVERY names for marginsplot, rvfplot, stcurve: store the points Stata computed in the spec and tag the layer `kind="fit"`.

### 3.7 Marker labels, legends, hover

- Marker labels: a `Text` glyph at level annotation tagged `_DASH_MLABEL_TAG = "dash_mlabel"` (6474); clock table `GlyphMapper._MLABEL_CLOCK` (16614); a `CustomJSFilter` hides labels whose point leaves the frame. Test readers `MarkerLabels`/`mlabel_sets` in `test/conftest.py`.
- Legends: `_dash_legend_entries(plot_renderers, var_labels, ...)` (77196); `DashRenderer._rebuild_legend` (83603); ado check `_dash_check_legend` (4558).
- Hover: `_dash_hover_text_column` 77209, `_dash_hover_row` 77292, `_dash_hover_layer_vars` 77322, notes `_dash_note_hover_unreached/_missing` 81127/81178; histogram tooltip row at 78570. `hover()` is one of dash's two own options (help marker `dashonly`, `dash.sthlp:6911`).

### 3.8 `table`, by(), linking, filters, KPI

- `table`: read by `_dash_label_split` (`dash.ado:3305`), folded by `_dash_table_fold` (12406), checked by `_dash_table_check` (12426); Python `_dash_table_spec` (78047), `_dash_table_vars` (78070), `_dash_table_text_frame` (78089); `DashRenderer._dash_table_columns/_dash_table_copy/_dash_add_table_text` (82544-82611). Today it lists the graph's **data rows**; "one row per bar/slice/box" (DISCOVERY) is new behaviour. Limit `table_rows` 1,000 default.
- by(): `DashRenderer._expand_by_groups` (83431), `_facet_label` (83571); served `_plan_by_groups` (89553); limit `by_groups`.
- Linked selection: `_linked_scatter_view` (83203), `_brush_filter_views` (85828), `_wire_brush_callbacks` (85863), JS `_BRUSH_JS` (41829), dimming `_NONSELECTION_ALPHA`, row identity `_ROW_ID_COLUMN`. Mata `_dash_link_refusal`, `_dash_link_split`, `_dash_sel_mark`. Selection is by data row id; an aggregated glyph (bar, slice, box) has no row ids of its own, so "click a bar selects its rows" needs a member-rows column per glyph, as the histogram's `<prefix>_bin_rows` already carries. There is no `TapTool` use in the file.
- Filters and sliders: `FilterBuilder` (41947), `DashRenderer._build_filter_widgets` (85997), mask JS `_DASH_FILTER_MASK_JS` (37821); Mata `_dash_extract_filters`, `_dash_filter_refusal`.
- KPI: `_dash_kpi` (`dash.ado:15111`), Python `_kpi_statistic` (82812), `_make_kpi_div` (84537), `_build_kpi_html` (85698), `_kpi_callback_config` (85752).
- Image panels: `_dash_image` (`dash.ado:15534`), `_dash_image_check` (`dash_render.py:5729`).

### 3.9 How Python is loaded from Stata

- `_dash_xm_load` (`dash.ado:9432-9500`): finds `dash_render.py` beside `dash.ado` (else `_dash_find_render`, 689), loads it with `importlib.util.spec_from_file_location("_dash_render_export", path)`, keeps it in `sys.modules["_dash_render_export"]` keyed by (realpath, size, mtime), with `sys.dont_write_bytecode = True` and cwd removed from `sys.path` during the load.
- `_dash_do_render` (`dash.ado:720-793`): sets `sys.argv`, then `_dash_xm._dash_run_renderer(path)` (`dash_render.py:4633`, `runpy.run_path(..., run_name="__main__")`, compiled once per session).
- Hard rule: only single-line `python:` statements inside programs (a `python: ... end` block fails with IndentationError when the ado is loaded from the ado-path, `dash.ado:752-756`); every value assigned (a bare expression echoes into the log); no shell-out to decide availability (memory `feedback_python_invocation`).
- `_dash_py_tidy` (`dash.ado:238`) pops the names dash binds in `__main__`; a new program that binds more names must add them there.
- A second Python module is not importable by name today: nothing puts the package folder on `sys.path` (it is removed on purpose), and on a `net install` the `.py` files land in `PLUS/py/` while `.scheme`/`.ado` files land in `PLUS/d/` (`dash_render.py:10315-10330`). A new module must be loaded the same explicit way (by path, under a fixed `sys.modules` key) or exec'd by `dash_render.py`.

### 3.10 Adding files to the package

> **Note of 03dec2026.**  The lists below were not re-read item by item after the consolidation.  They grew by the 19 renderer parts `dash_render_<name>.py` (in `dash.pkg`, the lint paths and the installed-layout tests) and by `test/served_suspended.json`.  Of the guards named here, `test/test_no_orphans.py` and `test/test_program_coverage_map.py` were deleted on 03dec2026 (ruling U-2; index A-26), so `test/program_coverage_map.py` needs no entry for a new program; `test/function_test_map.py` still has its test.  A new renderer part is covered by everything that already handles `dash_render_*.py` (index A-28).  To confirm at execution: the present contents of each list.

- `dash.pkg`: one `f <file>` line per shipped file (today: `dash.ado dash.sthlp dash_setup.ado dash_setup.sthlp dash_parse.mata dash_render.py dash_setup_lib.py dash_magic.py _dash_skip.ado dash_requirements.txt` and 26 `dash-*.scheme`); the description text says "forty-four twoway plot types". `stata.toc` has one `p dash dash.pkg` line.
- Guards that hold file lists and will go red until told about a new file: `test/test_packaging.py:315` `_PACKAGE_FILES`; `test/test_no_orphans.py:52` `_ADO_FILES`, `_MATA_FILE`; `test/test_program_coverage_map.py:36` `_ADO_FILES`, `_MATA_FILES` (with `test/program_coverage_map.py`, `test/function_test_map.py`, `test/test_function_test_map.py`); `scripts/measure_stata_coverage.py` + `test/test_measure_stata_coverage.py`; `test/test_installed_layout.py` (78 s, installs into a clean PLUS); `scripts/run_release_gate.sh` (net install, then examples and schemes from the install). 94 test files name `dash_render.py` and 156 test files name `dash_parse.mata` literally (many `qui run "../dash_parse.mata"` in cscripts): tests of code in new files must load the new files themselves.
- `make lint` paths: `LINT_PATHS = dash_render.py dash_setup_lib.py dash_magic.py test scripts` (Makefile ~217).
- Optional packages: `dash_setup.ado:423` on and 936-1033 record that scipy/statsmodels **were** optional and no package is optional now ("No package is optional"). An optional `networkx` extra re-introduces a state the setup code and its tests removed; `dash_requirements.txt` and `scripts/make_requirements_lock.py` are the pinned lists.

## 4. The registry

- One namespace for graphs, KPIs and images: global `dash_graph_registry` (space-separated names, in order).
- A graph's globals: `dash_json_<name>` (its JSON), `dash_spec_<name>` (the command as typed), `dash_tu_<name>` (t-axis unit), `dash_frm_<name>` (frame it was registered in), `dash_sch_<name>` (plots for the page's scheme check); function points in a private file (`_dash_fpts_*`). KPI: marker `dash_kpi_<name>` and fields `dash_kpi_<name>__<fld>` (`_dash_kpi_fields()` `dash_parse.mata:8099`). Image: `dash_img_<name>` and `__pth __cap __alt __lnk`.
- `_dash_item_globals(name, out)` `dash_parse.mata:8140-8170` lists the exact globals of one item; `_dash_drop_item` (`dash.ado:13131`) retires them; `_dash_clear` (15047). A new kind that stores any new global must add its names there or a replace leaves them behind.
- `_dash_register_graph <name sc> <json sc> <spec sc> [<fpts sc>]` `dash.ado:14230-14410`: arguments are names of Mata string scalars (by value); name rules (no two underscores in a row, length so that globals stay within 32 characters), `name(x, replace)` split by `_dash_name_split` (13181), cap `_dash_graph_cap` (6680, limit `graphs` 100, r(134)), prints `dash: graph '<name>' registered.`
- Pick-up: `_dash_prepare_spec` (`dash.ado:15971-17284`) walks the registry and assembles the master JSON (17261) for both `_dash_build` (17285) and `_dash_serve` (17663; `_dash_serve_spec` 17536). The three option lists (prepare/build/serve) are held equal by `test_serve_options.py`.
- Notebook display: `_dash_notebook_wanted` (12917), `_dash_nbdisplay_check` (12967); Python `_dash_nb_queue(path, kind, mode)` (`dash_render.py:4279`, called at `dash.ado:15003` for a one-line graph and 17501 for a build) and `_dash_nb_flush()` (4319, called from `dash_magic.py:800`).
- So a new graph kind that produces a **graph JSON object with `plots`** and registers through `_dash_register_graph` is picked up by build, serve, layout(), tabs(), link(), filter() and the notebook with no further registration. A kind that is not plot-shaped (as KPI and image are not) needs its own marker globals, `_dash_item_globals` rows, a branch in `_dash_prepare_spec` and a top-level key in the master JSON.

## 5. Schemes

- Shipped schemes are dash's own translations, `dash-<name>.scheme` in the package root (26 files, about 1,200 lines each), every colour resolved to hex, each line with a `* provenance:` comment. Made from `test/fixtures/scheme_truth.json` by `scripts/extract_scheme_truth.py` (header of `dash-stcolor.scheme:1-30`).
- `SchemeParser` `dash_render.py:10285`: `__init__` 11653, path resolution 11793-11990 (shipped file, installed `PLUS/d`, ado-path candidates, admission guards), `_parse_file` 12044, `_scheme_tokens` 12089 (Stata's own tokenising), `_include` 12234, typed readers `_color` 12324, `_gsize` 12476, `_intensity` 12518, `_lpattern` 12537, `_lwidth` 12582, `_yesno` 12641, `_margin_px` 12668, `_choice` 12842; `_init_properties` 13201-14015 turns keys into attributes; per-plot defaults `default_color(index, plot_type)` 14090 through `_cycle_for(plot_type)` 14066, `area_intensity` 14606, `plot_line_width` 14375, `dots_style` 14276, `style_bundle` 14418.
- Stata's own scheme and style files are also read at run time for named styles: `_stata_scheme_props` 14625 (keys in `_STYLE_STATA_KEYS`), `_style_walk` 14669; ado dirs come from the spec's `scheme_dirs` (Mata `_dash_scheme_dirs_json`).
- Stata-side checks: `_dash_shipped_schemes` (`dash.ado:4610`), `_dash_scheme_dirs` 4627, `_dash_scheme_check` 4645, `_dash_scheme_shadow` 4675, `_dash_session_scheme_check` 4693. D79: a graph's `scheme()` draws that graph only; the page uses build's `scheme()`/`theme()`/`c(scheme)`.
- What exists for the graph families: `dash-stcolor.scheme` already carries a few lines (`color pieline`, `linepattern pie`, `linewidth pie`, `gsize pbarlabel`, `gsize pboxlabel`, `linewidth pbar`, the `dot*` entries used by twoway dot). A grep found **no** `p#bar`, `p#box`, `p#pie`, `p#dot` colour rows, no bar-gap/`numstyle` bar entries, and no box/median/whisker entries. `dash.sthlp:8554` states that the scheme directives dash does not carry are those for `graph bar`, `box`, `pie`. So WP-52 must extend `extract_scheme_truth.py`, the fixture, all 26 scheme files and `_init_properties`; the help sentence must change.

## 6. Notebook rewriter (`dash_magic.py`)

- Standard library only at module level (PD-51.4). Word sets at 78-127, each "measured: test/fixtures/wp51_command_words_truth.json" (made by `scripts/extract_wp51_truth.do`): `_TWOWAY_WORDS {tw two twoway}`, `_GRAPH_WORDS {gr graph}`, `_GRAPH_TWOWAY_WORDS`, `_SHORTCUT_WORDS {sc scatter line tsline tsrline}`, skip sets `_EXPORT_WORDS _COMBINE_WORDS _SAVE_WORDS _DISPLAY_WORDS` in `_SKIP_KINDS` (113), guards `_ALL_TWOWAY_PREFIXES`, `_ALL_GRAPH_PREFIXES`, `_DASH_SUBCOMMANDS {clear build serve kpi image notebook}` (125).
- `_match(masked, pos)` 345-384 is the only rule table: twoway word -> replace span with `dash`; graph word + twoway word -> `dash`; graph word + export/combine/save/display -> insert `_dash_skip {n} `; shortcut word with an argument -> insert `dash `; never writes `dash twoway`/`dash graph` (372-374).
- To extend: (a) `graph bar|hbar|dot|box|hbox|pie|matrix` (with Stata's measured spellings of both words) need a branch in the `_GRAPH_WORDS` arm that rewrites to `dash graph bar`, `dash graph dot`, `dash hbar`, ...: for bar and dot the rewrite must **keep** the word `graph`, which the guard at 372-374 and `_ALL_GRAPH_PREFIXES` forbid today; (b) standalone commands (`histogram`, `kdensity`, `qnorm`, `marginsplot`, `sts graph`, ...) join `_SHORTCUT_WORDS` or a new set, with measured minimum abbreviations (`hist`, `kdensity`, ...); two-word commands (`sts graph`, `meta forestplot`, `cluster dendrogram`) need a two-word rule like the graph arm.
- Fixtures and tests: `test/fixtures/dash_magic_rewrite.tsv` (90 rows: id, family, data, parity, input, expected, events), `test/fixtures/wp51_command_words_truth.json`, parity run in `test/test_wp51_truth.cscript`; skip messages `SKIP` dict 679-704; `_dash_skip.ado` is the Stata no-op that records skipped lines.
- Note for histogram/kdensity/lowess: `dash.sthlp:2629-2634` says today these typed as commands "draw a Stata graph through twoway as before"; the rewriter leaves them to Stata. WP-52/53 changes both the sentence and the rewriter.

## 7. Tests and gates

### 7.1 Tiers (Makefile 24-142, `test/conftest.py`)

| Target | What | Notes |
|---|---|---|
| `make test` | pytest default tier under Stata's Python (`DASH_STRICT=1 DASH_BASELINE=stata`) | pytest 8.4 / Bokeh 3.8; the 5-minute target; 284.6 s on 13nov2026 |
| `make test-dev` | same under `$(PYTHON)` (use `PYTHON=/opt/homebrew/bin/python3.14`) | pytest 9 / Bokeh 3.9 |
| `make test-release` | `-m release` (Chrome, nested pytest, big data) | left out of whole-suite runs |
| `make test-batch` | `-m batch`: `test_mode_parity.py` + the 52 files listed in `test/test_test_tiers.py` | since 22nov2026 not in `test-all` |
| `make test-notebook` | `-m "notebook or notebook_e2e"` on `.venv-notebook`, `-n 0` | `NB_PY=` from a worktree |
| `make test-all` | `scripts/run_all_tests.sh`: default pytest (dev), notebook tier less `test_notebook_frontends.py`, default cert; never more than 8 workers | about 800-835 s on 13nov2026 |
| `make cert` | cscripts through `scripts/run_cert_suite.sh`, `DASH_CERT_SESSIONS` (1-8) | default tier |
| `make cert-release` | the closed WPs' truth scripts only (`_cert_release` list, `test/run_all_cscripts.do:189`) | |
| `make cert-all` | both tiers | memory: never at closeout (closeout is test-all then cert-release) |
| `make gate` / `make release` | net install + examples + schemes + cert | |
| `make truth`, `make corpus`, `make gallery`, `make guide`, `make guide-notebook`, `make lint` | by hand only | |

pytest config: `pyproject.toml` `addopts = "-n 8 --dist loadgroup"`. `conftest.py`: session lock `/tmp/dash-full-suite-<uid>.lock` (225-311), memory guard (133-161), tier rules `_TIERS_KEPT` (323), `_runs_tier` (328), `_BATCH_MARK`/`_batch_file` + `pytest_ignore_collect` (366 on) which skips collection of files whose module `pytestmark` is `batch`. Standing memory rules: run whole suites only when the maintainer asks; one heavy job at a time; verify with the 1-2 directly covering files.

### 7.2 The per-WP truth cscript (PD-6)

- Template `test/templates/wp_truth_template.cscript`; one script per WP, `test/test_wpNN_truth.cscript` (existing: 29-31, 33-38, 40-47, 49, 51). Head of `test_wp49_truth.cscript:1-50` states the rules: every comparison with twoway's drawing or Stata's values lives here; blocks `* ==== S<MM> <lead id>: <what> ====` ... `* ==== end S<MM> ====` appended above the marker line; case ids `Q<NN><MM>-<k>`; tally helpers `_wNN_expect`/`_wNN_done`; refusal/message/return-code checks join the **existing** script for their area (merge rule R1); `WPNN_ONLY=S<MM>` runs one block.
- Registration: a row in `test/run_all_cscripts.do`'s shard table (e.g. line 183 for wp51) added with `python3 scripts/cert_shards.py add test_wpNN_truth.cscript`, a `// secs` line (214), a numbered run block (3924 on); when the WP closes the script joins `_cert_release` (189). `test/test_cscript_hygiene.py` (`_wp_blocks`, about line 1256) checks block heads against a per-WP id dict (WP-51 added `WP51_ITEMS`).
- Helpers: `test/cert_helpers.do`, `test/cert_svg.do` (reads Stata's SVG export; `scripts/svg_truth.py`, `svg_layer.py`, `svg_chrome.py`, `svg_text_runs.py`, `svg_scheme_visual.py` are the Python readers). These readers were written for twoway's SVG; whether they read `graph bar`/`box`/`pie` SVG was not checked.
- Concurrency: Stata only via `scripts/stata_slot.sh` / `stata_batch.sh` (`STATATMP=<dir>/` with trailing slash; many concurrent sessions can drop `python_exec` from Stata's settings).

### 7.3 Image pairs (D90) and the corpus

`scripts/corpus/`: `extract.py`, `datasets.py`, `twoway_run.py`, `dash_run.py`, `verdict.py`, `summary.py`, `calibrate.py` (+`calibration.tsv`), `ledger.py` (+`ledger.tsv`), `guard.py` (+`guard_examples.txt`), `pairs.py` (+`bug_pairs.jsonl`), `gallery.py`, `audit_probes.txt`, `readme_examples.txt`. Fixtures `test/fixtures/corpus_baseline.json`, `corpus_ledger.json`, `corpus_verdict_rules.json`, `conformance_corpus.txt`. The Stata side is named `twoway_run.py`: confirm it can run a non-twoway command before relying on `pairs.py` for graph bar/box/pie (not read in this pass). Pair pages for bugs live under `docs/bugs/pairs/`. Rule: a pair matches only if the whole image does.

### 7.4 Chrome / front-end tests

Release tier (headless Chrome); notebook front-ends in `test/test_notebook_frontends.py` (release only). Memory: JS changes need all Chrome tests and the digest pins re-derived; agents must browser-check new JS. `test_bokeh_document_hygiene.py` exists for document-level checks.

### 7.5 Count guard and the 5-minute rule

- `test/test_suite_cases_kept.py`: `FROZEN` holds the per-file case counts at WP-50's base for the files WP-50 moved or sped up; dropping a test, parameter or probe turns `test_counts[<file>]` red. DISCOVERY's "speed work first" must go through this guard (update `FROZEN` only for a real, ruled change).
- Profile: `.ultraplan/handoff/wp50-profile.txt` (13nov2026): before the speed work `make test` was 1,056 s, 34,833 tests, 8,139 test-seconds on 8 workers (setup 220, call 5,552, **teardown 2,367**), collection 22 s. Slowest files then: `test_contour_gen.py` 397 s, `test_contour_js.py` 268, `test_contour_layers.py` 215, `test_contour_interp.py` 152, `test_serve_token.py` 118, `test_estimator_cost.py` 105, `test_server.py` 100, `test_js_fit_refit.py` 100 (1,503 tests), `test_date_axis_residuals.py` 97, `test_installed_layout.py` 79. After WP-50: `make test` 284.6 s, test-all 802-835 s (pytest 555-583 s, cert 234-238 s on 8 sessions). Tools: `scripts/suite_profile.py`, `scripts/gate_timing.py`, env `DASH_SUITE_TIMING=<file>.json`; other notes in `.ultraplan/handoff/TEST-PERFORMANCE.md`, `TEST-PRUNING-ANALYSIS.md`.
- Headroom today is about 15 s under 300 s, so the plan's "about 40 s of new tests" does not fit until the first WP cuts the existing run.
- Where a per-WP allowance could be enforced: (a) a test beside `test_suite_cases_kept.py` that reads the last `DASH_SUITE_TIMING` JSON and sums test-seconds for files matching a WP's name pattern against a table of allowances; (b) the `// secs` lines and shard table in `run_all_cscripts.do` already record per-block seconds for cert (`scripts/cert_shards.py`, `SPLIT_MIN 228 s`); (c) `test/test_test_tiers.py` is the list that moves a file to the batch tier.

## 8. Docs and plan formats

### 8.1 `dash.sthlp` sections (marker: line)

`syntax` 67, `description` 188, `install` 294, `plottypes` 309 (to ~990, one block per type), `differences` 990 ("Differences from twoway", numbered items; item markers 1907-2102; memory: "Resource limits" stays the last item; items 31-33 were added 22nov2026), `validation` 1556, `subcommands` 2140, `registry` 2257, `dashboard_options` 2318, `export` 2429, `graphintegration` 2529 (holds "Commands that draw through twoway" at 2629-2672 with the histogram-normal, marginsplot and sts graph recipes), `accessibility` 2674, `results` 2703, `layout` 2733, `tabs` 2812, `linking` 2855, `toolbar` 2926, `table` 3002, `filters` 3039, `kpi` 3179, `frames` 3338, `image` 3385, `server_mode` 3423, `notebooks` 3906, `tempfiles` 4323, `limits` 4420, `examples` 4606, `faceting` 4658, `marker_labels` 4950, `smoother_options` 5117, `weights` 5804, `region_options` 5918, `axis_options` 6078 (`dashonly` 6911), `colorvar` 7370, `geometry` 7692, `markers` 7826, `scheme` 8022, `unsupported` 8612 ("Unsupported Stata twoway options"; memory: count stays 33), `dependencies` 8880. Viewer jump list at the top (line 39 on).

Sentences that the new work makes false and that help-claim tests probably pin: 2629-2634 (commands draw through Stata), 4090 (Stata's own pictures: graph bar, graph box, histogram), 8554 (scheme directives for graph bar/box/pie not carried), 8699 and 8849 (`blabel()` is graph bar's). Help-claim tests: `test/test_help_claims_*.py`, `test/test_false_sentences.py`, `test/fixtures/help_examples.txt`, `help_claims_6_truth.json`, `test_unsupported_report_is_true.py`.

### 8.2 Gallery, guide, pages

- `docs/gallery/`: `index.html`, one page per plot type (48 pages incl. `scatter-2..4`), `corpus.json`, `svg/`; built by `scripts/corpus/gallery.py` from a corpus run (`make gallery`), which also rewrites README.md's gallery block; `scripts/pages_index.py` builds the site index. Latest commits (`03418c94`, `965e20a2`) gave every page one bar with a Gallery menu.
- `docs/guide/`: `guide.md`, `examples/*.do` with their `.html`, `BUILD.md`, `jupyter-notebook.ipynb/.html`, `NOTEBOOK-BUILD.md`; built by `scripts/guide_examples.py` and `scripts/guide_notebook.py` (`make guide`). Workflow copies sit in `docs/guide/pages.yml` and `docs/guide/test.yml`; the live ones are in `.github/workflows/` (CI: 4 `DASH_SHARD` jobs on a 2-CPU Linux runner with no Stata, Python 3.11).
- `docs/bugs/pairs/`: image-pair pages for BUGS entries.

### 8.3 CHANGELOG, BUGS, rulings

- `CHANGELOG.md`: `## 0.1.0, 19nov2026`, then `### Results that change`, and per-WP headings `### New in WP-51`, `### Fixed in WP-50` ...; W0 of each WP adds the heading with one lead sentence (PD-51.11); items end with `(WP-nn)`. DISCOVERY sets one version step per closed WP (0.2.0, 0.3.0, ...), so WP-52 opens `## 0.2.0`; the version also sits in `dash.ado:1,29`, `dash.pkg` (Version, Distribution-Date) and the help.
- `BUGS.md` (about 6,800 lines): entries with an id by area (e.g. `basic:PT-11`, `AX-12`, `LT-22`), severity S1-S3, and a `- Resolution:` line in the forms `Fixed <date> (<commit/WP>)`, `Documented <date> (Dnn). dash.sthlp, Differences from twoway item N (dash##marker)`, `Will not be fixed <date> (D88|D89|D91): ...`, `Partly`. `test/test_false_sentences.py::test_a_closed_entry_states_its_pin_and_closure` checks closed entries (PD-4 clauses).
- Rulings: maintainer rulings are numbered `D<n>` across WPs and cited in BUGS.md resolutions, memory notes and plan files; per-plan decision files are `.ultraplan-archive-20261010/review/DECISIONS.md`, `.ultraplan-archive-20261020/review/DECISIONS.md`, `.ultraplan-archive-20261118/review/DECISIONS.md` (A-n and D-n ids). The highest number found anywhere is **D92** (BUGS.md:6432, 22nov2026), so the next free number is **D93**. No single file listing D1..D92 was found in this pass (see §10).

### 8.4 Previous plan's format (`.ultraplan-archive-20261124/`)

- Files: `DISCOVERY.md PRD.md RESEARCH.md PLAN.md VALIDATE.md SUMMARY.md STATE.md`, `research/` (`codebase-notebook.md`, `installed-sources.md`, `web-notebook-display.md`, `trial-run.md`, ...), `review/REVIEW-51-1.md`, `REVIEW-51-2.md`, `sections/`.
- `PLAN.md` headings: Architecture overview; Tech stack; Sections; Dependency graph; Batch execution order; Counts; Review Notes (date, self-review results, category results, refinement questions asked, sections modified).
- `sections/index.md`: Overview (WP, sections, batches, items, risk colours, task and commit counts); **Decision record (binding)**: maintainer rulings `M1..` in a table with sources, architect decisions `PD-51.n`; **Interfaces (binding)**: names later sections code against; then the batch table (not read further).
- `sections/BRIEF.md`: Inputs; Interpreters (hooks enforce these); Banned; XML task schema; File layout, in this order: `# Section NN-MM: <name>` with a `> Part of / Items / Risk / Batch / Depends on / Blocks / Tasks / Case-id prefix` line; Overview (missing today / after this section / test order and commit rule); Section decisions `D-NN-MM.a ...`; Risk `[colour]` with Why / Risk factors / Mitigation; Dependencies; Evidence (anchors and 3-10 line excerpts, measured facts, tests to flip never delete); User stories `US-NN-MM.k`; Business requirements `BR-`; Technical requirements `TR-`; Boundaries; Stata truth; TDD test stubs (failing regression tests first, then cscript cases `QNNMM-k`, then pins to flip); Test plan table (what / how / fixture / tier) with acceptance criteria `AC-`; Tasks (commit-boundary paragraph, then XML tasks); Section completion criteria; Notes.
- Section file names: `section-NN-MM-<slug>.md`. One commit per item, subject ending `(WP-NN <id>)`.

## 9. Reusable pieces and likely conflicts

**Not present today (confirmed by grep on `dash_render.py`):** `FactorRange`/categorical ranges (0 hits), `wedge`/`annular_wedge`, `vbar_stack`/`varea_stack`, `hex_tile`, `GraphRenderer`/`from_networkx`, tile sources, `TapTool`, image glyphs. `MultiPolygons` appears once, in a JS comment for contour bands (40723).

**Present and reusable:**

- Bars as quads/vbars with Stata's geometry: `map_bar` 21740, `map_rbar` 26499, histogram quads; outline-only overlay tagged `dash_outline` (WP-47 PT-4); `barwidth()`, `base()`, `gap()`, `baroffset()` handling; fixtures `bar_geometry_truth.json`, `horizontal_truth.json` (horizontal bars already drawn for twoway `bar, horizontal`).
- `map_dot` 27091 and `dots_style()` 14276 (twoway dot with its dotted guide lines, cap `_DASH_DOTS_MAX`): close to `graph dot`'s look, but on a numeric axis.
- Polygons: `fig.patches(...)` at 29700 (arrowheads) and contour bands; `varea` (3 uses), `segment` (10), `rect` (9), `multi_line` (1).
- Text placed at data coordinates: marker labels (`Text` glyph, §3.7), added text `text()`/`ttext()` with boxes (`_dash_added_text`, textbox styles in SchemeParser 13066-13187). No table-like text columns (forest plot) exist.
- Value-labelled numeric axes: `xlabel(..., valuelabel)` and custom tick labels through `FixedTicker`/`CustomJSTickFormatter` (35309, 45267). A graph-bar category axis could be drawn as a numeric axis with labelled ticks at computed positions, which keeps every existing axis option, log/date code path, range padding rule and filter JS working, at the price of computing group gaps by hand. `FactorRange` would need every axis-touching function checked (the file assumes numeric ranges throughout: `_dash_limit_ranges_to_primary` 60131, tick generators `_dash_axis_ticks_stata` `dash.ado:9293`, `_dash_stata_ticks_gen` 9237).
- Aggregation with member rows for linked selection and filter recounts: histogram's `<prefix>_bin_rows` + `dash_hist_bin_rows` JS (38956); `GlyphMapper._agg_member_ids`, `_masked`, `_layer_weights`, `_layer_weight_column`.
- KPI statistics (`_kpi_statistic` 82812: mean, median, percentiles, sum, count, min, max, sd with weights; truth `kpi_truth.json`, `kpi_pctile_truth.json`, `kpi_weights_truth.json`) cover most of `graph bar`'s `(stat)` list; Mata `_dash_kpi_pctile`.
- Stata-computed points with the stale cue (§3.6): the route for every model-based command.
- SVG image panels (`dash image`), not raster images.
- Scatterplot matrix: no existing grid-of-linked-scatters helper was found beyond `gridplot` and by() panels; link() across graphs exists (`_linked_scatter_view`).

**Refuse vs note:**

- Notes: Mata `_dash_note(lead, text, tail)` and the held-notes queue `_dash_pn_start/_at/_flush/_graph/_sec/_end/_inject/_drop`, `_dash_panel_note`, `_dash_pending_note`; ado `_dash_report_ignored` (10704), `_dash_pend`/`_dash_refuse_pendmsg` (13659-13677); Python `_dash_warn_once(key, message, ...)` (31766), `_dash_note_release` (31915), served `_dash_app_note_hook` (81071).
- Refusals: Mata `_dash_say("err", lead, user_text, tail)` then `exit <rc>`; the `_dash_refuse_*` family (`dash.ado:13584-14183`: unbound, mlabff, gunique, jit, asp, nam, title2, repeat, kernel, foreign, unknown), `_dash_plot_cap_refuse` (6746), zero-observation rules `_dash_zero_obs_check` (10093) / Mata `_dash_zero_obs_rule`. Python errors: `DashLimitError`, `DashSpecError` (2997-3001).
- Resource limits: `_dash_limit_table` (`dash.ado:6515-6529`): `graphs images plots filter_options by_groups tabs filters reflines added_text table_rows`, each `default,ceiling`, moved by `$dash_max_<key>`; `_dash_limit` (6569), `_dash_limits_json` (6653); Python `_dash_limits` (3025), `_dash_limit_hint` (3066); help `limits` 4420. **Existing count limits refuse** (r(134)) or truncate with a note; DISCOVERY's rule for the new types is "warn but draw above a measured cap", a different behaviour that needs its own row kind or a flag, and help text that today says each limit "has a ceiling that nothing moves".

**Likely conflicts:**

1. `syntax` option-count ceiling (§2.2) for the histogram/kdensity command-only options.
2. The served app's copy-by-source design (§3.5) versus new Python files.
3. Python module loading by path with `sys.path` scrubbed (§3.9), and `.py` files installed to `PLUS/py` while everything else goes to `PLUS/d`.
4. Tables keyed by twoway plot type everywhere (catch-all tables, `applies`, type sets, `_cycle_for`), and the `Supported:` literal.
5. `_dash_prefix_word` and the rewriter's "never write `dash graph`" guard versus R3.
6. Guard tests with closed file lists and closed plot-type sets (§3.10, §3.2): each new file and type must be registered in them in the same commit.
7. No optional-package state exists in `dash_setup` any more (§3.10).
8. The 5-minute run has about 15 s of headroom (§7.5).
9. Help sentences that become false (§8.1), pinned by help-claim tests.
10. "No overlays" for new types: `_dash_plot` assumes any segment list may be overlaid; a new type's route must refuse `||` and `()` groups itself, in Stata's words for that command.

## 10. Not determined in this pass

- GitNexus (`node .gitnexus/run.cjs query/context`) was not queried; all anchors come from grep/sed. Callers and blast radius of any symbol named here must be taken from `impact` before editing, as CLAUDE.md requires.
- Where D1..D79 are listed as a set (only citations were found; the three archived `DECISIONS.md` files and ROADMAP/GAPS files were not opened). "Next free = D93" rests on D92 being the highest citation in BUGS.md, CHANGELOG.md, ROADMAP.md and the 20261124 archive.
- The inside of the generators (`gen_twoway_takes_table.py`, `gen_applicability_table.py`, `gen_value_refusal_table.py`) and whether they can emit a second table for a non-twoway family without change.
- Whether `scripts/corpus/twoway_run.py`, `pairs.py` and `test/cert_svg.do` handle a Stata graph that is not a twoway graph (bar/box/pie SVG structure differs).
- `dash_setup.ado`/`dash_setup_lib.py` internals (how a package list is declared, PEP 668 / venv paths) beyond the lines cited; the notebook option handling there.
- `_dash_prepare_spec`'s body (15971-17284) and `_dash_render_immediate` (14417-15046) were not read line by line; the JSON key list for a graph object (`plots[].type/yvar/xvar/options`, graph options) was inferred from the mapper signatures and the master JSON, not from the writer.
- The exact contents of `test/test_test_tiers.py`, `scripts/run_all_tests.sh`, `scripts/cert_shards.py`, and the batch table and interface block in the archived `sections/index.md` past line 60.
- How `DashRenderer.render` (86874) and `_make_figure_body` (83755-84461) assume numeric x/y ranges in detail; the FactorRange-vs-numeric-axis choice in §9 needs a short trial run.
- `.github/workflows/*.yml` contents and the BUGS.md heading structure (a grep for `##` headings returned nothing; entries appear to be list items).
- Whether `dash gr bar` should be accepted as `dash graph bar` is (Stata takes `gr`; needs a ruling), and Stata's minimum spellings of `bar hbar dot box hbox pie matrix` after `graph` (not measured).
