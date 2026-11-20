"""One shared runner for the saved page's CustomJS, under node (WP-28 S03).

Why state must be carried: the saved page's filter callback
(``dash_render._FILTER_JS``) recomputes every source, boolean filter, Div
and glyph width it is handed from the widgets' CURRENT values every time it
runs -- exactly as BokehJS runs it in a browser, one call per move.  A test
harness that re-encodes the Bokeh models from Python on every call throws
away what the previous call left there, so a SEQUENCE of moves (E2's
"price to [4000,5000], then foreign=1, then price back to its full range")
was unmeasured on the saved page: each call started over from the page's
build-time data.  ``JsSession`` fixes that: ``.run()``/``.run_code()``
write node's ``data``/``booleans``/``text``/``width`` output back into the
Python models by default, so the next call starts from what the last one
left, the way the browser does.

``JsSession(..., commit=False)`` is the dry-run counterpart, for a test
that reuses one source across independent calls and must not let a run's
result leak into the next one (``test_filter_exclude.py``'s
``TestThePrimarySourceFallback``, and the encoding-only shims below).

The ``"__proto__"`` rule: a Bokeh model's data is written into node as
``JSON.parse(<json string>)``, never as a bare object literal.  A column
literally named ``"__proto__"`` written into an object literal sets the
object's prototype instead of adding a key, and the column silently
vanishes; ``JSON.parse`` has no such special case
(``test_saved_filter_layers.py:186-189``; the page's own guard is
``dash_own_col``, ``dash_render.py:14211-14217``).

``NODE`` honours the ``DASH_NODE`` environment variable before falling back
to ``shutil.which("node")``, and ``node()``/``requires_node`` SKIP (never
fail) when neither finds an interpreter -- naming ``DASH_NODE`` in the
skip reason.  Under ``DASH_STRICT=1`` (``make test``, ``make test-dev``)
a skip is a red run: that is deliberate (CLAUDE.md rule 3), not a bug in
this module.

Consumers, by section: S04's ``test_display_format_writer.py`` imports
``run_js`` and ``requires_node``; S05's ``test_histogram_edge_rule.py``
imports ``run_filter_js_block`` and ``NODE`` from here and ``_hist`` from
``test_statistical_helpers``; S12 and S17 use ``JsSession`` and
``mask_parity`` by those names.  ``test_statistical_helpers.py`` keeps
``_NODE`` and ``_run_filter_js_block`` as aliases of this module's
``NODE``/``run_filter_js_block`` so a file written against either spelling
still collects.

While iterating, run only this file: ``python3 -m pytest
test/test_js_runner.py -q`` (CLAUDE.md rule 11); the whole suite runs once,
before a commit, as ``python3 -m pytest test/ -q``.

No gap closes in this module: it is test-only infrastructure for C2, E2,
E3, G6, X1 (sections 04, 05, 11, 12, 17), not a fix in its own right.
WP-29 S12 adds a renderer's ``muted``, a Title's or Div's ``visible`` and
a LegendItem's ``label`` to what a run reads and commits, each key on its
own, so the saved page's stale cue (P0.17) can be measured under node.
"""
import datetime as _dt
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd
import pytest
from bokeh.model import Model
from bokeh.core.properties import value as _bk_value
from bokeh.models import (Arrow, BooleanFilter, BoxAnnotation,
                          ColumnDataSource,
                          Div, FixedTicker, GlyphRenderer, LegendItem, Plot,
                          Range1d, RangeSlider, Select, Slider, Title)

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402

# ---------------------------------------------------------------------------
# node lookup
# ---------------------------------------------------------------------------

def find_node():
    """The interpreter's path: an explicit ``DASH_NODE`` override first (a
    machine without node on PATH, or a pinned build), else PATH, else None."""
    return os.environ.get("DASH_NODE") or shutil.which("node")


#: The interpreter's path, resolved once at import by find_node().
NODE = find_node()


def node():
    """*NODE*, or SKIP (never fail) naming ``DASH_NODE``.

    A skip here is a red run under ``DASH_STRICT=1`` (``make test``,
    ``make test-dev``): CLAUDE.md rule 3 wants a real run over a hidden
    gap, so a missing interpreter must not silently pass.
    """
    if NODE is None:
        pytest.skip("node is not installed; set DASH_NODE to its path "
                    "(a skip is red under DASH_STRICT=1)")
    return NODE


#: For a test CLASS: ``@requires_node`` in place of a hand-written
#: ``skipif``, so every node-dependent class skips (and reads red under
#: strict) the same way.
requires_node = pytest.mark.skipif(
    NODE is None, reason="node is not installed; set DASH_NODE")


# ---------------------------------------------------------------------------
# Encoding: Python/Bokeh values -> JSON node can read back
# ---------------------------------------------------------------------------

def plain(v):
    """*v* as a JSON-safe Python scalar (NaN -> None, a Timestamp -> epoch
    milliseconds, as the saved page's own snapshot does)."""
    if isinstance(v, (float, np.floating)):
        v = float(v)
        return None if math.isnan(v) else v
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.bool_):
        return bool(v)
    if isinstance(v, (pd.Timestamp, np.datetime64)):
        return dr._dash_json_value(v)
    if isinstance(v, _dt.datetime):
        # A second date column reaches a source as datetime objects (a
        # millisecond datetime64 array's tolist(); WP-30 P1.23a).
        return dr._dash_json_value(pd.Timestamp(v))
    return v


