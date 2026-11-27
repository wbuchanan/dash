"""The served application's tests of test_axis_format_fallback.py.

Split from test_axis_format_fallback.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis_format_fallback.py.
"""
import pytest  # noqa: F401

import test_axis_format_fallback as _src
from split_helpers import helpers_of
from test_axis_format_fallback import (  # noqa: F401
    CustomJSTickFormatter, RangeSlider, _STORE, _figs, _fire, _fmts,
    _frame, _graph, _sc, _writer, build, spec_of)

pytestmark = pytest.mark.batch


class TestAfterAMove(helpers_of(_src.TestAfterAMove)):
    def test_formatters_survive_a_move(self):
        graphs = [_graph("g", [_sc("mpg", "weight"),
                               _sc("price", "weight", yaxis="2")])]
        spec = spec_of(graphs, filters="weight, type(range)",
                       formats=_fmts())
        b = build("served", spec, df=_frame(), storage=_STORE)
        (fig,) = _figs(b)
        before = {s: dict(_writer(fig, s).args) for s in ("x", "y", "y2")}
        ws = [m for m in b.models if isinstance(m, RangeSlider)]
        assert ws, "no range slider"
        _fire(ws[0], (2000.0, 3000.0))
        figs = [m for r in b.obj.roots for m in r.references()
                if type(m).__name__ == "figure"]
        for f in figs:
            assert {s: dict(_writer(f, s).args)
                    for s in ("x", "y", "y2")} == before
        saved = build("standalone", spec, df=_frame(), storage=_STORE)
        for m in saved.models:
            code = getattr(m, "code", None)
            if isinstance(code, str) and not isinstance(
                    m, CustomJSTickFormatter):
                assert ".formatter" not in code, type(m).__name__


class TestAgainstTwoway(helpers_of(_src.TestAgainstTwoway)):
    # Parametrized over both formats: written in test_axis_format_fallback.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_axis_text = _src.TestAgainstTwoway.test_the_axis_text


class TestDefaultTicks(helpers_of(_src.TestDefaultTicks)):
    # Parametrized over both formats: written in test_axis_format_fallback.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_rule_or_list_keeps_the_fallback = _src.TestDefaultTicks.test_a_rule_or_list_keeps_the_fallback
    test_each_display_format_reaches_a_default_axis = _src.TestDefaultTicks.test_each_display_format_reaches_a_default_axis
    test_every_by_panel = _src.TestDefaultTicks.test_every_by_panel
    test_log_axis_writes_the_help_examples_commas = _src.TestDefaultTicks.test_log_axis_writes_the_help_examples_commas


class TestExplicitFormat(helpers_of(_src.TestExplicitFormat)):
    # Parametrized over both formats: written in test_axis_format_fallback.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_date_format_on_a_numeric_axis = _src.TestExplicitFormat.test_date_format_on_a_numeric_axis
    test_date_picture_on_a_date_axis = _src.TestExplicitFormat.test_date_picture_on_a_date_axis
    test_numeric_format_on_a_date_axis_writes_the_stata_value = _src.TestExplicitFormat.test_numeric_format_on_a_date_axis_writes_the_stata_value


class TestLabelsAndFormat(helpers_of(_src.TestLabelsAndFormat)):
    # Parametrized over both formats: written in test_axis_format_fallback.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_unlabelled_ticks_beside_text_labels_use_the_format = _src.TestLabelsAndFormat.test_unlabelled_ticks_beside_text_labels_use_the_format


class TestLayerTypes(helpers_of(_src.TestLayerTypes)):
    # Parametrized over both formats: written in test_axis_format_fallback.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_axis_takes_the_serset_columns_format = _src.TestLayerTypes.test_the_axis_takes_the_serset_columns_format


class TestSecondAxis(helpers_of(_src.TestSecondAxis)):
    # Parametrized over both formats: written in test_axis_format_fallback.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_date_y2_is_left_alone = _src.TestSecondAxis.test_a_date_y2_is_left_alone
    test_explicit_axis2_format = _src.TestSecondAxis.test_explicit_axis2_format
    test_ylabel2_absent_takes_the_layers_format = _src.TestSecondAxis.test_ylabel2_absent_takes_the_layers_format


class TestTeXInTickLabels(helpers_of(_src.TestTeXInTickLabels)):
    # Parametrized over both formats: written in test_axis_format_fallback.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_label_map_is_still_finished = _src.TestTeXInTickLabels.test_the_label_map_is_still_finished


class TestUnwritableFormats(helpers_of(_src.TestUnwritableFormats)):
    # Parametrized over both formats: written in test_axis_format_fallback.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_one_rule = _src.TestUnwritableFormats.test_one_rule


class TestVarformat(helpers_of(_src.TestVarformat)):
    # Parametrized over both formats: written in test_axis_format_fallback.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_read_as_twoway_reads_it = _src.TestVarformat.test_read_as_twoway_reads_it
