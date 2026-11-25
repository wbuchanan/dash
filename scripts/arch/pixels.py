"""The pixel layer of the output record (L4, .archplan/PLAN.md 3.1).

Every corpus page a Stata-layer run wrote (scripts/arch/stata.py, group
"corpus") is opened in headless Chrome from its file, sized to twoway's size
for that example, and exported as Bokeh's own SVG with a dump of the drawn
views, by the corpus tooling's own functions
(scripts/corpus/dash_run.py: export_pages, normalise_svg).  The record keeps
the digests of the normalised SVG and of the view dump, and any JavaScript
error the page raised.
"""
import glob
import json
import os
import sys

from . import inputs, normalise, stata

PX_PER_IN = 96


def pages_of(run_dir, units):
    """{unit id: page} of the corpus pages under a Stata-layer run folder."""
    want = {u["id"] for u in units if u["group"] == "corpus"}
    out = {}
    for path in glob.glob(os.path.join(run_dir, "c*", "*.html")):
        i = os.path.basename(path)[:-5]
        if i in want:
            out[i] = path
    return out


def sizes_of(units):
    """{unit id: (width px, height px)}: twoway's size for the example, or
    twoway's default 7.5 x 4.5 in when twoway drew nothing to size by."""
    out = {}
    for u in units:
        t = u.get("twoway") or {}
        wi, hi = t.get("width_in") or 7.5, t.get("height_in") or 4.5
        out[u["id"]] = (int(round(wi * PX_PER_IN)), int(round(hi * PX_PER_IN)))
    return out


def record(run_dir, units=None, only=None):
    """{unit id: {"svg", "view", "js_errors", "size_matched"} or {"error"}}."""
    sys.path.insert(0, inputs.REPO)
    from scripts.corpus import dash_run
    units = units if units is not None else stata.load()
    pages = pages_of(run_dir, units)
    if only:
        pages = {i: p for i, p in pages.items() if i in set(only)}
    out_dir = os.path.join(run_dir, "pixels")
    got = dash_run.export_pages(pages, sizes_of(units), out_dir)
    hide = [(os.path.abspath(run_dir), "<run>"), (os.path.realpath(run_dir), "<run>")]
    out = {}
    for i in sorted(pages):
        g = got.get(i) or {"error": "not exported"}
        if "error" in g:
            out[i] = {"error": normalise.hide_paths(g["error"], hide)}
            continue
        with open(g["svg"], encoding="utf-8") as fh:
            svg = fh.read()
        with open(g["view"], encoding="utf-8") as fh:
            view = json.load(fh)
        out[i] = {"svg": normalise.digest(svg), "view": normalise.digest(view),
                  "size_matched": bool(g["size_matched"]),
                  "js_errors": [normalise.hide_paths(e, hide) for e in g["js_errors"]]}
    return out
