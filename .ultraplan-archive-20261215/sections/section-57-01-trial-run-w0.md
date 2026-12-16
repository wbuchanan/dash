# Section 57-01: W0 and the trial runs of WP-57a

> Written 11dec2026 from `section-57-00-outline.md`, after WP-56 closed at `90247b85` (head of `wp56`, version 0.6.0, not merged to main; the closing suites were not run).

> Section 55-01's rules bind this section as written there, with `57` for `55`: one Stata at a time, through the slot, every probe under a time limit; a probe records an effect, not only a return code; nothing is fetched (the data are `sysuse auto` and rows typed or drawn with a set seed in the script); no persistent setting is changed; scratch copies of dash for trials of the code.

> Part of: WP-57a (control charts, multivariate, meta-analysis, power and precision, lasso; the split is P4-2's) · Items: W0, T-57.1, T-57.2, T-57.4, T-57.10 to T-57.12 (57a's part), T-57.13, T-57.15, T-57.17 · Risk: red · Batch: 57.0 · Depends on: WP-56 closed · Blocks: 57-02 .. 57-08 · Case-id prefix: Q5701 (no case; S00's Q5700-1 comes from the template)

## Overview

**What is missing today.** WP-57 has no truth script, no CHANGELOG heading and no working branch.  `dash cchart`, `dash biplot`, `dash screeplot` and the other 57a commands are refused.

**What is unknown today.** The outline was written before WP-55 built its route and WP-56 made it independent of the data in memory (Stata's own command run without its graph; plots, titles, notes, axis rules, legend and rows read from the graph Stata made and its sersets).  The outline plans nine commands as dash's own calculations (class T) and gives the rest to "the route".  The first question is therefore WP-56's: **which of the 57a commands does the route draw today, unchanged, and how far is each picture from Stata's?**  The second: what each command draws (family, panels, plot types), what Stata refuses, and which words Stata takes.

57b's commands (treatment effects, irtgraph, bayesgraph, bmagraph) have their own W0 (P4-2) and are not measured here; the outline's "first pair of bayesgraph diagnostics" moves to it.

## User stories
- US-57-01.1 As the maintainer, I want every question of the outline answered by a run of Stata before any command is written, so that the sections are planned on what Stata does.
- US-57-01.2 As the maintainer, I want to know what the existing route gives for free, so that I can rule how much of WP-57a is new calculation.

## Business requirements
- BR-57-01.1 W0: `test/test_wp57_truth.cscript` from the template, registered and placed; its S00 passes.
- BR-57-01.2 CHANGELOG.md has `## 0.7.0, unreleased`, `### New in WP-57` and one lead sentence.
- BR-57-01.3 Every trial's answer is a table row in `.archplan/wp57-trial-run.md` with its method and what was observed; a trial not run is said to be not run.
- BR-57-01.4 Proposals (A-numbers from A-81) and questions (Q-57.2 to Q-57.5 and any new) are put to the maintainer; no other section starts before the rulings.

## Technical requirements
- TR-57-01.1 (W0) `test_wp57_truth.cscript` = the template with 57; `scripts/cert_shards.py add`; the runner's block 97; `cert_shards.py check` rc 0.
- TR-57-01.2 (W0) Above `## 0.6.0, 11dec2026`: `## 0.7.0, unreleased`, `### New in WP-57`, and the lead sentence.
- TR-57-01.3 `scripts/extract_mvqc_truth.do`, parts by `MVQC_ONLY`: S the cases (each command plain and with the options that change what is drawn: return code, graphs made, per graph its family, panels, twoway line, titles, and per plot its type, connect style and rows; r() names; what the run changed), E the refusals (no estimates, wrong estimates, `||`, `by()`, `addplot()`), W the words.  The case runner is `mx_case` of `scripts/graph_probe_helpers.do`, which `extract_tsst_truth.do` now calls too (no helper twice); the logs are read by `scripts/tsst_truth.py --prefix mvqc`.  Fixture `test/fixtures/mvqc_cases_truth.json`.
- TR-57-01.4 The route trial: in a scratch copy of the tree, one first word is pointed at `_dash_cmd_stata_points` with the command read from a global, and every case of part S that drew is built as a saved page beside Stata's picture (`scripts/corpus/pairs.py`); per case: return code, note, and the picture looked at for at least one case a command.
- TR-57-01.5 T-57.4 (layout pieces): read off the route's pictures of `shewhart`, `caprojection`, `mcaplot` (combined panels), `cchart` (the label-only second axis), `biplot` (forced aspect) and `meta labbeplot`, `estat bubbleplot` (weight-sized markers).

## Test plan
No test is added: S00 is the scaffold.  The fixture is read by the sections that build the commands.

## Tasks
1. Branch `wp57` from `wp56`; W0; commit.
2. The measuring script; run its parts; fixture; commit.
3. The route trial and its pairs.
4. The record, the proposals and the checkpoint.

## As built (11dec2026)

Batch 57.0 (57-01, trial run) measured 11dec2026 on `wp57` (cut from `wp56`; W0 25df5b07, script, fixture and record fb04d4d7; record `.archplan/wp57-trial-run.md`): every WP-57a form draws a twoway, by() or combined graph that the route reads, but `loadingplot`/`scoreplot` with three components (a graph matrix); of 134 drawing cases 63 draw through the route today (25 with a difference seen) and 71 are refused for seven causes (nodraw outside graph()/graphbounds(), pcspike/pcarrow stored plots, bicplot's label rule, funnelplot's metric(), coefpath/cvplot's graph name, graph matrix).  Proposed: A-81 to A-86; rulings asked: Q-57.6 (count again under a filter: the control charts, serrbar, cusum) and Q-57.1 to Q-57.5.  No section starts before the rulings.  Next: batch 57.1 (57-02), after the rulings.

Not done: keyed pair measurements, the cause of the coefpath/cvplot refusal, T-57.5 to T-57.7, T-57.14, T-57.17, sizes and speed, option tables; `extract_tsst_truth.do` not run again after `mx_case` moved.

## Lessons

- `inlist()` with strings takes ten arguments at most (rc 130).
- gsdesign and gsbounds draw with `graphbounds`, not `graph`.
- A pair with no key colour gets the verdict "cannot be seen" whatever the pictures show: look at the pictures.

## Rulings (12dec2026)

Checkpoint of batch 57.0 closed 12dec2026 ("Accept A-81 to A-86 and count again for Q-57.6"): A-81 to A-86 accepted; D132 (Q-57.6, Q-57.4: under a filter the page counts again `cchart`, `pchart`, `rchart`, `xchart`, `shewhart`, `serrbar`, `cusum`, each only where its numbers equal Stata's; all else kept and marked); D133 (the maintainer's rule: every graph Stata produces is produced by dash wherever Bokeh can draw it; a difference seen is fixed, not accepted).  Q-57.3 not ruled, asked before 57-06.  WP-57a sections (A-86): 57-02 the route's fixes with the control charts, `serrbar`, `cusum`, `screeplot` (batch 57.1; `section-57-02-route-fixes-control-charts.md`); 57-03 `shewhart`, `cluster dendrogram`, `biplot` (57.2); 57-04 the other multivariate plots (57.3); 57-05 the meta plots (57.4); 57-06 `power`, `ciwidth`, `gsdesign`, `gsbounds` (57.5); 57-07 the lasso plots (57.6); 57-08 counted again under a filter (57.7); 57-09 docs and close (57.8).  Next: batch 57.1 (57-02).
