"""Helpers of ``test/test_sizing.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_sizing`` takes
them back by name."""
import itertools
import json
import os
import re
import sys
import warnings
from pathlib import Path
import pandas as pd
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))
import dash_render as dr  # noqa: E402
from conftest import make_data_json, load_app  # noqa: E402
_MODES = ("saved", "served")
_SEQ = itertools.count()
_DF = pd.DataFrame({
    "mpg": [22.0, 17.0, 25.0, 30.0, 21.0, 19.0, 14.0, 28.0],
    "weight": [2930.0, 3350.0, 2200.0, 1800.0, 3000.0, 3100.0, 4080.0,
               2010.0],
    "price": [4099.0, 4749.0, 3799.0, 4816.0, 5788.0, 4453.0, 5189.0,
              10372.0],
})


def _spec(plots, go):
    g = {"name": "g1", "title": '"T"'}
    g.update(go or {})
    b = {"layout": "auto", "link": "", "filter": "", "theme": "",
         "scheme": "s2color", "session_scheme": "", "title": "",
         "subtitle": "", "registry": "g1", "tabs": "",
         "filter_position": "top", "csv": "0", "level": "95",
         "formats": {}, "limits": {}}
    return {"graphs": [{"plots": plots, "graph_options": g,
                        "if_expr": "", "in_expr": ""}],
            "kpis": [], "build_options": b}


def _sc(**o):
    return {"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": o}


def _figure(mode, wd, go=None, plots=None):
    """The one figure g1 draws in *mode*, after the page's layout ran."""
    from bokeh.document import Document
    from bokeh.plotting import figure as _fcls
    tag = next(_SEQ)
    wd = Path(wd)
    sp, dp = wd / ("s%d.json" % tag), wd / ("d%d.json" % tag)
    sp.write_text(json.dumps(_spec(plots or [_sc()], go)), encoding="utf-8")
    dp.write_text(json.dumps(make_data_json(_DF)), encoding="utf-8")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if mode == "saved":
            r = dr.DashRenderer(str(sp), str(dp))
            r.render()
            figs = list(r.figures.values())
        else:
            ap = str(wd / ("a%d.py" % tag))
            dr.ServerAppBuilder(str(sp), str(dp)).build(ap)
            mod = load_app(ap, "_sz_app_%d" % tag, draw=False)
            from bokeh.io import curdoc
            curdoc().clear()
            doc = Document()
            mod.make_document(doc)
            figs = [m for root in doc.roots for m in root.references()
                    if isinstance(m, _fcls)]
    assert len(figs) == 1, figs
    return figs[0]


def _pt(css):
    m = re.fullmatch(r"([0-9.]+)(pt|px)", str(css))
    return float(m.group(1)) * (1.0 if m.group(2) == "pt" else 0.75)
#: aspectratio() with xsize()/ysize(): the three probes measured in [B]
#: §4.6 (WP-34 VF-3).  Every box is under the page's height bound, so the
#: expectations compare with ``_dash_frame_box``, never with a bound.
_FIXED = (
    {"aspectratio": "2", "xsize": "8", "ysize": "4"},
    {"aspectratio": "1", "xsize": "8"},
    {"aspectratio": ".5", "xsize": "6", "ysize": "3"},
)
#: The same box with a title, and a title and subtitle (D55), and the room
#: above the frame headless Chrome gave them: title 14pt 23 px (bokeh 3.9;
#: 25 under 3.8), a subtitle 11pt 18 px (20) under it.  Flipped (WP-45
#: VF-4 residual): was 31 (33) and 26 (28) px, Bokeh's 10 px standoff on
#: each box; each now takes twoway's room, its size plus its style's
#: 0.6 + 0.6-unit margin (_dash_title_standoffs).
_FIXED_TITLED = (
    {"aspectratio": "2", "xsize": "8", "ysize": "4", "title": '"T"'},
    {"aspectratio": "2", "xsize": "8", "ysize": "4", "title": '"T"',
     "subtitle": '"S"'},
)
