"""Helpers of ``test/test_legend_column.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_legend_column`` takes
them back by name."""
import json
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
import by_axes_keys_helpers as bk  # noqa: E402


def _load(name):
    with open(os.path.join(_HERE, "fixtures", name), encoding="utf-8") as fh:
        return json.load(fh)
_COL = _load("legend_column_truth.json")
#: Command B of test/test_scale_frame.py.
_B = [bk._p("scatter"), bk._p("lfit")]
_BGO = {"title": '"T"', "subtitle": '"S"', "ytitle": '"Y"',
        "xtitle": '"X"', "note": '"N"'}


def _figure(mode, go, plots=None):
    from bokeh.models import Plot
    spec = bk._spec([bk._graph("g1", plots or _B, dict(_BGO, **go),
                               title=False)], scheme="s2color")
    roots, _notes, _o = bk._build(mode, spec)
    figs = [m for r in roots for m in r.references()
            if isinstance(m, Plot) and m.renderers
            and not str(m.name or "").startswith("dash_by_")]
    assert len(figs) == 1
    return figs[0]
_Y2P = [bk._p("scatter"), bk._p("lfit", yaxis="2")]


def _chrome():
    import responsive_probe
    return responsive_probe.find_chrome()
#: auto's variable labels for the variables drawn (twoway's key texts).
_AUTO_LABELS = {"mpg": "Mileage (mpg)", "weight": "Weight (lbs.)"}


def _chrome_page(mode, go, wd, stem):
    """A saved page, or the served app's document written by file_html, of
    command B with *go* (the second axis's lfit), on auto's data."""
    import warnings
    from conftest import auto_df, load_app, make_data_json
    g = {"name": "g1"}
    g.update(_BGO)
    g.update(go)
    b = {"layout": "auto", "link": "", "filter": "", "theme": "",
         "scheme": "s2color", "session_scheme": "", "title": "",
         "subtitle": "", "registry": "g1", "tabs": "",
         "filter_position": "top", "csv": "0", "level": "95",
         "formats": {}, "limits": {}}
    spec = {"graphs": [{"plots": _Y2P, "graph_options": g, "if_expr": "",
                        "in_expr": ""}], "kpis": [], "build_options": b}
    base = os.path.join(wd, "%s_%s" % (mode, stem))
    sp, dp, out = base + "_s.json", base + "_d.json", base + ".html"
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    with open(dp, "w") as fh:
        json.dump(make_data_json(auto_df.__wrapped__(),
                                 variable_labels=_AUTO_LABELS), fh)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if mode == "saved":
            html = dr.DashRenderer(sp, dp, out).render()
        else:
            from bokeh.document import Document
            from bokeh.embed import file_html
            from bokeh.io import curdoc
            from bokeh.resources import INLINE
            ap = base + "_app.py"
            dr.ServerAppBuilder(sp, dp).build(ap)
            mod = load_app(ap, "_lc_app_%s" % stem, draw=False)
            curdoc().clear()
            doc = Document()
            mod.make_document(doc)
            html = file_html(doc, resources=INLINE, title="legend column")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    return out
