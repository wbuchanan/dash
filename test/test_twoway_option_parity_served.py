"""The served application's tests of test_twoway_option_parity.py.

Split from test_twoway_option_parity.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_twoway_option_parity.py.
"""
import pytest  # noqa: F401

import test_twoway_option_parity as _src
from split_helpers import helpers_of
from twoway_option_parity_helpers import _DF, _both, _figures
from test_twoway_option_parity import (
    _CI_TYPES,
    _CL_TYPES,
    _MLS,
    _decoded_document_blob,
    _glyphs,
    _hex,
    _labelset,
    _mls_center,
    _one_line,
    _texts,
    dr,
    math,
    plot_for,
    tp)


def test_mlabformat_g_is_honoured_in_both_modes():
    """GAPS2 E3/G6, WP-28 S12: every f/g/e format is written as Stata
    writes it; %9.3g was named and dropped before."""
    r, doc, s1, v1 = _both(
        [plot_for("scatter", {"mlabel": "mpg", "mlabformat": "%9.3g"})])
    assert s1 == v1 and not s1, s1
    want = [dr._dash_fmt_text(float(v), "%9.3g") for v in _DF["mpg"]]
    for fig in _figures(r, doc):
        assert _texts(_labelset(fig)) == want


@pytest.mark.parametrize("ptype", _CL_TYPES + _CI_TYPES)
def test_the_triple_styles_the_line_in_both_modes(ptype):
    opts = {"clcolor": "red", "clpattern": "dash", "clwidth": "vthick"}
    r, doc, std_w, srv_w = _both([plot_for(ptype, opts)])
    assert std_w == srv_w, (std_w, srv_w)
    assert not [w for w in std_w if "clcolor" in w or "clwidth" in w
                or "clpattern" in w], std_w
    for fig in _figures(r, doc):
        g = _one_line(fig)
        assert g.line_color.lower() == _hex("red"), (ptype, g.line_color)
        assert g.line_width == pytest.approx(
            dr.OptionTranslator.translate_lwidth("vthick"))
        assert list(g.line_dash) == list(
            dr.OptionTranslator.translate_lpattern("dash"))


@pytest.mark.parametrize("ptype", _CI_TYPES)
def test_on_a_ci_type_the_band_is_untouched(ptype):
    """clcolor() styles the fit line; the band keeps the scheme's fill."""
    r0, d0, _, _ = _both([plot_for(ptype)])
    r1, d1, _, _ = _both([plot_for(ptype, {"clcolor": "red"})])
    for (a, b) in zip(_figures(r0, d0), _figures(r1, d1)):
        fa = [g.fill_color for g in _glyphs(a, "VArea")]
        fb = [g.fill_color for g in _glyphs(b, "VArea")]
        assert fa and fa == fb, (fa, fb)


def test_on_connected_the_markers_are_untouched():
    """twoway: connected ..., clcolor(red) clwidth(vthick) restyles the line
    alone -- the markers are the ones drawn with no option at all."""
    r0, d0, _, _ = _both([plot_for("connected")])
    r1, d1, _, _ = _both([plot_for("connected", {"clcolor": "red",
                                                 "clwidth": "vthick"})])
    for (a, b) in zip(_figures(r0, d0), _figures(r1, d1)):
        ma, mb = _glyphs(a, "Scatter"), _glyphs(b, "Scatter")
        assert ma and len(ma) == len(mb)
        for x, y in zip(ma, mb):
            assert (x.line_color, x.line_width, x.fill_color) == \
                (y.line_color, y.line_width, y.fill_color)
        assert _one_line(b).line_color.lower() == _hex("red")


@pytest.mark.parametrize("options,want", [
    ({"lcolor": "red", "clcolor": "blue"}, "blue"),
    ({"clcolor": "blue", "lcolor": "red"}, "blue"),
    ({"color": "green", "clcolor": "blue"}, "blue"),
])
def test_precedence_in_both_modes(options, want):
    r, doc, std_w, srv_w = _both([plot_for("line", options)])
    assert std_w == srv_w
    for fig in _figures(r, doc):
        assert _one_line(fig).line_color.lower() == _hex(want)


def test_a_bad_clcolor_is_named_once_in_both_modes():
    _, _, std_w, srv_w = _both([plot_for("line", {"clcolor": "notacolour"})])
    assert std_w == srv_w
    # Flipped (18oct2026): the note is twoway's, naming the colour.
    hits = [w for w in std_w if "named style notacolour not found in class "
            "color" in w]
    assert len(hits) == 1, std_w


