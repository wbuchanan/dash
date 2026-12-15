# Trial run 60 (section 60-01)

15dec2026; base `45375857` (branch `wp57`, WP-59 closed at 0.9.0); trial folder `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial60/` (`<T>`): `net_trial.py` builds a network page with Bokeh alone, `tools_trial.py` one page holding every tool, `iso.py` one tool a page; `net_probe.js`, `hover_probe.py`, `tools_probe.py` and `iso_probe.py` drive them in headless Chrome with real mouse events; `st/frames.do` is the Stata run.

Scope: `.ultraplan/sections/section-60-00-outline.md`: `dash network`, `dash map`, the tools (overview strip, crosshair, click actions, polygon select, scale bar, play button) and optional packages.

## Environment

| Item | Value |
|---|---|
| Stata | 19.5, console binary |
| Python and Bokeh | Python 3.14 with Bokeh 3.9.0 (no networkx, xyzservices 2025.11.0); Python 3.13 with Bokeh 3.8.0 (networkx 3.5, xyzservices 2025.4.0) |
| Chrome | headless, pages opened from disk (`scripts/corpus/dash_run.CorpusProbe`) |
| Data | drawn in numpy with fixed seeds; nothing fetched; no outside service contacted |

## The finding

A network, a map on Web Mercator without tiles, and every tool draw and work on Bokeh 3.8 and on 3.9 with models both versions have and no custom extension.  Map tiles were tried once each with the maintainer's leave: eight of the twelve listed services draw from a page on disk and CartoDB's four do not.  networkx installs and uninstalls as one wheel.

## Answers

- **T-60.1 Network in a browser.**  One `GraphRenderer` with `NodesAndLinkedEdges` selects a clicked node and its links (node n0: itself and its 4 links, on both versions).  A second `GraphRenderer` on the same sources with `EdgesOnly` gives link hover; the tooltip names the right link (`from: n24 to: n2`).  Selection and hover glyphs show on both sub-renderers when set on both.  Labels (`text`) and arrowheads (`scatter`, marker triangle, turned by `angle`) are glyphs in data space, so they keep their places on zoom.  Found:
  - over a node, the link renderer's tooltip shows too (a link ends there): the link hover must be told off over a node, or its tooltip left to links' middles;
  - the plain force layout throws a node with no link far from the rest (n10 in `n39c-hover.png`): the layout needs a pull to the centre, or components laid out apart;
  - a curved link is the edge source's own `xs`, `ys` columns; its arrowhead then needs the curve's direction at its place, not the straight line's.
- **T-60.2 Network sizes** (Bokeh 3.9, numpy force layout of 50 steps, dense; page opening in headless Chrome):

  | Nodes | Links | Layout | Page | Opens in |
  |---|---|---|---|---|
  | 500 | 5,000 | 0.30 s | 1.8 MB | 0.22 s |
  | 2,000 | 5,000 | 4.6 s | 2.0 MB | 0.22 s |
  | 2,000 | 5,000 curved (12 points a link) | 4.6 s | 4.5 MB | 0.25 s |
  | 2,000 | 20,000 | 4.7 s | 3.4 MB | 0.42 s |
  | 5,000 | 20,000 | about 25 s (5 steps took 2.5 s) | 3.8 MB | 0.70 s |

  The browser is not the limit at these sizes; the dense layout is (time grows with the square of the nodes, and so does its memory: 5,000 nodes hold arrays of 400 MB).  Proposed caps: `network_nodes` 2,000 for the force layout, `network_edges` 20,000.
