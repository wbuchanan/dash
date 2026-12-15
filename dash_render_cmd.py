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
                  "c_symplot", "c_spikeplot", "c_grmeanby", "c_dotplot",
                  "c_rvfplot", "c_rvpplot", "c_lvr2plot", "c_avplot",
                  "c_cprplot", "c_acprplot", "c_lroc", "c_lsens",
                  "c_roctab", "c_roccomp", "c_rocplot", "c_rocregplot",
                  "c_npgraph", "c_fracplot", "c_fp_plot", "c_avplots",
                  "c_marginsplot", "c_estat_coefplot", "c_estat_waldplot",
                  "c_ac", "c_pac", "c_xcorr", "c_pergram", "c_cumsp",
                  "c_wntestb", "c_xtline", "c_fcast_graph", "c_irf_graph",
                  "c_irf_cgraph", "c_irf_ograph", "c_estat_sbcusum",
                  "c_estat_aroots", "c_estat_acplot", "c_varstable",
                  "c_vecstable", "c_bayesfcast_graph", "c_bayesirf_graph",
                  "c_bayesirf_cgraph", "c_bayesirf_ograph", "c_sts_graph",
                  "c_sts", "c_ltable", "c_stcurve", "c_stphplot",
                  "c_stcoxkm", "c_stintphplot", "c_stintcoxnp",
                  "c_estat_gofplot", "c_estat_phtest", "c_tabodds",
                  "c_strate", "c_stci", "c_pkexamine", "c_cchart",
                  "c_pchart", "c_rchart", "c_xchart", "c_shewhart",
                  "c_serrbar", "c_cusum", "c_screeplot", "c_scree",
                  "c_biplot",
                  "c_cluster_dendrogram", "c_cluster_tree",
                  "c_meta_funnelplot", "c_meta_labbeplot",
                  "c_meta_galbraithplot", "c_estat_bubbleplot",
                  "c_power", "c_ciwidth", "c_gsdesign",
                  "c_gsbounds", "c_coefpath", "c_cvplot", "c_bicplot",
                  "c_loadingplot", "c_scoreplot", "c_cabiplot",
                  "c_caprojection", "c_mcaplot", "c_mcaprojection",
                  "c_mdsconfig", "c_mdsshepard", "c_procoverlay",
                  "c_tebalance_box", "c_tebalance_density",
                  "c_teffects_overlap", "c_teoverlap", "c_lateoverlap",
                  "c_latebal_density",
                  "c_estat_trendplots", "c_estat_grangerplot", "c_estat_atetplot",
                  "c_estat_aggregation", "c_estat_effectsplot", "c_categraph",
                  "c_irtgraph", "c_bayesgraph", "c_bmagraph", "c_grmap",
                  "c_meta_forestplot")


#: Those of them Stata computes from the data in memory, or from the
#: numbers typed (power, ciwidth, gsdesign, gsbounds: D134, 12dec2026),
#: not from a fitted model (WP-56): the page's line for a graph that is
#: kept as built under a filter says so (``_DASH_STATA_STATUS_HTML``).
_DASH_CMD_DATA_KEYS = frozenset((
    "c_ac", "c_pac", "c_xcorr", "c_pergram", "c_cumsp", "c_wntestb",
    "c_xtline", "c_sts_graph", "c_sts", "c_ltable", "c_stphplot",
    "c_stcoxkm", "c_stintphplot", "c_stintcoxnp", "c_tabodds", "c_strate",
    "c_stci", "c_pkexamine", "c_cchart", "c_pchart", "c_rchart",
    "c_xchart", "c_shewhart", "c_serrbar", "c_cusum", "c_biplot",
    "c_cluster_dendrogram", "c_cluster_tree", "c_meta_funnelplot",
    "c_meta_labbeplot", "c_meta_galbraithplot", "c_power", "c_ciwidth",
    "c_gsdesign", "c_gsbounds", "c_grmap", "c_meta_forestplot"))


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


def _dash_cmd_points_of(cm):
    """The points Stata's own command computed for one layer (WP-55
    TR-55.3): the layer member's ``points``, ``{"x": [..], "y": [..]``
    and for a range type ``"y2": [..]}``, as ``{name: float array}`` --
    a null is NaN -- or None when they cannot be read (not lists of
    numbers of one length, or more than 100,000 of them)."""
    pts = cm.get("points")
    if not isinstance(pts, dict):
        return None
    read = _dash_fit_points_of({"points": dict(
        {"x": pts.get("x"), "y": pts.get("y")},
        **({"lo": pts["y2"], "hi": pts["y2"]} if "y2" in pts else {}))})
    if not read:
        return None
    out = {"x": read[0], "y": read[1]}
    if read[2] is not None:
        out["y2"] = read[2]
    if "x2" in pts:
        # A paired-coordinate plot (pcspike, pcarrow): its second x.
        try:
            x2 = np.asarray([np.nan if v is None else float(v)
                             for v in pts["x2"]], dtype=float)
        except (TypeError, ValueError):
            return None
        if len(x2) != len(out["x"]) or "y2" not in out:
            return None
        out["x2"] = x2
    if "w" in pts:
        # A weighted scatter's weights (meta labbeplot, estat bubbleplot;
        # WP-57 TR-57.5.2).  A series that is not the points' is left out.
        try:
            w = np.asarray([np.nan if v is None else float(v)
                            for v in pts["w"]], dtype=float)
        except (TypeError, ValueError):
            w = None
        if w is not None and len(w) == len(out["x"]):
            out["w"] = w
    return out


def _dash_cmd_points_rows(mapper, cm, pts, source):
    """The stored points of a layer that is one point an observation
    (the member's ``rows``, D118) as columns over *source*'s rows, with
    their row ids, or None when the layer is not such a one or the data
    no longer hold the rows the points were stored for.

    Point k is observation k of the data at registration (T-55.7).  The
    page's row ids are ranks among the rows it holds
    (``mapper._dash_row_places``: ``({row id: place in the data}, the
    data's rows)``); a source row whose place has a point gets it, and
    one whose point is missing is left out, as twoway leaves it out.
    The columns are a copy of rows with their identities, so the saved
    page's filter keeps the points of the rows a move keeps
    (``_collect_derived_sources``)."""
    places, n = getattr(mapper, "_dash_row_places", None) or ({}, -1)
    rid = None if source is None else source.data.get(_ROW_ID_COLUMN)
    if not cm.get("rows") or rid is None or n != len(pts["x"]):
        return None
    at = [places.get(int(r), -1) for r in rid]
    keep = [i for i, a in enumerate(at)
            if 0 <= a < n and all(pts[k][a] == pts[k][a] for k in pts)]
    out = {k: np.asarray([pts[k][at[i]] for i in keep], dtype=float)
           for k in pts}
    out[_ROW_ID_COLUMN] = [rid[i] for i in keep]
    return out


