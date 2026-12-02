"""Helpers of ``test/test_legend_place.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_legend_place`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))
import dash_render as dr  # noqa: E402
import legend_geometry_helpers as G  # noqa: E402


def _by_cell_sig(mode, by, legend):
    """The by() legend cell's place: its grid cell, the key's side in it,
    location, orientation and the cell's sizing; and the notes."""
    from bokeh.models import Legend, Plot
    import mode_parity_helpers as tp
    go = {"by": by}
    if legend:
        go["legend"] = legend
    spec = tp._spec(G.TWO, {"scheme": "s2color"}, go)
    if mode == "saved":
        r, caught = tp._standalone(spec)
        roots = [r._last_layout_root]
    else:
        doc, caught = tp._served(spec)
        roots = list(doc.roots)
    models = [m for root in roots for m in root.references()]
    lgs = [m for m in models if isinstance(m, Legend)
           and m.name == "dash_by_legend_key"]
    assert len(lgs) == 1, lgs
    lg = lgs[0]
    cell = next(m for m in models if isinstance(m, Plot) and lg in (
        list(m.center) + list(m.above) + list(m.below) + list(m.left)
        + list(m.right)))
    side = next(sd for sd in ("center", "above", "below", "left", "right")
                if lg in list(getattr(cell, sd)))

    def path(node):
        # The cell's place in the layout: each container's type and the
        # child index (a grid's row and column) on the way down.
        if node is cell:
            return []
        for i, ch in enumerate(getattr(node, "children", None) or ()):
            m, at = (ch[0], tuple(ch[1:])) if isinstance(ch, tuple) else (
                ch, i)
            sub = path(m)
            if sub is not None:
                return [(type(node).__name__, at)] + sub
        return None

    where = [path(root) for root in roots]
    # The span hook's items for the key and the cell (kind, side, place,
    # offset, ref, margin, mode).
    span = sorted(
        (str(it[0] is lg), tuple(str(v) for v in it[1:]))
        for cb in cell.js_property_callbacks.get(
            "change:" + dr._DASH_SPAN_KEYS[0], [])
        if getattr(cb, "code", None) == dr._DASH_SPAN_JS
        for it in cb.args.get("items", []))
    sig = (where, side, lg.location, lg.orientation, lg.ncols, lg.nrows,
           cell.width_policy, cell.height_policy, cell.frame_align,
           cell.min_border_top, cell.min_border_bottom, span)
    return sig, [str(w) for w in caught if "bplacement" in str(w)]
