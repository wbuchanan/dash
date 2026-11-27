"""The served application's tests of test_keyword_names.py.

Split from test_keyword_names.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_keyword_names.py.
"""
import pytest  # noqa: F401

import test_keyword_names as _src
from split_helpers import helpers_of
from test_keyword_names import (  # noqa: F401
    Div, _FIGURE, _HIST, _MEAN_MPG, _cards, _graph, _kpi, _linked,
    _move_price, _rows, _saved, _saved_cells, _served, _served_cells,
    _spec, dr)


class TestAKpiIsOneCard(helpers_of(_src.TestAKpiIsOneCard)):
    @pytest.mark.parametrize("mode", ["filter", "brush", "both"])
    def test_a_by_graph_named_like_the_mode_does_not_split_it(
            self, tmp_path, mode):
        spec = _spec([_graph(mode, by="foreign")], [_kpi("k1", update=mode)])
        r, _, _ = _saved(tmp_path, spec)
        assert _cards(r.kpi_divs.values()) == [("k1", _MEAN_MPG)]
        doc, _ = _served(tmp_path, spec)
        assert _cards(doc.select({"type": Div})) == [("k1", _MEAN_MPG)]

    def test_an_update_naming_a_by_graph_is_still_one_card(self, tmp_path):
        """A spec that did not come through dash.ado, as P6-24's tests
        wrote it: the saved page split the card, the served app did not."""
        spec = _spec([_graph("g1", by="foreign")], [_kpi("k1", update="g1")])
        r, _, _ = _saved(tmp_path, spec)
        assert _cards(r.kpi_divs.values()) == [("k1", _MEAN_MPG)]
        doc, _ = _served(tmp_path, spec)
        assert _cards(doc.select({"type": Div})) == [("k1", _MEAN_MPG)]

    def test_over_a_linked_by_graph_the_card_shows_its_value(self, tmp_path):
        """The per-panel cards over a linked by() graph showed the
        placeholder, a panel of a linked graph having no source."""
        spec = _spec([_graph("g1", by="foreign"), _graph("g2")],
                     [_kpi("k1", update="g1")], link="g1 g2")
        r, _, _ = _saved(tmp_path, spec)
        assert _cards(r.kpi_divs.values()) == [("k1", _MEAN_MPG)]
        doc, _ = _served(tmp_path, spec)
        assert _cards(doc.select({"type": Div})) == [("k1", _MEAN_MPG)]


class TestLinkAll(helpers_of(_src.TestLinkAll)):
    @pytest.mark.parametrize("link", ["_all", "_all g2", "g2 _all"])
    def test_all_links_every_graph_in_both_modes(self, tmp_path, link):
        spec = _spec([_graph("g1"), _graph("g2"), _graph("g3")], link=link)
        r, _, _ = _saved(tmp_path, spec)
        assert _linked(r.figures.values()) == [["g1", "g2", "g3"]]
        doc, _ = _served(tmp_path, spec)
        assert _linked(doc.select({"type": _FIGURE})) == [["g1", "g2", "g3"]]

    def test_names_link_those_graphs_only(self, tmp_path):
        spec = _spec([_graph("g1"), _graph("g2"), _graph("g3")],
                     link="g1 g3")
        r, _, _ = _saved(tmp_path, spec)
        assert _linked(r.figures.values()) == [["g1", "g3"]]
        doc, _ = _served(tmp_path, spec)
        assert _linked(doc.select({"type": _FIGURE})) == [["g1", "g3"]]

    def test_a_graph_named_all_is_refused_in_both_modes(self, tmp_path):
        """dash.ado refuses the name (test_registry_collision.cscript);
        a spec that did not come through it has the graph refused aloud,
        and link(_all g2) still means every graph."""
        spec = _spec([_graph("_all"), _graph("g2"), _graph("g3")],
                     link="_all g2")
        r, _, saved = _saved(tmp_path, spec)
        assert sorted(r.figures) == ["g2", "g3"]
        assert _linked(r.figures.values()) == [["g2", "g3"]]
        doc, built = _served(tmp_path, spec)
        assert _linked(doc.select({"type": _FIGURE})) == [["g2", "g3"]]
        for msgs in (saved, built):
            [msg] = [m for m in msgs
                     if m.startswith("dash: graph name '_all'")]
            assert "link(_all)" in msg

    @pytest.mark.parametrize("link, names, want", [
        ("", ["a", "b"], []),
        ("a", ["a", "b"], ["a"]),
        ("_all", ["a", "b", ""], ["a", "b"]),
        ("b _all", ["a", "b"], ["a", "b"]),
        ("a;b", ["a", "b", "c"], ["a", "b"]),
    ])
    def test_one_rule_reads_it(self, link, names, want):
        assert dr._dash_link_names(link, names) == want


class TestAPlacementNamingABsGraph(helpers_of(_src.TestAPlacementNamingABsGraph)):
    @pytest.mark.parametrize("first", ["bsales", "bs", "BS1"])
    def test_it_is_drawn_as_placed_in_both_modes(self, tmp_path, first):
        spec = _spec([_graph(first), _graph("g2")],
                     layout=f"{first}:1,1 g2:1,2")
        want = [(first, 0, 0), ("g2", 0, 1)]
        r, _, msgs = _saved(tmp_path, spec)
        assert _saved_cells(r) == want
        assert not [m for m in msgs if "layout(" in m]
        doc, built = _served(tmp_path, spec)
        assert _served_cells(doc) == want
        assert not [m for m in built if "layout(" in m]
        # Nor a word under any other spelling: a report on a layout quotes
        # it.  And the needles are live -- the same placement with a name
        # the registry lacks is reported, in both modes, as
        # "dash: layout(<it>): ...", so an emitter that changed its words
        # cannot leave the two checks above looking at nothing.
        placed = f"{first}:1,1"
        assert not [m for m in msgs + built if placed in m], msgs + built
        control = _spec([_graph(first), _graph("g2")],
                        layout=f"{first}:1,1 nosuch:1,2")
        _, _, c_msgs = _saved(tmp_path, control)
        _, c_built = _served(tmp_path, control)
        for got in (c_msgs, c_built):
            said = [m for m in got if "layout(" in m and placed in m]
            assert len(said) == 1, got


class TestExcludeAByGraph(helpers_of(_src.TestExcludeAByGraph)):
    @pytest.mark.parametrize("plots", [None, [_HIST]],
                             ids=["scatter", "histogram"])
    def test_the_served_filter_leaves_its_panels_alone(self, tmp_path,
                                                       plots):
        doc, _ = _served(tmp_path, self._spec(plots, "g1"))
        before = _rows(doc)
        _move_price(doc, (3799.0, 4500.0))
        after = _rows(doc)
        g1 = [t for t in before if t.startswith("g1")]
        assert len(g1) == 2
        assert {t: after[t] for t in g1} == {t: before[t] for t in g1}
        # In both cases: g2 is a scatter in each, and a filter that moved
        # nothing leaves g1's panels alone as well.  It was asked of the
        # scatter case only (measured 24sep2026: g2 goes from 10 rows to 4
        # in the histogram case too).
        assert after["g2"] != before["g2"], "the filter moved nothing"
