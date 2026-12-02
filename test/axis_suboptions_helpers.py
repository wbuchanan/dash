"""Helpers of ``test/test_axis_suboptions.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_axis_suboptions`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import mode_parity_helpers as tp  # noqa: E402
from server_layer_defects_helpers import plot_for  # noqa: E402
from bokeh.models import Axis, Plot  # noqa: E402


def _figs(mode, go, plots=None, scheme="s2color"):
    """(figures with axes, warnings) one mode draws; by() head and foot
    cells, which carry no axes, are skipped."""
    spec = tp._spec(plots or [plot_for("scatter")], {"scheme": scheme}, go)
    if mode == "saved":
        r, caught = tp._standalone(spec)
        found = list(r._last_layout_root.select({"type": Plot}))
    else:
        doc, caught = tp._served(spec)
        found = list(doc.select({"type": Plot}))
    # Flipped (WP-41 VF-6): a by() row's outer y axis cell
    # (dash_by_yaxis_<r>) holds a copy of a panel's axis; it is not a
    # panel, as the head and foot cells are not.
    out = [p for p in found
           if not str(getattr(p, "name", "") or "").startswith("dash_by_")
           and any(isinstance(a, Axis) for side in ("left", "right", "below",
                                                    "above")
                   for a in getattr(p, side))]
    # WP-30 P1.15c: by() panels draw different axes (twoway's outer-axes
    # rule), so two builds' panels are paired in label order, not in
    # select()'s unordered one.
    from by_panel_probe import panel_label
    out.sort(key=panel_label)
    return out, caught


def _notes(caught, text):
    return [w for w in caught if text in w]
