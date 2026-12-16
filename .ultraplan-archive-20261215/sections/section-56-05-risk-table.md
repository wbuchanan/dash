# Section 56-05: the risk table of sts graph

> Batch 56.4 · Risk: yellow · Depends on: 56-04 · Done 11dec2026 on `wp56`

## What was built (A-76, D130, US-56.2, TR-56.6)

- Stata builds the table as extra x axes (10: the header, 11 and up: a row each) on its first plot: `xaxis(1 10 11 ..)`, `maxaxes()`, `xoverhang`, and `xlabel()/xtitle()/xscale(... axis(N))` options.  `_dash_cmd_sp_ride` (dash_cmd.mata) takes every option that names an axis of 10 or more out of the command dash's parser reads and stores them with the first plot (`cm["risk"]`); `name(<g>, replace)` is removed too.
- `_dash_cmd_risk_rows` (dash_render_cmd.py) reads the rows: numbers at their times (the later rule stands; `failevents`' "(n)" labels are rules like the rest), colour and size, the row's title and the x of its right end.
- `_dash_cmd_risk_table`: under the x axis and its title, first the rows' titles, each a text on a line of its own (a blank for none), then each row's numbers as the labels of an x axis with no line or ticks, standing off upward to its title's line.  The numbers share the plot's x range, so they stay under their times on zoom and pan (D130).
- `_dash_cmd_risk_place`: a title left of the range is kept that far left of the plot region and the left border is made wide enough for the widest (Stata's plot edge 133 px of 720 where it is 68 without the table); a title inside the range (`risktable(5 15 25)`: at 3) is placed on the axis.  `_dash_side_legend_fit` counts the wider left border.
- Measured under the 26 shipped schemes (D129): the table's texts are gsize medsmall whatever the tick labels are, in the tick labels' colour, rows 1.133 of the size apart.  No scheme entry was needed.

## Tests

- `test/test_wp56_truth.cscript` S05: Q5605-1 (seven forms store Stata's plots and the rows; no plot on an axis past the second; the rows' numbers counted from the data), Q5605-2 (Stata's refusals code for code).  7 s.
- `test/test_cmd_forms.py::TestStoredPoints::test_the_risk_tables_rows_are_statas_axes`, `::test_the_risk_table_is_drawn_under_the_x_axis`.
- Pairs `scripts/corpus/tsst_pairs.jsonl`: six `sts-risk-*`, all cannot be seen (D89); trial pairs (log x axis, `tmax(20)`, legend below) the same; pages at 620 and 380 px looked at.

## Left open

- `risktable(, rowtitle(, justification(left)))`: Stata refuses it under nodraw, so dash shows Stata's message (BUGS.md, open).
- Under a filter the table is kept as built; counting it again is 56-07 (D124, BR-56.8).
