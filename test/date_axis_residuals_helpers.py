"""Helpers of ``test/test_date_axis_residuals.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_date_axis_residuals`` takes
them back by name."""
import base64
import gzip
import hashlib
import json
import os
import sys
import warnings
import numpy as np
import pandas as pd
from bokeh.document import Document
from bokeh.embed import json_item
from bokeh.models import ColorBar, FixedTicker, Legend, RangeSlider
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
import colour_bins as cb  # noqa: E402
from conftest import exec_app  # noqa: E402
from date_range_helpers import _ATTACH, _saved, _spec, _filter, _write
# sp500's first and last dates, so twoway's sp500 key texts apply.
_KEY_DATES = [14977.0 + 33 * i for i in range(11)] + [15340.0]
_KEY = pd.DataFrame({"date": _KEY_DATES,
                     "lo": [float(i) for i in range(12)],
                     "hi": [float(i) for i in range(12)]})
_PRICE_V = [3291, 4099, 4749, 5079, 5788, 6295, 7827, 8814, 9735, 11385,
            13466, 15906]
_PRICE = pd.DataFrame({"price": [float(v) for v in _PRICE_V],
                       "lo": [float(i) for i in range(12)],
                       "hi": [float(i) for i in range(12)]})


def _served(tmp_path, spec, data):
    """(document, warnings) from one session of the generated app.  The
    app is generated and imported outside the warning capture; only the
    session's own build is captured."""
    sp, dp = _write(tmp_path, spec, data)
    ap = os.path.join(str(tmp_path), "app.py")
    dr.ServerAppBuilder(sp, dp).build(ap)
    with open(ap, encoding="utf-8") as fh:
        src = fh.read()
    assert _ATTACH in src
    ns = {"__name__": "date_axis_residuals_app"}
    exec_app(src.replace(_ATTACH, "pass"), ap, ns)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = Document()
        ns["make_document"](doc)
    doc.to_json()
    return doc, [str(w.message) for w in caught]


def _sc(var, **opts):
    o = {"colorvar": var}
    o.update(opts)
    return {"type": "scatter", "yvar": "lo", "xvar": "hi", "options": o}


def _build(tmp_path, mode, plots, data, formats=None, go=None,
           filters=None):
    """(root, warnings, renderer-or-document) in *mode*."""
    spec = _spec(plots, formats=formats or {"date": "%td"},
                 graph_options=go, filters=filters)
    if mode == "saved":
        r, w = _saved(tmp_path, spec, data)
        return r._last_layout_root, w, r
    doc, w = _served(tmp_path, spec, data)
    return doc, w, doc


def _bar(root):
    """(ticks, {tick: text}) of the one colour key's axis.

    Flipped (WP-42 CV-3): dash's colour key was a Legend or ColorBar;
    twoway draws swatches beside a z axis (CV-3): the key cell's z axis,
    at the positions the bar had."""
    bars = [c._dash_key_axis for c in cb.axis_key_cells(root)]
    assert len(bars) == 1, bars
    b = bars[0]
    if not isinstance(b.ticker, FixedTicker):
        return b.ticker, None
    return list(b.ticker.ticks), dict(b.major_label_overrides)


def _bar_texts(root):
    ticks, ov = _bar(root)
    assert isinstance(ticks, list), ticks
    return [ov.get(t) for t in ticks]


def _znotes(warns, what="zlabel"):
    return [w for w in warns if what in w]


def _gunzip(v):
    """A gzipped base64 array buffer as its raw bytes' hex: the gzip header's
    XFL byte follows the zlib build, not the model (WP-30 S58: Stata's Python
    writes 02 where the development one writes 00)."""
    if isinstance(v, str) and v.startswith("H4sI"):
        return gzip.decompress(base64.b64decode(v)).hex()
    return v


def _digest(model):
    """sha256 of *model*'s page JSON with every id removed and every gzipped
    buffer decompressed.  WP-31 H2x: an id held as a value (the composite
    export's model ids) is masked too, since ids follow Bokeh's own count
    of the models it builds, which differs between Bokeh releases."""
    ids = set()

    def collect(o):
        if isinstance(o, dict):
            if isinstance(o.get("id"), str):
                ids.add(o["id"])
            for v in o.values():
                collect(v)
        elif isinstance(o, (list, tuple)):
            for v in o:
                collect(v)

    def strip(o):
        if isinstance(o, dict):
            return {k: strip(v) for k, v in o.items() if k != "id"}
        # A map's entries are tuples (P1.3a's range callbacks hold ids).
        if isinstance(o, (list, tuple)):
            return [strip(v) for v in o]
        if isinstance(o, str) and o in ids:
            return "<id>"
        return _gunzip(o)
    item = json_item(model)
    collect(item["doc"]["roots"])
    doc = strip(item["doc"]["roots"])
    return hashlib.sha256(
        json.dumps(doc, sort_keys=True).encode("utf-8")).hexdigest()
import default_axes_helpers as tda  # noqa: E402
_DA_I = np.arange(12)
_DA = pd.DataFrame({"date": 14977.0 + 30 * _DA_I,
                    "d2": 14977.0 + 30 * _DA_I + 30,
                    "m": 492.0 + _DA_I, "yr": 1990.0 + _DA_I,
                    "close": 1200.0 + 10 * _DA_I,
                    "volume": 5000.0 + 100 * _DA_I,
                    "obs": 1.0 + _DA_I, "g": (_DA_I % 2).astype(float)})
_DA_FMT = {"date": "%td", "d2": "%td", "m": "%tm", "yr": "%ty"}
_DA_MOVE = (1200.0, 1266.0)          # the close slider's lower 60%
_DA_SEQ = iter(range(10 ** 6))


def _L(t, y=None, x=None, **o):
    p = {"type": t, "options": dict(o)}
    if y is not None:
        p["yvar"] = y
    if x is not None:
        p["xvar"] = x
    return p


def _si(*rows, **o):
    return {"type": "scatteri", "values": [list(map(float, r)) for r in rows],
            "options": dict(o)}


def _da_fig(tmp_path, mode, plots, go=None, move=False, by=False):
    """``(fig or [panels], warnings, renderer-or-document)`` of one build;
    *move* sets the close range slider to its lower 60% first."""
    sub = tmp_path / ("da%d" % next(_DA_SEQ))
    sub.mkdir()
    spec = _spec(plots, formats=_DA_FMT, graph_options=go,
                 filters=[_filter("range", "close")] if move else None)
    if mode == "saved":
        r, w = _saved(sub, spec, _DA)
        if move:
            figs = tda._move_saved(r, "RangeSlider", _DA_MOVE)
        else:
            figs = list(r.figures.values())
        return (figs if by else figs[0]), w, r
    doc, w = _served(sub, spec, _DA)
    if move:
        figs = tda._move_served(doc, "RangeSlider", _DA_MOVE)
    else:
        figs = tb_panels(doc)
    return (figs if by else figs[0]), w, doc


def tb_panels(doc):
    import by_scales_helpers as tb
    return tb._panels(tb._figs_of(doc.roots))


def _da_axis(fig, side, name="default"):
    attr = ("x" if side in ("below", "above") else "y") + "_range_name"
    return [a for a in getattr(fig, side) if hasattr(a, "formatter")
            and getattr(a, attr, "default") == name][0]
