"""D80 batch 14: twoway's notes for three BUGS.md entries, measured in
test/fixtures/note_title_truth.json (scripts/extract_note_title_truth.do).

* "title(, orientation(bogus)) prints only its tb_orientstyle note; twoway
  also notes the value in class anglestyle" (orient): a word tb_orientstyle
  does not read is noted in that class and, when anglestyle does not read
  it either (a name or abbreviation of anglestyle's, or a number), in
  anglestyle after it -- on title(), subtitle(), note(), caption(), an
  edge title, xtitle(), ytitle() and text(), once a by() panel.  dash.ado's
  side is test_wp49_truth.cscript S3B14-title-2; here the fixture and the
  renderer's axis titles.
* "by(, title(T, position(13))) prints no note; twoway prints its clockdir
  note twice" (bytitle): by()'s own title(), subtitle(), note() and
  caption() note a position() twice and an orientation() once, after
  every panel's notes and by()'s legend()'s, in two rounds; an edge
  title's once.  dash.ado's side is S3B14-title-1.
* "legend(order(1 x)) under by() prints dash's order() note; twoway prints
  none" (order): the measurement shows twoway prints its line under by(),
  once a panel, for the graph's legend(), and none for by()'s own
  legend(order()); the line is plain, not a "(note:" line, on the error
  stream.  dash.ado's side is S3B14-title-3; here the renderer's copies.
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
import option_validation_helpers as tov  # noqa: E402
from note_repeat_helpers import _modes, _saved_go  # noqa: E402
from server_layer_defects_helpers import plot_for  # noqa: E402

with open(os.path.join(_HERE, "fixtures", "note_title_truth.json"),
          encoding="utf-8") as _fh:
    T = json.load(_fh)

_TB = ("(note:  named style %s not found in class tb_orientstyle, default "
       "attributes used)")
_ANG = ("(note:  named style %s not found in class anglestyle, default "
        "attributes used)")
_CLK = ("(note:  named style %s not found in class clockdir, default "
        "attributes used)")
_ORDER = "x not an integer, option order() ignored"
_NUM = re.compile(r"[-+]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][-+]?[0-9]+)?")
_NS = re.compile(r"(?:dash|dash twoway#[0-9]+): (named style .* not found in "
                 r"class (?:tb_orientstyle|anglestyle), default attributes "
                 r"used)$")


def _orient(word):
    """twoway's lines for orientation(*word*), as the fixture measures
    them: tb_orientstyle's, and anglestyle's when it does not read the word
    either."""
    if dr._dash_style_word("tb_orientstyle", word):
        return []
    out = [_TB % word]
    if not dr._dash_style_word("anglestyle", word) and \
            not _NUM.fullmatch(word):
        out.append(_ANG % word)
    return out


def _word(cmd):
    return re.search(r"orientation\(([^)]*)\)", cmd).group(1)



def _saved_notes(plots, go, extra):
    """The saved half of test_note_repeat's ``_modes``: the saved page's
    warnings in the order raised, for one graph with graph-level keys
    *extra* (``repeat_notes``, ``by_notes``) as dash.ado writes them."""
    import warnings
    import mode_parity_helpers as tp
    from conftest import render_models
    spec = tp._spec(graphs=[("g1", plots, go, extra)])
    _, sp, dp = tov._write(spec)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        render_models(dr.DashRenderer(sp, dp))
    return [str(w.message) for w in caught]


class TestTheFixture:

    def test_meta(self):
        m = T["_meta"]
        for k in ("stata_version", "born_date", "dash_commit", "extracted",
                  "source", "keys", "notes"):
            assert m.get(k), k
        assert m["source"] == "scripts/extract_note_title_truth.do"
        for sec in ("bytitle", "orient", "order"):
            assert T[sec], sec
            assert {r["rc"] for r in T[sec].values()} == {0}, sec

    @pytest.mark.parametrize("fam", ("title", "subtitle", "note", "caption"))
    def test_bys_own_title(self, fam):
        """by()'s own title's position() twice and orientation() once,
        however many panels."""
        B = T["bytitle"]
        assert B["by2|%s_pos" % fam]["notes"] == [_CLK % "13"] * 2
        assert B["by2|%s_orient" % fam]["notes"] == _orient("bogus")
        for k in ("by5|title_pos", "by2_total|title_pos", "by1|title_pos",
                  "by2|note_bare_pos"):
            assert B[k]["notes"] == [_CLK % "13"] * 2, k
        assert B["by2|title_pos_word"]["notes"] == [_CLK % "bogus"] * 2
        assert B["by2|title_pos_top"]["notes"] == []
        assert B["by2|title_orient_h"]["notes"] == _orient("h") == [_TB % "h"]
        assert B["by2|l1title_pos"]["notes"] == [_CLK % "13"]
        assert B["by2|l1title_orient"]["notes"] == _orient("bogus")

    def test_bys_own_rounds(self):
        """Two rounds, note() caption() subtitle() title(): the positions,
        then each position again and its orientation."""
        B = T["bytitle"]
        assert B["by2|all_pos"]["notes"] == [
            _CLK % w for w in ("15", "16", "14", "13")] * 2
        assert B["by2|all_orient"]["notes"] == sum(
            (_orient(w) for w in ("o3", "o4", "o2", "o1")), [])
        assert B["by2|all_pos_orient"]["notes"] == (
            [_CLK % "14", _CLK % "13", _CLK % "14"] + _orient("o2")
            + [_CLK % "13"] + _orient("o1"))
        assert B["by2|title_note_pos"]["notes"] == [
            _CLK % "14", _CLK % "13"] * 2
        assert B["by2|orient_pos"]["notes"] == \
            B["by2|title_pos_orient"]["notes"] == \
            [_CLK % "13"] * 2 + _orient("bogus")

    def test_bys_own_come_last(self):
        """After every panel's notes and by()'s legend()'s."""
        B = T["bytitle"]
        tail = [_CLK % "13"] * 2
        assert B["by2|title_pos_lalign"]["notes"][-2:] == tail
        assert len(B["by2|title_pos_lalign"]["notes"]) == 6
        assert B["by2|title_pos_graph_title"]["notes"] == \
            [_CLK % "14"] * 4 + tail
        assert B["by2|title_pos_legend_pos"]["notes"] == [_CLK % "14"] + tail

    def test_the_orientation_rule(self):
        """Every orientation() row: tb_orientstyle's line, and
        anglestyle's when it does not read the word, once a panel."""
        n = 0
        for k, row in T["orient"].items():
            place, case = k.split("|")
            if case in ("all_pos", "all_orient", "title_subtitle",
                        "title_pos_orient"):
                continue
            panels = {"one": 1, "by2": 2, "by5": 5}[place]
            want = _orient(_word(row["cmd"])) * panels
            assert row["notes"] == want, k
            n += 1
        assert n >= 25
        O = T["orient"]
        assert O["one|title_45"]["notes"] == [_TB % "45"]
        assert O["one|title_400"]["notes"] == [_TB % "400"]
        assert sorted(O["one|title_subtitle"]["notes"]) == sorted(
            _orient("bogus") + _orient("other"))

    def test_the_order_rule(self):
        """The graph legend()'s order() line once a panel, as printed,
        plain; none for by()'s own legend(order()) or a number past the
        keys; on the stream quietly shows."""
        O = T["order"]
        n = 0
        for k, row in O.items():
            mine = [s for s in row["lines"] if "order()" in s]
            own = re.search(r"by\([^,]*, *(total )?legend\(", row["cmd"])
            if own or k.endswith("range"):
                assert mine == [], k
                continue
            if k == "quietly|named":
                assert row["notes"] == _orient("bogus"), k
                continue
            if k == "by2|probe":
                assert mine == [_ORDER] * 2, k
                continue
            panels = {"one": 1, "two": 1, "quietly": 1, "by1": 1, "by2": 2,
                      "by2_two": 2, "by2_total": 3,
                      "by5_two": 5}[k.split("|")[0]]
            assert mine == [_ORDER] * panels, k
            n += 1
            assert not [s for s in row["notes"] if "order()" in s], k
        assert n == 11


