"""The served application's tests of test_data_table.py.

Split from test_data_table.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_data_table.py.
"""
import pytest  # noqa: F401

import test_data_table as _src
from split_helpers import helpers_of
from data_table_helpers import _DF, _TMP, _table_spec, _write
from test_data_table import (
    CustomJS,
    DataTable,
    Select,
    _models,
    _one,
    _rows,
    _saved,
    _served,
    _table_cells,
    dr,
    os,
    tempfile,
    warnings)


class TestATableIsDrawn(helpers_of(_src.TestATableIsDrawn)):
    def test_served_cell_is_the_same(self):
        doc = _served(_table_spec({"table": "on"}))
        cell, toggle, dt, note = _one(doc)
        # Flipped (BUGS.md "A graph's canvas ended before its own x axis, x title and colour key labels"): the figure sits in its
        # graph region box.
        assert "dash_graph_region" in cell.children[0].tags
        assert type(cell.children[0].children[0]).__name__ == "figure"
        assert toggle.label == "Data table"
        assert [c.title for c in dt.columns] == [
            c.title for c in _one(_saved(_table_spec(
                {"table": "on"}))._last_layout_root)[2].columns]

    def test_without_the_option_nothing_is_added(self):
        r = _saved(_table_spec())
        assert not _table_cells(r._last_layout_root)
        assert not [c for c in r.df.columns
                    if str(c).startswith("__dash_tbl_")]
        assert not [m for m in _models(r._last_layout_root)
                    if isinstance(m, DataTable)]
        doc = _served(_table_spec())
        assert not [m for m in _models(doc) if isinstance(m, DataTable)]


class TestTheColumns(helpers_of(_src.TestTheColumns)):
    def test_order_and_titles(self):
        spec = _table_spec({"table": "on", "hover": "price rep mpg"})
        for root in (_saved(spec)._last_layout_root, _served(spec)):
            dt = _one(root)[2]
            # x then y (the tooltip's order), then hover() not yet listed.
            assert [c.field for c in dt.columns] == [
                "__dash_tbl_weight", "__dash_tbl_mpg", "__dash_tbl_price",
                "__dash_tbl_rep"]
            assert [c.title for c in dt.columns] == [
                "weight", "Mileage (mpg)", "Price", "rep"]
            assert all(c.sortable for c in dt.columns)
            assert dt.sortable and dt.index_position is None


class TestTheText(helpers_of(_src.TestTheText)):
    def test_formats_labels_and_missing(self):
        spec = _table_spec({"table": "on", "hover": "price foreign rep"})
        for root in (_saved(spec)._last_layout_root, _served(spec)):
            rows = _rows(_one(root)[2])
            assert rows["Price"] == [dr._dash_fmt_text(v, "%8.0gc")
                                     for v in _DF["price"]]
            assert rows["Price"][0] == "4,099"
            assert rows["Car origin"] == ["Domestic", "Foreign"] * 5
            assert rows["rep"][1] == "."
            assert rows["weight"][0] == "2,930"


class TestTheView(helpers_of(_src.TestTheView)):
    def test_a_qualified_graph_lists_its_first_drawn_rows(self):
        # A linked graph draws the link group's source through a view; its
        # table lists the graph's own rows, the first three of them -- not
        # the source's first three, which the qualifier drops.
        spec = self._linked({"table": "rows(3)"})
        want = [dr._dash_fmt_text(v, "%8.0g") for v in _DF["mpg"] if v > 22]
        for root in (_saved(spec)._last_layout_root, _served(spec)):
            dt = _one(root)[2]
            assert _rows(dt)["Mileage (mpg)"] == want[:3]
        assert _DF["mpg"][0] <= 22

    def test_a_layer_if_table_follows_a_served_move(self):
        from mode_parity_helpers import _fire, _widgets_of
        doc = _served(self._layer_if({"table": "on", "hover": "foreign"},
                                     {"filter": "foreign, type(dropdown)"}))
        dt = _one(doc)[2]
        w = [x for x in _widgets_of(doc) if isinstance(x, Select)][0]
        _fire(w, [v for v, lab in w.options if lab == "Foreign"][0])
        keep = _DF[(_DF["mpg"] > 22) & (_DF["foreign"] == 1)]
        assert _rows(dt)["Mileage (mpg)"] == [
            dr._dash_fmt_text(v, "%8.0g") for v in keep["mpg"]]

    def test_a_linked_table_follows_a_served_move(self):
        from mode_parity_helpers import _fire, _widgets_of
        doc = _served(self._linked({"table": "on", "hover": "foreign"},
                                   {"filter": "foreign, type(dropdown)"}))
        dt = _one(doc)[2]
        w = [x for x in _widgets_of(doc) if isinstance(x, Select)][0]
        _fire(w, [v for v, lab in w.options if lab == "Foreign"][0])
        keep = _DF[(_DF["mpg"] > 22) & (_DF["foreign"] == 1)]
        assert _rows(dt)["Mileage (mpg)"] == [
            dr._dash_fmt_text(v, "%8.0g") for v in keep["mpg"]]

    @pytest.mark.parametrize("go", [{"table": "on"},
                                    {"table": "on", "by": "foreign"}],
                             ids=["plain", "by"])
    def test_a_served_move_rewrites_the_table(self, go):
        from mode_parity_helpers import _fire, _widgets_of
        doc = _served(_table_spec(dict(go, hover="foreign"),
                                  {"filter": "foreign, type(dropdown)"}))
        dt = _one(doc)[2]
        w = [x for x in _widgets_of(doc) if isinstance(x, Select)][0]
        _fire(w, [v for v, lab in w.options if lab == "Foreign"][0])
        assert list(dt.source.data["__dash_tbl_foreign"]) == ["Foreign"] * 5


