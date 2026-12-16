# UltraPlan Research -- WP-52 onward

> **Note of 03dec2026: read this first.**  This file is a record of research at commit `965e20a2`, written 24nov2026 **before the architecture consolidation** (ARCH-0 to ARCH-8, merged to main; main at `a744871a`).  It was not rewritten.  **Every `file:line` anchor in it to `dash.ado`, `dash_parse.mata` or `dash_render.py` is stale**, and so are the sizes and counts it quotes.  What it says a piece of code does is still a guide; where it says the code is, is not.
>
> To find a name now:
>
> - `grep -n "<name>" dash.ado dash_parse.mata dash_render*.py tables/* scripts/gen_tables.py`
> - `scripts/render_parts.py` for the renderer's files (`--joined` writes the whole renderer's text; `--tests <part>` names one part's tests).
> - `.archplan/names-moved.md` for a name that no longer exists: it lists each name the consolidation took away and the commit that removed it.
> - `.archplan/HANDOVER.md` for what the consolidation means for each part of this plan; `sections/index.md`, "Update of 03dec2026", for the decisions made from it (binding).

What changed structurally since this file was written:

| What | At `965e20a2` (as this file describes) | Now (main at `a744871a`) |
|---|---|---|
| The renderer | one file, `dash_render.py`, 95,036 lines | `dash_render.py` (guards and loader, 406 lines) plus 19 parts `dash_render_<name>.py`, run in one namespace in the order of `_DASH_RENDER_PARTS` |
| The served application | `dash serve` and `dash build, server` work; the served app is a copy of the source | both are refused (suspended 25nov2026); the served code is kept; served tests are in `test_<x>_served.py`, not collected and never run; one live page builder |
| `dash.ado`'s long programs | `_dash_plot` about 1,400 inline lines; 17,903 lines in all | staged programs: `_dash_plot` is 374 lines calling twelve `_dash_plot_*` stages, `_dash_process_segment` 361 lines calling eight `_dash_seg_*` stages; locals pass through `_dash_stg_put` and `_dash_stg_get`; one graph-option list, `_dash_gk_list`; 18,366 lines in all (`dash_parse.mata` 17,318) |
| Options, sub-options, plot types | hand-kept lists in several places | rows in `tables/` (`options.tsv`, `suboptions.tsv`, `plot_types.tsv`), written into the code by `scripts/gen_tables.py` between markers |
| A rule the page recomputes | written twice, in Python and in page JavaScript | written once, as the page's JavaScript, which the build also runs through an embedded engine (`py_mini_racer`; `_dash_js`); one filter callback a page (`_dash_filter_callback`) |
| Mappers | 44 separate `map_*` methods | 17 of the 44 plot types are rows of a family skeleton in `GlyphMapper` (for example `_map_fit` with `_FIT_ROWS`) |
| Test helpers | some written in more than one test file | in `test/<x>_helpers.py` and `test/common_helpers.py`; none is written twice |
| Tests of documents, wording, file lists, source text, the suite's scripts | present (`test_no_orphans.py`, `test_program_coverage_map.py`, `test_suite_cases_kept.py`, `test_test_tiers.py` and others) | deleted 03dec2026 (ruling U-2) |
| Required Python packages | no JavaScript engine | bokeh, numpy, pandas and `py_mini_racer` (the engine), all installed by `dash_setup` |

The findings on file layout, loading and the served app's source copy (topic 3 and section 2.3), on test time (topic 11) and on sibling files are overtaken by resolutions A-25, A-27 and A-28 of the index.  The record of 24nov2026 follows unchanged.

---

Three agents, 24nov2026. The detail, with file and line anchors, is in:

- `research/codebase.md` -- how dash is organised and what each new kind of graph has to touch (302 lines; anchors at head `965e20a2`).
- `research/stata-commands.md` -- every official Stata graph command outside twoway: syntax, how it draws, who computes, results left behind (482 lines).
- `research/bokeh.md` -- the Bokeh models for each new type, checked on 3.8 and 3.9 (15 sections; every claim marked run / source / doc / known).

Earlier measurements from the discussion (histogram and kdensity command against twoway, 21 SVG pairs) are in DISCOVERY.md R5.

## 1. Research topics

1. Command entry and the `graph` word (R1-R3).
2. Option parsing capacity and per-type option tables.
3. Python/Mata file layout, loading and the served app's source copy.
4. Graph families: syntax, defaults, scheme entries, error codes.
5. The other Stata commands: who computes (dash or Stata), how each draws.
6. Categorical axes, stacking, wedges, boxes in Bokeh.
7. Selection and hover on aggregated shapes.
8. Networks, maps, tiles, optional packages.
9. Composite types and interaction tools.
10. Bokeh 3.8 against 3.9.
11. Test time and guards.
12. Help, gallery, rulings numbering.

