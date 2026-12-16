# WP-60 outline: `network`, `map`, interaction tools, optional packages

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

> Read `index.md`, "Phase 4 review (24nov2026)", first: it amends this file where they differ.

> Version at close: 0.10.0 · Depends on: WP-59 closed · Risk: red · Planned sections: 9 · Subset tested in a notebook: `network`, `map` without tiles (in headless Chrome on the saved page: `network` click on a node highlights its links and its row elsewhere, `map` without tiles click on an area, the play button, the overview strip)

## Overview

After WP-59 dash draws every Stata command in the plan and fourteen Bokeh-only types.  What is still missing (PRD section 4, row 60): network diagrams, maps with an optional street-map background, tools for exploring a graph (an overview strip for zooming, a crosshair, click actions beyond highlighting, polygon select, a scale bar, a play button on a slider), and a way for `dash_setup` to install a Python package that only some features need.

After this WP:

- `dash network` draws a node-and-link diagram from any of the four input forms of PRD section 4 (M23), with node and link attributes for size, colour and label.
- `dash map` draws shaded areas and points from Stata's shape datasets; `tiles()` adds a background from a named free service, with its credit line always drawn (M22).
- The interaction tools are typed as dash-only options (M19) on a graph or on `dash build`, as proposed below (`dash serve` is refused while the served application is suspended, U-1).
- `dash_setup` can install an optional package; a feature that needs one stops with a message saying how (M21).

This is the last WP: its WE also closes the plan.

Code goes in the extras file set created by WP-59 (PD-52.2 as A-28 amends it): `_dash_extra.ado`, `dash_extra.mata` and the renderer part `dash_render_extra.py`, the row `extra` of `_DASH_RENDER_PARTS`; keys `network` and `map` (PD-52.1).  The interaction tools are options on existing graphs and on the page, so they necessarily add hooks in `dash.ado`, `dash_parse.mata` and the renderer part that owns the thing hooked (A-16): the figure's tools are `_DASH_FIGURE_TOOLS` in `dash_render_renderer.py`, the filter widgets and the filter callback are in `dash_render_filters.py`, the page layout in `dash_render_layout.py`; the part for any other hook is named from the list `_DASH_RENDER_PARTS` in `dash_render.py` (or `scripts/render_parts.py --tests <part>`).  M13's "as little as possible" is met by keeping each tool's builder in `dash_render_extra.py` and adding only the hook to the owning part, which calls the builder by name: one namespace, no `host`.

Nothing in [B] was drawn in a browser ([B] 15): tool feel, tile behaviour and every size ceiling are unverified and are W0 measurements.  The syntax below is a proposal for approval at W0 (Q-60.1).

## Commands and types

