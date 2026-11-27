"""The served application's tests of test_lpoly_degree.py.

Split from test_lpoly_degree.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_lpoly_degree.py.
"""
import pytest  # noqa: F401

import test_lpoly_degree as _src
from split_helpers import helpers_of
from test_lpoly_degree import (  # noqa: F401
    _curve, np)


class TestBothModes(helpers_of(_src.TestBothModes)):
    @pytest.mark.parametrize("mode", ("saved", "served"))
    def test_degree_five(self, mode):
        # bwidth() given: the parity frame's ten rows are too few for the
        # rule of thumb's global fit of degree 8.
        opts = {"degree": "5", "bwidth": "800"}
        got = _curve(mode, opts)
        assert len(got) == 1 and len(got[0]) > 1
        assert np.isfinite(got[0]).all()
        assert got == _curve("saved" if mode == "served" else "served", opts)

    # Parametrized over both formats: written in test_lpoly_degree.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_lpolyci_degree_five_is_lpolys = _src.TestBothModes.test_lpolyci_degree_five_is_lpolys
