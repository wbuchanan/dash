# Section 56-08: Notebook rewriter, help, gallery, guide, version 0.6.0 and the close of WP-56

> Written 11dec2026 after 56-07 landed at `0ce0fbfa` on `wp56`.  Batch 56.7.  Model: `section-55-11-docs-notebook-close.md`, whose decisions hold here unless this file says otherwise.

## Overview

The commands of WP-56 are built (56-02 to 56-07): the time-series graphs, `sts graph` with its risk table, the other survival and epidemiology graphs, and the recount under a filter.  This section makes them reachable from a notebook's Stata lines, documents them, shows them in the gallery and the guide, steps the version to 0.6.0 and closes WP-56.

## Risk: [yellow] -- many commands draw only with an option, or not with one; `sts` has subcommands dash refuses

## Dependencies
- Depends on: 56-02 to 56-07 (all landed).  Blocks: WP-57.  Batch 56.7, alone.

## User stories
- US-56-08.1 Under `%dash on` my `sts graph`, `ac`, `irf graph`, `stcurve` and the other lines of WP-56 are drawn by dash; a line that draws nothing in Stata (`sts list`, `ltable` without `graph`, `xcorr, table`) is left to Stata.
- US-56-08.2 A reader of the help finds the commands, what a filter does to each, what differs and what is open.
- US-56-08.3 A visitor of the site sees Stata's picture beside dash's for each command, and a guide example.

## Business requirements
- BR-56-08.1 A line is rewritten if and only if Stata drew the command's graph with that spelling (`test/fixtures/wp56_command_words_truth.json`).
- BR-56-08.2 The help says only what was measured or is held by a test; every BUGS.md entry opened in WP-56 is Fixed, ruled or named in the help.
- BR-56-08.3 Every gallery row is the Stata command of a judged image pair (`scripts/corpus/tsst_pairs.jsonl`).
- BR-56-08.4 Version 0.6.0 in every shipped file that carries one; CHANGELOG `## 0.6.0, 11dec2026`.
- BR-56-08.5 The closing suites run only on the maintainer's word; no test of documents, wording or sizes is written (A-26).

## Technical requirements
- DC-1 rewriter (`dash_magic.py`): the words are the first-words table's already.  New: the commands that draw only with an option (`ltable`, `strate`, `stci`, `pkexamine`, `varstable`, `vecstable`: `graph`; `tabodds`: `graph` or `ciplot`; `estat phtest`: `plot()`), those that do not draw with one (as measured), the words Stata draws from alone, and `sts` followed by a subcommand that is not `graph`.  Measurement: `scripts/extract_wp56_words_truth.do` -> `test/fixtures/wp56_command_words_truth.json`.  Fixture family `family56`; `test_group` loops over the new truth as it does over WP-55's.
- DC-2 help: the commands, what a filter does (counted again: `sts graph`, `ac`, `pac`, `xcorr`; kept and marked: the rest), the differences, the notebook table.
- DC-3 gallery: the commands' pages from `tsst_pairs.jsonl`.
- DC-4 guide: an example with a survival graph and a correlogram under a filter.
- DC-5 version 0.6.0, 11dec2026.
- WE as 55-11's: ROADMAP entry, the truth script in the release tier.

## Test plan
| What | How | Tier |
|---|---|---|
| A line is rewritten iff Stata drew it | `test_dash_magic_rewrite.py::TestTheTableFollowsStata::test_group` over `wp56_command_words_truth.json`; `TestRows` over `family56` | everyday |
| The help's examples and abbreviations | `test_abbreviations`, `test_help_claims_notebooks`, `test_smcl_runs` | everyday |
| The gallery builds | `test_corpus_gallery.py` | everyday |

## As built (11dec2026)

Batch 56.7 (56-08) done and WP-56 CLOSED 11dec2026 on `wp56`: rewriter 7a5d7ab7 (a notebook line of these commands goes to dash where Stata draws from it, measured in 198 lines; `dash stcurv`), version 0.6.0 and the risk table's titles kept whole in a larger graph 45428412, help, gallery (42 examples on 29 pages; no page for the four Bayesian graphs, whose `bayesirf create` empties the data in a frame other than the default), guide (`survival.do`) and ROADMAP 90247b85.  `test_wp56_truth.cscript` passes whole at 0.6.0 and is in the release tier.  Not merged or pushed; the closing suites and the notebook tier were not run; the output record was not re-taken.  Open in BUGS.md: `rowtitle(, justification(left))`, date tick labels of a narrow by() panel, xmlabel()/ymlabel() texts.  Next: WP-57a batch 57.0 (57-01: trial run).

Deviations: no notebook end-to-end cell was added (the notebook tier was not run); the gallery has no Bayesian page; a bug found on the guide page (risk table titles cut in a larger graph) was logged and fixed in the version commit.