def _dash_cmd_scheme_colour(mapper, value):
    """An option's value with Stata's ``scheme p#`` colour (the colour
    sts graph gives its bands: ``"scheme p1*.15"``) written as the
    scheme's colour of plot #, its ``*#`` and ``%#`` kept; any other
    value as it is."""
    if not isinstance(value, str) or "scheme p" not in value:
        return value
    m = re.fullmatch(r'\s*"?\s*scheme p([0-9]{1,2})([*%][^"]*)?"?\s*', value)
    scheme = getattr(mapper, "scheme", None)
    if not m or scheme is None or not 1 <= int(m.group(1)) <= 15:
        return value
    return scheme.default_color(int(m.group(1)) - 1, "spike") + (
        m.group(2) or "")


#: Stata's scheme sizes for the meta plots' markers, measured on twoway
#: 12dec2026: msize("scheme labbe") and msize("scheme bubble") draw at
#: msize(vsmall)'s radii (weighted: 46.41 of 5400 units at the largest of
#: twelve weights for all three; unweighted 8.44).
_DASH_CMD_SCHEME_SIZES = {"labbe": "vsmall", "bubble": "vsmall"}


def _dash_cmd_scheme_size(mapper, value):
    """msize()'s value with Stata's ``scheme <name>`` size (the size
    meta labbeplot and estat bubbleplot give their markers: ``"scheme
    labbe"``, ``"scheme bubble"``; WP-57 TR-57.5.2) written as the
    scheme's ``symbolsize <name>`` entry, else the measured one
    (:data:`_DASH_CMD_SCHEME_SIZES`); any other value, and a name
    neither holds, as it is."""
    if not isinstance(value, str) or "scheme " not in value:
        return value
    m = re.fullmatch(r'\s*"?\s*scheme ([a-z][a-z0-9_]{0,31})\s*"?\s*', value)
    props = getattr(getattr(mapper, "scheme", None), "_props", None)
    if not m:
        return value
    got = str((props if isinstance(props, dict) else {}).get(
        "symbolsize " + m.group(1), "") or "").strip()
    return got or _DASH_CMD_SCHEME_SIZES.get(m.group(1), value)


_DASH_RISK_RULE_RE = re.compile(
    r"\s*(-?[0-9.]+(?:[eE][-+]?[0-9]+)?)\s*(?:`\"(.*?)\"'|\"(.*?)\")")
_DASH_RISK_SUB_RE = re.compile(r"([a-z]+)\(\s*([^()]*?)\s*\)")

#: sts graph's risk table, measured on twoway's pictures under each of
#: the 26 schemes dash ships (11dec2026): its texts are 3.4722 relative
#: units (gsize medsmall) whatever the scheme's tick labels are, in the
#: tick labels' colour; the rows' baselines are 1.133 of the text's size
#: apart, the first 1.2 of it under the x title's.
_DASH_RISK_SIZE = "medsmall"
_DASH_RISK_PITCH = 1.133
_DASH_RISK_FIRST = 1.2
#: BokehJS's row for a text under the plot and the text's descent, in
#: the text's size.
_DASH_RISK_LINE = 1.15
_DASH_RISK_DESCENT = 0.25


def _dash_cmd_risk_rows(tokens):
    """The rows of sts graph's risk table, from the options Stata's own
    graph command gives x axes 10 and up (``cm["risk"]``, WP-56 56-05):
    ``xlabel(# "text" ..., [labcolor() labsize()] axis(N))`` holds row N's
    numbers at their times (a later one for the same axis replaces them;
    one with no rule styles them), and ``xlabel(# "title", [add] custom
    ... axis(N))`` its title, whose right end is at x = #.  Returns a
    list of ``{"axis", "title", "at", "labels": [(x, text), ..],
    "color", "size", "tcolor", "tsize", "tjust", "auto"}`` in the axes'
    order, [] for anything unreadable; never raises.  ``tjust`` is the
    title's ``labjustification()`` (left, center or right), and ``auto``
    says Stata placed the titles itself from their drawn widths (the
    token ``dash_autoalign``: rowtitle(, justification()) with no at(),
    BUGS.md 11dec2026)."""
    rows = {}
    auto = "dash_autoalign" in (tokens if isinstance(
        tokens, (list, tuple)) else ())
    for tok in tokens if isinstance(tokens, (list, tuple)) else ():
        if not isinstance(tok, str) or not tok.startswith("xlabel("):
            continue
        body = tok[len("xlabel("):-1]
        # The first comma outside quotes and parentheses.
        depth, quote, cut = 0, False, None
        for i, ch in enumerate(body):
            if ch == '"':
                quote = not quote
            elif not quote and ch == "(":
                depth += 1
            elif not quote and ch == ")":
                depth -= 1
            elif not quote and depth == 0 and ch == ",":
                cut = i
                break
        rules, subs = (body, "") if cut is None else (body[:cut],
                                                      body[cut + 1:])
        sub = dict(_DASH_RISK_SUB_RE.findall(subs))
        try:
            n = int(sub.get("axis", ""))
        except ValueError:
            continue
        row = rows.setdefault(n, {"axis": n, "title": "", "at": None,
                                  "labels": [], "color": "", "size": "",
                                  "tcolor": "", "tsize": "",
                                  "tjust": "", "auto": auto})
        pairs = []
        for m in _DASH_RISK_RULE_RE.finditer(rules):
            try:
                x = float(m.group(1))
            except ValueError:
                continue
            if math.isfinite(x):
                pairs.append((x, m.group(2) if m.group(2) is not None
                              else m.group(3)))
        custom = re.search(r"(?<![a-z])custom(?![a-z(])", subs) is not None
        if custom:
            if pairs:
                row["at"], row["title"] = pairs[0]
            row["tcolor"] = sub.get("labcolor", row["tcolor"])
            row["tsize"] = sub.get("labsize", row["tsize"])
            row["tjust"] = sub.get("labjustification", row["tjust"])
        else:
            if pairs:
                row["labels"] = pairs
            row["color"] = sub.get("labcolor", row["color"])
            row["size"] = sub.get("labsize", row["size"])
    return [rows[n] for n in sorted(rows)]


