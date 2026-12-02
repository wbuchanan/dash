"""Helpers of ``test/test_contour_gen.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_contour_gen`` takes
them back by name."""
import json
import os
import sys
import numpy as np
import pandas as pd
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))
import dash_render as dr  # noqa: E402
import join_order_helpers as jo  # noqa: E402
_FIX = os.path.join(_HERE, "fixtures", "contour_gen_truth.json")
with open(_FIX, encoding="utf-8") as _fh:
    _T = json.load(_fh)


def _obj(key, n=None, lines=None):
    """A contour_gen object built from the fixture's rows of *key*."""
    d = _T[key]
    rows = d["rows"]
    out = {"cuts": list(d["cuts"]), "line": d["line"],
           "x": [r[0] for r in rows], "y": [r[1] for r in rows],
           "z": [r[2] for r in rows], "levels": [r[3] for r in rows],
           "n": d["n"] if n is None else n}
    if lines is not None:
        lo = _obj(lines)
        out["lines"] = {k: lo[k] for k in ("x", "y", "z", "levels")}
    return out


def _grid_df(side=40):
    """The fixture's grid: x = mod(_n-1, side), y = floor((_n-1)/side),
    z = sin(x/6) + cos(y/7)."""
    i = np.arange(side * side)
    df = pd.DataFrame({"x": (i % side).astype(float),
                       "y": (i // side).astype(float)})
    df["z"] = np.sin(df["x"] / 6) + np.cos(df["y"] / 7)
    df["half"] = (df["y"] >= side / 2).astype(float)
    return df


def _plot(ptype, opts=None):
    return {"type": ptype, "zvar": "z", "yvar": "y", "xvar": "x",
            "options": dict(opts or {})}


def _figs_msgs(mode, spec, df):
    """The figures and every warning the build raised."""
    dr._DASH_NOTED.clear()
    if mode == "std":
        r, msgs, _html = jo._saved(spec, df, page=True)
        return jo._saved_figs(r), msgs
    doc, msgs = jo._served(spec, df, msgs=True)
    return jo._served_figs(doc), msgs


def _crs(fig, tag="dash_contour"):
    return [r for r in fig.renderers
            if type(r).__name__ == "ContourRenderer" and tag in (r.tags or [])]


def _same_data(a, b):
    assert sorted(a) == sorted(b)
    for k in a:
        assert json.dumps(_plain(a[k])) == json.dumps(_plain(b[k])), k


def _plain(v):
    if isinstance(v, np.ndarray):
        return [_plain(x) for x in v.tolist()]
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if isinstance(v, bool) or not isinstance(v, (int, float, np.number)):
        return v
    v = float(v)
    return None if v != v else v
