"""Helpers of ``test/test_filter_widgets_ext.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_filter_widgets_ext`` takes
them back by name."""
import itertools
import json
import os
import sys
import warnings
import numpy as np
import pandas as pd
from bokeh.document import Document
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from conftest import make_data_json, render_models  # noqa: E402
from adversarial_matrix_helpers import _load_app  # noqa: E402
_SEQ = itertools.count()
#: Ten rows: rep has two missing values, tag one empty string, foreign none.
_F = pd.DataFrame({
    "mpg": [22.0, 17.0, 25.0, 30.0, 21.0, 19.0, 14.0, 28.0, 16.0, 23.0],
    "weight": [2930.0, 3350.0, 2200.0, 1800.0, 3000.0, 3100.0, 4080.0,
               2010.0, 3600.0, 2650.0],
    "foreign": [0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0],
    "price": [4099.0, 4749.0, 3799.0, 4816.0, 5788.0, 4453.0, 5189.0,
              10372.0, 4082.0, 11385.0],
    "rep": [1.0, 2.0, np.nan, 3.0, 4.0, np.nan, 5.0, 3.0, 4.0, 2.0],
    "tag": ["a", "b", "", "c", "a", "b", "c", "a", "b", "c"],
})
_STRINGS = ("tag",)
_VL = {"origin": {"0": "Domestic", "1": "Foreign"}}
_VLN = {"foreign": "origin"}


def _spec(filters, kpis=None):
    return {"graphs": [{"plots": [{"type": "scatter", "yvar": "mpg",
                                   "xvar": "weight", "options": {}}],
                        "graph_options": {"name": "g1", "title": "g1"},
                        "if_expr": "", "in_expr": ""}],
            "kpis": list(kpis or []),
            "build_options": {
                "layout": "auto", "link": "", "theme": "", "title": "",
                "subtitle": "", "filters": list(filters),
                "registry": "g1"}}


def _inputs(tmp_path, spec, df=_F, vl=_VL, vln=_VLN):
    d = os.path.join(str(tmp_path), "in%d" % next(_SEQ))
    os.makedirs(d)
    sp, dp = os.path.join(d, "spec.json"), os.path.join(d, "data.json")
    data = make_data_json(df, vl, vln)
    for key in ("variableIsString", "variableTypeIsString"):
        for col in _STRINGS:
            if col in df.columns and key in data["StataJSON"]:
                data["StataJSON"][key][col] = True
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump(spec, fh)
    with open(dp, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    return sp, dp


def _saved(tmp_path, spec, **kw):
    sp, dp = _inputs(tmp_path, spec, **kw)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    return r, [str(c.message) for c in caught]


def _served(tmp_path, spec, **kw):
    sp, dp = _inputs(tmp_path, spec, **kw)
    app = os.path.join(os.path.dirname(sp), "app.py")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(sp, dp).build(app)
    with open(app, encoding="utf-8") as fh:
        ns = _load_app(fh.read(), "fwext_%d" % next(_SEQ))
    doc = Document()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ns["make_document"](doc)
    return doc


def _served_filters(doc):
    return [m for m in doc.select({"type": object})
            if hasattr(m, "_dash_var")]
