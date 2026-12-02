"""The served application's tests of test_help_claims_5.py.

Split from test_help_claims_5.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_help_claims_5.py.
"""
import pytest  # noqa: F401

import test_help_claims_5 as _src
from split_helpers import helpers_of
from test_help_claims_5 import (  # noqa: F401
    BoxSelectTool, Document, GridPlot, _ANCHOR, _DEF, _HERE, _ORIGIN,
    _R, _TMP, _U, _auto, _both, _by, _dated, _direction, _drawn_ends,
    _drawn_labels, _free_port, _labelled, _labelsets, _marker_points,
    _one_labelset, _pair_figures, _payload, _saved_panels, _scatter,
    _served_figures, _served_panels, _sign, _spec, _texts, _write,
    by_grid, chrome_texts, dr, drawn_renderers, math, np, os,
    panel_label, sys, warnings)

pytestmark = pytest.mark.batch


class TestTheClockPositionPlacesTheLabelAsTwowayDoes(helpers_of(_src.TestTheClockPositionPlacesTheLabelAsTwowayDoes)):
    @pytest.mark.parametrize("p", list(range(13)))
    def test_the_label_is_anchored_where_twoway_anchors_it(self, p):
        for ls in _labelled(mlabposition=str(p))[:2]:
            assert (ls.text_align, ls.text_baseline) == _ANCHOR[p], (
                f"mlabposition({p}) anchored the text at "
                f"{ls.text_align}/{ls.text_baseline}; twoway anchors it "
                f"at {_ANCHOR[p]}")
            assert (_sign(ls.x_offset), _sign(ls.y_offset)) == \
                _direction(p), (p, ls.x_offset, ls.y_offset)

    def test_the_default_is_three_oclock(self):
        for ls in _labelled()[:2]:
            assert (ls.text_align, ls.text_baseline) == _ANCHOR[3]
            # WP-30 P1.12a (Evidence E5, twoway measured): radius 2.93334
            # + default gap 2pt (2.66667 px) at 3 o'clock, not 4 px.
            assert ls.x_offset == pytest.approx(_DEF)
            assert ls.y_offset == 0

    # WP-30 P1.12a (Evidence E5, twoway measured): the offset is
    # (radius + gap) along the clock's unit vector, the gap in Stata units:
    # mlabgap(10) is 10 x 3.84 px, so 2.93334 + 38.4 px from the centre.
    @pytest.mark.parametrize("p,want", [
        (3, (_R + 38.4, 0)), (9, (-(_R + 38.4), 0)),
        (12, (0, _R + 38.4)), (6, (0, -(_R + 38.4))),
        (0, (0, 0)),
        (1, ((_R + 38.4) / 2, (_R + 38.4) * math.sqrt(3) / 2)),
        (2, ((_R + 38.4) * math.sqrt(3) / 2, (_R + 38.4) / 2)),
        (7, (-(_R + 38.4) / 2, -(_R + 38.4) * math.sqrt(3) / 2)),
    ])
    def test_mlabgap_widens_the_gap_along_the_clock_direction(self, p, want):
        """HC5-05: twoway's mlabgap(10) moves a 9 o'clock label further
        left and does nothing at 0.  The gap is in Stata's size units."""
        for ls in _labelled(mlabposition=str(p), mlabgap="10")[:2]:
            assert ls.x_offset == pytest.approx(want[0]), (p, ls.x_offset)
            assert ls.y_offset == pytest.approx(want[1]), (p, ls.y_offset)

    # WP-30 P1.12a (Evidence E5, twoway measured): the gap is Stata units
    # (3.84 px each) added to the marker radius 2.93334 px; small and tiny
    # are gsize 2.777 and 1.3888 units.
    @pytest.mark.parametrize("gap,want", [
        ("0", _R), ("-2", _R - 2 * _U), ("2.5", _R + 2.5 * _U),
        ("small", _R + 2.777 * _U), ("tiny", _R + 1.3888 * _U),
    ])
    def test_mlabgap_is_in_statas_units(self, gap, want):
        """A zero gap leaves the label at the marker's edge, a negative one
        moves it toward the point (twoway accepts mlabgap(-5): measured, the
        label crosses the marker), a fraction is kept, and a size keyword is
        read from Stata's gsize ladder."""
        a, b, saved, served = _labelled(mlabgap=gap)
        assert not [m for m in saved + served if "mlabgap" in m], saved
        for ls in (a, b):
            assert (ls.x_offset, ls.y_offset) == (
                pytest.approx(want, rel=1e-4), 0)

    @pytest.mark.parametrize("raw", ["13", "2.5", "03", "3.0", "-1", "abc"])
    def test_a_position_twoway_does_not_recognise_is_drawn_at_twelve(
            self, raw):
        """HC5-03: twoway notes each and draws the label at 12 o'clock."""
        a, b, saved, served = _labelled(mlabposition=raw)
        # Flipped (D80 batch 8): twoway's clockdir sentence, once
        # (note_class_truth.json values mlabposition|-1, 1.5, abc; types
        # mlabposition(13)|scatter), not dash's "is not a recognised".
        want = [f"dash: named style {raw} not found in class clockdir, "
                "default attributes used"]
        assert [m for m in saved if "clockdir" in m] == want, saved
        assert [m for m in served if "clockdir" in m] == want, served
        assert not [m for m in saved + served if "mlabposition" in m]
        for ls in (a, b):
            assert (ls.text_align, ls.text_baseline) == _ANCHOR[12]
            # WP-30 P1.12a (Evidence E5, twoway measured): 12 o'clock is
            # radius + default gap, 2.93334 + 2.66667 px, straight up.
            assert ls.x_offset == 0
            assert ls.y_offset == pytest.approx(_DEF)

    def test_every_label_of_a_two_ended_type_is_placed_alike(self):
        """rcapsym labels both ends, each with the same anchor."""
        plot = {"type": "rcapsym", "yvar1": "mpg", "yvar2": "price",
                "xvar": "weight",
                "options": {"mlabel": "make", "mlabposition": "9"}}
        r, doc, _, _ = _both(_spec([("g1", [plot], {})]), _payload(_auto()))
        for fig in _pair_figures(r, doc):
            sets = _labelsets(fig)
            assert len(sets) == 2
            for ls in sets:
                assert (ls.text_align, ls.text_baseline) == _ANCHOR[9]
                # WP-30 P1.12a (Evidence E5, twoway measured): 9 o'clock is
                # -(radius + default gap), -(2.93334 + 2.66667) px.
                assert ls.x_offset == pytest.approx(-_DEF)
                assert ls.y_offset == 0

    def test_an_immediate_label_takes_its_own_clock_position(self):
        """scatteri's per-point clock positions go through the same
        placement: 6 is anchored at the text's top centre."""
        plot = {"type": "scatteri", "values": [[20.0, 3000.0, "A", 6],
                                               [30.0, 4000.0, "B", 9]],
                "options": {}}
        r, doc, _, _ = _both(_spec([("g1", [plot], {})]), _payload(_auto()))
        for fig in _pair_figures(r, doc):
            got = sorted((ls.text_align, ls.text_baseline)
                         for ls in _labelsets(fig))
            assert got == sorted([_ANCHOR[6], _ANCHOR[9]]), got


