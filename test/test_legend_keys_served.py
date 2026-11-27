"""The served application's tests of test_legend_keys.py.

Split from test_legend_keys.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_keys.py.
"""
import pytest  # noqa: F401

import test_legend_keys as _src
from split_helpers import helpers_of
from test_legend_keys import (  # noqa: F401
    dr)


class TestKeyPainter(helpers_of(_src.TestKeyPainter)):
    def test_stale_follow_finds_a_painted_item(self):
        """The served stale cue reaches an item that holds the frozen
        layer's proxy (_dash_points_stale_follow)."""
        from bokeh.models import ColumnDataSource, Legend, LegendItem
        from bokeh.plotting import figure
        f = figure()
        src = ColumnDataSource({"x": [1.0], "y": [1.0]})
        r = f.scatter("x", "y", size=6, source=src)
        lg = Legend(items=[LegendItem(label="Fit", renderers=[r])])
        f.add_layout(lg)
        assert dr._dash_key_painter(f, lg) == 1
        cue = dr._dash_stale_cue_title()
        dr._dash_points_stale_follow({("g1", 0): {
            "frozen": [r], "cue": cue, "fig": f, "stale": True}})
        assert lg.items[0].label.value == \
            "Fit" + dr._DASH_STALE_SUFFIX["fit"]