class TestTheCap(helpers_of(_src.TestTheCap)):
    def test_rows_sub_option(self):
        for root in (_saved(_table_spec({"table": "rows(5) open"}))
                     ._last_layout_root,
                     _served(_table_spec({"table": "rows(5) open"}))):
            _, toggle, dt, note = _one(root)
            assert len(dt.view.filter.indices) == 5
            assert note.visible is True
        _, toggle, dt, note = _one(_saved(_table_spec(
            {"table": "on"}))._last_layout_root)
        assert len(dt.view.filter.indices) == 10
        assert note.visible is False
        assert "dash_table_cap=1000" in dt.tags


class TestTheToggle:

    def test_default_folded(self):
        for root in (_saved(_table_spec({"table": "on"}))._last_layout_root,
                     _served(_table_spec({"table": "on"}))):
            _, toggle, dt, note = _one(root)
            assert toggle.active is False and dt.visible is False
            cb = toggle.js_property_callbacks["change:active"][0]
            assert isinstance(cb, CustomJS)
            assert cb.code == dr._DASH_TABLE_TOGGLE_JS
            assert cb.args["dt"] is dt and cb.args["note"] is note

    def test_open(self):
        for root in (_saved(_table_spec({"table": "open"}))
                     ._last_layout_root,
                     _served(_table_spec({"table": "open"}))):
            _, toggle, dt, _ = _one(root)
            assert toggle.active is True and dt.visible is True


class TestByGraphs:

    def _both(self, go):
        spec = _table_spec(dict({"by": "foreign"}, **go))
        return [_saved(spec)._last_layout_root, _served(spec)]

    def test_one_table_under_the_grid_both_modes(self):
        for root in self._both({"table": "on"}):
            cell, toggle, dt, note = _one(root)
            assert type(cell.children[0]).__name__ not in ("figure",)
            assert [m for m in _models(cell.children[0])
                    if type(m).__name__ == "figure"]

    def test_rows_come_from_every_panel(self):
        for root in self._both({"table": "on"}):
            dt = _one(root)[2]
            assert len(dt.view.filter.indices) == 10

    def test_a_linked_by_graph_lists_its_panels_rows(self):
        spec = TestTheView._linked({"table": "on", "by": "foreign"})
        for root in (_saved(spec)._last_layout_root, _served(spec)):
            rows = _rows(_one(root)[2])
            assert sorted(rows["Mileage (mpg)"]) == sorted(
                dr._dash_fmt_text(v, "%8.0g") for v in _DF["mpg"] if v > 22)

    def test_the_panel_column_leads_with_the_panel_labels(self):
        for root in self._both({"table": "on"}):
            dt = _one(root)[2]
            assert dt.columns[0].title == "Car origin"
            rows = _rows(dt)
            assert sorted(set(rows["Car origin"])) == ["Domestic", "Foreign"]

    def test_the_cap_applies_to_the_union(self):
        for root in self._both({"table": "rows(5)"}):
            assert len(_one(root)[2].view.filter.indices) == 5


class TestTheTableFollowsAMove(helpers_of(_src.TestTheTableFollowsAMove)):
    def test_served_doc_in_chrome(self):
        """The served app's table in a browser: shown by its toggle, and
        holding the kept rows after the server answers a dropdown move."""
        import responsive_probe
        if responsive_probe.find_chrome() is None:
            pytest.skip("headless Chrome is not installed; set DASH_CHROME "
                        "(a skip is red under DASH_STRICT=1)")
        from csp_browser_helpers import _CspProbe
        from server_serves_helpers import _Served
        tag, sp, dp = _write(_table_spec(
            {"table": "on", "hover": "foreign"},
            {"filter": "foreign, type(dropdown)"}))
        # bokeh serve answers at /<the file's name>: app.py, at /app.
        ap = os.path.join(tempfile.mkdtemp(dir=_TMP), "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        table = ("(() => { const t = __dash_models('DataTable')[0]; "
                 "return JSON.stringify([t.visible, t.source.get_length(), "
                 "t.source.data['__dash_tbl_foreign'].slice()]); })()")
        with _Served(ap) as srv, _CspProbe(srv.url("/app")) as p:
            p.in_task("__dash_models('Toggle')[0].active = true;")
            shown = p.wait_change(table, p.read(table))
            assert shown[0] is True and shown[1] == 10, shown
            p.in_task(
                "const s = __dash_models('Select')[0]; const o = "
                "s.options.find(o => (Array.isArray(o) ? o[1] : o) === "
                "'Foreign'); s.value = Array.isArray(o) ? o[0] : o;")
            after = p.wait_change(table, shown, timeout=20)
            assert after[1] == 5 and set(after[2]) == {"Foreign"}, after
            assert p.js_errors() == [], p.js_errors()
