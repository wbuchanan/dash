"""The served application's tests of test_scheme_review_fixes.py.

Split from test_scheme_review_fixes.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_review_fixes.py.
"""
import pytest  # noqa: F401

import test_scheme_review_fixes as _src
from split_helpers import helpers_of

from test_scheme_review_fixes import (  # noqa: F401
    MODES, _figures, plot_for, tp)


@pytest.mark.parametrize("title, want", [
    ('"By"', "By"),
    ('"Sales & <returns>"', "Sales & <returns>"),
    ("T", "T"),
])
def test_both_modes_title_a_by_panel_the_same(title, want):
    """The served app html-escaped the RAW option, so ``title("By")`` was
    served as ``&quot;By&quot; -- Domestic``.  Bokeh draws a Title on
    the canvas: there is nothing to escape.  Flipped (WP-30 P1.15a):
    "<title> — Domestic" was wrong because twoway keeps the parsed title
    on every panel and draws the label as a row of its own."""
    from by_panel_probe import is_chrome, panel_label
    spec = tp._spec([plot_for("scatter")], {"scheme": "s2color"},
                    {"title": title, "by": "foreign"})
    titles = {}
    for mode in MODES:
        titles[mode] = sorted((f.title.text, panel_label(f))
                              for f in _figures(spec, mode)
                              if not is_chrome(f))
    assert titles["standalone"] == [(want, "Domestic"),
                                    (want, "Foreign")], titles
    assert titles["served"] == titles["standalone"], titles


class TestAxisLineWidth(helpers_of(_src.TestAxisLineWidth)):
    # Parametrized over both formats: written in test_scheme_review_fixes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_numeric_axisline_is_a_stata_linewidth_unit = _src.TestAxisLineWidth.test_a_numeric_axisline_is_a_stata_linewidth_unit
    test_a_shipped_schemes_axisline_width_is_on_every_axis = _src.TestAxisLineWidth.test_a_shipped_schemes_axisline_width_is_on_every_axis


class TestMarkColourIsForMarkers(helpers_of(_src.TestMarkColourIsForMarkers)):
    # Parametrized over both formats: written in test_scheme_review_fixes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_markers_take_p1markfill_and_segments_take_p1 = _src.TestMarkColourIsForMarkers.test_markers_take_p1markfill_and_segments_take_p1


class TestRowsAndColsAreAlternatives(helpers_of(_src.TestRowsAndColsAreAlternatives)):
    # Parametrized over both formats: written in test_scheme_review_fixes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_both_given_rows_wins = _src.TestRowsAndColsAreAlternatives.test_both_given_rows_wins
    test_cols_alone_frees_the_rows = _src.TestRowsAndColsAreAlternatives.test_cols_alone_frees_the_rows
    test_neither_given_keeps_the_schemes_columns = _src.TestRowsAndColsAreAlternatives.test_neither_given_keeps_the_schemes_columns
    test_rows_alone_frees_the_columns = _src.TestRowsAndColsAreAlternatives.test_rows_alone_frees_the_columns


class TestSidePanelLegendIsCentred(helpers_of(_src.TestSidePanelLegendIsCentred)):
    # Parametrized over both formats: written in test_scheme_review_fixes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_bare_direction_word_leaves_the_schemes_placement = _src.TestSidePanelLegendIsCentred.test_a_bare_direction_word_leaves_the_schemes_placement
    test_an_explicit_position_is_centred = _src.TestSidePanelLegendIsCentred.test_an_explicit_position_is_centred
    test_inside_placements_are_unchanged = _src.TestSidePanelLegendIsCentred.test_inside_placements_are_unchanged
    test_the_schemes_default_placement_is_centred = _src.TestSidePanelLegendIsCentred.test_the_schemes_default_placement_is_centred


class TestSidePanelLegendOrder(helpers_of(_src.TestSidePanelLegendOrder)):
    # Parametrized over both formats: written in test_scheme_review_fixes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_legend_precedes_every_label_and_follows_the_axis = _src.TestSidePanelLegendOrder.test_the_legend_precedes_every_label_and_follows_the_axis