class TestThePanelTitles(helpers_of(_src.TestThePanelTitles)):
    def test_an_unlabelled_value_is_written_as_stata_writes_it(self):
        r, doc, _, _ = _by("rep78")
        for panels in (_saved_panels(r), _served_panels(doc)):
            assert [t for _, _, t in panels] == ["3", "4", "5"], panels

    def test_the_helps_composite_example(self):
        r, doc, _, _ = _by("foreign rep78",
                           value_labels={"foreign": dict(_ORIGIN)},
                           label_names={"foreign": "origin"})
        want = ["Domestic, 3", "Domestic, 4", "Foreign, 3",
                "Foreign, 4", "Foreign, 5"]
        for panels in (_saved_panels(r), _served_panels(doc)):
            assert [t for _, _, t in panels] == want, panels

    def test_value_labels_are_used_whatever_the_display_format(self):
        """A %9.2f by() variable with a label on 3: twoway titles its
        panels 3 -> "Three", 4 -> "4"; the saved page drew "3.00"."""
        r, doc, _, _ = _by("rep78",
                           value_labels={"rep78": {"3": "Three"}},
                           label_names={"rep78": "rl"},
                           formats={"rep78": "%9.2f"})
        for panels in (_saved_panels(r), _served_panels(doc)):
            assert [t for _, _, t in panels] == ["Three", "4", "5"], panels

    def test_a_display_format_plays_no_part(self):
        """twoway: by(big) with %12.0fc is titled 1234567, not 1,234,567."""
        df = _auto()
        df["big"] = [1234567.0 + (i % 2) for i in range(len(df))]
        r, doc, _, _ = _by("big", df=df, formats={"big": "%12.0fc"})
        for panels in (_saved_panels(r), _served_panels(doc)):
            assert [t for _, _, t in panels] == ["1234567", "1234568"]

    def test_a_fraction_is_written_without_its_leading_zero(self):
        df = _auto()
        df["h"] = [(-0.25, 0.25, 0.75)[i % 3] for i in range(len(df))]
        r, doc, _, _ = _by("h", df=df)
        for panels in (_saved_panels(r), _served_panels(doc)):
            assert [t for _, _, t in panels] == ["-.25", ".25", ".75"]

    def test_a_string_is_its_own_title(self):
        df = _auto()
        df["s"] = ["alpha" if i % 2 else "beta" for i in range(len(df))]
        r, doc, _, _ = _by("s", df=df)
        for panels in (_saved_panels(r), _served_panels(doc)):
            assert [t for _, _, t in panels] == ["alpha", "beta"]

    def test_a_date_is_titled_alike_in_both_modes(self):
        df = _auto()
        df["d"] = [14610.0 + (i % 3) for i in range(len(df))]
        r, doc, _, _ = _by("d", df=df, formats={"d": "%td"})
        saved = [t for _, _, t in _saved_panels(r)]
        served = [t for _, _, t in _served_panels(doc)]
        # Flipped (WP-41 BY-16): 01jan2000 .. was wrong because twoway
        # writes the number (by_label_truth.json D01: 14610, 14611).
        assert saved == served == ["14610", "14611", "14612"], \
            (saved, served)

    def test_the_graphs_title_leads_each_panels(self):
        """Flipped (WP-30 P1.15a): "Cars — Domestic" was wrong because
        twoway keeps title() on every panel and draws the label as a row
        under it (probe p14)."""
        r, doc, _, _ = _by("foreign",
                           value_labels={"foreign": dict(_ORIGIN)},
                           label_names={"foreign": "origin"},
                           graph_opts={"title": "Cars"})
        saved = [f for _, _, f in by_grid(r._last_layout_root)[0]]
        served = _served_figures(doc)
        for figs in (saved, served):
            assert [f.title.text for f in figs] == ["Cars", "Cars"]
            assert [panel_label(f) for f in figs] == ["Domestic", "Foreign"]


