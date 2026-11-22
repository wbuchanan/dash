"""D80 batch 14: a number past Stata's double range, measured in
test/fixtures/big_values_truth.json (scripts/extract_big_values_truth.do).

"lwidth(1e400), mlabsize(1e400) and mlabposition(1e400) are refused r(198);
twoway draws them": twoway reads 1e400, -1e400 and -1e308 as missing and
draws a size, width, gap, intensity or label angle as 0, in silence, and a
clock position after its clockdir note at 12; 1e308 it refuses on most of
them ("invalid syntax") and draws as 0 on mlabsize(), fintensity(),
legend(size()) and labgap(); msangle() and an axis label's angle() it
refuses ("symbolangle"/"textangle must be between -360.000 and
360.000"), jitter(1e400) is "unrecognized command", r(199), and
jitter(-1e400) "invalid syntax".

* TestTheTable: dash_parse.mata's _dash_tw_value_tab() (generated from the
  fixture too) holds twoway's rc and line for each value twoway refuses on
  a plot option and none for a value it draws.
* TestTheRenderer: a graph option's size, width or gap past the double
  range is drawn as the option at 0, without a note, where twoway draws
  it; a title's clock position at 12.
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
from conftest import render_models  # noqa: E402
from test_server_layer_defects import plot_for  # noqa: E402

with open(os.path.join(_HERE, "fixtures", "big_values_truth.json"),
          encoding="utf-8") as _fh:
    T = json.load(_fh)

#: The class dash.ado gives each value past the double range.
_CLASS = {"1e400": "inf", "-1e400": "ninf", "1e308": "huge",
          "-1e308": "nhuge"}

#: The fixture's plot groups: (option, plot type).
_PLOT = {"msize": ("msize", "scatter"), "mlabsize": ("mlabsize", "scatter"),
         "mlabgap": ("mlabgap", "scatter"),
         "mlabposition": ("mlabposition", "scatter"),
         "mlabangle": ("mlabangle", "scatter"),
         "mlwidth": ("mlwidth", "scatter"), "msangle": ("msangle", "scatter"),
         "lwidth": ("lwidth", "line"), "lwidth_scatter": ("lwidth", "scatter"),
         "clwidth": ("clwidth", "connected"), "alwidth": ("alwidth", "lfitci"),
         "fintensity": ("fintensity", "bar"), "jitter": ("jitter", "scatter"),
         "rcapsym_msize": ("msize", "rcapsym"),
         "pcarrow_msize": ("msize", "pcarrow"),
         "pcarrow_mlabangle": ("mlabangle", "pcarrow"),
         "line_msangle": ("msangle", "line"),
         "line_mlwidth": ("mlwidth", "line"),
         "line_mlabangle": ("mlabangle", "line")}


def _table():
    with open(os.path.join(os.path.dirname(_HERE), "dash_parse.mata"),
              encoding="utf-8") as fh:
        mata = fh.read()
    body = mata[mata.index("// BEGIN tw_value"):mata.index("// END tw_value")]
    return re.findall(r't = t \\ \("([^"]*)", "([^"]*)", "([^"]*)", '
                      r'"([^"]*)", "([^"]*)"\)', body)


def _lookup(rows, opt, ptype, cls):
    """_dash_tw_value_msg's row: one naming *ptype* wins over a "*" row."""
    star = None
    for o, types, c, rc, line in rows:
        if o != opt or c != cls:
            continue
        if types == "*":
            star = star or (rc, line)
        elif ptype in types.split("|"):
            return (rc, line)
    return star


class TestTheTable:
    def test_twoways_answer_for_each_value(self):
        rows = _table()
        seen = 0
        for grp, (opt, ptype) in sorted(_PLOT.items()):
            for v, cls in _CLASS.items():
                p = T[grp][v]
                got = _lookup(rows, opt, ptype, cls)
                if p["rc"]:
                    assert got == (str(p["rc"]), p["message"]), (grp, v, got)
                else:
                    assert got is None, (grp, v, got)
                seen += 1
        assert seen == 4 * len(_PLOT)


