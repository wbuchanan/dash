"""D80 batch 8: twoway's notes for a colour or style value it cannot read,
measured in test/fixtures/note_class_truth.json
(scripts/extract_note_class_truth.do).

* "An unknown colour on mcolor(), lcolor(), plotregion(color()) or
  graphregion(color()) is noted once; twoway prints its color note twice"
  (TestColour*): twoway prints a plot colour option's note on every one of
  the forty-four plot types, the same on each -- mcolor() and lcolor()
  twice, color() five times, fcolor(), mlcolor(), mfcolor() and
  mlabcolor() once (GlyphMapper._CLASS_NOTE_OPTS) -- each option's copies
  its own, once a plot and once a by() panel; color() of a region
  (plotregion, graphregion, legend(region()), by()'s copies) and a text
  box's bcolor() twice.
* "lpattern(), lwidth(), msymbol(), mlabsize() and mlabposition() with a
  value twoway cannot read print dash's own words; twoway prints its class
  note" (TestClass*): each prints its class's sentence on every type --
  lpattern() twice, lwidth() twice with "linewidth not found in scheme"
  after each copy, msymbol(), mlabsize() and mlabposition() once -- as do
  the neighbours mlwidth(), msangle(), mlabangle(), mlabgap() and
  fintensity() once, and clwidth() and clpattern() once on the types
  dash.ado keeps them for; the value is read by its first word, a leading
  * named "* <rest>", and a number is silent where twoway is silent.
"""
import json
import os
import re
import sys
import warnings

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.dirname(_HERE))

import dash_render as dr  # noqa: E402
import test_mode_parity as tp  # noqa: E402
import test_option_validation as tov  # noqa: E402
import test_style_value_notes as tsv  # noqa: E402
from conftest import render_models  # noqa: E402
from test_server_layer_defects import plot_for  # noqa: E402

with open(os.path.join(_HERE, "fixtures", "note_class_truth.json"),
          encoding="utf-8") as _fh:
    T = json.load(_fh)

#: One type of each family dash draws (test_style_value_notes._FAMILY).
_FAMILY = tsv._FAMILY

#: The plot colour options the fixture measures on every type; bcolor()
#: is acolor() by the time it reaches the renderer (dash.ado).
_COLOUR_OPTS = tuple(p.split("(")[0] for p in T["_meta"]["options"]
                     if "color(" in p and p != "bcolor(bogus)")


def _saved(plots, go=None):
    """The saved page's warnings for *plots* under graph options *go*."""
    _, sp, dp = tov._write(tp._spec(plots, None, go))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    return sorted(str(w.message) for w in caught)


def _opt(probe):
    """``mcolor(bogus)`` as ``("mcolor", "bogus")``."""
    name, value = probe[:-1].split("(", 1)
    return name, value


def _plots(ptype, opts, place):
    """The plots dash.ado writes for *place*: one plot, two y of one plot
    (a stylelist of one element gives the second y nothing; dash.ado marks
    it ``seg_y``), two plots; by() is the graph option (_go)."""
    one = plot_for(ptype, dict(opts))
    return {"one": [one], "by2": [one],
            "two_y": [one, plot_for(ptype, {}, yvar="price", seg_y=2)],
            "two_plots": [one, plot_for(ptype, dict(opts), yvar="price")],
            }[place]


def _go(place, extra=None):
    go = dict(extra or {})
    if place.startswith("by2"):
        go["by"] = "foreign"
    return go or None


