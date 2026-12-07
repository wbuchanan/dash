"""dash_render_graph.py -- a part of dash's renderer: the graph families (graph bar, hbar, graph dot): their table of plot types and what only they use.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.

WP-52; the twoway types' tables are in dash_render_core.py.
"""
from __future__ import annotations


def _dash_family_dispatch(mapper):
    """The graph families' table of plot types: a new dict of internal key
    to bound ``GlyphMapper`` method.

    The keys are the families' internal keys (``gbar``, ``ghbar`` and
    ``gdot`` in WP-52).  No key may be a name ``_dash_plot_type_names()``
    returns: those are twoway's types.  A value is read as a plain
    attribute of *mapper* (``mapper.map_gbar``), so a probe object works
    here as it does for ``_dash_glyph_dispatch``.  ``_dash_add_glyph``
    reads this table only after twoway's tables hold no such type.
    """
    return {k: getattr(mapper, "map_" + k) for k in GlyphMapper._SHAPE_ROWS}


def _dash_agg_shapes(frame, spec):
    """The shapes of one aggregated layer and its category axis (WP-52
    SE-1): the page's ``dash_agg_shapes`` over *frame* (a mapping of
    column name to values: every variable *spec* names, and the row-id
    column ``spec["row_id"]``, ``_ROW_ID_COLUMN`` by default) for *spec*
    (``kind``, ``stats``, ``over``, ``flags``, ``weights`` and the page
    function's optional keys).  Returns ``(shapes, axis)``: a dict of
    equal-length lists, one row per shape, ready for a
    ``ColumnDataSource``, and the axis description ``_dash_cat_axis``
    draws.  No rule is held here: the statistics, groups, order and
    places are the page function's, which a saved page runs again after a
    filter move.  Python reads the columns (numbers as floats, texts with
    "" for a missing one), sends the row ids as positions and puts the
    ids, and the whole numbers the engine returns as floats, back.
    """
    spec = dict(spec)
    P = spec.setdefault("prefix", _DASH_RP) + "_"
    rid = spec.setdefault("row_id", _ROW_ID_COLUMN)
    cols, ids = {}, None
    for name in frame:
        values = frame[name]
        if name == rid:
            ids = list(values)
            cols[name] = np.arange(len(ids), dtype=float)
        elif pd.api.types.is_numeric_dtype(np.asarray(values).dtype):
            cols[name] = np.asarray(values, dtype=float)
        else:
            cols[name] = ["" if v is None or v != v else str(v)
                          for v in values]
    if ids is not None and spec.get("rows") is not None:
        at = {v: float(i) for i, v in enumerate(ids)}
        spec["rows"] = [at[v] for v in spec["rows"] if v in at]
    out = _dash_js("dash_agg_shapes", cols, spec)
    shapes, axis = out["shapes"], out["axis"]
    for c in ("n", "slot", "series"):
        shapes[P + c] = [int(v) for v in shapes[P + c]]
    shapes[P + "members"] = [
        [int(i) if ids is None else ids[int(i)] for i in m]
        for m in shapes[P + "members"]]
    axis["slots"] = int(axis["slots"])
    return shapes, axis


def _dash_shapes_keep(shapes, axis, prefix):
    """What a recount keeps of the build's shapes (D-52-05.h): ``{"axis":
    axis, "slots": {...}}``, the columns that place and label each shape
    (key, slot, series, pos, lo, hi, the group labels, the series label
    and the statistic's name) and no value or member."""
    P = prefix + "_"
    return {"axis": axis,
            "slots": {P + c: list(shapes[P + c])
                      for c in ("key", "slot", "series", "pos", "lo", "hi",
                                "g1", "g2", "g3", "yvar", "stat")}}


