"""The served application's tests of test_server_layer_defects.py.

Split from test_server_layer_defects.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_server_layer_defects.py.
"""
import pytest  # noqa: F401

import test_server_layer_defects as _src
from split_helpers import helpers_of
from server_layer_defects_helpers import (
    ALL_TYPES,
    _DF,
    _PC,
    _SEQ,
    _figures_of,
    _walk,
    drawn_rows,
    make_spec,
    plot_for,
    served,
    standalone)
from test_server_layer_defects import (
    Document,
    _builder_source,
    _kpi_value_in,
    _served_once,
    _standalone_once,
    dr,
    glyph_names,
    json,
    kpi_text_served,
    kpi_text_standalone,
    label_texts,
    legends,
    load_app,
    make_data_json,
    pd,
    tooltips,
    warnings)

#: The groups its twin's tests run in (conftest reads this name).
xdist_group_of = _src.xdist_group_of


pytestmark = pytest.mark.batch


class TestTheUnificationKeepsD2Closed(helpers_of(_src.TestTheUnificationKeepsD2Closed)):
    def test_pci_draws_the_same_segments(self, tmp_path):
        spec = make_spec([plot_for("pci")])
        assert glyph_names(standalone(tmp_path, spec)[0]) == \
               glyph_names(served(tmp_path, spec)[0]) == ["Segment"]

    def test_fpfitci_draws_its_band_in_both_modes(self, tmp_path):
        spec = make_spec([plot_for("fpfitci")])
        std = glyph_names(standalone(tmp_path, spec)[0])
        srv = glyph_names(served(tmp_path, spec)[0])
        assert std == srv
        assert "VArea" in srv, (
            "the served fpfitci drew no confidence band: %r" % srv)

    @pytest.mark.parametrize("ptype", sorted(_PC))
    @pytest.mark.parametrize("repeat", ["y", "x", "none"])
    def test_a_pc_plot_with_a_repeated_variable_agrees(self, tmp_path,
                                                       ptype, repeat):
        p = plot_for(ptype)
        if repeat == "y":
            p["y2var"] = p["y1var"]
        elif repeat == "x":
            p["x2var"] = p["x1var"]
        spec = make_spec([p])
        std = glyph_names(standalone(tmp_path, spec)[0])
        srv = glyph_names(served(tmp_path, spec)[0])
        assert std == srv and srv, (
            "%s with a repeated %s variable: standalone %r, served %r"
            % (ptype, repeat, std, srv)
        )


class TestMlabelIsDrawnExactlyAsTheSavedDashboardDrawsIt(helpers_of(_src.TestMlabelIsDrawnExactlyAsTheSavedDashboardDrawsIt)):
    @pytest.mark.parametrize("ptype", ALL_TYPES)
    def test_the_same_labels_in_both_modes(self, tmp_path, ptype):
        spec = make_spec([plot_for(ptype, {"mlabel": "foreign"})])
        std = label_texts(standalone(tmp_path, spec)[0])
        srv = label_texts(served(tmp_path, spec)[0])
        assert std == srv, (
            "%s with mlabel(foreign): saved dashboard draws %r, served "
            "dashboard draws %r" % (ptype, std, srv)
        )

    # line, tsline and spike were listed here too; twoway draws no marker
    # label on them (measured 23sep2026; test_marker_label_parity.py), so
    # they now draw none in either mode, which the parity test above holds.
    @pytest.mark.parametrize("ptype", ["connected", "dot", "dropline",
                                       "scatter", "bar", "pccapsym",
                                       "pcscatter", "pcarrow", "pcbarrow"])
    def test_a_labelled_layer_is_labelled_once(self, tmp_path, ptype):
        """The specific shape of the defect: one layer, two LabelSets.

        Counted as LabelSets rather than by the column they draw: rscatter
        and pcscatter keep their labels under a column of their own."""
        spec = make_spec([plot_for(ptype, {"mlabel": "foreign"})])
        srv = label_texts(served(tmp_path, spec)[0])
        assert len(srv) == 1, (
            "%s drew %d marker-label sets for one layer" % (ptype, len(srv))
        )

    def test_the_generated_app_has_no_second_mlabel_implementation(self):
        """Source guard: the block is gone, not merely unreachable."""
        src = _builder_source()
        assert "Common mlabel block" not in src, (
            "the generated app still carries its own mlabel implementation; "
            "GlyphMapper is the only one that may draw marker labels"
        )


