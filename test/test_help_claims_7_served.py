"""The served application's tests of test_help_claims_7.py.

Split from test_help_claims_7.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_help_claims_7.py.
"""
import pytest  # noqa: F401

import test_help_claims_7 as _src
from split_helpers import helpers_of
from test_help_claims_7 import (  # noqa: F401
    _MODES, _TWO, _Y2, _axis2, _colour_mapped, _glyphs, _legend_state,
    _primary, _render, dr, plot_for, tp)

pytestmark = pytest.mark.batch


class TestAStringColorvar(helpers_of(_src.TestAStringColorvar)):
    def test_one_colour_per_value(self):
        import twoway_option_parity_helpers as tw
        r, doc, _, _ = tw._both([plot_for("scatter", {"colorvar": "make"})])
        for fig in tw._figures(r, doc):
            assert _colour_mapped(fig) == {"field": True, "bar": False,
                                           "key": True}
            # Flipped (WP-42 CV-3): a Legend entry a value; the key cell
            # labels each value on its z axis.
            ovr = fig._dash_key_cell._dash_key_axis.major_label_overrides
            assert sorted(ovr.values()) == sorted(tw._DF["make"].unique())

    def test_a_repeated_value_is_one_level(self, monkeypatch):
        """The string path took every OBSERVATION for a level: a variable
        holding D and F five times each gave the mapper ten factors and the
        key ten entries, D five times over.  One level per distinct value,
        and an empty string -- Stata's missing string -- drawn in
        colormissing() under "(missing)", as a missing number is."""
        import twoway_option_parity_helpers as tw
        df = tw._DF.copy()
        df["make"] = ["D", "F", "D", "F", "D", "F", "D", "F", "", "F"]
        monkeypatch.setattr(tw, "_DF", df)
        r, doc, _, _ = tw._both([plot_for("scatter", {
            "colorvar": "make", "colormissing": "red"})])
        for fig in tw._figures(r, doc):
            # Flipped (WP-42 CV-3): the Legend ended "(missing)"; twoway's
            # key draws no missing entry (CV-3, K1), so the key cell labels
            # D and F, bottom to top; the missing colour stays on the mapper.
            ovr = fig._dash_key_cell._dash_key_axis.major_label_overrides
            labels = [ovr[k] for k in sorted(ovr, key=float)]
            assert labels == ["D", "F"], labels
            mapper = [r_.glyph.fill_color for r_ in _glyphs(fig)
                      if type(r_.glyph).__name__ == "Scatter"][0]
            mapper = (mapper.get("transform") if isinstance(mapper, dict)
                      else mapper.transform)
            # WP-29 P0.16: the missing sentinel is None / the colour column is named under __dash_cvar.
            assert list(mapper.factors) == ["D", "F"]
            assert str(mapper.nan_color).lower() == "#ff0000"


