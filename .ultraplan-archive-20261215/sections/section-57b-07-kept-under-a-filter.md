# Section 57b-07: the graphs under a filter

> Batch 57b.6 · Risk: green · Depends on: 57b-02 to 57b-06 · Ruling: Q-57b.1 (13dec2026), D123

## Overview
Every WP-57b graph comes from a fitted model's results. Under a page filter each is kept as drawn and marked: the status line "This graph was drawn from a fitted model; it does not change when the page is filtered.", the caption "Marked layers were computed before the filter", and its layers faded. None is counted again.

## User story
- I add a filter to a page that holds a balance plot, an item curve or a Bayesian diagnostic; when I move it the graph stays, and the page tells me it was computed before the filter.

## Requirements
- Business: no WP-57b graph changes, disappears or errors under a filter; every layer of it carries the mark.
- Technical: the layers are `_dash_points_model` (kind "model"), none in `_DASH_CMD_DATA_KEYS`; every renderer of a kept layer, helpers included, is in the layer's entry of the frozen-layer registry.

## Test plan
- test_cmd_forms.py::TestStoredPoints::test_a_graph_stata_computed_is_kept_and_marked: the 15 WP-57b keys.
- test_saved_stale_cue.py::TestTheRegistry: a bar's outline and an area's closing edges are in their layer's entry.
- test_wp57b_truth.cscript S07 (Q57b07-1): nine commands, `dash build, filter()`, the page holds the fitted-model line.

## As built (14dec2026, branch wp57)
- Measured: 24 forms (tebalance density/box, teffects overlap, lateoverlap, latebalance density, estat trendplots/grangerplot/atetplot/aggregation/effectsplot, categraph histogram/iateplot/gateplot, irtgraph icc/tif se, bayesgraph trace/diagnostics/matrix/histogram byparm/_all, bmagraph pmp/varmap/coefdensity one and combine) built with `dash build, filter(v, type(range))`, the slider moved in headless Chrome: data unchanged, caption and status line shown, no script error on any.
- Fault 1: a bar's outline and an area's closing edges were not faded (separate renderers added after the layer's tag). `_collect_frozen_layers` gives them the layer's tag. Holds for every kept graph.
- Fault 2: `tebalance box` drew slivers (regression of 0d6ae649): a box plot under by() no longer takes Stata's 0-100 category scale.
- Not faded by design: the legend's key proxies and a by() graph's shared-legend swatches (the legend is marked by its labels).
- Checks: test_wp57b_truth whole (S07 11 s); pytest test_saved_stale_cue, test_cmd_forms, test_function_test_map, test_cert_truth, test_weighted_markers. Not run: full suites, release-tier browser tests, other truth scripts.
