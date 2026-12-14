"""Helpers of ``test/test_lpoly_rot.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_lpoly_rot`` takes
them back by name."""
import importlib.util
import itertools
import json
import os
import sys
import warnings
import numpy as np
import pandas as pd
import pytest
from bokeh.document import Document
from bokeh.models import ColumnDataSource, Select
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from conftest import make_data_json  # noqa: E402
_FIX = os.path.join(_HERE, "fixtures", "lpoly_rot_truth.json")
_SEQ = itertools.count()
from conftest import render_models  # noqa: E402


def _truth():
    if not os.path.exists(_FIX):
        pytest.fail("test/fixtures/lpoly_rot_truth.json is missing: run "
                    "scripts/extract_lpoly_rot_truth.do")
    with open(_FIX) as fh:
        return json.load(fh)
_T = _truth() if os.path.exists(_FIX) else {"rows": [], "curves": [],
                                            "datasets": {}, "serset": [],
                                            "divergences": []}
_CURVES = {c["id"]: c for c in _T["curves"]}


def _auto_df(cols=("mpg", "weight", "price", "foreign", "rep78")):
    D = _T["datasets"]["auto"]
    return pd.DataFrame({c: D[c] for c in cols})
_VL = {"origin": {"0": "Domestic", "1": "Foreign"}}
_VLN = {"foreign": "origin"}


def _spec(plots, go=None, bo=None):
    go = dict(go or {})
    go.setdefault("name", "g1")
    b = {"layout": "auto", "registry": "g1", "level": "95", "formats": {},
         "theme": "", "scheme": "", "session_scheme": "", "filter": "",
         "link": "", "title": "t", "subtitle": ""}
    b.update(bo or {})
    return {"graphs": [{"name": "g1", "graph_options": go, "options": dict(go),
                        "plots": plots}],
            "kpis": [], "build_options": b}


def _plot(ptype="lpoly", y="mpg", x="weight", **opts):
    return {"type": ptype, "yvar": y, "xvar": x,
            "options": {k: str(v) for k, v in opts.items()}}


def _write(tmp_path, spec, df):
    tag = next(_SEQ)
    sp = tmp_path / f"s_{tag}.json"
    dp = tmp_path / f"d_{tag}.json"
    sp.write_text(json.dumps(spec))
    dp.write_text(json.dumps(make_data_json(
        df, _VL, _VLN, variable_labels={c: c for c in df.columns})))
    return tag, str(sp), str(dp)


def _sources_saved(tmp_path, spec, df):
    """(sources in figure order, warnings) of the saved renderer."""
    _tag, sp, dp = _write(tmp_path, spec, df)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    out = []
    for fig in r.figures.values():
        for ren in fig.renderers:
            src = getattr(ren, "data_source", None)
            # (not an emptied layer's legend-only key stand-in, BUGS.md
            # 11dec2026 "t-emptykey")
            if src is not None and "dash_key_proxy" not in (
                    getattr(ren, "tags", None) or []):
                out.append(dict(src.data))
    return out, [str(w.message) for w in caught]


def _served_doc(tmp_path, spec, df):
    tag, sp, dp = _write(tmp_path, spec, df)
    ap = tmp_path / f"a_{tag}.py"
    with warnings.catch_warnings(record=True) as built:
        warnings.simplefilter("always")
        dr.ServerAppBuilder(sp, dp).build(str(ap))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ms = importlib.util.spec_from_file_location(f"_lprot_{tag}", str(ap))
        mod = importlib.util.module_from_spec(ms)
        ms.loader.exec_module(mod)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = Document()
        mod.make_document(doc)
    return doc, [str(w.message) for w in list(built) + list(caught)], str(ap)


def _doc_sources(doc):
    out, seen = [], set()
    for m in doc.select({"type": ColumnDataSource}):
        if id(m) not in seen:
            seen.add(id(m))
            out.append(dict(m.data))
    return out


def _sources(tmp_path, spec, df, mode):
    if mode == "saved":
        return _sources_saved(tmp_path, spec, df)
    doc, w, _ap = _served_doc(tmp_path, spec, df)
    return _doc_sources(doc), w


def _lp(sources):
    """The lpoly line sources (``x_lp``/``y_lp``), as float arrays."""
    return [(np.asarray(s["x_lp"], float), np.asarray(s["y_lp"], float))
            for s in sources if "x_lp" in s and "y_lp" in s
            and "y_lower" not in s]


def _fire(widget, value):
    widget.value = value
    for key in ("value", "value_throttled"):
        for cb in list(widget._callbacks.get(key, [])):
            cb("value", None, value)


def _move_to(doc, label):
    """Pick the dropdown option labelled *label* in the served document."""
    sel = [m for m in doc.select({"type": Select}) if hasattr(m, "_dash_var")]
    assert sel, "no dropdown in the served document"
    raw = [v for v, lab in sel[0].options if lab == label]
    assert raw, sel[0].options
    _fire(sel[0], raw[0])


def _near(px, py, gx, gy, tol):
    """Each drawn (px, py) lies within *tol* of Stata's gy at the same gx."""
    gx = np.asarray(gx, float)
    gy = np.asarray(gy, float)
    for a, b in zip(px, py):
        j = int(np.argmin(np.abs(gx - a)))
        assert abs(gx[j] - a) <= 1e-9 * max(1.0, abs(a)), (a, gx[j])
        assert abs(gy[j] - b) <= tol, (a, b, gy[j])


def _finite_count(c):
    return sum(1 for v in c["gy"] if v is not None)
