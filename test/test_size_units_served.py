"""The served application's tests of test_size_units.py.

Split from test_size_units.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_size_units.py.
"""
import pytest  # noqa: F401

import test_size_units as _src
from split_helpers import helpers_of
from size_units_helpers import _is_figure
from test_size_units import (
    _OFFSET_PARAMS,
    _SIZE_PARAMS,
    _every_probe,
    _sizes,
    dr,
    render_models,
    warnings)

pytestmark = pytest.mark.batch


class TestBothModesAfterAMove(helpers_of(_src.TestBothModesAfterAMove)):
    def test_sizes_survive_a_move(self, tmp_path):
        from served_linked_views_helpers import _served_doc, _fire
        from adversarial_matrix_helpers import _write_inputs
        graph = {"plots": [
            {"type": "scatter", "yvar": "mpg", "xvar": "weight",
             "options": {"msize": "large"}},
            {"type": "scatter", "yvar": "price", "xvar": "weight",
             "options": {"mlabel": "foreign", "mlabgap": "5",
                         "yaxis": "2"}}],
            "graph_options": {"name": "g1", "title": '"T", size(*2)',
                              "ylabel": ", labsize(5)",
                              "legend": "size(large)"},
            "if_expr": "", "in_expr": ""}
        spec = {"graphs": [graph], "kpis": [],
                "build_options": {"layout": "auto", "link": "", "theme": "",
                                  "title": "", "subtitle": "",
                                  "filter": "weight, type(range)",
                                  "registry": "g1"}}
        doc = _served_doc(tmp_path, spec)
        [fig] = [m for root in doc.roots for m in root.references()
                 if _is_figure(m)]
        before = _sizes(fig)
        _fire(doc, "weight", (2000.0, 3500.0))
        assert _sizes(fig) == before
        sp, dp = _write_inputs(tmp_path, spec)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = dr.DashRenderer(sp, dp)
            render_models(r)
        [saved] = list(r.figures.values())
        assert _sizes(saved) == before
        # twoway's values: msize(large) 2.4306 units, the second layer's
        # label (medium marker) radius 2.933 + 5 units 19.2 px, title 2 x
        # 14pt, labsize(5) 14.4pt, legend large 14pt.
        assert before["markers"][0] == pytest.approx(9.3335, abs=1e-3)
        [lab] = before["labels"]
        assert lab[0] == pytest.approx(22.133, abs=0.01)
        assert before["title"] == "28pt"
        assert before["ticks"][0] == "14.4pt"
        assert before["legend"] and set(before["legend"]) == {"14pt"}


class TestStataRatios(helpers_of(_src.TestStataRatios)):
    @pytest.mark.parametrize("mode,group", _SIZE_PARAMS)
    def test_sizes(self, mode, group, tmp_path):
        """Every size probe of the group; the failing probe ids are listed
        together."""
        _every_probe(group, self._one_size, mode, tmp_path)

    @pytest.mark.parametrize("mode,group", _OFFSET_PARAMS)
    def test_label_offsets(self, mode, group, tmp_path):
        """Every label-offset probe of the group, listed together on
        failure."""
        _every_probe(group, self._one_offset, mode, tmp_path)


class TestAbsoluteUnitsFollowTheSchemesReference(helpers_of(_src.TestAbsoluteUnitsFollowTheSchemesReference)):
    # Parametrized over both formats: written in test_size_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_title_and_marker = _src.TestAbsoluteUnitsFollowTheSchemesReference.test_title_and_marker


class TestEmptyOptionsChangeNothing(helpers_of(_src.TestEmptyOptionsChangeNothing)):
    # Parametrized over both formats: written in test_size_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_label_options = _src.TestEmptyOptionsChangeNothing.test_label_options
    test_marker_options = _src.TestEmptyOptionsChangeNothing.test_marker_options


class TestExplicitKeywordEqualsSchemeDefault(helpers_of(_src.TestExplicitKeywordEqualsSchemeDefault)):
    # Parametrized over both formats: written in test_size_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_scheme = _src.TestExplicitKeywordEqualsSchemeDefault.test_each_scheme


class TestExplicitMarkerSizes(helpers_of(_src.TestExplicitMarkerSizes)):
    # Parametrized over both formats: written in test_size_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_medium_equals_the_default = _src.TestExplicitMarkerSizes.test_medium_equals_the_default
    test_negative_or_zero_draws_the_smallest_ring_silently = _src.TestExplicitMarkerSizes.test_negative_or_zero_draws_the_smallest_ring_silently
    test_numbers_units_and_star = _src.TestExplicitMarkerSizes.test_numbers_units_and_star
    test_star_doubles_the_schemes_default = _src.TestExplicitMarkerSizes.test_star_doubles_the_schemes_default


class TestExplicitTextSizes(helpers_of(_src.TestExplicitTextSizes)):
    # Parametrized over both formats: written in test_size_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_axis_titles_subtitle_note_and_axis_two = _src.TestExplicitTextSizes.test_axis_titles_subtitle_note_and_axis_two
    test_labsize = _src.TestExplicitTextSizes.test_labsize
    test_legend_size = _src.TestExplicitTextSizes.test_legend_size
    test_mlabsize = _src.TestExplicitTextSizes.test_mlabsize
    test_the_colour_key = _src.TestExplicitTextSizes.test_the_colour_key
    test_title_large_is_the_heading = _src.TestExplicitTextSizes.test_title_large_is_the_heading
    test_title_numbers_units_and_star = _src.TestExplicitTextSizes.test_title_numbers_units_and_star


class TestMarkerLabelsFromTheMarkerEdge(helpers_of(_src.TestMarkerLabelsFromTheMarkerEdge)):
    # Parametrized over both formats: written in test_size_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_clock = _src.TestMarkerLabelsFromTheMarkerEdge.test_every_clock
    test_no_marker_types = _src.TestMarkerLabelsFromTheMarkerEdge.test_no_marker_types
    test_the_gap_is_from_the_edge = _src.TestMarkerLabelsFromTheMarkerEdge.test_the_gap_is_from_the_edge
    test_the_radius_follows_msize = _src.TestMarkerLabelsFromTheMarkerEdge.test_the_radius_follows_msize
    test_under_stcolor = _src.TestMarkerLabelsFromTheMarkerEdge.test_under_stcolor


class TestTheDefaultSizes(helpers_of(_src.TestTheDefaultSizes)):
    # Parametrized over both formats: written in test_size_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_default_marker = _src.TestTheDefaultSizes.test_the_default_marker


class TestTheReferenceStamp(helpers_of(_src.TestTheReferenceStamp)):
    # Parametrized over both formats: written in test_size_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_figure_carries_it = _src.TestTheReferenceStamp.test_every_figure_carries_it


class TestUnknownNamesDrawMedium(helpers_of(_src.TestUnknownNamesDrawMedium)):
    # Parametrized over both formats: written in test_size_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_markers = _src.TestUnknownNamesDrawMedium.test_markers
    test_text_and_gaps = _src.TestUnknownNamesDrawMedium.test_text_and_gaps
