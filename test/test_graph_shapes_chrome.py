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


class TestBox:
    """WP-53 BX-2 in a browser: a box layer's two sources (D105)."""

    _READ = ("GS.srcs('%s').map(s => ({box: s.data['%smed'] !== undefined, "
             "pos: GS.num(s.data['%spos']), value: GS.num(s.data['%svalue']),"
             " key: s.data['%skey'], selected: s.selected.indices, "
             "five: ['q1', 'med', 'q3', 'adj_lo', 'adj_hi'].map(c => "
             "s.data['%s' + c] ? GS.num(s.data['%s' + c]) : null)}))"
             % (M, P, P, P, P, P, P))

    def _two(self, page):
        got = page.read(self._READ)
        return (next(s for s in got if s["box"]),
                next(s for s in got if not s["box"]))

    def test_click_and_recount(self, t, shape_probe):
        """A click on a box selects its rows and one on a value outside
        selects that one row; after a filter move the boxes and the
        outside values are those of the kept rows, in the build's
        places."""
        import dash_render as dr
        sp = gh.spec([("median", "price")], [gh.over("rep78", t)],
                     kind="box")
        scatter = {"type": "scatter", "yvar": "price", "xvar": "mpg",
                   "options": {}}
        df = gh.auto_df(t)
        out = gh.page_path()
        gh.render(gh.page_spec([("g1", [gh.shape_plot(sp)], {}),
                                ("g2", [scatter], {})], link="g1 g2",
                               filters="foreign, type(dropdown)"),
                  df, page=out)
        with gh.ShapePage(out) as page:
            box, far = self._two(page)
            price = page.read("Array.from(GS.src('mpg').data.price)")
            rep = page.read("Array.from(GS.src('mpg').data.rep78)")
            q1, med, q3 = (box["five"][k][2] for k in range(3))
            page.click(M, box["pos"][2], (q1 + q3) / 2 + (med - q1) / 3)
            assert page.settle(
                "GS.src('mpg').selected.indices.length", 0) == 30
            assert sorted(page.read("GS.src('mpg').selected.indices")) == [
                i for i, v in enumerate(rep) if v == 3.0]
            # The one value outside the second box.
            (top,) = [k for k, key in enumerate(far["key"])
                      if key == box["key"][1]]
            page.click(M, far["pos"][top], far["value"][top])
            time.sleep(1.0)
            # The marker's row alone, and its box drawn as selected.
            assert self._two(page)[0]["selected"] == [1]
            (row,) = page.read("GS.src('mpg').selected.indices")
            assert price[row] == far["value"][top] and rep[row] == 2.0
            # Domestic cars only: the page's numbers are the engine's
            # over those rows, which test_graph_shapes.py holds to Stata.
            frame = gh.frame("auto", t)
            shapes, axis, _o = dr._dash_agg_shapes(frame, sp, outside=True)
            keep = dr._dash_shapes_keep(shapes, axis, dr._DASH_RP)
            rows = [i for i, f in zip(frame[gh.ROW_ID], frame["foreign"])
                    if f == 0]
            want, _a, wfar = dr._dash_agg_shapes(
                frame, dict(sp, keep=keep, rows=rows), outside=True)
            was = page.read(self._READ)
            page.read("GS.pick('0')")
            page.settle(self._READ, was)
            box2, far2 = self._two(page)
            assert box2["pos"] == box["pos"] and box2["key"] == box["key"]
            for k, c in enumerate(("q1", "med", "q3", "adj_lo", "adj_hi")):
                assert all(gh.close(a, b) for a, b in zip(
                    box2["five"][k], want[P + c])), c
            assert sorted(far2["value"]) == sorted(wfar[P + "value"])
            assert far2["value"] != far["value"]
            assert page.errors() == []


