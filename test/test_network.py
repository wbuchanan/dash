"""dash network (WP-60 60-04): the layouts, the links' paths, the tables
a filter leaves drawn, and the layer the renderer builds from them."""

import os
import sys
import warnings

import numpy as np
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
from conftest import render_models  # noqa: E402
from server_layer_defects_helpers import _DF, _write, make_spec  # noqa: E402

_P = dr._DASH_RP + "_"
_RID = dr._ROW_ID_COLUMN

# Two triangles joined by one link, and a node on its own.
_EDGES = np.array([[0, 1], [1, 2], [2, 0], [3, 4], [4, 5], [5, 3], [2, 3]])


def _dist(pos, a, b):
    return float(np.hypot(*(pos[a] - pos[b])))


class TestLayouts:
    def test_a_circle_a_grid_and_seeded_chance(self):
        c = dr._dash_layout_circular(8)
        assert np.hypot(c[:, 0], c[:, 1]) == pytest.approx(np.ones(8))
        assert len({(round(x, 9), round(y, 9)) for x, y in c}) == 8
        g = dr._dash_layout_grid(7)
        assert g.shape == (7, 2)
        # Rows of three (the square root of seven, rounded up), read from
        # the top left.
        assert len(set(g[:3, 1])) == 1 and g[3, 1] < g[0, 1]
        assert list(g[:3, 0]) == sorted(g[:3, 0])
        a, b = dr._dash_layout_random(9, 4), dr._dash_layout_random(9, 4)
        assert np.array_equal(a, b)
        assert not np.array_equal(a, dr._dash_layout_random(9, 5))

    def test_the_force_layout_pulls_linked_nodes_together(self):
        pos = dr._dash_layout_force(7, _EDGES, None, 80, 3)
        assert pos.shape == (7, 2) and np.isfinite(pos).all()
        assert np.array_equal(pos, dr._dash_layout_force(7, _EDGES, None, 80, 3))
        inside = np.mean([_dist(pos, a, b) for a, b in _EDGES[:6]])
        across = np.mean([_dist(pos, a, b) for a in (0, 1) for b in (4, 5)])
        assert inside < across
        # The node with no link stays in view: not flung far off.
        span = np.ptp(pos[:6], axis=0).max()
        assert np.abs(pos[6] - pos[:6].mean(0)).max() < 3 * span

    def test_the_layouts_of_networkx(self, monkeypatch):
        pytest.importorskip("networkx")
        pos = dr._dash_layout_nx("shell", 7, _EDGES)
        assert pos.shape == (7, 2) and np.isfinite(pos).all()
        # Every pair of five nodes joined: no drawing without a crossing.
        k5 = np.array([[a, b] for a in range(5) for b in range(a + 1, 5)])
        with pytest.raises(dr.DashSpecError, match="crossing"):
            dr._dash_layout_nx("planar", 5, k5)

    def test_without_networkx_the_refusal_names_the_command(self, monkeypatch):
        monkeypatch.setitem(sys.modules, "networkx", None)
        with pytest.raises(dr.DashSpecError,
                           match=r"dash_setup, optional\(networkx\)"):
            dr._dash_layout_nx("shell", 7, _EDGES)


