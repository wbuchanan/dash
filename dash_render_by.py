"""dash_render_by.py -- a part of dash's renderer: by(): panels, their titles, axes and keys.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations
# WP-41 BY-18: the internal by() word style(combine) expands to (never
# syntax: dash.ado refuses it as twoway does), built on the reserved prefix.
_DASH_BY_COMBINE_WORD = _DASH_RP + "_combine"


def _dash_by_value_missing(val) -> bool:
    """Whether one by() value is missing, as twoway decides it (WP-30
    P1.15a).

    bygraph_g.class:103-106 marks out the by() variables with ``markout
    ..., strok`` unless ``missing`` is given, so a string value ``""`` is
    missing as a numeric ``.`` is (probes a17-a20: ``by(s)`` draws no panel
    for ``s == ""``, ``by(e, missing)`` with every ``e`` empty draws one
    panel titled ``(missing)``, and ``by(e)`` is ``nothing to graph``).  A
    string of blanks is not missing, as Stata's ``missing()`` says.  Never
    raises: a value that is not a scalar is not missing.
    """
    if isinstance(val, str):
        return val == ""
    try:
        return bool(pd.isna(val))
    except (TypeError, ValueError):
        return False


def _dash_by_nonmissing(df, by_vars):
    """The rows of *df* in which no variable of *by_vars* is missing in
    :func:`_dash_by_value_missing`'s sense -- the rows ``markout ...,
    strok`` keeps (bygraph_g.class:103-106; probes a17-a20).

    ``dropna`` kept a string ``""``, so dash drew it as an untitled panel
    and counted it in the Total panel.  Vectorised: linear in rows times
    variables.  A variable not in *df* is skipped.
    """
    keep = pd.Series(True, index=df.index)
    for v in by_vars:
        if v not in df.columns:
            continue
        col = df[v]
        keep &= col.notna()
        if not pd.api.types.is_numeric_dtype(col):
            keep &= ~col.astype(object).eq("")
    return df[keep]


def _dash_by_groups(work_df, by_vars, by_missing, limit, where=""):
    """``[(key, frame)]`` for the by() groups of *work_df*, at most *limit*.

    Both render modes group through here.  ``by(id)`` built one figure per
    value -- 29 s and 1,000 figures on 1,000 groups -- and the loop copied
    every group before anything could stop it; this counts the groups
    first and stops after the first *limit* in sort order.
    """
    key = by_vars[0] if len(by_vars) == 1 else list(by_vars)
    # by(, missing) draws one panel per extended missing value, .a and .b
    # apart and after ".", as twoway does (WP-31 G1): a by() variable with
    # a code column is grouped on (value, code), and a coded group's key
    # is its code's text, ".a".
    coded = [v for v in by_vars if by_missing
             and _DASH_CODE_PREFIX + str(v) in work_df.columns]
    if coded:
        work_df = work_df.copy()
        keys = []
        for v in by_vars:
            keys.append(v)
            if v in coded:
                cc = _DASH_CODE_PREFIX + "_by_" + str(v)
                work_df[cc] = work_df[_DASH_CODE_PREFIX + str(v)].where(
                    work_df[v].isna(), "").fillna("")
                keys.append(cc)
        key = keys
    gb = work_df.groupby(key, sort=True, dropna=False)
    n_groups = int(gb.ngroups)
    if n_groups > limit:
        shown = _dash_display(" ".join(by_vars))
        at = f" on graph {_dash_display(str(where))!r}" if where else ""
        _dash_warn_once(
            ("limit", "by_groups", str(where), shown),
            f"dash: by({shown}){at} has {n_groups:,} groups, more than the "
            f"{limit:,} one graph draws; the first {limit:,} in sort order "
            f"are drawn. {_dash_limit_hint('by_groups', 'draw more', start=True)}.",
            stacklevel=3)
    out = []
    for gkey, gdf in gb:
        if coded:
            parts, it = [], iter(gkey)
            for v in by_vars:
                val = next(it)
                if v in coded:
                    code = next(it)
                    if code:
                        val = "." + str(code)
                parts.append(val)
            gkey = parts[0] if len(by_vars) == 1 else tuple(parts)
            gdf = gdf.drop(columns=[c for c in gdf.columns if str(c)
                                    .startswith(_DASH_CODE_PREFIX + "_by_")])
        vals = (gkey,) if len(by_vars) == 1 else gkey
        if not by_missing and any(_dash_by_value_missing(v) for v in vals):
            continue
        out.append((gkey, gdf))
        if len(out) >= limit:
            break
    return out


def _dash_by_panel_dropped(gdf, frame, plots, masks=None, where=""):
    """True when twoway leaves the by() panel *gdf* out of the graph.

    twoway draws a by() graph panel by panel, plot by plot, and a panel in
    which a plot cannot be drawn is left out -- no scatter, no axes, no
    subtitle -- while the others are drawn, rc 0 (bygraph_g.class RunGraph
    keeps no graph whose plot failed).  Measured 24sep2026 with the console
    binary, `(scatter mpg weight) (<type> mpg weight if ...), by(foreign)':

    * lpoly and lpolyci with one observation in the panel's sample, or
      none, leave it out in silence;
    * lfit and lfitci with exactly one leave it out after "(note:  regress
      could not fit model)" and "insufficient observations", which are
      given here, as twoway prints them, in the words of dash's notes;
    * kdensity with exactly one leaves it out in silence.

    Every other type draws the panel (fpfit, fpfitci, mspline and mband on
    none are refused by dash.ado, r(198), as twoway refuses them).  The
    first plot, in order, that leaves the panel out decides.  The sample is
    the panel's rows the plot's own qualifier selects -- its qualifier
    column when dash.ado wrote one, its text otherwise, applied to the
    whole *frame* so an ``in`` range counts rows of the data -- whose
    plotted variables are not missing and whose weight is above zero.  dash
    drew every panel.  Both render modes call this; the served app copies
    it by source.

    Args:
        gdf:    The panel's rows (a slice of *frame*, by index).
        frame:  The dataset the qualifiers select from.
        plots:  The graph's plot dicts, in order.
        masks:  The qualifier columns' masks, or None.
        where:  The graph's name, for the notes.

    Returns:
        True to leave the panel out.
    """
    rules = {"lpoly": "0", "lpolyci": "0", "lfit": "1n", "lfitci": "1n",
             "kdensity": "1"}
    for pi, plot in enumerate(plots or [], 1):
        if not isinstance(plot, dict):
            continue
        pt = str(plot.get("type", "") or "").lower()
        rule = rules.get(pt)
        if rule is None:
            continue
        if pt == "kdensity":
            names = [str(plot.get("var") or plot.get("yvar") or "")]
        else:
            names = [str(plot.get("yvar") or ""), str(plot.get("xvar") or "")]
        if not all(n and n in frame.columns for n in names):
            continue
        rows = gdf.index
        p_if = str(plot.get("if_expr") or "").strip()
        p_in = str(plot.get("in_expr") or "").strip()
        try:
            qual = _dash_qual_mask(plot, masks)
        except ValueError:
            qual = None
        if qual is not None or p_if or p_in:
            with warnings.catch_warnings():
                # A qualifier the layer cannot apply is named when the
                # layer is drawn; the count only needs its rows.
                warnings.simplefilter("ignore")
                sel = _dash_qualified_frame(frame, p_if, p_in, qual=qual,
                                            copy=False)
            rows = rows.intersection(sel.index)
        ok = np.ones(len(rows), dtype=bool)
        for n in names:
            ok &= ~np.isnan(_dash_float_values(frame.loc[rows, n]))
        _wt, wexp = _dash_weight_spec(plot.get("options") or {})
        if _wt is not None and wexp in frame.columns:
            w = _dash_float_values(frame.loc[rows, wexp])
            with np.errstate(invalid="ignore"):
                ok &= ~np.isnan(w) & (w > 0)
        n_obs = int(ok.sum())
        if rule == "0" and n_obs <= 1:
            return True
        if rule.startswith("1") and n_obs == 1:
            if rule == "1n":
                at = f"graph {where!r} plot {pi}" if where else f"plot {pi}"
                warnings.warn(
                    f"dash: {at} ({pt}): (note:  regress could not fit "
                    f"model)", UserWarning, stacklevel=2)
                warnings.warn(f"dash: {at} ({pt}): insufficient "
                              f"observations", UserWarning, stacklevel=2)
            return True
    return False


def _dash_by_contour_zranges(gdf, frame, plots, masks=None, date_vars=None):
    """``{pi: [lo, hi]}`` (pi from 0): the z range of each contour or
    contourline plot of *plots* over the by() panel *gdf* (WP-41 BY-28).

    twoway reads one z axis under by(): every panel is cut at the cuts
    of the first panel (measured, by_contour_truth.json), so the builds
    call this on the first drawn panel.  The plot's rows are the panel's
    rows its own qualifier keeps, read as :func:`_dash_by_panel_dropped`
    reads them; their range is :func:`_dash_contour_zrange_of`'s.  A plot
    with no such row is left out.  Both render modes call it; the served
    app copies it by source.
    """
    out = {}
    for pi, plot in enumerate(plots or []):
        if not isinstance(plot, dict) or str(
                plot.get("type", "") or "").lower() not in _DASH_CONTOUR_TYPES:
            continue
        rows = gdf.index
        p_if = str(plot.get("if_expr") or "").strip()
        p_in = str(plot.get("in_expr") or "").strip()
        try:
            qual = _dash_qual_mask(plot, masks)
        except ValueError:
            qual = None
        if qual is not None or p_if or p_in:
            with warnings.catch_warnings():
                # A qualifier the layer cannot apply is named when the
                # layer is drawn; the range only needs its rows.
                warnings.simplefilter("ignore")
                sel = _dash_qualified_frame(frame, p_if, p_in, qual=qual,
                                            copy=False)
            rows = rows.intersection(sel.index)
        r = _dash_contour_zrange_of(frame.loc[rows], plot, date_vars)
        if r is not None:
            out[pi] = r
    return out


def _dash_by_contour_gen_cuts(plots):
    """``{pi: [c, ...]}`` (pi from 0): Stata's cuts of each gridded by()
    contour layer of *plots* (WP-41 BY-28, D-41-01.e) -- the ``cuts`` of
    the first entry of its ``contour_gen`` object's ``panels`` whose grid
    holds a non-empty list of finite numbers, else the ``total`` grid's,
    sorted.  twoway__contour_gen cut every panel at the first panel's
    cuts, so a panel of the layer that dash fits is cut at these too.  A
    plot with none is left out.  Never raises and never notes (the one
    note on a malformed object is :func:`_dash_contour_gen_of`'s).  Both
    render modes call it; the served app copies it by source.
    """
    def _cuts(grid):
        c = grid.get("cuts") if isinstance(grid, dict) else None
        if not isinstance(c, list) or not c or not all(
                isinstance(v, (int, float)) and not isinstance(v, bool)
                and math.isfinite(v) for v in c):
            return None
        return sorted(float(v) for v in c)

    out = {}
    for pi, plot in enumerate(plots or []):
        if not isinstance(plot, dict) or str(
                plot.get("type", "") or "").lower() not in _DASH_CONTOUR_TYPES:
            continue
        o = plot.get("options")
        cg = o.get("contour_gen") if isinstance(o, dict) else None
        if not isinstance(cg, dict) or not isinstance(cg.get("panels"), list):
            continue
        got = None
        for e in cg["panels"]:
            got = _cuts(e.get("grid")) if isinstance(e, dict) else None
            if got is not None:
                break
        if got is None:
            got = _cuts(cg.get("total"))
        if got is not None:
            out[pi] = got
    return out


def _dash_by_zrange_spec(g, zranges, panel_idx, name, zcuts=None):
    """The graph *g* as by() panel *panel_idx* (from 0) cuts its contour
    layers (WP-41 BY-28): a copy of *g* whose plot ``pi`` (each key of
    *zranges*, :func:`_dash_by_contour_zranges` of the first panel)
    carries in a copied options dict ``_dash_by_zrange`` (the first
    panel's z range), ``_dash_by_zshare`` (``"<name>|<pi>"``, the layer's
    panels), ``_dash_by_zpanel`` (*panel_idx*) and, when *zcuts* holds
    ``pi`` (:func:`_dash_by_contour_gen_cuts`), ``_dash_by_zcuts``.  *g*
    itself when *zranges* is empty.  Both render modes call it; the served
    app copies it by source.
    """
    if not isinstance(g, dict) or not zranges:
        return g
    zcuts = zcuts or {}
    new = []
    for pi, p in enumerate(g.get("plots") or []):
        if pi in zranges and isinstance(p, dict):
            p = dict(p)
            o = dict(p.get("options") or {})
            o["_dash_by_zrange"] = [float(v) for v in zranges[pi]]
            o["_dash_by_zshare"] = "%s|%d" % (name, pi)
            o["_dash_by_zpanel"] = int(panel_idx)
            if pi in zcuts:
                o["_dash_by_zcuts"] = list(zcuts[pi])
            p["options"] = o
        new.append(p)
    out = dict(g)
    out["plots"] = new
    return out


def _dash_by_first_zranges(aggs, frame_of):
    """``{zshare: [lo, hi]}``: after a filter move, the kept z range of
    each by() contour layer's first panel that keeps rows (WP-41 BY-28).

    *aggs*: the served app's ``{key: agg}`` redraw registrations; an agg
    with a ``zshare`` is a by() panel of a contour layer, its ``zpanel``
    the panel's place and its ``redraw.zrange(frame)`` the range of its
    qualified rows (:func:`_dash_contour_zrange_of`).  *frame_of(key)*:
    the agg's kept frame.  Per zshare the range of the lowest zpanel with
    a range, as twoway cuts every panel at its first drawn panel's: the
    page's ``dash_contour_zfirst_of``, in one call.  The served app copies
    it by source.
    """
    entries = []
    for key, agg in (aggs or {}).items():
        share = agg.get("zshare") if isinstance(agg, dict) else None
        if not share:
            continue
        zr = getattr(agg.get("redraw"), "zrange", None)
        if zr is None:
            continue
        entries.append({"zshare": str(share),
                        "zpanel": int(agg.get("zpanel") or 0),
                        "r": zr(frame_of(key))})
    return _dash_js("dash_contour_zfirst_of", entries) if entries else {}


def _dash_by_notes(g, panel=None, after=False):
    """Print a by() graph's parse-time notes again where twoway prints them.

    D80 batch 8 (note_repeat_truth.json repeat, order): twoway prints every
    note of a graph once each by() panel, a Total panel included (once in
    all when the if keeps one by() group), and by()'s own sub-options'
    notes once, after the panels.  dash.ado prints the notes it reads while it parses --
    connect(), recast(), the label layout without labels, a legend()'s
    ring() and position(), a title's position() and orientation() -- for
    the first panel and writes their texts, in its order, to the graph's
    ``repeat_notes``; it writes by()'s own legend() keys' to ``by_notes``
    and prints none of them.  With *panel* a later panel's index (1, 2,
    ...; the served app's panel name ends ``__by__<index>``) the
    ``repeat_notes`` are raised, before that panel's own notes, so each
    panel prints the first panel's lines in the first panel's order; with
    *after* the ``by_notes``, once.  Through :func:`_dash_warn_once`, which
    numbers each copy so the note channel prints it.  Reads no module-level
    name but that function, so the served app carries a copy."""
    if not isinstance(g, dict):
        return
    if after:
        notes = g.get("by_notes")
    else:
        try:
            k = int(panel)
        except (TypeError, ValueError):
            return
        notes = g.get("repeat_notes") if k >= 1 else None
    if not isinstance(notes, list):
        return
    # D80 batch 18: a later panel's copies come first among its notes
    # (key 0), held or not (_dash_note_hold).
    _prev = getattr(_DASH_NOTE_PLACE, "order", None)
    _DASH_NOTE_PLACE.order = (0.0, 0.0, 0.0, 0.0, 0.0)
    try:
        for j, text in enumerate(notes):
            _dash_warn_once(("dash_by_notes", bool(after), j),
                            "dash: %s" % text)
    finally:
        _DASH_NOTE_PLACE.order = _prev


#: Injection patterns a by() VARIABLE LIST may not carry.  One copy: the
#: saved renderer and the generated app each used to hold their own.  It was
#: held to the whole by() string, so a title() inside by() -- user text,
#: where a compound quote's backtick, a dollar sign or a backslash is
#: ordinary -- emptied the variable list and both modes drew one panel
#: without a word (BUGS.md, measured 24sep2026; twoway draws the panels).
_DASH_UNSAFE_BY = re.compile(
    r'[;`$\\]|import\s|__|\beval\b|\bexec\b|\bopen\b'
    r'|\bgetattr\b|\bsetattr\b|\bhasattr\b|\bdelattr\b'
)

#: The by() sub-options dash implements, with the abbreviations Stata's
#: by_option grammar allows for them (c:ols, miss:ing, tot:al --
#: bygraph_g.class reads TOTal; total alone was read, so by(g, tot) drew no
#: Total panel where twoway draws one: test_parser.cscript P1A-84).
_DASH_BY_SUPPORTED = {
    "cols": ("c", "co", "col", "cols"),
    "missing": ("miss", "missi", "missin", "missing"),
    "total": ("tot", "tota", "total"),
    # twoway's rescale sub-options (bygraph_g.class:268-269: NORescale
    # Rescale NOXRescale NOYRescale XRescale YRescale), every spelling from
    # the minimum to the full name (WP-29 P0.2).
    "rescale": ('r', 're', 'res', 'resc', 'resca', 'rescal', 'rescale'),
    "norescale": ('nor', 'nore', 'nores', 'noresc', 'noresca', 'norescal', 'norescale'),
    "xrescale": ('xr', 'xre', 'xres', 'xresc', 'xresca', 'xrescal', 'xrescale'),
    "yrescale": ('yr', 'yre', 'yres', 'yresc', 'yresca', 'yrescal', 'yrescale'),
    "noxrescale": ('noxr', 'noxre', 'noxres', 'noxresc', 'noxresca', 'noxrescal', 'noxrescale'),
    "noyrescale": ('noyr', 'noyre', 'noyres', 'noyresc', 'noyresca', 'noyrescal', 'noyrescale'),
}

#: The keys of _DASH_BY_SUPPORTED that are rescale words, taken bare.
_DASH_BY_RESCALE_KEYS = ("rescale", "norescale", "xrescale", "yrescale",
                         "noxrescale", "noyrescale")

#: by()'s axis, title, edge-label and legend words (WP-30 P1.15c): each
#: key to every spelling from twoway's minimum to the full name, lower
#: case, transcribed from bygraph_g.class parse_settings :266-283
#: (IXaxes IYaxes IXLabels IYLabels IXTicks IYTicks IXTitles IYTitles
#: XTitles YTitles EDGElabel INDividual ILEGends and their NO forms) with
#: syntax's first-declared rule: ``ixt`` and ``ixti`` are ixticks, which
#: parse_settings declares before ixtitles, and ixtitles starts at
#: ``ixtit`` (measured: by_chrome_truth.json ``abbrev``).
_DASH_BY_AXES_SPELLINGS = {
    'ixaxes': ('ix', 'ixa', 'ixax', 'ixaxe', 'ixaxes'),
    'iyaxes': ('iy', 'iya', 'iyax', 'iyaxe', 'iyaxes'),
    'ixlabels': ('ixl', 'ixla', 'ixlab', 'ixlabe', 'ixlabel', 'ixlabels'),
    'iylabels': ('iyl', 'iyla', 'iylab', 'iylabe', 'iylabel', 'iylabels'),
    'ixticks': ('ixt', 'ixti', 'ixtic', 'ixtick', 'ixticks'),
    'iyticks': ('iyt', 'iyti', 'iytic', 'iytick', 'iyticks'),
    'ixtitles': ('ixtit', 'ixtitl', 'ixtitle', 'ixtitles'),
    'iytitles': ('iytit', 'iytitl', 'iytitle', 'iytitles'),
    'xtitles': ('xt', 'xti', 'xtit', 'xtitl', 'xtitle', 'xtitles'),
    'ytitles': ('yt', 'yti', 'ytit', 'ytitl', 'ytitle', 'ytitles'),
    'edgelabel': ('edge', 'edgel', 'edgela', 'edgelab', 'edgelabe',
                  'edgelabel'),
    'individual': ('ind', 'indi', 'indiv', 'indivi', 'individ', 'individu',
                   'individua', 'individual'),
    'ilegends': ('ileg', 'ilege', 'ilegen', 'ilegend', 'ilegends'),
    'noixaxes': ('noix', 'noixa', 'noixax', 'noixaxe', 'noixaxes'),
    'noiyaxes': ('noiy', 'noiya', 'noiyax', 'noiyaxe', 'noiyaxes'),
    'noixlabels': ('noixl', 'noixla', 'noixlab', 'noixlabe', 'noixlabel',
                   'noixlabels'),
    'noiylabels': ('noiyl', 'noiyla', 'noiylab', 'noiylabe', 'noiylabel',
                   'noiylabels'),
    'noixticks': ('noixt', 'noixti', 'noixtic', 'noixtick', 'noixticks'),
    'noiyticks': ('noiyt', 'noiyti', 'noiytic', 'noiytick', 'noiyticks'),
    'noixtitles': ('noixtit', 'noixtitl', 'noixtitle', 'noixtitles'),
    'noiytitles': ('noiytit', 'noiytitl', 'noiytitle', 'noiytitles'),
    'noxtitles': ('noxt', 'noxti', 'noxtit', 'noxtitl', 'noxtitle',
                  'noxtitles'),
    'noytitles': ('noyt', 'noyti', 'noytit', 'noytitl', 'noytitle',
                  'noytitles'),
    'noedgelabel': ('noedge', 'noedgel', 'noedgela', 'noedgelab',
                    'noedgelabe', 'noedgelabel'),
    'noindividual': ('noind', 'noindi', 'noindiv', 'noindivi', 'noindivid',
                     'noindividu', 'noindividua', 'noindividual'),
}

#: The by() style flag each word of ``_DASH_BY_AXES_SPELLINGS`` sets (its
#: ``no`` form clears it), as parse_settings' ``_set_xor`` calls name them.
_DASH_BY_AXES_FLAG = {
    "ixaxes": "indiv_xaxes", "iyaxes": "indiv_yaxes",
    "ixlabels": "indiv_xlabels", "iylabels": "indiv_ylabels",
    "ixticks": "indiv_xticks", "iyticks": "indiv_yticks",
    "ixtitles": "indiv_xtitles", "iytitles": "indiv_ytitles",
    "xtitles": "outer_xtitles", "ytitles": "outer_ytitles",
    "edgelabel": "edgelabel", "individual": "indiv_as_whole",
    "ilegends": "indiv_legends",
}

#: s2color's by() style flags (scheme-s2color.scheme:2191-2210), the
#: default of each ``yesno by_<flag>`` key SchemeParser reads.
_DASH_BY_FLAG_DEFAULTS = {
    "edgelabel": True, "outer_xaxes": True, "outer_yaxes": True,
    "outer_xtitles": True, "outer_ytitles": True,
    "indiv_xaxes": False, "indiv_yaxes": False,
    "indiv_xlabels": True, "indiv_ylabels": True,
    "indiv_xticks": True, "indiv_yticks": True,
    "indiv_xtitles": False, "indiv_ytitles": False,
    "indiv_as_whole": False,
}

#: twoway's whole by() grammar (WP-30 P1.15b, D-48g): name -> (minimum,
#: takes_args, stage, repeat_ok), in declaration order, transcribed from
#: bygraph_g.class parse_make :74-81 (stage 1), parse_settings :266-285
#: (stage 2) and the readers parse_make calls after them, :224-229
#: (stage 3: _fr_area_parse_and_log for graphregion() and plotregion(),
#: graph_g.class parse_and_log_titles :282-301, parse_and_log_spacers
#: :340-345 and bgcolor()).  A word is a spelling of a row when it is,
#: case-sensitively, at least the minimum and a prefix of the name, and
#: takes parentheses exactly when the row does; where two rows share a
#: spelling (``ixt``: IXTicks, IXTitles) the first declared wins, as
#: ``syntax`` does.  ``repeat_ok`` is 1 for the rows whose reader loops,
#: measured (by_grid_truth.json ``refusals``: title(), t1title(),
#: graphregion() and bgcolor() given twice are drawn; legend(),
#: clegend(), spacers() and every stage 1 and 2 word are refused).
#: dash_parse.mata's ``_dash_by_grammar()`` is its twin
#: (test_by_grid.py::TestTheGrammar::test_python_equals_mata).
_DASH_BY_GRAMMAR = {
    "total": ("tot", 0, 1, 0), "missing": ("miss", 0, 1, 0),
    "rows": ("r", 1, 1, 0), "colfirst": ("colf", 0, 1, 0),
    "cols": ("c", 1, 1, 0), "scale": ("scale", 1, 1, 0),
    "iscale": ("iscale", 1, 1, 0), "legend": ("leg", 1, 1, 0),
    "legloc": ("legloc", 1, 1, 0), "plegend": ("pleg", 1, 1, 0),
    "plegloc": ("plegloc", 1, 1, 0), "clegend": ("cleg", 1, 1, 0),
    "clegloc": ("clegloc", 1, 1, 0),
    "compact": ("com", 0, 2, 0), "style": ("style", 1, 2, 0),
    "norescale": ("nor", 0, 2, 0), "rescale": ("r", 0, 2, 0),
    "noxrescale": ("noxr", 0, 2, 0), "noyrescale": ("noyr", 0, 2, 0),
    "xrescale": ("xr", 0, 2, 0), "yrescale": ("yr", 0, 2, 0),
    "holes": ("hol", 1, 2, 0),
    "noedgelabel": ("noedge", 0, 2, 0), "edgelabel": ("edge", 0, 2, 0),
    "noixaxes": ("noix", 0, 2, 0), "noiyaxes": ("noiy", 0, 2, 0),
    "ixaxes": ("ix", 0, 2, 0), "iyaxes": ("iy", 0, 2, 0),
    "noxtitles": ("noxt", 0, 2, 0), "xtitles": ("xt", 0, 2, 0),
    "noytitles": ("noyt", 0, 2, 0), "ytitles": ("yt", 0, 2, 0),
    "noixlabels": ("noixl", 0, 2, 0), "noiylabels": ("noiyl", 0, 2, 0),
    "ixlabels": ("ixl", 0, 2, 0), "iylabels": ("iyl", 0, 2, 0),
    "noixticks": ("noixt", 0, 2, 0), "noiyticks": ("noiyt", 0, 2, 0),
    "ixticks": ("ixt", 0, 2, 0), "iyticks": ("iyt", 0, 2, 0),
    "noixtitles": ("noixt", 0, 2, 0), "noiytitles": ("noiyt", 0, 2, 0),
    "ixtitles": ("ixt", 0, 2, 0), "iytitles": ("iyt", 0, 2, 0),
    "noindividual": ("noind", 0, 2, 0), "individual": ("ind", 0, 2, 0),
    "ilegends": ("ileg", 0, 2, 0), "imargin": ("im", 1, 2, 0),
    "noshrink": ("noshr", 0, 2, 0), "noishrink": ("noishr", 0, 2, 0),
    "nooverallshrink": ("nooverallshr", 0, 2, 0),
    "shrink": ("shr", 0, 2, 0), "ishrink": ("ishr", 0, 2, 0),
    "overallshrink": ("overallshr", 0, 2, 0),
    "subtitleformat": ("subtitleformat", 1, 2, 0),
    "graphregion": ("graphr", 1, 3, 1), "plotregion": ("plotr", 1, 3, 1),
    "r1title": ("r1", 1, 3, 1), "r2title": ("r2", 1, 3, 1),
    "l1title": ("l1", 1, 3, 1), "l2title": ("l2", 1, 3, 1),
    "t1title": ("t1", 1, 3, 1), "t2title": ("t2", 1, 3, 1),
    "b1title": ("b1", 1, 3, 1), "b2title": ("b2", 1, 3, 1),
    "note": ("note", 1, 3, 1), "caption": ("cap", 1, 3, 1),
    "subtitle": ("sub", 1, 3, 1), "title": ("t", 1, 3, 1),
    "spacers": ("space", 1, 3, 0), "bgcolor": ("bgc", 1, 3, 1),
}


def _dash_by_word(tok):
    """``(row name or None, name as typed, has parentheses, argument)`` of
    one by() sub-option token under ``_DASH_BY_GRAMMAR`` (WP-30 P1.15b):
    case-sensitive, the first declared row of which the word is a
    spelling.  Never raises; linear in the token."""
    tok = str(tok)
    paren = "(" in tok
    typed = tok.split("(", 1)[0].strip()
    arg = ""
    if paren:
        arg = tok[tok.index("(") + 1:]
        arg = arg[:-1] if arg.endswith(")") else arg
    table = getattr(_dash_by_word, "_table", None)
    if table is None:
        # {(spelling, takes parentheses): row}, the first declared row
        # of each spelling kept; built once.
        table = {}
        for row, (mn, takes, _stage, _rep) in _DASH_BY_GRAMMAR.items():
            for k in range(len(mn), len(row) + 1):
                table.setdefault((row[:k], bool(takes)), row)
        _dash_by_word._table = table
    return table.get((typed, paren)), typed, paren, arg

#: by()'s text sub-options and every spelling twoway takes (WP-30 P1.15a),
#: matched case-sensitively: probes a06 (ti, sub, cap), a14 (``t("X")`` is
#: accepted by twoway and draws nothing, so it is not a spelling here), a15
#: (``no("X")`` is refused: note has no shorter form) and a12 (``TITLE()``
#: is refused, r(198), and stays named until by()'s refusals land).
_DASH_BY_TEXT_SPELLINGS = {
    "title": ("ti", "tit", "titl", "title"),
    "subtitle": ("sub", "subt", "subti", "subtit", "subtitl", "subtitle"),
    "note": ("note",),
    "caption": ("cap", "capt", "capti", "captio", "caption"),
    # WP-41 BY-12: the eight edge titles, each from the grammar's shortest
    # spelling to the full word, drawn by _dash_by_chrome (t1, t2, b2) and
    # _dash_by_side (l1, b1, l2, r1, r2).
    "l1title": ("l1", "l1t", "l1ti", "l1tit", "l1titl", "l1title"),
    "l2title": ("l2", "l2t", "l2ti", "l2tit", "l2titl", "l2title"),
    "r1title": ("r1", "r1t", "r1ti", "r1tit", "r1titl", "r1title"),
    "r2title": ("r2", "r2t", "r2ti", "r2tit", "r2titl", "r2title"),
    "t1title": ("t1", "t1t", "t1ti", "t1tit", "t1titl", "t1title"),
    "t2title": ("t2", "t2t", "t2ti", "t2tit", "t2titl", "t2title"),
    "b1title": ("b1", "b1t", "b1ti", "b1tit", "b1titl", "b1title"),
    "b2title": ("b2", "b2t", "b2ti", "b2tit", "b2titl", "b2title"),
}


def _dash_by_tokens(subopts, *, top_quotes=False):
    """Split a by() sub-option string into its options.

    ``rows(2) title("By origin") compact`` is three options, not five words:
    a parenthesised argument may hold spaces and quotes.  Splitting on
    whitespace alone is how ``holes(1 3)`` would be reported as two.

    Inside an argument a string is read as Stata reads one: ``"..."``, or
    the compound ```"..."'``, which nests.  A single quote is a character,
    not a quote -- this read it as one, so an apostrophe took every
    sub-option after it into its token: ``by(foreign, title(Bob's cars)
    cols(2))`` lost cols(2), and an unimplemented sub-option after one, in
    legend() or any option split here, was dropped without a word.  One
    pass over the text, whatever quotes and parentheses it holds or leaves
    open.

    *top_quotes* reads a string outside parentheses as one word too: a
    colour list's ``"68 1 84"`` is one colour, as twoway reads it (WP-42
    CV-17: colorlist() and ccolors() were split into ``"68``, ``1``,
    ``84"``).
    """
    text = str(subopts)
    out, buf, depth = [], [], 0
    simple = False          # inside "..."
    compound = 0            # how deep inside `"..."'
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        two = text[i:i + 2]
        if compound:
            if two in ('`"', '"\''):
                compound += 1 if two == '`"' else -1
                buf.append(two)
                i += 2
            else:
                buf.append(ch)
                i += 1
            continue
        if simple:
            buf.append(ch)
            simple = ch != '"'
            i += 1
            continue
        if (depth or top_quotes) and two == '`"':
            compound = 1
            buf.append(two)
            i += 2
            continue
        if (depth or top_quotes) and ch == '"':
            simple = True
            buf.append(ch)
            i += 1
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if ch.isspace() and depth == 0:
            if buf:
                out.append("".join(buf))
                buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    if buf:
        out.append("".join(buf))
    return out


def _dash_parse_by(by_raw, warn=True):
    """Parse ``by(varlist [, subopts])`` the same way in both render modes.

    Returns ``(varlist, by_cols, by_total, by_missing, unsupported)``.  The
    varlist is "" when the string carries an injection pattern, and callers
    treat an empty varlist as "no faceting", which is what both renderers
    did with their own copies of the check.

    Stata's by() takes some thirty sub-options; dash implements cols(),
    total, missing, the rescale words, rows(), holes(), colfirst,
    compact, style(compact), iscale() and imargin() (laid out by
    ``_dash_layout_cell``, WP-30 P1.15b), drawn by ``_dash_by_chrome``
    (WP-30 P1.15a), title(), subtitle(), note() and caption(), and, drawn
    by ``_dash_by_side`` (WP-30 P1.15c), the i*/noi* axis and title
    words, edgelabel, individual, ilegends, legend() and clegend(), and
    (WP-31 D10) graphregion(), plotregion(), subtitleformat() and the
    shrink words noshrink, noishrink, nooverallshrink and ishrink, each
    in twoway's lower-case spellings (``_DASH_BY_GRAMMAR``).  The
    rest used to be matched by nothing and discarded by everything --
    ``by(foreign, rows(2) compact)`` faceted as though the user had typed
    ``by(foreign)``, and nothing said so.  They are named here, once, in
    one warning, because a sub-option that is not implemented must be
    NAMED rather than silently dropped (ROADMAP BR-11.2).  Implementing
    them is other work.

    ``warn=False`` parses without reporting.  The saved renderer parses a
    graph's by() twice -- once to group the frame and once, in the layout,
    for its cols(#) -- and reported the same sub-options twice per render.
    The grouping parse reports; the layout parse does not.

    Only the variable list -- the text before the first comma, which no
    variable name contains -- is held to ``_DASH_UNSAFE_BY`` and must be
    Stata names.  The sub-options are the user's text: a title() there may
    hold anything, and is named below as not implemented, as typed.  A
    variable list that is refused is said to be refused (never echoed:
    it is what failed the check), and the graph is drawn without panels.
    """
    by_raw = (by_raw or "").strip()
    if not by_raw:
        return "", 0, False, False, []
    varlist_part, _, subopts = by_raw.partition(",")
    varlist = varlist_part.strip()
    names = varlist.split()
    if (not names or _DASH_UNSAFE_BY.search(varlist)
            or not all(_dash_is_stata_name(v) for v in names)):
        if warn:
            warnings.warn(
                "dash: by() variable list is not a list of variable names;"
                " the graph is drawn without panels.",
                UserWarning, stacklevel=2,
            )
        return "", 0, False, False, []
    varlist = " ".join(names)
    by_cols, by_total, by_missing = 0, False, False
    unsupported = []
    for tok in _dash_by_tokens(subopts.strip()):
        # Case-sensitive (WP-30 P1.15b): twoway refuses YRESCALE and
        # TOTAL, so a capitalised word is no spelling and is named.
        name = tok.split("(", 1)[0].strip()
        arg = tok[len(name) + 1:-1] if "(" in tok and tok.endswith(")") else ""
        _row = _dash_by_word(tok)[0]
        if tok == _DASH_BY_COMBINE_WORD:
            # WP-41 BY-18: style(combine)'s regions (_dash_bystyle_route).
            pass
        elif _row in ("rows", "colfirst", "holes", "compact", "iscale",
                      "imargin") or (_row == "style" and arg.strip() in
                                     ("compact", "default")):
            # laid out by `_dash_layout_cell` (WP-30 P1.15b).
            pass
        elif name in _DASH_BY_SUPPORTED["cols"] and "(" in tok:
            try:
                by_cols = int(arg.strip())
            except ValueError:
                unsupported.append(tok)
        elif name in _DASH_BY_SUPPORTED["total"] and "(" not in tok:
            by_total = True
        elif name in _DASH_BY_SUPPORTED["missing"] and "(" not in tok:
            by_missing = True
        elif "(" not in tok and any(name in _DASH_BY_SUPPORTED[k]
                                    for k in _DASH_BY_RESCALE_KEYS):
            # yrescale, xrescale, rescale and their no forms: honoured by
            # _dash_by_rescale (WP-29 P0.2), never named.
            pass
        elif _dash_by_text_key(tok) is not None:
            # title(), subtitle(), note(), caption(): drawn by
            # _dash_by_chrome (WP-30 P1.15a).
            pass
        elif (_row in _DASH_BY_AXES_SPELLINGS and "(" not in tok) or (
                _row in ("legend", "clegend", "legloc", "clegloc",
                         "plegend", "plegloc") and "(" in tok):
            # The i*/no* axis and title words, edgelabel, individual,
            # ilegends, legend() and clegend(): drawn by `_dash_by_side`
            # (WP-30 P1.15c); legloc(), clegloc(), plegend() and
            # plegloc() too (WP-41 BY-13, BY-14).
            pass
        elif (_row in ("graphregion", "plotregion", "subtitleformat")
              and "(" in tok) or (
                _row in ("noshrink", "noishrink", "nooverallshrink",
                         "ishrink", "shrink", "overallshrink")
                and "(" not in tok):
            # WP-31 D10: by()'s regions are drawn on the array
            # (_dash_by_apply_regions, which names their margin()),
            # subtitleformat() formats the panel labels
            # (_dash_by_subtitle_format), and these four shrink words
            # change nothing twoway draws under any shipped scheme
            # (measured: by_remainder_truth.json shrink_*); shrink and
            # overallshrink draw the contents smaller (WP-31 D10b,
            # _dash_by_shrink_factor).
            pass
        elif name == "style" and arg.strip() == "altleg":
            # style(altleg) draws as style(default) (WP-31 D10b, measured:
            # bystyle_altleg).
            pass
        elif name == "style" and arg.strip() in ("rescale", "combine"):
            # style(rescale|combine): written as the options they draw by
            # _dash_bystyle_route (WP-31 D10c) before the graph is drawn;
            # a direct parse still draws their separate scales
            # (_dash_by_rescale), in silence.
            pass
        elif name == "style" and "(" in tok and arg.strip() and \
                arg.strip() not in _DASH_BYSTYLE_SHIPPED:
            # WP-49 LT-25: a bystyle twoway has no bygraphstyle-<name>
            # .style for gets its note (lt25 by_style_foo) and is drawn as
            # the default.
            if warn:
                _dash_style_note("by(style)", arg.strip(), "",
                                 cls="bygraphstyle")
        elif _row == "bgcolor" and "(" in tok:
            # WP-41 BY-7: the by() grid's background
            # (_dash_by_array_styles), under every shipped scheme covered
            # by the cells' own fill, as twoway's graph region covers its
            # canvas.
            pass
        elif _row == "scale" and "(" in tok and \
                _dash_by_scale_arg(arg) is not None:
            # WP-41 BY-2: a positive number scales the whole by() graph
            # (_dash_by_scale_mult); anything else is named.
            pass
        elif _row == "scale" and "(" in tok and arg.strip() and \
                not _DASH_SUBOPT_REAL_RE.fullmatch(arg.strip().lstrip("*")):
            # WP-49 LT-25: a word twoway's numstyle does not read gets its
            # two notes, the word and then the default 1 (lt25
            # by_scale_abc); the graph is drawn at scale 1.
            if warn:
                _dash_style_note("by(scale)", arg.strip(), "", cls="numstyle")
                _dash_style_note("by(scale)#", "1", "", cls="numstyle")
        elif _dash_silent_subopt("by", _row or tok):
            # WP-49 basic:PT-12: twoway draws the same picture with it
            # (spacers()) and prints no note.
            pass
        else:
            unsupported.append(tok)
    if unsupported and warn:
        # Names ONLY what was dropped.  Naming the three that work beside
        # them read as though those had been dropped too.
        warnings.warn(
            "dash: by() sub-option(s) not implemented and ignored: "
            + " ".join(unsupported),
            UserWarning, stacklevel=2,
        )
    return varlist, by_cols, by_total, by_missing, unsupported