class TestTheFixture:

    def test_meta(self):
        m = T["_meta"]
        for k in ("stata_version", "born_date", "dash_commit", "extracted",
                  "source", "keys", "notes"):
            assert m.get(k), k
        assert m["source"] == "scripts/extract_note_class_truth.do"
        assert len(m["types_list"]) == 44
        assert len(T["types"]) == 44 * len(m["options"])

    @pytest.mark.parametrize("probe", T["_meta"]["options"])
    def test_one_rule_per_option(self, probe):
        """twoway prints the same notes for an option on every type, but
        clwidth()'s and clpattern()'s three times on contour and
        contourline."""
        rows = {t: T["types"]["%s|%s" % (probe, t)]
                for t in T["_meta"]["types_list"]}
        assert {r["rc"] for r in rows.values()} == {0}, probe
        if probe.startswith("cl") and probe != "clcolor(bogus)":
            for t in ("contour", "contourline"):
                assert rows.pop(t)["notes"] == rows["scatter"]["notes"] * 3
        assert len({tuple(r["notes"]) for r in rows.values()}) == 1, probe

    def test_the_colour_table_is_the_fixture(self):
        want = "(note:  named style bogus not found in class color, default " \
               "attributes used)"
        for opt, cls, times in dr.GlyphMapper._CLASS_NOTE_OPTS:
            if cls != "color":
                continue
            assert T["types"]["%s(bogus)|scatter" % opt]["notes"] == \
                [want] * times, opt
        # bcolor() is acolor() when it reaches the renderer (dash.ado),
        # and twoway prints bcolor()'s note as often as acolor()'s.
        acolor = {o: n for o, _, n in dr.GlyphMapper._VALUE_NOTE_OPTS}["acolor"]
        assert len(T["types"]["bcolor(bogus)|scatter"]["notes"]) == acolor

    def test_an_options_copies_are_its_own(self):
        """Two colour options with one unknown name print each one's
        copies (combos), once a plot and once a by() panel (repeat)."""
        C = T["combos"]
        n = {o: t for o, _, t in dr.GlyphMapper._CLASS_NOTE_OPTS}
        assert len(C["scatter|mcolor+lcolor"]["notes"]) == \
            n["mcolor"] + n["lcolor"]
        assert len(C["scatter|color+mcolor"]["notes"]) == \
            n["color"] + n["mcolor"]
        assert len(C["scatter|mcolor+mfcolor+mlcolor"]["notes"]) == \
            n["mcolor"] + n["mfcolor"] + n["mlcolor"]
        for k, row in T["repeat"].items():
            probe, _t, place = k.split("|")
            if probe.split("(")[0] not in n:
                continue
            one = len(T["repeat"]["%s|%s|one" % (probe, _t)]["notes"])
            mult = {"one": 1, "two_y": 1, "two_plots": 2, "by2": 2}[place]
            assert len(row["notes"]) == one * mult, k


# ===========================================================================
# The plot colour options: twoway's count on every type and place
# ===========================================================================

def _colour_cases():
    return [pytest.param(o, t, id="%s-%s" % (o, t))
            for o in _COLOUR_OPTS for t in _FAMILY]


class TestColourEveryType:

    @pytest.mark.parametrize("opt, ptype", _colour_cases())
    def test_twoways_count(self, opt, ptype):
        warns = _saved([plot_for(ptype, {opt: "bogus"})])
        assert tsv._lines(warns) == sorted(
            T["types"]["%s(bogus)|%s" % (opt, ptype)]["notes"]), warns

    @pytest.mark.parametrize("opt", ("mcolor", "lcolor", "color"))
    def test_served_as_saved(self, opt):
        _, _, std_w, srv_w = tov._both([plot_for("scatter", {opt: "bogus"})])
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T["types"]["%s(bogus)|scatter" % opt]["notes"])


def _repeat_cases():
    out = []
    for k in sorted(T["repeat"]):
        probe, ptype, place = k.split("|")
        name = probe.split("(")[0]
        if name in _COLOUR_OPTS:
            out.append(pytest.param(probe, ptype, place, id=k))
    return out


