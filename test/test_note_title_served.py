"""The served application's tests of test_note_title.py.

Split from test_note_title.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_note_title.py.
"""
import pytest  # noqa: F401

import test_note_title as _src
from split_helpers import helpers_of
from test_note_title import (  # noqa: F401
    T, _NS, _ORDER, _modes, plot_for, tov)


class TestTheAxisTitles(helpers_of(_src.TestTheAxisTitles)):
    @pytest.mark.parametrize("opt", ("xtitle", "ytitle"))
    def test_once_a_panel_saved_and_served(self, opt):
        _, _, std_w, srv_w = tov._both([plot_for("scatter", {})],
                                       {"by": "foreign",
                                        opt: "A, orientation(bogus)"})
        want = sorted(T["orient"]["by2|%s_bogus" % opt]["notes"])
        for warns in (std_w, srv_w):
            got = ["(note:  %s)" % m.group(1)
                   for m in map(_NS.match, warns) if m]
            assert sorted(got) == want, warns


class TestBysOwnTitles:
    """by()'s own titles' notes, which dash.ado keeps as by_notes: printed
    after the panels, a sentence twice when twoway prints it twice."""

    def test_their_notes_in_order(self):
        row = T["bytitle"]["by2|all_pos_orient"]["notes"]
        texts = [s[len("(note:  "):-1] for s in row]
        saved, served = _modes([plot_for("scatter", {})], {"by": "foreign"},
                               {"by_notes": texts})
        for mode, warns in (("saved", saved), ("served", served)):
            got = [w.split(": ", 1)[1] for w in warns
                   if "not found in class" in w]
            assert got == texts, (mode, warns)


class TestTheOrderLine(helpers_of(_src.TestTheOrderLine)):
    @pytest.mark.parametrize("by, panels", (
        ("foreign", 2), ("foreign, total", 3)))
    def test_once_a_panel(self, by, panels):
        """dash.ado prints the first panel's; the renderer each later
        panel's, saved and served."""
        saved, served = _modes([plot_for("scatter", {})], {"by": by},
                               {"repeat_notes": [_ORDER]})
        for mode, warns in (("saved", saved), ("served", served)):
            mine = [w for w in warns if w.endswith(_ORDER)]
            assert len(mine) == len(set(mine)) == panels - 1, (mode, warns)
