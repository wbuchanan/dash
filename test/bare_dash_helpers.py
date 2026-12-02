"""Helpers of ``test/test_bare_dash.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_bare_dash`` takes
them back by name."""
import json
import os
import sys
import warnings
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import dash_render as dr  # noqa: E402
from conftest import exec_app, make_data_json, make_spec  # noqa: E402
_CURDOC_ATTACH = "if __name__ != '__main__':\n    make_document(curdoc())"


def _figures(tmp_path, mode, title=""):
    """The figures one mode draws for a graph with no plot."""
    from bokeh.document import Document
    from bokeh.plotting import figure as _fig_type
    spec = make_spec([])
    if title:
        spec["graphs"][0]["graph_options"]["title"] = title
    sp, dp, ap = (str(tmp_path / n) for n in ("spec.json", "data.json",
                                              "app.py"))
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump(spec, fh)
    with open(dp, "w", encoding="utf-8") as fh:
        json.dump(make_data_json(pd.DataFrame({"x": [1.0, 2.0]})), fh)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if mode == "saved":
            r = dr.DashRenderer(sp, dp)
            r.render()
            return list(r.figures.values())
        dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        assert _CURDOC_ATTACH in src
        ns = {"__name__": "dash_bare_app"}
        doc = Document()
        exec_app(src.replace(_CURDOC_ATTACH, "pass"), "dash_bare_app.py", ns)
        ns["make_document"](doc)
        return list(doc.select({"type": _fig_type}))
