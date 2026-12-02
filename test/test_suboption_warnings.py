"""A sub-option dash does not implement is named, in both render modes.

ROADMAP WP-14 / GAPS.md E3.  ``dash.sthlp`` promises "Nothing is ever
dropped without being named".  It held for options (the ignoring note) and,
since WP-11, for by()'s sub-options.  Measured 22sep2026, it did not hold
for the sub-options of legend(), xlabel()/ylabel(), xscale()/yscale(),
xtitle()/ytitle(), xline()/yline() or filter(): every probe below rendered
with no warning in either mode, and xtitle("Weight", orientation(vertical))
put the sub-option TEXT into the axis title.  A filter() group whose label
contained ``__`` or the word ``open`` vanished whole, with rc 0 and no
message, because the injection pattern read the label; an unknown type()
and a variable not in the data vanished the same way.

The warning has the shape by() already uses -- one line per option per
render naming the sub-options as written -- and comes from shared code, so
the two modes raise the same one; ``test_mode_parity.py`` compares the
warnings as well.
"""
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import mode_parity_helpers as tp  # noqa: E402
from server_layer_defects_helpers import plot_for  # noqa: E402


def _both(bo=None, go=None, plots=None):
    spec = tp._spec(plots or [plot_for("scatter")], bo, go)
    r, std_w = tp._standalone(spec)
    doc, srv_w = tp._served(spec)
    return r, doc, std_w, srv_w


def _the_one(warnings_, option):
    hits = [w for w in warnings_ if f"{option}() sub-option" in w]
    assert len(hits) == 1, (
        f"expected exactly one {option}() sub-option warning, got {hits}")
    return hits[0]


