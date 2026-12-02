"""Helpers of ``test/test_mlabvposition.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_mlabvposition`` takes
them back by name."""
import json
import os
import re
import sys
import tempfile
import warnings
import itertools
import pandas as pd
from bokeh.document import Document
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from conftest import load_app, make_data_json, render_models  # noqa: E402
_FIX = json.load(open(os.path.join(_HERE, "fixtures",
                                   "mlabvpos_truth.json"),
                      encoding="utf-8"))
_DATA = pd.DataFrame(_FIX["_meta"]["data"]).astype(
    {c: float for c in ("x", "y", "pos", "bpos", "dpos", "p9", "g", "y2",
                        "x2", "y3")} | {"lab": object, "spos": object})
_SEQ = itertools.count()
_TMP = tempfile.mkdtemp(prefix="dash_mlabvpos_")


def _plot(ptype, options, **vars_):
    if ptype.startswith("pc"):
        p = {"type": ptype, "y1var": "y", "x1var": "x", "y2var": "y3",
             "x2var": "x2"}
    else:
        p = {"type": ptype, "yvar": "y", "xvar": "x"}
    p.update(vars_)
    p["options"] = dict(options)
    return p


def _write(spec, df):
    tag = next(_SEQ)
    sp = os.path.join(_TMP, f"spec_{tag}.json")
    dp = os.path.join(_TMP, f"data_{tag}.json")
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    data = make_data_json(df)
    for c in df.columns:
        if df[c].dtype == object:
            data["StataJSON"]["variableIsString"][c] = True
            data["StataJSON"]["variableTypeIsString"][c] = True
    with open(dp, "w") as fh:
        json.dump(data, fh)
    return tag, sp, dp


def _saved(spec, df=_DATA):
    _, sp, dp = _write(spec, df)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = render_models(dr.DashRenderer(sp, dp))
    return list(r._last_layout_root.references())


def _served(spec, df=_DATA):
    tag, sp, dp = _write(spec, df)
    ap = os.path.join(_TMP, f"app_{tag}.py")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(sp, dp).build(ap)
        mod = load_app(ap, f"_mlabvpos_{tag}", draw=False)
        doc = Document()
        mod.make_document(doc)
    return [m for root in doc.roots for m in root.references()]


def _field(v):
    if isinstance(v, str):
        return v
    if isinstance(v, dict):
        return v.get("field")
    return getattr(v, "field", None)


def _program(text, name):
    m = re.search(r"^program define " + name + r"\b.*?^end\b", text,
                  re.S | re.M)
    assert m, name
    return m.group(0)
#: Declared, and on purpose not written to the spec.
#: Flipped (WP-30 P1.24 part 2): mlabtextstyle left it, serialised as a
#: style list.
# Flipped (WP-31 D5): xoverhangs and yoverhangs ("P2.13 (Sizing)") were
# allowed to reach no spec; they are drawn and written now.
_ALLOW = {}
