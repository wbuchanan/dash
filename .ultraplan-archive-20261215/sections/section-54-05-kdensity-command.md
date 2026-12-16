# Section 54-05: the kdensity command

Batch 54.3.  Depends on 54-03, 54-04 (route, `_dash_cmd_ride_of`).  Risk: yellow.

## Overview

`dash kdensity varname` with `normal`, `student()`, `at()`, `generate()`, `nograph`, an old kernel word, `plot()` or `addplot()` is Stata's kdensity command (`_dash_cmd_k_c_kdensity`, after kdensity.ado).

## User stories

- US-54-05.1 As a user I get r(bwidth), r(n), r(scale), r(kernel) and generate()'s variables exactly as Stata leaves them.
- US-54-05.2 As a user I type `nograph` and nothing is drawn or registered.
- US-54-05.3 As a user of a saved page I move a filter and every curve is that of the kept rows.

## Business requirements

- BR-54-05.1 (D112, D116) Results and generated variables come from Stata's own command, run with `nograph`.
- BR-54-05.2 (D115) With `nograph` typed, Stata's command is run as typed; nothing is registered.
- BR-54-05.3 Whole-image match (D89): normal and Student's curves, default look, at(), an importance weight, generate().

## Technical requirements

- TR-54-05.1 **Grammar.** `syntax varname(numeric) [if] [in] [fw aw iw] [, *]`.  Stata's `kdensity ..., nograph` runs first (a temporary generate() when the user gave none and no at()); r() is read into locals, then returned.  by() r(191); `stopts()` without `student()` r(198), in Stata's words.  A refused picture drops the generated variables (`dash__cm_gen`).
- TR-54-05.2 **Layers.** The curve: twoway's `kdensity` with `n(r(n))`, `range()` of Stata's grid, `kernel()`, `bwidth()` when typed; an iweight is drawn as an aweight with `area(sum of weights)`.  normal and `student()`: `c_kdensity` lines (part curves: lo, hi, df, wtype, wvar).  at(): a `c_kdensity` line on the at variable (part at: kernel, bw when typed).
- TR-54-05.3 **Defaults.** Title "Kernel density estimate", ytitle "Density", xtitle the label, note "kernel = <k>, bandwidth = <%6.4f>", legend names "Kernel density estimate", "Normal density", "t density, df = #" in one column.
- TR-54-05.4 **Page.** `dash_c_kdensity`, `dash_tden`.  A command form's layer names no axis variables (`_dash_layer_rows_vars`): its axes follow its columns.

## Decisions

- D-54-05.a `stopts()` alone does not ask for the command's picture (switch 0): twoway's "option stopts() not allowed", r(198); Stata's line differs, the code is the same.
- D-54-05.b The note's bandwidth and an iweight's area are the build's; they are not written again after a filter move.
- D-54-05.c `range()` reaches twoway rounded by its parser (10.02538579994); the command's curves carry the full numbers.
- D-54-05.d `nograph` with `name()` is Stata's refusal, "option name() not allowed".

## Tests

- `test/test_cmd_forms.py` TestHistogramAndKdensity (`test_kdensitys_normal_and_students_curves`, `test_kdensity_at_a_variables_values`), `test_the_axes_follow_the_commands_columns_alone`.
- `test/test_wp54_truth.cscript` S05: Q5405-1 refusals, -2 r() and generate() against Stata's own command, nograph, -3 stored form, iweight, at(), bare form.
- Image pairs `docs/bugs/pairs/kd-*.png`.

## Found and fixed

- A command layer scaled the axes by variables it does not draw (BUGS.md).

## Lessons

- Read r() into locals before `return add`.
- Parenthesise `?:` inside a Mata row vector.
