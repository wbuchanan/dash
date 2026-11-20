"""D80 batch 7: twoway's notes for four BUGS.md entries, measured in
test/fixtures/note_repeat_truth.json (scripts/extract_note_repeat_truth.do).

* "On scatteri without marker labels, mlabalignment(bogus) prints no note;
  twoway prints its class note" (layout): on scatteri, pci and pcarrowi,
  labels in the list or none, a layout word its class does not know prints
  the class line once, the horizontal line before the vertical_text one.
  dash.ado's side is test_wp49_truth.cscript S3B7-1; here the fixture.
* "recast() of two or more pc or rp names: twoway runs the names together
  in its note; dash names them apart" (recast): a value of several words is
  read by its class's flag names, which take their first copy; the words
  kept are the name, else the words taken run together in the flags'
  order.  dash.ado's side is S3B7-2; here the fixture, read with dash.ado's
  own flag tables.
* "msize() with a word twoway does not know on a marker type prints dash's
  own words; twoway names the class symbolsize" (msize): the marker readers
  print twoway's symbolsize sentence, naming the value as twoway names it,
  and a number past the largest double is drawn as msize(0), in silence.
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
import test_option_validation as tov  # noqa: E402
import test_style_value_notes as tsv  # noqa: E402
from test_server_layer_defects import plot_for  # noqa: E402
from test_size_units import _figure_notes, _marker  # noqa: E402

with open(os.path.join(_HERE, "fixtures", "note_repeat_truth.json"),
          encoding="utf-8") as _fh:
    T = json.load(_fh)

_ADO = os.path.join(os.path.dirname(_HERE), "dash.ado")
_NS = re.compile(r"\(note:  named style (.*) not found in class (\S+), "
                 r"default attributes used\)$")


def _named(row):
    """The (value, class) pairs of a probe's named-style notes, in order."""
    return [m.groups() for m in map(_NS.match, row["notes"]) if m]


class TestTheFixture:

    def test_meta(self):
        m = T["_meta"]
        for k in ("stata_version", "born_date", "dash_commit", "extracted",
                  "source", "keys", "notes"):
            assert m.get(k), k
        assert m["source"] == "scripts/extract_note_repeat_truth.do"
        for sec in ("layout", "recast", "msize", "repeat"):
            assert T[sec], sec
            assert {r["rc"] for k, r in T[sec].items()
                    if not k.startswith("by_title_pos")} == {0}, sec


# ===========================================================================
# layout: the immediate types, labels in the list or none
# ===========================================================================

class TestLayout:

    @pytest.mark.parametrize("ptype", ("scatteri", "pci", "pcarrowi"))
    @pytest.mark.parametrize("ctx", ("bare", "lab"))
    def test_an_unknown_word_is_one_class_line(self, ptype, ctx):
        rows = T["layout"]
        for o, cls in (("mlabalignment", "vertical_text"),
                       ("mlabjustification", "horizontal")):
            for w in {"mlabalignment": ("bogus", "t", "BOTTOM"),
                      "mlabjustification": ("bogus", "l", "Right")}[o]:
                row = rows["%s|%s|%s(%s)" % (ptype, ctx, o, w)]
                assert _named(row) == [(w, cls)], row
            ok = {"mlabalignment": "top", "mlabjustification": "right"}[o]
            assert rows["%s|%s|%s(%s)" % (ptype, ctx, o, ok)]["notes"] == []

    @pytest.mark.parametrize("ptype", ("scatteri", "pci", "pcarrowi",
                                       "scatter"))
    def test_the_horizontal_line_comes_first(self, ptype):
        assert _named(T["layout"]["%s|bare|both" % ptype]) == [
            ("bogus", "horizontal"), ("bogus", "vertical_text")]


# ===========================================================================
# recast: a value of several words, read by the class's flag names
# ===========================================================================

def _ado_classes():
    """{class: (flags [(name, minimum)], names read in full)} from dash.ado's
    _dash_recast_opt, its locals expanded."""
    with open(_ADO, encoding="utf-8") as fh:
        ado = fh.read()
    body = ado[ado.index("program define _dash_recast_opt"):]
    body = body[:body.index("\nend\n")]
    yx = re.search(r'local _yx +"([^"]*)"', body).group(1)
    out = {}
    for cls, blk in re.findall(
            r'"`_rc_class\'" == "(\w+)" \{\n(.*?)\n        \}', body, re.S):
        fl = re.search(r'local _rc_flags "([^"]*)"', blk)
        fu = re.search(r'local _rc_full "([^"]*)"', blk)
        if fl and fu:
            out[cls] = ([(e.split(":")[0], int(e.split(":")[1]))
                         for e in fl.group(1).split()],
                        fu.group(1).replace("`_yx'", yx).split())
    return out


def _read(words, flags, full):
    """(name noted or "", name drawn or "") for *words* under the rule."""
    taken, kept = [], []
    for w in words:
        hit = next((n for n, m in flags
                    if len(w) >= m and n[:len(w)] == w), "")
        if hit and hit not in taken:
            taken.append(hit)
        else:
            kept.append(w)
    if kept:
        v = " ".join(kept)
        return ("", v) if v in full else (v, "")
    v = "".join(n for n, _ in flags if n in taken)
    return ("", v) if len(taken) == 1 else (v, "")


