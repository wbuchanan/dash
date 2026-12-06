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
    return {}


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
    ``look["line"]`` (``color_idx`` starts the cycle), with the category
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