def _fingerprint(model):
    """Every model under *model*, its set properties, references by type."""
    out = []
    for m in model.references():
        props = []
        for k, v in m.properties_with_values(include_defaults=False).items():
            if k in ("id", "name", "tags", "code", "args",
                     "js_property_callbacks", "js_event_callbacks",
                     "subscribed_events"):
                continue
            if hasattr(v, "references"):
                v = type(v).__name__
            elif isinstance(v, (list, tuple)):
                v = [type(x).__name__ if hasattr(x, "references") else x
                     for x in v]
            elif isinstance(v, dict):
                v = {kk: (type(x).__name__ if hasattr(x, "references")
                          else x) for kk, x in v.items()}
            props.append((k, repr(v)))
        out.append((type(m).__name__, tuple(sorted(props))))
    return sorted(out)


def _saved(plots, go):
    """(fingerprint of the saved figure, its warnings)."""
    _, sp, dp = tov._write(tp._spec(plots, None, go))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    return (_fingerprint(list(r.figures.values())[0]),
            sorted(str(w.message) for w in caught))


#: The fixture's graph groups the renderer reads: (plots, value -> graph
#: options).
_ONE = [plot_for("scatter")]
_GRAPH = {
    "title_size": (_ONE, lambda v: {"title": "T, size(%s)" % v}),
    "xtitle_size": (_ONE, lambda v: {"xtitle": "X, size(%s)" % v}),
    "title_box_lwidth": (_ONE, lambda v: {"title": "T, box lwidth(%s)" % v}),
    "xlabel_labsize": (_ONE, lambda v: {"xlabel": ", labsize(%s)" % v}),
    "xlabel_labgap": (_ONE, lambda v: {"xlabel": ", labgap(%s)" % v}),
    "xlabel_tlength": (_ONE, lambda v: {"xlabel": ", tlength(%s)" % v}),
    "xlabel_tlwidth": (_ONE, lambda v: {"xlabel": ", tlwidth(%s)" % v}),
    "ylabel_glwidth": (_ONE, lambda v: {"ylabel": ", glwidth(%s)" % v}),
    "xscale_lwidth": (_ONE, lambda v: {"xscale": "lwidth(%s)" % v}),
    "plotregion_lwidth": (_ONE, lambda v: {"plotregion": "lwidth(%s)" % v}),
    "yline_lwidth": (_ONE, lambda v: {"yline": "20, lwidth(%s)" % v}),
    "text_size": (_ONE, lambda v: {"text": '20 3000 "A", size(%s)' % v}),
    "legend_size": ([plot_for("scatter"), plot_for("scatter")],
                    lambda v: {"legend": "size(%s)" % v}),
    "title_position": (_ONE, lambda v: {"title": "T, position(%s)" % v}),
}


#: The one value twoway draws and draws as neither 0 nor 12: a tick of
#: length 1e308 (equal_to empty; not taken here, BUGS.md).
_NOT_ALIKE = {("xlabel_tlength", "1e308")}


def _drawn_alike():
    """(group, value, the value twoway draws it as) for every value past
    the double range that twoway draws as the group's 0 or 12."""
    out = []
    for grp in sorted(_GRAPH):
        for v in _CLASS:
            p = T[grp][v]
            if p["rc"]:
                continue
            ref = "12" if "position" in grp else "0"
            if (grp, v) in _NOT_ALIKE:
                assert ref not in p["equal_to"], (grp, v)
                continue
            assert ref in p["equal_to"], (grp, v, p["equal_to"])
            out.append((grp, v, ref))
    return out


