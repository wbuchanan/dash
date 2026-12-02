"""The served application's tests of test_embedded_rows.py.

Split from test_embedded_rows.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_embedded_rows.py.
"""
import pytest  # noqa: F401

import test_embedded_rows as _src
from split_helpers import helpers_of
from test_embedded_rows import (
    GlyphRenderer,
    Q1,
    Q3,
    Select,
    _CASES,
    _COLOR_CASES,
    _DROPDOWN,
    _IDS,
    _NODE_RUNS,
    _NUMBERED,
    _RANGE,
    _case,
    _doc_values,
    _drawn_positions,
    _excluded_hits,
    _factors,
    _in_ranks,
    _index_values_doc,
    _index_values_page,
    _legend_labels,
    _mask,
    _p,
    _page_values,
    _saved,
    _saved_ids,
    _saved_widgets,
    _scatter_pairs,
    _sel_saved,
    _sel_served,
    _sentinel_frame,
    _served,
    _served_after_move,
    _served_widgets,
    _snapshot_rows,
    _sources,
    _sspec,
    _truth,
    _widget_state,
    dr,
    drawn_renderers,
    js_runner,
    pd,
    plot_for,
    tp,
    warnings)
import served_filter_move_helpers as sfm  # noqa: E402
import test_served_filter_move as sfm_t  # noqa: E402

pytestmark = pytest.mark.batch


class TestThePageIndex(helpers_of(_src.TestThePageIndex)):
    def test_kept_rows_are_ranked_first_in_data_order(self):
        got = dr._dash_page_index(pd.RangeIndex(10), _mask({1, 3, 5, 7, 9}))
        assert list(got) == [5, 0, 6, 1, 7, 2, 8, 3, 9, 4]

    def test_every_row_kept_is_the_identity(self):
        got = dr._dash_page_index(pd.RangeIndex(10), _mask(set(range(10))))
        assert list(got) == list(range(10))

    def test_an_empty_frame(self):
        got = dr._dash_page_index(pd.RangeIndex(0),
                                  pd.Series([], dtype=bool))
        assert list(got) == []

    def test_a_non_range_index(self):
        idx = pd.Index([10, 20, 30])
        got = dr._dash_page_index(idx, pd.Series([False, True, True],
                                                 index=idx))
        assert list(got) == [2, 0, 1]


class TestRelabel(helpers_of(_src.TestRelabel)):
    def test_series_dicts_and_lists_are_relabelled_in_order(self):
        old = pd.RangeIndex(4)
        new = pd.Index([2, 0, 3, 1])
        s = pd.Series([True, False, True, False], index=old)
        plan = {"rows": s, "need": {"a": s.copy()}, "graph_rows": {"g": s},
                "link_rows": s, "filter_rows": [s, s]}
        got = dr._dash_relabel(plan, old, new)
        for v in [got["rows"], got["need"]["a"], got["graph_rows"]["g"],
                  got["link_rows"]] + got["filter_rows"]:
            assert list(v.index) == [2, 0, 3, 1]
            assert v.tolist() == [True, False, True, False]

    def test_a_series_not_indexed_like_the_data_raises(self):
        with pytest.raises(ValueError, match="not indexed like the data"):
            dr._dash_relabel(pd.Series([1, 2]), pd.RangeIndex(10),
                             pd.RangeIndex(10))

    def test_other_values_pass_through(self):
        assert dr._dash_relabel("x", pd.RangeIndex(1), pd.RangeIndex(1)) \
            == "x"
        assert dr._dash_relabel(None, pd.RangeIndex(1),
                                pd.RangeIndex(1)) is None


class TestTheServedDocumentHoldsOnlySelectedRows(helpers_of(_src.TestTheServedDocumentHoldsOnlySelectedRows)):
    def test_no_excluded_value_is_sent(self, name, build, allowed):
        doc, _ = _served(build())
        nums, strs = _doc_values(doc)
        hits = _excluded_hits(nums, strs, _sentinel_frame(), allowed)
        assert hits == [], ("served:", name, hits)

    def test_none_after_a_filter_move(self, name, build, allowed):
        doc = _served_after_move(build())
        nums, strs = _doc_values(doc)
        hits = _excluded_hits(nums, strs, _sentinel_frame(), allowed)
        assert hits == [], ("served:", name, hits)


