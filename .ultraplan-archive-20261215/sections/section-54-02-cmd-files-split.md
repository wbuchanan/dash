# Section 54-02: the commands file set and the option split

Batch 54.1.  Depends on 54-01 (rulings D112 to D116, amendments A-59 to A-64).  Blocks 54-03.  Risk: red (touches `dash`, the entry program of every command, and the layer lookup `_dash_add_glyph`, impact HIGH).

## Overview

Creates the files WP-54's code lives in and the split that tells a command-only option from twoway's, with nothing drawn differently yet: every existing command builds the same page models, and a command-only option is still twoway's refusal.

## User stories

- US-54-02.1 As a user of `dash histogram mpg, bin(5)`, I get the page I got before.
- US-54-02.2 As the developer of 54-03 to 54-06, I turn a command form on by setting its rows' `active` to 1 and adding its key to `_dash_cmd_dispatch`; no other wiring.

## Business requirements

- BR-54-02.1 No page model changes (A-33): `record.py check --set fast --allow code` and `jsvec check` identical before and after.
- BR-54-02.2 The command-only options are the measured ones (A-59): the table's `switch` rows equal `cmd_only_options_truth.json`'s `command_only` rows less `generatevar`.
- BR-54-02.3 A copy of dash without the new files still runs twoway's forms.
- BR-54-02.4 The split leaves the user's r() as it was (`dash kdensity v if v > r(mean), ...`).

## Technical requirements

- TR-54-02.1 `tables/cmd_options.tsv` (command, name, min, takes_value, switch, active), 37 rows; `scripts/tables.py` `cmd_options()`; `scripts/gen_tables.py` writes block `cmd_options` into `dash_cmd.mata`.
- TR-54-02.2 `dash_cmd.mata`: `_dash_cmd_only()`, `_dash_cmd_decl(command)` (the body of a `syntax` option list), `_dash_cmd_row(command, name)`.
- TR-54-02.3 `_dash_cmd.ado`: `_dash_cmd` (not rclass; `split <command>` or a key, the key refused until 54-03), `_dash_cmd_split` (each top-level token tried alone against the command's declarations; Mata strings `_dash_cmd_text` in, `_dash_cmd_own`, `_dash_cmd_rest`, row vector `_dash_cmd_n` = own, switch, active out), `_dash_require_cmd_mata` (drops and reloads the three libraries).
- TR-54-02.4 `dash_parse.mata` `_dash_cmd_word(typed)`: sets `_cw_cmd`, `_cw_opts` for one plot of the four types with a top-level comma and no `||`.
- TR-54-02.5 `dash.ado`: a load block for `dash_cmd.mata`; in `dash`, before the plot route, the word test and `capture _dash_cmd split`; the results are held in `_cw_switch`, `_cw_active` for 54-03's route.
- TR-54-02.6 `dash_render_cmd.py`, row `cmd` after `graph` in `_DASH_RENDER_PARTS`: `_dash_cmd_dispatch(mapper)` (empty); `_dash_add_glyph` reads it after the families' table.
- TR-54-02.7 `dash.pkg` lines for the three files; the installed-file lists of `test/test_packaging.py`, `scripts/release_gate.do`, `scripts/release_verdict.py`, `scripts/measure_stata_coverage.py`, `scripts/guide_examples.py`; `test/program_coverage_map.py` rows.

## Decisions

- D-54-02.a `_dash_cmd_split` is reached as `_dash_cmd split`: Stata loads `_dash_cmd.ado` for the name `_dash_cmd` alone (amends TR-54.2's wording, A-65).
- D-54-02.b `_dash_cmd` is not rclass, so the split cannot replace the user's r(); a command form's results are posted by the rclass program 54-03 writes and pass through (amends TR-54.1's "rclass", A-65).  Corrected 10dec2026: "`dash kdensity mpg if mpg > r(mean)` still works" (Q5402-3) means return code 0 only; the user's r() has never reached a plot's `if` in dash (help: dash's commands may replace r()), so that plot keeps no row, as at WP-53's close.
- D-54-02.c `active` is a column of the option's row; a command form is routed only when every switch option typed is active.  All rows are 0 here.
- D-54-02.d Companion rows (`switch` 0): kdensity's `stopts()`, lpoly's `se()`; they are parted as the command's own and do not ask for its picture alone.
- D-54-02.e Withdrawn 10dec2026: the short spellings `bw()`, `m`, `now` of lowess are taken by twoway's type too (checked in Stata), so there is nothing to rule; A-66 is dropped.

## Tests

| What | Where |
|---|---|
| The word test, 11 cases | `test_wp54_truth.cscript` Q5402-1 |
| The split, 14 cases, r() kept | Q5402-2 |
| A command-only option is twoway's refusal; twoway forms draw; `if mpg > r(mean)` | Q5402-3 |
| Unknown key refused; the guard repairs one function, then all three libraries | Q5402-4 |
| A command key draws after twoway's and the families' tables miss; the table's keys | `test/test_graph_part.py` (two tests extended) |
| The table against the measured options | `test/test_tables_agree.py` |
| Package lists | `test/test_packaging.py` |

## Acceptance

- AC-54-02.1 S02 of `test_wp54_truth.cscript` passes; `test_graph_family.cscript` and `test_statistical_options.cscript` pass.
- AC-54-02.2 The output record checks are identical.
- AC-54-02.3 `gen_tables.py --check` rc 0; the named pytest files pass.

## Tasks

<task type="auto" id="54-02-01">
  <name>Table and generator</name>
  <files>tables/cmd_options.tsv, scripts/tables.py, scripts/gen_tables.py, tables/README.md</files>
  <action>Write the rows from the fixture; add cmd_options() and the block writer.</action>
  <verify>gen_tables.py --check; test_tables_agree.py.</verify>
  <done>dash_cmd.mata's block is written from the table.</done>
</task>

<task type="auto" id="54-02-02">
  <name>The three files and their loading</name>
  <files>_dash_cmd.ado, dash_cmd.mata, dash_render_cmd.py, dash_render.py, dash.ado, dash.pkg</files>
  <action>TR-54-02.2, .3, .5 (load block), .6.</action>
  <verify>Q5402-2, Q5402-4; test_graph_part.py; test_packaging.py.</verify>
  <done>The files load, repair and are packaged.</done>
</task>

<task type="auto" id="54-02-03">
  <name>The word test and the call in dash</name>
  <files>dash_parse.mata, dash.ado, test/test_wp54_truth.cscript, test/program_coverage_map.py</files>
  <action>TR-54-02.4, .5.</action>
  <verify>Q5402-1, Q5402-3; AC-54-02.1, .2.</verify>
  <done>Every command behaves as before; the split's answer is ready for 54-03.</done>
</task>

## As built (10dec2026, `cea453be`)

All of the above landed in one commit on `wp54`.  S02 of the truth script, `test_graph_family.cscript` and `test_statistical_options.cscript` pass; the record checks are identical; the named pytest files pass.  The Mata guard names its three files in full (a built name read as a file reference by `test_packaging.py`).  For the close: `dash_cmd.mata`'s header line joins the version step.  A-66 dropped (D-54-02.e).
