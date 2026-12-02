"""Helpers of ``test/test_style_words.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_style_words`` takes
them back by name."""
import os
import sys
import warnings
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import mode_parity_helpers as tp  # noqa: E402


def _figs(mode, go, plots=None):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        figs, _c = tp._figures_in(mode, tp._spec(
            plots or [tp._sc()], {"scheme": "s2color"}, go))
    assert len(figs) == 1, len(figs)
    return figs[0], [str(w.message) for w in caught] + list(_c or [])


def _val(v):
    if isinstance(v, float):
        return round(v, 9)
    if isinstance(v, (int, str, type(None), bool)):
        return v
    if hasattr(v, "properties_with_values"):
        # A model (a Node, a transform): its own values, not its id.
        return (type(v).__name__, tuple(sorted(
            (k, _val(x)) for k, x in v.properties_with_values(
                include_defaults=False).items())))
    return str(v)


def _sig(fig):
    """Where and how the figure draws its annotations: per panel, each
    model's type, text, angle, location, offsets, alignment and its axis
    label's orientation."""
    out = []
    for side in ("center", "above", "below", "left", "right"):
        for m in getattr(fig, side):
            t = type(m).__name__
            if t in ("BoxAnnotation", "Span"):
                continue
            row = [side, t]
            for p in ("text", "angle", "location", "x_offset", "y_offset",
                      "text_align", "align", "axis_label",
                      "axis_label_orientation", "orientation", "x", "y",
                      "x_units", "y_units", "anchor"):
                if p in m.properties():
                    row.append((p, _val(getattr(m, p))))
            out.append(tuple(row))
    for r in fig.renderers:
        g = getattr(r, "glyph", None)
        if type(g).__name__ != "Text":
            continue
        out.append(("glyph", "Text") + tuple(
            (p, _val(getattr(g, p))) for p in (
                "angle", "x_offset", "y_offset", "text_align",
                "text_baseline")))
    return out
