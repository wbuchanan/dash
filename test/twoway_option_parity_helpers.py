"""Helpers of ``test/test_twoway_option_parity.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_twoway_option_parity`` takes
them back by name."""
import itertools
import json
import os
import sys
import tempfile
import warnings
import pandas as pd
from bokeh.document import Document
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from conftest import make_data_json, load_app  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
_DF = pd.DataFrame({
    "mpg": [22.0, 17.0, 25.0, 30.0, 21.0, 19.0, 14.0, 28.0, 16.0, 23.0],
    "weight": [2930.0, 3350.0, 2200.0, 1800.0, 3000.0, 3100.0, 4080.0,
               2010.0, 3600.0, 2650.0],
    "price": [4099.0, 4749.0, 3799.0, 4816.0, 5788.0, 4453.0, 5189.0,
              10372.0, 4082.0, 11385.0],
    "foreign": [0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0],
    "make": ["AMC Concord", "AMC Pacer", "AMC Spirit", "Buick Century",
             "Buick Electra", "Buick LeSabre", "Buick Opel", "Buick Regal",
             "Buick Riviera", "Buick Skylark"],
})
_VALUE_LABELS = {"origin": {"0": "Domestic", "1": "Foreign"}}
_LABEL_NAMES = {"foreign": "origin"}
_SEQ = itertools.count()
_TMP = tempfile.mkdtemp(prefix="dash_twoway_parity_")
from conftest import render_models  # noqa: E402


def _write(spec):
    tag = next(_SEQ)
    sp = os.path.join(_TMP, f"spec_{tag}.json")
    dp = os.path.join(_TMP, f"data_{tag}.json")
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    data = make_data_json(_DF, _VALUE_LABELS, _LABEL_NAMES)
    # Real jsonio marks make as a string; the served app coerces an unmarked
    # column to NaN.
    for key in ("variableIsString", "variableTypeIsString"):
        data["StataJSON"][key]["make"] = True
    with open(dp, "w") as fh:
        json.dump(data, fh)
    return tag, sp, dp


def _both(plots, go=None):
    """(renderer, document, standalone warnings, served warnings)."""
    spec = tp._spec(plots, None, go)
    _, sp, dp = _write(spec)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    std_w = sorted(str(w.message) for w in caught)

    tag, sp, dp = _write(spec)
    ap = os.path.join(_TMP, f"app_{tag}.py")
    with warnings.catch_warnings(record=True) as built:
        warnings.simplefilter("always")
        dr.ServerAppBuilder(sp, dp).build(ap)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mod = load_app(ap, f"_twp_{tag}", draw=False)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = Document()
        mod.make_document(doc)
    srv_w = sorted(str(w.message) for w in list(built) + list(caught))
    return r, doc, std_w, srv_w


def _figures(r, doc):
    """(saved figure, served figure) of a one-graph spec."""
    std = list(r.figures.values())[0]
    srv = [m for m in tp._walk_models(doc) if type(m).__name__ == "figure"][0]
    return std, srv