def _dash_cmd_risk_table(fig, scheme=None):
    """Draw sts graph's risk table under *fig*'s x axis as Stata builds
    it (WP-56 56-05, A-76): each row (``fig._dash_risk_rows``,
    :func:`_dash_cmd_risk_rows`) an x axis of its own under the x axis
    and its title, its line and ticks unseen, its tick labels the row's
    numbers at their times -- so the numbers stay under their times when
    the reader zooms or pans (ruling Q-56.6) -- and the row's title a
    text whose right end is where Stata puts it, left of the plot (at
    the graph's first drawn range), kept there.  The figure's left
    border is made wide enough for the widest title.  The texts'
    size, colour and gaps are the measured ones (``_DASH_RISK_SIZE``),
    risktable()'s own colour and size over them.  Returns the axes
    added ([] for none); a figure with no rows is left as it is."""
    from bokeh.models import Axis, FixedTicker, Label, LinearAxis, LogAxis
    rows = getattr(fig, "_dash_risk_rows", None) or []
    if not rows or getattr(fig, "_dash_risk_axes", None):
        return []
    T = OptionTranslator
    sch = scheme if scheme is not None else getattr(fig, "_dash_scheme",
                                                    None)
    ref = T.size_ref_of(fig)
    base_pt = T.resolve_size(_DASH_RISK_SIZE, "text", 10.0, ref)
    ink = getattr(sch, "tick_label_color", None) or "#000000"
    main = next((m for m in fig.below if isinstance(m, Axis)), None)
    kind = LogAxis if isinstance(main, LogAxis) else LinearAxis
    at = (fig.below.index(main) + 1) if main is not None else 0

    def pt_of(text, dflt):
        try:
            return max(0.0, T.resolve_size(text, "text", dflt, ref)) \
                if str(text or "").strip() else dflt
        except ValueError:
            return dflt

    def colour(text, dflt):
        try:
            return T.parse_color_alpha(text)[0] \
                if str(text or "").strip() else dflt
        except ValueError:
            return dflt

    axes = []
    ticks = sorted({x for r in rows for x, _t in r["labels"]})
    # BokehJS gives a text under the plot a row of its own, its font's
    # height (measured: 17 px at 15 px, twoway's pitch), and draws it at
    # the row's lower edge; an axis after it whose labels stand off by
    # minus that height or more takes no room and draws its numbers that
    # far up.  So the rows' titles come first (a blank for none), each
    # its row's room, then the rows' axes, each standing off up to its
    # own title's row.
    line = []
    for r in rows:
        pt = pt_of(r["size"], base_pt)
        title = str(r["title"] or "")
        tpt = pt_of(r["tsize"], pt) if title.strip() else pt
        tpx = tpt * T.PX_PER_PT
        lab = Label(
            x=0, y=0, x_units="screen", y_units="screen",
            text=title if title.strip() else "\u00a0",
            text_align="right", text_baseline="bottom",
            text_font_size="%.4gpt" % tpt, text_line_height=1.0,
            text_color=colour(r["tcolor"], colour(r["color"], ink)),
            # (The text's descent is under the numbers' line.)
            x_offset=0, y_offset=_DASH_RISK_DESCENT * tpx,
            tags=["dash_risk_title"])
        fig.below.insert(at, lab)
        at += 1
        axes.append(lab)
        line.append(int(round(_DASH_RISK_LINE * tpx)))
        # The title's estimated width and its place on the x axis.
        lab._dash_risk_title = (
            _dash_tw_text_em(title) * tpx if title.strip() else 0.0,
            float(r["at"]) if r["at"] is not None else None)
        # Its justification, as Stata's own short forms spell it, and
        # whether Stata placed it from the drawn widths; a row of numbers
        # (not the table's own title) is one of the block of row titles.
        j = str(r.get("tjust") or "").strip().lower()
        lab._dash_risk_just = (
            "left" if j and "left".startswith(j) else
            "center" if j and ("center".startswith(j)
                               or "centre".startswith(j)) else "right",
            bool(r.get("auto")), bool(r["labels"]))
    for k, r in enumerate(rows):
        labs = dict(r["labels"])
        if not labs:
            continue
        pt = pt_of(r["size"], base_pt)
        ax = kind(
            ticker=FixedTicker(ticks=list(ticks)),
            major_label_overrides={
                (int(x) if float(x).is_integer() else x):
                (labs.get(x) or "\u00a0") for x in ticks},
            axis_line_color=None, major_tick_line_color=None,
            minor_tick_line_color=None, major_tick_in=0, major_tick_out=0,
            major_label_standoff=-sum(line[k:]),
            major_label_text_font_size="%.4gpt" % pt,
            major_label_text_color=colour(r["color"], ink),
            axis_label=None, tags=["dash_risk_row"])
        fig.below.insert(at, ax)
        at += 1
        axes.append(ax)
    fig._dash_risk_axes = axes
    # A row whose numbers a counted curve holds follows the curve (BR-56.8):
    # the row whose texts are the curve's, each curve one row.
    free = list(getattr(fig, "_dash_risk_counted", []))
    for ax in axes:
        texts = getattr(ax, "major_label_overrides", None)
        if not isinstance(texts, dict) or not free:
            continue
        for one in free:
            src, col, at, fail = one
            mine = (src.data.get(col) or [None])[0]
            if mine is not None and len(mine) == len(at) and all(
                    (texts.get(int(x) if float(x).is_integer() else x)
                     or "\u00a0").strip() == str(t).strip()
                    for x, t in zip(at, mine)):
                from bokeh.models import CustomJS
                src.js_on_change("data", CustomJS(
                    args={"src": src, "ax": ax, "col": col, "at": at,
                          "fail": fail}, code=_DASH_CMD_RISK_JS))
                free.remove(one)
                break
    return axes


