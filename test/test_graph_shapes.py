"""test_graph_shapes.py -- WP-52 SE-1..SE-3: the shape engine.

One rule computes every aggregated graph family's shapes: the page
function ``dash_agg_shapes``, which the build runs in the engine through
``dash_render._dash_agg_shapes`` and a saved page runs again after a
filter move.  Every expected number here is Stata's:
``test/fixtures/gbar_stats_truth.json`` (collapse's statistics under each
weight kind, graph bar's drawn orders and bar labels, ci means, the
statistics on filtered subsets) and ``graph_family_geometry_truth.json``
(where Stata puts the bars).
"""
import math
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import graph_shapes_helpers as gh  # noqa: E402
from graph_shapes_helpers import P, shape_probe  # noqa: E402,F401


@pytest.fixture(scope="module")
def t():
    return gh.truth()


@pytest.fixture(scope="module")
def frames(t):
    return {"auto": gh.frame("auto", t), "nlsw88": gh.frame("nlsw88", t)}


def _collapse_spec(row):
    """collapse (stat) var [weight], by(...) as a spec: by() keeps a
    missing group and has no empty combination."""
    return gh.spec(
        [(row["stat"], row["var"])], [[b, {}] for b in row["by"]],
        flags={"missing": True, "nofill": True},
        weights=({"var": row["wvar"], "kind": row["wkind"]}
                 if row["wkind"] != "none" else None))


class TestStats:

    def test_every_fixture_row(self, t, frames):
        """Every statistic of graph bar's list, under no weight, an
        aweight, an fweight and a pweight: collapse's value and the rows
        behind it, per group; missing where collapse refuses the weight."""
        bad = []
        for row in t["stats"]:
            shapes, _ = dr._dash_agg_shapes(frames[row["data"]],
                                            _collapse_spec(row))
            name = (row["data"], row["var"], row["stat"], row["wkind"],
                    tuple(row["by"]))
            if row["rc"]:
                if not all(math.isnan(v) for v in shapes[P + "value"]):
                    bad.append((name, "collapse refuses", row["rc"]))
                continue
            at = gh.by_key(shapes)
            if len(at) != len(row["groups"]):
                bad.append((name, "groups", len(at), len(row["groups"])))
                continue
            for g in row["groups"]:
                i = at[gh.key_of(g["key"])]
                if not gh.close(shapes[P + "value"][i], g["value"]):
                    bad.append((name, g["key"], shapes[P + "value"][i],
                                g["value"]))
                if shapes[P + "n"][i] != g["n"]:
                    bad.append((name, g["key"], "n", shapes[P + "n"][i],
                                g["n"]))
        assert bad == [], (len(bad), bad[:12])

    def test_unknown_statistic_is_refused(self, frames):
        with pytest.raises(dr.DashJsError, match=r"\(foo\) invalid statistic"):
            dr._dash_agg_shapes(frames["auto"],
                                gh.spec([("foo", "price")]))


class TestGroups:

    def test_order_rows(self, t, frames):
        """sort(), descending, reverse, missing, nofill, allcategories and
        cw: the category labels of every label row in Stata's drawn
        order, and the bars' values in drawn order."""
        specs = gh.measured_specs(t)
        for row in t["order"]:
            shapes, axis = dr._dash_agg_shapes(frames["auto"],
                                               specs[row["id"]])
            assert [lv["labels"] for lv in axis["levels"]] == \
                row["levels"], row["cmd"]
            got = [shapes[P + "value"][i] for i in gh.drawn(shapes)]
            assert got == pytest.approx(row["bar_labels"], abs=1e-9), \
                row["cmd"]


