"""dash_render_key.py -- a part of dash's renderer: the colour key: colorvar, contour levels and the key's cells.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations


class DashJsError(ValueError):
    """An exception the page's library raised in the engine, raised in
    Python naming the function (ARCH-4, option B)."""
#: WP-31 K6 (D-54e): the tab strips' keyboard script, a document_ready
#: CustomJS (``_dash_tabs_keys_hook``) with ``tabs``, the page's Tabs
#: models.  Bokeh draws each header as a ``div.bk-tab`` in the Tabs view's
#: shadow root (on ``_DASH_BOKEH_INTERNALS``) with a click handler only;
#: this names the headers' parent (the header row) a tablist, each header a tab with
#: aria-selected and a roving tabindex, and moves the active tab and the
#: focus together on Enter, Space, ArrowLeft/ArrowRight (wrapping), Home
#: and End.  Fixed text: nothing of the user's is spliced in.
_DASH_TABS_KEYS_JS = (
    "for (const t of tabs) {\n"
    "  let v = null;\n"
    "  try { v = Bokeh.index.find_one(t); } catch (e) { v = null; }\n"
    "  if (!v || !v.shadow_el) continue;\n"
    "  const root = v.shadow_el;\n"
    "  const heads = () => Array.from(root.querySelectorAll('.bk-tab'));\n"
    "  const first = heads()[0];\n"
    "  const strip = first ? first.parentElement : null;\n"
    "  if (strip) {\n"
    "    strip.setAttribute('role', 'tablist');\n"
    "    strip.setAttribute('aria-label', 'Dashboard tabs');\n"
    "  }\n"
    "  const mark = () => {\n"
    "    heads().forEach((h, i) => {\n"
    "      const on = i === t.active;\n"
    "      h.setAttribute('role', 'tab');\n"
    "      h.setAttribute('aria-selected', on ? 'true' : 'false');\n"
    "      h.tabIndex = on ? 0 : -1;\n"
    "    });\n"
    "  };\n"
    "  mark();\n"
    "  root.addEventListener('keydown', (ev) => {\n"
    "    const hs = heads();\n"
    "    const i = hs.indexOf(ev.target);\n"
    "    if (i < 0 || !hs.length) return;\n"
    "    let j = null;\n"
    "    if (ev.key === 'Enter' || ev.key === ' ' || ev.key === 'Spacebar') j = i;\n"
    "    else if (ev.key === 'ArrowRight') j = (i + 1) % hs.length;\n"
    "    else if (ev.key === 'ArrowLeft') j = (i - 1 + hs.length) % hs.length;\n"
    "    else if (ev.key === 'Home') j = 0;\n"
    "    else if (ev.key === 'End') j = hs.length - 1;\n"
    "    if (j === null) return;\n"
    "    ev.preventDefault();\n"
    "    if (t.active !== j) t.active = j;\n"
    "    mark();\n"
    "    const h = heads()[j];\n"
    "    if (h) h.focus();\n"
    "  });\n"
    "  t.connect(t.properties.active.change, mark);\n"
    "}\n")


#: The key jsonio gave the value label of a missing value: ``.`` is
#: 2147483621 and ``.a`` .. ``.z`` the 26 after it.  The writer keeps it, so
#: a data file reads as it always has.
_DASH_MISSING_LABEL_KEY = 2147483621


def _dash_label_key(value):
    """The key a value label is written under: the integer as text, and an
    extended missing value (``".a"``, as sfi names it) as jsonio's code."""
    if isinstance(value, str):
        if not value.startswith("."):
            return None
        tail = value[1:]
        if tail == "":
            return str(_DASH_MISSING_LABEL_KEY)
        if len(tail) == 1 and "a" <= tail <= "z":
            return str(_DASH_MISSING_LABEL_KEY + ord(tail) - ord("a") + 1)
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(f) or f != int(f):
        return None
    return str(int(f))


def _dash_contour_zrange_of(rows, plot, date_vars=None):
    """``[lo, hi]``, the z range a contour layer cuts over on *rows* (WP-41
    BY-28): z over the rows whose x, y and z are all non-missing, each
    date read in its Stata units (*date_vars*: ``{name: kind}``), as
    ``GlyphMapper.map_contour`` reads them; None when no row has all
    three, a column is missing or *plot* is not a dict.  *rows* is a
    frame already restricted to the layer's rows.  Never raises.  Both
    render modes call it; the served app copies it by source.  The rule
    is the page's ``dash_contour_zrange`` (the one a filter move cuts by),
    the three columns in one call, each already in the units the surface
    reads (``_dash_date_units``).
    """
    try:
        if not isinstance(plot, dict):
            return None
        names = [str(plot.get(k) or "") for k in ("xvar", "yvar", "zvar")]
        if not all(n and n in rows.columns for n in names):
            return None
        cols = []
        for n in names:
            c = _dash_float_values(rows[n], coerce=True)
            k = (date_vars or {}).get(n)
            if k in _STATA_DATE_KINDS:
                c = _dash_date_units(c, k)
            cols.append(np.asarray(c, dtype=float))
        return _dash_js("dash_contour_zrange", *cols, None, None, None)
    except Exception:
        return None
# The colour bins of colorvar(), one column per layer: __dash_cvar<k>_<var>
# (_dash_colorvar_field; WP-29 P0.16).
_DASH_CVAR_PREFIX = _DASH_RP + "_cvar"
#: P0.12a (ratified 01oct2026, K-4): the sys.modules name of the bokeh serve
#: process's own key, which every session's fresh module reads.
_DASH_KEY_HOLDER = "_dash_serve_key"


def _dash_announce_key(url, out=None, hint=None):
    """Write the link *url* to a private link.html and print that file's
    path, never the key; return the folder (WP-29 P0.12a, ratified
    01oct2026, K-3).  When no file can be written (round 2, K-9), print
    ``_DASH_LINK_UNWRITTEN`` and then the link itself, once, and return
    None: the caller serves on.  *hint* follows either.  Threat: a
    self-made key nobody can use, or one printed into a log."""
    import sys
    if out is None:
        out = sys.stdout
    try:
        d, p = _dash_private_page(_dash_redirect_page(url), "dash-link-",
                                  "link.html", out=out)
    except OSError as e:
        print(_DASH_LINK_UNWRITTEN % type(e).__name__, file=out, flush=True)
        print(url, file=out, flush=True)
        if hint:
            print(hint, file=out, flush=True)
        return None
    print(_DASH_LINK_SAID, file=out, flush=True)
    print(p, file=out, flush=True)
    if hint:
        print(hint, file=out, flush=True)
    return d


def _dash_process_key():
    """The bokeh serve process's own key holder (WP-29 P0.12a, ratified
    01oct2026, K-4): a module at ``sys.modules[_DASH_KEY_HOLDER]`` with
    ``key``, ``linked`` (app paths announced) and ``warned``.  bokeh serve
    runs the app in a fresh module per session; ``sys.modules`` persists,
    so every session reads one key.  A malformed holder is replaced.
    Threat: a key per session (unusable) or none (open)."""
    import sys
    import types
    h = sys.modules.get(_DASH_KEY_HOLDER)
    if isinstance(h, types.ModuleType) and \
            _dash_token_valid(getattr(h, "key", None)) and \
            isinstance(getattr(h, "linked", None), set):
        return h
    h = types.ModuleType(_DASH_KEY_HOLDER)
    h.key = _dash_new_token()
    h.linked = set()
    h.warned = False
    sys.modules[_DASH_KEY_HOLDER] = h
    return h

# The largest number of distinct (x, y) points a contour surface is fitted
# to exactly on twoway's own grid (unique(x) x unique(y)); above it the
# surface is fitted to a fixed subsample and evaluated on a 100x100 grid,
# and the layer is flagged (WP-31 B4a, decision D4).
_DASH_CONTOUR_EXACT_MAX = 1000
_DASH_CONTOUR_FALLBACK_N = 100
_DASH_CONTOUR_INTERPS = ("thinplatespline", "shepard", "none")
#: WP-31 B4b (decision D4): the note a contour above the cap prints, once
#: a layer, in both modes; filled with the distinct points, the cap (twice)
#: and the fallback grid's side.
_DASH_CONTOUR_CAP_NOTE = (
    "dash: contour draws an approximate surface: {n} distinct points "
    "exceed the {cap} twoway's grid is reproduced for, so a seeded "
    "subsample of {cap} of them is fitted and drawn on a {g} x {g} grid "
    "over the data's range; the saved page does not recompute it.")


def _dash_colorvar_step_index(cuts, values):
    """Each value's level among twoway's intervals (-inf, c0], (c0, c1],
    ..., (ck, +inf) over the sorted *cuts* (WP-32, a continuous colorvar()
    on a line): an int array, -1 for a value that is missing or not a
    number."""
    try:
        v = np.asarray(_dash_float_values(list(values)), dtype=float)
    except (TypeError, ValueError):
        return np.full(len(list(values)), -1, dtype=np.int64)
    out = np.full(v.shape[0], -1, dtype=np.int64)
    fin = np.isfinite(v)
    out[fin] = np.searchsorted(np.asarray(cuts, dtype=float), v[fin],
                               side="left")
    return out


def _dash_colorvar_cuts(col_vals, cuts, levels, minmax, discrete=False):
    """The effective, sorted, de-duplicated colorvar cut list (GAPS2 X2).

    Implements Stata 18's colorvar_options.sthlp rules for how cuts are
    derived:

    ``colorlevels(#)`` (*levels*, :124-128) "creates # - 1 equally spaced
    cuts between the minimum and maximum of colorvar":
    ``np.linspace(lo, hi, levels + 1)[1:-1]``.  Under colordiscrete
    (*discrete*) twoway's ``set_colorcuts_from_levels``
    (yxview.class:2406-2427) adds one to the count, so # levels make #
    cuts at the range over # + 1, each cut a level (WP-42 CV-2; measured,
    test/fixtures/colorvar_refusal_truth.json L1-L5: z 0..100 in steps of
    10 with colorlevels(4) cuts at 20 40 60 80).

    ``colorcuts(numlist)`` (*cuts*, :111-116): "Any values below the
    minimum for colorvar are ignored; if all values are below the
    minimum, the minimum value will be used as the cut."

    ``colorvarminmax`` (*minmax*, :137-140) "specifies that the minimum
    and maximum of colorvar be included in the list of cuts."

    Over one value, colorlevels() cuts at that value with its repeats
    (WP-42 CV-12), the only list here that is not de-duplicated.

    Returns ``[]`` when *col_vals* has no finite values.
    """
    vals = col_vals if isinstance(col_vals, np.ndarray) \
        else np.asarray(list(col_vals), dtype=float)
    finite = vals[~np.isnan(vals)]
    if len(finite) == 0:
        return []
    lo_v = float(np.min(finite))
    hi_v = float(np.max(finite))

    # The rule itself is the page's dash_r_cvar_cuts (ARCH-4 option B).
    return _dash_js(
        "dash_r_cvar_cuts", lo_v, hi_v,
        None if cuts is None else [float(c) for c in cuts],
        None if levels is None else float(int(levels)), bool(minmax),
        bool(discrete))


def _dash_colorvar_bins(col_vals, cuts, discrete, fmt="%8.0gc",
                        closed_ends=False, dp="period", vlabels=None,
                        bin_values=None):
    """Bin colorvar values into label groups (GAPS2 X2; WP-29 P0.16).

    *col_vals* is the DOMAIN: the layer's colour rows, the observations
    twoway draws the key from (``_dash_colorvar_domain``).  The labels,
    the closed-end bounds and *has_missing* come from the domain only.
    *bin_values* are the rows to bin -- the source's whole column, which
    may hold rows outside the domain (another panel's, another layer's);
    None bins the domain itself.

    Interval mode (*discrete* False -- colorcuts()/colorlevels() without
    colordiscrete, colorvar_options.sthlp:111-116): bins are
    ``(-inf, c0], (c0, c1], ..., (ck, +inf)``, ``searchsorted(side="left")``
    so a value on a cut boundary is in the bin below.  This is
    colorcuts()'s own labelling, open at both ends, unaffected by
    *closed_ends* whenever the caller passed explicit cuts (BR-16.1,
    BR-16.2); *closed_ends* (True only for colorlevels()/colornlevels()
    with no explicit colorcuts() and no colorvarminmax) labels the two
    outer bins with the domain's own minimum and maximum instead of
    ``≤``/``>``, since colorlevels() divides the whole data range and
    never leaves an open tail the way an arbitrary colorcuts() numlist can.

    Discrete mode (*discrete* True -- colordiscrete with colorcuts()/
    colorlevels(), :119-121, :131-134): "the values in numlist will be the
    levels. Any values that are not included in these levels will be
    grouped with missing values and displayed in gray" -- each value is
    its own label when it equals a cut exactly, else None; a level's label
    is its value label in *vlabels* (``{code: text}``), else its number.

    A binned entry is None -- drawn in the mapper's ``nan_color``, never
    a factor -- for a missing value, for a value below the domain's finite
    minimum or above its maximum (never clamped into an end bin), and in
    discrete mode for a value equal to no cut.  *has_missing* is: in
    interval mode, any domain NaN; in discrete mode, any domain value NaN
    or equal to no cut; with empty *cuts*, True when the domain has a row.
    Returns ``(labels, binned, has_missing)``; ``labels`` is ``[]`` when
    *cuts* is empty, and then every row bins to None.

    An interval boundary is written in *fmt* (twoway's %8.0gc or
    zlabel()'s format(), *dp* the decimal mark) of a value in the
    variable's Stata units (WP-30 P1.23b), and in Python's ``%g``
    whenever the format would give two boundaries one text -- a label is
    a bin's identity, so two bins never share one.

    The labels and *has_missing* are the page's ``dash_cvar_bin_key``, the
    rule a filter move levels the key again by (``dash_cvar_relevel_bins``),
    in one call; each row's bin the page's ``dash_r_cvar_bin``, the column
    in one call.
    """
    dom = np.asarray(col_vals, dtype=float)
    rows = dom if bin_values is None else np.asarray(bin_values, dtype=float)
    finite = dom[~np.isnan(dom)]
    if len(finite):
        _lo_v, _hi_v = float(np.min(finite)), float(np.max(finite))
    else:
        _lo_v = _hi_v = None
    eff = [float(c) for c in (cuts or [])]
    labels, has_missing = _dash_js(
        "dash_cvar_bin_key", dom, eff, bool(discrete), bool(closed_ends),
        _lo_v, _hi_v, fmt, dp,
        {str(k): str(v) for k, v in (vlabels or {}).items()})
    if not eff:
        return [], [None for _ in rows], bool(has_missing)
    idx = _dash_js_map("dash_r_cvar_bin", rows, eff, bool(discrete), _lo_v,
                       _hi_v)
    binned = [None if i < 0 else labels[int(i)] for i in idx]
    return labels, binned, bool(has_missing)


def _dash_key_format(zopts):
    """The colour key's number format, as ``(fmt, unwritable)`` (WP-30
    P1.23b).

    twoway writes its colour key in ``%8.0gc`` whatever the variable's
    display format (measured 03oct2026, StataNow 19.5: 15000 keys
    ``15,000``, so not %7.0gc; 123456.25 keys ``123456``, so not %9.0gc),
    or in ``zlabel(, format())``'s format.  A format of at most 60
    characters that the page can write is returned as given (one pair of
    enclosing double quotes stripped); one it cannot write (``%12s``,
    ``%21x``, ``%16H``) gives ``%9.0g`` and the format, cut at 60
    characters, for the caller to name once.
    """
    raw = str((zopts or {}).get("zlabel", "") or "")
    if not raw.strip():
        return "%8.0gc", None
    fmt = _dash_parse_axis_spec(raw).get("format") or ""
    fmt = str(fmt).strip()
    if len(fmt) >= 2 and fmt[0] == '"' and fmt[-1] == '"':
        fmt = fmt[1:-1].strip()
    if not fmt:
        return "%8.0gc", None
    if len(fmt) <= 60 and (_dash_fmt_refusal(fmt) is None
                           or _dash_fmt_dump_writes(fmt)):
        # WP-44 AX-15 residual: zlabel(, format(%21x)) and the IEEE-byte
        # formats write the key as twoway writes it (_dash_fmt_dump).
        return fmt, None
    return "%9.0g", fmt[:60]


def _dash_key_ticks(units, kind, fmt, labels=None, dp="period"):
    """Colour-key ticks given in the variable's Stata units, as
    ``(positions, overrides)`` for a FixedTicker and its
    ``major_label_overrides`` (WP-30 P1.23b).

    A date *kind* (one of ``_STATA_DATE_KINDS``) places each tick at
    ``_dash_units_to_axis``'s epoch milliseconds, where the colour column
    and its mapper are; any other kind places it at the value.  A tick
    with no finite position (a date past 9999) is dropped.  The text is
    the user's ``zlabel()`` label for that value (*labels*, keyed as
    ``_dash_parse_axis_spec`` keys them, ``'15000.0'``), else the value in
    *fmt*.  Positions are sorted and unique, and the overrides are keyed
    by the very same floats, which BokehJS needs to match them.
    """
    labels = labels or {}
    us, ps, ts = [], [], []
    for u in units or ():
        try:
            u = float(u)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(u):
            continue
        us.append(u)
        ps.append(float(_dash_units_to_axis([u], kind)[0])
                  if kind in _STATA_DATE_KINDS else u)
        key = str(float(u))
        ts.append(str(labels[key]) if key in labels else None)
    pos, txt = _dash_js("dash_r_key_ticks", us, ps, ts, fmt, dp)
    return pos, {p: t for p, t in zip(pos, txt)}


# ---- twoway contour's surface (WP-31 B4a) ----------------------------------
#
# The numerical half of contour and contourline, measured against twoway's
# own generator (_contour_heatmap, _contour_filled, _contour_line, which
# twoway__contour_gen calls; test/fixtures/contour_truth.json).  numpy only.
# Every surface is a dict of D-23d's keys; see _dash_contour_surface.

def _dash_contour_points(x, y, z):
    """The contour's points: rows with a finite x, y and z, one per (x, y)
    -- the first -- as twoway keeps them: the page's
    ``dash_contour_points``.  ``(x, y, z)`` float arrays."""
    r = _dash_js("dash_contour_points", np.asarray(x, dtype=float),
                 np.asarray(y, dtype=float), np.asarray(z, dtype=float),
                 arrays="numpy")
    return (np.asarray(r["x"], dtype=float), np.asarray(r["y"], dtype=float),
            np.asarray(r["z"], dtype=float))


