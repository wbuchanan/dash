"""The served application's tests of test_bare_intensity.py.

Split from test_bare_intensity.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_bare_intensity.py.
"""
import pytest  # noqa: F401

import test_bare_intensity as _src
from split_helpers import helpers_of

from test_bare_intensity import (  # noqa: F401
    _drawn, _served, _spec, plot_for)


class TestAfterAFilterMove:
    """The served app redraws a layer through the same mapper after a
    move: the colours of a bare form survive it."""

    def test_colours_survive(self):
        spec = _spec([plot_for("scatter", {"mcolor": "*.5"}),
                      plot_for("bar", {"fcolor": "*.7"})],
                     {"scheme": "s2color", "filter": "foreign"},
                     {"title": "T, color(*.5)",
                      "xline": "3000, lcolor(%50)"})
        doc, _w = _served(spec)
        fig = [m for root in doc.roots for m in root.references()
               if type(m).__name__ == "figure"][0]
        before = _drawn(fig)
        sel = [m for root in doc.roots for m in root.references()
               if type(m).__name__ in ("Select", "MultiChoice",
                                       "MultiSelect")]
        assert sel, "no filter widget"
        w = sel[0]
        opts = [o[0] if isinstance(o, (list, tuple)) else o
                for o in w.options]
        w.value = (opts[-1] if type(w).__name__ == "Select"
                   else [opts[-1]])
        after = _drawn(fig)
        # p1 navy*.5; p2's maroon*.7 at the bar's intensity; the heading
        # dknavy*.5; the xyline colour at half opacity.
        for fam, pair in (("fill", ("#8da3b7", 1.0)),
                          ("fill", ("#c18e91", 1.0)),
                          ("text", ("#8f96a9", 1.0)),
                          ("stroke", ("#c10534", 0.5))):
            assert pair in before[fam], (fam, pair, sorted(before[fam]))
        assert after == before


class TestEverySite(helpers_of(_src.TestEverySite)):
    # Parametrized over both formats: written in test_bare_intensity.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestEverySite.test_probe
