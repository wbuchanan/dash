"""The served application's tests of test_help_claims_8.py.

Split from test_help_claims_8.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_help_claims_8.py.
"""
import pytest  # noqa: F401

import test_help_claims_8 as _src
from split_helpers import helpers_of
from test_help_claims_8 import (  # noqa: F401
    _one_graph, _pending_names, _served_fingerprint, _served_pair)


class TestAnUnsupportedOptionIsInertWhenServed(helpers_of(_src.TestAnUnsupportedOptionIsInertWhenServed)):
    @pytest.mark.parametrize("opt", sorted(set(_pending_names(
        "_dash_parse_plot_opts"))))
    def test_plot_level(self, tmp_path, opt):
        first, second = _served_pair(tmp_path, opt, "plot")
        assert first == second, "plot-level %s() changes the served app" % opt

    # Flipped (WP-33 D-33-11.b, batch 33.4 gate): parametrised over the
    # graph-level pending list, which is empty today, so it only skipped.
    def test_graph_level(self, tmp_path):
        for opt in sorted(set(_pending_names("_dash_parse_graph_opts"))):
            first, second = _served_pair(tmp_path, opt, "graph")
            assert first == second, (
                "graph-level %s() changes the served app" % opt)

    def test_the_fingerprint_sees_a_live_option(self, tmp_path):
        """Guards the guard: mcolor() must change it."""
        from test_unsupported_report_is_true import _DF as UDF
        fps = []
        for col in ("red", "blue"):
            spec = _one_graph([{"type": "scatter", "yvar": "mpg",
                                "xvar": "weight",
                                "options": {"mcolor": col}}])
            fps.append(_served_fingerprint(tmp_path, spec, UDF, "live" + col))
        assert fps[0] != fps[1]
