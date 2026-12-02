"""Helpers of ``test/test_help_claims_4.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_help_claims_4`` takes
them back by name."""
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import warnings
from itertools import count
import numpy as np
import pandas as pd
import pytest
from bokeh.document import Document
from bokeh.models import Div, RangeSlider, Select, Slider
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from bokeh.model import Model  # noqa: E402
from bokeh.models import BooleanFilter, ColumnDataSource  # noqa: E402
from adversarial_matrix_helpers import _load_app, _write_inputs  # noqa: E402
from filter_exclude_helpers import _node  # noqa: E402
_FIXTURE = os.path.join(_HERE, "fixtures", "kpi_pctile_truth.json")
_SEQ = count()
from conftest import render_models  # noqa: E402


@pytest.fixture(scope="module")
def truth():
    with open(_FIXTURE, encoding="utf-8") as fh:
        return json.load(fh)


def _auto(truth):
    """sysuse auto's price, mpg, weight, foreign and rep78, as Stata holds
    them (rep78 has five missing values)."""
    return pd.DataFrame({
        k: [np.nan if v is None else float(v) for v in vals]
        for k, vals in truth["auto"].items()})
# BokehJS runs a CustomJS body as a strict-mode function whose parameters are
# the args' names, then cb_obj and cb_data.  This runs the body so, with the
# args' Bokeh models replaced by stand-ins (test_filter_exclude._encode), and
# reports the text every Div was left holding.
_RUNNER = r"""
"use strict";
const REG = {};
for (const [id, lit] of Object.entries(RAW.models))
    REG[id] = Object.assign({}, lit);
const resolve = (x) => {
  if (Array.isArray(x)) return x.map(resolve);
  if (x && typeof x === "object") {
    if ("__ref__" in x) return REG[x.__ref__];
    const o = {};
    for (const [k, v] of Object.entries(x)) o[k] = resolve(v);
    return o;
  }
  return x;
};
for (const o of Object.values(REG)) {
  if (o.__type__ === "ColumnDataSource") {
    o.selected = {indices: []};
    o.change = {emit() {}};
  } else if (o.__type__ === "BooleanFilter") {
    o.change = {emit() {}};
  }
}
const args = resolve(RAW.args);
const names = Object.keys(args);
new Function(...names, "cb_obj", "cb_data", '"use strict";\n' + RAW.code)(
  ...names.map((n) => args[n]), RAW.cb_obj, {});
const out = {divs: {}, sources: {}};
for (const [id, o] of Object.entries(REG)) {
  if (o.__type__ === "Div") out.divs[id] = o.text;
  if (o.__type__ === "ColumnDataSource") out.sources[id] = o.data;
}
process.stdout.write(JSON.stringify(out));
"""


def _plain(v):
    """One value as BokehJS receives it: a datetime is epoch milliseconds,
    a missing number null."""
    if isinstance(v, (np.datetime64, pd.Timestamp)):
        v = pd.Timestamp(v)
        return None if pd.isna(v) else v.value / 1e6
    if isinstance(v, (float, np.floating)):
        v = float(v)
        return None if math.isnan(v) else v
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.bool_):
        return bool(v)
    return v


def _encode(v, models):
    """*v* as JSON, each Bokeh model replaced by a reference to ONE stand-in
    (test_filter_exclude's scheme, with datetimes as BokehJS holds them)."""
    if isinstance(v, Model):
        if v.id not in models:
            models[v.id] = None
            models[v.id] = _stand_in(v, models)
        return {"__ref__": v.id}
    if isinstance(v, dict):
        return {str(k): _encode(x, models) for k, x in v.items()}
    if isinstance(v, (list, tuple, np.ndarray)):
        return [_encode(x, models) for x in list(v)]
    return _plain(v)


def _stand_in(m, models):
    if isinstance(m, ColumnDataSource):
        return {"__type__": "ColumnDataSource",
                "data": {str(c): _encode(list(v), models)
                         for c, v in m.data.items()}}
    if isinstance(m, BooleanFilter):
        return {"__type__": "BooleanFilter",
                "booleans": [bool(b) for b in (m.booleans or [])]}
    if isinstance(m, Div):
        return {"__type__": "Div", "text": m.text}
    props = m.properties()
    return {"__type__": type(m).__name__,
            **{p: _encode(getattr(m, p), models)
               for p in ("value", "start", "end", "step") if p in props}}


def _run_js(args, code, cb_obj=None):
    """``{Div model id: text}`` after *code* ran with *args* under node."""
    return _run_js_full(args, code, cb_obj)["divs"]


def _run_js_full(args, code, cb_obj=None):
    """``{"divs": {id: text}, "sources": {id: data}}`` after *code* ran."""
    models = {}
    payload = {"models": models, "args": _encode(dict(args), models),
               "code": code, "cb_obj": cb_obj}
    with tempfile.NamedTemporaryFile("w", suffix=".cjs", delete=False,
                                     encoding="utf-8") as fh:
        fh.write("const RAW = " + json.dumps(payload) + ";\n" + _RUNNER)
        path = fh.name
    try:
        res = subprocess.run([_node(), path], capture_output=True, text=True,
                             timeout=300)
        assert res.returncode == 0, (
            "the page's own callback failed under node:\n" + res.stderr[:1500])
        return json.loads(res.stdout)
    finally:
        os.unlink(path)
_CARD_VALUE = re.compile(r'id="kpi_val_([^"]*)"[^>]*>([^<]*)<')


def _card(text):
    """``(name, value text)`` of one KPI card's HTML."""
    m = _CARD_VALUE.search(text or "")
    assert m, "no KPI value in the card: %r" % (text or "")[:300]
    return m.group(1), m.group(2)


