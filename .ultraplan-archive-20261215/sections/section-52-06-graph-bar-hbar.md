# Section 52-06: `dash graph bar` and `dash hbar`

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

> Read `index.md`, "Update of 03dec2026", first, then "Phase 4 review (24nov2026)": they amend this file where they differ.

> Part of: WP-52 (Groundwork; `graph bar`, `hbar`, `graph dot`) · Items: GB-1, GB-2, GB-3, GB-4, GB-5, GB-6 · Risk: red · Batch: 52.4 · Depends on: 52-05 (and through it 52-01, 52-03, 52-04) · Blocks: 52-07, 52-08 · Tasks: 18, 6 commits · Case-id prefix: Q5206

## Overview

**What is missing today.**  After 52-04, the words `graph bar`, `gr bar` and `hbar` are rows of `tables/first_words.tsv` with the keys `gbar` and `ghbar`, not yet switched on (A-30), and the entry program `_dash_graph` peels off the standard graph-wide options, refuses overlays and hands a plot-shaped graph to the existing `_dash_plot_*` stages (A-31), but knows nothing about Stata's `(stat) yvars` grammar or the bar options, and `_dash_family_dispatch` has no mapper for the two keys.  After 52-05 the shape rule (`dash_agg_shapes`, page JavaScript run by the build through the engine, A-32) can compute and place bars, but nothing turns a typed command into its `spec`, nothing draws Stata's bar look, and the default scheme file carries no bar colours, gaps or label sizes (`dash.sthlp` says so, in the sentence that begins "directives {cmd:dash} does not carry govern what it does not draw").

**What will be true after.**  A Stata user puts `dash` in front of a `graph bar` or `graph hbar` command (typing `dash hbar ...` for the second, M1, M2) and gets the same graph, interactive, in saved pages and notebooks.

- **GB-1.**  Stata's grammar is parsed exactly: `(asis)`, `(percent)`, `(count)`, `[(stat)] [name=]varname ...`, `if`, `in`, weights, with Stata's return codes and messages for every measured error ([S] A.9).
- **GB-3.**  `map_gbar` and `map_ghbar`, two rows of the family skeleton `GlyphMapper._map_shapes` (A-29), draw the bars through the engine with Stata's widths, gaps, stack order, baseline, bar labels, legend and default titles, measured against Stata.  This commit switches the keys `gbar` and `ghbar` on.
- **GB-4.**  The default scheme (`stcolor`) supplies bar colours, outlines, intensity, gaps and label sizes, measured; the other 25 shipped schemes keep s2color's values for these entries until WP-53.
- **Maintainer checkpoint** on the first image pairs.
- **GB-2.**  Every option Stata's `graph bar` takes is accepted (M5): the drawn ones are drawn, the others are named in a note and listed for the help's Unsupported part; `by()` works (M9).
- **GB-5.**  The command leaves Stata's r() results plus `r(filename)` (M7), refuses overlays in Stata's words (M9), and adds a note above the measured size cap but still draws (M12).
- **GB-6.**  Image pairs for a stated matrix of cases; for `graph bar` with `over()` a notebook test and a headless-Chrome test of click and filter recount (A-26); the bar types join the output record's inputs (A-33).

**Test order and commit rule.**  Six commits on `wp52-s06`, in this order: GB-1, GB-3, GB-4, (checkpoint, no commit), GB-2, GB-5, GB-6.  GB-2 comes after the checkpoint because the index (batch 52.4) puts "the remaining options" after the maintainer has seen the first pairs.  Each item starts with a task that writes its failing tests and saves the failure text; its last task commits.  No full suite inside the section.  Every task that changes code ends with `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` (A-33).

### Section decisions (binding on the executor)