#: The fills a shape layer cycles through when its look names none
#: (s2color's first five; 52-06 hands the scheme's own in ``look``).
_DASH_SHAPE_FILLS = ("#1a476f", "#90353b", "#55752f", "#e37e00", "#6e8e84")
#: A shape's fill by its series: the page keeps the colour when a recount
#: rewrites the source, since no colour is a column.
_DASH_SHAPE_COLOR_JS = (
    "return colors[Math.round(x) % colors.length]",
    "return Array.from(xs, s => colors[Math.round(s) % colors.length])")


def _dash_cat_axis(fig, axis, look=None):
    """Draw the category axis *axis* describes (``_dash_agg_shapes``) on
    *fig* (WP-52 SE-2, PD-52.8): a numeric axis with labels at computed
    places.  The category dimension is x, or y when ``axis["orient"]`` is
    ``"h"``, where the range runs downward so that the first category is
    on top.  The figure's own axis carries the innermost level's labels
    (a ``FixedTicker`` with label overrides, the route ``xlabel(...,
    valuelabel)`` takes); each further level gets one more ``LinearAxis``
    on the same side, with no line and no tick marks.  The category grid
    is off and the innermost labels carry no tick mark unless
    ``look["ticks"]``.  *look* may also hold ``label_size``,
    ``label_color``, ``label_angle`` and ``standoff``.  Returns the axis
    models, innermost first.
    """
    from bokeh.models import FixedTicker, LinearAxis, Range1d
    look = look or {}
    horiz = axis.get("orient") == "h"
    lo, hi = (float(v) for v in axis["range"])
    rng = Range1d(start=hi, end=lo) if horiz else Range1d(start=lo, end=hi)
    if horiz:
        fig.y_range = rng
        main, grid, side = fig.yaxis[0], fig.ygrid, "left"
    else:
        fig.x_range = rng
        main, grid, side = fig.xaxis[0], fig.xgrid, "below"
    grid.grid_line_color = None
    levels = list(axis.get("levels") or [])
    out = []
    for at, lv in enumerate(levels or [{"ticks": [], "labels": []}]):
        ticks = [float(v) for v in lv["ticks"]]
        model = main if at == 0 else LinearAxis()
        model.ticker = FixedTicker(ticks=ticks)
        model.major_label_overrides = {
            t: str(s) for t, s in zip(ticks, lv["labels"])}
        model.minor_tick_line_color = None
        if at or not look.get("ticks"):
            model.major_tick_line_color = None
        if at:
            model.axis_line_color = None
            if horiz:
                model.y_range_name = main.y_range_name
            else:
                model.x_range_name = main.x_range_name
            fig.add_layout(model, side)
        for key, prop in (("label_size", "major_label_text_font_size"),
                          ("label_color", "major_label_text_color"),
                          ("label_angle", "major_label_orientation"),
                          ("standoff", "major_label_standoff")):
            if look.get(key) is not None:
                setattr(model, prop, look[key])
        model.tags = list(model.tags or []) + ["dash_cat_axis"]
        out.append(model)
    return out


def _dash_shape_hover(axis, spec):
    """A shape layer's default tooltip rows (WP-52 SE-3, M11), as
    ``[(label, field)]``: one row per over level, outermost first, titled
    with the level's title; the series when several are drawn; the
    statistic with its name and the value as the page wrote it
    (``P_text``, so the tooltip after a filter move reads as at the
    build); and the rows behind it.  One statistic names its row; several
    get a ``statistic`` row and a ``value`` row, since a tooltip's label
    is fixed text."""
    P = spec.get("prefix", _DASH_RP) + "_"
    rows = [(str(lv.get("title") or lv.get("var") or ""),
             "@{%sg%d}" % (P, k + 1))
            for k, lv in reversed(list(enumerate(axis.get("levels") or [])))]
    series = axis.get("series") or {}
    if len(series.get("labels") or []) > 1:
        rows.append((str(series.get("title") or "variable"),
                     "@{%syvar}" % P))
    if axis.get("value_title"):
        rows.append((str(axis["value_title"]), "@{%stext}" % P))
    else:
        rows.append(("statistic", "@{%sstat}" % P))
        rows.append(("value", "@{%stext}" % P))
    rows.append(("rows", "@{%sn}" % P))
    return rows