class TestColourPlaces:

    @pytest.mark.parametrize("probe, ptype, place", _repeat_cases())
    def test_twoways_count(self, probe, ptype, place):
        name, value = _opt(probe)
        warns = _saved(_plots(ptype, {name: value}, place), _go(place))
        assert tsv._lines(warns) == sorted(
            T["repeat"]["%s|%s|%s" % (probe, ptype, place)]["notes"]), warns

    @pytest.mark.parametrize("key, ptype, opts", (
        ("scatter|mcolor+lcolor", "scatter",
         {"mcolor": "bogus", "lcolor": "bogus"}),
        ("line|mcolor+lcolor", "line", {"mcolor": "bogus", "lcolor": "bogus"}),
        ("scatter|color+mcolor", "scatter",
         {"color": "bogus", "mcolor": "bogus"}),
        ("scatter|mcolor+mlabcolor", "scatter",
         {"mlabel": "make", "mcolor": "bogus", "mlabcolor": "bogus"}),
        ("scatter|mcolor+mfcolor+mlcolor", "scatter",
         {"mcolor": "bogus", "mfcolor": "bogus", "mlcolor": "bogus"}),
        ("scatter|mcolor+lcolor_other", "scatter",
         {"mcolor": "bogus", "lcolor": "other"}),
        ("area|fcolor+lcolor", "area", {"fcolor": "bogus", "lcolor": "bogus"}),
    ))
    def test_two_options_on_one_plot(self, key, ptype, opts):
        warns = _saved([plot_for(ptype, opts)])
        assert tsv._lines(warns) == sorted(T["combos"][key]["notes"]), warns

    @pytest.mark.parametrize("ptype, typed, folded", (
        ("bar", "acolor", {"color": "bogus", "lcolor": "bogus"}),
        ("rcap", "acolor", {"lcolor": "bogus"}),
        ("area", "alcolor", {"lcolor": "bogus"})))
    def test_a_folded_option_is_its_source(self, ptype, typed, folded):
        """dash.ado draws bcolor() as acolor(), and acolor() and alcolor()
        on the fill and line types as color() and lcolor() (WP-32), so the
        layer holds the folded copies too: the note is the typed option's,
        as many times as twoway prints it (bcolor(bogus)|bar: 2, acolor's;
        alcolor once, style_value_note_truth.json)."""
        assert dr._dash_note_folds(dict(folded, **{typed: "bogus"})) == \
            {k: typed for k in folded}
        warns = _saved([plot_for(ptype, dict(folded, **{typed: "bogus"}))])
        n = {o: t for o, _, t in dr.GlyphMapper._VALUE_NOTE_OPTS}[typed]
        if typed == "acolor":
            assert n == len(T["types"]["bcolor(bogus)|%s" % ptype]["notes"])
        assert len(tsv._lines(warns)) == n, warns

    def test_each_copy_is_its_own_text(self):
        """The note channel prints equal texts once: every copy of the
        sentence is numbered (color() under by(foreign) and two plots)."""
        warns = _saved(_plots("scatter", {"color": "bogus"}, "two_plots"),
                       {"by": "foreign"})
        mine = [w for w in warns if "class color" in w]
        assert len(mine) == len(set(mine)) == 20, mine


# ===========================================================================
# The graph's colour options
# ===========================================================================

_GRAPH = (
    ("plotregion(color(bogus))graphregion(color(bogus))",
     {"plotregion": "color(bogus)", "graphregion": "color(bogus)"}),
    ("legend(region(color(bogus)))", {"legend": "region(color(bogus))"}),
    ("legend(region(lcolor(bogus)))", {"legend": "region(lcolor(bogus))"}),
    ("legend(region(fcolor(bogus)))", {"legend": "region(fcolor(bogus))"}),
    ("plotregion(lcolor(bogus))", {"plotregion": "lcolor(bogus)"}),
    ("plotregion(fcolor(bogus))", {"plotregion": "fcolor(bogus)"}),
    ("graphregion(lcolor(bogus))", {"graphregion": "lcolor(bogus)"}),
    ("graphregion(fcolor(bogus))", {"graphregion": "fcolor(bogus)"}),
    ("title(T,boxbcolor(bogus))", {"title": "T, box bcolor(bogus)"}),
    ("title(T,boxbcolor(bogus)fcolor(red))",
     {"title": "T, box bcolor(bogus) fcolor(red)"}),
    ("title(T,boxfcolor(bogus))", {"title": "T, box fcolor(bogus)"}),
    ("note(N,boxbcolor(bogus))", {"note": "N, box bcolor(bogus)"}),
)


