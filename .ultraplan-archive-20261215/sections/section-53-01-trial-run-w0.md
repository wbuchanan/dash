# Section 53-01: W0 and the trial runs of WP-53

> Written 08dec2026 from `section-53-00-outline.md`, after WP-52 closed at `50cfa577` (branch `wp52`, version 0.2.0, not merged to main).

> Read `index.md`, "Update of 03dec2026" and the rulings D93-D103, first.  Section 52-01's decisions D-52-01.b (one Stata at a time, through the slot), .c (a probe records an effect, not only a return code), .d (minimum spelling rule), .f (geometry as ratios) and .k (scratch copies of the renderer) bind this section as written there, with `53` for `52`.

> Part of: WP-53 (`box`, `hbox`, `pie`, `matrix`; family scheme entries) · Items: W0, T-53.1..T-53.15 · Risk: red · Batch: 53.0 · Depends on: WP-52 closed · Blocks: 53-02 .. 53-09 · Tasks: 12, 3 commits · Case-id prefix: Q5301 (no case; S00's Q5300-1 comes from the template)

## Overview

**What is missing today.** WP-53 has no truth script, no CHANGELOG heading and no working branch.  Nothing of Stata's `graph box`, `graph hbox`, `graph pie` or `graph matrix` has been measured for dash beyond the nine error lines of [S] A.9.

**What is unknown today.** The outline's design rests on these, none of them run: Stata's quartile and adjacent-value rule under each weight type (T-53.1); box, pie and matrix geometry, which lives in class files (T-53.2, .4, .5, .6, .13); the results and default texts each command leaves (T-53.3); when `half` is refused (T-53.7); how large a matrix, a pie or a box plot may be before the page is slow (T-53.8, .9); the chain from a scheme's `p#box`/`p#pie` styles to a colour (T-53.10); the words, minimum spellings and overlay refusals (T-53.11); whether a tap on a wedge, a box or an outside value reaches the page's selection (T-53.12); rows chosen under missing values and `cw` (T-53.14); and whether the pair and SVG tools read these graphs (T-53.15).

**After this section.** Branch `wp53` exists, cut from `wp52`.  W0 is committed: `test/test_wp53_truth.cscript` registered in the default certification tier, `## 0.3.0, unreleased` open in CHANGELOG.md.  The measured tables are committed fixtures written by `scripts/extract_graph_family53_truth.do`.  The answers are in `.ultraplan/research/trial-run-53.md` and, in git, `.archplan/wp53-trial-run.md` (D100's precedent); each answer that contradicts the outline or the index is a proposed amendment; the maintainer rules on them and on Q-53.1..Q-53.6 at the checkpoint, before batch 53.1.

**Commit rule.** No failing-test-first step: W0 and the trials change nothing a user sees.  Three commits: `(WP-53 W0)`, the extract script and fixtures `(WP-53 T-53)`, the trial record `(WP-53 T-53)`.

### Section decisions (binding on the executor)

- **D-53-01.a Where things live.** Throwaway scripts: `<scratch>/trial53/`.  Run folder `<T>` = `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial53/<yyyymmdd-hhmm>/`, outside the repository; WE removes it.  Committed: `test/test_wp53_truth.cscript`, `test/run_all_cscripts.do`, `CHANGELOG.md`, `scripts/extract_graph_family53_truth.do`, the fixtures of "Stata truth", `.archplan/wp53-trial-run.md`.
- **D-53-01.b The branch.** `wp53` is cut from `wp52` (`git switch -c wp53 wp52`): WP-52 is closed and is not on main, and merging is the maintainer's call.  The command that moves main later is `git fetch . wp53:main`, which carries WP-52 with it.
- **D-53-01.c A new extract script, not an edit of WP-52's.** `scripts/extract_graph_family53_truth.do` follows `scripts/extract_graph_family_truth.do` (markers in the log, a `python:` reader, `_meta`, parts chosen by `GF_ONLY`): parts `W` (words, overlays, errors), `O` (options and sub-options), `S` (box statistics), `G` (geometry), `R` (results and default texts), `M` (missing values and `cw`).  WP-52's script and fixtures are not touched.
- **D-53-01.d Candidate option names.** As D-52-01.e, from [S] A.3-A.5 and Stata's own `graph_box.sthlp`, `graph_pie.sthlp`, `graph_matrix.sthlp` and the help files they include, plus twoway's names from `test/fixtures/unknown_option_truth.json`.  Base commands: `graph box price mpg, over(rep78)`, `graph hbox price mpg, over(rep78)`, `graph pie, over(rep78)`, `graph pie price mpg weight`, `graph matrix price mpg weight`.
- **D-53-01.e Box statistics are compared to candidates, not explained.** For each data set and weight type the fixture records Stata's five numbers as drawn (read from the SVG and mapped through the value axis) beside each candidate rule's numbers (`summarize, detail`; `_pctile`; `centile`; the page's `dash_kpi_of` percentile rule through `_dash_js`) and the name of the rule that matches to a quarter pixel of the value axis (as built; the SVG's axis offset is about a tenth of a pixel), or `none`.
- **D-53-01.f Speed trials are one heavy job.** T-53.8 and T-53.9 run alone (no Stata run, no pytest beside them), one interpreter at a time; the 20-variable, 20,000-row matrix is built last and is skipped if the 16-variable one took over 60 s to build or open.
- **D-53-01.g Results format.** `.ultraplan/research/trial-run-53.md` has trial-run-52.md's parts: header, `## Environment`, `## Answers` (one row per trial T-53.1..T-53.15), `## Measured tables`, `## Proposed amendments` (numbers follow the index's last, A-50), `## Rulings asked` (Q-53.1..Q-53.6, each with what the trials found and the architect's proposal), `## Files`.

## Risk: [red] -- every later section of WP-53 codes against these answers

Risk factors and mitigation: as 52-01's (probe volume; return-code-only spellings; the runner edit; no browser window), plus: (1) the weighted quartile rule may match no candidate: recorded as `none` and put to the maintainer as Q-53.1; (2) pie paths in SVG are arcs, which `scripts/svg_truth.py` may not read: T-53.15 runs first and the part `G` reader carries its own path reader if so; (3) a large matrix page can exhaust memory: D-53-01.f.

## Dependencies

- **Depends on:** WP-52 closed (`50cfa577`).
- **Blocks:** 53-02 (T-53.10), 53-03 (T-53.1, .2, .12, .14), 53-04 (T-53.2, .3, .11, .13), 53-05 and 53-06 (T-53.4, .5, .9, .12, .14), 53-07 and 53-08 (T-53.6, .7, .8), 53-09.
- **Parallel batch:** none; 53.0 runs in the main checkout on `wp53`, no worktree.

## Evidence (read 08dec2026 at `50cfa577`)

- The runner `test/run_all_cscripts.do`: block `// 91. test_wp52_truth.cscript` is the model; `// 92. test_graph_family.cscript` is the last block before `// Summary`.  `_cert_release` holds the closed packages' truth scripts, wp52 included; wp53 joins it at WE only.
- CHANGELOG.md's newest heading is `## 0.2.0, 08dec2026`.
- Soft caps (`dash.ado`, the `warn` local): `bar_shapes:10000:1000000` alone.  The outline's TR-53.7 says WP-52 created a `matrix_panels` row; it did not (proposed amendment, 53-08 creates it).
- WP-52's fixtures and tools the trials reuse: `test/fixtures/wp52_command_words_truth.json`, `gbar_options_truth.json` (row form), `scripts/svg_truth.py` (bars and category labels by level since 52-05), `scripts/corpus/pairs.py`, `test/range_probe.py`, the T-8 harness kept at `dash-wt/_trial52/*/t8/t8_cap.py`.
- The page's statistics: `dash_kpi_moments` and `dash_kpi_of` inside `_FILTER_JS` (`dash_render_filters.py`); `dash_agg_shapes` beside them (D94).

## User stories

- **US-53-01.1** As the maintainer, I want WP-53's open questions measured on this machine before any code is written, so that no section is built on a guess.
- **US-53-01.2** As a section author, I want the truth script, the CHANGELOG heading and the measured tables in place, so that my section appends its block and reads its table.
- **US-53-01.3** As a Stata user with existing code, I want dash to take exactly the spellings and options Stata takes for `graph box`, `hbox`, `pie` and `matrix`; that starts with measuring them.

## Business requirements

- **BR-53-01.1** `test/test_wp53_truth.cscript` equals the template with `53`, runs in the default tier, and S00 passes.
- **BR-53-01.2** CHANGELOG.md has `## 0.3.0, unreleased`, `### New in WP-53` and one lead sentence.
- **BR-53-01.3** Each of T-53.1..T-53.15 has one recorded answer from a run on this machine; each answer that differs from the outline is a proposed amendment.
- **BR-53-01.4** For each of the four commands: every option Stata takes is in a committed fixture with its minimum spelling, whether it takes a value, and Stata's refusal line and return code for a wrong form.
- **BR-53-01.5** Box statistics per weight type and group size, default geometry of the four types, results left behind, and the rows chosen under missing values are in committed fixtures read from Stata's own output.
- **BR-53-01.6** No trial opens a browser window, starts a web server, changes a persistent Stata setting, or leaves a file in the repository other than those of D-53-01.a.
- **BR-53-01.7** Today's commands draw as before: `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` passes after the commits.

## Technical requirements

- **TR-53-01.1 (W0)** `sed 's/@@WP@@/53/g' test/templates/wp_truth_template.cscript > test/test_wp53_truth.cscript`; a runner block `// 93.` copied from block 91 with `wp52` -> `wp53`, placed before `// Summary`; `/opt/homebrew/bin/python3.14 scripts/cert_shards.py add test_wp53_truth.cscript`; a `// secs test_wp53_truth.cscript S00 1` line; `_cert_release` not edited.
- **TR-53-01.2 (W0)** Above `## 0.2.0, 08dec2026`: `## 0.3.0, unreleased`, `### New in WP-53`, and the sentence `Stata's graph box, graph hbox, graph pie and graph matrix, drawn by dash in saved pages and notebooks: dash box, dash hbox, dash pie, dash matrix.`
- **TR-53-01.3 (T-53.11, part W)** On `sysuse auto`: `<g> <w> ...` for `<g>` in `gr graph` and every prefix `<w>` of `box`, `hbox`, `pie`, `matrix`; the four overlay forms of 52-01 TR-52-01.6 (3) for each type; every row of [S] A.9 for these types, re-measured.  Output `test/fixtures/wp53_command_words_truth.json` (keys as `wp52_command_words_truth.json`).
- **TR-53-01.4 (part O)** D-53-01.d's candidates under D-52-01.c and .d; sub-options inside their parents (`over()`, `box()`, `marker()`, `medline()`, `medmarker()`, `cwhiskers`/`lines()`, `pie()`, `plabel()`, `ptext()`, `line()`, `diagopts()`, `maxes()`).  Output `test/fixtures/box_options_truth.json` (families `box`, `hbox`), `pie_options_truth.json`, `matrix_options_truth.json`, in `gbar_options_truth.json`'s row form.
- **TR-53-01.5 (T-53.1, part S)** Data sets: auto `price` over `rep78` (groups of 2 to 30 rows), `mpg` (ties), made groups of one and two rows, and a group with every value equal; unweighted, `[aw=weight]`, `[fw=rep78]`, `[pw=weight]`.  For each group: the SVG's box bottom, median, box top, the two whisker ends and the outside values, mapped to data units through the value axis's two outermost tick labels; the candidates of D-53-01.e.  Output `test/fixtures/box_stats_truth.json`.
- **TR-53-01.6 (T-53.2, .4, .5, .6, .13, part G)** Under `scheme(stcolor)` and `scheme(s2color)`, SVG of: box with one, two and three `over()`, two yvars, `asyvars`, `total`, `medtype(cline|line|marker)`, `cwhiskers`, `alsize(#)`, `capsize(#)`, `nooutsides`, `boxgap(#)`, `outergap(#)`; the same heads for hbox; pie in its three syntaxes, `sort`, `descending`, `missing`, `pie(1, explode)`, `plabel(_all percent)` with `gap()`, `ptext()`, `angle0(90|400)`, `noclockwise`, `by()`; matrix of 2, 3, 4, 6, 8 and 12 variables, `half`, `diagonal()`, `scale()`, `iscale()`, `maxes()`, `by()`.  Read: box rects, whisker and cap segments, median, outside markers as ratios (D-52-01.f); pie centre, radius, each slice's start and end angle, label places, legend place; matrix cell boxes, spacing, which side each axis is on, tick labels per axis, diagonal text size, marker size against the number of variables.  Output `test/fixtures/box_geometry_truth.json`, `pie_geometry_truth.json`, `matrix_layout_truth.json`.
- **TR-53-01.7 (T-53.3, part R)** `return list` after each command (with and without `over()`, `by()`), and the default value-axis title, legend labels and note, from the SVG's text runs.  Output: key `results` of `wp53_command_words_truth.json`.
- **TR-53-01.8 (T-53.7)** `graph matrix price mpg, half`; `... price mpg weight, half`; each with `diagonal(a b c)`; return codes and lines; recorded under `errors`.
- **TR-53-01.9 (T-53.14, part M)** On a copy of auto with `price` missing in five rows and `mpg` missing in five others: box and pie with two yvars, with and without `cw`, with `missing`, `allcategories`, `nofill`; the row counts behind each box and slice against hand counts (`count if`), and the `missing` category's label and place.  Output: key `missing` of `box_stats_truth.json` and of `pie_geometry_truth.json`.
- **TR-53-01.10 (T-53.15)** One `scripts/corpus/pairs.py` row per type with a stand-in dash command (`--stata-only`, then whole), and each `scripts/svg_truth.py` reader on the four SVGs against hand counts.  The answer lists, per tool, `works as is` or the function and change needed and the section that should own it.
- **TR-53-01.11 (T-53.10)** For each of the 26 shipped schemes (the names of the `dash-*.scheme` files), one SVG each of `graph bar price mpg weight length, over(foreign)`, the same as `box`, as `dot`, `graph pie price mpg weight length`, and `graph matrix price mpg`, exported with the command's `scheme()` option; the fills, strokes and line widths of the first four series, the median and whisker lines, the pie line, the matrix marker.  Beside each, the value the scheme file chain gives (read with `findfile scheme-<name>.scheme` and its `#include` chain; entries `p#bar`, `p#box`, `p#boxmark`, `p#dot`, `p#dotmark`, `p#pie`, `intensity`, the gap entries, the `matrix` entries).  Output `<T>/t10/chain.json` and a table of the entries whose drawn colour the chain does not explain.  The extract script and `scheme_truth.json` are 53-02's.
- **TR-53-01.12 (T-53.8)** `<scratch>/trial53/t8_matrix.py` under both interpreters: a Bokeh grid of k x k scatter panels on one `ColumnDataSource`, shared ranges per variable, k in 4, 8, 12, 16, 20, rows 500 and 20,000; seconds to build, seconds to serialise (`file_html`, inline), page bytes; in headless Chrome from disk (test/range_probe.py's launcher), median of three opens to the second drawn frame, and the redraw time after a box selection in one panel.  Proposed `matrix_panels` threshold by D-52-01.j's rule.
- **TR-53-01.13 (T-53.9)** The T-8 harness with `wedge` pages of 10, 100, 500, 2,000 slices and box pages (quad, two segments, median segment each) of 100, 500, 2,000, 10,000 boxes: median open time, both Bokeh versions.
- **TR-53-01.14 (T-53.12)** `<scratch>/trial53/t12_tap.py` under both interpreters: a page with a scatter of auto on a source S and (1) five wedges, (2) five box quads, each on its own source with the `<prefix>_bin_rows` column and the `_dash_bin_raw` attribute as T-6 used them, plus (3) outside-value markers drawn from a view of S; a `TapTool`.  Real clicks through CDP: at a wedge's mid-radius, a box's centre, an outside marker; then a box-select drag over two wedges and two boxes.  Read back each source's `selected.indices` and the scatter's non-selected alpha; console errors.
- **TR-53-01.15** After the last commit: `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14`, `scripts/cert_shards.py check`, S00 through the slot.

## Boundaries

- No edit to `dash.ado`, `_dash_graph.ado`, any `.mata`, `dash_render.py` or a part, `tables/*`, `scripts/gen_tables.py`, `dash_magic.py`, help, `dash.pkg`, `scripts/corpus/*`, `scripts/svg_truth.py`, `scripts/extract_scheme_truth.py` or a scheme file: the trials report what must change.
- No new pytest file and no edit to one.  No test of a document, list, count or source text (U-2).
- Nothing for the served application.  No web server; headless Chrome from disk only; nothing under `/`.
- No pystata, no notebook, no pip.  No whole-suite run.  No `set scheme`, no `graph set`, nothing set permanently.
- Banned topics (index R14).  Lower case only.

## Stata truth

- Script: `scripts/extract_graph_family53_truth.do`, parts `W O S G` by `GF_ONLY` (as built: the results of part R are in W, the missing-value probes of part M in S and G).
- Fixtures (`git add -f`): `test/fixtures/wp53_command_words_truth.json`, `box_options_truth.json`, `pie_options_truth.json`, `matrix_options_truth.json`, `box_stats_truth.json`, `box_geometry_truth.json`, `pie_geometry_truth.json`, `matrix_layout_truth.json`.
- Run: a driver `<T>/gf/run_gf.do` (`global dash_nobrowser 1`, `adopath ++ "<repo>"`, `do "<repo>/scripts/extract_graph_family53_truth.do"`), then `GF_ONLY=<part> sh scripts/stata_slot.sh <T>/gf <T>/gf/run_gf.do` per part.

## Test plan

| What | How | Tier |
|---|---|---|
| today's commands unchanged | `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` after the commits | none (the output record) |
| registration and shards | `/opt/homebrew/bin/python3.14 scripts/cert_shards.py check` | none |
| S00 | cscript Q5300-1 via `stata_slot.sh` | cert (default) |
| the trials | Stata batch through the slot; throwaway Python and headless Chrome | none |

No test is added to the everyday run.  The fixtures are first named in a test by the sections whose graphs they hold to Stata's answers (53-02 to 53-08).

Acceptance criteria:
- **AC-53-01.1** The record check passes; `cert_shards.py check` exits 0; S00's log ends `test_wp53_truth: ALL CHECKS PASSED`.
- **AC-53-01.2** The eight fixtures exist with complete `_meta`; every option of [S] A.3-A.5 is in `options`, `subopts` or `refused` of its family.
- **AC-53-01.3** trial-run-53.md's Answers table has fifteen rows, each with an Observed value; every `differs` names an amendment; Q-53.1..Q-53.6 each carry what the trials found.
- **AC-53-01.4** `git status --short` after the last commit shows only the untracked plan folder.

## Tasks

```xml
<task type="auto" id="53-01-01">
  <name>Cut the branch and record the base</name>
  <files>none</files>
  <action>git switch -c wp53 wp52; record the sha; check free disk (stop under 20 GB) and that no Stata or pytest run is live; create the run folder with sub-folders gf t8 t9 t10 t12 t15.</action>
  <verify>git branch --show-current prints wp53; the folder exists.</verify>
  <done>The branch and the run folder existed.</done>
</task>
<task type="auto" id="53-01-02">
  <name>Create and register the truth script; open 0.3.0</name>
  <files>test/test_wp53_truth.cscript, test/run_all_cscripts.do, CHANGELOG.md</files>
  <action>TR-53-01.1 and TR-53-01.2.  Run S00 through the slot.  Commit "Add the WP-53 truth script and open 0.3.0 in the changelog (WP-53 W0)".</action>
  <verify>cert_shards.py check exits 0; the S00 log ends ALL CHECKS PASSED; the commit message holds no tooling or vendor name.</verify>
  <done>W0 was committed.</done>
</task>
<task type="auto" id="53-01-03">
  <name>Tools on the four types (T-53.15)</name>
  <files>none (run folder)</files>
  <action>TR-53-01.10, first, because parts S and G depend on what the readers return.</action>
  <verify>t15/answer.txt names each tool with "works as is" or the change needed.</verify>
  <done>The tools' reach was recorded.</done>
</task>
<task type="auto" id="53-01-04">
  <name>Write the extract script: words, results, errors (parts W, R; T-53.3, .7, .11)</name>
  <files>scripts/extract_graph_family53_truth.do, test/fixtures/wp53_command_words_truth.json</files>
  <action>TR-53-01.3, .7, .8.</action>
  <verify>The fixture holds type_words for four types, overlay rows, errors (the half rows among them) and results.</verify>
  <done>Words, refusals and results were measured.</done>
</task>
<task type="auto" id="53-01-05">
  <name>Options (part O)</name>
  <files>scripts/extract_graph_family53_truth.do, test/fixtures/box_options_truth.json, pie_options_truth.json, matrix_options_truth.json</files>
  <action>TR-53-01.4.  Print progress every 200 probes; every probe capture noisily with nodraw where no SVG is needed.</action>
  <verify>AC-53-01.2's option clause.</verify>
  <done>The option tables were measured.</done>
</task>
<task type="auto" id="53-01-06">
  <name>Box statistics and missing values (parts S, M; T-53.1, .14)</name>
  <files>scripts/extract_graph_family53_truth.do, test/fixtures/box_stats_truth.json</files>
  <action>TR-53-01.5 and TR-53-01.9 under D-53-01.e.</action>
  <verify>Every group row names the matching rule or "none"; the missing rows equal the hand counts or say how they differ.</verify>
  <done>The quartile and adjacent-value rule was recorded per weight type.</done>
</task>
<task type="auto" id="53-01-07">
  <name>Geometry (part G; T-53.2, .4, .5, .6, .13)</name>
  <files>scripts/extract_graph_family53_truth.do, test/fixtures/box_geometry_truth.json, pie_geometry_truth.json, matrix_layout_truth.json</files>
  <action>TR-53-01.6.  Commit the script and the eight fixtures: "Measure graph box, hbox, pie and matrix: words, options, statistics and geometry (WP-53 T-53)".</action>
  <verify>Each fixture has both schemes; git add -f took the JSON files.</verify>
  <done>The geometry was measured and the fixtures committed.</done>
</task>
<task type="auto" id="53-01-08">
  <name>Scheme chain (T-53.10)</name>
  <files>none (run folder)</files>
  <action>TR-53-01.11.</action>
  <verify>t10/chain.json holds 26 schemes by five graphs.</verify>
  <done>The chain was checked against Stata's drawn colours.</done>
</task>
<task type="auto" id="53-01-09">
  <name>Click and hover (T-53.12)</name>
  <files>none (run folder)</files>
  <action>TR-53-01.14, both interpreters.</action>
  <verify>t12/answer.txt states tap and box select per shape and Bokeh version, and the console error count.</verify>
  <done>The selection routes were recorded.</done>
</task>
<task type="auto" id="53-01-10">
  <name>Speed (T-53.8, T-53.9)</name>
  <files>none (run folder)</files>
  <action>TR-53-01.12 and .13 under D-53-01.f.</action>
  <verify>t8/matrix.json and t9/cap.json hold a median per case and Bokeh version.</verify>
  <done>The thresholds were proposed from measurements.</done>
</task>
<task type="auto" id="53-01-11">
  <name>Write the trial record</name>
  <files>.ultraplan/research/trial-run-53.md, .archplan/wp53-trial-run.md</files>
  <action>D-53-01.g.  Commit the copy under .archplan: "Record WP-53's trial run (WP-53 T-53)".  Run TR-53-01.15.  Re-index the code graph.</action>
  <verify>AC-53-01.1, .3, .4.</verify>
  <done>The record was written and the checks passed.</done>
</task>
<task type="checkpoint" id="53-01-12">
  <name>Maintainer checkpoint</name>
  <files>.ultraplan/sections/index.md</files>
  <action>Put the proposed amendments and Q-53.1..Q-53.6 to the maintainer with what the trials found; write the rulings into the index and the trial record.  Batch 53.1 (53-02 scheme entries, 53-03 box engine) does not start before.</action>
  <verify>Every amendment and question carries a ruling.</verify>
  <done>The maintainer had ruled.</done>
</task>
```

## Notes

- To confirm at execution: the help files `graph box`, `graph pie` and `graph matrix` include; whether `scripts/svg_truth.py` reads SVG arc paths; the T-8 harness's page-ready rule.
- Deferred until the served application returns: every served half the outline lists.