class TestShapes:

    def test_members(self, t, frames):
        """A shape's members are the row ids behind its value: whole
        numbers from the row-id column, as many as Stata counts, and
        together the statistic's kept rows."""
        for which in ("auto", "nlsw88"):
            row = next(r for r in t["stats"] if r["data"] == which)
            fr = frames[which]
            shapes, _ = dr._dash_agg_shapes(fr, _collapse_spec(row))
            at = gh.by_key(shapes)
            seen = []
            for g in row["groups"]:
                m = shapes[P + "members"][at[gh.key_of(g["key"])]]
                assert all(type(v) is int for v in m)
                assert len(m) == g["n"]
                seen += m
            col = fr[row["var"]]
            assert sorted(seen) == [i for k, i in enumerate(fr[gh.ROW_ID])
                                    if not math.isnan(col[k])]

    def test_percent_and_percentages(self, t, frames):
        """(percent) and (count) as graph bar draws them, with one and
        two over() and with missing; percentages sum to 100 per group."""
        specs = gh.measured_specs(t)
        for row in t["percent"]:
            shapes, axis = dr._dash_agg_shapes(frames["auto"],
                                               specs[row["id"]])
            assert [lv["labels"] for lv in axis["levels"]] == \
                row["levels"], row["cmd"]
            got = [shapes[P + "value"][i] for i in gh.drawn(shapes)]
            assert got == pytest.approx(row["bar_labels"], abs=1e-9), \
                row["cmd"]
        shapes, _ = dr._dash_agg_shapes(frames["auto"],
                                        gh.geometry_specs()["b7"])
        for slot in set(shapes[P + "slot"]):
            assert sum(v for v, s in zip(shapes[P + "value"],
                                         shapes[P + "slot"])
                       if s == slot) == pytest.approx(100.0, abs=1e-9)

    def test_stack_bases(self, t, frames):
        """A stack's pieces as Stata draws them: each piece starts where
        the one before it ended, a negative piece goes down from 0 and a
        positive one up from 0."""
        sk = t["stack"][0]
        shapes, _ = dr._dash_agg_shapes(frames["auto"],
                                        gh.measured_specs(t)["sk1"])
        rows = gh.drawn(shapes)
        assert [shapes[P + "base"][i] for i in rows] == [0.0] * 4
        # Stata's boxes: px per unit is one number for all four pieces,
        # and the two pieces of a bar meet at the zero line.
        for a, b in ((0, 1), (2, 3)):
            pos, neg = sk["bars"][a], sk["bars"][b]
            assert pos["y1"] == pytest.approx(neg["y0"], abs=0.02)
            up = shapes[P + "end"][rows[a]]
            down = shapes[P + "end"][rows[b]]
            assert (up > 0) and (down < 0)
            assert (pos["y1"] - pos["y0"]) / up == pytest.approx(
                (neg["y1"] - neg["y0"]) / -down, rel=1e-3)
        geo = gh.geometry()["b6"]
        shapes, _ = dr._dash_agg_shapes(frames["auto"],
                                        gh.geometry_specs()["b6"])
        rows = gh.drawn(shapes)
        bars = sorted(geo["bars"], key=lambda b: (b["x0"], -b["y1"]))
        for k in range(0, len(rows), 2):
            lower, upper = rows[k], rows[k + 1]
            assert shapes[P + "base"][upper] == shapes[P + "end"][lower]
            assert bars[k]["y0"] == pytest.approx(bars[k + 1]["y1"],
                                                  abs=0.02)
            assert (bars[k]["y1"] - bars[k]["y0"]) / \
                (bars[k + 1]["y1"] - bars[k + 1]["y0"]) == pytest.approx(
                    shapes[P + "value"][lower] / shapes[P + "value"][upper],
                    rel=1e-3)

    def test_positions_from_geometry(self, frames):
        """Where Stata puts the bars and the labels, in bar widths (its
        SVG is read to about three hundredths of one across a whole graph): the bars' edges, the
        ticks of every label row, and the outer gap -- a fifth of a bar
        inside Stata's plot-region margin, which is the same px in every
        graph."""
        geo, specs = gh.geometry(), gh.geometry_specs()
        for cid, sp in specs.items():
            g = geo[cid]
            horiz = sp.get("orient") == "h"
            a, b = ("y0", "y1") if horiz else ("x0", "x1")
            shapes, axis = dr._dash_agg_shapes(frames["auto"], sp)
            rows = gh.drawn(shapes)
            bw = g["bar_width_px"]
            edges = sorted({(r[a], r[b]) for r in g["bars"]})
            lo = sorted({shapes[P + "lo"][i] for i in rows})
            assert len(lo) == len(edges), cid
            for (px0, px1), at in zip(edges, lo):
                assert (px0 - edges[0][0]) / bw == pytest.approx(
                    at - lo[0], abs=0.03), cid
                assert (px1 - px0) / bw == pytest.approx(1.0, abs=0.012)
            assert axis["width"] == 1.0
            assert axis["range"] == pytest.approx(
                [min(shapes[P + "lo"]) - 0.2, max(shapes[P + "hi"]) + 0.2])
            assert g["outer_gap_px"] - 0.2 * bw == pytest.approx(
                100.75, abs=0.5), cid
            # The label rows, innermost first.
            c = "y" if horiz else "x"
            for lv_at, lv in enumerate(axis["levels"]):
                want = sorted(lab[c] for lab in g["category_labels"]
                              if lab["level"] == lv_at + 1)
                assert len(want) == len(lv["ticks"]), (cid, lv_at)
                # A horizontal label's y is its text's baseline, below
                # the middle of its bar: the steps between labels are
                # compared there, the places themselves when vertical.
                px0 = want[0] if horiz else edges[0][0]
                t0 = lv["ticks"][0] if horiz else lo[0]
                for px, tick in zip(want, lv["ticks"]):
                    assert (px - px0) / bw == pytest.approx(
                        tick - t0, abs=0.03), (cid, lv_at)

    def test_keep_holds_slots(self, t, frames):
        """A recount keeps the build's categories: on each filtered
        subset the values are Stata's for the kept rows, a group with no
        kept row keeps its place with nothing drawn, and the mark is set
        exactly where Stata's fresh graph of the subset has other
        categories or another order."""
        fr = frames["auto"]
        r = gh.over("rep78", t)
        rs = gh.over("rep78", t, sort={"by": "index", "k": 1})
        for row in t["filtered"]:
            stats = ([("sum", "price"), ("sum", "weight")]
                     if row["stat"] == "percentages"
                     else [(row["stat"], "price")])
            flags = {"missing": True}
            if row["stat"] == "percentages":
                flags.update(stack=True, percentages=True)
            sp = gh.spec(stats, [r], flags=flags)
            shapes, axis = dr._dash_agg_shapes(fr, sp)
            keep = dr._dash_shapes_keep(shapes, axis, dr._DASH_RP)
            ids = gh.subset_ids(fr, row["subset"])
            got, gaxis = dr._dash_agg_shapes(fr, dict(sp, keep=keep,
                                                      rows=ids))
            for c in ("key", "slot", "pos", "lo", "hi", "g1"):
                assert got[P + c] == shapes[P + c], (row["if"], c)
            assert gaxis["levels"] == axis["levels"]
            at = gh.by_key(got)
            seen = set()
            for g in row["groups"]:
                for y, want in enumerate(g.get("values", [g.get("value")])):
                    i = at[gh.key_of(g["key"], y)]
                    seen.add(i)
                    assert gh.close(got[P + "value"][i], want), \
                        (row["if"], row["stat"], g["key"])
                    if "n" in g:
                        assert got[P + "n"][i] == g["n"]
            for i in set(range(len(got[P + "key"]))) - seen:
                assert math.isnan(got[P + "value"][i])
                assert math.isnan(got[P + "base"][i])
                assert got[P + "n"][i] == 0
                assert got[P + "members"][i] == []
                assert got[P + "text"][i] == ""
            if row["stat"] != "mean":
                continue
            # The mark, against Stata's fresh graphs of the subset (drawn
            # without the missing category).
            for over, fresh in ((r, row["fresh"]), (rs, row["fresh_sorted"])):
                sp = gh.spec([("mean", "price")], [over])
                shapes, axis = dr._dash_agg_shapes(fr, sp)
                keep = dr._dash_shapes_keep(shapes, axis, dr._DASH_RP)
                _, gaxis = dr._dash_agg_shapes(fr, dict(sp, keep=keep,
                                                        rows=ids))
                assert gaxis["stale"] == \
                    (fresh != axis["levels"][0]["labels"]), \
                    (row["if"], over[1].get("sort"))
                assert axis["stale"] is False

    def test_meanci_ends(self, t, frames):
        """ci means' ends for three groups at levels 90 and 95."""
        for row in t["meanci"]:
            sp = gh.spec([("meanci", row["var"])],
                         [[row["by"][0], {}]], level=row["level"])
            shapes, _ = dr._dash_agg_shapes(frames["auto"], sp)
            i = gh.by_key(shapes)[gh.key_of(row["key"])]
            assert gh.close(shapes[P + "value"][i], row["mean"])
            assert gh.close(shapes[P + "ci_lo"][i], row["lo"])
            assert gh.close(shapes[P + "ci_hi"][i], row["hi"])
            assert shapes[P + "n"][i] == row["n"]


