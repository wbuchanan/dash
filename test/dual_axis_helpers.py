"""Helpers of ``test/test_dual_axis.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_dual_axis`` takes
them back by name."""
import sys
import os
import json
import tempfile
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from dash_render import DashRenderer


def _make_spec_and_data(plots, graph_opts=None):
    """Return (spec_dict, data_json_dict) for a single-graph dashboard."""
    n = 20
    np.random.seed(0)
    data = {
        "x":    list(range(1, n + 1)),
        "y1":   np.random.uniform(0, 100, n).tolist(),
        "y2":   np.random.uniform(1000, 5000, n).tolist(),
        "y3":   np.random.uniform(-1, 1, n).tolist(),
    }
    data_json = {
        "StataJSON": {
            "variableNames": list(data.keys()),
            "variableLabels": {k: k for k in data},
            "valueLabels": {},
            "valueLabelNames": {},
            "variableTypeIsString": {k: False for k in data},
            "values": [{k: data[k][i] for k in data} for i in range(n)],
        }
    }
    spec = {
        "graphs": [{
            "plots": plots,
            "graph_options": graph_opts or {"name": "fig1"},
            "if_expr": "",
            "in_expr": "",
        }],
        "kpis": [],
        "build_options": {
            "layout": "auto", "link": "", "filter": "",
            "theme": "default", "title": "", "subtitle": "",
            "registry": "fig1",
        },
    }
    return spec, data_json
import importlib.util as _ilu
import itertools as _it
_LONE_SEQ = _it.count()


def _lone_figure(mode, plots, graph_opts=None):
    """The one figure the saved renderer or the served app draws."""
    from bokeh.document import Document
    from bokeh.plotting import figure as _fig_cls
    import dash_render as _dr
    spec, data_json = _make_spec_and_data(plots, graph_opts)
    d = tempfile.mkdtemp(prefix="dash_lone_y2_")
    sp, dp = os.path.join(d, "spec.json"), os.path.join(d, "data.json")
    with open(sp, "w") as f:
        json.dump(spec, f)
    with open(dp, "w") as f:
        json.dump(data_json, f)
    if mode == "saved":
        r = DashRenderer(sp, dp)
        return list(r._build_figures().values())[0]
    ap = os.path.join(d, "app.py")
    _dr.ServerAppBuilder(sp, dp).build(ap)
    ms = _ilu.spec_from_file_location("_lone_y2_app_%d" % next(_LONE_SEQ), ap)
    mod = _ilu.module_from_spec(ms)
    ms.loader.exec_module(mod)
    doc = Document()
    mod.make_document(doc)
    figs = [m for root in doc.roots for m in root.references()
            if isinstance(m, _fig_cls)]
    assert len(figs) == 1, figs
    return figs[0]


def _axes(side):
    from bokeh.models import ContinuousAxis
    return [a for a in side if isinstance(a, ContinuousAxis)]