| Typed | Key | Who computes | How it is drawn ([B]) | Results left (proposed) | Hardest part |
|---|---|---|---|---|---|
| `dash network from to [if] [in], [nodes(frame, id(var))] ...` (form 1) | `network` | dash (layout and attributes) | `GraphRenderer`: node `scatter`, link `multi_line`, `StaticLayoutProvider`; labels as `text`; arrowheads as a second `scatter`; a second link renderer for link hover ([B] 7) | r(N_nodes), r(N_edges), r(layout) | one hit policy per renderer; ids of one type |
| `dash network, edges(frame, from(var) to(var)) nodes(frame, id(var))` (form 2) | `network` | dash | same | same | reading two frames into one page's data |
| `dash network from to using links.dta, nodes(people.dta, id(var))` (form 3) | `network` | dash | same | same | datasets on disk read without disturbing the data in memory |
| `dash network v1-vN, adjacency` (form 4) | `network` | dash | same; node attributes from other variables in the same rows | same | square table rules, weights, direction |
| `dash map [attribute] [if] [in] [using shp.dta] [, id(var) points(latvar lonvar, ...) tiles(name) ...]` | `map` | dash | areas: WP-58's shape reader and `multi_polygons`; points: `scatter`; Web Mercator; tiles by `add_tile` ([B] 8) | r(N_areas), r(N_points), r(tiles) | projection rule; services; page weight |
| graph option `overview[(...)]` | -- | -- | a second small figure with a `RangeTool` on the main figure's range ([B] 10) | -- | needs explicit ranges; layout height |
| graph option `crosshair[(...)]`; page option to link crosshairs | -- | -- | `CrosshairTool`, shared `Span`s when linked ([B] 10) | -- | shared objects must sit in one layout root ([B] 0 item 10) |
| graph option `click(...)` | -- | -- | `TapTool`; selection callback; `OpenURL` ([B] 10) | -- | filter-on-click in a saved page |
| graph option `polyselect` | -- | -- | `PolySelectTool` | -- | works on markers, `patches`, `multi_polygons` only ([B] 0) |
| graph option `scalebar[(...)]` | -- | -- | `ScaleBar` annotation ([B] 8) | -- | wrong away from the equator on Web Mercator |
| `play[(...)]` inside a slider filter of `dash build` | -- | -- | `Toggle` + page script timer on the slider ([B] 10) | -- | must set the value the filter listens to |
| `dash_setup, optional(names)` (name to settle) | -- | -- | -- | -- | no optional-package state exists today ([C] 3.10) |

### network: proposed options

| Group | Proposed |
|---|---|
| Link attributes | `ewidth(var)`, `ecolor(var)`, `elabel(var)` (PRD section 4); `directed` (arrowheads); `curved[(#)]`; `eweight(var)` used by the force layout |
| Node attributes | `nodes(source, id(var))`, `nsize(var)`, `ncolor(var)`, `nlabel(var)`; nodes that appear only in links are drawn with no attributes; nodes with no link are drawn when listed in `nodes()` |
| Layout | `layout(circular\|force\|grid\|random)` computed with numpy (default `force`); `layout(kamadakawai\|spectral\|shell\|...)` through networkx (optional package); `layout(xy(xvar yvar))` positions from node variables; `seed(#)`; `iterations(#)` (50) |
| Interaction | `select(nodes\|links)` which is clicked; hover shows node fields over nodes and link fields over links |
| Standard | titles, `scheme()`, `name()`, `saving()`, `legend()`, `by()`, `table`; no axis options (no axes are drawn) |

- **Layouts:** circular and force-directed (Fruchterman-Reingold) run in numpy on both interpreters; the dense form is fine to about 2,000 nodes ([B] 7).  Other layouts need networkx, present under Stata's Python here and absent under the the package manager test Python ([B] table at top).
- **Renderer limits ([B] 7):** one hit policy per `GraphRenderer`, so node hover and link hover need two renderers; no labels and no arrowheads (added as `text` and `scatter`); `figure.graph` refuses a plain dict layout; node ids, link ends and layout keys must be one type (strings proposed, which also carries value labels); self-loops are invisible unless a loop path is supplied; node size is in screen pixels.
- **Selection (M10):** a click on a node selects it and its links (`NodesAndLinkedEdges`) and highlights the node's row in linked graphs; `select(links)` uses `EdgesAndLinkedNodes`.  Links take tap and hover only; nodes take box and lasso too ([B] 0).  Selection and hover glyphs are set on both sub-renderers or nothing shows.
- **Missing values, return codes (M18):** a link with a missing end is left out; proposed refusals: an id in `nodes()` that repeats, r(459); an `adjacency` table that is not square, r(198); a frame or file not found, r(111) or r(601) as Stata gives for the same fault; no links, r(2000).
- **Soft caps (M12):** `network_nodes` and `network_edges`, measured (estimates: 5,000 nodes for layout, 5,000-10,000 straight links, a quarter of that curved; [B] 12).  Above the dense layout's range dash warns and draws, or falls back to `circular` with a note (Q-60.4).

### map: proposed options