def _cards(texts):
    out = {}
    for t in texts:
        if 'id="kpi_val_' in (t or ""):
            name, val = _card(t)
            out[name] = val
    return out


def _saved(tmp_path, spec, df):
    sp, dp = _write_inputs(tmp_path, spec, df)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    return r


def _saved_filter_move(r, index, value):
    """The cards after filter *index* moves to *value*, by the page's own
    filter callback."""
    w = r.filter_widgets[index]
    cb = r.filter_callbacks[index]
    assert cb.code == dr._FILTER_JS
    old = w.value
    w.value = value
    try:
        texts = _run_js(cb.args, cb.code)
    finally:
        w.value = old
    return _cards(texts.values())


def _brush_callbacks(src):
    out = []
    for lst in (src.selected.js_property_callbacks or {}).values():
        out.extend(lst if isinstance(lst, list) else [lst])
    return out


def _saved_brush(r, graph, indices):
    """The cards after rows *indices* of *graph*'s source are selected, by
    the callback the page attached to that source's selection."""
    cbs = _brush_callbacks(r.sources[graph])
    assert len(cbs) == 1, "expected one selection callback, got %d" % len(cbs)
    texts = _run_js(cbs[0].args, cbs[0].code,
                    cb_obj={"indices": list(indices)})
    return _cards(texts.values())


def _served_app(tmp_path, spec, df):
    sp, dp = _write_inputs(tmp_path, spec, df)
    op = os.path.join(str(tmp_path), "app_%d.py" % next(_SEQ))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(sp, dp).build(op)
    with open(op, encoding="utf-8") as fh:
        return _load_app(fh.read(), "hc4_%d" % next(_SEQ))


def _served_session(ns):
    doc = Document()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ns["make_document"](doc)
    return doc


def _served_cards(doc):
    return _cards(d.text for d in doc.select({"type": Div}))


def _served_widget(doc, varname):
    ws = [w for w in doc.select({"type": Select})]
    ws += [w for w in doc.select({"type": RangeSlider})]
    ws += [w for w in doc.select({"type": Slider})]
    hit = [w for w in ws if getattr(w, "_dash_var", None) == varname]
    assert len(hit) == 1, "no single widget for %s" % varname
    return hit[0]


def _served_filter_move(ns, varname, value):
    """A fresh session's cards after the widget over *varname* moves."""
    doc = _served_session(ns)
    w = _served_widget(doc, varname)
    old = w.value
    fired = 0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        w.value = value
        # A Select recomputes on "value", a slider on "value_throttled".
        for attr in ("value", "value_throttled"):
            for cb in w._callbacks.get(attr, []):
                cb(attr, old, value)
                fired += 1
    assert fired == 1, "expected one recompute callback, fired %d" % fired
    return _served_cards(doc)


def _served_brush(ns, indices):
    """A fresh session's cards after rows *indices* of the one brushable
    source are selected."""
    doc = _served_session(ns)
    srcs = [s for s in doc.select({"type": dr.ColumnDataSource})
            if "index" in s.data and s.selected._callbacks.get("indices")]
    assert len(srcs) == 1, "expected one brushable source, got %d" % len(srcs)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        srcs[0].selected.indices = list(indices)
    return _served_cards(doc)
#: One filter of each type, and the value each is moved to.
_FILTERS = [{"varname": "foreign", "type": "dropdown"},
            {"varname": "weight", "type": "range"},
            {"varname": "mpg", "type": "slider"}]
#: A KPI's own qualifier: (if, in).
_VARIANTS = {"none": ("", ""), "f1": ("foreign==1", ""),
             "f0": ("foreign==0", ""), "in50": ("", "1/50"),
             "in1": ("", "1/1")}


def _kname(stat):
    return "k_" + stat.replace(".", "_")


def _kpi_spec(var, variant, stats, update="both", filters=None):
    if_expr, in_expr = _VARIANTS[variant]
    kpis = [{"name": _kname(s), "stat": s, "var": var, "fmt": "%20.10f",
             "title": "T", "subtitle": "S", "color": "", "bgcolor": "",
             "update": update, "if_expr": if_expr, "in_expr": in_expr}
            for s in stats]
    return {
        "graphs": [{"plots": [{"type": "scatter", "yvar": "mpg",
                               "xvar": "weight", "options": {}}],
                    "graph_options": {"name": "g1", "title": "g1"},
                    "if_expr": "", "in_expr": ""}],
        "kpis": kpis,
        "build_options": {
            "layout": "auto", "link": "", "theme": "", "title": "",
            "subtitle": "",
            "filters": list(_FILTERS if filters is None else filters),
            "registry": "g1 " + " ".join(k["name"] for k in kpis)}}


def _agrees(text, want):
    """A card's text against Stata's value: a missing value is '.'."""
    if want is None:
        return text == "."
    try:
        got = float(text.replace(",", ""))
    except ValueError:
        return False
    return math.isclose(got, float(want), rel_tol=1e-9, abs_tol=1e-9)


def _pair_spec(link="", filters=None, plots2=None):
    """Two graphs; the second draws *plots2* (default: price on weight)."""
    return {"graphs": [
        {"plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                    "options": {}}],
         "graph_options": {"name": "g1"}, "if_expr": "", "in_expr": ""},
        {"plots": plots2 or [{"type": "scatter", "yvar": "price",
                              "xvar": "weight", "options": {}}],
         "graph_options": {"name": "g2"}, "if_expr": "", "in_expr": ""}],
        "kpis": [],
        "build_options": {"layout": "auto", "link": link, "theme": "",
                          "title": "", "subtitle": "",
                          "filters": list(filters or []),
                          "registry": "g1 g2"}}
