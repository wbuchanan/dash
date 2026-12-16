# PRD -- WP-52 to WP-60: Stata's other graph commands and Bokeh-only graph types, drawn by dash

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

> Approved section by section by the maintainer on 24nov2026.  Sources: `DISCOVERY.md` (51 questions, rulings R1-R9), `RESEARCH.md` (findings C1-C7 ruled), `research/codebase.md`, `research/stata-commands.md`, `research/bokeh.md`.

---

## 1. What We're Building

dash will draw every kind of graph Stata can draw, not only twoway graphs,
and several kinds Stata cannot draw at all.  Users put `dash` in front of
the command they already have: `dash pie`, `dash box`, `dash qnorm`,
`dash marginsplot`.  Only bar and dot keep Stata's `graph` word
(`dash graph bar`), because `dash bar` and `dash dot` already mean twoway's.
The new graphs are interactive like today's: hover, zoom, selection, filters,
in saved pages and notebooks.  Served dashboards follow when the served
application returns (it has been suspended since 25nov2026).  The work is
split into ten work packages, Stata's graphs first, then the Bokeh-only ones.

## 2. The Problem

Today dash stops at twoway.  A do-file that also uses `graph bar`,
`graph box`, `histogram ..., normal`, `marginsplot` or `sts graph` can only
be partly moved to dash, so a dashboard built from it is missing graphs or
mixes interactive graphs with static pictures.  Stata also has no ridgeline
or violin plots, treemaps, network diagrams or maps over a street-map
background, and no way to click, brush or play through a graph.  Bokeh,
which dash already draws with, offers all of these.  (Stata's sunflower plot
is the equivalent of a hexagon-binned plot; in dash, `dash sunflower` is
another name for `dash hexbin`.)

## 3. Who It's For

- **Stata users with existing code.**  They have do-files full of graph commands and want the same graphs, interactive, with the least retyping.  They expect Stata's options, error messages and stored results to behave as in Stata.
- **Dashboard builders.**  They write new dash code for a dashboard or report and want graph kinds and interactions Stata does not have, written in the same Stata style.
- **Notebook users.**  With `%dash on`, their graph commands are drawn by dash inside the notebook, including the new kinds as each arrives.
- **Readers of dashboards.**  They open a page without Stata and explore it; they need hover text that explains each shape and pages that open quickly.

Neither of the first two groups takes priority over the other.

## 4. What It Does

The work comes in ten work packages (WP; WP-57 is done in two halves, 57a and 57b), in this order.  Each must work in
saved pages and notebooks before it closes (every type is tested as a saved
page; a subset is also tested in a notebook and in a headless browser).  A type
may need Bokeh 3.9 or later; it then says so on an older Bokeh.

