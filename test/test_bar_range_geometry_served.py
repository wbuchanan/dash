"""The served application's tests of test_bar_range_geometry.py.

Split from test_bar_range_geometry.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_bar_range_geometry.py.
"""
import pytest  # noqa: F401

import test_bar_range_geometry as _src
from split_helpers import helpers_of
from bar_range_geometry_helpers import _DROPDOWN, _write
from test_bar_range_geometry import _caps, dr, os, plot_for, tp, tsfl, warnings


class TestTheWidthHoldsAcrossAMove(helpers_of(_src.TestTheWidthHoldsAcrossAMove)):
    def test_served(self):
        for t in ("bar", "rbar"):
            spec = tp._spec([plot_for(t)], {"filter": _DROPDOWN})
            figs, _ = tp._served_after_move(spec, ("Select", "Foreign"))
            widths = [g["coords"].get("width") for f in figs
                      for g in f["glyphs"] if g["type"] == "VBar"]
            assert widths == [("value", 1.0)], (t, widths)


class TestRcapCapsAreScreenUnits(helpers_of(_src.TestRcapCapsAreScreenUnits)):
    def test_the_caps_are_unchanged_by_a_move(self):
        spec = tp._spec([plot_for("rcap", {"msize": "large"})],
                        {"filter": _DROPDOWN})
        r = tsfl._render(spec)
        caps = _caps(r.figures.values())
        before = [float(c.glyph.size) for c in caps]
        tsfl._move(r, tsfl._MOVES[0][2])
        assert [float(c.glyph.size) for c in caps] == before
        figs, _ = tp._served_after_move(spec, ("Select", "Foreign"))
        served = [g["size"] for f in figs for g in f["glyphs"]
                  if g["type"] == "Scatter" and g["marker"] == "dash"]
        assert len(served) == 2 and all(
            float(v) == pytest.approx(before[0]) for v in served), served

    # Parametrized over both formats: written in test_bar_range_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_caps_are_dash_markers = _src.TestRcapCapsAreScreenUnits.test_caps_are_dash_markers
    test_the_cap_is_a_marker_of_its_msize = _src.TestRcapCapsAreScreenUnits.test_the_cap_is_a_marker_of_its_msize
    test_the_caps_take_the_p_line_colour = _src.TestRcapCapsAreScreenUnits.test_the_caps_take_the_p_line_colour
    test_the_default_is_the_schemes_symbol_size = _src.TestRcapCapsAreScreenUnits.test_the_default_is_the_schemes_symbol_size


class TestTheSpacingMachineryIsGone(helpers_of(_src.TestTheSpacingMachineryIsGone)):
    def test_the_served_app_holds_no_geometry_copier(self, tmp_path):
        sp, dp = _write(tmp_path, tp._spec([plot_for("bar")],
                                           {"filter": _DROPDOWN}), tp._DF)
        ap = os.path.join(str(tmp_path), "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            assert "_dash_copy_redraw_geometry" not in fh.read()
        assert not hasattr(dr, "_dash_copy_redraw_geometry")

    # Parametrized over both formats: written in test_bar_range_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_mapper_tags_a_source = _src.TestTheSpacingMachineryIsGone.test_no_mapper_tags_a_source


class TestBarIsOneXUnit(helpers_of(_src.TestBarIsOneXUnit)):
    # Parametrized over both formats: written in test_bar_range_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_width_is_twoways = _src.TestBarIsOneXUnit.test_the_width_is_twoways


class TestBarwidthOnADateAxis(helpers_of(_src.TestBarwidthOnADateAxis)):
    # Parametrized over both formats: written in test_bar_range_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_period_bar_spans_its_period = _src.TestBarwidthOnADateAxis.test_a_period_bar_spans_its_period
    test_rbar_on_a_period_axis = _src.TestBarwidthOnADateAxis.test_rbar_on_a_period_axis
    test_tc_is_a_millisecond = _src.TestBarwidthOnADateAxis.test_tc_is_a_millisecond
    test_td_barwidth_is_days = _src.TestBarwidthOnADateAxis.test_td_barwidth_is_days
    test_td_default_is_a_day = _src.TestBarwidthOnADateAxis.test_td_default_is_a_day


class TestRbarReadsBarwidth(helpers_of(_src.TestRbarReadsBarwidth)):
    # Parametrized over both formats: written in test_bar_range_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_note = _src.TestRbarReadsBarwidth.test_no_note
    test_the_option_is_drawn = _src.TestRbarReadsBarwidth.test_the_option_is_drawn


class TestRcapsymDrawsNoCaps(helpers_of(_src.TestRcapsymDrawsNoCaps)):
    # Parametrized over both formats: written in test_bar_range_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_spine_and_two_markers = _src.TestRcapsymDrawsNoCaps.test_spine_and_two_markers
    test_the_markers_take_the_schemes_size = _src.TestRcapsymDrawsNoCaps.test_the_markers_take_the_schemes_size


class TestTheBaseAfterAMove(helpers_of(_src.TestTheBaseAfterAMove)):
    # Parametrized over both formats: written in test_bar_range_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_move_and_back = _src.TestTheBaseAfterAMove.test_move_and_back


class TestTheBaseOnADateAxis(helpers_of(_src.TestTheBaseOnADateAxis)):
    # Parametrized over both formats: written in test_bar_range_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_default_base_is_1960_clamped = _src.TestTheBaseOnADateAxis.test_the_default_base_is_1960_clamped


class TestTheDefaultBaseIsTwoways(helpers_of(_src.TestTheDefaultBaseIsTwoways)):
    # Parametrized over both formats: written in test_bar_range_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_auto = _src.TestTheDefaultBaseIsTwoways.test_auto
    test_every_case = _src.TestTheDefaultBaseIsTwoways.test_every_case


class TestTheTooltipsAreUnchanged(helpers_of(_src.TestTheTooltipsAreUnchanged)):
    # Parametrized over both formats: written in test_bar_range_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_fields = _src.TestTheTooltipsAreUnchanged.test_the_fields