def _dash_shape_table(shapes, axis, spec):
    """What the ``table`` option lists for a shape layer (WP-52 SE-3,
    M11): ``(columns, rows)``.  *columns* is ``[(field, title)]`` over the
    shape source's own columns -- one per over level, outermost first,
    the series when several are drawn, ``statistic``, ``value`` and
    ``rows`` -- and *rows* the positions of the drawn shapes (a finite
    value), in slot order then series order."""
    P = spec.get("prefix", _DASH_RP) + "_"
    cols = [(P + "g%d" % (k + 1), str(lv.get("title") or lv.get("var") or ""))
            for k, lv in reversed(list(enumerate(axis.get("levels") or [])))]
    series = axis.get("series") or {}
    if len(series.get("labels") or []) > 1:
        cols.append((P + "yvar", str(series.get("title") or "variable")))
    cols += [(P + "stat", "statistic"), (P + "text", "value"),
             (P + "n", "rows")]
    rows = [i for i, v in enumerate(shapes[P + "value"]) if v == v]
    rows.sort(key=lambda i: (shapes[P + "slot"][i], shapes[P + "series"][i]))
    return cols, rows


def _dash_shape_select_callback(shapes, raw):
    """The callback that draws selected the shapes holding a selected row
    (WP-52 SE-4, P4-4): on a change of *raw*'s selection (the layer's row
    source), *shapes*' selection becomes the page's
    ``dash_shape_picks`` of it, written only when it differs."""
    from bokeh.models import CustomJS
    return CustomJS(
        args={"shapes": shapes, "raw": raw, "ROW_ID": _ROW_ID_COLUMN,
              "MEMBERS": _DASH_RP + "_members"},
        code=_dash_js_guarded(
            _DASH_SHAPE_PICKS_JS
            + "const want = dash_shape_picks(shapes.data[MEMBERS] || [], "
            "raw.data[ROW_ID] || [], raw.selected.indices || []);\n"
            "const have = shapes.selected.indices || [];\n"
            "if (want.length !== have.length || "
            "want.some((v, i) => v !== have[i])) "
            "shapes.selected.indices = want;\n"))


def _dash_shape_config(spec, shapes, axis):
    """A shape layer's recount config for the saved page's filter
    callback (WP-52 SE-5): the build's spec, what a recount keeps of the
    build (``_dash_shapes_keep``) and the row source's columns the page
    function reads."""
    names = [s[1] for s in spec.get("stats") or [] if s[1]]
    for o in spec.get("over") or []:
        names.append(o[0])
        sort = (o[1] or {}).get("sort") or {}
        if sort.get("var"):
            names.append(sort["var"])
    if spec.get("weights"):
        names.append(spec["weights"]["var"])
    names.append(spec.get("row_id", _ROW_ID_COLUMN))
    return {"type": "shapes",
            "spec": {k: v for k, v in spec.items()
                     if k not in ("keep", "rows")},
            "keep": (_dash_shapes_keep(shapes, axis,
                                       spec.get("prefix", _DASH_RP))
                     if shapes else None),
            "cols": list(dict.fromkeys(names))}


