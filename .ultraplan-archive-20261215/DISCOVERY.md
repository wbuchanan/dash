# UltraPlan Discovery -- WP-52

## Project Idea

Based on the 23-24nov2026 discussion, develop a plan to extend dash to cover
the remaining graph commands available in Stata and to add graph types
available in Bokeh that Stata does not currently offer.

## Codebase Detection

- Codebase found: Yes (dash, a Stata package).
- Stack: Stata ado (`dash.ado`, 18,366 lines), Mata parser (`dash_parse.mata`, 17,318 lines), Python renderer (`dash_render.py`, a 406-line loader, plus 19 parts `dash_render_<name>.py` of 94,692 lines together; sizes corrected 03dec2026; Bokeh 3.8 under Stata's Python, 3.9 under the package manager 3.14), SMCL help (`dash.sthlp`), notebook magics (`dash_magic.py`).
- Today: 43 twoway mappers (`map_*`), subcommands `kpi`, `image`, `build`, `serve`, `clear`, tables, tabs, sliders, multi-choice filters, box and lasso select, colour bars, log and date axes, TeX labels, grid layouts.
- Not in dash today: categorical axes (`FactorRange`), stacked bars/areas, wedges, hex tiles, network renderer, map tiles, ellipses, Bezier/arc glyphs, `RangeTool`, `CrosshairTool`, `TapTool`, `ScaleBar`.
- Patterns: one work package (WP) per plan, sections `section-NN-MM-<slug>.md`, one truth cscript per WP, measured Stata truth, image pairs for drawn differences (D90), make test under 5 minutes, closed WPs' truth scripts move to cert-release.

## Rulings already made in the discussion (23-24nov2026)

- **R1.** New graph types use the `dash kpi` / `dash table` form: `dash pie`, `dash box`, `dash hbox`, `dash matrix`, `dash hbar`, `dash qqplot`, `dash gladder`, `dash marginsplot`, ... (dash replaces `graph`; for a standalone command dash goes in front).
- **R2.** Four names clash with twoway types dash already draws: `bar`, `dot` (graph families), `histogram`, `kdensity` (commands). `hbar`, `box`, `hbox`, `pie`, `matrix` do not clash.
- **R3.** The `graph` word is kept for bar and dot alone: `dash graph bar ...`, `dash graph dot ...`. `dash bar` and `dash dot` stay twoway. Every other `dash graph ...` and `dash twoway ...` stays refused.
- **R4.** No prefix command (`dash:`), no companion command, no option switch, no conversion of Stata's drawn graph.
- **R5.** `histogram` and `kdensity`: support both forms by accepting the command-only options on the existing types (maintainer, 24nov2026: "supporting both could easily be done by accepting the options that currently only appear for the bare command"). Measured: `histogram v` = `twoway histogram v, start(min) bin(k) plotregion(margin(b=0))`; `kdensity v` = `twoway kdensity v, n(min(50,N)) range(min-h max+h) ytitle(Density) xtitle(<label>) title("Kernel density estimate") note("kernel = ..., bandwidth = ...")`.
- **R6.** Standing rules carry over: no heatmap or sunflower of any kind (D40); lower case only; no Stata edition differences; a suite gate over 5 minutes is a defect; image pairs for every drawn difference (D90); imperceptible differences are not fixed (D89).

## Discovery Q&A

<!-- Categories: 9 total -->

### 1. Core Requirements - Batch 1

**Q: How should this plan be organised (graph families, ~50 other commands, Bokeh-only types)?**
A: One plan, several WPs run in order (WP-52 graph families, WP-53 commands, WP-54 Bokeh-only types, ...), each closed with its own gate.

**Q: For bare `dash histogram v` and `dash kdensity v`, which picture?**
A: Twoway's, as today. Any command-only option (normal, addlabels, student(), at(), ...) gives the Stata command's look. The difference goes into the help.

**Q: Which Stata graph commands outside the `graph` families?**
A: All of them: the ~50 that draw through twoway and the own-layout ones (meta forestplot, cluster dendrogram, biplot, grmap).

**Q: Which groups of Bokeh-only types?**
A: All four: statistical (hexbin, ridgeline, violin, ellipses, strip plots), composition (stacked areas/streamgraphs, donut/radial bars, treemaps, waterfall, candlestick, parallel coordinates), networks and maps (network diagrams, maps over web tiles), interaction tools (range tool, crosshair, click-to-drill, polygon select, scale bar, play button).

### 1. Core Requirements - Batch 2

**Q: How closely must the new Stata graph types match what Stata draws?**
A: Same standard as twoway: measured against Stata's output with image pairs; D89 (imperceptible) and D88 (version-only) differences are not fixed; every other difference is fixed or documented.

**Q: How much of each Stata command's option list in the first release of each type?**
A: Every option Stata accepts (drop-in). An option dash cannot draw is listed in the help's Unsupported section and noted when used.

**Q: An option Stata accepts but dash cannot draw?**
A: Draw and add a note naming it, as for twoway options today.

**Q: Syntax of the Bokeh-only types?**
A: Stata-style with dash's standard options: `dash hexbin y x [if] [in] [weight], options` -- title(), by(), scheme(), name(), legend(), axis, colour and line options.

### 2. Users & Context

**Q: Main user for the new graph types?**
A: Both equally: Stata users with existing code and people writing new dash code for dashboards. Neither takes priority in a design choice.

**Q: Model-based graphs (marginsplot, rvfplot, stcurve) on a filtered served dashboard?**
A: Keep as drawn, with the "not updated by this filter" cue dash already uses for fits drawn from Stata's own points.

**Q: Should `%dash on` in notebooks send the new commands to dash?**
A: Yes, as each type lands: each work package extends the notebook rewriter for the types it adds.

**Q: Community-written graph commands (coefplot, binscatter)?**
A: No. Official Stata commands only; community commands may be a later plan.

### 3. Integration Points - Batch 1

**Q: New Python packages for Bokeh-only types (network layouts, treemaps)?**
A: Optional packages: dash_setup can install extras (e.g. networkx); a graph type that needs one stops with a message telling the user how to install it.

**Q: Where do map shapes come from?**
A: Stata's shape datasets (`_shp.dta` from spshape2dta, as grmap uses), so existing grmap code works unchanged. No GeoJSON reader.

**Q: Web map tiles?**
A: Off unless asked for. Maps draw shapes and points only; a `tiles()` option turns a background on, and the help says the page then contacts the map service and needs internet.

**Q: How do users supply network data?**
A (own words): "provide other options for this that allow node and edge attributes to be passed as well."

**Follow-up Q: Which ways of supplying network data, with node and edge attributes?**
A: All four:
1. Edges in memory + node frame: `dash network from to, ewidth(var) ecolor(var) elabel(var) nodes(framename, id(var)) nsize(var) ncolor(var) nlabel(var)`.
2. Both in named frames: `dash network, edges(framename, from(var) to(var)) nodes(framename, id(var)) ...`.
3. Dataset files: `dash network from to using links.dta, nodes(people.dta, id(var)) ...`.
4. Adjacency matrix: `dash network v1-vN, adjacency`, node attributes from other variables in the same rows.

### 3. Integration Points - Batch 2

**Q: Who calculates for Stata's graph commands that need calculations?**
A: Mixed, by kind. Graphs drawn straight from the data (histogram, qnorm, quantile, ac, graph bar, graph box) are calculated by dash, so they update when a served page is filtered. Graphs drawn from a model's results are calculated by Stata and dash draws the points.

**Q: Where are the new graph types documented?**
A: All in dash.sthlp, with new sections (not separate help files).

**Q: Gallery and user guide?**
A: Yes, with each work package: each adds its types to the gallery and guide before it closes.

### 4. Edge Cases - Batch 1

**Q: Limits on inputs that make a page too heavy (500-slice pie, 30-variable matrix, 100,000-link network)?**
A: Warn but draw: above a measured cap dash adds a note and draws anyway.

**Q: Which new types may be overlaid with other plots?**
A: None. Every new type stands alone; overlays stay twoway-only.

**Q: by() on the new types?**
A: Yes, all of them: every Stata type where Stata allows it, and every Bokeh-only type.

**Q: Filters and linked selection on served dashboards for data-drawn types?**
A: Yes, same as twoway: filters re-calculate them and selection highlights the same rows across graphs, including the scatterplot matrix.

### 4. Edge Cases - Batch 2

**Q: When a Stata graph command would fail in Stata?**
A: Stata's return code and its one-line message, as for twoway today.

**Q: What is left behind after the dash version of kdensity, qnorm, sts graph, marginsplot runs?**
A: The same as Stata leaves: the same r() results and generated variables, plus dash's r(filename).

**Q: Missing values and empty groups in Bokeh-only types?**
A: Stata's conventions: rows with missing values left out; an all-missing group left out unless a `missing` option asks for it.

**Q: Errors in Bokeh-only types?**
A: Stata-style return codes (198, 111, 2000, ...) with one-line messages.

### 5. Quality Attributes

**Q: Keeping the everyday test run (`make test`) under 5 minutes (285 s today, ~40 s of new tests expected)?**
A: Speed work first, then a budget: the first work package starts by cutting the existing run to make room; each later work package has a fixed allowance in the everyday run and puts slower tests in the release run.

**Q: May a new type depend on something only Bokeh 3.9 has?**
A: No. Every type works on 3.8 and 3.9.

**Q: Which outputs must each new type work in before its work package closes?**
A: All three: saved page, served dashboard, inline in a notebook.

**Q: Page speed?**
A: No slower than today's: a page with a typical new graph opens about as quickly as a twoway page of similar size; each work package measures this once.

### 6. Existing Patterns

**Q: Where does the code for the new graph types go (dash_render.py is 95,000 lines)?** [Size as asked on 24nov2026; since 03dec2026 the renderer is a 406-line `dash_render.py` plus 19 parts of about 94,700 lines together.]
A: New files, one per group: separate Python and Mata files for the graph families, the other Stata commands and the Bokeh-only types, installed alongside the existing ones. Existing files change as little as possible.

**Q: Should the new Stata graph types read the schemes' bar, box and pie settings?**
A: Yes, every shipped scheme, measured against Stata, as twoway types do.

**Q: Where do the Bokeh-only types get colours, fonts and sizes?**
A: From the active Stata scheme, so they look like siblings of the Stata types.

**Q: How is the work carried out?**
A: As WP-31 to WP-51 were: sections in batches, agents in separate worktrees, commits merged to the working branch, tracking commits per landing, maintainer rulings between batches.

### 7. Preferences & Tradeoffs - Batch 1

**Q: Order of the work packages?**
A: Stata first, then Bokeh-only: groundwork and graph families, then histogram/kdensity options, then the other Stata commands, then the Bokeh-only types and interaction tools.

**Q: Which group of Stata commands first after the graph families and histogram/kdensity?**
A: Distributions and diagnostics (qnorm, pnorm, qqplot, quantile, symplot, gladder, spikeplot, dotplot, then rvfplot, avplot, lvr2plot and the like).

**Q: How are the Bokeh-only types' command names settled?**
A: Claude proposes a short lower-case name for every type in the PRD, checked against twoway's types and Stata's commands for clashes; the maintainer approves or changes the list there.

**Q: When does finished work reach main?**
A: After each work package closes: merged to local main when its closing gate is green; pushing and publishing stay the maintainer's call.

### 7. Preferences & Tradeoffs - Batch 2

**Q: Bokeh-only graphs that are variations of a Stata graph (donut = pie with a hole; stacked area)?**
A: Always a separate type name (`dash donut ...`), so Stata types accept exactly Stata's options for what they draw and nothing changes their picture.

**Q: If matching one Stata graph exactly costs far more than the rest (e.g. meta forestplot's text columns)?**
A: Stop and ask: the agent measures the difference with an image pair, reports the cost, and the maintainer rules (fix, document, or defer).

**Q: dash-only extra options on Stata graph types (hover text choices, click-to-filter on bars)?**
A: Yes, as dash-only options: Stata's options behave as in Stata; extras are added and documented as dash's own.

### 8. Monetization & Business Model

Not applicable: dash is a free, open Stata package and nothing about that changes (maintainer, 24nov2026: no, and no further questions on this). The answers that bear on delivery:

**Q: Map services for tiles()?**
A: The user names one from a short list of free services that need no account (e.g. OpenStreetMap, CartoDB); dash always draws the credit line each service requires. No service is the default; no user-configured or paid services.

**Q: Version numbers?**
A: One step per closed work package (0.2.0, 0.3.0, ...), each with a changelog heading.

**Q: Deadline?**
A: None. Quality and the test-time limit come first; work packages close when their gates are green.

### 9. Visual & UX Vision

**Q: On a served dashboard, what does clicking a bar, pie slice or box do?**
A: Highlights the same rows elsewhere: the click selects that group's rows and the page's other linked graphs highlight them, as box or lasso selection on a scatter does today. Nothing is filtered out.

**Q: Default hover text on aggregated types (bars, boxes, slices, hexagons)?**
A: Group, value and row count: the group's label, the drawn statistic with its name (e.g. mean of price = 6,165) and the number of rows behind it; boxes show median, quartiles and whisker ends.

**Q: Does the folded data table option (`table`) work under the new types?**
A: Yes, showing what is drawn: one row per bar, slice, box or bin for aggregated types; the data rows for point types, as today.

**Q: Default mouse actions on networks and maps?**
A: Pan, zoom, hover, select: drag to pan, scroll to zoom, hover for details, click to select and highlight links or the same rows in linked graphs.

## Discovery Summary

- Total questions asked: 51 (plus 6 rulings carried in from the 23-24nov2026 discussion)
- Categories fully covered: 1 Core Requirements, 2 Users & Context, 3 Integration Points, 4 Edge Cases, 5 Quality Attributes, 6 Existing Patterns, 7 Preferences & Tradeoffs, 9 Visual & UX Vision
- Categories partially covered: none
- Categories skipped: 8 Monetization & Business Model (not applicable; closed at the maintainer's instruction)
- Key themes identified:
  - One plan, several work packages, Stata first (graph families -> histogram/kdensity options -> distributions and diagnostics -> the remaining commands -> own-layout commands and maps), then the Bokeh-only types and interaction tools.
  - Entry: `dash <type>` everywhere; `dash graph bar` and `dash graph dot` are the only uses of the `graph` word; histogram/kdensity take the command-only options, which switch to the command's look.
  - Drop-in standard as for twoway: every Stata option accepted, Stata's errors and results reproduced, undrawn options noted, parity measured with image pairs, rulings on costly differences.
  - Bokeh-only types: Stata-style syntax, separate type names (never options on Stata types), styled from the active scheme, by() everywhere, no overlays, Stata's missing-value conventions and return codes.
  - Interaction: filters and linked selection as twoway; click highlights; hover shows group, value, count; table shows what is drawn; all three outputs (saved, served, notebook) per work package.
  - Engineering: new files per group; optional Python packages via dash_setup; Bokeh 3.8 floor; warn-but-draw size caps; speed work first then a per-WP test-time allowance; one version step, gallery and guide update, and merge to local main per closed work package; all help in dash.sthlp.
  - Data sources: maps from Stata shape datasets, tiles off unless named from a free list; networks from four input forms with node and edge attributes.

## Addendum after research (24nov2026)

- **R7.** `lowess` and `lpoly`: same rule as histogram and kdensity (bare form twoway's picture; command-only options give the command's picture).
- **R8.** `dash gr bar` / `dash gr dot`: Stata's own shortenings of `graph` are accepted before bar and dot.
- **R9.** Further official commands included (RESEARCH.md section 4, C3); H2O graphs excluded ("no h2o related graphs will be supported"); palette, ml graph/plot and rreg's graph are outside this plan.
- **R10.** `dash sunflower` is another name for `dash hexbin` (maintainer, PRD section 2: "Stata's sunflower plots are the equivalent of hexbin plots ... a user who types dash sunflower sees output produced by dash hexbin").
- **R11.** Heatmaps are allowed where Bokeh supports them (`dash heatmap`, WP-59); this lifts D40's ban for the Bokeh-only types. bmagraph's varmap kind, held back under D40, is therefore planned with bmagraph (WP-57).
- **R12.** Graph types that need Bokeh 3.9 or later are allowed; such a type says so on an older Bokeh. This replaces the answer "every type works on 3.8" (category 5).
- **R13.** Testing: every graph type is tested as a saved page; a subset per work package is tested in served dashboards and/or notebooks; graph types are not each tested in all three. This replaces the reading of "all three outputs" (category 5) as a test requirement for every type.

## Addendum after review (24nov2026)

- **R14 (P4-1).** Speed work finds 45 seconds; allowances 9 s for WP-52 and 4 s for each later work package.
- **R15 (P4-2).** WP-57 is split into 57a and 57b.
- **R16 (P4-3).** Under a saved-page filter a bar graph keeps its groups and order, re-counts values, and is marked only when a group emptied or the order would have changed; served dashboards re-form the groups.
- **R17 (P4-4).** A bar, slice or box is highlighted when any of its rows is selected.
- **R18 (P4-5).** Model-based graphs: "Read the numbers from the serset from the graph."
- **R19 (P4-6).** addplot() is accepted and drawn.
- **R20 (P4-7).** In a notebook with the switch on, a bare histogram, kdensity, lowess or lpoly command cell gives the command's picture.
- **Plan depth.** WP-52 in full; WP-53 to WP-60 as outlines, expanded when each starts.
