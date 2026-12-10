"""Shared by the panel grid's tests (WP-54 TR-54.9a): a grid's spec as
the renderer receives it, its built models, and Stata's measured picture
of a gladder (test/fixtures/cmd_layout_truth.json)."""
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import cmd_forms_helpers as cf  # noqa: E402
import server_layer_defects_helpers as sld  # noqa: E402
from by_panel_probe import by_grid, is_chrome  # noqa: E402
from common_helpers import json_once  # noqa: E402
from conftest import render_models  # noqa: E402

#: The variables the panels draw in turn.
VARS = ("mpg", "weight", "price")

truth = json_once(os.path.join(_HERE, "fixtures", "cmd_layout_truth.json"))


def panel(i, command=False):
    """Panel *i*'s spec: a histogram of its variable, or (*command*) the
    two layers of ``dash quantile``."""
    var = VARS[i % len(VARS)]
    plots = cf.quantile_plots(var) if command else [
        {"type": "histogram", "var": var, "options": {"bin": "4"}}]
    return {"plots": plots, "subtitle": "P%d" % i,
            "graph_options": {"xtitle": '""', "ytitle": '""'}}


def grid_spec(n, grid=None, graph_options=None, build_options=None,
              command=()):
    """A spec whose one graph is a grid of *n* panels (those numbered in
    *command* draw a command form) under stcolor, the fixture's scheme."""
    go = dict({"panels": [panel(i, i in command) for i in range(n)],
               "panel_grid": dict(grid or {})}, **(graph_options or {}))
    return sld.make_spec([], graph_options=go, build_options=dict(
        {"scheme": "stcolor"}, **(build_options or {})))


def built(tmp_path, spec, df=None):
    """*spec*'s renderer with every model built as for the page, on the
    helpers' ten rows or on the frame *df*."""
    _tag, sp, dp = sld._write(tmp_path, spec)
    if df is not None:
        with open(dp, "w", encoding="utf-8") as fh:
            json.dump(sld.make_data_json(df.astype(object)), fh)
    return render_models(dr.DashRenderer(sp, dp))


def cells(renderer):
    """``(panels, chrome)`` of the renderer's one grid: ``[(row, col,
    fig)]`` by place, and ``{name: cell}`` of its other cells."""
    root = renderer._last_layout_root
    panels, _head, _foot = by_grid(root)
    chrome = {m.name: m for m in root.references() if is_chrome(m)}
    return panels, chrome


def text_sizes(case):
    """The sizes Stata drew *case*'s texts at: ``{"tick", "subtitle",
    "outer", "note"}``: its tick labels are the most numerous, the outer
    titles the largest of the centred texts, the subtitles the next size
    above the tick labels', the note the last unanchored text."""
    from collections import Counter
    e = truth()[case]
    tick = Counter(t["size"] for t in e["texts"]
                   if t["size"]).most_common(1)[0][0]
    mid = sorted({t["size"] for t in e["texts"] if t["anchor"] == "middle"
                  and t["rotate"] is None and t["size"] > tick})
    left = [t["size"] for t in e["texts"] if t["anchor"] is None]
    return {"tick": tick, "subtitle": mid[0] if mid else None,
            "outer": mid[-1] if mid else None,
            "note": left[-1] if left else None}


def stata_picture(case):
    """Stata's picture of gladder *case* as fractions of its canvas:
    ``{"panels": [(cx, cy, w, h)] by place, "l1": cx, "b1": (cx, cy),
    "note": cy}``.  A panel is its graph region (the larger white boxes);
    a text's middle is taken 0.35 of its size from its baseline."""
    e = truth()[case]
    W, H = e["canvas"]["w"], e["canvas"]["h"]
    size = text_sizes(case)
    n = sum(1 for t in e["texts"] if t["size"] == size["subtitle"])
    white = sorted((r for r in e["regions"] if r["fill"] == "#ffffff"),
                   key=lambda r: -(r["right"] - r["left"])
                   * (r["bottom"] - r["top"]))[:n]
    white.sort(key=lambda r: (round(r["top"]), r["left"]))
    l1 = next(t for t in e["texts"] if t["rotate"])
    b1 = next(t for t in e["texts"] if t["size"] == size["outer"]
              and not t["rotate"])
    note = [t for t in e["texts"] if t["anchor"] is None][-1]
    return {
        "panels": [((r["left"] + r["right"]) / 2 / W,
                    (r["top"] + r["bottom"]) / 2 / H,
                    (r["right"] - r["left"]) / W,
                    (r["bottom"] - r["top"]) / H) for r in white],
        "l1": (l1["x"] - 0.35 * l1["size"]) / W,
        "b1": (b1["x"] / W, (b1["y"] - 0.35 * b1["size"]) / H),
        "note": (note["y"] - 0.35 * note["size"]) / H}
