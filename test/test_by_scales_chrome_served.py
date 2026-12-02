"""The served application's tests of test_by_scales_chrome.py.

Split from test_by_scales_chrome.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_scales_chrome.py.
"""
import pytest  # noqa: F401

import test_by_scales_chrome as _src
from split_helpers import helpers_of
from test_by_scales_chrome import (  # noqa: F401
    _SLIDER, _served_page, _xs, _ys, range_probe, tb)

pytestmark = pytest.mark.release


class TestTheBrowserDrawsOneScale(helpers_of(_src.TestTheBrowserDrawsOneScale)):
    def test_served_document_initial_and_after_a_move(self):
        import mode_parity_helpers as mp
        from bokeh.models import RangeSlider
        spec = tb._spec(tb.SC, {"by": "foreign"}, filt=_SLIDER)
        doc, _b, _s = tb._served_doc(spec)
        first = _served_page(doc, "served_before.html")
        w = [x for x in mp._widgets_of(doc) if isinstance(x, RangeSlider)][0]
        mp._fire(w, tb._MOVE)
        second = _served_page(doc, "served_after.html")
        for page in (first, second):
            with range_probe.RangeProbe(page) as p:
                got = p.wait_settled(3)
                assert len(got) == 2 and len(_ys(got)) == 1, (page, got)
                assert len(_xs(got)) == 1, (page, got)
