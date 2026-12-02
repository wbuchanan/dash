"""Helpers of ``test/test_colorvar_options.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_colorvar_options`` takes
them back by name."""
from __future__ import annotations
import itertools
import json
import os
import sys
import warnings
import pandas as pd
import pytest
from bokeh.document import Document
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from conftest import load_app, make_data_json, render_models  # noqa: E402
from server_layer_defects_helpers import _figures_of, make_spec
_FIX = os.path.join(_HERE, "fixtures", "colorvar_options_truth.json")
with open(_FIX, encoding="utf-8") as _fh:
    TRUTH = json.load(_fh)
PROBES = TRUTH["probes"]
MODES = ["saved", "served"]
_DF = pd.DataFrame({
    "mpg":     [30.0, 28.0, 25.0, 23.0, 22.0, 21.0, 19.0, 17.0, 16.0, 14.0],
    "trunk":   [10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0],
    "turn":    [31.0, 32.0, 33.0, 34.0, 35.0, 36.0, 37.0, 38.0, 39.0, 40.0],
    "weight":  [1800.0, 2010.0, 2200.0, 2650.0, 2930.0, 3000.0, 3100.0,
                3350.0, 3600.0, 4080.0],
    "price":   [4816.0, 10372.0, 3799.0, 11385.0, 4099.0, 5788.0, 4453.0,
                4749.0, 4082.0, 5189.0],
    "foreign": [1.0, 1.0, 0.0, 1.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0],
    "rep78":   [4.0, 5.0, 3.0, 2.0, 1.0, 3.0, 4.0, 5.0, 2.0, 3.0],
})
_SEQ = itertools.count()
_CACHE: dict = {}


@pytest.fixture(scope="module")
def tmp(tmp_path_factory):
    return tmp_path_factory.mktemp("cvo")


def _figs(tmp, mode, plots, go=None):
    """The figures of a one-graph spec of *plots*, in *mode*, and the
    warnings the build gave."""
    key = (mode, json.dumps([plots, go], sort_keys=True))
    if key in _CACHE:
        return _CACHE[key]
    spec = make_spec(plots, graph_options=go)
    tag = next(_SEQ)
    sp = tmp / f"cvo_spec_{tag}.json"
    dp = tmp / f"cvo_data_{tag}.json"
    sp.write_text(json.dumps(spec))
    dp.write_text(json.dumps(make_data_json(_DF)))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        if mode == "saved":
            r = dr.DashRenderer(str(sp), str(dp))
            render_models(r)
            figs = list(r.figures.values())
        else:
            ap = tmp / f"cvo_app_{tag}.py"
            dr.ServerAppBuilder(str(sp), str(dp)).build(str(ap))
            mod = load_app(str(ap), f"_cvo_{tag}", draw=False)
            doc = Document()
            mod.make_document(doc)
            figs = _figures_of(doc)
    _CACHE[key] = (figs, [str(w.message) for w in caught])
    return _CACHE[key]


def _main(fig):
    """The layer's own glyph renderer (never a key swatch)."""
    rs = [r for r in fig.renderers
          if not str(getattr(r, "name", "") or "").startswith(
              dr._DASH_SWATCH_PREFIX)
          and getattr(r, "glyph", None) is not None]
    return rs[0]


def _mapper(fig):
    return _main(fig).glyph.fill_color.transform


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _close(got, want):
    """Colour lists equal to within 1/255 a channel (D-17a)."""
    return len(got) == len(want) and all(
        abs(a - b) <= 1 for g, w in zip(got, want)
        for a, b in zip(_rgb(g), _rgb(w)))
