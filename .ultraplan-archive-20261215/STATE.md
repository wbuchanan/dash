# UltraPlan State: dash -- Stata's other graph commands and Bokeh-only graph types (WP-52 to WP-60)

> Auto-managed by UltraPlan. Do not edit manually.

---

## Current Position

- **Phase:** 6 of 6
- **Phase name:** 6-OUTPUT
- **Status:** complete
- **Last activity:** 2026-12-03 - Plan updated after the architecture consolidation (`sections/index.md`, "Update of 03dec2026": rulings U-1 to U-4, resolutions A-25 to A-36).  10 work packages; WP-52 in 7 sections to execute (52-02 retired) and 7 batches; 8 outlines.  Task and commit counts are in each section file's header.
- **Code state:** main at `a744871a`, pushed (03dec2026).
- **Next step:** PLAN CLOSED 15dec2026: WP-60 closed on `wp57` at version 0.10.0 (sections 60-01 to 60-09; ROADMAP.md, "The WP-52 to WP-60 plan -- CLOSED"); not merged or pushed, the closing suites not run (each on the maintainer's word).  Earlier: WP-55 CLOSED 11dec2026 on `wp55` at `a9258b31` (batch 55.6, section 55-11: rewriter `a9c0b9ac`, help/gallery/guide `5bd4e383`, version 0.5.0 and close `a9258b31`); not merged or pushed; closing suites not run, output record not re-taken.  Open in BUGS.md: twoway's `xmlabel()`/`ymlabel()` texts not painted (left open on the maintainer's word).  The `marginsplot, bydimension()` title row was fixed after the close at `5c2d8fb6` (head of `wp55`).  Next: WP-56 batch 56.0 (section 56-01 trial run; write the section file first).

---

## Progress

```
[==========] Phase 6/6: OUTPUT - COMPLETE
```

| Phase | Name | Status | Started | Completed |
|-------|------|--------|---------|-----------|
| 1 | UNDERSTAND | complete | 2026-11-24 | 2026-11-24 |
| 2 | RESEARCH | complete | 2026-11-24 | 2026-11-24 |
| 3 | PLAN | complete | 2026-11-24 | 2026-11-24 |
| 4 | REVIEW | complete | 2026-11-24 | 2026-11-24 |
| 5 | VALIDATE | complete | 2026-11-24 | 2026-11-24 |
| 6 | OUTPUT | complete | 2026-11-24 | 2026-11-24 |

---

## Idea

Based on the 23-24nov2026 discussion, develop a plan to extend dash to cover
the remaining graph commands available in Stata and to add graph types
available in Bokeh that Stata does not currently offer.

## Session History

| Date | Action | Details |
|------|--------|---------|
| 2026-11-24 | Created | /ultraplan (branch `wp52-graph-families-plan`); WP-51 plan archived to `.ultraplan-archive-20261124/` |
| 2026-11-24 | Phase 1 | UNDERSTAND complete: 51 questions, 8/9 categories (business model not applicable) |
| 2026-11-24 | Phase 2 | RESEARCH complete: 3 agents (codebase, Stata commands, Bokeh), 7 findings ruled |
| 2026-11-24 | Phase 3 | PLAN complete: PRD approved; WP-52 in 8 full sections (118 tasks, 32 commits); WP-53..60 as 8 outlines (90 planned sections) |
| 2026-11-24 | Phase 4 | REVIEW complete: 41 issues, 34 auto-fixed (A-1..A-24), 7 maintainer rulings (P4-1..7) |
| 2026-11-24 | Phase 5 | VALIDATE complete: 62 requirements traced, 2 gaps closed, 5 exclusions |
| 2026-11-24 | Phase 6 | OUTPUT complete: all files finalized; approved by the maintainer |
| 2026-12-03 | Update | Plan updated after the architecture consolidation (ARCH-0 to ARCH-8, merged to main; main at `a744871a`, pushed).  The rows above are the record of 24nov2026: their section, task and commit counts are those of that day. |

## Change Log (from /ultraplan update)

| Date | What Changed | Sections Affected |
|------|-------------|-------------------|
| 2026-12-03 | Scope is saved pages and notebooks while the served application is suspended (U-1, A-25); tests build graphs and hold them to Stata's answers only (U-2, A-26); section 52-02 retired, no allowance (A-27); new Python code is a renderer part, no sibling loader (A-28, A-29); first words and option tables are rows in `tables/` (A-30); `_dash_graph` calls the existing stages (A-31); the shape rule is page JavaScript run by the build through the engine (A-32); the output record proves existing commands unchanged (A-33); every anchor is a name, not a line | `PRD.md`, `PLAN.md`, `SUMMARY.md`, `VALIDATE.md`, `sections/index.md`, `sections/BRIEF.md`, 52-01 to 52-08, outlines 53 to 60; notes added to `RESEARCH.md` and `research/codebase.md`; two size lines in `DISCOVERY.md` |

11dec2026: WP-56 batch 56.0 (56-01 trial run) measured on `wp56` (`bb775f86`, `22a7c5e5`); checkpoint open: A-74 to A-80 and Q-56.1 to Q-56.8 in `.archplan/wp56-trial-run.md`.  Next after the rulings: batch 56.1 (56-02, the route made independent of the data in memory, with the time-series commands).

11dec2026: checkpoint 56.0 closed (A-74 to A-80 accepted, D124 to D131); batch 56.1 (56-02) done on `wp56` at `b64b36f9`.  Next: batch 56.2 (56-03: `fcast graph`, the irf graphs, `estat sbcusum`, `varstable`, `vecstable`, `estat aroots`, `estat acplot`, the Bayesian and lpirf forms).

11dec2026: batch 56.2 (56-03) done on `wp56` (thirteen commands; section file `section-56-03-forecast-irf-roots.md`).  Open in BUGS.md: by() with an empty y title 21 px left, aspectratio() with a side legend 43 px right, `irf cgraph` panels 25 px short, `dlabel`/`modlabel` labels not drawn, `bexpand` box.  Next: batch 56.3 (56-04: `sts graph` with bands and marks; marker labels from the serset).

11dec2026: open differences of 56-02/56-03 fixed on `wp56` (`89140a61`; bexpand closed under D72, `baeb5b31`).  Batch 56.3 (56-04) done on `wp56`: `dash sts graph`, `dash sts` (section file `section-56-04-sts-graph.md`).  Open in BUGS.md: the two-row legend of `sts graph, by() ci` 60 px wide; end tick labels of a narrow by() panel; xmlabel()/ymlabel() texts.  Next: batch 56.4 (56-05: the risk table of `sts graph`).

11dec2026: the legend of `sts graph, by() ci` fixed on `wp56` (a title wider than the plot narrows a legend beside it, as twoway does).  Next: batch 56.4 (56-05).

11dec2026: batch 56.4 (56-05) done on `wp56`: the risk table of `sts graph` (extra x axes under the plot, titles at the left; no scheme entries needed).  Open in BUGS.md: `rowtitle(, justification(left))` refused (Stata's nodraw rule).  Next: batch 56.5 (56-06).

11dec2026: batch 56.5 (56-06) done on `wp56`: the twelve other survival and epidemiology graph commands on the route; nothing left open.  Next: batch 56.6 (56-07: counting again under a filter).

11dec2026: batch 56.6 (56-07) done on `wp56`: counting again under a filter (D124) for `sts graph`, `ac`, `pac`, `xcorr`; nothing left open.  Next: batch 56.7 (56-08: docs and close).

11dec2026: Batch 56.7 (56-08) done and WP-56 CLOSED 11dec2026 on `wp56`: rewriter 7a5d7ab7 (a notebook line of these commands goes to dash where Stata draws from it, measured in 198 lines; `dash stcurv`), version 0.6.0 and the risk table's titles kept whole in a larger graph 45428412, help, gallery (42 examples on 29 pages; no page for the four Bayesian graphs, whose `bayesirf create` empties the data in a frame other than the default), guide (`survival.do`) and ROADMAP 90247b85.  `test_wp56_truth.cscript` passes whole at 0.6.0 and is in the release tier.  Not merged or pushed; the closing suites and the notebook tier were not run; the output record was not re-taken.  Open in BUGS.md: `rowtitle(, justification(left))`, date tick labels of a narrow by() panel, xmlabel()/ymlabel() texts.  Next: WP-57a batch 57.0 (57-01: trial run).

11dec2026: Batch 57.0 (57-01, trial run) measured 11dec2026 on `wp57` (cut from `wp56`; W0 25df5b07, script, fixture and record fb04d4d7; record `.archplan/wp57-trial-run.md`): every WP-57a form draws a twoway, by() or combined graph that the route reads, but `loadingplot`/`scoreplot` with three components (a graph matrix); of 134 drawing cases 63 draw through the route today (25 with a difference seen) and 71 are refused for seven causes (nodraw outside graph()/graphbounds(), pcspike/pcarrow stored plots, bicplot's label rule, funnelplot's metric(), coefpath/cvplot's graph name, graph matrix).  Proposed: A-81 to A-86; rulings asked: Q-57.6 (count again under a filter: the control charts, serrbar, cusum) and Q-57.1 to Q-57.5.  No section starts before the rulings.  Next: batch 57.1 (57-02), after the rulings.

12dec2026: Checkpoint of batch 57.0 closed 12dec2026 ("Accept A-81 to A-86 and count again for Q-57.6"): A-81 to A-86 accepted; D132 (Q-57.6, Q-57.4: under a filter the page counts again `cchart`, `pchart`, `rchart`, `xchart`, `shewhart`, `serrbar`, `cusum`, each only where its numbers equal Stata's; all else kept and marked); D133 (the maintainer's rule: every graph Stata produces is produced by dash wherever Bokeh can draw it; a difference seen is fixed, not accepted).  Q-57.3 not ruled, asked before 57-06.  WP-57a sections (A-86): 57-02 the route's fixes with the control charts, `serrbar`, `cusum`, `screeplot` (batch 57.1; `section-57-02-route-fixes-control-charts.md`); 57-03 `shewhart`, `cluster dendrogram`, `biplot` (57.2); 57-04 the other multivariate plots (57.3); 57-05 the meta plots (57.4); 57-06 `power`, `ciwidth`, `gsdesign`, `gsbounds` (57.5); 57-07 the lasso plots (57.6); 57-08 counted again under a filter (57.7); 57-09 docs and close (57.8).  Next: batch 57.1 (57-02).

12dec2026: Batch 57.1 (57-02) done 12dec2026 on `wp57` at `2b71448c`: `dash cchart`, `pchart`, `rchart`, `xchart`, `serrbar`, `cusum`, `screeplot` (`scree`) on the route; six of the route's seven refusals fixed (graph()/graphbounds() hold nodraw and name(): flags ingraph, inbounds; paired-coordinate plots stored with x2; meta funnelplot's plot types; name(<name>,); a label rule of one empty text; contours()); the commands the fixes are proved on are entered early (`biplot`, `cluster dendrogram`, `cluster tree`, `meta funnelplot`, `power`, `ciwidth`, `gsdesign`, `gsbounds`, `coefpath`, `cvplot`, `bicplot`, `loadingplot`, `scoreplot`) and finished in 57-03 to 57-07.  NOT built: TR-57.2.6, a graph matrix on the route (loadingplot/scoreplot of three components), left to 57-04.  Truth S02 (Q5702-2 to -4) passes; WP-55 and WP-56 truth scripts pass whole; 18 pairs of the seven commands inside D89.  Open in BUGS.md (six): xlabel("") refused by dash's own twoway; {txt:}/{res:}/{bind:} drawn as typed; gsdesign's legend; biplot's arrow labels and key; the dendrogram's bottom margin; the matrix form.  Suites not run.  Next: batch 57.2 (57-03: `shewhart`, `cluster dendrogram`, `biplot`).

12dec2026: Batch 57.2 done 12dec2026 on `wp57`: the six differences left by 57-02 fixed first (`e5f6f64e`: xlabel("") as twoway takes it, {txt:}/{res:}/{bind:} text, gsdesign's legend order and room, biplot's label places, the dendrogram's axis line, and a graph matrix read on the route: `loadingplot`/`scoreplot` of three components, TR-57.2.6), then 57-03 at `a2500d15`: `dash shewhart` on the route (a combined graph's panel keeps its second y axis's rules apart: g_ylabel2, g_ytick2); every measured form of `cluster dendrogram`/`cluster tree` and `biplot` draws.  Differences found and fixed: a y axis's upright tick labels centred on their ticks (page script `dash_axis_label_mid`), a tick label of two quoted strings as two lines, pstyle(p#arrow), a stored layer keyed by its own type (arrow keys), a grid of graphs with their own aspectratio().  Truth S03 (Q5703-1 to -3) passes; the WP-55, WP-56 and WP-57 truth scripts pass whole; option validation and program coverage pass; twelve pairs and two control pairs inside D89.  Open in BUGS.md: a marker or arrow label past the plot region's edge is cut there.  Suites, notebook tier and output record not run.  Next: batch 57.3 (57-04: the other multivariate plots).

12dec2026: Batch 57.3 (57-04) done 12dec2026 on `wp57` at `0b6c4425`: `dash cabiplot`, `caprojection`, `mcaplot`, `mcaprojection`, `mdsconfig`, `mdsshepard`, `procoverlay` on the route (loadingplot/scoreplot forms certified); fixed: a graph combine with a common scale keeps each graph's axes, a combined graph's graph keeps its xscale(range()), a panel keeps every xline() and a title's suboptions, by() with aspectratio() fits the graph's box (plain twoway too), a stored by() panel is shaped once; open in BUGS.md: `mdsshepard, separate` array about 8% smaller, `procoverlay, autoaspect` plot region 18 px for 27; suites not run; section file `section-57-04-other-multivariate-plots.md`.  Next: batch 57.4 (57-05: the meta-analysis plots; section file to write first).

Fixes after batch 57.3, 12dec2026 on `wp57` at `db313a1c`: the two open issues of 57-04 (mdsshepard, separate array; procoverlay, autoaspect strip): aspectratio() is the shape of what the plot region's margins leave, margins up to 49% a side, the frame placed by its drawn sides; the by() fit measures the rows' own height.

Batch 57.4 (57-05) done 12dec2026 on `wp57` at `cb25314f`: `dash meta labbeplot`, `meta galbraithplot`, `estat bubbleplot` on the route (`meta funnelplot` finished: by(), n()); stored scatters sized by Stata's weights; truth S05; 14 pairs D89. Open: a by() panel's label stands low in its strip (BUGS.md). Next: batch 57.5 (57-06: power, ciwidth, gsdesign, gsbounds; ask Q-57.3 first; section file to write first).

Q-57.3 ruled 12dec2026 (D134, the maintainer's words: "Marked like other kept graphs"): under a filter the power, precision and group-sequential graphs (`power`, `ciwidth`, `gsdesign`, `gsbounds`) are kept as drawn with the status line and the mark every kept graph has (D123); the proposal of no line and no mark is not taken.

- 12dec2026: batch 57.5 (57-06) done at 41e55edc on wp57; suites not run; next batch 57.6 (57-07 lasso plots).

- 13dec2026: batch 57.6 (57-07) done at 3d517dbf on wp57; suites not run; next batch 57.7 (57-08 counted again under a filter).

- 13dec2026: batch 57.7 (57-08) done at 29fc4ece on wp57; suites not run; next batch 57.8 (57-09 docs and close).

- Batch 57.8 (57-09) done and WP-57a CLOSED 13dec2026 on `wp57`: rewriter dc358c48 (a notebook line of these commands goes to dash where Stata draws from it, measured in 162 lines; `dash meta galbr`), version 0.7.0 108c5dcb (truth script in the release tier, shards rebalanced), help, gallery (52 examples on 30 pages), guide (`quality.do`), README and ROADMAP 59a87920.  `test_wp57_truth.cscript` passes whole at 0.7.0.  Not merged or pushed; the closing suites and the notebook tier were not run; the output record and stored model/page records were not re-taken.  Open in BUGS.md: a label cut at the plot region's edge; a by() panel's label low in its strip.  Next: WP-57b batch 57b.0 (trial run: treatment-effect plots, irtgraph, bayesgraph, bmagraph).
- 13dec2026: WP-57b batch 57b.0 (trial run, section 57b-01) done on `wp57`; record `.archplan/wp57b-trial-run.md`; awaiting rulings on A-87 to A-92 and Q-57b.1 to Q-57b.3; next batch 57b.1 (section 57b-02, the density and overlap plots) after the rulings.
- 13dec2026: rulings on the 57b trial run (A-87 to A-92 accepted); batch 57b.1 (57b-02) done on `wp57` at 762bd9b8; next batch 57b.2 (section 57b-03, the difference-in-differences, mediation and CATE graphs).
- 13dec2026: 910ff262 fixes the cut x tick label at a by() panel's left edge (outer y axis cell painted over it); open: white strip behind by()'s note under s2color.
- Batch 57b.2 (57b-03) done 13dec2026 on `wp57`: dash estat trendplots, grangerplot, atetplot, aggregation (graph), effectsplot and categraph on the stored-points route (flags goff, ingraphw; bar_size; per-panel lines; a combined graph's shared legend and common scales); truth block S03; 30 pairs; twoway label-merge fix (AD-10); three open differences in BUGS.md; next batch 57b.3 (section 57b-04, irtgraph).
- 13dec2026: the three differences of batch 57b.2 fixed on `wp57` (by() scale from Stata's graph; dash patterns in the width scale; lowered letters); open: a blank page for dash bar/rbar under by() (BUGS.md); next batch 57b.3 (section 57b-04, irtgraph).
- Batch 57b.3 (57b-04) done 13dec2026 on `wp57`: dash irtgraph icc, tcc, iif, tif on the stored-points route; a plot on a second y axis read from its own plot region (tif, se); truth block S04; 25 pairs agree; next batch 57b.4 (section 57b-05, bayesgraph).
- Batch 57b.4 (57b-05) done 13dec2026 on `wp57`: dash bayesgraph (seven kinds) on the stored-points route with graphics off; stored name, kdensity/fn_ options, per-plot bar widths, matrix series held once, a graph a chain; truth block S05; 34 pairs agree; open for a ruling: matrix of 4+ parameters at 10,000 draws refused r(920); next batch 57b.5 (section 57b-06, bmagraph).
- Batch 57b.5 (57b-06) done 14dec2026 on `wp57`: dash bmagraph pmp, msize, varmap, coefdensity on the stored-points route with graphics off (key c_bmagraph); route faults fixed: `||` between stored plots, `name(<name>, )`, value labels beside a list of values and on a horizontal plot's axis, a combined panel's own t2title/second axis/rule; Stata's working graphs dropped; truth block S06 (12 s); 16 pairs `bma-*` looked at, agree; before it 66c7e8dd: stored points kept off the macro (no size limit on a graph Stata draws; the r(920) refusal is gone, no ruling open) and two by() yrescale faults; suites not run, not merged; next batch 57b.6 (section 57b-07, graphs under a filter), then 57b-08 (documents, gallery, close at 0.7.1).
- Batch 57b.6 (57b-07) done 14dec2026 on `wp57`: under a filter every WP-57b graph is kept as drawn and marked (Q-57b.1), measured in headless Chrome on 24 filtered pages (data unchanged, caption and fitted-model status line, no script error); fixed: a bar's outline and an area's closing edges now fade with their layer (`_collect_frozen_layers`, all kept graphs), and `tebalance box` slivers (regression of 0d6ae649: Stata's 0-100 category scale on a box plot under by()); truth block S07 (11 s), Q57b02-2 extended; the kept-and-marked test covers the 15 WP-57b keys; suites not run, not merged; next batch 57b.7 (section 57b-08: documents, gallery, notebook words, close at 0.7.1; section file to write first).
- Batch 57b.7 (57b-08) done and WP-57b CLOSED 14dec2026 on `wp57` at 0.7.1: notebook rewriter 7c0e622f (151 lines measured, `scripts/extract_wp57b_words_truth.do`; subcommand spellings and what needs a parameter or variable), version 0.7.1 and help 94d72a4c (truth script in the release tier), gallery (38 examples on 14 pages, 32.8 MB), guide `effects.do`, README, ROADMAP in the commit after it; `test_wp57b_truth.cscript` passes whole at 0.7.1; not merged or pushed; closing suites and notebook tier not run; records not re-taken.  Next: WP-58 (see PLAN.md).