def encode(v, models, objs):
    """*v* as JSON; each Bokeh ``Model`` becomes ONE shared stand-in (in
    *models*, keyed by id, with the live object kept in *objs*) referenced
    everywhere it appears as ``{"__ref__": id}`` -- so identity
    (``_srcs.includes(source)`` in the page's own script) is what the page
    has, and a model is never encoded twice."""
    if isinstance(v, Model):
        if v.id not in models:
            models[v.id] = None  # placeholder: breaks self-reference cycles
            objs[v.id] = v
            models[v.id] = stand_in(v, models, objs)
        return {"__ref__": v.id}
    if isinstance(v, dict):
        return {str(k): encode(x, models, objs) for k, x in v.items()}
    if isinstance(v, (list, tuple, np.ndarray, pd.Series)):
        return [encode(x, models, objs) for x in list(v)]
    return plain(v)


def stand_in(m, models, objs):
    """The JSON node sees for model *m*: a source's ``data``, a filter's
    ``booleans``, a Div's ``text``, and whichever of ``value``, ``start``,
    ``end``, ``step``, ``indices``, ``width`` the model has -- the
    superset every write-back rule and every widget kind needs."""
    if isinstance(m, ColumnDataSource):
        # Its string tags too, as BokehJS's model holds them: the page
        # reads a "dash_wsize=" tag after a move (WP-31 H1).
        return {"__type__": "ColumnDataSource",
                "data": {str(c): encode(list(v), models, objs)
                         for c, v in m.data.items()},
                "tags": [t for t in (m.tags or []) if isinstance(t, str)]}
    if isinstance(m, BooleanFilter):
        return {"__type__": "BooleanFilter",
                "booleans": [bool(b) for b in (m.booleans or [])]}
    if isinstance(m, Div):
        return {"__type__": "Div", "text": m.text, "visible": bool(m.visible)}
    if isinstance(m, GlyphRenderer):
        # Its source and glyph too (WP-32): the colour relevel reads the
        # source's colour column and recolours a key's swatch glyph.
        # Its string tags (WP-37 TR-13a): the refit finds an outlined
        # contour key's line renderer by its tag.
        return {"__type__": "GlyphRenderer", "muted": bool(m.muted),
                "visible": bool(m.visible),
                "tags": [t for t in (m.tags or []) if isinstance(t, str)],
                "data_source": encode(m.data_source, models, objs),
                "glyph": encode(m.glyph, models, objs)}
    if isinstance(m, Title):
        return {"__type__": "Title", "visible": bool(m.visible)}
    # WP-31 D10: a by() panel the move hides or shows again; its
    # renderers, which the colour relevel rewrites (WP-32).
    if isinstance(m, Plot):
        return {"__type__": "Plot", "visible": bool(m.visible),
                "renderers": encode(list(m.renderers), models, objs)}
    if isinstance(m, LegendItem):
        return {"__type__": "LegendItem",
                "label": {"value": _label_text(m.label)},
                "renderers": encode(list(m.renderers or []), models, objs)}
    # WP-32: a key's items and a discrete mapper's levels and colours,
    # which the colour relevel writes.
    if type(m).__name__ == "Legend":
        return {"__type__": "Legend",
                "items": encode(list(m.items), models, objs)}
    if type(m).__name__ in ("LinearColorMapper", "LogColorMapper"):
        return {"__type__": "ContinuousColorMapper",
                "low": plain(m.low), "high": plain(m.high),
                "palette": [str(c) for c in (m.palette or [])]}
    # WP-32: a colour key's ticker and labels, which the relevel writes.
    if type(m).__name__ == "ColorBar":
        return {"__type__": "ColorBar",
                "ticker": encode(m.ticker, models, objs),
                "major_label_overrides": {
                    str(k): v for k, v in
                    dict(m.major_label_overrides or {}).items()}}
    # WP-42 CV-3: a key cell's z axis, whose labels and line the relevel
    # writes (its ticker is a FixedTicker of its own).
    if "dash_key_axis" in (getattr(m, "tags", None) or []):
        return {"__type__": "KeyAxis",
                "ticker": encode(m.ticker, models, objs),
                "bounds": [plain(v) for v in (m.bounds if isinstance(
                    m.bounds, (tuple, list)) else ())],
                "major_label_overrides": {
                    str(k): v for k, v in
                    dict(m.major_label_overrides or {}).items()}}
    if type(m).__name__ == "CategoricalColorMapper":
        return {"__type__": "CategoricalColorMapper",
                "factors": [str(f) for f in (m.factors or [])],
                "palette": [str(c) for c in (m.palette or [])]}
    if "fill_color" in m.properties() and "line_color" in m.properties() \
            and isinstance(getattr(m, "fill_color"), str):
        return {"__type__": type(m).__name__, "__glyph__": True,
                "fill_color": m.fill_color,
                "line_color": m.line_color
                if isinstance(m.line_color, str) else None}
    if "line_color" in m.properties() and "fill_color" not in \
            m.properties() and isinstance(getattr(m, "line_color"), str):
        return {"__type__": type(m).__name__, "__glyph__": True,
                "fill_color": None, "line_color": m.line_color}
    # WP-30 P1.3a: a Range1d's Reset extent and a FixedTicker's ticks, the
    # two models the axis re-finish writes (and reads back, below).
    if isinstance(m, Range1d):
        return {"__type__": "Range1d",
                **{p: plain(getattr(m, p))
                   for p in ("start", "end", "reset_start", "reset_end")}}
    # WP-30 P1.20b: the plot region's inner box, whose edges the
    # re-finish writes.
    if isinstance(m, BoxAnnotation):
        return {"__type__": "BoxAnnotation",
                **{p: plain(getattr(m, p))
                   for p in ("left", "right", "bottom", "top")}}
    # WP-30 P1.21b: an unextended reference line's ends, which the
    # re-finish writes.
    if isinstance(m, Arrow):
        return {"__type__": "Arrow",
                **{p: plain(getattr(m, p))
                   for p in ("x_start", "x_end", "y_start", "y_end")}}
    # WP-31 D1b: a far-side or outer axis's minor label, which the
    # re-finish moves along its axis (a Node coordinate is no number and
    # is sent as null, never written back).
    if type(m).__name__ == "Label":
        return {"__type__": "Label",
                **{p: (plain(getattr(m, p))
                       if isinstance(getattr(m, p), (int, float, str))
                       else None)
                   for p in ("x", "y", "text")},
                "visible": bool(m.visible)}
    if isinstance(m, FixedTicker):
        return {"__type__": "FixedTicker",
                "ticks": [plain(v) for v in (m.ticks or [])]}
    # WP-31 B4d: a contour's colour key, whose levels, ticker and labels
    # the refit writes.
    if type(m).__name__ == "ContourColorBar":
        # Its line renderer (WP-37 TR-13a): an outlined key's, whose
        # source the refit sizes to the levels.
        return {"__type__": "ContourColorBar",
                "levels": [plain(v) for v in (m.levels or [])],
                "ticker": encode(m.ticker, models, objs),
                "line_renderer": encode(m.line_renderer, models, objs),
                "major_label_overrides": {
                    str(k): v for k, v in
                    dict(m.major_label_overrides or {}).items()}}
    # D80 batch 2: an axis's labels, which the re-finish writes on an
    # emptied minmax axis (dash_axis_minmax_labels).
    if type(m).__name__ in ("LinearAxis", "LogAxis", "DatetimeAxis"):
        return {"__type__": type(m).__name__, "__axis__": True,
                "major_label_overrides": {
                    str(k): v for k, v in
                    dict(m.major_label_overrides or {}).items()}}
    props = m.properties()
    return {"__type__": type(m).__name__,
            **{p: encode(getattr(m, p), models, objs)
               for p in ("value", "start", "end", "step", "indices", "width")
               if p in props}}