SUBOPTIONS = [
    # (id, graph options, plots, option, named tokens, honoured tokens)
    # Flipped (WP-31 D4): span, holes(), keygap(), symxsize(),
    # textwidth(), bmargin() and colfirst are drawn as twoway's legend_g
    # lays them out (or, span, taken in silence), so each row names a word
    # dash still does not draw (stack, colgap(), symplacement(),
    # textfirst) beside the honoured ones.
    # Flipped (WP-43 LT-21): stacked and textfirst are drawn now, so these
    # two rows name symplacement(), which dash still does not draw.
    # Flipped (WP-43 LT-21): symplacement() is drawn (test_legend_keys.py::TestSymplacement), so they name orientation(), which dash does not draw.
    # Flipped (WP-49 basic:PT-12): orientation(vertical) is taken in
    # silence -- twoway draws the same picture with it and prints nothing (noted_option_truth.json sub_probes legend(orientation(vertical))) -- so the legend rows
    # name bexpand, which dash does not draw.
    ("legend span stack holes", {"legend": "span bexpand"
                                           " holes(1) position(6)"},
     [plot_for("scatter"), plot_for("lfit")], "legend",
     ["bexpand"], ["position", "span", "holes"]),
    ("legend keygap symxsize textwidth bmargin",
     {"legend": "keygap(2) symxsize(3) textwidth(20) bmargin(small) cols(2)"
                " colgap(2) bexpand"},
     [plot_for("scatter"), plot_for("lfit")], "legend",
     # Flipped (WP-31 D4b): colgap() is drawn, so it is honoured.
     ["bexpand"],
     ["cols", "keygap", "symxsize", "textwidth", "bmargin", "colgap"]),
    ("legend colfirst", {"legend": "colfirst bexpand on"},
     None, "legend", ["bexpand"], ["on", "colfirst"]),
    # Flipped (WP-30 P1.18a): labcolor(), tlength(), noline, titlegap()
    # and off are drawn as twoway draws them, so each row names a word
    # dash still does not draw (labgap, outergap, extend).
    # Flipped (WP-31 D6): labgap() is drawn; a style name is named.
    # Flipped (WP-44 AX-14): labstyle() and tstyle() are read from the
    # scheme and style files, so the rows name labelkeepleadingzero, the
    # label sub-option still not drawn.
    # Flipped (WP-49 basic:PT-12): labelkeepleadingzero is taken in
    # silence -- twoway draws the same picture with it and prints nothing (noted_option_truth.json sub_probes ylabel(.1(.1).5, labelkeepleadingzero)) -- and no
    # label sub-option is left that dash names, so the two ylabel rows
    # are TestTheHonouredOnesStayQuiet's.
    ("yscale reverse noline titlegap",
     # Flipped (WP-31 D7): outergap() and extend are drawn; logit and
     # log1m are not.
     {"yscale": "reverse noline titlegap(2) outergap(1) logit"}, None,
     "yscale", ["logit"], ["reverse", "noline", "titlegap", "outergap"]),
    ("xscale log range and off",
     {"xscale": "log range(1000 5000) off extend log1m"},
     None, "xscale", ["log1m"], ["log", "range", "off", "extend"]),
    # Flipped (WP-44 AX-13): orientation() and justification() on an axis
    # title are drawn now (test_axis_titles_p9.py::TestOrientation,
    # ::TestPlacement), so the rows name bexpand, which stays named (D72).
    ("xtitle orientation",
     {"xtitle": "Weight, orientation(vertical) bexpand"}, None,
     "xtitle", ["bexpand"], ["orientation"]),
    ("ytitle size and justification",
     {"ytitle": "Miles, size(large) justification(left) bexpand"}, None,
     "ytitle", ["bexpand"], ["size", "justification"]),
    # Flipped (WP-30 P1.21b): the "xline lstyle noextend" row named
    # noextend; that was wrong because twoway draws it
    # (refline_extent_truth.json E02).  The row is in
    # TestTheHonouredOnesStayQuiet now.
    # Flipped (WP-29 P0.5): axis(2) is honoured now -- the line is drawn
    # on the second axis's range -- so the entry names axis(3), which no
    # layer can use and which a hand-made spec still carries to the note.
    ("yline axis", {"yline": "20 25, lpattern(dash) axis(3)"}, None, "yline",
     ["axis(3)"], ["lpattern"]),
    # WP-28 B3: abbreviations are canonicalised before the honoured check,
    # so a bare "c" is not named beside a "bc" it does not abbreviate.
    # Flipped (WP-31 D3): this row named bc(red); that was wrong because
    # bcolor() is drawn now (with box, as twoway draws it), so the row
    # names orient(), which a Title still cannot draw.
    # Flipped (WP-43 LT-18): orientation() is drawn now (a turned Label);
    # the row names astextbox, which dash does not draw.
    # Flipped (WP-49 basic:PT-12): astextbox is taken in silence on
    # title() -- twoway draws the same picture with it and prints nothing (noted_option_truth.json sub_probes title("T", astextbox))) -- so the row names
    # drawview, which dash does not draw.
    ("title c and bc", {"title": "T, c(red) bc(red) drawview"},
     None, "title", ["drawview"], ["c", "bc"]),
    # Flipped (WP-44 AX-13): orient() is drawn on an axis title now; the
    # row names bexp (bexpand), which stays named (D72).
    ("xtitle orient", {"xtitle": "Weight, orient(vertical) bexp"}, None,
     "xtitle", ["bexp"], ["orient"]),
    ("ytitle axis 3", {"ytitle": "M, axis(3)"}, None, "ytitle",
     ["axis(3)"], []),
]


@pytest.mark.parametrize("name,go,plots,option,named,honoured", SUBOPTIONS,
                         ids=[c[0] for c in SUBOPTIONS])
class TestAnUnimplementedSuboptionIsNamed:
    def test_once_in_both_modes(self, name, go, plots, option, named,
                                honoured):
        _, _, std_w, srv_w = _both(None, go, plots)
        assert std_w == srv_w, (name, std_w, srv_w)
        line = _the_one(std_w, option)
        assert "not implemented and ignored: " in line
        listed = line.split("not implemented and ignored: ", 1)[1].split()
        for tok in named:
            assert listed.count(tok) == 1, (
                f"{name}: {tok} is not named exactly once in {line!r}")
        for tok in honoured:
            assert not [t for t in listed if t.split("(")[0] == tok], (
                f"{name}: the honoured {tok} is named in {line!r}")