def _dash_shape_layer(fig, source, spec, look=None, view=None, color_idx=0):
    """Draw one aggregated layer on *fig* (WP-52 SE-3..SE-5): the one call
    a graph family's row makes.

    The shapes are the page's ``dash_agg_shapes`` over *source*'s rows
    (those *view* selects), drawn as one quad renderer on a source of
    their own -- upright for ``spec["orient"]`` ``"v"``, lying for
    ``"h"`` -- filled by series from ``look["fill"]`` and outlined from
    ``look["line"]`` (``color_idx`` starts the cycle), ``look["line_width"]``
    pixels wide, with the category
    axis (``_dash_cat_axis``).  The renderer carries what the rest of the
    renderer reads (D-52-05.j): its tooltip rows (``_dash_shape_hover``),
    its table (``_dash_shape_table``), the axis models and the spec, the
    row source for a click (``_dash_bin_raw``) and the recount config
    (``_dash_agg_source``, ``_dash_agg_config``, ``_dash_agg_rows``).  A
    click or a box on shapes selects their rows; rows selected elsewhere
    select their shapes.  More shapes than the ``bar_shapes`` soft cap of
    ``look["build_options"]`` adds the size note to ``axis["notes"]``.
    Returns the renderer.
    """
    from bokeh.models import (ColumnDataSource, CustomJSTransform, TapTool)
    from bokeh.transform import transform
    look = look or {}
    spec = dict(spec)
    P = spec.setdefault("prefix", _DASH_RP) + "_"
    spec.setdefault("row_id", _ROW_ID_COLUMN)
    cols = _dash_shape_config(spec, {}, {})["cols"]
    lost = [c for c in cols if c not in source.data]
    if lost:
        raise ValueError("dash: the layer's rows hold no variable "
                         + ", ".join(lost))
    frame = {c: source.data[c] for c in cols}
    members = (GlyphMapper._agg_member_ids(source, view)
               if view is not None else None)
    shapes, axis = _dash_agg_shapes(frame, dict(spec, rows=members))
    n = sum(1 for v in shapes[P + "value"] if v == v)
    if _dash_soft_cap("bar_shapes", n, look.get("build_options")):
        cap = _dash_limits(look.get("build_options"), kind="warn")[
            "bar_shapes"]
        axis["notes"].append(
            f"dash: {n:,} {_DASH_WARN_LIMITS['bar_shapes'][3]} may be slow "
            f"in the browser (over {cap:,})")
    src = ColumnDataSource(shapes)
    fills = list(look.get("fill") or _DASH_SHAPE_FILLS)
    fills = fills[color_idx % len(fills):] + fills[:color_idx % len(fills)]
    lines = list(look.get("line") or fills)
    paint = lambda colors: transform(P + "series", CustomJSTransform(  # noqa: E731
        args={"colors": colors}, func=_DASH_SHAPE_COLOR_JS[0],
        v_func=_DASH_SHAPE_COLOR_JS[1]))
    box = (dict(left=P + "base", right=P + "end", bottom=P + "lo",
                top=P + "hi") if axis["orient"] == "h" else
           dict(left=P + "lo", right=P + "hi", bottom=P + "base",
                top=P + "end"))
    r = fig.quad(source=src, fill_color=paint(fills),
                 line_color=paint(lines),
                 line_width=look.get("line_width", 1),
                 nonselection_fill_alpha=_NONSELECTION_ALPHA,
                 nonselection_line_alpha=_NONSELECTION_ALPHA, **box)
    r._dash_shape_axes = _dash_cat_axis(fig, axis, look)
    r._dash_shape_spec = spec
    r._dash_shape_axis = axis
    r._dash_shape_hover = _dash_shape_hover(axis, spec)
    tcols, trows = _dash_shape_table(shapes, axis, spec)
    r._dash_shape_table = {"columns": [c for c, _t in tcols],
                           "titles": [t for _c, t in tcols], "rows": trows}
    # A click or a box selects the shapes' rows (the brush wiring reads
    # _dash_bin_raw); rows selected elsewhere select their shapes.
    r._dash_bin_raw = source
    fig.add_tools(TapTool(renderers=[r]))
    source.selected.js_on_change(
        "indices", _dash_shape_select_callback(src, source))
    r._dash_agg_source = src
    r._dash_agg_config = _dash_shape_config(spec, shapes, axis)
    r._dash_agg_rows = GlyphMapper._agg_member_ids(source, view)
    return r


# ---------------------------------------------------------------------------
# graph bar and graph hbar (WP-52 GB-3)
# ---------------------------------------------------------------------------

