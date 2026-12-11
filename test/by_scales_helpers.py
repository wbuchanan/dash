"""Helpers of ``test/test_by_scales.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_by_scales`` takes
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
from by_panel_probe import panel_label  # noqa: E402
_FIXTURE = os.path.join(_HERE, "fixtures", "by_scales_truth.json")
_SEQ = itertools.count()
_TMP = tempfile.mkdtemp(prefix="dash_by_scales_")
_LABELS = {"mpg": "Mileage (mpg)", "weight": "Weight (lbs.)",
           "price": "Price", "turn": "Turn circle", "rep78": "Repair",
           "foreign": "Car origin", "length": "Length (in.)",
           "y": "y", "t": "t", "g": "g"}


def _truth():
    if not os.path.exists(_FIXTURE):
        pytest.fail("test/fixtures/by_scales_truth.json is missing: run "
                    "scripts/extract_by_scales_truth.do (WP-29 task 10-14)")
    with open(_FIXTURE, encoding="utf-8") as fh:
        return json.load(fh)


def _probe(pid):
    return {p["id"]: p for p in _truth()["probes"]}[pid]


def _frame(which="auto"):
    d = _truth()["data"]
    return pd.DataFrame(d[which])


def _plot(t, y=None, x=None, **opts):
    p = {"type": t, "options": {k: str(v) for k, v in opts.items()}}
    if t in ("histogram", "kdensity"):
        p["var"] = y
    elif t == "rarea":
        p.update({"yvar1": y[0], "yvar2": y[1], "xvar": x})
    else:
        p.update({"yvar": y, "xvar": x})
    return p
SC = [_plot("scatter", "mpg", "weight")]
DUAL_Y = [_plot("scatter", "mpg", "weight"),
          _plot("scatter", "price", "weight", yaxis=2)]
DUAL_X = [_plot("scatter", "mpg", "weight"),
          _plot("scatter", "mpg", "length", xaxis=2)]


def _graph(name, plots, go=None, if_expr=""):
    go = dict(go or {})
    go["name"] = name
    return {"name": name, "graph_options": go, "options": dict(go),
            "plots": plots, "if_expr": if_expr, "in_expr": ""}


def _spec(plots=None, go=None, graphs=None, filt="", link="", tabs="",
          formats=None, if_expr=""):
    gs = graphs or [_graph("g1", plots, go, if_expr)]
    return {"graphs": gs, "kpis": [],
            "build_options": {
                "layout": "auto", "link": link, "filter": filt, "theme": "",
                "scheme": "", "session_scheme": "", "title": "",
                "subtitle": "", "registry": " ".join(g["name"] for g in gs),
                "tabs": tabs, "filter_position": "top", "level": "95",
                "formats": formats or {}}}


def _write(spec, which="auto"):
    tag = next(_SEQ)
    sp = os.path.join(_TMP, "spec_%d.json" % tag)
    dp = os.path.join(_TMP, "data_%d.json" % tag)
    d = _truth()["data"]
    vl = d["auto_value_labels"] if which == "auto" else {}
    vln = d["auto_value_label_names"] if which == "auto" else {}
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    data = make_data_json(_frame(which), vl, vln, _LABELS)
    # A date variable is numeric in Stata; its values arrive as its
    # format writes them, and are no string variable's.
    for v in (spec.get("build_options") or {}).get("formats") or {}:
        for k in ("variableTypeIsString", "variableIsString"):
            if v in data["StataJSON"][k]:
                data["StataJSON"][k][v] = False
    with open(dp, "w") as fh:
        json.dump(data, fh)
    return tag, sp, dp


def _served_doc(spec, which="auto"):
    """(document, build warnings, session warnings) of the served app --
    the one place this file builds one (S13 may adjust it)."""
    from bokeh.document import Document
    tag, sp, dp = _write(spec, which)
    ap = os.path.join(_TMP, "app_%d.py" % tag)
    with warnings.catch_warnings(record=True) as built:
        warnings.simplefilter("always")
        dr.ServerAppBuilder(sp, dp).build(ap)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mod = load_app(ap, "_bsc_app_%d" % tag, draw=False)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = Document()
        mod.make_document(doc)
    return (doc, [str(w.message) for w in built],
            [str(w.message) for w in caught])


def _figs_of(models):
    from bokeh.plotting import figure as _Fig
    out, seen = [], set()
    for root in models:
        for m in root.references():
            if isinstance(m, _Fig) and id(m) not in seen:
                seen.add(id(m))
                out.append(m)
    return out


def _title(f):
    """A panel's label row, else the figure's title.  Flipped (WP-30
    P1.15a): this read the title, which held the panel label; twoway
    keeps title() on every panel and draws the label as a row of its
    own (by_panel_probe.panel_label)."""
    return panel_label(f) or str(getattr(f.title, "text", "") or "")


def _draw(mode, spec, which="auto"):
    """({panel title: figure}, warnings) as the mode draws *spec*."""
    if mode == "saved":
        _tag, sp, dp = _write(spec, which)
        dr._dash_reset_notes()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            figs = list(dr.DashRenderer(sp, dp)._build_figures().values())
        msgs = [str(w.message) for w in caught]
    else:
        doc, built, session = _served_doc(spec, which)
        figs, msgs = _figs_of(doc.roots), built + session
    return figs, msgs


def _panels(figs):
    return sorted(figs, key=_title)


def _major_ticks(ax):
    from bokeh.models import CustomJSTicker, FixedTicker
    t = ax.ticker
    if isinstance(t, CustomJSTicker):
        t = dict(t.args or {}).get("base")
    return sorted(float(v) for v in t.ticks) if isinstance(t, FixedTicker) \
        else None


def _left(f):
    from bokeh.models import ContinuousAxis
    return [a for a in f.left if isinstance(a, ContinuousAxis)][0]


def _bottom(f):
    from bokeh.models import ContinuousAxis
    return [a for a in f.below if isinstance(a, ContinuousAxis)][0]


def _steps(lo, hi, d):
    out, v = [], float(lo)
    while v <= float(hi) + 1e-9:
        out.append(v)
        v += float(d)
    return out
