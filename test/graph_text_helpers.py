"""Helpers of ``test/test_graph_text.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_graph_text`` takes
them back by name."""
import itertools
import json
import os
import sys
import tempfile
import warnings
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from bokeh.document import Document  # noqa: E402
from conftest import load_app, make_data_json  # noqa: E402
from mode_parity_helpers import _DF
_SEQ = itertools.count()
_TMP = tempfile.mkdtemp(prefix="dash_graph_text_")
_VL = {"origin": {"0": "{it:Dom}", "1": "{&alpha}For"}}
_LN = {"foreign": "origin"}


def _df(ml=None):
    df = _DF.copy()
    df["ml"] = ml or ["{bf:Bx}" if f == 0 else "{&beta}b"
                      for f in df["foreign"]]
    return df


def _data(df, vl=None, ln=None, varlabels=None, strings=("ml",)):
    d = make_data_json(df, _VL if vl is None else vl,
                       _LN if ln is None else ln, varlabels)
    sj = d["StataJSON"]
    for c in strings:
        if c in df.columns:
            sj["variableIsString"][c] = True
            sj["variableTypeIsString"][c] = True
    return d


def _paths(spec, data):
    n = next(_SEQ)
    sp = os.path.join(_TMP, f"spec_{n}.json")
    dp = os.path.join(_TMP, f"data_{n}.json")
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    with open(dp, "w") as fh:
        json.dump(data, fh)
    return n, sp, dp


def _saved(spec, data):
    """(renderer, warnings, page)."""
    _, sp, dp = _paths(spec, data)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        page = r.render()
    return r, [str(w.message) for w in caught], page


def _served(spec, data):
    """(document, warnings, source)."""
    n, sp, dp = _paths(spec, data)
    ap = os.path.join(_TMP, f"app_{n}.py")
    with warnings.catch_warnings(record=True) as built:
        warnings.simplefilter("always")
        dr.ServerAppBuilder(sp, dp).build(ap)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mod = load_app(ap, f"_graph_text_app_{n}", draw=False)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = Document()
        mod.make_document(doc)
    with open(ap, encoding="utf-8") as fh:
        src = fh.read()
    return doc, [str(w.message) for w in list(built) + list(caught)], src


def _models(mode, spec, data):
    """(models, warnings) of one mode's build."""
    if mode == "standalone":
        r, w, _ = _saved(spec, data)
        seen = {}
        for f in r.figures.values():
            for m in f.references():
                seen[id(m)] = m
        for wd in r.filter_widgets:
            seen[id(wd)] = wd
        root = getattr(r, "_last_layout_root", None)
        if root is not None:
            for m in root.references():
                seen[id(m)] = m
        return list(seen.values()), w
    doc, w, _ = _served(spec, data)
    return list(doc.models), w
MODES = ("standalone", "served")


def _of(models, cls):
    return [m for m in models if isinstance(m, cls)]