class TestTheTotalAndMissingPanels(helpers_of(_src.TestTheTotalAndMissingPanels)):
    def test_total_without_missing_is_the_groups_together(self):
        r, doc, _, _ = _by("rep78, total")
        for got in self._counts(r, doc):
            assert got == {"3": 7, "4": 2, "5": 1, "Total": 10}, got

    def test_total_with_missing_is_every_observation(self):
        r, doc, _, _ = _by("rep78, missing total")
        for got in self._counts(r, doc):
            # Flipped (WP-30 P1.15a): twoway writes "(missing)".
            assert got == {"3": 7, "4": 2, "5": 1, "(missing)": 2,
                           "Total": 12}, got

    def test_the_total_panel_is_one_more_than_the_group_limit(self):
        """$dash_max_by_groups counts groups: with total, one panel more."""
        df = _auto()
        df["g"] = [float(i) for i in range(len(df))]
        r, doc, saved, served = _by("g, total", df=df,
                                    build={"limits": {"by_groups": 4}})
        # Flipped (WP-30 P1.15a): the panels are named by their label row.
        for titles in ([panel_label(f) for f in r.figures.values()],
                       [panel_label(f) for f in _served_figures(doc)]):
            assert sorted(titles) == sorted(["0", "1", "2", "3", "Total"])
        for notes in (saved, served):
            assert [m for m in notes if "has 12 groups, more than the 4"
                    in m], notes


