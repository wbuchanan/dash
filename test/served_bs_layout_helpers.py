"""Helpers of ``test/test_served_bs_layout.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_served_bs_layout`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)
from adversarial_matrix_helpers import _SCATTER


def _graph(name, **go):
    """A scatter titled with its own name, so a served figure says which
    graph it is: the app's figure dictionary is local to make_document."""
    opts = {"name": name, "title": name}
    opts.update(go)
    return {"plots": [dict(_SCATTER)], "graph_options": opts,
            "if_expr": "", "in_expr": ""}


def _kpi(name):
    return {"name": name, "stat": "mean", "var": "mpg", "fmt": "%9.2f",
            "title": name, "subtitle": "", "color": "", "bgcolor": "",
            "update": "filter", "if_expr": "", "in_expr": ""}


def _spec(graphs, kpis=(), layout="bs", graph_options=None, **bo):
    """Graphs then KPI cards, registered in that order, under *layout*.
    *graph_options* is ``{graph name: {option: value}}``."""
    build = {"layout": layout, "link": "", "theme": "", "title": "",
             "subtitle": "", "registry": " ".join(list(graphs) + list(kpis)),
             "tabs": "", "filter_position": "top"}
    build.update(bo)
    return {"graphs": [_graph(g, **(graph_options or {}).get(g, {}))
                       for g in graphs],
            "kpis": [_kpi(k) for k in kpis],
            "build_options": build}