class TestALayerThatDrewNothingSaysSoInBothModes(helpers_of(_src.TestALayerThatDrewNothingSaysSoInBothModes)):
    def test_a_rejected_function_expression_is_reported(self, tmp_path):
        spec = make_spec([plot_for("function")])
        spec["graphs"][0]["plots"][0]["expr"] = "__import__('os')"
        std = [w for w in standalone(tmp_path, spec)[2] if "drew nothing" in w]
        srv = [w for w in served(tmp_path, spec)[2] if "drew nothing" in w]
        assert srv, "the served app drew an empty function layer in silence"
        assert std == srv, (
            "the two modes word the empty-layer report differently:\n"
            "  saved  %r\n  served %r" % (std, srv)
        )

    def test_the_report_names_the_layer_that_failed(self, tmp_path):
        spec = make_spec([plot_for("scatter"), plot_for("function")])
        spec["graphs"][0]["plots"][1]["expr"] = "open('/tmp/nope')"
        srv = [w for w in served(tmp_path, spec)[2] if "drew nothing" in w]
        assert len(srv) == 1 and "plot 2" in srv[0] and "function" in srv[0], (
            "expected one report naming plot 2 (function), got %r" % (srv,)
        )

    def test_a_layer_that_drew_is_not_reported(self, tmp_path):
        spec = make_spec([plot_for("scatter")])
        assert not [w for w in served(tmp_path, spec)[2]
                    if "drew nothing" in w]

    @pytest.mark.parametrize("ptype", ALL_TYPES)
    def test_no_type_is_reported_empty_in_only_one_mode(self, tmp_path,
                                                        ptype):
        """The sweep: a type that draws when saved must draw when served."""
        spec = make_spec([plot_for(ptype)])
        std = [w for w in _standalone_once(spec)[2] if "drew nothing" in w]
        srv = [w for w in _served_once(spec)[2] if "drew nothing" in w]
        assert std == srv, (
            "%s: saved reports %r, served reports %r" % (ptype, std, srv))


