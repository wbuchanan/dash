"""The served application's tests of test_option_validation.py.

Split from test_option_validation.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_option_validation.py.
"""
import pytest  # noqa: F401

import test_option_validation as _src
from split_helpers import helpers_of
from option_validation_helpers import _DF, _class_count, _write
from test_option_validation import (
    STYLE_CASES,
    _CLASS_NOTE,
    _MLS,
    _TW_COLOUR,
    _both,
    _case_id,
    _figures,
    _mls_center,
    _naming,
    _scheme_count,
    _the_one,
    _the_one_reading,
    dr,
    plot_for,
    re,
    tp,
    warnings)


@pytest.mark.parametrize("ptype,opts,option", STYLE_CASES,
                         ids=[_case_id(c) for c in STYLE_CASES])
class TestAnUnknownStyleNameIsNamedOnceInBothModes:
    def test_one_note_naming_the_option(self, ptype, opts, option):
        r, doc, std_w, srv_w = _both([plot_for(ptype, opts)])
        if option == "mlabgap":
            # Flipped (WP-49 LT-25): mlabgap()'s note is twoway's gsize
            # note, which names the value, not the option
            # (noted_option_truth.json lt25 mlabgap_abc).
            want = ("dash: named style %s not found in class gsize, "
                    "default attributes used" % opts[option])
            assert std_w == srv_w and std_w.count(want) == 1, std_w
            return
        if option == "msize":
            # Flipped (D80 batch 7): a marker size twoway's class
            # symbolsize does not know is twoway's note, which names the
            # value, not the option (note_repeat_truth.json msize
            # scatter|abc, scatter|Large).
            want = ("dash: named style %s not found in class symbolsize, "
                    "default attributes used" % opts[option])
            assert std_w == srv_w and std_w.count(want) == 1, std_w
            assert not _naming(std_w, option), std_w
            return
        if option in _CLASS_NOTE:
            # Flipped (D80 batch 8): twoway's class sentence, naming the
            # value, as many times as twoway prints it
            # (note_class_truth.json types <option>|scatter), never dash's
            # "is not a recognised".
            cls, times = _CLASS_NOTE[option]
            assert std_w == srv_w, (std_w, srv_w)
            assert _class_count(std_w, opts[option], cls) == times, std_w
            assert _scheme_count(std_w) == (
                times if cls == "linewidth" else 0), std_w
            assert not _naming(std_w, option), std_w
            return
        line = _the_one(std_w, srv_w, option)
        # Flipped (18oct2026): an unknown colour is noted in twoway's
        # words, naming the colour; every other style in dash's.
        if line == _TW_COLOUR:
            assert "color" in option, line
            return
        assert line.startswith(f"dash: {option}({opts[option]}) is not a "
                               f"recognised "), line
        assert "; using " in line, line

    def test_the_layer_is_still_drawn(self, ptype, opts, option):
        r, doc, _, _ = _both([plot_for(ptype, opts)])
        fig = list(r.figures.values())[0]
        assert fig.renderers, "the saved figure drew nothing"
        srv = [m for m in tp._walk_models(doc)
               if type(m).__name__ == "figure"]
        assert srv and srv[0].renderers, "the served figure drew nothing"


class TestTheDefaultIsWhatTheSchemeGives:
    def test_a_bad_msymbol_draws_the_schemes_symbol(self):
        r, _, _, _ = _both([plot_for("scatter", {"msymbol": "nonsense"})])
        fig = list(r.figures.values())[0]
        assert fig.renderers[0].glyph.marker == \
            r.mapper.scheme.default_symbol(0)

    def test_a_bad_msize_draws_the_schemes_size(self):
        r, _, _, _ = _both([plot_for("scatter", {"msize": "abc"})])
        fig = list(r.figures.values())[0]
        assert float(fig.renderers[0].glyph.size) == float(
            r.mapper.scheme.default_marker_size(0))

    def test_a_bad_mcolor_draws_black(self):
        """Flipped (WP-30 P1.13a): twoway draws mcolor(bogus) black with a
        note (colour_grammar_truth.json opt_87); this drew p1."""
        r, _, _, _ = _both([plot_for("scatter", {"mcolor": "notacolour"})])
        fig = list(r.figures.values())[0]
        assert fig.renderers[0].glyph.fill_color == "#000000"

    def test_a_bad_clock_position_labels_at_twelve_oclock(self):
        """Where twoway draws it: measured (test_help_claims_5.cscript
        HC5-03), mlabposition(13) is noted and drawn at 12 o'clock under
        every scheme measured.  This asserted 3 o'clock, where dash drew
        it."""
        r, _, _, _ = _both([plot_for("scatter", {"mlabel": "make",
                                                 "mlabposition": "13"})])
        fig = list(r.figures.values())[0]
        ls = [x for x in _mls_center(fig) if isinstance(x, _MLS)]
        assert len(ls) == 1
        # WP-30 P1.12a: twoway's mlabgap default is 1.4 % of the 4-inch
        # reference, 5.6 px (it was 4); approx absorbs the 4e-6 px the
        # point-to-pixel constant carries.
        assert (ls[0].x_offset, ls[0].y_offset) == (0, pytest.approx(5.6, abs=1e-4))
        assert (ls[0].text_align, ls[0].text_baseline) == ("center",
                                                           "bottom")


