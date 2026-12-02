"""Helpers of ``test/test_webgl_backend.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_webgl_backend`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
_N = 20_000


def _data(n=_N, groups=5):
    """``x = _n``, ``y = mod(_n, 97)``, ``y2 = y + 1`` and ``g``, *groups*
    equal groups, as StataJSON (built by hand: 20,000 rows through
    ``iterrows`` would cost seconds)."""
    names = ["y", "y2", "x", "g"]
    rows = [{"y": float(i % 97), "y2": float(i % 97 + 1), "x": float(i),
             "g": float((i - 1) * groups // n)} for i in range(1, n + 1)]
    return {"StataJSON": {
        "variableNames": names,
        "variableLabels": {v: "" for v in names},
        "valueLabels": {}, "valueLabelNames": {},
        "variableTypeIsString": {v: False for v in names},
        "values": rows}}


def _plot(ptype, y="y", **opts):
    return {"type": ptype, "yvar": y, "xvar": "x", "options": dict(opts)}


def _graph(name, plots, if_expr="", in_expr="", **go):
    go = dict(go, name=name)
    return {"name": name, "plots": plots, "graph_options": go,
            "options": dict(go), "if_expr": if_expr, "in_expr": in_expr}


def _spec(graphs, **bo):
    b = {"layout": "auto", "link": "", "filter": "", "theme": "",
         "scheme": "", "session_scheme": "", "title": "", "subtitle": "",
         "registry": " ".join(g["name"] for g in graphs), "tabs": "",
         "filter_position": "top", "level": "95", "formats": {}}
    b.update(bo)
    return {"graphs": graphs, "kpis": [], "build_options": b}
