"""Helpers of ``test/test_axis_label_grammar.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_axis_label_grammar`` takes
them back by name."""
import itertools
import json
import os
import sys
import warnings
import numpy as np
import pandas as pd
import pytest
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))
import dash_render as dr  # noqa: E402
from conftest import make_data_json, load_app  # noqa: E402
_MODES = ("saved", "served")
_SEQ = itertools.count()
_FIXTURE = os.path.join(_HERE, "fixtures", "axis_truth.json")


@pytest.fixture(scope="module")
def truth():
    with open(_FIXTURE, encoding="utf-8") as fh:
        d = json.load(fh)
    probes = d.get("probes", {})
    if not any(p.get("group") == "b1_label" for p in probes.values()) \
            or "e3_tm_axis_lab" not in probes:
        pytest.fail("axis_truth.json lacks group b1_label / e3_tm_axis_lab: "
                    "task 14-03 must land first")
    return d


def _rep_frame():
    """rep78-like codes 0-6; labels Poor..Excellent on 1-5 (set alrep)."""
    n = 7
    df = pd.DataFrame({"rep78": np.arange(n, dtype=float),
                       "mpg": np.linspace(12, 41, n),
                       "weight": np.linspace(1760, 4840, n),
                       "foreign": np.array([0, 1, 0, 1, 0, 1, 0], float)})
    vl = {"alrep": {"1": "Poor", "2": "Fair", "3": "Average", "4": "Good",
                    "5": "Excellent"},
          "origin": {"0": "Domestic", "1": "Foreign"}}
    names = {"rep78": "alrep", "foreign": "origin"}
    return df, vl, names


def _spec(plots, go, formats=None):
    g = dict(go, name="g1", title='"t"')
    return {"graphs": [{"plots": plots, "graph_options": g,
                        "if_expr": "", "in_expr": ""}],
            "kpis": [],
            "build_options": {"layout": "auto", "link": "", "filter": "",
                              "theme": "", "scheme": "", "session_scheme": "",
                              "title": "", "subtitle": "", "registry": "g1",
                              "tabs": "", "filter_position": "top",
                              "csv": "0", "level": "95",
                              "formats": dict(formats or {}), "limits": {}}}


def _figures(mode, tmp_path, df, plots, go, formats=None, value_labels=None,
             label_names=None, record=None):
    """The figures one mode draws; warnings go to *record* when given."""
    from bokeh.document import Document
    from bokeh.plotting import figure as _fig_cls
    tag = next(_SEQ)
    sp = tmp_path / ("spec_%d.json" % tag)
    dp = tmp_path / ("data_%d.json" % tag)
    sp.write_text(json.dumps(_spec(plots, go, formats)), encoding="utf-8")
    dp.write_text(json.dumps(make_data_json(df, value_labels, label_names)),
                  encoding="utf-8")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        if mode == "saved":
            r = dr.DashRenderer(str(sp), str(dp))
            figs = r._build_figures()
            out = [figs[k] for k in sorted(figs)]
        else:
            ap = str(tmp_path / ("app_%d.py" % tag))
            dr.ServerAppBuilder(str(sp), str(dp)).build(ap)
            mod = load_app(ap, "_alg_app_%d" % tag, draw=False)
            doc = Document()
            mod.make_document(doc)
            seen, out = set(), []
            for root in doc.roots:
                for m in root.references():
                    if isinstance(m, _fig_cls) and m.id not in seen:
                        seen.add(m.id)
                        out.append(m)
            out.sort(key=lambda f: str(f.title.text if f.title else ""))
    # The generated app runs make_document once at import and once here, so
    # a served warning is recorded twice; each is counted once (set).
    if record is not None:
        record.extend(str(w.message) for w in caught)
    return out


def _sc(y="mpg", x="weight", **o):
    return {"type": "scatter", "yvar": y, "xvar": x, "options": o}


def _xaxis(fig):
    return [a for a in fig.xaxis
            if getattr(a, "x_range_name", "default") == "default"][0]


def _ticks(ax):
    return [float(t) for t in getattr(ax.ticker, "ticks", [])]


def _yaxis(fig):
    return [a for a in fig.yaxis
            if getattr(a, "y_range_name", "default") == "default"][0]
