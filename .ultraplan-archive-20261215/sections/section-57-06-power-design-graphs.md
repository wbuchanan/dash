# Section 57-06: the power, precision and group-sequential graphs (batch 57.5)

## Overview

`dash power ..., graph`, `dash ciwidth ..., graph`, `dash gsdesign ...,
graphbounds` and `dash gsbounds, graphbounds` run Stata's own command and
draw its graph from Stata's points on the stored-points route of WP-55
(`_dash_cmd_stata_points`).  The four commands were entered in 57-02 as
proving commands (the graph's own options pass inside `graph()` or
`graphbounds()`); this section certifies every measured form and fixes
what is drawn differently.  Accepted proposal A-86; rules D117 (without
its graph option a command draws nothing and Stata's output is left),
D133 (every graph Stata produces is produced by dash wherever Bokeh can
draw it; a difference seen is fixed) and D134.

## Ruling D134 (Q-57.3, 12dec2026)

"Marked like other kept graphs": under a filter these graphs are kept as
drawn, with the status line and the mark every kept graph has (D123).
They come from no data set, so nothing is counted again.

## Risk: [yellow] - several graphs from one command (graphdimension()); by() from bydimension(); region plots of the boundaries

## Dependencies

- Depends on: 57-02 (the route's fixes: nodraw and name() inside graph()/graphbounds())
- Blocks: 57-08 (none of these is counted again, D132), 57-09
- Batch: 57.5

## User stories

- I type `dash power twomeans 0 (0.5 1), n(20(10)60) graph` and get
  Stata's power curves as an interactive page, one line a combination of
  the other parameters, with Stata's titles, legend and note.
- I type `dash gsdesign onemean 0 0.5, graphbounds` and get the stopping
  boundaries: the regions, the boundary lines and the points at each look.
- With `graph(graphdimension())` I get the several graphs Stata draws.
- Under a page filter the graph stays as drawn and is marked as kept.

## Business requirements

- BR-57.6.1 Every measured form that Stata draws is drawn (test/fixtures/mvqc_cases_truth.json: power 15 forms, ciwidth 2, gsdesign 6, gsbounds 3, and the shortened option words `gr`, `grap`, `graphb`, `graphbound`); none is refused that Stata takes.
- BR-57.6.2 Without `graph` or `graphbounds` nothing is drawn and Stata's output and r() are left (D117).
- BR-57.6.3 Stata's refusals are dash's, code for code: `power ..., g` r(198); `gsdesign ..., graph` r(198); `||` after the command r(198); an unknown option.
- BR-57.6.4 `graph(name())` and `graphbounds(name())` name the graph; `graph(graphdimension())` gives graphs `<name>1`, `<name>2`, ... (as D119 ruled for marginsplot).
- BR-57.6.5 Under a filter the graph is kept and marked (D134), its status line in words true of a graph that comes from no data.
- BR-57.6.6 A drawn difference from Stata is measured with a whole-image pair (D90) and fixed, or closed under D88/D89, or logged open in BUGS.md.
- BR-57.6.7 Stata's printed table and r() are what the command leaves under Stata (r(pss_table) and the scalars).

## Technical requirements

- TR-57.6.1 No new table rows: `power`, `ciwidth`, `gsdesign`, `gsbounds` are rows of tables/first_words.tsv with programs `_dash_cmd_k_c_<word>` (57-02).
- TR-57.6.2 `graphdimension()`: the route reads every graph Stata made (`_mp_1`, `_mp_2`, ...) and registers each (BR-57.6.4).
- TR-57.6.3 `bydimension()`: Stata's by() graph is read on the panel route as a by() graph.
- TR-57.6.4 `graph(horizontal)`, `xdimension()`, `ydimension()`, `recast()`, `legend(off)`, `title()` inside `graph()`: read from the stored graph; nothing of dash's own parses power's dimensions.
- TR-57.6.5 The boundary graph's `rarea` regions with their colours and legend keys, `connected` boundaries, `scatter` points and their labels.
- TR-57.6.6 The status line of a kept graph of these four commands does not say it was drawn from a fitted model or from the data's rows; it says the graph was computed by Stata when the page was built.

## Test plan

- Truth block S06 of test/test_wp57_truth.cscript (data: none):
  - Q5706-1: each drawn form through `cert_stored` (plot count, types, points, a text the graph holds).
  - Q5706-2: graphdimension() registers its graphs; name() inside the option names the graph; without the graph option nothing is registered and r() is Stata's.
  - Q5706-3: refusals code for code, and the option words.
- Python: one renderer test for the status line of these keys under a filter (test_cmd_forms.py), extended from the existing kept-graph test.
- Pairs: one row per drawn form in scripts/corpus/mvqc_pairs.jsonl; each picture looked at.
- Covering checks: the Python test files touched; WP-57 truth whole; WP-55/56 truth whole if the route changes; program coverage; option validation; shard check.

## Tasks

1. Run the 26 drawn forms on the route; list what is refused or drawn differently (pairs).
2. Fix each difference, test first.
3. Status line under a filter (D134).
4. Truth block S06, pair rows, covering checks.
5. Commit on wp57; records (As built here, index, STATE, MEMORY); incremental re-index.

## As built

Done 12dec2026 at 41e55edc on wp57.

- No new command: the four were entered in 57-02. Every measured form draws: 24 single-graph pairs, all "cannot be seen (D89)" after two fixes, each picture looked at; truth block S06 (Q5706-1 30 forms by cert_stored, Q5706-2 graphdimension()/name() inside the option/no graph without the option/r(power) left, Q5706-3 nine refusals), 15 s.
- cert_points takes the global cert_pt_inside (the command's own option word as typed): nodraw and name() go inside it for Stata's run.
- D134 built: c_power, c_ciwidth, c_gsdesign, c_gsbounds joined _DASH_CMD_DATA_KEYS, so a kept graph's line is "computed by Stata when the page was built" (test_cmd_forms.py::TestStoredPoints::test_a_power_or_design_graph_is_kept_and_marked).
- Fixed (BUGS.md, tests seen failing first): a Line glyph of width zero was painted as a hairline (gsdesign's regions are rarea ..., lwidth(0)): _dash_unpaint_zero_lines; a legend title's side room of 2.2 relative units (power's bydimension() panels were 33 px wide): _DASH_LEGEND_TITLE_SIDE_RS.
- test_option_validation.py's aspectratio() check pinned the rule before db313a1c; flipped to the measured one.
- Left as documented limits (noted by dash, pinned by tests): the italic t of "{it:t} test" and a raised or lowered run with no Unicode form ({sub:a}, {sub:width}) are drawn plain.
- Seen and within D89: titles 6 to 8 px low over a two-line subtitle; power-bydim panels 13 px wide (Stata estimates the legend title's {&mu}{sub:2} wider).
- Not run: full suites, notebook tier, output record; baselines not re-taken. Not measured: a framed legend title's side room.
- Lessons: the registry holds 100 graphs, so a truth block of many cert_stored cases starts with dash clear; graph export needs the graph drawn (no nodraw) in batch mode; a browser paints a zero-width canvas line.

