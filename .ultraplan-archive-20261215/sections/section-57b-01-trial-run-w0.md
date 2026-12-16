# Section 57b-01: W0 and the trial runs of WP-57b

> Written 13dec2026 from `section-57-00-outline.md` and `section-57-01-trial-run-w0.md`, after WP-57a closed at `59a87920` (head of `wp57`, version 0.7.0, not merged to main; the closing suites were not run).

> Section 57-01's rules bind this section as written there: one Stata at a time, through the slot, every probe under a time limit; a probe records an effect, not only a return code; nothing is fetched (the data are `sysuse` files and rows drawn with a set seed in the script); no persistent setting is changed.

> Part of: WP-57b (treatment effects, irtgraph, bayesgraph, bmagraph; the split is P4-2's) · Items: W0, T-57.8, T-57.9, T-57.12 (57b's part), T-57.13 · Risk: red · Batch: 57b.0 · Depends on: WP-57a closed · Blocks: every other section of 57b · Case-id prefix: Q57b01 (no case; S00's Q57b00-1 comes from the template)

## Overview

**What is missing today.**  `dash tebalance`, `dash teffects overlap`, `dash irtgraph`, `dash bayesgraph`, `dash bmagraph` and the graphs of the difference-in-differences, mediation and cate commands are refused.  WP-57b has no truth script and no CHANGELOG heading.

**What is unknown today.**  The outline was written before the stored-points route existed (WP-55, WP-56) and before WP-57a widened it (paired coordinates, a graph drawn by an option, a graph matrix, weights).  The questions are WP-57a's: which of the 57b commands exist and draw in this Stata, what each draws (family, panels, plot types, how many graphs), what Stata refuses, which words it takes, and **which of them the route draws today, unchanged**.

## User stories
- US-57b-01.1 As the maintainer, I want every question of the outline answered by a run of Stata before any command is written, so that the sections are planned on what Stata does.
- US-57b-01.2 As the maintainer, I want to know what the route gives for free, so that I can rule how much of WP-57b is new work.

## Business requirements
- BR-57b-01.1 W0: `test/test_wp57b_truth.cscript` from the template, registered and placed; its S00 passes.
- BR-57b-01.2 CHANGELOG.md has `## 0.7.1, unreleased`, `### New in WP-57b` and one lead sentence.
- BR-57b-01.3 Every trial's answer is a table row in `.archplan/wp57b-trial-run.md` with its method and what was observed; a trial not run is said to be not run.
- BR-57b-01.4 Proposals (A-numbers from A-87) and questions are put to the maintainer; no other section starts before the rulings.

## Technical requirements
- TR-57b-01.1 (W0) `test_wp57b_truth.cscript` = the template with 57b (tallies `_w57b_`, one block alone by `WP57b_ONLY`, case ids `Q57b<MM>-<k>`); `scripts/cert_shards.py add`; the runner's block 98; `cert_shards.py check` rc 0.
- TR-57b-01.2 `test/cert_teib_data.do`: `tb_data <which>`, the data and the model a case starts from (as `cert_mvqc_data.do`'s `mq_data`).
- TR-57b-01.3 `scripts/extract_teib_truth.do`, parts by `TEIB_ONLY`: S the cases (each command plain and with the options that change what is drawn), E the refusals (no estimates, the wrong estimates, `||`, `by()`, `addplot()`), W the words.  The case runner is `mx_case`; the logs are read by `scripts/tsst_truth.py --prefix teib`.  Fixture `test/fixtures/teib_cases_truth.json`.
- TR-57b-01.4 The route trial: in a scratch copy of the tree, each new first word is pointed at `_dash_cmd_stata_points`, and every case of part S that drew is run through dash: return code and message; a saved page beside Stata's picture for at least one case a command, looked at.
- TR-57b-01.5 T-57.8: how many graphs each `bayesgraph` kind leaves and under which names, with one chain and two; page size at 10,000 draws.  T-57.9: `bmagraph varmap`'s plot types, read from the graph.  T-57.13: `estat coefplot` after `hdidregress`.

## Test plan
No test is added: S00 is the scaffold.  The fixture is read by the sections that build the commands.

## Tasks
1. W0; the data program; the measuring script; run its parts; fixture; commit.
2. The route trial and its pictures.
3. The record, the proposals and the checkpoint.

## As built

(to write at the batch's close)

## As built (13dec2026)

- W0, the measuring script, the data file and the fixture: `761b3438` (253 cases; no setup failed).
- Route trial in a scratch copy (fifteen first words): 130 drawing cases; 73 pages built, 11 rc 0 without a page, 46 refused in seven ways.  25 pairs drawn and looked at: 17 look like Stata's graph, 3 differences seen, 5 with no page.
- Record with answers, proposals A-87 to A-92 and questions Q-57b.1 to Q-57b.3: `.archplan/wp57b-trial-run.md`.
- Checkpoint: no other 57b section starts before the maintainer's rulings.
- Not run: full suite, cert tiers, arch-check.
