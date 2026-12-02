"""Helpers of ``test/test_tabs_layout_edges.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_tabs_layout_edges`` takes
them back by name."""
import itertools
import json
import os
import sys
import tempfile
import warnings
import pandas as pd
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr
from conftest import load_app, make_data_json, render_models
_SEQ = itertools.count()
_TMP = tempfile.mkdtemp(prefix="dash_tabs_edges_")
_DF = pd.DataFrame({"mpg": [22.0, 18.0, 25.0, 30.0],
                    "weight": [2930.0, 3350.0, 2200.0, 1800.0]})


def _spec(names, layout="auto", tabs=""):
    graphs = [{"name": n, "graph_options": {"name": n, "title": n},
               "options": {},
               "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                          "options": {}}]} for n in names]
    return {"graphs": graphs, "kpis": [],
            "build_options": {"layout": layout, "link": "", "filter": "",
                              "theme": "", "scheme": "", "session_scheme": "",
                              "title": "", "subtitle": "",
                              "registry": " ".join(names), "tabs": tabs,
                              "filter_position": "top", "level": "95",
                              "formats": {}}}


def _write(spec):
    tag = next(_SEQ)
    sp = os.path.join(_TMP, "spec_%d.json" % tag)
    dp = os.path.join(_TMP, "data_%d.json" % tag)
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    with open(dp, "w") as fh:
        json.dump(make_data_json(_DF), fh)
    return tag, sp, dp


def _root(mode, spec):
    """The layout root each mode draws, and the warnings it raised."""
    dr._dash_reset_notes()
    tag, sp, dp = _write(spec)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        if mode == "saved":
            r = dr.DashRenderer(sp, dp)
            render_models(r)
            roots = [r._last_layout_root]
        else:
            from bokeh.document import Document
            ap = os.path.join(_TMP, "app_%d.py" % tag)
            dr.ServerAppBuilder(sp, dp).build(ap)
            mod = load_app(ap, "_tabs_edges_app_%d" % tag, draw=False)
            doc = Document()
            mod.make_document(doc)
            roots = list(doc.roots)
    return roots, [str(w.message) for w in caught]
