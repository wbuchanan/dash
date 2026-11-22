"""D80 batch 14 (BUGS.md "clwidth() and clpattern() with a value twoway
cannot read are dropped in silence off the connecting-line types; twoway
prints its class note"): twoway's notes for clcolor(), clstyle(),
clwidth() and clpattern() on the plot types whose connecting line it does
not draw, measured in test/fixtures/cl_note_truth.json
(scripts/extract_cl_note_truth.do).

twoway reads the four on every plot type, and off the types that draw the
connecting line it notes a value its class does not know as it notes it
where it draws the line: once a plot and once a by() panel, each y its own
stylelist element, the value read by its first word, a leading * named
"* <rest>", a number silent -- clwidth(-1) and clwidth(20000), which it
refuses where it draws the line, silent too.  contour and contourline read
clwidth() and clpattern() word by word, each word's note three times, the
word as typed: there they abbreviate clwidths() and clpatterns().
dash.ado hands the four to the renderer for their notes alone
(_dash_fold_cl: ``<option>_unread``, each y its element);
GlyphMapper._cl_unread_notes notes them, and contour's clwidths() and
clpatterns(), and nothing drawn reads the ``_unread`` keys.
"""
import json
import os
import re
import sys
import warnings

import pytest
from bokeh.models import GlyphRenderer

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.dirname(_HERE))

import dash_render as dr  # noqa: E402
import test_mode_parity as tp  # noqa: E402
import test_option_validation as tov  # noqa: E402
import test_style_value_notes as tsv  # noqa: E402
from conftest import render_models  # noqa: E402
from test_abbreviations import _program_body  # noqa: E402
from test_server_layer_defects import plot_for  # noqa: E402

with open(os.path.join(_HERE, "fixtures", "cl_note_truth.json"),
          encoding="utf-8") as _fh:
    T = json.load(_fh)

_ADO = os.path.join(os.path.dirname(_HERE), "dash.ado")
_OPTS = ("clcolor", "clstyle", "clwidth", "clpattern")
_CONTOUR = ("contour", "contourline")
_CI = ("lfitci", "qfitci", "fpfitci", "lpolyci")


def _kept():
    """The types dash.ado keeps the four on (_dash_fold_cl's list)."""
    with open(_ADO, encoding="utf-8") as fh:
        body = _program_body(fh.read(), "_dash_fold_cl")
    return re.search(r'local cl_types "([^"]*)"', body).group(1).split()


_DROPPED = tuple(t for t in T["_meta"]["types_list"] if t not in _kept())


def _keys(ptype, opt, value, y=1):
    """The JSON keys dash.ado writes for *opt*(*value*) on a type it does
    not keep it for: on contour and contourline clwidth() and clpattern()
    are clwidths() and clpatterns(), whole (_dash_contour_split); any
    other its y's stylelist element (the y-th word of these unquoted
    values) as ``<opt>_unread``."""
    if ptype in _CONTOUR and opt in ("clwidth", "clpattern"):
        return {opt + "s": value}
    return {opt + "_unread": value.split()[y - 1]}


def _saved(plots, go=None):
    """The saved page's warnings for *plots* under graph options *go*."""
    _, sp, dp = tov._write(tp._spec(plots, None, go))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        render_models(dr.DashRenderer(sp, dp))
    return sorted(str(w.message) for w in caught)


def _value_of(cmd, opt):
    v = cmd.split(opt + "(", 1)[1]
    return v[:v.index(")")]


class TestTheFixture:

    def test_meta(self):
        m = T["_meta"]
        for k in ("stata_version", "born_date", "dash_commit", "extracted",
                  "source", "keys", "notes"):
            assert m.get(k), k
        assert m["source"] == "scripts/extract_cl_note_truth.do"
        assert len(m["types_list"]) == 44
        assert sorted(o.split("(")[0] for o in m["options"]) == sorted(_OPTS)
        assert len(T["types"]) == 44 * len(m["options"])

    @pytest.mark.parametrize("probe", T["_meta"]["options"])
    def test_one_rule_per_type(self, probe):
        """twoway prints an option's notes the same on every type, but
        twice on the four ci fits and, for clwidth() and clpattern(),
        three times on contour and contourline."""
        rows = {t: T["types"]["%s|%s" % (probe, t)]
                for t in T["_meta"]["types_list"]}
        assert {r["rc"] for r in rows.values()} == {0}, probe
        one = rows["area"]["notes"]
        assert one, probe
        for t, r in rows.items():
            n = 2 if t in _CI else 1
            if t in _CONTOUR and probe in ("clwidth(bogus)",
                                          "clpattern(bogus)"):
                n = 3
            assert r["notes"] == one * n, (probe, t)

    def test_off_the_line_as_on_it(self):
        """On a type that does not draw the connecting line twoway prints
        what it prints on connected, which draws it, for every value but
        the widths it refuses there (-1, 20000)."""
        seen = 0
        for k, row in T["values"].items():
            opt, value, ptype = k.split("|")
            if ptype in ("connected", "lfitci") + _CONTOUR:
                continue
            on = T["values"]["%s|%s|connected" % (opt, value)]
            if on["rc"]:
                assert (opt, value) in (("clwidth", "-1"),
                                        ("clwidth", "20000")), k
                assert row["rc"] == 0 and row["notes"] == [], k
                continue
            assert (row["rc"], row["notes"]) == (0, on["notes"]), k
            seen += 1
        assert seen > 200


