"""The served application's tests of test_arrowheads.py.

Split from test_arrowheads.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_arrowheads.py.
"""
import pytest  # noqa: F401

import test_arrowheads as _src
from split_helpers import helpers_of
from test_arrowheads import (  # noqa: F401
    _head_cbs, _head_src_after, dr)


class TestTheHeadHoldsAcrossAMove(helpers_of(_src.TestTheHeadHoldsAcrossAMove)):
    def test_served(self):
        src = _head_src_after(self._spec(), ("Select", "Foreign"), "served")
        want = dr.GlyphMapper()._arrow_head_px({"msize": "large"}, 0)
        assert list(src.data["__dash_head_px"]) == [want] * 5


class TestBothModesDrawTheSameHeads:
    @pytest.mark.parametrize("ptype", ["pcarrow", "pcbarrow"])
    def test_same_script_and_args(self, tmp_path, ptype):
        from server_layer_defects_helpers import (
            make_spec,
            plot_for,
            served,
            standalone)
        spec = make_spec([plot_for(ptype, {"barbsize": "medium",
                                           "mangle": "45"})])
        figs_s, _, _ = standalone(tmp_path, spec)
        figs_v, _, _ = served(tmp_path, spec)

        def sig(figs):
            out = []
            for f in figs:
                for cb in _head_cbs(f):
                    a = cb.args
                    out.append((cb.code, a["ends"], a["barb"], a["ang"],
                                a["hpx"], list(a["src"].data["__dash_head_px"]),
                                type(a["hr"].glyph).__name__,
                                a["hr"].glyph.fill_color,
                                a["hr"].glyph.line_color))
            return out
        assert sig(figs_s) and sig(figs_s) == sig(figs_v)
