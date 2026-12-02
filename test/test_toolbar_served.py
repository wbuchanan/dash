"""The served application's tests of test_toolbar.py.

Split from test_toolbar.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_toolbar.py.
"""
import pytest  # noqa: F401

import test_toolbar as _src
from split_helpers import helpers_of
from toolbar_helpers import (
    _CORPUS,
    _LINE,
    _graph,
    _names,
    _saved,
    _served,
    _spec)
from test_toolbar import (
    SaveTool,
    Tabs,
    WheelZoomTool,
    _assert_grid_saves_as_dashboard,
    _assert_nine_tools,
    _assert_no_shared_tools,
    _fig,
    _figures,
    _grids,
    _page_save_filenames,
    _save_of,
    _saved_models,
    _saves_of,
    _served_models,
    _walk,
    dr,
    plot_for)
import mode_parity_helpers as tp  # noqa: E402


class TestTheServedApp(helpers_of(_src.TestTheServedApp)):
    @pytest.mark.parametrize("case", sorted(_CORPUS))
    def test_no_two_figures_share_a_tool(self, tmp_path, case):
        """The app used to build ONE list of five tools and hand it to every
        figure, so every toolbar in the document held the same objects."""
        doc, _, _ = _served(tmp_path, _CORPUS[case]())
        figs = _figures(_served_models(doc))
        assert len(figs) >= 2, case
        _assert_no_shared_tools(figs, case)

    @pytest.mark.parametrize("case", sorted(_CORPUS))
    def test_every_figure_has_the_nine_tools_in_order(self, tmp_path, case):
        doc, _, _ = _served(tmp_path, _CORPUS[case]())
        figs = _figures(_served_models(doc))
        assert figs, case
        for i, f in enumerate(figs):
            _assert_nine_tools(f, (case, i))

    @pytest.mark.parametrize("case", sorted(_CORPUS))
    def test_every_grid_saves_as_dashboard(self, tmp_path, case):
        doc, _, _ = _served(tmp_path, _CORPUS[case]())
        grids = _grids(_served_models(doc))
        assert grids, case
        for i, g in enumerate(grids):
            _assert_grid_saves_as_dashboard(g, (case, i))

    def test_tabs_and_a_by_graph_each_save_as_dashboard(self, tmp_path):
        doc, _, _ = _served(tmp_path, _CORPUS["a by() graph in a tab"]())
        models = _served_models(doc)
        (tabs,) = [m for m in models if isinstance(m, Tabs)]
        (panel,) = tabs.tabs
        inner = [g for g in _grids(list(_walk(panel.child)))
                 if g is not panel.child]
        assert len(inner) == 1, "the by() graph's own grid, inside the tab"
        for g in (panel.child, inner[0]):
            _assert_grid_saves_as_dashboard(g, "tab A")

    def test_layout_bs_saves_each_graph_under_its_name(self, tmp_path):
        """A served layout(bs) is a 12-column GridBox (WP-21), not a
        gridplot: nothing merges the toolbars, so each figure keeps its own,
        and its save button writes the graph under its own name -- as the
        saved page's does for the same spec.  (It used to fall back to a
        gridplot saved as dashboard.png; this test pinned that.)"""
        spec = _spec([_graph("g1"), _graph("g2", [_LINE])], layout="bs")
        doc, _, _ = _served(tmp_path, spec)
        models = _served_models(doc)
        assert not _grids(models), "the served layout(bs) is a gridplot again"
        # The toolbars hang off the figures, outside the layout walk.
        served = sorted(t.filename for t in doc.select({"type": SaveTool}))
        assert served == ["g1", "g2"]
        _r, html = _saved(tmp_path, spec)
        assert sorted(_page_save_filenames(html)) == served

    def test_the_app_reads_the_saved_renderer_s_list(self, tmp_path):
        _, ns, src = _served(tmp_path, _CORPUS["two graphs"]())
        assert "TOOLS = [" not in src and "tools=TOOLS" not in src
        assert "tools=_DASH_FIGURE_TOOLS" in src
        assert ns["_DASH_FIGURE_TOOLS"] == dr._DASH_FIGURE_TOOLS
        assert ns["_DASH_SAVE_NAME"] == dr._DASH_SAVE_NAME
        # the stem rule is the page's dash_save_stem, through the engine
        assert "_DASH_SAVE_NAME_RE" not in ns

    def test_the_app_s_copy_of_the_helpers_behaves_as_the_renderer_s(
            self, tmp_path):
        _, ns, _ = _served(tmp_path, _CORPUS["two graphs"]())
        for name in ("g1", "", None, "../g1", "a" * 33, "g\u00e9", 7):
            assert ns["_dash_save_filename"](name) == \
                dr._dash_save_filename(name), name
        f = _fig()
        assert ns["_dash_name_save"](f, "g9") is f
        assert _save_of(f).filename == "g9"


