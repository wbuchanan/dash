"""The served application's tests of test_note_count.py.

Split from test_note_count.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_note_count.py.
"""
import pytest  # noqa: F401

import test_note_count as _src
from split_helpers import helpers_of
from test_note_count import (  # noqa: F401
    T, _sl_row, _tb_row, tov, tsv)


class TestStylelistEachY(helpers_of(_src.TestStylelistEachY)):
    @pytest.mark.parametrize("key", (
        "mcolor|scatter|3|bogus-bogus-bogus", "lwidth|line|2|bogus-...",
        "lstyle|line|2|bogus-bogus", "msymbol|scatter|3|bogus-...",
        "pstyle|scatter|2|bogus-bogus"))
    def test_served_as_saved(self, key):
        plots, go = _sl_row(key)
        _, _, std_w, srv_w = tov._both(plots, go)
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T["stylelist"][key]["notes"])


class TestTextBoxColours(helpers_of(_src.TestTextBoxColours)):
    @pytest.mark.parametrize("sec, key", (
        ("textbox", "title(T,noboxbcolor(bogus))|one"),
        ("textbox", "xtitle(X,lcolor(bogus))ytitle(Y,lcolor(bogus))|by2"),
        ("textbox", "subtitle(S,bcolor(bogus))|by2"),
        ("bytext", "title(T,color(bogus))+title(U,color(bogus))|by2")))
    def test_served_as_saved(self, sec, key):
        plots, go = _tb_row(sec, key)
        _, _, std_w, srv_w = tov._both(plots, go)
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T[sec][key]["notes"])
