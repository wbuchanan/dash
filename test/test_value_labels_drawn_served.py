"""The served application's tests of test_value_labels_drawn.py.

Split from test_value_labels_drawn.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_value_labels_drawn.py.
"""
import pytest  # noqa: F401

import test_value_labels_drawn as _src
from split_helpers import helpers_of
from test_value_labels_drawn import (
    _MODES,
    _figures,
    _hover_rows,
    _rep_frame,
    _sc)
import mode_parity_helpers as tp  # noqa: E402


class TestHoverShowsValueLabels(helpers_of(_src.TestHoverShowsValueLabels)):
    def test_hover_foreign_shows_domestic_and_foreign(self):
        for fig in self._both({"hover": "foreign"}):
            rows = _hover_rows(fig)[0]
            assert "@{__dash_hover_foreign}" in [v for _k, v in rows], rows
            src = fig.renderers[0].data_source
            assert src.data["__dash_hover_foreign"][:2] == ["Domestic",
                                                            "Foreign"]

    def test_the_column_is_on_every_source_the_tooltip_attaches_to(self):
        for fig in self._both({"hover": "foreign"},
                              [tp.plot_for("scatter"), tp.plot_for("bar")]):
            from bokeh.models import HoverTool
            for t in [t for t in fig.tools if isinstance(t, HoverTool)]:
                fields = [v for _k, v in t.tooltips]
                if "@{__dash_hover_foreign}" not in fields:
                    continue
                for r in t.renderers:
                    assert "__dash_hover_foreign" in r.data_source.data

    def test_a_hostile_value_label_is_data(self, tmp_path):
        bad = "<img src=x onerror=alert(1)>"
        df, _vl, _n = _rep_frame()
        vl = {"origin": {"0": bad, "1": "ok"}}
        for mode in _MODES:
            fig = _figures(mode, tmp_path, df, [_sc()], {"hover": "foreign"},
                           value_labels=vl,
                           label_names={"foreign": "origin"})[0]
            fields = [v for rows in _hover_rows(fig) for _k, v in rows]
            assert not [f for f in fields if "{safe}" in f]
            assert bad in fig.renderers[0].data_source.data[
                "__dash_hover_foreign"]

    def test_the_parity_cases_with_hover_foreign(self):
        saved, served = self._both({"hover": "foreign"},
                                   [tp.plot_for("bar")])
        assert _hover_rows(saved) == _hover_rows(served)
        a = saved.renderers[0].data_source.data["__dash_hover_foreign"]
        b = served.renderers[0].data_source.data["__dash_hover_foreign"]
        assert list(a) == list(b)


class TestValueLabelsOnAxes(helpers_of(_src.TestValueLabelsOnAxes)):
    # Parametrized over both formats: written in test_value_labels_drawn.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_panels_each_carry_the_overrides = _src.TestValueLabelsOnAxes.test_by_panels_each_carry_the_overrides
    test_val_is_the_minimum_abbreviation = _src.TestValueLabelsOnAxes.test_val_is_the_minimum_abbreviation
    test_valuelabel_draws_the_label_set = _src.TestValueLabelsOnAxes.test_valuelabel_draws_the_label_set
    test_without_valuelabel_nothing_changes = _src.TestValueLabelsOnAxes.test_without_valuelabel_nothing_changes
    test_y_options_map_through_the_first_y_variable = _src.TestValueLabelsOnAxes.test_y_options_map_through_the_first_y_variable
    test_ylabel2_maps_through_the_second_axis_layer = _src.TestValueLabelsOnAxes.test_ylabel2_maps_through_the_second_axis_layer