def _dash_cmd_risk_place(fig, graph_opts=None):
    """Place the risk table's row titles and make room for them
    (:func:`_dash_cmd_risk_table`), once *fig*'s box is known
    (``_dash_nominal_px``).  Stata puts each title's right end at a
    place on the x axis (``xlabel(-2 ...)`` on a range from -1: measured
    9.6 px left of the plot region in a 720-px graph) and widens the
    left of the graph until the widest title is inside the graph
    region's margin (the plot region's left edge 133 px where it is 68
    without the table; 111 px with the titles at 3, inside the range).
    A title justified left or centre with an at() of its own starts or
    is centred there; with none Stata places the row titles in a block
    as wide as the widest of them whose right end is at the place, each
    left-justified or centred in it (measured 14dec2026 on its SVGs: the
    rows' left ends 122 px left of -2 for a 122-px widest title, their
    centres 62 px; the table's own title, a block of one, stays where
    the right-justified one is) -- BUGS.md 11dec2026.
    A place left of the range is kept as that many px left of the plot
    region, so the titles stay when the reader zooms; a place inside the
    range is on the axis, in its units, and moves with the numbers.  The
    plot region's width is estimated from the graph's width less the
    left border asked for and the right side's panels (a legend by
    ``_dash_legend_tracks``).  Nothing without a table."""
    from bokeh.models import Label, Legend
    nom = getattr(fig, "_dash_nominal_px", None)
    labs = [m for m in fig.below if isinstance(m, Label)
            and getattr(m, "_dash_risk_title", None) is not None]
    if not labs or not nom:
        return
    T = OptionTranslator
    unit = T.size_ref_of(fig) / 4.0
    W, H = float(nom[0]) / unit, float(nom[1]) / unit
    rs = min(W, H) / 100.0
    sides = _dash_span_sides(fig)
    try:
        lo, hi = float(fig.x_range.start), float(fig.x_range.end)
    except (TypeError, ValueError, AttributeError):
        lo = hi = float("nan")
    ok = math.isfinite(lo) and math.isfinite(hi) and hi > lo
    right = float(sides[1]) * rs
    for m in list(fig.right or ()):
        if isinstance(m, Legend):
            fs = (T.css_to_pt(m.label_text_font_size) or 0.0) * T.PX_PER_PT
            if m.visible and m.items and fs > 0:
                tr, sp, pw, bw = _dash_legend_tracks(
                    m, fs, _dash_scale_factor(graph_opts or {}) or 1.0)
                mg = m.margin if isinstance(m.margin, (int, float)) else 0
                right += sum(tr) + max(0, len(tr) - 1) * sp + pw + bw \
                    + 2.0 * float(mg)
        else:
            right += _dash_panel_room(m) or 0.0
    room = float(sides[0]) * rs
    need = 0.0
    just = {id(m): getattr(m, "_dash_risk_just", ("right", False, False))
            for m in labs}
    block = max([m._dash_risk_title[0] for m in labs
                 if just[id(m)][1] and just[id(m)][2]] or [0.0])
    for m in labs:
        wide, at = m._dash_risk_title
        how, auto, row = just[id(m)]
        # What the title takes left of its place, and where its anchor
        # is from there.
        if how == "right" or (auto and not row):
            how, ext, shift = "right", wide, 0.0
        elif auto:
            ext = block
            shift = block if how == "left" else block / 2.0
        else:
            ext = 0.0 if how == "left" else wide / 2.0
            shift = 0.0
        share = (lo - at) / (hi - lo) if ok and at is not None else 0.0
        # The plot region's width with this title's room on the left.
        frame = max(1.0, (W - ext - room - right) / (1.0 + share)) \
            if share > -1.0 else 1.0
        gap = share * frame
        m.text_align = how
        if share < 0.0:
            m.x, m.x_units, m.x_offset = at, "data", -shift
        else:
            m.x, m.x_units, m.x_offset = 0, "screen", -(gap + shift)
        if wide > 0:
            need = max(need, ext + gap + room)
    if need > 0:
        cur = float(fig.min_border_left or 0)
        new = int(round(max(cur, need)))
        fig.min_border_left = new
        if new > cur and rs > 0:
            # The titles' text grows with the graph: so does their room,
            # as a share of the graph's short side, through the figure's
            # one size follow (BUGS.md "risk table titles cut in a graph
            # drawn wider than its own size").
            item = getattr(fig, "_dash_gm_item", None) or {}
            _dash_graph_follow(fig, "sides", list(item.get("sides") or []) + [
                ["min_border_left", (new - cur) / rs, int(new - cur)]])


def _dash_cmd_scheme_colours(spec, mapper):
    """*spec* with ``scheme p#`` colours of its stored-points plots
    (those whose options hold ``cm``) written as the page scheme's
    (:func:`_dash_cmd_scheme_colour`), before any pass reads them.  The
    spec is changed in place and returned; never raises."""
    try:
        for g in spec.get("graphs") or ():
            for plot in (g.get("plots") or ()) if isinstance(g, dict) else ():
                o = plot.get("options") if isinstance(plot, dict) else None
                if isinstance(o, dict) and isinstance(o.get("cm"), dict):
                    for k in list(o):
                        if k == "msize":
                            o[k] = _dash_cmd_scheme_size(mapper, o[k])
                        elif k != "cm":
                            o[k] = _dash_cmd_scheme_colour(mapper, o[k])
    except Exception:  # noqa: BLE001 -- a spec of any shape
        pass
    return spec


