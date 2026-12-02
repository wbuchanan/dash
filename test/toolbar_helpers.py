"""Helpers of ``test/test_toolbar.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_toolbar`` takes
them back by name."""
import itertools
import os
import sys
import warnings
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HERE)
import dash_render as dr
from adversarial_matrix_helpers import (
    _app_source,
    _load_app,
    _session,
    _write_inputs)
_SEQ = itertools.count()
#: The nine tools every figure carries, in toolbar order.
_NINE = ("PanTool", "WheelZoomTool", "BoxZoomTool", "BoxSelectTool",
         "LassoSelectTool", "UndoTool", "RedoTool", "ResetTool", "SaveTool")
_SCATTER = {"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}
_LINE = {"type": "line", "yvar": "price", "xvar": "weight", "options": {}}
_HIST = {"type": "histogram", "var": "mpg", "options": {}}


def _graph(name, plots=None, **gopts):
    go = {"name": name}
    go.update(gopts)
    return {"name": name, "graph_options": go, "options": dict(go),
            "plots": [dict(p) for p in (plots or [_SCATTER])],
            "if_expr": "", "in_expr": ""}


def _kpi(name="k1"):
    return {"name": name, "stat": "mean", "var": "mpg", "fmt": "%9.2f",
            "title": "Mean mpg", "subtitle": "", "color": "", "bgcolor": "",
            "update": "filter", "if_expr": "", "in_expr": ""}


def _spec(graphs, kpis=(), **build):
    """A master spec; the registry is the graphs then the KPIs."""
    bo = {"layout": "auto", "link": "", "filter": "", "theme": "default",
          "title": "", "subtitle": "", "tabs": "", "filter_position": "top",
          "registry": " ".join([g["name"] for g in graphs] +
                               [k["name"] for k in kpis])}
    bo.update(build)
    return {"graphs": list(graphs), "kpis": list(kpis), "build_options": bo}
#: Every kind of grid the dashboard builds, and the cells that go in one.
_CORPUS = {
    "two graphs": lambda: _spec([_graph("g1"), _graph("g2", [_LINE])]),
    "a by() graph beside a graph": lambda: _spec(
        [_graph("g1", by="foreign"), _graph("g2", [_LINE])]),
    "tabs, one graph left over": lambda: _spec(
        [_graph("g1"), _graph("g2", [_LINE]), _graph("g3", [_HIST])],
        tabs="A: g1 / B: g2"),
    "a by() graph in a tab": lambda: _spec(
        [_graph("g1", by="foreign"), _graph("g2", [_LINE])], tabs="A: g1"),
    "a KPI, a filter and a link": lambda: _spec(
        [_graph("g1"), _graph("g2", [_LINE])], kpis=[_kpi()],
        link="g1 g2", filter="foreign, type(dropdown)"),
    "layout() placement": lambda: _spec(
        [_graph("g1"), _graph("g2", [_LINE])], layout="g2:1,1 g1:1,2"),
}


def _saved(tmp_path, spec):
    """``(renderer, html)`` from the saved-dashboard renderer."""
    sp, dp = _write_inputs(tmp_path, spec)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = dr.DashRenderer(sp, dp)
        html = r.render()
    return r, html


def _served(tmp_path, spec):
    """``(document, namespace, source)``: one session of the generated app."""
    src = _app_source(tmp_path, spec)
    ns = _load_app(src, "toolbar_%d" % next(_SEQ))
    return _session(ns), ns, src


def _names(fig):
    return [type(t).__name__ for t in fig.tools]