class TestAGoodValueIsSilent:
    @pytest.mark.parametrize("ptype,opts", [
        ("scatter", {"mcolor": "navy%50", "msymbol": "Oh", "msize": "large",
                     "msangle": "45", "mlwidth": "thin", "mlcolor": "red"}),
        ("scatter", {"mlabel": "make", "mlabcolor": "maroon",
                     "mlabsize": "small", "mlabgap": "2",
                     "mlabposition": "12"}),
        ("line", {"lcolor": "242 194 44", "lwidth": "0", "lpattern": "dash"}),
        ("area", {"fcolor": "ltblue", "fintensity": "inten40"}),
        ("area", {"fcolor": "ltblue", "fintensity": "60"}),
        ("scatteri", {"msize": "3", "msymbol": "triangle"}),
        ("dropline", {"jitter": "5", "jitterseed": "20260920"}),
        ("scatter", {"jitter": "4", "jseed": "0"}),
    ])
    def test_no_style_note(self, ptype, opts):
        _, _, std_w, srv_w = _both([plot_for(ptype, opts)])
        assert std_w == srv_w
        noisy = [w for w in std_w
                 if "is not a recognised" in w or "must be" in w
                 or "not found in class color" in w
                 or "is not a number" in w]
        assert not noisy, noisy


class TestABadValueNoLongerAbortsTheRender:
    def test_scatteri_msize(self):
        r, doc, std_w, srv_w = _both([plot_for("scatteri", {"msize": "abc"})])
        # Flipped (D80 batch 7): twoway's symbolsize note, naming the value
        # (note_repeat_truth.json msize scatter|abc; scatteri|HUGE).
        assert std_w == srv_w and std_w.count(
            "dash: named style abc not found in class symbolsize, default "
            "attributes used") == 1, std_w
        fig = list(r.figures.values())[0]
        assert fig.renderers and float(fig.renderers[0].glyph.size) == float(
            r.mapper.scheme.default_marker_size(0))

    def test_scatteri_msymbol(self):
        r, doc, std_w, srv_w = _both(
            [plot_for("scatteri", {"msymbol": "nonsense"})])
        # Flipped (D80 batch 8): twoway's symbol note, once
        # (note_class_truth.json types msymbol(bogus)|scatteri).
        assert std_w == srv_w
        assert _class_count(std_w, "nonsense", "symbol") == 1, std_w
        assert not _naming(std_w, "msymbol"), std_w
        fig = list(r.figures.values())[0]
        assert fig.renderers and fig.renderers[0].glyph.marker == "circle"

    def test_dropline_jitter(self):
        r, doc, std_w, srv_w = _both(
            [plot_for("dropline", {"jitter": "abc"})])
        line = _the_one(std_w, srv_w, "jitter")
        assert "is not a number" in line, line
        fig = list(r.figures.values())[0]
        assert len(fig.renderers) == 2, "dropline draws a segment and a dot"

    def test_negative_jitterseed(self):
        r, doc, std_w, srv_w = _both(
            [plot_for("scatter", {"jitter": "5", "jitterseed": "-1"})])
        line = _the_one(std_w, srv_w, "jitterseed")
        assert line == ("dash: jitterseed(-1) must be a non-negative "
                        "integer; drawing unseeded."), line
        fig = list(r.figures.values())[0]
        # G1 (WP-28): the jitter columns are named under the __dash prefix.
        assert fig.renderers[0].glyph.x == dr._DASH_JITTER_X, \
            "the jitter was drawn"

    def test_fractional_jitterseed(self):
        r, doc, std_w, srv_w = _both(
            [plot_for("scatter", {"jitter": "5", "jitterseed": "2.5"})])
        line = _the_one(std_w, srv_w, "jitterseed")
        assert line == ("dash: jitterseed(2.5) must be a non-negative "
                        "integer; drawing unseeded."), line