def _dash_cmd_points_layer(mapper, key, fig, cm, options, color_idx=0,
                           source=None, yvar="", xvar=""):
    """Draw one layer of the command *key* from the points Stata computed
    from a fitted model (WP-55 TR-55.4, M8): twoway's own mapper for the
    layer's type (``cm["base"]``) draws a source of the stored points
    (``_dash_cmd_points_of``; ones that cannot be read draw the layer
    empty, with a note).  Nothing is counted, at the build or on the
    page: each renderer is marked ``_dash_points_frozen`` and
    ``_dash_points_model`` (the figure builder tags the layer with the
    cue's kind "model") and carries no recount config (a layer whose member holds ``fixed`` is
    not marked).  A layer that is
    one point an observation (``_dash_cmd_points_rows``) draws from a
    copy of *source*'s rows with their identities.  The hover rows
    are the layer's names for its columns; a layer of points also lists
    them (``_dash_shape_table``).  A plot written on a date variable
    (*xvar*, *yvar*: ``_dash_cmd_sp_var`` writes it on one when the
    graph's own axis is a date of that unit, as xtline's is) has that
    axis's stored values placed as a literal's are on a date axis
    (``_dash_literal_to_ms``).  Returns what the mapper returned."""
    from bokeh.models import ColumnDataSource
    P = _DASH_RP + "_"
    base = str(cm.get("base", ""))
    pts = _dash_cmd_points_of(cm)
    if pts is not None:
        kinds = getattr(mapper, "date_vars", None) or {}
        for cols, name in ((("x", "x2"), xvar), (("y", "y2"), yvar)):
            kind = kinds.get(name)
            if kind in _STATA_DATE_KINDS:
                pts = dict(pts, **{c: _dash_literal_to_ms(pts[c], kind)
                                   for c in cols if c in pts})
    if pts is None:
        _dash_warn_once(
            ("cmd-points-bad", key, str(cm.get("layer", ""))),
            "dash: %s: the points Stata computed cannot be read; the "
            "layer is drawn empty." % key[2:])
        e = np.asarray([], dtype=float)
        pts = dict({"x": e, "y": e}, **({"y2": e} if "y2" in (
            cm.get("points") if isinstance(cm.get("points"), dict)
            else {}) else {}))
    _mxc = (cm.get("mx") or {}).get("cols") \
        if isinstance(cm.get("mx"), dict) else None
    if isinstance(_mxc, list) and len(_mxc) >= 2 and len(pts["x"]) == 0 \
            and all(isinstance(c, list) for c in _mxc[:2]):
        # A graph matrix holds each series once: the layer's own x and
        # y are its first two.
        pts = dict(pts, **{k: np.asarray(
            [np.nan if v is None else v for v in c], dtype=float)
            for k, c in zip(("x", "y"), _mxc[:2])})
    held = fig.__dict__.setdefault("_dash_cmd_held", {})
    if cm.get("risk"):
        # sts graph's risk table, drawn once the axes are finished.
        fig._dash_risk_rows = _dash_cmd_risk_rows(cm.get("risk"))
    byrow = _dash_cmd_points_rows(mapper, cm, pts, source)
    if byrow is not None:
        ids = byrow.pop(_ROW_ID_COLUMN)
        pts = byrow
    src = held[(key, "points", cm.get("layer"))] = ColumnDataSource(
        dict({P + k: v for k, v in pts.items()},
             **({_ROW_ID_COLUMN: ids} if byrow is not None else {})))
    ycols = [P + c for c in ("y", "y2") if c in pts]
    opts = {k: v for k, v in options.items() if k != "cm"}
    if base in ("rbar", "bar") and isinstance(cm.get("barw"), (int, float)) \
            and not isinstance(cm.get("barw"), bool) and cm["barw"] > 0:
        # The bars are as wide as Stata's plot holds them (a histogram
        # plot's bins: each chain's and each by() panel's own).
        opts["barwidth"] = repr(float(cm["barw"]))
    if "w" in pts and base == "scatter":
        # Stata drew the markers by weight ([aweight=] on a variable of
        # its working data): the stored weights size them as dash
        # scatter's own weight clause does.
        opts["weight"], opts["wexp"] = "aweight", P + "w"
    else:
        opts.pop("weight", None)
        opts.pop("wexp", None)
    # The labels Stata's graph holds for the points (a scatteri's texts:
    # estat aroots, dlabel; varstable, modlabel): the layer's marker
    # labels, at the clock position the graph gives them.
    labs = (cm.get("points") or {}).get("labels") \
        if isinstance(cm.get("points"), dict) else None
    if base in ("scatter", "connected", "pcarrow", "pcbarrow",
                "pcscatter", "pccapsym") and byrow is None \
            and isinstance(labs, list) \
            and len(labs) == len(pts["x"]):
        # (Stata's own mlabel() names a variable of its working data.)
        src.data[P + "lab"] = ["" if v is None else str(v)[:2045]
                               for v in labs]
        opts["mlabel"] = P + "lab"
        try:
            pos = int(cm.get("labpos"))
        except (TypeError, ValueError):
            pos = None
        if pos is not None and 0 <= pos <= 12 \
                and not opts.get("mlabposition"):
            opts["mlabposition"] = str(pos)
        # A clock position a label (biplot: Stata's mlabvposition() names
        # a variable of its working data; the positions are stored).
        vpos = (cm.get("points") or {}).get("labvpos")
        if isinstance(vpos, list) and len(vpos) == len(labs):
            src.data[P + "labpos"] = np.asarray(
                [np.nan if v is None else float(v) for v in vpos],
                dtype=float)
            opts["mlabvposition"] = P + "labpos"
        else:
            opts.pop("mlabvposition", None)
    mx = cm.get("mx")
    if isinstance(mx, dict) and base == "scatter":
        # A graph matrix Stata's own command drew (loadingplot, scoreplot
        # of three or more components; WP-57 TR-57.2.6): dash matrix's
        # drawing on the stored series, each under its label.
        names = []
        for i, col in enumerate(mx.get("cols") or []):
            if not isinstance(col, list) or len(col) != len(pts["x"]):
                continue
            names.append(P + "m%d" % (i + 1))
            src.data[names[-1]] = np.asarray(
                [np.nan if v is None else v for v in col], dtype=float)
        texts = [str(t) for t in mx.get("names") or []]
        was = getattr(mapper, "variable_labels", None)
        mapper.variable_labels = dict(was or {}, **dict(zip(names, texts)))
        try:
            opts["gm"] = dict(cm.get("gm") if isinstance(
                cm.get("gm"), dict) else {}, vars=names)
            out = mapper.map_gmatrix(
                fig, src, names[0] if names else P + "y",
                names[1] if len(names) > 1 else P + "x", opts,
                view=None, color_idx=color_idx)
        finally:
            mapper.variable_labels = was
        for r in fig.renderers:
            if getattr(r, "data_source", None) is src:
                r._dash_points_frozen = True
                r._dash_points_model = True
        return out
    if "x2" in pts:
        # y1 x1 y2 x2, as the paired-coordinate types take them.
        out = getattr(mapper, "map_" + base)(
            fig, src, P + "y", P + "x", P + "y2", P + "x2", opts,
            view=None, color_idx=color_idx)
    else:
        out = getattr(mapper, "map_" + base)(
            fig, src, *ycols, P + "x", opts,
            view=None, color_idx=color_idx)
    rends = [r for r in (out if isinstance(out, (list, tuple)) else [out])
             if r is not None and hasattr(r, "data_source")]
    fields = [(P + c, str(cm.get(c + "name") or c))
              for c in ("y", "y2", "x", "x2") if c in pts]
    for r in rends:
        # ``fixed`` (a ROC graph's reference line): points no filter
        # changes, so the layer is not marked.
        if not cm.get("fixed"):
            r._dash_points_frozen = True
            r._dash_points_model = True
        r._dash_shape_hover = [(t, "@{%s}" % f) for f, t in fields]
    # A picture read from Stata's own (meta forestplot, WP-58): its
    # shapes and texts answer for nothing under the pointer ("quiet");
    # the layer that holds each row's values ("hover": the names and a
    # column of texts each) answers with them.
    hv = cm.get("hover")
    if isinstance(hv, dict) and rends:
        names = [str(t) for t in hv.get("names") or []]
        rows_ = []
        for i, col in enumerate(hv.get("cols") or []):
            if i < len(names) and isinstance(col, list) \
                    and len(col) == len(pts["x"]):
                # (On the source each renderer draws from: a mapper
                # may draw from a copy of the layer's rows.)
                for ds in [src] + [r.data_source for r in rends]:
                    if len(next(iter(ds.data.values()), col)) == len(col):
                        ds.data[P + "h%d" % (i + 1)] = [
                            "" if v is None else str(v) for v in col]
                rows_.append((names[i], "@{%s}" % (P + "h%d" % (i + 1))))
        for r in rends:
            r._dash_shape_hover = rows_
    elif cm.get("quiet"):
        for r in list(rends) + [x for x in fig.renderers if getattr(
                x, "data_source", None) is src]:
            r._dash_shape_hover = None
            r._dash_no_hover = True
    half = next((dict(r._dash_bar_half) for r in rends if isinstance(
        getattr(r, "_dash_bar_half", None), dict)), None)
    if half and rends:
        # A bar's scale runs half a bar past every stored row's x, a row
        # with no value included, as twoway's does (marginsplot,
        # recast(bar)); the stored rows never move.
        rends[0]._dash_rows_hull = {
            "source": src, "view": None, "x": [P + "x"], "y": [],
            "peers": list(rends), "static": True, "half": half}
    if not half and rends and byrow is None:
        # twoway's scale covers every stored row's x, a row with no
        # value included (sts graph, hazard: 101 times, 71 of them with
        # an estimate).
        _x = np.asarray(pts["x"], dtype=float)
        _gone = np.zeros(len(_x), dtype=bool)
        for _c in ("y", "y2"):
            if _c in pts:
                _gone |= ~np.isfinite(np.asarray(pts[_c], dtype=float))
        if bool((np.isfinite(_x) & _gone).any()):
            rends[0]._dash_rows_hull = {
                "source": src, "view": None, "x": [P + "x"], "y": [],
                "peers": list(rends), "static": True}
    if base == "scatter" and rends:
        rends[0]._dash_shape_table = {
            "columns": [f for f, _t in fields],
            "titles": [t for _f, t in fields],
            # The drawn rows: the mapper leaves out a point with a
            # missing value (rocplot's observed points).
            "rows": list(range(len(next(iter(
                rends[0].data_source.data.values()), ()))))}
    return out


