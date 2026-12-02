"""Helpers of ``test/test_contour_js.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_contour_js`` takes
them back by name."""
import os
import sys
import numpy as np
import pandas as pd
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import js_runner  # noqa: E402
from js_runner import run_js  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
import saved_filter_layers_helpers as sf  # noqa: E402


def _js(code):
    """Run *code* after the page's helpers; it writes JSON with out()."""
    return run_js(js_runner.fit_helpers_js()
                  + "\nconst out = (v) => process.stdout.write(JSON.stringify("
                  "v, (k, x) => (typeof x === 'number' && !Number.isFinite(x))"
                  " ? null : x));\n" + code)


def _even_odd(px, py, X, Y):
    """The points (X, Y) inside the ring (px, py), by the even-odd rule."""
    px, py = np.asarray(px, float), np.asarray(py, float)
    inside = np.zeros(X.shape, bool)
    j = len(px) - 1
    for i in range(len(px)):
        xi, yi, xj, yj = px[i], py[i], px[j], py[j]
        cross = (yi > Y) != (yj > Y)
        with np.errstate(divide="ignore", invalid="ignore"):
            xc = (xj - xi) * (Y - yi) / (yj - yi) + xi
        inside ^= cross & (X < xc)
        j = i
    return inside


def _raster(xs, ys, X, Y):
    """Each point's band index (-1 outside every band); each polygon's
    rings are filled even-odd, as BokehJS fills MultiPolygons."""
    lab = np.full(X.shape, -1)
    for k, (bx, by) in enumerate(zip(xs, ys)):
        m = np.zeros(X.shape, bool)
        for pxs, pys in zip(bx, by):
            for rx, ry in zip(pxs, pys):
                m ^= _even_odd(rx, ry, X, Y)
        lab[m] = k
    return lab


def _grid(gx, gy, n=300):
    xs = np.linspace(min(gx), max(gx), n + 1)
    ys = np.linspace(min(gy), max(gy), n + 1)
    return np.meshgrid((xs[:-1] + xs[1:]) / 2, (ys[:-1] + ys[1:]) / 2)


def _page_df(n=60, seed=3):
    """tp._DF's columns over *n* rows, so the parity corpus's filters
    apply; price is cut over the (weight, mpg) plane."""
    rng = np.random.default_rng(seed)
    mpg = np.round(rng.uniform(12, 41, n), 1)
    weight = np.round(rng.uniform(1760, 4840, n), 0)
    return pd.DataFrame({
        "mpg": mpg, "weight": weight,
        "foreign": (rng.uniform(size=n) < 0.5).astype(float),
        "price": np.round(3000 + 2 * weight - 80 * mpg
                          + rng.normal(0, 300, n), 0),
        "rep": rng.integers(1, 6, n).astype(float),
        "when": 15340.0 + np.arange(n)})


def _page_spec(ptype, opts=None, filt=None):
    return tp._spec([{"type": ptype, "zvar": "price", "yvar": "mpg",
                      "xvar": "weight", "options": dict(opts or {})}],
                    {"filter": filt or sf._MOVES[0][1]})


def _layer_data(figs, part):
    [cr] = [r for r in figs[0].renderers
            if type(r).__name__ == "ContourRenderer"]
    return (cr.fill_renderer if part == "fill"
            else cr.line_renderer).data_source.data