class TestTheRowsAreTheUnionOfTheQualifiers(helpers_of(_src.TestTheRowsAreTheUnionOfTheQualifiers)):
    def test_distinct_row_ids_both_modes(self):
        spec = _sspec(plots=[_p(qual="__dashq1"), _p(qual="__dashq2")])
        r, _, _ = _saved(spec)
        assert _saved_ids(r) == set(range(7)), sorted(_saved_ids(r))
        lspec = _sspec(graphs=[("g1", [_p(qual="__dashq1"),
                                       _p(qual="__dashq2")])],
                       bo={"link": "g1"})
        doc, _ = _served(lspec)
        shared = [s for s in _sources(doc)
                  if getattr(s, "_dash_link_source", False)]
        assert shared, "served: no shared source"
        assert len(shared[0].data["index"]) == 7, (
            "served:", list(shared[0].data["index"]))


class TestTheFilterWidgetSpansItsReach(helpers_of(_src.TestTheFilterWidgetSpansItsReach)):
    def test_slider_and_range_bounds_both_modes(self, monkeypatch):
        want = tuple(_truth()["p5"]["price_gt_4500"])
        for f, kind in (("price, type(range)", "RangeSlider"),
                        ("price, type(slider)", "Slider")):
            spec = tp._spec([plot_for("scatter")], {"filter": f},
                            if_expr="price > 4500")
            r, _ = tp._standalone(spec)
            (w,) = r.filter_widgets
            assert (type(w).__name__, float(w.start), float(w.end)) == (
                kind, want[0], want[1])
            doc, _ = tp._served(spec)
            (sw,) = tp._widgets_of(doc)
            assert (type(sw).__name__, float(sw.start), float(sw.end)) == (
                kind, want[0], want[1]), "served: %s" % f

    def test_dropdown_values_both_modes(self, monkeypatch):
        want = ["All"] + ["%g" % v for v in _truth()["p4"]["rep78_if_foreign"]]
        auto = sfm._auto().rename(columns={"rep78": "rep"})
        # Flipped (WP-31 H2f): the levels alone were right until a dropdown
        # over a variable with a missing value in its reach listed
        # "(missing)" last; one foreign car's rep78 is missing.
        assert auto.loc[auto["foreign"] == 1, "rep"].isna().any()
        want = want + ["(missing)"]
        monkeypatch.setattr(tp, "_DF", auto)
        spec = tp._spec([plot_for("scatter")], {"filter": "rep, type(dropdown)"},
                        if_expr="foreign == 1")
        r, _ = tp._standalone(spec)
        (w,) = r.filter_widgets
        assert [lab for _v, lab in w.options] == want
        doc, _ = tp._served(spec)
        (sw,) = tp._widgets_of(doc)
        assert [lab for _v, lab in sw.options] == want, "served:"

    def test_exclude_narrows_the_reach(self):
        spec = _sspec(graphs=[("g1", [_p()], None, {"qual_col": "__dashq1"}),
                              ("g2", [_p()], None, {"qual_col": "__dashq2"})],
                      bo={"filter": "price, type(range) exclude(g2)"})
        want = [("RangeSlider", (5002.75, 5010.75), False)]
        assert _saved_widgets(spec)[0] == want
        assert _served_widgets(spec)[0] == want, "served:"

    def test_an_unqualified_filter_mode_card_spans_every_row(self):
        spec = tp._spec([plot_for("scatter")], {"filter": _RANGE},
                        if_expr="price > 4500", kpis=[tp._kpi()])
        r, _ = tp._standalone(spec)
        (w,) = r.filter_widgets
        assert (float(w.start), float(w.end)) == (3799.0, 11385.0)
        doc, _ = tp._served(spec)
        (sw,) = tp._widgets_of(doc)
        assert (float(sw.start), float(sw.end)) == (3799.0, 11385.0), "served:"

    def test_a_label_only_excluded_rows_carry_is_not_listed(self):
        spec = _sspec(plots=[_p()], bo={"filter": "lab, type(dropdown)"},
                      qual_col="__dashq1")
        want = ["All"] + ["lab-%02d" % (i + 1) for i in sorted(Q1)]
        (w,), _ = _saved_widgets(spec)
        assert w[1] == want, w
        (sw,), _ = _served_widgets(spec)
        assert sw[1] == want, ("served:", sw)


