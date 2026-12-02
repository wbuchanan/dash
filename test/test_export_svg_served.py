"""The served application's tests of test_export_svg.py.

Split from test_export_svg.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_export_svg.py.
"""
import pytest  # noqa: F401

import test_export_svg as _src
from split_helpers import helpers_of
from export_svg_helpers import _write
from test_export_svg import Select, _cb, _export, _marked_spec, _marks, dr, tt


class TestTheServedCopy:

    def test_the_app_defines_the_names(self, tmp_path):
        _doc, ns, _src = tt._served(tmp_path, tt._CORPUS["two graphs"]())
        assert ns["_DASH_SVG_SAVE_JS"] == dr._DASH_SVG_SAVE_JS
        assert ns["_DASH_SVG_SAVE_ICON"] == dr._DASH_SVG_SAVE_ICON


class TestInChrome(helpers_of(_src.TestInChrome)):
    def test_served_doc_before_and_after_a_move(self, tmp_path):
        from bokeh.embed import file_html
        from bokeh.resources import INLINE
        import mode_parity_helpers as mp
        cb = _cb()
        spec = _marked_spec(cb)
        src = tt._app_source(tmp_path, spec, cb._frame(20))
        doc = tt._session(tt._load_app(src, "svg_served"))
        got = []
        for step in ("before", "after"):
            if step == "after":
                (w,) = [x for x in mp._widgets_of(doc)
                        if isinstance(x, Select)]
                mp._fire(w, [v for v, _l in w.options if v != w.value][0])
            page = _write(file_html(list(doc.roots), INLINE, "served"),
                          step + ".html")
            with cb._CspProbe(cb._url(page)) as p:
                entry, name = _export(p)
                # Flipped (WP-31 H2x): the whole dashboard on a top-level
                # grid (A30), as on the saved page.
                assert name == "dashboard-full.svg"
                got.append(_marks(entry))
                assert p.js_errors() == [], p.js_errors()
        assert got == [20, 10], got


class TestEveryToolbar(helpers_of(_src.TestEveryToolbar)):
    # Parametrized over both formats: written in test_export_svg.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_one_action_beside_each_save = _src.TestEveryToolbar.test_one_action_beside_each_save


class TestNoSvgBackend(helpers_of(_src.TestNoSvgBackend)):
    # Parametrized over both formats: written in test_export_svg.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_figures_keep_canvas_or_webgl = _src.TestNoSvgBackend.test_figures_keep_canvas_or_webgl
