"""The served application's tests of test_contour_layers.py.

Split from test_contour_layers.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_contour_layers.py.
"""
import pytest  # noqa: F401

import test_contour_layers as _src
from split_helpers import helpers_of
from test_contour_layers import (
    _AUTO,
    _levels_drawn,
    _move_spec,
    _plot,
    bg,
    dr,
    os,
    sf,
    tp,
    warnings)
import horizontal_moves_helpers as hm  # noqa: E402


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


class TestContourDraws(helpers_of(_src.TestContourDraws)):
    # Parametrized over both formats: written in test_contour_layers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_renderer_levels_and_colours = _src.TestContourDraws.test_renderer_levels_and_colours


class TestContourlineDraws(helpers_of(_src.TestContourlineDraws)):
    # Parametrized over both formats: written in test_contour_layers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_lines_only = _src.TestContourlineDraws.test_lines_only


class TestHorizontal(helpers_of(_src.TestHorizontal)):
    # Parametrized over both formats: written in test_contour_layers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_swapped = _src.TestHorizontal.test_swapped


class TestInterp(helpers_of(_src.TestInterp)):
    # Parametrized over both formats: written in test_contour_layers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each = _src.TestInterp.test_each


class TestTheCap(helpers_of(_src.TestTheCap)):
    # Parametrized over both formats: written in test_contour_layers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_note_and_frozen = _src.TestTheCap.test_note_and_frozen


class TestTheKey(helpers_of(_src.TestTheKey)):
    # Parametrized over both formats: written in test_contour_layers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_placement = _src.TestTheKey.test_placement