def _label_text(label):
    """A LegendItem label's text: ``.value`` of a ``Value``, ``"value"``
    of a dict, else ``None`` (a field label)."""
    if isinstance(label, dict):
        return label.get("value")
    return getattr(label, "value", None)


# BokehJS runs a CustomJS body as a strict-mode function whose parameters
# are the args' names, then cb_obj and cb_data.  Lifted, unchanged in
# behaviour, from test_saved_filter_layers.py:142-179 (the superset: it
# carries cb_obj, which test_filter_exclude.py's copy did not need).
RUNNER = r"""
"use strict";
const REG = {};
for (const [id, lit] of Object.entries(RAW.models))
    REG[id] = Object.assign({__id__: id}, lit);
const resolve = (x) => {
  if (Array.isArray(x)) return x.map(resolve);
  if (x && typeof x === "object") {
    if ("__ref__" in x) return REG[x.__ref__];
    const o = {};
    for (const [k, v] of Object.entries(x)) o[k] = resolve(v);
    return o;
  }
  return x;
};
for (const o of Object.values(REG)) {
  if (o.__type__ === "ColumnDataSource") {
    o.selected = {indices: []};
    o.change = {emit() {}};
  } else if (o.__type__ === "BooleanFilter") {
    o.change = {emit() {}};
  } else if (o.__type__ === "Range1d") {
    // BokehJS's HasProps.setv assigns each attribute in turn.
    o.change = {emit() {}};
    o.setv = function (attrs) { for (const k of Object.keys(attrs)) this[k] = attrs[k]; };
  } else if (o.__type__ === "FixedTicker") {
    o.change = {emit() {}};
  } else if (o.__type__ === "ContourColorBar") {
    // its ticker is a model of its own, written in place (WP-31 B4d)
    o.ticker = resolve(o.ticker);
  } else if (o.__type__ === "BoxAnnotation" || o.__type__ === "Arrow"
             || o.__type__ === "Label") {
    o.setv = function (attrs) { for (const k of Object.keys(attrs)) this[k] = attrs[k]; };
  }
}
// A model's own references (a renderer's source and glyph, a legend's
// items, a plot's renderers; WP-32) point at the shared stand-ins too.
for (const o of Object.values(REG)) {
  for (const k of Object.keys(o)) {
    if (k === "data" || k === "__id__"
        || (k === "ticker" && o.__type__ === "ContourColorBar")) continue;
    const v = o[k];
    if (v && typeof v === "object") o[k] = resolve(v);
  }
}
const args = resolve(RAW.args);
const names = Object.keys(args);
const cb_obj = RAW.cb_obj ? resolve(RAW.cb_obj) : null;
// WP-31 H1: a callback that throws still reports the state it left (the
// page's error status Div among it), and node exits 1.
let _err = null;
try {
  new Function(...names, "cb_obj", "cb_data", '"use strict";\n' + RAW.code)(
    ...names.map((n) => args[n]), cb_obj, {});
} catch (e) { _err = e; process.exitCode = 1; }
const out = {};
for (const [id, o] of Object.entries(REG)) {
  if (o.__type__ === "ColumnDataSource") out[id] = {data: o.data};
  else if (o.__type__ === "BooleanFilter") out[id] = {booleans: o.booleans};
  else if (o.__type__ === "Range1d")
    out[id] = {range: {start: o.start, end: o.end, reset_start: o.reset_start,
                       reset_end: o.reset_end}};
  else if (o.__type__ === "FixedTicker") out[id] = {ticks: Array.from(o.ticks)};
  else if (o.__type__ === "ContourColorBar") {
    const ov = o.major_label_overrides instanceof Map
      ? Array.from(o.major_label_overrides.entries())
      : Object.entries(o.major_label_overrides || {}).map(([k, v]) => [Number(k), v]);
    out[id] = {colorbar: {levels: Array.from(o.levels), overrides: ov}};
  }
  else if (o.__type__ === "BoxAnnotation")
    out[id] = {box: {left: o.left, right: o.right, bottom: o.bottom, top: o.top}};
  else if (o.__type__ === "Label")
    out[id] = {labelpos: {x: o.x, y: o.y, text: o.text, visible: o.visible}};
  else if (o.__type__ === "Arrow")
    out[id] = {arrow: {x_start: o.x_start, x_end: o.x_end, y_start: o.y_start,
                       y_end: o.y_end}};
  else if (o.__type__ === "Legend")
    out[id] = {legend_items: (o.items || []).map((x) => x.__id__)};
  else if (o.__type__ === "ContinuousColorMapper")
    out[id] = {span: {low: o.low, high: o.high,
                      palette: Array.from(o.palette || [])}};
  else if (o.__type__ === "ColorBar") {
    const ov = o.major_label_overrides instanceof Map
      ? Array.from(o.major_label_overrides.entries())
      : Object.entries(o.major_label_overrides || {}).map(([k, v]) => [Number(k), v]);
    out[id] = {barlabels: ov};
  }
  else if (o.__type__ === "KeyAxis") {
    const ov = o.major_label_overrides instanceof Map
      ? Array.from(o.major_label_overrides.entries())
      : Object.entries(o.major_label_overrides || {}).map(([k, v]) => [Number(k), v]);
    out[id] = {keyaxis: {overrides: ov, bounds: Array.from(o.bounds || [])}};
  }
  else if (o.__type__ === "CategoricalColorMapper")
    out[id] = {mapper: {factors: Array.from(o.factors || []),
                        palette: Array.from(o.palette || [])}};
  else if (o.__axis__) {
    const ov = o.major_label_overrides instanceof Map
      ? Array.from(o.major_label_overrides.entries())
      : Object.entries(o.major_label_overrides || {}).map(([k, v]) => [Number(k), v]);
    out[id] = {axislabels: ov};
  }
  else if (o.__glyph__)
    out[id] = {colors: {fill_color: o.fill_color, line_color: o.line_color}};
  else {
    const e = {};
    for (const k of ["text", "width", "visible", "muted", "label"])
      if (k in o) e[k] = o[k];
    if (o.__type__ === "Plot" && Array.isArray(o.renderers))
      e.renderers = o.renderers.map((x) => x && x.__id__);
    if (Object.keys(e).length) out[id] = e;
  }
}
process.stdout.write(JSON.stringify(out));
if (_err) { process.stderr.write(String((_err && _err.stack) || _err)); }
"""


