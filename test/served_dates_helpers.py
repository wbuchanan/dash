"""Helpers of ``test/test_served_dates.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_served_dates`` takes
them back by name."""
import os
import sys
from bokeh.models import Plot
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)


def _figs(doc):
    # Flipped (WP-30 P1.15a): a by() grid's chrome cells (bare Plots that
    # hold its overall text, twoway's "Graphs by" note) are not figures.
    # Flipped (WP-42 CV-3): a colour key cell (a bare Plot holding the
    # key's z axis, beside the figure) is not a figure.
    from by_panel_probe import is_chrome
    return [p for p in doc.select({"type": Plot}) if not is_chrome(p)
            and "dash_key_cell" not in (p.tags or [])]


def _served_fig(doc):
    (fig,) = _figs(doc)
    return fig


def _fire(widget, value):
    """Set the widget and run the app's own change callbacks, as Bokeh does
    after a browser event (test_mode_parity.py's rule)."""
    widget.value = value
    for key in ("value", "value_throttled"):
        for cb in list(widget._callbacks.get(key, [])):
            cb("value", None, value)