_SOURCE_CLASS = {"pc": "yxyxtype", "pci": "yxyxtype", "pcarrowi": "yxyxtype",
                 "pcarrow": "yxyxtype", "rp": "y3xtype", "rps": "y3xtype",
                 "rl": "y2xtype"}


def _recast_rows():
    out = []
    for k, row in sorted(T["recast"].items()):
        if k.startswith("base-"):
            continue
        src = k.split("-", 1)[0]
        words = re.search(r"recast\(([^)]*)\)", row["cmd"]).group(1).split()
        out.append(pytest.param(k, _SOURCE_CLASS[src], words, id=k))
    return out


class TestRecast:

    def test_dash_reads_the_three_classes(self):
        assert set(_ado_classes()) == {"y2xtype", "yxyxtype", "y3xtype"}

    @pytest.mark.parametrize("key, cls, words", _recast_rows())
    def test_the_note_is_twoways(self, key, cls, words):
        flags, full = _ado_classes()[cls]
        noted, _ = _read(words, flags, full)
        row = T["recast"][key]
        if noted:
            assert row["notes"] == [
                "(note:  named style %s not found in class %s, default "
                "attributes used)" % (noted, cls),
                "(note:  %s not found in scheme, default attributes used)"
                % cls], (key, noted)
        else:
            assert row["notes"] == [], (key, row["notes"])

    @pytest.mark.parametrize("key, cls, words", _recast_rows())
    def test_an_unknown_name_falls_back(self, key, cls, words):
        """A name noted draws the class's fallback, as one unknown word
        draws it (pcspike, rpspike, rspike; pci's own spike)."""
        flags, full = _ado_classes()[cls]
        noted, _ = _read(words, flags, full)
        if noted:
            src = key.split("-", 1)[0]
            want = {"pc": "base-pcspike", "pcarrow": "base-pcspike",
                    "pci": "base-pci", "pcarrowi": "base-pci",
                    "rp": "base-rpspike", "rps": "base-rpspike",
                    "rl": "base-rspike"}[src]
            assert T["recast"][key]["equal_to"] == want, key


# ===========================================================================
# msize: the marker readers in twoway's words
# ===========================================================================

def _shown(raw):
    """The value twoway names (msize fixture): ``*abc`` as ``* abc``, a value
    of two words by its first."""
    s = raw.strip()
    if s.startswith("*"):
        return "* " + s[1:].strip()
    return s.split()[0]


_MSIZE_ROWS = [k for k in T["msize"] if not k.startswith("pic|")
               and k.split("|")[0] != "line"]


def _msize_plot(ptype, raw):
    return plot_for(ptype, {"msize": raw})


class TestMsize:

    def test_the_fixture_names_the_value(self):
        for k in _MSIZE_ROWS:
            raw = k.split("|", 1)[1].replace("-", " ") \
                if k.endswith("bogus-other") else k.split("|", 1)[1]
            row = T["msize"][k]
            if raw == "1e400":
                assert row["notes"] == [], k
            else:
                assert _named(row) == [(_shown(raw), "symbolsize")], k

    def test_1e400_draws_msize_0(self):
        p = {k.split("|")[1]: r for k, r in T["msize"].items()
             if k.startswith("pic|")}
        assert p["1e400"]["circle_r"] == p["0"]["circle_r"] \
            == p["*1e400"]["circle_r"] < p["default"]["circle_r"]
        assert p["HUGE"]["circle_r"] == p["medium"]["circle_r"]
        assert all(r["notes"] == [] for k, r in p.items() if k != "HUGE")

    @pytest.mark.parametrize("key", _MSIZE_ROWS)
    def test_twoways_note(self, key):
        ptype, raw = key.split("|", 1)
        if raw == "bogus-other":
            raw = "bogus other"
        warns = tsv._saved([_msize_plot(ptype, raw)])
        assert tsv._lines(warns) == sorted(T["msize"][key]["notes"]), warns
        assert not [w for w in warns if "is not a recognised" in w], warns

    @pytest.mark.parametrize("raw", ("HUGE", "*abc", "inf"))
    def test_served_as_saved(self, raw):
        _, _, std_w, srv_w = tov._both([plot_for("scatter", {"msize": raw})])
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T["msize"]["scatter|%s" % raw]["notes"])

    @pytest.mark.parametrize("mode", ("saved", "served"))
    @pytest.mark.parametrize("raw", ("1e400", "*1e400"))
    def test_a_number_past_the_largest_double(self, mode, raw, tmp_path):
        fig0, _ = _figure_notes(mode, tmp_path,
                                [{"type": "scatter", "yvar": "mpg",
                                  "xvar": "weight",
                                  "options": {"msize": "0"}}])
        fig, notes = _figure_notes(mode, tmp_path,
                                   [{"type": "scatter", "yvar": "mpg",
                                     "xvar": "weight",
                                     "options": {"msize": raw}}])
        assert _marker(fig) == _marker(fig0)
        assert not [n for n in notes if "msize" in n or "symbolsize" in n], \
            notes
