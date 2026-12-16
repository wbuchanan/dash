# Section 54-12: Notebook rewriter, help, gallery, guide, version 0.4.0 and the close of WP-54

> Written 10dec2026 from `section-54-00-outline.md` (row 54-12) after batch 54.6 closed at `0155ded1` on `wp54`.  Batch 54.7.  Model: `section-53-09-docs-notebook-close.md`, whose decisions hold here unless this file says otherwise.

## Overview

The sixteen commands of WP-54 are built (54-03 to 54-11).  This section makes them reachable from a notebook's Stata lines, documents them, shows them in the gallery and the guide, steps the version to 0.4.0 and closes WP-54.

## Risk: [yellow] -- `dash`, the entry program of every command, reads a new marker

## User stories
- US-54-12.1 (US-54.6) Under `%dash on` my `qnorm`, `gladder` and the other distribution lines are drawn by dash.
- US-54-12.2 (P4-7) My cell's bare `histogram v`, `kdensity v`, `lowess y x`, `lpoly y x` gives the Stata command's picture.
- US-54-12.3 A reader of the help finds the sixteen commands, what differs and what is open.
- US-54-12.4 A visitor of the site sees Stata's picture beside dash's for each command, and a guide example.

## Business requirements
- BR-54-12.1 A line is rewritten if and only if Stata drew the command's graph with that spelling (`wp54_command_words_truth.json`).
- BR-54-12.2 The help says only what was measured or is held by a test; every BUGS.md entry opened in WP-54 is Fixed, ruled or named in the help.
- BR-54-12.3 Every gallery row is the Stata command of a judged image pair (`scripts/corpus/cmd_pairs.jsonl`).
- BR-54-12.4 Version 0.4.0 in every shipped file that carries one.
- BR-54-12.5 The closing suites run only on the maintainer's word.

## Technical requirements
- DC-1 rewriter: `_COMMAND_WORDS` (the twelve own words: `dash ` in front), `_BARE_COMMAND_WORDS` (histogram, hist, kdensity, lowess, lpoly: `dash __command ` in front), `_GRAPH_FAMILY_WORDS` (graph's second words, the commands left out).  `dash.ado` reads the marker off before anything is routed and takes the command's route for the four words whatever was typed.  Fixture family `family54` (24 rows); truth block S12; notebook cells `cqnorm`, `cgladder`.
- DC-2 help: `cmdforms`, `differences_cmd`; the notebook table.
- DC-3 gallery: `COMMAND_PAGES` (histogramcmd ...), `FAMILY_LABELS` gains sixteen pages; 66 commands.
- DC-4 guide: `distribution.do`.
- DC-5 version 0.4.0, 10dec2026.
- WE as 53-09's.

## Decisions
- D-54-12.a The marker's form (left open by P4-7): the word `__command` after `dash`, read off by value before the prefix check.  It is not documented as something to type; the help says a cell's echo shows it.
- D-54-12.b The spellings rewritten are the full words and `hist`: `d`, `l`, `lo`, `gl`, `h` run other Stata commands (describe, list, lookfor, global, help).
- D-54-12.c `graph qnorm mpg` is left to Stata (rc 4023); before this section the rewriter sent it to dash.
- D-54-12.d The gallery's command pages of the four type words are named `<word>cmd`: twoway's pages keep the bare names.
- D-54-12.e A notebook frame of a panel grid is named by the grid's title (`_dash_nb_title`).

## Left open (BUGS.md)
- An option of the command's own with empty parentheses (`lineopts()`) is refused where Stata takes it.
- The four entries left by 54-11's fixes.

## As built (10dec2026)
- DC-1 `5e06e85d`: rewriter, marker in `dash.ado`, fixture `family54`, truth S12 (Q5412-1 to -3), notebook cells; `_dash_nb_title` reads a grid's title.
- DC-2, DC-4 `2262ce8a`: help sections `cmdforms`, `differences_cmd`; `distribution.do` (opened in headless Chrome, the filter moved, no page error).
- DC-3 `b96b8572`: sixteen pages, 66 commands, 39.2 MB; none refused.
- DC-5 `69eda564`: 0.4.0, 10dec2026.  S02's two stale checks (written before lowess and lpoly landed) updated; the whole truth script passes.
- WE `99d093ea`: ROADMAP entry, the truth script in the release tier.  The closing suites were not requested and not run; the output record not re-taken.

## Lessons
- A truth block written while a command is idle must be re-run when the command lands (S02 stood wrong from 54-06 to the close).
- A test run given a file name that does not exist runs nothing and says "no tests ran": check the names.
- Do not edit dash's files while a gallery build runs.
- A ladder in a half-page cell stacks into one column (the reflow rule); seen only once a gallery page was opened.
