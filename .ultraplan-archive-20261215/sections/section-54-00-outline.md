# WP-54 outline: command forms of histogram, kdensity, lowess, lpoly; distribution commands

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

> Read `index.md`, "Phase 4 review (24nov2026)", first: it amends this file where they differ.

> Version at close: 0.4.0 · Depends on: WP-53 closed · Risk: red · Planned sections: 12 · Subset tested in a notebook: `dash qnorm` (inline), `dash gladder` (the combined panel grid inline)

Sources: [S] = `../research/stata-commands.md`, [B] = `../research/bokeh.md`, [C] = `../research/codebase.md`; R5, R7 = `../DISCOVERY.md`.  Every "how it draws" entry of [S] B is from reading the ado text, not from a traced run ([S] D); W0 traces each one.

## Overview

After WP-53 every graph family is drawn.  Stata's standalone graph commands are not: `dash qnorm` is refused as "not a twoway plot type", and `dash histogram v, normal` is refused because `normal` is not an option of twoway's histogram.  The commands file set (`_dash_cmd.ado`, `dash_cmd.mata` and the renderer part `dash_render_cmd.py`; PD-52.2, A-28) does not exist yet: WP-52 creates only the families' set.

WP-54 does three things.

1. **Command forms (M4).** `dash histogram`, `dash kdensity`, `dash lowess` and `dash lpoly` with no command-only option draw twoway's picture exactly as today (A-33: the output record proves it).  With any option only the Stata command accepts, they draw the command's picture: its titles, notes, default layers and overlays.  The bare-form difference is written into the help.
2. **The framework for standalone commands.** A command is a plot-shaped graph (PD-52.5) with the key `c_<command>` (PD-52.1): data computed by dash, drawn as existing twoway layers, re-computed under filters (M8), with Stata's results and generated variables left behind (M7).  The three layout pieces that many later commands need ([S] B.15) are built once here: a panel grid with shared outer titles, an axis used only for labels at computed values, and a forced aspect ratio.
3. **Twelve commands** on that framework: `qnorm`, `pnorm`, `qqplot`, `quantile`, `symplot`, `gladder`, `qladder`, `spikeplot`, `dotplot`, `pchi`, `qchi`, `grmeanby`.  All are class T in [S]: drawn from data, computed by dash.

## Commands and types