def _figure():
    from bokeh.plotting import figure
    return figure(width=400, height=300)


class TestCatAxis:

    def test_ticks_and_labels(self, t, frames):
        """One level: the axis carries Stata's labels, in Stata's drawn
        order, at the bars' centres, and nothing else."""
        row = next(r for r in t["order"] if r["id"] == "or2")
        shapes, axis = dr._dash_agg_shapes(
            frames["auto"], gh.measured_specs(t)["or2"])
        fig = _figure()
        models = dr._dash_cat_axis(fig, axis)
        assert models == [fig.xaxis[0]] and len(fig.below) == 1
        ticks = list(models[0].ticker.ticks)
        assert ticks == [shapes[P + "pos"][i] for i in gh.drawn(shapes)]
        assert [models[0].major_label_overrides[v] for v in ticks] == \
            row["levels"][0]
        assert (fig.x_range.start, fig.x_range.end) == tuple(axis["range"])
        assert fig.xgrid[0].grid_line_color is None
        assert models[0].major_tick_line_color is None

    @pytest.mark.parametrize("gid", ["or7", "or14"])
    def test_outer_rows(self, t, frames, gid):
        """Two and three over() levels: one further axis per outer level
        on the same side, with no line and no tick marks, carrying
        Stata's outer labels."""
        row = next(r for r in t["order"] if r["id"] == gid)
        _, axis = dr._dash_agg_shapes(frames["auto"],
                                      gh.measured_specs(t)[gid])
        fig = _figure()
        models = dr._dash_cat_axis(fig, axis)
        assert len(models) == len(row["levels"]) == 2
        assert list(fig.below) == models
        for model, labels in zip(models, row["levels"]):
            assert [model.major_label_overrides[v]
                    for v in model.ticker.ticks] == labels
        assert models[1].axis_line_color is None
        assert models[1].major_tick_line_color is None
        assert models[0].axis_line_color is not None

    def test_horizontal_first_on_top(self, frames):
        """hbar: the labels are on the left and the first category is on
        top, as Stata draws h2."""
        g = gh.geometry()["h2"]
        _, axis = dr._dash_agg_shapes(frames["auto"],
                                      gh.geometry_specs()["h2"])
        fig = _figure()
        models = dr._dash_cat_axis(fig, axis)
        assert models == [fig.yaxis[0]]
        assert fig.y_range.start > fig.y_range.end
        ticks = list(models[0].ticker.ticks)
        assert ticks == sorted(ticks)
        top_down = [lab["text"] for lab in sorted(g["category_labels"],
                                                  key=lambda lab: lab["y"])]
        assert [models[0].major_label_overrides[v] for v in ticks] == top_down