class TestMlabelWithSeveralNamesUsesTheFirst:
    def _labelsets(self, fig):
        return [x for x in _mls_center(fig) if isinstance(x, _MLS)]

    def test_labels_come_from_the_first_and_the_rest_are_named(self):
        r, doc, std_w, srv_w = _both(
            [plot_for("scatter", {"mlabel": "make foreign"})])
        line = _the_one(std_w, srv_w, "mlabel")
        assert "make" in line and "foreign" in line, line
        fig = list(r.figures.values())[0]
        ls = self._labelsets(fig)
        assert len(ls) == 1 and ls[0].text == "make", ls
        srv = [m for m in tp._walk_models(doc)
               if type(m).__name__ == "figure"][0]
        sls = self._labelsets(srv)
        assert len(sls) == 1 and sls[0].text == "make", sls
        assert list(sls[0].source.data["make"]) == list(_DF["make"])

    def test_three_names_are_all_reported(self):
        _, _, std_w, srv_w = _both(
            [plot_for("scatter", {"mlabel": "make foreign price"})])
        line = _the_one(std_w, srv_w, "mlabel")
        assert "foreign" in line and "price" in line, line

    def test_a_single_name_is_silent(self):
        _, _, std_w, srv_w = _both([plot_for("scatter", {"mlabel": "make"})])
        assert std_w == srv_w
        assert not _naming(std_w, "mlabel"), std_w

    def test_a_line_plot_draws_no_label_and_says_nothing(self):
        """twoway accepts mlabel() on a line -- ``line y x, mlabel(zl t)``
        included -- and draws no label, without a note (measured 23sep2026);
        so there is nothing to label "from the first", and nothing to name.
        This used to assert the line was labelled from make."""
        r, doc, std_w, srv_w = _both(
            [plot_for("line", {"mlabel": "make foreign"})])
        assert std_w == srv_w and not _naming(std_w, "mlabel"), std_w
        fig = list(r.figures.values())[0]
        assert self._labelsets(fig) == []
        srv = [m for m in tp._walk_models(doc)
               if type(m).__name__ == "figure"][0]
        assert self._labelsets(srv) == []