#: A weight's kind as the page's statistics read it, by the two letters
#: ``_dash_weight_spec`` gives.
_DASH_GBAR_WEIGHTS = {"aw": "aweight", "fw": "fweight", "pw": "pweight"}


def _dash_gbar_engine_spec(options, orient, scheme=None):
    """The page function's spec for a bar plot's options (WP-52 GB-3):
    what dash's grammar stored under ``gb_stats``, ``gb_over``,
    ``gb_flags``, ``gb_formats``, ``gb_types`` and twoway's two weight
    keys, in ``dash_agg_shapes``'s words, with *scheme*'s gaps (percent
    of a bar's width).  The first ``over()`` typed is the innermost
    level, as in Stata."""
    flags = dict(options.get("gb_flags") or {})
    over = []
    for var, o in options.get("gb_over") or []:
        e = {"title": o.get("ttl") or var}
        if o.get("lab"):
            e["labels"] = o["lab"]
        if o.get("relab"):
            e["relabel"] = o["relab"]
        s = o.get("sort")
        if s:
            e["sort"] = ({"by": "index", "k": s["k"]} if s["by"] == "index"
                         else {"by": "var", "var": s["var"]} if s["by"] == "var"
                         else {"by": "stat", "stat": s["st"], "var": s["var"]})
        if o.get("desc"):
            e["descending"] = True
        if o.get("rev"):
            e["reverse"] = True
        if o.get("gap"):
            e["gap"] = list(o["gap"])
        over.append([var, e])
    spec = {
        "kind": "bar", "orient": orient,
        "stats": [[s[0], s[1], ""] for s in options.get("gb_stats") or []],
        "over": over,
        "flags": {k: True for k in (
            "asyvars", "ascategory", "stack", "percentages", "cw", "nofill",
            "missing", "allcategories") if flags.get(k)},
        "formats": dict(options.get("gb_formats") or {}),
        "storage": dict(options.get("gb_types") or {}),
        "exclude0": bool(flags.get("exclude0")),
        "geometry": {
            "bar_gap": scheme.bar_gap,
            "group_gap": scheme.bar_group_gap,
            "supgroup_gap": scheme.bar_supgroup_gap,
            "outer_gap": scheme.bar_outer_gap},
    }
    wtype, wexp = _dash_weight_spec(options)
    if wtype:
        spec["weights"] = {"var": wexp, "kind": _DASH_GBAR_WEIGHTS[wtype]}
    return spec


def _dash_gbar_look(options, scheme, n_series, mapper=None):
    """A bar plot's look (WP-52 GB-3, GB-4): per series the fill and the
    outline the scheme gives graph bar (``SchemeParser.bar_fill`` and
    ``bar_line``, the bar colour cycle at ``intensity bar`` and
    ``intensity bar_line``), for *n_series* series, the outline's width
    (``linewidth pbar``) and whether the category axis draws tick marks
    (``axisstyle bar_group``)."""
    n = len(scheme.bar_fill)
    idx = [i % n for i in range(max(1, n_series))]
    return {"fill": [scheme.bar_fill[i] for i in idx],
            "line": [scheme.bar_line[i] for i in idx],
            "line_width": scheme.bar_line_width,
            "ticks": scheme.bar_axis["bar_group"][1]}


def _dash_gbar_value_title(options):
    """The value axis's default title of a bar plot's options (WP-52
    GB-3; graph_family_geometry_truth.json ``value_axis.title``):
    ``percent`` under percentages, the statistic's own text (``mean of
    price``, the page's ``dash_shapes_stat_text``) when every bar shows
    the one statistic, and none for several."""
    options = options if isinstance(options, dict) else {}
    if (options.get("gb_flags") or {}).get("percentages"):
        return "percent"
    texts = []
    for st in options.get("gb_stats") or []:
        t = str(_dash_js_memo("dash_shapes_stat_text",
                              [str(st[0]), str(st[1]), ""]))
        if t not in texts:
            texts.append(t)
    return texts[0] if len(texts) == 1 else ""


