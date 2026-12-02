"""The served application's tests of test_link_groups_brush.py.

Split from test_link_groups_brush.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_link_groups_brush.py.
"""
import pytest  # noqa: F401

import test_link_groups_brush as _src
from split_helpers import helpers_of
from link_groups_brush_helpers import _card_value, _glyph_renderers
from test_link_groups_brush import (
    DataTable,
    _DF,
    _FOUR,
    _graph,
    _hist_renderer,
    _kpi,
    _ns_alphas,
    _saved,
    _served,
    _served_figs,
    _spec,
    dr,
    np)


class TestLinkGroups(helpers_of(_src.TestLinkGroups)):
    def test_flat_names_are_the_union(self):
        names = ["g1", "g2", "g3", "g4"]
        assert dr._dash_link_names("g1 g2 || g3 g4", names) == [
            "g1", "g2", "g3", "g4"]
        assert dr._dash_link_names("g2 g1", names) == ["g2", "g1"]
        assert dr._dash_link_names("_all", names) == names

    def test_two_groups_two_sources_served(self, tmp_path):
        doc, _ = _served(_spec(_FOUR, link="g1 g2 || g3 g4"), tmp_path)
        figs = _served_figs(doc)
        srcs = [_glyph_renderers(f)[0].data_source for f in figs]
        assert len({id(x) for x in srcs}) == 2, (
            "four graphs in two link groups drew from %d sources"
            % len({id(x) for x in srcs}))
        by = {}
        for x in srcs:
            by.setdefault(id(x), []).append(x)
        assert sorted(len(v) for v in by.values()) == [2, 2]


class TestBrushFilter(helpers_of(_src.TestBrushFilter)):
    def test_nonselection_alpha_is_zero_under_filter_both_modes(
            self, tmp_path):
        spec = _spec(_FOUR[:2], link="_all", brush="filter")
        r = _saved(spec)
        for n in ("g1", "g2"):
            assert _ns_alphas(r.figures[n]) and all(
                a == 0.0 for a in _ns_alphas(r.figures[n])), n
        doc, _ = _served(spec, tmp_path)
        for f in _served_figs(doc):
            assert _ns_alphas(f) and all(a == 0.0 for a in _ns_alphas(f))

    def test_the_served_table_view_follows_a_brush(self, tmp_path):
        """The served app's linked data table lists the selected rows,
        capped, and every row again (its cap) when the selection clears."""
        graphs = [_graph("g1", go={"table": "rows(2)"}), _graph("g2")]
        doc, _ = _served(_spec(graphs, link="_all", brush="filter"),
                         tmp_path)
        [dt] = list(doc.select({"type": DataTable}))
        f1 = [f for f in _served_figs(doc)
              if getattr(f, "_dash_table", None)][0]
        src = _glyph_renderers(f1)[0].data_source
        src.selected.indices = [1, 4, 7]
        picked = {src.data["index"][i] for i in (1, 4, 7)}
        tl = list(dt.source.data["index"])
        assert list(dt.view.filter.indices) == [
            i for i, v in enumerate(tl) if v in picked][:2]
        src.selected.indices = []
        assert list(dt.view.filter.indices) == [0, 1]

    def test_served_cb_recomputes_every_card(self, tmp_path):
        doc, _ = _served(_spec(_FOUR[:2], link="_all", brush="filter",
                               kpis=[_kpi("filter")]), tmp_path)
        src = _glyph_renderers(_served_figs(doc)[0])[0].data_source
        src.selected.indices = [0, 1, 2]
        from bokeh.models import Div
        texts = [d.text for d in doc.select({"type": Div})
                 if "kpi_val_k1" in (d.text or "")]
        want = float(_DF["mpg"].iloc[[0, 1, 2]].mean())
        assert texts and _card_value(texts[0]) == pytest.approx(want,
                                                                 abs=1e-3)


class TestBinRows(helpers_of(_src.TestBinRows)):
    def test_served_cb_maps_bins_to_rows(self, tmp_path):
        doc, _ = _served(_spec([_graph("g1", "histogram")],
                               kpis=[_kpi()]), tmp_path)
        hr = None
        for f in _served_figs(doc):
            hr = _hist_renderer(f) or hr
        assert hr is not None, "the served histogram's bins carry no rows"
        members = hr.data_source.data["__dash_bin_rows"]
        hr.data_source.selected.indices = [0]
        from bokeh.models import Div
        texts = [d.text for d in doc.select({"type": Div})
                 if "kpi_val_k1" in (d.text or "")]
        rows = members[0]
        want = float(_DF["mpg"].iloc[list(rows)].mean())
        assert texts and _card_value(texts[0]) == pytest.approx(want,
                                                                 abs=1e-3)


class TestIntersection(helpers_of(_src.TestIntersection)):
    def test_the_served_app_agrees(self, tmp_path):
        doc, _ = _served(_spec(_FOUR[:2], kpis=[_kpi()]), tmp_path)
        f1, f2 = _served_figs(doc)[:2]
        s1 = _glyph_renderers(f1)[0].data_source
        s2 = _glyph_renderers(f2)[0].data_source
        s1.selected.indices = [0, 1, 2, 3, 4]
        s2.selected.indices = [3, 4, 5, 6]
        l1 = {s1.data["index"][i] for i in (0, 1, 2, 3, 4)}
        l2 = {s2.data["index"][i] for i in (3, 4, 5, 6)}
        from bokeh.models import Div
        texts = [d.text for d in doc.select({"type": Div})
                 if "kpi_val_k1" in (d.text or "")]
        # The served frame's rows are page ranks; read the values back by
        # the labels each source carries.
        vals = dict(zip(s1.data["index"], s1.data["mpg"]))
        vals.update(zip(s2.data["index"], s2.data["mpg"]))
        want = float(np.mean([vals[i] for i in sorted(l1 & l2)]))
        assert texts and _card_value(texts[0]) == pytest.approx(want,
                                                                 abs=1e-3)
        s2.selected.indices = []
        texts = [d.text for d in doc.select({"type": Div})
                 if "kpi_val_k1" in (d.text or "")]
        want1 = float(np.mean([vals[i] for i in sorted(l1)]))
        assert _card_value(texts[0]) == pytest.approx(want1, abs=1e-3)