| Typed | Key | Who computes ([S] class) | How it is drawn | Results left behind | Hardest part |
|---|---|---|---|---|---|
| `dash histogram v [, command-only option ...]` | `c_histogram` | dash (T) | Measured (R5): `histogram v` = `twoway histogram v, start(min) bin(k) plotregion(margin(b=0))`.  Layers per [S] B.1 (`h/histogram.ado` 243): the bars; `kdensity` a kdensity line with `lstyle(refline)` scaled by `area()`; `normal` a normal density with `lstyle(refline)` scaled by `area()`; `addlabels` a second histogram recast as scatter with invisible markers and height labels at 12 o'clock (3 o'clock when horizontal); `binrescale` re-bins per `by()` group | r(N), r(bin), r(width), r(start), r(min), r(max), r(area) from the bin generator; the line "(bin=k, start=, width=)" is displayed | Overlays that stay scaled to frequency, fraction or percent bars and recompute under a filter while the bin edges are kept (cue `"bins"`, [C] 3.4) |
| `dash kdensity v [, command-only option ...]` | `c_kdensity` | dash (T) | Measured (R5): `twoway kdensity v, n(min(50,N)) range(min-h max+h) ytitle(Density) xtitle(<label>) title("Kernel density estimate") note("kernel = ..., bandwidth = ...")`.  `normal`: a function layer `normden(x, mean, sd)`; `student(#)`: `tden(df,(x-mean)/sd)/sd`; `at(var)` evaluates at that variable's values | r(bwidth), r(n), r(scale), r(kernel), legacy r(width); `generate(newx newd)` saves two variables; `nograph` draws nothing | `generate()` values must be Stata's; `at()`; old-style kernel words; `[fw aw iw]` |
| `dash lowess y x [, command-only option ...]` | `c_lowess` | dash (T) | `l/lowess.ado` 168: scatter + line of the smooth, title "Lowess smoother", note "bandwidth = .8" | none of note; `generate()` | Which options are command-only: twoway's `lowess` type shares `bwidth()`, `mean`, `noweight`, `logit`, `adjust` |
| `dash lpoly y x [, command-only option ...]` | `c_lpoly` | dash (T) | `l/lpoly.ado` 354-388: optional CI `rarea` (`pstyle(ci)`), scatter (`pstyle(p1)`), line; title "Local polynomial smooth", note with kernel, degree and bandwidth; a legend label "`level'% CI" under `ci` | r(degree), r(ngrid), r(kernel), r(bwidth) and others; `generate()` | The rule-of-thumb bandwidth and the CI's standard errors as Stata computes them |
| `dash qnorm v [, grid rlopts()]` | `c_qnorm` | dash (T) | `q/qnorm.ado` 103: scatter of v on Z + line y=x; `P = i/(N+1)`, `Z = invnorm(P)*sd + mean` held as float.  `grid`: second y and x axes labelled at the 5/50/95 percentiles, ticks with grid at 10/25/75/90, and at the mean and +-1.645 sd, with a note | none listed | The label axis; float rounding of Z |
| `dash pnorm v [, grid]` | `c_pnorm` | dash (T) | `p/pnorm.ado` 39: scatter of F on P, labels `0(.25)1` without grid, line y=x | none listed | Titles are marked "known" in [S]: read from a trace |
| `dash qchi v [, df(#) grid]`, `dash pchi v [, df(#) grid]` | `c_qchi`, `c_pchi` | dash (T) | `q/qchi.ado` 96, `p/pchi.ado` 36: as qnorm and pnorm against the chi-squared distribution; syntax `varname [if] [in] [, df(real 1) grid *]` (read) | not examined | Not examined beyond the syntax line |
| `dash qqplot y x` | `c_qqplot` | dash (T) | `q/qqplot.ado` 52: scatter of paired quantiles + line y=x | none listed | The interpolation of the longer variable to the shorter's plotting positions ("known", not read) |
| `dash quantile v` | `c_quantile` | dash (T) | `q/quantile.ado` 43: scatter of Q on `F = (i-0.5)/N`, labels `0(.25)1`, reference line from (0,min) to (1,max) | none listed | Small |
| `dash symplot v` | `c_symplot` | dash (T) | `s/symplot.ado` 56: scatter of distance above against distance below the median for the first half + line y=x | none listed | Small |
| `dash spikeplot v [fw aw iw] [, round(#) fraction root by()]` | `c_spikeplot` | dash (T) | `s/spikeplot.ado` 85: spikes of the frequency of each distinct (rounded) value | none listed | `by()` inside a command |
| `dash dotplot v [, over() nx() ny() incr() mean median bar ...]`; `dash dotplot varlist` | `c_dotplot` | dash (T) | `d/dotplot.ado` 366: one scatter of stacked dots (y binned into `ny(35)` bins unless `exact_y`, dots spread sideways by `incr`), optional mean or median rows and `bar` rows drawn with marker symbols, x labels at group positions | r(nx), r(ny), r(xlower), r(xupper), r(xrange) | Its own stacking rule; 512 lines, the longest of the group |
| `dash grmeanby varlist, summarize(var) [median]` | `c_grmeanby` | dash (T) | `g/grmeanby.ado` 103: means (or medians) of a variable by the levels of several factors, connected and labelled; syntax `varlist [if] [in] [aw fw]` (read) | not examined | Not examined beyond the syntax line |
| `dash gladder v [, bin() width() density fraction frequency percent nonormal ...]` | `c_gladder` | dash (T+combine) | `g/gladder.ado` 169, 156: nine histograms (with `normal` unless `nonormal`) of the ladder-of-powers transforms, combined with `l1title`, `b1title` and the note "Histograms by transformation"; a panel whose transform is undefined is skipped | r() not examined | The combined grid with shared outer titles |
| `dash qladder v [, grid ...]` | `c_qladder` | dash (T+combine) | `q/qladder.ado` 118: nine `qnorm` panels combined, note "Quantile-Normal plots by transformation" | not examined | As gladder |

