"""The served application's tests of test_export_composite.py.

Split from test_export_composite.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_export_composite.py.
"""
import pytest  # noqa: F401

import test_export_composite as _src
from split_helpers import helpers_of
from test_export_composite import (  # noqa: F401
    Div, InlineStyleSheet, Select, _PNG, _SVG, _acts, _cb,
    _check_composite, _composite_spec, _top_grids, dr, gridplot, tsvg,
    tt)


class TestTheActions(helpers_of(_src.TestTheActions)):
    def test_a_second_call_updates_not_adds(self, tmp_path, mode):
        grid = gridplot([[tsvg._fig(), tsvg._fig()]])
        d1, d2 = Div(text="a"), Div(text="b")
        comp = {"header": ["", ""], "header_ids": [d1.id, ""],
                "widget_ids": [], "tabs_id": "", "kpi_ids": [],
                "table_ids": []}
        dr._dash_name_save(grid, None, composite=comp)
        dr._dash_name_save(grid, None,
                           composite=dict(comp, header_ids=[d2.id, ""]))
        (svg,) = _acts(grid, _SVG)
        (png,) = _acts(grid, _PNG)
        for act in (svg, png):
            assert act.callback.args["header_ids"][0] == d2.id
        # without composite, a plain grid keeps today's one action
        plain = gridplot([[tsvg._fig()]])
        dr._dash_name_save(plain)
        assert _acts(plain, _PNG) == []
        assert _acts(plain, _SVG)[0].callback.code == dr._DASH_SVG_SAVE_JS

    # Parametrized over both formats: written in test_export_composite.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_sub_grids_keep_the_grid_alone_svg = _src.TestTheActions.test_by_sub_grids_keep_the_grid_alone_svg
    test_only_ids_and_names_reach_the_args = _src.TestTheActions.test_only_ids_and_names_reach_the_args
    test_tab_grids_and_bs_items_get_them = _src.TestTheActions.test_tab_grids_and_bs_items_get_them
    test_three_controls_on_the_top_grid_both_modes = _src.TestTheActions.test_three_controls_on_the_top_grid_both_modes


class TestPrint(helpers_of(_src.TestPrint)):
    @pytest.mark.parametrize("layout", ["auto", "bs"])
    def test_stylesheet_and_hook_present_both_modes(self, tmp_path, layout):
        spec = tt._spec([tt._graph("g1"), tt._graph("g2", [tt._LINE])],
                        filter="foreign, type(dropdown)", layout=layout)
        _r, page = tt._saved(tmp_path, spec)
        assert page.count("beforeprint") == 1
        assert page.count("@media print") >= 1
        assert "window.onerror = function" in page  # S52's hook beside it
        # the page-level rules name layout(bs)'s own markup only
        assert (".db-container { width: 1000px" in page) == (layout == "bs")
        doc, _ns, _src = tt._served(tmp_path, spec)
        cbs = doc.callbacks._js_event_callbacks["document_ready"]
        # D39 (D-53e): the hook draws each tab with the composite code
        assert [c.code for c in cbs].count(
            dr._DASH_COMPOSITE_JS + dr._DASH_PRINT_HOOK_JS) == 1
        (hook,) = [c for c in cbs if c.name == "dash_print"]

    def test_toolbars_and_filters_hide(self, tmp_path):
        spec = tt._spec([tt._graph("g1"), tt._graph("g2", [tt._LINE])],
                        filter="foreign, type(dropdown)")
        doc, _ns, _src = tt._served(tmp_path, spec)
        (g,) = _top_grids(doc.roots)
        hide = [s for s in g.toolbar.stylesheets
                if isinstance(s, InlineStyleSheet)
                and s.css == dr._DASH_PRINT_HIDE_CSS]
        assert len(hide) == 1
        (sel,) = [m for m in doc.models if isinstance(m, Select)]
        assert hide[0] in sel.stylesheets


class TestInChrome(helpers_of(_src.TestInChrome)):
    def test_served_composite(self, tmp_path):
        from bokeh.embed import file_html
        from bokeh.resources import INLINE
        cb = _cb()
        src = tt._app_source(tmp_path, _composite_spec(cb), cb._frame(20))
        doc = tt._session(tt._load_app(src, "composite_served"))
        page = tsvg._write(file_html(list(doc.roots), INLINE, "served"),
                           "served.html")
        with cb._CspProbe(cb._url(page)) as p:
            _check_composite(p)
            assert p.js_errors() == [], p.js_errors()
