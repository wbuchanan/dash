"""Helpers of ``test/test_link_groups_brush.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_link_groups_brush`` takes
them back by name."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import numpy as np
import pytest
from bokeh.models import ColumnDataSource, CustomJS, DataTable, IndexFilter
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
from conftest import drawn_renderers  # noqa: E402


def _glyph_renderers(fig):
    return [r for r in drawn_renderers(fig)
            if isinstance(getattr(r, "data_source", None), ColumnDataSource)
            and getattr(r, "glyph", None) is not None]


def _brush_callbacks(r):
    """``{id(source): CustomJS}``: the saved page's selection callback on
    each source."""
    out = {}
    srcs = list(r.sources.values())
    for f in r.figures.values():
        srcs += [x.data_source for x in _glyph_renderers(f)]
    for s in srcs:
        for cbs in (s.selected.js_property_callbacks or {}).values():
            for cb in cbs:
                if isinstance(cb, CustomJS) and "brush_source" in cb.args:
                    out[id(s)] = cb
    return out
_PRELUDE = r"""
const __M = {};
function __src(o) {
  return {__id: o.__id, data: o.data, tags: o.tags || [],
          selected: {indices: o.indices || []},
          get_length() { const k = Object.keys(this.data);
                         return k.length ? this.data[k[0]].length : 0; }};
}
function __build(v) {
  if (v === null || typeof v !== 'object') return v;
  if (Array.isArray(v)) return v.map(__build);
  if (v.__ref__ !== undefined) return __M[v.__ref__];
  const o = {}; for (const k of Object.keys(v)) o[k] = __build(v[k]);
  return o;
}
"""


def _plain(v):
    if isinstance(v, float) and not np.isfinite(v):
        return None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        f = float(v)
        return f if np.isfinite(f) else None
    return v


def _encode(v, models):
    """JSON for a callback's args; each model once, by reference."""
    from bokeh.model import Model
    if isinstance(v, Model):
        if v.id not in models:
            models[v.id] = None
            if isinstance(v, ColumnDataSource):
                models[v.id] = {"kind": "src", "data": {
                    str(c): [_plain(x) for x in list(col)]
                    for c, col in v.data.items()}, "tags": list(v.tags)}
            elif isinstance(v, IndexFilter):
                models[v.id] = {"kind": "obj", "o": {
                    "indices": [int(i) for i in (v.indices or [])],
                    "tags": list(v.tags)}}
            elif isinstance(v, DataTable):
                models[v.id] = {"kind": "obj", "o": {
                    "tags": list(v.tags),
                    "source": _encode(v.source, models),
                    "view": {"filter": _encode(v.view.filter, models)}}}
            elif hasattr(v, "text"):
                models[v.id] = {"kind": "obj", "o": {"text": v.text}}
            else:
                models[v.id] = {"kind": "obj", "o": {}}
        return {"__ref__": v.id}
    if isinstance(v, dict):
        return {str(k): _encode(x, models) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_encode(x, models) for x in v]
    return _plain(v)


def _js_cb(cb, indices, *, state=None, probe=()):
    """Run *cb* (a saved brush ``CustomJS``) under node with ``cb_obj``'s
    indices; *state* seeds ``brush_state.data``.  Returns ``{"cards":
    [text...], "state": brush_state.data, "sel": {model id: indices},
    "flt": {model id: indices}}``."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    models = {}
    args = _encode(dict(cb.args), models)
    lines = [_PRELUDE]
    for mid, m in models.items():
        if m["kind"] == "src":
            lines.append("__M[%s] = __src(%s);" % (
                json.dumps(mid), json.dumps({"__id": mid, "data": m["data"],
                                             "tags": m["tags"]})))
        else:
            lines.append("__M[%s] = {};" % json.dumps(mid))
    for mid, m in models.items():
        if m["kind"] == "obj":
            lines.append("Object.assign(__M[%s], __build(%s));" % (
                json.dumps(mid), json.dumps(m["o"])))
    names = list(args)
    lines.append("const __A = __build(%s);" % json.dumps(args))
    if state is not None:
        lines.append("if (__A.brush_state) __A.brush_state.data = %s;"
                     % json.dumps(state))
    lines.append("const __cb = {indices: %s};" % json.dumps(list(indices)))
    lines.append("(function(%s, cb_obj) {\n%s\n})(%s, __cb);" % (
        ", ".join(names), cb.code,
        ", ".join("__A[%s]" % json.dumps(n) for n in names)))
    lines.append(r"""
const __out = {cards: [], state: null, sel: {}, flt: {}};
for (const d of (__A.kpi_divs || [])) __out.cards.push(d.text);
if (__A.brush_state) __out.state = __A.brush_state.data;
for (const k of Object.keys(__M)) {
  const m = __M[k];
  if (m && m.selected) __out.sel[k] = m.selected.indices;
  if (m && m.indices !== undefined && m.tags) __out.flt[k] = m.indices;
}
process.stdout.write(JSON.stringify(__out));
""")
    with tempfile.NamedTemporaryFile("w", suffix=".cjs", delete=False,
                                     encoding="utf-8") as fh:
        fh.write("\n".join(lines))
        path = fh.name
    try:
        res = subprocess.run([node, path], capture_output=True, text=True,
                             timeout=60)
        assert res.returncode == 0, res.stderr[:3000]
        return json.loads(res.stdout)
    finally:
        os.unlink(path)


def _card_value(text):
    import re
    m = re.search(r'id="kpi_val_k\d"[^>]*>([^<]*)<', text or "")
    return float(m.group(1)) if m else None