## 2. Findings by topic

### 2.1 Entry and dispatch
- `dash.ado:94-218` reads the first word and routes `kpi`, `image`, `build`, `clear`, `serve`, `notebook`; everything else goes to `_dash_plot`. `table` is a plot option, not a subcommand.
- `_dash_prefix_word()` (`dash_parse.mata:2182`, called at `dash.ado:125-129`) refuses `twoway`/`graph` spellings before routing. R3 needs a look-ahead there for `bar` and `dot` only.
- The 44 twoway types and their shortest spellings are in `_dash_expand_plottype_str` (`dash_parse.mata:4044-4107`); a word that is no type is refused at `dash.ado:7329-7348` with a literal `Supported:` list.
- Whether `dash gr bar` (Stata's own shortening of `graph`) is accepted is unruled.

### 2.2 Option parsing
- `_dash_parse_plot_opts` (`dash.ado:1306`) already holds as many options as Stata's `syntax` takes. Overflow options are peeled off first by `_dash_contour_split` and `_dash_label_split`; the histogram/kdensity command-only options need a third split of that kind.
- Every option table is keyed by twoway plot type (generated catch-all tables at `dash_parse.mata:10653`, 10926, 11401, 11658; `applies` at `dash.ado:4904`). The graph families need their own measured fixtures and tables.

### 2.3 File layout and loading
- `dash_render.py` is loaded by path as `_dash_render_export` with `sys.path` scrubbed (`dash.ado:9432`); a second module cannot be imported by name. `.py` files install to `PLUS/py`, the rest to `PLUS/d`.
- The served app is written by copying source: `ServerAppBuilder._glyph_layer_lines` (`dash_render.py:87640`) emits the mapper classes with `inspect.getsource` plus a hand-kept list of constants. Code in a new Python file is not in the served app until that generator is extended.
- Closed file and function lists guard the package: `test_packaging.py:315`, `test_no_orphans.py:52`, `test_program_coverage_map.py:36`, the `_dash_require_mata` list.
- Consequence: "new files, one per group" (DISCOVERY 6) is feasible but needs groundwork first: a loader for sibling modules and a served-app generator that reads them.

### 2.4 Renderer and registry
- `_dash_glyph_dispatch` (`dash_render.py:81219`) is the one dispatch table both modes read; `_dash_plot_type_names` feeds guards that fail for a type with no corpus entry.
- A plot-shaped graph registered through `_dash_register_graph` (`dash.ado:14230`) is picked up by build, serve and the notebook with nothing more. A non-plot kind needs marker globals, rows in `_dash_item_globals` (`dash_parse.mata:8140`) and a branch in `_dash_prepare_spec` (15971).
- Stata-computed points already have a path: `_dash_fit_points` (`dash.ado:13481`), `_fit_points_draw` (`dash_render.py:23243`), and the "not updated" cue from `_frozen_layer_tag(kind="fit")` (83085) and `_stale_cue_args` (86499). Model-based graphs reuse it.
- Histogram/kdensity under filters: the saved page recounts in `_FILTER_JS` (37988-41829) but keeps bin edges and the kdensity grid; the served app recomputes in Python.
- Nothing categorical exists: no `FactorRange`, wedges, stacking, hex tiles, network renderer, tiles or `TapTool`. Reusable: bar/rbar/histogram quads, `map_dot`, patches, text glyphs, value-labelled numeric ticks, histogram member-row columns, KPI statistics.
- Existing resource limits refuse with r(134); the new types' rule is warn-but-draw (DISCOVERY 4). Both stand: the existing limits are not changed.

### 2.5 Schemes
- The 26 `dash-*.scheme` files are translations generated from `scheme_truth.json`. `dash-stcolor.scheme` carries only a few pie/pbar/pbox lines and no `p#bar`/`p#box`/`p#pie` colour rows; `dash.sthlp:8554` says those directives are not carried. The scheme truth and generator must be extended for the families.
- Stata's entries are listed with s2color line numbers in `research/stata-commands.md` A; stcolor is `#include s2color` plus overrides.

### 2.6 Graph families (Stata)
- Layout lives in Stata's class files, so spacing, gaps, label placement and the box whisker rule must be measured from exported graphs, not read.
- Error codes measured (A.9): 198 "graph specification required", 109 string variable, 101 iweights, 198 more than three over(), 102 matrix with one variable. With no observations bar gives r(2000) but box, pie and matrix return 0 with a message or an empty graph.
- Unexplained: `graph matrix price mpg, half diagonal(a b c)` gave "option half not allowed" r(198); re-measure.
- Family reuse inside Stata: `tebalance box` calls graph box; `loadingplot` and `scoreplot` call graph matrix.

### 2.7 The other Stata commands
- Classification of the listed commands: T (drawn from data, dash computes) 32; S (Stata computes the points from model results) 43; C (own drawing code) 2: meta forestplot and grmap; plus the `risktable` of sts graph. corrgram draws nothing (its graphs are ac and pac).
- T: histogram, kdensity, qnorm, pnorm, qqplot, quantile, symplot, gladder, qladder, spikeplot, dotplot, roctab, roccomp, ac, pac, cumsp, pergram, xcorr, wntestb, xtline, fcast graph, sts graph curves, ltable, biplot, cluster dendrogram, cchart, pchart, rchart, xchart, shewhart, serrbar, cusum.
- S: regression diagnostics (rvfplot, rvpplot, avplot, avplots, cprplot, acprplot, lvr2plot), lroc, lsens, rocplot, rocregplot, irf graphs, estat sbcusum, stcurve, stphplot, stcoxkm, marginsplot, multivariate postestimation plots, irtgraph, bayesgraph, tebalance, teffects overlap, power/ciwidth, lasso plots, meta funnel/labbe/galbraith/bubble.
- Hardest: meta forestplot (text columns in its own class, ~80 `fp*` scheme entries), grmap (1,583-line ado, hand-built legend, `grmap, activate`), sts graph (5,393 lines, risk table), marginsplot and power/ciwidth (dimension rules), bayesgraph (4,398 lines), rocregplot (3,856 lines), dotplot (own stacking).
- Layout needs that recur (B.15): `graph combine` with shared outer titles (11 commands); a second axis used only for labels at computed values (qnorm grid, control charts, pergram, cumsp, xcorr); `graph addplot, norescaling`; data-driven forced aspect; weight-sized markers.
- cluster dendrogram is `twoway pcspike ..., pstyle(dendrogram)` on computed segments: T, not C.
- New name clashes (measured): `lowess` and `lpoly` are twoway types and also commands whose picture differs (scatter + smooth + title and note). Needs a ruling. Not clashes: ac, spikeplot, dotplot, box, pie, qnorm.
- About 40 more official graph-producing commands exist beyond the discussed list (B.13): npgraph, fracplot, grmeanby, pchi, qchi, pkexamine, tabodds, strate/stci, stintphplot, stintcoxnp, estat gofplot, estat phtest plot, varstable/vecstable/estat aroots, estat acplot, bayesirf/bayesfcast/bayesvarstable, lpirf graphs, bmagraph, didregress and hdidregress estat plots, estat eventplot, estat effectsplot, categraph, ivqregress/sqreg coefplots, lateoverlap/latebalance, h2omlgraph, h2omltree, gsdesign/gsbounds, ml graph/plot, palette. Whether they are in scope needs a ruling.

### 2.8 Bokeh: categorical, stacked, boxes, wedges
- Same API on 3.8 and 3.9 for FactorRange (1-3 levels), dodge, jitter, factor_cmap, vbar/hbar, wedge/annular_wedge, segment/scatter boxes, ridgelines, strip plots.
- Draw long form: one source row per drawn bar segment, slice or box in one renderer, with coordinates computed in Python. `vbar_stack`/`varea_stack` make one renderer per series, so a tap selects the whole category; they also cannot do percent stacks, negative stacks or streamgraph baselines.
- A FactorRange passes numbers through (factor i sits at 0.5 + i*(1+padding)); unknown factors become NaN silently; duplicate factors throw in the browser.
- Wedge plots need a square frame (`frame_width`/`frame_height`). A rotated `Ellipse` glyph is wrong under unequal axis scales: draw confidence ellipses as parametric polygons.
- Open trial: FactorRange against a numeric axis with labelled ticks inside dash's `_make_figure_body`, which may assume numeric ranges.

### 2.9 Selection and hover
- A Bokeh selection is row indices of the glyph's own source. "Click a bar highlights its rows elsewhere" needs dash's own shape-to-rows map (the histogram member-row columns are the precedent).
- Hit-testing by shape (identical in both versions): bars and hex tiles take tap and box but not lasso/poly; wedges and ellipses take tap and hover only; MultiLine (network links, parallel coordinates) takes tap and hover only; Patch/VArea/HArea hover as one object; Patches/MultiPolygons take everything. The plan states per type what linked selection means.

### 2.10 Networks, maps, packages
- GraphRenderer: one hit policy per renderer (hover reads node fields or link fields, not both), no labels or arrowheads (add Text and extra glyphs), `figure.graph` refuses a plain dict layout, id types must match.
- Circular and force-directed layouts run in numpy alone (dense; fine to about 2,000 nodes). Only `from_networkx` and other layouts (Kamada-Kawai, spectral, hierarchical) need networkx. networkx 3.5 is present under Stata's Python here, absent under the the package manager test Python. `dash_setup` no longer has optional-package state; it must be added.
- Maps: `_shp.dta` does not mark holes (classify rings by signed area); `patches` has no holes, `multi_polygons` does. ScaleBar on Web Mercator overstates distance by 1/cos(latitude).
- Tiles: 17 no-account providers resolve identically in both installed xyzservices versions. OpenStreetMap's own servers may refuse pages opened from a file on disk (unverified); CartoDB is the safer first entry in the free list. Non-Mercator projections would need another package: out of scope.

### 2.11 Composites and tools
- Treemap (Quad + squarify; avoid `Block`, fixed on reversed axes only in 3.9), waterfall, candlestick, radial bars, streamgraph: glyphs only, same on both versions.
- Parallel coordinates: axis brushing in Bokeh's gallery uses a custom TypeScript tool; the workaround is an invisible vertex scatter plus a callback.
- RangeTool, CrosshairTool (linked through shared Spans), TapTool, PolySelectTool, ScaleBar, play button (Toggle + CustomJS timer on a saved page; periodic callback on a served one): available in 3.8 and 3.9.
- Scatterplot matrix: 144 panels took 4.8-6.1 s to build and serialise in Python (64 panels 2-2.5 s); the warn-but-draw cap for matrix matters.

### 2.12 Bokeh 3.8 against 3.9
- `figure.hexbin`/`bokeh.util.hex.hexbin`: 3.8 needs pandas and returns a DataFrame; 3.9 returns `HexBinResult`. dash bins itself with `cartesian_to_axial` + `np.unique`.
- 3.9-only (not to be used): `*text_outline_width`, `Step.pad_before/pad_after`, `Markdown` widget, Cartopy figure methods.
- No differences in the other models, tools, gridplot, graph, tile, ScaleBar or hit-testing code.

### 2.13 Tests, help, rulings
- The everyday run was 284.6 s on 13nov2026; the expected ~40 s of new tests does not fit before speed work. `test/test_suite_cases_kept.py` freezes case counts and must be updated with each addition.
- Whether `scripts/corpus/pairs.py`, `twoway_run.py` and `cert_svg.do` handle non-twoway Stata graphs is unchecked: an early task.
- The notebook rewriter's guard forbids writing `dash graph`; R3 requires it for bar and dot.
- Help sentences that become false: `dash.sthlp:2629`, 4090, 8554.
- The next free ruling number appears to be D93. No single list of D1..D92 exists.

## 3. Not verified

- Nothing was drawn in a browser by the research agents: looks, tool feel and size limits are unmeasured.
- Every "how it draws" entry for the Stata commands is from the ado text, not from a traced run.
- GitNexus was not queried by the codebase agent: run `impact` before any edit.

## 4. Conflicts between research and discovery

(recorded after the maintainer's review, below)

Maintainer's rulings on the research, 24nov2026:

| # | Finding | Ruling |
|---|---------|--------|
| C1 | `lowess` and `lpoly` are twoway types and also commands with a different picture | Same rule as histogram and kdensity: the bare form stays twoway's picture; any option only the command accepts gives the command's picture; the bare-form difference goes into the help. |
| C2 | Stata users shorten `graph` to `gr` | Accepted: whatever shortening of `graph` Stata itself accepts before `bar` and `dot`, measured against Stata. |
| C3 | About 40 further official graph commands | Included: npgraph, fracplot, fp plot; grmeanby, pchi, qchi; tabodds, strate, stci, pkexamine; stintphplot, stintcoxnp, estat gofplot, estat phtest plot(); varstable, vecstable, estat aroots, estat acplot; bayesirf graph/cgraph/ograph, bayesfcast graph, bayesvarstable, lpirf/ivlpirf graphs; gsdesign and gsbounds graphs; didregress estat trendplots, ptrends graph, grangerplot; hdidregress/xthdidregress estat atetplot, aggregation graph, coefplot; estat eventplot; estat effectsplot (mediate); categraph and estat series (cate); lateoverlap, latebalance density; ivqregress estat coefplot and waldplot, sqreg coefficient plot; bmagraph coefdensity, pmp, msize. |
| C4 | H2O graphs | Excluded: "no h2o related graphs will be supported" (h2omlgraph, h2omltree). |
| C5 | Utilities (palette, ml graph, ml plot, rreg graph) | Not chosen: outside this plan. |
| C6 | New files per group against the single loaded Python file and the served app's source copy | No conflict with the answer; the loader and the served-app generator are extended as groundwork in the first work package. |
| C7 | Existing limits refuse with r(134); new types warn but draw | Both stand; existing limits are unchanged. |

Research reviewed by the maintainer 24nov2026: "Yes, go on to planning."
