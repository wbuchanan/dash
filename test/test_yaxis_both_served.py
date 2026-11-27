"""The served application's tests of test_yaxis_both.py.

Split from test_yaxis_both.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_yaxis_both.py.
"""
import pytest  # noqa: F401

import test_yaxis_both as _src
from split_helpers import helpers_of
from test_yaxis_both import (  # noqa: F401
    _both, _figure, dr, os, tempfile, tp, warnings)


class TestTokens(helpers_of(_src.TestTokens)):
    def test_served_copy(self):
        spec = tp._spec([_both()])
        _tag, sp, dp = tp._write(spec)
        with tempfile.TemporaryDirectory() as d:
            ap = os.path.join(d, "app.py")
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dr.ServerAppBuilder(sp, dp).build(ap)
            with open(ap, encoding="utf-8") as fh:
                src = fh.read()
        assert "def _dash_axis_numbers(" in src
        # Flipped (WP-31 C10c): the tie is _dash_axis_groups', which
        # generalises _dash_axes_tied to axes 1-9.
        assert "def _dash_axis_groups(" in src


class TestMoves(helpers_of(_src.TestMoves)):
    def test_served(self):
        from bokeh.models import Select
        doc, _w = tp._served(self._spec())
        w = [m for m in tp._widgets_of(doc) if isinstance(m, Select)][0]
        raw = [v for v, lab in w.options if lab == "Foreign"][0]
        tp._fire(w, raw)
        fig = _figure([m for root in doc.roots for m in root.references()])
        assert fig.extra_y_ranges["y2"] is fig.y_range
        # Foreign rows: mpg 17-30, price 4453-11385; one scale over both.
        assert fig.y_range.start <= 17.0 and fig.y_range.end >= 11385.0


class TestBothAxes(helpers_of(_src.TestBothAxes)):
    # Parametrized over both formats: written in test_yaxis_both.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_callers_do_not_reassign = _src.TestBothAxes.test_callers_do_not_reassign
    test_drawn_once = _src.TestBothAxes.test_drawn_once
    test_one_legend_key = _src.TestBothAxes.test_one_legend_key
    test_the_axes_show_the_same_ticks = _src.TestBothAxes.test_the_axes_show_the_same_ticks
    test_the_second_axis_exists = _src.TestBothAxes.test_the_second_axis_exists
    test_tied_layers_share_one_scale = _src.TestBothAxes.test_tied_layers_share_one_scale
    test_untied_axes_keep_their_scales = _src.TestBothAxes.test_untied_axes_keep_their_scales
    test_xaxis_both = _src.TestBothAxes.test_xaxis_both