class TestTheHonouredOnesStayQuiet:
    @pytest.mark.parametrize("go,plots", [
        ({"legend": "position(6) cols(2) size(small) order(2 1) on"},
         [plot_for("scatter"), plot_for("lfit")]),
        ({"legend": 'label(1 "Cars") rows(1) ring(0) pos(12)'},
         [plot_for("scatter"), plot_for("lfit")]),
        # WP-28 B5: a - row and lastlabel() are drawn, never named.
        ({"legend": 'order(1 - "Note" 2) lastlabel(2 "L")'},
         [plot_for("scatter"), plot_for("lfit")]),
        ({"xlabel": "2000(1000)4000, format(%9.0fc) nogrid labsize(small) "
                    "angle(45)", "ylabel": "#5, grid"}, None),
        ({"xlabel": 'minmax', "ylabel": "none"}, None),
        # G16 (WP-28 S14): valuelabel is drawn, so it is no longer named.
        ({"xlabel": ", valuelabel"}, None),
        # Flipped (WP-30 P1.21b): noextend is drawn (refline_extent_truth
        # .json E02), as lcolor() and lstyle() are.
        ({"xline": "3000, lcolor(red) lstyle(foreground) noextend"}, None),
        ({"xscale": "log", "yscale": "reverse range(10 40)"}, None),
        # WP-30 P1.18a: the axis look is drawn, never named.
        ({"ylabel": ", nolabels noticks labcolor(red) tlength(3) "
                    "tposition(inside) angle(rvertical)",
          "yscale": "off noline lcolor(red) lwidth(thick) lpattern(dash) "
                    "alt titlegap(5)"}, None),
        ({"xtitle": "Weight", "ytitle": "Miles, size(large) color(red)"},
         None),
        ({"xline": "3000, lcolor(red) lpattern(dash) lwidth(thick)",
          "yline": "20 25"}, None),
        # WP-28 B3: every honoured spelling stays quiet, together.
        ({"ytitle": "M, si(large) c(red) prefix"}, None),
        ({"xtitle": "W, axis(1)"}, None),
        # Flipped (WP-49 basic:PT-12): the two ylabel rows that named
        # labelkeepleadingzero; twoway draws the same picture with it.
        ({"ylabel": ", labcolor(red) labelkeepleadingzero"}, None),
        ({"ylabel": "10(10)30, labelkeepleadingzero tlength(3)"}, None),
        # WP-29 P0.5: yline(#, axis(2)) is drawn on the second axis.
        ({"yline": "20 25, axis(2)"},
         [plot_for("scatter"), dict(plot_for("scatter"),
                                    options={"yaxis": "2"})]),
    ])
    def test_no_warning(self, go, plots):
        _, _, std_w, srv_w = _both(None, go, plots)
        assert std_w == srv_w
        assert not [w for w in std_w if "sub-option" in w], std_w


class TestAxisTitlesSplitTheirSuboptions:
    """The text is the text; size() and color() are honoured as the figure
    title already honours them; the rest is named."""

    def test_the_title_is_the_bare_text(self):
        r, doc, _, _ = _both(None, {"xtitle": "Weight, orientation(vertical)"})
        fig = list(r.figures.values())[0]
        assert fig.xaxis[0].axis_label == "Weight"
        srv = [m for m in tp._walk_models(doc)
               if type(m).__name__ == "figure"][0]
        assert srv.xaxis[0].axis_label == "Weight"

    def test_size_and_color_reach_the_axis_title(self):
        r, doc, _, _ = _both(None, {"ytitle": "Miles, size(large) color(red)"})
        fig = list(r.figures.values())[0]
        assert fig.yaxis[0].axis_label == "Miles"
        assert fig.yaxis[0].axis_label_text_color == "#ff0000"
        srv = [m for m in tp._walk_models(doc)
               if type(m).__name__ == "figure"][0]
        assert srv.yaxis[0].axis_label_text_font_size == \
            fig.yaxis[0].axis_label_text_font_size
        assert srv.yaxis[0].axis_label_text_color == "#ff0000"


