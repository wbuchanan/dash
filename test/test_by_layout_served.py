"""The served application's tests of test_by_layout.py.

Split from test_by_layout.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_layout.py.
"""
import pytest  # noqa: F401

import test_by_layout as _src
from split_helpers import helpers_of

pytestmark = pytest.mark.batch


class TestAspectArrayCentred(helpers_of(_src.TestAspectArrayCentred)):
    # Parametrized over both formats: written in test_by_layout.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_array_is_centred = _src.TestAspectArrayCentred.test_the_array_is_centred


class TestBeside(helpers_of(_src.TestBeside)):
    # Parametrized over both formats: written in test_by_layout.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_labels_beside = _src.TestBeside.test_labels_beside
    test_room_beside = _src.TestBeside.test_room_beside
    test_room_beside_left = _src.TestBeside.test_room_beside_left
    test_title_beside = _src.TestBeside.test_title_beside
    test_title_centred_on_the_plot_regions = _src.TestBeside.test_title_centred_on_the_plot_regions


class TestCombine(helpers_of(_src.TestCombine)):
    # Parametrized over both formats: written in test_by_layout.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_note = _src.TestCombine.test_no_note
    test_no_outer_axis_titles = _src.TestCombine.test_no_outer_axis_titles
    test_regions = _src.TestCombine.test_regions


class TestCompact(helpers_of(_src.TestCompact)):
    # Parametrized over both formats: written in test_by_layout.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bystyle_compact_fixture = _src.TestCompact.test_bystyle_compact_fixture
    test_compact_outlines = _src.TestCompact.test_compact_outlines
    test_style_wins = _src.TestCompact.test_style_wins


class TestCompactPanels(helpers_of(_src.TestCompactPanels)):
    # Parametrized over both formats: written in test_by_layout.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_panels_touch_and_are_outlined_as_the_axes = _src.TestCompactPanels.test_the_panels_touch_and_are_outlined_as_the_axes


class TestEqualPanels(helpers_of(_src.TestEqualPanels)):
    # Parametrized over both formats: written in test_by_layout.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_axis_cells = _src.TestEqualPanels.test_axis_cells
    test_frames_equal_across_a_row = _src.TestEqualPanels.test_frames_equal_across_a_row
    test_stacked_view_restores = _src.TestEqualPanels.test_stacked_view_restores


class TestFrameAspect(helpers_of(_src.TestFrameAspect)):
    # Parametrized over both formats: written in test_by_layout.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_hook = _src.TestFrameAspect.test_the_hook


class TestFrameAspectInChrome(helpers_of(_src.TestFrameAspectInChrome)):
    # Parametrized over both formats: written in test_by_layout.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_plot_regions_square = _src.TestFrameAspectInChrome.test_plot_regions_square


class TestOverhangs(helpers_of(_src.TestOverhangs)):
    # Parametrized over both formats: written in test_by_layout.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_end_labels_per_side = _src.TestOverhangs.test_end_labels_per_side
    test_ignored_under_by = _src.TestOverhangs.test_ignored_under_by


class TestSmallMargin(helpers_of(_src.TestSmallMargin)):
    # Parametrized over both formats: written in test_by_layout.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_array_grows = _src.TestSmallMargin.test_array_grows


class TestTheBandsAsTwoway(helpers_of(_src.TestTheBandsAsTwoway)):
    # Parametrized over both formats: written in test_by_layout.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_bands = _src.TestTheBandsAsTwoway.test_the_bands


class TestTheOuterAxisSpan(helpers_of(_src.TestTheOuterAxisSpan)):
    # Parametrized over both formats: written in test_by_layout.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_width_scale_reads_them = _src.TestTheOuterAxisSpan.test_the_width_scale_reads_them


class TestTheOuterYAxisSize(helpers_of(_src.TestTheOuterYAxisSize)):
    # Parametrized over both formats: written in test_by_layout.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_tick_labels_match_the_panels = _src.TestTheOuterYAxisSize.test_the_tick_labels_match_the_panels


# Parametrized over both formats: written in test_by_layout.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_beside_strips_as_twoway = _src.test_beside_strips_as_twoway
test_left_strips_as_twoway = _src.test_left_strips_as_twoway
test_panels_start_and_end_as_twoway = _src.test_panels_start_and_end_as_twoway
test_y_title_and_its_gap_as_twoway = _src.test_y_title_and_its_gap_as_twoway