# ---------------------------------------------------------------------------
# Running raw JavaScript under node
# ---------------------------------------------------------------------------

def run_js(source, *, timeout=120):
    """Run *source* under node; return ``json.loads`` of what it printed
    to stdout.  A non-zero exit is an ``AssertionError`` carrying stderr."""
    with tempfile.NamedTemporaryFile("w", suffix=".cjs", delete=False,
                                     encoding="utf-8") as fh:
        fh.write(source)
        path = fh.name
    try:
        res = subprocess.run([node(), path], capture_output=True, text=True,
                             timeout=timeout)
        assert res.returncode == 0, res.stderr[:3000]
        return json.loads(res.stdout)
    finally:
        os.unlink(path)


# ---------------------------------------------------------------------------
# A session that carries state across moves
# ---------------------------------------------------------------------------

class JsSession:
    """Runs a saved page's CustomJS callbacks under node, carrying state
    across calls the way BokehJS does in a browser: what one callback
    leaves in a ``ColumnDataSource``, ``BooleanFilter``, ``Div`` or width
    is written back into the Python models before the next callback runs.

    *models* is an iterable of Bokeh ``Model``\\ s the session reports on
    through ``.state()`` even before any run reaches them -- typically
    ``r.filter_callbacks`` (each a ``CustomJS`` whose ``args`` reach the
    real sources, widgets, filters and Divs) or a plain list of sources
    and Divs.  Nothing is encoded until a run.
    """

    def __init__(self, models):
        self.models = list(models)
        self.runs = []
        self._seen = {}

    def set(self, widget, value):
        """``widget.value = value``; return the OLD value."""
        old = widget.value
        widget.value = value
        return old

    def run(self, callback, cb_obj=None, *, commit=True):
        """Run one ``CustomJS`` *callback* (its ``.code`` and ``.args``)."""
        assert isinstance(callback.code, str)
        return self.run_code(callback.code, callback.args, cb_obj,
                             commit=commit)

    def run_code(self, code, args, cb_obj=None, *, commit=True,
                 expect_error=False):
        """Run *code* with *args* (and optionally *cb_obj*) under node.

        Encodes ``dict(args)`` from the Python models AS THEY ARE NOW --
        so a chained call starts from what the previous call committed,
        not from the page's build-time data.  When *commit* is true (the
        default), every ``data``/``booleans``/``text``/``width`` node
        returns is written back into the real Python model (``None`` ->
        ``np.nan`` in a source's data, as the page's own snapshot holds
        missing values); with ``commit=False`` the Python models are left
        exactly as they were (a dry run).  Returns node's output, a
        ``{model id: {...}}`` dict, and appends it to ``self.runs``.
        With *expect_error* (WP-31 H1) the callback must throw: node's exit
        is 1 and the state it left before the throw is returned (and
        committed) all the same.
        """
        models, objs = {}, {}
        payload = {"models": models, "args": encode(dict(args), models, objs),
                   "code": code,
                   "cb_obj": encode(cb_obj, models, objs)
                   if cb_obj is not None else None}
        with tempfile.NamedTemporaryFile("w", suffix=".cjs", delete=False,
                                         encoding="utf-8") as fh:
            # Parsed, not written as an object literal: in a literal a
            # "__proto__" key sets the prototype, as it does not in the
            # page, whose data BokehJS parses (module docstring).
            fh.write("const RAW = JSON.parse("
                     + json.dumps(json.dumps(payload)) + ");\n" + RUNNER)
            path = fh.name
        try:
            res = subprocess.run([node(), path], capture_output=True,
                                 text=True, timeout=120)
            if expect_error:
                assert res.returncode == 1 and res.stderr, (
                    res.returncode, res.stderr[:3000])
            else:
                assert res.returncode == 0, res.stderr[:3000]
            out = json.loads(res.stdout)
        finally:
            os.unlink(path)
        if commit:
            for mid, state in out.items():
                m = objs[mid]
                if "data" in state:
                    m.data = {c: [np.nan if v is None else v for v in col]
                              for c, col in state["data"].items()}
                elif "booleans" in state:
                    m.booleans = list(state["booleans"])
                elif "range" in state or "box" in state or "arrow" in state:
                    for k, v in (state.get("range") or state.get("box")
                                 or state.get("arrow")).items():
                        if isinstance(v, (int, float)) \
                                and not isinstance(v, bool):
                            setattr(m, k, float(v))
                elif "labelpos" in state:
                    lp = state["labelpos"]
                    for k in ("x", "y"):
                        v = lp.get(k)
                        if isinstance(v, (int, float)) \
                                and not isinstance(v, bool):
                            setattr(m, k, float(v))
                    if isinstance(lp.get("text"), str):
                        m.text = lp["text"]
                    if isinstance(lp.get("visible"), bool):
                        m.visible = lp["visible"]
                elif "ticks" in state:
                    m.ticks = [float(v) for v in state["ticks"]]
                elif "legend_items" in state:
                    m.items = [objs[i] for i in state["legend_items"]]
                elif "barlabels" in state:
                    new = {float(k): v for k, v in state["barlabels"]}
                    if dict(m.major_label_overrides or {}) != new:
                        m.major_label_overrides = new
                elif "span" in state:
                    pal = state["span"].get("palette")
                    if isinstance(pal, list) and pal \
                            and list(m.palette) != pal:
                        m.palette = list(pal)
                    for k in ("low", "high"):
                        v = state["span"].get(k)
                        if isinstance(v, (int, float)) \
                                and not isinstance(v, bool) \
                                and getattr(m, k) != v:
                            setattr(m, k, float(v))
                elif "keyaxis" in state:
                    ka = state["keyaxis"]
                    new = {float(k): v for k, v in ka["overrides"]}
                    if dict(m.major_label_overrides or {}) != new:
                        m.major_label_overrides = new
                    b = ka.get("bounds") or []
                    if len(b) == 2 and all(isinstance(v, (int, float))
                                           for v in b):
                        m.bounds = (float(b[0]), float(b[1]))
                elif "axislabels" in state:
                    # D80 batch 2: an axis's labels (number positions).
                    new = {float(k): v for k, v in state["axislabels"]
                           if isinstance(k, (int, float))}
                    old = {float(k): v for k, v in dict(
                        m.major_label_overrides or {}).items()
                        if isinstance(k, (int, float))}
                    if old != new:
                        m.major_label_overrides = new
                elif "mapper" in state:
                    m.factors = list(state["mapper"]["factors"])
                    m.palette = list(state["mapper"]["palette"])
                elif "colors" in state:
                    for k, v in state["colors"].items():
                        if isinstance(v, str) and getattr(m, k) != v:
                            setattr(m, k, v)
                elif "colorbar" in state:
                    m.levels = [float(v) for v in state["colorbar"]["levels"]]
                    m.major_label_overrides = {
                        float(k): v for k, v in state["colorbar"]["overrides"]}
                else:
                    # Each key commits on its own (WP-29 S12): a Div
                    # carries text AND visible, a renderer muted AND
                    # visible.
                    if "text" in state and isinstance(state["text"], str):
                        m.text = state["text"]
                    w = state.get("width")
                    if (isinstance(w, (int, float))
                            and not isinstance(w, bool)):
                        m.width = w
                    for k in ("visible", "muted"):
                        if isinstance(state.get(k), bool):
                            setattr(m, k, state[k])
                    lab = state.get("label")
                    if isinstance(lab, dict) and "value" in lab:
                        m.label = _bk_value(lab["value"])
                    rs = state.get("renderers")
                    if isinstance(rs, list) and all(i in objs for i in rs) \
                            and [x.id for x in m.renderers] != rs:
                        m.renderers = [objs[i] for i in rs]
            self._seen.update(objs)
            _fire_area_rings(out, objs)
        self.runs.append(out)
        return out

    def state(self):
        """``{"sources": {id: data}, "booleans": {id: list}, "divs": {id:
        text}, "widths": {id: width}, "muted": {id: bool}, "visible": {id:
        bool}, "labels": {id: text}}`` read from Python NOW, over the
        constructor's models and every model a committed run reached."""
        objs = {m.id: m for m in self.models}
        objs.update(self._seen)
        out = {"sources": {}, "booleans": {}, "divs": {}, "widths": {},
               "muted": {}, "visible": {}, "labels": {}}
        for mid, m in objs.items():
            if isinstance(m, ColumnDataSource):
                out["sources"][mid] = dict(m.data)
            elif isinstance(m, BooleanFilter):
                out["booleans"][mid] = list(m.booleans or [])
            elif isinstance(m, Div):
                out["divs"][mid] = m.text
            elif "width" in m.properties():
                out["widths"][mid] = m.width
            if isinstance(m, GlyphRenderer):
                out["muted"][mid] = bool(m.muted)
            if isinstance(m, (GlyphRenderer, Title, Div)):
                out["visible"][mid] = bool(m.visible)
            if isinstance(m, LegendItem):
                out["labels"][mid] = _label_text(m.label)
        return out

    def rows(self, source):
        """The row count of *source*, as Python holds it now."""
        data = source.data
        return len(next(iter(data.values()))) if data else 0

    def ids(self, source):
        """*source*'s ``_ROW_ID_COLUMN``, as Python holds it now, or
        ``None`` when the column is absent."""
        return source.data.get(dr._ROW_ID_COLUMN)