def _dash_family_series(plot):
    """``[(y title, x title)]`` of a graph family's plot, as
    ``_dash_layer_series`` answers for a twoway layer (WP-52 GB-3): the
    value axis's default title on the side the row's orientation gives
    it; the category axis has none."""
    row = GlyphMapper._SHAPE_ROWS[str(plot.get("type", "")).lower()]
    title = row["title"](plot.get("options"))
    return [("", title)] if row["orient"] == "h" else [(title, "")]


#: The room graph bar keeps on the category side when there is no
#: over(), beyond the graph's own margin, in Stata's relative units
#: (measured: 8 px at the default size).
_DASH_GBAR_BARE_EDGE_RS = 1.88


def _dash_gbar_value_axis(mapper, fig, r, options, look):
    """Finish a bar layer's two scales (WP-52 GB-3), through what the
    axis code already reads.  The category scale spans the engine's range
    (the outer gaps), as ``xscale(range())`` would ask: recorded in
    ``fig._dash_scale_values``.  The value scale has no plot-region
    margin at its low end when the bars stand on it -- every value at or
    above 0, or exclude0 -- as Stata draws it (measured: the bars' base
    is the plot region's edge; with a negative value both ends keep the
    margin): ``fig._dash_margin``'s start on that letter becomes 0.
    An outer over()'s label row takes the scheme's big tick label look.
    Under exclude0 the bars' base is the scale's low end, not 0: the
    layer is tagged as a default base is, so no scale reads the base
    column and the finish fills it."""
    axis = r._dash_shape_axis
    cat, val = ("y", "x") if axis["orient"] == "h" else ("x", "y")
    held = dict(getattr(fig, "_dash_scale_values", None) or {})
    held[cat] = list(held.get(cat) or []) + [float(v) for v in axis["range"]]
    fig._dash_scale_values = held
    margins = dict(getattr(fig, "_dash_margin", None) or {})
    pair = _dash_margin_pair(margins.get(val)) if val in margins else None
    lo = axis.get("value_min")
    spec = r._dash_shape_spec
    if pair is not None and (spec.get("exclude0")
                             or (lo is not None and lo >= 0)):
        margins[val] = (0.0, pair[1])
        fig._dash_margin = margins
    if spec.get("exclude0") and not (spec.get("flags") or {}).get("stack"):
        # The bars start at the scale's low end, which holds no 0 for
        # them: the default base twoway bar has (GlyphMapper._tag_base).
        GlyphMapper._tag_base(r, "left" if val == "x" else "bottom", True,
                              0.0, letter=val)
    if not axis.get("levels"):
        # No over(): Stata still keeps room under the category axis
        # (graph_family_geometry_truth.json b1, h1: the plot region ends
        # 180.9 of 3240 units from the graph's edge).
        T = OptionTranslator
        side = "left" if axis["orient"] == "h" else "bottom"
        setattr(fig, "min_border_" + side, int(round(
            _DASH_GBAR_BARE_EDGE_RS * T.PT_PER_RS * T.PX_PER_PT)))
    # An outer over()'s labels (axisstyle bar_super): the scheme's axis
    # text at the big tick label's size and colour, no line and no ticks
    # (measured: 123.69 of 3240 units, medium, beside the inner labels'
    # 112.56, medsmall).
    scheme = mapper.scheme
    for model in r._dash_shape_axes[1:]:
        scheme.apply_to_axis(model)
        model.axis_line_color = None
        model.major_tick_line_color = None
        model.minor_tick_line_color = None
        if axis["orient"] != "h":
            # Upright bars: no room for the tick that is not drawn (the
            # rows are 187.68 of 3240 units apart in Stata's picture,
            # 25 px at the default size).  Lying bars keep it: their
            # label columns then stand where Stata's do, within 1 px.
            model.major_tick_out = model.minor_tick_out = 0
        model.major_label_text_font_size = scheme.bar_super_label_size
        model.major_label_text_color = scheme.bar_super_label_color


