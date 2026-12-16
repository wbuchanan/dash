# Section 57-09: Notebook rewriter, help, gallery, guide, version 0.7.0 and the close of WP-57a

> Written 13dec2026 after 57-08 landed at `29fc4ece` on `wp57`.  Batch 57.8.  Model: `section-56-08-docs-notebook-close.md`, whose decisions hold here unless this file says otherwise.

## Overview

The commands of WP-57a are built (57-02 to 57-08): the control charts, `serrbar`, `cusum`, `screeplot`, `cluster dendrogram`, `biplot`, the other multivariate plots, the meta-analysis plots, the power, precision and group-sequential graphs, the lasso plots, and the recount under a filter.  This section makes them reachable from a notebook's Stata lines, documents them, shows them in the gallery and the guide, steps the version to 0.7.0 and closes WP-57a.

## Risk: [yellow] -- four commands draw only with an option; `cluster` and `meta` have subcommands dash does not draw

## Dependencies
- Depends on: 57-02 to 57-08 (all landed).  Blocks: WP-57b.  Batch 57.8, alone.

## User stories
- US-57-09.1 Under `%dash on` my `cchart`, `screeplot`, `cluster dendrogram`, `meta funnelplot`, `power ..., graph`, `coefpath` and the other lines of WP-57a are drawn by dash; a line that draws nothing in Stata (`cusum ..., nograph`, `power` without `graph`, `cluster list`, `meta summarize`) is left to Stata.
- US-57-09.2 A reader of the help finds the commands, what a filter does to each, what differs and what is open.
- US-57-09.3 A visitor of the site sees Stata's picture beside dash's for each command, and a guide example.

## Business requirements
- BR-57-09.1 A line is rewritten if and only if Stata drew the command's graph with that spelling (`test/fixtures/wp57_command_words_truth.json`, 162 lines measured 13dec2026).
- BR-57-09.2 The help says only what was measured or is held by a test; every BUGS.md entry opened in WP-57a is Fixed, ruled or named in the help.
- BR-57-09.3 Every gallery row is the Stata command of a judged image pair (`scripts/corpus/mvqc_pairs.jsonl`).
- BR-57-09.4 Version 0.7.0 in every shipped file that carries one; CHANGELOG `## 0.7.0, 13dec2026`.
- BR-57-09.5 The closing suites run only on the maintainer's word; no test of documents, wording or sizes is written (A-26).

## Technical requirements
- DC-1 rewriter (`dash_magic.py`): the words are the first-words table's already.  New, as measured:
  - draw only with an option: `power`, `ciwidth` (`graph`, from `gr`), `gsdesign`, `gsbounds` (`graphbounds`, from `graphb`);
  - do not draw with one: the four charts and `shewhart` (`nograph`), `cusum` (`nograph`), `biplot` (`nograph`); `serrbar` takes no `nograph`;
  - draw from the word alone: `screeplot`, `scree`, `loadingplot`, `scoreplot`, `coefpath`, `cvplot`, `bicplot`, `cabiplot`, `caprojection`, `mcaplot`, `mcaprojection`, `mdsconfig`, `mdsshepard`, `procoverlay`; `cluster dendrogram`, `cluster tree`, `meta funnelplot`, `meta labbeplot`, `meta galbraithplot`, `estat bubbleplot`;
  - Stata takes `meta galbraithplot` from `galbr`: the first-words table follows (`tables/first_words.tsv`, generated blocks).
  - Fixture family `family57`; `test_group` loops over the new truth.
- DC-2 help: the commands, what a filter does (counted again: the charts, `serrbar`, `cusum`; kept and marked: the rest), the differences, the notebook table.
- DC-3 gallery: the commands' pages from `mvqc_pairs.jsonl`.
- DC-4 guide: an example with a control chart under a filter.
- DC-5 version 0.7.0, 13dec2026.
- WE as 56-08's: ROADMAP entry, the truth script in the release tier.

## Test plan
| What | How | Tier |
|---|---|---|
| A line is rewritten iff Stata drew it | `test_dash_magic_rewrite.py::TestTheTableFollowsStata::test_group` over `wp57_command_words_truth.json`; `TestRows` over `family57` | everyday |
| `dash meta galbr` | `test_wp57_truth.cscript` (the entry words' block) | cert |
| The help's examples and abbreviations | `test_abbreviations`, `test_help_claims_notebooks`, `test_smcl_runs` | everyday |
| The gallery builds | `test_corpus_gallery.py` | everyday |

## As built

Batch 57.8 (57-09) done and WP-57a CLOSED 13dec2026 on `wp57`: rewriter dc358c48 (a notebook line of these commands goes to dash where Stata draws from it, measured in 162 lines; `dash meta galbr`), version 0.7.0 108c5dcb (truth script in the release tier, shards rebalanced), help, gallery (52 examples on 30 pages), guide (`quality.do`), README and ROADMAP 59a87920.  `test_wp57_truth.cscript` passes whole at 0.7.0.  Not merged or pushed; the closing suites and the notebook tier were not run; the output record and stored model/page records were not re-taken.  Open in BUGS.md: a label cut at the plot region's edge; a by() panel's label low in its strip.  Next: WP-57b batch 57b.0 (trial run: treatment-effect plots, irtgraph, bayesgraph, bmagraph).

Deviations: no notebook end-to-end cell was added (the notebook tier was not run); the gallery pages were built twice, the second time from the version commit so each names it; `power`, `ciwidth`, `gsdesign` and `gsbounds` are in the help's notebook paragraph, not its table row (the table's test types each word with no option); cusum and the charts stop drawing from `no` on in the rewriter (Stata refuses what is shorter than it takes).
