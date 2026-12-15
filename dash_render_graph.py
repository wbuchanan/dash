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


#: The plot types drawn by a graph family's row under a name of their
#: own: dash donut (WP-59) is graph pie's slices with a hole.
_DASH_SHAPE_ALIASES = {"donut": "gpie"}


def _dash_shape_row(ptype):
    """The graph family's row plot type *ptype* is drawn by: its own
    (``GlyphMapper._SHAPE_ROWS``), or the row of the family a type of
    ``_DASH_SHAPE_ALIASES`` is drawn as; None for any other type."""
    rows = getattr(GlyphMapper, "_SHAPE_ROWS", {})
    t = str(ptype or "").strip().lower()
    return rows.get(t) or rows.get(_DASH_SHAPE_ALIASES.get(t, ""))


def _dash_agg_shapes(frame, spec, outside=False):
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

    With *outside* the answer is ``(shapes, axis, outside)``: a box
    layer's second table (WP-53 BX-1, D105), one row per value outside
    the adjacent values with the one data row behind it; empty columns
    for a kind that has none.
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
    tables = [shapes]
    if outside:
        tables.append(out.get("outside") or {
            P + c: [] for c in ("pos", "series", "key", "slot", "g1", "g2",
                                "g3", "yvar", "stat", "value", "text", "n",
                                "members")})
    for tab in tables:
        for c in ("n", "slot", "series", "n_out"):
            if P + c in tab:
                tab[P + c] = [int(v) for v in tab[P + c]]
        tab[P + "members"] = [
            [int(i) if ids is None else ids[int(i)] for i in m]
            for m in tab[P + "members"]]
    axis["slots"] = int(axis["slots"])
    return (shapes, axis, tables[1]) if outside else (shapes, axis)