class TestTheRenderer:
    @pytest.mark.parametrize("grp,value,ref", _drawn_alike(),
                             ids=lambda x: str(x))
    def test_drawn_as_twoway_draws_it(self, grp, value, ref):
        plots, go = _GRAPH[grp]
        fp_ref, _ = _saved(plots, go(ref))
        fp, warns = _saved(plots, go(value))
        assert not [w for w in warns if value in w], warns
        assert fp == fp_ref

    @pytest.mark.parametrize("fn", ["translate_msize", "translate_lwidth"])
    @pytest.mark.parametrize("value", ["1e400", "-1e400", "1e308", "-1e308"])
    def test_the_translators_read_it_as_0(self, fn, value):
        assert getattr(dr.OptionTranslator, fn)(value) == 0.0

    @pytest.mark.parametrize("value", sorted(_CLASS))
    def test_a_marker_label_position_is_noted_and_drawn_at_12(self, value):
        # dash.ado passes mlabposition() through as typed; twoway notes it
        # once in its clockdir sentence and draws the labels at 12
        # (big_values_truth.json mlabposition: equal_to 12), in both modes.
        assert "12" in T["mlabposition"][value]["equal_to"]
        assert len(T["mlabposition"][value]["notes"]) == 1
        lab = {"mlabel": "make"}
        fp_ref, _ = _saved([plot_for("scatter", dict(lab, mlabposition="12"))],
                           None)
        fp, _ = _saved([plot_for("scatter", dict(lab, mlabposition=value))],
                       None)
        assert fp == fp_ref
        _, _, std_w, srv_w = tov._both(
            [plot_for("scatter", dict(lab, mlabposition=value))])
        for warns in (std_w, srv_w):
            assert tov._class_count(warns, value, "clockdir") == 1, warns


# ---- legend(position()) that twoway's clockdir cannot read (S3 batch 17) ---

#: The legend_position values twoway notes in its clockdir sentence twice
#: and draws as legend(position(12)) (big_values_truth.json
#: legend_position: 1e400, -1e400, 1e308, -1e308, 1e300 and 13, each
#: equal_to 12).
_LEGEND_UNREAD = sorted(
    v for v, p in T["legend_position"].items()
    if v not in ("default", "12") and "12" in p["equal_to"])


def _legend_sig(fig):
    """The legend's side, place and the room the figure leaves for it."""
    import test_style_words as tsw
    return (tsw._sig(fig), fig.min_border_left, fig.min_border_right,
            fig.min_border_top, fig.min_border_bottom)


class TestTheLegendClock:
    def test_the_fixture_draws_each_at_12(self):
        assert _LEGEND_UNREAD == ["-1e308", "-1e400", "13", "1e300",
                                  "1e308", "1e400"]
        for v in _LEGEND_UNREAD:
            p = T["legend_position"][v]
            assert p["rc"] == 0 and len(p["notes"]) == 2, (v, p)
            assert all(n == "(note:  named style %s not found in class "
                       "clockdir, default attributes used)" % v
                       for n in p["notes"]), p["notes"]
        # A readable position is drawn where it says.
        assert "12" not in T["legend_position"]["6"]["equal_to"]
        assert "12" not in T["legend_position"]["0"]["equal_to"]

    @pytest.mark.parametrize("mode", ("saved", "served"))
    @pytest.mark.parametrize("value", _LEGEND_UNREAD)
    def test_an_unread_position_is_drawn_at_12(self, value, mode):
        import test_style_words as tsw
        plots = [tp._sc(), tp.plot_for("scatter", yvar="price")]
        f12, _ = tsw._figs(mode, {"legend": "position(12)"}, plots)
        fv, _ = tsw._figs(mode, {"legend": "position(%s)" % value}, plots)
        assert _legend_sig(fv) == _legend_sig(f12), value

    @pytest.mark.parametrize("raw,clock", [
        (None, None), ("", None), ("0", 0), ("6", 6), ("12", 12), ("3", 3),
        (" 9 ", 9), ("top", 12), ("b", 6), ("left", 9), ("c", 0),
        ("13", 12), ("06", 12), ("3.0", 12), ("2.5", 12), ("-1", 12),
        ("1e400", 12), ("-1e308", 12), ("abc", 12)])
    def test_the_reader(self, raw, clock):
        # twoway's clockdir: 0-12 as typed or an abbreviation of its five
        # words; any other value is noted and drawn at 12 (big_values_truth
        # legend_position; subopt_abbrev_truth.json l_pos13, l_pos06,
        # l_pos30: the keys drawn at the top under stcolor).
        assert dr._dash_legend_clock(raw) == clock

    @pytest.mark.parametrize("value", ["13", "1e308", "06"])
    def test_the_room_is_taken_at_12(self, value):
        sch = dr.SchemeParser.resolve_or_fallback("s2color", "test")
        plots = [tp._sc(), tp.plot_for("scatter", yvar="price")]
        ref = dr._dash_legend_room_rs(sch, {"legend": "position(12)"}, plots)
        got = dr._dash_legend_room_rs(
            sch, {"legend": "position(%s)" % value}, plots)
        assert got == ref and ref[1] > 0, (value, got, ref)