class TestHover:

    def test_default_rows(self, t, frames):
        """The tooltip names each group (outermost first), the statistic
        with its name and the rows behind it; several series add their
        own row; the value is written as Stata labels the bar."""
        specs = gh.measured_specs(t)
        one = dict(specs["or6"], formats={"price": "%8.0g"})
        shapes, axis = dr._dash_agg_shapes(frames["auto"], dict(
            one, flags={}))
        assert dr._dash_shape_hover(axis, one) == [
            ("rep78", "@{%sg1}" % P), ("mean of price", "@{%stext}" % P),
            ("rows", "@{%sn}" % P)]
        assert [shapes[P + "text"][i] for i in gh.drawn(shapes)] == [
            lab["text"] for lab in gh.geometry()["b9"]["bar_labels"]]
        _, axis = dr._dash_agg_shapes(frames["auto"], specs["or7"])
        assert dr._dash_shape_hover(axis, specs["or7"])[:2] == [
            ("rep78", "@{%sg2}" % P), ("foreign", "@{%sg1}" % P)]
        _, axis = dr._dash_agg_shapes(frames["auto"], specs["or16"])
        assert dr._dash_shape_hover(axis, specs["or16"]) == [
            ("rep78", "@{%sg1}" % P), ("variable", "@{%syvar}" % P),
            ("statistic", "@{%sstat}" % P), ("value", "@{%stext}" % P),
            ("rows", "@{%sn}" % P)]


