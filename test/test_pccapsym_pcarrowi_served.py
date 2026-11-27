"""The served application's tests of test_pccapsym_pcarrowi.py.

Split from test_pccapsym_pcarrowi.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_pccapsym_pcarrowi.py.
"""
import pytest  # noqa: F401

import test_pccapsym_pcarrowi as _src
from split_helpers import helpers_of
from test_pccapsym_pcarrowi import (  # noqa: F401
    _LABELLED, _glyphs, _heads, _labels, dr, math)


class TestTheServedPcSourceCarriesTheLabel(helpers_of(_src.TestTheServedPcSourceCarriesTheLabel)):
    def test_the_label_column_is_carried(self):
        src, ok = dr._dash_pc_source(self._DF, "y1", "x1", "y2", "x2", "lab")
        labs = list(src.data["lab"])
        assert ok and len(labs) == 2 and labs[0] == "a"
        # The row whose label is missing is kept, its label missing.
        assert labs[1] is None or (isinstance(labs[1], float)
                                   and math.isnan(labs[1]))

    def test_a_missing_label_keeps_its_row(self):
        src, _ = dr._dash_pc_source(self._DF, "y1", "x1", "y2", "x2", "lab")
        assert list(src.data["x1"]) == [1.0, 3.0]

    def test_without_a_label_nothing_else_changes(self):
        src, ok = dr._dash_pc_source(self._DF, "y1", "x1", "y2", "x2")
        assert ok and "lab" not in src.data
        assert list(src.data["x1"]) == [1.0, 3.0]

    def test_a_label_the_data_lacks_is_ignored(self):
        src, ok = dr._dash_pc_source(self._DF, "y1", "x1", "y2", "x2", "zz")
        assert ok and "zz" not in src.data


class TestBothModesDrawTheSame(helpers_of(_src.TestBothModesDrawTheSame)):
    def test_pccapsym_with_marker_labels(self, tmp_path):
        """The label is a column that is NOT one of the four coordinates, so
        the served layer source must carry it for itself: a label that is
        also a coordinate (as mlabel(foreign) with x2var foreign) is there
        anyway and proves nothing (the WP-22 review, 23sep2026)."""
        plot = {"type": "pccapsym", "y1var": "mpg", "x1var": "weight",
                "y2var": "mpg", "x2var": "price",
                "options": {"mlabel": "foreign", "msymbol": "D",
                            "lcolor": "navy"}}
        s, v, sw, vw = self._pair(tmp_path, plot)
        assert _glyphs(s) == _glyphs(v) and _glyphs(s)
        assert _labels(s) == _labels(v)
        assert len(_labels(s)) == 1 and len(_labels(s)[0][2]) == 10
        assert sorted(sw) == sorted(vw)
        assert not [w for w in vw if "not in the data" in w], vw

    def test_pcarrowi_with_labels_and_clock_positions(self, tmp_path):
        plot = {"type": "pcarrowi", "values": _LABELLED,
                "options": {"lcolor": "maroon"}}
        s, v, sw, vw = self._pair(tmp_path, plot)
        assert _glyphs(s) == _glyphs(v) and _glyphs(s)
        assert _labels(s) == _labels(v) and len(_labels(s)) == 2
        assert _heads(s) == _heads(v) and len(_heads(s)) == 2
        assert sorted(sw) == sorted(vw)
