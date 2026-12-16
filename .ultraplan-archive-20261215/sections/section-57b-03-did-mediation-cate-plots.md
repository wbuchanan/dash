# Section 57b-03: the difference-in-differences, mediation and CATE plots (batch 57b.2)

Risk: yellow (six commands on one route; two of them refuse `nodraw` where the route passes it).

## Overview

`dash estat trendplots`, `dash estat grangerplot` (after `didregress`, `xtdidregress`), `dash estat atetplot`, `dash estat aggregation, graph` (after `hdidregress`, `xthdidregress`), `dash estat effectsplot` (after `mediate`) and `dash categraph histogram | gateplot | iateplot` (after `cate`) run Stata's own command without drawing, read the graph Stata built and draw it from Stata's points (the stored-points route, `_dash_cmd_stata_points`).  Depends on 57b-01 (the measured cases, `test/fixtures/teib_cases_truth.json`) and 57b-02 (the route's by() and box reading).  Rulings: D133 (every graph Stata produces), D123 (a fitted model's graph is kept as drawn under a filter), D117 (no graph option, no graph), A-88, A-89.

## User stories

- After `didregress` I type `dash estat trendplots` and see Stata's two panels, one legend at the right, the treatment time's line in each.
- After `hdidregress` I type `dash estat atetplot` and see a panel a cohort, each with its own first treated period marked; `dash estat aggregation, dynamic graph` draws the aggregated effects.
- After `mediate` I type `dash estat effectsplot` and read NIE, NDE and TE in the legend.
- After `cate` I type `dash categraph histogram` and the bars are as wide as Stata's.
- What Stata refuses, dash refuses with the same code.

## Business requirements

- BR-1: every measured form draws Stata's plots with Stata's points.
- BR-2: what the graph holds beside its points is drawn: bar widths, per-panel reference lines, the legend's labels, a combined graph's shared legend and common scales, typed titles.
- BR-3: `estat aggregation` without `graph` draws nothing and says so (D117); `gr`, `grap` are refused as Stata refuses them.
- BR-4: refusals code for code; short words as Stata takes them (`trendplot`, `atetp`, `aggreg`, `effectsp`, `hist`, `gatep`, `iatep`; `grangerplot` whole).
- BR-5: the user's `c(graphics)` and the model's results are as they were (`estat grangerplot, post` posts, as Stata's).

## Technical requirements

- TR-1: six rows in `tables/first_words.tsv`, programs `_dash_cmd_k_c_*` in `_dash_cmd.ado`, keys in `_dc_own` and `_DASH_CMD_KEYS`, lines in `_dash_family_overlay`.
- TR-2: flag `goff` (a command that refuses `nodraw`: run with graphics off, restored after); flag `ingraphw` (`graph` taken as a whole word only).
- TR-3: an `rbar` plot's width is the plot's `bar_size`; the histogram's own options are dropped from the ride and `pstyle(histogram)` added.
- TR-4: a by() panel's `_xylines` not in the command are added to that panel (`_dash_cmd_sp_addopt`).
- TR-5: a combined graph with `.legend.draw_view` set writes `pg_legend`; the renderer draws the panels under by()'s one legend at position 3.  `xcommon`/`ycommon`: each panel takes the scale Stata gave it.
- TR-6: `order(`" 4 "NIE" ..."')` is read as `order(...)`.

## Test plan

- Cert: `test/test_wp57b_truth.cscript` block S03.  Q57b03-1: 27 forms through `cert_stored` (points, plot counts, a text).  Q57b03-2: bar width, cohort lines, legends, scales, titles, `post`, no graph without `graph`, graphics unchanged.  Q57b03-3: 35 refusals code for code, 7 short words, 3 words cut too short.
- `test/cert_points.do`: `$cert_pt_nodraw` reads a command that refuses `nodraw`.
- Pairs: 30 rows in `scripts/corpus/teib_pairs.jsonl`, every picture looked at.
- Not here (57b-08): help, gallery, guide, the notebook rewriter's measured words.

## Tasks

1. Table rows, programs, keys, refusal lines.
2. Route: `goff`, `ingraphw`, bar width, panel lines, shared legend, common scales.
3. Truth block S03; pairs; records.

## As built (13dec2026)

- All tasks done as planned.  Also fixed on the way: dash's twoway lost the default labels for `ylabel(, format()) ylabel(0, add)` (`_dash_rep_merge`, test AD-10); a title typed again replaces the command's own in the ride.
- Checks: block S03 (45 s) and the WP-57b, WP-57, WP-56, WP-55 truth scripts whole, test_graph_family.cscript, test_suboption_reporting.cscript: all passed.  Python: test_cmd_forms, test_dash_magic_rewrite, test_cert_truth, test_dependency_guards, test_abbreviations, test_tables_generated, test_refusal_lines_p17, test_function_test_map, test_by_layout, test_axis_add, test_panel_grid: passed.  30 pairs looked at.
- The three differences found were fixed in a second commit (13dec2026): by() panels take Stata's scale; dash patterns grow with the picture's width; lowered Latin letters. The bold run on part of a title stays (D71). Open in BUGS.md: `dash bar y x, by(g)` saves a page that draws nothing (older).
- Not run: full suite, cert tiers, arch-check.
