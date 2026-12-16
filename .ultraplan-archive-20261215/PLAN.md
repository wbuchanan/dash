# PLAN -- WP-52 to WP-60: Stata's other graph commands and Bokeh-only graph types

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

Written 24nov2026.  Requirements: `PRD.md`.  Binding detail: `sections/index.md` (rulings M1-M26, decisions PD-52.1..18, interfaces, batches, gates; its last part, "Update of 03dec2026", holds rulings U-1 to U-4 and resolutions A-25 to A-36 and overrides the rest) and `sections/BRIEF.md` (how sections are written and executed).

## Architecture overview

dash today has one path: `dash <twoway plot> ...` is parsed by `dash.ado` and `dash_parse.mata`, written as a graph JSON, and drawn by the renderer into a saved page or a notebook cell.  The renderer is `dash_render.py` (guards and loader) plus 19 parts `dash_render_<name>.py`, run in one namespace in the order of `_DASH_RENDER_PARTS`; it draws 44 twoway plot types (`tables/plot_types.tsv`).  The served application (`dash serve`, `dash build, server`) is suspended: both are refused, the served code is kept, and nothing in this plan builds, hooks or tests anything for it (U-1, A-25).  This plan adds three groups of graph types beside the twoway path without changing it.

```
dash <first word> ...
   |
   |-- kpi | image | build | clear | notebook                 (unchanged; serve and build, server stay refused, U-1)
   |-- a word with an active row in tables/first_words.tsv    (new, A-30; scripts/gen_tables.py writes _dash_first_words() from it)
   |      graph bar | graph dot | hbar | box | hbox | pie | matrix   -> _dash_graph  (families,  WP-52/53)
   |      qnorm | marginsplot | sts graph | meta forestplot | ...    -> _dash_cmd    (commands,  WP-54..58)
   |      hexbin | heatmap | treemap | network | map | ...           -> _dash_extra  (Bokeh-only, WP-59/60)
   |-- anything else: a twoway plot                           (unchanged; bar, dot, histogram, kdensity, lowess, lpoly stay twoway's,
   |                                                           the last four gaining the command-only options in WP-54)
   v
entry program: parse (own grammar + measured option table, rows in tables/) -> compute or ask Stata
               -> the existing _dash_plot_* stages (A-31) -> graph JSON with `plots` -> _dash_register_graph
   v
renderer: dash_render.py (loader) + the parts of _DASH_RENDER_PARTS, one namespace
          new parts, after glyphs and before axes (A-28): dash_render_graph.py | dash_render_cmd.py | dash_render_extra.py
          family types are rows of GlyphMapper._map_shapes / _SHAPE_ROWS, found through _dash_family_dispatch (A-29)
   v
saved page (first draw and filter recount are the same page JavaScript,          notebook cell
            which the build runs through the engine, A-32)
```

Design points (each is a PD or an A in the index; where the two differ, the A of 03dec2026 wins):

