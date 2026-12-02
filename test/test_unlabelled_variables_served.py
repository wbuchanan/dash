"""The served application's tests of test_unlabelled_variables.py.

Split from test_unlabelled_variables.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_unlabelled_variables.py.
"""
import pytest  # noqa: F401

import test_unlabelled_variables as _src
from split_helpers import helpers_of
from unlabelled_variables_helpers import _filter, _spec, _write_data
from test_unlabelled_variables import (
    _app_module,
    _build,
    _dashboard,
    _fire,
    _key,
    _one,
    _profile,
    _saved,
    _sc,
    _served,
    _widget_titles,
    re)


class TestBothModesNameAnUnlabelledVariable(helpers_of(_src.TestBothModesNameAnUnlabelledVariable)):
    def test_the_modes_agree(self, tmp_path):
        dp = _write_data(tmp_path)
        spec = _dashboard()
        saved = _saved(tmp_path, spec, dp)
        served = _served(tmp_path, spec, dp)
        a = sorted(_profile("saved", saved), key=_key)
        b = sorted(_profile("served", served), key=_key)
        assert len(a) == 5
        assert a == b
        assert _widget_titles("saved", saved) == \
            _widget_titles("served", served) == ["g", "x"]

    # Parametrized over both formats: written in test_unlabelled_variables.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_colour_key_is_titled_by_name = _src.TestBothModesNameAnUnlabelledVariable.test_a_colour_key_is_titled_by_name
    test_a_computed_layer_never_names_an_unrelated_variable = _src.TestBothModesNameAnUnlabelledVariable.test_a_computed_layer_never_names_an_unrelated_variable
    test_a_date_axis_is_titled_by_name = _src.TestBothModesNameAnUnlabelledVariable.test_a_date_axis_is_titled_by_name
    test_a_fit_beside_data_keys_the_data_by_name = _src.TestBothModesNameAnUnlabelledVariable.test_a_fit_beside_data_keys_the_data_by_name
    test_a_label_of_blanks_is_drawn_blank = _src.TestBothModesNameAnUnlabelledVariable.test_a_label_of_blanks_is_drawn_blank
    test_a_mixed_graph_uses_label_or_name = _src.TestBothModesNameAnUnlabelledVariable.test_a_mixed_graph_uses_label_or_name
    test_a_range_tooltip_names_both_ends = _src.TestBothModesNameAnUnlabelledVariable.test_a_range_tooltip_names_both_ends
    test_axis_titles_are_the_names = _src.TestBothModesNameAnUnlabelledVariable.test_axis_titles_are_the_names
    test_by_panels_title_axes_by_name = _src.TestBothModesNameAnUnlabelledVariable.test_by_panels_title_axes_by_name
    test_filter_widgets_are_titled_by_name = _src.TestBothModesNameAnUnlabelledVariable.test_filter_widgets_are_titled_by_name
    test_histogram_titles_and_bin_row_name_the_variable = _src.TestBothModesNameAnUnlabelledVariable.test_histogram_titles_and_bin_row_name_the_variable
    test_legend_keys_are_the_names = _src.TestBothModesNameAnUnlabelledVariable.test_legend_keys_are_the_names
    test_legend_on_keys_a_single_layer_by_name = _src.TestBothModesNameAnUnlabelledVariable.test_legend_on_keys_a_single_layer_by_name
    test_tooltip_rows_name_the_variables = _src.TestBothModesNameAnUnlabelledVariable.test_tooltip_rows_name_the_variables
    test_univariate_keys_follow_twoway = _src.TestBothModesNameAnUnlabelledVariable.test_univariate_keys_follow_twoway


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_served_names_survive_a_move(self, tmp_path):
        """Flipped (WP-30 P1.16): a y title 'y' was wrong because twoway
        draws none when the layers' labels differ (series_label_truth.json
        M08)."""
        spec = _spec([("g1", [_sc(), _sc("y2")], {"hover": "z"})],
                     filters=[_filter("x", "range")])
        doc = _build("served", tmp_path, spec)
        before = _profile("served", doc)
        assert before[0]["x"] == ["x"] and before[0]["y"] == [None]
        assert before[0]["legend"] == ["y", "y2"]
        _fire(doc, "x", (4.0, 24.0))
        assert _profile("served", doc) == before
        assert _widget_titles("served", doc) == ["x"]


class TestTheServedCopy(helpers_of(_src.TestTheServedCopy)):
    def test_the_app_defines_the_helpers(self, tmp_path):
        dp = _write_data(tmp_path)
        _mod, ap = _app_module(tmp_path, _one([_sc()]), dp)
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        for name in ("_dash_var_label", "_dash_clean_var_labels",
                     "_dash_filter_base_title"):
            assert f"def {name}(" in src, name
        assert re.search(r"var_labels = _dash_clean_var_labels\(", src)


class TestMalformedLabels(helpers_of(_src.TestMalformedLabels)):
    # Parametrized over both formats: written in test_unlabelled_variables.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_build_draws_names = _src.TestMalformedLabels.test_the_build_draws_names