class TestGraphColour:

    @pytest.mark.parametrize("key, go", _GRAPH, ids=[k for k, _ in _GRAPH])
    @pytest.mark.parametrize("place", ("one", "two_plots", "by2"))
    def test_twoways_count(self, key, go, place):
        warns = _saved(_plots("scatter", {}, place), _go(place, go))
        assert tsv._lines(warns) == sorted(
            T["graph"]["%s|%s" % (key, place)]["notes"]), warns

    @pytest.mark.parametrize("sub", ("graphregion(color(bogus))",
                                     "plotregion(color(bogus))",
                                     "graphregion(fcolor(bogus))",
                                     "plotregion(lcolor(bogus))"))
    def test_bys_own_regions(self, sub):
        """by()'s copies are the graph's, noted once a graph."""
        warns = _saved([plot_for("scatter")], {"by": "foreign, " + sub})
        assert tsv._lines(warns) == sorted(
            T["by"]["%s|by2" % sub]["notes"]), warns

    @pytest.mark.parametrize("key, go", (
        ("plotregion(color(bogus))graphregion(color(bogus))",
         {"plotregion": "color(bogus)", "graphregion": "color(bogus)"}),
        ("legend(region(color(bogus)))", {"legend": "region(color(bogus))"}),
        ("title(T,boxbcolor(bogus))", {"title": "T, box bcolor(bogus)"})),
        ids=("regions", "legend", "title"))
    def test_served_as_saved(self, key, go):
        _, _, std_w, srv_w = tov._both([plot_for("scatter")], go)
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T["graph"]["%s|one" % key]["notes"])


# ===========================================================================
# The style options: twoway's class sentence and count
# ===========================================================================

#: The style options the fixture measures; clwidth() and clpattern() are
#: asked only where dash.ado keeps them (_dash_fold_cl's types).
_CLASS_OPTS = tuple(p.split("(")[0] for p in T["_meta"]["options"]
                    if "color(" not in p)
_CL_KEPT = ("scatter", "line", "lfit", "lfitci")
_SCHEME = "(note:  linewidth not found in scheme, default attributes used)"


def _class_line(value, cls):
    return "(note:  named style %s not found in class %s, default " \
           "attributes used)" % (value, cls)


def _class_cases():
    out = []
    for o in _CLASS_OPTS:
        for t in (_CL_KEPT if o in ("clwidth", "clpattern") else _FAMILY):
            out.append(pytest.param(o, t, id="%s-%s" % (o, t)))
    return out


def _probe(opt):
    return "%s(%s)" % (opt, "13" if opt == "mlabposition" else "bogus")


class TestClassFixture:

    def test_the_class_table_is_the_fixture(self):
        rows = {o: (c, n) for o, c, n in dr.GlyphMapper._CLASS_NOTE_OPTS}
        for opt in _CLASS_OPTS:
            cls, times = rows[opt]
            value = "13" if opt == "mlabposition" else "bogus"
            one = [_class_line(value, cls)] + (
                [_SCHEME] if cls == "linewidth" else [])
            assert T["types"]["%s|scatter" % _probe(opt)]["notes"] == \
                one * times, opt


class TestClassEveryType:

    @pytest.mark.parametrize("opt, ptype", _class_cases())
    def test_twoways_count(self, opt, ptype):
        value = _opt(_probe(opt))[1]
        warns = _saved([plot_for(ptype, {opt: value})])
        assert tsv._lines(warns) == sorted(
            T["types"]["%s|%s" % (_probe(opt), ptype)]["notes"]), warns
        assert not [w for w in warns if "is not a recognised" in w], warns

    @pytest.mark.parametrize("opt", ("lwidth", "mlabposition", "msymbol"))
    def test_served_as_saved(self, opt):
        value = _opt(_probe(opt))[1]
        _, _, std_w, srv_w = tov._both([plot_for("scatter", {opt: value})])
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T["types"]["%s|scatter" % _probe(opt)]["notes"])
        assert not [w for w in std_w + srv_w if "is not a recognised" in w]


