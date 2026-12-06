"""test_graph_shapes_chrome.py -- WP-52 SE-4 and SE-5 in a browser.

A graph family's shapes on a saved page, opened from disk in headless
Chrome: a click and a box select their rows in a linked graph, rows
selected elsewhere select their shapes (and stay as selected), a lasso
selects no shape; after a filter move every shape shows Stata's statistic
of the kept rows (``gbar_stats_truth.json``'s ``filtered`` rows) in the
build's places, and the layer is marked only when a fresh graph of the
kept rows would show other categories.  Without Chrome these tests skip.
"""
import os
import sys
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import responsive_probe  # noqa: E402
import graph_shapes_helpers as gh  # noqa: E402
from graph_shapes_helpers import P, shape_probe  # noqa: E402,F401

if responsive_probe.find_chrome() is None:
    pytest.skip("no Chrome binary (set DASH_CHROME)",
                allow_module_level=True)

pytestmark = pytest.mark.release

M = P + "members"
_FILTERS = "foreign, type(dropdown); price, type(range)"


@pytest.fixture(scope="module")
def t():
    return gh.truth()


def _rows_selected(page):
    return sorted(page.read("GS.src('mpg').selected.indices"))


def _bars_selected(page):
    return sorted(page.read("GS.src('%s').selected.indices" % M))


class TestClick:

    @pytest.fixture
    def page(self, t, shape_probe):
        """Bars of mean price over rep78 linked to a scatter."""
        sp = gh.spec([("mean", "price")], [gh.over("rep78", t)])
        scatter = {"type": "scatter", "yvar": "price", "xvar": "mpg",
                   "options": {}}
        out = gh.page_path()
        gh.render(gh.page_spec([("g1", [gh.shape_plot(sp)], {}),
                                ("g2", [scatter], {})], link="g1 g2"),
                  gh.auto_df(t), page=out)
        with gh.ShapePage(out) as page:
            page.rep78 = page.read("Array.from(GS.src('mpg').data.rep78)")
            page.bars = page.read("GS.shapes('%s')[0]" % P)
            yield page

    def _rows_of(self, page, *cats):
        return [i for i, v in enumerate(page.rep78) if v in cats]

    def test_click_selects_member_rows(self, page):
        pos, val = page.bars["pos"], page.bars["value"]
        page.click(M, pos[1], val[1] / 2)
        assert page.settle("GS.src('mpg').selected.indices.length", 0) == 8
        assert _rows_selected(page) == self._rows_of(page, 2.0)
        assert _bars_selected(page) == [1]
        # A box over bars 1 and 2.
        page.drag(M, "BoxSelectTool", [(pos[0] - 0.3, val[0] / 2 + 500),
                                       (pos[0] + 0.5, 1000),
                                       (pos[1] + 0.3, 500)])
        assert page.settle("GS.src('mpg').selected.indices.length", 8) == 10
        assert _rows_selected(page) == self._rows_of(page, 1.0, 2.0)
        # A click above the shortest bar, on no bar, clears the
        # selection everywhere.
        page.click(M, pos[0], (val[0] + max(val)) / 2)
        assert page.settle("GS.src('mpg').selected.indices.length", 10) == 0
        assert _bars_selected(page) == []
        assert page.errors() == []

    def test_rows_highlight_their_bars(self, page):
        three = self._rows_of(page, 3.0)[:3]
        page.read("(GS.src('mpg').selected.indices = %r, true)" % three)
        assert page.settle("GS.src('%s').selected.indices" % M, []) == [2]
        time.sleep(0.3)
        # The three rows stay as selected: the bar's highlight is no
        # selection of the bar's 30 rows.
        assert _rows_selected(page) == three
        both = three[:1] + self._rows_of(page, 5.0)[:1]
        page.read("(GS.src('mpg').selected.indices = %r, true)" % both)
        assert page.settle("GS.src('%s').selected.indices" % M,
                           [2]) == [2, 4]
        assert _rows_selected(page) == sorted(both)
        page.read("(GS.src('mpg').selected.indices = [], true)")
        assert page.settle("GS.src('%s').selected.indices" % M,
                           [2, 4]) == []
        # A lasso round bars 1 and 2 selects no bar.
        pos, val = page.bars["pos"], page.bars["value"]
        page.drag(M, "LassoSelectTool", [
            (pos[0] - 0.3, val[0] / 2 + 500), (pos[1] + 0.3, val[0] / 2 + 500),
            (pos[1] + 0.3, 500), (pos[0] - 0.3, 500),
            (pos[0] - 0.3, val[0] / 2 + 500)])
        time.sleep(0.5)
        assert _bars_selected(page) == [] and _rows_selected(page) == []
        assert page.errors() == []


