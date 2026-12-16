# Section 54-04: the histogram command

Batch 54.3.  Depends on 54-03.  Risk: red (`_dash_cm_tag`, impact HIGH through `_dash_plot_graph_json`: a plot now keeps its own type when its layer says so; `_apply_mlabel_opts`, impact CRITICAL, 9 callers: the label fix below).

## Overview

`dash histogram varname` with an option only Stata's histogram command takes is that command: read by `_dash_cmd_k_c_histogram` as histogram.ado reads it, written as twoway plots, drawn through twoway's stages.  Without such an option it stays twoway's histogram (A-33).

## User stories

- US-54-04.1 As a user I type `dash histogram mpg, normal` and get Stata's picture, bin line and refusals.
- US-54-04.2 As a user of a saved page I move a filter and the normal curve, the kdensity curve and the bar labels are those of the kept rows.

## Business requirements

- BR-54-04.1 Whole-image match with Stata (D89) for the normal curve, every overlay, the default look, by(), horizontal, a frequency weight, addplot().
- BR-54-04.2 The normal curve and the labels are Stata's plotted values (`cmd_plotted_truth.json`, floats against doubles).
- BR-54-04.3 r() holds nothing, as after Stata's histogram; the bin line is displayed (quiet under by()).

## Technical requirements

- TR-54-04.1 **Route.** In `dash.ado` the command word's split runs right after the first-word test; an active command rides the first-word family block with key `c_<command>` and program `_dash_cmd` (D-54-03.b).  `tables/cmd_options.tsv`: histogram's nine rows active.
- TR-54-04.2 **Grammar.** `syntax varname(numeric) [fw] [if] [in] [, *]`; `_dash_cmd_take` reads bare words (`!`) and by() left in place (`?`).  Refusals in Stata's words: discrete with bins, bins with width, two type words, no rows r(2000), frequency with by() and an overlay r(191), fraction or percent with by(), an overlay and binrescale r(191).  `twoway__histogram_gen ..., display` gives the bars and the line.
- TR-54-04.3 **Layers (D-54-04.a).** Bars: twoway's `histogram` with Stata's `start() bin()` or `start() width()` (only what was typed under by() binrescale).  kdensity: twoway's `kdensity` with `range(min max)` and `area()` when not a density, member `area_n` = bin width, so the page's recount keeps area = kept count times width.  normal: a `c_histogram` line (part normal: kind, width, lo, hi, wvar).  addlabels: a `c_histogram` scatter with no symbol, each bar's height as its label in `%6.4g`, black, at 12 o'clock (3 when horizontal); `pick` "0": not rows to list or select.
- TR-54-04.4 **Defaults.** ytitle the type word, xtitle the variable's label (turned under horizontal); `plotregion(margin(b=0))` (`l=0` horizontal); legend off unless plot(), addplot() or by(); Stata's entry names ("kdensity v", "normal v", the type word for the labels).
- TR-54-04.5 **Framework.** `dash__cm_o<k>`: "" retag to the command's key, "1" keep the type and add the member, "2" leave the plot as it is (`_dash_cmd_layer`, `_dash_cm_tag`).  `_dash_cmd_ride_of` writes a command layer by layer.
- TR-54-04.6 **Page.** `dash_c_histogram` (parts normal and labels), `dash_cmd_sample`, `dash_cmd_normal`; the kdensity recount reads `area_n`.

## Decisions

- D-54-04.a Layers twoway already draws stay twoway's own plots, recounted by twoway's rules; only what twoway cannot draw is a command layer.
- D-54-04.b The page's curve and labels read a frequency weight that is one variable; an expression is drawn at build and not recounted.
- D-54-04.c The labels are a page-computed layer, not `histogram, recast(scatter) mlabel(_height)`: dash's recast histogram drew no label.
- D-54-04.d A bar of no rows has no label (Stata generates no bar).

## Tests

- `test/test_cmd_forms.py` TestHistogramAndKdensity (normal curve per kind against Stata, labels, a weight), TestTheLayers `test_a_histogram_commands_layers`.
- `test/test_cmd_forms_chrome.py` `test_a_histogram_commands_layers_follow_the_kept_rows` (release tier).
- `test/test_wp54_truth.cscript` S04: Q5404-1 refusals, -2 stored form and bin line, -3 by(), horizontal, weight, bare form, -4 the framework's parts.
- Thirteen image pairs with 54-05 (`scripts/corpus/cmd_pairs.jsonl`, `docs/bugs/pairs/hi-*.png`).

## Found and fixed

- Marker labels above or below a point were drawn mirrored since WP-47 MS-15 (BUGS.md); fixed in `_apply_mlabel_opts`, seven test files' sign readings rewritten.

## Open

- Under by() with addlabels the bars' legend key is not always drawn (BUGS.md).
- A 12 o'clock label at the top of the plot region is cut by the page's edge (BUGS.md).
- Not among the output record's inputs yet (D-54-03.e).