- **T-60.3 Frames and files.**  `frame create <temp>` then `frame <temp>: use "<file>"` reads a dataset on disk; Python reads it with `sfi.Frame.connect()`; the data in memory keep their signature, row count and current frame.  Stata's messages: a missing frame `frame nosuchframe not found`, r(111); a missing file `file nosuchfile.dta not found`, r(601).
- **T-60.4 Tiles** (run once with leave, D141; `tile_trial.py`, `tile_probe.py`, pictures `<T>/tiles/sheet.png`, `sheet2.png`).  Each page was opened from disk, which sends no Referer.

  | Service | From a file on disk |
  |---|---|
  | OpenStreetMap | draws |
  | Esri imagery, street, topo, gray | draw |
  | OpenTopoMap | draws |
  | USGS topo, imagery | draw |
  | CartoDB positron, positron without labels, dark matter, voyager | every tile is a picture saying "API key required" |

  Bokeh counts the CartoDB tiles as loaded (56 of 56), so only the picture shows the fault.  The list `tiles()` takes is therefore the eight that draw: `osm`, `esri imagery`, `esri street`, `esri topo`, `esri gray`, `opentopomap`, `usgs topo`, `usgs imagery`; CartoDB's four are left off.  The credit line is drawn by BokehJS from the tile source's attribution, inside the plot at its bottom right; a long one (Esri's) is cut with an ellipsis at the plot's width.  With the network off the page opens, its shapes, points and credit line draw, and the background is blank (56 tiles asked for, none loaded, no error raised).
- **T-60.5 Projection.**  A figure with mercator axes labels its ticks in degrees (5, 5.5, ..., 53.5) at dash's frame sizes; `match_aspect` keeps the shapes' proportions.  WP-58 as built draws `dash grmap` from the twoway graph `grmap` makes, so there is no shape reader to reuse (the outline's TR-60.5 assumed one): `dash map` reads the shape dataset itself (`_ID`, `_X`, `_Y`, parts parted by missing rows), through a temporary frame as in T-60.3.
- **T-60.6 Scale bar.**  A `ScaleBar` on a hidden range in true metres, set by a page script from the x range and the middle latitude, stays in step on zoom: 274,140 m for a 445,278 m Mercator width at 52 degrees, 136,993 m after zooming to half the width (the cosine of the latitude both times).  It draws "50 km" on both versions.
- **T-60.7 Tools.**
  - Overview strip: a `RangeTool` on a small figure; dragging its box moved the main graph's range from 40-90 to 100-150 on both versions.
  - Crosshair: two figures sharing two `Span`s draw one pair of lines across both on 3.9.  On 3.8 the shared lines' places were not set at the time read: to be measured again inside dash's own layout in 60-07.
  - Polygon select: selects markers (200 of 200) and areas (`patches`, 2 of 2) on both versions.  The probe's simulated clicks did not finish a polygon, so the selection was applied through the tool itself; the real gesture is to be checked by hand or with a better probe in 60-07.
  - Play: a `Toggle` and a timer stepped the slider (0 to 7 in 1.3 s at 200 ms).  Setting the slider's `value` fires `value` only; dash's slider filter listens to `value_throttled`, so play must set both.
  - Click that opens an address: `TapTool` with `OpenURL`; built, not clicked (it would open an outside address).
  - Found on 3.8 only: in the trial page a plain `gridplot` inside a `Tabs` panel was given no room (figures 0 by 0); the same grid outside tabs draws, and each tool alone in a grid draws.  dash's own layouts are not plain `gridplot`s in `Tabs`, so each tool is measured inside them in 60-07 before it is called done.
- **T-60.8 Notebook.**  Left to each section's notebook check: a notebook shows what a saved page shows.
- **T-60.9 Optional package.**  `dash_setup` installs from `dash_requirements.txt`, a list pinned by version and sha256 (`pip install --require-hashes`), written by `scripts/make_requirements_lock.py`.  An optional package needs rows of its own in that list, kept apart from the required ones.  networkx is under Stata's Python here (3.5) and not under the test Python.  Trial install with leave (D142) into a scratch environment, since removed: `pip install --only-binary=:all: networkx` put in networkx 3.6.1, one wheel that brings no other package; `pip uninstall` took it out again.  Its layouts need numpy, which dash has; `kamada_kawai_layout` needs scipy as well, which dash does not require, so that layout's refusal names both packages.
- **T-60.10 Filter's grammar.**  A slider is `filter(var, type(slider))` on `dash build`; `play` goes inside that entry's options.

## Questions put to the maintainer

Through the question dialog, 15dec2026; rulings recorded here when given.

| Ruling | Question | Answer |
|---|---|---|
| D140 | Syntax of `dash network` (four input forms; `nodes()`, `nsize()`, `ncolor()`, `nlabel()`, `ewidth()`, `ecolor()`, `elabel()`, `directed`, `curved`, `layout()`, `seed()`) and `dash map` (`[variable] using`, `id()`, `points()`, `tiles()`, grmap's class options) | Fine as listed; full words only |
| D141 | Leave to contact each listed tile service once from this machine | Yes, test them all once; no test contacts them again |
| D142 | networkx layouts through an optional package, `dash_setup, optional(networkx)` | Yes, as an optional package; one trial download into a scratch environment |
| D143 | A network under a dashboard filter | Hide the filtered nodes and links, keep positions |
| D144 | Tool names and places: `overview`, `crosshair` (`crosshair(linked)` on `dash build`), `polyselect`, `scalebar`, `play` inside a slider filter | Fine as listed |
| D145 | `click(filter)` and `click(open(urlvar))` | Both; `click(highlight)` stays the default |
| D146 | A shape dataset whose coordinates are not degrees | Always refuse; no `planar` option; such data are drawn with `dash grmap` |
| D147 | A network above the force layout's range (about 2,000 nodes) | Warn and compute anyway |
