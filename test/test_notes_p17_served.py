"""The served application's tests of test_notes_p17.py.

Split from test_notes_p17.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_notes_p17.py.
"""
import pytest  # noqa: F401

import test_notes_p17 as _src
from split_helpers import helpers_of
from test_notes_p17 import (  # noqa: F401
    _printed, _twoway_line, plot_for, tp)


class TestNamedStyleNotes(helpers_of(_src.TestNamedStyleNotes)):
    def test_class_worded_note_has_no_prefix(self):
        """title("T", color(bogus)): twoway's line, no "dash:" (R_tcol)."""
        spec = tp._spec([plot_for("scatter")], None,
                        {"title": "T, color(bogus)"})
        for warns in (tp._standalone(spec)[1], tp._served(spec)[1]):
            assert _twoway_line("R_tcol") in _printed(warns), warns
            assert not [w for w in _printed(warns)
                        if w.startswith("dash: named style")]

    def test_the_gsize_note_replaces_dashs_words(self):
        """title("T", size(bogus)): the gsize note (R_tsz), not "is not
        a recognised size"."""
        spec = tp._spec([plot_for("scatter")], None,
                        {"title": "T, size(bogus)"})
        for warns in (tp._standalone(spec)[1], tp._served(spec)[1]):
            assert _twoway_line("R_tsz") in _printed(warns), warns
            assert not [w for w in warns if "not a recognised size" in w]
