"""The served application's tests of test_reserved_names.py.

Split from test_reserved_names.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_reserved_names.py.
"""
import pytest  # noqa: F401

import test_reserved_names as _src
from split_helpers import helpers_of
from test_reserved_names import (  # noqa: F401
    DashRenderer, Div, Document, GridBox, Select, Tabs, _LAYOUTS,
    _PANELS, _SEQ, _cards, _figures, _graph, _kpi, _load_app,
    _one_refusal, _panel_titles, _refusals, _reserved_df, _saved,
    _served, _spec, _titles, _write_inputs, dr, drawn_renderers,
    figure_in, os, re, render_models, warnings)


class TestAGraphNamedLikeAPanel(helpers_of(_src.TestAGraphNamedLikeAPanel)):
    @pytest.mark.parametrize("layout, tabs", _LAYOUTS)
    def test_the_served_app(self, tmp_path, layout, tabs):
        doc, built, session = _served(tmp_path, self._spec(layout, tabs))
        assert _panel_titles(_figures(doc)) == _PANELS
        _one_refusal(built, "graph", "g1__by__0")
        # Reported once, when the app is built: not again on each session.
        assert _refusals(session) == []

    def test_the_two_modes_say_the_same(self, tmp_path):
        spec = self._spec("auto", "")
        _, _, saved = _saved(tmp_path, spec)
        _, built, _ = _served(tmp_path, spec)
        assert len(_refusals(saved)) == 1
        assert _refusals(saved) == _refusals(built)


class TestAKpiNamedLikeACard(helpers_of(_src.TestAKpiNamedLikeACard)):
    def test_the_served_app(self, tmp_path):
        doc, built, session = _served(tmp_path, self._spec())
        assert all(title != "PLAIN"
                   for _, title in _cards(doc.select({"type": Div})))
        # ...and k1 is drawn, as on the saved page: the all() above held
        # for a served document with no card at all.
        assert _cards(doc.select({"type": Div})) == [("k1", "K1")]
        _one_refusal(built, "KPI", "k1__by__0")
        assert _refusals(session) == []


class TestAKpiNamedLikeAGraphsPanel(helpers_of(_src.TestAKpiNamedLikeAGraphsPanel)):
    def test_the_served_app(self, tmp_path):
        doc, built, _ = _served(tmp_path, self._spec())
        [box] = list(doc.select({"type": GridBox}))
        # Flipped (BUGS.md "A graph's canvas ended before its own x axis, x
        # title and colour key labels"): a cell is the figure's graph region
        # box, which holds the figure.
        cells = [(getattr(getattr(figure_in(m), "title", None), "text",
                          "card"),
                  r, c, cs) for m, r, c, _rs, cs in box.children]
        assert cells == [("g1", 0, 0, 6), ("g2", 0, 6, 6)]
        _one_refusal(built, "KPI", "g2__by__0")


class TestTheBootstrapPagesOwnKeys:
    """The saved layout(bs) page keys its tab strip __tabs__ and its
    filters __fw_0__, ...  A graph of either name replaced the part, or the
    part the graph; refused, each part is on the page once."""

    @staticmethod
    def _roots(r, page):
        """What the page embeds, in page order."""
        ids = {f.id: "figure:" + k for k, f in r.figures.items()}
        # Flipped (BUGS.md "A graph's canvas ended before its own x axis, x
        # title and colour key labels"): an embedded root is the figure's graph region
        # box, which holds the figure.
        ids.update({f._dash_region_cell.id: "figure:" + k
                    for k, f in r.figures.items()
                    if getattr(f, "_dash_region_cell", None) is not None})
        ids.update({w.id: "filter" for w in r.filter_widgets})
        body = page[page.index('<div class="db-container">'):]
        return [ids.get(x, "other") for x in
                re.findall(r'data-root-id="([^"]+)"', body)]

    def test_a_graph_named_like_the_tab_strip(self, tmp_path):
        spec = _spec([_graph("g1"), _graph("__tabs__")], layout="bs",
                     tabs="A: g1")
        r, page, msgs = _saved(tmp_path, spec)
        roots = self._roots(r, page)
        assert roots.count("other") == 1          # the tab strip, once
        assert "figure:__tabs__" not in roots
        _one_refusal(msgs, "graph", "__tabs__")
        doc, built, _ = _served(tmp_path, spec)
        tabs = list(doc.select({"type": Tabs}))
        assert len(tabs) == 1 and [p.title for p in tabs[0].tabs] == ["A"]
        assert _titles(_figures(doc)) == ["g1"]
        _one_refusal(built, "graph", "__tabs__")

    def test_a_graph_named_like_a_filter(self, tmp_path):
        spec = _spec([_graph("g1"), _graph("__fw_0__")], layout="bs",
                     filter="foreign, type(dropdown)")
        r, page, msgs = _saved(tmp_path, spec)
        roots = self._roots(r, page)
        # Flipped (WP-31 H2f): ["filter", "figure:g1"] was right until the
        # filter row ended in its Reset filters button, the "other" root.
        # Flipped (WP-31 H1): ["filter", "other", "figure:g1"] was right
        # until the saved page's error status line (a hidden Div, the
        # first "other") was embedded beside the filters, before Reset.
        assert roots == ["filter", "other", "other", "figure:g1"]
        _one_refusal(msgs, "graph", "__fw_0__")
        doc, built, _ = _served(tmp_path, spec)
        assert _titles(_figures(doc)) == ["g1"]
        assert len(list(doc.select({"type": Select}))) == 1
        _one_refusal(built, "graph", "__fw_0__")


