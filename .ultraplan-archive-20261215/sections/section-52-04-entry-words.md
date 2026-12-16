# Section 52-04: Entry words, the family entry program and soft caps

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).
> **Does not start before index A-37 is answered** (trial T-5 of 52-01: whether `_dash_graph.ado` can call `dash.ado`'s stage programs; this file's N-6).  Index A-38 to A-45 settle this file's other cross-section points.

> Read `index.md`, "Phase 4 review (24nov2026)", as well: it amends this file where they differ, and the update of 03dec2026 overrides both.

> Part of: WP-52 (Groundwork; `graph bar`, `hbar`, `graph dot`) · Items: EN-1, EN-2, EN-3 · Risk: red · Batch: 52.2 · Depends on: 52-03 · Blocks: 52-05, 52-06, 52-07, 52-08 · Tasks: 14, 4 commits · Case-id prefix: Q5204

## Overview

**What is missing today.**  `dash` knows six first words of its own (`kpi`, `image`, `build`, `clear`, `serve`, `notebook`; `serve` is refused while the served application is suspended); everything else is a twoway plot (program `dash` in `dash.ado`).  Before any routing, `graph` and `gr` are refused in twoway's words (`_dash_prefix_word()` in `dash_parse.mata`, called by `dash`), so `dash graph bar ...` cannot start.  There is no program a new graph type enters through, so there is nowhere to parse `graph bar`'s own grammar while keeping dash's standard options, `by()`, `name()`, `saving()`, `nodraw` and the notebook behaviour.  And every size limit dash has refuses with r(134); the maintainer ruled that new types warn and draw (M12).

**What will be true after.**

- **EN-1.**  One table, `tables/first_words.tsv`, lists the first words that are graph types of their own (A-30): each with its second word if it has one, the shortest spelling of each, its internal key, its entry program, its chooser, whether it is active, and the lowest Bokeh it needs.  `scripts/gen_tables.py` writes from it the Mata function `_dash_first_words()` in `dash_parse.mata` and the word sets of `dash_magic.py`; the words the refusal adds after its `Supported:` list are read from that function when the refusal is printed.  No row is active at this section's close.
- **EN-2.**  `dash.ado` routes a first word of an active row before the plot fall-through, and `_dash_prefix_word()` lets `graph` and `gr` pass only before a spelling of `bar` or `dot` that an active row holds (A-4).  With no active row every command behaves exactly as at the base.
- **EN-3.**  `_dash_graph`, in `_dash_graph.ado`, is the families' entry program: `_dash_graph <key> <rest as typed>`.  It reads what is the same for every family (`if`, `in`, weights, the refusal of overlays), hands the family's own grammar to one program per key (which 52-06 and 52-07 write), and then calls the stages `_dash_plot` is made of (A-31) for the standard graph-wide options, `by()`, `name()`, `saving()`, `nodraw`, the notebook, and registration or immediate drawing.  It returns the family's r() results.  Limits gain a second kind, `warn` (A-12): above a measured threshold dash prints `dash: <n> <things> may be slow in the browser (over <cap>)` and draws; the existing limits and their r(134) are untouched.  A new certification script, `test/test_graph_family.cscript`, holds the routing, refusal, message and return-code cases (index R1).

**How the section ends in a shippable state.**  The table holds the three WP-52 rows with `active` 0, the routing code is in `dash.ado`, and the skeleton is complete.  So `dash graph bar mpg` still says `graph is not a twoway plot type`, r(198), and `dash hbar mpg` still says `hbar is not a twoway plot type` with today's `Supported:` list.  Only the certification script switches rows on, for its own session, by standing a table of its own in place of `_dash_first_words()` (D-52-04.a); there, with a throwaway family program, a family graph is registered, drawn and returned.  52-06 sets `active` to 1 for `gbar` and `ghbar` in the commit that adds their grammar and mapper rows; 52-07 does so for `gdot`.

**Proof that today's commands are unchanged (A-33).**  Each task that changes code ends with `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14`, which must report no difference.  There is no replay test.  At this section's close no row is active, so nothing a user types gives a different answer and no baseline changes; the difference A-33 allows in advance (the refusal text of `dash graph bar`, `dash graph dot` and `dash hbar`) arrives when 52-06 and 52-07 switch their rows on.

**Test order and commit rule.**  Per item: failing certification cases first (failure text saved), code, the item's cases, one commit on `wp52-s04`.  EN-1 changes nothing a user or a test can observe (U-2: no test of the table's text), so its failing cases are EN-2's, written in task 01 before EN-1's code.  Four commits: EN-1, EN-2, EN-3 (the entry program), EN-3 (soft caps).

### Section decisions