class TestAdversarialLegendAxesRegions(helpers_of(_src.TestAdversarialLegendAxesRegions)):
    def test_a_direction_word_in_any_spelling_is_not_a_placement(self):
        """Bypass: legend(top) is refused by dash.ado; no other spelling of
        it -- a capital, quotes, empty or full parentheses -- places the
        legend inside the plot either."""
        for mode in _MODES:
            base = _legend_state(_render(mode, _TWO)[0])
            for lg in ("Top", '"top"', "top()", "top(1)", "RIGHT"):
                st = _legend_state(_render(mode, _TWO, {"legend": lg})[0])
                assert st == base, (mode, lg, st, base)

    def test_label_text_is_a_label_and_never_read(self):
        """Injection: sub-option words and markup inside a quoted label are
        the label's text -- carried raw, as a DOM text node draws it --
        and move, hide or restyle nothing."""
        text = 'off pos(3) ring(0) cols(9) <b>x</b> $$\\href{a}$$'
        for mode in _MODES:
            base = _render(mode, _TWO)[0]
            fig = _render(mode, _TWO, {"legend": 'label(1 "%s")' % text})[0]
            assert _legend_state(fig) == _legend_state(base), mode
            assert fig.legend[0].ncols == base.legend[0].ncols
            # Flipped (WP-30 P1.11a): twoway draws a TeX pair as typed, so
            # the key carries the text with each delimiter broken by U+2060.
            from bokeh.embed.util import contains_tex_string
            lab = fig.legend[0].items[0].label.value
            assert lab.replace(dr._DASH_WORD_JOINER, "") == text
            assert not contains_tex_string(lab)

    def test_a_ten_thousand_word_legend_is_read_in_bounded_time(self):
        """Exhaustion: the sub-option reader is linear."""
        import time
        lg = "on " * 10000 + 'label(1 "x")'
        for mode in _MODES:
            t0 = time.perf_counter()
            fig, _ = _render(mode, [plot_for("scatter")], {"legend": lg})
            assert time.perf_counter() - t0 < 30, mode
            assert _legend_state(fig)["visible"]

    def test_a_huge_increment_on_a_second_axis_or_a_tick_is_bounded(self):
        """Exhaustion: 0(0.000001)1000000 asks for 10**12 ticks.  The shared
        parser counts before it builds, so the axis keeps its default ticks
        and a warning says why, in both modes, quickly."""
        import time
        rule = "0(0.000001)1000000"
        for mode in _MODES:
            t0 = time.perf_counter()
            fig, caught = _render(mode, _Y2, {"ylabel2": rule, "xtick": rule})
            assert time.perf_counter() - t0 < 30, mode
            # WP-30 P1.3a: the default ticks are now a tagged FixedTicker.
            assert dr._DASH_DEFAULT_TAG in (_axis2(fig, "y2").ticker.tags
                                            or [])
            assert type(_primary(fig, "x").ticker).__name__ != "CustomJSTicker"
            assert sum("more than 2,000 ticks" in w for w in caught) >= 1
            # One note each: ylabel2() and xtick() are read apart and each
            # names its own (measured 24sep2026 -- one alone gives one, the
            # two give two, in both modes; `caught' keeps repeats).  At
            # least one passed a tick that kept its default in silence.
            assert sum("more than 2,000 ticks" in w for w in caught) == 2, (
                mode, caught)

    def test_axis_label_text_is_data_never_code(self):
        """Injection: a value label on the second axis travels in the
        formatter's args, as JSON, and the code is constant; the saved page
        carries no live markup from it."""
        hostile = '</script><script>alert(1)</script>'
        for mode in _MODES:
            fig, _ = _render(mode, _Y2,
                             {"ylabel2": '5000 "%s" 10000 "ok"' % hostile})
            fmt = _axis2(fig, "y2").formatter
            assert hostile not in fmt.code
            assert hostile in str(fmt.args["labels"])
        spec = tp._spec(_Y2, None, {"ylabel2": '5000 "%s"' % hostile})
        _, _, page = tp._standalone_page(spec)
        assert hostile not in page

    def test_tick_positions_are_numbers_only(self):
        """Bypass and injection through xtick(): a word among the positions
        is named, never carried, and the tick code stays constant."""
        for mode in _MODES:
            fig, caught = _render(mode, [plot_for("scatter")],
                                  {"xtick": "2500 abc 3500 alert(1)"})
            t = _primary(fig, "x").ticker
            assert t.args["extra"] == [2500.0, 3500.0]
            assert t.minor_code == dr._DASH_TICK_EXTRA_JS
            assert any("xtick() sub-option" in w and "abc" in w
                       for w in caught), caught

    def test_a_hostile_colour_is_refused_not_passed_through(self):
        """Injection: a colour that is CSS with a payload is no colour; it
        is named and drawn black, as twoway draws an unknown colour, never
        set raw (Flipped, WP-30 P1.13a: the scheme's colour was kept)."""
        payload = 'color("red; background:url(javascript:alert(1))")'
        for mode in _MODES:
            fig, caught = _render(mode, [plot_for("scatter")],
                                  {"plotregion": payload,
                                   "graphregion": payload})
            assert fig.background_fill_color == "#000000"
            assert fig.border_fill_color == "#000000"
            # Flipped (18oct2026): named in twoway's words.  Flipped again
            # (18oct2026, BUGS.md "mcolor(255 0,0) is refused where twoway notes the named style and draws"): twoway names the colour whole (title("T",
            # color(red blue)) is "named style red blue", measured); the
            # note echoes it through _dash_display, printable and at most
            # 80 characters, to the Stata session only.
            assert any("named style red; background:url(javascript:alert(1)) "
                       "not found in class color" in w
                       for w in caught), caught

    def test_quotes_that_are_not_a_pair_are_not_stripped(self):
        """Bypass: compound quotes are a pair and are read; a quote with no
        partner is not, and the colour is named, not guessed."""
        for mode in _MODES:
            fig, _ = _render(mode, [plot_for("scatter")],
                             {"plotregion": 'color(`"255 0 0"\')'})
            assert str(fig.background_fill_color).lower() == "#ff0000"
            fig, caught = _render(mode, [plot_for("scatter")],
                                  {"plotregion": 'color("255 0 0)'})
            # Flipped (WP-30 P1.13a): an unknown colour is black; the
            # scheme's colour was kept.
            assert fig.background_fill_color == "#000000"
            assert caught
            # Any warning passed `assert caught'.  The note that names the
            # colour is knowable (measured 24sep2026, both modes, the only
            # warning this render raises).
            # Flipped (18oct2026): twoway's words.  Flipped again
            # (18oct2026, BUGS.md "mcolor(255 0,0) is refused where twoway notes the named style and draws"): twoway names the colour whole.
            assert any('named style "255 0 0 not found in class color' in w
                       for w in caught), caught

    def test_a_hundred_thousand_character_colour_is_named_quickly(self):
        """Exhaustion: an enormous colour name is judged and named in
        bounded time, and the render survives."""
        import time
        for mode in _MODES:
            t0 = time.perf_counter()
            fig, caught = _render(mode, [plot_for("scatter")],
                                  {"plotregion": "color(%s)" % ("a" * 100000)})
            assert time.perf_counter() - t0 < 30, mode
            assert caught
            # Named means this note, not any warning (measured 24sep2026,
            # both modes: the only one, 161 characters -- the name shown
            # cut short, never all 100,000 of it).
            # Flipped (18oct2026): twoway's words, naming the colour.
            # Flipped (D80 batch 8): plotregion(color()) is noted twice, as
            # twoway prints it (note_repeat_truth.json repeat
            # plotregion(color(bogus))|one: 2).
            notes = [w for w in caught
                     if "named style aaaa" in w
                     and "not found in class color" in w]
            assert len(notes) == 2, caught
            assert max(len(n) for n in notes) < 1000, notes


