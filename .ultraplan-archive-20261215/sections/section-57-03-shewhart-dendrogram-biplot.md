# Section 57-03: shewhart, cluster dendrogram and biplot

Batch 57.2.  Depends on 57-02 (the route's fixes; `cluster dendrogram`, `cluster tree` and `biplot` were entered there as proving commands).  Blocks 57-08 (shewhart's two panels are counted again there, D132) and 57-09.

## Overview
`dash shewhart` is landed, and `dash cluster dendrogram` (also `cluster tree`) and `dash biplot` are finished: every form Stata draws for the three is drawn from Stata's own plots (A-81, D133).  Stata computes, dash draws.  The batch opens with the six differences batch 57.1 left open in BUGS.md, on the user's word of 12dec2026 ("Continue with Batch 57.2 after fixing the open issues").

## User stories
- A quality engineer types `dash shewhart x1-x5` and gets Stata's two control charts, the X-bar chart over the R chart, as one page.
- A user who has run `cluster wardslinkage` types `dash cluster dendrogram, cutnumber(8) showcount` and gets Stata's tree, its leaves labelled as Stata labels them.
- A user types `dash biplot price mpg weight, std` and gets Stata's biplot: each variable's name beyond its arrow's head, each observation's label at its point.

## Business requirements
- BR-57.3.1: each command is Stata's own: its printed output, r() and refusals are Stata's (measured, `test/fixtures/mvqc_cases_truth.json`: `biplot` of one variable 102, `biplot ... , by()` 191, `biplot ... || ...` and `addplot()` 198, `cluster dendrogram` with no cluster analysis 198).
- BR-57.3.2: every form Stata draws is drawn (D133): shewhart's `mean()`/`std()` forms; the dendrogram's `cutnumber()`, `cutvalue()`, `showcount`, `horizontal`, `labels()`, `quick`, `if`; biplot's `alpha()`, `dim()`, `std`, `mahalanobis`, `stretch()`, `negcol`, `rowlabel()`, `rowover()`, `separate`, `table`, `norow`/`nocolumn` and `nograph` (draws nothing, r() Stata's).
- BR-57.3.3: under a filter the three graphs are kept as drawn and marked (D123); shewhart's panels are counted again in 57-08 (D132); biplot and dendrogram stay kept and marked (D132).
- BR-57.3.4: words as measured (A-85): `shewhart` and `biplot` whole only; `cluster dendrogram` from `cluster dend`, `cluster tree` from `cluster tr`; the first word `cluster` whole.

## Technical requirements
- TR-57.3.1: `shewhart` is a row of `tables/first_words.tsv` with its own key `c_shewhart`, a program `_dash_cmd_k_c_shewhart` on the stored-points route, the `_dc_own` list, `_DASH_CMD_KEYS` and `_DASH_CMD_DATA_KEYS`, `test/program_coverage_map.py` (TR-57.2.7).
- TR-57.3.2: shewhart's graph is a combined graph of two panels in one column (`combine <g1> <g2>, cols(1)`), read onto the panel grid as avplots' is; each panel keeps its own second-axis labels (the limits), which must not overlap.
- TR-57.3.3: a biplot `separate` is a combined graph of two panels; `negcol` adds a third plot; both are read by the route as built.
- TR-57.3.4: a dendrogram `horizontal` swaps the roles of the axes: the labels are the y axis's, and `yscale(lstyle(none))` and `plotregion(margin(l=0))` are honoured as their x forms are.
- TR-57.3.5: GitNexus impact is run before each function is edited; `_dash_cmd_stata_points` is CRITICAL and is reported.

## Tasks
1. T0: the six open entries of batch 57.1 (BUGS.md): a regression test seen failing, the fix, the entry closed with its resolution.
2. T1: `shewhart`'s row, program, keys and coverage entry (TR-57.3.1); run `scripts/gen_tables.py`.
3. T2: truth block S03 in `test/test_wp57_truth.cscript`: Q5703-1 each measured S case of the three commands stores Stata's plot types and points (`cert_stored`); Q5703-2 r() as Stata leaves it and `nograph`; Q5703-3 refusals code for code and shortened words.
4. T3: keyed image pairs for the three commands' forms added to `scripts/corpus/mvqc_pairs.jsonl`; every difference outside D88/D89 fixed, or logged in BUGS.md with its measure (D90, D133).
5. T4: CHANGELOG under 0.7.0; this file's As built; index, STATE.

## Test plan
- Certification: `test/test_wp57_truth.cscript` S03, run whole; `test_wp55_truth.cscript` and `test_wp56_truth.cscript` whole after any change to the route; `test_program_coverage.cscript`.
- Python: `test/test_cmd_forms.py` (stored layers: labels at Stata's clock places, a stored matrix), `test/test_dash_magic_rewrite.py`, `test/test_tables_generated.py`, the help tests if `dash.sthlp` changes.
- Pictures: the pair tool on the new rows; a page looked at headless at a width other than the graph's own.
- Not run unless asked: the full suites, the notebook tier, the output record.

## As built
Done 12dec2026 on `wp57` at `a2500d15` (after `e5f6f64e`, the fixes of 57-02's six open differences).

- `dash shewhart`: a row of `tables/first_words.tsv`, `_dash_cmd_k_c_shewhart` (`_dash_cmd_stata_points "shewhart" ""`), `c_shewhart` in the key lists.  Stata's graph is a graph combine of two graphs in one column, each an rline of the limits on both y axes and a scatter.  `_dash_cmd_sp_panel` now (a) writes a rule that names `axis(2)` as the panel's `g_<name>2`, (b) reads the graph's options from every plot's parentheses (shewhart writes `ylabel(, angle(vertical))` in the second plot's), (c) joins a later value-less copy of an axis rule's suboptions, and knows `ytick`, `xtick`, `ymlabel`, `xmlabel`, `ymtick`, `xmtick`.
- `cluster dendrogram`, `cluster tree`: all measured forms draw (cutnumber, cutvalue, showcount, horizontal, labels(), if, quick).  showcount's two-line labels needed `_dash_parse_axis_label_opt` to read a label of quoted strings as lines.
- `biplot`: all measured forms draw (std, alpha, dim, mahalanobis, negcol, rowlabel, rowover, separate, stretch, table; nograph draws nothing and leaves r()).  negcol needed pstyle(p#arrow) as a style number and a stored layer's key by its own type; separate needed the grid to drop an aspectratio() every panel holds.
- A y axis's upright tick labels: BokehJS anchors a label at a numeric angle by one end; the page script `dash_axis_label_mid` (`_dash_axis_label_mid_hook`) centres it.  s2color's default y labels are upright, so most s2color pages gain the script.
- Tests: truth S03 (24 cases, r(), refusals, shortened words); `test_y2_title_place.py::TestUprightTickLabels`; `test_axis_label_grammar.py` (quoted parts); `test_ci_plot_index.py` (p#arrow); `test_cmd_forms.py` (arrow key); `test_panel_grid.py` (grid of shaped graphs).  `test_saved_stale_cue.py::test_the_tag_of_each_kind` had failed since `11a45af7` (an empty plot's key renderer): the test now skips key renderers.  `refusal_line_truth.json`'s "Also:" line is the 255 characters the log holds, so a new command past that point no longer changes it.
- Pairs: 12 rows for the three commands and 2 control rows (ctl-y2-vertical, ctl-p1arrow) in `scripts/corpus/mvqc_pairs.jsonl` (44 rows), all inside D89.
- Left open (BUGS.md): a marker or arrow label that runs past the plot region's edge is cut there.
- Not run: the full suites, the notebook tier, the output record.
