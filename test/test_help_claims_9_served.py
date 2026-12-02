"""The served application's tests of test_help_claims_9.py.

Split from test_help_claims_9.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_help_claims_9.py.
"""
import pytest  # noqa: F401

import test_help_claims_9 as _src
from split_helpers import helpers_of
from test_help_claims_9 import (  # noqa: F401
    _HERE, _ROOT)


class TestRecastHorizontalDifference(helpers_of(_src.TestRecastHorizontalDifference)):
    def test_dash_draws_the_transpose(self):
        """dash draws histogram mpg, recast(bar) horizontal as horizontal
        bars whose right ends are the bins' heights (a guard of the
        documented behaviour), in both modes."""
        import sys
        sys.path.insert(0, _HERE)
        sys.path.insert(0, _ROOT)
        import join_order_helpers as jo
        import mode_parity_helpers as tp
        from server_layer_defects_helpers import plot_for
        from conftest import drawn_renderers
        spec = tp._spec(plots=[plot_for(
            "histogram", {"recast": "bar", "horizontal": "horizontal"})])
        plain = tp._spec(plots=[plot_for("histogram")])
        tops = sorted(float(v) for f in jo._saved_figs(jo._saved(
            plain, tp._DF)) for r in drawn_renderers(f)
            if type(r.glyph).__name__ == "Quad"
            for v in r.data_source.data["top"])
        for figs in (jo._saved_figs(jo._saved(spec, tp._DF)),
                     jo._served_figs(jo._served(spec, tp._DF))):
            bars = [r for f in figs for r in drawn_renderers(f)
                    if type(r.glyph).__name__ == "HBar"]
            assert bars
            got = sorted(float(v) for r in bars
                         for v in r.data_source.data[r.glyph.right])
            assert got == tops