| Group | Proposed |
|---|---|
| Areas | attribute variable and `id()` as grmap; shape data from `using` or the `spset` link; the choropleth options of WP-58 (`clmethod()`, `clnumber()`, `clbreaks()`, `fcolor()`, outline options) under the same names; `continuous` for a colour bar instead of classes |
| Points | `points(latvar lonvar [, msize() mcolor() msymbol() size(var) color(var) label(var)])`; `dash map, points(...)` alone draws points only |
| Background | `tiles(name)`; `tilealpha(#)`; no default service (DISCOVERY category 8) |
| Other | `scalebar[(...)]`; `planar` (Q-60.3); standard options; `by()`; `table` |

- **Coordinates:** longitude and latitude in degrees, converted to Web Mercator metres with latitude clipped at 85.0511 ([B] 8); mercator axes label ticks in degrees.  No other projection (PRD section 7).  What happens to a shape dataset whose coordinates are not degrees is Q-60.3.
- **Relation to WP-58:** `dash map` calls WP-58's shape reader and polygon drawing (holes by signed area, `multi_polygons`) and its class-break code.  `dash grmap` stays Stata's command with Stata's options and planar drawing; `dash map` is dash's own type with tiles, points and hover-first defaults.  Neither is an option of the other (M18).
- **Tiles (M22):** `tiles()` takes a name from a short list held in dash with each service's address and credit text, rather than looked up in whatever provider table the installed `xyzservices` has ([B] 8).  Proposed list, all reported as needing no account in both installed versions ([B] 8): `positron`, `positron nolabels`, `darkmatter`, `voyager` (CartoDB); `osm`; `esri imagery`, `esri street`, `esri topo`, `esri gray`; `opentopomap`; `usgs topo`, `usgs imagery`.  Stadia's are left off (account needed for hosted pages).  The credit line is always drawn and cannot be turned off; [B] says BokehJS draws it from the tile source's attribution (not verified in a browser).
- **Offline:** the page opens; shapes, points and the credit line draw; tiles are absent ([B] 8, not tested).  The help says the reader's browser contacts the service and needs internet.
- **The file-on-disk concern:** OpenStreetMap's own servers may refuse a page opened from a file on disk, which sends no Referer ([B] 8, unverified).  W0 tests it; `osm` is then kept, kept with a note, or dropped (Q-60.2).
- **Scale bar:** on Web Mercator a bar read off the x range overstates distance by 1/cos(latitude) ([B] 8).  Proposed: the bar's range is a hidden range in true metres at the map's middle latitude, kept in step by a page script; if W0 finds that unreliable, `scalebar` is refused together with `tiles()` and documented.
- **Soft caps:** WP-58's `map_vertices`; `map_points` as scatter's existing limits.

### Interaction tools: where each is typed, and what a saved page does

| Tool | Typed (proposed) | Saved page |
|---|---|---|
| Overview strip | graph option `overview[(x\|y, height(#))]` on any graph with a numeric or date axis | works in the browser alone; the tool moves the main graph's range ([B] 10) |
| Crosshair | graph option `crosshair[(x\|y\|both)]`; `dash build` option `crosshair(linked)` shares one pair of lines across the page's graphs | works; linked lines need all graphs in one layout root |
| Click action | graph option `click(highlight\|filter\|open(urlvar)\|none)`; `highlight` is the default (M10) | `highlight` through the existing brush path; `open()` opens the row's address in a new tab; `filter` applies the page's filter mask to the clicked shape's rows |
| Polygon select | graph option `polyselect` | works where the glyph supports it; a note names a type that does not |
| Scale bar | graph option `scalebar[(units(name) position())]` on `map`, and on any graph whose x axis is a length | drawn |
| Play button | `play[(interval(#) loop)]` inside the slider's entry in `filter()` on `dash build` | a button and a page script that steps the slider; every frame's data is already in the page |

`click(open())` writes addresses from the data into the page; the address is used only when the reader clicks.  `click(filter)` changes M10's "filters nothing" only when the user asks for it (M19).

