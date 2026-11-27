"""The served application's tests of test_recast.py.

Split from test_recast.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_recast.py.
"""
import pytest  # noqa: F401

import test_recast as _src
from split_helpers import helpers_of
from test_recast import (  # noqa: F401
    _glyphs, _points, jo, plot_for, tp)


class TestRecastAfterAMove(helpers_of(_src.TestRecastAfterAMove)):
    def test_kdensity_area_served(self):
        """After a dropdown move the served app redraws the recast density
        over the kept rows, as the un-recast density."""
        move = tp._MOVES[0]
        _, filt, action, _ = move
        out = []
        for opts in ({"recast": "area"}, {}):
            spec = tp._spec(plots=[plot_for("kdensity", opts)],
                            build_options={"filter": filt})
            doc, _ = jo._served_move(spec, tp._DF, action)
            fig = jo._served_figs(doc)[0]
            out.append((_glyphs(fig), _points(fig)))
        # Flipped (WP-34 PIC-1): the fill, its outline ring and its key
        # swatch (A-6).
        assert out[0][0] == ["VArea", "Line", "Quad"] and out[0][1]
        assert out[0][1] == out[1][1]


class TestBaseRecast(helpers_of(_src.TestBaseRecast)):
    # Parametrized over both formats: written in test_recast.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn_as_the_target = _src.TestBaseRecast.test_drawn_as_the_target


class TestDerivedRecast(helpers_of(_src.TestDerivedRecast)):
    # Parametrized over both formats: written in test_recast.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bar_is_one_unit_wide = _src.TestDerivedRecast.test_bar_is_one_unit_wide
    test_type = _src.TestDerivedRecast.test_type


class TestHistogramRecast(helpers_of(_src.TestHistogramRecast)):
    # Parametrized over both formats: written in test_recast.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bar_is_a_bin_wide = _src.TestHistogramRecast.test_bar_is_a_bin_wide
    test_histogram_style = _src.TestHistogramRecast.test_histogram_style
    test_user_colour_wins = _src.TestHistogramRecast.test_user_colour_wins
    test_zero_on_the_height_axis = _src.TestHistogramRecast.test_zero_on_the_height_axis


class TestRangeRecastBounds(helpers_of(_src.TestRangeRecastBounds)):
    # Parametrized over both formats: written in test_recast.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_after_a_move = _src.TestRangeRecastBounds.test_after_a_move
    test_axis_spans_both_bounds = _src.TestRangeRecastBounds.test_axis_spans_both_bounds
    test_ciplot_yx_spans_both_limits = _src.TestRangeRecastBounds.test_ciplot_yx_spans_both_limits
    test_key_and_title = _src.TestRangeRecastBounds.test_key_and_title


class TestY2xSpellings(helpers_of(_src.TestY2xSpellings)):
    # Parametrized over both formats: written in test_recast.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_abbreviations_fall_back = _src.TestY2xSpellings.test_abbreviations_fall_back
