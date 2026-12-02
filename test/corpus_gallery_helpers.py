"""Helpers of ``test/test_corpus_gallery.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_corpus_gallery`` takes
them back by name."""
import json
import os
import sys
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
from scripts.corpus import gallery, ledger, summary  # noqa: E402


def _example(i, plottype="scatter", setup=("sysuse auto, clear",), cmd=None, source="help",
             duplicates=()):
    cmd = cmd or "scatter mpg weight"
    return {"id": i, "source": source, "sources": [source], "file": "scatter.sthlp",
            "line": 10, "entry": "1", "finding": None, "setup": list(setup), "cmd": cmd,
            "dash_cmd": "dash " + cmd, "plottype": plottype, "datasets": [],
            "stripped": [], "signature": plottype, "duplicates": list(duplicates)}


def _verdict(i, plottype="scatter", rc_tw=0, rc_da=0, verdict="Same", summary_="Same",
             gallery_=True, checks=(), ledger_=(), source="help", first_dash=None,
             size_matched=True):
    diffs = [{"check": c, "twoway": 1, "dash": 2, "within_tol": False,
              "gaps4": (ledger_[0] if ledger_ else None)} for c in checks]
    return {"id": i, "plottype": plottype, "source": source, "rc_twoway": rc_tw,
            "rc_dash": rc_da, "rc_pair": [rc_tw, rc_da], "first_twoway": None,
            "first_dash": first_dash, "verdict": verdict, "ssim": 0.95,
            "size_matched": size_matched, "panels": "1 of 1", "differences": diffs,
            "checks": sorted(checks), "ledger": sorted(ledger_), "summary": summary_,
            "colours": {"twoway": [], "dash": [], "unread": 0}, "gallery": gallery_,
            "skip": None}


def _row(i, plottype="scatter", setup=("sysuse auto, clear",), cmd=None, rc_da=0,
         dash_svg=True, **kw):
    """One joined row (load_run's shape) built in memory."""
    return {"id": i, "example": _example(i, plottype, setup, cmd),
            "twoway": {"id": i, "rc": kw.get("rc_tw", 0), "svg": "twoway/%s.svg" % i},
            "dash": {"id": i, "rc": rc_da, "svg": ("dash/%s.svg" % i) if dash_svg else None,
                     "first_line": kw.get("first_dash")},
            "verdict": _verdict(i, plottype, rc_da=rc_da, **kw)}
_SMOKE = os.path.join(_ROOT, "test", "fixtures", "svg_truth_smoke.svg")
_PANEL_ROWS = (("a-1", "scatter mpg weight", "live"),
               ("b-2", 'scatter mpg weight, title("<b>&")', "refused"),
               ("c-3", "scatter mpg weight, msymbol(oh)", "static"))


def _panel_rows():
    rows = [_row(i, cmd=c, rc_da=(198 if k == "refused" else 0),
                 first_dash=("option foo not allowed" if k == "refused" else None))
            for i, c, k in _PANEL_ROWS]
    return rows, {i: k for i, _c, k in _PANEL_ROWS}


def gallery_page_html(rows, kinds, title="dash beside twoway: scatter"):
    """The page dash build writes for the gallery's layout: row k's twoway
    image t<k> at (k,1) beside its dash graph g<k> (a static dash image d<k>,
    nothing for a refused row) at (k,2); *title* is dash build's title()
    ("" for none, as write_page builds since 23nov2026)."""
    import warnings
    import numpy as np
    import pandas as pd
    from bokeh.io import curdoc
    sys.path.insert(0, os.path.join(_ROOT, "test"))
    import dash_render as dr
    from conftest import make_data_json
    graphs, images, lay = [], [], []
    for k, r in enumerate(rows, 1):
        images.append({"name": "t%d" % k, "path": _SMOKE, "caption": "",
                       "alt": gallery.captions(r, "twoway")[1], "link": ""})
        lay.append("t%d:%d,1" % (k, k))
        kind = kinds[r["id"]]
        if kind == "live":
            graphs.append({"name": "g%d" % k,
                           "graph_options": {"name": "g%d" % k, "scheme": "stcolor"},
                           "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                                      "options": {}}], "if_expr": "", "in_expr": ""})
            lay.append("g%d:%d,2" % (k, k))
        elif kind == "static":
            images.append({"name": "d%d" % k, "path": _SMOKE, "caption": "",
                           "alt": "dash: " + r["example"]["cmd"], "link": ""})
            lay.append("d%d:%d,2" % (k, k))
    spec = {"graphs": graphs, "kpis": [], "images": images,
            "build_options": {"layout": " ".join(lay), "link": "", "theme": "",
                              "title": title, "subtitle": "",
                              "filter": "", "tabs": "",
                              "registry": " ".join(c.split(":")[0] for c in lay)}}
    i = np.arange(12, dtype=float)
    frame = pd.DataFrame({"mpg": 12.0 + i, "weight": 2000.0 + 100.0 * i})
    import tempfile
    with tempfile.TemporaryDirectory(prefix="dash_gallery_page_") as tmp:
        sp, dp = os.path.join(tmp, "spec.json"), os.path.join(tmp, "data.json")
        with open(sp, "w") as fh:
            json.dump(spec, fh)
        with open(dp, "w") as fh:
            json.dump(make_data_json(frame), fh)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                return dr.DashRenderer(sp, dp).render()
            finally:
                curdoc().clear()
