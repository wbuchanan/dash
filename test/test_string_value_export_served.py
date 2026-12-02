"""The served application's tests of test_string_value_export.py.

Split from test_string_value_export.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_string_value_export.py.
"""
import pytest  # noqa: F401

from string_value_export_helpers import ADVERSARIAL, _fake_auto, _write
from test_string_value_export import _served_frame, _spec_file, dr, warnings


@pytest.mark.parametrize("strl", [False, True], ids=["str", "strL"])
class TestBothRenderersLoadEveryValueExactly:

    def test_saved_and_served(self, tmp_path, strl):
        dp, msg = _write(tmp_path, _fake_auto(strl=strl), "rowid y g s")
        assert msg == ""
        sp = _spec_file(tmp_path)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = dr.DashRenderer(sp, dp)
        assert list(r.df["s"]) == ADVERSARIAL
        assert "s" in r.string_vars
        assert r.variable_labels["s"] == "`\"label\"' $x"
        src, df, meta = _served_frame(sp, dp, tmp_path)
        assert list(df["s"]) == ADVERSARIAL
        assert meta["var_labels"]["s"] == "`\"label\"' $x"
        assert meta["val_labels"]["g"]["1"] == "\"'one`"
        # "null" as a string is text, never a missing value.
        assert r.df["s"][16] == "null" and df["s"][16] == "null"
        # The app carries the data base64-encoded: no value is source text.
        assert "alert(1)" not in src and "$HOME" not in src

    def test_missing_numbers_are_missing_in_both(self, tmp_path, strl):
        dp, _ = _write(tmp_path, _fake_auto(strl=strl), "rowid y g s")
        sp = _spec_file(tmp_path)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = dr.DashRenderer(sp, dp)
        _src, df, _meta = _served_frame(sp, dp, tmp_path)
        for frame in (r.df, df):
            assert frame["g"].isna().tolist()[:4] == [False, True, True, False]
