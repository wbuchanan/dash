"""Helpers of ``test/test_by_grid.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_by_grid`` takes
them back by name."""
import copy
import json
import os
import sys
import warnings
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import itertools  # noqa: E402
import tempfile  # noqa: E402
import dash_render as dr  # noqa: E402
from conftest import load_app, render_models  # noqa: E402
import by_text_helpers as tbt  # noqa: E402
from by_panel_probe import panel_label  # noqa: E402
_SEQ = itertools.count()
_TMP = tempfile.mkdtemp(prefix="dash_by_grid_")


def _data():
    """by_text_truth's auto data with twoway's g10 = mod(_n, 10) and
    g3 = mod(_n, 3), as the extractor made them."""
    data = copy.deepcopy(tbt._truth()["data"])
    # WP-33 BY-24: the regenerated fixture's data block is the columnar
    # form dash writes now (dataFormat dash-columns-1); the callers here
    # and in the files that import this one edit rows, so it is given
    # back as the row form ("values", a missing number "null" as the row
    # writer wrote it), which the renderers read too.
    if "columns" in data:
        dr._dash_decode_columns(data)
        cols = data.pop("columns")
        data.pop("dataFormat")
        data["values"] = [
            {v: (c[i] if isinstance(c, list) else
                 ("null" if c[i] != c[i] else float(c[i])))
             for v, c in cols.items()}
            for i in range(data["numberOfRecords"])]
    for i, row in enumerate(data["values"], start=1):
        row["g10"] = float(i % 10)
        row["g3"] = float(i % 3)
    for v in ("g10", "g3"):
        data["variableNames"].append(v)
        data["storageTypes"][v] = "float"
        data["variableIsString"][v] = False
        data["variableLabels"][v] = ""
    data["numberOfVariables"] += 2
    data["variableIndices"] = list(range(1, data["numberOfVariables"] + 1))
    return data


def _many(gos, scheme="s2color"):
    """One spec holding a graph g<i> per graph-options dict of *gos*."""
    graphs = []
    for i, go in enumerate(gos, start=1):
        go = dict(go, name="g%d" % i)
        graphs.append({"name": go["name"], "graph_options": go,
                       "options": dict(go),
                       "plots": [{"type": "scatter", "yvar": "mpg",
                                  "xvar": "weight", "options": {}}],
                       "if_expr": "", "in_expr": ""})
    spec = tbt._spec({}, scheme=scheme)
    spec["graphs"] = graphs
    spec["build_options"]["registry"] = " ".join(g["name"] for g in graphs)
    return spec


def _build(mode, spec):
    """``(roots, notes)`` of *spec* drawn in *mode* over :func:`_data`."""
    tag = next(_SEQ)
    sp = os.path.join(_TMP, "spec_%d.json" % tag)
    dp = os.path.join(_TMP, "data_%d.json" % tag)
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    with open(dp, "w") as fh:
        json.dump(_data(), fh)
    dr._dash_reset_notes()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        if mode == "saved":
            r = dr.DashRenderer(sp, dp)
            render_models(r)
            roots = [r._last_layout_root]
        else:
            from bokeh.document import Document
            ap = os.path.join(_TMP, "app_%d.py" % tag)
            dr.ServerAppBuilder(sp, dp).build(ap)
            mod = load_app(ap, "_bg_app_%d" % tag, draw=False)
            doc = Document()
            mod.make_document(doc)
            roots = list(doc.roots)
    return roots, [str(w.message) for w in caught]


def _grids(roots):
    """Every by() GridPlot under *roots*: a grid holding labelled panels
    (the served dashboard's own grid holds figures too)."""
    from bokeh.models import GridPlot
    out = []
    for root in roots:
        for m in root.references():
            if isinstance(m, GridPlot) and any(
                    type(c[0]).__name__ == "figure" and panel_label(c[0])
                    for c in m.children):
                out.append(m)
    return out
