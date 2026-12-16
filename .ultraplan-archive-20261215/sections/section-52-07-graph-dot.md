# Section 52-07: `dash graph dot`

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

> Read `index.md`, "Update of 03dec2026", first, then "Phase 4 review (24nov2026)": they amend this file where they differ.

> Part of: WP-52 (groundwork; `graph bar`, `hbar`, `graph dot`) · Items: GD-1, GD-2, GD-3 · Risk: yellow · Batch: 52.5 · Depends on: 52-06 (and through it 52-03, 52-04, 52-05) · Blocks: 52-08 · Tasks: 11, 3 commits · Case-id prefix: Q5207

## Overview

**What is missing today.**  `dash graph dot` is refused.  Before 52-04 the word `graph` is refused outright: the Mata function `_dash_prefix_word()` (`dash_parse.mata`), called near the top of the program `dash` (`dash.ado`), finds the word and the program prints `<word> is not a twoway plot type`, r(198).  After 52-04 the words `graph dot` are a row of `tables/first_words.tsv` with the key `gdot`, not yet switched on (A-30), and `_dash_graph gdot <rest>` has no grammar and no mapper for the key.  `dash dot` exists and is twoway's dot plot (`GlyphMapper.map_dot`, `dash_render_glyphs.py`): one row of dots per observation on a numeric axis.  Stata's `graph dot` is a different picture: one line per category, a marker at each statistic, always horizontal.

**What will be true after.**
- `dash graph dot yvars [if] [in] [weight] [, options]` (and `dash gr dot`, in the spellings 52-04 measured) takes Stata's grammar: the yvars and `(stat)` forms of `graph bar` less `stack`, every option of [S] A.2 and of the measured table `test/fixtures/gdot_options_truth.json`, `over()` up to three times with its suboptions, `by()`.  It stops with Stata's return code and one-line message where Stata stops, and leaves Stata's r() results and `r(filename)`.
- The picture is drawn by `map_gdot`, a row of the family skeleton `GlyphMapper._map_shapes` in `dash_render_graph.py` (A-29): categories down a labelled numeric axis (PD-52.8), one marker per statistic from the shape table the page function `dash_agg_shapes` gives for kind `dot` (PD-52.9, A-32), and the guide of each line as dots, a line or a rectangle (`linetype()`), in the default scheme's dot entries.  Hover, the fold-out table, click and box selection, and the filter recount are the shape engine's (52-05), unchanged.  It works in saved pages and notebooks.
- A stated matrix of 14 image pairs compares `dash graph dot` with Stata's `graph dot`; every difference is fixed, ruled, or handed to 52-08 for the help.  `graph dot` is tested as a saved page only (A-26).  The type joins the output record's inputs (A-33).
- `dash dot` still draws twoway's dot plot; the output record proves it (`make arch-check-fast`, A-33).

**Test order and commit rule.**  Three commits, one per item.  52-07-01 writes GD-1's failing cases and saves the failure; 52-07-02..04 extend the truth, write the grammar and commit `(WP-52 GD-1)`.  52-07-05 writes GD-2's failing tests; 52-07-06..08 add the scheme entries and `map_gdot`, switch the key on and commit `(WP-52 GD-2)`.  52-07-09..10 run the pair matrix, add the type to the output record and commit `(WP-52 GD-3)`.  52-07-11 hands back.  No full suite inside the section.  Every task that changes code ends with `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` (A-33).

### Section decisions (binding on the executor)