| WP | What users get |
|---|---|
| **52** | Groundwork (room for new option lists, new code files) and `dash graph bar`, `dash hbar`, `dash graph dot`, with `gr` accepted for `graph` |
| **53** | `dash box`, `dash hbox`, `dash pie`, `dash matrix`; every shipped scheme's bar, box and pie settings |
| **54** | The command forms of `histogram`, `kdensity`, `lowess`, `lpoly` (their extra options switch to the command's look), then `qnorm`, `pnorm`, `qqplot`, `quantile`, `symplot`, `gladder`, `qladder`, `spikeplot`, `dotplot`, `pchi`, `qchi`, `grmeanby` |
| **55** | Graphs from a fitted model: `rvfplot`, `rvpplot`, `avplot`, `avplots`, `cprplot`, `acprplot`, `lvr2plot`, `lroc`, `lsens`, `roctab`, `roccomp`, `rocplot`, `rocregplot`, `npgraph`, `fracplot`, `fp plot`, `marginsplot`, the quantile-regression plots (`estat coefplot` and `estat waldplot` after ivqregress, sqreg's coefficient plot) |
| **56** | Time series, survival and epidemiology: `ac`, `pac`, `cumsp`, `pergram`, `xcorr`, `wntestb`, `xtline`, `fcast graph`, `irf graph`/`cgraph`/`ograph`, `estat sbcusum`, `varstable`, `vecstable`, `estat aroots`, `estat acplot`, `bayesirf` graphs, `bayesfcast graph`, `bayesvarstable`, the `lpirf`/`ivlpirf` graphs; `sts graph`, `stcurve`, `stphplot`, `stcoxkm`, `ltable`, `stintphplot`, `stintcoxnp`, `estat gofplot`, `estat phtest, plot()`; `tabodds`, `strate`, `stci`, `pkexamine` |
| **57** | Everything else drawn through twoway: the multivariate plots (`screeplot`, `loadingplot`, `scoreplot`, `biplot`, `cabiplot`, `caprojection`, `mcaplot`, `mcaprojection`, `mdsconfig`, `mdsshepard`, `procoverlay`, `cluster dendrogram`), control charts (`cchart`, `pchart`, `rchart`, `xchart`, `shewhart`, `serrbar`, `cusum`), treatment-effect plots (`tebalance`, `teffects overlap`, didregress `estat trendplots`/`ptrends`/`grangerplot`, hdidregress and xthdidregress `estat atetplot`/`aggregation`/`coefplot`, `estat eventplot`, `estat effectsplot`, `categraph`, `estat series`, `lateoverlap`, `latebalance density`), `power`, `ciwidth`, `gsdesign` and `gsbounds` graphs, `irtgraph`, `bayesgraph`, `bmagraph` (coefdensity, pmp, msize, varmap), the lasso plots (`coefpath`, `cvplot`, `bicplot`), and the meta-analysis funnel, L'Abbe, Galbraith and bubble plots |
| **58** | The two with their own layout: `meta forestplot` and `grmap` (maps from Stata's shape datasets) |
| **59** | Bokeh-only graph types: `hexbin` (also reachable as `sunflower`), `heatmap`, `ridgeline`, `violin`, `ellipse`, `strip`, `stackarea`, `streamgraph`, `donut`, `radialbar`, `treemap`, `waterfall`, `candlestick`, `parallel` |
| **60** | `network` (four ways to supply links and node details), `map` (points and shaded areas, with an optional street-map background through `tiles()`), and interaction tools: an overview strip for zooming, crosshair, click to highlight, polygon select, scale bar, a play button on a slider; optional Python packages installed through `dash_setup` |

In every work package:

- Every option Stata accepts is accepted; one dash cannot draw is noted and listed in the help.
- Stata's error codes, messages and stored results are reproduced.
- `by()` works on every type; no new type can be overlaid with other plots.
- Filters re-calculate graphs drawn from data; graphs drawn from a fitted model stay as drawn and are marked "not updated".
- The notebook switch, the help file, the gallery and the guide are updated, and the version number goes up one step.

### The four ways to supply a network (WP-60)

1. Links in memory, node details in a frame: `dash network from to, ewidth(var) ecolor(var) elabel(var) nodes(framename, id(var)) nsize(var) ncolor(var) nlabel(var)`.
2. Both in named frames: `dash network, edges(framename, from(var) to(var)) nodes(framename, id(var)) ...`.
3. Dataset files: `dash network from to using links.dta, nodes(people.dta, id(var)) ...`.
4. A table of links: `dash network v1-vN, adjacency`, node details from other variables in the same rows.

### Names that mean two things in Stata

| Typed | Drawn |
|---|---|
| `dash bar`, `dash dot` | twoway's bar and dot, as today |
| `dash graph bar`, `dash graph dot` (or `gr`) | Stata's `graph bar` and `graph dot` |
| `dash histogram`, `dash kdensity`, `dash lowess`, `dash lpoly` with no command-only option | twoway's picture, as today |
| the same with any option only the command accepts | the Stata command's picture |
| `dash sunflower` | the same as `dash hexbin` |

## 5. How It Should Feel

A new graph looks like Stata drew it (measured against Stata, in every
shipped scheme), and the Bokeh-only types take their colours and fonts from
the same scheme so the page looks like one family.  Hovering over a bar, box,
slice or hexagon shows its group, its value with the statistic's name, and
how many rows are behind it.  Clicking one highlights the same rows in the
page's other graphs; nothing disappears.  The fold-out table under a graph
lists what is drawn: one line per bar, slice, box or bin.  Networks and maps
can be dragged, zoomed, hovered and clicked.  A page with a new graph opens
about as quickly as a twoway page of the same size, and when an input is
large enough to slow the browser, dash says so in a note and draws it anyway.

## 6. What It Connects To

- **Stata itself.**  For graphs drawn from a fitted model, Stata's own command computes the points and dash draws them; the same results and new variables are left behind as Stata leaves.
- **Stata's schemes and shape datasets.**  Bar, box and pie settings come from the active scheme; maps read the shape datasets `spshape2dta` writes.
- **Map services (only when asked).**  `tiles()` takes a name from a short list of free services needing no account.  dash shows the credit line the service requires, and the help says the page then contacts that service and needs internet.
- **Optional Python packages.**  Some network layouts need one; `dash_setup` installs it on request, and without it dash stops with a message saying how.
- **Notebooks, the gallery and the guide**, as today.

## 7. What It Does NOT Do

- No H2O machine-learning graphs (`h2omlgraph`, `h2omltree`).
- No community-written commands (`coefplot`, `binscatter` and the like).
- No utility displays: `palette`, `ml graph`, `ml plot`, `rreg`'s graph.
- Stata's petal-style sunflower picture is not reproduced (`dash sunflower` draws a hexbin).
- No prefix command (`dash:`), no second command name, and no `dash graph ...` beyond bar and dot.  `dash twoway ...` stays refused.
- No overlays that mix a new type with other plots.
- No change to what any command that works today draws, and no change to today's size limits.
- No re-fitting of models when a dashboard is filtered.
- No map files other than Stata's shape datasets, no map projections other than the standard web one, no paid or account-based map services.
- `graph combine`, `export`, `save` and `display` stay as they are.

Allowed (maintainer, 24nov2026, changing two earlier answers):

- **Heatmaps**, where Bokeh supports them: `dash heatmap` is a Bokeh-only type in WP-59.
- **Graph types that need Bokeh 3.9 or later.**  Such a type says so and tells the user how to update when it meets an older Bokeh; everything else keeps working on 3.8.

## 8. How We'll Know It Works

- **Drop-in:** for every covered command, a set of Stata command lines runs unchanged with `dash` in front, gives Stata's return code and message when Stata fails, and leaves the same stored results.
- **Same picture:** each graph type is compared with Stata's own output as an image pair, in every shipped scheme for the graph families.  Every difference is fixed, ruled as too small to see, or written into the help.
- **Nothing broken:** every existing test still passes, and the output record (the drawn models of a fixed set of today's commands, kept under both Bokeh versions) shows that today's commands, `bar`, `dot`, `histogram`, `kdensity`, `lowess` and `lpoly` among them, draw exactly what they draw now.
- **Where each graph is tested** (maintainer, 24nov2026; restated 03dec2026 while the served application is suspended): every graph type is tested as a saved page, by building the graph and holding it to Stata's measured answers.  A chosen subset per work package is also tested in a notebook, and in a headless browser for what only a browser shows (click highlighting, a filter's recount).  Nothing is tested in a served dashboard until the served application returns.
- **Speed:** the everyday test run stays under five minutes at every work-package close, and a page with a new graph opens about as fast as a comparable twoway page (measured once per work package).  Any budget for one command starts from `dash scatter` at 0.120 s in a Stata session (03dec2026).
- **Bokeh versions:** every type passes on the Bokeh it supports; a type that needs 3.9 is checked to stop with its message on 3.8.
- **Documented:** help, gallery, guide, changelog and version number are updated before each work package closes.

## 9. Business Model

Not applicable.  dash is a free, open Stata package and that does not change.

## 10. Risks & Concerns

1. **Matching Stata's layouts.**  The spacing of bars, boxes and pies is hidden inside Stata, so it must be found by measuring, as twoway's was.  This is slow, and some differences will need the maintainer's ruling.
2. **Test time.**  The everyday run must stay under five minutes.  It took 182 seconds at the close of the architecture consolidation (03dec2026) and has not been timed since, so there is room, and the speed work and the per-package allowance first planned for WP-52 are withdrawn.  The plan still adds many tests: the run's time is recorded at each package's start and close when the maintainer asks for the run, and a slow test moves to the batch or release tier.
3. **Size of the job.**  About 150 Stata commands and 16 new graph types.  A few are very large on their own (`sts graph`, `marginsplot`, `bayesgraph`, `meta forestplot`, `grmap`), so later packages may need splitting once measured.
4. **Plumbing.**  The renderer is a loader file plus parts that run as one program.  A new group of graph types is a new part, and a mistake in how it is added affects every existing graph, so each step is checked against the output record.  (Copying new code into served dashboards waits until the served application returns.)
5. **Selection is uneven.**  Some shapes cannot be lasso-selected or can only be clicked, so "linked selection as twoway" will mean slightly different things per type and must be explained.
6. **Outside services.**  Map backgrounds depend on services that can refuse or change; one popular service may not work from a saved file.  Untested in a browser so far.
