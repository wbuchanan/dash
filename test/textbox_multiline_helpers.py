"""Helpers of ``test/test_textbox_multiline.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_textbox_multiline`` takes
them back by name."""
import json
import os
import sys
import warnings
import pandas as pd
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr
from conftest import make_data_json, make_spec, exec_app
_DF = pd.DataFrame({"y": [1.0, 2.0, 3.0, 4.0], "x": [1.0, 2.0, 3.0, 4.0]})
_BT, _AP = "`", "'"


def _cq(text):
    """*text* in Stata's compound quotes, as the spec carries a compound-
    quoted string: a backtick and a double quote, the text, a double quote
    and an apostrophe."""
    return _BT + '"' + text + '"' + _AP
_PLOT = {"type": "scatter", "yvar": "y", "xvar": "x", "options": {},
         "if_expr": "", "in_expr": ""}
_CURDOC_ATTACH = "if __name__ != '__main__':\n    make_document(curdoc())"


def _drawn(fig):
    """The text one figure draws: its title (and the title's colour and
    size), its text boxes' text (Labels, and side-panel Titles since WP-30
    P1.2a), and its axis titles."""
    from bokeh.models import Label, Title
    labels = [m.text for side in ("above", "below", "left", "right",
                                  "center")
              for m in getattr(fig, side)
              if isinstance(m, Label) or (isinstance(m, Title)
                                          and m is not fig.title)]
    title = fig.title
    return {
        "title": None if title is None else title.text,
        "title_color": None if title is None else title.text_color,
        "title_size": None if title is None else title.text_font_size,
        "labels": sorted(labels),
        "xtitle": fig.xaxis[0].axis_label,
        "ytitle": fig.yaxis[0].axis_label,
    }


def _both_modes(tmp_path, graph_options):
    """``(saved, served, page)`` for one scatter with *graph_options*: what
    the saved renderer's figure draws, what the generated app's figure
    draws (its make_document, on a fresh Document), and the saved page."""
    from bokeh.document import Document
    from bokeh.models import Plot
    spec = make_spec([dict(_PLOT)])
    spec["graphs"][0]["graph_options"].update(graph_options)
    sp, dp, ap = (str(tmp_path / n) for n in ("spec.json", "data.json",
                                              "app.py"))
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump(spec, fh)
    with open(dp, "w", encoding="utf-8") as fh:
        json.dump(make_data_json(_DF), fh)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        renderer = dr.DashRenderer(sp, dp)
        page = renderer.render()
        dr.ServerAppBuilder(sp, dp).build(ap)
    with open(ap, encoding="utf-8") as fh:
        src = fh.read()
    assert _CURDOC_ATTACH in src, "the generated app's curdoc attach moved"
    ns = {"__name__": "dash_textbox_app"}
    doc = Document()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        exec_app(src.replace(_CURDOC_ATTACH, "pass"), "dash_textbox_app.py",
                 ns)
        ns["make_document"](doc)
    saved = [_drawn(f) for f in renderer.figures.values()]
    served = [_drawn(f) for f in doc.select({"type": Plot})]
    assert len(saved) == 1 and len(served) == 1, (saved, served)
    return saved[0], served[0], page
