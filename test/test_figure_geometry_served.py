"""The served application's tests of test_figure_geometry.py.

Split from test_figure_geometry.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_figure_geometry.py.
"""
import pytest  # noqa: F401

import test_figure_geometry as _src
from split_helpers import helpers_of
from figure_geometry_helpers import _truth
from test_figure_geometry import _MODES, _ONE, tbk


class TestSizeUnits(helpers_of(_src.TestSizeUnits)):
    @pytest.mark.parametrize("key", ["U_abc", "U_10CMup"])
    def test_a_word_is_passed_on(self, key):
        import re
        import warnings
        row = _truth()[key]
        assert row["rc"] == 0 and row["inches"] == [7.5, 4.5], row
        opt, val = re.search(r"([xy]size)\((.*)\)$", row["command"]).groups()
        for mode in _MODES:
            spec = tbk._spec([tbk._graph("g1", _ONE, {opt: val},
                                         title=False)], scheme="stcolor")
            roots, notes, _ = tbk._build(mode, spec)
            figs = [m for r in roots for m in r.references()
                    if type(m).__name__ == "figure"]
            # The scheme's size: the graph stretches at its shape.
            assert figs[0].sizing_mode != "fixed", mode
            # Flipped (WP-49 LT-25): the note is twoway's graphsize note,
            # naming the value (noted_option_truth.json lt25 xsize_abc).
            assert any("named style %s not found in class graphsize" % val
                       in n for n in notes), (mode, notes)


class TestFxFy(helpers_of(_src.TestFxFy)):
    # Parametrized over both formats: written in test_figure_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_array = _src.TestFxFy.test_by_array
    test_frame = _src.TestFxFy.test_frame


class TestGraphRegion(helpers_of(_src.TestGraphRegion)):
    # Parametrized over both formats: written in test_figure_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_linked_graph_with_its_own_if = _src.TestGraphRegion.test_a_linked_graph_with_its_own_if
    test_the_margin_box = _src.TestGraphRegion.test_the_margin_box


class TestGraphRegionOutline(helpers_of(_src.TestGraphRegionOutline)):
    # Parametrized over both formats: written in test_figure_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_box_margin = _src.TestGraphRegionOutline.test_the_box_margin
    test_the_outline = _src.TestGraphRegionOutline.test_the_outline


class TestInnerBox(helpers_of(_src.TestInnerBox)):
    # Parametrized over both formats: written in test_figure_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_graph_line_alignment = _src.TestInnerBox.test_the_graph_line_alignment
    test_the_inner_fill = _src.TestInnerBox.test_the_inner_fill
    test_the_inner_line = _src.TestInnerBox.test_the_inner_line


class TestNoBokehBorder(helpers_of(_src.TestNoBokehBorder)):
    # Parametrized over both formats: written in test_figure_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_min_border = _src.TestNoBokehBorder.test_min_border


class TestOnePicture(helpers_of(_src.TestOnePicture)):
    # Parametrized over both formats: written in test_figure_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_one_toolbar = _src.TestOnePicture.test_one_toolbar


class TestPlotLineAlign(helpers_of(_src.TestPlotLineAlign)):
    # Parametrized over both formats: written in test_figure_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_models = _src.TestPlotLineAlign.test_the_models


class TestPlotMargin(helpers_of(_src.TestPlotMargin)):
    # Parametrized over both formats: written in test_figure_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_share_of_the_frame = _src.TestPlotMargin.test_the_share_of_the_frame


class TestTheThreeCases(helpers_of(_src.TestTheThreeCases)):
    # Parametrized over both formats: written in test_figure_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_aspectratio_alone_shapes_the_plot_region = _src.TestTheThreeCases.test_aspectratio_alone_shapes_the_plot_region
    test_box = _src.TestTheThreeCases.test_box
    test_by_box = _src.TestTheThreeCases.test_by_box
    test_no_band = _src.TestTheThreeCases.test_no_band


class TestTitleRoom(helpers_of(_src.TestTitleRoom)):
    # Parametrized over both formats: written in test_figure_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_room_is_twoways = _src.TestTitleRoom.test_the_room_is_twoways
