"""The served application's tests of test_scheme_rendered_output.py.

Split from test_scheme_rendered_output.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_rendered_output.py.
"""
import pytest  # noqa: F401

import test_scheme_rendered_output as _src
from split_helpers import helpers_of
from test_scheme_rendered_output import (  # noqa: F401
    SCHEMES, _page, _profile, tp)

pytestmark = pytest.mark.batch


class TestBothModesAgree(helpers_of(_src.TestBothModesAgree)):
    def test_same_profile(self, case, subtests):
        for scheme in SCHEMES:
            with subtests.test(scheme=scheme):
                std = _profile(_page(scheme, case, "standalone"))
                srv = _profile(_page(scheme, case, "served"))
                diffs = tp._diff(std, srv)
                assert not diffs, tp._explain(f"{scheme}/{case}",
                                              "profiles", diffs)