- **D-52-04.a  A row is routed only when its `active` cell is 1 (A-30, replacing A-2's active list and its global).**  `_dash_first_words()` is generated with every row, active or not; the matcher takes the rows as an argument and skips a row whose `active` is not `"1"`.  No shipped code reads a global to switch a row on.  A certification case switches rows on for its own session by replacing the function in memory: it copies the shipped rows into a Mata matrix, sets their `active` column to `"1"` (and adds a throwaway row where the case needs one), drops `_dash_first_words()` and defines a stand-in that returns that matrix; at its end it drops the stand-in, and the next `dash` command's guard (`_dash_require_mata`) reloads the library from its file because the function is in its `_needed` list.  To confirm at execution (task 01): that compiled Mata functions call the stand-in, and that the guard restores the shipped function.  If either fails, see "Needs a ruling" N-1.
- **D-52-04.b  The look-ahead and the spellings are in the table (A-1).**  A row is one word (`hbar`) or two (`graph` + `bar`).  Each word has a minimum cell.  A minimum cell holding one entry is the shortest spelling: any prefix of the word from that length on is taken.  A cell holding several entries, separated by one blank as `tables/README.md` rules, is the closed list of spellings and no other prefix is taken; `graph` is such a word (`gr graph`, if trial T-3 confirms WP-51's measurement).  Matching is in lower case as typed; a capital letter matches nothing.
- **D-52-04.c  The entry program calls the stages; it copies none of their text (A-31).**  `_dash_plot` (in `dash.ado`) is 374 lines that call twelve stage programs `_dash_plot_*`; each stage takes and gives named locals through `_dash_stg_put` and `_dash_stg_get` (`dash_parse.mata`).  `_dash_graph` parses its own grammar, then calls nine of those stages in `_dash_plot`'s order, with the same hand-over.  Evidence E5 says, stage by stage, what each reads and writes and what a one-plot family graph must hand it.  Task 06 confirms each on a throwaway family key before EN-3 is written; a stage that does not take a family graph unchanged is put to the maintainer, and nothing in a stage is edited without that ruling.
- **D-52-04.d  One family program per key.**  `_dash_graph_k_<key>` (rclass, in `_dash_graph.ado`) parses the family's own grammar and returns one plot.  Its contract is TR-52-04.9.  When it is not defined, `_dash_graph` stops with the "no drawing code yet" line before it parses or registers anything.
- **D-52-04.e  Overlays (A-15, PD-52.17).**  `_dash_graph` refuses `||` at depth 0 outside quotes with the line and code Stata gives for that family (measured in 52-01), read from `_dash_family_overlay(key)` in `dash_graph.mata`.  A leading parenthesis is not refused here: `graph bar (mean) mpg` starts with one.  What Stata says to a parenthesised plot group inside a family command is the family grammar's to reproduce (52-06, 52-07).
- **D-52-04.f  Warn rows are kept apart from the refusing rows (A-12).**  `test/test_embedded_cells.py::TestTheTwoLanguagesAgree::test_the_limits_table_is_untouched` reads `_dash_limit_table`'s body with the pattern `(\w+)=(\d+),(\d+)` and requires the result to equal `_DASH_LIMITS`.  Warn rows are therefore written `key:cap:ceiling` in a second local, `_dash_warn_rows`, and held in a second Python dict, `_DASH_WARN_LIMITS`.  No existing limit test changes.
- **D-52-04.g  Provisional threshold.**  `bar_shapes` is 5,000 unless trial-run-52.md gives a measured value; 52-06 re-measures it in Chrome once bars are drawn and records the value in its commit; `graph dot`'s guide dots count toward it.  `matrix_panels` is not added here: it moved to WP-53's W0 (A-12).
- **D-52-04.h  The `Supported:` literal is not edited.**  Its six strings, in `_dash_seg_plottype` (`dash.ado`), stay byte for byte and stay written by hand (`.archplan/arch3-report.md` section 3: it is a message, its line breaks cannot change).  One Mata call after it, `_dash_first_words_say()`, prints a further line, `Also: <words>`, for the active rows of `_dash_first_words()`; with no active row it prints nothing.  This is how the refusal's words come from the table (A-30) without a generated block inside the message, and without a quoted word between the literal and its `exit(198)`, which `test/every_plot_type_draws_helpers.py::_advertised_plot_types` would read as a twoway type.
- **D-52-04.i  Four commits for three items.**  EN-3 has two commits, the entry program and the soft caps, each ending `(WP-52 EN-3)`: the two share no code and the second can be reverted alone.

## Risk: [red] -- the edit is on the path of every dash command

**Why.**  Program `dash` runs for every command; a wrong look-ahead turns a refusal into a route or a twoway `bar` into a family graph.

**Risk factors.**

- `bar` and `dot` are twoway types and stay so (M2); `graph` must pass in exactly one position.
- User text: the command holds quotes, `$` and backquotes; it is read by value in Mata and forwarded with `macval()` (the comment above the subcommand routing in `dash`), never put inside compound quotes.
- The stages were cut out of `_dash_plot` as its text stood: each still assumes twoway's plots (types, axes, the option words twoway takes).  `_dash_graph` is their second caller.
- Programs after the first in an ado-file may be local to that file when Stata loads it from the ado-path; the certification scripts `run "../dash.ado"`, which defines every program for the session.  Whether `_dash_graph`, in its own file, can call `dash.ado`'s stages in an installed copy is not verified (Notes, "Needs a ruling" N-6; task 06 checks it first).
- r() must survive from the family program to the user, past every stage, `_dash_py_tidy` and `_dash_result`.
- A generated function is on the path of every command: a generator fault breaks `dash scatter`.

**Mitigation.**  Inactive rows (D-52-04.a) make the routing unreachable for users until a family is complete.  `make arch-check-fast` runs after every code task (A-33).  The matcher `_dash_first_word_in()` is a function of its two arguments and is certified over a table of commands.  Task 06 confirms the stages on a throwaway key, in a session that loads dash from the ado-path, before any line of EN-3 is written.  The existing certification cases listed under Evidence E10 run unchanged.

## Dependencies

- **Depends on:** 52-03 (`_dash_graph.ado`, `dash_graph.mata`, `_dash_require_graph_mata`, the renderer part `dash_render_graph.py`); 52-01 (trial T-3: Stata's spellings of `graph` and of `bar`, `hbar`, `dot`; PD-52.17's measured overlay lines).
- **Blocks:** 52-05 (reads the soft cap), 52-06 and 52-07 (write `_dash_graph_k_gbar`, `_dash_graph_k_ghbar`, `_dash_graph_k_gdot`, add the family option tables to `tables/`, set `active` to 1), 52-08 (`dash_magic.py`'s rewriter reads the generated word sets).
- **Parallel batch:** none.  Batch 52.2 holds this section alone because it edits `dash.ado`'s entry.
- **Can run with:** nothing.

## Evidence

Read from the code on 03dec2026 at `a744871a`.  Anchors name a program or function and its file; find one with `grep -n "<name>" dash.ado dash_parse.mata dash_render*.py tables/* scripts/gen_tables.py`.

**E1. The refusal before routing**: in program `dash` (`dash.ado`), after `_dash_require_mata` and the dependency guard, and the Mata function it calls (`_dash_prefix_word`, `dash_parse.mata`):

```
mata: _dash_prefix_word()
if "`_pf_word'" != "" {
    mata: _dash_say("err", "", st_local("_pf_word"), " is not a twoway plot type")
    exit 198
}
```

```
w = (ustrregexm(st_local("0"), "^[a-zA-Z][a-zA-Z0-9_]*") ? ustrregexs(0) : "")
if (!anyof(("twoway", "tw", "two", "twow", "twowa", "graph", "gr",
            "gra", "grap"), strlower(w))) w = ""
st_local("_pf_word", w)
```

**E2. Routing and the fall-through** (program `dash`): the first word and the rest are read by value in Mata (`_subcmd`, `_args`); six `if "`_subcmd'" == ...` routes follow (`kpi`, `image`, `build`, `clear`, `serve`, `notebook`; `serve` calls `_dash_served_suspended serve` first, which refuses); then the plot route:

```
global dash__uv = string(_caller())
_dash_nbdisplay_check
capture noisily _dash_plot `macval(0)'
local _pn_rc = _rc
mata: _dash_pn_flush(1)
if `_pn_rc' exit `_pn_rc'
_dash_py_tidy
_dash_result
return add
```

`dash__uv` is the caller's version for a function layer; `_dash_plot_fn_points` drops it.  `_dash_plot` is not rclass; `dash` posts `r(filename)` through `_dash_result` (it reads the global `dash__rfile`, which `_dash_render_immediate` and `_dash_build` set) and `return add`.

**E3. The twoway type table** (`_dash_expand_plottype_str`, `dash_parse.mata`): rows `(full name, minimum)` between the generated markers `BEGIN table abbreviations` and `END table abbreviations`, written from `tables/plot_types.tsv` (44 rows); any prefix from the minimum on is taken, lower case only; `("bar","bar")` and a row for `dot` are in it.  A word that reaches no row returns `""`.

**E4. The refusal with the `Supported:` list** (`_dash_seg_plottype`, a stage of `_dash_process_segment`, `dash.ado`):

```
mata: _dash_say("err", "", st_local("_pt_word"), " is not a twoway plot type")
display as error ///
    "Supported: scatter line connected area bar spike " _n ///
    "lfit qfit lfitci qfitci lowess lpoly lpolyci fpfit fpfitci " _n ///
```

followed by four more strings and `exit(198)`.  The literal is written by hand.  `test/every_plot_type_draws_helpers.py::_advertised_plot_types` reads every quoted word from `"Supported:` to the next `exit(198)`, and `test/test_mode_parity.py` holds that set equal to the types the renderer draws.

**E5. The stages of `_dash_plot`** (`dash.ado`; `.archplan/arch2-report.md` section 2).  `_dash_plot` first empties the globals an earlier command may have left (`dash__rfile`, `dash__tunit`, `dash__pend`, `dash__pend_msg`, `dash__pnum`, `dash__poff`, `dash__dop`, `dash__opts_typed`, `dash__byg_noted`, `dash__bygt_noted`, `dash__sch_segs`, `dash__sch_defer`, `dash__sch_reg`, and the kept panel notes); this text is inline, not a stage.  It then calls the stages below in this order, with the per-plot loop (inline, calling `_dash_process_segment`) between `_dash_plot_after_opts` and `_dash_plot_graph_checks`, and by()'s own value check (inline: `_dash_option_rules`, then `_dash_validate_value` for the `by` rule alone) between `_dash_plot_t_options` and `_dash_plot_fn_points`.  The "takes" and "gives" lists are each stage's own, word for word.

| Stage | Takes | Gives | What it does | A one-plot family graph |
|---|---|---|---|---|
| `_dash_plot_split` | `0` | `_at_panels _g_cvn _g_cvupl _g_hascl _g_hascont _g_xs _g_ys _gq_if _gq_in _seg_* _tx_list _ty_cmd gopts_raw n_segs` | Checks the text (`_dash_check_utf8`, a stray quote and a bare string refused in twoway's words), splits it on `||` and `()` into plots (`_dash_split_segs`), reads the graph's `if`/`in` (`_dash_graph_qualifier`), sets the globals `dash__gq_if`, `dash__gq_in`, `dash__g_by`, empties the axis records (`_dash_axreq_clear()`, `_dash_axisn_clear()`), starts the counters | **Not called** (A-31): the splitter reads a leading parenthesis as a plot group, and `graph bar (mean) mpg` starts with one.  `_dash_graph` sets what this stage gives itself (TR-52-04.10 step 6). |
| `_dash_plot_after_opts` | `n_segs _gk_all gopts_raw _seg_* gk` | `_dash_ignored_acc _do_g _do_gpre _g_names_n _gac_rc _gopts_axraw _gund_acc _pt_gbad gk gopts_raw k _gafter_*` | On the options after the comma: takes `p1()`..`p20()` out (`_dash_p_take`, into the global `dash__pnum`), notes a spelling twoway refuses, routes `axis(2)` spellings, parses with `_dash_parse_graph_opts` (sclass), runs `_dash_gopts_checks` quietly and keeps its code in `_gac_rc`, copies each set option to `_gafter_<key>`, sets the global `dash__g_by` (reading `_seg_<k>` for a `by()` when the comma gave none) | Passes when `gopts_raw` holds standard graph-wide options only, so the family program takes its own options out first.  To confirm at execution: `p#()` on a family graph (taken out and read by nothing); `_dash_seg_by` on a `_seg_1` that holds no comma. |
| `_dash_plot_graph_checks` | `n_segs _gk_all _g_omraw _g_ompt _gopts_axraw _g_xs _g_ys _dash_ignored_acc _g_axraw_* _gafter_* g_* k` | `_dash_ignored_acc k g_*` | Merges every `_gafter_<key>` into `g_<key>`; then twoway's whole-graph refusals: two omit options, `maxaxes()`, `aspectratio()` with an overhang, a title with `notitling`, `axis(#)` against the axes in `_g_ys` and `_g_xs`, the sub-options of the regions and `legend()` | Passes with `_g_ys` and `_g_xs` each `1`, `_g_omraw` and `_g_axraw_1` empty, `_g_ompt` the key.  This stage is the only place `g_*` receives the options, so it cannot be skipped.  To confirm at execution: its refusals are twoway's measured words; what Stata's family commands say in the same cases is not measured. |
| `_dash_plot_axis_checks` | `n_segs _g_cvn _g_cvupl g_*` | `g_xline g_yline g_xline2 g_yline2` | With no plot, refuses an axis option; expands the reference lines; checks `table()`, the z options, `clegend()`/`plegend()` (only when `_g_cvn`/`_g_cvupl` are set), `title()` sub-options and the label forms | Passes with `n_segs` 1, `_g_cvn` 0, `_g_cvupl` 0. |
| `_dash_plot_t_options` | `_dash_ignored_acc _tx_list g_*` | `_dash_ignored_acc g_*` | Folds `tlabel()`, `ttitle()`, `tscale()` and the other t-options into the x axis's options in the units of the plots' x variable | **Not called** (A-31).  A t-option typed on a family graph then stays in `g_t*` and is written to `graph_options` under its own key.  To confirm at execution what Stata's family commands say to a t-option (the family grammar refuses what Stata refuses). |
| `_dash_plot_fn_points` | `_fn_m _fp_sc _fx_raw _ft_acc _gq_if _gq_in g_by _fn_d_* _fn_hi_* _fn_k_* _fn_lo_* _fn_n_* _fn_raw_* _fn_rp_* _fn_x_*` | (nothing) | Evaluates each function layer's points into the string scalar named by `_fp_sc`, joins the fit layers' points, empties the global `dash__ftsc`, drops `dash__uv` | **Not called** (A-31): a family graph has no function or fit layer.  `_dash_graph` makes the scalar `_fp_sc` itself and sets it to `""`, which is what this stage leaves for a graph without such layers; the route in `dash` does not set `dash__uv`. |
| `_dash_plot_validate` | `_dash_rules_graph _dash_vnorm _do_g _do_gpre _do_held _g_sch _gac_rc _pt_gbad _veq _vopt _vspec _vval gopts_raw _axb_k* _axb_o* _axb_v* g_*` | `_g_schreg g_*` | Gives the refusals held until every plot is read (`_do_held`, `_pt_gbad`, `_do_g`; when `_gac_rc` is set it parses the options again and lets `_dash_gopts_checks` refuse), validates every `g_<key>` but `by` against `_dash_rules_graph` (`_dash_validate_value`), runs the scheme check on `_g_sch`, the angle and width bounds, `legend()`'s words, the scale transformations | Passes mechanically when `_dash_graph` has called `_dash_option_rules` (which sets `_dash_rules_graph`) and hands `_do_held` empty.  To confirm at execution: what `_g_sch` must hold for a family plot (the scheme check reads twoway plots; family scheme entries are WP-53's).  Does not pass unchanged in one respect: an unknown option is refused with a second line that names twoway (N-3). |
| `_dash_plot_by_panels` | `_byq_bd_* _byq_if_* _byq_in_* _byq_pt_* _byq_vv_* _byq_wv_* _gq_if _gq_in _zo_gn g_by g_name n_segs _at_panels k` | `_at_panels k` | With `by()`: the panels as twoway answers them (`_dash_by_parts`, `_dash_by_panels`), over the graph's `if`/`in` or, for one plot with no graph qualifier, that plot's; twoway's per-type rules for fits; "nothing to graph", r(198), then a line from `_dash_zo_line` that names the plot types | Passes: the family key is in none of the per-type lists, so no fit rule applies.  To confirm at execution: `_dash_zo_line` would print the internal key (`_byq_pt_1`) in its line; and what Stata's family commands say when no `by()` panel holds a row. |
| `_dash_plot_saving_name` | `n_segs _gopts_axraw _dash_ignored_acc _seg_* g_name g_play g_replace g_saving k` | `_g_name_text g_name g_saving k` | Reads `saving()` as typed (`_dash_seg_saving`, from `_gopts_axraw`, else from `_seg_<k>`) and checks its grammar, refuses a bare `replace` and a bad `play()`, reports once the options not drawn (`_dash_report_ignored`), splits `name()` (`_dash_name_split`) | Passes. |
| `_dash_plot_gopts_json` | `_at_panels _g_xs _g_ys _gk_all _tx_list _ty_cmd plots_json g_*` | `gopts_json` | Checks `pcycle()` against the plots, writes every set `g_<key>` as a JSON string (`_dash_json_str`), adds `text()`/`ttext()` records and the `axisn` object | Passes with `_tx_list` empty. |
| `_dash_plot_graph_json` | `_gq_if _gq_in g_by gopts_json n_segs plots_json` | `graph_json` | Writes `{"plots":[...],"graph_options":{...},"if_expr":"...","in_expr":"..."}` and, under `by()`, the kept notes; the qualifier is the graph's (`_gq_if`, `_gq_in`) or, with one plot and none, the plot's own `if_expr`/`in_expr` read from `plots_json` | Passes.  `plots_json` is expanded inside compound quotes here, so every text in the family's plot object must have been escaped by `_dash_json_str` (it writes `"`, `'`, a backquote and `$` as JSON escapes). |
| `_dash_plot_route` | `0 _fp_sc _g_name_text _g_schreg graph_json` | (nothing) | With a name: `_dash_register_graph` with the name text, the JSON and the command (`0`) in three string scalars and `_fp_sc`; with none: `_dash_render_immediate` with the JSON and `_fp_sc`.  Both find the variables to export with `_dash_extract_vars` (`dash_parse.mata`), which reads the JSON keys `yvar`, `xvar`, `var`, `yvar1`, `yvar2`, `y1var`, `x1var`, `y2var`, `x2var`, and `mlabel`, `mlabvposition`, `colorvar`, `wexp` | Passes for a plot whose variables are under those keys.  A plot with other variables (an `over()` variable) is not exported: N-5. |

**E6. The hand-over** (`_dash_stg_put`, `_dash_stg_get`, `dash_parse.mata`).  A stage is called as

```
mata: _dash_stg_put("<what the stage takes>")
_dash_plot_<stage>
mata: _dash_stg_get("<what the stage gives>")
```

and itself opens with `_dash_stg_get` of the first list and closes with `_dash_stg_put` of the second.  `put` stores each named local of the running program, by value, in a table and starts a new table each time; `get` sets each named local from the table and **clears** one the table does not hold; a word with `*` is a family of locals.  The rules a caller and a stage obey (`.archplan/arch2-report.md` section 3): the two lists at the call equal the stage's own lists; a stage reads only what it takes or sets; it gives every local its caller reads afterwards; it takes any local it gives back but sets only inside a block; no temporary name is given back, every temporary variable is dropped, no `preserve`; no stage sets a local of its caller's caller.  The test that held these rules by reading the source (`test/test_stage_interfaces.py`) was removed on 03dec2026 (U-2); the comment above `_dash_stg_put` still names it.  The stages are certified in `test/test_program_coverage.cscript` (PC-37 the hand-over, PC-38 and PC-39 each stage called on its own).

**E7. The graph-option list.**  `_dash_gk_list` (`dash.ado`) sets the caller's local `_gk_all` to the 88 graph-wide keys, between the generated markers of table `graph_keys`.  `_dash_parse_graph_opts` (sclass, `dash.ado`) declares the options in the generated block `syntax.graph` and returns each in `s(<key>)`, with what it did not know in `s(_unknown)` and `s(_pending)`.  `_dash_register_graph <name_sc> <json_sc> <spec_sc> [<fp_sc>]` reads three string scalars by value, stores `dash_json_<name>` and `dash_spec_<name>`, and reads the global `dash__sch_reg`.

**E8. Limits** (`_dash_limit_table`, `_dash_limit`, `_dash_limits_json`, `_dash_count_fmt` in `dash.ado`; `_DASH_LIMITS`, `_dash_limits`, `_dash_limit_hint`, `_dash_warn_once` in `dash_render_core.py`):

```
local rows ///
    graphs=100,1000 ///
    images=100,1000 ///
```

ten rows, ending `c_local _dash_limit_rows "`rows'"`.  `_dash_limit, name(<key>)` returns `r(value) r(default) r(ceiling) r(global)`; a key in no row is `dash: internal error: _dash_limit was asked for a limit that does not exist.`, r(198).  `_dash_limits_json` writes the limits the session set.  Python's `_dash_limits(build_options)` returns `{key: effective}` for every key of `_DASH_LIMITS` (a 3-tuple per key: default, ceiling, global).

**E9. The tables and their generator** (`.archplan/arch3-report.md`; `tables/README.md`).  `tables/` holds `options.tsv` (298 rows), `suboptions.tsv` (312) and `plot_types.tsv` (44).  `scripts/gen_tables.py` reads them through `scripts/tables.py` and writes 92 blocks between comment lines `BEGIN table <id> (generated by scripts/gen_tables.py from tables/; edit the table, not this text)` and `END table <id>`, in the files of its tuple `FILES = ("dash.ado", "dash_parse.mata", "dash_render.py")` (the last stands for the loader and its parts); `--check` changes nothing and exits 1 when a file differs.  `test/test_tables_generated.py` runs the same comparison over `gen.FILES`, and `test/test_tables_agree.py` holds the lists to the tables.  `dash_magic.py` is not one of the generator's files today: its word sets (`_TWOWAY_WORDS`, `_GRAPH_WORDS`, `_GRAPH_TWOWAY_WORDS`, `_SHORTCUT_WORDS` and the others, each under a comment naming `test/fixtures/wp51_command_words_truth.json`; `_ALL_GRAPH_PREFIXES`; `_DASH_SUBCOMMANDS`) are written by hand at the top of the module.  Of the six tests section 5 of the report says fail after a new option row, `test/test_abbreviations.py` still exists; `test_help_conformance.py` and the count pins were removed on 03dec2026.  None of the six concerns a first word.

**E10. What [S] measured** (A.9, auto data): with nothing after the word, every family says `graph specification required`, r(198); `[iw=]` is `iweights not allowed`, r(101); an unknown option is `option junk not allowed`, r(198).  Stata's own shortenings of `graph` measured for WP-51: `gr` and `graph` only (`_GRAPH_WORDS` in `dash_magic.py`; `gra twoway ...` is r(199), `test/fixtures/dash_magic_rewrite.tsv` row `refused-2`).  The shortest spellings of `bar`, `hbar` and `dot` after `graph` were not measured by the research ([C] 10): trial T-3 gives them.

**E11. Existing tests that hold today's behaviour.**

*Must pass unchanged (never edited by this section):*

| Test | What it holds |
|---|---|
| `test/test_parser.cscript` TW-01 | `dash <w> <tail>` is r(198) with `<w> is not a twoway plot type`, as `twoway <w> <tail>` is, for twoway, tw, two, twow, twowa, graph, gr, gra, grap and capitalised forms.  No tail begins `bar` or `dot`, so it holds before and after any row is active. |
| `test/test_parser.cscript` TW-02 | bare `dash` draws the empty graph. |
| `test/test_wp30_truth.cscript` CF-01, CF-02, CF-03 | calls `mata: _dash_prefix_word()` directly with its own local `0` and reads `_pf_word`; the function's contract (reads `0`, sets `_pf_word`) is kept. |
| `test/test_bare_dash.py` | the empty graph's models. |
| `test/fixtures/dash_magic_rewrite.tsv` rows `refused-1..10`, `untouched-2` (`graph bar mpg, over(foreign)` left to Stata), run by `test/test_dash_magic_rewrite.py` | the notebook rewriter; 52-08 rewrites `untouched-2`, not this section. |
| `test/fixtures/twoway_command_form_truth.json`, `bare_prefix_truth.json`, `refusal_line_truth.json`, `command_grammar_truth.json` and their tests (`test_command_grammar.py`, `test_plot_type_abbreviations.py`, `test_abbreviations.cscript`) | twoway's refusal lines. |
| `test/test_resource_limits.py`, `test/test_resource_limits.cscript`, `test/test_embedded_cells.py` | the refusing limits (D-52-04.f). |
| `test/test_every_plot_type_draws.py`, `test/test_mode_parity.py` | the types read from the `Supported:` literal (D-52-04.h). |

*Rewritten by this section:* the cases of `test/test_tables_generated.py` and `test/test_tables_agree.py` that name the generator's files or the three tables, only if they fail once `dash_magic.py` and `first_words.tsv` join (to confirm at execution which; add none).

*Stay refused for good (M2, A-4), each with a case in this section:* every `dash graph <word>` where the word is not a spelling of `bar` or `dot` (`graph box`, `graph hbar`, `graph pie`, `graph matrix`, `graph twoway`, `graph export`, `graph` alone, `graph, title(T)`); every `dash twoway ...`, `tw`, `two`, `twow`, `twowa`; `gra` and `grap` before anything (unless a ruling after T-3 says otherwise, A-4); any capitalised spelling.

## User stories

- **US-52-04.1**  As a Stata user with existing code, I want `dash bar` and `dash dot` to keep drawing twoway's bar and dot, so that the commands I already have do not change meaning.
- **US-52-04.2**  As a Stata user with existing code, I want to put `dash` in front of `graph bar ...` or `gr bar ...` unchanged, so that I retype nothing (usable once 52-06 lands).
- **US-52-04.3**  As a dashboard builder, I want a new graph type to take `name()`, `saving()`, `nodraw`, `by()`, titles and the scheme exactly as a twoway graph does, so that I can put it in `layout()`, `tabs()`, `link()` and `filter()` without learning anything new.
- **US-52-04.4**  As a notebook user, I want a new graph type to show inline as a twoway graph does.
- **US-52-04.5**  As a Stata user with existing code, I want a mistake refused in Stata's own words and code, and Stata's r() results left behind, so that my scripts' `capture` and `return list` logic still works.
- **US-52-04.6**  As a reader of dashboards, I want a very large graph to open anyway, and the author to have been told it may be slow, so that I am not left with nothing.

## Business requirements

- **BR-52-04.1**  Every command that works at the base gives the same return code, messages, registered graph and r() at this section's close.
- **BR-52-04.2**  `graph` and `gr` are accepted only directly before a spelling of `bar` or `dot` that Stata accepts and whose row is active; every other use of `graph`, `gr`, `gra`, `grap`, `twoway` and its shortenings after `dash` is refused in the words and code used today.
- **BR-52-04.3**  A graph type whose drawing code is not yet in the package cannot be reached by a user.
- **BR-52-04.4**  A family graph stores the same value as a twoway graph for every standard graph-wide option both are given.  (Which of twoway's options Stata's family command refuses is the family grammar's, 52-06 and 52-07.)
- **BR-52-04.5**  A family graph with `name()` registers and draws nothing; with `saving()` writes the page; with `nodraw` opens nothing; in a notebook shows inline; each as a twoway graph does.
- **BR-52-04.6**  A family command joined to another plot with `||` is refused in Stata's words for that family, and registers nothing.
- **BR-52-04.7**  After a family command, r() holds the family's results and `r(filename)` when a file was written (PD-52.16); after a refused one, nothing.
- **BR-52-04.8**  Above a soft cap, one note is printed in the stated words and the graph is drawn; at or below it, nothing is printed.  A soft cap can be moved by its global as a limit can.
- **BR-52-04.9**  No existing limit, its default, its ceiling or its r(134) changes.

## Technical requirements

**EN-1 (`tables/first_words.tsv`, `scripts/tables.py`, `scripts/gen_tables.py`; generated text in `dash_parse.mata` and `dash_magic.py`).**

- **TR-52-04.20**  `tables/first_words.tsv`, tab-separated, one header line, one row per first word, in this column order (A-30):

  | Column | Meaning |
  |---|---|
  | `word` | the first word in full, lower case |
  | `word2` | the second word in full, or empty (A-1: `graph bar`; later `sts graph`, `estat <sub>`) |
  | `min` | the minimum cell of `word` (D-52-04.b: one entry is the shortest spelling, several entries are the closed list of spellings) |
  | `min2` | the same for `word2`; empty when `word2` is |
  | `key` | the internal key (PD-52.1) |
  | `program` | the entry program |
  | `chooser` | empty, or the name of a rule that picks the key from the model in memory (A-1; no WP-52 row has one, and no code reads the column before WP-55) |
  | `active` | `1` when the row is routed, else `0` |
  | `bokeh_min` | the lowest Bokeh the type needs (M17, A-28), or empty |

  The rows at this section's close, in this order:

  | word | word2 | min | min2 | key | program | chooser | active | bokeh_min |
  |---|---|---|---|---|---|---|---|---|
  | `hbar` | | T-3 | | `ghbar` | `_dash_graph` | | `0` | |
  | `graph` | `bar` | T-3 (`gr graph` if it confirms WP-51) | T-3 | `gbar` | `_dash_graph` | | `0` | |
  | `graph` | `dot` | the same as the row above | T-3 | `gdot` | `_dash_graph` | | `0` | |

  A cell marked T-3 is the shortest spelling Stata accepts, read from the fixture 52-01 wrote for trial T-3 (the full word when T-3 found no shortening); no value is typed from memory.
- **TR-52-04.21**  `scripts/tables.py` gains a reader of the table (`first_words(rows)`: the rows as tuples in file order, with each word's spellings expanded by D-52-04.b).  `scripts/gen_tables.py`:
  1. gains `dash_magic.py` in `FILES` and `COMMENT` (`#`);
  2. writes block `first_words` in `dash_parse.mata`: the body of `_dash_first_words()` (TR-52-04.1), one row a line, through its `mata_rows`;
  3. writes block `first_words` in `dash_magic.py`: the constant `_FIRST_WORDS`, a tuple with one entry per row, `(spellings of word, spellings of word2, key, active)`, the spellings as tuples of every accepted spelling in full, shortest first, `active` as `True` or `False`;
  4. stops with an error naming the row, and writes nothing, when: two rows have the same `key` or the same `word` and `word2`; a `key` does not match `^(g[a-z]+|c_[a-z_]+|[a-z]+)$` (PD-52.1); `program` does not match `^_dash_[a-z_]+$`; `active` is not `0` or `1`; a one-entry minimum is not a prefix of its word; or any accepted spelling of a one-word row is taken by `tables/plot_types.tsv`'s abbreviation rule (a prefix of a type from its `abbrev` on, or one of its `aliases`) or is one of `kpi image build clear serve notebook`.  This check is the standing guard that no first word shadows a twoway type or a subcommand.
- **TR-52-04.1**  `string matrix _dash_first_words()` in `dash_parse.mata`, placed directly after `_dash_prefix_word`: its body is `return(` the generated rows `)` between the markers of block `first_words`, nine string columns in the table's order, one row per table row.  The comment above it names `tables/first_words.tsv` and the T-3 fixture.  Nothing between the markers is edited by hand (A-34).
- **TR-52-04.2**  withdrawn (A-30): `_dash_graph_words()` is the `min` cell of the `graph` rows.
- **TR-52-04.3**  withdrawn (A-30): `_dash_first_word_keys()` and the global `dash__fw_trial` are the `active` column (D-52-04.a).
- **TR-52-04.22**  `tables/README.md` gains a section `first_words.tsv` with the column table of TR-52-04.20, the rule of D-52-04.b, and "To add a graph type of its own: add a row with `active` 0, run the generator, write the entry program's family code, then set `active` to 1 in the commit that lands the drawing code."  No test reads the README (U-2).

**EN-2 (`dash_parse.mata`, `dash.ado`).**

- **TR-52-04.4**  `string rowvector _dash_first_word_in(string scalar typed, string matrix rows)` returns `(key, program, rest)` or `("", "", "")`.  Rule: read the first word `w1` of `typed` with the anchored pattern `^[a-z][a-z0-9_]*` (lower case only).  Walk `rows` in order and take the first row that matches; a row whose `active` cell is not `"1"` never matches.  A word matches a minimum cell (D-52-04.b) when the cell has one entry and the word is a prefix of the full word at least as long as that entry, or the cell has several entries and the word equals one of them.  For a one-word row: `w1` matches.  For a two-word row: `w1` matches `word`/`min`, and after one or more blanks or tabs a second word `w2` (same pattern) matches `word2`/`min2`.  In both, the character after the last matched word is the end of the text, a blank, a tab, a comma, `(` or `[` (to confirm against T-3 which of these Stata takes directly after `bar`).  `rest` is the text after the matched word or words, as typed, from that character on.  Linear in the length of `typed`; the text is cut with `substr` and `strpos`, and is never used as a pattern or put into a macro.
- **TR-52-04.5**  `void _dash_first_word(string scalar typed)` sets the caller's locals `_fw_key`, `_fw_prog`, `_fw_rest` from `_dash_first_word_in(typed, _dash_first_words())`, and `_fw_words` to the matched row's `word` and `word2` in full, joined by one blank (for the stored command, TR-52-04.10 step 9).
- **TR-52-04.6**  `_dash_prefix_word()` gains one statement before its `st_local` (A-4): `if (_dash_first_word_in(st_local("0"), _dash_first_words())[1] != "") w = ""`.  Nothing else in it changes; its list of nine words stays until a ruling after T-3 corrects it (A-4).
- **TR-52-04.7**  `void _dash_first_words_say()` prints, through `_dash_say("err", "Also: ", <words>, "")`, the words of the active rows of `_dash_first_words()` (`word`, or `word word2`), in row order, joined with `", "`; nothing when no row is active (D-52-04.h).  It is called on the line after the `Supported:` display statement in `_dash_seg_plottype`, before its `exit(198)`, as `mata: _dash_first_words_say()`.
- **TR-52-04.8**  Program `dash` in `dash.ado`, after the `notebook` route's closing brace and before the comment block that opens the plot route:

  ```
  // WP-52 EN-2: a first word that is a graph type of its own
  // (tables/first_words.tsv; dash_parse.mata _dash_first_words), before
  // the plot route.  The key and the program come from the table, never
  // from the user's text; the rest goes on by value.
  mata: _dash_first_word(st_local("0"))
  if "`_fw_key'" != "" {
      _dash_nbdisplay_check
      mata: st_global("dash__fw_words", st_local("_fw_words"))
      capture noisily `_fw_prog' `_fw_key' `macval(_fw_rest)'
      local _pn_rc = _rc
      capture macro drop dash__fw_words
      mata: _dash_pn_flush(1)
      if `_pn_rc' exit `_pn_rc'
      return add
      _dash_py_tidy
      _dash_result
      return add
      exit
  }
  ```

  The block does not set `dash__uv` (E2, E5: only a function layer reads it and only `_dash_plot_fn_points` drops it).  `_dash_first_words`, `_dash_first_word_in`, `_dash_first_word` and `_dash_first_words_say` join `_dash_require_mata`'s `_needed` list (A-34), on the line that holds `_dash_prefix_word`.  To confirm at execution with case Q5204-14: that the first `return add` still sees `_dash_graph`'s r() after the two lines between; if not, move it directly after the `capture noisily` line, guarded by `if `_pn_rc' == 0`.
- **TR-52-04.23**  Holding the caller's r() and e() (A-14).  No WP-52 word reads the caller's results, so nothing is held here.  What this section fixes for the packages that need it (marginsplot, WP-55): the route block above is the one place a routed command is entered, and `_dash_graph` returns results only through its last two statements (TR-52-04.10 step 11).  To confirm at WP-54's W0, not here: A-14 asks for the hold "before any guard or Mata call", which is before the first word is known in Mata; whether `dash` then holds for every command or reads the word first.

**EN-3, the entry program (`_dash_graph.ado`, `dash_graph.mata`).**

- **TR-52-04.9**  The family program's contract, binding on 52-06 and 52-07 (A-8's four scalars): `_dash_graph_k_<key> <text_sc> <opts_sc> <plot_sc> <vars_sc>`, rclass, `version 19`.  The four arguments are names of Stata string scalars, read and written by value with `st_strscalar` (as `_dash_register_graph` reads its arguments).
  - In: `<text_sc>` holds the command's text before its top-level comma with `if` and `in` removed, and, when a weight was typed, a blank and `[<type><=exp>]` at its end; `<opts_sc>` holds the text after the top-level comma, as typed.
  - Out: `<opts_sc>` holds that text with the family's own options taken out: what is left is handed to `_dash_plot_after_opts` as the graph-wide options (A-31: the family grammar is parsed first).  `<plot_sc>` holds one plot's JSON object, `{"type":"<key>", ...}`, every text in it escaped by `_dash_json_str` (E5, `_dash_plot_graph_json`).  `<vars_sc>` holds the variables the plot needs, blank-separated.
  - The program refuses in Stata's words and codes, returns the Stata command's r() results with `return` (PD-52.16), and writes nothing else.  It does not see `if` or `in`: they are the graph's qualifier, which the renderer applies.
  - To confirm at execution (52-06): that the option text a family program leaves is still as typed, since `_dash_seg_saving` and `_dash_opt_typed` read it as typed.
