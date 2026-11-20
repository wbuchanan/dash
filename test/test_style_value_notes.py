"""D80 batch 1: twoway's notes for a style value it cannot read, on every
plot type (BUGS.md "lalign(bogus) on scatter prints no note; twoway notes
the unknown alignment twice", "dlalign(bogus) on a type that is not dot
prints no note; twoway notes the unknown alignment", "pcarrow mangle(abc)
and barbsize(abc) print no note; twoway names each unknown style", and the
bogus-value part of "mlabalignment() and mlabjustification() without
marker labels, ...").

test/fixtures/style_value_note_truth.json (scripts/extract_style_value_note_truth.do)
holds twoway's rc and every "(note:" line for one unreadable value of each
of fifteen options on each of the forty-four plot types, and a few
commands of their own (extras).  twoway prints the same notes on every
type: lalign(bogus), acolor(bogus) and lstyle(bogus) twice, alwidth(bogus)
its linewidth note and "linewidth not found in scheme, default attributes
used", every other option its class note once; two words, each word's.

* TestTheFixture: the measurements, one rule per option, and
  GlyphMapper._VALUE_NOTE_OPTS holding that rule.
* TestEveryType: a render of each option on one type of each family
  prints twoway's notes, word for word and as many times, and no note in
  dash's words for the value (msize() on the marker types keeps the marker
  readers' own note, so it is asked where no marker draws it).
* TestBothModes: the served page prints the saved page's notes.
* TestTheEntries: the entries' own commands.
* TestTheChannel: _dash_emit_note prints the class line without dash's mark.
"""
import json
import os
import re
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.dirname(_HERE))

import dash_render as dr  # noqa: E402
import test_mode_parity as tp  # noqa: E402
import test_option_validation as tov  # noqa: E402
from conftest import render_models  # noqa: E402
from test_server_layer_defects import plot_for  # noqa: E402

with open(os.path.join(_HERE, "fixtures", "style_value_note_truth.json"),
          encoding="utf-8") as _fh:
    T = json.load(_fh)

#: The probes dash notes as twoway does (GlyphMapper._VALUE_NOTE_OPTS).
_OPTIONS = tuple(T["options"])

#: One type of each family dash draws: marker, line, bar, dot, range,
#: range marker, contour, paired, immediate, fit, fit with a band,
#: univariate and function.
_FAMILY = ("scatter", "line", "bar", "dot", "rcap", "rscatter", "contour",
           "pcarrow", "pcscatter", "pci", "pcarrowi", "scatteri", "lfit",
           "lfitci", "histogram", "function")
#: msize() is drawn, and named in dash's words, on the marker types; these
#: draw no marker (the before-fix dash run printed nothing for msize(bogus)).
_NO_MARKER = ("line", "bar", "contour", "pci", "histogram", "function")
_NOTE = re.compile(r"(?:dash|dash twoway#[0-9]+): ((?:named style .* not "
                   r"found in class \S+|[a-z]+ not found in scheme), default "
                   r"attributes used)$")


def _opt(probe):
    """``lalign(bogus)`` as ``("lalign", "bogus")``."""
    name, value = probe[:-1].split("(", 1)
    return name, value


def _lines(warns):
    """The class notes among *warns*, as twoway prints them, sorted."""
    out = []
    for w in warns:
        m = _NOTE.match(w)
        if m:
            out.append("(note:  %s)" % m.group(1))
    return sorted(out)


def _saved(plots):
    """The saved page's warnings for *plots*."""
    import warnings
    _, sp, dp = tov._write(tp._spec(plots, None, None))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    return sorted(str(w.message) for w in caught)


def _cases():
    out = []
    for probe in _OPTIONS:
        name, _ = _opt(probe)
        for t in (_NO_MARKER if name == "msize" else _FAMILY):
            out.append(pytest.param(probe, t, id="%s-%s" % (name, t)))
    return out


class TestTheFixture:

    def test_meta(self):
        m = T["_meta"]
        for k in ("stata_version", "born_date", "dash_commit", "extracted",
                  "source"):
            assert m.get(k), k
        assert m["source"] == "scripts/extract_style_value_note_truth.do"
        assert len(T["types"]) == 44
        assert len(T["probes"]) == 44 * len(T["options"])

    @pytest.mark.parametrize("probe", _OPTIONS)
    def test_one_rule_per_option(self, probe):
        rows = [T["probes"]["%s|%s" % (probe, t)] for t in T["types"]]
        assert {r["rc"] for r in rows} == {0}
        assert len({tuple(r["notes"]) for r in rows}) == 1, probe
        name, value = _opt(probe)
        table = {o: (c, n) for o, c, n in dr.GlyphMapper._VALUE_NOTE_OPTS}
        cls, times = table[name]
        want = ["(note:  named style %s not found in class %s, default "
                "attributes used)" % (value, cls)] * times
        if name in dr.GlyphMapper._VALUE_NOTE_SCHEME:
            want.append("(note:  %s not found in scheme, default attributes "
                        "used)" % cls)
        assert rows[0]["notes"] == want

    def test_the_table_is_the_fixture(self):
        assert [o for o, _, _ in dr.GlyphMapper._VALUE_NOTE_OPTS] == \
            [_opt(p)[0] for p in _OPTIONS]