Shared by all of them ([S] B head): the command's twoway call carries default titles and ends `|| plot || addplot`; `_get_gropts` passes every twoway option through, plus `rlopts()` for the reference line; the legend is not drawn unless `addplot()` is given.

## User stories

- US-54.1 As a Stata user with existing code, I want `histogram wage, normal addlabels` to run with `dash` in front and look as Stata's command draws it, so that my do-file needs no rewriting.
- US-54.2 As a Stata user with existing code, I want `dash kdensity v, generate(x d) nograph` to leave the same two variables and r() results as `kdensity`, so that the code after it keeps working.
- US-54.3 As a Stata user who already types `dash histogram v` or `dash lowess y x`, I want those to draw exactly what they draw today, so that nothing in my dashboards moves.
- US-54.4 As a dashboard builder, I want a filter to re-compute a `qnorm`, a `histogram, normal` curve or a `dotplot` from the remaining rows, so that the page stays truthful.
- US-54.5 As a reader of dashboards, I want hover on a quantile plot's point to show the row's value and its plotting position, so that I can read the graph without the legend.
- US-54.6 As a notebook user, I want `qnorm`, `gladder` and the rest drawn by dash under `%dash on`, so that the notebook is interactive.
- US-54.7 As a dashboard builder, I want the nine panels of `gladder` to share their outer titles and one note as in Stata, so that the page reads as one graph.

## Business requirements

- BR-54.1 A bare `dash histogram|kdensity|lowess|lpoly` command (no command-only option) builds the same page models as at the WP's base, for every entry of the output record that draws one of the four types (M4, A-33).
- BR-54.2 Any option only the Stata command accepts switches that command to the command's picture; which options are command-only is measured, not listed by hand (M4).
- BR-54.3 The twelve commands and the four command forms accept every option Stata accepts, with Stata's shortest spellings; an option dash cannot draw is named in a note and in the help (M5).
- BR-54.4 Stata's return codes, one-line messages, displayed result lines, r() results and generated variables are reproduced; `r(filename)` is added (M7).
- BR-54.5 Each command's picture is compared with Stata's as a whole-image pair; differences are fixed, closed under D88/D89, or documented (M6).
- BR-54.6 Under a filter, in saved pages and notebooks, every command of this WP is re-computed from the remaining rows or marked, as the ruling on Q-54.3 decides (M8).
- BR-54.7 Selection: points that are data rows (quantile plots, dotplot dots) select and highlight as twoway scatter points do; aggregated shapes (histogram bars, spikes) select their member rows (M10).
- BR-54.8 `by()` works where Stata's command takes it; no command of this WP can be overlaid with other plots through `||` or parentheses (M9).
- BR-54.9 Hover and `table` follow M11: one row per drawn bar, spike or point.
- BR-54.10 The everyday run's time is recorded at the WP's start and close when the maintainer asks for the run, and a test that makes it slow goes to the batch or release tier (M16, U-4, A-27); help, gallery, guide, notebook rewriter, CHANGELOG and version 0.4.0 are done before close (M24).

## Technical requirements

