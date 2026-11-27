"""The served application's tests of test_colorvar_coverage.py.

Split from test_colorvar_coverage.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colorvar_coverage.py.
"""
import pytest  # noqa: F401

import test_colorvar_coverage as _src
from split_helpers import helpers_of
from test_colorvar_coverage import (  # noqa: F401
    JIT_TYPES, _JIT, _fig, _markers, np, tmp)


class TestJitterFourTypes(helpers_of(_src.TestJitterFourTypes)):
    @pytest.mark.parametrize("ptype", JIT_TYPES)
    def test_seeded(self, tmp, ptype):
        a = _markers(_fig(tmp, "saved", ptype, _JIT))
        b = _markers(_fig(tmp, "served", ptype, _JIT))
        assert len(a) == len(b)
        for (xa, ya), (xb, yb) in zip(a, b):
            assert np.allclose(xa, xb) and np.allclose(ya, yb)