class TestTheParts:
    def test_sizes_colours_and_columns(self):
        got = dr._dash_net_scale([1.0, None, 5.0, 3.0], 10.0, 20.0, 4.0)
        assert list(got) == [10.0, 4.0, 20.0, 15.0]
        assert dr._dash_net_scale([0.0, 4.0, 1.0], 0.0, 8.0, 0.0,
                                  root=True)[2] == pytest.approx(4.0)
        assert list(dr._dash_net_scale([2.0, 2.0], 0.0, 8.0, 1.0)) == [4.0, 4.0]
        fills, levels, keys = dr._dash_net_colours(
            ["b", "a", None, "b"], "cat", "#bdbdbd", levels=["b", "a"])
        # The levels in the order given, a missing one last; never a red
        # or a green among the first colours.
        assert levels == ["b", "a", "."]
        assert keys[:2] == list(dr._DASH_EXTRA_SAFE[:2])
        assert fills == [keys[0], keys[1], keys[2], keys[0]]
        fills, levels, keys = dr._dash_net_colours(
            [1.0, None, 9.0], "num", "#bdbdbd")
        assert levels == [] and fills[1] == "#bdbdbd"
        assert fills[0] != fills[2]
        assert dr._dash_net_column({"a": [1, 2, 3]}, "a", 4, rows=2) == [
            1, 2, None, None]
        assert dr._dash_net_column({}, "a", 2) == [None, None]

    def test_lines_arcs_loops_and_arrowheads(self):
        pos = np.array([[0.0, 0.0], [1.0, 0.0]])
        xs, ys, mid, ax, ay = dr._dash_net_paths(pos, [0], [1], 0.0, False, 0.0)
        assert (xs, ys, mid, ax) == ([[0.0, 1.0]], [[0.0, 0.0]], [(0.5, 0.0)], [])
        xs, ys, mid, ax, ay = dr._dash_net_paths(pos, [0, 1], [1, 1], 0.5,
                                                 True, 0.1)
        # An arc's middle stands half the link's length times curved off
        # the straight line (a quadratic curve's middle is half way to
        # its control point).
        assert (xs[0][0], xs[0][-1]) == (0.0, 1.0)
        assert max(ys[0]) == pytest.approx(0.25, abs=0.01)
        # A link from a node to itself is a closed loop beside it.
        assert (xs[1][0], ys[1][0]) == pytest.approx((xs[1][-1], ys[1][-1]))
        assert max(np.hypot(np.array(xs[1]) - 1, np.array(ys[1]))) < 0.2
        # An arrowhead a link: a triangle whose tip stands back from the
        # second end.
        assert len(ax) == 2 and len(ax[0]) == 3
        assert np.hypot(ax[0][0] - 1.0, ay[0][0]) == pytest.approx(0.1, abs=0.02)

    def test_what_the_kept_rows_leave_drawn(self):
        spec = {"prefix": dr._DASH_RP, "row_id": _RID, "need": "any",
                "table": {"t": ["a", "b", "c", "d"]},
                "keys": [[11], [12, 13], None, [14]]}
        got = dr._dash_net_part([11, 13], spec)
        assert got["t"] == ["a", "b", "c"]
        assert got[_P + "members"] == [[11], [13], []]
        got = dr._dash_net_part([11, 13], dict(spec, need="all"))
        assert got["t"] == ["a", "c"]
        assert dr._dash_net_part([], spec)["t"] == ["c"]


def _render(options, tmp_path, build_options=None):
    plot = {"type": "network", "yvar": "", "xvar": "", "vars": "",
            "options": options}
    _, sp, dp = _write(tmp_path, make_spec([plot], build_options=build_options))
    with warnings.catch_warnings(record=True) as said:
        warnings.simplefilter("always")
        r = render_models(dr.DashRenderer(sp, dp))
    fig = list(r.figures.values())[0]
    return fig, [str(w.message) for w in said]


def _of(fig, kind):
    # (The nodes are the markers with ids: a key's swatches are markers
    # as well.)
    return [x for x in fig.renderers if type(x.glyph).__name__ == kind
            and (kind != "Scatter" or _P + "id" in x.data_source.data)]


_NET = {"directed": 0, "adjacency": 0,
        "nodes": {"id": ["a", "b", "c", "d"], "rows": 4,
                  "size_title": "Age", "size": [20, 30, None, 40],
                  "color_title": "Team", "color_kind": "cat",
                  "color_levels": ["red team", "blue team"],
                  "color": ["blue team", "red team", "red team", "blue team"],
                  "label_title": "Name", "label": ["Ann", "Bo", "Cy", "Di"]},
        "links": {"from": [0, 1, 0], "to": [1, 2, 0],
                  "width_title": "Strength", "width": [1, 5, 3],
                  "label_title": "Strength", "label": ["1", "5", "3"]}}