class TestTheAxisTitles:
    """The renderer's axis-title orientation() notes (dash.ado prints the
    titles')."""

    @pytest.mark.parametrize("opt", ("xtitle", "ytitle"))
    @pytest.mark.parametrize("word", ("bogus", "h", "45"))
    def test_twoways_lines(self, opt, word):
        warns = _saved_go([plot_for("scatter", {})],
                          {opt: "A, orientation(%s)" % word})
        got = ["(note:  %s)" % m.group(1) for m in map(_NS.match, warns) if m]
        assert sorted(got) == sorted(
            T["orient"]["one|%s_%s" % (opt, word)]["notes"]), warns


    @pytest.mark.parametrize("opt", ("xtitle", "ytitle"))
    def test_once_a_panel_saved_and_served(self, opt):
        """The saved page's half (the served app's is in
        test_note_title_served.py)."""
        std_w = _saved_go([plot_for("scatter", {})],
                          {"by": "foreign", opt: "A, orientation(bogus)"})
        want = sorted(T["orient"]["by2|%s_bogus" % opt]["notes"])
        got = ["(note:  %s)" % m.group(1)
               for m in map(_NS.match, std_w) if m]
        assert sorted(got) == want, std_w


class TestNotNamedTwice:
    """A word tb_orientstyle does not read is twoway's to note; dash's own
    "not implemented" line does not name it again."""

    @pytest.mark.parametrize("go", (
        {"l1title": "S, orientation(bogus)"},
        {"t1title": "S, orientation(zz)"},
        {"by": "foreign", "subtitle": "S, orientation(bogus)"},
        {"by": "foreign", "l1title": "S, orientation(bogus)"}))
    def test_a_word_twoway_notes(self, go):
        warns = _saved_go([plot_for("scatter", {})], go)
        assert not [w for w in warns if "not implemented" in w
                    and "orientation" in w], warns

    def test_a_word_twoway_reads_stays_named(self):
        warns = _saved_go([plot_for("scatter", {})],
                          {"l1title": "S, orientation(vertical)"})
        assert [w for w in warns if "not implemented" in w
                and "orientation(vertical)" in w], warns



