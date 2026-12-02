"""Helpers of ``test/test_filter_widget_data.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_filter_widget_data`` takes
them back by name."""
import json
import os
import subprocess
import sys
import tempfile
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)
from filter_exclude_helpers import _encode, _node  # noqa: E402
# BokehJS runs a CustomJS body as a strict-mode function whose parameters are
# the args' names, then cb_obj and cb_data; this runs it under node and
# returns every Div's text as the code left it.
_RUNNER = r"""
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
for (const o of Object.values(REG)) {
  if (o.__type__ === "ColumnDataSource") {
    o.selected = {indices: []};
    o.change = {emit() {}};
  } else if (o.__type__ === "BooleanFilter") {
    o.change = {emit() {}};
  }
}
const args = resolve(RAW.args);
const names = Object.keys(args);
new Function(...names, "cb_obj", "cb_data", '"use strict";\n' + RAW.code)(
  ...names.map((n) => args[n]), null, {});
const out = {};
for (const [id, o] of Object.entries(REG))
  if (o.__type__ === "Div") out[id] = o.text;
process.stdout.write(JSON.stringify(out));
"""


def _div_texts_after(args, code):
    models = {}
    payload = {"models": models, "args": _encode(dict(args), models),
               "code": code}
    with tempfile.NamedTemporaryFile("w", suffix=".cjs", delete=False,
                                     encoding="utf-8") as fh:
        fh.write("const RAW = " + json.dumps(payload) + ";\n" + _RUNNER)
        path = fh.name
    try:
        res = subprocess.run([_node(), path], capture_output=True,
                             text=True, timeout=120)
        assert res.returncode == 0, res.stderr[:2000]
        return json.loads(res.stdout)
    finally:
        os.unlink(path)