#: WP-49 LT-25: the bystyles Stata ships a bygraphstyle-<name>.style for;
#: any other name twoway notes, "named style <name> not found in class
#: bygraphstyle", and draws as default.
_DASH_BYSTYLE_SHIPPED = frozenset({"altleg", "combine", "compact", "default",
                                   "econ", "rescale", "stata7"})


#: WP-31 D10c: the bystyles whose bygraphstyle-<name>.style twoway draws
#: exactly as by() words plus graph options (bystyle_truth.json: the
#: exported SVGs are line for line the same, s2color).  combine's graph
#: regions do not reduce to options and stay named.
_DASH_BYSTYLE_EXPAND = {
    "econ": ((), {"subtitle": ", margin(small)",
                  "plotregion": "color(edkbg) margin(t=5)"}, ""),
    "stata7": (("edgelabel", "ixaxes", "iyaxes", "imargin(small)"),
               {"ylabel": "#2, labsize(small)",
                "xlabel": "#2, labsize(small)",
                "xmtick": "##4, style(major_horiz_nolabel)",
                "ymtick": "##4, style(major_vert_nolabel)",
                "subtitle": ", nobox size(small) position(11)",
                "plotregion": "style(none)"}, ""),
    "rescale": (("rescale", "individual", "imargin(medsmall)"),
                {"subtitle": ", box astextbox blstyle(foreground)",
                 "ylabel": "#3", "xlabel": "#3"}, ""),
    # WP-41 BY-4: compact (bygraphstyle-compact.style:39) zeroes the
    # spacing and edge labels and draws the plot region and the label box
    # in the foreground line.
    "compact": (("compact",), {"subtitle": ", box astextbox "
                                           "blstyle(foreground)",
                               "plotregion": "lstyle(foreground)"}, ""),
    # combine (bystyle_truth.json: 600 SVG lines differ from these): its
    # words and its unboxed labels, and its regions (WP-41 BY-18): the
    # internal word __dash_combine (never syntax: dash.ado refuses it as
    # twoway does) lays the panels in graph combine's regions
    # (_DASH_BY_COMBINE_INSET_RS, _DASH_BY_COMBINE_PANEL_MARGIN_RS).
    "combine": (("rescale", "individual", "ixtitle", "iytitle",
                 "imargin(medsmall)", _DASH_BY_COMBINE_WORD),
                {"subtitle": ", nobox"}, ""),
}

#: WP-41 BY-18: graph combine's regions under by(, style(combine)),
#: measured (by_layout_truth.json Y10, stcolor 5400 x 3240, 32.4 units a
#: relative unit): the array 2.2 units in from the graph (71.21), each
#: panel's graph region 1.76 units outside its plot region on the side no
#: axis takes (57.04), the panels' regions touching.
_DASH_BY_COMBINE_INSET_RS = 2.2
_DASH_BY_COMBINE_PANEL_MARGIN_RS = 1.76


def _dash_by_is_combine(by_raw):
    """Whether a routed by() string holds style(combine)'s internal word
    ``__dash_combine`` (WP-41 BY-18, :data:`_DASH_BYSTYLE_EXPAND`)."""
    _v, comma, subs = str(by_raw or "").partition(",")
    return bool(comma) and _DASH_BY_COMBINE_WORD in _dash_by_tokens(subs.strip())


def _dash_bystyle_rescale_words(words, toks):
    """*words* (a style's expansion) with its ``rescale`` narrowed to the
    axes no word of *toks* (the by() sub-options) keeps shared:
    ``noxrescale``/``noyrescale`` drop one axis, ``norescale`` both
    (``_DASH_BY_SUPPORTED``'s spellings).  twoway reads the style's
    rescale as the default an explicit no-word overrides (measured
    18oct2026: ``style(rescale) noyrescale`` shares y)."""
    if "rescale" not in words:
        return tuple(words)
    kept = {"x", "y"}
    for tok in toks:
        name = tok.split("(", 1)[0].strip().lower()
        if name in _DASH_BY_SUPPORTED["norescale"]:
            kept.clear()
        elif name in _DASH_BY_SUPPORTED["noxrescale"]:
            kept.discard("x")
        elif name in _DASH_BY_SUPPORTED["noyrescale"]:
            kept.discard("y")
    with_ = ("rescale",) if kept == {"x", "y"} else tuple(
        d + "rescale" for d in ("x", "y") if d in kept)
    out = []
    for w in words:
        out.extend(with_ if w == "rescale" else (w,))
    return tuple(out)


def _dash_by_is_compact(tok):
    """Whether by() sub-option *tok* (no parentheses) is a spelling of
    ``compact`` (the grammar's ``com`` minimum, ``_DASH_BY_GRAMMAR``)."""
    name = str(tok or "").strip()
    return len(name) >= 3 and "compact".startswith(name)


def _dash_bystyle_route(spec):
    """The spec with each graph's ``by(..., style(econ|stata7|rescale))``
    written as the by() words and graph options it draws as (WP-31 D10c,
    ``_DASH_BYSTYLE_EXPAND``): the style() word is replaced by the words,
    and each option is added where the graph does not give it itself (its
    own wins).  Any other style, and a spec that is not one, unchanged.
    Both renderers call it before the spec is drawn or embedded; never
    raises."""
    try:
        graphs = spec.get("graphs") if isinstance(spec, dict) else None
        if not isinstance(graphs, list):
            return spec
        for g in graphs:
            if not isinstance(g, dict):
                continue
            go = g.get("graph_options")
            if not isinstance(go, dict):
                continue
            by = go.get("by")
            if not isinstance(by, str) or "," not in by:
                continue
            head, _c, subs = by.partition(",")
            toks = _dash_by_tokens(subs.strip())
            hit = None
            for i, tok in enumerate(toks):
                if tok.split("(", 1)[0].strip() == "style" and "(" in tok:
                    arg = tok[tok.index("(") + 1:]
                    arg = (arg[:-1] if arg.endswith(")") else arg).strip()
                    hit = (i, arg)
                    break
            # WP-41 BY-4: twoway reads compact only without another
            # style() (bygraph_g.class:291-293): beside one it is dropped;
            # alone it is style(compact).
            bare = [i for i, tok in enumerate(toks) if "(" not in tok
                    and _dash_by_is_compact(tok)]
            if hit is not None and hit[1] != "compact" and bare:
                toks = [t for i, t in enumerate(toks) if i not in bare]
                hit = (hit[0] - sum(1 for i in bare if i < hit[0]), hit[1])
                if hit[1] not in _DASH_BYSTYLE_EXPAND:
                    new_by = head.rstrip() + ", " + " ".join(toks)
                    for t in [go] + ([g["options"]] if isinstance(
                            g.get("options"), dict) else []):
                        t["by"] = new_by
                    continue
            elif hit is None and bare:
                hit = (bare[0], "compact")
                toks = [t for i, t in enumerate(toks)
                        if i == bare[0] or i not in bare]
            if hit is None or hit[1] not in _DASH_BYSTYLE_EXPAND:
                continue
            words, opts, left = _DASH_BYSTYLE_EXPAND[hit[1]]
            if left:
                _dash_warn_once(("bystyle", hit[1]),
                                "dash: by() sub-option style(%s): %s"
                                % (hit[1], left))
            # The style's rescale is its default: a no-word the user gives
            # beside it still keeps that axis shared, as twoway draws
            # style(rescale) noyrescale (WP-32; the word rescale would beat
            # it in _dash_by_rescale).
            words = _dash_bystyle_rescale_words(words, toks)
            rest = toks[:hit[0]] + list(words) + toks[hit[0] + 1:]
            new_by = head.rstrip() + ((", " + " ".join(rest)) if rest else "")
            targets = [go] + ([g["options"]] if isinstance(
                g.get("options"), dict) else [])
            for t in targets:
                t["by"] = new_by
                for k, v in opts.items():
                    if not str(t.get(k, "") or "").strip():
                        t[k] = v
        return spec
    except Exception:   # noqa: BLE001 -- the spec is drawn either way
        return spec


def _dash_by_rescale(by_raw):
    """The letters (``"x"``, ``"y"``) a by() graph draws on each panel's own
    scale, as twoway decides them (bygraph_g.class:292-385, WP-29 P0.2).

    ``rescale`` rescales both axes and, failing it, ``norescale`` neither;
    ``xrescale``/``yrescale`` and ``noxrescale``/``noyrescale`` decide one
    axis, a yes winning over a no; with neither, the last ``style()``
    decides -- exactly ``style(rescale)`` or ``style(combine)`` rescales
    both, any other style (``style(resc)``, ``style(compact)``) neither.
    ``compact`` never matters.  Only the text after the first comma is
    read, through the quote-aware ``_dash_by_tokens``, so ``title("yrescale")``
    is text; a word in capitals is read as its lower-case spelling (twoway
    refuses it; a by() validation item).  Never raises on any input and is
    linear.  Returns a frozenset.
    """
    try:
        text = by_raw if isinstance(by_raw, str) else str(by_raw)
    except Exception:  # noqa: BLE001 -- any object at all
        return frozenset()
    _, comma, subs = text.partition(",")
    if not comma:
        return frozenset()
    yes, no, base = set(), set(), False
    for tok in _dash_by_tokens(subs.strip()):
        name = tok.split("(", 1)[0].strip().lower()
        if "(" in tok:
            if name == "style":
                arg = tok[tok.index("(") + 1:]
                arg = arg[:-1] if arg.endswith(")") else arg
                base = arg.strip() in ("rescale", "combine")
            continue
        if name in _DASH_BY_SUPPORTED["rescale"]:
            yes |= {"x", "y"}
        elif name in _DASH_BY_SUPPORTED["norescale"]:
            no |= {"x", "y"}
        elif name in _DASH_BY_SUPPORTED["xrescale"]:
            yes.add("x")
        elif name in _DASH_BY_SUPPORTED["yrescale"]:
            yes.add("y")
        elif name in _DASH_BY_SUPPORTED["noxrescale"]:
            no.add("x")
        elif name in _DASH_BY_SUPPORTED["noyrescale"]:
            no.add("y")
    return frozenset(d for d in ("x", "y")
                     if d in yes or (d not in no and base))


def _dash_by_grid_options(by_raw):
    """The grid sub-options of a by() string (WP-30 P1.15b, TR-48.7):
    ``{"rows", "cols", "holes", "colfirst", "compact", "style", "iscale",
    "imargin"}``, each the FIRST copy as twoway's ``syntax`` reads it,
    case-sensitive through ``_DASH_BY_GRAMMAR``.  ``rows``/``cols`` are a
    positive integer or 0, ``holes`` a tuple of distinct positive
    integers (``_dash_expand_numlist``, at most 300); anything else is
    dropped silently -- dash.ado refused it in twoway's words.  Never
    raises; linear in the text."""
    out = {"rows": 0, "cols": 0, "holes": (), "colfirst": False,
           "compact": False, "style": "", "iscale": "", "imargin": "",
           "combine": False}
    try:
        text = by_raw if isinstance(by_raw, str) else str(by_raw or "")
    except Exception:  # noqa: BLE001 -- any object at all
        return out
    _, comma, subs = text.partition(",")
    if not comma:
        return out
    # WP-41 BY-18: style(combine)'s regions (_dash_by_spacing).
    out["combine"] = _dash_by_is_combine(text)
    # WP-54 54-11: a panel grid (graph combine's own picture).
    out["grid"] = text.partition(",")[0].strip() == _DASH_RP + "_panel"
    seen = set()
    for tok in _dash_by_tokens(subs.strip()):
        row, _typed, _paren, arg = _dash_by_word(tok)
        if row is None or row in seen:
            continue
        seen.add(row)
        if row in ("rows", "cols"):
            a = arg.strip()
            out[row] = (min(int(a), 10 ** 9)
                        if re.fullmatch(r"[0-9]{1,40}", a) else 0)
        elif row == "holes":
            vals, too_many, bad = _dash_expand_numlist(arg.split(),
                                                       limit=300)
            if not too_many and not bad:
                keep = []
                for v in vals:
                    if math.isfinite(v) and v >= 1 and v == int(v) \
                            and int(v) not in keep:
                        keep.append(int(v))
                out["holes"] = tuple(keep)
        elif row in ("colfirst", "compact"):
            out[row] = True
        elif row in ("style", "iscale", "imargin"):
            out[row] = arg.strip()
    return out


def _dash_by_positions(n_panels, opts, legend_at=0, clegend_at=0,
                       limit=None):
    """twoway's by() placement (WP-30 P1.15b, TR-48.8): a port of
    bygraph_g.class ``full_n``, ``set_rows_cols`` and ``set_placement``
    (:794-908).  ``full_n`` is the panels plus the distinct holes plus
    the legend holes; ``cols(#)`` sets the rows to 1 + int((full_n-1)/#),
    ``rows(#)`` the reverse, else cols = int(sqrt(full_n)) + (frac > .01);
    cells are filled from the top left, along the rows (``colfirst``:
    down the columns), a hole's index skipped.

    Returns ``(cells, rows, cols, extra)``: ``cells[i]`` is panel i's
    ``(row_from_top, col)``, 0-based, in twoway's logical grid;
    ``extra["full_n"]`` is full_n, ``extra["legend"]``/``["clegend"]``
    their cells (for S53) and ``extra["drawn"]`` ``(cells, rows, cols)``
    with the rows and columns that hold nothing removed -- twoway draws
    no empty row or column (by_grid_truth.json: ``holes(1 2 3)`` draws
    as ``by(rep78)``, ``cols(5)`` of two panels as ``by(foreign)``).
    ``rows``/``cols`` are bounded at *limit* (the by_groups ceiling).
    Pure; linear in full_n."""
    if limit is None:
        limit = _DASH_LIMITS["by_groups"][1]
    n_p = max(0, int(n_panels or 0))
    opts = opts or {}
    holes = set(int(h) for h in (opts.get("holes") or ()))
    n = n_p + len(holes) + (legend_at > 0) + (clegend_at > 0)
    n = max(1, n)
    set_cols = min(max(0, int(opts.get("cols") or 0)), int(limit))
    set_rows = min(max(0, int(opts.get("rows") or 0)), int(limit))
    if set_cols:
        cols = set_cols
        rows = 1 + (n - 1) // cols
    elif set_rows:
        rows = set_rows
        cols = 1 + (n - 1) // rows
    else:
        r = math.sqrt(n)
        cols = int(r) + ((r - int(r)) > .01)
        rows = 1 + (n - 1) // cols
    colfirst = bool(opts.get("colfirst"))
    cells, extra = [], {"full_n": n}
    r, c, j = rows, 1, 0
    for i in range(1, n + 1):
        if i not in holes:
            if i == legend_at:
                extra["legend"] = (rows - r, c - 1)
            elif i == clegend_at:
                extra["clegend"] = (rows - r, c - 1)
            else:
                j += 1
                if j <= n_p:
                    cells.append((rows - r, c - 1))
        if not colfirst:
            c += 1
            if c > cols:
                c, r = 1, r - 1
        else:
            r -= 1
            if r == 0:
                r, c = rows, c + 1
    used = list(cells) + [extra[k] for k in ("legend", "clegend")
                          if k in extra]
    rmap = {v: k for k, v in enumerate(sorted({p[0] for p in used}))}
    cmap = {v: k for k, v in enumerate(sorted({p[1] for p in used}))}
    extra["drawn"] = ([(rmap[a], cmap[b]) for a, b in cells],
                      max(1, len(rmap)), max(1, len(cmap)))
    return cells, rows, cols, extra


def _dash_by_hole_ats(go, has_colour_key):
    """``(legend_at, clegend_at)``: the grid holes by()'s keys reserve
    (WP-41 BY-3, D-41-04.a), read from the merged legend() and clegend()
    copies of graph options *go*'s by() (``_dash_by_axes_options``).

    twoway's SetLegend and SetClegend set legend_hole/clegend_hole from
    ``at()`` whether or not the key is drawn (bygraph_g.class :612-618,
    :670-676; by_chrome_truth.json K01-K03): a legend hole whenever at()
    is given (every graph has a legend object), a colour-key hole only
    when the graph has a colour key (*has_colour_key*; K04 makes none);
    neither under ``ilegends``, where both exit.  The first ``at(#)``
    copy wins, as twoway reads it (measured: ``legend(at(1) at(3))`` is
    hole 1).  Pure; never raises."""
    by = (go or {}).get("by") if isinstance(go, dict) else None
    try:
        opts = _dash_by_axes_options(by)
    except Exception:  # noqa: BLE001 -- no holes
        return 0, 0
    if (opts.get("flags") or {}).get("indiv_legends"):
        return 0, 0
    ats = []
    for key in ("legend", "clegend"):
        at = 0
        for tok in _dash_by_tokens(str(opts.get(key) or "")):
            m = re.fullmatch(r"at\(\s*([0-9]{1,9})\s*\)", tok.strip())
            if m:
                at = int(m.group(1))
                break
        ats.append(at)
    return ats[0], (ats[1] if has_colour_key else 0)


#: Each shipped scheme's ``margin by_indiv`` (WP-30 P1.15b, D-48e), read
#: through its #include chain by scripts/extract_by_grid_truth.do
#: (by_grid_truth.json ``by_indiv``).  No dash scheme file carries the
#: key yet (S53 adds it), so ``SchemeParser.by_indiv_margin`` reads the
#: scheme's own key first and this table only when it is missing.
_DASH_BY_INDIV_MARGIN = {
    "economist": "medium", "meta": "small", "s1color": "small",
    "s1manual": "small", "s1mono": "small", "s1rcolor": "small",
    "s2color": "small", "s2color8": "small", "s2gcolor": "small",
    "s2gmanual": "small", "s2manual": "small", "s2mono": "small", "sj":
    "small", "stcolor": "allsides-ms", "stcolor_alt": "allsides-ms",
    "stcolor_meta": "allsides-ms", "stcolor_mv": "allsides-ms",
    "stcoloralias": "allsides-ms", "stgcolor": "allsides-ms",
    "stgcolor_alt": "allsides-ms", "stgcolor_meta": "allsides-ms",
    "stgcolor_mv": "allsides-ms", "stmono1": "allsides-ms", "stmono2":
    "allsides-ms", "stsj": "small", "sttrans": "small"
}


def _dash_by_size_mult(by_raw, full_n):
    """The multiplier twoway draws a by() panel's text, markers and lines
    at (WP-30 P1.15b, TR-48.9): f(k), k = ceil(sqrt(full_n)), section
    21's gmetric curve (``_DASH_BY_GMETRIC``: 1, .85, .8, .6, .48, .4,
    2.4/k; by_grid_truth.json ``sizes``: two panels .85, ten .60);
    ``iscale(#)`` is #, ``iscale(*#)`` f times #, unreadable text f (dash
    noted it).  Bounded to [0, 10000]; silent; never raises."""
    try:
        k = max(1, math.ceil(math.sqrt(max(1, int(full_n)))))
    except (TypeError, ValueError, OverflowError):
        k = 1
    k1, b1, b2 = _DASH_BY_GMETRIC
    f = 1.0 - (k - 1.0) / k * b1
    if k > k1:
        f -= (b2 - b1) * (k - k1) / k
    f = max(0.0, f)
    raw = _dash_by_grid_options(by_raw)["iscale"]
    num = r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]{1,4})?"
    m = re.fullmatch(r"\s*(\*)?\s*(" + num + r")\s*", raw or "")
    if m:
        try:
            v = float(m.group(2))
        except (ValueError, OverflowError):
            v = None
        if v is not None and math.isfinite(v):
            f = f * v if m.group(1) else v
    # WP-31 D10b: shrink and overallshrink draw the contents smaller.
    f *= _dash_by_shrink_factor(by_raw)
    # WP-41 BY-2: by(, scale(#)) scales the whole by() graph.
    f *= _dash_by_scale_mult(by_raw)
    return max(0.0, min(10000.0, f))


#: The share of a by() graph's height each of by()'s own texts takes from
#: the panels under shrink/overallshrink (WP-31 D10b), measured under
#: s2color (by_remainder_truth.json shrink_*): the panels keep 0.894 of it
#: with no text; the note takes 0.0393, a title 0.0600, a subtitle 0.0475,
#: a caption 0.0466 and each further line of any of them 0.047.
_DASH_BY_SHRINK_SHARES = {"base": 0.894, "note": 0.0393, "title": 0.0600,
                          "subtitle": 0.0475, "caption": 0.0466,
                          "line": 0.047}


def _dash_by_shrink_factor(by_raw):
    """The factor twoway draws a by() graph's panel contents at under
    ``shrink`` or ``overallshrink`` (WP-31 D10b), 1.0 without either: the
    panels' share of the graph once by()'s own title(), subtitle(),
    note() and caption() lines are set aside (``_DASH_BY_SHRINK_SHARES``;
    the note counts unless ``note("")``).  A no-word does not undo a
    yes-word (measured: shrink noshrink shrinks).  Never raises."""
    try:
        text = by_raw if isinstance(by_raw, str) else str(by_raw or "")
    except Exception:  # noqa: BLE001
        return 1.0
    _, comma, subs = text.partition(",")
    if not comma:
        return 1.0
    shrink, lines = False, {}
    for tok in _dash_by_tokens(subs.strip()):
        row = _dash_by_word(tok)[0]
        if row in ("shrink", "overallshrink") and "(" not in tok:
            shrink = True
        key = _dash_by_text_key(tok)
        if key in ("title", "subtitle", "note", "caption"):
            arg = tok[tok.index("(") + 1:]
            arg = arg[:-1] if arg.endswith(")") else arg
            body, _sub = _parse_textbox_opt(arg)
            lines[key] = sum(len([x for x in ln.split("\n") if x])
                             for ln in _textbox_lines(body) if ln)
            if key == "note" and not str(body).strip() and _sub:
                lines[key] = 1     # note(, size()) restyles the default
    if not shrink:
        return 1.0
    lines.setdefault("note", 1)
    sh = _DASH_BY_SHRINK_SHARES
    f = sh["base"]
    for k in ("title", "subtitle", "note", "caption"):
        n = lines.get(k, 0)
        if n:
            f -= sh[k] + (n - 1) * sh["line"]
    return max(0.05, f)


#: A positive number as by(, scale()) takes it (WP-41 BY-2).
_DASH_BY_SCALE_NUM = (r"\s*([+]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)"
                      r"(?:[eE][+-]?[0-9]{1,4})?)\s*")


def _dash_by_scale_mult(by_raw):
    """by(, scale(#)) of *by_raw* as a multiplier (WP-41 BY-2), 1.0
    without one.  twoway applies by()'s own scale() to the whole by()
    graph -- panels, panel labels, by()'s texts, the outer axis titles
    and the keys (by_scale_range_truth.json S03-S06: every text and the
    marker 1.5 x) -- and ignores a scale() written beside by()
    (``_dash_scale_factor``).  The last copy is read, case-sensitive
    through ``_dash_by_word``; a value that is not a finite number above 0
    is 1.0 (``_dash_parse_by`` names it).  Never raises."""
    try:
        text = by_raw if isinstance(by_raw, str) else str(by_raw or "")
    except Exception:  # noqa: BLE001 -- any object at all
        return 1.0
    _, comma, subs = text.partition(",")
    if not comma:
        return 1.0
    raw = None
    for tok in _dash_by_tokens(subs.strip()):
        row, _typed, paren, arg = _dash_by_word(tok)
        if row == "scale" and paren:
            raw = arg
    v = _dash_by_scale_arg(raw) if raw is not None else None
    return 1.0 if v is None else v


def _dash_by_scale_arg(arg):
    """The number by(, scale(*arg*)) draws at (WP-41 BY-2): a finite
    number above 0, else None (a word, 0, a negative number or an empty
    argument, named by ``_dash_parse_by`` and drawn at 1).  Never
    raises."""
    m = re.fullmatch(_DASH_BY_SCALE_NUM, str(arg or "")[:64])
    if not m:
        return None
    try:
        v = float(m.group(1))
    except (ValueError, OverflowError):
        return None
    return v if math.isfinite(v) and v > 0 else None


def _dash_by_combine_margin(opts):
    """A panel's margin, in units, under graph combine's regions: by(,
    style(combine))'s measured ``_DASH_BY_COMBINE_PANEL_MARGIN_RS``; in
    a panel grid (``opts["grid"]``, graph combine's own picture) each
    graph's own region margin, the scheme's 3.5 units drawn at the
    grid's scale (``iscale()``; gladder and qladder against Stata's,
    WP-54 54-11)."""
    if not (opts or {}).get("grid"):
        return _DASH_BY_COMBINE_PANEL_MARGIN_RS
    try:
        k = float(str(opts.get("iscale") or "").strip())
    except (TypeError, ValueError):
        k = 1.0
    if not math.isfinite(k) or k <= 0:
        k = 1.0
    return 3.5 * k


def _dash_by_combine_sides(opts):
    """``[left, right, bottom, top]``, in units, of each panel's margin
    under graph combine's regions: :func:`_dash_by_combine_margin` on
    every side; in a panel grid ``imargin()`` over graph combine's 3.5
    units a side, at the grid's scale (measured 10dec2026 on gladder:
    imargin(zero) moves the first plot region 3.5 * 2/3 units out,
    imargin(large) 4.5 * 2/3 in, imargin(5 0 0 0) the left side alone)."""
    one = _dash_by_combine_margin(opts)
    if not (opts or {}).get("grid") \
            or not str(opts.get("imargin") or "").strip():
        return [one] * 4
    k = one / 3.5
    try:
        sides, _noted = _dash_margin_sides(str(opts["imargin"]), [3.5] * 4)
    except Exception:   # noqa: BLE001 -- an unreadable margin: the default
        return [one] * 4
    out = []
    for v in sides:
        if isinstance(v, tuple):     # ("pt", n)
            v = float(v[1]) / OptionTranslator.PT_PER_RS
        try:
            v = float(v)
        except (TypeError, ValueError):
            v = 3.5
        out.append(v * k if math.isfinite(v) else one)
    return out


def _dash_by_grid_foot_gap(by_raw, row="xtitle"):
    """``(back, base)``: what a panel grid's bottom title row (*row*
    ``"xtitle"``) or note row (``"foot"``) takes back of the row gap
    above it, in px at the width scale's 1, and the part of it that is
    graph combine's own.  graph combine keeps those rows where they are
    and each panel inside its own margins: at its own imargin() a row
    takes back 0.754 of the gap (*base*: two of by(, style(combine))'s
    1.76 units at the scale of nine panels, as measured); under a typed
    imargin() the bottom title's row takes back what the top margin
    adds or drops as well, so the bottom margin alone moves the panels
    against it, and the note's row the whole change, so the two rows
    keep their distance.  *back* may be negative (a row pushed off)."""
    opts = _dash_by_grid_options(by_raw)
    sides = _dash_by_combine_sides(opts)
    one = _dash_by_combine_margin(opts)
    unit = OptionTranslator.PT_PER_RS * OptionTranslator.PX_PER_PT
    base = 2 * one * _DASH_BY_COMBINE_PANEL_MARGIN_RS / (3.5 * 2.0 / 3.0)
    more = sides[3] - one
    if row == "foot":
        more += sides[2] - one
    return (base + more) * unit, base * unit


#: How tall a panel grid's bottom title row and note row are, in px at
#: the width scale's 1 (measured in Chrome on ``dash gladder mpg``: 33.0
#: and 25.0 px at a scale of 1.786).
_DASH_BY_GRID_ROW_PX = (18.5, 14.0)


def _dash_by_grid_foot_lost(by_raw):
    """``(title, note)``: what a panel grid's bottom title row and note
    row cannot take back of the row gap above them, in px at the width
    scale's 1.  A row takes back by a negative margin
    (:func:`_dash_by_grid_foot_gap`) and is no shorter than nothing, so
    under a wide imargin() the rest stayed with the row and the panels
    stood that much short (imargin(large): 31 of 432 px, pair
    gl-imargin-large).  0.0 for a row the grid has not and for a row
    taller than its take-back."""
    t = _dash_by_text_options(by_raw)

    def has(*keys):
        return any(str(t.get(k, "") or "").strip() not in ("", '""')
                   for k in keys)
    out = []
    for row, keys, tall in (
            ("xtitle", ("b1title",), _DASH_BY_GRID_ROW_PX[0]),
            ("foot", ("note", "caption"), _DASH_BY_GRID_ROW_PX[1])):
        back = _dash_by_grid_foot_gap(by_raw, row)[0] if has(*keys) else 0.0
        out.append(max(0.0, back - tall) if back > 0 else 0.0)
    return tuple(out)


def _dash_by_grid_edge_moves(by_raw):
    """``[left, right, bottom, top]``, in units: how far a panel grid's
    outer panels stand in from where nine panels at graph combine's own
    imargin() stand (the measured padding).  A side with an outer text
    keeps the text where it is, so the panels there move by the gap's
    other half alone (the left title's cell is moved back where the
    cell is made); so on the right, where the grid's last column stands
    a gap off the edge; the scale's share of the margin counts on every
    side."""
    opts = _dash_by_grid_options(by_raw)
    m = _dash_by_combine_sides(opts)
    one = _dash_by_combine_margin(opts)
    t = _dash_by_text_options(by_raw)

    def has(*keys):
        return any(str(t.get(k, "") or "").strip() not in ("", '""')
                   for k in keys)
    base = one - 3.5 * 2.0 / 3.0
    return [base + (-(m[1] - one) if has("l1title", "l2title")
                    else m[0] - one),
            # the grid's last column stands a gap off its right edge
            base - (m[0] - one),
            base + (0.0 if has("b1title", "b2title", "note", "caption")
                    else m[2] - one),
            base + (0.0 if has("title", "subtitle", "t1title", "t2title")
                    else m[3] - one)]


def _dash_by_spacing(fig0, opts, exact=False):
    """``(row_px, col_px)`` between by() panels (WP-30 P1.15b, TR-48.11):
    each panel's adjacent margins in Stata units (1% of min(W, H)), as
    bygraph_g.class places every view inside ``indiv_margin`` -- the
    scheme's ``margin by_indiv`` (``fig._dash_by_indiv``, stamped by
    ``SchemeParser.apply_to_figure``), zero under ``compact`` or
    ``style(compact)``, ``imargin()`` applied over it through section
    47's ``_dash_margin_sides`` (a text twoway cannot read is zero, as it
    draws it; a side below 0 is 0).  Not scaled by ``iscale()``
    (by_grid_truth.json).  Integers out, or with *exact* the same px
    unrounded (D80 batch 9: the panels' borders at twoway's margin, as
    ``_dash_width_scale`` draws them); never raises."""
    opts = opts or {}
    start = getattr(fig0, "_dash_by_indiv", None) or (1.2, 1.2, 1.2, 1.2)
    try:
        sides = [float(v) for v in start]
    except (TypeError, ValueError):
        sides = [1.2] * 4
    if opts.get("compact") or str(opts.get("style") or "") == "compact":
        sides = [0.0] * 4
    if opts.get("imargin"):
        sides, _noted = _dash_margin_sides(opts["imargin"], sides)
    if opts.get("combine"):
        # WP-41 BY-18: graph combine's panels touch, each with its own
        # graph-region margin (by_layout_truth.json Y10).
        sides = _dash_by_combine_sides(opts)
    unit = OptionTranslator.PT_PER_RS * OptionTranslator.PX_PER_PT
    out = []
    for a, b in ((sides[2], sides[3]), (sides[0], sides[1])):
        vals = []
        for v in (a, b):
            if isinstance(v, tuple):     # ("pt", n)
                v = float(v[1]) / OptionTranslator.PT_PER_RS
            v = float(v)
            vals.append(v if math.isfinite(v) and v > 0 else 0.0)
        px = min(1e4, vals[0] + vals[1]) * unit
        out.append(px if exact else int(round(px)))
    return tuple(out)


#: The size properties ``_dash_by_scale_panel`` multiplies (WP-30 P1.15b,
#: TR-48.12, D-48f), by model kind.
_DASH_BY_SCALED_PROPS = {
    "glyph": ("size", "line_width", "text_font_size", "border_line_width"),
    "text": ("text_font_size", "x_offset", "y_offset", "border_line_width"),
    "line": ("line_width",),
    "head": ("size", "line_width"),
    "axis": ("major_label_text_font_size", "axis_label_text_font_size",
             "axis_line_width", "major_tick_line_width",
             "minor_tick_line_width", "major_tick_in", "major_tick_out",
             "minor_tick_in", "minor_tick_out", "major_label_standoff",
             "axis_label_standoff"),
    "grid": ("grid_line_width",),
    # WP-41 41-05: the plot region's outline is drawn at the axis lines'
    # width under by(), as twoway's (figure_geometry_truth.json P1: both
    # 4.90 of 3960).
    "plot": ("outline_line_width",),
    # A panel's own legend (by(, ilegends); a panel of irf cgraph).
    "legend": ("label_text_font_size", "title_text_font_size",
               "glyph_width", "glyph_height", "padding", "margin",
               "label_width", "label_height", "border_line_width"),
}


def _dash_by_scale_value(v, m):
    """*v* times *m* when it is a finite number, a ``{"value": n}`` spec or
    an ``"<n>px"``/``"<n>pt"`` string; else *v* unchanged (a field)."""
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        x = float(v) * m
        return x if math.isfinite(x) else v
    if isinstance(v, str):
        mm = re.fullmatch(r"\s*([0-9]*\.?[0-9]+(?:[eE][+-]?[0-9]{1,3})?)"
                          r"\s*(px|pt)\s*", v)
        if mm:
            x = float(mm.group(1)) * m
            if math.isfinite(x):
                return "%g%s" % (x, mm.group(2))
        return v
    if isinstance(v, dict) and "value" in v and len(v) == 1:
        return {"value": _dash_by_scale_value(v["value"], m)}
    return v


def _dash_by_scale_panel(fig, m):
    """Multiply every numeric size a by() panel draws by *m*, once (WP-30
    P1.15b, TR-48.12, D-48f): its glyphs' marker sizes, line widths and
    text, its labels, titles (the panel label too), spans, arrows and
    their heads, axes and grids (``_DASH_BY_SCALED_PROPS``).  A field
    spec (a per-row size or offset), a legend that is not drawn on the
    panel and a colour bar are left alone (residual: per-row label offsets are not scaled).  Stamps
    ``fig._dash_by_scaled``, so a panel laid out twice is scaled once.
    Returns *fig*."""
    if fig is None or getattr(fig, "_dash_by_scaled", None) is not None:
        return fig
    try:
        m = float(m)
    except (TypeError, ValueError):
        return fig
    if not math.isfinite(m) or m == 1.0:
        fig._dash_by_scaled = 1.0 if math.isfinite(m) else None
        return fig
    done = set()

    def scale(model, kind):
        if model is None or id(model) in done:
            return
        done.add(id(model))
        for prop in _DASH_BY_SCALED_PROPS[kind]:
            if prop not in model.properties():
                continue
            old = getattr(model, prop)
            new = _dash_by_scale_value(old, m)
            if new is old:
                continue
            try:
                setattr(model, prop, new)
            except (ValueError, TypeError):
                try:
                    setattr(model, prop, int(round(new)))
                except (ValueError, TypeError, OverflowError):
                    pass

    for r in list(getattr(fig, "renderers", []) or []):
        for slot in ("glyph", "selection_glyph", "nonselection_glyph",
                     "hover_glyph", "muted_glyph"):
            g = getattr(r, slot, None)
            if g is not None and not isinstance(g, str):
                # A marker label scales its offsets, as a LabelSet did.
                _mn = getattr(r, "name", None) == "dash_minor_labels"
                # (A hexagon tile's size is in the axis's units, not
                # pixels: its outline alone is scaled.)
                scale(g, "text" if _mn or _DASH_MLABEL_TAG in (
                    getattr(g, "tags", None) or ()) else
                    "line" if type(g).__name__ == "HexTile" else "glyph")
                if _mn and slot == "glyph":
                    # an axis's minor labels: the stand-off the page
                    # sets them at scales with the texts
                    _flt = getattr(getattr(r, "view", None), "filter", None)
                    _a = dict(getattr(_flt, "args", None) or {})
                    if isinstance(_a.get("off"), (int, float)) \
                            and ("off", id(_flt)) not in done:
                        done.add(("off", id(_flt)))
                        _a["off"] = _dash_by_scale_value(_a["off"], m)
                        _flt.args = _a
    models = []
    for place in ("center", "above", "below", "left", "right"):
        models += list(getattr(fig, place, []) or [])
    if getattr(fig, "title", None) is not None:
        models.append(fig.title)
    for a in models:
        kind = type(a).__name__
        if kind in ("LabelSet", "Label", "Title"):
            scale(a, "text")
        elif kind in ("Span",):
            scale(a, "line")
        elif kind == "Arrow":
            scale(a, "line")
            for end in ("start", "end"):
                scale(getattr(a, end, None), "head")
        elif kind == "Legend" and getattr(a, "visible", True) \
                and getattr(a, "name", None) != _COLORVAR_LEGEND_NAME:
            # Drawn on the panel itself: by() hid the others before
            # the panels took their size (_dash_by_keys).
            scale(a, "legend")
    for ax in list(fig.xaxis) + list(fig.yaxis) + \
            [a for a in models if type(a).__name__.endswith("Axis")]:
        scale(ax, "axis")
    for gr in list(fig.xgrid) + list(fig.ygrid):
        scale(gr, "grid")
    scale(fig, "plot")
    fig._dash_by_scaled = m
    return fig