class TestAnEmptyReach(helpers_of(_src.TestAnEmptyReach)):
    def test_range_slider_and_dropdown_both_modes(self):
        spec = tp._spec([plot_for("scatter")],
                        {"filter": "price, type(range) || "
                                   "mpg, type(slider) || rep, type(dropdown)"},
                        if_expr="price > 1000000")
        want = [("RangeSlider", (0.0, 1.0), True), ("Slider", (0.0, 1.0), True),
                ("Select", ["All"], False)]
        r, _ = tp._standalone(spec)
        assert [_widget_state(w) for w in r.filter_widgets] == want
        doc, _ = tp._served(spec)
        assert [_widget_state(w) for w in tp._widgets_of(doc)] == want, \
            "served:"

    def test_date_range_both_modes(self):
        spec = tp._spec([plot_for("scatter")], {"filter": "when, type(range)",
                                                "formats": {"when": "%td"}},
                        if_expr="price > 1000000")
        want = [("RangeSlider", (0.0, 1.0), True)]
        r, _ = tp._standalone(spec)
        assert [_widget_state(w) for w in r.filter_widgets] == want
        doc, _ = tp._served(spec)
        assert [_widget_state(w) for w in tp._widgets_of(doc)] == want, \
            "served:"


class TestAFilterEveryTargetExcludes(helpers_of(_src.TestAFilterEveryTargetExcludes)):
    def test_widget_state_both_modes(self):
        spec = tp._spec([plot_for("scatter")],
                        {"filter": "price, type(range) exclude(g1 k1) || "
                                   "rep, type(dropdown) exclude(g1 k1)"},
                        kpis=[tp._kpi()])
        want = [("RangeSlider", (0.0, 1.0), True), ("Select", ["All"], False)]
        r, _ = tp._standalone(spec)
        std = [_widget_state(w) for w in r.filter_widgets]
        assert std == want
        doc, _ = tp._served(spec)
        assert [_widget_state(w) for w in tp._widgets_of(doc)] == std, \
            "served:"

    def test_a_literal_only_dashboard(self):
        spec = tp._spec([plot_for("function")], {"filter": _DROPDOWN})
        r, _ = tp._standalone(spec)
        assert [_widget_state(w) for w in r.filter_widgets] == [
            ("Select", ["All"], False)]
        doc, _ = tp._served(spec)
        assert [_widget_state(w) for w in tp._widgets_of(doc)] == [
            ("Select", ["All"], False)], "served:"


class TestTheFilterTypeFollowsTheReach(helpers_of(_src.TestTheFilterTypeFollowsTheReach)):
    def test_a_dropdown_within_the_limit_on_its_reach_both_modes(self):
        spec = tp._spec([plot_for("scatter")],
                        {"filter": "price, type(dropdown)",
                         "limits": {"filter_options": 7}},
                        if_expr="price > 4500")
        r, warns = tp._standalone(spec)
        (w,) = r.filter_widgets
        assert isinstance(w, Select) and len(w.options) == 7, w
        assert not [m for m in warns if "drawn as type(range)" in m], warns
        doc, swarns = tp._served(spec)
        (sw,) = tp._widgets_of(doc)
        assert isinstance(sw, Select) and len(sw.options) == 7, ("served:", sw)
        assert not [m for m in swarns if "drawn as type(range)" in m], (
            "served:", swarns)


