# Section 57b-08: notebook rewriter, help, gallery, guide, version 0.7.1 and the close of WP-57b

> Batch 57b.7 · Risk: yellow · Depends on 57b-02 to 57b-07 · Model: section-57-09-docs-notebook-close.md

## User stories
- Under `%dash on` my `tebalance density age`, `estat atetplot`, `irtgraph icc`, `bayesgraph trace _all` and `bmagraph pmp` lines are drawn by dash; a line that draws nothing in Stata is left to Stata.
- A reader of the help finds the commands, what a filter does and what differs.
- A visitor of the site sees Stata's picture beside dash's for each command, and a guide example.

## Requirements
- Business: a line is rewritten if and only if Stata drew from it (`test/fixtures/wp57b_command_words_truth.json`, 151 lines); the help says only what was measured; every gallery row is a judged pair's command; version 0.7.1 everywhere.
- Technical: `dash_magic._SUBCOMMANDS` (second word, least letters, needs more) for categraph, irtgraph, bayesgraph, bmagraph; alone keys for the two-word commands; `estat aggregation` in `_DRAWS_WITH` (graph, whole).

## Test plan
- test_dash_magic_rewrite.py: group wp57b over the truth; rows family57b.
- test_help_claims_notebooks.py (the table row), test_abbreviations, test_smcl_runs; test_corpus_gallery.py.
- test_wp57b_truth.cscript whole at 0.7.1.

## As built (14dec2026)
- Commits 7c0e622f (rewriter), 94d72a4c (version, help), then gallery/guide/README/ROADMAP.
- Measured minima: categraph hist/gatep/iatep; irtgraph words whole; bayesgraph trace, ac, cusum, matrix whole, hist, kdens, diag; bmagraph pmp, varmap whole, ms, coefdens; estat aggregation's graph whole.
- Guide page checked under its filter in headless Chrome (26 of 33 renderers faded, status line, no script error); six gallery pages opened, three looked at.
- Deviations: no notebook end-to-end cell; `estat aggregation` is in the help's notebook paragraph, not its table row; Stata's help page names were checked with findfile (categraph's is cate postestimation).
- Not run: full suites, cert tiers, notebook tier, arch-check; no records re-taken.
