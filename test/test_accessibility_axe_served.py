"""The served application's tests of test_accessibility_axe.py.

Split from test_accessibility_axe.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_accessibility_axe.py.
"""
import pytest  # noqa: F401

import test_accessibility_axe as _src
from split_helpers import helpers_of
from test_accessibility_axe import (  # noqa: F401
    _CspProbe, _SPECS, _Served, _say, _violations, _write, axe, dr,
    warnings)

pytestmark = pytest.mark.release


class TestAxe(helpers_of(_src.TestAxe)):
    @pytest.mark.parametrize("spec", sorted(_SPECS))
    def test_served_pages_have_no_violation(self, spec, axe, tmp_path):
        tag, sp, dp = _write(_SPECS[spec])
        ap = str(tmp_path / "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with _Served(ap) as srv:
            with _CspProbe(srv.url("/app")) as p:
                v = _violations(p, axe)
        assert v == [], _say(v)
