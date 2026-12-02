"""Helpers of ``test/test_served_filter_move.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_served_filter_move`` takes
them back by name."""
import json
import os
import subprocess
import sys
import tempfile
import warnings
import numpy as np
import pandas as pd
from bokeh.models import ColumnDataSource, Div, GlyphRenderer
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import mode_parity_helpers as tp  # noqa: E402
from filter_exclude_helpers import _node  # noqa: E402
from help_claims_4_helpers import _encode  # noqa: E402
from conftest import drawn_renderers  # noqa: E402
import functools  # noqa: E402,F401
from common_helpers import _div_cards  # noqa: E402,F401
_FIXTURE = os.path.join(_HERE, "fixtures", "kpi_pctile_truth.json")


def _auto():
    """sysuse auto's price, mpg, weight, foreign and rep78, in its order, as
    Stata holds them (the committed fixture test_help_claims_4 reads)."""
    with open(_FIXTURE, encoding="utf-8") as fh:
        cols = json.load(fh)["auto"]
    return pd.DataFrame({k: [np.nan if v is None else float(v) for v in vals]
                         for k, vals in cols.items()})


def _figures(doc):
    """The served document's figures, in layout order."""
    out = []

    def visit(m):
        if isinstance(m, (list, tuple)):
            for x in m:
                visit(x)
            return
        if m is None:
            return
        if type(m).__name__ == "figure":
            out.append(m)
            return
        for attr in ("children", "tabs", "child"):
            k = getattr(m, attr, None)
            if k is not None:
                visit(k)

    for root in doc.roots:
        visit(root)
    return out


def _cards(texts):
    """``{name: shown value}`` of every KPI card among *texts*."""
    out = {}
    for t in texts:
        c = tp._kpi_card(t)
        if c:
            out[c[0]] = c[1]
    return out


_served_cards = functools.partial(_div_cards, _cards)


def _move(doc, kind, want):
    """Fire the one widget of *kind* in *doc*: a Select to the option
    labelled *want*, a slider to the value *want*."""
    (w,) = [x for x in tp._widgets_of(doc) if type(x).__name__ == kind]
    if kind == "Select":
        (raw,) = [v for v, lab in w.options if lab == want]
        tp._fire(w, raw)
    else:
        tp._fire(w, want)


def _drawn_source(fig):
    """The data source a figure's first glyph draws from."""
    return [r.data_source for r in drawn_renderers(fig)
            if isinstance(r, GlyphRenderer)][0]
# BokehJS runs a CustomJS body as a strict-mode function whose parameters
# are the args' names, then cb_obj and cb_data.  Every runner below starts
# from test_help_claims_4's: the args' models replaced by stand-ins
# (_encode), one stand-in per model, so identity is what the page has.
_RUNNER_HEAD = r"""
"use strict";
const REG = {};
for (const [id, lit] of Object.entries(RAW.models))
    REG[id] = Object.assign({}, lit);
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
const run = (cb, cb_obj) => {
  const args = resolve(cb.args);
  const names = Object.keys(args);
  new Function(...names, "cb_obj", "cb_data", '"use strict";\n' + cb.code)(
    ...names.map((n) => args[n]), cb_obj, {});
};
"""


def _run_node(payload, runner):
    """Run *runner* under node with ``RAW`` = *payload*; its JSON output."""
    with tempfile.NamedTemporaryFile("w", suffix=".cjs", delete=False,
                                     encoding="utf-8") as fh:
        fh.write("const RAW = " + json.dumps(payload) + ";\n" + runner)
        path = fh.name
    try:
        res = subprocess.run([_node(), path], capture_output=True, text=True,
                             timeout=300)
    finally:
        os.unlink(path)
    assert res.returncode == 0, (
        "the page's own scripts failed under node:\n" + res.stderr[:1500])
    return json.loads(res.stdout)
# The saved page's scripts, run as BokehJS runs them, with one addition:
# setting a source's ``selected.indices`` to a different value runs the
# js_on_change("indices") callbacks the page attached to that source --
# BokehJS emits the change only when the value differs -- which is how the
# page's filter script, by clearing a selection, runs its brush script.
_SEL_RUNNER = _RUNNER_HEAD + r"""
const same = (a, b) => a.length === b.length && a.every((v, i) => v === b[i]);
for (const [id, o] of Object.entries(REG)) {
  if (o.__type__ === "ColumnDataSource") {
    let ix = [];
    const sel = {};
    Object.defineProperty(sel, "indices", {
      get() { return ix; },
      set(v) {
        const old = ix; ix = v;
        if (same(old, v)) return;
        for (const cb of (RAW.brush[id] || [])) run(cb, sel);
      }});
    o.selected = sel;
    o.change = {emit() {}};
  } else if (o.__type__ === "BooleanFilter") {
    o.change = {emit() {}};
  }
}
const cards = () => Object.values(REG).filter((o) => o.__type__ === "Div")
  .map((o) => o.text);
const out = {};
REG[RAW.brushed].selected.indices = RAW.indices;
out.brushed = cards();
for (const step of RAW.then) {
  if (step === "move") run(RAW.filter, null);
  else REG[RAW.brushed].selected.indices = step;
}
out.after = cards();
out.selected = REG[RAW.brushed].selected.indices;
process.stdout.write(JSON.stringify(out));
"""


def _saved_selection(spec, figure, indices, then, move=None):
    """``(cards once brushed, cards after, selection after)`` on the saved
    page: *indices* of *figure*'s drawn source brushed, then each step of
    *then* -- ``"move"`` runs the filter script with its widget at *move*,
    a list sets the selection."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r, _ = tp._standalone(spec)
    brushed = _drawn_source(list(r.figures.values())[figure])
    models = {}
    payload = {"models": models, "brush": {}, "indices": list(indices),
               "then": then, "filter": None}
    if move is not None:
        (w,), (fcb,) = r.filter_widgets, r.filter_callbacks
        kind, want = move
        w.value = ([v for v, lab in w.options if lab == want][0]
                   if kind == "Select" else want)
        payload["filter"] = {"args": _encode(dict(fcb.args), models),
                             "code": fcb.code}
    payload["brushed"] = _encode(brushed, models)["__ref__"]
    for src in list(r.sources.values()) + [brushed]:
        for lst in (src.selected.js_property_callbacks or {}).values():
            for cb in (lst if isinstance(lst, list) else [lst]):
                sid = _encode(src, models)["__ref__"]
                entry = {"args": _encode(dict(cb.args), models),
                         "code": cb.code}
                if entry not in payload["brush"].setdefault(sid, []):
                    payload["brush"][sid].append(entry)
    assert payload["brush"].get(payload["brushed"]), (
        "the brushed source carries no brush script")
    out = _run_node(payload, _SEL_RUNNER)
    return _cards(out["brushed"]), _cards(out["after"]), out["selected"]
