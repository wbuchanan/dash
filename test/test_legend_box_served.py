"""The served application's tests of test_legend_box.py.

Split from test_legend_box.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_box.py.
"""
import pytest  # noqa: F401

import test_legend_box as _src
from split_helpers import helpers_of


class TestBexpandNamed(helpers_of(_src.TestBexpandNamed)):
    # Parametrized over both formats: written in test_legend_box.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_legend = _src.TestBexpandNamed.test_legend
    test_title_family = _src.TestBexpandNamed.test_title_family
    test_title_nobexpand_silent = _src.TestBexpandNamed.test_title_nobexpand_silent


class TestBmargin(helpers_of(_src.TestBmargin)):
    # Parametrized over both formats: written in test_legend_box.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_offset_adds = _src.TestBmargin.test_offset_adds
    test_scale = _src.TestBmargin.test_scale
    test_sides = _src.TestBmargin.test_sides


class TestKeyRowSymysize(helpers_of(_src.TestKeyRowSymysize)):
    # Parametrized over both formats: written in test_legend_box.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_cell = _src.TestKeyRowSymysize.test_by_cell
    test_large_marker = _src.TestKeyRowSymysize.test_large_marker
    test_line_or_area_beside_a_large_marker = _src.TestKeyRowSymysize.test_line_or_area_beside_a_large_marker
    test_lines = _src.TestKeyRowSymysize.test_lines
    test_markers = _src.TestKeyRowSymysize.test_markers
    test_mixed = _src.TestKeyRowSymysize.test_mixed


class TestKeyText(helpers_of(_src.TestKeyText)):
    # Parametrized over both formats: written in test_legend_box.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_alignment = _src.TestKeyText.test_alignment
    test_by_cell = _src.TestKeyText.test_by_cell
    test_frame_line = _src.TestKeyText.test_frame_line
    test_frames = _src.TestKeyText.test_frames
    test_key_row_one_em = _src.TestKeyText.test_key_row_one_em
    test_linegap = _src.TestKeyText.test_linegap
    test_linegap_between_lines_only = _src.TestKeyText.test_linegap_between_lines_only
    test_margin_reserved = _src.TestKeyText.test_margin_reserved
    test_native = _src.TestKeyText.test_native
    test_no_frame_without_box = _src.TestKeyText.test_no_frame_without_box
    test_no_note = _src.TestKeyText.test_no_note
    test_scheme_fill = _src.TestKeyText.test_scheme_fill


class TestLayout(helpers_of(_src.TestLayout)):
    # Parametrized over both formats: written in test_legend_box.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_cell = _src.TestLayout.test_by_cell
    test_offset = _src.TestLayout.test_offset
    test_region_styles = _src.TestLayout.test_region_styles
    test_showindex = _src.TestLayout.test_showindex
    test_style = _src.TestLayout.test_style
    test_width_height = _src.TestLayout.test_width_height


class TestMargins(helpers_of(_src.TestMargins)):
    # Parametrized over both formats: written in test_legend_box.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_legend_four_sides = _src.TestMargins.test_legend_four_sides
    test_legend_sides_scale = _src.TestMargins.test_legend_sides_scale
    test_text_margin = _src.TestMargins.test_text_margin
    test_textbox_forms = _src.TestMargins.test_textbox_forms


class TestNobox(helpers_of(_src.TestNobox)):
    # Parametrized over both formats: written in test_legend_box.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_changes_nothing = _src.TestNobox.test_changes_nothing


class TestTheRegionIsOpaque(helpers_of(_src.TestTheRegionIsOpaque)):
    # Parametrized over both formats: written in test_legend_box.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn_opaque = _src.TestTheRegionIsOpaque.test_drawn_opaque


class TestTitleBmargin(helpers_of(_src.TestTitleBmargin)):
    # Parametrized over both formats: written in test_legend_box.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_box_reserves_both_sides = _src.TestTitleBmargin.test_box_reserves_both_sides
    test_without_box = _src.TestTitleBmargin.test_without_box


class TestZyx2(helpers_of(_src.TestZyx2)):
    # Parametrized over both formats: written in test_legend_box.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_lines = _src.TestZyx2.test_lines
    test_markers = _src.TestZyx2.test_markers
    test_options_win = _src.TestZyx2.test_options_win
    test_stcolor = _src.TestZyx2.test_stcolor