def _dash_by_whole_rows(panels):
    """The rows of every panel of a by() graph as one frame (WP-52
    GB-6): *panels* is ``[(columns, mask or None), ...]``, a panel's
    source data and the rows of it the panel draws; the answer is
    ``{column: [values...]}`` over the columns every panel has, None for
    no panel."""
    panels = [(d, m) for d, m in panels or () if d]
    if not panels:
        return None
    names = set(panels[0][0])
    for d, _m in panels[1:]:
        names &= set(d)
    out = {c: [] for c in names}
    for d, m in panels:
        for c in names:
            vals = list(d[c])
            out[c].extend(vals if m is None else
                          [v for v, k in zip(vals, m) if k])
    return out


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
    on top; ``axis["mirror"]`` turns the range round, bars and labels
    (Stata's axis(reverse)).  The figure's own axis carries the
    innermost row's labels (a ``FixedTicker`` with label overrides, the
    route ``xlabel(..., valuelabel)`` takes); each further row gets one
    more ``LinearAxis`` on the same side, with no line and no tick marks.
    The rows are ``axis["bar_row"]`` (showyvars: a label under every
    bar) when there is one, then the levels, innermost first.  The
    category grid is off and the labels carry no tick mark unless
    ``look["ticks"]``.

    *look* may also hold ``label_size``, ``label_color``, ``label_angle``
    and ``standoff`` for every row, ``alternate`` (the rows on the other
    side: above, or right for lying bars) and ``rows``, ``{level index
    (-1 for the bar row): {...}}`` with a row's own ``label_size``,
    ``label_color``, ``label_angle``, ``standoff``, ``nolabels``,
    ``stagger`` (every other label on a row of its own, further out:
    that row's model has ``_dash_cat_far``), ``ticks``,
    ``tick_color``, ``tick_width``, ``tick_out``, ``tick_in``, ``line``
    (True or False), ``line_color``, ``line_width``, ``line_dash``,
    ``noextend`` (the line runs from the first label to the last),
    ``off`` (no line and no labels), ``outergap`` (px of room beyond
    the row), ``grid`` with ``grid_color``, ``grid_width`` and
    ``grid_dash`` (label(grid): a line across the plot at each label,
    under the bars, an inner row's over an outer row's; the model is
    the axis's ``_dash_cat_grid``) and ``range`` (axis(range()): numbers
    of Stata's category scale, 0 to 100 over the bars and their gaps,
    that the scale widens to reach; the widened range is
    ``fig._dash_cat_range``).  Returns the axis models, innermost
    first, each with its level index as ``_dash_cat_level``.
    """
    from bokeh.models import FixedTicker, LinearAxis, Range1d
    look = look or {}
    horiz = axis.get("orient") == "h"
    lo, hi = (float(v) for v in axis["range"])
    # axis(range()): Stata's category scale is 0 to 100 over the whole
    # of the bars and their gaps; a number beyond it widens the scale.
    # Lying bars' scale runs upward, the first category near 100.
    start, whole = lo, hi - lo
    for mine in (look.get("rows") or {}).values():
        for v in (mine or {}).get("range") or ():
            at = start + ((100.0 - v) if horiz else v) / 100.0 * whole
            lo, hi = min(lo, at), max(hi, at)
    down = horiz != bool(axis.get("mirror"))
    rng = Range1d(start=hi, end=lo) if down else Range1d(start=lo, end=hi)
    fig._dash_cat_range = (lo, hi)
    alt = bool(look.get("alternate"))
    if horiz:
        fig.y_range = rng
        main, grid = fig.yaxis[0], fig.ygrid
        side, panel, other = (("right", fig.right, fig.left) if alt
                              else ("left", fig.left, fig.right))
    else:
        fig.x_range = rng
        main, grid = fig.xaxis[0], fig.xgrid
        side, panel, other = (("above", fig.above, fig.below) if alt
                              else ("below", fig.below, fig.above))
    if main in other:
        # The categories' own side, whatever side the scheme gives a
        # twoway axis (economist's alt_yaxes: Stata keeps a lying
        # family's categories on the left, pair sch-economist-dot).
        other.remove(main)
        fig.add_layout(main, side)
    grid.grid_line_color = None
    rows = [(k, lv) for k, lv in enumerate(axis.get("levels") or [])]
    if axis.get("bar_row"):
        rows.insert(0, (-1, axis["bar_row"]))
    own = look.get("rows") or {}
    # A staggered row (label(alternate)) is two rows: the first label
    # and every other one after it near the plot, the rest on a row of
    # their own beyond it (pair gbar-opt-stagger).
    split = []
    for k, lv in rows:
        if (own.get(k) or {}).get("stagger"):
            for far in (0, 1):
                split.append((k, dict(lv, ticks=lv["ticks"][far::2],
                                      labels=lv["labels"][far::2]),
                              bool(far)))
        else:
            split.append((k, lv, False))
    out = []
    whole_rows = dict(rows)
    for at, (k, lv, far) in enumerate(
            split or [(0, {"ticks": [], "labels": []}, False)]):
        mine = own.get(k) or {}
        lv0 = whole_rows.get(k, lv)
        if far:
            # The far row is labels alone, close under the near row.
            mine = dict(mine, ticks=False, line=False, line_color=None,
                        standoff=0, outergap=None)
        elif mine.get("stagger"):
            mine = dict(mine, outergap=None)
        get = lambda key: mine[key] if mine.get(key) is not None else look.get(key)  # noqa: E731
        ticks = [float(v) for v in lv["ticks"]]
        labels = [str(t) for t in lv["labels"]]
        if mine.get("nolabels") or mine.get("off"):
            labels = ["" for _t in labels]
        model = main if at == 0 else LinearAxis()
        model.ticker = FixedTicker(ticks=ticks)
        model.major_label_overrides = dict(zip(ticks, labels))
        model.minor_tick_line_color = None
        if not get("ticks") or mine.get("off"):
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
            if get(key) is not None:
                setattr(model, prop, get(key))
        model._dash_cat_level = k
        model._dash_cat_far = far
        model._dash_cat_look = dict(mine, ticks=bool(get("ticks"))
                                    and not mine.get("off"))
        model.tags = list(model.tags or []) + ["dash_cat_axis"]
        out.append(model)
        if mine.get("grid") and not far and not mine.get("off"):
            # label(grid): a line across the plot at each of the row's
            # labels, under the bars.
            from bokeh.models import Grid
            g = Grid(dimension=1 if horiz else 0,
                     ticker=FixedTicker(
                         ticks=[float(v) for v in lv0["ticks"]]),
                     grid_line_color=mine.get("grid_color"),
                     grid_line_width=mine.get("grid_width") or 1,
                     grid_line_dash=list(mine.get("grid_dash") or []),
                     minor_grid_line_color=None, level="underlay",
                     tags=["dash_cat_grid"])
            if horiz:
                g.y_range_name = main.y_range_name
            else:
                g.x_range_name = main.x_range_name
            g._dash_cat_level = k
            # An inner row's lines lie over an outer row's (pair
            # gbar-opt-grid): this row's go under those already there.
            mine_at = [i for i, m in enumerate(fig.center)
                       if "dash_cat_grid" in (getattr(m, "tags", None) or ())]
            if mine_at:
                fig.center.insert(mine_at[0], g)
            else:
                fig.add_layout(g, "center")
            model._dash_cat_grid = g
        if mine.get("outergap"):
            # Room beyond the row: an axis that draws nothing and is as
            # deep as the gap.  It has one tick, unseen and unlabelled:
            # Bokeh gives an axis with no tick no depth.
            gap = LinearAxis(ticker=FixedTicker(ticks=ticks[:1]),
                             major_label_overrides={t: "" for t in ticks[:1]},
                             axis_line_color=None,
                             major_tick_line_color=None,
                             minor_tick_line_color=None,
                             major_label_text_font_size="0pt",
                             major_label_standoff=0,
                             major_tick_out=int(round(mine["outergap"])),
                             major_tick_in=0)
            if horiz:
                gap.y_range_name = main.y_range_name
            else:
                gap.x_range_name = main.x_range_name
            gap.tags = ["dash_cat_gap"]
            fig.add_layout(gap, side)
    return out


#: A box's tooltip and table rows after its groups (WP-53 BX-2):
#: (title, column).
_DASH_BOX_ROWS = (("median", "med_text"), ("upper quartile", "q3_text"),
                  ("lower quartile", "q1_text"),
                  ("upper adjacent value", "adj_hi_text"),
                  ("lower adjacent value", "adj_lo_text"),
                  ("outside values", "n_out"), ("rows", "n"))


def _dash_shape_hover(axis, spec, outside=False):
    """A shape layer's default tooltip rows (WP-52 SE-3, M11), as
    ``[(label, field)]``: one row per over level, outermost first, titled
    with the level's title; the series when several are drawn; the
    statistic with its name and the value as the page wrote it
    (``P_text``, so the tooltip after a filter move reads as at the
    build); and the rows behind it.  One statistic names its row; several
    get a ``statistic`` row and a ``value`` row, since a tooltip's label
    is fixed text.  A slice (kind ``pie``, WP-53 PE-2) answers with its
    label, its value, its share and its rows (``_gpie_rows``).  A box
    (kind ``box``, WP-53 BX-2) answers with its
    median, quartiles, adjacent values, the number of values outside
    them and its rows (``_DASH_BOX_ROWS``); a value outside (*outside*)
    with its groups and its value."""
    P = spec.get("prefix", _DASH_RP) + "_"
    rows = [(str(lv.get("title") or lv.get("var") or ""),
             "@{%sg%d}" % (P, k + 1))
            for k, lv in reversed(list(enumerate(axis.get("levels") or [])))]
    series = axis.get("series") or {}
    if len(series.get("labels") or []) > 1:
        rows.append((str(series.get("title") or "variable"),
                     "@{%syvar}" % P))
    if outside:
        return rows + [("outside value", "@{%stext}" % P)]
    if spec.get("kind") == "pie":
        return _gpie_rows(axis, P, "@{%s}")
    if spec.get("kind") == "box":
        return rows + [(t, "@{%s%s}" % (P, c)) for t, c in _DASH_BOX_ROWS]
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
    value), in slot order then series order.  A box lists its numbers
    (``_DASH_BOX_ROWS``) in place of ``statistic`` and ``value``; a pie
    its slices (``_gpie_rows``), a slice of no row among them."""
    P = spec.get("prefix", _DASH_RP) + "_"
    cols = [(P + "g%d" % (k + 1), str(lv.get("title") or lv.get("var") or ""))
            for k, lv in reversed(list(enumerate(axis.get("levels") or [])))]
    series = axis.get("series") or {}
    if len(series.get("labels") or []) > 1:
        cols.append((P + "yvar", str(series.get("title") or "variable")))
    if spec.get("kind") == "pie":
        cols = [(f, t) for t, f in _gpie_rows(axis, P, "%s")]
    elif spec.get("kind") == "box":
        cols += [(P + c, t) for t, c in _DASH_BOX_ROWS]
    else:
        cols += [(P + "stat", "statistic"), (P + "text", "value"),
                 (P + "n", "rows")]
    rows = [i for i, v in enumerate(shapes[P + "value"]) if v == v]
    rows.sort(key=lambda i: (shapes[P + "slot"][i], shapes[P + "series"][i]))
    return cols, rows


def _gpie_rows(axis, P, form):
    """A slice's tooltip and table rows (WP-53 PE-2, BR-53.9), as
    ``[(title, field)]`` with each field written through *form*
    (``"@{%s}"`` for a tooltip, ``"%s"`` for a table's column): the
    slice's label under the over() variable's title, or ``slice`` for a
    pie of variables; its value under the one statistic's name
    (``frequency``, ``sum of price``), or a ``statistic`` row and a
    ``value`` row when the slices show several; its share as Stata
    writes a percent; and the rows behind it."""
    series = axis.get("series") or {}
    title = (str(series.get("title") or "")
             if series.get("src") == "over" else "") or "slice"
    rows = [(title, form % (P + "yvar"))]
    if axis.get("value_title"):
        rows.append((str(axis["value_title"]), form % (P + "text")))
    else:
        rows += [("statistic", form % (P + "stat")),
                 ("value", form % (P + "text"))]
    return rows + [("percent", form % (P + "pct")), ("rows", form % (P + "n"))]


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
    # (The pooled column of yvaroptions(total) is the page's own:
    # dash_shapes_total writes it.)
    pooled = spec.get("prefix", _DASH_RP) + "_ytotal"
    names = [s[1] for s in spec.get("stats") or []
             if s[1] and s[1] != pooled]
    for o in spec.get("over") or []:
        names.append(o[0])
        # A pie's over() of several variables (WP-53 PE-1).
        names += [v[0] for v in (o[1] or {}).get("vars") or []]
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
    pixels wide -- or by series from ``look["line_widths"]``, a series
    of ``look["line_dashes"]`` (``{series: dash}``, with ``dash_colors``
    and ``dash_widths``) taking a dashed outline of its own -- with the
    category axis (``_dash_cat_axis``).  The renderer carries what the rest of the
    renderer reads (D-52-05.j): its tooltip rows (``_dash_shape_hover``),
    its table (``_dash_shape_table``), the axis models and the spec, the
    row source for a click (``_dash_bin_raw``) and the recount config
    (``_dash_agg_source``, ``_dash_agg_config``, ``_dash_agg_rows``).  A
    click or a box on shapes selects their rows; rows selected elsewhere
    select their shapes.  More shapes than the ``bar_shapes`` soft cap of
    ``look["build_options"]`` adds the size note to ``axis["notes"]``
    (``look["count"]``, called with the shapes and their number, gives
    another number to compare, and ``look["noun"]`` another word for
    them).  A layer of kind ``dot`` draws one marker a shape in place of
    the quads (``_gdot_markers``), one of kind ``pie`` one wedge a slice
    and no category axis (``_gpie_wedges``).  Returns the renderer.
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
    whole = look.get("whole")
    if whole is not None and all(c in whole for c in cols):
        # A by() panel keeps every category of the whole graph in its
        # place, empty where the panel has no row, as Stata draws it
        # (pair gbar-by: Foreign keeps repair records 1 and 2).
        all_shapes, all_axis = _dash_agg_shapes(
            {c: whole[c] for c in cols}, dict(spec, rows=None))
        spec["keep"] = _dash_shapes_keep(all_shapes, all_axis,
                                         spec["prefix"])
    isbox = spec.get("kind") == "box"
    shapes, axis, outside = _dash_agg_shapes(
        frame, dict(spec, rows=members), outside=True)
    n = sum(1 for v in shapes[P + "value"] if v == v)
    if look.get("count") is not None:
        n = int(look["count"](shapes, n))
    if _dash_soft_cap("bar_shapes", n, look.get("build_options"),
                      noun=look.get("noun")):
        cap = _dash_limits(look.get("build_options"), kind="warn")[
            "bar_shapes"]
        noun = look.get("noun") or _DASH_WARN_LIMITS["bar_shapes"][3]
        axis["notes"].append(
            f"dash: {n:,} {noun} may be slow "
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
    widths = look.get("line_widths")
    ispie = spec.get("kind") == "pie"
    if spec.get("kind") == "dot":
        r = _gdot_markers(fig, src, P, look, paint)
    elif ispie:
        r = _gpie_wedges(fig, src, P, look, paint(fills), paint(lines))
    else:
        r = fig.quad(source=src, fill_color=paint(fills),
                     line_color=paint(lines),
                     line_width=(paint([float(w) for w in widths]) if widths
                                 else look.get("line_width", 1)),
                     nonselection_fill_alpha=_NONSELECTION_ALPHA,
                     nonselection_line_alpha=_NONSELECTION_ALPHA, **box)
    # A series' dashed outline: Bokeh takes one dash pattern a glyph, so
    # the series' rows get an outline of their own (a recount keeps the
    # rows' places, so the row numbers hold).
    r._dash_shape_outlines = []
    for si, dash in sorted((look.get("line_dashes") or {}).items()):
        from bokeh.models import CDSView, IndexFilter
        rows = [i for i, v in enumerate(shapes[P + "series"])
                if int(v) == int(si)]
        o = fig.quad(source=src, fill_color=None,
                     line_color=look["dash_colors"][si],
                     line_width=look["dash_widths"][si],
                     view=CDSView(filter=IndexFilter(indices=rows)), **box)
        # Set on the glyph: the glyph method reads a list as a column.
        for g in (o.glyph, o.selection_glyph, o.nonselection_glyph,
                  o.hover_glyph, o.muted_glyph):
            if g is not None and hasattr(g, "line_dash"):
                g.line_dash = list(dash)
        o._dash_key_glyph = True
        r._dash_shape_outlines.append(o)
    # A pie has no category axis: its slices are named by the legend.
    r._dash_shape_axes = [] if ispie else _dash_cat_axis(fig, axis, look)
    r._dash_shape_range = None if ispie else fig._dash_cat_range
    r._dash_shape_spec = spec
    r._dash_shape_axis = axis
    r._dash_shape_hover = _dash_shape_hover(axis, spec)
    tcols, trows = _dash_shape_table(shapes, axis, spec)
    r._dash_shape_table = {"columns": [c for c, _t in tcols],
                           "titles": [t for _c, t in tcols], "rows": trows}
    # A click or a box selects the shapes' rows (the brush wiring reads
    # _dash_bin_raw); rows selected elsewhere select their shapes.
    r._dash_bin_raw = source
    tap = TapTool(renderers=[r])
    fig.add_tools(tap)
    source.selected.js_on_change(
        "indices", _dash_shape_select_callback(src, source))
    r._dash_agg_source = src
    r._dash_agg_config = _dash_shape_config(spec, shapes, axis)
    r._dash_agg_rows = GlyphMapper._agg_member_ids(source, view)
    if isbox:
        # The whiskers, caps and median on the boxes' source, and the
        # values outside on a source of their own (D105): a marker is
        # one data row, clicked and selected as a box is, and a filter
        # move counts both sources again.
        o = _gbox_parts(fig, r, ColumnDataSource(outside), P, look, paint,
                        lines, axis["orient"] == "h")
        o._dash_shape_hover = _dash_shape_hover(axis, spec, outside=True)
        o._dash_bin_raw = source
        # One tap tool for both: a figure has one active tap.
        tap.renderers = [r, o]
        source.selected.js_on_change(
            "indices", _dash_shape_select_callback(o.data_source, source))
        o._dash_agg_source = o.data_source
        o._dash_agg_config = dict(r._dash_agg_config, table="outside")
        o._dash_agg_rows = r._dash_agg_rows
    return r


def _gbox_parts(fig, r, out_src, P, look, paint, lines, horiz):
    """What a box layer draws beside its boxes (WP-53 BX-2, BH-2), over
    the quad renderer *r*: on the boxes' source a whisker from each end
    of the box to the adjacent value and a cap across each adjacent
    value (columns ``wh_lo`` and ``wh_hi``: none where the adjacent
    value is the box's own end, as in Stata) -- by series from *lines*, or all in ``look["whisker"]``
    (``color``, ``width``, ``dash``: ``cwhiskers``) -- and the median:
    a line across the box in the series' colour, or in
    ``look["median"]``'s ``color``, ``width`` and ``dash``
    (``medtype(cline)``), or one marker a box, ``look["median"]
    ["marker"]`` (``medtype(marker)``); and on *out_src* (the second
    table, ``dash_shapes_outside``) one marker a value outside, by
    series from ``look["markers"]`` (``marker``, ``size``,
    ``fill_color``, ``line_color``, ``line_width``; a circle in the
    series' line colour by default).  The lines are
    ``r._dash_box_lines`` (whiskers, caps, median), a median marker's
    renderer ``r._dash_box_median``, and the markers' renderer
    ``r._dash_box_outside``, which is returned."""
    src = r.data_source
    width = look.get("line_width", 1)

    def seg(c0, v0, c1, v1, st=None):
        st = st or {}
        ends = (dict(x0=P + v0, y0=P + c0, x1=P + v1, y1=P + c1) if horiz
                else dict(x0=P + c0, y0=P + v0, x1=P + c1, y1=P + v1))
        g = fig.segment(source=src, line_color=st.get("color") or paint(lines),
                        line_width=(width if st.get("width") is None
                                    else st["width"]),
                        nonselection_line_alpha=_NONSELECTION_ALPHA, **ends)
        if st.get("dash"):
            g.glyph.line_dash = list(st["dash"])
        g._dash_key_glyph = True
        return g
    med = look.get("median") or {}
    wh = look.get("whisker")
    r._dash_box_lines = [
        seg("pos", "base", "pos", "wh_lo", wh),
        seg("pos", "end", "pos", "wh_hi", wh),
        seg("cap_lo", "wh_lo", "cap_hi", "wh_lo", wh),
        seg("cap_lo", "wh_hi", "cap_hi", "wh_hi", wh)]
    r._dash_box_median = None
    if med.get("marker"):
        m = dict(med["marker"])
        defs = m.pop("defs", None)
        at = (dict(x=P + "med", y=P + "pos") if horiz
              else dict(x=P + "pos", y=P + "med"))
        g = fig.scatter(source=src,
                        nonselection_fill_alpha=_NONSELECTION_ALPHA,
                        nonselection_line_alpha=_NONSELECTION_ALPHA,
                        **at, **m)
        if defs:
            g.glyph.defs = defs
        g._dash_key_glyph = True
        r._dash_box_median = g
    else:
        r._dash_box_lines.append(seg("lo", "med", "hi", "med", med))
    marks = look.get("markers") or [
        {"marker": "circle", "size": 6.0, "fill_color": c, "line_color": c}
        for c in lines]

    def by_series(key):
        vals = [m.get(key) for m in marks]
        return vals[0] if all(v == vals[0] for v in vals) else paint(vals)
    at = (dict(x=P + "value", y=P + "pos") if horiz
          else dict(x=P + "pos", y=P + "value"))
    more = {k: by_series(k) for k in ("line_width", "fill_alpha",
                                      "line_alpha", "angle")
            if any(m.get(k) is not None for m in marks)}
    o = fig.scatter(source=out_src, marker=by_series("marker"),
                    size=by_series("size"),
                    fill_color=by_series("fill_color"),
                    line_color=by_series("line_color"),
                    nonselection_fill_alpha=_NONSELECTION_ALPHA,
                    nonselection_line_alpha=_NONSELECTION_ALPHA,
                    **more, **at)
    defs = {}
    for m in marks:
        defs.update(m.get("defs") or {})
    if defs:
        o.glyph.defs = defs
    o.tags = ["dash_gbox_outside"]
    r._dash_box_outside = o
    return o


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
    of a bar's width) unless ``bargap()`` or ``outergap()`` (``gb_opts``)
    give others, ``cilevel()`` as ``level`` and ``yvaroptions()`` as
    ``yvar``.  The first ``over()`` typed is the innermost level, as in
    Stata; its ``nolabel``, ``catlabelformat()``, ``catlabellist()`` and
    ``axis(reverse)`` are the level's ``labels`` left out, ``format``,
    ``only`` and ``axis_reverse``."""
    flags = dict(options.get("gb_flags") or {})
    opts = options.get("gb_opts") or {}
    over = []
    for var, o in options.get("gb_over") or []:
        e = {"title": o.get("ttl") or var}
        if o.get("lab") and not o.get("nolab"):
            e["labels"] = o["lab"]
        if o.get("cfmt"):
            e["format"] = o["cfmt"]
        if o.get("clist"):
            e["only"] = [int(v) for v in o["clist"]]
        if dict(_dash_gbar_subs(o.get("ax"))).get("reverse"):
            e["axis_reverse"] = True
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
        # nolabel: a y variable is named by its name, not its statistic.
        "stats": [[s[0], s[1], s[1] if flags.get("nolabel") and s[1] else ""]
                  for s in options.get("gb_stats") or []],
        "over": over,
        "flags": {k: True for k in (
            "asyvars", "ascategory", "assecondcategory", "groupyvars",
            "showyvars", "stack", "percentages", "cw", "nofill",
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
    if opts.get("bargap") is not None:
        spec["geometry"]["bar_gap"] = float(opts["bargap"])
    if opts.get("outergap"):
        how, n = opts["outergap"]
        spec["geometry"]["outer_gap"] = (
            scheme.bar_outer_gap * float(n) if how == "mul" else float(n))
    if opts.get("cilevel") is not None:
        spec["level"] = float(opts["cilevel"])
    yv = opts.get("yvar") or {}
    if yv:
        y = {}
        if yv.get("relab"):
            y["relabel"] = yv["relab"]
        if yv.get("gap"):
            y["gap"] = list(yv["gap"])
        if yv.get("sort"):
            y["sort"] = {"by": "index", "k": yv["sort"].get("k", 1)}
        if yv.get("desc"):
            y["descending"] = True
        if yv.get("rev"):
            y["reverse"] = True
        spec["yvar"] = y
    wtype, wexp = _dash_weight_spec(options)
    if wtype:
        spec["weights"] = {"var": wexp, "kind": _DASH_GBAR_WEIGHTS[wtype]}
    return spec


def _dash_gbar_subs(pairs, box=False):
    """A suboption list as dash's grammar stored it (``[[name, value |
    True], ...]``, ``_dash_gbar_subs`` of dash_graph.mata) as pairs, the
    line's and the fill's ``b`` spellings under their plain names
    (``blcolor`` is ``lcolor``, ``bfcolor`` ``fcolor``, ``bfintensity``
    ``fintensity``, ``bcolor`` ``color``).  With *box* -- a text's
    suboptions, where ``color()`` is the text's -- ``bcolor`` keeps its
    name.  A name typed twice keeps its last value in ``dict()`` of the
    answer."""
    same = {"blcolor": "lcolor", "blwidth": "lwidth", "blpattern": "lpattern",
            "blalign": "lalign", "blstyle": "lstyle", "bfcolor": "fcolor",
            "bfintensity": "fintensity", "bcolor": "color"}
    if box:
        del same["bcolor"]
    return [(same.get(str(k), str(k)), v) for k, v in pairs or []]


def _dash_gbar_colour(value, scheme, base=None):
    """A colour a bar option names, as twoway reads it (``#rrggbb``), or
    None when it names none."""
    T = OptionTranslator
    hx, _al = T.parse_color_alpha(
        str(value), base=base if isinstance(base, str) else None,
        **T.scheme_colour_context(scheme))
    return hx


def _dash_gbar_px(value, kind, default_px):
    """A size a bar option names (``large``, ``3``, ``*2``) in pixels,
    *default_px* when it names none."""
    T = OptionTranslator
    try:
        return T.resolve_size(str(value), kind,
                              float(default_px) / T.PX_PER_PT) * T.PX_PER_PT
    except ValueError:
        return float(default_px)


def _dash_gbar_css_px(css):
    """A font size the scheme gives (``8.5pt``) in pixels."""
    T = OptionTranslator
    return float(T.css_to_pt(css) or 0.0) * T.PX_PER_PT


def _dash_gbar_stroke(subs, scheme, base):
    """A line's look after ``lstyle()``, ``lcolor()``, ``lwidth()`` and
    ``lpattern()`` of *subs* (pairs, in the order typed), from *base*
    (``{"color", "width", "dash"}``): the same keys."""
    T = OptionTranslator
    out = dict(base)
    for name, val in subs:
        if name == "lstyle":
            b = scheme.style_bundle("line", val) or {}
            if b.get("line"):
                out["color"] = b["line"]
            if b.get("line_width") is not None:
                out["width"] = float(b["line_width"])
            if b.get("line_dash") is not None:
                out["dash"] = list(b["line_dash"] or [])
        elif name == "lcolor":
            out["color"] = _dash_gbar_colour(val, scheme, out.get("color")) \
                or out.get("color")
        elif name == "lwidth":
            try:
                out["width"] = T.translate_lwidth(
                    str(val), default_px=out.get("width"))
            except ValueError:
                pass
        elif name == "lpattern":
            try:
                out["dash"] = list(T.translate_lpattern(str(val)) or [])
            except ValueError:
                pass
    return out


def _dash_gbar_look(options, scheme, n_series, mapper=None, fam=None):
    """A bar plot's look (WP-52 GB-3, GB-4, GB-2): per series the fill
    and the outline the scheme gives graph bar (``SchemeParser.bar_fill``
    and ``bar_line``, the bar colour cycle at ``intensity bar`` and
    ``intensity bar_line``), for *n_series* series, the outline's width
    (``linewidth pbar``) and whether the category axis draws tick marks
    (``axisstyle bar_group``).

    The plot's own options then apply (``gb_opts``, D103): ``pcycle(#)``
    cycles the colours after # series; ``intensity()`` and
    ``lintensity()`` shade the fills and the outlines from the scheme's
    full colours; each ``bar(#, ...)`` changes series #: ``color()``
    (both), ``fcolor()``, ``fintensity()``, ``lcolor()``, ``lwidth()``,
    ``lpattern()``, ``lstyle()`` and ``bstyle(p#)`` (series #'s scheme
    look).  A width another series does not share makes ``line_widths``
    (one a series); a dashed outline is ``line_dashes`` ``{series:
    dash}`` with ``dash_colors`` and ``dash_widths``, the series' own
    outline then clear.  ``lalign()`` is not drawn: Bokeh strokes a
    shape on its edge only.

    *fam* gives another family's shapes the same reading (a box graph,
    ``_gbox_look``): ``fill``, ``line`` and ``full`` (the colours per
    series, the last at no intensity), ``fill_intensity``,
    ``line_intensity``, ``line_width``, ``option`` (the name of its
    ``bar(#, ...)``) and ``shade_typed`` (a typed colour is filled at
    ``fill_intensity`` too)."""
    opts = options.get("gb_opts") or {}
    fam = fam or {
        "fill": scheme.bar_fill, "line": scheme.bar_line,
        "full": scheme.p_bar_colors,
        "fill_intensity": scheme.bar_fill_intensity,
        "line_intensity": scheme.bar_line_intensity,
        "line_width": scheme.bar_line_width, "option": "bar"}
    n = len(fam["fill"])
    if opts.get("pcycle"):
        n = max(1, min(n, int(opts["pcycle"])))
    idx = [i % n for i in range(max(1, n_series))]
    full = list(fam["full"])
    blend = GlyphMapper._blend_intensity
    white = bool(getattr(scheme, "naturally_white", True))

    def shade(amount, default):
        how, v = amount
        return default * float(v) if how == "mul" else float(v) / 100.0
    fi = shade(opts["intensity"], fam["fill_intensity"]) \
        if opts.get("intensity") else None
    li = shade(opts["lintensity"], fam["line_intensity"]) \
        if opts.get("lintensity") else None
    fill = [fam["fill"][i] if fi is None else blend(full[i], fi, white)
            for i in idx]
    line = [fam["line"][i] if li is None else blend(full[i], li, white)
            for i in idx]
    width = [float(fam["line_width"]) for _i in idx]
    dash = {}
    for num, pairs in opts.get(fam["option"]) or []:
        si = int(num) - 1
        if not 0 <= si < len(idx):
            continue
        subs = _dash_gbar_subs(pairs)
        for name, val in subs:
            if name == "bstyle":
                m = re.fullmatch(r"p([1-9][0-9]?)", str(val).strip())
                if m and int(m.group(1)) <= len(fam["fill"]):
                    j = int(m.group(1)) - 1
                    fill[si], line[si] = fam["fill"][j], fam["line"][j]
            elif name in ("color", "fcolor"):
                c = _dash_gbar_colour(val, scheme, fill[si])
                if c:
                    # A box's typed colour is filled at the family's
                    # intensity, as its p# colour is (measured: box(1,
                    # color(green)) under stcolor fills #80c080).
                    fill[si] = (blend(c, fam["fill_intensity"], white)
                                if fam.get("shade_typed") else c)
                    if name == "color":
                        line[si] = c
            elif name == "fintensity":
                v = OptionTranslator.stata_number(str(val).lstrip("*"))
                if v is not None:
                    fill[si] = blend(fill[si], v if str(val).strip().startswith("*")
                                     else v / 100.0, white)
        st = _dash_gbar_stroke(subs, scheme, {
            "color": line[si], "width": width[si], "dash": []})
        line[si], width[si] = st["color"], st["width"]
        if st["dash"]:
            dash[si] = st["dash"]
    look = {"fill": fill, "line": line,
            "line_width": fam["line_width"],
            "ticks": scheme.bar_axis["bar_group"][1]}
    if any(w != width[0] for w in width):
        look["line_widths"] = width
    if dash:
        look["line_dashes"] = dash
        look["dash_colors"] = {si: line[si] for si in dash}
        look["dash_widths"] = {si: width[si] for si in dash}
        look["line"] = [("rgba(0,0,0,0)" if i in dash else c)
                        for i, c in enumerate(line)]
        look["key_line"] = line
    return look


#: A named text style a label option takes: the scheme's size and colour
#: keys of that name (``gsize heading``, ``color heading``).
def _dash_gbar_textstyle(scheme, name):
    """``(css size or None, colour or None)`` of the text style *name*
    (``labstyle(heading)``, ``tstyle(heading)``): the scheme's ``gsize``
    and ``color`` keys of that name; ``(None, None)`` for a name the
    scheme has no size for."""
    key = str(name).strip()
    props = getattr(scheme, "_props", {})
    if not re.fullmatch(r"[a-z_0-9]{1,40}", key) or (
            "gsize " + key) not in props:
        return None, None
    return (scheme._gsize("gsize " + key),
            scheme._color("color " + key) if ("color " + key) in props
            else None)


#: axis(style())'s axis styles by the name's last word: (draws its
#: line, its ticks, its grid; None: as the scheme draws that axis's).
_DASH_GBAR_AXISSTYLES = {
    "default": (True, True, None), "withgrid": (True, True, True),
    "nogrid": (True, True, False), "noline": (False, True, False),
    "notick": (True, False, False), "nolinetick": (False, False, False)}


def _dash_gbar_row_look(o, scheme, big=False, lying=False):
    """One category row's look from an over()'s (or yvaroptions()'s)
    ``label()`` and ``axis()`` suboptions (*o*: the level as dash's
    grammar stored it, ``lbl`` and ``ax``), in ``_dash_cat_axis``'s
    words.  *big* is an outer over()'s row, whose default text is the
    scheme's big tick label; *lying* is graph hbar, whose category
    axis is the upright one.  ``label(grid)`` is the row's grid
    (``grid`` with ``grid_color``, ``grid_width`` and ``grid_dash``:
    the scheme's major grid, or ``glcolor()``, ``glwidth()``,
    ``glpattern()`` and ``glstyle()``, a line style); ``axis(style())`` an axis
    style's line, ticks and grid; ``axis(range())`` numbers the
    category scale, 0 to 100, reaches (``range``)."""
    T = OptionTranslator
    row = {}
    base_size = scheme.bar_super_label_size if big else None
    tick_px = None
    tick = {"color": getattr(scheme, "tick_color", "#000000"),
            "width": getattr(scheme, "tick_line_width", 1), "dash": []}
    grid = {"color": scheme.grid_color, "width": scheme.grid_line_width,
            "dash": list(scheme.major_grid_dash or [])}
    tick0, grid0 = dict(tick), dict(grid)
    pos = "outside"
    for name, val in _dash_gbar_subs(o.get("lbl")):
        if name == "angle":
            v = T.stata_number(str(val))
            names = {"horizontal": 0, "vertical": 90, "rvertical": -90,
                     "forty_five": 45, "rhorizontal": 180, "stdarrow": 0}
            deg = v if v is not None else names.get(str(val).strip())
            if deg is not None:
                row["label_angle"] = math.radians(float(deg))
        elif name == "labsize":
            dflt = _dash_gbar_css_px(
                base_size or scheme._gsize("gsize tick_label", "8pt"))
            row["label_size"] = "%gpx" % round(
                _dash_gbar_px(val, "text", dflt), 2)
        elif name == "labcolor":
            c = _dash_gbar_colour(val, scheme)
            if c:
                row["label_color"] = c
        elif name == "labgap":
            row["standoff"] = int(round(_dash_gbar_px(val, "text", 5)))
        elif name == "labstyle":
            size, colour = _dash_gbar_textstyle(scheme, val)
            if size:
                row["label_size"] = size
            if colour:
                row["label_color"] = colour
        elif name in ("nolabels", "nolabel"):
            row["nolabels"] = True
        elif name == "labels":
            row["nolabels"] = False
        elif name == "alternate":
            row["stagger"] = True
        elif name == "ticks":
            row["ticks"] = True
        elif name == "noticks":
            row["ticks"] = False
        elif name == "tstyle":
            # The tick style: minor is the scheme's minor tick and its
            # label (measured: label 67.5, tick 22.44 of 3240 units).
            if str(val).strip() == "minor":
                row["ticks"] = True
                row["label_size"] = scheme._gsize("gsize minortick_label")
                tick_px = _dash_gbar_px(
                    scheme._props.get("gsize minortick", "half_tiny"),
                    "text", 3)
            elif str(val).strip() == "major":
                row["ticks"] = True
        elif name == "tlstyle":
            tick = _dash_gbar_stroke([("lstyle", val)], scheme, tick)
        elif name == "tlcolor":
            tick = _dash_gbar_stroke([("lcolor", val)], scheme, tick)
        elif name == "tlwidth":
            tick = _dash_gbar_stroke([("lwidth", val)], scheme, tick)
        elif name == "tlength":
            tick_px = _dash_gbar_px(val, "text", 5)
        elif name == "tposition":
            pos = str(val).strip()
        elif name == "grid":
            # nogrid takes nothing back: grid with nogrid draws the grid
            # in either order (measured 07dec2026).
            row["grid"] = True
        elif name in ("glcolor", "glwidth", "glpattern", "glstyle"):
            if name == "glstyle" and not scheme.style_bundle(
                    "line", str(val).strip()):
                # A line style Stata does not know (glstyle(minor),
                # measured 07dec2026): its plain line, black, thin and
                # solid.
                grid = {"color": "#000000", "dash": [],
                        "width": T.translate_lwidth("thin")}
            else:
                grid = _dash_gbar_stroke([("l" + name[2:], val)], scheme,
                                         grid)
    # axis(style()): the named axis style's line, ticks and grid, in
    # the scheme's look; label()'s ticks, grid and colours then draw
    # nothing (measured 07dec2026: a name Stata does not know is the
    # default style).
    style = None
    for name, val in _dash_gbar_subs(o.get("ax")):
        if name == "style":
            style = str(val).strip()
    if style is not None:
        kind = style.rsplit("_", 1)[-1]
        s_line, s_ticks, s_grid = _DASH_GBAR_AXISSTYLES.get(
            kind, (True, True, None))
        if s_grid is None:
            s_grid = bool(scheme.draw_major_vgrid if lying
                          else scheme.draw_major_hgrid)
        tick, grid, tick_px, pos = dict(tick0), dict(grid0), None, "outside"
        row.pop("label_color", None)
        row["ticks"], row["grid"], row["line"] = s_ticks, s_grid, s_line
    if row.get("grid"):
        row["grid_color"], row["grid_width"], row["grid_dash"] = (
            grid["color"], grid["width"], grid["dash"])
    if row.get("ticks"):
        row["tick_color"], row["tick_width"] = tick["color"], tick["width"]
        if tick_px is None:
            tick_px = _dash_gbar_px(scheme._props.get("gsize tick", "tiny"),
                                    "text", 5)
        ln = int(round(tick_px))
        row["tick_out"], row["tick_in"] = (
            (0, ln) if pos == "inside" else
            (int(round(ln / 2.0)), int(round(ln / 2.0)))
            if pos == "crossing" else (ln, 0))
    line = {"color": getattr(scheme, "axis_line_color", "#000000"),
            "width": getattr(scheme, "axis_line_width", 1), "dash": []}
    subs = _dash_gbar_subs(o.get("ax"))
    for name, val in subs:
        if name == "off":
            row["off"] = True
        elif name == "on":
            row["off"] = False
        elif name == "noline":
            row["line"] = False
        elif name == "line":
            row["line"] = True
        elif name == "noextend":
            row["noextend"] = True
        elif name in ("extend", "fextend"):
            row["noextend"] = False
        elif name == "alternate":
            row["alternate"] = True
        elif name == "outergap":
            row["outergap"] = _dash_gbar_px(val, "text", 0)
        elif name == "range":
            # The category scale runs 0 to 100; range() widens it
            # (measured 07dec2026).
            nums = [OptionTranslator.stata_number(w)
                    for w in str(val).split()]
            row["range"] = [float(v) for v in nums if v is not None]
    new = _dash_gbar_stroke(subs, scheme, line)
    if new != line:
        row["line_color"], row["line_width"], row["line_dash"] = (
            new["color"], new["width"], new["dash"])
    return row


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
    row = _dash_shape_row(plot.get("type"))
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
    # The category scale: the bars' whole, widened by axis(range()).
    held[cat] = list(held.get(cat) or []) + [
        float(v) for v in (getattr(r, "_dash_shape_range", None)
                           or axis["range"])]
    fig._dash_scale_values = held
    # The value axis's side is the family's own scheme key (`yesno
    # swap_<family>_scaleaxis': right or above under economist), not
    # twoway's alt_yaxes or alt_xaxes; yalternate then turns it round.
    vaxis = (fig.xaxis if val == "x" else fig.yaxis)[0]
    far = fig.above if val == "x" else fig.right
    if (vaxis in far) != (bool(mapper.scheme.swap_scaleaxis.get(
            r._dash_shape_spec.get("kind")))
            != bool((options.get("gb_flags") or {}).get("yalternate"))):
        _dash_axis_alternate(fig, vaxis)
    # Its line and ticks are the with-grid axis style's (bar and box
    # scales, and a dot scale under a with-grid scheme), and the
    # categories' line the group axis style's.
    scheme = mapper.scheme
    if r._dash_shape_spec.get("kind") != "dot" or scheme.dot_scale_grid:
        line, ticks = scheme.scale_axis[val]
        if not line:
            vaxis.axis_line_color = None
        if not ticks:
            vaxis.major_tick_line_color = None
            vaxis.minor_tick_line_color = None
            vaxis.major_tick_out = vaxis.minor_tick_out = 0
    r._dash_shape_axes[0].axis_line_color = (
        scheme.axis_line_color if scheme.bar_axis["bar_group"][0] else None)
    margins = dict(getattr(fig, "_dash_margin", None) or {})
    pair = _dash_margin_pair(margins.get(val)) if val in margins else None
    lo = axis.get("value_min")
    spec = r._dash_shape_spec
    P = spec["prefix"] + "_"
    d = r.data_source.data
    if (P + "ci_lo") in d:
        # A confidence interval widens the scale and leaves the rule to
        # the bars: an interval's end below 0 is the plot's edge, with
        # no margin (gbar_option_geometry_truth.json o_cibase).
        ends = [float(v) for c in ("base", "end") for v in d[P + c]
                if v == v]
        lo = min(ends) if ends else lo
    # (A box stands on no base: both ends keep the margin.)
    if pair is not None and spec.get("kind") != "box" and (
            spec.get("exclude0") or (lo is not None and lo >= 0)):
        # yreverse turns the scale round, and the margin's sides with it.
        margins[val] = ((pair[1], 0.0)
                        if (options.get("gb_flags") or {}).get("yreverse")
                        else (0.0, pair[1]))
        fig._dash_margin = margins
    if spec.get("exclude0") and spec.get("kind") == "bar" \
            and not (spec.get("flags") or {}).get("stack"):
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
    main = r._dash_shape_axes[0]
    for model in r._dash_shape_axes:
        k = getattr(model, "_dash_cat_level", 0)
        mine = getattr(model, "_dash_cat_look", None) or {}
        if model is not main:
            scheme.apply_to_axis(model)
            model.axis_line_color = None
            model.major_tick_line_color = None
            model.minor_tick_line_color = None
            if axis["orient"] != "h":
                # Upright bars: no room for the tick that is not drawn
                # (the rows are 187.68 of 3240 units apart in Stata's
                # picture, 25 px at the default size).  Lying bars keep
                # it: their label columns then stand where Stata's do,
                # within 1 px.
                model.major_tick_out = model.minor_tick_out = 0
            if k > 0:
                model.major_label_text_font_size = scheme.bar_super_label_size
                model.major_label_text_color = scheme.bar_super_label_color
        # The row's own look (label() and axis(), D103), after the
        # scheme's.
        for key, prop in (("label_size", "major_label_text_font_size"),
                          ("label_color", "major_label_text_color"),
                          ("label_angle", "major_label_orientation"),
                          ("standoff", "major_label_standoff")):
            if mine.get(key) is not None:
                setattr(model, prop, mine[key])
        if mine.get("ticks"):
            model.major_tick_line_color = mine.get("tick_color") or "#000000"
            model.major_tick_line_width = mine.get("tick_width") or 1
            model.major_tick_out = mine.get("tick_out", 0)
            model.major_tick_in = mine.get("tick_in", 0)
        if mine.get("off") or mine.get("line") is False:
            model.axis_line_color = None
        elif mine.get("line") or mine.get("line_color"):
            model.axis_line_color = (mine.get("line_color")
                                     or scheme.axis_line_color)
            model.axis_line_width = (mine.get("line_width")
                                     or scheme.axis_line_width)
        if mine.get("line_color") and mine.get("line") is not False \
                and not mine.get("off"):
            model.axis_line_width = mine["line_width"]
            model.axis_line_dash = mine.get("line_dash") or []
        if mine.get("noextend") and model.ticker.ticks:
            model.bounds = (min(model.ticker.ticks), max(model.ticker.ticks))
    # The row look is the last word on these axes: the axis code that
    # runs after the layers must leave what is set here.
    fig._dash_cat_rows = [(m, getattr(m, "_dash_cat_look", None) or {})
                          for m in r._dash_shape_axes]


#: A bar label's text from its value (WP-52 GB-3): the shipped Stata
#: formatter under the args fmt and dp, between the args pre and post;
#: nothing for an empty slot.
_DASH_GBAR_LABEL_JS = (
    "return (typeof x === 'number' && isFinite(x))"
    " ? pre + dash_fmt_text(x, fmt, null, dp, null).trim() + post : '';",
    "return Array.from(xs, x => (typeof x === 'number' && isFinite(x))"
    " ? pre + dash_fmt_text(x, fmt, null, dp, null).trim() + post : '');")
#: blabel(bar)'s default format (measured on 07dec2026: 4564.5, 5967.63,
#: 6429.23, 5913, 19.8269, 6.1e+06 and .019827 are %8.0g's texts).
_DASH_GBAR_LABEL_FMT = "%8.0g"
#: What blabel() writes and the shapes' column it reads: a number through
#: the formatter, or a text as it stands.
_DASH_GBAR_LABEL_WHAT = {"bar": ("value", True), "total": ("end", True),
                         "name": ("yvar", False), "group": ("g1", False)}


#: blabel(placement())'s compass points as (east, north) of the place
#: (measured 07dec2026; Stata's compassdirstyle names).
_DASH_GBAR_COMPASS = {
    "n": (0, 1), "north": (0, 1), "top": (0, 1),
    "ne": (1, 1), "neast": (1, 1),
    "e": (1, 0), "east": (1, 0), "right": (1, 0),
    "se": (1, -1), "seast": (1, -1),
    "s": (0, -1), "south": (0, -1), "bottom": (0, -1),
    "sw": (-1, -1), "swest": (-1, -1),
    "w": (-1, 0), "west": (-1, 0), "left": (-1, 0),
    "nw": (-1, 1), "nwest": (-1, 1),
    "c": (0, 0), "center": (0, 0)}
#: The tag of every bar label's glyph, whose box grows with the page.
_DASH_BLABEL_TAG = "dash_blabel"

#: The tag of a bar label's box drawn at a size of its own.
_DASH_MLABEL_BOX_TAG = "dash_mlabel_box"


#: The height BokehJS gives a bar label's one line of digits, over its
#: font's size (measured 08dec2026 in Chrome: an 11.99 px label with 11 px
#: of padding above and below drew a 31 px box).
_DASH_GBAR_TEXT_BOX = 0.75


def _dash_label_room(fig, scheme, graph_opts):
    """Draw the graph's margin on the side *fig*'s bar labels grow
    towards inside the figure, so a label Stata writes in that margin is
    drawn (BUGS.md, 08dec2026: ``blabel(bar, box height(8))`` wrote
    "6429.23" over the tallest bar 84 of 3,240 units from the graph's
    top; the margin was page space outside the canvas, which cut it).

    The side (``fig._dash_label_side``, set by ``_dash_gbar_labels``:
    top, right for lying bars) loses its share of ``fig._dash_gmargin``
    and the figure's border there gains the scheme's margin in px of the
    graph's smaller side, followed at every drawn size as
    graphregion(margin())'s is.  Only when nothing else is drawn on that
    side (a title or a legend there already gives the room and a border
    is a minimum, not an addition), and not under by().  Returns True
    when the margin moved."""
    side = getattr(fig, "_dash_label_side", None)
    gm = getattr(fig, "_dash_gmargin", None)
    go = graph_opts or {}
    if side not in ("top", "right") or not gm \
            or str(go.get("by") or "").strip():
        return False
    held = list(getattr(fig, "above" if side == "top" else "right", None)
                or [])
    title = getattr(fig, "title", None)
    if side == "top" and title is not None and getattr(
            fig, "title_location", "above") == "above":
        held.append(title)
    for m in held:
        if getattr(m, "visible", True) and (
                not hasattr(m, "text") or str(m.text or "").strip()):
            return False
    sch = scheme if scheme is not None else SchemeParser.fallback()
    i = {"right": 1, "top": 3}[side]
    try:
        rel = float(sch.graph_margin_sides[i])
    except (TypeError, ValueError, IndexError):
        return False
    gx = getattr(sch, "graphsize_x", None) or 5.5
    gy = getattr(sch, "graphsize_y", None) or 4.0
    box = _dash_graph_box_in(go, gx, gy) or (float(gx), float(gy))
    add = rel / 100.0 * min(box) * 96.0
    if not (float(gm[i]) > 0 and math.isfinite(add) and add >= 1):
        return False
    name = "min_border_" + side
    cur = getattr(fig, name)
    if cur is None:
        cur = fig.min_border or 0
    new = int(round(cur + add))
    setattr(fig, name, new)
    gm = [float(v) for v in gm]
    gm[i] = 0.0
    fig._dash_gmargin = gm
    sides = list((getattr(fig, "_dash_gm_item", None) or {}).get("sides")
                 or [])
    sides.append([name, rel, int(new - cur)])
    _dash_graph_follow(fig, "sides", sides)
    return True


def _dash_shape_textbox(mapper, fig, r, subs, size, colour):
    """A text option's box for the shapes of *r* (blabel(), a pie's
    plabel() and ptext()): Stata's textbox suboptions *subs* (pairs, as
    ``_dash_gbar_subs(..., box=True)`` answers) over the scheme's *size*
    (css) and *colour*.

    ``tstyle()``, ``size()`` and ``color()`` are the text's;
    ``width()`` and ``height()`` size its box, ``justification()`` and
    ``alignment()`` place the text in it, ``box`` draws it (``fcolor()``,
    ``lcolor()``, ``lwidth()``, ``lpattern()``, ``lstyle()``,
    ``margin()``; ``bcolor()`` is both colours) and ``orientation()``
    turns the text.  Returns a namespace: ``sub`` (the suboptions),
    ``size``, ``size_px``, ``colour``, ``typed`` (``placement()``'s
    word), ``where(at, hx, vy, ax, ay)`` -- the glyph's place for the
    compass point (hx, vy) of the text from *at* (``{"x", "y"}``) moved
    (ax, ay) px, with the frame of a box drawn at a size of its own --
    and ``add(text, placed, col, **more)``, which draws *text* there on
    the shapes' source (the renderer joins ``r._dash_shape_label_sets``,
    a sized box ``r._dash_shape_label_boxes``; *more* are glyph
    properties)."""
    import types
    from bokeh.models import GlyphRenderer, Text
    T = OptionTranslator
    scheme = mapper.scheme
    sub = dict(subs)
    size_px = _dash_gbar_css_px(size)
    if sub.get("tstyle"):
        css, col = _dash_gbar_textstyle(scheme, sub["tstyle"])
        size, colour = css or size, col or colour
        size_px = _dash_gbar_css_px(size)
    if sub.get("size"):
        size_px = _dash_gbar_px(sub["size"], "text", size_px)
        size = "%gpx" % round(size_px, 2)
    if sub.get("color"):
        colour = _dash_gbar_colour(sub["color"], scheme, colour) or colour
    # The text's box: its size when width() or height() gives one
    # (relative units, as a text size is), else the text's own.
    wide = (_dash_gbar_px(sub["width"], "text", 0) if sub.get("width")
            else None) or None
    high = (_dash_gbar_px(sub["height"], "text", 0) if sub.get("height")
            else None) or None
    boxed = bool(sub.get("box")) and not sub.get("nobox")
    if boxed and wide and not high:
        high = size_px
    typed = str(sub.get("placement") or "").strip().lower()
    just = str(sub.get("justification") or "center").strip().lower()
    align = str(sub.get("alignment") or "middle").strip().lower()


    def where(at, hx, vy, ax, ay):
        where = dict(at, x_offset=ax, y_offset=ay,
                     text_align={1: "left", 0: "center", -1: "right"}[hx],
                     text_baseline={1: "bottom", 0: "middle", -1: "top"}[vy])
        frame = None
        if wide:
            x0 = ax + {1: 0.0, 0: -wide / 2.0, -1: -wide}[hx]
            where["text_align"] = just if just in ("left", "right") \
                else "center"
            where["x_offset"] = x0 + {"left": 0.0, "right": wide}.get(
                where["text_align"], wide / 2.0)
        if high and (wide or not boxed):
            y0 = ay + {1: -high, 0: -high / 2.0, -1: 0.0}[vy]
            where["text_baseline"] = {"top": "top", "middle": "middle"}.get(
                align, "bottom")
            where["y_offset"] = y0 + {"top": 0.0, "middle": high / 2.0}.get(
                align, high)
        if boxed and wide:
            # The box at its size: a text of no size whose padding is
            # the box, centred on the box's centre.
            frame = dict(at, x_offset=x0 + wide / 2.0,
                         y_offset=y0 + high / 2.0, text_align="center",
                         text_baseline="middle")
        return where, frame
    box = {}
    if sub.get("box") and not sub.get("nobox"):
        # bcolor() is the box's fill and its line; the b spellings and
        # the plain ones are read in the order typed.
        edge = {"color": "#000000", "width": T.translate_lwidth("thin"),
                "dash": []}
        fillc = "#ffffff"
        for name, val in subs:
            if name in ("bcolor", "fcolor"):
                fillc = _dash_gbar_colour(val, scheme, fillc) or fillc
            if name == "bcolor":
                name = "lcolor"
            edge = _dash_gbar_stroke([(name, val)], scheme, edge)
        pad = 0
        if sub.get("margin"):
            sides = scheme.margin_sides(str(sub["margin"]).strip()) or []
            nums = [float(v) for v in sides if not isinstance(v, tuple)]
            pad = int(round(max(nums or [0]) * T.PT_PER_RS * T.PX_PER_PT))
        box = dict(background_fill_color=fillc,
                   border_line_color=edge["color"],
                   border_line_width=edge["width"],
                   border_line_dash=edge["dash"], padding=pad)
    for name in ("_dash_shape_label_sets", "_dash_shape_label_boxes"):
        if getattr(r, name, None) is None:
            setattr(r, name, [])

    def add(text, placed, col, **more):
        where, frame = placed
        own = dict(box)
        if frame is not None:
            # width(): the box is drawn at its size, under the text.
            fg = dict(frame, text=dict(value=" "), text_font_size="1px",
                      text_alpha=0,
                      tags=[_DASH_MLABEL_TAG, _DASH_MLABEL_BOX_TAG,
                            _DASH_BLABEL_TAG],
                      **dict(box, padding=dict(
                          left=int(round(wide / 2.0)),
                          right=int(round(wide / 2.0)),
                          top=int(round(high / 2.0)),
                          bottom=int(round(high / 2.0)))))
            fr = GlyphRenderer(
                data_source=r.data_source, glyph=Text(**fg),
                selection_glyph=Text(**fg), nonselection_glyph=Text(**fg),
                level="annotation",
                tags=[_DASH_MLABEL_TAG, _DASH_MLABEL_BOX_TAG])
            fr._dash_label_col = col
            fr._dash_box_size = (wide, high)
            fig.renderers.append(fr)
            r._dash_shape_label_boxes.append(fr)
            own = {}
        elif box and high:
            # height() alone: the text's own box, as high as asked,
            # the text placed in it by alignment().
            spare = max(0.0, high - _DASH_GBAR_TEXT_BOX * size_px)
            top = {"top": 0.0, "middle": spare / 2.0}.get(align, spare)
            own = dict(box, padding=dict(
                left=pad, right=pad, top=int(round(top)) + pad,
                bottom=int(round(spare - top)) + pad))
        glyph = dict(where, text=text, text_font_size=size,
                     text_color=colour,
                     tags=[_DASH_MLABEL_TAG, _DASH_BLABEL_TAG], **own)
        glyph.update(more)
        if str(sub.get("orientation") or "").strip() in ("vertical",
                                                         "rvertical"):
            glyph["angle"] = math.radians(
                90 if sub["orientation"].strip() == "vertical" else -90)
        lab = GlyphRenderer(
            data_source=r.data_source, glyph=Text(**glyph),
            selection_glyph=Text(**glyph), nonselection_glyph=Text(**glyph),
            level="annotation", tags=[_DASH_MLABEL_TAG])
        lab._dash_label_col = col
        fig.renderers.append(lab)
        r._dash_shape_label_sets.append(lab)
        return lab
    return types.SimpleNamespace(
        sub=sub, size=size, size_px=size_px, colour=colour, typed=typed,
        where=where, add=add)


def _dash_gbar_labels(mapper, fig, r, options, look):
    """Draw ``blabel()`` (WP-52 GB-3, GB-2, D-52-06.f): ``Text`` glyphs
    tagged ``_DASH_MLABEL_TAG`` on the shapes' own source, so a recount
    moves and rewrites the labels with the bars.

    ``blabel(bar)`` writes each bar's value in ``%8.0g`` (the shipped
    formatter, through a transform; ``format()`` gives another),
    ``blabel(total)`` a stack's running total, ``blabel(name)`` the y
    variable's text and ``blabel(group)`` the first over()'s category.
    ``position()`` is ``outside`` (the scheme's default: beyond the
    bar's end by the label gap), ``inside`` (within the end), ``center``
    or ``base``; ``gap()``, ``size()``, ``color()``, ``tstyle()``,
    ``orientation()``, ``prefix()`` and ``suffix()`` are the text's;
    ``box`` draws the text's box, with ``fcolor()``, ``lcolor()``,
    ``lwidth()``, ``lpattern()``, ``lstyle()`` and ``margin()``
    (``bcolor()`` is both colours).  ``cilower`` and ``ciupper`` write a
    confidence interval's ends at the ends.

    ``placement()`` is the compass point of the text from that place
    (measured 07dec2026: ``n`` stands on it, ``s`` hangs from it, ``e``
    starts at it, ``w`` ends at it, ``c`` is centred on it; outside and
    at the base the default is ``n``, ``e`` for lying bars; inside
    ``s``, ``w`` for lying bars; a word Stata does not know is ``e``).
    ``width()`` and ``height()`` size the text's box, which the compass
    point then places; ``justification()`` and ``alignment()`` place
    the text in it, and ``box`` draws it at that size (a renderer of
    its own under the text, in ``r._dash_shape_label_boxes``).
    ``bmargin()``, ``bexpand`` and ``nobexpand`` change nothing in
    Stata's picture.  Returns the first
    renderer, or None when the plot asks for no label; all of them are
    ``r._dash_shape_label_sets``."""
    from bokeh.models import CustomJSTransform, GlyphRenderer, Text
    from bokeh.transform import transform
    T = OptionTranslator
    scheme = mapper.scheme
    bl = (options.get("gb_opts") or {}).get("blabel")
    if not bl:
        # A plot stored before gb_opts: the raw text.
        raw = [str(w) for w in (options.get("gb_look") or {}).get("blabel")
               or []]
        bl = [raw[-1].split(",")[0].strip(), []] if raw else None
    r._dash_shape_label_sets = []
    if not bl or bl[0] not in _DASH_GBAR_LABEL_WHAT:
        return None
    # The side the labels grow towards: _dash_label_room gives them the
    # graph's margin there to be drawn in.
    fig._dash_label_side = ("right" if r._dash_shape_axis["orient"] == "h"
                            else "top")
    what, subs = bl[0], _dash_gbar_subs(bl[1], box=True)
    sub = dict(subs)
    P = r._dash_shape_spec["prefix"] + "_"
    horiz = r._dash_shape_axis["orient"] == "h"
    tb = _dash_shape_textbox(
        mapper, fig, r, subs, scheme.bar_label_size,
        getattr(scheme, "bar_label_color", None) or "#000000")
    size_px, typed = tb.size_px, tb.typed
    gap = scheme.bar_label_gap_px
    if sub.get("gap"):
        gap = _dash_gbar_px(sub["gap"], "text", gap)
    pos = str(sub.get("position") or scheme.bar_label_pos).strip()
    if pos not in ("outside", "inside", "center", "base"):
        pos = "outside"
    cache = getattr(mapper, "_fmt_models", None)
    fmt = str(sub.get("format") or _DASH_GBAR_LABEL_FMT)

    def text_of(col, number):
        if not number:
            return P + col
        return transform(P + col, CustomJSTransform(
            args={"fmt": fmt, "dp": _dash_cache_dp(cache),
                  "pre": str(sub.get("prefix") or ""),
                  "post": str(sub.get("suffix") or "")},
            func=_DASH_FMT_JS + _DASH_GBAR_LABEL_JS[0],
            v_func=_DASH_FMT_JS + _DASH_GBAR_LABEL_JS[1]))

    def place(col, out, mid=False):
        # *out*: +1 beyond the value (up, or right), -1 before it.
        # (hx, vy): the compass point, east and north positive.
        if typed:
            hx, vy = _DASH_GBAR_COMPASS.get(typed, (1, 0))
        elif mid:
            hx, vy = 0, 0
        else:
            hx, vy = (out, 0) if horiz else (0, out)
        ax = (0 if mid else out * gap) if horiz else 0
        ay = 0 if (horiz or mid) else -out * gap
        at = (dict(x=P + col, y=P + "pos") if horiz
              else dict(x=P + "pos", y=P + col))
        return tb.where(at, hx, vy, ax, ay)
    r._dash_shape_label_boxes = []

    def add(col, number, placed):
        return tb.add(text_of(col, number), placed, P + col)
    col, number = _DASH_GBAR_LABEL_WHAT[what]
    placed = (place("end", 1) if pos == "outside" else
              place("end", -1) if pos == "inside" else
              place("mid", 0, mid=True) if pos == "center" else
              place("base", 1))
    first = add(col, number, placed)
    has_ci = (P + "ci_lo") in r.data_source.data
    if sub.get("cilower") and has_ci:
        add("ci_lo", True, place("ci_lo", -1))
    if sub.get("ciupper") and has_ci:
        add("ci_hi", True, place("ci_hi", 1))
    r._dash_shape_labels = first
    return first


def _dash_gbar_ci(mapper, fig, r, options, look):
    """Draw a (meanci) statistic's confidence interval (WP-52 GB-2): one
    segment on the shapes' own source, from ``ci_lo`` to ``ci_hi`` at
    each bar's centre, with a ``Whisker``'s cap at both ends, in the
    scheme's ci line
    (``color ci_line``, ``linewidth ci``; measured #a0a0a0, 9.72 of 3240
    units, caps 43.2 across) unless ``ciline()`` gives another colour,
    width, pattern or style.  A recount moves it with the bars.  Returns
    the segment's renderer, or None when no statistic is a meanci."""
    from bokeh.models import TeeHead, Whisker
    P = r._dash_shape_spec["prefix"] + "_"
    if (P + "ci_lo") not in r.data_source.data:
        return None
    T = OptionTranslator
    scheme = mapper.scheme
    colour, _alpha = scheme._band_color("color ci_line", "#808080")
    base = {"color": colour or "#808080",
            "width": scheme._bounded_lwidth(
                "linewidth ci", T.translate_lwidth("medium")), "dash": []}
    st = _dash_gbar_stroke(
        _dash_gbar_subs((options.get("gb_opts") or {}).get("ciline")),
        scheme, base)
    # The caps: 43.2 of 3240 units across, 1.33 of Stata's relative units.
    cap = max(1, int(round(1.3333 * T.PT_PER_RS * T.PX_PER_PT)))
    line = dict(line_color=st["color"], line_width=st["width"],
                line_dash=st["dash"])
    horiz = r._dash_shape_axis["orient"] == "h"
    # The interval's line is a layer of its own, so the value scale and
    # its tick marks reach the intervals' ends as they reach the bars'
    # (Stata's axis runs to 10,000 over an interval that ends at 9,259:
    # gbar_option_geometry_truth.json o_cibase); the whisker draws the
    # caps alone.
    pos, low, high = P + "pos", P + "ci_lo", P + "ci_hi"
    plain = dict(line_color=st["color"], line_width=st["width"],
                 source=r.data_source, view=r.view)
    seg = (fig.segment(x0=low, y0=pos, x1=high, y1=pos, **plain)
           if horiz else
           fig.segment(x0=pos, y0=low, x1=pos, y1=high, **plain))
    # A pattern is set on the glyph: the figure reads a list as a column.
    seg.glyph.line_dash = st["dash"]
    w = Whisker(source=r.data_source, base=pos, lower=low, upper=high,
                dimension="width" if horiz else "height",
                upper_head=TeeHead(size=cap, **line),
                lower_head=TeeHead(size=cap, **line), level="annotation",
                line_alpha=0)
    fig.add_layout(w)
    r._dash_shape_ci = seg.glyph
    r._dash_shape_ci_caps = w
    return seg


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
    fills, lines = look["fill"], look.get("key_line") or look["line"]
    # A key's outline is its series' own: bar(1, lwidth(thick)) thickens
    # the first key's edge, lpattern() dashes it (pair gbar-opt-bar).
    widths = look.get("line_widths") or [look.get("line_width", 1)]
    dashes = look.get("line_dashes") or {}
    nan = [float("nan")]
    keys = []
    for i, text in enumerate(labels):
        sw = fig.quad(left=nan, right=nan, top=nan, bottom=nan,
                      fill_color=fills[i % len(fills)],
                      line_color=lines[i % len(lines)],
                      line_width=float(widths[i % len(widths)]),
                      legend_label=str(text) or " ",
                      name="%sshape_key_%d" % (_DASH_SWATCH_PREFIX,
                                               len(fig.renderers)))
        if dashes.get(i % len(fills)):
            # Set on the glyph: the glyph method reads a list as a column.
            sw.glyph.line_dash = list(dashes[i % len(fills)])
        sw._dash_key_glyph = True
        # a swatch the key box's size (_dash_key_painter)
        sw._dash_key_box = True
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
    # Under by(): the whole graph's rows, whose categories every panel
    # keeps (set by the renderer's panel loop).
    look["whole"] = getattr(self, "_dash_by_whole", None)
    # Each category row's own look: an over()'s label() and axis(), and
    # yvaroptions()'s for the row showyvars adds.
    flags = options.get("gb_flags") or {}
    lying = row["orient"] == "h"
    rows = {k: _dash_gbar_row_look(o, self.scheme, big=k > 0, lying=lying)
            for k, (_var, o) in enumerate(options.get("gb_over") or [])}
    rows[-1] = _dash_gbar_row_look(
        (options.get("gb_opts") or {}).get("yvar") or {}, self.scheme,
        lying=lying)
    look["rows"] = rows
    look["alternate"] = bool(flags.get("xalternate")) or any(
        r.get("alternate") for r in rows.values())
    return spec, look


# ---------------------------------------------------------------------------
# graph dot (WP-52 GD-2)
# ---------------------------------------------------------------------------

#: The tag of a dot graph's guide: the dots, the line or the rectangle
#: of every line, drawn under the markers.
_DASH_GDOT_GUIDE_TAG = "dash_gdot_guide"
#: The x range the guide is drawn on: 0 at the plot's left edge, 1 at
#: its right, so the guide spans the plot whatever the value scale.
_DASH_GDOT_GUIDE_RANGE = "dash_gdot_guide"
#: marker()'s and dots()'s suboptions dash draws, as twoway's marker
#: options read them (gdot_truth.json: the rest draw nothing).
_DASH_GDOT_MARKER_OPTS = {
    "msymbol": "msymbol", "symbol": "msymbol", "mcolor": "mcolor",
    "msize": "msize", "msangle": "msangle", "mfcolor": "mfcolor",
    "mlcolor": "mlcolor", "mlwidth": "mlwidth", "mstyle": "mstyle",
    "mlstyle": "mlstyle"}
#: A marker's properties a series may have of its own.
_DASH_GDOT_MARKER_KEYS = ("marker", "size", "fill_color", "fill_alpha",
                          "line_color", "line_alpha", "line_width", "angle")


def _gdot_marker_of(mapper, base, subs):
    """One marker's look: *base* (``marker``, ``size``, ``fill_color``,
    ``line_color``, ``line_width``) after the marker suboptions *subs*
    (pairs, in the order typed), read as twoway's marker options are
    (``GlyphMapper._apply_marker_opts`` on a renderer that is never
    drawn): the properties of ``_DASH_GDOT_MARKER_KEYS``, and ``defs``,
    the shapes dash draws itself (a diamond is ``@dash_diamond``)."""
    from bokeh.models import ColumnDataSource, GlyphRenderer, Scatter
    nan = [float("nan")]
    probe = GlyphRenderer(
        data_source=ColumnDataSource({"x": nan, "y": nan}),
        glyph=Scatter(x="x", y="y", **base))
    opts = {}
    for name, val in subs or []:
        if str(name) in _DASH_GDOT_MARKER_OPTS and val is not True:
            opts[_DASH_GDOT_MARKER_OPTS[str(name)]] = str(val)
    if opts:
        mapper._apply_marker_opts(probe, opts, traits=(False, 1.0))
    g = probe.glyph
    out = {}
    for k in _DASH_GDOT_MARKER_KEYS:
        v = getattr(g, k)
        out[k] = v if isinstance(v, (int, float, str)) or v is None else \
            getattr(v, "value", v)
    out["defs"] = dict(g.defs or {})
    return out


def _gdot_look(scheme, options, mapper):
    """A dot graph's look (WP-52 GD-2, gdot_truth.json): ``markers``, one
    look a series for fifteen series -- the scheme's plot symbol and
    size in the series' colour, outlined at ``linewidth p``
    (markerstyle p#dot has no key of its own), cycling after
    ``pcycle(#)`` series, then every ``marker(#, ...)`` of that series in
    the order typed -- and ``guide``: ``type`` (``linetype()``: dot,
    line or rectangle), ``ndots``, ``extend`` (no ``noextendline``),
    ``low`` and ``high`` (``lowextension()`` and ``highextension()``,
    percent of the guide's span), the guide's own suboptions (``dots``,
    ``lines``, ``rectangles``) and ``rwidth``."""
    opts = options.get("gb_opts") or {}
    flags = options.get("gb_flags") or {}
    n = 15
    if opts.get("pcycle"):
        n = max(1, min(n, int(opts["pcycle"])))
    typed = {}
    for num, pairs in opts.get("marker") or []:
        typed.setdefault(int(num) - 1, []).extend(pairs or [])
    markers = []
    for i in range(15):
        j = i % n
        colour = scheme.default_color(j, "scatter")
        markers.append(_gdot_marker_of(mapper, dict(
            marker="circle", size=float(scheme.default_marker_size(j)),
            fill_color=colour, line_color=colour,
            line_width=float(scheme.dot_mark_line_width)), typed.get(i)))
    return {
        "markers": markers,
        "ticks": scheme.bar_axis["bar_group"][1],
        "guide": {
            "type": str(opts.get("linetype") or scheme.dot_type),
            "ndots": int(opts["ndots"]) if opts.get("ndots") is not None
            else int(scheme.dot_num_dots),
            "extend": not flags.get("noextendline"),
            "low": float(opts.get("lowextension",
                                  scheme.dot_extend_low) or 0.0),
            "high": float(opts.get("highextension",
                                   scheme.dot_extend_high) or 0.0),
            "dots": opts.get("dots") or [],
            "lines": opts.get("lines") or [],
            "rectangles": opts.get("rectangles") or [],
            "rwidth": opts.get("rwidth")}}


def _gdot_markers(fig, src, P, look, paint):
    """A dot layer's markers (WP-52 GD-2): one ``Scatter`` on the shapes'
    source *src*, a marker at each shape's value on its line, the look
    by series from ``look["markers"]`` (*paint* turns a list a series
    into a property read from the series' number; a property every
    series shares is set plainly).  Returns the renderer."""
    marks = look["markers"]

    def by_series(key, of=lambda v: v):
        vals = [of(m[key]) for m in marks]
        return vals[0] if all(v == vals[0] for v in vals) else paint(vals)
    dim = lambda a: min(1.0 if a is None else float(a),  # noqa: E731
                        _NONSELECTION_ALPHA)
    r = fig.scatter(
        x=P + "end", y=P + "pos", source=src,
        marker=by_series("marker"), size=by_series("size"),
        fill_color=by_series("fill_color"),
        fill_alpha=by_series("fill_alpha"),
        line_color=by_series("line_color"),
        line_alpha=by_series("line_alpha"),
        line_width=by_series("line_width"), angle=by_series("angle"),
        nonselection_fill_alpha=by_series("fill_alpha", dim),
        nonselection_line_alpha=by_series("line_alpha", dim))
    # the shapes dash draws itself, by name (pair gdot-marker: a
    # diamond with no definition draws nothing)
    defs = {}
    for m in marks:
        defs.update(m.get("defs") or {})
    if defs:
        r.glyph.defs = defs
    r.tags = ["dash_gdot"]
    return r


def _gdot_guide_positions(lo, hi, lines, ndots, ends=None):
    """The guide's dots (``linetype(dot)``, gdot_truth.json): for each of
    *lines* (their places on the category scale) *ndots* + 1 dots from
    *lo* to *hi*, equally spaced, the first on *lo* and the last on
    *hi*; none for *ndots* below 1.  With *ends* ``(a, b)``, the ends
    after ``lowextension()`` and ``highextension()``, the dots keep that
    spacing and run from *a* to *b* instead: Stata adds or leaves out
    whole dots (d_low: 5 percent of 100 dots is 5 more).  Returns
    ``(x, y)``."""
    n = int(ndots)
    if n < 1:
        return [], []
    step = (hi - lo) / n
    a, b = ends if ends is not None else (lo, hi)
    first = int(math.ceil((a - lo) / step - 1e-6)) if step else 0
    last = int(math.floor((b - lo) / step + 1e-6)) if step else n
    xs = [lo + step * i for i in range(first, last + 1)]
    return ([x for _y in lines for x in xs],
            [float(y) for y in lines for _x in xs])


def _gdot_guide(mapper, fig, r, options, look):
    """Draw a dot graph's guide under its markers (WP-52 GD-2): one
    renderer tagged ``_DASH_GDOT_GUIDE_TAG`` with a row for every line
    of the graph, a category with no value included, as Stata draws it.

    The guide lies across the plot on an x range of its own that runs 0
    to 1 over the plot's width, so it spans the plot whatever the value
    scale shows.  With ``noextendline`` it runs between the scale's
    margins instead (the same for every line, not to the marker).
    ``lowextension()`` and ``highextension()`` lengthen it by that
    percent of its span at each end, or shorten it when negative; the
    part beyond the plot's edge is not drawn (Bokeh keeps a glyph inside
    its plot), which is noted.

    ``linetype(dot)``: ``ndots()`` + 1 dots a line in the scheme's dot
    (``SchemeParser.dots_style``) after ``dots()``, read as twoway's
    marker options; ``linetype(line)``: a line in ``color dot_line`` and
    ``linewidth dot_line`` after ``lines()``; ``linetype(rectangle)``: a
    rectangle ``rwidth()`` tenths of a line's slot high (``gsize
    dot_rectangle``), filled ``color dot_area`` and outlined ``color
    dot_arealine`` at ``linewidth dot_area``, after ``rectangles()``
    (``lcolor()`` beside ``lwidth()`` draws nothing, as in Stata).
    Returns the renderer, also ``r._dash_gdot_guide``; None when the
    guide has nothing to draw."""
    from bokeh.models import ColumnDataSource, Range1d
    T = OptionTranslator
    scheme = mapper.scheme
    g = look["guide"]
    spec, axis = r._dash_shape_spec, r._dash_shape_axis
    P = spec["prefix"] + "_"
    lines = sorted({float(v) for v in r.data_source.data[P + "pos"]
                    if v == v})
    lo, hi = 0.0, 1.0
    if not g["extend"]:
        pair = _dash_margin_pair(
            (getattr(fig, "_dash_margin", None) or {}).get("x"))
        if pair is not None:
            lo, hi = float(pair[0]), 1.0 - float(pair[1])
    span = hi - lo
    base = (lo, hi)
    lo, hi = lo - span * g["low"] / 100.0, hi + span * g["high"] / 100.0
    if lo < -1e-9 or hi > 1 + 1e-9:
        _dash_warn_once(
            "gdot_extension",
            "dash: lowextension() and highextension() are drawn to the "
            "plot's edge; the part beyond it is not drawn")
    ranges = dict(fig.extra_x_ranges or {})
    ranges[_DASH_GDOT_GUIDE_RANGE] = Range1d(start=0.0, end=1.0)
    fig.extra_x_ranges = ranges
    on = dict(x_range_name=_DASH_GDOT_GUIDE_RANGE,
              name="%sgdot_guide_%d" % (_DASH_SWATCH_PREFIX,
                                        len(fig.renderers)))
    gr = None
    if g["type"] == "line":
        st = _dash_gbar_stroke(
            _dash_gbar_subs(g["lines"]), scheme,
            {"color": scheme.dot_line_color,
             "width": scheme.dot_line_width, "dash": []})
        src = ColumnDataSource({"x0": [lo] * len(lines),
                                "x1": [hi] * len(lines), "y": lines})
        gr = fig.segment(x0="x0", x1="x1", y0="y", y1="y", source=src,
                         line_color=st["color"], line_width=st["width"],
                         **on)
        gr.glyph.line_dash = list(st["dash"])
    elif g["type"] == "rectangle":
        rs = scheme.dot_rectangle_rs
        if g["rwidth"] is not None:
            try:
                rs = abs(T.resolve_size(
                    str(g["rwidth"]), "text", rs * T.PT_PER_RS)
                    / T.PT_PER_RS)
            except ValueError:
                _dash_style_note("rwidth", str(g["rwidth"]), "size",
                                 cls="gsize")
                rs = T._GSIZE_RS["medium"]
        # a tenth of a line's slot for each unit of the size
        # (gdot_truth.json d_rw5: rwidth(5) is half the slot)
        half = float(axis.get("width") or 1.0) * rs / 20.0
        subs = _dash_gbar_subs(g["rectangles"])
        if any(k == "lwidth" for k, _v in subs):
            subs = [(k, v) for k, v in subs if k != "lcolor"]
        fill = scheme.dot_area_color
        edge = {"color": scheme.dot_area_line_color,
                "width": scheme.dot_area_line_width, "dash": []}
        white = bool(getattr(scheme, "naturally_white", True))
        for name, val in subs:
            if name in ("color", "fcolor"):
                c = _dash_gbar_colour(val, scheme, fill)
                if c:
                    fill = c
                    if name == "color":
                        edge["color"] = c
            elif name == "fintensity":
                v = T.stata_number(str(val).lstrip("*"))
                if v is not None:
                    fill = GlyphMapper._blend_intensity(
                        fill, v if str(val).strip().startswith("*")
                        else v / 100.0, white)
        edge = _dash_gbar_stroke(subs, scheme, edge)
        src = ColumnDataSource({
            "x0": [lo] * len(lines), "x1": [hi] * len(lines),
            "y0": [y - half for y in lines],
            "y1": [y + half for y in lines]})
        gr = fig.quad(left="x0", right="x1", bottom="y0", top="y1",
                      source=src, fill_color=fill,
                      line_color=edge["color"], line_width=edge["width"],
                      **on)
        gr.glyph.line_dash = list(edge["dash"])
    else:
        xs, ys = _gdot_guide_positions(base[0], base[1], lines,
                                       g["ndots"],
                                       ends=(max(lo, 0.0), min(hi, 1.0)))
        if xs:
            st = scheme.dots_style()
            kw = dict(x="x", y="y", source=ColumnDataSource(
                          {"x": xs, "y": ys}),
                      marker=st["marker"],
                      size=float(st["size"]) * float(st["factor"]),
                      fill_color=st["fill"], line_color=st["line"],
                      line_width=float(st["line_width"]), **on)
            if st["fill_alpha"] is not None:
                kw["fill_alpha"] = st["fill_alpha"]
            if st["hollow"]:
                kw["fill_alpha"] = 0.0
            if st["line_alpha"] is not None:
                kw["line_alpha"] = st["line_alpha"]
            gr = fig.scatter(**kw)
            opts = {}
            for name, val in g["dots"]:
                if str(name) in _DASH_GDOT_MARKER_OPTS and val is not True:
                    opts[_DASH_GDOT_MARKER_OPTS[str(name)]] = str(val)
            if opts:
                mapper._apply_marker_opts(gr, opts,
                                          traits=(st["hollow"], 1.0))
    if gr is not None:
        gr.tags = [_DASH_GDOT_GUIDE_TAG]
        gr._dash_key_glyph = True
        rends = list(fig.renderers)
        rends.remove(gr)
        rends.insert(rends.index(r), gr)
        fig.renderers = rends
    r._dash_gdot_guide = gr
    return gr


def _gdot_value_axis(mapper, fig, r, options, look):
    """Finish a dot layer's two scales (WP-52 GD-2): graph bar's rule
    (``_dash_gbar_value_axis``: no margin at the value scale's low end
    when every value is at or above 0, or under exclude0), the value
    scale reaching 0 unless exclude0, as Stata's does (gdot_truth.json
    d_base, d_ex0, d_neg).  The value axis has no grid, whatever the
    scheme draws for an axis and with ylabel(, grid) too: Stata draws
    none on a dot graph (d_base under stcolor, d_ylabgrid), but under a
    scheme whose ``axisstyle dot_scale_horiz`` is a with-grid style
    (economist)."""
    sch = mapper.scheme
    for g in fig.xgrid:
        g.grid_line_color = sch.grid_color if sch.dot_scale_grid else None
        g.minor_grid_line_color = None
    if not r._dash_shape_spec.get("exclude0"):
        # 0 is a value of the scale, which its ticks are counted over
        # (a source of its own, read through the axis plan as a fit's
        # evaluated extent is; a filter move leaves it).
        from bokeh.models import ColumnDataSource
        r._dash_eval_extent = {"letter": "x",
                               "source": ColumnDataSource({"v": [0.0]})}
    _dash_gbar_value_axis(mapper, fig, r, options, look)


def _gdot_legend(mapper, fig, r, options, look):
    """Give a dot layer its legend keys (WP-52 GD-2), as
    ``_dash_gbar_legend`` gives a bar layer's: one a series, the series'
    label with its marker as the swatch (a marker with no place),
    which the legend keys at the marker's own width as it keys a twoway
    marker (pair gdot-yvars: Stata's key is its marker, not a
    symxsize() box)."""
    labels = list((r._dash_shape_axis.get("series") or {}).get("labels")
                  or [])
    nan = [float("nan")]
    keys = []
    for i, text in enumerate(labels):
        m = look["markers"][i % len(look["markers"])]
        sw = fig.scatter(x=nan, y=nan, legend_label=str(text) or " ",
                         name="%sshape_key_%d" % (_DASH_SWATCH_PREFIX,
                                                  len(fig.renderers)), **m)
        sw._dash_key_glyph = True
        # a marker key: as wide as its marker (_dash_key_painter)
        sw._dash_key_marker = True
        keys.append((str(text), sw))
    r._dash_shape_keys = keys
    return keys


def _shapes_gdot(self, row, fig, source, yvar, xvar, options, view, color_idx):
    """Stata's graph dot (WP-52 GD-2): the engine's spec for kind dot
    and the look of the guide and of the markers.  The lines are laid
    out as bars are, in the scheme's dot gaps: a category's y variables
    share one line (``relsize dot_gap``, -100 percent of a slot) unless
    ``linegap(#)`` parts them (# - 100) or ``bargap()`` says otherwise,
    which wins; ``outergap()`` is the room at the ends.  Under
    ``stack`` a variable's marker stands at the sum of its value and
    those before it on the line, the page function's pile
    (gdot_truth.json d_stack)."""
    scheme = self.scheme
    spec, look = _shapes_gbar(self, row, fig, source, yvar, xvar, options,
                              view, color_idx)
    opts = options.get("gb_opts") or {}
    spec["kind"] = "dot"
    geo = {"bar_gap": scheme.dot_gap, "group_gap": scheme.dot_group_gap,
           "supgroup_gap": scheme.dot_supgroup_gap,
           "outer_gap": scheme.dot_outer_gap}
    if opts.get("bargap") is not None:
        geo["bar_gap"] = float(opts["bargap"])
    elif opts.get("linegap") is not None:
        geo["bar_gap"] = float(opts["linegap"]) - 100.0
    if opts.get("outergap"):
        how, n = opts["outergap"]
        geo["outer_gap"] = (scheme.dot_outer_gap * float(n) if how == "mul"
                            else float(n))
    spec["geometry"] = geo
    dots = _gdot_look(scheme, options, self)
    for k in ("build_options", "whole", "rows", "alternate"):
        dots[k] = look[k]
    g = dots["guide"]
    if g["type"] == "dot":
        P = spec.get("prefix", _DASH_RP) + "_"
        dots["count"] = lambda shapes, n: n + len(
            {v for v in shapes[P + "pos"] if v == v}) * max(0, g["ndots"])
    dots["noun"] = "dots"
    return spec, dots


# ---------------------------------------------------------------------------
# graph box and graph hbox (WP-53 BH-2)
# ---------------------------------------------------------------------------

def _gbox_look(options, scheme, mapper):
    """A box graph's look (WP-53 BH-2; box_geometry_truth.json and the
    probes of 09dec2026): per series the fill (the p# colour at
    ``intensity box``) and the outline (the p# colour, ``linewidth p``),
    after ``intensity()``, ``lintensity()``, ``pcycle()`` and each
    ``box(#, ...)`` as graph bar reads ``bar(#, ...)``
    (``_dash_gbar_look``); ``markers``, the values outside, one look a
    series: the scheme's plot symbol and size in the series' colour,
    then every ``marker(#, ...)`` of that series; ``whisker``, set under
    ``cwhiskers``: the scheme's ``linestyle box_whiskers`` after
    ``lines()`` (without ``cwhiskers`` the whiskers are the box's
    outline and ``lines()`` changes nothing, as in Stata); and
    ``median``: under ``medtype(cline)`` the scheme's ``linestyle
    box_median`` after ``medline()``; under ``medtype(marker)`` a
    ``marker``, the scheme's ``markerstyle box_marker`` after
    ``medmarker()``; else the box's outline."""
    opts = options.get("gb_opts") or {}
    flags = options.get("gb_flags") or {}
    look = _dash_gbar_look(options, scheme, 15, mapper, fam={
        "fill": scheme.box_fill, "line": scheme.box_line,
        "full": scheme.p_colors,
        "fill_intensity": scheme.box_fill_intensity,
        "line_intensity": 1.0,
        "line_width": scheme.box_line_width, "option": "box",
        "shade_typed": True})
    typed = {}
    for num, pairs in opts.get("marker") or []:
        typed.setdefault(int(num) - 1, []).extend(pairs or [])
    n = 15
    if opts.get("pcycle"):
        n = max(1, min(n, int(opts["pcycle"])))
    look["markers"] = []
    for i in range(15):
        j = i % n
        colour = scheme.box_line[j % len(scheme.box_line)]
        look["markers"].append(_gdot_marker_of(mapper, dict(
            marker="circle", size=float(scheme.default_marker_size(j)),
            fill_color=colour, line_color=colour,
            line_width=float(scheme.box_line_width)), typed.get(i)))

    def stroke(style, subs):
        b = scheme.style_bundle("line", style) or {}
        return _dash_gbar_stroke(_dash_gbar_subs(subs), scheme, {
            "color": b.get("line") or "#000000",
            "width": float(b.get("line_width") or scheme.box_line_width),
            "dash": list(b.get("line_dash") or [])})
    if flags.get("cwhiskers"):
        look["whisker"] = stroke(scheme.box_whisker_style, opts.get("lines"))
    medtype = str(opts.get("medtype") or scheme.box_medtype)
    if medtype == "cline":
        look["median"] = stroke(scheme.box_median_style, opts.get("medline"))
    elif medtype == "marker":
        ring = scheme.style_bundle("line", "refmarker") or {}
        base = _gdot_marker_of(mapper, dict(
            marker="circle", size=float(scheme.default_marker_size(0)),
            fill_color=scheme.box_marker_fill,
            line_color=scheme.box_marker_line,
            line_width=float(ring.get("line_width")
                             or scheme.box_line_width)),
            [("msymbol", scheme.box_marker_symbol),
             ("msize", scheme.box_marker_size)])
        defs = base.pop("defs", None) or {}
        mk = _gdot_marker_of(mapper, {
            k: v for k, v in base.items() if v is not None},
            opts.get("medmarker"))
        mk["defs"] = dict(defs, **(mk.get("defs") or {}))
        look["median"] = {"marker": {k: v for k, v in mk.items()
                                     if v is not None}}
    look["ticks"] = scheme.bar_axis["bar_group"][1]
    return look


def _gbox_names(options):
    """A box graph's y variables as Stata names them (WP-53 BH-2): each
    variable's label, or its name where it has none or under
    ``nolabel``, in the order typed."""
    options = options if isinstance(options, dict) else {}
    labels = options.get("gb_labels") or {}
    plain = bool((options.get("gb_flags") or {}).get("nolabel"))
    return [str(st[1]) if plain else str(labels.get(st[1]) or st[1])
            for st in options.get("gb_stats") or []]


def _gbox_value_title(options):
    """The value axis's default title of a box plot's options: the one
    variable's name (``_gbox_names``), and none for several, whose names
    are the legend's (box_geometry_truth.json b1, b4)."""
    names = _gbox_names(options)
    return names[0] if len(names) == 1 else ""


def _gbox_value_axis(mapper, fig, r, options, look):
    """Finish a box layer's two scales (WP-53 BH-2): graph bar's rule
    for the category scale and the axes' looks
    (``_dash_gbar_value_axis``; a box keeps the plot region's margin at
    both ends), the value scale reaching the nice numbers beyond the
    boxes, as Stata's does (measured 09dec2026: price, 3,291 to 15,906,
    is labelled 0 to 15,000; mpg, 12 to 41, 10 to 40; -price, -15,000
    to 0): those numbers are values of the scale, on a source of its
    own which a filter move leaves."""
    axis = r._dash_shape_axis
    lo, hi = axis.get("value_min"), axis.get("value_max")
    if lo is not None and hi is not None and lo == lo and hi == hi:
        ticks = _dash_natscale_ticks(lo, hi, 5) or []
        if ticks:
            from bokeh.models import ColumnDataSource
            r._dash_eval_extent = {
                "letter": "x" if axis["orient"] == "h" else "y",
                "source": ColumnDataSource(
                    {"v": [float(ticks[0]), float(ticks[-1])]})}
    _dash_gbar_value_axis(mapper, fig, r, options, look)


def _shapes_gbox(self, row, fig, source, yvar, xvar, options, view, color_idx):
    """Stata's graph box and graph hbox (WP-53 BH-2): graph bar's spec
    (``_shapes_gbar``) for kind box -- each y variable's median, the
    boxes laid out in the scheme's box gaps unless ``boxgap()`` (or
    ``bargap()``) and ``outergap()`` say otherwise, the caps
    ``alsize()`` percent of a box's width (67), an over()'s ``total``
    its extra category, ``yvaroptions(total)`` a last box of every
    variable's values together, ``nooutsides`` no value outside -- and
    the look (``_gbox_look``)."""
    scheme = self.scheme
    spec, bars = _shapes_gbar(self, row, fig, source, yvar, xvar, options,
                              view, color_idx)
    opts = options.get("gb_opts") or {}
    flags = options.get("gb_flags") or {}
    spec["kind"] = "box"
    geo = {"bar_gap": scheme.box_gap, "group_gap": scheme.box_group_gap,
           "supgroup_gap": scheme.box_supgroup_gap,
           "outer_gap": scheme.box_outer_gap}
    if opts.get("bargap") is not None:
        geo["bar_gap"] = float(opts["bargap"])
    if opts.get("outergap"):
        how, n = opts["outergap"]
        geo["outer_gap"] = (scheme.box_outer_gap * float(n) if how == "mul"
                            else float(n))
    if opts.get("alsize") is not None:
        geo["cap"] = float(opts["alsize"])
    spec["geometry"] = geo
    spec.pop("exclude0", None)
    spec["stats"] = [[st[0], st[1], name] for st, name in zip(
        spec["stats"], _gbox_names(options))]
    if ((opts.get("yvar") or {}).get("total")) and spec["stats"]:
        # yvaroptions(total): a last box of every variable's values
        # together, written as the first variable's are.
        pooled, first = _DASH_RP + "_ytotal", spec["stats"][0][1]
        spec["stats"].append([spec["stats"][0][0], pooled, "(total)"])
        spec.setdefault("yvar", {})["total"] = True
        for k in ("formats", "storage"):
            if isinstance(spec.get(k), dict) and first in spec[k]:
                spec[k][pooled] = spec[k][first]
    if flags.get("nooutsides"):
        spec["flags"]["nooutsides"] = True
    for (_var, e), (_v, o) in zip(spec["over"],
                                  options.get("gb_over") or []):
        if o.get("total"):
            e["total"] = True
    look = _gbox_look(options, scheme, self)
    for k in ("build_options", "whole", "rows", "alternate"):
        look[k] = bars[k]
    look["noun"] = "boxes"
    return spec, look


# ---------------------------------------------------------------------------
# graph pie (WP-53 PE-2)
# ---------------------------------------------------------------------------

#: The tag of a pie's slices.
_DASH_GPIE_TAG = "dash_gpie"

def _gpie_wedges(fig, src, P, look, fill, line):
    """One wedge a slice on the slices' source *src* (WP-53 PE-2): the
    page function's centre, radius and two edges (``cx``, ``cy``,
    ``rad``, ``a0``, ``a1``: counter-clockwise from the first to the
    second), filled and outlined by the slice's drawn place (*fill* and
    *line*, the layer's colour transforms), the outline
    ``look["line_width"]`` pixels wide.  A slice takes a click and a
    tooltip; Bokeh's box and lasso tools do not test a wedge (stated in
    the help).  Under ``look["hole"]`` (dash donut, WP-59) a slice is a
    ring's part, from the page function's inner radius ``rin`` out.
    Returns the renderer."""
    place = (dict(inner_radius=P + "rin", outer_radius=P + "rad")
             if look.get("hole") else dict(radius=P + "rad"))
    draw = fig.annular_wedge if look.get("hole") else fig.wedge
    r = draw(source=src, x=P + "cx", y=P + "cy",
             start_angle=P + "a0", end_angle=P + "a1",
             fill_color=fill, line_color=line,
             line_width=look.get("line_width", 1),
             nonselection_fill_alpha=_NONSELECTION_ALPHA,
             nonselection_line_alpha=_NONSELECTION_ALPHA, **place)
    r.tags = [_DASH_GPIE_TAG]
    return r


def _gpie_engine_spec(options, scheme=None):
    """The page function's spec for a pie plot's options (WP-53 PE-2):
    what dash's grammar stored under ``gb_stats`` (a sum a variable, or
    the one frequency), ``gb_over`` (the one over(), the slices then its
    categories; several levels are one over() of several variables, a
    slice a combination), ``gb_flags`` (``missing``, ``cw``, ``sort``,
    ``descending``, ``noclockwise``), ``gb_opts`` (``sort``: a variable
    the slices are ordered by; ``angle0``), ``gb_labels``, ``gb_formats``,
    ``gb_types`` and twoway's two weight keys, in ``dash_agg_shapes``'s
    words.  A variable's slice is named by its label, as Stata's legend
    names it.  The first slice's angle and the direction are the
    scheme's (``numstyle pie_angle``, ``yesno pie_clockwise``) unless
    the options say.

    ``pie(#, explode)`` and ``plabel()`` are the page function's too
    (``spec["pie"]["explode"]``: ``{"all": e, "by": {"<place>": e}}``;
    ``spec["pie"]["labels"]``: one ``{"which", "type", "texts", "fmt",
    "gap", "outside", "turn"}`` a ``plabel()``), their sizes in percent of the
    unexploded pie's diameter, as Stata reads them (measured 09dec2026:
    ``explode`` alone is ``gsize pie_explode``, a name its relative
    size; a label stands 2/3 of the radius out plus ``gap()``, at the
    radius under ``position(outside)``)."""
    flags = dict(options.get("gb_flags") or {})
    opts = options.get("gb_opts") or {}
    labels = options.get("gb_labels") or {}
    order = {}
    if opts.get("sort"):
        order["sort"] = {"by": "var", "var": str(opts["sort"])}
    elif flags.get("sort"):
        order["sort"] = {"by": "index", "k": 1}
    # descending reverses a sort; alone it changes nothing (measured).
    if flags.get("descending") and order:
        order["descending"] = True
    over, levels = [], options.get("gb_over") or []
    if levels:
        var, o = levels[0]
        e = dict(order, title=", ".join(
            str(lv[1].get("ttl") or lv[0]) for lv in levels))
        if len(levels) > 1:
            e["vars"] = [[lv[0], lv[1].get("lab") or None] for lv in levels]
        elif o.get("lab"):
            e["labels"] = o["lab"]
        over.append([var, e])
    wtype, wexp = _dash_weight_spec(options)
    spec = {
        "kind": "pie", "orient": "v",
        # A weighted frequency is the weights' sum: the engine's percent,
        # which the pie scales back (dash_shapes_pie).
        "stats": [["percent" if wtype and not s[1] else s[0], s[1],
                   (labels.get(s[1]) or s[1]) if s[1] else ""]
                  for s in options.get("gb_stats") or []],
        "over": over,
        "flags": dict({k: True for k in ("cw", "missing") if flags.get(k)},
                      **({"asyvars": True} if over else {})),
        "formats": dict(options.get("gb_formats") or {}),
        "storage": dict(options.get("gb_types") or {}),
        "pie": {
            "angle0": float(opts["angle0"]) if opts.get("angle0") is not None
            else float(getattr(scheme, "pie_angle", 90.0)),
            "counter": bool(flags.get("noclockwise"))
            or not getattr(scheme, "pie_clockwise", True)},
    }
    explode = {"by": {}}
    for num, pairs in opts.get("pie") or []:
        for name, val in _dash_gbar_subs(pairs):
            if name != "explode":
                continue
            far = (float(getattr(scheme, "pie_explode_rs", 0.0))
                   if val is True else _gpie_size(val, scheme, "pie_explode_rs"))
            if int(num) == 0:
                explode = {"all": far, "by": {}}
            else:
                explode["by"][str(int(num))] = far
    if "all" in explode or explode["by"]:
        spec["pie"]["explode"] = explode
    marks = []
    for num, what, texts, pairs in opts.get("plabel") or []:
        sub = dict(_dash_gbar_subs(pairs, box=True))
        mark = {"which": int(num), "type": str(what),
                "texts": [str(t) for t in texts or []]}
        if sub.get("format"):
            mark["fmt"] = str(sub["format"]).strip()
        gap = (_gpie_size(sub["gap"], scheme, "pie_label_gap_rs")
               if sub.get("gap")
               else float(getattr(scheme, "pie_label_gap_rs", 0.0)))
        if gap:
            mark["gap"] = gap
        if str(sub.get("position") or "").strip() == "outside":
            mark["outside"] = True
        turn = str(sub.get("orientation") or "").strip()
        if turn in ("vertical", "rvertical") and not int(num):
            mark["turn"] = math.radians(90 if turn == "vertical" else -90)
        marks.append(mark)
    if marks:
        spec["pie"]["labels"] = marks
    if not over and order:
        # Slices that are variables are sorted by size alone: sort(v)
        # is sort there (measured, pie_rules_truth.json srt_vars_v).
        spec["yvar"] = dict(order, sort={"by": "index", "k": 1}) \
            if "sort" in order else dict(order)
    if wtype:
        spec["weights"] = {"var": wexp, "kind": _DASH_GBAR_WEIGHTS[wtype]}
    return spec


#: A pie's outline in Stata's picture: 6 of the 3240 units of the
#: graph's height under every shipped scheme (wp53 trial T-53.10), in
#: Stata's relative units.
_DASH_GPIE_LINE_RS = 6.0 / 32.4


def _gpie_size(value, scheme, key):
    """A size a pie option names (``10``, ``large``, ``*2``) in Stata's
    relative units, which a pie reads as percent of its diameter; the
    scheme's *key* (``pie_explode_rs``, ``pie_label_gap_rs``) is what
    ``*#`` multiplies and what stands for a word that is no size."""
    T = OptionTranslator
    base = float(getattr(scheme, key, 0.0) or 0.0)
    try:
        return T.resolve_size(str(value), "text",
                              base * T.PT_PER_RS) / T.PT_PER_RS
    except ValueError:
        return base


def _gpie_colour(value, scheme, base=None):
    """A colour a pie option names as css, its opacity kept
    (``red%50`` is ``rgba(255,0,0,0.5)``); None when it names none."""
    T = OptionTranslator
    hx, alpha = T.parse_color_alpha(
        str(value), base=base if isinstance(base, str)
        and base.startswith("#") else None,
        **T.scheme_colour_context(scheme))
    if not hx or str(value).strip() == "none":
        return None
    if alpha is None or float(alpha) >= 1 or not re.fullmatch(
            r"#[0-9a-fA-F]{6}", hx):
        return hx
    return "rgba(%d,%d,%d,%g)" % (int(hx[1:3], 16), int(hx[3:5], 16),
                                  int(hx[5:7], 16), float(alpha))


#: What ``intensity(*#)`` multiplies on a pie: 0.8 under stcolor,
#: s2color and economist, whose ``intensity pie`` is 0.9 (measured
#: 09dec2026: ``intensity(*.5)`` fills at 0.4, ``intensity(*2)`` at 1.6).
_DASH_GPIE_MUL_BASE = 0.8

#: The least number of colours a pie's list holds once ``pie(#,
#: color())`` names a slice: a slice's place indexes the list, which
#: repeats past its end.
_DASH_GPIE_PLACES = 360


def _gpie_look(options, scheme, mapper=None):
    """A pie's look (WP-53 PE-2, PO-1): each slice filled with the
    scheme's p# colour at ``intensity pie`` (``SchemeParser.pie_fill``)
    and outlined in the p# colour itself, by its drawn place, the outline
    ``_DASH_GPIE_LINE_RS`` wide (measured under the 26 schemes).

    The plot's options then apply (``gb_opts``; measured 09dec2026):
    ``pcycle(#)`` repeats the colours after # slices; ``intensity(#)``
    fills at #/100 and ``intensity(*#)`` at ``_DASH_GPIE_MUL_BASE`` x #,
    the outlines unchanged; ``pie(#, color())`` paints the slice drawn
    #th (0: every slice), fill at the pie's intensity and outline, the
    last typed standing; ``line()`` changes nothing without a colour
    (``lcolor()`` or ``lstyle()``) and with one outlines every slice in
    it, ``lwidth()`` or the scheme's ``linewidth pie`` wide.  Stata
    strokes twice that width clipped to the slice, once under
    ``lalign(center)``: the width drawn here is Stata's stroke, on the
    slice's edge."""
    T = OptionTranslator
    opts = options.get("gb_opts") or {}
    blend = GlyphMapper._blend_intensity
    white = bool(getattr(scheme, "naturally_white", True))
    full = list(scheme.p_colors)
    n = len(full)
    if opts.get("pcycle"):
        n = max(1, min(n, int(opts["pcycle"])))
    shade = float(scheme.pie_fill_intensity)
    if opts.get("intensity"):
        how, v = opts["intensity"]
        shade = (_DASH_GPIE_MUL_BASE * float(v) if how == "mul"
                 else float(v) / 100.0)
        fill = [blend(c, shade, white) for c in full[:n]]
    else:
        fill = list(scheme.pie_fill)[:n]
    line = full[:n]
    width = _DASH_GPIE_LINE_RS * T.PT_PER_RS * T.PX_PER_PT
    typed = [(int(num), val) for num, pairs in opts.get("pie") or []
             for name, val in _dash_gbar_subs(pairs) if name == "color"]
    if typed:
        size = n * -(-max([_DASH_GPIE_PLACES] + [k for k, _v in typed]) // n)
        fill = [fill[i % n] for i in range(size)]
        line = [line[i % n] for i in range(size)]
        for num, val in typed:
            css = _gpie_colour(val, scheme)
            if not css:
                continue
            hx, alpha = T.parse_color_alpha(
                str(val), **T.scheme_colour_context(scheme))
            shaded = blend(hx, shade, white)
            if css.startswith("rgba("):
                shaded = "rgba(%d,%d,%d,%g)" % (
                    int(shaded[1:3], 16), int(shaded[3:5], 16),
                    int(shaded[5:7], 16), float(alpha))
            for i in (range(size) if num == 0 else [num - 1]):
                fill[i], line[i] = shaded, css
    subs = _dash_gbar_subs(opts.get("line"))
    colour = None
    stroke = {"color": None, "dash": [], "width": scheme._bounded_lwidth(
        "linewidth pie", T.translate_lwidth("medium"))}
    for name, val in subs:
        if name == "lcolor":
            colour = _gpie_colour(val, scheme) or colour
        elif name == "lstyle":
            st = _dash_gbar_stroke([(name, val)], scheme, stroke)
            if st["color"] and st["color"] != stroke["color"]:
                colour = st["color"]
        elif name == "lwidth":
            stroke = _dash_gbar_stroke([(name, val)], scheme, stroke)
    if colour:
        line = [colour for _c in line]
        centred = str(dict(subs).get("lalign") or "").strip() == "center"
        width = float(stroke["width"]) * (1.0 if centred else 2.0)
    return {"fill": fill, "line": line, "line_width": width,
            "noun": "slices"}


#: Keep a pie round and at Stata's size (WP-53 PE-2).  args: fig and rs,
#: the scheme's ``margin
#: piegraph_region`` in percent of the graph's smaller side.  The slices
#: have radius 1 round (0, 0); the pie's radius on screen is half the
#: frame's smaller side less that margin, so each range spans the frame's
#: side over that radius, and a reset comes back to it.
_DASH_GPIE_FRAME_JS = """
const iw = fig.inner_width, ih = fig.inner_height;
if (!(iw > 0 && ih > 0)) return;
const ow = fig.outer_width > 0 ? fig.outer_width : iw;
const oh = fig.outer_height > 0 ? fig.outer_height : ih;
const rad = Math.max(1, Math.min(iw, ih) / 2 - rs / 100 * Math.min(ow, oh));
const hx = iw / 2 / rad, hy = ih / 2 / rad;
const xr = fig.x_range, yr = fig.y_range;
if (xr.start !== -hx || xr.end !== hx)
    xr.setv({start: -hx, end: hx, reset_start: -hx, reset_end: hx});
if (yr.start !== -hy || yr.end !== hy)
    yr.setv({start: -hy, end: hy, reset_start: -hy, reset_end: hy});
"""


def _gpie_frame(mapper, fig, r, options, look):
    """Give a pie its plot region (WP-53 PE-2): no axis and no grid, and
    data units that are square at every drawn size.

    Stata draws the pie in the middle of the plot region with the radius
    half the region's smaller side less ``margin piegraph_region``
    (measured: 2.2% of the graph's smaller side, pie_geometry_truth.json:
    1509.81 of 3240 units under stcolor, 1347.3 below a title).  The
    slices have radius 1 round (0, 0), so the page sets the two ranges
    from the frame's drawn size (``_DASH_GPIE_FRAME_JS``, on every change
    of it): the ranges the build leaves are replaced at the first
    layout.  The graph's margin is ``margin piegraph`` (1.2%: the plot
    region starts 38.81 of 3240 units in).  Returns the callback."""
    from bokeh.models import CustomJS
    for ax in list(fig.xaxis) + list(fig.yaxis):
        ax.visible = False
    for g in list(fig.xgrid) + list(fig.ygrid):
        g.visible = False
    rs = float((mapper.scheme.pie_region_margin_sides or [2.2])[0])
    # The graph's own margin is the pie's key, not twoway's.
    if look.get("whole") is None:
        fig._dash_gmargin_rs = list(mapper.scheme.pie_margin_sides)
    cb = CustomJS(args={"fig": fig, "rs": rs}, code=_DASH_GPIE_FRAME_JS)
    cb.tags = ["dash_gpie_frame"]
    for prop in ("inner_width", "inner_height", "outer_width",
                 "outer_height"):
        fig.js_on_change(prop, cb)
    fig._dash_gpie_frame = cb
    return cb


#: The tag of a pie's free text (ptext()).
_DASH_GPIE_TEXT_TAG = "dash_gpie_text"


def _gpie_texts(mapper, fig, r, options, look):
    """Draw a pie's ``plabel()`` and ``ptext()`` (WP-53 PO-2), each
    through ``_dash_shape_textbox``, so the text suboptions are a bar
    label's.

    A ``plabel()`` is one text a slice on the slices' own source, at
    the page function's place and with its text (columns ``lx<k>``,
    ``ly<k>``, ``lt<k>`` of the kth ``plabel()``), so a recount moves
    and rewrites it; its text is the scheme's ``small_label``.  A
    ``ptext()`` is a text a point on a source of its own: the point is
    #a degrees counter-clockwise from three o'clock and #r percent of
    the unexploded pie's diameter from the pie's centre, and the text
    the scheme's ``text_option``.  Several texts are lines, a line the
    text's size apart plus ``linegap()``.  ``placement()`` is the
    compass point of the text from its place (centred when none is
    typed).  Returns the renderers (``r._dash_pie_texts``)."""
    import types
    from bokeh.models import ColumnDataSource
    T = OptionTranslator
    opts = options.get("gb_opts") or {}
    scheme = mapper.scheme
    P = r._dash_shape_spec["prefix"] + "_"

    def box_of(holder, pairs, style):
        subs = _dash_gbar_subs(pairs, box=True)
        size, colour = _dash_gbar_textstyle(scheme, style)
        tb = _dash_shape_textbox(mapper, fig, holder, subs,
                                 size or scheme.bar_label_size,
                                 colour or "#000000")
        hx, vy = (_DASH_GBAR_COMPASS.get(tb.typed, (1, 0)) if tb.typed
                  else (0, 0))
        apart = 1.0
        if tb.sub.get("linegap") and tb.size_px > 0:
            apart += _dash_gbar_px(tb.sub["linegap"], "text", 0) / tb.size_px
        return tb, hx, vy, apart

    def apart_of(pairs):
        return box_of(types.SimpleNamespace(
            data_source=None, _dash_shape_label_sets=[],
            _dash_shape_label_boxes=[]), pairs, "small_label")[3]
    made = []
    for k, (_num, _what, _texts, pairs) in enumerate(opts.get("plabel") or []):
        cols = [P + c + str(k) for c in ("lx", "ly", "lt", "la")]
        if cols[2] not in r.data_source.data:
            continue
        more = dict(text_line_height=apart_of(pairs))
        if cols[3] in r.data_source.data:
            # orientation() turns the first label alone (measured
            # 09dec2026): the page function's column holds the angle.
            pairs = [p for p in pairs if p[0] != "orientation"]
            more["angle"] = cols[3]
        tb, hx, vy, _apart = box_of(r, pairs, "small_label")
        made.append(tb.add(
            cols[2], tb.where(dict(x=cols[0], y=cols[1]), hx, vy, 0, 0),
            cols[2], **more))
    # Of several points, the first alone takes the suboptions; the
    # others take tstyle() (measured 09dec2026: color(), size(),
    # orientation(), placement() and box change the first text only).
    sets = []
    for points, pairs in opts.get("ptext") or []:
        sets.append((points[:1], pairs))
        if points[1:]:
            sets.append((points[1:], [p for p in pairs if p[0] == "tstyle"]))
    for points, pairs in sets:
        xs, ys, ts = [], [], []
        for deg, far, texts in points:
            a = math.radians(float(deg))
            xs.append(float(far) / 50.0 * math.cos(a))
            ys.append(float(far) / 50.0 * math.sin(a))
            ts.append("\n".join(str(t) for t in texts))
        if not ts:
            continue
        holder = types.SimpleNamespace(
            data_source=ColumnDataSource({"x": xs, "y": ys, "t": ts}),
            _dash_shape_label_sets=[], _dash_shape_label_boxes=[])
        tb, hx, vy, apart = box_of(holder, pairs, "text_option")
        lab = tb.add("t", tb.where(dict(x="x", y="y"), hx, vy, 0, 0), "t",
                     text_line_height=apart)
        for g in holder._dash_shape_label_sets + holder._dash_shape_label_boxes:
            g.tags = list(g.tags or []) + [_DASH_GPIE_TEXT_TAG]
        made.append(lab)
    r._dash_pie_texts = made
    return made


def _gpie_legend(mapper, fig, r, options, look):
    """Give a pie its legend keys (WP-53 PE-2), as ``_dash_gbar_legend``
    gives a bar layer's: one a slice in drawn order, the slice's label
    with a swatch in its fill and outline.  Stata keys a pie of one
    slice too: the figure is marked so the legend code draws it
    (``fig._dash_legend_always``)."""
    keys = _dash_gbar_legend(mapper, fig, r, options, look)
    fig._dash_legend_always = True
    return keys


def _shapes_gpie(self, row, fig, source, yvar, xvar, options, view, color_idx):
    """Stata's graph pie (WP-53 PE-2): the engine's spec for kind pie
    (``_gpie_engine_spec``) and the slices' look (``_gpie_look``)."""
    spec = _gpie_engine_spec(options, self.scheme)
    look = _gpie_look(options, self.scheme, self)
    look["build_options"] = getattr(self, "build_options", None)
    look["whole"] = getattr(self, "_dash_by_whole", None)
    return spec, look


#: The tag of a matrix's own models (cells, texts, axes) and the head of
#: its place columns: ``<prefix>_mx_x<j>`` is variable j's place across
#: column j, ``<prefix>_mx_y<j>`` its place down row j.
_DASH_GMATRIX_TAG = "dash_gmatrix"


#: The least share of the scheme's cell outline a matrix draws.
_DASH_GMATRIX_MIN_EDGE = 0.463


def _gmatrix_factor(scheme, k, iscale=""):
    """The size factor of a matrix of *k* variables a row (WP-53 MG-2):
    1 - slope1 * (1 - 1/k) up to the scheme's knot, falling as
    (knot/k) ** slope2 beyond (measured for 2 to 12 variables,
    matrix_layout_truth.json: .85, .8, .775, then 3.1/k under stcolor;
    ``half`` draws k - 1).  ``iscale(#)`` *iscale* is the factor itself
    and ``iscale(*#)`` a multiple of the automatic one (WP-53 MO-2;
    measured: iscale(1) draws the scheme's sizes, iscale(*1.5) 1.5 times
    the automatic ones); a word is not read, as Stata reads none."""
    s1 = float(scheme.matrix_slope1)
    knot = float(scheme.matrix_knot1)
    k = max(float(k), 1.0)
    f = 1.0 - s1 * (1.0 - 1.0 / min(k, knot))
    f = f * (knot / k) ** float(scheme.matrix_slope2) if k > knot else f
    raw = str(iscale or "").strip()
    try:
        v = float(raw[1:] if raw.startswith("*") else raw)
    except ValueError:
        return f
    if not (math.isfinite(v) and v > 0):
        return f
    return f * v if raw.startswith("*") else v


def _gmatrix_ticks(lo, hi, rule="", majors=()):
    """A matrix axis's marks over data running *lo* to *hi* (WP-53 MG-2,
    MO-2), as ``(values, texts)``: *texts* holds the values a rule gives
    a text of its own.

    No *rule* is Stata's ``#3``: natscale's ticks, Stata's own answer
    while the page is built in Stata (measured: price
    5,000 to 15,000, mpg 10 to 40, headroom 0 and 5, and Domestic's mpg
    10 to 30).  ``#n`` is natscale's for n, where ``#1`` is the data's
    two ends, as ``minmax`` is; ``none`` no mark; ``##n`` n - 1 marks
    between each two of *majors*; anything else a numlist, a quoted
    text after a value being that value's text."""
    rule = str(rule or "").strip()
    m = re.match(r"(##?)\s*(\d+)$", rule)
    if not rule or (m and m.group(1) == "#"):
        # Stata's own answer while the page is built in Stata (trunk's 5
        # to 23 is ticked 0 and 20; the model answers 0, 10, 20), else
        # the model's.
        k = int(m.group(2)) if m else 3
        return list((_dash_stata_oracle(lo, hi, k, "") if k > 1 else None)
                    or _dash_natscale_ticks(lo, hi, k) or []), {}
    if m:
        k, out = int(m.group(2)), []
        for a, b in zip(list(majors), list(majors)[1:]):
            out += [a + (b - a) * i / k for i in range(1, k)]
        return out, {}
    if rule == "none":
        return [], {}
    if rule == "minmax":
        return [lo, hi], {}
    values, texts = [], {}
    for tok in re.findall(r'"[^"]*"|\S+', rule):
        if tok.startswith('"'):
            if values:
                texts[values[-1]] = tok.strip('"')
            continue
        got, many, _bad = _dash_expand_numlist([tok])
        if not many:
            values += [float(v) for v in got]
    return values, texts


def _gmatrix_tline_at(values, a, b, pad):
    """Where tline()'s *values* fall across the first column, whose
    scale runs *a* to *b* inside a margin *pad* of the cell.  A value
    past the variable's ends is drawn where the scale puts it, in the
    cells beside (measured 11dec2026: price's 17,000 is drawn in the
    second column, 3,000 left of the first cell's edge)."""
    return [pad + (float(v) - a) / (b - a) * (1.0 - 2.0 * pad)
            for v in values]


#: A matrix's axis options: the direction each acts in and what it sets.
_DASH_GMATRIX_AXIS = {
    "ylabel": ("y", "label"), "xlabel": ("x", "label"),
    "tlabel": ("x", "label"), "ytick": ("y", "tick"),
    "xtick": ("x", "tick"), "ttick": ("x", "tick"),
    "ymtick": ("y", "mtick"), "xmtick": ("x", "mtick"),
    "tmtick": ("x", "mtick"), "ymlabel": ("y", "mlabel"),
    "xmlabel": ("x", "mlabel"), "tmlabel": ("x", "mlabel"),
    "yscale": ("y", "scale"), "xscale": ("x", "scale"),
    "tscale": ("x", "scale")}

#: The label suboptions a matrix draws, under their shortest spellings.
_DASH_GMATRIX_LABEL_SUBS = (
    ("angle", "ang"), ("labsize", "labs"), ("labcolor", "labc"),
    ("nolabels", "nolab"), ("labels", "lab"), ("format", "for"),
    ("grid", "grid"), ("nogrid", "nogrid"), ("glcolor", "glc"),
    ("glwidth", "glw"), ("glpattern", "glp"), ("tlcolor", "tlc"),
    ("labgap", "labg"), ("alternate", "alt"), ("tlength", "tl"),
    ("tposition", "tp"), ("tstyle", "tsty"), ("noticks", "notick"),
    ("ticks", "tick"))

#: yscale()'s and xscale()'s words a matrix draws beside ``off`` and
#: ``on``, under their shortest spellings (measured 11dec2026: the axis
#: line lies on the cells' outer edge, so ``noline`` and ``line`` change
#: nothing drawn until a colour, width or pattern is typed).
_DASH_GMATRIX_SCALE_SUBS = (
    ("noline", "noli"), ("line", "li"), ("lcolor", "lc"), ("lwidth", "lw"),
    ("lpattern", "lp"), ("titlegap", "titleg"))


def _gmatrix_axes(gm):
    """What a matrix's ``maxes()`` (every axis: scope ``all``) and the
    axis options typed bare (the first variable's axis: scope
    ``first``) ask for (WP-53 MO-2; measured 09dec2026), as a plan:

    ``rule``     ``{(direction, scope, kind): text}``, kind ``label``,
                 ``tick``, ``mtick`` or ``mlabel``
    ``format``   ``{(direction, scope): format}``: ``maxes()`` formats
                 every label of its direction, a bare ``ylabel(,
                 format())`` the first variable's, and ``yvarformat()``
                 or ``xvarformat()`` every label of the matrix
    ``style``    ``{direction: {...}}``: ``angle``, ``labsize``,
                 ``labcolor``, ``tlcolor`` and ``nolabels`` of every
                 label of that direction, typed in ``maxes()`` or bare
                 (measured: a bare ``ylabel(, angle(vertical))`` turns
                 every y axis's labels)
    ``grid``     ``{direction: [(name, value), ...]}`` a grid's line
                 suboptions, absent for no grid
    ``off``      ``{(direction, scope)}`` of ``xscale(off)``
    ``varlabel`` ``yvarlabel()``'s texts, ``tline`` ``[(values,
                 suboptions)]``, and ``left`` the words not drawn.
    ``scale``    ``{direction: {...}}``: ``noline``, ``lcolor``,
                 ``lwidth``, ``lpattern`` and ``titlegap`` of
                 ``yscale()`` and ``xscale()``
    ``ttitle``   ``ttitle()``'s text, drawn under the first column.

    ``style`` also holds ``labgap``, ``tlength``, ``tposition``,
    ``tstyle``, ``alternate`` and ``noticks`` (measured 11dec2026)."""
    plan = {"rule": {}, "format": {}, "style": {"x": {}, "y": {}},
            "grid": {}, "off": set(), "scale": {"x": {}, "y": {}},
            "ttitle": "", "varlabel": [], "tline": [], "left": []}
    for scope, pairs in (("all", gm.get("maxes")), ("first", gm.get("ax"))):
        for name, value in pairs or []:
            name = str(name)
            value = "" if value is True else str(value)
            parts = _dash_by_tokens_commas(value)
            head = parts[0].strip()
            subs = _dash_by_tokens(" ".join(parts[1:]).strip())
            if name == "yvarlabel":
                plan["varlabel"] = [t.strip('"') for t in re.findall(
                    r'"[^"]*"|\S+', head)]
            elif name in ("yvarformat", "xvarformat"):
                for o in ("x", "y") if head.split() else ():
                    plan["format"][(o, "all")] = head.split()[0]
            elif name == "tline":
                plan["tline"].append((_dash_numlist_floats(head), [
                    (m.group(1), m.group(2)) for m in (
                        re.match(r"(\w+)\((.*)\)$", t.strip(), re.S)
                        for t in subs) if m]))
            elif name == "ttitle":
                # The title of the first variable's axis: its text, one
                # line (a suboption is named and not drawn).
                plan["ttitle"] = " ".join(t.strip('"') for t in re.findall(
                    r'"[^"]*"|\S+', head))
                plan["left"] += ["ttitle(, %s)" % t[:40] for t in subs]
            elif name not in _DASH_GMATRIX_AXIS:
                plan["left"].append(name + "()")
            elif _DASH_GMATRIX_AXIS[name][1] == "scale":
                o = _DASH_GMATRIX_AXIS[name][0]
                for w in _dash_by_tokens(value.replace(",", " ")):
                    m = re.match(r"(\w+)\s*(?:\((.*)\))?$", w.strip(), re.S)
                    word = next((full for full, short in
                                 _DASH_GMATRIX_SCALE_SUBS
                                 if m and full.startswith(m.group(1))
                                 and len(m.group(1)) >= len(short)), None)
                    if w == "off":
                        plan["off"].add((o, scope))
                    elif w == "on":
                        plan["off"].discard((o, scope))
                    elif word in ("noline", "line"):
                        plan["scale"][o]["noline"] = word == "noline"
                    elif word and (m.group(2) or "").strip():
                        plan["scale"][o][word] = m.group(2).strip()
                    else:
                        plan["left"].append("%s(%s)" % (name, w[:40]))
            else:
                o, kind = _DASH_GMATRIX_AXIS[name]
                if head:
                    plan["rule"][(o, scope, kind)] = head
                for tok in subs:
                    m = re.match(r"(\w+)\s*(?:\((.*)\))?$", tok.strip(), re.S)
                    word = next((full for full, short in
                                 _DASH_GMATRIX_LABEL_SUBS
                                 if m and full.startswith(m.group(1))
                                 and len(m.group(1)) >= len(short)), None)
                    arg = (m.group(2) or "").strip() if m else ""
                    if word is None or kind != "label":
                        plan["left"].append("%s(, %s)" % (name, tok[:40]))
                    elif word == "format":
                        plan["format"][(o, scope)] = arg
                    elif word in ("grid", "nogrid"):
                        if word == "grid":
                            plan["grid"].setdefault(o, [])
                        else:
                            plan["grid"].pop(o, None)
                    elif word.startswith("gl"):
                        plan.setdefault("gl", {}).setdefault(o, []).append(
                            ("l" + word[2:], arg))
                    elif word in ("nolabels", "labels"):
                        plan["style"][o]["nolabels"] = word == "nolabels"
                    elif word in ("noticks", "ticks"):
                        plan["style"][o]["noticks"] = word == "noticks"
                    elif word == "alternate":
                        plan["style"][o]["alternate"] = True
                    else:
                        plan["style"][o][word] = arg
    for o in list(plan["grid"]):
        plan["grid"][o] = list(plan.get("gl", {}).get(o, []))
    plan.pop("gl", None)
    return plan


def _gmatrix_jitter(gm, n, rows, gx, gy):
    """``jitter(#)``'s noise for a matrix of *n* variables and *rows*
    observations (WP-53 MO-2), as two (n, rows) arrays in cells -- one
    draw an observation a variable across, one down, so a point moves
    alike in every cell of a column -- or None for no jitter.

    Stata's noise is uniform, its half-width # times .30% of the graph's
    width across and # times .46% of its height down (measured 09dec2026
    on jitter(1.5), (5), (20) and (150): 16.2 and 15 units a unit on a
    graph 5400 by 3240), and a cell is .84/n of the width and .81/n of
    the height.  ``jitterseed()`` makes the draws the same each render;
    Stata's own draws cannot be repeated."""
    try:
        j = float(str(gm.get("jitter") or "").strip())
    except ValueError:
        return None
    if not (math.isfinite(j) and j > 0):
        return None
    seed = _jitter_seed({"jitterseed": str(gm.get("seed"))}) \
        if gm.get("seed") else None
    rng = np.random.default_rng(seed)
    hx = j * 0.0030 * n / 0.84
    hy = j * 0.0046 * n / 0.81
    return (rng.uniform(-hx, hx, (n, rows)), rng.uniform(-hy, hy, (n, rows)))


def _gmatrix_diagonal(mapper, fig, gm, names, texts, cells, factor, room):
    """Draw a matrix's diagonal (WP-53 MG-2, MO-2): each variable's text
    in its cell, and the text's box where an option asks for one.

    *texts* are the default texts, a word a line (``_gmatrix_lines``);
    ``diagonal()``'s strings replace them in order, each on one line,
    ``.`` keeping the default and ``""`` drawing none.  The text-box
    suboptions of ``diagonal()`` and ``diagopts()`` (measured
    09dec2026): ``color()``, ``size()`` and ``tstyle()`` are the
    text's, ``orientation()`` turns it; ``fcolor()`` fills the box,
    ``bcolor()`` fills and outlines it, ``lcolor()``, ``lwidth()`` and
    ``lpattern()`` outline it, ``bmargin()`` draws it that far inside
    the cell (*room* gives a relative size in cells, across and down)
    and ``nobox`` takes the scheme's tinted box away.  Returns ``(text
    renderer, box renderer or None, whether the cells keep the scheme's
    tint)``."""
    from bokeh.models import ColumnDataSource
    scheme = mapper.scheme
    n = len(names)
    sub = dict(_dash_gbar_subs(gm.get("dopt") or [], box=True))
    typed = [str(t) for t in gm.get("diag") or []]
    shown = [typed[j] if j < len(typed) and typed[j] != "." else texts[j]
             for j in range(n)]
    size = scheme.matrix_label_size
    colour = scheme.tick_label_color
    if sub.get("tstyle"):
        css, col = _dash_gbar_textstyle(scheme, sub["tstyle"])
        size, colour = css or size, col or colour
    if sub.get("size"):
        size = "%gpx" % round(_dash_gbar_px(
            sub["size"], "text", _dash_gbar_css_px(size)), 2)
    if sub.get("color"):
        colour = _dash_gbar_colour(sub["color"], scheme, colour) or colour
    turn = {"vertical": 90.0, "rvertical": -90.0, "rhorizontal": 180.0}.get(
        str(sub.get("orientation") or ""), 0.0)
    boxed = bool(scheme.matrix_label_boxed) and "nobox" not in sub
    fill = scheme.matrix_label_box_color if boxed else None
    for key in ("bcolor", "fcolor"):
        if sub.get(key):
            fill = _dash_gbar_colour(sub[key], scheme, fill) or fill
    edge = {"color": None, "width": scheme.matrix_plotregion_line_width,
            "dash": []}
    if sub.get("bcolor"):
        edge["color"] = _dash_gbar_colour(sub["bcolor"], scheme) or None
    if any(sub.get(k) for k in ("lcolor", "lwidth", "lpattern")):
        edge["color"] = edge["color"] or scheme.matrix_plotregion_line_color
        edge = _dash_gbar_stroke(
            [(k, v) for k, v in sub.items()
             if k in ("lcolor", "lwidth", "lpattern")], scheme, edge)
    side = scheme.margin_sides(sub.get("bmargin")) if sub.get("bmargin") \
        else None
    box = None
    own = bool(side or edge["color"] or any(
        sub.get(k) for k in ("bcolor", "fcolor")))
    if own:
        pad = [float(v) * factor if not isinstance(v, tuple) else 0.0
               for v in (side or [0, 0, 0, 0])]
        on = [(r, c) for r, c in cells if r == c]
        box = fig.quad(
            source=ColumnDataSource({
                "left": [c + min(0.45, pad[0] * room[0]) for _r, c in on],
                "right": [c + 1 - min(0.45, pad[1] * room[0])
                          for _r, c in on],
                "bottom": [n - r - 1 + min(0.45, pad[2] * room[1])
                           for r, _c in on],
                "top": [n - r - min(0.45, pad[3] * room[1])
                        for r, _c in on]}),
            left="left", right="right", top="top", bottom="bottom",
            fill_color=fill, line_color=edge["color"],
            line_width=edge["width"])
        box.glyph.line_dash = list(edge["dash"] or [])
        box.selection_glyph = box.nonselection_glyph = None
        box.tags = [_DASH_GMATRIX_TAG, "labelbox"]
    diag = ColumnDataSource({
        "x": [j + 0.5 for j in range(n)],
        "y": [n - j - 0.5 for j in range(n)],
        "text": shown})
    text = fig.text(x="x", y="y", text="text", source=diag,
                    text_align="center", text_baseline="middle",
                    text_font_size=size, text_color=colour,
                    angle=math.radians(turn), text_line_height=1.0)
    text.selection_glyph = text.nonselection_glyph = None
    text.tags = [_DASH_GMATRIX_TAG, "diagonal"]
    return text, box, boxed and not own


def _gmatrix_lines(text):
    """A diagonal cell's text in Stata's lines (WP-53 MG-2): a word a
    line, the words in one pair of parentheses together (measured:
    "Trunk space (cu. ft.)" is three lines)."""
    return re.findall(r"\([^)]*\)|\S+", str(text or "")) or [""]


def _dash_gmatrix_scale(fig, scale=None):
    """Size a matrix's texts, markers, ticks and lines by its size
    factor (``fig._dash_gm["factor"]``) times the graph's ``scale()``
    *scale*, and the graph's titles by *scale* alone (measured, m3_title
    and 09dec2026: scale(1.5) draws the titles 1.5 times and the
    matrix's texts 1.5 times their factor's size, iscale() leaves the
    titles).  One pass of ``_dash_apply_scale``, which sizes a figure
    once; the cells' outlines are never thinner than Stata's thinnest.
    Any other figure is left as it is."""
    gm = getattr(fig, "_dash_gm", None)
    if not gm:
        return
    from bokeh.models import Title
    T = OptionTranslator
    scale = float(scale or 1.0)
    total = gm["factor"] * scale
    titles = [m for m in fig.references() if isinstance(m, Title)]
    _dash_apply_scale(fig, total, keep={id(m) for m in titles})
    # No second pass: the titles are sized here.
    fig._dash_scaled = total
    for m in titles if scale != 1.0 else ():
        pt = T.css_to_pt(m.text_font_size)
        if pt is not None:
            m.text_font_size = T.css_pt(pt * scale)
        m.standoff = int(round((m.standoff or 0) * scale))
    # Stata draws no cell outline thinner than .463 of the scheme's
    # (measured: 8 and 12 variables' are 3.0 where the scheme's is 6.48).
    gm["edges"].glyph.line_width = gm["edge_width"] * max(
        total, _DASH_GMATRIX_MIN_EDGE)
    # The minor labels: Stata's minor label size, past the minor tick
    # and the labels' gap (a glyph's offsets are the canvas's: down and
    # right are positive).
    for mr, ax, side, px in gm.get("mlabels") or ():
        off = float((ax.minor_tick_out or 0) + (ax.major_label_standoff or 0))
        g = mr.glyph
        g.text_font_size = "%gpx" % round(px * total, 2)
        g.x_offset = {"left": -off, "right": off}.get(side, 0.0)
        g.y_offset = {"below": off, "above": -off}.get(side, 0.0)


def _map_gmatrix(self, fig, source, yvar, xvar, options, view=None,
                 color_idx=0):
    """Stata's graph matrix (WP-53 MG-2): every pair of the variables
    ``options["gm"]["vars"]`` as a scatter in one cell of a square grid,
    on the graph's one source, so a selection in one cell marks its rows
    in every cell.

    The frame is the grid of n rows: cell (r, c) is the unit square
    whose top left corner is (c, n - r).  Variable j has one place
    column across (column j) and one down (row j), its range the data's widened to its ticks
    (``_gmatrix_ticks``) inside the scheme's ``margin matrix_plotreg``;
    a cell's markers are a scatter of two place columns, drawn by
    ``map_scatter`` with the plot's options, so marker options, labels
    and weights are a scatter's.  A diagonal cell holds its variable's
    label (``_gmatrix_lines``).  The axes are drawn alternately: column
    1, 3, ... below and 2, 4, ... above, row 1, 3, ... at the right and
    2, 4, ... at the left; under ``half`` (the cells on and below the
    diagonal) every column but the last below and every row but the
    first at the left (measured, matrix_layout_truth.json).  Sizes
    shrink with the number of variables (``_gmatrix_factor``,
    ``_dash_gmatrix_scale``).  Above the soft cap ``matrix_panels`` the
    note says so and the matrix is drawn.  ``fig._dash_gm`` describes
    what was drawn; returns the first cell's renderer."""
    from bokeh.models import (AllIndices, CDSView, ColumnDataSource,
                              FixedTicker, LinearAxis, Range1d)
    scheme = self.scheme
    gm = options.get("gm") if isinstance(options.get("gm"), dict) else {}
    names = [str(v) for v in gm.get("vars") or [] if str(v) in source.data]
    n = len(names)
    half = bool(gm.get("half"))
    factor = _gmatrix_factor(scheme, n - 1 if half else n, gm.get("iscale"))
    plan = _gmatrix_axes(gm)
    pairs = [(r, c) for r in range(n) for c in range(n)
             if r != c and not (half and c > r)]
    _dash_soft_cap("matrix_panels", len(pairs),
                   getattr(self, "build_options", None))
    rows = len(source.data[names[0]]) if names else 0
    mask = self._view_mask(view, rows)
    if view is None:
        # A view keeps map_scatter on this source, rows with a missing
        # value and all: a pair is not drawn where either is missing.
        view = CDSView(filter=AllIndices())
    # The cell's margin, a share of the cell at the graph's own size.
    gx = float(getattr(scheme, "graphsize_x", None) or 5.5)
    gy = float(getattr(scheme, "graphsize_y", None) or 4.0)
    # A relative size (a hundredth of the graph's smaller side) in cells.
    room = (min(gx, gy) / 100.0 / (0.84 * gx / max(n, 1)),
            min(gx, gy) / 100.0 / (0.81 * gy / max(n, 1)))
    rs = float((scheme.matrix_plotreg_margin_sides or [1.2])[0]) * factor
    mx = min(0.4, rs * room[0])
    my = min(0.4, rs * room[1])
    P = _DASH_RP + "_mx_"
    labels = getattr(self, "variable_labels", None) or {}
    formats = getattr(self, "formats", None) or {}
    storage = getattr(self, "storage_types", None) or {}
    noise = _gmatrix_jitter(gm, n, rows, gx, gy)
    ticks = []
    for j, v in enumerate(names):
        vals = np.asarray(pd.to_numeric(pd.Series(source.data[v]),
                                        errors="coerce"), dtype=float)
        seen = vals[mask] if mask is not None else vals
        seen = seen[np.isfinite(seen)]
        ent = {"var": v}
        for o, at0, pad in (("x", float(j), mx), ("y", n - 1.0 - j, my)):
            def rule(kind, o=o, j=j):
                first = plan["rule"].get((o, "first", kind)) if j == 0 \
                    else None
                return first or plan["rule"].get((o, "all", kind)) or ""
            if len(seen):
                lo, hi = float(seen.min()), float(seen.max())
                at, own = _gmatrix_ticks(lo, hi, rule("label"))
                more = _gmatrix_ticks(lo, hi, rule("tick"))[0] \
                    if rule("tick") else []
                small = _gmatrix_ticks(lo, hi, rule("mtick"), at)[0] \
                    if rule("mtick") else []
                mlab, mown = _gmatrix_ticks(lo, hi, rule("mlabel"), at) \
                    if rule("mlabel") else ([], {})
                every = [lo, hi] + at + more + small + mlab
                a, b = min(every), max(every)
                if not b > a:
                    a, b = a - 0.5, b + 0.5
                unit = (vals - a) / (b - a)
                fmt = ((plan["format"].get((o, "first")) if j == 0 else None)
                       or plan["format"].get((o, "all")) or formats.get(v)
                       or "%9.0g")
                marks = at
                texts, mtexts = ([
                    w[t] if t in w else str(_dash_fmt_texts(
                        [t], fmt, storage.get(v))[0]).strip() for t in ts]
                    for ts, w in ((marks, own), (mlab, mown)))
            else:
                unit, at, marks, texts = np.full(rows, np.nan), [], [], []
                more = small = mlab = mtexts = []
                a, b = 0.0, 1.0
            place = at0 + pad + unit * (1.0 - 2.0 * pad)
            if noise is not None:
                # A jittered point stays in its cell (measured: Stata
                # piles them on the cell's edge).
                place = np.clip(place + noise[0 if o == "x" else 1][j],
                                at0, at0 + 1.0)
            source.add(place, P + o + "%d" % j)

            def where(t, at0=at0, pad=pad, a=a, b=b):
                return at0 + pad + (t - a) / (b - a) * (1.0 - 2.0 * pad)
            off = (o, "all") in plan["off"] or (
                j == 0 and (o, "first") in plan["off"])
            ent.update({
                ("range" if o == "x" else "yrange"): (a, b),
                ("at" if o == "x" else "yat"): list(marks),
                ("text" if o == "x" else "ytext"): list(texts),
                o: [where(t) for t in marks],
                # xmlabel()'s marks are minor ticks, their texts the
                # minor labels (measured 11dec2026: 54 units a label
                # where a major label is 89.9, on the short tick).
                o + "minor": [where(t) for t in more + small + mlab],
                o + "mlab": [where(t) for t in mlab],
                o + "mtext": list(mtexts),
                o + "short": bool(small or mlab), o + "off": off})
        ticks.append(ent)
    for ax in list(fig.xaxis) + list(fig.yaxis):
        ax.visible = False
        # No tick of its own: the frame is the cells, and a tick past
        # them (natscale's 10 over nine cells, 15 over twelve) would
        # stretch the scale to it.
        ax.ticker = FixedTicker(ticks=[])
    for g in list(fig.xgrid) + list(fig.ygrid):
        g.visible = False
    fig.x_range = Range1d(0, max(n, 1))
    fig.y_range = Range1d(0, max(n, 1))
    # The frame is the grid, with no plot-region margin round it but a
    # sliver (.3% of the frame), so the outer cells' edges are inside
    # the frame and not cut in half by it.
    fig._dash_margin = {"x": (0.003, 0.003), "y": (0.003, 0.003)}
    cells = [(r, c) for r in range(n) for c in range(n)
             if not (half and c > r)]
    edge = scheme.matrix_plotregion_line_width
    # Only the cells are filled: under half the graph shows above them.
    fig.background_fill_color = None
    fig.outline_line_color = None
    # The cells: one box each, under the grids and the markers.  A
    # diagonal cell is the scheme's label box (s2color's is tinted)
    # unless the diagonal draws a box of its own.
    boxes = ColumnDataSource({
        "left": [float(c) for _r, c in cells],
        "right": [c + 1.0 for _r, c in cells],
        "top": [float(n - r) for r, _c in cells],
        "bottom": [n - r - 1.0 for r, _c in cells],
        "fill": [scheme.matrix_plotregion_color for _cell in cells]})
    box = fig.quad(left="left", right="right", top="top", bottom="bottom",
                   source=boxes, fill_color="fill", line_color=None)
    box.selection_glyph = box.nonselection_glyph = None
    box.tags = [_DASH_GMATRIX_TAG, "cells"]
    # A grid's lines, across the cells of its direction (measured:
    # each runs the width of the grid).
    grids = {}
    for o, subs in plan["grid"].items():
        look = _dash_gbar_stroke(subs, scheme, {
            "color": scheme.grid_color, "width": scheme.grid_line_width,
            "dash": list(getattr(scheme, "major_grid_dash", None) or [])})
        ends = []
        for j, t in enumerate(ticks):
            far = float(n - j if half and o == "x" else j + 1 if half else n)
            ends += ([(0.0, y, far, y) for y in t["y"]] if o == "y"
                     else [(x, 0.0, x, far) for x in t["x"]])
        grids[o] = fig.segment(
            x0="x0", y0="y0", x1="x1", y1="y1",
            source=ColumnDataSource({k: [e[i] for e in ends] for i, k in
                                     enumerate(("x0", "y0", "x1", "y1"))}),
            line_color=look["color"], line_width=look["width"])
        grids[o].glyph.line_dash = list(look["dash"] or [])
        grids[o].selection_glyph = grids[o].nonselection_glyph = None
        grids[o].tags = [_DASH_GMATRIX_TAG, "grid", o]
    # tline(): a line in the first column's bottom cell, where Stata
    # draws it (measured 09dec2026).
    for values, subs in plan["tline"] if ticks else []:
        a, b = ticks[0]["range"]
        look = _dash_gbar_stroke(subs, scheme, {
            "color": "#000000", "width": scheme.grid_line_width,
            "dash": [6, 3]})
        at = _gmatrix_tline_at(values, a, b, mx)
        ln = fig.segment(x0=at, y0=[0.0] * len(at), x1=at,
                         y1=[1.0] * len(at), line_color=look["color"],
                         line_width=look["width"])
        ln.glyph.line_dash = list(look["dash"] or [])
        ln.tags = [_DASH_GMATRIX_TAG, "tline"]
    # The diagonal: each variable's text (yvarlabel()'s in order), and
    # the box an option gives it.
    named = plan["varlabel"]
    text, labelbox, tinted = _gmatrix_diagonal(
        self, fig, gm, names,
        ["\n".join(_gmatrix_lines(
            named[j] if j < len(named) else labels.get(v) or v))
         for j, v in enumerate(names)], cells, factor, room)
    if tinted:
        boxes.data["fill"] = [
            scheme.matrix_label_box_color if r == c
            else scheme.matrix_plotregion_color for r, c in cells]
    # The cells' outlines, each edge once: an edge two cells share drawn
    # twice is darker than the grid's outer edges.
    sides = sorted({e for r, c in cells for e in (
        (c, n - r, c + 1, n - r), (c, n - r - 1, c + 1, n - r - 1),
        (c, n - r - 1, c, n - r), (c + 1, n - r - 1, c + 1, n - r))})
    lines = fig.segment(
        x0="x0", y0="y0", x1="x1", y1="y1",
        source=ColumnDataSource({k: [float(e[i]) for e in sides]
                                 for i, k in enumerate(("x0", "y0", "x1",
                                                        "y1"))}),
        line_color=scheme.matrix_plotregion_line_color, line_width=edge,
        line_cap="square")
    lines.selection_glyph = lines.nonselection_glyph = None
    lines.tags = [_DASH_GMATRIX_TAG, "edges"]
    # The scheme's matrix marker where the command names no style: its
    # size (medium where a scatter's is small under stcolor), symbol,
    # outline width and colour.
    look = dict(options)
    look.pop("jitter", None)
    if not (look.get("mstyle") or look.get("pstyle")):
        look.setdefault("msize", scheme.matrix_symbolsize)
        look.setdefault("msymbol", scheme.matrix_symbol)
        look.setdefault("mlwidth", scheme.matrix_markline_width)
        if not look.get("color"):
            look.setdefault("mcolor", scheme.matrix_color)
    if look.get("mlabel"):
        # A matrix's marker labels: the scheme's matrix_marklbl text over
        # the marker (measured, m3_mlab; mlabposition() and mlabsize()
        # change nothing in Stata's picture and are not handed here).
        look.setdefault("mlabposition", "12")
        look.setdefault("mlabsize", scheme.matrix_marklbl_size)
        look.setdefault("mlabcolor", scheme.matrix_marklbl_color)
    # bmsymbol(): a second, black marker on every point (measured:
    # bmsymbol(X) crosses each circle; bmsymbol(i) draws none).
    second = str(gm.get("bms") or "").strip()
    over = None
    if second and second not in ("i", "none"):
        over = {k: v for k, v in look.items() if k not in (
            "mlabel", "mfcolor", "mlcolor", "color", "mstyle", "pstyle")}
        over.update(msymbol=second, mcolor="black")
    drawn, crossed = {}, {}
    for r, c in pairs:
        drawn[(r, c)] = self.map_scatter(
            fig, source, P + "y%d" % r, P + "x%d" % c, look, view=view,
            color_idx=color_idx)
        drawn[(r, c)].tags = list(drawn[(r, c)].tags or []) + [
            _DASH_GMATRIX_TAG, "cell", names[r], names[c]]
        if over:
            crossed[(r, c)] = self.map_scatter(
                fig, source, P + "y%d" % r, P + "x%d" % c, over, view=view,
                color_idx=color_idx)
            crossed[(r, c)].tags = list(crossed[(r, c)].tags or []) + [
                _DASH_GMATRIX_TAG, "second", names[r], names[c]]
    for lg in list(fig.legend):
        lg.items = []
    # The axes, drawn alternately round the grid.
    sides = {"below": {}, "above": {}, "left": {}, "right": {}}
    minor = {k: [] for k in sides}
    mlabs = {k: [] for k in sides}
    mlabel_models = []
    short = set()
    stroke = []
    for j, t in enumerate(ticks):
        if half:
            xs = "below" if j < n - 1 else None
            ys = "left" if j > 0 else None
        else:
            xs = "below" if j % 2 == 0 else "above"
            ys = "right" if j % 2 == 0 else "left"
        t["sides"] = (xs, ys)
        for side, o, txt in ((xs, "x", t["text"]), (ys, "y", t["ytext"])):
            if not side or t[o + "off"]:
                continue
            txt = ["" if plan["style"][o].get("nolabels") else s
                   for s in txt]
            if plan["style"][o].get("alternate"):
                # Every second label of a variable a line (across) or
                # its own width and a gap (up the side) further out
                # (measured 11dec2026: 90.1 units down, a label's size).
                order = sorted(range(len(txt)), key=lambda i: t[o][i])
                wide = max([len(s) for s in txt] + [0]) + 1
                for k, i in enumerate(order):
                    if k % 2 and txt[i]:
                        txt[i] = {"below": "\n" + txt[i],
                                  "above": txt[i] + "\n",
                                  "left": txt[i] + "\u2007" * wide,
                                  "right": "\u2007" * wide + txt[i]}[side]
            sides[side].update(zip(t[o], txt))
            minor[side] += t[o + "minor"]
            if not plan["style"][o].get("nolabels"):
                mlabs[side] += list(zip(t[o + "mlab"], t[o + "mtext"]))
            if t[o + "short"]:
                short.add(side)
            # The axis's line, on its cells' outer edge.
            sc = plan["scale"][o]
            if not sc.get("noline") and any(
                    sc.get(k) for k in ("lcolor", "lwidth", "lpattern")):
                far = float(n if side in ("above", "right") else 0)
                lo_, hi_ = (float(j), j + 1.0) if o == "x" else (
                    n - 1.0 - j, float(n - j))
                stroke.append((o, (lo_, far, hi_, far) if o == "x"
                               else (far, lo_, far, hi_)))
    axes = {}
    for side, marks in sides.items():
        if not marks and not minor[side]:
            continue
        ax = LinearAxis(ticker=FixedTicker(ticks=sorted(marks),
                                           minor_ticks=sorted(minor[side])),
                        major_label_overrides=dict(marks))
        scheme.apply_to_axis(ax)
        ax.axis_line_color = None
        ax.major_tick_in = 0
        ax.major_tick_out = int(round(scheme.tick_length_px))
        ax.minor_tick_in = 0
        # xtick()'s marks are the labels' ticks' length, xmtick()'s the
        # scheme's minor ticks'.
        ax.minor_tick_out = int(round(
            scheme.minortick_length_px if side in short
            else scheme.tick_length_px))
        ax.minor_tick_line_color = ax.major_tick_line_color \
            if minor[side] else None
        ax.major_label_orientation = "horizontal"
        style = plan["style"]["x" if side in ("below", "above") else "y"]
        if style.get("angle"):
            deg = _dash_anglestyle_degrees(style["angle"])
            if deg is not None:
                ax.major_label_orientation = math.radians(deg)
        if style.get("labsize"):
            ax.major_label_text_font_size = "%gpx" % round(_dash_gbar_px(
                style["labsize"], "text",
                _dash_gbar_css_px(ax.major_label_text_font_size)), 2)
        if style.get("labcolor"):
            ax.major_label_text_color = _dash_gbar_colour(
                style["labcolor"], scheme) or ax.major_label_text_color
        if style.get("tlcolor"):
            ax.major_tick_line_color = _dash_gbar_colour(
                style["tlcolor"], scheme) or ax.major_tick_line_color
        # The labels' ticks: tstyle(minor) is the minor tick with the
        # minor label's size; tlength() its length; tposition() where it
        # lies on the edge; noticks none; labgap() the labels' gap
        # (measured 11dec2026: each moves the cells by what it adds).
        tl = float(scheme.tick_length_px)
        base_font = ax.major_label_text_font_size
        small_k = (_dash_gbar_css_px(scheme.minortick_label_font_size)
                   / max(_dash_gbar_css_px(ax.major_label_text_font_size),
                         1e-9))
        word = str(style.get("tstyle") or "").strip().lower()
        if word in ("minor", "minor_notick", "minor_nolabel"):
            tl = float(scheme.minortick_length_px)
            if not style.get("labsize"):
                ax.major_label_text_font_size = "%gpx" % round(
                    small_k * _dash_gbar_css_px(
                        ax.major_label_text_font_size), 2)
        elif word and word not in ("major", "default"):
            plan["left"].append("tstyle(%s)" % word[:40])
        if style.get("tlength"):
            tl = max(0.0, _dash_gbar_px(style["tlength"], "text", tl))
        where_ = str(style.get("tposition") or "outside").strip().lower()
        if style.get("noticks") or word == "minor_notick":
            ax.major_tick_line_color = None
            tl = 0.0
        inner = {"inside": 1.0, "crossing": 0.5}.get(where_, 0.0)
        ax.major_tick_in = int(round(tl * inner))
        ax.major_tick_out = int(round(tl * (1.0 - inner)))
        if style.get("labgap"):
            ax.major_label_standoff = int(round(max(0.0, _dash_gbar_px(
                style["labgap"], "text", ax.major_label_standoff or 0))))
        if style.get("alternate"):
            ax.major_label_text_line_height = 1.0
        # titlegap(): the room between the labels and the axis's title
        # (a matrix axis has none: the gap alone is added).
        # A matrix axis's own gap is the tick's length (measured
        # 11dec2026: titlegap(*10) moves the cells by nine of them).
        gap0 = float(scheme.tick_length_px)
        sc = plan["scale"]["x" if side in ("below", "above") else "y"]
        more_gap = (_dash_gbar_px(sc["titlegap"], "text", gap0) - gap0
                    if sc.get("titlegap") else 0.0)
        if more_gap >= 0.5:
            # (a title nobody sees: BokehJS gives an axis with no
            # title no room for one)
            ax.axis_label = "."
            ax.axis_label_text_font_size = "1px"
            ax.axis_label_text_alpha = 0.0
            ax.axis_label_standoff = max(0, int(round(more_gap)) - 1)
        if mlabs[side]:
            # The minor labels: texts along the grid's edge at the
            # annotation level, which BokehJS does not clip to the frame
            # (a Label or LabelSet of the figure's centre is clipped:
            # AnnotationView.needs_clip); sized and set off from the
            # edge by _dash_gmatrix_scale.
            far = float(n if side in ("above", "right") else 0)
            along = [float(p) for p, _s in mlabs[side]]
            across = [far] * len(along)
            flat = side in ("below", "above")
            from bokeh.core.properties import value
            mr = fig.text(
                x=along if flat else across, y=across if flat else along,
                text=[s for _p, s in mlabs[side]],
                text_align={"left": "right", "right": "left"}.get(
                    side, "center"),
                text_baseline={"below": "top", "above": "bottom"}.get(
                    side, "middle"),
                text_color=ax.major_label_text_color,
                text_font=value(ax.major_label_text_font),
                text_font_style=ax.major_label_text_font_style,
                level="annotation")
            mr.selection_glyph = mr.nonselection_glyph = None
            mr.hover_glyph = None
            mr.tags = [_DASH_GMATRIX_TAG, "mlabel", side]
            mlabel_models.append((mr, ax, side, small_k * _dash_gbar_css_px(
                base_font)))
        ax.tags = [_DASH_GMATRIX_TAG, side]
        # Next to the grid, inside the graph's titles and note.
        fig.add_layout(ax, side)
        getattr(fig, side).remove(ax)
        getattr(fig, side).insert(0, ax)
        axes[side] = ax
    # yscale(lcolor()) and its width and pattern: each variable's axis
    # line, along its cells' outer edge on the axis's side.
    for o in ("x", "y"):
        ends = [e for d, e in stroke if d == o]
        if not ends:
            continue
        look_ = _dash_gbar_stroke(
            [(k, v) for k, v in plan["scale"][o].items()
             if k in ("lcolor", "lwidth", "lpattern")], scheme,
            {"color": scheme.matrix_plotregion_line_color, "width": edge,
             "dash": []})
        ln = fig.segment(
            x0=[e[0] for e in ends], y0=[e[1] for e in ends],
            x1=[e[2] for e in ends], y1=[e[3] for e in ends],
            line_color=look_["color"], line_width=look_["width"],
            line_cap="square")
        ln.glyph.line_dash = list(look_["dash"] or [])
        ln.selection_glyph = ln.nonselection_glyph = None
        ln.tags = [_DASH_GMATRIX_TAG, "axisline", o]
    # ttitle(): one line under the first column, in the labels' size
    # (measured 11dec2026: centred on the column, a label's size, the
    # cells a line shorter).
    if plan["ttitle"] and names:
        tax = LinearAxis(ticker=FixedTicker(ticks=[0.5]),
                         major_label_overrides={0.5: plan["ttitle"]})
        scheme.apply_to_axis(tax)
        tax.axis_line_color = None
        tax.major_tick_line_color = tax.minor_tick_line_color = None
        tax.major_tick_in = tax.major_tick_out = 0
        tax.major_label_orientation = "horizontal"
        tax.tags = [_DASH_GMATRIX_TAG, "ttitle"]
        fig.add_layout(tax, "below")
        fig.below.remove(tax)
        fig.below.insert(1 if "below" in axes else 0, tax)
        axes["ttitle"] = tax
    if plan["left"]:
        _dash_warn_once(
            ("gmatrix-left",), "dash matrix: %s taken and not drawn"
            % ", ".join(dict.fromkeys(plan["left"])), stacklevel=3)
    fig._dash_gm = {"vars": names, "half": half, "factor": factor,
                    "ticks": ticks, "cells": drawn, "axes": axes,
                    "mlabels": mlabel_models,
                    "boxes": box, "edges": lines, "edge_width": edge,
                    "diagonal": text, "margin": (mx, my),
                    "labelbox": labelbox, "grids": grids, "second": crossed,
                    "jitter": noise, "plan": plan}
    return drawn[pairs[0]] if pairs else box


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
                                                  ci spikes, legend
    ghbar   bar   h       _dash_gbar_value_title  the same
    gdot    dot   h       _dash_gbar_value_title  value axis, guide, bar
                                                  labels, ci spikes,
                                                  marker legend
    gpie    pie   v       none                    frame, texts, legend
    gbox    box   v       _gbox_value_title       value axis, legend
    ghbox   box   h       _gbox_value_title       the same
    ======  ====  ======  ======================  =======================

    A dot row draws markers, not quads, with its guide under them
    (``r._dash_gdot_guide``; test_gdot_draw.py::TestGdotGuide and
    TestGdotMarkers).  A pie row draws wedges and no axis
    (test_graph_pie.py::TestDraw).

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
                     _dash_gbar_ci, _dash_gbar_legend)
GlyphMapper._SHAPE_ROWS = {
    "gbar": {"kind": "bar", "orient": "v", "title": _dash_gbar_value_title,
             "finish": _DASH_GBAR_FINISH},
    "ghbar": {"kind": "bar", "orient": "h", "title": _dash_gbar_value_title,
              "finish": _DASH_GBAR_FINISH},
    "gdot": {"kind": "dot", "orient": "h", "title": _dash_gbar_value_title,
             "finish": (_gdot_value_axis, _gdot_guide, _dash_gbar_labels,
                        _dash_gbar_ci, _gdot_legend)},
    "gpie": {"kind": "pie", "orient": "v", "title": lambda options: "",
             "finish": (_gpie_frame, _gpie_texts, _gpie_legend)},
    "gbox": {"kind": "box", "orient": "v", "title": _gbox_value_title,
             "finish": (_gbox_value_axis, _dash_gbar_legend)},
    "ghbox": {"kind": "box", "orient": "h", "title": _gbox_value_title,
              "finish": (_gbox_value_axis, _dash_gbar_legend)},
}
GlyphMapper._map_shapes = _map_shapes
GlyphMapper._SHAPE_ROWS["gmatrix"] = {
    "kind": "matrix", "orient": "v", "title": lambda options: "",
    "finish": ()}
GlyphMapper.map_gmatrix = _map_gmatrix
GlyphMapper.map_gbar = _shape_mapper("gbar", _shapes_gbar, "graph bar.")
GlyphMapper.map_ghbar = _shape_mapper("ghbar", _shapes_gbar, "graph hbar.")
GlyphMapper.map_gdot = _shape_mapper(
    "gdot", _shapes_gdot, "Stata's graph dot: the guide of every line, "
    "then one marker per statistic.")
GlyphMapper.map_gbox = _shape_mapper(
    "gbox", _shapes_gbox, "Stata's graph box: one box per group.")
GlyphMapper.map_ghbox = _shape_mapper(
    "ghbox", _shapes_gbox, "Stata's graph hbox: one lying box per group.")
GlyphMapper.map_gpie = _shape_mapper(
    "gpie", _shapes_gpie, "Stata's graph pie: one wedge per slice.")
