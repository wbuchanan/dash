"""dash_render_extra.py -- a part of dash's renderer: the graph types Stata does not have (hexbin, heatmap, ridgeline, violin, ellipse, strip, stackarea, streamgraph, donut, radialbar, treemap, waterfall, candlestick, parallel): their table of plot types and their mappers.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.

WP-59; the twoway types' tables are in dash_render_core.py, the graph
families' in dash_render_graph.py, the command forms' in
dash_render_cmd.py.  Each type's rows are counted by the page's function
for it (``DASH_CMD[<type>]``, through ``_dash_cmd_data``) at the build and
again after every filter move, so no rule of arithmetic is held here.
"""
from __future__ import annotations


#: The colour-key options a type whose shapes are coloured by a value
#: hands to ``GlyphMapper._apply_colorvar`` as typed.
_DASH_EXTRA_COLOUR_OPTS = ("colorcuts", "colorlevels", "colorrule",
                           "colorlist", "colorstart", "colorend",
                           "colormissing", "colorkeysrange")

#: D139: the ends of the default colour ramp of a value-coloured type, a
#: light and a dark blue (no red, no green; told apart by lightness).
_DASH_EXTRA_RAMP = ("198 219 239", "8 48 107")


def _dash_extra_dispatch(mapper):
    """The table of the plot types Stata does not have: a new dict of type
    name (``hexbin``, ``heatmap``, ...) to the function that draws the
    type on *mapper*, with the signature every twoway mapper has.

    No key may be a name ``_dash_plot_type_names()`` returns (twoway's
    types), a key of ``_dash_family_dispatch`` (the graph families') or a
    key of ``_dash_cmd_dispatch`` (the command forms').  The table gains a
    row in the section that lands the type's drawing code.
    """
    return {k: getattr(mapper, "map_" + k) for k in _DASH_EXTRA_TYPES}


def _dash_extra_source(key, source, view, spec, cols):
    """The counted rows of one layer of type *key*: ``(a source of the
    page function's columns, the spec, the columns of *source* it
    reads)``.  *spec* gains the row-id column and the column prefix;
    *cols* are the variables the function reads, the row ids added.  The
    rows counted are those *view* selects."""
    from bokeh.models import ColumnDataSource
    spec = dict(spec)
    spec.setdefault("prefix", _DASH_RP)
    rid = spec.setdefault("row_id", _ROW_ID_COLUMN)
    names = list(dict.fromkeys([c for c in cols if c] + [rid]))
    lost = [c for c in names if c not in source.data]
    if lost:
        raise ValueError("dash: the layer's rows hold no variable "
                         + ", ".join(lost))
    members = (GlyphMapper._agg_member_ids(source, view)
               if view is not None else None)
    data = _dash_cmd_data(key, {c: source.data[c] for c in names},
                          dict(spec, rows=members))
    return ColumnDataSource(data), spec, names


def _dash_extra_wire(fig, r, key, source, view, spec, names, hover, table):
    """What the rest of the renderer reads of a counted layer, set on its
    renderer *r* (as ``_dash_cmd_layer`` sets a command form's): the
    recount config, the tooltip rows *hover* (``[(title, "@{column}"),
    ...]``), the table of its drawn rows (*table*: ``[(column, title),
    ...]``) and the row source for a click.  A click or a box on shapes
    selects their rows; rows selected elsewhere select their shapes."""
    from bokeh.models import TapTool
    r._dash_agg_source = r.data_source
    r._dash_agg_config = {"type": "cmd", "key": key, "spec": spec,
                          "cols": names}
    r._dash_agg_rows = GlyphMapper._agg_member_ids(source, view)
    r._dash_shape_hover = list(hover)
    r._dash_shape_table = {
        "columns": [c for c, _t in table], "titles": [t for _c, t in table],
        "rows": list(range(len(next(iter(r.data_source.data.values()),
                                    []))))}
    r._dash_bin_raw = source
    fig.add_tools(TapTool(renderers=[r]))
    source.selected.js_on_change(
        "indices", _dash_shape_select_callback(r.data_source, source))


def _dash_extra_cap(mapper, n, noun):
    """The size note of a layer of *n* drawn shapes called *noun*: said
    once a render when *n* is over the ``bar_shapes`` soft cap."""
    _dash_soft_cap("bar_shapes", n, getattr(mapper, "build_options", None),
                   noun=noun)


def _dash_extra_weight(options, spec):
    """A layer's weight written into the page function's *spec*: ``wvar``
    its variable and ``wkind`` its type in full.  Returns the variable,
    "" for none."""
    wtype, wexp = _dash_weight_spec(options)
    if not wexp:
        return ""
    spec["wvar"] = wexp
    spec["wkind"] = _DASH_GBAR_WEIGHTS[wtype]
    return wexp


def _dash_extra_value_colours(mapper, fig, r, options, column, title,
                              domain=None):
    """Paint *r*'s shapes by their *column* and draw its colour key under
    *title*, as ``colorvar()`` paints a twoway layer: the levels, the
    colours and the key are ``_apply_colorvar``'s, read from the colour
    options typed.  *domain*: the values the levels are cut from when
    they are not *r*'s own alone (by()'s panels together)."""
    opts = {k: options[k] for k in _DASH_EXTRA_COLOUR_OPTS
            if options.get(k) not in (None, "")}
    opts["colorvar"] = column
    if not any(opts.get(k) for k in ("colorrule", "colorlist", "colorstart",
                                     "colorend")):
        # D139: with no colour typed, one hue from light to dark, which
        # every viewer tells apart by its lightness alone.
        opts.update(colorrule="linear", colorstart=_DASH_EXTRA_RAMP[0],
                    colorend=_DASH_EXTRA_RAMP[1])
    held = (getattr(mapper, "colorvar_domain", None),
            getattr(mapper, "variable_labels", None),
            getattr(mapper, "colorvar_type", None))
    mapper.colorvar_domain = domain
    # The key's swatches are blocks, as a bar's are.
    mapper.colorvar_type = "bar"
    mapper.variable_labels = dict(held[1] or {}, **{column: title})
    try:
        mapper._apply_colorvar(fig, r, r.data_source, opts)
    finally:
        (mapper.colorvar_domain, mapper.variable_labels,
         mapper.colorvar_type) = held
    # The plot legend's stand-in for the layer is not wanted: the shapes
    # are keyed by the colour key alone.
    proxy = getattr(r, "_dash_key_proxy", None)
    if proxy is not None:
        fig.renderers = [x for x in fig.renderers if x is not proxy]
        r._dash_key_proxy = None


def _dash_extra_by_values(mapper, key, source, spec, names, options,
                          column):
    """The values of *column* the page function *key* gives in every
    panel of ``by()`` together (``options["byvars"]``, written by
    ``_dash_extra.ado``; the panel of all rows too under ``bytotal``), so
    every panel is coloured on one scale; None without ``by()``.  The
    rows are the whole graph's (``mapper._dash_by_whole``, every panel's
    but the total's); counted once a graph (kept on *mapper*)."""
    whole = getattr(mapper, "_dash_by_whole", None) or {}
    rid = spec["row_id"]
    byvars = [v for v in str(options.get("byvars") or "").split()
              if v in whole]
    if not byvars or any(c not in whole for c in names):
        return None
    held = getattr(mapper, "_dash_extra_by_kept", None)
    mark = (id(whole), key, tuple(byvars),
            str(options.get("bytotal") or ""), repr(sorted(
                (k, v) for k, v in spec.items() if k != "rows")))
    if held is not None and held[0] == mark:
        return held[1]
    groups = {}
    cols = [list(whole[v]) for v in byvars]
    for i, row in enumerate(whole[rid]):
        groups.setdefault(tuple(str(c[i]) for c in cols), []).append(row)
    if str(options.get("bytotal") or "") == "1":
        groups[None] = None
    frame = {c: whole[c] for c in names}
    out = []
    for rows in groups.values():
        out += list(_dash_cmd_data(key, frame, dict(spec, rows=rows))[column])
    out = np.asarray(out, dtype=float)
    mapper._dash_extra_by_kept = (mark, out)
    return out


def _dash_extra_hull(r, xcols, ycols):
    """Tell the axes what *r*'s shapes cover: the columns of its own
    source whose values the x axis and the y axis must hold, read again
    by the saved page after a recount."""
    r._dash_rows_hull = {"source": r.data_source, "view": None,
                         "x": list(xcols), "y": list(ycols), "peers": [r],
                         "static": False}


def _map_hexbin(self, fig, source, yvar, xvar, options, view=None,
                color_idx=0):
    """dash hexbin (and dash sunflower): one hexagon a group of rows,
    coloured by its count or by ``statistic()`` of a third variable.

    The grid is the plot's (``size``, ``asp``, ``orientation``, written
    by ``_dash_extra.ado``), the rows in each hexagon the page's
    ``dash_x_hexbin``.  Returns the hexagons' renderer."""
    P = _DASH_RP + "_"
    size, asp = float(options["size"]), float(options["asp"])
    orient = ("flattop" if options.get("orientation") == "flattop"
              else "pointytop")
    stat, zvar = str(options.get("stat") or ""), str(options.get("zvar") or "")
    spec = {"var": yvar, "x": xvar, "size": size, "asp": asp,
            "orientation": orient,
            "mincount": float(options.get("mincount") or 1)}
    if zvar:
        spec.update({"zvar": zvar, "stat": stat})
    wvar = _dash_extra_weight(options, spec)
    src, spec, names = _dash_extra_source(
        "hexbin", source, view, spec, [yvar, xvar, zvar, wvar])
    _dash_extra_cap(self, len(src.data[P + "q"]), "hexagons")
    r = fig.hex_tile(q=P + "q", r=P + "r", size=size, aspect_scale=asp,
                     orientation=orient, source=src, line_color="white",
                     line_width=0.5,
                     nonselection_fill_alpha=_NONSELECTION_ALPHA,
                     nonselection_line_alpha=_NONSELECTION_ALPHA)
    name = "%s of %s" % (stat, zvar) if zvar else "count"
    _dash_extra_value_colours(
        self, fig, r, options, P + "value", name,
        _dash_extra_by_values(self, "hexbin", source, spec, names, options,
                              P + "value"))
    _dash_extra_hull(r, [P + "x0", P + "x1"], [P + "y0", P + "y1"])
    fields = [(P + "value", name),
              (P + "x", _dash_var_label(self.variable_labels, xvar, xvar)),
              (P + "y", _dash_var_label(self.variable_labels, yvar, yvar)),
              (P + "n", "rows")]
    _dash_extra_wire(fig, r, "hexbin", source, view, spec, names,
                     [(t, "@{%s}" % c) for c, t in fields], fields)
    return r


def _dash_extra_axis(mapper, options, letter, var):
    """One axis of dash heatmap as the page function reads it, from the
    plot's options (``_dash_extra.ado``): ``{"levels", "labels", "miss"}``
    (a cell a value, named by its value label or its number) or ``{"lo",
    "w", "n"}`` (bins)."""
    if options.get(letter + "mode") == "bins":
        return {"lo": float(options[letter + "lo"]),
                "w": float(options[letter + "w"]),
                "n": int(options[letter + "n"])}
    levels = [float(v) for v in str(options.get(letter + "levels")
                                    or "").split()]
    named = _dash_value_labels_for(var, mapper.value_labels,
                                   mapper.value_label_names) or {}
    # (The codes are text as the data file writes them, "0".)
    named = {str(k): t for k, t in named.items()}
    labels = [str(named.get("%.16g" % v, "%g" % v)) for v in levels]
    return {"levels": levels, "labels": labels,
            "miss": 1 if str(options.get(letter + "miss") or "") == "1"
            else 0}


def _map_heatmap(self, fig, source, yvar, xvar, options, view=None,
                 color_idx=0):
    """dash heatmap: one rectangle a pair of cells of x and y, coloured
    by its rows' count or by ``stat`` of a third variable; ``values``
    prints the number in each.

    The cells are the plot's (``_dash_extra.ado``), the rows in each the
    page's ``dash_x_heatmap``.  Returns the rectangles' renderer."""
    P = _DASH_RP + "_"
    stat, zvar = str(options.get("stat") or "count"), \
        str(options.get("zvar") or "")
    spec = {"var": yvar, "x": xvar,
            "xax": _dash_extra_axis(self, options, "x", xvar),
            "yax": _dash_extra_axis(self, options, "y", yvar)}
    if zvar:
        spec.update({"zvar": zvar, "stat": stat})
    wvar = _dash_extra_weight(options, spec)
    src, spec, names = _dash_extra_source(
        "heatmap", source, view, spec, [yvar, xvar, zvar, wvar])
    _dash_extra_cap(self, len(src.data[P + "x"]), "cells")
    r = fig.rect(x=P + "x", y=P + "y", width=P + "w", height=P + "h",
                 source=src, line_color="white", line_width=0.5,
                 nonselection_fill_alpha=_NONSELECTION_ALPHA,
                 nonselection_line_alpha=_NONSELECTION_ALPHA)
    name = "%s of %s" % (stat, zvar) if zvar else "count"
    domain = _dash_extra_by_values(self, "heatmap", source, spec, names,
                                   options, P + "value")
    if domain is not None and len(domain):
        # A number's colour is chosen on the scale its cell is coloured
        # on: every panel's together.
        spec["dom"] = [float(np.nanmin(domain)), float(np.nanmax(domain))]
        src.data[P + "tc"] = _dash_cmd_data(
            "heatmap", {c: source.data[c] for c in names},
            dict(spec, rows=GlyphMapper._agg_member_ids(source, view)
                 if view is not None else None))[P + "tc"]
    _dash_extra_value_colours(self, fig, r, options, P + "value", name,
                              domain)
    _dash_extra_hull(r, [P + "x0", P + "x1"], [P + "y0", P + "y1"])
    if str(options.get("values") or "") == "1":
        t = fig.text(x=P + "x", y=P + "y", text=P + "text", source=src,
                     text_align="center", text_baseline="middle",
                     text_font_size="9pt", text_color=P + "tc")
        t._dash_no_hover = True
    fields = [(P + "value", name),
              (P + "xl", _dash_var_label(self.variable_labels, xvar, xvar)),
              (P + "yl", _dash_var_label(self.variable_labels, yvar, yvar)),
              (P + "n", "rows")]
    _dash_extra_wire(fig, r, "heatmap", source, view, spec, names,
                     [(t_, "@{%s}" % c) for c, t_ in fields], fields)
    return r


#: D139: the colours of a type's series when none is typed, told apart
#: with any colour sight (Okabe and Ito's, less its red and its green):
#: blue, orange, sky blue, purple, yellow, grey.
_DASH_EXTRA_SAFE = ("#0072B2", "#E69F00", "#56B4E9", "#CC79A7", "#F0E442",
                    "#999999")


def _dash_extra_list(options, name):
    """A list one of ``_dash_extra.ado``'s options holds, its items
    parted by tabs; empty for none."""
    text = str(options.get(name) or "")
    return text.split("\t") if text else []


def _dash_extra_look(options, n=1, alpha=0.75):
    """The fill and outline of a type's *n* series from the options typed
    (``colors`` both, ``fcolors``, ``lcolors``, each a list a series --
    the type's ``color()``, ``fcolor()``, ``lcolor()``, written under
    names dash does not read as one colour;
    ``fintensity()`` is the fill's opacity in percent, *alpha* with none
    typed; ``lwidth()`` the outline's width): ``{"fill": [...], "line":
    [...], "alpha", "width"}``.  With none typed, the series take
    ``_DASH_EXTRA_SAFE`` in order and a dark outline of the same colour
    is left to the caller (``line`` None)."""
    def colours(name):
        out = []
        for word in re.findall(r'"[^"]*"|\S+', str(options.get(name) or "")):
            word = word.strip('"')
            hexv, _a = OptionTranslator.parse_color_alpha(word, option=name)
            if hexv:
                out.append(hexv)
        return out
    both = colours("colors")
    fill = colours("fcolors") or both or list(_DASH_EXTRA_SAFE)
    line = colours("lcolors") or both or None
    try:
        alpha = min(1.0, max(0.0, float(options.get("fintensity")) / 100.0))
    except (TypeError, ValueError):
        pass
    width = OptionTranslator.translate_lwidth(
        str(options.get("lwidth") or ""), default_px=1.0) \
        if options.get("lwidth") else 1.0
    return {"fill": [fill[i % len(fill)] for i in range(max(1, n))],
            "line": None if line is None else
            [line[i % len(line)] for i in range(max(1, n))],
            "alpha": alpha, "width": float(width)}


def _dash_extra_keys(fig, r, labels, fills, lines, alpha):
    """Give *r* a legend key a series (as a graph bar's series have,
    ``_dash_gbar_legend``): *labels* with swatches of *fills* and
    *lines*.  One series has no key, as twoway draws none."""
    nan = [float("nan")]
    keys = []
    for i, text in enumerate(labels if len(labels) > 1 else ()):
        sw = fig.quad(left=nan, right=nan, top=nan, bottom=nan,
                      fill_color=fills[i % len(fills)], fill_alpha=alpha,
                      line_color=lines[i % len(lines)],
                      legend_label=str(text) or " ",
                      name="%sshape_key_%d" % (_DASH_SWATCH_PREFIX,
                                               len(fig.renderers)))
        sw._dash_key_glyph = True
        sw._dash_key_box = True
        keys.append((str(text), sw))
    r._dash_shape_keys = keys
    return keys


