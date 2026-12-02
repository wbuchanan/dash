"""Helpers of ``test/test_varlabel_options.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_varlabel_options`` takes
them back by name."""
import json
import os
import sys
import warnings
import pandas as pd
from bokeh.document import Document
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _HERE)
sys.path.insert(0, _ROOT)
import dash_render as dr  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
from conftest import load_app, make_data_json, render_models  # noqa: E402
_FIXTURE = os.path.join(_HERE, "fixtures", "varlabel_mlabel_truth.json")
with open(_FIXTURE, encoding="utf-8") as _fh:
    T = json.load(_fh)
MODES = ("saved", "served")
VL = {"mpg": "Mileage (mpg)", "weight": "Weight (lbs.)", "price": "Price",
      "lo": "lo", "hi": "hi", "make": "Make and Model"}
DF = pd.DataFrame({
    "mpg": [22.0, 17.0, 22.0], "weight": [2930.0, 3350.0, 2640.0],
    "price": [4099.0, 4749.0, 3799.0],
    "lo": [20.0, 15.0, 20.0], "hi": [24.0, 19.0, 24.0],
    "make": ["AMC Concord", "AMC Pacer", "AMC Spirit"],
})
_N = [0]


def ado_text():
    with open(os.path.join(_ROOT, "dash.ado"), encoding="utf-8") as fh:
        return fh.read()


def figs(mode, tmp_path, plots, df=DF, vl=VL, bo=None, go=None, extra=None):
    """(figures, notes) of one graph of *plots* over *df* in *mode*;
    *extra* holds graph-level keys such as ``qual_col``."""
    spec = (tp._spec(plots, bo, go) if extra is None
            else tp._spec(build_options=bo,
                          graphs=[("g1", plots, go, extra)]))
    _N[0] += 1
    sp = os.path.join(str(tmp_path), "spec_%d.json" % _N[0])
    dp = os.path.join(str(tmp_path), "data_%d.json" % _N[0])
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump(spec, fh)
    data = make_data_json(df, variable_labels=vl)
    # Real jsonio marks a string variable (the served app coerces an
    # unmarked column to NaN).
    for c in df.columns:
        if pd.api.types.is_string_dtype(df[c]) or df[c].dtype == object:
            data["StataJSON"]["variableIsString"][c] = True
            data["StataJSON"]["variableTypeIsString"][c] = True
    with open(dp, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    if mode == "saved":
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            r = dr.DashRenderer(sp, dp, os.path.join(str(tmp_path),
                                                     "o_%d.html" % _N[0]))
            render_models(r)
        return list(r.figures.values()), [str(w.message) for w in caught]
    ap = os.path.join(str(tmp_path), "app_%d.py" % _N[0])
    with warnings.catch_warnings(record=True) as built:
        warnings.simplefilter("always")
        dr.ServerAppBuilder(sp, dp).build(ap)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mod = load_app(ap, "_s34_app_%d" % _N[0], draw=False)
    from bokeh.io import curdoc
    curdoc().clear()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = Document()
        mod.make_document(doc)
    out = [m for m in tp._walk_models(doc) if type(m).__name__ == "figure"]
    return out, [str(w.message) for w in list(built) + list(caught)]


def axis_titles(fig):
    """(y title, x title) as drawn ("" for none)."""
    return (fig.yaxis[0].axis_label or "", fig.xaxis[0].axis_label or "")


def sc(**o):
    return {"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": o}