class TestARepeatedName:
    """A spec that names two items alike drew one of them, in both modes.
    The first is drawn and the repeat is refused aloud -- graphs are read
    before KPI cards, so a card named like a graph is the repeat."""

    @pytest.mark.parametrize("graphs, kpis, kind, name, figs, cards", [
        ([("g1", "FIRST"), ("g1", "SECOND")], [], "graph", "g1",
         ["FIRST"], []),
        ([("g0", "g0")], [("k1", "FIRST"), ("k1", "SECOND")], "KPI", "k1",
         ["g0"], [("k1", "FIRST")]),
        ([("g1", "GRAPH")], [("g1", "CARD")], "KPI", "g1", ["GRAPH"], []),
    ])
    def test_the_first_is_drawn_in_both_modes(self, tmp_path, graphs, kpis,
                                              kind, name, figs, cards):
        spec = _spec([_graph(n, title=t) for n, t in graphs],
                     [_kpi(n, title=t) for n, t in kpis])
        r, page, msgs = _saved(tmp_path, spec)
        assert _titles(r.figures.values()) == figs
        assert _cards(r.kpi_divs.values()) == cards
        _one_refusal(msgs, kind, name)
        doc, built, _ = _served(tmp_path, spec)
        assert _titles(_figures(doc)) == figs
        assert _cards(doc.select({"type": Div})) == cards
        _one_refusal(built, kind, name)


class TestTheDashPrefix(helpers_of(_src.TestTheDashPrefix)):
    @pytest.mark.parametrize("name", [
        "__dash_row__", "__dash_mlabel_y", "__dash_xjit",
        "__dashfix0a1b2c3d4e5f", "__dash",
    ])
    def test_a_column_under_the_prefix_is_refused_in_both_modes(
            self, tmp_path, name):
        df = _reserved_df(name)
        spec = _spec([_graph("g1")])
        sp, dp = _write_inputs(tmp_path, spec, df=df)
        with pytest.raises(ValueError, match="reserved") as exc:
            DashRenderer(sp, dp)
        assert "__dash" in str(exc.value)
        ap = os.path.join(str(tmp_path), "app_%d.py" % next(_SEQ))
        with pytest.raises(ValueError, match="reserved") as exc2:
            dr.ServerAppBuilder(sp, dp).build(ap)
        assert "__dash" in str(exc2.value)

    def test_a_qualifier_column_the_spec_names_still_passes(self, tmp_path):
        df = _reserved_df("__dashq1", values=[1.0, 0.0, 1.0, 0.0])
        graph = _graph("g1")
        graph["qual_col"] = "__dashq1"
        spec = _spec([graph])
        sp, dp = _write_inputs(tmp_path, spec, df=df)
        r = DashRenderer(sp, dp)
        render_models(r)
        [fig] = list(r.figures.values())
        [sc] = [x for x in drawn_renderers(fig)
               if type(x.glyph).__name__ == "Scatter"]
        # The qualifier keeps rows 0 and 2 (mpg 22.0, 25.0); the column
        # itself never reaches the source.
        assert list(sc.data_source.data["mpg"]) == [22.0, 25.0]
        assert "__dashq1" not in sc.data_source.data
        ap = os.path.join(str(tmp_path), "app_%d.py" % next(_SEQ))
        dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            assert "__dashq1" not in fh.read()

    @pytest.mark.parametrize("name, mode", [
        ("__mlabel__y", "mlabel"),
        ("_x_jit", "jitter"),
        ("__mlabel_values__", "mlabel"),
        ("_y_jit", "jitter"),
        ("x", "plain"),
        ("top", "plain"),
    ])
    def test_a_name_dash_no_longer_makes_is_drawn_with_its_own_values(
            self, tmp_path, name, mode):
        values = [22.0, 17.0, 25.0, 30.0]
        df = _reserved_df(name, values=values)
        options = {}
        if mode == "jitter":
            options["jitter"] = "5"
        elif mode == "mlabel":
            options["mlabel"] = name
        plot = {"type": "scatter", "yvar": name, "xvar": "weight",
                "options": options}
        spec = _spec([{"plots": [plot],
                       "graph_options": {"name": "g1", "title": "g1"},
                       "if_expr": "", "in_expr": ""}])
        sp, dp = _write_inputs(tmp_path, spec, df=df)

        r = DashRenderer(sp, dp)
        render_models(r)
        [fig] = list(r.figures.values())
        [renderer] = [x for x in drawn_renderers(fig)
                      if type(x.glyph).__name__ == "Scatter"]
        src = renderer.data_source
        assert list(src.data[name]) == values
        if mode == "mlabel":
            text_col = dr._DASH_MLABEL_PREFIX + name
            assert text_col in src.data
            # the variable's %9.0g, as `display %9.0g 22' writes it
            assert list(src.data[text_col]) == ["22", "17", "25", "30"]

        ap = os.path.join(str(tmp_path), "app_%d.py" % next(_SEQ))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            ns = _load_app(fh.read(), "own_%d" % next(_SEQ))
        doc = Document()
        ns["make_document"](doc)
        [sfig] = _figures(doc)
        [srenderer] = [x for x in drawn_renderers(sfig)
                       if type(x.glyph).__name__ == "Scatter"]
        assert list(srenderer.data_source.data[name]) == values