class TestAPerPlotQualifierIsRead(helpers_of(_src.TestAPerPlotQualifierIsRead)):
    def test_a_plot_level_if_selects_rows(self, tmp_path):
        spec = make_spec([plot_for("scatter", if_expr="foreign==1")])
        assert drawn_rows(served(tmp_path, spec)[0]) == \
               drawn_rows(standalone(tmp_path, spec)[0]) == [("Scatter", 5)]

    def test_a_plot_level_in_selects_rows(self, tmp_path):
        spec = make_spec([plot_for("scatter", in_expr="1/3")])
        assert drawn_rows(served(tmp_path, spec)[0]) == \
               drawn_rows(standalone(tmp_path, spec)[0]) == [("Scatter", 3)]

    def test_a_second_layers_qualifier_is_not_lost(self, tmp_path):
        """The shape `dash.ado' actually produces: layer 1 bare, layer 2 if."""
        spec = make_spec([plot_for("scatter"),
                          plot_for("scatter", if_expr="foreign==1")])
        std = drawn_rows(standalone(tmp_path, spec)[0])
        srv = drawn_rows(served(tmp_path, spec)[0])
        assert std == srv, "saved %r, served %r" % (std, srv)
        assert srv == [("Scatter", 10), ("Scatter", 5)]

    @pytest.mark.parametrize("ptype", ["line", "bar", "spike", "area",
                                       "connected", "dropline", "dot"])
    def test_the_qualifier_reaches_every_ordinary_type(self, tmp_path, ptype):
        spec = make_spec([plot_for(ptype, if_expr="foreign==1")])
        std = drawn_rows(standalone(tmp_path, spec)[0])
        srv = drawn_rows(served(tmp_path, spec)[0])
        assert std == srv, "%s: saved %r, served %r" % (ptype, std, srv)
        # One renderer per layer (connected and dropline draw two: the line
        # or stem and the markers), each over the five foreign cars
        # (measured 24sep2026).  all() alone passed a layer that drew no
        # renderer in either mode.
        layers = {"connected": 2, "dropline": 2}.get(ptype, 1)
        if ptype == "area":
            # Flipped (WP-34 PIC-1): the outline is the area's whole
            # polygon, one ring rebuilt from the fill's source (A-6) --
            # 5 tops, 5 bases and the closing vertex -- and its key swatch
            # (one row), after the fill.
            # Flipped (D80 batch 12, 1122220e; outline_path_truth.json
            # A00-A07): the ring's base is two points, at the last row's x
            # and then the first's, as twoway strokes it, so 5 tops, 2
            # bases and the closing vertex.
            assert [n for _, n in srv[1:]] == [8, 1], srv
            srv = srv[:1]
        if ptype == "dot":
            # Its rows of dots come first (WP-31 B5b), 76 for each of the
            # five cars over the scale 10..40 at 75 dots (base 10: one dot
            # to the scale's foot, 75 to its top), then the five markers.
            assert srv[0] == ("Scatter", 5 * 76), srv
            srv = srv[1:]
        assert [n for _, n in srv] == [5] * layers, (
            "%s drew %r rows under `if foreign==1'; five observations "
            "satisfy it" % (ptype, srv)
        )

    def test_a_range_layers_qualifier_is_read(self, tmp_path):
        spec = make_spec([plot_for("rspike", if_expr="foreign==1")])
        std = drawn_rows(standalone(tmp_path, spec)[0])
        srv = drawn_rows(served(tmp_path, spec)[0])
        assert std == srv and srv and all(n == 5 for _, n in srv), (
            "saved %r, served %r" % (std, srv))

    def test_an_injection_in_a_plot_qualifier_does_not_execute(self, tmp_path):
        """The qualifier is an expression the app evaluates; it is whitelisted.

        The served app validates a graph-level qualifier against an AST
        whitelist before handing it to ``query``.  A per-plot qualifier must
        go through the SAME gate, or reading them has opened a hole rather
        than closed a divergence.
        """
        marker = tmp_path / "PWN_QUAL.txt"
        evil = ("foreign == __import__('os').system('touch %s')"
                % str(marker))
        spec = make_spec([plot_for("scatter", if_expr=evil)])
        # This sat in `except Exception: pass', so an app that crashed --
        # before or after reaching the qualifier -- passed.  Nothing raises
        # (measured 24sep2026): the whitelist refuses the qualifier aloud and
        # the layer keeps every row, the contract of _dash_qualified_frame.
        figs, _doc, msgs = served(tmp_path, spec)
        assert not marker.exists(), (
            "a per-plot if() expression executed arbitrary Python")
        assert ("dash: graph 'g1' plot 1 if_expr filter skipped -- invalid "
                "syntax (<unknown>, line 1)") in msgs, msgs
        assert drawn_rows(figs) == [("Scatter", len(_DF))]
        # The gate's own verdict, beside a qualifier it must accept: with
        # the whitelist accepting everything pandas still refuses this
        # payload, so no marker appears either way (measured 24sep2026).
        cols = list(_DF.columns)
        assert dr._validate_if_expr(
            dr._stata_if_to_pandas("foreign==1"), cols) is True
        assert dr._validate_if_expr(dr._stata_if_to_pandas(evil), cols) is False


class TestAKpiQualifierIsApplied(helpers_of(_src.TestAKpiQualifierIsApplied)):
    def test_an_unqualified_kpi_agrees(self, tmp_path):
        spec = make_spec([plot_for("scatter")], kpis=[self._kpi()])
        assert kpi_text_served(tmp_path, spec, "k1") == \
               kpi_text_standalone(tmp_path, spec, "k1")

    def test_a_kpi_if_is_honoured(self, tmp_path):
        spec = make_spec([plot_for("scatter")],
                         kpis=[self._kpi(if_expr="foreign==1")])
        want = _DF.loc[_DF["foreign"] == 1, "mpg"].mean()
        served_text = kpi_text_served(tmp_path, spec, "k1")
        assert served_text == kpi_text_standalone(tmp_path, spec, "k1")
        # The card shows four decimals, so the tolerance is the card's,
        # not the float's.
        assert abs(float(served_text.replace(",", "")) - want) < 1e-3, (
            "served KPI shows %r; mean(mpg) if foreign==1 is %r"
            % (served_text, want)
        )

    def test_a_kpi_in_is_honoured(self, tmp_path):
        spec = make_spec([plot_for("scatter")],
                         kpis=[self._kpi(in_expr="1/3")])
        want = _DF["mpg"].iloc[:3].mean()
        served_text = kpi_text_served(tmp_path, spec, "k1")
        assert served_text == kpi_text_standalone(tmp_path, spec, "k1")
        assert abs(float(served_text.replace(",", "")) - want) < 1e-3

    def test_a_kpi_qualifier_cannot_execute(self, tmp_path):
        marker = tmp_path / "PWN_KPI.txt"
        evil = "foreign == __import__('os').system('touch %s')" % str(marker)
        spec = make_spec([plot_for("scatter")],
                         kpis=[self._kpi(if_expr=evil)])
        # Refused aloud, measured 24sep2026, and the card is still built;
        # this used to sit in `except Exception: pass'.
        _figs, doc, msgs = served(tmp_path, spec)
        assert not marker.exists()
        assert ("dash: kpi 'k1' if_expr filter skipped -- invalid syntax "
                "(<unknown>, line 1)") in msgs, msgs
        assert any(_kpi_value_in(getattr(m, "text", None), "k1") is not None
                   for m in _walk(doc)), "the KPI card was not built"


