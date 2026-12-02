"""Helpers of ``test/test_by_axes_keys.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_by_axes_keys`` takes
them back by name."""
import copy
import itertools
import json
import os
import sys
import tempfile
import warnings
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from conftest import group_by_params, load_app, render_models  # noqa: E402
import by_grid_helpers as tg  # noqa: E402
import by_text_helpers as tbt  # noqa: E402
from by_panel_probe import (by_grid, panel_label,  # noqa: E402
                            panel_label_title, side_title)
_SEQ = itertools.count()
_TMP = tempfile.mkdtemp(prefix="dash_by_axes_keys_")


def _p(ptype, y="mpg", x="weight", **opts):
    return {"type": ptype, "yvar": y, "xvar": x, "options": dict(opts)}
_ONE = [_p("scatter")]
_TWO = [_p("scatter"), _p("lfit")]


def _graph(name, plots, go, title=True):
    go = dict(go, name=name)
    if title:
        go.setdefault("title", '"%s"' % name)
    return {"name": name, "graph_options": go, "options": dict(go),
            "plots": copy.deepcopy(plots), "if_expr": "", "in_expr": ""}


def _spec(graphs, scheme="stcolor", filt=""):
    spec = tbt._spec({}, scheme=scheme, filt=filt)
    spec["graphs"] = graphs
    spec["build_options"]["registry"] = " ".join(g["name"] for g in graphs)
    return spec


def _build(mode, spec, data=None):
    """``(roots, notes, owner)`` of *spec* in *mode*: *owner* is the
    renderer (saved) or the document (served)."""
    tag = next(_SEQ)
    sp = os.path.join(_TMP, "spec_%d.json" % tag)
    dp = os.path.join(_TMP, "data_%d.json" % tag)
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    with open(dp, "w") as fh:
        json.dump(data or tg._data(), fh)
    dr._dash_reset_notes()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        if mode == "saved":
            owner = dr.DashRenderer(sp, dp)
            render_models(owner)
            roots = [owner._last_layout_root]
        else:
            from bokeh.document import Document
            ap = os.path.join(_TMP, "app_%d.py" % tag)
            dr.ServerAppBuilder(sp, dp).build(ap)
    notes = [str(w.message) for w in caught]
    if mode == "served":
        # The import draws a document of its own; its notes are the
        # session's, which test_by_text's reader leaves out too.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            mod = load_app(ap, "_bak_app_%d" % tag, draw=False)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            owner = Document()
            mod.make_document(owner)
        roots = list(owner.roots)
        notes += [str(w.message) for w in caught]
    return roots, notes, owner


def _grids(roots):
    """``{graph title: GridPlot}`` of every by() grid under *roots*."""
    from bokeh.models import GridPlot
    out = {}
    for root in roots:
        for m in root.references():
            if not isinstance(m, GridPlot):
                continue
            figs = [c[0] for c in m.children
                    if type(c[0]).__name__ == "figure" and panel_label(c[0])]
            if figs:
                out[str(figs[0].title.text or "")] = m
    return out


def _one_root(grid):
    class _R:
        def references(self_inner):
            return [grid]
    return _R()


def _panels(grid):
    """The grid's panels in grid order."""
    return [f for _, _, f in by_grid(_one_root(grid))[0]]


def _cell(grid, name):
    """``(cell, row, col, rowspan, colspan)`` of the side cell *name*."""
    for c in grid.children:
        if getattr(c[0], "name", None) == name:
            c = tuple(c)
            # Flipped (WP-42 CV-3): by()'s colour key in an at() hole is a
            # key cell in a box of the hole's size; the cell is read.
            kids = list(getattr(c[0], "children", None) or [])
            if len(kids) == 1 and "dash_key_cell" in (kids[0].tags or []):
                c = (kids[0],) + c[1:]
            return c if len(c) == 5 else c + (1, 1)
    return None


def _cell_side(grid, cell):
    """Where *cell* sits against the panels: right, left, above, below or
    at (inside the panel block)."""
    pc = [tuple(c) for c in grid.children
          if type(c[0]).__name__ == "figure"]
    rows = [int(c[1]) for c in pc]
    cols = [int(c[2]) for c in pc]
    r, c = int(cell[1]), int(cell[2])
    if (int(cell[3]), int(cell[4])) == (1, 1) and \
            min(cols) <= c <= max(cols) and r <= max(rows) + 1:
        return "at"
    if c > max(cols):
        return "right"
    if c < min(cols) and int(cell[4]) == 1:
        return "left"
    if r < min(rows):
        return "above"
    if r > max(rows):
        return "below"
    return "at"


def _axis_drawn(fig, which):
    """Whether *fig* draws its primary y (``y``), x (``x``) or second y
    (``y2``) axis; None without one."""
    if which == "y2":
        axes = [a for a in fig.yaxis if a.y_range_name != "default"]
    else:
        axes = dr._dash_primary_axes(getattr(fig, which + "axis"),
                                     which + "_range_name")
    if not axes:
        return None
    # WP-41 VF-6: an axis moved into its row's outer cell is drawn there.
    return any(a.visible or "dash_by_outer_yaxis" in (a.tags or [])
               for a in axes)


def _pt(v):
    return dr.OptionTranslator.css_to_pt(v)
