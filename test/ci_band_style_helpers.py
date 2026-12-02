"""Helpers of ``test/test_ci_band_style.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_ci_band_style`` takes
them back by name."""
import os
import sys
import warnings
import numpy as np
import pandas as pd
from bokeh.models import ColumnDataSource
from bokeh.plotting import figure
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))
from dash_render import GlyphMapper, SchemeParser  # noqa: E402


def _hex(c):
    return str(c).lower()
_N = 40
_DF = pd.DataFrame({
    "x": np.linspace(1.0, 40.0, _N),
    "y": np.sin(np.linspace(0, 3, _N)) * 10 + 20 + np.linspace(0, 5, _N),
    "y2": np.cos(np.linspace(0, 3, _N)) * 10 + 30,
})


def _parts(renderers):
    kinds = {}
    for r in renderers:
        kinds.setdefault(type(getattr(r, "glyph", None)).__name__, []).append(r)
    return kinds


def _draw(ptype, scheme, opts, idx=0):
    gm = GlyphMapper(scheme=SchemeParser(scheme))
    fig = figure()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        getattr(gm, "map_" + ptype)(fig, ColumnDataSource(_DF), "y", "x",
                                    dict(opts), color_idx=idx)
    return fig
