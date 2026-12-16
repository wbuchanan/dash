# Section 54-03: the command framework

Batch 54.2.  Depends on 54-02.  Blocks 54-04 to 54-11.  Risk: red (`_dash_plot_graph_json`, impact HIGH: every twoway graph passes through it; the change is one `if` on a global only a command form sets).

## Overview

How a command form gets from the typed line to a page: read by `_dash_cmd`, drawn through twoway's own stages, stored with its key, drawn by twoway's mappers on columns the page computes, and computed again after a filter move.  The framework is carried by one command, `quantile` (moved forward from 54-09, A-67), since a framework that draws nothing cannot be tested by a graph.

## User stories

- US-54-03.1 As a user I type `dash quantile mpg` and get Stata's quantile plot, with Stata's refusals for what Stata refuses.
- US-54-03.2 As a user of a saved page I move a filter and the points and the reference line are those of the kept rows.
- US-54-03.3 As the developer of a later command I write a grammar that hands back Stata's traced twoway command and a page function for its columns; nothing else.

## Business requirements

- BR-54-03.1 The picture matches Stata's (D89), whole image, for the default look, a qualifier, marker and line options and `addplot()`.
- BR-54-03.2 The plotted values are Stata's bit for bit (`cmd_plotted_truth.json`).
- BR-54-03.3 After a filter move every layer of the command is counted again; no "not updated" cue (D113).
- BR-54-03.4 Hover and `table` list the command's own columns under Stata's names for them (A-60, M11).
- BR-54-03.5 No page model of an existing command changes (A-33).

## Technical requirements

- TR-54-03.1 **Entry.** Twelve rows in `tables/first_words.tsv` (key `c_<command>`, program `_dash_cmd`, no word shortens); `quantile` active.
- TR-54-03.2 **The ride (D-54-03.a).** `_dash_cmd <key><rest>` (through `_dash_cmd_run`) refuses `||` in Stata's words, runs the grammar `_dash_cmd_k_<key>` and answers `_dash_family` in the families' hand-over.  The grammar writes the twoway command Stata's own command ends in (`cmd_traced_calls_truth.json`), on the command's own variables, with Stata's default titles first and the user's options after; `_dash_family` runs it through `_dash_plot`, as it runs a matrix.  Each layer is recorded by `_dash_cmd_layer` in `dash__cm_*`; `_dash_plot_graph_json` calls `_dash_cm_tag`, which gives the first n plots the type `c_<command>` and the member `cm` (`layer`, `base`, `var`, `y`, `x`, `yname`, `xname`).
- TR-54-03.3 **Own options.** `_dash_cmd_take` parts `rlopts()`, `plot()`, `addplot()`, `by()` from the option text; `plot()` and `addplot()` follow the layers as further plots (P4-6) and turn the legend on with Stata's names for the command's entries.
- TR-54-03.4 **Renderer.** `_dash_cmd_dispatch` gives each key `_dash_cmd_layer`: the columns once a command and figure (`_dash_cmd_data`), drawn by `map_<base>`; every renderer registered for the recount (`type: cmd`) with its tooltip rows; the points' table and click selection.
- TR-54-03.5 **Page.** `dash_cmd_data(key, frame, spec)`, `dash_cmd_rows`, `dash_c_quantile`, the table `DASH_CMD`; the filter callback's branch `ac.type === 'cmd'`.

## Decisions

- D-54-03.a A command form is several twoway plots, one a layer, all typed `c_<command>` (TR-54.5 said one plot).  Stata's commands are that; every option the command passes on is then read and refused by twoway's own parser, and `addplot()` is one more plot (A-67).
- D-54-03.b The four type words' route (`_cw_active`) is added by 54-04 with the first of them; nothing reaches it before.
- D-54-03.c `generate()`, `nograph` and results through Stata's own command (D112, D115) are written in 54-05 with kdensity, their first user: no command here has any.  `_dash_family` now restores a family's r() on the path that draws nothing, which `nograph` needs.
- D-54-03.d quantile's y axis is labelled in `%9.0g` (Stata plots a new variable); under the session scheme stcolor the scheme is `stcolor_alt`.
- D-54-03.e quantile is not yet among the output record's inputs (TR-54.11): adding it writes baseline entries, which waits for the maintainer's word.

## Tests

| What | Where |
|---|---|
| Stata's refusals, 12 cases | `test_wp54_truth.cscript` Q5403-1 |
| What is stored; `plot()`, `addplot()` | Q5403-2 |
| Nothing left behind; no rows; r() | Q5403-3 |
| `_dash_cmd_take`, `_dash_cmd_layer`, `_dash_cm_tag`, a key with no code | Q5403-4 |
| The columns are Stata's plotted values; a subset; a missing value | `test/test_cmd_forms.py::TestQuantile` |
| The layers, configs, tooltip, table, legend; a plot's own rows | `test/test_cmd_forms.py::TestTheLayers` |
| A filter move in Chrome (release tier) | `test/test_cmd_forms_chrome.py` |
| A scatter after a matrix is a scatter | `test_graph_family.cscript` Q5307-3 |
| Four image pairs | `scripts/corpus/cmd_pairs.jsonl`, `docs/bugs/pairs/qu-*.png` |

## Acceptance

- AC-54-03.1 S03 of the truth script, `test_graph_family.cscript` and `test_statistical_options.cscript` pass.
- AC-54-03.2 `record.py check --set fast --allow code` and `jsvec check` identical (three functions added to the page-function record).
- AC-54-03.3 Four pairs "cannot be seen (D89)", each whole image read.

## Tasks

<task type="auto" id="54-03-01">
  <name>Entry rows and the ride</name>
  <files>tables/first_words.tsv, _dash_cmd.ado, dash_cmd.mata, dash_parse.mata, dash.ado</files>
  <action>TR-54-03.1 to .3.</action>
  <verify>Q5403-1 to Q5403-4.</verify>
  <done>dash quantile is stored as two tagged plots.</done>
</task>

<task type="auto" id="54-03-02">
  <name>Renderer and page</name>
  <files>dash_render_cmd.py, dash_render_filters.py, scripts/arch/jsdrive.py, scripts/arch/baseline/jsvec.json</files>
  <action>TR-54-03.4, .5.</action>
  <verify>test_cmd_forms.py, test_cmd_forms_chrome.py, AC-54-03.2.</verify>
  <done>The layers draw and recount.</done>
</task>

<task type="auto" id="54-03-03">
  <name>Pairs</name>
  <files>scripts/corpus/cmd_pairs.jsonl, docs/bugs/pairs, BUGS.md</files>
  <action>Four pairs, each whole image read.</action>
  <verify>AC-54-03.3.</verify>
  <done>Filed.</done>
</task>
