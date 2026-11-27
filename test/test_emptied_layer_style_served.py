"""The served application's tests of test_emptied_layer_style.py.

Split from test_emptied_layer_style.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_emptied_layer_style.py.
"""
import pytest  # noqa: F401

import test_emptied_layer_style as _src
from split_helpers import helpers_of
from test_emptied_layer_style import (  # noqa: F401
    _EMPTIED_LAYERS, _QUAL, _emptied_keys, _served_layer)


class TestAnEmptiedLayerKeepsItsStyle(helpers_of(_src.TestAnEmptiedLayerKeepsItsStyle)):
    @pytest.mark.parametrize("n", [0, 1, 2])
    @pytest.mark.parametrize("t", _EMPTIED_LAYERS)
    def test_served(self, t, n):
        want = _served_layer(t)
        got = _served_layer(t, _QUAL[n])
        assert got[0] == want[0], (t, n)
        assert got[1] == _emptied_keys(t, n, want[1]), (t, n)
