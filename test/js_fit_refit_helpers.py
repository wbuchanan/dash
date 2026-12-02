"""Helpers of ``test/test_js_fit_refit.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_js_fit_refit`` takes
them back by name."""
import json
import os
import sys
import warnings
import numpy as np
from bokeh.models import ColumnDataSource
from bokeh.plotting import figure
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
import js_runner  # noqa: E402
from js_runner import run_js  # noqa: E402


def _gm(date_vars=None):
    gm = dr.GlyphMapper()
    gm.date_vars = dict(date_vars or {})
    return gm


def _map(ptype, df, opts=None, xvar="x", yvar="y", date_vars=None):
    """The mapper's renderer for *ptype* on *df*, warnings silenced."""
    gm = _gm(date_vars)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return getattr(gm, "map_" + ptype)(
            figure(), ColumnDataSource(df), yvar, xvar, dict(opts or {}))


def _fit_js():
    return js_runner.fit_helpers_js()


def _designs():
    mpg = [22.0, 17.0, 22.0, 20.0, 15.0, 18.0, 26.0, 20.0]
    w = [3.0, 3.0, 4.0, 2.0, 5.0, 3.0, 4.0, 1.0]
    one = np.arange(1.0, 9.0)
    return [
        ("unweighted", one, mpg, None, None),
        ("aw", one, mpg, w, "aw"),
        ("fw", one, mpg, w, "fw"),
        ("pw", one, mpg, w, "pw"),
        ("constant x", np.full(8, 2.0), mpg, None, None),
        ("two values 1 3", np.array([1.0, 3.0] * 4), mpg, None, None),
        ("two values -1 2", np.array([-1.0, 2.0] * 4), mpg, None, None),
        ("1e7 offset", 1e7 + one, mpg, None, None),
        ("5-minute tc", 1.3e12 + 300000.0 * np.arange(8.0), mpg, w, "aw"),
    ]


def _rows(df, opts, xvar="x", yvar="y"):
    """x, y, w in Stata units as the mapper fits them."""
    gm = _gm()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        x, y, w, _wt = gm._layer_units(ColumnDataSource(df), None, opts,
                                       "lfit", xvar, yvar)
    return x, y, w


def _js_batch(fn, calls):
    """Run ``fn(*args)`` of the fit helpers on each argument list in
    *calls*, in ONE node process; NaN comes back as None."""
    return run_js(_fit_js() + "\nconst _calls = " + json.dumps(calls)
                  + ";\nprocess.stdout.write(JSON.stringify(_calls.map("
                  + "a => " + fn + "(...a))));")
