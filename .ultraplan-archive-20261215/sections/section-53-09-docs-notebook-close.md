# Section 53-09: Notebook rewriter, help, gallery, guide, version 0.3.0 and the close of WP-53

> Written 09dec2026 from `section-53-00-outline.md` (row 53-09) after batch 53.4 closed at `d5540c09` on `wp53`.  Batch 53.5.  Model: `section-52-08-docs-notebook-close.md`, whose decisions hold here unless this file says otherwise.

## Overview

`dash box`, `dash hbox`, `dash pie` and `dash matrix` are built (53-03 to 53-08).  This section makes them reachable from a notebook's Stata lines, documents them as one family with bar and dot, shows them in the gallery and the guide, steps the version to 0.3.0 and closes WP-53.

## Risk: [yellow] -- the rewriter is held row by row by its tests; the version step touches every shipped file

## Dependencies
- Depends on: 53-04, 53-06, 53-08 (all landed).  Blocks: WP-54.  Batch 53.5, alone.

## User stories
- US-53-09.1 (US-53.6) As a notebook user, under `%dash on` my `graph box`, `graph hbox`, `graph pie` and `graph matrix` lines are drawn by dash.
- US-53-09.2 As a reader of the help, I find the four commands beside bar and dot: how each is typed, what a click, hover, table and filter do, what differs from Stata and what is not drawn.
- US-53-09.3 As a visitor of the site, I see Stata's picture beside dash's for each of the four commands, and a guide example I can copy.

