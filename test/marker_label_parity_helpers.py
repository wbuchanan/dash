"""Helpers of ``test/test_marker_label_parity.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_marker_label_parity`` takes
them back by name."""
import itertools
import json
import os
import sys
import tempfile
import warnings
import numpy as np
import pandas as pd
from bokeh.document import Document
from bokeh.models import LabelSet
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
    "rep": [3.0, 4.0, 3.0, 5.0, 4.0, 3.0, 5.0, 4.0, 3.0, 4.0],
    "gap": [1.5, np.nan, 2.25, 3.0, np.nan, 4.5, 5.0, 6.75, 7.0, 8.0],
    "make": ["AMC Concord", "AMC Pacer", "AMC Spirit", "Buick Century",
             "Buick Electra", "Buick LeSabre", "Buick Opel", "Buick Regal",
             "Buick Riviera", "Buick Skylark"],
})
_ORIGIN = {"0": "Domestic", "1": "Foreign"}
_SEQ = itertools.count()
_TMP = tempfile.mkdtemp(prefix="dash_marker_label_parity_")
from conftest import render_models  # noqa: E402
from conftest import mlabel_sets  # noqa: E402


def _write(spec, df, value_labels, label_names):
    tag = next(_SEQ)
    sp = os.path.join(_TMP, f"spec_{tag}.json")
    dp = os.path.join(_TMP, f"data_{tag}.json")
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    data = make_data_json(df, value_labels, label_names)
    # Real jsonio marks a string variable; the served app coerces an
    # unmarked column to NaN.  (pandas 3 infers a `str' dtype, not object.)
    for key in ("variableIsString", "variableTypeIsString"):
        for col in df.columns:
            if pd.api.types.is_string_dtype(df[col]):
                data["StataJSON"][key][col] = True
    with open(dp, "w") as fh:
        json.dump(data, fh)
    return tag, sp, dp


def _both(plots, df=_DF, value_labels=None, label_names=None, formats=None,
          go=None, served=True):
    """(saved figure, served figure, saved warnings, served warnings).

    By default ``foreign`` carries the label set ``origin`` keyed by the
    label set's name; real jsonio keys valueLabels by the VARIABLE's name,
    which ``value_labels=`` can say instead.  ``served=False`` renders the
    saved page alone: the served figure and warnings are then None.
    """
    if value_labels is None:
        value_labels = {"origin": dict(_ORIGIN)}
    if label_names is None:
        label_names = {"foreign": "origin"}
    spec = tp._spec(plots, {"formats": dict(formats or {})}, go)
    _, sp, dp = _write(spec, df, value_labels, label_names)
    dr._dash_reset_notes()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    std_w = sorted(str(w.message) for w in caught)
    if not served:
        return list(r.figures.values())[0], None, std_w, None

    tag, sp, dp = _write(spec, df, value_labels, label_names)
    ap = os.path.join(_TMP, f"app_{tag}.py")
    with warnings.catch_warnings(record=True) as built:
        warnings.simplefilter("always")
        dr.ServerAppBuilder(sp, dp).build(ap)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mod = load_app(ap, f"_mlp_{tag}", draw=False)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = Document()
        mod.make_document(doc)
    srv_w = sorted(str(w.message) for w in list(built) + list(caught))
    std = list(r.figures.values())[0]
    srv = [m for m in tp._walk_models(doc)
           if type(m).__name__ == "figure"][0]
    return std, srv, std_w, srv_w


def _labelsets(fig):
    # WP-47 MS-15: the marker labels are Text glyph renderers, read as the
    # LabelSets they were (conftest.MarkerLabels).
    return [x for x in (list(fig.center) + list(fig.above) + list(fig.below)
                        + list(fig.left) + list(fig.right))
            if isinstance(x, LabelSet)] + mlabel_sets(fig)


def _field(spec):
    if isinstance(spec, str):
        return spec
    if isinstance(spec, dict):
        return spec.get("field")
    # A document read back from a page's JSON holds a Field object.
    return getattr(spec, "field", None)
