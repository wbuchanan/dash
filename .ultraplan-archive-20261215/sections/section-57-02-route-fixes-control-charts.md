# Section 57-02: The route's fixes; the control charts, serrbar, cusum and screeplot

Batch 57.1.  Depends on 57-01 (rulings of 12dec2026: A-81 to A-86, D132, D133).  Blocks 57-03 to 57-09.

## Overview
The seven causes for which WP-55's stored-points route refuses 71 of the 134 drawing cases of the trial run are fixed (A-82), and the seven commands that already draw like Stata's graphs are landed as commands: `dash cchart`, `pchart`, `rchart`, `xchart`, `serrbar`, `cusum`, `screeplot` (also `scree`).  Stata computes, dash draws (A-81).

## User stories
- A quality engineer types `dash pchart rejects day ssize` and gets Stata's p chart as an interactive page, with the limits labelled on the second axis.
- A user who has fitted `pca` types `dash screeplot, mean ci` and gets Stata's scree plot with its mean line and band.
- A user types `dash serrbar mean se x, scale(2)` or `dash cusum foreign weight` and gets Stata's graph, with Stata's printed results and r() left as Stata leaves them.

## Business requirements
- BR-57.2.1: each command is Stata's own: its printed output, r(), `generate()` and refusals are Stata's (A-84: `cchart ... if` 101, `pchart, generate()` 198, a variable that is not 0/1 for `cusum` 459).
- BR-57.2.2: every form Stata draws is drawn (D133); none is refused by dash for a cause of dash's own.
- BR-57.2.3: under a filter the seven graphs are kept as drawn and marked in this section; the control charts, `serrbar` and `cusum` are counted again in 57-08 (D132).
- BR-57.2.4: words as measured (A-85): each command whole only; `scree` is taken as `screeplot`.

## Technical requirements
- TR-57.2.1 (`_dash_cmd.ado`, `_dash_cmd_stata_points`): a command whose graph is asked for by an option that takes the graph's options (`graph()`, `graphbounds()`) has `nodraw` and `name()` written inside that option, and the bare option becomes the option with parentheses.  A flag of the route names the option.  Proved here on `power onemean 0 1, n(10(10)50) graph`; the four commands land in 57-06.
- TR-57.2.2: a stored plot of paired coordinates (`pcspike`, `pcarrow`, and by the same rule `pccapsym`, `pcbarrow`, `pci`-drawn rows) is read with its four variables and written as a paired-coordinate layer.  Proved here on `cluster dendrogram` and `biplot`; the commands land in 57-03.
- TR-57.2.3: an axis label rule that holds a value with two quoted texts (`xlabel(516.68 "{&lambda}{sub:BIC}" "")`) is read: the texts are the label's lines.  Proved on `bicplot`; lands in 57-07.
- TR-57.2.4: an option of the command that twoway also has a rule for (`metric()` of `meta funnelplot`) is passed to the command untouched.  Proved on `meta funnelplot`; lands in 57-05.
- TR-57.2.5: the cause of "invalid graph name" for `coefpath` and `cvplot` is found (not found in the trial run) and fixed; a regression test first.  Lands in 57-07.
- TR-57.2.6: a graph of the matrix family left by a route command is drawn through WP-53's `dash matrix` drawing.  Proved on `loadingplot, components(3)`; lands in 57-04.
- TR-57.2.7: a new route command is a row in `tables/first_words.tsv`, `scripts/gen_tables.py`, a program and the `_dc_own` list in `_dash_cmd.ado`, `_DASH_CMD_KEYS` (and `_DASH_CMD_DATA_KEYS`) in `dash_render_cmd.py`, `test/program_coverage_map.py`.
- TR-57.2.8: GitNexus impact is run before each function is edited; `_dash_cmd_stata_points` and the renderer's stored-layer functions are expected HIGH and are reported.