- TR-54.1 **File set.** This WP's first code section (54-02) creates `_dash_cmd.ado` (entry program `_dash_cmd`, rclass), `dash_cmd.mata` and a new renderer part, `dash_render_cmd.py`: a row `cmd` in `_DASH_RENDER_PARTS` (`dash_render.py`) directly after `graph` (A-28).  The part runs in the renderer's one namespace, so command code calls family code and every earlier part's functions by name, and later parts call its functions by name; there is no sibling loader, registry, `host` or `host.siblings`.  Everything that already handles `dash_render_*.py` covers it (the reload key in `dash.ado`, the loader, `dash_setup`'s file check, lint, the release gate).  The Mata file is loaded by load-and-repair blocks like those WP-52 wrote for `dash_graph.mata`.  Each new file gets a line in `dash.pkg`, and R6 holds as A-34 restates it.
- TR-54.2 **Third option split.** The `syntax` of `_dash_parse_plot_opts` (`dash.ado`) is full ([C] 2.2).  A new program, `_dash_cmd_split`, in `_dash_cmd.ado`, tries each top-level option token alone against a small `syntax` holding the command-only options of the typed command (the method of `_dash_contour_split` and `_dash_label_split`, both in `dash.ado`) and returns the command-only tokens and the rest as typed.  One call is added in the program `dash` (`dash.ado`), before it falls through to `_dash_plot`, when the first word expands to `histogram`, `kdensity`, `lowess` or `lpoly` and the command is one unparenthesised plot.  `_dash_plot` and its `_dash_plot_*` and `_dash_seg_*` stages are not changed.  No command-only token: the command goes to `_dash_plot` untouched.  At least one: it goes to `_dash_cmd c_<command>`.
- TR-54.3 **Command-only table.** `test/fixtures/cmd_only_options_truth.json`, written by `scripts/extract_cmd_only_truth.do`: for each of the four commands, each option of the command's `syntax` and whether `twoway <type>` accepts it.  The command-only options are rows in `tables/`, written out by `scripts/gen_tables.py` with this fixture as their source (A-30), and feed `_dash_cmd_split`.  Known from [S]: histogram's `kdensity`, `normal`, `addlabels`, `normopts()`, `kdenopts()`, `addlabopts()`, `binrescale`; kdensity's `generate()`, `at()`, `nograph`, `normal`, `normopts()`, `student()`, `stopts()`; lowess's and lpoly's `generate()`, `nograph`; lpoly's `noscatter`, `ci`, `se()`.  The rest is T-54.1.
- TR-54.4 **Entry.** Twelve rows added to `tables/first_words.tsv` (A-30) with measured minimum spellings, keys `c_<command>` and entry program `_dash_cmd`; `scripts/gen_tables.py` writes `_dash_first_words()`, the `Supported:` words and `dash_magic.py`'s word sets from them.  A row's `active` is set to 1 in the commit that lands its drawing code.
- TR-54.5 **A command as layers.** `_dash_cmd <key> <rest>` parses the command's own `syntax`, writes a graph JSON with one plot of type `c_<command>` (PD-52.5) whose options hold the command's inputs and its user-supplied twoway options, and registers through `_dash_register_graph`.  In `dash_render_cmd.py` the key's mapper obtains the command's data (`cmd_<command>_data(frame, spec)`; see TR-54.6 for where the calculation is written) and then draws each layer by calling the existing mappers by name, which one namespace allows (A-28).  How a command key is found by the drawing code (a table like `_dash_family_dispatch`) and the exact mapper-calls-mapper contract are confirmed by trial T-54.3.
- TR-54.6 **Filters.** Per command as Q-54.3 rules.  A command that is re-computed under a filter has its calculation written once, as a function of the page script: the build calls it through the engine (`_dash_js`) and the page calls it from its one filter callback (`_dash_filter_callback`, `dash_render_filters.py`), so first draw and recount are the same code.  It has no Python twin; where `cmd_<command>_data` is kept as the Python caller, the pair is registered in `test/js_twins.py` (A-32).  A command ruled "kept and marked" is computed once at build and carries the cue.  Which commands fall on which side is left to W0 (T-54.7) and Q-54.3.  Kept grids follow today's rules: histogram keeps its bin edges, kdensity its grid ([C] 3.4).
- TR-54.7 **Overlays that follow the data.** `normal` and `student()` curves are computed from the filtered rows' mean and standard deviation and scaled by the bars' area; they are not Stata-computed points and carry no "not updated" cue.
- TR-54.8 **Results and variables (M7, PD-52.16).** The entry program posts r() and creates `generate()` variables by the route Q-54.1 rules; `nograph` skips registration and drawing and still leaves both.
- TR-54.9 **Layout pieces ([S] B.15), each with its own tests.** (a) *Panel grid with shared outer titles*: a list of panel specs, `l1title`, `b1title`, `note`, `cols()`, `ycommon`/`xcommon`, `imargin()`, and text that shrinks with the panel count; used here by gladder and qladder, later by avplots, shewhart, irf cgraph, caprojection, mcaplot, the lasso plots and bayesgraph.  (b) *Label axis*: a second y or x axis that carries only labels and grid lines at computed values (`yaxis(1 2)`, `ylabels(values, axis(2))`, `yticks(v, grid gmin gmax axis(2))`); used here by `qnorm, grid`, later by the control charts, pergram, cumsp and xcorr.  (c) *Forced aspect*: a frame whose shape is fixed from the data ranges; no command of this WP needs it per [S]; its first users are WP-56's root plots (see Q-54.6).
- TR-54.10 **Refusals.** `||` and parenthesised groups after a command of this WP are refused in Stata's words (PD-52.17); a command-only option on one plot of an overlay gives twoway's own refusal of that option, as measured.
- TR-54.11 withdrawn (A-33): no replay test.  That the bare forms are unchanged is proved by the output record, whose inputs already hold `dash histogram`, `dash kdensity`, `dash lowess` and `dash lpoly` commands; every section's verify runs `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14`.  Each section states in advance what it allows to differ (a section that adds functions to the page script changes every page's script text and adds entries to the page-function record, while the models do not change); any other difference is a regression.  A baseline change is logged in `.archplan/BASELINE-CHANGES.md`.  The command forms and the twelve commands join the record's inputs in the section that lands each.
- TR-54.12 **Help.** The first false help sentence PD-52.18 names is corrected (found by its text; see Notes); "Differences from Stata's other graph commands" gains the bare-form entry for the four commands.

