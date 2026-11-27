"""The served application's tests of test_data_file_numbers.py.

Split from test_data_file_numbers.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_data_file_numbers.py.
"""
import pytest  # noqa: F401

import test_data_file_numbers as _src
from split_helpers import helpers_of
from test_data_file_numbers import (  # noqa: F401
    _CASES, _IDS, _files, _same, _saved_y, _served_y, dr, np, os, time,
    warnings)


class TestBothLoadersReadANumberAsStataHoldsIt(helpers_of(_src.TestBothLoadersReadANumberAsStataHoldsIt)):
    @pytest.mark.parametrize("lit,want", _CASES, ids=_IDS)
    def test_the_served_loader(self, tmp_path, lit, want):
        y = _served_y(tmp_path, [lit, "3.0"])
        assert len(y) == 2
        assert _same(y[0], want), (lit[:30], y[0], want)
        assert y[1] == 3.0


class TestTheReader(helpers_of(_src.TestTheReader)):
    def test_the_served_app_carries_the_reader(self, tmp_path):
        sp, dp = _files(tmp_path, ["1.0"])
        op = os.path.join(str(tmp_path), "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(op)
        with open(op, encoding="utf-8") as fh:
            src = fh.read()
        assert "def _dash_read_data_json(" in src
        assert "_dash_read_data_json(base64.b64decode(_DATA_B64)" in src


class TestAdversarialNumbers(helpers_of(_src.TestAdversarialNumbers)):
    def test_a_million_digit_integer(self, tmp_path):
        lit = "7" * 1_000_000
        t0 = time.perf_counter()
        y, _r = _saved_y(tmp_path, [lit, "3.0"])
        ys = _served_y(tmp_path, [lit, "3.0"])
        assert time.perf_counter() - t0 < 60.0
        assert np.isnan(y[0]) and y[1] == 3.0
        assert np.isnan(ys[0]) and ys[1] == 3.0

    def test_a_numeric_column_holding_the_text_infinity_is_missing(
            self, tmp_path):
        """Text in a numeric column is coerced by _dash_load_columns;
        'Infinity' became inf, a value Stata cannot hold."""
        y, _r = _saved_y(tmp_path, ['"Infinity"', '"-inf"', "3.0"])
        assert np.isnan(y[0]) and np.isnan(y[1]) and y[2] == 3.0
        ys = _served_y(tmp_path, ['"Infinity"', '"-inf"', "3.0"])
        assert np.isnan(ys[0]) and np.isnan(ys[1]) and ys[2] == 3.0