class TestAFilterIsRefusedAloud:
    """BR-14.2: a security filter may refuse input, but never silently."""

    def _widgets(self, r, doc):
        std = [w.title for w in r.filter_widgets]
        srv = [w.title for w in tp._widgets_of(doc)]
        return std, srv

    # "a; b" and "a || b" too: a ";" or "||" separates filter() groups only
    # outside quotes and parentheses, on the Stata side as well as here
    # (_dash_filter_split), and the help says a label may hold either.
    @pytest.mark.parametrize("label", [
        "R&D __ spend", "open the door", "import duties", "eval sheet",
        "exec summary", "cost ($)", "back\\slash", "Size (in)", "a; b",
        "a || b",
    ])
    def test_a_benign_label_produces_the_widget(self, label):
        r, doc, std_w, srv_w = _both(
            {"filter": f'price, type(range) label("{label}")'})
        std, srv = self._widgets(r, doc)
        assert std == [label] and srv == [label], (label, std, srv, std_w)
        assert not [w for w in std_w if "filter" in w.lower()], std_w
        assert std_w == srv_w

    def test_an_unknown_type_is_named_with_the_accepted_ones(self):
        r, doc, std_w, srv_w = _both({"filter": "price, type(bogus)"})
        std, srv = self._widgets(r, doc)
        assert std == [] and srv == []
        assert std_w == srv_w
        hits = [w for w in std_w if "type(bogus)" in w]
        assert len(hits) == 1, std_w
        for t in ("dropdown", "range", "slider"):
            assert t in hits[0]

    def test_a_variable_not_in_the_data_is_named(self):
        r, doc, std_w, srv_w = _both({"filter": "nosuchvar, type(dropdown)"})
        std, srv = self._widgets(r, doc)
        assert std == [] and srv == []
        assert std_w == srv_w
        assert len([w for w in std_w if "nosuchvar" in w]) == 1, std_w

    @pytest.mark.parametrize("bad", [
        "pr`ice, type(range)", "123bad, type(dropdown)",
        "price, type(range) exclude(g$1)",
    ])
    def test_a_refused_group_is_named(self, bad):
        """A name that is not a name -- the variable's or an exclude()'s
        -- refuses the group, and says so."""
        r, doc, std_w, srv_w = _both({"filter": bad})
        std, srv = self._widgets(r, doc)
        assert std == [] and srv == []
        assert std_w == srv_w
        hits = [w for w in std_w if "filter(" in w and "refused" in w]
        assert len(hits) == 1, std_w

    @pytest.mark.parametrize("spec,tokens", [
        ("price, type(range) $x", ["$x"]),
        ('price, type(range) label("a") \\ b', ["\\", "b"]),
        ("price, type(range) foo(1) bar", ["foo(1)", "bar"]),
    ])
    def test_a_stray_token_is_named_and_the_widget_still_built(self, spec,
                                                               tokens):
        r, doc, std_w, srv_w = _both({"filter": spec})
        std, srv = self._widgets(r, doc)
        assert len(std) == 1 and std == srv
        assert std_w == srv_w
        hits = [w for w in std_w if "filter() sub-option" in w]
        assert len(hits) == 1, std_w
        listed = hits[0].split("ignored: ", 1)[1].split()
        assert listed == tokens

    def test_comma_separated_suboptions_are_the_documented_form(self):
        """filter(foreign, type(dropdown), exclude(g1)): the commas between
        sub-options are separators, not parts of the tokens.  Measured on
        the first shared parser: `type(dropdown),' read as a type of ""
        and the group was refused (test_server's BUG-21e caught it)."""
        import dash_render
        r, doc, std_w, srv_w = _both(
            {"filter": "price, type(range), exclude(g1), label(Price)"})
        std, srv = self._widgets(r, doc)
        assert std == ["Price"] and srv == ["Price"], (std, srv, std_w)
        assert not [w for w in std_w if "filter" in w.lower()], std_w
        assert std_w == srv_w
        got = dash_render._dash_parse_filter_raw(
            "foreign, type(dropdown), exclude(g1) || weight, type(range)")
        assert [(g["varname"], g["type"], g["exclude"]) for g in got] == [
            ("foreign", "dropdown", ["g1"]), ("weight", "range", [])]

    def test_the_semicolon_separates_groups(self):
        """`price; import os' is two groups: a widget for price, and a
        named refusal for the variable `import', which is not in the data.
        The Stata side rejects that command earlier (r(111))."""
        r, doc, std_w, srv_w = _both({"filter": "price; import os"})
        std, srv = self._widgets(r, doc)
        assert std == ["price"] and srv == ["price"]
        assert std_w == srv_w
        assert len([w for w in std_w if "filter(import)" in w]) == 1, std_w