class TestAlphaOptions(helpers_of(_src.TestAlphaOptions)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_malpha_is_the_markers_opacity = _src.TestAlphaOptions.test_malpha_is_the_markers_opacity


class TestAnUnknownLineStyleIsNamedWithoutALine(helpers_of(_src.TestAnUnknownLineStyleIsNamedWithoutALine)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_note = _src.TestAnUnknownLineStyleIsNamedWithoutALine.test_the_note


class TestColorColoursTheWholeLayer(helpers_of(_src.TestColorColoursTheWholeLayer)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_specific_colour_option_wins = _src.TestColorColoursTheWholeLayer.test_a_specific_colour_option_wins
    test_markers_and_lines_alike = _src.TestColorColoursTheWholeLayer.test_markers_and_lines_alike
    test_the_confidence_band_is_the_colour = _src.TestColorColoursTheWholeLayer.test_the_confidence_band_is_the_colour
    test_the_fill_is_the_colour = _src.TestColorColoursTheWholeLayer.test_the_fill_is_the_colour


class TestColourAlphaNotation(helpers_of(_src.TestColourAlphaNotation)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_two_spellings_draw_the_same_marker = _src.TestColourAlphaNotation.test_the_two_spellings_draw_the_same_marker


class TestColourPalettes(helpers_of(_src.TestColourPalettes)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_palette = _src.TestColourPalettes.test_the_palette


class TestHover(helpers_of(_src.TestHover)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_types_whose_tooltip_shows_the_variable = _src.TestHover.test_the_types_whose_tooltip_shows_the_variable


class TestJitter(helpers_of(_src.TestJitter)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_line_stays_where_the_data_are = _src.TestJitter.test_the_line_stays_where_the_data_are
    test_the_types_jitter_moves = _src.TestJitter.test_the_types_jitter_moves


class TestLegendReadsItsSuboptionsNotItsLabels(helpers_of(_src.TestLegendReadsItsSuboptionsNotItsLabels)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_bare_direction_word_is_not_a_placement = _src.TestLegendReadsItsSuboptionsNotItsLabels.test_a_bare_direction_word_is_not_a_placement
    test_a_label_does_not_move_or_hide_the_legend = _src.TestLegendReadsItsSuboptionsNotItsLabels.test_a_label_does_not_move_or_hide_the_legend
    test_a_label_reading_on_does_not_force_a_legend = _src.TestLegendReadsItsSuboptionsNotItsLabels.test_a_label_reading_on_does_not_force_a_legend
    test_the_real_suboptions_still_work_beside_a_label = _src.TestLegendReadsItsSuboptionsNotItsLabels.test_the_real_suboptions_still_work_beside_a_label


class TestMarkerIsMsymbol(helpers_of(_src.TestMarkerIsMsymbol)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_marker_sets_the_symbol = _src.TestMarkerIsMsymbol.test_marker_sets_the_symbol
    test_msymbol_wins_over_marker = _src.TestMarkerIsMsymbol.test_msymbol_wins_over_marker


class TestMsangle(helpers_of(_src.TestMsangle)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_types_msangle_turns = _src.TestMsangle.test_the_types_msangle_turns


class TestRegionColours(helpers_of(_src.TestRegionColours)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_unknown_colour_is_named_and_drawn_black = _src.TestRegionColours.test_an_unknown_colour_is_named_and_drawn_black
    test_the_option_sets_the_property = _src.TestRegionColours.test_the_option_sets_the_property


class TestSecondaryAxisLabelGrammar(helpers_of(_src.TestSecondaryAxisLabelGrammar)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_suboption_it_does_not_honour_is_named = _src.TestSecondaryAxisLabelGrammar.test_a_suboption_it_does_not_honour_is_named
    test_grid_draws_gridlines_at_the_second_axis_ticks = _src.TestSecondaryAxisLabelGrammar.test_grid_draws_gridlines_at_the_second_axis_ticks
    test_minmax_labels_the_extremes_of_the_second_axis_data = _src.TestSecondaryAxisLabelGrammar.test_minmax_labels_the_extremes_of_the_second_axis_data
    test_value_label_pairs_still_label_the_ticks = _src.TestSecondaryAxisLabelGrammar.test_value_label_pairs_still_label_the_ticks
    test_xlabel2_reads_what_xlabel_reads = _src.TestSecondaryAxisLabelGrammar.test_xlabel2_reads_what_xlabel_reads
    test_ylabel2_reads_what_ylabel_reads = _src.TestSecondaryAxisLabelGrammar.test_ylabel2_reads_what_ylabel_reads


class TestTheHeightBand(helpers_of(_src.TestTheHeightBand)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_proportioned_figure_carries_the_band = _src.TestTheHeightBand.test_every_proportioned_figure_carries_the_band


class TestTheSecondAxisFitsTheLayer(helpers_of(_src.TestTheSecondAxisFitsTheLayer)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_right_hand_axis_spans_the_layer = _src.TestTheSecondAxisFitsTheLayer.test_the_right_hand_axis_spans_the_layer
    test_the_top_axis_spans_the_layer = _src.TestTheSecondAxisFitsTheLayer.test_the_top_axis_spans_the_layer


class TestTheSecondAxisIsItsOwn(helpers_of(_src.TestTheSecondAxisIsItsOwn)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_figure_without_a_second_axis_keeps_its_range = _src.TestTheSecondAxisIsItsOwn.test_a_figure_without_a_second_axis_keeps_its_range
    test_an_unhonoured_yscale2_suboption_is_named = _src.TestTheSecondAxisIsItsOwn.test_an_unhonoured_yscale2_suboption_is_named
    test_arrowheads_go_on_the_second_axis = _src.TestTheSecondAxisIsItsOwn.test_arrowheads_go_on_the_second_axis
    test_marker_labels_go_on_the_second_axis = _src.TestTheSecondAxisIsItsOwn.test_marker_labels_go_on_the_second_axis
    test_the_first_axis_is_scaled_to_its_own_layers = _src.TestTheSecondAxisIsItsOwn.test_the_first_axis_is_scaled_to_its_own_layers
    test_the_legend_stays_on_the_figure = _src.TestTheSecondAxisIsItsOwn.test_the_legend_stays_on_the_figure
    test_xlabel_labels_the_bottom_axis_only = _src.TestTheSecondAxisIsItsOwn.test_xlabel_labels_the_bottom_axis_only
    test_xtick_and_ytick_tick_the_primary_axes_only = _src.TestTheSecondAxisIsItsOwn.test_xtick_and_ytick_tick_the_primary_axes_only
    test_xtitle_styles_the_bottom_title_only = _src.TestTheSecondAxisIsItsOwn.test_xtitle_styles_the_bottom_title_only
    test_ylabel_labels_the_left_axis_only = _src.TestTheSecondAxisIsItsOwn.test_ylabel_labels_the_left_axis_only
    test_yscale2_log_reverse_and_range = _src.TestTheSecondAxisIsItsOwn.test_yscale2_log_reverse_and_range


class TestTicksWithoutLabels(helpers_of(_src.TestTicksWithoutLabels)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_label_suboption_on_a_tick_option_is_named = _src.TestTicksWithoutLabels.test_a_label_suboption_on_a_tick_option_is_named
    test_alone_they_keep_the_default_labels = _src.TestTicksWithoutLabels.test_alone_they_keep_the_default_labels
    test_beside_a_label_option_both_are_drawn = _src.TestTicksWithoutLabels.test_beside_a_label_option_both_are_drawn
    test_grid_draws_gridlines_at_the_ticks = _src.TestTicksWithoutLabels.test_grid_draws_gridlines_at_the_ticks
    test_the_rule_forms = _src.TestTicksWithoutLabels.test_the_rule_forms
    test_the_tick_only_positions_look_like_major_ticks = _src.TestTicksWithoutLabels.test_the_tick_only_positions_look_like_major_ticks


class TestWhereColorvarIsDrawn(helpers_of(_src.TestWhereColorvarIsDrawn)):
    # Parametrized over both formats: written in test_help_claims_7.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_continuous_colorvar = _src.TestWhereColorvarIsDrawn.test_a_continuous_colorvar
    test_a_discrete_colorvar = _src.TestWhereColorvarIsDrawn.test_a_discrete_colorvar
    test_connected_colours_its_markers_and_not_its_line = _src.TestWhereColorvarIsDrawn.test_connected_colours_its_markers_and_not_its_line
    test_legend_off_leaves_the_colour_key = _src.TestWhereColorvarIsDrawn.test_legend_off_leaves_the_colour_key