def _dash_extra_density_spec(mapper, options, yvar):
    """The page function's spec that dash ridgeline and dash violin
    share, from the plot's options (``_dash_extra.ado``): the groups
    (``_dash_extra_group_spec``), the kernel, the bandwidth, the number
    of points.  Returns ``(spec, the variables, the columns read)``."""
    spec, vars_, cols = _dash_extra_group_spec(options, yvar)
    spec.update({"kernel": str(options.get("kernel") or "epanechnikov"),
                 "n": int(float(options.get("n") or 100)),
                 "common": 1 if str(options.get("common") or "") == "1"
                 else 0})
    try:
        spec["bw"] = float(options.get("bw"))
    except (TypeError, ValueError):
        spec["bw"] = 0.0
    return spec, vars_, cols


def _dash_extra_group_spec(options, yvar):
    """The groups of a type that draws one thing a group, as its page
    function reads them, from the plot's options (``_dash_extra.ado``):
    the variables, ``over()``'s variable, its levels and their labels,
    the weight.  Returns ``(spec, the variables, the columns read)``."""
    vars_ = str(options.get("vlist") or yvar).split()
    over = str(options.get("over") or "")
    spec = {"vars": vars_}
    if over:
        spec.update({"over": over,
                     "levels": _dash_extra_list(options, "olevels"),
                     "labels": _dash_extra_list(options, "olabels"),
                     "otype": "str" if options.get("otype") == "str"
                     else "num",
                     "miss": 1 if str(options.get("omiss") or "") == "1"
                     else 0})
    else:
        spec["labels"] = _dash_extra_list(options, "vlabels") or list(vars_)
    wvar = _dash_extra_weight(options, spec)
    return spec, vars_, vars_ + [over, wvar]


def _map_ridgeline(self, fig, source, yvar, xvar, options, view=None,
                   color_idx=0):
    """dash ridgeline: one ridge a level of ``over()`` (or a variable),
    the group's kernel density standing on its row, the first at the top
    and each drawn over the one above it.

    The densities are the page's ``dash_x_ridgeline``, dash kdensity's
    own arithmetic.  Returns the ridges' renderer."""
    P = _DASH_RP + "_"
    spec, vars_, cols = _dash_extra_density_spec(self, options, yvar)
    try:
        spec["overlap"] = float(options.get("overlap"))
    except (TypeError, ValueError):
        spec["overlap"] = 1.5
    src, spec, names = _dash_extra_source("ridgeline", source, view, spec,
                                          cols)
    _dash_extra_cap(self, len(src.data[P + "pos"]), "ridges")
    look = _dash_extra_look(options)
    r = fig.patches(xs=P + "xs", ys=P + "ys", source=src,
                    fill_color=look["fill"][0], fill_alpha=look["alpha"],
                    line_color=(look["line"] or ["#ffffff"])[0],
                    line_width=look["width"],
                    nonselection_fill_alpha=_NONSELECTION_ALPHA,
                    nonselection_line_alpha=_NONSELECTION_ALPHA)
    _dash_extra_hull(r, [P + "x0", P + "x1"], [P + "y0", P + "y1"])
    what = (_dash_var_label(self.variable_labels, spec["over"],
                            spec["over"]) if spec.get("over")
            else "variable")
    fields = [(P + "label", what), (P + "n", "rows"),
              (P + "bw", "bandwidth"), (P + "med", "median")]
    _dash_extra_wire(fig, r, "ridgeline", source, view, spec, names,
                     [(t, "@{%s}" % c) for c, t in fields], fields)
    return r


def _map_violin(self, fig, source, yvar, xvar, options, view=None,
                color_idx=0):
    """dash violin: one violin a level of ``over()`` and variable (or a
    variable), the group's kernel density mirrored about its place, with
    a box inside: the adjacent values (a thin line), the quartiles (a
    thick one) and the median (a dot).  ``nobox`` leaves the lines out,
    ``nomedian`` the dot; ``horizontal`` turns the graph.

    The densities and the box are the page's ``dash_x_violin``.  Returns
    the violins' renderer."""
    P = _DASH_RP + "_"
    spec, vars_, cols = _dash_extra_density_spec(self, options, yvar)
    hz = str(options.get("horizontal") or "") == "1"
    spec.update({"scale": str(options.get("scale") or "area"),
                 "side": str(options.get("side") or "both"),
                 "horizontal": 1 if hz else 0})
    series = len(vars_) if spec.get("over") else 1
    look = _dash_extra_look(options, series)
    lines = look["line"] or look["fill"]
    # A row's colours are its variable's: columns the page function
    # writes, so a recount keeps them.
    spec["paint"] = {"fill": look["fill"], "line": lines}
    src, spec, names = _dash_extra_source("violin", source, view, spec,
                                          cols)
    _dash_extra_cap(self, len(src.data[P + "c"]), "violins")
    r = fig.patches(xs=P + "xs", ys=P + "ys", source=src,
                    fill_color=P + "fill", fill_alpha=look["alpha"],
                    line_color=P + "line", line_width=look["width"],
                    nonselection_fill_alpha=_NONSELECTION_ALPHA,
                    nonselection_line_alpha=_NONSELECTION_ALPHA)
    a, b = ("y", "x") if hz else ("x", "y")
    if str(options.get("nobox") or "") != "1":
        for lo, hi, w in ((P + "lo", P + "hi", 1.0),
                          (P + "q1", P + "q3", 4.0)):
            s = fig.segment(**{a + "0": P + "c", a + "1": P + "c",
                               b + "0": lo, b + "1": hi},
                            source=src, line_color="#222222", line_width=w)
            s._dash_no_hover = True
    if str(options.get("nomedian") or "") != "1":
        m = fig.scatter(**{a: P + "c", b: P + "med"}, source=src, size=5,
                        fill_color="#ffffff", line_color="#222222")
        m._dash_no_hover = True
    _dash_extra_keys(fig, r, [
        _dash_var_label(self.variable_labels, v, v) for v in vars_]
        if series > 1 else [], look["fill"], lines, look["alpha"])
    _dash_extra_hull(r, [P + "x0", P + "x1"], [P + "y0", P + "y1"])
    what = (_dash_var_label(self.variable_labels, spec["over"],
                            spec["over"]) if spec.get("over")
            else "variable")
    fields = [(P + "label", what), (P + "n", "rows"),
              (P + "med", "median"), (P + "q1", "lower quartile"),
              (P + "q3", "upper quartile"), (P + "bw", "bandwidth")]
    _dash_extra_wire(fig, r, "violin", source, view, spec, names,
                     [(t, "@{%s}" % c) for c, t in fields], fields)
    return r


def _dash_extra_column(source, stem, values):
    """Add *values*, one a row, to *source* as a working column of this
    layer's own, named from *stem* past any name the source holds (as a
    jittered scatter's points are added, ``_linked_jitter_columns``).
    Returns the column's name."""
    name, k = "%s_%s" % (_DASH_RP, stem), 1
    while name in source.data:
        k += 1
        name = "%s_%s_%d" % (_DASH_RP, stem, k)
    source.data[name] = np.asarray(values, dtype=float)
    return name


def _dash_extra_rgb(colour):
    """``#rrggbb`` as the ``"r g b"`` text a twoway colour option holds."""
    return " ".join(str(int(colour[i:i + 2], 16)) for i in (1, 3, 5))


def _dash_extra_points(mapper, fig, source, ycol, xcol, options, colour,
                       view, color_idx):
    """The points of a type, one a row of *source*, as twoway scatter
    draws its markers: the scheme's symbol, size and outline, the type's
    ``msymbol()`` and ``msize()``, in the hex *colour*.  Drawn from
    *source* itself, a row with no number in *xcol* or *ycol* not drawn,
    so the points are the rows a filter keeps and a linked graph
    selects.  Returns the renderer."""
    opts = {"mcolor": _dash_extra_rgb(colour)}
    for k in ("msymbol", "msize"):
        if options.get(k) not in (None, ""):
            opts[k] = options[k]
    marker, hollow, factor = mapper._marker_traits(color_idx, opts)
    kw = dict(x=xcol, y=ycol, source=source, marker=marker,
              size=mapper.scheme.default_marker_size(color_idx),
              fill_color=colour, line_color=colour,
              alpha=mapper._scheme_alpha(color_idx, "scatter"),
              line_width=mapper.scheme.plot_line_width(color_idx, "mark"))
    if view is not None:
        kw["view"] = view
    r = fig.scatter(**kw)
    mapper._apply_marker_opts(r, opts, traits=(
        hollow, factor, mapper._marker_symbol_name(color_idx, opts)))
    return r


def _map_ellipse(self, fig, source, yvar, xvar, options, view=None,
                 color_idx=0):
    """dash ellipse: the points, and over them one ellipse a group (a
    level of ``over()``, or all rows): the data's at ``level`` percent,
    or under ``mean`` the means'.  ``noscatter`` leaves the points out,
    ``nofill`` the fill.

    The ellipses are the page's ``dash_x_ellipse``; the points are the
    layer's rows, each in its group's colour.  Returns the ellipses'
    renderer."""
    from bokeh.models import CustomJSTransform
    from bokeh.transform import transform
    P = _DASH_RP + "_"
    spec, _vars, cols = _dash_extra_group_spec(options, yvar)
    spec.pop("vars")
    over = spec.get("over")
    spec.update({"var": yvar, "x": xvar,
                 "level": float(options.get("level") or 95),
                 "mean": 1 if str(options.get("mean") or "") == "1" else 0,
                 "n": int(float(options.get("n") or 100))})
    labels = (list(spec["labels"]) + (["."] if spec.get("miss") else [])
              if over else [])
    # The fill is faint, as the band of a confidence interval is.
    look = _dash_extra_look(options, max(1, len(labels)), alpha=0.2)
    lines = look["line"] or look["fill"]
    spec["paint"] = {"fill": look["fill"], "line": lines}
    src, spec, names = _dash_extra_source("ellipse", source, view, spec,
                                          cols + [xvar])
    if str(options.get("noscatter") or "") != "1":
        # Each row's group (every row of the source, so that a filter
        # leaves the points their colours), and its x where it is drawn.
        own = _dash_cmd_data("ellipse",
                             {c: source.data[c] for c in names},
                             dict(spec, points=1))
        gcol = _dash_extra_column(source, "eg", own[P + "g"])
        xcol = _dash_extra_column(source, "ex", own[P + "px"])
        pts = _dash_extra_points(self, fig, source, yvar, xcol, options,
                                 lines[0], view, color_idx)
        paint = transform(gcol, CustomJSTransform(
            args={"colors": lines}, func=_DASH_SHAPE_COLOR_JS[0],
            v_func=_DASH_SHAPE_COLOR_JS[1]))
        pts.glyph.fill_color = paint
        pts.glyph.line_color = paint
    r = fig.patches(xs=P + "xs", ys=P + "ys", source=src,
                    fill_color=P + "fill",
                    fill_alpha=0.0 if str(options.get("nofill") or "") == "1"
                    else look["alpha"],
                    line_color=P + "line",
                    line_width=look["width"] if options.get("lwidth")
                    else 1.5,
                    nonselection_fill_alpha=0.05,
                    nonselection_line_alpha=_NONSELECTION_ALPHA)
    _dash_extra_keys(fig, r, labels, look["fill"], lines, look["alpha"])
    _dash_extra_hull(r, [P + "x0", P + "x1"], [P + "y0", P + "y1"])
    fields = ([(P + "label", _dash_var_label(self.variable_labels, over,
                                             over))] if over else []) + [
        (P + "n", "rows"), (P + "level", "level"),
        (P + "mx", "mean of " + _dash_var_label(self.variable_labels, xvar,
                                                xvar)),
        (P + "my", "mean of " + _dash_var_label(self.variable_labels, yvar,
                                                yvar))]
    _dash_extra_wire(fig, r, "ellipse", source, view, spec, names,
                     [(t, "@{%s}" % c) for c, t in fields], fields)
    return r


def _map_strip(self, fig, source, yvar, xvar, options, view=None,
               color_idx=0):
    """dash strip: one point a row and variable, at its value and at its
    group's place (a level of ``over()``, the variables side by side; or
    a variable).  ``jitter`` spreads the points at random over that
    percent of a group's room (seeded by ``jitterseed``), ``stack``
    stands the rows of one value side by side; ``mean`` and ``median``
    draw a mark across each group; ``horizontal`` turns the graph.

    The places and the marks are the page's ``dash_x_strip``.  A point is
    its row, selected and filtered as a scatter's; its place is a column
    of this layer's own on the rows' source, kept when a filter moves.
    Returns the first variable's points."""
    P = _DASH_RP + "_"
    spec, vars_, cols = _dash_extra_group_spec(options, yvar)
    hz = str(options.get("horizontal") or "") == "1"
    stack = str(options.get("stack") or "") == "1"
    spec["horizontal"] = 1 if hz else 0
    full = dict(spec, prefix=_DASH_RP, row_id=_ROW_ID_COLUMN)
    names = list(dict.fromkeys([c for c in cols if c] + [_ROW_ID_COLUMN]))
    lost = [c for c in names if c not in source.data]
    if lost:
        raise ValueError("dash: the layer's rows hold no variable "
                         + ", ".join(lost))
    own = _dash_cmd_data("strip", {c: source.data[c] for c in names},
                         dict(full, points=1, stack=1 if stack else 0))
    try:
        pct = max(0.0, min(100.0, float(options.get("jitter") or 0)))
    except (TypeError, ValueError):
        pct = 0.0
    rng = np.random.default_rng(_jitter_seed(options))
    series = len(vars_) if spec.get("over") else 1
    look = _dash_extra_look({"colors": options.get("colors")}, series)
    first = None
    for vi, var in enumerate(vars_):
        pos = np.asarray(own[P + "p%d" % vi], dtype=float)
        if pct and not stack:
            pos = pos + rng.uniform(-1.0, 1.0, len(pos)) \
                * own[P + "half"][0] * pct / 100.0
        col = _dash_extra_column(source, "sp", pos)
        r = _dash_extra_points(
            self, fig, source, col if hz else var, var if hz else col,
            options, look["fill"][vi % len(look["fill"])], view,
            color_idx + vi)
        first = first or r
    _dash_extra_keys(fig, first, [
        _dash_var_label(self.variable_labels, v, v) for v in vars_]
        if series > 1 else [], look["fill"], look["fill"], 1.0)
    marks = [(c, dash) for k, c, dash in (
        ("mean", P + "mean", "solid"), ("median", P + "med", "dashed"))
        if str(options.get(k) or "") == "1"]
    # The marks' rows also tell the axes how far the groups reach (half a
    # place past the first and the last), so they are counted, and a
    # line that is not seen is drawn along them, with no mark asked for.
    src, spec, names = _dash_extra_source("strip", source, view, spec, cols)
    a, b = ("y", "x") if hz else ("x", "y")
    drawn = [fig.segment(**{a + "0": P + "a0", a + "1": P + "a1",
                            b + "0": c, b + "1": c}, source=src,
                         line_color="#222222", line_width=2,
                         line_dash=dash, line_alpha=1.0 if marks else 0.0)
             for c, dash in (marks or [(P + "med", "solid")])]
    for extra in drawn[0 if not marks else 1:]:
        extra._dash_no_hover = True
    m = drawn[0]
    _dash_extra_hull(m, [P + "x0", P + "x1"], [P + "y0", P + "y1"])
    if marks:
        what = (_dash_var_label(self.variable_labels, spec["over"],
                                spec["over"]) if spec.get("over")
                else "variable")
        fields = [(P + "label", what), (P + "n", "rows"),
                  (P + "mean", "mean"), (P + "med", "median")]
        _dash_extra_wire(fig, m, "strip", source, view, spec, names,
                         [(t, "@{%s}" % c) for c, t in fields], fields)
    return first


