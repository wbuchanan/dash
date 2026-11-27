"""The served application's tests of test_filter_widget_parity.py.

Split from test_filter_widget_parity.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_filter_widget_parity.py.
"""
import pytest  # noqa: F401

import test_filter_widget_parity as _src
from split_helpers import helpers_of
from test_filter_widget_parity import (  # noqa: F401
    _widgets)


class TestTheLabelReachesTheServedWidget:
    def test_range_label(self, tmp_path):
        ws = _widgets(tmp_path,
                      'rep78, type(range) label("Repair record")', server=True)
        assert ws, "no filter widget in the served document"
        assert any("Repair record" in (w.title or "") for w in ws), (
            f"titles were {[w.title for w in ws]}"
        )

    def test_dropdown_label(self, tmp_path):
        ws = _widgets(tmp_path,
                      'rep78, type(dropdown) label("Repair record")',
                      server=True)
        assert any("Repair record" in (w.title or "") for w in ws)

    def test_slider_label(self, tmp_path):
        ws = _widgets(tmp_path,
                      'rep78, type(slider) label("Repair record")',
                      server=True)
        assert any("Repair record" in (w.title or "") for w in ws)

    def test_without_a_label_it_still_falls_back_to_the_name(self, tmp_path):
        ws = _widgets(tmp_path, "rep78, type(range)", server=True)
        assert any("rep78" in (w.title or "") for w in ws)


class TestAnIntegerSliderStepsByOne(helpers_of(_src.TestAnIntegerSliderStepsByOne)):
    @pytest.mark.parametrize("ftype", ["range", "slider"])
    def test_server(self, tmp_path, ftype):
        ws = _widgets(tmp_path, f"rep78, type({ftype})", server=True)
        steps = [w.step for w in ws if hasattr(w, "step")]
        assert steps and all(st == 1 for st in steps), (
            f"integer slider steps were {steps}"
        )

    # Parametrized over both formats: written in test_filter_widget_parity.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_continuous_variable_still_steps_finely = _src.TestAnIntegerSliderStepsByOne.test_a_continuous_variable_still_steps_finely