# ===========================================================================
# dash: the notes off the connecting-line types
# ===========================================================================

def _type_cases():
    return [pytest.param(o, t, id="%s-%s" % (o, t))
            for o in _OPTS for t in _DROPPED]


class TestEveryDroppedType:

    @pytest.mark.parametrize("opt, ptype", _type_cases())
    def test_twoways_count(self, opt, ptype):
        warns = _saved([plot_for(ptype, _keys(ptype, opt, "bogus"))])
        assert tsv._lines(warns) == sorted(
            T["types"]["%s(bogus)|%s" % (opt, ptype)]["notes"]), warns
        assert not [w for w in warns if "is not a recognised" in w], warns


def _value_cases():
    out = []
    for k in sorted(T["values"]):
        opt, value, ptype = k.split("|")
        if ptype in ("area", "rcap") + _CONTOUR:
            out.append(pytest.param(k, id=k))
    return out


class TestValues:

    @pytest.mark.parametrize("key", _value_cases())
    def test_twoways_notes(self, key):
        """The value read by its first word, a leading * named apart, a
        number silent; contour's width and pattern word by word, each
        three times, the word as typed."""
        opt, _id, ptype = key.split("|")
        row = T["values"][key]
        value = _value_of(row["cmd"], opt)
        warns = _saved([plot_for(ptype, _keys(ptype, opt, value))])
        assert tsv._lines(warns) == sorted(row["notes"]), warns


def _place_cases():
    out = []
    for k in sorted(T["places"]):
        probe, ptype, place = k.split("|")
        if ptype in ("area", "bar", "rcap", "contour") and place in (
                "one", "two_y", "two_plots", "by2", "by2_two_plots") \
                and T["places"][k]["rc"] == 0:
            out.append(pytest.param(probe, ptype, place, id=k))
    return out


def _plots(ptype, keys, place):
    one = plot_for(ptype, dict(keys))
    return {"one": [one], "by2": [one],
            "two_y": [one, plot_for(ptype, {}, yvar="price", seg_y=2)],
            "two_plots": [one, plot_for(ptype, dict(keys), yvar="price")],
            "by2_two_plots": [one, plot_for(ptype, dict(keys),
                                            yvar="price")]}[place]


class TestPlaces:

    @pytest.mark.parametrize("probe, ptype, place", _place_cases())
    def test_twoways_count(self, probe, ptype, place):
        """Once a plot and once a by() panel; two y of one plot once."""
        opt, value = probe[:-1].split("(", 1)
        go = {"by": "foreign"} if place.startswith("by2") else None
        warns = _saved(_plots(ptype, _keys(ptype, opt, value), place), go)
        assert tsv._lines(warns) == sorted(
            T["places"]["%s|%s|%s" % (probe, ptype, place)]["notes"]), warns

    #: One unknown name for each of two y is noted once each y, as twoway
    #: notes it (clwidth(bogus bogus): two copies), a stylelist option's
    #: note keyed by its y (_dash_warn_once each_y, D80 batch 14).
    @pytest.mark.parametrize("key", sorted(
        k for k in T["places"] if k.endswith("|area|two_y_list")))
    def test_each_y_its_element(self, key):
        spec = key.split("|")[0]
        opt, value = spec[:-1].split("(", 1)
        value = value.replace("-", " ")
        plots = [plot_for("area", _keys("area", opt, value, 1)),
                 plot_for("area", _keys("area", opt, value, 2),
                          yvar="price", seg_y=2)]
        warns = _saved(plots)
        assert tsv._lines(warns) == sorted(T["places"][key]["notes"]), warns