class TestEveryFigureCarriesTheSameHover(helpers_of(_src.TestEveryFigureCarriesTheSameHover)):
    @pytest.mark.parametrize("ptype", ALL_TYPES)
    def test_the_same_tooltips_in_both_modes(self, tmp_path, ptype):
        spec = make_spec([plot_for(ptype)])
        std = tooltips(_standalone_once(spec)[0])
        srv = tooltips(_served_once(spec)[0])
        assert std == srv, (
            "%s: saved tooltips\n  %s\nserved tooltips\n  %s"
            % (ptype, std, srv)
        )

    @pytest.mark.parametrize("ptype", ALL_TYPES)
    def test_hover_adds_its_variable_in_both_modes(self, ptype):
        spec = make_spec([plot_for(ptype)], None, {"hover": "foreign"})
        std = tooltips(_standalone_once(spec)[0])
        srv = tooltips(_served_once(spec)[0])
        assert std == srv, (
            "%s with hover(foreign): saved\n  %s\nserved\n  %s"
            % (ptype, std, srv)
        )

    @pytest.mark.parametrize("ptype", ["scatter", "bar", "spike", "dot",
                                       "dropline", "connected", "rspike",
                                       "rcap", "rbar"])
    def test_hover_reaches_the_served_tooltip(self, ptype):
        """AC-10.2, stated positively rather than as a comparison."""
        spec = make_spec([plot_for(ptype)], None, {"hover": "foreign"})
        srv = tooltips(_served_once(spec)[0])
        assert any("foreign" in t for t in srv), (
            "%s: hover(foreign) did not reach the served tooltip: %s"
            % (ptype, srv)
        )

    @pytest.mark.parametrize("ptype", ["bar", "histogram", "area"])
    def test_the_types_ac_10_3_names_have_a_tooltip(self, ptype):
        spec = make_spec([plot_for(ptype)])
        assert tooltips(_served_once(spec)[0]), (
            "%s has no hover tool in server mode" % ptype)

    @pytest.mark.parametrize("ptype", ALL_TYPES)
    def test_no_figure_carries_two_identical_hovers(self, tmp_path, ptype):
        """The saved renderer's own half of the defect."""
        spec = make_spec([plot_for(ptype)])
        for mode, figs in (("saved", _standalone_once(spec)[0]),
                           ("served", _served_once(spec)[0])):
            got = tooltips(figs)
            assert len(got) == len(set(got)), (
                "%s %s: the figure carries the same tooltip twice: %s"
                % (ptype, mode, got)
            )

    def test_an_extra_hover_column_does_not_change_which_rows_are_drawn(
            self, tmp_path):
        """hover() names a column to SHOW, not a column to require.

        The served layer source carries the hover columns so the tooltip can
        read them.  Dropping NaN over them as well would silently delete
        every observation whose hover variable is missing.
        """
        df = pd.DataFrame({"y": [1.0, 2.0, 3.0], "x": [1.0, 2.0, 3.0],
                           "extra": [1.0, float("nan"), 3.0]})
        tag = next(_SEQ)
        sp = tmp_path / f"hs_{tag}.json"
        dp = tmp_path / f"hd_{tag}.json"
        spec = make_spec([{"type": "scatter", "yvar": "y", "xvar": "x",
                           "options": {}}], None, {"hover": "extra"})
        sp.write_text(json.dumps(spec))
        dp.write_text(json.dumps(make_data_json(df)))
        ap = tmp_path / f"ha_{tag}.py"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(str(sp), str(dp)).build(str(ap))
            mod = load_app(str(ap), f"_hv_{tag}", draw=False)
            doc = Document()
            mod.make_document(doc)
        assert drawn_rows(_figures_of(doc)) == [("Scatter", 3)], (
            "hover(extra) deleted the row whose `extra' is missing")