class TestTheNoteHelper(helpers_of(_src.TestTheNoteHelper)):
    def test_the_helper_travels_to_the_served_app(self, tmp_path):
        spec = tp._spec([plot_for("scatter")])
        _, sp, dp = _write(spec)
        ap = str(tmp_path / "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        assert "def _dash_style_note(" in src
        assert "def _dash_mlabel_names(" in src


class TestOneNotePerOptionPerRender(helpers_of(_src.TestOneNotePerOptionPerRender)):
    @pytest.mark.parametrize("go", [None, {"by": "foreign"}],
                             ids=["no by()", "by(foreign)"])
    def test_connected_lcolor(self, go):
        # The connecting line AND the marker border read lcolor(); each
        # noted it, and each by() panel noted it again: four lines.
        _, _, std_w, srv_w = _both(
            [plot_for("connected", {"lcolor": "notacolour"})], go)
        line = _the_one(std_w, srv_w, "lcolor")
        # Flipped (18oct2026): twoway's words, not dash's.
        assert line == _TW_COLOUR

    @pytest.mark.parametrize("opts,option", [
        ({"lwidth": "abc"}, "lwidth"), ({"color": "notacolour"}, "color"),
    ], ids=["lwidth", "color"])
    def test_connected_line_options(self, opts, option):
        _, _, std_w, srv_w = _both([plot_for("connected", opts)])
        if option == "lwidth":
            # Flipped (D80 batch 8): twoway's linewidth note twice, each
            # with its scheme line (note_class_truth.json types
            # lwidth(bogus)|connected), the marker's and the line's one
            # option.
            assert std_w == srv_w
            assert _class_count(std_w, "abc", "linewidth") == 2, std_w
            assert _scheme_count(std_w) == 2, std_w
            return
        line = _the_one(std_w, srv_w, option)
        # Flipped (18oct2026): an unknown colour in twoway's words.
        assert line == _TW_COLOUR

    def test_scatter_mcolor_under_by(self):
        _, _, std_w, srv_w = _both(
            [plot_for("scatter", {"mcolor": "notacolour"})], {"by": "foreign"})
        # Flipped (D80 batch 7): twoway prints a note once a by() panel
        # (note_repeat_truth.json repeat mcolor(bogus)|by2: 4, twice its
        # one-graph count), so dash prints its one-graph note once a panel,
        # the second copy numbered for the note channel.
        # Flipped (D80 batch 8): and mcolor()'s one-graph count is two
        # (note_class_truth.json types mcolor(bogus)|scatter), so 4.
        assert std_w == srv_w
        assert len([w for w in std_w if re.match(
            r"dash(?: twoway#[0-9]+)?: named style notacolour not found in "
            r"class color", w)]) == 4, std_w

    def test_rcapsym_mcolor(self):
        # Two dot renderers, one note.
        _, _, std_w, srv_w = _both([plot_for("rcapsym", {"mcolor": "notacolour"})])
        _the_one(std_w, srv_w, "mcolor")

    def test_a_bad_seed_under_by(self):
        _, _, std_w, srv_w = _both(
            [plot_for("scatter", {"jitter": "5", "jitterseed": "-1"})],
            {"by": "foreign"})
        _the_one(std_w, srv_w, "jitterseed")

    def test_mlabposition_under_by(self):
        _, _, std_w, srv_w = _both(
            [plot_for("scatter", {"mlabel": "make", "mlabposition": "13"})],
            {"by": "foreign"})
        # Flipped (D80 batch 8): twoway's clockdir note once a by() panel
        # (note_repeat_truth.json repeat mlabposition(13)|by2: 2).
        assert std_w == srv_w
        assert _class_count(std_w, "13", "clockdir") == 2, std_w
        assert not _naming(std_w, "mlabposition"), std_w

    def test_two_layers_with_the_same_mistake_are_one_note(self):
        _, _, std_w, srv_w = _both([plot_for("scatter", {"mcolor": "notacolour"}),
                                    plot_for("line", {"lcolor": "notacolour"},
                                             yvar="price")])
        # Flipped (D80 batch 7): twoway prints a plot's note once a plot
        # (note_repeat_truth.json repeat mcolor_lcolor|two_plots: 4, each
        # plot's two), so the two layers' one colour is noted once each.
        # Flipped (D80 batch 8): mcolor() and lcolor() print their note
        # twice each (note_class_truth.json types), so all four are dash's.
        assert std_w == srv_w
        assert len([w for w in std_w if re.match(
            r"dash(?: twoway#[0-9]+)?: named style notacolour not found in "
            r"class color", w)]) == 4, std_w

    def test_every_render_starts_afresh(self):
        # The set is module state; the second render of the same mistake
        # must name it again.  Both modes.
        for _ in range(2):
            _, _, std_w, srv_w = _both([plot_for("scatter", {"mcolor": "notacolour"})])
            _the_one(std_w, srv_w, "mcolor")

    def test_the_set_and_the_reset_travel_to_the_served_app(self, tmp_path):
        spec = tp._spec([plot_for("scatter")])
        _, sp, dp = _write(spec)
        ap = str(tmp_path / "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        assert re.search(r"^_DASH_NOTED = set\(\)$", src, re.M), (
            "the app has no module-level _DASH_NOTED")
        assert "def _dash_reset_notes(" in src
        body = src[src.index("def make_document(doc):"):]
        assert "_dash_reset_notes()" in body, (
            "make_document does not reset the once-per-render set")


class TestABadStyleValueNeverAborts(helpers_of(_src.TestABadStyleValueNeverAborts)):
    def test_plotregion_lwidth(self):
        r, doc, std_w, srv_w = _both([plot_for("scatter")],
                                     {"plotregion": "lwidth(abc)"})
        line = _the_one_reading(std_w, srv_w, "plotregion(lwidth(abc))")
        assert line == ("dash: plotregion(lwidth(abc)) is not a recognised "
                        "line width; using the default."), line
        std, srv = _figures(r, doc)
        assert std.renderers and srv.renderers

    def test_a_good_plotregion_lwidth_is_honoured_in_both_modes(self):
        r, doc, std_w, srv_w = _both([plot_for("scatter")],
                                     {"plotregion": "lwidth(thick)"})
        assert std_w == srv_w
        assert not [w for w in std_w if "plotregion" in w], std_w
        std, srv = _figures(r, doc)
        assert float(std.outline_line_width) == float(srv.outline_line_width) \
            == dr.OptionTranslator.translate_lwidth("thick")

    @pytest.mark.parametrize("ptype,opts,option", [
        ("scatter", {"msize": "1e400"}, "msize"),
        ("scatter", {"msize": "inf"}, "msize"),
        ("scatter", {"msize": "nan"}, "msize"),
        ("line", {"lwidth": "1e400"}, "lwidth"),
        ("line", {"lwidth": "-inf"}, "lwidth"),
        ("scatter", {"mlabel": "make", "mlabsize": "1e400"}, "mlabsize"),
        ("scatter", {"mlabel": "make", "mlabgap": "1e400"}, "mlabgap"),
    ], ids=lambda v: v if isinstance(v, str) else "")
    def test_a_non_finite_size_or_width(self, ptype, opts, option):
        # float('1e400') is inf, int(inf) is OverflowError -- which no
        # `except ValueError' caught, in either mode.
        r, doc, std_w, srv_w = _both([plot_for(ptype, opts)])
        if opts[option] == "1e400" and option in ("mlabgap", "mlabsize",
                                                  "lwidth"):
            # Flipped (WP-49 LT-25): twoway's gsize note, naming the value.
            # Flipped (D80 batch 8): twoway reads these in silence
            # (note_class_truth.json values mlabgap|1e400, mlabsize|1e400,
            # lwidth|1e400; dash.ado refuses the last two first).
            assert std_w == srv_w and not [
                w for w in std_w if "1e400" in w], std_w
        elif option == "lwidth":
            # Flipped (D80 batch 8): an unreadable width is noted in
            # twoway's linewidth sentence, never dash's words.
            assert std_w == srv_w
            assert _class_count(std_w, opts[option], "linewidth") == 2, \
                std_w
            assert not _naming(std_w, option), std_w
        elif option == "msize" and opts[option] == "1e400":
            # Flipped (D80 batch 7): twoway draws msize(1e400) as msize(0),
            # in silence (note_repeat_truth.json msize scatter|1e400,
            # pic|1e400 = pic|0).
            assert std_w == srv_w and not [
                w for w in std_w if "msize" in w or "symbolsize" in w], std_w
        elif option == "msize":
            # Flipped (D80 batch 7): twoway names inf and nan in its
            # symbolsize note (note_repeat_truth.json msize scatter|inf,
            # scatter|nan).
            assert std_w == srv_w and std_w.count(
                "dash: named style %s not found in class symbolsize, "
                "default attributes used" % opts[option]) == 1, std_w
        else:
            line = _the_one(std_w, srv_w, option)
            assert line.startswith(f"dash: {option}({opts[option]}) is not a recognised")
        std, srv = _figures(r, doc)
        assert std.renderers and srv.renderers


class TestTheRemainingSilentSites:
    """B4, B5, B6: every `except ...: pass' around a style name is a note."""

    def test_area_color(self):
        r, doc, std_w, srv_w = _both([plot_for("area", {"color": "notacolour"})])
        line = _the_one(std_w, srv_w, "color")
        # Flipped (18oct2026): twoway's words, not dash's.
        assert line == _TW_COLOUR
        std, srv = _figures(r, doc)
        # Flipped (WP-30 P1.13b): the scheme's #486c8c was wrong because
        # twoway draws an unknown area colour black at the area's
        # intensity, #333333 (bare_intensity_truth.json U02).
        assert std.renderers[0].glyph.fill_color == "#333333"

    @pytest.mark.parametrize("ptype", ["bar", "histogram"])
    def test_bar_color_beside_blcolor(self, ptype):
        # The color() pre-read was `pass', and the fold that would have
        # named it is skipped when blcolor() is given.
        _, _, std_w, srv_w = _both(
            [plot_for(ptype, {"color": "notacolour", "blcolor": "red"})])
        line = _the_one(std_w, srv_w, "color")
        # Flipped (18oct2026): twoway's words, not dash's.
        assert line == _TW_COLOUR

    @pytest.mark.parametrize("go,text,prop", [
        # Flipped (WP-30 P1.20a): bgcolor() on the border was wrong because
        # twoway paints bgcolor() under the graph region (region_truth.json D26-D29); graphregion(color(none)) shows it.
        ({"bgcolor": "notacolour", "graphregion": "color(none)"},
         "bgcolor(notacolour)", "border_fill_color"),
        ({"plotbgcolor": "notacolour"}, "plotbgcolor(notacolour)",
         "background_fill_color"),
        ({"plotregion": "color(notacolour)"}, "plotregion(color(notacolour))",
         "background_fill_color"),
        ({"plotregion": "lcolor(notacolour)"}, "plotregion(lcolor(notacolour))",
         "outline_line_color"),
        ({"graphregion": "color(notacolour)"}, "graphregion(color(notacolour))",
         "border_fill_color"),
    ], ids=lambda v: v if isinstance(v, str) and "(" in v else "")
    def test_a_graph_level_colour(self, go, text, prop):
        r, doc, std_w, srv_w = _both([plot_for("scatter")], go)
        line = _the_one_reading(std_w, srv_w, text)
        # Flipped (WP-30 P1.13a): twoway draws graphregion(color(bogus))
        # black (colour_grammar_truth.json site_08); dash kept the scheme's.
        # Flipped (18oct2026): "dash: <text> is not a recognised colour;
        # using black." was dash's wording; twoway notes the colour.
        assert line == _TW_COLOUR, line
        std, srv = _figures(r, doc)
        assert getattr(std, prop) == getattr(srv, prop) == "#000000", prop
        assert std.background_fill_color == srv.background_fill_color
        assert std.border_fill_color == srv.border_fill_color
        assert std.outline_line_color == srv.outline_line_color

    def test_a_good_graph_level_colour_is_silent_and_honoured(self):
        r, doc, std_w, srv_w = _both([plot_for("scatter")], {
            "bgcolor": "ltblue", "plotregion": "lcolor(navy%50)",
            "graphregion": "color(gs14)"})
        assert std_w == srv_w
        assert not [w for w in std_w if "recognised colour" in w
                    or "not found in class color" in w], std_w
        std, srv = _figures(r, doc)
        # Flipped (WP-30 P1.20a): "graphregion(color()) is applied after
        # bgcolor(), so it wins" was wrong because twoway paints bgcolor() under the graph region (region_truth.json D26-D29):
        # the graph region is drawn over the canvas.
        assert std.border_fill_color == srv.border_fill_color == \
            dr.OptionTranslator.translate_mcolor("gs14")
        r2, doc2, _, _ = _both([plot_for("scatter")], {"bgcolor": "ltblue"})
        std2, srv2 = _figures(r2, doc2)
        assert std2.border_fill_color == srv2.border_fill_color == \
            dr.SchemeParser("s2color").background_color
        assert std.outline_line_color == srv.outline_line_color == "#1a476f"

    @pytest.mark.parametrize("sub,what,using", [
        ("lpattern(bogus)", "line pattern", "the default"),
        ("lwidth(abc)", "line width", "the default"),
        # Flipped (WP-30 P1.13a): twoway draws yline(25, lcolor(bogus))
        # black; dash kept the scheme's xyline colour.
        ("lcolor(notacolour)", "colour", "black"),
    ], ids=["lpattern", "lwidth", "lcolor"])
    def test_a_reference_line_sub_option(self, sub, what, using):
        r, doc, std_w, srv_w = _both([plot_for("scatter")],
                                     {"xline": f"3000, {sub}"})
        line = _the_one_reading(std_w, srv_w, f"xline({sub})")
        # Flipped (18oct2026): an unknown colour in twoway's words.
        assert line == (_TW_COLOUR if what == "colour" else
                        f"dash: xline({sub}) is not a recognised {what}; "
                        f"using {using}."), line
        from bokeh.models import Span
        std, srv = _figures(r, doc)
        for fig in (std, srv):
            spans = [x for x in fig.center if isinstance(x, Span)]
            assert len(spans) == 1 and spans[0].location == 3000.0
            if sub.startswith("lcolor"):
                assert spans[0].line_color == "#000000"

    def test_legend_size(self):
        _, _, std_w, srv_w = _both([plot_for("scatter"), plot_for("lfit")],
                                   {"legend": "size(abc)"})
        # WP-30 P1.12a: twoway draws an unknown size as medium (11 pt).
        # Flipped (WP-49 LT-25): the note is twoway's gsize note
        # (noted_option_truth.json lt25 R_lsz), which names the value.
        want = ("dash: named style abc not found in class gsize, default "
                "attributes used")
        assert std_w == srv_w and std_w.count(want) == 1, std_w

    @staticmethod
    def _kpi_texts(r, doc):
        std_text = "\n".join(getattr(v, "text", "") for v in r.kpi_divs.values())
        srv_text = "\n".join(getattr(m, "text", "") for m in tp._walk_models(doc)
                             if type(m).__name__ == "Div" and "kpi_val_" in
                             str(getattr(m, "text", "")))
        return std_text, srv_text

    def test_a_kpi_colour(self):
        """The default a refused color() falls back to is the scheme's
        ``color text`` (WP-16: the card is Stata's legend box), in both
        modes.  This used to pin the ``#212529`` literal."""
        r, doc, std_w, srv_w = _both([plot_for("scatter")],
                                     kpis=[tp._kpi(color="notacolour")])
        line = _the_one_reading(std_w, srv_w, "color(notacolour)")
        assert line == ("dash kpi: color(notacolour) is not a recognised "
                        "colour; using the default."), line
        # The default, sanitised, in both cards.
        want = r.scheme.text_color.lower()
        for text in self._kpi_texts(r, doc):
            value = re.search(r'id="kpi_val_k1"\s+style="([^"]*)"', text)
            assert value, text[:300]
            colour = re.search(r"(?:^|[;\s])color\s*:\s*([^;]+)",
                               value.group(1))
            assert colour and colour.group(1).strip().lower() == want, (
                value.group(1))

    def test_a_kpi_bgcolour_falls_back_to_the_schemes_card(self):
        """WP-16: a refused bgcolor() is reported and then NOT replaced by
        an inline default.  The card carries no inline background at all;
        the scheme's legend box colours reach it through the .db-kpi-card
        class rule.  This used to assert ``background:#f8f9fa`` inline in
        both modes, which is the literal that drew a light card on
        s1rcolor's black page."""
        r, doc, std_w, srv_w = _both([plot_for("scatter")],
                                     kpis=[tp._kpi(bgcolor="notacolour")])
        line = _the_one_reading(std_w, srv_w, "bgcolor(notacolour)")
        assert line == ("dash kpi: bgcolor(notacolour) is not a recognised "
                        "colour; using the default."), line
        for text in self._kpi_texts(r, doc):
            outer = re.search(r"<div\b([^>]*)>", text)
            assert outer and 'class="db-kpi-card"' in outer.group(1), text[:300]
            style = re.search(r'style="([^"]*)"', outer.group(1))
            inline = style.group(1) if style else ""
            assert not re.search(r"(?:^|[;\s])background(?:-color)?\s*:",
                                 inline), inline

    def test_a_good_kpi_colour_is_silent(self):
        _, _, std_w, srv_w = _both([plot_for("scatter")],
                                   kpis=[tp._kpi(color="navy", bgcolor="gs14")])
        assert std_w == srv_w
        assert not [w for w in std_w if "dash kpi" in w], std_w


class TestGraphSizeOptionsAgreeAcrossModes:
    """B7: xsize()/ysize()/aspectratio() through one reader, one message."""

    def test_a_word_is_named_once_and_identically(self):
        _, _, std_w, srv_w = _both([plot_for("scatter")], {
            "aspectratio": "abc", "xsize": "abc", "ysize": "abc"})
        assert std_w == srv_w, (std_w, srv_w)
        hits = _naming(std_w, "aspectratio")
        assert len(hits) == 1, hits
        assert "is not a number" in hits[0], hits[0]
        # Flipped (WP-49 LT-25): xsize(abc) and ysize(abc) print twoway's
        # two graphsize notes, the word and the default 5
        # (noted_option_truth.json lt25 xsize_abc, ysize_abc), once each in
        # one render for the pair.
        for v in ("abc", "5"):
            want = ("dash: named style %s not found in class graphsize, "
                    "default attributes used" % v)
            assert 1 <= std_w.count(want) <= 2, (v, std_w)

    def test_xsize_and_ysize_set_the_same_proportions(self):
        r, doc, std_w, srv_w = _both([plot_for("scatter")],
                                     {"xsize": "6", "ysize": "4"})
        assert std_w == srv_w
        std, srv = _figures(r, doc)
        # Flipped (WP-45 VF-4): both carried aspect_ratio 1.5; the figure was held in a 160-560 px band; twoway draws its
        # graph's shape at any size (VF-4, DECISIONS A-1): both
        # draw the exact 6 x 4 in box at 96 px an inch.
        # Flipped (WP-45 GW-6): the figure was the whole
        # xsize()/ysize() box; twoway draws the scheme's graph
        # margin inside it (figure_geometry_truth.json G_xs44), so
        # the figure is what the margin leaves and the box is it
        # plus the margin.
        for f in (std, srv):
            bm = f._dash_box_margin
            assert (f.sizing_mode, round(f.width + bm[0] + bm[1]),
                    round(f.height + bm[2] + bm[3])) == ("fixed", 576, 384)

    def test_aspectratio_is_inverted_in_both_modes(self):
        # Stata's aspectratio() is height/width; Bokeh's is width/height.
        # The served figure used to pass the value straight through.
        r, doc, std_w, srv_w = _both([plot_for("scatter")],
                                     {"aspectratio": "2"})
        assert std_w == srv_w
        std, srv = _figures(r, doc)
        # Flipped (WP-45 VF-4): both figures took 0.5; the figure was held in a 160-560 px band; twoway draws its
        # graph's shape at any size (VF-4, DECISIONS A-1): both keep the
        # scheme's shape and draw a plot region twice as tall as wide.
        for f in (std, srv):
            w, h = f._dash_nominal_px
            fw = w - f.min_border_left - f.min_border_right
            fh = h - f.min_border_top - f.min_border_bottom
            assert fh / fw == pytest.approx(2.0, abs=0.03)

    def test_a_zero_is_named_once(self):
        _, _, std_w, srv_w = _both([plot_for("scatter")], {"aspectratio": "0"})
        assert std_w == srv_w
        assert len(_naming(std_w, "aspectratio")) == 1, std_w


class TestNumericOptionsFromASpec:
    """B8: a hand-written spec's jitter() and mlabel() are reported."""

    @pytest.mark.parametrize("ptype", ["scatter", "scatteri"])
    @pytest.mark.parametrize("bad", ["abc", "-3"])
    def test_jitter(self, ptype, bad):
        r, doc, std_w, srv_w = _both([plot_for(ptype, {"jitter": bad})])
        line = _the_one(std_w, srv_w, "jitter")
        assert line.startswith(f"dash: {ptype} option jitter({bad}) is"), line
        std, srv = _figures(r, doc)
        assert std.renderers and srv.renderers
        if ptype == "scatter":
            assert std.renderers[0].glyph.x == "weight", "no jitter was drawn"

    @pytest.mark.parametrize("go", [None, {"by": "foreign"}],
                             ids=["no by()", "by(foreign)"])
    def test_mlabel_naming_a_column_the_data_lacks(self, go):
        r, doc, std_w, srv_w = _both(
            [plot_for("scatter", {"mlabel": "nosuchvar"})], go)
        line = _the_one(std_w, srv_w, "mlabel")
        assert line == ("dash: mlabel(nosuchvar): the variable is not in the "
                        "data; drawing no labels."), line
        std, srv = _figures(r, doc)
        for fig in (std, srv):
            assert not [x for x in _mls_center(fig) if isinstance(x, _MLS)]


class TestUserTextIsEchoedThroughDashDisplay(helpers_of(_src.TestUserTextIsEchoedThroughDashDisplay)):
    def test_the_mlabel_extras_warning(self):
        _, _, std_w, srv_w = _both(
            [plot_for("scatter", {"mlabel": "make \x01bad " + "y" * 120})])
        line = _the_one(std_w, srv_w, "mlabel")
        assert all(ch.isprintable() for ch in line), line
        assert "?bad" in line and "..." in line, line
