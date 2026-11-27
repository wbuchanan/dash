"""The served application's tests of test_binary_data_file.py.

Split from test_binary_data_file.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_binary_data_file.py.
"""
import pytest  # noqa: F401

import test_binary_data_file as _src
from split_helpers import helpers_of
from test_binary_data_file import (  # noqa: F401
    ADVERSARIAL, FakeSfi, _Missing, _Sfi, _saved_frame, _served_frame,
    _spec_file, _write, dr, np, pd, warnings)


class TestBothLoaders(helpers_of(_src.TestBothLoaders)):
    def test_the_served_loader_reads_both_layouts_alike(self, tmp_path):
        sp, new, old = self._pair(tmp_path)
        a = _served_frame(tmp_path, sp, new)
        b = _served_frame(tmp_path, sp, old)
        pd.testing.assert_frame_equal(a[self._NAMES], b[self._NAMES])
        assert a["s"].tolist() == ADVERSARIAL

    def test_extended_missing_reaches_both_loaders(self, tmp_path):
        raw = [1.0, _Missing.getValue(".a"), _Missing.getValue("."), 3.0]
        dp = str(tmp_path / "d.json")
        assert dr._dash_write_stata_data(dp, "rep78", sfi=_Sfi(raw)) == ""
        sp = _spec_file(tmp_path, "rep78", "rep78")
        for df in (_saved_frame(sp, dp), _served_frame(tmp_path, sp, dp)):
            assert df["__dashm_rep78"].tolist() == ["", "a", "", ""]
            assert np.array_equal(df["rep78"].to_numpy(dtype=float),
                                  [1.0, np.nan, np.nan, 3.0], equal_nan=True)

    def test_no_observations_keeps_the_variables(self, tmp_path):
        fake = FakeSfi({"y": [], "x": []}, {"y": "double", "x": "double"})
        dp = _write(tmp_path, fake, "y x")
        sp = _spec_file(tmp_path)
        for df in (_saved_frame(sp, dp), _served_frame(tmp_path, sp, dp)):
            assert list(df.columns)[:2] == ["y", "x"] and len(df) == 0

    def test_the_served_app_carries_the_frame_reader(self, tmp_path):
        sp, new, _old = self._pair(tmp_path)
        op = str(tmp_path / "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, new).build(op)
        with open(op, encoding="utf-8") as fh:
            src = fh.read()
        assert "def _dash_columns_frame(" in src
        assert "def _dash_decode_columns(" in src
