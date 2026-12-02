"""A colour list of quoted RGB colours is read colour by colour (WP-42 CV-17).

colorlist() and contour's ccolors() were split into words, so
``colorlist("68 1 84" "70 50 126" ...)`` became the words ``"68``, ``1``,
``84"``, ...: none a colour, every level black, and the note 'named style
"68 not found in class color'.  twoway reads each quoted colour whole
(test/fixtures/colorlist_truth.json, scripts/extract_colorlist_truth.do):

* L8, the corpus example ex-feature_tour-eaf70b99: the eight listed colours,
  #440154 ... #fde725, on the markers and the key;
* LM, ``colorlist("255 0 0" green "0 0 255")`` under colordiscrete: the
  first three levels red, green (#008000) and blue;
* C3, contour ``ccolors("255 0 0" "0 255 0" "0 0 255")``: the bands red,
  lime and blue.
"""
import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import by_grid_helpers as tg  # noqa: E402
import by_axes_keys_helpers as tbk_h  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
from conftest import make_data_json  # noqa: E402
from colorvar_key_helpers import _surface  # noqa: E402

_MODES = ("saved", "served")
_FIX = os.path.join(_HERE, "fixtures", "colorlist_truth.json")
#: Everything an exported graph fills that is not a level colour: the
#: graph and plot regions, the marker outlines and text.
_CHROME = {"#000000", "#ffffff", "#eaf2f3"}
_L8 = ('"68 1 84" "70 50 126" "54 92 141" "39 127 142" "31 161 135" '
       '"74 193 109" "160 218 57" "253 231 37"')


def _auto():
    """The parity suite's frame (mpg, weight, price, rep78, ...)."""
    return make_data_json(tp._DF, tp._VALUE_LABELS, tp._LABEL_NAMES)


def _truth():
    with open(_FIX, encoding="utf-8") as fh:
        return json.load(fh)["probes"]


def _hex(rgb):
    return "#%02x%02x%02x" % tuple(int(v) for v in rgb.split())


def _key_colours(roots):
    cells = [m for r in roots for m in r.references()
             if "dash_key_cell" in (getattr(m, "tags", None) or [])]
    assert len(cells) == 1, cells
    return [str(c).lower() for c in cells[0]._dash_keycell["src"].data["c"]]


def _marker_palette(roots):
    for r in roots:
        for m in r.references():
            if type(m).__name__ != "GlyphRenderer":
                continue
            fc = getattr(m.glyph, "fill_color", None)
            tr = getattr(fc, "transform", None)
            pal = getattr(tr, "palette", None)
            if pal:
                return [str(c).lower() for c in pal]
    return None


class TestTheFixture:

    def test_l8_draws_the_eight_listed_colours(self):
        rec = _truth()["L8"]
        assert rec["rc"] == 0 and not rec["lines"]
        drawn = set(rec["style_fills"]) - _CHROME
        assert drawn == {_hex(t.strip('"')) for t in
                         dr._dash_by_tokens(_L8, top_quotes=True)}

    def test_lm_and_c3(self):
        p = _truth()
        assert {"#ff0000", "#008000", "#0000ff"} <= set(p["LM"]["fills"])
        assert set(p["C3"]["style_fills"]) - _CHROME == {
            "#ff0000", "#00ff00", "#0000ff"}


class TestTheTokens:

    def test_a_quoted_colour_is_one_word(self):
        assert dr._dash_by_tokens('"68 1 84" red `"0 0 255"\'',
                                  top_quotes=True) == [
            '"68 1 84"', "red", '`"0 0 255"\'']

    def test_the_default_is_unchanged(self):
        # by(), legend() and the other option lists keep their reading.
        assert dr._dash_by_tokens('"a b" title("c d")') == [
            '"a', 'b"', 'title("c d")']


@pytest.mark.parametrize("mode", _MODES)
class TestColorlist:

    def test_the_corpus_example(self, mode):
        spec = tp._spec([{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                          "options": {"colorvar": "price",
                                      "colorlevels": "8",
                                      "colorlist": _L8}}])
        roots, notes, _o = tbk_h._build(mode, spec, _auto())
        want = [_hex(t.strip('"'))
                for t in dr._dash_by_tokens(_L8, top_quotes=True)]
        assert set(want) == set(_truth()["L8"]["style_fills"]) - _CHROME
        assert _key_colours(roots) == want
        assert _marker_palette(roots)[:8] == want
        assert not [n for n in notes if "class color" in n], notes

    def test_named_and_quoted(self, mode):
        spec = tp._spec([{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                          "options": {"colorvar": "rep78",
                                      "colordiscrete": "yes",
                                      "colorlist":
                                          '"255 0 0" green "0 0 255"'}}])
        roots, notes, _o = tbk_h._build(mode, spec)
        assert _key_colours(roots)[:3] == ["#ff0000", "#008000", "#0000ff"]
        assert not [n for n in notes if "class color" in n], notes