## Tasks
1. T1: the seven commands' table rows, programs and keys (TR-57.2.7); truth block S02 in `test/test_wp57_truth.cscript` from `test/fixtures/mvqc_cases_truth.json`: Q5702-1 each case stores Stata's plot types and points; Q5702-2 r() and `generate()` as Stata leaves them, nothing left behind; Q5702-3 refusals code for code and shortened words refused.
2. T2: TR-57.2.1 with its test (the truth block's power case draws; the commands stay unlisted until 57-06).
3. T3: TR-57.2.2 with its test.
4. T4: TR-57.2.3 and TR-57.2.4 with their tests.
5. T5: TR-57.2.5: diagnose, log in BUGS.md, test seen failing, fix.
6. T6: TR-57.2.6 with its test.
7. T7: keyed image pairs for the seven commands (`scripts/corpus/mvqc_pairs.jsonl`; a pair for a command with no colour option of its own measures `plotregion(lcolor(magenta))`); every difference outside D88/D89 fixed or logged in BUGS.md (D90, D133).
8. T8: CHANGELOG under 0.7.0; the section file's As built; index, STATE.

## Test plan
- Certification: `test/test_wp57_truth.cscript` S02 (three checks above), run whole.
- Python: `test/test_cmd_forms.py` TestStoredPoints extended (paired-coordinate layers; a two-text label; the matrix family) by rewriting existing rows where the behaviour is extended, one row a behaviour; the model tests only of graphs and estimates.
- Pairs: the seven commands, whole image; pages looked at at a width other than the graph's own.
- Not run unless asked: the whole suites, the notebook tier, the output record.

## Done when
The seven commands draw every form of the trial run's cases; the trial's 71 refused cases draw through a scratch word (their commands land in 57-03 to 57-07); S02 passes whole; pairs within D89 or logged.

## Risks
- The route's entry function is used by every WP-55 and WP-56 command: the truth scripts of WP-55 and WP-56 are run whole after the route changes.
- The cause of the `coefpath` refusal is unknown: time-boxed; if it is Stata's own naming of the graph, the route names the graph another way.

## As built (12dec2026)

Batch 57.1 (57-02) done 12dec2026 on `wp57` at `2b71448c`: `dash cchart`, `pchart`, `rchart`, `xchart`, `serrbar`, `cusum`, `screeplot` (`scree`) on the route; six of the route's seven refusals fixed (graph()/graphbounds() hold nodraw and name(): flags ingraph, inbounds; paired-coordinate plots stored with x2; meta funnelplot's plot types; name(<name>,); a label rule of one empty text; contours()); the commands the fixes are proved on are entered early (`biplot`, `cluster dendrogram`, `cluster tree`, `meta funnelplot`, `power`, `ciwidth`, `gsdesign`, `gsbounds`, `coefpath`, `cvplot`, `bicplot`, `loadingplot`, `scoreplot`) and finished in 57-03 to 57-07.  NOT built: TR-57.2.6, a graph matrix on the route (loadingplot/scoreplot of three components), left to 57-04.  Truth S02 (Q5702-2 to -4) passes; WP-55 and WP-56 truth scripts pass whole; 18 pairs of the seven commands inside D89.  Open in BUGS.md (six): xlabel("") refused by dash's own twoway; {txt:}/{res:}/{bind:} drawn as typed; gsdesign's legend; biplot's arrow labels and key; the dendrogram's bottom margin; the matrix form.  Suites not run.  Next: batch 57.2 (57-03: `shewhart`, `cluster dendrogram`, `biplot`).

Differences from the plan: the proving commands are entered as commands (a route fix needs a command to be tested through); `dash screeplot || ...` is refused by dash's own rule, r(198), where Stata's code is r(111); the test of cusum runs on a variable with no ties and both runs are seeded (Stata's cusum moves each x by a random amount).

## Lessons

- Stata's cusum jitters x at random: seed both runs (`cert_stored` now does).
- `xlabel("")` is taken by twoway: no ticks, no labels; with add, nothing.
- A command that draws by graph() takes nodraw and name() only inside it; graphdimension() then names the graphs <name>1, <name>2.
- A pcarrow plot's object holds yvar, xvar, y2var, x2var and lvar.
- meta funnelplot's graph command names plot types of its own (meta_funnel, meta_scatter, meta_effect); the objects are rline/rarea, scatter and line.
- dash refuses `twoway` after dash in a probe: type the plot type.
- A key table row needs a key of its own: a second name of a command (scree) is a second key and program.
