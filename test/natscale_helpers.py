"""Helpers of ``test/test_natscale.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_natscale`` takes
them back by name."""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
#: The drawn axes the model does not reproduce (measured 24sep2026): natscale
#: leaves the lowest tick off (price #4) or reports its r(max) as the data's
#: maximum and steps 20 from 0 (trunk #2, #3), where the model keeps one
#: tick more.
_KNOWN = {("auto", "price", 4), ("auto", "trunk", 2), ("auto", "trunk", 3)}


def _axis(side):
    from bokeh.models.axes import ContinuousAxis
    axes = [a for a in side if isinstance(a, ContinuousAxis)]
    assert len(axes) == 1, axes
    return axes[0]


def _ticks(ax):
    from bokeh.models import FixedTicker
    assert isinstance(ax.ticker, FixedTicker), type(ax.ticker).__name__
    return list(ax.ticker.ticks)


def _sc(y="mpg", x="weight", **opts):
    return {"type": "scatter", "yvar": y, "xvar": x, "options": opts}
