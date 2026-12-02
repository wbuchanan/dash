"""Helpers of ``test/test_size_units.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_size_units`` takes
them back by name."""
import itertools
import json
import os
import sys
import warnings
from pathlib import Path
import pandas as pd
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))
import dash_render as dr  # noqa: E402
from conftest import make_data_json, load_app  # noqa: E402
_SEQ = itertools.count()
_DF = pd.DataFrame({
    "mpg": [22.0, 17.0, 25.0, 30.0, 21.0, 19.0, 14.0, 28.0, 16.0, 23.0],
    "weight": [2930.0, 3350.0, 2200.0, 1800.0, 3000.0, 3100.0, 4080.0,
               2010.0, 3600.0, 2650.0],
    "price": [4099.0, 4749.0, 3799.0, 4816.0, 5788.0, 4453.0, 5189.0,
              10372.0, 4082.0, 11385.0],
    "foreign": [0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0],
    "make": ["AMC Concord", "AMC Pacer", "AMC Spirit", "Buick Century",
             "Buick Electra", "Buick LeSabre", "Buick Opel", "Buick Regal",
             "Buick Riviera", "Buick Skylark"],
})
_DF["mpg2"] = _DF["mpg"] + 5.0
_DF["weight2"] = _DF["weight"] + 300.0
from conftest import drawn_renderers  # noqa: E402


def _spec(plots, scheme, go=None, bo=None):
    g = {"name": "g1", "title": '"t"'}
    g.update(go or {})
    b = {"layout": "auto", "link": "", "filter": "", "theme": "",
         "scheme": scheme, "session_scheme": "", "title": "",
         "subtitle": "", "registry": "g1", "tabs": "",
         "filter_position": "top", "csv": "0", "level": "95",
         "formats": {}, "limits": {}}
    b.update(bo or {})
    return {"graphs": [{"plots": plots, "graph_options": g,
                        "if_expr": "", "in_expr": ""}],
            "kpis": [], "build_options": b}


def _inputs(wd, plots, scheme, go, bo):
    tag = next(_SEQ)
    wd = Path(wd)
    sp = wd / ("spec_%d.json" % tag)
    dp = wd / ("data_%d.json" % tag)
    sp.write_text(json.dumps(_spec(plots, scheme, go, bo)), encoding="utf-8")
    dp.write_text(json.dumps(make_data_json(_DF)), encoding="utf-8")
    return tag, str(sp), str(dp)


def _is_figure(m):
    from bokeh.plotting import figure as _fig_cls
    return isinstance(m, _fig_cls)


def _build(mode, wd, plots, scheme="s2color", go=None, bo=None, patch=None):
    """(every figure, the notes, the served document or None).

    *patch* is called with the GlyphMapper class the mode draws with (the
    module's, or the served app's own copy) before anything is drawn.
    """
    from bokeh.document import Document
    tag, sp, dp = _inputs(wd, plots, scheme, go, bo)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        if mode == "saved":
            dr._dash_reset_notes()
            if patch is not None:
                patch(dr.GlyphMapper)
            r = dr.DashRenderer(sp, dp)
            figs = list(r._build_figures().values())
            doc = None
        else:
            ap = str(Path(wd) / ("app_%d.py" % tag))
            dr.ServerAppBuilder(sp, dp).build(ap)
            # The app's import renders once on its own; its notes are not
            # the document's (test_option_validation._both loads it so).
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                mod = load_app(ap, "_su_app_%d" % tag, draw=False)
            # The import's own render leaves its models in the global
            # document; clear them so a loop of builds stays as fast as one.
            from bokeh.io import curdoc
            curdoc().clear()
            if patch is not None:
                patch(mod.GlyphMapper)
            doc = Document()
            mod.make_document(doc)
            figs = [m for root in doc.roots for m in root.references()
                    if _is_figure(m)]
    return figs, [str(w.message) for w in caught], doc


def _figure(mode, wd, plots, scheme="s2color", go=None, bo=None):
    """The one figure *plots* draw in *mode* under *scheme*."""
    figs, _, _ = _build(mode, wd, plots, scheme, go, bo)
    assert len(figs) == 1, figs
    return figs[0]


def _figure_notes(mode, wd, plots, scheme="s2color", go=None, bo=None):
    figs, notes, _ = _build(mode, wd, plots, scheme, go, bo)
    assert len(figs) == 1, figs
    return figs[0], notes


def _sc(**o):
    return {"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": o}


def _scatters(fig):
    return [r for r in drawn_renderers(fig)
            if type(getattr(r, "glyph", None)).__name__ == "Scatter"]


def _marker(fig):
    """The first Scatter glyph's size, in px."""
    sc = _scatters(fig)
    assert sc, "no Scatter glyph"
    return float(sc[0].glyph.size)