@pytest.mark.parametrize("mode", _MODES)
def test_ccolors(mode):
    spec = tp._spec([{"type": "contour", "zvar": "temp", "yvar": "lat",
                      "xvar": "lon",
                      "options": {"levels": "3",
                                  "ccolors": '"255 0 0" "0 255 0" "0 0 255"'}}])
    roots, notes, _o = tbk_h._build(mode, spec, make_data_json(_surface()))
    assert _key_colours(roots)[:3] == ["#ff0000", "#00ff00", "#0000ff"]
    assert not [n for n in notes if "class color" in n], notes


def test_the_contour_helper():
    tr = dr.OptionTranslator(dr.SchemeParser("s2color"))
    got = dr._dash_contour_colours(
        {"ccolors": '"255 0 0" lime "0 0 255"'}, 3, dr.SchemeParser("s2color"),
        parse=lambda t: tr.parse_color_alpha(t, "ccolors")[0])
    assert [c.lower() for c in got] == ["#ff0000", "#00ff00", "#0000ff"]


# ---------------------------------------------------------------------------
# S3 batch 5 (BUGS.md "A colorlist() shorter than the levels that starts with
# a quoted colour repeats its last colour; twoway gives the unlisted levels
# the hue rule's colours"): colorlist_truth.json Q* and counts.  twoway's
# zyx2style.class reset gives levels 1..n the n listed colours, keeps the
# colour rule's at the levels up to `list sizeof' of its list, and fills
# every level past that with the last listed colour.  The parse class
# hands it each colour quoted and `local' strips the list's first and last
# quote, so a first colour of w words counts w: the list counts w + n - 1.
# ---------------------------------------------------------------------------

def _counts():
    with open(_FIX, encoding="utf-8") as fh:
        return json.load(fh)["counts"]


def _listed(rec, opt="colorlist"):
    """The text a probe's command gives *opt*."""
    return rec["command"].split(opt + "(", 1)[1].rsplit(")", 1)[0]


def _drawn(rec, key="fills"):
    """A probe's level fills: every fill but the chrome, with its count."""
    return {c: n for c, n in rec[key].items() if c not in _CHROME}


def _g7_data():
    """The build data with twoway's g7 = 1 + mod(_n - 1, 7)."""
    data = tg._data()
    for i, row in enumerate(data["values"], start=1):
        row["g7"] = float(1 + (i - 1) % 7)
    data["variableNames"].append("g7")
    data["storageTypes"]["g7"] = "float"
    data["variableIsString"]["g7"] = False
    data["variableLabels"]["g7"] = ""
    return data


def _price_data():
    """sysuse auto's mpg, weight and price (by_types_truth.json's data)."""
    with open(os.path.join(_HERE, "fixtures", "by_types_truth.json"),
              encoding="utf-8") as fh:
        return json.load(fh)["data"]


def _near(got, want):
    """Colour lists equal within 1/255 a channel: dash's hue rule rounds
    a level twoway truncates (#00ccff for twoway's #00cbff)."""
    return len(got) == len(want) and all(
        abs(int(g[i:i + 2], 16) - int(w[i:i + 2], 16)) <= 1
        for g, w in zip(got, want) for i in (1, 3, 5))


def _scatter(options, scheme="s2color"):
    return tp._spec([{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                      "options": dict(options)}], {"scheme": scheme})


def test_the_count_is_the_first_colours_words_and_one_a_colour_after():
    rows = _counts()
    assert len(rows) == 11
    for row in rows:
        words = [dr._dash_unquoted(t)
                 for t in dr._dash_by_tokens(row["list"], top_quotes=True)]
        assert dr._dash_colorlist_count(words) == row["sizeof"], row


def test_the_probes_drew_without_a_note():
    for key, rec in _truth().items():
        if key.startswith("Q"):
            assert rec["rc"] == 0 and not rec["lines"], key


