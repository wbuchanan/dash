"""Helpers of ``test/test_display_format_sites.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_display_format_sites`` takes
them back by name."""
import itertools
import json
import os
import sys
import tempfile
import warnings
from collections import namedtuple
import numpy as np
import pandas as pd
from bokeh.document import Document
from bokeh.models import CustomJSHover, CustomJSTickFormatter
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from conftest import make_data_json, load_app  # noqa: E402
from js_runner import JsSession, mask_parity, run_js  # noqa: E402,F401
_SEQ = itertools.count()
_TMP = tempfile.mkdtemp(prefix="dash_fmt_sites_")
MODES = ("standalone", "served")
# Ten auto-like rows.  when is %td from 02jan2000; whenm %tm 2000m1..m3;
# whenc/whenC one hour apart from 02jan2000 00:00:00 (Stata ms).
_DF = pd.DataFrame({
    "price": [4099.0, 4749.0, 3799.0, 4816.0, 5788.0, 4453.0, 5189.0,
              10372.0, 4082.0, 11385.0],
    "mpg": [22.0, 17.0, 25.0, 30.0, 21.0, 19.0, 14.0, 28.0, 16.0, 23.0],
    "foreign": [0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0],
    "when": [14611.0 + i for i in range(10)],
    "whenm": [480.0, 480.0, 481.0, 481.0, 481.0, 482.0, 482.0, 482.0,
              480.0, 481.0],
    "whenq": [160.0, 160.0, 161.0, 161.0, 162.0, 162.0, 163.0, 163.0,
              160.0, 161.0],
    "whenh": [80.0, 81.0] * 5,
    "whenw": [2080.0, 2081.0, 2082.0, 2083.0, 2084.0] * 2,
    "wheny": [2000.0, 2001.0, 2002.0, 2003.0, 2004.0] * 2,
    "whenc": [14611.0 * 86_400_000 + 3_600_000.0 * i for i in range(10)],
    "whenC": [14611.0 * 86_400_000 + 3_600_000.0 * i for i in range(10)],
    "f": [float(np.float32(0.1 * (i + 1))) for i in range(10)],
})
_FORMATS = {"price": "%8.0gc", "mpg": "%8.0g", "foreign": "%8.0g",
            "when": "%td", "whenm": "%tm", "whenq": "%tq", "whenh": "%th",
            "whenw": "%tw", "wheny": "%ty", "whenc": "%tc", "whenC": "%tC",
            "f": "%9.0g"}
_STORAGE = {"price": "int", "mpg": "int", "foreign": "byte",
            "when": "float", "whenm": "float", "whenq": "float",
            "whenh": "float", "whenw": "float", "wheny": "float",
            "whenc": "double", "whenC": "double", "f": "float"}
_VL = {"origin": {"0": "Domestic", "1": "Foreign"}}
_VLN = {"foreign": "origin"}
Built = namedtuple("Built", "mode models warnings obj")
from conftest import render_models  # noqa: E402


def _graph(name, plots, **go):
    opts = {"name": name}
    opts.update(go)
    return {"name": name, "graph_options": opts, "options": dict(opts),
            "plots": plots, "if_expr": "", "in_expr": ""}


def _scatter(y, x, **opts):
    return {"type": "scatter", "yvar": y, "xvar": x, "options": opts}


def spec_of(graphs=(), filters="", formats=None, kpis=()):
    graphs = list(graphs)
    names = [g["name"] for g in graphs] + [k["name"] for k in kpis]
    return {"graphs": graphs, "kpis": list(kpis),
            "build_options": {
                "layout": "auto", "link": "", "theme": "", "scheme": "",
                "session_scheme": "", "title": "", "subtitle": "",
                "registry": " ".join(names), "tabs": "", "filter": filters,
                "filter_position": "top", "level": "95",
                "formats": dict(_FORMATS if formats is None else formats)}}


def build(mode, spec, df=None, storage=None):
    """The dashboard in *mode*: every model it holds, its warnings, and the
    renderer (saved) or document (served)."""
    df = _DF if df is None else df
    tag = next(_SEQ)
    sp = os.path.join(_TMP, f"spec_{tag}.json")
    dp = os.path.join(_TMP, f"data_{tag}.json")
    data = make_data_json(df, _VL, _VLN)
    st = dict(_STORAGE if storage is None else storage)
    data["StataJSON"]["storageTypes"] = {k: v for k, v in st.items()
                                         if k in df.columns}
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    with open(dp, "w") as fh:
        json.dump(data, fh)
    if mode == "standalone":
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            r = dr.DashRenderer(sp, dp)
            render_models(r)
        root = getattr(r, "_last_layout_root", None)
        models = [] if root is None else list(root.references())
        return Built(mode, models, [str(w.message) for w in caught], r)
    ap = os.path.join(_TMP, f"app_{tag}.py")
    with warnings.catch_warnings(record=True) as built:
        warnings.simplefilter("always")
        dr.ServerAppBuilder(sp, dp).build(ap)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mod = load_app(ap, f"_fmtsites_{tag}", draw=False)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = Document()
        mod.make_document(doc)
    seen = {}
    for root in doc.roots:
        for m in root.references():
            seen[m.id] = m
    return Built(mode, list(seen.values()),
                 [str(w.message) for w in list(built) + list(caught)], doc)


def _saved_mask(df, filter_specs, widgets):
    """The saved page's ``dash_filter_mask`` (under node) on *df*: the
    saved half of js_runner.mask_parity, the columns in the page's own
    encoding.  *widgets* is one ``{"value", "start", "end"}`` per spec."""
    orig = {col: [dr._dash_json_value(v) for v in df[col].tolist()]
            for col in df.columns}
    return run_js(
        dr._DASH_FILTER_MASK_JS
        + "\nconst orig = " + json.dumps(orig)
        + ";\nconst specs = " + json.dumps(filter_specs)
        + ";\nconst widgets = " + json.dumps(widgets)
        + ";\nprocess.stdout.write(JSON.stringify("
        "dash_filter_mask(orig, specs, widgets)));")


def js_texts(model, values, param):
    """What *model*'s JavaScript (a CustomJSTickFormatter or CustomJSHover)
    writes for each of *values*, passed as *param* ("tick" or "value"),
    under node -- the page's own code with its own args."""
    assert isinstance(model, (CustomJSTickFormatter, CustomJSHover)), (
        f"not a Stata formatter: {type(model).__name__} "
        f"{getattr(model, 'format', '')!r}")
    names = list(model.args)
    argv = [model.args[k] for k in names]
    extra = ["format", "special_vars"] if param == "value" else [
        "index", "ticks"]
    src = ("const f = new Function(...%s, %s, ...%s, %s);\n"
           "const out = %s.map((v) => f(...%s, v, undefined, undefined));\n"
           "process.stdout.write(JSON.stringify(out));"
           % (json.dumps(names), json.dumps(param), json.dumps(extra),
              json.dumps(model.code), json.dumps(values), json.dumps(argv)))
    return run_js(src)