- **New types are plot-shaped** (PD-52.5), so build, layout(), tabs(), link(), filter() and notebooks need no new registration.
- **A new group's Python code is a renderer part** (A-28): `dash_render_graph.py` (WP-52), `dash_render_cmd.py` (WP-54) and `dash_render_extra.py` (WP-59) are entries in `_DASH_RENDER_PARTS`.  A part uses every earlier name directly.  There is no sibling loader, no registry and no `host` object; everything that already handles `dash_render_*.py` (the reload key in `dash.ado`, the loader, `dash.pkg`, `dash_setup`'s file check, lint, the release gate) covers a new part.  The Stata and Mata file set of PD-52.2 (`_dash_graph.ado`, `dash_graph.mata` and their later counterparts) stands.
- **First words and option tables are rows** (A-30): `tables/first_words.tsv` and the family option tables are written into the code by `scripts/gen_tables.py`; nothing is edited between generated markers.  The twoway tables keep their 44 rows (A-29).
- **The entry program calls the existing stages** (A-31): `_dash_graph` parses its own grammar, then calls the `_dash_plot_*` stages that `_dash_plot` calls, handing locals over with `_dash_stg_put` and `_dash_stg_get`.  The graph-option list is `_dash_gk_list`.
- **One row per drawn shape, computed by one rule** (PD-52.9 as replaced by A-32): the shape rule `dash_agg_shapes` is a function of the page script.  The build calls it through the engine (`_dash_js`), so the first draw and a filter's recount are the same code; statistics come from the page's `dash_kpi_of` and `dash_kpi_moments`; the recount attaches to the page's one filter callback, `_dash_filter_callback`.  The long table carries coordinates, labels, statistic, count and member row ids; hover, the table, click selection and filter recounts all read it.
- **Family types are rows of one skeleton** (A-29): `gbar`, `ghbar`, `gdot` (and WP-53's `gbox`, `ghbox`, `gpie`) are rows of `GlyphMapper._map_shapes` with the row table `_SHAPE_ROWS`, written the way `_map_fit` and `_FIT_ROWS` are in `dash_render_glyphs.py`.
- **Category axes are numeric axes with labelled ticks** (PD-52.8) unless the first trial run shows otherwise.
- **Who computes** (M8): dash for graphs drawn from data; Stata for graphs drawn from a model, stored as points with the existing "not updated" cue.
- **Parity is measured** (M6): option tables, geometry and scheme entries come from Stata batch runs into committed fixtures; drawn differences are judged on image pairs.
- **Existing behaviour is frozen, and the output record proves it** (R10 as replaced by A-33): every section's verify runs `make arch-check-fast PYTHON=the development interpreter`; the full check and the pictures run at a batch end on the maintainer's request.  The differences allowed in advance are listed in A-33; any other is a regression.
- **Tests build graphs and hold them to Stata's measured answers** (U-2, A-26): saved-page tests for every type, image pairs for every drawn difference, certification cases, and for a named subset a notebook test and a headless-Chrome test.  No test of wording, file lists, source text or the suite's own scripts.  A changed behaviour rewrites its test.
- **Test time** (M16, U-4, A-27): there is no speed section and no allowance per package.  The everyday run stays under five minutes; its time is recorded at each package's start and close when the maintainer asks for the run, and a slow test goes to the batch or release tier.
- **Guards the consolidation added** (A-34): the stage hand-over, the tables, helper modules (`test/<x>_helpers.py`, `test/common_helpers.py`), `_DASH_RENDER_PARTS`, and engine pairs (`test/js_twins.py`).

## Tech stack

- Stata 19 ado and Mata (`version 19`), run only through the console binary in a slot.
- Python under Stata (Bokeh 3.8, pytest 8.4) and under the package manager 3.14 (Bokeh 3.9, pytest 9).  Both Bokeh versions are supported, and the output record is checked under both.
- Required Python packages: bokeh, numpy, pandas and `py_mini_racer` (pip name `mini-racer`), all installed by `dash_setup`.  `py_mini_racer` is the embedded JavaScript engine: the build needs it to run the page's own rules while dash builds a page.  New code may use the standard library and these four (A-28).  Optional: networkx (WP-60), through `dash_setup`.
- Bokeh models new to dash: `TapTool` (WP-52); wedges (WP-53); hex tiles, rect cells, patches, quads (WP-59); `GraphRenderer`, tile sources, `RangeTool`, `CrosshairTool`, `PolySelectTool`, `ScaleBar` (WP-60).  A type may require 3.9 (M17); the floor is a column of the first-word table (A-30).
- Tests: pytest tiers, certification scripts per WP, image pairs, headless Chrome from files on disk, and the output record (`scripts/arch/record.py`, the `arch-check` targets of the Makefile).

## Sections

WP-52:

| Section | Name | Risk | Batch |
|---|---|---|---|
| 52-01 | Trial runs and work-package start | red | 52.0 |
| 52-02 | Test speed and the per-WP allowance | -- | none: retired (A-27); the file is kept as a short record |
| 52-03 | The new renderer part and the Stata file set | red | 52.1 |
| 52-04 | Entry words and the `_dash_graph` skeleton | red | 52.2 |
| 52-05 | The shape engine: aggregation, category axis, hover, table, click, filters | red | 52.3 |
| 52-06 | `graph bar` and `hbar` | red | 52.4 |
| 52-07 | `graph dot` | yellow | 52.5 |
| 52-08 | Notebook rewriter, help, gallery, guide, version, close | yellow | 52.6 |

WP-53 to WP-60, as outlines (`sections/section-NN-00-outline.md`), each listing its own planned sections:

| WP | Name | Risk |
|---|---|---|
| 53 | `box`, `hbox`, `pie`, `matrix`; family scheme entries in all shipped schemes | red |
| 54 | Command forms of histogram, kdensity, lowess, lpoly; distribution commands; the command framework | red |
| 55 | Graphs from a fitted model | red |
| 56 | Time series, survival, epidemiology | red |
| 57a, 57b | The remaining twoway-drawn commands, in two halves (P4-2) | yellow |
| 58 | `meta forestplot`, `grmap` | red |
| 59 | Bokeh-only graph types | yellow |
| 60 | `network`, `map`, interaction tools, optional packages | red |

## Dependency graph

```
52-01 -> 52-03 -> 52-04 -> 52-05 -> 52-06 -> 52-07 -> 52-08 -> WE(52)
(52-02 is retired; nothing depends on it)

WP-52 -> WP-53 -> WP-54 -> WP-55 -> WP-56 -> WP-57a -> WP-57b -> WP-58 -> WP-59 -> WP-60

Cross-package reuse:
  WP-53 box, matrix      -> WP-57 (tebalance box; loadingplot, scoreplot)
  WP-54 command framework -> WP-55, 56, 57, 58
  WP-55 serset route (P4-5) -> WP-56, 57, 58
  WP-58 map polygons     -> WP-60 map
  (bmagraph varmap needs no WP-59 code: A-21)
```

## Batch execution order

WP-52: 52.0 (52-01, checkpoint) -> 52.1 (52-03 alone) -> 52.2 (52-04) -> 52.3 (52-05) -> 52.4 (52-06, checkpoint on first image pairs) -> 52.5 (52-07) -> 52.6 (52-08, WE).  No two sections run in parallel.  Details and the per-batch steps are in `sections/index.md` (with A-35's corrections to the commands).

After each WP closes: move local main to the branch with `git fetch . wpNN:main` (the plan folder `.ultraplan/` is untracked, so main is not checked out and merged), then `/ultraplan update` expands the next outline into full sections on a new branch `wp(NN+1)`.

## Counts

- Work packages: 10 (WP-52 to WP-60, with WP-57 in two halves).
- Sections of WP-52: 7 to execute (52-01, 52-03 to 52-08) in 7 batches (52.0 to 52.6), all in sequence; 52-02 is retired.
- Outlines (WP-53 to WP-60): 8 files.
- The task, checkpoint and commit counts of a section are in the header line of its file, and an outline's planned-section count is in the header line of the outline; they are not repeated here.

## Review Notes

### Review Date: 24nov2026

### Self-review results

- Total issues found: 41 (36 from the six section writers' hand-backs, 5 from the checklist)
- Auto-fixed: 34 (architect resolutions A-1 to A-24 in `sections/index.md`, which override the section files; a pointer line under every section title)
- User decisions: 7 (P4-1 to P4-7)

### Category results

| # | Category | Result | Notes |
|---|---|---|---|
| 1 | Completeness | warn -> fixed | Page-speed measurement and the Bokeh 3.9 mechanism had no task (A-23, A-24).  Two-word commands and graph-as-option commands had no entry rule (A-1). |
| 2 | Consistency | warn -> fixed | Time shares summed to 13 s against 12 (A-13); allowances summed past the room (P4-1); the click path named the wrong function (A-10); `host` contents and mapper signature differed between sections (A-5); soft-cap storage (A-12). |
| 3 | Feasibility | warn | Reuse of `_dash_plot`'s graph-wide handling is unproven: an audit and a maintainer checkpoint in 52-04 (A-8).  Category axis route, sibling loading on an installed layout and the click path are trial runs in 52-01.  The serset route for model graphs (P4-5) is measured at WP-55's W0. |
| 4 | Security | pass | No new credentials or services.  Tiles are opt-in, credit shown, never contacted by tests (A-20).  User text stays read by value in Mata.  Files named by the user (network, map inputs) go through Stata's own `use`/frames. |
| 5 | Scalability | pass with caps | Warn-but-draw caps measured per type (A-12); scatterplot matrix cost known (144 panels 5-6 s to build). |
| 6 | Edge cases | warn -> ruled | Groups under a filter (P4-3), reverse highlight (P4-4), addplot() (P4-6), no observations per family (measured codes), leading parenthesis against overlay refusal (A-15), caller's r()/e() held (A-14). |
| 7 | User experience | pass | Hover, table, click and marks are specified; help carries the name table and a differences list for the other graph commands; other schemes' fallback until WP-53 is stated (A-17). |
| 8 | Cost and complexity | warn | About 150 commands and 16 types.  WP-57 split (P4-2).  Later packages are outlines by design; `meta forestplot`, `grmap`, `sts graph`, `marginsplot`, `bayesgraph` may each need a costly-parity ruling. |

### Refinement questions asked (24nov2026)

1. Test-time room against allowances -> cut 45 s up front; 9 s for WP-52, 4 s for each later package (P4-1).
2. Split WP-57 -> yes (P4-2).
3. Groups under a saved-page filter -> keep, mark when it matters (P4-3).
4. Highlight from elsewhere -> when any member row is selected (P4-4).
5. Source of model-based numbers -> "Read the numbers from the serset from the graph" (P4-5).
6. addplot() -> accept and draw (P4-6).
7. Bare histogram/kdensity/lowess/lpoly in a notebook cell -> the command's picture (P4-7).

### Sections modified

All 16 section files gained the pointer line; none was rewritten.  `sections/index.md` gained "Phase 4 review" and "Phase 5 validation"; `PRD.md` and the index overview now say ten work packages.

### Not verified

- No section was executed; every "to confirm at execution" item listed in the section Notes is open.
- The research agents drew nothing in a browser; looks, tool feel and the caps are unmeasured until 52-01.
- The code anchors come from text search at `965e20a2`, not from the code-graph index; `impact` runs before each edit.

### Update of 03dec2026

The plan was brought up to date after the architecture consolidation (ARCH-0 to ARCH-8, merged to main; main at `a744871a`, pushed).  The rulings (U-1 to U-4), the resolutions (A-25 to A-36), the corrected interfaces and the manifest are in the last part of `sections/index.md`, "Update of 03dec2026: after the architecture consolidation", which is binding.  The notes above stay as the record of 24nov2026; where they differ from this list, the list wins.

What changed:

- **Scope** (U-1, A-25): saved pages and notebooks.  Nothing for the served application; each thing it would need is one line under "Deferred until the served application returns" in the section or outline that would have built it.
- **Tests** (U-2, A-26): graphs held to Stata's measured answers only.  Tests of wording, file lists, source text, counts of cases and the suite's scripts are gone from the plan; R9 ("flip, never delete") is withdrawn, and a changed behaviour rewrites its test.
- **52-02 retired** (A-27): no speed cut, no allowance, no trial T-7.  Batch 52.1 is 52-03 alone.
- **Files** (A-28, A-29): a new group's Python code is a part in `_DASH_RENDER_PARTS`; no sibling loader, registry or `host`.  Family mappers are rows of `GlyphMapper._map_shapes`.  52-03 is renamed "The new renderer part and the Stata file set".
- **Entry** (A-30, A-31): first words and family option tables are rows in `tables/`; `_dash_graph` calls the existing `_dash_plot_*` stages; the audit and the two-route checkpoint of A-8 are gone.
- **Shape engine** (A-32): `dash_agg_shapes` is written once, as page JavaScript that the build runs through the engine; no Python twin.
- **Proof for existing commands** (A-33): the output record (`make arch-check-fast` in every section's verify), not a replay test.
- **Guards and commands** (A-34, A-35): the consolidation's guards are obeyed; main is moved with `git fetch . wpNN:main`.
- **Speed per command** (A-36): any per-command budget starts from `dash scatter` at 0.120 s in a Stata session.
- **Anchors**: every anchor names a program or function and its file, never a line.
- **In the record above**, category rows 2 and 3 and refinement question 1 speak of `host`, sibling loading, the allowance and the `_dash_plot` audit: they describe the plan as it was on 24nov2026.  The task and commit counts quoted there are those of 24nov2026.