def _dash_by_text_key(tok):
    """The by() text sub-option (``"title"``, ``"subtitle"``, ``"note"``,
    ``"caption"`` or, WP-41 BY-12, an edge title ``"l1title"`` ..
    ``"b2title"``) one token of :func:`_dash_by_tokens` is, or None.

    Only a token with an argument -- ``ti("X")``, ``note(, size(large))``
    -- counts, and its name is compared case-sensitively with
    ``_DASH_BY_TEXT_SPELLINGS`` (WP-30 P1.15a): twoway refuses
    ``TITLE("X")`` (probe a12) and ``no("X")`` (a15).
    """
    tok = str(tok)
    if "(" not in tok or not tok.endswith(")"):
        return None
    name = tok.split("(", 1)[0].strip()
    for key, spellings in _DASH_BY_TEXT_SPELLINGS.items():
        if name in spellings:
            return key
    return None


def _dash_by_text_options(by_raw):
    """``{"title", "subtitle", "note", "caption", "l1title", ..,
    "b2title"}``: each by() text sub-option's merged raw value, ``""``
    when it is not given (WP-30 P1.15a; the edge titles WP-41 BY-12).

    Repeated forms merge as twoway's text boxes do (probes a07, a08, a13):
    the text is the last occurrence's whose text part is given -- a typed
    ``""`` counts -- and every occurrence's sub-options apply, in order.
    ``by(foreign, note("A") note(, size(large)))`` is ``'"A", size(large)'``.
    Only the text after the first comma of *by_raw* is read, through the
    quote-aware :func:`_dash_by_tokens`.  One pass; never raises.
    """
    out = {k: "" for k in _DASH_BY_TEXT_SPELLINGS}
    try:
        text = by_raw if isinstance(by_raw, str) else str(by_raw or "")
    except Exception:  # noqa: BLE001 -- any object at all
        return out
    _, comma, subs = text.partition(",")
    if not comma:
        return out
    texts = {k: None for k in out}
    opts = {k: [] for k in out}
    for tok in _dash_by_tokens(subs.strip()):
        key = _dash_by_text_key(tok)
        if key is None:
            continue
        arg = tok[tok.index("(") + 1:-1]
        cut = _textbox_split_point(arg)
        part = arg if cut < 0 else arg[:cut]
        sub = "" if cut < 0 else arg[cut + 1:].strip()
        if _textbox_has_text(part):
            texts[key] = part.strip()
        if sub:
            opts[key].append(sub)
    for k in out:
        t = texts[k] or ""
        o = " ".join(opts[k])
        out[k] = t + (", " + o if o else "")
    return out


def _dash_by_note_list(by_vars, var_labels):
    """The list twoway's default by() note names, ``Graphs by <list>``
    (bygraph_g.class SetByList :1421-1456; WP-30 P1.15a).

    One variable is its label, else its name (``_dash_var_label``); two
    are ``"A and B"``; three or more start with the first variable's NAME
    -- a quirk of SetByList, measured (probe p20: ``Graphs by foreign,
    Repair record 1978, and Headroom (in.)``) -- then ``", B"`` for each
    middle one and ``", and C"`` for the last.  Labels are used as given
    (a label of blanks is kept, probe NB).
    """
    vs = list(by_vars or [])
    if not vs:
        return ""
    lab = [_dash_var_label(var_labels, v) for v in vs]
    if len(vs) == 1:
        return lab[0]
    if len(vs) == 2:
        return "%s and %s" % (lab[0], lab[1])
    return (str(vs[0]) + "".join(", " + t for t in lab[1:-1])
            + ", and " + lab[-1])


def _dash_by_range_notes(graph):
    """``[(key, text)]``: one note per rescaled axis of a by() graph whose
    range() is not applied (WP-29 P0.2, SD-8).

    twoway draws a rescaled axis of each panel over that panel's own data
    and does not apply ``yscale(range())`` there (axis(2)'s included);
    dash does the same and says so once, decided from the spec alone so
    both modes raise it at build time (the saved renderer's figure loop,
    ``ServerAppBuilder._plan_graph_notes``).  The key is ``("by-range",
    graph name, letter)``.
    """
    if not isinstance(graph, dict):
        return []
    go = graph.get("graph_options")
    if not isinstance(go, dict):
        return []
    by = str(go.get("by") or "").strip()
    if not by or not _dash_parse_by(by, warn=False)[0]:
        return []
    name = str(go.get("name", "") or "")
    out = []
    resc = _dash_by_rescale(by)
    for d in ("y", "x"):
        if d not in resc:
            continue
        if any(_DASH_SCALE_RANGE_RE.search(str(go.get(k) or ""))
               for k in (d + "scale", d + "scale2")):
            out.append((("by-range", name, d),
                        "dash: graph '%s': by(, %srescale) draws each panel "
                        "on its own %s scale; %sscale(range()) is not "
                        "applied, as in twoway."
                        % (_dash_display(name), d, d, d)))
    return out


def _dash_by_subtitle_format(by_raw):
    """by(, subtitleformat())'s format for the panel labels (WP-31 D10,
    bygraph_g.class parse_settings :390-407): ``"var"``, a numeric format
    as typed, or ``""`` -- not given, or text Stata's ``confirm numeric
    format`` refuses, which twoway ignores in silence (measured:
    ``subtitleformat(size(large) color(red))`` draws the plain labels;
    by_remainder_truth.json ``stf_*``)."""
    try:
        text = by_raw if isinstance(by_raw, str) else str(by_raw or "")
    except Exception:  # noqa: BLE001
        return ""
    _, comma, subs = text.partition(",")
    if not comma:
        return ""
    fmt = ""
    for tok in _dash_by_tokens(subs.strip()):
        row, _typed, paren, arg = _dash_by_word(tok)
        if row == "subtitleformat" and paren:
            fmt = arg.strip()
    if fmt == "var":
        return fmt
    if not fmt or len(fmt) > 64 or _dash_fmt_parse(fmt) is None:
        return ""
    return fmt


def _dash_facet_label(by_vars, key, value_label_names=None, value_labels=None,
                      date_vars=None, numeric_formats=None,
                      date_formatter=None, formats=None,
                      subtitle_format="", dp=None):
    """The title of one by() panel, the same in both render modes.

    twoway's rule, measured 23sep2026 from its SVG export: the value's label
    when it has one, else the value as Stata writes a number into a macro
    -- 3, .25, 1234567 -- whatever the variable's display format (%9.2f and
    %12.0fc change nothing), and a string as it is.  The labels of several
    by() variables are joined ", " (``local sep ", "``) and a missing value
    -- a numeric missing or a string ``""`` -- reads "(missing)"
    (bygraph_g.class RunGraph :427-497; WP-30 P1.15a: dash joined " / " and
    wrote "Missing").  A date variable's panel is titled with its date,
    through *date_formatter* (twoway writes the number, 14610; A53).

    This wrote an unlabelled value as Python writes a float -- "3.0", and
    "Domestic / 3.0" where dash.sthlp's example says "Domestic / 3" -- in
    both modes, and read a %f display format BEFORE the value labels, so a
    labelled variable with a %9.2f format lost its labels on the saved page
    ("3.00" for "Three") while the served app, which passed no formats,
    kept them.

    Args:
        by_vars:            The by() variables, in order.
        key:                The group key -- scalar for one variable, tuple
                            for several.
        value_label_names:  ``{varname: labelset}``.
        value_labels:       ``{labelset: {code: text}}``, or keyed by the
                            variable's own name, as real jsonio writes it.
        date_vars:          ``{varname: kind}`` for date variables.
        numeric_formats:    Accepted from callers and not read: a display
                            format plays no part in a panel title.
        date_formatter:     ``f(value, fmt) -> str``, given the date
                            variable's full format (WP-28 S12).
        formats:            ``{varname: fmt}``, every display format; a
                            date variable's panel is titled in its own
                            picture (``2000m1``, ``02jan2000``).

        subtitle_format:    by(, subtitleformat())'s format
                            (:func:`_dash_by_subtitle_format`, WP-31 D10):
                            an unlabelled number is written in it, or in
                            the variable's own format for ``"var"``; a
                            labelled value keeps its label (measured).

    Returns:
        A display string like ``"Domestic"`` or ``"Domestic, 3"``.
    """
    value_label_names = value_label_names or {}
    value_labels = value_labels or {}
    date_vars = date_vars or {}
    keys = [key] if len(by_vars) == 1 else list(key)
    parts = []
    for var, val in zip(by_vars, keys):
        if _dash_by_value_missing(val) or (
                not isinstance(val, str) and GlyphMapper._mlabel_missing(val)):
            parts.append("(missing)")
            continue
        if isinstance(val, str):
            if (len(val) == 2 and val[0] == "."
                    and val[1] in _DASH_CODE_LETTERS):
                # An extended missing value's panel (WP-31 G1,
                # _dash_by_groups): its value label, else .a.
                parts.append(_dash_code_text(val[1], _dash_value_labels_for(
                    var, value_labels, value_label_names)))
                continue
            parts.append(_dash_quoted_lines(val))
            continue
        _kind = date_vars.get(var)
        if _kind and date_formatter is not None and subtitle_format == "var":
            # subtitleformat(var): the variable's own format, its dates
            # (by_label_truth.json D02).
            parts.append(date_formatter(
                val, _dash_date_fmt((formats or {}).get(var), _kind)))
            continue
        if _kind:
            # WP-41 BY-16: twoway writes a date's Stata number (D01:
            # 14610), from its Stata units; a value label still wins.  A
            # number is already in them (as _dash_stata_date_text reads
            # one); a datetime is converted through its milliseconds, as
            # _dash_stata_date_text reads one (pd.Timestamp's nanoseconds
            # overflow past 2262, and 31dec9999 read "(missing)").
            if not isinstance(val, (int, float, np.integer, np.floating)):
                _ms = _dash_json_value(val)
                val = (float(_dash_stata_value_of(_ms, _kind))
                       if isinstance(_ms, float) else float("nan"))
            if not math.isfinite(float(val)):
                parts.append("(missing)")
                continue
            val = float(val)
        vlabels = _dash_value_labels_for(var, value_labels, value_label_names)
        if subtitle_format:
            _txt = GlyphMapper._mlabel_value_text(val, vlabels)
            _plain = GlyphMapper._mlabel_value_text(val, {})
            if _txt == _plain:
                # No label: written in the format, as twoway's
                # `: display fmt value' (RunGraph :437-446).
                _f = ((formats or {}).get(var) or "%9.0g"
                      if subtitle_format == "var" else subtitle_format)
                parts.append(_dash_fmt(val, _f, strip=True,
                                       dp=_dash_page_dp(dp)))
                continue
        # Raw: a facet label titles a panel (fig.title.text), which Bokeh
        # draws on the canvas, and it also feeds a per-facet KPI card that
        # html-escapes it again -- so escaping here showed the entities on
        # the panel and double-escaped the card.
        parts.append(_dash_quoted_lines(
            GlyphMapper._mlabel_value_text(val, vlabels)))
    return ", ".join(parts)


def _dash_quoted_lines(text):
    """*text* drawn one line per quoted part, as twoway draws a by() panel
    label (WP-41 BY-16; by_label_truth.json Q01: the value label
    ``"Dom" "estic"`` is two lines, Dom over estic): when its stripped
    text is two or more Stata strings -- ``"..."`` or compound-quoted
    ``\x60"..."'`` -- separated by blanks and nothing else, the parts
    unquoted and joined by newlines; otherwise *text* unchanged.  One
    linear scan; never raises."""
    t = "" if text is None else str(text)
    s = t.strip()
    parts, i, n = [], 0, len(s)
    while i < n:
        if s.startswith('\x60"', i):
            # A compound quote nests: count \x60" opens against "' closes.
            depth, j = 1, i + 2
            while j < n and depth:
                if s.startswith('\x60"', j):
                    depth += 1
                    j += 2
                elif s.startswith('"\'', j):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            if depth:
                return t
            parts.append(s[i + 2:j - 2])
        elif s[i] == '"':
            j = s.find('"', i + 1)
            if j < 0:
                return t
            parts.append(s[i + 1:j])
            j += 1
        else:
            return t
        if j < n and s[j] not in " \t":
            return t
        while j < n and s[j] in " \t":
            j += 1
        i = j
    return "\n".join(parts) if len(parts) >= 2 else t


def _dash_stata_value_of(column_value, date_kind):
    """*column_value* (epoch milliseconds -- a float, or anything
    ``float()`` accepts, as a rendered page's ColumnDataSource and a saved
    dataframe both hold a date) back to the Stata value of *date_kind*
    (``td tc tC tw tm tq th ty``): the page's ``dash_stata_value_of``.
    ``None`` for a value that is missing, not finite, or outside Stata's
    range."""
    ms = _dash_fmt_value(column_value)
    if not math.isfinite(ms):
        return None
    return _dash_js_memo("dash_stata_value_of", ms, date_kind)


def _dash_span(fig, model, kind=None, side="", place="", offset=0.0,
               ref="", margin=0.0, mode=""):
    """Place *model* along its side on the whole graph, as twoway's span
    places it (``_DASH_SPAN_JS``), or stop placing it (*kind* None).

    One callback per figure, on its laid-out size, holding ``[model,
    kind, side, place, offset]`` per model; a later call for the same
    model replaces its item.  *kind* is ``"legend"`` (*place* its panel
    location) or ``"title"`` (*place* its align, *offset* its own
    offset); *ref* ``"grid"`` places it on the by() grid that holds
    *fig* (a by() chrome cell) instead of *fig*'s canvas; *margin* (relative units of the graph's smaller
    side) is kept inside the end a left or right title is placed at;
    *kind* ``"key"`` draws by()'s colour key upright at twoway's length
    (*mode* ``"row"``, *offset* its share of the grid's width, or
    ``"hole"``); *model* None drops every item.  Both modes come through
    here."""
    if kind == "key" and model is not None:
        # D66: the span places this key; the width scale leaves its
        # spacing to it.
        model._dash_span_key = True
    from bokeh.models import CustomJS
    key0 = "change:" + _DASH_SPAN_KEYS[0]
    cb = next((c for c in fig.js_property_callbacks.get(key0, [])
               if getattr(c, "code", None) == _DASH_SPAN_JS), None)
    items = [] if cb is None or model is None else [
        it for it in cb.args.get("items", []) if it[0] is not model]
    if kind is not None:
        items.append([model, kind, side, place, float(offset or 0.0),
                      str(ref or ""), float(margin or 0.0), str(mode or "")])
    if cb is None:
        if items:
            cb = CustomJS(args={"fig": fig, "items": items,
                                "sides": _dash_span_sides(fig)},
                          code=_DASH_SPAN_JS)
            for k in _DASH_SPAN_KEYS:
                fig.js_on_change(k, cb)
        return
    if items:
        cb.args = dict(cb.args, items=items)
        return
    fig.js_property_callbacks = {
        k: [c for c in v if c is not cb]
        for k, v in fig.js_property_callbacks.items()}


def _dash_span_keep(fig, kinds=None, ref=None, sides=None):
    """Keep only *fig*'s span items of *kinds* (all when None), placing
    each on *ref* when given (``"grid"``: the by() grid that holds *fig*)
    and against margin graph *sides* when given; the hook goes with its
    last item.  by() calls this on its panels and chrome cells."""
    cb = next((c for c in fig.js_property_callbacks.get(
        "change:" + _DASH_SPAN_KEYS[0], [])
        if getattr(c, "code", None) == _DASH_SPAN_JS), None)
    if cb is None:
        return
    items = [list(it) for it in cb.args.get("items", [])
             if kinds is None or it[1] in kinds]
    if ref is not None:
        for it in items:
            it[5:6] = [str(ref)]
    if not items:
        _dash_span(fig, None)
        return
    cb.args = dict(cb.args, items=items)
    if sides is not None:
        _dash_span_sides(fig, sides)
#: WP-30 P1.3a: by()'s size multiplier, grid.class ``scale_gmetric`` with
#: s2color's ``special by_knot1 3``, ``by_slope1 .3`` and ``by_slope2 1``
#: (knot, slope1, slope2): f(2) = f(3) = .85, f(6) = .8, f(10) = .6.
_DASH_BY_GMETRIC = (3.0, 0.3, 1.0)


def _dash_by_numticks(scheme, graph_opts, plots=None):
    """The default tick count of a graph's axes, ``{"x": n, "y": n}``
    (WP-30 P1.3a): the scheme's ``numticks_g`` (5 in every shipped
    scheme), one fewer on the first x and y axes of a by() graph's panels,
    as twoway's by() styles set them (bygraphstyle-default, -compact,
    -altleg and -econ.style: ``xlabels #4``, ``ylabels #4``; WP-34 AX-2:
    by_scales_truth.json x01-x05, ``scatter mpg length, by(foreign)``
    draws x 150 200 250, #4, where #5 is 140(20)240) -- fitted to twoway's
    own drawings (c02, c04, f01: by(foreign, yrescale) draws 10(10)40 on
    panels whose data run 12-34 and 14-41, where #5 is 10(5)35 and
    15(5)40 and #4 is 10(10)40 on both; f02's x2 is #5's 140(20)240,
    c17's y2 #5's 4000(2000)14000: the second axes keep the scheme's
    count, ``"x2"``/``"y2"``).  An explicit ``#N`` is N either way
    (c28).  A graph bar's panels (*plots* of type gbar or ghbar) keep the
    scheme's count (WP-52 GB-6, measured 07dec2026: ``graph bar price,
    over(rep78) by(foreign)`` draws 0(2,000)8,000 over means to 6,607,
    #5's ticks, where #4's are 0(2,000)6,000; six more graphs agree)."""
    nx = getattr(scheme, "numticks_x", 5) or 5
    ny = getattr(scheme, "numticks_y", 5) or 5
    out = {"x": nx, "y": ny, "x2": nx, "y2": ny}
    _by = str((graph_opts or {}).get("by", "") or "")
    if _dash_by_is_combine(_by):
        # WP-41 41-05: style(combine) draws each panel as graph combine
        # draws a graph, at the scheme's count (figure_geometry_truth.json
        # P2: panel 1's x 2,800(200)3,600, Stata's _natscale 2730 3470 5;
        # #4 is 2,800(200)3,400).
        return out
    if any(str((p or {}).get("type", "")).strip().lower()
           in ("gbar", "ghbar", "gdot", "gbox", "ghbox") for p in plots or ()
           if isinstance(p, dict)):
        return out
    if _by.strip():
        out["x"] = max(1, nx - 1)
        out["y"] = max(1, ny - 1)
    return out


def _dash_share_by_scales(figs, rescale=frozenset()):
    """Draw a by() graph's panels on one scale per axis, as twoway does
    (bygraph_g.class axis_allrange; WP-29 P0.2).

    WP-30 P1.3a: each panel's margin becomes its graph's times by()'s size
    multiplier f(G) (:func:`_dash_plot_margin` with ``panels=len(figs)``),
    and every panel's axes are padded again with it -- a rescaled letter
    keeps its own hull.  Then each letter the graph does not rescale
    (*rescale*, from ``_dash_by_rescale``) is ticked over every panel and
    spans ONE Range1d over the union of every panel's hull, the second
    axes and every layer included (:func:`_dash_common_count_ticks`).  The
    DataRange1d the panels used to share spanned their scatter only, and
    a fit was clipped (WP-29 S10's c15 note).  Sharing never crosses
    graphs: it is called once per by() graph with that graph's panels.
    Called in both modes.
    """
    figs = [f for f in (figs or ()) if f is not None]
    if len(figs) < 2:
        return
    rescale = frozenset(rescale or ())
    letters = tuple(d for d in ("x", "y") if d not in rescale)
    # WP-41 BY-3: the keys' at() holes, drawn or not (the side record's
    # once _dash_by_side has taken the colour keys off the panels).
    _side = getattr(figs[0], "_dash_by_side", None)
    _ck = any(_dash_has_colour_key(f) for f in figs)
    for f in figs:
        args = getattr(f, "_dash_margin_args", None)
        if args is not None:
            # WP-31 D10: by()'s f(k) x iscale() (D-36.e), k from twoway's
            # full_n -- the panels and the keys' at() holes.
            go = args[1] or {}
            try:
                if isinstance(_side, dict):
                    _ats = (_side.get("legend_at", 0),
                            _side.get("clegend_at", 0))
                else:
                    _ats = _dash_by_hole_ats(go, _ck)
                full_n = _dash_by_positions(
                    len(figs), _dash_by_layout_options(go),
                    *_ats)[3]["full_n"]
            except Exception:  # noqa: BLE001 -- the panel count, then
                full_n = len(figs)
            f._dash_margin = _dash_plot_margin(
                args[0], go, panels=len(figs),
                mult=_dash_by_size_mult(go.get("by"), full_n))
    _dash_common_count_ticks(figs, letters=letters)


def _dash_by_fxy_px(graph_opts, ref_in=4.0):
    """``{"fx_px": ..., "fy_px": ...}``: fxsize(#)'s and fysize(#)'s box
    in nominal px (96 an inch), # percent of the scheme's reference side
    *ref_in* (WP-45 VF-4, VF-11: twoway's fxsize(50) is 2.25 in under
    stcolor's 4.5-inch side, 2 in under s2color's 4; figure_geometry_
    truth.json G_fx50, G_fx50_by, sizing_truth.json fxsize_50), None for
    a side not given or outside (0, 100)."""
    try:
        ref = float(ref_in)
    except (TypeError, ValueError):
        ref = 4.0
    if not (math.isfinite(ref) and ref > 0):
        ref = 4.0
    out = {}
    for k in ("fxsize", "fysize"):
        v = _dash_frame_aspect({"aspectratio": (graph_opts or {}).get(k)})
        out[k[:2] + "_px"] = (int(round(v / 100.0 * ref * 96.0))
                              if v is not None and v < 100 else None)
    return out


def _dash_by_panel_label(fig, label, graph_opts, scheme=None, seen=None,
                         key=""):
    """Draw one by() panel's label as a row of its own (WP-30 P1.15a);
    returns the ``Title`` named ``dash_by_label``, or None.

    twoway gives each panel its label as the panel's subtitle(), BEFORE the
    user's options (bygraph_g.class:497), so the graph's own subtitle()
    merges with it: its text replaces the label (probe r01), ``prefix``
    leads it (r02), ``suffix`` follows it (p16), ``subtitle("")`` removes
    it (p15) and sub-options alone keep it (p17), the ones dash cannot
    draw named once per graph (*seen*, *key*).  The graph's title() stays
    on every panel, drawn outside this row (p14).  dash appended the label
    to the title, ``T — Domestic``, in both modes.

    The row is the scheme's subtitle box: placed by ``clockdir
    subtitle_position`` and ``horizontal subheading``, unbolded, in the
    subheading size and colour unless size()/color() say otherwise.
    twoway's filled box behind it is not drawn here (D-28e).  Added after
    the panel is complete, so it is the outermost row of ``fig.above``
    and BokehJS draws ``fig.title`` outside it, in both modes.
    """
    from bokeh.models import Title
    text, opts = _dash_textbox_or_default(
        (graph_opts or {}).get("subtitle", ""), "subtitle", label, seen, key,
        placed=False,
        extra=_DASH_BY_LABEL_BOX_WORDS + ("position", "ring", "bexpand",
                                          "nobexpand")
        + _DASH_BY_LABEL_ROW_WORDS)
    if not text:
        return None
    if scheme is not None:
        side, align = _dash_textbox_place(scheme.text_clock["subtitle"],
                                          scheme.text_just["subheading"])
        size_default = scheme.subtitle_font_size
        color_default = scheme.subtitle_color
    else:
        side, align = "above", "center"
        size_default, color_default = "13px", "#444444"
    inside = None
    if "position" in opts or "ring" in opts:
        # WP-31 D3b: the graph's subtitle(, position() ring()) moves every
        # panel label (measured, by_remainder_truth.json sub_pos*): 12, 11
        # and 1 above the plot region, 6, 7 and 5 below it, 9 and 3 at its
        # bottom corners (drawn below, at that side, as
        # _dash_textbox_place draws a beside clock); a ring above 0 changes
        # nothing; ring(0) or position(0) fills the plot region with the
        # label's box and writes the label at its bottom
        # (_dash_by_label_box).
        place = _dash_textbox_position(
            opts,
            scheme.text_clock["subtitle"] if scheme is not None else 12,
            scheme.text_ring["subtitle"] if scheme is not None else 6,
            scheme.text_just["subheading"] if scheme is not None
            else "center", "subtitle", note=False, placement=False)
        if place["mode"] == "inside":
            # nobexpand: the box only round the text, at the compass point
            # (measured: position(1) ring(0) nobexpand at the top right).
            inside = dict(place, expand="nobexpand" not in opts)
        elif place.get("clock") in (2, 3, 4, 8, 9, 10):
            # WP-41 BY-18: beside the plot region, a narrow upright box
            # as tall as it (by_layout_truth.json Y11, Y12;
            # _dash_by_label_box).
            side = "right" if place["clock"] <= 4 else "left"
            align = "center"
        else:
            side, align = place["side"], place["align"]
    if "margin" in opts and inside is not None:
        # WP-31 D10c draws margin() on the label's box above or below the
        # region; inside it (ring(0)) the box is the region's.
        _dash_report_suboptions("subtitle", ["margin(%s)" % opts["margin"]],
                                seen, key)
    if inside is not None:
        # WP-41 BY-10: the row words are drawn on the label row above or
        # below the plot region; inside it (ring(0)) they are not, so they
        # stay named there (width() and height() draw nothing, measured).
        _dash_report_suboptions("subtitle", [
            k if opts[k] == k else "%s(%s)" % (k, opts[k])
            for k in _DASH_BY_LABEL_ROW_WORDS
            if k in opts and k not in ("width", "height")], seen, key)
    else:
        # WP-41 BY-10: justification() places the label in its box
        # (by_label_truth.json L01, L02); under nobexpand placement() does
        # (L12), the box only round the text.
        _j = _dash_by_label_just(opts)
        if _j is not None:
            align = _j
    px = _textbox_size(opts, size_default, OptionTranslator.size_ref_of(fig),
                       "subtitle(size)")
    # D80 batch 14: the label is each panel's subtitle(): its colours
    # noted once a panel, box or not (note_count_truth.json textbox
    # subtitle(S,bcolor(bogus))|by2: 4), on the keys the label's box
    # reads them under (_dash_by_label_box, _dash_by_label_inside).
    _dash_textbox_colour_notes(
        "subtitle", opts, getattr(fig, "_dash_scheme_colours", None))
    colour, alpha = _textbox_color(
        opts, None, base=color_default,
        colours=getattr(fig, "_dash_scheme_colours", None), with_alpha=True,
        option="subtitle(color)")
    title = Title(name="dash_by_label", text=text, align=align,
                  text_font_style="normal",
                  text_font_size=px if px is not None else size_default,
                  text_color=colour if colour is not None else color_default,
                  **({"text_alpha": alpha} if alpha is not None else {}))
    # WP-31 D10: the box words _dash_by_label_box draws (measured: the
    # graph's own subtitle(, fcolor() lcolor() nobox) restyle every panel
    # label's box; by_remainder_truth.json sub_*).
    title._dash_box_opts = {k: opts[k] for k in _DASH_BY_LABEL_BOX_WORDS
                            if k in opts}
    # WP-41 BY-10: the row words _dash_by_label_box draws.
    title._dash_label_opts = {k: opts[k] for k in _DASH_BY_LABEL_ROW_WORDS
                              + ("bexpand", "nobexpand") if k in opts}
    title._dash_inside = inside
    fig.add_layout(title, side)
    if inside is not None:
        # The label is drawn inside the plot region (_dash_by_label_box);
        # the Title stays the label's text record, hidden.
        title.visible = False
    return title


def _dash_by_label_inside(fig, title, scheme, bo, place, mult=1.0):
    """A by() panel label at ring(0) or position(0) (WP-31 D3b): twoway
    expands the label's box over the whole plot region and writes the
    label at the region's bottom, at the clock's horizontal (measured,
    by_remainder_truth.json sub_pos*_ring0: 1, 3 and 5 right; 7, 9 and 11
    left; 0, 6 and 12 centred); under nobexpand the box holds the text
    only, at the clock's compass point (sub_pos1_ring0_nobexpand: top
    right).  Expanded, the frame takes the box's fill (none under nobox);
    a ``Label`` tagged ``dash_by_label_inside`` carries the text in the
    label's size and colour, pinned to the frame (``Node``), with the
    box's fill behind it when not expanded; returns it.  Idempotent."""
    from bokeh.models import Label, Node
    for m in list(fig.center):
        if "dash_by_label_inside" in (getattr(m, "tags", None) or []):
            return m
    place = place if isinstance(place, dict) else {}
    sx = place.get("sx") if place.get("sx") in ("left", "right",
                                                 "center") else "center"
    expand = bool(place.get("expand", True))
    if expand:
        sy, anchor = "bottom", "bottom_" + sx
    else:
        sy = place.get("sy") if place.get("sy") in ("top", "bottom",
                                                     "center") else "center"
        anchor = str(place.get("anchor") or "center")
    boxed = not ("nobox" in bo and "box" not in bo)
    fill = None
    if boxed:
        fill = getattr(scheme, "by_label_fill", "#d9e6eb")
        if bo.get("fcolor") or bo.get("bfcolor") or bo.get("bcolor"):
            _fn = next(n for n in ("fcolor", "bfcolor", "bcolor")
                       if bo.get(n))
            c = _textbox_color(
                {"color": bo[_fn]}, None,
                colours=getattr(fig, "_dash_scheme_colours", None),
                option="subtitle(%s)" % _fn)
            fill = c or fill
        if expand:
            fig.background_fill_color = fill
            fig.background_fill_alpha = 1.0
    try:
        mult = float(mult)
        if not math.isfinite(mult) or mult < 0:
            mult = 1.0
    except (TypeError, ValueError):
        mult = 1.0
    try:
        f_pt = OptionTranslator.css_to_pt(title.text_font_size)
    except Exception:  # noqa: BLE001
        f_pt = None
    font = (float(f_pt) * OptionTranslator.PX_PER_PT if f_pt else 13.0) \
        * mult
    lab = Label(x=Node(target="frame", symbol=sx),
                y=Node(target="frame", symbol=sy),
                anchor=anchor, text=str(title.text),
                background_fill_color=None if expand else fill,
                text_font_size="%gpx" % round(font, 2),
                text_color=title.text_color,
                text_font_style=title.text_font_style,
                text_font=title.text_font,
                tags=["dash_by_label_inside"])
    if title.text_alpha is not None:
        lab.text_alpha = title.text_alpha
    setattr(lab, _DASH_GRAPH_TEXT_DONE, True)
    fig.center = list(fig.center) + [lab]
    return lab


#: The textbox words a by() panel label's box draws (WP-31 D10): fill,
#: outline and box on/off.
# WP-31 D10c: the bystyles' label words --
# astextbox (the box twoway draws by default),
# blstyle() the outline's linestyle, margin()
# the box's top and bottom margins.
_DASH_BY_LABEL_BOX_WORDS = (
    # BEGIN table _DASH_BY_LABEL_BOX_WORDS (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "fcolor", "bfcolor", "bcolor", "lcolor", "box", "nobox", "astextbox",
    "blstyle", "margin",
    # END table _DASH_BY_LABEL_BOX_WORDS
)


#: The subtitle() sub-options a by() panel label draws on its row beside
#: its box words (WP-41 BY-10, by_label_truth.json L01-L19, measured on
#: stcolor): justification() and, under nobexpand, placement() place the
#: text; lwidth()/lpattern() the outline; span widens the box over the
#: panel's y labels; alignment() moves the text in its box; linegap() the
#: line step; bmargin() the margin outside the box.  width() and height()
#: draw nothing different (L09, L15, L19) and placement() on an expanded
#: box neither (L13): taken in silence.  orientation() stays named: twoway
#: turns the text (L14, rotate(-90)) and BokehJS clips a turned Label to
#: the plot region, so the label row cannot carry it (BUGS.md "A by()
#: panel label's orientation() is named, not drawn").
_DASH_BY_LABEL_ROW_WORDS = (
    # BEGIN table _DASH_BY_LABEL_ROW_WORDS (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "justification", "lwidth", "lpattern", "span", "alignment", "linegap",
    "bmargin", "placement", "width", "height",
    # END table _DASH_BY_LABEL_ROW_WORDS
)

#: alignment()'s shift of a by() panel label's text in its box, a share of
#: the font, up negative (WP-41 BY-10; by_label_truth.json against L00's
#: 105.13 font: top -15.98 (L07, L16, L19), bottom -15.81 (L08), baseline
#: +15.81 (L17), whatever height()).
_DASH_BY_LABEL_ALIGN_SHIFT = {"top": -0.152, "bottom": -0.1504,
                              "baseline": 0.1504}


def _dash_by_label_just(opts):
    """The horizontal place of a by() panel label's text in its row,
    ``"left"``, ``"right"``, ``"center"`` or None (the scheme's), from its
    subtitle() sub-options *opts* (WP-41 BY-10): under nobexpand
    placement()'s compass (e, ne, se right; w, nw, sw left; else centre,
    by_label_truth.json L12) and nothing else (justification() moves no
    box as wide as its text, L20), else justification() (l/left, r/right,
    c/center, L01, L02).  Never raises."""
    o = opts if isinstance(opts, dict) else {}
    if "nobexpand" in o and "bexpand" not in o:
        # The box is as wide as its text, so justification() moves
        # nothing (L20 draws as L03).
        if not o.get("placement"):
            return None
        pl = str(o["placement"]).strip().lower()
        pl = {"east": "e", "west": "w", "north": "n", "south": "s",
              "c": "c", "center": "c", "centre": "c"}.get(pl, pl)
        if pl in ("e", "ne", "se"):
            return "right"
        if pl in ("w", "nw", "sw"):
            return "left"
        return "center"
    j = str(o.get("justification") or "").strip().lower()
    if not j:
        return None
    for full in ("left", "right", "center"):
        if full.startswith(j) or (full == "center" and j == "centre"):
            return full
    return None


def _dash_by_text_cell(scheme, name):
    """One empty chrome cell of a by() grid (WP-30 P1.15a, D-28a).

    A bare ``bokeh.models.Plot`` -- never a ``figure``, so every helper
    that collects figures still sees panels only -- one pixel of frame,
    as tall as its text rows and as wide as the grid, with no axis, grid,
    tool or toolbar, styled by the scheme's graph region.  It carries one
    invisible ``Span`` (``dash_by_anchor``): measured on bokeh 3.9.0, a
    Plot with no renderer logs W-1000 (MISSING_RENDERERS) once per cell.
    """
    from bokeh.models import Plot, Range1d, Span
    cell = Plot(name=name, frame_height=1, height_policy="fit",
                width_policy="max", toolbar_location=None,
                outline_line_color=None, min_border=0,
                x_range=Range1d(0, 1), y_range=Range1d(0, 1))
    if scheme is not None:
        scheme.apply_to_figure(cell)
    cell.outline_line_color = None
    cell.background_fill_color = cell.border_fill_color
    cell.add_layout(Span(location=0, dimension="width", visible=False,
                         name="dash_by_anchor"))
    return cell


def _dash_by_beside_cell(scheme, name, title, side):
    """A by() text beside the panels (WP-41 BY-18): a bare ``Plot`` named
    *name*, one pixel of frame, as tall as the panel rows it spans, whose
    one axis on *side* (``"right"`` or ``"left"``) writes *title*'s text
    horizontally at the middle of its frame in *title*'s font, size and
    colour (frames aligned, so the text is centred on the panels' plot
    regions, as twoway centres it)."""
    from bokeh.models import FixedTicker, LinearAxis, Plot, Range1d
    cell = Plot(name=name, frame_width=1, width_policy="min",
                height_policy="max", toolbar_location=None,
                outline_line_color=None, min_border=0,
                x_range=Range1d(0, 1), y_range=Range1d(0, 1))
    if scheme is not None:
        scheme.apply_to_figure(cell)
    cell.outline_line_color = None
    cell.background_fill_color = cell.border_fill_color
    ax = LinearAxis(ticker=FixedTicker(ticks=[0.5]),
                    major_label_overrides={0.5: str(title.text or "")},
                    axis_line_color=None, major_tick_line_color=None,
                    minor_tick_line_color=None, major_tick_in=0,
                    major_tick_out=0, major_label_standoff=0,
                    major_label_text_font_size=title.text_font_size,
                    major_label_text_color=title.text_color,
                    major_label_text_font_style=title.text_font_style,
                    major_label_text_font=title.text_font,
                    major_label_text_baseline="middle")
    cell.add_layout(ax, side)
    cell.grid.visible = False
    # One invisible renderer, as _dash_by_text_cell's: a Plot with none
    # logs W-1000 (MISSING_RENDERERS) at build.
    from bokeh.models import Span
    cell.add_layout(Span(location=0, dimension="width", visible=False,
                         name="dash_by_anchor"))
    return cell


