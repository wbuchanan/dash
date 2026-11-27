"""The served application's tests of test_silent_empty_layers.py.

Split from test_silent_empty_layers.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_silent_empty_layers.py.
"""
import pytest  # noqa: F401

import test_silent_empty_layers as _src
from split_helpers import helpers_of
from test_silent_empty_layers import (  # noqa: F401
    _MODES, _PLAIN, _points, _run, dr)


class TestAnAllMissingScatter:
    @_MODES
    def test_draws_nothing_in_silence(self, mode, tmp_path):
        rs, notes = _run(mode, tmp_path, {"type": "scatter", "yvar": "m1",
                                          "xvar": "m2", "options": {}})
        assert notes == []
        assert not dr._dash_layer_drew_anything(rs)


class TestAConstantXLowess:
    @_MODES
    @pytest.mark.parametrize("opts", [{}, {"bwidth": ".5"}])
    def test_draws_nothing_in_silence(self, mode, opts, tmp_path):
        rs, notes = _run(mode, tmp_path, {"type": "lowess", "yvar": "mpg",
                                          "xvar": "c", "options": opts})
        assert notes == []
        assert not dr._dash_layer_drew_anything(rs)


class TestAConstantKdensity:
    @_MODES
    @pytest.mark.parametrize("opts,n,x0,x1", [
        ({}, 300, 22.0, 22.0),
        ({"n": "5"}, 5, 22.0, 22.0),
        ({"n": "7", "range": "10 30"}, 7, 10.0, 30.0),
        ({"n": "7", "kernel": "gaussian"}, 7, 22.0, 22.0),
        ({"n": "7", "area": "2"}, 7, 22.0, 22.0),
        ({"n": "7", "weight": "fweight", "wexp": "f"}, 7, 22.0, 22.0),
    ])
    def test_draws_twoways_zeros(self, mode, opts, n, x0, x1, tmp_path):
        rs, notes = _run(mode, tmp_path, {"type": "kdensity", "var": "c22",
                                          "options": opts})
        assert notes == []
        pts = _points(rs)
        assert len(pts) == 1, pts
        xs, ys = pts[0]
        assert len(xs) == n
        assert xs[0] == pytest.approx(x0) and xs[-1] == pytest.approx(x1)
        assert ys == [0.0] * n

    @_MODES
    def test_a_given_bandwidth_draws_the_kernel_peak(self, mode, tmp_path):
        rs, notes = _run(mode, tmp_path, {"type": "kdensity", "var": "c22",
                                          "options": {"n": "7",
                                                      "bwidth": "1"}})
        assert notes == []
        xs, ys = _points(rs)[0]
        assert xs == [22.0] * 7
        assert ys == pytest.approx([.3354102] * 7, abs=1e-7)


class TestAnAllMissingPlainLayer(helpers_of(_src.TestAnAllMissingPlainLayer)):
    @_MODES
    @pytest.mark.parametrize("plot", _PLAIN,
                             ids=lambda p: p["type"] + "-" + "-".join(
                                 v for k, v in p.items() if k != "type"))
    def test_draws_nothing_in_silence(self, mode, plot, tmp_path):
        p = dict(plot, options={})
        rs, notes = _run(mode, tmp_path, p)
        assert notes == [], notes
        assert not dr._dash_layer_drew_anything(rs)