## Planned sections

| Section | Slug | What it delivers | Depends on | Risk | Batch |
|---|---|---|---|---|---|
| 54-01 | trial-run-w0 | W0: `test_wp54_truth.cscript`, CHANGELOG `## 0.4.0`, trials T-54.1..T-54.12, `../research/trial-run-54.md`, the command-only fixture, maintainer checkpoint with the rulings below | WP-53 | red | 54.0 |
| 54-02 | cmd-files-split | The commands file set: `_dash_cmd.ado`, `dash_cmd.mata`, the new part `dash_render_cmd.py` (row `cmd` in `_DASH_RENDER_PARTS` after `graph`), Mata loading, `dash.pkg` lines; `_dash_cmd_split` and its one call in `dash.ado`; `make arch-check-fast` with no difference before and after (A-33) | 54-01 | red | 54.1 |
| 54-03 | cmd-framework | `_dash_cmd` skeleton: first-word rows, own `syntax`, pass-through of twoway options, `rlopts()`, default titles and legend rule, registration, results, `generate()`, `nograph`, overlay refusal, the saved-page rule under a filter (Q-54.3, TR-54.6) | 54-02 | red | 54.2 |
| 54-04 | histogram-command | `c_histogram`: plot-region margin and bin defaults, `normal`, `kdensity`, `normopts()`, `kdenopts()`, `addlabels`, `addlabopts()`, `binrescale`, `by()`, the displayed bin line, r() | 54-03 | red | 54.3 |
| 54-05 | kdensity-command | `c_kdensity`: titles and note, grid and range rule, `normal`, `student()`, `at()`, `generate()`, `nograph`, weights, old kernel words, r() | 54-03 | yellow | 54.3 |
| 54-06 | lowess-lpoly-command | `c_lowess`, `c_lpoly`: scatter + smooth, titles and notes, `ci`, `noscatter`, `generate()`, `nograph`, r() | 54-03 | yellow | 54.4 |
| 54-07 | layout-pieces | The panel grid with shared outer titles, the label axis, the forced aspect | 54-03 | red | 54.4 |
| 54-08 | probability-plots | `qnorm`, `pnorm`, `qchi`, `pchi` with `grid` | 54-07 | yellow | 54.5 |
| 54-09 | quantile-spike-means | `qqplot`, `quantile`, `symplot`, `spikeplot`, `grmeanby` | 54-03 | yellow | 54.5 |
| 54-10 | dotplot | `dotplot` in both syntaxes with its stacking, `bar`, mean and median rows | 54-03 | red | 54.6 |
| 54-11 | ladders | `gladder`, `qladder` on the panel grid | 54-04, 54-07, 54-08 | yellow | 54.6 |
| 54-12 | docs-notebook-close | Help, Differences and Unsupported entries, notebook rewriter words, gallery, guide, version 0.4.0, ROADMAP, WE | all | yellow | 54.7 |

Every section's verify runs `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` (A-33).

## Measurements W0 must make

Stata batch runs go through `scripts/stata_slot.sh`.  "Traced call" means the command run with `set trace on` at the depth that shows the final `graph twoway` line, saved to a log.

