# Section 55-11: Notebook rewriter, help, gallery, guide, version 0.5.0 and the close of WP-55

> Written 11dec2026 from `section-55-00-outline.md` (row 55-11) after the open items were fixed at `bd13e309` on `wp55`.  Batch 55.6.  Model: `section-54-12-docs-notebook-close.md`, whose decisions hold here unless this file says otherwise.

## Overview

The nineteen commands of WP-55 are built (55-02 to 55-10).  This section makes them reachable from a notebook's Stata lines, documents them, shows them in the gallery and the guide, steps the version to 0.5.0 and closes WP-55.

## Risk: [yellow] -- the rewriter gains lines with nothing after the command word and two-word commands

## Dependencies
- Depends on: 55-02 to 55-10 (all landed).  Blocks: WP-56.  Batch 55.6, alone.

## User stories
- US-55-11.1 (US-55.6) Under `%dash on` my `marginsplot`, `rvfplot`, `avplots` and the other model graph lines are drawn by dash, right after the model or `margins` in the same cell.
- US-55-11.2 A reader of the help finds the nineteen commands, what a filter does to each, what differs and what is open.
- US-55-11.3 A visitor of the site sees Stata's picture beside dash's for each command, and a guide example.

## Business requirements
- BR-55-11.1 A line is rewritten if and only if Stata drew the command's graph with that spelling (`test/fixtures/wp55_command_words_truth.json`): a command word alone where Stata draws from it alone; `roctab` and `roccomp` only with `graph`; `lroc` and `lsens` not with `nograph`.
- BR-55-11.2 The help says only what was measured or is held by a test; every BUGS.md entry opened in WP-55 is Fixed, ruled or named in the help.
- BR-55-11.3 Every gallery row is the Stata command of a judged image pair (`scripts/corpus/model_pairs.jsonl`).
- BR-55-11.4 Version 0.5.0 in every shipped file that carries one; CHANGELOG `## 0.5.0, 11dec2026`.
- BR-55-11.5 The closing suites run only on the maintainer's word; no test of documents, wording or sizes is written (A-26).

## Technical requirements
- DC-1 rewriter (`dash_magic.py`): the one-word commands are `_COMMAND_WORDS` already (the first-words table); new are `_ALONE_COMMAND_WORDS` (rewritten with nothing after them), `_TWO_WORD_COMMANDS` (`fp plot`, `estat coefplot`, `estat waldplot`: `dash ` in front), `_GRAPH_OPTION_WORDS` (`roctab`, `roccomp`: only with the option `graph`) and `_NOGRAPH_OPTION_WORDS` (`lroc`, `lsens`: not with `nograph`), the options' shortest spellings as measured.  Measurement: `scripts/extract_wp55_words_truth.do` -> `test/fixtures/wp55_command_words_truth.json`.  Fixture family `family55`; the existing `test_group` loops over the new truth; notebook cell: `margins` then `marginsplot` (the outline's notebook subset).
- DC-2 help: `cmdforms` gains the commands; `differences_cmd` the differences; the notebook table.
- DC-3 gallery: the nineteen commands' pages from `model_pairs.jsonl`.
- DC-4 guide: `model.do`, a regression with its diagnostics and a `marginsplot`.
- DC-5 version 0.5.0, 11dec2026.
- WE as 54-12's: ROADMAP entry, the truth script in the release tier.

## Test plan
| What | How | Tier |
|---|---|---|
| A line is rewritten iff Stata drew it | `test_dash_magic_rewrite.py::TestTheTableFollowsStata::test_group` over `wp55_command_words_truth.json`; `TestRows` over `family55` | everyday |
| `margins` then `marginsplot` in one cell | the notebook tier | on the maintainer's word |

## Decisions
- D-55-11.a `roctab` and `roccomp` without `graph`, and `lroc` and `lsens` with `nograph`, draw nothing in Stata: the line is left to Stata, so a cell prints Stata's table once and no note of dash's.
- D-55-11.b `estat coefplot` and `estat waldplot` are rewritten whatever model is in memory: dash runs Stata's own estat, so after a model Stata refuses the refusal is Stata's.

## Left open (BUGS.md)
- twoway: the texts of `xmlabel()` and `ymlabel()` are not painted (the maintainer's word, 11dec2026: left open).
- The served contour key (dash serve is suspended).
- `marginsplot, bydimension()`: the title's foot is covered by the panel headers when the graph is drawn narrow (found on the gallery page).

## As built (11dec2026)
- DC-1 `a9c0b9ac`: `_ALONE_COMMAND_WORDS`, `_TWO_WORD_COMMANDS`, `_top_options`, `_draws`; 88 lines measured; `family55` (27 rows); notebook cell `cmargins` (46 notebook tests passed).
- DC-2 to DC-4 `5bd4e383`: help `modelforms`, `differences_model`; gallery `fit:` lines (the setup is run again before a row's dash command, as e() and r() are the session's), 19 pages, 32 examples, 37.0 MB, none refused; `model.do` opened in headless Chrome, the filter moved, no page error.
- DC-5, WE `a9258b31`: 0.5.0, 11dec2026; ROADMAP entry; the truth script in the release tier.  The whole truth script passes at 0.5.0.  Closing suites not requested, not run; output record not re-taken.

## Lessons
- A hook reads the text of a heredoc: the name of a make target inside one blocks the command; write such files with the Write tool.
- The help's notebook table is read by a test that types each word of a row with two variables after it: conditions (with `graph`, without `nograph`) go in the paragraph under the table.
- The test of the help's abbreviations had failed since WP-54's `su:mmarize(` and nobody ran it: run the help tests when the help changes.