#: The order rows dash's renderer prints alone: connect()'s note is
#: dash.ado's, printed as it parses (test_wp49_truth.cscript S3B14-cl-1).
_ORDER = {
    "lcolor+clcolor": {"lcolor": "bogus", "clcolor_unread": "bogus"},
    "clcolor+lcolor": {"lcolor": "bogus", "clcolor_unread": "bogus"},
    "lwidth+clwidth": {"lwidth": "bogus", "clwidth_unread": "bogus"},
    "clwidth+lwidth": {"lwidth": "bogus", "clwidth_unread": "bogus"},
    "lpattern+clpattern": {"lpattern": "bogus",
                           "clpattern_unread": "bogus"},
    "clwidth+clpattern+clcolor": {"clwidth_unread": "bogus",
                                  "clpattern_unread": "bogus",
                                  "clcolor_unread": "bogus"},
    "mcolor+clwidth+msymbol": {"mcolor": "bogus", "msymbol": "bogus",
                               "clwidth_unread": "bogus"},
    "lalign+clpattern": {"lalign": "bogus", "clpattern_unread": "bogus"},
}


class TestBesideOtherNotes:

    @pytest.mark.parametrize("ptype", ("area", "bar"))
    @pytest.mark.parametrize("combo", sorted(_ORDER))
    def test_twoways_lines(self, ptype, combo):
        warns = _saved([plot_for(ptype, dict(_ORDER[combo]))])
        assert tsv._lines(warns) == sorted(
            T["order"]["%s|%s" % (ptype, combo)]["notes"]), warns

    @pytest.mark.parametrize("ptype", ("area", "bar"))
    def test_under_by(self, ptype):
        warns = _saved([plot_for(ptype, {"lwidth": "bogus",
                                         "clwidth_unread": "bogus"})],
                       {"by": "foreign"})
        assert tsv._lines(warns) == sorted(
            T["order"]["%s|by2|lwidth+clwidth" % ptype]["notes"]), warns

    def test_contours_pattern_and_width(self):
        warns = _saved([plot_for("contour", {"clwidths": "bogus",
                                             "clpatterns": "bogus"})])
        assert tsv._lines(warns) == sorted(
            T["order"]["contour|clpattern+clwidth"]["notes"]), warns


class TestBothModes:

    @pytest.mark.parametrize("ptype, opt", (
        ("area", "clwidth"), ("bar", "clcolor"), ("rcap", "clstyle"),
        ("contour", "clpattern"), ("contourline", "clwidth")))
    def test_served_as_saved(self, ptype, opt):
        _, _, std_w, srv_w = tov._both(
            [plot_for(ptype, _keys(ptype, opt, "bogus"))])
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T["types"]["%s(bogus)|%s" % (opt, ptype)]["notes"])


def _glyphs(doc):
    out = []
    for r in doc.select({"type": GlyphRenderer}):
        g = r.glyph
        out.append((type(g).__name__,) + tuple(
            str(getattr(g, a, None)) for a in (
                "line_color", "line_width", "line_dash", "line_alpha",
                "fill_color")))
    return sorted(out)


class TestNeverDrawn:

    @pytest.mark.parametrize("ptype", ("area", "bar", "rcap", "pcarrow",
                                       "contour"))
    def test_the_picture_is_the_plain_one(self, ptype):
        """twoway draws nothing different for the four off the line types
        (_dash_fold_cl), and dash draws nothing from the keys."""
        keys = {"clcolor_unread": "red", "clstyle_unread": "p3",
                "clwidth_unread": "vthick", "clpattern_unread": "dash"}
        _, plain, _, _ = tov._both([plot_for(ptype)])
        _, styled, _, _ = tov._both([plot_for(ptype, keys)])
        assert _glyphs(styled) == _glyphs(plain)


class TestTheAdo:

    def test_the_writer_carries_the_keys(self):
        """dash.ado writes the four keys to the plot's options, each y its
        element, and p() drops them with the rest."""
        with open(_ADO, encoding="utf-8") as fh:
            body = _program_body(fh.read(), "_dash_plot_opts_to_json")
        keys = re.search(r"local _oj_all (.*?)\n    mata:", body, re.S).group(1)
        keys = set(keys.replace("///", " ").split())
        four = {o + "_unread" for o in _OPTS}
        assert four <= keys
        drops = " ".join(re.findall(r'local _dash_p_drops "([^"]*)"', body))
        assert four <= set(drops.replace("`_dash_p_drops'", " ").split())
        pick = re.search(r"local _cl_unread ([^\n]*)", body).group(1).split()
        assert set(pick) == {o + "_unread" for o in _OPTS}


# ===========================================================================
# contourline's lines under colorlines or ccolors() (BUGS.md "contourline
# under colorlines or ccolors() with a clwidths() word it cannot draw fails
# to build its figure; twoway draws the line at its default width")
# ===========================================================================