#: A bar label's text from its value (WP-52 GB-3): the shipped Stata
#: formatter under the args fmt and dp; nothing for an empty slot.
_DASH_GBAR_LABEL_JS = (
    "return (typeof x === 'number' && isFinite(x))"
    " ? dash_fmt_text(x, fmt, null, dp, null).trim() : '';",
    "return Array.from(xs, x => (typeof x === 'number' && isFinite(x))"
    " ? dash_fmt_text(x, fmt, null, dp, null).trim() : '');")
#: blabel(bar)'s default format (measured on 07dec2026: 4564.5, 5967.63,
#: 6429.23, 5913, 19.8269, 6.1e+06 and .019827 are %8.0g's texts).
_DASH_GBAR_LABEL_FMT = "%8.0g"


def _dash_gbar_labels(mapper, fig, r, options, look):
    """Draw ``blabel(bar)`` (WP-52 GB-3, D-52-06.f): one ``Text`` glyph
    tagged ``_DASH_MLABEL_TAG`` on the shapes' own source, so a recount
    moves and rewrites the labels with the bars.  Each label is its bar's
    value in ``%8.0g`` (the shipped formatter, through a transform), at
    the bar's end and beyond it by the scheme's bar label gap, in the
    scheme's bar label size.  Returns the renderer, or None when the
    plot asks for no label."""
    from bokeh.models import CustomJSTransform, GlyphRenderer, Text
    from bokeh.transform import transform
    what = [str(w) for w in (options.get("gb_look") or {}).get("blabel")
            or []]
    if not what or what[0].split(",")[0].strip() != "bar":
        return None
    T = OptionTranslator
    scheme = mapper.scheme
    P = r._dash_shape_spec["prefix"] + "_"
    horiz = r._dash_shape_axis["orient"] == "h"
    gap = scheme.bar_label_gap_px
    size = scheme.bar_label_size
    cache = getattr(mapper, "_fmt_models", None)
    text = transform(P + "value", CustomJSTransform(
        args={"fmt": _DASH_GBAR_LABEL_FMT, "dp": _dash_cache_dp(cache)},
        func=_DASH_FMT_JS + _DASH_GBAR_LABEL_JS[0],
        v_func=_DASH_FMT_JS + _DASH_GBAR_LABEL_JS[1]))
    place = (dict(x=P + "end", y=P + "pos", x_offset=gap, y_offset=0,
                  text_align="left", text_baseline="middle") if horiz else
             dict(x=P + "pos", y=P + "end", x_offset=0, y_offset=-gap,
                  text_align="center", text_baseline="bottom"))
    glyph = dict(place, text=text, text_font_size=size,
                 text_color=getattr(scheme, "bar_label_color", None)
                 or "#000000", tags=[_DASH_MLABEL_TAG])
    labels = GlyphRenderer(
        data_source=r.data_source, glyph=Text(**glyph),
        selection_glyph=Text(**glyph), nonselection_glyph=Text(**glyph),
        level="annotation", tags=[_DASH_MLABEL_TAG])
    fig.renderers.append(labels)
    r._dash_shape_labels = labels
    return labels


def _dash_gbar_legend(mapper, fig, r, options, look):
    """Give a bar layer its legend keys (WP-52 GB-3, D-52-06.g): one per
    series, the series' label (``axis["series"]["labels"]``: ``mean of
    price``, or a category under asyvars) with a swatch in the series'
    fill and outline, as ``r._dash_shape_keys`` -- ``[(text, swatch),
    ...]``, which ``_dash_legend_keys`` numbers and the legend code draws
    by twoway's rule: no legend for one key.  A swatch is a quad with no
    place, named as every swatch is, so no filter, brush or scale reads
    it; drawing it with a label starts the figure's legend, which the
    legend code rebuilds in place.  Returns the keys."""
    labels = list((r._dash_shape_axis.get("series") or {}).get("labels")
                  or [])
    fills, lines = look["fill"], look["line"]
    nan = [float("nan")]
    keys = []
    for i, text in enumerate(labels):
        sw = fig.quad(left=nan, right=nan, top=nan, bottom=nan,
                      fill_color=fills[i % len(fills)],
                      line_color=lines[i % len(lines)],
                      legend_label=str(text) or " ",
                      name="%sshape_key_%d" % (_DASH_SWATCH_PREFIX,
                                               len(fig.renderers)))
        sw._dash_key_glyph = True
        keys.append((str(text), sw))
    r._dash_shape_keys = keys
    return keys