class TestThePanelArrangement(helpers_of(_src.TestThePanelArrangement)):
    @pytest.mark.parametrize("build", [
        {"layout": "auto"}, {"layout": "auto", "tabs": "A: g1"},
        {"layout": "bs"},
    ], ids=["grid", "tab", "bs-cell"])
    @pytest.mark.parametrize("by,want", [
        ("g", [3, 2]), ("g, cols(2)", [2, 2, 1]), ("g, cols(1)", [1] * 5),
    ])
    def test_both_modes(self, monkeypatch, build, by, want):
        df = _auto()
        df["g"] = [float(i % 5) for i in range(len(df))]
        spec = _spec([("g1", [_scatter()], {"by": by})], build=build)
        rows, spy = self._spy(dr)
        monkeypatch.setattr(dr, "gridplot", spy)
        _, sp, dp = _write(spec, _payload(df))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.DashRenderer(sp, dp).render()
        assert want in rows, (build, by, rows)
        monkeypatch.undo()
        tag, sp, dp = _write(spec, _payload(df))
        ap = os.path.join(_TMP, f"app_arr_{tag}.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
            from adversarial_matrix_helpers import _load_app, _session
            with open(ap, encoding="utf-8") as fh:
                ns = _load_app(fh.read(), f"arr_{tag}")
            srows, sspy = self._spy(ns)
            ns["gridplot"] = sspy
            _session(ns)
        assert want in srows, (build, by, srows)


class TestTheSubOptionsDashDoesNotImplement(helpers_of(_src.TestTheSubOptionsDashDoesNotImplement)):
    def test_named_and_ignored(self):
        # Flipped (WP-31 D10b): shrink and overallshrink are drawn; the
        # bystyles econ and stata7 are the example.
        # Flipped (WP-41 BY-7): bgcolor() is taken in silence now;
        # spacers(ring(2)) is the sub-option still named, here and below.
        r, doc, saved, served = _by("foreign, style(econ) spacers(ring(2)) "
                                    "cols(2) total missing")
        # Flipped (WP-31 D10c): style(econ) is drawn as its options
        # (bystyle_truth.json), silently; spacers(ring(2)) is the sub-option
        # still ignored.
        # Flipped (WP-49 basic:PT-12): spacers(ring(2)) is taken in
        # silence too, as twoway draws the same picture with spacers() and prints nothing (noted_option_truth.json sub_probes), so no by() sub-option is named.
        want = []
        assert [m for m in saved if "sub-option" in m] == want, saved
        assert [m for m in served if "sub-option" in m] == want, served
        # cols(2), total and missing were honoured: two groups and the
        # Total panel, in two columns.
        for panels in (_saved_panels(r), _served_panels(doc)):
            assert [(row, col) for row, col, _ in panels] == [
                (0, 0), (0, 1), (1, 0)], panels

    def test_a_served_build_names_them_when_the_app_is_built(self):
        """`dash build, server' writes the app and returns: a note the app
        gives only when a session opens reaches the terminal it is run in,
        never the Stata log.  HC5-08 measured it missing from the log; the
        build names them now, once, and a session does not again."""
        # Flipped (WP-49 basic:PT-12, LT-25): spacers() is taken in
        # silence; style(foo)'s bygraphstyle note is the one the build
        # gives.
        spec = _spec([("g1", [_scatter()],
                       {"by": "foreign, style(foo)"})])
        tag, sp, dp = _write(spec, _payload(_auto()))
        ap = os.path.join(_TMP, f"app_sub_{tag}.py")
        with warnings.catch_warnings(record=True) as built:
            warnings.simplefilter("always")
            dr.ServerAppBuilder(sp, dp).build(ap)
        from adversarial_matrix_helpers import _load_app
        with open(ap, encoding="utf-8") as fh:
            ns = _load_app(fh.read(), f"sub_{tag}")
        with warnings.catch_warnings(record=True) as session:
            warnings.simplefilter("always")
            ns["make_document"](Document())
        # Flipped (WP-31 D10c): style(econ) is drawn as its options,
        # silently; spacers(ring(2)) is still ignored.
        for want in ("dash: named style foo not found in class "
                     "bygraphstyle, default attributes used",):
            assert [str(w.message) for w in built].count(want) == 1, \
                [str(w.message) for w in built]
            assert want not in [str(w.message) for w in session]


class TestTheSubOptionSplitterReadsStataQuotes(helpers_of(_src.TestTheSubOptionSplitterReadsStataQuotes)):
    def test_in_both_modes(self):
        """Flipped (WP-30 P1.15a): title(Bob's cars) was named as not
        implemented; twoway draws by()'s title once over the panels."""
        r, doc, saved, served = _by("foreign, title(Bob's cars) cols(1)")
        assert [m for m in saved if "sub-option" in m] == [], saved
        assert [m for m in served if "sub-option" in m] == [], served
        (served_root,) = [x for x in doc.roots
                          if any(isinstance(m, GridPlot)
                                 for m in x.references())]
        for root in (r._last_layout_root, served_root):
            assert chrome_texts(by_grid(root)[1]) == ["Bob's cars"]
        for panels in (_saved_panels(r), _served_panels(doc)):
            assert [(row, col) for row, col, _ in panels] == [(0, 0),
                                                              (1, 0)]


class TestAFacetedGraphInALinkGroup(helpers_of(_src.TestAFacetedGraphInALinkGroup)):
    @pytest.mark.parametrize("ptype", ["scatter", "connected", "dot"])
    def test_the_markers_follow_the_selection_in_both_modes(self, ptype):
        plot = {"type": ptype, "yvar": "mpg", "xvar": "weight",
                "options": {}}
        spec = _spec([("g1", [plot], {"by": "foreign"}),
                      ("g2", [{"type": "scatter", "yvar": "price",
                               "xvar": "weight", "options": {}}], {})],
                     build={"link": "g1 g2"})
        r, doc, _, _ = _both(spec, _payload(_auto()))
        saved = list(r.figures.values())
        served = _served_figures(doc)
        for figs in (saved, served):
            assert len(figs) == 3
            # dot's rows of dots draw from a source of their own, the
            # rows its marker draws (WP-31 B5b); the markers share one.
            markers = [rr for f in figs for rr in drawn_renderers(f)
                       if type(rr.glyph).__name__ == "Scatter"
                       and "dash_dots" not in (rr.tags or [])]
            assert len({id(rr.data_source) for rr in markers}) == 1, (
                "the panels and g2 draw two sources")
            # What is not selected is dimmed.  (The saved page dims to
            # dash's _NONSELECTION_ALPHA, 0.15; the served app leaves
            # Bokeh's own 0.1 -- a difference of degree, reported apart.)
            for rr in markers:
                assert rr.nonselection_glyph is not None
                assert rr.nonselection_glyph.fill_alpha <= \
                    dr._NONSELECTION_ALPHA
            for f in figs:
                assert any(isinstance(t, BoxSelectTool) for t in f.tools)
            panel_views = [rr.view for f in figs[:2] for rr in drawn_renderers(f)
                           if type(rr.glyph).__name__ == "Scatter"
                           and "dash_dots" not in (rr.tags or [])]
            # One marker renderer a panel, two panels (measured 24sep2026,
            # every type here, both modes): `panel_views and' passed a
            # panel that drew no markers at all.
            assert len(panel_views) == 2, [
                [type(rr.glyph).__name__ for rr in drawn_renderers(f)]
                for f in figs[:2]]
            assert panel_views and all(
                type(v.filter).__name__ in ("BooleanFilter", "IndexFilter")
                for v in panel_views), [type(v.filter).__name__
                                         for v in panel_views]

    @pytest.mark.parametrize("ptype", ["bar", "lfit", "rcap", "rscatter"])
    def test_a_layer_with_a_source_of_its_own_does_not(self, ptype):
        """What the help leaves out: in both modes these layers draw from a
        source of their own, which a selection on the group's does not
        reach."""
        if ptype in ("rcap", "rscatter"):
            plot = {"type": ptype, "yvar1": "mpg", "yvar2": "price",
                    "xvar": "weight", "options": {}}
        else:
            plot = {"type": ptype, "yvar": "mpg", "xvar": "weight",
                    "options": {}}
        spec = _spec([("g1", [plot], {"by": "foreign"}),
                      ("g2", [_scatter()], {})], build={"link": "g1 g2"})
        r, doc, _, _ = _both(spec, _payload(_auto()))
        for figs in (list(r.figures.values()), _served_figures(doc)):
            shared = [rr.data_source for rr in drawn_renderers(figs[-1])
                      if type(rr.glyph).__name__ == "Scatter"][0]
            layer = [rr for f in figs[:-1] for rr in drawn_renderers(f)
                     if not str(getattr(rr, "name", "") or "")
                     .startswith("__dash")]
            assert layer and all(rr.data_source is not shared
                                 for rr in layer), ptype


class TestEachEndOfARangeIsLabelledOnItsOwn(helpers_of(_src.TestEachEndOfARangeIsLabelledOnItsOwn)):
    @pytest.mark.parametrize("ptype", ["rcapsym", "rconnected", "rscatter"])
    def test_in_both_modes(self, ptype):
        df = _auto()
        df.loc[0, "price"] = np.nan          # AMC Concord: no high end
        df.loc[1, "mpg"] = np.nan            # AMC Pacer: no low end
        plot = {"type": ptype, "yvar1": "mpg", "yvar2": "price",
                "xvar": "weight", "options": {"mlabel": "make"}}
        r, doc, _, _ = _both(_spec([("g1", [plot], {})]), _payload(df))
        for fig in _pair_figures(r, doc):
            drawn = _drawn_labels(fig)
            assert len(drawn) == 2 * len(df) - 2, (ptype, len(drawn))
            assert [d for d in drawn if d[2] == "AMC Concord"] == [
                (2930.0, 22.0, "AMC Concord")], ptype
            assert [d for d in drawn if d[2] == "AMC Pacer"] == [
                (3350.0, 4749.0, "AMC Pacer")], ptype
            pts = _marker_points(fig)
            assert (2930.0, 22.0) in pts and (3350.0, 4749.0) in pts, ptype

    @pytest.mark.parametrize("ptype", ["rarea", "rbar", "rspike", "rcap",
                                       "rline"])
    def test_the_other_range_types_draw_alike_in_both_modes(self, ptype):
        """The rows a served range layer keeps are the saved page's: an
        observation with one end missing draws nothing a range needs two
        ends for, in either mode, and nothing is lost that was drawn."""
        df = _auto()
        df.loc[0, "price"] = np.nan
        df.loc[1, "mpg"] = np.nan
        plot = {"type": ptype, "yvar1": "mpg", "yvar2": "price",
                "xvar": "weight", "options": {}}
        r, doc, saved, served = _both(_spec([("g1", [plot], {})]),
                                      _payload(df))
        assert saved == served, (saved, served)
        a, b = _pair_figures(r, doc)

        def rows(fig):
            out = []
            for rr in drawn_renderers(fig):
                d = rr.data_source.data
                out.append((type(rr.glyph).__name__,
                            len(next(iter(d.values()))) if d else 0))
            return out
        assert rows(a) == rows(b), (rows(a), rows(b))


class TestAPairedCoordinateObservationWithAMissingPoint(helpers_of(_src.TestAPairedCoordinateObservationWithAMissingPoint)):
    @pytest.mark.parametrize("ptype", ["pcscatter", "pccapsym", "pcarrow",
                                       "pcbarrow"])
    def test_in_both_modes(self, ptype):
        df = _auto()
        df["w2"] = df["weight"] + 100.0
        df.loc[0, "price"] = np.nan          # AMC Concord: no second point
        plot = {"type": ptype, "y1var": "mpg", "x1var": "weight",
                "y2var": "price", "x2var": "w2",
                "options": {"mlabel": "make"}}
        r, doc, _, _ = _both(_spec([("g1", [plot], {})]), _payload(df))
        for fig in _pair_figures(r, doc):
            drawn = _drawn_labels(fig)
            if ptype in ("pcscatter", "pccapsym"):
                # Flipped (WP-47 basic:PT-15): "not drawn at all" was wrong
                # because twoway marks and labels the first point of a row
                # missing only its second (marker_fidelity_truth.json H01,
                # H02); its line and second marker are not drawn.
                assert len(drawn) == len(df), (ptype, len(drawn))
                assert "AMC Concord" in [d[2] for d in drawn], ptype
                assert (2930.0, 22.0) in _marker_points(fig), ptype
                ends = _drawn_ends(fig)
                assert set(ends) == self._DRAWS[ptype], (ptype, sorted(ends))
                for kind, pts in ends.items():
                    want = 2 * len(df) - 1 if kind == "Scatter" \
                        else 2 * (len(df) - 1)
                    assert len(pts) == want, (ptype, kind, len(pts))
                continue
            assert len(drawn) == len(df) - 1, (ptype, len(drawn))
            assert "AMC Concord" not in [d[2] for d in drawn], ptype
            assert (2930.0, 22.0) not in _marker_points(fig), ptype
            # The check above reads markers, and pcarrow and pcbarrow draw
            # none, so for them it held over an empty set and the AMC's
            # segment and arrow were never looked at.  Every end each glyph
            # draws is read instead: the kinds each type draws (measured
            # 24sep2026), the other eleven cars' ends -- both ends of each,
            # and the second car's first point as the control that the
            # reading sees that glyph -- and never the AMC's first point.
            ends = _drawn_ends(fig)
            assert set(ends) == self._DRAWS[ptype], (ptype, sorted(ends))
            for kind, pts in ends.items():
                assert (3350.0, 17.0) in pts, (ptype, kind)
                assert (2930.0, 22.0) not in pts, (ptype, kind)
                assert len(pts) == 2 * (len(df) - 1), (ptype, kind, len(pts))


class TestADateVariablesLabels(helpers_of(_src.TestADateVariablesLabels)):
    def test_are_its_dates_in_both_modes(self):
        a, b, _, _ = _dated(mlabel="d")
        assert _texts(a) == _texts(b), (_texts(a), _texts(b))
        # GAPS2 E3/G6, WP-28 S12: Stata's %td text (was "03 Jan 2000").
        assert _texts(a)[:3] == ["03jan2000", "04jan2000", "05jan2000"]

    def test_a_value_label_on_it_is_read_as_twoway_reads_it(self):
        """Flipped (WP-47 basic:PT-15): "a value label on it is not read"
        was wrong because twoway labels a labelled date with its label and
        any other date with its number (marker_fidelity_truth.json L01)."""
        a, b, _, _ = _dated(labelled=True, mlabel="d")
        assert _texts(a) == _texts(b)
        assert _texts(a)[:3] == ["LABELLED", "14613", "14614"]

    def test_mlabformat_is_named_and_the_dates_kept_in_both_modes(self):
        a, b, saved, served = _dated(mlabel="d", mlabformat="%9.2f")
        want = ["dash: mlabformat(%9.2f) is not applied to the date "
                "variable d; its labels are drawn as dates."]
        assert [m for m in saved if "mlabformat" in m] == want, saved
        assert [m for m in served if "mlabformat" in m] == want, served
        assert _texts(a) == _texts(b)
        # GAPS2 E3/G6, WP-28 S12: Stata's %td text (was "03 Jan 2000").
        assert _texts(b)[0] == "03jan2000"

    def test_a_missing_date_is_a_dot_in_both_modes(self):
        df = _auto()
        df["d"] = [np.nan if i == 1 else 14612.0 + i
                   for i in range(len(df))]
        r, doc, _, _ = _both(
            _spec([("g1", [_scatter(mlabel="d")], {})],
                  build={"formats": {"d": "%td"}}),
            _payload(df))
        a, b = _pair_figures(r, doc)
        for ls in (_one_labelset(a), _one_labelset(b)):
            assert _texts(ls)[1] == ".", _texts(ls)


class TestTheOtherLabelOptions(helpers_of(_src.TestTheOtherLabelOptions)):
    def test_mlabsize_takes_a_keyword_or_a_number(self):
        # WP-30 P1.12a (Evidence E5, twoway measured): label sizes are
        # CSS points from Stata's gsize ladder: small 2.777 units = 7.998pt
        # (8pt), large 4.8611 units = 14pt, 12 units = 12 x 2.88 = 34.56pt.
        for raw, pt in (("small", "8pt"), ("large", "14pt"),
                        ("12", "34.56pt")):
            a, b, saved, served = _labelled(mlabsize=raw)
            assert not [m for m in saved + served if "mlabsize" in m]
            for ls in (a, b):
                assert ls.text_font_size == pt, (raw, ls)

    def test_mlabcolor_colours_the_text(self):
        a, b, _, _ = _labelled(mlabcolor="navy")
        for ls in (a, b):
            assert str(ls.text_color).lower() == \
                dr.OptionTranslator.translate_mcolor("navy").lower()

    def test_mlabformat_of_the_helps_example(self):
        """mlabformat(%9.1fc) labels 4099 as 4,099.0 (twoway, HC5)."""
        a, b, _, _ = _labelled(mlabel="price", mlabformat="%9.1fc")
        for ls in (a, b):
            assert _texts(ls)[0] == "4,099.0"


class TestTheSizeTheNoteGives(helpers_of(_src.TestTheSizeTheNoteGives)):
    def test_a_served_app_takes_up_to_about_twice_that(self):
        per = (self._served_size(40_000, 2) - self._served_size(20_000, 2)) \
            / (2 * 20_000)
        assert dr._HTML_BYTES_PER_CELL < per <= 2.2 * dr._HTML_BYTES_PER_CELL, \
            per


class TestServingBlocksUntilInterrupted(helpers_of(_src.TestServingBlocksUntilInterrupted)):
    def test_the_launch_waits_and_ctrl_c_stops_it(self, tmp_path):
        import signal
        import subprocess
        import time
        import urllib.request

        _, sp, dp = _write(_spec([("g1", [_scatter()], {})]),
                           _payload(_auto()))
        app = str(tmp_path / "served_app.py")
        port = _free_port()
        health = f"http://127.0.0.1:{port}/health"
        log = open(tmp_path / "launch.log", "w")
        proc = subprocess.Popen(
            [sys.executable, os.path.join(_HERE, "..", "dash_render.py"),
             "--spec", sp, "--data", dp, "--output", app, "--mode", "server",
             "--launch", "--port", str(port), "--no-browser"],
            stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            up = False
            deadline = time.monotonic() + 120
            while time.monotonic() < deadline and proc.poll() is None:
                try:
                    with urllib.request.urlopen(health, timeout=2) as resp:
                        up = resp.status == 200
                except OSError:
                    time.sleep(0.5)
                    continue
                if up:
                    break
            assert up, (tmp_path / "launch.log").read_text()[-2000:]
            time.sleep(1.0)
            assert proc.poll() is None, (
                "the launch returned while its server was running")
            os.killpg(proc.pid, signal.SIGINT)
            proc.wait(timeout=60)
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            log.close()
        with pytest.raises(OSError):
            urllib.request.urlopen(health, timeout=2)


class TestAdversarialLabelPlacement(helpers_of(_src.TestAdversarialLabelPlacement)):
    # ---- bypass: a spelling that is not twoway's --------------------------
    @pytest.mark.parametrize("raw", ["\u0663", "\uff13", "+3", "3.", "0x3",
                                     "3\n9", "3 9", "1_2"])
    def test_a_position_in_another_spelling_is_not_a_position(self, raw):
        """Arabic-Indic and full-width digits, a sign, a trailing point, hex,
        two numbers: none is one of the thirteen names twoway takes, so each
        is named and drawn at 12, as twoway draws what it does not know."""
        a, b, saved, served = _labelled(mlabposition=raw)
        # Flipped (D80 batch 8): twoway's clockdir sentence, once.
        # Flipped (suite fix, 21nov2026): a value with a blank or a line
        # break reaching the renderer is a quoted element (dash.ado hands
        # a bare mlabposition(3 9)'s one y "3", drawn at 3 in silence as
        # twoway draws it), which twoway names whole, once, and draws at
        # 12 (note_value_truth.json labels mlabposition|quoted-3-9 and
        # quoted-3-newline-9: one note, the SVG of mlabposition|12;
        # bare-3-9: silent, the SVG of mlabposition|3).
        for notes in (saved, served):
            hits = [m for m in notes if "class clockdir" in m]
            assert len(hits) == 1, notes
            assert not [m for m in notes if "mlabposition(" in m], notes
        for ls in (a, b):
            assert (ls.text_align, ls.text_baseline) == _ANCHOR[12]

    @pytest.mark.parametrize("raw", ["\u0665", "1_000", "0x10", "infinity",
                                     "5e", "--5", "5,0"])
    def test_a_gap_in_another_spelling_is_not_a_gap(self, raw):
        """float() reads other scripts' digits, underscores and "infinity";
        Stata reads none of them.  Each is named and drawn at medium."""
        a, b, saved, served = _labelled(mlabgap=raw)
        # Flipped (WP-49 LT-25): "dash: mlabgap(...) is not a recognised
        # size; using medium." was dash's words; twoway prints its own class note there (noted_option_truth.json lt25 mlabgap_abc), with no dash: once printed.
        for notes in (saved, served):
            assert [m for m in notes if m == f"dash: named style {raw} not "
                    "found in class gsize, default attributes used"], notes
        for ls in (a, b):
            # WP-30 P1.12a (Evidence E5, twoway measured; P1.12.2): an
            # unknown gap draws medium, gsize 3.8194 units = 14.667 px,
            # beyond the radius 2.93334 px.
            assert ls.x_offset == pytest.approx(_R + 3.8194 * _U, rel=1e-4)
            assert ls.y_offset == 0

    # ---- exhaustion: a megabyte value is judged at once ---------------------
    def test_a_megabyte_value_is_judged_at_once(self):
        import time
        huge = "9" * 10 ** 6
        t0 = time.monotonic()
        with pytest.raises(ValueError):
            dr.GlyphMapper._mlabel_gap_px(huge)
        assert huge not in dr.GlyphMapper._MLABEL_CLOCK_NAMES
        _a, _b, saved, served = _labelled(mlabposition=huge, mlabgap=huge)
        assert time.monotonic() - t0 < 30
        for notes in (saved, served):
            assert notes and max(len(m) for m in notes) < 300, notes