class TestABrushCountsTheRowsTheGraphShows(helpers_of(_src.TestABrushCountsTheRowsTheGraphShows)):
    def test_a_layers_own_in_after_a_move_both_modes(self):
        want = _truth()["p5"]["mpg_foreign_in_3_8"]["text"]
        mv = ("Select", "Foreign")
        _, std, _ = sfm._saved_selection(self._SC_IN, 0, [0, 1, 2], ["move"],
                                         mv)
        assert std == {"k1": want}, std
        _, srv, _ = sfm_t._served_selection(self._SC_IN, 0, [0, 1, 2],
                                          ["move"], mv)
        assert srv == {"k1": want}, ("served:", srv)

    def test_a_layers_own_in_cleared_both_modes(self):
        want = _truth()["p5"]["mpg_in_3_8"]["text"]
        _, std, _ = sfm._saved_selection(self._SC_IN, 0, [0, 1], [[]])
        assert std == {"k1": want}, std
        _, srv, _ = sfm_t._served_selection(self._SC_IN, 0, [0, 1], [[]])
        assert srv == {"k1": want}, ("served:", srv)

    def test_a_qualified_link_groups_cleared_brush_both_modes(self,
                                                              monkeypatch):
        want = _truth()["p4"]["mpg_union"]["text"]
        monkeypatch.setattr(tp, "_DF", sfm._auto())
        spec = tp._spec(None, {"link": "g1 g2"},
                        graphs=[("g1", [plot_for("scatter")], None,
                                 {"if_expr": "foreign == 1", "in_expr": ""}),
                                ("g2", [plot_for("scatter")], None,
                                 {"if_expr": "price > 10000",
                                  "in_expr": ""})],
                        kpis=[tp._kpi(update="brush")])
        _, std, _ = sfm._saved_selection(spec, 0, [0, 1], [[]])
        assert std == {"k1": want}, std
        _, srv, _ = sfm_t._served_selection(spec, 0, [0, 1], [[]])
        assert srv == {"k1": want}, ("served:", srv)

    def test_a_by_panel_with_a_layer_qualifier_both_modes(self):
        spec = tp._spec([plot_for("scatter", if_expr="price > 4500")], None,
                        {"by": "foreign"}, kpis=[tp._kpi(update="brush")])
        df = tp._DF
        for fig, f in ((0, 0.0), (1, 1.0)):
            rows = df[(df["foreign"] == f) & (df["price"] > 4500)]
            want = float(rows["mpg"].mean())
            _, std, _ = sfm._saved_selection(spec, fig, [0], [[]])
            assert abs(float(std["k1"]) - want) < 1e-4, (fig, std, want)
            _, srv, _ = sfm_t._served_selection(spec, fig, [0], [[]])
            assert srv == std, ("served:", fig, srv, std)


class TestAfterAMoveBothModesDrawTheSameRows(helpers_of(_src.TestAfterAMoveBothModesDrawTheSameRows)):
    def test_linked_by_with_a_layer_if(self):
        spec = tp._spec([plot_for("scatter", if_expr="price > 4500")],
                        {"link": "g1", "filter": _RANGE}, {"by": "foreign"})
        df = tp._DF
        oracle = [sorted(df.index[(df["foreign"] == f) & (df["price"] > 4500)
                                  & (df["price"] >= self._LO)])
                  for f in (0.0, 1.0)]
        self._both(spec, oracle)

    def test_linked_graph_if_with_a_layer_if(self):
        spec = tp._spec(None, {"link": "g1 g2", "filter": _RANGE},
                        graphs=[("g1", [plot_for("scatter",
                                                 if_expr="price > 4500")],
                                 None, {"if_expr": "foreign == 1",
                                        "in_expr": ""}),
                                ("g2", [plot_for("scatter")])])
        df = tp._DF
        oracle = [sorted(df.index[(df["foreign"] == 1) & (df["price"] > 4500)
                                  & (df["price"] >= self._LO)]),
                  sorted(df.index[df["price"] >= self._LO])]
        self._both(spec, oracle)


class TestTheJoinKeyFollowsThePagesRows(helpers_of(_src.TestTheJoinKeyFollowsThePagesRows)):
    def test_sort_varlist_under_a_layer_if_both_modes(self):
        """sort(price) through the rank column __dashs1, the layer on rows
        4-6, whose ranks run backwards: the line joins rows 6, 5, 4 in
        both modes.  The saved order is read from the line's row ids
        (through ``r._page_labels``) and from its y values; the served
        one from its y values, each sentinel mpg naming its row (a
        served mapper copy's ``index`` is a position in the layer's
        source, E-8 probe 5)."""
        df = _sentinel_frame()
        df["__dashs1"] = [1.0, 2.0, 3.0, 6.0, 5.0, 4.0, 7.0, 8.0, 9.0, 10.0]
        p = dict(_p("line", qual="__dashq3"), sortvars="price")
        spec = _sspec(plots=[p], bo={"sort_cols": {"price": "__dashs1"}})
        r, _, _ = _saved(spec, df)
        labels = getattr(r, "_page_labels", None)

        def obs_of_mpg(vals):
            return [int(df.index[df["mpg"] == float(v)][0]) for v in vals]

        def line_of(figs):
            (fig,) = figs
            (line,) = [g for g in drawn_renderers(fig)
                       if isinstance(g, GlyphRenderer)
                       and type(g.glyph).__name__ == "Line"]
            return line

        line = line_of(list(r.figures.values()))
        ids = list(line.data_source.data[dr._ROW_ID_COLUMN])
        saved = [int(labels[int(v)]) if labels is not None else int(v)
                 for v in ids]
        assert saved == [5, 4, 3], saved
        assert obs_of_mpg(line.data_source.data[line.glyph.y]) == saved
        doc, _ = _served(spec, df)
        sline = line_of(sfm._figures(doc))
        served = obs_of_mpg(sline.data_source.data[sline.glyph.y])
        assert served == saved, ("served:", served, saved)