_DASH_CMD_AREA_JS = """
const a = src.data[col];
if (!a || !a.length || !Number.isFinite(a[0])) return;
const t = a[0].toFixed(4);
const put = s => String(s).replace(/[0-9]*[.][0-9]+([^0-9]*)$/, t + "$1");
const sides = ["above", "below", "left", "right", "center"];
for (const side of sides) {
    for (const m of (fig[side] || [])) {
        if (where === "note" && Array.isArray(m.tags) && m.tags.includes("dash_textbox")
                && m.tags.includes("note") && /Area under ROC curve = /.test(String(m.text))) {
            m.text = put(m.text);
        }
        if (where === "legend" && Array.isArray(m.items)) {
            let hit = false;
            for (const it of m.items) {
                if (!(it.renderers || []).some(r => rends.includes(r))) continue;
                const old = it.label && it.label.value !== undefined ? it.label.value : it.label;
                if (!/ROC area: /.test(String(old))) continue;
                it.label = {value: put(old)};
                hit = true;
            }
            if (hit) m.change.emit();
        }
    }
}
"""


#: The page's follow of a control chart (WP-57 57-08, D132): when the
#: chart's counted columns change, the second y axis's labels (the
#: limits and the centre, or the centre alone where the limits vary by
#: row), its centre line (the ticker's ``extra``) and the count in the
#: note "# units are out of control." are written again from them.
_DASH_CMD_QC_JS = """
const d = src.data;
const lo = d[P + "lo"] || [], hi = d[P + "hi"] || [], mid = d[P + "mid"] || [], out = d[P + "out"] || [];
const fin = v => typeof v === "number" && Number.isFinite(v);
if (mid.length && fin(mid[0])) {
    for (const ax of axes) {
        const t = ax.ticker;
        const base = (t && t.args && t.args.base) ? t.args.base : t;
        if (!base || !Array.isArray(base.ticks)) continue;
        if (base.ticks.length === 3 && fin(lo[0]) && fin(hi[0])) base.ticks = [lo[0], mid[0], hi[0]];
        else if (base.ticks.length === 1) base.ticks = [mid[0]];
        if (t !== base && t.args && Array.isArray(t.args.extra) && t.args.extra.length === 1) {
            t.args = Object.assign({}, t.args, {extra: [mid[0]]});
        }
        if (t !== base) t.change.emit();
    }
}
const n = out.length ? out[0] : 0;
for (const side of ["above", "below", "left", "right", "center"]) {
    for (const m of (fig[side] || [])) {
        if (Array.isArray(m.tags) && m.tags.includes("dash_textbox") && m.tags.includes("note")
                && /[0-9]+ units? (is|are) out of control[.]/.test(String(m.text))) {
            m.text = String(m.text).replace(/[0-9]+ units? (is|are) out of control[.]/,
                n + (n === 1 ? " unit is" : " units are") + " out of control.");
        }
    }
}
"""


def _dash_cmd_qc_follow(fig, src):
    """Keep a control chart's second axis and note in step with its
    counted columns (``_DASH_CMD_QC_JS``): once a figure and source."""
    from bokeh.models import CustomJS
    done = fig.__dict__.setdefault("_dash_cmd_qc_followed", [])
    if any(s is src for s in done):
        return
    done.append(src)
    axes = [a for a in list(fig.right) + list(fig.left)
            if getattr(a, "y_range_name", "default") != "default"
            and hasattr(a, "ticker")]
    src.js_on_change("data", CustomJS(
        args={"src": src, "fig": fig, "axes": axes, "P": _DASH_RP + "_"},
        code=_DASH_CMD_QC_JS))


#: The page's follow of one risk-table row: the axis's tick texts are
#: written again from the curve's counted column (every row holds the
#: row's texts); a curve with no rows left counts none.
_DASH_CMD_RISK_JS = """
const rows = src.data[col] || [];
const texts = rows.length ? rows[0] : null;
const m = new Map();
for (const t of ax.ticker.ticks) m.set(t, String.fromCharCode(160));
for (let i = 0; i < at.length; i++) {
    m.set(at[i], texts ? String(texts[i]) : (fail[i] ? "(0)" : "0"));
}
ax.major_label_overrides = m;
"""


