"""Helpers of ``test/test_bar_range_geometry.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_bar_range_geometry`` takes
them back by name."""
import json
import os
import sys
import warnings
import pandas as pd
from bokeh.document import Document
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))
import dash_render as dr  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
from conftest import make_data_json, load_app  # noqa: E402
_DAY = 86_400_000.0
_DROPDOWN = "foreign, type(dropdown)"
#: The fixture's x columns, as typed in the extractor.
_X = {"s1": [1.0, 2, 3, 4, 5], "s01": [.1, .2, .3, .4, .5],
      "s5": [5.0, 10, 15, 20, 25], "su": [1.0, 1.5, 4, 10, 11]}
_Y = [3.0, 4, 2, 5, 1]
_LO = [1.0, 2, 1, 3, 0]
_HI = [4.0, 5, 3, 6, 2]
from conftest import render_models  # noqa: E402
from conftest import drawn_renderers  # noqa: E402


def _spec(plots, formats=None, bo=None):
    b = {"formats": dict(formats or {})}
    b.update(bo or {})
    return tp._spec(plots, b)


def _write(tmp_path, spec, df):
    sp = os.path.join(str(tmp_path), "spec.json")
    dp = os.path.join(str(tmp_path), "data.json")
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump(spec, fh)
    with open(dp, "w", encoding="utf-8") as fh:
        json.dump(make_data_json(df), fh)
    return sp, dp
_N = [0]


def _figs(mode, tmp_path, spec, df):
    """(figures, notes) of *spec* over *df* in *mode*.  A served app is
    imported outside the warning capture."""
    sp, dp = _write(tmp_path, spec, df)
    if mode == "saved":
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            r = dr.DashRenderer(sp, dp, os.path.join(str(tmp_path), "o.html"))
            render_models(r)
        return list(r.figures.values()), [str(w.message) for w in caught]
    _N[0] += 1
    ap = os.path.join(str(tmp_path), "app_%d.py" % _N[0])
    with warnings.catch_warnings(record=True) as built:
        warnings.simplefilter("always")
        dr.ServerAppBuilder(sp, dp).build(ap)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mod = load_app(ap, "_bg_app_%d" % _N[0], draw=False)
    # The import's own render fills the global document; clear it so a
    # loop of builds stays as fast as one.
    from bokeh.io import curdoc
    curdoc().clear()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = Document()
        mod.make_document(doc)
    figs = [m for m in tp._walk_models(doc) if type(m).__name__ == "figure"]
    return figs, [str(w.message) for w in list(built) + list(caught)]


def _glyphs(figs, name):
    return [r for f in figs for r in drawn_renderers(f)
            if type(getattr(r, "glyph", None)).__name__ == name]


def _vbar(figs):
    [r] = _glyphs(figs, "VBar")
    return r


def _frame(xs, extra=None):
    d = {"x": list(xs), "y": _Y[:len(xs)], "lo": _LO[:len(xs)],
         "hi": _HI[:len(xs)]}
    d.update(extra or {})
    return pd.DataFrame(d)


def _bar(t, xvar="x", **o):
    if t == "bar":
        return {"type": "bar", "yvar": "y", "xvar": xvar, "options": o}
    return {"type": t, "yvar1": "lo", "yvar2": "hi", "xvar": xvar,
            "options": o}


def _gm(date_vars=None, scheme="s2color"):
    gm = dr.GlyphMapper(scheme=dr.SchemeParser(scheme))
    gm.date_vars = dict(date_vars or {})
    return gm


def _width_value(r):
    w = r.glyph.width
    return float(getattr(w, "value", w))


def _scatter_size(mode, tmp_path, msize=None, scheme_df=None):
    o = {"msize": msize} if msize is not None else {}
    figs, _ = _figs(mode, tmp_path, _spec([{"type": "scatter", "yvar": "y",
                                            "xvar": "x", "options": o}]),
                    _frame(_X["s1"]))
    [s] = _glyphs(figs, "Scatter")
    return float(s.glyph.size)
