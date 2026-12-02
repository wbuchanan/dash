"""The served application's tests of test_tabs_layout_edges.py.

Split from test_tabs_layout_edges.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_tabs_layout_edges.py.
"""
import pytest  # noqa: F401

import test_tabs_layout_edges as _src
from split_helpers import helpers_of
from tabs_layout_edges_helpers import _TMP, _spec, _write
from test_tabs_layout_edges import dr, os, warnings


class TestSameCell(helpers_of(_src.TestSameCell)):
    def test_served_first(self):
        self._first("served")

    # Parametrized over both formats: written in test_tabs_layout_edges.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_saved_first = _src.TestSameCell.test_saved_first


class TestServedCopy(helpers_of(_src.TestServedCopy)):
    def test_names(self):
        """The served app carries _dash_tab_grid beside _dash_parse_tabs."""
        tag, sp, dp = _write(_spec(["g1"], tabs="A: g1"))
        ap = os.path.join(_TMP, "app_names_%d.py" % tag)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        text = open(ap, encoding="utf-8").read()
        assert "def _dash_parse_tabs(" in text
        assert "def _dash_tab_grid(" in text


class TestPerTabLayout(helpers_of(_src.TestPerTabLayout)):
    # Parametrized over both formats: written in test_tabs_layout_edges.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_grid = _src.TestPerTabLayout.test_grid
    test_placement = _src.TestPerTabLayout.test_placement