class TestBothModesAgree:
    """The saved page and the served document hold the same toolbars: the
    same tools in the same order on each figure, in document order, and the
    same save name on each grid.  ``test_mode_parity`` compares the tool
    types over its whole corpus; this compares the order and the names."""

    @pytest.mark.parametrize("case", sorted(_CORPUS))
    def test_the_same_toolbars(self, tmp_path, case):
        r, _ = _saved(tmp_path, _CORPUS[case]())
        doc, _, _ = _served(tmp_path, _CORPUS[case]())
        std, srv = _saved_models(r), _served_models(doc)
        std_figs, srv_figs = _figures(std), _figures(srv)
        assert len(std_figs) == len(srv_figs) >= 2, case
        assert [_names(f) for f in std_figs] == \
            [_names(f) for f in srv_figs], case
        std_grids, srv_grids = _grids(std), _grids(srv)
        assert len(std_grids) == len(srv_grids) >= 1, case
        assert [[t.filename for t in _saves_of(g)[0]] for g in std_grids] \
            == [[t.filename for t in _saves_of(g)[0]] for g in srv_grids], \
            case


class TestTheParityGuardSeesAToolbarDrift:
    """``test_mode_parity`` profiles each figure's tools IN ORDER and each
    grid's own toolbar (its save button and file name).  Guards the guard:
    a served document changed after the build, in one of those two ways,
    must differ from the saved one in that profile."""

    @staticmethod
    def _pair():
        spec = tp._spec(graphs=[("g1", [plot_for("scatter")]),
                                ("g2", [plot_for("line")])])
        return tp._standalone(spec)[0], tp._served(spec)[0]

    @staticmethod
    def _diffs(r, doc):
        """``(tree diffs, per-figure tool diffs)``, as test_mode_parity
        computes them."""
        std_figs, srv_figs = [], []
        std = tp._layout_tree(r._last_layout_root, std_figs)
        srv = [tp._layout_tree(x, srv_figs) for x in doc.roots]
        srv = srv[0] if len(srv) == 1 else srv
        assert len(std_figs) == len(srv_figs) == 2
        return (tp._diff(std, srv),
                [d for a, b in zip(std_figs, srv_figs)
                 for d in tp._diff(a["tools"], b["tools"])])

    def test_an_untouched_pair_agrees(self):
        assert self._diffs(*self._pair()) == ([], [])

    def test_the_same_tools_in_another_order_differ(self):
        r, doc = self._pair()
        fig = _figures(_served_models(doc))[0]
        tools = list(fig.tools)
        tools[1], tools[2] = tools[2], tools[1]
        fig.tools = tools
        tree, tools_diff = self._diffs(r, doc)
        assert tools_diff, "a reordered served toolbar compared equal"

    def test_a_grid_that_saves_under_another_name_differs(self):
        r, doc = self._pair()
        (grid,) = _grids(_served_models(doc))
        (save,), _ = _saves_of(grid)
        save.filename = None
        tree, _ = self._diffs(r, doc)
        assert tree, "a served grid with an unnamed save compared equal"


class TestWhatIsActiveWhenThePageOpens(helpers_of(_src.TestWhatIsActiveWhenThePageOpens)):
    def test_wheel_zoom_is_off_until_it_is_clicked(self, tmp_path):
        """BokehJS auto-activates a wheel tool only when it has a modifier
        key; with none, the wheel scrolls the page."""
        doc, _, _ = _served(tmp_path, _CORPUS["two graphs"]())
        r, _ = _saved(tmp_path, _CORPUS["two graphs"]())
        figs = list(r.figures.values()) + _figures(_served_models(doc))
        for f in figs:
            (w,) = [t for t in f.tools if isinstance(t, WheelZoomTool)]
            assert not w.modifiers, w.modifiers
            assert f.toolbar.active_scroll == "auto"

    # Parametrized over both formats: written in test_toolbar.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_toolbar_leaves_the_choice_to_bokeh = _src.TestWhatIsActiveWhenThePageOpens.test_every_toolbar_leaves_the_choice_to_bokeh


class TestTheByPng(helpers_of(_src.TestTheByPng)):
    # Parametrized over both formats: written in test_toolbar.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_lone_graphs_outline = _src.TestTheByPng.test_a_lone_graphs_outline
    test_the_hook = _src.TestTheByPng.test_the_hook
    test_wired_in_every_page = _src.TestTheByPng.test_wired_in_every_page
