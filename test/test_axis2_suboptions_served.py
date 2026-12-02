"""The served application's tests of test_axis2_suboptions.py.

Split from test_axis2_suboptions.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis2_suboptions.py.
"""
import pytest  # noqa: F401

import test_axis2_suboptions as _src
from split_helpers import helpers_of
from axis2_suboptions_helpers import (
    _figures_of,
    _left,
    _served_doc,
    _spec,
    _y2)
from test_axis2_suboptions import DUAL_Y, ONE, _ORPHAN, _major, _one, _span_at


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_served_move_keeps_routing(self):
        import mode_parity_helpers as mp
        from bokeh.models import Select
        go = {"ylabel": "5000 10000, axis(2)", "yline": "6000, axis(2)",
              "yscale": "log axis(2)"}
        spec = _spec(DUAL_Y, go, filt="foreign, type(dropdown)")
        doc, _b, _s = _served_doc(spec)

        def profile(fig):
            return (type(_y2(fig)).__name__, _major(_y2(fig)),
                    _span_at(fig, 6000.0).y_range_name,
                    type(_left(fig)).__name__,
                    type(_left(fig).ticker).__name__)

        before = profile(_figures_of(doc.roots)[0])
        assert before == ("LogAxis", [5000.0, 10000.0], "y2", "LinearAxis",
                          before[4])
        w = [x for x in mp._widgets_of(doc) if isinstance(x, Select)][0]
        raw = [v for v, lab in w.options if lab == "Foreign"][0]
        mp._fire(w, raw)
        after = profile(_figures_of(doc.roots)[0])
        assert after == before
        saved, _ = _one("saved", DUAL_Y, go, filt="foreign, type(dropdown)")
        assert profile(saved) == after


class TestUnusedSecondAxisOptionsAreNamed(helpers_of(_src.TestUnusedSecondAxisOptionsAreNamed)):
    def test_served_note_is_raised_at_build_time(self):
        _doc, built, session = _served_doc(_spec(ONE, {"ylabel2": "5"}))
        assert _ORPHAN in built
        assert (built + session).count(_ORPHAN) == 1

    # Parametrized over both formats: written in test_axis2_suboptions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_orphan_note = _src.TestUnusedSecondAxisOptionsAreNamed.test_orphan_note


class TestTheFixtureIsPinned(helpers_of(_src.TestTheFixtureIsPinned)):
    # Parametrized over both formats: written in test_axis2_suboptions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_dash_draws_on_twoways_axis = _src.TestTheFixtureIsPinned.test_dash_draws_on_twoways_axis


class TestTheSecondAxisOptionsReachTheSecondAxis(helpers_of(_src.TestTheSecondAxisOptionsReachTheSecondAxis)):
    # Parametrized over both formats: written in test_axis2_suboptions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_add_is_drawn_on_ylabel2 = _src.TestTheSecondAxisOptionsReachTheSecondAxis.test_add_is_drawn_on_ylabel2
    test_axis1_and_unqualified_stay_first = _src.TestTheSecondAxisOptionsReachTheSecondAxis.test_axis1_and_unqualified_stay_first
    test_axis_spellings = _src.TestTheSecondAxisOptionsReachTheSecondAxis.test_axis_spellings
    test_axis_spellings_that_mean_axis_one = _src.TestTheSecondAxisOptionsReachTheSecondAxis.test_axis_spellings_that_mean_axis_one
    test_by_panels = _src.TestTheSecondAxisOptionsReachTheSecondAxis.test_by_panels
    test_date_primary_axis_line_on_y2 = _src.TestTheSecondAxisOptionsReachTheSecondAxis.test_date_primary_axis_line_on_y2
    test_extents = _src.TestTheSecondAxisOptionsReachTheSecondAxis.test_extents
    test_lone_second_axis = _src.TestTheSecondAxisOptionsReachTheSecondAxis.test_lone_second_axis
    test_merged_line_copies_split = _src.TestTheSecondAxisOptionsReachTheSecondAxis.test_merged_line_copies_split
    test_x_family = _src.TestTheSecondAxisOptionsReachTheSecondAxis.test_x_family
    test_ylabel_axis2 = _src.TestTheSecondAxisOptionsReachTheSecondAxis.test_ylabel_axis2
    test_yline_axis2 = _src.TestTheSecondAxisOptionsReachTheSecondAxis.test_yline_axis2
    test_yscale_log_axis2 = _src.TestTheSecondAxisOptionsReachTheSecondAxis.test_yscale_log_axis2
    test_ytick_axis2 = _src.TestTheSecondAxisOptionsReachTheSecondAxis.test_ytick_axis2
    test_ytitle_ax2_titles_the_second_axis = _src.TestTheSecondAxisOptionsReachTheSecondAxis.test_ytitle_ax2_titles_the_second_axis


class TestTheTitleRouteKeepsTheDefault(helpers_of(_src.TestTheTitleRouteKeepsTheDefault)):
    # Parametrized over both formats: written in test_axis2_suboptions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_unlabelled_title_restyled_through_the_route = _src.TestTheTitleRouteKeepsTheDefault.test_unlabelled_title_restyled_through_the_route