class TestPie:
    """WP-53 PE-2 and PO-2 in a browser: ``dash pie, over(rep78)
    plabel(_all percent)`` as dash stored it (gpie_spec_samples.json,
    p_plabel), linked to a scatter."""

    _READ = ("GS.srcs('%s').map(s => ({key: s.data['%skey'], "
             "value: GS.num(s.data['%svalue']), a0: GS.num(s.data['%sa0']),"
             " a1: GS.num(s.data['%sa1']), amid: GS.num(s.data['%samid']), "
             "label: s.data['%slt0'], "
             "selected: s.selected.indices}))[0]" % (M, P, P, P, P, P, P))
    _FRAME = ("(f => ({iw: f.inner_width, ih: f.inner_height, "
              "ow: f.outer_width, oh: f.outer_height, "
              "x: [f.x_range.start, f.x_range.end], "
              "y: [f.y_range.start, f.y_range.end]}))(GS.fig('%s'))" % M)

    def test_round_click_and_recount(self):
        """The pie is round at Stata's radius (half the frame's smaller
        side less 2.2% of the graph's); a click on a slice selects its
        rows; under a filter the slices and their order are the build's,
        a slice with no row left kept at nothing (D107) and without its
        label, the labels counted afresh, and the pie is marked only
        when a fresh one would show other slices."""
        samples = gh.family_samples("gpie_spec_samples.json")
        scatter = {"type": "scatter", "yvar": "price", "xvar": "mpg",
                   "options": {}}
        spec, df, labels = gh.family_spec(
            ["p_plabel"], samples=samples, more=(("g2", [scatter]),),
            link="p_plabel g2", filters="foreign, type(dropdown)")
        out = gh.page_path()
        gh.render(spec, df, out, **labels)
        with gh.ShapePage(out) as page:
            f = page.read(self._FRAME)
            rad = min(f["iw"], f["ih"]) / 2 - 0.022 * min(f["ow"], f["oh"])
            # One data unit is the radius, along both axes.
            assert abs(f["iw"] / (f["x"][1] - f["x"][0]) - rad) < 0.5
            assert abs(f["ih"] / (f["y"][1] - f["y"][0]) - rad) < 0.5
            pie = page.read(self._READ)
            assert pie["value"] == [2, 8, 30, 18, 11]
            assert pie["label"] == ["2.899%", "11.59%", "43.48%", "26.09%",
                                    "15.94%"]
            rep = page.read("Array.from(GS.src('mpg').data.rep78)")
            import math
            mid = pie["amid"][2]
            page.click(M, 0.5 * math.cos(mid), 0.5 * math.sin(mid))
            assert page.settle(
                "GS.src('mpg').selected.indices.length", 0) == 30
            assert sorted(page.read("GS.src('mpg').selected.indices")) == [
                i for i, v in enumerate(rep) if v == 3.0]
            for value, counts, texts, marked in (
                    ("0", [2, 8, 27, 9, 2],
                     ["4.167%", "16.67%", "56.25%", "18.75%", "4.167%"],
                     False),
                    ("1", [0, 0, 3, 9, 9],
                     ["", "", "14.29%", "42.86%", "42.86%"], True)):
                was = page.read(self._READ)
                page.read("GS.pick(%r)" % value)
                now = page.settle(self._READ, was)
                assert now["key"] == pie["key"]
                assert now["value"] == counts
                assert now["label"] == texts
                assert abs(sum(b - a for a, b in zip(now["a0"], now["a1"]))
                           - 2 * math.pi) < 1e-9
                assert page.read("GS.cue('%s').muted" % P) is marked
            assert page.errors() == []


class TestMatrix:
    """WP-53 MG-2 in a browser: ``dash matrix price mpg weight`` as dash
    stored it (gmatrix_spec_samples.json, m3), linked to a scatter."""

    _X, _Y = P + "mx_x1", P + "mx_y0"

    def test_a_brush_in_one_cell_marks_the_rows_everywhere(self):
        """A box drawn in the price-by-mpg cell selects the rows inside
        it, on the one source every cell and the linked scatter draw;
        under a filter the kept rows stay at their places in the cells."""
        samples = gh.family_samples("gmatrix_spec_samples.json")
        scatter = {"type": "scatter", "yvar": "price", "xvar": "mpg",
                   "options": {}}
        spec, df, labels = gh.family_spec(
            ["m3"], samples=samples, more=(("g2", [scatter]),),
            link="m3 g2", filters="foreign, type(dropdown)")
        out = gh.page_path()
        gh.render(spec, df, out, **labels)
        src = ("GS.fig('%s').renderers.find(r => r.glyph && r.glyph.x "
               "&& r.glyph.x.field === '%s').data_source" % (self._X, self._X))
        other = ("GS.all().filter(m => m.constructor.__name__ === "
                 "'Figure').find(f => f.renderers.some(r => r.glyph && "
                 "r.glyph.x && r.glyph.x.field === 'mpg')).renderers.find("
                 "r => r.glyph.x.field === 'mpg').data_source")
        with gh.ShapePage(out) as page:
            # Every cell, and the linked scatter, on the one source.
            assert page.read(
                "GS.fig('%s').renderers.filter(r => r.glyph && r.glyph.x && String("
                "r.glyph.x.field).startsWith('%smx_x')).every(r => "
                "r.data_source === %s)" % (self._X, P, src))
            assert page.read("%s === %s" % (other, src))
            xs = page.read("GS.num(%s.data['%s'])" % (src, self._X))
            ys = page.read("GS.num(%s.data['%s'])" % (src, self._Y))
            page.drag(self._X, "BoxSelectTool",
                      [(1.02, 2.98), (1.3, 2.5), (1.5, 2.02)])
            got = sorted(page.settle("%s.selected.indices" % src, []))
            assert got and got == [
                i for i, (x, y) in enumerate(zip(xs, ys))
                if 1.02 <= x <= 1.5 and 2.02 <= y <= 2.98]
            was = page.read("%s.data['%s'].length" % (src, self._X))
            page.read("GS.pick('1')")
            assert page.settle("%s.data['%s'].length" % (
                src, self._X), was) == 22
            kept = page.read("GS.num(%s.data['%s'])" % (src, self._X))
            assert all(1 <= v <= 2 for v in kept)
            assert page.errors() == []
