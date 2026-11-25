# ARCH-1 inventory: the served app's own text against the saved-page builder

25nov2026, at `87a63d8b`.  Nothing was changed.  The table comes from reading both sides (a delegated read of `DashRenderer`, `dash_render.py` 82390-87200, and of one generated app's own text, 3,700 lines); line numbers under "Served" are those of that generated app (the entry `corpus/everything at once`), under "Saved" those of `dash_render.py`.  Two of the disagreements in section 5 were then run; nothing else was re-verified.

Status of each row: **B** both sides read; **1** one side read, the other inferred; **defs** only the list of definitions read.

## 1. The finding that matters most

The plan assumed the two modes build the same page twice and that folding them would leave both documents as they are.  **They do not build the same page.**  Three differences run through everything:

1. **Row identity.**  The served app relabels the frame's index to a page index and every source carries a column `index`.  The saved build keeps the frame's index and its sources carry row ranks in `_ROW_ID_COLUMN`.
2. **Sources.**  The saved build makes one source per graph or panel, and each layer is a view over it.  The served app makes a new source per layer, with the rows missing x or y dropped; only linked graphs draw from a shared source.
3. **When work is done.**  The served side does at build time (in `ServerAppBuilder`) some of what the saved side does at render time: spec normalisation, notes, the filter cap and each filter's effective type.

So of the 50 parts below, 8 are the same, 10 differ only in transport, 13 are served-only by nature, and **19 differ in what they build**.  For those 19, one shared function cannot leave both documents identical: it either keeps both behaviours behind a parameter (little is gained) or makes one mode build what the other builds (that mode's record changes, by decision).  That is a ruling for the maintainer, part by part; section 6 sets out the choice.

## 2. The parts

| # | Served part (lines) | Saved counterpart | Class | What differs, or what is shared | Read |
|---|---|---|---|---|---|
| 1 | Header, imports, `_dash_dep_fail`, `_dash_fast_defaults` (1-270) | none | served-only | | defs |
| 2 | `_dash_kpi_card`, `_dash_kpi_stylesheets` (274-288) | `_make_kpi_div` 84596 | same | shared `_dash_kpi_card_html`, `css_block`, `_dash_aria` | B |
| 3 | Baked constants: formats, storage types, WebGL threshold (290-300) | `_load_data` 82768 | transport | baked at build; the app changes module `_STORAGE_TYPES` per session | B |
| 4 | `_dash_build_scheme`, `_DASH_SCHEME`, `_DASH_MAPPER` (64127-64173) | `__init__` 82501, `_scheme_for` 83724 | transport | scheme properties embedded, not read from a `.scheme` file | B |
| 5 | `_dash_graph_scheme`, `_dash_under_graph_scheme` (64179-64250) | `_make_figure` 83749 | different | served also scales the by-side step to the reference size; saved does not; three state holders against `self.scheme` | B |
| 6 | Rate limiter, client address, health, limits, arguments, token (64254-64670) | none | served-only | | defs |
| 7 | `_load_spec_and_data` (64676-64782) | `_load_data` 82716 | different (small) | how rows become a frame; which string-type key is read; `numeric_formats` discarded; column clean-up | B |
| 8 | `_compute_kpi`, `_format_kpi` (64786-64827) | `_compute_kpi_stat_on_df` 82998, `_format_kpi_value` 83056 | different (small) | served turns every error into a missing value shown as "."; saved raises | B |
| 9 | `_DASH_STATE`, fit memo (64836-64848) | none | served-only | | B |
| 10 | Recompute worker, slot, current mapper and scheme, warnings lock (64857-65077) | none | served-only | | defs |
| 11 | Template, notes reset (65078-65101) | `render` 86960, page head 86906 | transport | | B |
| 12 | Key, rate limit, session cap, queue (65102-65163) | none | served-only | | B |
| 13 | Payload unpack, page settings, labels (65155-65221) | `__init__` 82496, `render` 86979 | same | shared `_dash_page_settings`, `_dash_attach_labels`, `_dash_limits` | B |
| 14 | `_dash_frame_in`, `_dash_frame_out` (65226-65266) | `_dash_graph_frame` 82670 | same | shared `_dash_frame_view`; ten rebinding statements against `setattr(self, ...)` | B |
| 15 | `_dash_frame_rows` (65267-65273) | none | served-only | callbacks | B |
| 16 | Table text columns (65284-65316) | `_dash_add_table_text` 82618 | same | shared `_dash_table_spec`, `_dash_table_text_frame` | B |
| 17 | Linked graphs, brush alpha (65318-65326) | 85314-85332 | same | shared `_dash_link_groups`, `_dash_brush_mode` | B |
| 18 | Embed plan, page-index relabel (65329-65347) | `_ensure_embed`, `_set_embed` 83382 | different | row identity (section 1) | B |
| 19 | Collect variable names (65349-65375) | 85347-85393 | different | the two gather different sets of columns | B |
| 20 | Shared source per link group (65370-65400) | 85397, `_make_source` 83086 | different | column set, row column, how values are read | B |
| 21 | Per-graph sources (65402-65429) | 85421-85488 | different | served: plot variables only, qualifier not applied here, a list that grows per layer; saved: qualified rows plus filter and KPI variables, one source | B |
| 22 | Aggregated-source registry (65431-65455) | `render` 87022-87085 | transport | served keeps redraw functions, saved keeps script configurations | B |
| 23 | `_dash_draw_layer` (65457-65614) | layer body 84158-84418 | different | per-layer sources against views; the order of the dispatch branches | B |
| 24 | `_dash_table_copy`, `_dash_table_cols` (65616-65630) | 82603-82616 | different (small) | row restriction and row column | B |
| 25 | `_hover_cols_of` (65632-65651) | none | served-only | a consequence of per-layer sources | B |
| 26 | `_dash_redraw_for` (65653-65768) | none in Python (`_FILTER_JS`, stale cue) | served-only | | 1 |
| 27 | `_dash_figure_for`, set-up to axis options (65770-65951) | `_make_figure_body` 83814-84029 | different | the order of the chrome steps (section 4, item 3); the row count that decides WebGL; where a graph's if/in is read | B |
| 28 | Layer loop, per-plot if/in (65962-66135) | 84041-84419 | different | served re-frames rows; saved builds a filtered view and registers it; saved alone refuses `tsline` without a time variable and tags frozen layers | B |
| 29 | Finish axes (66138-66163) | 84424-84459 | different (small) | a list of sources against one source | B |
| 30 | Legend (66165-66197) | `_rebuild_legend` 83662 | different (order) | saved builds the legend before the range limits and count ticks, served after | B |
| 31 | Hover (66199-66245) | 84470-84498 | same | shared `_dash_build_hover` | B |
| 32 | Figure tail: panel label, dimming, standoffs, size, table (66247-66287) | 84502-84518, 85619, 85686 | different | order; served skips figure size and legend fit for by() panels | B |
| 33 | Per graph and per by() panel (66288-66456) | `_expand_by_groups` 83490, 85491-85674 | different | saved in three passes with masks; served one loop over frames | B |
| 34 | Finish text, by-side, axis plan (66461-66474) | 85731-85753, `render` 87099 | different (small) | fonts argument; by-side scheme as part 5 | B |
| 35 | Qualifier records (66476-66492) | none | served-only | input to the Python recompute | 1 |
| 36 | KPI and image panels (66495-66549) | `_build_kpi_html` 85757 | different | section 5, B4; defaults differ | B |
| 37 | Filter widgets (66560-66612) | `_build_filter_widgets` 86100-86198 | transport | saved through `FilterBuilder`, served through `_dash_filter_widget`; key `var` against `varname` | B |
| 38 | Callback preparation (66614-66652) | 86214-86243 | transport | | B |
| 39 | `_make_filter_cb` (66654-67094) | callback arguments 86255-86519, `_FILTER_JS` | transport; worker parts served-only | served redraws computed layers; saved marks frozen layers stale | 1 |
| 40 | Wire filter callbacks (67096-67123) | `FilterBuilder` | transport | | 1 |
| 41 | Reset filters (67125-67152) | 86541-86554 | transport | shared `_dash_filter_reset_button` | B |
| 42 | brush(filter) views (67154-67181) | `_brush_filter_views` 85887 | different (small) | one flat list of tables against tables per link group | B |
| 43 | `_make_brush_cb` and wiring (67182-67324) | `_wire_brush_callbacks` 85922, `_BRUSH_JS` | transport | one gap: section 5, B1 | B |
| 44 | CSV download (67326-67366) | `_csv_button` 86645 | transport | rows sent on click against a snapshot in the page | B |
| 45 | Status, Reset, updating cue in the filter row (67369-67383) | 86447-86455, 86535-86554 | different | the order of the row's members | B |
| 46 | Grid helpers (67384-67419) | `_placement_map` 85111, 86770 | same | shared `_dash_layout_cell`, `_dash_placement_map` | B |
| 47 | Tabs (67421-67425) | `_build_tabs_widget` 85070 | same | shared `_dash_tab_panels` | B |
| 48 | Grid layout, filter bar, header, hooks (67427-67565) | `_assemble_layout` 86756-86903 | grid: nearly the same; `layout(bs)`: different | grid: where a name placed out of range goes; `layout(bs)`: Bokeh models against an HTML template | B |
| 49 | Idle close (67566-67582) | none | served-only | | B |
| 50 | Module tail, build off the loop, `_dash_server_app` (67601-67949) | none | served-only | | defs |

Counts: same 8 (2, 13, 14, 16, 17, 31, 46, 47); transport 10 (3, 4, 11, 22, 37, 38, 39, 40, 41, 43, 44, counting 39's callback part); served-only 13; different 19 (5, 7, 8, 18, 19, 20, 21, 23, 24, 27, 28, 29, 30, 32, 33, 34, 36, 42, 45, and the `layout(bs)` half of 48).

## 3. Saved-only steps

- The row-rank plan (`_set_embed`, `_row_ids_for`, `_row_ids_kept`), the view-filter registry for the page's script, `_kpi_qualifier_row_ids`.
- `_linked_scatter_view` (the served app gets the effect by dropping rows per layer).
- Frozen layers and the stale cue (`_frozen_layer_tag`, `_collect_frozen_layers`, `_stale_cue_args`).
- Script configurations (`_collect_derived_sources`, `_kpi_callback_config`, the snapshots and callback arguments).
- Page output: `file_html`, script hashes, the page head, `_render_bootstrap_html`.
- The error status and its hooks; the "did not reach the dashboard" warning; `_assert_every_graph_was_placed`.
- The `tsline` refusal; the tick tables kept for the comparison with Stata.
- Unused: `all_vars` in `render` (86993-87013) is computed and never read.

## 4. The ten parts hardest to fold, hardest first

1. **Sources and views (21, 23, 28).**  One builder must pick one source per graph with views, or one per layer.  The choice changes every renderer's source, the hover columns, the brush wiring and the model count of one mode.
2. **by() panels (33).**  Three passes with masks against one loop over frames.
3. **Order of the chrome steps (27).**  Saved: title, axis-title style, regions, second axes, scale ranges, reference lines, text, edge titles, added text.  Served: second axes, title, axis-title style, regions, scale ranges, text, edge titles, reference lines, added text.  One order must be picked; reference lines and text annotations change places in one mode.
4. **Figure tail for by() panels (32).**
5. **Row identity (18, 20).**
6. **`layout(bs)` (48).**
7. **KPI value rules (36, 8).**
8. **Scheme switching (5).**
9. **Where the legend sits in the finish sequence (29, 30).**
10. **Filter-row order (45).**

## 5. Places where the two modes plainly disagree

These were read in the code; two were then run at the renderer level.  **None has been checked from a Stata command or in a browser**, so none is logged in BUGS.md yet: section 4.1 of the plan asks first what is correct, and for these that is the maintainer's ruling or a measurement.

| # | Disagreement | Saved | Served | Checked |
|---|---|---|---|---|
| B1 | A linked histogram, no brush KPI, brush(highlight) | wires the bars so the group's other graphs show the selection | wires brush callbacks only when a brush KPI or brush(filter) is on | read |
| B2 | A by() panel's title under the graph's own `scheme()` | drawn with the page's scheme | drawn with the graph's scheme | read |
| B3 | The by-side step's scheme | not scaled to the reference size | scaled | read |
| B4 | A KPI with no variable or no statistic | shows the spec's `display` text | shows "." | **run**: saved `n/a`, served `.`; whether `dash kpi` can write such a spec was not checked |
| B5 | brush(filter) with two or more link groups | each source gets its own group's views and tables | the selection is applied to every group's | read; the page's script was not read |
| B6 | `tsline` with no time variable | stops with "tsline needs a time variable ..." | fails with `KeyError: ''` | **run**; `dash.ado` may refuse earlier, not checked |
| B7 | Order of the filter row | filters, error status, stale status, CSV, Reset | filters, CSV, stale status, Reset, updating cue | read |

## 6. What this means for ARCH-1, and the choice

The plan's ARCH-1 said: fold the two builders, both records stay identical, retire most of the mode-parity tests.  The inventory shows that is true for the 8 "same" parts and the 10 "transport" parts, and not for the 19 "different" parts.

| Option | What it is | Gain | Cost and risk |
|---|---|---|---|
| **1. Fold what is the same; leave the rest** | Share parts 2, 13, 14, 16, 17, 31, 46, 47 and the builder halves of the transport parts; derive the copy list (trial 1-T1, route B).  Both records stay identical throughout. | The hand-kept list goes (1,400 lines); perhaps 500-800 lines of app text go.  Low risk. | The two builders remain; most mode-parity tests must stay, because the two modes still build differently.  The large test saving of the plan is not reached. |
| **2. Converge, part by part, by ruling** | For each of the 19 parts the maintainer rules which mode is right (or that both are, and one is to change to match).  Each convergence is a logged, intended change of one mode's record, proved by pictures and behaviour (the pixel layer, the after-move record, the real-browser tests) in place of the digest. | One builder at the end; the plan's test saving. | Each ruling changes one mode's document on purpose, which the plan's "nothing changes" rule did not foresee: the rule would become "nothing a user sees changes".  Sources and row identity (items 1 and 5 of section 4) are large: most of the served callbacks or most of the saved page's script follow from them.  Long. |
| **3. Option 1 now, option 2 later** | Do option 1 as ARCH-1; fix the confirmed disagreements of section 5 as bugs; take the 19 parts one at a time afterwards, each as its own small package with its own ruling. | The safe gains at once; the bugs fixed; the convergence decided with evidence per part. | ARCH-1's headline numbers move to later packages. |

My recommendation is option 3.  The safe folds and the derived list do not depend on any ruling.  The seven disagreements need checking from Stata first; those that are real are bugs under section 4.1 and get fixed before more folding in their area.  The source model, row identity and by() panels are each large enough to deserve their own decision.

## 7. Suggested order for the folds (easiest first)

1. Grid helpers, tabs and the plain grid (46, 47, 48 less `layout(bs)`); settle where an out-of-range placement goes.
2. KPI card and image panels (2, 36); settle B4 first.
3. Page settings, frame view, table text, link groups (13, 14, 16, 17).
4. Data loading into one loader (7).
5. One "under the graph's scheme" wrapper with one state holder (5); settle B2 and B3.
6. Filter widget creation, callbacks left per mode (37).
7. One filter-row order (45, and the button shells of 41 and 44); settle B7.
8. Figure chrome before and after the layer loop (27, 29, 30, 31, 32): needs one order of steps.
9. by() panel expansion as one function returning panels (33).
10. Row identity, sources and layer dispatch (18-21, 23, 24, 28): last.
11. `layout(bs)` (48).

Parts 22, 26, 35 and 38 to 44 (callbacks and recompute) stay per mode behind one interface: "attach interactivity to these widgets, sources and KPI panels".

## 8. State a shared function will need passed in

Served: `_DASH_CTX` (scheme, mapper), the module's `_DASH_SCHEME`, `_DASH_MAPPER`, `_DASH_GRAPH_SCHEMES`, `_DASH_REF_SCHEMES`, `_DASH_STATE`, the session slot, and about twenty variables of `make_document` that its nested functions rebind (`df`, `meta`, the label and format tables, `graph_sources`, `agg_sources`, `linked_names`, `_facet_map`, `figures`, `kpi_divs`, `filter_widgets`, `_EMBED`).  Saved: the matching `self.` attributes (`self.df`, `self.scheme`, `self.mapper`, `self.sources`, `self.figures`, `self._facet_map`, `self.kpi_divs`, `self.filter_widgets`, `self._embed`, `self.agg_source_registry`).  One context object holding these, made by each mode, is what TR-1.2 of the plan calls for.

## 9. Not verified

- The table is a reading, not a measurement.  Rows marked **1** or **defs** were not read on both sides.
- The page's own scripts (`_FILTER_JS`, `_BRUSH_JS`), `FilterBuilder` and the `layout(bs)` template were not read, so the transport rows that involve them (37, 39, 40, 43, 48) could hide further differences.
- B1, B2, B3, B5 and B7 were not run.  B4 and B6 were run only on hand-made specs.
