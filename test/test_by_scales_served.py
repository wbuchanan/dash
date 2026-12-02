"""The served application's tests of test_by_scales.py.

Split from test_by_scales.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_scales.py.
"""
import pytest  # noqa: F401

import test_by_scales as _src
from split_helpers import helpers_of
from by_scales_helpers import SC, _draw, _figs_of, _frame, _served_doc, _spec
from test_by_scales import (
    _MODES,
    _MOVE,
    _close,
    _emulated_hull,
    _one_object,
    dr)


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_the_shared_range_spans_the_union_after_a_move_served(self):
        import mode_parity_helpers as mp
        from bokeh.models import RangeSlider
        doc, _b, _s = _served_doc(_spec(SC, {"by": "foreign"},
                                        filt="price, type(range)"))
        w = [x for x in mp._widgets_of(doc) if isinstance(x, RangeSlider)][0]
        mp._fire(w, _MOVE)
        figs = _figs_of(doc.roots)
        assert len(figs) == 2 and _one_object(figs, "y")
        df = _frame()
        rows = df[(df.price >= _MOVE[0]) & (df.price <= _MOVE[1])]
        # WP-30 P1.3a: the kept rows' bare min/max was wrong because the
        # re-finished shared Range1d spans them and their natscale ticks.
        # (a by() panel's default count is the scheme's 5 less one)
        t = dr._dash_natscale_ticks(rows.mpg.min(), rows.mpg.max(), 4)
        assert _close(_emulated_hull(figs, "y"),
                      (min(t[0], rows.mpg.min()), max(t[-1], rows.mpg.max())))


# ---------------------------------------------------------------------------
class TestTheNoteReachesTheUser:
    _GO = {"by": "foreign, rescale", "yscale": "range(0)",
           "xscale": "range(0)"}

    def test_one_note_per_letter_in_both_modes(self):
        got = {}
        for mode in _MODES:
            _f, msgs = _draw(mode, _spec(SC, self._GO))
            got[mode] = sorted(m for m in msgs if "is not applied" in m)
            assert len(got[mode]) == 2
        assert got["saved"] == got["served"]
        for go in ({"yscale": "range(0)"},
                   {"by": "foreign, rescale"}):
            for mode in _MODES:
                _f, msgs = _draw(mode, _spec(SC, go))
                assert not [m for m in msgs if "is not applied" in m]

    def test_served_build_raises_the_range_note(self):
        _doc, built, session = _served_doc(_spec(SC, self._GO))
        notes = [m for m in built if "is not applied" in m]
        assert len(notes) == 2
        assert len([m for m in built + session if "is not applied" in m]) == 2


class TestPanelsShareOneScale(helpers_of(_src.TestPanelsShareOneScale)):
    # Parametrized over both formats: written in test_by_scales.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_linked_by_graph_shares = _src.TestPanelsShareOneScale.test_a_linked_by_graph_shares
    test_auto_ranged_layers_share = _src.TestPanelsShareOneScale.test_auto_ranged_layers_share
    test_date_and_log_axes_share = _src.TestPanelsShareOneScale.test_date_and_log_axes_share
    test_default_shares_x_and_y = _src.TestPanelsShareOneScale.test_default_shares_x_and_y
    test_qualified_rows_only = _src.TestPanelsShareOneScale.test_qualified_rows_only
    test_reverse_is_kept_on_the_shared_range = _src.TestPanelsShareOneScale.test_reverse_is_kept_on_the_shared_range
    test_total_missing_and_multi_var_panels_share = _src.TestPanelsShareOneScale.test_total_missing_and_multi_var_panels_share


class TestRescaleGivesEachPanelItsOwn(helpers_of(_src.TestRescaleGivesEachPanelItsOwn)):
    # Parametrized over both formats: written in test_by_scales.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_count_ticks_are_per_panel = _src.TestRescaleGivesEachPanelItsOwn.test_count_ticks_are_per_panel
    test_count_ticks_ignore_range_on_a_rescaled_axis = _src.TestRescaleGivesEachPanelItsOwn.test_count_ticks_ignore_range_on_a_rescaled_axis
    test_labels_and_ticks_still_widen_each_panel = _src.TestRescaleGivesEachPanelItsOwn.test_labels_and_ticks_still_widen_each_panel
    test_range_is_not_applied_on_a_rescaled_axis = _src.TestRescaleGivesEachPanelItsOwn.test_range_is_not_applied_on_a_rescaled_axis
    test_range_on_one_panel = _src.TestRescaleGivesEachPanelItsOwn.test_range_on_one_panel
    test_range_still_applies_on_the_shared_axis = _src.TestRescaleGivesEachPanelItsOwn.test_range_still_applies_on_the_shared_axis
    test_reverse_and_log_survive = _src.TestRescaleGivesEachPanelItsOwn.test_reverse_and_log_survive
    test_yrescale_xrescale_rescale = _src.TestRescaleGivesEachPanelItsOwn.test_yrescale_xrescale_rescale


class TestSharingStaysInOneGraph(helpers_of(_src.TestSharingStaysInOneGraph)):
    # Parametrized over both formats: written in test_by_scales.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_graph_in_a_link_group_with_a_plain_graph = _src.TestSharingStaysInOneGraph.test_by_graph_in_a_link_group_with_a_plain_graph
    test_by_graphs_in_tabs = _src.TestSharingStaysInOneGraph.test_by_graphs_in_tabs
    test_two_by_graphs = _src.TestSharingStaysInOneGraph.test_two_by_graphs


class TestTheSecondAxisIsShared(helpers_of(_src.TestTheSecondAxisIsShared)):
    # Parametrized over both formats: written in test_by_scales.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_y2_and_x2 = _src.TestTheSecondAxisIsShared.test_y2_and_x2