No tool exists only for a served dashboard, so none is deferred whole; each tool's served half is in the list "Deferred until the served application returns" (A-25).  A notebook shows a tool as a saved page does.

### Optional packages (`dash_setup`)

`dash_setup` has no optional-package state today: scipy and statsmodels were once optional and the code and tests for that were removed ([C] 3.10).  Proposed: a table of optional packages (first row: networkx, with its pinned version in `dash_requirements.txt`'s style), `dash_setup, optional(networkx)` to install, a line per optional package in `dash_setup`'s report, and a refusal in dash when a feature needs a missing one: `dash: layout(spectral) needs the Python package networkx; type dash_setup, optional(networkx)`, return code to rule.  Whether a package is present is asked inside dash's own Python session, never by running a shell command (standing rule, [C] 3.9).  The build already needs `py_mini_racer` (the engine that runs the page's JavaScript at build time); `dash_setup` installs it with the required packages, so it is not a row of the optional table.

## User stories

- **US-60.1** As a dashboard builder, I want to draw a network from link rows in memory and a frame of node details, so that I can show relationships without leaving Stata.
- **US-60.2** As a dashboard builder, I want the three other input forms (two frames, dataset files, an adjacency table), so that I can use my data as it is stored.
- **US-60.3** As a reader of a dashboard, I want to drag, zoom, hover and click a node to see its links and its rows in other graphs, so that I can explore the network.
- **US-60.4** As a dashboard builder, I want points and shaded areas on a map from my Stata shape datasets, with a street-map background when I ask for one by name, so that locations are recognisable.
- **US-60.5** As a reader of a dashboard, I want the map service's credit shown and the page to open without internet, so that a shared page is lawful and usable.
- **US-60.6** As a dashboard builder, I want an overview strip, a crosshair, click actions, polygon select and a play button as options, so that readers can explore long series and step through time.
- **US-60.7** As a Stata user, I want `dash_setup` to install an optional package and dash to tell me when one is missing, so that I am never left with a Python error.
- **US-60.8** As a notebook user, I want `%dash on` to pass `network` and `map` to dash, so that they draw inline.

## Business requirements

- **BR-60.1** `dash network` accepts the four input forms of PRD section 4 with the node and link attribute options (M23).
- **BR-60.2** Circular and force-directed layouts work with no optional package; a layout that needs one stops with the install message when it is absent (M21).
- **BR-60.3** Network and map default mouse actions: drag to pan, scroll to zoom, hover for details, click to select and highlight (DISCOVERY category 9).
- **BR-60.4** `dash map` reads Stata's shape datasets only; no tiles unless `tiles()` names a listed service; the credit line is always drawn; the help states that the page then contacts the service (M22).
- **BR-60.5** A page with tiles opens and shows its shapes and points without internet.
- **BR-60.6** No automated test contacts a map service.
- **BR-60.7** Each interaction tool is typed as proposed and behaves as tabled in saved pages and notebooks; each is documented as dash's own (M19).
- **BR-60.8** Both types follow M18 (syntax, missing values, return codes), M9 (by(), no overlays), M11 (hover, table), M12 (warn but draw), M14 (scheme).
- **BR-60.9** Everything works on Bokeh 3.8 and 3.9 ([B] 13 found no differences in these models).
- **BR-60.10** Both types are tested as saved pages; the named subset in a notebook, and in headless Chrome for what only a browser shows (M15, A-26); nothing is built or tested for the served application (A-25).  The everyday run stays under five minutes, with no per-package allowance (M16, U-4, A-27).
- **BR-60.11** Docs, gallery, guide, rewriter, CHANGELOG, version 0.10.0 (M24); the plan is closed.

## Technical requirements

