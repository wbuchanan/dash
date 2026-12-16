# Section 54-01: W0 and the trial runs of WP-54

> Written 10dec2026 from `section-54-00-outline.md`, after WP-53 closed at `bc5201ee` (branch `wp53`, version 0.3.0, not merged to main; the closing suites were not run).

> Read `index.md`, "Phase 4 review" (P4-5, P4-6, P4-7, A-11, A-14) and "Update of 03dec2026" (A-25 to A-36), first.  Section 52-01's decisions D-52-01.b (one Stata at a time, through the slot), .c (a probe records an effect, not only a return code), .d (minimum spelling rule), .f (geometry as ratios) and .k (scratch copies of the renderer) bind this section as written there, with `54` for `52`.

> Part of: WP-54 (command forms of `histogram`, `kdensity`, `lowess`, `lpoly`; twelve distribution commands) · Items: W0, T-54.1..T-54.12 · Risk: red · Batch: 54.0 · Depends on: WP-53 closed · Blocks: 54-02 .. 54-12 · Tasks: 12, 3 commits · Case-id prefix: Q5401 (no case; S00's Q5400-1 comes from the template)

## Overview

**What is missing today.** WP-54 has no truth script, no CHANGELOG heading and no working branch.  `dash qnorm mpg` is refused as not a recognized plot type; `dash histogram mpg, normal` is refused because `normal` is not an option of twoway's histogram.

**What is unknown today.** The outline's design rests on these, none of them run: which options of the four commands twoway's type of the same name refuses (T-54.1); the twoway call each of the sixteen commands ends in, which [S] B took from the ado text (T-54.2); whether one plot of a command key can draw several layers through the existing mappers (T-54.3); how each bare command differs from today's dash picture (T-54.4); the heights of the histogram's overlays (T-54.5); the results and variables each command leaves (T-54.6); how far dash's own arithmetic is from Stata's (T-54.7); what `qnorm, grid` draws and whether dash can draw a label axis today (T-54.8); the geometry of the ladders (T-54.9); dotplot's rules (T-54.10); words, shortest spellings and refusals (T-54.11); page speed at 10,000 rows (T-54.12).

**After this section.** Branch `wp54` exists, cut from `wp53`.  W0 is committed: `test/test_wp54_truth.cscript` registered in the default certification tier, `## 0.4.0, unreleased` open in CHANGELOG.md.  The measured tables are committed fixtures.  The answers are in `.ultraplan/research/trial-run-54.md` and, in git, `.archplan/wp54-trial-run.md`; each answer that contradicts the outline or the index is a proposed amendment (numbers follow the index's last); the maintainer rules on them and on Q-54.1..Q-54.7 at the checkpoint, before batch 54.1.

**Commit rule.** No failing-test-first step: W0 and the trials change nothing a user sees.  Three commits: `(WP-54 W0)`, the extract scripts and fixtures `(WP-54 T-54)`, the trial record `(WP-54 T-54)`.

### Section decisions (binding on the executor)

- **D-54-01.a Where things live.** Throwaway scripts: `<scratch>/trial54/`.  Run folder `<T>` = `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial54/<yyyymmdd-hhmm>/`, outside the repository; WE removes it.  Committed: `test/test_wp54_truth.cscript`, `test/run_all_cscripts.do`, `CHANGELOG.md`, the two extract scripts, the fixtures of "Stata truth", `.archplan/wp54-trial-run.md`.
- **D-54-01.b The branch.** `git switch -c wp54 wp53`.  The command that moves main later is `git fetch . wp54:main`, which carries WP-52 and WP-53 with it.
- **D-54-01.c Two extract scripts.** `scripts/extract_cmd_only_truth.do` (the outline's name, TR-54.3) writes `test/fixtures/cmd_only_options_truth.json`.  `scripts/extract_cmd_truth.do` (the outline's test-plan name) holds every other part, chosen by `CMD_ONLY`: `W` words and refusals, `T` traced calls and text runs, `R` results and variables, `P` plotted values, `G` geometry.  Both follow `scripts/extract_graph_family53_truth.do` (markers in the log, a `python:` reader, `_meta`).
- **D-54-01.d Candidate options of T-54.1.** For each of `histogram`, `kdensity`, `lowess`, `lpoly`: every name in the command's own `syntax` line (read from the ado file found with `findfile`), every `{opt}`/`{opth}`/`{cmdab:}` name of its help file, and twoway's names from `test/fixtures/unknown_option_truth.json`.  Each is tried (a) on the command, (b) on `twoway <type>` with the same value; recorded per D-52-01.c: return code, first line, and for an accepted spelling whether the SVG differs from the plain command's.  An option is **command-only** when (a) is accepted and (b) is refused.  An option both accept is recorded `shared`, with whether the two pictures differ.
- **D-54-01.e Plotted values come from Stata's own graph.** Part `P` does not re-derive a command's numbers from the ado text.  After each command it reads what Stata plotted from the graph's sersets (`serset dir`, `serset use`; the route P4-5 names for WP-55) at full precision with the variables' storage types.  Where a command leaves no serset the values are read from the SVG's marker centres through the axis ticks, and the row says so.
- **D-54-01.f Numerical agreement is against a candidate written for the trial.** T-54.7's candidates are throwaway Python and page-JavaScript functions (run through `_dash_js`) under `<scratch>/trial54/`: the kdensity grid and densities, the lowess and lpoly smooths, qnorm's Z as float, qqplot's pairing, dotplot's positions.  Recorded per command: rows compared, largest absolute difference, largest difference relative to the value's float spacing, and the first rule tried that gives zero.  Nothing of it is committed.
- **D-54-01.g Speed is one heavy job.** T-54.12 runs alone, one interpreter at a time.
- **D-54-01.h Results format.** `.ultraplan/research/trial-run-54.md` has trial-run-53.md's parts: header, `## Environment`, `## Answers` (one row per trial), `## Measured tables`, `## Proposed amendments`, `## Rulings asked` (Q-54.1..Q-54.7, each with what the trials found and the architect's proposal), `## Files`.
- **D-54-01.i Rulings already made are not asked again.** P4-6 answers Q-54.2 (`addplot()` and `plot()` are accepted and drawn); P4-7 answers Q-54.4 (a notebook cell's bare `histogram v` gets the command's picture, by an internal marker).  The record lists them as answered and asks only for what the trials leave open (for Q-54.4: the marker's form).

## Risk: [red] -- every later section of WP-54 codes against these answers

Risk factors and mitigation: (1) probe volume (four commands by two forms by every option): progress every 200 probes, `nodraw` where no SVG is needed; (2) `set trace on` logs are large: trace depth is limited and only the lines holding `graph twoway` or `twoway` are kept; (3) a command may leave no serset (the ladders combine graphs): D-54-01.e's fallback; (4) dash's arithmetic may not reach Stata's last float digit: recorded as measured and put to the maintainer as Q-54.1; (5) memory: D-54-01.g.

## Dependencies

- **Depends on:** WP-53 closed (`bc5201ee`).
- **Blocks:** 54-02 (T-54.1), 54-03 (T-54.2, .3, .6, .11), 54-04 (T-54.4, .5), 54-05 and 54-06 (T-54.4, .6, .7), 54-07 (T-54.8, .9), 54-08 and 54-09 (T-54.2, .7), 54-10 (T-54.10), 54-11 (T-54.9), 54-12.
- **Parallel batch:** none; 54.0 runs in the main checkout on `wp54`, no worktree.

## Evidence (read 10dec2026 at `bc5201ee`)

- The runner `test/run_all_cscripts.do`: the block of `test_wp53_truth.cscript` is the model; `_cert_release` holds the closed packages' truth scripts, wp53 included; wp54 joins it at WE only.
- CHANGELOG.md's newest heading is `## 0.3.0, 09dec2026`.
- `tables/first_words.tsv` holds seven rows, all families, all active; no command row.
- Tools the trials reuse: `scripts/extract_graph_family53_truth.do` (the model), `scripts/svg_truth.py`, `scripts/corpus/pairs.py`, `test/range_probe.py`, WP-53's speed harness `t8_matrix.py` kept under `dash-wt/_trial53/*/` if still there.

## User stories

- **US-54-01.1** As the maintainer, I want WP-54's open questions measured on this machine before any code is written, so that no section is built on a guess.
- **US-54-01.2** As a section author, I want the truth script, the CHANGELOG heading and the measured tables in place, so that my section appends its block and reads its table.
- **US-54-01.3** As a Stata user with existing code, I want dash to take exactly the spellings and options Stata's commands take; that starts with measuring them.

## Business requirements

- **BR-54-01.1** `test/test_wp54_truth.cscript` equals the template with `54`, runs in the default tier, and S00 passes.
- **BR-54-01.2** CHANGELOG.md has `## 0.4.0, unreleased`, `### New in WP-54` and one lead sentence.
- **BR-54-01.3** Each of T-54.1..T-54.12 has one recorded answer from a run on this machine; each answer that differs from the outline is a proposed amendment.
- **BR-54-01.4** For each of the four commands, every option is in a committed fixture as command-only, shared or refused, with return codes and first lines.
- **BR-54-01.5** For each of the sixteen commands: the final twoway call, the text runs, r() and generated variables, and the plotted values are in committed fixtures read from Stata's own output.
- **BR-54-01.6** No trial opens a browser window, starts a web server, changes a persistent Stata setting, or leaves a file in the repository other than those of D-54-01.a.
- **BR-54-01.7** Today's commands draw as before: `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` passes after the commits.

## Technical requirements

- **TR-54-01.1 (W0)** `sed 's/@@WP@@/54/g' test/templates/wp_truth_template.cscript > test/test_wp54_truth.cscript`; a runner block copied from wp53's with `wp53` -> `wp54`, placed before `// Summary`; `/opt/homebrew/bin/python3.14 scripts/cert_shards.py add test_wp54_truth.cscript`; a `// secs test_wp54_truth.cscript S00 1` line; `_cert_release` not edited.
- **TR-54-01.2 (W0)** Above `## 0.3.0, 09dec2026`: `## 0.4.0, unreleased`, `### New in WP-54`, and the sentence `Stata's histogram, kdensity, lowess and lpoly commands with their own options, and its distribution commands (qnorm, pnorm, qchi, pchi, qqplot, quantile, symplot, spikeplot, dotplot, grmeanby, gladder, qladder), drawn by dash in saved pages and notebooks.`
- **TR-54-01.3 (T-54.1)** D-54-01.d on `sysuse auto`: `histogram mpg`, `kdensity mpg`, `lowess mpg weight`, `lpoly mpg weight` against `twoway histogram mpg`, `twoway kdensity mpg`, `twoway lowess mpg weight`, `twoway lpoly mpg weight`.  Output `test/fixtures/cmd_only_options_truth.json`: per command, `options` (rows: name, minimum spelling on the command, takes a value, `class` in `command_only | shared | twoway_only | refused_by_both`, the two return codes and first lines, `picture_differs`).
- **TR-54-01.4 (T-54.11, part W)** Every prefix of each of the sixteen command words, run as a command on auto; the minimum spelling by D-52-01.d; each word also as `twoway <word>`.  Refusals, each command: a string variable, `if 0` (no observations), `||` after the command, a parenthesised group, `addplot(scatter mpg weight)`, `plot(...)`, `by(foreign)`, a weight of each type.  Output `test/fixtures/wp54_command_words_truth.json` (keys `command_words`, `errors`, `by`, `weights`, `addplot`).
- **TR-54-01.5 (T-54.2, part T)** For each command, plain and with each option that changes the layers (histogram: `normal`, `kdensity`, `addlabels`, `discrete`, `horizontal`, `by(foreign)`, `by(foreign) binrescale`, each y scale; kdensity: `normal`, `student(5)`, `at()`, each kernel word; lowess: `mean`, `noweight`, `logit`, `adjust`, `bwidth(.4)`, `nograph`; lpoly: `ci`, `noscatter`, `degree(1)`, `kernel()`, `se()`, `at()`; qnorm, pnorm, qchi, pchi: `grid`, `rlopts(lcolor(red))`; qchi, pchi: `df(3)`; spikeplot: `round(5)`, `fraction`, `root`, `by(foreign)`; dotplot: both syntaxes with `over()`, `mean`, `median`, `bar`, `center`, `bounded`, `nogroup`, `exact_y`, `nx()`, `ny()`, `incr()`; grmeanby: `summarize()`, `median`; gladder: each y scale, `nonormal`, `bin()`; qladder: `grid`): run with `set trace on`, `set tracedepth` raised until the line holding the final `graph twoway`/`twoway`/`graph combine` call shows, the expanded line kept; then the SVG's text runs (titles, axis titles, notes, tick labels, legend entries) from `graph export, as(svg)` under `scheme(stcolor)`.  Output `test/fixtures/cmd_traced_calls_truth.json`.
- **TR-54-01.6 (T-54.6, part R)** `return list` (scalars, macros, matrices with values at full precision) and the displayed lines after each command of TR-54-01.5's plain forms and after: `kdensity mpg, generate(x d)`, `..., at(weight) generate(x d)`, `..., nograph generate(x d)`, `..., n(20) generate(x d)`; `lowess mpg weight, generate(s)`, `..., nograph generate(s)`; `lpoly mpg weight, generate(gx gs) se(se)`, `..., nograph generate(...)`, `..., at(weight) generate(s)`; each generated variable's storage type, format, variable label and values (hex with `%21x`), and what happens when a generated name exists.  Output `test/fixtures/cmd_results_truth.json`.
- **TR-54-01.7 (part P, D-54-01.e)** The plotted values of every command of TR-54-01.5's list, per serset: variable names, storage types, values in `%21x`.  Output `test/fixtures/cmd_plotted_truth.json`.
- **TR-54-01.8 (T-54.5)** From part P and the SVGs: the histogram's `normal` and `kdensity` overlay heights under `density`, `fraction`, `frequency`, `percent`, with `discrete`, `horizontal`, `by(foreign)`, `by(foreign) binrescale`, against `scale * pdf` with `scale` in 1, `width`, `N*width`, `100*width`; the matching rule named per row.  Output: key `overlay_scaling` of `cmd_plotted_truth.json`.
- **TR-54-01.9 (T-54.7)** D-54-01.f on auto (`mpg`, `price`, `weight`) and on a made variable with ties and one with 1,000 rows.  Output `<T>/t7/agreement.json` and its table in the record.
- **TR-54-01.10 (T-54.8, .9, .10, part G)** SVG geometry under `scheme(stcolor)`: `qnorm mpg, grid` (which axes carry which labels, tick and grid values, the note), `pnorm mpg, grid`, `qchi`/`pchi` with `grid`; `gladder mpg` and `qladder mpg` (panel boxes in order, each panel's title, skipped panels on a variable with zeros and negatives, places and sizes of `l1title`, `b1title` and the note, text size against a single graph's, shared or free axes); `dotplot mpg`, `dotplot mpg, over(foreign)`, `dotplot mpg price` and the option list of TR-54-01.5 (marker centres as bin and column indices, x-label positions, the `bar` rows' symbols).  Output `test/fixtures/cmd_layout_truth.json`.
- **TR-54-01.11 (T-54.8, dash half)** A do-file through the slot: `dash scatter mpg weight, yaxis(1 2) ylabel(15 25 35, axis(2)) ytick(20 30, grid axis(2)) saving(...)` and the nearest forms dash takes today; return codes, and for a built page the second axis's ticks read in headless Chrome.  Answer: what the label axis of TR-54.9(b) must add.
- **TR-54-01.12 (T-54.9, dash half)** A throwaway Python page: nine histogram panels with different axes in one Bokeh grid with one outer left title, one bottom title and one note, beside how `by()` builds its panels today (`dash histogram mpg, by(rep78)` built page read back).  Answer: whether one registered graph can hold the grid, and what by()'s code lacks.
- **TR-54-01.13 (T-54.3)** D-52-01.k with a part `trial54` after `graph`: a mapper for a plot type `c_qnorm` that computes Z in Python and calls the existing scatter and function/line mappers by name.  The graph JSON is written by hand from a `dash scatter` run's JSON.  Read back from the saved page in headless Chrome, both Bokeh versions: renderers drawn, legend entries, hover fields, `table` rows, and the points after a filter is applied.  Answer: the mapper-calls-mapper contract and how a command key finds its mapper.
- **TR-54-01.14 (T-54.4)** `scripts/corpus/pairs.py` pairs of `histogram mpg`, `kdensity mpg`, `lowess mpg weight`, `lpoly mpg weight` against today's `dash` forms of the same words; the differences listed per command (titles, notes, layers, margins) with their sizes.
- **TR-54-01.15 (T-54.12)** One Bokeh page per command shape (scatter + line of 10,000 points; 10,000 spikes; a dotplot of 10,000 markers; nine histogram panels) beside a plain scatter of 10,000 rows: build seconds, page bytes, median of three opens, both Bokeh versions.
- **TR-54-01.16** After the last commit: `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14`, `scripts/cert_shards.py check`, S00 through the slot.

## Boundaries

- No edit to `dash.ado`, `_dash_graph.ado`, any `.mata`, `dash_render.py` or a part, `tables/*`, `scripts/gen_tables.py`, `dash_magic.py`, help, `dash.pkg`, `scripts/corpus/*`, `scripts/svg_truth.py` or a scheme file: the trials report what must change.
- No new pytest file and no edit to one.  No test of a document, list, count or source text (U-2).
- Nothing for the served application.  No web server; headless Chrome from disk only; nothing under `/`.
- No pystata, no notebook, no pip.  No whole-suite run.  No `set scheme`, no `graph set`, nothing set permanently.
- Banned topics (index R14).  Lower case only.

## Stata truth

- Scripts: `scripts/extract_cmd_only_truth.do`; `scripts/extract_cmd_truth.do`, parts `W T R P G` by `CMD_ONLY`.
- Fixtures (`git add -f`): `test/fixtures/cmd_only_options_truth.json`, `wp54_command_words_truth.json`, `cmd_traced_calls_truth.json`, `cmd_results_truth.json`, `cmd_plotted_truth.json`, `cmd_layout_truth.json`.
- Run: a driver `<T>/cx/run.do` (`global dash_nobrowser 1`, `adopath ++ "<repo>"`, `do "<repo>/scripts/<script>"`), then `CMD_ONLY=<part> sh scripts/stata_slot.sh <T>/cx <T>/cx/run.do` per part.

## Test plan

| What | How | Tier |
|---|---|---|
| today's commands unchanged | `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` after the commits | none (the output record) |
| registration and shards | `/opt/homebrew/bin/python3.14 scripts/cert_shards.py check` | none |
| S00 | cscript Q5400-1 via `stata_slot.sh` | cert (default) |
| the trials | Stata batch through the slot; throwaway Python and headless Chrome | none |

No test is added to the everyday run.  The fixtures are first named in a test by the sections whose graphs they hold to Stata's answers (54-02 to 54-11).

Acceptance criteria:
- **AC-54-01.1** The record check passes; `cert_shards.py check` exits 0; S00's log ends `test_wp54_truth: ALL CHECKS PASSED`.
- **AC-54-01.2** The six fixtures exist with complete `_meta`; every option of the four commands' `syntax` lines is classed in `cmd_only_options_truth.json`.
- **AC-54-01.3** trial-run-54.md's Answers table has twelve rows, each with an Observed value; every `differs` names an amendment; Q-54.1..Q-54.7 each carry what the trials found or the ruling that already answers them.
- **AC-54-01.4** `git status --short` after the last commit shows only the untracked plan folder.

## Tasks

```xml
<task type="auto" id="54-01-01">
  <name>Cut the branch and record the base</name>
  <files>none</files>
  <action>git switch -c wp54 wp53; record the sha; check free disk (stop under 20 GB) and that no Stata or pytest run is live; create the run folder with sub-folders cx t3 t4 t7 t8 t9 t12.</action>
  <verify>git branch --show-current prints wp54; the folder exists.</verify>
  <done>The branch and the run folder existed.</done>
</task>
<task type="auto" id="54-01-02">
  <name>Create and register the truth script; open 0.4.0</name>
  <files>test/test_wp54_truth.cscript, test/run_all_cscripts.do, CHANGELOG.md</files>
  <action>TR-54-01.1 and TR-54-01.2.  Run S00 through the slot.  Commit "Add the WP-54 truth script and open 0.4.0 in the changelog (WP-54 W0)".</action>
  <verify>cert_shards.py check exits 0; the S00 log ends ALL CHECKS PASSED; the commit message holds no tooling or vendor name.</verify>
  <done>W0 was committed.</done>
</task>
<task type="auto" id="54-01-03">
  <name>Command-only options (T-54.1)</name>
  <files>scripts/extract_cmd_only_truth.do, test/fixtures/cmd_only_options_truth.json</files>
  <action>TR-54-01.3 under D-54-01.d.</action>
  <verify>AC-54-01.2's option clause; the known command-only names of the outline's TR-54.3 are classed command_only or the record says how they differ.</verify>
  <done>The command-only table was measured.</done>
</task>
<task type="auto" id="54-01-04">
  <name>Words and refusals (part W; T-54.11)</name>
  <files>scripts/extract_cmd_truth.do, test/fixtures/wp54_command_words_truth.json</files>
  <action>TR-54-01.4.</action>
  <verify>The fixture holds sixteen command words with minimum spellings, and the refusal rows of each.</verify>
  <done>Words and refusals were measured.</done>
</task>
<task type="auto" id="54-01-05">
  <name>Traced calls and text runs (part T; T-54.2)</name>
  <files>scripts/extract_cmd_truth.do, test/fixtures/cmd_traced_calls_truth.json</files>
  <action>TR-54-01.5.</action>
  <verify>Every command row holds a call line and its text runs.</verify>
  <done>Each command's twoway call was recorded from a run.</done>
</task>
<task type="auto" id="54-01-06">
  <name>Results, variables and plotted values (parts R, P; T-54.5, T-54.6)</name>
  <files>scripts/extract_cmd_truth.do, test/fixtures/cmd_results_truth.json, cmd_plotted_truth.json</files>
  <action>TR-54-01.6, .7, .8.</action>
  <verify>Each generate() row holds types, labels and hex values; each overlay row names its scale rule or "none".</verify>
  <done>Results, variables, plotted values and overlay scaling were measured.</done>
</task>
<task type="auto" id="54-01-07">
  <name>Geometry (part G; T-54.8, .9, .10, Stata halves)</name>
  <files>scripts/extract_cmd_truth.do, test/fixtures/cmd_layout_truth.json</files>
  <action>TR-54-01.10.  Commit the two scripts and the six fixtures: "Measure Stata's histogram, kdensity, lowess, lpoly and distribution commands (WP-54 T-54)".</action>
  <verify>git add -f took the JSON files.</verify>
  <done>The geometry was measured and the fixtures committed.</done>
</task>
<task type="auto" id="54-01-08">
  <name>Numerical agreement (T-54.7)</name>
  <files>none (run folder)</files>
  <action>TR-54-01.9 under D-54-01.f.</action>
  <verify>t7/agreement.json holds a row per command.</verify>
  <done>dash's arithmetic was set against Stata's.</done>
</task>
<task type="auto" id="54-01-09">
  <name>Mapper calls mappers; label axis; panel grid (T-54.3, .8, .9 dash halves)</name>
  <files>none (run folder)</files>
  <action>TR-54-01.11, .12, .13.</action>
  <verify>t3/answer.txt, t8/answer.txt, t9/answer.txt each state the answer and the console error count.</verify>
  <done>The three design routes were tried.</done>
</task>
<task type="auto" id="54-01-10">
  <name>Bare forms against today's dash; speed (T-54.4, T-54.12)</name>
  <files>none (run folder)</files>
  <action>TR-54-01.14, then TR-54-01.15 under D-54-01.g.</action>
  <verify>t4 holds four pair pages; t12/speed.json a median per page and Bokeh version.</verify>
  <done>The bare-form differences and the page speeds were recorded.</done>
</task>
<task type="auto" id="54-01-11">
  <name>Write the trial record</name>
  <files>.ultraplan/research/trial-run-54.md, .archplan/wp54-trial-run.md</files>
  <action>D-54-01.h.  Commit the copy under .archplan: "Record WP-54's trial run (WP-54 T-54)".  Run TR-54-01.16.  Re-index the code graph.</action>
  <verify>AC-54-01.1, .3, .4.</verify>
  <done>The record was written and the checks passed.</done>
</task>
<task type="checkpoint" id="54-01-12">
  <name>Maintainer checkpoint</name>
  <files>.ultraplan/sections/index.md</files>
  <action>Put the proposed amendments and the open questions of Q-54.1..Q-54.7 to the maintainer with what the trials found; write the rulings into the index and the trial record.  Batch 54.1 (54-02) does not start before.</action>
  <verify>Every amendment and question carries a ruling.</verify>
  <done>The maintainer had ruled.</done>
</task>
```

## Notes

- To confirm at execution: whether each command leaves a serset; the trace depth each command needs; whether WP-53's speed harness is still on disk.
- Deferred until the served application returns: every served half the outline lists.