@pytest.mark.parametrize("raw,deg", [
    ("45", 45.0), ("vertical", 90.0), ("rvertical", 270.0),
    ("forty_five", 45.0), ("-30", -30.0),
])
def test_mlabangle_rotates_the_labels_in_both_modes(raw, deg):
    r, doc, std_w, srv_w = _both(
        [plot_for("scatter", {"mlabel": "make", "mlabangle": raw})])
    assert std_w == srv_w and not std_w, (std_w, srv_w)
    for fig in _figures(r, doc):
        ls = _labelset(fig)
        assert float(ls.angle) == pytest.approx(math.radians(deg))
        assert ls.angle_units == "rad"


def test_no_mlabangle_draws_horizontal_labels():
    r, doc, _, _ = _both([plot_for("scatter", {"mlabel": "make"})])
    for fig in _figures(r, doc):
        assert float(_labelset(fig).angle) == 0.0


@pytest.mark.parametrize("raw", ["Vertical", "400", "abc"])
def test_a_bad_mlabangle_is_named_and_drawn_horizontal(raw):
    """twoway notes an unknown name and draws horizontal; a number outside
    -360..360 dash.ado refuses where twoway does, and a spec that carries
    one anyway draws horizontal (in silence since D80 batch 8)."""
    r, doc, std_w, srv_w = _both(
        [plot_for("scatter", {"mlabel": "make", "mlabangle": raw})])
    assert std_w == srv_w
    # Flipped (D80 batch 8): twoway's anglestyle sentence, once, for a
    # name (note_class_truth.json types mlabangle(bogus)|scatter); a number
    # it never names in that class -- 400 it refuses (values
    # mlabangle|400, r(198)) or, on pcarrow, prints its textangle line
    # alone (test_wp47_truth.cscript Q4706-6) -- so a spec carrying 400
    # draws horizontal in silence.
    assert std_w == ([] if raw == "400" else [
        f"dash: named style {raw} not found in class anglestyle, default "
        "attributes used"]), std_w
    for fig in _figures(r, doc):
        assert float(_labelset(fig).angle) == 0.0


def test_mlabangle_reaches_every_layer_that_labels():
    """rcapsym labels both of its ends -- one LabelSet each -- as twoway
    does (test_marker_label_parity.py), and the angle reaches both."""
    for ptype in ("connected", "bar", "dropline", "rcapsym"):
        r, doc, std_w, srv_w = _both(
            [plot_for(ptype, {"mlabel": "make", "mlabangle": "45"})])
        assert std_w == srv_w
        for fig in _figures(r, doc):
            sets = [x for x in _mls_center(fig) if isinstance(x, _MLS)]
            assert len(sets) == (2 if ptype == "rcapsym" else 1), ptype
            for ls in sets:
                assert float(ls.angle) == pytest.approx(
                    math.radians(45)), ptype


@pytest.mark.parametrize("var,fmt,first_two", [
    ("mpg", "%9.2f", ["22.00", "17.00"]),
    ("price", "%9.1fc", ["4,099.0", "4,749.0"]),
    ("price", "%9.2e", ["4.10e+03", "4.75e+03"]),
    ("weight", "%9.0fc", ["2,930", "3,350"]),
    ("mpg", "%-9.1f", ["22.0", "17.0"]),
])
def test_mlabformat_formats_numeric_labels_in_both_modes(var, fmt, first_two):
    r, doc, std_w, srv_w = _both(
        [plot_for("scatter", {"mlabel": var, "mlabformat": fmt})])
    assert std_w == srv_w and not std_w, (std_w, srv_w)
    for fig in _figures(r, doc):
        assert _texts(_labelset(fig))[:2] == first_two


def test_mlabformat_changes_nothing_on_a_string_variable():
    r0, d0, _, _ = _both([plot_for("scatter", {"mlabel": "make"})])
    r1, d1, s1, v1 = _both(
        [plot_for("scatter", {"mlabel": "make", "mlabformat": "%9.2f"})])
    assert s1 == v1 and not s1, s1
    for a, b in zip(_figures(r0, d0), _figures(r1, d1)):
        assert _texts(_labelset(a)) == _texts(_labelset(b)) == list(_DF["make"])


