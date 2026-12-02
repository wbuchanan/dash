"""Helpers of ``test/test_date_range.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_date_range`` takes
them back by name."""
import json
import math
import os
import sys
import warnings
import numpy as np
import pandas as pd
from bokeh.document import Document
from bokeh.models import Arrow
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from conftest import make_data_json, exec_app  # noqa: E402
_ATTACH = "if __name__ != '__main__':\n    make_document(curdoc())"
# `display %tdCCYY-NN-DD <n>' (24sep2026): 14977 2001-01-02, 14978
# 2001-01-03, 14979 2001-01-04, 14980 2001-01-05, 2936549 9999-12-31.
_DATES = [14977.0, 14978.0, 14979.0, 14980.0, 2936549.0]
_ISO = ["2001-01-02", "2001-01-03", "2001-01-04", "2001-01-05", "9999-12-31"]
_MS = [978393600000.0, 978480000000.0, 978566400000.0, 978652800000.0,
       253402214400000.0]
# `display %td 2936550' prints 2936550: one day past Stata's last date is no
# date at all (24sep2026).
_PAST = 2936550.0
from conftest import render_models  # noqa: E402


def _iso(ts):
    # Not strftime("%Y"): glibc writes the year 100 as 100, macOS as 0100
    # (GitHub's runner, 15nov2026).
    if pd.isna(ts):
        return None
    ts = pd.Timestamp(ts)
    return f"{ts.year:04d}-{ts.month:02d}-{ts.day:02d}"


def _outside(msgs):
    """The conversion's out-of-range notes among *msgs* -- "N value(s) of a
    %td variable fall outside ...", in its old wording and its new."""
    return [m for m in msgs if "fall outside" in m]


def _spec(plots, formats=None, filters=None, kpis=None, graph_options=None,
          csv=False):
    go = {"name": "g1"}
    go.update(graph_options or {})
    bo = {"layout": "auto", "link": "", "filter": "", "title": "",
          "subtitle": "", "tabs": "", "filter_position": "top",
          "level": "95", "formats": dict(formats or {"date": "%td"}),
          "registry": " ".join(["g1"] + [k["name"] for k in kpis or []])}
    if filters:
        bo["filters"] = list(filters)
    if csv:
        bo["csv"] = "1"
    return {"graphs": [{"plots": plots, "graph_options": go,
                        "if_expr": "", "in_expr": ""}],
            "kpis": list(kpis or []), "build_options": bo}


def _kpi(name, stat, var="date"):
    return {"name": name, "stat": stat, "var": var, "fmt": "", "title": name,
            "subtitle": "", "color": "", "bgcolor": "", "update": "filter",
            "if_expr": "", "in_expr": ""}


def _filter(ftype, var="date"):
    return {"varname": var, "type": ftype, "exclude": [], "label": ""}


def _write(tmp_path, spec, data):
    """*data* is a DataFrame, or a ready data-JSON dict."""
    if isinstance(data, pd.DataFrame):
        data = make_data_json(data)
    sp = os.path.join(str(tmp_path), "spec.json")
    dp = os.path.join(str(tmp_path), "data.json")
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump(spec, fh)
    with open(dp, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    return sp, dp


def _saved(tmp_path, spec, data):
    """(renderer, warnings) from the saved-dashboard renderer, rendered."""
    sp, dp = _write(tmp_path, spec, data)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp, os.path.join(str(tmp_path), "o.html"))
        render_models(r)
    return r, [str(w.message) for w in caught]


def _served(tmp_path, spec, data):
    """(document, warnings) from one session of the generated app."""
    sp, dp = _write(tmp_path, spec, data)
    ap = os.path.join(str(tmp_path), "app.py")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        assert _ATTACH in src
        ns = {"__name__": "date_range_app"}
        exec_app(src.replace(_ATTACH, "pass"), ap, ns)
        doc = Document()
        ns["make_document"](doc)
        # Everything in it must be writable as the page's JSON.
        doc.to_json()
    return doc, [str(w.message) for w in caught]


def _frame(values=_DATES):
    return pd.DataFrame({"date": list(values),
                         "close": [float(i + 1) for i in range(len(values))]})


def _card(text, name):
    import re
    m = re.search(r'id="kpi_val_%s"[^>]*>([^<]*)<' % name, text or "")
    return m.group(1) if m else None
# Twelve dates thirty days apart: `display %tdCCYY-NN-DD 14977' 2001-01-02
# and `14977+330' 2001-11-28 (24sep2026).
_SPREAD = [14977.0 + 30 * i for i in range(12)]
_LO_MS, _HI_MS = 978393600000.0, 978393600000.0 + 330 * 86400000.0
_HALF_GAP = 15 * 86400000.0     # a cap or a bar reaches half a gap past
_RANGE = {"rarea", "rbar", "rspike", "rcap", "rline", "rconnected",
          "rcapsym", "rscatter", "tsrline"}
