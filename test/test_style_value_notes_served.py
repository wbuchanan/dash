"""The served application's tests of test_style_value_notes.py.

Split from test_style_value_notes.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_style_value_notes.py.
"""
import pytest  # noqa: F401

import test_style_value_notes as _src
from split_helpers import helpers_of
from test_style_value_notes import (  # noqa: F401
    T, _OPTIONS, _lines, _opt, plot_for, tov)


class TestBothModes(helpers_of(_src.TestBothModes)):
    @pytest.mark.parametrize("probe", _OPTIONS)
    def test_served_as_saved(self, probe):
        name, value = _opt(probe)
        ptype = "line" if name == "msize" else "scatter"
        _, _, std_w, srv_w = tov._both([plot_for(ptype, {name: value})])
        assert _lines(std_w) == _lines(srv_w) == sorted(
            T["probes"]["%s|%s" % (probe, ptype)]["notes"])