def _dash_cmd_area_follow(fig, src, rends, col, where):
    """Keep the area a ROC graph writes in step with its curve (WP-55
    A-72): when *src* (the curve's counted columns) changes on the page,
    the last number of *fig*'s note "Area under ROC curve = #" (*where*
    ``note``) or of the legend entry of *rends* "... ROC area: #"
    (``legend``) is written again from the column *col*, to four
    decimals as Stata writes it.  The texts are found on the page, so
    the note and the legend may be made after the layer."""
    from bokeh.models import CustomJS
    src.js_on_change("data", CustomJS(
        args={"src": src, "fig": fig, "rends": list(rends), "col": col,
              "where": where}, code=_DASH_CMD_AREA_JS))


#: The keys of a layer's ``cm`` member that are the renderer's own: every
#: other key is the page function's (its spec).
_DASH_CMD_OWN_KEYS = frozenset((
    "layer", "base", "y", "y2", "x", "yname", "y2name", "xname", "also",
    "vars", "area", "points", "ser", "count", "labpos", "risk", "step",
    "xjit", "follow", "barw", "hover", "quiet"))


def _dash_cmd_held_source(key, fig, source, view, cm):
    """The counted columns of one layer of the command form *key*: the
    page function's source for the layer's ``var`` and ``part`` over
    *source*'s rows (those *view* selects), counted once a figure and
    held on *fig* (``_dash_cmd_held``).  Returns ``(the source, the page
    function's spec, the columns of *source* it reads)``: the spec is
    the member's keys that are not the renderer's own
    (``_DASH_CMD_OWN_KEYS``); the columns are the variable, those the
    member lists under ``also`` and the row ids."""
    from bokeh.models import ColumnDataSource
    var, rid = str(cm.get("var", "")), _ROW_ID_COLUMN
    spec = {k: v for k, v in cm.items() if k not in _DASH_CMD_OWN_KEYS}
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
        # (The function's own columns: a mapper may add others.)
        held[at]._dash_cmd_cols = list(held[at].data)
    return held[at], spec, cols


def _dash_cmd_same_points(got, want, step=False, tol=2e-6, xjit=0.0):
    """Whether two layers are one drawing: *got* and *want* are lists
    of equal-length columns, the x column last (a row with a missing
    value in any is no point).  Points: the same rows, in x's order,
    each number within *tol* (relative above 1).  With *step* (a stairs
    line or band): the same step function -- each row of either has the
    other's values at its x (those of the other's last row at or before
    it), so a row that repeats the step before it changes nothing.
    With *xjit* (cusum: Stata draws each point a random hair right of
    its x, to order equal values): the rows in x's order, equal x's in
    the order given, an x within *xjit* of the x's span."""
    def rows(cols):
        out = []
        for r in zip(cols[-1], *cols[:-1]):
            try:
                r = tuple(float(v) for v in r)
            except (TypeError, ValueError):
                return None
            if all(v == v for v in r):
                out.append(r)
        return sorted(out, key=lambda r: r[0]) if xjit else sorted(out)

    def near(a, b):
        return abs(a - b) <= tol * max(1.0, abs(a), abs(b))

    g, w = rows(got), rows(want)
    if g is None or w is None or bool(g) != bool(w):
        return False
    if xjit:
        span = xjit * (max(r[0] for r in w) - min(r[0] for r in w)) if w \
            else 0.0
        return len(g) == len(w) and all(
            abs(p[0] - q[0]) <= span + tol * max(1.0, abs(q[0]))
            and all(near(a, b) for a, b in zip(p[1:], q[1:]))
            for p, q in zip(g, w))
    if not step:
        return len(g) == len(w) and all(
            near(a, b) for p, q in zip(g, w) for a, b in zip(p, q))
    for one, other in ((g, w), (w, g)):
        k, last = 0, None
        for r in one:
            while k < len(other) and other[k][0] <= r[0] + tol * max(
                    1.0, abs(r[0])):
                last = other[k]
                k += 1
            if last is None or not all(
                    near(a, b) for a, b in zip(r[1:], last[1:])):
                return False
    return True


def _dash_cmd_counted(mapper, key, fig, source, view, cm):
    """A stored layer of the command *key* as a counted one (WP-56
    56-07, D124), or None when it stays Stata's stored points.

    The member holds both: Stata's ``points`` and the page function's
    keys (``count``, ``var``, ``kind`` ...).  A series the page cannot
    read from the data (``ser``: ``{member key: one value an
    observation}`` -- a time-series operator's values, the time index)
    becomes a column of *source*, placed by the rows' places in the data
    (``mapper._dash_row_places``), and the key names it.  The layer is
    counted only when the page function's columns over *source*'s rows
    draw what Stata's points draw (``_dash_cmd_same_points``; marker
    labels too): an option this route reads otherwise than Stata does,
    or a calculation the page does not have, leaves the layer stored
    and marked.  Returns the member without the points."""
    import hashlib
    if source is None or key not in _dash_cmd_page_keys():
        return None
    P = _DASH_RP + "_"
    pts = _dash_cmd_points_of(cm)
    if pts is None:
        return None
    out = {k: v for k, v in cm.items()
           if k not in ("points", "ser", "count")}
    also = str(out.get("also", "")).split()
    ser = cm.get("ser")
    if isinstance(ser, dict):
        places, n = getattr(mapper, "_dash_row_places", None) or ({}, -1)
        rid = source.data.get(_ROW_ID_COLUMN)
        if rid is None:
            return None
        at = [places.get(int(r), -1) for r in rid]
        for role, vals in ser.items():
            if not isinstance(vals, list) or len(vals) != n:
                return None
            name = P + "ser_" + hashlib.md5(
                repr(vals).encode("utf-8")).hexdigest()[:12]
            if name not in source.data:
                source.data[name] = np.asarray(
                    [np.nan if not 0 <= a < n or vals[a] is None
                     else vals[a] for a in at], dtype=float)
            # The page's own rows hold it too, for the filter's recount.
            add = getattr(mapper, "_dash_page_column", None)
            if callable(add):
                add(name, [np.nan if v is None else v for v in vals])
            out[role] = name
            also.append(name)
    out["also"] = " ".join(dict.fromkeys(also))
    if any(c not in source.data
           for c in [str(out.get("var", ""))] + also):
        return None
    # (A band the page function writes as stairs is compared as the
    # rows it is counted from.)
    plain = dict(out)
    if plain.pop("stairs", None):
        plain["part"] = str(out.get("part", "")) + "-rows"
    try:
        src, _spec, _cols = _dash_cmd_held_source(
            key, fig, source, view, plain)
    except Exception:
        return None
    names = [c for c in ("y", "y2", "x") if out.get(c)]
    if any(P + str(out[c]) not in src.data for c in names) \
            or [c for c in ("y", "y2", "x") if c in pts] != names:
        return None
    got = [list(src.data[P + str(out[c])]) for c in names]
    want = [list(pts[c]) for c in names]
    if out.get("lab"):
        labs = (cm.get("points") or {}).get("labels")
        mine = src.data.get(P + str(out["lab"]))
        if not isinstance(labs, list) or mine is None \
                or len(labs) != len(want[0]):
            return None
        # (A label is a number here: sts graph's at-risk count.)
        def num(v):
            try:
                return float(v)
            except (TypeError, ValueError):
                return float("nan")
        got.insert(0, [num(v) for v in mine])
        want.insert(0, [num(v) for v in labs])
    try:
        xjit = float(out.get("xjit") or 0.0)
    except (TypeError, ValueError):
        xjit = 0.0
    if not _dash_cmd_same_points(got, want, step=bool(out.get("step")),
                                 xjit=xjit):
        return None
    return out