def _fire_area_rings(out, objs):
    """Run, after a committed run, the area outline ring script
    (``dr._DASH_AREA_RING_JS``, WP-34 PIC-1) hung on the ``data`` change of
    every source the run returned, as BokehJS fires it on each assignment
    of the fill's data in the browser; node runs the callback alone.  The
    script is a pure function of the fill's data, so running it on a
    source the run left unchanged rewrites the same ring.  The other
    ``change:data`` scripts (the arrowheads') need a browser view and are
    left to the browser tests."""
    code = getattr(dr, "_DASH_AREA_RING_JS", None)
    if not code or _RING_RUNNING:
        return
    _RING_RUNNING.append(True)
    try:
        for mid in out:
            m = objs.get(mid)
            if not isinstance(m, ColumnDataSource):
                continue
            for cb in (m.js_property_callbacks or {}).get("change:data", []):
                if getattr(cb, "code", None) == code:
                    JsSession([]).run_code(cb.code, cb.args)
    finally:
        _RING_RUNNING.clear()


#: Set while _fire_area_rings runs: the ring script's own run returns the
#: fill's source too, and assigns only the ring, so it fires nothing.
_RING_RUNNING = []


# ---------------------------------------------------------------------------
# X1: both twins' masks on the same columns
# ---------------------------------------------------------------------------