def _shapes_gbar(self, row, fig, source, yvar, xvar, options, view, color_idx):
    """graph bar's and graph hbar's compute function: the page
    function's spec (``_dash_gbar_engine_spec``) and the look
    (``_dash_gbar_look``) for the row's orientation."""
    spec = _dash_gbar_engine_spec(options, row["orient"], self.scheme)
    look = _dash_gbar_look(options, self.scheme, 15, self)
    look["build_options"] = getattr(self, "build_options", None)
    return spec, look


def _map_shapes(self, ptype, compute, fig, source, yvar, xvar, options,
                view=None, color_idx=0):
    """Draw a graph family's layer of type *ptype* (WP-52 GB-3, A-29):
    the skeleton every row of ``_SHAPE_ROWS`` shares, in the form of
    ``_map_fit`` and ``_FIT_ROWS``.

    *compute* answers the page function's spec and the look for the
    layer's options; the skeleton draws the shapes and their category
    axis (``_dash_shape_layer``, which prints the size note once a
    render), and runs the row's finishing steps in order, each called as
    ``step(mapper, fig, renderer, options, look)``.  What a row holds:

    ======  ====  ======  ======================  =======================
    row     kind  orient  title                   finish
    ======  ====  ======  ======================  =======================
    gbar    bar   v       _dash_gbar_value_title  value axis, bar labels,
                                                  legend
    ghbar   bar   h       _dash_gbar_value_title  the same
    ======  ====  ======  ======================  =======================

    ``title`` gives the value axis's default title from the plot's
    options (``_dash_family_series``).  Held by
    test_graph_bar.py::TestDraw.  Returns the shapes' renderer.
    """
    row = self._SHAPE_ROWS[ptype]
    spec, look = compute(self, row, fig, source, yvar, xvar, options, view,
                         color_idx)
    r = _dash_shape_layer(fig, source, spec, look, view=view,
                          color_idx=color_idx)
    for step in row.get("finish") or ():
        step(self, fig, r, options, look)
    return r


def _shape_mapper(ptype, compute, summary):
    """The mapper of family type *ptype*, ``map_<ptype>``."""
    def mapper(self, fig, source, yvar, xvar, options, view=None,
               color_idx=0):
        return self._map_shapes(ptype, compute, fig, source, yvar, xvar,
                                options, view, color_idx)
    mapper.__name__ = "map_" + ptype
    mapper.__qualname__ = "GlyphMapper.map_" + ptype
    mapper.__doc__ = summary
    return mapper


_DASH_GBAR_FINISH = (_dash_gbar_value_axis, _dash_gbar_labels,
                     _dash_gbar_legend)
GlyphMapper._SHAPE_ROWS = {
    "gbar": {"kind": "bar", "orient": "v", "title": _dash_gbar_value_title,
             "finish": _DASH_GBAR_FINISH},
    "ghbar": {"kind": "bar", "orient": "h", "title": _dash_gbar_value_title,
              "finish": _DASH_GBAR_FINISH},
}
GlyphMapper._map_shapes = _map_shapes
GlyphMapper.map_gbar = _shape_mapper("gbar", _shapes_gbar, "graph bar.")
GlyphMapper.map_ghbar = _shape_mapper("ghbar", _shapes_gbar, "graph hbar.")
