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