#: Each style option's probe plot (extract_note_class_truth.do's values).
_VALUE_PLOT = {"lwidth": ("line", {}), "lpattern": ("line", {}),
               "msymbol": ("scatter", {}), "mlwidth": ("scatter", {}),
               "msangle": ("scatter", {}), "fintensity": ("bar", {}),
               "clwidth": ("connected", {}), "clpattern": ("connected", {}),
               "mlabsize": ("scatter", {"mlabel": "make"}),
               "mlabposition": ("scatter", {"mlabel": "make"}),
               "mlabangle": ("scatter", {"mlabel": "make"}),
               "mlabgap": ("scatter", {"mlabel": "make"})}
#: dash.ado refuses these, r(198), before the renderer reads them, where
#: twoway draws them (reported, not this entry's).
_ADO_REFUSES = ("lwidth|1e400", "mlabsize|1e400", "mlabposition|1e400",
                "mlabangle|1e400")


def _value_cases():
    out = []
    for k, row in sorted(T["values"].items()):
        parts = k.split("|")
        if parts[0] not in _VALUE_PLOT or row["rc"] or k in _ADO_REFUSES:
            continue
        # Flipped (D80 batch 14): the bogus-bogus rows are asked too, each
        # y's own copies, since a stylelist's note became each y's
        # (note_count_truth.json stylelist); they were left out as another
        # entry's.
        out.append(pytest.param(k, id=k))
    return out


class TestClassValues:

    @pytest.mark.parametrize("key", _value_cases())
    def test_twoways_count(self, key):
        """The value is read by its first word -- each y its own element,
        as dash.ado hands it -- a leading * named "* <rest>", and a
        number twoway reads in silence is silent."""
        parts = key.split("|")
        opt = parts[0]
        ptype, extra = _VALUE_PLOT[opt]
        if len(parts) == 3:
            e1, e2 = parts[2].split("-")
            plots = [plot_for(ptype, dict(extra, **{opt: e1})),
                     plot_for(ptype, dict(extra, **{opt: e2}), yvar="price",
                              seg_y=2)]
        else:
            value = T["values"][key]["cmd"].split(opt + "(", 1)[1]
            value = value[:value.rindex(")")]
            # Flipped (suite fix, 21nov2026): the one y is handed its
            # element, the bare list's first word, as dash.ado hands it
            # (_dash_stylelist_pick); a value with a blank reaching the
            # renderer is a quoted element, which twoway names whole
            # (note_value_truth.json quoted, TestQuotedElement).
            value = (value.split() or [value])[0]
            plots = [plot_for(ptype, dict(extra, **{opt: value}))]
        warns = _saved(plots)
        assert tsv._lines(warns) == sorted(T["values"][key]["notes"]), warns
        assert not [w for w in warns if "is not a recognised" in w], warns


with open(os.path.join(_HERE, "fixtures", "note_value_truth.json"),
          encoding="utf-8") as _fh:
    V = json.load(_fh)


class TestQuotedElement:
    """A stylelist element given in quotes keeps its blanks: dash.ado hands
    a y its element (_dash_stylelist_pick), so a value with a blank in it
    is one quoted element, which twoway names whole -- msymbol("bogus
    other") and lwidth("bogus other") name "bogus other", the bare
    msymbol(bogus other) "bogus", its first element
    (note_value_truth.json quoted, scripts/extract_note_value_truth.do).
    S3 batch 8 (33331fe2) named a quoted element by its first word."""

    #: the element dash.ado hands the one y, per row.
    _ELEM = {"quoted": "bogus other", "bare": "bogus"}

    @pytest.mark.parametrize("key", sorted(V["quoted"]))
    def test_twoways_name(self, key):
        opt, form = key.split("|")
        ptype = "line" if opt == "lwidth" else "scatter"
        warns = _saved([plot_for(ptype, {opt: self._ELEM[form]})])
        assert tsv._lines(warns) == sorted(V["quoted"][key]["notes"]), warns

    def test_smcl_is_named_whole_and_inert(self):
        """NC-06's value: the whole element, its braces shown as text."""
        warns = _saved([plot_for("scatter",
                                 {"msymbol": "{stata display 999:x}"})])
        hits = [w for w in warns if "class symbol" in w]
        assert len(hits) == 1, warns
        assert "named style {stata display 999:x} not found" in hits[0], hits


