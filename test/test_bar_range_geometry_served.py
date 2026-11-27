"""The served application's tests of test_bar_range_geometry.py.

Split from test_bar_range_geometry.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_bar_range_geometry.py.
"""
import pytest  # noqa: F401

import test_bar_range_geometry as _src
from split_helpers import helpers_of
from test_bar_range_geometry import (  # noqa: F401
    _DROPDOWN, _caps, _write, dr, os, plot_for, tp, tsfl, warnings)


class TestTheWidthHoldsAcrossAMove(helpers_of(_src.TestTheWidthHoldsAcrossAMove)):
    def test_served(self):
        for t in ("bar", "rbar"):
            spec = tp._spec([plot_for(t)], {"filter": _DROPDOWN})
            figs, _ = tp._served_after_move(spec, ("Select", "Foreign"))
            widths = [g["coords"].get("width") for f in figs
                      for g in f["glyphs"] if g["type"] == "VBar"]
            assert widths == [("value", 1.0)], (t, widths)


class TestRcapCapsAreScreenUnits(helpers_of(_src.TestRcapCapsAreScreenUnits)):
    def test_the_caps_are_unchanged_by_a_move(self):
        spec = tp._spec([plot_for("rcap", {"msize": "large"})],
                        {"filter": _DROPDOWN})
        r = tsfl._render(spec)
        caps = _caps(r.figures.values())
        before = [float(c.glyph.size) for c in caps]
        tsfl._move(r, tsfl._MOVES[0][2])
        assert [float(c.glyph.size) for c in caps] == before
        figs, _ = tp._served_after_move(spec, ("Select", "Foreign"))
        served = [g["size"] for f in figs for g in f["glyphs"]
                  if g["type"] == "Scatter" and g["marker"] == "dash"]
        assert len(served) == 2 and all(
            float(v) == pytest.approx(before[0]) for v in served), served


class TestTheSpacingMachineryIsGone(helpers_of(_src.TestTheSpacingMachineryIsGone)):
    def test_the_served_app_holds_no_geometry_copier(self, tmp_path):
        sp, dp = _write(tmp_path, tp._spec([plot_for("bar")],
                                           {"filter": _DROPDOWN}), tp._DF)
        ap = os.path.join(str(tmp_path), "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            assert "_dash_copy_redraw_geometry" not in fh.read()
        assert not hasattr(dr, "_dash_copy_redraw_geometry")
