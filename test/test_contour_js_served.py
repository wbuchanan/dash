"""The served application's tests of test_contour_js.py.

Split from test_contour_js.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_contour_js.py.
"""
import pytest  # noqa: F401

import test_contour_js as _src
from split_helpers import helpers_of
from contour_js_helpers import _grid, _layer_data, _raster
from test_contour_js import (
    _date_df,
    _date_spec,
    _nan,
    _poly_points,
    _zdate_df,
    _zdate_spec,
    np,
    sf)
import horizontal_moves_helpers as hm  # noqa: E402


class TestDates(helpers_of(_src.TestDates)):
    @pytest.mark.parametrize("ptype", ["contour", "contourline"])
    @pytest.mark.parametrize("kind", ["td", "tm"])
    def test_a_move_matches_the_served_app_and_the_build(self, kind, ptype):
        _label, filt, action, oracle = sf._MOVES[0]
        df = _date_df(kind)
        spec = _date_spec(kind, ptype, filt)
        _r, saved = hm._saved_moved(spec, action, df)
        _d, served = hm._served_moved(spec, action, df)
        kept = hm._kept(spec, oracle, "saved", df=df)
        part = "fill" if ptype == "contour" else "line"
        a, s, k = (_layer_data(f, part) for f in (saved, served, kept))
        if part == "fill":
            px, py = _poly_points(k)
            X, Y = _grid(px, py)
            want = _raster(k["xs"], k["ys"], X, Y)
            for got in (a, s):
                agree = (_raster(got["xs"], got["ys"], X, Y) == want).mean()
                assert agree >= 0.999, agree
            assert px.min() > 1e10      # epoch milliseconds on the axis
        else:
            for got in (a, s):
                for j in range(len(k["xs"])):
                    q = _nan(got["xs"][j])
                    p = np.asarray(k["xs"][j], float)
                    assert np.isfinite(q).sum() == np.isfinite(p).sum()
                    p = np.sort(p[np.isfinite(p)])
                    # within 1e-6 of the axis span: the twins' thin-plate
                    # surfaces differ by round-off (TestTwins)
                    np.testing.assert_allclose(
                        np.sort(q[np.isfinite(q)]), p, rtol=0,
                        atol=1e-6 * (np.ptp(p) if p.size else 1.0))


class TestDateZ(helpers_of(_src.TestDateZ)):
    @pytest.mark.parametrize("ptype", ["contour", "contourline"])
    def test_a_move_matches_the_served_app_and_the_build(self, ptype):
        _label, filt, action, oracle = sf._MOVES[0]
        df = _zdate_df()
        spec = _zdate_spec(ptype, filt)
        _r, saved = hm._saved_moved(spec, action, df)
        _d, served = hm._served_moved(spec, action, df)
        kept = hm._kept(spec, oracle, "saved", df=df)
        part = "fill" if ptype == "contour" else "line"
        a, s, k = (_layer_data(f, part) for f in (saved, served, kept))
        key = "lower_levels" if part == "fill" else "levels"
        sub = df.query(oracle)
        for got in (a, s):
            assert list(got[key])[1:] == pytest.approx(list(k[key])[1:],
                                                       rel=1e-9)
        if part == "fill":
            X, Y = _grid(sub["weight"], sub["mpg"])
            want = _raster(k["xs"], k["ys"], X, Y)
            for got in (a, s):
                assert (_raster(got["xs"], got["ys"], X, Y)
                        == want).mean() >= 0.999
