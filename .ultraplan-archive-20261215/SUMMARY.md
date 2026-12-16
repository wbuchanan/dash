# UltraPlan Summary -- WP-52 to WP-60

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

The plan was updated on 03dec2026 after the architecture consolidation.  Main is at `a744871a` and pushed.  The next step is section 52-01 (batch 52.0).

## What we're building

dash will draw every kind of graph Stata can draw, not only twoway graphs, and several kinds Stata cannot draw.  Users put `dash` in front of the command they already have (`dash pie`, `dash box`, `dash qnorm`, `dash marginsplot`); only bar and dot keep Stata's `graph` word (`dash graph bar`), because `dash bar` and `dash dot` already mean twoway's.  The work is ten work packages, Stata's graphs first, then the Bokeh-only ones.  Every type is delivered in saved pages and notebooks; served dashboards follow when the served application returns (suspended 25nov2026).

## Key features

- `dash graph bar`, `dash hbar`, `dash graph dot` (WP-52); `dash box`, `hbox`, `pie`, `matrix` (WP-53).
- histogram, kdensity, lowess, lpoly take their command-only options, which give the Stata command's picture; the bare forms stay twoway's (WP-54).
- About 150 other official Stata graph commands, from `qnorm` to `marginsplot`, `sts graph`, `meta forestplot` and `grmap` (WP-54 to WP-58).
- Bokeh-only types: hexbin (also `sunflower`), heatmap, ridgeline, violin, ellipse, strip, stackarea, streamgraph, donut, radialbar, treemap, waterfall, candlestick, parallel (WP-59); network, map and interaction tools (WP-60).
- Everywhere: every Stata option accepted, Stata's errors and results reproduced, by(), hover with group, value and count, click to highlight, filters that re-count, notes when an input is large.

## Tech stack

Stata 19 ado and Mata; Python with Bokeh 3.8 and 3.9, numpy, pandas and `py_mini_racer` (the JavaScript engine the build needs, installed by `dash_setup`); new Python code in three renderer parts (`dash_render_graph.py` for families, `dash_render_cmd.py` for commands, `dash_render_extra.py` for Bokeh-only types), each an entry in `_DASH_RENDER_PARTS` and run in the renderer's one namespace, with a Stata and Mata file set beside each; first words and option tables as rows in `tables/`; optional networkx for some network layouts.

## Risk areas

- [red] Matching Stata's hidden layouts for bars, boxes and pies: found only by measuring.
- [red] Plumbing: a new renderer part and a new Stata file set touch what every existing graph loads; done first, in 52-03, and checked against the output record.
- [red] Reusing `_dash_plot`'s stages for new types: `_dash_graph` calls the existing `_dash_plot_*` stages, and 52-04 confirms each takes a one-plot family graph unchanged.
- [red] The shape rule is written once, as page JavaScript that the build also runs: a mistake shows in the first draw and in every filter recount alike (52-05).
- [yellow] Test time: the everyday run must stay under five minutes; there is room today (182 s on 03dec2026), and a slow test goes to the batch or release tier.
- [yellow] Size: ten work packages; a few commands are very large on their own.
- [yellow] Map services and uneven selection support across shapes.

## Plan structure

- 10 work packages.  WP-52 is planned in full: 7 sections to execute (52-01, 52-03 to 52-08) in 7 batches, all in sequence; section 52-02 is retired.  Task and commit counts are in each section file's header.
- WP-53 to WP-60 are outlines (8 files), expanded when each starts.
- 26 maintainer rulings (M1-M26), 7 review rulings (P4-1..7), 18 design decisions and 24 amendments of 24nov2026, then 4 rulings (U-1 to U-4) and 12 resolutions (A-25 to A-36) of 03dec2026, all in `sections/index.md`; its last part overrides the rest.

## How to execute this plan

1. Cut the working branch from main: `git checkout -b wp52 main`.  (The plan folder `.ultraplan/` is untracked and stays on disk.)
2. Say: "Read .ultraplan/sections/index.md and BRIEF.md, then execute section 52-01."  It ends at a checkpoint with the trial-run report.
3. Continue batch by batch in the order `sections/index.md` gives: 52.1 (52-03), 52.2 (52-04), 52.3 (52-05), 52.4 (52-06), 52.5 (52-07), 52.6 (52-08).
4. Whole-suite runs happen only when you ask for them.
5. When WP-52 closes, move main with `git fetch . wp52:main`, then run `/ultraplan update` to expand `section-53-00-outline.md` into WP-53's sections.

## How to update this plan

Run `/ultraplan update` and describe what changed; only the affected sections are regenerated.