class TestTheServedIndexIsARank(helpers_of(_src.TestTheServedIndexIsARank)):
    @pytest.mark.parametrize("name,build,allowed", _CASES, ids=_IDS)
    def test_no_index_label_outside_the_pages_ranks(self, name, build,
                                                    allowed):
        m = len(allowed)
        _r, page, _ = _saved(build())
        bad = _in_ranks(_index_values_page(page), m)
        assert bad == [], (name, m, sorted(set(bad)))
        doc, _ = _served(build())
        bad = _in_ranks(_index_values_doc(doc), m)
        assert bad == [], ("served:", name, m, sorted(set(bad)))

    @pytest.mark.parametrize("name,build,allowed", _CASES, ids=_IDS)
    def test_none_after_a_filter_move(self, name, build, allowed):
        doc = _served_after_move(build())
        bad = _in_ranks(_index_values_doc(doc), len(allowed))
        assert bad == [], ("served:", name, sorted(set(bad)))

    @pytest.mark.parametrize("name", _NUMBERED)
    def test_a_row_is_numbered_as_the_saved_page_numbers_it(self, name):
        """Each drawn row's served ``index`` is the saved page's
        ``__dash_row__`` for the same observation, and ``r._page_labels`` turns
        it into the observation's label."""
        _n, build, _allowed = _case(name)
        r, _, _ = _saved(build())
        labels = getattr(r, "_page_labels", None)
        assert labels is not None, "the saved page records no _page_labels"
        saved = _scatter_pairs(list(r.figures.values()), dr._ROW_ID_COLUMN)
        doc, _ = _served(build())
        served = _scatter_pairs(sfm._figures(doc), "index")
        assert served and served == saved, ("served:", served, saved)
        df = _sentinel_frame()
        for mpg, rank in saved.items():
            obs = int(df.index[df["mpg"] == mpg][0])
            assert int(labels[rank]) == obs, (mpg, rank, obs)

    def test_a_linked_selection_names_the_same_observations_both_modes(self):
        _n, build, allowed = _case("link q1 q2")
        spec = build()
        spec["kpis"] = [tp._kpi(update="brush")]
        spec["build_options"]["registry"] += " k1"
        m = len(allowed)
        r, _, _ = _saved(spec)
        doc, _ = _served(spec)
        shared = [s for s in _sources(doc)
                  if getattr(s, "_dash_link_source", False)][0]
        assert list(shared.data["index"]) == list(range(m)), (
            "served:", list(shared.data["index"]))
        assert list(r._dash_linked_source.data[dr._ROW_ID_COLUMN]) == \
            list(range(m))
        df = _sentinel_frame()
        want_rows = [int(x) for x in r._page_labels[0:2]]
        want = float(df["mpg"].iloc[want_rows].mean())
        _NODE_RUNS.append(1)
        _, std, _ = _sel_saved(spec, [0, 1])
        assert abs(float(std["k1"].replace(",", "")) - want) < 1e-3, std
        srv = _sel_served(spec, [0, 1])
        assert srv == std, ("served:", srv, std)

    def test_a_brush_selection_names_its_observations_both_modes(self):
        spec = tp._spec([plot_for("scatter", if_expr="price > 4500")],
                        {"filter": _RANGE}, kpis=[tp._kpi(update="brush")])
        r, _ = tp._standalone(spec)
        (fig,) = r.figures.values()
        (g,) = [x for x in drawn_renderers(fig) if isinstance(x, GlyphRenderer)]
        pos = _drawn_positions(g)[:2]
        _, std, _ = sfm._saved_selection(spec, 0, pos, [])
        _NODE_RUNS.append(1)
        doc, _ = tp._served(spec)
        (sfig,) = sfm._figures(doc)
        (sg,) = [x for x in drawn_renderers(sfig) if isinstance(x, GlyphRenderer)]
        spos = _drawn_positions(sg)[:2]
        srv, _, _ = sfm_t._served_selection(spec, 0, spos, [])
        std_b, _, _ = sfm._saved_selection(spec, 0, pos, [])
        assert std_b == {"k1": "23.5"}, std_b
        assert srv == {"k1": "23.5"}, ("served:", srv)

    def test_a_qualified_card_after_a_move_both_modes(self):
        spec = _sspec(plots=[_p()], bo={"filter": _RANGE},
                      kpis=[tp._kpi(update="filter", qual_col="__dashq3")],
                      qual_col="__dashq1")
        lo, hi = 5003.0, 5010.75
        df = _sentinel_frame()
        rows = df.iloc[sorted(Q3)]
        rows = rows[(rows["price"] >= lo) & (rows["price"] <= hi)]
        want = float(rows["mpg"].mean())
        r, _, _ = _saved(spec)
        sess = js_runner.JsSession(r.filter_callbacks)
        (w,), (cb,) = r.filter_widgets, r.filter_callbacks
        sess.set(w, (lo, hi))
        sess.run(cb)
        _NODE_RUNS.append(1)
        std = sfm._cards(d.text for d in r.kpi_divs.values())
        assert abs(float(std["k1"].replace(",", "")) - want) < 1e-3, std
        doc, _ = _served(spec)
        (sw,) = tp._widgets_of(doc)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tp._fire(sw, (lo, hi))
        srv = sfm._served_cards(doc)
        assert srv == std, ("served:", srv, std)

    def test_csv_makes_the_relabel_the_identity(self, tmp_path):
        import export_helpers as te
        spec = te._export_spec()
        spec["graphs"][0]["plots"][0]["in_expr"] = "2/3"
        r = te._saved(tmp_path, spec)
        sdir = tmp_path / "srv"
        sdir.mkdir()
        doc = te._served(sdir, spec)
        if isinstance(doc, tuple):
            doc = doc[0]
        for state in ({}, {"mpg": (26.0, 40.0)}):
            assert te._saved_file(r, state) == te._served_file(doc, state), \
                state
        idx = [list(s.data["index"]) for s in _sources(doc)
               if "mpg" in s.data and "index" in s.data]
        assert [1] in idx, ("served:", idx)

    def test_every_row_source_carries_an_index(self):
        frame_vars = {"mpg", "weight", "price", "foreign", "rep", "when"}
        bad = []
        for t in ("scatter", "line", "connected", "lfit", "histogram",
                  "kdensity", "rarea", "rspike", "pcspike", "area", "bar",
                  "dropline", "dot", "lpoly", "function"):
            for link in ("", "g1"):
                spec = tp._spec([plot_for(t, if_expr="price > 4500")],
                                {"filter": _RANGE, "link": link})
                doc, _ = tp._served(spec)
                # Flipped (WP-34 PIC-1): an area's outline ring is drawn
                # from its fill's source, not from rows (A-6).
                rings = {id(m.data_source) for m in doc.models
                         if "dash_area_outline" in (getattr(m, "tags", None)
                                                    or [])}
                for s in _sources(doc):
                    if id(s) in rings:
                        continue
                    if (frame_vars & set(s.data)) and "index" not in s.data:
                        bad.append((t, link, sorted(s.data)))
        assert bad == [], bad


