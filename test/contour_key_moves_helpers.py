"""Helpers of ``test/test_contour_key_moves.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_contour_key_moves`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402


def _level_legend(figs):
    """contourline's level legend (WP-42 LT-22): each drawn item's (label,
    line colour, line width), highest level first."""
    from bokeh.models import Legend
    out = []
    for f in figs:
        for lg in f.select({"type": Legend}):
            if lg.name != dr._COLORVAR_LEGEND_NAME:
                continue
            for it in lg.items:
                lab = it.label
                v = getattr(lab, "value", None)
                if v is None and isinstance(lab, dict):
                    v = lab.get("value")
                g = it.renderers[0].glyph
                out.append((str(lab if v is None else v), str(g.line_color),
                            round(float(g.line_width), 6)))
    return out