_PC = {"pcspike", "pcarrow", "pcbarrow", "pcscatter", "pccapsym"}
# WP-29 P0.8 (section 05): every type that reads a date column is here.
# lpoly and lpolyci were left out because they drew nothing on these twelve
# 30-day rows, with the default bandwidth and with any bwidth() read in
# milliseconds; with bwidth(60) read in days (_plot_for) they draw, at the
# dates on the date axis.  Their default bandwidth on these rows is section
# 11's to measure, so this pins only the explicit one (A10).
_COMPUTED = sorted(
    t for t in dr._dash_plot_type_names()
    if t not in ("scatteri", "pci", "pcarrowi", "function"))


def _plot_for(ptype, options=None):
    o = dict(options or {})
    if ptype in ("lpoly", "lpolyci"):
        # WP-29 P0.8 (section 05): sixty days, read in the date's units.
        o.setdefault("bwidth", "60")
    if ptype in ("histogram", "kdensity"):
        return {"type": ptype, "var": "date", "options": o}
    if ptype in _RANGE:
        return {"type": ptype, "yvar1": "lo", "yvar2": "hi", "xvar": "date",
                "options": o}
    if ptype in dr._DASH_CONTOUR_TYPES:
        # WP-31 B4b: z y x, the date on x.
        return {"type": ptype, "zvar": "hi", "yvar": "lo", "xvar": "date",
                "options": o}
    if ptype in dr._DASH_RANGEPT_TYPES:
        # WP-31 B1: the range and its marker (y3).
        return {"type": ptype, "yvar1": "lo", "yvar2": "hi", "yvar": "hi",
                "xvar": "date", "options": o}
    if ptype in _PC:
        return {"type": ptype, "y1var": "lo", "x1var": "date", "y2var": "hi",
                "x2var": "date", "options": o}
    return {"type": ptype, "yvar": "lo", "xvar": "date", "options": o}


def _bounds_for(ptype):
    """The x extent a lone *ptype* layer over ``_spread_frame``'s dates may
    reach: epoch ms on its date axis, or -- for a type twoway labels with
    the date's numbers (WP-44 AX-18) -- Stata's days on a numeric axis."""
    # Flipped (WP-44 AX-18): epoch ms for lfit, kdensity and the like was
    # wrong because twoway labels their lone axis with the date's numbers,
    # so their layers are drawn at Stata's day numbers.
    if ptype in dr._DASH_NUMBER_FIRST_TYPES:
        return tuple(dr._dash_unix_ms_to_unit(v, "d") for v in (
            _LO_MS - _HALF_GAP, _HI_MS + _HALF_GAP))
    return (_LO_MS - _HALF_GAP, _HI_MS + _HALF_GAP)


def _spread_frame(hole=False):
    vals = list(_SPREAD)
    if hole:
        vals[3] = math.nan
    return pd.DataFrame({"date": vals,
                         "lo": [float(i) for i in range(12)],
                         "hi": [float(i) + 2.0 for i in range(12)]})


def _x_extents(fig):
    """(glyph, attribute, lowest, highest) of every x each renderer draws,
    read as the page reads it: a date in epoch milliseconds."""
    out = []
    for r in fig.renderers:
        g = getattr(r, "glyph", None)
        if g is None:
            # A contour renderer draws through its children; its extent
            # rides on the layer's invisible corner scatter (WP-31 B4b).
            continue
        data = r.data_source.data
        for attr in ("x", "left", "right", "x0", "x1"):
            if attr not in g.properties():
                continue
            spec = getattr(g, attr)
            field = (spec if isinstance(spec, str)
                     else getattr(spec, "field", None) if not isinstance(
                         spec, dict) else spec.get("field"))
            if not field or field not in data:
                continue
            col = data[field]
            vals = (pd.to_datetime(pd.Series(list(col))) if not isinstance(
                col, np.ndarray) and len(col) and hasattr(col[0], "year")
                else col)
            ms = dr._dash_float_values(vals)
            ms = ms[~np.isnan(ms)]
            if ms.size:
                out.append((type(g).__name__, attr, float(ms.min()),
                            float(ms.max())))
    for a in fig.center:
        if isinstance(a, Arrow):
            # ONE annotation over the shaft's source (BUGS.md, 24sep2026):
            # its x ends are columns, read as the page reads them.
            ends = []
            for spec in (a.x_start, a.x_end):
                f = getattr(spec, "field", None)
                col = (list(a.source.data[f]) if f else [spec])
                vals = (pd.to_datetime(pd.Series(col)) if len(col)
                        and hasattr(col[0], "year") else pd.Series(col))
                ms = dr._dash_float_values(vals)
                ends.extend(ms[~np.isnan(ms)].tolist())
            if ends:
                out.append(("Arrow", "x", float(min(ends)),
                            float(max(ends))))
    return out
