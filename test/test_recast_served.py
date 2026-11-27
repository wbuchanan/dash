"""The served application's tests of test_recast.py.

Split from test_recast.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_recast.py.
"""
import pytest  # noqa: F401

import test_recast as _src
from split_helpers import helpers_of
from test_recast import (  # noqa: F401
    _glyphs, _points, jo, plot_for, tp)


class TestRecastAfterAMove(helpers_of(_src.TestRecastAfterAMove)):
    def test_kdensity_area_served(self):
        """After a dropdown move the served app redraws the recast density
        over the kept rows, as the un-recast density."""
        move = tp._MOVES[0]
        _, filt, action, _ = move
        out = []
        for opts in ({"recast": "area"}, {}):
            spec = tp._spec(plots=[plot_for("kdensity", opts)],
                            build_options={"filter": filt})
            doc, _ = jo._served_move(spec, tp._DF, action)
            fig = jo._served_figs(doc)[0]
            out.append((_glyphs(fig), _points(fig)))
        # Flipped (WP-34 PIC-1): the fill, its outline ring and its key
        # swatch (A-6).
        assert out[0][0] == ["VArea", "Line", "Quad"] and out[0][1]
        assert out[0][1] == out[1][1]