class TestTable:

    def test_one_row_per_shape(self, t, shape_probe):
        """table on an aggregated graph lists the drawn shapes, never the
        data rows: Stata's values in drawn order, cut at rows(2), and the
        layer's tooltip is its own."""
        from bokeh.models import HoverTool
        row = next(r for r in t["order"] if r["id"] == "or7")
        sp = dict(gh.measured_specs(t)["or7"],
                  formats={"price": "%18.10f"})
        r = gh.render(gh.page_spec([("g1", [gh.shape_plot(sp)],
                                     {"table": "rows(2)"})]), gh.auto_df(t))
        fig = r.figures["g1"]
        _toggle, table, _note = fig._dash_table
        layer = gh.shape_renderer(fig)
        assert table.source is layer.data_source
        assert [c.title for c in table.columns] == [
            "rep78", "foreign", "statistic", "value", "rows"]
        data = table.source.data
        listed = list(table.view.filter.indices)
        assert len(listed) == 2
        assert [float(data[P + "text"][i]) for i in listed] == \
            pytest.approx(row["bar_labels"][:2], abs=1e-9)
        assert [data[P + "stat"][i] for i in listed] == ["mean of price"] * 2
        tips = [x for x in fig.tools if isinstance(x, HoverTool)]
        assert [x.renderers for x in tips] == [[layer]]
        assert tips[0].tooltips == dr._dash_shape_hover(
            layer._dash_shape_axis, sp)


class TestSizeNote:

    def test_size_note(self, t, shape_probe, recwarn):
        """More shapes than the soft cap draws them all and says so."""
        sp = gh.measured_specs(t)["or2"]
        look = {"build_options": {"limits": {"bar_shapes": 3}}}
        r = gh.render(gh.page_spec([("g1", [gh.shape_plot(sp, look)], {})]),
                      gh.auto_df(t))
        layer = gh.shape_renderer(r.figures["g1"])
        assert sum(v == v for v in layer.data_source.data[P + "value"]) == 5
        assert layer._dash_shape_axis["notes"] == [
            "dash: 5 shapes may be slow in the browser (over 3)"]


