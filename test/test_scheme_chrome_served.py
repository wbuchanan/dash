"""The served application's tests of test_scheme_chrome.py.

Split from test_scheme_chrome.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_chrome.py.
"""
import pytest  # noqa: F401

import test_scheme_chrome as _src
from split_helpers import helpers_of
from test_scheme_chrome import _FULL, _chrome_summary, _spec
import mode_parity_helpers as tp  # noqa: E402

pytestmark = pytest.mark.release


class TestChromeAfterAMove(helpers_of(_src.TestChromeAfterAMove)):
    @pytest.mark.parametrize("scheme", ["s2color", "economist"])
    def test_the_served_chrome_is_unchanged_after_a_move(self, scheme):
        spec = _spec(scheme, _FULL)
        spec["build_options"]["filter"] = "foreign"
        doc, _ = tp._served(spec)
        from bokeh.plotting import figure as _f
        before = [_chrome_summary(f) for root in doc.roots
                  for f in root.select({"type": _f})]
        widgets = [w for w in tp._widgets_of(doc)
                   if type(w).__name__ == "Select"]
        assert widgets
        w = widgets[0]
        tp._fire(w, w.options[-1][0] if isinstance(w.options[-1], tuple)
                 else w.options[-1])
        after = [_chrome_summary(f) for root in doc.roots
                 for f in root.select({"type": _f})]
        assert before and before == after


class TestAxisTitlesAreUpright(helpers_of(_src.TestAxisTitlesAreUpright)):
    # Parametrized over both formats: written in test_scheme_chrome.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_second_axis_titles_are_normal = _src.TestAxisTitlesAreUpright.test_second_axis_titles_are_normal
    test_x_and_y_titles_are_normal = _src.TestAxisTitlesAreUpright.test_x_and_y_titles_are_normal


class TestEconomistAxes(helpers_of(_src.TestEconomistAxes)):
    # Parametrized over both formats: written in test_scheme_chrome.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_axis_two_is_left_with_line_and_inward_ticks = _src.TestEconomistAxes.test_axis_two_is_left_with_line_and_inward_ticks
    test_s2colors_axis_two_stays_right = _src.TestEconomistAxes.test_s2colors_axis_two_stays_right
    test_the_y_axis_is_right_without_line_or_ticks = _src.TestEconomistAxes.test_the_y_axis_is_right_without_line_or_ticks
    test_ylabel2_reaches_the_left_axis_two = _src.TestEconomistAxes.test_ylabel2_reaches_the_left_axis_two


class TestEveryShippedSchemeDrawsItsChrome(helpers_of(_src.TestEveryShippedSchemeDrawsItsChrome)):
    # Parametrized over both formats: written in test_scheme_chrome.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_matches_twoway = _src.TestEveryShippedSchemeDrawsItsChrome.test_matches_twoway
    test_the_extra_probes = _src.TestEveryShippedSchemeDrawsItsChrome.test_the_extra_probes


class TestGridPattern(helpers_of(_src.TestGridPattern)):
    # Parametrized over both formats: written in test_scheme_chrome.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_s2colors_grid_is_solid = _src.TestGridPattern.test_s2colors_grid_is_solid
    test_stcolors_grid_is_dashed = _src.TestGridPattern.test_stcolors_grid_is_dashed
    test_xlabel_grid_keeps_the_schemes_pattern = _src.TestGridPattern.test_xlabel_grid_keeps_the_schemes_pattern


class TestTextboxesSitAtTheirClock(helpers_of(_src.TestTextboxesSitAtTheirClock)):
    # Parametrized over both formats: written in test_scheme_chrome.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_economists_note_is_in_the_title_band = _src.TestTextboxesSitAtTheirClock.test_economists_note_is_in_the_title_band
    test_economists_subtitle_and_caption_are_left = _src.TestTextboxesSitAtTheirClock.test_economists_subtitle_and_caption_are_left
    test_note_and_caption_are_left_titles_below_note_first = _src.TestTextboxesSitAtTheirClock.test_note_and_caption_are_left_titles_below_note_first
    test_the_legend_stays_nearest_the_plot = _src.TestTextboxesSitAtTheirClock.test_the_legend_stays_nearest_the_plot
    test_the_subtitle_is_a_centred_title_above = _src.TestTextboxesSitAtTheirClock.test_the_subtitle_is_a_centred_title_above
    test_the_texts_are_canvas_text_as_typed = _src.TestTextboxesSitAtTheirClock.test_the_texts_are_canvas_text_as_typed


class TestTheTitleIsTheHeadingBox(helpers_of(_src.TestTheTitleIsTheHeadingBox)):
    # Parametrized over both formats: written in test_scheme_chrome.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_by_panel_title_is_not_bold_and_centred = _src.TestTheTitleIsTheHeadingBox.test_a_by_panel_title_is_not_bold_and_centred
    test_an_explicit_size_and_colour_still_win = _src.TestTheTitleIsTheHeadingBox.test_an_explicit_size_and_colour_still_win
    test_economists_title_is_left_and_not_bold = _src.TestTheTitleIsTheHeadingBox.test_economists_title_is_left_and_not_bold
    test_the_title_is_centred_and_not_bold = _src.TestTheTitleIsTheHeadingBox.test_the_title_is_centred_and_not_bold


class TestTickGeometry(helpers_of(_src.TestTickGeometry)):
    # Parametrized over both formats: written in test_scheme_chrome.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_xtick_only_position_looks_like_a_major_tick = _src.TestTickGeometry.test_an_xtick_only_position_looks_like_a_major_tick
    test_economists_x_ticks_point_inward = _src.TestTickGeometry.test_economists_x_ticks_point_inward
    test_s1rcolors_ticks_are_white = _src.TestTickGeometry.test_s1rcolors_ticks_are_white
    test_the_tick_width_is_linewidth_tick = _src.TestTickGeometry.test_the_tick_width_is_linewidth_tick
    test_ticks_are_the_schemes_length_outside = _src.TestTickGeometry.test_ticks_are_the_schemes_length_outside


class TestTickLabelAngle(helpers_of(_src.TestTickLabelAngle)):
    # Parametrized over both formats: written in test_scheme_chrome.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_explicit_horizontal_angle_wins = _src.TestTickLabelAngle.test_an_explicit_horizontal_angle_wins
    test_s2colors_y_labels_are_vertical = _src.TestTickLabelAngle.test_s2colors_y_labels_are_vertical
    test_stcolors_y_labels_stay_level = _src.TestTickLabelAngle.test_stcolors_y_labels_stay_level
