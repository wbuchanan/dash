"""The served application's tests of test_server_facets.py.

Split from test_server_facets.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_server_facets.py.
"""
import pytest  # noqa: F401

import test_server_facets as _src
from split_helpers import helpers_of
from test_server_facets import (  # noqa: F401
    ALL_TYPES, _DF, _SERVED_TYPES, _built_warnings, _by_note,
    _served_once, _standalone_once, _write, app_source, by_grid,
    by_spec, chrome_texts, dr, make_spec, panel_label, panel_profile,
    plot_for, profiles_srv, profiles_std, served, standalone, warnings)

#: The groups its twin's tests run in (conftest reads this name).
xdist_group_of = _src.xdist_group_of


pytestmark = pytest.mark.batch


class TestEveryTypeFacetsTheSameWayInBothModes(helpers_of(_src.TestEveryTypeFacetsTheSameWayInBothModes)):
    @pytest.mark.parametrize("ptype", [t for t in ALL_TYPES
                                       if t in _SERVED_TYPES])
    def test_the_panels_agree(self, ptype):
        spec = by_spec(ptype)
        figs, _ = _standalone_once(spec)
        std = [panel_profile(figs[k]) for k in figs]
        srv = [panel_profile(f) for f in _served_once(spec)[0]]
        assert std == srv, (
            "%s under by(foreign): saved panels\n  %s\nserved panels\n  %s"
            % (ptype, std, srv)
        )

    def test_the_no_glyph_mapper_needle_is_live(self, tmp_path):
        """Positive control for the absence check above: an unknown plot
        type must actually emit "no glyph mapper", or that check could never
        fire (measured 24sep2026 -- the phrase is dash_render.py's own)."""
        spec = by_spec("scatter")
        spec["graphs"][0]["plots"][0]["type"] = "notaplottype"
        _, _, warns = served(tmp_path, spec)
        assert [w for w in warns if "no glyph mapper" in w], warns

    @pytest.mark.parametrize("ptype", ["scatter", "lfitci", "rarea", "pci",
                                       "function", "histogram", "pcspike",
                                       "rscatter"])
    def test_the_total_panel_agrees_too(self, tmp_path, ptype):
        spec = by_spec(ptype, by="foreign, total")
        std = profiles_std(tmp_path, spec)
        srv = profiles_srv(tmp_path, spec)
        assert std == srv, "%s: saved %s, served %s" % (ptype, std, srv)
        # by(foreign, total) draws three panels -- the two levels then the
        # pooled Total.  Checking only that the LAST title is "Total" passed
        # a run that dropped a level panel; pin the whole sequence.
        assert [p["title"] for p in srv] == ["Domestic", "Foreign", "Total"], (
            [p["title"] for p in srv])

    def test_two_by_variables_agree(self, tmp_path):
        spec = by_spec("scatter", by="foreign rep")
        assert profiles_std(tmp_path, spec) == profiles_srv(tmp_path, spec)

    def test_the_missing_panel_agrees(self, tmp_path):
        df = _DF.copy()
        df.loc[9, "foreign"] = float("nan")
        spec = by_spec("scatter", by="foreign, missing")
        std = profiles_std(tmp_path, spec, df)
        srv = profiles_srv(tmp_path, spec, df)
        assert std == srv
        # Flipped (WP-30 P1.15a): "Missing" was wrong; twoway writes
        # "(missing)".
        assert [p["title"] for p in srv] == ["Domestic", "Foreign",
                                             "(missing)"]

    def test_a_layered_graph_agrees(self, tmp_path):
        spec = make_spec([plot_for("scatter"), plot_for("lfit")], None,
                         {"by": "foreign"})
        assert profiles_std(tmp_path, spec) == profiles_srv(tmp_path, spec)

    def test_marker_labels_and_hover_reach_every_panel(self, tmp_path):
        spec = make_spec([plot_for("scatter", {"mlabel": "rep"})], None,
                         {"by": "foreign", "hover": "price"})
        std = profiles_std(tmp_path, spec)
        srv = profiles_srv(tmp_path, spec)
        assert std == srv
        for p in srv:
            # A numeric label is drawn from the column derived beside the
            # variable's (test_marker_label_parity.py): "." for a missing
            # value, and a column a served filter's redraw keeps.
            # G1 (WP-28): the marker-label column is named under the
            # __dash prefix.
            assert p["labels"] == [dr._DASH_MLABEL_PREFIX + "rep"], p
            assert any("price" in h for h in p["hover"]), p

    def test_a_linked_faceted_graph_agrees(self, tmp_path):
        spec = make_spec([plot_for("scatter")], {"link": "_all",
                                                 "registry": "g1 g2"},
                         {"by": "foreign"})
        spec["graphs"].append({
            "name": "g2", "graph_options": {"name": "g2"}, "options": {},
            "plots": [{"type": "scatter", "yvar": "price", "xvar": "weight",
                       "options": {}}]})
        std = profiles_std(tmp_path, spec)
        srv = profiles_srv(tmp_path, spec)
        assert std == srv, "saved %s\nserved %s" % (std, srv)

    def test_a_by_variable_that_does_not_exist_leaves_one_figure(
            self, tmp_path):
        spec = by_spec("scatter", by="nosuchvar")
        assert len(profiles_srv(tmp_path, spec)) == \
               len(profiles_std(tmp_path, spec)) == 1

    # Parametrized over both formats: written in test_server_facets.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_panel_draws = _src.TestEveryTypeFacetsTheSameWayInBothModes.test_every_panel_draws