def _dash_cmd_derived(data, names):
    """The columns of a counted layer's source that the type's mapper
    added beside the page function's own (*names*) -- a dropline's
    base, a band's outline -- each as the page writes it again after a
    recount: ``{column: ["col", the function's column it copies] or
    ["value", the one number it holds]}``.  A column that is neither is
    left out (the page then leaves it)."""
    own = {}
    for c in names:
        try:
            own[c] = np.asarray(data[c], dtype=float)
        except (KeyError, TypeError, ValueError):
            pass
    out = {}
    for c, v in data.items():
        if c in names or c == _ROW_ID_COLUMN:
            continue
        try:
            a = np.asarray(v, dtype=float)
        except (TypeError, ValueError):
            continue
        same = next((k for k, w in own.items() if w.shape == a.shape
                     and np.array_equal(w, a, equal_nan=True)), None)
        if same is not None and a.size:
            out[str(c)] = ["col", same]
        elif a.size and np.all(a == a[0]):
            out[str(c)] = ["value", float(a[0])]
    return out


def _dash_cmd_page_keys():
    """The command keys the page script has a function for (its
    ``DASH_CMD`` table), read once from the script."""
    keys = _dash_cmd_page_keys.__dict__.get("keys")
    if keys is None:
        m = re.search(r"const DASH_CMD = \{([^}]*)\}", _FILTER_JS)
        keys = frozenset(
            p.split(":")[0].strip() for p in (m.group(1) if m else "")
            .split(",") if ":" in p)
        _dash_cmd_page_keys.keys = keys
    return keys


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
    if "points" in cm:
        # A layer Stata computed that the page can count again (D124):
        # counted when the page's numbers are Stata's, kept otherwise.
        counted = (_dash_cmd_counted(mapper, key, fig, source, view, cm)
                   if cm.get("count") else None)
        if counted is None:
            return _dash_cmd_points_layer(mapper, key, fig, cm, options,
                                          color_idx, source, yvar, xvar)
        cm = counted
        var = str(cm.get("var", ""))
    if var not in source.data:
        raise ValueError("dash: the layer's rows hold no variable " + var)
    P = _DASH_RP + "_"
    rid = _ROW_ID_COLUMN
    # The page function's spec: the member's own keys (a part, a range,
    # a weight ...), each a text; its columns: the variable, those the
    # member lists under ``also``, and the row ids.
    src, spec, cols = _dash_cmd_held_source(key, fig, source, view, cm)
    fn = getattr(mapper, "map_" + base)
    # A range type (``y2``: a band's upper column) is drawn from three.
    ycols = [P + str(cm.get(c, "")) for c in ("y", "y2") if cm.get(c)]
    opts = {k: v for k, v in options.items() if k != "cm"}
    if cm.get("lab"):
        # The layer's marker labels are a counted column (sts graph's
        # at-risk numbers), at the clock position Stata's graph holds.
        opts["mlabel"] = P + str(cm["lab"])
        try:
            pos = int(cm.get("labpos"))
        except (TypeError, ValueError):
            pos = None
        if pos is not None and 0 <= pos <= 12 \
                and not opts.get("mlabposition"):
            opts["mlabposition"] = str(pos)
    if cm.get("risk"):
        # sts graph's risk table, drawn once the axes are finished.
        fig._dash_risk_rows = _dash_cmd_risk_rows(cm.get("risk"))
    if cm.get("stairs"):
        # The page function wrote the steps' corners: straight lines.
        opts.pop("connect", None)
    out = fn(fig, src, *ycols, P + str(cm.get("x", "")), opts,
             view=None, color_idx=color_idx)
    rends = [r for r in (out if isinstance(out, (list, tuple)) else [out])
             if r is not None and hasattr(r, "data_source")]
    if isinstance(cm.get("rt"), list) and not cm.get("y2") and rends:
        # A curve whose columns hold its row of the risk table (the
        # source the page counts again: the renderer's own).
        fig.__dict__.setdefault("_dash_risk_counted", []).append(
            (rends[0].data_source, P + "risk", [r[0] for r in cm["rt"]],
             [bool(r[1]) for r in cm["rt"]]))
    rows = GlyphMapper._agg_member_ids(source, view)
    for r in rends:
        r._dash_agg_source = r.data_source
        r._dash_agg_config = {"type": "cmd", "key": key, "spec": spec,
                              "cols": cols}
        derive = _dash_cmd_derived(r.data_source.data, getattr(
            src, "_dash_cmd_cols", list(src.data)))
        if derive:
            r._dash_agg_config["derive"] = derive
        r._dash_agg_rows = rows
    fields = [(P + str(cm.get(c, "")), str(cm.get(c + "name") or c))
              for c in ("y", "y2", "x") if cm.get(c)]
    for r in rends:
        r._dash_shape_hover = [(t, "@{%s}" % f) for f, t in fields]
    if cm.get("area") in ("note", "legend") and rends:
        _dash_cmd_area_follow(fig, src, rends, P + "area", cm["area"])
    if cm.get("follow") == "qc" and rends:
        fig.__dict__.setdefault("_dash_cmd_qc_src", []).append(src)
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
