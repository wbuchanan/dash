"""D80 batch 14: how many times twoway prints a colour or style note,
measured in test/fixtures/note_count_truth.json
(scripts/extract_note_count_truth.do).

* "A stylelist naming one unknown colour for each of two y prints its note
  once a plot; twoway prints it once each y" (TestStylelist*): twoway prints
  a stylelist option's note for each y whose element it cannot read --
  each y its own copies, the repeats (``=``, ``..``, ``...``) too, so
  mcolor(bogus bogus bogus) on three y is 6 and mcolor(bogus) on three y 2
  -- the same for every option the plot readers note (colours, widths,
  patterns, symbols, sizes, angles, gaps, intensities, the named styles,
  pstyle()); a whole-plot option (lalign(), mlalign(), p()) once a plot of
  several y.
* "A text box's colour outside box(), or one colour named by two text
  boxes, is not noted as twoway notes it" (TestTextBox*): twoway prints a
  text box's color(), fcolor() and lcolor() note once and bcolor()'s
  twice, box or no box, each text box its own -- title(), subtitle(),
  note(), caption(), xtitle(), ytitle() and by()'s own -- once a by()
  panel for the graph's and once a graph for by()'s.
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

with open(os.path.join(_HERE, "fixtures", "note_count_truth.json"),
          encoding="utf-8") as _fh:
    T = json.load(_fh)

#: The y of a plot of one, two or three (the test data's columns).
_YS = ("mpg", "price", "foreign")
#: The options dash.ado writes beside a typed one on these types, as it
#: wrote them (measured 21nov2026 from the registered graph's JSON):
#: bcolor() on bar and acolor() on area are color(), lcolor() and
#: acolor(); alcolor(), alwidth() and alpattern() on area are lcolor(),
#: lwidth() and lpattern() beside their own.
_FOLDS = {"bcolor": ("acolor", "color", "lcolor"),
          "acolor": ("acolor", "color", "lcolor"),
          "alcolor": ("alcolor", "lcolor"),
          "alwidth": ("alwidth", "lwidth"),
          "alpattern": ("alpattern", "lpattern")}
#: Whole-plot options, not stylelists: dash.ado writes the value on every
#: y (lalign(), mlalign(), p()).
_WHOLE = ("lalign", "mlalign", "p")


def _saved(plots, go=None):
    """The saved page's warnings for *plots* under graph options *go*."""
    _, sp, dp = tov._write(tp._spec(plots, None, go))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    return sorted(str(w.message) for w in caught)


def _pick(raw, i):
    """The element the *i*-th y (1-based) takes of stylelist *raw*, as
    dash.ado's _dash_stylelist_pick reads these bare words: ``=`` the one
    before, ``..`` and ``...`` the one before to the last y, ``.`` and a
    list too short none."""
    prev = ""
    for j, t in enumerate(raw.split(), 1):
        if t in ("..", "..."):
            return prev
        v = prev if t == "=" else ("" if t == "." else t)
        if j == i:
            return v
        prev = v
    return ""


def _layers(opt, ptype, ny, value, extra=None, yvars=_YS):
    """The plot records dash.ado writes for ``<ptype> y1 .. y<ny> x,
    <opt>(<value>)``: one a y, the later ones marked ``seg_y``."""
    out = []
    for i in range(1, ny + 1):
        e = value if opt in _WHOLE else _pick(value, i)
        o = dict(extra or {})
        if e:
            for k in _FOLDS.get(opt, (opt,)):
                o[k] = e
        kw = {"yvar": yvars[i - 1]}
        if i > 1:
            kw["seg_y"] = i
        out.append(plot_for(ptype, o, **kw))
    return out


def _sl_row(key):
    """``(plots, graph options)`` of a stylelist row."""
    opt, ptype, ny, value = key.split("|")
    value = value.replace("-", " ")
    extra = {"mlabel": "make"} if "mlabel(" in T["stylelist"][key]["cmd"] \
        else None
    if ptype == "two_plots":
        return (_layers(opt, "scatter", 2, value)
                + _layers(opt, "scatter", 2, value, yvars=("foreign", "mpg"))
                ), None
    go = None
    if ptype.endswith("_by2"):
        ptype, go = ptype[:-4], {"by": "foreign"}
    return _layers(opt, ptype, int(ny), value, extra), go


def _split_opts(text):
    """``[(name, value)]`` of a run of ``name(value)`` options."""
    out, i = [], 0
    text = text.strip()
    while i < len(text):
        m = re.match(r"\s*([a-z0-9]+)\(", text[i:])
        if not m:
            break
        j = i + m.end()
        depth, k = 1, j
        while depth:
            depth += {"(": 1, ")": -1}.get(text[k], 0)
            k += 1
        out.append((m.group(1), text[j:k - 1]))
        i = k
    return out