class TestAFacetedGraphHonoursItsQualifier(helpers_of(_src.TestAFacetedGraphHonoursItsQualifier)):
    def test_both_modes_facet_the_same_rows(self, tmp_path):
        spec = by_spec("scatter")
        spec["graphs"][0]["if_expr"] = "price > 4500"
        assert profiles_std(tmp_path, spec) == profiles_srv(tmp_path, spec)

    def test_an_in_range_is_applied_before_grouping(self, tmp_path):
        spec = by_spec("scatter")
        spec["graphs"][0]["in_expr"] = "1/4"
        std = profiles_std(tmp_path, spec)
        assert self._rows(std) == [2, 2]
        assert std == profiles_srv(tmp_path, spec)

    def test_the_total_panel_is_the_qualified_total(self, tmp_path):
        spec = by_spec("scatter", by="foreign, total")
        spec["graphs"][0]["if_expr"] = "price > 4500"
        std = profiles_std(tmp_path, spec)
        assert self._rows(std) == [2, 4, 6]
        assert std == profiles_srv(tmp_path, spec)

    def test_a_linked_faceted_graph_honours_it_too(self, tmp_path):
        spec = make_spec([plot_for("scatter")], {"link": "_all",
                                                 "registry": "g1"},
                         {"by": "foreign"})
        spec["graphs"][0]["if_expr"] = "price > 4500"
        std = profiles_std(tmp_path, spec)
        assert self._rows(std) == [2, 4]
        assert std == profiles_srv(tmp_path, spec)


class TestAServedComputedLayerRecomputesWhenAFilterMoves(helpers_of(_src.TestAServedComputedLayerRecomputesWhenAFilterMoves)):
    @pytest.mark.parametrize("ptype", ["lfit", "qfit", "lfitci", "qfitci",
                                       "lowess", "lpoly", "lpolyci", "fpfit",
                                       "fpfitci", "mspline", "mband",
                                       "kdensity", "histogram", "rscatter",
                                       "pcscatter", "line", "area"])
    def test_the_layer_equals_a_saved_one_on_the_filtered_rows(
            self, tmp_path, ptype):
        plots = [plot_for(ptype)]
        if ptype not in ("histogram", "kdensity", "rscatter", "pcscatter"):
            plots = [plot_for("scatter")] + plots
        served_now, _ = self._served_after_filter(tmp_path, plots)
        want = self._saved_on_filtered_rows(tmp_path, plots)
        # This skipped when lowess (statsmodels) or mspline (scipy) came
        # out empty for want of an optional package.  Since WP-18 neither
        # layer needs one, so an empty served layer is a failure here.
        assert any(v for v in served_now.values()), (
            "%s drew nothing to compare after the filter" % ptype)
        assert served_now == want, (
            "%s after filtering to foreign==1:\n  served %s\n  saved  %s"
            % (ptype, served_now, want)
        )

    def test_a_faceted_curve_is_recomputed_per_panel(self, tmp_path):
        """Facets ride the same registration; every panel's fit must move.

        qfit, not lfit: the foreign cars leave rep 3 and rep 5 one car
        each, and a fresh render of those rows leaves out lfit's panel of
        one, as twoway does (_dash_by_panel_dropped, BUGS.md S3 batch),
        where a filter move keeps the panels the build drew.  qfit draws a
        panel of one with regress's note, so every panel is compared."""
        plots = [plot_for("scatter"), plot_for("qfit")]
        served_now, _ = self._served_after_filter(tmp_path, plots, by="rep")
        want = self._saved_on_filtered_rows(tmp_path, plots, by="rep")
        assert served_now == want, (
            "served %s\nsaved  %s" % (served_now, want))

    def test_a_histogram_is_rebinned(self, tmp_path):
        """Stated on its own: the bars move when the rows do."""
        plots = [plot_for("histogram")]
        spec = make_spec(plots, {"filter": "foreign, type(dropdown)"})
        figs, doc, _ = served(tmp_path, spec)
        before = self._derived(figs)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self._fire(doc, "1.0")
        after = self._derived(figs)
        assert after != before, "the served histogram kept its bars: %s" % before
        assert after == self._saved_on_filtered_rows(tmp_path, plots)

    def test_a_qualified_layer_stays_qualified_after_a_filter_move(
            self, tmp_path):
        """The redraw applies the graph's if() and the layer's own."""
        plots = [plot_for("scatter"), plot_for("lfit", if_expr="price > 4500")]
        served_now, _ = self._served_after_filter(tmp_path, plots)
        go = None
        spec = make_spec(plots, None, go)
        figs, _ = standalone(tmp_path, spec, _DF[_DF["foreign"] == 1.0])
        assert served_now == self._derived(figs.values())