class TestColorvarReadsTheLayersRows(helpers_of(_src.TestColorvarReadsTheLayersRows)):
    @pytest.mark.parametrize("case", list(_COLOR_CASES))
    def test_no_missing_key_both_modes(self, case):
        spec = _COLOR_CASES[case]()
        r, _, _ = _saved(spec)
        doc, _ = _served(spec)
        sf = _factors([r._last_layout_root])
        vf = _factors(doc)
        for fs in sf + vf:
            assert "__missing__" not in fs, (case, fs)
        for lab in _legend_labels([r._last_layout_root]) + _legend_labels(doc):
            assert "(missing)" not in lab, (case, lab)
        if case in ("string", "linked"):
            want = ["sent-%02d" % (i + 1) for i in sorted(Q1)]
            assert want in sf, (case, sf)
            assert want in vf, ("served:", case, vf)
        assert sf == vf, ("served:", case, sf, vf)


class TestTheCsvContract(helpers_of(_src.TestTheCsvContract)):
    def test_csv_still_embeds_every_row_both_modes(self):
        spec = _sspec(plots=[_p()], bo={"filter": _RANGE, "csv": "1"},
                      qual_col="__dashq1")
        r, page, _ = _saved(spec)
        nums, strs = _page_values(page)
        assert len(_excluded_hits(nums, strs, _sentinel_frame(), Q1)) > 0
        assert _snapshot_rows(r)["snapshot"] == 10
        doc, _ = _served(spec)
        assert any(len(s.data.get("index", [])) == 5 for s in _sources(doc))