- **D-52-07.a One grammar, two families.**  `graph dot` is parsed by the programs 52-06 wrote for `graph bar` (the yvars and `(stat)` reader, the `over()` reader with its suboptions, the weight check, the `by()` and standard-option peel of `_dash_parse_graph_opts`), called with the key `gdot`.  Nothing of that grammar is copied.  The differences between the two families are data, not code: they come from `_dash_family_opts("gdot")` (the measured table, rows in `tables/`, A-30) and from one branch on the key in the entry program for the look options that only dot has.  Re-read `_dash_graph.ado` as 52-06 landed it and use its program names (52-06's plan names `_dash_gbar_parse`, `_dash_gbar_over`, `_dash_gbar_spec`, `_dash_gbar_look`, `_dash_gbar_noted`; to confirm at execution).
- **D-52-07.b `stack` and `reverse`.**  [S] A.2: `graph dot` has no `stack` and its `over()` has no `reverse`.  What Stata does when either is typed (refusal text and code, or silence) is read from `gdot_options_truth.json` (trial T-4) and reproduced; it is not assumed to be r(198).
- **D-52-07.c Always horizontal.**  The value axis is x and the category axis is y, first category at the top.  The row for `gdot` asks the engine for the same axis description the row for `ghbar` uses (52-06) and flips nothing itself.  Stata still names the value axis's options `y...` (`ytitle()`, `ylabel()`, `yscale()`, `yline()`, `yreverse`, `yalternate`, `exclude0`): they are routed to the drawn x axis exactly as 52-06 routes them for `hbar`.
- **D-52-07.d Renderers.**  Per graph (per `by()` panel): (1) one guide renderer, drawn first; (2) one marker renderer, a `Scatter` over the shape table, one row per dot.  The guide is, by `linetype()`: `dot` -- a `Scatter` of `ndots()` points per line in the look of `dots()`; `line` -- a `Segment` per line in the look of `lines()`; `rectangle` -- a `Quad` per line of height `rwidth()` in the look of `rectangles()`.  The guide has no hover, no legend entry, no selection and no row in the table; it is tagged `dash_gdot_guide`.  The marker renderer is tagged `dash_gdot`.  Bokeh's `dodge`, `jitter` and `FactorRange` are not used (PD-52.8, PD-52.9).
- **D-52-07.e twoway dot's code is read, not edited.**  `GlyphMapper.map_dot`, `_dot_rows`, `_dot_style`, `_dot_fill` and `_DOT_OPTS` (`dash_render_glyphs.py`) and the page functions `dash_dot_positions` and `dash_fill_dots` (`dash_render_axes.py`) are not changed (R10).  The Python `_dot_positions` this plan once cited no longer exists: ARCH-4 made the rule the page's own, `dash_dot_positions(lo, hi, vals, extend, ndots, max)`, which the build calls through the engine (`.archplan/names-moved.md`; `test/js_twins.py` lists it with no Python name).  Two pieces are reused by name, the part being in the renderer's one namespace (A-28): `SchemeParser.dots_style()` (`dash_render_scheme.py`) for the look of the guide's dots, and `dash_dot_positions` through `_dash_js("dash_dot_positions", ...)` only if GD-2's truth shows `graph dot` steps its dots by the same rule.  If the rule differs and the guide never has to be recomputed in the page (D-52-07.i), `dash_render_graph.py` gets its own Python `_gdot_guide_positions` with the measured rule in its docstring.  If the rule differs and the guide must be recomputed in the page, that is new page JavaScript: stop and ask (Notes, "Needs a ruling" 2).
- **D-52-07.f Scheme entries for the default scheme only.**  This section adds to the shipped default scheme file the dot entries that are missing from it (TR-52-07.6, A-17), by the route 52-06 used for the bar entries.  Under any other scheme `map_gdot` uses s2color's values of [S] A.2 as fall-backs written once in a table in `dash_render_graph.py`.  Reading every shipped scheme's dot entries is WP-53's (index WP table; M14).
- **D-52-07.g The pair matrix is fixed.**  GD-3 runs the 14 cases of the Test plan, no more.  A difference found outside them is filed in BUGS.md, not chased (pace rule).
- **D-52-07.h Where the truth lives.**  Options and their refusals: `test/fixtures/gdot_options_truth.json` (written by trial T-4; this section only reads it and regenerates it if a probe is missing).  Drawing facts and r() results: a new block `gdot` in `scripts/extract_graph_family_truth.do` (52-01's script) writing `test/fixtures/gdot_truth.json`.  The graph JSON and data dash writes for each probe: a block `gdot_specs` writing `test/fixtures/gdot_spec_samples.json`, as 52-06's `gbar_specs` block does for bars.  If 52-06 landed another layout, mirror it and name the script in the commit body (to confirm at execution).
- **D-52-07.i The guide under a filter.**  If 52-05 and 52-06 keep the value axis fixed under a saved-page filter, the guide is static: it is built once and a test says the guide's rows are the same after a recount.  If the value axis is re-ranged after a recount, the guide follows it by the same route the engine uses for bars; with `noextendline` the guide's ends are the recounted values.  Which of the two holds is read from what landed (to confirm at execution).
- **D-52-07.j Switching the key on (A-30).**  The row for `graph`/`gr` + `dot` in `tables/first_words.tsv` gets `active` 1 in GD-2's commit, the one that lands the drawing code, followed by `scripts/gen_tables.py`.  Until then GD-1's cases reach the grammar as 52-06's GB-1 cases did (`_dash_graph gdot <rest>`, or 52-04's test switch if it kept one); the typed forms are cases run from GD-2 on.

## Risk: [yellow] -- a second family on a new engine; the layout is Stata's, hidden in class files

**Why.**  The grammar and the engine exist when this section starts, so the entry and the data are low risk.  The picture is not: where Stata puts each line, how far the dots run, how several yvars share a line (`linegap()`), and which marker each yvar gets are in Stata's class files and must be measured ([S] A.8, RESEARCH 2.6).

**Risk factors.**
1. A guess about spacing or dot count passes its own unit test and fails the image pair.
2. `map_gdot` reaches for twoway dot's code and changes what `dash dot` draws.
3. The guide's dots (100 per line by default) make the page slow with many categories.
4. The dots of the guide must follow the value axis if its range changes after a filter recount.
5. The default scheme file lacks dot entries; a missing key silently draws s2color's value under stcolor.
6. `gdot` shares 52-06's parser, so a dot-only branch can break `graph bar`.

**Mitigation.**
1. Every number in `map_gdot` is read from `gdot_truth.json` or the scheme; the saved-page tests compare what is drawn with the fixture, and GD-3's pairs are run before the section closes.
2. D-52-07.e; every code task ends with `make arch-check-fast` (the record holds twoway's dot under both Bokeh versions and the page functions `dash_dot_positions` and `dash_fill_dots`), and 52-07-08 runs the tests that hold twoway's dot (`grep -l "map_dot\|dots_style\|dot_truth" test/*.py`; `test/test_saved_dot_rows.py` is one).
3. The guide's dots count toward the `bar_shapes` soft cap (PD-52.12, A-12) as `lines x ndots`; over the cap the note is printed and the graph is drawn (M12).  `linetype(line)` is named in the note as the lighter guide.
4. D-52-07.i and TR-52-07.9.
5. TR-52-07.6 and `TestGdotMarkers::test_markers_per_yvar_follow_the_scheme`, which draws under stcolor and reads the markers.
6. 52-07-04 and 52-07-08 run 52-06's own test file and its cscript block (`WP52_ONLY=S06`).

## Dependencies

- **Depends on:**
  - 52-06: the grammar programs in `_dash_graph.ado`, the option rows in `tables/` and their generated block in `dash_graph.mata`, the row for `ghbar` and its axis routing, the skeleton `_map_shapes` with `_SHAPE_ROWS` and `_shape_mapper`, the bar entries' scheme route, the pair tooling for a non-twoway command, the helper module with `family_page`, and `scripts/arch/family_inputs.py`.
  - 52-05: the page function `dash_agg_shapes` with kind `dot` and its call through the engine (`_dash_js`), the category axis (`_dash_cat_axis`), the shape layer (`_dash_shape_layer`), hover, table rows, click, and the recount on `_dash_filter_callback`.
  - 52-04: the row of `tables/first_words.tsv` for `graph`/`gr` + `dot`, the `_dash_graph` skeleton, the overlay refusal, `test/test_graph_family.cscript`, the soft-cap pieces of A-12.
  - 52-03: the part `dash_render_graph.py` in `_DASH_RENDER_PARTS` and `_dash_family_dispatch(mapper)`.
  - 52-01: `gdot_options_truth.json` from trial T-4, `scripts/extract_graph_family_truth.do`, `test/test_wp52_truth.cscript`.
- **Blocks:** 52-08 (help text for the options not drawn, the gallery page for `graph dot`, the rewriter's `graph dot` row).
- **Parallel batch:** none.  Batch 52.5 holds this section alone; it edits `_dash_graph.ado`, `dash_graph.mata` and `dash_render_graph.py`, which 52-06 owned in batch 52.4.
- **Read first:** `.ultraplan/research/trial-run-52.md` (T-1 category axis, T-4 the dot option table, and whichever trial covers pairs for a non-twoway command).  Its answers override this file.

## Evidence

Read at main `a744871a` on 03dec2026.  Names are given with their file and no line number; find one with `grep -n "<name>" dash.ado dash_parse.mata dash_render*.py tables/* scripts/gen_tables.py`.

**Entry today (refused).**  `_dash_prefix_word()` (`dash_parse.mata`) sets `_pf_word` when the first word is one of `twoway tw two twow twowa graph gr gra grap`; the program `dash` (`dash.ado`) then runs `mata: _dash_say("err", "", st_local("_pf_word"), " is not a twoway plot type")` and exits 198.  52-04 changes this for `bar` and `dot` only (M2, A-30).

**twoway dot (stays).**  `dash_render_glyphs.py`, class `GlyphMapper`:

```python
    def map_dot(
        self,
        fig: Any,
        source: ColumnDataSource,
        yvar: str,
        xvar: str,
        options: dict[str, str],
        view=None,
        color_idx: int = 0,
    ) -> list:
        """Add twoway dot's picture to *fig*: a row of dots through each
        observation, then its marker (WP-31 B5b).
```

Its dots are "one Scatter renderer (``_dot_rows``) over a source of their own, drawn first, with no key and no tooltip, which _dash_finish_auto_bases refills from the finished axis in both modes and after a served move (``_dot_fill``)" (docstring).  `_dot_fill`'s docstring adds: "The rows are the page's own ``dash_fill_dots`` (``dash_dot_positions`` over the kept rows)".  This is the precedent for D-52-07.d and risk 4.

**The look of twoway dot's dots.**  `dash_render_scheme.py`, class `SchemeParser`:

```python
    def dots_style(self) -> "dict[str, Any]":
        """The look of twoway dot's rows of dots (WP-31 B5b):
        markerstyle dots (style/markerstyle-dots.style) -- ``symbol
        dots``, ``symbolsize dots`` and fill ``color dots`` -- with the
        outline linestyle dotmark (linestyle-dotmark.style: ``linewidth
        dotmark``, ``color dotmarkline``).  s2color's circle, vtiny, black,
        black and thin where a scheme sets none.  Returns ``{"marker",
        "hollow", "factor", "size", "fill", "fill_alpha", "line",
        "line_alpha", "line_width"}``, sizes in pixels; a new dict each
```

**Where the dots go (twoway).**  The rule is page JavaScript in `dash_render_axes.py`:

```
// draws its dots along a row over the scale [lo, hi]: from the base (0
// when the scale holds it, else the end nearer 0) to each end (lo and hi;
// the value under dotextend(no)), stepping as Stata's forvalues steps;
// a run of more than 10,000 steps is not drawn; over max dots in all,
// ndots is lowered until they fit.  Returns [positions, the value each
// belongs to, the ndots used].
function dash_dot_positions(lo, hi, vals, extend, ndots, max) {
```

twoway's default is 75 dots (`map_dot`'s docstring: "``ndots()`` of them (75)"); `graph dot`'s is 100 (`numstyle dot_num_dots 100`, [S] A.2).  Whether the stepping rule is the same is not known (D-52-07.e).

**The pattern `map_gdot` follows.**  `GlyphMapper._map_fit` with the row table `_FIT_ROWS` and the line `map_lfit = _fit_mapper("lfit", _fit_lfit, "...")` (`dash_render_glyphs.py`; `.archplan/arch5-report.md` section 2): a type is a row, a compute function and one line naming both; what a row does differently is a table in the skeleton's docstring, each line with its test.  52-06 lands the same for shapes: `_map_shapes`, `_SHAPE_ROWS`, `_shape_mapper`, with the rows `gbar` and `ghbar`.

**Scheme entries present and missing.**  `dash-stcolor.scheme` carries today (grep `dot`): `color dot_arealine #808080`, `color dot_line #808080`, `color dotmarkline #000000`, `color dots #000000`, `linepattern dot|dot_area|dotmark|dots solid`, `linewidth dot_area medium`, `linewidth dot_line medthick`, `linewidth dotmark thin`, `linewidth dots vvthin`, `symbol dots circle`, `symbolsize dots vtiny`.  It carries none of `numstyle dot_num_dots`, `relsize dot_gap`, `dot_groupgap`, `dot_supgroupgap`, `dot_outergap`, `gsize dot_rectangle`, `color dot_area`, `dot_extend_high`, `dot_extend_low`, `yesno extend_dots`, nor any `p#dot` row (grep gives 0, 03dec2026).  [S] A.2 gives s2color's values: `dot_num_dots 100`, `dot_extend_high/low 0`, `dot_gap neg100pct`, `dot_groupgap 0pct`, `dot_supgroupgap 67pct`, `dot_outergap 0pct`, `dot_rectangle third_tiny`, `color dot_area gs4`, `extend_dots yes`, `dottypestyle dot dot`, markers `markerstyle p#dot`, axis `dot_scale_horiz horizontal_nogrid`, margin `dotgraph bargraph`.

**Stata's grammar and options.**  [S] A.2: "Same yvars/stat grammar, weights and group/yvar options as graph bar, without `stack`.  Always horizontal."  Options: group `o:ver()`, `nofill`, `miss:ing`, `allc:ategories`, `groupyvars`; yvar `asc:ategory`, `assecondc:ategory`, `asy:vars`, `per:centages`, `cw`; look `outergap([*]#)`, `linegap(#)` (0 = all yvars on one line), `m:arker(#, marker_options)`, `pcyc:le(#)`, `linet:ype(dot|line|rectangle)`, `ndot:s(#)` (100), `dot:s(marker_options)`, `line:s(line_options)`, `rect:angles(area_options)`, `rwidth(size)`, `[no:]ext:endline`, `lowex:tension(size)`, `highex:tension(size)`, `cilevel(#)`, `ciline()`; legend legend_options, `nolab:el`, `yvar:options()`, `showyvars`; axis and other as `graph bar` (`yalt`, `xalt`, `exclude0`, `yrev`, `ysc`/`ylab`/`ytitle`, `text()`, `yline()`, aspect, std_options, `by()`).  over_subopts as bar, without `reverse`.  "Measured: an unknown `linetype(foo)` draws with a note, r(0)."

**Stata's errors.**  [S] A.9 (measured, auto data): `graph dot` with nothing -- `graph specification required`, r(198); `[iw=]` on any family -- `iweights not allowed`, r(101); `over(nosuch)` -- `variable nosuch not found`, r(111); `(foo) price` -- `(foo) invalid statistic`, r(198); four `over()` -- `may not specify more than 3 over() options`, r(198); two yvars and three `over()` -- `may not specify more than two by variables when a varlist is specified`, r(198); unknown option -- `option junk not allowed`, r(198).  The string-variable and no-observations rows of A.9 were measured on `bar`/`hbar`, not on `dot`: they are probed for `dot` here (Stata truth).

**Hit-testing.**  [B] finding 3 and section 1: a `Scatter` on a category axis hit-tests point, span, box, lasso and poly, so a dot takes hover, click, box and lasso selection; "Each point is a data row" there, a shape row here.  Selection reaches the data rows through the shape's member column (PD-52.9, PD-52.10).

**The output record (A-33).**  `scripts/arch/record.py` over the frozen inputs of `scripts/arch/baseline/inputs.json`; 52-06 adds the group `family` and `scripts/arch/family_inputs.py`; a baseline change is a numbered row of `.archplan/BASELINE-CHANGES.md`.

**Existing tests this section touches (A-26: a changed behaviour rewrites its test).**
- The tests that hold twoway's dot (`grep -l "map_dot\|dots_style\|dot_truth" test/*.py` at execution): none is changed by this section; they are run in 52-07-08.
- 52-04's cases in `test/test_graph_family.cscript` and `test/test_wp52_truth.cscript` that `dash graph dot` is refused or has no grammar: rewritten in GD-1 (grammar) and GD-2 (the typed form draws), with a `Rewritten:` line in the commit body.
- Tests that draw a graph under `dash-stcolor.scheme` and change because the file gained dot lines: handled as 52-06 handled the bar lines (a test that holds a graph is rewritten; one that counts the file's lines is deleted, U-2).

## User stories

- **US-52-07.1** As a Stata user with existing code, I want `graph dot` lines to run with `dash` in front and every option I already typed, so that I do not rewrite the command.
- **US-52-07.2** As a Stata user with existing code, I want Stata's error message, return code and stored results from `dash graph dot`, so that my do-file's `capture` and `r()` logic keeps working.
- **US-52-07.3** As a dashboard builder, I want a dot chart whose dots I can click or box-select to highlight the same rows in the page's other graphs, so that a summary chart leads into the detail.
- **US-52-07.4** As a reader of a dashboard, I want to hover over a dot and see its group, the statistic with its name and the number of rows behind it, so that I can read the chart without the do-file.
- **US-52-07.5** As a Stata user with existing code, I want `dash dot` to keep drawing twoway's dot plot, so that dashboards I already built do not change.

## Business requirements

- **BR-52-07.1** (M2, M5) Every command line Stata's `graph dot` accepts is accepted with `dash` in front; an option that is not drawn is named in one note and the graph is drawn.
- **BR-52-07.2** (M7) Where Stata's `graph dot` stops, `dash graph dot` stops with the same return code and the same one-line message; where it succeeds, the same r() results are left, plus `r(filename)`.
- **BR-52-07.3** (M6) The picture matches Stata's for the 14 stated cases, measured with image pairs; each difference is fixed, ruled D88/D89, or documented.
- **BR-52-07.4** (M10, M11) Hover shows group, statistic with its name, and row count; the table lists one row per dot; a click or box selection highlights the dot's rows elsewhere and filters nothing.
- **BR-52-07.5** (M8) Under a saved-page filter the statistics are recomputed; the categories and their order stay.
- **BR-52-07.6** (M9) `by()` works; `||` is refused in Stata's words (A-15: a leading parenthesis belongs to the grammar).
- **BR-52-07.7** (R10) `dash dot` draws what it drew at the WP's base (the output record, A-33).
- **BR-52-07.8** (M12) A graph whose lines and guide dots pass the measured cap prints the note and is drawn.
- **BR-52-07.9** (A-25, A-26) `graph dot` is tested as a saved page; it is not tested in a notebook or in a browser.

## Technical requirements

- **TR-52-07.1 Entry.**  `_dash_graph gdot <rest>` (interface, index) is reached from `dash graph dot` and `dash gr dot` once the key is active (D-52-07.j).  In `_dash_graph.ado`, the branch for the key `gdot` calls 52-06's grammar programs (D-52-07.a), then a new program

  ```stata
  program define _dash_gdot_opts, sclass
      version 19
      syntax [, LINEType(string) NDOTs(string) DOTs(string asis) LINEs(string asis) ///
                RECTangles(string asis) RWIDTH(string) LINEGap(string)            ///
                noEXTendline LOWEXtension(string) HIGHEXtension(string) * ]
  ```

  which returns in `s()` the checked values and the rest of the options untouched.  `marker(#, ...)`, repeatable, is collected before `syntax` by the repeatable-option reader 52-06 wrote for `bar(#, ...)` (to confirm at execution: reuse it with the word `marker`, minimum `m`).  The minimum spellings are those of [S] A.2 (`linet`, `ndot`, `dot`, `line`, `rect`, `ext`, `lowex`, `highex`, `m`) and are checked against `gdot_options_truth.json`; where the fixture and [S] differ the fixture wins.  Locals cross from one program to the next only through `_dash_stg_put` and `_dash_stg_get` (Mata, `dash_parse.mata`; A-34).
- **TR-52-07.2 Values.**
  - `linetype()`: `dot` (default, from `dottypestyle dot dot`), `line`, `rectangle`; any other word draws the default guide and prints Stata's note, r(0) ([S] A.2 measured; the note's text from the fixture key `linetype_unknown`).
  - `ndots(#)`: default from the scheme (`numstyle dot_num_dots`, 100).  Stata's behaviour for 0, 1, a negative, a non-integer and a non-number is read from the fixture keys `ndots_*`.
  - `rwidth(size)`, `lowextension(size)`, `highextension(size)`: Stata sizes, translated by the renderer's size translator; bad values as the fixture says.
  - `linegap(#)`: number; 0 puts every yvar on one line; default from `relsize dot_gap`.
  - `dots(marker_options)`, `lines(line_options)`, `rectangles(area_options)`, `marker(#, marker_options)`: passed as option strings and translated by the renderer's existing marker, line and area option translators; an unknown suboption follows the fixture.
- **TR-52-07.3 Option table.**  `_dash_family_opts("gdot")` returns rows `(name, min, takes value, drawn 0/1)`.  The rows are rows of the family option table in `tables/` that 52-06 used for `gbar` (family `gdot`), with `test/fixtures/gdot_options_truth.json` as their source, written into `dash_graph.mata` between generated markers by `scripts/gen_tables.py` (A-30); never edit between the markers; `scripts/gen_tables.py --check` stays silent.  `drawn` is 0 for an option Stata takes and `map_gdot` does not draw; those are named in a note by the program 52-06 wrote for the purpose (`_dash_gbar_noted` in 52-06's plan), in the same words for both families (to confirm at execution; the twoway types' own form is `dash: ignoring unsupported option(s): ...`, printed by `dash.ado`).  At hand-back the `drawn 0` rows are listed for 52-08's Unsupported part.  The target is none but `cilevel()`/`ciline()` if 52-06 did not draw `meanci` (then they follow 52-06).
- **TR-52-07.4 Spec.**  The entry builds the `spec` of `dash_agg_shapes` (index interface, A-9): `kind: "dot"`, `stats`, `over`, `flags` (`asyvars`, `percentages`, `nofill`, `missing`, `cw`; `stack` is never set), `weights`; and writes one plot of type `gdot` into the graph JSON with the plot options `linetype`, `ndots`, `dots`, `lines`, `rectangles`, `rwidth`, `linegap`, `extendline`, `lowextension`, `highextension`, `marker_<k>`, and the gaps `outergap` and each `over()`'s `gap`.  It goes on through the `_dash_plot_*` stages exactly as `_dash_graph` does for `gbar` (PD-52.5, A-31).
- **TR-52-07.5 Results and errors.**  rclass.  r() results: the names and values Stata's `graph dot` leaves, from `gdot_truth.json` key `results` (PD-52.16), then `r(filename)`.  Errors: the rows of Evidence "Stata's errors", each with Stata's text and code, raised by the shared grammar; this section adds no new error text of its own.
- **TR-52-07.6 Scheme entries.**  Add to the default scheme's shipped file, by 52-06's route for the bar entries (`scripts/extract_scheme_truth.py` gains the dot keys beside its bar keys, written for `stcolor` only; `test/fixtures/scheme_truth.json`; then the generated `dash-stcolor.scheme`; to confirm at execution), with a `* provenance:` line each as the file's other keys have: `numstyle dot_num_dots`, `numstyle dot_extend_high`, `numstyle dot_extend_low`, `relsize dot_gap`, `relsize dot_groupgap`, `relsize dot_supgroupgap`, `relsize dot_outergap`, `gsize dot_rectangle`, `color dot_area`, `yesno extend_dots`, and what `markerstyle p#dot` resolves to for # = 1..15 (symbol, size, fill and outline colour; resolution measured in the truth block, since [S] A.7 says the chain through the style files was not examined).  The help sentence about directives not carried is 52-08's to correct.
- **TR-52-07.7 `map_gdot` (A-29).**  In `dash_render_graph.py`, a row of `_SHAPE_ROWS`, a compute function and one line:

  ```python
      "gdot": {"kind": "dot", "orient": "h", ...},     # in _SHAPE_ROWS

      def _shapes_gdot(self, fig, source, yvar, xvar, options, view, color_idx):
          """Stata's graph dot (WP-52 GD-2): the engine's spec for kind dot
          and the look of the guide and of the markers."""

      map_gdot = _shape_mapper("gdot", _shapes_gdot, "Stata's graph dot: the "
                               "guide of every line, then one marker per statistic.")
  ```

  `map_gdot` keeps the signature every twoway mapper has, `(self, fig, source, yvar, xvar, options, view=None, color_idx=0)`, is added to `_dash_family_dispatch(mapper)` under `gdot`, and returns `[guide renderer, marker renderer]`.  What the row does differently from the bar rows (a guide drawn first; markers, not quads; a list as the result) is a line of `_map_shapes`'s docstring table, each with its test, written in the form 52-06 landed (copy the row form of `ghbar`).  There is no registered callable and no `host` argument.  Helpers, module-level functions of the part, each exercised by a saved-page test and with a `function_test_map.py` entry:
  - `_gdot_look(scheme, options) -> dict`: the guide's and the markers' looks.  Keys `linetype`, `ndots`, `dots` (from `scheme.dots_style()` overridden by `dots()`), `line` (colour `color dot_line`, width `linewidth dot_line`, overridden by `lines()`), `rect` (fill `color dot_area`, outline `color dot_arealine`, width `linewidth dot_area`, height `gsize dot_rectangle` unless `rwidth()`, overridden by `rectangles()`), `extend` (`yesno extend_dots` unless `noextendline`), `low`, `high`, and `markers` (a list, one per yvar, from `markerstyle p#dot` overridden by `marker(#, ...)`, cycling by `pcycle()`).  Scheme keys are read through `SchemeParser`'s existing readers, the way 52-06's `_dash_gbar_look` reads the bar keys (to confirm at execution).
  - `_gdot_guide_positions(lo, hi, lines, look) -> (x, y)`: for `linetype(dot)`, the dots of each line between the value axis's ends (or to the marker when `noextendline`), by the measured rule (D-52-07.e: a call of the page's `dash_dot_positions` through `_dash_js` if the rule is twoway's).
  - `_gdot_guide(fig, axis, shapes, look)`: adds the one guide renderer of D-52-07.d and returns it.
  - `_gdot_line_positions(axis, n_yvars, linegap)`: the place of each yvar's line inside its category slot; with `linegap(0)` all share one line.  If 52-05's axis description already gives one position per shape row for kind `dot`, this helper is not written and the engine's column is used (to confirm at execution; the rule lives in one place only).
- **TR-52-07.8 Legend, titles, axis.**  One yvar with `over()`: no legend; several yvars or `asyvars`: a legend with one entry per yvar showing its marker, labels as 52-06 writes them for bars (`mean of mpg`), `nolabel`, `yvaroptions()`, `showyvars` as there.  Value-axis title, ticks and grid: `axisstyle dot_scale_horiz horizontal_nogrid` (no grid lines on the value axis by default; under stcolor the override `draw_major_hgrid yes` of [S] A.7 applies or not as the truth block measures).  Category labels: 52-05's axis.
- **TR-52-07.9 Filters (saved pages).**  The layer's filter config names the aggregation kind 52-05 defined for `dot`; the marker source is recounted by the page function `dash_agg_shapes` on `_dash_filter_callback`, the same code the build ran through the engine (A-32); categories and order are kept, cue kind `"groups"`, legend suffix `" (groups unfiltered)"` shown as P4-3 rules.  The guide: D-52-07.i.  This section writes no JavaScript.
- **TR-52-07.10 Soft cap.**  The count compared with the `bar_shapes` soft cap (PD-52.12, A-12) is the number of dot rows plus, for `linetype(dot)`, lines x `ndots`.  Over the cap: `dash: <n> dots may be slow in the browser (over <cap>)` in PD-52.12's form, and the graph is drawn.
- **TR-52-07.11 Maps and guards (A-34).**  `_dash_gdot_opts` has `version 19`; every new function of `dash_render_graph.py` has its entry in `test/function_test_map.py`; every new Mata function called from ado code is a name in the guard 52-03 gave `dash_graph.mata`; no new shipped file, so `dash.pkg` does not change; a test helper lives in a helper module (52-06's `family_page`), never copied.
- **TR-52-07.12 CHANGELOG.**  Under `## 0.2.0`, `### New in WP-52`, three lines:
  - `` `dash graph dot` takes Stata's `graph dot` grammar and options, with Stata's errors and stored results. (WP-52, GD-1) ``
  - `` `dash graph dot` is drawn in saved pages and notebooks: a marker per statistic on a category axis, with the dotted, line or rectangle guides of `linetype()`. (WP-52, GD-2) ``
  - `` `graph dot` is compared with Stata on 14 image pairs. (WP-52, GD-3) ``
- **TR-52-07.13 The output record (A-33, GD-3).**  `gdot` joins the record's inputs: one drawn entry and one move entry (a filter move over the `over()` case), added through 52-06's `scripts/arch/family_inputs.py`, their records added to both model baselines, and the change logged as the next numbered row of `.archplan/BASELINE-CHANGES.md` (task 52-07-10).

## Boundaries

- Do not edit `map_dot`, `_dot_rows`, `_dot_style`, `_dot_fill`, `_DOT_OPTS`, `dots_style`, `dash_dot_positions`, `dash_fill_dots` or anything else twoway's `dot` reads (R10).  `dash dot` and `dash bar` stay twoway's (M2).  `tables/plot_types.tsv`, `_dash_glyph_dispatch` and `_dash_plot_type_names()` are not touched (A-29).
- Do not change `dash_agg_shapes`, the category axis, hover, table, click or the page's filter script (52-05's).  A fault found there is reported, fixed in its own commit `(WP-52 SE-n)` after the maintainer agrees, and its tests rerun.
- Do not change `graph bar`'s grammar or drawing (52-06's); a shared program is extended only by a branch on the key, a shared skeleton only by a row.
- No help text, gallery page, rewriter rule or version change (52-08's).
- No other scheme than the default gets dot entries (WP-53).
- No `stack` for dot; no overlay with other plots (M9); no edition differences; no heatmap, sunflower or matamatrix; lower case only.
- No new page JavaScript.  If one proves necessary the maintainer is asked first (Notes, "Needs a ruling" 2); R3 then applies in full.
- Nothing for the served application (A-25); no test of help or CHANGELOG wording, of file lists or of source text (A-26).

## Stata truth

- **Read:** `test/fixtures/gdot_options_truth.json` (trial T-4; rows per option: name, minimum spelling, takes value, Stata's rc and first line for the probe).
- **Added:** block `gdot` in `scripts/extract_graph_family_truth.do`, writing `test/fixtures/gdot_truth.json` (`_meta` complete, `git add -f`, R7).  Probes on `sysuse auto` and `sysuse nlsw88`, each exporting SVG read by `test/cert_svg.do`'s readers as 52-06 extended them:
  - `layout_1over`, `layout_2over`, `layout_3over`, `layout_2yvars`, `layout_linegap0`, `layout_linegap50`: the y of every line, the x of every marker, the plot region's box, the value axis's range and ticks;
  - `guide_dot_default`, `guide_ndots_20`, `guide_ndots_1`, `guide_noextend`, `guide_lowhigh`: the number and x of the guide's dots on one line and their size and colour;
  - `guide_line`, `guide_rect`, `guide_rwidth`: the guide's ends, width or height, colours;
  - `markers_p1..p4`: symbol, size, fill and outline of yvars 1 to 4; `marker_override`: `marker(2, msymbol(D) mcolor(red))`;
  - `legend_asyvars`, `title_default`: legend labels and the value-axis title;
  - `option_*`: one probe for each drawn option the probes above do not reach (`dots()`, `lines()`, `rectangles()`, `pcycle()`, `exclude0`, `ytitle()`, `ylabel()`, `yreverse`, `nofill`, `missing`, `sort()`): Stata's measured answer for what the option changes;
  - `filter_recount`: Stata's values for `layout_1over` under `if foreign == 1`;
  - `results`: `return list` after one, two yvars and `over()`;
  - `err_string`, `err_noobs`, `err_stack`, `err_over_reverse`, `linetype_unknown`, `ndots_0`, `ndots_neg`, `ndots_frac`, `ndots_text`: rc and first line.
- **Spec samples** (block `gdot_specs`, after GD-1 landed the grammar): for each probe id above that draws, the `dash` command and the graph JSON and data rows dash wrote for it with `nodraw`, into `test/fixtures/gdot_spec_samples.json` (`_meta` complete, `git add -f`).  The saved-page tests build from these; no test types a spec by hand.
- **Run:** `sh scripts/stata_slot.sh <scratch> <scratch>/run_extract_gdot.do`, the driver two lines (`global dash_nobrowser 1`, `do scripts/extract_graph_family_truth.do gdot`); console binary only; no persistent setting changed.

## TDD test stubs

Under A-26 a pytest test builds the graph as a saved-page model (52-06's `family_page(case_id)` from its helper module) and holds what is drawn to Stata's measured answers, looping over the fixture's probes; no number is typed into a test.  Return codes, messages and r() results are certification cases.  Red at the base counts when a mapper is missing (KeyError or AttributeError).

Saved-page tests (`test/test_gdot_draw.py`, GD-2):

- Test: `::TestGdotGuide::test_guide_positions_equal_stata` -- loops over the `guide_*` probes: the number and x of the guide's dots, or the ends, width or height of the line or rectangle, and their size and colour.
- Test: `::TestGdotGuide::test_one_guide_renderer_by_linetype` -- `Scatter`, `Segment`, `Quad` for dot, line, rectangle; tag `dash_gdot_guide`; no hover, no legend item, not in the axis hull, not selectable.
- Test: `::TestGdotMarkers::test_marker_xy_equal_stata` -- loops over the `layout_*` probes: marker x and line y within D89's bounds of Stata's.
- Test: `::TestGdotMarkers::test_markers_per_yvar_follow_the_scheme` -- loops over `markers_p1..p4` and `marker_override`, drawn under stcolor.
- Test: `::TestGdotMarkers::test_legend_and_title` -- loops over `legend_asyvars` and `title_default`.
- Test: `::TestGdotMarkers::test_hover_table_and_members_come_from_the_engine` -- one saved-page model: tooltip fields (group, statistic with its name, row count), table rows equal the dot rows, `<prefix>_members` present, tap and box-select tools act on the marker renderer and not on the guide.
- Test: `::TestGdotMarkers::test_recount_under_a_filter_equals_stata` -- the page's recount for the rows kept by `foreign == 1`, run through the engine the way 52-05's recount tests run it (to confirm at execution), gives the `filter_recount` values; categories and order stay; the guide per D-52-07.i.
- Test: `::TestGdotOptions::test_drawn_options` -- loops over the `option_*` probes: each drawn option changes the drawn model to Stata's measured answer.

Certification cases (`test/test_wp52_truth.cscript`, block `S07 GD-1: graph dot grammar, results and drawing`):

- Q5207-1: `dash graph dot mpg, over(rep78)` -- rc 0; graph JSON has one plot of type `gdot`; `r(filename)` set.
- Q5207-2: r() results equal Stata's for the three `results` probes.
- Q5207-3: loop over `gdot_options_truth.json`: each option alone gives Stata's rc at its minimum and full spelling; a `drawn 0` option gives rc 0 and the note.
- Q5207-4: `dash gr dot mpg, over(foreign)` equals Q5207-1's form (the spelling 52-04 measured).
- Q5207-5: `dash dot mpg weight` writes a plot of type `dot` (twoway's), never `gdot`.
- Q5207-6: `linetype(foo)` -- rc 0 and Stata's note.
- Q5207-7: `by(foreign)` -- two panels, each with its guide and markers.
- Q5207-8: drawn positions against `cert_svg.do` for the cases `layout_1over` and `layout_2yvars`.
- Q5207-9: with the soft cap's switch (as 52-04 named it) set low, a graph whose lines x `ndots` pass it prints `dash: <n> dots may be slow in the browser (over <cap>)`, rc 0, and the page is written.

Until GD-2 switches the key on, the cases that need the typed form or a drawing (Q5207-1, -2, -4, -7, -8, -9) are pending; GD-1 runs Q5207-3's rc column through `_dash_graph gdot ... nodraw`, Q5207-5 and Q5207-6 (D-52-07.j).

Refusals (`test/test_graph_family.cscript`, R1; block head as 52-04 set): `graph dot` alone r(198) `graph specification required`; `[iw=]` r(101); `over(nosuch)` r(111); `(foo) mpg` r(198); four `over()` r(198); `junk` r(198); `stack`, `over(, reverse)`, string yvar, no observations as the fixture says; `dash graph dot mpg || scatter mpg weight` refused in the words 52-04 measured (PD-52.17).

Tests rewritten (A-26): 52-04's `dash graph dot` "refused" or "no grammar yet" cases, if it has any.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| Guide, markers, legend and title, hover/table/members, recount, every drawn option, against Stata | pytest `test/test_gdot_draw.py` (saved-page models) | `gdot_truth.json`, `gdot_spec_samples.json` | make test (batch if slow, A-27) |
| Grammar, options, results, drawing, size note against Stata | cscript `test_wp52_truth.cscript` block S07 (`WP52_ONLY=S07`) | both truth fixtures | cert |
| Refusals and messages | cscript `test_graph_family.cscript` | `gdot_options_truth.json` | cert |
| 14 image pairs | `scripts/corpus/pairs.py` with a spec file `<scratch>/gdot_pairs.jsonl` | Stata's SVG | by hand (GD-3) |
| `dash dot` and every other existing command unchanged | `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` after every task that changes code | the output record's baseline | every task |

No notebook test and no browser test is written for `graph dot` (A-26: saved-page tests only; `graph bar` with `over()` is WP-52's notebook and browser subset, in 52-06).

**The 14 pairs (GD-3; data `sysuse auto` unless said).**

| # | Command after `graph dot` / `dash graph dot` | Shows |
|---|---|---|
| P1 | `mpg, over(rep78)` | one yvar, one over, defaults |
| P2 | `(mean) mpg trunk, over(foreign)` | two yvars, legend, markers 1 and 2 |
| P3 | `mpg, over(foreign) over(rep78)` | two over levels, group gaps |
| P4 | `mpg, over(foreign) over(rep78) asyvars` | first over as yvars |
| P5 | `mpg, over(rep78) linetype(line)` | line guide |
| P6 | `mpg, over(rep78) linetype(rectangle) rwidth(1.5)` | rectangle guide |
| P7 | `mpg, over(rep78) ndots(20) dots(mcolor(red))` | dot count and look |
| P8 | `(mean) mpg trunk, over(rep78) marker(2, msymbol(D) mcolor(red))` | marker override |
| P9 | `(mean) mpg trunk, over(rep78) linegap(40)` | yvars on separate lines |
| P10 | `mpg, over(foreign) over(rep78) nofill missing` | empty and missing categories |
| P11 | `mpg, over(rep78) by(foreign)` | by() |
| P12 | `(median) price, over(rep78, sort(1) descending)` | statistic and sort |
| P13 | `mpg, over(rep78) exclude0 ytitle("Miles per gallon") ylabel(15(5)30)` | value-axis options |
| P14 | `(mean) wage, over(occupation) noextendline` (data `sysuse nlsw88`) | many categories, guide to the marker |

**Acceptance criteria.**
- **AC-52-07.1** Every row of `gdot_options_truth.json` gives Stata's rc under `dash graph dot` (Q5207-3 passes with no skip).
- **AC-52-07.2** The r() results after `dash graph dot` equal Stata's for the three probes, plus `r(filename)`.
- **AC-52-07.3** Each refusal case prints Stata's one line and returns Stata's code.
- **AC-52-07.4** In the saved-page model, marker positions and guide positions equal the fixture's within D89's bounds for every `layout_*` and `guide_*` probe, and every `option_*` probe's drawn value equals Stata's.
- **AC-52-07.5** Each of the 14 pairs is recorded as Same, D88, D89, Fixed, or Documented (with its BUGS.md id and `Pair: docs/bugs/pairs/<id>`); none is left unjudged.
- **AC-52-07.6** In the saved-page model (A-26; no browser test for `graph dot`): the marker renderer carries the engine's hover fields (group, statistic with name, row count) and its member column, and the page's tap and box-select tools act on it; the guide renderer has no hover and is not selectable.
- **AC-52-07.7** withdrawn (A-25): the served test is in the list at the end of this file.
- **AC-52-07.8** `make arch-check-fast` names no entry that differs, and 52-06's tests pass unchanged.
- **AC-52-07.9** withdrawn (A-27): no seconds budget for a section.
- **AC-52-07.10** The `gdot` entries are in the output record's inputs and both model baselines, and `.archplan/BASELINE-CHANGES.md` has the row that says so.

## Tasks

**Commit boundary.**  GD-1: 52-07-01 .. 52-07-03 (no commits), 52-07-04 commits `Take graph dot's grammar and options (WP-52 GD-1)`.  GD-2: 52-07-05 .. 52-07-07 (no commits), 52-07-08 commits `Draw graph dot (WP-52 GD-2)`.  GD-3: 52-07-09 (no commit), 52-07-10, the section's last working task, adds the type to the output record and commits `Compare graph dot with Stata and add it to the output record (WP-52 GD-3)`.  52-07-11 hands back.  All on `wp52-s07` in `$WT` = `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/wp52-s07`.  The expected result of `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` is exit status 0 with no entry named as differing.

```xml
<task type="auto" id="52-07-01">
  <name>Write GD-1's failing cases</name>
  <files>test/test_wp52_truth.cscript, test/test_graph_family.cscript</files>
  <action><![CDATA[Read .ultraplan/research/trial-run-52.md (T-1, T-4) and _dash_graph.ado, dash_graph.mata, dash_render_graph.py, tables/ and 52-06's hand-back as 52-06 landed them; write into <scratch>/52-07-names.txt: the grammar programs, the repeatable-option reader, the note printer, the family option table's file and columns, the row form of ghbar in _SHAPE_ROWS and _shape_mapper's signature, the helper module that holds family_page, how a test reaches a key that is not active, the soft cap's switch, and whether the value axis is re-ranged under a filter (D-52-07.i).  Run GitNexus impact (upstream) on _dash_family_dispatch, _map_shapes and every Python function this section will call or extend; .ado files are not indexed, so confirm _dash_graph's callers with grep -n "_dash_graph" *.ado dash_parse.mata.  Append block "S07 GD-1: graph dot grammar, results and drawing" above the marker of test/test_wp52_truth.cscript with cases Q5207-1..Q5207-7 and Q5207-9 in BRIEF's block form, and the refusal cases to test/test_graph_family.cscript; rewrite any 52-04 case that says dash graph dot has no grammar.  Run both through their slot drivers with global dash_nobrowser 1 on the unmodified tree and save the output to <scratch>/52-07-01-failure.txt.  Commit nothing.]]></action>
  <verify><![CDATA[grep -c "Q5207-[0-9] FAIL" <scratch>/run_wp52.log -> at least 6 (Q5207-5, twoway's dot, passes already); <scratch>/52-07-01-failure.txt exists and is not empty; <scratch>/52-07-names.txt lists the nine names]]></verify>
  <done>GD-1's failing cscript cases existed and their failure was saved.</done>
</task>

<task type="auto" id="52-07-02">
  <name>Extend the truth for graph dot</name>
  <files>scripts/extract_graph_family_truth.do, test/fixtures/gdot_truth.json, test/fixtures/gdot_options_truth.json</files>
  <action><![CDATA[Add the block `gdot' to scripts/extract_graph_family_truth.do with the probes of "Stata truth" (layout_*, guide_*, markers_*, marker_override, legend_asyvars, title_default, option_*, filter_recount, results, err_*, linetype_unknown, ndots_*), writing test/fixtures/gdot_truth.json with a complete _meta (stata_version, born_date, dash_commit, extracted, source).  If gdot_options_truth.json lacks a row for an option of [S] A.2 or for `stack' and over(, reverse), add the probe to trial T-4's block and regenerate it.  Write the two-line driver <scratch>/run_extract_gdot.do (global dash_nobrowser 1; do scripts/extract_graph_family_truth.do gdot) and run it with sh scripts/stata_slot.sh <scratch> <scratch>/run_extract_gdot.do.  No `graph set', no `set ..., permanently'.  git add -f both fixtures.]]></action>
  <verify><![CDATA[/opt/homebrew/bin/python3.14 -c "import json;d=json.load(open('test/fixtures/gdot_truth.json'));print(sorted(d['_meta']));print(len(d)-1)" -> ['born_date', 'dash_commit', 'extracted', 'source', 'stata_version'] and at least 30; the log <scratch>/run_extract_gdot.log ends without r( error lines other than the probed ones]]></verify>
  <done>Stata's drawing facts, results and refusals for graph dot were measured into committed fixtures.</done>
</task>

<task type="auto" id="52-07-03">
  <name>Write graph dot's grammar and options</name>
  <files>_dash_graph.ado, dash_graph.mata, tables/family_options.tsv</files>
  <action><![CDATA[In the family option table under tables/ (the file named in <scratch>/52-07-names.txt; tables/family_options.tsv in 52-06's plan) add one row per option of gdot_options_truth.json for the family gdot, with the drawn column per TR-52-07.3, and run /opt/homebrew/bin/python3.14 scripts/gen_tables.py; never edit between generated markers.  In _dash_graph.ado add the key branch for gdot (D-52-07.a): call 52-06's grammar programs with the key, collect marker(#, ...) with 52-06's repeatable-option reader, and add `program define _dash_gdot_opts, sclass' with `version 19' and the syntax line of TR-52-07.1; check the values by TR-52-07.2, reading each refusal's text and code from the fixture, never inventing one.  Refuse `stack' and over(, reverse) as D-52-07.b.  Build the spec and the plot of type gdot (TR-52-07.4), post r() by TR-52-07.5, hand locals on only through _dash_stg_put and _dash_stg_get.  Add any new Mata function called from ado code to dash_graph.mata's guard (A-34).  Do not switch the key on (D-52-07.j).  Until 52-07-07 the mapper is missing: run the cscript cases that do not draw (Q5207-3 rc column with nodraw, Q5207-5, Q5207-6, the refusals).]]></action>
  <verify><![CDATA[/opt/homebrew/bin/python3.14 scripts/gen_tables.py --check; echo $? -> 0; WP52_ONLY=S06 sh scripts/stata_slot.sh <scratch> <scratch>/run_wp52.do -> block S06 (52-06's) still ends with its tally and no failure; sh scripts/stata_slot.sh <scratch> <scratch>/run_graph_family.do -> the new refusal cases pass; make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14 -> exit status 0, no entry named as differing]]></verify>
  <done>dash graph dot parsed Stata's grammar and options and refused what Stata refuses.</done>
</task>

<task type="auto" id="52-07-04">
  <name>Run GD-1's tests and commit</name>
  <files>CHANGELOG.md</files>
  <action><![CDATA[Add GD-1's CHANGELOG line (TR-52-07.12) under ## 0.2.0, ### New in WP-52.  git -C $WT pull --ff-only . wp52; GitNexus detect_changes (scope all) and re-run it if it reports partial or truncated.  Run 52-06's test file (test/test_graph_bar.py), test/test_function_test_map.py and the two cscripts through their slot drivers.  Commit `Take graph dot's grammar and options (WP-52 GD-1)'; body: the text of <scratch>/52-07-01-failure.txt, `Regression: test/test_wp52_truth.cscript Q5207-3 -- failed at <base sha> with <text>', each rewritten 52-04 case as `Rewritten: <case> -- <why>', `Fixture: test/fixtures/gdot_truth.json (scripts/extract_graph_family_truth.do)', `Fixture: test/fixtures/gdot_options_truth.json (scripts/extract_graph_family_truth.do)'.  The drawing cases Q5207-1, -2, -4, -7, -9 stay out of this run (they need 52-07-07) and are named as pending in the body.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_graph_bar.py test/test_function_test_map.py -q -n0 -> 0 failed, 0 skipped; test_graph_family.cscript ends ALL CHECKS PASSED; git log -1 --format=%s -> ends "(WP-52 GD-1)"; git log -1 --format=%B | grep -ci 'claude\|anthropic' -> 0]]></verify>
  <done>GD-1 was committed on wp52-s07.</done>
</task>

<task type="auto" id="52-07-05">
  <name>Write GD-2's failing tests</name>
  <files>test/test_gdot_draw.py, scripts/extract_graph_family_truth.do, test/fixtures/gdot_spec_samples.json</files>
  <action><![CDATA[Add the block gdot_specs to scripts/extract_graph_family_truth.do (Stata truth, "Spec samples") and run it through scripts/stata_slot.sh with global dash_nobrowser 1, writing test/fixtures/gdot_spec_samples.json (git add -f).  Create test/test_gdot_draw.py with the classes TestGdotGuide, TestGdotMarkers and TestGdotOptions of the TDD stubs.  Build every model with family_page from 52-06's helper module (named in <scratch>/52-07-names.txt): import it, never copy it; if it needs a change for dot, change it there.  Every numeric expectation is read from test/fixtures/gdot_truth.json inside a loop over its probes; no number is typed into the test.  Write no test of source text, of the scheme file's lines or of a file list.  Append Q5207-8 to block S07.  Run on the unmodified tree and save to <scratch>/52-07-05-failure.txt.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_gdot_draw.py -q -n0 -> every test fails (no gdot mapper in _dash_family_dispatch: KeyError or AttributeError); failure saved]]></verify>
  <done>GD-2's failing tests existed and their failure was saved.</done>
</task>

<task type="auto" id="52-07-06">
  <name>Add the default scheme's dot entries</name>
  <files>scripts/extract_scheme_truth.py, test/fixtures/scheme_truth.json, dash-stcolor.scheme</files>
  <action><![CDATA[By the route 52-06 used for the bar entries (read its GB-4 commit and repeat its steps; name them in the commit body), add TR-52-07.6's keys to the default scheme's shipped file, each with its `* provenance:' line naming the s2color or stcolor line it was transcribed from.  The p#dot marker rows (1..15) hold what markerstyle p#dot resolves to, as gdot_truth.json's markers_* probes measured for 1..4 and the style files give for 5..15.  Run the tests that draw under the default scheme: grep -l "scheme_truth\|dash-stcolor" test/*.py, then each file found; a test that holds a graph and changed is rewritten to the new truth, one that only counts the file's lines or lists its directives is deleted, each with a line for the commit body (A-26).  Do not touch the other 25 scheme files.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest <the scheme test files found> test/test_graph_bar.py -q -n0 -> 0 failed; git diff --numstat -- 'dash-*.scheme' -> one line, dash-stcolor.scheme, deletions column 0; grep -c "dot_num_dots\|dot_rectangle\|extend_dots\|p1dot" dash-stcolor.scheme -> 4 or more; make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14 -> exit status 0, no entry named as differing]]></verify>
  <done>The default scheme carried every dot entry map_gdot reads.</done>
</task>

<task type="auto" id="52-07-07">
  <name>Write map_gdot as a row of the skeleton</name>
  <files>dash_render_graph.py, tables/first_words.tsv, test/function_test_map.py</files>
  <action><![CDATA[In dash_render_graph.py add the row "gdot" to _SHAPE_ROWS, the compute function _shapes_gdot, the line map_gdot = _shape_mapper("gdot", _shapes_gdot, "...") and the key gdot in _dash_family_dispatch, in the row form 52-06 landed for ghbar (TR-52-07.7); add the row's exceptions to _map_shapes's docstring table with their tests.  Add _gdot_look, _gdot_guide_positions, _gdot_guide and (_gdot_line_positions only if the engine gives no per-row position).  No function takes a host and nothing is registered: use the renderer's names directly (scheme.dots_style(), _dash_js, _dash_warn_once).  Guide first, then the marker Scatter over the shape table; tags dash_gdot_guide and dash_gdot (D-52-07.d).  Decide D-52-07.e from the guide_* probes: call the page's dash_dot_positions through _dash_js only if it reproduces every probe; else write the measured rule in _gdot_guide_positions' docstring, or stop for "Needs a ruling" 2 if the guide must be recomputed in the page.  Count the guide's dots into the bar_shapes soft cap (TR-52-07.10).  Wire the saved-page filter by naming kind dot in the layer config 52-05 defined (TR-52-07.9); write no JavaScript.  Switch the key on (D-52-07.j): active 1 on the row for graph/gr + dot in tables/first_words.tsv, then /opt/homebrew/bin/python3.14 scripts/gen_tables.py.  Add every new function to test/function_test_map.py.  Edit no renderer part but dash_render_graph.py, and not tables/plot_types.tsv.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_gdot_draw.py test/test_function_test_map.py -q -n0 -> 0 failed, 0 skipped; /opt/homebrew/bin/python3.14 -m pytest test/test_gdot_draw.py -q -n0 -> 0 failed (Bokeh 3.9); /opt/homebrew/bin/python3.14 scripts/gen_tables.py --check; echo $? -> 0; git diff --stat -- dash_render.py dash_render_glyphs.py dash_render_axes.py dash_render_scheme.py tables/plot_types.tsv -> empty; make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14 -> exit status 0, no entry named as differing]]></verify>
  <done>map_gdot, a row of the shape skeleton, drew graph dot's guides and markers from the shape table on both Bokeh versions.</done>
</task>

<task type="auto" id="52-07-08">
  <name>Run GD-2's tests and commit</name>
  <files>CHANGELOG.md</files>
  <action><![CDATA[Run block S07 whole (WP52_ONLY=S07) and test_graph_family.cscript through their slot drivers with global dash_nobrowser 1.  Run 52-06's test file and the tests that hold twoway's dot, found by grep -l "map_dot\|dots_style\|dot_truth" test/*.py.  Add GD-2's CHANGELOG line.  git -C $WT pull --ff-only . wp52; detect_changes.  Commit `Draw graph dot (WP-52 GD-2)'; body: <scratch>/52-07-05-failure.txt's text, `Regression: test/test_gdot_draw.py::TestGdotMarkers::test_marker_xy_equal_stata -- failed at <base sha> with <text>', each scheme test rewritten or deleted as `Rewritten:' or `Deleted:' with its reason, `Fixture: test/fixtures/gdot_truth.json (scripts/extract_graph_family_truth.do)', `Fixture: test/fixtures/gdot_spec_samples.json (scripts/extract_graph_family_truth.do)'.]]></action>
  <verify><![CDATA[block S07 prints "S07 end" and its tally shows 0 failed, 0 skipped; /opt/anaconda3/bin/python3 -m pytest test/test_gdot_draw.py test/test_graph_bar.py <the twoway dot files found> -q -n0 -> 0 failed, 0 skipped; make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14 -> exit status 0, no entry named as differing; git log -1 --format=%B | grep -ci 'claude\|anthropic' -> 0]]></verify>
  <done>GD-2 was committed with twoway's dot unchanged in the output record.</done>
</task>

<task type="auto" id="52-07-09">
  <name>Run the 14 image pairs</name>
  <files>scripts/corpus/bug_pairs.jsonl, BUGS.md</files>
  <action><![CDATA[Write <scratch>/gdot_pairs.jsonl with P1..P14 of the Test plan in the row form pairs.py reads for a family command (the form 52-06 used for its bar pairs; if pairs.py cannot yet run a non-twoway Stata command, stop and report: that tooling is 52-06's or trial-run-52.md's, not rebuilt here).  Run /opt/homebrew/bin/python3.14 scripts/corpus/pairs.py --spec <scratch>/gdot_pairs.jsonl --out <scratch>/gdot_pairs (it takes its own Stata slot; one heavy job at a time).  Judge each pair on the whole image (shape, all margins, guide, markers, labels, legend), never on the item's feature alone, and write the verdict table to <scratch>/gdot_pairs/VERDICTS.md: Same, D88, D89 (place within 2% of the graph, size within 10% of the object, or 2 px), or a difference.  For each difference: file a BUGS.md entry (id by area, S-level), add its row to scripts/corpus/bug_pairs.jsonl and its page under docs/bugs/pairs/<id>, then fix it in dash_render_graph.py with a fixture row added first to the probes test_gdot_draw.py loops over (rule 7; a row, not a new test), or, if the fix is costly, stop for a ruling (M6).  Re-run only the pairs a fix touched.]]></action>
  <verify><![CDATA[<scratch>/gdot_pairs/VERDICTS.md has 14 rows, each with a verdict and none "unjudged"; every row not Same/D88/D89 names a BUGS.md id whose Resolution line is Fixed, Documented (to 52-08) or awaiting a named ruling; /opt/anaconda3/bin/python3 -m pytest test/test_gdot_draw.py -q -n0 -> 0 failed]]></verify>
  <done>Every one of the 14 pairs was judged and each difference fixed, ruled or filed.</done>
</task>

<task type="auto" id="52-07-10">
  <name>Add dot to the output record; commit GD-3</name>
  <files>scripts/arch/family_inputs.py, .archplan/BASELINE-CHANGES.md, CHANGELOG.md</files>
  <action><![CDATA[Run impact on the functions of scripts/arch/family_inputs.py and scripts/arch/inputs.py that will be edited or called.  In scripts/arch/family_inputs.py (52-06's) add to cases(), from test/fixtures/gdot_spec_samples.json: one drawn entry for gdot (layout_1over) and one move entry (the same case under a dropdown filter move).  Run the script; it prints the ids added.  The served parts of the entries follow the ruling 52-06 obtained ("Needs a ruling" 1 here); if none was given, stop and ask.  Take the new entries' records under both interpreters and add them to scripts/arch/baseline/model-bokeh3.9.json and model-bokeh3.8.json by the steps 52-06's GB-6 commit used; every older entry's record must be unchanged.  Add the next numbered row to .archplan/BASELINE-CHANGES.md: the date, the ids added, "Records that changed: none; <n> entries added", and the check that showed it.  Add GD-3's CHANGELOG line.  pull --ff-only, detect_changes, commit `Compare graph dot with Stata and add it to the output record (WP-52 GD-3)'; body: one `Pair: docs/bugs/pairs/<id>' line per filed difference, the verdict counts, the ids added to the record.]]></action>
  <verify><![CDATA[grep -c 'gdot' scripts/arch/baseline/inputs.json -> 2 or more; make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14 -> exit status 0, no entry named as differing; tail -30 .archplan/BASELINE-CHANGES.md | grep -c "gdot\|graph dot" -> 1 or more; git log -1 --format=%s -> ends "(WP-52 GD-3)"; git log -1 --format=%B | grep -ci 'claude\|anthropic' -> 0]]></verify>
  <done>GD-3 was committed: 14 judged pairs, and graph dot in the output record's inputs with the baseline change logged.</done>
</task>

<task type="checkpoint" id="52-07-11">
  <name>Hand back graph dot</name>
  <files>none</files>
  <action><![CDATA[Report: the three shas; the verdict table of the 14 pairs with the pair pages' paths; every difference awaiting a ruling (to be numbered from D93 or the next free number); the options with drawn 0 (for 52-08's Unsupported part); the differences marked Documented (for 52-08's Differences list, with the sentence proposed for each); how D-52-07.e and D-52-07.i were decided; the tests rewritten or deleted and why; the entries added to the output record; anything in 52-05's engine or 52-06's grammar that had to be worked round.  Ask the maintainer to look at the pair pages.  Do not run the full suite; say that the full record (make arch-check), the pictures and the whole suites run only on the maintainer's request (U-4).  Name the next batch: 52.6 (section 52-08, docs, notebook rewriter, version, then WE).]]></action>
  <verify><![CDATA[the hand-back names three shas, 14 verdicts, the drawn-0 list, the Documented list, the record's new ids and batch 52.6]]></verify>
  <done>The maintainer had graph dot, its pairs and the open rulings.</done>
</task>
```

## Section completion criteria

- GD-1, GD-2 and GD-3 are each one commit on `wp52-s07`, subjects ending `(WP-52 GD-1)`, `(WP-52 GD-2)`, `(WP-52 GD-3)`, bodies in BRIEF's form (with `Rewritten:` or `Deleted:` in place of `Flipped:`), no tooling or vendor names.
- AC-52-07.1 to .6, .8 and .10 hold; block S07 and the refusal cases pass under the console binary with no skip.
- `git diff <base>..HEAD --stat -- dash_render.py dash.ado dash.sthlp tables/plot_types.tsv` is empty, and so is the diff of every renderer part but `dash_render_graph.py`; `dash_parse.mata` and `dash_magic.py` differ only between generated markers (the key switched on, D-52-07.j).
- `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` names no entry that differs after the last commit; 52-06's tests pass.
- Every new program has `version 19` and every new Python function its `function_test_map.py` entry (A-34); the fixtures are committed with complete `_meta` (R7).
- The hand-back lists the `drawn 0` options and the Documented differences for 52-08.

## Notes

- **Traps.**
  - `graph dot`'s default dot count is 100; twoway dot's is 75.  Never rely on a default argument of twoway's rule: pass `ndots` always.
  - Stata calls the value axis `y` although it is drawn horizontally; a test that reads the "y axis" of the Bokeh figure reads the category axis.
  - `linegap()` is a percentage relative to a quantity Stata does not document; read it from the `layout_linegap*` probes, do not derive it from `bargap()`.
  - A `Scatter` guide with 100 dots on each of 200 lines is 20,000 glyphs in one renderer: cheap to draw, but it enters the page's data once per `by()` panel; count it (TR-52-07.10).
  - The guide must not enter the axis hull, the legend, the hover or the selection; check each in `test_one_guide_renderer_by_linetype`.
  - A part reads, while it loads, only what an earlier part defines; `dash_render_graph.py` is after `glyphs` and before `axes`, so `dash_dot_positions` (in `axes`) is reached only inside a function body, through `_dash_js`.
  - `cscript` drops globals: set `global dash_nobrowser 1` inside the driver after the `cscript` line, as the other truth scripts do.
  - A skip is not a pass: a case that cannot run says why and fails.
- **Merge rules touched.**  R1 (block `S07`, refusals in `test_graph_family.cscript`), R6 as A-34 restates it, R7, R10 as A-33 proves it.  R3 only if JavaScript is added (it should not be, and not without a ruling).  R2 and R9 are withdrawn (A-25, A-26).
- **Commit-body line forms.**  `Regression: test/<file>.py::<Class>::<test> -- failed at <base sha> with <text>`; `Rewritten: <node> -- <why>`; `Deleted: <node> -- <why> (U-2)`; `Fixture: test/fixtures/gdot_truth.json (scripts/extract_graph_family_truth.do)`; `Pair: docs/bugs/pairs/<id>`.
- **Allowed to differ in the output record (A-33).**  Nothing in `arch-check-fast` before 52-07-10; after it, only the added entries.  In the full check, on the maintainer's request at the batch end: the Stata units that type `dash graph dot` or `dash gr dot` now draw where 52-04 refused; any other difference is a regression.
- **Needs a ruling.**
  1. *Family entries and the record's served parts* (the same question as 52-06's): the record builds `served` and `served_after` parts for every entry, and nothing is built for the served application (A-25).  Do the `gdot` entries hold the saved parts alone, or whatever the served build gives today?  This section follows the answer 52-06 obtained.
  2. *The guide after a recount.*  If the value axis is re-ranged after a saved-page filter and `graph dot`'s stepping rule is not twoway's (so `dash_dot_positions` and `dash_fill_dots` cannot place the guide), following the axis needs a new page function.  A-33 allows a page-script change in 52-05 alone.  May 52-07 add one (stated as an allowed difference, checked in Chrome, the page-function record re-taken and logged), or does the guide stay as first drawn under a filter?
- **To confirm at execution** (each is settled by reading what landed, not by a new decision): 52-06's program names, the note printer and its wording, and the family option table's file; the row form of `_SHAPE_ROWS` and `_shape_mapper`'s signature; the helper module that holds `family_page` and how 52-05's tests run the recount through the engine; how a test reaches a key that is not active; whether pairs.py runs a non-twoway Stata command; whether the engine's axis description gives per-row positions for several yvars; the route for adding scheme keys and which `SchemeParser` reader the look uses; whether the value axis is re-ranged under a filter; the soft cap's switch and measured cap; the steps by which 52-06 added entries to both model baselines.

## Deferred until the served application returns

- `test/test_gdot_served.py::TestServedGdot`: the served document of `graph dot` has one `dash_gdot` and one `dash_gdot_guide` renderer; a filter `foreign == 1` changes the dots' values to the fixture's while the categories stay; a tap on a dot writes its members into the page selection (was AC-52-07.7 and BR-52-07.9's served half; the fixture probe `served_filter`).
- Served emission of the `gdot` row, its compute function and the `_gdot_*` helpers (52-03's deferred emission carries the part whole).
- The served recompute of the markers under a filter, and P4-3's rule that a served dashboard re-forms the groups fully, with no mark.
- The guide following the value axis after a served move (as twoway's `_dot_fill` does for `dash dot`).
- The served and served-after parts of the `gdot` entries in the output record (Notes, "Needs a ruling" 1).