- **D-52-06.a Where the grammar is parsed.**  In Mata, by value, in `dash_graph.mata`: `_dash_gbar_split(string scalar rest)` cuts the command into the yvars text, the `if`/`in`/weight text and the option text at depth 0 (parentheses, brackets and quotes respected), setting locals `_gb_yvars`, `_gb_quals`, `_gb_opts`; `_dash_gbar_yvars(string scalar yvars)` parses the yvars text and sets locals `_gb_n` (count), `_gb_stat<k>`, `_gb_var<k>`, `_gb_name<k>` (the `name=` target or ""), `_gb_form` (`asis` | `percent` | `count` | `stat`), `_gb_rc` and `_gb_msg` (0 and "" when good).  `_dash_graph` then runs `syntax [if] [in] [aw fw pw]` on `_gb_quals` (so `iweight` gives Stata's own `iweights not allowed`, r(101)), `marksample`-style row selection, and its own option `syntax` (PD-52.7).  User text reaches the screen only through `_dash_say` (Mata, `dash_parse.mata`).
- **D-52-06.b The statistic words.**  Accepted: `mean`, `meanci`, `median`, `p1`..`p99`, `sum`, `count`, `percent`, `min`, `max`, and `collapse`'s others: `sd`, `semean`, `sebinomial`, `sepoisson`, `rawsum`, `iqr`, `first`, `last`, `firstnm`, `lastnm` ([S] A.1).  The exact accepted set and each word's minimum spelling come from trial T-4's fixture (`gbar_options_truth.json` key `stats`); a word Stata refuses is refused with `(<word>) invalid statistic`, r(198).  A statistic stays in force for the variables after it until the next `(stat)`; with no `(stat)` the default is `mean`; with no y variable and an `over()` the form is `percent` ([S] A.1).
- **D-52-06.c The plot written to the graph JSON (PD-52.5).**  One plot: `{"type": "gbar"|"ghbar", "yvar": "<first y variable or empty>", "xvar": "", "options": {...}}` whose options carry, beside the translated standard options: `gb_stats` (JSON list of `[stat, var, label]`), `gb_over` (JSON list of `[var, {suboptions}]`, outermost last, as typed order reversed where Stata nests that way; from T-4, default: the first `over()` typed is the innermost), `gb_flags` (object), `gb_weight` (`[kind, expression variable]` or null), `gb_look` (bar(#,...) lists, gaps, intensities, blabel, yvaroptions), `gb_labels` (value labels of each over variable for the values present, and each y variable's label).  The data file holds every y variable, over variable, sort variable, weight variable and by() variable.  Names of keys already written by 52-04's skeleton win over these; re-read `_dash_graph.ado` first and keep one naming.
- **D-52-06.d The mappers are rows (A-29).**  `map_gbar` and `map_ghbar` are two rows of the family skeleton `GlyphMapper._map_shapes` with the row table `_SHAPE_ROWS`, in the part `dash_render_graph.py`, written the way `_map_fit` and `_FIT_ROWS` are in `dash_render_glyphs.py` (`.archplan/arch5-report.md` section 2).  A type is three things:
  1. a **row** of `_SHAPE_ROWS`: `"gbar": {"kind": "bar", "orient": "v"}` and `"ghbar": {"kind": "bar", "orient": "h"}`, plus only what a type does differently;
  2. a **compute function**, here one for both rows, `_shapes_gbar(self, fig, source, yvar, xvar, options, view, color_idx)`: it reads the layer's `gb_*` options and the scheme and answers the engine's `spec` and the `look` (TR-52-06.4);
  3. **one line** naming both, as `map_lfit = _fit_mapper("lfit", _fit_lfit, "...")` does: `map_gbar = _shape_mapper("gbar", _shapes_gbar, "...")`, `map_ghbar = _shape_mapper("ghbar", _shapes_gbar, "...")`.

  Each mapper keeps the signature every twoway mapper has, `(self, fig, source, yvar, xvar, options, view=None, color_idx=0)`, and is found by the drawing code through `_dash_family_dispatch(mapper)` (dict internal key to bound mapper method), read after the twoway tables.  There is no registered callable, no registry and no `host` object: the part runs in the renderer's one namespace and uses every earlier name directly (A-28).  If 52-05 landed `_map_shapes`, `_SHAPE_ROWS` and `_shape_mapper`, this section adds its two rows and its compute function; if 52-05 landed the engine's drawing helpers alone, task 52-06-04 writes the skeleton here in `_map_fit`'s form, with the docstring table of what each row does differently and the test that holds it (to confirm at execution).  The twoway tables are not touched: `tables/plot_types.tsv` keeps its 44 rows, `_dash_glyph_dispatch` its entries and `_dash_plot_type_names()` its answer.
- **D-52-06.e Geometry.**  Bar width, the gaps (`bargap()`, group, super-group, `outergap()`, `over(, gap())`), stack order, the base and `exclude0` are the engine's (52-05 D-52-05.e/f) fed from `test/fixtures/graph_family_geometry_truth.json` (trial T-4).  This section adds nothing to the arithmetic; where an image pair shows a place off by more than D89 allows, the fixture gains a measured key and the engine reads it (one commit, inside the item that found it).
- **D-52-06.f Bar labels.**  `blabel(bar|total|name|group, position(outside|inside|base|center) gap() format() <textbox options>)` is drawn as one `Text` glyph at level `annotation`, tagged `_DASH_MLABEL_TAG` (`"dash_mlabel"`, `dash_render_core.py`), on a source of one row per label, so the readers `MarkerLabels` and `mlabel_sets` in `test/conftest.py` read them.  Text: `bar` = the bar's value in `format()` (default from T-4; `%9.0g` if unmeasured); `total` = the stack's running total; `name` = the y variable's label; `group` = the innermost group's label.  Place: from the geometry fixture's `blabel` keys; default `outside` = beyond the bar's end by `gsize barlabel_gap` (`tiny`), `inside` = inside the end by the same gap, `base` = inside the base, `center` = the bar's middle.  The size is the scheme's `gsize pbarlabel` (stcolor: `small`).  Labels under a filter recount: the label's text and place are read from columns of the shape table that `dash_agg_shapes` returns, so the first draw and the recount are the same code (A-32) and the labels need no script of their own.  If 52-05's shape table as landed has no such columns, this section stops and asks before adding page JavaScript (Notes, "Needs a ruling" 2); it never adds a second callback beside `_dash_filter_callback`.
- **D-52-06.g Legend and titles.**  A legend is drawn when there are several series (several y variables, `asyvars`, or `stack`), one entry per series, keyed by a filled rectangle of the bar's look, built with `_dash_legend_entries(plot_renderers, var_labels=None, default_level=None)` (`dash_render_legend.py`) if it accepts quads, else by the part's own `LegendItem` list (to confirm at execution).  Legend labels and the value-axis title are from the geometry fixture's `titles` rows; defaults: one y variable: title `mean of price` (the statistic and the variable **name**, or its label if T-4 measured the label), no legend; several: no title and legend labels `mean of price`, `mean of weight`; `(percent)`: `percent`; `(count)`: `frequency`.  `nolabel` uses variable names; `showyvars` adds the y variables as an axis level; `legend()` options act as for twoway.
- **D-52-06.h Scheme scope.**  "Default scheme" is `stcolor`, the scheme Stata ships as its default.  `scripts/extract_scheme_truth.py` gains the bar family keys for every scheme in the fixture (the fixture is truth and costs nothing), but `dash-<name>.scheme` is rewritten for `stcolor` only in this WP (A-17): the other 25 files stay byte-identical (checked with `git diff` in the task's verify step; no test holds it), and for them `SchemeParser` falls back to its built-in s2color values.  WP-53 writes the other 25.
- **D-52-06.i What is drawn before the checkpoint.**  The structure options: `over()` with `sort()`, `descending`, `reverse`, `relabel()`, `gap()`; `asyvars`, `ascategory`, `stack`, `percentages`, `cw`, `nofill`, `missing`, `allcategories`; `exclude0`; `blabel(bar)` at its default place; `by()`; the standard options 52-04 peels.  Everything else in Stata's table is GB-2, after the checkpoint.
- **D-52-06.j Drawn or noted (GB-2).**  The measured table (`_dash_family_opts("gbar")`, rows `(name, min, takes value, drawn)`) is the single list.  Its rows live in `tables/` and are written out by `scripts/gen_tables.py` (A-30; TR-52-06.3).  This section sets `drawn` to 1 for: every option of D-52-06.i; `over(, label(<angle labsize labcolor labgap nolabels alternate>) axis(<off noline lcolor lwidth>))`; `bar(#, <color fcolor fintensity lcolor lwidth lpattern lalign>)`; `bargap()`, `outergap()`, `intensity()`, `lintensity()`, `pcycle()`; `blabel()` in full (D-52-06.f); `yvaroptions()`, `showyvars`, `nolabel`, `assecondcategory`, `groupyvars`; `yalternate`, `xalternate`, `yreverse`; `yscale()`, `ylabel()`, `ytick()`, `ymlabel()`, `ymtick()`, `ytitle()`, `yline()`; `text()`; `aspect()`; legend options; title, subtitle, note, caption; `scheme()`, `name()`, `saving()`, `xsize()`, `ysize()`, `graphregion()`, `plotregion()`, `nodraw`, `scale()`; `cilevel()`, `ciline()` (the `meanci` spike, drawn as one `segment` renderer with caps as two more).  `drawn` is 0, with the note `dash: option <name>() is not drawn by dash graph bar` (wording as 52-04's skeleton prints for an undrawn option; one note per option per command), for anything else Stata accepts, expected to include `catlabellist()`, `catlabeladdmax`, `catlabelformat()` and the textbox and label suboptions outside the lists above.  A suboption not in a drawn option's list is noted the same way, naming the suboption.  Each `drawn` 0 row is listed for 52-08's Unsupported part in `<scratch>/52-06-unsupported.txt` and in the commit body.
- **D-52-06.k Results (PD-52.16).**  What Stata's `graph bar` leaves in r() is measured in 52-01; default if the trial report is silent: `graph bar` leaves nothing in r(), so `dash graph bar` returns `r(filename)` alone, and certification case Q5206-30 holds that `return list` has exactly that name.
- **D-52-06.l Size cap (PD-52.12, A-12).**  The `bar_shapes` soft cap starts at 5,000 (52-04) and is measured here (GB-5): pages of 1,000, 2,000, 5,000, 10,000 and 20,000 bars are opened in headless Chrome and the time from load to first complete render and the time of one hover hit are read; the threshold is the largest count whose first render stays under 2 seconds on this machine, rounded down to one significant figure; 5,000 stays if the measurement is not conclusive ([B] 12 estimates 5,000 to 10,000).  The note is `dash: <n> bars may be slow in the browser (over <cap>)`.  The measurement is work, recorded in the commit body; no test holds a time.
- **D-52-06.m Pairs.**  The pair rows live in a new spec file `scripts/corpus/family_pairs.jsonl`, run with `pairs.py --spec`, in the row form trial T-2 gave the extended `pairs.py` for a Stata command that is not twoway (today `check_row` requires the field `twoway`; T-2 either widened it or added a field such as `stata`; follow T-2).  Pair pages go to `docs/bugs/pairs/gbar-<case>/`.  A pair matches only if the whole image does (D90); D88 and D89 differences are closed "Will not be fixed"; any other difference is fixed here, or stops for a ruling (numbered from D93) when costly (M6).
- **D-52-06.n Switching the keys on (A-30).**  The rows for `hbar` and for `graph`/`gr` + `bar` in `tables/first_words.tsv` get `active` 1 in GB-3's commit, the one that lands the drawing code, followed by `scripts/gen_tables.py`.  Until then GB-1's cases reach the grammar by calling the entry program as `_dash_graph gbar <rest>` and `_dash_graph ghbar <rest>` (its interface), or through the test switch 52-04 kept, if it kept one (to confirm at execution); the typed forms are cases of GB-3's block.

## Risk: [red] -- a whole Stata command reproduced from measurements, with a rewritten scheme file

**Why.**  `graph bar`'s layout is in Stata's class files and cannot be read ([S] A.8); its option list is long and nested; the default scheme file every existing graph reads is regenerated; and this is the first new first word users can type.

**Risk factors.**
1. The yvars grammar has forms `syntax` cannot parse; a hand parser can mis-cut quoted text, parentheses in `if` expressions or `name=` forms.
2. Gaps, label places and titles are only as right as trial T-4's fixture; a missing key is found late, in an image pair.
3. Regenerating `dash-stcolor.scheme` can change a twoway graph (index R10).
4. `SchemeParser._init_properties` is read by every graph; a new attribute with a wrong fallback changes nothing visibly until a scheme lacks the key.
5. The option table is large: an option accepted by `syntax` under a wrong minimum spelling silently changes meaning.
6. Bar labels must follow a recount; a page-script addition here is not among the differences A-33 allows in advance.
7. Each saved-page build costs about a second, and the everyday run must stay under five minutes (U-4).
8. `dash graph bar` must not disturb `dash bar` (twoway's), M2.

**Mitigation.**
1. `_dash_gbar_split` and `_dash_gbar_yvars` are Mata, by value, each with a table-driven cscript block (R1: `test/test_graph_family.cscript`) covering every form of [S] A.1 and every error of A.9.
2. 52-06-03 lists the fixture keys the drawing needs before any drawing code; a missing one is added to `scripts/extract_graph_family_truth.do` and re-extracted first.
3. `make arch-check-fast` after GB-4 must show no entry that differs (A-33); `git diff --numstat` must show `dash-stcolor.scheme` with insertions only and no other `dash-*.scheme` file.
4. One looped saved-page test draws a bar graph under stcolor (the fixture's values) and under a scheme without the keys (s2color's values) and reads both from the drawn bars.
5. The table and the `syntax` line are written from the same rows of `tables/` by `scripts/gen_tables.py`; the certification cases loop over the measured fixture at minimum and full spellings.
6. D-52-06.f: label columns come from the shape table; any new page script stops for a ruling first and is then checked in Chrome (R3).
7. Saved-page tests share module-scoped pages; a test that proves slow goes to the batch or release tier (A-27).
8. `make arch-check-fast` after GB-1 and GB-3, and certification case Q5206-5.

## Dependencies

- **Depends on:**
  - 52-05: the page function `dash_agg_shapes` and the way the build calls it through the engine (`_dash_js`, `dash_render_core.py`); the Python drawing helpers `_dash_cat_axis`, `_dash_shape_layer`, `_dash_shapes_update` in `dash_render_graph.py` (no `host` argument, A-32); the recount on `_dash_filter_callback` and the click path.
  - 52-04: the rows of `tables/first_words.tsv` for `hbar` and `graph`/`gr` + `bar` (written out by `scripts/gen_tables.py` as `_dash_first_words()` in `dash_parse.mata`); the `_dash_graph` skeleton, which calls `_dash_parse_graph_opts` and the `_dash_plot_*` stages of A-31, with by(), name(), the overlay refusal and results; `test/test_graph_family.cscript`; the soft-cap pieces of A-12 (`_DASH_WARN_LIMITS`, `_dash_limits(..., kind="warn")`, `_dash_soft_cap`).
  - 52-03: the part `dash_render_graph.py` in `_DASH_RENDER_PARTS` (`dash_render.py`) and `_dash_family_dispatch(mapper)`; `_dash_graph.ado` and `dash_graph.mata` with their Mata guard.
  - 52-01: trial T-2 (pairs for non-twoway commands); T-4 (`test/fixtures/gbar_options_truth.json` and `graph_family_geometry_truth.json`); the measured overlay words and r() results; `scripts/extract_graph_family_truth.do`.  Re-read `.ultraplan/research/trial-run-52.md` first.
- **Blocks:** 52-07 (`graph dot` reuses the grammar parser, the option rows and the skeleton), 52-08 (help, notebook rewriter, gallery).
- **Parallel batch:** none; 52.4 holds this section alone.
- **Can run with:** nothing; one Stata slot at a time (`scripts/stata_slot.sh`).

## Evidence

Read at main `a744871a` on 03dec2026.  Names are given with their file and no line number; find one with `grep -n "<name>" dash.ado dash_parse.mata dash_render*.py tables/* scripts/gen_tables.py`.  `_dash_graph.ado`, `dash_graph.mata`, `dash_render_graph.py` and `tables/first_words.tsv` do not exist at that head (52-03 and 52-04 create them): they are read at this section's base.

Stata's syntax ([S] A.1, from `g/graph_bar.sthlp`):

```
gr:aph bar  yvars [if] [in] [weight] [, options]
gr:aph hbar yvars [if] [in] [weight] [, options]
yvars:  (asis) varlist
      | (percent) [varlist] | (count) [varlist]
      | [(stat)] varname [[(stat)] ...]
      | [(stat)] varlist [[(stat)] ...]
      | [(stat)] [name=]varname [...] [[(stat)] ...]
```

Errors measured in a batch run on auto ([S] A.9), the ones that concern bar:

| Command | Message | rc |
|---|---|---|
| `graph bar` (nothing) | graph specification required | 198 |
| `graph bar make` | string variable make not allowed with statistic mean | 109 |
| `graph bar price, over(nosuch)` | variable nosuch not found | 111 |
| `graph bar (foo) price` | (foo) invalid statistic | 198 |
| `[iw=]` | iweights not allowed | 101 |
| `graph bar (meanci) price [pw=mpg]` | pweights not allowed with statistic meanci | 198 |
| four `over()` | may not specify more than 3 over() options | 198 |
| two yvars + three `over()` | may not specify more than two by variables when a varlist is specified | 198 |
| unknown option | option junk not allowed | 198 |
| `graph hbar price if price<0` | no observations | 2000 |

Options ([S] A.1 table): group `over()` (repeatable), `nofill`, `missing`, `allcategories`, `groupyvars`; yvar `ascategory`, `assecondcategory`, `asyvars`, `percentages`, `stack`, `cw`; look `outergap([*]#)`, `bargap(#)`, `intensity([*]#)`, `lintensity([*]#)`, `pcycle(#)`, `bar(#, barlook_options)`, `cilevel(#)`, `ciline()`; legend/labels legend options, `nolabel`, `yvaroptions()`, `showyvars`, `blabel()`; axis `yalternate`, `xalternate`, `exclude0`, `yreverse`, `yscale()`, `ylabel()`, `ytick()`, `ymlabel()`, `ymtick()`, `ytitle()`; other `text()`, `yline()`, aspect, std options, `by()`.  over suboptions: `relabel()`, `label()`, `axis()`, `gap([*]#)`, `sort(varname)`, `sort(#)`, `sort((stat) varname)`, `descending`, `reverse`, `catlabellist()`, `catlabeladdmax`, `catlabelformat()`.  [S] marks as not examined: `blabel()`'s details, the cat-axis label and line option lists, default titles and legend labels, the style chain from `p#bar` to colours.  [S] A.1 lists `asis` only as a yvars form (`(asis) varlist`), not as an option.

Scheme entries ([S] A.1, A.7; the numbers are lines of Stata's own `scheme-s2color.scheme`): `relsize bar_gap 0pct`, `bar_groupgap 67pct`, `bar_supgroupgap 200pct`, `bar_outergap 20pct` (230-233); `intensity bar full`, `intensity bar_line full` (1285-1286); `barlabelstyle bar none` (2254); `barlabelpos bar outside` (1894); `gsize barlabel_gap tiny` (171); `textboxstyle barlabel small_label` (1346); `axisstyle bar_scale_vert vertical_withgrid`, `bar_scale_horiz horizontal_withgrid`, `bar_group horizontal_notick`, `bar_var horizontal_notick`, `bar_super horizontal_nolinetick` (1825-1832); `margin bargraph bargraph` (744); `areastyle bar_plotregion plotregion` (1498); per-series `shadestyle p#bar` (832), `areastyle p#bar` (1611), `linestyle p#bar` (989).  stcolor overrides: `color p1..p15 = stc1..stc15`, `gsize pbarlabel small` (12).

What dash's default scheme file carries today (`dash-stcolor.scheme`, re-read 03dec2026):

```
* Bar and area outline widths (Stata: linewidth pbar, linewidth
linewidth pbar  thin
gsize pbarlabel         small
```

and no `p#bar` colour rows, bar gaps or bar-label entries (`grep -c "bar_gap\|p1bar\|barlabel_gap\|barlabelpos" dash-stcolor.scheme` gives 0).  `SchemeParser` (`dash_render_scheme.py`) already resolves part of the family: the built-in fallbacks `"gsize pbarlabel": "small"` and `"linewidth pbar": "thin"` in the class table `_FALLBACK_PROPS`, and the per-series intensity chain in `_init_properties`:

```
        self.p_bar_intensity: "list[float]" = [
            self._intensity(self._first_present(
                (f"intensity p{i}bar", "intensity pbar", f"intensity p{i}",
                 "intensity p")) or "intensity p", self.fill_alpha,
                clamp=False)
            for i in range(1, 16)]
```

In the same class: `_init_properties`, `default_color(index, plot_type="scatter")` through `_cycle_for(plot_type)`, `area_intensity(index, plot_type="area")`, `plot_line_width(index=0, ...)`, the axis-style table `_AXISSTYLE_FLAGS` and `axis_style_tokens`.  `scripts/extract_scheme_truth.py` resolves composite styles through a table:

```
    "areastyle": {"linestyle": "linestyle", "shadestyle": "shadestyle"},
    "shadestyle": {"color": "color", "intensity": "intensity"},
```

and its header says `--out test/fixtures/scheme_truth.json          # also updates dash-*.scheme`.

The help sentence that becomes false (`dash.sthlp`; corrected by 52-08, PD-52.18, not here):

```
directives {cmd:dash} does not carry govern what it does not draw: the styling of {cmd:graph bar}, {cmd:box}, {cmd:pie},
```

The pattern the mappers follow (`dash_render_glyphs.py`, class `GlyphMapper`):

```
    _FIT_ROWS = {
        "lfit":    {"cols": ("x", "y"), "dash": "solid"},
        "qfit":    {"cols": ("x", "y")},
    ...
    def _map_fit(self, ptype, compute, fig, source, yvar, xvar, options,
                 view=None, color_idx=0):
    ...
    def _fit_mapper(ptype, compute, summary):  # noqa: N805 -- called in the class body
```

`_map_fit`'s docstring holds a table of what each type does differently, each with its test in `test/test_fit_family.py`; `_map_fitci` with `_FITCI_ROWS`, `_map_pc_arrow` with `_PC_ARROW_ROWS` and `_map_range_point` are the other skeletons.  `_dash_glyph_dispatch(mapper)` (`dash_render_core.py`) is the twoway table of plot-type name to `GlyphMapper` method; `_dash_plot_type_names(mapper=None)` is beside it.  The parts are listed in `_DASH_RENDER_PARTS` (`dash_render.py`): `engine, core, formats, statistics, options, scheme, glyphs, axes, text, legend, by, layout, key, filters, expression, renderer, notebook, serve, main`; `graph` is loaded after `glyphs` and before `axes` (A-28).

Twoway's bar mapper, for the bar look to copy: `GlyphMapper.map_bar(self, fig, source, yvar, xvar, options, view=None, color_idx=0)` (`dash_render_glyphs.py`); the outline-only overlay tagged `dash_outline` (WP-47 PT-4); marker labels as a `Text` glyph tagged `_DASH_MLABEL_TAG = "dash_mlabel"` (`dash_render_core.py`); legends through `_dash_legend_entries(plot_renderers, var_labels=None, default_level=None)` (`dash_render_legend.py`); notes through `_dash_warn_once(key, message, stacklevel=4, each_y=False)` (`dash_render_core.py`); the member row ids of a shape through `GlyphMapper._agg_member_ids(source, view)` (`dash_render_glyphs.py`).

Limits (`dash.ado`, program `_dash_limit_table`): rows `graphs images plots filter_options by_groups tabs filters reflines added_text table_rows`, each `key=default,ceiling`; in Python `_DASH_LIMITS` and `_dash_limits(build_options)` (`dash_render_core.py`).  Soft caps are not rows of that table (A-12): they are 52-04's second local `key:cap:ceiling`, the dict `_DASH_WARN_LIMITS`, `_dash_limits(..., kind="warn")` and `_dash_soft_cap`.

The stage hand-over (A-31, A-34): `_dash_stg_put(names)` and `_dash_stg_get(names)` are Mata functions in `dash_parse.mata`; `_dash_parse_graph_opts` and the stages `_dash_plot_by_panels`, `_dash_plot_route` are programs of `dash.ado`.

The tables (A-30): `tables/` holds `options.tsv`, `suboptions.tsv`, `plot_types.tsv` and a `README.md`; `scripts/gen_tables.py` rewrites the generated blocks, and `scripts/gen_tables.py --check` exits 1 and prints `differs from the tables: ...` when a file was edited by hand.

Image pairs (`scripts/corpus/pairs.py`): a row needs `id`, `title`, `setup`, `twoway`, `kind` (`check_row`); `KINDS = ("image", "png", "text")`; keys are items drawn in one of the script's `COLOURS` and measured by one of its `MEASURES`; `dash_command(r)` is `r.get("dash") or extract.to_dash(r["twoway"])`; `--spec` names the rows file (default `scripts/corpus/bug_pairs.jsonl`), `--out` the output folder, `--only` one id.  Whether it runs a non-twoway Stata command is trial T-2's answer.

The output record (A-33): `scripts/arch/record.py` renders the frozen inputs of `scripts/arch/baseline/inputs.json` (entries `{"id", "group", "spec", "data", "move", "js"}`; `scripts/arch/inputs.py`, `GROUPS = ("corpus", "date", "ado_scheme", "move")`, `append_moves`, `fast_subset`); `scripts/arch/extra_moves.py` is the one script that added entries after the freeze; baselines are `scripts/arch/baseline/model-bokeh3.9.json` and `model-bokeh3.8.json`; a baseline change is a numbered row of `.archplan/BASELINE-CHANGES.md` (17 rows on 03dec2026).  An entry's record has the parts `saved`, `served`, `served_after`, `saved_after`.

Test helpers (A-34): `test/common_helpers.py` (reading the renderer's text, JSON fixtures: `json_reader`, `json_fixture`, `gm`) and one `test/<x>_helpers.py` per shared helper set (`test/glyphs_helpers.py`, `test/scheme_fidelity_helpers.py`, `test/notebook_browser_helpers.py`); headless Chrome through `RangeProbe` in `test/range_probe.py`; notebooks through `test/notebook_kernel.py`.

### Existing tests this section rewrites (A-26: a changed behaviour rewrites its test; none is joined by a second)

- Tests that draw a graph under `dash-stcolor.scheme` and fail after GB-4 because the file gained lines: find them by running the scheme files' tests (`grep -ln "dash-stcolor" test/*.py` names `test/test_scheme_resolution.py` alone on 03dec2026; run it and `test/test_scheme.py`, `test/test_scheme_fidelity.py`, `test/test_scheme_fallback_provenance.py`, `test/test_scheme_consumption.py`).  A test that holds a graph is rewritten to the new truth; a test that only counts the file's lines or lists its directives is deleted with a line in the commit body (U-2).
- 52-04's certification cases that `dash graph bar ...`, `dash gr bar ...` and `dash hbar ...` are refused or reach a skeleton that draws nothing: rewritten in GB-3 to the drawn result.
- Nothing is needed for `test/test_every_plot_type_draws.py` or `test_mode_parity.py::TestTheCorpusIsComplete`: both read `_dash_plot_type_names()`, which keeps the 44 twoway types (A-29).
- Today's commands unchanged: the output record (`make arch-check-fast`), not a replay test (A-33).

## User stories

- **US-52-06.1** As a Stata user with existing code, I want `dash graph bar (mean) price (median) mpg, over(foreign)` to run unchanged with `dash` in front, so that my do-file needs no rewriting.
- **US-52-06.2** As a Stata user with existing code, I want a mistake to give Stata's own return code and message, so that my scripts' error handling still works.
- **US-52-06.3** As a Stata user with existing code, I want the bars, gaps, labels, legend and titles where Stata puts them, in the default scheme's colours, so that the page looks like my graph.
- **US-52-06.4** As a Stata user with existing code, I want every option I already use to be accepted, and to be told when one is not drawn, so that nothing fails silently.
- **US-52-06.5** As a dashboard builder, I want horizontal bars by typing `dash hbar`, stacked and percentage bars, bar labels and `by()` panels, so that I can build the usual summary graphs.
- **US-52-06.6** As a dashboard builder, I want a bar graph in a saved page to follow filters and clicks, and to show inline in a notebook, so that it behaves like the page's other graphs.
- **US-52-06.7** As a dashboard builder, I want to be told, not stopped, when a graph has so many bars that the browser may be slow.

## Business requirements

- **BR-52-06.1** Every command form of Stata's `graph bar` and `graph hbar` syntax is accepted with `dash graph bar` / `dash gr bar` / `dash hbar` (M1, M2), and `dash bar` still draws twoway's bar.
- **BR-52-06.2** Each measured error gives Stata's return code and Stata's one-line message (M7).
- **BR-52-06.3** Every option Stata accepts is accepted; each is either drawn or named in a note and listed as unsupported (M5).  An option Stata refuses is refused with Stata's words.
- **BR-52-06.4** For the stated matrix of cases the image pair with Stata matches in whole, or each difference is closed under D88/D89, fixed, or ruled (M6, D90).
- **BR-52-06.5** Under the default scheme, bar colours, outline, intensity, gaps and label sizes are the scheme's, measured (M14 for the default scheme; the rest is WP-53).
- **BR-52-06.6** `by()` draws one panel per group as Stata does (M9); the command cannot be overlaid with other plots and says so in Stata's words (M9).
- **BR-52-06.7** The command leaves the r() results Stata leaves, plus `r(filename)` (M7).
- **BR-52-06.8** Above the measured cap a note is printed and the graph is drawn (M12).
- **BR-52-06.9** `graph bar` with `over()` works in a saved page (filter recount, click) and inline in a notebook (A-25, A-26); every case is tested as a saved page.
- **BR-52-06.10** No existing command draws differently (R10, proven by the output record, A-33); the other 25 scheme files are unchanged.
- **BR-52-06.11** withdrawn (A-27): no seconds budget for a section.

## Technical requirements

- **TR-52-06.1 Grammar (GB-1), `dash_graph.mata`.**
  - `void _dash_gbar_split(string scalar rest)` and `void _dash_gbar_yvars(string scalar yvars)` per D-52-06.a/b.  Rules of `_dash_gbar_yvars`, in order: empty text and no `over()` -> rc 198 `graph specification required`; `(asis)` first -> form `asis`, the rest a varlist; `(percent)` or `(count)` first -> that form, varlist optional; else tokens are `(stat)` or `[name=]varname` or a varlist pattern (`_gb_var<k>` holds one expanded variable each, expanded by `unab` in the ado after the split); an unknown `(word)` -> rc 198 `(<word>) invalid statistic`; a string variable under a statistic -> rc 109 `string variable <v> not allowed with statistic <stat>`; `meanci` with pweights -> rc 198 `pweights not allowed with statistic meanci`.
  - Counts: more than three `over()` -> rc 198 `may not specify more than 3 over() options`; several y variables with three `over()` -> rc 198 `may not specify more than two by variables when a varlist is specified`.  The largest number of y variables Stata takes and its message: from trial T-4; if unmeasured, this section measures it in the truth block and reproduces it; until then no limit of dash's own is added.
  - The same variable twice under different statistics without `name=`: Stata's behaviour is measured in Q5206-6 and reproduced (to confirm).
  - No observations after `if`/`in`/weights/missing rules -> rc 2000 `no observations`.
  - An `over()` variable that does not exist -> `variable <v> not found`, r(111) (Stata's own `confirm variable` message).
  - Both names in the guard 52-03 gave `dash_graph.mata` (A-34: every new Mata function called from ado code is a name in its file set's guard).
- **TR-52-06.2 Entry (GB-1), `_dash_graph.ado`.**  In `_dash_graph`'s `gbar`/`ghbar` branch (52-04's skeleton): call the two Mata functions, raise `_gb_rc` with `_gb_msg` through `_dash_say("err", ...)`, run `syntax [if] [in] [aw fw pw]` on the qualifier text, build `gb_stats`, `gb_over`, `gb_flags`, `gb_weight`, `gb_labels` (D-52-06.c), write the data columns, and go on through the `_dash_plot_*` stages exactly as the skeleton does (name(), saving(), nodraw, notebook; A-31).  Locals cross from one program to the next only through `_dash_stg_put` and `_dash_stg_get`, as `_dash_plot` hands them to its stages (A-34).  New helper programs, each `version 19`: `_dash_gbar_parse` (calls the Mata functions and `unab`), `_dash_gbar_over` (parses one `over()` and its suboptions into JSON), `_dash_gbar_spec` (assembles the plot's options).
- **TR-52-06.3 Options (GB-2).**
  - `_dash_family_opts("gbar")` (index interface) returns the table `(name, min, takes value, drawn)`.  Its rows are rows in `tables/` with `test/fixtures/gbar_options_truth.json` as their source, written into `dash_graph.mata` between generated markers by `scripts/gen_tables.py` (A-30).  The table file and its columns are the ones 52-04 or trial T-4 landed for the families (to confirm at execution; if neither landed one, create `tables/family_options.tsv` with the columns `family, name, min, takes_value, drawn`, add its block to `scripts/gen_tables.py` in the form of that script's Mata blocks, and say so in the commit body).  Never edit between generated markers; `scripts/gen_tables.py --check` must stay silent.
  - The `drawn` flags of D-52-06.j are the `drawn` column of those rows, kept by hand in the table, so regenerating keeps them.
  - `_dash_graph` builds its option `syntax` from the table (names with their minimum spellings); an option not in the table gives Stata's `option <name> not allowed`, r(198).  `ghbar` uses the same table (Stata's hbar takes the same options; any difference T-4 measured is a row flag).
  - New programs, each `version 19`: `_dash_gbar_look` (parses `bar(#, ...)`, gaps, intensities, `pcycle()`), `_dash_gbar_blabel` (parses `blabel()`), `_dash_gbar_noted` (prints the notes of D-52-06.j, once per option).
  - The y-axis options are passed to the existing axis machinery under the value axis: for `gbar` the value axis is y; for `ghbar` Stata still calls it the y axis while it is drawn horizontally, so `ytitle()`, `ylabel()`, `yscale()`, `yline()` are applied to the drawn x axis (to confirm against a pair; this is Stata's documented behaviour for hbar).
  - `by()`: the stage `_dash_plot_by_panels` as the skeleton calls it; each panel's layer gets its own view, and the engine runs per panel (`spec["rows"]`).  Category sets per panel: from T-4 (default: each panel shows the categories present in it unless `allcategories`).
- **TR-52-06.4 Drawing (GB-3), `dash_render_graph.py`.**  The rows and the mapper lines of D-52-06.d, and the compute function `_shapes_gbar`, which reads `self._SHAPE_ROWS[ptype]["orient"]` and builds:
  1. `_dash_gbar_engine_spec(options, orient, scheme) -> spec`: turns the `gb_*` options and the scheme's gaps into the engine's `spec` (52-05 D-52-05.b);
  2. `_dash_gbar_look(options, scheme, n_series) -> look`: per series fill colour (`scheme.default_color(i, "gbar")` through the bar cycle of GB-4, then `bar(#, color())`), fill intensity (`intensity()` over `scheme.p_bar_intensity[i]`), outline colour, width and pattern (`lintensity()`, the scheme's `linewidth pbar`), category label look per level (`over(, label())`, the scheme's sizes).

  The skeleton `_map_shapes` then does what every row shares: runs the shape rule through the engine as 52-05 landed the call, adds the layer with `_dash_shape_layer(fig, source, spec, look, view, color_idx)` and the category axis with `_dash_cat_axis(fig, axis, look)` (52-05), and prints the size note (52-05 TR-52-05.1) through `_dash_warn_once`.  What the bar rows add after it, each a function of the part:
  3. the value axis: includes 0 unless `exclude0`; range and ticks by the existing axis code with the engine's `value_min`/`value_max`; the default title of D-52-06.g; grid per `axisstyle bar_scale_vert`/`_horiz`;
  4. bar labels (D-52-06.f) by `_dash_gbar_labels(fig, renderer, options, look)`;
  5. the `meanci` spikes by `_dash_gbar_ci(fig, renderer, options, look)`;
  6. the legend (D-52-06.g) by `_dash_gbar_legend(fig, renderer, axis, options)`.

  No function takes a `host`: each uses the renderer's names directly.  How steps 3 to 6 hang on the skeleton (a row key naming a finishing function, in the way `_FIT_ROWS`'s `tag` names a tagger) is written in `_map_shapes`'s docstring table with the test that holds it.  Every function is exercised by a saved-page test and has a `test/function_test_map.py` entry.
- **TR-52-06.5 Scheme (GB-4).**
  - `scripts/extract_scheme_truth.py`: a new list `FAMILY_BAR_KEYS` with the entries under Evidence (gaps, intensities, bar label style, position, gap and textbox style, the five axis styles, the bargraph margin, the plot region style) and the resolved per-series `p1bar`..`p15bar` fill colour, intensity, outline colour, outline width and pattern (through the existing composite-style table, extended for `areastyle p#bar` -> `shadestyle p#bar` + `linestyle p#bar`); fixture section `scheme_truth.json[<scheme>]["bar"]` for all 26 schemes; scheme-file writing for these keys limited to the set `FAMILY_SCHEMES_WRITTEN = {"stcolor"}` (D-52-06.h).  Each written line carries its `* provenance:` comment as the file's other lines do.
  - `SchemeParser._init_properties` (`dash_render_scheme.py`): new attributes `bar_gap`, `bar_group_gap`, `bar_supgroup_gap`, `bar_outer_gap` (floats, percent of bar width; fallbacks 0, 67, 200, 20), `bar_label_style` (`"none"`), `bar_label_pos` (`"outside"`), `bar_label_gap_px` (from `gsize barlabel_gap`, fallback `tiny`), `bar_fill` / `bar_line` (lists of 15), `bar_line_intensity`, `bar_axis` (dict of the five axis styles' flags, read through the existing `_AXISSTYLE_FLAGS` route).  `_cycle_for("gbar")` and `_cycle_for("ghbar")` return the bar cycle.  Built-in fallbacks are added to `_FALLBACK_PROPS`, the table that holds `"gsize pbarlabel": "small"`, so a scheme file without the keys reads s2color's values.  Run `impact` on `_init_properties`, `_cycle_for` and `default_color` first and report the risk (HIGH is expected: say so before editing).
- **TR-52-06.6 Results, overlays, size (GB-5).**  r() per D-52-06.k, posted by `_dash_graph` after the registration, then `r(filename)`.  The overlay refusal's words for bar from 52-01's measurement, bound in the skeleton's refusal (if the skeleton already holds them, only certification cases are added).  The `bar_shapes` soft cap set to the measured value in the two places 52-04 left at 5,000: the warn local in `dash.ado` and `_DASH_WARN_LIMITS` in the renderer (find both with `grep -n "bar_shapes" dash.ado dash_render*.py`); `impact` on `_dash_limits` first.
- **TR-52-06.7 Parity (GB-6).**  `scripts/corpus/family_pairs.jsonl` with one row per case of the matrix under "Test plan"; pages under `docs/bugs/pairs/gbar-<case>/`; a summary `docs/bugs/pairs/gbar-summary.md` (case, verdict, D-number or fix commit).
- **TR-52-06.8 Maps and guards (A-34).**  Every new program has `version 19`; every new Python function an entry in `test/function_test_map.py`; every new Mata function called from ado code a name in `dash_graph.mata`'s guard; no new shipped file (the file set is 52-03's); every new fixture is written by a committed script and read by a test (R7); a test helper lives in a helper module, never in a test file another file reads.
- **TR-52-06.9 The output record (A-33, GB-6).**  The bar types join the record's inputs: one drawn entry for each of `gbar` and `ghbar` and one move entry (a filter move over the `over()` case), added to `scripts/arch/baseline/inputs.json` by a committed script in the form of `scripts/arch/extra_moves.py`, their records added to both model baselines, and the change logged as the next numbered row of `.archplan/BASELINE-CHANGES.md` (task 52-06-17).

## Boundaries

- Not here: the engine's arithmetic, hover, table, click, recount and the page function `dash_agg_shapes` (52-05; changed only through D-52-06.e's fixture route); `graph dot` (52-07); help text, the Unsupported list's wording, the notebook rewriter, gallery, guide, version (52-08); the first-word table's rows and `dash.ado`'s routing (52-04), except the `active` column of D-52-06.n and the one cap value of TR-52-06.6.
- The other 25 `dash-*.scheme` files, and box, pie, dot and matrix scheme entries: WP-53 (dot entries: 52-07).
- No overlay support, no new limit that refuses, no change to twoway `bar` (PRD section 7).
- Nothing for the served application (A-25): no served emission, recompute, hook or test.  What it would need is listed at the end of this file.
- No test of help, CHANGELOG or summary wording, of file lists, of source text or of the suite's own scripts (A-26).
- Lower case only; no Stata edition differences; no heatmap, sunflower or matamatrix; Chrome only through `test/range_probe.py`'s launcher on files from disk; no web server; no persistent Stata setting; `global dash_nobrowser 1` before any Stata run that builds a page (R14).

## Stata truth

- **Fixtures read** (written by 52-01 through `scripts/extract_graph_family_truth.do`): `test/fixtures/gbar_options_truth.json` (keys expected: `_meta`, `options` rows `(name, min, takes value)`, `over_suboptions`, `stats`, `errors`), `test/fixtures/graph_family_geometry_truth.json` (keys expected under `bar`: `gaps`, `widths`, `stack`, `stack_negative`, `base`, `exclude0`, `blabel`, `titles`, `legend`, `hbar_order`, `by`).  The exact key names are the trial's; 52-06-03 lists the ones found and the ones missing, and adds the missing probes to that script (re-extracted through `scripts/stata_slot.sh`, `git add -f`).
- **This section's probes**, added to `scripts/extract_graph_family_truth.do` when absent: the default title and legend text for one and several y variables, `(percent)`, `(count)`, `nolabel`; `blabel(bar|total|name|group)` text and place at each `position()`; the maximum number of y variables; the same variable twice without `name=`; by() panels' category sets; `return list` after `graph bar`; `filter_recount`: Stata's values for the `over()` case under `if foreign == 1` (the answer the page's recount must reach).
- **Spec samples** (new block `gbar_specs` of the same script, writing `test/fixtures/gbar_spec_samples.json`, `_meta` complete, `git add -f`, R7): for each case id of the geometry fixture, the `dash` command, and the graph JSON and data rows dash wrote for it with `nodraw`.  The saved-page tests build their pages from these, so no test types a spec by hand and each drawn value is held to the Stata answer of the same case id.
- **Scheme**: `scripts/extract_scheme_truth.py --out test/fixtures/scheme_truth.json` (as the script's header documents; run with `/opt/homebrew/bin/python3.14`), reading Stata's scheme files from the installed tree, no Stata run.
- **Truth block** `S06` in `test/test_wp52_truth.cscript` (drawing and values against Stata) and blocks in `test/test_graph_family.cscript` (refusals, messages, return codes; R1).

## TDD test stubs

Under A-26 a pytest test builds a graph and holds what is drawn to Stata's measured answers, looping over fixture rows; return codes, messages and r() results are certification cases.  The page builder for a family graph (`family_page(case_id)`: the saved-page model of one spec sample) lives in a helper module: the one 52-05 created for shapes, or a new `test/graph_family_helpers.py` if 52-05 created none (to confirm at execution); it is written once and 52-07 uses it.

GB-1 (first; red at the base):
- cscript `test/test_graph_family.cscript`, block `S06 GB-1: graph bar grammar and errors` (cases reach the grammar as D-52-06.n says):
  - Q5206-1: each error row of the table under Evidence, for the key `gbar` and (where the row applies) `ghbar`: `capture noisily`, the return code and the exact message line in the log.
  - Q5206-2: `_dash_graph gbar price, over(foreign) nodraw` and the same with `ghbar` give rc 0; `dash graph box price` stays refused as 52-04 left it.
  - Q5206-3: Mata `_dash_gbar_yvars` on a table of yvars texts -> expected `_gb_n`, statistics, variables, names, form: `price`, `price mpg`, `(median) price mpg`, `(mean) price (median) mpg weight`, `(p25) lo=price (p75) hi=price`, `(asis) price mpg`, `(percent)`, `(count) rep78`, `(mean) pr*` (pattern kept for `unab`).
  - Q5206-4: `_dash_gbar_split` on commands holding `if strpos(make, ",") > 0`, `[aw=weight]`, `over(rep78, relabel(1 "a, b"))`, a title with a comma and a parenthesis: the three parts exactly.
  - Q5206-5: `dash bar mpg weight` (twoway's) draws as at the base (rc 0, type `bar` in the written JSON).
  - Q5206-6: the same variable twice without `name=`, and more y variables than Stata takes: Stata's rc and message (from the fixture's `errors` rows).

GB-3:
- Test: `test/test_graph_bar.py::TestDraw::test_bars_equal_stata` -- loops the geometry fixture's structural rows (plain; one over; two overs; two y variables; stack; negative stack; hbar order; `exclude0`), each drawn from its spec sample on a module-scoped page (pages hold three graphs each where possible): one quad renderer per graph; the number of bars, each bar's place, width, base and end equal Stata's measured values within D89's bounds; the value axis includes 0 except in the `exclude0` row.
- Test: `::TestDraw::test_labels_titles_and_legend` -- loops the geometry fixture's `titles`, `legend` and `blabel` rows: the default title, the legend's entries (none with one series, one per series otherwise) and the bar label texts and places (through `mlabel_sets`).
- cscript truth block `S06 GB-3: bars against Stata`: Q5206-10 `dash graph bar (mean) price, over(foreign)`: bar heights equal `collapse`'s (read from the written page's shape source through the cert helpers); Q5206-11 the same for `dash hbar`, two overs and stack; Q5206-12 `dash gr bar price, over(foreign)` gives rc 0, `r(filename)` exists and the page holds one figure.

GB-4:
- Test: `test/test_graph_bar.py::TestScheme::test_drawn_look_equals_the_scheme` -- loops two schemes over one spec sample (two series, two groups): under `stcolor` the drawn bars' fill colour, fill intensity, outline colour and width, the gaps between bars and groups and the bar-label size equal `scheme_truth.json["stcolor"]["bar"]`; under a scheme file without the bar keys they equal s2color's (`scheme_truth.json["s2color"]["bar"]`: gaps 0/67/200/20, label place `outside`, label style `none`).

GB-2:
- Test: `test/test_graph_bar.py::TestOptions::test_drawn_options` -- loops rows of the geometry fixture's option probes `(option text, what to read, Stata's value)` for each drawn option of D-52-06.j that changes what is drawn (bargap, outergap, intensity, bar(1, color()), over label angle, yreverse, yalternate, xalternate, blabel positions, pcycle, showyvars, relabel, the y-axis options on hbar's value axis, `meanci` spikes) and reads the drawn model.  A probe missing from the fixture is added to the extract script first.
- cscript `test/test_graph_family.cscript`, block `S06 GB-2: graph bar options`: Q5206-20 every row of `gbar_options_truth.json` is accepted at its minimum spelling and at full spelling (rc 0, `nodraw`); Q5206-21 one letter shorter than the minimum is refused with Stata's message; Q5206-22 each `drawn` 0 row prints its note once; Q5206-23 `option junk not allowed` r(198); Q5206-24 `by(foreign)` draws two panels; `by(foreign, total)` three.

GB-5:
- cscript block `S06 GB-5: results, overlays, size`: Q5206-30 `return list` after a good command holds exactly the measured names plus `filename`; Q5206-31 `dash graph bar price || scatter mpg weight` is refused with the measured words and code (A-15: a leading parenthesis belongs to the grammar); Q5206-32 with the soft cap's switch (as 52-04 named it) set to 3, a 5-bar graph prints `dash: 5 bars may be slow in the browser (over 3)` and rc is 0 and the page is written.

GB-6:
- Test (notebook tier): `test/test_notebook_graph_bar.py::test_inline` -- a cell holding `dash graph bar price, over(foreign)` under the notebook environment shows one frame whose bars equal the geometry fixture's values for that case (built with the helpers of `test/notebook_kernel.py`, as the WP-51 notebook tests are).
- Test (release tier, headless Chrome): `test/test_graph_bar_chrome.py::TestPage::test_click_and_filter_recount` -- the saved page of `graph bar (mean) price, over(rep78)` beside `scatter price mpg` with a filter on `foreign`, opened from disk through `RangeProbe`: a click on a bar highlights that bar's member rows in the scatter and filters nothing; a filter move changes the bars (and their labels) to the fixture's `filter_recount` values while the groups and their order stay; no console error.

Tests rewritten (A-26): 52-04's "refused" or "draws nothing" cases (GB-3); any scheme test that holds a graph changed by the added lines (GB-4).

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| grammar, errors, twoway bar unchanged | cscript `test_graph_family.cscript` S06 GB-1 (Q5206-1..6) | `gbar_options_truth.json` | cert |
| bars, labels, titles, legend against Stata (shared module-scoped pages) | pytest `test_graph_bar.py::TestDraw` | `graph_family_geometry_truth.json`, `gbar_spec_samples.json` | make test |
| drawn look under the default scheme and under the fallback | pytest `test_graph_bar.py::TestScheme` | `scheme_truth.json`, `gbar_spec_samples.json` | make test |
| every drawn option changes the graph as measured | pytest `test_graph_bar.py::TestOptions` | `graph_family_geometry_truth.json` | make test (batch if slow, A-27) |
| options at minimum spellings, notes, by() | cscript S06 GB-2 (Q5206-20..24) | `gbar_options_truth.json` | cert |
| bars against Stata; typed forms; results; overlays; size note | cscript `test_wp52_truth.cscript` S06 GB-3, GB-5 | -- | cert |
| notebook inline | pytest `test_notebook_graph_bar.py` | `graph_family_geometry_truth.json` | test-notebook |
| click and filter recount in a browser | pytest `test_graph_bar_chrome.py` | `graph_family_geometry_truth.json` | release |
| image pairs | `scripts/corpus/pairs.py --spec scripts/corpus/family_pairs.jsonl --out <scratch>/pairs` (by hand, one Stata slot) | `family_pairs.jsonl` | by hand |
| today's commands unchanged | `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` after every task that changes code | the output record's baseline | every task |

**Pair matrix (GB-6), 14 cases**, all on `sysuse auto` unless stated, Stata command and its dash twin:

| Id | Case | Command (after `graph bar` / `dash graph bar`) | Before the checkpoint |
|---|---|---|---|
| gbar-plain | one variable, no group | `price` | yes |
| gbar-over1 | one over() | `(mean) price, over(rep78)` | yes |
| gbar-over2 | two over() | `price, over(rep78) over(foreign)` | yes |
| gbar-over3 | three over() (nlsw88) | `wage, over(married) over(collgrad) over(race)` | no |
| gbar-yvars | several y variables | `(mean) price weight, over(foreign)` | yes |
| gbar-asyvars | asyvars | `price, over(rep78) over(foreign) asyvars` | no |
| gbar-stack | stack | `(sum) price weight, over(rep78) stack` | yes |
| gbar-pct | percentages | `(sum) price weight, over(rep78) stack percentages` | no |
| gbar-hbar | horizontal | `hbar (median) price, over(rep78) over(foreign)` | yes |
| gbar-by | by() | `price, over(rep78) by(foreign)` | no |
| gbar-blabel | bar labels | `price, over(rep78) blabel(bar, format(%9.0f))` | no |
| gbar-sort | sort and descending | `price, over(rep78, sort(1) descending)` | no |
| gbar-missing | missing | `price, over(rep78) missing` | no |
| gbar-percent | (percent) with no variable | `, over(rep78)` | no |

Acceptance criteria:
- **AC-52-06.1** Every Q5206 case passes under the console binary with no skip; each error row gives Stata's code and message exactly.
- **AC-52-06.2** For the six pre-checkpoint cases and then all 14, the pair's verdict is "match", or each difference has a D88/D89 closure, a fix commit, or a ruling numbered from D93, recorded in `gbar-summary.md`.
- **AC-52-06.3** Every row of the option table is accepted at its minimum and full spelling; every `drawn` 0 row prints its note and is in `<scratch>/52-06-unsupported.txt`.
- **AC-52-06.4** The drawn look equals the fixture under stcolor and s2color's values under a scheme without the keys; the other 25 scheme files are byte-identical to the base (`git diff`); `make arch-check-fast` names no entry that differs.
- **AC-52-06.5** `return list` holds Stata's names plus `filename`; the overlay refusal gives the measured words; the size note appears above the cap and the graph is drawn.
- **AC-52-06.6** withdrawn (A-25): its served half is in the list at the end of this file; its notebook and browser halves are AC-52-06.9.
- **AC-52-06.7** withdrawn (A-27).
- **AC-52-06.8** The maintainer approved the first pairs at the checkpoint (52-06-09) before GB-2 began.
- **AC-52-06.9** Notebook: one frame is shown with the fixture's bars.  Chrome: on the saved page a click highlights the bar's rows elsewhere and a filter move recounts the bars to the fixture's values, with no console error.
- **AC-52-06.10** The bar entries are in the output record's inputs and both model baselines, and `.archplan/BASELINE-CHANGES.md` has the row that says so.

## Tasks

**Commit boundary.**  GB-1: 52-06-01..02 (commit in 02).  GB-3: 52-06-03..05 (commit in 05).  GB-4: 52-06-06..07 (commit in 07).  First pairs: 52-06-08 (pair fixes only), checkpoint 52-06-09 (no commit).  GB-2: 52-06-10..12 (commit in 12).  GB-5: 52-06-13..14 (commit in 14).  GB-6: 52-06-15..17 (commit in 17; 17 is the section's last working task and adds the types to the output record).  52-06-18 hands back.  `$WT` = `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/wp52-s06`; `<scratch>` is the session's scratch folder.  The expected result of `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` is exit status 0 with no entry named as differing.

```xml
<task type="auto" id="52-06-01">
  <name>Write GB-1 failing cases</name>
  <files>test/test_graph_family.cscript</files>
  <action><![CDATA[In $WT run `git pull --ff-only . wp52`. Read .ultraplan/research/trial-run-52.md (T-2, T-4, the overlay words, the r() results) and _dash_graph.ado, dash_graph.mata, dash_render_graph.py and tables/first_words.tsv as 52-03 to 52-05 left them; write into <scratch>/52-06-names.txt: how a test reaches a key that is not yet active (D-52-06.n), the family option table's file and columns, whether _map_shapes, _SHAPE_ROWS and _shape_mapper exist, the engine's call for dash_agg_shapes, the soft cap's switch, and the helper module for family pages. Append block `* ==== S06 GB-1: graph bar grammar and errors ====` with cases Q5206-1..6 to test/test_graph_family.cscript (BRIEF's block form; `global dash_nobrowser 1`; user text only through capture noisily and log reads with the cert helpers). Run the block through a two-line driver: `scripts/stata_slot.sh <scratch> <scratch>/run_graph_family.do`; save the output to <scratch>/52-06-01-failure.txt. Do not commit.]]></action>
  <verify><![CDATA[grep -c "Q5206-[1-6] FAIL" <scratch>/run_graph_family.log
Expected: 5 or 6 (Q5206-5, twoway's bar, may already pass).
test -s <scratch>/52-06-names.txt && echo listed
Expected: listed]]></verify>
  <done>The grammar and error cases were red at the base with the failure text saved.</done>
</task>

<task type="auto" id="52-06-02">
  <name>Parse the bar grammar; commit GB-1</name>
  <files>dash_graph.mata, _dash_graph.ado</files>
  <action><![CDATA[Add Mata _dash_gbar_split(string scalar rest) and _dash_gbar_yvars(string scalar yvars) per D-52-06.a/b and TR-52-06.1 (rules in the order written there; messages exactly as the Evidence table). Add ado programs _dash_gbar_parse, _dash_gbar_over, _dash_gbar_spec (each `version 19`) and call them from _dash_graph's gbar/ghbar branch per TR-52-06.2, writing the plot of D-52-06.c with the structure options of D-52-06.i and handing locals on only through _dash_stg_put and _dash_stg_get; confirm callers of any edited ado program by text search (ado files are not indexed). Add the Mata names to dash_graph.mata's guard. Do not switch the keys on (D-52-06.n). CHANGELOG line under `### New in WP-52`: "dash graph bar, dash gr bar and dash hbar take Stata's (stat) yvars grammar, weights and errors (WP-52, GB-1)". Run `node .gitnexus/run.cjs detect-changes --scope all --repo .` and re-run it if it says partial or truncated. Commit `Parse graph bar's statistics, variables and weights with Stata's errors (WP-52 GB-1)` with the failure text and the Regression line; grep the message for claude|anthropic.]]></action>
  <verify><![CDATA[grep -c "Q5206-[1-6] ok" <scratch>/run_graph_family.log
Expected: 6
grep -c "FAIL\|skip" <scratch>/run_graph_family.log
Expected: 0
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: exit status 0, no entry named as differing.]]></verify>
  <done>Every form of graph bar's yvars grammar was parsed and every measured error gave Stata's code and message; GB-1 was committed.</done>
</task>

<task type="auto" id="52-06-03">
  <name>List fixture keys and write GB-3 tests</name>
  <files>test/test_graph_bar.py, test/test_wp52_truth.cscript, scripts/extract_graph_family_truth.do</files>
  <action><![CDATA[Print the keys of test/fixtures/graph_family_geometry_truth.json["bar"] and compare with the list under "Stata truth"; for each missing key (titles, legend, blabel text and place per position, stack_negative, hbar_order, by, filter_recount) add its probe to scripts/extract_graph_family_truth.do. Add the block gbar_specs to that script (Stata truth, "Spec samples"), writing test/fixtures/gbar_spec_samples.json. Re-extract through scripts/stata_slot.sh with `global dash_nobrowser 1` (git add -f both fixtures). Put family_page(case_id) in the helper module named in <scratch>/52-06-names.txt (create test/graph_family_helpers.py only if 52-05 created none). Create test/test_graph_bar.py with TestDraw (test_bars_equal_stata, test_labels_titles_and_legend), each looping over the fixture's rows on module-scoped pages. Append block `* ==== S06 GB-3: bars against Stata ====` (Q5206-10..12) above the marker in test/test_wp52_truth.cscript and rewrite 52-04's cases that say the three typed forms are refused or draw nothing. Run both; save to <scratch>/52-06-03-failure.txt. Do not commit.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_graph_bar.py -q -n0 -k TestDraw 2>&1 | tail -1
Expected: 2 failed (no mapper for gbar in _dash_family_dispatch).
grep -c "Q5206-1[0-2] FAIL" <scratch>/run_wp52.log
Expected: 3]]></verify>
  <done>The geometry fixture held every key the drawing needs, the spec samples were extracted, and the GB-3 tests were red with the failure text saved.</done>
</task>

<task type="auto" id="52-06-04">
  <name>Draw bars as rows of the skeleton</name>
  <files>dash_render_graph.py, test/function_test_map.py</files>
  <action><![CDATA[Run `node .gitnexus/run.cjs impact "_dash_family_dispatch" --direction upstream --repo .` (and the same for _map_shapes if it exists) and report the risk before editing. In dash_render_graph.py, per D-52-06.d and TR-52-06.4: if _map_shapes, _SHAPE_ROWS and _shape_mapper exist, add the rows "gbar": {"kind": "bar", "orient": "v"} and "ghbar": {"kind": "bar", "orient": "h"}; if they do not, write the three here in the form of GlyphMapper._map_fit, _FIT_ROWS and _fit_mapper (dash_render_glyphs.py), attached to GlyphMapper the way 52-03's part attaches names, with the docstring table of what each row does differently and the test that holds it. Add the compute function _shapes_gbar and the functions _dash_gbar_engine_spec(options, orient, scheme) and _dash_gbar_look(options, scheme, n_series), the value axis of step 3, and the lines map_gbar = _shape_mapper("gbar", _shapes_gbar, "...") and map_ghbar = _shape_mapper("ghbar", _shapes_gbar, "..."); add both keys to _dash_family_dispatch. No function takes a host; nothing is registered. Until GB-4 lands, the look reads the scheme through getattr with the s2color fallbacks (0, 67, 200, 20; default_color for the fill). Do not touch tables/plot_types.tsv or _dash_glyph_dispatch. Entries in test/function_test_map.py for every new function, naming the TestDraw test that exercises it.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_graph_bar.py test/test_function_test_map.py -q -n0 -k "test_bars_equal_stata or function_test_map" 2>&1 | tail -1
Expected: 0 failed, 0 skipped.
/opt/homebrew/bin/python3.14 -m pytest test/test_graph_bar.py -q -n0 -k test_bars_equal_stata 2>&1 | tail -1
Expected: 1 passed
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: exit status 0, no entry named as differing.]]></verify>
  <done>map_gbar and map_ghbar, two rows of the shape skeleton, drew the structural cases at Stata's measured places on Bokeh 3.8 and 3.9.</done>
</task>

<task type="auto" id="52-06-05">
  <name>Add labels, legend, titles; commit GB-3</name>
  <files>dash_render_graph.py, tables/first_words.tsv, CHANGELOG.md</files>
  <action><![CDATA[Add _dash_gbar_labels(fig, renderer, options, look) (D-52-06.f: one Text glyph tagged _DASH_MLABEL_TAG, blabel(bar) at its default place, text and place from the shape table's columns), _dash_gbar_legend(fig, renderer, axis, options) and the default titles (D-52-06.g) from the fixture's rows. If the shape table has no label columns, stop and put "Needs a ruling" 2 to the maintainer before writing any page JavaScript. Switch the keys on (D-52-06.n): set active to 1 on the rows for hbar and for graph/gr + bar in tables/first_words.tsv and run `/opt/homebrew/bin/python3.14 scripts/gen_tables.py`; never edit between generated markers. Run the truth block S06 GB-3 through its slot driver. CHANGELOG line "dash graph bar and dash hbar draw Stata's bars, gaps, stacks, bar labels, legend and titles in saved pages and notebooks (WP-52, GB-3)". detect-changes; commit `Draw graph bar and hbar with Stata's geometry, labels and legend (WP-52 GB-3)` with the failure text, the Regression line, `Fixture:` lines for the two fixtures and one line per 52-04 case rewritten.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_graph_bar.py test/test_function_test_map.py -q -n0 2>&1 | tail -1
Expected: 0 failed, 0 skipped.
grep -c "Q5206-1[0-2] ok" <scratch>/run_wp52.log
Expected: 3
/opt/homebrew/bin/python3.14 scripts/gen_tables.py --check; echo $?
Expected: 0
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: exit status 0, no entry named as differing.]]></verify>
  <done>Bars, bar labels, legend and default titles were drawn as measured, the typed forms reached them, and GB-3 was committed.</done>
</task>

<task type="auto" id="52-06-06">
  <name>Write the bar scheme test</name>
  <files>test/test_graph_bar.py</files>
  <action><![CDATA[Add TestScheme::test_drawn_look_equals_the_scheme to test/test_graph_bar.py (TDD stubs, GB-4): one spec sample drawn under stcolor and under a scheme file without the bar keys, the drawn fill, intensity, outline, gaps and label size read from the model and compared with scheme_truth.json's "bar" section of stcolor and of s2color. Find the existing tests that read the default scheme file: `grep -ln "dash-stcolor" test/*.py`, and list them with test_scheme.py, test_scheme_fidelity.py, test_scheme_fallback_provenance.py, test_scheme_consumption.py in <scratch>/52-06-06-scheme-tests.txt. Run the new test, save to <scratch>/52-06-06-failure.txt. Do not commit.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_graph_bar.py -q -n0 -k TestScheme 2>&1 | tail -1
Expected: 1 failed (KeyError 'bar' in the fixture, or the stcolor row differs).]]></verify>
  <done>The scheme test was red at the base with the failure text saved.</done>
</task>

<task type="auto" id="52-06-07">
  <name>Carry the default scheme's bar entries; commit GB-4</name>
  <files>scripts/extract_scheme_truth.py, dash_render_scheme.py, dash-stcolor.scheme</files>
  <action><![CDATA[Run `node .gitnexus/run.cjs impact "_init_properties" --direction upstream --repo .` and the same for _cycle_for and default_color; report the risk to the maintainer in the hand-back notes before editing (HIGH is expected). In scripts/extract_scheme_truth.py add FAMILY_BAR_KEYS and FAMILY_SCHEMES_WRITTEN = {"stcolor"} per TR-52-06.5 and D-52-06.h; run `/opt/homebrew/bin/python3.14 scripts/extract_scheme_truth.py --out test/fixtures/scheme_truth.json`. In SchemeParser._init_properties (dash_render_scheme.py) add the attributes of TR-52-06.5 with their fallbacks in _FALLBACK_PROPS, and the bar cycle for gbar/ghbar in _cycle_for. Make _dash_gbar_look read the attributes directly. Run the scheme tests listed in 52-06-06: a test that holds a graph and changed is rewritten to the new truth; one that only counts the file's lines or lists its directives is deleted, with a line in the commit body. CHANGELOG line "The default scheme supplies bar colours, outlines, intensity, gaps and label sizes (WP-52, GB-4)". detect-changes; commit `Read the default scheme's bar entries (WP-52 GB-4)` with `Fixture: test/fixtures/scheme_truth.json (scripts/extract_scheme_truth.py)`.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_graph_bar.py test/test_scheme.py test/test_scheme_fidelity.py test/test_scheme_fallback_provenance.py test/test_scheme_consumption.py test/test_scheme_resolution.py test/test_function_test_map.py -q -n0 2>&1 | tail -1
Expected: 0 failed, 0 skipped.
git diff --numstat HEAD~1 -- 'dash-*.scheme'
Expected: one line, dash-stcolor.scheme, with 0 in the deletions column.
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: exit status 0, no entry named as differing (no twoway graph changed).]]></verify>
  <done>The default scheme's bar entries were extracted, written to dash-stcolor.scheme alone and drawn; GB-4 was committed.</done>
</task>

<task type="auto" id="52-06-08">
  <name>Make the first six image pairs</name>
  <files>scripts/corpus/family_pairs.jsonl</files>
  <action><![CDATA[Create the six pre-checkpoint rows of the matrix (gbar-plain, gbar-over1, gbar-over2, gbar-yvars, gbar-stack, gbar-hbar) in scripts/corpus/family_pairs.jsonl in trial T-2's row form (the file is committed in GB-6) and run `/opt/homebrew/bin/python3.14 scripts/corpus/pairs.py --spec scripts/corpus/family_pairs.jsonl --out <scratch>/pairs-first` through one Stata slot. For each pair write the verdict and every measured difference (place as a share of the graph, size as a share of the object, pixels) to <scratch>/52-06-08-first-pairs.txt. Fix each difference outside D89 that needs only a fixture key and its use (D-52-06.e), in a commit `Fix <what> in graph bar's geometry (WP-52 GB-3)` with `Pair:` lines, and make that pair again. Leave costly differences for the checkpoint.]]></action>
  <verify><![CDATA[ls <scratch>/pairs-first | grep -c "gbar-"
Expected: 6 or more (at least one page or folder per case).
grep -c "^gbar-" <scratch>/52-06-08-first-pairs.txt
Expected: 6]]></verify>
  <done>The first six image pairs were made and each difference was measured and either fixed or listed.</done>
</task>

<task type="checkpoint" id="52-06-09">
  <name>Approve the first image pairs</name>
  <files>none</files>
  <action><![CDATA[Give the maintainer the six pair pages (complete absolute paths), the differences left with their measurements, and the list of options proposed as not drawn (D-52-06.j). Ask: approve the look and go on to the remaining options, or rule on each listed difference (rulings numbered from D93). Record the answer in <scratch>/52-06-09-ruling.txt. Do not start 52-06-10 before the answer.]]></action>
  <verify><![CDATA[test -s <scratch>/52-06-09-ruling.txt && echo recorded
Expected: recorded]]></verify>
  <done>The maintainer approved the first six pairs or ruled on each open difference.</done>
</task>

<task type="auto" id="52-06-10">
  <name>Write GB-2 failing cases and test</name>
  <files>test/test_graph_family.cscript, test/test_graph_bar.py, scripts/extract_graph_family_truth.do</files>
  <action><![CDATA[Append block `* ==== S06 GB-2: graph bar options ====` (Q5206-20..24) to test/test_graph_family.cscript: the cases loop over the rows of test/fixtures/gbar_options_truth.json read in Mata, never a hand-typed list. Add TestOptions::test_drawn_options to test/test_graph_bar.py, looping over the geometry fixture's option probes; add each missing probe (Stata's measured value for the option) to scripts/extract_graph_family_truth.do and re-extract through scripts/stata_slot.sh. Run both; save to <scratch>/52-06-10-failure.txt. Do not commit.]]></action>
  <verify><![CDATA[grep -c "Q5206-2[0-4] FAIL" <scratch>/run_graph_family.log
Expected: 5
/opt/anaconda3/bin/python3 -m pytest test/test_graph_bar.py -q -n0 -k TestOptions 2>&1 | tail -1
Expected: 1 failed.]]></verify>
  <done>The option cases were red at the base with the failure text saved.</done>
</task>

<task type="auto" id="52-06-11">
  <name>Fill the option table and parse options</name>
  <files>tables/family_options.tsv, dash_graph.mata, _dash_graph.ado</files>
  <action><![CDATA[In the family option table under tables/ (the file named in <scratch>/52-06-names.txt; tables/family_options.tsv is the name to create if none landed, with its block added to scripts/gen_tables.py) hold one row per option of test/fixtures/gbar_options_truth.json for the family gbar, and set the drawn column per D-52-06.j as amended by the checkpoint's ruling. Run `/opt/homebrew/bin/python3.14 scripts/gen_tables.py`; _dash_family_opts("gbar") in dash_graph.mata returns the rows. In _dash_graph.ado build the bar branch's option syntax from the table and add programs _dash_gbar_look, _dash_gbar_blabel, _dash_gbar_noted (each `version 19`); an option outside the table gives `option <name> not allowed`, r(198); each drawn-0 option prints its note once and is appended to <scratch>/52-06-unsupported.txt. Pass every drawn option into the plot's gb_look / gb_flags or the standard option keys.]]></action>
  <verify><![CDATA[grep -c "Q5206-2[0-3] ok" <scratch>/run_graph_family.log
Expected: 4
/opt/homebrew/bin/python3.14 scripts/gen_tables.py --check; echo $?
Expected: 0
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: exit status 0, no entry named as differing.]]></verify>
  <done>Every option Stata's graph bar takes was accepted at Stata's spellings, and each undrawn one printed its note.</done>
</task>

<task type="auto" id="52-06-12">
  <name>Draw the remaining options; commit GB-2</name>
  <files>dash_render_graph.py, _dash_graph.ado, CHANGELOG.md</files>
  <action><![CDATA[In _dash_gbar_look, _dash_gbar_labels, _dash_gbar_legend and the bar rows' finishing steps draw each option whose drawn flag is 1 (D-52-06.j): over(, label() axis()), bar(#, ...), bargap, outergap, intensity, lintensity, pcycle, blabel in full, yvaroptions, showyvars, nolabel, assecondcategory, groupyvars, yalternate, xalternate, yreverse, the y axis options on the value axis (drawn x axis for ghbar), yline, text, aspect; add _dash_gbar_ci(fig, renderer, options, look) for meanci (cilevel, ciline). Wire by() through the stage _dash_plot_by_panels as the skeleton calls it (TR-52-06.3). Entries in test/function_test_map.py. CHANGELOG line "dash graph bar and dash hbar accept every option Stata takes; undrawn options are named in a note (WP-52, GB-2)". detect-changes; commit `Accept and draw graph bar's options (WP-52 GB-2)` with the unsupported list in the body.]]></action>
  <verify><![CDATA[grep -c "Q5206-2[0-4] ok" <scratch>/run_graph_family.log
Expected: 5
/opt/anaconda3/bin/python3 -m pytest test/test_graph_bar.py test/test_function_test_map.py -q -n0 2>&1 | tail -1
Expected: 0 failed, 0 skipped.
/opt/homebrew/bin/python3.14 -m pytest test/test_graph_bar.py -q -n0 2>&1 | tail -1
Expected: 0 failed, 0 skipped.
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: exit status 0, no entry named as differing.]]></verify>
  <done>Every drawn option changed the graph as measured, by() drew its panels, and GB-2 was committed.</done>
</task>

<task type="auto" id="52-06-13">
  <name>Write GB-5 cases and measure the cap</name>
  <files>test/test_wp52_truth.cscript</files>
  <action><![CDATA[Append block `* ==== S06 GB-5: results, overlays, size ====` (Q5206-30..32) above the marker in test/test_wp52_truth.cscript, with the expected r() names and the overlay words from trial-run-52.md. Measure the cap per D-52-06.l: build pages of 1,000, 2,000, 5,000, 10,000 and 20,000 bars from generated data, open each in headless Chrome through test/range_probe.py's launcher (files from disk, no server), read the time to first complete render and one hover hit; write the table to <scratch>/52-06-cap.txt. No test is written for the timing. Run the block; save to <scratch>/52-06-13-failure.txt. Do not commit.]]></action>
  <verify><![CDATA[grep -c "Q5206-3[0-2] FAIL" <scratch>/run_wp52.log
Expected: at least 1 (Q5206-30/31 may already pass from 52-04; Q5206-32 fails only if the note's text or count is not yet as written).
wc -l < <scratch>/52-06-cap.txt
Expected: 5 or more lines, one per page size.]]></verify>
  <done>The size cap was measured in Chrome and the results, overlay and size cases were written and run.</done>
</task>

<task type="auto" id="52-06-14">
  <name>Set results, refusal and cap; commit GB-5</name>
  <files>_dash_graph.ado, dash.ado, dash_render_core.py</files>
  <action><![CDATA[In _dash_graph post the r() results of D-52-06.k then r(filename). Bind the measured overlay words for bar in the skeleton's refusal if 52-04 left them generic. Set the bar_shapes soft cap to the measured value in the two places 52-04 left at 5,000 (`grep -n "bar_shapes" dash.ado dash_render*.py`: the warn local in dash.ado, whose readers are confirmed by text search, and _DASH_WARN_LIMITS, expected in dash_render_core.py beside _DASH_LIMITS); run impact on _dash_limits first and report the risk. If the measured value is 5,000, change neither and say so in the commit body. CHANGELOG line "dash graph bar leaves Stata's results and r(filename), refuses overlays in Stata's words, and notes graphs over <cap> bars (WP-52, GB-5)". detect-changes; commit `Return graph bar's results, refuse overlays and note large bar counts (WP-52 GB-5)` with the cap table in the body.]]></action>
  <verify><![CDATA[grep -c "Q5206-3[0-2] ok" <scratch>/run_wp52.log
Expected: 3
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: exit status 0, no entry named as differing.]]></verify>
  <done>Results, the overlay refusal and the measured size note behaved as specified; GB-5 was committed.</done>
</task>

<task type="auto" id="52-06-15">
  <name>Run the full pair matrix</name>
  <files>scripts/corpus/family_pairs.jsonl, docs/bugs/pairs/gbar-summary.md</files>
  <action><![CDATA[Complete scripts/corpus/family_pairs.jsonl with the 14 rows of the matrix (ids exactly as the table). Run `/opt/homebrew/bin/python3.14 scripts/corpus/pairs.py --spec scripts/corpus/family_pairs.jsonl --out <scratch>/pairs-all` through one Stata slot. Copy each pair page to docs/bugs/pairs/gbar-<case>/. For each difference: measure it; close under D88 or D89 with the numbers; fix it (fixture key and engine or drawing rule, with `Pair:` in the commit body, subject ending `(WP-52 GB-6)`); or, if costly, stop and ask the maintainer for a ruling (D93 onward). Write docs/bugs/pairs/gbar-summary.md: case, verdict, closure. A pair matches only if the whole image does.]]></action>
  <verify><![CDATA[ls docs/bugs/pairs | grep -c "^gbar-"
Expected: 15 (14 case folders and gbar-summary.md).
grep -c "^| gbar-" docs/bugs/pairs/gbar-summary.md
Expected: 14]]></verify>
  <done>All 14 pairs were made and every difference was closed, fixed or put to the maintainer.</done>
</task>

<task type="auto" id="52-06-16">
  <name>Add the notebook and browser tests</name>
  <files>test/test_notebook_graph_bar.py, test/test_graph_bar_chrome.py</files>
  <action><![CDATA[Create test/test_notebook_graph_bar.py (notebook marker, run only on .venv-notebook, never on Homebrew's Python): test_inline, built with test/notebook_kernel.py's helpers as the WP-51 notebook tests are; no helper is copied from another test file. Create test/test_graph_bar_chrome.py (`pytestmark = pytest.mark.release`): TestPage::test_click_and_filter_recount on the saved page of `graph bar (mean) price, over(rep78)` beside `scatter price mpg` with a filter on foreign, built with family_page's helper module and opened from disk through RangeProbe (test/range_probe.py; no server): the click highlights the bar's member rows in the scatter and filters nothing; the filter move gives the fixture's filter_recount values with the groups and their order kept; RangeProbe.js_errors() is empty. Write no served test (A-25).]]></action>
  <verify><![CDATA[DASH_NOTEBOOK=1 DASH_STRICT=1 DASH_BASELINE=stata /Users/billy/Desktop/Programs/StataPrograms/d/dash/.venv-notebook/bin/python -m pytest test/test_notebook_graph_bar.py -q -n0 -m notebook 2>&1 | tail -1
Expected: 1 passed
/opt/homebrew/bin/python3.14 -m pytest test/test_graph_bar_chrome.py -q -n0 -m release 2>&1 | tail -1
Expected: 1 passed, 0 skipped.]]></verify>
  <done>graph bar with over() was tested inline in a notebook and, in headless Chrome, for click and filter recount.</done>
</task>

<task type="auto" id="52-06-17">
  <name>Add bar to the output record; commit GB-6</name>
  <files>scripts/arch/family_inputs.py, scripts/arch/inputs.py, .archplan/BASELINE-CHANGES.md</files>
  <action><![CDATA[Run impact on append_moves and fast_subset (scripts/arch/inputs.py) and report the risk. Create scripts/arch/family_inputs.py in the form of scripts/arch/extra_moves.py: cases() returns, from test/fixtures/gbar_spec_samples.json, one drawn entry for gbar (the one-over case), one for ghbar (the hbar case) and one move entry (the over() case under a dropdown filter move, in the move form test_mode_parity uses). In scripts/arch/inputs.py add the group "family" to GROUPS and an append function for drawn entries beside append_moves (same id, data and placeholder rules; "move": null, "js": false). Run the script; it prints the ids added. An entry's served and served_after parts: follow the ruling on "Needs a ruling" 1 (Notes); until it is given, stop here and ask. Take the new entries' records under both interpreters (`scripts/arch/record.py model --only <id>`, twice each, merged with `record.py stable`; read `git log -- scripts/arch/extra_moves.py` first for how the move entries of that script were added to the baselines, and follow it) into scripts/arch/baseline/model-bokeh3.9.json and model-bokeh3.8.json; every older entry's record must be unchanged. Add the next numbered row to .archplan/BASELINE-CHANGES.md: the date, the ids added, "Records that changed: none; <n> entries added", and the check that showed it. CHANGELOG line "graph bar and hbar are compared with Stata in 14 image pairs and tested in a notebook and in a browser (WP-52, GB-6)". detect-changes; commit `Compare graph bar with Stata in image pairs, test it in a notebook and a browser, and add it to the output record (WP-52 GB-6)` with one `Pair: docs/bugs/pairs/gbar-<case>` line per case that had a difference.]]></action>
  <verify><![CDATA[grep -c '"family/' scripts/arch/baseline/inputs.json
Expected: 2 or more (the drawn entries; the move entry is under "move/").
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: exit status 0, no entry named as differing, with the new entries that fast_subset keeps among those checked.
tail -30 .archplan/BASELINE-CHANGES.md | grep -c "family/"
Expected: 1 or more
/opt/anaconda3/bin/python3 -m pytest test/test_graph_bar.py test/test_function_test_map.py -q -n0 2>&1 | tail -1
Expected: 0 failed, 0 skipped.]]></verify>
  <done>The bar types joined the output record's inputs with the baseline change logged, and GB-6 was committed.</done>
</task>

<task type="checkpoint" id="52-06-18">
  <name>Hand back graph bar and hbar</name>
  <files>none</files>
  <action><![CDATA[Report to the maintainer: the commits; the 14 verdicts with their closures; the options not drawn (<scratch>/52-06-unsupported.txt) for 52-08's Unsupported list; the measured cap and its table; the r() names; the tests rewritten or deleted and why; the entries added to the output record; rulings made (D93 onward) to record in index.md and BUGS.md; every "to confirm" item settled and how, with the names 52-07 needs (the grammar programs, the option table's file, the skeleton's row form, the helper module). Ask the maintainer to look at the pair pages for gbar-over3, gbar-by and gbar-blabel. Say that the full record (`make arch-check`), the pictures and the whole suites run only on the maintainer's request (U-4). Name the next batch: 52.5 (section 52-07, graph dot).]]></action>
  <verify><![CDATA[git log --oneline wp52..wp52-s06 | grep -c "(WP-52 GB-[1-6])"
Expected: 6 or more (one per item, plus any pair fixes).]]></verify>
  <done>The maintainer received the hand-back report with verdicts, unsupported options, the cap and the next batch.</done>
</task>
```

## Section completion criteria

- At least six commits on `wp52-s06`, one per item (`(WP-52 GB-1)` .. `(WP-52 GB-6)`), bodies with failure text, Regression, Fixture and Pair lines and a line for each test rewritten or deleted; no tooling or vendor name in any message.
- AC-52-06.1 to .5 and .8 to .10 hold; the checkpoint's answer is recorded.
- Blocks S06 of `test/test_wp52_truth.cscript` and `test/test_graph_family.cscript` pass under the console binary with no skip.
- `docs/bugs/pairs/gbar-summary.md` lists 14 cases, each "match" or closed.
- Only `dash-stcolor.scheme` among the scheme files changed, by additions.
- `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` names no entry that differs after the last commit; `dash bar` is twoway's.
- `scripts/gen_tables.py --check` is silent; `tables/plot_types.tsv` is unchanged.
- `impact` was run and reported for every edited function of the renderer's parts and of `scripts/arch/`; `detect-changes` before each commit; ado callers confirmed by text search.
- No full suite was run; no page JavaScript was added without a ruling.

## Notes

- **Traps.**
  - `dash hbar` is the first word; `dash graph hbar` is not ruled in (M2 keeps `graph` for bar and dot alone; A-4).  It stays refused as 52-04 left it; do not add it.
  - Only single-line `python:` statements inside programs, every value assigned ([C] 3.9); names bound in `__main__` are popped by the namespace restore: bind none.
  - `regexm` follows the caller's version and `cscript` drops globals: set `global dash_nobrowser 1` after `cscript`.
  - A skip is not a pass.  Concurrent Stata runs need `STATATMP=<dir>/` with the trailing slash (`scripts/stata_slot.sh` does it).
  - The hbar's "y" options act on the horizontally drawn value axis; the category axis has no title in Stata.
  - Value labels: the over variable's label text is what is drawn and what the category order ignores (order is by value).
  - `percentages` with a group whose total is 0, and `(percent)` over an empty selection: follow the fixture; the rule is the page function's, so a division by zero must be guarded there once, not in Python beside it.
  - Regenerating scheme files rewrites provenance comments: check with `git diff` that no existing line's comment changed.
  - A part reads, while it loads, only what an earlier part defines; `dash_render_graph.py` is after `glyphs` and before `axes`, so a name of `axes`, `legend` or `filters` is used inside a function body only.
  - Tests must not capitalise command or type words (lower case only), and must not mention editions.
  - Bokeh 3.8 and 3.9 both: nothing 3.9-only.
- **Merge rules touched.** R1 (S06 blocks in both cscripts), R3 (only if page script is added, after a ruling), R6 as A-34 restates it, R7 (three fixtures and two scripts), R10 as A-33 proves it.  R2 and R9 are withdrawn (A-25, A-26).
- **Commit-body line forms.** `Regression: test/test_graph_bar.py::TestDraw::test_bars_equal_stata -- failed at <sha> with <text>`; `Fixture: test/fixtures/graph_family_geometry_truth.json (scripts/extract_graph_family_truth.do)`; `Rewritten: <node> -- the skeleton now draws`; `Deleted: <node> -- counted the scheme file's lines (U-2)`; `Pair: docs/bugs/pairs/gbar-over2`.
- **Allowed to differ in the output record (A-33).**  Nothing in `arch-check-fast` before 52-06-17; after it, only the added entries.  In the full check, on the maintainer's request at the batch end: the Stata units that type `dash graph bar`, `dash gr bar` or `dash hbar` now draw where 52-04 refused; any other difference is a regression.
- **Needs a ruling.**
  1. *Family entries and the record's served parts.*  The output record builds four parts for every entry: `saved`, `served`, `served_after`, `saved_after`.  A-33 puts the new types in the record's inputs; A-25 builds nothing for the served application, so the served document of a `gbar` entry holds no bars.  Should a family entry's record (a) hold the saved parts alone, with the record's code taught to leave the served parts out for the group `family`, or (b) hold whatever the served build gives today, to be re-taken when the served application returns?
  2. *Bar labels under a recount.*  If 52-05's shape table carries no label text and place columns, labels can follow a filter only by adding to the page script (`dash_agg_shapes` or a function beside it).  A-33 allows a page-script change in 52-05 alone.  May 52-06 add it (stated as an allowed difference, checked in Chrome, the page-function record re-taken and logged), or do the labels stay as first drawn under a filter until a later section?
- **To confirm at execution** (each is settled by reading what landed or by trial T-n, not by a new decision): the accepted statistic words and minimum spellings (T-4); the order in which several `over()` nest (T-4); Stata's limit on y variables and the behaviour of a repeated variable without `name=`; default titles and legend labels (name or label) and `blabel()`'s format and places; whether 52-05 landed `_map_shapes`, `_SHAPE_ROWS` and `_shape_mapper`, and how a later part attaches a method to `GlyphMapper`; the engine's call for `dash_agg_shapes`; how a test reaches a key that is not active; the family option table's file name and columns, and whether `scripts/gen_tables.py` already writes into `dash_graph.mata`; whether `_dash_legend_entries` takes quads; whether the shape table carries label columns; Stata's r() after `graph bar` and the overlay words (52-01); by() panels' category sets; the pair row form for a non-twoway command (T-2); the soft cap's local, dict and switch as 52-04 named them; the measured cap; how the extract script finds the graph JSON and data dash wrote; the helper module 52-05 created for family pages; the steps by which `scripts/arch/extra_moves.py`'s entries were added to both model baselines (no heading of `.archplan/BASELINE-CHANGES.md` names them); where the page-script digest values are held, if page script is added.

## Deferred until the served application returns

- `test/test_graph_bar_served.py`: `graph bar (mean) price, over(rep78)` beside a scatter in a served document: a filter move gives the fresh values; a bar selection selects its rows (was AC-52-06.6's served half and BR-52-06.9's).
- Served emission of the bar rows of `dash_render_graph.py` and their compute function (52-03's deferred emission carries the part whole).
- The served recompute of bars under a filter, and P4-3's rule that a served dashboard re-forms the groups fully, with no mark.
- Bar labels and the `meanci` spikes after a served move.
- The served and served-after parts of the family entries in the output record (Notes, "Needs a ruling" 1).
