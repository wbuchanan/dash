"""The served application's tests of test_dot_rows.py.

Split from test_dot_rows.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_dot_rows.py.
"""
import pytest  # noqa: F401

import test_dot_rows as _src
from split_helpers import helpers_of

from test_dot_rows import (  # noqa: F401
    _dots_after, _move_spec, dr, np, os, re, warnings)


class TestAfterAServedMove:

    def test_span_follows_axis(self):
        """The served re-finish (_dash_refinish_axes ->
        _dash_finish_count_ticks -> _dash_finish_auto_bases) rebuilds the
        rows over the kept rows' axis: what the kept rows' own build
        draws."""
        after, kept = _dots_after("served")
        for a, k in zip(after, kept):
            assert np.allclose(a["y"], k["y"]) and list(a["x"]) == list(
                k["x"])


class TestTheServedCopy:

    def test_constant(self, tmp_path):
        from adversarial_matrix_helpers import _write_inputs  # noqa: E402
        sp, dp = _write_inputs(tmp_path, _move_spec())
        app = os.path.join(str(tmp_path), "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(app)
        with open(app, encoding="utf-8") as fh:
            src = fh.read()
        assert re.search(r"^_DASH_DOTS_MAX = 2000000$", src, re.M)
        # the rows are the page's own dash_fill_dots (ARCH-4 option B),
        # which _dot_fill runs in the app's engine on its copy of the
        # page's library
        assert "def _dot_fill" in src and "def dots_style" in src
        assert '"dash_fill_dots"' in src
        assert re.search(r"^_DASH_JS_LIBRARY_Z = ", src, re.M)


class TestBrushIgnoresDots(helpers_of(_src.TestBrushIgnoresDots)):
    # Parametrized over both formats: written in test_dot_rows.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test = _src.TestBrushIgnoresDots.test


class TestColorvar(helpers_of(_src.TestColorvar)):
    # Parametrized over both formats: written in test_dot_rows.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_dots_take_the_mapping = _src.TestColorvar.test_dots_take_the_mapping


class TestGeometry(helpers_of(_src.TestGeometry)):
    # Parametrized over both formats: written in test_dot_rows.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_extend_no = _src.TestGeometry.test_extend_no
    test_horizontal = _src.TestGeometry.test_horizontal
    test_ndots = _src.TestGeometry.test_ndots
    test_scale_from_the_axis = _src.TestGeometry.test_scale_from_the_axis


class TestJitter(helpers_of(_src.TestJitter)):
    # Parametrized over both formats: written in test_dot_rows.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_horizontal_rows_stay_on_the_data = _src.TestJitter.test_horizontal_rows_stay_on_the_data
    test_rows_stay_on_the_data = _src.TestJitter.test_rows_stay_on_the_data


class TestShape(helpers_of(_src.TestShape)):
    # Parametrized over both formats: written in test_dot_rows.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_order_and_tags = _src.TestShape.test_order_and_tags
    test_two_renderers = _src.TestShape.test_two_renderers


class TestStyle(helpers_of(_src.TestStyle)):
    # Parametrized over both formats: written in test_dot_rows.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_d_option = _src.TestStyle.test_d_option
    test_d_sizes = _src.TestStyle.test_d_sizes
    test_dstyle = _src.TestStyle.test_dstyle
    test_no_marker_option_reaches_the_dots = _src.TestStyle.test_no_marker_option_reaches_the_dots
    test_scheme_defaults = _src.TestStyle.test_scheme_defaults
