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

    # Parametrized over both formats: written in test_legend_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_repeated_key_has_one_proxy = _src.TestKeyPainter.test_a_repeated_key_has_one_proxy
    test_colorvar_proxy_reused = _src.TestKeyPainter.test_colorvar_proxy_reused
    test_not_in_hover_or_range = _src.TestKeyPainter.test_not_in_hover_or_range
    test_only_a_drawn_legend_is_painted = _src.TestKeyPainter.test_only_a_drawn_legend_is_painted


class TestEndMarkersOnTheEnds(helpers_of(_src.TestEndMarkersOnTheEnds)):
    # Parametrized over both formats: written in test_legend_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_canvas_and_moves = _src.TestEndMarkersOnTheEnds.test_canvas_and_moves


class TestHorizontalKey(helpers_of(_src.TestHorizontalKey)):
    # Parametrized over both formats: written in test_legend_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_function = _src.TestHorizontalKey.test_function
    test_kdensity = _src.TestHorizontalKey.test_kdensity
    test_recast = _src.TestHorizontalKey.test_recast


class TestKeyBoxes(helpers_of(_src.TestKeyBoxes)):
    # Parametrized over both formats: written in test_legend_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_column_shares_the_widest = _src.TestKeyBoxes.test_column_shares_the_widest
    test_marker_beside_a_line = _src.TestKeyBoxes.test_marker_beside_a_line
    test_markers_only_each_column_its_own = _src.TestKeyBoxes.test_markers_only_each_column_its_own
    test_textfirst_moves_the_other_side = _src.TestKeyBoxes.test_textfirst_moves_the_other_side


class TestKeyOrder(helpers_of(_src.TestKeyOrder)):
    # Parametrized over both formats: written in test_legend_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_css = _src.TestKeyOrder.test_css
    test_none = _src.TestKeyOrder.test_none


class TestKeyShapes(helpers_of(_src.TestKeyShapes)):
    # Parametrized over both formats: written in test_legend_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_arrow_head = _src.TestKeyShapes.test_arrow_head
    test_by_matches_every_panel = _src.TestKeyShapes.test_by_matches_every_panel
    test_ends_carry_the_marker = _src.TestKeyShapes.test_ends_carry_the_marker
    test_one_proxy_per_renderer = _src.TestKeyShapes.test_one_proxy_per_renderer
    test_rarea_rect = _src.TestKeyShapes.test_rarea_rect
    test_rcap_caps_are_the_cap_size = _src.TestKeyShapes.test_rcap_caps_are_the_cap_size
    test_shape = _src.TestKeyShapes.test_shape


class TestLegendFit(helpers_of(_src.TestLegendFit)):
    # Parametrized over both formats: written in test_legend_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_sheet_when_it_fits = _src.TestLegendFit.test_no_sheet_when_it_fits
    test_s2color_box_is_centred_at_the_limit = _src.TestLegendFit.test_s2color_box_is_centred_at_the_limit
    test_the_fit_sheet = _src.TestLegendFit.test_the_fit_sheet


class TestMarkerKeySize(helpers_of(_src.TestMarkerKeySize)):
    # Parametrized over both formats: written in test_legend_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_angle = _src.TestMarkerKeySize.test_angle
    test_marker_only_width = _src.TestMarkerKeySize.test_marker_only_width
    test_size_and_angle = _src.TestMarkerKeySize.test_size_and_angle


class TestMergeRule(helpers_of(_src.TestMergeRule)):
    # Parametrized over both formats: written in test_legend_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_cross_type = _src.TestMergeRule.test_cross_type
    test_guards = _src.TestMergeRule.test_guards
    test_s1mono_lines = _src.TestMergeRule.test_s1mono_lines
    test_s2color_cycle = _src.TestMergeRule.test_s2color_cycle


class TestNoteAndCaption(helpers_of(_src.TestNoteAndCaption)):
    # Parametrized over both formats: written in test_legend_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_named_not_drawn = _src.TestNoteAndCaption.test_named_not_drawn
    test_the_graphs_note_and_caption_are_drawn = _src.TestNoteAndCaption.test_the_graphs_note_and_caption_are_drawn


class TestSymplacement(helpers_of(_src.TestSymplacement)):
    # Parametrized over both formats: written in test_legend_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_column_w_and_e = _src.TestSymplacement.test_column_w_and_e
    test_row_move = _src.TestSymplacement.test_row_move


class TestWeightedMarkerKey(helpers_of(_src.TestWeightedMarkerKey)):
    # Parametrized over both formats: written in test_legend_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_painted_at_the_unweighted_size = _src.TestWeightedMarkerKey.test_painted_at_the_unweighted_size