@pytest.mark.parametrize("mode", _MODES)
class TestShortList:

    def test_five_levels(self, mode):
        # Q5_* (s2color) and QS5_* (stcolor): the key, level by level.
        bad = []
        keys = sorted(k for k in _truth() if k.startswith(("Q5_", "QS5_")))
        assert len(keys) == 15
        for key in keys:
            rec = _truth()[key]
            want = [rec["key_levels"][str(i)] for i in range(1, 6)]
            spec = _scatter({"colorvar": "rep78", "colordiscrete": "yes",
                             "colorlist": _listed(rec)},
                            "stcolor" if key.startswith("QS") else "s2color")
            roots, _n, _o = tbk_h._build(mode, spec)
            got = (_key_colours(roots)[:5], _marker_palette(roots)[:5])
            if not (_near(got[0], want) and _near(got[1], want)):
                bad.append((key, _listed(rec), want, got))
        assert not bad, bad

    def test_seven_levels(self, mode):
        # Q7_* and QS7_*: the markers and the key, one fill a row and one
        # a level, so each level's colour counts its rows plus one.
        data = _g7_data()
        rows = {}
        for row in data["values"]:
            rows[int(row["g7"])] = rows.get(int(row["g7"]), 0) + 1
        bad = []
        keys = sorted(k for k in _truth() if k.startswith(("Q7_", "QS7_")))
        assert len(keys) == 7
        for key in keys:
            rec = _truth()[key]
            spec = _scatter({"colorvar": "g7", "colordiscrete": "yes",
                             "colorlist": _listed(rec)},
                            "stcolor" if key.startswith("QS") else "s2color")
            roots, _n, _o = tbk_h._build(mode, spec, data)
            pal = _marker_palette(roots)[:7]
            got = {}
            for lv in range(1, 8):
                got[pal[lv - 1]] = got.get(pal[lv - 1], 0) + rows[lv] + 1
            if got != _drawn(rec):
                bad.append((key, _listed(rec), _drawn(rec), got, pal))
        assert not bad, bad

    def test_continuous_bins(self, mode):
        # QC_*: colorvar(price) colorlevels(5).  QC_0 is the rule's five
        # colours; each level keeps its count when a list recolours it.
        p = _truth()
        base = _key_colours(tbk_h._build(mode, _scatter(
            {"colorvar": "price", "colorlevels": "5"}), _price_data())[0])[:5]
        assert set(base) == set(_drawn(p["QC_0"]))
        per_level = [_drawn(p["QC_0"])[c] for c in base]
        for key in ("QC_2q", "QC_2u"):
            roots, _n, _o = tbk_h._build(mode, _scatter(
                {"colorvar": "price", "colorlevels": "5",
                 "colorlist": _listed(p[key])}), _price_data())
            got = {}
            for c, n in zip(_key_colours(roots)[:5], per_level):
                got[c] = got.get(c, 0) + n
            assert got == _drawn(p[key]), (key, got)


def test_contour_ccolors_extend_as_colorlist():
    # QK_*: contour levels(5); ccolors() goes through the same reset.
    sch = dr.SchemeParser("s2color")
    tr = dr.OptionTranslator(sch)

    def parse(t):
        return tr.parse_color_alpha(t, "ccolors")[0]

    p = _truth()
    base = [c.lower() for c in dr._dash_contour_colours({}, 5, sch,
                                                        parse=parse)]
    assert set(base) == set(_drawn(p["QK_0"], "style_fills"))
    per_level = [_drawn(p["QK_0"], "style_fills")[c] for c in base]
    for key in ("QK_2q", "QK_2u"):
        cols = dr._dash_contour_colours(
            {"ccolors": _listed(p[key], "ccolors")}, 5, sch, parse=parse)
        got = {}
        for c, n in zip((c.lower() for c in cols), per_level):
            got[c] = got.get(c, 0) + n
        assert got == _drawn(p[key], "style_fills"), (key, got)


@pytest.mark.parametrize("mode", _MODES)
def test_contour_draws_the_extended_list(mode):
    sch = dr.SchemeParser("s2color")
    tr = dr.OptionTranslator(sch)
    opts = {"levels": "5", "ccolors": '"255 0 0" "0 0 255"'}
    want = [c.lower() for c in dr._dash_contour_colours(
        opts, 5, sch, parse=lambda t: tr.parse_color_alpha(t, "ccolors")[0])]
    assert want[0] == "#ff0000" and want[1] == want[4] == "#0000ff"
    assert len(set(want)) == 4
    spec = tp._spec([{"type": "contour", "zvar": "temp", "yvar": "lat",
                      "xvar": "lon", "options": opts}], {"scheme": "s2color"})
    roots, _n, _o = tbk_h._build(mode, spec, make_data_json(_surface()))
    assert _key_colours(roots)[:5] == want
