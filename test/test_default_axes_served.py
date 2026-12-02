"""The served application's tests of test_default_axes.py.

Split from test_default_axes.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_default_axes.py.
"""
import pytest  # noqa: F401

import test_default_axes as _src
from split_helpers import helpers_of
from default_axes_helpers import (
    P,
    _DROP,
    _RANGE,
    _SC,
    _after,
    _axes_of,
    _same_axes,
    _spec)
from test_default_axes import _SLIDE, dr, np, tb, time

pytestmark = pytest.mark.batch


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_saved_equals_served(self):
        """Saved (node) and served agree on every axis after each move,
        where both draw the same layers."""
        bad = []
        for plots, go in ((_SC, {}), (_SC, {"by": "foreign"}),
                          (tb.DUAL_Y, {}), ([P("bar", "mpg", "weight")], {})):
            for filt, kind, value in (_DROP, _RANGE, _SLIDE):
                spec = _spec(plots, go, filt=filt)
                a = _axes_of(_after("saved", spec, kind, value))
                b = _axes_of(_after("served", spec, kind, value))
                if not _same_axes(a, b):
                    bad.append((plots[0]["type"], go, kind, a, b))
        assert not bad, bad

    # Parametrized over both formats: written in test_default_axes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_explicit_axis_rehulls_its_data = _src.TestAfterAFilterMove.test_an_explicit_axis_rehulls_its_data
    test_moves_match_twoway = _src.TestAfterAFilterMove.test_moves_match_twoway


class TestTheRefinishBudget(helpers_of(_src.TestTheRefinishBudget)):
    def test_500k_rows_within_0_2_s(self):
        """A9: the served re-finish adds at most 0.2 s per figure per move
        at 500k rows (the reader alone took 0.561 s at 41d6e10)."""
        from bokeh.models import ColumnDataSource
        from bokeh.plotting import figure
        rnd = np.random.default_rng(1)
        n = 500_000
        fig = figure()
        fig.scatter("x", "y", source=ColumnDataSource(
            {"x": rnd.normal(size=n), "y": rnd.normal(size=n)}))
        fig._dash_margin = {"x": 0.0132, "y": 0.022}
        for ax in (fig.xaxis[0], fig.yaxis[0]):
            ax.ticker = dr._dash_default_ticker(5)
        dr._dash_finish_count_ticks(fig)
        best = 1e9
        for _ in range(3):
            t0 = time.perf_counter()
            dr._dash_refinish_axes({"g": fig}, {})
            best = min(best, time.perf_counter() - t0)
        assert best <= 0.2, best


class TestAfterAMoveEdgeCases(helpers_of(_src.TestAfterAMoveEdgeCases)):
    # Parametrized over both formats: written in test_default_axes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_build_with_no_rows_draws_the_same_empty_scale = _src.TestAfterAMoveEdgeCases.test_a_build_with_no_rows_draws_the_same_empty_scale
    test_a_log_axis_with_nothing_positive_is_empty = _src.TestAfterAMoveEdgeCases.test_a_log_axis_with_nothing_positive_is_empty
    test_a_move_that_empties_draws_an_empty_scale = _src.TestAfterAMoveEdgeCases.test_a_move_that_empties_draws_an_empty_scale
    test_a_reversed_axis_stays_reversed = _src.TestAfterAMoveEdgeCases.test_a_reversed_axis_stays_reversed
    test_one_row_left = _src.TestAfterAMoveEdgeCases.test_one_row_left


class TestNoNote(helpers_of(_src.TestNoNote)):
    # Parametrized over both formats: written in test_default_axes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_axis_note = _src.TestNoNote.test_no_axis_note


class TestPlotregionMarginIsStillIgnored(helpers_of(_src.TestPlotregionMarginIsStillIgnored)):
    # Parametrized over both formats: written in test_default_axes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_margin_zero_changes_nothing_yet = _src.TestPlotregionMarginIsStillIgnored.test_margin_zero_changes_nothing_yet


class TestResetReturnsToTheCurrentExtent(helpers_of(_src.TestResetReturnsToTheCurrentExtent)):
    # Parametrized over both formats: written in test_default_axes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_reset_follows = _src.TestResetReturnsToTheCurrentExtent.test_reset_follows


class TestStataTruth(helpers_of(_src.TestStataTruth)):
    # Parametrized over both formats: written in test_default_axes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probes = _src.TestStataTruth.test_probes
    test_schemes = _src.TestStataTruth.test_schemes


class TestThePlanCarriesNoUserText(helpers_of(_src.TestThePlanCarriesNoUserText)):
    # Parametrized over both formats: written in test_default_axes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_code_is_constant_and_args_are_data = _src.TestThePlanCarriesNoUserText.test_code_is_constant_and_args_are_data


class TestZoomRetick(helpers_of(_src.TestZoomRetick)):
    # Parametrized over both formats: written in test_default_axes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_home_restores = _src.TestZoomRetick.test_home_restores
    test_zoomed_in = _src.TestZoomRetick.test_zoomed_in