# ---- msize() past twoway's 32-bit device size (S3 batch 17) ----------------

#: Each bound group: (its scheme, the graph's sides in inches, the value
#: just below the bound that draws a marker, the values past it).
_MSIZE_BOUND = {
    "msize_bound": ("stcolor", (7.5, 4.5), "22369000",
                    ("22369622", "3e7", "1e8", "-22370000")),
    "msize_bound_s2color": ("s2color", (5.5, 4.0), "18455200",
                            ("18455515",)),
    "msize_bound_4x8": ("stcolor", (4.0, 8.0), "26843000", ("26843546",)),
}


class _Sides:
    """A scheme's two sides and its size reference, as the mapper reads
    them."""

    def __init__(self, w, h):
        self.graphsize_x, self.graphsize_y = w, h
        self.size_ref_in = min(w, h)


class TestTheMsizeBound:
    def test_the_fixture(self):
        # twoway draws msize(1e300) as msize(0), in silence; each bound
        # group draws its value below the bound as a marker and the values
        # past it as msize(0), rc 0, no note.
        p = T["msize"]["1e300"]
        assert p["rc"] == 0 and p["notes"] == [] and "0" in p["equal_to"]
        for grp, (_s, _sd, below, past) in _MSIZE_BOUND.items():
            rows = T[grp]
            assert all(r["rc"] == 0 and r["notes"] == []
                       for r in rows.values()), grp
            assert "0" not in rows[below]["equal_to"], (grp, below)
            assert "default" not in rows[below]["equal_to"], (grp, below)
            for v in past:
                assert "0" in rows[v]["equal_to"], (grp, v)
        assert "0" not in T["msize_bound"]["-22368700"]["equal_to"]

    @pytest.mark.parametrize("grp", sorted(_MSIZE_BOUND))
    def test_the_bound(self, grp):
        _s, (w, h), below, past = _MSIZE_BOUND[grp]
        sch = _Sides(w, h)
        assert not dr.GlyphMapper._msize_past_device(below, sch)
        for v in past:
            assert dr.GlyphMapper._msize_past_device(v, sch), v
        for v in ("1e300", "-1e300", "1e100"):
            assert dr.GlyphMapper._msize_past_device(v, sch), v
        # dash's own 1,000-unit bound keeps its note below twoway's
        # (note_value_truth.json msize: 1500, 1001, -1500 drawn, no note),
        # and a size that is no plain number is not read here.
        for v in ("1500", "1001", "-1500", "medium", "*1e300", "1e300pt",
                  "abc", ""):
            assert not dr.GlyphMapper._msize_past_device(v, sch), v
        if grp == "msize_bound":
            # A negative size wraps as a positive one (-22368700 draws a
            # marker of 238.67 on stcolor's graph).
            assert not dr.GlyphMapper._msize_past_device("-22368700", sch)

    @pytest.mark.parametrize("mode", ("saved", "served"))
    @pytest.mark.parametrize("raw", ("1e300", "-1e300", "1e8"))
    def test_drawn_as_msize_0_in_silence(self, mode, raw, tmp_path):
        from test_size_units import _figure_notes, _marker
        plot = {"type": "scatter", "yvar": "mpg", "xvar": "weight"}
        fig0, _ = _figure_notes(mode, tmp_path,
                                [dict(plot, options={"msize": "0"})])
        fig, notes = _figure_notes(mode, tmp_path,
                                   [dict(plot, options={"msize": raw})])
        assert _marker(fig) == _marker(fig0)
        assert not [n for n in notes if "msize" in n
                    or "symbolsize" in n], notes