class TestBysOwnTitles:
    """by()'s own titles' notes, which dash.ado keeps as by_notes: printed
    after the panels, a sentence twice when twoway prints it twice."""

    def test_their_notes_in_order(self):
        """The saved page's half (the served app's is in
        test_note_title_served.py)."""
        row = T["bytitle"]["by2|all_pos_orient"]["notes"]
        texts = [s[len("(note:  "):-1] for s in row]
        warns = _saved_notes([plot_for("scatter", {})], {"by": "foreign"},
                             {"by_notes": texts})
        got = [w.split(": ", 1)[1] for w in warns
               if "not found in class" in w]
        assert got == texts, ("saved", warns)


class TestTheOrderLine:
    """The order() line: printed plain on the error stream, and again on
    each later by() panel."""

    @pytest.mark.parametrize("text", (
        "dash: " + _ORDER, "dash twoway#3: " + _ORDER,
        "dash: x(1 2) not an integer, option order() ignored"))
    def test_plain_on_the_error_stream(self, text):
        calls = []

        class _T:
            @staticmethod
            def errprintln(s):
                calls.append(("err", s))

            @staticmethod
            def displayln(s):
                calls.append(("txt", s))

        class _S:
            SFIToolkit = _T

        line = dr._dash_emit_note(text, sfi=_S)
        assert line == text.split(": ", 1)[1]
        assert calls == [("err", "{txt}" + line)]


    @pytest.mark.parametrize("by, panels", (
        ("foreign", 2), ("foreign, total", 3)))
    def test_once_a_panel(self, by, panels):
        """dash.ado prints the first panel's; the renderer each later
        panel's: the saved page's half (the served app's is in
        test_note_title_served.py)."""
        warns = _saved_notes([plot_for("scatter", {})], {"by": by},
                             {"repeat_notes": [_ORDER]})
        mine = [w for w in warns if w.endswith(_ORDER)]
        assert len(mine) == len(set(mine)) == panels - 1, ("saved", warns)

