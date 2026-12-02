"""Helpers of ``test/test_scheme_linewidth.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_scheme_linewidth`` takes
them back by name."""
import itertools
import json
import os
import sys
import warnings
import numpy as np
import pandas as pd
import pytest
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))
import dash_render as dr  # noqa: E402
from conftest import make_data_json, load_app  # noqa: E402
from dash_render import SchemeParser  # noqa: E402


@pytest.fixture
def wd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path
_SEQ = itertools.count()
_N = 40
_DF = pd.DataFrame({
    "x": np.linspace(1.0, 40.0, _N),
    "x2": np.linspace(2.0, 41.0, _N),
    "y": np.sin(np.linspace(0, 3, _N)) * 10 + 20 + np.linspace(0, 5, _N),
    "y2": np.cos(np.linspace(0, 3, _N)) * 10 + 30,
    "lo": np.linspace(5.0, 15.0, _N),
    "hi": np.linspace(20.0, 35.0, _N),
    "lo2": np.linspace(3.0, 12.0, _N),
    "hi2": np.linspace(25.0, 40.0, _N),
})


def _layers(ptype):
    if ptype in {"rline", "rarea", "rspike", "rcap", "rcapsym",
                 "rconnected", "rbar"}:
        return [{"type": ptype, "yvar1": "lo", "yvar2": "hi", "xvar": "x",
                 "options": {}},
                {"type": ptype, "yvar1": "lo2", "yvar2": "hi2", "xvar": "x",
                 "options": {}}]
    if ptype.startswith("pc"):
        return [{"type": ptype, "y1var": "lo", "x1var": "x", "y2var": "hi",
                 "x2var": "x2", "options": {}},
                {"type": ptype, "y1var": "lo2", "x1var": "x", "y2var": "hi2",
                 "x2var": "x2", "options": {}}]
    if ptype == "function":
        return [{"type": "function", "expr": "x", "options": {}},
                {"type": "function", "expr": "2*x", "options": {}}]
    if ptype == "kdensity":
        return [{"type": "kdensity", "var": "y", "options": {}},
                {"type": "kdensity", "var": "y2", "options": {}}]
    # Flipped (WP-34 PIC-1): an area is outlined by default, as twoway
    # outlines it; lcolor(red) only forced the outline.
    opts = {}
    return [{"type": ptype, "yvar": "y", "xvar": "x", "options": dict(opts)},
            {"type": ptype, "yvar": "y2", "xvar": "x", "options": dict(opts)}]


def _spec(plots, scheme):
    return {"graphs": [{"plots": plots,
                        "graph_options": {"name": "g1", "title": '"t"'},
                        "if_expr": "", "in_expr": ""}],
            "kpis": [],
            "build_options": {"layout": "auto", "link": "", "filter": "",
                              "theme": "", "scheme": scheme,
                              "session_scheme": "", "title": "",
                              "subtitle": "", "registry": "g1", "tabs": "",
                              "filter_position": "top", "csv": "0",
                              "level": "95", "formats": {}, "limits": {}}}


def _figure(mode, wd, plots, scheme):
    from bokeh.document import Document
    from bokeh.plotting import figure as _fig_cls
    tag = next(_SEQ)
    sp = wd / ("spec_%d.json" % tag)
    dp = wd / ("data_%d.json" % tag)
    sp.write_text(json.dumps(_spec(plots, scheme)), encoding="utf-8")
    dp.write_text(json.dumps(make_data_json(_DF)), encoding="utf-8")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if mode == "saved":
            r = dr.DashRenderer(str(sp), str(dp))
            return list(r._build_figures().values())[0]
        ap = str(wd / ("app_%d.py" % tag))
        dr.ServerAppBuilder(str(sp), str(dp)).build(ap)
        mod = load_app(ap, "_lw_app_%d" % tag, draw=False)
        doc = Document()
        mod.make_document(doc)
    figs = [m for root in doc.roots for m in root.references()
            if isinstance(m, _fig_cls)]
    assert len(figs) == 1
    return figs[0]


class _ParsesAScheme:
    """A test class that writes a scheme into the working folder and parses
    it by name."""

    @staticmethod
    def _parse(wd, name, text):
        (wd / (name + ".scheme")).write_text(text, encoding="utf-8")
        return SchemeParser(name)
