"""The served application's tests of test_hover_export.py.

Split from test_hover_export.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_hover_export.py.
"""
import pytest  # noqa: F401

import test_hover_export as _src
from split_helpers import helpers_of
from test_hover_export import (
    _app_path,
    _figures_of,
    _missing_extra,
    _served_doc,
    _string_data,
    drawn_rows,
    make_data_json,
    os)
import mode_parity_helpers as tp  # noqa: E402


class TestNoByteLimit(helpers_of(_src.TestNoByteLimit)):
    def test_the_served_app_counts_it_whatever_the_graph(self):
        # Flipped: the refusal was wrong because the maintainer removed the
        # size caps (P4-3); the app is written.
        spec = tp._spec([tp.plot_for("histogram", var="mpg")], self._BO,
                        {"hover": "make"})
        _tag, ap = _app_path(spec, _string_data())
        assert os.path.exists(ap)


class TestTheServedApp:

    def test_the_app_defines_and_calls_the_note(self):
        spec = tp._spec([tp.plot_for("scatter")], None, {"hover": "rep"})
        _tag, ap = _app_path(spec, make_data_json(tp._DF))
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        assert "def _dash_note_hover_missing(" in src
        assert src.count("_dash_note_hover_missing(") >= 2


class TestRowsWithAMissingHoverValueAreKept(helpers_of(_src.TestRowsWithAMissingHoverValueAreKept)):
    def test_served(self):
        spec, data = _missing_extra()
        doc = _served_doc(spec, data)
        assert drawn_rows(_figures_of(doc)) == [("Scatter", 3)]


class TestAnUnlabelledHoverOnlyVariable(helpers_of(_src.TestAnUnlabelledHoverOnlyVariable)):
    # Parametrized over both formats: written in test_hover_export.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_its_row_label_follows_p0_3 = _src.TestAnUnlabelledHoverOnlyVariable.test_its_row_label_follows_p0_3