- **TR-60.1** `map_network`, `map_map` in `dash_render_extra.py`, found under the keys `network`, `map` as WP-59's mappers are (WP-59 TR-59.4); two rows in `tables/first_words.tsv`, written out by `scripts/gen_tables.py` (A-30); entry through `_dash_extra` (WP-59).
- **TR-60.2** Both are plot-shaped (PD-52.5).  Node and link tables, and shape data, are extra tables in the page's data: the mechanism WP-58 built for the shape dataset (WP-58 TR-58.6) is reused for frames and files; form 3 reads `using` files without changing the data in memory.
- **TR-60.3** Layout functions `_dash_layout_circular(n)`, `_dash_layout_force(n, edges, weights, iterations, seed)` in numpy, as [B] 7's verified sketches; networkx layouts behind one function that raises the M21 refusal when the package is absent.
- **TR-60.4** Linked selection: node row ids map to rows of the node table; link row ids to rows of the link table; both go through the existing brush path (PD-52.10, [C] 3.8).
- **TR-60.5** `dash map` calls `_dash_read_shapes` and `_dash_draw_shapes` (WP-58 TR-58.5; both are in `dash_render_cmd.py`, an earlier part, and are called by name, A-28) and adds the Mercator conversion, points, tiles and scale bar.
- **TR-60.6** Tile table: a constant in the extras file, one row per name: address template, credit text, maximum zoom.  No test fetches a tile or contacts a tile service (A-20), and none pins the table's text (A-26).
- **TR-60.7** Tool options: parsed with the graph-wide options (`_dash_parse_graph_opts`, `dash.ado`) or, for `crosshair(linked)` and `play`, with the page options of `dash build` (`_dash_build` and `_dash_prepare_spec` in `dash.ado` each declare the build's option list; both gain the option).  Each tool's builder lives in `dash_render_extra.py`; the hook is in the renderer part that owns the thing hooked and calls the builder by name (A-28).
- **TR-60.8** `dash_setup.ado`, `dash_setup_lib.py`, `dash_setup.sthlp`: the optional-package table, option, report lines and tests; `dash_requirements.txt` and its lock script keep required and optional lists apart.
- **TR-60.9** Soft-cap rows `network_nodes`, `network_edges` in `_dash_limit_table` (`dash.ado`; PD-52.12).
- **TR-60.10** `test/test_wp60_truth.cscript`; no allowance row (A-27); `test/function_test_map.py` entries (R6 as A-34 restates it); every page-script change follows R3.

## Planned sections

| Section | Slug | Delivers | Depends on | Risk | Batch |
|---|---|---|---|---|---|
| 60-01 | trial-run-w0 | W0: network, tiles and every tool tried in headless Chrome; tile services from a file on disk and offline; package install trial; syntax put to the maintainer | -- | red | 60.0 |
| 60-02 | optional-packages | optional-package state in `dash_setup`; the refusal; tests on both interpreters | 60-01 | yellow | 60.1 |
| 60-03 | network-inputs | the four input forms into node and link tables; ids; refusals; r() | 60-01 | red | 60.1 |
| 60-04 | network-drawing | layouts, renderer, labels, arrowheads, curves, hover, selection, caps, filters, by() | 60-02, 60-03 | red | 60.2 |
| 60-05 | map-shapes-points | `dash map` areas and points on Web Mercator, hover, selection, classes or colour bar | 60-01 | red | 60.2 |
| 60-06 | map-tiles-scalebar | `tiles()`, credit line, offline behaviour, scale bar | 60-05 | red | 60.3 |
| 60-07 | graph-tools | `overview`, `crosshair`, `click()`, `polyselect` on graphs; `crosshair(linked)` on the page | 60-01 | red | 60.3 |
| 60-08 | play-button | `play` on a slider in a saved page | 60-07 | yellow | 60.4 |
| 60-09 | docs-close-plan | help, rewriter, gallery, guide, version 0.10.0, WE, plan close | all | yellow | 60.5 |

Plan close (added to WE in 60-09): the package description and README state the final counts of commands and types; ROADMAP gains the plan's closing entry; open residuals from WP-52 to WP-60 are listed in BUGS.md or ruled; `.ultraplan` is archived as earlier plans were.

## Measurements W0 must make

Pages are opened by headless Chrome from disk; no local web server.  The tile trials contact outside services, so they are run by hand at W0 only, with the maintainer's leave (Q-60.2), never by a test.

- **T-60.1 Network in a browser.**  That [B] 7's sketch draws on 3.8 and 3.9; that two renderers give node hover and link hover; that selection shows on both sub-renderers; label and arrowhead placement on zoom.
- **T-60.2 Network sizes.**  Layout seconds and page opening time at 500, 2,000, 5,000 nodes and 5,000, 20,000 links, straight and curved, to set the caps.
- **T-60.3 Reading frames and files.**  How a second frame and a dataset file reach the page's data from the entry program without disturbing the data in memory; Stata's messages for a missing frame or file (Stata batch run through `scripts/stata_slot.sh`).
- **T-60.4 Tiles from a file on disk.**  For each listed service: do tiles load in a page opened from disk; is the credit line drawn and where; what the page shows offline.
- **T-60.5 Projection.**  Mercator axes and tick labels at dash's frame sizes; aspect on resize; a shape dataset in projected units (what goes wrong, for Q-60.3).
- **T-60.6 Scale bar.**  Whether the hidden true-metre range stays in step on zoom, in a saved page.
- **T-60.7 Each tool inside dash's layouts.**  Overview strip in a grid cell and a tab; linked crosshair across a grid (one layout root); polygon select on markers and areas; `click(open())`; the play button driving dash's existing slider filter, including which slider property the filter listens to ([B] 10).
- **T-60.8 Notebook.**  Inline output of a network, of a map with and without tiles, and of an overview strip ([B] 15 lists these as not examined).
- **T-60.9 Optional package.**  How `dash_setup` installs today (its package list, virtual-environment handling; [C] 10 lists these as unread), and a trial install and removal of networkx in a scratch environment.
- **T-60.10 Filter's grammar.**  How a slider is typed in `filter()` today, to place `play`.
- **T-60.11** withdrawn (A-27): no test-time budget is measured per package.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| Syntax of the four input forms, refusals, codes, r() | cscript | `test_wp60_truth.cscript` | cert, then cert-release |
| Layouts: circular positions; force layout reproducible by seed | pytest | small graphs | everyday |
| Network saved page: node and link sources, ids of one type, policies, labels, hover fields, member rows | pytest on the built model | same | everyday |
| networkx layouts | pytest under Stata's Python; the missing-package refusal under both interpreters by simulating absence | -- | everyday |
| Map: Mercator conversion, areas, points, classes | pytest | hand-made shape tables (WP-58's) | everyday |
| `tiles()` refusals; a page built with tiles has the tile renderer and the service's credit | pytest on the built model, no network access | -- | everyday |
| Each tool: models present and wired in a saved page | pytest on the built model | -- | everyday |
| Tools, network and map as they behave in the browser: range tool moves the graph, play steps the slider, click on a node highlights its links and its row elsewhere, click on a map area highlights its row | headless Chrome on the saved page, files from disk | -- | release |
| Notebook: network, map without tiles | notebook tier | -- | `make test-notebook` |
| `dash_setup` optional state | pytest on `dash_setup_lib.py`; cscript for the ado | -- | everyday; cert |

- **Tiers (M16, U-4):** force-layout tests use graphs of a few dozen nodes.  No allowance (A-27).
- **Subset (M15, A-26):** notebook `network`, `map` without tiles; headless Chrome on the saved page `network`, `map` without tiles, the play button, the overview strip.  Tiles are never tested in a notebook or a browser, only as a built model; no test contacts a map tile service (A-20).
- **Not written (A-26):** tests of help, CHANGELOG, gallery or guide wording, of file lists, of source text.  A changed behaviour rewrites its existing test.
- **Verify:** each section's verify step runs `make arch-check-fast PYTHON=the development interpreter` (A-33); a tool option must leave every existing command's record unchanged.

## Risks and rulings needed

Risks:

1. **Outside services** can refuse, change or vanish (PRD section 10, item 6).  Mitigation: a fixed table in dash, W0 trial, no default service, documentation.
2. **Renderer limits** make hover and selection on networks a composite of several renderers.  Mitigation: T-60.1 before 60-04.
3. **Tools cut across existing code** (`dash.ado` option lists, layout building, filter widgets).  Mitigation: `impact` on each touched function; `make arch-check-fast` in every section's verify (A-33, in place of R10's replay tests); hooks only in existing files.
4. **Optional packages return a state the project removed.**  Mitigation: its own section with tests on both interpreters.
5. **Page scripts** for play and the scale bar: R3's Chrome reruns and digest pins.  Mitigation: both in late batches, one script change per batch.
6. **Two interpreters differ** in networkx.  Mitigation: tests state which interpreter runs them; a skip is not counted as a pass.

Rulings needed from the maintainer:

- **Q-60.1 Syntax and option names** for `network` and `map`, the tools' option names and where each is typed (tables above), layout names, r() names, return codes.
- **Q-60.2 The tile list**, its names, whether `osm` stays if it fails from a file on disk, and leave to contact each service once at W0.
- **Q-60.3 Coordinates not in degrees:** refuse with a message, or `planar` draws them as given and refuses `tiles()`.
- **Q-60.4 Above the dense layout's size:** warn and compute anyway, or fall back to `circular` with a note.
- **Q-60.5 Network under a filter:** hide filtered links and nodes and keep positions (cue "layout unfiltered"), or lay out again.
- **Q-60.6 Optional packages:** option name, the refusal's return code, and whether the notebook environment installs networkx.
- **Q-60.7 `click(filter)` and `click(open())`:** whether both are wanted, given M10 and that addresses come from data.
- **Q-60.8 Scale bar on tiled maps** if T-60.6 fails: refuse or draw "at the equator" with a note.

## Not in this WP

- Map files other than Stata's shape datasets; projections other than Web Mercator; paid, account-based or user-configured tile services (PRD section 7).
- Network analysis (centrality, communities): attributes come from the user's variables.
- A custom Bokeh extension for any tool.
- Changes to `dash grmap` (WP-58) or to any existing command's picture (R10).
- H2O graphs, community commands, `palette`, `ml graph`, `ml plot`, rreg's graph (M25).

**Index amendments this outline relied on, all now made:** one part calls another's helper by name in the one namespace, so no `host` entry is needed (A-28: the shape reader and class breaks of `dash_render_cmd.py`); WP-60's tool options add hooks to `dash.ado`, `dash_parse.mata` and the owning renderer part (A-16, read with A-28); no test contacts a tile service (A-20).

## Notes

- to confirm at execution: `tables/first_words.tsv`, `dash_render_cmd.py`, `dash_render_extra.py` and `_dash_extra` do not exist at `a744871a`; WP-52, WP-54 and WP-59 create them.
- to confirm at execution: which renderer part owns each tool's hook (the Overview names three found by reading the code today; none of `CrosshairTool`, `RangeTool`, `TapTool` or `PolySelectTool` is named in the renderer yet).
- to confirm at execution: that `_dash_build` and `_dash_prepare_spec` are the only two places a build option is declared (TR-60.7).

## Deferred until the served application returns

- `crosshair(linked)` and `play` typed on `dash serve`.
- Overview strip: range changes reaching Python.
- Click action: `click(filter)` done by a Python callback.
- Polygon select: selected indices reaching Python.
- Play button: a periodic callback that steps the slider.
- Crosshair and scale bar: nothing to build beyond the saved form; a served check only.
- Served recompute of `network` and `map` under a filter (Q-60.5 rules the saved page's behaviour).
- Served tests: `network` click, `map` click without tiles, the play button, the overview strip; each tool's served form on the built model.
