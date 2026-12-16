# Section 56-06: the other survival and epidemiology graphs

> Batch 56.5 · Risk: green · Depends on: 56-02 (the route) · Done 11dec2026 on `wp56`

## What was built (A-74, A-78, A-79, D127, D128)

- Twelve rows in `tables/first_words.tsv` (keys `c_ltable`, `c_stcurve`, `c_stphplot`, `c_stcoxkm`, `c_stintphplot`, `c_stintcoxnp`, `c_estat_gofplot`, `c_estat_phtest` (`estat pht`), `c_tabodds`, `c_strate`, `c_stci`, `c_pkexamine`), written into `dash_parse.mata` and `dash_magic.py` by `scripts/gen_tables.py`; a program each in `_dash_cmd.ado`, Stata's own command through `_dash_cmd_stata_points`.
- Flags of the route: `graph` (ltable, strate, stci, pkexamine), `graph ciplot` (tabodds draws with either), `plotvar` (estat phtest draws with `plot(<variable>)` only, and its `plot()` is never read as a plot to add).  Without the option Stata's output prints, r() is Stata's, nothing is drawn (D127).
- Graphs from the data (status line "computed by Stata when the page was built"): all but `stcurve`, `estat gofplot`, `estat phtest`, which are a fitted model's.
- Nothing else was needed: the forms the trial run found refused (`estat gofplot`, `estat phtest, plot()`) or with no page (`stcurve`) draw on the route as 56-02 to 56-04 left it.

## Tests

- `test/test_wp56_truth.cscript` S06 (13 s): Q5606-1 (36 forms over seven data sets store Stata's plots with Stata's points; data and graphs in memory unchanged), Q5606-2 (Stata's refusals code for code, among them `ltable, graph hazard`, `stci, graph`, `tabodds, or graph`; forms without the graph option; short words; data not st: 119).
- Pairs `scripts/corpus/tsst_pairs.jsonl`: 36 new, all cannot be seen (D89); every picture looked at whole.

## Left open

- Nothing found.  Help, gallery and guide entries: 56-08.