def mask_parity(df, filter_specs, widget_values, *, raw=False):
    """The saved page's ``dash_filter_mask`` (under node) and the served
    app's ``_dash_frame_filter_mask`` (pandas), run on the same *df*, the
    same *filter_specs* (the list ``filter_specs_json`` carries: one dict
    per widget, passed to both twins UNCHANGED -- any key a later section
    adds, such as S17's ``numeric``/``groups``, reaches both twins as
    given) and the same *widget_values* (one entry per spec: a bare value
    -- dropdown text, slider number, range ``(lo, hi)`` -- or a dict
    ``{"value", "start", "end"}``; a slider or range missing ``start``/
    ``end`` defaults to the column's finite min and max).

    Returns ``(js_mask, pandas_mask)``, each a ``list[bool]`` of
    ``len(df)``.  Never asserts; the caller compares them or records a
    difference.  With ``raw=True`` the JS side's columns are encoded with
    ``plain`` instead of ``dr._dash_json_value``, bypassing the saved
    snapshot's string/number coercion (the default is deliberate: it is
    the saved page's OWN encoding, so the parity reported is the page's).
    """
    to_json = plain if raw else dr._dash_json_value
    orig = {col: [to_json(v) for v in df[col].tolist()] for col in df.columns}

    js_widgets = []
    py_widgets = []
    for spec, wv in zip(filter_specs, widget_values):
        if isinstance(wv, dict):
            value = wv.get("value")
            start = wv.get("start")
            end = wv.get("end")
        else:
            value, start, end = wv, None, None
        varname = spec.get("varname")
        ftype = spec.get("type")
        if ftype in ("slider", "range") and (start is None or end is None):
            arr = (pd.to_numeric(df[varname], errors="coerce")
                  if varname in df.columns else pd.Series([], dtype=float))
            arr = arr[np.isfinite(arr)]
            col_min = float(arr.min()) if len(arr) else 0.0
            col_max = float(arr.max()) if len(arr) else 1.0
            if start is None:
                start = col_min
            if end is None:
                end = col_max
        js_widgets.append({"value": value, "start": start, "end": end})

        sentinel = spec.get("sentinel", "__all__")
        if ftype == "dropdown":
            w = Select(value=value, options=[(value, str(value))])
        elif ftype == "range":
            lo, hi = value
            w = RangeSlider(start=start, end=end, value=(lo, hi), step=1)
        elif ftype == "slider":
            w = Slider(start=start, end=end, value=value, step=1)
        else:
            raise ValueError("unknown filter type %r" % (ftype,))
        w._dash_var = varname
        w._dash_ftype = ftype
        w._dash_sentinel = sentinel
        py_widgets.append(w)

    script = (
        dr._DASH_FILTER_MASK_JS
        + "\nconst orig = " + json.dumps(orig)
        + ";\nconst specs = " + json.dumps(filter_specs)
        + ";\nconst widgets = " + json.dumps(js_widgets)
        + ";\nprocess.stdout.write(JSON.stringify("
        "dash_filter_mask(orig, specs, widgets)));"
    )
    js_mask = run_js(script)
    pandas_mask = dr._dash_frame_filter_mask(df, py_widgets).tolist()
    return js_mask, pandas_mask


