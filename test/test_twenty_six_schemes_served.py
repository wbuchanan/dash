"""The served application's tests of test_twenty_six_schemes.py.

Split from test_twenty_six_schemes.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_twenty_six_schemes.py.
"""
import pytest  # noqa: F401

import test_twenty_six_schemes as _src
from split_helpers import helpers_of
from test_twenty_six_schemes import (  # noqa: F401
    Plot, SIX, Span, _draw, _fire, _scheme_spec, _served, _summary, each)

pytestmark = pytest.mark.batch


class TestTheSixResolveInBothModes(helpers_of(_src.TestTheSixResolveInBothModes)):
    @each("name", SIX)
    def test_unchanged_after_a_filter_move(self, name):
        spec = _scheme_spec({"scheme": name}, filt="foreign, type(dropdown)")
        saved = _draw(spec, "standalone")
        doc, mod, msgs = _served(spec)
        assert mod._DASH_SCHEME.name == name
        [fig] = [f for f in doc.select({"type": Plot})
                 if f.select({"type": Span})]
        before = _summary(fig)
        _fire(doc, "foreign", "Foreign")
        assert _summary(fig) == before
        assert _summary(saved.fig) == before
