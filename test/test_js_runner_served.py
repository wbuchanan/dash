"""The served application's tests of test_js_runner.py.

Split from test_js_runner.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_js_runner.py.
"""
import pytest  # noqa: F401

import test_js_runner as _src
from split_helpers import helpers_of
from test_js_runner import (  # noqa: F401
    _DF, dr, js_runner, np, pd)


class TestMaskParity(helpers_of(_src.TestMaskParity)):
    def test_a_numeric_range_and_a_slider_agree_in_both_twins(self):
        specs = [{"varname": "price", "type": "range", "sentinel": "__all__"},
                {"varname": "mpg", "type": "slider", "sentinel": "__all__"}]
        values = [(4000.0, 5000.0), 20.0]
        js_mask, pandas_mask = js_runner.mask_parity(_DF, specs, values)
        expected = ((_DF["price"] >= 4000.0) & (_DF["price"] <= 5000.0)
                   & (_DF["mpg"] >= 20.0)).tolist()
        assert js_mask == pandas_mask == expected

    def test_a_string_dropdown_on_exact_text_agrees(self):
        df = pd.DataFrame({"code": ["01", "1", "1.0", "x"]})
        specs = [{"varname": "code", "type": "dropdown", "sentinel": "__all__"}]
        js_mask, pandas_mask = js_runner.mask_parity(df, specs, ["1"])
        # GAPS2 X1: exact text -- '01' and '1.0' are other values.
        assert js_mask == pandas_mask == [False, True, False, False]

    def test_a_missing_value_fails_every_range_in_both_twins(self):
        # The column's own span (3000..6000) is wider than the [4000,
        # 5000] the widget is moved to, so the move is a genuine subset,
        # not the widget's full extent (which restricts nothing).
        df = pd.DataFrame(
            {"price": [3000.0, 4200.0, np.nan, 4800.0, 6000.0]})
        specs = [{"varname": "price", "type": "range", "sentinel": "__all__"}]
        js_mask, pandas_mask = js_runner.mask_parity(
            df, specs, [(4000.0, 5000.0)])
        assert js_mask == pandas_mask == [False, True, False, True, False]

    def test_a_widget_at_its_full_extent_restricts_nothing_in_both_twins(self):
        df = pd.DataFrame({"mpg": [10.0, 20.0, 30.0]})
        specs = [{"varname": "mpg", "type": "slider", "sentinel": "__all__"}]
        values = [{"value": 10.0, "start": 10.0, "end": 30.0}]
        js_mask, pandas_mask = js_runner.mask_parity(df, specs, values)
        assert js_mask == pandas_mask == [True, True, True]

    def test_a_dropdown_on_a_small_number_agrees_since_x1(self):
        """Flipped by section 17 (GAPS2 X1).  History: report B section
        2.1, measured 25sep2026 at 91d97be: on the saved page a
        dropdown's small-number option keeps no row (JS ``String()`` uses
        exponent notation below 1e-6, not at 5e-05, so the option text and
        the column's text never match); the served pandas mask keeps the
        one matching row.  Section 17 (X1: "compare numbers as numbers in
        both modes") turns this into an equality and adds
        ``test_two_values_sharing_a_label_select_both`` beside it (Q26).
        """
        df = pd.DataFrame({"v": [5e-05, 1.0, 2.0]})
        specs = [{"varname": "v", "type": "dropdown", "sentinel": "__all__",
                  "numeric": True}]
        for val in (5e-05, 1.0):
            values = [dr._dash_option_value(val)]
            js_mask, pandas_mask = js_runner.mask_parity(df, specs, values)
            assert js_mask == pandas_mask
            assert sum(js_mask) == 1