def _dash_by_chrome(graph_opts, by_vars, var_labels, scheme=None, seen=None,
                    key=""):
    """``{"head": cell or None, "foot": cell or None, "ring0": cell or
    None}``: a by() graph's overall text, drawn once over its panels
    (WP-30 P1.15a, D-28a); "ring0" is the row of its ring(0) boxes at
    clocks 4-8, between the panels and the x title (S3 batch 4).

    by()'s own title(), subtitle(), note() and caption()
    (:func:`_dash_by_text_options`) in the scheme's title, subtitle, note
    and caption boxes, and twoway's default note ``Graphs by <list>``
    (:func:`_dash_by_note_list`), which a typed note() replaces, leads or
    follows and ``note("")`` removes (bygraph_g.class:204-205; probes p11,
    p12, p13, a04, a05, a07, a08).  A box goes to the head cell (above the
    panels) or the foot cell (below) by its scheme position, so
    economist's note sits in the head, as its title's band.  A cell that
    holds no text is None.  The texts are raw: S09's canvas-text pass
    (``_dash_by_chrome_figures``) finishes them.

    D80 batch 14: its notes are raised at a place of their own (panel
    ``"by"``), so by()'s own title prints its colour's note where the
    graph's title() printed the same one on every panel, as twoway prints
    both (note_count_truth.json bytext
    title(T,color(bogus))+title(U,color(bogus))|by2: 3); the place is
    given back before returning.
    """
    _place0 = getattr(_DASH_NOTE_PLACE, "panel", None)
    _dash_note_place(panel="by")
    go = graph_opts or {}
    o = _dash_by_text_options(go.get("by"))
    boxes = {"subtitle": o["subtitle"], "note": o["note"],
             "caption": o["caption"]}
    defaults = {"note": "Graphs by " + _dash_by_note_list(by_vars, var_labels)}
    head = _dash_by_text_cell(scheme, "dash_by_head")
    foot = _dash_by_text_cell(scheme, "dash_by_foot")
    beside = {}
    if o["title"]:
        # WP-41 BY-24a: at clocks 5, 6 and 7 twoway draws by()'s title
        # below the panels, outermost, under the note (by_text_truth.json
        # bp43-bp45: X at y 3059.9, the note at 2883.7); the foot cell
        # takes it there, its ring placing it last.
        _tt, _to = _dash_textbox(o["title"], "title", seen, key)
        cell = head
        _clock = None
        if _to and "position" in _to:
            _pl = _dash_textbox_position(
                _to, scheme.text_clock["title"] if scheme is not None
                else 12, scheme.text_ring["title"] if scheme is not None
                else 7, "center", "title", note=False)
            if _pl.get("mode") == "side":
                _clock = _pl.get("clock")
            if _clock in (5, 6, 7):
                cell = foot
        if _clock in (2, 3, 4, 8, 9, 10):
            # WP-41 BY-18: at 2-4 and 8-10 o'clock twoway draws by()'s
            # title right or left of the panels, centred on their plot
            # regions (by_layout_truth.json Y13: T at x 5215 of 5400,
            # y 1530.8 on regions 290.6 .. 2674.2; Y13b at x 185): a cell
            # of its own beside the array, in the title's style.
            sd = "right" if _clock <= 4 else "left"
            tmp = _dash_by_text_cell(scheme, "dash_by_tmp")
            _t = tmp.title
            _t.text = _tt
            _dash_textbox_style(
                _t, {k: v for k, v in _to.items()
                     if k not in ("position", "ring")}, tmp, scheme,
                "title", base_size=_t.text_font_size,
                base_color=_t.text_color)
            beside[sd] = _dash_by_beside_cell(
                scheme, "dash_by_%stext" % sd[0], _t, sd)
        else:
            cell.title.text = _tt
            _dash_figure_title(cell, {"title": o["title"]}, seen, key)
            if cell is head and not (_to and "ring" in _to):
                # twoway's title row is the text and its margins, 0.061
                # of the graph's height (by_text_truth.json bp41: the
                # panel labels 454.7 of 3240, 258.2 without a title,
                # bp01), where the cell's line box, Bokeh's 10 px
                # standoff and the grid's row gap made 0.106: no
                # standoff, as the foot's texts have none (0.079), and
                # the cell reaches 8 px down into the row gap (the width
                # scale follows).  The host is no taller than its row, so
                # the reach is a height as well as a margin.
                from bokeh.models import Title as _HT
                for _m in [head.title] + list(head.above):
                    if isinstance(_m, _HT) and _m.text == _tt:
                        _m.standoff = 0
                # ...and its text stands 9 of 432 px higher than the
                # cell's line box puts it (pair by-title-place, BUGS.md
                # 10dec2026), as the panel grid's does below.
                head.styles = {
                    **dict(head.styles or {}),
                    "margin-bottom": "calc(-8px * var(--dash-by-k, 1))",
                    "height": "calc(100% + 8px * var(--dash-by-k, 1))",
                    "max-height": "none",
                    "position": "relative",
                    "top": "calc(-8.40px * var(--dash-by-k, 1))"}
    # WP-41 BY-18: by()'s subtitle(), note() and caption() at 2-4 or 8-10
    # o'clock beside the panels too (by_text_truth.json bp66, bp67: the
    # note X at x 5236.5 and 163.5 of 5400, centred on the plot regions),
    # one text a side, the title first; at ring(0), at 3 and 9 o'clock
    # (S3 batch 4).
    for k in ("subtitle", "note", "caption"):
        raw = boxes.get(k)
        if not raw:
            continue
        _kt, _ko = _dash_textbox(raw, k, seen, key)
        if not _kt or not _ko or "position" not in _ko or \
                "prefix" in _ko or "suffix" in _ko:
            continue
        _pl = _dash_textbox_position(
            _ko, scheme.text_clock[k] if scheme is not None else 12,
            scheme.text_ring[k] if scheme is not None else 1, "center", k,
            note=False)
        _clock = _pl.get("clock") if _pl.get("mode") == "side" else None
        if _pl.get("mode") == "inside" and _pl.get("clock") in (3, 9):
            # S3 batch 4: at ring(0) and 3 or 9 o'clock twoway draws the
            # text at the array's side, at its middle (by_text_truth.json
            # bp71: NNN ending at x 5267.2 of 5400, y 1581.6 of 3240, the
            # plot regions' middle), not on the foot row.
            _clock = _pl.get("clock")
        if _clock not in (2, 3, 4, 8, 9, 10):
            continue
        sd = "right" if _clock <= 4 else "left"
        if sd in beside:
            continue
        tmp = _dash_by_text_cell(scheme, "dash_by_tmp")
        _t = tmp.title
        if scheme is not None:
            _t.text_font_size, _t.text_color = {
                "subtitle": (scheme.subtitle_font_size,
                             scheme.subtitle_color),
                "caption": (scheme.caption_font_size, scheme.caption_color),
                "note": (scheme.note_text_font_size,
                         scheme.note_text_color)}[k]
        _t.text_font_style = "normal"
        _t.text = _kt
        _dash_textbox_style(
            _t, {q: v for q, v in _ko.items()
                 if q not in ("position", "ring")}, tmp, scheme, k,
            base_size=_t.text_font_size, base_color=_t.text_color)
        beside[sd] = _dash_by_beside_cell(
            scheme, "dash_by_%stext" % sd[0], _t, sd)
        boxes = dict(boxes, **{k: ""})
        if k == "note":
            # The text given replaces "Graphs by", as a note() does.
            defaults = {}
    _dash_text_annotations(head, boxes, seen, key, scheme, defaults=defaults,
                           sides=("above",), ring0=True)
    _dash_text_annotations(foot, boxes, seen, key, scheme, defaults=defaults,
                           sides=("below",), ring0=True)
    # S3 batch 4: a ring(0) box at clocks 4-8 on a row of its own between
    # the panels and the x title (_dash_by_frame_grid), as twoway draws it
    # over the array's foot, above the x title (by_text_truth.json bp68).
    inner = _dash_by_text_cell(scheme, "dash_by_ring0")
    _dash_text_annotations(inner, boxes, seen, key, scheme,
                           defaults=defaults, sides=("inner",), ring0=True)
    from bokeh.models import Title as _Title
    for _m in list(foot.below) + list(inner.below):
        # WP-41 41-05: the note and caption under the panels sit on the
        # x title's row, as twoway's (G_by_stcolor: the note's baseline
        # 30.2 px under the x title's at 1400 x 840); Bokeh's 10 px
        # standoff between the cell's frame and the text added to it.
        if isinstance(_m, _Title):
            _m.standoff = 0
    # WP-41 BY-12: by()'s t2title and t1title are rows under the head's
    # frame (t1 nearest the panels) and b2title a row over the foot's
    # (nearest them), as twoway draws them (by_text_truth.json bp74,
    # bp76), each a Title named dash_by_<option>.
    for cell, k, sd, ring in ((head, "t2title", "below", 1),
                              (head, "t1title", "below", 2),
                              (foot, "b2title", "above", 1)):
        if not o.get(k):
            continue
        text, topts = _dash_textbox(o[k], k, seen, key)
        if not text:
            continue
        style = "subheading" if k != "t2title" else "body"
        if scheme is not None:
            style = scheme.edge_title_styles.get(k, style)
            size_d, color_d = (scheme.textbox_style(style)
                               or (scheme.subheading_font_size,
                                   scheme.subheading_color))
        else:
            d = _DASH_TEXTBOX_DEFAULTS[
                "subtitle" if style == "subheading" else "caption"]
            size_d, color_d = f"{d['size']:g}px", d["color"]
        m = _dash_textbox_draw(cell, k, text, topts, scheme,
                               {"mode": "side", "side": sd,
                                "align": "center", "ring": ring,
                                "clock": 12 if sd == "below" else 6},
                               base_size=size_d, base_color=color_d)
        m.name = "dash_by_" + k
    # WP-32: by()'s own spanned boxes are placed on the whole by() graph,
    # as twoway places them (measured 19oct2026: the title at 2700 of
    # 5400, 2251.3 without; the note at 132.8, 245.4 without).
    # Without span (BUGS.md "Without span by()'s title, note and caption
    # were placed on their cell, not on the panels"), on the panels plus
    # their axes (measured 19oct2026: the title at the x title's centre,
    # 2251.3 of 5400; the note at the panels' left plus its margin, 245.4;
    # caption(, pos(5)) ending at their right less it, 4257.4).
    from bokeh.models import Title
    for cell in (head, foot, inner):
        _dash_span_keep(cell, ref="grid")
        cb = next((c for c in cell.js_property_callbacks.get(
            "change:" + _DASH_SPAN_KEYS[0], [])
            if getattr(c, "code", None) == _DASH_SPAN_JS), None)
        done = {id(it[0]) for it in (cb.args.get("items", [])
                                     if cb is not None else [])}
        for sd in ("above", "below"):
            ms = list(getattr(cell, sd))
            if sd == (cell.title_location or "above"):
                ms.append(cell.title)
            for m in ms:
                if (isinstance(m, Title) and str(m.text or "")
                        and id(m) not in done):
                    done.add(id(m))
                    _dash_span(cell, m, "title", sd,
                               str(m.align or "left"), m.offset or 0.0,
                               ref="panels")
        # A box at the panels' or the graph's end keeps its text box's
        # margin inside that end, as twoway places it (BUGS.md "A by()
        # note or caption sat at the panels' end without its margin";
        # measured 19oct2026: the note at the panels' left 226.0 plus
        # 19.4 of 3240, stcolor's vsmall 0.6; spanned, at the graph
        # region's 113.4 plus 19.4).  A box with a padding of its own
        # (margin(), box) keeps that instead.
        cb = next((c for c in cell.js_property_callbacks.get(
            "change:" + _DASH_SPAN_KEYS[0], [])
            if getattr(c, "code", None) == _DASH_SPAN_JS), None)
        if cb is not None:
            items = []
            for it in cb.args.get("items", []):
                it = list(it) + [0.0] * (7 - len(it))
                m = it[0]
                tags = [str(t) for t in (getattr(m, "tags", None) or [])]
                opt = tags[1] if len(tags) > 1 and tags[0] == \
                    "dash_textbox" else "title"
                if it[1] == "title" and it[3] in ("left", "right") and \
                        not getattr(m, "padding", 0):
                    rel = _dash_textbox_margin_rel(scheme, opt)
                    if rel is not None:
                        it[6] = float(rel[0 if it[3] == "left" else 1])
                items.append(it)
            cb.args = dict(cb.args, items=items)
    out = {("rtext" if sd == "right" else "ltext"): c
           for sd, c in beside.items()}
    for part, cell in (("head", head), ("foot", foot), ("ring0", inner)):
        # A cell that holds no text is None.
        texts = bool(str(getattr(cell.title, "text", "") or "")) or any(
            type(m).__name__ in ("Title", "Label")
            for m in list(cell.above) + list(cell.below) + list(cell.center))
        out[part] = cell if texts else None
    _dash_note_place(panel=_place0)
    if out.get("foot") is not None \
            and _dash_panel_grid(graph_opts) is not None \
            and _dash_by_is_combine(go.get("by")):
        # (a by() graph on the panel grid -- roccomp's separate -- keeps
        # by()'s own note row)
        # WP-54 TR-54.9a: graph combine has no panel margin between its
        # bottom title and its note (gl_plain: the title at 0.907 of the
        # height, the note at 0.954), where the grid's row gap stood
        # (0.872): the foot's row is that gap shorter, and the panels
        # that much taller.
        _back, _gap = _dash_by_grid_foot_gap(go.get("by"), "foot")
        out["foot"].styles = {
            **dict(out["foot"].styles or {}),
            "margin-top": "calc(%.2fpx * var(--dash-by-k, 1))" % -_back,
            # the note itself keeps its place under the title
            "position": "relative",
            # ...less what the bottom title's row could not take back
            # (_dash_by_grid_foot_lost: its row is then no row at all)
            # and plotregion(margin()) is above it.
            "top": "calc(%.2fpx * var(--dash-by-k, 1))" % (
                0.75 * _gap - _dash_by_grid_foot_lost(go.get("by"))[0]
                + ((_dash_by_grid_band(go.get("by"), scheme) or {}).get(
                    "margin") or [0.0] * 3)[2])}
    if out.get("head") is not None and "margin-bottom" in dict(
            out["head"].styles or {}) \
            and _dash_panel_grid(graph_opts) is not None \
            and _dash_by_is_combine(go.get("by")):
        # (a by() graph on the panel grid -- marginsplot's bydimension()
        # -- keeps by()'s own title row, set above)
        # WP-54 54-11: graph combine's title row has no panel margin
        # under it either (``gladder mpg, title(Ladder)`` moves the
        # panels 196.3 of 3240 down, as by()'s title moves its panels):
        # the head reaches down by by()'s 8 px and by what the grid's
        # row gap exceeds by()'s (two panel margins, by()'s 1.2 units
        # each); and its text stands 12 of 432 px higher than the cell's
        # line box puts it (pairs gl-fraction and t-gl, 10dec2026).
        _bo = _dash_by_grid_options(go.get("by"))
        _sd = _dash_by_combine_sides(_bo)
        # ... less what a typed imargin() adds to the top margin, which
        # stands between the title and the panels.
        _reach = 8.0 + max(-8.0, (
            _sd[2] + _sd[3] - 2.4
            - (_sd[3] - _dash_by_combine_margin(_bo)))
            * OptionTranslator.PT_PER_RS * OptionTranslator.PX_PER_PT)
        out["head"].styles = {
            **dict(out["head"].styles or {}),
            "margin-bottom": "calc(-%.2fpx * var(--dash-by-k, 1))" % _reach,
            "height": "calc(100%% + %.2fpx * var(--dash-by-k, 1))" % _reach,
            "position": "relative",
            # (plotregion(margin()) is under it)
            "top": "calc(-%.2fpx * var(--dash-by-k, 1))" % (11.2 + ((
                _dash_by_grid_band(go.get("by"), scheme) or {}).get(
                    "margin") or [0.0] * 4)[3])}
    return out


def _dash_by_band_sheet(grid, by_raw, scheme, inner_fill):
    """Paint a panel grid's plotregion() band (:func:`_dash_by_grid_band`)
    on *grid*: one box under the panels' cells, reaching past them by
    each panel's own margin (in *inner_fill*, the panels' graph region)
    and by the band's width (its border, in plotregion()'s colour), with
    the width scale.  A stylesheet tagged ``dash_by_band``; only numbers
    and colours dash resolved reach it.  Returns the sheet, or None."""
    from bokeh.models import InlineStyleSheet
    band = _dash_by_grid_band(by_raw, scheme)
    if not band or not band["fill"]:
        return None
    cells = [tuple(c) for c in (grid.children or [])
             if not str(getattr(c[0], "name", "") or "").startswith(
                 "dash_by_")]
    if not cells or not _DASH_HEX_RE.fullmatch(band["fill"]) \
            or not _DASH_HEX_RE.fullmatch(str(inner_fill or "")):
        return None
    r0 = min(int(c[1]) for c in cells)
    c0 = min(int(c[2]) for c in cells)
    r1 = max(int(c[1]) + (int(c[3]) if len(c) >= 5 else 1) for c in cells)
    c1 = max(int(c[2]) + (int(c[4]) if len(c) >= 5 else 1) for c in cells)

    def k(v):
        return "calc(%.2fpx * var(--dash-by-k, 1))" % v
    m, i = band["margin"], band["inner"]
    # sides are l r b t; CSS order top right bottom left
    order = (3, 1, 2, 0)
    css = (":host > .bk-GridBox::before{content:\"\";grid-row:%d / %d;"
           "grid-column:%d / %d;pointer-events:none;border-style:solid;"
           "border-color:%s;background-color:%s;border-width:%s;"
           "margin:%s;}" % (
               r0 + 1, r1 + 1, c0 + 1, c1 + 1, band["fill"],
               str(inner_fill).lower(),
               " ".join(k(m[j]) for j in order),
               " ".join(k(-(m[j] + i[j])) for j in order)))
    sheet = InlineStyleSheet(css=css, tags=["dash_by_band"])
    grid.stylesheets = list(grid.stylesheets) + [sheet]
    return sheet


def _dash_by_frame_grid(grid, chrome, ncols):
    """Frame a by() graph's panel grid with its chrome cells (WP-30
    P1.15a, D-28a): the head cell spans every column above the panels,
    the foot cell below them; returns *grid*.

    The grid is still made by ``gridplot()``, so its one merged toolbar and
    its SaveTool (``_dash_name_save``) save the panels with their overall
    text.  Measured in headless Chrome (bokeh 3.9.0): at 900 px the head,
    panels and foot are drawn top to bottom over the grid's width, and
    below the stacking width ``_dash_reflow`` stacks them in that order with
    no sideways scroll.  Children of 3 or 5 places are kept.  S48 calls
    this after placing the panels.
    """
    if not chrome or not (chrome.get("head") or chrome.get("foot")
                          or chrome.get("ring0")):
        return grid
    head, foot = chrome.get("head"), chrome.get("foot")
    inner = chrome.get("ring0")
    ncols = max(1, int(ncols or 1))
    off = 1 if head is not None else 0
    kids, last = [], -1
    for child in list(grid.children or []):
        child = tuple(child)
        row = int(child[1])
        span = int(child[3]) if len(child) >= 5 else 1
        last = max(last, row + span - 1)
        kids.append((child[0], row + off) + child[2:])
    if inner is not None:
        # S3 batch 4: by()'s ring(0) row right under the panels, over the
        # x title and whatever lies below them.
        at = 1 + max([int(c[1]) + (int(c[3]) if len(c) >= 5 else 1) - 1
                      for c in kids if not str(getattr(
                          c[0], "name", "") or "").startswith("dash_by_")]
                     or [last + off])
        moved = []
        for c in kids:
            span = int(c[3]) if len(c) >= 5 else 1
            if int(c[1]) >= at:
                c = (c[0], int(c[1]) + 1) + c[2:]
            elif int(c[1]) + span > at and len(c) >= 5:
                c = c[:3] + (span + 1,) + c[4:]
            moved.append(c)
        kids = moved + [(inner, at, 0, 1, ncols)]
        last += 1
    out = []
    if head is not None:
        out.append((head, 0, 0, 1, ncols))
    out.extend(kids)
    if foot is not None:
        out.append((foot, last + 1 + off, 0, 1, ncols))
    grid.children = out
    return grid


def _dash_by_chrome_figures(figures, facet_map):
    """``{"<name>__by__head": cell, "<name>__by__foot": cell}`` (and
    ``"<name>__by__ring0"``, S3 batch 4) for every
    by() graph of *facet_map* whose first panel in *figures* carries
    chrome cells (``fig._dash_by_chrome``; WP-30 P1.15a, D-28b), so the
    canvas-text pass reaches them; ``key.split("__by__")[0]`` is the graph.
    """
    out = {}
    for name, entries in (facet_map or {}).items():
        first = next((figures[fk] for fk, _ in entries if fk in figures),
                     None)
        chrome = getattr(first, "_dash_by_chrome", None) if first is not None \
            else None
        if not chrome:
            continue
        for part in ("head", "foot", "ring0"):
            if chrome.get(part) is not None:
                out[f"{name}__by__{part}"] = chrome[part]
    return out


# ---- by()'s shared axes and keys (WP-30 P1.15c) ------------------------------

def _dash_by_axes_options(by_raw, scheme=None):
    """``{"flags", "legend", "clegend", "plegend", "compact"}``: what a
    by() string asks of the shared axes, titles and keys (WP-30 P1.15c), as
    bygraph_g.class parse_settings reads it.

    ``flags`` starts from the scheme's ``yesno by_*`` keys
    (``SchemeParser.by_flags``, s2color's ``_DASH_BY_FLAG_DEFAULTS``
    without one) plus ``indiv_legends`` (no); ``compact`` and
    ``style(compact)`` clear ``edgelabel`` (bygraphstyle-compact.style);
    then each word of ``_DASH_BY_AXES_SPELLINGS`` sets its flag and its
    ``no`` form clears it, a positive word winning over its ``no`` form
    whatever their order (yesno.class ``set_xor``; probes ``iyaxes
    noiyaxes`` and ``noiyaxes iyaxes``).  ``legend``/``clegend`` are the
    merged arguments of every ``legend()``/``clegend()`` copy, in order,
    then ``legloc()``/``clegloc()``'s; ``plegend`` plegend()'s then
    plegloc()'s (WP-41 BY-13).
    Case-sensitive, through ``_dash_by_word``; linear; never raises."""
    base = getattr(scheme, "by_flags", None) or _DASH_BY_FLAG_DEFAULTS
    flags = {k: bool(base.get(k, v)) for k, v in
             _DASH_BY_FLAG_DEFAULTS.items()}
    flags["indiv_legends"] = False
    out = {"flags": flags, "legend": "", "clegend": "", "plegend": "",
           "compact": False}
    try:
        text = by_raw if isinstance(by_raw, str) else str(by_raw or "")
    except Exception:  # noqa: BLE001 -- any object at all
        return out
    _, comma, subs = text.partition(",")
    if not comma:
        return out
    yes, no, legs, clegs = set(), set(), [], []
    # WP-41 BY-13: legloc(), clegloc() and plegloc() follow their key's
    # copies, as twoway passes `legend' `legloc' to SetLegend (and so on);
    # a sub-option's first copy wins there (measured: legend(pos(6))
    # legloc(pos(12)) is below, by_chrome_truth.json K13).
    locs, clocs, plegs, plocs = [], [], [], []
    for tok in _dash_by_tokens(subs.strip()):
        row, _typed, paren, arg = _dash_by_word(tok)
        if row is None:
            continue
        if paren:
            if row == "legend":
                legs.append(arg)
            elif row == "clegend":
                clegs.append(arg)
            elif row == "legloc":
                locs.append(arg)
            elif row == "clegloc":
                clocs.append(arg)
            elif row == "plegend":
                plegs.append(arg)
            elif row == "plegloc":
                plocs.append(arg)
            elif row == "style" and arg.strip() == "compact":
                out["compact"] = True
            continue
        if row == "compact":
            out["compact"] = True
        elif row in _DASH_BY_AXES_SPELLINGS:
            if row.startswith("no") and row[2:] in _DASH_BY_AXES_FLAG:
                no.add(_DASH_BY_AXES_FLAG[row[2:]])
            elif row in _DASH_BY_AXES_FLAG:
                yes.add(_DASH_BY_AXES_FLAG[row])
    if out["compact"]:
        flags["edgelabel"] = False
    for k in no - yes:
        flags[k] = False
    for k in yes:
        flags[k] = True
    out["legend"] = " ".join(a.strip() for a in legs + locs if a.strip())
    out["clegend"] = " ".join(a.strip() for a in clegs + clocs
                              if a.strip())
    out["plegend"] = " ".join(a.strip() for a in plegs + plocs
                              if a.strip())
    return out


def _dash_by_axis_flags(positions, opts):
    """Per panel, which of its axes, labels, ticks and titles twoway draws
    (WP-30 P1.15c; bygraph_g.class set_axes_shown, set_axes_titles,
    set_axes_labels, set_axes_ticks, set_outer_axes :916-992 and
    set_outer_axes_edges_only :999-).

    *positions* maps each panel index to its drawn ``(row, col)``.  An
    axis on a side (``left``, ``right``, ``below``, ``above``) is drawn
    on every panel when its letter's ``indiv_*axes`` is on or the letter
    is rescaled (``opts["rescaled"]``; parse_settings turns indiv_*axes on
    for it); otherwise, unless ``indiv_as_whole``, by the outer rule: with
    ``edgelabel``, the left axis on the leftmost panel of each row, the
    right one on the rightmost, the bottom axis on the lowest panel of
    each column and the top one on the highest (probe p06: a panel above
    a hole keeps its x axis); without it, only the panels on the grid's
    outer edge (p23, p24).  ``ylab``/``ytick``/``xlab``/``xtick`` are the
    ``indiv_*labels``/``indiv_*ticks`` flags, which twoway sets on every
    axis; ``ytitle``/``xtitle`` whether a drawn axis keeps its title
    (``indiv_*titles``).  ``y``/``y2``/``x``/``x2`` alias the left, right,
    bottom and top sides.  Pure; never raises."""
    opts = opts or {}
    fl = dict(_DASH_BY_FLAG_DEFAULTS, indiv_legends=False)
    fl.update(opts.get("flags") or {})
    resc = set(opts.get("rescaled") or ())
    pos = {}
    for k, rc in dict(positions or {}).items():
        try:
            pos[k] = (int(rc[0]), int(rc[1]))
        except (TypeError, ValueError, IndexError):
            continue
    whole = bool(fl.get("indiv_as_whole"))
    indiv = {d: bool(fl.get("indiv_%saxes" % d)) or d in resc
             for d in ("x", "y")}
    out = {}
    if not pos:
        return out
    rows = [r for r, _ in pos.values()]
    cols = [c for _, c in pos.values()]
    rmin, rmax, cmin, cmax = min(rows), max(rows), min(cols), max(cols)
    edge = bool(fl.get("edgelabel"))
    for k, (r, c) in pos.items():
        if edge:
            in_row = [cc for rr, cc in pos.values() if rr == r]
            in_col = [rr for rr, cc in pos.values() if cc == c]
            left, right = c == min(in_row), c == max(in_row)
            below, above = r == max(in_col), r == min(in_col)
        else:
            left, right = c == cmin, c == cmax
            below, above = r == rmax, r == rmin
        f = {}
        for side, d, outer in (("left", "y", left), ("right", "y", right),
                               ("below", "x", below), ("above", "x", above)):
            f[side] = indiv[d] or (
                not whole and bool(fl.get("outer_%saxes" % d)) and outer)
        f["y"], f["y2"], f["x"], f["x2"] = (f["left"], f["right"],
                                            f["below"], f["above"])
        for d in ("x", "y"):
            f[d + "lab"] = bool(fl.get("indiv_%slabels" % d))
            f[d + "tick"] = bool(fl.get("indiv_%sticks" % d))
            f[d + "title"] = bool(fl.get("indiv_%stitles" % d))
        out[k] = f
    return out


def _dash_by_axis_side(fig, axis):
    """The side list of *fig* (``left``, ``right``, ``below``, ``above``)
    that holds *axis*, or None."""
    for side in ("left", "right", "below", "above"):
        if any(m is axis for m in (getattr(fig, side, None) or ())):
            return side
    return None


def _dash_by_outer_axes(figs, positions, opts):
    """Draw each by() panel's axes as twoway does (WP-30 P1.15c): hide the
    axes ``_dash_by_axis_flags`` does not draw, take labels and ticks off
    a drawn axis whose flags say so, and clear every per-panel axis title
    twoway does not draw, an axis-2 title included unless ``i*titles``
    keeps it (probe p27).  Ranges and tickers are never touched.

    Returns ``{"y", "x", "hidden", "restore"}``: panel 1's primary y and x
    titles, read before clearing (the text twoway puts in l1title and
    b1title, ``.graphs[1].get_axis_title``); and, for the stacked view,
    every axis changed, each with ``(axis, visible, label)`` as drawn when
    wide, and ``restore`` its title as built."""
    flags = _dash_by_axis_flags(positions, opts)
    out = {"y": "", "x": "", "hidden": [], "restore": []}
    if not figs:
        return out
    for d, attr in (("y", "y_range_name"), ("x", "x_range_name")):
        prim = _dash_primary_axes(getattr(figs[0], d + "axis"), attr)
        if prim:
            out[d] = str(prim[0].axis_label or "")
    for i, fig in enumerate(figs):
        f = flags.get(i)
        if f is None:
            continue
        for d in ("y", "x"):
            for ax in list(getattr(fig, d + "axis") or ()):
                side = _dash_by_axis_side(fig, ax)
                if side is None:
                    continue
                label = ax.axis_label
                was = bool(ax.visible)
                drawn = bool(f[side]) and was
                keep_title = drawn and bool(f[d + "title"])
                if not drawn and ax.visible:
                    ax.visible = False
                if drawn:
                    if not f[d + "lab"]:
                        ax.major_label_text_font_size = "0px"
                    if not f[d + "tick"]:
                        ax.major_tick_in = 0
                        ax.major_tick_out = 0
                        ax.minor_tick_in = 0
                        ax.minor_tick_out = 0
                if not keep_title and label:
                    ax.axis_label = None
                if ax.visible is not True or ax.axis_label != label:
                    out["hidden"].append(ax)
                    out["restore"].append(
                        [bool(ax.visible), ax.axis_label,
                         None if label is None else str(label), was])
    return out


def _dash_by_cell(scheme, name, frame=(1, 1)):
    """One side cell of a by() grid (WP-30 P1.15c): a bare ``Plot`` built
    as S28's ``_dash_by_text_cell`` builds one (no axis, grid, tool or
    toolbar, the scheme's region fill), named *name* -- one of
    ``dash_by_ytitle``, ``dash_by_xtitle``, ``dash_by_legend``,
    ``dash_by_clegend`` -- with a frame of
    ``(width, height)`` px; a 1-px dimension fits its content, the other
    fills the grid track.  A ``(width, None)`` cell fills its track's
    height with no frame height; every other cell keeps the 1-px frame
    its content fits (WP-34 VF-2: the left y title, a vertical legend and
    the default colour key kept ``_dash_by_text_cell``'s frame_height 1,
    so their canvas was 1 px tall and the title was never painted)."""
    cell = _dash_by_text_cell(scheme, name)
    # Built after the canvas-text pass: the cell's own empty title is
    # finished as it stands (it holds no text to finish).
    if cell.title is not None:
        setattr(cell.title, _DASH_GRAPH_TEXT_DONE, True)
    fw, fh = frame
    if fw:
        cell.frame_width = int(fw)
        cell.width_policy = "fit"
        cell.height_policy = "max" if fh is None else "fit"
        if fh is None:
            cell.frame_height = None
    if fh:
        cell.frame_height = int(fh)
    return cell


def _dash_by_title_cell(scheme, name, text, side, axis):
    """A title cell holding *text* on *side*, styled as panel 1's axis
    title *axis* was (its finished font, size, colour and style)."""
    from bokeh.models import Title
    cell = _dash_by_cell(scheme, name,
                         (1, None) if side in ("left", "right")
                         else (None, 1))
    kw = {}
    for src, dst in (("axis_label_text_font_size", "text_font_size"),
                     ("axis_label_text_color", "text_color"),
                     ("axis_label_text_font_style", "text_font_style"),
                     ("axis_label_text_font", "text_font"),
                     ("axis_label_text_alpha", "text_alpha")):
        v = getattr(axis, src, None) if axis is not None else None
        if v is not None:
            kw[dst] = v
    # WP-45 GW-6: an upright title's box is its text, flush with the
    # graph region's edge, as twoway draws by()'s y title (bp40: its
    # 112.56 units from the margin at 113.4 to the panels at 226.0) and
    # r1title/r2title (bp75: R2 ending at the margin); WP-41 41-05: the x
    # title's too, the panels' bottom margin its only gap (G_by_stcolor:
    # its baseline 768.4 px of 840 at 1400, the plot regions' foot 693.3).
    kw["standoff"] = 0
    title = Title(text=str(text), align="center", name=name + "_text", **kw)
    setattr(title, _DASH_GRAPH_TEXT_DONE, True)
    if name in ("dash_by_r1title", "dash_by_r2title"):
        # by()'s own r1title() and r2title() read upward, as twoway draws
        # them (WP-43 LT-19, e_by_r_dir; 41-02's hand-back).
        title = _dash_edge_title_up(title)
    cell.add_layout(title, side)
    if side in ("above", "below"):
        # WP-45 GW-6: centred on the panels' box, from one y-title size
        # right of the y title's cell to the panels' columns' end, as
        # twoway centres by()'s x title (2251.29 of 5400 on 226.0 ..
        # 4276.8), not on the x title's own cell.
        _dash_span(cell, title, "title", side, "center", 0.0, ref="panels")
    # Centred on the panels, as twoway centres its shared axis titles
    # (BUGS.md "A by() panel row was taller than its panels"; measured
    # 19oct2026: the y title at 1499.34 of 3240 on the panels' box 113.4
    # .. 2885.3), not on their plot regions: BokehJS aligns a grid
    # child's frame with its neighbours' frames unless told not to.
    cell.frame_align = False
    return cell


#: The properties a by() panel's y axis keeps when it moves into its
#: row's outer axis cell (WP-41 VF-6): everything it was drawn with but
#: its title, visibility, name, range and callbacks.
_DASH_BY_YAXIS_SKIP = frozenset({
    "axis_label", "visible", "name", "y_range_name", "x_range_name",
    "js_property_callbacks", "js_event_callbacks", "subscribed_events",
    "tags", "syncable"})


#: BokehJS's default tick-label standoff, in px at size 1, which dash
#: keeps for twoway's tickgap (``_DASH_TICKGAP_PT``; labgap() moves it).
_DASH_BOKEH_LABEL_STANDOFF = 5.0

#: The outer y axis cell's frame, in page px at every width: its axis is
#: drawn on the frame's left edge, a pixel before its panel's plot region.
_DASH_BY_YAXIS_FRAME_PX = 1.0


def _dash_by_tw_span(axis):
    """``(span, font_pt)``: twoway's room from *axis*'s tick labels to its
    plot region, the tick out and the tickgap in px as the axis is drawn
    now (D80 batch 9), and its tick labels' size then, or None.  The
    scheme's unrounded tick length (tiny's 5.33 px, which Bokeh's whole
    pixels draw as 5) and tickgap (half_tiny, 2 pt) when the axis keeps
    them (``_dash_scheme_look``); a tlength() or labgap() of its own
    moves them by what it moved the axis's whole px."""
    T = OptionTranslator
    try:
        f1 = T.css_to_pt(axis.major_label_text_font_size)
    except Exception:  # noqa: BLE001
        f1 = None
    if not f1:
        return None
    look = getattr(axis, "_dash_scheme_look", None) or {}
    t_out = float(getattr(axis, "major_tick_out", 0) or 0)
    t_in = float(getattr(axis, "major_tick_in", 0) or 0)
    tick = t_out
    L = look.get("tick_length")
    if isinstance(L, (int, float)) and t_in == 0 and t_out > 0 and \
            int(round(float(L))) == int(t_out):
        tick = float(L)
    gap = float(look.get("tickgap") or (8.0 / 3.0)) + float(
        getattr(axis, "major_label_standoff", 0) or 0) \
        - _DASH_BOKEH_LABEL_STANDOFF
    return (max(0.0, tick + gap), float(f1))


def _dash_by_yaxis_span(children):
    """Each outer y axis cell's tick labels twoway's room from its panels'
    plot region (D80 batch 9; by_layout_truth.json Y11d: the labels end
    57.37 of 5400 units, 14.87 px at 1400 px, before the region, the
    tick 38.30 and the gap 19.07): the cell's axis keeps its tick and
    takes the rest of the span recorded at its copy
    (``_dash_by_tw_span``), times the size its labels have taken since
    (by()'s multiplier, scale()), as its label standoff, less the cell's
    frame pixel; the width scale draws it from that exact length
    (``_dash_ws_exact``).  Run once the cells take their final sizes.
    Returns the axes set."""
    T = OptionTranslator
    out = []
    for c in children or ():
        if not str(getattr(c[0], "name", "") or "").startswith(
                "dash_by_yaxis_"):
            continue
        for ax in getattr(c[0], "left", None) or ():
            rec = getattr(ax, "_dash_by_span1", None)
            if not rec:
                continue
            try:
                f = T.css_to_pt(ax.major_label_text_font_size)
            except Exception:  # noqa: BLE001
                f = None
            if not f or not rec[1]:
                continue
            st = max(0.0, float(rec[0]) * float(f) / float(rec[1])
                     - float(ax.major_tick_out or 0))
            ax.major_label_standoff = int(round(st))
            ax._dash_ws_exact = {"major_label_standoff":
                                 (st, _DASH_BY_YAXIS_FRAME_PX)}
            out.append(ax)
    return out