# ---------------------------------------------------------------------------
# The histogram/kdensity recount fragment (C2)
# ---------------------------------------------------------------------------

def run_filter_js_block(kind, ac, vals, wts=None):
    """Run the histogram or kdensity branch of dash's REAL ``_FILTER_JS``
    on one aggregate config and the surviving values; return what it puts
    in the source (lifted, unchanged in behaviour, from
    test_statistical_helpers.py:820-856)."""
    js = dr._FILTER_JS
    helpers = js[js.index("function dash_pctl"):
                js.index("// agg_sources is a Bokeh model list")]
    if kind == "histogram":
        lo = js.index("if (ac.type === 'histogram') {")
        hi = js.index("} else if (ac.type === 'kdensity') {")
        block = js[lo + len("if (ac.type === 'histogram') {"):hi]
    else:
        lo = js.index("} else if (ac.type === 'kdensity') {")
        lo += len("} else if (ac.type === 'kdensity') {")
        end = js.index("src.data = { x: xs, y: ys };",
                       js.index("// DASH_KDE_RULE"))
        hi = js.index("src.change.emit();", end)
        block = js[lo:hi + len("src.change.emit();")]
    harness = (
        helpers
        + "\nconst ac = " + json.dumps(ac)
        + ";\nconst vals = " + json.dumps([float(v) for v in vals])
        + ";\nconst wts = " + (json.dumps([float(w) for w in wts])
                               if wts is not None else "null")
        + ";\nconst src = { data: null, change: { emit: () => {} } };"
        + "\nfor (let _i = 0; _i < 1; _i++) {\n" + block + "\n}"
        + "\nprocess.stdout.write(JSON.stringify(src.data));"
    )
    with tempfile.NamedTemporaryFile("w", suffix=".mjs", delete=False) as fh:
        fh.write(harness)
        path = fh.name
    try:
        res = subprocess.run([node(), path], capture_output=True, text=True,
                             timeout=60)
        assert res.returncode == 0, res.stderr[:2000]
        return json.loads(res.stdout)
    finally:
        os.unlink(path)


def fit_helpers_js():
    """The JavaScript a fit branch of ``_FILTER_JS`` needs, run on its own
    (WP-31 F1): the display-format helpers (``dash_stata_value_of``),
    ``dash_own_col`` and ``dash_join_rebuild`` (declared above
    ``dash_pctl``), every helper from ``dash_pctl`` to the "agg_sources"
    comment, and ``ROW_ID``."""
    js = dr._FILTER_JS
    return (dr._DASH_FMT_JS + "\n"
            + js[js.index("function dash_own_col"):js.index("const ROW_ID = ")]
            + js[js.index("function dash_pctl"):
                 js.index("// agg_sources is a Bokeh model list")]
            # WP-31 B4d: the axis finish's natscale, which the contour
            # branch's cut rule calls.
            + js[js.index("function dash_natscale"):
                 js.index("function dash_axis_ticks")]
            + "\nconst ROW_ID = " + json.dumps(dr._ROW_ID_COLUMN) + ";\n")


def _floats(v):
    return "[" + ",".join("NaN" if not math.isfinite(float(e)) else repr(float(e))
                          for e in v) + "]"


