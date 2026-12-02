"""Helpers of ``test/test_filter_exclude.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_filter_exclude`` takes
them back by name."""
import json
import math
import os
import sys
import warnings
import numpy as np
from bokeh.model import Model
from bokeh.models import (BooleanFilter, ColumnDataSource, Div, GlyphRenderer,
                          RangeSlider, Select, Slider)
from bokeh.plotting import figure
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
import js_runner  # noqa: E402
from adversarial_matrix_helpers import _DF, _SCATTER, _load_app, _write_inputs
_FIGURE = type(figure())
#: The value each filter type is moved to, and the rows of _DF's ten it keeps
#: (five each): foreign == 1; 4000 <= price <= 5000; mpg >= 22.
_MOVES = {
    "dropdown": ({"varname": "foreign", "type": "dropdown"}, 1.0),
    "range": ({"varname": "price", "type": "range"}, (4000.0, 5000.0)),
    "slider": ({"varname": "mpg", "type": "slider"}, 22.0),
}
from conftest import render_models  # noqa: E402
from conftest import drawn_renderers  # noqa: E402
import functools  # noqa: E402,F401


def _graph(name, if_expr="", **go):
    opts = {"name": name, "title": name}
    opts.update(go)
    return {"plots": [dict(_SCATTER)], "graph_options": opts,
            "if_expr": if_expr, "in_expr": ""}


def _spec(graphs, ftype, exclude, link=""):
    filt = dict(_MOVES[ftype][0], exclude=list(exclude))
    return {"graphs": graphs, "kpis": [],
            "build_options": {
                "layout": "auto", "link": link, "theme": "", "title": "",
                "subtitle": "", "filters": [filt],
                "registry": " ".join(g["graph_options"]["name"]
                                     for g in graphs)}}
#: A thin alias (test/js_runner.py, WP-28 S03): ``test_filter_widget_data.py``
#: imports ``_node`` directly by this name.
_node = js_runner.node


def _plain(v):
    if isinstance(v, (float, np.floating)):
        v = float(v)
        return None if math.isnan(v) else v
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.bool_):
        return bool(v)
    return v


def _encode(v, models):
    """*v* as JSON, each Bokeh model replaced by a reference to ONE stand-in,
    so identity -- ``_srcs.includes(source)`` -- is what the page has."""
    if isinstance(v, Model):
        if v.id not in models:
            models[v.id] = None
            models[v.id] = _stand_in(v, models)
        return {"__ref__": v.id}
    if isinstance(v, dict):
        return {str(k): _encode(x, models) for k, x in v.items()}
    if isinstance(v, (list, tuple, np.ndarray)):
        return [_encode(x, models) for x in list(v)]
    return _plain(v)


def _stand_in_with(encode, m, models):
    """What stands in for model *m*, its values put through *encode*."""
    if isinstance(m, ColumnDataSource):
        return {"__type__": "ColumnDataSource",
                "data": {str(c): encode(list(v), models)
                         for c, v in m.data.items()}}
    if isinstance(m, BooleanFilter):
        return {"__type__": "BooleanFilter",
                "booleans": [bool(b) for b in (m.booleans or [])]}
    if isinstance(m, Div):
        return {"__type__": "Div", "text": m.text}
    props = m.properties()
    return {"__type__": type(m).__name__,
            **{p: encode(getattr(m, p), models)
               for p in ("value", "start", "end", "step") if p in props}}


_stand_in = functools.partial(_stand_in_with, _encode)


def _run_callback(args, code):
    """Run *code* with *args* under node; ``{model id: {"rows", "ids"}}``
    for every ColumnDataSource the args reach, as the code left it.  A dry
    run (test/js_runner.py, WP-28 S03): nothing is written back into the
    Python models, as ``TestThePrimarySourceFallback`` requires."""
    out = js_runner.JsSession([]).run_code(code, args, commit=False)
    result = {}
    for mid, state in out.items():
        if "data" not in state:
            continue
        cols = list(state["data"].keys())
        rows = len(state["data"][cols[0]]) if cols else 0
        result[mid] = {"rows": rows,
                       "ids": state["data"].get(dr._ROW_ID_COLUMN)}
    return result


def _renderer_source(fig):
    [r] = [r for r in drawn_renderers(fig) if isinstance(r, GlyphRenderer)]
    assert not isinstance(getattr(r.view, "filter", None), BooleanFilter), (
        "these cases draw no view; count the view's rows before using one")
    return r.data_source


def _rows(src):
    return len(next(iter(src.data.values()))) if src.data else 0


def _key(fig):
    """A figure's key: its title, then its by() panel label when it has
    one.  Flipped (WP-30 P1.15a): the key was the title "g1 — 0", which held
    the label; twoway keeps the title and draws the label as its own row."""
    from by_panel_probe import panel_label
    lab = panel_label(fig)
    return "%s %s" % (fig.title.text, lab) if lab else fig.title.text


def _saved(tmp_path, spec, value):
    """``(before, after, renderer, callback output)``: rows per figure title
    before the move and after the page's own callback ran."""
    sp, dp = _write_inputs(tmp_path, spec)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    [w] = r.filter_widgets
    [cb] = r.filter_callbacks
    assert cb.code == dr._FILTER_JS
    w.value = value
    out = _run_callback(cb.args, cb.code)
    before, after = {}, {}
    for fig in r.figures.values():
        src = _renderer_source(fig)
        before[_key(fig)] = _rows(src)
        after[_key(fig)] = (out[src.id]["rows"] if src.id in out
                                 else _rows(src))
    return dict(sorted(before.items())), dict(sorted(after.items())), r, out


def _served_rows(doc):
    return dict(sorted((_key(f), _rows(_renderer_source(f)))
                       for f in doc.select({"type": _FIGURE})))


def _script_args(source, graph_sources, excluded):
    """Args for the page's script over a four-row frame, a foreign dropdown
    set to 1 (rows 1 and 3)."""
    frame = {"foreign": [0.0, 1.0, 0.0, 1.0], "mpg": [20.0, 30.0, 22.0, 28.0],
             dr._ROW_ID_COLUMN: [0, 1, 2, 3]}
    w = Select(value=1.0, options=[("__all__", "All"), (0.0, "0"), (1.0, "1")])
    return {
        "source": source,
        "orig_source": ColumnDataSource(dict(frame)),
        "all_widgets": [w],
        "filter_specs_json": json.dumps([{"varname": "foreign",
                                          "type": "dropdown",
                                          "sentinel": "__all__",
                                          "numeric": True,
                                          "groups": [[0.0], [1.0]]}]),
        "kpi_config_json": "[]", "kpi_divs": [], "agg_sources": [],
        "agg_configs_json": "[]", "view_filters": [],
        "all_graph_sources": list(graph_sources),
        "all_graph_sources_orig": [ColumnDataSource(dict(s.data))
                                   for s in graph_sources],
        "excluded_sources": list(excluded),
    }