def _tb_row(sec, key):
    """``(plots, graph options)`` of a textbox or bytext row, as dash.ado
    writes its command: the plot's colour options on the plot, by()'s
    text whole."""
    rest = T[sec][key]["cmd"].split(",", 1)[1].strip()
    popts, go = {}, {}
    if sec == "bytext":
        depth = 0
        for end, ch in enumerate(rest):
            depth += {"(": 1, ")": -1}.get(ch, 0)
            if ch == ")" and depth == 0:
                break
        go["by"] = rest[3:end]
        rest = rest[end + 1:]
    for name, value in _split_opts(rest):
        if name == "by":
            go["by"] = value
        elif name in ("color", "mcolor"):
            popts[name] = value
        else:
            go[name] = value
    return [plot_for("scatter", popts)], go


# ===========================================================================
# The fixture: twoway's rules
# ===========================================================================

class TestTheFixture:

    def test_meta(self):
        m = T["_meta"]
        for k in ("stata_version", "born_date", "dash_commit", "extracted",
                  "source", "keys", "notes"):
            assert m.get(k), k
        assert m["source"] == "scripts/extract_note_count_truth.do"
        assert {r["rc"] for s in ("stylelist", "textbox", "bytext")
                for r in T[s].values()} == {0}

    def test_each_y_its_own_copies(self):
        """A stylelist's note is each y's whose element twoway cannot
        read: mcolor() twice a y, msymbol() once, the repeats a y each."""
        S = T["stylelist"]
        two = len(S["mcolor|scatter|2|bogus"]["notes"])
        assert two == 2
        for value, ys in (("bogus-bogus-bogus", 3), ("bogus", 1),
                          ("bogus-...", 3), ("bogus-..", 3), ("bogus-=", 2),
                          ("bogus-=-=", 3), ("bogus-bogus", 2),
                          ("bogus-red-bogus", 2)):
            assert len(S["mcolor|scatter|3|%s" % value]["notes"]) == \
                two * ys, value
        assert len(S["msymbol|scatter|3|bogus-bogus-bogus"]["notes"]) == 3
        assert len(S["mcolor|scatter_by2|2|bogus-bogus"]["notes"]) == 8
        # A whole-plot option once a plot of several y: lalign() twice,
        # mlalign() and p() once (p() on one y once too).
        assert len(S["lalign|line|2|bogus"]["notes"]) == 2
        assert len(S["mlalign|scatter|2|bogus"]["notes"]) == 1
        assert len(S["p|scatter|2|bogus"]["notes"]) == \
            len(S["p|scatter|1|bogus"]["notes"]) == 1

    def test_a_text_box_colour_box_or_not(self):
        """color(), fcolor(), lcolor() once, bcolor() twice, each text box
        its own, box or no box; twice that under by(foreign)."""
        X = T["textbox"]
        for box in ("title", "subtitle", "note", "caption", "xtitle",
                    "ytitle"):
            letter = box[0].upper() if box != "subtitle" else "S"
            letter = {"xtitle": "X", "ytitle": "Y"}.get(box, letter)
            for sub, n in (("bcolor", 2), ("fcolor", 1), ("lcolor", 1)):
                k = "%s(%s,%s(bogus))" % (box, letter, sub)
                if k + "|one" in X:
                    assert len(X[k + "|one"]["notes"]) == n, k
                    assert len(X[k + "|by2"]["notes"]) == 2 * n, k
        assert len(X["title(T,bcolor(bogus))subtitle(S,bcolor(bogus))|one"]
                   ["notes"]) == 4
        assert len(X["title(T,color(bogus))color(bogus)|one"]["notes"]) == 6


# ===========================================================================
# Entry 1: a stylelist's notes, each y its own
# ===========================================================================

def _sl_cases():
    return [pytest.param(k, id=k) for k in sorted(T["stylelist"])]


