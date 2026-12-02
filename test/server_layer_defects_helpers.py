"""Helpers of ``test/test_server_layer_defects.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_server_layer_defects`` takes
them back by name."""
from __future__ import annotations
import itertools
import json
import os
import sys
import warnings
import pandas as pd
from bokeh.document import Document
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr
from conftest import make_data_json, load_app
from conftest import drawn_renderers  # noqa: E402
from conftest import memo_build  # noqa: E402
_SEQ = itertools.count()
_DF = pd.DataFrame({
    "mpg":     [22.0, 17.0, 25.0, 30.0, 21.0, 19.0, 14.0, 28.0, 16.0, 23.0],
    "weight":  [2930.0, 3350.0, 2200.0, 1800.0, 3000.0, 3100.0, 4080.0,
                2010.0, 3600.0, 2650.0],
    "foreign": [0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0],
    "price":   [4099.0, 4749.0, 3799.0, 4816.0, 5788.0, 4453.0, 5189.0,
                10372.0, 4082.0, 11385.0],
})
#: Every plot type dash accepts, with the spec shape `dash.ado' writes for it.
_RANGE = {"rarea", "rbar", "rspike", "rcap", "rline", "rconnected",
          "rcapsym", "rscatter", "tsrline"}
_PC = {"pcspike", "pcarrow", "pcbarrow", "pcscatter", "pccapsym"}
#: WP-31 B1: the range-point types, y1 y2 y3 x.
_RANGEPT = {"rpcap", "rpspike"}
#: Derived from the dispatch tables, not written by hand: a plot type added
#: to the code is in every sweep here and in test_server_facets.py the same
#: day, and test_mode_parity.py cross-checks the same set against dash.ado.
ALL_TYPES = sorted(dr._dash_plot_type_names())


def plot_for(ptype, options=None, **extra):
    """The plot dict `dash.ado' emits for *ptype*, with *options* attached."""
    o = dict(options or {})
    if ptype in ("histogram", "kdensity"):
        p = {"type": ptype, "var": "mpg", "options": o}
    elif ptype in _RANGE:
        p = {"type": ptype, "yvar1": "mpg", "yvar2": "price",
             "xvar": "weight", "options": o}
    elif ptype in _PC:
        p = {"type": ptype, "y1var": "mpg", "x1var": "weight",
             "y2var": "price", "x2var": "foreign", "options": o}
    elif ptype in _RANGEPT:
        p = {"type": ptype, "yvar1": "mpg", "yvar2": "price",
             "yvar": "foreign", "xvar": "weight", "options": o}
    elif ptype in ("contour", "contourline"):
        # WP-31 B4b: z y x.
        p = {"type": ptype, "zvar": "price", "yvar": "mpg",
             "xvar": "weight", "options": o}
    elif ptype == "scatteri":
        p = {"type": ptype, "values": [[20.0, 3000.0], [30.0, 4000.0]],
             "options": o}
    elif ptype == "pci":
        # dash.ado writes `pci 20 3000 30 4000' as one record per segment,
        # y1 x1 y2 x2, as it writes pcarrowi's arrows.
        p = {"type": ptype, "values": [[20.0, 3000.0, 30.0, 4000.0]],
             "options": o}
    elif ptype == "pcarrowi":
        # dash.ado writes `pcarrowi 20 3000 30 4000 25 2000 22 3500' as one
        # record per arrow, in twoway's order: y1 x1 y2 x2.
        p = {"type": ptype, "values": [[20.0, 3000.0, 30.0, 4000.0],
                                       [25.0, 2000.0, 22.0, 3500.0]],
             "options": o}
    elif ptype == "function":
        p = {"type": ptype, "expr": "x^2", "options": o}
    else:
        p = {"type": ptype, "yvar": "mpg", "xvar": "weight", "options": o}
    p.update(extra)
    return p


