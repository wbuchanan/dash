"""Helpers of ``test/test_served_linked_views.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_served_linked_views`` takes
them back by name."""
import itertools
import os
import sys
import warnings
from bokeh.document import Document
from bokeh.models import (
    BooleanFilter,
    IndexFilter,
    RangeSlider,
    Select,
    Slider)
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from adversarial_matrix_helpers import _DF, _SCATTER, _load_app, _write_inputs
_SEQ = itertools.count()
#: The widget each filter type builds, the value it is moved to, and the
#: rows of _DF's ten that value keeps.
_MOVES = {
    "dropdown": ({"varname": "foreign", "type": "dropdown"}, "1",
                 _DF["foreign"] == 1.0),
    "range": ({"varname": "price", "type": "range"}, (4000.0, 5000.0),
              (_DF["price"] >= 4000.0) & (_DF["price"] <= 5000.0)),
    "slider": ({"varname": "mpg", "type": "slider"}, 22.0,
               _DF["mpg"] >= 22.0),
}


def _graph(name, plots=None, if_expr="", in_expr="", **go):
    opts = {"name": name, "title": name}
    opts.update(go)
    return {"plots": plots or [dict(_SCATTER)], "graph_options": opts,
            "if_expr": if_expr, "in_expr": in_expr}


def _spec(graphs, filters, link="g1 g2"):
    return {"graphs": graphs, "kpis": [],
            "build_options": {
                "layout": "auto", "link": link, "theme": "", "title": "",
                "subtitle": "", "filters": filters,
                "registry": " ".join(g["graph_options"]["name"]
                                     for g in graphs)}}


def _filter(ftype, exclude=()):
    return dict(_MOVES[ftype][0], exclude=list(exclude))


def _served_doc(tmp_path, spec):
    sp, dp = _write_inputs(tmp_path, spec)
    app = os.path.join(str(tmp_path), "app_%d.py" % next(_SEQ))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(sp, dp).build(app)
    with open(app, encoding="utf-8") as fh:
        ns = _load_app(fh.read(), "linked_views_%d" % next(_SEQ))
    doc = Document()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ns["make_document"](doc)
    return doc


def _fire(doc, var, value):
    """Move the widget filtering *var* to *value* and run the one callback
    registered for it: a Select on "value", a slider on "value_throttled"."""
    [w] = [m for cls in (Select, RangeSlider, Slider)
           for m in doc.select({"type": cls})
           if getattr(m, "_dash_var", None) == var]
    old = w.value
    w.value = value
    fired = 0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for attr in ("value", "value_throttled"):
            for cb in w._callbacks.get(attr, []):
                cb(attr, old, value)
                fired += 1
    assert fired == 1, "expected one recompute callback, fired %d" % fired


def _drawn_served(r):
    """Row labels a served renderer draws: its source's ``index`` column
    through its view, an index past the source's end ignored as BokehJS
    ignores it."""
    src = r.data_source
    n = len(next(iter(src.data.values()))) if src.data else 0
    labels = list(src.data.get("index", range(n)))
    flt = r.view.filter
    if isinstance(flt, IndexFilter) and flt.indices is not None:
        return sorted(int(labels[i]) for i in flt.indices if 0 <= i < n)
    if isinstance(flt, BooleanFilter) and flt.booleans is not None:
        return sorted(int(labels[i])
                      for i, b in enumerate(list(flt.booleans)[:n]) if b)
    return sorted(int(x) for x in labels)