def _dash_extra_stack(self, key, fig, source, yvar, xvar, options, view):
    """The layer of dash stackarea and dash streamgraph (*key*): one area
    a series -- a variable, or a level of ``over()`` -- stacked along x,
    and over each area's upper edge a line that is not seen, which
    answers the pointer with the series' value and share at that x.

    The stack is the page's ``dash_x_stack``, on the x of the build's
    rows, which a filter keeps.  A click on an area selects the series'
    rows; a box or a lasso selects nothing here (D138).  Returns the
    areas' renderer."""
    P = _DASH_RP + "_"
    spec, vars_, cols = _dash_extra_group_spec(options, yvar)
    over = spec.get("over")
    spec.update({"x": xvar,
                 "percent": 1 if key == "stackarea"
                 and str(options.get("percent") or "") == "1" else 0,
                 "reverse": 1 if str(options.get("reverse") or "") == "1"
                 else 0,
                 "smooth": 1 if str(options.get("smooth") or "") == "1"
                 else 0,
                 "baseline": str(options.get("baseline") or "")
                 if key == "streamgraph" else ""})
    if key == "streamgraph" and not spec["baseline"]:
        spec["baseline"] = "silhouette"
    k = (len(spec["levels"]) + spec["miss"]) if over else len(vars_)
    look = _dash_extra_look(options, max(1, k), alpha=0.85)
    spec["paint"] = {"fill": look["fill"]}
    cols = cols + [xvar]
    # The x of the build's rows: the grid every later count is made on.
    _src, first, names = _dash_extra_source(
        key, source, view, dict(spec, flat=1, smooth=0), cols)
    spec["grid"] = [float(v) for v in _src.data[P + "x"]]
    src, spec, names = _dash_extra_source(key, source, view, spec, cols)
    _dash_extra_cap(self, k * len(spec["grid"]), "points of the areas")
    r = fig.patches(xs=P + "xs", ys=P + "ys", source=src,
                    fill_color=P + "fill", fill_alpha=look["alpha"],
                    line_color=(look["line"] or ["#ffffff"])[0],
                    line_width=look["width"] if options.get("lwidth")
                    else 0.5,
                    nonselection_fill_alpha=_NONSELECTION_ALPHA,
                    nonselection_line_alpha=_NONSELECTION_ALPHA)
    labels = [str(t) for t in src.data[P + "label"]]
    fills = list(src.data[P + "fill"])
    _dash_extra_keys(fig, r, labels, fills, fills, look["alpha"])
    _dash_extra_hull(r, [P + "x0", P + "x1"], [P + "y0", P + "y1"])
    fields = [(P + "label", "series"), (P + "total", "total"),
              (P + "n", "rows")]
    _dash_extra_wire(fig, r, key, source, view, spec, names, [], fields)
    # The areas answer through the lines below, each x its own values.
    r._dash_no_hover = True
    flat, fspec, fnames = _dash_extra_source(key, source, view,
                                             dict(spec, flat=1), cols)
    xrow, xfmt = _dash_hover_row(
        P + "x", _dash_var_label(self.variable_labels, xvar, xvar),
        self.formats.get(xvar, ""), self.date_vars.get(xvar, ""),
        self.storage_types.get(xvar, ""), None)
    what = "share" if spec["percent"] else "value"
    for i, text in enumerate(labels):
        edge = fig.line(x=P + "x", y=P + "t%d" % i, source=flat,
                        line_alpha=0.0, line_width=6)
        if i == 0:
            edge._dash_agg_source = flat
            edge._dash_agg_config = {"type": "cmd", "key": key,
                                     "spec": fspec, "cols": fnames}
            edge._dash_agg_rows = GlyphMapper._agg_member_ids(source, view)
        rows = [("series", text), xrow, (what, "@{%sv%d}" % (P, i))]
        if not spec["percent"]:
            rows.append(("share", "@{%ss%d}{0.0}%%" % (P, i)))
        # (The figure's hover builder makes the tool: _dash_build_hover.)
        edge._dash_shape_hover = rows
        edge._dash_shape_hover_mode = "vline"
        edge._dash_shape_hover_formats = {xfmt[0]: xfmt[1]} if xfmt else {}
    return r


def _map_stackarea(self, fig, source, yvar, xvar, options, view=None,
                   color_idx=0):
    """dash stackarea: the series stacked up from zero (a value below
    zero down from it); ``percent`` stacks each x's shares.  See
    ``_dash_extra_stack``."""
    return _dash_extra_stack(self, "stackarea", fig, source, yvar, xvar,
                             options, view)


def _map_streamgraph(self, fig, source, yvar, xvar, options, view=None,
                     color_idx=0):
    """dash streamgraph: the series stacked about a moving baseline
    (``baseline``: silhouette or wiggle), ``smooth`` drawing each through
    its values by a curve.  See ``_dash_extra_stack``."""
    return _dash_extra_stack(self, "streamgraph", fig, source, yvar, xvar,
                             options, view)


def _dash_safe_pie(scheme):
    """A copy of *scheme* as ``_gpie_look`` reads one, its slice colours
    ``_DASH_EXTRA_SAFE`` at full strength; everything else is the
    scheme's own."""
    import copy
    safe = copy.copy(scheme)
    safe.p_colors = list(_DASH_EXTRA_SAFE)
    safe.pie_fill = list(_DASH_EXTRA_SAFE)
    safe.pie_fill_intensity = 1.0
    return safe


def _map_donut(self, fig, source, yvar, xvar, options, view=None,
               color_idx=0):
    """dash donut: graph pie's slices (``_shapes_gpie``, every option of
    graph pie; coloured from ``_DASH_EXTRA_SAFE`` where graph pie takes
    the scheme's) drawn as a ring, its hole ``hole`` percent of the radius
    (50 with none typed; 0 is the pie), with under ``total`` one text in
    the hole: ``total_text``, or with none the slices' total.  The text
    is the page function's, so a recount rewrites it.  Returns the
    slices' renderer."""
    try:
        hole = float(options.get("hole"))
    except (TypeError, ValueError):
        hole = 50.0
    hole = min(99.0, max(0.0, hole)) / 100.0
    total = str(options.get("total") or "") == "1"

    def compute(mapper, row, fig_, source_, yvar_, xvar_, options_, view_,
                color_idx_):
        spec, look = _shapes_gpie(mapper, row, fig_, source_, yvar_, xvar_,
                                  options_, view_, color_idx_)
        # The slices' colours are dash's own choice here, so they are
        # those every viewer can tell apart (D139), not the scheme's.
        look.update(_gpie_look(options_, _dash_safe_pie(mapper.scheme),
                               mapper))
        spec["pie"]["hole"] = hole
        if total:
            spec["pie"]["total"] = {
                "text": str(options.get("total_text") or "")}
        look["hole"] = hole
        return spec, look
    r = self._map_shapes("gpie", compute, fig, source, yvar, xvar, options,
                         view, color_idx)
    P = r._dash_shape_spec["prefix"] + "_"
    if total and P + "tt" in r.data_source.data:
        size, colour = _dash_gbar_textstyle(self.scheme, "text_option")
        tb = _dash_shape_textbox(self, fig, r, _dash_gbar_subs([], box=True),
                                 size or self.scheme.bar_label_size,
                                 colour or "#000000")
        r._dash_donut_total = tb.add(
            P + "tt", tb.where(dict(x=P + "tx", y=P + "ty"), 0, 0, 0, 0),
            P + "tt")
    return r


#: The page script of :func:`_dash_extra_fit_frame`.  What it knows of
#: the view is kept on the figure (``fig._dash_fit``): whether the view is
#: the fit, and the frame's size when it last set the ranges.  It runs a
#: moment after the change that called it, when both ranges of a zoom or
#: of a filter's new axes are set, and listens to the ranges itself.
_DASH_FIT_FRAME_JS = """
const st = fig._dash_fit || (fig._dash_fit = {at: true, wait: false});
st.run = () => {
    const iw = fig.inner_width, ih = fig.inner_height;
    if (!(iw > 0 && ih > 0)) return;
    const xr = fig.x_range, yr = fig.y_range;
    const fw = Math.max(box[1] - box[0], (box[3] - box[2]) * iw / ih);
    const fh = fw * ih / iw;
    const bx = (box[0] + box[1]) / 2, by = (box[2] + box[3]) / 2;
    const w0 = xr.end - xr.start, h0 = yr.end - yr.start;
    const near = (a, b) => Math.abs(a - b) <= 1e-7 * fw;
    const square = Math.abs(w0 / iw - h0 / ih) <= 1e-7 * Math.abs(fw / iw);
    const sized = st.iw !== iw || st.ih !== ih;
    if (square && !sized) {
        // A move that keeps the scale is the reader's: is it the fit?
        st.at = near(w0, fw) && near(xr.start, bx - fw / 2)
            && near(yr.start, by - fh / 2);
        st.view = [xr.start, xr.end, yr.start, yr.end];
        return;
    }
    // Ranges of two scales.  At the fit: the fit again.  In a view of
    // the reader's: a box drawn inside it is squared about its middle;
    // anything else (a filter's new axes) is put back as it was.
    const v = st.view;
    const within = !!v && xr.start >= v[0] - 1e-7 * fw && xr.end <= v[1] + 1e-7 * fw
        && yr.start >= v[2] - 1e-7 * fw && yr.end <= v[3] + 1e-7 * fw;
    const back = !st.at && !!v && !within;
    const cx = st.at ? bx : back ? (v[0] + v[1]) / 2 : (xr.start + xr.end) / 2;
    const cy = st.at ? by : back ? (v[2] + v[3]) / 2 : (yr.start + yr.end) / 2;
    const w = st.at ? fw : back ? v[1] - v[0] : w0;
    const h = w * ih / iw;
    st.iw = iw; st.ih = ih;
    st.view = [cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2];
    xr.setv({start: cx - w / 2, end: cx + w / 2,
             reset_start: bx - fw / 2, reset_end: bx + fw / 2});
    yr.setv({start: cy - h / 2, end: cy + h / 2,
             reset_start: by - fh / 2, reset_end: by + fh / 2});
};
st.kick = st.kick || (() => {
    if (st.wait) return;
    st.wait = true;
    setTimeout(() => { st.wait = false; st.run(); }, 0);
});
if (!st.hooked) {
    // The ranges the page holds now (the build's finish may have put
    // others in place of the mapper's): a change of either is looked at.
    st.hooked = true;
    for (const r of [fig.x_range, fig.y_range])
        for (const p of ["start", "end"])
            r.properties[p].change.connect(() => st.kick());
}
st.kick();
"""


def _dash_extra_fit_frame(fig, box):
    """Keep one scale across and up in *fig* at every drawn size (a map's
    metres, a network's circle): the page sets the two ranges from the
    plot region's drawn size so that *box* (``[x0, x1, y0, y1]``) just
    fits in the middle.  A view the reader has moved keeps its middle and
    its width when the page is resized; ranges set unequal while the view
    is the fit (a filter's new axes) are set back to it, so a filter
    moves nothing.  The reset tool returns to the fit.  Returns the
    callback."""
    from bokeh.models import CustomJS
    cb = CustomJS(args={"fig": fig, "box": [float(v) for v in box]},
                  code=_dash_js_guarded(_DASH_FIT_FRAME_JS))
    cb.tags = ["dash_fit_frame"]
    for prop in ("inner_width", "inner_height"):
        fig.js_on_change(prop, cb)
    fig._dash_fit_frame = cb
    return cb


def _dash_extra_no_axes(fig):
    """Hide *fig*'s axes and grid lines: a type that fills its plot
    region with shapes of its own has no scale to show."""
    for ax in list(fig.xaxis) + list(fig.yaxis):
        ax.visible = False
    for g in list(fig.xgrid) + list(fig.ygrid):
        g.visible = False


def _dash_extra_cells_spec(mapper, options, yvar):
    """The spec of a type that draws one statistic a category (the
    page's ``dash_x_cells``) from the plot's options: the y variable
    (none: a count of rows), its format, ``over()``'s levels, ``group``'s
    (the second grouping) and the weight.  Returns ``(spec, the columns
    read, the number of groups)``."""
    over = str(options.get("over") or "")
    group = str(options.get("group") or "")
    spec = {"y": yvar or "", "over": over,
            "levels": _dash_extra_list(options, "olevels"),
            "labels": _dash_extra_list(options, "olabels"),
            "otype": "str" if options.get("otype") == "str" else "num",
            "miss": 1 if str(options.get("omiss") or "") == "1" else 0,
            "stat": str(options.get("stat") or "sum"),
            "fmt": str(mapper.formats.get(yvar) or ""),
            "storage": str(mapper.storage_types.get(yvar) or "")}
    ng = 1
    if group:
        spec["group"] = {
            "over": group, "levels": _dash_extra_list(options, "glevels"),
            "labels": _dash_extra_list(options, "glabels"),
            "otype": "str" if options.get("gtype") == "str" else "num",
            "miss": 1 if str(options.get("gmiss") or "") == "1" else 0}
        ng = len(spec["group"]["levels"]) + spec["group"]["miss"]
    wvar = _dash_extra_weight(options, spec)
    return spec, [yvar, over, group, wvar], ng


def _dash_extra_stat_title(mapper, spec):
    """What a statistic's value is called in a tooltip: "count", or
    "<stat> of <the variable's label>"."""
    if spec["stat"] == "count" or not spec["y"]:
        return "count"
    return "%s of %s" % (spec["stat"], _dash_var_label(
        mapper.variable_labels, spec["y"], spec["y"]))


def _map_radialbar(self, fig, source, yvar, xvar, options, view=None,
                   color_idx=0):
    """dash radialbar: one bar a level of ``over()`` standing round a
    circle, its length the statistic ``stat`` of the y variable over the
    level's rows; under ``group`` the bars are gathered by a second
    variable, a band outside them naming each group and colouring its
    bars.

    The bars, the rings of the scale and the bands are the page's
    ``dash_x_radialbar``.  The bars are those of the build's rows, kept
    when a filter moves; the rings follow the values.  A click on a bar
    selects its rows; Bokeh's box and lasso tools do not test a bar here.
    Returns the bars' renderer."""
    import math
    from bokeh.models import ColumnDataSource
    P = _DASH_RP + "_"
    spec, cols, ng = _dash_extra_cells_spec(self, options, yvar)
    over = spec["over"]
    group = (spec.get("group") or {}).get("over", "")
    spec.update({
        "stat": str(options.get("stat") or "mean"),
        "scale": str(options.get("scale") or "linear"),
        "sort": 1 if str(options.get("sort") or "") == "1" else 0,
        "descending": 1 if str(options.get("descending") or "") == "1"
        else 0})
    for name, dflt in (("inner", 30.0), ("angle0", 90.0)):
        try:
            spec[name] = float(options.get(name))
        except (TypeError, ValueError):
            spec[name] = dflt
    look = _dash_extra_look(options, max(1, ng), alpha=0.9)
    spec["paint"] = {"fill": look["fill"]}
    # The bars of the build's rows: the slots every later count keeps.
    first, _spec, _names = _dash_extra_source("radialbar", source, view,
                                              spec, cols)
    spec["slots"] = [[int(g), int(l)] for g, l in first.data[P + "slot"]]
    src, spec, names = _dash_extra_source("radialbar", source, view, spec,
                                          cols)
    _dash_extra_cap(self, len(spec["slots"]), "bars")
    size, colour = _dash_gbar_textstyle(self.scheme, "small_label")
    size = size or self.scheme.bar_label_size
    colour = colour or "#000000"
    # The rings of the scale, under the bars, and their values.
    rings, rspec, rnames = _dash_extra_source(
        "radialbar", source, view, dict(spec, flat="rings"), cols)
    ring = fig.arc(x=0, y=0, radius=P + "rr", start_angle=0.0,
                   end_angle=2 * math.pi, source=rings,
                   line_color="#d0d0d0", line_width=1, level="underlay")
    ring._dash_no_hover = True
    ring._dash_agg_source = rings
    ring._dash_agg_config = {"type": "cmd", "key": "radialbar",
                             "spec": rspec, "cols": rnames}
    ring._dash_agg_rows = GlyphMapper._agg_member_ids(source, view)
    r = fig.annular_wedge(
        x=0, y=0, inner_radius=P + "r0", outer_radius=P + "r1",
        start_angle=P + "a0", end_angle=P + "a1", source=src,
        fill_color=P + "fill", fill_alpha=look["alpha"],
        line_color=(look["line"] or ["#ffffff"])[0], line_width=look["width"]
        if options.get("lwidth") else 0.5,
        nonselection_fill_alpha=_NONSELECTION_ALPHA,
        nonselection_line_alpha=_NONSELECTION_ALPHA)
    marks = fig.text(x=P + "rx", y=P + "ry", text=P + "rt", source=rings,
                     angle=P + "ra", text_font_size=size, text_color="#606060",
                     text_align="center", text_baseline="middle",
                     background_fill_color="#ffffff",
                     background_fill_alpha=0.7)
    names_ = fig.text(x=P + "lx", y=P + "ly", text=P + "label", source=src,
                      angle=P + "la", text_align=P + "lal",
                      text_baseline="middle", text_font_size=size,
                      text_color=colour)
    r._dash_radial_parts = [ring, marks, names_]
    for part in (marks, names_):
        part._dash_no_hover = True
    labels = self.variable_labels
    otitle = _dash_var_label(labels, over, over)
    what = _dash_extra_stat_title(self, spec)
    hover = [(otitle, "@{%slabel}" % P)]
    table = [(P + "label", otitle)]
    if group:
        gtitle = _dash_var_label(labels, group, group)
        hover.insert(0, (gtitle, "@{%sgroup}" % P))
        table.insert(0, (P + "group", gtitle))
        bands = ColumnDataSource(_dash_cmd_data(
            "radialbar", {c: source.data[c] for c in names},
            dict(spec, flat="bands", rows=(
                GlyphMapper._agg_member_ids(source, view)
                if view is not None else None))))
        band = fig.annular_wedge(
            x=0, y=0, inner_radius=0.64, outer_radius=0.71,
            start_angle=P + "b0", end_angle=P + "b1", source=bands,
            fill_color=P + "bfill", fill_alpha=0.35, line_color=None)
        btext = fig.text(x=P + "bx", y=P + "by", text=P + "bl", source=bands,
                         angle=P + "ba", text_align="center",
                         text_baseline="middle", text_font_size=size,
                         text_color=colour)
        for part in (band, btext):
            part._dash_no_hover = True
        r._dash_radial_parts += [band, btext]
        fills = [look["fill"][i % len(look["fill"])] for i in range(ng)]
        glabels = list(spec["group"]["labels"]) + (
            ["."] if spec["group"]["miss"] else [])
        _dash_extra_keys(fig, r, glabels, fills, fills, look["alpha"])
    hover += [(what, "@{%stext}" % P), ("rows", "@{%sn}" % P)]
    table += [(P + "text", what), (P + "n", "rows")]
    _dash_extra_wire(fig, r, "radialbar", source, view, spec, names, hover,
                     table)
    # No axis; data units square at every drawn size (the pie's frame:
    # the circle of radius 1 fills the plot region's smaller side).
    _gpie_frame(self, fig, r, options, {"whole": None})
    return r


