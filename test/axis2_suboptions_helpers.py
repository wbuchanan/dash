"""Helpers of ``test/test_axis2_suboptions.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_axis2_suboptions`` takes
them back by name."""
import itertools
import json
import os
import sys
import tempfile
import warnings
import pandas as pd
import pytest
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from conftest import make_data_json, load_app  # noqa: E402
_FIXTURE = os.path.join(_HERE, "fixtures", "axis2_truth.json")
_SEQ = itertools.count()
_TMP = tempfile.mkdtemp(prefix="dash_axis2_")


def _truth():
    if not os.path.exists(_FIXTURE):
        pytest.fail("test/fixtures/axis2_truth.json is missing: run "
                    "scripts/extract_axis2_truth.do (WP-29 task 10-01)")
    with open(_FIXTURE, encoding="utf-8") as fh:
        return json.load(fh)


def _frame():
    return pd.DataFrame(_truth()["data"])
#: sysuse auto's own labels, passed explicitly (WP-29 A7).
_LABELS = {"mpg": "Mileage (mpg)", "weight": "Weight (lbs.)",
           "price": "Price", "length": "Length (in.)",
           "foreign": "Car origin"}
_VL = {"origin": {"0": "Domestic", "1": "Foreign"}}
_VLN = {"foreign": "origin"}


def _spec(plots, go=None, filt="", formats=None, graphs=None):
    go = dict(go or {})
    go.setdefault("name", "g1")
    gs = graphs or [{"name": go["name"], "graph_options": go,
                     "options": dict(go), "plots": plots,
                     "if_expr": "", "in_expr": ""}]
    return {"graphs": gs, "kpis": [],
            "build_options": {
                "layout": "auto", "link": "", "filter": filt, "theme": "",
                "scheme": "", "session_scheme": "", "title": "",
                "subtitle": "", "registry": " ".join(g["name"] for g in gs),
                "tabs": "", "filter_position": "top", "level": "95",
                "formats": formats or {}}}


def _write(spec, df=None, labels=None):
    tag = next(_SEQ)
    sp = os.path.join(_TMP, "spec_%d.json" % tag)
    dp = os.path.join(_TMP, "data_%d.json" % tag)
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    with open(dp, "w") as fh:
        json.dump(make_data_json(_frame() if df is None else df, _VL, _VLN,
                                 _LABELS if labels is None else labels), fh)
    return tag, sp, dp


def _figures_of(models):
    from bokeh.plotting import figure as _Fig
    out, seen = [], set()
    for root in models:
        for m in root.references():
            if isinstance(m, _Fig) and id(m) not in seen:
                seen.add(id(m))
                out.append(m)
    return sorted(out, key=lambda f: str(getattr(f.title, "text", "") or ""))


def _served_doc(spec, df=None, labels=None):
    """(document, build warnings, session warnings) of the served app."""
    from bokeh.document import Document
    tag, sp, dp = _write(spec, df, labels)
    ap = os.path.join(_TMP, "app_%d.py" % tag)
    with warnings.catch_warnings(record=True) as built:
        warnings.simplefilter("always")
        dr.ServerAppBuilder(sp, dp).build(ap)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mod = load_app(ap, "_axis2_app_%d" % tag, draw=False)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = Document()
        mod.make_document(doc)
    return (doc, [str(w.message) for w in built],
            [str(w.message) for w in caught])


def _draw(mode, spec, df=None, labels=None):
    """(figures, warnings) the mode draws for *spec*."""
    if mode == "saved":
        _tag, sp, dp = _write(spec, df, labels)
        dr._dash_reset_notes()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            figs = dr.DashRenderer(sp, dp)._build_figures()
        return (sorted(figs.values(),
                       key=lambda f: str(getattr(f.title, "text", "") or "")),
                [str(w.message) for w in caught])
    doc, built, session = _served_doc(spec, df, labels)
    return _figures_of(doc.roots), built + session


def _cont(side):
    from bokeh.models import ContinuousAxis
    return [a for a in side if isinstance(a, ContinuousAxis)]


def _y2(fig):
    axes = [a for a in _cont(fig.right) if a.y_range_name == "y2"]
    assert len(axes) == 1, fig.right
    return axes[0]


def _left(fig):
    axes = _cont(fig.left)
    assert len(axes) == 1, fig.left
    return axes[0]


def _bottom(fig):
    axes = _cont(fig.below)
    assert len(axes) == 1, fig.below
    return axes[0]


def _extra(ax):
    """The tick-only positions (ytick()) an axis was given, or None."""
    from bokeh.models import CustomJSTicker
    t = ax.ticker
    if isinstance(t, CustomJSTicker):
        ex = dict(t.args or {}).get("extra")
        return None if ex is None else sorted(float(v) for v in ex)
    return None