class TestTheLegendSaysTheSameThing(helpers_of(_src.TestTheLegendSaysTheSameThing)):
    @pytest.mark.parametrize("ptype", ALL_TYPES)
    def test_the_same_keys_at_the_same_size(self, tmp_path, ptype):
        spec = make_spec([plot_for(ptype)])
        std = legends(_standalone_once(spec)[0])
        srv = legends(_served_once(spec)[0])
        assert std == srv, "%s: saved %r, served %r" % (ptype, std, srv)

    @pytest.mark.parametrize("ptype", ["lfitci", "qfitci", "lpolyci",
                                       "fpfitci"])
    def test_a_band_and_its_line_are_keyed_separately(self, tmp_path, ptype):
        """Flipped (WP-30 P1.16): "Fitted values" for every line was wrong
        because twoway keys an lpolyci line "lpoly smooth: <y>" and an
        fpfitci line "Predicted <y>" (series_label_truth.json F22, F20)."""
        line = {"lpolyci": "lpoly smooth: mpg",
                "fpfitci": "Predicted mpg"}.get(ptype, "Fitted values")
        spec = make_spec([plot_for(ptype)])
        srv = legends(served(tmp_path, spec)[0])
        assert srv and srv[0][0] == ["95% CI", line], (
            "%s served legend keys %r" % (ptype, srv))

    def test_the_level_reaches_the_bands_key(self, tmp_path):
        spec = make_spec([plot_for("lfitci", {"level": "90"})],
                         {"level": "90"})
        std = legends(standalone(tmp_path, spec)[0])
        srv = legends(served(tmp_path, spec)[0])
        assert std == srv and srv[0][0][0] == "90% CI", (
            "saved %r, served %r" % (std, srv))

    def test_a_scheme_changes_the_key_size_in_both_modes(self, tmp_path):
        spec = make_spec([plot_for("scatter"), plot_for("lfit")],
                         {"scheme": "economist"})
        std = legends(standalone(tmp_path, spec)[0])
        srv = legends(served(tmp_path, spec)[0])
        assert std == srv, "saved %r, served %r" % (std, srv)


class TestLayoutPlacementMeansOneThing(helpers_of(_src.TestLayoutPlacementMeansOneThing)):
    def test_the_generated_app_has_no_second_parser(self):
        src = _builder_source()
        assert "_dash_placement_map(spec_str" in src, (
            "the generated app does not use the shared placement parser")
        assert "r_i >= 1 and c_i >= 1" not in src, (
            "the generated app still carries its own 1-based-only parser")


class TestTheKpiCardIsFormattedTheSameWay(helpers_of(_src.TestTheKpiCardIsFormattedTheSameWay)):
    @pytest.mark.parametrize("fmt", ["%12.0fc", "%12.0f", "%9.2f", "%9.0g",
                                     "%12.1fc", ""])
    def test_a_format_reads_the_same_in_both_modes(self, tmp_path, fmt):
        spec = make_spec([plot_for("scatter")], kpis=[self._kpi(fmt=fmt)])
        std = kpi_text_standalone(tmp_path, spec, "k1")
        srv = kpi_text_served(tmp_path, spec, "k1")
        assert std == srv, "fmt(%s): saved %r, served %r" % (fmt, std, srv)

    def test_the_c_suffix_groups_and_the_plain_form_does_not(self, tmp_path):
        """The two must not be the same string, or `c' means nothing."""
        grouped = kpi_text_served(
            tmp_path, make_spec([plot_for("scatter")],
                                kpis=[self._kpi(fmt="%12.0fc")]), "k1")
        plain = kpi_text_served(
            tmp_path, make_spec([plot_for("scatter")],
                                kpis=[self._kpi(fmt="%12.0f")]), "k1")
        assert "," in grouped and "," not in plain, (
            "fmt(%%12.0fc) served %r and fmt(%%12.0f) served %r"
            % (grouped, plain)
        )

    def test_a_variables_own_display_format_is_used(self, tmp_path):
        spec = make_spec([plot_for("scatter")],
                         {"formats": {"weight": "%12.0fc"}},
                         kpis=[self._kpi(fmt="")])
        std = kpi_text_standalone(tmp_path, spec, "k1")
        srv = kpi_text_served(tmp_path, spec, "k1")
        assert std == srv and "," in srv, (
            "the variable's own %%12.0fc was not applied: saved %r, served %r"
            % (std, srv))