def _map_treemap(self, fig, source, yvar, xvar, options, view=None,
                 color_idx=0):
    """dash treemap: one rectangle a level of ``over()``, its area the
    statistic ``stat`` of the y variable over the level's rows (a count
    of rows with no variable); under ``group`` (a second ``over()``) the
    levels are nested in the groups, a colour and a key a group.

    The rectangles and their labels are the page's ``dash_x_treemap``, a
    squarified layout laid out again when a filter moves.  A click or a
    box selects the rectangles' rows.  Returns the rectangles'
    renderer."""
    P = _DASH_RP + "_"
    spec, cols, ng = _dash_extra_cells_spec(self, options, yvar)
    group = spec.get("group")
    nfill = ng if group else len(spec["levels"]) + spec["miss"]
    look = _dash_extra_look(options, max(1, nfill), alpha=1.0)
    size, _colour = _dash_gbar_textstyle(self.scheme, "small_label")
    size = size or self.scheme.bar_label_size
    spec.update({"show": str(options.get("show") or "name"),
                 "paint": {"fill": look["fill"]},
                 "font": _dash_gbar_css_px(size)})
    for name, dflt in (("shape", 1.45), ("pad", 1.0)):
        try:
            spec[name] = float(options.get(name))
        except (TypeError, ValueError):
            spec[name] = dflt
    # The region as drawn, for the labels' room: its height that of
    # dash's own graph, its width by its shape.
    spec["px"] = [345.0 * spec["shape"], 345.0]
    src, spec, names = _dash_extra_source("treemap", source, view, spec,
                                          cols)
    _dash_extra_cap(self, len(src.data[P + "value"]), "rectangles")
    r = fig.quad(left=P + "x0", right=P + "x1", bottom=P + "y0",
                 top=P + "y1", source=src, fill_color=P + "fill",
                 fill_alpha=look["alpha"],
                 line_color=(look["line"] or ["#ffffff"])[0],
                 line_width=look["width"],
                 nonselection_fill_alpha=_NONSELECTION_ALPHA,
                 nonselection_line_alpha=_NONSELECTION_ALPHA)
    text = fig.text(x=P + "cx", y=P + "cy", text=P + "lt", source=src,
                    text_color=P + "ink", text_align="center",
                    text_baseline="middle", text_font_size=size)
    text._dash_no_hover = True
    r._dash_treemap_text = text
    labels = self.variable_labels
    otitle = _dash_var_label(labels, spec["over"], spec["over"])
    what = _dash_extra_stat_title(self, spec)
    hover = [(otitle, "@{%slabel}" % P), (what, "@{%stext}" % P),
             ("share", "@{%sshare}" % P), ("rows", "@{%sn}" % P)]
    table = [(P + "label", otitle), (P + "text", what),
             (P + "share", "share"), (P + "n", "rows")]
    if group:
        gtitle = _dash_var_label(labels, group["over"], group["over"])
        hover.insert(0, (gtitle, "@{%sgroup}" % P))
        table.insert(0, (P + "group", gtitle))
        fills = [look["fill"][i % len(look["fill"])] for i in range(ng)]
        _dash_extra_keys(fig, r, list(group["labels"]) + (
            ["."] if group["miss"] else []), fills, fills, look["alpha"])
    _dash_extra_wire(fig, r, "treemap", source, view, spec, names, hover,
                     table)
    _dash_extra_hull(r, [P + "x0", P + "x1"], [P + "y0", P + "y1"])
    _dash_extra_no_axes(fig)
    return r


def _map_waterfall(self, fig, source, yvar, xvar, options, view=None,
                   color_idx=0):
    """dash waterfall: one bar a level of ``over()`` from the running
    total before it to the running total after, the step's change the
    statistic ``stat`` of the y variable over the level's rows; then the
    bar of the total, and one of a subtotal after each level of
    ``subtotals``.

    The bars are the page's ``dash_x_waterfall`` on the steps of
    ``order`` (the build's, kept when a filter moves).  A rise is
    ``_DASH_EXTRA_SAFE``'s blue and a fall its orange (D139) unless
    ``risecolor``, ``fallcolor`` or ``totalcolor`` say.  A click or a
    box selects the bars' rows.  Returns the bars' renderer."""
    P = _DASH_RP + "_"
    spec, cols, _ng = _dash_extra_cells_spec(self, options, yvar)

    def flag(name):
        return 1 if str(options.get(name) or "") == "1" else 0

    def colour(name, dflt):
        hexv, _a = OptionTranslator.parse_color_alpha(
            str(options.get(name) or "").strip().strip('"'), option=name)
        return hexv or dflt
    lying = flag("horizontal")
    spec.update({
        "order": [int(v) for v in str(options.get("order") or "").split()],
        "subtotals": [int(v) for v in
                      str(options.get("subtotals") or "").split()],
        "nototal": flag("nototal"), "noconnect": flag("noconnect"),
        "horizontal": lying,
        "total_text": str(options.get("total_text") or "Total"),
        "blabel": str(options.get("blabel") or ""),
        "paint": {"rise": colour("risecolor", _DASH_EXTRA_SAFE[0]),
                  "fall": colour("fallcolor", _DASH_EXTRA_SAFE[1]),
                  "total": colour("totalcolor", _DASH_EXTRA_SAFE[5])}})
    src, spec, names = _dash_extra_source("waterfall", source, view, spec,
                                          cols)
    _dash_extra_cap(self, len(src.data[P + "pos"]), "bars")
    box = (dict(left=P + "lo", right=P + "hi", bottom=P + "p0",
                top=P + "p1") if lying else
           dict(left=P + "p0", right=P + "p1", bottom=P + "lo",
                top=P + "hi"))
    r = fig.quad(source=src, fill_color=P + "fill", line_color=P + "fill",
                 nonselection_fill_alpha=_NONSELECTION_ALPHA,
                 nonselection_line_alpha=_NONSELECTION_ALPHA, **box)
    link = (dict(x0=P + "ky", x1=P + "ky", y0=P + "k0", y1=P + "k1")
            if lying else
            dict(x0=P + "k0", x1=P + "k1", y0=P + "ky", y1=P + "ky"))
    joins = fig.segment(source=src, line_color="#666666", line_width=1,
                        **link)
    joins._dash_no_hover = True
    r._dash_waterfall_parts = [joins]
    if spec["blabel"]:
        size, colour_ = _dash_gbar_textstyle(self.scheme, "small_label")
        at = (dict(x=P + "by", y=P + "pos", text_align="left",
                   text_baseline="middle", x_offset=3) if lying else
              dict(x=P + "pos", y=P + "by", text_align="center",
                   text_baseline="bottom", y_offset=-2))
        text = fig.text(text=P + "bt", source=src,
                        text_font_size=size or self.scheme.bar_label_size,
                        text_color=colour_ or "#000000", **at)
        text._dash_no_hover = True
        r._dash_waterfall_parts.append(text)
    otitle = _dash_var_label(self.variable_labels, spec["over"],
                             spec["over"])
    what = _dash_extra_stat_title(self, spec)
    fields = [(P + "label", otitle), (P + "ctext", what),
              (P + "rtext", "running total"), (P + "n", "rows")]
    _dash_extra_wire(fig, r, "waterfall", source, view, spec, names,
                     [(t, "@{%s}" % c) for c, t in fields], fields)
    place, value = [P + "p0", P + "p1"], [P + "lo", P + "hi", P + "be"]
    _dash_extra_hull(r, value if lying else place,
                     place if lying else value)
    return r


def _dash_extra_row_hover(mapper, r, names):
    """Give *r*, a layer of one shape a row, a tooltip row a variable of
    *names*, each written in its Stata display format (a value-labelled
    one as the saved page writes any tooltip's)."""
    rows, formats = [], {}
    for v in names:
        row, fmt = _dash_hover_row(
            v, _dash_var_label(mapper.variable_labels, v, v),
            mapper.formats.get(v, ""), mapper.date_vars.get(v, ""),
            mapper.storage_types.get(v, ""), None)
        rows.append(row)
        if fmt:
            formats[fmt[0]] = fmt[1]
    r._dash_shape_hover = rows
    r._dash_shape_hover_formats = formats


def _map_candlestick(self, fig, source, yvar, xvar, options, view=None,
                     color_idx=0):
    """dash candlestick: one candle a row -- a line from ``low`` to
    ``high`` and a body from ``open`` to ``close`` -- at the row's time.
    A period that closes at or above its opening is ``upcolor()``, one
    that closes below it ``downcolor()``: blue and orange with none
    typed, which every viewer tells apart.  ``ohlc`` draws a tick to the
    left at the opening and one to the right at the close in place of the
    body; ``barwidth`` is the body's width as a share of the least step
    between two periods; ``nogaps`` stands the periods side by side at
    1, 2, ... in the order of time.

    A candle is its row: selected, filtered and linked as a scatter's
    point.  Its places are columns of this layer's own on the rows'
    source.  Returns the bodies (the ticks under ``ohlc``)."""
    P = _DASH_RP + "_"
    names = [str(options.get(k) or "") for k in ("open", "high", "low",
                                                 "close")]
    tvar = str(options.get("time") or xvar or "")
    lost = [c for c in names + [tvar] if c not in source.data]
    if lost:
        raise ValueError("dash: the layer's rows hold no variable "
                         + ", ".join(lost))
    o, h, lo, c = (_dash_float_values(source.data[v]) for v in names)
    t = _dash_float_values(source.data[tvar])
    ok = np.isfinite(o) & np.isfinite(h) & np.isfinite(lo) \
        & np.isfinite(c) & np.isfinite(t)
    steps = np.unique(t[ok])
    nogaps = str(options.get("nogaps") or "") == "1"
    if nogaps:
        at = np.full(len(t), np.nan)
        at[ok] = np.searchsorted(steps, t[ok]) + 1.0
        step = 1.0
    else:
        at = np.where(ok, t, np.nan)
        gaps = np.diff(steps)
        # One period alone: a day of a date, else one unit.
        step = float(gaps.min()) if len(gaps) else (
            86400000.0 if self.date_vars.get(tvar) else 1.0)
    try:
        share = float(options.get("barwidth"))
    except (TypeError, ValueError):
        share = 0.6
    half = step * share / 2.0

    def colour(name, dflt):
        word = str(options.get(name) or "").strip().strip('"')
        hexv = OptionTranslator.parse_color_alpha(word, option=name)[0] \
            if word else None
        return hexv or dflt
    up = colour("upcolor", _DASH_EXTRA_SAFE[0])
    down = colour("downcolor", _DASH_EXTRA_SAFE[1])
    cols = {"x": _dash_extra_column(source, "cx", at),
            "l": _dash_extra_column(source, "cl", at - half),
            "r": _dash_extra_column(source, "cr", at + half)}
    paint = P + "cc"
    k = 1
    while paint in source.data:
        k += 1
        paint = "%scc_%d" % (P, k)
    source.data[paint] = [down if (b < a) else up for a, b in zip(o, c)]
    kw = {"source": source}
    if view is not None:
        kw["view"] = view
    width = self.scheme.plot_line_width(color_idx, "mark") or 1.0
    wick = fig.segment(x0=cols["x"], x1=cols["x"], y0=names[2], y1=names[1],
                       line_color=paint, line_width=width, **kw)
    wick._dash_no_hover = True
    if str(options.get("ohlc") or "") == "1":
        r = fig.segment(x0=cols["l"], x1=cols["x"], y0=names[0],
                        y1=names[0], line_color=paint, line_width=width,
                        **kw)
        shut = fig.segment(x0=cols["x"], x1=cols["r"], y0=names[3],
                           y1=names[3], line_color=paint, line_width=width,
                           **kw)
        shut._dash_no_hover = True
        wick._dash_no_hover = False
        _dash_extra_row_hover(self, wick, [tvar] + names)
    else:
        r = fig.quad(left=cols["l"], right=cols["r"], top=names[0],
                     bottom=names[3], fill_color=paint, line_color=paint,
                     line_width=width, **kw)
    _dash_extra_row_hover(self, r, [tvar] + names)
    r._dash_rows_hull = {"source": source, "view": view,
                         "x": [cols["l"], cols["r"]],
                         "y": [names[2], names[1]], "peers": [r, wick],
                         "static": False}
    return r


def _map_parallel(self, fig, source, yvar, xvar, options, view=None,
                  color_idx=0):
    """dash parallel: one line a row across the variables, each on an
    upright axis of its own at 1, 2, ....  ``standardize``: ``range``
    (each variable from its least value, 0, to its greatest, 1; the
    axes write the values), ``z`` (standard deviations from its mean) or
    ``none`` (the values as they are); ``reverse`` turns the named
    variables upside down; ``over()`` colours the lines by group;
    ``alpha`` is their opacity.

    The scales are those of the rows the graph was built with (the
    options ``pmin pmax pmean psd``, a number a variable: by()'s panels
    share them), kept when a filter moves.  A line is its row: a click
    on it, or a box or a lasso over one of its corners (marks that are
    not painted, one a
    variable, on the rows' own source), selects the row here and in
    every linked graph.  Returns the lines' first part (a line is drawn
    as a segment a pair of neighbouring axes)."""
    from bokeh.models import ColumnDataSource, Scatter
    P = _DASH_RP + "_"
    vars_ = str(options.get("vlist") or "").split()
    over = str(options.get("over") or "")
    lost = [c for c in vars_ + ([over] if over else [])
            if c not in source.data]
    if lost or len(vars_) < 2:
        raise ValueError("dash: the layer's rows hold no variable "
                         + ", ".join(lost or ["(two are needed)"]))
    how = str(options.get("standardize") or "range")
    turned = set(str(options.get("reverse") or "").split())
    raw = np.array([_dash_float_values(source.data[v]) for v in vars_])
    ok = np.isfinite(raw).all(axis=0)
    n, k = raw.shape[1], len(vars_)
    _dash_extra_cap(self, int(ok.sum()), "lines")
    std = np.full(raw.shape, np.nan)
    ends = []

    def scale(name, j, own):
        """Variable *j*'s *name* as Stata reckoned it over all the
        graph's rows (by()'s panels share a scale), else *own*."""
        words = str(options.get(name) or "").split()
        try:
            return float(words[j]) if len(words) == k else own
        except ValueError:
            return own
    for j, v in enumerate(vars_):
        col = raw[j, ok]
        lo = scale("pmin", j, float(col.min()) if len(col) else 0.0)
        hi = scale("pmax", j, float(col.max()) if len(col) else 0.0)
        if how == "range":
            z = (raw[j] - lo) / (hi - lo) if hi > lo \
                else np.full(n, 0.5)
            if v in turned:
                z = 1.0 - z
        elif how == "z":
            sd = scale("psd", j, float(col.std(ddof=1))
                       if len(col) > 1 else 0.0)
            mean = scale("pmean", j, float(col.mean()) if len(col) else 0.0)
            z = (raw[j] - mean) / sd if sd > 0 else np.zeros(n)
            if v in turned:
                z = -z
        else:
            z = raw[j].copy()
        std[j] = np.where(ok, z, np.nan)
        ends.append((lo, hi))
    names = [_dash_extra_column(source, "pv%d" % j, std[j])
             for j in range(k)]
    paint, group = P + "pcl", P + "pgl"
    places = np.arange(1.0, k + 1.0)
    # A colour a group of over(), the rows of no level the last.
    levels = _dash_extra_list(options, "olevels")
    labels = _dash_extra_list(options, "olabels")
    miss = str(options.get("omiss") or "") == "1"
    look = _dash_extra_look(options, max(1, len(levels) + int(miss)))
    if over:
        text = options.get("otype") == "str"
        at = {}
        for i, lev in enumerate(levels):
            at[lev if text else float(lev)] = i

        def place(v):
            if text:
                return at.get("" if v is None else str(v), len(levels))
            try:
                return at.get(float(v), len(levels))
            except (TypeError, ValueError):
                return len(levels)
        where = [place(v) for v in source.data[over]]
        source.data[paint] = [look["fill"][w % len(look["fill"])]
                              for w in where]
        source.data[group] = [labels[w] if w < len(labels) else "."
                              for w in where]
    else:
        source.data[paint] = [look["fill"][0]] * n
    try:
        alpha = min(1.0, max(0.0, float(options.get("alpha"))))
    except (TypeError, ValueError):
        alpha = 0.5
    kw = {"source": source}
    if view is not None:
        kw["view"] = view
    # A line is a segment a pair of neighbouring axes, each from the
    # row's own columns: a filter rebuilds a source's plain columns, not
    # a column of lists.
    from bokeh.models import TapTool
    parts = [fig.segment(x0=float(j + 1), x1=float(j + 2), y0=names[j],
                         y1=names[j + 1], line_color=paint,
                         line_alpha=alpha, line_width=look["width"], **kw)
             for j in range(k - 1)]
    r = parts[0]
    for part in parts:
        _dash_extra_row_hover(self, part, vars_)
        if over:
            part._dash_shape_hover.insert(0, (
                _dash_var_label(self.variable_labels, over, over),
                "@{%s}" % group))
    fig.add_tools(TapTool(renderers=parts))
    for j in range(k):
        mark = fig.scatter(x=float(j + 1), y=names[j], size=9,
                           fill_alpha=0.0, line_alpha=0.0, **kw)
        unseen = Scatter(x=float(j + 1), y=names[j], size=9,
                         fill_alpha=0.0, line_alpha=0.0)
        mark.selection_glyph = unseen
        mark.nonselection_glyph = unseen
        mark._dash_no_hover = True
        mark._dash_key_glyph = True
    # The upright axes, and under range the values at their marks.
    flat = std[np.isfinite(std)]
    lo, hi = (0.0, 1.0) if how == "range" else (
        (float(flat.min()), float(flat.max())) if len(flat) else (0.0, 1.0))
    axes = ColumnDataSource({
        P + "ax": list(places), P + "a0": [lo] * k, P + "a1": [hi] * k,
        P + "x0": [0.6] * k, P + "x1": [k + 0.4] * k})
    rule = fig.segment(x0=P + "ax", x1=P + "ax", y0=P + "a0", y1=P + "a1",
                       source=axes, line_color="#555555", line_width=1)
    rule._dash_no_hover = True
    rule._dash_key_glyph = True
    _dash_extra_hull(rule, [P + "x0", P + "x1"], [P + "a0", P + "a1"])
    if how == "range":
        size, colour = _dash_gbar_textstyle(self.scheme, "small_label")
        size = size or self.scheme.bar_label_size
        tx, ty, tt, ta = [], [], [], []
        for j, v in enumerate(vars_):
            a, b = ends[j]
            for f in (0.0, 0.5, 1.0):
                val = a + (b - a) * f
                tx.append(j + 1.0)
                ty.append(1.0 - f if v in turned else f)
                tt.append(_dash_fmt(val, self.formats.get(v) or "%9.0g",
                                    self.storage_types.get(v) or None,
                                    strip=True))
                ta.append("right" if j == k - 1 else "left")
        marks = ColumnDataSource({P + "tx": tx, P + "ty": ty, P + "tt": tt,
                                  P + "ta": ta})
        for side, off in (("left", 4), ("right", -4)):
            from bokeh.models import CDSView, GroupFilter
            words = fig.text(
                x=P + "tx", y=P + "ty", text=P + "tt", source=marks,
                view=CDSView(filter=GroupFilter(column_name=P + "ta",
                                                group=side)),
                text_align=side, text_baseline="middle", x_offset=off,
                text_font_size=size, text_color=colour or "#000000",
                background_fill_color="#ffffff", background_fill_alpha=0.7)
            words._dash_no_hover = True
            words._dash_key_glyph = True
        for ax in fig.yaxis:
            ax.visible = False
        for g in fig.ygrid:
            g.visible = False
    _dash_extra_keys(fig, r, (labels + (["."] if miss else []))
                     if over else [], look["fill"], look["fill"], 1.0)
    return r


