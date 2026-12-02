"""Helpers of ``test/test_colorvar_truth.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_colorvar_truth`` takes
them back by name."""
import json
import math
import os
import sys
import numpy as np
import pytest
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
import dash_render as dr  # noqa: E402
sys.path.insert(0, _HERE)
import colour_bins as cb  # noqa: E402
import pandas as pd  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
_QFIXTURE = os.path.join(_HERE, "fixtures", "colorvar_qualifier_truth.json")


def _qtruth():
    if not os.path.exists(_QFIXTURE):
        pytest.fail("WP-29 task 07-05 must land first: "
                    "test/fixtures/colorvar_qualifier_truth.json is missing")
    with open(_QFIXTURE, encoding="utf-8") as fh:
        return json.load(fh)


def _auto_frame():
    """auto's columns from the fixture, with y2 and x2 as Stata built them
    (missing where price >= 15000)."""
    d = _qtruth()["_data"]["auto"]
    df = pd.DataFrame({k: [np.nan if v is None else float(v) for v in vs]
                       for k, vs in d.items()})
    df["y2"] = df["mpg"].where(df["price"] < 15000)
    df["x2"] = df["weight"].where(df["price"] < 15000)
    df = df.rename(columns={"rep78": "rep78"})
    return df


def _render(spec, mode):
    if mode == "saved":
        r, _ = tp._standalone(spec)
        return r._last_layout_root
    doc, _ = tp._served(spec)
    return doc


def _cv_hex(c):
    """A colour as lower-case #rrggbb (a Bokeh/CSS name converted)."""
    c = str(c).strip().lower()
    if c.startswith("#") and len(c) == 7:
        return c
    if c.startswith("#") and len(c) == 9:
        return c[:7]
    from bokeh.colors import named
    nc = getattr(named, c, None)
    return nc.to_hex().lower() if nc is not None else c


def _cv_colour(mapper, value):
    """The colour Bokeh draws *value* in through *mapper*."""
    nan = _cv_hex(mapper.nan_color)
    if value is None or (isinstance(value, float) and value != value):
        return nan
    pal = [_cv_hex(c) for c in mapper.palette]
    name = type(mapper).__name__
    if name == "CategoricalColorMapper":
        fac = list(mapper.factors)
        if value not in fac:
            return nan
        i = fac.index(value)
        return pal[i] if i < len(pal) else nan
    v = float(value)
    lo, hi = float(mapper.low), float(mapper.high)
    if name == "LogColorMapper":
        v, lo, hi = math.log(v), math.log(lo), math.log(hi)
    if v < lo:
        return _cv_hex(mapper.low_color) if mapper.low_color else pal[0]
    if v > hi:
        return _cv_hex(mapper.high_color) if mapper.high_color else pal[-1]
    if hi == lo:
        return pal[-1]
    k = int((v - lo) / (hi - lo) * len(pal))
    return pal[min(k, len(pal) - 1)]


def _cv_near(a, b):
    """Two #rrggbb colours within 1/255 a channel (test_colorvar_line_
    levels.py's tolerance: dash 0xcc where twoway writes 0xcb)."""
    try:
        return max(abs(int(a[j:j + 2], 16) - int(b[j:j + 2], 16))
                   for j in (1, 3, 5)) <= 1
    except ValueError:
        return a == b


def _cv_same_counts(got, want):
    """None when {colour: n} *got* is *want* to 1/255 a channel."""
    left = dict(got)
    for c, n in sorted(want.items()):
        hit = [g for g in left if _cv_near(g, c) and left[g] == n]
        if not hit:
            return (f"twoway {sorted(want.items())}, dash "
                    f"{sorted(got.items())}")
        left.pop(hit[0])
    if left:
        return f"twoway {sorted(want.items())}, dash {sorted(got.items())}"
    return None
_CV_GLYPH = {"scatter": ("Scatter",), "connected": ("Scatter",),
             "bar": ("VBar", "Quad"), "spike": ("Segment",),
             "rcap": ("Segment",), "pcspike": ("Segment",)}


def _dash_colours(fig, ptype):
    """{colour: drawn rows} of the colour-mapped main glyph of each
    colorvar layer in *fig*; for line, {colour: lines}."""
    out = {}
    if ptype == "line":
        for r in fig.renderers:
            if dr._dash_is_swatch(r) or type(r.glyph).__name__ != "Line":
                continue
            # a level with no rows (its view selects none) draws nothing
            flt = getattr(getattr(r, "view", None), "filter", None)
            idx = getattr(flt, "indices", None)
            bools = getattr(flt, "booleans", None)
            data = r.data_source.data
            n = (len(idx) if idx is not None else
                 sum(bool(b) for b in bools) if bools is not None else
                 len(next(iter(data.values()), [])))
            if not n:
                continue
            c = _cv_hex(r.glyph.line_color)
            out[c] = out.get(c, 0) + 1
        return out
    seen = set()
    for r in cb.colour_renderers(fig):
        if type(r.glyph).__name__ not in _CV_GLYPH[ptype]:
            continue
        key = id(r.data_source), cb.colour_field(r)
        if key in seen:
            continue
        seen.add(key)
        m = cb.colour_mapper(r)
        for v in cb.drawn_colour_values(r):
            c = _cv_colour(m, v)
            out[c] = out.get(c, 0) + 1
    return out


def _cv_label(lab):
    v = getattr(lab, "value", None)
    if v is None and isinstance(lab, dict):
        v = lab.get("value")
    return str(lab if v is None else v)


def _dash_key(models):
    """(texts top to bottom, framed) of dash's colour key: a ColorBar's
    tick labels, the colorvar Legend's or the plot Legend's items."""
    # Flipped (WP-42 CV-3): dash's colour key was a Legend or ColorBar;
    # twoway draws swatches beside a z axis (CV-3), unframed: a key
    # cell's axis labels, top to bottom.
    for c in cb.axis_key_cells(models):
        return cb.axis_key_texts(c), False
    figs = cb._figures(models) + cb._key_cells(models)
    for f in figs:
        for side in ("right", "left", "above", "below", "center"):
            for a in getattr(f, side):
                tn = type(a).__name__
                # WP-42 CV-6: a colorvar layer's plot-legend item is kept
                # (twoway's two-key rule hides a one-key legend), so a
                # hidden plot Legend is passed over: it is not drawn.
                if tn == "Legend" and a.items and a.visible is not False:
                    texts = [_cv_label(it.label) for it in a.items]
                    # A white frame is no frame, as _twoway_key reads
                    # twoway's (stcolor's legend box is white on white).
                    framed = bool(a.border_line_color) and \
                        _cv_hex(a.border_line_color) != "#ffffff" and \
                        (a.border_line_alpha or 0) > 0
                    return texts, framed
                if tn == "ColorBar" and a.name != "dash_by_label_box":
                    ticks = list(getattr(a.ticker, "ticks", []) or [])
                    over = dict(a.major_label_overrides or {})
                    if not ticks:
                        texts = ["<the ticker's own ticks>"]
                    else:
                        texts = [str(over.get(t, over.get(str(t), t)))
                                 for t in sorted(ticks, reverse=True)]
                    framed = bool(a.border_line_color) and \
                        (a.border_line_alpha or 0) > 0
                    return texts, framed
    return [], False