class TestTheLayer:
    def test_nodes_links_keys_and_tooltips(self, tmp_path):
        fig, said = _render({"layout": "circular", "xtab": {"net": _NET}},
                            tmp_path)
        (nodes,) = _of(fig, "Scatter")
        (links,) = _of(fig, "MultiLine")
        nd, ld = nodes.data_source.data, links.data_source.data
        assert list(nd[_P + "label"]) == ["Ann", "Bo", "Cy", "Di"]
        # A marker's size by nsize(): the least 7, the greatest 26, a
        # missing value the least.
        assert list(nd[_P + "px"])[0] == 7.0 and list(nd[_P + "px"])[3] == 26.0
        assert list(nd[_P + "px"])[2] == 7.0
        # A colour a level, in the levels' order, from the safe list.
        safe = dr._DASH_EXTRA_SAFE
        assert list(nd[_P + "fill"]) == [safe[1], safe[0], safe[0], safe[1]]
        assert [t for t, _s in nodes._dash_shape_keys] == [
            "red team", "blue team"]
        assert list(nd[_P + "links"]) == [3, 2, 1, 0]
        # The places fitted to the square, the node with no link drawn.
        assert max(np.abs(list(nd["x"]) + list(nd["y"]))) == pytest.approx(1.0)
        assert list(ld[_P + "from"]) == ["Ann", "Bo", "Ann"]
        assert list(ld[_P + "to"]) == ["Bo", "Cy", "Ann"]
        assert list(ld[_P + "px"]) == [0.75, 5.0, 2.875]
        assert [t for t, _c in links._dash_shape_hover] == [
            "from", "to", "Strength"]
        assert [t for t, _c in nodes._dash_shape_hover] == [
            "node", "links", "Age", "Team"]
        # The links' texts ride on the links' rows, the nodes' on theirs.
        texts = {t.glyph.text: t for t in _of(fig, "Text")}
        assert texts[_P + "elabel"].data_source is links.data_source
        assert texts[_P + "label"].data_source is nodes.data_source
        assert not _of(fig, "Patches")
        assert not any(ax.visible for ax in fig.xaxis + fig.yaxis)
        # Read from tables apart from the data: nothing for a filter.
        assert not hasattr(links, "_dash_agg_config")

    def test_arrowheads_arcs_places_of_the_table_and_a_number_key(self, tmp_path):
        net = dict(_NET, nodes=dict(
            _NET["nodes"], color_kind="num", color=[1.0, 2.0, None, 4.0],
            x=[0.0, 10.0, 10.0, 0.0], y=[0.0, 0.0, 5.0, 5.0]))
        net["nodes"].pop("color_levels")
        fig, said = _render({"layout": "xy", "directed": "1", "curved": "0.2",
                             "xtab": {"net": net}}, tmp_path)
        (nodes,) = _of(fig, "Scatter")
        (links,) = _of(fig, "MultiLine")
        (heads,) = _of(fig, "Patches")
        nd = nodes.data_source.data
        # The table's own places, their shape kept: twice as wide as tall.
        assert list(nd["x"]) == pytest.approx([-1.0, 1.0, 1.0, -1.0])
        assert list(nd["y"]) == pytest.approx([-0.5, -0.5, 0.5, 0.5])
        assert len(heads.data_source.data["xs"]) == 3
        assert len(links.data_source.data["xs"][0]) > 2
        # A number colours on one hue's ramp, with the colour key.
        assert nodes.glyph.fill_color.field == _P + "cval"
        assert not getattr(nodes, "_dash_shape_keys", None)

    def test_a_layout_that_is_none_and_tables_not_found(self, tmp_path):
        with pytest.raises(Exception, match=r"layout\(wheel\) is not a layout"):
            _render({"layout": "wheel", "xtab": {"net": _NET}}, tmp_path)
        with pytest.raises(Exception, match="node and link tables"):
            _render({"layout": "circular"}, tmp_path)

    def test_over_the_caps_a_note_and_the_graph(self, tmp_path):
        dr._dash_reset_notes()
        fig, said = _render(
            {"layout": "force", "xtab": {"net": _NET}}, tmp_path,
            build_options={"limits": {"network_nodes": 3,
                                      "network_edges": 2}})
        assert len(_of(fig, "MultiLine")[0].data_source.data["xs"]) == 3
        assert [m for m in said if "force layout of 4 nodes" in m], said
        assert [m for m in said if "3 links" in m and "(over 2)" in m], said

    def test_links_read_from_the_rows_follow_them(self, tmp_path):
        # A link a row of the data, told by the number the page holds of
        # it (here the column weight, a number a row).
        obs = [int(v) for v in _DF["weight"]]
        net = {"directed": 1, "adjacency": 0,
               "nodes": {"id": ["a", "b", "c", "d"], "rows": 4},
               "links": {"from": [0, 1, 2], "to": [1, 2, 0],
                         "obs": [obs[0], obs[4], obs[7]]}}
        fig, said = _render({"layout": "circular", "directed": "1",
                             "wexp": "weight", "xtab": {"net": net}},
                            tmp_path)
        (nodes,) = _of(fig, "Scatter")
        (links,) = _of(fig, "MultiLine")
        (heads,) = _of(fig, "Patches")
        ld = links.data_source.data
        assert [list(m) for m in ld[_P + "members"]] == [[0], [4], [7]]
        # The node with no link is no row's: always drawn.
        assert list(nodes.data_source.data[_P + "id"]) == ["a", "b", "c", "d"]
        for part in (links, nodes, heads):
            cfg = part._dash_agg_config
            assert (cfg["type"], cfg["key"]) == ("cmd", "network")
            assert part._dash_agg_source is part.data_source
        # What a filter that keeps rows 4 and 7 leaves, as the page
        # reckons it: two links, their three nodes and the lone one.
        got = dr._dash_net_part([4, 7], links._dash_agg_config["spec"])
        assert got[_P + "fi"] == [1, 2] and got[_P + "ti"] == [2, 0]
        got = dr._dash_net_part([4], nodes._dash_agg_config["spec"])
        assert got[_P + "id"] == ["b", "c", "d"]
        assert got["x"] == [list(nodes.data_source.data["x"])[i]
                            for i in (1, 2, 3)]
        got = dr._dash_net_part([4], heads._dash_agg_config["spec"])
        assert len(got["xs"]) == 1
        # Rows selected in a linked graph reach the links.
        assert links._dash_bin_raw is not None

    def test_nodes_read_from_the_rows_take_their_links_with_them(self, tmp_path):
        obs = [int(v) for v in _DF["weight"]]
        net = {"directed": 0, "adjacency": 1,
               "nodes": {"id": ["a", "b", "c"], "rows": 3, "obs": obs[:3]},
               "links": {"from": [0, 1], "to": [1, 2]}}
        fig, said = _render({"layout": "circular", "wexp": "weight",
                             "xtab": {"net": net}}, tmp_path)
        (nodes,) = _of(fig, "Scatter")
        (links,) = _of(fig, "MultiLine")
        got = dr._dash_net_part([0, 1], nodes._dash_agg_config["spec"])
        assert got[_P + "id"] == ["a", "b"]
        # A link is drawn while both its ends are.
        got = dr._dash_net_part([0, 1], links._dash_agg_config["spec"])
        assert got[_P + "fi"] == [0] and got[_P + "ti"] == [1]
        assert nodes._dash_bin_raw is not None
