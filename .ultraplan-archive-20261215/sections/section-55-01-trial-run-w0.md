# Section 55-01: W0 and the trial runs of WP-55

> Written 10dec2026 from `section-55-00-outline.md`, after WP-54 closed at `99d093ea` (head of `wp54` `4299349e`, version 0.4.0, not merged to main; the closing suites were not run).

> Read `index.md`, "Phase 4 review" (P4-5, P4-6, A-1, A-14) and "Update of 03dec2026" (A-25 to A-36), first.  Section 52-01's decisions D-52-01.b (one Stata at a time, through the slot), .c (a probe records an effect, not only a return code), .d (minimum spelling rule) and .k (scratch copies of the renderer) bind this section as written there, with `55` for `52`.

> Part of: WP-55 (graphs from a fitted model) · Items: W0, T-55.1..T-55.11 · Risk: red · Batch: 55.0 · Depends on: WP-54 closed · Blocks: 55-02 .. 55-11 · Tasks: 12, 3 commits · Case-id prefix: Q5501 (no case; S00's Q5500-1 comes from the template)

## Overview

**What is missing today.** WP-55 has no truth script, no CHANGELOG heading and no working branch.  `dash rvfplot` and `dash marginsplot` are refused as not a recognized plot type.

**What is unknown today.** P4-5 rules the source of the numbers (the serset of Stata's own graph, drawn but not displayed); none of it has been run.  Unknown: what each command's graph holds (how many sersets, in what order, which variables, which labels) and what running it changes in the session (T-55.1); whether the caller's r() and e() reach the routed program (T-55.2); the twoway call and text of each command (T-55.3); Stata's errors (T-55.4); marginsplot's dimension rules (T-55.5); whether avplot and acprplot leave e() alone (T-55.6); whether a per-observation point can carry its row (T-55.7); what the cue looks like on a graph with no legend (T-55.8); which commands take by() (T-55.9); how far a dash calculation of roctab's and roccomp's numbers is from Stata's (T-55.10); sizes and registration time (T-55.11).

**After this section.** Branch `wp55` exists, cut from `wp54`.  W0 is committed: `test/test_wp55_truth.cscript` registered in the default certification tier, `## 0.5.0, unreleased` open in CHANGELOG.md.  The measured tables are committed fixtures.  The answers are in `.ultraplan/research/trial-run-55.md` and, in git, `.archplan/wp55-trial-run.md`, with the per-command route table; each answer that contradicts the outline or the index is a proposed amendment (from A-68); the maintainer rules on them and on Q-55.2..Q-55.7 at the checkpoint, before batch 55.1.

**Commit rule.** No failing-test-first step: W0 and the trials change nothing a user sees.  Three commits: `(WP-55 W0)`, the extract script and fixtures `(WP-55 T-55)`, the trial record `(WP-55 T-55)`.

### Section decisions (binding on the executor)

- **D-55-01.a Where things live.** Throwaway scripts: `<scratch>/trial55/`.  Run folder `<T>` = `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial55/<yyyymmdd-hhmm>/`, outside the repository; WE removes it.  Committed: `test/test_wp55_truth.cscript`, `test/run_all_cscripts.do`, `CHANGELOG.md`, the extract script, the fixtures of "Stata truth", `.archplan/wp55-trial-run.md`.
- **D-55-01.b The branch.** `git switch -c wp55 wp54`.  The command that moves main later is `git fetch . wp55:main`, which carries WP-52 to WP-54 with it.
- **D-55-01.c One extract script.** `scripts/extract_model_truth.do`, parts chosen by `MODEL_ONLY`: `S` sersets and side effects, `T` traced calls and text runs, `E` errors, `M` marginsplot's rule grid, `R` roctab and roccomp results, `B` by().  It follows `scripts/extract_cmd_truth.do` (markers in the log, a `python:` reader, `_meta`).
- **D-55-01.d Q-55.1 is ruled.** P4-5: every command Stata computes is run with `nodraw` and a temporary `name()`, and its plotted values are read from the graph's sersets.  T-55.1 therefore measures the mechanism, not the choice: per command and option, the sersets (`serset dir` before and after; id order; per serset its variables, storage types, formats, variable and value labels, rows, sort order), which twoway layer reads which serset and variables (from the traced call and from `gs_*`/`.Graph` class members where Stata's own commands expose them: `.<name>.describe`-level reads only, no file of Stata's is opened directly), and candidates (a) and (c) only as a cross-check of the serset values where [S] names a source.  Where a command's graph leaves no usable serset, the row says so and names the fallback tried.
- **D-55-01.e A model for every command.** On `sysuse auto` unless the command needs another shipped dataset: `regress price mpg weight i.foreign` (rvfplot, rvpplot, avplot, avplots, cprplot, acprplot, lvr2plot); `logistic foreign mpg weight` (lroc, lsens); `webuse hanley` (roctab, roccomp, rocfit then rocplot); `webuse nnhs` for rocreg then rocregplot; `npregress kernel` on auto (npgraph); `fp <weight>: regress mpg <weight> foreign` and `fracpoly`-free `fp plot`/`fracplot`; `margins` after `regress price i.foreign##i.rep78 mpg`, `logit`, with the grid of T-55.5; `sqreg price mpg weight, q(.25 .5 .75) reps(20)` with a set seed; `ivqregress iqr` on a shipped example.  A dataset is used only if `webuse`/`sysuse` already holds it on disk; a command whose example needs a download is recorded as "not run: needs a download" and put to the maintainer, never fetched.
- **D-55-01.f Side effects are digests.** Before and after Stata's command (with `nodraw name(<temp>)` then `graph drop <temp>`): the current graph's name, `graph dir`, `serset dir`, a digest of `return list` and of `ereturn list` (names and values, matrices by `mat list` text at `%21x`), `datasignature`, `describe`'s variable list, the sort order (`: sortedby`), `c(seed)`-free settings `c(scheme)`, `c(graphics)`, and `_rc`.  Recorded per command as a list of what changed.
- **D-55-01.g Numerical agreement is against a candidate written for the trial** (T-55.10): throwaway page-JavaScript functions run through `_dash_js` and their Python callers under `<scratch>/trial55/`; per roctab method option and for roccomp: rows compared, the largest absolute difference, the first rule that gives zero.  Nothing of it is committed.
- **D-55-01.h Speed is one heavy job** (T-55.11), alone, one interpreter at a time.
- **D-55-01.i Results format.** `.ultraplan/research/trial-run-55.md` has trial-run-54.md's parts: header, `## Environment`, `## Answers` (one row per trial), `## Route table` (one row per command: model used, sersets, layers, titles and notes, side effects, by(), errors), `## Measured tables`, `## Proposed amendments`, `## Rulings asked` (Q-55.2..Q-55.7, each with what the trials found and the architect's proposal), `## Files`.
- **D-55-01.j Rulings already made are not asked again.** P4-5 answers Q-55.1; P4-6 answers Q-55.5 (`addplot()` is the command's own, accepted and drawn); A-14 answers T-55.2's design (hold r() and e() at the first line of `dash`), which the trial only confirms as needed or not; A-1 answers the shape of Q-55.7 (second word and chooser columns), leaving only the chooser's rule for `estat coefplot`.  Index item 8 (the status line's "dash serve does") is recorded for 55-02, not changed here.

## Risk: [red] -- every later section of WP-55 codes against these answers

Risk factors and mitigation: (1) a command may draw from temporary variables with no serset left after it returns, or through `graph combine` (avplots): D-55-01.d's "no usable serset" row and the panel-by-panel read; (2) marginsplot's grid is large: `nodraw`, one do-file, progress every 50 calls; (3) `set trace on` logs are large: depth limited, only lines holding `twoway` kept; (4) an example dataset may not be on disk: D-55-01.e; (5) a probe must not change a persistent setting: no `graph set`, no `set scheme`, `nodraw` rather than `set graphics off` where the command takes it; (6) memory: D-55-01.h.

## Dependencies

- **Depends on:** WP-54 closed (`99d093ea`).
- **Blocks:** 55-02 (T-55.1, .2, .4, .7, .8), 55-03 and 55-04 (T-55.3, .6), 55-05 (T-55.10), 55-06, 55-07, 55-10 (T-55.1, .3), 55-08 and 55-09 (T-55.5), 55-11.
- **Parallel batch:** none; 55.0 runs in the main checkout on `wp55`, no worktree.

## Evidence (read 10dec2026 at `4299349e`)

- The runner `test/run_all_cscripts.do`: the block of `test_wp54_truth.cscript` (item 94) is the model; `_cert_release` holds the closed packages' truth scripts, wp54 included; wp55 joins it at WE only.
- CHANGELOG.md's newest heading is `## 0.4.0, 10dec2026`.
- `tables/first_words.tsv` holds 20 lines: the families and WP-54's commands; no model command.
- Tools the trials reuse: `scripts/extract_cmd_truth.do` (the model), `scripts/svg_truth.py`, `scripts/corpus/pairs.py`, `test/range_probe.py`, the run folder's driver pattern of `_trial54/*/d4/run.do`.
- The fit route that exists: `_dash_fit_points` (`dash.ado`), `_fit_points_draw` (`dash_render_glyphs.py`), `_frozen_layer_tag(kind="fit")`, `_DASH_STALE_SUFFIX`, `_DASH_STALE_STATUS_HTML` (outline TR-55.3 to TR-55.5).

## User stories

- **US-55-01.1** As the maintainer, I want WP-55's open questions measured on this machine before any code is written, so that no section is built on a guess.
- **US-55-01.2** As a section author, I want the truth script, the CHANGELOG heading, the route table and the measured tables in place, so that my section appends its block and reads its table.
- **US-55-01.3** As a Stata user with existing code, I want my estimation results, data and r() to be what Stata's command would have left; that starts with measuring what the internal run changes.

## Business requirements

- **BR-55-01.1** `test/test_wp55_truth.cscript` equals the template with `55`, runs in the default tier, and S00 passes.
- **BR-55-01.2** CHANGELOG.md has `## 0.5.0, unreleased`, `### New in WP-55` and one lead sentence.
- **BR-55-01.3** Each of T-55.1..T-55.11 has one recorded answer from a run on this machine; each answer that differs from the outline is a proposed amendment.
- **BR-55-01.4** For each command of the outline's table: its sersets, its traced twoway call, its text runs, its side effects, its errors and whether it takes by() are in committed fixtures read from Stata's own output, or the row says why it was not run.
- **BR-55-01.5** marginsplot's rule grid is a committed fixture, one row per `margins` call and dimension option.
- **BR-55-01.6** No trial opens a browser window, starts a web server, downloads a file, changes a persistent Stata setting, or leaves a file in the repository other than those of D-55-01.a.
- **BR-55-01.7** Today's commands draw as before: `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` passes after the commits.

## Technical requirements

- **TR-55-01.1 (W0)** `sed 's/@@WP@@/55/g' test/templates/wp_truth_template.cscript > test/test_wp55_truth.cscript`; a runner block copied from wp54's with `wp54` -> `wp55`, placed before `// Summary`; `/opt/homebrew/bin/python3.14 scripts/cert_shards.py add test_wp55_truth.cscript`; a `// secs test_wp55_truth.cscript S00 1` line; `_cert_release` not edited.
- **TR-55-01.2 (W0)** Above `## 0.4.0, 10dec2026`: `## 0.5.0, unreleased`, `### New in WP-55`, and the sentence `The graphs Stata draws from a fitted model or from margins (rvfplot, rvpplot, avplot, avplots, cprplot, acprplot, lvr2plot, lroc, lsens, roctab, roccomp, rocplot, rocregplot, npgraph, fracplot, fp plot, marginsplot, estat coefplot, estat waldplot), drawn by dash in saved pages and notebooks from Stata's own numbers.`
- **TR-55-01.3 (T-55.1, part S)** D-55-01.d, .e, .f for every command of the outline's table, plain and with each option that adds a layer (cprplot and acprplot: `lowess`, `mspline`; lroc: with and without a depvar; rocplot: `confband`; roccomp: `by()`, `separate`, `binormal`; roctab: `graph`, `graph lorenz`, `graph summary`; marginsplot: default, `noci`, `recast(line) recastci(rarea)`, `horizontal`, `bydimension()`, `graphdimension()`).  Output `test/fixtures/model_sersets_truth.json`: per case, `command`, `model`, `sersets` (id, variables with type, format, label; rows; values in `%21x`, capped at 2,000 rows a serset with the count recorded), `layers` (serset and variables per twoway plot, where readable), `side_effects`, `graphs_made` (names, for `graphdimension()` and `separate`).
- **TR-55-01.4 (T-55.2)** A scratch copy of the tree (D-52-01.k) whose `dash` prints `r(cmd)`, `e(cmd)` and `e(N)` at its first line and again where the route would run; called after `margins` and after `regress`.  Answer: which of r() and e() survive, and the first program that clears each.
- **TR-55-01.5 (T-55.3, part T)** `set trace on` with a depth limit for every case of TR-55-01.3; the final `twoway`/`graph twoway` line; the SVG's text runs through `scripts/svg_truth.py` (title, subtitle, axis titles, notes, legend labels, tick labels).  Output `test/fixtures/model_traced_calls_truth.json`.
- **TR-55-01.6 (T-55.4, part E)** Per command: with no estimates (`ereturn clear`, `discard`-free); after the wrong estimator (`regress` for lroc; `logit` for rvfplot; `regress` for rocplot, npgraph, `estat coefplot`); after the data changed (a variable dropped; `keep in 1/20`); marginsplot after a command that is not `margins`, after `margins, post`, and `marginsplot using`; each word also with `if`, `in`, a weight, a varlist where none is taken.  Return code and first line.  Output `test/fixtures/model_errors_truth.json`.
- **TR-55-01.7 (T-55.5, part M)** The grid: `margins` after `regress price i.foreign`, `i.foreign##i.rep78`, `i.foreign##i.rep78##c.mpg` with `at(mpg=(15(5)35))`, a three-factor model; `dydx(mpg)`, `dydx(mpg weight)`, `dydx(*)`; `over(foreign)`; `contrast` (`r.rep78`), `pwcompare`; `logit` with `predict(pr)` and two `predict()`s; `mlogit` (several outcomes).  For each: the default `marginsplot` and each of `xdimension()`, `plotdimension()`, `bydimension()`, `graphdimension()` over the available dimensions, `horizontal`, `noci`, `recast(line)`, `recastci(rarea)`.  Recorded per row from the traced call, the sersets and the SVG text: x variable, its ticks and labels; the plots and their legend labels; the panels and their titles; the number of graphs and their names; title, y title, x title; CI form.  Output `test/fixtures/marginsplot_rules_truth.json`.
- **TR-55-01.8 (T-55.6)** From part S's side-effect digests: e() before and after `avplot mpg`, `avplots`, `acprplot mpg`, `cprplot mpg`; the answer names any difference.
- **TR-55-01.9 (T-55.7)** From part S: for rvfplot, rvpplot, lvr2plot, cprplot, avplot whether the serset has one row per e(sample) row, in the data's order, so that row k of the serset is observation k of the estimation sample (checked against `predict` values row by row); what happens with missing values and with `if e(sample)` smaller than the data.  Answer: how a stored point can carry the page's row id.
- **TR-55-01.10 (T-55.8)** A saved page built today from a fit that already uses the frozen route (`dash lfit` with `estopts()`, legend off) with a filter; read in headless Chrome after the filter moves: what marks the layer, the status line's text.  Answer: the text proposed for model layers and the mark for a legend-less graph.
- **TR-55-01.11 (T-55.9, part B)** Each command with `by(foreign)` (and marginsplot's `by()` option form): return code, first line, and for an accepted one the number of panels and sersets.  Output: key `by` of `model_errors_truth.json`.
- **TR-55-01.12 (T-55.10, part R and D-55-01.g)** `roctab` on `hanley` with each of its method options (`bamber`, `hanley`, `binomial`, `level()`), `lorenz`, `summary`, `detail`, a frequency weight; `roccomp` with two and three classifiers and with `by()`: `return list` at `%21x`, the plotted values (part S), the displayed lines.  Output `test/fixtures/cmd_roc_truth.json`.  Then the candidate's curve, area, standard error and bounds against them.
- **TR-55-01.13 (T-55.11)** Counts from part S (rows per serset for rocregplot and a marginsplot of 3 x 5 x 5 levels); seconds for Stata's command with `nodraw` against the same with the serset read, median of five; page bytes of a throwaway Bokeh page holding those points against a twoway scatter page of the same count.
- **TR-55-01.14** After the last commit: `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14`, `scripts/cert_shards.py check`, S00 through the slot.

## Boundaries

- No edit to `dash.ado`, `_dash_cmd.ado`, any `.mata`, `dash_render.py` or a part, `tables/*`, `scripts/gen_tables.py`, `dash_magic.py`, help, `dash.pkg`, `scripts/corpus/*`, `scripts/svg_truth.py` or a scheme file: the trials report what must change.
- No new pytest file and no edit to one.  No test of a document, list, count or source text (U-2).
- Nothing for the served application.  No web server; headless Chrome from disk only; nothing under `/`; no download.
- No pystata, no notebook, no pip.  No whole-suite run.  No `set scheme`, no `graph set`, nothing set permanently.
- Stata's ado files are not opened directly; what an ado does is learnt from a traced run.
- Banned topics (index R14).  Lower case only.

## Stata truth

- Script: `scripts/extract_model_truth.do`, parts `S T E M R B` by `MODEL_ONLY`.
- Fixtures (`git add -f`): `test/fixtures/model_sersets_truth.json`, `model_traced_calls_truth.json`, `model_errors_truth.json`, `marginsplot_rules_truth.json`, `cmd_roc_truth.json`.
- Run: a driver `<T>/cx/run.do` (`global dash_nobrowser 1`, `adopath ++ "<repo>"`, `do "<repo>/scripts/extract_model_truth.do"`), then `MODEL_ONLY=<part> sh scripts/stata_slot.sh <T>/cx <T>/cx/run.do` per part.

## Test plan

| What | How | Tier |
|---|---|---|
| today's commands unchanged | `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` after the commits | none (the output record) |
| registration and shards | `/opt/homebrew/bin/python3.14 scripts/cert_shards.py check` | none |
| S00 | cscript Q5500-1 via `stata_slot.sh` | cert (default) |
| the trials | Stata batch through the slot; throwaway Python and headless Chrome | none |

No test is added to the everyday run.  The fixtures are first named in a test by the sections whose graphs they hold to Stata's answers (55-02 to 55-10).

Acceptance criteria:
- **AC-55-01.1** The record check passes; `cert_shards.py check` exits 0; S00's log ends `test_wp55_truth: ALL CHECKS PASSED`.
- **AC-55-01.2** The five fixtures exist with complete `_meta`; every command of the outline's table has a row in `model_sersets_truth.json` or a stated reason.
- **AC-55-01.3** trial-run-55.md's Answers table has eleven rows, each with an Observed value; every `differs` names an amendment; the route table has a row per command; Q-55.2..Q-55.7 each carry what the trials found or the ruling that already answers them.
- **AC-55-01.4** `git status --short` after the last commit shows only the untracked plan folder.

## Tasks

```xml
<task type="auto" id="55-01-01">
  <name>Cut the branch and record the base</name>
  <files>none</files>
  <action>git switch -c wp55 wp54; record the sha; check free disk (stop under 20 GB) and that no Stata or pytest run is live; create the run folder with sub-folders cx t2 t8 t10 t11.</action>
  <verify>git branch --show-current prints wp55; the folder exists.</verify>
  <done>The branch and the run folder existed.</done>
</task>
<task type="auto" id="55-01-02">
  <name>Create and register the truth script; open 0.5.0</name>
  <files>test/test_wp55_truth.cscript, test/run_all_cscripts.do, CHANGELOG.md</files>
  <action>TR-55-01.1 and TR-55-01.2.  Run S00 through the slot.  Commit "Add the WP-55 truth script and open 0.5.0 in the changelog (WP-55 W0)".</action>
  <verify>cert_shards.py check exits 0; the S00 log ends ALL CHECKS PASSED; the commit message holds no tooling or vendor name.</verify>
  <done>W0 was committed.</done>
</task>
<task type="auto" id="55-01-03">
  <name>Sersets and side effects (part S; T-55.1, .6, .7)</name>
  <files>scripts/extract_model_truth.do, test/fixtures/model_sersets_truth.json</files>
  <action>TR-55-01.3, .8, .9 under D-55-01.d to .f.</action>
  <verify>AC-55-01.2's command clause; each row holds its side-effect list.</verify>
  <done>What each command's graph holds, and what running it changes, was measured.</done>
</task>
<task type="auto" id="55-01-04">
  <name>Traced calls and text runs (part T; T-55.3)</name>
  <files>scripts/extract_model_truth.do, test/fixtures/model_traced_calls_truth.json</files>
  <action>TR-55-01.5.</action>
  <verify>Every case row holds a call line and its text runs.</verify>
  <done>Each command's twoway call was recorded from a run.</done>
</task>
<task type="auto" id="55-01-05">
  <name>Errors and by() (parts E, B; T-55.4, T-55.9)</name>
  <files>scripts/extract_model_truth.do, test/fixtures/model_errors_truth.json</files>
  <action>TR-55-01.6, .11.</action>
  <verify>Each command holds its refusal rows and a by() row.</verify>
  <done>Stata's errors and by() behaviour were measured.</done>
</task>
<task type="auto" id="55-01-06">
  <name>marginsplot's rule grid (part M; T-55.5)</name>
  <files>scripts/extract_model_truth.do, test/fixtures/marginsplot_rules_truth.json</files>
  <action>TR-55-01.7.</action>
  <verify>One row per margins call and option, each with x, plots, panels, graphs, titles and CI form.</verify>
  <done>The dimension rules were measured.</done>
</task>
<task type="auto" id="55-01-07">
  <name>roctab and roccomp results (part R); commit the fixtures</name>
  <files>scripts/extract_model_truth.do, test/fixtures/cmd_roc_truth.json</files>
  <action>TR-55-01.12's Stata half.  Commit the script and the five fixtures: "Measure Stata's model-based graph commands (WP-55 T-55)".</action>
  <verify>git add -f took the JSON files.</verify>
  <done>The fixtures were committed.</done>
</task>
<task type="auto" id="55-01-08">
  <name>r() and e() at the route (T-55.2)</name>
  <files>none (run folder)</files>
  <action>TR-55-01.4.</action>
  <verify>t2/answer.txt names what survives and the first program that clears each.</verify>
  <done>The hold's need was measured.</done>
</task>
<task type="auto" id="55-01-09">
  <name>The cue on a legend-less graph (T-55.8)</name>
  <files>none (run folder)</files>
  <action>TR-55-01.10.</action>
  <verify>t8/answer.txt states what a reader sees and the console error count.</verify>
  <done>The cue was seen in a browser.</done>
</task>
<task type="auto" id="55-01-10">
  <name>Numerical agreement and speed (T-55.10, T-55.11)</name>
  <files>none (run folder)</files>
  <action>TR-55-01.12's candidate half under D-55-01.g, then TR-55-01.13 under D-55-01.h.</action>
  <verify>t10/agreement.json holds a row per method; t11/speed.json a median per case.</verify>
  <done>dash's ROC arithmetic and the route's cost were recorded.</done>
</task>
<task type="auto" id="55-01-11">
  <name>Write the trial record</name>
  <files>.ultraplan/research/trial-run-55.md, .archplan/wp55-trial-run.md</files>
  <action>D-55-01.i.  Commit the copy under .archplan: "Record WP-55's trial run (WP-55 T-55)".  Run TR-55-01.14.  Re-index the code graph.</action>
  <verify>AC-55-01.1, .3, .4.</verify>
  <done>The record was written and the checks passed.</done>
</task>
<task type="checkpoint" id="55-01-12">
  <name>Maintainer checkpoint</name>
  <files>.ultraplan/sections/index.md</files>
  <action>Put the proposed amendments and the open questions of Q-55.2..Q-55.7 to the maintainer with what the trials found; write the rulings into the index and the trial record.  Batch 55.1 (55-02) does not start before.</action>
  <verify>Every amendment and question carries a ruling.</verify>
  <done>The maintainer had ruled.</done>
</task>
```

## Notes

- To confirm at execution: which example datasets are on disk; whether `ivqregress` and `npregress kernel` run in reasonable time on auto; the trace depth each command needs; whether a graph's layer-to-serset map is readable without opening Stata's files.
- Deferred until the served application returns: every served half the outline lists.
