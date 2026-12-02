"""The served application's tests of test_dual_axis.py.

Split from test_dual_axis.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_dual_axis.py.
"""
import pytest  # noqa: F401

import test_dual_axis as _src
from split_helpers import helpers_of
from dual_axis_helpers import _axes, _lone_figure
from test_dual_axis import _LONE, _LONE_MODES


class TestTheLoneAxisRewrite(helpers_of(_src.TestTheLoneAxisRewrite)):
    def test_an_empty_second_title_is_moved_and_removes_the_title(self):
        """WP-28 B6: ytitle2("") on a lone yaxis(2) graph is moved (a raw
        "" is not blank) and removes the one axis's title, both modes."""
        for mode in _LONE_MODES:
            fig = _lone_figure(mode, _LONE, {"name": "fig1", "ytitle2": '""'})
            assert [a.axis_label or "" for a in _axes(fig.left)] == [""]


class TestALoneSecondAxisIsDrawnAsTwowayDrawsIt(helpers_of(_src.TestALoneSecondAxisIsDrawnAsTwowayDrawsIt)):
    # Parametrized over both formats: written in test_dual_axis.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_first_axis_layer_keeps_both_axes = _src.TestALoneSecondAxisIsDrawnAsTwowayDrawsIt.test_a_first_axis_layer_keeps_both_axes
    test_a_hostile_title_is_canvas_text = _src.TestALoneSecondAxisIsDrawnAsTwowayDrawsIt.test_a_hostile_title_is_canvas_text
    test_a_lone_xaxis2_is_drawn_at_the_bottom = _src.TestALoneSecondAxisIsDrawnAsTwowayDrawsIt.test_a_lone_xaxis2_is_drawn_at_the_bottom
    test_one_y_axis_on_the_left = _src.TestALoneSecondAxisIsDrawnAsTwowayDrawsIt.test_one_y_axis_on_the_left
    test_titled_with_the_variables_label = _src.TestALoneSecondAxisIsDrawnAsTwowayDrawsIt.test_titled_with_the_variables_label
    test_two_layers_on_the_second_axis_share_the_one_axis = _src.TestALoneSecondAxisIsDrawnAsTwowayDrawsIt.test_two_layers_on_the_second_axis_share_the_one_axis
    test_ylabel2_labels_it = _src.TestALoneSecondAxisIsDrawnAsTwowayDrawsIt.test_ylabel2_labels_it
    test_yscale2_log_makes_it_a_log_axis = _src.TestALoneSecondAxisIsDrawnAsTwowayDrawsIt.test_yscale2_log_makes_it_a_log_axis
    test_ytitle2_titles_it = _src.TestALoneSecondAxisIsDrawnAsTwowayDrawsIt.test_ytitle2_titles_it