def make_spec(plots, build_options=None, graph_options=None, kpis=None):
    bo = {"layout": "auto", "link": "", "filter": "", "theme": "",
          "scheme": "", "session_scheme": "", "title": "", "subtitle": "",
          "registry": "g1", "tabs": "", "filter_position": "top",
          "level": "95", "formats": {}}
    bo.update(build_options or {})
    if kpis and "registry" not in (build_options or {}):
        # Graphs and KPI cards share one registry, and only a registered
        # name is placed in the layout -- an unregistered KPI is built and
        # then dropped, which looks exactly like a KPI that was not built.
        bo["registry"] = " ".join(
            ["g1"] + [k.get("name", "") for k in kpis if k.get("name")])
    go = {"name": "g1"}
    go.update(graph_options or {})
    return {"graphs": [{"name": "g1", "graph_options": go,
                        "options": dict(graph_options or {}),
                        "plots": plots}],
            "kpis": list(kpis or []), "build_options": bo}


def _write(tmp_path, spec):
    tag = next(_SEQ)
    sp = tmp_path / f"spec_{tag}.json"
    dp = tmp_path / f"data_{tag}.json"
    sp.write_text(json.dumps(spec))
    dp.write_text(json.dumps(make_data_json(_DF)))
    return tag, str(sp), str(dp)


def standalone(tmp_path, spec):
    """(figures, html, warnings) from the saved-dashboard renderer."""
    _, sp, dp = _write(tmp_path, spec)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        html = r.render()
    return list(r.figures.values()), html, [str(w.message) for w in caught]


def served(tmp_path, spec):
    """(figures, document, warnings) from the generated server app.

    The import is deliberately OUTSIDE the warning capture.  A generated app
    calls ``make_document(curdoc())`` at import time, because that is what
    ``bokeh serve`` runs; importing it here and then calling
    ``make_document`` again builds the document twice, and every warning the
    build emits would be counted twice with it.
    """
    tag, sp, dp = _write(tmp_path, spec)
    ap = tmp_path / f"app_{tag}.py"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(sp, dp).build(str(ap))
        mod = load_app(str(ap), f"_wp10_{tag}", draw=False)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = Document()
        mod.make_document(doc)
    return _figures_of(doc), doc, [str(w.message) for w in caught]
_ONCE_DIR = None


def _once_dir():
    global _ONCE_DIR
    if _ONCE_DIR is None:
        import tempfile
        _ONCE_DIR = __import__("pathlib").Path(tempfile.mkdtemp(prefix="sld_once_"))
    return _ONCE_DIR


def _walk(doc):
    seen, out = set(), []

    def visit(m):
        if isinstance(m, (list, tuple)):
            for x in m:
                if x is not None and not isinstance(x, (int, float, str)):
                    visit(x)
            return
        if m is None or id(m) in seen:
            return
        seen.add(id(m))
        out.append(m)
        for attr in ("children", "tabs", "child"):
            k = getattr(m, attr, None)
            if k is not None:
                visit(k)

    for root in doc.roots:
        visit(root)
    return out


def _figures_of(doc):
    return [m for m in _walk(doc) if type(m).__name__ == "figure"]


def drawn_rows(figs):
    """Rows each renderer actually draws, honouring any CDSView filter."""
    if not figs:
        return []
    out = []
    for r in drawn_renderers(figs[0]):
        src = getattr(r, "data_source", None)
        if src is None:
            continue
        data = dict(src.data)
        first = next(iter(data), None)
        n = len(data[first]) if first else 0
        view = getattr(r, "view", None)
        filt = getattr(view, "filter", None) if view is not None else None
        idx = getattr(filt, "indices", None) if filt is not None else None
        if idx is None and filt is not None:
            bools = getattr(filt, "booleans", None)
            if bools is not None:
                idx = [i for i, b in enumerate(bools) if b]
        out.append((type(getattr(r, "glyph", None)).__name__,
                    len(idx) if idx is not None else n))
    return out


def once_in_dir(build):
    """*build* kept per spec, run in the folder the once-builds share."""
    @memo_build()
    def once(spec):
        return build(_once_dir(), spec)
    return once
