# Section 56-04: sts graph with bands and marks

> Batch 56.3 · Risk: yellow · Depends on: 56-02 (the stored-points route) · Done 11dec2026 on `wp56`

## What was built

- `dash sts graph` and `dash sts` (rows `sts graph` / `sts` in `tables/first_words.tsv`, keys `c_sts_graph`, `c_sts`): Stata's own command through `_dash_cmd_stata_points` (A-75).  `dash sts <subcommand>` (list, test, generate) is refused, r(198).
- Stata's `{ch_endash}` / `{ch_emdash}` codes in a graph's command are written as characters.
- `"scheme p#*.15"` colours (the bands of `ci`) are written as the page scheme's colour of plot # before any pass reads the options (`_dash_cmd_scheme_colours`, called where the renderer makes its mapper).
- Marker labels stored with the points are drawn for scatter and connected plots, whatever Stata's own `mlabel()` names (`atrisk`, `lost`, `enter`, `censored(number)`).
- A stored row with no value still widens the x scale (`hazard`: 101 times, 71 estimates).
- A graph of panels is graph combine's only when its command begins with `combine` (Stata can report a by() graph's family as combine after a combined graph was drawn).

## Tests

- `test/test_wp56_truth.cscript` S04: Q5604-1 (16 forms store Stata's plots; no character code in a title; at-risk labels; `r(bwidth)`), Q5604-2 (refusals, short words, other subcommands, data not st).
- `test/test_cmd_forms.py::TestStoredPoints::test_a_layer_s_marker_labels_are_statas`, `::test_sts_graph_s_band_colour_and_scale_are_statas`.
- Pairs `scripts/corpus/tsst_pairs.jsonl`: 26 `sts-*`; 23 cannot be seen (D89).

## Left open

- (Fixed 11dec2026: a title wider than the plot narrows a legend beside it, `_dash_side_legend_fit`; the legend of `sts graph, by() ci` matches.)
- (Done 11dec2026: `risktable`, section 56-05.)
- T-56.12: stored rows are one a subject, not one a step (2,000,080 rows at 100,000 subjects in 20 groups); to be settled with 56-07, where dash counts the curves itself.
- A graph with a `scheme()` of its own takes the page scheme's colour for `scheme p#` bands.
