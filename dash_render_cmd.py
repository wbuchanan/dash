"""dash_render_cmd.py -- the command forms' part of the renderer (WP-54
TR-54.1, TR-54.5): histogram, kdensity, lowess and lpoly drawn as Stata's
commands draw them, and the distribution commands.

A command form reaches the renderer as the twoway plots Stata's own
command draws through (_dash_cmd.ado), each typed with the command's key
(``c_<command>``) and carrying the member ``cm`` in its options: the
layer's number, the twoway type it is drawn as (``base``) and the columns
of the page function it draws (``y``, ``x``).  The columns are the page's
``dash_cmd_data`` over the plot's rows, at the build and again after every
filter move (D113), so no rule of a command is held here.

One row of ``_DASH_RENDER_PARTS`` (dash_render.py), after ``graph``: it
runs in the renderer's one namespace.
"""


def _dash_cmd_dispatch(mapper):
    """The command forms' table of plot types: ``{key: callable}``.

    ``_dash_add_glyph`` reads it after twoway's tables and the graph
    families' hold no such type.  A key is ``c_<command>`` and its
    callable draws one layer of the command (``_dash_cmd_layer``)."""
    from functools import partial
    return {key: partial(_dash_cmd_layer, mapper, key)
            for key in _DASH_CMD_KEYS}


#: The command forms that have drawing code.
_DASH_CMD_KEYS = ("c_quantile", "c_histogram", "c_kdensity", "c_lpoly",
                  "c_qnorm", "c_pnorm", "c_qchi", "c_pchi", "c_qqplot",
                  "c_symplot", "c_spikeplot", "c_grmeanby", "c_dotplot")


def _dash_cmd_data(key, frame, spec):
    """A command form's columns: the page's ``dash_cmd_data`` for *key*
    over *frame* (a mapping of column name to values: the variables
    *spec* names and the row-id column ``spec["row_id"]``; a column that
    is not numbers is sent as text) for *spec*
    (``var``, ``prefix``, ``rows`` -- the row ids to count, None for all
    -- and the command's own keys).  Returns a dict of equal-length
    lists, ready for a ``ColumnDataSource``.  Python reads the columns
    as floats, sends the row ids as positions and puts the ids back
    (``<prefix>_members``: the rows behind each drawn row)."""
    spec = dict(spec)
    P = spec.setdefault("prefix", _DASH_RP) + "_"
    rid = spec.setdefault("row_id", _ROW_ID_COLUMN)
    cols, ids = {}, None
    for name in frame:
        if name == rid:
            ids = list(frame[name])
            cols[name] = np.arange(len(ids), dtype=float)
        else:
            try:
                cols[name] = np.asarray(frame[name], dtype=float)
            except (TypeError, ValueError):
                # A text variable (grmeanby's): its values as they are.
                cols[name] = [None if v is None or v != v else str(v)
                              for v in frame[name]]
    if ids is not None and spec.get("rows") is not None:
        at = {v: float(i) for i, v in enumerate(ids)}
        spec["rows"] = [at[v] for v in spec["rows"] if v in at]
    out = _dash_js("dash_cmd_data", key, cols, spec)
    if P + "members" in out:
        out[P + "members"] = [
            [int(i) if ids is None else ids[int(i)] for i in m]
            for m in out[P + "members"]]
    return out


def _dash_cmd_layer(mapper, key, fig, source, yvar, xvar, options,
                    view=None, color_idx=0, **_kw):
    """Draw one layer of the command form *key* on *fig* (WP-54 TR-54.5,
    A-60).

    Called as every mapper of a plot type is; *yvar* and *xvar* (the
    variable the plots were written on) are not read.
    The layer's ``cm`` member (``options["cm"]``) names the twoway type
    it is drawn as and the page function's columns it draws.  The
    columns are counted once a command and figure (``_dash_cmd_data``
    over *source*'s rows, those *view* selects) into a source of their
    own, which every layer of the command draws from through twoway's
    own mapper for its type, with the plot's options: a marker option is
    a scatter's, a line option a line's.  Each renderer carries what the
    rest of the renderer reads: the recount config (``_dash_agg_source``,
    ``_dash_agg_config`` of type ``cmd``, ``_dash_agg_rows``) and the
    tooltip rows of the columns it draws, under the command's names for
    them (``_dash_shape_hover``); the layer of points also the table of
    those columns (``_dash_shape_table``) and the row source for a click (``_dash_bin_raw``): a click or a box on
    points selects their rows, and rows selected elsewhere select their
    points.  Returns what the type's mapper returned."""
    from bokeh.models import ColumnDataSource, TapTool
    cm = options.get("cm") if isinstance(options.get("cm"), dict) else {}
    var, base = str(cm.get("var", "")), str(cm.get("base", ""))
    if var not in source.data:
        raise ValueError("dash: the layer's rows hold no variable " + var)
    P = _DASH_RP + "_"
    rid = _ROW_ID_COLUMN
    # The page function's spec: the member's own keys (a part, a range,
    # a weight ...), each a text; its columns: the variable, those the
    # member lists under ``also``, and the row ids.
    spec = {k: v for k, v in cm.items()
            if k not in ("layer", "base", "y", "y2", "x", "yname",
                         "y2name", "xname", "also", "vars")}
    spec.update({"var": var, "row_id": rid, "prefix": _DASH_RP})
    cols = [var] + [c for c in str(cm.get("also", "")).split()
                    if c in source.data and c != var] + [rid]
    members = (GlyphMapper._agg_member_ids(source, view)
               if view is not None else None)
    held = fig.__dict__.setdefault("_dash_cmd_held", {})
    at = (key, var, str(cm.get("part", "")), id(source), id(view))
    if at not in held:
        held[at] = ColumnDataSource(_dash_cmd_data(
            key, {c: source.data[c] for c in cols},
            dict(spec, rows=members)))
    src = held[at]
    fn = getattr(mapper, "map_" + base)
    # A range type (``y2``: a band's upper column) is drawn from three.
    ycols = [P + str(cm.get(c, "")) for c in ("y", "y2") if cm.get(c)]
    out = fn(fig, src, *ycols, P + str(cm.get("x", "")),
             {k: v for k, v in options.items() if k != "cm"},
             view=None, color_idx=color_idx)
    rends = [r for r in (out if isinstance(out, (list, tuple)) else [out])
             if r is not None and hasattr(r, "data_source")]
    rows = GlyphMapper._agg_member_ids(source, view)
    for r in rends:
        r._dash_agg_source = r.data_source
        r._dash_agg_config = {"type": "cmd", "key": key, "spec": spec,
                              "cols": cols}
        r._dash_agg_rows = rows
    fields = [(P + str(cm.get(c, "")), str(cm.get(c + "name") or c))
              for c in ("y", "y2", "x") if cm.get(c)]
    for r in rends:
        r._dash_shape_hover = [(t, "@{%s}" % f) for f, t in fields]
    # A layer of points that are data rows lists them and selects them;
    # one that is not (``pick`` "0": a histogram's labels) does neither.
    if base == "scatter" and rends and str(cm.get("pick", "")) != "0":
        r = rends[0]
        r._dash_shape_table = {
            "columns": [f for f, _t in fields],
            "titles": [t for _f, t in fields],
            "rows": list(range(len(next(iter(r.data_source.data.values()),
                                        []))))}
        r._dash_bin_raw = source
        fig.add_tools(TapTool(renderers=[r]))
        source.selected.js_on_change(
            "indices", _dash_shape_select_callback(r.data_source, source))
    return out
