# Section 56-01: W0 and the trial runs of WP-56

> Written 11dec2026 from `section-56-00-outline.md`, after WP-55 closed at `a9258b31` (head of `wp55` `5c2d8fb6`, version 0.5.0, not merged to main; the closing suites were not run).

> Section 55-01's rules bind this section as written there, with `56` for `55`: one Stata at a time, through the slot, every probe under a time limit; a probe records an effect, not only a return code; nothing is fetched (the data are `sysuse` files and rows typed in the script); no persistent setting is changed; scratch copies of dash for trials of the code.

> Part of: WP-56 (time series, survival, epidemiology) · Items: W0, T-56.1..T-56.12 · Risk: red · Batch: 56.0 · Depends on: WP-55 closed · Blocks: 56-02 .. 56-13 · Case-id prefix: Q5601 (no case; S00's Q5600-1 comes from the template)

## Overview

**What is missing today.** WP-56 has no truth script, no CHANGELOG heading and no working branch.  `dash ac`, `dash sts graph` and the other 36 command forms are refused.

**What is unknown today.** The outline was written before WP-55 built its route (Stata's own command run without its graph; the plots, titles, notes, axis rules and legend read from the graph Stata made).  That route is general.  The first question of this trial is therefore one the outline does not ask: **which of the 38 forms does the route of WP-55 draw already, unchanged, and how far is each picture from Stata's?**  What the route cannot give is a graph that is counted again under a filter; the outline's class T asks that of 20 forms.  The rest is as the outline lists: each form's layers and text (T-56.1), Stata's errors (T-56.2), how far a calculation of dash's is from Stata's numbers (T-56.3, T-56.5), sts graph's options (T-56.4), steps in dash today (T-56.6), the risk table (T-56.7), the irf file (T-56.8), words (T-56.9), graphs that are options (T-56.10), root plots (T-56.11), sizes and speed (T-56.12).

## User stories
- US-56-01.1 As the maintainer, I want every question of the outline answered by a run of Stata before any command is written, so that the sections are planned on what Stata does.
- US-56-01.2 As the maintainer, I want to know what the existing route gives for free, so that I can rule how much of WP-56 is new calculation.

## Business requirements
- BR-56-01.1 W0: `test/test_wp56_truth.cscript` from the template, registered and placed; its S00 passes.
- BR-56-01.2 CHANGELOG.md has `## 0.6.0, unreleased`, `### New in WP-56` and one lead sentence.
- BR-56-01.3 Every trial's answer is a table row in `.archplan/wp56-trial-run.md` with its method and what was observed; a trial not run is said to be not run.
- BR-56-01.4 Proposals (A-numbers) and questions (Q-56.1 to Q-56.7 and any new) are put to the maintainer; no other section starts before the rulings.

## Technical requirements
- TR-56-01.1 (W0) `test_wp56_truth.cscript` = the template with 56; `scripts/cert_shards.py add`; the runner's block 96; `cert_shards.py check` rc 0.
- TR-56-01.2 (W0) Above `## 0.5.0, 11dec2026`: `## 0.6.0, unreleased`, `### New in WP-56`, and the lead sentence.
- TR-56-01.3 `scripts/extract_tsst_truth.do`, parts by `TSST_ONLY`: S the cases (each form plain and with each option that adds a layer: return code, graphs made, per graph its family, panels, twoway line, titles, and per plot its type, connect style and rows; r() names; what the run changed), E the refusals, W the words, I the irf file, N Stata's numbers for the comparisons of T-56.3 and T-56.5, Z sizes and speed.  Fixtures `test/fixtures/tsst_*_truth.json`.
- TR-56-01.4 The route trial: in a scratch copy of the tree, one first word is pointed at `_dash_cmd_stata_points` with the command read from a global, and every case of part S that drew is built as a saved page; per case: return code, note, and for the main forms an image pair.
- TR-56-01.5 Comparisons of T-56.3 and T-56.5 in a scratch Python file (doubles, as the page's arithmetic): largest absolute difference per quantity.

## Test plan
No test is added: S00 is the scaffold.  The fixtures are read by the sections that build the commands.

## Tasks
1. Branch `wp56` from `wp55`; W0; commit.
2. The measuring script; run its parts; fixtures; commit.
3. The route trial and its pairs.
4. The number comparisons.
5. The record, the proposals and the checkpoint.

## As built (11dec2026)

W0 `bb775f86`; script, fixtures and record `22a7c5e5`.  The route trial used a scratch copy of the tree (an override of a loaded program does not hold: dash loads its files itself).  Not done: keyed pair measurements, `ivlpirf`, dash's build and page-open times, the risk table's scheme entries, `wntestb`'s statistic, the smoothed hazard's default width and boundary kernels.

## Lessons

- `sysuse cancer` arrives `stset`: a not-stset probe needs `stset, clear`.
- `bayesirf create` needs `bayes, saving()`.
- A loop that calls `serset` clears r(): copy a timer's value first.
- The pair tool runs a row's setup inside a block: put program definitions in a do-file the setup runs.
