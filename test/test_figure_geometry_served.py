"""The served application's tests of test_figure_geometry.py.

Split from test_figure_geometry.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_figure_geometry.py.
"""
import pytest  # noqa: F401

import test_figure_geometry as _src
from split_helpers import helpers_of
from test_figure_geometry import (  # noqa: F401
    _MODES, _ONE, _truth, tbk)


class TestSizeUnits(helpers_of(_src.TestSizeUnits)):
    @pytest.mark.parametrize("key", ["U_abc", "U_10CMup"])
    def test_a_word_is_passed_on(self, key):
        import re
        import warnings
        row = _truth()[key]
        assert row["rc"] == 0 and row["inches"] == [7.5, 4.5], row
        opt, val = re.search(r"([xy]size)\((.*)\)$", row["command"]).groups()
        for mode in _MODES:
            spec = tbk._spec([tbk._graph("g1", _ONE, {opt: val},
                                         title=False)], scheme="stcolor")
            roots, notes, _ = tbk._build(mode, spec)
            figs = [m for r in roots for m in r.references()
                    if type(m).__name__ == "figure"]
            # The scheme's size: the graph stretches at its shape.
            assert figs[0].sizing_mode != "fixed", mode
            # Flipped (WP-49 LT-25): the note is twoway's graphsize note,
            # naming the value (noted_option_truth.json lt25 xsize_abc).
            assert any("named style %s not found in class graphsize" % val
                       in n for n in notes), (mode, notes)