def _class_repeat_cases():
    out = []
    R = json.load(open(os.path.join(_HERE, "fixtures",
                                    "note_repeat_truth.json"),
                       encoding="utf-8"))["repeat"]
    for k in sorted(R):
        probe, place = k.split("|")
        if probe in ("lpattern(bogus)", "lwidth(bogus)", "msymbol(bogus)",
                     "mlabsize(bogus)", "mlabposition(13)") and place in (
                         "one", "two_y", "two_plots", "by2",
                         "by2_two_plots"):
            out.append(pytest.param(probe, place, R[k]["notes"],
                                    id="repeat-" + k))
    return out


class TestClassPlaces:

    @pytest.mark.parametrize("probe, place, notes", _class_repeat_cases())
    def test_note_repeat_truth(self, probe, place, notes):
        """Once a plot and once a by() panel (note_repeat_truth.json
        repeat, batch 7's measurement of these five)."""
        name, value = _opt(probe)
        ptype = "line" if name in ("lpattern", "lwidth") else "scatter"
        extra = {"mlabel": "make"} if name.startswith("mlab") else {}
        o = dict(extra, **{name: value})
        plots = {"one": [plot_for(ptype, o)],
                 "two_y": [plot_for(ptype, o),
                           plot_for(ptype, dict(extra), yvar="price",
                                    seg_y=2)],
                 "two_plots": [plot_for(ptype, o),
                               plot_for(ptype, dict(o), yvar="price")],
                 }[place.replace("by2_", "").replace("by2", "one")]
        go = {"by": "foreign"} if place.startswith("by") else None
        warns = _saved(plots, go)
        assert tsv._lines(warns) == sorted(notes), warns

    @pytest.mark.parametrize("key", sorted(
        k for k in T["repeat"] if k.split("(")[0] in _CLASS_OPTS))
    def test_note_class_truth(self, key):
        probe, ptype, place = key.split("|")
        name, value = _opt(probe)
        warns = _saved(_plots(ptype, {name: value}, place), _go(place))
        assert tsv._lines(warns) == sorted(T["repeat"][key]["notes"]), warns

    @pytest.mark.parametrize("key, ptype, opts", (
        ("line|lwidth+lpattern+lcolor", "line",
         {"lwidth": "bogus", "lpattern": "bogus", "lcolor": "bogus"}),
        ("scatter|msymbol+mlabsize+mlabposition+mlabcolor", "scatter",
         {"mlabel": "make", "msymbol": "bogus", "mlabsize": "bogus",
          "mlabposition": "13", "mlabcolor": "bogus"}),
        ("scatter|mcolor+msymbol+lwidth", "scatter",
         {"mcolor": "bogus", "msymbol": "bogus", "lwidth": "bogus"}),
        ("line|lpattern+lwidth+msymbol", "line",
         {"lpattern": "bogus", "lwidth": "bogus", "msymbol": "bogus"}),
    ))
    def test_several_options_on_one_plot(self, key, ptype, opts):
        warns = _saved([plot_for(ptype, opts)])
        assert tsv._lines(warns) == sorted(T["combos"][key]["notes"]), warns

    def test_a_width_alwidth_handed_over_is_alwidths(self):
        """dash.ado folds alwidth() onto lwidth() on the fill, line and
        paired types: the note is alwidth()'s, once with its scheme line
        (style_value_note_truth.json alwidth(bogus)|bar)."""
        warns = _saved([plot_for("bar", {"alwidth": "bogus",
                                         "lwidth": "bogus"})])
        assert tsv._lines(warns) == sorted(
            tsv.T["probes"]["alwidth(bogus)|bar"]["notes"]), warns
