"""The served application's tests of test_refline_frame.py.

Split from test_refline_frame.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_refline_frame.py.
"""
import pytest  # noqa: F401

import test_refline_frame as _src
from split_helpers import helpers_of

from test_refline_frame import (  # noqa: F401
    _fire, _go, _plots, _sc, _served, _spec, _widgets_of, _zoom_cbs,
    warnings)


class TestServedAfterMove:
    def test_one_callback_per_range(self):
        """After a served filter move each line range still carries one
        zoom callback on start and end."""
        spec = _spec([_sc()], {"scheme": "s2color",
                               "filter": "foreign, type(dropdown)"}, _go())
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            doc, _ = _served(spec)
        w = [x for x in _widgets_of(doc)
             if type(x).__name__ == "Select"][0]
        _fire(w, [v for v, lab in w.options if lab == "Foreign"][0])
        (p,) = _plots(doc)
        st, en = _zoom_cbs(p.y_range)
        assert len(st) == 1 and len(en) == 1


class TestZoomCallback(helpers_of(_src.TestZoomCallback)):
    # Parametrized over both formats: written in test_refline_frame.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_absent_without_lines = _src.TestZoomCallback.test_absent_without_lines
    test_attached_on_line_ranges = _src.TestZoomCallback.test_attached_on_line_ranges
    test_attached_without_count_axis = _src.TestZoomCallback.test_attached_without_count_axis
