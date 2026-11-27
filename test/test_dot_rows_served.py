"""The served application's tests of test_dot_rows.py.

Split from test_dot_rows.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_dot_rows.py.
"""
import pytest  # noqa: F401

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
        import test_served_linked_views as tlv
        sp, dp = tlv._write_inputs(tmp_path, _move_spec())
        app = os.path.join(str(tmp_path), "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(app)
        with open(app, encoding="utf-8") as fh:
            src = fh.read()
        assert re.search(r"^_DASH_DOTS_MAX = 2000000$", src, re.M)
        assert "def _dot_positions" in src and "def dots_style" in src
