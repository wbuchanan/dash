"""The served application's tests of test_extended_missing.py.

Split from test_extended_missing.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_extended_missing.py.
"""
import pytest  # noqa: F401

import test_extended_missing as _src
from split_helpers import helpers_of
from test_extended_missing import (  # noqa: F401
    _build, _data, _dropdown, _scatter, _sources, dr, mask_parity, np,
    pd, warnings)


class TestLabelsAndTooltips(helpers_of(_src.TestLabelsAndTooltips)):
    def test_served_tooltip_label(self):
        roots, _n, _o = _build("served", _scatter(), {"hover": "rep78"},
                               _data(labelled=True))
        vals = [v for s in _sources(roots)
                for c in s.data if c.startswith("__dash_hover_rep78")
                for v in s.data[c]]
        assert vals.count("Not asked") == 2 and vals.count(".b") == 3

    # Parametrized over both formats: written in test_extended_missing.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_mlabel = _src.TestLabelsAndTooltips.test_mlabel
    test_tooltip_column_is_carried = _src.TestLabelsAndTooltips.test_tooltip_column_is_carried


class TestFilters(helpers_of(_src.TestFilters)):
    def test_move(self):
        df = pd.DataFrame({"rep78": [1.0, np.nan, np.nan, 3.0, np.nan],
                           "__dashm_rep78": ["", "a", "", "", "b"]})
        spec = {"varname": "rep78", "type": "dropdown",
                "sentinel": "__all__", "numeric": True}
        js, py = mask_parity(df, [spec], ["__dashm_rep78=a"])
        assert js == [False, True, False, False, False]
        assert py == js
        js, py = mask_parity(df, [spec], ["__dashm_rep78=b"])
        assert js == py == [False, False, False, False, True]

    # Parametrized over both formats: written in test_extended_missing.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_options = _src.TestFilters.test_options


class TestAfterAMove(helpers_of(_src.TestAfterAMove)):
    def test_served(self):
        roots, _n, doc = _build("served", _scatter(), {"hover": "rep78"},
                                _data(), filt="rep78, type(dropdown)")
        w = _dropdown(roots)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            w.value = "__dashm_rep78=b"
        srcs = [s for s in _sources(roots) if "__dashm_rep78" in s.data
                and "mpg" in s.data and len(s.data["mpg"]) < 74]
        assert srcs
        assert set(srcs[0].data["__dashm_rep78"]) == {"b"}

    def test_served_redraw_keeps_the_text(self):
        # An aggregate layer's served redraw rebuilds its source from the
        # frame, which carries no derived column; the coded tooltip text
        # follows its rows from the snapshot (a variable without labels).
        snap = {"index": [10, 11, 12], "rep78": [3.0, np.nan, np.nan],
                "__dasht_rep78": ["3", ".a", "."]}
        new = {"index": [12, 11], "rep78": [np.nan, np.nan]}
        got = dr._dash_keep_jitter(new, snap)
        assert got["__dasht_rep78"] == [".", ".a"]


class TestByMissing(helpers_of(_src.TestByMissing)):
    # Parametrized over both formats: written in test_extended_missing.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_labelled = _src.TestByMissing.test_labelled
    test_panels = _src.TestByMissing.test_panels
