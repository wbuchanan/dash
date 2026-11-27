"""The served application's tests of test_legend_order.py.

Split from test_legend_order.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_order.py.
"""
import pytest  # noqa: F401

import test_legend_order as _src
from split_helpers import helpers_of

from test_legend_order import (  # noqa: F401
    P2, _PROBES, _build, _drawn, _page_rows, _rows, _series_legend,
    _write, dr, os, truth, warnings, wd)


class TestBothModes:
    @pytest.mark.parametrize("pid,plots,legend", _PROBES,
                             ids=[p[0] for p in _PROBES])
    def test_the_page_and_the_app_agree(self, pid, plots, legend, wd,
                                        truth):
        sfig, _, page = _build("saved", plots, legend, wd)
        vfig, _, _ = _build("served", plots, legend, wd)
        slg, vlg = _series_legend(sfig), _series_legend(vfig)
        assert _rows(slg) == _rows(vlg) == _page_rows(page)
        assert slg.visible == vlg.visible
        want = truth["probes"][pid]["keys_in_drawn_order"]
        got = _drawn(slg)
        if pid == "l_label_two_lines":
            # Two lines beside one: the heights interleave in the SVG.
            got, want = sorted(got), sorted(want)
        assert got == want, (pid, got, want)


class TestTheServedCopy:
    def test_the_names_are_copied(self, wd):
        tag, sp, dp = _write(wd, P2, "")
        ap = os.path.join(str(wd), "app_%d.py" % tag)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        for name in ("_dash_parse_legend_order", "_dash_legend_keys"):
            assert "def %s(" % name in src, name


class TestKeysAreNumberedByPlot(helpers_of(_src.TestKeysAreNumberedByPlot)):
    # Parametrized over both formats: written in test_legend_order.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_ci_layer_is_two_keys = _src.TestKeysAreNumberedByPlot.test_a_ci_layer_is_two_keys


class TestLabelByNumber(helpers_of(_src.TestLabelByNumber)):
    # Parametrized over both formats: written in test_legend_order.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_label_for_no_key_is_ignored = _src.TestLabelByNumber.test_a_label_for_no_key_is_ignored
    test_label_names_the_plot_not_the_position = _src.TestLabelByNumber.test_label_names_the_plot_not_the_position
    test_order_text_beats_label = _src.TestLabelByNumber.test_order_text_beats_label
    test_sub_option_order_does_not_matter = _src.TestLabelByNumber.test_sub_option_order_does_not_matter


class TestLastLabel(helpers_of(_src.TestLastLabel)):
    # Parametrized over both formats: written in test_legend_order.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_lastlabel_is_quiet = _src.TestLastLabel.test_lastlabel_is_quiet
    test_lastlabel_wins_over_order_and_label = _src.TestLastLabel.test_lastlabel_wins_over_order_and_label
    test_two_lastlabels = _src.TestLastLabel.test_two_lastlabels


class TestOrderText(helpers_of(_src.TestOrderText)):
    # Parametrized over both formats: written in test_legend_order.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_repeats_share_one_item = _src.TestOrderText.test_repeats_share_one_item
    test_text_after_a_number_retitles_that_key = _src.TestOrderText.test_text_after_a_number_retitles_that_key


class TestTextOnlyRows(helpers_of(_src.TestTextOnlyRows)):
    # Parametrized over both formats: written in test_legend_order.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_dash_inserts_a_text_row = _src.TestTextOnlyRows.test_a_dash_inserts_a_text_row
    test_one_key_and_a_text_row = _src.TestTextOnlyRows.test_one_key_and_a_text_row