class TestEveryType:

    @pytest.mark.parametrize("probe, ptype", _cases())
    def test_twoways_notes(self, probe, ptype):
        name, value = _opt(probe)
        warns = _saved([plot_for(ptype, {name: value})])
        want = sorted(T["probes"]["%s|%s" % (probe, ptype)]["notes"])
        assert _lines(warns) == want, warns
        assert not [w for w in warns if "is not a recognised" in w], warns

    @pytest.mark.parametrize("probe", _OPTIONS)
    def test_a_readable_value_is_silent(self, probe):
        ok = {"lalign": "inside", "dlalign": "center", "mangle": "45",
              "barbsize": "2", "acolor": "red", "alcolor": "red",
              "alwidth": "thick", "alpattern": "dash", "alstyle": "p2",
              "blstyle": "p2", "lstyle": "p2", "mstyle": "p2",
              "mlstyle": "p2", "msize": "small", "bmlinestyle": "p2"}
        name, _ = _opt(probe)
        for ptype in ("scatter", "bar", "pcarrow"):
            warns = _saved([plot_for(ptype, {name: ok[name]})])
            assert not _lines(warns), (ptype, warns)


class TestBothModes:

    @pytest.mark.parametrize("probe", _OPTIONS)
    def test_served_as_saved(self, probe):
        name, value = _opt(probe)
        ptype = "line" if name == "msize" else "scatter"
        _, _, std_w, srv_w = tov._both([plot_for(ptype, {name: value})])
        assert _lines(std_w) == _lines(srv_w) == sorted(
            T["probes"]["%s|%s" % (probe, ptype)]["notes"])


class TestTheEntries:

    def test_lalign_on_scatter_twice(self):
        # BUGS.md "lalign(bogus) on scatter prints no note; twoway notes
        # the unknown alignment twice" (stroke_align_truth.json U01).
        warns = _saved([plot_for("scatter", {"lalign": "bogus"})])
        assert _lines(warns) == \
            T["probes"]["lalign(bogus)|scatter"]["notes"] == \
            ["(note:  named style bogus not found in class alignstroke, "
             "default attributes used)"] * 2

    def test_lalign_two_words(self):
        # Each y its own word, each word twice (lalign_two_words).
        warns = _saved([plot_for("scatter", {"lalign": "bogus"}),
                        plot_for("scatter", {"lalign": "other"},
                                 yvar="price")])
        assert _lines(warns) == sorted(
            T["extras"]["lalign_two_words"]["notes"])

    @pytest.mark.parametrize("ptype", ("scatter", "bar"))
    def test_dlalign_off_dot(self, ptype):
        # BUGS.md "dlalign(bogus) on a type that is not dot prints no note".
        key = "dlalign_bar5" if ptype == "bar" else "dlalign_two_y"
        warns = _saved([plot_for(ptype, {"dlalign": "bogus"})])
        assert _lines(warns) == T["extras"][key]["notes"]

    @pytest.mark.parametrize("ptype", ("bar", "dropline", "pccapsym",
                                       "rcapsym", "rconnected", "rpcap",
                                       "rpspike"))
    @pytest.mark.parametrize("name, plain", (("alwidth", "lwidth"),
                                             ("alpattern", "lpattern")))
    def test_a_folded_value(self, ptype, name, plain):
        # dash.ado draws alwidth() and alpattern() as lwidth() and
        # lpattern() on the fill, line and paired types (WP-32): the value
        # is noted as twoway notes alwidth()'s, not as lwidth()'s.
        warns = _saved([plot_for(ptype, {name: "bogus", plain: "bogus"})])
        assert _lines(warns) == sorted(
            T["probes"]["%s(bogus)|%s" % (name, ptype)]["notes"]), warns
        assert not [w for w in warns if "is not a recognised" in w], warns

    @pytest.mark.parametrize("ptype", ("pcarrow", "pcbarrow", "pcarrowi"))
    def test_pcarrow_mangle_barbsize(self, ptype):
        # BUGS.md "pcarrow mangle(abc) and barbsize(abc) print no note".
        key = {"pcarrow": "pcarrow_entry", "pcbarrow": "pcbarrow_both",
               "pcarrowi": "pcarrowi_both"}[ptype]
        warns = _saved([plot_for(ptype, {"mangle": "abc",
                                         "barbsize": "abc"})])
        assert _lines(warns) == sorted(T["extras"][key]["notes"])
        assert not [w for w in warns if "is not a recognised" in w], warns


class TestTheChannel:

    def test_the_scheme_line_has_no_mark(self):
        class _Toolkit:
            lines: list = []

            @classmethod
            def errprintln(cls, s):
                cls.lines.append(s)

        class _Sfi:
            SFIToolkit = _Toolkit

        got = dr._dash_emit_note(
            "dash: linewidth not found in scheme, default attributes used",
            sfi=_Sfi)
        assert got == T["probes"]["alwidth(bogus)|scatter"]["notes"][1]
        # A scheme key of two words keeps dash's mark, as before.
        assert dr._dash_emit_note(
            "dash: yesno draw_major_grid not found in scheme, default "
            "attributes used", sfi=_Sfi).startswith("(note:  dash: ")