- **TR-52-04.10**  `_dash_graph`, rclass, `version 19`, called as `_dash_graph <key> <rest as typed>`.  Steps, in this order:
  1. `_dash_require_graph_mata` (52-03).
  2. Split `<key>` off with `gettoken`; the rest stays in `0` and is read by value from then on.  A key not in the `key` column of `_dash_first_words()` (any row, active or not): `dash: internal error: _dash_graph was asked for a type that does not exist.`, exit 198.
  3. `capture program list _dash_graph_k_<key>`; when it is not defined: `dash: internal error: <key> has no drawing code yet.`, exit 198 (to confirm at execution that `capture program list` of an undefined program is r(111) and prints nothing).
  4. `mata: _dash_check_utf8(strtrim(st_local("0")))`, the first check `_dash_plot_split` makes.
  5. Overlay refusal (D-52-04.e): `mata: _dash_graph_overlay(st_local("0"), "<key>")` sets locals `_go_msg` and `_go_rc`; when `_go_rc` is not empty the message is printed through `_dash_say("err", ...)` and the program exits with that code.
  6. The resets `_dash_plot` makes at its head (E5), by the ruling on N-2; then what `_dash_plot_split` would give: the position of the top-level comma with `_dash_comma_pos` (by value); the text before it copied to `0` and read with `syntax [anything] [if] [in] [aweight fweight pweight]` (so an `iweight` gives Stata's own `iweights not allowed`, r(101)); `_gq_if` and `_gq_in` from `_dash_graph_qualifier `macval(if)' `macval(in)''`; `n_segs` 1; `_seg_1` the text before the comma; `_ty_cmd` the option text, a blank and `_seg_1`; `_at_panels` 1; `_g_cvn` 0; `_g_cvupl` 0; `_g_xs` and `_g_ys` each `1`; `_tx_list` empty; `mata: _dash_axreq_clear()` and `mata: _dash_axisn_clear()`.  Then `_dash_gk_list` and `local g_<key> ""` for each key of `_gk_all`, as `_dash_plot` does.
  7. The family program (TR-52-04.9), called under `capture noisily`; a non-zero code is passed on.  Directly after it, its r() is put aside with `_return hold` under a temporary name, because the stages run r-class commands.  Then: `plots_json` is the plot; `gopts_raw` is what the family left in `<opts_sc>`; `_g_omraw` empty; `_g_ompt` the key; `_g_axraw_1` empty; `_byq_pt_1` the key; `_byq_if_1` and `_byq_in_1` empty; `_byq_bd_1` 0; `_byq_vv_1` the variables of `<vars_sc>`; `_byq_wv_1` empty; `_do_held` empty; `_g_sch` by what task 06 finds (E5); `tempname _fp_sc` and the scalar it names set to `""`.
  8. The stages, each called by E6's form with the stage's own two lists copied word for word from its header comment, inside one `capture noisily { }` block: `_dash_plot_after_opts`; `_dash_plot_graph_checks`; `_dash_plot_axis_checks`; by()'s own value check (`_dash_option_rules`, then the `by` rule through `_dash_validate_value`), by the ruling on N-2; `_dash_plot_validate`; `_dash_plot_by_panels`; `_dash_plot_saving_name`; `_dash_plot_gopts_json`; `_dash_plot_graph_json`.
  9. Still inside the block: `0` is set to the stored command, the row's words from the global `dash__fw_words` (the key when the global is empty, as in a direct call), a blank and the rest as typed; then `_dash_plot_route`.
  10. After the block, on every path: the global `dash__g_by` (set by `_dash_plot_after_opts`) is dropped.  When the block's code is not zero the held results are dropped (`capture _return drop`) and the program exits with that code.
  11. `_return restore` of the held results, then `return add`, as the last statements that touch r().  To confirm at execution with Q5204-14 that this leaves the family's r() in `_dash_graph`'s.

  `_dash_graph` uses none of the local names a stage gives (`k`, `gk`, `g_*`, `_gafter_*`, `_seg_*` and the others of E5) for a purpose of its own: `_dash_stg_get` clears and sets them.  It obeys E6's rules as `_dash_plot` does.  It writes no JSON for graph options and no check of a graph option itself.
- **TR-52-04.11**  `dash_graph.mata` gains `void _dash_graph_overlay(string scalar text, string scalar key)` (scans `text` once, tracking quotes with the library's quote stepper and parenthesis depth, for `||` at depth 0) and `string rowvector _dash_family_overlay(string scalar key)` returning `(message, rc)` per key from 52-01's measurement (to confirm at execution: the fixture and key names 52-01 wrote for PD-52.17; if 52-01 did not measure them, measure in this section's extract script).  Both join `_dash_require_graph_mata`'s `_needed` (A-34).
- **TR-52-04.12**  withdrawn (A-31): there is no route A, no global `dash__gf_key` and no bypass in `_dash_plot` or `_dash_process_segment`.
- **TR-52-04.13**  `test/test_graph_family.cscript` is created with the header and helpers of `test/templates/wp_truth_template.cscript` adapted (tally helpers `_gf_expect`, `_gf_done`; its blocks selected with env `GF_ONLY`), registered with `/opt/homebrew/bin/python3.14 scripts/cert_shards.py add test_graph_family.cscript`, and given its `// secs` line and run block in `test/run_all_cscripts.do` in the form the `test_wp51_truth.cscript` rows use.  It stays in the default certification tier (it is not in `_cert_release`).
- **TR-52-04.14**  withdrawn (A-26): `test/test_no_orphans.py` was removed on 03dec2026.

**EN-3, soft caps (`dash.ado`, `dash_render_core.py`; A-12).**

- **TR-52-04.15**  `_dash_limit_table` gains, after `c_local _dash_limit_rows`:

  ```
  // WP-52 EN-3 (M12): soft caps -- key:cap:ceiling.  Above the cap dash
  // notes and draws; nothing is refused.  Written with colons so that no
  // reader of the rows above takes them for refusing limits.
  local warn bar_shapes:5000:1000000
  c_local _dash_warn_rows "`warn'"
  ```

- **TR-52-04.16**  `_dash_limit, name(<key>)` looks in the refusing rows first, then in the warn rows (parsed with `strpos` and `substr`); it also returns `r(kind)` (`refuse` or `warn`).  The global's validation is the same for both kinds.  `_dash_limits_json` writes a set warn key as it writes a set limit.
- **TR-52-04.17**  `program define _dash_soft_cap`, `version 19`, `syntax , NAME(string) N(integer)`: when `n` exceeds `_dash_limit`'s value for a warn key it prints, through `_dash_note`, `dash: <n> <things> may be slow in the browser (over <cap>)` with both numbers written by `_dash_count_fmt`; `<things>` is `shapes` for `bar_shapes`.  It never exits non-zero for a count.  A key that is not a warn key: `dash: internal error: _dash_soft_cap was asked for a cap that does not exist.`, exit 198.
- **TR-52-04.18**  `dash_render_core.py`, beside `_DASH_LIMITS`: `_DASH_WARN_LIMITS = {"bar_shapes": (5000, 1000000, "dash_max_bar_shapes", "shapes")}`.  `_dash_limits(build_options, kind="refuse")`: unchanged for `"refuse"`; `kind="warn"` returns `{key: effective cap}` over `_DASH_WARN_LIMITS` with the same re-check of each value.  `_dash_soft_cap(key, n, build_options=None)`, placed after `_dash_limit_hint`, returns `True` and calls `_dash_warn_once(("softcap", key), text)` with the text of TR-52-04.17 (numbers as `f"{n:,}"`) when `n` exceeds the cap, else `False`.  A later renderer part (`dash_render_graph.py`) calls it by name: the parts share one namespace (A-28).
- **TR-52-04.19**  `test/function_test_map.py` gains the entry for `_dash_soft_cap` (A-26, A-34).  The help's `limits` section is 52-08's.

## Boundaries

- No family grammar, family option table, mapper row, shape rule or scheme entry (52-05 to 52-07).
- No row is made active.  The rewriter in `dash_magic.py` (its use of `_FIRST_WORDS`), `dash.sthlp`, the gallery, the guide and `dash.pkg`'s text are 52-08's; this section writes only the generated constant.
- `tables/plot_types.tsv` keeps its 44 rows, and `_dash_expand_plottype_str`'s table and the `Supported:` literal are not edited (A-29, D-52-04.h).
- `_DASH_LIMITS`, the refusing rows and every r(134) path are not edited.
- No stage `_dash_plot_*`, and nothing in `_dash_plot` or `_dash_process_segment`, is edited without a ruling (D-52-04.c, N-2, N-3).
- Nothing between generated markers is edited by hand (A-34).
- No JavaScript.  No change to `dash_render_graph.py`.
- Nothing for the served application (A-25): see the list at the end of this file.
- No capitalised spelling is tested, documented or accepted (BRIEF, Banned).  Nothing in PRD section 7: no `dash graph` beyond bar and dot, no `dash twoway`, no overlays.

## Stata truth

- **Words and overlay lines.**  Read from the fixtures 52-01 wrote for T-3 and PD-52.17 (to confirm at execution: the file is named `test/fixtures/wp52_command_words_truth.json` in index A-3 and `graph_family_words_truth.json` in 52-01).  If either measurement is missing, add the probes to `scripts/extract_graph_family_truth.do` (52-01's script) under keys `words.*` and `overlay.*` and re-run it; do not hand-write measured values.
- **Refusal lines for the family cases** (`iweights not allowed`, `option junk not allowed`): the lines and codes of E10, read from 52-01's fixture where it holds them.
- **No replay fixture** (A-33): the output record is the proof for existing commands.
- **Run.**  One cscript through `scripts/stata_slot.sh <scratch> <scratch>/run_gf.do` (a two-line driver: `cd` to `test`, `do test_graph_family.cscript`), with `global dash_nobrowser 1` set by the script.

## TDD test stubs

All cases are certification cases in `test/test_graph_family.cscript`: they run commands and hold the return code, the message and what was registered or returned.  No test reads the table's text, the generated text or any source file (U-2, A-26).

**The stand-in table (D-52-04.a).**  A helper at the top of the script, used by every case that needs an active row:

```
capture program drop _gf_table_on
program define _gf_table_on
    version 19
    // the shipped rows, every one active, plus a throwaway family
    mata: _gf_rows = _dash_first_words()
    mata: _gf_rows[., 8] = J(rows(_gf_rows), 1, "1")
    mata: _gf_rows = _gf_rows \ ("zzfam", "", "zzfam", "", "gzz", "_dash_graph", "", "1", "")
    mata: mata drop _dash_first_words()
    mata: string matrix _dash_first_words() { external string matrix _gf_rows; return(_gf_rows) }
end
capture program drop _gf_table_off
program define _gf_table_off
    version 19
    capture mata: mata drop _dash_first_words()
    capture mata: mata drop _gf_rows
    _dash_require_mata
end
```

`_dash_require_mata` finds the function missing, drops every `_dash_*()` function and runs the library file again (program `_dash_require_mata`, `dash.ado`); 52-03's guard reloads `dash_graph.mata` at the next family call.  Every block that calls `_gf_table_on` calls `_gf_table_off` at its end and then asserts the shipped state (`dash hbar mpg` is r(198)).

**Regression cases that fail at the base (EN-1 and EN-2).**  Block `S04 EN-2: first words`.

- `Q5204-1`  `_dash_first_word_in()` over a table of commands, with the rows of `_gf_table_on`.  Routed (key, rest): `hbar mpg` (ghbar, ` mpg`); `graph bar mpg, over(foreign)` (gbar); `gr bar (mean) mpg` (gbar, ` (mean) mpg`); `graph  dot mpg` (gdot); `graph bar` (gbar, empty rest); `graph bar, title(T)` (gbar); `zzfam mpg` (gzz).  Not routed: `bar mpg weight`; `dot mpg weight`; `graph box mpg`; `graph hbar mpg`; `graph pie mpg`; `graph matrix mpg weight`; `graph twoway bar mpg weight`; `graph`; `graph, title(T)`; `gra bar mpg`; `grap bar mpg`; `twoway bar mpg weight`; `tw bar mpg weight`; `graph barx mpg`; `hbarx mpg`; `scatter mpg weight`; the empty command; plus one line per spelling T-3 measured as refused.
- `Q5204-2`  The same commands with the shipped function (no row active): nothing is routed.
- `Q5204-3`  `_dash_prefix_word()` with `local 0` set to each line: under `_gf_table_on`, `_pf_word` is empty for the routed `graph`/`gr` lines and is the first word for every other line beginning `graph`, `gr`, `gra`, `grap`, `twoway`, `tw`; with the shipped function it is as at the base for every line.
- `Q5204-4`  A command holding `"'`, a `$` and a backquote after the word (`hbar mpg, title("'90s \$x")`) is routed with its rest byte for byte (lengths and text compared in Mata).
- `Q5204-5`  End to end, the shipped state: `dash graph bar mpg`, `dash gr dot mpg` and `dash hbar mpg` each give the return code and first line that `twoway graph bar mpg`, `twoway gr dot mpg` and `twoway hbar mpg` give in the same case (r(198), `<word> is not a twoway plot type`); `dash hbar mpg` prints the `Supported:` lines and no `Also:` line; the registry is unchanged.
- `Q5204-6`  End to end, under `_gf_table_on`: `dash hbar mpg`, `dash graph bar mpg` and `dash gr dot mpg` reach the entry program (r(198), a line that begins `dash: internal error:`, not twoway's line; the registry is unchanged); `dash graph box mpg` is still r(198) `graph is not a twoway plot type`; `dash bar mpg weight, name(q52046)` registers a graph whose JSON has `"type":"bar"`; `dash zzz mpg` prints the `Supported:` lines and then `Also: hbar, graph bar, graph dot, zzfam`.  After `_gf_table_off`, `dash hbar mpg` is refused as in Q5204-5.

**Regression cases that fail at the base (EN-3, the entry program).**  Block `S04 EN-3: the entry program`, run under `_gf_table_on`, with a throwaway family program for the throwaway key:

```
capture program drop _dash_graph_k_gzz
program define _dash_graph_k_gzz, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc
    mata: st_strscalar(st_local("plot_sc"), `"{"type":"gzz","yvar":"mpg"}"')
    mata: st_strscalar(st_local("vars_sc"), "mpg")
    return scalar N = 74
end
```

(It leaves `<opts_sc>` as it came, so every option goes to the stages.  To confirm at execution, from task 06: the plot object's required keys; the stand-in writes the smallest valid one.)

- `Q5204-7`  `dash zzfam mpg, name(q52047)`: rc 0; the registry holds `q52047`; `$dash_json_q52047` has one plot with `"type":"gzz"`; `$dash_spec_q52047` is `zzfam mpg, name(q52047)`; `dash: graph 'q52047' registered.` is printed.
- `Q5204-8`  Graph-wide parity: for each option text of `title("T")`, `subtitle("S")`, `note("N")`, `caption("C")`, `xsize(6) ysize(4)`, `scheme(s2color)`, `legend(off)`, `title("'90s")`: register `dash scatter mpg weight, <opt> name(a, replace)` and `dash zzfam mpg, <opt> name(b, replace)`; the text between `"graph_options":` and `,"if_expr"` of the two stored JSONs is equal (compared in Mata, by value).
- `Q5204-9`  `name()` rules as twoway: `name(b)` twice is refused the second time with the registrar's line and code (read from the `dash scatter` run in the same case); `name(b, replace)` succeeds; a bad name is refused with the same line as for `dash scatter`.
- `Q5204-10`  `if`, `in`, weights: `dash zzfam mpg if foreign in 1/50 [aw=weight], name(c, replace)` stores the same `if_expr` and `in_expr` as `dash scatter mpg weight if foreign in 1/50, name(d, replace)`; `[iw=weight]` is r(101) `iweights not allowed` (E10).
- `Q5204-11`  `by()`: `dash zzfam mpg, by(foreign) name(e, replace)` stores the same `by` entry in `graph_options` as `dash scatter mpg weight, by(foreign) name(f, replace)`; `by(nosuch)` gives the same line and code as for `dash scatter`.
- `Q5204-12`  Overlays (A-15, PD-52.17), on a measured key: with a throwaway `_dash_graph_k_ghbar` defined for the case, `dash hbar mpg || scatter mpg weight` and the same with `name()` are refused with `_dash_family_overlay("ghbar")`'s line and code; the registry is unchanged; a `||` inside `title("a || b")` is not refused.  The throwaway program is dropped at the case's end.
- `Q5204-13`  `saving()`, `nodraw`: `dash zzfam mpg, saving(<tmp>/q520413.html)` behaves as `dash scatter mpg weight, saving(...)` up to the renderer: to confirm at execution whether a `gzz` layer with no mapper lets the page be written (the layer draws nothing, with the "no glyph mapper" warning of `dash_render_renderer.py`); if it does, the file exists and `r(filename)` is its absolute path; if not, this case asserts the refusal line and 52-06 owns the positive case.
- `Q5204-14`  Results (PD-52.16): `dash zzfam mpg, name(g, replace)` leaves `r(N) == 74`; a refused command (`dash zzfam mpg || scatter mpg weight`) leaves r() empty.
- `Q5204-15`  With `_dash_graph_k_gzz` dropped: `dash zzfam mpg, name(h)` is r(198) with `dash: internal error: gzz has no drawing code yet.` and registers nothing; a direct `_dash_graph nosuch mpg` gives the "type that does not exist" line.
- `Q5204-16`  An option no parser knows: `dash zzfam mpg, junk name(i)` is r(198), its first line `option junk not allowed` (E10), and registers nothing.  The second line is asserted as the ruling on N-3 fixes it.

**Regression tests that fail at the base (EN-3, soft caps).**

`test/test_resource_limits.py`, class `TestSoftCaps` (the file that holds the Python limits' tests; the refusing limits' own tests there are not repeated):

- Test: `TestSoftCaps::test_warn_caps_default_and_set` -- `dr._dash_limits({}, kind="warn")` is `{"bar_shapes": 5000}`; a set value is returned; a bad value warns and falls back.
- Test: `TestSoftCaps::test_over_the_cap_notes_once_and_under_it_says_nothing` -- `dr._dash_soft_cap("bar_shapes", 5000)` is `False` and warns nothing; `5001` is `True` with the exact text `dash: 5,001 shapes may be slow in the browser (over 5,000)`; one warning for two calls.

Block `S04 EN-3: soft caps` in `test/test_graph_family.cscript`:

- `Q5204-17`  `_dash_limit, name(bar_shapes)`: `r(value) == 5000`, `r(ceiling) == 1000000`, `r(kind) == "warn"`; `_dash_limit, name(graphs)`: `r(kind) == "refuse"`, value 100.
- `Q5204-18`  `_dash_soft_cap, name(bar_shapes) n(5000)` prints nothing; `n(5001)` prints `dash: 5,001 shapes may be slow in the browser (over 5,000)` and is rc 0; with `global dash_max_bar_shapes 10` and `n(11)` the note says `(over 10)`; a bad global is refused with `_dash_limit`'s existing line, r(198).
- `Q5204-19`  `_dash_limits_json` with `dash_max_bar_shapes` set returns `{"bar_shapes":10}`; with nothing set, `{}`.

**Tests to rewrite.**  Only those of E11's "Rewritten by this section" row, if any fails.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| The matcher over commands, quotes kept, the prefix word's contract | cscript `test_graph_family.cscript` Q5204-1..4 | T-3 fixture (52-01) | cert |
| Shipped state: everything refused as twoway refuses it; rows switched on: the route is taken | cscript Q5204-5, 6 | none | cert |
| Entry program: register, graph-wide parity, name, if/in/weights, by, overlays, saving, results, not-yet state, unknown option | cscript Q5204-7..16 | overlay lines (52-01) | cert |
| Soft caps in Python | pytest `test/test_resource_limits.py::TestSoftCaps` | none | make test |
| Soft caps in Stata | cscript Q5204-17..19 | none | cert |
| Today's commands unchanged (A-33) | `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` | `scripts/arch/baseline/` | every code task |
| Generated text is what the table gives | `/opt/homebrew/bin/python3.14 scripts/gen_tables.py --check`; the existing `test/test_tables_generated.py` | `tables/` | make test |
| Existing tests of E11 | their own files, unchanged | existing | make test; cert |

Notebook: not tested here.  The notebook decision is made inside `_dash_render_immediate`, which `_dash_plot_route` calls for a family graph as for a twoway one; the notebook test for `graph bar` is 52-08's.  No Chrome test: no page JavaScript changes.

**Acceptance criteria.**

- **AC-52-04.1**  Q5204-5 passes: in the shipped state `dash graph bar`, `dash gr dot` and `dash hbar` are refused exactly as `twoway` refuses the same words.
- **AC-52-04.2**  `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` reports no difference at each of the four commits, with no baseline change.
- **AC-52-04.3**  Every test in E11's "must pass unchanged" table passes with no edit to its file.
- **AC-52-04.4**  Q5204-6 to Q5204-16 pass: the entry program is reached only under the stand-in table and gives the stated lines and codes.
- **AC-52-04.5**  Q5204-8, 10 and 11: a family graph stores the same `graph_options`, `if_expr`, `in_expr` and `by` entry as a twoway graph given the same text.
- **AC-52-04.6**  `git diff <base> -- dash.ado` shows: the route block, four names in `_needed`, the `_dash_first_words_say` line, the warn rows, `_dash_limit`'s and `_dash_limits_json`'s edits, `_dash_soft_cap`, and, only as the rulings on N-2 and N-3 allow, the moved resets or a changed hint.  No other line of a stage, of `_dash_plot` or of `_dash_process_segment` differs.
- **AC-52-04.7**  `/opt/homebrew/bin/python3.14 scripts/gen_tables.py --check` exits 0; `test/test_tables_generated.py`, `test/test_tables_agree.py` and `test/test_function_test_map.py` are green.
- **AC-52-04.8**  Task 06's record holds one line per stage of E5 and the result of the run that loads dash from the ado-path (N-6).

## Tasks

**Commit boundary.**  Tasks 01-03 are EN-1's commit (made by 03; 01 writes EN-2's failing cases first and commits nothing).  Tasks 04-05 are EN-2's (made by 05).  Task 06 commits nothing.  Tasks 07-10 are EN-3's entry-program commit (made by 10).  Tasks 11-13 are EN-3's soft-cap commit (made by 13).  Task 14 is the hand-back.

<task type="auto" id="52-04-01">
  <name>Write the failing first-word cases</name>
  <files>test/test_graph_family.cscript</files>
  <action><![CDATA[Record the base sha (git rev-parse HEAD) in <scratch>/52-04-base.txt. Read .ultraplan/research/trial-run-52.md answer T-3 and note the measured spellings of graph and the minimums of bar, hbar and dot, and which characters may follow the word. Create test/test_graph_family.cscript from test/templates/wp_truth_template.cscript: a header comment stating it holds routing, refusal, message and return-code cases for the graph families (index R1); `qui run "../dash.ado"` as the template has it; global dash_nobrowser 1; tally helpers _gf_expect and _gf_done; the helpers _gf_table_on and _gf_table_off exactly as under "TDD test stubs"; the marker line; and block "* ==== S04 EN-2: first words ====" with cases Q5204-1 to Q5204-6, selected with env GF_ONLY=S04 in the template's form. Each refusal's code and line is read from a run in the same case (twoway's own for Q5204-5), never typed as a literal except dash's own "Also:" line. Do not register the script and do not commit.]]></action>
  <verify><![CDATA[GF_ONLY=S04 scripts/stata_slot.sh <scratch> <scratch>/run_gf.do ; tail -5 <scratch>/run_gf.log | tee <scratch>/52-04-01-failure.txt
Expected: the run stops in the first use of _gf_table_on or at Q5204-1 with r(3499), _dash_first_words() or _dash_first_word_in() not found.]]></verify>
  <done>The first-word cases existed and failed at the base with their failure text saved.</done>
</task>

<task type="auto" id="52-04-02">
  <name>Add the first-word table and generator</name>
  <files>tables/first_words.tsv, scripts/tables.py, scripts/gen_tables.py</files>
  <action><![CDATA[Create tables/first_words.tsv with the header and the three rows of TR-52-04.20, the T-3 cells filled from 52-01's fixture (open the fixture; do not type a spelling from memory). In scripts/tables.py add first_words(rows) by TR-52-04.21. In scripts/gen_tables.py add "dash_magic.py" to FILES and COMMENT, the two blocks named first_words (the Mata rows through mata_rows; the Python constant _FIRST_WORDS), and the checks of TR-52-04.21 item 4, each raising an error that names the row and the rule and writing nothing. Add the section of TR-52-04.22 to tables/README.md. Do not run the generator over the code yet: the markers are placed in task 03.]]></action>
  <verify><![CDATA[/opt/homebrew/bin/python3.14 scripts/gen_tables.py --check
Expected: "the generated text is what the tables give" (no first_words marker exists yet, so nothing differs).
Copy tables/ to <scratch>/t1, change the hbar row's word to bar there, and call the generator's blocks on that root from a three-line script file in <scratch>.
Expected: an error naming the row and "taken by a twoway plot type"; nothing written.]]></verify>
  <done>The table of first words existed with a generator that refused a word twoway or a subcommand already owns.</done>
</task>

<task type="auto" id="52-04-03">
  <name>Generate the table's text and commit EN-1</name>
  <files>dash_parse.mata, dash_magic.py, CHANGELOG.md</files>
  <action><![CDATA[Run impact on _dash_prefix_word (node .gitnexus/run.cjs impact "_dash_prefix_word" --direction upstream --repo .) and report callers and risk; confirm by text search (grep -rn "_dash_prefix_word" --include=*.ado --include=*.mata --include=*.cscript --include=*.py .). Directly after _dash_prefix_word in dash_parse.mata add the function _dash_first_words() of TR-52-04.1: its comment, "string matrix _dash_first_words()", an opening brace, "return(", the BEGIN table first_words and END table first_words marker lines in the exact form the other blocks of that file use, ")" and the closing brace; add its name to the list of functions in the file's header comment. In dash_magic.py, after the hand-written word sets and before _SKIP_KINDS, add the two marker lines for block first_words with the comment "#: The first words that are graph types of their own (tables/first_words.tsv); 52-08's rewriter reads them." Run /opt/homebrew/bin/python3.14 scripts/gen_tables.py to fill both blocks. If a case of test/test_tables_generated.py or test/test_tables_agree.py fails because it names the generator's three files or the three tables, rewrite that case to hold the new file or table too; add no case. Add under "### New in WP-52" in CHANGELOG.md: "The first words that are graph types of their own are rows of one table, tables/first_words.tsv; none is switched on yet (WP-52, EN-1)". Run detect-changes, pull, commit on wp52-s04: "Add the table of first words and its generated text (WP-52 EN-1)" with the measured spellings from T-3 and the fixture's name.]]></action>
  <verify><![CDATA[/opt/homebrew/bin/python3.14 scripts/gen_tables.py --check
Expected: "the generated text is what the tables give".
/opt/anaconda3/bin/python3 -m pytest test/test_tables_generated.py test/test_tables_agree.py test/test_dash_magic_rewrite.py -q -n0
Expected: all pass.
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: no difference.
git log -1 --format=%s
Expected: Add the table of first words and its generated text (WP-52 EN-1)]]></verify>
  <done>EN-1 was committed: _dash_first_words() and dash_magic.py's _FIRST_WORDS were written from the table, and no command changed.</done>
</task>

<task type="auto" id="52-04-04">
  <name>Add the matcher and correct the prefix word</name>
  <files>dash_parse.mata</files>
  <action><![CDATA[Directly after _dash_first_words() add _dash_first_word_in, _dash_first_word and _dash_first_words_say with the exact rules of TR-52-04.4, TR-52-04.5 and TR-52-04.7, each with a comment naming WP-52 EN-2, M1, M2, A-4 and tables/first_words.tsv. Add the one statement of TR-52-04.6 to _dash_prefix_word and one sentence to its comment. Every text is read with st_local and cut with substr and strpos; the only regular expression is the anchored word pattern, applied to the text, never built from it. Add the three names to the header comment's list.]]></action>
  <verify><![CDATA[GF_ONLY=S04 scripts/stata_slot.sh <scratch> <scratch>/run_gf.do ; grep -E "Q5204-[1-4] (PASS|FAIL)" <scratch>/run_gf.log
Expected: Q5204-1, Q5204-2, Q5204-3 and Q5204-4 PASS (Q5204-5 and 6 may still fail: dash.ado is not edited yet). If _gf_table_on's stand-in is not the function the matcher calls, stop: N-1.
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: no difference.]]></verify>
  <done>The matcher existed in dash_parse.mata, with graph and gr passing only before bar or dot of an active row.</done>
</task>

<task type="auto" id="52-04-05">
  <name>Route first words and commit EN-2</name>
  <files>dash.ado, test/run_all_cscripts.do, CHANGELOG.md</files>
  <action><![CDATA[dash.ado is not in the code index: confirm by text search that no other program reads the locals _fw_key, _fw_prog, _fw_rest or _fw_words or the global dash__fw_words. In program dash add the block of TR-52-04.8 after the notebook route's closing brace and before the comment block that opens the plot route. Add _dash_first_words, _dash_first_word_in, _dash_first_word and _dash_first_words_say to the _needed list of _dash_require_mata on the line that holds _dash_prefix_word. In _dash_seg_plottype, after the Supported: display statement and before its exit(198), add: mata: _dash_first_words_say(). Change no other line. Register the script: /opt/homebrew/bin/python3.14 scripts/cert_shards.py add test_graph_family.cscript, then add its // secs line and its numbered run block in test/run_all_cscripts.do in the form the test_wp51_truth.cscript rows use, leaving it out of _cert_release. Run, in one slot each, test_parser.cscript and test_wp30_truth.cscript with WP30_ONLY set to the block that holds CF-01 to CF-03 (to confirm the block's name). Add under "### New in WP-52" in CHANGELOG.md: "dash routes a first word of that table to its entry program; graph and gr are taken only before bar and dot, and no such word is switched on yet (WP-52, EN-2)". Run detect-changes, pull, commit on wp52-s04: "Route graph-type first words (WP-52 EN-2)" with the failure text of task 01 and its Regression: lines.]]></action>
  <verify><![CDATA[GF_ONLY=S04 scripts/stata_slot.sh <scratch> <scratch>/run_gf.do ; grep -E "Q5204-[1-6] (PASS|FAIL)|S04 end" <scratch>/run_gf.log
Expected: Q5204-1 to Q5204-6 PASS and "S04 end".
grep -c "TW-01 PASS\|TW-02 PASS" <scratch>/run_parser.log
Expected: 2
grep "CF-0[123]" <scratch>/run_wp30.log
Expected: the three cases reported with no FAIL line.
/opt/anaconda3/bin/python3 -m pytest test/test_every_plot_type_draws.py test/test_mode_parity.py -q -n0
Expected: all pass.
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: no difference.
git log -1 --format=%s
Expected: Route graph-type first words (WP-52 EN-2)]]></verify>
  <done>dash routed a first word of an active row to its entry program before the plot route, and routed nothing in the shipped state.</done>
</task>

<task type="auto" id="52-04-06">
  <name>Confirm the stages on a throwaway key</name>
  <files>none</files>
  <action><![CDATA[Write nothing in the repository. In <scratch>/stage_trial.do define a throwaway program _gzz_trial that does what TR-52-04.10 steps 6 to 9 describe for the fixed command text "mpg, title(T) name(zz1, replace)" and the hand-written plot {"type":"gzz","yvar":"mpg"}: it sets the locals of step 6 and step 7, calls _dash_gk_list, and then calls, one at a time and each by Evidence E6's form with the two lists copied from the stage's own header comment in dash.ado: _dash_plot_after_opts, _dash_plot_graph_checks, _dash_plot_axis_checks, _dash_option_rules with the by rule, _dash_plot_validate, _dash_plot_by_panels, _dash_plot_saving_name, _dash_plot_gopts_json, _dash_plot_graph_json, _dash_plot_route. Run it through scripts/stata_slot.sh twice: (a) after `run dash.ado`, as the certification scripts load dash; (b) in a session whose ado-path holds the repository folder and that has run only `dash clear` first, so that dash.ado was loaded from the ado-path and nothing was `run` (this is the installed case, N-6). Then repeat (a) with each of: no name(); by(foreign); if foreign in 1/50; saving(<scratch>/zz.html); the option junk; p1(mcolor(red)); tlabel(1 2); scheme(s2color). Write <scratch>/52-04-stages.md: one line per stage of Evidence E5 saying "passes unchanged", "passes when handed <local> = <value>" or "does not pass: <the line and code it gave, and why>"; the answer to every "to confirm at execution" of E5 (the value _g_sch needs, _dash_seg_by on a _seg_1 with no comma, p#(), the t-options, _dash_zo_line's line, whether the page is written for a type with no mapper); the result of run (b); and the plot object's required keys. Put to the maintainer every stage marked "does not pass", the result of run (b) if a stage was not found, and the questions N-2, N-3, N-5 and N-6 of this file's Notes. Write nothing of EN-3 before the answers.]]></action>
  <verify><![CDATA[test -s <scratch>/52-04-stages.md && grep -c "^- _dash_plot_" <scratch>/52-04-stages.md
Expected: 12 (one line for each stage of E5, the three not called included), followed by the answers, the result of run (b) and the list of questions put to the maintainer.]]></verify>
  <done>Each stage was run on a one-plot family graph and its result recorded, and the open rulings were put to the maintainer.</done>
</task>

<task type="auto" id="52-04-07">
  <name>Write the failing entry-program cases</name>
  <files>test/test_graph_family.cscript</files>
  <action><![CDATA[Append block "* ==== S04 EN-3: the entry program ====" above the marker with the throwaway family program _dash_graph_k_gzz and cases Q5204-7 to Q5204-16 as listed under "TDD test stubs", using the plot object keys task 06 recorded and the rulings given. The block calls _gf_table_on at its start and _gf_table_off at its end. Each case that compares with twoway runs the dash scatter command in the same case and reads its line, code or stored JSON from that run, never from a literal. The block drops the throwaway programs and asserts at its end that the globals dash__fw_words and dash__g_by are empty. Do not commit.]]></action>
  <verify><![CDATA[GF_ONLY=S04 scripts/stata_slot.sh <scratch> <scratch>/run_gf.do ; grep -E "Q5204-(7|8|9|1[0-6]) (PASS|FAIL)" <scratch>/run_gf.log | tee <scratch>/52-04-07-failure.txt
Expected: Q5204-7 fails first with 52-03's line "dash: internal error: no graph family is registered." (the stub body); no EN-3 case passes.]]></verify>
  <done>The entry-program cases existed and failed at the base of the item with their failure text saved.</done>
</task>

<task type="auto" id="52-04-08">
  <name>Build the entry program's front</name>
  <files>_dash_graph.ado, dash_graph.mata</files>
  <action><![CDATA[Replace _dash_graph's stub body with steps 1 to 5 of TR-52-04.10: the guard; the key split with gettoken and the check against the key column of _dash_first_words(); the family-program check (capture program list) with the "no drawing code yet" line; the UTF-8 check; the overlay refusal. Add _dash_graph_overlay and _dash_family_overlay to dash_graph.mata by TR-52-04.11, filling the three keys' lines and codes from 52-01's fixture (if the fixture lacks them, add the probes to scripts/extract_graph_family_truth.do under overlay.gbar, overlay.ghbar, overlay.gdot, re-run it in a slot and commit the fixture with this item). Add both Mata names to _dash_require_graph_mata's _needed. Write the file's header comment: the contract of TR-52-04.9 word for word, the rule of Evidence E6, and the rule that user text is read by value in Mata and never placed inside compound quotes. Messages that echo user text go through _dash_say.]]></action>
  <verify><![CDATA[GF_ONLY=S04 scripts/stata_slot.sh <scratch> <scratch>/run_gf.do ; grep -E "Q5204-(12|15) (PASS|FAIL)" <scratch>/run_gf.log
Expected: Q5204-12 PASS and Q5204-15 PASS.]]></verify>
  <done>The entry program refused unknown keys, keys without drawing code and overlays, before parsing anything else.</done>
</task>

<task type="auto" id="52-04-09">
  <name>Call the stages from the entry program</name>
  <files>_dash_graph.ado, dash.ado</files>
  <action><![CDATA[Implement steps 6 to 11 of TR-52-04.10 from the throwaway program of task 06, with the values <scratch>/52-04-stages.md recorded. Copy each stage's two lists from its header comment in dash.ado into the mata: _dash_stg_put and mata: _dash_stg_get lines around its call; do not shorten or reorder a list. Edit dash.ado only as the rulings on N-2 and N-3 allow (a moved reset or by() check called from both _dash_plot and _dash_graph; a changed hint), and then run test_program_coverage.cscript's stage cases (PC-37 to PC-39) in a slot. The family program's r() is held with _return hold directly after its call and restored as step 11 says; iweights are refused by -syntax- itself; every new program has version 19; only single-line python: statements, each assigning its value, if any is needed.]]></action>
  <verify><![CDATA[GF_ONLY=S04 scripts/stata_slot.sh <scratch> <scratch>/run_gf.do ; grep -E "Q5204-[0-9]+ (PASS|FAIL)|S04 end" <scratch>/run_gf.log
Expected: Q5204-1 to Q5204-16 PASS and "S04 end"; no FAIL.
scripts/stata_slot.sh <scratch> <scratch>/run_parser.do ; grep -c "FAIL" <scratch>/run_parser.log
Expected: 0
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: no difference.]]></verify>
  <done>A family graph took the standard options, by(), name(), saving(), nodraw and the notebook route through the stages a twoway graph uses, and returned its family program's results.</done>
</task>

<task type="auto" id="52-04-10">
  <name>Commit the entry program EN-3</name>
  <files>CHANGELOG.md</files>
  <action><![CDATA[Run, in one slot each, test_parser.cscript and test_json_escaping.cscript, and, if dash.ado changed in task 09, test_program_coverage.cscript. Add under "### New in WP-52" in CHANGELOG.md: "A graph family enters through one program that gives it dash's standard options, by(), name(), saving(), nodraw, the notebook and Stata's results, in saved pages and notebooks; joining it to another plot with || is refused (WP-52, EN-3)". Run detect-changes, pull, commit on wp52-s04: "Add the graph families' entry program (WP-52 EN-3)" with the failure text of task 07, its Regression: lines, the content of <scratch>/52-04-stages.md and the rulings given on N-2, N-3, N-5 and N-6.]]></action>
  <verify><![CDATA[grep -c "FAIL" <scratch>/run_jse.log
Expected: 0
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: no difference.
git log -1 --format=%s
Expected: Add the graph families' entry program (WP-52 EN-3)]]></verify>
  <done>The entry program was committed with the twoway scripts of the touched area green and the output record unchanged.</done>
</task>

<task type="auto" id="52-04-11">
  <name>Write the failing soft-cap tests</name>
  <files>test/test_resource_limits.py, test/test_graph_family.cscript</files>
  <action><![CDATA[Add class TestSoftCaps with its two tests to test/test_resource_limits.py as listed under "TDD test stubs"; if that file holds helpers the class needs, use them, and put a new helper in the file's helper module, not in the test file. Append block "* ==== S04 EN-3: soft caps ====" to test/test_graph_family.cscript with cases Q5204-17 to Q5204-19. Use the cap of D-52-04.g, replacing 5,000 with trial-run-52.md's measured value if it gives one. Do not commit.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_resource_limits.py -q -n0 -k TestSoftCaps 2>&1 | tee <scratch>/52-04-11-failure.txt
Expected: failures with TypeError for the keyword kind or AttributeError naming _dash_soft_cap.
GF_ONLY=S04 scripts/stata_slot.sh <scratch> <scratch>/run_gf.do ; grep -E "Q5204-1[7-9] (PASS|FAIL)" <scratch>/run_gf.log >> <scratch>/52-04-11-failure.txt
Expected: Q5204-17 fails ("_dash_limit was asked for a limit that does not exist").]]></verify>
  <done>The soft-cap tests existed and failed with their failure text saved.</done>
</task>

<task type="auto" id="52-04-12">
  <name>Add warn rows and the note</name>
  <files>dash.ado, dash_render_core.py</files>
  <action><![CDATA[Run impact on _dash_limits (dash_render_core.py) and report callers and risk; confirm by text search every caller of _dash_limit, _dash_limit_table and _dash_limits_json in dash.ado and dash_setup.ado. In dash.ado apply TR-52-04.15 (the warn local with colons, after c_local _dash_limit_rows), TR-52-04.16 (_dash_limit searches the warn rows when the key is not a refusing row, parsing key:cap:ceiling with strpos and substr, and returns r(kind); _dash_limits_json loops over both lists) and TR-52-04.17 (program _dash_soft_cap, placed after _dash_limits_json, version 19). In dash_render_core.py add _DASH_WARN_LIMITS after _DASH_LIMITS, the keyword kind="refuse" to _dash_limits with the warn branch, and _dash_soft_cap after _dash_limit_hint, by TR-52-04.18. Do not touch _DASH_LIMITS, the refusing rows, any r(134) path or dash_render_serve.py.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_resource_limits.py test/test_embedded_cells.py -q -n0
Expected: all pass, with no edit to test_embedded_cells.py and none to the existing tests of test_resource_limits.py.
/opt/homebrew/bin/python3.14 -m pytest test/test_resource_limits.py -q -n0 -k TestSoftCaps
Expected: all pass.
GF_ONLY=S04 scripts/stata_slot.sh <scratch> <scratch>/run_gf.do ; grep -E "Q5204-1[7-9] (PASS|FAIL)|S04 end" <scratch>/run_gf.log
Expected: Q5204-17 to Q5204-19 PASS and "S04 end".
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: no difference.]]></verify>
  <done>dash had limits of a second kind that note and draw, and the refusing limits were unchanged.</done>
</task>

<task type="auto" id="52-04-13">
  <name>Commit the soft caps EN-3</name>
  <files>test/function_test_map.py, test/run_all_cscripts.do, CHANGELOG.md</files>
  <action><![CDATA[Add the map entry of TR-52-04.19. Run the whole of test/test_graph_family.cscript once through a slot (no GF_ONLY), read its seconds from the log and write them on its // secs line in test/run_all_cscripts.do. Run test/test_wp52_truth.cscript block S03 once more (52-03's Mata guard) since dash.ado's top and _dash_graph.ado changed. Add under "### New in WP-52" in CHANGELOG.md: "Size caps for the new graph types note and draw: dash: <n> <things> may be slow in the browser (over <cap>); the existing limits and their r(134) are unchanged (WP-52, EN-3)". Run detect-changes, pull, commit on wp52-s04: "Add soft caps that note and draw (WP-52 EN-3)" with the failure text of task 11, its Regression: lines and the cap's source (D-52-04.g).]]></action>
  <verify><![CDATA[grep -c "FAIL" <scratch>/run_gf_full.log
Expected: 0
/opt/anaconda3/bin/python3 -m pytest test/test_function_test_map.py test/test_resource_limits.py -q -n0
Expected: all pass.
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: no difference.
git log -4 --format=%s
Expected: four subjects ending (WP-52 EN-3), (WP-52 EN-3), (WP-52 EN-2), (WP-52 EN-1).]]></verify>
  <done>The soft caps were committed and the family script ran whole with no failure.</done>
</task>

<task type="checkpoint" id="52-04-14">
  <name>Hand back for the batch landing</name>
  <files>none</files>
  <action><![CDATA[Report to the maintainer: the four commit shas; T-3's spellings as written in tables/first_words.tsv; the record of task 06 (each stage's line, the run from the ado-path) and the rulings given; the answers to every "to confirm at execution" point of this file; the script's seconds; that make arch-check-fast reported no difference at each commit and no baseline changed; that no row is active and what 52-06 and 52-07 must do to switch one on (set active to 1 in tables/first_words.tsv and run the generator, write the family program _dash_graph_k_<key>, the row of _SHAPE_ROWS, the family's option table in tables/); and that the readers of the Supported: message named in Evidence E11 are to be run when the first row is switched on. Say that make test-all, make arch-check and make arch-check-pixels were not run and are the maintainer's call (U-4, A-33). Name the next batch: 52.3, section 52-05 (shape engine).]]></action>
  <verify><![CDATA[The maintainer acknowledges; nothing further is run without a request.]]></verify>
  <done>The maintainer had the section's results and the list of what switches a first word on.</done>
</task>

## Section completion criteria

- The four commits `(WP-52 EN-1)`, `(WP-52 EN-2)`, `(WP-52 EN-3)`, `(WP-52 EN-3)` are on `wp52-s04`; each body holds its failure text and `Regression:` lines; the entry program's holds task 06's record and the rulings; no tooling or vendor name in any message.
- AC-52-04.1 to AC-52-04.8 hold.
- `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` reports no difference and `.archplan/BASELINE-CHANGES.md` has no new row.
- `/opt/homebrew/bin/python3.14 scripts/gen_tables.py --check` exits 0.
- `test/test_graph_family.cscript` is registered, runs whole with no FAIL and no skip, and has a measured `// secs` line.
- `test/test_resource_limits.py` passes on both Pythons.
- No file of Evidence E11's "must pass unchanged" table was edited.
- Every row of `tables/first_words.tsv` has `active` 0; no shipped file reads a global to switch a row on.
- Every new program has `version 19`; every new Python function has its entry in `test/function_test_map.py`; every new Mata function called from ado code is in a guard's `_needed` list (A-34).

## Notes

- **By value.**  The command reaches Mata through `st_local("0")`; it goes on to the entry program through `macval()`.  Never write `` `"`0'"' `` or put the text in a `regexm()` or `substr()` call in ado code: a title holding `"'` ends the quotes early (the comment above the subcommand routing in `dash` gives the measured failures).
- **`gettoken` on the key only.**  The key is dash's own word; `gettoken` is safe for it.  Everything after it is the user's.
- **r() is fragile.**  Any rclass program run after the family program replaces r(): `_dash_limit`, `syntax`, and others inside the stages.  That is why `_dash_graph` holds the family's results and restores them last, why `return add` in `dash` comes before `_dash_py_tidy`, and why case Q5204-14 checks r() through `dash` itself.
- **`_dash_stg_get` clears.**  A local named in a stage's "gives" list that the stage did not put comes back empty.  `_dash_graph` must not keep a value of its own under such a name.
- **The globals `dash__fw_words` and `dash__g_by`** must be empty after every path, a refusal and a Break included.  Each cscript block asserts both at its end.
- **Do not set `active` to 1** to see a case pass.  Use `_gf_table_on` in the script.
- **Never edit between `BEGIN table` and `END table`** (A-34): edit the row and run the generator.
- **Colons, not `=` and commas,** in the warn rows (D-52-04.f); a row written `bar_shapes=5000,1000000` turns `test_the_limits_table_is_untouched` red.
- **`cert_shards.py`** is run with `/opt/homebrew/bin/python3.14`; a bare interpreter name is blocked by the hook.
- **A cscript drops globals** at its start and `cert_file_has` clobbers r(): read r() into locals before calling it.
- **Merge rules touched:** R1 (the new family script), R6 as A-34 restates it, R7 (any fixture this section adds for the overlay lines), R14 (lower case only; no heatmap, sunflower or matamatrix anywhere).  R9 is withdrawn (A-26: a changed behaviour rewrites its test) and R10's replay is replaced by the output record (A-33).
- **Commit-body line forms:** `Regression: test/test_graph_family.cscript Q5204-1 -- failed at <base sha> with r(3499) _dash_first_word_in() not found`; `Fixture: test/fixtures/<name>_truth.json (scripts/extract_graph_family_truth.do)`.
- **To confirm at execution**, beyond the points marked in the text:
  - who reads the stored command `dash_spec_<name>` (the reason the route hands on the row's words in `dash__fw_words`); if nothing reads it for more than the record, the global may be dropped and the key stored;
  - that `_dash_comma_pos` finds the top-level comma of a family command that holds `[aw=weight]` and a parenthesised statistic;
  - that `-syntax- [anything] [if] [in] [aweight fweight pweight]` leaves `(mean) mpg (median) price` whole in `anything`;
  - whether a note raised inside the stages prints at once for a family graph on the one-line form (`_dash_plot` calls `_dash_pn_graph()` there to hold notes for the renderer; `_dash_graph` does not);
  - the stray-quote and bare-string refusals `_dash_plot_split` makes (twoway's words) are not made by `_dash_graph`: what Stata's family commands say in those cases is for 52-06 to measure.
- **Needs a ruling.**
  - **N-1  The fallback for switching a row on in a test.**  D-52-04.a replaces `_dash_first_words()` in memory for the script's session, so no shipped code reads a switch.  If task 01 or 04 shows that this cannot work (compiled functions keep calling the shipped function, or the guard does not restore it): may `_dash_first_word()` also treat as active the keys named in an internal, undocumented global `dash__fw_trial`, as A-2 had it?
  - **N-2  Text of `_dash_plot` that is not a stage but that `_dash_graph` needs.**  Three pieces: the resets at its head (E5); by()'s own value check (`_dash_option_rules` and the `by` rule); the drop of `dash__g_by`.  Copy them into `_dash_graph` (two copies to keep in step), or move each into a small program both call (this edits `_dash_plot`; the output record and PC-37 to PC-39 must stay identical)?
  - **N-3  The line under an unknown option.**  `_dash_gopts_checks` (reached through `_dash_plot_after_opts` and `_dash_plot_validate`) refuses an option no parser knows with `option <name> not allowed`, r(198), which is Stata's line for a family command too (E10), and then a second line that names twoway ("After the plot groups' comma twoway takes graph options only; ..." or "twoway does not take this option ...").  For a family graph: keep that line, change it (the stage must then be told it reads a family graph), or have each family grammar refuse every option it and Stata do not know before the stages run?
  - **N-4  The Bokeh floor.**  A-28 says the `bokeh_min` column is "checked where the word is routed".  No WP-52 row has a floor.  Is the check built here, with nothing to run it on, or by the first package whose row has one?  This file builds the column and no check.
  - **N-5  The variables a family plot needs.**  The route exports only the variables `_dash_extract_vars` finds under the JSON keys listed in E5.  A family plot with an `over()` variable, or several y variables in one plot, has variables under no such key.  Does `_dash_extract_vars` gain one key (for example `"vars"`, written by `_dash_graph` from `<vars_sc>`; a twoway function is edited), or must family plot objects name their variables under the existing keys only?
  - **N-6  A program in its own ado-file calling `dash.ado`'s programs.**  When Stata loads an ado-file from the ado-path, the programs after the first may be callable only from inside that file; the certification scripts `run "../dash.ado"`, which defines them all for the session, so they would not show it.  Not verified here (no Stata was run).  Task 06 run (b) checks it.  If `_dash_graph`, in `_dash_graph.ado`, cannot call `_dash_plot_after_opts` and the other stages in an installed copy: does `_dash_graph` (and each family program) move into `dash.ado`, against M13's "new files", or do the stages it calls become files of their own, or another way?
- **Next:** batch 52.3, section 52-05 (shape engine).

## Deferred until the served application returns

- `_dash_soft_cap`, `_DASH_WARN_LIMITS` and the `kind` keyword of `_dash_limits` join the served app's hand-kept copy list in `dash_render_serve.py` (or the derived list of `.archplan/served-revival.md`).
- A served test that a generated app defines `_dash_soft_cap` and notes over the cap (`test/test_resource_limits_served.py`).
- A served half for the family cases: a family graph registered through `_dash_graph` and drawn by `dash serve`.