#: The colour of contourline's two lines, lowest cut first, under each
#: (lines rows, auto, scheme(s2color)).
_LINE_COLOURS = {"colorlines": ("#0000ff", "#00ff00"),
                 "ccolors": ("#ff0000", "#0000ff")}
_LINE_OPTS = {"colorlines": {"colorlines": "colorlines"},
              "ccolors": {"ccolors": "red blue"}, "plain": {}}
_CL_RE = re.compile(r"\b(clwidths?|clpatterns?)\(([^)]*)\)")


def _line_opts(row, mode):
    """The plot options dash.ado writes for a lines row: clwidth() and
    clpattern() are clwidths() and clpatterns() on contour."""
    opts = dict(_LINE_OPTS[mode])
    for name, value in _CL_RE.findall(row["cmd"]):
        opts[name.rstrip("s") + "s"] = value
    return opts


def _line_rows(drawn_only=True):
    out = []
    for k in sorted(T["lines"]):
        mode, _o, ptype = k.split("|")
        row = T["lines"][k]
        if ptype != "contourline" or row["rc"]:
            continue
        if drawn_only and mode == "plain":
            continue
        out.append(pytest.param(k, id=k))
    return out


#: twoway multiplies a name before a *# word by the multiple, the name's
#: style itself, so clwidths(thin *2) draws its thin line and the axes at
#: 11.52 SVG units, twice thin: not this entry's (reported, D80 batch 17).
#: Flipped: the two clwidths(*2 thin) rows were here, drawn 17.28 against
#: twoway's 34.56; dash draws *# at the default times # squared, as
#: twoway does (D80 batch 17, lines *1, *0.5, *1.5, *3, *2 *2).
_LINE_WIDTH_APART = ("colorlines|clwidths(thin-*2)|contourline",)


class TestContourLineWidths:

    @pytest.mark.parametrize("key", [p for p in _line_rows()
                                     if p.values[0] not in _LINE_WIDTH_APART])
    def test_each_line_as_twoway_draws_it(self, key):
        """A word dash cannot draw (bogus, *abc, -1) is the line's default
        width, medium; 0 and 1e400 draw no width; a number up to 10000 is
        that width; a multiple *# the default times # squared, floored at
        0.3 pt (twoway multiplies the default twice: *0.5 3.00, *1 8.64,
        *1.5 19.44, *2 34.56, *3 77.76); under ccolors() too (twoway's
        exported SVG, 720 units an inch: dash's pixels times 7.5)."""
        mode = key.split("|")[0]
        row = T["lines"][key]
        _, widths = dr._dash_contour_line_style(
            _line_opts(row, mode), list(_LINE_COLOURS[mode]), 2)
        for colour, w in zip(_LINE_COLOURS[mode], widths):
            [tw] = [float(s.split()[1]) for s in row["plot_strokes"]
                    if s.split()[0] == colour]
            got = dr.OptionTranslator.translate_lwidth(w) * 7.5
            assert got == pytest.approx(tw, rel=1e-3, abs=0.01), (w, tw)

    def test_a_multiple_after_a_name(self):
        """A *# word after a name is the default times # squared too:
        clwidths(thin *2)'s second line is 34.56 SVG units, as first."""
        row = T["lines"]["colorlines|clwidths(thin-*2)|contourline"]
        _, widths = dr._dash_contour_line_style(
            _line_opts(row, "colorlines"), list(_LINE_COLOURS["colorlines"]),
            2)
        [tw] = [float(s.split()[1]) for s in row["plot_strokes"]
                if s.split()[0] == _LINE_COLOURS["colorlines"][1]]
        got = dr.OptionTranslator.translate_lwidth(widths[1]) * 7.5
        assert got == pytest.approx(tw, rel=1e-3, abs=0.01), (widths, tw)

    def test_a_width_past_the_bound_is_not_drawn_past_it(self):
        """dash.ado refuses clwidths(20000) where twoway does (lines rows
        rc 198); a spec that holds it draws the line at its default."""
        _, widths = dr._dash_contour_line_style(
            {"colorlines": "colorlines", "clwidths": "vthick 20000"},
            ["#0000ff", "#00ff00"], 2)
        assert widths == ["vthick", "medium"]


class TestContourLinesBuild:

    @pytest.mark.parametrize("key", _line_rows(drawn_only=False))
    def test_twoways_notes_both_modes(self, key):
        """The figure is built, saved and served, with twoway's notes."""
        mode = key.split("|")[0]
        row = T["lines"][key]
        _, _, std_w, srv_w = tov._both(
            [plot_for("contourline", _line_opts(row, mode))])
        assert not [w for w in std_w + srv_w if "failed" in w], std_w
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            row["notes"]), std_w