def _dash_layout_circular(n):
    """*n* nodes on a circle of radius 1, the first at 3 o'clock, going
    anticlockwise: an ``(n, 2)`` array."""
    a = 2.0 * np.pi * np.arange(n) / max(n, 1)
    return np.column_stack([np.cos(a), np.sin(a)])


def _dash_layout_grid(n):
    """*n* nodes in rows of ``ceil(sqrt(n))``, the first top left."""
    c = int(np.ceil(np.sqrt(max(n, 1))))
    i = np.arange(n)
    return np.column_stack([i % c, -(i // c)]).astype(float)


def _dash_layout_random(n, seed=1):
    """*n* nodes placed evenly at random in a square, the same places for
    the same *seed*."""
    return np.random.default_rng(int(seed)).uniform(-1.0, 1.0, (n, 2))


def _dash_layout_force(n, edges, weights=None, iterations=50, seed=1):
    """A force-directed layout (Fruchterman and Reingold's): every pair of
    nodes pushes apart, a link pulls its ends together (*weights*: the
    stronger the heavier, each over the weights' mean), and a pull to the
    centre keeps the parts of a network that are not joined, and the nodes
    with no link, in view.  *edges* is an ``(m, 2)`` array of node
    numbers; a link from a node to itself pulls nothing.  The places
    start at random by *seed* and move *iterations* times, each step
    shorter than the last.  The pairs are taken in blocks, so the memory
    held does not grow with the square of *n*."""
    rng = np.random.default_rng(int(seed))
    pos = rng.uniform(-1.0, 1.0, (n, 2))
    if n < 2:
        return pos
    edges = np.asarray(edges, dtype=int).reshape(-1, 2)
    keep = edges[:, 0] != edges[:, 1]
    a, b = edges[keep, 0], edges[keep, 1]
    w = np.ones(len(a))
    if weights is not None:
        ww = np.asarray(weights, dtype=float)[keep]
        ok = np.isfinite(ww) & (ww > 0)
        if ok.any():
            w = np.where(ok, ww / ww[ok].mean(), 1.0)
    k = np.sqrt(4.0 / n)
    t = 0.2
    dt = t / (int(iterations) + 1)
    block = max(1, 2_000_000 // n)
    for _ in range(int(iterations)):
        disp = np.zeros((n, 2))
        for s in range(0, n, block):
            d = pos[s:s + block, None, :] - pos[None, :, :]
            d2 = np.maximum((d ** 2).sum(-1), 1e-18)
            disp[s:s + block] = (d * (k * k / d2)[:, :, None]).sum(1)
        de = pos[a] - pos[b]
        le = np.maximum(np.sqrt((de ** 2).sum(-1)), 1e-9)
        f = de * (le / k * w)[:, None]
        np.add.at(disp, a, -f)
        np.add.at(disp, b, f)
        disp -= pos * 2.5
        ln = np.maximum(np.sqrt((disp ** 2).sum(-1)), 1e-9)
        pos = pos + disp / ln[:, None] * np.minimum(ln, t)[:, None]
        t -= dt
    return pos


#: The colours of a network's links by a level, when none is typed: told
#: apart with any colour sight and from the nodes' first colours.
_DASH_NET_LINK_COLOURS = ("#CC79A7", "#555555", "#56B4E9", "#E69F00",
                          "#0072B2", "#999999")

#: The layouts networkx computes (an optional package, D142): dash's word
#: and networkx's function.
_DASH_NX_LAYOUTS = {"spectral": "spectral_layout", "shell": "shell_layout",
                    "spiral": "spiral_layout", "planar": "planar_layout",
                    "kamadakawai": "kamada_kawai_layout"}


def _dash_layout_nx(name, n, edges, weights=None):
    """The layout *name* of :data:`_DASH_NX_LAYOUTS`, computed by
    networkx on the network's *n* nodes and *edges*.

    Raises:
        DashSpecError: when networkx is not installed (the words name
            the command that installs it), when the layout needs scipy
            and it is not, and when ``planar`` is asked of a network that
            cannot be drawn without crossing links.
    """
    try:
        import networkx as nx
    except ImportError:
        raise DashSpecError(
            "dash: layout(%s) needs the Python package networkx; type "
            "dash_setup, optional(networkx) to install it" % name) from None
    g = nx.Graph()
    g.add_nodes_from(range(n))
    ws = [1.0] * len(edges) if weights is None else [
        float(v) if v is not None and np.isfinite(v) and v > 0 else 1.0
        for v in weights]
    g.add_weighted_edges_from(
        (int(a), int(b), w) for (a, b), w in zip(edges, ws) if a != b)
    try:
        got = getattr(nx, _DASH_NX_LAYOUTS[name])(g)
    except ImportError:
        raise DashSpecError(
            "dash: layout(%s) needs the Python package scipy as well as "
            "networkx; dash does not install scipy" % name) from None
    except nx.NetworkXException:
        raise DashSpecError(
            "dash: layout(%s) cannot place this network: it cannot be "
            "drawn without two links crossing" % name) from None
    return np.array([got[i] for i in range(n)], dtype=float).reshape(n, 2)


def _dash_net_scale(values, lo, hi, missing, root=False):
    """*values* (numbers, ``None`` for missing) as sizes from *lo* to *hi*
    by their place in their own range (by its square root with *root*:
    a marker's area then follows the value); *missing* for a missing
    value; every value the same, the middle size."""
    v = np.array([np.nan if x is None else x for x in values], dtype=float)
    ok = np.isfinite(v)
    out = np.full(len(v), float(missing))
    if ok.any():
        a, b = v[ok].min(), v[ok].max()
        f = (v[ok] - a) / (b - a) if b > a else np.full(ok.sum(), 0.5)
        out[ok] = lo + (hi - lo) * (np.sqrt(f) if root else f)
    return out


def _dash_net_colours(values, kind, base, levels=None, palette=None):
    """The colours of nodes or links by an attribute's *values*: of kind
    ``"cat"`` a colour a level from *palette* (:data:`_DASH_EXTRA_SAFE`
    with none; the levels in *levels*' order, then any other sorted, a
    missing text the last); of kind ``"num"`` a place on the ramp of
    :data:`_DASH_EXTRA_RAMP`, a missing value *base*'s grey.  Returns
    ``(the colours, the levels' labels, the levels' colours)``; no levels
    for a number."""
    palette = palette or _DASH_EXTRA_SAFE
    if kind == "cat":
        texts = ["" if v is None else str(v) for v in values]
        seen = {t for t in texts if t != ""}
        levels = [str(t) for t in levels or [] if str(t) in seen]
        levels += sorted(seen - set(levels))
        if "" in texts:
            levels.append("")
        fills = [palette[i % len(palette)] for i in range(len(levels))]
        at = dict(zip(levels, fills))
        return ([at[t] for t in texts],
                ["." if t == "" else t for t in levels], fills)
    f = _dash_net_scale(values, 0.0, 1.0, np.nan)
    lo = [float(c) for c in _DASH_EXTRA_RAMP[0].split()]
    hi = [float(c) for c in _DASH_EXTRA_RAMP[1].split()]
    out = []
    for x in f:
        if not np.isfinite(x):
            out.append("#bdbdbd")
            continue
        out.append("#%02x%02x%02x" % tuple(
            int(round(lo[i] + (hi[i] - lo[i]) * x)) for i in range(3)))
    return out, [], []


def _dash_net_column(table, name, n, rows=None):
    """Attribute *name* of a node or link table as a list of *n*: the
    table's values, ``None`` after its *rows* (a node that is no row of
    the node table) and for a table with no such attribute."""
    got = list(table.get(name) or [])
    if rows is not None:
        got = got[:rows]
    return got + [None] * (n - len(got))


def _dash_net_paths(pos, fi, ti, curved, directed, back):
    """The links' lines and arrowheads on the places *pos*: ``(xs, ys,
    the label places, the arrowheads' xs and ys)``.  A link is straight,
    or with *curved* (-1 to 1) an arc whose middle stands that share of
    its length off the straight line; a link from a node to itself is a
    small loop beside it.  With *directed* each link ends in a triangle
    pointing at its second end, drawn *back* short of the node's centre
    (its marker's radius)."""
    s = np.linspace(0.0, 1.0, 12)
    turn = np.linspace(0.0, 2.0 * np.pi, 24)
    xs, ys, mid, ax, ay = [], [], [], [], []
    for a, b in zip(fi, ti):
        p, q = pos[a], pos[b]
        if a == b:
            rr = 0.045
            c = p + np.array([rr, rr]) * 0.9
            path = np.column_stack([c[0] + rr * 1.27 * np.cos(turn - 0.75 * np.pi),
                                    c[1] + rr * 1.27 * np.sin(turn - 0.75 * np.pi)])
        elif curved:
            d = q - p
            ctl = (p + q) / 2.0 + float(curved) * np.array([-d[1], d[0]])
            path = (np.outer((1 - s) ** 2, p) + np.outer(2 * s * (1 - s), ctl)
                    + np.outer(s ** 2, q))
        else:
            path = np.vstack([p, q])
        xs.append([float(v) for v in path[:, 0]])
        ys.append([float(v) for v in path[:, 1]])
        m = path[len(path) // 2] if len(path) > 2 else (p + q) / 2.0
        mid.append((float(m[0]), float(m[1])))
        if directed:
            # Back along the path from its end to the arrowhead's tip.
            left = float(back)
            tip, u = path[-1], None
            for j in range(len(path) - 1, 0, -1):
                seg = path[j] - path[j - 1]
                ln = float(np.hypot(seg[0], seg[1]))
                if ln <= 0:
                    continue
                u = seg / ln
                if left <= ln or j == 1:
                    tip = path[j] - u * min(left, ln * 0.9)
                    break
                left -= ln
            if u is None:
                u = np.array([1.0, 0.0])
            nrm = np.array([-u[1], u[0]])
            base = tip - u * 0.042
            ax.append([float(tip[0]), float(base[0] + nrm[0] * 0.014),
                       float(base[0] - nrm[0] * 0.014)])
            ay.append([float(tip[1]), float(base[1] + nrm[1] * 0.014),
                       float(base[1] - nrm[1] * 0.014)])
    return xs, ys, mid, ax, ay


def _dash_net_part(rids, spec):
    """The rows of one of a network's tables that the data rows *rids*
    (page row ids) leave drawn: the page's ``dash_x_network`` for *spec*
    (``table``, ``keys``, ``need``; the keys are row ids), as the saved
    page finds them again when a filter moves."""
    at = {v: i for i, v in enumerate(rids)}
    keys = [None if k is None else [at.get(v, -1) for v in k]
            for k in spec["keys"]]
    return _dash_cmd_data("network", {spec["row_id"]: list(rids)},
                          dict(spec, keys=keys))


def _map_network(self, fig, source, yvar, xvar, options, view=None,
                 color_idx=0):
    """dash network: nodes and the links between them, from the tables
    ``_dash_extra.ado`` filed beside the graph (``options["xtab"]["net"]``:
    the nodes' ids and attributes, the links' two ends as node numbers and
    their attributes).

    The nodes are placed by ``layout`` (``force``, ``circular``, ``grid``,
    ``random``, one of networkx's, or ``xy``: the node table's own
    places) and the places are fitted to a square.  A node is a marker,
    sized by ``nsize()`` and coloured by ``ncolor()``; a link a line,
    its width by ``ewidth()`` and its colour by ``ecolor()``, an arc
    under ``curved``, with an arrowhead under ``directed``.  A click or
    a box on nodes selects them and their links; a click on a link
    selects it and its two ends.

    A network read from the rows in memory stands on them: a link on its
    row (a node of ``adjacency`` on its own), told by the observation
    number the page holds (``options["wexp"]``).  A panel of ``by()``
    and a filter of the dashboard draw the links whose rows they keep
    and the nodes those links join (a node with no link at all stays);
    under ``adjacency`` the nodes kept and the links between two of
    them.  The places are the whole network's and do not move.  Rows
    selected in a linked graph select their links, and back.  Returns
    the nodes' renderer."""
    from bokeh.models import ColumnDataSource, CustomJS, TapTool
    P = _DASH_RP + "_"
    net = (options.get("xtab") or {}).get("net") or {}
    nodes, links = net.get("nodes") or {}, net.get("links") or {}
    ids = [str(v) for v in nodes.get("id") or []]
    n = len(ids)
    fi = [int(v) for v in links.get("from") or []]
    ti = [int(v) for v in links.get("to") or []]
    m = len(fi)
    if not n or not m or len(ti) != m or max(fi + ti) >= n or min(fi + ti) < 0:
        raise ValueError("dash: the network's node and link tables were "
                         "not found with the graph")
    rows = int(nodes.get("rows", n))
    label = [str(v) for v in (nodes.get("label") or ids[:rows])][:rows] \
        + [str(v) for v in nodes.get("extra_label") or []]
    if len(label) != n:
        label = list(ids)
    edges = np.column_stack([fi, ti]).astype(int)
    weights = links.get("weight")
    layout = str(options.get("layout") or "force")
    seed = int(float(options.get("seed") or 1))
    iters = int(float(options.get("iterations") or 50))
    limits = _dash_limits(getattr(self, "build_options", None), kind="warn")
    if layout == "force":
        if n > limits["network_nodes"]:
            _dash_warn_once(
                ("softcap", "network_nodes"),
                f"dash: the force layout of {n:,} nodes may take a while "
                f"(over {limits['network_nodes']:,}); layout(circular) is "
                "placed at once", stacklevel=3)
        pos = _dash_layout_force(n, edges, weights, iters, seed)
    elif layout == "circular":
        pos = _dash_layout_circular(n)
    elif layout == "grid":
        pos = _dash_layout_grid(n)
    elif layout == "random":
        pos = _dash_layout_random(n, seed)
    elif layout == "xy":
        px = _dash_net_column(nodes, "x", n, rows)
        py = _dash_net_column(nodes, "y", n, rows)
        pos = np.array([[np.nan if a is None else a,
                         np.nan if b is None else b]
                        for a, b in zip(px, py)], dtype=float)
        lost = ~np.isfinite(pos).all(1)
        if lost.all():
            raise DashSpecError("dash: layout(xy()): no node has a place")
        if lost.any():
            pos[lost] = pos[~lost].mean(0)
            _dash_warn_once(
                ("network", "noplace"),
                "dash: %d node%s with no place in layout(xy()) drawn at "
                "the middle" % (lost.sum(), "" if lost.sum() == 1 else "s"),
                stacklevel=3)
    elif layout in _DASH_NX_LAYOUTS:
        pos = _dash_layout_nx(layout, n, edges, weights)
    else:
        raise DashSpecError("dash: layout(%s) is not a layout" % layout)
    _dash_soft_cap("network_edges", m, getattr(self, "build_options", None),
                   noun="links")
    # The places fitted to the square -1 to 1, the network's shape kept.
    pos = np.asarray(pos, dtype=float)
    lo, hi = pos.min(0), pos.max(0)
    span = float(max(hi - lo)) or 1.0
    pos = (pos - (lo + hi) / 2.0) / (span / 2.0)
    directed = str(options.get("directed") or "0") == "1"
    try:
        curved = float(options.get("curved") or 0.0)
    except (TypeError, ValueError):
        curved = 0.0
    # The nodes.
    has_size = "size" in nodes
    npx = _dash_net_scale(_dash_net_column(nodes, "size", n, rows),
                          7.0, 26.0, 7.0, root=True) \
        if has_size else np.full(n, 11.0)
    nfill, nlev, nlevfill = [_DASH_EXTRA_SAFE[0]] * n, [], []
    nkind = str(nodes.get("color_kind") or "num") if "color" in nodes else ""
    if nkind:
        nfill, nlev, nlevfill = _dash_net_colours(
            _dash_net_column(nodes, "color", n, rows), nkind, "#bdbdbd",
            nodes.get("color_levels"))
    deg = np.bincount(np.concatenate([fi, ti]), minlength=n)
    # (The axes hold a margin round the places, for the markers and
    # their texts: the columns hx and hy.)
    ndata = {"x": [float(v) for v in pos[:, 0]],
             "y": [float(v) for v in pos[:, 1]],
             P + "hx": [float(v) * 1.14 for v in pos[:, 0]],
             P + "hy": [float(v) * 1.14 for v in pos[:, 1]],
             P + "id": ids, P + "label": label, P + "ni": list(range(n)),
             P + "px": [float(v) for v in npx], P + "fill": nfill,
             P + "links": [int(v) for v in deg]}
    if nkind == "num":
        ndata[P + "cval"] = [
            None if v is None else float(v)
            for v in _dash_net_column(nodes, "color", n, rows)]
    nhover = [("node", "@{%slabel}" % P), ("links", "@{%slinks}" % P)]
    ntable = [(P + "label", "node"), (P + "links", "links")]
    for name in ("size", "color"):
        if name in nodes:
            col = P + "n" + name
            ndata[col] = ["" if v is None else str(v) for v in
                          _dash_net_column(nodes, name, n, rows)]
            title = str(nodes.get(name + "_title") or name)
            if title not in [t for t, _c in nhover]:
                nhover.append((title, "@{%s}" % col))
                ntable.append((col, title))
    # The links.
    back = 1.1 * float(np.mean(npx)) / 2.0 * (2.2 / 345.0)
    xs, ys, mid, ax, ay = _dash_net_paths(pos, fi, ti, curved, directed,
                                          back)
    lpx = _dash_net_scale(_dash_net_column(links, "width", m), 0.75, 5.0,
                          0.75) if "width" in links else np.full(m, 1.0)
    lcol, llev, llevfill = ["#7f7f7f"] * m, [], []
    if "color" in links:
        lcol, llev, llevfill = _dash_net_colours(
            _dash_net_column(links, "color", m),
            str(links.get("color_kind") or "num"), "#bdbdbd",
            links.get("color_levels"), _DASH_NET_LINK_COLOURS)
    ldata = {"xs": xs, "ys": ys, P + "from": [label[a] for a in fi],
             P + "to": [label[b] for b in ti], P + "fi": fi, P + "ti": ti,
             P + "mx": [a for a, _b in mid], P + "my": [b for _a, b in mid],
             P + "px": [float(v) for v in lpx], P + "ink": lcol}
    lhover = [("from", "@{%sfrom}" % P), ("to", "@{%sto}" % P)]
    for name in ("width", "color", "label", "weight"):
        if name in links:
            col = P + "e" + name
            ldata[col] = ["" if v is None else str(v) for v in
                          _dash_net_column(links, name, m)]
            title = str(links.get(name + "_title") or name)
            if title not in [t for t, _c in lhover]:
                lhover.append((title, "@{%s}" % col))
    adata = {"xs": ax, "ys": ay, P + "ink": lcol} if directed else None
    # The data rows the tables stand on, when the network was read from
    # the rows in memory and the page holds their observation numbers.
    parts = {}
    rid = source.data.get(_ROW_ID_COLUMN)
    obs = source.data.get(str(options.get("wexp") or ""))
    if rid is not None and obs is not None and (
            "obs" in links or "obs" in nodes):
        at = {int(round(float(o))): r for o, r in zip(obs, rid) if o == o}
        kept = GlyphMapper._agg_member_ids(source, view) \
            if view is not None else None
        kept = list(rid) if kept is None else list(kept)
        base = {"prefix": _DASH_RP, "row_id": _ROW_ID_COLUMN}
        if "obs" in links:
            lkeys = [[at.get(int(o), -1)] for o in links["obs"]]
            mine = [[] for _ in range(n)]
            for k, (a, b) in zip(lkeys, zip(fi, ti)):
                mine[a] += k
                if b != a:
                    mine[b] += k
            nkeys, need = [k or None for k in mine], "any"
        else:
            nkeys = [[at.get(int(o), -1)] for o in nodes["obs"]]
            lkeys, need = [nkeys[a] + nkeys[b] for a, b in zip(fi, ti)], "all"
        parts = {"links": dict(base, table=ldata, keys=lkeys, need=need),
                 "nodes": dict(base, table=ndata, keys=nkeys, need="any")}
        if directed:
            parts["arrows"] = dict(base, table=adata, keys=lkeys, need=need)
            adata = _dash_net_part(kept, parts["arrows"])
        ldata = _dash_net_part(kept, parts["links"])
        ndata = _dash_net_part(kept, parts["nodes"])
        if not ldata["xs"]:
            # A panel none of whose rows is a link: nothing to draw.
            ndata = {c: [] for c in ndata}
    ns, es = ColumnDataSource(ndata), ColumnDataSource(ldata)
    lr = fig.multi_line(xs="xs", ys="ys", source=es, line_color=P + "ink",
                        line_width=P + "px", line_alpha=0.7,
                        selection_line_alpha=1.0,
                        nonselection_line_alpha=0.12,
                        hover_line_color="#000000", hover_line_alpha=1.0)
    lr._dash_shape_hover = lhover
    if directed:
        ar = fig.patches(xs="xs", ys="ys", fill_color=P + "ink",
                         line_color=None, fill_alpha=0.9,
                         source=ColumnDataSource(adata))
        ar._dash_no_hover = True
    if "label" in links:
        lt = fig.text(x=P + "mx", y=P + "my", text=P + "elabel", source=es,
                      text_align="center", text_baseline="middle",
                      text_font_size="8pt", text_color="#444444")
        lt._dash_no_hover = True
    r = fig.scatter(x="x", y="y", size=P + "px", source=ns,
                    fill_color=P + "fill", line_color="#333333",
                    fill_alpha=1.0, selection_line_color="#000000",
                    selection_line_width=2.5,
                    nonselection_fill_alpha=_NONSELECTION_ALPHA,
                    nonselection_line_alpha=_NONSELECTION_ALPHA,
                    hover_line_color="#000000", hover_line_width=2.5)
    r._dash_shape_hover = nhover
    r._dash_shape_table = {"columns": [c for c, _t in ntable],
                           "titles": [t for _c, t in ntable],
                           "rows": list(range(len(ndata["x"])))}
    # What the saved page's filters read: each table's recount, and the
    # row source a selection of links (of adjacency's nodes) reaches.
    for name, part in (("links", lr), ("nodes", r),
                       ("arrows", ar if directed else None)):
        if name in parts and part is not None:
            part._dash_agg_source = part.data_source
            part._dash_agg_config = {"type": "cmd", "key": "network",
                                     "spec": parts[name],
                                     "cols": [_ROW_ID_COLUMN]}
            part._dash_agg_rows = GlyphMapper._agg_member_ids(source, view)
    if parts:
        held = lr if "obs" in links else r
        held._dash_bin_raw = source
        source.selected.js_on_change(
            "indices", _dash_shape_select_callback(held.data_source, source))
    r._dash_net_links = lr
    if "label" in nodes or n <= 60:
        size, _colour = _dash_gbar_textstyle(self.scheme, "small_label")
        nt = fig.text(x="x", y="y", text=P + "label", source=ns,
                      x_offset=7, y_offset=-7,
                      text_font_size=size or self.scheme.bar_label_size)
        nt._dash_no_hover = True
    # A click on nodes selects their links too; one on a link its ends.
    fig.add_tools(TapTool(renderers=[r, lr]))
    # (A node is told by its number in the whole network, the column
    # ni: a filter leaves fewer rows than nodes.  Each side notes, in
    # the other's tags, the selection it wrote there, and a side whose
    # selection is the one written for it writes nothing back: a click
    # on a node selects its links and not, through them, its
    # neighbours.)
    args = {"ns": ns, "es": es, "FI": P + "fi", "TI": P + "ti",
            "NI": P + "ni"}
    ns.selected.js_on_change("indices", CustomJS(args=args, code=_dash_js_guarded(
        "const sel = ns.selected.indices || [];\n"
        "if (ns.tags.length && ns.tags[0] === sel.join(',')) return;\n"
        "ns.tags = [];\n"
        "const ni = ns.data[NI], on = new Set();\n"
        "for (const i of sel) on.add(ni[i]);\n"
        "const f = es.data[FI], t = es.data[TI], out = [];\n"
        "if (on.size) for (let i = 0; i < f.length; i++) "
        "if (on.has(f[i]) || on.has(t[i])) out.push(i);\n"
        "es.tags = [out.join(',')];\n"
        "es.selected.indices = out;\n")))
    es.selected.js_on_change("indices", CustomJS(args=args, code=_dash_js_guarded(
        "const sel = es.selected.indices || [];\n"
        "if (es.tags.length && es.tags[0] === sel.join(',')) return;\n"
        "es.tags = [];\n"
        "const f = es.data[FI], t = es.data[TI], on = new Set();\n"
        "for (const i of sel) { on.add(f[i]); on.add(t[i]); }\n"
        "const ni = ns.data[NI], out = [];\n"
        "if (on.size) for (let i = 0; i < ni.length; i++) "
        "if (on.has(ni[i])) out.push(i);\n"
        "ns.tags = [out.join(',')];\n"
        "ns.selected.indices = out;\n")))
    # The keys: a colour a level of the nodes' and of the links', each
    # under its variable's title when both are keyed; a number's colours
    # are the colour key's (the nodes' alone: a graph has one).
    if nkind == "num":
        # (One scale for every panel of by(): the whole network's.)
        _dash_extra_value_colours(
            self, fig, r, options, P + "cval",
            str(nodes.get("color_title") or "color"),
            np.asarray([v for v in _dash_net_column(nodes, "color", n, rows)
                        if v is not None], dtype=float))
    both = len(nlev) > 1 and len(llev) > 1
    ntitle = str(nodes.get("color_title") or "") + ": " if both else ""
    ltitle = str(links.get("color_title") or "") + ": " if both else ""
    keys = [ntitle + t for t in (nlev if len(nlev) > 1 else [])] \
        + [ltitle + t for t in (llev if len(llev) > 1 else [])]
    fills = (nlevfill if len(nlev) > 1 else []) \
        + (llevfill if len(llev) > 1 else [])
    if len(keys) > 1:
        _dash_extra_keys(fig, r, keys, fills, fills, 1.0)
    _dash_extra_hull(r, [P + "hx"], [P + "hy"])
    _dash_extra_fit_frame(fig, [-1.14, 1.14, -1.14, 1.14])
    _dash_extra_no_axes(fig)
    return r


#: Half the width of the world on the web's map projection, in metres.
_DASH_MAP_HALF = 20037508.342789244
#: The latitude past which that projection is not drawn.
_DASH_MAP_MAXLAT = 85.0511
#: The fill of an area with no class, and the hatching that tells it
#: from a class's colour without colour.
_DASH_MAP_NODATA = "#e3e3e3"


def _dash_map_mercator(lon, lat):
    """Longitudes and latitudes in degrees as the web map projection's
    metres (Web Mercator): ``(x, y)``, arrays.  A latitude past 85.0511
    degrees is drawn at it; a missing value stays missing."""
    lon = np.asarray(lon, dtype=float)
    lat = np.clip(np.asarray(lat, dtype=float), -_DASH_MAP_MAXLAT,
                  _DASH_MAP_MAXLAT)
    x = lon * (_DASH_MAP_HALF / 180.0)
    y = np.log(np.tan((90.0 + lat) * np.pi / 360.0)) * (_DASH_MAP_HALF / np.pi)
    return x, y


def _dash_map_signed_area(x, y):
    """The area a ring encloses, positive when it turns anticlockwise."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    return float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) / 2.0)


def _dash_map_inside(px, py, x, y):
    """Whether the point (*px*, *py*) lies inside the ring *x*, *y*."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    x2, y2 = np.roll(x, -1), np.roll(y, -1)
    cross = (y > py) != (y2 > py)
    with np.errstate(divide="ignore", invalid="ignore"):
        at = x + (py - y) * (x2 - x) / (y2 - y)
    return bool(np.count_nonzero(cross & (px < at)) % 2)


def _dash_map_polygons(rings):
    """An area's *rings* (``[(x, y), ...]``, arrays) as the polygons it
    is drawn as: ``[[outline, hole, ...], ...]``.  A ring that turns
    against the area's largest is a hole of the smallest outline that
    holds its first point; one no outline holds is an outline."""
    areas = [_dash_map_signed_area(x, y) for x, y in rings]
    if not rings:
        return []
    sign = np.sign(areas[int(np.argmax(np.abs(areas)))]) or 1.0
    outer = [i for i, a in enumerate(areas) if np.sign(a) == sign or a == 0]
    polys = {i: [rings[i]] for i in outer}
    for i, a in enumerate(areas):
        if i in polys:
            continue
        x, y = rings[i]
        home = [j for j in outer
                if _dash_map_inside(x[0], y[0], *rings[j])]
        if home:
            polys[min(home, key=lambda j: abs(areas[j]))].append(rings[i])
        else:
            polys[i] = [rings[i]]
    return [polys[i] for i in sorted(polys)]


def _dash_map_ramp(k):
    """*k* colours of one hue from light to dark (the ends of
    :data:`_DASH_EXTRA_RAMP`): told apart by their lightness alone."""
    a, b = (np.array([float(v) for v in c.split()])
            for c in _DASH_EXTRA_RAMP)
    out = []
    for i in range(k):
        f = i / (k - 1) if k > 1 else 1.0
        out.append("#%02x%02x%02x" % tuple(
            int(round(v)) for v in a + (b - a) * f))
    return out


def _dash_map_colour(text, default):
    """``#rrggbb`` of the Stata colour *text*; *default* for nothing typed
    and, with a note, for what is no colour."""
    text = str(text or "").strip()
    if not text:
        return default
    try:
        return OptionTranslator.translate_mcolor(text)
    except ValueError:
        _dash_warn_once(("map", "colour", text),
                        "dash: %s is not a colour: the default is drawn"
                        % text, stacklevel=3)
        return default


def _dash_map_class_colours(text, k):
    """The *k* classes' colours from ``fcolor()``'s *text*: nothing
    typed, the light-to-dark ramp; the name of one of ColorBrewer's
    palettes that Bokeh holds (``Blues``, ``YlOrRd``, ...) with *k*
    colours, that palette from light to dark; else Stata colours, one a
    class, the list gone round again when it is shorter."""
    words = str(text or "").split()
    if not words:
        return _dash_map_ramp(k)
    if len(words) == 1:
        from bokeh.palettes import brewer
        got = brewer.get(words[0], {}).get(max(k, 3))
        if got:
            got = list(got)
            # (Bokeh lists a sequential palette from dark to light.)
            lum = [sum(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in got]
            if lum[0] < lum[-1]:
                got.reverse()
            return got[:k]
    cols = [_dash_map_colour(w, _dash_map_ramp(2)[1]) for w in words]
    return [cols[i % len(cols)] for i in range(k)]


#: The services tiles() names (D141: the eight that drew from a page on
#: disk in the trial run of 15dec2026): the address of a tile, the credit
#: its terms ask for, and the deepest zoom it serves.  Held here, not
#: looked up in the installed provider table, so a page is the same on
#: every machine.
_DASH_MAP_ESRI = ("https://server.arcgisonline.com/ArcGIS/rest/services/"
                  "%s/MapServer/tile/{z}/{y}/{x}")
_DASH_MAP_USGS = ("https://basemap.nationalmap.gov/arcgis/rest/services/"
                  "%s/MapServer/tile/{z}/{y}/{x}")
_DASH_MAP_TILES = {
    "osm": ("https://tile.openstreetmap.org/{z}/{x}/{y}.png",
            "&copy; OpenStreetMap contributors", 19),
    "esri imagery": (_DASH_MAP_ESRI % "World_Imagery",
                     "Tiles &copy; Esri &mdash; Source: Esri, i-cubed, "
                     "USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, "
                     "IGP, UPR-EGP, and the GIS User Community", 19),
    "esri street": (_DASH_MAP_ESRI % "World_Street_Map",
                    "Tiles &copy; Esri &mdash; Source: Esri, DeLorme, "
                    "NAVTEQ, USGS, Intermap, iPC, NRCAN, Esri Japan, METI, "
                    "Esri China (Hong Kong), Esri (Thailand), TomTom, 2012",
                    19),
    "esri topo": (_DASH_MAP_ESRI % "World_Topo_Map",
                  "Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ, TomTom, "
                  "Intermap, iPC, USGS, FAO, NPS, NRCAN, GeoBase, Kadaster "
                  "NL, Ordnance Survey, Esri Japan, METI, Esri China (Hong "
                  "Kong), and the GIS User Community", 19),
    "esri gray": (_DASH_MAP_ESRI % "Canvas/World_Light_Gray_Base",
                  "Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ", 16),
    "opentopomap": ("https://a.tile.opentopomap.org/{z}/{x}/{y}.png",
                    "Map data: &copy; OpenStreetMap contributors, SRTM | "
                    "Map style: &copy; OpenTopoMap (CC-BY-SA)", 17),
    "usgs topo": (_DASH_MAP_USGS % "USGSTopo",
                  "Tiles courtesy of the U.S. Geological Survey", 16),
    "usgs imagery": (_DASH_MAP_USGS % "USGSImageryOnly",
                     "Tiles courtesy of the U.S. Geological Survey", 16),
}

#: How opaque the areas are over a background of tiles.
_DASH_MAP_OVER_TILES = 0.7


def _dash_map_tiles(fig, name):
    """Put the tiles of the service *name* (a key of ``_DASH_MAP_TILES``)
    under what *fig* draws; the reader's browser asks the service for
    them when the page opens, and BokehJS draws the service's credit
    inside the plot.  The build contacts nothing.  Returns the tile
    renderer, or None (with a note) for a name not listed."""
    from bokeh.models import WMTSTileSource
    row = _DASH_MAP_TILES.get(" ".join(str(name or "").lower().split()))
    if row is None:
        _dash_warn_once(("map", "tiles", str(name)),
                        "dash: tiles(%s) is no listed service: no "
                        "background is drawn" % name, stacklevel=3)
        return None
    url, credit, deepest = row
    tr = fig.add_tile(WMTSTileSource(url=url, attribution=credit,
                                     max_zoom=int(deepest)))
    tr.level = "underlay"
    tr.tags = list(tr.tags or []) + ["dash_map_tiles"]
    return tr


#: The page script of :func:`_dash_map_scalebar`: the hidden range the
#: bar measures is the view's width in metres on the ground, the
#: projection's metres less the stretch at the view's middle latitude.
_DASH_MAP_SCALE_JS = """
const st = fig._dash_scale || (fig._dash_scale = {});
st.run = () => {
    const R = 6378137.0;
    const xr = fig.x_range, yr = fig.y_range;
    const ym = (yr.start + yr.end) / 2;
    const lat = 2 * Math.atan(Math.exp(ym / R)) - Math.PI / 2;
    const w = (xr.end - xr.start) * Math.cos(lat);
    if (isFinite(w) && w > 0 && (tr.start !== 0 || tr.end !== w))
        tr.setv({start: 0, end: w});
};
if (!st.hooked) {
    // The ranges the page holds now (the build's finish may have put
    // others in place of the mapper's).
    st.hooked = true;
    for (const r of [fig.x_range, fig.y_range])
        for (const p of ["start", "end"])
            r.properties[p].change.connect(() => st.run());
}
st.run();
"""


def _dash_map_scalebar(fig, box):
    """Draw a scale bar at the bottom left of the map *fig*, in metres and
    kilometres on the ground.  The projection stretches distance away
    from the equator (by 1/cos latitude), so the bar measures a hidden
    range the page keeps at the view's true width at its middle latitude
    (*box*, ``[x0, x1, y0, y1]`` in the projection's metres, sets it at
    the build).  Returns the bar."""
    from bokeh.models import CustomJS, Metric, Range1d, ScaleBar
    lat = 2.0 * math.atan(math.exp((box[2] + box[3]) / 2.0
                                   / (_DASH_MAP_HALF / math.pi))) \
        - math.pi / 2.0
    true = Range1d(0.0, float((box[1] - box[0]) * math.cos(lat)))
    true.tags = ["dash_map_true"]
    bar = ScaleBar(range=true, unit="m", dimensional=Metric(base_unit="m"),
                   orientation="horizontal", location="bottom_left",
                   bar_length=0.2, background_fill_alpha=0.7,
                   border_line_color=None)
    fig.add_layout(bar)
    cb = CustomJS(args={"fig": fig, "tr": true},
                  code=_dash_js_guarded(_DASH_MAP_SCALE_JS))
    cb.tags = ["dash_map_scale"]
    for prop in ("inner_width", "inner_height"):
        fig.js_on_change(prop, cb)
    fig._dash_map_scalebar = bar
    return bar


def _map_map(self, fig, source, yvar, xvar, options, view=None, color_idx=0):
    """dash map: the areas of a shape dataset, shaded by a variable's
    class or value, and points, on the web's map projection, from the
    tables ``_dash_extra.ado`` filed beside the graph
    (``options["xtab"]["map"]``).

    An area is one row of the data: its parts are polygons, a part that
    turns against the largest a hole.  The classes are Stata's, cut by
    the ado (``areas.class``, ``classes.labels``); ``continuous`` shades
    by the value with the colour key.  An area with no class is grey and
    hatched.  A panel of ``by()`` and a filter of the dashboard draw the
    areas and points whose rows they keep; the map does not move.  Rows
    selected in a linked graph select their areas, and back.  Returns the
    areas' renderer, or the points' on a map of points alone."""
    from bokeh.models import ColumnDataSource, TapTool
    P = _DASH_RP + "_"
    tab = (options.get("xtab") or {}).get("map") or {}
    areas, points = tab.get("areas") or {}, tab.get("points") or {}
    na, npts = len(areas.get("obs") or []), len(points.get("obs") or [])
    if not na and not npts:
        raise ValueError("dash: the map's tables were not found with the "
                         "graph")
    limits = getattr(self, "build_options", None)
    box = []                              # every x and y drawn
    adata = pdata = hdata = None
    labels, fills = [], []
    method = str(options.get("method") or "")
    line = _dash_map_colour(options.get("map_ocolor"), "#4d4d4d")
    width = OptionTranslator.translate_lwidth(
        str(options["map_osize"]), default_px=0.5) \
        if options.get("map_osize") else 0.5
    if na:
        xs, ys, nvert = [], [], 0
        for rx, ry in zip(areas["rx"], areas["ry"]):
            rings = []
            for a, b in zip(rx, ry):
                x, y = _dash_map_mercator(a, b)
                rings.append((x, y))
                box.append((x.min(), x.max(), y.min(), y.max()))
                nvert += len(x)
            polys = _dash_map_polygons(rings)
            xs.append([[[float(v) for v in x] for x, _y in p] for p in polys])
            ys.append([[[float(v) for v in y] for _x, y in p] for p in polys])
        _dash_soft_cap("map_vertices", nvert, limits, noun="vertices")
        nodata = _dash_map_colour(options.get("map_ndfcolor"),
                                  _DASH_MAP_NODATA)
        clabels = [str(v) for v in (tab.get("classes") or {}).get("labels")
                   or []]
        cls = areas.get("class")
        fill, hatch, ctext = [], [], []
        if cls is not None and clabels:
            cols = _dash_map_class_colours(options.get("map_fcolor"),
                                           len(clabels))
            for c in cls:
                fill.append(nodata if c is None else cols[int(c)])
                hatch.append("/" if c is None else None)
                ctext.append("No data" if c is None else clabels[int(c)])
            # The key reads from the highest class down, as grmap's.
            labels, fills = clabels[::-1], cols[::-1]
            if any(c is None for c in cls):
                labels, fills = labels + ["No data"], fills + [nodata]
        else:
            one = _dash_map_class_colours(options.get("map_fcolor"), 1)[0] \
                if options.get("map_fcolor") else _dash_map_ramp(2)[0]
            vals = areas.get("value")
            for i in range(na):
                lost = method == "continuous" and vals[i] is None
                fill.append(nodata if lost else one)
                hatch.append("/" if lost else None)
        # (The hatching is a layer of its own over the areas with no
        # value: the page makes a pattern for every area of a glyph that
        # names one, a blank one too, which took seconds over a thousand
        # areas.)
        lost_at = [i for i, h in enumerate(hatch) if h]
        if lost_at:
            hdata = {"xs": [xs[i] for i in lost_at],
                     "ys": [ys[i] for i in lost_at]}
        adata = {"xs": xs, "ys": ys, P + "fill": fill,
                 P + "label": [str(v) for v in areas["label"]],
                 P + "id": list(areas["id"])}
        if ctext:
            adata[P + "class"] = ctext
        if "value" in areas:
            adata[P + "value"] = [None if v is None else float(v)
                                  for v in areas["value"]]
            adata[P + "text"] = [str(v) for v in areas["text"]]
    if npts:
        px, py = _dash_map_mercator(points["lon"], points["lat"])
        box.append((px.min(), px.max(), py.min(), py.max()))
        try:
            base = OptionTranslator.translate_msize(
                str(options["map_msize"]), default_px=8.0) \
                if options.get("map_msize") else 8.0
        except (TypeError, ValueError):
            base = 8.0
        size = _dash_net_scale(points["size"], 5.0, 24.0, 5.0, root=True) \
            if "size" in points else np.full(npts, float(abs(base) or 8.0))
        dot = _dash_map_colour(options.get("map_mcolor"),
                               _DASH_EXTRA_SAFE[1])
        pfill, plev, plevfill = [dot] * npts, [], []
        pkind = str(points.get("color_kind") or "num") \
            if "color" in points else ""
        if pkind:
            pfill, plev, plevfill = _dash_net_colours(
                points["color"], pkind, "#bdbdbd", points.get("color_levels"),
                _DASH_EXTRA_SAFE[1:] + _DASH_EXTRA_SAFE[:1])
        pdata = {"x": [float(v) for v in px], "y": [float(v) for v in py],
                 P + "px": [float(v) for v in size], P + "fill": pfill,
                 P + "lon": [float(v) for v in points["lon"]],
                 P + "lat": [float(v) for v in points["lat"]]}
        for name in ("label", "size", "color"):
            if name in points:
                pdata[P + "p" + name] = ["" if v is None else str(v)
                                         for v in points[name]]
    # The whole map's extent, a margin round it, widened or heightened to
    # the plot region's shape so that a metre is as long across as up:
    # held by every row, so that a filter that hides rows moves nothing.
    box = np.array(box, dtype=float)
    x0, x1 = float(box[:, 0].min()), float(box[:, 1].max())
    y0, y1 = float(box[:, 2].min()), float(box[:, 3].max())
    w = (x1 - x0) or (y1 - y0) or 1000.0
    h = (y1 - y0) or w
    try:
        shape = float(options.get("shape") or 0.0)
    except (TypeError, ValueError):
        shape = 0.0
    shape = shape if shape > 0 else 1.5
    w, h = w * 1.06, h * 1.06
    fit = [(x0 + x1 - w) / 2.0, (x0 + x1 + w) / 2.0,
           (y0 + y1 - h) / 2.0, (y0 + y1 + h) / 2.0]
    if w / h < shape:
        w = h * shape
    else:
        h = w / shape
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    hull = {P + "hx0": cx - w / 2.0, P + "hx1": cx + w / 2.0,
            P + "hy0": cy - h / 2.0, P + "hy1": cy + h / 2.0}
    for data in (adata, pdata, hdata):
        if data is not None:
            n = len(next(iter(data.values())))
            data.update({c: [v] * n for c, v in hull.items()})
    # The data rows the tables stand on.
    parts = {}
    rid = source.data.get(_ROW_ID_COLUMN)
    obs = source.data.get(str(options.get("wexp") or ""))
    if rid is not None and obs is not None:
        at = {int(round(float(o))): r for o, r in zip(obs, rid) if o == o}
        kept = GlyphMapper._agg_member_ids(source, view) \
            if view is not None else None
        kept = list(rid) if kept is None else list(kept)
        base = {"prefix": _DASH_RP, "row_id": _ROW_ID_COLUMN, "need": "any"}
        if adata is not None:
            parts["areas"] = dict(base, table=adata, keys=[
                [at.get(int(o), -1)] for o in areas["obs"]])
            adata = _dash_net_part(kept, parts["areas"])
        if hdata is not None:
            parts["nodata"] = dict(base, table=hdata, keys=[
                [at.get(int(areas["obs"][i]), -1)] for i in lost_at])
            hdata = _dash_net_part(kept, parts["nodata"])
        if pdata is not None:
            parts["points"] = dict(base, table=pdata, keys=[
                [at.get(int(o), -1)] for o in points["obs"]])
            pdata = _dash_net_part(kept, parts["points"])
    r = pr = hr = None
    tiled = " ".join(str(options.get("tiles") or "").lower().split()) \
        in _DASH_MAP_TILES
    if options.get("tiles") and not tiled:
        _dash_map_tiles(fig, options.get("tiles"))
    if adata is not None:
        r = fig.multi_polygons(
            xs="xs", ys="ys", source=ColumnDataSource(adata),
            fill_color=P + "fill", line_color=line, line_width=float(width),
            fill_alpha=_DASH_MAP_OVER_TILES if tiled else 1.0,
            selection_line_color="#000000", selection_line_width=2.0,
            nonselection_fill_alpha=_NONSELECTION_ALPHA,
            nonselection_line_alpha=0.6,
            hover_line_color="#000000", hover_line_width=2.0)
        if hdata is not None:
            hr = fig.multi_polygons(
                xs="xs", ys="ys", source=ColumnDataSource(hdata),
                fill_alpha=0.0, line_alpha=0.0, hatch_pattern="/",
                hatch_color="#8c8c8c", hatch_alpha=0.8, hatch_scale=8.0)
            hr._dash_no_hover = True
            hr.tags = list(hr.tags or []) + ["dash_map_nodata"]
        hover = [(str(areas.get("label_title") or "area"),
                  "@{%slabel}" % P)]
        table = [(P + "label", hover[0][0])]
        if "value" in areas:
            title = str(areas.get("value_title") or "value")
            hover.append((title, "@{%stext}" % P))
            table.append((P + "text", title))
            if labels:
                hover.append(("class", "@{%sclass}" % P))
                table.append((P + "class", "class"))
        r._dash_shape_hover = hover
        r._dash_shape_table = {"columns": [c for c, _t in table],
                               "titles": [t for _c, t in table],
                               "rows": list(range(len(adata["xs"])))}
        if method == "continuous" and "value" in areas:
            _dash_extra_value_colours(
                self, fig, r, options, P + "value",
                str(areas.get("value_title") or "value"),
                np.asarray([v for v in areas["value"] if v is not None],
                           dtype=float))
    if pdata is not None:
        try:
            marker = OptionTranslator.translate_msymbol(
                str(options["map_msymbol"])) if options.get("map_msymbol") \
                else "circle"
        except (TypeError, ValueError, KeyError):
            marker = "circle"
        pr = fig.scatter(
            x="x", y="y", size=P + "px", source=ColumnDataSource(pdata),
            marker=marker, fill_color=P + "fill", line_color="#262626",
            fill_alpha=0.9, selection_line_color="#000000",
            selection_line_width=2.5,
            nonselection_fill_alpha=_NONSELECTION_ALPHA,
            nonselection_line_alpha=_NONSELECTION_ALPHA,
            hover_line_color="#000000", hover_line_width=2.5)
        hover = []
        for name in ("label", "size", "color"):
            if name in points:
                title = str(points.get(name + "_title") or name)
                if title not in [t for t, _c in hover]:
                    hover.append((title, "@{%sp%s}" % (P, name)))
        hover += [("latitude", "@{%slat}" % P), ("longitude", "@{%slon}" % P)]
        pr._dash_shape_hover = hover
        if "label" in points and npts <= 60:
            size_, _colour = _dash_gbar_textstyle(self.scheme, "small_label")
            pt = fig.text(x="x", y="y", text=P + "plabel",
                          source=pr.data_source, x_offset=7, y_offset=-7,
                          text_font_size=size_ or self.scheme.bar_label_size)
            pt._dash_no_hover = True
        if r is None:
            pr._dash_shape_table = {
                "columns": [P + "lat", P + "lon"],
                "titles": ["latitude", "longitude"],
                "rows": list(range(len(pdata["x"])))}
        if pkind == "cat" and len(plev) > 1:
            both = bool(labels)
            title = str(points.get("color_title") or "") + ": " if both else ""
            labels = labels + [title + t for t in plev]
            fills = fills + plevfill
    first = r if r is not None else pr
    fig.add_tools(TapTool(renderers=[x for x in (r, pr) if x is not None]))
    for name, part in (("areas", r), ("points", pr), ("nodata", hr)):
        if name in parts and part is not None:
            part._dash_agg_source = part.data_source
            part._dash_agg_config = {"type": "cmd", "key": "map",
                                     "spec": parts[name],
                                     "cols": [_ROW_ID_COLUMN]}
            part._dash_agg_rows = GlyphMapper._agg_member_ids(source, view)
    if parts:
        first._dash_bin_raw = source
        source.selected.js_on_change(
            "indices", _dash_shape_select_callback(first.data_source, source))
    if len(labels) > 1:
        _dash_extra_keys(fig, first, labels, fills, [line], 1.0)
    _dash_extra_hull(first, [P + "hx0", P + "hx1"], [P + "hy0", P + "hy1"])
    _dash_extra_fit_frame(fig, fit)
    _dash_extra_no_axes(fig)
    if tiled:
        _dash_map_tiles(fig, options.get("tiles"))
    if options.get("scalebar"):
        _dash_map_scalebar(fig, fit)
    return first


# ---- Tools for exploring a graph (WP-60 60-07) ---------------------------------

#: The glyphs a polygon select reaches (BokehJS hit-tests a drawn polygon
#: against these alone).
_DASH_POLY_GLYPHS = ("Scatter", "Circle", "Patches", "MultiPolygons")

#: The tags of the tools' models.
_DASH_TOOL_TAG = "dash_tool"


def _dash_tool_words(text):
    """``(first word, {suboption: value})`` of a tool option's text, as
    ``x, height(30)``: lower case, blanks trimmed."""
    head, _c, rest = str(text or "").partition(",")
    subs = {m.group(1): m.group(2).strip() for m in
            re.finditer(r"([a-z]+)\(([^()]*)\)", rest.lower())}
    return head.strip().lower(), subs


def _dash_tool_click_var(graph_opts):
    """The variable ``click(open(var))`` names in *graph_opts*, as a list
    (empty without one): a column the graph's rows must hold."""
    go = graph_opts if isinstance(graph_opts, dict) else {}
    m = re.fullmatch(r"open\(\s*(\S+)\s*\)",
                     " ".join(str(go.get("click") or "").split()))
    return [m.group(1)] if m else []


def _dash_tool_crosshair(fig, which=""):
    """Add a crosshair to *fig*: a line through the pointer up the graph
    (``x``: it marks a value of x), across it (``y``) or both (the
    default).  Returns the tool."""
    from bokeh.models import CrosshairTool
    which = str(which or "both").strip().lower()
    tool = CrosshairTool(
        dimensions={"x": "height", "y": "width"}.get(which, "both"),
        line_color="#4d4d4d", line_alpha=0.8)
    tool.tags = [_DASH_TOOL_TAG, "dash_crosshair"]
    fig.add_tools(tool)
    fig._dash_crosshair = tool
    return tool


def _dash_tool_crosshair_link(figs):
    """One pair of crosshair lines for every graph of *figs* (``dash
    build, crosshair(linked)``): the pointer over one graph draws its
    lines across them all.  A graph with a crosshair of its own keeps its
    direction; the others get both lines.  Returns the two lines."""
    from bokeh.models import Span
    across = Span(dimension="width", line_color="#4d4d4d", line_alpha=0.8)
    up = Span(dimension="height", line_color="#4d4d4d", line_alpha=0.8)
    for sp in (across, up):
        sp.tags = [_DASH_TOOL_TAG, "dash_crosshair_line"]
    for fig in figs:
        tool = getattr(fig, "_dash_crosshair", None) \
            or _dash_tool_crosshair(fig)
        tool.overlay = (across, up)
    return across, up


def _dash_tool_polyselect(fig):
    """Add a polygon select to *fig*: clicks draw a polygon's corners, a
    double click closes it and selects what lies inside.  It reaches
    markers and areas; a graph with neither gets a note and no tool."""
    from bokeh.models import PolySelectTool
    reach = [r for r in fig.renderers
             if type(getattr(r, "glyph", None)).__name__ in _DASH_POLY_GLYPHS
             and not _dash_is_swatch(r)]
    if not reach:
        _dash_warn_once(("tool", "polyselect", id(fig)),
                        "dash: polyselect selects markers and areas: this "
                        "graph draws neither, so it has no polygon select",
                        stacklevel=3)
        return None
    tool = PolySelectTool(renderers=reach)
    tool.tags = [_DASH_TOOL_TAG, "dash_polyselect"]
    fig.add_tools(tool)
    return tool


#: The page script of ``click(open(var))``: the address of the row clicked
#: (of a shape's first row), opened in a new tab when it is a web address.
#: Anything else -- a ``javascript:`` address above all -- is not opened.
_DASH_CLICK_OPEN_JS = """
const s = cb_data.source;
const i = s.selected.indices[0];
if (i === undefined || i === null) return;
let v = null;
if (col in s.data) {
    v = s.data[col][i];
} else if (rows && (mem in s.data) && (col in rows.data)) {
    const m = s.data[mem][i];
    const rid = Array.isArray(m) || ArrayBuffer.isView(m) ? m[0] : m;
    const at = Array.from(rows.data[rid_col] || []).indexOf(rid);
    if (at >= 0) v = rows.data[col][at];
}
if (typeof v !== "string") return;
v = v.trim();
if (/^https?:\\/\\//i.test(v)) window.open(v, "_blank", "noopener,noreferrer");
"""


def _dash_tool_click(fig, text, source):
    """What a click on *fig* does (``click()``): ``highlight`` selects the
    thing clicked, as a box select does (a graph's default where it draws
    shapes of counted rows); ``none`` takes the click away;
    ``open(var)`` opens the address the row holds in *var* in a new tab;
    ``filter`` selects, and the page keeps the selected rows alone (dash.ado
    turns the page's brush(filter) on for it).  Returns the tap tools *fig*
    is left with."""
    from bokeh.models import CustomJS, TapTool
    text = " ".join(str(text or "").split())
    m = re.fullmatch(r"open\(\s*(\S+)\s*\)", text)
    word = "open" if m else text.lower()
    taps = [t for t in fig.toolbar.tools if isinstance(t, TapTool)]
    if word == "none":
        fig.toolbar.tools = [t for t in fig.toolbar.tools
                             if not isinstance(t, TapTool)]
        return []
    if not taps:
        mine = [r for r in fig.renderers
                if getattr(r, "glyph", None) is not None
                and not _dash_is_swatch(r)]
        tap = TapTool(renderers=mine)
        tap.tags = [_DASH_TOOL_TAG, "dash_click"]
        fig.add_tools(tap)
        taps = [tap]
    if word == "open":
        col = m.group(1)
        rows = source if col in getattr(source, "data", {}) else None
        if rows is None and not any(
                col in r.data_source.data for t in taps
                for r in (t.renderers if isinstance(t.renderers, list)
                          else [])):
            _dash_warn_once(("tool", "open", col),
                            "dash: click(open(%s)): the graph's rows do not "
                            "hold %s, so a click opens nothing" % (col, col),
                            stacklevel=3)
        cb = CustomJS(args={"col": col, "rows": rows,
                            "mem": _DASH_RP + "_members",
                            "rid_col": _ROW_ID_COLUMN},
                      code=_dash_js_guarded(_DASH_CLICK_OPEN_JS))
        cb.tags = ["dash_click_open"]
        for t in taps:
            t.callback = cb
    return taps


#: The page script that keeps an overview strip's plot region under its
#: graph's: the strip's side borders are the graph's drawn ones.
_DASH_OVERVIEW_JS = """
const st = fig._dash_ov || (fig._dash_ov = {styles0: {}});
st.run = () => {
    let v = null;
    try { v = Bokeh.index.find_one(fig); } catch (e) { v = null; }
    if (v == null || v.frame == null || v.frame.bbox == null
            || v.bbox == null) return;
    const fb = v.frame.bbox, b = v.bbox;
    if (!(fb.width > 0)) return;
    if (along === "x") {
        // The strip is as wide as the graph's plot region and starts
        // where it starts on the page, wherever the graph sits in its
        // cell.
        let sv = null;
        try { sv = Bokeh.index.find_one(strip); } catch (e) { sv = null; }
        if (sv == null || sv.el == null || v.el == null) return;
        const was = st.left || 0;
        const base = sv.el.getBoundingClientRect().left - was;
        const left = Math.round(v.el.getBoundingClientRect().left
                                + fb.left - base);
        const wide = Math.round(fb.width);
        if (st.left !== left || strip.width !== wide) {
            st.left = left;
            strip.setv({width: wide, styles: Object.assign(
                {}, st.styles0, {"margin-left": left + "px"})});
        }
    } else {
        const t = Math.round(fb.top), u = Math.round(b.height - fb.bottom);
        const h = Math.round(b.height);
        if (strip.min_border_top !== t || strip.min_border_bottom !== u
                || strip.height !== h)
            strip.setv({min_border_top: t, min_border_bottom: u, height: h});
    }
};
// The graph's drawn frame is final a moment after the change that
// called this: read it then, and once more when the page has settled.
for (const ms of [0, 120, 600]) setTimeout(() => st.run(), ms);
"""


def _dash_tool_overview(fig, text=""):
    """Ask for an overview strip of *fig* (``overview[(x|y, height(#))]``):
    a small copy of the graph's layers over the whole of one axis, with a
    box the reader drags to move and size the graph's view of that axis.
    ``height()`` is the strip's size across, in percent of the graph's
    (5 to 50; 20).  The strip is built when the page is laid out
    (:func:`_dash_tool_overview_strip`), after the axes are final."""
    along, subs = _dash_tool_words(text)
    try:
        pct = float(subs.get("height") or 20.0)
    except ValueError:
        pct = 20.0
    fig._dash_overview = {"along": "y" if along == "y" else "x",
                          "pct": min(50.0, max(5.0, pct))}
    return fig._dash_overview


def _dash_tool_overview_strip(fig):
    """``(strip, along)`` for a graph that asked for an overview, else
    None.  The strip draws the graph's own layers from their own sources
    (so a filter moves both), on ranges of its own that span the whole
    graph as built; its range tool moves the graph's range."""
    from bokeh.models import CustomJS, Range1d, RangeTool
    from bokeh.plotting import figure
    ask = getattr(fig, "_dash_overview", None)
    if not isinstance(ask, dict):
        return None
    if getattr(fig, "_dash_overview_strip", None) is not None:
        return fig._dash_overview_strip, ask["along"]
    along = ask["along"]
    main = fig.x_range if along == "x" else fig.y_range
    other = fig.y_range if along == "x" else fig.x_range

    def ends(rng):
        try:
            a, b = float(rng.start), float(rng.end)
        except (TypeError, ValueError):
            return None
        return (a, b) if math.isfinite(a) and math.isfinite(b) else None
    if ends(main) is None or ends(other) is None \
            or not isinstance(main, Range1d):
        _dash_warn_once(("tool", "overview", id(fig)),
                        "dash: overview needs a numeric or date axis: this "
                        "graph's is neither, so no strip is drawn",
                        stacklevel=3)
        return None
    base = float(fig.height or 400)
    size = max(40, int(round(base * ask["pct"] / 100.0)))
    kw = dict(tools="", toolbar_location=None, min_border=0,
              outline_line_color="#b3b3b3",
              background_fill_color=fig.background_fill_color,
              border_fill_color=fig.border_fill_color)
    own, cross = Range1d(*ends(main)), Range1d(*ends(other))
    if along == "x":
        strip = figure(height=size, width=int(fig.width or 600),
                       x_range=own, y_range=cross, **kw)
    else:
        strip = figure(width=size, height=int(base), x_range=cross,
                       y_range=own, **kw)
    for r in fig.renderers:
        g = getattr(r, "glyph", None)
        if g is None or _dash_is_swatch(r) \
                or getattr(r, "x_range_name", "default") != "default" \
                or getattr(r, "y_range_name", "default") != "default":
            continue
        strip.add_glyph(r.data_source, g, view=r.view,
                        visible=r.visible, level=r.level)
    for ax in list(strip.xaxis) + list(strip.yaxis):
        ax.visible = False
    for g in list(strip.xgrid) + list(strip.ygrid):
        g.visible = False
    tool = RangeTool(**{along + "_range": main})
    tool.overlay.fill_color = "#0072B2"
    tool.overlay.fill_alpha = 0.15
    tool.tags = [_DASH_TOOL_TAG, "dash_overview"]
    strip.add_tools(tool)
    strip.name = "dash_overview_strip"
    strip.tags = [_DASH_TOOL_TAG, "dash_overview_strip"]
    cb = CustomJS(args={"fig": fig, "strip": strip, "along": along},
                  code=_dash_js_guarded(_DASH_OVERVIEW_JS))
    cb.tags = ["dash_overview_fit"]
    for prop in ("inner_width", "inner_height", "outer_width",
                 "outer_height"):
        fig.js_on_change(prop, cb)
    fig._dash_overview_strip = strip
    return strip, along


#: The steps' interval a play button takes without interval(), and the
#: range interval() is kept in, in milliseconds.
_DASH_PLAY_MS = (500, 50, 10000)


def _dash_tool_play_spec(text):
    """``{"interval": milliseconds, "loop": bool}`` of a slider filter's
    ``play[(interval(#) loop)]`` text (empty for a bare ``play``)."""
    text = str(text or "").lower()
    m = re.search(r"interval\(\s*(\d+)\s*\)", text)
    ms = int(m.group(1)) if m else _DASH_PLAY_MS[0]
    return {"interval": min(_DASH_PLAY_MS[2], max(_DASH_PLAY_MS[1], ms)),
            "loop": bool(re.search(r"\bloop\b", text))}


#: The page script of a play button: while it is on, the slider steps
#: once an interval; at the end it stops, or starts again under loop.
#: The slider's released value is set with its value: the filter listens
#: to the release.
_DASH_PLAY_JS = """
const st = btn._dash_play || (btn._dash_play = {timer: null});
const halt = () => {
    if (st.timer !== null) { clearInterval(st.timer); st.timer = null; }
    btn.label = "Play";
};
const put = (v) => { slider.value = v; slider.value_throttled = v; };
if (!btn.active) { halt(); return; }
if (st.timer !== null) return;
btn.label = "Pause";
const s = slider.step > 0 ? slider.step : 1;
if (slider.value >= slider.end) put(slider.start);
st.timer = setInterval(() => {
    let v = slider.value + s;
    if (v > slider.end + 1e-9 * s) {
        if (!loop) { halt(); btn.active = false; return; }
        v = slider.start;
    }
    put(v);
}, interval);
"""


def _dash_tool_play(slider, play):
    """The play button of a slider filter (``filter(var, type(slider)
    play)``): a toggle that steps *slider* through its values, one each
    ``play["interval"]`` milliseconds, to the end, or round again under
    ``play["loop"]``.  Every step's rows are in the page already.
    Returns the button."""
    from bokeh.models import CustomJS, Toggle
    btn = Toggle(label="Play", active=False, width=70, button_type="default",
                 name="dash_play")
    btn.tags = [_DASH_TOOL_TAG, "dash_play"]
    btn.js_on_change("active", CustomJS(
        args={"btn": btn, "slider": slider,
              "interval": int(play.get("interval") or _DASH_PLAY_MS[0]),
              "loop": bool(play.get("loop"))},
        code=_dash_js_guarded(_DASH_PLAY_JS)))
    slider._dash_play = btn
    return btn


def _dash_tools_apply(fig, graph_opts, source):
    """Give *fig* the tools its graph asked for (``crosshair``,
    ``polyselect``, ``click()``, ``overview``), after its layers are
    drawn.  An overview is not drawn for a by() graph's panels."""
    go = graph_opts if isinstance(graph_opts, dict) else {}
    if go.get("crosshair") or go.get("crosshair2"):
        _dash_tool_crosshair(fig, go.get("crosshair2"))
    if go.get("polyselect"):
        _dash_tool_polyselect(fig)
    if str(go.get("click") or "").strip():
        _dash_tool_click(fig, go.get("click"), source)
    if go.get("overview") or go.get("overview2"):
        if str(go.get("by") or "").strip():
            _dash_warn_once(("tool", "overview", "by"),
                            "dash: overview is not drawn with by(): each "
                            "panel has a view of its own", stacklevel=3)
        elif getattr(fig, "_dash_fit_frame", None) is not None \
                or getattr(fig, "_dash_gpie_frame", None) is not None:
            # One scale across and up: a view of one axis alone is not
            # this graph's to give.
            _dash_warn_once(("tool", "overview", "fit"),
                            "dash: overview is not drawn on a map, a "
                            "network or a pie: the graph keeps one scale "
                            "across and up", stacklevel=3)
        else:
            _dash_tool_overview(fig, go.get("overview2"))
    return fig


_DASH_EXTRA_TYPES = {"candlestick": _map_candlestick,
                     "network": _map_network, "map": _map_map,
                     "parallel": _map_parallel,
                     "donut": _map_donut, "radialbar": _map_radialbar,
                     "treemap": _map_treemap, "waterfall": _map_waterfall,
                     "hexbin": _map_hexbin, "heatmap": _map_heatmap,
                     "ridgeline": _map_ridgeline, "violin": _map_violin,
                     "ellipse": _map_ellipse, "strip": _map_strip,
                     "stackarea": _map_stackarea,
                     "streamgraph": _map_streamgraph}
for _dash_extra_k, _dash_extra_fn in _DASH_EXTRA_TYPES.items():
    setattr(GlyphMapper, "map_" + _dash_extra_k, _dash_extra_fn)
del _dash_extra_k, _dash_extra_fn
