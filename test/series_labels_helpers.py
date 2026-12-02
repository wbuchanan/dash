"""Helpers of ``test/test_series_labels.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_series_labels`` takes
them back by name."""
import os
import sys
from bokeh.models import Legend
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import dash_render as dr  # noqa: E402
from by_panel_probe import side_title  # noqa: E402
from unlabelled_variables_helpers import _text
_SIDES = (("left", "y1"), ("right", "y2"), ("below", "x1"), ("above", "x2"))


def _summary(figs):
    """``{"keys": [...], "y1": ..., "y2": ..., "x1": ..., "x2": ...}`` over
    *figs*: the sorted keys of the visible series legend (one list, ``[]``
    when none is shown; distinct lists joined when panels differ) and the
    distinct non-empty axis titles on each side, joined by ``;``.  A by()
    grid's title cells (WP-30 P1.15c) title its first y and x axes."""
    keys, sides = set(), dict((k, set()) for _a, k in _SIDES)
    for f in figs:
        st = side_title(f)
        if st is not None and st[1]:
            sides[st[0] + "1"].add(st[1])
        for lg in f.select({"type": Legend}):
            if (getattr(lg, "name", "") == dr._COLORVAR_LEGEND_NAME
                    or lg.visible is False or not lg.items):
                continue
            keys.add(tuple(sorted(str(_text(i.label)) for i in lg.items)))
        for attr, k in _SIDES:
            for a in getattr(f, attr):
                lab = getattr(a, "axis_label", None)
                if lab not in (None, ""):
                    sides[k].add(str(lab))
    out = {"keys": list(sorted(keys)[0]) if len(keys) == 1
           else [";".join(k) for k in sorted(keys)]}
    out.update((k, ";".join(sorted(v))) for k, v in sides.items())
    return out