class TestAnUnimplementedBySuboptionIsNamed(helpers_of(_src.TestAnUnimplementedBySuboptionIsNamed)):
    def test_the_served_app_warns_the_same_way(self, tmp_path):
        """Named when the app is BUILT, where `dash build, server' shows it
        in the Stata log, and not again when a session opens (WP-23: the
        note came only from a session, whose output the Stata user never
        sees -- test_help_claims_5.cscript HC5-08)."""
        # Flipped (WP-30 P1.15b): rows(2) compact are drawn now.  Flipped
        # (WP-31 D10): subtitleformat() is drawn; overallshrink is not.
        # Flipped (WP-31 D10b): shrink is drawn; the bystyles are not.
        # Flipped (WP-41 BY-7): bgcolor() is taken in silence now;
        # spacers(ring(2)) is still ignored.
        spec = by_spec("scatter", by="foreign, style(econ) spacers(ring(2))")
        tag, sp, dp = _write(tmp_path, spec, _DF)
        with warnings.catch_warnings(record=True) as built:
            warnings.simplefilter("always")
            dr.ServerAppBuilder(sp, dp).build(str(tmp_path / f"b_{tag}.py"))
        # Flipped (WP-31 D10c): style(econ) is drawn as its options and
        # named in its own line (its label margin); spacers(ring(2)) is still
        # ignored -- each once, at build time.
        # Flipped again (WP-31 D10c follow-up): econ's label margin is
        # drawn too, so style(econ) is silent.
        msgs = [str(w.message) for w in built if "by()" in str(w.message)]
        assert len([m for m in msgs if "style(econ)" in m]) == 0, msgs
        # Flipped (WP-49 basic:PT-12): spacers(ring(2)) is taken in silence
        # (twoway draws the same picture with spacers() and prints nothing (noted_option_truth.json sub_probes by(foreign, spacers(ring(2))))), so it is not named at build time either; style(foo), whose
        # twoway note is the bygraphstyle one (lt25 by_style_foo), is named
        # once at build and not again in a session.
        assert len([m for m in msgs if "spacers(ring(2))" in m]) == 0, msgs
        _, _, warns = served(tmp_path, spec)
        assert not [w for w in warns if "by()" in w and "econ" in w], warns
        spec2 = by_spec("scatter", by="foreign, style(foo)")
        tag2, sp2, dp2 = _write(tmp_path, spec2, _DF)
        with warnings.catch_warnings(record=True) as built2:
            warnings.simplefilter("always")
            dr.ServerAppBuilder(sp2, dp2).build(str(tmp_path / f"b2_{tag2}.py"))
        foo = ("dash: named style foo not found in class bygraphstyle, "
               "default attributes used")
        assert [str(w.message) for w in built2].count(foo) == 1, \
            [str(w.message) for w in built2]

    def test_an_unsafe_by_string_still_facets_nothing(self, tmp_path):
        spec = by_spec("scatter", by='__import__("os")')
        assert len(profiles_srv(tmp_path, spec)) == \
               len(profiles_std(tmp_path, spec)) == 1


