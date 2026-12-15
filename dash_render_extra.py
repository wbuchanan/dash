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
    place, value = [P + "p0", P + "p1"], [P + "lo", P + "hi", P + "by"]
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


_DASH_EXTRA_TYPES = {"candlestick": _map_candlestick,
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
