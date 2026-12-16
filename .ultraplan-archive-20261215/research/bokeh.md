# Bokeh research for WP-52 onward (new graph families and Bokeh-only types)

Researched 24nov2026. Installs examined:

| Interpreter | Bokeh | xyzservices | numpy | pandas | networkx |
| --- | --- | --- | --- | --- | --- |
| `/opt/anaconda3/bin/python3` (3.13.9, Stata's Python) | 3.8.0 | 2025.4.0 | 2.3.5 | 2.3.3 | **3.5 installed** |
| `the development interpreter` (3.14.5) | 3.9.0 | 2025.11.0 | 2.4.3 | 3.0.1 | **not installed** |

How each statement below was established is marked:

- **[run]** built and serialised with `json_item` on both versions (scripts `e1.py`, `e2.py`, `e3.py`, `props.py` in the scratch folder; not kept in the repo).
- **[src]** read in the installed Python sources or in the unminified `bokeh/server/static/js/bokeh.js` of both installs.
- **[doc]** docs.bokeh.org (user guide categorical and graph topics, release notes page).
- **[known]** general Bokeh knowledge, not re-verified here. Nothing was drawn in a browser in this research, so every statement about what the page looks like or how a tool feels is [src] or [known], never observed.

## 0. Findings that shape the design

1. **Every model, glyph method and tool the plan needs exists in both 3.8 and 3.9 with the same properties** [run: property diff of 75 models]. The only property differences are additive in 3.9: `*_text_outline_width` on text-bearing models, `Step.pad_before/pad_after`, the `Markdown` widget, and Cartopy `figure` methods (`coastlines`, `borders`, `land`, `ocean`, `lakes`, `rivers`, `states`, `provinces`, `projection_boundary`). **None of those may be used.**
2. **`bokeh.util.hex.hexbin` and `figure.hexbin` differ between versions** [run, src]: 3.8 needs pandas and returns a `DataFrame` (columns `q`, `r`, `counts`); 3.9 uses numpy only and returns a `HexBinResult` dataclass (`.q`, `.r`, `.counts`; `bins["counts"]` works but warns; `len(bins)` raises `TypeError`). dash should bin itself (section 6) and call only `figure.hex_tile`.
3. **Hit-testing decides which tools work on which glyph** [src: `_hit_*` methods in bokeh.js, identical in 3.8 and 3.9]:

   | Glyph | point (hover, tap) | span (hover vline/hline) | rect (box select) | poly (lasso, poly select) |
   | --- | --- | --- | --- | --- |
   | Quad, VBar, HBar, Block (LRTB family) | yes | yes | yes | **no** |
   | Scatter (markers) | yes | yes | yes | yes |
   | Wedge, AnnularWedge, Annulus | yes | no | **no** | **no** |
   | Ellipse | yes | no | no | no |
   | Patch, VArea, HArea | yes (whole glyph) | no | no | no |
   | Patches, MultiPolygons | yes | no | yes | yes |
   | HexTile | yes | yes | yes | **no** |
   | MultiLine | yes | yes | **no** | **no** |
   | Segment | yes | yes | no | no |
   | Line | yes | yes | no | no |
   | Text | yes | no | no | no |
   | Arc, Bezier, Quadratic | no | no | no | no |

   Consequences: bars cannot be lasso-selected; pie slices can only be clicked (tap), not box-selected; graph edges (MultiLine) can only be clicked; areas and violins hover as one object with no per-point index.
4. **A selection is a list of row indices of the glyph's ColumnDataSource, nothing more.** For an aggregated glyph the index is a bar, slice, box, hexagon or polygon. The discovery ruling "a click selects that group's rows and other graphs highlight them" therefore needs dash's own mapping from a drawn row to the data rows behind it (a group-key column on the raw source, compared in a `CustomJS` on `selected.indices`, or a server callback). Bokeh has no built-in aggregate-to-rows link.
5. **Draw aggregated types in long form: one source row per drawn object** (bar segment, slice, box, hexagon) with pre-computed coordinates, in **one** renderer. This makes selection indices, hover fields, the folded table and in-place updates line up, and lets the number of series change without rebuilding. The `*_stack` helpers do the opposite (one renderer per series over a wide source, so a tap selects the whole category row in every series) and should not be used for dash.
6. **A FactorRange accepts numbers as well as factors** [src: `FactorMapper.map`: a number is returned unchanged]. Factor `i` of a flat range sits at `0.5 + i*(1 + factor_padding)`. So lines, whiskers, violins and labels can be placed with plain numeric coordinates on a categorical axis, computed in Python.
7. `Block` drew wrongly on reversed axes before 3.9 [doc: 3.9 release notes, two entries]. Use `Quad` (explicit left/right/bottom/top) for treemaps and waterfalls.
8. networkx is present under Stata's Python but not under the package manager's; the layouts needed are short in numpy (section 7), so networkx can stay optional or be dropped.
9. Building figures is the slow part of a scatterplot matrix in Python: 144 panels took 4.8 s (3.8) and 6.1 s (3.9) to build and serialise, 64 panels about 2 to 2.5 s [run].
10. `json_item`/`file_html` put models into a Document; a model (tool, glyph, Span) used in two separate serialisations raises "Models must be owned by only a single document" [run]. Shared objects (linked crosshair Spans, shared ranges, shared sources) must live in one layout root.

## 1. Categorical axes

**API** [run, src]

- `FactorRange(*factors)` or `FactorRange(factors=[...])`; `figure(x_range=[...])` with a list of strings builds one. Properties: `factors`, `factor_padding` (default 0.0), `group_padding` (1.4), `subgroup_padding` (0.8), `range_padding` (0), `range_padding_units` (`"percent"`), `bounds`, `start`, `end`, `min_interval`, `max_interval`.
- Factors: strings (1 level), 2-tuples (group, factor), 3-tuples (group, subgroup, factor). Levels cannot be mixed in one range. Duplicate factors throw in the browser ("duplicate factor or subfactor") [src].
- `bokeh.transform.dodge(field_name, value, range=None)`, `jitter(field_name, width, mean=0, distribution="uniform", range=None)`, `factor_cmap(field_name, palette, factors, start=0, end=None, nan_color="gray")`, `factor_mark`, `factor_hatch`. `start`/`end` slice a nested factor: `factor_cmap("x", pal, levels, start=1, end=2)` colours by the second level.
- Coordinates: a string, a tuple, or a tuple/pair ending in a number, which is an offset in synthetic units: `("a", 0.2)`, `("g", "a", -0.3)` [doc, src]. A group-only value (`("g",)` on a 2-level range) maps to the group's centre [src].
- Synthetic positions [src `map_one_level`, `map_two_levels`]: flat: `0.5 + i*(1+factor_padding)`. Two levels: within a group as flat starting at the group's offset; the next group's offset is `previous offset + n + group_padding + (n-1)*factor_padding`. Three levels nest the same way with `subgroup_padding` between subgroups. Unknown factor gives NaN (not drawn, no error) [src].
- Axis: `CategoricalAxis`. Label properties: `major_label_orientation` (`"horizontal"`, `"vertical"`, `"parallel"`, `"normal"` or radians), `group_label_orientation`, `subgroup_label_orientation`, and text properties with prefixes `major_label_`, `group_`, `subgroup_`; `separator_line_*` draws the lines between groups. Ticker is `CategoricalTicker`.

**Sketch** [run on both]

```python
x = [("a","x"), ("a","y"), ("b","x")]
p = figure(x_range=FactorRange(*x), height=300)
src = ColumnDataSource(dict(x=x, top=[1, 2, 3]))
p.vbar(x="x", top="top", width=0.9, source=src,
       fill_color=factor_cmap("x", ["red", "blue"], ["x", "y"], start=1, end=2))
# horizontal: figure(y_range=...), p.hbar(y=, right=, left=0, height=)
# dodge by a fixed amount inside a flat category
p2 = figure(y_range=["a", "b", "c"])
p2.hbar(y=dodge("y", -0.2, range=p2.y_range), right="v", height=0.3, source=src2)
# dot chart / strip: scatter on the categorical axis, jitter optional
p2.scatter(x="v", y=jitter("y", width=0.4, range=p2.y_range), source=src2)
# numeric coordinates on the same axis (factor i is at 0.5 + i)
p2.line(x=[0, 3], y=[0.5, 2.5])
```

**Data shape.** One row per bar. The categorical column holds strings or tuples (lists after JSON). Offsets go in the tuple, or use `dodge`.

**Hover and selection.** `HoverTool(tooltips=[("group", "@x"), ("value", "@top")])`; a tuple factor prints comma-joined [known]. Bars: tap and box select work, lasso and poly select do not (table in section 0). Selection index = bar row.

**Update in place (served).** Assign `source.data = {...}` (whole dict, equal lengths) and `p.x_range.factors = [...]` in the same callback so they travel together; a row whose factor is not in the range is silently not drawn. Changing padding properties re-maps everything [src: the range resets on those changes]. `dodge`/`jitter` are evaluated in the browser, so they follow the data. `jitter` is re-drawn randomly on each data change [known]; compute jitter in Python (seeded) if positions must be stable or testable.

**3.8 vs 3.9.** Same API. 3.9 fixed "initial render ignoring explicit bounds on FactorRange" [doc]; do not rely on `bounds` on a FactorRange. `CategoricalAxis` gains outline-width properties in 3.9 (not to be used).

**Pitfalls.**

- `dodge` adds a fixed synthetic offset; it knows nothing about how many series there are. Widths and offsets must be computed by dash (`width = 0.8/k`, offsets `(j - (k-1)/2)*width`).
- Nested ranges give group labels and separators for free, but the gap between groups is `group_padding` synthetic units, not a fraction of bar width; Stata's `gap()` and `outergap()` must be converted, and the axis range end is not simply `n`.
- Reversing order (Stata draws the first category at the top of a horizontal chart): reverse `factors`, not the axis.
- Log scale against a categorical axis works on the numeric dimension only; the bar's base must then be positive (`bottom=` a small value), as for twoway bars.
- `width` on a categorical axis is in synthetic units (1 = one factor slot).
- A `Whisker` or `Span` at a categorical location needs the numeric synthetic value or a factor; `Span.location` takes a number only [known].

## 2. Stacked bars and areas

**API** [run]

- `figure.vbar_stack(stackers, x=, width=, color=[...], source=, legend_label=[...])`, `hbar_stack(stackers, y=, height=, ...)`, `varea_stack(stackers, x=, source=)`, `harea_stack(stackers, y=, source=)`, plus `vline_stack`/`hline_stack`. Each returns a list of renderers, one per stacker, with `name` set to the stacker. Internally `bottom=Expr(Stack(fields=previous))`, `top=Expr(Stack(fields=previous+this))` (for areas `y1`/`y2`).
- `bokeh.transform.stack(*fields)` builds the same expression for any glyph; `bokeh.models.Stack(fields=[...])`; `CumSum(field=, include_zero=)` via `bokeh.transform.cumsum`.
- Hover with the helpers: `tooltips="$name: @$name"` (the renderer's name and that column's value) [known].

**Recommended long form** (one renderer, one row per segment):

```python
# rows: cat, series, bottom, top, value, n, colour   (computed in Python/numpy)
p.vbar(x="cat", bottom="bottom", top="top", width=0.8, fill_color="colour",
       legend_field="series", source=seg)        # or p.quad for numeric x
```

- Percent stacking: divide each category's values by its total (x100) before the cumulative sum; nothing in Bokeh does this.
- Negative values: the Stack expression simply sums, so mixed signs overlap. Stata stacks positives up and negatives down from zero; compute two running sums.
- Stacked area: `p.varea(x, y1, y2)` per series (one renderer per series is unavoidable: an area is one object per source). For in-place updates keep one source per series or one wide source with `y1_<k>`/`y2_<k>` columns.
- Streamgraph baseline: with series values `v[k][t]` and total `T[t]`, the symmetric ("silhouette") baseline is `b0[t] = -T[t]/2`; the "wiggle" baseline of Byron and Wattenberg is `b0[t] = -(1/(K+1)) * sum_k (K - k + 1) * v[k][t]` (k = 1..K) [known]. Then `y1[k] = b0 + cumsum(v[:k])`, `y2[k] = y1[k] + v[k]`. Smooth edges are not built in: interpolate in Python (e.g. monotone cubic on a denser x grid) before drawing.

**Hover and selection.** Long-form bars: per-segment hover and tap/box selection. Areas: `VArea`/`HArea` hit as a whole object, so a tooltip can name the series but cannot give the value at the mouse's x; for values add an invisible `line`/`scatter` per series on the same source and attach the HoverTool (`mode="vline"`) to those renderers.

**Update in place.** Long form: replace `source.data`; the number of segments may change freely. `legend_field` groups in the browser and follows the data; `legend_group` groups once in Python at build time (`np.unique` on the column [src `_legends.py`]) and does not follow. With `*_stack` helpers a change in the number of series needs new renderers (a rebuild).

**3.8 vs 3.9.** No difference found [run].

**Pitfalls.** Selection with `*_stack` helpers is per category row, shared by every series' renderer (all segments of the category highlight). `varea_stack` does not accept NaN gaps gracefully (the area closes across them) [known]. Legend order for a vertical stack reads bottom-to-top; reverse the legend items to match the picture.

## 3. Box, violin, ridgeline, strip, ellipses

**Box plot.** No box glyph exists; build from parts on a categorical (or numeric) axis [run]:

```python
# rows: g, q1, q2, q3, lo, hi (adjacent values), n ...   computed by dash
p.vbar(x="g", bottom="q1", top="q3", width=0.7, source=box)            # box
p.segment(x0="g", y0="q3", x1="g", y1="hi", source=box)                # whiskers
p.segment(x0="g", y0="q1", x1="g", y1="lo", source=box)
# median line and whisker caps need a left/right end: numeric synthetic coords
p.segment(x0="xl", y0="q2", x1="xr", y1="q2", source=box)              # xl/xr = centre -+ 0.35
p.scatter(x="g", y="y", source=outside)                                # outside values, own source
```

- `Whisker(base=, upper=, lower=, source=, dimension="height", upper_head=, lower_head=, level="underlay")` is an annotation [run: default heads `TeeHead(size=10)` in screen pixels, default level `underlay`]. It has line properties only, no hover, no selection, and its caps are sized in pixels, not in bar-width units. **Segments are the better fit for dash**: they hover (point and span hit-testing), their caps scale with the axis, and they share the box's source.
- Grouped boxes (over()/by groups side by side): use tuple-with-offset coordinates or numeric synthetic coordinates; compute in Python.
- Hover: attach `HoverTool(renderers=[box_renderer], tooltips=[median, quartiles, whisker ends, n])`. Tap/box select the box rows; outside values are a separate source with their own row identity (these can map one-to-one to data rows).
- Horizontal: swap to `hbar`/y-range.

**Violin.** Compute the kernel density per group in numpy (grid `g`, density `d`, scaled so the widest violin has half-width about 0.4), then a mirrored closed polygon:

```python
c = 0.5 + i                                   # synthetic centre of factor i
xs = np.r_[c - d, (c + d)[::-1]]; ys = np.r_[g, g[::-1]]
p.patch(xs, ys, fill_alpha=0.5)               # one Patch per group, or
p.patches(xs=[...], ys=[...], source=viol)    # one row per group (preferred: row = group)
```

`Patches` with one row per violin gives hover, tap, box and lasso selection per group and one source to update. `harea(y=g, x1=c-d, x2=c+d)` also works for a vertical violin (HArea fills between two x curves along y) [run with categorical-offset tuples; numeric centres recommended]. Add the inner box/median with `segment`/`scatter`.

**Ridgeline.** Categorical y range, each density drawn as a closed patch whose y values are `(category, scale*density)` tuples [doc, run]:

```python
p = figure(y_range=FactorRange(*cats, range_padding=0.12))
p.patch(x=np.r_[x[0], x, x[-1]], y=[(c, 0)] + [(c, float(v)) for v in dens*scale] + [(c, 0)])
```

Offsets above 1 overlap the next category (the look that defines a ridgeline); draw from the back row forward (reverse order) so nearer ridges cover farther ones. Tuples become nested lists in JSON, so large grids inflate the page; numeric coordinates (`0.5 + i + scale*dens`) are smaller and equivalent.

**Strip plot.** `scatter` on a categorical axis with `jitter(...)` or Python-computed offsets (section 1). Each point is a data row, so box and lasso selection and linked brushing work exactly as for twoway scatter.

**Confidence ellipse.** Two routes:

- `figure.ellipse(x, y, width, height, angle)` [run]: `width`/`height` are full axis lengths in data units by default (`width_units`, `height_units` may be `"screen"`), `angle` in radians anticlockwise. **Pitfall:** the rotation is applied in screen space, so with unequal x and y scales a rotated Ellipse glyph is not the image of the data-space ellipse [known]. Hit-test is point only.
- Parametric polygon (recommended): from the 2x2 covariance `S` and centre `m`, `pts = m + sqrt(c) * [cos t, sin t] @ L.T` with `L = cholesky(S)`, `c` = the chi-square (or F-based) quantile, `t` on 100 points; draw with `patches` (one row per group) or `line`. Exact under any axis scaling, log axes included.

**Update in place.** All of these are plain source replacements. The number of `Patch` renderers is fixed at build time; `Patches` rows can change freely.

**3.8 vs 3.9.** None found [run].

## 4. Wedge and AnnularWedge (pie, donut, radial bars)

**API** [run]

- `figure.wedge(x, y, radius, start_angle, end_angle, direction="anticlock", radius_units="data", start_angle_units="rad", end_angle_units="rad")`; `figure.annular_wedge(x, y, inner_radius, outer_radius, start_angle, end_angle, direction=...)`; `figure.annulus`, `figure.arc`. Angle units: `"rad"`, `"deg"`, `"grad"`, `"turn"`. Defaults verified: `direction="anticlock"`, radians, data-unit radius.
- Angles are measured anticlockwise from the positive x axis (3 o'clock). `direction` says which way the arc runs from start to end.
- Stata's pie starts at 12 o'clock and runs clockwise (`angle0(90)` default): `end = pi/2 - 2*pi*cumsum(frac)`, `start = [pi/2, end[:-1]]`, `direction="clock"` [run].
- `cumsum("angle", include_zero=True)` computes running angles in the browser; computing start/end in Python is simpler and testable.

**Sketch** [run on both]

```python
p = figure(width=300, height=300, x_range=(-1.2, 1.2), y_range=(-1.2, 1.2),
           match_aspect=True, toolbar_location=None)
p.axis.visible = False; p.grid.visible = False
p.wedge(0, 0, 1, start_angle="start", end_angle="end", direction="clock",
        fill_color="col", line_color="white", legend_field="lab", source=s)
p.text("lx", "ly", "txt", source=s, text_align="center", text_baseline="middle")
# lx = r*cos(mid), ly = r*sin(mid), mid = (start+end)/2; r = 0.6 inside, 1.1 outside
```

- Donut: `annular_wedge` with `inner_radius > 0`. Radial bars (Burtin style): `annular_wedge` with a fixed inner radius, `outer_radius` from the value (any transform, e.g. sqrt or log, done in Python), equal angular slots, plus `arc`/`annular_wedge` rings for group bands, `circle`-like reference rings drawn as `annulus` or `arc`, and `text` with `angle=` for labels.
- Exploded slices: shift each slice's centre: `x = e*cos(mid)`, `y = e*sin(mid)`.
- Labels: `LabelSet(x, y, text, source=)` (annotation, no hover) or `p.text` (glyph; hit-tests, can share the selection look). `Text` has `angle`, `x_offset`, `y_offset`, `text_align`, `text_baseline`, and background/border properties.

**Keeping it round.** The radius is converted to pixels through the x scale [known], so the slice is always a circle on screen, but the label coordinates and the frame only agree with it when one data unit is the same number of pixels both ways. Use fixed equal ranges with a square frame (`frame_width == frame_height`), or `match_aspect=True` with data ranges (it only acts on `DataRange1d`) [known]. With a legend or title beside the plot the frame is no longer square unless `frame_width`/`frame_height` are set; set those rather than `width`/`height`.

**Hover and selection.** Point hit-testing only: HoverTool and TapTool work per slice; box, lasso and poly select do nothing on wedges. Selection index = slice row.

**Legend.** `legend_field="lab"` (one entry per distinct value, follows the data) or explicit `LegendItem(label=, renderers=[r], index=i)`.

**Update in place.** Replace `source.data` (start, end, label positions, colours). The slice count may change.

**3.8 vs 3.9.** None found.

**Pitfalls.** A slice of exactly 2*pi may draw nothing or a hairline depending on float equality of start and end [known]; draw a one-slice pie as an `annulus`/`circle`. NaN in any of x, y, radius or the angles skips that slice [src]. Hatch fills exist (`hatch_pattern`) if Stata's pattern fills are ever wanted.

## 5. Scatterplot matrix

**API** [run]

- `bokeh.layouts.gridplot(children, *, sizing_mode=None, toolbar_location="above", ncols=None, width=None, height=None, toolbar_options=None, merge_tools=True)` returns a `GridPlot` (properties include `children`, `toolbar`, `toolbar_location`, `spacing`, `rows`, `cols`). `children` is a list of rows; `None` leaves a cell empty (Stata's `half`).
- Linked brushing: every panel's glyph uses the **same** `ColumnDataSource`; selection made in any panel shows in all, because selection lives on the source. Shared axes: assign the same range object down a column (`x_range`) and along a row (`y_range`).
- `merge_tools=True` gives one toolbar for the grid; `toolbar_options=dict(logo=None, autohide=True)`; `width`/`height` apply to every child.

```python
src = ColumnDataSource(data)                      # one row per observation
xr = {v: DataRange1d() for v in vars}; yr = {v: DataRange1d() for v in vars}
rows = [[figure(width=w, height=h, x_range=xr[xv], y_range=yr[yv],
                tools="box_select,lasso_select,tap,reset", min_border=2)
         for xv in vars] for yv in vars]
for i, yv in enumerate(vars):
    for j, xv in enumerate(vars):
        if i != j: rows[i][j].scatter(xv, yv, source=src, size=3)
grid = gridplot(rows, merge_tools=True, toolbar_location="above")
```

**Pitfalls.**

- A variable is on x in its column and on y in its row, so it needs two range objects (one per orientation); do not share one range between an x and a y axis.
- Stata puts the variable name in the diagonal cell and axes on alternating outer edges; that is `Label`/`Title` in an otherwise empty figure plus per-panel axis visibility, all by hand.
- Inner panels with hidden axes have a different frame size from edge panels unless `min_border_*` or `frame_width`/`frame_height` are fixed; fix the frame size.
- Selection glyph styling (`selection_*`, `nonselection_*`) is per renderer; set it on every panel.
- The existing dash by()-grid code is the nearest pattern; the matrix differs only in each cell reading different columns.

**Performance** [run]: Python build plus `json_item`: 16 panels 0.6 s, 64 panels 2.0 to 2.5 s, 144 panels 4.8 to 6.1 s; JSON 89 KB / 309 KB / 663 KB with 500 rows (the source is stored once). Browser cost is one canvas per panel and a full redraw of every panel on each selection change; no source for a hard limit; estimate: comfortable to about 8x8 with a few thousand rows, sluggish beyond 12x12 or about 20,000 rows per panel on canvas. `output_backend="webgl"` helps marker-heavy panels [known]. This is the type that most needs the "warn but draw" cap and a test-time allowance.

**3.8 vs 3.9.** Same signature and `GridPlot` properties [run].

## 6. Hex tiles

**API** [run, src]

- Glyph: `figure.hex_tile(q, r, size=1.0, orientation="pointytop", aspect_scale=1.0, scale=1.0, ...)`; `q`, `r` are axial coordinates; `size` is the centre-to-corner distance in data units; `orientation` `"pointytop"` or `"flattop"`; `scale` shrinks each tile around its centre (gaps); `aspect_scale` stretches for non-square data aspect.
- Binning helpers in `bokeh.util.hex`: `hexbin(x, y, size, orientation="pointytop", aspect_scale=1)`, `cartesian_to_axial(x, y, size, orientation, aspect_scale=1)`, `axial_to_cartesian(q, r, size, orientation, aspect_scale=1)`. The last two are the same in both versions and need numpy only.
- `figure.hexbin(x, y, size, orientation="pointytop", palette="Viridis256", line_color=None, fill_color=None, aspect_scale=1, **kw)` returns `(renderer, bins)`; the source columns are `q`, `r`, `c`; default fill is `linear_cmap("c", palette, 0, max(counts))`.

**Version difference (must be designed around).** 3.8: `hexbin` imports pandas and returns a DataFrame. 3.9: numpy only, returns `HexBinResult`. Portable binning for dash (also gives weights, means of a third variable, and the row lists needed for selection):

```python
from bokeh.util.hex import cartesian_to_axial
q, r = cartesian_to_axial(x, y, size, "pointytop", aspect_scale=a)
key = np.stack([q, r], axis=1)
uniq, inv, counts = np.unique(key, axis=0, return_inverse=True, return_counts=True)
# uniq[:,0], uniq[:,1] -> q, r columns; counts -> c; inv -> which hexagon each row fell in
src = ColumnDataSource(dict(q=uniq[:, 0], r=uniq[:, 1], c=counts))
cm = LinearColorMapper(palette=pal, low=0, high=int(counts.max()))
rr = p.hex_tile("q", "r", size=size, aspect_scale=a, source=src,
                fill_color=dict(field="c", transform=cm), line_color=None)
p.add_layout(rr.construct_color_bar(), "right")        # ColorBar tied to the mapper
```

**Aspect.** Hexagons are regular on screen only when the pixel-per-unit ratio matches `aspect_scale`. Either `match_aspect=True` (equal units; fine when x and y share units) or, for unrelated units (the usual Stata case), choose `size` in x units and set `aspect_scale = (x pixels per unit)/(y pixels per unit)` = `(frame_width/xspan)/(frame_height/yspan)`, with fixed ranges. With auto-ranging or zooming by one axis only, tiles go out of shape; wheel zoom on both axes keeps the ratio.

**Hover and selection.** HoverTool with `("count", "@c")`, `("(q,r)", "(@q, @r)")`; centre coordinates need columns computed with `axial_to_cartesian`. Tap and box select work; lasso/poly do not. Selection index = hexagon; map to rows through `inv`.

**Update in place.** Re-bin in Python, replace `source.data`, and reset the mapper's `high`.

**Pitfall.** HexTile takes no x/y, so `DataRange1d` auto-ranging relies on the glyph's own bounds [known: works], but hexagon centres are not available to other glyphs or tooltips without the conversion.

## 7. Networks

**API** [run, doc]

- `GraphRenderer(node_renderer=, edge_renderer=, layout_provider=, selection_policy=, inspection_policy=)`. Defaults: node glyph `Scatter`, edge glyph `MultiLine`, both policies `NodesOnly`.
- Node source must have column `index` (unique ids, numbers or strings); edge source must have `start` and `end` holding those ids. Any other columns are attributes for styling and hover.
- `StaticLayoutProvider(graph_layout={id: (x, y), ...})`. Edges are straight lines between node positions unless the edge source has `xs` and `ys` columns (one list per edge): then those paths are drawn; nothing checks that they meet the nodes [doc].
- Policies (`bokeh.models`): `NodesOnly`, `EdgesOnly`, `NodesAndLinkedEdges`, `EdgesAndLinkedNodes`, `NodesAndAdjacentNodes`.
- `figure.graph(node_source, edge_source, layout_provider, **kw)` adds a GraphRenderer; `layout_provider` must be a `LayoutProvider` instance, a plain dict is refused [run].
- `bokeh.plotting.from_networkx(G, layout_function_or_dict, **kw)` converts node and edge attributes to columns [run under 3.8/networkx 3.5; unavailable under 3.14 because networkx is absent].

**Sketch** [run on both]

```python
g = GraphRenderer()
g.node_renderer.data_source.data = dict(index=ids, size=sz, colour=col, lab=labs)
g.node_renderer.glyph = Scatter(size="size", fill_color="colour")
g.node_renderer.selection_glyph = Scatter(size="size", fill_color="orange")
g.node_renderer.hover_glyph = Scatter(size="size", fill_color="green")
g.edge_renderer.data_source.data = dict(start=a, end=b, w=width, colour=ecol)   # + xs, ys for curves
g.edge_renderer.glyph = MultiLine(line_width="w", line_color="colour", line_alpha=0.6)
g.edge_renderer.selection_glyph = MultiLine(line_width="w", line_color="orange")
g.edge_renderer.hover_glyph = MultiLine(line_width="w", line_color="green")
g.layout_provider = StaticLayoutProvider(graph_layout=dict(zip(ids, map(tuple, pos))))
g.selection_policy = NodesAndLinkedEdges(); g.inspection_policy = NodesAndLinkedEdges()
p = figure(tools="pan,wheel_zoom,tap,box_select,hover,reset"); p.renderers.append(g)
```

**Hover and selection.**

- The policy decides which source is hit. With a node policy the HoverTool's `@field` names read the **node** source; with `EdgesAndLinkedNodes` they read the **edge** source. One HoverTool cannot show node fields over nodes and edge fields over edges; two tools are not possible on one GraphRenderer either, since the policy is one per renderer [known]. Workaround used widely: keep the GraphRenderer for nodes and add a second, plain `multi_line` renderer (or a second GraphRenderer with an edge policy) for edge hover.
- Selected nodes are `node_renderer.data_source.selected.indices`; linked edges are selected on the edge source by the policy in the browser. Both sources are ordinary, so `js_on_change`/`on_change` and dash's linked-selection mapping apply (node row = a row of the node frame; edge row = a row of the edge data).
- Without `selection_glyph`/`hover_glyph`/`nonselection_glyph` set on **both** sub-renderers nothing visibly changes on select or hover.
- Edges are MultiLine: tap and hover work, box/lasso do not select edges directly (nodes are markers and do).

**Labels.** No label support in GraphRenderer. Put positions in a separate source and use `LabelSet` or `p.text(x, y, text)` with the layout's coordinates; update it with the layout.

**Curved edges.** Supply `xs`/`ys`. Quadratic Bezier per edge in numpy: control point `c = mid + k * perp(end - start)`, points `(1-t)^2 P0 + 2t(1-t) c + t^2 P1` for `t` in `linspace(0, 1, 20)`. Needed for parallel edges and for directed pairs in both directions. Arrowheads are not part of MultiLine: add a `scatter(marker="triangle", angle=)` source at edge ends (shortened by the node radius, which is in screen units, so the shortening is approximate unless node size is in data units), or `Arrow` annotations for small graphs.

**Layouts in numpy (verified to run under both interpreters).**

```python
def circular(n, r=1.0, start=math.pi/2):                 # first node at 12 o'clock, clockwise
    t = start - 2*np.pi*np.arange(n)/n
    return np.c_[r*np.cos(t), r*np.sin(t)]

def fruchterman_reingold(n, edges, iters=50, seed=1, k=None):
    rng = np.random.default_rng(seed); pos = rng.random((n, 2))
    A = np.zeros((n, n))
    for i, j in edges: A[i, j] = A[j, i] = 1            # weights go here
    k = k or math.sqrt(1.0/n); t = 0.1; dt = t/(iters + 1)
    for _ in range(iters):
        d = pos[:, None, :] - pos[None, :, :]
        dist = np.sqrt((d**2).sum(-1)); np.clip(dist, 0.01, None, out=dist)
        disp = (d * ((k*k/dist**2) - A*dist/k)[..., None]).sum(1)   # repulsion - attraction
        ln = np.sqrt((disp**2).sum(1)); ln = np.where(ln < 0.01, 0.1, ln)
        pos += disp * t / ln[:, None]; t -= dt            # step capped by temperature, linear cooling
    pos -= pos.mean(0); m = np.abs(pos).max()
    return pos/m if m > 0 else pos
```

This is the dense O(n^2) per iteration form (the same scheme networkx's `spring_layout` uses below 500 nodes): memory `n*n*2` doubles, fine to about 2,000 nodes; beyond that a grid or Barnes-Hut approximation, or networkx/scipy sparse, is needed. A fixed seed makes it reproducible for tests. Other cheap layouts: grid, random (seeded), bipartite/shell (concentric circles), user-supplied x/y variables.

**Update in place.** Replace node source data, edge source data and `layout_provider.graph_layout` (assign a new dict) in one callback. Ids present in edges but absent from the layout draw nothing.

**3.8 vs 3.9.** Model properties identical; only import paths inside Bokeh differ [src diff].

**Pitfalls.** JSON turns integer dict keys of `graph_layout` into the serialised map form; mixing `1` and `"1"` between `index`, `start/end` and the layout breaks lookups silently: use one type throughout (strings are safest for Stata value labels). Self-loops draw as a zero-length line (invisible) unless a loop path is supplied in `xs/ys`. Node size is in screen pixels by default, so it does not grow on zoom.

## 8. Maps

**Polygons.**

- `figure.patches(xs, ys)`: one polygon per row; a NaN inside a row's list separates parts [known], but holes are not supported (a hole ring is just filled).
- `figure.multi_polygons(xs, ys)`: nesting is rows -> polygons -> rings -> coordinates; the first ring of each polygon is the exterior, later rings are holes [run]:

```python
xs = [ [ [ext_x, hole_x] ],               # row 0: one polygon with a hole
       [ [ext1_x], [ext2_x] ] ]           # row 1: two parts, no holes
p.multi_polygons("xs", "ys", source=src, line_color="white",
                 fill_color=dict(field="v", transform=LinearColorMapper(palette=pal, low=lo, high=hi)))
```

- `_shp.dta` from `spshape2dta` is long form: `_ID`, `_X`, `_Y` with a missing-value row before each ring. Split on missing rows into rings, group rings by `_ID`. The file does not say which ring is a hole: classify by signed area (shapefile exteriors are clockwise, holes anticlockwise [known]) and assign each hole to the exterior that contains it. One source row per `_ID` then matches a row of the attribute data, which is what hover, selection and choropleth colours need.
- Hit-testing: point (with holes respected), box and lasso/poly for both glyphs.

**Colour mapping.**

- Continuous: `LinearColorMapper(palette, low, high, nan_color=)`, `LogColorMapper`, `EqHistColorMapper`; `renderer.construct_color_bar()` builds the matching `ColorBar` [run].
- Classes (quantiles, grmap's `clmethod`): compute the class of each area in Python and either store the colour in a column (simplest, `legend_field` on a label column for the key) or `CategoricalColorMapper(factors=[...class labels...], palette=[...])` on a string column. A stepped continuous bar is not what grmap draws; its key is a legend of class ranges.

**Web Mercator.** Tiles require EPSG:3857 metres on both axes [run]:

```python
def lonlat_to_mercator(lon, lat):
    R = 6378137.0; lat = np.clip(lat, -85.0511, 85.0511)
    return R*np.radians(lon), R*np.log(np.tan(np.pi/4 + np.radians(lat)/2))
```

`figure(x_axis_type="mercator", y_axis_type="mercator")` keeps a `LinearScale` and swaps in `MercatorAxis` (`MercatorTicker`, `MercatorTickFormatter`) so tick labels read as degrees [run]. Without tiles there is no need to project: draw the shape file's own coordinates with `match_aspect=True` (grmap draws planar coordinates as given).

**Tiles.**

- `figure.add_tile(tile_source, retina=False, **renderer_kw)`; accepts a `TileSource`, an `xyzservices.TileProvider`, or a string looked up with `xyzservices.providers.query_name` (case and punctuation insensitive: `"CartoDB Positron"`, `"cartodb.positron"`, `"CARTODBPOSITRON"` all resolve; aliases `"osm"`, `"esri_imagery"`, `"stamen ..."` -> Stadia) [run, src]. It builds `WMTSTileSource(url, attribution, min_zoom, max_zoom)` and a `TileRenderer` at level `image` (under glyphs) with properties `alpha`, `smoothing`, `render_parents`, `visible`.
- Attribution: the provider's HTML attribution is copied to `tile_source.attribution` and BokehJS draws it in the plot's lower right corner automatically [known]; nothing extra is needed, and it must not be blanked.
- xyzservices is a hard dependency of Bokeh, present in both installs: 878 providers (742 without a token flag) in 2025.4.0, 890 (788) in 2025.11.0. These resolve identically in both, with `requires_token()` False [run]: `OpenStreetMap.Mapnik` (max zoom 19), `OpenStreetMap.HOT`, `OpenStreetMap.DE`, `OpenStreetMap.France`, `CartoDB.Positron`, `CartoDB.PositronNoLabels`, `CartoDB.DarkMatter`, `CartoDB.Voyager` (20), `Esri.WorldImagery`, `Esri.WorldStreetMap`, `Esri.WorldTopoMap`, `Esri.WorldGrayCanvas` (16), `OpenTopoMap` (17), `USGS.USTopo`, `USGS.USImagery` (20), `NASAGIBS.BlueMarble` (8), `CyclOSM`. `Stamen.*` no longer exists as a group. `Stadia.Stamen*` reports no token but Stadia requires an account or registered domain for hosted pages [known]: leave it off the list.
- "No account needed" is not "no conditions": OpenStreetMap's own tile servers have a usage policy that discourages heavy or bulk use and asks for a valid Referer/identification [known]; a saved page opened from `file://` sends no Referer and may be refused by `tile.openstreetmap.org`. CartoDB basemaps are the safer first suggestion; not verified in a browser here.
- For a short fixed list, dash can hard-code URL and attribution per name instead of depending on what a given xyzservices release contains (provider tables change between releases).
- Offline: the page still opens; shapes, points and the credit line draw; tile requests fail quietly leaving the plot background [known, not tested]. Standalone pages with inline resources stay self-contained except for the tile requests, which go straight from the reader's browser to the map service.
- Tiles force Mercator on the whole figure, lock nothing by themselves: set `match_aspect=True` and give explicit ranges in metres; `WMTSTileSource.wrap_around=True` repeats the world horizontally.

**ScaleBar.** `ScaleBar(range=p.x_range, unit="m", dimensional=MetricLength(), orientation="horizontal", location="bottom_left", bar_length=0.2, ...)`, added with `p.add_layout`. Present in both 3.8 and 3.9 with the same properties apart from 3.9's outline widths [run]. Dimensional models present in both: `Metric`, `MetricLength`, `ImperialLength`, `Angular`, `ReciprocalMetric`, `ReciprocalMetricLength` (plus `CustomDimensional` [known]). **Pitfall:** on a Web Mercator axis one axis metre is `cos(latitude)` ground metres, so a ScaleBar read straight off the x range overstates distances away from the equator (by 2x at 60 degrees). Either document it as "at the equator", or omit the scale bar on tiled maps, or give the bar a range in true metres (a hidden extra x range scaled by `cos(mid latitude)`, kept in step by a CustomJS on the main range). For unprojected shape files in degrees a length scale bar is not meaningful; `Angular` is available.

**Update in place.** Replace the polygon source's value/colour columns (geometry can stay), update the mapper's `low`/`high`. Geometry columns are large and `source.data = {...}` resends everything, coordinates included; on a served page keep the geometry in the source and change only the value column, with `source.patch({"v": [(slice(n), new)]})` or `source.data["v"] = new` [known].

**3.8 vs 3.9.** `add_tile`, tile models, MultiPolygons identical [src diff: imports only]. 3.9 adds Cartopy-based figure methods; not usable. `bokeh.tile_providers` (the old `get_provider`) does not exist in either install.

## 9. Composites

**Treemap.** `Quad` (preferred; see `Block` note) or `Block(x, y, width, height)` with `border_radius` available on both [run]. Squarified layout (Bruls, Huizing, van Wijk), numpy-free, verified to tile exactly (areas sum to the rectangle) [run]:

```
squarify(values sorted descending, x, y, w, h):
    scale every value so the values sum to w*h (areas)
    row = []; i = 0
    while i < len(areas):
        side = min(w, h)                      # the row is laid along the shorter side
        a = areas[i]
        if row is empty or worst(row + [a], side) <= worst(row, side):
            append a to row; i += 1           # adding it keeps or improves the worst aspect ratio
        else:
            x, y, w, h = layout(row, x, y, w, h); row = []     # freeze the row, recurse on the rest
    if row: layout(row, x, y, w, h)

worst(row, side):  s = sum(row)
    return max over a in row of max(side*side*a/(s*s), s*s/(side*side*a))

layout(row, x, y, w, h):  s = sum(row)
    if w >= h:   strip width cw = s/h; stack the row's rectangles upward: each (x, yy, cw, a/cw); yy += a/cw
                 return (x + cw, y, w - cw, h)
    else:        strip height ch = s/w; lay them left to right: each (xx, y, a/ch, ch); xx += a/ch
                 return (x, y + ch, w, h - ch)
```

Zero and negative values must be dropped first. Nested treemaps: squarify the groups, then squarify each group's members inside the group's rectangle (inset by a padding and a header strip). Labels: `text` at each rectangle's corner/centre; Bokeh does not clip or wrap text to a rectangle, so hide labels whose rectangle is too small (compute in Python from data-to-pixel ratio; it will not adapt on zoom). Hover/tap/box select per rectangle.

**Waterfall.** One `quad`/`vbar` per step with `bottom = running total before`, `top = running total after`, colour by sign, total bars from zero, plus `segment` connectors from each bar's end to the next bar's start. Categorical x. All arithmetic in Python.

**Candlestick / OHLC.** [run] `segment(x, high, x, low)` for the wick and `vbar(x, width, open, close)` for the body, colour by `close >= open`. On a datetime axis `width` is in milliseconds (half a day = `12*3600*1000`). OHLC bars: three segments per row (high-low, open tick to the left, close tick to the right). **Pitfall:** a datetime axis leaves gaps for weekends; the gallery's fix is an integer index axis with `major_label_overrides` or a custom tick formatter mapping index to date. One source row per period: hover and selection are per period.

**Parallel coordinates.** [run]

```python
# rescale each variable to 0..1 in Python: z = (v - min)/(max - min)
p = figure(x_range=(-0.5, k - 0.5), y_range=(0, 1))
r = p.multi_line(xs=[list(range(k))]*n, ys=Z.tolist(), line_alpha=0.4, source=src)   # one row per observation
p.xaxis.ticker = FixedTicker(ticks=list(range(k))); p.xaxis.major_label_overrides = {i: name_i}
p.yaxis.visible = False
for i in range(k):                                    # one real-valued axis per variable
    p.extra_y_ranges[f"v{i}"] = Range1d(lo_i, hi_i)
    p.add_layout(LinearAxis(y_range_name=f"v{i}", fixed_location=i), "center")
```

Rows are observations, so linked selection maps one-to-one, but MultiLine hit-tests point and span only: **tap and hover work, box/lasso/poly select do not select lines.** The gallery's parallel-plot example gets axis brushing from a custom TypeScript tool, which dash cannot ship simply. Workable selection without custom JS: add an invisible `scatter` renderer with one row per (observation, axis) vertex; box/lasso on those, then a `CustomJS`/server callback turns selected vertices into selected observations on the line source. Categorical variables need an integer coding and tick overrides. NaN in a row breaks that line at the gap [known].

**Streamgraph.** Section 2 (stacked `varea` with a computed baseline).

**Radial (Burtin) bars.** Section 4 (`annular_wedge` + `arc`/`annulus` rings + rotated `text`); axis and grid are hidden and re-drawn by hand as rings and radial `segment`s; the value scale and its ring labels are computed in Python.

**3.8 vs 3.9.** `Block` rendering with reversed axes was fixed in 3.9 [doc]; otherwise none.

## 10. Interaction tools

All exist in both versions with identical property lists [run].

| Tool | Key properties | Standalone page | Served page |
| --- | --- | --- | --- |
| `RangeTool` | `x_range`, `y_range`, `x_interaction`, `y_interaction`, `overlay` (BoxAnnotation), `start_gesture` | Works with no callbacks: it edits the target plot's Range1d in the browser | Same; range changes also sync to Python (`on_change("start")`) |
| `CrosshairTool` | `dimensions`, `line_color/alpha/width`, `overlay` (one Span or a `(width Span, height Span)` pair), `toggleable` | Works | Works; purely client-side |
| `TapTool` | `behavior` (`"select"` default, or `"inspect"`), `gesture` (`"tap"`/`"doubletap"`), `mode` (default `"toggle"`), `modifiers`, `callback`, `renderers` | Selection plus `CustomJS`/`OpenURL` | Selection syncs to `source.selected`; Python `on_change("indices")` |
| `PolySelectTool` | `mode`, `overlay` (PolyAnnotation), `persistent`, `continuous`, `greedy`, `renderers` | Works | Works; indices sync |
| `ScaleBar` (annotation) | section 8 | Works | Works |
| Play button | no built-in player | `Toggle`/`Button` + `CustomJS` with `setInterval` on a `Slider` | `curdoc().add_periodic_callback` |

- **RangeTool** (overview + detail): the detail plot must have an explicit `Range1d` (or a range with set start/end) for the tool to drive; put the tool on the overview plot: `overview.add_tools(RangeTool(x_range=detail.x_range))`; style `tool.overlay.fill_color/fill_alpha`. Both plots must be in the same document/root. Y-only or 2-D selection by passing `y_range`. `start_gesture` (`"none"` default, `"pan"`, `"tap"`) lets the user draw a new box [run: property present in both].
- **CrosshairTool**, linked across plots: create `w = Span(dimension="width")`, `h = Span(dimension="height")` once and pass `CrosshairTool(overlay=[w, h])` to every plot [run]. They then show at the same data coordinates on all, which is only meaningful when the plots share axis units.
- **TapTool**: `TapTool(callback=OpenURL(url="https://.../@col", same_tab=False))` substitutes the tapped row's columns (`@col`) into the URL [known]; a `CustomJS` callback gets `cb_data.source` (the tapped renderer's source, with `selected.indices`) in select mode. For click-to-highlight elsewhere, listen on the source instead: `src.selected.js_on_change("indices", CustomJS(...))` (standalone) or `src.selected.on_change("indices", fn)` (served); this catches tap, box, lasso and poly alike. `p.js_on_event("tap", ...)` gives the data coordinates of any click, hit or not. Tapping empty space clears the selection.
- **PolySelectTool**: click to add vertices, double-click to close [known]. Only Scatter-type markers, Patches and MultiPolygons respond (section 0 table).
- **Animation.** Standalone:

```python
play = Toggle(label="Play")
play.js_on_change("active", CustomJS(args=dict(sl=slider), code="""
  if (cb_obj.active) { cb_obj._t = setInterval(() => {
      sl.value = sl.value >= sl.end ? sl.start : sl.value + sl.step }, 500) }
  else { clearInterval(cb_obj._t) }"""))
```

  Setting `sl.value` fires the slider's own `js_on_change("value")` callbacks, so whatever filtering dash already hangs on a slider is reused; every frame's data must already be in the page (or be a `CDSView` filter over one source). Served: `cb = curdoc().add_periodic_callback(step, 500)` / `curdoc().remove_periodic_callback(cb)` from a Button's `on_click`; the callback sets `slider.value`. A served page can also use the standalone CustomJS form, which then round-trips each value to Python. `Slider` has `value` and `value_throttled`; a callback bound to `value_throttled` does not fire when `value` is set from JS [known], so animation must target what the filter listens to.
- New events available in both: `Tap`, `DoubleTap`, `Press`, `SelectionGeometry`, `RangesUpdate`, `LegendItemClick`, `AxisClick`, `MouseMove`, `Reset` [run].
- Notebook inline output behaves as a standalone page (no Python callbacks) unless it is embedded as a server app.

## 11. Styling hooks for following a Stata scheme

Property families (each expands to `_color`, `_alpha`, and for lines `_width`, `_dash`, `_cap`, `_join`; for text `_font`, `_font_size`, `_font_style`, `_color`, `_alpha`, `_align`, `_baseline`, `_line_height`, `_outline_color`):

| Object | Families |
| --- | --- |
| VBar, HBar, Quad, Block, Wedge, AnnularWedge, Annulus, Ellipse, HexTile, Patch, Patches, MultiPolygons | `line_*`, `fill_*`, `hatch_*` (pattern, color, alpha, scale, weight); Block/Quad/bars also `border_radius` |
| VArea, HArea | `fill_*`, `hatch_*` only (no outline: draw edges with `line`) |
| MultiLine, Segment, Arc, Bezier, Line | `line_*` |
| Scatter | `marker`, `size`, `angle`, `line_*`, `fill_*`, `hatch_*` |
| Text glyph, LabelSet, Label | `text_*`, `angle`, `x_offset`, `y_offset`, `background_fill_*`, `border_line_*` (LabelSet/Label also `background_hatch_*`) |
| Whisker | `line_*`, `upper_head`/`lower_head` (ArrowHead models with own `line_*`, `size`), `level` |
| CategoricalAxis | all axis families plus `group_text_*`, `subgroup_text_*`, `separator_line_*`, `group_label_orientation`, `subgroup_label_orientation` |
| ColorBar | `title_text_*`, `major_label_text_*`, `bar_line_*`, `border_line_*`, `background_fill_*`, tick lines, `width`, `height`, `padding` |
| ScaleBar | `bar_line_*`, `label_text_*`, `title_text_*`, `border_line_*`, `background_fill_*`, `padding`, `margin`, `location`, `anchor` |
| RangeTool/Box/Poly select overlay | `overlay.fill_*`, `overlay.line_*`, `overlay.hatch_*` |
| CrosshairTool | `line_color`, `line_alpha`, `line_width`, or full Span `line_*` through `overlay` |
| TileRenderer | `alpha`, `smoothing` |
| Legend | `label_text_*`, `title_text_*`, `border_line_*`, `background_fill_*`, `glyph_width/height`, `spacing`, `padding`, `orientation`, `ncols`/`nrows` |
| GraphRenderer | none of its own: style `node_renderer.glyph`, `edge_renderer.glyph` and their `selection_glyph`, `nonselection_glyph`, `hover_glyph`, `muted_glyph` |

- Every glyph renderer takes `selection_glyph`, `nonselection_glyph`, `hover_glyph`, `muted_glyph` (or the `selection_*`, `nonselection_*`, `hover_*` keyword prefixes on figure methods), so the existing dash selection look can be applied to bars, slices, hexagons and polygons unchanged.
- Palettes are plain lists of CSS colours; scheme colours feed `factor_cmap`, `CategoricalColorMapper`, `LinearColorMapper(palette=[...])` directly. A colour ramp between two scheme colours must be interpolated by dash (Bokeh has `bokeh.palettes.interp_palette(palette, n)` [known]).
- A Bokeh `Theme` can set defaults by model name, but dash already styles explicitly; the new types need no theme mechanism beyond what exists.
- 3.9-only properties to avoid: every `*text_outline_width`.

## 12. Size and performance

No published hard limits were found for these glyphs; Bokeh's guidance is general (canvas output is comfortable to some tens of thousands of simple glyphs; WebGL accelerates markers, lines and a few fixed shapes; `lod_threshold` defaults to 2000 points per renderer [src `models/plots.py`], after which the level-of-detail decimation applies during pan/zoom). The figures below are **estimates with no source**, to be replaced by the "measured cap" each work package is required to establish:

| Object | Estimate of a comfortable ceiling (canvas) | Why |
| --- | --- | --- |
| Wedges / annular wedges | 1,000 to 2,000 | one arc path per slice; point hit-testing is a linear scan; labels and legend become unreadable far sooner (about 30 slices) |
| Bars (VBar/HBar/Quad) | 5,000 to 10,000 | rectangles are cheap; spatially indexed |
| Patches / MultiPolygons | limited by vertices, not rows: about 200,000 to 500,000 vertices total | JSON size (about 20 bytes per coordinate as text arrays; binary when numpy arrays are flat, but nested ragged lists serialise as text), redraw on every pan/zoom, point-in-polygon hover. Simplify shapes (Douglas-Peucker) before drawing detailed boundaries |
| Graph edges (MultiLine) | 5,000 to 10,000 straight; a quarter of that with 20-point curves | every edge is a path; hover scans all segments; force layout in numpy is O(n^2) per iteration in nodes |
| Graph nodes | 5,000 (dense numpy layout), drawing itself fine to 20,000 | layout cost dominates |
| Hex tiles | 10,000 to 20,000 | six-vertex polygons, indexed; the number of tiles, not of observations, matters (binning 1,000,000 rows in numpy is fast) |
| gridplot panels | 64 easily, 144 slow to build (5 to 6 s in Python [run]) and slow to redraw on linked selection | each panel is its own canvas and plot view |
| Tile maps | not glyph-limited | network latency; one image per tile |

Other measured or source-based points:

- JSON for a 144-panel matrix with 500 rows: 663 KB [run]; the shared source is stored once, the cost is models (about 4.6 KB per panel).
- Nested Python lists (MultiPolygons, MultiLine `xs`/`ys`, categorical tuples) serialise as JSON text, not binary buffers; flat numpy columns serialise compactly [known]. Geometry dominates page size for maps; coordinates rounded to the pixel precision needed (e.g. 5 significant decimals in degrees) cut it materially.
- 3.9 release notes list "Enhance performance related to large datasets" and "Reduced compression level of binary data to improve performance" [doc]; expect 3.8 to be the slower of the two on big served updates. Not measured.

## 13. Verified 3.8 vs 3.9 differences (complete list from this research)

1. `bokeh.util.hex.hexbin` / `figure.hexbin`: return type (DataFrame vs `HexBinResult`) and pandas requirement (3.8 only) [run, src].
2. 3.9 adds `text_outline_width` family on Text, Label, LabelSet, Title, Legend, ColorBar, ScaleBar, axes, TeX/MathML glyphs [run].
3. 3.9 adds `Step.pad_before`, `Step.pad_after` [run].
4. 3.9 adds the `Markdown` widget and Cartopy figure methods (`coastlines`, `borders`, `land`, `ocean`, `lakes`, `rivers`, `states`, `provinces`, `projection_boundary`) [run].
5. 3.9 fixes `Block` on reversed axes and FactorRange explicit `bounds` on first render [doc only].
6. 3.9 no longer requires pandas; supports pandas 3 and Python 3.14 [doc].
7. 3.9 makes `Tabs` layout linking off by default [doc] (relevant to dash's tabs, not to the new types).
8. Bundled xyzservices differs by install (2025.4.0 vs 2025.11.0: 878 vs 890 providers); the providers named in section 8 are the same in both [run].
9. networkx: present under the 3.8 interpreter, absent under the 3.9 one (an environment difference, not a Bokeh one) [run].
10. No differences in: FactorRange, dodge/jitter/factor_cmap signatures, stack helpers, Whisker, Ellipse, Wedge/AnnularWedge, GridPlot/gridplot, HexTile, GraphRenderer and policies, StaticLayoutProvider, MultiPolygons/Patches, tile models and `add_tile`, ScaleBar (other than item 2), RangeTool, CrosshairTool, TapTool, PolySelectTool, HoverTool, Selection, events, hit-testing methods [run, src].

## 14. Needs an extra package?

- Nothing in sections 1 to 12 strictly needs a package beyond Bokeh, numpy and xyzservices (a Bokeh dependency).
- `from_networkx` and networkx layouts need networkx (present only under Stata's Python here). Circular and Fruchterman-Reingold layouts are given in numpy; other layouts (Kamada-Kawai, spectral, planar, hierarchical/dendrogram-like) would need networkx or scipy or new code.
- Kernel densities (violin, ridgeline): numpy suffices for a Gaussian or Epanechnikov kernel on a grid; scipy is installed in both interpreters (1.16.3, 1.17.1) but is not a Bokeh dependency.
- 3.8's own `hexbin` needs pandas; avoided by binning in numpy.
- Parallel-coordinates axis brushing as in the Bokeh gallery needs a custom BokehJS extension (TypeScript compiled at build time); the vertex-scatter workaround avoids it.
- Map projections other than Web Mercator would need pyproj/Cartopy; not needed for `_shp.dta` drawn as given.

## 15. Gaps (not examined or not verified)

- Nothing was rendered in a browser: appearance, tool feel, offline tile behaviour, OpenStreetMap's handling of pages opened from disk, and all performance ceilings in section 12 are unverified.
- Whether `Patches`/`MultiPolygons` accept categorical tuples inside nested lists: not examined (numeric synthetic coordinates recommended instead).
- Whether `Whisker.base` accepts a `dodge` transform: not examined (segments recommended).
- The docs.bokeh.org pages for pie/wedge, hex, stats, geo, hierarchical, timeseries and the gallery examples were not fetched (time); the categorical topic, the graph topic and the release-notes page were. The versioned 3.9.0 release URL returned 404; the combined releases page was read for 3.9.0 and 3.8.0 only (first 100,000 characters).
- `bokeh_sampledata` is not installed, so no bundled example was run as shipped.
- WebGL support per new glyph, hatch rendering cost, and `CDSView` filtering on GraphRenderer sub-renderers: not examined.
- Inline notebook output of tile maps and of `gridplot` with a merged toolbar: not examined.
- Exact arguments passed to a `TapTool` CustomJS callback (`cb_data` contents) are from general knowledge, not re-read in the source.
