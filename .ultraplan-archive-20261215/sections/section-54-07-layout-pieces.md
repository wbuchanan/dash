# Section 54-07: layout pieces

Batch 54.4.  Depends on 54-03.  Risk: red.  The forced aspect was moved to WP-56 (ruling).

## Overview

Two pieces later commands build on: (a) the panel grid with shared outer titles (graph combine's picture: gladder, qladder; later avplots, shewhart and others); (b) the label axis (a second axis carrying only labels and grid lines at given values: `qnorm, grid`).

## Technical requirements

- TR-54-07.1 **Spec.** `graph_options["panels"]`: list of `{"plots": [...], "subtitle": text, "graph_options": {per-panel overrides}}`; `graph_options["panel_grid"]`: `cols`, `l1title`, `b1title`, `note` (text or lines), `title`, `ycommon`, `xcommon`, `imargin`.  No user command writes it yet (54-11).
- TR-54-07.2 **Route.** `_dash_panel_grid_route` (renderer construction) rewrites the graph as a by() graph: `by` = `__dash_panel, individual ixtitle iytitle [xrescale] [yrescale] [cols()] iscale(f) title() l1title() b1title() note() legend(off) __dash_combine`; `plots` = all panels' plots.  From there by()'s own path: `_facet_map`, one source and figure per panel, `_dash_by_panel_label`, `_dash_by_chrome`, `_dash_by_side`, the saved filter script.  Differences: every panel is the whole qualified frame (`_dash_panel_groups`), draws its own plots (`_dash_panel_spec`), holds its own columns (`_dash_panel_columns`), shares no y axis cell; the outer titles take the scheme's edge-title size.
- TR-54-07.3 **Text scale.** `1 - (k-1)/k * 0.5`, k = ceil(sqrt(n)): 0.75 at three panels, 2/3 at nine (the two measured points).  Default columns ceil(sqrt(n)).
- TR-54-07.4 **Places.** No panel margin stands before the bottom title or the note: their cells take the grid's row gap back (`_dash_by_side`, `_dash_by_chrome`).  Measured against gl_plain and gl_zneg under Bokeh 3.8 and 3.9: every place within 2% (rows within 0.9% of the height, bottom title and note within 0.3%, across within 1.6%).
- TR-54-07.5 **Label axis.** dash draws it as typed (T-54.8): `yaxis(1 2)` / `xaxis(1 2)` with `ylabel(values, axis(2) grid)`, `ytick(values, axis(2) grid)` and an empty title.

## Tests

- `test/test_panel_grid.py`, `test/test_panel_grid_browser.py` (helpers `test/panel_grid_helpers.py`; the filter-move script is `cmd_forms_helpers.MOVE_FILTER`).
- `test/test_axis2_suboptions.py` TestTheLabelAxis; pair `docs/bugs/pairs/la-both.png` ("cannot be seen").

## Left open (for 54-11, where gladder gives image pairs)

- `imargin` is carried but changes nothing drawn (combine's margin is fixed at 1.76 units; Stata's measures 3.5 units times the scale).
- Whether Stata takes the text scale's k from the panel count or from `cols()` is not measured.
- Plot regions align down a column (Bokeh's grid); Stata places each panel's alone.
- The served application does not route a panel grid (suspended; its copy list names `_dash_panel_grid` so by() graphs there still build).
- A grid under link() builds; nothing more was checked.
- To measure in Stata: `by(g, individual)` with a single panel on a row lifts that panel's y axis into its own cell.

## Lessons

- A grid's row gap cannot differ by row; a cell takes it back with a negative top margin, and keeps its text's place with a relative offset.
