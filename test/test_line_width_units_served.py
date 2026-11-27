"""The served application's tests of test_line_width_units.py.

Split from test_line_width_units.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_line_width_units.py.
"""
import pytest  # noqa: F401

import test_line_width_units as _src
from split_helpers import helpers_of
from test_line_width_units import (  # noqa: F401
    plot_for, tp)


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_served_widths_survive_a_move(self):
        _, filt, action, _ = tp._MOVES[0]
        spec = tp._spec([plot_for("line", {"lwidth": "thick"})],
                        {"filter": filt})
        doc, _ = tp._served(spec)

        def widths():
            return sorted(r.glyph.line_width for m in doc.roots
                          for r in m.references()
                          if type(r).__name__ == "GlyphRenderer"
                          and type(r.glyph).__name__ == "Line")
        before = widths()
        w = [x for x in tp._widgets_of(doc)
             if type(x).__name__ == action[0]][0]
        raw = [v for v, lab in w.options if lab == action[1]][0]
        tp._fire(w, raw)
        assert widths() == before and before