- T-54.1 **Command-only options.** For each of the four commands, every option of its `syntax` tried on `twoway <type>`; return codes recorded.  Why: BR-54.2.  Output: the fixture of TR-54.3.
- T-54.2 **Traced twoway call of every command** of this WP, with and without each option that changes the layers.  Why: [S] B is from the ado text; titles of pnorm, qqplot, quantile and symplot are unread.  How: traced call plus exported SVG text runs.
- T-54.3 **Mapper calls mappers.** Can one plot of type `c_qnorm` draw a scatter and a line through the existing mappers with correct legend entries, hover, `table` rows and filter recompute, in the saved page?  Why: TR-54.5 rests on it.  How: a throwaway mapper in a scratch copy of the part; saved page checked in headless Chrome.
- T-54.4 **Command against twoway, picture by picture.** Image pairs of `histogram v` against today's `dash histogram v`, and the same for kdensity, lowess, lpoly, to state the bare-form difference for the help (R5 measured two of the four).
- T-54.5 **Overlay scaling.** Heights of the `normal` and `kdensity` overlays under `density`, `fraction`, `frequency`, `percent`, with `discrete`, `horizontal` and `by()` (and `binrescale`).  How: SVG path coordinates against the formula.
- T-54.6 **Results and variables.** `return list` and the generated variables' values, types and labels after each command with `generate()`, `at()`, `nograph`; the displayed lines.  Why: BR-54.4 and Q-54.1.
- T-54.7 **Numerical agreement.** dash's own computation against Stata's for the kdensity grid and densities, lowess and lpoly smooths, the qnorm Z (float), qqplot interpolation, dotplot positions: largest absolute difference per command.  Why: Q-54.1.
- T-54.8 **The label axis.** Does dash draw `yaxis(1 2)` with labels on axis 2 at given values today?  What `qnorm, grid` draws exactly.  How: SVG of Stata's graph; a dash trial page; pair.
- T-54.9 **Combined grids.** Geometry of `gladder` and `qladder`: panel order, skipped panels, outer title places, text shrink, shared or free axes; and whether one registered graph can hold a grid of panels with different axes (by()'s code is the nearest pattern, [C] 3.8).  How: SVG; a dash trial; pair.
- T-54.10 **dotplot rules.** Binning, stacking order, `incr`, `center`, `bounded`, `nogroup`, the `bar` rows, x-label positions, for `over()` and for a varlist.  How: SVG marker coordinates.
- T-54.11 **Words and refusals.** Shortest spellings of the twelve command words (`hist` is taken for histogram) and of their options; Stata's messages for a string variable, no observations, `||` and `addplot()`.
- T-54.12 **Page speed.** One page per command at 10,000 rows against a twoway page of the same rows.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| Bare histogram, kdensity, lowess, lpoly unchanged (A-33) | `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` | the output record | every section's verify |
| Command-only split: which tokens switch the form | pytest over fixture rows; cscript | `cmd_only_options_truth.json` | everyday; cert |
| Each command's computed data against Stata's | pytest over fixture rows (one loop per command) | `cmd_<command>_truth.json`, written by `scripts/extract_cmd_truth.do` | everyday (small rows), batch (weights, by) |
| Layers, titles, notes, legend rule per command | pytest on built models, no page serialisation | the same fixtures | everyday |
| r(), generated variables, return codes, messages | cscript blocks in `test_wp54_truth.cscript` | T-54.6, T-54.11 | cert |
| Layout pieces: grid, label axis, aspect | pytest on models; headless Chrome for drawn positions | `cmd_layout_truth.json` | everyday; release |
| Image pairs per command | `scripts/corpus/pairs.py` | pair pages | by hand at hand-back (D90) |
| Saved page under a filter: `histogram, normal` bars and curve, and `qnorm`, re-computed or marked as Q-54.3 rules | headless Chrome | built by the test | release |
| Notebook: `qnorm`, `gladder` inline | notebook tier | -- | `make test-notebook` |

There is no time allowance (A-27).  Sixteen types share the everyday run, so everyday tests are loops over fixture rows on built models; anything that serialises a page or runs Chrome sits in the batch or release tier.  All sixteen are tested as saved pages; only `qnorm` and `gladder` in a notebook; the served subset is in the list at the end (A-25).  No test checks help, CHANGELOG, README, gallery or guide wording, a file list or source text; a changed behaviour rewrites its existing test (A-26).

## Risks and rulings needed

Risks:

1. **The split touches the path every twoway plot takes.** Mitigation: `make arch-check-fast` shows no difference before and after the split lands (A-33); the split runs only for the four type words.
2. **Numerical parity for generated variables.** A value that differs in the last float digit breaks drop-in.  Mitigation: T-54.7, then Q-54.1.
3. **The panel grid** is new layout shared by eleven later commands.  Mitigation: built and pair-tested here on gladder before any later WP depends on it.
4. **dotplot** has its own stacking and marker-drawn bars.  Mitigation: its own section; a cost report and ruling if pairs do not close (DISCOVERY: stop and ask).
5. **Test time.** Sixteen types in an everyday run that must stay under five minutes (U-4).  Mitigation: model-level loops; a slow test goes to the batch or release tier (A-27).

Rulings the maintainer must make:

- Q-54.1 **Where results and generated variables come from.** PD-52.16 says a data-drawn command's r() is "computed by the same rule".  For `generate()` variables and r() scalars, may dash instead run Stata's own command without drawing (`nograph` where the command has it) so that they are Stata's to the last digit, while dash computes the picture itself?  Or must dash compute them, with a stated tolerance?
- Q-54.2 **`addplot()` and `plot()`.** Stata's commands accept them ([S] B head; `h/histogram.ado` 76, 261).  M9 forbids overlays on new types; M5 says every option is accepted.  Accepted and not drawn with a note, drawn, or refused?
- Q-54.3 **Saved pages under a filter.** PD-52.11 covers shape tables.  For computed commands (quantile plots, dotplot, smooths) the saved page needs each calculation in the page's JavaScript, where the build runs it too (A-32).  Rule per command: re-computed in the page, or kept and marked "not updated"?
- Q-54.4 **Notebook rewriter and the bare form.** A notebook user who types `histogram v` asked for the command's picture; rewritten to `dash histogram v` it becomes twoway's (M4).  Leave the four bare commands to Stata, rewrite them and document the difference, or other?
- Q-54.5 **Marker options on lowess and lpoly.** If T-54.1 shows marker options are command-only (the command draws a scatter; twoway's type does not), then `dash lowess y x, msymbol(oh)` switches to the command's picture.  Confirm that reading of M4.
- Q-54.6 **Forced aspect now or at first use.** No WP-54 command needs it per [S].  Build it here untested by a real command, or move it to WP-56's first section?
- Q-54.7 **`nograph`.** Confirm that `dash kdensity v, nograph` registers no graph, writes no file, and returns no `r(filename)`.

## Not in this WP

- Graphs from a fitted model (WP-55), including `avplots`, which reuses this WP's panel grid.
- `cchart`, `pchart`, `rchart`, `xchart`, `shewhart`, `serrbar`, `cusum` (WP-57), which reuse the label axis.
- `pkexamine` (WP-56).  `pksumm, graph` is not in the PRD's list.
- Violin, strip and ridgeline plots (WP-59).
- Any change to what the bare forms draw, to `graph combine` as a user command, or to existing limits (PRD section 7).

## Notes

- To confirm at execution: the help sentence PD-52.18 listed as `dash.sthlp` line 2629; that line number no longer holds it (read 03dec2026), so it is found by its text.
- To confirm at execution: the file in `tables/` that holds the command-only options, and whether `scripts/gen_tables.py` writes it into `dash_cmd.mata` or into `_dash_cmd.ado`.
- To confirm at W0 (T-54.3): how the drawing code finds a command key's mapper in `dash_render_cmd.py`.

## Deferred until the served application returns

- `dash histogram ..., normal` on a served page: bars and normal curve re-computed under a filter, and its served test.
- `dash qnorm` on a served page: re-computed under a filter, and its served test.
- Served recompute of every command of this WP from the filtered rows (the served half of BR-54.6 and TR-54.6).
- Served emission of `dash_render_cmd.py`'s drawing code (the served half of TR-54.1 and TR-54.5), and the served half of trial T-54.3.
