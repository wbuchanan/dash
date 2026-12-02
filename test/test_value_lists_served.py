"""The served application's tests of test_value_lists.py.

Split from test_value_lists.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_value_lists.py.
"""
import pytest  # noqa: F401

import test_value_lists as _src
from split_helpers import helpers_of
from test_value_lists import (  # noqa: F401
    _SERIES, _field, _labelsets, mp)


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_served_move_keeps_each_series_value(self):
        spec = mp._spec(_SERIES["LAB"] + [], {"filter": "price, type(range)"})
        doc, _ = mp._served(spec)
        import served_filter_move_helpers as sfm
        before = [ls.source.data[_field(ls.text)]
                  for f in sfm._figures(doc) for ls in _labelsets(f)]
        sfm._move(doc, "RangeSlider", (4500.0, 11385.0))
        (fig,) = sfm._figures(doc)
        after = [list(ls.source.data[_field(ls.text)])
                 for ls in _labelsets(fig)]
        assert [len(a) for a in after] != [len(b) for b in before]
        assert set(map(str, after[0])) <= {"3", "4", "5"}
        assert set(map(str, after[1])) <= {"Domestic", "Foreign"}


class TestBothModesDrawEachSeriesValue(helpers_of(_src.TestBothModesDrawEachSeriesValue)):
    # Parametrized over both formats: written in test_value_lists.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_series_draws_its_own_value = _src.TestBothModesDrawEachSeriesValue.test_each_series_draws_its_own_value