def run_fit_js_block(ac, x, y, w=None, *, timed=False, data=None):
    """Run one fit branch of dash's REAL ``_FILTER_JS`` (WP-31 F1) on the
    kept rows *x*, *y* (Stata units) and weights *w*; return ``src.data``
    (with *timed*, ``{"data": src.data, "ms": node's own time}``).  The
    branch runs from its head to the next branch or the
    ``// DASH_FIT_BRANCHES_END`` marker; the head is the earliest of
    ``} else if (ac.type === '<type>') {``, a shared head that names the
    type first (``} else if (ac.type === '<type>' || ...``) and one that
    names it last (``... || ac.type === '<type>') {``; WP-31 F1b).  The
    rows bypass ``dash_fit_rows`` (``run_fit_rows`` runs that alone).
    The harness declares ``_dash_lpci_cache`` as the callback does (WP-31
    F1e), and the layer's columns as the callback reads them,
    ``_ac_data`` and ``_pick``: *data* (``{column: values}``, a missing
    value NaN), or else *x* and *y* under ``ac.xvar`` and ``ac.yvar``
    (WP-31 F1f: mband and mspline read the rows missing y or x)."""
    return run_js(_fit_harness(ac, x, y, w, timed=timed, data=data))


def _fit_block(ac):
    """The source of *ac*'s fit branch in ``_FILTER_JS`` (see
    ``run_fit_js_block``)."""
    js = dr._FILTER_JS
    t = ac["type"]
    heads = ["} else if (ac.type === '%s') {" % t,
             "} else if (ac.type === '%s' || " % t,
             "|| ac.type === '%s') {" % t]
    found = [(p, h) for p, h in ((js.find(h), h) for h in heads) if p != -1]
    assert found, "no branch for %r in _FILTER_JS" % t
    p, h = min(found)
    lo = p + len(h) if h.endswith("{") else js.index("{", p) + 1
    nxt = js.find("} else if (ac.type === '", lo)
    end = js.index("// DASH_FIT_BRANCHES_END", lo)
    return js[lo:nxt if (nxt != -1 and nxt < end) else end]


def _fit_harness(ac, x, y, w=None, *, timed=False, data=None):
    block = _fit_block(ac)
    if data is None:
        data = {ac.get("xvar") or "x": x, ac.get("yvar") or "y": y}
    return (fit_helpers_js()
            + "const ac = " + json.dumps(ac)
            + ";\nconst fx = " + _floats(x)
            + ";\nconst fy = " + _floats(y)
            + ";\nconst fw = " + (_floats(w) if w is not None else "null")
            + ";\nconst _ac_data = {" + ", ".join(
                json.dumps(str(k)) + ": " + _floats(v)
                for k, v in data.items()) + "}"
            + ";\nconst _pick = (c) => c"
            + ";\nconst src = { data: null, change: { emit: () => {} } };"
            + "\nconst _dash_lpci_cache = new Map();"
            + "\nconst _dash_unrefit = {};"
            + "\nconst _t0 = process.hrtime.bigint();"
            + "\nfor (let _i = 0; _i < 1; _i++) {\n" + block + "\n}"
            + "\nconst _ms = Number(process.hrtime.bigint() - _t0) / 1e6;"
            + "\nprocess.stdout.write(JSON.stringify("
            + ("{data: src.data, ms: _ms}" if timed else "src.data")
            + "));")


def run_fit_js_block_roles(ac, x, y, w=None, *, timed=False):
    """Run an lpolyci config's branch (WP-31 F1e) twice in one harness,
    as the callback runs it for the layer's two tagged renderers: with
    ``role`` "line" and then "band", each writing its own source, sharing
    one ``_dash_lpci_cache``.  Returns ``{"line": data, "band": data,
    "cache_size": the cache's entries after both}`` (and ``"ms"``, node's
    time for both, with *timed*)."""
    block = _fit_block(ac)
    harness = (fit_helpers_js()
               + "const _acs = [" + json.dumps(dict(ac, role="line")) + ", "
               + json.dumps(dict(ac, role="band")) + "];"
               + "\nconst fx = " + _floats(x)
               + ";\nconst fy = " + _floats(y)
               + ";\nconst fw = " + (_floats(w) if w is not None else "null")
               + ";\nconst _srcs = [{ data: null, change: { emit: () => {} } },"
               + " { data: null, change: { emit: () => {} } }];"
               + "\nconst _dash_lpci_cache = new Map();"
               + "\nconst _dash_unrefit = {};"
               + "\nconst _t0 = process.hrtime.bigint();"
               + "\nfor (let _i = 0; _i < 2; _i++) {\nconst ac = _acs[_i];"
               + " const src = _srcs[_i];\n" + block + "\n}"
               + "\nconst _ms = Number(process.hrtime.bigint() - _t0) / 1e6;"
               + "\nprocess.stdout.write(JSON.stringify({line: _srcs[0].data,"
               + " band: _srcs[1].data, cache_size: _dash_lpci_cache.size"
               + (", ms: _ms" if timed else "") + "}));")
    return run_js(harness)


def run_fit_rows(ac, data, keep=None):
    """``dash_fit_rows`` of ``_FILTER_JS`` on a ``{column: list}`` *data*
    object (a literal, so NaN stays NaN), each column picked at the row
    positions *keep* (a layer's ``member_ids``) when given."""
    pick = ("(c) => c" if keep is None else
            "(c) => c ? %s.map(i => c[i]) : c" % json.dumps(list(keep)))
    return run_js(fit_helpers_js() + "const d = " + json.dumps(data)
                  + ";\nprocess.stdout.write(JSON.stringify(dash_fit_rows("
                  + json.dumps(ac) + ", d, " + pick + ")));")