class TestBox:
    """WP-53 BX-1: kind box.  Stata's numbers are
    test/fixtures/box_stats_truth.json (the rule that explains each
    drawn box, measured under no weight, aweight, fweight and pweight)."""

    @staticmethod
    def _case(case, **more):
        """One measured graph's rows as a frame, and its spec."""
        ys, ws, gs = [], [], []
        for b in case["boxes"]:
            for v, w in b["rows"]:
                ys.append(v)
                ws.append(1.0 if w is None else w)
                gs.append(float(b["group"]))
        frame = {"y": ys, "w": ws, "g": gs,
                 gh.ROW_ID: list(range(1000, 1000 + len(ys)))}
        kind = {"aw": "aweight", "fw": "fweight", "pw": "pweight"}.get(
            case["weight"].strip("[")[:2])
        return frame, gh.spec(
            [("median", "y")], [["g", {}]], kind="box",
            weights={"var": "w", "kind": kind} if kind else None, **more)

    def test_every_measured_box(self):
        """Quartiles, median and adjacent values of the 80 measured
        boxes, the values outside them one row each with the row behind
        it, and the reach of the value axis, which does not force 0."""
        cases = gh.truth("box_stats_truth.json")["cases"]
        bad, seen = [], 0
        for name, case in sorted(cases.items()):
            frame, sp = self._case(case)
            shapes, axis, out = dr._dash_agg_shapes(frame, sp, outside=True)
            at = gh.by_key(shapes)
            lo, hi = math.inf, -math.inf
            for b in case["boxes"]:
                seen += 1
                i = at[gh.key_of([float(b["group"])])]
                want = b["candidates"][b["quartile_rule"]]
                got = [shapes[P + c][i] for c in (
                    "q1", "med", "q3", "adj_lo", "adj_hi", "n_out")]
                if not all(gh.close(g, w, 1e-6)
                           for g, w in zip(got, want)):
                    bad.append((name, b["group"], got, want))
                if (shapes[P + "base"][i], shapes[P + "end"][i],
                        shapes[P + "value"][i]) != (got[0], got[2], got[1]):
                    bad.append((name, b["group"], "box ends"))
                vals = [v for v, _w in b["rows"]]
                far = sorted(v for v in vals
                             if v < want[3] or v > want[4])
                mine = [k for k, key in enumerate(out[P + "key"])
                        if key == shapes[P + "key"][i]]
                if sorted(out[P + "value"][k] for k in mine) != far:
                    bad.append((name, b["group"], "outside", far))
                for k in mine:
                    (rid,) = out[P + "members"][k]
                    if frame["y"][rid - 1000] != out[P + "value"][k] or \
                            out[P + "pos"][k] != shapes[P + "pos"][i]:
                        bad.append((name, b["group"], "outside row", k))
                lo, hi = min([lo] + vals), max([hi] + vals)
            if not (gh.close(axis["value_min"], lo)
                    and gh.close(axis["value_max"], hi)):
                bad.append((name, "reach", axis["value_min"],
                            axis["value_max"], lo, hi))
        assert seen == 80 and bad == [], (seen, len(bad), bad[:8])

    def test_recount_and_nooutsides(self):
        """A recount over kept rows keeps every box's place and counts
        its numbers and outside rows again; nooutsides lists no outside
        value and the reach ends at the adjacent values."""
        case = gh.truth("box_stats_truth.json")["cases"]["box-u_price_rep"]
        frame, sp = self._case(case)
        shapes, axis, out = dr._dash_agg_shapes(frame, sp, outside=True)
        assert len(out[P + "value"]) == sum(shapes[P + "n_out"]) > 0
        keep = dr._dash_shapes_keep(shapes, axis, sp.get("prefix", dr._DASH_RP))
        rows = [r for r, g in zip(frame[gh.ROW_ID], frame["g"]) if g != 3]
        again, _ax, out2 = dr._dash_agg_shapes(
            frame, dict(sp, keep=keep, rows=rows), outside=True)
        assert again[P + "pos"] == shapes[P + "pos"]
        gone = gh.by_key(shapes)[gh.key_of([3.0])]
        assert math.isnan(again[P + "med"][gone]) and again[P + "n"][gone] == 0
        for i, key in enumerate(shapes[P + "key"]):
            if i != gone:
                assert again[P + "med"][i] == shapes[P + "med"][i]
        assert shapes[P + "key"][gone] not in out2[P + "key"]
        assert len(out2[P + "value"]) == sum(again[P + "n_out"])
        bare, ax, none = dr._dash_agg_shapes(
            frame, dict(sp, flags={"nooutsides": True}), outside=True)
        assert none[P + "value"] == [] and sum(bare[P + "n_out"]) > 0
        assert ax["value_max"] == max(bare[P + "adj_hi"])

    def test_layer(self, t, shape_probe):
        """A box layer draws the box from quartile to quartile, the two
        whiskers, the two caps and the median on the boxes' source, and
        one marker a value outside on a second source; each answers a
        tooltip, the table lists the boxes' numbers, and both sources
        are counted again after a filter move."""
        from bokeh.models import HoverTool, Quad, Scatter, Segment
        sp = gh.spec([("median", "price")], [gh.over("rep78", t)],
                     kind="box")
        r = gh.render(gh.page_spec([("g1", [gh.shape_plot(sp)],
                                     {"table": "rows(5)"})]), gh.auto_df(t))
        fig = r.figures["g1"]
        box = gh.shape_renderer(fig)
        g, d = box.glyph, box.data_source.data
        assert isinstance(g, Quad)
        assert (g.bottom, g.top, g.left, g.right) == (
            P + "base", P + "end", P + "lo", P + "hi")
        assert list(d[P + "base"]) == list(d[P + "q1"])
        assert list(d[P + "end"]) == list(d[P + "q3"])
        ends = [(s.glyph.x0, s.glyph.y0, s.glyph.x1, s.glyph.y1)
                for s in box._dash_box_lines]
        assert all(isinstance(s.glyph, Segment)
                   and s.data_source is box.data_source
                   for s in box._dash_box_lines)
        assert ends == [tuple(P + c for c in row) for row in (
            ("pos", "base", "pos", "adj_lo"), ("pos", "end", "pos", "adj_hi"),
            ("cap_lo", "adj_lo", "cap_hi", "adj_lo"),
            ("cap_lo", "adj_hi", "cap_hi", "adj_hi"),
            ("lo", "med", "hi", "med"))]
        # The caps: 67 percent of the box's width, centred.
        for lo, hi, a, b in zip(d[P + "lo"], d[P + "hi"], d[P + "cap_lo"],
                                d[P + "cap_hi"]):
            assert b - a == pytest.approx(0.67 * (hi - lo))
            assert a + b == pytest.approx(lo + hi)
        out = box._dash_box_outside
        od = out.data_source.data
        assert isinstance(out.glyph, Scatter)
        assert (out.glyph.x, out.glyph.y) == (P + "pos", P + "value")
        assert len(od[P + "value"]) == sum(d[P + "n_out"]) == 10
        tips = {id(x.renderers[0]): x.tooltips for x in fig.tools
                if isinstance(x, HoverTool)}
        assert tips[id(box)] == [("rep78", "@{%sg1}" % P)] + [
            (title, "@{%s%s}" % (P, c)) for title, c in dr._DASH_BOX_ROWS]
        assert tips[id(out)] == [("rep78", "@{%sg1}" % P),
                                 ("outside value", "@{%stext}" % P)]
        _toggle, table, _note = fig._dash_table
        assert table.source is box.data_source
        assert [c.title for c in table.columns] == ["rep78"] + [
            title for title, _c in dr._DASH_BOX_ROWS]
        assert box._dash_agg_config["type"] == "shapes"
        assert out._dash_agg_config == dict(box._dash_agg_config,
                                            table="outside")
        assert out._dash_bin_raw is box._dash_bin_raw
