"""The served application's tests of test_contour_layers.py.

Split from test_contour_layers.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_contour_layers.py.
"""
import pytest  # noqa: F401

import test_contour_layers as _src
from split_helpers import helpers_of
from test_contour_layers import (  # noqa: F401
    _AUTO, _levels_drawn, _move_spec, _plot, bg, dr, hm, os, sf, tp,
    warnings)


class TestMoves(helpers_of(_src.TestMoves)):
    def test_served_refits(self):
        _label, _f, action, oracle = sf._MOVES[0]
        after = hm._moved(_move_spec(), action, "served", df=tp._DF)
        kept = hm._kept(_move_spec(), oracle, "served", df=tp._DF)
        assert _levels_drawn(after) == _levels_drawn(kept)


class TestServedCarries:

    def test_names(self, tmp_path):
        sp, dp = bg._write(tmp_path, tp._spec([_plot()]), _AUTO)
        app = os.path.join(str(tmp_path), "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(app)
        with open(app, encoding="utf-8") as fh:
            src = fh.read()
        for name in ("_dash_contour_zticks", "_dash_contour_cuts",
                     "_dash_contour_colours", "_dash_contour_line_style",
                     "_dash_contour_fill_levels",
                     "_dash_is_horizontal_opts"):
            assert "def %s(" % name in src, name
        for name in ("_DASH_CONTOUR_TYPES", "_DASH_CONTOUR_CAP_NOTE"):
            assert "\n%s = " % name in src, name