#: The filtered subsets as widget moves: the dropdown's value and the
#: slider's upper end (None = its full range).
_MOVES = {1: ("0", None), 2: ("0", 6000), 3: ("1", None)}
_STATS = ["mean", "median", "count", "percent", "sum", "percentages"]


def _move(page, number):
    pick, hi = _MOVES[number] if number else ("__all__", None)
    was = page.read("GS.shapes('%s')" % P)
    page.read("GS.pick(%r)" % pick)
    page.read("GS.slide(%s)" % ("null" if hi is None else repr(hi)))
    return page.settle("GS.shapes('%s')" % P, was)


class TestRecount:

    def test_values_follow_the_filter(self, t, shape_probe):
        """One layer per measured statistic, a histogram and two filters:
        after each move the shapes hold Stata's answers for the kept
        rows, in the build's places, and the histogram still recounts."""
        r = gh.over("rep78", t)
        graphs = []
        for st in _STATS:
            stats = ([("sum", "price"), ("sum", "weight")]
                     if st == "percentages" else [(st, "price")])
            flags = {"missing": True}
            if st == "percentages":
                flags.update(stack=True, percentages=True)
            graphs.append(("g_" + st, [gh.shape_plot(
                gh.spec(stats, [r], flags=flags))], {}))
        graphs.append(("g_hist", [{"type": "histogram", "var": "mpg",
                                   "yvar": "mpg", "options": {}}], {}))
        out = gh.page_path()
        gh.render(gh.page_spec(graphs, filters=_FILTERS), gh.auto_df(t),
                  page=out)
        with gh.ShapePage(out) as page:
            built = page.read("GS.shapes('%s')" % P)
            assert len(built) == len(_STATS)
            hist = page.read("Array.from(GS.src('%sbin_rows').data.top)" % P)
            ticks = page.read("GS.cue('%s').ticks" % P)
            for number in (1, 2, 3):
                now = _move(page, number)
                for st, was, got in zip(_STATS, built, now):
                    assert got["key"] == was["key"]
                    assert got["pos"] == was["pos"]
                    at = {k: i for i, k in enumerate(got["key"])}
                    row = next(f for f in t["filtered"]
                               if f["subset"] == number and f["stat"] == st)
                    seen = set()
                    for g in row["groups"]:
                        for y, want in enumerate(
                                g.get("values", [g.get("value")])):
                            i = at[gh.key_of(g["key"], y)]
                            seen.add(i)
                            assert gh.close(got["value"][i], want), \
                                (number, st, g["key"])
                            if "n" in g:
                                assert got["n"][i] == g["n"]
                    for i in set(at.values()) - seen:
                        assert got["value"][i] is None
                        assert got["n"][i] == 0
                assert page.read("GS.cue('%s').ticks" % P) == ticks
                top = page.read(
                    "Array.from(GS.src('%sbin_rows').data.top)" % P)
                assert top != hist
            assert page.errors() == []

    def test_groups_mark(self, t, shape_probe):
        """The layer is marked "(groups unfiltered)" only while the kept
        rows would give other categories: foreign cars have no rep78 of
        1 or 2, domestic ones have all five."""
        sp = gh.spec([("mean", "price")], [gh.over("rep78", t)])
        out = gh.page_path()
        gh.render(gh.page_spec([("g1", [gh.shape_plot(sp, key=True)], {})], filters=_FILTERS),
            gh.auto_df(t), page=out)
        with gh.ShapePage(out) as page:
            cue = page.read("GS.cue('%s')" % P)
            assert cue["muted"] is False and cue["status"] == []
            assert len(cue["keys"]) == 1
            now = _move(page, 3)[0]
            assert now["value"][:2] == [None, None]
            assert now["base"][:2] == [None, None]
            assert now["text"][:2] == ["", ""]
            marked = page.settle("GS.cue('%s')" % P, cue)
            assert marked["muted"] is True
            assert marked["keys"] == [cue["keys"][0] + " (groups unfiltered)"]
            assert len(marked["status"]) == 1 and \
                "(groups unfiltered)" in marked["status"][0]
            assert marked["ticks"] == cue["ticks"]
            _move(page, 1)
            assert page.settle("GS.cue('%s')" % P, marked) == cue
            _move(page, 3)
            page.settle("GS.cue('%s')" % P, cue)
            _move(page, 0)
            assert page.settle("GS.cue('%s')" % P, marked) == cue
            assert page.errors() == []
