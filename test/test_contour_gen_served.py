"""The served application's tests of test_contour_gen.py.

Split from test_contour_gen.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_contour_gen.py.
"""
import pytest  # noqa: F401

import test_contour_gen as _src
from split_helpers import helpers_of
from test_contour_gen import (  # noqa: F401
    _T, _crs, _grid_df, _items_per_band, _obj, _plot, dr, jo, tp)


class TestTheHandOver(helpers_of(_src.TestTheHandOver)):
    def test_served_move_refits(self):
        """Served: a move keeping half the rows draws dash's own fit and
        the cue; a move back draws the object's polygons, no cue."""
        spec = tp._spec([_plot("contour", {"contour_gen": _obj("grid40")})],
                        {"filter": "half, type(dropdown)"})
        doc = jo._served(spec, _grid_df())
        [w] = [x for x in tp._widgets_of(doc) if type(x).__name__ == "Select"]
        first = w.value
        one = [v for v, lab in w.options if lab == "1"][0]
        tp._fire(w, one)
        [fig] = jo._served_figs(doc)
        [cr] = _crs(fig)
        fitted = len(cr.fill_renderer.data_source.data["xs"])
        assert fitted == len(cr.levels) - 1
        cues = [m for m in doc.models if type(m).__name__ == "Title"
                and m.text == dr._DASH_STALE_CUE_TEXT]
        assert [c.visible for c in cues] == [True]
        tp._fire(w, first)
        [fig] = jo._served_figs(doc)
        [cr] = _crs(fig)
        assert _items_per_band(cr) == _T["grid40"]["polys_per_band"]
        cues = [m for m in doc.models if type(m).__name__ == "Title"
                and m.text == dr._DASH_STALE_CUE_TEXT]
        assert cues and not any(c.visible for c in cues)