def _dash_contour_fallback_grid(x, y, n=_DASH_CONTOUR_FALLBACK_N):
    """A bounded *n* x *n* grid over the data's range (decision D4), for a
    layer over _DASH_CONTOUR_EXACT_MAX distinct points."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    return (np.linspace(x.min(), x.max(), n), np.linspace(y.min(), y.max(), n))


def _dash_contour_interp(word):
    """The method twoway applies for ``interp(word)``.

    Measured: twoway passes the word to its generator unchanged, which
    reads an abbreviation of ``thinplatespline`` or ``shepard`` of four
    letters or more (case-sensitive) and treats any other word, the empty
    one included, as ``none``; twoway never refuses it.  *word* None is
    the option left out: twoway's default, ``thinplatespline``.
    """
    if word is None:
        return "thinplatespline"
    word = str(word)
    for full in ("thinplatespline", "shepard"):
        if len(word) >= 4 and full.startswith(word):
            return full
    return "none"


def _dash_contour_surface(x, y, z, interp="thinplatespline",
                          exact_max=_DASH_CONTOUR_EXACT_MAX):
    """The surface twoway contour draws from (x, y, z): the page's
    ``dash_contour_surface`` -- rows with a missing x, y or z left out, a
    repeated (y, x) keeping its smallest z; twoway's grid, the sorted
    distinct x and y; Shepard's mean, the thin-plate spline (solved as
    twoway solves it, rank-revealing: auto's mpg on weight and length,
    condition 2.5e17, matches twoway's nodes to 1e-7) or nothing; observed
    nodes keep their own z.  Python keeps the cap: above *exact_max*
    distinct points a seeded subsample of that many is fitted and
    evaluated on the bounded fallback grid (``_dash_contour_fallback_grid``)
    by the page's ``dash_contour_values``.

    Returns a dict: ``gx`` (nx,), ``gy`` (ny,), ``gz`` (ny, nx) with NaN
    where nothing is drawn, ``n_unique``, ``capped``, ``interp`` (the
    canonical word), ``zmin``/``zmax`` over the observed z and ``note`` --
    ``""``, ``"singular"`` (collinear points, least squares) or
    ``"degenerate"`` (fewer than three points: twoway draws nothing)."""
    interp = _dash_contour_interp(interp)
    px, py, pz = _dash_contour_points(x, y, z)
    n = int(px.size)
    out = {"n_unique": n, "capped": n > exact_max, "interp": interp,
           "note": "", "zmin": float(pz.min()) if n else float("nan"),
           "zmax": float(pz.max()) if n else float("nan")}
    if n > exact_max:
        rng = np.random.default_rng(20261010)
        pick = np.sort(rng.choice(n, int(exact_max), replace=False))
        gx, gy = _dash_contour_fallback_grid(px, py)
        r = _dash_js("dash_contour_values", px[pick], py[pick], pz[pick], gx,
                     gy, interp, arrays="numpy")
    else:
        r = _dash_js("dash_contour_surface", np.asarray(x, dtype=float),
                     np.asarray(y, dtype=float), np.asarray(z, dtype=float),
                     interp, int(exact_max), arrays="numpy")
        if r is not None:
            gx, gy = r["gx"], r["gy"]
    if r is None:
        raise DashJsError("dash: the thin-plate spline's solve failed")
    gx = np.asarray(gx, dtype=float)
    gy = np.asarray(gy, dtype=float)
    out["note"] = r["note"]
    out.update(gx=gx, gy=gy,
               gz=np.asarray(r["gz"], dtype=float).reshape(gy.size, gx.size))
    return out


# ---- twoway contour's drawing (WP-31 B4b) ----------------------------------
#
# The cuts, colours and key twoway contour and contourline draw from the
# surface above, measured against twoway's own class values
# (test/fixtures/contour_truth.json draw.*, line.*; zyx2view_g.class
# reset_dserset and set_ccuts_from_levels, zyx2style.class).

def _dash_contour_zticks(zopts, zmin, zmax, table=None):
    """``(ticks, is_rule)``: the z axis's major ticks twoway cuts at when
    neither ccuts() nor levels() is given.

    twoway's default is ``zlabel(#5)`` over the z range (measured: auto's
    mpg 12-41 ticks 10 20 30 40; the plan's #7 was not it).  zlabel()'s
    own ``#n`` and ``minmax`` are rules, as is a numlist with a ``(``
    step (``15(5)35``); a plain list of values is not (draw.zlabel_plain).
    *table*: Stata's answers for the figure, :func:`_dash_stata_tick_table`;
    None: the model (WP-34 AX-3).
    """
    raw = str((zopts or {}).get("zlabel", "") or "").strip()
    if raw:
        spec = _dash_parse_axis_spec(raw)
        mode = spec.get("mode")
        if mode == "count" and spec.get("count"):
            return (list(_dash_axis_count_ticks(zmin, zmax, int(spec["count"]),
                                                None, table=table) or []),
                    True)
        if mode == "minmax":
            return ([zmin, zmax], True)
        if mode == "explicit" and spec.get("ticks"):
            head = raw.split(",", 1)[0]
            return (sorted(float(t) for t in spec["ticks"]),
                    bool(re.search(r"\(", head)))
    return (list(_dash_axis_count_ticks(zmin, zmax, 5, None, table=table)
                 or []), True)


def _dash_contour_cuts(options, zmin, zmax, zopts=None, table=None):
    """``(cuts, ticks)`` twoway contour draws at, as zyx2view_g.class's
    reset_dserset and set_ccuts_from_levels choose them (WP-31 B4b).

    ``ccuts()`` sorted as given; else ``levels(#)`` with # of at least 2:
    the # - 1 cuts ``zmin + i (zmax - zmin) / #``, ``minmax`` adding zmin
    and zmax (levels(0) and levels(1) give no cut and fall through,
    measured); else the z axis's ticks (:func:`_dash_contour_zticks`),
    the first and last dropped when they come from a rule and there are
    more than two, and ``[zmax]`` when that leaves none.  *ticks* are the
    colour key's: the cuts themselves under ccuts() or levels().  *table*:
    Stata's answers for the figure, :func:`_dash_stata_tick_table`; None:
    the model (WP-34 AX-3).
    """
    rule = _dash_contour_cut_rule(options, zopts)
    if rule["kind"] == "levels" and not (math.isfinite(zmin)
                                         and math.isfinite(zmax)):
        # levels() over no finite z falls through to the z axis's ticks;
        # the page asks only over a finite range.
        rule = _dash_contour_cut_rule({}, zopts)
    r = _dash_js_stata(table, "dash_contour_cuts", rule, zmin, zmax)
    return r["cuts"], r["ticks"]


def _dash_contour_cut_rule(options, zopts=None):
    """The rule :func:`_dash_contour_cuts` cuts by, as JSON data for the
    saved page's twin ``dash_contour_cuts``, which applies it to the kept
    rows' z range after a filter move (WP-31 B4d).

    ``{"kind": "cuts", "cuts"}`` for ccuts() (sorted); ``{"kind":
    "levels", "n", "minmax"}`` for levels(#) with # of at least 2;
    ``{"kind": "ticks", "ticks", "rule"}`` for a zlabel() list (*rule*
    true when a ``(`` step makes it a rule); ``{"kind": "count", "n"}``
    for zlabel(#n) and twoway's default #5; ``{"kind": "minmax"}`` for
    zlabel(minmax).
    """
    opts = options or {}
    raw = str(opts.get("ccuts", "") or "").strip()
    if raw:
        return {"kind": "cuts", "cuts": sorted(float(t) for t in raw.split())}
    try:
        n = int(float(str(opts.get("levels", "") or "").strip()))
    except ValueError:
        n = 0
    if n >= 2:
        return {"kind": "levels", "n": n,
                "minmax": bool(str(opts.get("minmax", "") or "").strip())}
    raw = str((zopts or {}).get("zlabel", "") or "").strip()
    if raw:
        spec = _dash_parse_axis_spec(raw)
        mode = spec.get("mode")
        if mode == "count" and spec.get("count"):
            return {"kind": "count", "n": int(spec["count"])}
        if mode == "minmax":
            return {"kind": "minmax"}
        if mode == "explicit" and spec.get("ticks"):
            head = raw.split(",", 1)[0]
            return {"kind": "ticks",
                    "ticks": sorted(float(t) for t in spec["ticks"]),
                    "rule": bool(re.search(r"\(", head))}
    return {"kind": "count", "n": 5}


def _dash_contour_band_colours(cr, n):
    """The fill colour of each of a contour renderer *cr*'s *n* bands,
    lowest first (its fill source's ``fill_color`` column, else its
    glyph's one colour), for its key cell (WP-42 CV-3)."""
    col = []
    try:
        col = [str(c) for c in (cr.fill_renderer.data_source.data.get(
            "fill_color") or [])]
    except (AttributeError, TypeError):
        col = []
    if not col:
        g = getattr(getattr(cr, "fill_renderer", None), "glyph", None)
        fc = getattr(g, "fill_color", None)
        col = [fc] if isinstance(fc, str) else ["#808080"]
    while len(col) < n:
        col.append(col[-1])
    return col[:max(n, 0)]


def _dash_contour_key_state(kb):
    """``(ticks, labels)`` of a contour's key -- a key cell's record
    (WP-42 CV-3) or a ContourColorBar -- for a redraw to hand the live
    key; ``([], {})`` for none."""
    if kb is None:
        return [], {}
    ax = kb.get("axis") if isinstance(kb, dict) else kb
    return (list(getattr(getattr(ax, "ticker", None), "ticks", None) or []),
            dict(getattr(ax, "major_label_overrides", None) or {}))


def _dash_contour_bar_follow(bar, levels, ticks, overrides, colours=None):
    """Give a drawn contour colour key the cuts and ticks a filter move's
    redraw computed (WP-31 B4d): *levels* the redrawn renderer's
    ``[lo, cuts..., hi]``, *ticks* and *overrides* its key's, *colours*
    its bands'.  The page's own ``dash_contour_key_follow`` (ARCH-4 option
    B): the key keeps its own two ends, the cuts held inside them, and
    takes the ticks between them; a key cell's record (*bar* a dict,
    WP-42 CV-3) is redrawn on its models (:func:`_dash_js_on_models`); a
    ContourColorBar on a stand-in, whose levels (as many as the bands plus
    one, which BokehJS requires to paint the bar), ticks, labels and
    outline lines (one a level, WP-37 TR-13a) are written back here.
    """
    from bokeh.models import FixedTicker
    cuts = [float(v) for v in list(levels)[1:-1]]
    tk = [float(t) for t in (ticks or [])]
    lab = {float(k): v for k, v in dict(overrides or {}).items()}
    cols = list(colours or [])
    if isinstance(bar, dict):
        _dash_js_on_models("dash_contour_key_follow", bar, cuts, tk, lab, cols)
        return
    lr = getattr(bar, "line_renderer", None)
    lines = (DashStandIn(tags=list(lr.tags or []), data_source=DashStandIn())
             if lr is not None and lr.data_source is not None else None)
    now = (list(bar.ticker.ticks or [])
           if isinstance(bar.ticker, FixedTicker) else [])
    _r, (after, *_rest) = _dash_js_after(
        "dash_contour_key_follow",
        DashStandIn(levels=[float(v) for v in bar.levels],
                    ticker=DashStandIn(ticks=[float(t) for t in now]),
                    major_label_overrides={
                        float(k): v for k, v in
                        dict(bar.major_label_overrides or {}).items()},
                    line_renderer=lines), cuts, tk, lab, cols)
    bar.levels = [float(v) for v in after["levels"]]
    keep = [float(t) for t in after["ticker"]["ticks"]]
    if isinstance(bar.ticker, FixedTicker):
        bar.ticker.ticks = keep
    else:
        bar.ticker = FixedTicker(ticks=keep)
    bar.major_label_overrides = {
        float(k): v for k, v in dict(after["major_label_overrides"]).items()}
    if lines is not None and "data" in after["line_renderer"]["data_source"]:
        lr.data_source.data = dict(after["line_renderer"]["data_source"]["data"])


def _dash_contour_colours(options, n_levels, scheme, parse=None):
    """The ``#rrggbb`` of each of the *n_levels* bands, lowest first
    (zyx2style.class reset and its rules; WP-31 B4b).

    ``ccolors()``: one colour a level, a shorter list extended as twoway
    extends it (:func:`_dash_colorlist_extend`: the rule's colours up to
    the count reset takes of the list, then the last colour).  Else
    ``crule()`` (the scheme's ``zyx2rule contour`` when not given) from
    ``scolor()`` to ``ecolor()`` (the scheme's ``contour_begin`` and
    ``contour_end``) by S17's :func:`_dash_colorrule_palette`, which
    twoway's colorvar() key shares (measured equal per level for linear,
    revlinear, intensity, hue, chue and phue, draw.crule_*).  *parse* reads
    a colour name to ``#rrggbb`` (OptionTranslator.parse_color_alpha's
    colour); a name it cannot read is black, as twoway draws an unknown
    style's default attributes.
    """
    opts = options or {}
    k = max(int(n_levels), 1)

    def _col(text):
        if parse is None:
            return None
        try:
            c = parse(text)
        except (ValueError, TypeError):
            c = None
        return c

    raw = str(opts.get("ccolors", "") or "").strip()
    words = [_dash_unquoted(t) for t in _dash_by_tokens(raw, top_quotes=True)]
    d_rule, d_start, d_end = _dash_colorrule_default(scheme)
    rule = str(opts.get("crule", "") or "").strip() or d_rule
    if rule not in _DASH_COLORRULES:
        rule = d_rule
    start = (_col(str(opts["scolor"]).strip()) or "#000000") \
        if str(opts.get("scolor", "") or "").strip() else d_start
    end = (_col(str(opts["ecolor"]).strip()) or "#000000") \
        if str(opts.get("ecolor", "") or "").strip() else d_end
    pal = _dash_colorrule_palette(
        rule, start, end, k,
        scheme_p=list(getattr(scheme, "p_colors", None) or []),
        sv=_dash_colorrule_sv(scheme))
    if words:
        return _dash_colorlist_extend(
            [(_col(w) or "#000000") for w in words],
            _dash_colorlist_count(words), pal)
    return pal


#: WP-32: twoway's .001 contour boundary against a medium line in its SVG
#: (3.00 of the SVG's units dashed, 9.72 for medium).
_DASH_CONTOUR_HAIRLINE = 3.0 / 9.72


def _dash_contour_parts(options):
    """What contour draws besides its bands (WP-32): ``{"lines",
    "outlines", "dash"}`` -- boundary lines under
    alpattern() or sort; outlines' black key (WP-37 TR-13a: twoway draws
    no boundary under outlines, it outlines the key's boxes); the
    boundary's Bokeh dash list (alpattern()'s pattern, sort's that of
    ``dash``), or None for a solid one."""
    o = options or {}
    on = lambda k: bool(str(o.get(k, "") or "").strip())  # noqa: E731
    alp = str(o.get("alpattern", "") or "").strip()
    dash = None
    if alp:
        try:
            dash = OptionTranslator.translate_lpattern(alp)
        except (ValueError, TypeError):
            dash = None
    elif on("sort"):
        dash = OptionTranslator.translate_lpattern("dash")
    if dash is not None and not list(dash):
        dash = None
    return {"lines": bool(alp) or on("sort"),
            "outlines": on("outlines"), "dash": dash}


def _dash_contour_gen_of(options):
    """The polygons twoway__contour_gen made for a contour layer at export
    (WP-37 TR-13), or None.

    ``options["contour_gen"]`` is dash.ado's object (``_dash_cg_take``):
    ``{"cuts": [..], "line": 0|1, "x", "y", "z", "levels": [..], "n": N}``
    -- the generator's four columns, null where Stata has missing, and N
    the rows it was given -- with, on a filled object whose layer draws
    boundary lines (alpattern() or sort), ``"lines"``: the
    generator's ``line`` output at the same cuts (D-37-03.h).  Returns it
    when its columns are equal-length lists of numbers or None, its cuts a
    list of numbers and its n a whole number; None when the layer has
    none.  A malformed object -- or a by() panels object that reached the
    mapper unpicked -- is None with one note, and dash's own fit draws the
    layer.
    """
    o = options or {}
    cg = o.get("contour_gen")
    if cg is None:
        return None
    num = (int, float)

    def _cols(d):
        if not isinstance(d, dict):
            return False
        cols = [d.get(k) for k in ("x", "y", "z", "levels")]
        if not all(isinstance(c, list) for c in cols):
            return False
        if len({len(c) for c in cols}) != 1:
            return False
        return all(v is None or (isinstance(v, num)
                                 and not isinstance(v, bool))
                   for c in cols for v in c)

    ok = (isinstance(cg, dict) and "panels" not in cg and _cols(cg)
          and isinstance(cg.get("cuts"), list) and cg["cuts"]
          and all(isinstance(c, num) and not isinstance(c, bool)
                  and math.isfinite(c) for c in cg["cuts"])
          and isinstance(cg.get("n"), num)
          and not isinstance(cg.get("n"), bool)
          and float(cg["n"]) == int(cg["n"]) and cg.get("line") in (0, 1))
    if ok and not cg["line"] and _dash_contour_parts(o)["lines"]:
        ok = _cols(cg.get("lines"))
    if not ok:
        _dash_warn_once(("contour-gen-bad",),
                        "dash: the contour polygons Stata computed for this "
                        "layer cannot be read; dash's own fit is drawn")
        return None
    return cg


def _dash_contour_gen_lines(cg, n):
    """``(xs, ys)``: the lines of a twoway__contour_gen ``line`` output
    (WP-37 TR-13) -- a ``line`` object, or a filled object's ``lines`` --
    as *n* float arrays each, array i holding the runs whose ``levels`` is
    i + 1 (cut i + 1), joined by one NaN; a run is its rows up to the next
    row whose x, y and z are all None.  A cut with no run is an empty
    array; rows of another level are skipped."""
    xs = [[] for _ in range(max(int(n), 0))]
    ys = [[] for _ in range(max(int(n), 0))]
    X, Y, Z, L = cg["x"], cg["y"], cg["z"], cg["levels"]
    run_x, run_y, run_l = [], [], None

    def _flush():
        if run_x and run_l is not None:
            i = int(run_l) - 1
            if 0 <= i < len(xs):
                if xs[i]:
                    xs[i].append(float("nan"))
                    ys[i].append(float("nan"))
                xs[i].extend(run_x)
                ys[i].extend(run_y)

    for i in range(len(X)):
        if X[i] is None and Y[i] is None and Z[i] is None:
            _flush()
            run_x, run_y, run_l = [], [], None
            continue
        if run_l is None:
            run_l = L[i]
        run_x.append(float("nan") if X[i] is None else float(X[i]))
        run_y.append(float("nan") if Y[i] is None else float(Y[i]))
    _flush()
    return ([np.asarray(a, dtype=float) for a in xs],
            [np.asarray(a, dtype=float) for a in ys])


def _dash_contour_line_style(options, colours, n_cuts):
    """``(line_color, line_width_names)`` of a contourline's *n_cuts*
    lines (yxview_contourline_draw.ado; exported SVGs, line.*).

    twoway draws every line black and thin unless ``colorlines`` or
    ``ccolors()`` is given; then line i takes level i's colour (*colours*,
    lowest first) at medium width, or the i-th ``clwidths()`` width.
    clpatterns() changes no line (measured), and clwidths() none without
    colorlines or ccolors().

    D80 batch 14 (test/fixtures/cl_note_truth.json lines): under either,
    a word dash cannot draw -- a name twoway does not know (its note is
    _cl_unread_notes's), ``*abc``, -1 -- is the line's default, medium, as
    twoway draws it; 0 and 1e400 draw no width, a number up to 10000 that
    width (dash.ado refuses one past -1 .. 10000 there, as twoway does).
    Every word went to translate_lwidth, so one it could not read stopped
    the figure ("failed to build figure"), and ccolors() drew no width.

    D80 batch 17 (cl_note_truth.json lines *1, *0.5, *1.5, *2, *3, thin
    *2, *2 *2): twoway multiplies the default by a multiple ``*#`` twice,
    wherever the word stands -- *0.5 .075 (floored at 0.3 pt), *1 .3,
    *1.5 .675, *2 1.2, *3 2.7 -- so the word is ``*<# squared>``; dash
    drew *2 at twice medium, half twoway's width.
    """
    T = OptionTranslator
    opts = options or {}
    n = max(int(n_cuts), 0)
    per_level = bool(str(opts.get("colorlines", "") or "").strip()
                     or str(opts.get("ccolors", "") or "").strip())
    if not per_level:
        return ["#000000"] * n, ["thin"] * n
    widths = ["medium"] * n
    given = _dash_by_tokens(str(opts.get("clwidths", "") or "").strip())
    for i, w in enumerate(given[:n]):
        w = _dash_unquoted(w)
        try:
            T.translate_lwidth(w)
            m = T.size_multiplier(w)
            if m is not None:
                w = "*%r" % (m * m)
                T.translate_lwidth(w)
        except (ValueError, TypeError, OverflowError):
            continue
        widths[i] = w
    return [colours[min(i, len(colours) - 1)] for i in range(n)], widths


def _dash_contour_fill_levels(cuts, ticks, zmin, zmax):
    """The levels Bokeh fills between: ``[lo] + cuts + [hi]`` with
    *lo*/*hi* the colour key's ends, twoway's z axis from the lower of
    zmin and the first tick to the higher of zmax and the last
    (exported SVG: auto's key runs 10 to 41), each strictly outside the
    cuts and the data so the outer bands hold every node."""
    return [float(v) for v in
            _dash_js("dash_r_contour_fill_levels", list(cuts), list(ticks),
                     zmin, zmax)]


def _dash_contour_page_cut(gx, gy, gz, levels, fill):
    """The surface (*gx*, *gy*, *gz* (len(gy), len(gx))) cut by the page's
    own cutter (ARCH-4 option B, task 5a): with *fill*, contour's bands
    between the outer levels of *levels* (``dash_contour_bands_packed``:
    ``dash_contour_outer_levels`` then ``dash_contour_bands``), else the
    lines at *levels* (``dash_contour_lines_packed``).  Returns
    ``(ContourData, levels drawn)`` in the layout the saved page writes
    after a move: a band is one polygon holding its rings, filled even-odd,
    or no polygon; a level's line its runs joined by a NaN."""
    from bokeh.plotting.contour import ContourData, FillData, LineData
    gz = np.asarray(gz, dtype=float)
    S = {"gx": np.asarray(gx, dtype=float), "gy": np.asarray(gy, dtype=float),
         "gz": gz.ravel(), "nx": int(gz.shape[1]), "ny": int(gz.shape[0])}
    lv = [float(v) for v in levels]
    name = "dash_contour_bands_packed" if fill else "dash_contour_lines_packed"
    r = _dash_js(name, S, lv, arrays="numpy")
    ends = np.cumsum(np.asarray(r["len"], dtype=int))[:-1]
    xs, ys = np.split(r["x"], ends), np.split(r["y"], ends)
    # the levels as arrays, as Bokeh's contour_data hands them on
    if not fill:
        return ContourData(fill_data=None, line_data=LineData(
            xs=xs, ys=ys, levels=np.asarray(lv, dtype=float))), lv
    fl = [float(v) for v in r["levels"]]
    bx, by, k = [], [], 0
    for n in np.asarray(r["rings"], dtype=int):
        bx.append([xs[k:k + n]] if n else [])
        by.append([ys[k:k + n]] if n else [])
        k += n
    fa = np.asarray(fl, dtype=float)
    return ContourData(fill_data=FillData(
        xs=bx, ys=by, lower_levels=fa[:-1], upper_levels=fa[1:]),
        line_data=None), fl


_DASH_STYLE_ROW_KEY_RE = re.compile(
    r"(seriesstyle|markerstyle|areastyle|linestyle|shadestyle|"
    # WP-44 AX-14/AX-8: the axis style reader's classes; AX-9: the
    # scale's axisstyle.
    r"tickstyle|ticksetstyle|gridstyle|axisstyle|"
    # WP-45 ST-7: the leaf classes; ST-15: color and textboxstyle.
    r"linepattern|linewidth|symbolsize|gsize|intensity|anglestyle|margin|"
    r"color|textboxstyle) "
    r"([A-Za-z_][A-Za-z0-9_]{0,63}|p#[a-z_]{0,40})")


_DASH_STATA_PROP_KEY_RE = re.compile(
    r"(color|symbol|symbolsize|linewidth|linepattern|intensity|linestyle|"
    r"markerstyle|areastyle|seriesstyle|shadestyle|zyx2rule|"
    # WP-44 AX-14/AX-8: SchemeParser._STYLE_STATA_KEYS's axis classes.
    r"gsize|yesno|anglestyle|horizontal|tickstyle|ticksetstyle|gridstyle)"
    r"( [A-Za-z0-9_#]{1,64})?")
#: The contour types (WP-31 B4b): three variables z y x, written with the
#: keys zvar, yvar and xvar; drawn by Bokeh's contour renderer over S23's
#: surface, before the range branch of both build loops.
_DASH_CONTOUR_TYPES = frozenset({
    # BEGIN table _DASH_CONTOUR_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "contour", "contourline",
    # END table _DASH_CONTOUR_TYPES
})


#: Half the height twoway gives a key that is not a marker when
#: symplacement() puts it at its box's top or bottom, in relative units
#: (legend_keys_truth.json symp_n, symp_n_symy, symp_n_size: a line key's
#: centre 22.03 of 28.8 SVG units per unit from the box's edge, whatever
#: symysize() or the text size; scale(1.5) 1.5 times).
_DASH_KEY_SYMBOL_HALF_RS = 22.03 / 28.8

#: The plot types whose legend key is their marker, as wide as the
#: marker's size (S3 batch 10; _dash_key_painter's painted markers;
#: margin_truth.json LGP3: s2color's medium marker 44 of 2880 units' 100,
#: 1.53, stcolor's small 1.04).  Any other key is symxsize() wide
#: (LGP3LINE: a line key 13 under s2color).
_DASH_MARKER_KEY_TYPES = frozenset({
    # BEGIN table _DASH_MARKER_KEY_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "scatter", "scatteri", "dot",
    # END table _DASH_MARKER_KEY_TYPES
})


def _dash_stata_row_key(row):
    """A tick table row's ``(lo, hi, count, unit)``; None for a row that
    is not one."""
    try:
        return (float(row[0]), float(row[1]), int(row[2]), row[3])
    except (TypeError, ValueError, IndexError, OverflowError):
        return None
#: The saved page's twin of :func:`_dash_cvar_relevel`, run at the end of
#: every filter callback over its ``cvar_plans``.
_DASH_CVAR_RELEVEL_JS = r"""
function dash_key_get(o, k) {
  // A dict of the plan, a Map or a plain object.
  if (o == null) return undefined;
  return (o instanceof Map) ? o.get(k) : o[k];
}
function dash_key_ends(lo, hi, ticks) {
  // _dash_key_ends: dash_r_key_ends over the given values.
  return dash_r_key_ends([lo, hi].concat(Array.from(ticks || []))
    .filter((x) => x !== null && x !== undefined).map(Number));
}
function dash_key_range(lo, hi, inset, log) {
  // _dash_key_range: dash_r_key_range over finite ends.
  if (lo === null || hi === null || !Number.isFinite(lo)
      || !Number.isFinite(hi)) return log ? [1, 10] : [0, 1];
  const two = Array.isArray(inset);
  return dash_r_key_range(lo, hi, Number(two ? inset[0] : inset),
                          Number(two ? inset[1] : inset), two, !!log);
}
function dash_r_key_centres(lo, hi, edges, geo) {
let out, last, i, a, b;
out = [];
last = edges.length - 2;
for (i = 0; i < (edges.length - 1); i += 1) {
a = edges[i];
b = edges[i + 1];
if (((i > 0) && (a >= hi)) || ((i < last) && (b < lo)) || ((hi === lo) && (a === b))) {
out.push(NaN);
} else {
if (geo === true) {
out.push(Math.sqrt(a * b));
} else {
out.push((a + b) / 2);
}
}
}
return out;
}
function dash_r_key_ends(values) {
let found, lo, hi, v;
found = false;
lo = Infinity;
hi = -Infinity;
for (v of values) {
if (Number.isFinite(v)) {
found = true;
if (v < lo) {
lo = v;
}
if (v > hi) {
hi = v;
}
}
}
if (found === false) {
return [null, null];
}
return [lo, hi];
}
function dash_r_key_range(lo, hi, top, bottom, shares, log) {
let r, a, b, span, pad;
if (log === true) {
if (!((lo > 0) && (hi > 0))) {
return [1, 10];
}
r = dash_r_key_range(Math.log10(lo), Math.log10(hi), top, bottom, shares, false);
return [Math.pow(10, r[0]), Math.pow(10, r[1])];
}
a = lo;
b = hi;
if (b < a) {
a = hi;
b = lo;
}
if (b === a) {
a -= 0.5;
b += 0.5;
}
if (shares === true) {
span = (b - a) / (1 - top - bottom > 1e-09 ? 1 - top - bottom : 1e-09);
return [a - bottom * span, b + top * span];
}
pad = (b - a) * top / (1 - 2 * top);
return [a - pad, b + pad];
}
function dash_r_key_bin_centres(lo, hi, cuts, zlo, zhi, log) {
let cs, edges, c, geo, e;
cs = dash_r_sorted(cuts);
edges = [zlo];
for (c of cs) {
edges.push(c);
}
edges.push(zhi);
geo = log === true;
for (e of edges) {
if (!(e > 0)) {
geo = false;
}
}
return dash_r_key_centres(lo, hi, edges, geo);
}
function dash_r_key_cell_data(centres, colours, vert, mid, bands, band, has_band) {
let n, cs, i, bd, keep, cols, kc, kb, ks, w, c, m, zero, full, lo, hi;
n = colours.length < centres.length ? colours.length : centres.length;
cs = [];
for (i = 0; i < n; i += 1) {
cs.push(centres[i]);
}
bd = [];
for (i = 0; i < (bands.length < n ? bands.length : n); i += 1) {
bd.push(bands[i]);
}
keep = [];
for (i = 0; i < n; i += 1) {
if (!Number.isNaN(cs[i])) {
keep.push(i);
}
}
cols = [];
for (i = 0; i < n; i += 1) {
cols.push(colours[i]);
}
if (keep.length < n) {
kc = [];
kb = [];
ks = [];
for (i of keep) {
kc.push(colours[i]);
ks.push(cs[i]);
if (bd.length === n) {
kb.push(bd[i]);
}
}
cols = kc;
bd = kb;
cs = ks;
n = cs.length;
}
w = 2 * mid;
if (has_band === true) {
w = band;
}
if (bd.length !== n) {
bd = [];
for (c of cs) {
bd.push([c, c]);
}
}
m = [];
zero = [];
full = [];
lo = [];
hi = [];
for (i = 0; i < n; i += 1) {
m.push(mid);
zero.push(0.0);
full.push(w);
lo.push(bd[i][0]);
hi.push(bd[i][1]);
}
return {"x": ((vert === true) ? m : cs), "y": ((vert === true) ? cs : m), "c": cols, "l": ((vert === true) ? zero : lo), "r": ((vert === true) ? full : hi), "b": ((vert === true) ? lo : zero), "t": ((vert === true) ? hi : full)};
}
function dash_r_key_ticks(units, positions, labels, fmt, dp) {
let pos, txt, i, p, seen, q, t, j, a, b;
pos = [];
txt = [];
for (i = 0; i < units.length; i += 1) {
p = positions[i];
if (!Number.isFinite(p)) {
continue;
}
seen = false;
for (q of pos) {
if (q === p) {
seen = true;
}
}
if (seen === true) {
continue;
}
pos.push(p);
t = labels[i];
if (t === null) {
t = dash_fmt_text(units[i], fmt, null, dp, null);
}
txt.push(t);
}
for (i = 1; i < pos.length; i += 1) {
j = i;
while ((j > 0) && (pos[j - 1] > pos[j])) {
a = pos[j];
pos[j] = pos[j - 1];
pos[j - 1] = a;
b = txt[j];
txt[j] = txt[j - 1];
txt[j - 1] = b;
j -= 1;
}
}
return [pos, txt];
}
function dash_r_key_bins_layout(dom, eff, discrete, fmt, dp) {
let ends, cuts, cs, vals, c, z, nolabels, t;
ends = dash_r_key_ends(dom);
cuts = dash_r_sorted(eff);
if ((ends[0] === null) || (cuts.length === 0)) {
return [ends[0], ends[1], [], [], []];
}
cs = cuts.slice();
if (discrete !== true) {
vals = [ends[0], ends[1]];
for (c of cuts) {
vals.push(c);
}
z = dash_r_key_ends(vals);
cs = dash_r_key_bin_centres(ends[0], ends[1], cuts, z[0], z[1], false);
}
nolabels = new Array(cuts.length).fill(null);
t = dash_r_key_ticks(cuts, cuts, nolabels, fmt, dp);
return [ends[0], ends[1], cs, t[0], t[1]];
}
function dash_r_cvar_ticks(lo, hi, mode, n, extra, minmax) {
let vals, t, v, out;
if (mode === "minmax") {
return [lo, hi];
}
if (mode === "count") {
vals = [];
t = dash_count_ticks(lo, hi, n, null);
if (t !== null) {
for (v of t) {
vals.push(v);
}
}
for (v of extra) {
vals.push(v);
}
return dash_r_unique_sorted(vals);
}
out = [];
t = dash_count_ticks(lo, hi, 5, null);
if (t !== null) {
for (v of t) {
out.push(v);
}
}
if (out.length === 0) {
out.push(lo);
}
if (minmax === true) {
out.push(lo);
out.push(hi);
return dash_r_unique_sorted(out);
}
return out;
}
function dash_key_bin_centres(lo, hi, cuts, ticks, log) {
  // _dash_key_bin_centres: dash_r_key_bin_centres.
  const cs = Array.from(cuts || []).map(Number);
  const e = dash_key_ends(lo, hi, Array.from(ticks || []).concat(dash_r_sorted(cs)));
  if (e[0] === null) return [];
  return dash_r_key_bin_centres(Number(lo), Number(hi), cs, e[0], e[1], !!log);
}
function dash_key_cell_data(centres, colours, vert, mid, bands, band) {
  // _dash_key_cell_data: dash_r_key_cell_data.
  const has = band !== null && band !== undefined;
  return dash_r_key_cell_data(Array.from(centres).map(Number),
    Array.from(colours).map(String), !!vert, Number(mid),
    Array.from(bands || []).map((p) => [Number(p[0]), Number(p[1])]),
    has ? Number(band) : 0, has);
}
function dash_key_ticks_plain(units, fmt, dp) {
  // _dash_key_ticks with no date kind: dash_r_key_ticks, as [positions,
  // {position: text}].
  const us = Array.from(units || []).filter((x) => x !== null && x !== undefined)
    .map(Number);
  const r = dash_r_key_ticks(us, us, us.map(() => null), fmt || "%8.0gc",
                             dp || "period");
  const ovr = {};
  r[0].forEach((q, i) => { ovr[String(q)] = r[1][i]; });
  return [r[0], ovr];
}
function dash_cvar_keycell_update(kc, lo, hi, centres, colours, ticks, labels, bands) {
  // A key cell's swatches, ticks, labels, axis line and range after a
  // move (WP-42 CV-3).
  if (!kc) return;
  try {
    const log = !!dash_key_get(kc, "log");
    let cs = Array.from(centres || []).map(Number);
    const cols = Array.from(colours || []).slice(0, cs.length).map(String);
    cs = cs.slice(0, cols.length);
    const ent = (labels instanceof Map) ? Array.from(labels.entries())
      : Object.entries(labels || {});
    const lab = {};
    for (const [k, t] of ent) {
      if (!log || Number(k) > 0) lab[String(Number(k))] = String(t);
    }
    let tk = Object.keys(lab).map(Number).sort((a, b) => a - b);
    if (!tk.length) {
      tk = Array.from(ticks || []).map(Number).filter((t) => !log || t > 0)
        .sort((a, b) => a - b);
    }
    // ztick()'s unlabelled ticks and every z tick option's reach (WP-42
    // AX-12) stay through a move.
    const zx = dash_key_get(kc, "zx") || {};
    const zt = Array.from(zx.zt || []).map(Number).filter((v) => !log || v > 0);
    if (zt.length) {
      if (!Object.keys(lab).length) {
        for (const t of tk) {
          lab[String(t)] = dash_fmt_text(t, "%8.0gc", null,
                                         dash_key_get(kc, "dp") || "period", null);
        }
      }
      for (const v of zt) {
        if (!(String(v) in lab)) lab[String(v)] = "";
      }
      tk = Object.keys(lab).map(Number).sort((a, b) => a - b);
    }
    const zends = Array.from(zx.ends || []).map(Number).filter((v) => !log || v > 0);
    const e = dash_key_ends(lo, hi, tk.concat(zends));
    const vert = !!dash_key_get(kc, "vert");
    const src = dash_key_get(kc, "src"), axis = dash_key_get(kc, "axis");
    const rng = dash_key_get(kc, "range"), tkr = dash_key_get(kc, "ticker");
    src.data = dash_key_cell_data(cs, cols, vert, dash_key_get(kc, "mid"),
                                  bands, dash_key_get(kc, "band"));
    if (JSON.stringify(Array.from(tkr.ticks || [])) !== JSON.stringify(tk)) tkr.ticks = tk;
    axis.major_label_overrides = lab;
    axis.bounds = e[0] === null ? [0, 1] : [e[0], e[1]];
    const tl = dash_key_get(kc, "title");
    if (tl) {
      const b0 = axis.bounds[0], b1 = axis.bounds[1];
      tl.y = (log && b0 > 0 && b1 > 0) ? Math.sqrt(b0 * b1) : (b0 + b1) / 2;
    }
    let r = dash_key_range(e[0], e[1], dash_key_get(kc, "inset"), log);
    if (dash_key_get(kc, "reverse")) r = [r[1], r[0]];
    for (const tf of Array.from(dash_key_get(kc, "texts") || [])) {
      if (tf && tf[0] && tf[0].data) {
        const y = r[0] + Number(tf[1]) * (r[1] - r[0]);
        if (!(tf[0].data.y && tf[0].data.y[0] === y)) {
          tf[0].data = Object.assign({}, tf[0].data, {y: [y]});
        }
      }
    }
    if (rng.start !== r[0]) rng.start = r[0];
    if (rng.end !== r[1]) rng.end = r[1];
  } catch (err) {
    return;
  }
}
function dash_cvar_keycell_steps(pl, lo, hi, cuts, colours) {
  // _dash_cvar_keycell_steps: a stepped key cell from the bar's ticks.
  const kc = pl.keycell, bar = pl.cbar;
  if (!kc || !bar) return;
  const log = !!dash_key_get(kc, "log");
  const pos = Array.from(bar.ticker.ticks || []).map(Number)
    .filter((t) => !log || t > 0).sort((a, b) => a - b);
  const o = bar.major_label_overrides || {};
  const zr = pl.zrange || [null, null];
  if (zr[0] !== null && zr[0] !== undefined) lo = Math.min(lo, Number(zr[0]));
  if (zr[1] !== null && zr[1] !== undefined) hi = Math.max(hi, Number(zr[1]));
  const zends = Array.from((dash_key_get(kc, "zx") || {}).ends || []).map(Number);
  dash_cvar_keycell_update(kc, lo, hi, dash_key_bin_centres(lo, hi, cuts, pos.concat(zends), log),
                           colours, pos, o);
}
function dash_key_levels_layout(kept, posOf, numeric, fmt, dp, zl) {
  // _dash_key_levels_layout: [lo, hi, centres, positions, labels].
  zl = zl || {};
  if (numeric) {
    const cs = [];
    for (const lv of kept) {
      const p = dash_key_get(posOf, lv);
      if (p !== undefined && p !== null) cs.push(Number(p));
    }
    if (!cs.length) return [null, null, [], [], {}];
    let lo = Infinity, hi = -Infinity;
    for (const c of cs) { if (c < lo) lo = c; if (c > hi) hi = c; }
    const zt = Array.from(dash_key_get(zl, "ticks") || []).map(Number);
    let t;
    if (dash_key_get(zl, "mode") === "explicit") t = zt;
    else if (dash_key_get(zl, "mode") === "count" && dash_key_get(zl, "count")) {
      t = Array.from(new Set((dash_natscale(lo, hi, Number(dash_key_get(zl, "count"))) || []).concat(zt)))
        .sort((a, b) => a - b);
    } else {
      t = dash_natscale(lo, hi, 5) || [];
      if (!t.length) t = [lo];
    }
    const tp = dash_key_ticks_plain(t, fmt, dp);
    const zlab = dash_key_get(zl, "labels") || {};
    const vl = dash_key_get(zl, "valuelabel") ? (dash_key_get(zl, "vlabels") || {}) : null;
    for (const q of tp[0]) {
      const k1 = Number.isInteger(q) ? q.toFixed(1) : String(q);
      const own = dash_key_get(zlab, k1);
      if (own !== undefined) { tp[1][String(q)] = String(own); continue; }
      if (vl && Number.isInteger(q)) {
        const v = dash_key_get(vl, String(q));
        if (v !== undefined) tp[1][String(q)] = String(v);
      }
    }
    return [lo, hi, cs, tp[0], tp[1]];
  }
  const cs = kept.map((lv, i) => i + 1);
  const ovr = {};
  cs.forEach((c, i) => { ovr[String(c)] = String(kept[i]); });
  return [kept.length ? 1 : null, kept.length ? kept.length : null, cs,
          cs.slice(), ovr];
}
function dash_key_bins_layout(dom, eff, discrete, fmt, dp) {
  // _dash_key_bins_layout: dash_r_key_bins_layout, its labels an object.
  const r = dash_r_key_bins_layout(Array.from(dom || []).map(Number),
    Array.from(eff || []).map(Number), !!discrete, fmt || "%8.0gc",
    dp || "period");
  const ovr = {};
  r[3].forEach((q, i) => { ovr[String(q)] = r[4][i]; });
  return [r[0], r[1], r[2], r[3], ovr];
}
function dash_cvar_keycell_levels(pl, kept, pal) {
  // _dash_cvar_keycell_levels.
  const kc = pl.keycell;
  if (!kc) return;
  const l = dash_key_levels_layout(kept, dash_key_get(kc, "pos") || {},
    !!dash_key_get(kc, "numeric"), dash_key_get(kc, "fmt"),
    dash_key_get(kc, "dp") || "period", dash_key_get(kc, "zl"));
  const cols = Array.from(pal || []).slice(0, l[2].length);
  // colorkeysreverse: the discrete key's colours reversed.
  if (pl.rev) cols.reverse();
  dash_cvar_keycell_update(kc, l[0], l[1], l[2], cols, l[3], l[4]);
}
function dash_cvar_keycell_bins(pl, dom, eff, pal) {
  // _dash_cvar_keycell_bins.
  const kc = pl.keycell;
  if (!kc) return;
  const l = dash_key_bins_layout(dom, eff, !!pl.discrete, pl.fmt, pl.dp || "period");
  const cols = Array.from(pal || []).slice(0, l[2].length);
  // colorkeysreverse: a discrete key's colours reversed (a binned one's not).
  if (pl.rev && pl.discrete) cols.reverse();
  dash_cvar_keycell_update(kc, l[0], l[1], l[2], cols, l[3], l[4]);
}
function dash_cvar_ticks(lo, hi, ts) {
  // _dash_cvar_ticks: dash_r_cvar_ticks by the tick spec.
  ts = ts || {mode: "auto"};
  return dash_r_cvar_ticks(lo, hi, ts.mode, ts.n, Array.from(ts.extra || []),
                           !!ts.minmax);
}
function dash_cvar_key_ticks(pl, lo, hi) {
  // _dash_cvar_key_ticks: the bar ticked over lo .. hi (column units).
  const bar = pl.cbar;
  if (!bar) return [];
  const ts = pl.tick;
  const own = () => Array.from(bar.ticker.ticks || []).map(Number)
    .sort((a, b) => a - b);
  if (!ts) return own();
  const kind = ts.kind || "";
  let ulo = lo, uhi = hi;
  if (kind) {
    ulo = dash_date_units(lo, kind); uhi = dash_date_units(hi, kind);
    if (!isFinite(ulo) || !isFinite(uhi)) return own();
  }
  const t = dash_cvar_ticks(ulo, uhi, ts);
  const lab = ts.labels || {};
  const pykey = (u) => Number.isInteger(u) ? u.toFixed(1) : String(u);
  const out = new Map();
  for (const u of t) {
    if (!isFinite(u)) continue;
    const pos = kind ? dash_axis_value_of(u, kind) : u;
    if (!isFinite(pos) || out.has(pos)) continue;
    const k = pykey(u);
    out.set(pos, (k in lab) ? String(lab[k])
      : dash_fmt_text(u, pl.fmt || "%8.0gc", null, pl.dp || "period", null));
  }
  const pos = Array.from(out.keys()).sort((a, b) => a - b);
  const ovr = {};
  for (const p of pos) ovr[String(p)] = out.get(p);
  bar.ticker.ticks = pos;
  bar.major_label_overrides = ovr;
  return pos;
}
function dash_cvar_relevel_steps(pl, dom) {
  // _dash_cvar_relevel_steps: a continuous colorvar() line's levels cut
  // again at the key's ticks over the rows the move kept (dom: the kept
  // colour rows' values, a row with a missing x or y included).
  const inputs = pl.inputs || [];
  if (!inputs.length) return;
  const cols = Object.keys(inputs[0].data);
  const key = pl.key;
  const rows = new Map();
  for (const src of inputs) {
    const d = src.data;
    const ids = d[key] || [];
    for (let i = 0; i < ids.length; i++) {
      const row = {};
      for (const c of cols) if (c in d && i < d[c].length) row[c] = d[c][i];
      rows.set(String(ids[i]), row);
    }
  }
  const order = (pl.order || []).filter((rid) => rows.has(rid));
  const seen = new Set(order);
  for (const rid of rows.keys()) if (!seen.has(rid)) order.push(rid);
  const num = (v) => {
    if (v === null || v === undefined) return null;
    const f = Number(v);
    return Number.isFinite(f) ? f : null;
  };
  const vals = order.map((rid) => num(rows.get(rid)[pl.field]));
  const fin = (dom ? Array.from(dom).map(num) : vals)
    .filter((v) => v !== null);
  if (!fin.length) return;
  const lo = Math.min(...fin), hi = Math.max(...fin);
  const ticks = dash_cvar_key_ticks(pl, lo, hi);
  let cuts = ticks.filter((t) => t >= lo);
  if (!cuts.length) cuts = [lo];
  const colours = (pl.cols || {})[String(cuts.length + 1)];
  const pool = pl.pool || [];
  if (!colours) return;
  dash_cvar_keycell_steps(pl, lo, hi, cuts, colours);
  const idx = vals.map((v) => v === null ? -1
    : cuts.filter((c) => c < v).length);
  // The colour rows' levels (dom's when given, each a line even when no
  // drawn row is in it, as the build draws them).
  const lvset = dom ? fin.map((v) => cuts.filter((c) => c < v).length)
    : idx.filter((k) => k >= 0);
  const levels = [-1].concat(Array.from(new Set(lvset))
    .sort((a, b) => a - b));
  if (levels.length > pool.length) return;
  levels.forEach((lev, j) => {
    const r = pool[j];
    const data = {};
    for (const c of cols) {
      data[c] = [];
      order.forEach((rid, i) => { if (idx[i] === lev) data[c].push(rows.get(rid)[c]); });
    }
    r.data_source.data = data;
    const colour = lev >= 0 ? colours[lev] : pl.missing;
    if (r.glyph.line_color !== colour) {
      if (typeof r.glyph.setv === "function") r.glyph.setv({line_color: colour});
      else r.glyph.line_color = colour;
    }
  });
  const fig = pl.fig;
  if (fig) {
    const cur = fig.renderers || [];
    let at = cur.findIndex((x) => pool.includes(x));
    const rest = cur.filter((x) => !pool.includes(x));
    at = at < 0 ? rest.length : Math.min(at, rest.length);
    fig.renderers = rest.slice(0, at).concat(pool.slice(0, levels.length),
                                             rest.slice(at));
  }
  const m = pl.mapper;
  if (m && pl.log) {
    // zscale(log): the bar in its bins, each in its centre's level.
    const lo_l = lo, hi_l = hi > lo ? hi : lo + 1;
    if (lo_l > 0 && hi_l > lo_l) {
      const nb = pl.bins || 1024, ratio = Math.log(hi_l / lo_l);
      const pal = [];
      for (let k = 0; k < nb; k++) {
        const c = lo_l * Math.exp(ratio * (k + 0.5) / nb);
        pal.push(colours[cuts.filter((x) => x < c).length]);
      }
      m.palette = pal;
      m.low = lo_l;
      m.high = hi_l;
    }
  } else if (m) {
    const step = cuts.length > 1
      ? (cuts[cuts.length - 1] - cuts[0]) / (cuts.length - 1)
      : Math.max(Math.abs(hi - cuts[0]), Math.abs(cuts[0] - lo), 1.0);
    const eps = step * 1e-9;
    m.palette = colours.slice();
    m.low = cuts[0] - step + eps;
    m.high = cuts[cuts.length - 1] + step + eps;
    dash_cvar_step_bar(pl, colours, cuts, step);
  }
}
function dash_cvar_step_bar(pl, colours, cuts, step) {
  // _dash_cvar_step_bar: a stepped key's own bar mapper over the axis
  // range exactly (WP-42 CV-8), its levels from dash_cvar_bar_palette.
  const b = pl.bar;
  if (!b) return;
  const got = dash_cvar_bar_palette(colours, cuts, step, pl.zrange, pl.bins);
  b.palette = got[0];
  b.low = got[1];
  b.high = got[2];
}
// [palette, low, high] of a stepped key's bar (WP-42 CV-8): the level
// colours over twoway's axis range, cuts[0] - step .. cuts[last] + step;
// a zscale(range()) end beyond it (zrange, [low or null, high or null])
// moves that end out, and the bar is then drawn in nb equal bins (1024
// when nb is not given, the build's _DASH_LOG_STEP_BINS), each in the
// level of its centre (a centre on a cut in the level below), so the end
// levels stretch to it.  _dash_cvar_bar_palette calls it on the first
// draw, dash_cvar_step_bar after a move.
function dash_cvar_bar_palette(colours, cuts, step, zrange, nb) {
  let blo = cuts[0] - step, bhi = cuts[cuts.length - 1] + step;
  const zr = zrange || [null, null];
  let wide = false;
  if (zr[0] !== null && zr[0] !== undefined && zr[0] < blo) {
    blo = Number(zr[0]); wide = true;
  }
  if (zr[1] !== null && zr[1] !== undefined && zr[1] > bhi) {
    bhi = Number(zr[1]); wide = true;
  }
  let pal = colours.slice();
  if (wide && bhi > blo) {
    const n = nb || 1024;
    pal = [];
    for (let k = 0; k < n; k++) {
      const c = blo + (bhi - blo) * (k + 0.5) / n;
      pal.push(colours[cuts.filter((x) => x < c).length]);
    }
  }
  return [pal, blo, bhi];
}
function dash_cvar_drop_nonpositive_ticks(bar) {
  // _dash_cvar_drop_nonpositive_ticks: a log key keeps its positive ticks.
  if (!bar || !bar.ticker) return;
  const ticks = Array.from(bar.ticker.ticks || []);
  const keep = ticks.filter((t) => Number(t) > 0);
  if (keep.length === ticks.length) return;
  bar.ticker.ticks = keep;
  const ovr = bar.major_label_overrides || {};
  const out = {};
  const ent = (ovr instanceof Map) ? Array.from(ovr.entries())
    : Object.entries(ovr);
  for (const [k, v] of ent) if (Number(k) > 0) out[k] = v;
  bar.major_label_overrides = out;
}
function dash_cvar_relevel_stepmap(pl, dom) {
  // _dash_cvar_relevel_stepmap: a continuous colorvar() layer that is not
  // a line cut again in twoway's levels over the kept rows (WP-42 CV-8).
  try {
    let src = dom;
    if (!src) {
      const r = pl.renderer;
      src = (r && r.data_source && r.data_source.data)
        ? (r.data_source.data[pl.field] || []) : [];
    }
    // A loop, not Math.min(...): a spread overflows on a large column.
    let lo = Infinity, hi = -Infinity;
    for (const v of Array.from(src)) {
      if (v === null || v === undefined) continue;
      const f = Number(v);
      if (!Number.isFinite(f)) continue;
      if (f < lo) lo = f;
      if (f > hi) hi = f;
    }
    if (!(lo <= hi)) return;
    const ticks = dash_cvar_key_ticks(pl, lo, hi);
    let cuts = ticks.filter((t) => t >= lo);
    if (!cuts.length) cuts = [lo];
    const colours = (pl.cols || {})[String(cuts.length + 1)];
    const m = pl.mapper;
    if (!colours || !m) return;
    dash_cvar_keycell_steps(pl, lo, hi, cuts, colours);
    if (pl.log) {
      dash_cvar_drop_nonpositive_ticks(pl.cbar);
      const lo_l = lo, hi_l = hi > lo ? hi : lo + 1;
      if (lo_l > 0 && hi_l > lo_l) {
        const nb = pl.bins || 1024, ratio = Math.log(hi_l / lo_l);
        const pal = [];
        for (let k = 0; k < nb; k++) {
          const c = lo_l * Math.exp(ratio * (k + 0.5) / nb);
          pal.push(colours[cuts.filter((x) => x < c).length]);
        }
        m.palette = pal;
        m.low = lo_l;
        m.high = hi_l;
      }
      return;
    }
    const step = cuts.length > 1
      ? (cuts[cuts.length - 1] - cuts[0]) / (cuts.length - 1)
      : Math.max(Math.abs(hi - cuts[0]), Math.abs(cuts[0] - lo), 1.0);
    const eps = step * 1e-9;
    m.palette = colours.slice();
    m.low = cuts[0] - step + eps;
    m.high = cuts[cuts.length - 1] + step + eps;
    dash_cvar_step_bar(pl, colours, cuts, step);
  } catch (e) {
    return;
  }
}
function dash_cvar_pyg(v) {
  // Python's "%g" of a number, as C's printf writes it (the first draw's
  // labels and value-label keys are Python's ":g"): six significant digits
  // of the double's exact value (dash_fmt_exact_decimal), rounded half to
  // even; fixed form when the rounded exponent x has -4 <= x < 6, else
  // exponent form with a sign and two digits at least; trailing zeros and
  // a bare point dropped; "nan", "inf" and "-0" as Python writes them.
  // toPrecision rounds a tie away from zero, and the form was chosen before
  // rounding (BUGS.md "The colour key's labels after a filter move were not
  // Python's %g").
  if (v !== v) return "nan";
  if (v === Infinity) return "inf";
  if (v === -Infinity) return "-inf";
  const sign = (v < 0 || Object.is(v, -0)) ? "-" : "";
  if (v === 0) return sign + "0";
  const ed = dash_fmt_exact_decimal(Math.abs(v));
  let digits, x;
  if (ed.int !== "0") {
    digits = ed.int + ed.frac;
    x = ed.int.length - 1;
  } else {
    const lead = ed.frac.length - ed.frac.replace(/^0+/, "").length;
    digits = ed.frac.slice(lead);
    x = -lead - 1;
  }
  let head = digits.slice(0, 6);
  while (head.length < 6) head += "0";
  const rest = digits.slice(6);
  const r0 = rest.length ? rest.charCodeAt(0) - 48 : 0;
  if (r0 > 5 || (r0 === 5 && (/[1-9]/.test(rest.slice(1))
                              || (head.charCodeAt(5) - 48) % 2 === 1))) {
    head = String(Number(head) + 1);
    if (head.length > 6) { head = head.slice(0, 6); x += 1; }
  }
  let out;
  if (x >= -4 && x < 6) {
    out = x >= 0 ? head.slice(0, x + 1) + "." + head.slice(x + 1)
                 : "0." + "0".repeat(-x - 1) + head;
    out = out.replace(/0+$/, "").replace(/\.$/, "");
  } else {
    out = (head[0] + "." + head.slice(1)).replace(/0+$/, "").replace(/\.$/, "")
      + "e" + (x < 0 ? "-" : "+") + (Math.abs(x) < 10 ? "0" : "") + String(Math.abs(x));
  }
  return sign + out;
}
function dash_cvar_bin_rows(inputs, key, order, cols) {
  // _dash_cvar_bin_rows: a line's level lines' rows by identity, in the
  // join order.
  const rows = new Map();
  for (const src of inputs) {
    const d = src.data;
    const ids = d[key] || [];
    for (let i = 0; i < ids.length; i++) {
      const row = {};
      for (const c of cols) if (c in d && i < d[c].length) row[c] = d[c][i];
      rows.set(String(ids[i]), row);
    }
  }
  const ids = (order || []).filter((rid) => rows.has(rid));
  const seen = new Set(ids);
  for (const rid of rows.keys()) if (!seen.has(rid)) ids.push(rid);
  return [ids, rows];
}
function dash_r_cvar_cuts(lo, hi, given, nlevels, minmax, discrete) {
let eff, cnt, i, step, c, seen, e, out, j, t;
eff = [];
cnt = 0;
if (nlevels !== null) {
cnt = nlevels;
if (discrete === true) {
cnt += 1;
}
}
if ((cnt !== 0) && (hi === lo)) {
for (i = 1; i < cnt; i += 1) {
eff.push(lo);
}
if (minmax === true) {
eff.push(lo);
eff.push(hi);
}
return eff;
}
if (cnt !== 0) {
step = (hi - lo) / cnt;
for (i = 1; i < cnt; i += 1) {
eff.push(i * step + lo);
}
} else {
if (given !== null) {
for (c of given) {
if (c >= lo) {
seen = false;
for (e of eff) {
if (e === c) {
seen = true;
}
}
if (seen === false) {
eff.push(c);
}
}
}
if (eff.length === 0) {
eff.push(lo);
}
}
}
if (minmax === true) {
eff.push(lo);
eff.push(hi);
}
out = [];
for (c of eff) {
seen = false;
for (e of out) {
if (e === c) {
seen = true;
}
}
if (seen === true) {
continue;
}
out.push(c);
j = out.length - 1;
while ((j > 0) && (out[j - 1] > out[j])) {
t = out[j];
out[j] = out[j - 1];
out[j - 1] = t;
j -= 1;
}
}
return out;
}
function dash_r_cvar_bin(v, eff, discrete, lo, hi) {
let i, c, b;
if ((eff.length === 0) || (lo === null)) {
return -1;
}
if (Number.isNaN(v) || (v < lo) || (v > hi)) {
return -1;
}
if (discrete === true) {
i = 0;
for (c of eff) {
if (v === c) {
return i;
}
i += 1;
}
return -1;
}
b = 0;
for (c of eff) {
if (c < v) {
b += 1;
}
}
return b;
}
function dash_cvar_level_text(v, nt, vlabels) {
  // A level's text in the colour key: its value label (vlabels), keyed as
  // the build keys one -- an integer's digits, else Python's "%g"
  // (dash_cvar_pyg) -- else nt(v), the number written.  Stata's value
  // labels (WP-29 P0.16) and coloruseplegend's level texts (WP-42 CV-4).
  const k = Number.isInteger(v) ? String(v) : dash_cvar_pyg(v);
  return (vlabels && k in vlabels) ? vlabels[k] : nt(v);
}
function dash_cvar_level_texts(vals, fmt, dp, vlabels, distinct) {
  // dash_cvar_level_text of each of vals, the number in fmt; under
  // distinct, when two of the texts are one, every number in Python's
  // "%g" instead, so each level keeps a text of its own (S12).  The first
  // draw's colordiscrete levels (distinct) and coloruseplegend texts,
  // which the page keeps after a move: GlyphMapper._apply_colorvar calls
  // it, each list in one call.
  const all = (nt) => Array.from(vals || []).map(
    (v) => dash_cvar_level_text(v, nt, vlabels));
  let out = all((v) => dash_fmt_text(v, fmt, null, dp || "period", null));
  if (distinct && new Set(out).size < out.length) out = all(dash_cvar_pyg);
  return out;
}
function dash_cvar_bin_key(dom, eff, discrete, closed, lo_v, hi_v, fmt, dp,
                           vlabels) {
  // colorlevels()/colorcuts()'s key over dom, the colour rows' values in
  // Stata units (NaN missing), cut at eff (dash_r_cvar_cuts): [labels,
  // missing].  Under discrete each cut is a level (dash_cvar_level_text);
  // else a label per interval -- (-inf, c0], (c0, c1], ..., (ck, +inf),
  // under closed the outer two bounded by lo_v and hi_v, the finite
  // values' least and greatest -- each bound in fmt (twoway's %8.0gc, or
  // zlabel()'s format()), and in Python's "%g" (dash_cvar_pyg) where fmt
  // writes two labels alike: a label is a bin's identity
  // (colorvar_options.sthlp:111-134).  missing: whether the key holds a
  // "(missing)" entry -- a missing value; under discrete a value equal to
  // no cut; with no cut, any row.  _dash_colorvar_bins calls it on the
  // first draw, dash_cvar_relevel_bins after a move.
  const fmtv = (v) => dash_fmt_text(v, fmt || "%8.0gc", null,
                                    dp || "period", null);
  let labels = [], missing;
  if (!eff.length) {
    missing = dom.length > 0;
  } else if (discrete) {
    const fin = dom.filter((v) => !isNaN(v));
    labels = eff.map((v) => dash_cvar_level_text(v, fmtv, vlabels));
    missing = dom.some((v) => isNaN(v)) || fin.some((v) => !eff.includes(v));
  } else {
    const nb = eff.length + 1;
    const make = (nt) => {
      const out = [];
      for (let i = 0; i < nb; i++) {
        let a = i > 0 ? eff[i - 1] : null, b = i < eff.length ? eff[i] : null;
        if (closed) {
          a = a === null ? lo_v : a; b = b === null ? hi_v : b;
          out.push(nt(a) + "–" + nt(b));
        } else if (a === null) out.push("≤" + nt(b));
        else if (b === null) out.push(">" + nt(a));
        else out.push(nt(a) + "–" + nt(b));
      }
      return out;
    };
    labels = make(fmtv);
    if (new Set(labels).size < labels.length) labels = make(dash_cvar_pyg);
    missing = dom.some((v) => isNaN(v));
  }
  return [labels, missing];
}
function dash_cvar_relevel_bins(pl, kv) {
  // _dash_cvar_relevel_bins: colorlevels()/colorcuts() binned again over
  // the rows the layer holds (_dash_colorvar_cuts and _dash_colorvar_bins),
  // its copies binned alike and its lines split again by bin; over kv, the
  // kept colour rows' values, when the plan carries them.
  const units = (raw) => Array.from(raw || []).map((v) => {
    if (v === null || v === undefined || !isFinite(Number(v))) return NaN;
    // A date in its Stata units, as the build bins it.
    return pl.date ? dash_date_units(Number(v), pl.date) : Number(v);
  });
  const lines = [];
  for (const ln of pl.lines || []) {
    const inputs = ln.inputs || [];
    if (!inputs.length) continue;
    const cols = Object.keys(inputs[0].data);
    const [ids, rows] = dash_cvar_bin_rows(inputs, ln.key,
                                           ln.order, cols);
    lines.push([ln, cols, ids, rows]);
  }
  let src = null, dom;
  if (pl.dom === "lines") {
    if (!lines.length) return;
    const seen = new Set(), raw = [];
    for (const [, , ids, rows] of lines) {
      for (const rid of ids) {
        if (!seen.has(rid)) { seen.add(rid); raw.push(rows.get(rid)[pl.var]); }
      }
    }
    dom = units(raw);
  } else {
    const r = pl.renderer;
    src = r ? r.data_source : null;
    if (!src || !(pl.var in src.data)) return;
    dom = units(src.data[pl.var]);
  }
  if (kv) dom = units(kv);
  const fin = dom.filter((v) => !isNaN(v));
  // The cuts are counts.cuts (dash_r_cvar_cuts), generated from
  // _dash_r_cvar_cuts.
  const eff = fin.length ? dash_r_cvar_cuts(
    Math.min(...fin), Math.max(...fin), pl.cuts ? Array.from(pl.cuts) : null,
    (pl.nlevels !== null && pl.nlevels !== undefined) ? pl.nlevels : null,
    !!pl.minmax, !!pl.discrete) : [];
  const lo_v = fin.length ? Math.min(...fin) : null;
  const hi_v = fin.length ? Math.max(...fin) : null;
  const [labels, missing] = dash_cvar_bin_key(
    dom, eff, !!pl.discrete, !!pl.closed, lo_v, hi_v, pl.fmt, pl.dp,
    pl.vlabels);
  const bin = (vals) => vals.map((v) => {
    const i = dash_r_cvar_bin(v, eff, !!pl.discrete, lo_v, hi_v);
    return i < 0 ? null : labels[i];
  });
  const k = labels.length;
  const pal = (pl.pals || {})[String(k)] || [];
  if (k && pal.length !== k) return;
  dash_cvar_keycell_bins(pl, dom, eff, pal);
  if (src) {
    const d = Object.assign({}, src.data);
    d[pl.field] = bin(kv ? units(src.data[pl.var]) : dom);
    src.data = d;
  }
  const mappers = [pl.mapper].concat((pl.copies || []).map((c) => c.mapper));
  for (const m of mappers) {
    if (m) { m.factors = labels.slice(); m.palette = pal.slice(); }
  }
  for (const c of pl.copies || []) {
    const cs = c.source;
    if (!cs || !(pl.var in cs.data)) continue;
    const d = Object.assign({}, cs.data);
    d[c.field] = bin(units(cs.data[pl.var]));
    cs.data = d;
  }
  // A level line's colour columns (its own, and the ones its rows carry
  // from the layer's other ends) take the new bins.
  const binCols = new Set([pl.field].concat(
    (pl.copies || []).map((c) => c.field), lines.map((l) => l[0].field)));
  for (const [ln, cols, ids, rows] of lines) {
    const pool = ln.pool || [];
    if (k + 1 > pool.length) continue;
    const labs = bin(units(ids.map((rid) => rows.get(rid)[pl.var])));
    const lev = labs.map((lb) => lb === null ? -1 : labels.indexOf(lb));
    for (let j = 0; j <= k; j++) {
      const r = pool[j];
      const data = {};
      for (const c of cols) {
        data[c] = [];
        ids.forEach((rid, i) => {
          if (lev[i] === j - 1) {
            data[c].push(binCols.has(c) ? labs[i] : rows.get(rid)[c]);
          }
        });
      }
      r.data_source.data = data;
      const colour = j > 0 ? pal[j - 1] : ln.missing;
      if (colour !== null && colour !== undefined
          && r.glyph.line_color !== colour) {
        if (typeof r.glyph.setv === "function") r.glyph.setv({line_color: colour});
        else r.glyph.line_color = colour;
      }
    }
    const fig = ln.fig;
    if (fig) {
      const cur = fig.renderers || [];
      let at = cur.findIndex((x) => pool.includes(x));
      const rest = cur.filter((x) => !pool.includes(x));
      at = at < 0 ? rest.length : Math.min(at, rest.length);
      fig.renderers = rest.slice(0, at).concat(pool.slice(0, k + 1),
                                               rest.slice(at));
    }
  }
  for (const ks of pl.keys || []) {
    const items = ks.items || [];
    if (k > items.length) continue;
    const keep = items.slice(0, k);
    keep.forEach((it, j) => {
      // WP-42 CV-4: the plot legend writes a level in the variable's
      // format, or its value label under zlabel(, valuelabel).
      let lab = labels[j];
      if (pl.ptext && j < eff.length) {
        lab = dash_cvar_level_text(
          eff[j], (v) => dash_fmt_text(v, pl.ptext.fmt || "%9.0g", null,
                                       pl.dp || "period", null),
          pl.ptext.vl || {});
      }
      it.label = {value: lab};
      const rr = (it.renderers || [])[0];
      const g = rr ? rr.glyph : null;
      if (!g) return;
      for (const prop of ["fill_color", "line_color"]) {
        if (prop in g && g[prop] !== pal[j]) {
          if (typeof g.setv === "function") g.setv({[prop]: pal[j]});
          else g[prop] = pal[j];
        }
      }
    });
    const order = pl.desc ? keep.slice().reverse() : keep.slice();
    const miss = ks.miss || null;
    if (miss && missing) order.push(miss);
    if (ks.legend) ks.legend.items = order;
    const fig = ks.fig;
    if (!fig) continue;
    const first = (it) => (it && it.renderers ? it.renderers[0] : null);
    const swAll = items.concat(miss ? [miss] : []).map(first).filter((x) => x);
    const swKeep = keep.concat(miss && missing ? [miss] : []).map(first)
      .filter((x) => x);
    const cur = fig.renderers || [];
    // The swatches where the key's first one is, else after the anchor,
    // else last.
    const f0 = cur.findIndex((x) => swAll.includes(x));
    const rest = cur.filter((x) => !swAll.includes(x));
    let at;
    if (f0 >= 0) {
      at = cur.slice(0, f0).filter((x) => !swAll.includes(x)).length;
    } else {
      at = rest.indexOf(ks.anchor);
      at = at < 0 ? rest.length : at + 1;
    }
    fig.renderers = rest.slice(0, at).concat(swKeep, rest.slice(at));
  }
}
function dash_cvar_kept(pl, keep) {
  // The colour values of the plan's colour rows (pl.rows, the build's
  // domain, a row with a missing x or y included) whose identity the move
  // keeps: keep (a Set) when the caller holds it (the served app; false
  // when it holds none), else the identities the filters that apply to
  // the layer's source keep (its derived copy's or its graph source's
  // use); null without rows or kept identities, or outside a filter
  // callback.
  const rw = pl.rows;
  if (!rw || !rw.data || keep === false) return null;
  if (keep === null || keep === undefined) keep = dash_cvar_kept_ids(pl);
  if (keep === null) return null;
  const ids = rw.data.id || [], vs = rw.data.v || [];
  const out = [];
  for (let i = 0; i < ids.length; i++) if (keep.has(ids[i])) out.push(vs[i]);
  return out;
}
function dash_cvar_kept_ids(pl) {
  // The identities the move keeps under the filters that apply to the
  // plan's layer; null outside a filter callback.
  if (typeof dash_ids_for !== "function") return null;
  const cands = [];
  if (pl.renderer && pl.renderer.data_source) cands.push(pl.renderer.data_source);
  for (const s of pl.inputs || []) cands.push(s);
  for (const ln of pl.lines || []) for (const s of ln.inputs || []) cands.push(s);
  const ds = (typeof _dsrcs !== "undefined") ? _dsrcs : [];
  const gs = (typeof _srcs !== "undefined") ? _srcs : [];
  let use = null;
  for (const s of cands) {
    const di = ds.indexOf(s);
    if (di >= 0) { use = _derived_use[di]; break; }
    const gi = gs.indexOf(s);
    if (gi >= 0) { use = _graph_use[gi]; break; }
  }
  return dash_ids_for(use);
}
function dash_cvar_relevel(plans, keep) {
  // keep: the identities the move keeps, when the caller holds them (the
  // served app's _dash_cvar_relevel; false when it holds none); else the
  // page's filters give them.
  const none = (v) => v === null || v === undefined
    || (typeof v === "number" && isNaN(v));
  for (const pl of plans || []) {
    const kv = dash_cvar_kept(pl, keep);
    if (pl.kind === "steps") { dash_cvar_relevel_steps(pl, kv); continue; }
    if (pl.kind === "stepmap") { dash_cvar_relevel_stepmap(pl, kv); continue; }
    if (pl.kind === "bins") { dash_cvar_relevel_bins(pl, kv); continue; }
    const r = pl.renderer;
    const col = kv ? kv : (r && r.data_source && r.data_source.data)
      ? (r.data_source.data[pl.field] || []) : [];
    if (pl.kind === "range") {
      // A continuous key: the kept rows' range (a range of one value
      // widened by 1), as the build takes its rows'.
      let lo = Infinity, hi = -Infinity;
      for (const v of col) {
        const f = Number(v);
        if (v === null || v === undefined || !Number.isFinite(f)) continue;
        if (f < lo) lo = f;
        if (f > hi) hi = f;
      }
      const m = pl.mapper;
      if (!m || !(lo <= hi)) continue;
      dash_cvar_key_ticks(pl, lo, hi);
      if (lo === hi) hi = lo + 1;
      if (m.low !== lo) m.low = lo;
      if (m.high !== hi) m.high = hi;
      continue;
    }
    const present = new Set();
    let missing = false;
    for (const v of col) {
      if (none(v)) { missing = true; } else { present.add(String(v)); }
    }
    const levels = pl.levels || [];
    const kept = levels.filter((lv) => present.has(lv));
    const pal = (pl.pals || {})[String(kept.length)] || [];
    dash_cvar_keycell_levels(pl, kept, pal);
    const m = pl.mapper;
    if (m) {
      if (JSON.stringify(Array.from(m.factors || [])) !== JSON.stringify(kept))
        m.factors = kept;
      if (JSON.stringify(Array.from(m.palette || [])) !== JSON.stringify(pal))
        m.palette = pal;
    }
    for (const ks of pl.keys || []) {
      const items = ks.items || [];
      if (items.length !== levels.length) continue;
      const keep = kept.map((lv) => items[levels.indexOf(lv)]);
      keep.forEach((it, j) => {
        const rr = (it.renderers || [])[0];
        const g = rr ? rr.glyph : null;
        if (!g) return;
        for (const prop of ["fill_color", "line_color"]) {
          if (prop in g && g[prop] !== pal[j]) {
            if (typeof g.setv === "function") {
              g.setv({[prop]: pal[j]});
            } else { g[prop] = pal[j]; }
          }
        }
      });
      const order = pl.desc ? keep.slice().reverse() : keep.slice();
      const miss = ks.miss || null;
      if (miss && missing) order.push(miss);
      const lg = ks.legend;
      if (lg) lg.items = order;
      const fig = ks.fig;
      if (!fig) continue;
      const first = (it) => (it && it.renderers ? it.renderers[0] : null);
      const swAll = items.concat(miss ? [miss] : []).map(first)
        .filter((x) => x);
      const swKeep = keep.concat(miss && missing ? [miss] : []).map(first)
        .filter((x) => x);
      const rest = (fig.renderers || []).filter((x) => !swAll.includes(x));
      let at = rest.indexOf(ks.anchor);
      at = at < 0 ? rest.length : at + 1;
      fig.renderers = rest.slice(0, at).concat(swKeep, rest.slice(at));
    }
  }
}
"""


def _dash_has_colour_key(fig):
    """Whether by() panel *fig* carries a colour key: a ``ColorBar`` other
    than a panel label's box (``dash_by_label_box``) or the colorvar key
    ``Legend`` (``_COLORVAR_LEGEND_NAME``), the test ``_dash_by_keys``'
    ``colour_keys`` makes (WP-41 BY-3).  Never raises."""
    from bokeh.models import ColorBar, ContourColorBar, Legend
    if fig is None:
        return False
    for side in ("center", "left", "right", "above", "below"):
        for m in list(getattr(fig, side, None) or ()):
            name = getattr(m, "name", None)
            # WP-42 CV-8a: a contour's key is a colour key too.
            if (isinstance(m, (ColorBar, ContourColorBar))
                    and name != "dash_by_label_box") or (
                    isinstance(m, Legend) and name == _COLORVAR_LEGEND_NAME):
                return True
    return False


def _dash_memo_key(name, args, kwargs):
    """The estimator memo's key for ``name(*args, **kwargs)``: a blake2b
    over each numpy argument's dtype, shape and bytes and the ``repr`` of
    every scalar or None (WP-30 P1.31a).  None when an argument is of any
    other kind -- a frame or a list whose repr could be cut short -- and
    the call is then not memoised.  Threat: two inputs sharing a key."""
    import hashlib
    import numpy as _np
    h = hashlib.blake2b(digest_size=32)
    h.update(repr(name).encode("utf-8"))

    def _feed(v):
        if isinstance(v, _np.ndarray):
            if v.dtype.hasobject:
                return False
            a = _np.ascontiguousarray(v)
            h.update(b"\1A" + str(a.dtype).encode("ascii")
                     + repr(a.shape).encode("ascii"))
            h.update(a.tobytes())
            return True
        if v is None or isinstance(v, (bool, int, float, str, _np.generic)):
            h.update(b"\1S" + type(v).__name__.encode("ascii")
                     + repr(v).encode("utf-8"))
            return True
        if isinstance(v, tuple):
            h.update(b"\1T%d" % len(v))
            return all(_feed(x) for x in v)
        return False

    for v in args:
        if not _feed(v):
            return None
    for k in sorted(kwargs):
        h.update(b"\1K" + k.encode("utf-8"))
        if not _feed(kwargs[k]):
            return None
    return h.hexdigest()


#: WP-42 CV-3: the save button of a figure with a colour key cell -- the
#: key row as one PNG, named as the SaveTool's file (dash_save_stem,
#: _DASH_SAVE_STEM_JS, before the code).
_DASH_KEY_PNG_SAVE_JS = _DASH_SAVE_STEM_JS + r"""
const stem = dash_save_stem(name);
try {
  const view = Bokeh.index.find_one(grid);
  if (view == null) { return; }
  view.export("png").to_blob().then((blob) => {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = stem + ".png";
    a.style.display = "none";
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  });
} catch (e) {
  return;
}
"""


def _dash_kpi_keys(name, kpi_divs):
    """The ``kpi_divs`` keys one registered KPI owns: its own card, or none.

    A KPI is one card in both modes.  The saved renderer used to split one
    into per-panel cards ``name__by__0``, ``name__by__1``, ... and this
    found them by prefix -- a prefix a KPI named ``g2__by__0`` also
    matched, making graph g2 a card.  Neither can happen now.
    """
    return [name] if name in kpi_divs else []


def _dash_key_wrap(fig, graph_opts, fixed_w=None):
    """*fig* and its colour key cell (``fig._dash_key_cell``, WP-42 CV-3)
    as one renderable, the key where twoway draws it, inside the graph
    region: ``row(fig, cell)`` for a key at the right (``row(cell, fig)``
    at the left, a ``column`` above or below), tagged ``dash_key_row``;
    *fig* itself when it has no cell.  Once per figure (kept as
    ``fig._dash_key_row``).  scale() reaches the cell as it reached the
    figure, and its thickness is then re-estimated
    (``_dash_key_cell_extent``).  A fixed figure gives the cell its width
    (above or below its height), so the two fill the xsize()/ysize() box
    -- through ``_dash_frame_sizes`` again under aspectratio() -- and the
    cell takes the figure's other side; a stretched figure's cell follows
    its drawn size through ``_DASH_KEY_CELL_JS``.  The cell's frame
    borders start at the figure's estimated ones."""
    cell = getattr(fig, "_dash_key_cell", None)
    if cell is None:
        return fig
    done = getattr(fig, "_dash_key_row", None)
    if done is not None:
        return done
    from bokeh.layouts import column, row
    from bokeh.models import CustomJS
    side = getattr(cell, "_dash_key_place", None) \
        or getattr(cell, "_dash_key_side", "right")
    vert = side in ("right", "left")
    below = side == "below"
    _dash_apply_scale(cell, getattr(fig, "_dash_scale", None))
    nom = getattr(fig, "_dash_nominal_px", None)
    ring0 = getattr(cell, "_dash_key_ring0", None)
    _ring = getattr(cell, "_dash_key_ring", None)
    # The ring is a real since WP-43 LT-9 (_dash_ring_of_tag).
    if not ring0 and vert and isinstance(_ring, (int, float)) \
            and not isinstance(_ring, bool) and _ring < 3:
        # A ring inside the series legend's 3 on the legend's side
        # (scheme_key_readers: clegend(ring(2)) beside legend(pos(3))):
        # twoway draws the key between the plot and the legend.  A
        # transparent spacer of the key's width holds its place in the
        # figure's side panel, before the legend, and the cell is laid over
        # it (_DASH_KEY_CELL_JS, "inner").
        from bokeh.models import ColorBar, FixedTicker, Legend, \
            LinearColorMapper
        _panel = list(getattr(fig, side))
        _at = next((i for i, m in enumerate(_panel)
                    if isinstance(m, Legend) and m.visible
                    and getattr(m, "name", None) != _COLORVAR_LEGEND_NAME),
                   None)
        if _at is not None:
            _sp = ColorBar(
                color_mapper=LinearColorMapper(palette=["#ffffff"], low=0,
                                               high=1),
                ticker=FixedTicker(ticks=[]), title=None, width=1,
                padding=0, margin=0, scale_alpha=0.0, bar_line_alpha=0.0,
                border_line_alpha=0.0, background_fill_alpha=0.0,
                major_label_text_alpha=0.0, major_tick_line_alpha=0.0,
                minor_tick_line_alpha=0.0, name="dash_key_spacer")
            _panel.insert(_at, _sp)
            setattr(fig, side, _panel)
            cell._dash_key_spacer = _sp
            cell._dash_key_ring0 = ring0 = "inner"
    gapl = 0.0
    if nom and vert and ring0 in ("left", "right"):
        # Inside the plot region (P_bp_*): the figure keeps its width;
        # at the left the swatches sit K1's gap from the plot region's
        # edge, at the right the key's edge at the plot region's.
        unit = OptionTranslator.size_ref_of(fig) / 4.0 or 1.0
        mpx = min(float(nom[0]), float(nom[1])) / unit
        gapl = max(0.0, _DASH_KEY_GAP_PLOT * mpx
                   - float(cell._dash_key_band) / 2.0)
    if nom and (vert or below):
        # twoway's key geometry (colorvar_key_truth.json K1, of the
        # graph's smaller side): the plot region's edge to the swatches'
        # centre _DASH_KEY_GAP_PLOT, the axis to the title's centre
        # _DASH_KEY_GAP_TITLE; the swatches sit in the middle of the band
        # (its half the swatch-to-axis gap, 85.5 of 2880 at huge).
        unit = OptionTranslator.size_ref_of(fig) / 4.0 or 1.0
        mpx = min(float(nom[0]), float(nom[1])) / unit
        band = float(cell._dash_key_band)
        if below:
            # S3 batch 17: below the plot twoway draws the key's box as it
            # draws it at the right -- the swatches the same gap in from
            # its edge, the axis, its labels and its title -- centred under
            # the plot region (colorvar_window_truth.json s2_b: the
            # swatches at 1882.86, the box 1656.9 .. 2592.9 about the plot
            # region's centre, 2124.9): the gap is the cell's near border
            # and _DASH_KEY_CELL_JS centres the cell.
            cell._dash_key_near = int(getattr(cell, "_dash_key_near", 0)
                                      or 0) + max(0, int(round(
                                          _DASH_KEY_GAP_PLOT * mpx
                                          - band / 2.0)))
        elif not ring0 and side == "left" \
                and getattr(cell, "_dash_key_side", "right") == "right":
            # S3 batch 17: at the left twoway draws the key as at the right
            # -- the swatches the same gap in from the graph's margin, then
            # the axis, its labels and its title -- and the y axis's room
            # after it (colorvar_window_truth.json s2_l, st_l: the plot
            # region as wide as beside a key at the right): the gap is the
            # cell's outer border, the figure's left border the y axis's.
            cell._dash_key_outer_gap = True
            cell._dash_key_near = int(getattr(cell, "_dash_key_near", 0)
                                      or 0) + max(0, int(round(
                                          _DASH_KEY_GAP_PLOT * mpx
                                          - band / 2.0)))
        elif not ring0:
            setattr(fig, "min_border_" + side, max(0, int(round(
                _DASH_KEY_GAP_PLOT * mpx - band / 2.0))))
        elif ring0 == "inner":
            # The plot region to the swatches inside the cell.
            cell._dash_key_near = int(getattr(cell, "_dash_key_near", 0)
                                      or 0) + max(0, int(round(
                                          _DASH_KEY_GAP_PLOT * mpx
                                          - band / 2.0)))
        ax = cell._dash_key_axis
        lpx = (OptionTranslator.css_to_pt(ax.major_label_text_font_size)
               or 9.0) * 4.0 / 3.0
        _tl0 = getattr(cell, "_dash_key_title", None)
        tpx = (OptionTranslator.css_to_pt(
            _tl0.text_font_size if _tl0 is not None
            else ax.axis_label_text_font_size) or 10.0) * 4.0 / 3.0
        tl = getattr(cell, "_dash_key_title", None)
        # The title sits out by the scheme's axis title gap past K1's
        # (s2color's minuscule): K1_stcolor's title is stcolor's tiny less
        # minuscule further out, the rest of the key in place.
        _sch = getattr(fig, "_dash_scheme", None)
        _tg = getattr(_sch, "axis_title_gap_px", None)
        gap = _DASH_KEY_GAP_TITLE * mpx + (
            float(_tg) - _DASH_KEY_S2_TITLE_GAP_PX
            if isinstance(_tg, (int, float)) else 0.0)
        # ... and by what the widest tick label is wider than K1's one
        # digit (K_cont's "15,000": 484.4 units against K1's 227.1).
        gap += max(0.0, max((_dash_key_label_em(t) for t in dict(
            ax.major_label_overrides or {}).values()), default=0.0)
            - _dash_key_label_em("1")) * lpx
        if tl is not None:
            # In the band's px (its x range is its width): the axis to the
            # title's centre, K1's.
            tl.x = band + gap if cell._dash_key_side == "right" else -gap
            # The border holds the title and the key's own margin after
            # it (K1's, the graph margin apart, which the region box
            # draws in the scheme's size): the cell's frame stays the band.
            cell._dash_key_far = int(math.ceil(gap + max(
                tpx / 2.0 + 2, _DASH_KEY_GAP_END * mpx)))
        if not ring0 and vert \
                and not getattr(cell, "_dash_key_outer_gap", False):
            fig._dash_key_border = side
        if vert:
            _dash_key_suboptions(fig, cell, mpx, band, gap, tpx, ring0)
    ext = _dash_key_cell_extent(cell, cell._dash_key_band)
    far = max(0, ext - int(cell._dash_key_band),
              int(getattr(cell, "_dash_key_far", 0) or 0))
    if getattr(cell, "_dash_key_alt_right", None) is not None \
            and not getattr(cell, "_dash_key_ring0", None):
        # altaxis: the measured border (the title a Label, not counted
        # by the axis's own room), the figure's border the rest of P_alt's
        # plot-to-axis gap.
        far = int(cell._dash_key_far)
        fig.min_border_right = max(0, int(round(
            cell._dash_key_to_axis - far)))
    ext = int(cell._dash_key_band) + far + int(
        getattr(cell, "_dash_key_near", 0) or 0)
    # The cell is upright wherever it sits (G01): its thickness is its
    # width, its axis in the border on its axis side.
    cell.width = ext
    if getattr(cell, "_dash_key_spacer", None) is not None:
        cell._dash_key_spacer.width = int(ext)
    setattr(cell, "min_border_" + getattr(cell, "_dash_key_side", "right"),
            far)
    _near = int(getattr(cell, "_dash_key_near", 0) or 0)
    if _near:
        # The border on the swatches' side (altaxis, region()).
        setattr(cell, "min_border_" + ("right" if getattr(
            cell, "_dash_key_side", "right") == "left" else "left"), _near)
    if not vert:
        # Above or below the plot: an upright key, centred across the
        # graph (below, under the plot region).
        nom = getattr(fig, "_dash_nominal_px", None)
        gh = float(nom[1]) if nom else (
            float(fig.height) if isinstance(fig.height, (int, float))
            else 384.0)
        ax = cell._dash_key_axis
        lpx = (OptionTranslator.css_to_pt(ax.major_label_text_font_size)
               or 9.0) * 4.0 / 3.0
        if below:
            # S3 batch 17: twoway's key below is a box the plot region's
            # height between the x axis's room and the graph's margin, its
            # axis line _DASH_KEY_BELOW_INSET of the graph's smaller side
            # in from each end (_dash_key_below_fit; _DASH_KEY_CELL_JS
            # keeps it at every drawn size).
            unit = OptionTranslator.size_ref_of(fig) / 4.0 or 1.0
            cell._dash_key_below_inset = _DASH_KEY_BELOW_INSET * (
                min(float(nom[0]), float(nom[1])) if nom else gh) / unit
            if getattr(fig, "sizing_mode", None) == "fixed" \
                    and isinstance(fig.height, (int, float)):
                g_h = float(fig.height)
            else:
                _g = getattr(fig, "_dash_gmargin", None) or (0, 0, 0, 0)
                g_h = gh - (float(_g[2]) + float(_g[3])) / 100.0 * (
                    float(nom[0]) if nom else 0.0)
            _dash_key_below_fit(fig, cell, g_h)
            cell.align = "start"
        else:
            # Above: its axis line _DASH_KEY_BELOW_SHARE of the graph's
            # height (G01), its frame that over the axis's share of it and
            # half a label more each end.
            frame = _DASH_KEY_BELOW_SHARE * gh / (
                1.0 - 2.0 * _DASH_KEY_AXIS_INSET)
            cell.height = int(math.ceil(frame + 2 * (lpx / 2.0 + 2)))
            cell.align = "center"
    go = graph_opts or {}
    fixed = getattr(fig, "sizing_mode", None) == "fixed" \
        and isinstance(fig.width, (int, float)) \
        and isinstance(fig.height, (int, float))
    if fixed and not ring0:
        ar = _dash_frame_aspect(go)
        box = getattr(fig, "_dash_frame_box", None)
        if box and ar:
            e = getattr(fig, "_dash_frame_est", None)
            if isinstance(e, dict):
                fig.min_border_left, fig.min_border_right, \
                    fig.min_border_top, fig.min_border_bottom = (
                        int(round(e[k])) for k in ("left", "right",
                                                   "above", "below"))
            if vert:
                _dash_frame_sizes(fig, ar, go.get("aspectplacement", "")
                                  or "c", box[0] - cell.width, box[1])
            else:
                _dash_frame_sizes(fig, ar, go.get("aspectplacement", "")
                                  or "c", box[0], box[1] - cell.height)
        elif vert:
            fig.width = max(1, int(fig.width) - int(cell.width))
        else:
            fig.height = max(1, int(fig.height) - int(cell.height))
    try:
        est = _dash_frame_borders(fig)
    except (AttributeError, TypeError, ValueError):
        est = {}
    if vert:
        if isinstance(fig.height, (int, float)):
            cell.height = int(fig.height)
        cell.min_border_top = int(round(est.get("above", 0)))
        cell.min_border_bottom = int(round(est.get("below", 0)))
    elif not below:
        mb = int(math.ceil(lpx / 2.0 + 2))
        cell.min_border_top = cell.min_border_bottom = mb
    _reg = getattr(cell, "_dash_key_region", None) or {}
    cb = CustomJS(args={"fig": fig, "cell": cell, "vert": bool(vert),
                        "ar": 0.0, "ring0": ring0 or "",
                        "spacer": getattr(cell, "_dash_key_spacer", None),
                        "gapl": float(gapl), "wbase": float(cell.width),
                        "region": {k: v for k, v in _reg.items()
                                   if v is not None},
                        "kpx": getattr(cell, "_dash_key_px", None) or {},
                        "below": float(getattr(
                            cell, "_dash_key_below_inset", 0.0) or 0.0)
                        if below else 0.0,
                        "ai": float(_DASH_KEY_AXIS_INSET)},
                  code=_DASH_KEY_CELL_JS)
    _kpx = getattr(cell, "_dash_key_px", None)
    if _kpx:
        # A relevel's range (or the server's) is put back on the drawn
        # frame's px.
        _kpx["range"].js_on_change("start", cb)
        _kpx["range"].js_on_change("end", cb)
    if ring0:
        # Over the figure, outside the layout's flow, letting the pointer
        # through to the plot.
        cell.styles = {**dict(cell.styles or {}), "position": "absolute",
                       "top": "0px", "pointer-events": "none",
                       ("left" if ring0 == "inner" else ring0): "0px"}
    for prop in ("outer_width", "outer_height", "inner_width",
                 "inner_height"):
        fig.js_on_change(prop, cb)
    kids = {"right": (fig, cell), "left": (cell, fig),
            "above": (cell, fig), "below": (fig, cell)}[side]
    if ring0:
        # Over the figure: after it, so it is drawn on top.
        kids = (fig, cell)
    # BokehJS aligns the frames of plots in one row: _DASH_KEY_CELL_JS
    # aligns the cell to the figure instead.
    cell.frame_align = False
    if vert:
        # Nor does the figure take the cell's top and foot (D80 batch 15):
        # aligned, its frame held the borders _DASH_KEY_CELL_JS sets from
        # that frame, so they grew with a wider window and never shrank
        # (loaded at 1200 px and narrowed to 720, the plot region was 385
        # px tall where a page loaded at 720 draws 430; twoway's is one
        # share of the graph at every size, colorvar_window_truth.json).
        fig.frame_align = {"top": False, "bottom": False}
    elif below:
        # Nor its sides above a key below (S3 batch 17): aligned, the
        # figure's frame took the cell's far border at its right (113 px
        # at 720 px), where twoway's plot region keeps its width
        # (colorvar_window_truth.json s2_b, st_b).
        fig.frame_align = {"left": False, "right": False}
    mode = "fixed" if fixed else "stretch_width"
    wrap = (row if vert else column)(*kids, sizing_mode=mode)
    wrap.tags = list(wrap.tags or []) + ["dash_key_row"]
    if ring0:
        wrap.styles = {**dict(wrap.styles or {}), "position": "relative"}
    fig._dash_key_row = wrap
    return wrap


def _dash_key_scale_entries(cell):
    """The width scale's entries (D66, ``_DASH_WIDTH_SCALE_JS``) for a key
    cell's thickness -- its width (above or below its height) and the
    border its axis is drawn in -- so the cell grows with its text (WP-42
    CV-3)."""
    side = getattr(cell, "_dash_key_side", "right")
    border = "min_border_" + {"above": "top", "below": "bottom"}.get(side,
                                                                    side)
    out = []
    other = "min_border_right" if border == "min_border_left" \
        else "min_border_left"
    for prop in ("width", border, other):
        v = getattr(cell, prop, None)
        if isinstance(v, int) and not isinstance(v, bool):
            out.append([cell, prop, float(v), "int"])
    return out

def _dash_key_hold_shape(fig, cell, nominal_w):
    """Keep a stretched graph's shape with its key cell beside it (WP-42
    CV-3): the figure's height is no longer its aspect ratio's (a figure
    in a row is laid out at its own height) but the whole graph's --
    figure and cell -- at the figure's ratio *ar*, which
    ``_DASH_KEY_CELL_JS`` writes at every drawn width (``fig.height``,
    policy fixed); at the graph's nominal width *nominal_w* (px, what the
    graph margin leaves) it starts there.  Returns the figure's own
    nominal width (the graph's less the cell's, a key above or below the
    graph's), which the width scale (D66) reads it against."""
    done = getattr(fig, "_dash_key_shape", None)
    if done is not None:
        return done
    ar = getattr(fig, "aspect_ratio", None)
    if not isinstance(ar, (int, float)) or ar <= 0 or not nominal_w:
        return nominal_w
    w = float(nominal_w)
    h = w / float(ar)
    vert = (getattr(cell, "_dash_key_place", None)
            or getattr(cell, "_dash_key_side", "right")) in ("right", "left")
    fig._dash_key_ar = float(ar)
    fig.height_policy = "fixed"
    if vert:
        fw = max(1.0, w - float(cell.width or 0))
        fig.height = max(1, int(round(h)))
    elif getattr(cell, "_dash_key_place", None) == "below" \
            and getattr(cell, "_dash_key_below_inset", None) is not None:
        # S3 batch 17: the key below the plot region's height.
        fw = w
        fig.height = _dash_key_below_fit(fig, cell, h)
    else:
        fw = w
        fig.height = max(1, int(round(h - float(cell.height or 0))))
    fig._dash_key_shape = fw
    seen = set()
    for cbs in (getattr(fig, "js_property_callbacks", None) or {}).values():
        for cb in cbs:
            if getattr(cb, "code", None) == _DASH_KEY_CELL_JS \
                    and id(cb) not in seen:
                seen.add(id(cb))
                cb.args = dict(cb.args, ar=float(ar))
    return fw

def _dash_key_below_fit(fig, cell, graph_h):
    """Size a key cell below its figure as twoway draws a key below the
    plot (S3 batch 17; colorvar_window_truth.json s2_b, st_b): the key's
    box is the plot region's height, so of the graph's height *graph_h*
    (px, what its margin leaves) the plot region and the key take half of
    what the figure's borders leave (``_dash_frame_borders``'s estimate, at
    the reference side's unit); the cell's top and foot borders put its
    axis line ``cell._dash_key_below_inset`` (the model's px) in from the
    box's ends, its frame inset by ``_DASH_KEY_AXIS_INSET`` as beside the
    plot.  Sets the cell's height and borders; returns the figure's
    height."""
    unit = OptionTranslator.size_ref_of(fig) / 4.0 or 1.0
    try:
        est = _dash_frame_borders(fig)
    except (AttributeError, TypeError, ValueError):
        est = {}
    bf = unit * (float(est.get("above", 0) or 0)
                 + float(est.get("below", 0) or 0))
    g = float(graph_h)
    p = max(1, int(round((g - bf) / 2.0)))
    cell.height = p
    a = _DASH_KEY_AXIS_INSET
    ins = float(getattr(cell, "_dash_key_below_inset", 0.0) or 0.0) * unit
    b = max(0, int(round((ins - a * p) / (1.0 - 2.0 * a))))
    cell.min_border_top = cell.min_border_bottom = b
    return max(1, int(round(g - p)))


def _dash_cvar_relevel(plan, kept=None):
    """Level a colour layer again over the rows its source now holds, as
    twoway levels the rows it draws (BUGS.md "A colordiscrete key and its
    colours keep the build's levels after a filter move"; measured
    19oct2026: ``if rep78==3`` draws one level in the first colour, ``if
    rep78>=4`` the levels 4 and 5 in the first two, each by() panel its
    own, by()'s key the first panel's).  *plan* is the layer's
    ``_dash_cvar``: the build's levels in order, the palette of each count
    of levels, the mapper, and each key it draws -- its legend, one item a
    level, the missing entry and the plot whose renderers hold the items'
    swatches -- or, for a continuous or binned key, its ticks, cuts, level
    lines and key cell.  *kept* is the set of row identities the move
    keeps for the layer (:func:`_dash_cvar_kept_ids`): every kind then
    reads the colour values of the plan's colour rows it keeps (rows with
    a missing x or y included, as twoway counts them), else the rows its
    source holds.

    The rule is the page's own ``dash_cvar_relevel`` (ARCH-4 option B),
    run on the plan's models (:func:`_dash_js_on_models`); never raises."""
    try:
        _dash_js_on_models("dash_cvar_relevel", [plan],
                           False if kept is None else set(kept))
    except (DashJsError, TypeError, ValueError, KeyError, AttributeError):
        return


def _dash_key_levels_layout(kept, pos_of, numeric, fmt, dp="period",
                            zl=None):
    """A key of the layer's own levels (WP-42 CV-3): the page's
    ``dash_key_levels_layout``, ``(lo, hi, centres, positions, labels)``
    for the *kept* levels -- each at its value (*pos_of*, a level's text
    to its number) and the axis ticked by natscale #5 over them in *fmt*
    when *numeric*, with Stata's own ticks where the build has them (K1:
    rep78's 1..5 ticked 1 2 3 4 5; K2: foreign's 0 and 1 ticked 0 .2 .4
    .6 .8 1), a string's levels at 1..k labelled with their texts.  *zl*
    (WP-42 CV-15, ``_dash_key_zlabel``) is zlabel() on the key: its list
    (C24: zlabel(1 3 5) ticks 1 3 5) or #N, its own labels, and
    valuelabel (K7: Domestic and Foreign at 0 and 1)."""
    lo, hi, cs, pos, ovr = _dash_js_stata(
        None, "dash_key_levels_layout", list(kept), dict(pos_of),
        bool(numeric), fmt, dp, zl or {})
    pos = [float(p) for p in pos]
    # a JavaScript object lists integer keys first: the labels in tick order
    labels = {float(k): v for k, v in ovr.items()}
    ordered = {p: labels[p] for p in pos if p in labels}
    ordered.update(labels)
    return lo, hi, [float(c) for c in cs], pos, ordered


def _dash_key_zlabel(zopts, vlabels=None):
    """zlabel() and zscale() as the colour key cell draws them (WP-42
    CV-15): ``{"mode", "ticks", "count", "labels", "valuelabel",
    "vlabels", "reverse"}`` -- zlabel()'s list or #N, its labels (keyed as
    ``_dash_parse_axis_spec`` keys them), valuelabel with the variable's
    value labels *vlabels*, and zscale(reverse)."""
    zo = zopts or {}
    raw = str(zo.get("zlabel", "") or "").strip()
    sp = _dash_parse_axis_spec(raw) if raw else {"mode": "default"}
    sc = str(zo.get("zscale", "") or "").strip().lower()
    return {"mode": sp.get("mode") or "default",
            "ticks": [float(v) for v in sp.get("ticks") or []],
            "count": sp.get("count"),
            "labels": {str(k): str(v) for k, v in
                       (sp.get("labels") or {}).items()},
            "valuelabel": bool(sp.get("valuelabel")),
            "vlabels": {str(k): str(v) for k, v in (vlabels or {}).items()},
            "reverse": bool(re.search(r"\brev(e(r(s(e)?)?)?)?\b", sc))}

def _dash_key_zextras(zopts, fmt="%8.0gc", dp="period", kind=""):
    """ztick(), zmtick() and zmlabel() as the colour key cell draws them
    (WP-42 AX-12, colorvar_key_truth.json Z1b, Z2, Z3): ``{"zt": major
    ticks without labels, "zmt": minor ticks, "zml": {position: text}}``,
    each a numlist (``_dash_parse_axis_spec``), zmlabel()'s texts its own
    labels else the values in the key's format *fmt*; every value widens
    the axis (``_dash_key_ends``).  Each is placed where the key places its
    own ticks (``_dash_key_ticks``): a date key's (*kind*, Z_date) at the
    days' epoch milliseconds, its texts still the days in *fmt* (twoway's
    16,000)."""
    zo = zopts or {}

    def _vals(k):
        raw = str(zo.get(k, "") or "").strip()
        if not raw:
            return [], {}
        sp = _dash_parse_axis_spec(raw, minor=True)
        out = []
        for v in sp.get("ticks") or []:
            try:
                f = float(v)
            except (TypeError, ValueError):
                continue
            if math.isfinite(f):
                out.append(f)
        return out, dict(sp.get("labels") or {})

    def _at(vals):
        return [float(v) for v in
                _dash_key_ticks(vals, kind, fmt or "%8.0gc", dp=dp)[0]] \
            if vals else []

    zt, _l = _vals("ztick")
    zmt, _l = _vals("zmtick")
    zv, zl = _vals("zmlabel")
    zml = {}
    if zv:
        # The texts as the days or values (a date key's in *fmt*, not as
        # dates), at the key's positions.
        _p, ovr = _dash_key_ticks(zv, "", fmt or "%8.0gc", labels=zl, dp=dp)
        pos = _at(zv)
        txt = [ovr[k] for k in sorted(ovr)]
        zml = {float(p_): str(t) for p_, t in zip(pos, txt)}
    return {"zt": sorted(set(_at(zt))), "zmt": sorted(set(_at(zmt))),
            "zml": zml}


def _dash_key_zx_ends(zx):
    """Every value of *zx* (``_dash_key_zextras``), which the axis reaches."""
    zx = zx or {}
    return [float(v) for v in list(zx.get("zt") or [])
            + list(zx.get("zmt") or []) + list((zx.get("zml") or {}).keys())]


def _dash_key_bins_layout(dom, eff, discrete, fmt, dp="period"):
    """A binned key (WP-42 CV-3): ``(lo, hi, centres, positions,
    labels)`` over the domain *dom* (Stata units) cut at *eff*: the axis
    from the domain's minimum to its maximum, ticked and labelled at the
    cuts in *fmt*; under colordiscrete each cut a level at its value (K8:
    colorcuts(3 4) keyed at 3 and 4 on a 1..5 axis), else the levels
    between the cuts (K3, K4: colorcuts(2 4) centred at 1.5, 3 and 4.5).
    No level and no tick without a finite value or a cut."""
    fin = []
    for v in dom if dom is not None else ():
        try:
            fin.append(float(v))
        except (TypeError, ValueError):
            continue
    r = _dash_js("dash_key_bins_layout", fin, [float(c) for c in eff or []],
                 bool(discrete), fmt or "%8.0gc", dp)
    return r[0], r[1], r[2], r[3], {p: r[4][_dash_js_key(p)] for p in r[3]}


#: The lines a continuous colorvar() line keeps for its levels after a
#: move: natscale #5 gives at most 6 cuts, so 7 levels, and the missing one.
_DASH_CVAR_LINE_POOL = 8


def _dash_cvar_tick_spec(zopts, kind, minmax):
    """How a continuous colour key is ticked after a filter move (BUGS.md
    "A colour key ticked by zlabel() or a date, and a zscale(log) line,
    keep the build's ticks or levels after a filter move"): ``{"mode":
    "auto"}`` (natscale #5, the minimum and maximum too under
    colorvarminmax), ``"count"`` (zlabel(#N): natscale #N with its listed
    values), ``"minmax"`` (zlabel(minmax)), each with zlabel()'s own
    labels and the variable's date *kind*; None for ticks that do not move
    (a zlabel() list or rule, or none)."""
    raw = str((zopts or {}).get("zlabel", "") or "").strip()
    spec = _dash_parse_axis_spec(raw) if raw else {"mode": "default"}
    mode = spec.get("mode") or "default"
    labels = {str(k): str(v) for k, v in (spec.get("labels") or {}).items()}
    if mode == "count" and spec.get("count"):
        try:
            n = int(spec["count"])
        except (TypeError, ValueError):
            return None
        return {"mode": "count", "n": n,
                "extra": [float(t) for t in spec.get("ticks") or []],
                "labels": labels, "kind": kind or ""}
    if mode == "minmax":
        return {"mode": "minmax", "labels": labels, "kind": kind or ""}
    if mode in ("explicit", "none"):
        return None
    return {"mode": "auto", "minmax": bool(minmax), "labels": labels,
            "kind": kind or ""}


def _dash_cvar_bar_palette(colours, cuts, step, zrange=None, nb=None):
    """WP-42 CV-8: ``(palette, low, high)`` of a stepped key's bar: the
    level colours over twoway's axis range, cuts[0] - step .. cuts[-1] +
    step; a zscale(range()) end beyond it (*zrange*, ``[low or None,
    high or None]``) moves that end out, and the bar is then drawn in
    *nb* equal bins (``_DASH_LOG_STEP_BINS`` when not given), each in the
    level of its centre (a centre on a cut in the level below), so the end
    levels stretch to it: the page's ``dash_cvar_bar_palette``, which its
    ``dash_cvar_step_bar`` calls after a move (ARCH-4 option B)."""
    zr = (list(zrange) + [None, None])[:2] if zrange else [None, None]
    pal, blo, bhi = _dash_js(
        "dash_cvar_bar_palette", list(colours),
        np.asarray(cuts, dtype=float), float(step),
        [None if z is None else float(z) for z in zr],
        int(nb or _DASH_LOG_STEP_BINS))
    return list(pal), float(blo), float(bhi)


def _dash_cvar_drop_nonpositive_ticks(cbar):
    """A log colour key's bar keeps only its positive ticks (and their
    labels), as twoway's log key axis draws (WP-42 CV-8): the page's own
    ``dash_cvar_drop_nonpositive_ticks`` (ARCH-4 option B), run on the
    bar (:func:`_dash_js_on_models`); never raises."""
    try:
        _dash_js_on_models("dash_cvar_drop_nonpositive_ticks", cbar)
    except (DashJsError, TypeError, ValueError, KeyError, AttributeError):
        return


def _dash_cvar_bins_layer(renderers):
    """Make one layer's colorlevels()/colorcuts() relevel plan from the
    bins records ``_apply_colorvar`` left on its *renderers* (BUGS.md
    "colorlevels() and colorcuts() keep the build's bins after a filter
    move").  The keyed record is the plan; every other binned renderer of
    the layer is a copy binned with it (rconnected's second end, a second
    glyph over its own source), and each line's level lines
    (``_colorvar_bins_lines``) are split again in its bins.  The cuts are
    taken over the keyed record's colour rows (``rows``, after a move the
    kept ones) when it carries them, else over the keyed renderer's source
    when it is drawn, else over the rows of the layer's lines (a line's key
    is on a probe).  The plan goes on the keyed renderer as ``_dash_cvar``
    (on the first level line when the key is a line's), and only when the
    layer's rows can be read: a renderer drawn through a view whose record
    carries no colour rows, or one over a binned source coloured by a
    column no record holds, leaves the layer its build's bins.  Each by()
    panel's layer is its own, cut over the panel's rows, as twoway cuts
    them.  Never raises."""
    try:
        rends = [r for r in renderers if not _dash_is_swatch(r)]
        recs, lines = [], []
        for r in rends:
            rec = getattr(r, "_dash_cvar_bins", None)
            if isinstance(rec, dict) and all(rec is not x for x in recs):
                recs.append(rec)
            ln = getattr(r, "_dash_cvar_lines", None)
            if isinstance(ln, dict):
                lines.append(ln)
        drawn = [x for x in recs if any(x["renderer"] is r for r in rends)]
        keyed = next((x for x in drawn if x.get("keys")), None)
        if keyed is None:
            keyed = next((ln["rec"] for ln in lines
                          if ln["rec"].get("keys")), None)
        if keyed is None:
            return
        # A layer drawn through a view (its own if/in, a linked graph's
        # rows) is cut over its colour rows (``rows``), which the view's
        # source does not hold alone; without them it keeps its build's.
        for x in drawn:
            f = getattr(getattr(x["renderer"], "view", None), "filter", None)
            if f is not None and type(f).__name__ != "AllIndices" \
                    and keyed.get("rows") is None:
                return
        covered = {(id(x["source"]), x["field"]) for x in drawn}
        srcs = {id(x["source"]) for x in drawn}
        for r in rends:
            g = getattr(r, "glyph", None)
            if id(getattr(r, "data_source", None)) not in srcs or g is None:
                continue
            for prop in ("fill_color", "line_color"):
                v = getattr(g, prop, None) if prop in g.properties() else None
                fld = getattr(v, "field", None)
                if fld is None and isinstance(v, dict):
                    fld = v.get("field")
                if isinstance(fld, str) and fld.startswith(_DASH_CVAR_PREFIX) \
                        and (id(r.data_source), fld) not in covered:
                    return
        on_fig = any(keyed["renderer"] is r for r in rends)
        host = keyed["renderer"] if on_fig else lines[0]["pool"][0]
        plan = {k: v for k, v in keyed.items() if k != "source"}
        plan["renderer"] = host
        plan["dom"] = "source" if on_fig else "lines"
        if not on_fig:
            plan["keys"] = [dict(ks, anchor=None) for ks in plan["keys"]]
        plan["copies"] = [{"source": x["source"], "field": x["field"],
                           "mapper": x["mapper"]}
                          for x in drawn if x is not keyed]
        plan["lines"] = [{k: v for k, v in ln.items() if k != "rec"}
                         for ln in lines]
        host._dash_cvar = plan
    except (KeyError, IndexError, AttributeError, TypeError):
        return


def _dash_cvar_plans(models):
    """The relevel plans (``_dash_cvar``) of every renderer among *models*
    and the models they reach, once each."""
    out, seen = [], set()
    for root in models or ():
        refs = _dash_refs(root) if hasattr(root, "references") else [root]
        for m in refs:
            p = getattr(m, "_dash_cvar", None)
            if isinstance(p, dict) and id(m) not in seen:
                seen.add(id(m))
                out.append(p)
    return out


def _dash_colorvar_domain(columns, options, mask=None, where=""):
    """The colour rows of a colorvar() layer: the values its key is drawn
    from (WP-29 P0.16).

    twoway draws a colorvar() key from the observations the plot draws --
    its own if/in, the graph's if/in and, under by(), its panel -- and
    counts an observation whose y or x is missing (measured in StataNow
    19.5, test/fixtures/colorvar_qualifier_truth.json).  The saved page
    passes the layer's source columns and the view's row mask; the served
    app passes the layer's frame before any missing x or y is dropped.

    A numeric or date column is read through ``_dash_float_values`` on the
    column object itself (a served date column is datetime64, which a list
    of Timestamps would refuse), so a date comes back in epoch
    milliseconds.  A column that cannot be read as numbers (a string
    variable) comes back as a list.

    Args:
        columns: A DataFrame or a ColumnDataSource ``.data`` dict.
        options: The layer's options; ``colorvar`` names the variable.
        mask:    A boolean flag per row, or None for every row.
        where:   Names the layer in the one warning this can give.

    Returns:
        A float array or a list, or None when there is no colorvar, its
        name is not a Stata name, the column is absent, or *mask* does not
        align with it (that case warns: the key is then drawn from every
        row).
    """
    var = str((options or {}).get("colorvar", "") or "").strip()
    if not var or not _dash_is_stata_name(var):
        return None
    try:
        col = columns[var]
    except (KeyError, TypeError, IndexError):
        return None
    sel = None
    if mask is not None:
        sel = np.asarray(mask, dtype=bool)
        if sel.shape != (len(col),):
            warnings.warn(
                f"dash: {where or 'a layer'}: its colour key could not be "
                f"restricted to its observations ({sel.size} flags for "
                f"{len(col)} rows); the key is drawn from every row.",
                UserWarning, stacklevel=2)
            return None
    try:
        vals = _dash_float_values(col)
    except (ValueError, TypeError):
        vals = col.tolist() if hasattr(col, "tolist") else list(col)
        if sel is None:
            return vals
        return [v for v, keep in zip(vals, sel) if keep]
    return vals if sel is None else vals[sel]


def _dash_colorvar_domain_ids(columns, mask=None):
    """The identities of a colorvar() layer's colour rows, in the order
    :func:`_dash_colorvar_domain` gives their values (BUGS.md "After a
    filter move a colour key leaves out the kept rows whose x or y is
    missing"): a DataFrame's row labels (the served app's identity), else
    a source's ``__dash_row__`` (the saved page's), else its ``index``;
    restricted to *mask*.  None when *columns* carries none or *mask* does
    not align."""
    try:
        if hasattr(columns, "index") and hasattr(columns, "columns"):
            ids = list(columns.index)
        elif _ROW_ID_COLUMN in columns:
            ids = list(columns[_ROW_ID_COLUMN])
        elif "index" in columns:
            ids = list(columns["index"])
        else:
            return None
    except (KeyError, TypeError, AttributeError):
        return None
    if mask is None:
        return ids
    sel = np.asarray(mask, dtype=bool)
    if sel.shape != (len(ids),):
        return None
    return [i for i, keep in zip(ids, sel) if keep]


def _dash_cvar_kept_ids(plan, masks, frame):
    """The served app's kept identities for *plan*: the row labels of
    *frame* its graph's mask (``plan["graph"]`` in *masks*) keeps, or None
    when the plan names no graph the move masks."""
    g = plan.get("graph") if isinstance(plan, dict) else None
    try:
        m = masks.get(g) if g is not None else None
        if m is None:
            return None
        return set(frame.index[np.asarray(m, dtype=bool)])
    except (AttributeError, TypeError, ValueError, IndexError):
        return None


def _dash_colorvar_field(data, varname):
    """A name for a colorvar() layer's colour bins that no column holds
    (WP-29 P0.16).

    The first ``f"{_DASH_CVAR_PREFIX}{k}_{varname}"`` for k = 1, 2, ...
    that is not a key of *data*, so two colorvar layers on one source each
    keep their own bins, and no user variable can be overwritten: the
    loader refuses a variable under the reserved ``__dash`` prefix.

    Returns None when *varname* is not a Stata name.
    """
    if not _dash_is_stata_name(varname):
        return None
    keys = set(data.keys()) if hasattr(data, "keys") else set(data)
    for k in range(1, len(keys) + 2):
        name = f"{_DASH_CVAR_PREFIX}{k}_{varname}"
        if name not in keys:
            return name
    return None


#: The colour rules twoway's colorrule() names (style/zyx2rule-*.style);
#: any other name is "named style ... not found in class zyx2rule", r(198)
#: (WP-31 C8b, colorvar_options_truth.json R02, D04e: names are
#: case-sensitive).
_DASH_COLORRULES = ("hue", "chue", "phue", "intensity", "linear",
                    "revlinear")

#: The default colour rule, start and end of each scheme dash ships whose
#: scheme file says otherwise than s2color's `zyx2rule contour hue',
#: `color contour_begin blue', `color contour_end red' (WP-31 C8b; read
#: from Stata's scheme files and their #include chains, and proved by the
#: colours each draws: colorvar_options_truth.json schemes).
_DASH_ZYX2_SCHEME_RULES = {
    "economist": ("intensity", "#bfa19c", "#3e647d"),
    **{s: ("intensity", "#f0f0f0", "#000000")
       for s in ("s1mono", "s1manual", "s2mono", "s2manual", "s2gmanual",
                 "sj", "stmono1", "stmono2", "stsj")},
}


def _dash_colorrule_parse(text):
    """``(rule, opacity, intensity)`` of a colorrule() value, read as
    twoway_yxview_parse.class:342-395 reads it (WP-31 C8b).

    ``crule [%# [*#]]``, either order: the text before the first ``%`` or
    ``*`` is the rule (None when there is none), ``%#`` the opacity
    (0-100) and ``*#`` the intensity.  As twoway: an intensity or an
    alone that is not a number, or an intensity that is not one beside an
    opacity, is ignored (``hue %50 *x`` draws plain hue, R02c); an
    intensity beside an opacity that is not a number is "invalid
    colorrule specification" -- ValueError.  The
    rule's NAME is not judged here (dash.ado refuses an unknown one).
    """
    t = str(text or "").strip()
    if not t:
        return (None, None, None)
    cut = min([i for i in (t.find("%"), t.find("*")) if i >= 0],
              default=-1)
    if cut < 0:
        return (t, None, None)
    rule = t[:cut].strip() or None
    rest = t[cut:]
    op, num = rest[0], rest[1:]
    opac = inten = None

    def _num(s):
        try:
            v = float(s.strip())
        except ValueError:
            return None
        return v if math.isfinite(v) else None

    whole = _num(num)
    if whole is not None:
        if op == "*":
            inten = whole
        else:
            opac = whole
        return (rule, opac, inten)
    other = "%" if op == "*" else "*"
    if other not in num:
        return (rule, None, None)
    first, second = num.split(other, 1)
    if op == "*":
        inten, opac = _num(first), _num(second)
    else:
        opac, inten = _num(first), _num(second)
    # twoway confirms the intensity first: not a number, both ignored;
    # a number beside an opacity that is not one, refused.
    if inten is None:
        return (rule, None, None)
    if opac is None:
        raise ValueError("invalid colorrule specification")
    return (rule, opac, inten)


def _dash_colour_intensity(rgb, f):
    """Stata's colour intensity ``*f`` of an ``(r, g, b)``: below 1 toward
    white (``255 - f (255 - c)``), above 1 toward black (``c / f``),
    rounded half up -- measured on twoway's level colours (D06, D09)."""
    if f <= 1:
        return tuple(int(255 - f * (255 - c) + 0.5) for c in rgb)
    return tuple(int(c / f + 0.5) for c in rgb)


def _dash_colorrule_palette(rule, start, end, k, intensity=None,
                            scheme_p=(), sv=None):
    """The *k* colours twoway's colorrule() makes from *start* to *end*
    (``#rrggbb``), lowest level first (WP-31 C8b, D-17a).

    Step i of k is ``t = i / (k - 1)``.  ``hue`` interpolates the HSV
    hue of start to that of end at full saturation and value (a grey's
    hue is 0); ``chue`` the same always upward round the wheel (end + 360
    when end <= start); ``linear`` the RGB, ``revlinear`` the RGB from end
    to start; ``intensity`` is end at intensity ``(i + 1) / k``, start
    ignored; ``phue`` is *scheme_p*'s i-th colour, then hue's.  A hue
    keeps the scheme's begin shade's saturation and value, *sv* (WP-31
    C8c; zyx2style.class: each level is the begin shade with its hue set),
    full when None.  *intensity*
    (a colorrule() ``*#``) then applies to every colour.  Matched to
    twoway's SVG within 1/255 a channel for every rule
    (colorvar_options_truth.json D01-D09); any other rule is hue.
    """
    import colorsys

    def _hx(c):
        c = str(c or "").lstrip("#")
        return tuple(int(c[j:j + 2], 16) for j in (0, 2, 4)) \
            if re.fullmatch(r"[0-9A-Fa-f]{6}", c) else (0, 0, 0)

    s, e = _hx(start), _hx(end)
    hs = colorsys.rgb_to_hsv(*[c / 255.0 for c in s])[0] * 360.0
    he = colorsys.rgb_to_hsv(*[c / 255.0 for c in e])[0] * 360.0
    if rule == "chue" and he <= hs:
        he += 360.0
    pal = list(scheme_p or ())
    out = []
    k = max(int(k), 1)
    for i in range(k):
        t = i / (k - 1) if k > 1 else 0.0
        if rule == "phue" and i < len(pal):
            rgb = _hx(pal[i])
        elif rule == "linear":
            rgb = tuple(int(a + t * (b - a) + 0.5) for a, b in zip(s, e))
        elif rule == "revlinear":
            rgb = tuple(int(b + t * (a - b) + 0.5) for a, b in zip(s, e))
        elif rule == "intensity":
            rgb = _dash_colour_intensity(e, (i + 1) / k)
        else:
            h = (hs + t * (he - hs)) % 360.0
            _s, _v = sv if sv is not None else (1.0, 1.0)
            rgb = tuple(int(255 * x + 1e-9)
                        for x in colorsys.hsv_to_rgb(h / 360.0, _s, _v))
        if intensity is not None and intensity >= 0:
            rgb = _dash_colour_intensity(rgb, intensity)
        out.append("#%02x%02x%02x" % tuple(max(0, min(255, c))
                                           for c in rgb))
    return out


def _dash_colorrule_default(scheme):
    """``(rule, start, end)`` a colorvar() key takes under *scheme* (a
    SchemeParser) with no colorrule(), colorstart() or colorend(): the
    measured table for the schemes dash ships, s2color's hue from blue to
    red otherwise (WP-31 C8b)."""
    name = str(getattr(scheme, "name", "") or "")
    if name in _DASH_ZYX2_SCHEME_RULES:
        return _DASH_ZYX2_SCHEME_RULES[name]
    raw = str((getattr(scheme, "_props", None) or {}).get(
        "@stata zyx2default", "") or "").split("|")
    if len(raw) == 3 and raw[0] in _DASH_COLORRULES and all(
            re.fullmatch(r"#[0-9a-f]{6}", c) for c in raw[1:]):
        return (raw[0], raw[1], raw[2])
    return ("hue", "#0000ff", "#ff0000")


def _dash_colorrule_sv(scheme):
    """``(saturation, value)`` of *scheme*'s colorvar() begin colour, which
    a hue rule keeps (WP-31 C8c, zyx2style.class ``hue``)."""
    import colorsys
    c = _dash_colorrule_default(scheme)[1].lstrip("#")
    r, g, b = (int(c[j:j + 2], 16) / 255.0 for j in (0, 2, 4))
    _h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return (round(s, 6), round(v, 6))


def _dash_zyx2_derive(scheme):
    """``"rule|begin|end"`` of a scheme dash does not ship (WP-31 C8c): the
    measured default of the last shipped scheme it includes (s2color's
    hue from blue to red when none), each part replaced by what the scheme
    declares -- ``zyx2rule contour``, the colour of ``shadestyle
    contour_begin`` / ``contour_end`` (its style file's ``set color``, the
    scheme's ``color contour_begin`` / ``contour_end``) -- with dash's
    keys first, then Stata's own (``@stata``).  "" when nothing is
    declared.  Never raises."""
    try:
        props = getattr(scheme, "_props", None) or {}

        def get(k):
            v = props.get(k, "") or props.get("@stata " + k, "")
            return str(v or "").strip().strip('"').strip()

        inc = [n for n in (scheme.__dict__.get("_included_shipped") or [])
               if n in _DASH_ZYX2_SCHEME_RULES or n in SchemeParser._BUILTIN_NAMES]
        base = _DASH_ZYX2_SCHEME_RULES.get(inc[-1] if inc else "",
                                           ("hue", "#0000ff", "#ff0000"))
        rule = get("zyx2rule contour")
        rule = rule if rule in _DASH_COLORRULES else base[0]

        def colour(which, dflt):
            name = get(f"shadestyle contour_{which}") or f"contour_{which}"
            tok = ""
            rows = scheme._style_rows("shadestyle", name) \
                if scheme._style_name_ok("shadestyle", name) else None
            for attr, kind, val in rows or ():
                if attr == "color":
                    tok = get("color " + val) if kind == "scheme" else val
                    break
            tok = tok or get(f"color contour_{which}")
            if not tok:
                return dflt
            hx, _a = scheme._style_raw_colour(tok)
            return hx.lower() if isinstance(hx, str) else dflt

        out = (rule, colour("begin", base[1]), colour("end", base[2]))
        return "|".join(out) if out != ("hue", "#0000ff", "#ff0000") else ""
    except Exception:   # noqa: BLE001 -- a default, never a failure
        return ""


#: WP-42 CV-3: the swatch twoway keys each plot type's colour levels with
#: (measured, colorvar_key_truth.json S_<type>: a filled circle, a square,
#: a horizontal line, a circle on a line, or none for an area).
_DASH_KEY_SWATCH_KIND = {
    "scatter": "marker", "connected": "marker+line", "line": "line",
    "area": "none", "bar": "rect", "spike": "rect", "dropline": "marker",
    "dot": "marker", "rarea": "none", "rbar": "rect", "rspike": "rect",
    "rcap": "marker", "rcapsym": "marker", "rscatter": "marker",
    "rline": "line", "rconnected": "marker+line", "pcspike": "rect",
    "pccapsym": "marker", "pcarrow": "rect", "pcbarrow": "rect",
    "pcscatter": "marker", "tsline": "line", "tsrline": "line",
}

#: WP-42 CV-3: the share of the plot region's height twoway leaves at each
#: end of the colour key's z axis (colorvar_key_truth.json K1: the axis
#: from 236.12 to 2353.80 of a plot region from 100.86 to 2489.19).
_DASH_KEY_AXIS_INSET = 135.3 / 2388.33

#: WP-42 CV-3: a turned title's SVG x is its baseline; its letters' middle
#: is this share of its size inside it (twoway's stcolor key title in the
#: 1100-px export of K1_stcolor: baseline 1043.8 px, letters 1028 to 1043
#: at a 22.9-px size).
_DASH_KEY_TITLE_INK = 0.37

#: WP-42 CV-3: the key's place beside the plot, of the graph's smaller side
#: (colorvar_key_truth.json K1, a 2880-unit side): the plot region's right
#: edge to the swatches' centre (3401.27 - 3180.37) and the z axis to the
#: title's centre (3713.87 - 3486.78).
_DASH_KEY_GAP_PLOT = (3401.27 - 3180.37) / 2880.0
_DASH_KEY_GAP_TITLE = (3713.87 - _DASH_KEY_TITLE_INK * 99.99 - 3486.78) / 2880.0
#: s2color's gsize axis_title_gap (minuscule) in the 4-inch model's px:
#: the gap K1's title gap holds.
_DASH_KEY_S2_TITLE_GAP_PX = 1.333248
#: ... and the title's centre to the key's edge: to the graph's right edge
#: (3960 - 3713.87, from the title's baseline) less s2color's graph margin
#: there (2.5454% of the 3960-unit width, the margin dash's region box
#: draws for s2color).
_DASH_KEY_GAP_END = (3960.0 - 3713.87 + _DASH_KEY_TITLE_INK * 99.99
                     - 0.025454545 * 3960.0) / 2880.0

#: WP-42 CV-15: clegend()'s sub-options on the key, of the graph's
#: 2880-unit smaller side (colorvar_key_truth.json): altaxis (P_alt) puts
#: the axis 372.37 past the plot region, the title's letters' middle
#: 147.13 + 0.37 x 99.99 before it, the band after it to the graph's
#: inner edge (3859.2 - 3552.74); region() (P_reg) is the key's box 34.53
#: in from the plot region and the graph's inner edge; bmargin() (P_bm,
#: large) moves the axis line's ends in by the margin less clegend's own
#: small box margin (1.2), and the axis 31.56 and the swatches' band 88.8
#: across by large's 6.8 (one probe's ratios); subtitle() (P_sub) takes
#: 144.55 above the line, its baseline 50.27 over it, centred on the box;
#: note() and caption() 248.99 below, their baselines 73.1 and 128.63
#: apart, 152.59 past the plot region.
_DASH_KEY_ALT_PLOT_AXIS = (3552.74 - 3180.37) / 2880.0
_DASH_KEY_ALT_AXIS_TITLE = (3552.74 - 3405.61 + 0.37 * 99.99) / 2880.0
_DASH_KEY_ALT_END = (3859.2 - 3552.74) / 2880.0
_DASH_KEY_BOX_INSET = 34.53 / 2880.0
_DASH_KEY_BOX_MARGIN_RS = 1.2
_DASH_KEY_BM_AXIS = 31.56 / 195.9
_DASH_KEY_BM_BAND = (85.51 - 3.34) / 195.9
_DASH_KEY_SUB_TOP = 144.55 / 2880.0
_DASH_KEY_SUB_BASE = 50.27 / 2880.0
_DASH_KEY_NOTE_BOTTOM = 248.99 / 2880.0
_DASH_KEY_NOTE_BASE = 73.1 / 2880.0
_DASH_KEY_NOTE_STEP = 128.63 / 2880.0
_DASH_KEY_NOTE_X = 152.59 / 2880.0
_DASH_KEY_BOX_W = (3859.2 - 3180.37) / 2880
#: WP-42 LT-12 (colorvar_key_truth.json P_ti, P_tbx; C_ti, C_cbx alike):
#: clegend(title()) shortens the axis line at its top by _DASH_KEY_TITLE_TOP
#: and sits its baseline _DASH_KEY_TITLE_BASE above the line's top; its box
#: pads the text by _DASH_KEY_TITLE_PAD each side (197.13 about a Z of
#: 110.01, taken at 0.6 of its size) and is outlined
#: _DASH_KEY_TITLE_LINE thick (the outline 2.88 inside the fill).
_DASH_KEY_TITLE_TOP = (472.86 - 236.12) / 2880
#: WP-42 AX-12 (Z2): zmlabel()'s text is 0.6 of the labels' size (60.02 of
#: 99.99) and stands 81.92 of a 99.99 label out from the axis.
_DASH_KEY_ZML_SIZE = 60.02 / 99.99
_DASH_KEY_ZML_OUT = (3321.57 - 3239.65) / 99.99
_DASH_KEY_TITLE_BASE = (472.86 - 376.43) / 2880
_DASH_KEY_TITLE_PAD = (197.13 - 0.6 * 110.01) / 2.0 / 2880
_DASH_KEY_TITLE_LINE = 5.76 / 2880
#: The box's widest (P_tbx2 "Price in dollars", P_tbx3 "WWW": 408 alike;
#: P_tbx4 "iii" 206.42, the text's width and the pads).
_DASH_KEY_TITLE_BOX_MAX = 408.0 / 2880.0

#: WP-42 CV-3: an upright key above the plot runs its axis line this share
#: of the graph's height (colorvar_options_truth.json G01,
#: ``clegend(position(6) height(20))``: levels 1 to 5 from 2573.47 to
#: 2151.84 of a 2880-unit graph).
_DASH_KEY_BELOW_SHARE = (2573.47 - 2151.84) / 2880.0
#: S3 batch 17: a key below the plot is a box the plot region's height, its
#: axis line this share of the graph's smaller side in from each end
#: (colorvar_window_truth.json s2_b: the box 1585 .. 2779.18, the line
#: 1720.3 .. 2643.88 of a 2880-unit side; st_b 152.3 of 3240 alike).
_DASH_KEY_BELOW_INSET = 135.3 / 2880.0

#: WP-42 CV-3: the orientation that reads upward for a right-hand axis's
#: title (measured 03nov2026 in headless Chrome, Bokeh's SVG backend:
#: pi/2 draws the title through matrix(0, -1, 1, 0, ..), a -90 degree
#: turn, which reads bottom to top as twoway's key title does; -pi/2 and
#: "parallel" draw matrix(0, 1, -1, 0, ..), reading top to bottom).
_DASH_KEY_TITLE_UP = math.pi / 2

#: WP-42 CV-3: the swatch sizes, px at 96 an inch (K1, T1, T_line on a
#: 5.5-inch graph of 3960 SVG units: a circle 52.7 across, a square 47.09,
#: a line 153.82 long and 8.64 wide).
_DASH_KEY_SWATCH_PX = {"marker": 7.0, "rect": 6.3, "line": 20.5,
                       "line_width": 1.15}

#: WP-42 CV-3: a key cell's frame follows its figure's (the z axis spans
#: the plot region, as twoway's does), and its other side the figure's
#: drawn size, at every layout.
_DASH_KEY_CELL_JS = _dash_batched_js(r"""
let v = null;
try { v = Bokeh.index.find_one(fig); } catch (e) { v = null; }
if (v == null || v.frame == null || v.frame.bbox == null) { return; }
const fb = v.frame.bbox;
if (ar > 0 && !vert && below > 0) {
  // A key below (S3 batch 17): its box the plot region's height, so the
  // plot region and the key take half each of what the figure's borders
  // leave of the graph.
  const G = (fig.outer_width || 0) / ar;
  const bf = (fig.outer_height || 0) - fb.height;
  const p = Math.max(1, Math.round((G - bf) / 2));
  const want = Math.max(1, Math.round(G) - p);
  if (G > 0 && cell.height !== p) { cell.height = p; }
  if (G > 0 && fig.height !== want) { fig.height = want; }
} else if (ar > 0) {
  // A stretched figure: the graph -- figure and key -- keeps its shape.
  const want = vert
    ? Math.round(((fig.outer_width || 0) + (cell.width || 0)) / ar)
    : Math.round((fig.outer_width || 0) / ar - (cell.height || 0));
  if (want > 0 && fig.height !== want) { fig.height = want; }
}
if (!vert && below > 0) {
  // Its axis line twoway's inset in from the box's ends, at the width
  // scale; the frame's own inset is ai of it.
  const k = wbase > 0 ? (cell.width || wbase) / wbase : 1;
  const p = cell.height || 0;
  const b = Math.max(0, Math.round((below * k - ai * p) / (1 - 2 * ai)));
  if (cell.min_border_top !== b) { cell.min_border_top = b; }
  if (cell.min_border_bottom !== b) { cell.min_border_bottom = b; }
  // The key's box centred under the plot region.
  const off = Math.max(0, Math.round(fb.left + fb.width / 2
                                     - (cell.width || 0) / 2));
  const m = cell.margin;
  if (!(Array.isArray(m) && m[3] === off && m[0] === 0)) {
    cell.margin = [0, 0, 0, off];
  }
}
if (ring0 === "right" || ring0 === "left") {
  // Inside the plot region (clegend(ring(0))): over the figure, the key's
  // edge at the graph region's right, or its swatches the scaled gap from
  // the plot region's left.
  const k = wbase > 0 ? (cell.width || wbase) / wbase : 1;
  const st = Object.assign({}, cell.styles || {});
  const W = Math.round(fig.outer_width || 0);
  if (ring0 === "right") {
    // twoway draws the key where the outside key is (P_bp_1's texts at
    // K1's x): its edge at the graph region's.
    st.right = "0px";
    delete st.left;
  } else {
    st.left = Math.max(0, Math.round(fb.left + gapl * k)) + "px";
    delete st.right;
  }
  st.top = "0px";
  if (JSON.stringify(st) !== JSON.stringify(cell.styles || {})) {
    cell.styles = st;
  }
} else if (ring0 === "inner" && spacer) {
  // Between the plot and the legend (a ring inside the legend's): the
  // cell over its spacer in the figure's side panel, the spacer the
  // cell's width.
  if ((cell.width || 0) > 0 && spacer.width !== cell.width) {
    spacer.width = cell.width;
  }
  let x0 = null;
  for (const [m, rv] of (v.renderer_views || new Map())) {
    if (m === spacer && rv.bbox) x0 = rv.bbox.left;
  }
  if (x0 !== null) {
    const st = Object.assign({}, cell.styles || {});
    st.left = Math.max(0, Math.round(x0)) + "px";
    delete st.right;
    st.top = "0px";
    if (JSON.stringify(st) !== JSON.stringify(cell.styles || {})) {
      cell.styles = st;
    }
  }
}
if (vert) {
  // Beside the figure: the cell's frame is the figure's.
  const H = Math.round(fig.outer_height || 0);
  if (!(H > 0)) { return; }
  const t = Math.max(0, Math.round(fb.top));
  const b = Math.max(0, Math.round(H - fb.bottom));
  if (cell.height !== H) { cell.height = H; }
  if (cell.min_border_top !== t) { cell.min_border_top = t; }
  if (cell.min_border_bottom !== b) { cell.min_border_bottom = b; }
  if (kpx && kpx.axis && kpx.range && fb.height > 1) {
    // clegend()'s bmargin(), subtitle(), note() and caption() (WP-42
    // CV-15): the axis line's ends and the texts in px of the drawn frame
    // (the figure's), at the width scale.
    const kk = wbase > 0 ? (cell.width || wbase) / wbase : 1;
    const FH = fb.height;
    const it = Number(kpx.ai) + Number(kpx.top) * kk / FH;
    const ib = Number(kpx.ai) + Number(kpx.bot) * kk / FH;
    const bd = kpx.axis.bounds;
    const span = (lo, hi) => {
      if (hi < lo) { const q = lo; lo = hi; hi = q; }
      if (hi === lo) { lo -= 0.5; hi += 0.5; }
      const w = (hi - lo) / Math.max(1e-9, 1 - it - ib);
      return [lo - ib * w, hi + it * w];
    };
    let r = null;
    if (Array.isArray(bd) && Number.isFinite(bd[0]) && Number.isFinite(bd[1])) {
      if (kpx.log) {
        if (bd[0] > 0 && bd[1] > 0) {
          const q = span(Math.log10(bd[0]), Math.log10(bd[1]));
          r = [Math.pow(10, q[0]), Math.pow(10, q[1])];
        }
      } else {
        r = span(Number(bd[0]), Number(bd[1]));
      }
    }
    if (r) {
      if (kpx.reverse) r = [r[1], r[0]];
      const rng = kpx.range;
      if (rng.start !== r[0]) rng.start = r[0];
      if (rng.end !== r[1]) rng.end = r[1];
      for (const tx of Array.from(kpx.texts || [])) {
        const src = tx[0];
        const down = tx[1] === "top" ? it * FH + Number(tx[2]) * kk
          : FH - ib * FH + Number(tx[2]) * kk;
        const lin = (v) => kpx.log ? Math.log10(v) : v;
        const y0 = lin(r[1]) + (lin(r[0]) - lin(r[1])) * down / FH;
        const y = kpx.log ? Math.pow(10, y0) : y0;
        if (src && src.data && !(src.data.y && src.data.y[0] === y)) {
          src.data = Object.assign({}, src.data, {y: [y]});
        }
      }
      if (kpx.box && kpx.box[0] && kpx.box[0].data) {
        // clegend(title(, box)) (WP-42 LT-12): the title's band.
        const bs = kpx.box[0], tt = Number(kpx.box[1]) * kk;
        const lin = (v) => kpx.log ? Math.log10(v) : v;
        const at = (down) => {
          const v = lin(r[1]) + (lin(r[0]) - lin(r[1])) * down / FH;
          return kpx.log ? Math.pow(10, v) : v;
        };
        const t = at(it * FH - tt), b = at(it * FH);
        const nd = {top: [t], bottom: [b]};
        // Its width: the drawn title's, measured, and its pads, at most
        // twoway's widest; in the cell's x units (px at the model's size).
        const tr = kpx.box[2];
        if (tr && tr.glyph && tr.data_source) {
          try {
            const fs = tr.glyph.text_font_size;
            const raw = String(fs && fs.value !== undefined ? fs.value : fs);
            const n = parseFloat(raw);
            const fpx = /pt$/.test(raw) ? n * 4 / 3 : n;
            const f = tr.glyph.text_font;
            const fam = String(f && f.value !== undefined ? f.value : (f || "helvetica"));
            const c = document.createElement("canvas").getContext("2d");
            c.font = fpx + "px " + fam;
            const tw = c.measureText(String(tr.data_source.data.text[0])).width;
            // The graph's scale exactly: the title's drawn size over its
            // build size (the cell's width also grows with its text).
            const kt = (/pt$/.test(raw) && Number(kpx.box[5]) > 0)
              ? n / Number(kpx.box[5]) : kk;
            const w = Math.min(Number(kpx.box[4]) * kt / kk,
                               (tw + 2 * Number(kpx.box[3]) * kt) / kk);
            const cx = Number(tr.data_source.data.x[0]);
            nd.left = [cx - w / 2];
            nd.right = [cx + w / 2];
          } catch (e) { /* the build's estimate stays */ }
        }
        const od = bs.data;
        if (od.top[0] !== t || od.bottom[0] !== b
            || (nd.left && (od.left[0] !== nd.left[0] || od.right[0] !== nd.right[0]))) {
          bs.data = Object.assign({}, od, nd);
        }
      }
    }
  }
  if (region && region.inset !== undefined) {
    // clegend(region()) (WP-42 CV-15): the key's box, painted behind the
    // cell's transparent canvas -- its fill and its outline, in from the
    // plot region's ends and the graph's inner edge.
    const k = wbase > 0 ? (cell.width || wbase) / wbase : 1;
    const ins = Number(region.inset) * k, lft = Number(region.left || 0) * k;
    const W = Math.round(cell.width || 0);
    const x0 = Math.round(lft), x1 = Math.round(W - ins);
    const y0 = Math.round(t + ins), y1 = Math.round(H - b - ins);
    const w = Math.max(0, x1 - x0), h = Math.max(0, y1 - y0);
    const layers = [], pos = [], size = [];
    if (region.line) {
      const L = "linear-gradient(" + region.line + "," + region.line + ")";
      layers.push(L, L, L, L);
      pos.push(x0 + "px " + y0 + "px", x0 + "px " + (y1 - 1) + "px",
               x0 + "px " + y0 + "px", (x1 - 1) + "px " + y0 + "px");
      size.push(w + "px 1px", w + "px 1px", "1px " + h + "px", "1px " + h + "px");
    }
    if (region.fill) {
      layers.push("linear-gradient(" + region.fill + "," + region.fill + ")");
      pos.push(x0 + "px " + y0 + "px");
      size.push(w + "px " + h + "px");
    }
    const st = Object.assign({}, cell.styles || {});
    st["background-image"] = layers.join(", ");
    st["background-position"] = pos.join(", ");
    st["background-size"] = size.join(", ");
    st["background-repeat"] = "no-repeat";
    if (JSON.stringify(st) !== JSON.stringify(cell.styles || {})) {
      cell.styles = st;
    }
  }
}
""")


def _dash_key_range(lo, hi, inset=_DASH_KEY_AXIS_INSET, log=False):
    """The z range of a key cell whose axis runs *lo* .. *hi*: wider by
    twoway's inset at each end (``_DASH_KEY_AXIS_INSET`` of the whole), a
    single value widened by a half each way, (0, 1) when either end is not
    a finite number (WP-42 CV-3).  *log* (zscale(log)): the inset is taken
    in log space, of positive ends only ((1, 10) else)."""
    try:
        lo, hi = float(lo), float(hi)
    except (TypeError, ValueError):
        return (1.0, 10.0) if log else (0.0, 1.0)
    if not (math.isfinite(lo) and math.isfinite(hi)):
        return (1.0, 10.0) if log else (0.0, 1.0)
    if isinstance(inset, (list, tuple)):
        inset = [float(inset[0]), float(inset[1])]
    return tuple(float(v) for v in
                 _dash_js("dash_key_range", lo, hi, inset, bool(log)))


def _dash_key_ends(lo, hi, ticks):
    """The ends of a key's z axis: the levels' *lo* .. *hi* and every tick
    (twoway runs K_cont's axis from its 0 tick to the maximum, 15,906);
    None, None when there is neither (WP-42 CV-3)."""
    vals = []
    for v in [lo, hi] + list(ticks or []):
        try:
            vals.append(float(v))
        except (TypeError, ValueError):
            continue
    # the page's dash_key_ends over the values that read as numbers
    return tuple(_dash_js("dash_key_ends", None, None, vals))


def _dash_key_label_em(text):
    """The width of a colour key's tick label *text* in ems of its font,
    as twoway's key gives it room (colorvar_key_truth.json: the title of
    K_cont, C_plain, K2, K3 and K7 against K1's -- a digit .567, a comma
    or a period .304, a capital near .70, any other letter near .52)."""
    out = 0.0
    for ch in str(text or ""):
        out += (0.567 if ch.isdigit() else 0.304 if ch in ",.:;'|! "
                else 0.34 if ch in "-()[]/" else 0.70 if ch.isupper()
                else 0.52)
    return out


def _dash_key_cell_extent(cell, band_px):
    """A key cell's thickness: its swatch band *band_px* plus its axis's
    ticks, standoff and labels (the longest label's characters at 0.6 of
    the label font's px; for a key above or below the font's px) and the
    title's font px and 10 more when it has one, plus the axis line, as
    ``_dash_frame_borders`` estimates a border (WP-42 CV-3)."""
    ax = getattr(cell, "_dash_key_axis", None)
    try:
        band = float(band_px)
    except (TypeError, ValueError):
        band = 24.0
    if ax is None:
        return int(math.ceil(band))
    vert = getattr(cell, "_dash_key_side", "right") in ("right", "left")
    pt = OptionTranslator.css_to_pt(ax.major_label_text_font_size) or 9.0
    px = pt * 4.0 / 3.0
    texts = [str(t) for t in dict(ax.major_label_overrides or {}).values()]
    if vert:
        n = max((len(t) for t in texts), default=0)
        lab = math.ceil(n * 0.6 * px) if n else 0
    else:
        lab = math.ceil(px) if texts else 0
    out = float(ax.major_tick_out or 0) + float(ax.major_label_standoff or 0) \
        + lab
    tl = getattr(cell, "_dash_key_title", None)
    if tl is not None and str(tl.text or "").strip():
        tpt = OptionTranslator.css_to_pt(tl.text_font_size) or 10.0
        out += math.ceil(tpt * 4.0 / 3.0) + 10
    out += math.ceil(float(ax.axis_line_width or 1))
    return int(math.ceil(band + out))


def _dash_key_cell(spec):
    """twoway's colour key as a cell of its own (WP-42 CV-3, D-42-03.a): a
    bare Plot of the key's swatches -- *spec*'s ``kind`` (``marker``,
    ``rect``, ``line``, ``marker+line`` or ``none``) at each level's
    ``centres`` in its ``colours`` -- beside a z axis with its axis line
    from ``lo`` to ``hi`` (``_dash_key_ends``), ticked at ``ticks`` and
    labelled ``labels`` (``{position: text}``), titled ``title`` up its
    side, styled by ``chrome`` (``SchemeParser.colorbar_chrome``), with no
    toolbar, outline, grid or fill.  ``side`` (right, left, above, below)
    is where the key sits by its figure, and its axis on the side away
    from the figure; ``width_px`` the swatch band.  The cell is
    ``sizing_mode="fixed"``, tagged ``dash_key_cell``, its thickness
    numeric (``_dash_key_cell_extent``); its length and frame borders are
    its figure's, set where it is wrapped with it and followed by
    ``_DASH_KEY_CELL_JS``.  The relevel plan's ``keycell`` record is
    ``cell._dash_keycell`` (the page's ``dash_cvar_keycell_update``).  Room is left
    for zlabel()/zscale()/clegend() sub-options (``reverse``, ``log``,
    ``minor``, ``title_above``) without a new structure."""
    from bokeh.models import (ColumnDataSource, FixedTicker, GlyphRenderer,
                              LinearAxis, LinearScale, LogAxis, LogScale,
                              Plot, Quad, Range1d, Scatter, Text)
    side = spec.get("side") or "right"
    if side not in ("right", "left", "above", "below"):
        side = "right"
    vert = side in ("right", "left")
    try:
        band = max(1, int(round(float(spec.get("width_px") or 24))))
    except (TypeError, ValueError):
        band = 24
    kind = spec.get("kind") or "marker"
    centres = [float(c) for c in spec.get("centres") or []]
    colours = [str(c) for c in spec.get("colours") or []]
    ticks = [float(t) for t in spec.get("ticks") or []]
    labels = {float(k): str(v) for k, v in (spec.get("labels") or {}).items()}
    log = bool(spec.get("log"))
    if log:
        ticks = [t for t in ticks if t > 0]
        labels = {k: v for k, v in labels.items() if k > 0}
    # ztick(), zmtick(), zmlabel() (WP-42 AX-12): more major ticks without
    # labels, minor ticks, minor labels; the axis reaches every one.
    zx = spec.get("zx") or {}
    zends = [v for v in _dash_key_zx_ends(zx) if not log or v > 0]
    zt = [float(v) for v in zx.get("zt") or [] if not log or float(v) > 0]
    zminor = sorted(set(
        [float(v) for v in zx.get("zmt") or []]
        + [float(v) for v in (zx.get("zml") or {})]))
    zminor = [v for v in zminor if not log or v > 0]
    lo, hi = _dash_key_ends(spec.get("lo"), spec.get("hi"), ticks + zends)
    if zt:
        base = sorted(labels) or ticks
        labels = dict(labels) if labels else {
            t: _dash_fmt_text(t, "%8.0gc", dp=spec.get("dp") or "period")
            for t in base}
        for v in zt:
            labels.setdefault(v, "")
    rlo, rhi = _dash_key_range(lo, hi, log=log)
    # zscale(reverse): the lowest level at the top, its colour with it
    # (C26: 1 at the top in #0000ff).
    rev = bool(spec.get("reverse"))
    zr = Range1d(start=rhi, end=rlo) if rev else Range1d(start=rlo, end=rhi)
    br = Range1d(start=0.0, end=float(band))
    mid = band / 2.0
    bands = [(float(a), float(b)) for a, b in spec.get("bands") or []]
    src = ColumnDataSource(_dash_key_cell_data(centres, colours, vert, mid,
                                               bands))
    zs = LogScale() if log else LinearScale()
    cell = Plot(x_range=br if vert else zr, y_range=zr if vert else br,
                x_scale=LinearScale() if vert else zs,
                y_scale=zs if vert else LinearScale(),
                toolbar_location=None, outline_line_color=None,
                background_fill_alpha=0.0, border_fill_alpha=0.0,
                min_border_left=0, min_border_right=0, min_border_top=0,
                min_border_bottom=0, sizing_mode="fixed",
                name="dash_key_cell", tags=["dash_key_cell"])
    sw = dict(_DASH_KEY_SWATCH_PX)
    ms = spec.get("msize")
    if isinstance(ms, (int, float)) and ms > 0:
        # The layer's marker size; a square and a line in K1/T1/T_line's
        # proportions to it (47.09 and 153.82 to a circle's 52.7).
        sw.update(marker=float(ms), rect=float(ms) * 47.09 / 52.7,
                  line=float(ms) * 153.82 / 52.7)
    marks = []
    if kind in ("line", "marker+line"):
        marks.append(Scatter(x="x", y="y", marker="dash",
                             size=sw["line"],
                             line_color="c", line_width=sw["line_width"],
                             fill_color=None))
    if kind in ("marker", "marker+line"):
        marks.append(Scatter(x="x", y="y", marker="circle", size=sw["marker"],
                             fill_color="c", line_color="c"))
    if kind == "rect":
        marks.append(Scatter(x="x", y="y", marker="square", size=sw["rect"],
                             fill_color="c", line_color="c"))
    if kind == "band":
        # contour's key: each level a box over its band, the swatch
        # band's whole width, edge to edge (C_plain).
        marks.append(Quad(left="l", right="r", bottom="b", top="t",
                          fill_color="c", line_color="c"))
    for g in marks:
        cell.renderers.append(GlyphRenderer(data_source=src, glyph=g,
                                            name="dash_key_swatch"))
    chrome = dict(spec.get("chrome") or {})
    ax_kw = {}
    for src_k, dst_k in (("major_label_text_font_size",
                          "major_label_text_font_size"),
                         ("major_label_text_color", "major_label_text_color"),
                         ("title_text_font_size", "axis_label_text_font_size"),
                         ("title_text_color", "axis_label_text_color"),
                         ("title_text_font_style",
                          "axis_label_text_font_style"),
                         ("major_tick_line_color", "major_tick_line_color"),
                         ("major_tick_line_width", "major_tick_line_width"),
                         ("major_tick_in", "major_tick_in"),
                         ("major_tick_out", "major_tick_out")):
        if src_k in chrome and chrome[src_k] is not None:
            ax_kw[dst_k] = chrome[src_k]
    ax_kw["axis_line_color"] = chrome.get("major_tick_line_color") or "black"
    ax_kw["axis_line_width"] = chrome.get("major_tick_line_width") or 1
    title = str(spec.get("title") or "")
    axis = (LogAxis if log else LinearAxis)(
                      ticker=FixedTicker(ticks=sorted(labels) or ticks,
                                         minor_ticks=zminor),
                      major_label_overrides=labels, axis_label=None,
                      minor_tick_line_color=None,
                      bounds=(lo, hi) if lo is not None else (0.0, 1.0),
                      tags=["dash_key_axis"], **ax_kw)
    if side == "right":
        axis.axis_label_orientation = _DASH_KEY_TITLE_UP
    if zminor:
        # Half a major tick's length, in its colour and width (Z2, Z3: 20
        # of twoway's 40 units).
        axis.minor_tick_line_color = axis.major_tick_line_color
        axis.minor_tick_line_width = axis.major_tick_line_width
        axis.minor_tick_in = 0
        axis.minor_tick_out = int(round((axis.major_tick_out or 0) / 2.0))
    cell.add_layout(axis, side)
    # The title, up the axis's side and centred on its length as twoway
    # draws it: a Label in the axis's panel at the z range's middle
    # (BokehJS anchors a turned axis label at one end).
    from bokeh.models import Label
    tlab = None
    if title:
        # 30 px past the axis and, as twoway's, further by what the widest
        # tick label is wider than one digit (_dash_key_wrap places a
        # wrapped key's again, by the same rule).
        _lpx = (OptionTranslator.css_to_pt(axis.major_label_text_font_size)
                or 9.0) * 4.0 / 3.0
        _tx = 30.0 + max(0.0, max((_dash_key_label_em(t)
                                   for t in dict(labels or {}).values()),
                                  default=0.0) - _dash_key_label_em("1")) * _lpx
        tlab = Label(x=float(band) + _tx if side == "right" else -_tx,
                     y=((lo + hi) / 2.0) if lo is not None else 0.5,
                     text=title, angle=_DASH_KEY_TITLE_UP,
                     text_align="center", text_baseline="middle",
                     text_font_size=axis.axis_label_text_font_size,
                     text_color=axis.axis_label_text_color,
                     text_font_style=axis.axis_label_text_font_style,
                     name="dash_key_title")
        if log and lo is not None and lo > 0 and hi > 0:
            tlab.y = math.sqrt(lo * hi)
        # In the axis's side panel, which does not clip it to the frame.
        cell.add_layout(tlab, side)
    cell._dash_key_title = tlab
    # clegend()'s subtitle(), note() and caption() (P_sub): Text glyphs
    # over the frame (the overlay level, which BokehJS does not clip to
    # it), placed with the key in _dash_key_wrap; in a side panel they
    # stacked and raised the frame's foot above the plot region's.
    texts = []
    sizes = {"title": 1.1, "subtitle": 1.1, "note": 0.8, "caption": 1.0}
    pt0 = OptionTranslator.css_to_pt(axis.major_label_text_font_size) or 10.0
    for k in ("title", "subtitle", "note", "caption"):
        t = (spec.get("texts") or {}).get(k)
        if not t:
            continue
        lab = cell.add_glyph(
            ColumnDataSource({"x": [0.0], "y": [0.0], "text": [str(t)]}),
            Text(x="x", y="y", text="text",
                 text_align="center" if k in ("title", "subtitle")
                 else "left",
                 text_baseline="alphabetic",
                 text_font_size="%gpt" % round(pt0 * sizes[k], 3),
                 text_color=axis.major_label_text_color),
            level="overlay", name="dash_key_" + k)
        lab._dash_key_text = k
        texts.append(lab)
    # zmlabel() (WP-42 AX-12, Z2): each minor label upright at 0.6 of the
    # labels' size, 0.82 of a label's size out from the axis (twoway's
    # 81.9 of its 99.99), over the frame.
    zml_r = []
    zml = {float(k): str(v) for k, v in (zx.get("zml") or {}).items()
           if not log or float(k) > 0}
    if zml:
        lpx = pt0 * 4.0 / 3.0
        off = _DASH_KEY_ZML_OUT * lpx
        zx_x = float(band) + off if side == "right" else -off
        ks = sorted(zml)
        zml_r.append(cell.add_glyph(
            ColumnDataSource({"x": [zx_x] * len(ks), "y": ks,
                              "text": [zml[k] for k in ks]}),
            Text(x="x", y="y", text="text", angle=_DASH_KEY_TITLE_UP,
                 text_align="center", text_baseline="alphabetic",
                 text_font_size="%gpt" % round(pt0 * _DASH_KEY_ZML_SIZE, 3),
                 text_color=axis.major_label_text_color),
            level="overlay", name="dash_key_zmlabel"))
    tbox = None
    if spec.get("title_box") and (spec.get("texts") or {}).get("title"):
        # clegend(title(, box)) (LT-12, P_tbx): the title's band filled in
        # the scheme's text_option_fill and outlined, over the frame; its
        # place is set with the title's in _dash_key_suboptions.
        tbox = cell.add_glyph(
            ColumnDataSource({"left": [0.0], "right": [0.0], "top": [0.0],
                              "bottom": [0.0]}),
            Quad(left="left", right="right", top="top", bottom="bottom",
                 fill_color=str(spec.get("box_fill") or "#d9e6eb"),
                 line_color="#000000", line_width=0.77),
            level="overlay", name="dash_key_title_box")
        # Drawn under the title.
        cell.renderers = [tbox] + [r for r in cell.renderers if r is not tbox]
    cell._dash_key_title_box = tbox
    cell._dash_key_texts = texts
    cell._dash_key_axis = axis
    cell._dash_key_band = band
    cell._dash_key_len = spec.get("length_px")
    cell._dash_key_side = side
    cell._dash_key_spec = spec
    # Its canvas text drawn as typed (WP-30 P1.11a), here, by its creator:
    # a cell is built again after the graph text pass (_dash_key_cell_
    # reside), and the pass walks no cell (WP-42 CV-3).
    _dash_finish_graph_text({str(spec.get("graph") or ""): cell})
    for lab in texts + zml_r:
        _d = dict(lab.data_source.data)
        _d["text"] = [_dash_graph_text(str(t))[0] for t in _d["text"]]
        lab.data_source.data = _d
    ext = _dash_key_cell_extent(cell, band)
    far = max(0, ext - band)
    if vert:
        cell.width = ext
        cell.height = int(spec.get("length_px") or 300)
        setattr(cell, "min_border_" + side, far)
    else:
        cell.height = ext
        cell.width = int(spec.get("length_px") or 300)
        setattr(cell, "min_border_" + {"above": "top",
                                       "below": "bottom"}[side], far)
    cell._dash_keycell = {"src": src, "ticker": axis.ticker, "axis": axis,
                          "range": zr, "vert": bool(vert), "mid": mid,
                          "title": tlab, "texts": [],
                          "band": float(band), "log": log, "reverse": rev,
                          "inset": float(_DASH_KEY_AXIS_INSET),
                          "dp": spec.get("dp") or "period",
                          "zx": {"zt": zt, "ends": zends}}
    return cell


def _dash_key_cell_data(centres, colours, vert, mid, bands=None, band=None):
    """A key cell's swatch columns (WP-42 CV-3): each level's point (x, y)
    at its centre on the z axis and the band's middle *mid* across it, its
    colour ``c``, and its box (``l``, ``r``, ``b``, ``t``): the level's
    *bands* along the axis (a contour key's), the swatch band across."""
    return _dash_js("dash_key_cell_data", [float(c) for c in centres],
                    [str(c) for c in colours], bool(vert), float(mid),
                    [[float(a), float(b)] for a, b in (bands or [])],
                    None if band is None else float(band))


def _dash_key_cell_reside(cell, side):
    """*cell* drawn on *side* instead (WP-42 CV-3; a by() graph's one key
    at by()'s clegend() position): a new key cell from the cell's spec,
    whose models the cell's ``_dash_keycell`` record -- the one every
    relevel plan holds -- now names.  *cell* itself when the side is
    its own."""
    if getattr(cell, "_dash_key_side", None) == side:
        return cell
    spec = dict(getattr(cell, "_dash_key_spec", None) or {})
    spec["side"] = side
    new = _dash_key_cell(spec)
    rec = getattr(cell, "_dash_keycell", None)
    if isinstance(rec, dict):
        rec.update(new._dash_keycell)
        new._dash_keycell = rec
    return new


def _dash_key_bin_centres(lo, hi, cuts, ticks=(), log=False):
    """The centres of a binned or stepped key's levels (WP-42 CV-3): the
    bins between the key's axis ends (``_dash_key_ends`` over *lo*, *hi*
    and *ticks*) and the *cuts*, n cuts n + 1 levels (K3: colorlevels(3)
    of 1..5 centred at 1.67, 3 and 4.33; K_cont: price's levels at 2,500,
    7,500, 12,500 and 15,453 on an axis from its 0 tick to 15,906).  A
    level the values *lo* .. *hi* do not reach -- above *hi* or below
    *lo*, a value on a cut the level below's -- is NaN: twoway draws no
    swatch for it and keeps its colour unused (measured 03nov2026: z of
    1,000 .. 2,300 cut at 1,000 .. 2,500 draws four swatches of five
    colours, the top one unused; decades of 1 .. 10,000 under
    zscale(log), cut at 2,000 .. 10,000, five of six)."""
    tk = []
    for v in ticks or ():
        try:
            tk.append(float(v))
        except (TypeError, ValueError):
            continue
    return _dash_js("dash_key_bin_centres", lo, hi,
                    [float(c) for c in cuts or []], tk, bool(log))


#: The plot options that give a plot a style of its own: twoway's legend
#: keeps such a plot's key apart even when it looks like another's
#: (WP-31 C13; legend_geometry_truth.json merge_override, merge_default_
#: value).  mlabel(), yaxis(), jitter() and the like do not.
_DASH_KEY_STYLE_OPTS = frozenset({
    "msymbol", "msize", "msangle", "mcolor", "mfcolor", "mlcolor",
    "mlwidth", "mlstyle", "mlpattern", "mlalign", "mstyle",
    "lcolor", "lwidth", "lpattern", "lstyle", "lalign",
    "color", "fcolor", "fintensity", "astyle", "bstyle", "acolor",
    "alcolor", "alwidth", "alpattern", "alstyle", "aalign", "bcolor",
    "blcolor", "blwidth", "blpattern", "blstyle", "balign"})


#: The view type twoway's legend merges keys by (WP-43 MS-10): a plot
#: type drawn as another type's view is that type (legend_keys_truth.json
#: merge_cross: kdensity and line in pstyle(p1) are one key; merge_cross_lfit
#: lfit and line; merge_cross_sc keeps scatter and line apart).
_DASH_KEY_VIEW_TYPE = {
    "lfit": "line", "qfit": "line", "fpfit": "line", "lowess": "line",
    "lpoly": "line", "mspline": "line", "mband": "line", "kdensity": "line",
    "function": "line", "tsline": "line", "histogram": "bar",
    "tsrline": "rline", "scatteri": "scatter", "pci": "pcspike",
    "pcarrowi": "pcarrow"}


def _dash_key_style_id(plot, band, style_index):
    """``(view_type, style_name)``: what twoway's legend_g merges two keys
    by (WP-43 MS-10, D-43-04.a; legend_g.class rebuild's
    ``"<type stylename>:<style stylename>"``).  *view_type* is a ci
    band's ciplot() target (rarea by default), a ci line's ``line``, else
    the plot's recast() target, else its type through
    ``_DASH_KEY_VIEW_TYPE``; *style_name* the plot's p() or pstyle()
    (lower case) when given, else ``histogram`` for a histogram, ``ci``
    for a band, else ``p<style_index + 1>``.  Anything that is not a dict
    is a plot of no type."""
    if not isinstance(plot, dict):
        return ("", "p%d" % (int(style_index) + 1))
    opts = plot.get("options") if isinstance(plot.get("options"),
                                             dict) else {}
    ptype = str(plot.get("type", "") or "").strip().lower()
    # A layer of stored points (WP-55) is its own plot type's view: an
    # interval and a line in one pstyle are two keys (marginsplot).
    cm = opts.get("cm")
    if isinstance(cm, dict) and isinstance(cm.get("points"), dict):
        ptype = str(cm.get("base", "") or "").strip().lower() or ptype
    recast = str(opts.get("recast", "") or "").strip().lower()
    if band:
        view = str(opts.get("ciplot", "") or "").strip().lower() or "rarea"
    elif ptype in _DASH_CI_TYPES:
        view = "line"
    else:
        view = recast or _DASH_KEY_VIEW_TYPE.get(ptype, ptype)
    style = ""
    for k in ("p", "pstyle"):
        style = str(opts.get(k, "") or "").strip().lower()
        if style:
            break
    if not style:
        style = ("histogram" if ptype == "histogram" else "ci" if band
                 else "p%d" % (int(style_index) + 1))
    return (view, style)


#: The key painter (WP-43 LT-21, D-43-04.c, ruling D69): the custom
#: marker (``Scatter.defs``, BokehJS's function form, compiled under the
#: page's 'unsafe-eval' as every CustomJS is) a key proxy's glyph draws its
#: legend picture with.  BokehJS draws a legend marker at 0.4 of the key
#: box and at no angle (``MarkerView._get_legend_args``); this draws it at
#: the proxy glyph's own ``size`` and ``line_width`` -- the layer's marker
#: as drawn in the plot, which scale() and the width scale multiply as they
#: multiply every glyph's -- and at *angle* (msangle()).  Scatter's paint
#: has already moved the origin to the key box's centre.  It draws nothing
#: while its layer's own view keeps no row (BokehJS's draw_legend skips a
#: renderer whose view is empty; the proxy shares the layer's filter, and
#: this keeps that rule for the layer's view whatever filter copy the
#: proxy's holds).  Only numbers, fixed names and model references dash
#: wrote reach its args; it writes no text.  WP-43 PIC-11: with *shape*
#: (``cap``, ``shaft``, ``ends``, ``head`` or ``rect``), *ends*, *legend*
#: (the key box's size, read at paint time), *mark* (the end marker's
#: glyph) and *barb*, it draws the key shapes of ``_DASH_KEY_SHAPES``
#: across the key box instead; a marker key passes none of them.
_DASH_KEY_PAINT_JS = """
const {ctx, i, visuals} = cb_data;
const view = real != null ? real.view : null;
const kept = view != null && view.indices != null ? view.indices.count : 0;
if (!(kept > 0)) return;
const num = (v) => (typeof v === "number" ? v
  : (v != null && typeof v.value === "number" ? v.value : NaN));
const ok = (v) => isFinite(v) && v >= 0 && v < 10000;
const s = num(cb_obj.size);
if (!(ok(s) && s > 0)) return;
const r = s / 2;
// PIC-11's shapes; a marker key passes none of these args.
const SH = typeof shape === "string" ? shape : "marker";
const EN = typeof ends === "number" ? ends : 0;
const BB = typeof barb === "number" && ok(barb) ? barb : 0;
const LG = typeof legend === "undefined" ? null : legend;
// The key box's share of the canvas (WP-43 LT-21): a legend whose canvas
// is wider than its key box (_dash_legend_key_boxes) passes kw < 1.
const KW = typeof kw === "number" && kw > 0 && kw <= 1 ? kw : 1;
const MK = typeof mark !== "undefined" && mark != null ? mark
  : (SH === "ends" ? cb_obj : null);
const lwv = num(cb_obj.line_width);
const lw = ok(lwv) ? lwv : 0;
// The key box's half width and half height, read at paint time: scale()
// and the width scale multiply the legend's glyph_width and glyph_height.
let hw = 0, hh = 0, room = 0;
if (SH !== "marker" && LG != null) {
  const gw = num(LG.glyph_width), gh = num(LG.glyph_height);
  if (ok(gw)) { hw = KW * gw / 2; room = (1 - KW) * gw / 2; }
  if (ok(gh)) hh = gh / 2;
}
if (SH !== "marker" && !(hw > 0)) return;
// The end markers' outer half size: the ends move in by what the canvas
// has no room for beyond the key box, so a marker centred on an end is
// drawn whole (twoway centres it on the end: with the room, it is).
let inset = 0;
if (MK != null) {
  const ms = num(MK.size), ml = num(MK.line_width);
  if (ok(ms)) inset = Math.max(0, Math.min(
    hw, ms / 2 + (ok(ml) ? ml / 2 : 0) - room));
}
const paint = (fill) => {
  if (fill) { visuals.fill.apply(ctx, i); visuals.hatch.apply(ctx, i); }
  visuals.line.apply(ctx, i);
};
const marker = (cx) => {
  ctx.save();
  ctx.translate(cx, 0);
  if (angle) ctx.rotate(-angle);
  ctx.beginPath();
  if (mk === "square") {
    ctx.rect(-r, -r, 2 * r, 2 * r); paint(true);
  } else if (mk === "triangle") {
    const h = r * Math.sqrt(3), a = h / 3;
    ctx.moveTo(-r, a); ctx.lineTo(r, a); ctx.lineTo(0, a - h);
    ctx.closePath(); paint(true);
  } else if (mk === "diamond") {
    ctx.moveTo(0, r); ctx.lineTo(r / 1.5, 0); ctx.lineTo(0, -r);
    ctx.lineTo(-r / 1.5, 0); ctx.closePath(); paint(true);
  } else if (mk === "plus") {
    const a = 3 * r / 8;
    const xs = [a, a, r, r, a, a, -a, -a, -r, -r, -a, -a];
    const ys = [r, a, a, -a, -a, -r, -r, -a, -a, a, a, r];
    for (let j = 0; j < 12; j++) ctx.lineTo(xs[j], ys[j]);
    ctx.closePath(); paint(true);
  } else if (mk === "cross") {
    ctx.moveTo(0, r); ctx.lineTo(0, -r);
    ctx.moveTo(-r, 0); ctx.lineTo(r, 0); paint(false);
@@DASH_MARKER_PATH_BRANCHES@@  } else if (mk === "x") {
    const d = r * Math.SQRT1_2;
    ctx.moveTo(-d, -d); ctx.lineTo(d, d);
    ctx.moveTo(-d, d); ctx.lineTo(d, -d); paint(false);
  } else if (mk === "dash") {
    ctx.moveTo(-r, 0); ctx.lineTo(r, 0); paint(false);
  } else {
    ctx.arc(0, 0, r, 0, 2 * Math.PI, false); paint(true);
  }
  ctx.restore();
};
const left = EN === 2 ? -hw + inset : -hw;
const right = EN >= 1 ? hw - inset : hw;
ctx.save();
if (SH === "marker") {
  marker(0);
} else if (SH === "ends") {
  // rcapsym's and pccapsym's markers (ends 2), dropline's (ends 1).
  if (EN === 2) marker(left);
  marker(right);
} else if (SH === "shaft") {
  ctx.beginPath(); ctx.moveTo(left, 0); ctx.lineTo(right, 0); paint(false);
} else if (SH === "cap") {
  // rcap: the line across the box and a cap of the cap's size at each end.
  const e = Math.max(0, hw - lw / 2);
  ctx.beginPath();
  ctx.moveTo(-hw, 0); ctx.lineTo(hw, 0);
  ctx.moveTo(-e, -r); ctx.lineTo(-e, r);
  ctx.moveTo(e, -r); ctx.lineTo(e, r); paint(false);
} else if (SH === "head") {
  // pcarrow: the line across the box and its head at the right end,
  // pcbarrow's at both: two barbs of the head's length at its half-angle
  // back from the tip (filled to barbsize()'s depth when given).
  const e = Math.max(0, hw - lw / 2);
  ctx.beginPath(); ctx.moveTo(-hw, 0); ctx.lineTo(hw, 0); paint(false);
  const bx = s * Math.cos(angle), by = s * Math.sin(angle);
  const tips = EN === 2 ? [-e, e] : [e];
  for (let j = 0; j < tips.length; j++) {
    const t = tips[j], d = t < 0 ? 1 : -1;
    ctx.beginPath();
    if (BB > 0) {
      const bb = BB * Math.cos(angle);
      ctx.moveTo(t, 0); ctx.lineTo(t + d * bx, -by);
      ctx.lineTo(t + d * bb, 0); ctx.lineTo(t + d * bx, by);
      ctx.closePath(); paint(true);
    } else {
      ctx.moveTo(t + d * bx, -by); ctx.lineTo(t, 0);
      ctx.lineTo(t + d * bx, by); paint(false);
    }
  }
} else if (SH === "rect") {
  // rarea: a filled rect the key box's size, its outline inside its edge.
  ctx.beginPath(); ctx.rect(-hw, -hh, 2 * hw, 2 * hh);
  visuals.fill.apply(ctx, i); visuals.hatch.apply(ctx, i);
  if (lw > 0 && 2 * hw > lw && 2 * hh > lw) {
    const e = lw / 2;
    ctx.beginPath(); ctx.rect(-hw + e, -hh + e, 2 * hw - lw, 2 * hh - lw);
    visuals.line.apply(ctx, i);
  }
}
ctx.restore();
"""
# WP-47 PIC-2: twoway's diamond, chevron and arrows, the plot's own paths.
_DASH_KEY_PAINT_JS = _DASH_KEY_PAINT_JS.replace(
    "@@DASH_MARKER_PATH_BRANCHES@@", "".join(
        '  } else if (mk === "%s") {\n    %s paint(%s);\n'
        % (_k, _p, "true" if _f else "false")
        for _k, (_p, _f) in _DASH_MARKER_PATHS.items()))

#: The markers the key painter draws (dash's Bokeh marker names, the
#: shapes of ``OptionTranslator._MARKER_MAP``).
_DASH_KEY_PAINT_MARKERS = frozenset({
    "circle", "square", "triangle", "diamond", "plus", "x", "dash",
    "cross", *_DASH_MARKER_PATHS})


#: The plot types whose keys the key painter draws in twoway's shapes
#: (WP-43 PIC-11, legend_keys_truth.json sh_*): rcap a line across the key
#: box with a cap of the cap's size at each end; rcapsym and pccapsym a
#: line with its marker on each end, dropline on the right end; pcarrow a
#: line with its head at the right end, pcbarrow at both; rarea a filled
#: rect the key box's size outlined inside its edge.
_DASH_KEY_SHAPES = frozenset({
    # BEGIN table _DASH_KEY_SHAPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "rcap", "rcapsym", "pccapsym", "dropline", "pcarrow", "pcbarrow", "rarea",
    # END table _DASH_KEY_SHAPES
})

#: The line, fill and hatch props a key proxy's Scatter takes.
_DASH_KEY_PROPS = ("fill_color", "fill_alpha", "line_color", "line_alpha",
                   "line_width", "line_dash", "hatch_pattern", "hatch_color",
                   "hatch_alpha")


def _dash_key_props(glyph, keys=_DASH_KEY_PROPS):
    """The constant props of *glyph* among *keys* (``_dash_spec_value``);
    a field or a transform is left out."""
    props = {}
    for k in keys:
        if glyph is None or k not in glyph.properties():
            continue
        v = _dash_spec_value(getattr(glyph, k, None))
        if v is not None:
            props[k] = v
    return props


#: Where the one row of an empty plot's key stands: outside the 0-to-1
#: ranges of its own (``_DASH_KEY_NO_RANGE``), which no axis shows and no
#: axis plan reads (BokehJS draws no marker key from a row whose place is
#: missing, and a row on the graph's ranges would stretch them).
_DASH_KEY_NO_PLACE = -1.0
_DASH_KEY_NO_RANGE = _DASH_RP + "_key_none"


def _dash_key_no_range(fig):
    """The name of *fig*'s ranges for an empty plot's key row, made on
    first use."""
    from bokeh.models import Range1d
    for extra in (fig.extra_x_ranges, fig.extra_y_ranges):
        if _DASH_KEY_NO_RANGE not in extra:
            extra[_DASH_KEY_NO_RANGE] = Range1d(0, 1)
    return _DASH_KEY_NO_RANGE


def _dash_key_proxy(fig, real, glyph, links=()):
    """*real*'s key proxy in 42-02's form (WP-43 LT-21, D-43-04.c) drawing
    *glyph*: 42-02's colorvar proxy with its glyph swapped, else a new
    legend-only ``GlyphRenderer`` on *real*'s own source and view filter,
    named ``__dash_keyproxy``, tagged ``["dash_key_proxy", <real's
    name>]``, its ``visible`` linked to *real*'s and to each of *links*
    (the layer's other renderers its key stands for)."""
    from bokeh.models import CDSView, GlyphRenderer
    proxy = getattr(real, "_dash_key_proxy", None)
    if proxy is not None:
        proxy.glyph = glyph
    else:
        flt = getattr(getattr(real, "view", None), "filter", None)
        view = CDSView(filter=flt) if flt is not None else CDSView()
        proxy = GlyphRenderer(
            data_source=real.data_source, glyph=glyph, view=view,
            name=_DASH_RP + "_keyproxy",
            x_range_name=real.x_range_name,
            y_range_name=real.y_range_name,
            tags=["dash_key_proxy", str(real.name or "")])
        fig.renderers = list(fig.renderers) + [proxy]
        proxy.js_link("visible", real, "visible")
        proxy._dash_key_for = real
        real._dash_key_proxy = proxy
    for other in links:
        if other is not real:
            proxy.js_link("visible", other, "visible")
    proxy._dash_key_painted = True
    return proxy


def _dash_key_empty_proxies(fig, rends):
    """*rends* (one key's renderers), or their stand-ins when none of them
    holds a row: BokehJS draws a key from a row of its renderer, so a
    plot with no row to draw had a key of text alone where twoway draws
    its line and marker (BUGS.md 11dec2026, pair t-emptykey).  Each
    stand-in is a legend-only ``GlyphRenderer`` of the renderer's own
    glyph on a source of one row whose every value is missing, named and
    tagged as :func:`_dash_key_proxy`'s, its ``visible`` linked to the
    renderer's."""
    from bokeh.models import ColumnDataSource, GlyphRenderer

    def rows(r):
        data = getattr(getattr(r, "data_source", None), "data", None)
        if not isinstance(data, dict) or not data:
            return None
        return max(len(v) for v in data.values())

    rends = list(rends or ())
    if not rends or any(rows(r) != 0 for r in rends):
        return rends
    out = []
    for r in rends:
        proxy = GlyphRenderer(
            data_source=ColumnDataSource(
                {k: [_DASH_KEY_NO_PLACE] for k in r.data_source.data}),
            glyph=r.glyph, name=_DASH_RP + "_keyproxy",
            x_range_name=_dash_key_no_range(fig),
            y_range_name=_dash_key_no_range(fig),
            tags=["dash_key_proxy", str(r.name or "")])
        fig.renderers = list(fig.renderers) + [proxy]
        proxy.js_link("visible", r, "visible")
        # (Not ``_dash_key_for``: the key painter draws a marker only
        # while the renderer it stands for keeps a row, and this one's
        # own row is the row.)
        out.append(proxy)
    return out


def _dash_key_shape(fig, legend, ptype, rends):
    """The key proxies of a *ptype* layer's item (WP-43 PIC-11), whose
    renderers are *rends*, in twoway's shape (``_DASH_KEY_SHAPES``), else
    None (a layer drawn in another way: an empty layer, a recast, a
    field-sized marker).  Each proxy's ``Scatter`` paints with
    :data:`_DASH_KEY_PAINT_JS`, given its ``shape``, ``ends`` and the
    ``legend`` (the key box's size at paint time); its line and fill are
    the layer's part it draws."""
    from bokeh.core.properties import value
    from bokeh.models import CustomJS, Scatter
    tags = lambda r: list(getattr(r, "tags", None) or ())  # noqa: E731
    kind = lambda r: type(getattr(r, "glyph", None)).__name__  # noqa: E731
    lines = [r for r in rends if kind(r) == "Segment"]
    caps = [r for r in rends if kind(r) == "Scatter" and "dash_cap" in tags(r)]
    marks = [r for r in rends if kind(r) == "Scatter"
             and "dash_cap" not in tags(r)]
    heads = [r for r in rends if "dash-arrowhead" in tags(r)]
    areas = [r for r in rends if kind(r) in ("VArea", "HArea")]
    outs = [r for r in rends if "dash_rarea_outline" in tags(r)]

    def size_of(r):
        v = _dash_spec_value(r.glyph.size)
        if isinstance(v, (int, float)) and not isinstance(v, bool) \
                and math.isfinite(v) and 0 < v < 10000:
            return float(v)
        return None

    def angle_of(r):
        if str(getattr(r.glyph, "angle_units", "rad")) != "rad":
            return None
        v = _dash_spec_value(r.glyph.angle)
        return float(v) if isinstance(v, (int, float)) and \
            not isinstance(v, bool) and math.isfinite(float(v)) else None

    def paint(real, props, size, links, **args):
        if "fill_color" not in props:
            # A line-only shape fills nothing.
            props = dict(props, fill_alpha=0.0)
        cb = CustomJS(code=_DASH_KEY_PAINT_JS, args=dict(
            {"real": real, "mk": "circle", "angle": 0.0}, **args))
        glyph = Scatter(x=value(float("nan")), y=value(float("nan")),
                        size=float(size), marker="@dash_key",
                        defs={"@dash_key": cb}, **props)
        return _dash_key_proxy(fig, real, glyph, links)

    line_keys = ("line_color", "line_alpha", "line_width", "line_dash")
    if ptype == "rcap" and lines and caps and size_of(caps[0]):
        return [paint(lines[0], _dash_key_props(lines[0].glyph, line_keys),
                      size_of(caps[0]), rends, shape="cap", ends=2,
                      legend=legend)]
    if ptype in ("rcapsym", "pccapsym", "dropline") and lines and marks:  # types: key_line_and_marker
        m = marks[0]
        sz, ang = size_of(m), angle_of(m)
        mk = _dash_spec_value(m.glyph.marker)
        if sz is None or ang is None or mk not in _DASH_KEY_PAINT_MARKERS:
            return None
        ends = 1 if ptype == "dropline" else 2
        mprops = _dash_key_props(m.glyph)
        mglyph_props = dict(mprops)
        ends_proxy = paint(m, mglyph_props, sz, marks[1:], shape="ends",
                           ends=ends, legend=legend, mk=str(mk),
                           angle=float(ang))
        shaft = paint(lines[0], _dash_key_props(lines[0].glyph, line_keys),
                      sz, [], shape="shaft", ends=ends, legend=legend,
                      mark=ends_proxy.glyph)
        return [shaft, ends_proxy]
    if ptype in ("pcarrow", "pcbarrow") and lines and heads:
        cfg = None
        src = lines[0].data_source
        for cb in (getattr(src, "js_property_callbacks", None) or {}).get(
                "change:data", []):
            a = getattr(cb, "args", None) or {}
            if a.get("hr") is heads[0]:
                cfg = a
        if cfg is None:
            return None
        hp = None
        hcol = src.data.get(cfg.get("hpx")) if cfg.get("hpx") in \
            src.data else None
        for v in (list(hcol) if hcol is not None else []):
            try:
                v = float(v)
            except (TypeError, ValueError):
                continue
            if math.isfinite(v) and 0 < v < 10000:
                hp = v
                break
        try:
            ang, barb = float(cfg.get("ang")), float(cfg.get("barb"))
        except (TypeError, ValueError):
            return None
        if hp is None or not (math.isfinite(ang) and math.isfinite(barb)):
            return None
        props = _dash_key_props(lines[0].glyph, line_keys)
        if barb > 0:
            props.update(_dash_key_props(heads[0].glyph, (
                "fill_color", "fill_alpha")))
        return [paint(lines[0], props, hp, rends, shape="head",
                      ends=2 if ptype == "pcbarrow" else 1, legend=legend,
                      angle=ang, barb=barb)]
    if ptype == "rarea" and areas:
        props = _dash_key_props(areas[0].glyph, (
            "fill_color", "fill_alpha", "hatch_pattern", "hatch_color",
            "hatch_alpha"))
        if outs:
            props.update(_dash_key_props(outs[0].glyph, line_keys))
        else:
            props["line_width"] = 0.0
        return [paint(areas[0], props, 1.0, rends, shape="rect",
                      legend=legend)]
    return None


def _dash_key_painter(fig, legend, ptypes=None):
    """Paint *legend*'s marker keys at the marker's size and angle (WP-43
    LT-21, D-43-04.c, ruling D69): each renderer of an item whose glyph is
    a ``Scatter`` of one constant size, marker and angle is keyed by a key
    proxy in 42-02's form -- a legend-only ``GlyphRenderer`` on the layer's
    own source and view filter, its coordinates NaN, named
    ``__dash_keyproxy``, tagged ``["dash_key_proxy", <layer name>]``, its
    ``visible`` linked to the layer's -- whose ``Scatter`` paints with
    :data:`_DASH_KEY_PAINT_JS`.  A layer 42-02 already gave a proxy (a
    colorvar layer) keeps it, its glyph swapped and its colours kept, so no
    layer has two.  A legend whose keys are all painted markers is as wide
    as its widest marker (legend_keys_truth.json mk_*, mk_symx: twoway's
    marker key is its marker's width, whatever symxsize() says) and as
    tall as its tallest marker, not symysize() (S3 batch 7:
    legend_keyrow_truth.json s_cols1_symy6), and any other legend's key
    box at least as tall as its markers; a weighted layer's key is its own
    size (``_dash_wsize_base``: twoway draws it whatever the weights).
    WP-43 PIC-11: an item whose layer's
    plot type (*ptypes*, ``{id(renderer): type}``) is one of
    ``_DASH_KEY_SHAPES`` is keyed in twoway's shape by
    :func:`_dash_key_shape`, in the legend's symxsize() box.  Returns the
    number of keys painted."""
    from bokeh.core.properties import value
    from bokeh.models import CustomJS, Scatter
    painted, widths, marker_only, seen = 0, [], True, set()
    # Each item's key for _dash_legend_key_boxes (WP-43 LT-21): a painted
    # marker's ("marker", size, line width), a shape's ("shape", the end
    # markers' outer half size, its painters), else ("other",).
    info = {}
    legend._dash_key_info = info
    for it in list(getattr(legend, "items", None) or ()):
        rends = list(it.renderers or ())
        # order(1 2 1) shares one item between its rows: painted once.
        if not rends or id(it) in seen:
            continue
        seen.add(id(it))
        info[id(it)] = ("other",)
        reals = [getattr(r, "_dash_key_for", None) or r for r in rends]
        kinds = {(ptypes or {}).get(id(x)) for x in reals}
        if len(kinds) == 1 and next(iter(kinds)) in _DASH_KEY_SHAPES:
            shaped = _dash_key_shape(fig, legend, next(iter(kinds)), reals)
            if shaped:
                it.renderers = shaped
                painted += len(shaped)
                marker_only = False
                ov, cbs = 0.0, []
                for p in shaped:
                    cb = (getattr(p.glyph, "defs", None) or {}).get(
                        "@dash_key")
                    if cb is None:
                        continue
                    cbs.append(cb)
                    if (cb.args or {}).get("shape") == "ends":
                        lw = _dash_spec_value(p.glyph.line_width)
                        ov = max(ov, (float(p.glyph.size) + (
                            float(lw) if isinstance(lw, (int, float))
                            and math.isfinite(lw) else 0.0)) / 2)
                info[id(it)] = ("shape", ov, cbs)
                continue
        out, item_markers, item_sizes = [], True, []
        for r in rends:
            real = getattr(r, "_dash_key_for", None) or r
            # A layer painted in this legend already (lastlabel()'s fresh
            # item for a repeated key): its one proxy, never a second.
            done = getattr(real, "_dash_key_proxy", None)
            if done is not None and getattr(done, "_dash_key_painted",
                                            False):
                dg = done.glyph
                lw = _dash_spec_value(dg.line_width)
                lw = float(lw) if isinstance(lw, (int, float)) and \
                    math.isfinite(lw) else 0.0
                widths.append(float(dg.size) + lw)
                item_sizes.append((float(dg.size), lw))
                out.append(done)
                continue
            g = getattr(r, "glyph", None)
            if getattr(r, "_dash_key_box", False):
                # A graph family's bar or slice swatch: a rect the key
                # box's size, its outline inside its edge, as Stata
                # draws it (pairs pie-over, pie-s2color: Bokeh draws an
                # area's key a tenth of the box inside it on every side).
                cb = CustomJS(code=_DASH_KEY_PAINT_JS, args={
                    "real": r, "mk": "circle", "angle": 0.0,
                    "shape": "rect", "legend": legend})
                out.append(_dash_key_proxy(fig, r, Scatter(
                    x=value(float("nan")), y=value(float("nan")),
                    size=1.0, marker="@dash_key", defs={"@dash_key": cb},
                    **_dash_key_props(g))))
                painted += 1
                item_markers = False
                continue
            ok = (isinstance(g, Scatter)
                  and (getattr(r, "_dash_key_marker", False)
                       or (not getattr(r, "_dash_key_glyph", False)
                           and not _dash_is_swatch(r)))
                  and str(getattr(g, "angle_units", "rad")) == "rad")
            size = _dash_spec_value(g.size) if ok else None
            # A weighted layer's key is its own size, whatever the weights
            # (legend_keys_truth.json wt_marker, wt_large).
            if ok and (size is None or isinstance(size, str)):
                size = getattr(real, "_dash_wsize_base", None)
            mk = _dash_spec_value(g.marker) if ok else None
            ang = _dash_spec_value(g.angle) if ok else None
            if not (ok and isinstance(size, (int, float))
                    and not isinstance(size, bool) and math.isfinite(size)
                    and 0 < size < 10000 and mk in _DASH_KEY_PAINT_MARKERS
                    and isinstance(ang, (int, float))
                    and not isinstance(ang, bool)
                    and math.isfinite(float(ang))):
                out.append(r)
                item_markers = False
                continue
            props = _dash_key_props(g)
            cb = CustomJS(code=_DASH_KEY_PAINT_JS, args={
                "real": real, "mk": str(mk), "angle": float(ang)})
            glyph = Scatter(x=value(float("nan")), y=value(float("nan")),
                            size=float(size), marker="@dash_key",
                            defs={"@dash_key": cb}, **props)
            # 42-02's colorvar proxy keeps its colours (the series colour
            # 42-02 chose: props read from it), its glyph swapped.
            proxy = _dash_key_proxy(fig, real, glyph)
            lw = props.get("line_width", 0.0)
            lw = float(lw) if isinstance(lw, (int, float)) and \
                math.isfinite(lw) else 0.0
            widths.append(float(size) + lw)
            item_sizes.append((float(size), lw))
            painted += 1
            out.append(proxy)
        it.renderers = out
        marker_only = marker_only and item_markers
        if item_markers and item_sizes:
            info[id(it)] = ("marker", max(z for z, _w in item_sizes),
                            max(w for _z, w in item_sizes))
    if painted and marker_only:
        # S3 batch 7 (D80): a legend of markers is as tall as its tallest
        # marker, not symysize() (legend_keyrow_truth.json s_cols1_symy6,
        # s_cols1_symy20: twoway's marker key row is its text's height);
        # _dash_legend_key_boxes trims a smaller marker's canvas.
        w = max(1, int(round(max(widths))))
        legend.glyph_width = w
        legend.glyph_height = w
    elif widths:
        legend.glyph_height = max(int(legend.glyph_height or 1),
                                  int(math.ceil(max(widths))))
    return painted


def _dash_tabs_keys_hook(models):
    """The tab strips' keyboard script (WP-31 K6, D-54e) for the
    document's ``document_ready`` hooks: one ``CustomJS`` named
    ``dash_tabs_keys`` over every ``Tabs`` under *models*, running the
    fixed ``_DASH_TABS_KEYS_JS``; ``[]`` when there is none.  Both modes
    call it on the finished layout."""
    from bokeh.models import CustomJS, Tabs
    tabs, seen = [], set()
    for root in models or ():
        refs = root.references() if hasattr(root, "references") else ()
        for m in refs:
            if isinstance(m, Tabs) and m.id not in seen:
                seen.add(m.id)
                tabs.append(m)
    if not tabs:
        return []
    return [CustomJS(name="dash_tabs_keys", args={"tabs": tabs},
                     code=_DASH_TABS_KEYS_JS)]


def _dash_join_key(source, sort_keys, col):
    """One join key per row of *source*, read from the column *col* of
    *sort_keys*; None when *col* is empty.

    A saved source carries each row's position in the renderer's frame
    (``__dash_row__``); a served one its frame label (``index``).  Ids are
    bounds-checked, and a label the keys lack is refused.

    Raises:
        ValueError: no such column, no row identity, or an id that is not
            a row.
    """
    if not col:
        return None
    rank = (sort_keys or {}).get(col)
    if rank is None:
        raise ValueError("dash: the join-order column %s is not in the data."
                         % str(col)[:40])
    data = getattr(source, "data", None) or {}
    if _ROW_ID_COLUMN in data:
        try:
            ids = np.asarray(data[_ROW_ID_COLUMN], dtype=float)
        except (TypeError, ValueError):
            raise ValueError("dash: a layer's row ids are not numbers.")
        if ids.size and (not bool(np.isfinite(ids).all())
                         or bool((ids != np.floor(ids)).any())
                         or bool((ids < 0).any())
                         or bool((ids >= len(rank)).any())):
            raise ValueError("dash: a layer's row id is not a row of the "
                             "data.")
        return rank.to_numpy(dtype=float)[ids.astype(np.int64)]
    if "index" in data:
        key = rank.reindex(list(data["index"])).to_numpy(dtype=float)
        if bool(np.isnan(key).any()):
            raise ValueError("dash: a layer's row label is not a row of the "
                             "data.")
        return key
    raise ValueError("dash: a layer's source carries no row identity to read "
                     "its join key by.")


def _dash_contour_panel_spec(g, key, total=False):
    """The graph *g* as one by() panel draws its contour layers (WP-37
    TR-13).

    Under by(), dash.ado runs twoway__contour_gen once per by() group, as
    twoway runs it per panel, and writes the layer's ``contour_gen`` as
    ``{"panels": [{"key": [..], "grid": ..}, ..], "total": ..}`` (keys
    written by ``_dash_fit_panel_key``).  This is a copy of *g* whose
    contour and contourline plots carrying such an object carry, as
    ``options["contour_gen"]``, the grid of the entry whose key equals
    *key* (``_dash_by_key_of``: numbers equal as floats, text as text) --
    or, with *total*, the ``"total"`` grid -- and no ``contour_gen`` when
    there is none, so dash's own fit draws that panel.  *g* itself when no
    plot carries a panels object (a flat object is left as it is).  Both
    render modes call it; the served app copies it by source.
    """
    if not isinstance(g, dict):
        return g
    plots = g.get("plots") or []

    def _pan(p):
        if not isinstance(p, dict) or str(
                p.get("type", "")).lower() not in _DASH_CONTOUR_TYPES:
            return None
        o = p.get("options")
        cg = o.get("contour_gen") if isinstance(o, dict) else None
        return cg if isinstance(cg, dict) and "panels" in cg else None

    def _same(stored, want):
        if not isinstance(stored, list) or not isinstance(want, list) \
                or len(stored) != len(want):
            return False
        for a, b in zip(stored, want):
            if isinstance(a, dict):
                raw = a.get("s")
                if not isinstance(raw, list) or not all(
                        isinstance(t, int) and not isinstance(t, bool)
                        and 0 <= t < 256 for t in raw):
                    return False
                if not isinstance(b, str) or bytes(raw).decode(
                        "utf-8", "replace") != b:
                    return False
            elif isinstance(a, (int, float)) and not isinstance(a, bool):
                if isinstance(b, str) or float(a) != float(b):
                    return False
            else:
                return False
        return True

    if not any(_pan(p) is not None for p in plots):
        return g
    new = []
    for p in plots:
        cg = _pan(p)
        if cg is not None:
            got = None
            if total:
                got = cg.get("total")
            elif key is not None:
                pan = cg.get("panels")
                for e in pan if isinstance(pan, list) else []:
                    if isinstance(e, dict) and _same(e.get("key"), key):
                        got = e.get("grid")
                        break
            opts = {k: v for k, v in p["options"].items()
                    if k != "contour_gen"}
            if isinstance(got, dict):
                opts["contour_gen"] = got
            p = dict(p, options=opts)
        new.append(p)
    return dict(g, plots=new)
