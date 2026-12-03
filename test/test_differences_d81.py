"""Rulings D81 and D82 (20nov2026, under D80's BUGS.md work): the open
entries Bokeh or a compiled Stata routine cannot match are documented and
closed.

D81 adds Differences from twoway items 24-28, each led to from the
paragraph that draws it: a marker label under by() stops at its panel's
edge, by()'s legend(position(0)) is drawn below the panels, a boxed
title's angle() is drawn level, the ticks after a filter move follow a
model, and a plot option does not change contour's lines.  D82 keeps the
stray quote reported first, as the stray-quote paragraph of item 5 says.
The behaviour each item states is pinned where it is drawn:
test_mlabel_unclipped.py (by() labels), test_title_boxes.py
(test_angle_with_box_stays_level), test_natscale.py
(test_the_three_known_misses_are_still_missed) and below.
"""

import json
import os
import re
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))


from common_helpers import _help  # noqa: E402,F401


from common_helpers import _flat  # noqa: E402,F401


#: (marker, item number, heading) of each item D81 adds.
_ITEMS = (
    ("by_mlabel_edge", "24", "A marker label under by() stops at its "
                             "panel's edge."),
    ("by_legend_pos0", "25", "by()'s legend(position(0)) is drawn below "
                             "the panels."),
    ("title_angle_box", "26", "A boxed title's angle() is drawn level."),
    ("moved_ticks", "27", "Ticks after a filter move follow a model."),
    ("contour_outline", "28", "A plot option does not change contour's "
                              "lines."),
    # D92 (22nov2026) documents the parts of two S3 entries dash cannot
    # match, each linked from its paragraph in the same way.
    ("scheme_memory", "31", "A scheme twoway has loaded is not "
                            "remembered."),
    ("scheme_own_styles", "32", "A scheme file of yours is checked as far "
                                "as it was measured."),
    ("named_note_order", "33", "A graph given name() prints its drawn notes "
                               "when the dashboard is built."))


def test_the_three_axes_are_the_known_misses():
    """Item 27's three axes are test_natscale.py's _KNOWN cases."""
    import natscale_helpers as tn
    assert tn._KNOWN == {("auto", "price", 4), ("auto", "trunk", 2),
                         ("auto", "trunk", 3)}, tn._KNOWN


@pytest.mark.parametrize("mode", ["saved", "served"])
def test_by_legend_pos0_is_drawn_as_without(mode):
    """Item 25: by(, legend(pos(0))) without at() puts the legend in the
    cell below the panels, as without pos(0)."""
    import legend_place_helpers as lp
    got, _n = lp._by_cell_sig(mode, "foreign, legend(pos(0))", "")
    want, _n = lp._by_cell_sig(mode, "foreign", "")
    assert got == want


def test_twoway_strokes_contour_differently_under_a_plot_option():
    """Item 28: in noted_option_truth.json, a plot option that draws every
    other type as without it changes contour's picture."""
    with open(os.path.join(_HERE, "fixtures", "noted_option_truth.json"),
              encoding="utf-8") as fh:
        probes = json.load(fh)["probes"]
    for opt in ("logging", "copyscheme", "bmcolor(red)"):
        rows = probes[opt]
        assert rows["contour"]["twoway_rc"] == 0, opt
        assert rows["contour"]["twoway_draws"] is True, opt
        others = [t for t, r in rows.items()
                  if t != "contour" and r["twoway_draws"] is True]
        assert others == [], (opt, others)