def _dash_by_yaxis_cell(scheme, name, panel, axis):
    """The outer y axis of one by() panel row (WP-41 VF-6): a bare
    ``Plot`` named *name* on *panel*'s own y range and scale, one pixel
    of frame wide, whose one left axis is a copy of *axis* (*panel*'s
    primary left y axis: its ticker, formatter, label overrides, fonts,
    colours and tick lengths), its frame aligned with the row's frames,
    so the row's panels all keep one plot-region width as twoway's do
    (by_layout_truth.json Y17)."""
    from bokeh.models import Plot, Range1d
    cell = Plot(name=name, frame_width=1, width_policy="min",
                height_policy="max", toolbar_location=None,
                outline_line_color=None, min_border=0,
                x_range=Range1d(0, 1), y_range=panel.y_range,
                y_scale=type(panel.y_scale)())
    if scheme is not None:
        scheme.apply_to_figure(cell)
    cell.outline_line_color = None
    cell.background_fill_color = cell.border_fill_color
    # The cell reaches over its panel's left margin
    # (_dash_by_panel_borders) and is painted after the panel, so it
    # paints no fill: its own would hide what the panel draws there
    # (BUGS.md "Under by(), an x tick label at the axis's start is cut":
    # half of the first label).  What lies under it is the fill it had.
    cell.border_fill_alpha = 0.0
    cell.background_fill_alpha = 0.0
    for side in ("min_border_top", "min_border_bottom"):
        setattr(cell, side, getattr(panel, side, None))
    kw = {k: v for k, v in axis.properties_with_values(
        include_defaults=False).items() if k not in _DASH_BY_YAXIS_SKIP}
    try:
        new = type(axis)(**kw)
    except Exception:  # noqa: BLE001 -- the panel keeps its axis
        return None
    # Built after the canvas-text pass from the panel's finished axis: its
    # tick-label overrides and fonts are already drawn as twoway draws
    # them, so the copy is finished as it stands (a second translation is
    # not idempotent).
    setattr(new, _DASH_GRAPH_TEXT_DONE, True)
    new._dash_by_span1 = _dash_by_tw_span(axis)
    cell.add_layout(new, "left")
    # The axis's minor labels go with it: a copy of the panel's renderer
    # on the same source, set off the cell's own frame (the panel's axis
    # is not drawn, so the page draws none of the panel's own).
    from bokeh.models import CDSView, CustomJSFilter, GlyphRenderer
    for r in list(panel.renderers):
        _f = getattr(getattr(r, "view", None), "filter", None)
        if getattr(r, "name", None) != "dash_minor_labels" \
                or dict(getattr(_f, "args", None) or {}).get("axis") \
                is not axis:
            continue
        _a = dict(_f.args)
        _a["axis"] = new
        # the panel's own glyph, whose look later passes finish; the
        # panel's renderer writes nothing to it while its axis is hidden
        cell.renderers.append(GlyphRenderer(
            data_source=r.data_source, glyph=r.glyph,
            level=r.level, name=r.name, tags=list(r.tags or []),
            view=CDSView(filter=CustomJSFilter(args=_a, code=_f.code))))
    # One invisible renderer, as _dash_by_text_cell's: a Plot with none
    # logs W-1000 (MISSING_RENDERERS) at build.
    from bokeh.models import Span
    cell.add_layout(Span(location=0, dimension="width", visible=False,
                         name="dash_by_anchor"))
    if cell.title is not None:
        setattr(cell.title, _DASH_GRAPH_TEXT_DONE, True)
    return cell


def _dash_by_glyph_fields(glyph):
    """The data fields *glyph*'s own dataspecs name (never user input)."""
    out = []
    for _k, v in glyph.properties_with_values(include_defaults=False).items():
        f = getattr(v, "field", None) if type(v).__name__ == "Field" else (
            v.get("field") if isinstance(v, dict) else None)
        if isinstance(f, str) and f and f not in out:
            out.append(f)
    return out


def _dash_by_clone_renderers(renderers, tag):
    """Swatch clones of *renderers* for a legend in a chrome cell: each a
    ``GlyphRenderer`` of a copy of its glyph over a one-row NaN source,
    named ``_DASH_SWATCH_PREFIX + "by_<tag>_<i>"`` (``_dash_is_swatch``),
    so no filter, brush or redraw path reaches it."""
    from bokeh.models import ColumnDataSource, GlyphRenderer
    out = []
    for j, r in enumerate(renderers or ()):
        g = getattr(r, "glyph", None)
        if g is None:
            continue
        try:
            glyph = type(g)(**{k: getattr(g, k) for k in
                               g.properties_with_values(
                                   include_defaults=False)})
        except Exception:  # noqa: BLE001 -- an unusual glyph: no swatch
            continue
        src = ColumnDataSource({f: [float("nan")]
                                for f in _dash_by_glyph_fields(g)})
        out.append(GlyphRenderer(data_source=src, glyph=glyph,
                                 name="%sby_%s_%d" % (_DASH_SWATCH_PREFIX,
                                                      tag, j)))
    return out


def _dash_by_clock_side(clock, default, unreadable=None):
    """A clock position's side of the panels (``_DASH_CLOCK_SIDE``), else
    *default*'s.  With *unreadable* given, a *clock* that is not a whole
    number 0-12 as typed (``abc``, ``13``, ``03``) is drawn on that side,
    as twoway draws by(, legend(pos(abc))) above the panels (WP-41 BY-7,
    by_text_truth.json bp77-bp79)."""
    if unreadable is not None and clock is not None and re.fullmatch(
            r"[0-9]|1[0-2]", str(clock).strip()) is None:
        return unreadable
    try:
        c = int(str(clock).strip())
    except (TypeError, ValueError):
        c = None
    if c in _DASH_CLOCK_SIDE:
        return _DASH_CLOCK_SIDE[c]
    return _DASH_CLOCK_SIDE.get(default, "below")


def _dash_by_panel_matches(renderers, panels):
    """Each panel's renderer drawn at the same place in its list as each
    of *renderers* in the first panel's (WP-31 D10, D-36.c): every panel
    draws the graph's layers in the same order.  A panel without one, or
    with a renderer of another glyph type there, adds nothing."""
    panels = [p for p in (panels or ()) if p is not None]
    if not panels:
        return []
    first = list(getattr(panels[0], "renderers", None) or ())
    out = []
    for r in renderers or ():
        # WP-42 CV-7: a legend proxy is placed by its renderer's place,
        # and each panel's own proxy returned there.
        base = getattr(r, "_dash_key_for", None)
        at = r if base is None else base
        try:
            j = next(i for i, x in enumerate(first) if x is at)
        except StopIteration:
            continue
        for p in panels:
            lst = list(getattr(p, "renderers", None) or ())
            if j >= len(lst):
                continue
            m = lst[j]
            if base is not None:
                m = getattr(m, "_dash_key_proxy", None) or m
            if type(getattr(m, "glyph", None)) is \
                    type(getattr(r, "glyph", None)) and \
                    not any(m is x for x in out):
                out.append(m)
    return out


def _dash_by_compass_location(clock, side):
    """A Legend ``location`` inside a by() side cell for a clock position
    (WP-31 D10): along a top or bottom cell 1, 2, 4 and 5 o'clock are
    ``"right"``, 7, 8, 10 and 11 ``"left"``; along a left or right cell
    10, 11, 1 and 2 are ``"top"``, 4, 5, 7 and 8 ``"bottom"``; anything
    else is ``"center"``."""
    try:
        c = int(clock)
    except (TypeError, ValueError):
        return "center"
    if side in ("above", "below"):
        if c in (1, 2, 4, 5):
            return "right"
        if c in (7, 8, 10, 11):
            return "left"
    elif side in ("left", "right"):
        if c in (10, 11, 1, 2):
            return "top"
        if c in (4, 5, 7, 8):
            return "bottom"
    return "center"


#: A by() graph keeps its size (BUGS.md "A by() legend, key or text row
#: was added under panels that kept their proportion, where twoway shortens
#: the panels"; measured 19oct2026, 5400 x 3240: plot regions 2383.6 tall
#: with no row, 1938.8 with a legend at 6, 2036.0 with a title, note and
#: caption, 1591.2 with both, 997.8 with the colour key at 6): on each
#: layout the panels' proportion is set so the by() grid -- panels, axis
#: titles, legend, key and text rows -- is as tall as its width over the
#: graph's width/height ratio *r*, the *nr* panel rows sharing what the
#: other rows leave.  Stacked into one column, the panels take back their
#: own proportion (*base*).  Each panel is held half a pixel past a whole
#: px tall (BUGS.md "Plot regions in one by() row can differ by 1 px in
#: height; twoway draws them equal"): BokehJS floors a panel's laid-out
#: height to whole px, and the browser splits the columns' width in
#: 1/64 px, so a height on a whole px floored to two values in one row
#: (at 1400 px, by(rep78)'s 419.547 and 419.562 px columns: 336.98 and
#: 337.00 px, frames 265 and 266 px tall).  Every plot region is one
#: height (S3 batch 9, D80): twoway draws a row whose label has more lines,
#: or whose panels have no x axis, taller or shorter by them
#: (by_label_truth.json Q02, Q03; by_layout_truth.json Y23), so each row
#: *rows* names is given the plot regions' one height plus its own
#: chrome, its panels' laid-out height less their frame's (measured in
#: headless Chrome at 1400 px: one proportion for every panel drew Q03's
#: plot regions 273 and 263 px, Y23's 301 and 263).
_DASH_BY_FIT_JS = _dash_batched_js("""
const vs = [];
const ix = [];
panels.forEach((p, i) => {
  let v = null;
  try { v = Bokeh.index.find_one(p); } catch (e) { v = null; }
  if (v != null && v.el != null) { vs.push([p, v]); ix.push(i); }
});
if (vs.length === 0) { return; }
let a = vs[0][1].parent;
while (a != null && !(a.model != null && a.model.type === "GridBox")) {
  a = a.parent;
}
if (a == null || a.el == null) { return; }
// The rows' outer y axis cells one width (BUGS.md "Under by() with
// rescaled y axes, a row's narrower y labels are cut"): BokehJS draws
// every cell of the column from one frame position, the widest
// labels', on a canvas as wide as the cell's own labels, so a row of
// narrower labels (yrescale) drew them past its canvas.  Each cell's
// left border is the widest cell's axis and strips.
{
  const cells = [];
  ((a.child_views != null) ? [...a.child_views] : []).forEach((k) => {
    // (A row's axis cell: a bare plot, a pixel of frame, a left axis.)
    if (k == null || k.model == null || k.el == null
        || k.model.type !== "Plot" || k.model.frame_width !== 1
        || !(k.model.left || []).some(
          (x) => String(x.type || "").endsWith("Axis"))) { return; }
    let w = 0;
    for (const [am, av] of (k.renderer_views || [])) {
      if ((k.model.left || []).includes(am) && am.visible !== false
          && av != null && av.bbox != null && av.bbox.width > 0) {
        w += av.bbox.width;
      }
    }
    if (w > 0) { cells.push([k, w]); }
  });
  const need = Math.ceil(Math.max(0, ...cells.map((c) => c[1])));
  if (cells.length > 1 && need > 0) {
    cells.forEach(([k, w]) => {
      if (k.model.min_border_left !== need) {
        k.model.min_border_left = need;
        try { k.invalidate_layout(); } catch (e) { /* next layout */ }
      }
    });
  }
}
const g = a.el.getBoundingClientRect();
if (!(g.width > 0) || !(g.height > 0)) { return; }
const rects = vs.map(([p, v]) => v.el.getBoundingClientRect());
const lefts = new Set(rects.map((q) => Math.round(q.left)));
if (vs.length > 1 && lefts.size === 1 && ncols > 1) {
  vs.forEach(([p, v], i) => {
    if (p.aspect_ratio !== base[i]) { p.aspect_ratio = base[i]; }
  });
  return;
}
// A panel's height half way between two whole px, so the floor BokehJS
// takes of it is the same for every panel of that height.
const mid = (h) => Math.floor(h) + 0.5;
if (frame_ar != null && frame_ar > 0) {
  let moved = false;
  vs.forEach(([p, v], i) => {
    if (v.frame == null || v.frame.bbox == null || v.bbox == null) { return; }
    const fw = v.frame.bbox.width, fh = v.frame.bbox.height;
    if (!(fw > 0) || !(fh > 0) || !(rects[i].width > 0)) { return; }
    const h = mid(fw * frame_ar + (v.bbox.height - fh));
    if (Math.abs(rects[i].height - h) < 0.05) { return; }
    const ar = rects[i].width / h;
    if (ar > 0 && p.aspect_ratio !== ar) { p.aspect_ratio = ar; moved = true; }
  });
  // twoway keeps the graph's size: where the plot regions, as wide as
  // their columns, make the array taller than the graph's box holds, the
  // array is narrowed (in the box's middle) until it fits, and widened
  // again when there is room (BUGS.md 12dec2026).  The box is the
  // graph region where the page gives it the graph's shape (its
  // aspect-ratio), else the width the array has over the graph's ratio.
  const top_v = a.parent;
  if (moved || top_v == null || top_v.el == null) { return; }
  // Only once every plot region is drawn at its shape (a frame is laid
  // out after its panel's element).
  const drawn = vs.every(([p, v]) => v.frame != null && v.frame.bbox != null
    && v.frame.bbox.width > 0
    && Math.abs(v.frame.bbox.width * frame_ar - v.frame.bbox.height) <= 1.5);
  if (!drawn) { return; }
  const cs = getComputedStyle(top_v.el);
  const px = (t) => { const n = parseFloat(t); return isFinite(n) ? n : 0; };
  const tb = top_v.el.getBoundingClientRect();
  const avail = tb.width - px(cs.paddingLeft) - px(cs.paddingRight);
  const shaped = cs.aspectRatio != null && cs.aspectRatio !== "auto";
  const want = shaped
    ? tb.height - px(cs.paddingTop) - px(cs.paddingBottom) : avail / ratio;
  let t0 = Infinity, b0 = -Infinity;
  const kids = (a.child_views != null) ? [...a.child_views] : [];
  kids.forEach((c) => {
    if (c == null || c.el == null) { return; }
    const q = c.el.getBoundingClientRect();
    if (q.height > 0) { t0 = Math.min(t0, q.top); b0 = Math.max(b0, q.bottom); }
  });
  // Narrowed by padding the array's box each side: its own width, which
  // the text's scale follows (D66), stays the graph's.
  const pad0 = px(a.el.dataset.dashPad);
  // The array's box spreads the height its rows do not need over all
  // of them alike: each row's share is what the first row of panels
  // stands taller than its panels, and the rows' own height is the
  // box's less every row's share (BUGS.md 12dec2026, mdsshepard).
  const tops = [...new Set(rects.map((q) => Math.round(q.top)))].sort(
    (x, y) => x - y);
  let spare = 0;
  if (tops.length > 1) {
    let h0 = 0;
    rects.forEach((q) => {
      if (Math.round(q.top) === tops[0]) { h0 = Math.max(h0, q.height); }
    });
    const gcs = getComputedStyle(a.el);
    const ntr = String(gcs.gridTemplateRows || "")
      .split(" ").filter((t) => t.endsWith("px")).length;
    const share = (tops[1] - tops[0]) - h0 - px(gcs.rowGap);
    if (share > 0.5 && ntr > 0) { spare = share * ntr; }
  }
  const tall = b0 - t0 - spare, wide = g.width - 2 * pad0;
  if (!(tall > 0) || !(avail > 0) || !(wide > 0) || !(want > 0)) { return; }
  let to = null;
  if (tall > want + 1) {
    to = Math.max(120, Math.floor(wide * want / tall));
  } else if (tall < want - 8 && pad0 > 0) {
    to = Math.ceil(wide * want / tall);
  }
  if (to == null) { return; }
  const pad = Math.max(0, Math.floor((g.width - to) / 2));
  if (pad === pad0) { return; }
  a.el.dataset.dashPad = String(pad);
  a.el.style.boxSizing = "border-box";
  a.el.style.paddingLeft = pad + "px";
  a.el.style.paddingRight = pad + "px";
  return;
}
const ph = rects[0].height, pw = rects[0].width;
if (!(ph > 0) || !(pw > 0)) { return; }
// fxsize(): the array is fx_px of the cnom nominal px the graph region
// holds, so that is the width the graph's height is of; fysize(): the
// array is fy_px tall at the drawn scale (D66), the graph region keeping
// the graph's height round it.
const basis = (fx_px != null && fx_px > 0 && cnom > 0)
  ? g.width / fx_px * cnom : g.width;
const scale = (cnom > 0) ? basis / cnom : 1;
const want = fy_px != null ? fy_px * scale : basis / ratio;
// Each drawn row's laid-out height and frame height (its panels lined
// up), and the plot regions' one height: the rows' mean frame plus each
// row's share of what the fit wants more or less.
const row_of = (k) => (rows != null && rows[ix[k]] != null) ? rows[ix[k]] : 0;
const rh = new Map();
vs.forEach(([p, v], k) => {
  const r = row_of(k);
  const fh = (v.frame != null && v.frame.bbox != null)
    ? v.frame.bbox.height : 0;
  const was = rh.get(r);
  rh.set(r, was == null ? [rects[k].height, fh]
    : [Math.max(was[0], rects[k].height), Math.max(was[1], fh)]);
});
// A row not laid out yet (no frame) takes its share only, as every row
// did before.
const dh = (want - g.height) / Math.max(1, nr);
let fsum = 0, framed = true;
for (const hf of rh.values()) {
  fsum += hf[1];
  framed = framed && hf[1] > 0;
}
const fone = fsum / Math.max(1, rh.size) + dh;
const to = new Map();
let still = true;
for (const [r, hf] of rh) {
  const h2 = Math.max(40, hf[0] + (framed ? fone - hf[1] : dh));
  to.set(r, h2);
  if (Math.abs(h2 - hf[0]) >= 0.75) { still = false; }
}
// Kept while every panel is half a pixel past one whole px and the fit
// wants less than 0.75 px more or less a row (the 0.002 in proportion it
// kept).
if (still && vs.every(([p, v], k) =>
    Math.abs(rects[k].height - mid(rh.get(row_of(k))[0])) < 0.25)) {
  return;
}
vs.forEach(([p, v], k) => {
  const ar = pw / mid(to.get(row_of(k)));
  if (p.aspect_ratio !== ar) { p.aspect_ratio = ar; }
});
""")


def _dash_by_fit_hook(figs, ratio, nr, nc, frame_ar=None, fx_px=None,
                      fy_px=None, cnom=None, rows=None):
    """Keep a by() graph's size as twoway does (:data:`_DASH_BY_FIT_JS`):
    one ``CustomJS`` on the first panel's laid-out size holding every
    panel, the graph's width/height *ratio*, the *nr* panel rows and *nc*
    columns and each panel's own proportion (restored when the panels
    stack); returns it, or None for no panel or no ratio.  With
    *frame_ar* (WP-41 BY-18: aspectratio(#) under by()), each panel's
    plot region is held at height/width # instead, as twoway shapes it
    (by_layout_truth.json Y14: 2196.62 x 2196.62 at aspectratio(1)):
    its proportion from its laid-out frame width and borders.  WP-45
    VF-11: with *fx_px* (fxsize()) the array is that narrow and the
    graph's height is the width the graph region holds over *ratio*;
    with *fy_px* (fysize()) the array is that tall.  Both are nominal px
    of the *cnom* px wide graph region (WP-45 VF-4: scaled to the drawn
    width, D66).  *rows* (S3 batch 9) is each panel's row on the drawn
    grid: every row keeps its own chrome round one plot-region height
    (None: one row)."""
    from bokeh.models import CustomJS
    if not figs or not ratio or ratio <= 0:
        return None
    try:
        rws = [int(r) for r in rows] if rows is not None else None
    except (TypeError, ValueError):
        rws = None
    if rws is not None and len(rws) != len(figs):
        rws = None
    try:
        far = float(frame_ar) if frame_ar is not None else None
    except (TypeError, ValueError):
        far = None
    if far is not None and not (math.isfinite(far) and far > 0):
        far = None
    cb = CustomJS(args={"panels": list(figs), "ratio": float(ratio),
                        "nr": max(1, int(nr)), "ncols": max(1, int(nc)),
                        "base": [float(f.aspect_ratio or 0.0) for f in figs],
                        "frame_ar": far, "fx_px": fx_px, "fy_px": fy_px,
                        "cnom": float(cnom) if cnom else None,
                        "rows": rws},
                  code=_DASH_BY_FIT_JS)
    for k in _DASH_SPAN_KEYS:
        figs[0].js_on_change(k, cb)
    return cb


def _dash_by_indiv_sides(scheme):
    """The scheme's ``margin by_indiv`` as margin graph sides ``[l, r, b,
    t]`` (relative units), the margin twoway gives each by() panel's graph
    (s2color small, 1.2; stcolor allsides-ms, 3.5 3.5 1.2 1.2), or None for
    no scheme or a margin it does not table (the panel then keeps the
    graph's own)."""
    props = getattr(scheme, "_props", None) or {}
    name = str(props.get("margin by_indiv", "") or "").strip()
    if not name or scheme is None:
        return None
    try:
        sides = scheme.margin_sides(name)
    except Exception:  # noqa: BLE001 -- a scheme's own reader
        return None
    if not sides or any(isinstance(v, tuple) for v in sides):
        return None
    try:
        return [float(v) for v in sides]
    except (TypeError, ValueError):
        return None


def _dash_by_key_share(fig):
    """The length of by()'s colour key at 6 or 12 o'clock as a share of
    the graph's width (BUGS.md "by(, clegend(pos(6))) drew the colour key
    across the graph, where twoway draws it upright"): twoway draws it half
    the graph's height less 0.1662 of its smaller side (measured 19oct2026,
    stcolor: 1081.4 of 5400 x 3240, 1201.5 of 3600 x 3600, 961.2 of 5760 x
    2880, 1681.2 of 2880 x 4320).  The graph's width/height is *fig*'s
    aspect_ratio (a by() panel's, before the array is proportioned), else
    stcolor's 7.5 x 4.5."""
    try:
        r = float(getattr(fig, "aspect_ratio", None) or 0.0)
    except (TypeError, ValueError):
        r = 0.0
    if not r > 0:
        r = 7.5 / 4.5
    return max(0.0, 0.5 / r - 0.1662 * min(1.0, 1.0 / r))


#: by()'s legend in an at() hole: its position's compass in the hole's
#: cell (measured 19oct2026, stcolor: pos(0) centred, pos(3) right and
#: centred on the height, pos(2) top right).
_DASH_BY_HOLE_PLACE = {
    0: "center", 12: "top_center", 1: "top_right", 2: "top_right",
    3: "center_right", 4: "bottom_right", 5: "bottom_right",
    6: "bottom_center", 7: "bottom_left", 8: "bottom_left",
    9: "center_left", 10: "top_left", 11: "top_left",
}


def _dash_by_legend_cell(scheme, name, side, legend, items, tag,
                         panels=None, location="center"):
    """A legend cell on *side* of the panels: clones of *items*' renderers
    in one ``Legend`` styled as *legend*, on the cell's side facing them.

    WP-31 D10 (D-36.c): with *panels*, each item also holds the matching
    renderer of every panel (:func:`_dash_by_panel_matches`) and the
    legend's ``click_policy`` is ``"hide"``, so a click hides that series
    in every panel; *location* places the legend inside its cell
    (``legend(ring(0))``'s compass)."""
    from bokeh.models import Legend, LegendItem
    vertical = side in ("left", "right")
    cell = _dash_by_cell(scheme, name, (1, None) if vertical else (None, 1))
    new_items, kept = [], []
    for i, it in enumerate(items):
        clones = _dash_by_clone_renderers(it.renderers, "%s%d" % (tag, i))
        if not clones:
            continue
        kept.append(i)
        cell.renderers += clones
        new_items.append(LegendItem(
            label=it.label,
            renderers=clones + _dash_by_panel_matches(it.renderers, panels)))
    kw = {}
    for prop in ("orientation", "ncols", "nrows", "label_text_font_size",
                 "label_text_color", "label_text_font", "label_text_font_style",
                 "background_fill_color", "background_fill_alpha",
                 "border_line_color", "border_line_alpha", "border_line_width",
                 "glyph_width", "glyph_height", "spacing", "padding",
                 "label_standoff", "title", "title_text_font_size",
                 "title_text_color",
                 # WP-31 D4: the rest of legend()'s geometry and box.
                 "margin", "label_width", "border_line_dash",
                 "title_location", "title_text_font_style",
                 # WP-43 LT-15 (D69): the title block's alignment, box and
                 # two-style subtitle are the legend's own stylesheet.
                 "title_text_align", "title_standoff", "stylesheets"):
        if legend is not None and prop in legend.properties():
            kw[prop] = getattr(legend, prop)
    leg = Legend(items=new_items,
                 click_policy="hide" if panels else "none",
                 name=name + "_key", location=location or "center", **kw)
    setattr(leg, _DASH_GRAPH_TEXT_DONE, True)
    for it in new_items:
        setattr(it, _DASH_GRAPH_TEXT_DONE, True)
    # WP-43 LT-17: a one-column or one-row legend's holes are its tracks;
    # the cell keeps them for the items it keeps.
    _ht = getattr(legend, "_dash_hole_tracks", None) \
        if legend is not None else None
    if _ht and len(_ht[0]) == len(items):
        _dash_legend_hole_sheet(leg, [_ht[0][i] for i in kept], _ht[1],
                                _ht[2])
    # WP-43 LT-21: each key in its column, for the items the cell keeps.
    _kb = getattr(legend, "_dash_key_boxes", None) \
        if legend is not None else None
    if _kb and len(_kb[0]) == len(items):
        _dash_legend_key_boxes(leg, set(_kb[1]), [_kb[0][i] for i in kept],
                               symx=_kb[2], place=_kb[3], symy=_kb[4])
    facing = {"right": "left", "left": "right", "above": "below",
              "below": "above"}[side]
    cell.add_layout(leg, facing)
    return cell


def _dash_by_colour_bar_cell(scheme, legend):
    """The colour key a by() graph draws for a coloruseplegend key
    *legend* under ``by(, clegend(on))`` (WP-41 BY-14, D-41-04.d), or
    None when it holds no level.

    twoway draws its axis-style key there, labelled with panel 1's
    levels and titled with the variable's label, with no "(missing)" or
    other entry (by_chrome_truth.json K09: 1-5, "Repair record 1978").
    WP-42 CV-3: a key cell (``_dash_key_cell``) of the levels' swatch
    colours at 1..n, the highest at the top, each labelled with its
    level's label; ``_dash_by_keys`` places it as it places panel 1's
    key cell.  The missing entry (its swatch named ``__missing__``) and an
    empty spare entry are dropped."""
    cols, labs = [], []
    for it in list(getattr(legend, "items", None) or ()):
        lab = str(getattr(it.label, "value", it.label) or "")
        rs = list(it.renderers or ())
        if not lab or not rs or str(getattr(rs[0], "name", "") or "") == \
                _DASH_SWATCH_PREFIX + "__missing__":
            continue
        glyph = getattr(rs[0], "glyph", None)
        col = getattr(glyph, "fill_color", None)
        if not isinstance(col, str):
            continue
        cols.append(col)
        labs.append(lab)
    if not cols:
        return None
    if getattr(legend, "_dash_desc", False):
        # WP-42 CV-4: the plot legend's levels run highest first.
        cols.reverse()
        labs.reverse()
    chrome = {}
    try:
        chrome = dict(scheme.colorbar_chrome()) if scheme is not None \
            and hasattr(scheme, "colorbar_chrome") else {}
    except Exception:  # noqa: BLE001 -- Bokeh's defaults
        chrome = {}
    if getattr(legend, "label_text_font_size", None):
        chrome["major_label_text_font_size"] = legend.label_text_font_size
    pos = [float(i + 1) for i in range(len(cols))]
    title = (getattr(legend, "_dash_cvar_title", None)
             or getattr(legend, "title", None))
    return _dash_key_cell({
        "kind": "rect", "side": "right", "lo": pos[0], "hi": pos[-1],
        "centres": pos, "colours": cols, "ticks": pos,
        "labels": dict(zip(pos, labs)),
        "title": str(title) if title else "", "chrome": chrome,
        "width_px": _dash_clegend_px(getattr(scheme, "clegend_width_rs",
                                             6.9444))})


