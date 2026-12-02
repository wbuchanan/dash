"""Helpers of ``test/test_unlabelled_variables.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_unlabelled_variables`` takes
them back by name."""
import itertools
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))
import dash_render as dr  # noqa: E402
from string_value_export_helpers import FakeSfi  # noqa: E402
_SEQ = itertools.count()
# ---------------------------------------------------------------------------
# The data: 12 rows mirroring scripts/extract_unlabelled_truth.do's _zu_data.
# ---------------------------------------------------------------------------
_NAMES = ["x", "y", "y1", "y2", "z", "g", "t", "w"]
_N = range(1, 13)
_COLUMNS = {
    "x": [2.0 * n for n in _N],
    "y": [n + 0.5 for n in _N],
    "y1": [float(n) for n in _N],
    "y2": [n + 3.0 for n in _N],
    "z": [float(n % 4) for n in _N],
    "g": [float(n % 2) for n in _N],
    "t": [14610.0 + n for n in _N],
    "w": [1.5 * n for n in _N],
}


def _write_data(tmp_path, labels=None):
    path = str(tmp_path / f"data_{next(_SEQ)}.json")
    dr._dash_write_stata_data(
        path, " ".join(_NAMES),
        sfi=FakeSfi(dict(_COLUMNS), {v: "double" for v in _NAMES},
                    var_labels=dict(labels or {})))
    return path


def _filter(var, ftype):
    return {"var": var, "varname": var, "type": ftype, "exclude": [],
            "label": ""}


def _spec(graphs, filters=None):
    """*graphs* is a list of (name, plots, graph_options)."""
    gs = []
    for name, plots, go in graphs:
        go = dict(go or {})
        go["name"] = name
        gs.append({"name": name, "graph_options": go, "options": dict(go),
                   "plots": plots, "if_expr": "", "in_expr": ""})
    bo = {"layout": "auto", "link": "", "filter": "", "theme": "",
          "scheme": "", "session_scheme": "", "title": "", "subtitle": "",
          "registry": " ".join(g[0] for g in graphs), "tabs": "",
          "filter_position": "top", "level": "95",
          "formats": {"t": "%td"}}
    if filters:
        bo["filters"] = list(filters)
    return {"graphs": gs, "kpis": [], "build_options": bo}


def _text(v):
    if isinstance(v, dict):
        return v.get("value")
    val = getattr(v, "value", None)
    if val is not None:
        return val
    return v
