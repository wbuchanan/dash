"""The served application's tests of test_scheme_chrome.py.

Split from test_scheme_chrome.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_chrome.py.
"""
import pytest  # noqa: F401

import test_scheme_chrome as _src
from split_helpers import helpers_of
from test_scheme_chrome import (  # noqa: F401
    _FULL, _chrome_summary, _spec, tp)

pytestmark = pytest.mark.release


class TestChromeAfterAMove(helpers_of(_src.TestChromeAfterAMove)):
    @pytest.mark.parametrize("scheme", ["s2color", "economist"])
    def test_the_served_chrome_is_unchanged_after_a_move(self, scheme):
        spec = _spec(scheme, _FULL)
        spec["build_options"]["filter"] = "foreign"
        doc, _ = tp._served(spec)
        from bokeh.plotting import figure as _f
        before = [_chrome_summary(f) for root in doc.roots
                  for f in root.select({"type": _f})]
        widgets = [w for w in tp._widgets_of(doc)
                   if type(w).__name__ == "Select"]
        assert widgets
        w = widgets[0]
        tp._fire(w, w.options[-1][0] if isinstance(w.options[-1], tuple)
                 else w.options[-1])
        after = [_chrome_summary(f) for root in doc.roots
                 for f in root.select({"type": _f})]
        assert before and before == after