def _dash_by_keys(figs, opts, scheme):
    """by()'s one legend and one colour key (WP-30 P1.15c; bygraph_g.class
    SetLegend :569-626, SetClegend :628-).

    Panel legends are hidden unless ``ilegends`` or the graph's own
    ``legend(on)`` (``opts["own_legend_on"]``; probes p32, p34).  Unless
    ``ilegends``, one overall legend cloned from panel 1's keys is drawn
    when ``by(, legend(on|draw))`` or panel 1's legend holds more than one
    key, and not under ``off``/``nodraw`` (p01-p03); it sits on the side
    of ``by(, legend(position()))`` else the scheme's
    ``by_legend_position`` (stcolor right, s2color below, economist
    above), or in grid hole ``at()``.  Every panel's colour key
    (``ColorBar``, the discrete ``_COLORVAR_LEGEND_NAME`` legend) is taken
    off it, the label boxes (``dash_by_label_box``) excepted; unless
    ``ilegends``, ``by(, clegend(on|draw))`` draws one key from panel 1
    (the same mapper model, so a move that updates panel 1's mapper
    updates it), placed by ``clegend(position() at())`` else the scheme's
    ``zyx2legend_position`` (q06, q07).

    A contour's ``ContourColorBar``, which is not a ``ColorBar``, is a
    colour key as well (WP-42 CV-8a, D68): twoway draws none on a panel
    and, under ``by(, clegend(on))``, one beside the panels; the key
    drawn there is panel 1's own model, so both modes' contour refit,
    which rewrites it, still reaches it.

    Returns ``{"legend", "legend_side", "legend_at", "clegend",
    "clegend_side", "clegend_at", "ring0"}`` (cells or None)."""
    from bokeh.models import ColorBar, ContourColorBar, Legend
    out = {"legend": None, "legend_side": "", "legend_at": 0,
           "clegend": None, "clegend_side": "", "clegend_at": 0,
           "plegend": None, "plegend_side": "", "ring0": False}
    if not figs:
        return out
    fl = (opts or {}).get("flags") or {}
    ilegends = bool(fl.get("indiv_legends"))
    # WP-32: a by() graph is unchanged by the scheme's legend_span
    # (measured 18oct2026; bygraphstyle reads its own), so no panel
    # legend is placed on the graph (_dash_span).  A spanned title() or
    # note() given outside by() is drawn on every panel, spanned on that
    # panel's graph, which starts at its axis labels (measured 19oct2026:
    # stcolor panel 1's title at 1431.2 of 5400, 1646.2 without; its note
    # at 355.9, the y labels' edge, 899.3 without): the panel's canvas,
    # no margin in, reaching the graph margin past its frame on the right
    # ("panel"; BUGS.md "A spanned panel title sat left of twoway's: dash's
    # panel ended at its frame"; measured 19oct2026: the panel graph runs
    # to its plot region's right plus 113.4 of 5400).
    # The right end is the scheme's `margin by_indiv' past the frame, not
    # the graph margin (BUGS.md "A spanned panel title's box reached the
    # graph margin past the panel, where twoway reaches by()'s panel
    # margin"; measured 19oct2026: s2color, s1color and s1mono small, 1.2
    # units, 34.6 of 2880; stcolor allsides-ms, 3.5 on the right).
    _ind = _dash_by_indiv_sides(scheme)
    for f in figs:
        _dash_span_keep(f, kinds=("title",), ref="panel", sides=_ind)

    def series_legends(fig):
        return [m for m in (getattr(fig, "legend", None) or ())
                if isinstance(m, Legend)
                and getattr(m, "name", None) != _COLORVAR_LEGEND_NAME]

    def colour_keys(fig):
        res = []
        for side in ("center", "left", "right", "above", "below"):
            for m in list(getattr(fig, side, None) or ()):
                if (isinstance(m, (ColorBar, ContourColorBar))
                        and getattr(m, "name", None)
                        != "dash_by_label_box") or (
                        isinstance(m, Legend) and getattr(m, "name", None)
                        == _COLORVAR_LEGEND_NAME):
                    res.append((side, m))
        return res

    own_on = bool((opts or {}).get("own_legend_on"))
    first = series_legends(figs[0])
    items = list(first[0].items) if first else []
    if not ilegends and not own_on:
        for fig in figs:
            for lg in series_legends(fig):
                lg.visible = False
    keys1 = colour_keys(figs[0])
    if not ilegends:
        for fig in figs:
            for side, m in colour_keys(fig):
                lst = list(getattr(fig, side))
                setattr(fig, side, [x for x in lst if x is not m])

    def place(arg, default_clock):
        words, calls = _dash_legend_parts(arg)
        # at() is SetLegend's and SetClegend's own (`AT(integer 0)'), not
        # a legend() sub-option: read here, the first copy.
        at = 0
        for tok in _dash_by_tokens(str(arg or "")):
            m = re.fullmatch(r"at\(\s*([0-9]{1,9})\s*\)", tok.strip())
            if m:
                at = int(m.group(1))
                break
        pos = _dash_legend_arg(calls, ("position",))
        ring = _dash_legend_arg(calls, ("ring",))
        side = _dash_by_clock_side(pos if pos is not None else default_clock,
                                   default_clock,
                                   unreadable="above" if pos is not None
                                   else None)
        return words, max(0, at), side, ring

    if not ilegends:
        # WP-41 BY-3: the hole is reserved whether or not the legend is
        # drawn, as twoway's SetLegend reserves it (K01, K02).
        out["legend_at"] = place(opts.get("legend", ""), 6)[1]
    if not ilegends and items:
        words, at, side, ring = place(
            opts.get("legend", ""), getattr(scheme, "by_legend_position", 6))
        drawn = len(items) > 1
        if words & {"off", "nodraw"}:
            drawn = False
        if words & {"on", "draw"}:
            drawn = True
        if drawn:
            # No ring(): the scheme's `gridringstyle by_legend_ring'
            # (s2color 3), which twoway draws exactly as the same ring()
            # (measured 18oct2026, WP-32); ring 1 is drawn as ring 0 (the
            # two SVGs are one byte for byte).
            if ring is None:
                ring = getattr(scheme, "by_legend_ring", 3)
            try:
                out["ring0"] = ring is not None and float(ring) <= 1
            except (TypeError, ValueError):
                out["ring0"] = False
            # legend(ring(0)): outside the panels on its clock's side, as
            # twoway draws it, aligned at the compass along that side
            # (measured: pos(5) ends at the panels' right edge, pos(1)
            # sits top right; by_remainder_truth.json legend_ring0_*).
            # A corner position() is aligned at its corner with or
            # without ring(0) (measured: legend_pos1 = legend_ring0_pos1).
            loc = "center"
            if not at:
                _w, calls = _dash_legend_parts(opts.get("legend", ""))
                pos = _dash_legend_arg(calls, ("position",))
                try:
                    clock = int(str(pos if pos is not None else getattr(
                        scheme, "by_legend_position", 6)).strip())
                except (TypeError, ValueError):
                    clock = 6
                # WP-41 BY-7: a given position() that is no clock is
                # drawn at 12, as twoway draws it (bp77-bp79).
                if pos is not None and re.fullmatch(
                        r"[0-9]|1[0-2]", str(pos).strip()) is None:
                    clock = 12
                loc = _dash_by_compass_location(clock, side)
            out["legend"] = _dash_by_legend_cell(
                scheme, "dash_by_legend", side if not at else "right",
                first[0], items, "l", panels=figs, location=loc)
            # by(, legend(span)) (WP-32): on the whole by() graph, as
            # twoway places it (measured 19oct2026; the scheme's
            # legend_span changes nothing on by()).  Not in a hole.
            _cell = out["legend"]
            _keys = [m for m in (list(_cell.above) + list(_cell.below)
                                 + list(_cell.left) + list(_cell.right))
                     if isinstance(m, Legend)]
            # Without span (BUGS.md "Without span by()'s legend was
            # placed on its cell, not on the panels"), on the panels plus
            # their axes (measured 19oct2026: pos(6) at the shared x
            # title's centre, 2756.3 of 5400; pos(3) at the shared y
            # title's, y 1499.3 of 3240), not on its cell.  Not in a hole.
            # ring(0) too (BUGS.md "by()'s legend(ring(0)) was placed on
            # its cell, not on the panels"): twoway draws it between the
            # panels and the x title, or beside the panels, along its side
            # where it sits without ring(0) (measured 19oct2026).
            if not at and _keys:
                _kside = next(sd for sd in ("above", "below", "left",
                                            "right")
                              if _keys[0] in list(getattr(_cell, sd)))
                _dash_span(_cell, _keys[0], "legend", _kside,
                           _keys[0].location,
                           ref="grid" if "span" in words else "panels")
            if at and _keys:
                # In an at() hole (BUGS.md "by()'s legend in an at() hole
                # sat at its cell's top left and squeezed the panel above
                # it"): twoway places it in the hole's cell at its
                # position's compass, its margin in (measured 19oct2026:
                # pos(0) centred, the default pos(3) at the right and
                # centred on the height, pos(2) top right).  The cell
                # fills its hole and is not aligned with the panels'
                # frames, which it narrowed.
                _wds, _calls = _dash_legend_parts(opts.get("legend", ""))
                _pos = _dash_legend_arg(_calls, ("position",))
                try:
                    _clock = int(str(_pos if _pos is not None else getattr(
                        scheme, "by_legend_position", 3)).strip())
                except (TypeError, ValueError):
                    _clock = 0
                for _sd in ("above", "below", "left", "right"):
                    setattr(_cell, _sd, [m for m in getattr(_cell, _sd)
                                         if m is not _keys[0]])
                _cell.center = list(_cell.center) + [_keys[0]]
                _keys[0].location = _DASH_BY_HOLE_PLACE.get(_clock,
                                                            "center")
                _cell.frame_width = None
                _cell.frame_height = None
                _cell.width_policy = "max"
                _cell.height_policy = "max"
                _cell.frame_align = False
            out["legend_side"], out["legend_at"] = side, at
    # WP-42 CV-3: a panel's colour key is twoway's axis-style key cell
    # (fig._dash_key_cell); by(, clegend(on)) draws panel 1's beside the
    # panels, at by()'s clegend() position, and no panel draws its own.
    kcell = getattr(figs[0], "_dash_key_cell", None)

    def _place_cell(c, side, at):
        # Upright wherever it sits, as twoway draws by()'s key (below the
        # panels at 6 o'clock and in an at() hole too).
        c = _dash_key_cell_reside(c, "left" if side == "left" and not at
                                  else "right")
        c.name = "dash_by_clegend"
        _tl, _ax = getattr(c, "_dash_key_title", None), \
            getattr(c, "_dash_key_axis", None)
        if _tl is not None and _ax is not None \
                and isinstance(_tl.x, (int, float)):
            # The title's distance from the axis and the labels' px as
            # built: the page keeps their ratio (_DASH_SPAN_JS "key").
            _lp0 = (OptionTranslator.css_to_pt(
                _ax.major_label_text_font_size) or 9.0) * 4.0 / 3.0
            _left = getattr(c, "_dash_key_side", "right") == "left"
            _g0 = -float(_tl.x) if _left else \
                float(_tl.x) - float(c._dash_key_band)
            _tl.tags = ["dash_key_title", _g0, _lp0,
                        "left" if _left else "right"]
        c.sizing_mode = None
        c.width_policy = "fixed"
        if side in ("right", "left") and not at:
            c.height_policy = "max"
        else:
            c.height_policy = "fixed"
            c.height = 200
        c.min_border_top = c.min_border_bottom = 0
        # Centred on the panels' height, not on their frames (by()'s
        # key, BUGS.md "by()'s colour key ran past the panels' foot").
        c.frame_align = False
        setattr(c, _DASH_GRAPH_TEXT_DONE, True)
        # twoway's length and place (_DASH_SPAN_JS "key"): beside the
        # panels their box less a gap, below or above a share of the
        # grid's width, in an at() hole on its row's plot regions.
        if not at and side in ("above", "below"):
            # Across the graph, its key placed in it by the span (which a
            # cell that does not resize would not rerun).
            c.frame_width = None
            c.width = None
            c.width_policy = "max"
        if at:
            c.height_policy = "max"
            c.min_height = 160
            _w, _calls = _dash_legend_parts(opts.get("clegend", ""))
            _pos = _dash_legend_arg(_calls, ("position",))
            try:
                _clock = int(str(_pos if _pos is not None else getattr(
                    scheme, "zyx2_position", 3)).strip())
            except (TypeError, ValueError):
                _clock = 3
            _across = ("left" if _clock in (7, 8, 9, 10, 11) else
                       "center" if _clock in (0, 6, 12) else "right")
            c.align = {"left": "start", "center": "center",
                       "right": "end"}[_across]
            _dash_span(c, c, "key", "center", _across, ref="grid",
                       mode="hole")
        elif side in ("above", "below"):
            _dash_span(c, c, "key", side, "center",
                       _dash_by_key_share(figs[0]), ref="grid", mode="row")
        else:
            _dash_span(c, c, "key", side, "center", ref="grid",
                       mode="side")
        box = c
        if at:
            # In a hole the cell sits in a box of the hole's size, placed
            # across it by its alignment: a Plot there would share its
            # grid column's frames with the panels'.
            from bokeh.layouts import column as _column
            box = _column(c, sizing_mode=None, width_policy="max",
                          height_policy="max", name="dash_by_clegend")
            box.min_height = 160
            box._dash_key_cell = c
        out["clegend"] = box
        out["clegend_side"], out["clegend_at"] = side, at
        return c

    if not ilegends and kcell is not None:
        words, at, side, _ring = place(opts.get("clegend", ""),
                                       getattr(scheme, "zyx2_position", 3))
        out["clegend_at"] = at
        if words & {"on", "draw"} and not words & {"off", "nodraw"}:
            _place_cell(kcell, side, at)
        else:
            kcell = None
    elif kcell is not None:
        kcell = None
    # by(, ilegends): each panel draws its own key, as twoway does
    # (measured 03nov2026: ``scatter mpg weight, colorvar(price)
    # by(foreign, ilegends)`` draws two keys titled Price, each panel's
    # own ticks; by(foreign) none) -- beside its panel
    # (_dash_layout_cell), each on its own panel's plan.
    for _i, _f in enumerate(figs if not ilegends else ()):
        _f._dash_key_cell = None
        if _i == 0 and kcell is not None:
            continue
        for _r in list(_f.renderers):
            for _a in ("_dash_cvar", "_dash_cvar_bins"):
                _pp = getattr(_r, _a, None)
                if isinstance(_pp, dict) and "keycell" in _pp:
                    _pp["keycell"] = None
    if not ilegends and keys1 and out["clegend"] is None:
        words, at, side, _ring = place(opts.get("clegend", ""),
                                       getattr(scheme, "zyx2_position", 3))
        # WP-41 BY-3: drawn or not, as twoway's SetClegend reserves it
        # (K03); a graph with no colour key makes none (K04).
        out["clegend_at"] = at
        if words & {"on", "draw"} and not words & {"off", "nodraw"}:
            _kside, key = keys1[0]
            _ucell = None
            if getattr(key, "_dash_useplegend", False):
                # WP-41 BY-14: coloruseplegend's key is drawn as a colour
                # key under by(, clegend(on)), as twoway draws it (K09);
                # it keeps the build's levels after a move (the relevel
                # plan recolours the panels' levels, not this key's).
                # WP-42 CV-3: twoway's axis-style key cell.
                _ucell = _dash_by_colour_bar_cell(scheme, key)
            if _ucell is not None:
                _place_cell(_ucell, side, at)
                key = None
            vertical = (side if not at else "right") in ("left", "right")
            _bars = (ColorBar, ContourColorBar)

            def _key_copy(**kw):
                # A contour's key is moved, not copied: the refit of both
                # modes rewrites that model's levels and ticks (CV-8a).
                if isinstance(key, ContourColorBar):
                    for k, v in kw.items():
                        setattr(key, k, v)
                    key.name = "dash_by_clegend_key"
                    return key
                return ColorBar(name="dash_by_clegend_key", **kw)
            if isinstance(key, _bars) and (at or not vertical):
                # Upright at 6 and 12 o'clock and in an at() hole, as
                # twoway draws it (BUGS.md "by(, clegend(pos(6))) drew the
                # colour key across the graph, where twoway draws it
                # upright" and "by()'s colour key in an at() hole filled
                # its cell's left edge"; measured 19oct2026): its length
                # and place are set as the grid is laid out (_DASH_SPAN_JS
                # "key").
                cell = _dash_by_cell(scheme, "dash_by_clegend", (None, None))
                kw = key.properties_with_values(include_defaults=False)
                kw.pop("name", None)
                kw["orientation"] = "vertical"
                kw["location"] = "center"
                bar = _key_copy(**kw)
                setattr(bar, _DASH_GRAPH_TEXT_DONE, True)
                cell.add_layout(bar, "center")
                if at:
                    cell.frame_height = None
                    cell.height_policy = "max"
                    # Its own height in the stacked view, where no panel
                    # sits beside it.
                    cell.min_height = 160
                    _w, _calls = _dash_legend_parts(opts.get("clegend", ""))
                    _pos = _dash_legend_arg(_calls, ("position",))
                    try:
                        _clock = int(str(_pos if _pos is not None else
                                         getattr(scheme, "zyx2_position",
                                                 3)).strip())
                    except (TypeError, ValueError):
                        _clock = 3
                    _across = ("left" if _clock in (7, 8, 9, 10, 11) else
                               "center" if _clock in (0, 6, 12) else "right")
                    _dash_span(cell, bar, "key", "center", _across,
                               ref="grid", mode="hole")
                else:
                    cell.frame_height = None
                    cell.height_policy = "fixed"
                    cell.height = 200
                    _dash_span(cell, bar, "key", side, "center",
                               _dash_by_key_share(figs[0]), ref="grid",
                               mode="row")
            elif isinstance(key, _bars):
                cell = _dash_by_cell(scheme, "dash_by_clegend",
                                     (1, None) if vertical else (None, 1))
                kw = key.properties_with_values(include_defaults=False)
                kw.pop("name", None)
                kw["orientation"] = "vertical" if vertical else "horizontal"
                kw["location"] = "center"
                bar = _key_copy(**kw)
                setattr(bar, _DASH_GRAPH_TEXT_DONE, True)
                cell.add_layout(bar, "left" if vertical else "above")
                # Beside the panels: their box less 0.094 units, centred
                # (BUGS.md "by()'s colour key at 3 o'clock ran the panels'
                # whole height").
                _dash_span(cell, bar, "key", side, "center", ref="grid",
                           mode="side")
            elif key is not None:
                cell = _dash_by_legend_cell(scheme, "dash_by_clegend",
                                            side if not at else "right", key,
                                            list(key.items), "c")
                # A discrete key is drawn as twoway draws the continuous
                # one (BUGS.md "by()'s discrete colour key was as long as
                # its keys, not twoway's key"; measured 19oct2026): upright,
                # its keys spread over the key's length (_DASH_SPAN_JS
                # "key"), in an at() hole at its position across the hole.
                _lgs = [x for sd in ("above", "below", "left", "right")
                        for x in getattr(cell, sd) if isinstance(x, Legend)]
                if _lgs:
                    _lg = _lgs[0]
                    _lg.orientation = "vertical"
                    if "ncols" in _lg.properties():
                        _lg.ncols = "auto"
                    if "nrows" in _lg.properties():
                        _lg.nrows = "auto"
                    _ksd = next(sd for sd in ("above", "below", "left",
                                              "right")
                                if _lg in list(getattr(cell, sd)))
                    if at:
                        _w, _calls = _dash_legend_parts(
                            opts.get("clegend", ""))
                        _pos = _dash_legend_arg(_calls, ("position",))
                        try:
                            _clock = int(str(_pos if _pos is not None else
                                             getattr(scheme, "zyx2_position",
                                                     3)).strip())
                        except (TypeError, ValueError):
                            _clock = 3
                        setattr(cell, _ksd, [x for x in getattr(cell, _ksd)
                                             if x is not _lg])
                        cell.center = list(cell.center) + [_lg]
                        _lg.location = ("center_left" if _clock in
                                        (7, 8, 9, 10, 11) else "center"
                                        if _clock in (0, 6, 12)
                                        else "center_right")
                        cell.frame_width = None
                        cell.frame_height = None
                        cell.width_policy = "max"
                        cell.height_policy = "max"
                        _dash_span(cell, _lg, "key", "center", "center",
                                   ref="grid", mode="hole")
                    elif side in ("above", "below"):
                        _lg.location = "center"
                        _dash_span(cell, _lg, "key", side, "center",
                                   _dash_by_key_share(figs[0]), ref="grid",
                                   mode="row")
                    else:
                        _lg.location = "center"
                        _dash_span(cell, _lg, "key", side, "center",
                                   ref="grid", mode="side")
                    # The key follows the first panel's levels after a
                    # move (BUGS.md "A colordiscrete key and its colours
                    # keep the build's levels after a filter move"): a
                    # key of the first panel's relevel plan.
                    _plan = next((getattr(_r, "_dash_cvar", None)
                                  for _r in figs[0].renderers
                                  if any(_ks.get("legend") is key for _ks in
                                         (getattr(_r, "_dash_cvar", None)
                                          or {}).get("keys", []))), None)
                    if _plan is not None:
                        _by_lab = {str(getattr(it.label, "value", it.label)):
                                   it for it in _lg.items}
                        _own = next(_ks for _ks in _plan["keys"]
                                    if _ks.get("legend") is key)
                        # In the order of the panel key's own items (a
                        # levels plan's levels, a bins plan's bins).
                        _its = [_by_lab.get(str(getattr(_it.label, "value",
                                                        _it.label)))
                                for _it in _own.get("items") or []]
                        _mi = _own.get("miss")
                        _mlab = (str(getattr(_mi.label, "value", _mi.label))
                                 if _mi is not None else None)
                        if all(_its):
                            _plan["keys"].append({
                                "legend": _lg, "items": _its,
                                "miss": _by_lab.get(_mlab) if _mlab else None,
                                "fig": cell, "anchor": None})
            # Not aligned with the panels' frames (BUGS.md "by()'s colour
            # key ran past the panels' foot"): the key is centred on the
            # panels' height, as twoway centres it (measured 19oct2026:
            # its title at y 1499.34 of 3240, the y title's).
            if key is not None:
                cell.frame_align = False
                out["clegend"] = cell
                out["clegend_side"], out["clegend_at"] = side, at
    # WP-41 BY-14: by(, plegend(on|draw)) under coloruseplegend draws
    # panel 1's colour keys as one plot legend, placed by plegend()'s
    # position() else the scheme's zyx2legend_position, as twoway's
    # SetPlegend places it (K08 right, K10a plegloc(pos(6)) below).
    # twoway refuses plegend(at()) there (r(4019), K10b), so at() is not
    # read.
    pkey = next((m for _sd, m in keys1
                 if getattr(m, "_dash_useplegend", False)), None)
    if not ilegends and pkey is not None and opts.get("plegend"):
        words, _at, side, _ring = place(opts.get("plegend", ""),
                                        getattr(scheme, "zyx2_position", 3))
        if words & {"on", "draw"} and not words & {"off", "nodraw"}:
            out["plegend"] = _dash_by_legend_cell(
                scheme, "dash_by_plegend", side, pkey, list(pkey.items),
                "p", panels=figs)
            out["plegend_side"] = side
    return out


