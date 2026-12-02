"""The served application's tests of test_contour_gen.py.

Split from test_contour_gen.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_contour_gen.py.
"""
import pytest  # noqa: F401

import test_contour_gen as _src
from split_helpers import helpers_of
from contour_gen_helpers import _T, _crs, _grid_df, _obj, _plot
from test_contour_gen import _items_per_band, dr, jo, tp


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


class TestTheRenderer(helpers_of(_src.TestTheRenderer)):
    # Parametrized over both formats: written in test_contour_gen.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_grid_object_is_drawn = _src.TestTheRenderer.test_a_grid_object_is_drawn
    test_a_malformed_object_falls_back = _src.TestTheRenderer.test_a_malformed_object_falls_back
    test_a_panel_with_no_grid_is_fitted = _src.TestTheRenderer.test_a_panel_with_no_grid_is_fitted
    test_boundary_lines_come_from_the_grid = _src.TestTheRenderer.test_boundary_lines_come_from_the_grid
    test_contourline_object = _src.TestTheRenderer.test_contourline_object
    test_each_panel_takes_its_own_grid = _src.TestTheRenderer.test_each_panel_takes_its_own_grid
    test_horizontal_swaps = _src.TestTheRenderer.test_horizontal_swaps
    test_levels_out_of_order_go_to_their_bands = _src.TestTheRenderer.test_levels_out_of_order_go_to_their_bands
    test_no_cap_note_with_a_grid = _src.TestTheRenderer.test_no_cap_note_with_a_grid
    test_no_note_when_cuts_differ = _src.TestTheRenderer.test_no_note_when_cuts_differ
    test_the_total_panel_takes_total = _src.TestTheRenderer.test_the_total_panel_takes_total