def test_mlabformat_changes_nothing_on_a_value_labelled_variable():
    """twoway draws a value-labelled variable's labels whatever the format
    (measured: foreign with mlabformat(%9.2f) is the picture without it)."""
    r0, d0, _, _ = _both([plot_for("scatter", {"mlabel": "foreign"})])
    r1, d1, s1, v1 = _both(
        [plot_for("scatter", {"mlabel": "foreign", "mlabformat": "%9.2f"})])
    assert s1 == v1 and not s1, s1
    for a, b in zip(_figures(r0, d0), _figures(r1, d1)):
        assert _texts(_labelset(a)) == _texts(_labelset(b))


# GAPS2 E3/G6, WP-28 S12: %9.3g is now honoured (see
# test_mlabformat_g_is_honoured_in_both_modes), so it left this list.
@pytest.mark.parametrize("fmt", ["abc", "%td", "%12s"])
def test_a_format_dash_does_not_reproduce_is_named(fmt):
    r0, d0, _, _ = _both([plot_for("scatter", {"mlabel": "mpg"})])
    r1, d1, s1, v1 = _both(
        [plot_for("scatter", {"mlabel": "mpg", "mlabformat": fmt})])
    assert s1 == v1
    assert s1 == [f"dash: mlabformat({fmt}) is not a display format dash "
                  f"reproduces; the labels are drawn without it."], s1
    for a, b in zip(_figures(r0, d0), _figures(r1, d1)):
        assert _texts(_labelset(a)) == _texts(_labelset(b))


def test_two_layers_label_one_variable_in_two_formats():
    """The saved page shares one source: a cached label column keyed by the
    variable alone would give the second layer the first layer's format."""
    r, doc, std_w, srv_w = _both([
        plot_for("scatter", {"mlabel": "mpg", "mlabformat": "%9.2f"}),
        plot_for("scatter", {"mlabel": "mpg", "mlabformat": "%9.1f"}),
    ])
    assert std_w == srv_w
    for fig in _figures(r, doc):
        sets = [x for x in _mls_center(fig) if isinstance(x, _MLS)]
        assert sorted(_texts(s)[0] for s in sets) == ["22.0", "22.00"]


def test_mlabformat_on_a_line_layer_in_both_modes():
    r, doc, std_w, srv_w = _both(
        [plot_for("connected", {"mlabel": "mpg", "mlabformat": "%9.1f"})])
    assert std_w == srv_w
    for fig in _figures(r, doc):
        assert "22.0" in _texts(_labelset(fig))


class TestAdversarialTwowayOptions(helpers_of(_src.TestAdversarialTwowayOptions)):
    # ---- injection: markup or code in a value -----------------------------
    @pytest.mark.parametrize("key,value", [
        ("mlabformat", "</script><script>alert(1)</script>"),
        ("mlabangle", "45); import os; os.system('x')"),
        ("mlabangle", "{bf:45}"),
    ])
    def test_markup_in_a_value_is_named_as_text_and_never_drawn(self, key,
                                                              value):
        opts = {"mlabel": "mpg", key: value}
        r, doc, std_w, srv_w = _both([plot_for("scatter", opts)])
        assert std_w == srv_w and len(std_w) == 1, std_w
        page = tp._standalone_page(tp._spec([plot_for("scatter", opts)]))[2]
        # The page-string search `"<script>alert(1)" not in page' could never
        # fail: Bokeh HTML-escapes the document JSON on the way into the page
        # (bokeh/embed/elements.py), so a raw "<script>" never reaches it,
        # and two of the three payloads do not even contain that needle
        # (24sep2026).  The security property is read on the DECODED
        # document instead -- json.loads reverses Bokeh's escaping, so a
        # payload that had reached any model would be a raw string there --
        # and the decode is its own positive control: it must reconstruct
        # the Scatter this graph draws, or it proves nothing.
        blob = _decoded_document_blob(page)
        assert "Scatter" in blob, (
            "the page's Bokeh document did not decode; the absence check "
            "below would be vacuous"
        )
        assert value not in blob, (
            f"the payload {value!r} survived into the served document"
        )
        assert "<script>alert(1)" not in blob and "os.system" not in blob
        for fig in _figures(r, doc):
            ls = _labelset(fig)
            assert float(ls.angle) == 0.0
            assert all(not isinstance(t, str) or "<" not in t
                       for t in _texts(ls))