## Business requirements
- BR-53-09.1 A line Stata takes as `graph box|hbox|pie|matrix ...` (with `gr`, and `mat`..`matrix`) is rewritten to `dash <word> ...`; every line Stata refuses, a family word with nothing after it, and a bare `box`/`pie`/`matrix` line are left to Stata (a bare `matrix` is Stata's matrix command).
- BR-53-09.2 The help says only what is true of the build; every BUGS.md entry opened in WP-53 is Fixed, ruled (D-number) or named in the help (WE.1).
- BR-53-09.3 Every gallery row is the Stata command of a judged image pair (scripts/corpus/family_pairs.jsonl).
- BR-53-09.4 Version 0.3.0 in every shipped file that carries a version; CHANGELOG `## 0.3.0, 09dec2026`.
- BR-53-09.5 The closing suites (WE.4) run only on the maintainer's word; no test of documents, wording or sizes is written (A-26).

## Technical requirements

### DC-1: the rewriter (dash_magic.py)
- TR-53-09.1 In `_match`, the branch that replaces the graph word with `dash` for `hbar` takes every first word of its own: `w2 in _FAMILY_FIRST_WORDS` (hbar, pie, box, hbox, mat, matr, matri, matrix, read from `_FIRST_WORDS`).  No function is added.  `_GRAPH_HBAR_WORDS` stays (the gallery reads it until DC-3 replaces that use).
- TR-53-09.2 `test/fixtures/dash_magic_rewrite.tsv`: family-8, -9, -10 become rewritten rows (`dash box mpg, over(foreign)`, `dash pie, over(rep78)`, `dash matrix mpg weight price`); new rows: `graph hbox`, `gr pie`, `graph mat`, a family word alone (`graph pie` with nothing after is Stata's error: left), a bare `matrix dir`, `box mpg` and `pie mpg` (left).  The existing tests are rewritten where their rule changes (test_dash_magic_rewrite.py TestHelpers::test_match, TestInvariants, TestTheTableFollowsStata; test_help_claims_notebooks.py::test_mixed_cells_and_subcommand_words), none added.
- TR-53-09.3 Measure first: `gr pie, over(rep78)` against `graph pie, over(rep78)` (the fixture's `same_graph_as_graph` is false for pie under `gr`): two SVG exports compared; `gr pie` is rewritten only if Stata draws the same graph.
- TR-53-09.4 Notebook: `scripts/make_notebook_e2e.py` gains one cell, `graph pie, over(rep78) title("Repair shares")`; `test/notebook_e2e_helpers.py` `_FRAME_TITLES` gains its title; the existing display-rule test of graph bar loops over both cells.  Run: `test/test_notebook_e2e.py` on `.venv-notebook`.
- TR-53-09.5 Truth: `test_wp53_truth.cscript` gains block S09 in the form of WP-52's S08: each rewritten fixture row runs under dash and leaves its family's graph; each row left returns Stata's measured code.

### DC-2: the help (dash.sthlp)
- TR-53-09.6 `Stata's other graph commands`: the lead names all seven commands and their syntax lines; the names table gains `dash box`, `dash hbox`, `dash pie`, `dash matrix` (`graph` is not typed: `dash graph box` is refused); the stray doubled `{pstd}` goes; Hover, Click and selection, The data table and Filters say what each of the four does (box: `table` taken, hover shows the five statistics; pie: neither `table` nor `hover()`; matrix: `table` and `hover()` as a scatter).  Each claim is read from the build (a saved page opened in headless Chrome, or the option table) before it is written.
- TR-53-09.7 `Differences from Stata's other graph commands`: its lead names the seven; new numbered entries: the command names of the four; a pie slice is its exact share (D110); the matrix is one graph (D111: zoom and pan move the whole matrix, one toolbar); filters (box and pie recomputed, matrix hides rows); jitter is not Stata's draw; sizes (`$dash_max_matrix_panels`).
- TR-53-09.8 `Unsupported options ...`: retitled `Unsupported options of Stata's other graph commands` (marker `unsupported_graph` kept; the viewerjumpto line follows); parts for box (`capsize()` draws nothing; the suboptions taken in silence, read from the table's rows marked 0), pie (none) and matrix (BUGS "the small remainder of its axis options").

### DC-3: the gallery
- TR-53-09.9 `scripts/pages_index.py` `FAMILY_LABELS` gains `box`, `hbox`, `pie`, `matrix` (`graph box` ...).  `gallery.family_page` reads the type's key from `dash_magic._FIRST_WORDS` through one table, key -> page (`gbar` graphbar, `ghbar` hbar, `gdot` graphdot, `gbox` box, `ghbox` hbox, `gpie` pie, `gmatrix` matrix).  `scripts/corpus/family_examples.txt` gains the Stata commands of the box, hbox, pie and matrix pairs of `family_pairs.jsonl` under scheme stcolor.  The existing tests of `family_page`, `family_dash`, `family_rows` and `panel_label` are extended in place.
- TR-53-09.10 Pages built with `scripts/corpus/gallery.py --families --only box hbox pie matrix --run <scratch>`, then `scripts/pages_index.py --gallery docs/gallery`.  A row dash refuses stops the build: it is removed from the list and named in the commit.

### DC-4: guide and README
- TR-53-09.11 `docs/guide/examples/graph-box.do`: `sysuse auto`; `dash box price, over(rep78) name(boxes)`; `dash pie, over(rep78) name(shares)`; `dash matrix price mpg weight, name(pairs)`; `dash build, layout(boxes shares \ pairs) link(_all) saving(graph-box.html) replace`.  Built with `scripts/guide_examples.py --only graph-box`; `docs/guide/guide.md` gains `## Box plots, pies and scatterplot matrices` before `## Jupyter notebooks`, and the notebook section's sentence names the four.  README's first paragraph names the four.  The page is opened once in headless Chrome: a canvas for each graph, no console error.

### DC-5: version
- TR-53-09.12 0.3.0 and 09dec2026 in the files WP-52's DC-5 stepped (dash.ado, dash.pkg, dash.sthlp, dash_parse.mata, dash_render.py, dash_render_serve.py, dash_setup.ado, dash_setup.sthlp, examples/feature_tour.do, examples/plot_types_tour.do) and dash_graph.mata.  dash.pkg's description names the four; `d KW:` lines for box, pie, matrix.  CHANGELOG heading `## 0.3.0, 09dec2026`.

### WE
- WE.1 every item has its CHANGELOG line; every BUGS.md entry opened in WP-53 is Fixed, ruled or named in the help.
- WE.2 page-open time of one page per type recorded in ROADMAP (the matrix record of 53-08; a box and a pie page measured the same way).
- WE.3 ROADMAP.md gains `## WP-53 · graph box, hbox, pie and matrix — DONE` in WP-52's form.
- WE.4 on the maintainer's word only: `make test-all PYTHON=/opt/homebrew/bin/python3.14`, then `make cert-release PYTHON=/opt/homebrew/bin/python3.14`.
- WE.5 `test_wp53_truth.cscript` moves to `_cert_release` (as `50cfa577` moved WP-52's).
- WE.6 commit `Close WP-53 (WP-53 WE)`; the maintainer's command is `git fetch . wp53:main`.
- WE.7 re-index; the maintainer is told to expand `section-54-00-outline.md`.

## Test plan
| What | Where | Tier |
| --- | --- | --- |
| rewrite rows | test/test_dash_magic_rewrite.py (fixture rows) | everyday |
| help's rewrite claim | test/test_help_claims_notebooks.py | everyday |
| a pie cell is one dash frame | test/test_notebook_e2e.py | notebook |
| rewritten rows run under dash | test_wp53_truth.cscript S09 | release |
| gallery functions | test/test_corpus_gallery.py | everyday |

## Tasks
1. DC-1: measure `gr pie`; rewriter, fixture, tests, notebook cell, truth block; commit.
2. DC-2: help; commit.
3. DC-3: gallery functions, example list, pages; commit.
4. DC-4: guide example, README; commit.
5. DC-5: version; commit.
6. WE.1-WE.3, WE.5; ask the maintainer about WE.4; close commit; WE.7.

## As built (09dec2026)
- DC-1 `46901894`: `_match` replaces the graph word for every word of `_FAMILY_FIRST_WORDS`; fixture family `family53` (15 rows; family-8..10 moved there); `family_cases(work, family, stem, more)`; truth S09 (Q5309-1, -2); notebook cell `gpie`.  `gr pie` measured equal to `graph pie` (clipPath ids alone differ).
- DC-2 `b3b42ba2`, `92be075c`: found and fixed on the way: `dash matrix, table` was refused and its table listed two variables.  Help: seven commands, Differences 1-11, the unsupported section retitled.  The three open BUGS entries of WP-53 are documented there.
- DC-3 `7a0209ac`: `FAMILY_PAGES` (key -> page), 97 commands, pages box (4.90 MB, 2.68 s), hbox (2.53 MB, 0.44 s), pie (3.88 MB, 1.96 s), matrix (6.55 MB, 1.83 s).
- DC-4 `c38861ca`: `graph-box.do`, guide section, README.
- DC-5 `c196bade`: 0.3.0, 09dec2026.
- WE: ROADMAP entry, Makefile line and the truth script's move to `_cert_release` are in the working tree, not committed: the close commit waits for the maintainer's answer on WE.4 (ROADMAP's gate line holds the placeholder `@@GATE@@`).
