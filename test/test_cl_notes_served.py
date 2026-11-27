"""The served application's tests of test_cl_notes.py.

Split from test_cl_notes.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_cl_notes.py.
"""
import pytest  # noqa: F401

from test_cl_notes import (  # noqa: F401
    T, _glyphs, _keys, _line_opts, _line_rows, plot_for, tov, tsv)


class TestBothModes:

    @pytest.mark.parametrize("ptype, opt", (
        ("area", "clwidth"), ("bar", "clcolor"), ("rcap", "clstyle"),
        ("contour", "clpattern"), ("contourline", "clwidth")))
    def test_served_as_saved(self, ptype, opt):
        _, _, std_w, srv_w = tov._both(
            [plot_for(ptype, _keys(ptype, opt, "bogus"))])
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T["types"]["%s(bogus)|%s" % (opt, ptype)]["notes"])


class TestNeverDrawn:

    @pytest.mark.parametrize("ptype", ("area", "bar", "rcap", "pcarrow",
                                       "contour"))
    def test_the_picture_is_the_plain_one(self, ptype):
        """twoway draws nothing different for the four off the line types
        (_dash_fold_cl), and dash draws nothing from the keys."""
        keys = {"clcolor_unread": "red", "clstyle_unread": "p3",
                "clwidth_unread": "vthick", "clpattern_unread": "dash"}
        _, plain, _, _ = tov._both([plot_for(ptype)])
        _, styled, _, _ = tov._both([plot_for(ptype, keys)])
        assert _glyphs(styled) == _glyphs(plain)


class TestContourLinesBuild:

    @pytest.mark.parametrize("key", _line_rows(drawn_only=False))
    def test_twoways_notes_both_modes(self, key):
        """The figure is built, saved and served, with twoway's notes."""
        mode = key.split("|")[0]
        row = T["lines"][key]
        _, _, std_w, srv_w = tov._both(
            [plot_for("contourline", _line_opts(row, mode))])
        assert not [w for w in std_w + srv_w if "failed" in w], std_w
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            row["notes"]), std_w
