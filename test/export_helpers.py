"""Helpers of ``test/test_export.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_export`` takes
them back by name."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import pytest
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from conftest import render_models  # noqa: E402


def _node():
    node = shutil.which("node")
    if node is None:
        pytest.fail("node is not installed; the shipped JavaScript cannot "
                    "be run (a skip here would hide an untested export)")
    return node


def _run_js(source):
    """Run *source* under node and return what it printed, parsed."""
    with tempfile.NamedTemporaryFile("w", suffix=".mjs", delete=False,
                                     encoding="utf-8") as fh:
        fh.write(source)
        path = fh.name
    try:
        res = subprocess.run([_node(), path], capture_output=True, text=True,
                             timeout=60)
        assert res.returncode == 0, res.stderr[:2000]
        return json.loads(res.stdout)
    finally:
        os.unlink(path)
import warnings  # noqa: E402
import pandas as pd  # noqa: E402
from bokeh.document import Document  # noqa: E402
from bokeh.events import ButtonClick  # noqa: E402
from bokeh.models import RangeSlider, Select  # noqa: E402
from conftest import make_data_json, make_spec, exec_app  # noqa: E402
_NAN = float("nan")
# Days since 1960 for 2020-01-16 .. 2020-01-21 (%td).
_DF = pd.DataFrame({
    "mpg": [22.0, 17.0, _NAN, 30.0, 21.0, 25.0],
    "foreign": [0.0, 1.0, 1.0, 0.0, 1.0, 1.0],
    "make": ["007", "=cmd()", "a,b", "", "x", "say \"hi\""],
    "day": [21930.0, 21931.0, 21932.0, _NAN, 21934.0, 21935.0],
})
_LABELS = {"origin": {"0": "Domestic", "1": "Foreign"}}


def _export_spec(csv=True, filters=True):
    spec = make_spec(
        [{"type": "scatter", "yvar": "mpg", "xvar": "day", "options": {}}],
        filters=([{"varname": "foreign", "type": "dropdown"},
                  {"varname": "mpg", "type": "range"}] if filters else None))
    if filters:
        spec["build_options"]["filter"] = (
            "foreign, type(dropdown) || mpg, type(range)")
    spec["build_options"]["formats"] = {"day": "%td"}
    if csv:
        spec["build_options"]["csv"] = "1"
    return spec


def _export_inputs(tmp_path, spec):
    data = make_data_json(_DF, value_labels=_LABELS,
                          value_label_names={"foreign": "origin"})
    # make is a string variable, as jsonio says so.
    for key in ("variableIsString", "variableTypeIsString"):
        data["StataJSON"][key]["make"] = True
    sp = os.path.join(str(tmp_path), "spec.json")
    dp = os.path.join(str(tmp_path), "data.json")
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump(spec, fh)
    with open(dp, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    return sp, dp


def _saved(tmp_path, spec):
    sp, dp = _export_inputs(tmp_path, spec)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    return r
_ATTACH = "if __name__ != '__main__':\n    make_document(curdoc())"


def _served(tmp_path, spec):
    sp, dp = _export_inputs(tmp_path, spec)
    op = os.path.join(str(tmp_path), "app.py")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(sp, dp).build(op)
        with open(op, encoding="utf-8") as fh:
            src = fh.read()
        assert _ATTACH in src
        ns = {"__name__": "export_app"}
        exec_app(src.replace(_ATTACH, "pass"), op, ns)
        doc = Document()
        ns["make_document"](doc)
    return doc


def _button(root):
    found = list(root.select({"name": "dash_csv_download"}))
    return found[0] if found else None


def _download(code, bindings):
    """Run a download callback's code under node; return the file's text."""
    decl = "".join(f"const {k} = {v};\n" for k, v in bindings.items())
    got = _run_js(
        "const made = [];\n"
        "globalThis.URL.createObjectURL = (b) => { made.push(b); return 'blob:x'; };\n"
        "globalThis.URL.revokeObjectURL = () => {};\n"
        "globalThis.document = {createElement: (t) => ({dispatchEvent: () => {}})};\n"
        "globalThis.MouseEvent = function (t) { this.type = t; };\n"
        "globalThis.setTimeout = () => 0;\n"
        + decl + code
        # Blob.text() drops a byte-order mark; read the bytes as written.
        + "\nconst t = new TextDecoder('utf-8', {ignoreBOM: true})"
          ".decode(await made[0].arrayBuffer());\n"
          "process.stdout.write(JSON.stringify(t));\n")
    assert got.startswith("﻿"), "no byte-order mark"
    return got[1:]


def _saved_file(r, values):
    """The saved page's download, the filter widgets at *values*."""
    btn = _button(r._last_layout_root)
    assert btn is not None, "no Download CSV button in the saved page"
    cb = btn.js_event_callbacks["button_click"][0]
    a = cb.args
    # The callback pairs widgets with filter specs by position.
    specs = json.loads(a["filter_specs_json"])
    widgets = [{"value": values.get(spec["varname"], w.value),
                "start": getattr(w, "start", None),
                "end": getattr(w, "end", None)}
               for spec, w in zip(specs, a["all_widgets"])]
    return _download(cb.code, {
        "orig_source": json.dumps({"data": dict(a["orig_source"].data)}),
        "text_source": json.dumps({"data": dict(a["text_source"].data)}),
        "all_widgets": json.dumps(widgets),
        "filter_specs_json": json.dumps(a["filter_specs_json"]),
        "meta_json": json.dumps(a["meta_json"]),
    })


def _csv_callback(doc):
    """The served button's tags callback: the page-side writer."""
    btn = _button(doc)
    cbs = btn.js_property_callbacks.get("change:tags") if btn else None
    return cbs[0] if cbs else None


def _csv_source(doc):
    cb = _csv_callback(doc)
    return cb.args["src"] if cb is not None else None


def _click(btn):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        btn._trigger_event(ButtonClick(btn))


def _served_file(doc, values):
    """The served page's download, the filter widgets at *values*."""
    for w in list(doc.select({"type": Select})) + list(
            doc.select({"type": RangeSlider})):
        v = getattr(w, "_dash_var", None)
        if v in values:
            w.value = values[v]
    btn = _button(doc)
    _click(btn)
    src = _csv_source(doc)
    assert src is not None and btn.tags, "the click sent no rows"
    cb = _csv_callback(doc)
    return _download(cb.code, {
        "src": json.dumps({"data": dict(src.data)}),
        "meta_json": json.dumps(cb.args["meta_json"]),
    })