class TestStylelistEachY:

    @pytest.mark.parametrize("key", _sl_cases())
    def test_twoways_count(self, key):
        plots, go = _sl_row(key)
        warns = _saved(plots, go)
        assert tsv._lines(warns) == sorted(T["stylelist"][key]["notes"]), \
            warns

    @pytest.mark.parametrize("key", (
        "mcolor|scatter|3|bogus-bogus-bogus", "lwidth|line|2|bogus-...",
        "lstyle|line|2|bogus-bogus", "msymbol|scatter|3|bogus-...",
        "pstyle|scatter|2|bogus-bogus"))
    def test_served_as_saved(self, key):
        plots, go = _sl_row(key)
        _, _, std_w, srv_w = tov._both(plots, go)
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T["stylelist"][key]["notes"])

    def test_the_options_are_dash_ados_stylelists(self):
        """The options whose notes are each y's are the options dash.ado
        hands each y its own element of (dash_parse.mata
        _dash_stylelist_keys()), sorted; the whole-plot ones are not."""
        with open(os.path.join(os.path.dirname(_HERE), "dash_parse.mata"),
                  encoding="utf-8") as fh:
            src = fh.read()
        body = src.split("string scalar _dash_stylelist_keys()", 1)[1]
        body = body.split("}", 1)[0]
        keys = set(" ".join(re.findall(r'"([^"]*)"', body)).split())
        assert list(dr._DASH_STYLELIST_NOTE_OPTS) == sorted(keys)
        for whole in _WHOLE:
            assert whole not in dr._DASH_STYLELIST_NOTE_OPTS

    def test_the_place_holds_the_y(self):
        """The render loops set the y a layer draws (seg_y, 1 for the
        first); a stylelist note is raised once each y, a whole-plot one
        once a plot (_dash_warn_once each_y)."""
        dr._dash_reset_notes()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            for y in (1, 2):
                dr._dash_note_place(plot=1, y=y)
                for each in (True, False):
                    dr._dash_warn_once(
                        ("k", each),
                        "dash: named style q not found in class color, "
                        "default attributes used", each_y=each)
        dr._dash_reset_notes()
        assert len(caught) == 3, [str(w.message) for w in caught]
        assert getattr(dr._DASH_NOTE_PLACE, "y", None) is None


# ===========================================================================
# Entry 2: a text box's colours, each text box its own, box or no box
# ===========================================================================

#: legend(title()) is the legend's text box, drawn by the legend's code
#: and not by these readers; by(rep78) needs rep78, which the test data
#: does not hold (test_option_validation.cscript S3B14-cn-2 runs both).
def _tb_cases():
    out = []
    for sec in ("textbox", "bytext"):
        for k in sorted(T[sec]):
            if k.startswith("legend(") or k.endswith("|by5"):
                continue
            out.append(pytest.param(sec, k, id="%s-%s" % (sec, k)))
    return out


class TestTextBoxColours:

    @pytest.mark.parametrize("sec, key", _tb_cases())
    def test_twoways_count(self, sec, key):
        plots, go = _tb_row(sec, key)
        warns = _saved(plots, go)
        assert tsv._lines(warns) == sorted(T[sec][key]["notes"]), warns

    @pytest.mark.parametrize("sec, key", (
        ("textbox", "title(T,noboxbcolor(bogus))|one"),
        ("textbox", "xtitle(X,lcolor(bogus))ytitle(Y,lcolor(bogus))|by2"),
        ("textbox", "subtitle(S,bcolor(bogus))|by2"),
        ("bytext", "title(T,color(bogus))+title(U,color(bogus))|by2")))
    def test_served_as_saved(self, sec, key):
        plots, go = _tb_row(sec, key)
        _, _, std_w, srv_w = tov._both(plots, go)
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T[sec][key]["notes"])

    def test_the_counts_are_the_fixture(self):
        """_DASH_TEXTBOX_COLOUR_NOTES holds twoway's count for each text
        box colour (textbox title(T,<sub>(bogus))|one)."""
        X = T["textbox"]
        rows = dict(dr._DASH_TEXTBOX_COLOUR_NOTES)
        assert set(rows) == {"color", "fcolor", "lcolor", "bcolor"}
        assert rows["bcolor"] == len(X["subtitle(S,bcolor(bogus))|one"]
                                     ["notes"])
        assert rows["fcolor"] == len(X["subtitle(S,fcolor(bogus))|one"]
                                     ["notes"])
        assert rows["lcolor"] == len(X["title(T,lcolor(bogus))|one"]
                                     ["notes"])
        assert rows["color"] == len(X["xtitle(X,color(bogus))|one"]["notes"])

    def test_each_text_box_its_own_key(self):
        """_dash_textbox_colour_notes notes each colour on its text box's
        key, so two text boxes naming one colour print each one's."""
        dr._dash_reset_notes()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            for box in ("title", "subtitle"):
                dr._dash_textbox_colour_notes(
                    box, {"bcolor": "bogus", "lcolor": "red"})
            dr._dash_textbox_colour_notes("title", {"bcolor": "bogus"})
        dr._dash_reset_notes()
        assert len(caught) == 4, [str(w.message) for w in caught]
