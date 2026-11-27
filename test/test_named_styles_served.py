"""The served application's tests of test_named_styles.py.

Split from test_named_styles.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_named_styles.py.
"""
import pytest  # noqa: F401

import test_named_styles as _src
from split_helpers import helpers_of
from test_named_styles import (  # noqa: F401
    GlyphRenderer, P3, _hex, drawn_renderers, plot_for)

pytestmark = pytest.mark.batch


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_served_style_survives_a_move(self, tmp_path):
        import test_served_linked_views as lv
        spec = lv._spec([lv._graph("g1", plots=[
            plot_for("scatter", {"pstyle": "p3"})], scheme="stcolor")],
            [lv._filter("range")], link="")
        doc = lv._served_doc(tmp_path, spec)

        def look():
            [r] = [r for r in drawn_renderers(
                       doc.select({"type": GlyphRenderer}))
                   if type(r.glyph).__name__ == "Scatter"]
            return _hex(r.glyph.fill_color), lv._drawn_served(r)

        before = look()
        lv._fire(doc, "price", (4000.0, 5000.0))
        after = look()
        assert before[0] == after[0] == P3
        assert before[1] != after[1]
