"""dash_render_axes.py -- a part of dash's renderer: axes, ticks, grids, scales and ranges.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations

# Fractional-polynomial fits are drawn on this grid by BOTH fpfit and fpfitci.
# They used 200 and 150 respectively, over different x-ranges, so the same
# curve drawn two ways did not overlay.
# fpfit/fpfitci evaluate at the distinct observed x values, exactly as Stata
# does -- this is a cap for resource exhaustion, not a grid size: it only
# keeps a pathological dataset from drawing a line of a million points.
# nlsw88 has 1546 distinct x values, which the old cap silently replaced
# with a 1000-point linspace.
_FP_GRID_MAX = 20000

# Stata's fit-line grid: n() defaults to 100 and the points run from the
# observed minimum to the observed maximum --
# x_i = min + (i-1)*(max-min)/(n-1), from ado/base/_/_gs_x_create.ado.
# dash used 200 points and padded the range by 10% on each side, so its fit
# line extended past the data where Stata's stops at it.
_FIT_GRID = 100

# lpoly's rule-of-thumb bandwidth (WP-29 P0.7, _lpoly_rot_detail).  Stata
# computes the kernel constant C_{0,p}(K) of Fan and Gijbels by TRAPEZOID
# quadrature on a fixed grid per kernel: (half-width, points).
_LPOLY_ROT_GRID = {"epanechnikov": (math.sqrt(5.0), 101), "gaussian": (5.0, 101),
                   "cosine": (0.5, 41), "epan2": (1.0, 81), "biweight": (1.0, 81),
                   "parzen": (1.0, 81), "rectangle": (1.0, 81),
                   "triangle": (1.0, 81)}


#: The %tc instants (ms after 01jan1960) after which Stata's %tC counts
#: one more second: the 27 leap seconds through 2016, measured with
#: Cofc() (test/fixtures/data_locale_truth.json leap.table, WP-31 G2).
_STATA_LEAP_SECONDS_TC_MS: tuple = (
    394416000000, 410313600000, 441849600000, 473385600000,
    504921600000, 536544000000, 568080000000, 599616000000,
    631152000000, 678412800000, 709948800000, 741484800000,
    804643200000, 883612800000, 946771200000, 978307200000,
    1025568000000, 1057104000000, 1088640000000, 1136073600000,
    1183334400000, 1230768000000, 1451692800000, 1546387200000,
    1656720000000, 1751328000000, 1798848000000)


#: WP-44 DG-6: the page's twins of :func:`_dash_tc_from_tC` and
#: :func:`_dash_tC_from_tc` (Stata milliseconds), for the axis finisher
#: alone: concatenated after _DASH_AXIS_FINISH_JS's date prefix, never into
#: _DASH_DATE_UNITS_JS (which rides on every date column's transform).
#: The table is _STATA_LEAP_SECONDS_TC_MS, written in at import.
_DASH_LEAP_SECONDS_JS = r"""
const DASH_LEAP_TC = @@DASH_LEAP_TC@@;
// %tc ms of a %tC value (cofC): a second less per leap second counted.
function dash_tc_from_tC(v) {
    v = Number(v);
    if (!isFinite(v)) return v;
    let k = 0;
    for (let i = 0; i < DASH_LEAP_TC.length; i++) if (v >= DASH_LEAP_TC[i] + 1000 * (i + 1)) k = i + 1;
    return v - 1000 * k;
}
// %tC of %tc ms (Cofc): a second more per leap second at or before it.
function dash_tC_from_tc(t) {
    t = Number(t);
    if (!isFinite(t)) return t;
    let k = 0;
    for (let i = 0; i < DASH_LEAP_TC.length; i++) if (t >= DASH_LEAP_TC[i]) k = i + 1;
    return t + 1000 * k;
}
""".replace("@@DASH_LEAP_TC@@", json.dumps(list(_STATA_LEAP_SECONDS_TC_MS)))


def _dash_units_to_axis(values, kind):
    """Stata values of a date *kind* (fractions allowed) as epoch ms: the
    page's ``dash_axis_value_of``, a column in one call.  The inverse of
    :func:`_dash_date_units`, for the positions a computed layer draws on a
    date axis: ``%td`` days times 86,400,000 after 01jan1960, ``%tc``/``%tC``
    milliseconds after 01jan1960, and a period kind placed at its period's
    start, a fraction of a period linearly between that start and the next
    (``%tm`` 492.5 is 2001-01-16 12:00).  NaN where the value is missing,
    not a number, or outside Stata's dates, and for an unknown kind.
    Returns a float64 array."""
    try:
        v = np.asarray(values, dtype=float)
    except (TypeError, ValueError):
        v = np.asarray(pd.to_numeric(pd.Series(list(values), dtype=object),
                                     errors="coerce"), dtype=float)
    v = np.atleast_1d(v).astype(float)
    if kind not in _DASH_DATE_UNIT_KINDS:
        return np.full(v.shape, np.nan)
    return np.asarray(_dash_js_map("dash_axis_value_of", v.ravel(), kind,
                                   arrays="numpy"),
                      dtype=float).reshape(v.shape)


def _dash_stata_number_of(ms, kind):
    """The Stata number of *kind* at epoch-ms position *ms*: the page's
    ``dash_stata_number_of``, the scalar inverse of
    :func:`_dash_literal_to_ms` (a period floored, a ``%td`` fraction
    kept), for every position a browser can draw.  None for a value that
    is not finite, past ``_DASH_JS_MS_LIMIT``, or a kind outside the fixed
    set (WP-30 P1.23a).  Never raises."""
    try:
        x = float(ms)
    except (TypeError, ValueError, OverflowError):
        return None
    return _dash_js_memo("dash_stata_number_of", x,
                         kind if isinstance(kind, str) else None)


def _dash_axis_numbers(options, key):
    """The axis numbers a layer's ``yaxis()`` or ``xaxis()`` (*key*) names,
    as sorted distinct strings: ``["1"]`` when it names none (WP-31 C10b).

    dash.ado writes ``"1"``, ``"2"`` or ``"1 2"`` (its ``axes`` kind sorts
    and drops repeats: twoway's ``yaxis(2 1)`` and ``yaxis(1 1)`` are
    ``1 2`` and ``1``); a spec written by hand is read the same way.  Every
    reader of a layer's axis asks ``"2" in`` this list, never ``== "2"``,
    so a layer on both axes counts on each.  ``_dash_axis_tokens`` is the
    axis-label tokenizer, a different thing."""
    raw = (options or {}).get(key, "1") if isinstance(options, dict) else "1"
    toks = str("1" if raw is None else raw).split()
    return sorted(set(toks), key=lambda t: (len(t), t)) or ["1"]


def _dash_axis_nos(opts, letter):
    """The axis numbers a layer's ``yaxis()``/``xaxis()`` (*letter* ``"y"``
    or ``"x"``) names, as sorted distinct ints 1-9 (WP-31 C10c, over
    :func:`_dash_axis_numbers`); a token that is no whole number 1-9 counts
    as axis 1, and *opts* that is not a dict as no option: ``[1]``."""
    if not isinstance(opts, dict):
        return [1]
    out = set()
    for tok in _dash_axis_numbers(opts, letter + "axis"):
        try:
            n = int(str(tok))
        except ValueError:
            n = 1
        out.add(n if 1 <= n <= 9 else 1)
    return sorted(out) or [1]


def _dash_axis_no(opts, letter):
    """The one axis a layer's *letter* option puts it on, for a reader that
    wants one: the lowest of :func:`_dash_axis_nos` -- a layer on several
    axes draws once, on the scale they share (WP-31 C10b/C10c), which
    axis 1 carries when it is among them."""
    return min(_dash_axis_nos(opts, letter))


def _dash_axis_groups(plots, letter):
    """``{axis number: lowest number of its group}`` for every axis of
    *letter* a layer of *plots* names, axis 1 always included (WP-31
    C10c).  A layer naming several axes joins them into ONE scale, and every
    layer on any of them joins it too (measured,
    test/fixtures/axes_n_truth.json ``ties``: ``yaxis(1 3)`` beside
    ``yaxis(3)`` and ``yaxis(2)`` draws axes 1 and 3 on one scale, 0-15906,
    and axis 2 on its own; ``yaxis(2 3)`` ties 2 and 3 alone).  The groups
    are the connected sets of that relation."""
    parent = {1: 1}

    def _find(n):
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    for p in plots or ():
        if not isinstance(p, dict):
            continue
        nos = _dash_axis_nos(p.get("options"), letter)
        for n in nos:
            parent.setdefault(n, n)
        for n in nos[1:]:
            a, b = _find(nos[0]), _find(n)
            if a != b:
                parent[max(a, b)] = min(a, b)
    return {n: _find(n) for n in sorted(parent)}


def _dash_axisn_value(graph_opts, letter, n, family):
    """The text of ``<letter><family>(..., axis(n))`` for axis *n* of
    *letter* (*family* title, label, tick, line or scale): dash's
    ``ylabel2``-style key for n == 2, the graph's ``axisn`` object for 3-9
    (WP-31 C10c; dash.ado writes ``{"y3": {"label": ...}, ...}``, an
    mlabel as ``mlab``, WP-31 D1b); ``""``
    when absent or of the wrong shape."""
    go = graph_opts if isinstance(graph_opts, dict) else {}
    if n == 2:
        v = go.get(f"{letter}{family}2", "")
        return v if isinstance(v, str) else ""
    axisn = go.get("axisn")
    if not isinstance(axisn, dict):
        return ""
    entry = axisn.get(f"{letter}{n}")
    if not isinstance(entry, dict):
        return ""
    v = entry.get(family, "")
    return v if isinstance(v, str) else ""


def _dash_axis_side_default(letter, number, used=None, alt=False):
    """The side axis *number* of *letter* sits on among the axis numbers
    *used* of that letter (default ``(1, 2)``), as twoway places them
    (WP-31 C10c, measured in test/fixtures/axes_n_truth.json ``sides``):
    with three or more every axis is on the first side (left; below for
    x), stacked outward in number order; with two the lower-numbered is on
    the first side and the other opposite (axes 1 and 3: 3 on the right;
    2 and 3: 2 on the left); with one, the first side.  *alt* swaps the
    first side (``alt_yaxes``/``alt_xaxes``, WP-30 P1.2a)."""
    if letter == "y":
        first, other = ("right", "left") if alt else ("left", "right")
    else:
        first, other = ("above", "below") if alt else ("below", "above")
    nos = sorted({int(u) for u in (used if used is not None else (1, 2))}
                 | {int(number)})
    if len(nos) != 2:
        return first
    return other if int(number) == nos[1] else first


def _dash_range_canonical(fig, letter, name):
    """The name the layers of the range *name* of *fig* are drawn under:
    ``"default"`` when it is the figure's own range (an axis tied to axis 1),
    else the lowest-numbered extra range holding the same object (axes
    tied to each other, WP-31 C10c), else *name*."""
    if name == "default":
        return name
    extra = getattr(fig, "extra_%s_ranges" % letter, None) or {}
    rng = extra.get(name)
    if rng is None:
        return name
    if rng is getattr(fig, letter + "_range", None):
        return "default"
    for other in sorted(extra, key=lambda k: (len(k), k)):
        if extra[other] is rng:
            return other
    return name


def _dash_layer_axis_names(plot, key):
    """``(axis_no, [names])``: the axis number one layer draws on for
    *key* (``"xvar"`` or ``"yvar"``) and the variables it draws there, or
    ``(None, [])`` for a literal layer (WP-30 P1.23a, D-35a).  On x: a
    univariate layer's ``var``, a pc layer's ``x1var``/``x2var``, else
    ``xvar``; on y: a range layer's ``yvar1``/``yvar2``, a pc layer's
    ``y1var``/``y2var``, else ``yvar`` (a univariate layer draws nothing on
    y: ``[]`` with the axis kept out by ``None``).  *key* is the physical
    axis: a horizontal layer's names there are those of the other role,
    its axis number the physical option (WP-30 P1.9a)."""
    if not isinstance(plot, dict):
        return (None, [])
    ptype = str(plot.get("type", "")).lower()
    if ptype in _DASH_LITERAL_TYPES:
        return (None, [])
    phys = "x" if key == "xvar" else "y"
    opts = plot.get("options") or {}
    if not isinstance(opts, dict):
        opts = {}
    # A layer on several axes (yaxis(1 2)) is on axis 1's scale when 1 is
    # among them, which the others read then (WP-31 C10b); else on its
    # lowest (WP-31 C10c).
    axis_no = _dash_axis_no(opts, phys)
    letter = _dash_role_letter(plot, phys)
    key = letter + "var"
    if ptype in _DASH_UNIVARIATE_TYPES:
        if letter == "y":
            return (None, [])
        keys = ("var",)
    elif ptype in _DASH_PC_TYPES:
        keys = (letter + "1var", letter + "2var")
    elif ptype in _DASH_RANGE_TYPES and letter == "y":
        keys = ("yvar1", "yvar2")
    elif ptype in _DASH_RANGEPT_TYPES and letter == "y":
        # WP-31 B1: twoway ranges y over all three (y3xview_g.ranges).
        keys = ("yvar1", "yvar2", "yvar")
    else:
        keys = (key,)
    names = [str(plot.get(k, "") or "") for k in keys]
    return (axis_no, [n for n in names if n])


def _dash_axis_vars(plots, axis_no=1):
    """``(xv, yv)``: the variables a figure's axes number *axis_no* are
    named and formatted by, read per letter from the first non-literal
    layer on that axis (WP-30 P1.23a, TR-35.2).  A univariate layer
    (histogram, kdensity) draws its variable on x and its density on y,
    so its ``var`` is the x variable and y has none (WP-29 P0.8); a range
    layer's y is ``yvar1``, a pc layer's ``x1var``/``y1var``.  With no such
    layer: the first layer's answer for axis 1, ``""`` for axis 2.
    """
    def _first(letter):
        for p in plots or []:
            if not isinstance(p, dict):
                continue
            ptype = str(p.get("type", "")).lower()
            if ptype in _DASH_LITERAL_TYPES:
                continue
            opts = p.get("options") or {}
            if not isinstance(opts, dict):
                opts = {}
            if int(axis_no) not in _dash_axis_nos(opts, letter):
                continue
            role = _dash_role_letter(p, letter)
            if ptype in _DASH_UNIVARIATE_TYPES:
                return ((p.get("var", "") or p.get("xvar", "") or "")
                        if role == "x" else "")
            if role == "x":
                return p.get("xvar", "") or p.get("x1var", "") or ""
            if ptype in _DASH_RANGEPT_TYPES:
                # WP-31 B1: the range's first end, as for a range layer;
                # yvar is its marker (y3).
                return p.get("yvar1", "") or ""
            return (p.get("yvar", "") or p.get("yvar1", "")
                    or p.get("y1var", "") or "")
        return None

    xv, yv = _first("x"), _first("y")
    if axis_no != 1:
        return (xv or "", yv or "")
    p0 = (plots or [{}])[0] or {}
    if str(p0.get("type", "")).lower() in _DASH_UNIVARIATE_TYPES:
        d0 = (p0.get("var", "") or p0.get("xvar", "") or "", "")
    else:
        d0 = (p0.get("xvar", "") or "", p0.get("yvar", "") or "")
    if _dash_is_horizontal(p0):
        d0 = (d0[1], d0[0])
    return (d0[0] if xv is None else xv, d0[1] if yv is None else yv)


def _dash_axis_format_text(raw, first=False):
    """The format word a ``format()``, ``xvarformat()`` or
    ``yvarformat()`` argument names, or ``""`` (WP-30 P1.5, TR-18.3).

    Measured (StataNow 19.5, 03oct2026): twoway reads ``format("%9.2f")``
    and ``format(\x60"%9.1f"')`` as the quoted word, ``format(%9.2f
    %9.1f)`` as its LAST word and ``xvarformat(%9.2f %9.1f)`` as its
    FIRST (*first*).  A word is cut to 61 characters, so a longer one
    still fails ``_dash_fmt_parse`` and is written in ``%9.0g``.  Never
    raises."""
    if not isinstance(raw, str):
        return ""
    text = raw.strip()
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        text = text[1:-1].strip()
    elif (len(text) >= 4 and text.startswith("\x60\"")
          and text.endswith("\"'")):
        text = text[2:-2].strip()
    words = text.split()
    if not words:
        return ""
    return (words[0] if first else words[-1])[:61]


def _dash_layer_tick_format(plot, dim, numeric_formats, date_vars):
    """``(fmt, by_option)``: the display format twoway labels the *dim*
    (``"x"`` or ``"y"``) axis with when *plot* is the layer that axis
    takes its format from (WP-30 P1.5, TR-18.4).

    twoway writes an axis in its first view's serset column format
    (axis.class, plotregion.class ``dimformat``), measured 03oct2026: a
    layer's own ``xvarformat()``/``yvarformat()`` wins (*by_option*
    True); literal layers, the fits and kdensity are ``%9.0g``; a
    histogram's height is ``%6.4g``; lowess and fpfit write y in
    ``%9.0g``; a range layer's y is ``yvar1``'s and a pc layer's axes
    ``y1var``/``x1var``'s; every other layer its own variables'.  A date
    variable gives ``""`` (its axis keeps its date writer), and so does a
    ``%6.4g`` or lowess/fpfit ``%9.0g`` row whose source variable on *dim*
    is a date; the fits and kdensity write ``%9.0g`` on a date too, as
    twoway labels them (WP-44 AX-18)."""
    if not isinstance(plot, dict):
        return ("", False)
    opts = plot.get("options") or {}
    if isinstance(opts, dict):
        own = _dash_axis_format_text(opts.get(dim + "varformat"), first=True)
        if own:
            return (own, True)
    numeric_formats = numeric_formats or {}
    date_vars = date_vars or {}
    # A variable's own format ("" for a date), and a fixed format that a
    # date source variable voids.
    _of = (lambda name: "%9.0g" if not name else
           ("" if name in date_vars else
            (numeric_formats.get(name) or "%9.0g")))
    _fixed = (lambda fmt, name: "" if name and name in date_vars else fmt)

    ptype = str(plot.get("type", "")).lower()
    xv = plot.get("xvar", "") or ""
    yv = plot.get("yvar", "") or ""
    if ptype in _DASH_LITERAL_TYPES:
        return ("%9.0g", False)
    if ptype in (
            # BEGIN table types.plain_number_format (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
            "lfit", "qfit", "lfitci", "qfitci", "lpoly", "lpolyci", "kdensity",
            # END table types.plain_number_format
            ):
        # WP-44 AX-18: %9.0g on a date too, as twoway labels it.
        return ("%9.0g", False)
    if ptype == "histogram":
        v = plot.get("var", "") or xv
        return ((_of(v) if dim == "x" else _fixed("%6.4g", v)), False)
    if ptype in ("lowess", "fpfit", "fpfitci"):  # types: y_format_fit
        return ((_of(xv) if dim == "x" else _fixed("%9.0g", yv)), False)
    if ptype in _DASH_RANGE_TYPES or ptype in _DASH_RANGEPT_TYPES:
        # A range-point layer's y is its first end too (WP-31 B1).
        if dim == "x":
            return (_of(xv), False)
        return (_of(plot.get("yvar1", "") or yv), False)
    if ptype in _DASH_PC_TYPES:
        return (_of(plot.get(dim + "1var", "") or ""), False)
    return (_of(xv if dim == "x" else yv), False)


def _dash_axis_tick_formats(plots, numeric_formats, date_vars=None):
    """``{"x": (fmt, by_option), "y": ..., "x2": ..., "y2": ...}``: the
    display format each axis is labelled in (WP-30 P1.5, TR-18.5), and
    ``"y3"``..``"x9"`` for an axis 3-9 a layer names (WP-31 C10c).

    twoway's several-layer rule, measured 03oct2026: of the layers on an
    axis, grouped by the axis they use in the other dimension, the axis
    takes the first layer of the group whose first layer comes last
    (``(scatter mpg length) (scatter mpg weight, yaxis(2))`` labels x in
    weight's format).  With one axis in the other dimension that is the
    first layer.  An axis no layer draws on gives ``("", False)``.  Pure;
    S21, S49 and S51 reuse it."""
    layers = []
    for i, p in enumerate(plots or []):
        if not isinstance(p, dict):
            continue
        opts = p.get("options") or {}
        if not isinstance(opts, dict):
            opts = {}
        # Every axis number the layer names (WP-31 C10b: yaxis(1 2) is on
        # both); a layer is grouped by the first it names in the other
        # dimension.
        xa = _dash_axis_numbers(opts, "xaxis")
        ya = _dash_axis_numbers(opts, "yaxis")
        layers.append((i, p, xa, ya))
    out = {}
    # Axes 1 and 2 always have an entry; 3-9 when a layer names them
    # (WP-31 C10c).
    used = {t for _i, _p, xa, ya in layers for t in xa + ya}
    nums = ["1", "2"] + [str(k) for k in range(3, 10) if str(k) in used]
    for dim, other in (("x", "y"), ("y", "x")):
        for n in nums:
            key = dim if n == "1" else dim + "2"
            chosen = _dash_format_layer_of(layers, dim, n)
            if chosen is None:
                out[key] = ("", False)
                continue
            # A horizontal layer's format on *dim* is its other role's
            # (WP-30 P1.9a).
            out[key] = _dash_layer_tick_format(
                chosen, _dash_role_letter(chosen, dim), numeric_formats,
                date_vars)
    return out


def _dash_axis_format_layer(plots, dim, n="1"):
    """The plot of *plots* that axis *n* (``"1"`` .. ``"9"``) of *dim*
    (``"x"`` or ``"y"``, physical) takes its format from, as twoway picks
    it (:func:`_dash_axis_tick_formats`), or None when no layer is on it
    (WP-44 AX-18)."""
    layers = []
    for i, p in enumerate(plots or []):
        if not isinstance(p, dict):
            continue
        opts = p.get("options") or {}
        if not isinstance(opts, dict):
            opts = {}
        layers.append((i, p, _dash_axis_numbers(opts, "xaxis"),
                       _dash_axis_numbers(opts, "yaxis")))
    return _dash_format_layer_of(layers, dim, str(n))


def _dash_mark_date_axes(fig, x_kind, y_kind, x2_kind=None, y2_kind=None):
    """Remember on *fig* the Stata date kind of each of its axes, the
    second ones included (WP-30 P1.23a), so the axis options -- xline(),
    xscale(range()), xlabel(), xtick() -- read a number given for a date
    axis in the variable's unit.  Python attributes, never serialised."""
    fig._dash_date_kinds = (x_kind or None, y_kind or None)
    fig._dash_date_kinds2 = (x2_kind or None, y2_kind or None)


def _dash_unmark_date_axis(fig, axis):
    """Remove the date kind of *fig*'s axis *axis* (``"x2"``, ``"y2"`` or
    an axis 3-9's name), so its layers draw dates in Stata units: a log
    second axis of dates (WP-44 AX-18)."""
    if axis in ("x2", "y2"):
        kinds = list(getattr(fig, "_dash_date_kinds2", None) or (None, None))
        kinds[0 if axis == "x2" else 1] = None
        fig._dash_date_kinds2 = tuple(kinds)
        return
    kn = getattr(fig, "_dash_date_kinds_n", None)
    if isinstance(kn, dict):
        kn.pop(axis, None)


def _dash_axis_date_kind(fig, axis):
    """The date kind *fig*'s ``"x"``, ``"y"``, ``"x2"`` or ``"y2"`` axis
    was drawn with, or an axis 3-9's (``"y3"`` .. ``"x9"``, WP-31 C10e);
    None for any other name."""
    if axis in ("x", "y"):
        kinds = getattr(fig, "_dash_date_kinds", None) or (None, None)
        return kinds[0] if axis == "x" else kinds[1]
    if axis in ("x2", "y2"):
        kinds = getattr(fig, "_dash_date_kinds2", None) or (None, None)
        return kinds[0] if axis == "x2" else kinds[1]
    # Axes 3-9 (WP-31 C10e): marked by _dash_add_secondary_axes.
    return (getattr(fig, "_dash_date_kinds_n", None) or {}).get(axis)


def _dash_axis_positions(values, kind):
    """Numbers given for an axis, as positions on it.

    On a date axis (*kind* set) a number is a value of the variable, in its
    unit -- days for %td, milliseconds for %tc, periods for %tw, %tm, %tq
    and %th, years for %ty -- as twoway reads ``xline(14979)``, which it
    draws at 04jan2001.  The axis is epoch milliseconds, so each is
    converted through ``_stata_dates_to_datetime``, all at once.  One that
    is no date Stata shows (``display %td 2936550`` prints the number) is
    None; on a numeric axis every number is itself and anything else None.

    Returns:
        A list of floats and Nones, one per value.
    """
    vals = []
    for v in values:
        try:
            f = float(v)
        except (TypeError, ValueError, OverflowError):
            f = math.nan
        vals.append(f)
    if not kind:
        return [None if math.isnan(f) else f for f in vals]
    if not vals:
        return []
    with warnings.catch_warnings():
        # The loader's count of values outside the range is about data;
        # the axis option's own note names these.
        warnings.simplefilter("ignore")
        ms = _dash_float_values(_stata_dates_to_datetime(
            pd.Series(vals, dtype="float64"), kind))
    return [None if math.isnan(m) else float(m) for m in ms]


def _dash_spec_units(spec):
    """The date kind of a coordinate *spec* (a str, a dict or a Bokeh
    ``Field``) drawn through dash's own date-units transform, else None
    (WP-30 P1.23a, TR-35.8).  Never raises."""
    try:
        from bokeh.models import CustomJSTransform
        if isinstance(spec, dict):
            t = spec.get("transform")
        else:
            t = getattr(spec, "transform", None)
        if not isinstance(t, CustomJSTransform):
            return None
        for tag in (t.tags or []):
            if isinstance(tag, str) and tag.startswith(_DASH_DATE_UNITS_TAG):
                k = tag[len(_DASH_DATE_UNITS_TAG):]
                if k in _STATA_DATE_KINDS:
                    return k
    except Exception:  # noqa: BLE001 -- never raises
        return None
    return None


def _dash_layer_in_axis_units(fig, renderers, annotations, plot, date_vars,
                              cache=None):
    """Draw a raw layer's date fields in their Stata units on each axis of
    *fig* that is no date axis, through ``_dash_date_transform`` (WP-30
    P1.23a, D-35d).  The source keeps epoch ms.  Only a raw layer (not a
    literal, not a computed type), only a property whose axis has no date
    kind, only a field holding one of the layer's own date variables (or
    a dash jitter/label column made from them when the layer's variables
    on that letter share one kind); every Glyph variant and the layer's
    LabelSet and Arrow annotations; never a spec with a transform or a
    value.  Returns how many properties it transformed."""
    computed = frozenset({
            # BEGIN table types.date_computed (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
            "lfit", "qfit", "lfitci", "qfitci", "lowess", "lpoly", "lpolyci", "fpfit",
            "fpfitci", "histogram", "kdensity", "mspline", "mband",
            # END table types.date_computed
            })
    if getattr(fig, "_dash_date_kinds", None) is None or not date_vars:
        return 0
    if not isinstance(plot, dict):
        return 0
    ptype = str(plot.get("type", "")).lower()
    if ptype in _DASH_LITERAL_TYPES or ptype in computed:
        return 0
    own = {}
    for letter in ("x", "y"):
        _a, names = _dash_layer_axis_names(plot, letter + "var")
        kinds = {n: date_vars.get(n) for n in names}
        kinds = {n: k for n, k in kinds.items() if k in _STATA_DATE_KINDS}
        ks = set(kinds.values())
        one = (ks.pop() if len(ks) == 1 and len(kinds) == len(names)
               else None)
        own[letter] = (kinds, one)
    derived = {"x": (_DASH_JITTER_X, _DASH_MLABEL_X),
               "y": (_DASH_JITTER_Y, _DASH_MLABEL_Y)}
    # D80 batch 6: an unsorted rarea's outline columns hold its x's and
    # its bounds' values, each read as its variable is.
    _oc = _DASH_RAREA_OUTLINE_COLS
    _ocv = ({_oc[0]: plot.get("xvar"), _oc[1]: plot.get("yvar1"),
             _oc[2]: plot.get("xvar"), _oc[3]: plot.get("yvar2")}
            if ptype == "rarea" else {})

    def _kind_of(field, letter):
        kinds, one = own[letter]
        if field in kinds:
            return kinds[field]
        if field in _ocv:
            return kinds.get(_ocv[field])
        if one and any(field.startswith(p) for p in derived[letter]):
            return one
        return None

    count = 0

    def _convert(model, props, letter, range_name):
        nonlocal count
        axis = letter if range_name == "default" else range_name
        if _dash_axis_date_kind(fig, axis):
            return
        for prop in props:
            if prop not in model.properties():
                continue
            spec = getattr(model, prop)
            if isinstance(spec, dict) and ("transform" in spec
                                           or "value" in spec):
                continue
            if getattr(spec, "transform", None) is not None:
                continue
            field = _dash_spec_field(spec)
            if not field:
                continue
            kind = _kind_of(field, letter)
            if not kind:
                continue
            setattr(model, prop, {"field": field,
                                  "transform": _dash_date_transform(kind,
                                                                    cache)})
            count += 1

    from bokeh.models import Arrow, Glyph, LabelSet
    for r in renderers or []:
        if getattr(r, "glyph", None) is None or _dash_is_swatch(r):
            continue
        for attr in ("glyph", "selection_glyph", "nonselection_glyph",
                     "hover_glyph", "muted_glyph"):
            g = getattr(r, attr, None)
            if not isinstance(g, Glyph):
                continue
            _convert(g, _DASH_X_COORDS, "x",
                     getattr(r, "x_range_name", "default"))
            _convert(g, _DASH_Y_COORDS, "y",
                     getattr(r, "y_range_name", "default"))
    for a in annotations or []:
        if isinstance(a, LabelSet):
            xs, ys = ("x",), ("y",)
        elif isinstance(a, Arrow):
            xs, ys = ("x_start", "x_end"), ("y_start", "y_end")
        else:
            continue
        _convert(a, xs, "x", getattr(a, "x_range_name", "default"))
        _convert(a, ys, "y", getattr(a, "y_range_name", "default"))
    return count


def _dash_axis_unit_format(plots, axis, date_vars, formats):
    """The date format a mixed *axis* (``"x"``, ``"y"``, ``"x2"``,
    ``"y2"``) is labelled in, or ``""`` (WP-30 P1.23a, D-35e): S18's
    first-layer rule with each date variable's own format passed as a
    number format, so a raw date first gives its ``%t`` format and an
    lfit, kdensity or literal first stays numbers.  Pure."""
    fake = {v: _dash_date_fmt((formats or {}).get(v), k)
            for v, k in (date_vars or {}).items() if k in _STATA_DATE_KINDS}
    try:
        fmt, by_opt = _dash_axis_tick_formats(plots, fake, {})[axis]
    except (KeyError, TypeError, ValueError):
        return ""
    if not by_opt and fmt and _dash_fmt_kind(fmt) == "t":
        return fmt
    return ""


def _dash_grid_dims(layout):
    """``(rows, cols)`` of a ``layout(rows cols)`` grid, each at least 1, or
    None when the layout is not that form.

    ASCII digits only, nine at most, and ASCII blanks.  The grid readers used
    ``int()`` on ``str.split()``: it reads ``1_000``, ``+5`` and full-width
    digits and splits at an ideographic space, while the cell count that
    bounds the grid (``_dash_layout_cells``) read none of those, so such a
    grid went unmeasured and was built at full size -- layout(1_000 1_000)
    was a 1,000 x 1,000 grid in both modes.  One reading for all three now.
    """
    m = re.fullmatch(r"(\d{1,9})\s+(\d{1,9})",
                     str(layout or "").strip(_DASH_ASCII_BLANKS), re.ASCII)
    if not m:
        return None
    return max(1, int(m.group(1))), max(1, int(m.group(2)))


#: A lone second axis's options, and the first axis's they become (the
#: minor ones since WP-31 D1).
_DASH_LONE_AXIS_OPTIONS = {"y": ("ytitle", "ylabel", "yscale", "ytick",
                                 "yline", "ymtick", "ymlabel"),
                           "x": ("xtitle", "xlabel", "xscale", "xtick",
                                 "xline", "xmtick", "xmlabel")}

#: dash's second-axis options: what an axis(2) copy of ytitle(), ylabel(),
#: yscale(), ytick() and yline() (x too) is written as (WP-29 P0.5), and
#: of ymtick() and ymlabel() (WP-31 D1).
_DASH_AXIS2_KEYS = {"y": ("ytitle2", "ylabel2", "yscale2", "ytick2", "yline2",
                          "ymtick2", "ymlabel2"),
                    "x": ("xtitle2", "xlabel2", "xscale2", "xtick2", "xline2",
                          "xmtick2", "xmlabel2")}

#: A number as twoway's ``axis(integer)`` reads it: an optional sign, digits
#: with an optional point, or a point and digits, and an optional exponent.
_DASH_AXIS_NUM_RE = re.compile(r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?")


def _dash_axis_number(arg):
    """The axis ``axis(arg)`` names, as twoway's ``_axisnum`` reads it
    (``syntax [, AXis(integer 1)]``, WP-29 P0.5): *arg* when it is a whole
    number within Stata's integer bounds, -2147483648 .. 2147483647, else
    1 -- a blank, a word, a fraction, a missing value or a number past the
    bounds is axis 1, silently (measured: ``axis(2.5)``, ``axis(a)``,
    ``axis(1e300)`` and ``axis(2147483648)``).  The twin of dash_parse.mata's
    ``_dash_axis_num`` for a spec that did not come through dash.ado, so it
    reads decimal forms only (``inf``, ``nan``, ``1_0`` and Stata's hex
    ``1.0x+1`` are 1 here; dash.ado routes the hex form before any spec
    exists).  Never raises; returns an ``int``."""
    s = str(arg if arg is not None else "").strip()
    if len(s) > 400 or not _DASH_AXIS_NUM_RE.fullmatch(s):
        return 1
    try:
        v = float(s)
    except (ValueError, OverflowError):
        return 1
    if not math.isfinite(v) or v != math.floor(v) \
            or not -2147483648 <= v <= 2147483647:
        return 1
    return int(v)


def _dash_axis_word(tok):
    """``(is an axis word, typed in lower case, its argument)`` of one
    sub-option word: ``ax``, ``axi`` or ``axis`` then ``(``, as twoway's
    ``AXis()`` declaration admits; a word in capitals (``AXIS(2)``) is an
    axis word twoway refuses, ``(True, False, ...)``."""
    if "(" not in tok:
        return False, False, ""
    name = tok.split("(", 1)[0].strip()
    low = name.lower()
    if not 2 <= len(low) <= 4 or not "axis".startswith(low):
        return False, False, ""
    arg = tok[tok.index("(") + 1:]
    if arg.endswith(")"):
        arg = arg[:-1]
    return True, name == low, arg


def _dash_axis_words(toks):
    """``(axis, place)`` the sub-option words *toks* name: the first axis
    word typed in lower case gives the axis (``_dash_axis_number``) and its
    place; ``(1, None)`` with none.  ``(None, None)`` when twoway refuses
    the words -- a second axis word, or one in capitals -- so the caller
    leaves the option as typed (dash.ado's check refuses it)."""
    axis, place = 1, None
    for i, t in enumerate(toks):
        is_ax, lower, arg = _dash_axis_word(t)
        if not is_ax:
            continue
        if not lower or place is not None:
            return None, None
        axis, place = _dash_axis_number(arg), i
    return axis, place


def _dash_route_axis_titles(spec):
    """The spec with ytitle(..., axis(2))/xtitle(..., axis(2)) moved to
    ytitle2()/xtitle2() and an axis(1) word dropped (WP-28 B3).

    dash.ado routes these in Mata before its repeat merge
    (_dash_route_axis2); this is the renderer's own twin for a spec that
    did not come through it.  The axis is read from the first axis word
    typed in lower case (``ax``, ``axi`` or ``axis``, WP-29 P0.5) by
    twoway's number rule (``_dash_axis_number``): axis 1 drops the word,
    axis 2 routes, any other axis -- and a second axis word or one in
    capitals, which twoway refuses -- leaves the title as it is.  The raw
    value is kept with its other sub-options.  An explicit ytitle2()
    already present wins and the routed copy is dropped with a note.  Both
    loaders call this BEFORE _dash_lone_second_axes, so a lone axis(2)
    graph's routed title becomes its one axis's title.  Returns a new
    dict; a spec of the wrong shape is returned as it came.
    """
    if not isinstance(spec, dict) or not isinstance(spec.get("graphs"), list):
        return spec
    changed = False
    graphs = []
    for g in spec["graphs"]:
        go = g.get("graph_options") if isinstance(g, dict) else None
        if not isinstance(go, dict):
            graphs.append(g)
            continue
        new_go = dict(go)
        for side in ("y", "x"):
            raw = new_go.get(f"{side}title")
            if not isinstance(raw, str):
                continue
            cut = _textbox_split_point(raw)
            if cut < 0:
                continue
            head, tail = raw[:cut].rstrip(), raw[cut + 1:]
            toks = _dash_by_tokens(tail.strip())
            ax, place = _dash_axis_words(toks)
            if place is None or ax not in (1, 2):
                continue
            rest = [t for i, t in enumerate(toks) if i != place]
            value = head + (", " + " ".join(rest) if rest else "")
            if ax == 1:
                new_go[f"{side}title"] = value
            else:
                new_go.pop(f"{side}title")
                if f"{side}title2" in new_go:
                    _dash_warn_once(
                        ("route", str(go.get("name", "")), side),
                        "dash: %stitle(..., axis(2)) and %stitle2() both "
                        "given; %stitle2() is drawn" % (side, side, side))
                else:
                    new_go[f"{side}title2"] = value
            changed = True
        if new_go != go:
            g = dict(g)
            g["graph_options"] = new_go
        graphs.append(g)
    if not changed:
        return spec
    out = dict(spec)
    out["graphs"] = graphs
    return out


def _dash_route_line_copies(raw):
    """``(first, second, changed)``: the copies of one yline()/xline()
    value on each axis, joined ``", "`` as dash.ado joins copies.

    dash.ado joins a repeated yline() with a comma between the copies
    (_dash_rep_merge, "X"); after a comma a position starts the next copy
    (as ``_dash_refline_instances`` reads them).  Each copy is routed on its
    own: axis(1) drops the word, axis(2) moves the copy, any other axis or
    a refused axis word leaves it as typed on the first axis.
    """
    # The copies as _dash_refline_copies cuts them (WP-30 P1.21a): a copy
    # starts at any run of positions, ``10(5)40`` included.
    copies = [[pos] + subs for pos, subs in _dash_refline_copies(raw)]
    first, second, changed = [], [], False
    for parts in copies:
        subs = _dash_by_tokens(" ".join(parts[1:]))
        ax, place = _dash_axis_words(subs)
        text = ", ".join(parts)
        if place is not None and ax in (1, 2):
            rest = [t for i, t in enumerate(subs) if i != place]
            text = parts[0] + (", " + " ".join(rest) if rest else "")
            changed = True
            if ax == 2:
                second.append(text)
                continue
        first.append(text)
    return ", ".join(first), ", ".join(second), changed


def _dash_route_axis_options(spec):
    """The spec with ylabel(), ytick(), yscale() and yline() (x too) moved to
    the axis their ``axis(#)`` names (WP-29 P0.5).

    dash.ado routes every axis option in Mata before its repeat merge
    (_dash_route_axis2); this is the renderer's twin for a spec that did
    not come through it, as ``_dash_route_axis_titles`` is for the titles.
    The axis is the first axis word typed in lower case (``ax``, ``axi``,
    ``axis``), read by twoway's number rule (``_dash_axis_number``):
    axis 1 drops the word, axis 2 writes the option as ylabel2(), ytick2(),
    yscale2() or yline2() with its other words, and any other axis -- or a
    second axis word, or one in capitals, which twoway refuses -- leaves it
    as typed.  A label's or tick's words are read after the comma that
    starts its sub-options (``_dash_axis_head_split``), so a label holding
    "axis(2)" is text; a scale's are all its words; a line's copies are
    routed one by one (``_dash_route_line_copies``).  An explicit second
    key already given wins over a routed label, tick or scale, with a note
    (as ytitle2() does); routed line copies join it.  Pure and linear:
    returns a new dict, never modifies the caller's, and returns a spec of
    the wrong shape as it came.  Both loaders call it between
    ``_dash_route_axis_titles`` and ``_dash_lone_second_axes``.
    """
    if not isinstance(spec, dict) or not isinstance(spec.get("graphs"), list):
        return spec
    changed = False
    graphs = []
    for g in spec["graphs"]:
        go = g.get("graph_options") if isinstance(g, dict) else None
        if not isinstance(go, dict):
            graphs.append(g)
            continue
        new_go = dict(go)
        name = str(go.get("name", ""))
        for side in ("y", "x"):
            for fam in ("label", "tick", "scale"):
                key = side + fam
                raw = new_go.get(key)
                if not isinstance(raw, str):
                    continue
                if fam == "scale":
                    head, toks = "", _dash_by_tokens(raw.strip())
                else:
                    head, tail = _dash_axis_head_split(raw)
                    if not tail:
                        continue
                    parts = _dash_by_tokens_commas(tail[1:])
                    if any(p.strip() for p in parts[1:]):
                        continue        # a second comma: twoway refuses it
                    toks = _dash_by_tokens(parts[0].strip())
                ax, place = _dash_axis_words(toks)
                if place is None or ax not in (1, 2):
                    continue
                rest = " ".join(t for i, t in enumerate(toks) if i != place)
                value = rest if fam == "scale" else (
                    head.rstrip() + (", " + rest if rest else ""))
                if ax == 1:
                    new_go[key] = value
                else:
                    new_go.pop(key)
                    if isinstance(new_go.get(key + "2"), str) \
                            and new_go[key + "2"].strip():
                        _dash_warn_once(
                            ("route", name, key),
                            "dash: %s(..., axis(2)) and %s2() both given; "
                            "%s2() is drawn" % (key, key, key))
                    else:
                        new_go[key + "2"] = value
            key = side + "line"
            raw = new_go.get(key)
            if isinstance(raw, str) and raw.strip():
                first, second, moved = _dash_route_line_copies(raw)
                if moved:
                    if first:
                        new_go[key] = first
                    else:
                        new_go.pop(key)
                    if second:
                        had = new_go.get(key + "2")
                        new_go[key + "2"] = (
                            had + ", " + second
                            if isinstance(had, str) and had.strip()
                            else second)
        if new_go != go:
            g = dict(g)
            g["graph_options"] = new_go
            changed = True
        graphs.append(g)
    if not changed:
        return spec
    out = dict(spec)
    out["graphs"] = graphs
    return out


def _dash_unused_second_axis_notes(graph):
    """``[(key, text)]``: one note per second-axis option of *graph* that no
    layer can use (WP-29 P0.5, SD-3).

    ytitle2(), ylabel2(), yscale2(), ytick2() and yline2() -- and the
    routed ``ytitle(..., axis(2))`` forms they hold -- style the axis a
    ``yaxis(2)`` layer draws on; with no such layer there is nothing to
    style (twoway refuses the axis(2) forms, r(198), which dash.ado does;
    dash's own *2 spellings are accepted and named here).  Pure, decided
    from the spec alone, so both modes raise it at build time: the saved
    renderer as it builds its figures, the served app's builder in
    ``ServerAppBuilder._plan_graph_notes``.  The key is
    ``("axis2-unused", graph name, option)`` for ``_dash_warn_once``.
    """
    if not isinstance(graph, dict):
        return []
    go = graph.get("graph_options")
    if not isinstance(go, dict):
        return []
    plots = graph.get("plots")
    plots = plots if isinstance(plots, list) else []
    name = str(go.get("name", "") or "")
    out = []
    for d in ("y", "x"):
        on = {n for p in plots if isinstance(p, dict)
              for n in _dash_axis_nos(p.get("options"), d)}
        if 2 not in on:
            for key in _DASH_AXIS2_KEYS[d]:
                v = go.get(key)
                if isinstance(v, str) and v.strip():
                    out.append((
                        ("axis2-unused", name, key),
                        "dash: graph '%s': %s() (%s(..., axis(2))) is not "
                        "drawn: no layer is on %saxis(2)."
                        % (_dash_display(name), key, key[:-1], d)))
        # Axes 3-9 (WP-31 C10c): dash.ado refuses these as twoway does;
        # a spec written another way is named here.
        for n in range(3, 10):
            if n in on:
                continue
            for fam in ("title", "label", "scale", "tick", "line"):
                if _dash_axisn_value(go, d, n, fam).strip():
                    key = f"{d}{fam}"
                    out.append((
                        ("axis2-unused", name, f"{key}{n}"),
                        "dash: graph '%s': %s(..., axis(%d)) is not drawn: "
                        "no layer is on %saxis(%d)."
                        % (_dash_display(name), key, n, d, n)))
    return out


def _dash_axis_option_slot(go, axisn, side, n, first):
    """``(box, key)`` where axis *n* of *side* keeps the option whose
    first-axis key is *first* (``ytitle``): *go* and ``ytitle`` for axis 1,
    *go* and ``ytitle2`` for axis 2, the ``axisn`` entry (copied into
    *axisn*) and ``title`` for 3-9; ``(None, None)`` for 3-9 with no
    *axisn* (WP-31 D9)."""
    if n == 1:
        return go, first
    if n == 2:
        return go, first + "2"
    if axisn is None:
        return None, None
    entry = axisn.get(f"{side}{n}")
    entry = dict(entry) if isinstance(entry, dict) else {}
    axisn[f"{side}{n}"] = entry
    # dash.ado writes an axis 3-9 mlabel as "mlab" (WP-31 D1b).
    return entry, ("mlab" if first[1:] == "mlabel" else first[1:])


def _dash_renumber_axis_options(go, axisn, side, mapping):
    """Move the options typed for each axis of *side* to the axis it is
    drawn as (WP-31 D9): *mapping* is ``{typed number: drawn number}``,
    *go* the graph options (changed in place) and *axisn* its copied
    ``axisn`` object (changed in place) or None.  Axis 1's options are the
    plain keys (``ytitle``), axis 2's dash's ``*2`` keys (``ytitle2``) and
    axes 3-9's the ``axisn`` entries (``{"y3": {"title": ...}}``).  An
    option of an axis no layer uses stays where it was typed; on an axis a
    renumbered one takes, it is kept only where that axis's own is blank
    (the lone axis's rule: a ``ytitle()`` beside a lone ``yaxis(2)`` is
    replaced by ``ytitle(..., axis(2))``), and its yline() copies are drawn
    beside the moved ones."""

    for first in _DASH_LONE_AXIS_OPTIONS[side]:
        vals = {}
        for t in mapping:
            box, k = _dash_axis_option_slot(go, axisn, side, t, first)
            if box is not None and k in box:
                vals[t] = box.pop(k)
        for t, d in mapping.items():
            v = vals.get(t)
            # A raw "" is deliberately moved (it is not blank):
            # ytitle2("") on a lone graph removes the one title.
            if not (isinstance(v, str) and v.strip()):
                continue
            box, k = _dash_axis_option_slot(go, axisn, side, d, first)
            if box is None:
                continue
            had = box.get(k)
            if first.endswith("line") and isinstance(had, str) \
                    and had.strip():
                # Each copy of yline() is a line of its own (WP-29 A8).
                box[k] = had + ", " + v
            else:
                box[k] = v


def _dash_renumber_text_axes(rec, remap):
    """An added_text record *rec* with its ``at_yaxis``/``at_xaxis`` moved
    to the number its axis is drawn as (*remap*: ``{side: {typed: drawn}}``,
    WP-31 D9b); a new dict, or *rec* itself when nothing moves or it is
    not a record."""
    if not isinstance(rec, dict):
        return rec
    out = rec
    for side, mapping in remap.items():
        k = "at_%saxis" % side
        n = rec.get(k, 1)
        if isinstance(n, bool) or not isinstance(n, int) or n not in mapping:
            continue
        if mapping[n] != n:
            if out is rec:
                out = dict(rec)
            out[k] = mapping[n]
    return out


def _dash_lone_second_axes(spec):
    """The spec with a graph's lone second axis drawn as its only axis.

    twoway draws a graph whose every layer is on yaxis(2) with ONE y axis,
    on the left, which the second axis's options style: measured
    24sep2026 from graph export svg, ``twoway scatter mpg weight, yaxis(2)``
    has one left axis titled "Mileage (mpg)", ``ytitle(T, axis(2))``
    titles it, ``yscale(log axis(2))`` makes it a log axis, and
    ``ytitle(T)`` is refused, r(198); ``xaxis(2)`` alone is drawn at the
    bottom.  dash drew a first axis over nothing and a second one for the
    layers (BUGS.md).  So when no layer of a graph is on the first axis of
    a side, its layers lose the yaxis(2)/xaxis(2) option and ytitle2(),
    ylabel2() and yscale2() (xtitle2() ...) become ytitle(), ylabel() and
    yscale() -- where one is given, it wins -- and both modes draw the one
    axis as they draw any first axis.  A lone axis 3-9 is drawn the same
    way, its options moved from the graph's ``axisn`` object (WP-31 C10c,
    measured: ``scatter mpg weight, yaxis(3)`` has one left axis).  Both
    loaders call this, before the spec is drawn or embedded.  Returns a new dict and never modifies the
    caller's; a spec of the wrong shape is returned as it came.

    D80 batch 2: when axis 1 is drawn later (``(scatter price weight,
    yaxis(2)) (scatter mpg weight)``), the copy gains ``"_dash_axis1_as":
    {"y": d}``, d the number axis 1 is drawn as, read by
    :func:`_dash_finish_secondary_axes`, and the ``"_dash_lone_from"``
    below for the axis drawn first: twoway's gridlines follow axis 1
    wherever it is drawn (axis_misc_truth.json ms12.swap*).

    WP-44 MS-12: when no layer of a side is on its axis 1, the copy's
    ``graph_options`` gains ``"_dash_lone_from": {"y": k}`` (``"x"``; both
    when both move), k the number of the axis drawn first -- an int, never
    user text -- which :func:`_dash_lone_axis_look` reads.
    """
    if not isinstance(spec, dict) or not isinstance(spec.get("graphs"), list):
        return spec
    changed = False
    graphs = []
    for g in spec["graphs"]:
        plots = g.get("plots") if isinstance(g, dict) else None
        if (not isinstance(plots, list) or not plots
                or not all(isinstance(p, dict) for p in plots)):
            graphs.append(g)
            continue
        # Each side's axes in order of first use (WP-31 D9): when the
        # first layer is not on axis 1, the axes are renumbered by first
        # use -- the first used is drawn as axis 1, the next as axis 2 --
        # and every option typed for an axis follows it (measured,
        # test/fixtures/axis2_move_truth.json first_used: twoway draws
        # (scatter mpg weight, yaxis(2)) (scatter price weight, yaxis(3))
        # with axis 2 on the left and 3 on the right, and axis 2 on the
        # left of (scatter price weight, yaxis(2)) (scatter mpg weight)).
        # A lone axis k >= 2 is the case of one axis (WP-31 C10c).  A
        # layer naming several axes of the side ties them; such a side is
        # left as it came.
        remap = {}
        lone = {}
        axis1 = {}
        for side in ("y", "x"):
            used, tied = [], False
            for p in plots:
                nos = _dash_axis_nos(p.get("options"), side)
                if len(nos) != 1:
                    tied = True
                    break
                if nos[0] not in used:
                    used.append(nos[0])
            if tied or not used:
                continue
            if 1 not in used:
                # WP-44 MS-12: no layer on axis 1 of the side -- the axis
                # drawn first keeps its own number's look (twoway draws
                # axis 2 and higher in *_nogrid; _dash_lone_axis_look).
                lone[side] = int(sorted(used)[0] if len(used) >= 3
                                 else used[0])
            if len(used) >= 3:
                # WP-31 D9b (measured, axis2_move_truth.json first_used
                # y123 ... y243): three or more axes are drawn in number
                # order whatever order the layers first use them.
                order = sorted(used)
            elif used[0] == 1:
                continue
            else:
                order = used
            mapping = {t: d + 1 for d, t in enumerate(order)}
            if all(t == d for t, d in mapping.items()):
                continue
            if mapping.get(1, 1) != 1:
                # D80 batch 2 (axis_misc_truth.json ms12.swap*): axis 1
                # drawn later keeps axis 1's look, its gridlines
                # (_dash_axis1_grid), and the axis drawn first its own
                # number's, none (_dash_lone_axis_look).
                axis1[side] = int(mapping[1])
                lone[side] = int(order[0])
            remap[side] = mapping
        if not remap:
            graphs.append(g)
            continue
        g = dict(g)
        new_plots = []
        for p in plots:
            opts = p.get("options")
            if isinstance(opts, dict):
                p = dict(p)
                opts = dict(opts)
                for side, mapping in remap.items():
                    drawn = mapping[_dash_axis_nos(opts, side)[0]]
                    if drawn == 1:
                        opts.pop(side + "axis", None)
                    else:
                        opts[side + "axis"] = str(drawn)
                p["options"] = opts
            new_plots.append(p)
        g["plots"] = new_plots
        go = g.get("graph_options")
        if isinstance(go, dict):
            go = dict(go)
            axisn = go.get("axisn")
            axisn = dict(axisn) if isinstance(axisn, dict) else None
            for side, mapping in remap.items():
                _dash_renumber_axis_options(go, axisn, side, mapping)
            # WP-31 D9b (measured, axis2_move_truth.json text): an added
            # text() is placed on its axis's scale, so it moves with it.
            recs = go.get("added_text")
            if isinstance(recs, list):
                go["added_text"] = [_dash_renumber_text_axes(r, remap)
                                    for r in recs]
            if axisn is not None:
                go["axisn"] = {k: v for k, v in axisn.items() if v}
            if lone:
                go["_dash_lone_from"] = dict(lone)
            if axis1:
                go["_dash_axis1_as"] = dict(axis1)
            g["graph_options"] = go
        graphs.append(g)
        changed = True
    if not changed:
        return spec
    out = dict(spec)
    out["graphs"] = graphs
    return out


def _dash_lone_axis_look(fig, graph_opts, scheme=None):
    """A lone second axis's own look: no gridlines (WP-44 MS-12).

    twoway draws axis 2 and higher in the ``*_nogrid`` axis style
    (twowaygraph_g.class ``create_axes``: axis 1 is ``vertical_default``,
    every other ``vertical_nogrid``; ``style/axisstyle-vertical_nogrid.style``
    ``set draw_major_grid no``), so a graph whose every layer is on
    yaxis(2) has no y gridline (measured, test/fixtures/
    axis_misc_truth.json ``ms12.y2``, ``ms12.y3``, ``ms12.pci_y2``; and
    ``ms12.x2_stcolor`` for x).  :func:`_dash_lone_second_axes` draws such
    an axis as axis 1 and marks the graph ``"_dash_lone_from"``; here the
    grid of each marked dimension goes off when the scheme's axis-2 style
    (*scheme*, else the figure's) draws no major grid.  Called first in
    :func:`_dash_apply_axis_options`, so ``ylabel(, grid axis(2))`` still
    draws it (``ms12.y2_grid``).  A marker that is not a dict of
    ``"x"``/``"y"`` to an int 2-9 is ignored."""
    lone = graph_opts.get("_dash_lone_from") \
        if isinstance(graph_opts, dict) else None
    if not isinstance(lone, dict):
        return
    if scheme is None:
        scheme = getattr(fig, "_dash_scheme", None) or SchemeParser.fallback()
    styles = getattr(scheme, "axis_styles", None) or {}
    for side, grids, own in (("x", fig.xgrid, "horizontal_nogrid"),
                             ("y", fig.ygrid, "vertical_nogrid")):
        k = lone.get(side)
        if isinstance(k, bool) or not isinstance(k, int) or not 2 <= k <= 9:
            continue
        if not str(styles.get((side, 2)) or own).endswith("_nogrid"):
            continue
        for g in grids:
            g.grid_line_color = None
_DASH_SI_RID = _DASH_RP + "_si_rid"
_DASH_SI_PIN = _DASH_RP + "_si_pin"

# Bootstrap-compatible 12-column responsive grid CSS (db- prefix avoids
# conflicts if users have Bootstrap already loaded in their browser).
_DASH_GRID_CSS = """\
*,*::before,*::after{box-sizing:border-box}
.db-container{width:100%;padding-right:12px;padding-left:12px;margin:0 auto}
.db-row{display:flex;flex-wrap:wrap;margin-right:-8px;margin-left:-8px}
.db-row>[class*="db-col"]{padding-right:8px;padding-left:8px;min-width:0}
.db-col-1{flex:0 0 8.3333%;max-width:8.3333%}
.db-col-2{flex:0 0 16.6667%;max-width:16.6667%}
.db-col-3{flex:0 0 25%;max-width:25%}
.db-col-4{flex:0 0 33.3333%;max-width:33.3333%}
.db-col-5{flex:0 0 41.6667%;max-width:41.6667%}
.db-col-6{flex:0 0 50%;max-width:50%}
.db-col-7{flex:0 0 58.3333%;max-width:58.3333%}
.db-col-8{flex:0 0 66.6667%;max-width:66.6667%}
.db-col-9{flex:0 0 75%;max-width:75%}
.db-col-10{flex:0 0 83.3333%;max-width:83.3333%}
.db-col-11{flex:0 0 91.6667%;max-width:91.6667%}
.db-col-12{flex:0 0 100%;max-width:100%}
@media(min-width:576px){
.db-col-sm-1{flex:0 0 8.3333%;max-width:8.3333%}
.db-col-sm-2{flex:0 0 16.6667%;max-width:16.6667%}
.db-col-sm-3{flex:0 0 25%;max-width:25%}
.db-col-sm-4{flex:0 0 33.3333%;max-width:33.3333%}
.db-col-sm-5{flex:0 0 41.6667%;max-width:41.6667%}
.db-col-sm-6{flex:0 0 50%;max-width:50%}
.db-col-sm-7{flex:0 0 58.3333%;max-width:58.3333%}
.db-col-sm-8{flex:0 0 66.6667%;max-width:66.6667%}
.db-col-sm-9{flex:0 0 75%;max-width:75%}
.db-col-sm-10{flex:0 0 83.3333%;max-width:83.3333%}
.db-col-sm-11{flex:0 0 91.6667%;max-width:91.6667%}
.db-col-sm-12{flex:0 0 100%;max-width:100%}
}
@media(min-width:768px){
.db-col-md-1{flex:0 0 8.3333%;max-width:8.3333%}
.db-col-md-2{flex:0 0 16.6667%;max-width:16.6667%}
.db-col-md-3{flex:0 0 25%;max-width:25%}
.db-col-md-4{flex:0 0 33.3333%;max-width:33.3333%}
.db-col-md-5{flex:0 0 41.6667%;max-width:41.6667%}
.db-col-md-6{flex:0 0 50%;max-width:50%}
.db-col-md-7{flex:0 0 58.3333%;max-width:58.3333%}
.db-col-md-8{flex:0 0 66.6667%;max-width:66.6667%}
.db-col-md-9{flex:0 0 75%;max-width:75%}
.db-col-md-10{flex:0 0 83.3333%;max-width:83.3333%}
.db-col-md-11{flex:0 0 91.6667%;max-width:91.6667%}
.db-col-md-12{flex:0 0 100%;max-width:100%}
}
@media(min-width:992px){
.db-col-lg-1{flex:0 0 8.3333%;max-width:8.3333%}
.db-col-lg-2{flex:0 0 16.6667%;max-width:16.6667%}
.db-col-lg-3{flex:0 0 25%;max-width:25%}
.db-col-lg-4{flex:0 0 33.3333%;max-width:33.3333%}
.db-col-lg-5{flex:0 0 41.6667%;max-width:41.6667%}
.db-col-lg-6{flex:0 0 50%;max-width:50%}
.db-col-lg-7{flex:0 0 58.3333%;max-width:58.3333%}
.db-col-lg-8{flex:0 0 66.6667%;max-width:66.6667%}
.db-col-lg-9{flex:0 0 75%;max-width:75%}
.db-col-lg-10{flex:0 0 83.3333%;max-width:83.3333%}
.db-col-lg-11{flex:0 0 91.6667%;max-width:91.6667%}
.db-col-lg-12{flex:0 0 100%;max-width:100%}
}
/* Cell heights keyed to a cell's span.  Every cell used to get the same
   height, so a narrow col-4 cell was as tall as a full-width col-12 one and
   looked stretched.  A min-height rather than a fixed height, so the cell
   still grows with its content and the layout stays responsive. */
.db-cell-h-sm{min-height:130px}
.db-cell-h-md{min-height:150px}
.db-cell-h-lg{min-height:170px}
@media(max-width:767px){
.db-cell-h-sm,.db-cell-h-md,.db-cell-h-lg{min-height:120px}
}
.db-section{margin-bottom:16px}
.db-filter-bar{align-items:center;margin-bottom:12px;padding:8px 0;\
border-bottom:1px solid #dee2e6}
.db-filter-bar .bk-input-group{margin-right:16px}
.db-title{font-family:sans-serif;font-size:1.5rem;font-weight:600;\
margin-bottom:4px;margin-top:0}
.db-subtitle{font-family:sans-serif;font-size:.9rem;color:#6c757d;\
margin-top:0;margin-bottom:12px}
.db-sidebar-col{border-right:1px solid #dee2e6;padding-right:16px}
.db-sidebar-label{font-family:sans-serif;font-size:.8rem;font-weight:600;\
color:#6c757d;text-transform:uppercase;letter-spacing:.05em;\
margin-bottom:12px;margin-top:8px;padding-bottom:4px;\
border-bottom:1px solid #dee2e6}
.db-sidebar-item{margin-bottom:16px}
.db-col-auto{flex:0 0 auto;max-width:100%}
"""


# ===========================================================================
# Region option helpers — parse plotregion() / graphregion() sub-options
# ===========================================================================

#: The opening of a scale option's range() sub-option under any of its
#: spellings (r, ra, ran, rang, range; axis_scale_options.sthlp:47-77),
#: not preceded by a letter, digit, underscore or dot, so ``xr(`` inside
#: another word is never read as one.  Its content runs to the matching
#: parenthesis: ``range(0(50)100)`` holds a numlist's own parentheses.
_DASH_SCALE_RANGE_RE = re.compile(r"(?<![\w.])(?:r|ra|ran|rang|range)\s*\(",
                                  re.I)


def _parse_scale_range(raw, option="yscale"):
    """The values an xscale()/yscale() ``range()`` asks the axis to include.

    twoway's rule (axis_scale_options.sthlp:144-148, 314-341): range() is a
    numlist of values the axis "be expanded to include", any count, any
    order; it "never narrows the scale of an axis or causes data to be
    omitted"; a missing value is ignored; ``r()`` is its abbreviation, and
    the rightmost range() wins.  This read two tokens as the axis's exact
    bounds (WP-28 B2): range(100) drew mpg's axis from 100 down to 41.

    The content is expanded by :func:`_dash_expand_numlist` (commas as
    blanks, bounded by ``_MAX_AXIS_TICKS``); ``.`` is dropped; any other
    token that is not a number is named once, in one text in both modes,
    and ignored.

    Args:
        raw:    The raw option value.
        option: The option's own name, for the note (``xscale``,
                ``yscale``, ``xscale2``, ``yscale2``, ``zscale``).

    Returns:
        A list of finite floats, in the order given; ``[]`` when there is no
        range() or it names no number.
    """
    text = str(raw or "")
    body = None
    for m in _DASH_SCALE_RANGE_RE.finditer(text):
        depth, i = 1, m.end()
        while i < len(text) and depth:
            depth += {"(": 1, ")": -1}.get(text[i], 0)
            i += 1
        if depth == 0:
            body = text[m.end():i - 1]
    if body is None:
        return []
    toks = [t for t in body.replace(",", " ").split() if t != "."]
    if not toks:
        return []
    vals, too_many, bad = _dash_expand_numlist(toks, limit=_MAX_AXIS_TICKS)
    if too_many:
        _dash_warn_once(
            ("scale", "range", option, "too_many"),
            "dash: %s(range()) lists more than %s values; it is ignored"
            % (option, format(_MAX_AXIS_TICKS, ",")))
        return []
    for tok in bad:
        _dash_warn_once(
            ("scale", "range", option, tok),
            "dash: %s(range()) ignores %s, which is not a number"
            % (option, _dash_display(tok)))
    return [float(v) for v in vals if math.isfinite(float(v))]


def _dash_scale_name(tok):
    """The canonical name of one xscale()/yscale() sub-option token, read
    with twoway's own table (:data:`_DASH_AXSCALE_SUBOPT_TABLE`; WP-30
    P1.18a): in lower case only, from each minimum to the full name, so
    ``rev`` is ``reverse``, ``r(1)`` ``range``, ``noli`` ``noline``,
    ``lc(red)`` ``lcolor`` and ``alt`` ``alternate``.  A word the table
    does not know is returned as typed (``OFF`` stays ``OFF``, ``re``
    ``re``) and is named; ``range`` needs its parentheses."""
    typed = str(tok).split("(", 1)[0].strip()
    canon = _dash_subopt_canon(typed, _DASH_AXSCALE_SUBOPT_TABLE)
    if canon is None:
        return typed
    if canon == "range" and "(" not in str(tok):
        return typed
    return canon


def _parse_axis_angle(raw: str) -> "float | None":
    """Extract angle sub-option from a Stata xlabel()/ylabel() option string.

    Looks for ``angle(#)`` or ``angle(name)`` within the raw axis option
    string and reads the value as twoway's axis labels read it (WP-30
    P1.18a, measured in StataNow 19.5): every anglestyle name of
    :data:`_DASH_ANGLESTYLES` by its full name, a number from -360 to 360,
    and anglestyle's abbreviations (:func:`_dash_style_word`, as every
    anglestyle site reads them) ``h`` to ``horizontal`` (0), ``v`` to
    ``vertical`` (90), ``rh`` to ``rhorizontal`` (180) and ``rv`` to
    ``rvertical`` (270) -- in lower case only.  ``Vertical``, ``r``,
    ``stacked``, ``forty`` and ``45deg`` are no angle (twoway notes them and
    draws 0); the caller decides that.

    Args:
        raw: Full xlabel()/ylabel() option value string.

    Returns:
        Angle in **radians** as float, or ``None`` if absent or unparseable.
    """
    import math as _math
    m = re.search(r'\bangle\s*\(\s*([^)]+)\s*\)', raw, re.IGNORECASE)
    if not m:
        return None
    val = m.group(1).strip()
    # The h/v/rh/rv abbreviations are anglestyle's own, read by
    # _dash_anglestyle_degrees for every site (WP-45 ST-5).
    deg = _dash_anglestyle_degrees(val)
    if deg is None:
        return None
    return _math.radians(deg)


def _compute_secondary_range(
    df: "pd.DataFrame",
    plots: list[dict],
    axis_key: str,
    var_key: str,
    axis_number: int = 2,
    padding_pct: float = 0.05,
) -> "tuple[float, float]":
    """Compute data min/max for all plot layers assigned to *axis_number*.

    Args:
        df:           Full graph DataFrame (after graph-level filter).
        plots:        List of plot spec dicts for this graph.
        axis_key:     ``"yaxis"`` or ``"xaxis"``.
        var_key:      ``"yvar"`` or ``"xvar"``.
        axis_number:  The secondary axis number (2).
        padding_pct:  Fractional padding added to each side of the range.

    Returns:
        ``(lo, hi)`` range with padding, or ``(0.0, 1.0)`` if no valid data.
    """
    vals: list[float] = []
    for plot in plots:
        opts = plot.get("options", {})
        if str(axis_number) not in _dash_axis_numbers(opts, axis_key):
            continue
        # A horizontal layer shows its other role on this axis (WP-30
        # P1.9a).
        varname = plot.get(_dash_role_letter(plot, var_key[0]) + "var", "")
        if varname and varname in df.columns:
            # A date in milliseconds, a missing one dropped: to_numeric
            # read a date in its own unit and a missing one as -9.2e18
            # (24sep2026).
            col = _dash_float_values(df[varname], coerce=True)
            vals.extend(col[~np.isnan(col)].tolist())
    if not vals:
        return 0.0, 1.0
    lo, hi = float(np.min(vals)), float(np.max(vals))
    span = hi - lo if hi != lo else 1.0
    return lo - padding_pct * span, hi + padding_pct * span


def _dash_range_pair(options: dict, layer: str, what: str
                     ) -> "tuple[float, float] | None":
    """``range(# #)`` as two finite numbers, low first, or None.

    twoway reads the two numbers in either order: ``twoway lfit mpg weight,
    range(6000 1000)`` plots the points range(1000 6000) plots, and
    ``twoway kdensity mpg, range(50 0)`` the curve range(0 50) plots
    (measured 23sep2026).  dash.ado refuses anything but a numlist of two
    numbers, r(198); a hand-written spec reaches here directly, so what
    cannot be read as two finite numbers is named and None returned --
    the caller then draws over its default span.  Only float() ever reads
    the text.
    """
    raw = str(options.get("range", "") or "").strip()
    if not raw:
        return None
    parts = raw.split()
    vals = None
    if len(parts) == 2:
        try:
            a, b = float(parts[0]), float(parts[1])
            # The span itself must be finite too: -1e308 to 1e308 is two
            # finite numbers whose difference is not, and np.linspace
            # would fill the grid with inf and nan.
            if math.isfinite(a) and math.isfinite(b) \
                    and math.isfinite(max(a, b) - min(a, b)):
                vals = (min(a, b), max(a, b))
        except (TypeError, ValueError):
            vals = None
    if vals is None:
        warnings.warn(
            f"dash: {layer} range({raw[:40]}) is not two numbers; "
            f"{what}.", UserWarning, stacklevel=3)
    return vals


def _fit_grid(x: "np.ndarray", options: dict,
              layer: str = "fit") -> "np.ndarray":
    """The x values a fitted line is drawn at, as Stata chooses them: the
    page's ``dash_fit_grid`` (``n()`` points, 100 by default, from the
    observed minimum to the maximum, or over ``range(# #)``, a ``.`` the
    data's own bound; twoway lfit, qfit, lfitci and qfitci; measured
    23sep2026: ``range(1000 6000)`` plots x = 1000, 3500, 6000; with
    atobs, WP-31 C4, every distinct observed x).  Python reads the
    options: n() (:func:`_stat_option_float`, named when unreadable),
    range() (:func:`_dash_range_arg`) and atobs."""
    atobs = bool(str((options or {}).get("atobs", "") or "").strip())
    n_pts = int(_stat_option_float(options, "n", float(_FIT_GRID), "fit",
                                   lo=1.0, hi=10000.0) or _FIT_GRID)
    rng = None if atobs else _dash_range_arg(
        options, x, layer, "drawing over the observed range of x")
    xa = np.asarray(x, dtype=float)
    return np.asarray(_dash_js("dash_fit_grid", xa[np.isfinite(xa)], n_pts,
                               rng, atobs, arrays="numpy"), dtype=float)


def _dash_range_arg(options: dict, x: "np.ndarray", layer: str = "fit",
                    what: str = "drawing over the observed range of x"):
    """range() as the page's ``dash_fit_grid`` takes it: ``[lo, hi]``, a
    ``.`` None (the data's own bound, WP-31 C10a; measured,
    test/fixtures/value_bounds_truth.json range.dot_hi and range.dot_lo),
    or None for no range().  One that cannot be read as two numbers (only a
    hand-written spec gets one: dash.ado refuses it) is named once and is
    no range; so is one that spans no finite width."""
    raw = str((options or {}).get("range", "") or "").strip()
    if not raw:
        return None
    parts = raw.split()
    vals = None
    if len(parts) == 2:
        try:
            vals = [None if p == "." else float(p) for p in parts]
        except (TypeError, ValueError):
            vals = None
    if vals is not None:
        xa = np.asarray(x, dtype=float)
        xa = xa[np.isfinite(xa)]
        ends = (float(np.min(xa)) if xa.size else 0.0,
                float(np.max(xa)) if xa.size else 0.0)
        a, b = (ends[i] if v is None else v for i, v in enumerate(vals))
        if not (math.isfinite(a) and math.isfinite(b)
                and math.isfinite(max(a, b) - min(a, b))):
            vals = None
    if vals is None:
        warnings.warn(
            f"dash: {layer} range({raw[:40]}) is not two numbers; "
            f"{what}.", UserWarning, stacklevel=3)
    return vals


def _fp_grid(x: "np.ndarray") -> "np.ndarray":
    """The x values a fractional-polynomial fit is evaluated at: the page's
    ``dash_fp_grid``, every distinct observed x (twoway fpfit and fpfitci
    use no grid; twoway__fpfit_serset.ado:20-21), an even grid of
    ``_FP_GRID_MAX`` points above that many.  A float array."""
    return np.asarray(_dash_js("dash_fp_grid", np.asarray(x, dtype=float),
                               _FP_GRID_MAX, arrays="numpy"), dtype=float)


def _dash_scale_factor(graph_opts):
    """scale(#) of *graph_opts* as a multiplier (WP-31 D5), or None when it
    is absent, 1 or unusable.  dash.ado has refused a negative value with
    twoway's words and dropped a word (twoway notes it and draws at 1), so
    anything else reaching here is ignored.  On a by() graph it is None:
    twoway ignores a scale() written beside by() (WP-41 BY-2,
    by_scale_range_truth.json S02 = S01); by(, scale()) acts through
    ``_dash_by_size_mult``."""
    if _dash_parse_by(str((graph_opts or {}).get("by", "") or ""),
                      warn=False)[0]:
        return None
    raw = str((graph_opts or {}).get("scale", "") or "").strip()[:64]
    if not raw:
        return None
    try:
        v = float(raw)
    except ValueError:
        return None
    if not math.isfinite(v) or v < 0 or v == 1.0:
        return None
    return v


def _dash_scale_columns(sources, factor):
    """Multiply dash's own derived marker-size columns (``__dash_wsize*``,
    the weighted markers) of *sources* by *factor*, once per source
    (WP-31 D5).  The served redraw rebuilds them unscaled after a move,
    so it calls this on the redrawn sources as the build did."""
    if not factor or factor == 1.0:
        return
    for src in sources or ():
        data = getattr(src, "data", None)
        if not isinstance(data, dict) or getattr(src, "_dash_scaled", None):
            continue
        new = {}
        for k, col in data.items():
            if str(k).startswith(_DASH_RP + "_wsize"):
                try:
                    new[k] = [v * factor if isinstance(v, (int, float))
                              and not isinstance(v, bool) else v
                              for v in col]
                except TypeError:
                    continue
        if new:
            src.data.update(new)
        src._dash_scaled = factor


def _dash_apply_scale(fig, factor, keep=None):
    """twoway's scale(#) (WP-31 D5): every drawn size of *fig* -- text,
    markers, line widths, tick lengths, standoffs, paddings and the legend's
    key geometry -- times *factor*, as twoway multiplies "the size of all
    text, markers and line widths" (measured, sizing_truth.json scale_15:
    title, tick labels, marker radius and strokes 1.5 x).  A post-pass over
    the finished figure, so every renderer path is covered; idempotent
    (``fig._dash_scaled``); ``fig._dash_scale`` records the factor.  Gaps
    between boxes are not scaled, nor are the legend's key, row and column
    gaps.  *factor* None or 1 does nothing.
    *keep* is a set of model ids left alone (WP-41 BY-2: a by() legend
    cell's keys also hold the panels' own renderers, scaled with their
    panels)."""
    if factor is None or factor == 1.0 or fig is None:
        return
    if getattr(fig, "_dash_scaled", None) is not None:
        return
    fig._dash_scaled = factor
    fig._dash_scale = factor
    from bokeh.models import (Axis, Grid, Title, Label, LabelSet, Legend,
                              Span, ColorBar, GlyphRenderer, Arrow)
    # S3 batch 11: each side's whole px carry their roundings outward.
    stack = _dash_stack_px(fig, factor, keep)

    def css(m, *props):
        for p in props:
            v = getattr(m, p, None)
            pt = OptionTranslator.css_to_pt(v)
            if pt is not None:
                setattr(m, p, OptionTranslator.css_pt(pt * factor))

    def num(m, *props):
        for p in props:
            v = getattr(m, p, None)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                setattr(m, p, v * factor)

    def whole(m, *props):
        for p in props:
            v = getattr(m, p, None)
            if (id(m), p) in stack:
                setattr(m, p, stack[(id(m), p)])
            elif isinstance(v, (int, float)) and not isinstance(v, bool):
                setattr(m, p, max(0, int(round(v * factor))))
            elif isinstance(v, (tuple, list)) and v and all(
                    isinstance(x, (int, float)) and not isinstance(x, bool)
                    for x in v):
                # WP-43 LT-10: a four-sided legend padding.
                setattr(m, p, tuple(max(0, int(round(x * factor)))
                                    for x in v))
            elif isinstance(v, dict) and v and set(v) <= {
                    "left", "right", "top", "bottom"} and all(
                    isinstance(x, (int, float)) and not isinstance(x, bool)
                    for x in v.values()):
                # S3 batch 2: a box's {left, right, top, bottom} padding
                # (a boxed title's, margin()'s), each side, as twoway
                # scales the whole box (title_box_truth.json t_box_scale,
                # t_marg_scale, t_or_scale: 1.5 times).
                setattr(m, p, {k: max(0, int(round(x * factor)))
                               for k, x in v.items()})

    cols = []
    for m in fig.references():
        if keep and id(m) in keep:
            continue
        if isinstance(m, Axis):
            css(m, "major_label_text_font_size", "axis_label_text_font_size")
            whole(m, "major_tick_in", "major_tick_out", "minor_tick_in",
                  "minor_tick_out", "axis_label_standoff",
                  "major_label_standoff")
            num(m, "axis_line_width", "major_tick_line_width",
                "minor_tick_line_width")
        elif isinstance(m, Grid):
            num(m, "grid_line_width", "minor_grid_line_width")
        elif isinstance(m, (Title, Label, LabelSet)):
            css(m, "text_font_size")
            num(m, "border_line_width", "x_offset", "y_offset")
            whole(m, "padding", "offset")
            # A Title's standoff keeps its sign: the row an in-band note
            # gives back is a negative one (S3 batch 5,
            # _dash_band_note_room); every other standoff is 0 or more.
            so = getattr(m, "standoff", None)
            if (id(m), "standoff") in stack:
                m.standoff = stack[(id(m), "standoff")]
            elif isinstance(so, (int, float)) and not isinstance(so, bool):
                m.standoff = int(round(so * factor))
        elif isinstance(m, Legend):
            # The key gap (label_standoff) and the row or column gap
            # (spacing, which a hole's track gap is too) stay: twoway's
            # scale() grows the keys, their texts and the box margin, not
            # the gaps, given or not (legend_place_truth.json
            # holes_1col_scale_0, gaps_*, by_scale: 40 SVG px row gap,
            # 140 column gap and 60 key gap at scale(1.5)).
            css(m, "label_text_font_size", "title_text_font_size")
            whole(m, "glyph_width", "glyph_height", "padding", "margin",
                  "label_width", "label_height")
            num(m, "border_line_width")
            # bmargin()'s move grows with its margin (S3 batch 3:
            # legend_box_truth.json bm_t20_sc, 1.5 times at scale(1.5)).
            _dash_legend_bm_scale(m, factor)
        elif isinstance(m, ColorBar):
            css(m, "major_label_text_font_size", "title_text_font_size")
            num(m, "bar_line_width", "major_tick_line_width",
                "border_line_width")
        elif isinstance(m, (Span, Arrow)):
            num(m, "line_width")
        elif isinstance(m, GlyphRenderer):
            for g in (m.glyph, m.nonselection_glyph, m.selection_glyph,
                      m.hover_glyph, m.muted_glyph):
                if g is None or isinstance(g, str):
                    continue
                # (A hexagon tile's size is in its axis's units, never
                # pixels: no scale touches it.)
                num(g, "line_width", "x_offset", "y_offset")
                if type(g).__name__ != "HexTile":
                    num(g, "size")
                css(g, "text_font_size")
                sz = getattr(g, "size", None)
                fld = sz if isinstance(sz, str) else (
                    sz.get("field") if isinstance(sz, dict) else
                    getattr(sz, "field", None))
                if isinstance(fld, str) and fld.startswith(_DASH_RP + "_wsize"):
                    cols.append(m.data_source)
    _dash_scale_columns(cols, factor)


#: The size props the width scale multiplies, by model class (the
#: maintainer's ruling of 01nov2026, DECISIONS D66: the graph is one
#: picture): ``css`` a font size, ``num`` a width, ``int`` a px count,
#: ``dash`` a dash pattern's lengths (twoway's dashes grow with the
#: picture: 64.8 units at 7.5 x 4.5 in, 108 at 12.5 x 7.5, measured
#: 13dec2026; by()'s own scale does not change them).
#: The same props ``_dash_apply_scale`` multiplies, and the box sizes of
#: by()'s label strips and colour keys (ColorBar padding and thickness).
_DASH_WIDTH_SCALE_PROPS = {
    "Axis": (("css", "major_label_text_font_size", "axis_label_text_font_size"),
             ("int", "major_tick_in", "major_tick_out", "minor_tick_in",
              "minor_tick_out", "axis_label_standoff", "major_label_standoff"),
             ("num", "axis_line_width", "major_tick_line_width",
              "minor_tick_line_width")),
    "Grid": (("num", "grid_line_width", "minor_grid_line_width"),
             ("dash", "grid_line_dash", "minor_grid_line_dash")),
    "Title": (("css", "text_font_size"),
              ("num", "border_line_width", "x_offset", "y_offset"),
              ("int", "padding", "standoff", "offset")),
    "Legend": (("css", "label_text_font_size", "title_text_font_size"),
               ("int", "glyph_width", "glyph_height", "label_standoff",
                "spacing", "padding", "margin", "label_width",
                "label_height"),
               ("num", "border_line_width")),
    "ColorBar": (("css", "major_label_text_font_size", "title_text_font_size"),
                 ("num", "bar_line_width", "major_tick_line_width",
                  "border_line_width"),
                 ("int", "padding", "label_standoff", "title_standoff")),
    # by()'s panel label strip: its thickness too (a colour key's length
    # and thickness follow the panels already).
    "LabelBox": (("int", "width", "height"),),
    "Span": (("num", "line_width"), ("dash", "line_dash")),
    "Arrow": (("num", "line_width"),),
    "Glyph": (("num", "line_width", "size"), ("css", "text_font_size"),
              ("dash", "line_dash")),
    # A marker label's offsets from its point, as a LabelSet's scaled
    # (WP-47 MS-15: the labels are a tagged Text glyph).
    "MarkerLabel": (("num", "x_offset", "y_offset"),),
    # A bar label's box (blabel(, box height() width() margin())) is the
    # glyph's padding: Stata's is a share of the graph, so it grows whole
    # (BUGS.md, 08dec2026).  A twoway marker label's box is left as it is.
    "BarLabel": (("num", "border_line_width"), ("int", "padding")),
    # The plot region's outline (WP-41 41-05: twoway's scales with the
    # picture as its axis lines do, P1: both 1.73 px at 1400).
    "Plot": (("num", "outline_line_width"),),
}


def _dash_width_scale_entries(models):
    """``[[model, prop, base, kind], ...]``: every fixed size the models
    under *models* draw (``_DASH_WIDTH_SCALE_PROPS``), each once, as its
    number (a font in pt), in a fixed order (a grid's children, then each
    plot's title, side panels, centre and renderers), so two builds of
    one graph write the same page.  A four-sided padding is a list of
    numbers (kind ``pair``) or a ``{side: number}`` dict (kind ``sides``,
    a boxed title's; S3 batch 2), but not on a box ``_DASH_TEXT_BOX_JS``
    fits.  A field spec (a per-row size) is left out, and so are the px
    counts of a key a span places."""
    from bokeh.models import (Axis, Grid, Title, Label, LabelSet, Legend,
                              Span, ColorBar, GlyphRenderer, Arrow, Plot,
                              GridPlot, LayoutDOM, BoxAnnotation)
    out, seen, order = [], set(), []
    # Each side-panel model's figure scale() (S3 batch 5: an axis title's
    # standoff takes out BokehJS's own padding at the picture's scale).
    scale_of = {}

    def walk(m):
        if m is None or id(m) in seen:
            return
        seen.add(id(m))
        order.append(m)
        if isinstance(m, GridPlot):
            for ch in m.children:
                walk(ch[0])
        elif isinstance(m, Plot):
            walk(m.title)
            sc = getattr(m, "_dash_scale", None)
            for side in ("above", "below", "left", "right", "center"):
                for x in getattr(m, side, None) or ():
                    scale_of.setdefault(id(x), sc)
                    walk(x)
            for r in m.renderers:
                walk(r)
        elif isinstance(m, GlyphRenderer):
            for g in (m.glyph, m.nonselection_glyph, m.selection_glyph,
                      m.hover_glyph, m.muted_glyph):
                if g is not None and not isinstance(g, str):
                    walk(g)
        elif isinstance(m, LayoutDOM):
            for ch in getattr(m, "children", None) or ():
                walk(ch[0] if isinstance(ch, tuple) else ch)

    for root in models:
        walk(root)
    for m in order:
        if isinstance(m, Axis):
            tables = ("Axis",)
        elif isinstance(m, Grid):
            tables = ("Grid",)
        elif isinstance(m, (Title, Label, LabelSet)):
            tables = ("Title",)
        elif isinstance(m, Legend):
            tables = ("Legend",)
        elif isinstance(m, ColorBar):
            tables = ("ColorBar", "LabelBox") if getattr(
                m, "name", None) == "dash_by_label_box" else ("ColorBar",)
        elif isinstance(m, Span):
            tables = ("Span",)
        elif isinstance(m, BoxAnnotation) and "dash_plot_line" in (
                m.tags or ()):
            # WP-45 ST-21: plotregion(lalign(inside))'s line.
            tables = ("Span",)
        elif isinstance(m, Arrow):
            tables = ("Arrow",)
        elif type(m).__module__.startswith("bokeh.models.glyphs"):
            _tags = getattr(m, "tags", None) or ()
            tables = (("Glyph", "MarkerLabel")
                      if _DASH_MLABEL_TAG in _tags else ("Glyph",))
            if _DASH_BLABEL_TAG in _tags:
                tables += ("BarLabel",)
        elif isinstance(m, Plot):
            tables = ("Plot",)
        else:
            continue
        span_key = getattr(m, "_dash_span_key", False)
        for table in tables:
            for row in _DASH_WIDTH_SCALE_PROPS[table]:
                kind = row[0]
                if kind == "int" and span_key:
                    continue  # the span hook sizes a placed key
                for p in row[1:]:
                    if p not in m.properties() or (
                            p == "size" and type(m).__name__ == "HexTile"):
                        continue
                    v = getattr(m, p, None)
                    if kind == "int" and isinstance(v, (tuple, list)) \
                            and v and all(isinstance(x, (int, float))
                                          and not isinstance(x, bool)
                                          for x in v):
                        # WP-43 LT-10: a four-sided legend padding.
                        out.append([m, p, [float(x) for x in v], "pair"])
                        continue
                    if kind == "int" and isinstance(v, dict) and v \
                            and set(v) <= {"left", "right", "top",
                                           "bottom"}:
                        # S3 batch 2: a box's {left, right, top, bottom}
                        # padding (a boxed title's, margin()'s), each side
                        # (title_box_truth.json t_box_scale: twoway's box
                        # grows whole); a box _DASH_TEXT_BOX_JS fits keeps
                        # the fit's.
                        if not getattr(m, "_dash_box_fit", False) and all(
                                isinstance(x, (int, float))
                                and not isinstance(x, bool)
                                and math.isfinite(float(x))
                                for x in v.values()):
                            out.append([m, p, {s: float(v[s])
                                               for s in sorted(v)},
                                        "sides"])
                        continue
                    if kind == "dash":
                        if isinstance(v, dict):
                            v = v.get("value")
                        if isinstance(v, (tuple, list)) and v and all(
                                isinstance(x, (int, float))
                                and not isinstance(x, bool)
                                and math.isfinite(float(x)) for x in v):
                            out.append([m, p, [float(x) for x in v], "dash"])
                        continue
                    if kind == "css":
                        v = OptionTranslator.css_to_pt(
                            v.get("value") if isinstance(v, dict) else v)
                    elif isinstance(v, dict):
                        v = v.get("value")
                    if isinstance(v, bool) or \
                            not isinstance(v, (int, float)) or \
                            not math.isfinite(float(v)):
                        continue
                    if p == "axis_label_standoff" and isinstance(m, Axis):
                        add, less = _dash_axis_pad_less(m, scale_of.get(id(m)))
                        if less:
                            out.append([m, p, float(v) + add, kind, less])
                            continue
                    out.append([m, p, float(v), kind])
    return out


#: BokehJS's own padding after an axis's tick labels and after its title,
#: in px at every size (AxisView._oriented_labels_extent and
#: _axis_label_extent, bokeh.js 3.8 and 3.9).
_DASH_BOKEH_AXIS_PAD = 3.0


def _dash_axis_pad_less(axis, scale=None):
    """``(add, less)`` for *axis*'s title standoff in the width scale (S3
    batch 5): the drawn standoff is ``(standoff + add) x k - less``, so
    BokehJS's fixed 3 px after the tick labels grows with the picture and
    the 3 px after the title goes, as twoway's axis room is the scheme's
    sizes times the picture's scale and nothing more (measured,
    scale_frame_truth.json A and B: 290 units a side at scale(1) beyond
    the graph margin, times scale(); dash's room in Chrome at 528 px kept
    6 px at every scale(), 23, 34, 42, 61 and 78 px at scale(0.5, 0.75, 1,
    1.5, 2) where twoway's is 19.3, 29.0, 38.7, 58.0 and 77.3).
    ``add`` is the labels' padding at the figure's *scale* (scale()'s
    factor, None for 1).  ``(0.0, 0.0)`` for an axis that draws no
    title, whose standoff draws nothing."""
    T = OptionTranslator
    if not getattr(axis, "visible", True):
        return 0.0, 0.0
    text = getattr(axis, "axis_label", None)
    fs = axis.axis_label_text_font_size
    if text is None or str(text) == "" or not (T.css_to_pt(
            fs.get("value") if isinstance(fs, dict) else fs) or 0) > 0:
        return 0.0, 0.0
    ls = axis.major_label_text_font_size
    labels = (T.css_to_pt(ls.get("value") if isinstance(ls, dict) else ls)
              or 0) > 0
    pad = _DASH_BOKEH_AXIS_PAD
    try:
        sc = float(scale) if scale is not None else 1.0
    except (TypeError, ValueError):
        sc = 1.0
    if not (math.isfinite(sc) and sc > 0):
        sc = 1.0
    if labels:
        return pad * sc, 2.0 * pad
    return 0.0, pad


def _dash_width_scale(anchor, models, nominal_w, ref_in=4.0, grid=None):
    """Draw the graph as one picture (DECISIONS D66, the maintainer's
    ruling of 01nov2026): every size of *models* -- text, markers, line
    widths, ticks, gaps, legend keys, by()'s strips and keys -- times the
    drawn width over the graph's *nominal_w* (its inch width at 96 px an
    inch), as Stata's Graph window and exported pictures scale, and times
    twoway's unit for the reference side, *ref_in* / 4 (1.125 under
    stcolor), so a 7.5-inch stcolor graph drawn 1400 px wide draws a 10
    pt size at 10 x 1400/720 x 1.125 pt.  Python's models keep the
    4-inch, 96-px values; :data:`_DASH_WIDTH_SCALE_JS`, one CustomJS on
    *anchor*'s drawn size, writes the product and lays the plots out
    again, once per width.  *grid* (a by() graph's GridPlot) measures its
    array's width instead of *anchor*'s, and its spacing scales too.
    Returns the callback, or None."""
    from bokeh.models import CustomJS, Plot
    if anchor is None or not nominal_w or nominal_w <= 0:
        return None
    try:
        unit = float(ref_in) / 4.0
    except (TypeError, ValueError):
        unit = 1.0
    if not (math.isfinite(unit) and unit > 0):
        unit = 1.0
    entries = _dash_width_scale_entries(models)
    if grid is not None and isinstance(getattr(grid, "spacing", None),
                                       (int, float)):
        entries.append([grid, "spacing", float(grid.spacing), "int"])
    elif grid is not None and isinstance(getattr(grid, "spacing", None),
                                         (tuple, list)):
        # WP-41 41-05: a by() grid's row and column spacing.
        entries.append([grid, "spacing",
                        [float(v) for v in grid.spacing], "pair"])
    if grid is not None:
        # WP-41 41-05: by()'s panel margins, the panels' own borders.
        for _m in sorted(_dash_refs(grid), key=_dash_made_order):
            if isinstance(_m, Plot) and getattr(_m, "_dash_by_mb", False):
                # D80 batch 9: a panel's border at twoway's unrounded
                # margin (_dash_by_mb_frac, the part its whole px lose).
                # The stacking ruler's pixel comes out of every column
                # alike (a last column alone giving it up drew its plot
                # region a pixel wider than its row's: the merger's
                # report on D80 batch 9).
                _fr = getattr(_m, "_dash_by_mb_frac", None) or {}
                for _p in ("min_border_left", "min_border_right"):
                    _v = getattr(_m, _p, None)
                    if isinstance(_v, int) and not isinstance(_v, bool):
                        # (a panel's reach over the room beside it is a
                        # fixed number of px, not scaled: the entry's
                        # "less", taken off after the scale)
                        _rc = int(getattr(_m, "_dash_by_reach", 0) or 0)
                        entries.append(
                            [_m, _p,
                             float(_v - _rc) + float(_fr.get(_p, 0.0)),
                             "int"] + ([-_rc] if _rc else []))
        # D80 batch 9: a by() cell's px count drawn from an exact length,
        # less page px (_dash_ws_exact: the outer y axis's standoff).
        for _e in entries:
            _ex = getattr(_e[0], "_dash_ws_exact", None)
            if isinstance(_ex, dict) and _e[1] in _ex and _e[3] == "int":
                _e[2] = float(_ex[_e[1]][0])
                _e[4:] = [float(_ex[_e[1]][1])]
        # ... and those no table gives (the left strip's spacer width).
        _have = {(id(_e[0]), _e[1]) for _e in entries}
        for _m in sorted((x for x in _dash_refs(grid) if isinstance(
                getattr(x, "_dash_ws_exact", None), dict)),
                key=lambda x: str(x.id)):
            for _p, (_b, _l) in sorted(_m._dash_ws_exact.items()):
                if (id(_m), _p) not in _have:
                    entries.append([_m, _p, float(_b), "int", float(_l)])
    # In the order they were made, not the order a set is walked in.
    plots = []
    for root in models:
        plots += [m for m in sorted(_dash_refs(root), key=_dash_made_order)
                  if isinstance(m, Plot) and m not in plots]
    follows = [getattr(m, "_dash_gm_cb", None) for m in plots]
    follows = [[f, m] for f, m in zip(follows, plots) if f is not None]
    cb = CustomJS(args={"anchor": anchor, "entries": entries,
                        "plots": plots, "nominal": float(nominal_w),
                        "unit": unit, "by": grid is not None,
                        "state": {"k": None}, "follows": follows},
                  code=_DASH_WIDTH_SCALE_JS)
    # One scale per anchor: a graph laid out again (a by() graph in a tab
    # is laid out twice) drops the earlier callback, which would scale,
    # and carry into the page, a grid the page no longer holds.
    old = getattr(anchor, "_dash_width_cb", None)
    if old is not None:
        anchor.js_property_callbacks = {
            k: [c for c in v if c is not old]
            for k, v in anchor.js_property_callbacks.items()}
    keys = _DASH_SPAN_KEYS if grid is not None else ("outer_width",)
    for k in keys:
        anchor.js_on_change(k, cb)
    anchor._dash_width_cb = cb
    return cb


#: The width scale (D66): k = drawn width / nominal width x unit, written
#: to every entry once per width (a change under half a percent is not
#: rewritten), then each plot laid out again.  Under by() the width is
#: the array's (the GridBox holding the panels).
_DASH_WIDTH_SCALE_JS = _DASH_RELAYOUT_JS + """
const dash_scale = () => {
let W = anchor.outer_width;
if (by && typeof Bokeh !== "undefined" && Bokeh.index != null) {
  let v = null;
  try { v = Bokeh.index.find_one(anchor); } catch (e) { v = null; }
  let a = v != null ? v.parent : null;
  while (a != null && !(a.model != null && a.model.type === "GridBox")) {
    a = a.parent;
  }
  if (a != null && a.el != null) {
    const r = a.el.getBoundingClientRect();
    if (r.width > 0) { W = r.width; }
  }
  if (a != null && a.el != null && W > 0 && nominal > 0) {
    // WP-41 41-05: the scale, for CSS lengths in the grid (an outer y
    // axis cell's reach into its panel's margin).
    a.el.style.setProperty("--dash-by-k", String(W / nominal * unit));
  }
}
if (!(W > 0) || !(nominal > 0)) { return; }
const k = W / nominal * unit;
if (state.k != null && Math.abs(k - state.k) < 0.005 * state.k) { return; }
state.k = k;
if (typeof Bokeh !== "undefined" && Bokeh.index != null) {
  // WP-45 GW-6: the factor for CSS lengths on the graph region box round
  // the anchor (its outline).
  let rv = null;
  try { rv = Bokeh.index.find_one(anchor); } catch (e) { rv = null; }
  for (let q = rv; q != null; q = q.parent) {
    if (q.model != null && q.el != null
        && (q.model.tags || []).includes("dash_graph_region")) {
      q.el.style.setProperty("--dash-k", String(k));
      break;
    }
  }
}
// Without by(), each model's changed values are set together (one setv,
// one change event): set one by one, a marker-label set re-rendered and
// the page's styles were worked out again once per value (WP-50 WE.7).
// A by() graph sets them one by one, each laid out as it is set, as its
// fit and spans read them.
const sets = new Map();
const put = (m, p, v) => {
  if (by) { m[p] = v; return; }
  let a = sets.get(m);
  if (a == null) { a = {}; sets.set(m, a); }
  a[p] = v;
};
for (const [m, p, b, kind, less] of entries) {
  // S3 batch 5: an axis title's standoff less BokehJS's own padding.
  const v = b * k - (less || 0);
  if (kind === "pair") {
    // A by() grid's spacing pair, or a legend's four-sided padding.
    const n = b.map((x) => Math.round(x * k));
    const cur = m[p];
    if (!Array.isArray(cur) || cur.length !== n.length
        || n.some((x, i) => cur[i] !== x)) {
      put(m, p, n);
    }
  } else if (kind === "dash") {
    // A dash pattern's lengths, each at least 1 px.
    const n = b.map((x) => Math.max(1, Math.round(x * k)));
    const cur = m[p];
    if (!Array.isArray(cur) || cur.length !== n.length
        || n.some((x, i) => cur[i] !== x)) {
      put(m, p, n);
    }
  } else if (kind === "sides") {
    // A box's {left, right, top, bottom} padding, each side.
    const n = {};
    for (const s of Object.keys(b)) { n[s] = Math.round(b[s] * k); }
    const cur = m[p];
    if (cur == null || typeof cur !== "object"
        || Object.keys(n).some((s) => cur[s] !== n[s])) {
      put(m, p, n);
    }
  } else if (kind === "css") {
    const s = (Math.round(v * 100) / 100) + "pt";
    if (m[p] !== s) { put(m, p, s); }
  } else if (kind === "int") {
    const n = Math.round(v);
    if (m[p] !== n) { put(m, p, n); }
  } else if (m[p] !== v) {
    put(m, p, v);
  }
}
for (const [m, a] of sets) {
  if (typeof m.setv === "function") { m.setv(a); }
  else { for (const p of Object.keys(a)) { m[p] = a[p]; } }
}
if (typeof Bokeh !== "undefined" && Bokeh.index != null) {
  // Deferred, as the size follow's: a layout asked for inside the
  // browser's resize observer is what makes it report a loop.
  for (const pl of plots) {
    let pv = null;
    try { pv = Bokeh.index.find_one(pl); } catch (e) { pv = null; }
    if (pv != null && pv.el != null) {
      // WP-43 LT-6: the factor for CSS lengths in the plot (a legend's
      // width(), height() and offsets: _dash_legend_layout).
      pv.el.style.setProperty("--dash-k", String(k));
    }
    if (pv != null && pv.invalidate_layout != null) {
      dash_relayout(pv);
    }
  }
  // Each figure's size follow reads the frame these sizes leave: run it
  // again once they are laid out.
  if (follows.length > 0) {
    setTimeout(() => {
      for (const [f, fg] of follows) { f.execute(fg, {force: true}); }
    }, 0);
  }
}
};
// A graph without by() sets its sizes inside dash_batch, laid out once
// with the page's other requests (WP-50 WE.7); a by() graph lays them
// out as it sets them, as its fit and spans read them.
return by ? dash_scale() : dash_batch(dash_scale);
"""


def _dash_mspline_grid(kx: "np.ndarray", nb) -> "np.ndarray":
    """mspline's points over the knots *kx*: each knot and *nb* points
    strictly between it and the next, as np.linspace(a, b, nb + 2)[:-1]
    places them, then the last knot: the page's ``dash_mspline_grid``.  A
    float array."""
    return np.asarray(_dash_js("dash_mspline_grid",
                               np.asarray(kx, dtype=float), float(nb),
                               arrays="numpy"), dtype=float)


# ---------------------------------------------------------------------------
# Plot-type dispatch, shared by both render modes
# ---------------------------------------------------------------------------
# These live at module level, and the glyph dispatch below is written as
# plain functions taking the mapper as a parameter, for one reason: the
# generated Bokeh Server app copies them into itself with
# ``inspect.getsource``.  That is the same mechanism
# ``ServerAppBuilder._shared_stat_lines`` already uses for the statistical
# helpers, and for the same stated reason -- it copies the SAME source text
# both modes run, so the two cannot drift.
#
# Before this, the server reimplemented every plot type inline as an
# ``if/elif ptype == '...'`` chain of emitted string literals.  Measured:
# ``grep -oE '_DASH_MAPPER\.map_[a-z_]+'`` over this file returned exactly
# one name, ``map_scatter``.  The whole GlyphMapper class was already
# embedded in the app and 38 of its 39 methods were simply never called.

#: Plot categories that use non-standard JSON variable keys.
_DASH_RANGE_TYPES = frozenset({
    # BEGIN table _DASH_RANGE_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "rarea", "rbar", "rspike", "rcap", "rline", "rconnected", "rcapsym",
    "tsrline", "rscatter",
    # END table _DASH_RANGE_TYPES
})
#: The range-point types (WP-31 B1): four variables y1 y2 y3 x, a range
#: from y1 to y2 at x with a marker at y3 (twoway's y3xview), written with
#: the keys yvar1, yvar2, yvar (y3) and xvar.  Drawn by the range branch
#: of both build loops, the marker variable riding along.
_DASH_RANGEPT_TYPES = frozenset({
    # BEGIN table _DASH_RANGEPT_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "rpcap", "rpspike",
    # END table _DASH_RANGEPT_TYPES
})

#: Stata's own range, one day/period/year count per kind (dash_render.py's
#: header comment, measured 24sep2026); a value outside it prints the
#: bare number, in the format's own default width (below), never a date.
_DASH_FMT_RANGE = {
    "d": (-679350, 2936549), "w": (-96720, 418079), "m": (-22320, 96479),
    "q": (-7440, 32159), "h": (-3720, 16079), "y": (100, 9999),
}


def _dash_fmt_tick_formatter(fmt, kind, storage, cache):
    """A ``CustomJSTickFormatter`` writing each tick (or slider value) as
    Stata's ``display`` text under *fmt*: section 04's JavaScript writer
    with the format in ``args``, never in ``code`` (TR-12.1).  *kind* is
    the date kind of an epoch-millisecond value (``""`` for a number or a
    period number).  One model per ``(fmt, kind, storage)`` triple in
    *cache* (a dict per rendered document; None builds a fresh one): the
    writer is large, and a Bokeh model belongs to one document."""
    from bokeh.models import CustomJSTickFormatter
    args = _dash_fmt_model_args(fmt, kind, storage, _dash_cache_dp(cache),
                                (cache or {}).get("bcal"))
    key = ("tick", args["fmt"], args["kind"], args["storage"], args["dp"])
    if cache is not None and key in cache:
        return cache[key]
    model = CustomJSTickFormatter(
        args=args, code=_DASH_FMT_JS + _DASH_FMT_MODEL_JS % (("tick",) * 3))
    if cache is not None:
        cache[key] = model
    return model


def _dash_fmt_label_tick_formatter(labels, fmt, kind, storage, cache):
    """A ``CustomJSTickFormatter`` that writes a tick holding a text
    label as that label and every other tick as Stata's ``display`` text
    under *fmt* (WP-30 P1.5, TR-18.6; measured: twoway's ``xlabel(2000
    "two" 3000 4000)`` on weight ``%8.0gc`` reads ``two 3,000 4,000``).
    *labels* is the JSON text of the tick-to-label map; it, the format,
    the date *kind* and the *storage* type travel in ``args``, never in
    ``code``.  One model per ``(labels, fmt, kind, storage)`` in
    *cache*."""
    from bokeh.models import CustomJSTickFormatter
    args = _dash_fmt_model_args(fmt, kind, storage, _dash_cache_dp(cache),
                                (cache or {}).get("bcal"))
    args["labels"] = str(labels)
    key = ("label", args["labels"], args["fmt"], args["kind"],
           args["storage"], args["dp"])
    if cache is not None and key in cache:
        return cache[key]
    code = (_DASH_FMT_JS
            + "var _dash_m = JSON.parse(labels); "
              "var _dash_k = String(tick); "
              "var _dash_h = Object.prototype.hasOwnProperty; "
              "if (!_dash_h.call(_dash_m, _dash_k) && Number.isInteger(tick)) "
              "{ _dash_k = _dash_k + '.0'; } "
              "if (_dash_h.call(_dash_m, _dash_k)) "
              "{ return _dash_m[_dash_k]; }\n"
            + _DASH_FMT_MODEL_JS % (("tick",) * 3))
    model = CustomJSTickFormatter(args=args, code=code)
    if cache is not None:
        cache[key] = model
    return model


def _dash_date_axis_formatter(fmt, storage, cache):
    """A date axis's tick formatter: the variable's full date format,
    written at each tick (epoch milliseconds) as twoway labels it."""
    return _dash_fmt_tick_formatter(fmt, _stata_date_kind(fmt) or "",
                                    storage, cache)


#: BokehJS's extents in Chrome, in a text's px size (S3 batch 5, headless
#: Chrome, Bokeh 3.8 and 3.9, 10 to 20 pt): an axis title's
#: 1.2 x + 2 px, tick labels drawn across the axis 0.72 x + 3 px.
_DASH_AXIS_TITLE_EXTENT = (1.2, 2.0)
_DASH_AXIS_LABEL_EXTENT = (0.72, 3.0)


def _dash_axis_default_titles(plots, var_labels=None, yaxis=1, xaxis=1,
                              default_level=None):
    """``(x_title, y_title)``: the titles twoway draws by default on y axis
    *yaxis* and x axis *xaxis* (WP-30 P1.16).

    twoway titles an axis with the label of the first series drawn on it
    when the last series drawn on it has the same label, whatever lies
    between, and draws no title otherwise (measured: K01-K11 of
    test/fixtures/series_label_truth.json).  Each layer's series come from
    :func:`_dash_layer_series` (a ci fit is two, band then line); a layer
    counts on an axis when that axis's number is among its ``yaxis()`` /
    ``xaxis()`` numbers (1 when it names none).  Raw text, compared raw.
    Total: anything in *plots* that is not a dict is skipped.

    WP-44 MS-11: the rule is twoway's per plot region (twowaygraph_g.class
    ``create_axes``): a layer joins the first region whose x axes and y
    axes both meet its own, else opens one; each region is titled by the
    rule above; then, from the last region holding the axis to the first,
    a region whose title differs from the title so far gives its own
    title and "..." -- ``(scatter mpg weight) (scatter price length,
    yaxis(2))`` is titled ``Weight (lbs.)...`` -- and a y axis so marked
    is untitled (axis_title_truth.json ms11_*).  One region gives the
    rule above unchanged.
    """
    def _nums(opts, which):
        return set(str(opts.get(which, "1") or "1").split() or ["1"])

    def _regions(plots):
        # twoway's plot regions (twowaygraph_g.class: a plot joins the
        # first region whose x axes and y axes both meet its own, else
        # opens a new one; the region takes the plot's axes).
        regs = []
        for plot in plots or ():
            if not isinstance(plot, dict):
                continue
            opts = (plot.get("options")
                    if isinstance(plot.get("options"), dict) else {})
            xn, yn = _nums(opts, "xaxis"), _nums(opts, "yaxis")
            for r in regs:
                if r[0] & xn and r[1] & yn:
                    r[0].update(xn)
                    r[1].update(yn)
                    r[2].append(plot)
                    break
            else:
                regs.append((set(xn), set(yn), [plot]))
        return regs

    def _region_titles(rplots):
        # A region's title on each dimension: the first series' label
        # when the last series has the same one (K01-K11).
        ys, xs = [], []
        for plot in rplots:
            series = _dash_layer_series(plot, var_labels, default_level,
                                        gvl)
            if _dash_is_horizontal(plot):
                # Each series read through its orientation (WP-30 P1.9a).
                series = [(s[1], s[0]) + tuple(s[2:]) for s in series]
            ys.extend(s[0] for s in series)
            xs.extend(s[1] for s in series)
        return (xs[0] if xs and xs[0] == xs[-1] else "",
                ys[0] if ys and ys[0] == ys[-1] else "")

    # WP-47 MS-3: a variable's last label in the plots of its rows.
    gvl = _dash_graph_varlabels(plots)
    regs = _regions(plots)
    titles = [_region_titles(r[2]) for r in regs]

    def _axis_title(num, d):
        # From the highest-numbered region holding the axis down: the
        # first gives the title; a later one whose title differs gives
        # its own title and "..." (create_axes).  A y axis so marked is
        # untitled.
        title, dots = None, False
        for i in range(len(regs) - 1, -1, -1):
            if str(num) not in regs[i][d]:
                continue
            t = titles[i][d]
            if title is None:
                title = t
            elif t != title:
                title, dots = t + "...", True
        if title is None:
            return ""
        return "" if (dots and d == 1) else title

    return _axis_title(xaxis, 0), _axis_title(yaxis, 1)


def _dash_axis_labels(plots, graph_opts, var_labels, seen=None, key=""):
    """``(x_label, y_label)``: xtitle()/ytitle() first, else twoway's default.

    The default is twoway's first-equals-last rule over the series drawn on
    the first axes (:func:`_dash_axis_default_titles`, WP-30 P1.16), not
    the first layer's label: the label of the first series when the last
    series has the same label, else no title.  A histogram's y series is
    its scale word and a kdensity's ``kdensity <var>`` over ``x``.

    Canvas text, never html.escape'd: Bokeh draws an axis title as a glyph,
    so escaping made xtitle("R&D spend") read "R&amp;D spend" when served.
    """
    go, vl = graph_opts or {}, var_labels or {}
    x_default, y_default = _dash_axis_default_titles(plots, vl)
    # The text, split from its sub-options: xtitle("Weight", size(large))
    # used to title the axis "Weight, size(large)".  size() and color()
    # are applied by _dash_style_axis_titles; the rest is named.
    def _label(opt, default):
        # A typed "" removes the title (WP-28 B6); an option that gives only
        # sub-options -- ytitle(, size(large)), ytitle(,) -- keeps the
        # default and is styled by them, as twoway draws it (WP-29 P0.4);
        # suffix/prefix add lines to the default (WP-28 B3).
        return _dash_textbox_or_default(go.get(opt, ""), opt, default,
                                        seen, key)[0]

    return _label("xtitle", x_default), _label("ytitle", y_default)


def _dash_axis_tokens(head):
    """The tokens of one axis-label head: ``(kind, text)`` pairs in order
    (TR-14.2, WP-28 S14).

    ``"str"`` for a plain or compound string (:func:`_textbox_string_end`;
    an unclosed string runs to the end), *text* its content without
    quotes.  Everything else is split at a blank or a comma outside a
    string -- both are separators, so ``"2000,3000"`` and ``"2000 3000"``
    tokenize alike -- into ``"bare"`` tokens; a run with no separator
    inside it, ``"1(2)10"`` or the parenthesised piece of
    ``"2000 (500) 4000"``, survives as one longer token.

    Args:
        head: The numlist portion of an axis-label option (its leading
            rule and its sub-options already removed).

    Returns:
        A list of ``(kind, text)`` tuples.
    """
    out = []
    i, n = 0, len(head)
    while i < n:
        ch = head[i]
        if ch in " \t,":
            i += 1
            continue
        if ch == '"' or head.startswith('`"', i):
            start, end, after = _textbox_string_end(head, i)
            out.append(("str", head[start:end]))
            i = after
            continue
        j = i
        while j < n and head[j] not in " \t,\"" and not head.startswith('`"', j):
            j += 1
        if j == i:
            # A lone quote character _textbox_string_end did not open (an
            # unmatched backtick with no following '"'): one character, so
            # the scan always advances.
            j = i + 1
        out.append(("bare", head[i:j]))
        i = j
    return out


def _dash_axis_head_split(text):
    """``(head, tail)`` of one axis-label option's full raw value, split at
    the first comma outside a string that is followed by optional blanks
    and a letter or underscore -- Stata also accepts a comma inside the
    numlist itself, so only a comma that INTRODUCES A SUB-OPTION NAME
    separates (TR-14.2, WP-28 S14; the quote-aware twin of the regex the
    old parser used, which cut ``xlabel(1 "a, b" 2 "c")`` inside the
    string).

    Args:
        text: The option's whole raw value.

    Returns:
        ``(head, tail)``; *tail* is ``""`` when there is none, else keeps
        its own leading comma.
    """
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == '"' or text.startswith('`"', i):
            i = _textbox_string_end(text, i)[2]
            continue
        if ch == ",":
            j = i + 1
            while j < n and text[j] in " \t":
                j += 1
            if j < n and (text[j].isalpha() or text[j] == "_"):
                return text[:i], text[i:]
        i += 1
    return text, ""


#: a(b)c / a[b]c: the increment form, whitespace tolerated around the
#: parentheses (measured 25sep2026: twoway draws "2000 (500) 4000" and
#: "2000(500)4000" alike).
_DASH_AXIS_NUM = r"(-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)"
_DASH_AXIS_INCR_RE = re.compile(
    r"\A" + _DASH_AXIS_NUM + r"\s*[(\[]\s*" + _DASH_AXIS_NUM
    + r"\s*[)\]]\s*" + _DASH_AXIS_NUM + r"\Z")
#: a/b: step +-1 toward b, inclusive.
_DASH_AXIS_SLASH_RE = re.compile(
    r"\A" + _DASH_AXIS_NUM + "/" + _DASH_AXIS_NUM + r"\Z")
#: a lone "y:z" token (the step comes from the value immediately before it).
_DASH_AXIS_COLON_RE = re.compile(
    r"\A" + _DASH_AXIS_NUM + ":" + _DASH_AXIS_NUM + r"\Z")


def _dash_parse_axis_label_opt(raw, unsupported=None):
    """Parse the numlist form of xlabel()/ylabel() (rebuilt on
    :func:`_dash_axis_tokens`/:func:`_dash_expand_numlist`, TR-14.3,
    WP-28 S14).

    A run of bare tokens between strings is expanded by
    :func:`_dash_expand_numlist`; a ``str`` token labels the last value
    that run produced, and a further consecutive ``str`` token joins it
    with ``"\\n"``, as do the quoted strings one label holds
    (``_dash_quoted_lines``); a string before any value is dropped and reported
    through *unsupported* (the caller's, e.g. :func:`_dash_parse_axis_spec`'s
    -- this function's own return stays ``(ticks, labels)``, so a caller
    that does not pass one, as the pinned unit tests do, sees only that).

    Supports a pure numeric list, ``"0 2 4 6"``, a labelled list,
    ``'0 "Zero" 5 "Five"'``, and every numlist form (``a/b``, ``a(b)c``,
    ``x y to z``, ``x y:z``, mixed, comma-separated).

    Args:
        raw: The numlist portion of the option.
        unsupported: An optional list a bad token, a too-many run (as its
            whole text) or a premature string is appended to.

    Returns:
        ``(ticks, labels)``: a sorted list of floats and a dict mapping
        ``str(float)`` to its label (empty when none were given).
    """
    if unsupported is None:
        unsupported = []
    ticks = []
    labels = {}
    run = []

    def _flush():
        if not run:
            return
        vals, too_many, bad = _dash_expand_numlist(run)
        unsupported.extend(bad)
        if too_many:
            unsupported.append(" ".join(run))
        else:
            ticks.extend(vals)
        run.clear()

    for kind, text in _dash_axis_tokens(str(raw or "")):
        if kind == "str":
            _flush()
            if not ticks:
                unsupported.append(text)
                continue
            key = str(ticks[-1])
            # One label of several quoted strings: a line a string
            # (cluster dendrogram, showcount: "G1" over "n=8").
            text = _dash_quoted_lines(text)
            labels[key] = (labels[key] + "\n" + text) if key in labels else text
            continue
        run.append(text)
    _flush()
    return sorted(ticks), labels


def _dash_axis_too_many(head):
    """True when *head*'s numlist tokens would expand past
    :data:`_MAX_AXIS_TICKS` (TR-14.4, WP-28 S14): the same run-by-run
    reservation :func:`_dash_expand_numlist` makes, called ahead of
    :func:`_dash_parse_axis_label_opt` so the axis's default ticks are
    kept and the warning is issued the moment any one run would pass the
    bound, without materialising it."""
    run = []
    for kind, text in _dash_axis_tokens(str(head or "")):
        if kind == "str":
            if run:
                _, too_many, _ = _dash_expand_numlist(run)
                if too_many:
                    return True
                run = []
            continue
        run.append(text)
    if run:
        _, too_many, _ = _dash_expand_numlist(run)
        if too_many:
            return True
    return False


#: The most ticks one axis label option may ask for.  The ``a(b)c`` form
#: expanded every tick into a list: 10**7 ticks took 0.8 s and 1 GB, and
#: ``xlabel(0(0.000001)1000000)`` -- 10**12 -- never finished (measured
#: 23sep2026, WP-20).  Two thousand labels on one axis is past legible.
_MAX_AXIS_TICKS = 2000

#: WP-32 (BUGS.md "Found by the move-parity extension: axes of degenerate or
#: emptied layers after a move"): the extent of an axis whose layers draw
#: nothing, by scale kind, in the build, the served re-finish and the saved
#: page's finish (dash_axis_compute) alike, with no tick.  twoway draws such
#: a scale empty (measured 18oct2026: `twoway (lfit mpg weight if foreign
#: == 0) if price >= 10000' gives .xscale.curmin 1e300, curmax -1e300 and no
#: tick), which no Bokeh range can hold; a Range1d is used because the
#: saved page can write one in place after a move but cannot swap it for a
#: DataRange1d.  Nothing is drawn on it, so the numbers are never seen.
_DASH_EMPTY_SCALE = {"linear": (0.0, 1.0), "log": (1.0, 10.0)}


def _dash_hide_empty_axes(fig):
    """Hide every axis and grid of a figure that draws no plot.

    ``twoway, title(T)`` draws the plot region and the title and no axis,
    tick, label or grid (WP-35 plot:PT-4; command_grammar_truth.json
    empty.svg.title: no <line>, the text T alone); dash drew two black
    axes.  Called on the figure of a graph with no plot by both renderers
    (copied into the served app).
    """
    for model in (list(fig.axis) + list(fig.grid) + list(fig.xgrid)
                  + list(fig.ygrid)):
        model.visible = False

#: twoway's #N rule, as dash reproduces it (_dash_natscale_ticks).  An
#: uncovered stretch of data beyond the outermost tick costs twice a
#: stretch of axis beyond the data; a tick fewer or more than N costs
#: 0.37/N of the range; neither end's tick may leave more than 0.455 of a
#: step of data uncovered; two ticks must span the data; and at most N+1
#: ticks are drawn.  Fitted to test/fixtures/natscale_truth.json.
_DASH_NATSCALE_UNCOVERED = 2.0
_DASH_NATSCALE_DENSITY = 0.37
_DASH_NATSCALE_SIDE = 0.455
#: natscale's step counter is a 32-bit integer (_dash_natscale_ticks).
_DASH_NATSCALE_INT_LIMIT = 2.0 ** 31
#: The tag an axis's placeholder ticker carries while its #N ticks wait for
#: the drawn layers (_dash_finish_count_ticks); the count follows it.
_DASH_COUNT_TAG = "dash_count:"
#: WP-30 P1.3a: the second tag of the placeholder a DEFAULT axis carries
#: (_dash_default_ticker) -- an axis with no xlabel()/ylabel() rule, ticked
#: as twoway ticks it, ``#N`` for the scheme's numticks.
_DASH_DEFAULT_TAG = "dash_default"


def _dash_natscale_ticks(lo, hi, n):
    """The ticks twoway draws for ``#n`` over data running *lo* to *hi*:
    the page's ``dash_natscale``, a model of Stata's compiled ``natscale``
    fitted to Stata's own answers (test/fixtures/natscale_truth.json; 261
    of the 264 drawn axes, 98.3% of 2,878 random ranges; BUGS.md "ylabel(#N)
    and xlabel(#N) ticks fall where Bokeh puts them").  The range and count
    are read as Python reads them.  A list of at most ``_MAX_AXIS_TICKS +
    1`` floats, or None for a non-finite range or count."""
    try:
        lo, hi, n = float(lo), float(hi), int(n)
    except (TypeError, ValueError, OverflowError):
        return None
    return _dash_js_memo("dash_natscale", lo, hi, n)


def _dash_count_ticker(count):
    """The placeholder ticker an axis with ``#count`` carries until
    :func:`_dash_finish_count_ticks` replaces it with twoway's ticks: Bokeh's
    choice of about *count*, which is what a figure never finished shows."""
    from bokeh.models.tickers import BasicTicker
    return BasicTicker(desired_num_ticks=int(count),
                       tags=[_DASH_COUNT_TAG + str(int(count))])


def _dash_default_ticker(count):
    """The placeholder a DEFAULT axis carries (WP-30 P1.3a): a FixedTicker
    with no ticks and no minor ticks, tagged as a ``#count`` placeholder
    (:func:`_dash_count_of` reads it) and as a default.  Its ticks are
    written in place by :func:`_dash_write_count_ticks` -- twoway's
    natscale ticks over every drawn layer -- at build and after every
    filter move.  *count* is clamped to 1.._MAX_AXIS_TICKS."""
    from bokeh.models.tickers import FixedTicker
    try:
        n = int(count)
    except (TypeError, ValueError, OverflowError):
        n = 5
    n = max(1, min(n, _MAX_AXIS_TICKS))
    return FixedTicker(ticks=[], minor_ticks=[],
                       tags=[_DASH_COUNT_TAG + str(n), _DASH_DEFAULT_TAG])


#: twoway's room for an axis -- its ticks, labels and title -- beside the
#: plot region, in relative units of the graph's smaller side (WP-45
#: ST-21 residual; figure_geometry_truth.json I_pmz84, I_pmz48: 12.6 on
#: the left and 11.1 at the bottom under stcolor, scale_frame_truth.json
#: A:1 10.1 on both under s2color), for the plot region's share of the
#: graph :func:`_dash_plot_margin` takes its margin over.
_DASH_AXIS_ROOM_RS = 11.0

#: The part of :data:`_DASH_AXIS_ROOM_RS` an axis's title takes: an axis
#: twoway draws untitled is this much narrower, in relative units of the
#: graph's smaller side (S3 batch 10; margin_truth.json DEF against LGOFF
#: 3.472 under s2color, ST_L10 against ST_LGOFF 3.474 under stcolor).
_DASH_AXIS_TITLE_ROOM_RS = 3.47

def _dash_inner_box(fig):
    """The plot region's inner box on *fig* (WP-30 P1.20b), as twoway
    draws ``plotregion(istyle() icolor() ifcolor() ilstyle() ilcolor()
    ilwidth() ilpattern())``: one ``BoxAnnotation`` (tag
    ``dash_inner_box``, underlay) over the axes' hulls -- the scale before
    the margin, data and ticks (measured: ``plotregion(ifcolor(red))``
    fills 1760-5000 x 10-41 on auto's weight and mpg) -- styled by S38's
    region reader with each inner name read as its outer one, over the
    inner base: no fill, and the scheme's background colour at ``thin``
    for the outline (measured: ``ifcolor(red)`` alone outlines in s2color's
    #eaf2f3; ``ilcolor()`` alone draws no fill).  Created once, its edges
    rewritten from ``fig._dash_hull_entries`` each time
    :func:`_dash_hull_ranges` runs (build, by() sharing, the served
    re-finish); an axis with no hull keeps its edge.  Without an inner
    sub-option nothing is added and None is returned."""
    from bokeh.models import BoxAnnotation
    box = getattr(fig, "_dash_inner_box_model", None)
    if box is None:
        args = getattr(fig, "_dash_margin_args", None)
        go = (args[1] if args else None) or {}
        raw = str(go.get("plotregion") or "")
        if "i" not in raw.lower():
            return None
        inner = {"istyle": "style", "icolor": "color", "ifcolor": "fcolor",
                 "ilstyle": "lstyle", "ilcolor": "lcolor",
                 "ilwidth": "lwidth", "ilpattern": "lpattern"}
        table = _dash_region_table()
        mapped = []
        toks = _dash_by_tokens(_dash_by_tokens_commas(raw)[0])
        # WP-31 D11: marginonly posts none of the copy's box edits, the
        # inner box's included (measured: ifcolor(red) marginonly draws no
        # inner box); dash.ado cuts each copy that holds it before copies
        # merge, so here it is the one copy's.
        if any("(" not in t and _dash_subopt_canon(t.strip(), table)
               == "marginonly" for t in toks):
            return None
        for tok in toks:
            if "(" not in tok:
                continue
            full = _dash_subopt_canon(tok.split("(", 1)[0].strip(), table)
            arg = _dash_subopt_arg(tok)
            # istyle(none) leaves the inner box as it is (measured: with
            # ifcolor(red) it is filled and outlined as without it).
            if full == "istyle" and _dash_unquoted(arg).strip() == "none":
                continue
            if full in inner:
                mapped.append("%s(%s)" % (inner[full], arg))
        if not mapped and "istyle" not in raw.lower():
            return None
        T = OptionTranslator
        scheme = args[0] if args else None
        sch = scheme if scheme is not None else SchemeParser.fallback()
        ref_in = T.size_ref_of(fig)
        st, _named = _dash_region_spec(" ".join(mapped), "plotregion", {
            "fill": None, "fill_alpha": 1.0, "line": sch.background_color,
            "line_alpha": 1.0,
            "line_width": T.translate_lwidth("thin", ref_in=ref_in),
            "line_dash": []}, scheme, ref_in)
        box = BoxAnnotation(
            level="underlay", tags=["dash_inner_box"],
            fill_color=st["fill"] or "#ffffff",
            fill_alpha=(0.0 if st["fill"] is None else
                        float(1.0 if st["fill_alpha"] is None
                              else st["fill_alpha"])),
            line_color=st["line"] or "#ffffff",
            line_alpha=(0.0 if st["line"] is None else
                        float(1.0 if st["line_alpha"] is None
                              else st["line_alpha"])),
            line_width=float(st["line_width"] or 0.0),
            line_dash=list(st["line_dash"] or []),
            left=None, right=None, bottom=None, top=None)
        fig.add_layout(box)
        fig._dash_inner_box_model = box
    for h in getattr(fig, "_dash_hull_entries", None) or ():
        if h.get("name") != "default":
            continue
        lo, hi = float(h["lo"]), float(h["hi"])
        if not (math.isfinite(lo) and math.isfinite(hi)):
            continue
        for attr, v in ((("left", lo), ("right", hi)) if h["letter"] == "x"
                        else (("bottom", lo), ("top", hi))):
            if getattr(box, attr) != v:
                setattr(box, attr, v)
    return box


def _dash_count_of(ticker):
    """The count a placeholder from :func:`_dash_count_ticker` carries, or
    None.  Only a whole number of at most nine digits is read."""
    for t in (getattr(ticker, "tags", None) or ()):
        if isinstance(t, str) and t.startswith(_DASH_COUNT_TAG):
            digits = t[len(_DASH_COUNT_TAG):]
            if digits.isascii() and digits.isdigit() and len(digits) <= 9:
                return int(digits)
    return None


#: The Stata date kinds whose #N ticks come from _tsnatscale, and its unit
#: option for each (tickset_g.class set_ticks: d, w, m, q, h and y; %tc
#: and %tC take natscale).
_DASH_TS_UNITS = {"td": "d", "tw": "w", "tm": "m", "tq": "q", "th": "h",
                  "ty": "y"}


#: _tsnatscale's model (_dash_tsnatscale_ticks): per unit, 18 cost weights
#: and the limits (k over N, uncovered data before and after, axis past the
#: data before and after, in steps), fitted by random search on half of
#: test/fixtures/natscale_axes_truth.json's 2,000 random ranges per unit.
_DASH_TS_PARAMS = {
    "m": ((0.9571097091589719, 0.8616810932081929, 2.060349662029776,
           1.6714638615792778, 0.05101477878475043, 0.07835461818186285,
           0.01667941060336129, -0.0681192310405017, 0.0, 0.0,
           1.0873526397377324, -0.0727817258662537, 0.10468001580574121,
           -0.0231903843466796, -0.05162235227683797, 0.0007509456822262516,
           0.08759649823093565, -0.07524942999521382),
          (5, 0.37542670754495944, 0.48843604542479935, 0.5845318122305869,
           0.5040751156406877)),
    "q": ((2.238824132535263, 1.543123373811853, 1.3878814800890091,
           1.4962958526410908, 0.028977254671998187, 0.020758111902084916,
           0.0, 0.020747183004623134, 0.01087485463028424,
           0.14667553484602822, 0.25065547258326953, 0.07667129304081777,
           -0.07002316054425252, 0.04801988814379773, 0.020592888345600538,
           0.09338008156670205, -0.00968293785218595, 0.044023393541789226),
          (3, 0.40951554233183896, 0.5738682496221653, 1.01, 1.01)),
    "h": ((2.4903855444635545, 2.242192146290143, 1.2419239449961934,
           1.3025409289111127, 0.05177746851297251, 0.05537131627243111,
           0.011990908383775888, 0.0, 0.0, 0.09066354262818513,
           5.743775212906514, 0.011667596171091772, 0.0,
           0.10460759886619996, 0.0, 0.08637348886605675,
           0.11566366666545262, 0.0),
          (5, 0.45559978211235314, 0.5203566374450356, 0.5949329410057442,
           0.5184456196629745)),
}
#: Periods per year, the sub-year steps, the fallback's grids, and the
#: year steps of the calendar ladder.
_DASH_TS_PER = {"m": 12, "q": 4, "h": 2}
_DASH_TS_SUB = {"m": (1, 2, 3, 6), "q": (1, 2), "h": (1,)}
_DASH_TS_GRIDS = {"m": (1.0, 3.0, 6.0), "q": (1.0, 2.0), "h": (1.0,)}
_DASH_TS_YEARS = (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000)
#: Each unit's values for 01jan0100 and 31dec9999.
_DASH_TS_LIMITS = {
    "d": (-679350, 2936549),
    "w": ((100 - 1960) * 52, (9999 - 1960) * 52 + 51),
    "m": ((100 - 1960) * 12, (9999 - 1960) * 12 + 11),
    "q": ((100 - 1960) * 4, (9999 - 1960) * 4 + 3),
    "h": ((100 - 1960) * 2, (9999 - 1960) * 2 + 1),
    "y": (100, 9999),
}

#: WP-30 P1.3b (D-44a, TR-44.4): the saved page's twin of the date model,
#: _dash_tsnatscale_ticks and its parts line for line (dash_tsnatscale),
#: with _dash_unix_ms_to_unit (dash_ms_to_ts_unit) and one value of
#: _stata_dates_to_datetime (dash_ts_unit_to_ms).  The same loop order
#: (_dash_r_ts_pair, D-44b), round-half-even for round() and %.12g as
#: dash_g12 (D-44d); integer civil-day arithmetic for every date.  Pure
#: arithmetic over numbers: no DOM, no eval, no user text.  The @@DASH_TS_*@@
#: tokens are the Python constants, written in at import by json.dumps,
#: so no weight is typed twice.  Prepended to _DASH_AXIS_FINISH_JS, after
#: _DASH_DATE_UNITS_JS, whose civil calendar (_DASH_CIVIL_JS, with
#: dash_r_fdiv, dash_r_pmod and the period starts, dash_period_start_days)
#: it reads; never shipped alone.
_DASH_TSNATSCALE_JS = r"""
var DASH_TS_PARAMS = @@DASH_TS_PARAMS@@;
var DASH_TS_PER = @@DASH_TS_PER@@;
var DASH_TS_SUB = @@DASH_TS_SUB@@;
var DASH_TS_GRIDS = @@DASH_TS_GRIDS@@;
var DASH_TS_YEARS = @@DASH_TS_YEARS@@;
var DASH_TS_LIMITS = @@DASH_TS_LIMITS@@;
var DASH_TS_UNITS = @@DASH_TS_UNITS@@;
var DASH_TS_MAXT = @@DASH_TS_MAXT@@;
const _DASH_R_YEARS = [100, 9999];
function dash_r_round_half_even(x) {
let f, d;
f = Math.floor(x);
d = x - f;
if (d < 0.5) {
return f;
}
if (d > 0.5) {
return f + 1;
}
if (dash_r_pmod(f, 2) === 0) {
return f;
}
return f + 1;
}
function dash_r_ts_pair(x) {
let a, b;
a = Math.floor(x);
b = Math.ceil(x);
if (a === b) {
return [a];
}
if (dash_r_pmod(b, 8) === 0) {
return [b, a];
}
return [a, b];
}
function dash_r_ts_ladder(unit) {
let per, out, s, g, yrs, d, o;
per = DASH_TS_PER[unit];
out = [];
for (s of DASH_TS_SUB[unit]) {
g = s;
if (s <= 2) {
g = 1.0;
}
out.push([s, g, 0.0]);
}
for (yrs of DASH_TS_YEARS) {
d = yrs * per;
o = (-dash_r_pmod(1960, yrs)) * per;
out.push([d, d, dash_r_pmod(o, d)]);
}
return out;
}
function dash_r_ts_cost(lo, hi, n, d, t0, t1, k, fb, params) {
let w, lim, r, ulo, wlo, uhi, whi, dk, f, s, i;
w = params[0];
lim = params[1];
if ((k < 2) || (k > DASH_TS_MAXT + 1)) {
return null;
}
r = hi - lo;
ulo = t0 - lo > 0.0 ? t0 - lo : 0.0;
wlo = lo - t0 > 0.0 ? lo - t0 : 0.0;
uhi = hi - t1 > 0.0 ? hi - t1 : 0.0;
whi = t1 - hi > 0.0 ? t1 - hi : 0.0;
dk = k - n;
f = [ulo / r, wlo / r, uhi / r, whi / r, (0 > dk ? 0 : dk), (0 > -dk ? 0 : -dk), (0 > dk - 2 ? 0 : dk - 2), (0 > (-dk) - 2 ? 0 : (-dk) - 2), (0 > dk ? 0 : dk) / n, (0 > -dk ? 0 : -dk) / n, fb, fb * Math.abs(dk), ulo / d, uhi / d, wlo / d, whi / d, ((k === 2) ? 1.0 : 0.0), ((dk === 0) ? 1.0 : 0.0)];
if ((fb === 0.0) && ((dk > lim[0]) || (f[12] > lim[1]) || (f[13] > lim[2]) || (f[14] > lim[3]) || (f[15] > lim[4]))) {
return null;
}
s = 0;
i = 0;
while ((i < w.length) && (i < f.length)) {
s += w[i] * f[i];
i += 1;
}
return s;
}
function dash_r_ts_candidates(unit, lo, hi, n, kcap) {
let out, r, kmax, step, d, g, o, fl, starts, t0, fh, m, k, c, ks, seen, e, j, t, base, mult;
out = [];
r = hi - lo;
kmax = n + kcap < DASH_TS_MAXT + 1 ? n + kcap : DASH_TS_MAXT + 1;
for (step of dash_r_ts_ladder(unit)) {
d = step[0];
g = step[1];
o = step[2];
if (r / d > kmax + 1) {
continue;
}
fl = Math.floor((lo - o) / g) * g + o;
starts = [fl];
if (fl < lo) {
starts = [fl, fl + g];
}
for (t0 of starts) {
fh = (hi - t0) / d;
for (m of dash_r_ts_pair(fh)) {
k = m + 1;
if ((2 <= k) && (k <= kmax)) {
out.push([d, t0, k, 0.0]);
}
}
}
if (d > 4 * r + 1) {
break;
}
}
c = (lo + hi) / 2.0;
ks = [];
for (k = 2; k < ((14 < n + 1 ? 14 : n + 1) + 1); k += 1) {
ks.push(k);
}
for (k = (n - 10 > 2 ? n - 10 : 2); k < (n + 2); k += 1) {
seen = false;
for (e of ks) {
if (e === k) {
seen = true;
}
}
if (seen === false) {
ks.push(k);
j = ks.length - 1;
while ((j > 0) && (ks[j - 1] > ks[j])) {
t = ks[j];
ks[j] = ks[j - 1];
ks[j - 1] = t;
j -= 1;
}
}
}
for (g of DASH_TS_GRIDS[unit]) {
for (k of ks) {
base = r / (k - 1) / g;
for (mult of dash_r_ts_pair(base)) {
if (mult < 1) {
continue;
}
d = mult * g;
t0 = Math.floor((c - d * (k - 1) / 2.0) / g + 0.5) * g;
out.push([d, t0, k, 1.0]);
}
}
}
return out;
}
function dash_r_ts_tiny(lo, hi, n, unit) {
let r, dd, e, up, start, out, i;
r = dash_r_round_half_even(hi - lo);
dd = n - r - 1;
e = 0;
if (dd > 0) {
e = dash_r_fdiv(2 * dd, 3) < 5 ? dash_r_fdiv(2 * dd, 3) : 5;
}
if ((unit === "q") && (4 <= n) && (n <= 6)) {
e = 4 - r > e ? 4 - r : e;
}
up = 2 < dash_r_fdiv(e + 1, 2) ? 2 : dash_r_fdiv(e + 1, 2);
start = Math.floor(lo + 1e-09) - (e - up);
out = [];
for (i = 0; i < (r + 1 + e); i += 1) {
out.push(start + i);
}
return out;
}
function dash_r_ts_calendar(unit, lo, hi, n) {
let params, best, cand, d, t0, k, cst, out, i;
params = DASH_TS_PARAMS[unit];
best = null;
for (cand of dash_r_ts_candidates(unit, lo, hi, n, Math.trunc(params[1][0]))) {
d = cand[0];
t0 = cand[1];
k = cand[2];
cst = dash_r_ts_cost(lo, hi, n, d, t0, t0 + (k - 1) * d, k, cand[3], params);
if (cst !== null) {
if (best === null) {
best = [cst, d, t0, k];
} else {
if (cst < best[0] - 1e-12) {
best = [cst, d, t0, k];
}
}
}
}
if (best === null) {
return [lo, hi];
}
out = [];
for (i = 0; i < best[3]; i += 1) {
out.push(best[2] + i * best[1]);
}
return out;
}
function dash_r_ts_yearly(lo, hi, n) {
let t, a, b, out, v;
t = dash_natscale(lo, hi, n);
if (t !== null) {
if (t.length > 1) {
if (t[1] - t[0] >= 1 - 1e-09) {
return t;
}
}
}
a = Math.ceil(lo - 1e-09);
b = Math.floor(hi + 1e-09);
if (b - a >= 1) {
out = [];
for (v = a; v < (b + 1); v += 1) {
out.push(v);
}
return out;
}
return [Math.floor(lo), Math.ceil(hi)];
}
function dash_r_ts_frac_month(td) {
let fd, c, y, mo, first, dim;
fd = Math.floor(td);
c = dash_r_civil_from_days(fd - 3653);
y = c[0];
mo = c[1];
if ((y < 1) || (y > 9999)) {
return null;
}
first = dash_r_days_from_civil(y, mo, 1);
dim = 31;
if ((y < 9999) || (mo < 12)) {
dim = dash_r_ts_next_month(y, mo) - first;
}
return (y - 1960) * 12 + mo - 1 + (c[2] - 1 + (td - fd)) / dim;
}
// The %td day of month j's first (dash_period_start_days); null outside
// Stata's years.
function dash_r_ts_month_day(j) {
let y;
y = 1960 + dash_r_fdiv(j, 12);
if ((y < _DASH_R_YEARS[0]) || (y > _DASH_R_YEARS[1])) {
return null;
}
return dash_period_start_days(j, "tm") + 3653;
}
// The %tw week of month j's first (dash_period_of_day); null outside
// Stata's years.
function dash_r_ts_month_week(j) {
let td;
td = dash_r_ts_month_day(j);
if (td === null) {
return null;
}
return dash_period_of_day(td - 3653, "tw");
}
function dash_r_ts_week_day(w) {
let y, wk;
y = 1960 + Math.trunc(Math.floor(w / 52.0));
wk = Math.trunc(w - (y - 1960) * 52);
if ((y < 1) || (y > 9999)) {
return null;
}
return dash_r_days_from_civil(y, 1, 1) + 3653 + 7 * wk;
}
// The %tw week a %td day falls in (dash_period_of_day).
function dash_r_ts_day_week(td) {
return dash_period_of_day(Math.floor(td) - 3653, "tw");
}
function dash_r_ts_daily(unit, lo, hi, n) {
let params, kcap, r, best, own, kmax, d, t0, fh, m, k, cst, better, t, i, w, wh, s, wd, starts, w0, v, by_day, flo, fhi, per_step, d0, d1, cand, ticks, whole, j;
params = DASH_TS_PARAMS["m"];
kcap = Math.trunc(params[1][0]);
r = hi - lo;
best = null;
own = [1, 2, 4];
if (unit === "d") {
own = [1, 2, 3];
}
kmax = n + kcap < DASH_TS_MAXT + 1 ? n + kcap : DASH_TS_MAXT + 1;
for (d of own) {
if (r / d > kmax + 1) {
continue;
}
for (t0 of dash_r_ts_pair(lo)) {
fh = (hi - t0) / d;
for (m of dash_r_ts_pair(fh)) {
k = m + 1;
if ((2 <= k) && (k <= kmax)) {
cst = dash_r_ts_cost(lo, hi, n, d, t0, t0 + (k - 1) * d, k, 0.0, params);
if (cst !== null) {
better = true;
if (best !== null) {
better = cst < best[0] - 1e-12;
}
if (better === true) {
t = [];
for (i = 0; i < k; i += 1) {
t.push(t0 + i * d);
}
best = [cst, t];
}
}
}
}
}
}
if (unit === "d") {
w = dash_r_ts_day_week(lo);
wh = dash_r_ts_day_week(hi);
for (s of [1, 2, 3]) {
d = 7.0 * s;
if (r / d > kmax + 1) {
continue;
}
wd = dash_r_ts_week_day(w);
if (wd === null) {
return null;
}
starts = [w];
if (wd < lo) {
starts = [w, w + 1];
}
for (w0 of starts) {
m = Math.floor((wh - w0) / s);
for (k of [m + 1, m + 2]) {
if (!((2 <= k) && (k <= kmax))) {
continue;
}
if (1960 + Math.floor((w0 + (k - 1) * s) / 52.0) > _DASH_R_YEARS[1]) {
continue;
}
t = [];
for (i = 0; i < k; i += 1) {
v = dash_r_ts_week_day(w0 + i * s);
if (v === null) {
return null;
}
t.push(v);
}
cst = dash_r_ts_cost(lo, hi, n, d, t[0], t[k - 1], k, 0.0, params);
if (cst !== null) {
better = true;
if (best !== null) {
better = cst < best[0] - 1e-12;
}
if (better === true) {
best = [cst, t];
}
}
}
}
}
}
by_day = unit === "d";
if (by_day === true) {
flo = dash_r_ts_frac_month(lo);
fhi = dash_r_ts_frac_month(hi);
per_step = 30.436875;
} else {
d0 = dash_r_ts_week_day(Math.floor(lo));
d1 = dash_r_ts_week_day(Math.floor(hi));
if ((d0 === null) || (d1 === null)) {
return null;
}
flo = dash_r_ts_frac_month(d0);
fhi = dash_r_ts_frac_month(d1);
per_step = 365.25 / 12.0 / 7.0;
}
if ((flo === null) || (fhi === null)) {
return null;
}
if (fhi > flo) {
for (cand of dash_r_ts_candidates("m", flo, fhi, n, kcap)) {
d = cand[0];
t0 = cand[1];
k = cand[2];
if (cand[3] !== 0.0) {
continue;
}
ticks = [];
whole = true;
for (i = 0; i < k; i += 1) {
j = dash_r_round_half_even(t0 + i * d);
v = null;
if (by_day === true) {
v = dash_r_ts_month_day(j);
} else {
v = dash_r_ts_month_week(j);
}
if (v === null) {
whole = false;
break;
}
ticks.push(v);
}
if ((whole === false) || (ticks.length === 0)) {
continue;
}
cst = dash_r_ts_cost(lo, hi, n, d * per_step, ticks[0], ticks[ticks.length - 1], k, 0.0, params);
if (cst !== null) {
better = true;
if (best !== null) {
better = cst < best[0] - 1e-12;
}
if (better === true) {
best = [cst, ticks];
}
}
}
}
if (best === null) {
return [lo, hi];
}
return best[1];
}
// float("%.12g" % x): toPrecision(12) rounds an exact tie up, Python to even.
function dash_g12(x) {
    if (!isFinite(x) || x === 0) return x;
    const c = Number(x.toPrecision(12));
    const t = Math.abs(x).toExponential(99).split("e");
    const dg = t[0].replace(".", "");
    if (dg.charAt(12) !== "5" || !/^0*$/.test(dg.slice(13))) return c;
    if (Number(dg.charAt(11)) % 2 === 1) return c;
    const v = Number(dg.charAt(0) + "." + dg.slice(1, 12) + "e" + t[1]);
    return x < 0 ? -v : v;
}
// One value of _stata_dates_to_datetime, as epoch ms; NaN for no date: a
// %td day's milliseconds floored; a period kind's (%tw-%ty) whole period
// at its first day (dash_period_start_days).  Stata's dates bound both:
// the bound holds the first day of every period of the years 100 to 9999
// and of no other.
function dash_ts_unit_to_ms(v, kind) {
    v = Number(v);
    const E = @@DASH_TS_EPOCH@@;
    let ms;
    if (kind === "td") {
        ms = Math.floor(v * 86400000.0);
    } else if (kind === "tw" || kind === "tm" || kind === "tq" || kind === "th"
               || kind === "ty") {
        ms = (dash_period_start_days(Math.floor(v), kind) + 3653) * 86400000.0;
    } else return NaN;
    if (!(isFinite(ms) && ms >= @@DASH_TS_MSMIN@@ && ms <= @@DASH_TS_MSMAX@@)) return NaN;
    return ms + E;
}
function dash_tsnatscale(lo, hi, n, unit) {
    // ARCH-4 option B: while the build draws (never in a page), Stata's
    // own answer for this range where the build holds one.
    if (typeof dashjs_stata === "function") {
        const s = dashjs_stata(lo, hi, n, unit);
        if (s) return s;
    }
    lo = Number(lo); hi = Number(hi); n = Math.trunc(Number(n));
    if (!isFinite(lo) || !isFinite(hi) || !isFinite(n)
            || !Object.prototype.hasOwnProperty.call(DASH_TS_LIMITS, unit)) return null;
    n = Math.max(1, Math.min(n, DASH_TS_MAXT));
    if (hi < lo) { const t = lo; lo = hi; hi = t; }
    const ab = DASH_TS_LIMITS[unit];
    if (lo < ab[0] || hi > ab[1]) return null;
    if (hi === lo) return [lo - 1.0, lo + 1.0];
    if (n === 1) return [lo, hi];
    let out;
    try {
        const r = hi - lo;
        const whole = Math.abs(lo - dash_r_round_half_even(lo)) < 1e-9
            && Math.abs(hi - dash_r_round_half_even(hi)) < 1e-9;
        if (unit === "y") out = dash_r_ts_yearly(lo, hi, n);
        else if (r <= n && whole && ("dwm".indexOf(unit) >= 0 || n >= 7
                 || (unit === "q" && (n >= 5 || r >= 2) && n >= 4))) out = dash_r_ts_tiny(lo, hi, n, unit);
        else if (unit === "d" || unit === "w") out = dash_r_ts_daily(unit, lo, hi, n);
        else out = dash_r_ts_calendar(unit, lo, hi, n);
    } catch (err) {
        return null;
    }
    if (!out || !out.length || out.length > DASH_TS_MAXT + 1) return null;
    return out.map((v) => dash_g12(v));
}
// _dash_axis_count_ticks' date branches: a %td-%ty axis (epoch ms) or a
// date beside a number ("su:<kind>", Stata units); undefined otherwise.
function dash_ts_axis_ticks(lo, hi, n, kind, tab) {
    if (typeof kind !== "string") return undefined;
    // WP-31 D15: Stata's own (tab).
    const pick = (a, b, u) => tab ? dash_stata_pick(tab, a, b, u) : null;
    if (kind.indexOf("su:") === 0) {
        const k = kind.slice(3);
        const su = Object.prototype.hasOwnProperty.call(DASH_TS_UNITS, k) ? DASH_TS_UNITS[k] : null;
        const nat = () => pick(lo, hi, "") || dash_natscale(lo, hi, n);
        if (su === null) return nat();
        return pick(lo, hi, su) || dash_tsnatscale(lo, hi, n, su) || nat();
    }
    if (!Object.prototype.hasOwnProperty.call(DASH_TS_UNITS, kind)) return undefined;
    const unit = DASH_TS_UNITS[kind];
    const a = dash_ms_to_ts_unit(lo, unit), b = dash_ms_to_ts_unit(hi, unit);
    // Past Stata's dates S35's off-date ticks are kept (hold).
    if (a === null || b === null) return null;
    const t = pick(a, b, unit) || dash_tsnatscale(a, b, n, unit);
    if (!t) return null;
    const out = [];
    for (const v of t) {
        const ms = dash_ts_unit_to_ms(v, kind);
        if (isFinite(ms)) out.push(ms);
    }
    return out.length ? out : null;
}
"""
for _tok, _val in (("@@DASH_TS_PARAMS@@", _DASH_TS_PARAMS),
                   ("@@DASH_TS_PER@@", _DASH_TS_PER),
                   ("@@DASH_TS_SUB@@", _DASH_TS_SUB),
                   ("@@DASH_TS_GRIDS@@", _DASH_TS_GRIDS),
                   ("@@DASH_TS_YEARS@@", _DASH_TS_YEARS),
                   ("@@DASH_TS_LIMITS@@", _DASH_TS_LIMITS),
                   ("@@DASH_TS_UNITS@@", _DASH_TS_UNITS),
                   ("@@DASH_TS_MAXT@@", _MAX_AXIS_TICKS),
                   ("@@DASH_TS_MSMIN@@", _STATA_MS_MIN),
                   ("@@DASH_TS_MSMAX@@", _STATA_MS_MAX),
                   ("@@DASH_TS_EPOCH@@", _STATA_EPOCH_UNIX_MS)):
    _DASH_TSNATSCALE_JS = _DASH_TSNATSCALE_JS.replace(
        _tok, "(%s)" % json.dumps(_val))
del _tok, _val


def _dash_ts_kind(kind):
    """True for a kind _tsnatscale ticks: a %td-%ty axis or a date beside a
    number in Stata units (``"su:<kind>"``; WP-30 P1.3b)."""
    return isinstance(kind, str) and (
        kind in _DASH_TS_UNITS
        or (kind.startswith("su:") and kind[3:] in _DASH_TS_UNITS))


def _dash_axis_count_ticks(lo, hi, n, kind=None, table=None):
    """twoway's ticks for ``#n`` on an axis whose layers draw *lo* to *hi*,
    as positions on the Bokeh axis, or None for none: the page's
    ``dash_axis_ticks`` (natscale over the data for a linear axis, less the
    ticks a log axis cannot draw for "log"; %tc and %tC natscale over
    Stata's milliseconds; a date kind _tsnatscale in the variable's own
    unit; ``"su:<k>"`` a date beside a number in Stata units), with
    Stata's own answers for a range *table* holds or Stata gives as the
    page is built (:func:`_dash_js_stata`; WP-31 D15, WP-34 AX-3).  A kind
    the rule does not know is read as linear.  An axis reaching past
    Stata's dates takes :func:`_dash_off_date_ticks` (WP-30 P1.23a,
    D-35k; asked of Python through :func:`_dash_off_date_answer`), which
    the page holds as the build drew them."""
    if not (isinstance(kind, str) and (
            kind in ("log", "tc", "tC") or kind in _DASH_TS_UNITS
            or kind.startswith("su:"))):
        kind = None
    return _dash_js_stata(table, "dash_axis_ticks", lo, hi, n, kind, None)


#: WP-31 D15: the most entries a spec's ``stata_ticks`` table may hold, the
#: most ticks one entry may hold, and the units an entry may name ("" is
#: _natscale; the letters are _tsnatscale's, _DASH_TS_UNITS' values).
_DASH_STATA_TICK_MAX = 512
_DASH_STATA_TICK_UNITS = ("", "d", "w", "m", "q", "h", "y")
#: _tsnatscale's option word for each unit (B/_/_tsnatscale.sthlp).
_DASH_STATA_TS_WORDS = {"d": "daily", "w": "weekly", "m": "monthly",
                        "q": "quarterly", "h": "halfyearly", "y": "yearly"}


def _dash_stata_num(v):
    """*v* is a finite int or float, not a bool (WP-31 D15)."""
    return (isinstance(v, (int, float)) and not isinstance(v, bool)
            and math.isfinite(float(v)))


def _dash_stata_unit_of(fmt):
    """The _tsnatscale unit of a display format: d w m q h y for %td-%ty,
    "" for a number, %tc or %tC (natscale over milliseconds), WP-31 D15."""
    m = re.match(r"%-?t([cCdwmqhy])", str(fmt or ""))
    if not m:
        return ""
    return "" if m.group(1) in "cC" else m.group(1)


def _dash_stata_pick(table, lo, hi, n, unit):
    """The ticks Stata's own routine gave for ``#n`` over *lo* to *hi* in
    *unit* ("" for _natscale), from *table* (:func:`_dash_stata_tick_table`),
    or None when the table holds no such range (WP-31 D15).  The range
    matches within 1e-9 of its span: both ends are the same doubles when
    the rows are the ones the export summarized."""
    if not table:
        return None
    try:
        lo, hi, n = float(lo), float(hi), int(n)
    except (TypeError, ValueError, OverflowError):
        return None
    if not (math.isfinite(lo) and math.isfinite(hi)):
        return None
    rows = [[r0, r1, ru, list(ticks)] for r0, r1, rn, ru, ticks in table
            if rn == n]
    return _dash_js("dash_stata_pick", rows, lo, hi, unit)


def _dash_stata_tick_table(build_options):
    """The spec's ``stata_ticks`` (WP-31 D15) as a list of ``(lo, hi, n,
    unit, ticks)``, or None: entries dash.ado wrote at export from Stata's
    ``_natscale``/``_tsnatscale`` over each axis's rows
    (:func:`_dash_stata_ticks_take`).  Numbers and unit letters only; an
    entry of any other shape is dropped; at most ``_DASH_STATA_TICK_MAX``
    rows of ``stata_ticks`` (the export's), then at most
    ``_DASH_STATA_ORACLE_MAX`` rows of ``stata_ticks_build`` (the answers
    the served pre-pass asked at build, WP-34 AX-3), each of at most
    ``_MAX_AXIS_TICKS + 1`` ticks, are kept."""
    bo = build_options if isinstance(build_options, dict) else {}
    raw, built = bo.get("stata_ticks"), bo.get("stata_ticks_build")
    if not isinstance(raw, list) and not isinstance(built, list):
        return None
    rows = ((raw[:_DASH_STATA_TICK_MAX] if isinstance(raw, list) else [])
            + (built[:_DASH_STATA_ORACLE_MAX] if isinstance(built, list)
               else []))

    num = _dash_stata_num
    out = []
    for row in rows:
        if not (isinstance(row, list) and len(row) == 5):
            continue
        lo, hi, n, unit, ticks = row
        if not (num(lo) and num(hi) and num(n) and float(n) == int(n)
                and unit in _DASH_STATA_TICK_UNITS
                and isinstance(ticks, list)
                and 0 < len(ticks) <= _MAX_AXIS_TICKS + 1
                and all(num(t) for t in ticks)):
            continue
        out.append((float(lo), float(hi), int(n), unit,
                    tuple(float(t) for t in ticks)))
    return out or None


def _dash_stata_ticks_of(unit, lo, hi, mn, mx, delta, count, listed):
    """The ticks of one _natscale/_tsnatscale answer (WP-31 D15), or None.

    _natscale (*unit* ""): from r(min) in steps of r(delta) while at most
    r(max) -- the graph's own rule (test/fixtures/natscale_truth.json
    "quirk": r(max) can be the data's maximum) -- written as the model
    writes its ticks (15 digits); None where natscale's 32-bit step count
    overflows (twoway then draws the data's ends less and plus one, the
    model's rule).  _tsnatscale: r(list) when it is given (measured
    16oct2026: daily and weekly answers list their ticks in r(list), not
    the r(ticks) the help names), else r(min) + k*r(delta) for k below
    r(n), at 12 digits as the model writes them."""
    vals = []
    try:
        if unit == "":
            d = float(delta)
            if not (math.isfinite(d) and d > 0 and math.isfinite(mn)
                    and math.isfinite(mx)):
                return None
            p = 10.0 ** math.floor(math.log10(d))
            if max(abs(lo), abs(hi)) >= _DASH_NATSCALE_INT_LIMIT * p:
                return None
            k = 0
            while mn + k * d <= mx + 1e-9 * d and k <= _MAX_AXIS_TICKS:
                v = mn + k * d
                # A step onto zero is 0, not the sum's residue
                # (-0.3 + 3 * 0.1 is 5.6e-17).
                vals.append(0.0 if abs(v) < 1e-9 * d
                            else float("%.15g" % v))
                k += 1
        else:
            words = (listed or "").split()
            if words:
                vals = [float(w) for w in words]
            else:
                d, c = float(delta), int(count)
                if not (math.isfinite(d) and d > 0 and 0 < c
                        <= _MAX_AXIS_TICKS + 1 and math.isfinite(mn)):
                    return None
                vals = [mn + k * d for k in range(c)]
            vals = [float("%.12g" % v) for v in vals]
    except (TypeError, ValueError, OverflowError):
        return None
    if not vals or len(vals) > _MAX_AXIS_TICKS + 1 or not all(
            math.isfinite(v) for v in vals):
        return None
    return vals


_DASH_STATA_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,31}\Z")
#: Plot types whose axis is not their variables' range: Stata's answer
#: over the variables would never match the drawn range (WP-31 D15).
_DASH_STATA_TICK_SKIP = frozenset((
    # BEGIN table _DASH_STATA_TICK_SKIP (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "histogram", "kdensity", "function", "scatteri", "pci", "pcarrowi",
    # END table _DASH_STATA_TICK_SKIP
))


def _dash_stata_tick_requests(graphs, formats, frame_cols=None):
    """The ranges whose Stata ticks the export asks for (WP-31 D15): per
    graph and drawn axis (letter and axis numbers; ``horizontal`` swaps the
    letters), the series on it as ``(variables, qualifier columns,
    complete-case variables)``, each unit its variables' formats give (""
    for a number or %tc/%tC, d-y for %td-%ty) and each count the graph's
    options name (``#N``, xmtick and xmlabel included) besides 5, and 4
    for a by() graph (WP-34 AX-3).  A by() graph's panels are asked for
    each (the by() variable).  Only Stata names and dash's ``__dashq<k>``
    columns are returned: the qualifier text is never read (DECISIONS A25).

    WP-44 AX-19: each variable of a layer is read over the layer's own
    rows, a row its partner misses included, as twoway reads it and the
    renderers draw the axis (:func:`_dash_layer_rows_vars`; measured,
    axis_rows_truth.json): its series name no complete-case variable.
    lowess, fpfit and fpfitci read x so and y one series per y over the
    rows holding that y and the x; the fits twoway ticks over the rows
    they fit (lfit, qfit, lpoly, the ci fits, mband, mspline) are one
    series per y (that y and the x variables) -- WP-34 TR-4's rule, the
    renderers' rows (test_stata_ticks.py::TestTheRowRule)."""
    out = []
    fm = formats if isinstance(formats, dict) else {}
    fcols = frame_cols if isinstance(frame_cols, dict) else {}

    for g in graphs or ():
        if not isinstance(g, dict):
            continue
        go = g.get("graph_options")
        go = go if isinstance(go, dict) else {}
        # A graph that reads a variable from its frame's split column
        # (WP-33 33-07) asks for that column's range, in its format.
        _vmap = {v: e["col"] for v, e in
                 (fcols.get(go.get("name", "")) or {}).items()}
        counts = {5}
        for k, v in go.items():
            # WP-34 AX-3: xmtick(#N) and xmlabel(#N) are asked too.
            if isinstance(v, str) and re.match(r"[xy]\d?m?(label|tick)\Z",
                                               str(k)):
                for m in re.finditer(r"#\s*(\d{1,3})", v):
                    if 2 <= int(m.group(1)) <= 99:
                        counts.add(int(m.group(1)))
        gq = g.get("qual_col")
        by = ""
        bm = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]{0,31})\b",
                      str(go.get("by", "") or ""))
        if bm:
            by = bm.group(1)
            # WP-34 AX-3: a by() panel is ticked at the scheme's count less
            # one (4 in every shipped scheme, _dash_by_numticks); another
            # scheme's count is asked as the page is built.
            counts.add(4)
        groups: dict = {}
        for p in g.get("plots") or ():
            if not isinstance(p, dict):
                continue
            if str(p.get("type", "")).strip().lower() in _DASH_STATA_TICK_SKIP:
                continue
            o = p.get("options")
            o = o if isinstance(o, dict) else {}
            # The keys dash.ado writes a layer's variables under: a range
            # layer's two y, a pc layer's two pairs.
            ys = [_vmap.get(v, v)
                  for k in ("yvar", "yvar1", "yvar2", "y1var", "y2var")
                  for v in str(p.get(k, "") or "").split()]
            xs = [_vmap.get(v, v) for k in ("xvar", "x1var", "x2var")
                  for v in str(p.get(k, "") or "").split()]
            if not all(_DASH_STATA_NAME_RE.match(v) for v in ys + xs):
                continue
            hz = _dash_is_horizontal(p)
            marks = [q for q in (gq, p.get("qual_col"))
                     if isinstance(q, str) and (lambda _m: _m is not None
                                                and _m.group(1) == "q")(
                                                    _DASH_ANY_COL_RE.match(q))]
            # WP-34 TR-4: the series and the variables each one's rows need.
            simple = not any(str(p.get(k, "") or "").strip() for k in
                             ("yvar1", "yvar2", "y1var", "y2var",
                              "x1var", "x2var"))
            # WP-44 AX-19: each variable over the layer's own rows.
            own = _dash_layer_rows_vars(p)
            if own["x"] or own["y"]:
                series = []
                if ys and own["y"]:
                    series.append((tuple(ys), (), ()))
                elif ys:
                    series += [((y,), (), (y,) + tuple(xs)) for y in ys]
                if xs:
                    series.append(((), tuple(xs), ()) if own["x"]
                                  else ((), tuple(xs), tuple(ys + xs)))
            elif ys and simple:
                series = [((y,), tuple(xs), (y,) + tuple(xs)) for y in ys]
            else:
                series = [(tuple(ys), tuple(xs), tuple(ys + xs))]
            for sy, sx, cc in series:
                for letter, vs in (("y", sy), ("x", sx)):
                    if not vs:
                        continue
                    drawn = {"y": "x", "x": "y"}[letter] if hz else letter
                    axn = str(o.get(letter + "axis", "") or "1").split()[:1] \
                        or ["1"]
                    key = (drawn, axn[0])
                    groups.setdefault(key, []).append(
                        (tuple(vs), tuple(marks), cc))
        for key in sorted(groups):
            layers = groups[key]
            units = sorted({_dash_stata_unit_of(fm.get(v)) for vs, _m, _c
                            in layers for v in vs})
            for unit in units:
                for n in sorted(counts):
                    out.append({"layers": layers, "unit": unit, "n": n,
                                "by": by})
    return out


#: WP-31 D15: the most ranges one export asks Stata for.
_DASH_STATA_TICK_REQ_MAX = 128


def _dash_stata_tick_plan(names, formats_text, frame_cols_text=""):
    """The requests dash.ado's ``_dash_stata_ticks_gen`` runs at export
    (WP-31 D15), as one line: each ``<n> <unit> <byvar> <layer>...`` (the
    arguments of ``_dash_axis_ticks_stata``), joined by ";".  *names* are
    the caller's locals holding the graphs' JSON, read by value; only Stata
    names, ``__dashq<k>`` columns, digits, unit letters, "-", "+" and ":"
    are written (:func:`_dash_stata_tick_requests`).  "" when there is
    nothing to ask or Stata's interface is absent."""
    try:
        import sfi
    except ImportError:
        return ""
    graphs = []
    for nm in str(names or "").split():
        try:
            g = json.loads(sfi.Macro.getLocal(nm))
        except (TypeError, ValueError):
            continue
        graphs.extend(g if isinstance(g, list) else [g])
    try:
        formats = json.loads(formats_text or "{}")
    except (TypeError, ValueError):
        formats = {}
    # The split columns' map (WP-33 33-07), "" or text that is not an
    # object read as none.
    try:
        _fc = json.loads(frame_cols_text or "{}")
        # WP-35 DT-19: the split columns' prefix, read off their names.
        _fcp = _DASH_RP_DEFAULT
        if isinstance(_fc, dict):
            for _fg in _fc.values():
                for _fe in (_fg.values() if isinstance(_fg, dict) else ()):
                    _fm = _DASH_ANY_COL_RE.match(str((_fe or {}).get("col", ""))
                                                 if isinstance(_fe, dict)
                                                 else "")
                    if _fm is not None:
                        _fcp = _fe["col"][:_fm.start(1)]
        _fc = _dash_frame_cols_named(
            {"_dash_prefix": _fcp,
             "build_options": {"frame_cols": _fc}}) if isinstance(
                _fc, dict) else {}
    except ValueError:
        _fc = {}
    out = []
    for rq in _dash_stata_tick_requests(graphs, formats, _fc):
        # WP-34 TR-4: <axis vars>:<marks>:<complete-case vars>.
        layers = " ".join("+".join(vs) + ":" + "+".join(ms) + ":"
                          + "+".join(cc) for vs, ms, cc in rq["layers"])
        line = "%d %s %s %s" % (rq["n"], rq["unit"] or "-",
                                rq["by"] or "-", layers)
        if line not in out:
            out.append(line)
    return ";".join(out[:_DASH_STATA_TICK_REQ_MAX])


def _dash_stata_ticks_take(request):
    """The entries ``[lo, hi, n, unit, ticks]`` of the answer
    ``_dash_axis_ticks_stata <request>`` just left in r(), comma-joined
    (no brackets), or "" (WP-31 D15).  Read through sfi in full double
    precision; a group with no range or no answer is skipped."""
    try:
        import sfi
    except ImportError:
        return ""
    w = str(request or "").split()
    if len(w) < 3:
        return ""
    try:
        n = int(w[0])
    except ValueError:
        return ""
    unit = "" if w[1] == "-" else w[1]
    if unit not in _DASH_STATA_TICK_UNITS:
        return ""
    ng = sfi.Scalar.getValue("r(ng)")
    if ng is None or not math.isfinite(ng):
        return ""
    rows = []
    for k in range(1, min(int(ng), 64) + 1):
        sv = [sfi.Scalar.getValue("r(%s%d)" % (nm, k))
              for nm in ("lo", "hi", "min", "max", "delta", "n")]
        lo, hi = sv[0], sv[1]
        if lo is None or hi is None or not (
                math.isfinite(lo) and math.isfinite(hi)) or lo >= hi:
            continue
        nan = float("nan")
        ticks = _dash_stata_ticks_of(
            unit, lo, hi, *[v if v is not None else nan for v in sv[2:5]],
            sv[5] if sv[5] is not None and math.isfinite(sv[5]) else 0,
            sfi.Macro.getGlobal("r(list%d)" % k))
        if ticks:
            rows.append(json.dumps([lo, hi, n, unit, ticks],
                                   separators=(",", ":")))
    return ",".join(rows)


def _dash_off_date_ticks(lo, hi, n, kind, table=None):
    """The ticks of a date axis that reaches past Stata's dates, over its
    Stata numbers, each placed by ``_dash_literal_to_ms`` (WP-30 P1.23a,
    D-35k): Bokeh's year ticker builds ``Date.UTC(year, 0, 1)``, which
    reads a year 0-99 as 1900-1999.  twoway ticks it by _tsnatscale in the
    kind's unit (natscale over milliseconds for %tc and %tC), which past
    Stata's dates spaces its ticks evenly (WP-44 AX-15 residual; measured:
    test/fixtures/ax15_residual_truth.json, ``_tsnatscale 14977 100000000
    5, daily`` lists 14977 25011233 ... 100000001): Stata's answer from
    *table* or asked as the page is built (:func:`_dash_stata_or_model`),
    else natscale over the numbers, as dash's model has no rule there.  A
    period kind takes whole periods only.  None when an end has no number
    or no tick is left."""
    a = _dash_stata_number_of(lo, kind)
    b = _dash_stata_number_of(hi, kind)
    if a is None or b is None:
        return None
    a, b = min(a, b), max(a, b)
    unit = _DASH_TS_UNITS.get(kind, "")
    t = ((_dash_stata_pick(table, a, b, n, unit)
          or _dash_stata_oracle_kept(table, a, b, n, unit)) if a < b
         else None) or _dash_natscale_ticks(a, b, n) or []
    if kind not in ("td", "tc", "tC"):
        t = [v for v in t if float(v) == math.floor(float(v))]
    if not t:
        return None
    ms = _dash_literal_to_ms(np.asarray(t, dtype=float), kind)
    out = [float(v) for v in ms if np.isfinite(v)]
    return out or None


def _dash_finish_off_date_axes(fig):
    """Tick each date axis of *fig* whose layers reach past Stata's dates
    by ``_dash_off_date_ticks`` in place of Bokeh's ``DatetimeTicker``
    (WP-30 P1.23a, D-35k).  An option's ticker is left alone.  Returns how
    many axes it changed."""
    from bokeh.models import DatetimeAxis, DatetimeTicker, FixedTicker
    E = float(_STATA_EPOCH_UNIX_MS)
    lo_ok, hi_ok = _STATA_MS_MIN + E, _STATA_MS_MAX + E
    changed = 0
    for side in ("below", "above", "left", "right"):
        for ax in list(getattr(fig, side, None) or []):
            if not isinstance(ax, DatetimeAxis):
                continue
            if type(ax.ticker) is not DatetimeTicker:
                continue
            letter = "x" if side in ("below", "above") else "y"
            name = (ax.x_range_name if letter == "x" else ax.y_range_name)
            kind = _dash_axis_date_kind(
                fig, letter if name == "default" else name)
            if kind is None:
                continue
            _cols, vals = _dash_secondary_values(
                fig, letter + "_range_name", name)
            if not vals:
                continue
            lo, hi = min(vals), max(vals)
            if lo_ok <= lo and hi <= hi_ok:
                continue
            nt = (getattr(fig, "_dash_numticks", None) or {}).get(letter, 5)
            ax.ticker = FixedTicker(
                ticks=_dash_off_date_ticks(
                    lo, hi, nt, kind,
                    table=getattr(fig, "_dash_stata_ticks", None)) or [])
            changed += 1
    return changed


#: #N / ##N, with an optional numlist ("label"...) after it (US-14.4,
#: WP-28 S14): dash's own reproduction of axis_label_options.sthlp's
#: "[rule] [numlist ...]" grammar, so `#5 50 "fifty"` keeps both instead
#: of losing the #5.  A double hash is read the same as a single one: no
#: probe of this section distinguishes them.
_DASH_AXIS_RULE_RE = re.compile(r"\A#{1,2}\s*(\d+)\s*(.*)\Z", re.S)

#: WP-31 D1: twoway's minor-only rule ``##N`` at the head of an axis
#: option -- N-1 minor ticks between each pair of major ticks
#: (axis_label_options.sthlp: "##N ... allowed with mlabel() and mtick()
#: only"); on xlabel()/xtick() twoway notes "##N ignored, only allowed for
#: minor ticks" and draws as if it were absent (test/fixtures/
#: minor_tick_truth.json ``m_refusal``).
_DASH_MINOR_RULE_RE = re.compile(r"\A\s*##\s*(\d{1,9})(?=\s|\Z)")


#: WP-44 AX-5: the parts of a custom option twoway logs nowhere (its
#: gridstyle edits), as spec keys (_gs_parse_and_log_tickset.ado, "log
#: the edit").
_DASH_CUSTOM_GRID_KEYS = (
    # BEGIN table _DASH_CUSTOM_GRID_KEYS (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "glwidth", "glcolor", "glpattern", "gmin", "gmax", "gextend",
    # END table _DASH_CUSTOM_GRID_KEYS
)


def _dash_axis_custom(out, tick=False):
    """A label or tick option's ``custom`` as twoway reads it (WP-44 AX-5;
    measured: test/fixtures/tick_style_truth.json ``ax5_*``).  twoway
    logs no gridstyle edit of a custom option, so ``glcolor()`` and the
    other grid-line words change nothing (``ax5_add_custom_grid``;
    ``grid``/``nogrid`` still turn the grid on and off).  Its label and
    tick edits style the option's own ticks only: on a tick option
    (*tick*) those are the option's positions, drawn with their own look;
    on a label option without ``add`` they are the axis's labels, all
    styled (``ax5_custom_full``).  With ``add`` twoway keeps the axis's
    other labels in their look (``ax5_add_custom_lab``); Bokeh draws one
    label and tick look per axis, so dash draws the edits on every label
    of the axis (ruling D73, dash.sthlp Differences from twoway item 17).
    Edits *out* in place."""
    out["custom"] = True
    for k in _DASH_CUSTOM_GRID_KEYS:
        out[k] = None


#: WP-44 AX-14/AX-8: the style sub-options an axis option's text is
#: expanded for, in the order their sub-options are spliced (a tickset
#: first, as twoway applies a style before the option's own edits).
_DASH_AXIS_STYLE_ORDER = (
    # BEGIN table _DASH_AXIS_STYLE_ORDER (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "style", "tstyle", "gstyle", "tlstyle", "glstyle", "labstyle",
    # END table _DASH_AXIS_STYLE_ORDER
)
#: The label look a tick option draws no label for: a style's label edits
#: are not spliced into xtick()/xmtick() (a typed one is named there).
_DASH_AXIS_STYLE_LABEL_WORDS = frozenset((
    # BEGIN table _DASH_AXIS_STYLE_LABEL_WORDS (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "labels", "nolabels", "labgap", "labsize", "labcolor", "labjustification",
    "angle",
    # END table _DASH_AXIS_STYLE_LABEL_WORDS
))
#: Text that may name a style sub-option (style() from sty, gstyle() from
#: gs, glstyle() from gls): only such text is tokenised.
_DASH_AXIS_STYLE_HINT = re.compile(r"sty|gs|gls")


def _dash_axis_style_text(text, scheme, letter="y", minor=False, tick=False,
                          note=True):
    """One axis label or tick option's *text* with the sub-options its
    style names stand for (:meth:`SchemeParser.axis_style_tokens`) spliced
    before its own, so an explicit edit wins (WP-44 AX-14, AX-8; D-44-02.e):
    ``", tstyle(major_notick)"`` is ``", noticks labgap(tiny)
    tstyle(major_notick)"``.  *text* itself when it names no style or
    *scheme* is None."""
    if not isinstance(text, str) or scheme is None \
            or not _DASH_AXIS_STYLE_HINT.search(text):
        return text
    head, tail = _dash_axis_head_split(text)
    if not tail:
        return text
    toks = _dash_by_tokens(tail.lstrip(",").strip())
    names, _ = _dash_subopt_resolve([toks], _DASH_AXLABEL_SUBOPT_TABLE)
    found = {}
    for tok, nm in zip(toks, names[0] if names else []):
        if nm in _DASH_AXIS_STYLE_ORDER and "(" in tok:
            found[nm] = _dash_subopt_arg(tok)
    add = []
    for nm in _DASH_AXIS_STYLE_ORDER:
        if nm in found and not (tick and nm == "labstyle"):
            add += scheme.axis_style_tokens(nm, found[nm], letter, minor,
                                            note=note)
    if tick:
        add = [t for t in add
               if t.split("(", 1)[0] not in _DASH_AXIS_STYLE_LABEL_WORDS]
    if not add:
        return text
    return head + ", " + " ".join(add + toks)


def _dash_scale_style_expand(raw, scheme, letter, note=True):
    """``(scale_value, label_tokens)`` for an xscale()/yscale() value
    holding style() (WP-44 AX-9, D-44-03.c): the value without its
    style() tokens, the axisstyle's scale tokens before the rest (the
    explicit sub-options win), and the label option's tokens
    (:meth:`SchemeParser.axis_scale_style_tokens`; the last style() of the
    value is read, as its copies are merged).  None when the value holds
    no style()."""
    toks = _dash_by_tokens(str(raw or "").strip())
    styles = [t for t in toks if _dash_scale_name(t) == "style" and "(" in t]
    if not styles:
        return None
    rest = [t for t in toks if not (_dash_scale_name(t) == "style"
                                    and "(" in t)]
    sc, lab = scheme.axis_scale_style_tokens(
        _dash_subopt_arg(styles[-1]), letter, note=note)
    return " ".join(list(sc) + rest), list(lab)


def _dash_label_tokens_first(raw, toks):
    """An axis label option's value *raw* with sub-option tokens *toks*
    first among its sub-options (an explicit one after them wins), its
    rule or list kept: ``""`` with ``["nogrid"]`` is ``", nogrid"``."""
    head, tail = _dash_axis_head_split(str(raw or ""))
    rest = tail.lstrip(",").strip()
    return head.rstrip() + ", " + " ".join(list(toks) + ([rest] if rest
                                                         else []))


def _dash_axis_styles_expand(graph_opts, scheme, note=True):
    """*graph_opts* with every axis label and tick option's style names
    expanded (:func:`_dash_axis_style_text`): ``xlabel``, ``xtick``,
    ``xmlabel``, ``xmtick``, their ``2`` forms and the ``axisn`` entries,
    for x and y.  The same dict when nothing changes, else a copy (the
    spec is never written).  Run once per figure in both modes, before
    any option is read."""
    if not isinstance(graph_opts, dict) or scheme is None:
        return graph_opts
    out = None
    # WP-44 AX-9: xscale()/yscale() style() first, so the label option's
    # style() it gives is expanded below with the rest.
    for letter in ("x", "y"):
        for sfx in ("", "2"):
            v = graph_opts.get(letter + "scale" + sfx)
            if not isinstance(v, str) or "sty" not in v.lower():
                continue
            got = _dash_scale_style_expand(v, scheme, letter, note)
            if got is None:
                continue
            out = dict(graph_opts) if out is None else out
            out[letter + "scale" + sfx] = got[0]
            if got[1]:
                lk = letter + "label" + sfx
                out[lk] = _dash_label_tokens_first(
                    str(out.get(lk, "") or ""), got[1])
    for letter in ("x", "y"):
        for fam in ("label", "tick", "mlabel", "mtick"):
            for k in (letter + fam, letter + fam + "2"):
                v = graph_opts.get(k)
                if not isinstance(v, str) or \
                        not _DASH_AXIS_STYLE_HINT.search(v):
                    continue
                nv = _dash_axis_style_text(v, scheme, letter,
                                           fam.startswith("m"),
                                           fam.endswith("tick"), note)
                if nv != v:
                    out = dict(graph_opts) if out is None else out
                    out[k] = nv
    axisn = graph_opts.get("axisn")
    if isinstance(axisn, dict):
        new_n = None
        for an, entry in axisn.items():
            letter = str(an)[:1]
            if not isinstance(entry, dict) or letter not in ("x", "y"):
                continue
            new_e = None
            for fam in ("label", "tick", "mlab", "mlabel", "mtick"):
                v = entry.get(fam)
                if not isinstance(v, str) or \
                        not _DASH_AXIS_STYLE_HINT.search(v):
                    continue
                nv = _dash_axis_style_text(v, scheme, letter,
                                           fam.startswith("m"),
                                           fam.endswith("tick"), note)
                if nv != v:
                    new_e = dict(entry) if new_e is None else new_e
                    new_e[fam] = nv
            if new_e is not None:
                new_n = dict(axisn) if new_n is None else new_n
                new_n[an] = new_e
        if new_n is not None:
            out = dict(graph_opts) if out is None else out
            out["axisn"] = new_n
    return graph_opts if out is None else out


def _dash_parse_axis_spec(raw, minor=False, tick=False):
    """Parse Stata's full ``axis_label`` grammar.

    Handles a numlist (every form of TR-14.1/BR-14.4, including the
    ``a(b)c`` increment form), ``#N``/``##N`` (alone or before a labelled
    list, US-14.4), ``minmax``, ``none``, explicit ``value "label"``
    pairs (BR-14.1/14.2/14.3), and the sub-options ``format()``,
    ``labsize()``, ``angle()``, ``grid``, ``nogrid`` and ``valuelabel``
    (minimum ``val``, honoured from G16's task onward; TR-14.4).  The
    generated app used to carry a 14-line parser that read a bare numlist
    and angle() and nothing else, so ``xlabel(2000(1000)4000)`` fixed the
    ticks when saved and was ignored when served.

    Returns:
        A dict with keys ``mode`` (``"default"``, ``"explicit"``,
        ``"count"``, ``"minmax"`` or ``"none"``), ``ticks``, ``count``,
        ``labels``, ``format``, ``labsize``, ``angle``, ``grid``,
        ``valuelabel``, ``norescale`` (WP-28 B2) and ``add`` (WP-30
        P1.18b): True when the tail says ``add`` and the head begins with
        a value, so the listed values join the axis's default ticks
        (:func:`_dash_axis_add`).  After a leading rule -- ``a(b)c``,
        ``#N``/``##N``, ``minmax``, ``none`` -- or with no values twoway
        spends ``add`` (``ylabel(15(10)35, add)`` draws 15 25 35, measured
        in test/fixtures/axis_add_truth.json), and so does this.

    WP-31 D1: ``between`` is the N of a leading ``##N`` when *minor* (an
    xmtick()/xmlabel() spec; 0 draws nothing, as twoway's
    suggest_between_ticks exits below 1); without *minor* the token is
    twoway's "##N ignored" note's (``between_ignored``, the token as
    typed) and the rest of the head is read without it.
    """
    out = {"mode": "default", "ticks": [], "count": None,
           "labels": {}, "format": None, "labsize": None,
           "angle": None, "grid": None, "valuelabel": False,
           "norescale": False, "add": False, "unsupported": [],
           # WP-30 P1.18a: the label and tick look (None: not given).
           "show_labels": None, "show_ticks": None, "labcolor": None,
           "tlength": None, "tposition": None, "angle_bad": None,
           # WP-31 D1: ##N (minor options) or the ignored token.
           "between": None, "between_ignored": None,
           # WP-31 D6: the label, tick and grid look (None: not given);
           # rule is True when the head is an a(b)c rule as typed.
           "labgap": None, "labjust": None, "labalign": None,
           "alternate": False, "altgap": None, "tlwidth": None,
           "tlcolor": None, "tlpattern": None, "glwidth": None,
           "glcolor": None, "glpattern": None, "gmin": None, "gmax": None,
           "gextend": None, "rule": False,
           # WP-44 AX-8: labelminlen()'s count (None: not given).
           "minlen": None}
    if not raw or not str(raw).strip():
        return out
    text = str(raw)

    # The head/tail split is quote-aware (TR-14.2): Stata also accepts a
    # comma-separated numlist, which must survive, and a comma inside a
    # compound-quoted label, which used to end the split early
    # (`xlabel(1 "a, b" 2 "c")`).
    head, tail = _dash_axis_head_split(text)
    # The tail's tokens are named as twoway's tickset parser names them
    # (WP-30 P1.19): lower case only, from each minimum (labs, ang, for,
    # g, nog, val) to the full name.  Values are read from those tokens
    # alone -- never by a search over the whole text, which read a quoted
    # label such as "labsize(large)" as a sub-option.  Within the copy the
    # positive word wins (grid over nogrid), as twoway's code order has it.
    out["typed"] = {}
    if tail:
        _toks = _dash_by_tokens(tail.lstrip(",").strip())
        _names, _ = _dash_subopt_resolve([_toks],
                                         _DASH_AXLABEL_SUBOPT_TABLE)
        _seen = set()
        for _tok, _nm in zip(_toks, _names[0] if _names else []):
            if _nm not in _DASH_AXLABEL_HONOURED:
                out["unsupported"].append(_tok)
                continue
            _seen.add(_nm)
            out["typed"][_nm] = _tok
            _arg = (_dash_subopt_arg(_tok) if "(" in _tok else "")
            if _nm == "format":
                out["format"] = _arg
            elif _nm == "labsize":
                out["labsize"] = _arg
            elif _nm == "angle":
                out["angle"] = _parse_axis_angle("angle(" + _arg + ")")
                out["angle_bad"] = None
                if out["angle"] is None:
                    # twoway notes a name it does not know (Vertical,
                    # stacked) and draws the labels level (WP-30 P1.18a).
                    out["angle"] = 0.0
                    out["angle_bad"] = _arg
            elif _nm == "norescale":
                out["norescale"] = True
            elif _nm == "add":
                out["add"] = True
            elif _nm in ("labcolor", "tlength", "tposition"):
                out[_nm] = _arg
            elif _nm in ("labgap", "altgap", "tlwidth", "tlcolor",
                         "tlpattern", "glwidth", "glcolor", "glpattern"):
                out[_nm] = _arg
            elif _nm == "labjustification":
                out["labjust"] = _arg
            elif _nm == "labalignment":
                out["labalign"] = _arg
            elif _nm == "alternate":
                out["alternate"] = True
            elif _nm == "labelminlen":
                # WP-44 AX-8: an integer (dash.ado checks it, as twoway's
                # syntax does); 0 or less asks for nothing.
                try:
                    out["minlen"] = max(0, min(int(_arg.strip()), 255))
                except (TypeError, ValueError, OverflowError):
                    out["minlen"] = None
        # WP-31 D6: the positive word wins within one copy, as for grid.
        for _w in ("gmin", "gmax", "gextend"):
            if _w in _seen:
                out[_w] = True
            elif "no" + _w in _seen:
                out[_w] = False
        # WP-44 AX-8: twoway applies pgmgrid/nopgmgrid before grid/nogrid,
        # the later edit winning (tick_style_truth.json ax8_pgmgrid:
        # nogrid pgmgrid draws no grid).
        if "grid" in _seen:
            out["grid"] = True
        elif "nogrid" in _seen:
            out["grid"] = False
        elif "pgmgrid" in _seen:
            out["grid"] = True
        elif "nopgmgrid" in _seen:
            out["grid"] = False
        out["valuelabel"] = "valuelabels" in _seen
        # The positive word wins within one copy, as for grid; showlabels
        # is labels and noshowlabels nolabels (WP-44 AX-8; ax8_order_*).
        if "labels" in _seen or "showlabels" in _seen:
            out["show_labels"] = True
        elif "nolabels" in _seen or "noshowlabels" in _seen:
            out["show_labels"] = False
        if "ticks" in _seen:
            out["show_ticks"] = True
        elif "noticks" in _seen:
            out["show_ticks"] = False

    head = head.strip()
    # WP-30 P1.18b: add holds only after a head that begins with a value
    # (a quoted label counts as one); a rule or no values spends it.
    if out["add"]:
        _first = head.split(None, 1)[0] if head else ""
        if (not _first or _first.lower() in ("none", "minmax")
                or _DASH_AXIS_RULE_RE.match(head)
                or _DASH_AXIS_INCR_RE.match(_first)):
            out["add"] = False
    if "custom" in out["typed"]:
        _dash_axis_custom(out, tick)

    _mb = _DASH_MINOR_RULE_RE.match(head)
    if _mb:
        if minor:
            _d = _mb.group(1)
            out["between"] = (min(int(_d), _MAX_AXIS_TICKS) if len(_d) <= 9
                              else _MAX_AXIS_TICKS)
        else:
            out["between_ignored"] = "##" + _mb.group(1)
        head = head[_mb.end():].strip()
        if not minor and not head:
            # WP-31 D6: a lone ##N on a label or tick option draws what
            # none draws (measured: test/fixtures/axis_look_truth.json
            # dh_ylabel has no labels, ticks or grid; dh_ytick adds none).
            out["mode"] = "none"
            return out

    if re.fullmatch(r"none", head, re.I):
        out["mode"] = "none"
        return out
    if re.fullmatch(r"minmax", head, re.I):
        out["mode"] = "minmax"
        return out

    head_rest = head
    m = _DASH_AXIS_RULE_RE.match(head)
    if m:
        out["mode"] = "count"
        # Clamped, and never int() of a string too long for it (Python
        # refuses more than 4,300 digits).
        _digits = m.group(1)
        _n = int(_digits) if len(_digits) <= 9 else _MAX_AXIS_TICKS
        out["count"] = max(1, min(_n, _MAX_AXIS_TICKS))
        head_rest = m.group(2)

    # twoway keeps norescale on a list of positions (".add_ticks ...,
    # norescale") but records a lone a(b)c rule as ".range_ticks a c b"
    # without it, and draws that axis widened exactly as if norescale were
    # not given (probes b2_ylab_0_100_nr, b2_ytick_rule_nr, measured
    # 30sep2026).  Accepted in silence either way.
    if out["norescale"] and _DASH_AXIS_INCR_RE.match(
            re.sub(r"\s+", "", head_rest)):
        out["norescale"] = False
    # WP-31 D1c/D6: an a(b)c rule as typed (dash.ado keeps a lone rule
    # unexpanded), which twoway reads as a rule and a typed list not.
    if _DASH_AXIS_INCR_RE.match(re.sub(r"\s+", "", head_rest)):
        out["rule"] = True

    if not head_rest.strip():
        return out

    # Every tick is counted before any is made (_dash_expand_numlist), so
    # an increment that asks for millions costs one arithmetic check:
    # past _MAX_AXIS_TICKS in all, the axis keeps its default ticks (or,
    # after a rule, that rule's count ticks) and says so once.
    if _dash_axis_too_many(head_rest):
        warnings.warn(
            f"dash: an axis label option asks for more than "
            f"{_MAX_AXIS_TICKS:,} ticks ({_dash_display(head)}); the axis "
            f"keeps its default ticks.",
            UserWarning, stacklevel=2)
        return out

    ticks, labels = _dash_parse_axis_label_opt(head_rest, out["unsupported"])
    if ticks:
        out["ticks"] = sorted(set(ticks))
        out["labels"] = labels
        if out["mode"] != "count":
            out["mode"] = "explicit"
    return out


def _dash_apply_axis_spec(axis_obj, grid_obj, spec, values=None,
                          fmt_fallback="", grid_color=None,
                          value_labels=None, fmt_cache=None, ref_in=4.0,
                          date_kind=None, option="axis", by_graph=False,
                          colours=None, numticks=None):
    """Apply a parsed ``axis_label`` spec to one axis.

    Args:
        axis_obj:     ``fig.xaxis`` or ``fig.yaxis``.
        grid_obj:     The matching grid, for ``grid``/``nogrid``.
        spec:         The output of :func:`_dash_parse_axis_spec`.
        values:       The variable's values on this axis, for ``minmax``;
                      the graph's own rows, so a qualified graph labels the
                      extremes it draws.
        fmt_fallback: The variable's Stata display format, used when the
                      spec names no format() of its own.
        grid_color:   The scheme's ``color major_grid``, drawn by an
                      explicit ``grid`` on an axis the scheme leaves bare.
                      It was a hard-coded #e5e5e5 in both modes, so
                      ``xlabel(, grid)`` under s1color drew a grid in no
                      scheme's colour.  None keeps that literal for a
                      caller with no scheme.
        value_labels: ``{code: text}`` for this axis's variable (from
                      :func:`_dash_value_labels_for`), read only when
                      ``spec["valuelabel"]`` is set (G16, WP-28 S14):
                      every whole-number code gets its label as a tick
                      override, unless an explicit ``"text"`` names that
                      same tick, which wins.
        fmt_cache:    The document's formatter models (WP-28 S12).
        date_kind:    The axis's Stata date kind (``td``, ``tm`` ...), or
                      None for a numeric axis: a ``format()`` on a date
                      axis writes the axis's stored Stata value, as
                      twoway does (WP-30 P1.5: ``format(%9.0fc)`` on
                      sp500's ``%td`` axis writes ``14,976``).
        option:       The option's name for the note an unwritable
                      format gets (``xlabel``, ``ylabel2`` ...).
        by_graph:     True under by(), where twoway draws ``nolabels`` and
                      ``noticks`` as if absent (WP-30 P1.18a, M6).
        colours:      The scheme's colour context for ``labcolor()``
                      (``OptionTranslator.scheme_colour_context``).
        numticks:     The axis's default tick count, for an ``add`` spec
                      on an axis that carries no default ticker yet
                      (:func:`_dash_axis_add`; WP-30 P1.18b).
    """
    from bokeh.models.tickers import FixedTicker, BasicTicker  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)
    from bokeh.models.formatters import CustomJSTickFormatter

    mode = spec["mode"]
    label_json = None

    # WP-28 B2: the positions this spec asks the axis to span, read by the
    # hull after the layers (dash_axis_hull) -- an explicit list, or the
    # list after a #N rule -- unless norescale, which draws them without
    # widening the axis.  Underscore attributes: never serialised.
    if spec.get("norescale"):
        axis_obj._dash_norescale = True
    if mode in ("explicit", "count") and spec.get("ticks"):
        axis_obj._dash_hull_ticks = [float(t) for t in spec["ticks"]]

    # G16 (WP-28 S14): valuelabel's overrides, merged under an explicit
    # "text" of the same tick (measured by probe g16_vl_mixed) -- on
    # every mode that draws ticks, since Bokeh applies an override only
    # on a tick it matches and leaves every other tick to the formatter.
    overrides = {}
    if spec.get("valuelabel") and value_labels:
        for _code, _text in value_labels.items():
            try:
                _f = float(_code)
            except (TypeError, ValueError):
                continue
            if math.isfinite(_f) and _f.is_integer():
                overrides[_f] = str(_text)
    if spec.get("labels"):
        overrides.update({float(k): v for k, v in spec["labels"].items()})

    if spec.get("add") and _dash_axis_add(axis_obj, spec, numticks,
                                          overrides):
        # WP-30 P1.18b: the listed values join the default ticks.
        pass
    elif mode == "none":
        # Zero ticks BY INTENT.  Measured: Stata's xlabel(none) also
        # removes the gridlines.
        axis_obj.ticker = FixedTicker(ticks=[])
        for g in grid_obj:
            g.grid_line_color = None
    elif mode == "minmax":
        if values is not None:
            # A date in milliseconds, a missing one dropped (24sep2026).
            vals = pd.Series(_dash_float_values(values, coerce=True)).dropna()
            if len(vals):
                # WP-31 D15 (D-45c): minmax is tickset's #1 -- the
                # minimum and the maximum -- so it is counted as #1
                # (dash_count:1) and placed again after every filter move
                # over the rows kept, as twoway re-places it; tagged
                # dash_minmax.
                axis_obj.ticker = FixedTicker(
                    ticks=[float(vals.min()), float(vals.max())],
                    tags=[_DASH_COUNT_TAG + "1", _DASH_MINMAX_TAG])
            else:
                # WP-44 DG-13: an empty scale's minmax is twoway's two
                # labels, "1.e+300" at the bottom and "-1.e+300" at the
                # top (its empty scale runs from 1e300 to -1e300 in %9.0g;
                # axis_scale_truth.json dg13_s07), the bottom one alone on
                # a log axis (dg13_log_empty), at dash's empty scale's
                # ends.  Not counted: a graph empty when the page is built
                # stays empty after every move.
                from bokeh.models import LogAxis
                # axis_obj is an axis or the figure's list of them.
                try:
                    _axs = list(axis_obj)
                except TypeError:
                    _axs = [axis_obj]
                kind = ("log" if _axs and all(isinstance(a, LogAxis)
                                              for a in _axs) else "linear")
                ends = _dash_empty_minmax_ends(kind)
                axis_obj.ticker = FixedTicker(ticks=sorted(ends))
                overrides = dict(overrides or {})
                overrides.update(ends)
        if overrides:
            axis_obj.major_label_overrides = overrides
    elif mode == "count":
        # Stata's #N is a SUGGESTION -- measured, xlabel(#10) on weight
        # yields eight ticks -- and twoway places them by its own rule
        # over the axis's data.  The data are what the layers draw, so the
        # ticks are set once they are drawn (_dash_finish_count_ticks);
        # until then the axis carries Bokeh's choice of about N.
        axis_obj.ticker = _dash_count_ticker(spec["count"])
        if spec["ticks"]:
            # US-14.4 (B1): a rule may precede a labelled list -- "#5 50
            # 'fifty'" -- and both are drawn; dash_axis_join
            # unions this into the FixedTicker it writes once the layers
            # are drawn.
            axis_obj._dash_extra_ticks = list(spec["ticks"])
        if overrides:
            axis_obj.major_label_overrides = overrides
    elif mode == "explicit" and spec["ticks"]:
        axis_obj.ticker = FixedTicker(ticks=spec["ticks"])
        if overrides:
            # Raw, and carried in args -- not html.escape'd into the JS
            # `code'.  A tick label is drawn on the canvas, so escaping it
            # showed the entities (`R&amp;D'); and the label is user text,
            # which belongs in args as data the code parses, never in the
            # source.  The overrides carry the same raw text and BokehJS
            # lets them win on any tick they match.
            _labels = {str(k): str(v) for k, v in overrides.items()}
            label_json = json.dumps(_labels)
            axis_obj.major_label_overrides = overrides
    else:
        if overrides:
            axis_obj.major_label_overrides = overrides

    # WP-30 P1.5: every tick is written in the axis's display format --
    # format()'s word, else the format twoway takes from the layers
    # (fmt_fallback) -- beside any text labels, as twoway writes them.
    typed = _dash_axis_format_text(spec["format"]) if spec["format"] else ""
    fmt = typed or fmt_fallback
    if fmt:
        _fk = _dash_fmt_kind(fmt) if fmt.isascii() else None
        if _fk not in ("f", "g", "e", "t") \
                and not _dash_fmt_dump_writes(fmt):
            # Accepted by twoway (dash.ado refuses what it refuses), but
            # not a format the writer writes exactly: %9.0g, one note.
            # WP-44 AX-15: format(%21x), %16H, %8H, %16L, %8L and %#s
            # are written as twoway writes them (_dash_fmt_dump), and so
            # is a variable's or a layer's own (the AX-15 residual).
            if typed:
                shown = fmt[:80] + ("..." if len(fmt) > 80 else "")
                _dash_warn_once(
                    ("axis-format", option, fmt[:80]),
                    f"dash: {option}() format({shown}) is written in "
                    f"%9.0g on the dashboard; twoway's text can differ.")
            fmt = "%9.0g"
        kind = date_kind or ""
        if label_json is not None:
            axis_obj.formatter = _dash_fmt_label_tick_formatter(
                label_json, fmt, kind, "", fmt_cache)
        else:
            axis_obj.formatter = _dash_fmt_tick_formatter(
                fmt, kind, "", fmt_cache)
    elif label_json is not None:
        _cur = axis_obj
        if isinstance(_cur, (list, tuple)):
            _cur = _cur[0] if len(_cur) else None
        _cur = getattr(_cur, "formatter", None)
        _cargs = getattr(_cur, "args", None) or {}
        if isinstance(_cur, CustomJSTickFormatter) and "fmt" in _cargs:
            # The axis already carries a writer (a date axis's): the
            # unlabelled ticks keep it.
            axis_obj.formatter = _dash_fmt_label_tick_formatter(
                label_json, _cargs.get("fmt"), _cargs.get("kind", ""),
                _cargs.get("storage", ""), fmt_cache)
        else:
            axis_obj.formatter = CustomJSTickFormatter(
                args={"labels": label_json},
                code="const m = JSON.parse(labels); "
                     "return m[String(tick)] || String(tick);")

    if spec["labsize"]:
        # Stata's text units, per axis (WP-30 P1.12a): *# multiplies the
        # axis's current tick-label size; an unknown name draws medium with
        # the note, as twoway does.
        T = OptionTranslator
        for _ax in (axis_obj if isinstance(axis_obj, list) else [axis_obj]):
            try:
                _ax.major_label_text_font_size = T.css_pt(T.resolve_size(
                    str(spec["labsize"]), "text",
                    T.css_to_pt(_ax.major_label_text_font_size)
                    or T.size_medium_pt("text"), ref_in))
            except (ValueError, TypeError):
                _dash_style_note(
                    spec.get("typed", {}).get("labsize", "labsize")
                    .split("(", 1)[0].strip(), spec["labsize"], "size",
                    "medium")
                _ax.major_label_text_font_size = T.css_pt(
                    T.size_medium_pt("text"))
    # WP-30 P1.18a: the label and tick look, after labsize (nolabels wins).
    if spec.get("show_labels") is False and not by_graph:
        axis_obj.major_label_text_font_size = "0px"
        axis_obj.major_label_standoff = 0
    if spec.get("labcolor") is not None:
        # A bare *#/%# takes the labels' own colour (WP-30 P1.13b).
        _cur = axis_obj.major_label_text_color
        _hex, _alpha = OptionTranslator.parse_color_alpha(
            spec["labcolor"], f"{option}(labcolor)",
            base=_cur if isinstance(_cur, str) else None, **(colours or {}))
        axis_obj.major_label_text_color = _hex or (
            _cur if _alpha is not None else "#000000")
        if _alpha is not None:
            axis_obj.major_label_text_alpha = _alpha
    _dash_tick_look(axis_obj, spec, False, by_graph, option, ref_in)
    # WP-31 D6: the gap, justification and alignment; the tick lines.
    _dash_axis_label_look(axis_obj, spec, option, ref_in)
    _dash_tick_line_look(axis_obj, spec, False, option, ref_in, colours)
    if spec.get("angle_bad") is not None:
        _dash_style_note(f"{option}(angle)", spec["angle_bad"], "angle",
                         "0 degrees")
    if spec["angle"] is not None:
        axis_obj.major_label_orientation = spec["angle"]
    if spec["grid"] is not None:
        for g in grid_obj:
            if spec["grid"]:
                if g.grid_line_color is None:
                    g.grid_line_color = grid_color or "#e5e5e5"
            else:
                g.grid_line_color = None
    _dash_grid_look(axis_obj, grid_obj, spec, option, ref_in, colours)


def _dash_axis_add(axis_obj, spec, numticks=None, overrides=None):
    """Give *axis_obj* twoway's ``add``: its default ticks plus the spec's
    listed values (WP-30 P1.18b).  Returns True when it applied it.

    twoway draws ``ylabel(25, add)`` as its default ticks and 25 (10 20 30
    40 25 on auto's mpg; test/fixtures/axis_add_truth.json), where dash
    drew 25 alone.  The values ride as ``_dash_extra_ticks``, the list a
    ``#N`` rule before values already uses (E2): the finishers
    (:func:`_dash_axis_finish_run`, :func:`_dash_axis_plan` and the
    re-finish JS) union it with the ticks they place, at build and after
    every move.  The axis's default placeholder (S21's, S44's on a date
    axis) is kept; any other ticker on a continuous axis becomes a default
    placeholder of *numticks* (5 when None).  Labels given as text join
    ``major_label_overrides`` (*overrides*, else the spec's), so the
    default ticks keep their formatter.  With ``norescale`` the values
    stay out of the hull (``_dash_extra_norescale``; a07: 50 drawn, the
    axis not widened).  False, the axis untouched, when the spec has no
    ``add`` or no values, or the axis is not continuous.
    """
    from bokeh.models.tickers import ContinuousTicker, FixedTicker
    if not spec.get("add") or not spec.get("ticks"):
        return False
    members = list(axis_obj) if isinstance(axis_obj, list) else [axis_obj]
    members = [a for a in members
               if isinstance(getattr(a, "ticker", None), ContinuousTicker)]
    if not members:
        return False
    try:
        n = int(numticks) if numticks is not None else 5
    except (TypeError, ValueError, OverflowError):
        n = 5
    extra = sorted({float(t) for t in spec["ticks"]
                    if math.isfinite(float(t))})
    labels = (overrides if overrides is not None else
              {float(k): str(v) for k, v in (spec.get("labels") or {}).items()})
    for ax in members:
        t = ax.ticker
        if not (isinstance(t, FixedTicker)
                and _DASH_DEFAULT_TAG in (getattr(t, "tags", None) or ())):
            ax.ticker = _dash_default_ticker(n)
        ax._dash_extra_ticks = list(extra)
        if spec.get("norescale"):
            ax._dash_extra_norescale = True
        if labels:
            ax.major_label_overrides = {
                **dict(getattr(ax, "major_label_overrides", None) or {}),
                **labels}
    return True


def _dash_primary_axes(axes, range_attr):
    """The axes of *axes* on the figure's own range, not a second axis.

    ``fig.xaxis`` and ``fig.yaxis`` splat over EVERY axis on that side, the
    xaxis(2)/yaxis(2) axis included, so ylabel(15(5)30) set the right-hand
    axis's ticks too -- at 15 to 30 on a range of prices, where none of them
    shows -- and xtitle()'s size() and color() styled the top axis's title.
    The result is of the same list type as *axes*: Bokeh's splattable list
    sets an attribute on every member, which the appliers rely on.
    """
    return type(axes)(a for a in axes
                      if getattr(a, range_attr, "default") == "default"
                      # WP-31 D6: alternate's second label row is no axis.
                      and "dash_alt_axis" not in (getattr(a, "tags", None)
                                                  or ()))


def _dash_tick_geometry(position, length_px):
    """``(tick_in, tick_out)``, whole pixels, for a tick of *length_px* on
    *position*'s side (WP-30 P1.18a).

    Bokeh's tick lengths are Int properties, so the length is rounded and
    held to 100 px; a non-finite length is 0.  twoway draws a negative
    ``tlength()`` into the plot region whatever ``tposition()`` says
    (measured: ``tlength(-1)`` is 1 unit inside under outside and inside),
    and a crossing tick half on each side.
    """
    try:
        L = float(length_px)
    except (TypeError, ValueError, OverflowError):
        L = 0.0
    if not math.isfinite(L):
        L = 0.0
    a = min(abs(L), 100.0)
    n = int(round(a))
    if L < 0:
        return (n, 0)
    if position == "outside":
        return (0, n)
    if position == "inside":
        return (n, 0)
    h = int(round(a / 2.0))
    return (h, h)


def _dash_tick_position(raw):
    """``"outside"``, ``"inside"`` or ``"crossing"`` for a ``tposition()``
    value, or None (WP-30 P1.18a).

    twoway reads each word from its first letter to its full name, in
    lower case only (measured: ``o``, ``out``, ``i``, ``ins``, ``c``,
    ``cross`` read; ``Inside``, ``O``, ``bogus`` are noted and cross the
    axis).  At most 32 characters are read.
    """
    t = str(raw if raw is not None else "")[:33].strip()
    if not t or len(t) > 32 or t != t.lower():
        return None
    for word in ("outside", "inside", "crossing"):
        if word.startswith(t):
            return word
    return None


def _dash_tick_look(axis_obj, spec, minor=False, by_graph=False, option="",
                    ref_in=4.0, length_key="tick_length"):
    """Draw a label or tick option's ``noticks``/``ticks``, ``tlength()``
    and ``tposition()`` on the major ticks (or, with *minor*, the minor
    ticks that draw xtick()/ytick() positions), from the scheme's own tick
    geometry (WP-30 P1.18a).

    *axis_obj* is one axis or Bokeh's splattable list; each member is read
    and written by itself.  The base is the scheme's snapshot
    (``_dash_scheme_look``, :meth:`SchemeParser.apply_to_axis`), never the
    current major ticks, which a label option may already have changed: a
    tick-only position keeps the scheme's look unless its own option gives
    one (twoway: ``ylabel(, noticks) ytick(25)`` draws the 25 tick).
    Under by() twoway draws ``noticks`` as if absent (M6).  A length is
    read in Stata's size units, ``*#`` of the scheme's; an unknown length
    is medium and an unknown side crossing, each with one note.
    *length_key* names the snapshot's base length: ``"minor_length"`` for
    an xmtick()/xmlabel() axis's own minor ticks (WP-31 D1).
    """
    show = spec.get("show_ticks")
    tl = spec.get("tlength")
    tp = spec.get("tposition")
    if by_graph and show is False:
        show = None
    if not minor and show is None and tl is None and tp is None:
        return
    T = OptionTranslator
    pos_given = None
    if tp is not None:
        pos_given = _dash_tick_position(tp)
        if pos_given is None:
            _dash_style_note(f"{option}(tposition)", tp, "tick position",
                             "crossing")
            pos_given = "crossing"
    members = list(axis_obj) if isinstance(axis_obj, list) else [axis_obj]
    pre = "minor" if minor else "major"
    for ax in members:
        look = getattr(ax, "_dash_scheme_look", None)
        if isinstance(look, dict):
            base_len = float(look.get(length_key, look.get("tick_length"))
                             or 0.0)
            base_pos = look.get("tick_position") or "outside"
            base_col = look.get("tick_color")
        else:
            t_in = int(getattr(ax, "major_tick_in", 0) or 0)
            t_out = int(getattr(ax, "major_tick_out", 0) or 0)
            base_len = float(max(t_in, t_out))
            if length_key == "minor_length":
                base_len /= 2.0       # half_tiny beside tiny
            base_pos = ("outside" if t_in == 0 else
                        "inside" if t_out == 0 else "crossing")
            base_col = getattr(ax, "major_tick_line_color", None)
        L = base_len
        if tl is not None:
            try:
                L = T.resolve_size(str(tl), "gap", base_len * 0.75,
                                   ref_in) * T.PX_PER_PT
            except (ValueError, TypeError):
                _dash_style_note(f"{option}(tlength)", tl, "size", "medium")
                L = T.size_medium_pt("gap") * T.PX_PER_PT
        pos = pos_given or base_pos
        if show is False:
            t_in, t_out = 0, 0
        else:
            t_in, t_out = _dash_tick_geometry(pos, L)
        setattr(ax, pre + "_tick_in", t_in)
        setattr(ax, pre + "_tick_out", t_out)
        if show is True and getattr(ax, pre + "_tick_line_color") is None:
            setattr(ax, pre + "_tick_line_color", base_col or "#000000")


def _dash_look_pt(ax, key):
    """The unfloored scheme width *key* (``tick_pt``, ``grid_pt``,
    ``line_pt``) of axis *ax*'s scheme snapshot, or None (WP-31 E6)."""
    look = getattr(ax, "_dash_scheme_look", None)
    v = look.get(key) if isinstance(look, dict) else None
    return float(v) if isinstance(v, (int, float)) \
        and not isinstance(v, bool) and math.isfinite(float(v)) else None


#: WP-31 D6: twoway's default gap between a tick and its label, gsize
#: tickgap half_tiny (2 pt), which Bokeh's default label standoff (5 px)
#: stands for: labgap() moves the labels by its size less this.
_DASH_TICKGAP_PT = 2.0
_DASH_LABJUST = {"left": "left", "center": "center", "right": "right"}
_DASH_LABALIGN = {"top": "top", "middle": "middle", "bottom": "bottom",
                  "baseline": "alphabetic"}


def _dash_axis_label_look(axis_obj, spec, option="axis", ref_in=4.0):
    """``labgap()``, ``labjustification()`` and ``labalignment()`` of a
    label option on *axis_obj* (one axis or Bokeh's splattable list; WP-31
    D6).  labgap(): the standoff moves by the size less twoway's default
    half_tiny (measured: test/fixtures/axis_look_truth.json ``labgap_*``),
    held to -100..100 px.  The two words map to the label's text align and
    baseline (``baseline`` is ``alphabetic``); an unknown size or word is
    noted once and drawn as the default."""
    T = OptionTranslator
    members = list(axis_obj) if isinstance(axis_obj, list) else [axis_obj]
    v = spec.get("labgap")
    if v is not None:
        try:
            pt = T.resolve_size(str(v), "gap", _DASH_TICKGAP_PT, ref_in)
        except (ValueError, TypeError):
            _dash_style_note(f"{option}(labgap)", v, "size", "half_tiny")
            pt = _DASH_TICKGAP_PT
        for ax in members:
            ax.major_label_standoff = int(round(max(-100.0, min(
                100.0, 5.0 + (pt - _DASH_TICKGAP_PT) * T.PX_PER_PT))))
    for key, table, prop, what in (
            ("labjust", _DASH_LABJUST, "major_label_text_align",
             "justification"),
            ("labalign", _DASH_LABALIGN, "major_label_text_baseline",
             "alignment")):
        v = spec.get(key)
        if v is None:
            continue
        word = table.get(str(v).strip())
        if word is None:
            _dash_style_note(f"{option}({'labjustification' if key == 'labjust' else 'labalignment'})",
                             v, what, "the default")
            continue
        for ax in members:
            setattr(ax, prop, word)


def _dash_tick_line_look(axis_obj, spec, minor=False, option="axis",
                         ref_in=4.0, colours=None):
    """``tlwidth()`` and ``tlcolor()`` on the major ticks (with *minor*, the
    minor ticks that draw xtick()/ytick() positions; WP-31 D6).  The width
    is read with ``*#`` of the tick's own; ``tlpattern()`` is accepted and
    drawn solid, as twoway draws it (measured: ``tl_pattern_dash`` is the
    plain graph).  A bad value is noted once and the tick keeps its look."""
    T = OptionTranslator
    pre = "minor" if minor else "major"
    members = list(axis_obj) if isinstance(axis_obj, list) else [axis_obj]
    for ax in members:
        v = spec.get("tlwidth")
        if v is not None:
            try:
                setattr(ax, pre + "_tick_line_width", T.translate_lwidth(
                    str(v), getattr(ax, pre + "_tick_line_width"), ref_in,
                    default_pt=_dash_look_pt(ax, "tick_pt")))
            except (ValueError, TypeError):
                _dash_style_note(f"{option}(tlwidth)", v, "line width",
                                 "the scheme's width")
        v = spec.get("tlcolor")
        if v is not None:
            _cur = getattr(ax, pre + "_tick_line_color")
            _hex, _alpha = T.parse_color_alpha(
                str(v), f"{option}(tlcolor)",
                base=_cur if isinstance(_cur, str) else None,
                **(colours or {}))
            if _hex or _alpha is not None:
                setattr(ax, pre + "_tick_line_color", _hex or _cur)
            if _alpha is not None:
                setattr(ax, pre + "_tick_line_alpha", _alpha)


#: WP-31 D6: a Grid's major ticks less its end lines (nogmin/nogmax).
#: Constant text: the flags and the base ticker travel in ``args``.
_DASH_GRID_NOEND_JS = (
    "const r = base.get_ticks(cb_data.start, cb_data.end, cb_data.range, "
    "cb_data.cross_loc).major;\n"
    "if (drop_all) return [];\n"
    "if (!r.length) return r;\n"
    "const lo = Math.min(...r), hi = Math.max(...r);\n"
    "return r.filter((v) => !(drop_start && v === lo) "
    "&& !(drop_end && v === hi));")


def _dash_grid_look(axis_obj, grid_obj, spec, option="axis", ref_in=4.0,
                    colours=None):
    """``glwidth()``, ``glcolor()``, ``glpattern()`` and ``nogmin``/
    ``nogmax`` on a label option's grid (WP-31 D6), as twoway draws them
    (test/fixtures/axis_look_truth.json): glcolor() styles a grid that is
    drawn and does not turn one on (``gl_color_nogrid``); nogmin drops the
    line at the lowest major tick and nogmax the one at the highest --
    every line when the labels are a typed list, whose maximum twoway
    leaves unset (``ge_list_nogmax``).  gmin, gmax, gextend and custom are
    twoway's default look.  nogextend tags the grid (WP-44 AX-14): its
    lines end at the other axis's scale (:func:`_dash_grid_nogextend`)."""
    from bokeh.models.tickers import CustomJSTicker
    T = OptionTranslator
    axes = list(axis_obj) if isinstance(axis_obj, list) else [axis_obj]
    for g in grid_obj:
        if spec.get("gextend") is not None:
            g._dash_nogextend = spec["gextend"] is False
        v = spec.get("glwidth")
        if v is not None:
            try:
                g.grid_line_width = T.translate_lwidth(
                    str(v), g.grid_line_width, ref_in,
                    default_pt=_dash_look_pt(axes[0] if axes else None,
                                             "grid_pt"))
            except (ValueError, TypeError):
                _dash_style_note(f"{option}(glwidth)", v, "line width",
                                 "the scheme's width")
        v = spec.get("glcolor")
        if v is not None and g.grid_line_color is not None:
            _cur = g.grid_line_color
            _hex, _alpha = T.parse_color_alpha(
                str(v), f"{option}(glcolor)",
                base=_cur if isinstance(_cur, str) else None,
                **(colours or {}))
            g.grid_line_color = _hex or _cur
            if _alpha is not None:
                g.grid_line_alpha = _alpha
        v = spec.get("glpattern")
        if v is not None:
            dash = None
            if str(v) == str(v).lower():
                try:
                    dash = T.translate_lpattern(str(v))
                except ValueError:
                    dash = None
            if dash is None:
                _dash_style_note(f"{option}(glpattern)", v, "line pattern",
                                 "solid")
                dash = []
            g.grid_line_dash = dash
        drop_lo = spec.get("gmin") is False
        drop_hi = spec.get("gmax") is False
        if drop_lo or drop_hi:
            base = g.ticker
            if base is None and axes:
                base = axes[0].ticker
            if base is not None:
                g.ticker = CustomJSTicker(
                    args={"base": base, "drop_start": drop_lo,
                          "drop_end": drop_hi,
                          "drop_all": bool(drop_hi and spec.get("mode")
                                           == "explicit"
                                           and not spec.get("rule"))},
                    major_code=_DASH_GRID_NOEND_JS,
                    minor_code="return [];")


#: WP-31 D7: twoway's default outer gap of an axis, 2 pt (outergap(5),
#: 14.4 pt, moves the plot region 12.4 pt; sc_outergap_5).
_DASH_OUTERGAP_PT = 2.0


def _dash_apply_scale_look(fig, axis_obj, look, option, number=1,
                           by_graph=False, ref_in=4.0, colours=None):
    """Draw an xscale()/yscale() (or second-axis) look on one axis (WP-30
    P1.18a), as twoway draws it: ``off`` hides the axis (its grid stays);
    the line's ``lcolor()``, ``lwidth()`` and ``lpattern()``; ``noline``
    unless an ``lcolor()`` is given, and ``line`` on an axis the scheme
    draws bare; ``titlegap()`` in Stata's size units; ``alt`` to the other
    side.  Under by() twoway draws ``off`` and ``titlegap()`` as if absent
    (M6); a bad value is still noted.  *look* is :func:`_dash_scale_look`'s.
    """
    T = OptionTranslator
    if not look:
        return
    if look.get("off") and not by_graph:
        if look.get("fill"):
            # WP-44 AX-7: off fill keeps the axis's space (twoway's plot
            # region keeps the plain graph's edge, axis_scale_truth
            # ax7_off_fill); nothing of it paints (_dash_clear_off_fill).
            axis_obj._dash_off_fill = True
        else:
            axis_obj.visible = False
    v = look.get("lstyle")
    if v is not None:
        # WP-31 D7: a line style's colour, width and pattern (measured:
        # yscale(lstyle(grid)) is the grid's line, sc_lstyle_grid); the
        # lcolor(), lwidth() and lpattern() below win.
        sch = getattr(fig, "_dash_scheme", None) or SchemeParser.fallback()
        b = sch.style_bundle("line", str(v)) or {}
        if b.get("line") is not None:
            axis_obj.axis_line_color = b["line"]
        if b.get("line_width") is not None:
            axis_obj.axis_line_width = b["line_width"]
        if b.get("line_dash") is not None:
            axis_obj.axis_line_dash = list(b["line_dash"])
        if str(v).strip() == "none":
            # The style none is no line (measured 12dec2026: cluster
            # dendrogram's xscale(lstyle(none))).
            axis_obj.axis_line_color = None
    if look.get("noextend") is not None:
        # WP-31 D7: the line from the first tick to the last, set by the
        # finish (_dash_axis_bounds) once the ticks are final.
        axis_obj._dash_noextend = bool(look["noextend"])
    v = look.get("lcolor")
    if v is not None:
        # A bare *#/%# takes the line's own colour (WP-30 P1.13b).
        _cur = axis_obj.axis_line_color or (
            getattr(axis_obj, "_dash_scheme_look", {}) or {}).get(
                "line_color")
        _hex, _alpha = T.parse_color_alpha(
            v, f"{option}(lcolor)",
            base=_cur if isinstance(_cur, str) else None, **(colours or {}))
        axis_obj.axis_line_color = _hex or (
            _cur if _alpha is not None else "#000000")
        if _alpha is not None:
            axis_obj.axis_line_alpha = _alpha
    v = look.get("lwidth")
    if v is not None:
        try:
            axis_obj.axis_line_width = T.translate_lwidth(
                v, axis_obj.axis_line_width, ref_in,
                default_pt=(None if look.get("lstyle") is not None
                            else _dash_look_pt(axis_obj, "line_pt")))
        except (ValueError, TypeError):
            _dash_style_note(f"{option}(lwidth)", v, "line width",
                             "the scheme's width")
    v = look.get("lpattern")
    if v is not None:
        dash = None
        if v == v.lower():
            try:
                dash = T.translate_lpattern(v)
            except ValueError:
                dash = None
        if dash is None:
            _dash_style_note(f"{option}(lpattern)", v, "line pattern",
                             "solid")
            dash = []
        axis_obj.axis_line_dash = dash
    if look.get("line_off"):
        axis_obj.axis_line_color = None
    elif look.get("line_on") and axis_obj.axis_line_color is None:
        base = getattr(axis_obj, "_dash_scheme_look", None) or {}
        axis_obj.axis_line_color = base.get("line_color") or "#000000"
    v = look.get("titlegap")
    if v is not None:
        try:
            # WP-31 D7: *# multiplies the scheme's axis_title_gap.
            _g = getattr(getattr(fig, "_dash_scheme", None) or
                         SchemeParser.fallback(), "axis_title_gap_px", None)
            _base = (float(_g) if isinstance(_g, (int, float))
                     else float(axis_obj.axis_label_standoff))
            px = T.resolve_size(str(v), "gap", _base * 0.75,
                                ref_in) * T.PX_PER_PT
        except (ValueError, TypeError):
            _dash_style_note(f"{option}(titlegap)", v, "size", "medium")
            px = T.size_medium_pt("gap") * T.PX_PER_PT
        if not by_graph:
            axis_obj.axis_label_standoff = int(round(
                max(-100.0, min(100.0, px))))
    if look.get("alternate"):
        _dash_axis_alternate(fig, axis_obj, number)
    v = look.get("outergap")
    if v is not None and not by_graph:
        # WP-31 D7: the border on the axis's side grows by the size less
        # twoway's default gap (2 pt; measured: outergap(5) moves the plot
        # region 124 units, sc_outergap_5).  Added to, never assigned, so
        # a border set elsewhere survives.  Under by() twoway draws it as
        # if absent, as titlegap().
        try:
            pt = T.resolve_size(str(v), "gap", _DASH_OUTERGAP_PT, ref_in)
        except (ValueError, TypeError):
            _dash_style_note(f"{option}(outergap)", v, "size", "the default")
            pt = _DASH_OUTERGAP_PT
        side = next((sd for sd in ("left", "right", "below", "above")
                     if any(a is axis_obj for a in getattr(fig, sd))), None)
        prop = {"left": "min_border_left", "right": "min_border_right",
                "below": "min_border_bottom",
                "above": "min_border_top"}.get(side)
        if prop is not None:
            cur = getattr(fig, prop)
            cur = (fig.min_border or 0) if cur is None else cur
            setattr(fig, prop, max(0, int(round(
                cur + (pt - _DASH_OUTERGAP_PT) * T.PX_PER_PT))))


def _dash_axis_alternate(fig, axis_obj, number=1):
    """Move *axis_obj* to the other side of *fig* (``alt``; WP-30 P1.18a).

    Axis 1 goes innermost on the other side, inside a second axis there;
    axis 2 goes outermost, outside the first (measured in twoway:
    ``yscale(alt)`` with a yaxis(2) layer puts y1 right, inside y2;
    ``yscale(alt axis(2))`` puts y2 left, outside y1).  An axis on neither
    side is left alone.  Each side list is reassigned whole.
    """
    for a, b in (("left", "right"), ("below", "above")):
        for here, there in ((a, b), (b, a)):
            cur = list(getattr(fig, here))
            if not any(x is axis_obj for x in cur):
                continue
            setattr(fig, here, [x for x in cur if x is not axis_obj])
            other = list(getattr(fig, there))
            if number == 2:
                other.append(axis_obj)
            else:
                other.insert(0, axis_obj)
            setattr(fig, there, other)
            return


#: The CustomJSTicker code xtick()/ytick() install.  Constant text: the
#: positions travel in ``args`` as numbers, never in the code.
_DASH_TICK_MAJOR_JS = ("return base.get_ticks(cb_data.start, cb_data.end, "
                       "cb_data.range, cb_data.cross_loc).major;")
_DASH_TICK_EXTRA_JS = ("const lo = Math.min(cb_data.start, cb_data.end); "
                       "const hi = Math.max(cb_data.start, cb_data.end); "
                       "return extra.filter((v) => v >= lo && v <= hi);")
_DASH_TICK_EVERY_JS = ("return every.get_ticks(cb_data.start, cb_data.end, "
                       "cb_data.range, cb_data.cross_loc).major;")
#: WP-31 D15 (D-45c): a placed xtick(#N)'s marks, read from the FixedTicker
#: ``efix`` the finishers write after every move (its tag below).
_DASH_TICK_EFIX_JS = ("const lo = Math.min(cb_data.start, cb_data.end); "
                      "const hi = Math.max(cb_data.start, cb_data.end); "
                      "return Array.from(efix.ticks)"
                      ".filter((v) => v >= lo && v <= hi);")
_DASH_COUNT_TICK_TAG = "dash_count_tick:"
_DASH_MINMAX_TAG = "dash_minmax"
#: WP-31 D1: the minor code of an axis with minor ticks -- the explicit
#: xmtick()/xmlabel() positions (``mextra``), the ``##N`` positions the
#: finishers place in the FixedTicker ``mfixed`` (_dash_finish_minor_ticks,
#: dash_minor_place), and an xtick()'s own ``extra`` or ``every`` when the
#: axis has one (one minor slot, shared; D-24.a).  Constant text: the
#: positions are numbers in ``args``.
_DASH_MTICK_JS = (
    "const lo = Math.min(cb_data.start, cb_data.end); "
    "const hi = Math.max(cb_data.start, cb_data.end); "
    "let v = Array.from(mextra || [])"
    ".concat(Array.from((mfixed && mfixed.ticks) || [])); "
    "if (typeof efix !== 'undefined') v = v.concat(Array.from(efix.ticks)); "
    "else if (typeof extra !== 'undefined') v = v.concat(Array.from(extra)); "
    "if (typeof every !== 'undefined') v = v.concat(every.get_ticks("
    "cb_data.start, cb_data.end, cb_data.range, cb_data.cross_loc).major); "
    "return v.filter((x) => x >= lo && x <= hi);")
#: WP-44 AX-15: xtick() beside xmtick() or xmlabel() draws its positions
#: as MAJOR ticks, at the major length, and the minor ones at the minor
#: length, as twoway draws them (measured: test/fixtures/
#: tick_style_truth.json ``ax15_ticklens_x``: 44.9 against 22.4 units).
#: The axis's ticker: majors are its base's and the xtick() positions
#: (``efix`` placed, else ``extra``, and ``every``'s), within 1e-9 of the
#: span; minors the xmtick()/xmlabel() positions alone.  Constant text.
_DASH_TICK_UNION_JS = (
    "const lo = Math.min(cb_data.start, cb_data.end); "
    "const hi = Math.max(cb_data.start, cb_data.end); "
    "const m = Array.from(base.get_ticks(cb_data.start, cb_data.end, "
    "cb_data.range, cb_data.cross_loc).major); "
    "let x = []; "
    "if (typeof efix !== 'undefined') x = Array.from(efix.ticks); "
    "else if (typeof extra !== 'undefined') x = Array.from(extra); "
    "if (typeof every !== 'undefined') x = x.concat(every.get_ticks("
    "cb_data.start, cb_data.end, cb_data.range, cb_data.cross_loc).major); "
    "const tol = (hi - lo) * 1e-9; "
    "for (const v of x) if (v >= lo && v <= hi "
    "&& !m.some((u) => Math.abs(u - v) <= tol)) m.push(v); "
    "return m.sort((p, q) => p - q);")
_DASH_MTICK_OWN_JS = (
    "const lo = Math.min(cb_data.start, cb_data.end); "
    "const hi = Math.max(cb_data.start, cb_data.end); "
    "const v = Array.from(mextra || [])"
    ".concat(Array.from((mfixed && mfixed.ticks) || [])); "
    "return v.filter((x) => x >= lo && x <= hi);")
#: The union axis's label writer: a position that is not one of the base
#: ticker's majors (a FixedTicker's ``ticks``; else the xtick() positions)
#: is written "", the others by the axis's own formatter *base* over the
#: labelled ones.  *ticker* is the axis's CustomJSTicker, read when drawn,
#: so a refit's new base is the one read.  Constant text.
_DASH_TICK_BLANK_JS = (
    "if (!this.m) { "
    "const a = ticker.args; "
    "const g = (k) => (a instanceof Map ? a.get(k) : a[k]); "
    "const own = g('base'), ef = g('efix'), ex = g('extra'); "
    "let lo = Infinity, hi = -Infinity; "
    "for (const t of ticks) { if (t < lo) lo = t; if (t > hi) hi = t; } "
    "const near = (vs, t) => Array.from(vs || []).some((u) => "
    "Math.abs(u - t) <= Math.max(hi - lo, Math.abs(t)) * 1e-9); "
    "const only = (t) => (own && own.ticks) ? !near(own.ticks, t) "
    ": near(ef ? ef.ticks : ex, t); "
    "const keep = ticks.filter((t) => !only(t)); "
    "const out = base.doFormat(keep, {loc: 0}); "
    "this.m = new Map(keep.map((t, i) => [t, String(out[i])])); } "
    "return this.m.has(tick) ? this.m.get(tick) : '';")
#: The gridlines of a union axis: majors at the base's majors, minors at
#: every other position the axis draws, as before the union.
_DASH_TICK_GRID_MAJOR_JS = (
    "const a = t.args; "
    "const own = a instanceof Map ? a.get('base') : a.base; "
    "return own.get_ticks(cb_data.start, cb_data.end, cb_data.range, "
    "cb_data.cross_loc).major;")
_DASH_TICK_GRID_MINOR_JS = (
    "const r = t.get_ticks(cb_data.start, cb_data.end, cb_data.range, "
    "cb_data.cross_loc); "
    "const m = cb_data.major_ticks; "
    "return Array.from(r.minor).concat(Array.from(r.major)"
    ".filter((v) => !m.includes(v)));")


#: WP-30 P1.3a (TR-21.11): the saved page's twin of the finisher chain --
#: _dash_natscale_ticks (dash_natscale, line for line: the same candidate
#: order, the same 1e-12 tie rule, %.15g as toPrecision(15)),
#: _dash_axis_count_ticks (dash_axis_ticks: the log and %tc rules; a
#: %td-%ty or "su:" axis through _DASH_TSNATSCALE_JS, WP-30 P1.3b), the reader (dash_axis_extent), the hull
#: (dash_axis_hull), _dash_padded_range (dash_axis_pad), and the per-figure
#: and by() steps (dash_axis_compute).  dash_axis_finish(plan, models)
#: writes the ticks, then each range with ONE setv under a
#: ``_dash_finishing`` guard the zoom code honours.  Pure arithmetic over
#: the plan (_dash_axis_plan) and the models it names: no DOM, no eval, no
#: BokehJS view internals, no user text.  The __DASH_*__ tokens are the
#: Python constants, written in at import.
_DASH_AXIS_FINISH_JS = (_DASH_DATE_UNITS_JS + _DASH_TSNATSCALE_JS
                        + _DASH_LEAP_SECONDS_JS) + r"""
// The date kind a plan layer draws field *f* in (its [field, kind] pairs;
// WP-30 P1.23a), or null: a field not listed is read as stored.
function dash_axis_unit_of(units, f) {
    if (!units) return null;
    for (let i = 0; i < units.length; i++) if (units[i][0] === f) return units[i][1];
    return null;
}
// The least and greatest of *vs* without spreading them into arguments,
// which throws a RangeError on a long array (as Math.min() of none: +/-Infinity).
function dash_axis_min(vs) { let m = Infinity; for (const v of vs) if (v < m) m = v; return m; }
function dash_axis_max(vs) { let m = -Infinity; for (const v of vs) if (v > m) m = v; return m; }
function dash_natscale(lo, hi, n) {
    // ARCH-4 option B: while the build draws (never in a page), Stata's
    // own answer for this range where the build holds one.
    if (typeof dashjs_stata === "function") {
        const s = dashjs_stata(lo, hi, n, "");
        if (s) return s;
    }
    lo = Number(lo); hi = Number(hi); n = Math.trunc(Number(n));
    if (!isFinite(lo) || !isFinite(hi) || !isFinite(n)) return null;
    n = Math.max(1, Math.min(n, @@DASH_MAX_TICKS@@));
    if (hi < lo) { const t = lo; lo = hi; hi = t; }
    if (hi === lo) return [lo - 1.0, lo + 1.0];
    if (n === 1) return [lo, hi];
    const rng = hi - lo;
    if (!isFinite(rng) || rng <= 0) return [lo, hi];
    const tol = 1e-9;
    let best = null;
    const z_lo = Math.floor(Math.log10(rng / (n + 2))) - 1;
    const z_hi = Math.ceil(Math.log10(rng)) + 1;
    for (let z = z_lo; z <= z_hi; z++) {
        for (const m of [1, 2, 5]) {
            const d = m * Math.pow(10.0, z);
            if (!isFinite(d) || d <= 0) continue;
            const fl = lo / d, fh = hi / d;
            if (!isFinite(fl) || !isFinite(fh)) continue;
            const a0 = Math.floor(fl + tol), a1 = Math.ceil(fl - tol);
            const b0 = Math.floor(fh + tol), b1 = Math.ceil(fh - tol);
            const j0s = a0 === a1 ? [a0] : [Math.min(a0, a1), Math.max(a0, a1)];
            const j1s = b0 === b1 ? [b0] : [Math.min(b0, b1), Math.max(b0, b1)];
            for (const j0 of j0s) {
                for (const j1 of j1s) {
                    const k = j1 - j0 + 1;
                    if (k < 2 || k > n + 1) continue;
                    const t0 = j0 * d, t1 = j1 * d;
                    const ulo = Math.max(0.0, t0 - lo), uhi = Math.max(0.0, hi - t1);
                    if (Math.max(ulo, uhi) >= @@DASH_SIDE@@ * d) continue;
                    if (k === 2 && ulo + uhi > tol * rng) continue;
                    const wide = Math.max(0.0, lo - t0) + Math.max(0.0, t1 - hi);
                    const cost = ((@@DASH_UNCOVERED@@ * (ulo + uhi) + wide) / rng
                                  + @@DASH_DENSITY@@ * Math.abs(k - n) / n);
                    if (best === null || cost < best[0] - 1e-12) {
                        best = [cost, j0, j1, m, z];
                    }
                }
            }
        }
    }
    if (best === null) return [lo, hi];
    const j0 = best[1], j1 = best[2], m = best[3], z = best[4];
    const p = Math.pow(10.0, z);
    if (p > 0 && Math.max(Math.abs(lo), Math.abs(hi)) >= @@DASH_INT_LIMIT@@ * p) {
        return [lo - 1.0, hi + 1.0];
    }
    const out = [];
    for (let j = j0; j <= j1; j++) {
        const v = z >= 0 ? j * m * p : j * m / Math.pow(10.0, -z);
        out.push(Number(v.toPrecision(15)));
    }
    return out;
}
// _dash_count_ticks on the page: the natscale model alone (Python also asks
// Stata for its own answer while it builds the page; the page cannot).
function dash_count_ticks(lo, hi, n, table) { return dash_natscale(lo, hi, n); }
function dash_axis_ticks(lo, hi, n, kind, tab) {
    // WP-31 D15: Stata's own answer for a range the plan holds (tab).
    const nat = (a, b) => dash_stata_pick(tab, a, b, "") || dash_natscale(a, b, n);
    if (kind === "log") {
        const t = (nat(lo, hi) || []).filter((v) => v > 0);
        return t.length ? t : null;
    }
    if (kind === "tC") {
        // WP-44 DG-6: ticked over the raw %tC values, placed at their instants.
        const t = nat(dash_tC_from_tc(Number(lo) - (@@DASH_EPOCH@@)), dash_tC_from_tc(Number(hi) - (@@DASH_EPOCH@@)));
        return t ? t.map((v) => dash_tc_from_tC(v) + (@@DASH_EPOCH@@)) : null;
    }
    if (kind === "tc") {
        const t = nat(Number(lo) - (@@DASH_EPOCH@@), Number(hi) - (@@DASH_EPOCH@@));
        return t ? t.map((v) => v + (@@DASH_EPOCH@@)) : null;
    }
    const ts = dash_ts_axis_ticks(lo, hi, n, kind, tab);
    // ARCH-4 option B: while the build draws (never in a page), the ticks
    // it gives an axis past Stata's dates (_dash_off_date_ticks; a page
    // holds them).
    if (ts === null && typeof dashjs_off_date === "function") return dashjs_off_date(lo, hi, n, kind);
    if (ts !== undefined) return ts;
    if (kind) return null;
    return nat(lo, hi);
}
// WP-44 AX-18: an axis's ticks by its kind, or a log axis of dates' on
// their calendar in Stata units (tkind), less those a log axis cannot draw.
function dash_axis_ticks_of(a, lo, hi, n, tab) {
    if (!a.tkind) return dash_axis_ticks(lo, hi, n, a.kind, tab);
    const t = (dash_axis_ticks(lo, hi, n, a.tkind, tab) || []).filter((v) => v > 0);
    return t.length ? t : null;
}
function dash_axis_rows(layer, models, n) {
    if (layer.filt < 0 || !layer.fk) return null;
    const f = models[layer.filt];
    if (!f) return null;
    const rows = [];
    if (layer.fk === "idx") {
        const idx = f.indices;
        if (idx === null || idx === undefined) return null;
        for (let i = 0; i < idx.length; i++) {
            const r = Number(idx[i]);
            if (r >= 0 && r < n) rows.push(r);
        }
        return rows;
    }
    const b = f.booleans;
    if (b === null || b === undefined) return null;
    const m = Math.min(n, b.length);
    for (let i = 0; i < m; i++) if (b[i]) rows.push(i);
    return rows;
}
function dash_axis_col(data, field) {
    return Object.prototype.hasOwnProperty.call(data, field) ? data[field] : null;
}
function dash_axis_num(v) {
    return (typeof v === "number" && isFinite(v)) ? v : null;
}
function dash_axis_extent(a, models, base, every) {
    // every (WP-44 AX-11): every finite value, a log axis's tick input.
    let lo = null, hi = null;
    const log = a.kind === "log" && !every;
    const take = (v) => {
        if (v === null || (log && !(v > 0))) return;
        if (lo === null || v < lo) lo = v;
        if (hi === null || v > hi) hi = v;
    };
    for (const L of a.layers) {
        const src = models[L.src];
        if (!src) continue;
        const data = src.data;
        const keys = Object.keys(data);
        const n = keys.length ? data[keys[0]].length : 0;
        const rows = dash_axis_rows(L, models, n);
        for (const fld of (base ? L.bfields : L.fields)) {
            const col = dash_axis_col(data, fld);
            if (col === null) continue;
            const u = dash_axis_unit_of(L.units, fld);
            const at = (i) => dash_axis_num(u ? dash_date_units(col[i], u) : col[i]);
            if (rows === null) {
                for (let i = 0; i < col.length; i++) take(at(i));
            } else {
                for (const i of rows) if (i < col.length) take(at(i));
            }
        }
        if (n) for (const c of (base ? L.bconsts : L.consts)) take(dash_axis_num(c));
    }
    return lo === null ? null : [lo, hi];
}
// D80 batch 2: period p of a period kind (%tw-%ty) as epoch ms, its start
// (_dash_units_to_axis's twin); NaN for any other kind, and past the
// 8.64e15 ms a JavaScript Date holds (years -271821 to 275760).
function dash_axis_period_start(p, kind) {
    const ms = dash_period_start_days(p, kind) * 86400000;
    return Math.abs(ms) <= 8640000000000000 ? ms : NaN;
}
// _dash_literal_to_ms, one value: a literal coordinate's (scatteri, pci,
// pcarrowi, text, base(), an off-date tick) Stata value of a date kind
// as epoch ms, for every year a browser can draw (WP-30 P1.23a, A77):
// %td days times 86,400,000 and %tc/%tC milliseconds after 01jan1960, a
// period kind at its period's start (dash_period_start_days), a fraction
// linearly toward the next one's; outside Stata's dates too, as twoway
// draws scatteri 1300 99999999.  NaN for an unknown kind, or a position
// that is not finite or past 8.64e15 ms.  The page never moves a
// literal: the build alone calls it.
function dash_literal_to_ms(v, kind) {
    const E = -315619200000;
    let out;
    if (kind === "td") out = v * 86400000 + E;
    else if (kind === "tc" || kind === "tC") out = v + E;
    else if (kind === "tw" || kind === "tm" || kind === "tq" || kind === "th"
             || kind === "ty") {
        const f = Math.floor(v);
        const a = dash_period_start_days(f, kind) * 86400000;
        const b = dash_period_start_days(f + 1, kind) * 86400000;
        out = (v === f) ? a : a + (v - f) * (b - a);
    } else return NaN;
    return (isFinite(out) && Math.abs(out) <= 8640000000000000) ? out : NaN;
}
// A bar on a period axis drawn at epoch ms c: its period's ends d periods
// each side, a fraction placed linearly within its period, as
// _dash_bar_half_ends places them.
function dash_axis_period_ends(c, kind, d) {
    const u = dash_date_units(c, kind);
    if (!isFinite(u)) return [];
    const at = (v) => {
        const f = Math.floor(v), a = dash_axis_period_start(f, kind);
        return v === f ? a : a + (v - f) * (dash_axis_period_start(f + 1, kind) - a);
    };
    return [at(u - d), at(u + d)];
}
function dash_axis_hull(a, ticks, lo, hi, models, bases) {
    const log = a.kind === "log";
    const ok = (v) => typeof v === "number" && isFinite(v) && (!log || v > 0);
    const vals = [];
    for (const v of a.explicit) if (ok(v)) vals.push(v);
    for (const v of [lo, hi]) if (v !== null && ok(v)) vals.push(v);
    for (const v of (bases || [])) if (ok(v)) vals.push(v);
    // add's norescale: the placed ticks without the added values (P1.18b).
    const placed = (a.xnr && ticks && ticks.dash_base) ? ticks.dash_base : ticks;
    if (a.mode === "count") for (const v of placed) if (ok(v)) vals.push(v);
    for (const v of a.held) if (ok(v)) vals.push(v);
    // WP-34 AX-4: a histogram's span columns join the hull only.
    for (const L of a.layers) {
        if (!L.hfields || !L.hfields.length) continue;
        const src = models[L.src];
        if (!src) continue;
        const data = src.data;
        const keys = Object.keys(data);
        const n = keys.length ? data[keys[0]].length : 0;
        const rows = dash_axis_rows(L, models, n);
        for (const fld of L.hfields) {
            const col = dash_axis_col(data, fld);
            if (col === null) continue;
            const u = dash_axis_unit_of(L.units, fld);
            const at = (i) => dash_axis_num(u ? dash_date_units(col[i], u) : col[i]);
            const put = (v) => { if (v !== null && ok(v)) vals.push(v); };
            if (rows === null) {
                for (let i = 0; i < col.length; i++) put(at(i));
            } else {
                for (const i of rows) if (i < col.length) put(at(i));
            }
        }
    }
    for (const B of a.bars) {
        const src = models[B.src];
        if (!src) continue;
        const data = src.data;
        const keys = Object.keys(data);
        const n = keys.length ? data[keys[0]].length : 0;
        let rows = dash_axis_rows(B, models, n);
        if (rows === null) { rows = []; for (let i = 0; i < n; i++) rows.push(i); }
        const cc = B.cf !== undefined ? dash_axis_col(data, B.cf) : null;
        const wc = B.wf !== undefined ? dash_axis_col(data, B.wf) : null;
        if ((B.cf !== undefined && cc === null) || (B.wf !== undefined && wc === null)) continue;
        let blo = null, bhi = null;
        for (const i of rows) {
            const c = cc !== null ? (i < cc.length ? dash_axis_num(B.cunits ? dash_date_units(cc[i], B.cunits) : cc[i]) : null) : B.cv;
            const w = wc !== null ? (i < wc.length ? dash_axis_num(wc[i]) : null) : B.wv;
            if (c === null || w === null || c === undefined || w === undefined) continue;
            for (const v of (B.pk ? dash_axis_period_ends(c, B.pk, B.pd) : [c - w / 2.0, c + w / 2.0])) {
                if (!ok(v)) continue;
                if (blo === null || v < blo) blo = v;
                if (bhi === null || v > bhi) bhi = v;
            }
        }
        if (blo !== null) { vals.push(blo); vals.push(bhi); }
    }
    if (!vals.length) return null;
    return [dash_axis_min(vals), dash_axis_max(vals)];
}
function dash_axis_shift(ms, months, days) {
    const d = new Date(ms);
    if (days) return [ms - days * 86400000.0, ms + days * 86400000.0];
    const out = [];
    for (const sgn of [-1, 1]) {
        const y = d.getUTCFullYear(), mo = d.getUTCMonth() + sgn * months;
        const ty = y + Math.floor(mo / 12), tm = ((mo % 12) + 12) % 12;
        const last = new Date(Date.UTC(ty, tm + 1, 0)).getUTCDate();
        const t = Date.UTC(ty, tm, Math.min(d.getUTCDate(), last),
                           d.getUTCHours(), d.getUTCMinutes(),
                           d.getUTCSeconds(), d.getUTCMilliseconds());
        out.push(t);
    }
    return out;
}
function dash_axis_margin_pair(margin) {
    // WP-30 P1.20b (D-47a, D-47b): [start, end] frame fractions; a number
    // is both sides; each side in [-0.45, 0.45], the two summing to <= 0.9.
    if (margin === null || margin === undefined) return null;
    let a, b;
    if (Array.isArray(margin)) {
        if (margin.length < 2) return null;
        a = Number(margin[0]); b = Number(margin[1]);
    } else {
        a = Number(margin); b = a;
    }
    if (!isFinite(a) || !isFinite(b)) return null;
    a = Math.max(-0.49, Math.min(0.49, a));
    b = Math.max(-0.49, Math.min(0.49, b));
    if (a + b > 0.98) { const t = a + b; a = a * 0.98 / t; b = b * 0.98 / t; }
    return [a, b];
}
function dash_axis_pad(lo, hi, kind, reverse, margin) {
    lo = Number(lo); hi = Number(hi);
    if (lo > hi) { const t = lo; lo = hi; hi = t; }
    const f = dash_axis_margin_pair(margin);
    let fs = 0.05, fe = 0.05;
    if (f !== null) {
        const whole = 1.0 - f[0] - f[1];
        fs = f[0] / whole; fe = f[1] / whole;
    }
    const plo = reverse ? fe : fs, phi = reverse ? fs : fe;
    let s, e;
    if (kind === "log") {
        let a = Math.log10(lo), b = Math.log10(hi);
        if (a === b) { a -= 1.0; b += 1.0; }
        s = Math.pow(10, a - plo * (b - a)); e = Math.pow(10, b + phi * (b - a));
    } else {
        if (lo === hi) {
            const step = {tw: [0, 7], tm: [1, 0], tq: [3, 0], th: [6, 0], ty: [12, 0]}[kind];
            let w = null;
            if (step) w = dash_axis_shift(lo, step[0], step[1]);
            if (w === null || !isFinite(w[0]) || !isFinite(w[1])) {
                const one = (kind && String(kind).indexOf("su:") !== 0) ? 86400000.0 : 1.0;
                w = [lo - one, hi + one];
            }
            lo = w[0]; hi = w[1];
        }
        s = lo - plo * (hi - lo); e = hi + phi * (hi - lo);
    }
    return reverse ? [e, s] : [s, e];
}
function dash_fill_auto_bases(a, models, lo, hi) {
    // WP-30 P1.17b: each default base column the plan names (built in
    // Python from the renderers' dash_base: tags) takes 0 clamped into
    // the axis's finished, unpadded scale.  No tag is parsed here.
    if (typeof lo !== "number" || typeof hi !== "number" || !isFinite(lo)
            || !isFinite(hi) || lo > hi || !Array.isArray(a.autobase)) return;
    for (const b of a.autobase) {
        if (!b || !Number.isInteger(b.src) || typeof b.field !== "string"
                || !Number.isFinite(b.zero)) continue;
        const src = models[b.src];
        if (!src || !src.data
                || !Object.prototype.hasOwnProperty.call(src.data, b.field)) continue;
        const col = src.data[b.field];
        const n = col ? col.length : 0;
        const v = Math.min(Math.max(b.zero, lo), hi);
        let same = true;
        for (let i = 0; i < n; i++) if (col[i] !== v) { same = false; break; }
        if (same) continue;
        const nd = Object.assign({}, src.data);
        nd[b.field] = new Array(n).fill(v);
        src.data = nd;
        if (src.change) src.change.emit();
    }
}
// WP-31 B5c: the twin of GlyphMapper._dot_positions -- where twoway dot
// draws its dots along a row over the scale [lo, hi]: from the base (0
// when the scale holds it, else the end nearer 0) to each end (lo and hi;
// the value under dotextend(no)), stepping as Stata's forvalues steps;
// a run of more than 10,000 steps is not drawn; over max dots in all,
// ndots is lowered until they fit.  Returns [positions, the value each
// belongs to, the ndots used].
function dash_dot_positions(lo, hi, vals, extend, ndots, max) {
    if (![lo, hi, ndots].every(Number.isFinite)) return [[], [], ndots];
    if (lo > hi) { const t = lo; lo = hi; hi = t; }
    const ends = [], erow = [];
    for (let i = 0; i < vals.length; i++) {
        const v = vals[i];
        if (extend) {
            // WP-47 PIC-10: a row for every observation, its value or not.
            ends.push(lo, hi);
            erow.push(i, i);
        } else { ends.push(v); erow.push(i); }
    }
    const base = (lo <= 0 && 0 <= hi) ? 0 : (hi < 0 ? hi : lo);
    const build = (nd) => {
        if (nd === 1) return null;
        const delta = (hi - lo) / (nd - 1);
        if (!Number.isFinite(delta) || delta === 0) return null;
        const ok = ends.map((e) => Number.isFinite(e) && !(Math.abs(e - base) / delta > 10000));
        const counts = new Array(ends.length).fill(0);
        let up = [], down = [];
        if (delta > 0) {
            for (const sign of [1, -1]) {
                let far = null;
                for (let i = 0; i < ends.length; i++) {
                    if (!ok[i] || ((ends[i] >= base) !== (sign === 1))) continue;
                    far = (far === null) ? ends[i] : (sign === 1 ? Math.max(far, ends[i]) : Math.min(far, ends[i]));
                }
                if (far === null) continue;
                const seq = [];
                let x = base;
                if (sign === 1) { while (x <= far) { seq.push(x); x += delta; } }
                else { while (x >= far) { seq.push(x); x -= delta; } }
                if (sign === 1) up = seq; else down = seq;
                for (let i = 0; i < ends.length; i++) {
                    if (!ok[i] || ((ends[i] >= base) !== (sign === 1))) continue;
                    // the dots of seq up to ends[i]: seq is monotonic, so a
                    // binary search finds the walk's count
                    let lo = 0, hi = seq.length;
                    while (lo < hi) {
                        const m = (lo + hi) >> 1;
                        if (sign === 1 ? seq[m] <= ends[i] : seq[m] >= ends[i]) lo = m + 1;
                        else hi = m;
                    }
                    counts[i] = lo;
                }
            }
        } else {
            up = [base];
            for (let i = 0; i < ends.length; i++) if (ok[i] && ends[i] === base) counts[i] = 1;
        }
        return [counts, up, down];
    };
    let nd = ndots;
    let got = build(nd);
    if (got === null) return [[], [], ndots];
    const sum = (c) => c.reduce((s, v) => s + v, 0);
    let total = sum(got[0]);
    if (Number.isFinite(max) && total > max && nd > 2) {
        let nd2 = Math.max(2, Math.floor((nd - 1) * max / total));
        while (true) {
            got = build(nd2);
            if (got === null || sum(got[0]) <= max || nd2 <= 2) break;
            nd2 = Math.max(2, Math.floor(nd2 * 0.9));
        }
        if (got === null) return [[], [], ndots];
        nd = nd2;
    }
    const pos = [], rows = [];
    for (let i = 0; i < ends.length; i++) {
        const seq = (ends[i] >= base) ? got[1] : got[2];
        for (let k = 0; k < got[0][i]; k++) { pos.push(seq[k]); rows.push(erow[i]); }
    }
    return [pos, rows, nd];
}
// WP-31 B5c: each dot layer the plan names (dash_dots_plan in Python) is
// refilled from its marker's kept rows over the axis's finished, unpadded
// scale, as GlyphMapper._dot_fill refills it in the served app.
function dash_fill_dots(a, models, lo, hi) {
    if (!Array.isArray(a.dots) || typeof lo !== "number" || typeof hi !== "number"
            || !isFinite(lo) || !isFinite(hi)) return;
    for (const d of a.dots) {
        const ds = models[d.dsrc], ms = models[d.msrc];
        if (!ds || !ms || !ms.data) continue;
        const md = ms.data;
        const al = md[d.along], ac = md[d.across];
        if (!al || !ac) continue;
        const n = al.length;
        let rows = [];
        const f = (d.mfilt >= 0) ? models[d.mfilt] : null;
        if (f && d.mfk === "idx" && f.indices) {
            for (const i of Array.from(f.indices)) if (i >= 0 && i < n) rows.push(i);
        } else if (f && d.mfk === "bool" && f.booleans) {
            const b = Array.from(f.booleans);
            for (let i = 0; i < n && i < b.length; i++) if (b[i]) rows.push(i);
        } else {
            for (let i = 0; i < n; i++) rows.push(i);
        }
        const num = (v) => (v === null || v === undefined || v === "") ? NaN : Number(v);
        const kept = rows.filter((i) => Number.isFinite(num(ac[i])) && (d.extend || Number.isFinite(num(al[i]))));
        const got = dash_dot_positions(lo, hi, kept.map((i) => num(al[i])),
                                       d.extend, d.ndots, d.max);
        // the ndots the rows were drawn with (the build's note reads it)
        d.used = got[2];
        const nd = {x: got[1].map((k) => num(ac[kept[k]])), y: got[0]};
        if (d.rid && md[d.rid]) nd[d.rid] = got[1].map((k) => md[d.rid][kept[k]]);
        const old = ds.data || {};
        let same = Object.keys(old).length === Object.keys(nd).length;
        for (const k of Object.keys(nd)) {
            if (!same) break;
            same = dash_axis_same(Array.from(old[k] || []), nd[k]);
        }
        if (same) continue;
        ds.data = nd;
        if (ds.change) ds.change.emit();
    }
}
// WP-31 D15: the ticks Stata's own _natscale/_tsnatscale gave over lo-hi
// in unit u ("" natscale), from the plan's [lo, hi, unit, ticks] rows, or
// null; the twin of _dash_stata_pick.
function dash_stata_pick(rows, lo, hi, u) {
    // _dash_stata_pick: dash_r_stata_pick over the table's rows.
    if (!Array.isArray(rows) || !isFinite(lo) || !isFinite(hi)) return null;
    return dash_r_stata_pick(rows.filter((r) => Array.isArray(r)), lo, hi, u);
}
// WP-31 D15 (D-45c): a placed xtick(#N)'s marks over lo-hi, written to its
// FixedTicker (tickers) and read by the hull as the held positions.
function dash_axis_every(a, lo, hi, tickers, tick_range) {
    const ev = a.every;
    if (!ev || typeof ev.t !== "number" || ev.t < 0 || lo === null) return;
    const t = dash_axis_ticks_of(a, lo, hi, ev.n, ev.stata);
    if (!t || !t.length) return;
    // the marks join the xmtick(#N)/xmlabel(#N) positions a first finish
    // placed once (a.mheld, WP-31 D1), which stay in the hull
    a.held = (a.mheld || []).concat(t);
    tickers[ev.t] = t;
    tick_range[ev.t] = a.range;
}
function dash_axis_place(a, lo, hi, cur) {
    if (a.mode !== "count" || a.hold) return cur;
    return dash_axis_join(a, dash_axis_ticks_of(a, lo, hi, a.n, a.stata), cur);
}
// US-14.4 (B1, WP-28 S14): an axis's #N ticks t joined with the values its
// list names (a.extra), each once, in order; under add's norescale (a.xnr,
// WP-30 P1.18b) the list keeps t as dash_base, which the hull reads; cur
// when nothing is placed.  dash_axis_place calls it.
function dash_axis_join(a, t, cur) {
    if (a.extra.length) {
        const b = t || [];
        t = Array.from(new Set(b.concat(a.extra))).sort((x, y) => x - y);
        if (a.xnr) t.dash_base = b;
    }
    return (t && t.length) ? t : cur;
}
const DASH_EMPTY_SCALE = @@DASH_EMPTY_SCALE@@;
// The range an axis's #N ticks are placed over: its data lo-hi -- on a
// log axis every finite value it draws, tx (WP-44 AX-11) -- joined with
// its range() values (a.scale; positive ones on a log axis), except that
// a default date axis (WP-30 P1.3b, measured 08oct2026) and a default axis
// outside by() (WP-34 AX-1, axis_truth b2_range_*) are ticked over their
// data alone.  [null, null] when nothing is drawn and no value is given.
// dash_axis_group calls it.
function dash_axis_tick_input(a, lo, hi, tx) {
    if (a.kind === "log" && lo !== null) {
        if (tx) { lo = tx[0]; hi = tx[1]; }
    }
    // A default date axis is ticked over its data alone (P1.3b).
    const tsd = a.dflt && typeof a.kind === "string"
        && (Object.prototype.hasOwnProperty.call(DASH_TS_UNITS, a.kind)
            || (a.kind.indexOf("su:") === 0
                && Object.prototype.hasOwnProperty.call(DASH_TS_UNITS, a.kind.slice(3))));
    // WP-34 AX-1: a default axis outside by() is ticked over its data alone.
    const sc = (tsd || (a.dflt && !a.byg)) ? [] : a.scale.filter((v) => a.kind !== "log" || v > 0);
    if (sc.length) {
        lo = dash_axis_min(sc.concat(lo !== null ? [lo] : []));
        hi = dash_axis_max(sc.concat(hi !== null ? [hi] : []));
    }
    return [lo, hi];
}
// WP-29 P0.2 (measured 24sep2026: by(foreign) ylabel(#5) draws 10(10)40 on
// both panels): the range a by() graph's panels are ticked over on a
// shared axis, the least and greatest of their tick ranges (tlo, thi,
// one per panel axis); null with fewer than two or none drawn.
// dash_axis_group calls it.
function dash_axis_by_ticks(tlo, thi) {
    const los = tlo.filter((v) => v !== null);
    const his = thi.filter((v) => v !== null);
    if (!los.length || !his.length || tlo.length < 2) return null;
    return [dash_axis_min(los), dash_axis_max(his)];
}
// WP-29 P0.2, WP-30 P1.3a: one hull over a by() graph's panels on a shared
// letter -- every panel's hull and data (by(foreign) yscale(range(0)):
// both panels 0 to 41) -- or null when no panel has a hull, or, on a
// re-finish (refin; a page's finish always is one), none draws data (the
// panels keep their ranges).  dash_axis_group calls it.
function dash_axis_by_hull(hulls, data, refin) {
    if (!hulls.length || (refin && !data.length)) return null;
    return [dash_axis_min(hulls.map((h) => h[0]).concat(data)),
            dash_axis_max(hulls.map((h) => h[1]).concat(data))];
}
// WP-28 B2, WP-30 P1.3a: one range's hull from its axes' hulls hs (each
// [low, high]; an axis tied to another reads the same range): the least
// low and the greatest high.  dash_axis_group calls it.
function dash_axis_span(hs) {
    return [dash_axis_min(hs.map((h) => h[0])), dash_axis_max(hs.map((h) => h[1]))];
}
// WP-32: the empty form of a range whose layers draw nothing (twoway's
// empty scale): DASH_EMPTY_SCALE's ends for the axis's kind, high to low
// when the range runs reversed (rv).  dash_axis_group calls it.
function dash_axis_empty(kind, rv) {
    const ee = DASH_EMPTY_SCALE[kind === "log" ? "log" : "linear"];
    return rv ? [ee[1], ee[0]] : [ee[0], ee[1]];
}
// WP-30 P1.3a, WP-29 P0.2: the axis finishing flow over one graph (grp: a
// by() graph's panels and the letters they share, else one figure's):
// each axis's extent and tick input, its #N ticks (dash_axis_place) and
// xtick(#N) marks (dash_axis_every, written to tickers and tick_range),
// none where nothing is drawn (WP-32); a by() graph's shared ticks over
// every panel; the xmtick(#N)/xmlabel(#N) positions a first finish places
// once (a.mevery, their counts, which only the build's plan holds: over
// the tick input, the data on an axis with no #N; they join the hull as
// held positions, WP-31 D1); then each range's hull -- a panel's axes on
// one range (dash_axis_span, the empty form when none has one), a shared
// letter's one hull over every panel (dash_axis_by_hull; refin: a
// re-finish, as a page's finish always is) -- padded (dash_axis_pad).
// Returns {st: each panel's axis states, hulls: one a range drawn or
// emptied ({at: its axes' [panel, axis] places, lo, hi, null when
// emptied, range, se: its [start, end], shared}), tickers}.
// dash_axis_compute calls it, and the build's finish
// (_dash_axis_finish_run) on its own plan.
function dash_axis_group(grp, models, refin, tickers, tick_range) {
    const panels = grp.panels;
    // A page's figure alone shares nothing; the build's re-finish of one
    // by() panel leaves its shared letters to the panels' common step.
    const share = grp.share || [];
    const st = [];
    for (const p of panels) {
        const row = [];
        for (const a of p.axes) {
            const ext = dash_axis_extent(a, models);
            const bx = dash_axis_extent(a, models, true);
            const s = {a: a, lo: ext ? ext[0] : null, hi: ext ? ext[1] : null,
                       bases: bx ? bx : []};
            // WP-44 AX-11: a log axis ticked over every finite value.
            const tx = (a.kind === "log" && s.lo !== null)
                ? dash_axis_extent(a, models, false, true) : null;
            const ti = dash_axis_tick_input(a, s.lo, s.hi, tx);
            const lo = ti[0], hi = ti[1];
            s.tlo = lo; s.thi = hi;
            const tk = a.ticker >= 0 ? models[a.ticker] : null;
            s.ticks = (tk && tk.ticks) ? Array.from(tk.ticks) : [];
            s.shared = share.includes(a.letter);
            if (lo !== null && !s.shared) {
                s.ticks = dash_axis_place(a, lo, hi, s.ticks);
                dash_axis_every(a, lo, hi, tickers, tick_range);
            } else if (lo === null && !s.shared && a.mode === "count" && !a.hold) {
                // WP-32: nothing drawn, no tick (_dash_empty_ticks).
                s.ticks = [];
                s.none = true;
                if (a.mm) s.mmEmpty = true;
            }
            row.push(s);
        }
        st.push(row);
    }
    if (panels.length > 1) {
        const byKey = {};
        for (const row of st) for (const s of row) {
            // WP-31 D15: an xtick(#N) beside no count label is shared too.
            if ((s.a.mode !== "count" && !s.a.every) || !share.includes(s.a.letter)) continue;
            (byKey[s.a.key] = byKey[s.a.key] || []).push(s);
        }
        for (const es of Object.values(byKey)) {
            const bt = dash_axis_by_ticks(es.map((s) => s.tlo), es.map((s) => s.thi));
            if (bt === null) continue;
            const lo = bt[0], hi = bt[1];
            for (const s of es) {
                s.ticks = dash_axis_place(s.a, lo, hi, s.ticks);
                dash_axis_every(s.a, lo, hi, tickers, tick_range);
                s.byt = true;
            }
        }
    }
    for (const row of st) for (const s of row) {
        if (!s.a.mevery) continue;
        const ct = s.a.mode === "count" || !!s.a.every;
        const lo = ct ? s.tlo : s.lo, hi = ct ? s.thi : s.hi;
        if (lo === null || hi === null) continue;
        s.mpos = s.a.mevery.map((n) => dash_axis_ticks_of(s.a, lo, hi, n, null) || []);
        for (const t of s.mpos) s.a.held = s.a.held.concat(t);
    }
    const hulls = [];
    for (let ri0 = 0; ri0 < st.length; ri0++) {
        const row = st[ri0];
        const groups = {};
        for (let i = 0; i < row.length; i++) {
            const k = row[i].a.name + "\u0000" + row[i].a.letter;
            (groups[k] = groups[k] || []).push(i);
        }
        for (const ix of Object.values(groups)) {
            const es = ix.map((i) => row[i]);
            if (es.some((s) => s.shared)) continue;
            const hs = es.map((s) => dash_axis_hull(s.a, s.ticks, s.lo, s.hi, models, s.bases))
                .filter((h) => h !== null);
            const a0 = es[0].a;
            const at = ix.map((i) => [ri0, i]);
            if (!hs.length) {
                // WP-32: the empty form (_dash_empty_range).
                if (a0.range >= 0) {
                    const rr = models[a0.range];
                    hulls.push({at: at, lo: null, hi: null, range: a0.range, shared: false,
                                se: dash_axis_empty(a0.kind, a0.reverse || (rr && rr.start > rr.end))});
                }
                continue;
            }
            const hsp = dash_axis_span(hs);
            const hlo = hsp[0], hhi = hsp[1];
            hulls.push({at: at, lo: hlo, hi: hhi, range: a0.range, shared: false,
                        se: a0.range < 0 ? null : dash_axis_pad(hlo, hhi, a0.kind, a0.reverse, a0.margin)});
        }
    }
    if (share.length) {
        const byHull = {};
        for (let pi = 0; pi < st.length; pi++) for (let i = 0; i < st[pi].length; i++) {
            const s = st[pi][i];
            if (!share.includes(s.a.letter)) continue;
            const k = s.a.name + "\u0000" + s.a.letter;
            const per = (byHull[k] = byHull[k] || {order: [], at: {}});
            if (!(pi in per.at)) { per.at[pi] = []; per.order.push(pi); }
            per.at[pi].push(i);
        }
        for (const per of Object.values(byHull)) {
            if (per.order.length < 2) continue;
            const hs = [], data = [], at = [];
            for (const pi of per.order) for (const i of per.at[pi]) {
                const s = st[pi][i];
                const h = dash_axis_hull(s.a, s.ticks, s.lo, s.hi, models, s.bases);
                if (h !== null) hs.push(h);
                for (const v of [s.lo, s.hi]) if (v !== null) data.push(v);
                at.push([pi, i]);
            }
            const bh = dash_axis_by_hull(hs, data, refin);
            if (bh === null) continue;
            const lo = bh[0], hi = bh[1];
            const a0 = st[at[0][0]][at[0][1]].a;
            hulls.push({at: at, lo: lo, hi: hi, range: a0.range, shared: true,
                        se: a0.range < 0 ? null : dash_axis_pad(lo, hi, a0.kind, a0.reverse, a0.margin)});
        }
    }
    return {st: st, hulls: hulls, tickers: tickers};
}
function dash_axis_compute(plan, models) {
    const tickers = {}, ranges = {}, tick_range = {}, fills = [], boxes = [], mm = [];
    for (const grp of plan) {
        const panels = grp.panels;
        // A page's finish runs after a move: a re-finish.
        const g = dash_axis_group(grp, models, true, tickers, tick_range);
        const st = g.st;
        for (const h of g.hulls) {
            if (h.lo === null) {
                // WP-32: the empty form (_dash_empty_range).
                ranges[h.range] = h.se;
                continue;
            }
            for (const pa of h.at) fills.push([st[pa[0]][pa[1]].a, h.lo, h.hi]);
            // WP-30 P1.20b: each panel's inner box, by its first axis.
            let pp = -1;
            for (const pa of h.at) {
                if (pa[0] === pp) continue;
                pp = pa[0];
                const bx = (typeof panels[pp].box === "number") ? panels[pp].box : -1;
                const a1 = st[pa[0]][pa[1]].a;
                if (bx >= 0 && a1.name === "default") boxes.push([bx, a1.letter, h.lo, h.hi]);
            }
            if (h.range < 0) continue;
            ranges[h.range] = h.se;
        }
        for (const row of st) for (const s of row) {
            if (s.a.mode === "count" && s.a.ticker >= 0) {
                // D80 batch 2: an emptied minmax axis is ticked at its
                // empty labels, after its hull (_dash_minmax_empty_labels).
                tickers[s.a.ticker] = s.mmEmpty ? s.a.mm.ends.map((p) => p[0]) : s.ticks;
                tick_range[s.a.ticker] = s.a.range;
            }
            if (s.a.mm && !s.shared && !s.a.hold) mm.push([s.a, !!s.mmEmpty]);
        }
    }
    return {tickers: tickers, ranges: ranges, tick_range: tick_range, fills: fills, boxes: boxes, mm: mm};
}
// WP-31 D1: twoway's ##N minor positions -- the rule _dash_minor_rule
// calls, the walk between majors (dash_minor_between) -- and the step that
// writes them (the plan's "minor": the FixedTicker the axis's minor code
// reads and the minor labels' source, by model index, and what the labels
// are written with).
function dash_minor_rule(m, extra) {
    // _dash_minor_rule: dash_r_minor_rule over the finite ticks.
    const ok = (v) => typeof v === "number" && isFinite(v);
    return dash_r_minor_rule(Array.from(m || []).filter(ok),
                             Array.from(extra || []).filter(ok));
}
function dash_r_even_gap(vs) {
let gap, i;
if (vs.length < 2) {
return null;
}
gap = vs[1] - vs[0];
if (!(Number.isFinite(gap) && (gap > 0))) {
return null;
}
for (i = 1; i < vs.length; i += 1) {
if (Math.abs(vs[i] - vs[i - 1] - gap) > 1e-06 * gap) {
return null;
}
}
return [vs[0], vs[vs.length - 1], gap];
}
function dash_r_minor_between(rmin, rmax, gap, n, lo, hi, labelled, log) {
let d, a, b, span, tol, nmaj, out, i, x, k;
d = gap / n;
if (!(Number.isFinite(d) && (d > 0))) {
return [];
}
a = rmin - d * Math.floor((rmin - lo) / d);
b = rmax + d * Math.floor((hi - rmax) / d);
span = (b + 0.48 * d - a) / d;
if ((!Number.isFinite(span)) || (span < 0) || (span > DASH_TS_MAXT)) {
return [];
}
tol = (hi - lo) / 10000.0;
nmaj = Math.floor((rmax - rmin) / gap + 0.5);
out = [];
for (i = 0; i < (Math.floor(span) + 1); i += 1) {
x = a + i * d;
if (Math.abs(x) < d * 1e-06) {
x = 0.0;
}
if ((log === true) && (x <= 0)) {
continue;
}
if (labelled === true) {
k = Math.floor((x - rmin) / gap + 0.5);
if ((k >= 0) && (k <= nmaj) && (Math.abs(x - (rmin + k * gap)) < tol)) {
continue;
}
}
out.push(x);
}
return out;
}
function dash_r_sorted(values) {
let out, v, j, t;
out = [];
for (v of values) {
out.push(v);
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
function dash_r_unique_sorted(values) {
let out, v, seen, e;
out = [];
for (v of values) {
seen = false;
for (e of out) {
if (e === v) {
seen = true;
}
}
if (seen === false) {
out.push(v);
}
}
return dash_r_sorted(out);
}
function dash_r_minor_rule(majors, extra) {
let vals, rule, kept, v, added, x;
vals = dash_r_unique_sorted(majors);
rule = dash_r_even_gap(vals);
if ((rule === null) && (extra.length > 0)) {
kept = [];
for (v of vals) {
added = false;
for (x of extra) {
if (x === v) {
added = true;
}
}
if (added === false) {
kept.push(v);
}
}
rule = dash_r_even_gap(kept);
}
return rule;
}
function dash_r_stata_pick(rows, lo, hi, unit) {
let a, b, r, tol;
a = lo;
b = hi;
if (b < a) {
a = hi;
b = lo;
}
for (r of rows) {
if ((r.length !== 4) || (r[2] !== unit)) {
continue;
}
tol = 1e-09 * (Math.abs(r[1] - r[0]) > 1.0 ? Math.abs(r[1] - r[0]) : 1.0);
if ((Math.abs(a - r[0]) <= tol) && (Math.abs(b - r[1]) <= tol)) {
return r[3].slice();
}
}
return null;
}
function dash_minor_between(rule, n, lo, hi, lab, kind) {
    if (!rule || !(n >= 1)) return [];
    const rmin = rule[0], rmax = rule[1], gap = rule[2];
    if (typeof lo !== "number" || !isFinite(lo)) lo = rmin;
    if (typeof hi !== "number" || !isFinite(hi)) hi = rmax;
    return dash_r_minor_between(rmin, rmax, gap, n, lo, hi, !!lab, kind === "log");
}
// WP-31 D1 (D-24.e): the text twoway writes at a minor position v -- its
// value label under valuelabel (t.vl: [code, text, exact] pairs, a code
// meeting v exactly, else at 15 significant digits, as Python's "%.15g"
// names a code), else v in the label's format() (t.lfmt), the axis
// writer's (t.afmt) or %9.0g, a date read back through the writer's kind,
// written by the page's writer with its storage type and the document's
// decimal mark (t.dp).  _dash_minor_text calls it for an axis's positions
// at once; dash_minor_place writes the labels with it.
function dash_minor_text(v, t) {
    if (t.valuelabel && t.vl && t.vl.length) {
        const r = Number(Number(v).toPrecision(15));
        for (const p of t.vl) if (p[2] ? v === p[0] : r === p[0]) return String(p[1]);
    }
    const val = t.kind ? dash_stata_value_of(v, t.kind) : v;
    if (val === null || val === undefined) return ".";
    return dash_fmt_text(val, t.lfmt || t.afmt || "%9.0g", t.storage || null,
                         t.dp || "period", null);
}
// WP-31 D1: an axis's ##N minor positions over lo-hi from its majors maj:
// [the unlabelled ones (minor.tb), the labelled ones (minor.lb), the two
// joined in order, each once].  _dash_finish_minor_ticks calls it with the
// majors the build placed; dash_minor_place with the page's.
function dash_minor_positions(a, maj, lo, hi) {
    const mn = a.minor;
    // A date axis's majors are calendar ticks with no step: ##N draws
    // nothing there (measured: minor_tick_truth.json m_date_between).
    const dated = typeof a.kind === "string" && a.kind !== "log"
        && a.kind.indexOf("su:") !== 0;
    // WP-31 D1c: majors typed as a list are no rule (mn.list).
    const rule = (dated || mn.list) ? null : dash_minor_rule(maj, a.extra || []);
    const kind = a.kind === "log" ? "log" : null;
    const pt = mn.tb ? dash_minor_between(rule, mn.tb, lo, hi, false, kind) : [];
    const pl = mn.lb ? dash_minor_between(rule, mn.lb, lo, hi, true, kind) : [];
    return [pt, pl, Array.from(new Set(pt.concat(pl))).sort((x, y) => x - y)];
}
function dash_minor_place(a, models, lo, hi) {
    const mn = a && a.minor;
    if (!mn) return;
    const tk = (a.mode === "count" && a.ticker >= 0) ? models[a.ticker] : null;
    const maj = tk ? Array.from(tk.ticks || []) : (mn.maj || []);
    const ps = dash_minor_positions(a, maj, lo, hi);
    const pl = ps[1];
    const fx = mn.fx >= 0 ? models[mn.fx] : null;
    if (fx) {
        const t = ps[2];
        if (!dash_axis_same(Array.from(fx.ticks || []), t)) {
            fx.ticks = t;
            if (fx.change) fx.change.emit();
        }
    }
    // WP-31 D1b: a far-side or outer axis's pool of Labels, re-placed
    // as _dash_finish_minor_ticks re-places it.
    if (Array.isArray(mn.far) && mn.far.length
            && (mn.which === "x" || mn.which === "y")) {
        for (let i = 0; i < mn.far.length; i++) {
            const lab = models[mn.far[i]];
            if (!lab) continue;
            const attrs = {};
            if (i < pl.length) {
                const s = dash_minor_text(pl[i], mn.text);
                if (lab[mn.which] !== pl[i]) attrs[mn.which] = pl[i];
                if (lab.text !== s) attrs.text = s;
                if (lab.visible !== true) attrs.visible = true;
            } else if (lab.visible !== false) attrs.visible = false;
            if (!Object.keys(attrs).length) continue;
            if (typeof lab.setv === "function") lab.setv(attrs);
            else Object.assign(lab, attrs);
        }
        return;
    }
    const src = mn.src >= 0 ? models[mn.src] : null;
    if (!src || !src.data) return;
    const pos = Array.from(src.data.pos || []).slice(0, mn.nfix);
    const text = Array.from(src.data.text || []).slice(0, mn.nfix);
    for (const v of pl) {
        pos.push(v);
        text.push(dash_minor_text(v, mn.text));
    }
    const old = src.data;
    if (dash_axis_same(Array.from(old.pos || []), pos)
            && dash_axis_same(Array.from(old.text || []), text)) return;
    src.data = {pos: pos, text: text};
    if (src.change) src.change.emit();
}
// WP-31 D7: the twin of _dash_axis_bounds -- a noextend axis ends at its
// first and last tick within the scale.
function dash_axis_bounds(a, models, lo, hi) {
    if (lo === null || hi === null || !isFinite(lo) || !isFinite(hi)) return;
    const set = (m, v) => {
        if (!m) return;
        if (typeof m.setv === "function") m.setv({bounds: v});
        else m.bounds = v;
    };
    if (typeof a.noext === "number" && a.noext >= 0) {
        const tk = (typeof a.noext_ticks === "number") ? models[a.noext_ticks] : null;
        const a0 = Math.min(lo, hi), b0 = Math.max(lo, hi), tol = 1e-9 * (b0 - a0);
        const t = (tk && tk.ticks ? Array.from(tk.ticks) : [])
            .filter((v) => v >= a0 - tol && v <= b0 + tol);
        set(models[a.noext], t.length ? [Math.min(...t), Math.max(...t)] : "auto");
    }
}
// WP-44 AX-14: the twin of _dash_grid_nogextend -- each nogextend grid
// whose lines run along this axis ends at its scale.
function dash_grid_nogextend(a, models, lo, hi) {
    if (!a || !Array.isArray(a.nogx) || lo === null || hi === null
            || !isFinite(lo) || !isFinite(hi)) return;
    const v = [Math.min(lo, hi), Math.max(lo, hi)];
    for (const gi of a.nogx) {
        const g = models[gi];
        if (!g) continue;
        const cur = g.cross_bounds;
        if (Array.isArray(cur) && cur[0] === v[0] && cur[1] === v[1]) continue;
        if (typeof g.setv === "function") g.setv({cross_bounds: v});
        else g.cross_bounds = v;
    }
}
function dash_axis_same(a, b) {
    if (!a || !b || a.length !== b.length) return false;
    for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false;
    return true;
}
// D80 batch 2: a minmax axis a move leaves no row is labelled as twoway
// labels its empty scale (the plan's mm ends: 1.e+300 at the bottom,
// -1.e+300 at the top) over its own labels (mm base), which come back
// with the rows (_dash_minmax_empty_labels).  Written only on a change.
function dash_axis_minmax_labels(a, models, empty) {
    const ax = models[a.mm.ax];
    if (!ax) return;
    const want = new Map(a.mm.base || []);
    if (empty) for (const p of a.mm.ends) want.set(p[0], p[1]);
    const cur = ax.major_label_overrides;
    const have = cur instanceof Map ? Array.from(cur.entries())
        : Object.entries(cur || {}).map(([k, v]) => [Number(k), v]);
    if (have.length === want.size
            && have.every((kv) => want.get(Number(kv[0])) === kv[1])) return;
    ax.major_label_overrides = want;
}
function dash_axis_finish(plan, models) {
    const tg = dash_axis_compute(plan, models);
    const touched = new Set();
    for (const m of tg.mm) dash_axis_minmax_labels(m[0], models, m[1]);
    for (const ti of Object.keys(tg.tickers)) {
        const tk = models[ti], t = tg.tickers[ti];
        if (!tk || dash_axis_same(Array.from(tk.ticks || []), t)) continue;
        tk.ticks = t;
        if (tg.tick_range[ti] >= 0) touched.add(String(tg.tick_range[ti]));
    }
    for (const ri of Object.keys(tg.ranges)) {
        const r = models[ri], se = tg.ranges[ri];
        if (!r) continue;
        if (r.start === se[0] && r.end === se[1] && r.reset_start === se[0]
                && r.reset_end === se[1]) {
            if (touched.has(ri) && r.change) r.change.emit();
            touched.delete(ri);
            continue;
        }
        r._dash_finishing = true;
        // BokehJS may run a CustomJS after this returns: the zoom code also
        // skips the extent this write leaves (``_dash_done``).
        r._dash_done = [se[0], se[1]];
        try {
            const attrs = {reset_start: se[0], reset_end: se[1], start: se[0], end: se[1]};
            if (typeof r.setv === "function") r.setv(attrs);
            else for (const k of Object.keys(attrs)) r[k] = attrs[k];
        } finally {
            r._dash_finishing = false;
        }
        touched.delete(ri);
    }
    for (const ri of touched) {
        const r = models[ri];
        if (r && r.change) r.change.emit();
    }
    for (const f of tg.fills) dash_fill_auto_bases(f[0], models, f[1], f[2]);
    // WP-31 B5c: dot's rows over each finished scale.
    for (const f of tg.fills) dash_fill_dots(f[0], models, f[1], f[2]);
    // WP-31 D1: the ##N minor ticks and labels, over each finished scale.
    for (const f of tg.fills) dash_minor_place(f[0], models, f[1], f[2]);
    // WP-31 D7: noextend axes end at their first and last tick.
    for (const f of tg.fills) dash_axis_bounds(f[0], models, f[1], f[2]);
    // WP-44 AX-14: nogextend grids end at their axis's scale.
    for (const f of tg.fills) dash_grid_nogextend(f[0], models, f[1], f[2]);
    // WP-30 P1.20b: each panel's inner box follows its axes' hulls.
    for (const b of tg.boxes) {
        const box = models[b[0]];
        if (!box || !isFinite(b[2]) || !isFinite(b[3])) continue;
        const ks = b[1] === "x" ? ["left", "right"] : ["bottom", "top"];
        const at = {};
        if (box[ks[0]] !== b[2]) at[ks[0]] = b[2];
        if (box[ks[1]] !== b[3]) at[ks[1]] = b[3];
        if (!Object.keys(at).length) continue;
        if (typeof box.setv === "function") box.setv(at);
        else for (const k of Object.keys(at)) box[k] = at[k];
    }
    // WP-30 P1.21b: the unextended reference lines follow the new ranges.
    for (const g of plan) for (const p of g.panels) dash_refline_extent(p, models);
}
// WP-30 P1.21b (TR-50.6): an unextended reference line's ends, inset from
// its range's ends by the plot-region margin; the twin of
// _dash_refline_extents.  Property names are fixed here, never read from
// the plan.
function dash_refline_extent(panel, models) {
    const own = Object.prototype.hasOwnProperty;
    if (!panel || !own.call(panel, "lines")) return;
    for (const ln of panel.lines) {
        const a = models[ln.arrow], r = models[ln.range];
        if (!a || !r || (ln.letter !== "x" && ln.letter !== "y")) continue;
        let s = r.start, e = r.end;
        const lg = ln.kind === "log";
        if (lg) { s = Math.log10(s); e = Math.log10(e); }
        let lo = ln.low ? s : s + ln.margin[0] * (e - s);
        let hi = ln.high ? e : e - ln.margin[1] * (e - s);
        if (lg) { lo = Math.pow(10, lo); hi = Math.pow(10, hi); }
        if (!isFinite(lo) || !isFinite(hi)) continue;
        const at = {};
        // A spec property may read back as {value: v}.
        const v = (q) => (q !== null && typeof q === "object" ? q.value : q);
        if (ln.letter === "y") {
            if (v(a.y_start) !== lo) at.y_start = lo;
            if (v(a.y_end) !== hi) at.y_end = hi;
        } else {
            if (v(a.x_start) !== lo) at.x_start = lo;
            if (v(a.x_end) !== hi) at.x_end = hi;
        }
        if (!Object.keys(at).length) continue;
        if (typeof a.setv === "function") a.setv(at);
        else for (const k of Object.keys(at)) a[k] = at[k];
    }
}
"""
#: WP-30 P1.3a (D-21d): the zoom code, after _DASH_AXIS_FINISH_JS in ONE
#: CustomJS per document on ``start`` and ``end`` of every counted axis's
#: Range1d.  At the range's reset extent it writes the ticks the finisher
#: computes from the data drawn now; elsewhere natscale over the visible
#: range (the log and %tc rules apply).  It writes only ticks that differ,
#: and returns at once while a re-finish writes the range (``_dash_finishing``)
#: or when the range still holds the extent it wrote (``_dash_done``: BokehJS
#: may run the callback after the write returns).
_DASH_AXIS_ZOOM_JS = r"""
(function () {
    if (!cb_obj || cb_obj._dash_finishing) return;
    const plan = JSON.parse(plan_json);
    const ri = models.indexOf(cb_obj);
    if (ri < 0) return;
    const s = Number(cb_obj.start), e = Number(cb_obj.end);
    if (!isFinite(s) || !isFinite(e)) return;
    // The extent a re-finish just wrote, with its ticks: nothing to do.
    const done = cb_obj._dash_done;
    if (done && done[0] === s && done[1] === e) return;
    cb_obj._dash_done = null;
    const rs = cb_obj.reset_start, re = cb_obj.reset_end;
    const span = Math.abs(e - s) || 1.0;
    const home = (typeof rs === "number" && typeof re === "number"
                  && Math.abs(s - rs) <= 1e-9 * span && Math.abs(e - re) <= 1e-9 * span);
    const tg = home ? dash_axis_compute(plan, models) : null;
    for (const grp of plan) for (const p of grp.panels) for (const a of p.axes) {
        if (a.range !== ri || a.mode !== "count" || a.ticker < 0) continue;
        const tk = models[a.ticker];
        if (!tk) continue;
        let t = null;
        if (home) {
            t = tg.tickers[a.ticker] || null;
        } else if (!a.hold) {
            t = dash_axis_ticks_of(a, Math.min(s, e), Math.max(s, e), a.n);
            if (t && a.extra.length) {
                t = Array.from(new Set(t.concat(a.extra))).sort((x, y) => x - y);
            }
        }
        if (t && t.length && !dash_axis_same(Array.from(tk.ticks || []), t)) tk.ticks = t;
        // WP-31 D1: the ##N minor ticks follow the majors (home: over the
        // finished scale; zoomed: over the visible extent).
        if (a.minor) {
            let lo = Math.min(s, e), hi = Math.max(s, e);
            if (home) for (const f of tg.fills) if (f[0] === a) { lo = f[1]; hi = f[2]; }
            dash_minor_place(a, models, lo, hi);
        }
    }
    // WP-31 D12 (D-38.b): the reference lines of every panel this range
    // belongs to follow the zoom or pan; an extended side stays at the
    // range's end, an unextended side at the margin.
    for (const grp of plan) for (const p of grp.panels) if (p.lines && p.lines.some(l => l.range === ri)) dash_refline_extent(p, models);
})();
"""
for _tok, _val in (("@@DASH_MAX_TICKS@@", _MAX_AXIS_TICKS),
                   ("@@DASH_SIDE@@", _DASH_NATSCALE_SIDE),
                   ("@@DASH_UNCOVERED@@", _DASH_NATSCALE_UNCOVERED),
                   ("@@DASH_DENSITY@@", _DASH_NATSCALE_DENSITY),
                   ("@@DASH_INT_LIMIT@@", _DASH_NATSCALE_INT_LIMIT),
                   ("@@DASH_EPOCH@@", _STATA_EPOCH_UNIX_MS)):
    _DASH_AXIS_FINISH_JS = _DASH_AXIS_FINISH_JS.replace(_tok, repr(_val))
del _tok, _val
_DASH_AXIS_FINISH_JS = _DASH_AXIS_FINISH_JS.replace(
    "@@DASH_EMPTY_SCALE@@", json.dumps(_DASH_EMPTY_SCALE))


def _dash_apply_tick_option(axes, grids, raw, option, values=None, seen=None,
                            key="", grid_color=None, date_kind=None,
                            by_graph=False, ref_in=4.0):
    """xtick()/ytick(): ticks WITHOUT labels, beside whatever labels the axis
    already has, as twoway draws them.

    GAPS.md F4, still open when WP-23 measured it (23sep2026):
    ``_dash_apply_axis_options`` read ``xlabel() or xtick()``, so xtick()
    alone replaced the axis's labels with LABELLED ticks at its positions,
    and beside xlabel() -- the ordinary Stata idiom -- it was dropped
    without a word.  Bokeh draws one set of labelled ticks per axis, so the
    tick-only positions are drawn as the axis's MINOR ticks, styled like
    its major ones: the axis's ticker becomes a CustomJSTicker whose major
    ticks are the old ticker's (the labels are untouched) and whose minor
    ticks are the xtick() positions -- a numlist or a(b)c, #N (Bokeh's
    choice of about N, as xlabel(#N) is), or minmax (the data's extremes).
    ``none`` and an empty rule add nothing.  ``grid`` draws gridlines at the
    tick positions; any other sub-option is named.  Bokeh's own minor ticks
    between labels, which Stata does not draw, are not drawn on an axis
    that has an xtick().
    """
    from bokeh.models.tickers import BasicTicker, CustomJSTicker, FixedTicker  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)
    text = str(raw or "")
    spec = _dash_parse_axis_spec(text, tick=True)
    _dash_note_major_between(spec)
    bad = list(spec.get("unsupported", []))
    # A tick draws no label: its format/labsize/angle and its label look
    # (labcolor, labels, nolabels; WP-30 P1.18a) are named as typed.
    for _sub in ("format", "labsize", "angle", "labcolor", "labels",
                 "nolabels",
                 # WP-31 D6: the label look of a label option.
                 "labgap", "labjustification", "labalignment", "alternate",
                 "altgap",
                 # WP-44 AX-14: drawn on a label option's own grid only.
                 "nogextend"):
        if _sub in spec.get("typed", {}):
            bad.append(spec["typed"][_sub])
    _dash_report_suboptions(option, bad, seen, key)
    if date_kind:
        # On a date axis the positions are dates in the variable's unit
        # (*date_kind*), as for xlabel().
        spec = _dash_date_axis_spec(spec, date_kind, option)
    mode = spec["mode"]
    args = {}
    if mode == "explicit" and spec["ticks"]:
        args["extra"] = [float(t) for t in spec["ticks"]]
        minor = _DASH_TICK_EXTRA_JS
    elif mode == "count":
        # twoway's positions, once the layers are drawn
        # (_dash_finish_count_ticks); Bokeh's about-N until then.
        args["every"] = _dash_count_ticker(spec["count"])
        minor = _DASH_TICK_EVERY_JS
    elif mode == "minmax" and values is not None:
        # A date in milliseconds, a missing one dropped (24sep2026).
        vals = pd.Series(_dash_float_values(values, coerce=True)).dropna()
        if not len(vals):
            return
        # WP-31 D15: minmax is tickset's #1, so it is placed as xtick(#1)
        # is -- over the layers drawn, again after every filter move (the
        # FixedTicker efix); these are its marks until then.
        args["extra"] = [float(vals.min()), float(vals.max())]
        args["every"] = FixedTicker(ticks=[], minor_ticks=[], tags=[
            _DASH_COUNT_TAG + "1", _DASH_MINMAX_TAG])
        minor = _DASH_TICK_EXTRA_JS
    else:
        return
    from bokeh.models.tickers import ContinuousTicker
    for ax in axes:
        if not isinstance(ax.ticker, ContinuousTicker):
            # A categorical axis has no position a number could name.
            continue
        ax.ticker = CustomJSTicker(args=dict(args, base=ax.ticker),
                                   major_code=_DASH_TICK_MAJOR_JS,
                                   minor_code=minor)
        # WP-28 B2: a tick position widens the axis as a label's does,
        # unless norescale (axis_label_options.sthlp:344-350); read by
        # dash_axis_hull once the layers are drawn.
        if spec.get("norescale"):
            ax._dash_tick_norescale = True
        if mode == "explicit":
            ax._dash_hull_tick_extra = list(args["extra"])
        # A tick-only position is a major tick without its label: the same
        # stroke, and the scheme's length and side -- never the label
        # option's noticks/tlength()/tposition(), which twoway keeps off
        # these positions -- unless this option gives its own (WP-30
        # P1.18a; measured: ylabel(, noticks) ytick(25) draws the 25 tick).
        # WP-44 AX-15: the minor look before it, which a union axis
        # (_dash_tick_union) gives back to xmtick()'s positions.
        ax._dash_minor_look0 = {k: getattr(ax, k) for k in (
            "minor_tick_line_color", "minor_tick_line_width",
            "minor_tick_line_alpha", "minor_tick_line_dash")}
        ax.minor_tick_line_color = ax.major_tick_line_color
        ax.minor_tick_line_width = ax.major_tick_line_width
        ax.minor_tick_line_alpha = ax.major_tick_line_alpha
        ax.minor_tick_line_dash = ax.major_tick_line_dash
        _dash_tick_look(ax, spec, True, by_graph, option, ref_in)
        _dash_tick_line_look(ax, spec, True, option, ref_in)
        # The positions look like the major ticks: a union axis may draw
        # them as majors.
        ax._dash_xtick_plain = all(
            getattr(ax, "minor_" + k) == getattr(ax, "major_" + k)
            for k in ("tick_in", "tick_out", "tick_line_color",
                      "tick_line_width", "tick_line_alpha",
                      "tick_line_dash"))
    if spec.get("grid"):
        look = next((getattr(a, "_dash_scheme_look", None) for a in axes
                     if getattr(a, "_dash_scheme_look", None)), None) or {}
        for g in grids:
            _dash_tick_grid_look(g, look, grid_color)


def _dash_tick_grid_look(grid, look, grid_color=None):
    """The gridlines of a tick option -- xtick(, grid), xmtick(, grid) and
    their kin, drawn as *grid*'s minor gridlines -- in the scheme's
    ``gridstyle minor`` (WP-44 AX-6): the major grid's colour, width and
    pattern when it is ``major`` (every shipped scheme; measured:
    test/fixtures/tick_style_truth.json ``ax6_*``), else the
    ``minor_grid`` look.  *look* is the axis's ``_dash_scheme_look``;
    *grid_color* the caller's major grid colour when the look has none."""
    if look.get("tick_gridstyle", "major") == "major":
        keys = ("grid_color", "grid_width", "grid_dash")
        fallback = grid_color or "#e5e5e5"
    else:
        keys = ("minor_grid_color", "minor_grid_width", "minor_grid_dash")
        fallback = "#e5e5e5"
    grid.minor_grid_line_color = look.get(keys[0]) or fallback
    if keys[1] in look:
        grid.minor_grid_line_width = look[keys[1]]
    if look.get(keys[2]) is not None:
        grid.minor_grid_line_dash = list(look[keys[2]])


# ==== Minor ticks and minor labels (WP-31 D1) =============================

def _dash_note_major_between(spec):
    """twoway's note for ``##N`` on a major option, "##N ignored, only
    allowed for minor ticks" (measured: rc 0, the option's other parts
    drawn; test/fixtures/minor_tick_truth.json ``m_refusal``), once per
    token per render (WP-31 D1)."""
    tok = (spec or {}).get("between_ignored")
    if tok:
        _dash_warn_once(("between-major", tok),
                        f"dash: {tok} ignored, only allowed for minor ticks")


def _dash_minor_rule(majors, extra=()):
    """``(min, max, delta)`` of the major ticks *majors* when they are
    evenly spaced, the rule twoway's ``##N`` steps from
    (tickset_g.class suggest_between_ticks reads ``.mymajor.min``,
    ``.max`` and ``.delta``), else None (WP-31 D1).

    natscale's and an ``a(b)c`` label's majors are a rule; a %td axis's
    calendar ticks are uneven and so are none (measured:
    test/fixtures/minor_tick_truth.json ``m_date_between`` draws no minor
    tick).  When the ticks are uneven only because of values a label
    option added (*extra*, ``xlabel(#5 2500)``), the rule is read without
    them.  Fewer than two finite ticks give None."""
    def _ok(v):
        return (isinstance(v, (int, float)) and not isinstance(v, bool)
                and math.isfinite(float(v)))

    rule = _dash_js("dash_minor_rule",
                    [float(v) for v in (majors or ()) if _ok(v)],
                    [float(v) for v in (extra or ()) if _ok(v)])
    return None if rule is None else tuple(rule)


def _dash_axis_majors(ax):
    """The major ticks an axis draws now: its FixedTicker's (or its
    CustomJSTicker's ``base`` FixedTicker's), else ``[]``."""
    from bokeh.models import CustomJSTicker, FixedTicker
    t = getattr(ax, "ticker", None)
    if isinstance(t, CustomJSTicker):
        t = dict(t.args or {}).get("base")
    if isinstance(t, FixedTicker):
        return [float(v) for v in (t.ticks or ())]
    return []


def _dash_minor_text(ax, vs, spec=None, value_labels=None):
    """The texts twoway writes at minor positions *vs* of axis *ax*: the
    value label (with ``valuelabel``), else the position in the label
    option's ``format()`` or the axis's own writer's format (its
    formatter's ``fmt``, a date read back from epoch milliseconds through
    its ``kind``), else %9.0g (WP-31 D1, D-24.e).  The page's own
    ``dash_minor_text`` (ARCH-4 option B), one crossing for the positions,
    over what :func:`_dash_minor_text_spec` hands it; a list of texts."""
    vs = [float(v) for v in vs]
    if not vs:
        return []
    return [str(t) for t in _dash_js_map(
        "dash_minor_text", np.asarray(vs, dtype=float),
        _dash_minor_text_spec(ax, spec, value_labels))]


def _dash_minor_text_spec(ax, spec=None, value_labels=None):
    """What the page's ``dash_minor_text`` reads to write axis *ax*'s minor
    labels (the plan's ``minor.text``): the label option *spec*'s
    ``valuelabel`` and ``format()``; the axis writer's format, date kind,
    storage type and decimal mark (its formatter's args, the document's
    mark; a period when the axis has no writer of its own); and the value
    labels *value_labels* (``{code: text}``) as ``[code, text, exact]``
    pairs -- a code given as a number met exactly, then one given as the
    text Python writes a number in (``"%.15g"``, :func:`_fmt_num`) met at
    15 significant digits; a text no number writes is never met.  Numbers
    and texts only."""
    spec = spec or {}
    f = getattr(ax, "formatter", None)
    args = dict(getattr(f, "args", None) or {}) if f is not None else {}
    exact, near = [], []
    if spec.get("valuelabel"):
        for k, t in dict(value_labels or {}).items():
            if isinstance(k, (int, float, np.integer, np.floating)) \
                    and not isinstance(k, (bool, np.bool_)):
                if math.isfinite(float(k)):
                    exact.append([float(k), str(t), 1])
                continue
            try:
                x = float(k) if isinstance(k, str) else None
            except ValueError:
                x = None
            # (a position is a finite number: no other code meets one)
            if x is not None and math.isfinite(x) and _fmt_num(x) == k:
                near.append([x, str(t), 0])
    lfmt, afmt = spec.get("format"), args.get("fmt")
    storage, dp = args.get("storage"), args.get("dp", "period")
    return {"valuelabel": bool(spec.get("valuelabel")), "vl": exact + near,
            "lfmt": lfmt if isinstance(lfmt, str) else None,
            "afmt": afmt if isinstance(afmt, str) else None,
            "kind": str(args.get("kind") or ""),
            "storage": storage if isinstance(storage, str) and storage
            else None,
            "dp": dp if isinstance(dp, str) else "period"}


def _dash_axis_side_of(fig, ax):
    """The side list (``below``, ``above``, ``left``, ``right``) holding
    *ax*, or None."""
    for side in ("below", "left", "above", "right"):
        if any(a is ax for a in (getattr(fig, side, None) or ())):
            return side
    return None


def _dash_axis_innermost(fig, ax, side=None):
    """Is *ax* the first continuous axis of its side of *fig* -- the one
    whose labels sit on the frame's edge (WP-31 D1b)?  A side's list runs
    from the plot region outward; an axis on no side is innermost."""
    from bokeh.models.axes import ContinuousAxis
    side = side or _dash_axis_side_of(fig, ax)
    if side is None:
        return True
    on = [a for a in getattr(fig, side) if isinstance(a, ContinuousAxis)]
    return not on or on[0] is ax


def _dash_minor_pool_size(n_build, n_minor, count, margin):
    """The Labels a far-side or outer axis's ``##N`` pool holds (WP-31
    D1d): S35's ``2 * n_build + 2 * max(N - 1, 1) + 4`` for *n_build*
    labels at build, raised for a ``#count`` axis to the bound of twoway's
    rule over any scale it can take -- at most count + 1 majors (natscale's
    largest answer), N positions an interval and four more intervals, the
    span widened by its *margin* (:func:`_dash_margin_pair`) either side --
    and capped at the tick cap.  Pure arithmetic."""
    try:
        nm = max(int(n_minor), 1)
        nb = max(int(n_build), 0)
    except (TypeError, ValueError, OverflowError):
        return 4
    k = 2 * nb + 2 * max(nm - 1, 1) + 4
    try:
        c = int(count) if count is not None else None
    except (TypeError, ValueError, OverflowError):
        c = None
    if c is not None and c > 0:
        f = _dash_margin_pair(margin)
        pad = 0.0
        if f is not None and f[0] + f[1] < 0.9:
            pad = max(f[0], f[1], 0.0) / (1.0 - f[0] - f[1])
        k = max(k, math.ceil((min(c, _MAX_AXIS_TICKS) + 4) * nm
                             * (1.0 + 2.0 * pad)))
    return min(k, _MAX_AXIS_TICKS + 1)


def _dash_minor_label_model(fig, ax, which, axis_no, pos, texts, look,
                            size, color, angle, side, anchor=None):
    """The model of one axis's minor labels: one text renderer on a
    source of its own (``pos``, ``text``), named ``dash_minor_labels`` and
    tagged ``[which, axis_no]``, drawn outside the frame on the axis's
    side.  *anchor* is kept for its callers; the page reads the axis's
    stand-off itself.  Returns ``([renderer], source)``; the text is a
    canvas text, never HTML."""
    from bokeh.models import ColumnDataSource
    out_len = max(int(getattr(ax, "minor_tick_out", 0) or 0), 0)
    off = float(out_len) + float(look.get("tickgap", 0.0) or 0.0)
    deg = abs(math.degrees(angle)) % 180.0 if angle else 0.0
    if side in ("below", None):
        al, bl = ("center", "top") if deg == 0 else ("right", "middle")
    elif side == "above":
        al, bl = ("center", "bottom") if deg == 0 else ("left", "middle")
    elif side == "left":
        al, bl = (("right", "middle") if deg != 90 else ("center", "bottom"))
    else:
        al, bl = (("left", "middle") if deg != 90 else ("center", "top"))
    rname = {"x_range_name": getattr(ax, "x_range_name", "default")} \
        if which == "x" else {"y_range_name": getattr(ax, "y_range_name",
                                                      "default")}
    # Texts along the frame's edge, on any side, at the overlay level,
    # which BokehJS does not clip to the frame (a Label or LabelSet of the figure's centre it does, and painted none of them:
    # BUGS.md 11dec2026).  Along the axis a text stands at its position;
    # across it, at the frame's edge: the near or far end of the other
    # range, which the page writes when it lays the figure out and at
    # every pan, zoom and filter move, leaving out a text whose position
    # is outside the axis's range (_DASH_MINOR_EDGE_JS).  Until then the
    # place across is missing, so no scale reads it.  With *anchor* (an
    # axis outside another on its side) the page sets the texts off by
    # the room between the frame and that axis's own line as well.
    from bokeh.models import CDSView, CustomJSFilter, GlyphRenderer, Text
    src = ColumnDataSource({"pos": [float(p) for p in pos],
                            "text": [str(t) for t in texts]})
    far = side in ("above", "right")
    look_ = dict(text_align=al, text_baseline=bl, text_font_size=size,
                 text_color=color, angle=float(angle or 0.0))
    if which == "x":
        g = Text(x="pos", y=float("nan"), text="text",
                 y_offset=(-off if far else off), **look_)
    else:
        g = Text(y="pos", x=float("nan"), text="text",
                 x_offset=(off if far else -off), **look_)
    m = GlyphRenderer(
        data_source=src, glyph=g, level="overlay",
        view=CDSView(filter=CustomJSFilter(
            args={"axis": ax, "outer": anchor is not None,
                  "off": float(off), "deg": float(deg),
                  "side0": str(side or "below")},
            code=_DASH_MINOR_EDGE_JS)),
        name="dash_minor_labels", tags=[which, str(axis_no)], **rname)
    m.selection_glyph = m.nonselection_glyph = None
    m.hover_glyph = None
    fig.renderers.append(m)
    return [m], src


#: The page's part of an innermost axis's minor labels: the texts' place
#: across the axis is the frame's edge (the other range's start, or its
#: end on the far side), and a text is drawn while its position is in its
#: axis's range.
_DASH_MINOR_EDGE_JS = """\
const me = this;
const get = (d, k) => (d == null ? undefined
                       : (d instanceof Map ? d.get(k) : d[k]));
const find = (v) => {
    if (v == null) return null;
    if (v.renderer_views != null && v.model != null) {
        for (const rv of v.renderer_views.values()) {
            const vw = rv.model.view;
            if (vw != null && vw.filter === me)
                return [v.model, rv.model, v];
        }
    }
    for (const c of (v.child_views || [])) {
        const f = find(c);
        if (f != null) return f;
    }
    return null;
};
const idx = (typeof Bokeh !== "undefined" && Bokeh.index != null)
    ? Bokeh.index : {};
let hit = null;
for (const v of (idx instanceof Map ? idx.values() : Object.values(idx))) {
    hit = find(v);
    if (hit != null) break;
}
if (hit == null) {
    me._dash_mn_tries = (me._dash_mn_tries || 0) + 1;
    if (me._dash_mn_tries <= 100) setTimeout(() => me.change.emit(), 100);
    return null;
}
const fig = hit[0], r = hit[1];
const xr = r.x_range_name === "default" ? fig.x_range
    : get(fig.extra_x_ranges, r.x_range_name);
const yr = r.y_range_name === "default" ? fig.y_range
    : get(fig.extra_y_ranges, r.y_range_name);
const isx = r.glyph.x != null && r.glyph.x.field === "pos";
const along = isx ? xr : yr, across = isx ? yr : xr;
if (me._dash_mn_hooked == null) me._dash_mn_hooked = new Set();
for (const rg of [xr, yr]) {
    if (rg != null && !me._dash_mn_hooked.has(rg)) {
        me._dash_mn_hooked.add(rg);
        rg.change.connect(() => me.change.emit());
    }
}
if (axis.visible === false) {
    // an axis that is not drawn (a by() panel's, drawn once for its row)
    return new Array(source.get_length() ?? 0).fill(false);
}
// The axis's side as the page holds it (an axis moved to the other
// side after its labels were made is read where it stands).
let side = side0;
for (const sd of ["left", "right", "above", "below"]) {
    if ((fig[sd] || []).includes(axis)) { side = sd; break; }
}
const far = side === "above" || side === "right";
const anchor = axis;
let al, bl;
if (side === "below") [al, bl] = deg === 0 ? ["center", "top"] : ["right", "middle"];
else if (side === "above") [al, bl] = deg === 0 ? ["center", "bottom"] : ["left", "middle"];
else if (side === "left") [al, bl] = deg !== 90 ? ["right", "middle"] : ["center", "bottom"];
else [al, bl] = deg !== 90 ? ["left", "middle"] : ["center", "top"];
if (!(r.glyph.text_align != null && r.glyph.text_align.value === al))
    r.glyph.text_align = {value: al};
if (!(r.glyph.text_baseline != null && r.glyph.text_baseline.value === bl))
    r.glyph.text_baseline = {value: bl};
const edge = across == null ? NaN : Number(far ? across.end : across.start);
const cur = isx ? r.glyph.y : r.glyph.x;
if (Number.isFinite(edge) && !(cur != null && cur.value === edge)) {
    if (isx) r.glyph.y = {value: edge};
    else r.glyph.x = {value: edge};
}
if (anchor != null) {
    // The axis's line stands off the frame by the axes inside it on its
    // side (by nothing when it is the innermost).
    const pv = hit[2];
    const av = pv.renderer_views != null ? pv.renderer_views.get(anchor)
        : null;
    const ab = av != null ? (av.layout != null ? av.layout.bbox : av.bbox)
        : null;
    const fb = pv.frame != null ? pv.frame.bbox : null;
    let gap = NaN;
    if (ab != null && fb != null) {
        gap = side === "left" ? fb.left - ab.right
            : side === "right" ? ab.left - fb.right
            : side === "above" ? fb.top - ab.bottom : ab.top - fb.bottom;
    }
    if (!Number.isFinite(gap) || (ab.width <= 0 && ab.height <= 0)) {
        me._dash_mn_lay = (me._dash_mn_lay || 0) + 1;
        if (me._dash_mn_lay <= 100) setTimeout(() => me.change.emit(), 100);
    } else {
        const o = (side === "left" || side === "above") ? -(off + gap)
            : (off + gap);
        const k = isx ? "y_offset" : "x_offset";
        const c = r.glyph[k];
        if (!(c != null && Math.abs(c.value - o) < 0.25))
            r.glyph[k] = {value: o};
        if (me._dash_mn_lay_hook == null && pv.model != null
                && pv.model.properties != null
                && pv.model.properties.inner_width != null) {
            me._dash_mn_lay_hook = 1;
            pv.model.properties.inner_width.change.connect(
                () => me.change.emit());
            pv.model.properties.inner_height.change.connect(
                () => me.change.emit());
        }
    }
}
const a = along == null ? NaN : Number(along.start);
const b = along == null ? NaN : Number(along.end);
const ps = source.get_column("pos") || [];
const n = source.get_length() ?? 0;
const out = new Array(n);
const ok = Number.isFinite(a) && Number.isFinite(b);
const lo = Math.min(a, b), hi = Math.max(a, b), eps = (hi - lo) * 1e-9;
for (let i = 0; i < n; i++) {
    const x = Number(ps[i]);
    out[i] = !ok || !Number.isFinite(x) || !(x < lo - eps || x > hi + eps);
}
return out;
"""


def _dash_tick_union(ax, grids=()):
    """xtick() beside xmtick() or xmlabel() on *ax* as twoway draws them
    (WP-44 AX-15; measured: test/fixtures/tick_style_truth.json
    ``ax15_ticklens_x``/``_y``): the xtick() positions join the axis's
    major ticks (:data:`_DASH_TICK_UNION_JS`), unlabelled
    (:data:`_DASH_TICK_BLANK_JS`, the axis's formatter as ``base``, its
    args kept beside), and the minor slot holds the minor positions alone
    (:data:`_DASH_MTICK_OWN_JS`), at the minor length; the gridlines of
    *grids* stay where they were (:data:`_DASH_TICK_GRID_MAJOR_JS`).
    Only when the xtick() positions look like the major ticks (no
    tlength(), tposition(), tlcolor() or noticks of their own, and the
    major ticks drawn): False and nothing changed otherwise, the one minor
    slot then keeping the xtick() look."""
    from bokeh.models import CustomJSTicker, CustomJSTickFormatter
    t = ax.ticker
    f = getattr(ax, "formatter", None)
    if not (isinstance(t, CustomJSTicker) and getattr(
            ax, "_dash_xtick_plain", False) and f is not None
            and ax.major_tick_out):
        return False
    t.major_code = _DASH_TICK_UNION_JS
    t.minor_code = _DASH_MTICK_OWN_JS
    fargs = dict(getattr(f, "args", None) or {})
    ax.formatter = CustomJSTickFormatter(
        args=dict(fargs, base=f, ticker=t), code=_DASH_TICK_BLANK_JS)
    for g in grids or ():
        gt = CustomJSTicker(args={"t": t}, major_code=_DASH_TICK_GRID_MAJOR_JS,
                            minor_code=_DASH_TICK_GRID_MINOR_JS)
        cur = getattr(g, "ticker", None)
        if cur is None or cur is t:
            g.ticker = gt
        elif isinstance(cur, CustomJSTicker) and \
                dict(cur.args or {}).get("base") is t:
            cur.args = dict(cur.args, base=gt)
    ax._dash_tick_union = True
    return True


#: WP-31 D10c: the ticksetstyles of xmtick()/ymtick() style() that draw
#: the minor ticks as long as the majors (ticksetstyle-major_*_nolabel
#: .style: tickstyle major_nolabel; measured).
_DASH_MTICK_MAJOR_STYLES = frozenset(("major_horiz_nolabel",
                                      "major_vert_nolabel"))


def _dash_apply_minor_ticks(fig, axes, grids, which, axis_no, mtick_raw,
                            mlabel_raw, values=None, seen=None, key="", *,
                            date_kind=None, by_graph=False, ref_in=4.0,
                            value_labels=None, names=None, colours=None,
                            major_spec=None):
    """xmtick()/ymtick() and xmlabel()/ymlabel() (and their axis-2 keys) on
    the axes *axes* of *fig*, as twoway draws them (WP-31 D1, GAPS3 D1).

    Both options take the axis-label grammar (:func:`_dash_parse_axis_spec`
    with *minor*): a numlist or ``a(b)c``, ``minmax`` (the data's extremes
    in *values*), ``#N`` (natscale's N over the axis's data, placed once
    the layers are drawn and held, as xtick(#N) is) and the minor-only
    ``##N`` (N-1 between each pair of evenly spaced majors, placed by
    :func:`_dash_finish_minor_ticks` and after every filter move and
    zoom).  The marks are the axis's Bokeh minor ticks: its ticker becomes
    (or, beside an xtick(), stays) a ``CustomJSTicker`` whose minor code
    :data:`_DASH_MTICK_JS` returns the explicit positions (``mextra``) and
    the placed ones (the FixedTicker ``mfixed``).  Alone they are the
    scheme's ``gsize minortick`` long, in ``linewidth minortick``; beside
    an xtick() the one slot keeps the xtick's major length (D-24.a).
    Explicit positions widen the scale unless ``norescale`` (measured:
    ``xmtick(6000)`` runs the axis to 6000).  ``grid`` draws the minor
    grid in the scheme's ``minor_grid`` look.  xmlabel() writes each
    position's text -- its quoted text, else the axis's writer
    (:func:`_dash_minor_text`) -- in ``gsize minortick_label`` and ``color
    tick_label`` (:func:`_dash_minor_label_model`).  An ``axis(#)`` left in
    the text (an axis 3-9 copy, or a t option's axis 2, which no key
    routes) is named and not drawn; a label sub-option on a tick option is
    named, as xtick() names it.  *major_spec* is the axis's parsed label
    option, whose explicit uneven list leaves twoway's lone ``##N`` tick
    at 0 (measured ``m_between_uneven``)."""
    from bokeh.models import CustomJSTicker, FixedTicker
    from bokeh.models.tickers import ContinuousTicker
    tick_opt, lab_opt = names or (which + "mtick", which + "mlabel")
    specs = []
    major_look = False
    for role, raw, opt in (("tick", mtick_raw, tick_opt),
                           ("label", mlabel_raw, lab_opt)):
        text = str(raw or "")
        if not text.strip():
            continue
        sp = _dash_parse_axis_spec(text, minor=True)
        bad = list(sp.get("unsupported") or [])
        unrouted = [t for t in bad if _dash_subopt_name(t) == "axis"]
        if unrouted:
            _dash_report_suboptions(opt, unrouted, seen, key)
            continue
        if role == "tick":
            for _sub in ("format", "labsize", "angle", "labcolor", "labels",
                         "nolabels"):
                if _sub in sp.get("typed", {}):
                    bad.append(sp["typed"][_sub])
            # WP-31 D10c: style(major_horiz_nolabel|major_vert_nolabel),
            # the ticksetstyles style(stata7) gives: the minor ticks drawn
            # as long as the majors, unlabelled (measured: 39.97 against
            # 20.04 units for xmticks(##4)).
            _keep = []
            for _t in bad:
                _n, _arg = _t.split("(", 1)[0].strip(), ""
                if "(" in _t:
                    _arg = _t[_t.index("(") + 1:].rstrip(")").strip()
                if _n == "style" and _arg in _DASH_MTICK_MAJOR_STYLES:
                    major_look = True
                else:
                    _keep.append(_t)
            bad = _keep
            # WP-44 AX-8: style() is honoured now (its tickset read by
            # _dash_axis_styles_expand), so it is no longer in bad.
            _st = sp.get("typed", {}).get("style")
            if _st and "(" in _st and \
                    _dash_subopt_arg(_st) in _DASH_MTICK_MAJOR_STYLES:
                major_look = True
        # WP-44 AX-14: nogextend is drawn on a label option's own grid
        # only (Grid.cross_bounds); a minor grid shares its Grid with the
        # major one, so here it stays named.
        if "nogextend" in sp.get("typed", {}):
            bad.append(sp["typed"]["nogextend"])
        _dash_report_suboptions(opt, bad, seen, key)
        if date_kind:
            sp = _dash_date_axis_spec(sp, date_kind, opt)
        specs.append((role, opt, sp))
    if not specs:
        return
    mextra, rows, every = [], [], []
    tb = lb = 0
    lspec = None
    norescale = False
    for role, opt, sp in specs:
        mode = sp["mode"]
        pos = []
        if mode == "explicit" and sp["ticks"]:
            pos = [float(t) for t in sp["ticks"]]
        elif mode == "minmax" and values is not None:
            vv = pd.Series(_dash_float_values(values, coerce=True)).dropna()
            if len(vv):
                pos = [float(vv.min()), float(vv.max())]
        elif mode == "count" and sp.get("count"):
            every.append((role, int(sp["count"])))
        if sp.get("between"):
            if role == "tick":
                tb = int(sp["between"])
            else:
                lb = int(sp["between"])
        norescale = norescale or bool(sp.get("norescale"))
        mextra += pos
        if role == "label":
            lspec = sp
            if sp.get("show_labels") is not False or by_graph:
                labs = {}
                for k, v in (sp.get("labels") or {}).items():
                    try:
                        labs[float(k)] = v
                    except (TypeError, ValueError):
                        continue
                rows += [(p, labs.get(p)) for p in pos]
    # twoway's lone tick at 0 for ##N over majors that are an uneven list
    # (m_between_uneven: the scale widened to 0), on a numeric axis.
    # WP-31 D1c: an evenly spaced list typed as a list is no rule either
    # (m_between_even_list: twoway's lone tick at 0); a lone a(b)c reaches
    # here as typed (dash.ado keeps it) and is one.
    typed_list = bool(major_spec is not None
                      and major_spec.get("mode") == "explicit"
                      and not major_spec.get("add")
                      and not major_spec.get("rule"))
    for _a in axes:
        _a._dash_typed_list = typed_list
    if (tb or lb) and date_kind is None and major_spec is not None \
            and major_spec.get("mode") == "explicit" \
            and not major_spec.get("add") \
            and (typed_list or _dash_minor_rule(
                major_spec.get("ticks") or ()) is None):
        mextra.append(0.0)
        if lb and lspec is not None:
            rows.append((0.0, None))
    mextra = sorted(set(mextra))
    show_labels = lspec is not None and (lspec.get("show_labels")
                                         is not False or by_graph)
    for ax in axes:
        if not isinstance(ax.ticker, (ContinuousTicker, CustomJSTicker)):
            # A categorical axis has no position a number could name.
            continue
        # A log axis draws no position at or below 0.
        own = ([v for v in mextra if v > 0]
               if type(ax).__name__ == "LogAxis" else list(mextra))
        t = ax.ticker
        a = dict(t.args or {}) if isinstance(t, CustomJSTicker) else None
        shared = a is not None and ("extra" in a or "every" in a)
        mfixed = FixedTicker(ticks=[], minor_ticks=[])
        new = {"mextra": own, "mfixed": mfixed}
        if tb:
            new["between"] = int(tb)
        if a is not None and "base" in a:
            t.args = dict(a, **new)
            t.minor_code = _DASH_MTICK_JS
        else:
            ax.ticker = CustomJSTicker(args=dict(new, base=t),
                                       major_code=_DASH_TICK_MAJOR_JS,
                                       minor_code=_DASH_MTICK_JS)
        if not norescale:
            ax._dash_hull_tick_extra = list(
                getattr(ax, "_dash_hull_tick_extra", None) or []) + own
        look = getattr(ax, "_dash_scheme_look", None) or {}
        if shared and date_kind is None and not by_graph \
                and _dash_tick_union(ax, grids):
            shared = False
            for k, v in (getattr(ax, "_dash_minor_look0", None)
                         or {}).items():
                setattr(ax, k, v)
        if not shared:
            # The minor ticks' own look: gsize minortick long, linewidth
            # minortick wide, on the scheme's side, unless the option
            # gives its own (ticks/noticks, tlength(), tposition()).
            if "minor_line_width" in look:
                ax.minor_tick_line_width = look["minor_line_width"]
            for role, opt, sp in specs:
                _dash_tick_look(ax, sp, True, by_graph, opt, ref_in,
                                length_key="minor_length")
            if major_look:
                ax.minor_tick_in = ax.major_tick_in
                ax.minor_tick_out = ax.major_tick_out
        if any(sp.get("grid") for _r, _o, sp in specs):
            for g in grids or ():
                _dash_tick_grid_look(g, look)
        mn = {"tb": int(tb), "lb": int(lb), "fixed": mfixed, "src": None,
              "labels": [], "rows": [], "every": list(every),
              "lspec": lspec, "vlabels": value_labels, "which": which,
              "axis_no": int(axis_no), "look": None}
        if lspec is not None and show_labels:
            T = OptionTranslator
            size = look.get("minor_label_size") or "6pt"
            if lspec.get("labsize"):
                try:
                    size = T.css_pt(T.resolve_size(
                        str(lspec["labsize"]), "text",
                        T.css_to_pt(size) or T.size_medium_pt("text"),
                        ref_in))
                except (ValueError, TypeError):
                    _dash_style_note(f"{lab_opt}(labsize)", lspec["labsize"],
                                     "size", "medium")
                    size = T.css_pt(T.size_medium_pt("text"))
            color = look.get("minor_label_color") or "#000000"
            if lspec.get("labcolor") is not None:
                _hex, _alpha = T.parse_color_alpha(
                    lspec["labcolor"], f"{lab_opt}(labcolor)", base=color,
                    **(colours or {}))
                color = _hex or color
            if lspec.get("angle") is not None:
                angle = float(lspec["angle"])
                if lspec.get("angle_bad") is not None:
                    _dash_style_note(f"{lab_opt}(angle)", lspec["angle_bad"],
                                     "angle", "0 degrees")
            else:
                angle = math.radians(float(look.get("tick_angle", 0.0)
                                           or 0.0))
            _wr = iter(_dash_minor_text(
                ax, [p for p, t in rows if t is None], lspec, value_labels))
            texts = [t if t is not None else next(_wr) for p, t in rows]
            side = _dash_axis_side_of(fig, ax)
            # WP-31 D1b: an axis outside another on its side labels on its
            # own edge, not the frame's.
            anchor = None if _dash_axis_innermost(fig, ax, side) else ax
            models, src = _dash_minor_label_model(
                fig, ax, which, axis_no, [p for p, _t in rows], texts, look,
                size, color, angle, side, anchor=anchor)
            mn.update({"src": src, "labels": models,
                       "rows": list(zip([p for p, _t in rows], texts)),
                       "look": (look, size, color, angle, side),
                       "anchor": anchor})
        else:
            mn["lb"] = 0
        ax._dash_minor = mn


def _dash_finish_minor_ticks(fig):
    """Place every ``##N`` minor position of *fig*'s axes from the majors
    just placed and the finished scale -- the page's own
    ``dash_minor_positions`` (ARCH-4 option B) -- into the ticker's
    FixedTicker ``mfixed``, and rewrite the axis's minor labels: the
    explicit rows as built, then the between rows in the axis's writer
    (:func:`_dash_minor_text`).  The pool of far-side Labels and the minor
    code's switch are the build's own.  Run at the ends of
    :func:`_dash_finish_count_ticks` and :func:`_dash_common_count_ticks`
    -- at build and after every served filter move, in both modes; the
    saved page's twin is ``dash_minor_place`` in ``_DASH_AXIS_FINISH_JS``
    (WP-31 D1).  Labels drawn as one Label per position (an axis on the
    far side) are placed at build and held.  Idempotent."""
    from bokeh.models import CustomJSTicker
    for e in getattr(fig, "_dash_hull_axes", None) or ():
        ax = e["ax"]
        mn = getattr(ax, "_dash_minor", None)
        if not mn:
            continue
        t = ax.ticker
        if isinstance(t, CustomJSTicker) and "mfixed" in dict(t.args or {}) \
                and t.minor_code not in (_DASH_MTICK_JS, _DASH_MTICK_OWN_JS):
            # _dash_write_count_ticks set xtick(#N)'s code; the slot is
            # shared (D-24.a).
            t.minor_code = _DASH_MTICK_JS
        rows = list(mn.get("rows") or [])
        pl = []
        if mn["tb"] or mn["lb"]:
            sc = _dash_axis_scale(fig, e["letter"],
                                  e.get("name") or "default")
            lo, hi = sc if sc is not None else (None, None)
            # the page's own dash_minor_positions over the majors just placed
            kind = e.get("kind")
            _pt, pl, new = _dash_js("dash_minor_positions", {
                "kind": kind if isinstance(kind, str) else None,
                "extra": list(getattr(ax, "_dash_extra_ticks", None) or ()),
                "minor": {"tb": int(mn["tb"]), "lb": int(mn["lb"]),
                          "list": int(bool(getattr(ax, "_dash_typed_list",
                                                   False)))}},
                _dash_axis_majors(ax), lo, hi)
            fx = mn["fixed"]
            if [float(v) for v in (fx.ticks or ())] != new:
                fx.ticks = new
        src = mn.get("src")
        # the between rows' texts, the page's dash_minor_text in one call
        txts = (_dash_minor_text(ax, pl, mn["lspec"], mn["vlabels"])
                if pl and (src is not None or mn.get("look") is not None)
                else [])
        if src is not None:
            allr = rows + list(zip(pl, txts))
            data = {"pos": [float(p) for p, _t in allr],
                    "text": [str(t) for _p, t in allr]}
            cur = dict(src.data)
            if [float(v) for v in cur.get("pos", [])] != data["pos"] \
                    or list(cur.get("text", [])) != data["text"]:
                src.data = data


def _dash_date_axis_spec(spec, kind, option):
    """A parsed xlabel()/xtick() spec with its positions read as dates.

    On a date axis a number is a value of the variable in its unit
    (*kind*), as twoway reads ``xlabel(14977 14979)`` -- 02jan2001 and
    04jan2001 -- where dash ticked 1970-01-01 at 14.977 seconds.  The
    positions and the keys of any text labels become epoch milliseconds,
    the axis's own unit; a position that is no date is named and dropped.
    """
    ticks = list(spec.get("ticks") or [])
    labels = dict(spec.get("labels") or {})
    if not ticks and not labels:
        return spec
    pos = _dash_axis_positions(ticks, kind)
    _dash_note_not_dates(option, [_fmt_num(t) for t, p in zip(ticks, pos)
                                  if p is None], kind)
    lab_keys = list(labels)
    lab_pos = _dash_axis_positions(lab_keys, kind)
    out = dict(spec)
    out["ticks"] = [p for p in pos if p is not None]
    out["labels"] = {str(float(p)): labels[k]
                     for k, p in zip(lab_keys, lab_pos) if p is not None}
    return out


def _dash_apply_axis_options(fig, graph_opts, xvar, yvar, frame,
                             numeric_formats, seen=None, key="",
                             grid_color=None, value_labels=None,
                             value_label_names=None, fmt_cache=None,
                             plots=None, date_vars=None, formats=None):
    """xlabel()/ylabel(), then xtick()/ytick() beside them, on the figure's
    own axes -- not a yaxis(2)/xaxis(2) axis, which ylabel2()/xlabel2()
    label; the sub-options the grammar does not honour are named.
    *grid_color* is the scheme's grid colour for an explicit ``grid``; both
    modes pass their scheme's.  *value_labels*/*value_label_names* are the
    dataset's, for ``valuelabel`` (G16, WP-28 S14): x options map through
    *xvar*'s set, y options through *yvar*'s (the first y variable's, as
    twoway does).

    With *plots* (both renderers pass them; WP-30 P1.5) every axis is
    written in the format twoway labels it with
    (:func:`_dash_axis_tick_formats`), with or without ``xlabel()``; a
    date axis keeps its date writer unless a layer's ``xvarformat()``/
    ``yvarformat()`` or a ``format()`` names one.  Without them (a direct
    caller) the variable's own format is the fallback, as before.

    On an axis with no date kind (WP-30 P1.23a, D-35e/D-35i) a date
    variable's column is read in its Stata units, so ``minmax`` ticks Stata
    values, and with *formats* an axis no format names is labelled in its
    first layer's date format (:func:`_dash_axis_unit_format`).

    WP-44 MS-12: first, a lone second axis's own look
    (:func:`_dash_lone_axis_look`), before ``grid`` is read."""
    _dash_lone_axis_look(fig, graph_opts)
    cols = getattr(frame, "columns", [])
    fmts = (None if plots is None else
            _dash_axis_tick_formats(plots, numeric_formats or {},
                                    date_vars or {}))
    # WP-30 P1.18a: under by() twoway draws off, nolabels, noticks and
    # titlegap() as if absent (M6); colours read in the scheme's context.
    by_graph = bool(str(graph_opts.get("by", "") or "").strip())
    colours = getattr(fig, "_dash_scheme_colours", None)
    ref_in = OptionTranslator.size_ref_of(fig)
    # WP-31 D7: the gap between an axis's labels and its title is the
    # scheme's gsize axis_title_gap (s2color minuscule, 1 pt), before any
    # titlegap() reads it.
    _gap = getattr(getattr(fig, "_dash_scheme", None) or
                   SchemeParser.fallback(), "axis_title_gap_px", None)
    if isinstance(_gap, (int, float)) and math.isfinite(_gap):
        for _axes, _ra in ((fig.xaxis, "x_range_name"),
                           (fig.yaxis, "y_range_name")):
            for _a in _dash_primary_axes(_axes, _ra):
                _a.axis_label_standoff = int(round(_gap))
    for ax_key, tick_key, axes, grids, var, rattr in (
            ("xlabel", "xtick", fig.xaxis, fig.xgrid, xvar, "x_range_name"),
            ("ylabel", "ytick", fig.yaxis, fig.ygrid, yvar, "y_range_name")):
        axis_obj = _dash_primary_axes(axes, rattr)
        grid_obj = _dash_primary_axes(grids, rattr)
        col = frame[var] if var and var in cols else None
        kind = _dash_axis_date_kind(fig, ax_key[0])
        _vk = (date_vars or {}).get(var)
        if not kind and col is not None and _vk in _STATA_DATE_KINDS:
            # A date on a mixed axis is drawn in its Stata units.
            col = pd.Series(_dash_date_units(col, _vk))
        if plots is not None and re.match(
                r"\s*minmax\b", str(graph_opts.get(ax_key, "") or "")
                + " " + str(graph_opts.get(tick_key, "") or ""), re.I) \
                or plots is not None and re.match(
                    r"\s*minmax\b", str(graph_opts.get(tick_key, "")
                                         or ""), re.I):
            # WP-31 D6: minmax over every layer on the axis (measured:
            # test/fixtures/axis_look_truth.json minmax_two).
            _lv = _dash_axis_layer_values(
                frame, [p for p in plots
                        if str((p.get("options") or {}).get(
                            ax_key[0] + "axis", "1")).strip() in ("", "1")],
                ax_key[0], None if kind else date_vars)
            if _lv is not None and len(_lv):
                col = _lv
        vlabels = _dash_value_labels_for(var, value_labels, value_label_names)
        raw = graph_opts.get(ax_key, "")
        if fmts is None:
            fb = (numeric_formats or {}).get(var, "")
        else:
            fb, by_opt = fmts[ax_key[0]]
            if kind and not by_opt:
                fb = ""
            elif not kind and not fb and not by_opt and formats is not None:
                fb = _dash_axis_unit_format(plots, ax_key[0], date_vars,
                                            formats)
            fb = _dash_varformat_writable(fb, by_opt, ax_key[0])
            if not kind and not by_opt \
                    and _stata_date_kind(fb) in _DASH_TS_UNITS:
                # WP-30 P1.3b (D-44c): a date beside a number, in Stata
                # units, is ticked on the date's calendar.
                fig._dash_unit_kind = {
                    **(getattr(fig, "_dash_unit_kind", None) or {}),
                    ax_key[0]: "su:" + _stata_date_kind(fb)}
        spec = _dash_parse_axis_spec(raw) if raw else None
        _dash_note_major_between(spec)
        # WP-30 P1.18b: an add spec draws the default ticks too.
        if (spec is None or spec.get("mode") == "default"
                or spec.get("add")) \
                and (kind in (None, "tc", "tC") or kind in _DASH_TS_UNITS):
            # WP-30 P1.3a: no label rule -- twoway's #N for the scheme's
            # tick count (numticks_g), placed by natscale over every drawn
            # layer once they are drawn (_dash_finish_count_ticks); no
            # minor ticks.  A %td-%ty axis takes _tsnatscale's #N as dash
            # models it (WP-30 P1.3b).
            from bokeh.models.axes import ContinuousAxis as _CA
            _n = (getattr(fig, "_dash_numticks", None) or {}).get(
                ax_key[0], 5)
            for _a in axis_obj:
                if isinstance(_a, _CA):
                    _a.ticker = _dash_default_ticker(_n)
        if raw:
            _dash_report_suboptions(ax_key, spec.get("unsupported", []),
                                    seen, key)
            if kind:
                spec = _dash_date_axis_spec(spec, kind, ax_key)
            _dash_apply_axis_spec(axis_obj, grid_obj, spec,
                                  col, fb,
                                  grid_color, vlabels, fmt_cache=fmt_cache,
                                  ref_in=ref_in,
                                  date_kind=kind, option=ax_key,
                                  by_graph=by_graph, colours=colours,
                                  numticks=(getattr(fig, "_dash_numticks",
                                                    None) or {}).get(
                                      ax_key[0], 5))
        elif fb and fmts is not None:
            _dash_apply_axis_spec(axis_obj, grid_obj,
                                  _dash_parse_axis_spec(""), col, fb,
                                  grid_color, vlabels, fmt_cache=fmt_cache,
                                  ref_in=OptionTranslator.size_ref_of(fig),
                                  date_kind=kind, option=ax_key)
        traw = graph_opts.get(tick_key, "")
        if traw:
            _dash_apply_tick_option(axis_obj, grid_obj, traw, tick_key, col,
                                    seen, key, grid_color, date_kind=kind,
                                    by_graph=by_graph, ref_in=ref_in)
        # WP-31 D1: xmtick()/xmlabel() (tmtick()/tmlabel() fold onto them)
        # after the label and tick options, so they join that ticker.
        mt = str(graph_opts.get(ax_key[0] + "mtick", "") or "")
        ml = str(graph_opts.get(ax_key[0] + "mlabel", "") or "")
        if not ml.strip():
            # The scheme's `numticks_g horizontal_minor' / `vertical_minor'
            # (WP-32, measured 18oct2026: a count of 4 draws as xmlabel(#4),
            # labelled, and xmlabel() replaces it): s2color's 0 draws none.
            _nm = (getattr(getattr(fig, "_dash_scheme", None) or
                           SchemeParser.fallback(), "numticks_minor", None)
                   or {}).get(ax_key[0])
            if isinstance(_nm, int) and not isinstance(_nm, bool) \
                    and _nm > 0:
                ml = f"#{_nm}"
        if mt.strip() or ml.strip():
            _dash_apply_minor_ticks(fig, axis_obj, grid_obj, ax_key[0], 1,
                                    mt, ml, col, seen, key, date_kind=kind,
                                    by_graph=by_graph, ref_in=ref_in,
                                    value_labels=vlabels, colours=colours,
                                    major_spec=spec)
    # The scale look, after the labels and ticks; the sub-option note was
    # printed where the figure was made (_dash_scale_spec), so it is read
    # here without one.  A list copy: alt edits the side lists.
    for opt, axes, rattr in (("xscale", fig.xaxis, "x_range_name"),
                             ("yscale", fig.yaxis, "y_range_name")):
        sraw = str(graph_opts.get(opt, "") or "")
        if not sraw.strip():
            continue
        look = _dash_scale_look(sraw)
        for _a in list(_dash_primary_axes(axes, rattr)):
            _dash_apply_scale_look(fig, _a, look, opt, 1, by_graph, ref_in,
                                   colours)
    # WP-31 D6: alternate's second label row, once the axis is final.
    for ax_key, axes, rattr in (("xlabel", fig.xaxis, "x_range_name"),
                                ("ylabel", fig.yaxis, "y_range_name")):
        raw = str(graph_opts.get(ax_key, "") or "")
        if raw.strip() and "alt" in raw:
            _dash_alt_axes(fig, list(_dash_primary_axes(axes, rattr)),
                           _dash_parse_axis_spec(raw), ref_in, ax_key)
        # WP-44 AX-8: labelminlen(), on the axis's final formatter.
        if raw.strip() and "labelminlen" in raw:
            _dash_label_minlen(fig, list(_dash_primary_axes(axes, rattr)),
                               _dash_parse_axis_spec(raw))
    # WP-44 AX-13: every axis title's look, once every axis is on its
    # final side in both modes.
    _dash_axis_title_look(fig, graph_opts, getattr(fig, "_dash_scheme", None),
                          seen, key)


#: WP-31 D6: alternate's label formatter.  Constant text: the parity and
#: the axis's own formatter travel in ``args``; formatting the whole tick
#: list keeps the base formatter's precision choice.
_DASH_ALT_LABEL_JS = (
    "if ((index % 2) !== parity) return \"\";\n"
    "const out = base.doFormat(ticks, {loc: 0});\n"
    "return (out && out.length > index) ? out[index] : \"\";")

#: WP-44 AX-8: labelminlen()'s label formatter.  twoway gives a y axis's
#: label column room for at least n characters (measured:
#: test/fixtures/tick_style_truth.json ``ax8_minlen_y``, 0.567 of the font
#: size a character), so each label shorter than n is padded with figure
#: spaces (U+2007, a digit's width) on the side away from its tick.
#: Constant text: the axis's own formatter, n and the side travel in
#: ``args``.
_DASH_LABEL_MINLEN_JS = (
    "const out = base.doFormat(ticks, {loc: 0});\n"
    "const s = (out && out.length > index) ? String(out[index]) : "
    "String(tick);\n"
    "const k = Math.max(0, Math.min(255, n | 0) - s.length);\n"
    "if (!k) return s;\n"
    "const pad = \"\\u2007\".repeat(k);\n"
    "return side === \"end\" ? s + pad : pad + s;")


def _dash_label_minlen(fig, axis_obj, spec):
    """``labelminlen(n)`` of a label option as twoway draws it (WP-44 AX-8;
    measured: test/fixtures/tick_style_truth.json ``ax8_minlen_*``): a y
    axis's label column is at least n characters wide -- its formatter is
    wrapped by :data:`_DASH_LABEL_MINLEN_JS`, padding at the start on a
    left axis and at the end on a right one -- and an x axis is unchanged
    (twoway's x labels keep their place).  Returns the axes wrapped."""
    n = (spec or {}).get("minlen")
    if not n:
        return []
    from bokeh.models import CustomJSTickFormatter
    made = []
    for ax in list(axis_obj if isinstance(axis_obj, list) else [axis_obj]):
        side = next((sd for sd in ("left", "right")
                     if any(a is ax for a in getattr(fig, sd))), None)
        if side is None or ax.formatter is None:
            continue
        ax.formatter = CustomJSTickFormatter(
            args={"base": ax.formatter, "n": int(n),
                  "side": "start" if side == "left" else "end"},
            code=_DASH_LABEL_MINLEN_JS)
        made.append(ax)
    return made
_DASH_ALT_LABEL_PROPS = (
    "major_label_text_font_size", "major_label_text_color",
    "major_label_text_alpha", "major_label_text_font",
    "major_label_text_font_style", "major_label_orientation",
    "major_label_text_align", "major_label_text_baseline",
    "major_label_overrides")


def _dash_alt_axes(fig, axis_obj, spec, ref_in=4.0, option="label"):
    """``alternate`` (and ``altgap()``) of a label option as twoway draws
    it (WP-31 D6, D-33.a): the labels alternate between two rows, the
    first label on the row nearest the axis (measured:
    test/fixtures/axis_look_truth.json ``alt_default``).  Bokeh draws one
    label row per axis, so each axis of *axis_obj* keeps its ticker and
    shows the even-indexed labels, and a twin axis tagged
    ``dash_alt_axis``, laid out outside it on the same side with no line
    and no ticks, shows the odd ones; the axis title moves to the twin, so
    it stays outside both rows.  The second row sits one label height
    further out plus ``altgap()`` (twoway: 100 units for a 10 pt font,
    plus 140 for altgap(large)): the twin's panel begins where the first
    axis's labels end, so its standoff is the altgap() in px.  Returns
    the twins made."""
    if not spec or not spec.get("alternate"):
        return []
    from bokeh.models import CustomJSTickFormatter, LinearAxis
    T = OptionTranslator
    gap = 0.0
    if spec.get("altgap") is not None:
        try:
            gap = T.resolve_size(str(spec["altgap"]), "gap", 0.0,
                                 ref_in) * T.PX_PER_PT
        except (ValueError, TypeError):
            _dash_style_note(f"{option}(altgap)", spec["altgap"], "size",
                             "zero")
            gap = 0.0
    made = []
    for ax in list(axis_obj if isinstance(axis_obj, list) else [axis_obj]):
        if "dash_alt_axis" in (getattr(ax, "tags", None) or ()):
            continue
        side = next((sd for sd in ("below", "above", "left", "right")
                     if any(a is ax for a in getattr(fig, sd))), None)
        if side is None:
            continue
        base = ax.formatter
        ax.formatter = CustomJSTickFormatter(
            args={"parity": 0, "base": base}, code=_DASH_ALT_LABEL_JS)
        twin = LinearAxis(
            ticker=ax.ticker, axis_line_color=None,
            major_tick_in=0, major_tick_out=0, minor_tick_in=0,
            minor_tick_out=0,
            major_label_standoff=int(round(max(-100.0, min(100.0, gap)))),
            formatter=CustomJSTickFormatter(
                args={"parity": 1, "base": base}, code=_DASH_ALT_LABEL_JS),
            tags=["dash_alt_axis"])
        for prop in _DASH_ALT_LABEL_PROPS + _DASH_ALT_TITLE_PROPS:
            setattr(twin, prop, getattr(ax, prop))
        for attr in ("x_range_name", "y_range_name"):
            setattr(twin, attr, getattr(ax, attr))
        # The title's sub-options travel with the title (WP-44 AX-13).
        for a in ("_dash_title_opts", "_dash_title_option"):
            setattr(twin, a, getattr(ax, a, None))
        ax.axis_label = None
        ax.axis_label_standoff = 0
        # The twin goes directly outside its axis (a second axis on the
        # side stays outermost).
        cur = list(getattr(fig, side))
        at = next(i for i, a in enumerate(cur) if a is ax)
        setattr(fig, side, cur[:at + 1] + [twin] + cur[at + 1:])
        made.append(twin)
    return made


def _dash_axis_layer_values(frame, plots, letter, date_vars=None):
    """Every value the graph's layers draw on axis *letter* -- each layer's
    coordinate columns, the range types' two bounds and a multi-y layer's
    y list -- as one float Series, a date in its Stata units (WP-31 D6,
    D-33.d): ``minmax`` labels the extremes over every layer, as twoway
    does (measured: test/fixtures/axis_look_truth.json ``minmax_two``).
    None when no layer names a column of *frame*."""
    cols = getattr(frame, "columns", [])
    out = []
    for p in plots or ():
        if not isinstance(p, dict):
            continue
        names = []
        for k in _DASH_AXIS_VAR_KEYS.get(letter, ()):
            v = p.get(k)
            if isinstance(v, (list, tuple)):
                names += [str(x) for x in v]
            elif v:
                names.append(str(v))
        if letter == "y" and p.get("type") in ("histogram", "kdensity"):
            names = [n for n in names if n != p.get("var")]
        for v in names:
            if v not in cols:
                continue
            k = (date_vars or {}).get(v)
            if k in _STATA_DATE_KINDS:
                col = _dash_date_units(frame[v], k)
            else:
                col = _dash_float_values(frame[v], coerce=True)
            out.append(pd.Series(col, dtype="float64"))
    if not out:
        return None
    return pd.concat(out, ignore_index=True).dropna()


def _dash_extra_date_axes(plots, date_vars, formats, start=2):
    """``{name: (variable, format, kind)}`` for every axis *start*..9 of x
    and y whose layers are dates of one kind (WP-31 C10e): the rule of
    :func:`_dash_figure_date_kind` for each axis number, the variable
    :func:`_dash_axis_vars` names for it and its display format (the
    kind's default when it has none).  Both renderers pass it to
    :func:`_dash_add_secondary_axes` as ``date_axes``."""
    out = {}
    if not date_vars:
        return out
    for n in range(int(start), 10):
        xa, ya = _dash_axis_vars(plots, axis_no=n)
        for letter, key, v in (("x", "xvar", xa), ("y", "yvar", ya)):
            k = _dash_figure_date_kind(plots, key, v, date_vars, n)
            if k:
                out[f"{letter}{n}"] = (v, _dash_date_fmt(
                    (formats or {}).get(v), k), k)
    return out


def _dash_add_secondary_axes(fig, plots, graph_opts, frame, seen=None,
                             key="", var_labels=None, scheme=None,
                             date_axes=None, fmt_cache=None):
    """Build ``extra_y_ranges['y2']`` .. ``['y9']`` / ``extra_x_ranges`` alike
    and their axes.

    A layer with yaxis(2) or xaxis(2) asks for a second axis whose range is
    computed from the rows the graph draws.  The generated app had no
    second axis at all, so the layer was served on the primary range.

    The range made here is a first estimate from the frame; the axis's
    ticks and its final extent are set by ``_dash_finish_secondary_axes``
    once every layer is drawn, because the drawn values are what it must
    span -- a histogram's densities, a range plot's two boundaries, a
    function's curve -- and only the drawn layers have them.

    ``{n}title2`` is read through ``_dash_textbox`` (WP-28 B7), the same
    reader every other text option uses: lines joined with the quotes off,
    the rest of a sub-option list named once.  ``size()``/``color()`` are
    applied HERE, inside this function, to the same two axis-label text
    properties ``_dash_style_axis_titles`` sets on the primary axes --
    never in ``_dash_style_axis_titles`` itself, because the saved
    renderer adds this axis AFTER that call and the served template
    BEFORE it (WP-28 Notes "Renderer order"); styling the axis where it is
    built is what makes that order not matter.

    The axis is titled by default as twoway titles it (WP-29 P0.4): by
    ``_dash_axis_default_titles`` over that axis's own series (twoway's
    first-equals-last rule, WP-30 P1.16).  Sub-options alone style that
    default (``ytitle(, axis(2) size(large))``, b1), ``suffix`` adds to it
    (r13) and a typed ``""`` removes it (r12).  Under ``by()`` twoway draws
    no axis-2 title (r7), so there is no default there.  *scheme* styles
    the axis as it is built (``SchemeParser.apply_to_axis``), before its
    own size()/color(); it is never copied from the primary axis, which
    the saved renderer has styled by now and the served app has not.

    *date_axes* maps ``"y2"``/``"x2"`` to ``(var, fmt)`` for a second axis
    marked with a date kind: it is a DatetimeAxis labelled in *fmt*
    (WP-30 P1.23a), unless a ``log`` is asked of it: then it is a numeric
    log axis in the variable's units, its mark removed
    (:func:`_dash_unmark_date_axis`, WP-44 AX-18).

    Axes 3-9 (WP-31 C10c) are built the same way, as ``y3``..``y9`` and
    ``x3``..``x9``: their title and scale are read from the graph's
    ``axisn`` object (:func:`_dash_axisn_value`), and each axis is placed
    as twoway places it among the axes of its letter
    (:func:`_dash_axis_side_default`; three or more stacked on the first
    side, 1 innermost).  Axes a layer ties (``yaxis(2 3)``) share one
    range object, the lowest's, and an axis tied to axis 1 reads the
    figure's own range (:func:`_dash_axis_groups`).  The names made are
    kept as ``fig._dash_extra_axes``.

    Returns ``(has_y2, has_x2)``.
    """
    from bokeh.models import DatetimeAxis, LinearAxis, LogAxis, Range1d
    has = {}
    made = []
    # WP-31 C10e: the date kind of each axis 3-9 (a third member of its
    # date_axes record), for _dash_axis_date_kind and every reader of it.
    fig._dash_date_kinds_n = {
        nm: rec[2] for nm, rec in (date_axes or {}).items()
        if isinstance(rec, tuple) and len(rec) > 2 and nm[1:] not in ("", "2")}
    for axis_key, var_key, rng_attr, n, kw, main_attr in (
            ("yaxis", "yvar", "extra_y_ranges", "y", "y_range_name",
             "y_range"),
            ("xaxis", "xvar", "extra_x_ranges", "x", "x_range_name",
             "x_range")):
        # Every axis 2-9 a layer names, each on the range of its group
        # (WP-31 C10c): a layer naming several axes ties them into one
        # scale, axis 1's own range when 1 is among them (WP-31 C10b).
        groups = _dash_axis_groups(plots, n)
        used = [k for k in groups if k >= 2]
        has[n + "2"] = 2 in used
        used_all = sorted(set(groups) | {1})
        for num in used:
            name = f"{n}{num}"
            rep = groups[num]
            if rep == 1:
                # Tied to axis 1: the same object, so every re-finish,
                # zoom and filter move of it is this axis's too, in both
                # modes.
                getattr(fig, rng_attr)[name] = getattr(fig, main_attr)
            elif rep != num:
                getattr(fig, rng_attr)[name] = getattr(fig, rng_attr)[
                    f"{n}{rep}"]
            else:
                members = [k for k in used if groups[k] == rep]
                spans = [_compute_secondary_range(frame, plots, axis_key,
                                                  var_key, k)
                         for k in members]
                lo = min(sp[0] for sp in spans)
                hi = max(sp[1] for sp in spans)
                getattr(fig, rng_attr)[name] = Range1d(lo, hi)
            made.append(name)
            opt2 = f"{n}title2" if num == 2 else f"{n}title(axis({num}))"
            toks = _dash_by_tokens(
                _dash_axisn_value(graph_opts, n, num, "scale"))
            is_log = "log" in [_dash_subopt_name(t) for t in toks]
            if str(graph_opts.get("by", "") or "").strip():
                dflt = ""
            else:
                dflt = _dash_axis_default_titles(
                    plots, var_labels, yaxis=num if n == "y" else 1,
                    xaxis=num if n == "x" else 1)[0 if n == "x" else 1]
            raw_title = (graph_opts.get(f"{n}title2", "") if num == 2
                         else _dash_axisn_value(graph_opts, n, num, "title"))
            text, opts = _dash_textbox_or_default(raw_title, opt2, dflt,
                                                  seen, key)
            dated = (date_axes or {}).get(name)
            if dated and is_log:
                # WP-44 AX-18: a log date axis is a numeric log axis in
                # the variable's units, labelled with its dates.
                dated = None
                _dash_unmark_date_axis(fig, name)
            if dated:
                ax = DatetimeAxis(**{kw: name}, axis_label=text)
            else:
                ax = (LogAxis if is_log else LinearAxis)(
                    **{kw: name}, axis_label=text)
            if scheme is not None:
                # The axis's own style (axisstyle *_nogrid) and side:
                # under economist axis 1 of y is on the right, so axis 2
                # is on the left with its line and ticks (WP-30 P1.2a,
                # measured in twoway: y2 labels left of the plot, ticks
                # 1.388 units); three or more are stacked on the first
                # side (WP-31 C10c).
                scheme.apply_to_axis(ax, n, 2)
                side = scheme.axis_side(n, num, used_all)
            else:
                side = _dash_axis_side_default(n, num, used_all)
            # S3 batch 10: the title stands off the labels by the scheme's
            # axis_title_gap, as axis 1's does (_dash_axis_labels), before
            # any titlegap() of its own (measured, width_room_truth.json
            # Y2 and X2: twoway's second axis's room is its first's; with
            # Bokeh's 5 px it was 4 px more at the reference width and
            # 10 px at a 1200 px window).
            _gap = getattr(scheme if scheme is not None else (
                getattr(fig, "_dash_scheme", None)
                or SchemeParser.fallback()), "axis_title_gap_px", None)
            if isinstance(_gap, (int, float)) and math.isfinite(_gap):
                ax.axis_label_standoff = int(round(_gap))
            if dated:
                ax.formatter = _dash_date_axis_formatter(
                    dated[1] or _dash_date_fmt(
                        "", _dash_axis_date_kind(fig, name)),
                    "", fmt_cache)
            px = _textbox_size(
                opts, ax.axis_label_text_font_size,
                (getattr(scheme, "size_ref_in", 4.0) if scheme is not None
                 else OptionTranslator.size_ref_of(fig)), f"{opt2}(size)"
                if num == 2 else f"{n}title(size)")
            if px is not None:
                ax.axis_label_text_font_size = px
            # D80 batch 14: on the key the title's box reads it under
            # (_dash_axis_title_look's option, opt2).
            _dash_textbox_colour_notes(
                opt2, opts, getattr(fig, "_dash_scheme_colours", None))
            colour, alpha = _textbox_color(
                opts, None, base=ax.axis_label_text_color,
                colours=getattr(fig, "_dash_scheme_colours", None),
                with_alpha=True, option=f"{opt2}(color)")
            if colour is not None:
                ax.axis_label_text_color = colour
            if alpha is not None:
                ax.axis_label_text_alpha = alpha
            # The rest of the title's sub-options, for _dash_axis_title_look
            # (WP-44 AX-13; Python attributes, never serialised).
            ax._dash_title_opts = dict(opts or {})
            ax._dash_title_option = opt2
            fig.add_layout(ax, side)
    # Every extra axis made, for a caller that needs more than the two
    # flags (WP-31 C10c; a Python attribute, never serialised).
    fig._dash_extra_axes = made
    return has["y2"], has["x2"]


#: A glyph's coordinates along each axis, by property name.
_DASH_Y_COORDS = ("y", "y0", "y1", "y2", "top", "bottom")
#: x2 is a turned area's (HArea's) second edge (WP-30 P1.9a).
_DASH_X_COORDS = ("x", "x0", "x1", "x2", "left", "right")
#: The range types a layer drawn as a yx type keeps as ``recast_from``
#: (WP-46 RH-1, D-46-01.b): twoway turns such a layer under
#: ``horizontal`` only when the target is line, scatter or connected; a
#: bar, area, spike, dropline or dot target is drawn upright
#: (twoway_y2xview_parse.class log_edits sets bar_drop_to after the yx
#: view's own; horizontal_truth.json draw.RH1-*).
_DASH_RANGE_RECAST_SOURCES = (
    # BEGIN table _DASH_RANGE_RECAST_SOURCES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "rarea", "rbar", "rspike", "rcap", "rline", "rconnected", "rcapsym",
    "rscatter", "tsrline",
    # END table _DASH_RANGE_RECAST_SOURCES
)
#: The yx targets of such a layer, and those of them twoway turns.
_DASH_RANGE_RECAST_YX = (
    # BEGIN table _DASH_RANGE_RECAST_YX (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "scatter", "line", "connected", "area", "bar", "spike", "dropline", "dot",
    # END table _DASH_RANGE_RECAST_YX
)
_DASH_RANGE_RECAST_TURNED = (
    # BEGIN table _DASH_RANGE_RECAST_TURNED (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "line", "scatter", "connected",
    # END table _DASH_RANGE_RECAST_TURNED
)


def _dash_role_letter(plot, letter):
    """The data role physical axis *letter* shows for *plot*: the other
    letter for a horizontal layer, *letter* otherwise; any other letter
    unchanged (WP-30 P1.9a, D-49b).  Every reader of a layer's axis
    variables calls it once.  A lying graph family (hbar) is such a
    layer: its value axis is x and takes the y variable's format (WP-52:
    Stata writes hbar's ticks "2,000" under price's %8.0gc)."""
    if letter not in ("x", "y"):
        return letter
    lying = isinstance(plot, dict) and (getattr(
        GlyphMapper, "_SHAPE_ROWS", {}).get(
            str(plot.get("type", "")).lower()) or {}).get("orient") == "h"
    if lying or _dash_is_horizontal(plot):
        return "y" if letter == "x" else "x"
    return letter


#: The xscale()/yscale() look sub-options dash draws (WP-30 P1.18a).
# WP-31 D7: drawn (outergap, noextend, lstyle) or, as measured, the
# plain graph in twoway too (extend, fextend, fill).
_DASH_SCALE_LOOK_SUBOPTS = frozenset({
    # BEGIN table _DASH_SCALE_LOOK_SUBOPTS (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "off", "on", "noline", "line", "lcolor", "lwidth", "lpattern", "alternate",
    "titlegap", "outergap", "noextend", "extend", "nofextend", "fextend",
    "lstyle", "fillspace", "nofillspace",
    # END table _DASH_SCALE_LOOK_SUBOPTS
})
#: yscale2()/xscale2() sub-options _dash_finish_secondary_axes honours.
_DASH_SCALE2_SUBOPTS = (frozenset({"log", "reverse", "range"})
                        | _DASH_SCALE_LOOK_SUBOPTS)


def _dash_stroke_axis(fig, r, axis):
    """``(range name, log)`` a renderer *r* draws on along *axis* ("x" or
    "y"): its named extra range and scale, else the figure's.  The
    outline expressions read the range by name when they run: the axis
    finish replaces the build's range (``_dash_hull_ranges``)."""
    name = getattr(r, axis + "_range_name", "default") or "default"
    scale = getattr(fig, axis + "_scale", None)
    if name != "default":
        scale = (getattr(fig, "extra_" + axis + "_scales", None) or {}).get(
            name, scale)
    return name, type(scale).__name__ == "LogScale"


def _dash_secondary_values(fig, range_attr, name):
    """``(column_values, all_values)`` drawn on the secondary range *name*.

    ``column_values`` are the finite values of every coordinate column the
    layers on *name* draw, through each renderer's view; ``all_values`` add
    a coordinate given as a number, such as a bar's base.  A colour key's
    swatches are no layer and are skipped.
    """
    fields = _DASH_Y_COORDS if range_attr == "y_range_name" else _DASH_X_COORDS
    cols, consts = [], []
    for r in fig.renderers:
        g = getattr(r, "glyph", None)
        src = getattr(r, "data_source", None)
        if g is None or src is None or _dash_is_swatch(r):
            continue
        # WP-31 B5b: dot's rows are drawn from the scale, not part of it.
        if "dash_dots" in (getattr(r, "tags", None) or ()):
            continue
        if getattr(r, range_attr, "default") != name:
            continue
        data = src.data
        first = next(iter(data), None)
        n = len(data[first]) if first else 0
        filt = getattr(getattr(r, "view", None), "filter", None)
        idx = getattr(filt, "indices", None) if filt is not None else None
        if idx is None and filt is not None:
            bools = getattr(filt, "booleans", None)
            if bools is not None:
                idx = [i for i, b in enumerate(list(bools)[:n]) if b]
        rows = (range(n) if idx is None
                else [i for i in idx if 0 <= int(i) < n])
        # A default base is no part of the scale (WP-30 P1.3a, P1.17b).
        skip = _dash_auto_base_props(r, range_attr[0])
        for attr in fields:
            if attr not in g.properties() or attr in skip:
                continue
            v = getattr(g, attr)
            field = (v if isinstance(v, str)
                     else v.get("field") if isinstance(v, dict)
                     else getattr(v, "field", None))
            if field:
                if field not in data:
                    continue
                # Not through a list: pandas 2.3 reads a list of millisecond
                # datetimes back as nanoseconds, or as objects once one is
                # past 2262 (measured 24sep2026).
                col = _dash_float_values(data[field], coerce=True)
                _u = _dash_spec_units(v)
                if _u:
                    # Drawn through dash's date transform (WP-30 P1.23a).
                    col = _dash_date_units(col, _u)
                sel = col[list(rows)] if len(col) else col
                cols.extend(float(x) for x in sel if np.isfinite(x))
                continue
            const = (v if isinstance(v, (int, float))
                     and not isinstance(v, bool)
                     else v.get("value") if isinstance(v, dict)
                     else getattr(v, "value", None))
            if isinstance(const, (int, float)) and not isinstance(const, bool) \
                    and math.isfinite(float(const)) and n:
                consts.append(float(const))
        # WP-31 C2: an mwidth rbar's y1 and y2 (its Rect names the centre).
        for field in (getattr(r, "_dash_hull_fields", None) or {}).get(
                range_attr[0], ()):
            if field in data:
                col = _dash_float_values(data[field], coerce=True)
                sel = col[list(rows)] if len(col) else col
                cols.extend(float(x) for x in sel if np.isfinite(x))
        # WP-31 B5a: dot's base(), a number as a bar's base is.
        inc = (getattr(r, "_dash_axis_include", None) or {}).get(
            range_attr[0])
        if isinstance(inc, (int, float)) and not isinstance(inc, bool) \
                and math.isfinite(float(inc)) and n:
            consts.append(float(inc))
        # WP-32: what the layer evaluates, drawn or not.
        cols.extend(_dash_eval_values(r, range_attr[0]))
    return cols, cols + consts


def _dash_base_spec(r):
    """The ``dash_base:`` tag of renderer *r* as ``{"auto", "letter",
    "prop", "zero"}``, or None (WP-30 P1.17b; GlyphMapper._tag_base).

    Only a string of at most 200 characters is parsed, as JSON, and only a
    dict whose ``prop`` is one of ``GlyphMapper._BASE_PROPS``, ``letter``
    ``x`` or ``y``, ``auto`` a bool and ``zero`` a finite number is read.
    Never raises."""
    try:
        for t in getattr(r, "tags", None) or ():
            if not isinstance(t, str) or not t.startswith("dash_base:") \
                    or len(t) > 200:
                continue
            d = json.loads(t[len("dash_base:"):])
            if not isinstance(d, dict):
                return None
            z, a = d.get("zero"), d.get("auto")
            if d.get("prop") not in GlyphMapper._BASE_PROPS \
                    or d.get("letter") not in ("x", "y") \
                    or not isinstance(a, bool) \
                    or not isinstance(z, (int, float)) or isinstance(z, bool) \
                    or not math.isfinite(float(z)):
                return None
            return {"auto": a, "letter": d["letter"], "prop": d["prop"],
                    "zero": float(z)}
    except Exception:  # noqa: BLE001 -- never raises
        return None
    return None


def _dash_auto_base_props(r, letter):
    """``(prop,)`` when renderer *r* draws a default base on an axis of
    *letter* (its ``dash_base:`` tag, :func:`_dash_base_spec`), else ``()``:
    the property every value reader skips, as twoway's scale has no
    default base (WP-30 P1.3a D7 a, P1.17b).  An area's outline ring
    (WP-34 PIC-1) is no tick or hull input on either axis: its base
    vertices are the default base.  Its tuple leads with ``line_width``,
    a property that holds a number, not a column, so a reader that takes
    the first entry for a default base's column (``_dash_axis_plan``'s
    ``autobase``) finds none, and the axis's own letter, which every
    reader skips."""
    if "dash_area_outline" in (getattr(r, "tags", None) or ()):
        return ("line_width", letter)
    bs = _dash_base_spec(r)
    return (bs["prop"],) if bs and bs["auto"] and bs["letter"] == letter \
        else ()


def _dash_axis_scale(fig, letter, name="default"):
    """The unpadded ``(lo, hi)`` of *fig*'s finished scale on axis *letter*
    of range *name* -- the hull :func:`_dash_hull_ranges` recorded
    (``fig._dash_hull_entries``), else a second range's
    ``fig._dash_secondary_hulls`` -- or None (WP-30 P1.17b).  Never the
    padded Range1d: twoway's base sits at curmin, inside the margin."""
    sc = None
    for h in getattr(fig, "_dash_hull_entries", None) or ():
        if tuple(h.get("key") or ()) == (name, letter):
            sc = (h.get("lo"), h.get("hi"))
            break
    if sc is None and name != "default":
        rec = (getattr(fig, "_dash_secondary_hulls", None) or {}).get(name)
        if rec is not None:
            sc = tuple(rec[:2])
    if sc is None or len(sc) != 2:
        return None
    try:
        lo, hi = float(sc[0]), float(sc[1])
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(lo) and math.isfinite(hi)) or lo > hi:
        return None
    return lo, hi


def _dash_finish_auto_bases(fig):
    """Fill every default base column on *fig* with twoway's base: 0 (in
    the axis's units, the tag's ``zero``) clamped into the axis's finished
    scale (:func:`_dash_axis_scale`) -- 0 when the scale holds it, else
    the scale's end nearest 0; the lower end on a log axis (WP-30
    P1.17b).  A column that already holds the value is not rewritten, so
    the served app sends no change.  An axis with no scale keeps the
    mapper's provisional value.  Returns the number of columns written.
    Run at the ends of :func:`_dash_finish_count_ticks` and
    :func:`_dash_common_count_ticks`, in both modes and after a served
    move.  The values are the page's own ``dash_fill_auto_bases`` and
    ``dash_fill_repin``, run on a stand-in for each source.  An area's
    outline ring is rewritten from its fill right after the fill's base
    column (:func:`_dash_area_ring_write`, WP-34 PIC-1).  Never
    raises."""
    n = 0
    for r in getattr(fig, "renderers", None) or ():
        try:
            bs = _dash_base_spec(r)
            if not bs or not bs["auto"]:
                continue
            name = getattr(r, bs["letter"] + "_range_name",
                           "default") or "default"
            sc = _dash_axis_scale(fig, bs["letter"], name)
            if sc is None:
                continue
            v = getattr(r.glyph, bs["prop"])
            field = (v if isinstance(v, str)
                     else v.get("field") if isinstance(v, dict)
                     else getattr(v, "field", None))
            data = r.data_source.data
            if not field or field not in data:
                continue
            col = data[field]
            # The page's dash_fill_auto_bases (0 clamped into the scale)
            # and dash_fill_repin (a split area's zero-height gap vertices
            # keep their height of 0: the base there is the layer's own y,
            # WP-31 C6, map_area's _dash_base_pin; such a vertex is one
            # with no row id) on a stand-in for the source.
            cur = np.asarray(_dash_float_values(col), dtype=float)
            sd = {field: cur}
            _r, (_a, (sa,), _lo, _hi) = _dash_js_after(
                "dash_fill_auto_bases",
                {"autobase": [{"src": 0.0, "field": field,
                               "zero": float(bs["zero"])}]},
                [DashStandIn(data=sd)], float(sc[0]), float(sc[1]))
            new = np.asarray(sa["data"][field], dtype=float)
            pin = getattr(r, "_dash_base_pin", None)
            if pin and pin[0] in data and len(data[pin[0]]) == len(col):
                # The split's zero-height vertices are the rows with no row
                # id, as the page's dash_fill_repin reads them: the build's
                # __dash_row__, the served app's index.  The positions map_area
                # recorded name the build's rows, stale once a served move
                # rebuilds them; they serve a source with no row id.
                ridc = next((c for c in (_ROW_ID_COLUMN, "index")
                             if c in data and len(data[c]) == len(col)), None)
                if ridc is not None:
                    rid = [None if not math.isfinite(v) else 0.0 for v in
                           _dash_float_values(data[ridc], coerce=True)]
                else:
                    pinned = {int(i) for i in pin[1]
                              if 0 <= int(i) < len(col)}
                    rid = [None if i in pinned else 0.0
                           for i in range(len(col))]
                pc = _DASH_SI_PIN if pin[0] == field else pin[0]
                sd = {field: new, _DASH_SI_RID: rid,
                      pc: np.asarray(_dash_float_values(data[pin[0]]),
                                     dtype=float)}
                _r, (sb, _spec, _rid) = _dash_js_after(
                    "dash_fill_repin", DashStandIn(data=sd),
                    {"repin": True, "pin": pc, "ycols": [field]},
                    _DASH_SI_RID)
                new = np.asarray(sb["data"][field], dtype=float)
            if np.array_equal(cur, new, equal_nan=True):
                continue
            data[field] = new
            _dash_area_ring_write(r)
            n += 1
        except Exception:  # noqa: BLE001 -- never raises
            continue
    # WP-31 B5b: twoway dot's rows span the finished scale from its base
    # (yxview_dot_draw.ado reads the scale's curmin and curmax), so each
    # dots renderer is refilled from it here, after every finish and every
    # served move's re-finish (GlyphMapper._dot_fill).
    for r in getattr(fig, "renderers", None) or ():
        if "dash_dots" in (getattr(r, "tags", None) or ()):
            if GlyphMapper._dot_fill(r, fig=fig):
                n += 1
    return n


def _dash_axis_columns(models, layers, bars):
    """*models* (the sources and view filters :func:`_dash_axis_layers`
    lists) as the page's axis functions read them, with only the columns
    *layers* and *bars* name: a source's ``data``, each column as numbers
    (:func:`_dash_float_values`, numeric text read as Python reads it),
    led by its row count where the page reads one (the length of a
    source's first column); an IndexFilter's ``indices``; a
    BooleanFilter's ``booleans`` as 1 and 0.  A model nothing names is an
    empty object."""
    need = {}
    for L in layers:
        for k in ("fields", "bfields", "hfields"):
            for fld in L.get(k) or ():
                need.setdefault(int(L["src"]), []).append(fld)
    for B in bars:
        for k in ("cf", "wf"):
            if k in B:
                need.setdefault(int(B["src"]), []).append(B[k])
    filts = {int(x["filt"]): x["fk"] for x in list(layers) + list(bars)
             if x.get("fk")}
    out = []
    for i, m in enumerate(models):
        if i in need or any(int(x["src"]) == i
                            for x in list(layers) + list(bars)):
            data = m.data
            first = next(iter(data), None)
            # the page reads a source's rows as its first column's length
            cols = {"\x00n": {"length": len(data[first])
                               if first is not None else 0}}
            for fld in need.get(i, ()):
                if fld in data and fld not in cols:
                    cols[fld] = np.asarray(_dash_float_values(
                        data[fld], coerce=True), dtype=float)
            out.append({"data": cols})
        elif filts.get(i) == "idx":
            idx = _dash_prop(m, "indices")
            out.append({"indices": None if idx is None else
                        np.asarray(list(idx), dtype=float)})
        elif filts.get(i) == "bool":
            b = _dash_prop(m, "booleans")
            out.append({"booleans": None if b is None else
                        np.asarray(list(b), dtype=bool).astype(float)})
        else:
            out.append({})
    return out



def _dash_tag_hull_roles(renderers, ptype, options):
    """Stamp each renderer of one layer with its role in the axis hull
    (WP-30 P1.3a, D-21g), in both build loops.

    A default base is no tick input and no part of twoway's scale
    (measured: ``bar mpg weight`` runs y 10 to 41, not 0): its renderer's
    ``dash_base:`` tag (GlyphMapper._tag_base, read by
    :func:`_dash_auto_base_props`) marks it, every value reader skips it,
    and :func:`_dash_finish_auto_bases` clamps it into the scale (WP-30
    P1.17b).  An explicit ``base()`` stays in the hull but is no tick
    input: its tag's property is stamped ``_dash_base``.  Literal layers
    (scatteri, pci, pcarrowi, function) are placed in date units on a date
    axis, so they count in its hull like any other (WP-30 P1.23a).
    Python attributes only: never serialised.
    """
    for r in renderers or ():
        g = getattr(r, "glyph", None)
        if g is None or _dash_is_swatch(r):
            continue
        bs = _dash_base_spec(r)
        if bs and not bs["auto"]:
            r._dash_base = (bs["prop"],)


def _dash_bar_half_ends(values, half):
    """``(low, high)`` arrays: the ends half a bar and |baroffset()| bars
    each side of each of *values* (axis units) span, as twoway's bar scale
    runs (yxview.class minmax_range: ``x -+ bar_size/2 +
    |offset*bar_size|``, unclipped; D80 batch 2).  *half* is
    :meth:`GlyphMapper._bar_half`'s ``(d, kind)``: *d* axis units with
    *kind* None, or periods of a period *kind*, each value read as its
    period and its ends placed by the page's ``dash_axis_period_ends`` (a
    fraction of a period linearly within it; past Stata's first or last
    period too, BUGS.md "The Python's bar half-ends cut a period bar's half
    at Stata's first and last periods").  NaN where a value is missing."""
    v = np.asarray(_dash_float_values(values, coerce=True), dtype=float)
    d, pk = half
    if pk in ("tw", "tm", "tq", "th", "ty"):
        ends = _dash_js_map("dash_axis_period_ends", v, pk, float(d))
        return (np.array([e[0] if e else np.nan for e in ends], dtype=float),
                np.array([e[1] if e else np.nan for e in ends], dtype=float))
    with np.errstate(all="ignore"):
        return v - float(d), v + float(d)


def _dash_rows_hull_bar_ends(r, letter, kind=None):
    """``[low, high]``: what renderer *r*'s bar layer spans on axis
    *letter* over its rows hull -- every row's x plus or minus half a bar
    and |baroffset()| bars, a row whose y is missing included, as twoway
    spans it (D80 batch 2; axis_rows_truth.json ax19_bar, hb_bar_*) --
    or ``[]`` when *r* carries no bar's half there; positive ends only on
    ``"log"``."""
    rh = getattr(r, "_dash_rows_hull", None)
    half = ((rh.get("half") or {}).get(letter)
            if isinstance(rh, dict) else None)
    if not half:
        return []
    vals = _dash_rows_hull_values(r, letter)
    if not vals.size:
        return []
    # Every row's ends, as the page's bars read them: on a log axis a
    # row's low end at or below 0 is left out alone.
    lo, hi = _dash_bar_half_ends(vals, half)
    ends = np.concatenate([lo, hi])
    ends = ends[np.isfinite(ends)]
    if kind == "log":
        ends = ends[ends > 0]
    return [float(ends.min()), float(ends.max())] if ends.size else []


def _dash_rows_hull_units(rh, field):
    """The date units the layer's glyphs draw *field* through, or None
    (WP-30 P1.23a)."""
    for p in rh.get("peers") or ():
        g = getattr(p, "glyph", None)
        if g is None:
            continue
        for attr in _DASH_X_COORDS + _DASH_Y_COORDS:
            if attr not in g.properties():
                continue
            v = getattr(g, attr)
            fld = (v if isinstance(v, str)
                   else v.get("field") if isinstance(v, dict)
                   else getattr(v, "field", None))
            if fld == field:
                u = _dash_spec_units(v)
                if u:
                    return u
    return None


def _dash_rows_hull_values(r, letter, kind=None):
    """The finite values renderer *r*'s ``_dash_rows_hull`` puts on axis
    *letter*: each variable over the rows its view keeps, in its Stata
    units where a glyph draws it through dash's date transform; positive
    ones only on ``"log"`` (WP-44 AX-19).  An empty array when *r* has
    none."""
    rh = getattr(r, "_dash_rows_hull", None)
    if not isinstance(rh, dict) or not rh.get(letter):
        return np.asarray([], dtype=float)
    data = getattr(rh.get("source"), "data", None) or {}
    first = next(iter(data), None)
    n = len(data[first]) if first else 0
    filt = getattr(rh.get("view"), "filter", None)
    rows = None
    if filt is not None:
        idx = _dash_prop(filt, "indices")
        if idx is None:
            bools = _dash_prop(filt, "booleans")
            if bools is not None:
                rows = np.flatnonzero(np.asarray(list(bools)[:n], dtype=bool))
        else:
            rows = np.asarray(list(idx), dtype=np.int64)
            rows = rows[(rows >= 0) & (rows < n)]
    out = []
    for field in rh[letter]:
        if field not in data:
            continue
        col = _dash_float_values(data[field], coerce=True)
        if rows is not None:
            col = col[rows[rows < len(col)]]
        u = _dash_rows_hull_units(rh, field)
        if u:
            col = _dash_date_units(col, u)
        col = col[np.isfinite(col)]
        if kind == "log":
            col = col[col > 0]
        out.append(col)
    return np.concatenate(out) if out else np.asarray([], dtype=float)


def _dash_refinish_axes(figures, facet_map):
    """Tick and range every figure's axes again over the rows a filter move
    kept -- the served app's re-finish (WP-30 P1.3a, TR-21.9).

    For each by() graph (its panels in *facet_map* order) every panel is
    re-finished (:func:`_dash_finish_count_ticks` with ``refinish``),
    leaving the letters the panels share to
    :func:`_dash_common_count_ticks`; every other figure is re-finished on
    its own.  Ranges and tickers are updated in place.  Idempotent; a
    figure that was never finished is skipped.  The saved page runs the
    same chain in JavaScript (``_DASH_AXIS_FINISH_JS``)."""
    figs = dict(figures or {})
    grouped = set()
    for _gname, items in (facet_map or {}).items():
        panels = []
        for item in items or ():
            fk = item[0] if isinstance(item, (list, tuple)) else item
            f = figs.get(fk)
            if f is not None and hasattr(f, "_dash_hull_axes"):
                panels.append(f)
        if len(panels) < 2:
            continue
        rescaled = getattr(panels[0], "_dash_rescaled", None) or ()
        letters = tuple(d for d in ("x", "y") if d not in rescaled)
        for f in panels:
            grouped.add(id(f))
            _dash_finish_count_ticks(f, refinish=True, skip=letters)
        _dash_common_count_ticks(panels, letters=letters)
    for f in figs.values():
        if id(f) not in grouped and hasattr(f, "_dash_hull_axes"):
            _dash_finish_count_ticks(f, refinish=True)
    # Every range is final: the unextended reference lines follow them
    # (WP-30 P1.21b).
    for f in figs.values():
        _dash_refline_extents(f)


def _dash_dots_plan(dr, letter, name, index, models):
    """The axis plan's entry for one dot layer's rows (WP-31 B5c), or None:
    ``{"dsrc", "msrc", "mfilt", "mfk", "along", "across", "rid",
    "extend", "ndots", "max"}`` -- the dots renderer *dr*'s source, its
    marker's source and view filter (model indexes into *models*, added
    through *index* as ``_dash_axis_plan`` adds them), the marker columns
    the rows run along and sit at (the layer's own variables, as
    ``GlyphMapper._dot_fill`` reads them), the row-identity column or
    ``""``, dotextend and ndots, and ``_DASH_DOTS_MAX``.  None when the
    rows do not run along axis *letter* of range *name*, or run in date
    units (kept as built).  Numbers and column names only."""
    from bokeh.models import BooleanFilter, IndexFilter
    try:
        m = getattr(dr, "_dash_dots_marker", None)
        spec = None
        for t in getattr(dr, "tags", None) or ():
            if isinstance(t, str) and t.startswith("dash_dots:") \
                    and len(t) <= 200:
                spec = json.loads(t[len("dash_dots:"):])
        if m is None or not isinstance(spec, dict):
            return None
        along = ("y" if _dash_spec_field(getattr(dr.glyph, "y", None))
                 == "y" else "x")
        if along != letter or (getattr(dr, along + "_range_name", "default")
                               or "default") != name:
            return None
        across = "x" if along == "y" else "y"
        msrc = m.data_source
        raw = getattr(dr, "_dash_dots_vars", None) or {}
        cols = {}
        for which, ltr in (("along", along), ("across", across)):
            v = getattr(m.glyph, ltr, None)
            if _dash_spec_units(v):
                return None
            f = _dash_spec_field(v)
            own = raw.get(which)
            if isinstance(own, str) and own in msrc.data:
                f = own
            if not f or f not in msrc.data:
                return None
            cols[which] = str(f)
        filt = getattr(getattr(m, "view", None), "filter", None)
        fk = ("idx" if isinstance(filt, IndexFilter) else
              "bool" if isinstance(filt, BooleanFilter) else "")
        out = {}
        for key, mod in (("dsrc", dr.data_source), ("msrc", msrc),
                         ("mfilt", filt if fk else None)):
            if mod is None:
                out[key] = -1
                continue
            i = index.get(id(mod))
            if i is None:
                i = index[id(mod)] = len(models)
                models.append(mod)
            out[key] = i
        nd = float(spec.get("ndots", 75))
        out.update({
            "mfk": fk, "along": cols["along"], "across": cols["across"],
            "rid": (_ROW_ID_COLUMN if _ROW_ID_COLUMN in msrc.data
                    and _ROW_ID_COLUMN in dr.data_source.data else ""),
            "extend": bool(spec.get("extend", True)),
            "ndots": nd if math.isfinite(nd) else 75.0,
            "max": int(_DASH_DOTS_MAX)})
        return out
    except Exception:  # noqa: BLE001 -- a layer the page cannot rebuild
        return None


def _dash_axis_layers(renderers, letter, name, kind, index, models,
                      static=True):
    """What the layers of *renderers* on axis *letter* of range *name*
    put on that axis, as the axis plan holds it (WP-30 P1.3a; the page's
    ``dash_axis_extent`` and ``dash_axis_hull`` read it):
    ``(layers, bars, autobase, dots, explicit, hbars)`` -- each layer's
    source, view filter, coordinate fields, numbers, base() fields and
    numbers, date units and span fields; each bar's centre and size; the
    default bases; the dot layers (:func:`_dash_dots_plan`); the values a
    *static* rows hull's bars put in the hull (*static* False: such a rows
    hull is read through its source as any other); and the bars of the rows
    hulls, also among *bars*.  Models are added to *models* through
    *index* (``{id(model): position}``), once each.  Numbers, letters,
    kinds and column names only."""
    from bokeh.models import BooleanFilter, IndexFilter
    range_attr = letter + "_range_name"
    fields = (_DASH_Y_COORDS if letter == "y"
              else _DASH_X_COORDS)
    layers, bars, autobase, dots = [], [], [], []
    explicit, hbars = [], []
    for r in renderers or ():
        g = getattr(r, "glyph", None)
        src = getattr(r, "data_source", None)
        if g is None or src is None or _dash_is_swatch(r) \
                or getattr(r, "name", None) == "dash_minor_labels":
            # (an axis's minor labels are placed from its scale, never
            # read for it)
            continue
        # WP-44 AX-19: each variable over the layer's own
        # rows, through the layer's view (a dot layer's too).
        _rh = getattr(r, "_dash_rows_hull", None)
        if isinstance(_rh, dict) and _rh.get(letter) \
                and getattr(r, range_attr, "default") == name \
                and static and _rh.get("static"):
            # No filter: the rows never move; the ends.
            _hv = _dash_rows_hull_values(r, letter)
            _ri = index.get(id(src))
            if _ri is None:
                _ri = index[id(src)] = len(models)
                models.append(src)
            if _hv.size:
                layers.append({"src": _ri, "filt": -1, "fk": "",
                               "fields": [],
                               "consts": [float(_hv.min()),
                                          float(_hv.max())],
                               "bfields": [], "bconsts": [],
                               "units": [], "hfields": []})
            # D80 batch 2: a bar's half bar, the hull only.
            explicit += _dash_rows_hull_bar_ends(r, letter, kind)
        elif isinstance(_rh, dict) and _rh.get(letter) \
                and getattr(r, range_attr, "default") == name \
                and _rh.get("source") is not None:
            _hs = _rh["source"]
            hi_ = index.get(id(_hs))
            if hi_ is None:
                hi_ = index[id(_hs)] = len(models)
                models.append(_hs)
            _hf = getattr(_rh.get("view"), "filter", None)
            _hk = ("idx" if isinstance(_hf, IndexFilter) else
                   "bool" if isinstance(_hf, BooleanFilter)
                   else "")
            _hfi = -1
            if _hk:
                _hfi = index.get(id(_hf))
                if _hfi is None:
                    _hfi = index[id(_hf)] = len(models)
                    models.append(_hf)
            _hfl = [str(v) for v in _rh[letter]
                    if v in _hs.data]
            _hu = [[v, _dash_rows_hull_units(_rh, v)]
                   for v in _hfl
                   if _dash_rows_hull_units(_rh, v)]
            if _hfl:
                layers.append({"src": hi_, "filt": _hfi,
                               "fk": _hk, "fields": _hfl,
                               "consts": [], "bfields": [],
                               "bconsts": [], "units": _hu,
                               "hfields": []})
            # D80 batch 2: a bar's half bar each side of every
            # row the rows' view keeps (dash_axis_hull's bars).
            _half = (_rh.get("half") or {}).get(letter)
            for _hb in (_hfl if _half else ()):
                _bb = {"src": hi_, "filt": _hfi, "fk": _hk,
                       "cf": _hb}
                if _half[1] is None:
                    _bb["wv"] = 2.0 * float(_half[0])
                    if _dash_rows_hull_units(_rh, _hb):
                        _bb["cunits"] = _dash_rows_hull_units(
                            _rh, _hb)
                else:
                    # A period axis: each row's period, its
                    # ends placed by dash_axis_period_ends.
                    _bb.update(wv=0.0, pk=str(_half[1]),
                               pd=float(_half[0]))
                bars.append(_bb)
                hbars.append(_bb)
        # WP-31 B5b: dot's rows are drawn from the scale;
        # WP-31 B5c: the page rebuilds them over it.
        if "dash_dots" in (getattr(r, "tags", None) or ()):
            _d = _dash_dots_plan(r, letter, name, index, models)
            if _d is not None:
                dots.append(_d)
            continue
        if getattr(r, range_attr, "default") != name:
            continue
        filt = getattr(getattr(r, "view", None), "filter", None)
        fk_ = ("idx" if isinstance(filt, IndexFilter) else
               "bool" if isinstance(filt, BooleanFilter) else "")
        si = index.get(id(src))
        if si is None:
            si = index[id(src)] = len(models)
            models.append(src)
        fi = -1
        if fk_:
            fi = index.get(id(filt))
            if fi is None:
                fi = index[id(filt)] = len(models)
                models.append(filt)
        gname = type(g).__name__
        # A bar recast() reached through its flags: no half
        # bar on its scale (D80 batch 8, dash_axis_hull).
        if gname == ("VBar" if letter == "x" else "HBar") \
                and not getattr(r, "_dash_bar_nohalf", False):
            bar = {"src": si, "filt": fi, "fk": fk_}
            for key, prop in (("c", "x" if letter == "x"
                               else "y"),
                              ("w", "width" if letter == "x"
                               else "height")):
                v = getattr(g, prop)
                fld = (v if isinstance(v, str)
                       else v.get("field") if isinstance(v, dict)
                       else getattr(v, "field", None))
                if fld:
                    bar[key + "f"] = str(fld)
                    if key == "c":
                        # WP-30 P1.23a: a centre drawn through
                        # dash's date transform.
                        bar["cunits"] = _dash_spec_units(v)
                else:
                    c = (v if isinstance(v, (int, float))
                         and not isinstance(v, bool)
                         else v.get("value") if isinstance(v,
                                                           dict)
                         else getattr(v, "value", None))
                    if isinstance(c, (int, float)) \
                            and not isinstance(c, bool) \
                            and math.isfinite(float(c)):
                        bar[key + "v"] = float(c)
            if ("cf" in bar or "cv" in bar) \
                    and ("wf" in bar or "wv" in bar):
                bars.append(bar)
        based = tuple(getattr(r, "_dash_base", None) or ())
        skip = _dash_auto_base_props(r, letter)
        if skip:
            # The default base's column, filled after the
            # finish (dash_fill_auto_bases; WP-30 P1.17b).
            v = getattr(g, skip[0])
            fld = (v if isinstance(v, str)
                   else v.get("field") if isinstance(v, dict)
                   else getattr(v, "field", None))
            if fld and fld in src.data:
                autobase.append({
                    "src": si, "field": str(fld),
                    "zero": _dash_base_spec(r)["zero"]})
        props = g.properties()
        lf, lc, bf, bc, units, hf = [], [], [], [], [], []
        # WP-34 AX-4: a histogram's tick input is its
        # midpoint column, its span columns join the hull
        # only (hfields, dash_axis_hull).
        _tick = (getattr(r, "_dash_tick_fields", None)
                 or {}).get(letter)
        if _tick:
            lf += [str(t) for t in _tick if t in src.data]
            hf += [str(t) for t in (getattr(
                r, "_dash_span_fields", None) or {}).get(
                    letter, ()) if t in src.data]
            # A histogram's typed start(): tick input too.
            lc += [float(t) for t in (getattr(
                r, "_dash_tick_consts", None) or {}).get(letter, ())]
        for attr in fields:
            if attr not in props or attr in skip:
                continue
            if _tick and attr not in based:
                continue
            v = getattr(g, attr)
            fld = (v if isinstance(v, str)
                   else v.get("field") if isinstance(v, dict)
                   else getattr(v, "field", None))
            if fld:
                if fld in src.data:
                    (bf if attr in based else lf).append(str(fld))
                    _u = _dash_spec_units(v)
                    if _u:
                        # [field, kind] pairs, never an object
                        # keyed by a name (WP-30 P1.23a).
                        units.append([str(fld), _u])
                continue
            c = (v if isinstance(v, (int, float))
                 and not isinstance(v, bool)
                 else v.get("value") if isinstance(v, dict)
                 else getattr(v, "value", None))
            if isinstance(c, (int, float)) \
                    and not isinstance(c, bool) \
                    and math.isfinite(float(c)):
                (bc if attr in based else lc).append(float(c))
        # WP-31 C2: an mwidth rbar's y1 and y2 (Rect: centre).
        for fld in (getattr(r, "_dash_hull_fields", None)
                    or {}).get(letter, ()):
            if fld in src.data and str(fld) not in lf:
                lf.append(str(fld))
        # WP-31 B5a: dot's base(), a base the page reads as
        # bar's explicit base (bconsts).
        _inc = (getattr(r, "_dash_axis_include", None)
                or {}).get(letter)
        if isinstance(_inc, (int, float)) \
                and not isinstance(_inc, bool) \
                and math.isfinite(float(_inc)):
            bc.append(float(_inc))
        if lf or lc or bf or bc or hf:
            layers.append({"src": si, "filt": fi, "fk": fk_,
                           "fields": lf, "consts": lc,
                           "bfields": bf, "bconsts": bc,
                           "units": units, "hfields": hf})
        # WP-32: what the layer evaluates, drawn or not, on a
        # source of its own the page's refit writes.
        _ev = getattr(r, "_dash_eval_extent", None)
        if isinstance(_ev, dict) and _ev.get("letter") == letter:
            _es = _ev["source"]
            ei = index.get(id(_es))
            if ei is None:
                ei = index[id(_es)] = len(models)
                models.append(_es)
            layers.append({"src": ei, "filt": -1, "fk": "",
                           "fields": ["v"], "consts": [],
                           "bfields": [], "bconsts": [],
                           "units": [], "hfields": []})
    return layers, bars, autobase, dots, explicit, hbars


def _dash_axis_plan_entry(f, e, index, models, build=False):
    """``(entry, range, mode, base, ticker, range index)``: the axis plan's
    entry (:func:`_dash_axis_plan`) for :func:`_dash_count_axes` entry *e*
    of figure *f*, the models it names added to *models* through *index*
    (``{id(model): position}``).  With *build*, the plan the build's own
    finish runs the page's ``dash_axis_group`` on
    (:func:`_dash_axis_finish_run`, ARCH-4 option B): a ``#N`` placeholder
    that is no FixedTicker yet counts (its ticker a model too), every
    range is a model (a DataRange1d's empty form or hull replaces it), an
    xtick(#N) not placed yet has its count (``every.t`` a slot of its own;
    none on a held axis, which keeps its marks), the xmtick(#N)/xmlabel(#N)
    counts a finish places once are ``mevery``, ``hold`` is the entry's,
    and a rows hull is read through its source."""
    from bokeh.models import CustomJSTicker, FixedTicker, Range1d
    margins = getattr(f, "_dash_margin", None) or {}
    scale_vals = getattr(f, "_dash_scale_values", None) or {}
    scale_vals2 = getattr(f, "_dash_scale_values2", None) or {}
    ax, letter, name, kind = (e["ax"], e["letter"],
                              e.get("name", "default"),
                              e.get("kind"))
    rng = (getattr(f, letter + "_range") if name == "default"
           else getattr(f, "extra_%s_ranges" % letter).get(name))
    t = ax.ticker
    base = t if _dash_count_of(t) is not None else (
        dict(t.args or {}).get("base")
        if isinstance(t, CustomJSTicker) else None)
    mode = ("count" if (build or isinstance(base, FixedTicker))
            and _dash_count_of(base) is not None else "none")
    explicit = []
    if not getattr(ax, "_dash_norescale", False):
        explicit += list(getattr(ax, "_dash_hull_ticks", None)
                         or [])
    if not getattr(ax, "_dash_tick_norescale", False):
        explicit += list(getattr(ax, "_dash_hull_tick_extra",
                                 None) or [])
    scale = list((scale_vals.get(letter, []) if name == "default"
                  else scale_vals2.get(name, [])) or [])
    explicit += scale
    if name == "default":
        rev = bool((getattr(f, "_dash_scale_reverse", None)
                    or {}).get(letter))
    else:
        rev = bool((getattr(f, "_dash_scale_reverse2", None)
                    or {}).get(name))
    rev = rev or _dash_range_reversed(rng)
    ri = ti = -1
    if isinstance(rng, Range1d) or (build and rng is not None):
        ri = index.get(id(rng))
        if ri is None:
            ri = index[id(rng)] = len(models)
            models.append(rng)
    if mode == "count":
        ti = index.get(id(base))
        if ti is None:
            ti = index[id(base)] = len(models)
            models.append(base)
    layers, bars, autobase, dots, _rhx, _hb = _dash_axis_layers(
        f.renderers, letter, name, kind, index, models, static=not build)
    explicit += _rhx
    ok = (lambda v: isinstance(v, (int, float))
          and not isinstance(v, bool)
          and math.isfinite(float(v)))
    ent = {
        "letter": letter, "name": str(name),
        "kind": kind if isinstance(kind, str) else None,
        "key": "%s:%d" % e["key"], "mode": mode,
        "dflt": bool(mode == "count" and _DASH_DEFAULT_TAG in (
            getattr(base, "tags", None) or ())),
        # WP-34 AX-1: the graph has by() (the finish's join).
        "byg": bool(getattr(f, "_dash_by_graph", False)),
        "n": int(_dash_count_of(base) or 0) if mode == "count"
        else 0,
        "hold": (bool(e.get("hold")) if build else
                 bool(base is not None
                      and not isinstance(base, FixedTicker))),
        "held": [float(v) for v in (getattr(
            ax, "_dash_every_extra", None) or ()) if ok(v)],
        "explicit": [float(v) for v in explicit if ok(v)],
        "extra": [float(v) for v in (getattr(
            ax, "_dash_extra_ticks", None) or ()) if ok(v)],
        # WP-30 P1.18b: add's norescale (extra out of the hull).
        "xnr": bool(getattr(ax, "_dash_extra_norescale",
                            False)),
        "scale": [float(v) for v in scale if ok(v)],
        "reverse": bool(rev),
        "margin": (list(_dash_margin_pair(margins[letter]))
                   if letter in margins and _dash_margin_pair(
                       margins[letter]) is not None else None),
        "range": ri, "ticker": ti,
        "layers": layers, "bars": bars, "autobase": autobase,
        "dots": dots}
    # WP-31 D15: Stata's answers for this count, as [lo, hi,
    # unit, ticks] (numbers and unit letters); only when the
    # spec carries any, so a page without them is unchanged.
    _st = [[r[0], r[1], r[3], list(r[4])]
           for r in (e.get("stata") or ())
           if mode == "count" and r[2] == int(
               _dash_count_of(base) or 0)]
    if _st:
        ent["stata"] = _st
    # WP-31 D15 (D-45c): a placed xtick(#N)'s FixedTicker (efix),
    # its count and Stata's answers for that count; the page
    # places it again after every move (dash_axis_every).
    _fx = (dict(t.args or {}).get("efix")
           if isinstance(t, CustomJSTicker) else None)
    _en = _dash_count_of(e.get("every") if build else
                         getattr(t, "_dash_every_base", None))
    if _en and (isinstance(_fx, FixedTicker) or build) \
            and not (build and e.get("hold")):
        fi_ = index.get(id(_fx)) if isinstance(_fx, FixedTicker) else None
        if fi_ is None:
            # the build's slot for a FixedTicker not made yet
            fi_ = len(models)
            if isinstance(_fx, FixedTicker):
                index[id(_fx)] = fi_
            models.append(_fx if isinstance(_fx, FixedTicker) else None)
        ent["every"] = {"t": fi_, "n": int(_en), "stata": [
            [r[0], r[1], r[3], list(r[4])]
            for r in (e.get("stata") or ()) if r[2] == int(_en)]}
    # WP-44 AX-18: a log axis of dates' calendar (absent on
    # any other axis).
    if isinstance(e.get("tkind"), str):
        ent["tkind"] = e["tkind"]
    # WP-31 D1: the build's xmtick(#N)/xmlabel(#N) counts, placed once.
    mn = getattr(ax, "_dash_minor", None)
    if build and mn and mn.get("every"):
        ent["mevery"] = [int(n) for _role, n in mn["every"]]
    # ... and the positions they were placed at, which a re-finish keeps
    # beside the xtick(#N) marks it re-places (dash_axis_every)
    mheld = [float(v) for v in (getattr(ax, "_dash_minor_held", None)
                                or ()) if ok(v)]
    if mheld:
        ent["mheld"] = mheld
    return ent, rng, mode, base, t, ri


def _dash_axis_plan(figures, facet_map, zoom=True):
    """``(plan_json, models)``: the data the saved page's re-finish and both
    modes' zoom code read (WP-30 P1.3a, TR-21.10).

    *models* lists, once each, the Range1d, FixedTicker,
    ColumnDataSource and filter models the plan's indexes name.  The plan
    holds, per graph (a by() graph's panels, with the letters they share,
    else one figure), per axis: ``letter``, ``name``, ``kind``, ``mode``
    (``"count"`` for a placed ``#N`` or default ticker, else ``"none"``),
    ``n``, ``hold`` (a placeholder that is no FixedTicker; a date axis
    re-ticks, WP-30 P1.3b), ``key``,
    ``held`` and ``explicit`` (positions that join the hull as they are),
    ``extra`` (the ``#N`` list's union ticks), ``scale`` (the range()
    values the ticks are placed over), ``reverse``, ``margin``, ``range``
    and ``ticker`` (model indexes, -1 for none), ``layers`` (source,
    filter, coordinate fields and numbers) and ``bars``.  Only numbers,
    letters, kinds and column names, never code; the one user text is
    what a ##N label is written with (``minor.text``: its formats and the
    value labels' texts, :func:`_dash_minor_text_spec`), data the page
    writes as text.  With *zoom*, ONE CustomJS (``_DASH_AXIS_FINISH_JS +
    _DASH_AXIS_ZOOM_JS``, after the format writer ``_DASH_FMT_JS`` when a
    zoom writes ##N labels) is attached to ``start`` and ``end`` of every
    planned Range1d of a counted axis, so a zoom or pan re-ticks it by
    natscale, and of every range a reference line spans, so its ends
    follow (WP-31 D12)."""
    from bokeh.models import CustomJS, CustomJSTicker, FixedTicker, Range1d
    from bokeh.models.axes import ContinuousAxis  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)
    figs = dict(figures or {})
    models, index = [], {}
    groups, grouped = [], set()
    for _gname, items in (facet_map or {}).items():
        panels = []
        for item in items or ():
            fk = item[0] if isinstance(item, (list, tuple)) else item
            f = figs.get(fk)
            if f is not None and hasattr(f, "_dash_hull_axes"):
                panels.append(f)
        if len(panels) < 2:
            continue
        rescaled = getattr(panels[0], "_dash_rescaled", None) or ()
        groups.append(([d for d in ("x", "y") if d not in rescaled], panels))
        grouped.update(id(f) for f in panels)
    for f in figs.values():
        if id(f) not in grouped and hasattr(f, "_dash_hull_axes"):
            groups.append(([], [f]))
    plan, zoom_ranges = [], []
    for share, panels in groups:
        pg = {"share": share, "panels": []}
        for f in panels:
            # Every range is final here, in both modes (WP-30 P1.21b,
            # D-50d): the unextended reference lines' ends are written.
            _dash_refline_extents(f)
            lines = []
            for arrow, letter, low, high in getattr(
                    f, "_dash_refline_arrows", ()):
                rng = f.y_range if letter == "y" else f.x_range
                fm = _dash_refline_margin(rng)
                if fm is None or not isinstance(rng, Range1d):
                    continue
                ai = index.get(id(arrow))
                if ai is None:
                    ai = index[id(arrow)] = len(models)
                    models.append(arrow)
                ri = index.get(id(rng))
                if ri is None:
                    ri = index[id(rng)] = len(models)
                    models.append(rng)
                lines.append({
                    "arrow": ai, "range": ri, "letter": letter,
                    "kind": ("log" if type(getattr(
                        f, letter + "_scale", None)).__name__
                        == "LogScale" else None),
                    "margin": [float(fm[0]), float(fm[1])],
                    "low": int(bool(low)), "high": int(bool(high))})
            axes = []
            for e in getattr(f, "_dash_hull_axes", None) or ():
                ax, letter, name, kind = (e["ax"], e["letter"],
                                          e.get("name", "default"),
                                          e.get("kind"))
                ent, rng, mode, base, t, ri = _dash_axis_plan_entry(
                    f, e, index, models)
                ok = (lambda v: isinstance(v, (int, float))
                      and not isinstance(v, bool)
                      and math.isfinite(float(v)))
                # D80 batch 2: a minmax axis's labels on an empty scale,
                # [position, label] pairs, and the axis that writes them
                # (dash_axis_minmax_labels; absent on any other axis).
                if mode == "count" and base is not None \
                        and _DASH_MINMAX_TAG in (getattr(base, "tags", None)
                                                 or ()):
                    _mb = getattr(ax, "_dash_mm_base", None)
                    if _mb is None:
                        _mb = _dash_minmax_base(ax)
                    if _mb is not False:
                        mi_ = index.get(id(ax))
                        if mi_ is None:
                            mi_ = index[id(ax)] = len(models)
                            models.append(ax)
                        ent["mm"] = {"ax": mi_, "ends": [
                            [float(k), str(v)] for k, v in
                            sorted(_dash_empty_minmax_ends(kind).items())],
                            "base": [[float(k), str(v)]
                                     for k, v in sorted(_mb.items())]}
                # WP-31 D7: a noextend axis the page bounds after each
                # finish (dash_axis_bounds).
                if getattr(ax, "_dash_noextend", False):
                    ai_ = index.get(id(ax))
                    if ai_ is None:
                        ai_ = index[id(ax)] = len(models)
                        models.append(ax)
                    ent["noext"] = ai_
                    _bt = None
                    _t = ax.ticker
                    for _k in range(8):
                        if isinstance(_t, FixedTicker):
                            _bt = _t
                            break
                        _t = (dict(_t.args or {}).get("base")
                              if isinstance(_t, CustomJSTicker) else None)
                    if _bt is not None:
                        bi_ = index.get(id(_bt))
                        if bi_ is None:
                            bi_ = index[id(_bt)] = len(models)
                            models.append(_bt)
                        ent["noext_ticks"] = bi_
                # WP-44 AX-14: the nogextend grids along this axis
                # (dash_grid_nogextend).
                _ng = []
                for _g in _dash_nogextend_grids(f, letter, name):
                    gi_ = index.get(id(_g))
                    if gi_ is None:
                        gi_ = index[id(_g)] = len(models)
                        models.append(_g)
                    _ng.append(gi_)
                if _ng:
                    ent["nogx"] = _ng
                # WP-31 D1: the ##N minor ticks and labels the page places
                # again (dash_minor_place): numbers and model indexes, and
                # what its labels are written with (dash_minor_text: the
                # formats, the decimal mark and the value labels' texts,
                # data the page reads, never code).
                mn = getattr(ax, "_dash_minor", None)
                if mn and (mn.get("tb") or mn.get("lb")):
                    idx = {}
                    for nm_, mdl in (("fx", mn.get("fixed")),
                                     ("src", mn.get("src"))):
                        if mdl is None:
                            idx[nm_] = -1
                            continue
                        j = index.get(id(mdl))
                        if j is None:
                            j = index[id(mdl)] = len(models)
                            models.append(mdl)
                        idx[nm_] = j
                    # WP-31 D1b: a far-side or outer axis's label pool.
                    far = []
                    for mdl in mn.get("pool") or ():
                        j = index.get(id(mdl))
                        if j is None:
                            j = index[id(mdl)] = len(models)
                            models.append(mdl)
                        far.append(j)
                    ent["minor"] = {
                        "far": far, "which": str(mn.get("which") or ""),
                        "tb": int(mn.get("tb") or 0),
                        "lb": int(mn.get("lb") or 0),
                        "fx": idx["fx"], "src": idx["src"],
                        "nfix": len(mn.get("rows") or []),
                        "list": int(bool(getattr(ax, "_dash_typed_list",
                                                 False))),
                        "maj": (None if mode == "count" else
                                [float(v) for v in _dash_axis_majors(ax)
                                 if ok(v)])}
                    if mn.get("lb"):
                        # what its ##N labels are written with
                        ent["minor"]["text"] = _dash_minor_text_spec(
                            ax, mn.get("lspec"), mn.get("vlabels"))
                axes.append(ent)
                if zoom and mode == "count" and ri >= 0 \
                        and rng not in zoom_ranges:
                    zoom_ranges.append(rng)
            bi = -1
            box = getattr(f, "_dash_inner_box_model", None)
            if box is not None:
                bi = index.get(id(box))
                if bi is None:
                    bi = index[id(box)] = len(models)
                    models.append(box)
            panel = {"axes": axes, "box": bi}
            if lines:
                panel["lines"] = lines
            # WP-31 D12 (D-38.b): the zoom callback also runs for every range
            # a reference line names, whatever the axis's tick mode.
            for _ln in lines:
                _r = models[_ln["range"]]
                if zoom and _r not in zoom_ranges:
                    zoom_ranges.append(_r)
            pg["panels"].append(panel)
        plan.append(pg)
    plan_json = json.dumps(plan, allow_nan=False, separators=(",", ":"))
    if zoom and zoom_ranges:
        # The page's format writer goes with the zoom code only when a zoom
        # writes ##N labels (dash_minor_text), so no other page grows.
        labs = any((a.get("minor") or {}).get("lb") for g in plan
                   for p in g["panels"] for a in p["axes"])
        cb = CustomJS(args={"plan_json": plan_json, "models": models},
                      code=(_DASH_FMT_JS if labs else "")
                      + _DASH_AXIS_FINISH_JS + _DASH_AXIS_ZOOM_JS)
        for rng in zoom_ranges:
            old = getattr(rng, "_dash_zoom_cb", None)
            for attr in ("start", "end"):
                cbs = list((rng.js_property_callbacks or {}).get(
                    "change:" + attr, []))
                if old is not None and old in cbs:
                    cbs.remove(old)
                rng.js_property_callbacks = {
                    **(rng.js_property_callbacks or {}),
                    "change:" + attr: cbs + [cb]}
            rng._dash_zoom_cb = cb
    return plan_json, models


def _dash_axis1_grid(fig, ax, dim, kw, name):
    """A Grid on *fig*'s second range *name*, following axis *ax*, drawn
    in the look the figure's scheme gives axis 1's gridlines (D80 batch
    2): twoway draws axis 1 in its ``*_default`` style wherever it is
    drawn, so with the first layer on yaxis(2) and a later one on axis 1
    the gridlines are at the right-hand axis's ticks
    (axis_misc_truth.json ms12.swap, ms12.swap_stcolor; ms12.swap_x_stcolor
    above).  *dim* 1 is y, 0 x; *kw* the range keyword.  Added to the
    figure's centre and returned."""
    from bokeh.models import Grid
    sch = getattr(fig, "_dash_scheme", None) or SchemeParser.fallback()
    draw, draw_minor = ((sch.draw_major_vgrid, sch.draw_minor_vgrid)
                        if dim == 1 else
                        (sch.draw_major_hgrid, sch.draw_minor_hgrid))
    g = Grid(dimension=dim, axis=ax, **{kw: name})
    g.grid_line_color = sch.grid_color if draw else None
    g.grid_line_width = sch.grid_line_width
    g.minor_grid_line_color = sch.minor_grid_color if draw_minor else None
    g.minor_grid_line_width = sch.minor_grid_line_width
    g.grid_line_dash = list(sch.major_grid_dash)
    g.minor_grid_line_dash = list(sch.minor_grid_dash)
    fig.add_layout(g, "center")
    return g


def _dash_finish_secondary_axes(fig, graph_opts, seen=None, key="",
                                grid_color=None, plots=None,
                                value_labels=None, value_label_names=None,
                                fmt_cache=None, numeric_formats=None,
                                date_vars=None, formats=None):
    """Fit the second axes to what their layers drew, then label them.

    Called once every layer is drawn, in both modes.  Two claims of
    dash.sthlp's Secondary axes, both measured false before this:

    * yaxis(2) "on any plot layer" gives "a right-hand y axis scaled to
      that layer's own data".  The range was read from the plot's yvar and
      xvar keys alone, so a range plot (yvar1/yvar2), a paired-coordinate
      plot, a histogram, a kdensity, a function and scatteri drew on a
      second axis running 0 to 1 -- off the axis -- and a bar drawn up from
      0 was cut off at its data's own minimum.  The range now spans every
      coordinate the layers on it draw, bar bases included, with the 5%
      margin it always had (in log space on a log axis).
    * ylabel2() and xlabel2() take the grammar ylabel() and xlabel() take.
      They read a bare numlist and nothing else: #5, 10(5)40, minmax, none,
      format(), labsize() and grid gave the axis nothing, in silence.  Both
      now go through ``_dash_parse_axis_spec`` and
      ``_dash_apply_axis_spec``, the parser and applier ylabel() uses; a
      sub-option the grammar does not honour is named, and ``grid`` draws
      gridlines at the second axis's ticks.

    yscale2() and xscale2() honour log (the axis type, chosen by
    ``_dash_add_secondary_axes``), reverse (``rev``) and range() (``r()``)
    as yscale() does, and name anything else: reverse was an attempt to set
    ``flipped`` on a Range1d, which has no such property, and was dropped
    without a word.  The range is the hull of the drawn values, every
    range() value and the ylabel2()/xlabel2() positions (unless
    ``norescale``), padded by :func:`_dash_padded_range` -- range() only
    ever widens (WP-28 B2).

    With *numeric_formats* (both renderers pass them; WP-30 P1.5) a
    second axis is written in the format of the layer twoway takes it
    from (:func:`_dash_axis_tick_formats`), with or without
    ``ylabel2()``/``xlabel2()``; a date variable there gives none.

    A second axis marked with a date kind (``_dash_axis_date_kind(fig,
    "y2")``; WP-30 P1.23a) reads its range(), label, tick and line numbers
    as dates, as the first axis does; a mixed one (*formats* given) is
    labelled in its first layer's date format and reads minmax in Stata
    values (``_dash_axis_unit_format``).
    """
    from bokeh.models import Grid, LinearAxis, LogAxis
    plots = plots or []
    by_graph = bool(str(graph_opts.get("by", "") or "").strip())
    colours = getattr(fig, "_dash_scheme_colours", None)
    ref_in = OptionTranslator.size_ref_of(fig)
    fmts2 = (None if numeric_formats is None else
             _dash_axis_tick_formats(plots, numeric_formats,
                                     date_vars or {}))
    # Axes 2-9 (WP-31 C10c): every extra range named y2..y9 / x2..x9, in
    # number order; axis n >= 3 reads its options from the graph's axisn
    # object (_dash_axisn_value).  Axes tied into one range gather their
    # values into it together (group_vals), so the last of them sets it
    # over every one's layers, labels and range() values.
    todo = []
    for rng_attr, sides, kw, dim, axis_key, letter in (
            ("extra_y_ranges", ("left", "right"), "y_range_name", 1,
             "yaxis", "y"),
            ("extra_x_ranges", ("below", "above"), "x_range_name", 0,
             "xaxis", "x")):
        for num in range(2, 10):
            if f"{letter}{num}" in getattr(fig, rng_attr):
                todo.append((rng_attr, f"{letter}{num}", sides, kw, dim,
                             axis_key, num))
    group_vals = {}
    for rng_attr, name, sides, kw, dim, axis_key, num in todo:
        rng = getattr(fig, rng_attr).get(name)
        if rng is None:
            continue
        # Either side: the scheme puts axis 2 on the left under economist
        # (WP-30 P1.2a), so ylabel2()/yscale2() search both.
        axes = [a for side in sides for a in getattr(fig, side)
                if isinstance(a, (LinearAxis, LogAxis))
                and getattr(a, kw, None) == name]
        ax = axes[0] if axes else None
        n = name[0]

        def _on(fam, _n=n, _num=num):
            # The option's name in a note: dash's *2 key for axis 2, the
            # axis(#) form for 3-9 (WP-31 C10c).
            return f"{_n}{fam}2" if _num == 2 else f"{_n}{fam}(axis({_num}))"

        scale_raw = _dash_axisn_value(graph_opts, n, num, "scale").strip()
        toks = _dash_by_tokens(scale_raw)
        names = [_dash_scale_name(t) for t in toks]
        _dash_report_suboptions(
            _on("scale"), [t for t, nm in zip(toks, names)
                           if nm not in _DASH_SCALE2_SUBOPTS], seen, key)
        want = _parse_scale_range(scale_raw, _on("scale"))
        if n in (getattr(fig, "_dash_rescaled", None) or ()) \
                and not getattr(fig, "_dash_own_range", False):
            # A by() panel on its own scale: range() is not applied, as in
            # twoway (WP-29 P0.2); a graph combine's graph keeps its own.
            want = []
        is_log = isinstance(ax, LogAxis)
        kind = _dash_axis_date_kind(fig, name)
        if kind and want:
            # range() of a date axis in the variable's units (WP-30 P1.23a).
            _pos = _dash_axis_positions(want, kind)
            _dash_note_not_dates(_on("scale"), [
                _fmt_num(v) for v, p in zip(want, _pos) if p is None], kind)
            want = [p for p in _pos if p is not None]

        # The label positions are read before the range is set: unless
        # norescale, they widen the axis (WP-28 B2).
        raw = _dash_axisn_value(graph_opts, n, num, "label")
        spec = (_dash_parse_axis_spec(raw)
                if raw.strip() and ax is not None else None)
        _dash_note_major_between(spec)
        if spec is not None and kind:
            spec = _dash_date_axis_spec(spec, kind, _on("label"))
        # ytick(..., axis(2)) -- dash's ytick2() (WP-29 P0.5): its positions
        # widen the axis as a label's do, unless norescale (twoway measured:
        # ytick(20000, axis(2)) runs yaxis2 to 20000); the first axis is
        # never touched by them.
        tick_raw = _dash_axisn_value(graph_opts, n, num, "tick")
        tspec = (_dash_parse_axis_spec(tick_raw)
                 if tick_raw.strip() and ax is not None else None)
        if tspec is not None and kind:
            with warnings.catch_warnings():
                # _dash_apply_tick_option names the non-dates itself.
                warnings.simplefilter("ignore")
                tspec = _dash_date_axis_spec(tspec, kind, _on("tick"))

        # WP-28 B2: the hull of what the layers drew, every range() value
        # and the label positions -- range() widens only, as yscale()'s
        # does; this set the range's ends to range()'s two values, so
        # yscale2(range(5000 6000)) cut the prices outside them off.
        # The layers are drawn under the lowest name of a tied group
        # (_dash_assign_axis_ranges); an axis tied to axis 1 keeps its
        # own name here, as WP-31 C10b had it.
        cname = _dash_range_canonical(fig, n, name)
        col_vals, all_vals = _dash_secondary_values(
            fig, kw, name if cname == "default" else cname)
        vals = list(all_vals) + list(want)
        if spec is not None and not spec.get("norescale") \
                and spec.get("mode") in ("explicit", "count"):
            vals += [float(t) for t in spec.get("ticks") or []]
        if tspec is not None and tspec.get("mode") == "explicit" \
                and not tspec.get("norescale"):
            vals += [float(t) for t in tspec.get("ticks") or []]
        vals = [v for v in vals if math.isfinite(v)]
        if is_log:
            vals = [v for v in vals if v > 0]
        if cname != "default" and cname != name:
            # A later axis of a tied group: the group's values so far too.
            vals = group_vals.get(id(rng), []) + vals
        group_vals[id(rng)] = list(vals)
        # WP-30 P1.3a: the range() values and reverse, for the extent
        # _dash_hull_ranges gives this range once every axis is ticked.
        _sv2 = getattr(fig, "_dash_scale_values2", None) or {}
        _sv2[name] = [float(v) for v in want if math.isfinite(float(v))]
        fig._dash_scale_values2 = _sv2
        _sr2 = getattr(fig, "_dash_scale_reverse2", None) or {}
        _sr2[name] = "reverse" in names
        fig._dash_scale_reverse2 = _sr2
        if ax is not None and (spec is None
                               or spec.get("mode") == "default"
                               or spec.get("add")) \
                and (kind in (None, "tc", "tC") or kind in _DASH_TS_UNITS):
            # No ylabel2()/xlabel2() rule: ticked as the first axes are.
            _nt = getattr(fig, "_dash_numticks", None) or {}
            ax.ticker = _dash_default_ticker(_nt.get(name, _nt.get(n, 5)))
        if vals:
            new = _dash_padded_range(
                min(vals), max(vals), "log" if is_log else kind,
                "reverse" in names,
                margin=(getattr(fig, "_dash_margin", None) or {}).get(n))
            rng.start, rng.end = float(new.start), float(new.end)
            # The hull before padding, for a by() graph's one shared second
            # axis (_dash_share_by_scales, WP-29 P0.2).
            hulls = getattr(fig, "_dash_secondary_hulls", None) or {}
            hulls[name] = (min(vals), max(vals), "log" if is_log else kind,
                           "reverse" in names)
            fig._dash_secondary_hulls = hulls
        elif "reverse" in names:
            rng.start, rng.end = rng.end, rng.start

        # D80 batch 2: the axis drawn from axis 1 keeps axis 1's gridlines,
        # which the options written for it (this axis's now) restyle or
        # take off (axis_misc_truth.json ms12.swap, ms12.swap_nogrid).
        _a1 = (graph_opts.get("_dash_axis1_as")
               if isinstance(graph_opts, dict) else None)
        _a1 = _a1.get(n) if isinstance(_a1, dict) else None
        own_grid = None
        if ax is not None and isinstance(_a1, int) \
                and not isinstance(_a1, bool) and _a1 == num:
            own_grid = _dash_axis1_grid(fig, ax, dim, kw, name)

        if spec is not None:
            # WP-31 D6b: alternate and altgap() are drawn on axes 2-9 as
            # on axis 1 (the twin below, after the labels are formatted).
            _dash_report_suboptions(_on("label"),
                                    spec.get("unsupported", []), seen, key)
            grids = [own_grid] if own_grid is not None else []
            if spec.get("grid") and own_grid is None:
                g = Grid(dimension=dim, axis=ax, grid_line_color=None,
                         **{kw: name})
                fig.add_layout(g, "center")
                grids.append(g)
            # G16 (WP-28 S14): ylabel2(, valuelabel)/xlabel2(, valuelabel)
            # map through the first layer that put a plot on this second
            # axis -- its y variable (or its range's yvar1) for y2, its x
            # for x2, as the primary axis maps through xvar/yvar.
            var2 = ""
            for _p in plots:
                if num not in _dash_axis_nos(_p.get("options"), n):
                    continue
                if axis_key == "yaxis":
                    var2 = _p.get("yvar") or _p.get("yvar1") or ""
                else:
                    var2 = _p.get("xvar") or ""
                break
            vlabels2 = _dash_value_labels_for(var2, value_labels,
                                              value_label_names)
            fb2 = ""
            if fmts2 is not None:
                fb2, _by2 = fmts2.get(name, ("", False))
                if kind and not _by2:
                    fb2 = ""
                elif not kind and not fb2 and not _by2 \
                        and formats is not None:
                    fb2 = _dash_axis_unit_format(plots, name, date_vars,
                                                 formats)
                fb2 = _dash_varformat_writable(fb2, _by2, n)
                if not kind and not _by2 \
                        and _stata_date_kind(fb2) in _DASH_TS_UNITS:
                    # WP-30 P1.3b (D-44c): a mixed second date axis.
                    fig._dash_unit_kind = {
                        **(getattr(fig, "_dash_unit_kind", None) or {}),
                        name: "su:" + _stata_date_kind(fb2)}
            _nt2 = getattr(fig, "_dash_numticks", None) or {}
            _dash_apply_axis_spec(ax, grids, spec, col_vals or None, fb2,
                                  grid_color, vlabels2, fmt_cache=fmt_cache,
                                  ref_in=ref_in, date_kind=kind,
                                  option=_on("label"), by_graph=by_graph,
                                  colours=colours,
                                  numticks=_nt2.get(name, _nt2.get(n, 5)))
            # WP-31 D6b: alternate's second row, as axis 1's (measured:
            # test/fixtures/axisn_alt_truth.json -- on axes 2 and 3 the
            # lowest label is on the row nearest the plot, as on axis 1).
            _dash_alt_axes(fig, [ax], spec, ref_in, option=_on("label"))
            _dash_label_minlen(fig, [ax], spec)
        elif fmts2 is not None and ax is not None:
            fb2, _by2 = fmts2.get(name, ("", False))
            if kind and not _by2:
                fb2 = ""
            elif not kind and not fb2 and not _by2 and formats is not None:
                fb2 = _dash_axis_unit_format(plots, name, date_vars, formats)
            fb2 = _dash_varformat_writable(fb2, _by2, n)
            if not kind and not _by2 \
                    and _stata_date_kind(fb2) in _DASH_TS_UNITS:
                # WP-30 P1.3b (D-44c): a mixed second date axis.
                fig._dash_unit_kind = {
                    **(getattr(fig, "_dash_unit_kind", None) or {}),
                    name: "su:" + _stata_date_kind(fb2)}
            if fb2:
                _dash_apply_axis_spec(ax, [], _dash_parse_axis_spec(""),
                                      None, fb2, grid_color, None,
                                      fmt_cache=fmt_cache,
                                      ref_in=OptionTranslator.size_ref_of(fig),
                                      option=_on("label"))
        if tspec is not None:
            # After the labels, so its CustomJSTicker keeps their ticks as
            # its labelled ones; whether or not ylabel2() is given.
            tgrids = []
            if tspec.get("grid"):
                g = Grid(dimension=dim, axis=ax, grid_line_color=None,
                         **{kw: name})
                fig.add_layout(g, "center")
                tgrids.append(g)
            _dash_apply_tick_option([ax], tgrids, tick_raw, _on("tick"),
                                    col_vals or None, seen, key, grid_color,
                                    date_kind=kind, by_graph=by_graph,
                                    ref_in=ref_in)
        # WP-31 D1: ymtick2()/ymlabel2() (axis(2) copies) on this axis;
        # WP-31 D1b: axes 3-9 take theirs from the axisn object.
        mt2 = (str(graph_opts.get(f"{n}mtick2", "") or "") if num == 2
               else _dash_axisn_value(graph_opts, n, num, "mtick"))
        ml2 = (str(graph_opts.get(f"{n}mlabel2", "") or "") if num == 2
               else _dash_axisn_value(graph_opts, n, num, "mlab"))
        if ax is not None and (mt2.strip() or ml2.strip()):
            mgrids = []
            if any(_dash_parse_axis_spec(r, minor=True).get("grid")
                   for r in (mt2, ml2) if r.strip()):
                g = Grid(dimension=dim, axis=ax, grid_line_color=None,
                         **{kw: name})
                fig.add_layout(g, "center")
                mgrids.append(g)
            _dash_apply_minor_ticks(
                fig, [ax], mgrids, n, num, mt2, ml2, col_vals or None, seen,
                key, date_kind=kind, by_graph=by_graph, ref_in=ref_in,
                names=((f"{n}mtick2", f"{n}mlabel2") if num == 2 else
                       (f"{n}mtick(axis({num}))", f"{n}mlabel(axis({num}))")),
                colours=colours, major_spec=spec)
        if ax is not None and scale_raw:
            # WP-30 P1.18a: the second axis's own look.
            _dash_apply_scale_look(fig, ax, _dash_scale_look(scale_raw),
                                   _on("scale"), 2, by_graph, ref_in,
                                   colours)


def _dash_count_axes(fig, every_axis=False, refinish=False):
    """Each axis of *fig* that asked for ``#N`` ticks, as a dict: the axis,
    its ticker and placeholders, its range and its kind (None, "log" or a
    Stata date kind).  Keyed by side and place, so a by() graph's panels
    line up.  What its layers draw is read by the page's finishing flow
    (``dash_axis_group``, :func:`_dash_axis_finish_run`), not here.

    With *every_axis* (WP-28 B2), every continuous axis of a known kind is
    returned, ``base``/``every`` None where it asked for no ``#N``: the
    extent step (:func:`_dash_hull_ranges`) reads them all.  Each entry
    also records ``letter`` (``"x"``/``"y"``), ``name`` (``"default"`` or
    the second range's) and ``pool`` (the renderers a bar's width is read
    from).

    An entry
    also records ``default`` (its placeholder is a default axis's,
    :func:`_dash_default_ticker`) and, on a *refinish* (after a filter
    move), ``hold``: an axis whose ``#N`` placeholder is no FixedTicker
    keeps its ticks; a ``%td``-``%ty`` axis re-ticks (WP-30 P1.3b).  An
    axis with no date kind whose layers draw a date in Stata units
    (``fig._dash_unit_kind``) has the kind ``"su:<kind>"``."""
    from bokeh.models import (CustomJSTicker, DatetimeAxis, FixedTicker,
                              LogAxis)
    from bokeh.models.axes import ContinuousAxis
    out = []
    pool = list(fig.renderers)
    for sides, range_attr, extra_attr, main_attr, letter in (
            (("left", "right"), "y_range_name", "extra_y_ranges", "y_range",
             "y"),
            (("below", "above"), "x_range_name", "extra_x_ranges",
             "x_range", "x")):
        for side in sides:
            for pos, ax in enumerate(list(getattr(fig, side))):
                if not isinstance(ax, ContinuousAxis) or "dash_alt_axis" in (
                        getattr(ax, "tags", None) or ()):
                    continue
                t = ax.ticker
                base = every = None
                if _dash_count_of(t) is not None:
                    base = t
                elif isinstance(t, CustomJSTicker):
                    a = dict(t.args or {})
                    if _dash_count_of(a.get("base")) is not None:
                        base = a["base"]
                    if _dash_count_of(a.get("every")) is not None:
                        every = a["every"]
                    elif _dash_count_of(getattr(t, "_dash_every_base",
                                                None)) is not None:
                        # WP-31 D15 (D-45c): a placed xtick(#N) is placed
                        # again after a move, as twoway re-places it.
                        every = t._dash_every_base
                if base is None and every is None and not every_axis:
                    continue
                name = getattr(ax, range_attr, "default") or "default"
                rng = (getattr(fig, main_attr) if name == "default"
                       else getattr(fig, extra_attr).get(name))
                if rng is None:
                    continue
                # An axis tied to the first (yaxis(1 2), WP-31 C10b) reads
                # the first's range and layers, axes tied to each other
                # (yaxis(2 3), WP-31 C10c) the lowest one's: one hull.
                name = _dash_range_canonical(fig, letter, name)
                kind = None
                if isinstance(ax, LogAxis):
                    kind = "log"
                elif isinstance(ax, DatetimeAxis):
                    kind = _dash_axis_date_kind(
                        fig, letter if name == "default" else name)
                    if kind is None:
                        continue        # a date axis of no known unit
                _uk = (getattr(fig, "_dash_unit_kind", None) or {}).get(
                    letter if name == "default" else name)
                if kind is None:
                    # WP-30 P1.3b (D-44c): a date beside a number is
                    # ticked on its calendar, in Stata units.
                    kind = _uk
                default = (base is not None and _DASH_DEFAULT_TAG in
                           (getattr(base, "tags", None) or ()))
                out.append({"key": (side, pos), "ax": ax, "t": t,
                            "base": base, "every": every, "rng": rng,
                            "kind": kind, "letter": letter, "name": name,
                            # WP-44 AX-18: a log axis of dates is ticked on
                            # their calendar, in Stata units.
                            "tkind": (_uk if kind == "log"
                                      and _dash_ts_kind(_uk) else None),
                            "pool": pool, "default": default,
                            "refinish": bool(refinish),
                            "hold": bool(refinish and base is not None
                                         and not isinstance(base,
                                                            FixedTicker)),
                            # WP-31 D15: Stata's answers for the page.
                            "stata": getattr(fig, "_dash_stata_ticks",
                                             None)})
    return out


def _dash_write_count_ticks(e, s, ent, tickers):
    """Write on the axis of entry *e* (from :func:`_dash_count_axes`) the
    ticks the page's ``dash_axis_group`` placed: its state *s* and plan
    entry *ent* (:func:`_dash_axis_plan_entry`), *tickers* the xtick(#N)
    marks by model slot (ARCH-4 option B; the build's model writes alone).

    WP-30 P1.3a: a FixedTicker placeholder (a default axis's, or one
    placed before) is written IN PLACE, so a re-finish after a filter move
    updates the object the page, the zoom callback and a by() graph's
    panels hold; a ``#N`` BasicTicker placeholder becomes a FixedTicker
    that keeps its tags, so a re-finish still sees it as counted; an axis
    whose layers draw nothing is left with no tick (WP-32,
    :func:`_dash_empty_ticks`); no tick placed leaves what it held.  An
    entry marked ``hold`` keeps its ticks.  WP-31 D15 (D-45c): xtick(#N)'s
    marks sit in a FixedTicker tagged dash_count_tick:N (``efix``), which a
    re-finish -- and the saved page's ``dash_axis_every`` -- writes in
    place, as twoway re-places them over the rows kept; they widen the
    scale.  WP-31 D1: the xmtick(#N)/xmlabel(#N) positions placed once
    (``s.mpos``) join the ticker's ``mextra`` and the held positions, an
    xmlabel(#N)'s labels the axis's minor rows; held after a move."""
    from bokeh.models import CustomJSTicker, FixedTicker
    ax, t, base, every = e["ax"], e["t"], e["base"], e["every"]
    if base is not None and not e.get("hold"):
        if s.get("none"):
            # WP-32: nothing drawn, no tick (twoway's empty scale).
            _dash_empty_ticks(e)
        elif s.get("ticks"):
            vals = [float(v) for v in s["ticks"]]
            if isinstance(base, FixedTicker):
                if [float(v) for v in base.ticks] != vals:
                    base.ticks = vals
            else:
                fixed = FixedTicker(ticks=vals, minor_ticks=[],
                                    tags=list(getattr(base, "tags", None)
                                              or []))
                if base is t:
                    ax.ticker = fixed
                    e["t"] = fixed
                else:
                    t.args = dict(t.args, base=fixed)
                e["base"] = fixed
    ev = ent.get("every")
    got = tickers.get(str(int(ev["t"]))) if ev else None
    if every is not None and got:
        vals = [float(v) for v in got]
        a = {k: v for k, v in dict(t.args).items() if k != "every"}
        fx = a.get("efix")
        if isinstance(fx, FixedTicker):
            if [float(v) for v in fx.ticks] != vals:
                fx.ticks = vals
        else:
            a["efix"] = FixedTicker(ticks=vals, minor_ticks=[], tags=[
                _DASH_COUNT_TICK_TAG + str(int(_dash_count_of(every)))])
        if a.get("extra") != vals or "efix" not in dict(t.args):
            a["extra"] = vals
            t.args = a
        if t.minor_code in (_DASH_TICK_EVERY_JS, _DASH_TICK_EXTRA_JS):
            # xtick(minmax)'s first marks were its build-time extra.
            t.minor_code = _DASH_TICK_EFIX_JS
        t._dash_every_base = every
        ax._dash_every_extra = list(vals)
    mn = getattr(ax, "_dash_minor", None)
    if s.get("mpos") is None or not mn or not mn.get("every"):
        return
    mt = ax.ticker
    for (role, _n), p in zip(mn["every"], s["mpos"]):
        pos = [float(v) for v in p]
        if isinstance(mt, CustomJSTicker):
            a = dict(mt.args or {})
            a["mextra"] = sorted(set(list(a.get("mextra") or []) + pos))
            mt.args = a
        ax._dash_every_extra = list(
            getattr(ax, "_dash_every_extra", None) or []) + pos
        # held apart too: a re-finish re-places the xtick(#N) marks and
        # keeps these (the plan's mheld, dash_axis_every)
        ax._dash_minor_held = list(
            getattr(ax, "_dash_minor_held", None) or []) + pos
        if role == "label" and mn.get("look") is not None:
            rows = list(zip(pos, _dash_minor_text(ax, pos, mn["lspec"],
                                                  mn["vlabels"])))
            mn["rows"] = list(mn["rows"]) + rows
    mn["every"] = []


def _dash_padded_range(lo, hi, kind=None, reverse=False, margin=None):
    """A Range1d over *lo* to *hi* with twoway's plot-region margin.

    WP-30 P1.3a: *margin* is a fraction f of the frame (from
    :func:`_dash_plot_margin`, 0 <= f < 0.49); the hull is padded by
    f / (1 - 2f) of its span a side, so it fills 1 - 2f of the frame, as
    twoway's scale fills its plot region (in log10 space when *kind* is
    ``"log"``).  With *margin* None the pad is 5% of the span a side, the
    old rule, kept for a hand-built range.  A degenerate hull (``lo ==
    hi``) is first widened by one unit: a decade on a log axis, one day on
    a ``%td``/``%tc``/``%tC`` axis, one period on a ``%tw``/``%tm``/
    ``%tq``/``%th``/``%ty`` axis (the axis is epoch milliseconds; whole
    periods in every year the page's dates hold), else 1.  With *reverse*
    the high end comes first (``start > end``): a Range1d has no
    ``flipped``.  The ends are the page's own ``dash_axis_pad`` (ARCH-4
    option B).  The result's ``reset_start``/``reset_end`` are its ends,
    so Reset returns to them, and it carries ``_dash_margin_f`` (f, or
    None for the old rule), which :func:`_dash_range_hull` inverts.
    """
    from bokeh.models import Range1d
    s, e = _dash_js("dash_axis_pad", float(lo), float(hi),
                    kind if isinstance(kind, str) else None, bool(reverse),
                    list(margin) if isinstance(margin, (list, tuple))
                    else margin)
    rng = Range1d(start=s, end=e, reset_start=s, reset_end=e)
    f = _dash_margin_pair(margin)
    rng._dash_margin_f = (None if f is None else f[0] if f[0] == f[1]
                          and not isinstance(margin, (list, tuple)) else f)
    return rng


def _dash_margin_pair(margin):
    """*margin* as ``(start, end)`` frame fractions (WP-30 P1.20b, D-47a):
    a number f is ``(f, f)``; each side is clamped to [-0.49, 0.49] and the
    two to a sum of at most 0.98 (D-47b).  None, or anything not finite,
    is None (the legacy 5% rule).  The page's own
    ``dash_axis_margin_pair`` (ARCH-4 option B), as a tuple."""
    f = _dash_js_memo("dash_axis_margin_pair",
                      list(margin) if isinstance(margin, (list, tuple))
                      else margin)
    return None if f is None else (f[0], f[1])


def _dash_range_hull(rng, kind=None, margin=None):
    """``(low, high)``: the hull a Range1d from :func:`_dash_padded_range`
    was padded from, whichever end comes first (WP-28 B2).  With *margin*
    (or the range's own ``_dash_margin_f``) the ends less f of the whole
    span a side (WP-30 P1.3a); else less 5% of the hull's span, the old
    rule; in log10 space when *kind* is ``"log"``.  The inverse the tests
    and the certification block compare with twoway's inner hull, and the
    scale :func:`_dash_axis_bounds` keeps a noextend axis's ticks within
    (WP-31 D7; a page read back from JSON has no ``_dash_margin_f``, so a
    caller passes *margin*)."""
    f = _dash_margin_pair(margin if margin is not None else getattr(
        rng, "_dash_margin_f", None))
    s, e = float(rng.start), float(rng.end)
    a, b = min(s, e), max(s, e)
    if kind == "log":
        a, b = math.log10(a), math.log10(b)
    if f is None:
        w = (b - a) / 1.1
        lo, hi = a + 0.05 * w, b - 0.05 * w
    else:
        # Visual order: the start side is the high end on a reversed range.
        flo, fhi = (f[1], f[0]) if s > e else f
        span = b - a
        lo, hi = a + flo * span, b - fhi * span
    if kind == "log":
        return 10 ** lo, 10 ** hi
    return lo, hi


def _dash_range_reversed(rng):
    """Whether *rng* runs high to low: ``flipped`` on a DataRange1d,
    ``start > end`` on a Range1d (which has no ``flipped``)."""
    from bokeh.models import DataRange1d
    if isinstance(rng, DataRange1d):
        return bool(getattr(rng, "flipped", False))
    s, e = getattr(rng, "start", None), getattr(rng, "end", None)
    if all(isinstance(v, (int, float)) and not isinstance(v, bool)
           for v in (s, e)):
        return bool(s > e)
    return False


def _dash_hull_ranges(fig, recs, common=False, made=None):
    """Write on *fig*'s ranges the hulls the page's ``dash_axis_group``
    gave them (:func:`_dash_axis_finish_run`; ARCH-4 option B, the build's
    model writes alone).  *recs* are ``((name, letter), entries, hull)``
    in key order: the figure's x and y and every second range
    (``y2``/``x2``; WP-30 P1.3a), ``hull`` the page's record -- its
    unpadded ``lo``/``hi`` and padded ends ``se`` (twoway's plot-region
    margin, reversed when asked or when the range ran high to low), or no
    ``lo`` for the empty form (:func:`_dash_empty_range`).  A range that
    is already a Range1d is written IN PLACE (start, end and the Reset
    extent), so a re-finish after a filter move updates the object the
    page and its callbacks hold; any other is replaced by a Range1d over
    them, which every axis tied to it follows.  With *common* (a by()
    graph's shared letter), *made* maps the key to the one object the
    panels share.  Each entry's ``rng`` follows the range; the hulls
    drawn are recorded as ``fig._dash_hull_entries`` (``key``,
    ``letter``, ``name``, ``kind``, ``lo``, ``hi``) -- with *common*, in
    place of those of its keys.  Returns those drawn."""
    from bokeh.models import Range1d
    margins = getattr(fig, "_dash_margin", None) or {}
    done = []
    for hkey, es, h in recs:
        name, letter = hkey
        if h["lo"] is None:
            # WP-32: nothing drawn, the empty form.
            _dash_empty_range(fig, name, letter, es, h["se"])
            continue
        lo, hi = h["lo"], h["hi"]
        start, end = float(h["se"][0]), float(h["se"][1])
        if name == "default":
            cur = getattr(fig, letter + "_range")
        else:
            cur = getattr(fig, "extra_%s_ranges" % letter).get(name)
        # the margin the range was padded with (_dash_range_hull reads it)
        margin = margins.get(letter)
        f = _dash_margin_pair(margin)
        mf = (None if f is None else f[0] if f[0] == f[1]
              and not isinstance(margin, (list, tuple)) else f)
        if made is not None and common and hkey in made:
            obj = made[hkey]
        elif isinstance(cur, Range1d):
            obj = cur
            for k, v in (("reset_start", start), ("reset_end", end),
                         ("start", start), ("end", end)):
                if getattr(obj, k) != v:
                    setattr(obj, k, v)
            obj._dash_margin_f = mf
        else:
            obj = Range1d(start=start, end=end, reset_start=start,
                          reset_end=end)
            obj._dash_margin_f = mf
        if made is not None and common:
            made[hkey] = obj
        if name == "default":
            if getattr(fig, letter + "_range") is not obj:
                setattr(fig, letter + "_range", obj)
                # A second axis tied to this one (WP-31 C10b) keeps reading
                # the same object.
                extra = "extra_%s_ranges" % letter
                tied = {k: obj for k, v in getattr(fig, extra).items()
                        if v is cur}
                if tied:
                    setattr(fig, extra, {**getattr(fig, extra), **tied})
        elif cur is not obj:
            # Every axis tied to this range (WP-31 C10c) follows it.
            extra = "extra_%s_ranges" % letter
            tied = {k: obj for k, v in getattr(fig, extra).items()
                    if v is cur}
            setattr(fig, extra, {**getattr(fig, extra), **tied, name: obj})
        for e in es:
            e["rng"] = obj
        done.append({"key": hkey, "letter": letter, "name": name,
                     "kind": es[0].get("kind"), "lo": float(lo),
                     "hi": float(hi)})
    if not common:
        fig._dash_hull_entries = done
    else:
        keys = {k for k, _es, _h in recs}
        keep = [h for h in (getattr(fig, "_dash_hull_entries", None) or [])
                if h["key"] not in keys]
        fig._dash_hull_entries = keep + done
    # WP-47 basic:PT-4: the aligned outlines redraw on the finished ranges.
    _dash_stroke_rehook(fig)
    _dash_inner_box(fig)
    return done


def _dash_empty_range(fig, name, letter, es, se):
    """Give *fig*'s range *name* on *letter*, whose entries *es* draw
    nothing, the empty form *se* the page's ``dash_axis_group`` gave it
    (``dash_axis_empty``: :data:`_DASH_EMPTY_SCALE` for its kind, high to
    low when the range is reversed; WP-32): a Range1d written IN PLACE
    (start, end and the Reset extent); a DataRange1d (the build's) is
    replaced by one, and every axis tied to it follows.  A range of any
    other type (a factor range) is left alone.  Each entry's ``rng``
    follows the range."""
    from bokeh.models import DataRange1d, Range1d
    if name == "default":
        cur = getattr(fig, letter + "_range")
    else:
        cur = getattr(fig, "extra_%s_ranges" % letter).get(name)
    if not isinstance(cur, (Range1d, DataRange1d)) or not se:
        return None
    start, end = float(se[0]), float(se[1])
    if isinstance(cur, Range1d):
        obj = cur
        for k, v in (("reset_start", start), ("reset_end", end),
                     ("start", start), ("end", end)):
            if getattr(obj, k) != v:
                setattr(obj, k, v)
    else:
        obj = Range1d(start=start, end=end, reset_start=start,
                      reset_end=end)
        extra = "extra_%s_ranges" % letter
        tied = {k: obj for k, v in getattr(fig, extra).items() if v is cur}
        if name == "default":
            setattr(fig, letter + "_range", obj)
        else:
            tied[name] = obj
        if tied:
            setattr(fig, extra, {**getattr(fig, extra), **tied})
    for e in es:
        e["rng"] = obj
    return obj


def _dash_empty_ticks(e):
    """Leave the counted axis of entry *e* with no tick, as twoway draws an
    empty scale (WP-32): its FixedTicker placeholder is emptied in place, a
    ``#N`` BasicTicker placeholder becomes an empty FixedTicker keeping its
    tags (so a re-finish still counts it).  An entry marked ``hold`` keeps
    its ticks.  The twin is ``dash_axis_compute``'s empty branch."""
    from bokeh.models import FixedTicker
    base = e.get("base")
    if base is None or e.get("hold"):
        return
    if isinstance(base, FixedTicker):
        if list(base.ticks or []):
            base.ticks = []
        return
    fixed = FixedTicker(ticks=[], minor_ticks=[],
                        tags=list(getattr(base, "tags", None) or []))
    t = e["t"]
    if base is t:
        e["ax"].ticker = fixed
        e["t"] = fixed
    else:
        t.args = dict(t.args, base=fixed)
    e["base"] = fixed


def _dash_clear_off_fill(fig):
    """Paint nothing of an axis xscale(off fill)/yscale(off fill) keeps
    (WP-44 AX-7, ``_dash_off_fill`` from :func:`_dash_apply_scale_look`):
    no line, no ticks, its labels and title in a clear colour, so the axis
    keeps its laid-out space as twoway's does.  Run when the figure is
    finished, after every label, tick and title colour was set."""
    for ax in list(fig.left) + list(fig.right) + list(fig.below) + \
            list(fig.above):
        if not getattr(ax, "_dash_off_fill", False):
            continue
        ax.axis_line_color = None
        ax.major_tick_line_color = None
        ax.minor_tick_line_color = None
        ax.major_label_text_color = _DASH_CLEAR_TEXT
        ax.axis_label_text_color = _DASH_CLEAR_TEXT


def _dash_empty_minmax_ends(kind):
    """``{position: label}``: twoway's minmax labels on an empty scale,
    "1.e+300" at the bottom and "-1.e+300" at the top (its empty scale runs
    from 1e300 to -1e300 in %9.0g; axis_scale_truth.json dg13_s07), the
    bottom one alone on a log axis (dg13_log_empty), at the ends of dash's
    empty scale :data:`_DASH_EMPTY_SCALE` for *kind* (``"log"``, else
    linear; WP-44 DG-13)."""
    lo, hi = _DASH_EMPTY_SCALE["log" if kind == "log" else "linear"]
    return {lo: "1.e+300"} if kind == "log" else {lo: "1.e+300",
                                                  hi: "-1.e+300"}


def _dash_minmax_empty_labels(entries):
    """Label each counted minmax axis of *entries* a move left with no row
    as twoway labels its empty scale, and give one whose rows came back its
    own labels again (D80 batch 2; twoway drawn over the rows kept is
    axis_scale_truth.json dg13_s07, dg13_log_empty).  An emptied axis's
    ticker (``dash_minmax``) takes :func:`_dash_empty_minmax_ends`'s
    positions and its axis those labels over its own, the labels it had
    when first finished (``_dash_mm_base``, :func:`_dash_minmax_base`).
    Run after the hull, which the empty labels do not widen.  A shared
    by() letter (``skip``), a held entry and an axis whose labels are not
    all text at numbers are left alone.  The labels are the page's own
    ``dash_axis_minmax_labels``, run on a stand-in for the axis."""
    for e in entries:
        base, ax = e.get("base"), e.get("ax")
        if base is None or ax is None or e.get("skip") or e.get("hold") \
                or _DASH_MINMAX_TAG not in (getattr(base, "tags", None)
                                            or ()):
            continue
        if getattr(ax, "_dash_mm_base", None) is None:
            ax._dash_mm_base = _dash_minmax_base(ax)
        if ax._dash_mm_base is False:
            continue
        empty = e.get("tick_lo") is None
        ends = _dash_empty_minmax_ends(e.get("kind")) if empty else {}
        if empty:
            base.ticks = sorted(ends)
        # the page's dash_axis_minmax_labels on a stand-in for the axis
        cur = dict(ax.major_label_overrides or {})
        _r, (_a, mods, _e) = _dash_js_after(
            "dash_axis_minmax_labels",
            {"mm": {"ax": 0, "base": [[float(k), v] for k, v in
                                       ax._dash_mm_base.items()],
                    "ends": [[float(k), v] for k, v in ends.items()]}},
            [DashStandIn(major_label_overrides=cur)], empty)
        # a Map comes back with number keys, an unchanged object with text
        want = {float(k): v for k, v in
                (mods[0]["major_label_overrides"] or {}).items()}
        if want != {float(k): v for k, v in cur.items()}:
            ax.major_label_overrides = want


def _dash_minmax_base(ax):
    """*ax*'s label overrides as ``{float: str}``, or False when one is not
    text at a number (left alone by :func:`_dash_minmax_empty_labels`)."""
    out = {}
    for k, v in dict(getattr(ax, "major_label_overrides", None)
                     or {}).items():
        if isinstance(k, bool) or not isinstance(k, (int, float)) \
                or not isinstance(v, str):
            return False
        out[float(k)] = v
    return out


def _dash_axis_finish_run(figs, share=(), refin=False):
    """Run the page's axis finishing flow, ``dash_axis_group``, over
    *figs* -- one figure, or a by() graph's panels sharing the letters
    *share* (a lone panel's shared letters are left to the panels' common
    step); *refin* a re-finish after a filter move -- on the build's plan
    of their axes (:func:`_dash_axis_plan_entry` with *build*), with
    Stata's answers and the off-date ticks (:func:`_dash_js_stata`), and
    write what it gives on the models, the build's alone (ARCH-4 option
    B): each axis's ticks (:func:`_dash_write_count_ticks`), one ticker per
    axis a by() graph's panels share, each range's hull or empty form
    (:func:`_dash_hull_ranges`) and one range object per shared letter
    (:func:`_dash_share_repoint`).  A counted entry takes its tick range
    (``tick_lo``, ``tick_hi``).  Figures never finished are left out."""
    from bokeh.models import CustomJSTicker, FixedTicker, Range1d
    figs = [f for f in figs or () if hasattr(f, "_dash_hull_axes")]
    if not figs:
        return
    share = tuple(str(c) for c in share or ())
    # A by() graph's common step: a panel's own (rescaled) letter keeps the
    # xtick(#N) marks its own finish placed, the held positions with them.
    own = len(figs) > 1 and bool(share)
    index, models, panels = {}, [], []
    for f in figs:
        panels.append({"axes": [
            _dash_axis_plan_entry(
                f, dict(e, every=None) if own and e["letter"] not in share
                else e, index, models, build=True)[0]
            for e in f._dash_hull_axes or ()]})
    pa = [a for p in panels for a in p["axes"]]
    plain = _dash_axis_columns(models, [L for a in pa for L in a["layers"]],
                               [B for a in pa for B in a["bars"]])
    num = (int, float, np.integer, np.floating)
    for i, m in enumerate(models):
        if isinstance(m, FixedTicker):
            plain[i] = {"ticks": [float(v) for v in m.ticks or ()]}
        elif isinstance(m, Range1d):
            plain[i] = {k: float(getattr(m, k)) for k in ("start", "end")
                        if isinstance(getattr(m, k), num)
                        and not isinstance(getattr(m, k), bool)}
    tables = [t for t in (getattr(f, "_dash_stata_ticks", None)
                          for f in figs) if t is not None]
    table = tables[0] if tables else None
    # each panel holds its own table: Stata's answers of a common step go
    # into every one, as each panel's own finish kept them
    res = _dash_js_stata(table, "dash_axis_group",
                         {"share": list(share), "panels": panels}, plain,
                         bool(refin), {}, {},
                         also=[t for t in tables[1:] if t is not table])
    st, recs, ticks = res["st"], res["hulls"], res["tickers"] or {}
    for pi, f in enumerate(figs):
        for i, e in enumerate(f._dash_hull_axes or ()):
            if e["base"] is not None or e["every"] is not None:
                e["tick_lo"], e["tick_hi"] = st[pi][i]["tlo"], \
                    st[pi][i]["thi"]
            _dash_write_count_ticks(e, st[pi][i], panels[pi]["axes"][i],
                                    ticks)
    # The panels carry ONE ticker per shared axis, as they share one
    # range: a re-finish writes it once, not once per panel (100 panels
    # re-laid out a hundred times in a browser otherwise).
    groups: dict = {}
    for pi, f in enumerate(figs):
        for i, e in enumerate(f._dash_hull_axes or ()):
            if st[pi][i].get("byt"):
                groups.setdefault(e["key"], []).append(e)
    for es in groups.values():
        first = es[0]["base"]
        if not isinstance(first, FixedTicker):
            continue
        for e in es[1:]:
            b, t = e["base"], e["t"]
            if b is first or not isinstance(b, FixedTicker) \
                    or list(b.tags or []) != list(first.tags or []):
                continue
            if b is t:
                e["ax"].ticker = first
                e["t"] = first
            elif isinstance(t, CustomJSTicker):
                t.args = dict(t.args, base=first)
            e["base"] = first
    # Each panel's own ranges (a by() graph's rescaled letters), by key.
    for pi, f in enumerate(figs):
        es_all = f._dash_hull_axes or ()
        mine = []
        for h in recs:
            if h["shared"] or int(h["at"][0][0]) != pi:
                continue
            es = [es_all[int(j)] for _p, j in h["at"]]
            mine.append(((es[0].get("name", "default"), es[0]["letter"]),
                         es, h))
        if len(figs) < 2 or any(e["letter"] not in share for e in es_all):
            _dash_hull_ranges(f, sorted(mine, key=lambda r: r[0]))
    # A shared letter's one range over every panel, by key.
    shared = []
    for h in recs:
        if not h["shared"]:
            continue
        p0, i0 = (int(v) for v in h["at"][0])
        e0 = figs[p0]._dash_hull_axes[i0]
        shared.append(((e0.get("name", "default"), e0["letter"]), h))
    for hkey, h in sorted(shared, key=lambda r: r[0]):
        made: dict = {}
        per: dict = {}
        for p, j in h["at"]:
            per.setdefault(int(p), []).append(
                figs[int(p)]._dash_hull_axes[int(j)])
        for p, es in per.items():
            _dash_hull_ranges(figs[p], [(hkey, es, h)], common=True,
                              made=made)
        if hkey in made:
            _dash_share_repoint([figs[p] for p in per], hkey[1], hkey[0],
                                made[hkey])


def _dash_finish_count_ticks(fig, refinish=False, skip=()):
    """Put twoway's ``#N`` ticks on every axis that asked for them, then
    give every axis its extent.

    Called once every layer is drawn and the ranges are restricted, in
    both modes.  An axis whose ticker (or whose xtick()/ytick() positions)
    is a placeholder from :func:`_dash_count_ticker` or
    :func:`_dash_default_ticker` gets twoway's ticks over the values the
    layers on its range draw joined with its range() values -- twoway
    places ``#N`` over the widened scale -- natscale on a linear or log
    axis, _tsnatscale on a date axis.  An axis with no finite value keeps
    no tick.

    Then the extent (WP-28 B2, WP-30 P1.3a): every axis spans the hull of
    its layers, its ticks, its label and tick positions (unless
    ``norescale``) and its range() values, padded by twoway's plot-region
    margin.  The order is the design: ticks over data and range() values
    first, the xmtick(#N) positions, the hull last.  The flow is the
    page's own ``dash_axis_group`` (ARCH-4 option B,
    :func:`_dash_axis_finish_run`); Python writes the models.  The entries
    are kept on the figure (``_dash_count_entries``, the counted axes;
    ``_dash_hull_axes``, every axis), so a by() graph's panels can be
    ticked and ranged again over all their data
    (:func:`_dash_common_count_ticks`).

    With *refinish* (after a filter move, :func:`_dash_refinish_axes`)
    the same chain runs over the rows the move kept, updating the ticks
    and ranges in place; the D-21e forms hold (``hold``).  *skip* names the
    letters a by() graph shares: their ticks and range are left to
    :func:`_dash_common_count_ticks`.
    """
    _dash_clear_off_fill(fig)
    entries = _dash_count_axes(fig, every_axis=True, refinish=refinish)
    for e in entries:
        if e["letter"] in (skip or ()):
            e["skip"] = True
    counted = [e for e in entries
               if e["base"] is not None or e["every"] is not None]
    fig._dash_count_entries = counted
    fig._dash_hull_axes = entries
    # Ticks over the data and range() values, the xmtick(#N) positions
    # (WP-31 D1), then the hull: the page's dash_axis_group.
    _dash_axis_finish_run([fig], skip, refinish)
    # D80 batch 2: an emptied minmax axis's labels, after its hull.
    _dash_minmax_empty_labels(counted)
    # Each default base at twoway's clamp, from the scale just made
    # (WP-30 P1.17b); a by() graph's shared letters again after the share.
    _dash_finish_auto_bases(fig)
    # WP-31 D1: ##N from the majors just placed, over the scale just made.
    _dash_finish_minor_ticks(fig)
    # WP-31 D7: a noextend axis ends at its first and last tick.
    _dash_axis_bounds(fig, entries)
    # WP-44 AX-14: a nogextend grid ends at the other axis's scale.
    _dash_grid_nogextend(fig, entries)


def _dash_nogextend_grids(fig, letter, name="default"):
    """The grids of *fig* tagged nogextend whose lines run along axis
    *letter* of range *name*: a y grid's (horizontal lines) run along x
    (WP-44 AX-14)."""
    from bokeh.models import Grid
    out = []
    for g in list(getattr(fig, "center", None) or ()):
        if not isinstance(g, Grid) or not getattr(g, "_dash_nogextend",
                                                   False):
            continue
        along = "x" if g.dimension == 1 else "y"
        rn = g.x_range_name if along == "x" else g.y_range_name
        if along == letter and str(rn or "default") == str(name):
            out.append(g)
    return out


def _dash_grid_nogextend(fig, entries=None):
    """End each grid tagged nogextend at the scale of the axis its lines
    run along -- the hull of its layers and ticks before the plot-region
    margin -- as twoway draws ``ylabel(, grid nogextend)`` (measured:
    test/fixtures/tick_style_truth.json ``ax14_grid_nogextend``: the y
    gridlines run from the x data minimum, 1760, to the last x tick, 5000,
    not to the plot region's edges), through ``Grid.cross_bounds``, in
    data units (WP-44 AX-14).  Run after every finish in both modes; the
    bounds are the page's own ``dash_grid_nogextend``, run on stand-ins
    for the grids."""
    margins = getattr(fig, "_dash_margin", None) or {}
    for e in (entries if entries is not None
              else getattr(fig, "_dash_hull_axes", None) or ()):
        letter, name = e.get("letter"), e.get("name", "default")
        grids = _dash_nogextend_grids(fig, letter, name)
        if not grids:
            continue
        rng = (getattr(fig, letter + "_range", None) if name == "default"
               else getattr(fig, "extra_%s_ranges" % letter, {}).get(name))
        try:
            lo, hi = _dash_range_hull(
                rng, "log" if e.get("kind") == "log" else None,
                margin=margins.get(letter))
        except (AttributeError, TypeError, ValueError):
            continue
        if not (math.isfinite(lo) and math.isfinite(hi)):
            continue
        # the page's dash_grid_nogextend on stand-ins for the grids
        _r, (_a, mods, _lo, _hi) = _dash_js_after(
            "dash_grid_nogextend", {"nogx": list(range(len(grids)))},
            [DashStandIn(cross_bounds=None) for _g in grids],
            float(lo), float(hi))
        for g, m in zip(grids, mods):
            if m["cross_bounds"] is not None:
                g.cross_bounds = tuple(m["cross_bounds"])


def _dash_axis_major_ticks(ax):
    """The finished major ticks of *ax*: its FixedTicker's, or the base
    FixedTicker under the CustomJSTickers xtick() and xmtick() install;
    None for any other ticker (WP-31 D7)."""
    from bokeh.models.tickers import CustomJSTicker, FixedTicker
    t = getattr(ax, "ticker", None)
    for _ in range(8):
        if isinstance(t, FixedTicker):
            return [float(v) for v in (t.ticks or ())]
        if isinstance(t, CustomJSTicker):
            t = dict(t.args or {}).get("base")
            continue
        return None
    return None


def _dash_axis_bounds(fig, entries=None):
    """Bound an axis tagged ``noextend`` to its first and last tick within
    its scale (measured: test/fixtures/axis_look_truth.json
    ``sc_noextend``), in the axis's data units (WP-31 D7).  Run after
    every finish in both modes.  The bounds are the page's own
    ``dash_axis_bounds``, run on stand-ins for the axis and its ticker;
    Python finds the axis, its scale and its ticks."""
    margins = getattr(fig, "_dash_margin", None) or {}
    for e in (entries if entries is not None
              else getattr(fig, "_dash_hull_axes", None) or ()):
        ax = e.get("ax")
        if not getattr(ax, "_dash_noextend", False):
            continue
        letter, name = e.get("letter"), e.get("name", "default")
        rng = (getattr(fig, letter + "_range", None) if name == "default"
               else getattr(fig, "extra_%s_ranges" % letter, {}).get(name))
        try:
            lo, hi = _dash_range_hull(
                rng, "log" if e.get("kind") == "log" else None,
                margin=margins.get(letter))
        except (AttributeError, TypeError, ValueError):
            continue
        if not (math.isfinite(lo) and math.isfinite(hi)):
            continue
        # the page's dash_axis_bounds on stand-ins for the axis and its
        # ticker (ARCH-4 option B)
        _r, (_a, mods, _lo, _hi) = _dash_js_after(
            "dash_axis_bounds", {"noext": 0, "noext_ticks": 1},
            [DashStandIn(bounds=None), DashStandIn(
                ticks=[float(t) for t in _dash_axis_major_ticks(ax) or ()])],
            float(lo), float(hi))
        b = mods[0]["bounds"]
        ax.bounds = tuple(b) if isinstance(b, list) else b


def _dash_common_count_ticks(figs, letters=("x", "y")):
    """Tick a by() graph's panels on one scale, and give them one extent,
    as twoway does.

    twoway's by() ticks every panel over ALL the panels' data (measured
    24sep2026: `twoway scatter mpg weight, by(foreign) ylabel(#5)' draws
    10(10)40 on both panels, whose own data run 12-34 and 14-41, and both
    panels' scales run 12 to 41).  Each counted axis (``#N`` or a default
    axis) is ticked again over the minimum and maximum of that axis (with
    its range() values) in every panel; a panel that draws nothing takes
    the same ticks.  Then every range of a shared letter -- the second
    ranges too (WP-30 P1.3a) -- spans one hull, the union of every panel's
    hull and data, fits included (`by(foreign) yscale(range(0))': both
    panels 0 to 41), as ONE Range1d object (``made``) updated in place.
    Called in both modes once every panel of the graph is drawn, through
    :func:`_dash_share_by_scales`, and after every filter move through
    :func:`_dash_refinish_axes`.  *letters* are the axes the panels share
    (a rescaled one is ticked and hulled per panel, WP-29 P0.2).  The flow
    is the page's own ``dash_axis_group`` over the panels
    (:func:`_dash_axis_finish_run`, ARCH-4 option B); Python writes the
    models.
    """
    figs = list(figs or ())
    refin = any(e.get("refinish") for f in figs
                for e in getattr(f, "_dash_hull_axes", None) or ())
    _dash_axis_finish_run(figs, letters, refin)
    # The panels' default bases from the common scale (WP-30 P1.17b), and
    # their ##N minor ticks from the common majors (WP-31 D1).
    for f in figs:
        _dash_finish_auto_bases(f)
        _dash_finish_minor_ticks(f)
        _dash_axis_bounds(f)


def _dash_share_repoint(figs, letter, name, rng):
    """Point every count and hull entry of *letter* on range *name* at *rng*."""
    for f in figs:
        for attr in ("_dash_count_entries", "_dash_hull_axes"):
            for e in getattr(f, attr, None) or ():
                if e.get("letter") == letter \
                        and e.get("name", "default") == name:
                    e["rng"] = rng


def _dash_assign_axis_ranges(fig, renderers, options, annotations=()):
    """Put one layer's renderers on the secondary range(s) its yaxis()/xaxis()
    name -- if the figure has them.  A throwaway redraw figure has none.

    *annotations* are the models the layer added to ``fig.center`` beside
    its renderers -- its marker labels, a pcarrow's heads.  They were left
    on the primary range, so ``(scatter price weight, yaxis(2) mlabel(make))``
    put every label where the left axis reads the price, off its point.
    """
    from bokeh.models import ColorBar, Legend
    # A layer moves to the range of its lowest axis when that is 2-9 and
    # the figure has it (WP-31 C10c); a layer on axis 1 among others is on
    # the one scale they share, and an axis tied to axis 1 IS the first
    # range (_dash_add_secondary_axes), so nothing moves (WP-31 C10b).
    # Axes tied to each other share the lowest one's name.
    names = {}
    for letter in ("y", "x"):
        n = _dash_axis_no(options, letter)
        nm = f"{letter}{n}"
        if n < 2 or nm not in getattr(fig, f"extra_{letter}_ranges"):
            continue
        nm = _dash_range_canonical(fig, letter, nm)
        if nm != "default":
            names[letter] = nm
    use_y2, use_x2 = names.get("y"), names.get("x")
    if not (use_y2 or use_x2):
        return
    # A legend or a colour bar is placed on the screen, not at data
    # coordinates: the figure's legend is made by whichever layer draws
    # first, and is not that layer's.
    placed = [m for m in (annotations or ())
              if not isinstance(m, (Legend, ColorBar))]
    for r in list(renderers) + placed:
        try:
            if use_y2:
                r.y_range_name = use_y2
            if use_x2:
                r.x_range_name = use_x2
        except AttributeError:
            pass


def _dash_auto_grid_cols(n, figures=None):
    """Columns of the ``layout(auto)`` grid for *n* items, in both modes.

    ``ceil(sqrt(n))``, aware of the proportions the figures have: when any
    figure in *figures* (``{key: figure}``) is at least three times as wide
    as it is tall every item takes a row of its own, and at 1.8 times the
    grid has one column fewer, so a dashboard of wide figures is not
    squeezed into narrow cells.  The saved page applied this and the served
    app did not: measured at 4ede074, four graphs drawn xsize(12) ysize(3)
    were one column of four saved and a 2 x 2 grid served.

    Args:
        n:       How many items the grid holds.
        figures: The dashboard's figures; ``aspect_ratio`` is width/height.

    Returns:
        The column count, at least 1.
    """
    if n <= 0:
        return 1
    cols = math.ceil(math.sqrt(n))
    ratios = []
    for f in (figures or {}).values():
        if getattr(f, "aspect_ratio", None):
            ratios.append(float(f.aspect_ratio))
        elif getattr(f, "sizing_mode", None) == "fixed" and \
                getattr(f, "width", None) and getattr(f, "height", None):
            # WP-45 VF-4: a figure at its xsize()/ysize() box.
            ratios.append(float(f.width) / float(f.height))
    if ratios:
        widest = max(ratios)
        if widest >= 3.0:
            cols = 1
        elif widest >= 1.8:
            cols = max(1, cols - 1)
    return max(1, cols)


def _dash_linked_views(figures, source):
    """Each view over *source* in *figures*, with the rows it owns.

    Read once, before any filter moves, while *source* still holds every row:
    a view's positions then name its own rows through the source's ``index``
    column (row labels).  Only IndexFilter views are listed, the only kind
    the served app builds (_dash_layer_source).  A filter several renderers
    draw through is listed once.

    Args:
        figures: The figures, each with ``.renderers``.
        source:  The link group's shared ColumnDataSource.

    Returns:
        ``[(IndexFilter, frozenset of row labels)]``.
    """
    labels = list(source.data.get("index", []))
    n = len(labels)
    out, seen = [], set()
    for fig in figures:
        for r in getattr(fig, "renderers", []):
            if getattr(r, "data_source", None) is not source:
                continue
            flt = getattr(getattr(r, "view", None), "filter", None)
            if not isinstance(flt, IndexFilter) or flt.indices is None:
                continue
            if id(flt) in seen:
                continue
            seen.add(id(flt))
            out.append((flt, frozenset(labels[i] for i in flt.indices
                                       if 0 <= i < n)))
    return out


def _dash_tab_grid(names, layout, cell_of):
    """One tab's grid rows (WP-31 D14): *names* in a ``rows cols`` grid or
    ``name:row,col`` placement when *layout* is one (``_dash_parse_tabs``
    has read it whole), else the ceil(sqrt(n)) grid tabs have always had.
    *cell_of* maps a name to its cell, or None for one with nothing to draw.
    Both renderers build their tabs through ``_dash_tab_panels`` and so
    through this."""
    if layout:
        dims = _dash_grid_dims(layout)
        placement = {} if dims else _dash_placement_map(layout, set(names))
        if dims:
            rows_n, cols_n = dims
        else:
            rows_n = max((r for r, _ in placement.values()), default=0) + 1
            cols_n = max((c for _, c in placement.values()), default=0) + 1
        rest = [n for n in names if n not in placement]
        if len(rest) > rows_n * cols_n - len(placement):
            rows_n += math.ceil((len(rest) - (rows_n * cols_n - len(placement)))
                                / max(1, cols_n))
        slots = [[None] * cols_n for _ in range(rows_n)]
        for nm, (r, c) in placement.items():
            if slots[r][c] is None:
                slots[r][c] = cell_of(nm)
        free = [(r, c) for r in range(rows_n) for c in range(cols_n)
                if (r, c) not in placement.values()]
        for nm in rest:
            r, c = free.pop(0)
            slots[r][c] = cell_of(nm)
        return slots
    items = [c for c in (cell_of(n) for n in names) if c is not None]
    cn = max(1, math.ceil(math.sqrt(len(items))))
    rows = [items[i:i + cn] for i in range(0, len(items), cn)]
    while rows and len(rows[-1]) < cn:
        rows[-1].append(None)
    return rows


def _dash_bs_grid_cells(rows):
    """``[(name, row, col, row_span, col_span), ...]`` for bs *rows*.

    Where the saved page's markup puts each cell at its large breakpoint:
    every bs row is a ``.db-row{flex-wrap:wrap}`` of ``db-col-lg-N`` cells,
    so it starts a new line, and within it the cells run left to right and
    a cell whose span would carry the row past 12 columns starts the next
    line -- flex-wrap.  A row with no cells takes no line; the saved page
    writes none for it.  Rows and columns are 0-based, as a GridBox reads
    them.

    Args:
        rows: What ``_dash_parse_bs_layout`` returns.

    Returns:
        One ``(name, row, col, 1, span)`` a cell, in the order given.
    """
    cells = []
    line = 0
    for bs_row in rows or []:
        used = 0
        for name, span in bs_row:
            span = min(_DASH_BS_COLUMNS, max(1, int(span)))
            if used + span > _DASH_BS_COLUMNS:
                line += 1
                used = 0
            cells.append((name, line, used, 1, span))
            used += span
        if bs_row:
            line += 1
    return cells


def _dash_bs_grid_css():
    """The served ``layout(bs)`` grid's own stylesheet: the saved page's
    half rows and KPI cell heights, between 768 and 991 px wide.

    BokehJS writes a GridBox child's place as a ``:host`` rule inside the
    child's OWN shadow root (``parent_style``): a normal declaration, not
    ``!important``.  The child's host element sits inside the GRID's shadow
    root -- ``css_classes`` land on an element the grid's own stylesheet can
    select as ``:host > .cls`` -- and CSS Cascade Level 5 gives a normal
    rule from that OUTER encapsulation context precedence over one from the
    child's inner context, before specificity is even compared.  So a plain
    ``:host > .db-bs-cell { grid-row: auto; }`` on the grid overrides
    Bokeh's explicit placement without ``!important`` (measured 25sep2026,
    Bokeh 3.9.0, headless Chrome, through test/responsive_probe.py: a
    GridBox of span-3 KPI cards went from four across at every width to two
    per line at 768-991 px and back to four at 1440, with 130px cells).
    Built only from the module's own constants (BR-10.8); the result
    matches ``re.fullmatch(r"[\\w\\s:{}().;>,\\-!@/]+", css)``.

    Returns:
        The CSS text, appended to the grid's ``stylesheets`` as one
        ``InlineStyleSheet``.
    """
    below = _DASH_BS_LG_FROM_PX - 0.02
    parts = [
        "@media (min-width: %dpx) and (max-width: %.2fpx) { "
        ":host > .db-bs-cell { grid-row: auto; } "
        % (_DASH_BS_STACK_BELOW_PX, below)
    ]
    for n in range(1, _DASH_BS_COLUMNS + 1):
        parts.append(":host > .db-col-md-%d { grid-column: auto / span %d; } "
                     % (n, n))
    parts.append(":host > .db-bs-first { grid-column-start: 1; } } ")
    for k, px in _DASH_KPI_CELL_MIN_PX:
        parts.append(":host > .db-cell-h-%s { min-height: %dpx; } " % (k, px))
    narrow = _DASH_BS_STACK_BELOW_PX - 0.02
    parts.append(
        "@media (max-width: %.2fpx) { :host > .db-cell-h-sm, "
        ":host > .db-cell-h-md, :host > .db-cell-h-lg { min-height: %dpx; } }"
        % (narrow, _DASH_KPI_CELL_MIN_NARROW_PX))
    return "".join(parts)


def _dash_bs_grid(rows, cell_of, kpi_names=()):
    """The served ``layout(bs)`` grid: a GridBox of 12 equal columns.

    *rows* is what ``_dash_parse_bs_layout`` returns and *cell_of(name)* the
    renderable a registered name owns, or None -- ``_dash_layout_cell``, the
    resolver the other grids and the tab panels use.  Each renderable sits
    where ``_dash_bs_grid_cells`` puts it, which is where the saved page's
    markup puts it at its large breakpoint.  Unlike that markup it keeps
    those spans, narrowing, down to a 768 px window, and below that stacks
    every item into one column, as the saved page does (_dash_reflow;
    dash.sthlp says so).  Between 768 and 991 px it takes the saved page's
    md half rows and KPI cell minimum heights (WP-28 E14): each placed
    child carries the saved page's own classes (``_dash_bs_cell_classes``)
    and the grid carries one stylesheet built from them
    (``_dash_bs_grid_css``) that turns Bokeh's explicit placement into the
    same flex-wrap reflow the saved markup gets for free.

    A name with no renderable takes no columns, as the saved page leaves it
    out of its row.  A name the spec places twice keeps its first cell and
    the repeat draws nothing, its columns left empty: the saved page writes
    the same component twice, and Bokeh fills only the first element with
    that id.  A grid row that only repeats occupy is closed up, as a line of
    the saved page's empty copies of a graph has no height -- so however
    often a name is repeated, the grid has no more rows than items.  A
    figure keeps its own toolbar, as it does embedded on its own in the
    saved page -- this is not a gridplot.

    Args:
        rows:      ``[[(name, span), ...], ...]``.
        cell_of:   ``name -> renderable or None``; called once a name.
        kpi_names: Names that are KPI cards, for the cell-height class.

    Returns:
        The GridBox; it has no children when nothing could be placed.
    """
    from bokeh.models import GridBox, InlineStyleSheet
    cell = {}
    kept = []
    for bs_row in rows or []:
        keep = []
        for name, span in bs_row:
            if name not in cell:
                cell[name] = cell_of(name)
            if cell[name] is not None:
                keep.append((name, span))
        kept.append(keep)
    # Which bs row (index into `kept`) each cell _dash_bs_grid_cells emits
    # came from -- same nested order, so the k-th origin matches the k-th
    # cell -- so "first" (TR-10.7) can be decided per bs row, not per
    # wrapped grid line.
    origins = [ri for ri, bs_row in enumerate(kept) for _n, _s in bs_row]
    placed = []
    done = set()
    row_seen = set()
    for k, (name, r, c, r_span, c_span) in enumerate(_dash_bs_grid_cells(kept)):
        if name in done:
            continue
        done.add(name)
        ri = origins[k]
        first = ri not in row_seen
        row_seen.add(ri)
        placed.append((name, cell[name], r, c, r_span, c_span, first))
    line_of = {r: i for i, r in enumerate(sorted({p[2] for p in placed}))}
    children = []
    for name, m, r, c, r_span, c_span, first in placed:
        m.css_classes = list(m.css_classes) + _dash_bs_cell_classes(
            c_span, name in kpi_names, first)
        children.append((m, line_of[r], c, r_span, c_span))
    grid = _dash_reflow(GridBox(children=children,
                                cols=[_DASH_BS_TRACK] * _DASH_BS_COLUMNS,
                                spacing=_DASH_BS_GUTTER_PX,
                                sizing_mode="stretch_width"))
    grid.stylesheets = list(grid.stylesheets) + [
        InlineStyleSheet(css=_dash_bs_grid_css())]
    return grid
#: Plot KEYS that name a dataset column: one tuple for the saved column
#: lists, the served app and the embed plan (WP-29 P0.11).  The served
#: placeholder listed five of them, so a paired-coordinate layer's columns
#: were missing from it.
#: WP-31 D6: the plot keys that name a column drawn on each axis, for
#: minmax over every layer (:func:`_dash_axis_layer_values`): the scatter
#: and line keys, rarea/rbar/rcap's yvar1/yvar2, the pc types' y1var..x2var
#: and a multi-y layer's yvars.
_DASH_AXIS_VAR_KEYS = {
    "x": ("xvar", "x1var", "x2var"),
    "y": ("yvar", "yvars", "yvar1", "yvar2", "y1var", "y2var")}

#: The axis label and tick options: _gs_parse_and_log_tickset.ado (1.1.1)
#: :18 (stage 1, starred) and Options :265-283 (stage 2, no ``*``).
#: labelminlen and labelkeepleadingzero are lower case there: no
#: abbreviation.
_DASH_AXLABEL_SUBOPT_TABLE = (
    _dash_so_stage(1, True, (
        ("add", "add", "w"), ("custom", "custom", "w"),
        ("norescale", "norescale", "w")))
    + _dash_so_stage(2, False, (
        ("noticks", "notick", "w"), ("ticks", "tick", "w"),
        ("nolabels", "nolab", "w"), ("labels", "labels", "w"),
        ("noshowlabels", "noshowlab", "w"), ("showlabels", "showlab", "w"),
        ("novaluelabels", "noval", "w"), ("valuelabels", "val", "w"),
        ("angle", "ang", "a"), ("alternate", "alt", "w"),
        ("altgap", "altgap", "a"), ("style", "sty", "a"),
        ("tstyle", "tsty", "a"), ("tlength", "tl", "a"),
        ("tposition", "tp", "a"), ("labgap", "labgap", "a"),
        ("tlstyle", "tlsty", "a"), ("tlwidth", "tlw", "a"),
        ("tlcolor", "tlc", "a"), ("tlpattern", "tlp", "a"),
        ("labstyle", "labsty", "a"), ("labsize", "labs", "a"),
        ("labcolor", "labc", "a"), ("labjustification", "labj", "a"),
        ("labalignment", "laba", "a"), ("nopgmgrid", "nopgmgrid", "w"),
        ("pgmgrid", "pgmgrid", "w"), ("nogrid", "nog", "w"),
        ("grid", "g", "w"), ("gstyle", "gs", "a"),
        ("nogextend", "nogex", "w"), ("gextend", "gex", "w"),
        ("nogmin", "nogmin", "w"), ("gmin", "gmin", "w"),
        ("nogmax", "nogmax", "w"), ("gmax", "gmax", "w"),
        ("glstyle", "gls", "a"), ("glwidth", "glw", "a"),
        ("glcolor", "glc", "a"), ("glpattern", "glp", "a"),
        ("format", "for", "a"), ("axis", "ax", "a"),
        ("labelminlen", "labelminlen", "a", "I"),
        ("labelkeepleadingzero", "labelkeepleadingzero", "w"),
        ("custom", "custom", "w"))))

#: xscale()/yscale(): _gs_parse_and_log_axoptions.ado (1.0.4) :19-32
#: (stage 1), the repeated Range :46/:56 (stage 2), FAKE :74.  S10 keys the
#: Mata merge with it only; S31 re-measures it before refusing with it.
_DASH_AXSCALE_SUBOPT_TABLE = (
    _dash_so_stage(1, True, (
        ("nolog", "nolog", "w"), ("log", "log", "w"),
        ("noatanh", "noatanh", "w"), ("atanh", "atanh", "w"),
        ("nologit", "nologit", "w"), ("logit", "logit", "w"),
        ("nolog1m", "nolog1", "w"), ("log1m", "log1", "w"),
        ("alternate", "alt", "w"), ("style", "sty", "a"),
        ("titlegap", "titleg", "a"), ("outergap", "outerg", "a"),
        ("noline", "noli", "w"), ("line", "li", "w"),
        ("noextend", "noex", "w"), ("extend", "ex", "w"),
        ("nofextend", "nofex", "w"), ("fextend", "fex", "w"),
        ("lstyle", "lst", "a"), ("lcolor", "lc", "a"),
        ("lwidth", "lw", "a"), ("lpattern", "lp", "a"),
        ("on", "on", "w"), ("off", "off", "w"),
        ("nofillspace", "nofill", "w"), ("fillspace", "fill", "w"),
        ("ring", "ring", "a", "R"), ("noreverse", "norev", "w"),
        ("reverse", "rev", "w"), ("axis", "ax", "a")))
    + _dash_so_stage(2, True, (("range", "r", "r"),)))

#: The axis-label sub-options the renderer draws.
# WP-30 P1.18b: add unions the listed values with the default ticks.
# WP-30 P1.18a: the label and tick look.
# WP-31 D6: the stylable sub-options.
# WP-44 AX-8: drawn.
# WP-44 AX-8/AX-14: drawn (the style names through
# _dash_axis_styles_expand).
_DASH_AXLABEL_HONOURED = frozenset({
    # BEGIN table _DASH_AXLABEL_HONOURED (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "format", "labsize", "angle", "grid", "nogrid", "valuelabels",
    "novaluelabels", "norescale", "add", "labels", "nolabels", "ticks",
    "noticks", "labcolor", "tlength", "tposition", "labgap", "labjustification",
    "labalignment", "alternate", "altgap", "tlwidth", "tlcolor", "tlpattern",
    "glwidth", "glcolor", "glpattern", "gmin", "nogmin", "gmax", "nogmax",
    "gextend", "custom", "showlabels", "noshowlabels", "pgmgrid", "nopgmgrid",
    "labelminlen", "style", "tstyle", "labstyle", "gstyle", "tlstyle",
    "glstyle", "nogextend",
    # END table _DASH_AXLABEL_HONOURED
})


def _dash_is_axis_title_option(option):
    """True for the option names an axis title is read under: xtitle(),
    ytitle(), dash's internal axis-2 keys and the axis-3..9 forms
    (WP-44 AX-13)."""
    o = str(option)
    return o in ("xtitle", "ytitle", "xtitle2", "ytitle2") or bool(
        re.fullmatch(r"[xy]title\(axis\([3-9]\)\)", o))


def _dash_style_axis_titles(fig, graph_opts, seen=None, key=""):
    """xtitle()/ytitle() size() and color() on the axis titles; the text
    was set by _dash_axis_labels, which also names the rest.  The figure's
    own axes only: the generated app adds a yaxis(2)/xaxis(2) axis before
    this runs and the saved renderer after, so the second axis's title was
    styled by xtitle() when served and not when saved."""
    for opt, axes, rattr in (("xtitle", fig.xaxis, "x_range_name"),
                             ("ytitle", fig.yaxis, "y_range_name")):
        raw = (graph_opts or {}).get(opt, "")
        if not raw:
            continue
        _, opts = _parse_textbox_opt(raw)
        if not opts:
            continue
        # The sub-options for _dash_axis_title_look, which draws the rest
        # once every axis is on its final side (Python attributes, never
        # serialised; WP-44 AX-13).
        for ax in _dash_primary_axes(axes, rattr):
            ax._dash_title_opts = dict(opts)
            ax._dash_title_option = opt
        # Resolved once, so a refused value is named once; None keeps the
        # scheme's axis title, as _dash_figure_title keeps its heading (it
        # fell back on 13px and #000000).  The figure's own axis only: a
        # second axis's title is ytitle2()'s (see _dash_primary_axes).
        _prim = list(_dash_primary_axes(axes, rattr))
        px = _textbox_size(
            opts, _prim[0].axis_label_text_font_size if _prim else None,
            OptionTranslator.size_ref_of(fig), f"{opt}(size)")
        # D80 batch 14: the title's colours noted box or not, on its own
        # key, which _dash_axis_title_label's box reads too.
        _dash_textbox_colour_notes(
            opt, opts, getattr(fig, "_dash_scheme_colours", None))
        colour, alpha = _textbox_color(
            opts, None,
            base=_prim[0].axis_label_text_color if _prim else None,
            colours=getattr(fig, "_dash_scheme_colours", None),
            with_alpha=True, option=f"{opt}(color)")
        for ax in _prim:
            if px is not None:
                ax.axis_label_text_font_size = px
            if colour is not None:
                ax.axis_label_text_color = colour
            if alpha is not None:
                ax.axis_label_text_alpha = alpha


def _dash_tb_orient(word):
    """The counter-clockwise angle (radians) twoway's tb_orientstyle
    *word* turns a text by -- horizontal 0, vertical (reads upward, SVG
    rotate(-90)) pi/2, rvertical -pi/2, rhorizontal pi
    (axis_title_truth.json ax13_or_*) -- or None for a word twoway does
    not read.  The one lookup of :data:`_DASH_ADDED_TEXT_ORIENT` an axis
    title makes (WP-44 AX-13), by tb_orientstyle's reading of the word
    (:func:`_dash_style_word`: ``vertic`` is vertical; WP-45 ST-2)."""
    return _DASH_ADDED_TEXT_ORIENT.get(
        _dash_style_word("tb_orientstyle", word))


def _dash_axis_title_screen_pad(padding, angle):
    """A Label's *padding* (its own frame: left, right, top, bottom) as the
    screen sides it lies on once BokehJS turns the Label by *angle* (a
    multiple of a right angle; BokehJS rotates the canvas by -angle and
    draws the box in the turned frame).  Returns a dict of the four
    screen sides (WP-44 AX-13)."""
    if isinstance(padding, dict):
        p = {k: padding.get(k, 0) for k in ("left", "right", "top",
                                             "bottom")}
    else:
        p = dict.fromkeys(("left", "right", "top", "bottom"),
                          int(padding or 0))
    t = -float(angle or 0.0)
    c, s = int(round(math.cos(t))), int(round(math.sin(t)))
    # Canvas directions (y down) of the frame's sides, turned by t.
    dirs = {"left": (-1, 0), "right": (1, 0), "top": (0, -1),
            "bottom": (0, 1)}
    names = {(-1, 0): "left", (1, 0): "right", (0, -1): "top",
             (0, 1): "bottom"}
    out = {}
    for side, (x, y) in dirs.items():
        out[names[(c * x - s * y, s * x + c * y)]] = p[side]
    return out


def _dash_axis_title_label_pad(screen, angle):
    """The inverse of :func:`_dash_axis_title_screen_pad`: the Label
    padding that puts *screen*'s sides on the screen at *angle*."""
    probe = _dash_axis_title_screen_pad(
        {"left": "left", "right": "right", "top": "top",
         "bottom": "bottom"}, angle)
    return {own: int(round(float(screen.get(scr, 0) or 0)))
            for scr, own in probe.items()}


def _dash_axis_title_label(fig, ax, side, opts, scheme, option, angle,
                           scale=1.0, room=True):
    """Draw axis *ax*'s title as a ``Label`` in its side panel, directly
    outside the axis (WP-44 AX-13): the way an axis title draws a box,
    fixed width()/height() or margin(), none of which a Bokeh axis title
    has.  A Label in a side panel gets that panel's slot, sized to its box
    turned by its angle, and is drawn unclipped (WP-43 LT-18,
    :func:`_dash_textbox_label`), so the right-hand title reads upward
    with its box.  margin() is in screen sides, as twoway draws it
    (ax13_margin_l5: the title and the plot region move 144 units right),
    turned into the Label's own frame.  Styled by
    :func:`_dash_textbox_style` from the axis's look; the axis keeps no
    title; an explicit margin() also grows the figure's border on that
    side by the margin times *scale* (scale()).  With *room* (not under
    by(), whose panels' axes are drawn apart) the axis keeps its title's
    room and the Label takes the title's place in it
    (:func:`_dash_axis_title_room`); else the axis keeps no title.  A
    width()/height() box is fitted in the page (:func:`_dash_text_box_fit`):
    with *room*, a quarter-turned title's slot is sized across its axis
    from height(), not width(), with no alignment() its text keeps the
    top of a y title's turned box and the bottom of an x title's, and
    with no justification() it is centred along the box, as twoway draws
    them (S3 batch 15).  Tagged
    ``["dash_axis_title_box", <option>]``.  The text is
    raw: the canvas-text pass finishes it.  Returns the Label."""
    from bokeh.models import Label, Node
    T = OptionTranslator
    o = opts or {}
    if angle is None:
        angle = math.pi / 2 if side in ("left", "right") else 0.0
    angle = float(angle)
    dim = "y" if side in ("left", "right") else "x"
    along = _DASH_AXTITLE_PLACE[dim].get(
        str(o.get("placement") or "").strip())
    if dim == "y":
        v = {"end": "top", "start": "bottom"}.get(along, "center")
        h = "left"
        x, y = 0, Node(target="frame", symbol=v)
    else:
        v = "bottom"
        h = {"end": "right", "start": "left"}.get(along, "center")
        x, y = Node(target="frame", symbol=h), 0
    m = Label(x=x, y=y, x_units="screen", y_units="screen",
              text=str(ax.axis_label), angle=angle,
              text_font=ax.axis_label_text_font,
              text_font_style=ax.axis_label_text_font_style,
              tags=["dash_axis_title_box", str(option)])
    if ax.axis_label_text_alpha is not None:
        m.text_alpha = ax.axis_label_text_alpha
    # The look the axis title has now (scheme, size(), color(), tstyle()
    # applied): size() and color() read again to the same values.
    _dash_textbox_style(m, {k: v2 for k, v2 in o.items() if k != "tstyle"},
                        fig, scheme, option,
                        base_size=ax.axis_label_text_font_size,
                        base_color=ax.axis_label_text_color)
    m.anchor = _dash_textbox_turned_anchor(angle, v, h)
    m.padding = _dash_axis_title_label_pad(
        _dash_axis_title_screen_pad(m.padding, 0.0), angle)
    fixed = {}
    for name in ("width", "height"):
        if o.get(name):
            try:
                fixed[name] = float(T.resolve_size(
                    str(o[name]), "gap", 0.0, T.size_ref_of(fig))) \
                    * T.PX_PER_PT
            except (ValueError, TypeError):
                _dash_style_note(f"{option}({name})", o[name], "size")
    if fixed:
        pad = m.padding
        w, hgt = fixed.get("width"), fixed.get("height")
        word = str(o.get("alignment", "") or "").strip()
        valign = {"top": "top", "bottom": "bottom", "baseline": "bottom"}.get(
            word, "middle")
        # S3 batch 15: twoway keeps the text at the top of a y title's box
        # as the title is turned (the left, on the right-hand title too),
        # alignment(bottom) and (baseline) as well, and at the bottom of an
        # x title's, height() growing the box from there
        # (axis_title_truth.json ax13_box_h10, ax13_y2box_h10,
        # ax13_xbox_h10, ax13_box_h10_al_bottom, _baseline); top and
        # middle are as named (ax13_xbox_h10_al_top, _middle).
        if dim == "y" and abs(angle - math.pi / 2) < 1e-9 and word in (
                "", "bottom", "baseline"):
            valign = "top"
        elif dim == "x" and abs(angle) < 1e-9 and word == "":
            valign = "bottom"
        if o.get("justification") not in ("left", "center", "right"):
            # S3 batch 15: justification()'s default centres the text
            # along the box, at the plain title's centre (ax13_box_w20,
            # ax13_xbox_w20, ax13_y2box_wh); a Label's own default is left,
            # which put it at the box's start.
            m.text_align = "center"
        _dash_text_box_fit(
            fig, m,
            None if w is None else w + pad["left"] + pad["right"],
            None if hgt is None else hgt + pad["top"] + pad["bottom"],
            valign,
            # S3 batch 15: a quarter-turned title's slot takes its box's
            # size across the axis (height()), not along it (width()).
            turn=bool(room and abs(math.sin(angle)) > 0.5))
    if o.get("margin"):
        # The margin moves the plot region as twoway moves it, also where
        # the figure's border, not the panel, sets the frame's edge
        # (BokehJS takes the larger): the border grows by the margin, only
        # ever added to, times scale() -- the post-pass scales the Label's
        # padding and not the border.
        scr = _dash_axis_title_screen_pad(m.padding, angle)
        grow = (scr["left"] + scr["right"] if dim == "y"
                else scr["top"] + scr["bottom"])
        attr = "min_border_" + {"above": "top", "below": "bottom"}.get(
            side, side)
        cur_b = getattr(fig, attr)
        if cur_b is None:
            cur_b = fig.min_border or 0
        setattr(fig, attr, int(round(cur_b + grow * float(scale or 1.0))))
        if not fixed and not ("box" in o and "nobox" not in o):
            _dash_axis_title_slot(m, angle, dim, along)
    cur = list(getattr(fig, side))
    at = next(i for i, a in enumerate(cur) if a is ax)
    setattr(fig, side, cur[:at + 1] + [m] + cur[at + 1:])
    if room:
        _dash_axis_title_room(fig, ax, m, side, angle, bool(fixed))
    else:
        ax.axis_label = None
    return m


def _dash_axis_title_room(fig, ax, label, side, angle, fit=False):
    """Keep axis *ax*'s title room for its side-panel *label* (D80 batch
    10), so the Label sits where the plain title sits and the plot keeps
    the plain title's place, as twoway draws a boxed or margined title
    where it draws the plain one (axis_title_truth.json ax13_box,
    ax13_xbox, ax13_box_ax2: the same title and plot region as ax13_plain
    and pic12_y2).  An axis with no title gets no standoff and no 3 px
    after its labels in the width scale (:func:`_dash_axis_pad_less`), so
    the Label sat the standoff and 3 px nearer the plot and the plot moved
    6 px (Chrome at 1200 px).  Now the axis keeps a blank title
    (:data:`_DASH_AXTITLE_BLANK`) whose room BokehJS and the width scale
    lay out as the plain title's, and the Label, in its own slot outside
    the axis, is drawn back across BokehJS's 3 px after the title
    (``x``/``y`` in screen px, which nothing scales).  A second axis whose
    standoff was never set takes the scheme's axis_title_gap, the gap
    twoway draws on every axis (ax13_box_ax2: 1 pt from the labels).

    A turned title's box is drawn with its padding turned but its slot
    sized from the padding as given (BokehJS TextAnnotationView._get_size),
    so the box's size across its axis less the slot's is added to the
    axis's standoff: twoway's box margin() across the axis widens the box
    toward the plot and moves the plot by the margin, and a margin along
    it moves neither (ax13_box_margin_l5, _r5, _t5, _b5,
    ax13_y2box_margin_l5, _r5).  A Label drawn from its inner edge (right
    and above) is moved toward the plot by the same.  Not for a box
    width()/height() fits in the page (*fit*), whose padding the page
    sets."""
    dim = "y" if side in ("left", "right") else "x"
    if "axis_label_standoff" not in ax.properties_with_values(
            include_defaults=False):
        gap = getattr(getattr(fig, "_dash_scheme", None)
                      or SchemeParser.fallback(), "axis_title_gap_px", None)
        if isinstance(gap, (int, float)) and math.isfinite(gap):
            ax.axis_label_standoff = int(round(gap))
    if not fit and isinstance(label.padding, dict):
        p = label.padding
        scr = _dash_axis_title_screen_pad(p, angle)
        across = ("left", "right") if dim == "y" else ("top", "bottom")
        e = int(sum(int(scr[s]) for s in across)
                - sum(int(p.get(s, 0) or 0) for s in across))
        if e:
            ax.axis_label_standoff = int(ax.axis_label_standoff or 0) + e
            if side == "right":
                label.x_offset = float(label.x_offset or 0.0) - e
            elif side == "above":
                label.y_offset = float(label.y_offset or 0.0) - e
    text, size = _DASH_AXTITLE_BLANK
    ax.axis_label = text
    ax.axis_label_text_font_size = size
    ax.axis_label_text_alpha = 0.0
    # Its size across the axis is its line's height, never its width
    # (none): a blank of no size across would drop the room.
    ax.axis_label_orientation = "parallel"
    pad = _DASH_BOKEH_AXIS_PAD_PX
    if side == "left":
        label.x = pad
    elif side == "right":
        label.x = -pad
    elif side == "below":
        label.y = pad
    else:
        label.y = -pad


def _dash_axis_title_slot(label, angle, dim, along):
    """Give an unboxed, turned axis-title *label* the slot its margin()
    draws (S3 batch 5).  BokehJS sizes a side-panel Label's slot from its
    turned text plus its padding as given -- left and right widen it,
    top and bottom heighten it (TextAnnotationView._get_size) -- but draws
    the padding in the Label's own turned frame, so at a quarter turn the
    margin across the axis drew a wider box in an unchanged slot and the
    plot did not move (measured in Chrome: ytitle("Y", margin(l+5)) kept
    the frame at 82 px; margin(t+5) moved it 43 px), where twoway moves
    the plot region by the margin across the axis and the title by the
    margin along it (axis_title_truth.json ax13_margin_l5, _r5: the plot
    144 units; _t5: the title 72 down, 144 at placement(n), the plot
    still; ax13_xor_margin_t5 and ax13_y2_margin_l5 likewise).  No box
    shows the padding, so the sides along the axis now carry the room
    across it (at the far side from an end the title is placed at, else
    half each), which BokehJS adds to the slot, and the margin along the
    axis is the Label's offset.  *dim* is the title's axis letter,
    *along* :data:`_DASH_AXTITLE_PLACE`'s word or None."""
    if abs(math.sin(float(angle or 0.0))) < 0.5:
        return
    scr = _dash_axis_title_screen_pad(label.padding, angle)
    if dim == "y":
        across, (lo, hi) = ("left", "right"), ("bottom", "top")
    else:
        across, (lo, hi) = ("top", "bottom"), ("left", "right")
    room = int(scr[across[0]]) + int(scr[across[1]])
    m_lo, m_hi = float(scr[lo]), float(scr[hi])
    if along == "end":
        fill = {lo: room, hi: 0}
        move = -m_hi
    elif along == "start":
        fill = {lo: 0, hi: room}
        move = m_lo
    else:
        fill = {lo: room // 2, hi: room - room // 2}
        move = (m_lo - m_hi) / 2.0
    new = {s: int(scr[s]) for s in across}
    new.update(fill)
    label.padding = _dash_axis_title_label_pad(new, angle)
    # Up for a y title (screen y grows down), right for an x title.
    if dim == "y":
        label.y_offset = float(label.y_offset or 0.0) + move
    else:
        label.x_offset = float(label.x_offset or 0.0) + move


def _dash_axis_title_look(fig, graph_opts, scheme=None, seen=None, key=""):
    """Draw every axis title's textbox sub-options (WP-44 AX-13), last in
    :func:`_dash_apply_axis_options`, when every axis -- the figure's own,
    axes 2-9 and an alternate twin, which carries the title -- is on its
    final side in both modes.  Each Axis carries the options it was
    titled with (``_dash_title_opts``, stamped by
    :func:`_dash_style_axis_titles` and :func:`_dash_add_secondary_axes`).

    Measured (test/fixtures/axis_title_truth.json): ``orientation()``
    turns the title (:func:`_dash_tb_orient`; a word twoway does not read
    prints its note and draws upright, ax13_or_bogus); ``placement()``
    moves it to an end of its axis (:data:`_DASH_AXTITLE_PLACE`);
    ``linegap()`` widens the line step by the gap; ``tstyle()`` takes the
    text box style's size and colour, under an explicit size()/color();
    ``justification()``, ``alignment()`` and, without a box, ``bmargin()``
    draw what the plain title draws and are taken in silence; the box
    words and ``margin()`` draw the title as a side-panel Label
    (:func:`_dash_axis_title_label`).  *seen*/*key* are the render's
    note set and the graph's name.  A right-hand title with no
    orientation() reads upward, as twoway draws it (WP-44 PIC-12)."""
    from bokeh.models import Axis
    T = OptionTranslator
    ref = T.size_ref_of(fig)
    # D80 batch 10: by()'s panels keep the Label route as it was (their
    # axes are hidden or drawn in the grid's cells, which read the axes'
    # titles).
    by_graph = bool(str((graph_opts or {}).get("by", "") or "").strip())
    for side in ("left", "right", "below", "above"):
        for ax in list(getattr(fig, side)):
            if not isinstance(ax, Axis):
                continue
            text = ax.axis_label
            if text is None or str(text) == "":
                continue
            o = getattr(ax, "_dash_title_opts", None) or {}
            if side == "right" and not o.get("orientation"):
                # WP-44 PIC-12: twoway writes every right-hand y title
                # rotate(-90), reading upward (axis_title_truth.json
                # pic12_*); Bokeh's "parallel" reads downward there.
                ax.axis_label_orientation = float(math.pi / 2)
            if not o:
                continue
            dim = "y" if side in ("left", "right") else "x"
            option = getattr(ax, "_dash_title_option", None) or (
                dim + "title")
            name = o.get("tstyle")
            if name:
                st = (scheme.textbox_style(str(name)) if scheme is not None
                      else None)
                if st is None:
                    _dash_warn_once(
                        ("textboxstyle", str(name)),
                        "dash: named style %s not found in class "
                        "textboxstyle, default attributes used"
                        % _dash_display(str(name)))
                    st = (scheme.textbox_style("body") if scheme is not None
                          else None)
                if st is not None:
                    if not o.get("size"):
                        ax.axis_label_text_font_size = st[0]
                    if not o.get("color"):
                        ax.axis_label_text_color = st[1]
            angle = None
            word = o.get("orientation")
            if word not in (None, ""):
                angle = _dash_tb_orient(word)
                if angle is None:
                    # twoway notes the word and draws the default,
                    # horizontal (ax13_or_bogus).
                    _dash_warn_once(
                        ("tb_orientstyle", str(word)),
                        "dash: named style %s not found in class "
                        "tb_orientstyle, default attributes used"
                        % _dash_display(str(word)))
                    # D80 batch 14: and in anglestyle after it when that
                    # class does not read the word either -- one of its
                    # names or abbreviations, or a number (dash_parse.mata
                    # _dash_orient_note; note_title_truth.json orient
                    # one|xtitle_*, one|ytitle_*).
                    if not _dash_style_word("anglestyle", str(word)) and \
                            not re.fullmatch(
                                r"[-+]?([0-9]+\.?[0-9]*|\.[0-9]+)"
                                r"([eE][-+]?[0-9]+)?", str(word).strip()):
                        _dash_warn_once(
                            ("tb_orientstyle", str(word), "anglestyle"),
                            "dash: named style %s not found in class "
                            "anglestyle, default attributes used"
                            % _dash_display(str(word)))
                    angle = 0.0
                ax.axis_label_orientation = float(angle)
            along = _DASH_AXTITLE_PLACE[dim].get(
                str(o.get("placement") or "").strip())
            if along is not None:
                ax.axis_label_align = along
            if o.get("linegap"):
                try:
                    gap = T.resolve_size(str(o["linegap"]), "line", 0.0, ref)
                except (ValueError, TypeError):
                    gap = None
                    _dash_style_note(f"{option}(linegap)", o["linegap"],
                                     "size")
                size_pt = T.css_to_pt(ax.axis_label_text_font_size)
                if gap is not None and size_pt:
                    ax.axis_label_text_line_height = \
                        1.0 + max(0.0, gap) / size_pt
            boxed = "box" in o and "nobox" not in o
            if boxed or o.get("width") or o.get("height") or \
                    o.get("margin"):
                _dash_axis_title_label(fig, ax, side, o if boxed else {
                    k: v for k, v in o.items()
                    if k not in _DASH_AXTITLE_BOX_WORDS or k in (
                        "width", "height")}, scheme, option, angle,
                    _dash_scale_factor(graph_opts) or 1.0,
                    room=not by_graph)

#: BokehJS's padding outside an axis's tick labels, in page px, at every
#: width (AxisView._oriented_labels_extent's 3).
_DASH_BOKEH_AXIS_PAD_PX = 3.0


#: xscale()/yscale() sub-options dash honours.
#: WP-44 AX-9: the no forms of the transform words twoway's graph fails
#: on draw the plain graph, as twoway draws them, so they are taken
#: silently (the words themselves are refused in dash.ado, ruling D75).
_DASH_SCALE_SUBOPTS = frozenset({
    # BEGIN table _DASH_SCALE_SUBOPTS (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "log", "reverse", "range", "noatanh", "nologit", "nolog1m",
    # END table _DASH_SCALE_SUBOPTS
})


def _dash_scale_spec(raw, option="", seen=None, key=""):
    """``{"log", "reverse", "values", "lo", "hi"}`` for an xscale()/yscale()
    value, every other sub-option named.  This used to warn for five tokens
    (noextend, extend, alt, fextend, nofextend) and drop the rest --
    noline, titlegap(), off -- in silence.

    Sub-options are compared under their canonical names
    (:func:`_dash_scale_name`), so ``r(0 100)`` is range() and ``rev`` is
    reverse, as twoway reads them (WP-28 B2; both were named as not
    implemented).  ``values`` are every value range() asks the axis to
    include (:func:`_parse_scale_range`); ``lo``/``hi`` their minimum and
    maximum, or None.
    """
    toks = _dash_by_tokens(str(raw or "").strip())
    names = [_dash_scale_name(t) for t in toks]
    if option:
        # xscale()/yscale() draw the look (WP-30 P1.18a); zscale() names it.
        honoured = (_DASH_SCALE_SUBOPTS | _DASH_SCALE_LOOK_SUBOPTS
                    if option in ("xscale", "yscale")
                    else _DASH_SCALE_SUBOPTS)
        _dash_report_suboptions(
            option, [t for t, n in zip(toks, names)
                     if n not in honoured], seen, key)
    vals = _parse_scale_range(raw or "", option or "scale")
    return {"log": "log" in names, "reverse": "reverse" in names,
            "values": vals,
            "lo": min(vals) if vals else None,
            "hi": max(vals) if vals else None,
            "look": _dash_scale_look(raw)}


def _dash_scale_look(raw):
    """The look an xscale()/yscale() value asks for (WP-30 P1.18a):
    ``off``, ``line_off`` (``noline`` without an ``lcolor()``, which
    re-enables the line in twoway), ``line_on``, the last ``lcolor()``,
    ``lwidth()``, ``lpattern()`` and ``titlegap()`` argument (or None) and
    ``alternate``.  ``off`` beside ``on`` in one copy is off, as twoway
    draws it.  ``fill`` is whether the last of ``fillspace`` and
    ``nofillspace`` in the copy is ``fillspace`` (WP-44 AX-7).  It never
    notes and never reads range(), so reading the look again prints no
    second note."""
    toks = _dash_by_tokens(str(raw or "").strip())
    names = [_dash_scale_name(t) for t in toks]
    _fills = [n for n in names if n in ("fillspace", "nofillspace")]
    out = {"off": "off" in names,
           "fill": bool(_fills) and _fills[-1] == "fillspace",
           "line_off": "noline" in names and "lcolor" not in names,
           "line_on": "line" in names,
           "lcolor": None, "lwidth": None, "lpattern": None,
           "titlegap": None, "alternate": "alternate" in names,
           # WP-31 D7: outergap(), lstyle() and the last extend word.
           "outergap": None, "lstyle": None, "noextend": None}
    for t, n in zip(toks, names):
        if n in ("lcolor", "lwidth", "lpattern", "titlegap", "outergap",
                 "lstyle") and "(" in t:
            out[n] = _dash_subopt_arg(t)
        elif n == "noextend":
            out["noextend"] = True
        elif n in ("extend", "fextend"):
            out["noextend"] = False
    return out


def _dash_apply_scale_ranges(fig, xspec, yspec, frame, xvar, yvar,
                             rescale=frozenset(), own_range=False):
    """Record xscale(range())/yscale(range()) and reverse on the figure.

    twoway decides an axis's extent once its layers are drawn: the hull of
    what they draw, the label and tick positions and every range() value
    (WP-28 B2).  This set an exact Range1d here, before any layer, so
    range(100) inverted mpg's axis (100 to 41), range(20 30) hid the data
    outside it and range(0) ended at the data's maximum.  Now the values
    are only recorded -- ``fig._dash_scale_values`` (``{"x": [...], "y":
    [...]}``, in the axis's own unit: epoch milliseconds on a date axis,
    converted from the variable's unit through ``_dash_axis_positions``,
    a value that is no date named) and ``fig._dash_scale_reverse`` -- for
    the hull :func:`_dash_finish_count_ticks` draws after the layers, in
    both modes.  ``reverse`` still flips the DataRange1d an axis with no
    explicit value keeps.

    *frame*, *xvar* and *yvar* are no longer read; both call sites pass
    them, and the signature is kept for them.

    *rescale* holds the letters a by() panel draws on its own scale
    (``_dash_by_rescale``, WP-29 P0.2): twoway does not apply range() on
    such an axis, so its values are dropped; reverse is kept.  The set is
    recorded as ``fig._dash_rescaled``.  *own_range* (a panel that is a
    graph of its own, graph combine's: :func:`_dash_panel_own_range`)
    keeps them, and is recorded as ``fig._dash_own_range``.
    """
    from bokeh.models import DataRange1d
    vals, rev = {}, {}
    for spec, attr, axis in ((xspec, "x_range", "x"),
                             (yspec, "y_range", "y")):
        given = spec.get("values")
        if given is None:
            given = [b for b in (spec.get("lo"), spec.get("hi"))
                     if b is not None]
        given = [float(v) for v in given]
        kind = _dash_axis_date_kind(fig, axis)
        if given and kind:
            # A value given for a date axis is a date in the variable's
            # unit: xscale(range(14977 14980)) bounded a %td axis in 1970.
            # One that is no date is named and left out.
            conv = _dash_axis_positions(given, kind)
            _dash_note_not_dates(
                axis + "scale(range)",
                [_fmt_num(b) for b, c in zip(given, conv) if c is None], kind)
            given = [c for c in conv if c is not None]
        vals[axis] = [v for v in given if math.isfinite(v)]
        rev[axis] = bool(spec.get("reverse"))
        if rev[axis] and isinstance(getattr(fig, attr), DataRange1d):
            getattr(fig, attr).flipped = True
    for letter in (() if own_range else frozenset(rescale or ())):
        vals[letter] = []
    fig._dash_own_range = bool(own_range)
    fig._dash_scale_values = vals
    fig._dash_scale_reverse = rev
    fig._dash_rescaled = frozenset(rescale or ())


def _dash_refline_margin(rng):
    """The (start, end) frame fractions *rng*'s ends lie beyond its hull,
    or None for a range no finisher padded (WP-30 P1.21b): S47's per-side
    pair, S21's single f, or the legacy 5% of the hull (0.05/1.1 of the
    range)."""
    if not hasattr(rng, "_dash_margin_f"):
        return None
    f = _dash_margin_pair(rng._dash_margin_f)
    return f if f is not None else (0.05 / 1.1, 0.05 / 1.1)


def _dash_refline_extents(fig):
    """Write each unextended reference line's ends on the axis it spans
    (WP-30 P1.21b, D-50b): an extended end at the range's end, an
    unextended one inset by that side's plot-region margin, so it sits at
    the axis's scale as twoway draws it (in log10 space on a log axis).
    The start end is the low one: Bokeh draws ``start`` at the bottom or
    left.  A range no finisher padded is left as it is.  Idempotent; reads
    no data.  Called where every range is final: ``_dash_axis_plan``
    (both modes, at build) and ``_dash_refinish_axes`` (served moves).
    The ends are the page's own ``dash_refline_extent``, run on stand-ins
    for the arrow and the range."""
    for arrow, letter, low, high in getattr(fig, "_dash_refline_arrows",
                                            ()):
        rng = fig.y_range if letter == "y" else fig.x_range
        f = _dash_refline_margin(rng)
        if f is None:
            continue
        log = type(getattr(fig, letter + "_scale", None)).__name__ \
            == "LogScale"
        try:
            s, e = float(rng.start), float(rng.end)
        except (TypeError, ValueError):
            continue
        # the page's dash_refline_extent on stand-ins for the line's arrow
        # and its range (ARCH-4 option B)
        ends = ("y_start", "y_end") if letter == "y" else ("x_start", "x_end")
        _r, (_p, mods) = _dash_js_after(
            "dash_refline_extent",
            {"lines": [{"arrow": 0, "range": 1, "letter": letter,
                        "kind": "log" if log else "", "low": bool(low),
                        "high": bool(high), "margin": [float(f[0]), float(f[1])]}]},
            [DashStandIn({k: None for k in ends}), DashStandIn(start=s, end=e)])
        if mods[0][ends[0]] is not None:
            setattr(arrow, ends[0], mods[0][ends[0]])
            setattr(arrow, ends[1], mods[0][ends[1]])


def _dash_layer_source(g_df, df, xvar, yvar, label_var, gname, linked_names,
                       shared_source, shared_pos, fallback_src,
                       extra_cols=(), keep_missing=False):
    """Build the ColumnDataSource, and any view, for one ordinary plot layer.

    Written once because the generated server app repeated this step in every
    one of its per-type branches, and the repetition is where the column-list
    defects lived: a branch that forgot ``dict.fromkeys`` crashes on
    ``scatter mpg mpg`` (``g_df[[c, c]]`` is not a legal selection), and one
    that forgot the linked-source case rendered two linked graphs from two
    distinct sources, so a selection in one never appeared in the other.

    Returns ``(source, view)``.  The view is not None only for a linked graph
    carrying its own if()/in() qualifier: such a graph cannot simply be
    pointed at the shared source, because that would draw rows the qualifier
    excluded, so it gets a CDSView over it instead -- which is how the
    standalone renderer has always done it.

    *keep_missing* keeps the rows missing x or y: a cmissing(n) layer's
    breaks, which its mapper draws as the saved page does (WP-30 P1.8a);
    ``"y"`` keeps only the rows missing y, a dot layer's under
    dotextend(yes) (WP-47 PIC-10).
    """
    cols = [c for c in [xvar, yvar, label_var] + list(extra_cols)
            if c and c in g_df.columns]
    cols = _dash_with_codes(dict.fromkeys(cols), g_df.columns)
    # The NaN drop names only the plotted variables.  An extra column
    # carried for the tooltip must not decide which ROWS are drawn:
    # hover(rep78) would otherwise silently delete the five cars whose
    # rep78 is missing.
    _drop_on = [c for c in [xvar, yvar] if c and c in g_df.columns]
    if keep_missing == "y":
        _drop_on = [c for c in [xvar] if c and c in g_df.columns]
        keep_missing = False
    if keep_missing and _drop_on:
        clean = g_df[cols]
    else:
        clean = g_df[cols].dropna(subset=_drop_on) if _drop_on else g_df

    view = None
    if gname in linked_names and xvar and yvar:
        csrc = shared_source
        if len(clean) != len(df):
            pos = [shared_pos[_l] for _l in clean.index if _l in shared_pos]
            view = CDSView(filter=IndexFilter(pos))
    elif xvar and yvar:
        csrc = ColumnDataSource(clean)
    elif yvar and yvar in g_df.columns:
        # A univariate layer -- histogram, kdensity -- draws the frame it
        # was GIVEN.  It used to be handed the graph's initial source, built
        # from the whole dataset before any qualifier, so a served
        # `histogram mpg if foreign==1' binned every observation: measured,
        # three bars where the saved dashboard draws two.
        csrc = ColumnDataSource(clean)
    else:
        csrc = fallback_src
    return csrc, view


def _dash_range_source(g_df, y1var, y2var, xvar, label_var, extra_cols=(),
                       *, df=None, gname="", linked_names=(),
                       shared_source=None, shared_pos=None):
    """Build the ColumnDataSource, and any view, for one range-plot layer.

    Range layers name their variables ``y1var``/``y2var``/``xvar`` rather than
    ``yvar``/``xvar``, so they cannot use ``_dash_layer_source`` directly --
    this is that function's rule for the range types (WP-28 E14).  A served
    rspike or rconnected in a link group used to build a PRIVATE source
    every time, whatever link() said, so a box or lasso selection on the
    group's shared source never reached it; the saved renderer's
    ``_add_glyph`` always hands a range layer the graph's shared source
    with the plot's view, and that is what dash.sthlp's linking section
    promises.  When *gname* is linked and *shared_source* is given, and the
    three variables are columns of *g_df*, this returns *shared_source*
    itself -- with a ``CDSView`` over the qualified rows when *g_df* is
    narrower than *df* -- instead of a private copy.

    Every row the graph's frame holds is kept, as the saved page hands the
    same mappers the whole frame: a missing end is the mapper's to leave
    out.  This dropped every observation with EITHER end missing, so a
    served rcapsym, rconnected or rscatter lost the end that is there --
    its marker and its label -- where twoway and the saved page draw it
    (dash.sthlp: "an end that is missing is left unlabelled on its own"),
    and a served rarea or rline closed the gap the saved page leaves.  The
    drop was there because ``map_rcap`` and ``map_rcapsym`` were once
    unguarded against a NaN row; both take the saved page's rows, NaN
    included, and draw nothing where a coordinate is missing.  The linked
    view keeps the same rule: no ``dropna``, and its positions come from
    ``g_df.index`` -- not a cleaned subset -- or ``_dash_linked_views``
    would record the wrong members of the group.

    Returns ``(source, view, ok)``; ``ok`` is False when a required
    variable is missing, in which case the caller draws nothing, as the
    branches did; *view* is ``None`` unless the layer is linked, given a
    shared source, and narrower than the whole dataset.
    """
    if not (y1var and y2var and xvar):
        return None, None, False
    if not all(v in g_df.columns for v in (y1var, y2var, xvar)):
        return None, None, False
    if gname in linked_names and shared_source is not None:
        view = None
        if df is not None and shared_pos is not None and len(g_df) != len(df):
            view = CDSView(filter=IndexFilter(
                [shared_pos[_l] for _l in g_df.index if _l in shared_pos]))
        return shared_source, view, True
    cols = [c for c in [y1var, y2var, xvar, label_var] + list(extra_cols)
            if c and c in g_df.columns]
    cols = _dash_with_codes(dict.fromkeys(cols), g_df.columns)
    return ColumnDataSource(g_df[cols]), None, True


#: S3 batch 17: a right-hand y title read upward is drawn where twoway
#: draws it (BUGS.md "A second y axis's title sits 8 to 16 px nearer the
#: plot than twoway's"; legend_column_truth.json y2_1, y2_2): twoway writes
#: it rotate(-90) at the plot region's middle, its box beside the labels'
#: box at the title gap, as the left title's box is drawn beside the left
#: labels.  BokehJS anchors an axis title of a numeric orientation from
#: its start along the axis and its line's centre across it
#: (``AxisView._draw_axis_label`` through ``SidePanel.
#: get_label_text_heuristics``: "left" and "center" on the right), so the
#: title read upward (orientation pi/2, WP-44 PIC-12) began at the axis's
#: middle and sat half its line in, though BokehJS lays out its whole line
#: past the standoff (``_axis_label_extent``).  This document_ready script
#: wraps that one paint method, once per page: for an axis on the right,
#: facing out, whose title's orientation is the number pi/2, centred along
#: it and stood off from its tick labels, it paints the title centred on
#: the axis's middle with its line's inner edge on the standoff, in the
#: room BokehJS laid out; otherwise, or on any error, Bokeh's own paint
#: runs.  Then it asks each plot to paint again, as the page's first
#: paint came before document_ready.  The export (PNG, SVG) paints
#: through the same method.
_DASH_AXIS_TITLE_UP_JS = r"""
const A = (typeof Bokeh !== "undefined" && Bokeh.Models) ? Bokeh.Models.LinearAxis : null;
const V = A != null && A.prototype ? A.prototype.default_view : null;
let P = null;
for (let p = V != null ? V.prototype : null; p != null; p = Object.getPrototypeOf(p)) {
  if (Object.prototype.hasOwnProperty.call(p, "_draw_axis_label")) { P = p; break; }
}
const up = (m, panel) => panel != null && panel.side === "right"
  && panel.face === "back" && typeof m.axis_label_orientation === "number"
  && Math.abs(m.axis_label_orientation - Math.PI / 2) < 1e-9
  && m.axis_label_align === "center"
  && m.axis_label_standoff_mode === "tick_labels";
if (P != null && typeof P._draw_axis_label === "function" && P.dash_title_up !== true) {
  const own = P._draw_axis_label;
  P._draw_axis_label = function (ctx, extents, tick_coords) {
    const tv = this._axis_label_view, m = this.model, panel = this.panel;
    if (tv == null || !up(m, panel)) {
      return own.call(this, ctx, extents, tick_coords);
    }
    let done = false;
    ctx.save();
    try {
      const b = this.bbox, g = tv.graphics();
      g.visuals = this.visuals.axis_label_text.values();
      g.angle = panel.get_label_angle_heuristic(m.axis_label_orientation);
      g.base_font_size = this.plot_view.base_font_size;
      g.position = {
        sx: b.left + extents.tick + extents.tick_label + m.axis_label_standoff,
        sy: b.vcenter, x_anchor: "center", y_anchor: "top"};
      g.align = "center";
      g.paint(ctx);
      done = true;
    } catch (e) {
      done = false;
    } finally {
      ctx.restore();
    }
    if (!done) {
      own.call(this, ctx, extents, tick_coords);
    }
  };
  P.dash_title_up = true;
}
const seen = new Set();
const walk = (v) => {
  if (v == null || typeof v !== "object" || seen.has(v)) return;
  seen.add(v);
  if (v.frame != null && typeof v.request_paint === "function") {
    try { v.request_paint(); } catch (e) { /* its next paint */ }
  }
  for (const k of ["child_views", "renderer_views"]) {
    const c = v[k];
    if (c == null) continue;
    const xs = typeof c.values === "function" ? [...c.values()]
      : (Array.isArray(c) ? c : []);
    for (const x of xs) walk(x);
  }
};
if (typeof Bokeh !== "undefined" && Bokeh.index != null) {
  for (const v of Object.values(Bokeh.index)) walk(v);
}
"""


def _dash_axis_title_up_hook(models):
    """The right-hand y title's paint (S3 batch 17) for the document's
    ``document_ready`` hooks: one ``CustomJS`` named
    ``dash_axis_title_up`` running the fixed ``_DASH_AXIS_TITLE_UP_JS``
    when a plot under *models* has an axis on its right whose title reads
    upward (a non-empty title at orientation pi/2, centred along the axis
    and stood off from its tick labels, the axis facing out); ``[]``
    otherwise, so a page without one is as before.  Both modes call it on
    the finished layout."""
    from bokeh.models import Axis, CustomJS, Plot
    for root in models or ():
        refs = root.references() if hasattr(root, "references") else ()
        for m in refs:
            if not isinstance(m, Plot):
                continue
            for ax in list(m.right or ()):
                o = getattr(ax, "axis_label_orientation", None)
                if (isinstance(ax, Axis) and ax.visible
                        and str(ax.axis_label or "") != ""
                        and isinstance(o, (int, float))
                        and not isinstance(o, bool)
                        and abs(float(o) - math.pi / 2) < 1e-9
                        and ax.axis_label_align == "center"
                        and ax.axis_label_standoff_mode == "tick_labels"
                        and ax.face in ("auto", "back")):
                    return [CustomJS(name="dash_axis_title_up",
                                     code=_DASH_AXIS_TITLE_UP_JS)]
    return []
#: BUGS.md "A y axis's tick labels turned upright end or begin at their
#: tick" (12dec2026): BokehJS anchors a tick label at a numeric angle by
#: one end (SidePanel.get_label_text_heuristics); twoway centres an
#: upright label on its tick.  The script wraps AxisView's paint of the
#: oriented labels: for a quarter turn on a left or right axis the panel
#: answers "center" for that one paint.
_DASH_AXIS_LABEL_MID_JS = r"""
const A = (typeof Bokeh !== "undefined" && Bokeh.Models) ? Bokeh.Models.LinearAxis : null;
const V = A != null && A.prototype ? A.prototype.default_view : null;
let P = null;
for (let p = V != null ? V.prototype : null; p != null; p = Object.getPrototypeOf(p)) {
  if (Object.prototype.hasOwnProperty.call(p, "_draw_oriented_labels")) { P = p; break; }
}
if (P != null && typeof P._draw_oriented_labels === "function" && P.dash_label_mid !== true) {
  const own = P._draw_oriented_labels;
  P._draw_oriented_labels = function (ctx, labels, coords, orient, standoff, visuals) {
    const panel = this.panel;
    const turn = typeof orient === "number"
      && Math.abs(Math.abs(orient) - Math.PI / 2) < 1e-9
      && panel != null && (panel.side === "left" || panel.side === "right")
      && typeof panel.get_label_text_heuristics === "function"
      && !Object.prototype.hasOwnProperty.call(panel, "get_label_text_heuristics");
    if (!turn) {
      return own.call(this, ctx, labels, coords, orient, standoff, visuals);
    }
    const ask = panel.get_label_text_heuristics;
    panel.get_label_text_heuristics = function (o) {
      const r = ask.call(this, o);
      return {vertical_align: r.vertical_align, align: "center"};
    };
    try {
      return own.call(this, ctx, labels, coords, orient, standoff, visuals);
    } finally {
      delete panel.get_label_text_heuristics;
    }
  };
  P.dash_label_mid = true;
}
const seen = new Set();
const walk = (v) => {
  if (v == null || typeof v !== "object" || seen.has(v)) return;
  seen.add(v);
  if (v.frame != null && typeof v.request_paint === "function") {
    try { v.request_paint(); } catch (e) { /* its next paint */ }
  }
  for (const k of ["child_views", "renderer_views"]) {
    const c = v[k];
    if (c == null) continue;
    const xs = typeof c.values === "function" ? [...c.values()]
      : (Array.isArray(c) ? c : []);
    for (const x of xs) walk(x);
  }
};
if (typeof Bokeh !== "undefined" && Bokeh.index != null) {
  for (const v of Object.values(Bokeh.index)) walk(v);
}
"""


def _dash_axis_label_mid_hook(models):
    """``document_ready`` hooks: one ``CustomJS`` named
    ``dash_axis_label_mid`` running the fixed ``_DASH_AXIS_LABEL_MID_JS``
    when a plot under *models* has a visible axis on its left or right
    whose tick labels stand at a quarter turn (``angle(vertical)``,
    ``angle(90)``); ``[]`` otherwise, so a page without one is as
    before."""
    from bokeh.models import Axis, CustomJS, Plot
    for root in models or ():
        refs = root.references() if hasattr(root, "references") else ()
        for m in refs:
            if not isinstance(m, Plot):
                continue
            for ax in list(m.left or ()) + list(m.right or ()):
                o = getattr(ax, "major_label_orientation", None)
                if (isinstance(ax, Axis) and ax.visible
                        and isinstance(o, (int, float))
                        and not isinstance(o, bool)
                        and abs(abs(float(o)) - math.pi / 2) < 1e-9):
                    return [CustomJS(name="dash_axis_label_mid",
                                     code=_DASH_AXIS_LABEL_MID_JS)]
    return []
#: Any working column of the four Stata-made families or a split column,
#: under any prefix dash.ado writes; for a reader with no spec at hand.
_DASH_ANY_COL_RE = re.compile(
    r"(?:__dash|__dsh[1-9][0-9]{0,5}_)([qstwm])[1-9][0-9]{0,4}\Z")


def _dash_area_ring_write(r):
    """Rewrite the outline ring map_area hung on area renderer *r*
    (``r._dash_area_ring``) from *r*'s own source (WP-34 PIC-1): a row
    breaks the ring where its _ROW_ID_COLUMN value is None (the fill's
    zero-height gap vertices), or, on a source without that column, where
    its index is one of the build's pin rows.  True when it wrote; never
    raises."""
    spec = getattr(r, "_dash_area_ring", None)
    if not spec:
        return False
    try:
        d = r.data_source.data
        x, y1, y2 = spec["x"], spec["y1"], spec["y2"]
        rid = d.get(_ROW_ID_COLUMN)
        n = len(d[y2])
        if rid is not None:
            brk = [v is None for v in list(rid)[:n]]
        else:
            pins = set(int(i) for i in spec.get("pins") or ())
            brk = [i in pins for i in range(n)]
        rx, ry = _dash_area_ring(d[x], d[y1] if y1 else None, d[y2], brk,
                                 drop=bool(y1))
        spec["ring"].data = {x: rx, y2: ry}
        return True
    except Exception:  # noqa: BLE001 -- never raises
        return False