def _dash_by_label_box(fig, scheme, mult=1.0):
    """Draw *fig*'s by() panel label in twoway's filled box (WP-30
    P1.15c, ratification row 36); returns the box ``ColorBar``, the
    label's ``Title`` under nobexpand (WP-41 BY-10: the Title's own
    background is a box as wide as its text) or None.

    twoway draws each panel's label as ``subtitle(, astextbox box
    blcolor(scheme bylabel_outline))`` (bygraphstyle-default.style): a
    box exactly as wide as the panel's plot region, on its top edge,
    filled in the fill of the scheme's ``textboxstyle subtitle`` and
    outlined in ``bylabel_outline`` at the foreground width, as tall as
    the label plus the subheading margins, all at by()'s size multiplier
    (by_chrome_truth.json ``label_box``: s2color #D9E6EB on #D9E6EB,
    s1color #E5DAA5 outlined black, stcolor #F0F0F0; the Total panel
    boxed too).  Bokeh 3.9 has one model that draws that (measured in
    headless Chrome): a ``Title``'s background covers its text only, a
    ``BoxAnnotation`` outside the frame is clipped away and an extra
    axis outlines one edge, while a horizontal ``ColorBar`` with no
    padding spans the frame and outlines all four edges.  So the box is
    a one-colour ``ColorBar`` named ``dash_by_label_box`` whose one tick
    label is the label's text, put where S28's ``dash_by_label`` Title
    is; that Title is hidden (it takes no space) and stays the label's
    text record.  Built after the canvas-text pass, so the text copied is
    final.  A panel with no label, or an empty one, gets no box.  Never
    raises; colours are the scheme's and names constants."""
    from bokeh.models import ColorBar, FixedTicker, LinearColorMapper, Title
    title, where = None, None
    for side in ("above", "below", "left", "right"):
        for m in list(getattr(fig, side, None) or ()):
            if isinstance(m, ColorBar) and m.name == "dash_by_label_box":
                return m
            if title is None and isinstance(m, Title) and \
                    getattr(m, "name", None) == "dash_by_label":
                title, where = m, side
    if title is None or not str(title.text or ""):
        return None
    if getattr(title, "_dash_boxed", False):
        # nobexpand's box is the Title's own (WP-41 BY-10), drawn once.
        return title
    bo = getattr(title, "_dash_box_opts", None) or {}
    inside = getattr(title, "_dash_inside", None)
    if inside is not None:
        return _dash_by_label_inside(fig, title, scheme, bo, inside, mult)
    if "nobox" in bo and "box" not in bo:
        # subtitle(, nobox): the label without its box (measured).
        return None
    try:
        mult = float(mult)
        if not math.isfinite(mult) or mult < 0:
            mult = 1.0
    except (TypeError, ValueError):
        mult = 1.0
    px = OptionTranslator.PX_PER_PT
    try:
        f_pt = OptionTranslator.css_to_pt(title.text_font_size)
    except Exception:  # noqa: BLE001
        f_pt = None
    font = (float(f_pt) * px if f_pt else 13.0) * mult
    top, bottom = getattr(scheme, "by_label_margin_rs", (0.6, 0.6))
    # WP-31 D10c: subtitle(, margin()) sets the box's top and bottom
    # margins (measured: style(econ)'s margin(small) against the default's,
    # by_remainder_truth.json bystyle_econ); a #pt side over the 4-inch
    # reference, as margin_sides gives it.
    if bo.get("margin") and scheme is not None and \
            hasattr(scheme, "margin_sides"):
        _ms = scheme.margin_sides(str(bo["margin"]).strip())
        if _ms:
            def _rs(v):
                if isinstance(v, tuple):
                    return float(v[1]) / OptionTranslator.PT_PER_RS
                return float(v)
            try:
                top, bottom = _rs(_ms[3]), _rs(_ms[2])
            except (TypeError, ValueError, IndexError):
                pass
    unit = OptionTranslator.PT_PER_RS * px
    lo = getattr(title, "_dash_label_opts", None) or {}
    ref = OptionTranslator.size_ref_of(fig)
    # WP-41 BY-10/BY-16: linegap() the line step, the font plus the gap at
    # by()'s multiplier (by_label_truth.json L10: 187.82 against a 105.13
    # font, linegap(3)); with no gap a step is the font (Q01).  Each line
    # after the first adds a step to the box.
    nlines = str(title.text).count("\n") + 1
    step = 1.0
    if lo.get("linegap"):
        try:
            gap = OptionTranslator.resolve_size(str(lo["linegap"]), "line",
                                                0.0, ref)
        except (ValueError, TypeError):
            gap = None
            _dash_style_note("subtitle(linegap)", lo["linegap"], "size")
        if gap is not None and font > 0:
            step = 1.0 + max(0.0, float(gap)) * px * mult / font
    h = int(round(font * (1.0 + (nlines - 1) * step)
                  + (float(top) + float(bottom)) * unit * mult))
    h = max(1, min(h, 2000))
    align = str(title.align or "center")
    t = 0.0 if align == "left" else 0.5
    line = float(getattr(scheme, "by_label_line_pt", 0.576)) * px * mult
    if lo.get("lwidth"):
        # lwidth(): the outline's width (L04: vthick 38.56 of 3240, seven
        # times the default's 5.51).
        try:
            line = float(OptionTranslator.translate_lwidth(
                str(lo["lwidth"]), None, ref)) * mult
        except (ValueError, TypeError):
            _dash_style_note("subtitle(lwidth)", lo["lwidth"], "line width")
    dash = None
    if lo.get("lpattern"):
        # lpattern(): the outline's pattern (L05: dash, 64.8 on, 32.4 off).
        try:
            dash = OptionTranslator.translate_lpattern(str(lo["lpattern"]))
        except (ValueError, TypeError):
            _dash_style_note("subtitle(lpattern)", lo["lpattern"],
                             "line pattern")
    fill = getattr(scheme, "by_label_fill", "#d9e6eb")
    outline = getattr(scheme, "by_label_outline", "#d9e6eb")
    colours = getattr(fig, "_dash_scheme_colours", None)

    def _col(*names):
        for n in names:
            if bo.get(n):
                # D80 batch 14: on the label's own key
                # (_dash_by_panel_label noted it).
                c = _textbox_color({"color": bo[n]}, None, colours=colours,
                                   option="subtitle(%s)" % n)
                if c is not None:
                    return c
        return None
    fill = _col("fcolor", "bfcolor", "bcolor") or fill
    # WP-31 D10c: blstyle(<linestyle>): the outline in that named line
    # style's colour (style(rescale)'s foreground: black under s2color,
    # measured); lcolor()/bcolor() still win.
    if bo.get("blstyle") and scheme is not None and \
            hasattr(scheme, "style_bundle"):
        try:
            _lb = scheme.style_bundle("line", str(bo["blstyle"]))
        except Exception:  # noqa: BLE001
            _lb = None
        if _lb and _lb.get("line"):
            outline = _lb["line"]
    outline = _col("lcolor", "bcolor") or outline
    if "nobexpand" in lo and "bexpand" not in lo:
        # WP-41 BY-10 (D-41-06.a): nobexpand's box is only as wide as its
        # text (L03: 483.64 of a 2196.62 plot region, centred; placement(e)
        # at its right end, L12): the Title's own background and border,
        # its padding the box's margin.  _dash_by_scale_panel scales the
        # Title's font and border later, not its padding.
        title.visible = True
        title.background_fill_color = fill
        title.background_fill_alpha = 1.0
        title.border_line_color = outline
        title.border_line_width = round(line / mult if mult > 0 else line, 3)
        if dash is not None:
            title.border_line_dash = dash
        title.padding = int(round(float(top) * unit * mult))
        title._dash_boxed = True
        return title
    fpx = "%gpx" % round(font, 2)
    if where in ("left", "right"):
        # WP-41 BY-18: a label at 2-4 or 8-10 o'clock is a strip beside
        # the plot region, as tall as it and as wide as the box's two
        # margins, the label horizontal at its middle, centred on it
        # (by_layout_truth.json Y11: 33.07 wide of the box's 138.38 at a
        # 105.13 font; the text overruns the strip, as twoway's does).
        w = max(1, int(round((float(top) + float(bottom)) * unit * mult)))
        box = ColorBar(
            name="dash_by_label_box", orientation="vertical", padding=0,
            margin=0, width=w,
            color_mapper=LinearColorMapper(palette=[fill], low=0, high=1),
            bar_line_color=outline, bar_line_width=round(line, 3),
            border_line_color=None, background_fill_alpha=0,
            major_tick_line_color=None, minor_tick_line_color=None,
            ticker=FixedTicker(ticks=[0.5]),
            major_label_overrides={0.5: str(title.text)},
            major_label_text_align="center",
            major_label_text_baseline="middle",
            major_label_text_font_size=fpx,
            major_label_text_color=title.text_color,
            major_label_text_font_style=title.text_font_style,
            major_label_text_font=title.text_font,
            label_standoff=-int(round(w / 2.0)))
        if title.text_alpha is not None:
            box.major_label_text_alpha = title.text_alpha
        if dash is not None:
            box.bar_line_dash = dash
        if where in ("left", "right"):
            # D80 batch 4: BokehJS starts a right strip's label at its
            # standoff, whatever its align, so the label is moved back by
            # half its width (twoway's own estimate, _dash_tw_text_em) to
            # stand centred on the strip, as twoway's Y11 labels do;
            # _dash_by_beside_borders makes room for it.  D80 batch 9: a
            # left strip's label ends at its standoff, so the same move
            # centres it (Y12); and as BokehJS draws a right strip's label
            # 3 px out past its standoff (measured), a left one is drawn
            # 3 px out too (the width scale's standoff less -3 px), so
            # both stand alike on their strips.
            est = _dash_tw_text_em(title.text) * font
            box.label_standoff = -int(round((w + est) / 2.0))
            box._dash_beside_est = est
            if where == "left":
                box._dash_ws_exact = {"label_standoff": (
                    float(box.label_standoff), -_DASH_BOKEH_AXIS_PAD_PX)}
        setattr(box, _DASH_GRAPH_TEXT_DONE, True)
        lst = list(getattr(fig, where))
        idx = next(i for i, m in enumerate(lst) if m is title)
        lst.insert(idx, box)
        setattr(fig, where, lst)
        title.visible = False
        return box
    just = _dash_by_label_just(lo)
    text = str(title.text)
    placed = just in ("left", "right") or "span" in lo
    if placed:
        # WP-41 BY-10 (D-41-06.b): the one tick at 0, moved along the bar
        # by the colour mapper's range, which the span hook's bylabel item
        # sets once the frame is laid out.
        t = 0.0
    frac = {"left": 0.0, "right": 1.0}.get(just, 0.5)
    # S3 batch 9 (D80): twoway centres a label's lines in its box, their
    # baselines one step apart and their middle as far below the box's
    # middle as a one-line label's baseline (by_label_truth.json Q01, Q04,
    # Q05, L10: 36.84 units, above the plot region or below it).  BokehJS
    # anchors the bar's label block at the end nearer the bar, as a
    # one-line label's, and grows it away from there, so the standoff is
    # lowered by half the added lines (measured in headless Chrome: the
    # lines' middle 16.5 px high at 1400 px above the plot region, 16 px
    # low below it, the first line over the box's top edge).
    drop = int(round((nlines - 1) * step * font / 2.0))
    box = ColorBar(
        name="dash_by_label_box", orientation="horizontal", padding=0,
        margin=0, height=h,
        color_mapper=LinearColorMapper(
            palette=[fill], low=(-frac if placed else 0),
            high=(1 - frac if placed else 1)),
        bar_line_color=outline, bar_line_width=round(line, 3),
        border_line_color=None, background_fill_alpha=0,
        major_tick_line_color=None, minor_tick_line_color=None,
        ticker=FixedTicker(ticks=[t]),
        major_label_overrides={t: text},
        major_label_text_align=(
            "center" if placed else ("left" if t == 0 else "center")),
        major_label_text_baseline="middle",
        major_label_text_font_size=fpx,
        major_label_text_color=title.text_color,
        major_label_text_font_style=title.text_font_style,
        major_label_text_font=title.text_font,
        label_standoff=int(-(h + font) // 2 - 2) - drop)
    if title.text_alpha is not None:
        box.major_label_text_alpha = title.text_alpha
    if dash is not None:
        box.bar_line_dash = dash
    if nlines > 1 or lo.get("linegap"):
        # S3 batch 9 (D80): BokehJS steps a line by its line height times
        # the font's own height (its ascent and descent, 1 +
        # _DASH_TITLE_LINE_EXCESS of the size; measured 31 px apart at a
        # 27.3 px text), where twoway steps it by the size, or the size and
        # linegap()'s gap (Q01, Q05: 105.13 units at a 105.13 font; L10:
        # 187.82), so the line height is that step over the font's height.
        box.major_label_text_line_height = round(
            step / (1.0 + _DASH_TITLE_LINE_EXCESS), 4)
    shift = _DASH_BY_LABEL_ALIGN_SHIFT.get(
        str(lo.get("alignment") or "").strip().lower())
    if shift is not None:
        # alignment(): the text up (top, bottom) or down (baseline) in its
        # box, which keeps its height (L07, L08, L16, L17, L19).  The
        # bar's labels sit above it, so a larger standoff raises the text.
        box.label_standoff = int(box.label_standoff - round(shift * font))
    if lo.get("bmargin") and scheme is not None and \
            hasattr(scheme, "margin_sides"):
        # bmargin(): a margin outside the box on every side (L11: medium,
        # 96.4 of 3240).  BokehJS keeps no margin round a ColorBar in a
        # side panel, so it is the bar's padding (its frame is drawn
        # round the bar only, the padding left clear).
        _bs = scheme.margin_sides(str(lo["bmargin"]).strip())
        if _bs:
            try:
                box.padding = int(round(max(
                    (float(v[1]) / OptionTranslator.PT_PER_RS
                     if isinstance(v, tuple) else float(v))
                    for v in _bs) * unit * mult))
            except (TypeError, ValueError):
                pass
        else:
            _dash_style_note("subtitle(bmargin)", lo["bmargin"], "margin")
    setattr(box, _DASH_GRAPH_TEXT_DONE, True)
    lst = list(getattr(fig, where))
    idx = next(i for i, m in enumerate(lst) if m is title)
    lst.insert(idx, box)
    setattr(fig, where, lst)
    title.visible = False
    if placed:
        inset = float(top) * unit * mult
        _dash_span(fig, box, "bylabel", side=where,
                   place=just if just in ("left", "right") else "center",
                   offset=round(inset, 3),
                   ref="panel" if "span" in lo else "",
                   mode="span" if "span" in lo else "")
    return box


def _dash_by_label_rows(figs, cells):
    """Give every by() panel label box of one grid row the row's tallest
    height (D80 batch 4): twoway draws each label box of a row as tall as
    the row's label of most lines, the text centred in it, above the plot
    region or below it, while another row keeps its own
    (by_label_truth.json Q01, Q04: both boxes 243.51 and 243.34 of 3240
    beside a two-line label; Q02's Total row and Q03's cols(1) rows
    138.21, one line).  *figs* are the panels, *cells* their (row,
    column) on the drawn grid.  Each horizontal ``dash_by_label_box``
    ColorBar shorter than its row's tallest takes that height, its tick
    label's standoff moved by half the difference so the text stays
    centred (an alignment() shift kept).  A strip beside the plot region
    (BY-18) and a panel without a box are left alone.  Idempotent; never
    raises."""
    from bokeh.models import ColorBar
    rows = {}
    for fig, rc in zip(figs or (), cells or ()):
        try:
            r = int(rc[0])
        except (TypeError, ValueError, IndexError):
            continue
        for side in ("above", "below"):
            for m in list(getattr(fig, side, None) or ()):
                if isinstance(m, ColorBar) and \
                        m.name == "dash_by_label_box" and \
                        m.orientation == "horizontal" and \
                        isinstance(m.height, int):
                    rows.setdefault(r, []).append(m)
    for boxes in rows.values():
        top = max(b.height for b in boxes)
        for b in boxes:
            if b.height >= top:
                continue
            try:
                font = float(str(b.major_label_text_font_size)
                             .replace("px", ""))
            except (TypeError, ValueError):
                font = 13.0
            b.label_standoff = int(
                b.label_standoff + int(-(top + font) // 2 - 2)
                - int(-(b.height + font) // 2 - 2))
            b.height = top


#: The stacked view of a by() grid (WP-30 P1.15c, D3 a, register
#: P1.15.3): when the grid stacks into one column (``_dash_reflow``'s
#: container query), every panel shows its axes and titles again and the
#: outer title cells hide; wide again, twoway's layout returns.  The
#: ruler is a one-pixel cell in a column of its own: in the grid it is a
#: pixel wide, stacked it takes the whole width like every cell (measured
#: in headless Chrome: a cell spanning columns reports one column's
#: width, and GridPlot keeps none).  Run on the document's ready event and
#: on window resizes, as the layout settles, and once a second (BokehJS
#: writes the widths with no change event).  Constant code: titles reach it as JSON data in
#: ``labels_json``.
_DASH_BY_STACK_JS = _DASH_RELAYOUT_JS + """
const restore = JSON.parse(labels_json);
let tries = 0;
let state = null;
function check() {
  let rw = 0;
  let pw = 0;
  try {
    rw = ruler.outer_width || 0;
    pw = panels[0].outer_width || 0;
  } catch (e) {
    rw = 0;
  }
  if (!(rw > 0 && pw > 0)) {
    if (tries < 120) {
      tries += 1;
      setTimeout(check, 500);
    }
    return;
  }
  const stacked = panels.length > 1 && rw > 0.5 * pw;
  if (stacked === state) {
    return;
  }
  state = stacked;
  // One layout for every set, through the queue (_DASH_RELAYOUT_JS).
  dash_batch(() => {
    for (let i = 0; i < axes.length; i++) {
      const r = restore[i];
      axes[i].visible = stacked ? r[3] : r[0];
      axes[i].axis_label = stacked ? r[2] : r[1];
    }
    for (const c of cells) {
      c.visible = !stacked;
    }
  });
}
let queued = false;
window.addEventListener("resize", function () {
  if (queued) {
    return;
  }
  queued = true;
  requestAnimationFrame(function () {
    queued = false;
    // BokehJS lays the grid out again after the resize, asynchronously:
    // look at it as it settles.
    setTimeout(check, 50);
    setTimeout(check, 300);
    setTimeout(check, 800);
  });
});
check();
// A layout that settles after those looks (a slow page, a container that
// changes width without a window resize) is caught within a second.
setInterval(check, 1000);
"""


def _dash_by_stack_hook(figs, axes, restore, cells, ruler):
    """The one ``CustomJS`` (named ``dash_by_stack``) that runs
    ``_DASH_BY_STACK_JS`` for a by() grid, or None for fewer than two
    panels.  *restore* is ``[[visible, wide_label, full_label], ...]``
    for *axes*, passed as JSON data."""
    from bokeh.models import CustomJS
    if len(figs or ()) < 2 or ruler is None:
        return None
    return CustomJS(
        name="dash_by_stack",
        args={"panels": list(figs), "axes": list(axes),
              "labels_json": json.dumps(restore, allow_nan=False),
              "cells": list(cells), "ruler": ruler},
        code=_DASH_BY_STACK_JS)


def _dash_by_stack_hooks(models):
    """The stacked-view hooks (``CustomJS`` named ``dash_by_stack``) of
    every by() grid under *models*: each grid's first panel carries its
    side record (``_dash_by_side``), whose ``hook`` it is."""
    out, seen = [], set()
    for root in models or ():
        refs = root.references() if hasattr(root, "references") else ()
        for m in refs:
            side = getattr(m, "_dash_by_side", None)
            hook = side.get("hook") if isinstance(side, dict) else None
            if hook is not None and getattr(hook, "name", "") == \
                    "dash_by_stack" and hook.id not in seen:
                seen.add(hook.id)
                out.append(hook)
    return out


def _dash_by_layout_options(graph_opts):
    """The grid options ``_dash_layout_cell`` places a by() graph's panels
    with: ``_dash_by_grid_options`` and, without rows() or cols(), the
    spec's ``by_cols``."""
    go = graph_opts or {}
    opts = _dash_by_grid_options(go.get("by"))
    if not opts["cols"] and not opts["rows"]:
        try:
            opts["cols"] = max(0, int(go.get("by_cols", "0") or 0))
        except (ValueError, TypeError):
            opts["cols"] = 0
    return opts


def _dash_by_region_margins(reg, gstart, sch):
    """``(graph, plot)``: by()'s graphregion(margin()) over *gstart* and
    its plotregion(margin()) (never below 0), each ``[left, right,
    bottom, top]`` in units, from *reg*
    (:func:`_dash_by_region_options`)."""
    g, p = list(gstart), [0.0] * 4
    for tok in reg["margin"]:
        row, _, rest = tok.partition("(")
        inner = rest[:-1] if rest.endswith(")") else rest
        _n, _c, val = inner.partition("(")
        val = val[:-1] if val.endswith(")") else val
        if row == "graphregion":
            g, _noted = _dash_margin_sides(val, g, sch)
        else:
            p, _noted = _dash_margin_sides(val, p, sch)

    def _num(v):
        if isinstance(v, tuple):
            v = float(v[1]) / OptionTranslator.PT_PER_RS
        try:
            v = float(v)
        except (TypeError, ValueError):
            return 0.0
        return v if math.isfinite(v) else 0.0
    return [_num(v) for v in g], [max(0.0, _num(v)) for v in p]


def _dash_by_grid_band(by_raw, scheme=None):
    """A panel grid's plotregion() as graph combine draws it (pair
    gl-plotregion, BUGS.md 10dec2026): ``{"fill", "margin", "inner"}`` --
    the colour of the band round the panels (None when plotregion()
    gives no fill), its width a side in px at the width scale's 1
    (plotregion(margin()), ``[left, right, bottom, top]``) and how far
    each outer panel's own graph reaches past its box (imargin()).
    graph combine's plot region lies inside the outer titles: they keep
    their places, and each panel stays its own graph on its own region.
    None when *by_raw* is no panel grid or gives neither."""
    opts = _dash_by_grid_options(by_raw)
    reg = _dash_by_region_options(by_raw)
    if not opts.get("grid") or not (reg["plotregion"] or reg["margin"]):
        return None
    sch = scheme if scheme is not None else SchemeParser.fallback()
    _g, p = _dash_by_region_margins(reg, [0.0] * 4, sch)
    fill = None
    if reg["plotregion"]:
        try:
            spec, _named = _dash_region_spec(
                reg["plotregion"], "plotregion",
                {"fill": None, "fill_alpha": None, "line": None,
                 "line_alpha": None, "line_width": 1, "line_dash": []}, sch)
            fill = spec.get("fill")
        except Exception:  # noqa: BLE001 -- nothing painted
            fill = None
    if not fill and not any(p):
        return None
    unit = OptionTranslator.PT_PER_RS * OptionTranslator.PX_PER_PT
    return {"fill": str(fill).lower() if fill else None,
            "margin": [v * unit for v in p],
            "inner": [float(v) * unit
                      for v in _dash_by_combine_sides(opts)]}


def _dash_by_array_styles(by_raw, scheme=None, graph_opts=None):
    """The CSS by()'s regions put on the panel array (WP-31 D10b): its
    margin() as padding and its plotregion() outline as a border, once
    around the array, as twoway draws them (by_remainder_truth.json
    regions_margin*, regions_plot_margin*, regions_plot_outline*).

    graphregion(margin()) insets by the margin less the scheme's graph
    margin (medium): large is 4.5 units, l+5 is 5 on the left; a smaller
    margin, which twoway draws as a larger array (WP-41 BY-18,
    by_layout_truth.json Y15 small 2.3 units, Y16 zero 3.5 on every
    side), is that much negative CSS margin with ``overflow: visible``.
    style(combine) insets the array by graph combine's regions
    (:data:`_DASH_BY_COMBINE_INSET_RS` plus a panel's own
    :data:`_DASH_BY_COMBINE_PANEL_MARGIN_RS`).  plotregion(margin()) insets by
    the margin itself (large 8, small 1.2).  A unit is 1% of the graph's
    smaller side, as in twoway, so the padding is a CSS percentage of the
    cell's width, the units times min(W, H) / W by the graph's ratio
    (xsize()/ysize() from *graph_opts*, else the scheme's graphsize), and
    follows a resize of the page (D39 D-37.a; it was px at dash's 4-inch
    reference).  ``{}`` when by() gives neither."""
    reg = _dash_by_region_options(by_raw)
    sch = scheme if scheme is not None else SchemeParser.fallback()
    out = {}
    combine = _dash_by_is_combine(by_raw)
    if reg["margin"] or combine:
        try:
            gstart = [float(v) for v in sch.graph_margin_sides()]
        except Exception:  # noqa: BLE001 -- the shipped default
            gstart = [3.5] * 4
        g, p = _dash_by_region_margins(reg, gstart, sch)
        side = [g[i] - gstart[i] + p[i] for i in range(4)]
        if combine:
            side = [v + _DASH_BY_COMBINE_INSET_RS
                    + _DASH_BY_COMBINE_PANEL_MARGIN_RS for v in side]
            # A panel grid's imargin(): the outer panels stand that much
            # nearer the edge or further from it than at the default.
            if _dash_by_grid_options(by_raw).get("grid"):
                side = [v + d for v, d in zip(
                    side, _dash_by_grid_edge_moves(by_raw))]
        k = _dash_short_side_share(graph_opts, sch)
        pct = [max(-1e4, min(1e4, v)) * k for v in side]
        if any(v >= 5e-5 for v in pct):
            # CSS order: top right bottom left; sides are l r b t.
            out["padding"] = " ".join("%.4g%%" % max(0.0, pct[i])
                                      for i in (3, 1, 2, 0))
        if any(v <= -5e-5 for v in pct):
            out["margin"] = " ".join("%.4g%%" % min(0.0, pct[i])
                                     for i in (3, 1, 2, 0))
            out["overflow"] = "visible"
            # The array widens by the two sides (a stretched grid keeps
            # its parent's width under a negative margin alone).
            out["max-width"] = "none"
            out["width"] = "calc(100%% + %.4g%%)" % (
                -min(0.0, pct[0]) - min(0.0, pct[1]))
    if reg["outline"]:
        base = {"fill": None, "fill_alpha": None, "line": None,
                "line_alpha": None,
                "line_width": getattr(sch, "plotregion_line_width", 1),
                "line_dash": []}
        try:
            spec, _named = _dash_region_spec(reg["outline"], "plotregion",
                                             base, sch)
        except Exception:  # noqa: BLE001 -- nothing drawn
            spec = {}
        col = spec.get("line")
        if col:
            try:
                w = max(1, int(round(float(spec.get("line_width") or 1))))
            except (TypeError, ValueError):
                w = 1
            style = "dashed" if spec.get("line_dash") else "solid"
            out["border"] = "%dpx %s %s" % (w, style, str(col).lower())
    # WP-41 BY-7: by(, bgcolor()) -- the last copy -- is the grid's
    # background, as twoway fills its canvas (by_text_truth.json bp80).
    bg = None
    _t = by_raw if isinstance(by_raw, str) else str(by_raw or "")
    _v, _comma, _subs = _t.partition(",")
    for tok in (_dash_by_tokens(_subs.strip()) if _comma else ()):
        if _dash_by_word(tok)[0] == "bgcolor" and "(" in tok:
            bg = _dash_by_word(tok)[3]
    if bg is not None and bg.strip():
        hx = _textbox_color({"color": bg.strip()}, None)
        if hx:
            out["background-color"] = str(hx).lower()
    return out


def _dash_by_side(figs, graph_opts, scheme, seen=None, key=""):
    """by()'s shared chrome for one graph's panels *figs* (WP-30 P1.15c);
    returns the side record ``_dash_layout_cell`` places, also stored on
    the first panel as ``_dash_by_side``.

    Run after the canvas-text pass in both modes, so every text it copies
    is final.  It reads the options (``_dash_by_axes_options``), places
    the panels as the layout will (S48's ``_dash_by_positions`` with the
    legend's and colour key's ``at()`` holes, which count in twoway's
    ``full_n``), draws the outer axes and clears the per-panel titles
    (``_dash_by_outer_axes``), builds the y- and x-title cells
    (``dash_by_ytitle``, ``dash_by_xtitle``) unless ``noytitles`` or
    ``noxtitles``, the one legend and colour key (``_dash_by_keys``),
    each panel label's box (``_dash_by_label_box``) at by()'s size
    multiplier, and the stacked view's hook.  WP-31 D10: every panel is
    stamped ``_dash_by_panel``; ``legend(ring(0))`` is drawn outside the
    panels at its compass, as twoway draws it (measured), and by()'s own
    graphregion()/plotregion() go on the array
    (:func:`_dash_by_apply_regions`)."""
    go = graph_opts or {}
    if not figs:
        return None
    for fig in figs:
        fig._dash_by_panel = True
    opts = _dash_by_axes_options(go.get("by"), scheme)
    opts["rescaled"] = _dash_by_rescale(str(go.get("by", "") or ""))
    if any("dash_gdot" in (getattr(r, "tags", None) or ())
           or (getattr(r, "_dash_shape_axes", None) or [None])[0] in fig.left
           for fig in figs for r in fig.renderers):
        # WP-52 GD-3: every panel of a dot graph, and of a graph whose
        # categories lie on the y side (hbar), has its category axis
        # (pairs gdot-by and hbar-by: Stata labels the lines and the
        # bars of each panel).
        opts["flags"] = dict(opts.get("flags") or {}, indiv_yaxes=True)
    own_words, _c = _dash_legend_parts(go.get("legend", ""))
    opts["own_legend_on"] = bool(own_words & {"on"}) and \
        "off" not in own_words
    keys = _dash_by_keys(figs, opts, scheme)
    gopts = _dash_by_layout_options(go)
    _cells, _r, _c2, extra = _dash_by_positions(
        len(figs), gopts, legend_at=keys["legend_at"],
        clegend_at=keys["clegend_at"])
    cells, nr, nc = extra["drawn"]
    positions = {i: rc for i, rc in enumerate(cells)}
    titles = _dash_by_outer_axes(figs, positions, opts)
    fl = opts["flags"]
    side = {"legend_at": keys["legend_at"], "clegend_at": keys["clegend_at"],
            "cells": [], "hook": None, "ring0": bool(keys.get("ring0")),
            "styles": _dash_by_array_styles(go.get("by", ""), scheme, go)}
    if _dash_panel_grid(go) is not None:
        side["lost"] = sum(_dash_by_grid_foot_lost(go.get("by")))
    tcells = []
    # WP-41 BY-12: by()'s l1title() and b1title() replace the shared y and
    # x titles, drawn even under noytitles/noxtitles, as twoway draws the
    # user's title; l2title(), r1title() and r2title() are cells of their
    # own (bygraph_g.class; by_text_truth.json bp72-bp76).  Built after
    # the canvas-text pass, so their text is finished here.
    eo = _dash_by_text_options(go.get("by"))
    edge = {}
    for k in ("l1title", "b1title", "l2title", "r1title", "r2title"):
        if eo.get(k):
            text = _dash_textbox(eo[k], k, seen, key)[0]
            if text:
                edge[k] = _dash_graph_text(text)[0]
    for d, name, where, flag in (("y", "dash_by_ytitle", "left",
                                  "outer_ytitles"),
                                 ("x", "dash_by_xtitle", "below",
                                  "outer_xtitles")):
        own = edge.get({"y": "l1title", "x": "b1title"}[d])
        if own:
            titles[d] = own
        # WP-41 41-05: style(combine) draws no shared axis title, as
        # graph combine draws none (P2: the five panels' own x titles
        # alone); by()'s l1title()/b1title() still draw.
        if (fl.get(flag) or own) and titles[d] and (
                own or not _dash_by_is_combine(go.get("by"))):
            prim = _dash_primary_axes(getattr(figs[0], d + "axis"),
                                      d + "_range_name")
            cell = _dash_by_title_cell(scheme, name, titles[d], where,
                                       prim[0] if prim else None)
            if own and scheme is not None and \
                    _dash_panel_grid(go) is not None:
                # WP-54 TR-54.9a: graph combine's own l1title() and
                # b1title(), in the scheme's edge title box (gl_plain:
                # 123.69 beside tick labels of 112.56), not at by()'s
                # axis title size.
                _st = scheme.textbox_style(scheme.edge_title_styles.get(
                    {"y": "l1title", "x": "b1title"}[d], "subheading"))
                for _t in getattr(cell, where):
                    if _st and getattr(_t, "name", "") == name + "_text":
                        _t.text_font_size, _t.text_color = _st
                if d == "y":
                    # graph combine's left title stays where it is
                    # under imargin(): back by what the padding gave
                    # the panels (_dash_by_grid_edge_moves).
                    _bo = _dash_by_grid_options(go.get("by"))
                    _mv = (_dash_by_combine_sides(_bo)[1]
                           - _dash_by_combine_margin(_bo)) \
                        * OptionTranslator.PT_PER_RS \
                        * OptionTranslator.PX_PER_PT
                    # ...and under plotregion(margin()), which stands
                    # between the title and the panels.
                    _mv -= ((_dash_by_grid_band(go.get("by"), scheme)
                             or {}).get("margin") or [0.0])[0]
                    if abs(_mv) > 1e-9:
                        cell.styles = {
                            **dict(cell.styles or {}),
                            "position": "relative",
                            "left": "calc(%.2fpx * var(--dash-by-k, 1))"
                            % _mv}
                if d == "x":
                    # no panel margin stands between the panels and
                    # graph combine's bottom title: its row is the
                    # grid's row gap shorter (gl_plain: the third row's
                    # middle at 0.744 of the height).
                    _back, _gap = _dash_by_grid_foot_gap(go.get("by"))
                    cell.styles = {
                        **dict(cell.styles or {}),
                        "margin-top": "calc(%.2fpx * var(--dash-by-k, 1))"
                        % -_back,
                        # the title itself at Stata's place (0.907)
                        "position": "relative",
                        # (plotregion(margin()) is above it)
                        "top": "calc(%.2fpx * var(--dash-by-k, 1))"
                        % (0.55 * _gap + ((_dash_by_grid_band(
                            go.get("by"), scheme) or {}).get("margin")
                            or [0.0] * 3)[2])}
            side["cells"].append((d + "title", cell, ""))
            tcells.append(cell)
    # WP-41 VF-6: a row whose first panel alone draws the shared y axis
    # takes it out into a cell of its own left of the row, so every panel
    # of the row keeps one plot-region width, as twoway's do
    # (by_layout_truth.json Y17); the stacked view gives it back.
    _rows = {}
    for i, fig in enumerate(figs):
        if i in positions:
            _rows.setdefault(int(positions[i][0]), []).append(
                (int(positions[i][1]), fig))

    _lefts = {id(fig): [a for a in _dash_primary_axes(fig.yaxis,
                                                      "y_range_name")
                        if a.visible and _dash_by_axis_side(fig, a) == "left"]
              for fig in figs}
    # WP-54 TR-54.9a: a panel grid shares no axis; each panel keeps its
    # own.  One that is Stata's by() graph (xtline, fcast graph) shares
    # them as by() does.
    _pgo = go.get("panel_grid") if isinstance(go, dict) else None
    _own = _dash_panel_grid(go) is not None and not _dash_panel_flag(
        (_pgo if isinstance(_pgo, dict) else {}).get("by"))
    # Every row or none (BUGS.md "Under by() with rescaled y axes, the
    # lone panel of a last row has its y axis away from it"): where a
    # row's panels each draw their own y axis (yrescale), the first
    # column's plot regions start after the widest of those axes, and a
    # row taken out into a cell left of them drew its axis that far
    # from its panel.
    for r in _rows:
        row = sorted(_rows[r], key=lambda t: t[0])
        if _lefts[id(row[0][1])] and any(_lefts[id(f)]
                                          for _c, f in row[1:]):
            _own = True
    for r in () if _own else sorted(_rows):
        row = sorted(_rows[r], key=lambda t: t[0])
        first = _lefts[id(row[0][1])]
        if not first or any(_lefts[id(f)] for _c, f in row[1:]):
            continue
        ax = first[0]
        cell = _dash_by_yaxis_cell(scheme, "dash_by_yaxis_%d" % r,
                                   row[0][1], ax)
        if cell is None:
            continue
        # D80 batch 9: the panel whose strip at 8-10 o'clock the cell
        # draws (_dash_by_left_strips).
        cell._dash_by_row_panel = row[0][1]
        if any(a is ax for a in titles["hidden"]):
            k = next(j for j, a in enumerate(titles["hidden"]) if a is ax)
            titles["restore"][k][0] = False
        else:
            titles["hidden"].append(ax)
            titles["restore"].append(
                [False, ax.axis_label,
                 None if ax.axis_label is None else str(ax.axis_label),
                 True])
        ax.visible = False
        # Drawn, in the row's cell: the tag says so to every reader.
        ax.tags = list(ax.tags or []) + ["dash_by_outer_yaxis"]
        side["cells"].append(("yaxis%d" % r, cell, ""))
        tcells.append(cell)
    yprim = _dash_primary_axes(figs[0].yaxis, "y_range_name")
    for k, where in (("l2title", "left"), ("r1title", "right"),
                     ("r2title", "right")):
        if k in edge:
            # Drawn at the right y title's angle, reading downward
            # (twoway reads r1title/r2title upward: 43-05, LT-19).
            cell = _dash_by_title_cell(scheme, "dash_by_" + k, edge[k],
                                       where, yprim[0] if yprim else None)
            side["cells"].append((k, cell, ""))
            tcells.append(cell)
    for k in ("legend", "plegend", "clegend"):
        if keys.get(k) is not None:
            side["cells"].append((k, keys[k], keys[k + "_side"]))
    m = _dash_by_size_mult(go.get("by"), extra["full_n"])
    # WP-41 PIC-13: a legend or colour key in an at() hole is drawn at
    # by()'s size multiplier, as twoway scales it (by_chrome_truth.json
    # K11: 2.953 against 3.474 rs; K12: 2.776 against 3.474), once; m
    # holds by(, scale()), so _dash_layout_cell's pass skips the cell.
    # The panels' own renderers, which the legend's keys also hold, are
    # left to their panels.
    _own = None
    for k in ("legend", "clegend"):
        if keys.get(k) is not None and keys.get(k + "_at"):
            if _own is None:
                _own = set()
                for fig in figs:
                    _own |= {id(x) for x in fig.references()}
            _dash_apply_scale(keys[k], m, keep=_own)
    for fig in figs:
        _dash_by_label_box(fig, scheme, m)
        # A spanned note or caption on a panel keeps its text box's margin
        # at by()'s size multiplier inside the panel's box (BUGS.md "A
        # spanned note or caption on a by() panel sat at the panel box's
        # end without its margin"; measured 19oct2026: 16.5 of 3240 with
        # two panels, 15.5 with five, stcolor's 0.6 units at .85 and .8).
        _cb = next((c for c in fig.js_property_callbacks.get(
            "change:" + _DASH_SPAN_KEYS[0], [])
            if getattr(c, "code", None) == _DASH_SPAN_JS), None)
        if _cb is not None:
            _items = []
            for _it in _cb.args.get("items", []):
                _it = list(_it) + [0.0] * (7 - len(_it))
                _tags = [str(t) for t in (getattr(_it[0], "tags", None)
                                          or [])]
                _opt = _tags[1] if len(_tags) > 1 and _tags[0] == \
                    "dash_textbox" else "title"
                if _it[1] == "title" and _it[3] in ("left", "right") and \
                        not getattr(_it[0], "padding", 0):
                    _rel = _dash_textbox_margin_rel(scheme, _opt)
                    if _rel is not None:
                        _it[6] = float(_rel[0 if _it[3] == "left" else 1]) \
                            * float(m)
                _items.append(_it)
            _cb.args = dict(_cb.args, items=_items)
    if nc > 1:
        ruler = _dash_by_cell(scheme, "dash_by_ruler", (None, 1))
        ruler.min_width = 1
        ruler.min_border = 0
        side["hook"] = _dash_by_stack_hook(figs, titles["hidden"],
                                           titles["restore"], tcells, ruler)
    chrome = getattr(figs[0], "_dash_by_chrome", None) or {}
    for k in ("rtext", "ltext"):
        # WP-41 BY-18: by()'s title beside the panels (_dash_by_chrome).
        if chrome.get(k) is not None:
            side["cells"].append((k, chrome[k], ""))
    _dash_by_apply_regions(
        figs, [chrome.get("head"), chrome.get("foot"), chrome.get("ring0")]
        + [c for _k, c, _w in side["cells"]], go, scheme, seen, key)
    figs[0]._dash_by_side = side
    return side


def _dash_by_panel_borders(children, left_px):
    """A by() grid's outer y axis cells over their panels' left margin
    (WP-41 41-05): each row's dash_by_yaxis_ cell reaches *left_px* (the
    panel's left border, at the 4-inch unit) into its panel's column by a
    negative right margin that follows the width scale (``--dash-by-k``,
    set by ``_DASH_WIDTH_SCALE_JS``), so its labels sit on the frame and
    every panel keeps one frame width, as twoway's (G_by_stcolor: 569.5
    and 569.4 px); the y title's cell takes the margin on its right,
    between the title and the labels, as twoway's panel margin lies."""
    kids = [tuple(c) for c in (children or [])]
    yrows = {int(c[1]) for c in kids if str(getattr(
        c[0], "name", "") or "").startswith("dash_by_yaxis_")}
    for c in kids:
        nm = str(getattr(c[0], "name", "") or "")
        if nm.startswith("dash_by_yaxis_") and float(left_px) > 0:
            # D80 batch 9: *left_px* may be twoway's unrounded margin.
            c[0].styles = {**dict(c[0].styles or {}),
                           "margin-right":
                           "calc(-%.4gpx * var(--dash-by-k, 1))"
                           % float(left_px),
                           "min-width": "max-content"}
        elif nm == "dash_by_ytitle" and yrows:
            c[0].min_border_right = int(left_px)
            c[0]._dash_by_mb = True


#: twoway's text baseline below the top of its text box, over the text's
#: size: by()'s shared y title, reading upward, has its baseline 0.699 of
#: its size in from the graph margin, its box as wide as its size
#: (by_layout_truth.json Y11d: 192.11 for 112.56 from the margin's 113.4;
#: Y16, margin(zero): 78.71; Y24, noytitles: the labels 112.56 further
#: left).
_DASH_TW_BASELINE_EM = 78.71 / 112.56

#: BokehJS's text box ascent over the text's size: the font's ascent
#: (Chrome's fontBoundingBoxAscent for Helvetica, 92 at 100 px, measured
#: 20nov2026), the rest of its 1 + ``_DASH_TITLE_LINE_EXCESS`` below the
#: baseline (23).
_DASH_BOKEH_ASCENT_EM = 0.92

#: twoway's room between a by() panel's left margin and the left edge of
#: its y labels: a third of the labels' size plus 0.662 units at by()'s
#: size multiplier (by_layout_truth.json, stcolor 5400 x 3240: Y11d 50.1,
#: Y22 by(rep78) 47.5, Y25 labsize(large) 62.8 for label sizes 95.68,
#: 89.94 and 133.82 at multipliers 0.85, 0.8 and 0.85; Y04b compact the
#: same without the margin).
_DASH_BY_YLABEL_ROOM = (1.0 / 3.0, 0.662)


def _dash_by_ylabel_room(lab_pt, m):
    """twoway's room between a by() panel's left margin and its y labels
    (``_DASH_BY_YLABEL_ROOM``), in nominal px, for labels of *lab_pt*
    points at by()'s size multiplier *m*."""
    T = OptionTranslator
    a, b = _DASH_BY_YLABEL_ROOM
    try:
        mm = float(m)
    except (TypeError, ValueError):
        mm = 1.0
    return a * float(lab_pt) * T.PX_PER_PT + b * T.PT_PER_RS * T.PX_PER_PT * mm


def _dash_by_ytitle_room(children, left_px, m, hosted=False):
    """by()'s shared y title where twoway draws it, and its gap to the y
    labels (D86, S3 batch 4).  The ``dash_by_ytitle`` cell among
    *children* reaches left by the title's BokehJS ascent less twoway's
    baseline depth (``_DASH_BOKEH_ASCENT_EM``, ``_DASH_TW_BASELINE_EM``),
    so its baseline lies where twoway's does, and its right border ends
    its column where twoway's title box ends; with the rows' outer y axis
    cells, the border also holds the panels' margin *left_px* and twoway's
    room before the labels (``_DASH_BY_YLABEL_ROOM``: the axis cells'
    label size and by()'s multiplier *m*), less BokehJS's own padding
    there (``_DASH_BOKEH_AXIS_PAD_PX``).  Lengths are nominal px at the
    width scale (``--dash-by-k``): the whole px in ``min_border_right``,
    the rest in CSS.  Measured in headless Chrome at 1400 px (Y11d):
    the title's ink 35.4 .. 62.4 and the labels' from 96.4 before,
    twoway's 28.5 .. 56.3 and 101.6.  Cells left of the title (l2title,
    a left legend, a title at 9 o'clock) stack above it, so its reach
    covers none of them.  Run once the grid's cells take their final
    sizes (by()'s multiplier and scale()).  *hosted* (D80 batch 9): the
    outer y axis cells draw the first column's label strips at 8-10
    o'clock, with twoway's room before the labels after them
    (``_dash_by_left_strips``), so the border holds the margin alone.
    Returns the title cell, or None."""
    from bokeh.models import Title
    T = OptionTranslator
    kids = [tuple(c) for c in (children or [])]
    at = next((c for c in kids if str(getattr(c[0], "name", "") or "")
               == "dash_by_ytitle"), None)
    if at is None:
        return None
    cell = at[0]
    title = next((t for t in (getattr(cell, "left", None) or ())
                  if isinstance(t, Title)), None)
    pt = T.css_to_pt(title.text_font_size) if title is not None else None
    if not pt or not title.text:
        return None
    s = float(pt) * T.PX_PER_PT
    reach = (_DASH_BOKEH_ASCENT_EM - _DASH_TW_BASELINE_EM) * s
    room = s + reach - (1.0 + _DASH_TITLE_LINE_EXCESS) * s
    pad = 0.0
    axes = [c[0] for c in kids if str(getattr(c[0], "name", "") or "")
            .startswith("dash_by_yaxis_")]
    lab = None
    for cax in axes:
        ax = next(iter(getattr(cax, "left", None) or ()), None)
        lab = T.css_to_pt(getattr(ax, "major_label_text_font_size", None))
        if lab:
            break
    if lab:
        room += float(left_px)
        if not hosted:
            room += _dash_by_ylabel_room(lab, m)
            pad = _DASH_BOKEH_AXIS_PAD_PX
    room = max(0.0, room)
    whole = int(math.floor(room))
    cell.min_border_right = whole
    cell._dash_by_mb = True
    cell.styles = {**dict(cell.styles or {}),
                   "margin-left": "calc(-%.4gpx * var(--dash-by-k, 1))"
                   % reach,
                   "margin-right": "calc(%.4gpx * var(--dash-by-k, 1) - %gpx)"
                   % (room - whole, pad),
                   # Its canvas keeps its width; the margins move it.
                   "min-width": "max-content"}
    r0, c0 = int(at[1]), int(at[2])
    r1 = r0 + (int(at[3]) if len(at) >= 5 else 1)
    for c in kids:
        if c is at or len(c) < 3 or not str(getattr(c[0], "name", "")
                                             or "").startswith("dash_by_"):
            continue
        span = int(c[4]) if len(c) >= 5 else 1
        rows = int(c[3]) if len(c) >= 5 else 1
        if span > 0 and int(c[2]) + span <= c0 and int(c[1]) < r1 \
                and int(c[1]) + rows > r0 and hasattr(c[0], "styles"):
            st = dict(c[0].styles or {})
            st.setdefault("z-index", "1")
            c[0].styles = st
    return cell


def _dash_by_axis_room(children, left_px, m, titled, hosted=False):
    """twoway's room left of a by() graph's y labels where no shared y
    title's cell holds it (BUGS.md "twoway by() with an empty y title",
    11dec2026).  twoway keeps each panel's margin *left_px* and its room
    before the labels (``_DASH_BY_YLABEL_ROOM``) whether or not a title
    is drawn (by_layout_truth.json Y24, noytitles: the labels the title's
    box further left, no more), and round every panel that draws its own
    y axis (yrescale, iyaxes: 59 px of 720 between two panels' heading
    bars, 30 with a shared axis).  (1) Not *titled* (``ytitle("")``,
    noytitles): each row's outer y axis cell among *children* stands that
    far from the graph's edge.  (2) A panel that draws its own labelled
    left y axis takes a spacer (``dash_by_label_room``) outside it, less
    BokehJS's padding after the labels; its border held the margin
    alone, which the axis filled.  Lengths are nominal px at the width
    scale.  Returns the models changed."""
    from bokeh.models import ColorBar, FixedTicker, LinearColorMapper
    T = OptionTranslator
    out = []
    for c in children or ():
        cell = c[0]
        nm = str(getattr(cell, "name", "") or "")
        outer = nm.startswith("dash_by_yaxis_")
        if not outer and type(cell).__name__ != "figure":
            continue
        if outer and (titled or hosted):
            continue
        if not outer and (nm.startswith("dash_by_") or any(
                getattr(x, "name", None) == "dash_by_label_room"
                for x in (cell.left or ()))):
            continue
        axes = [a for a in (cell.left or ())
                if not isinstance(a, ColorBar)
                and hasattr(a, "major_label_text_font_size")
                and a.visible]
        if not axes:
            continue
        try:
            lab = T.css_to_pt(axes[0].major_label_text_font_size)
        except Exception:  # noqa: BLE001
            lab = None
        if not lab:
            continue
        # Measured 11dec2026 at 720 px (ctl-by-* pairs): with the whole
        # room the plot regions stood 3 px right of twoway's.
        room = max(0.0, float(left_px) + _dash_by_ylabel_room(lab, m)
                   - _DASH_BOKEH_AXIS_PAD_PX)
        if outer:
            cell.styles = {**dict(cell.styles or {}),
                           "margin-left":
                           "calc(%.4gpx * var(--dash-by-k, 1))" % room}
            out.append(cell)
            continue
        spacer = ColorBar(
            name="dash_by_label_room", orientation="vertical", padding=0,
            margin=0, width=max(1, int(round(room))),
            color_mapper=LinearColorMapper(palette=["#ffffff"], low=0,
                                           high=1),
            scale_alpha=0.0, bar_line_color=None, border_line_color=None,
            background_fill_alpha=0, major_tick_line_color=None,
            minor_tick_line_color=None, ticker=FixedTicker(ticks=[]),
            label_standoff=0)
        spacer._dash_ws_exact = {"width": (room, _DASH_BOKEH_AXIS_PAD_PX)}
        setattr(spacer, _DASH_GRAPH_TEXT_DONE, True)
        cell.add_layout(spacer, "left")
        out.append(cell)
    return out


def _dash_by_left_strips(children, hook, left_px, m):
    """The first column's panel label strips at 8-10 o'clock where twoway
    draws them, left of the outer y axis (D80 batch 9; by_layout_truth.json
    Y12: the strip at 339.36 of 5400, the panel margin past the y title's
    box, then twoway's room before the y labels ending at 529.03, and the
    plot region at 586.41).  For each outer y axis cell among *children*
    whose row's panel (``_dash_by_row_panel``) has a left strip, the cell
    draws a copy of the strip outside its axis, a spacer
    (``dash_by_label_room``) of twoway's room before the labels
    (``_dash_by_ylabel_room`` at by()'s multiplier *m*, less BokehJS's 3 px
    after the labels, drawn by the width scale from ``_dash_ws_exact``)
    between them; the panel's own strip is hidden there and shown by the
    stacked view (*hook*, ``_DASH_BY_STACK_JS``), where each panel draws
    its own axis.  The cell reaches over the y title's cell by the label's
    reach past the strip (its standoff, twoway's estimate of its width,
    the label's 3 px out and BokehJS's 3 px after it), its canvas clear, and into its panel's column by the
    margin *left_px* and the strip, which the panel's border holds
    (``_dash_by_beside_borders``).  Lengths are nominal px at the width
    scale (``--dash-by-k``).  Returns the cells changed."""
    from bokeh.models import ColorBar, FixedTicker, LinearColorMapper
    T = OptionTranslator
    skip = {"color_mapper", "ticker", "js_property_callbacks",
            "js_event_callbacks", "subscribed_events", "syncable"}
    out = []
    for c in children or ():
        cell = c[0]
        if not str(getattr(cell, "name", "") or "").startswith(
                "dash_by_yaxis_"):
            continue
        panel = getattr(cell, "_dash_by_row_panel", None)
        box = next((x for x in (getattr(panel, "left", None) or ())
                    if isinstance(x, ColorBar)
                    and x.name == "dash_by_label_box" and x.visible
                    and getattr(x, "_dash_beside_est", None) is not None),
                   None) if panel is not None else None
        axes = [a for a in (cell.left or ()) if not isinstance(a, ColorBar)]
        if box is None or not axes:
            continue
        try:
            lab = T.css_to_pt(axes[0].major_label_text_font_size)
        except Exception:  # noqa: BLE001
            lab = None
        room = _dash_by_ylabel_room(lab, m) if lab else 0.0
        kw = {k: v for k, v in box.properties_with_values(
            include_defaults=False).items() if k not in skip}
        cm = box.color_mapper
        copy = ColorBar(**kw, color_mapper=LinearColorMapper(
            palette=list(cm.palette), low=cm.low, high=cm.high),
            ticker=FixedTicker(ticks=list(box.ticker.ticks)))
        copy._dash_beside_est = box._dash_beside_est
        if getattr(box, "_dash_ws_exact", None):
            copy._dash_ws_exact = dict(box._dash_ws_exact)
        setattr(copy, _DASH_GRAPH_TEXT_DONE, True)
        spacer = ColorBar(
            name="dash_by_label_room", orientation="vertical", padding=0,
            margin=0, width=max(1, int(round(room))),
            color_mapper=LinearColorMapper(palette=["#ffffff"], low=0,
                                           high=1),
            scale_alpha=0.0, bar_line_color=None, border_line_color=None,
            background_fill_alpha=0, major_tick_line_color=None,
            minor_tick_line_color=None, ticker=FixedTicker(ticks=[]),
            label_standoff=0)
        spacer._dash_ws_exact = {"width": (room, _DASH_BOKEH_AXIS_PAD_PX)}
        setattr(spacer, _DASH_GRAPH_TEXT_DONE, True)
        cell.left = [axes[0], spacer, copy] + [
            x for x in cell.left if x is not axes[0]]
        cell.border_fill_alpha = 0.0
        cell.background_fill_alpha = 0.0
        box.visible = False
        reach = max(0.0, float(box.label_standoff)
                    + float(box._dash_beside_est))
        cell.styles = {
            **dict(cell.styles or {}),
            # BokehJS's 3 px after the label and the label's 3 px out.
            "margin-left": "calc(-%.4gpx * var(--dash-by-k, 1) - %gpx)"
            % (reach, 2.0 * _DASH_BOKEH_AXIS_PAD_PX),
            "margin-right": "calc(-%.4gpx * var(--dash-by-k, 1))"
            % (float(left_px) + float(box.width))}
        if hook is not None:
            args = dict(hook.args)
            rest = json.loads(args.get("labels_json") or "[]")
            args["axes"] = list(args.get("axes") or []) + [box]
            args["labels_json"] = json.dumps(
                rest + [[False, None, None, True]], allow_nan=False)
            hook.args = args
        out.append(cell)
    return out


def _dash_by_beside_borders(children):
    """Room for by()'s panel labels at 2-4 o'clock as twoway draws them
    (D80 batch 4; by_layout_truth.json Y11 against Y11d): each strip
    comes out of its plot region alone, every region one width less the
    strip's, and each label, centred on its strip, runs past it over the
    region and into the gap beyond, uncut.  Each such panel's right
    border is its by() margin, the strip and X px more, X the room the
    widest label needs past them (its standoff, ``_dash_beside_est`` set
    by ``_dash_by_label_box`` and BokehJS's 3 px label padding), at most
    a pixel less than the panels' left border, so a canvas never covers
    the next panel's plot region; a negative right margin of X px at the
    width scale (``--dash-by-k``) lets the canvas reach that far into the
    next column or the graph's margin, so the regions keep their places.
    A panel stacks above the panel to its right (z-index), and each outer
    y axis cell above every panel, so a label past its canvas's column is
    drawn and the y labels stay on top.  Returns X (0: no such strip)."""
    from bokeh.models import ColorBar
    kids = [tuple(c) for c in (children or [])]
    boxed = []
    for c in kids:
        if str(getattr(c[0], "name", "") or "").startswith("dash_by_"):
            continue
        for side in ("right", "left"):
            m = next((m for m in list(getattr(c[0], side, None) or ())
                      if isinstance(m, ColorBar)
                      and m.name == "dash_by_label_box"
                      and getattr(m, "_dash_beside_est", None) is not None),
                     None)
            if m is not None:
                boxed.append((c, m, side))
                break
    if not boxed:
        return 0
    # D80 batch 9: at 8-10 o'clock the same on the panels' left (Y12):
    # the reach is into the column to the left, each panel over the one
    # to its left.
    side = boxed[0][2]
    near, far = (("min_border_right", "min_border_left") if side == "right"
                 else ("min_border_left", "min_border_right"))
    need, room = 0.0, None
    for c, m, _s in boxed:
        r0 = int(getattr(c[0], near, 0) or 0)
        # BokehJS's room for the strip's label: its standoff, its width
        # and 3 px, less the strip and the by() margin already there.
        need = max(need, float(m.label_standoff) + float(m._dash_beside_est)
                   + 3.0 - r0)
        lb = int(getattr(c[0], far, 0) or 0) - 1
        room = lb if room is None else min(room, lb)
    x = max(0, min(int(math.ceil(need)), room))
    top = max(int(c[2]) for c in kids) + 2
    for c, m, _s in boxed:
        setattr(c[0], near, int(getattr(c[0], near, 0) or 0)
                + int(m.width) + x)
        z = top - int(c[2]) if side == "right" else int(c[2]) + 1
        st = {**dict(c[0].styles or {}), "z-index": str(z)}
        if x > 0:
            # The host is no wider than its column (Bokeh's max-width
            # rule), so the reach is a width as well as a margin.
            st["margin-" + side] = "calc(-%dpx * var(--dash-by-k, 1))" % x
            st["width"] = "calc(100%% + %dpx * var(--dash-by-k, 1))" % x
            st["max-width"] = "none"
        c[0].styles = st
    for c in kids:
        if str(getattr(c[0], "name", "") or "").startswith("dash_by_yaxis_"):
            c[0].styles = {**dict(c[0].styles or {}), "z-index": str(top + 1)}
    return x


def _dash_by_row_gaps(children, rows_px):
    """The gaps under a by() grid's panels as twoway's (WP-41 41-05): the
    grid's rows are *rows_px* apart (by_indiv's bottom and top margins,
    at the 4-inch unit), right between panel rows; the x title's row
    keeps the panels' bottom margin alone (half), and the foot's row
    (the note and caption) 0.7 units under the x title (G_by_stcolor at
    1400 x 840: the x labels' foot 731, the x title 746 .. 775, the note
    781 .. 804).  Negative top margins that follow the width scale
    (``--dash-by-k``)."""
    unit = OptionTranslator.PT_PER_RS * OptionTranslator.PX_PER_PT
    pull = {"dash_by_xtitle": rows_px / 2.0,
            "dash_by_foot": rows_px - 0.7 * unit}
    names = {str(getattr(c[0], "name", "") or "") for c in children or ()}
    if "dash_by_ring0" in names:
        # S3 batch 4: by()'s ring(0) row takes the panels' bottom margin
        # alone, the x title 0.7 units under it, as the note's under the
        # x title.
        pull = {"dash_by_ring0": rows_px / 2.0,
                "dash_by_xtitle": rows_px - 0.7 * unit,
                "dash_by_foot": rows_px - 0.7 * unit}
    for c in children or ():
        nm = str(getattr(c[0], "name", "") or "")
        px = pull.get(nm)
        if nm == "dash_by_foot" and not names & {"dash_by_xtitle",
                                                 "dash_by_ring0"}:
            px = rows_px / 2.0
        if px is None or px <= 0:
            continue
        c[0].styles = {**dict(c[0].styles or {}),
                       "margin-top": "calc(-%.4gpx * var(--dash-by-k, 1))"
                       % px}
    # With no row under the panels (xtitle(""), note("") and no legend
    # below) twoway still keeps the last row's bottom margin (BUGS.md
    # "twoway by() with an empty y title", 11dec2026: the x labels' foot
    # at 405 of 432, dash's at 416).
    kids = [c for c in children or () if len(c) >= 3]
    if kids and rows_px > 0:
        def _end(c):
            return int(c[1]) + (int(c[3]) if len(c) >= 5 else 1)
        def _panel(x):
            return type(x).__name__ == "figure" and not str(
                getattr(x, "name", "") or "").startswith("dash_by_")
        ends = [_end(c) for c in kids if _panel(c[0])]
        last = max(ends) if ends else None
        if last is not None and not any(int(c[1]) >= last for c in kids):
            for c in kids:
                if _panel(c[0]) and _end(c) == last:
                    c[0].styles = {**dict(c[0].styles or {}),
                                   "margin-bottom":
                                   "calc(%.4gpx * var(--dash-by-k, 1))"
                                   % (rows_px / 2.0)}


def _dash_by_ruler_column(children, ruler):
    """*children* (a by() grid's) with the stacked view's *ruler* in a
    column of its own just right of the panels (WP-45 GW-6): the columns
    from there on move one right and a cell spanning across it spans one
    more, so by()'s r1title, r2title and a right legend end at the graph
    region's edge, as twoway draws them (by_text_truth.json bp75: R2's
    box ends at the margin, 5286.6 of 5400), not one grid gap short."""
    kids = [tuple(c) for c in (children or [])]
    panels = [c for c in kids if not str(
        getattr(c[0], "name", "") or "").startswith("dash_by_")]
    if not panels:
        n = max([int(c[2]) + (int(c[4]) if len(c) >= 5 else 1)
                 for c in kids] or [0])
        return kids + [(ruler, 0, n, 1, 1)]
    at = max(int(c[2]) + (int(c[4]) if len(c) >= 5 else 1) for c in panels)
    row = min(int(c[1]) for c in panels)
    out = []
    for c in kids:
        col = int(c[2])
        span = int(c[4]) if len(c) >= 5 else 1
        if col >= at:
            c = (c[0], c[1], col + 1) + c[3:]
        elif len(c) >= 5 and col + span > at:
            c = c[:4] + (span + 1,)
        out.append(c)
    return out + [(ruler, row, at, 1, 1)]


def _dash_by_side_grid(grid, side, nrows, ncols):
    """Place a by() grid's side cells around its panels (WP-30 P1.15c);
    returns the grid's column count.

    The y-title cell takes a column of its own left of the panels and the
    x-title cell a row below them, over the panel columns; a legend or
    colour-key cell sits right of, left of (before the y-title column),
    above or below everything, spanning it, or, placed with ``at()``, in
    its hole's cell (``side["at_cells"]``).  Every side child is a 5-tuple; panel children keep
    their form."""
    if side and side.get("styles"):
        # WP-31 D10b: by()'s region margin() and outline, once around
        # the array.
        grid.styles = {**dict(grid.styles or {}), **side["styles"]}
    if side and side.get("lost"):
        # A panel grid's bottom rows gave back less of the row gap than
        # graph combine's (_dash_by_grid_foot_lost): the array is that
        # much taller, for its panels, and no taller in the page.
        from bokeh.models import InlineStyleSheet
        grid.stylesheets = list(grid.stylesheets) + [InlineStyleSheet(
            css=":host > .bk-GridBox{height:calc(100%% + %.2fpx * "
                "var(--dash-by-k, 1));margin-bottom:calc(-%.2fpx * "
                "var(--dash-by-k, 1));}" % (side["lost"], side["lost"]),
            tags=["dash_by_lost"])]
    if not side or not side.get("cells"):
        return ncols
    kids = [tuple(c) for c in (grid.children or [])]
    kinds = {k: (cell, where) for k, cell, where in side["cells"]}
    at_cells = side.get("at_cells") or {}
    # WP-41 VF-6: each row's outer y axis cell, right of the y title.
    yax = {int(k[5:]): cell for k, (cell, _w) in kinds.items()
           if k.startswith("yaxis") and k[5:].isdigit()}
    ny = int(bool(yax))
    left_cols = int("ytitle" in kinds) + int("l2title" in kinds) + ny
    # WP-41 BY-14: by(, plegend())'s cell is placed as the legend's.
    keyk = ("legend", "plegend", "clegend")
    for k in keyk:
        if k in kinds and k not in at_cells and kinds[k][1] == "left":
            left_cols += 1
    top_rows = sum(1 for k in keyk if k in kinds
                   and k not in at_cells and kinds[k][1] == "above")
    kids = [(c[0], int(c[1]) + top_rows, int(c[2]) + left_cols) + c[3:]
            for c in kids]
    p0r, p0c = top_rows, left_cols
    # WP-31 D10: legend(ring(0)) is inside the array, so below or left of
    # the panels it sits between them and the outer axis title (measured:
    # by_remainder_truth.json legend_ring0_hole above the x title,
    # legend_beside below it).
    inner = bool(side.get("ring0")) and "legend" in kinds \
        and "legend" not in at_cells \
        and kinds["legend"][1] in ("below", "left")
    out = list(kids)
    for k in ("legend", "clegend"):
        if k in at_cells and k in kinds:
            r, c = at_cells[k]
            out.append((kinds[k][0], p0r + int(r), p0c + int(c), 1, 1))
    inner_left = inner and kinds["legend"][1] == "left"
    sp = grid.spacing
    col_sp = int(sp[1] if isinstance(sp, (tuple, list)) else (sp or 0))
    for r, cell in sorted(yax.items()):
        # Against its row's first panel, across the panels' spacing, as
        # the axis was drawn on the panel's own edge.
        if col_sp > 0:
            cell.styles = {**dict(cell.styles or {}),
                           "margin-right": "-%dpx" % col_sp,
                           "min-width": "max-content"}
        out.append((cell, p0r + r, p0c - 1, 1, 1))
    if "ytitle" in kinds:
        out.append((kinds["ytitle"][0], p0r,
                    p0c - 1 - ny - int(inner_left), nrows, 1))
    if "l2title" in kinds:
        # WP-41 BY-12: left of the y title, inside a left legend.
        out.append((kinds["l2title"][0], p0r,
                    p0c - 1 - ny - int(inner_left) - int("ytitle" in kinds),
                    nrows, 1))
    if inner_left:
        out.append((kinds["legend"][0], p0r, p0c - 1 - ny, nrows, 1))
    row = p0r + nrows
    if inner and not inner_left:
        out.append((kinds["legend"][0], row, 0, 1, -1))
        row += 1
    if "xtitle" in kinds:
        # WP-41 VF-6: under the panels and their outer y axis, as twoway
        # centres b1title on the panels plus their axes.
        out.append((kinds["xtitle"][0], row, p0c - ny, 1, ncols + ny))
        row += 1
    total = p0c + ncols
    # WP-41 BY-12: r1title then r2title right of the panels, inside a
    # right legend (measured: by(foreign, r1title() legend(pos(3)))
    # draws the title at x 3995 of 5400, the legend at 4466).
    for k in ("r1title", "r2title"):
        if k in kinds:
            out.append((kinds[k][0], p0r, total, nrows, 1))
            total += 1
    lc, tr = 0, 0
    for k in keyk:
        if k not in kinds or k in at_cells or (k == "legend" and inner):
            continue
        cell, where = kinds[k]
        if where == "right":
            out.append((cell, p0r, total, nrows, 1))
            total += 1
        elif where == "left":
            out.append((cell, p0r, lc, nrows, 1))
            lc += 1
        elif where == "above":
            out.append((cell, tr, 0, 1, -1))
            tr += 1
        else:
            out.append((cell, row, 0, 1, -1))
            row += 1
    # WP-41 BY-18: by()'s title at 8-10 o'clock left of everything and
    # at 2-4 right of everything, over the panel rows (by_layout_truth.json
    # Y13, Y13b).
    if "ltext" in kinds:
        out = [c if (len(c) >= 5 and c[4] == -1) else
               (c[0], c[1], int(c[2]) + 1) + tuple(c[3:]) for c in out]
        out.append((kinds["ltext"][0], p0r, 0, nrows, 1))
        total += 1
    if "rtext" in kinds:
        out.append((kinds["rtext"][0], p0r, total, nrows, 1))
        total += 1
    grid.children = [c if len(c) < 5 or c[4] != -1 else
                     (c[0], c[1], c[2], c[3], total) for c in out]
    return total


def _dash_by_tokens_commas(raw):
    """*raw* cut at each comma outside quotes and parentheses."""
    out, cur, depth, quote = [], [], 0, False
    for ch in raw:
        if ch == '"':
            quote = not quote
        elif not quote and ch == "(":
            depth += 1
        elif not quote and ch == ")" and depth:
            depth -= 1
        elif not quote and not depth and ch == ",":
            out.append("".join(cur))
            cur = []
            continue
        cur.append(ch)
    out.append("".join(cur))
    return out


#: S3 batch 15: the toolbar's PNG of a by() graph holds every ink the page
#: shows.  BokehJS's export (``LayoutDOMView.export``, which the save
#: button, Save dashboard and the print layout reach through the grids
#: that hold a by() grid) draws each child's own export on a layer of the
#: parent's box, so it clipped by()'s cells twice where the page does not:
#: a cell reaching out of the grid's content box (the y title, a strip at
#: 8-10 o'clock) at the grid's padding edge, 35.6 px in at 1400 px under
#: s2color, where the page clips only at the graph region's outer border
#: (overflow hidden); and a cell whose canvas is taller than its box (the
#: x title and the note, pulled up by a negative margin) at its box, where
#: the page shows its whole canvas.  This document_ready script wraps that
#: one export method, once per page; for a by() grid named in *grids* (a
#: PNG: Save as SVG keeps Bokeh's), it draws the grid's fill, then each
#: layout under it -- its fill, clipped where its overflow clips -- and
#: each plot's own export at its canvas's size, where the page lays the
#: canvas out, in Bokeh's order; a box the page does not show is left out.
#: Otherwise, or on any error, Bokeh's own export runs.  It reads geometry
#: and computed styles only: the page's own drawing is untouched.
#: S3 batch 17: no export paints a CSS outline, so a graph region box named
#: in *boxes* (a lone graph's graphregion(lcolor()) line, which
#: :func:`_dash_graph_outline` draws as the box's outline) had none in its
#: PNG; after the box's export (Bokeh's, or the by() grid's above) the
#: outline is drawn on its layer where the page draws it -- the box's
#: computed outline width, offset, style and colour, at the layer's pixel
#: ratio -- so the save button's PNG, Save dashboard's and the print
#: layout's, which reach the box's export through the grids that hold it,
#: carry it.
_DASH_BY_PNG_JS = r"""
const G = (typeof Bokeh !== "undefined" && Bokeh.Models) ? Bokeh.Models.GridPlot : null;
const V = G != null && G.prototype ? G.prototype.default_view : null;
const own_of = (p) => {
  while (p != null && !Object.prototype.hasOwnProperty.call(p, "export")) {
    p = Object.getPrototypeOf(p);
  }
  return p;
};
const P = own_of(V != null ? V.prototype : null);
const B = P != null ? own_of(Object.getPrototypeOf(P)) : null;
if (P != null && B != null && typeof P.export === "function"
    && typeof B.export === "function" && P.dash_by_png_ids == null) {
  const own = P.export;
  const blank = B.export;
  const ids = new Set(), rings = new Set();
  const opaque = (c) => !!c && c !== "transparent" && !/^rgba\(.*,\s*0\)$/.test(c);
  const shown = (v) => {
    if (v == null || v.el == null || !v.el.isConnected) return null;
    const r = v.el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 ? r : null;
  };
  // A plot's export at its canvas's size: BokehJS sizes the layer from
  // the view's box, which a canvas taller or wider than the box overhangs.
  const whole = (v, type, hidpi) => {
    const b = v.bbox, cb = v.canvas_view != null ? v.canvas_view.bbox : null;
    if (b == null || cb == null || typeof cb.relative !== "function"
        || (cb.width <= b.width && cb.height <= b.height)) {
      return v.export(type, hidpi);
    }
    Object.defineProperty(v, "bbox", {configurable: true, value: cb});
    try {
      return v.export(type, hidpi);
    } finally {
      delete v.bbox;
    }
  };
  const flat = (root, type, hidpi) => {
    const o = root.el.getBoundingClientRect();
    const layer = blank.call(root, type, hidpi);
    const ctx = layer.ctx, pr = layer.pixel_ratio || 1;
    const at = (r) => [Math.round((r.left - o.left) * pr), Math.round((r.top - o.top) * pr),
                       Math.round(r.width * pr), Math.round(r.height * pr)];
    const fill = (el, r) => {
      const bg = getComputedStyle(el).backgroundColor;
      if (!opaque(bg)) return;
      const [x, y, w, h] = at(r);
      ctx.fillStyle = bg;
      ctx.fillRect(x, y, w, h);
    };
    const walk = (v) => {
      for (const c of v.child_views || []) {
        const r = shown(c);
        if (r == null) continue;
        if (c.export === P.export && c.child_views != null) {
          const cs = getComputedStyle(c.el);
          ctx.save();
          if (cs.overflowX !== "visible" || cs.overflowY !== "visible") {
            const [x, y, w, h] = at(r);
            ctx.beginPath();
            ctx.rect(x, y, w, h);
            ctx.clip();
          }
          fill(c.el, r);
          walk(c);
          ctx.restore();
        } else {
          const img = whole(c, type, hidpi);
          const cr = (c.canvas_view != null && c.canvas_view.el != null
                      ? c.canvas_view.el : c.el).getBoundingClientRect();
          if (img != null && img.canvas.width > 0 && img.canvas.height > 0) {
            ctx.drawImage(img.canvas, Math.round((cr.left - o.left) * pr),
                          Math.round((cr.top - o.top) * pr));
          }
        }
      }
    };
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    fill(root.el, o);
    walk(root);
    ctx.restore();
    return layer;
  };
  // The box's CSS outline on its own layer (the box's border box): the
  // band between the outline's outer and inner edges, each inset from the
  // layer's edge by its computed offset (and width), in whole layer px.
  const ring = (v, layer) => {
    const cs = getComputedStyle(v.el);
    const w = parseFloat(cs.outlineWidth) || 0, kind = cs.outlineStyle;
    if (!(w > 0) || kind === "none" || kind === "hidden"
        || !opaque(cs.outlineColor)) return;
    const ctx = layer.ctx, pr = layer.pixel_ratio || 1;
    const W = layer.canvas.width, H = layer.canvas.height;
    const off = parseFloat(cs.outlineOffset) || 0;
    const a = Math.round(-(off + w) * pr), b = Math.round(-off * pr);
    if (!(b > a)) return;
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = cs.outlineColor;
    ctx.beginPath();
    if (kind === "dashed" || kind === "dotted") {
      // Each side on its own, corner to corner, as Chrome strokes a
      // dashed or dotted border: dashes 2 (3 when thinner than 3 px)
      // widths long, gaps 1 (2) wide, dots one width round, the gap
      // fitted so that whole dashes end the side.
      const t = b - a, dot = kind === "dotted";
      const d = dot ? t : (t >= 3 ? 2 : 3) * t, g = dot ? t : (t >= 3 ? 1 : 2) * t;
      const seg = (L) => {
        if (!(L > d)) return [[0, Math.max(0, L)]];
        const n0 = Math.floor((L + g) / (d + g)), n1 = n0 + 1;
        const g0 = n0 > 1 ? (L - n0 * d) / (n0 - 1) : Infinity;
        const g1 = (L - n1 * d) / (n1 - 1);
        const [n, s] = (g1 <= 0 || Math.abs(g0 - g) < Math.abs(g1 - g))
          ? [n0, g0] : [n1, g1];
        const out = [];
        for (let i = 0; i < n; i++) out.push([i * (d + (isFinite(s) ? s : 0)), d]);
        return out;
      };
      const put = (x, y, w, h) => {
        if (dot && t >= 3) {
          ctx.moveTo(x + w / 2 + t / 2, y + h / 2);
          ctx.arc(x + w / 2, y + h / 2, t / 2, 0, 2 * Math.PI);
        } else {
          ctx.rect(x, y, w, h);
        }
      };
      for (const [s, l] of seg(W - 2 * a)) {
        put(a + s, a, l, t);
        put(a + s, H - b, l, t);
      }
      for (const [s, l] of seg(H - 2 * a)) {
        put(a, a + s, t, l);
        put(W - b, a + s, t, l);
      }
      ctx.fill();
    } else {
      ctx.rect(a, a, W - 2 * a, H - 2 * a);
      ctx.rect(b, b, W - 2 * b, H - 2 * b);
      ctx.fill("evenodd");
    }
    ctx.restore();
  };
  P.export = function (type = "auto", hidpi = true) {
    const png = (type === "auto" || type === "png") && this.model != null
        && shown(this) != null;
    let layer = null;
    if (png && ids.has(this.model.id)) {
      try {
        layer = flat(this, type, hidpi);
      } catch (e) {
        // Bokeh's own export below.
      }
    }
    if (layer == null) layer = own.call(this, type, hidpi);
    if (png && rings.has(this.model.id) && layer != null) {
      try {
        ring(this, layer);
      } catch (e) {
        // The layer as exported.
      }
    }
    return layer;
  };
  P.dash_by_png_ids = ids;
  P.dash_by_png_boxes = rings;
}
if (P != null && P.dash_by_png_ids != null) {
  for (const g of grids || []) {
    if (g != null) P.dash_by_png_ids.add(g.id);
  }
  for (const g of boxes || []) {
    if (g != null && P.dash_by_png_boxes != null) P.dash_by_png_boxes.add(g.id);
  }
}
"""


def _dash_by_png_hook(models):
    """The by() grid's PNG export (S3 batch 15) for the document's
    ``document_ready`` hooks: one ``CustomJS`` named ``dash_by_png``
    running the fixed ``_DASH_BY_PNG_JS`` over every by() grid under
    *models* (a ``GridPlot`` holding a panel that carries its side record,
    ``_dash_by_side``), its ``grids`` argument, and over every graph region
    box (tagged ``dash_graph_region``) whose CSS outline is drawn in a
    colour other than its fill, its ``boxes`` argument (S3 batch 17: a
    lone graph's graphregion(lcolor()) line, which the PNG left out); a
    box whose outline is its fill's colour draws nothing a PNG could miss.
    ``[]`` when there is neither, so a page without a by() graph or a
    seen outline is as before.  Every mode calls it on the finished
    layout."""
    from bokeh.models import CustomJS, GridPlot
    grids, seen, boxes, ringed = [], set(), [], set()
    for root in models or ():
        refs = root.references() if hasattr(root, "references") else ()
        for m in refs:
            if isinstance(m, GridPlot) and m.id not in seen and any(
                    c and getattr(c[0], "_dash_by_side", None) is not None
                    for c in (m.children or ())):
                seen.add(m.id)
                grids.append(m)
            st = getattr(m, "styles", None)
            if m.id in ringed or not isinstance(st, dict) \
                    or "dash_graph_region" not in (getattr(m, "tags", None)
                                                   or []):
                continue
            ring = str(st.get("outline") or "").split()
            if ring and ring[-1].lower() != str(
                    st.get("background-color") or "").strip().lower():
                ringed.add(m.id)
                boxes.append(m)
    if not grids and not boxes:
        return []
    return [CustomJS(name="dash_by_png",
                     args={"grids": grids, "boxes": boxes},
                     code=_DASH_BY_PNG_JS)]


def _dash_by_key_of(df, by_raw, code_prefix=None):
    """The by() values of panel frame *df* as a list, in by() order (WP-37
    stat:PT-12), for :func:`_dash_fit_panel_spec`: a string as text, a
    number as a float, a missing number as its code text -- ``"." +`` the
    letter in the code column ``<code_prefix><name>`` when it holds one,
    else ``"."`` -- or None when *df* has no row or lacks a by() variable.
    Both render modes call it; the served app copies it by source.
    """
    if code_prefix is None:
        code_prefix = _DASH_CODE_PREFIX
    names = str(_dash_parse_by(str(by_raw or ""), warn=False)[0]).split()
    if df is None or not names or len(df) == 0:
        return None
    out = []
    for nm in names:
        if nm not in df.columns:
            return None
        v = df[nm].iloc[0]
        if isinstance(v, str):
            out.append(v)
            continue
        try:
            f = float(v)
        except (TypeError, ValueError):
            out.append(str(v))
            continue
        if f != f:
            code = ""
            cc = str(code_prefix) + str(nm)
            if cc in df.columns:
                c = df[cc].iloc[0]
                code = c if isinstance(c, str) else ""
            out.append("." + code)
        else:
            out.append(f)
    return out


# ---- A panel grid with shared outer titles (WP-54 TR-54.9a) ----
#: The by() variable word of a routed panel grid (never a variable: built
#: on the reserved prefix, so no column carries it).
_DASH_PANEL_VAR = _DASH_RP + "_panel"

#: graph combine's size curve (cmd_layout_truth.json gl_plain, gl_zneg,
#: stcolor 5400 x 3240): a panel's text is 1 - (k - 1) / k * b of a single
#: graph's, k = ceil(sqrt(panels)); b measured at k = 2 (84.38 of 112.56)
#: and k = 3 (74.93 of 112.56).
_DASH_PANEL_GRID_B = 0.5


def _dash_panel_flag(v):
    """A spec flag as a bool: True, 1, "1", "on", "yes", "true"."""
    if isinstance(v, str):
        return v.strip().lower() in ("1", "on", "yes", "true")
    return bool(v)


def _dash_panel_grid(graph_opts):
    """The panel specs of a panel grid's graph options
    (``graph_options["panels"]``: a non-empty list, its dict members), or
    None for any other graph."""
    pans = graph_opts.get("panels") if isinstance(graph_opts, dict) else None
    if not isinstance(pans, list):
        return None
    pans = [p for p in pans if isinstance(p, dict)]
    return pans or None


def _dash_panel_grid_mult(n_panels):
    """The multiplier graph combine draws each of *n_panels* graphs' text,
    markers and lines at (``_DASH_PANEL_GRID_B``): 1 for one graph, 0.75
    for two to four, 2/3 for five to nine."""
    try:
        k = max(1, math.ceil(math.sqrt(max(1, int(n_panels)))))
    except (TypeError, ValueError, OverflowError):
        k = 1
    return 1.0 - (k - 1.0) / k * _DASH_PANEL_GRID_B


#: What graph combine's outer texts and margin take of the graph, in
#: units (1% of the smaller side; gladder at 5400 x 3240, 10dec2026): the
#: region's margin a side, a side title, a note or caption line, the
#: title, the subtitle.
_DASH_PANEL_GRID_ROOM = {"margin": 2.2, "side": 5.02, "note": 3.98,
                         "title": 6.06, "subtitle": 5.02}


def _dash_panel_grid_altshrink(n_panels, words, grid, share):
    """graph combine's ``altshrink`` multiplier for a grid of *n_panels*
    under by() *words* (rows(), cols(), holes()) with the outer texts of
    *grid* (a ``panel_grid``), on a graph whose smaller side is *share*
    of its width: the smaller side of a panel's cell over the graph's
    smaller side, the cells sharing what the margins and outer texts
    leave (``_DASH_PANEL_GRID_ROOM``).  Measured on ten shapes of
    gladder: nine panels 0.289 in three rows, 0.097 in nine, 0.315 in
    two."""
    room = _DASH_PANEL_GRID_ROOM
    try:
        share = float(share)
    except (TypeError, ValueError):
        share = 1.0
    share = share if math.isfinite(share) and 0 < share <= 1 else 1.0
    try:
        _c, rows, cols, _x = _dash_by_positions(
            max(1, int(n_panels)), _dash_by_grid_options(
                _DASH_RP + "_panel, " + str(words or "")))
    except Exception:   # noqa: BLE001 -- unreadable words: a square grid
        cols = max(1, math.ceil(math.sqrt(max(1, int(n_panels)))))
        rows = max(1, math.ceil(max(1, int(n_panels)) / cols))
    grid = grid if isinstance(grid, dict) else {}
    raw = grid.get("raw") if isinstance(grid.get("raw"), dict) else {}

    def has(key):
        return grid.get(key) not in (None, "", [], ()) \
            or bool(str(raw.get(key, "") or "").strip())
    note = grid.get("note")
    lines = len(note) if isinstance(note, (list, tuple)) else int(has("note"))
    w = 100.0 / share - 2 * room["margin"] - room["side"] * sum(
        has(k) for k in ("l1title", "l2title", "r1title", "r2title"))
    h = 100.0 - 2 * room["margin"] - room["side"] * sum(
        has(k) for k in ("b1title", "b2title", "t1title", "t2title")) \
        - room["note"] * (max(lines, int(has("note"))) + int(has("caption"))) \
        - room["title"] * int(has("title")) \
        - room["subtitle"] * int(has("subtitle"))
    return max(0.01, min(w / max(1, cols), h / max(1, rows)) / 100.0)


def _dash_panel_text(text):
    """A panel grid's text as a by() text argument: each line (a list's
    members, or one string) in compound quotes."""
    lines = text if isinstance(text, (list, tuple)) else [text]
    return " ".join('`"%s"\'' % str(t).replace('`"', '"').replace('"\'', '"')
                    for t in lines if t is not None)


#: The ladder of powers (Stata's gladder and qladder): each
#: transformation by its code, as the commands write it.
_DASH_LADDER = {
    "cubic": lambda v: v ** 3,
    "square": lambda v: v ** 2,
    "identity": lambda v: v,
    "sqrt": lambda v: np.sqrt(v),
    "log": lambda v: np.log(v),
    "isqrt": lambda v: -1 / np.sqrt(v),
    "inverse": lambda v: -1 / v,
    "isquare": lambda v: -1 / (v ** 2),
    "icubic": lambda v: -1 / (v ** 3),
}

#: The titles of graph combine a ladder passes on to the grid as typed.
_DASH_PANEL_RAW = ("title", "subtitle", "caption", "note", "l1title",
                   "l2title", "b1title", "b2title", "t1title", "t2title",
                   "r1title", "r2title")


def _dash_ladder_name(var, code):
    """The page column of *var* under the ladder's transformation
    *code*: on the reserved prefix, so no variable carries it."""
    return "%s_lad_%s_%s" % (_DASH_RP, code, var)


def _dash_ladder_values(values, code):
    """*values* under the ladder's transformation *code*, each as the
    float Stata's command stores it (generate's default type); missing
    where the transformation has no value.  None for an unknown code."""
    fn = _DASH_LADDER.get(str(code))
    if fn is None:
        return None
    v = pd.to_numeric(pd.Series(values), errors="coerce").to_numpy(
        dtype="float64")
    with np.errstate(all="ignore"):
        out = np.asarray(fn(v), dtype="float64")
        out = out.astype("float32").astype("float64")
    out[~np.isfinite(out)] = np.nan
    return out


def _dash_ladder_panels(spec):
    """The spec with each ladder (dash gladder, dash qladder: plots whose
    command member names a panel, ``cm.panel``) written as the panel grid
    it is (WP-54 54-11): ``graph_options["panels"]`` holds each
    transformation's plots, read on that transformation's page column
    (:func:`_dash_ladder_name`, listed under ``panel_grid["derive"]`` for
    :func:`_dash_ladder_columns`), its subtitle and the graph options its
    first layer names (``g_<key>``); the options typed for the first
    panel's layers stand on every panel's, but a panel's whose plots
    hold their own (``cm.popts``).  ``panel_grid`` is read from
    the first layer's ``pg_<key>`` members: the left and bottom titles,
    the note's lines, graph combine's titles as typed (``raw``) and
    by()'s own words (``words``).  Any other graph, and a spec that is
    not one, unchanged; never raises."""
    import copy
    try:
        graphs = spec.get("graphs") if isinstance(spec, dict) else None
        if not isinstance(graphs, list):
            return spec
        for g in graphs:
            go = g.get("graph_options") if isinstance(g, dict) else None
            plots = g.get("plots") if isinstance(g, dict) else None
            if not isinstance(go, dict) or not isinstance(plots, list):
                continue
            if _dash_panel_grid(go) is not None:
                continue
            cms = [((p.get("options") or {}).get("cm") or {})
                   if isinstance(p, dict) else {} for p in plots]
            if not plots or not all(isinstance(c, dict) and c.get("panel")
                                    for c in cms):
                continue
            pans, order, derive = {}, [], []
            for p, cm in zip(plots, cms):
                k = str(cm["panel"])
                if k not in pans:
                    pans[k] = {"plots": [], "graph_options": {},
                               "subtitle": str(cm.get("sub", "") or "")}
                    order.append(k)
                q = copy.deepcopy(p)
                qo = q["options"]
                var, code = str(cm.get("ladvar", "")), str(cm.get("lad", ""))
                if var and code in _DASH_LADDER:
                    name = _dash_ladder_name(var, code)
                    if [name, var, code, pans[k]["subtitle"]] not in derive:
                        derive.append([name, var, code, pans[k]["subtitle"]])
                    for key in ("var", "yvar", "xvar"):
                        if q.get(key) == var:
                            q[key] = name
                    if qo["cm"].get("var") == var:
                        qo["cm"]["var"] = name
                if cm.get("key") and not cm.get("own"):
                    # Drawn by the panel's own command's page function.
                    q["type"] = str(cm["key"])
                if cm.get("hstart") not in (None, ""):
                    qo["start"] = str(cm["hstart"])
                for key, val in cm.items():
                    if str(key).startswith("g_"):
                        pans[k]["graph_options"][str(key)[2:]] = val
                pans[k]["plots"].append(q)
            head = pans[order[0]]["plots"]
            for k in order[1:]:
                for mine, first in zip(pans[k]["plots"], head):
                    # A panel that is a graph of its own (graph combine,
                    # ``cm.popts``) holds its own options.
                    if (mine["options"].get("cm") or {}).get("popts"):
                        continue
                    for key, val in first["options"].items():
                        if key != "cm" and key not in mine["options"]:
                            mine["options"][key] = copy.deepcopy(val)
            c0 = cms[0]
            pg = {"derive": derive, "raw": {}}
            for key in ("l1title", "b1title"):
                if c0.get("pg_" + key) not in (None, ""):
                    pg[key] = c0["pg_" + key]
            pg["note"] = [c0[key] for key in ("pg_note", "pg_note2")
                          if c0.get(key) not in (None, "")]
            for key in _DASH_PANEL_RAW:
                if c0.get("pg_raw_" + key) not in (None, ""):
                    pg["raw"][key] = str(c0["pg_raw_" + key])
            # ``by``: the panels of a by() graph Stata drew (marginsplot,
            # WP-55 55-08), drawn as by() draws them.
            for key in ("ycommon", "xcommon", "altshrink", "by"):
                pg[key] = _dash_panel_flag(c0.get("pg_" + key))
            pg["words"] = str(c0.get("pg_words", "") or "")
            # One legend for the whole combined graph, right of the
            # panels (estat trendplots): its legend() options.
            pg["legend"] = str(c0.get("pg_legend", "") or "")
            go["panels"] = [pans[k] for k in order]
            go["panel_grid"] = pg
        return spec
    except Exception:   # noqa: BLE001 -- the spec is drawn either way
        return spec


def _dash_ladder_columns(df, spec):
    """``{column: (variable, subtitle)}`` after writing into *df* each
    ladder column the spec's panel grids list
    (``panel_grid["derive"]``, :func:`_dash_ladder_panels`): the
    variable's values under the transformation, as Stata's command
    generates them.  A column whose variable is not in *df* is left
    out; never raises."""
    made = {}
    try:
        for g in (spec.get("graphs") or []):
            go = g.get("graph_options") if isinstance(g, dict) else None
            pg = go.get("panel_grid") if isinstance(go, dict) else None
            for row in (pg.get("derive") or []) if isinstance(pg, dict) \
                    else []:
                name, var, code, sub = (list(row) + ["", "", "", ""])[:4]
                if name in made or var not in df.columns:
                    continue
                vals = _dash_ladder_values(df[var], code)
                if vals is None:
                    continue
                df[name] = vals
                made[name] = (var, sub)
    except Exception:   # noqa: BLE001 -- the graph says what it lacks
        pass
    return made


def _dash_panel_grid_route(spec):
    """The spec with each panel grid (``graph_options["panels"]``, WP-54
    TR-54.9a) written as the by() graph it is drawn as: Stata's graph
    combine of the panels with one left title, one bottom title and a
    note.

    ``graph_options["by"]`` becomes the internal variable word
    ``_DASH_PANEL_VAR`` with by()'s own words: graph combine's regions
    (``_DASH_BY_COMBINE_WORD``), each panel's own axes (``individual
    ixtitle iytitle``), its own ranges unless ``panel_grid`` says
    ``ycommon``/``xcommon``, ``cols()``, ``imargin()``, graph combine's
    size (``iscale()``, :func:`_dash_panel_grid_mult`) and the grid's
    ``title``, ``l1title``, ``b1title`` and ``note`` (a string or a list
    of lines; by()'s default note is never drawn).  The graph's plots
    become every panel's plots in panel order, so the page holds each
    panel's variables, and its legend is off unless the graph or a panel
    gives legend(), which each panel then draws for itself (by()'s one
    shared legend is never drawn).  The panels themselves are read where by()'s are
    made (``DashRenderer._expand_by_groups``, :func:`_dash_panel_spec`).
    Any other graph, and a spec that is not one, unchanged; never
    raises."""
    try:
        graphs = spec.get("graphs") if isinstance(spec, dict) else None
        if not isinstance(graphs, list):
            return spec
        for g in graphs:
            go = g.get("graph_options") if isinstance(g, dict) else None
            pans = _dash_panel_grid(go)
            if pans is None:
                continue
            pg = go.get("panel_grid")
            pg = pg if isinstance(pg, dict) else {}
            yc = _dash_panel_flag(pg.get("ycommon"))
            xc = _dash_panel_flag(pg.get("xcommon"))
            isby = _dash_panel_flag(pg.get("by"))
            words = [] if isby else ["individual", "ixtitle", "iytitle"]
            words += [w for w, common in (("xrescale", xc), ("yrescale", yc))
                      if not common]
            if not isby:
                # graph combine's xcommon/ycommon give the graphs one
                # scale; each graph keeps its own axis (caprojection,
                # mcaplot: every panel's ticks and labels are drawn).
                words += [w for w, common in (("ixaxes", xc), ("iyaxes", yc))
                          if common]
            try:
                cols = int(pg.get("cols") or 0)
            except (TypeError, ValueError):
                cols = 0
            if cols > 0:
                words.append("cols(%d)" % cols)
            im = str(pg.get("imargin") or "").strip()
            if im and not re.search(r"[()\"`']", im):
                words.append("imargin(%s)" % im)
            # A ladder's own by() words (rows(), holes(), colfirst,
            # iscale(), ...) and graph combine's titles as typed.
            own = str(pg.get("words", "") or "").strip()
            raw = pg.get("raw") if isinstance(pg.get("raw"), dict) else {}
            if _dash_panel_flag(pg.get("altshrink")):
                # graph combine's altshrink: by the panel's room,
                # whatever iscale() says.
                own = re.sub(r"\bisc\w*\([^()]*\)", " ", own).strip()
                words.append("iscale(%.6g)" % _dash_panel_grid_altshrink(
                    len(pans), own, pg, _dash_short_side_share(
                        go, SchemeParser.fallback())))
            elif "iscale(" not in own and not isby:
                words.append("iscale(%.6g)"
                             % _dash_panel_grid_mult(len(pans)))
            elif not isby:
                # iscale(*#) multiplies graph combine's own size, not
                # by()'s (irf cgraph draws at iscale(*.75): three graphs
                # at 0.5625, where by()'s curve gave 0.6375).
                _star = re.search(
                    r"\bisc\w*\(\s*\*\s*([0-9]*\.?[0-9]+)\s*\)", own)
                if _star:
                    own = (own[:_star.start()] + " "
                           + own[_star.end():]).strip()
                    words.append("iscale(%.6g)" % (
                        _dash_panel_grid_mult(len(pans))
                        * float(_star.group(1))))
            if own:
                words.append(own)
            for key in _DASH_PANEL_RAW:
                if key == "note":
                    continue
                if str(raw.get(key, "") or "").strip():
                    words.append("%s(%s)" % (key, raw[key]))
                elif key in ("title", "l1title", "b1title") \
                        and pg.get(key) not in (None, "", [], ()):
                    words.append("%s(%s)" % (key, _dash_panel_text(pg[key])))
            note = pg.get("note")
            if str(raw.get("note", "") or "").strip():
                words.append("note(%s)" % raw["note"])
            else:
                words.append("note(%s)" % (
                    _dash_panel_text(note)
                    if note not in (None, "", [], ()) else '""'))
            asked = any(str((t or {}).get("legend", "") or "").strip()
                        for t in [go] + [p.get("graph_options")
                                         for p in pans]
                        if isinstance(t, dict))
            shared = str(pg.get("legend", "") or "").strip()
            if isby:
                # A by() graph: its legend, its subtitles and its regions
                # are by()'s own, as its words say.
                pass
            else:
                if shared:
                    # Stata drew the first panel's legend once, right of
                    # the panels (estat trendplots): by()'s one legend,
                    # at 3 o'clock.
                    go["legend"] = "" if shared == "on" else shared
                    words.append("legend(position(3))")
                    # (The legend's entries are read from the panels'
                    # own: each holds its text, and by() draws one.)
                    for p in pans:
                        if isinstance(p, dict) and isinstance(
                                p.get("graph_options"), dict):
                            p["graph_options"]["legend"] = go["legend"]
                else:
                    if not asked:
                        go["legend"] = "off"
                    # graph combine draws no key of its own: a panel
                    # asked for one draws its own.
                    words.append("legend(off)")
                # A panel that is a graph of its own and holds a legend
                # (irf cgraph) draws it under itself, as by(, ilegends).
                if not shared and any(
                        str((p.get("graph_options") or {}).get("legend", "")
                            or "").strip() not in ("", "off")
                        for p in pans if isinstance(p, dict)):
                    words.append("ilegends")
                if not str(go.get("subtitle", "") or "").strip():
                    # graph combine's graphs: no box behind a subtitle.
                    go["subtitle"] = ", nobox"
                words.append(_DASH_BY_COMBINE_WORD)
            if not isby and pans and all(
                    str((p.get("graph_options") or {}).get(
                        "aspectratio", "") or "").strip()
                    for p in pans if isinstance(p, dict)):
                # Each panel is a graph with its own aspectratio()
                # (biplot, separate): the grid has none of its own, or
                # every panel's frame is shaped twice, in the whole
                # graph's box and in its cell (BUGS.md, 12dec2026).
                go.pop("aspectratio", None)
            go["by"] = _DASH_PANEL_VAR + ", " + " ".join(words)
            if isinstance(g.get("options"), dict):
                g["options"]["by"] = go["by"]
            g["plots"] = [p for pan in pans
                          for p in (pan.get("plots") or [])
                          if isinstance(p, dict)]
        return spec
    except Exception:   # noqa: BLE001 -- the spec is drawn either way
        return spec


def _dash_panel_groups(df, panels, limit=None):
    """``[(subtitle, frame)]``: a panel grid's panels as by() groups, each
    on the whole frame *df* (a copy marked as a real group), at most
    *limit* (the by_groups ceiling)."""
    out = []
    for pan in panels[:int(limit)] if limit else panels:
        frame = df.copy()
        frame.attrs["_dash_by_group"] = True
        out.append((str(pan.get("subtitle", "") or ""), frame))
    return out


def _dash_panel_by_shaped(graph_opts):
    """Whether *graph_opts* is a panel of a by() graph Stata drew, read
    onto the panel grid (``panel_grid["by"]``, not graph combine's): its
    plot region is shaped by the array's fit (:data:`_DASH_BY_FIT_JS`),
    as a by() panel's is, so it takes no shaping of its own (mdsshepard,
    separate: both at once never settled; BUGS.md 12dec2026)."""
    by = str((graph_opts or {}).get("by", "") or "")
    return by.lstrip().startswith(_DASH_PANEL_VAR) \
        and not _dash_by_is_combine(by)


def _dash_panel_own_range(graph_opts):
    """Whether *graph_opts* is a panel of a grid of graphs (Stata's graph
    combine, routed by :func:`_dash_panel_grid_route`), whose
    xscale(range())/yscale(range()) is its own and is drawn (caprojection:
    range(.5 2.5) round the two dimensions); a by() panel on its own
    scale drops it, as twoway does."""
    by = str((graph_opts or {}).get("by", "") or "")
    return by.lstrip().startswith(_DASH_PANEL_VAR) \
        and _dash_by_is_combine(by)


def _dash_panel_spec(g, idx):
    """The graph *g* as panel *idx* (from 0) of its panel grid draws it:
    a copy whose plots are the panel's own and whose graph options are the
    grid's with the panel's ``graph_options`` over them (never the name,
    by() or the grid's own keys).  *g* itself when it holds no panel grid
    or no such panel."""
    go = g.get("graph_options") if isinstance(g, dict) else None
    pans = _dash_panel_grid(go)
    if pans is None or not 0 <= int(idx) < len(pans):
        return g
    pan = pans[int(idx)]
    own = pan.get("graph_options")
    ngo = {k: v for k, v in go.items() if k not in ("panels", "panel_grid")}
    ngo.update({k: v for k, v in (own if isinstance(own, dict) else {}).items()
                if k not in ("name", "by", "panels", "panel_grid",
                             "subtitle")})
    return dict(g, graph_options=ngo,
                plots=[p for p in (pan.get("plots") or [])
                       if isinstance(p, dict)])


def _dash_panel_columns(g, idx, columns, df, keep=()):
    """*columns* (a panel grid's page columns) without the variables only
    its other panels read: panel *idx*'s own source holds its own plots'
    variables, the names in *keep* (the filters' and the brush cards')
    and every column that is no plotted variable.  *columns* itself for
    any other graph."""
    if _dash_panel_grid((g or {}).get("graph_options")) is None:
        return columns
    every = set(DashRenderer._collect_graph_vars(df, g))
    own = set(DashRenderer._collect_graph_vars(df, _dash_panel_spec(g, idx)))
    drop = every - own - set(keep)
    return [c for c in columns if c not in drop]
