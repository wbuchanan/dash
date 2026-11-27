"""The served application's tests of test_note_class.py.

Split from test_note_class.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_note_class.py.
"""
import pytest  # noqa: F401

import test_note_class as _src
from split_helpers import helpers_of
from test_note_class import (  # noqa: F401
    T, _opt, _probe, plot_for, tov, tsv)


class TestColourEveryType(helpers_of(_src.TestColourEveryType)):
    @pytest.mark.parametrize("opt", ("mcolor", "lcolor", "color"))
    def test_served_as_saved(self, opt):
        _, _, std_w, srv_w = tov._both([plot_for("scatter", {opt: "bogus"})])
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T["types"]["%s(bogus)|scatter" % opt]["notes"])


class TestGraphColour(helpers_of(_src.TestGraphColour)):
    @pytest.mark.parametrize("key, go", (
        ("plotregion(color(bogus))graphregion(color(bogus))",
         {"plotregion": "color(bogus)", "graphregion": "color(bogus)"}),
        ("legend(region(color(bogus)))", {"legend": "region(color(bogus))"}),
        ("title(T,boxbcolor(bogus))", {"title": "T, box bcolor(bogus)"})),
        ids=("regions", "legend", "title"))
    def test_served_as_saved(self, key, go):
        _, _, std_w, srv_w = tov._both([plot_for("scatter")], go)
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T["graph"]["%s|one" % key]["notes"])


class TestClassEveryType(helpers_of(_src.TestClassEveryType)):
    @pytest.mark.parametrize("opt", ("lwidth", "mlabposition", "msymbol"))
    def test_served_as_saved(self, opt):
        value = _opt(_probe(opt))[1]
        _, _, std_w, srv_w = tov._both([plot_for("scatter", {opt: value})])
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T["types"]["%s|scatter" % _probe(opt)]["notes"])
        assert not [w for w in std_w + srv_w if "is not a recognised" in w]
