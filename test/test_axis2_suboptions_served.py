"""The served application's tests of test_axis2_suboptions.py.

Split from test_axis2_suboptions.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis2_suboptions.py.
"""
import pytest  # noqa: F401

import test_axis2_suboptions as _src
from split_helpers import helpers_of
from test_axis2_suboptions import (  # noqa: F401
    DUAL_Y, ONE, _ORPHAN, _figures_of, _left, _major, _one, _served_doc,
    _span_at, _spec, _y2)


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_served_move_keeps_routing(self):
        import test_mode_parity as mp
        from bokeh.models import Select
        go = {"ylabel": "5000 10000, axis(2)", "yline": "6000, axis(2)",
              "yscale": "log axis(2)"}
        spec = _spec(DUAL_Y, go, filt="foreign, type(dropdown)")
        doc, _b, _s = _served_doc(spec)

        def profile(fig):
            return (type(_y2(fig)).__name__, _major(_y2(fig)),
                    _span_at(fig, 6000.0).y_range_name,
                    type(_left(fig)).__name__,
                    type(_left(fig).ticker).__name__)

        before = profile(_figures_of(doc.roots)[0])
        assert before == ("LogAxis", [5000.0, 10000.0], "y2", "LinearAxis",
                          before[4])
        w = [x for x in mp._widgets_of(doc) if isinstance(x, Select)][0]
        raw = [v for v, lab in w.options if lab == "Foreign"][0]
        mp._fire(w, raw)
        after = profile(_figures_of(doc.roots)[0])
        assert after == before
        saved, _ = _one("saved", DUAL_Y, go, filt="foreign, type(dropdown)")
        assert profile(saved) == after


class TestUnusedSecondAxisOptionsAreNamed(helpers_of(_src.TestUnusedSecondAxisOptionsAreNamed)):
    def test_served_note_is_raised_at_build_time(self):
        _doc, built, session = _served_doc(_spec(ONE, {"ylabel2": "5"}))
        assert _ORPHAN in built
        assert (built + session).count(_ORPHAN) == 1