class TestAByTextHoldingMacroCharactersFacets(helpers_of(_src.TestAByTextHoldingMacroCharactersFacets)):
    @pytest.mark.parametrize("by_raw", [
        "foreign, title(`\"'90s bc\"')",
        'foreign, title("Cost in $US")',
        'foreign, title("a\\b c")',
        "foreign, note(\"tick `x\")",
        "foreign, title(`\"a `\"b\"' c\"')",
        'foreign, title("x; y") subtitle("__import__ eval exec open")',
    ], ids=["compound-quote", "dollar", "backslash", "backtick",
            "nested-compound", "semicolon-and-python-words"])
    def test_both_modes_draw_the_two_panels(self, tmp_path, by_raw):
        spec = by_spec("scatter", by=by_raw)
        figs, msgs = standalone(tmp_path, spec)
        srv = profiles_srv(tmp_path, spec)
        assert len(figs) == len(srv) == 2, (len(figs), len(srv))
        assert sorted(p["title"] for p in srv) == \
               sorted(panel_label(f) for f in figs.values()) == \
               ["Domestic", "Foreign"]
        assert not _by_note(msgs), msgs
        assert not [m for m in msgs if "by() sub-option" in m], msgs
        # The text is drawn in the chrome cells, as the user typed it.
        want = sorted(dr._dash_textbox(v, k)[0] for k, v in
                      dr._dash_by_text_options(by_raw).items() if v)
        cells = next(f for f in figs.values()
                     if getattr(f, "_dash_by_chrome", None))._dash_by_chrome
        got = sum((chrome_texts(c) for c in cells.values() if c), [])
        assert all(w in got for w in want), (want, got)

    @pytest.mark.parametrize("by_raw", [
        '__import__("os")',
        "foreign; import os",
        "for$eign",
        "foreign`x'",
        "foreign\\x",
        "eval(foreign)",
        'foreign "x"',
        "foreign-rep, title(x)",
    ])
    def test_a_variable_list_that_is_not_names_is_refused_with_a_note(
            self, tmp_path, by_raw):
        """What is refused is said, in both modes -- saved at render, served
        when the app is built -- and draws one panel, never a wrong one."""
        spec = by_spec("scatter", by=by_raw)
        figs, msgs = standalone(tmp_path, spec)
        assert len(figs) == 1
        assert len(_by_note(msgs)) == 1, msgs
        assert len(profiles_srv(tmp_path, spec)) == 1
        assert len(_by_note(_built_warnings(tmp_path, spec))) == 1
        # The note does not echo the refused text.
        assert by_raw not in _by_note(msgs)[0]


class TestAByTextAdversarial(helpers_of(_src.TestAByTextAdversarial)):
    def test_markup_and_code_in_a_title_run_nowhere(self, tmp_path):
        sentinel = tmp_path / "executed"
        payload = ("</script><script>alert(1)</script> <img src=x "
                   "onerror=alert(1)> __import__('os').system('touch %s'); "
                   "`=2+2' $HOME \\n" % sentinel)
        spec = by_spec("scatter", by='foreign, title(`"%s"\')' % payload)
        _, sp, dp = _write(tmp_path, spec, _DF)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = dr.DashRenderer(sp, dp)
            page = r.render()
        assert len(r.figures) == 2
        assert len(profiles_srv(tmp_path, spec)) == 2
        assert "<script>alert" not in page and "<img src=x" not in page
        assert not sentinel.exists()


class TestTheGeneratedAppHasOneDispatch(helpers_of(_src.TestTheGeneratedAppHasOneDispatch)):
    def test_no_facet_chain_remains(self, tmp_path):
        src = app_source(tmp_path, by_spec("scatter"))
        # Positive control: the app must carry the ONE shared dispatch that
        # replaced the hand-written facet branches, or the absence of the
        # old markers proves only that the app is empty.
        assert "_dash_figure_for(" in src
        assert src.count("for pi, plot in enumerate(plots):") == 1
        for marker in ("_fac_fig.scatter(", "_tot_fig.scatter(",
                       "size=6, color=color", "width=0.8, color=color",
                       "legend_label=f'lfit", "_fac_gdf", "_tot_src"):
            assert marker not in src, (
                "the generated app still carries a hand-written facet "
                "branch: %r" % marker)

    def test_the_plot_loop_is_written_once(self, tmp_path):
        """A structural guard over the app's text, deliberately: ONE plot
        loop, through _dash_figure_for, for a graph and each of its panels.
        A second, equal loop draws the same panels, so no drawing shows it
        until the two drift; the drawing is this module's other classes."""
        src = app_source(tmp_path, by_spec("scatter"))
        assert src.count("for pi, plot in enumerate(plots):") == 1, (
            "more than one plot loop in the generated app")
        assert "_dash_figure_for(" in src

    def test_the_facet_panels_use_the_parsed_column_count(self, tmp_path):
        """``by(foreign, cols(1))`` -- documented, and inert in server mode:
        the grid read a ``by_cols`` graph option nothing writes and never
        the ``cols()`` it had just parsed."""
        from bokeh.models import GridPlot
        spec = by_spec("scatter", by="foreign, cols(1)")
        _, doc, _ = served(tmp_path, spec)
        # Flipped (WP-30 P1.15a): the sub-grid holds the overall text's
        # chrome cells beside its panels; the panels are read through
        # by_panel_probe.by_grid.
        (root,) = [x for x in doc.roots
                   if any(isinstance(m, GridPlot) for m in x.references())]
        panels = by_grid(root)[0]
        assert panels, "no facet sub-grid found"
        cols = max(c for _, c, _ in panels) + 1
        assert cols == 1, "cols(1) gave a %d-column facet grid" % cols
