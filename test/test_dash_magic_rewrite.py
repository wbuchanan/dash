"""test_dash_magic_rewrite.py -- dash_magic.py's cell rewriter (WP-51 NB-1,
NB-2; section 51-03).

dash_magic.py turns the twoway commands of a notebook cell into dash
commands, and graph export, combine, save and display into _dash_skip, by
text alone, at the start of each statement.  This file holds it to:

* the rows of test/fixtures/dash_magic_rewrite.tsv (hand-written cases, one
  per behaviour, each tagged with its family): each row's rewrite and
  events (``TestRows``), and on every row the invariants -- the line count
  and every untouched byte kept, only the command word changed, never
  ``dash twoway``, rewriting twice changes nothing, ``first_line`` shifts
  the lines and skip numbers (``TestInvariants``);
* the word sets Stata accepts, measured by scripts/extract_wp51_truth.do
  into test/fixtures/wp51_command_words_truth.json (index PD-51.3, P4-3:
  a spelling counts only when its effect was seen) (``TestTheTableFollowsStata``);
* the splitter, the prefix stripper, the helpers and the line form;
* the module imports only the standard library (index PD-51.4).

The S03 blocks of test/test_wp51_truth.cscript run each row's original in
Stata and its rewrite through dash (Q5103-1, Q5103-2).
"""
import ast
import json
import os
import re
import subprocess
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(_HERE)
sys.path.insert(0, ROOT)

import dash_magic as dm  # noqa: E402
from dash_magic import Event, Statement  # noqa: E402,F401
from common_helpers import json_reader  # noqa: E402,F401
from magic_rewrite_helpers import _decode, _rows  # noqa: E402

_TRUTH = os.path.join(_HERE, "fixtures", "wp51_command_words_truth.json")
_TRUTH52 = os.path.join(_HERE, "fixtures", "wp52_command_words_truth.json")
_TRUTH53 = os.path.join(_HERE, "fixtures", "wp53_command_words_truth.json")


_ROWS = _rows()
_FAMILIES = sorted({r["family"] for r in _ROWS})


_truth = json_reader(_TRUTH)
_truth52 = json_reader(_TRUTH52)
_truth53 = json_reader(_TRUTH53)
_truth54 = json_reader(os.path.join(_HERE, "fixtures",
                                    "wp54_command_words_truth.json"))


_LINE_END = re.compile(r"\r\n|\r|\n")


def _physical(text):
    return _LINE_END.split(text)


class TestRows:

    def test_the_reader_refuses_an_unknown_escape(self):
        with pytest.raises(ValueError, match=r"unknown escape \\q"):
            _decode("a\\qb", "x")
        assert _decode("a\\nb\\rc\\td\\\\e", "x") == "a\nb\rc\td\\e"

    def test_every_row_has_a_known_family_and_unique_id(self):
        ids = [r["id"] for r in _ROWS]
        assert len(ids) == len(set(ids)), ids
        assert len(_ROWS) >= 75, len(_ROWS)
        for r in _ROWS:
            assert r["id"].rsplit("-", 1)[0] == r["family"], r["id"]
            assert r["data"] in ("auto", "ts", "none"), r["id"]
            assert re.fullmatch(r"-?\d+|!|-", r["parity"]), r["id"]

    @pytest.mark.parametrize("family", _FAMILIES)
    def test_family(self, family):
        bad = []
        for r in (r for r in _ROWS if r["family"] == family):
            got = dm.rewrite_cell(r["input"])
            if got.text != r["expected"] or got.events != r["events"]:
                bad.append("%s:\n  text   %r\n  want   %r\n  events %r\n  want   %r"
                           % (r["id"], got.text, r["expected"], got.events,
                              r["events"]))
        assert not bad, "\n".join(bad)


def _program_body_lines(text, events):
    """The physical lines (1-based) of the program bodies that have a
    program event: the program line to the next line that is `end'."""
    lines = _physical(text)
    out = set()
    for e in events:
        if e.kind != "program":
            continue
        for k in range(e.line, len(lines) + 1):
            out.add(k)
            if k > e.line and re.fullmatch(r"[ \t]*end[ \t]*", lines[k - 1]):
                break
    return out


_TWOWAY_SPAN = None
_WORDCH = re.compile(r"\w")


def _spelling(middle):
    """True when *middle* is a twoway span of the table: a twoway word, or
    a graph word, blanks and a graph-twoway word."""
    global _TWOWAY_SPAN
    if _TWOWAY_SPAN is None:
        alt = lambda ws: "|".join(sorted(ws, key=len, reverse=True))  # noqa: E731
        _TWOWAY_SPAN = re.compile(
            r"(?:%s)|(?:%s)[ \t]+(?:%s)" % (
                alt(dm._TWOWAY_WORDS), alt(dm._GRAPH_WORDS),
                alt(dm._GRAPH_TWOWAY_WORDS)))
    return _TWOWAY_SPAN.fullmatch(middle) is not None


class TestInvariants:

    def test_line_count_is_kept(self):
        for r in _ROWS:
            out = dm.rewrite_cell(r["input"]).text
            assert len(_physical(out)) == len(_physical(r["input"])), r["id"]

    def test_only_the_command_word_changes(self):
        for r in _ROWS:
            out = dm.rewrite_cell(r["input"]).text
            a = dm.split_statements(r["input"])
            b = dm.split_statements(out)
            assert len(a) == len(b), r["id"]
            for sa, sb in zip(a, b):
                x, y = sa.text, sb.text
                p = 0
                while p < min(len(x), len(y)) and x[p] == y[p]:
                    p += 1
                # An insertion before a word that begins as `dash' does
                # (`dotplot'): a common start that ends inside a word of
                # the typed text is given back.
                while 0 < p < len(x) and _WORDCH.match(x[p - 1]) \
                        and _WORDCH.match(x[p]):
                    p -= 1
                x, y = x[p:], y[p:]
                q = 0
                while q < min(len(x), len(y)) and x[-1 - q] == y[-1 - q]:
                    q += 1
                # `graph' and `dash' end in the same letter: the common
                # end is given back up to a word boundary of the typed text.
                while q and len(x) > q and _WORDCH.match(x[len(x) - q]) \
                        and _WORDCH.match(x[len(x) - q - 1]):
                    q -= 1
                mx, my = x[:len(x) - q], y[:len(y) - q]
                if mx == my == "":
                    continue
                if re.fullmatch(r"_dash_skip \d+ ", my):
                    assert mx == "", (r["id"], mx, my)
                    continue
                # `dash __command ' goes before the four commands that are
                # twoway types too (P4-7).
                assert my in ("dash", "dash ", "dash __command "), (
                    r["id"], mx, my)
                assert my != "dash __command " or mx == "", (r["id"], mx)
                nxt = re.match(r"[ \t]*(\w*)", x[len(mx):]).group(1)
                assert mx == "" or _spelling(mx) or (
                    mx in dm._GRAPH_WORDS
                    and nxt in dm._FAMILY_FIRST_WORDS), (r["id"], mx, my)

    def test_no_dash_twoway(self):
        pat = re.compile(r"(?i)(?<![\w.])dash\s+(?:(?:gr|graph)\s+)?"
                         r"(?:tw|two|twow|twowa|twoway)(?!\w)")
        # `dash graph' is written only before graph bar's and graph
        # dot's words (D-52-08.c).
        fam = re.compile(r"(?<![\w.])dash\s+(?:gr|graph)\s+(\w+)")
        for r in _ROWS:
            out = dm.rewrite_cell(r["input"]).text
            for s in dm.split_statements(out):
                assert not pat.search(s.masked), (r["id"], s.text)
                for w in fam.findall(s.masked):
                    assert w in dm._GRAPH_BAR_WORDS | dm._GRAPH_DOT_WORDS, (
                        r["id"], s.text)

    def test_rewriting_twice_changes_nothing(self):
        for r in _ROWS:
            once = dm.rewrite_cell(r["input"])
            twice = dm.rewrite_cell(once.text)
            assert twice.text == once.text, r["id"]
            assert all(e.kind == "do-file" for e in twice.events), (
                r["id"], twice.events)

    def test_first_line_shifts_lines_and_skip_numbers(self):
        def shift(m):
            n = int(m.group(1))
            return "_dash_skip %d " % (n + 1 if n >= 1 else 0)
        for r in _ROWS:
            got = dm.rewrite_cell(r["input"], first_line=2)
            want = tuple(Event(e.line + 1, e.kind, e.detail)
                         for e in r["events"])
            assert got.events == want, r["id"]
            assert got.text == re.sub(r"_dash_skip (\d+) ", shift,
                                      r["expected"]), r["id"]
        with pytest.raises(ValueError, match="first_line must be 1 or more"):
            dm.rewrite_cell("scatter mpg weight", first_line=0)

    def test_every_byte_is_kept(self):
        for r in _ROWS:
            got = dm.rewrite_cell(r["input"])
            for ch in ("\r", "\n", ";"):
                assert got.text.count(ch) == r["input"].count(ch), (r["id"], ch)
            evlines = {e.line for e in got.events}
            body = _program_body_lines(r["input"], got.events)
            a, b = _physical(r["input"]), _physical(got.text)
            for k, (la, lb) in enumerate(zip(a, b), 1):
                if k in evlines or k in body:
                    continue
                assert la == lb, (r["id"], k, la, lb)


# ---------------------------------------------------------------------------
# The word sets are Stata's, measured (D-51-03.b, P4-3)
# ---------------------------------------------------------------------------

def _accepted(truth, group):
    """The words of *group* whose probe Stata accepted: rc 0 and the
    group's effect seen (rc 0 alone never counts, P4-3)."""
    return {v["word"] for k, v in truth.items()
            if k != "_meta" and v["group"] == group
            and v["rc"] == 0 and v["effect"] is True}


def _words(truth, group):
    return {v["word"] for k, v in truth.items()
            if k != "_meta" and v["group"] == group}


def _probes(truth, group):
    return [v for k, v in sorted(truth.items())
            if k != "_meta" and v["group"] == group]


_DRAWING = ("twoway", "graph_twoway", "shortcut", "shortcut_ts",
            "shortcut_tsr")
_GROUPS = ("twoway", "graph_twoway", "shortcut", "capture", "quietly",
           "noisily", "frame", "version", "do", "program", "program_define",
           "case", "by", "bare", "export", "combine", "save", "display")
#: The graph families' groups, measured in wp52_command_words_truth.json
#: (bar, hbar, dot) and wp53_command_words_truth.json (the others).
_FAMILY_GROUPS = ("graph_bar", "graph_hbar", "graph_dot", "graph_box",
                  "graph_hbox", "graph_pie", "graph_matrix")
#: The sixteen commands of WP-54, measured in
#: wp54_command_words_truth.json, and what each spelling is typed with.
_COMMAND_ARGS = {"qqplot": "mpg weight", "lowess": "mpg weight",
                 "lpoly": "mpg weight",
                 "grmeanby": "foreign rep78, summarize(mpg)"}
_COMMAND_GROUPS = tuple("cmd_" + c for c in sorted(
    _truth54()["command_words"]))
#: `gr pie' is `graph pie': the fixture's comparison says the two SVG files
#: differ, and they do in their clipPath ids alone (measured 09dec2026).
_SAME_AS_GRAPH = {("gr", "pie")}
#: NB-2's groups: graph + the subcommand words, and the module set of each.
_SKIP_GROUPS = {"export": "_EXPORT_WORDS", "combine": "_COMBINE_WORDS",
                "save": "_SAVE_WORDS", "display": "_DISPLAY_WORDS"}

#: The case probes Stata accepted when measured (19nov2026, the fixture's
#: _meta): `Graph twoway ...', `graph Twoway ...' and `Graph export ...'
#: draw or export.  The index (M2) rewrites lower case only, so the
#: rewriter leaves every case probe to Stata; section 51-03 asked for a
#: stop and a report if any case probe was accepted, and these three are
#: reported for the maintainer's ruling.  Every other case probe is refused.
_CASE_ACCEPTED_BY_STATA = frozenset({"Graph_twoway", "graph_Twoway",
                                     "Graph_export"})


class TestTheTableFollowsStata:

    def test_the_fixture_is_measured(self):
        t = _truth()
        meta = t["_meta"]
        for k in ("stata_version", "born_date", "dash_commit", "extracted",
                  "source"):
            assert meta.get(k), k
        assert meta["source"] == "scripts/extract_wp51_truth.do"
        groups = {v["group"] for k, v in t.items() if k != "_meta"}
        assert set(_GROUPS) | set(_DRAWING) | {"which"} <= groups, groups
        # 282 probes (section 51-03, Stata truth).
        assert len(t) - 1 == 282, len(t) - 1
        for k, v in t.items():
            if k == "_meta":
                continue
            assert set(v) == {"group", "word", "cmd", "rc", "lines",
                              "effect"}, k
            if v["group"] in ("capture",):
                assert v["cmd"].count("\n") == 1, k
            if v["group"].startswith("program"):
                assert v["cmd"].count("\n") == 3, k

    @pytest.mark.parametrize("group", _GROUPS + _FAMILY_GROUPS
                             + _COMMAND_GROUPS
                             + ("wp55", "wp56", "wp57", "wp57b"))
    def test_group(self, group):
        if group in ("wp55", "wp56", "wp57", "wp57b"):
            # The commands that draw from a fitted model or from margins
            # (WP-55), the time-series, survival and epidemiology graphs
            # (WP-56) and the control charts, multivariate, meta, power
            # and lasso plots (WP-57a), and the treatment-effect, item-
            # response, Bayesian and model-averaging graphs (WP-57b): a
            # line is rewritten if and only if Stata
            # drew from it (with the model it needs in memory: the same
            # line after another model is the same line).
            with open(os.path.join(_HERE, "fixtures",
                                   "%s_command_words_truth.json" % group),
                      encoding="utf-8") as fh:
                cases = json.load(fh)["cases"]
            drew = {}
            for c in cases:
                drew[c["typed"]] = drew.get(c["typed"], False) or (
                    c["rc"] == 0 and c["graphs"] >= 1)
            assert len(drew) > 80 and sum(drew.values()) > 30
            for line, want in drew.items():
                assert (dm.rewrite_line(line).text != line) is want, line
                if want:
                    assert dm.rewrite_line(line).text == "dash " + line
            return
        if group in _COMMAND_GROUPS:
            # A command's spelling is rewritten if and only if Stata drew
            # the command's graph with it.
            cmd = group[len("cmd_"):]
            sp = _truth54()["command_words"][cmd]["spellings"]
            assert sp[cmd]["rc"] == 0 and sp[cmd]["graphs"] == 1, sp[cmd]
            for word, v in sp.items():
                line = "%s %s" % (word, _COMMAND_ARGS.get(cmd, "mpg"))
                drew = v["rc"] == 0 and v["graphs"] == 1
                assert (dm.rewrite_line(line).text != line) is drew, line
            return
        if group in _FAMILY_GROUPS:
            # The families: a line is rewritten if and only if Stata
            # drew the family's graph with it.
            fam = group[len("graph_"):]
            t = _truth52() if fam in ("bar", "hbar", "dot") else _truth53()
            lines = [("%s %s mpg, over(foreign)" % (g["word"], fam),
                      g["rc"][fam] == 0 and (
                          g["same_graph_as_graph"][fam]
                          or (g["word"], fam) in _SAME_AS_GRAPH))
                     for g in t["graph_words"]]
            lines += [(v["cmd"], v["rc"] == 0 and v["same_graph_as_full"])
                      for v in t["type_words"][fam]["rows"]]
            assert len(lines) >= 8 and any(d for _, d in lines), lines
            for cmd, drew in lines:
                assert (dm.rewrite_line(cmd).text != cmd) is drew, cmd
            return
        t = _truth()
        acc = _accepted(t, group)
        if group == "twoway":
            assert acc == set(dm._TWOWAY_WORDS)
        elif group == "graph_twoway":
            assert acc == {"%s %s" % (g, w) for g in dm._GRAPH_WORDS
                           for w in dm._GRAPH_TWOWAY_WORDS}
        elif group == "shortcut":
            union = set()
            for g in ("shortcut", "shortcut_ts", "shortcut_tsr"):
                union |= _accepted(t, g)
            assert union == set(dm._SHORTCUT_WORDS)
        elif group in ("capture", "quietly", "noisily"):
            want = {"capture": dm._CAPTURE_WORDS, "quietly": dm._QUIETLY_WORDS,
                    "noisily": dm._NOISILY_WORDS}[group]
            assert {w.rstrip(":") for w in acc} == set(want)
            for w in {w.rstrip(":") for w in _words(t, group)}:
                for colon in ("", ":"):
                    cell = "%s%s twoway scatter mpg weight" % (w, colon)
                    out = dm.rewrite_line(cell).text
                    if w in want:
                        assert out == "%s%s dash scatter mpg weight" % (
                            w, colon), cell
                    else:
                        assert out == cell, cell
        elif group == "frame":
            assert acc == set(dm._FRAME_WORDS) | {"frame_space"}
            for w in _words(t, group) - {"frame_space"}:
                cell = "%s default: scatter mpg weight" % w
                out = dm.rewrite_line(cell).text
                assert out == (cell.replace(": ", ": dash ", 1)
                               if w in dm._FRAME_WORDS else cell), cell
            assert dm.rewrite_line("frame default : line mpg weight").text == (
                "frame default : dash line mpg weight")
        elif group == "version":
            assert acc == set(dm._VERSION_WORDS) | {"version_19_5"}
            for w in _words(t, group) - {"version_19_5"}:
                cell = "%s 19: scatter mpg weight" % w
                out = dm.rewrite_line(cell).text
                assert out == (cell.replace(": ", ": dash ", 1)
                               if w in dm._VERSION_WORDS else cell), cell
            assert dm.rewrite_line("version 19.5: line mpg weight").text == (
                "version 19.5: dash line mpg weight")
        elif group == "do":
            assert acc == set(dm._DO_WORDS)
            for w in _words(t, group):
                ev = dm.rewrite_line('%s "zz51.do"' % w).events
                assert ev == ((Event(1, "do-file", w),) if w in dm._DO_WORDS
                              else ()), w
        elif group == "program":
            assert acc == set(dm._PROGRAM_WORDS)
            for w in _words(t, group):
                got = dm._program_name("%s zz51pg" % w, 0)
                assert got == ("zz51pg" if w in dm._PROGRAM_WORDS else None), w
        elif group == "program_define":
            assert acc == set(dm._DEFINE_WORDS)
            for w in _words(t, group):
                got = dm._program_name("program %s zz51pg" % w, 0)
                assert (got == "zz51pg") is (w in dm._DEFINE_WORDS), (w, got)
        elif group == "case":
            # Lower case only (M2): every case probe is left to Stata.
            assert acc == set(_CASE_ACCEPTED_BY_STATA), acc
            for v in _probes(t, group):
                for line in v["cmd"].split("\n"):
                    assert dm.rewrite_line(line).text == line, line
        elif group == "by":
            # twoway is not byable: by/bysort are not prefixes, and
            # Stata's own refusal (r(190)) is kept.
            for v in _probes(t, group):
                assert v["rc"] == 190, v
                assert dm.rewrite_line(v["cmd"]).text == v["cmd"], v
        elif group == "bare":
            # No argument, no rewrite (P4-14).
            for v in _probes(t, group):
                assert dm.rewrite_line(v["cmd"]).text == v["cmd"], v
        elif group in _SKIP_GROUPS:
            words = getattr(dm, _SKIP_GROUPS[group])
            assert acc == {"%s %s" % (g, w) for g in dm._GRAPH_WORDS
                           for w in words}
            for v in _probes(t, group):
                got = dm.rewrite_line(v["cmd"])
                if v["word"] in acc:
                    assert got.text == "_dash_skip 1 " + v["cmd"], v["cmd"]
                    assert got.events == (
                        Event(1, "skipped-" + group, v["word"]),), v["cmd"]
                else:
                    assert got.text == v["cmd"] and not got.events, v["cmd"]
        if group in _DRAWING or group == "shortcut":
            for g in (("shortcut", "shortcut_ts", "shortcut_tsr")
                      if group == "shortcut" else (group,)):
                acc_g = _accepted(t, g)
                for v in _probes(t, g):
                    out = dm.rewrite_line(v["cmd"]).text
                    if v["word"] not in acc_g:
                        assert out == v["cmd"], v["cmd"]
                    elif g in ("twoway", "graph_twoway"):
                        rest = v["cmd"][len(v["word"]):]
                        assert out == "dash" + rest, v["cmd"]
                    else:
                        assert out == "dash " + v["cmd"], v["cmd"]


# ---------------------------------------------------------------------------
# The splitter, the prefix stripper, the helpers and the line form
# ---------------------------------------------------------------------------

class TestSplitStatements:

    _CASES = (
        # /// joins the next line; the comment after it is masked.
        ("twoway scatter mpg weight ///\n    || line mpg weight\nsummarize mpg",
         [(1, "twoway scatter mpg weight ///\n    || line mpg weight",
           "twoway scatter mpg weight    \n    || line mpg weight"),
          (3, "summarize mpg", "summarize mpg")]),
        # /* */ across lines: the statement's line is its first code.
        ("/* a\nb */ display 1",
         [(2, "/* a\nb */ display 1", "    \n     display 1")]),
        # A nested comment ends at its matching */.
        ("/* a /* b */ c */ x", [(1, "/* a /* b */ c */ x",
                                  " " * 18 + "x")]),
        # #delimit ; holds two statements on one line; #delimit lines are
        # not statements.
        ("#delimit ;\nsysuse auto, clear; scatter mpg weight;\n#delimit cr",
         [(2, "sysuse auto, clear", "sysuse auto, clear"),
          (2, " scatter mpg weight", " scatter mpg weight")]),
        # A mata block is skipped up to its end line.
        ("mata:\nline = 3\nend\nscatter mpg weight",
         [(1, "mata:", "mata:"), (4, "scatter mpg weight",
                                  "scatter mpg weight")]),
        # A string holding // is not a comment; the comment after it is.
        ('display "a // b" // note',
         [(1, 'display "a // b" // note', 'display "' + " " * 6 + '" '
           + " " * 7)]),
        # A compound quote nests a plain quote.
        ('local x `"say "tw" here"\'',
         [(1, 'local x `"say "tw" here"\'', 'local x `"' + " " * 13 + '"\'')]),
        # A * comment is masked whole and not returned; \r\n and a lone \r
        # end lines.
        ("* tw scatter a b\r\nline a b\rsc a b",
         [(2, "line a b", "line a b"), (3, "sc a b", "sc a b")]),
    )

    def test_lines_offsets_and_masks(self):
        for text, want in self._CASES:
            got = dm.split_statements(text)
            assert [(s.line, s.text, s.masked) for s in got] == want, text
            for s in got:
                assert isinstance(s, Statement)
                assert text[s.start:s.end] == s.text
                assert len(s.masked) == len(s.text)


class TestStripPrefixes:

    _CASES = (
        ("qui: tw scatter", "tw scatter"),
        ("cap noi scatter a b", "scatter a b"),
        ("n line a b", "line a b"),
        ("q line a b", "q line a b"),
        ("frame default: twoway scatter", "twoway scatter"),
        ("frames default: line a b", "line a b"),
        ("frame change x", "frame change x"),
        ("version 19: scatter a b", "scatter a b"),
        ("version 19.5 : line a b", "line a b"),
        ("version 19 scatter a b", "version 19 scatter a b"),
        ("} else scatter a b", "scatter a b"),
        ("else {", "{"),
        ("} else {", "{"),
        ("if c(N) > 0 line mpg", "line mpg"),
        ("if 1 twoway scatter", "twoway scatter"),
        ("if x {", "if x {"),
        ("capture {", "{"),
        ("quietly noisily: version 19.5: frame default: line a b", "line a b"),
        ("   \n  qui tw x", "tw x"),
    )

    def test_command_position(self):
        for masked, rest in self._CASES:
            pos = dm.strip_prefixes(masked, 0)
            assert masked[pos:] == rest, (masked, masked[pos:])

    def test_it_starts_at_pos(self):
        assert dm.strip_prefixes("x qui line a", 2) == 6


class TestRewriteLine:

    def test_one_statement_and_no_newline(self):
        for bad in ("a\nb", "a\rb", "a\r\nb\n"):
            with pytest.raises(ValueError, match="rewrite_line takes one line"):
                dm.rewrite_line(bad)
        for end in ("\r\n", "\n", "\r", ""):
            got = dm.rewrite_line("scatter mpg weight" + end)
            assert got.text == "dash scatter mpg weight" + end, end
            assert got.events == (Event(1, "rewritten", "scatter"),)
        assert dm.rewrite_line("display 1").events == ()


class TestHelpers:

    def test_delimit_mode(self):
        for line, want in (("#delimit ;", ";"), ("#d ;", ";"),
                           ("  #delim cr", "cr"), ("#delimit ;\r", ";"),
                           ("#delimit cr\r", "cr"), ("#de;", ";"),
                           ("#delimit\t;  ", ";"),
                           ("#  delimit ;", None), ("#delimitx ;", None),
                           ("#delimit", None), ("#delimit ; x", None),
                           ("#dcr", None), ("display 1", None),
                           ("# ;", None)):
            assert dm._delimit_mode(line) == want, line

    def test_block_kind(self):
        for masked, pos, want in (("mata:", 0, "mata"), ("mata", 0, "mata"),
                                  ("mata :", 0, "mata"),
                                  ("mata: x = 1", 0, None),
                                  ("matax", 0, None),
                                  ("python:", 0, "python"),
                                  ("python: x = 1", 0, None),
                                  ("java", 0, "java"), ("java: x", 0, None),
                                  ("input str10 s x", 0, "input"),
                                  ("inp x", 0, "input"), ("in x", 0, None),
                                  ("inputx", 0, None),
                                  ("quietly mata", 8, "mata"),
                                  ("display 1", 0, None)):
            assert dm._block_kind(masked, pos) == want, masked

    def test_is_end(self):
        for line in ("end", "  end  ", "end;", "end // x", "end /* x",
                     "end\r", "\tend ;"):
            assert dm._is_end(line) is True, line
        for line in ("ending", "end x", "* end", "", "endx"):
            assert dm._is_end(line) is False, line

    def test_word(self):
        assert dm._word("tw scatter", 0) == ("tw", 2)
        assert dm._word("a_b1 c", 0) == ("a_b1", 4)
        assert dm._word("x(1)", 0) == ("x", 1)
        assert dm._word("(x)", 0) == ("", 0)
        assert dm._word("  x", 0) == ("", 0)
        assert dm._word("  x", 2) == ("x", 3)
        assert dm._word("1x", 0) == ("", 0)
        assert dm._word("", 0) == ("", 0)

    def test_if_command(self):
        for masked, rest in (("if 1 twoway scatter", "twoway scatter"),
                             ("if c(N) > 0 scatter a b", "scatter a b"),
                             ('if " " == " " sc a b', "sc a b"),
                             ("if `line' == 1 line a b", "line a b"),
                             ("if !x line a", "line a"),
                             ("if (a | b) & c line a", "line a"),
                             ("if x[1] == 2 sc a b", "sc a b"),
                             ("if $x line a", "line a"),
                             ("if ${x} > 1 line a", "line a"),
                             ("if .a == . line a", "line a"),
                             ("if 1.5 > .5 line a", "line a"),
                             ("if 0 display 1", "display 1")):
            pos = dm._if_command(masked, 2)
            assert pos is not None and masked[pos:] == rest, (masked, pos)
        for masked in ("if x {", "if x", "if `i' == 1 {", "if", "if 1 =="):
            assert dm._if_command(masked, 2) is None, masked

    def test_scanning_helpers(self):
        # _skip: past blanks, line ends included.
        assert dm._skip("a  \t\r\n b", 1) == 7
        assert dm._skip("ab", 1) == 1
        # _bounded: a word ends at the end, a blank, (, , or |.
        for masked, end, want in (("tw", 2, True), ("tw x", 2, True),
                                  ("tw(x)", 2, True), ("sc,", 2, True),
                                  ("tw|", 2, True), ("twx", 2, False),
                                  ("sc[aw=x]", 2, False)):
            assert dm._bounded(masked, end) is want, masked
        # _line_of: \r\n, \r and \n each end one line.
        assert [dm._line_of("a\r\nb\rc\nd", k) for k in (0, 3, 5, 7)] == [
            1, 2, 3, 4]
        # _operand_end and _close: the operands of the if rule.
        for masked, p, want in (("c(N) > 0", 0, 4), ("x[1] y", 0, 4),
                                ("12.5 x", 0, 4), (".a x", 0, 2),
                                ('" " x', 0, 3), ("`a`b'' x", 0, 6),
                                ('`"  "\' x', 0, 6), ("$x y", 0, 2),
                                ("${a b} y", 0, 6), ("(a (b)) c", 0, 7),
                                ("== 1", 0, None), ("{", 0, None)):
            assert dm._operand_end(masked, p) == want, masked
        assert dm._close("(a [b] (c)) d", 0) == 11
        assert dm._close("(a", 0) == 2

    def test_program_name(self):
        for masked, pos, want in (
                ("program zz", 0, "zz"),
                ("program define zz, rclass", 0, "zz"),
                ("pr de zz", 0, "zz"),
                ("program zz51p, rclass", 0, "zz51p"),
                ("capture program drop zz", 8, None),
                ("program dir", 0, None), ("program list zz", 0, None),
                ("program drop _all", 0, None), ("program _all", 0, None),
                ("program", 0, None), ("program define", 0, None),
                ("program define , rclass", 0, None),
                ("display 1", 0, None), ("p zz", 0, None)):
            assert dm._program_name(masked, pos) == want, masked

    def test_match(self):
        m = dm._match
        assert m("twoway scatter mpg weight", 0) == (0, 6, "dash", "rewritten")
        assert m("twoway(scatter)", 0) == (0, 6, "dash ", "rewritten")
        assert m("gr  tw line a b", 0) == (0, 6, "dash", "rewritten")
        assert m("graph twowa(line a b)", 0) == (0, 11, "dash ", "rewritten")
        assert m("scatter mpg", 0) == (0, 0, "dash ", "rewritten")
        assert m("tsrline a b", 0) == (0, 0, "dash ", "rewritten")
        assert m("qui: tw scatter", 5) == (5, 7, "dash", "rewritten")
        assert m("do x.do", 0) == (0, 0, "", "do-file")
        assert m("graph export x.png", 0) == (0, 0, "_dash_skip {n} ",
                                               "skipped-export")
        assert m("gr  expor x.png", 0) == (0, 0, "_dash_skip {n} ",
                                            "skipped-export")
        assert m("gr combine g1 g2", 0) == (0, 0, "_dash_skip {n} ",
                                             "skipped-combine")
        assert m("graph save g1 x", 0) == (0, 0, "_dash_skip {n} ",
                                            "skipped-save")
        assert m("graph di g1", 0) == (0, 0, "_dash_skip {n} ",
                                        "skipped-display")
        assert m("graph display", 0) == (0, 0, "_dash_skip {n} ",
                                          "skipped-display")
        assert m("graph bar mpg", 0) == (0, 0, "dash ", "rewritten")
        assert m("gr dot mpg", 0) == (0, 0, "dash ", "rewritten")
        assert m("graph hbar mpg", 0) == (0, 5, "dash", "rewritten")
        assert m("graph box mpg", 0) == (0, 5, "dash", "rewritten")
        assert m("gr pie, over(a)", 0) == (0, 2, "dash", "rewritten")
        assert m("graph mat a b", 0) == (0, 5, "dash", "rewritten")
        assert m("qnorm mpg", 0) == (0, 0, "dash ", "rewritten")
        assert m("qui gladder mpg", 4) == (4, 4, "dash ", "rewritten")
        assert m("hist mpg", 0) == (0, 0, "dash __command ", "rewritten")
        assert m("lpoly a b, degree(1)", 0) == (0, 0, "dash __command ",
                                                "rewritten")
        # The graphs from a fitted model (55-11): a word that is enough
        # alone, the two-word commands, and graph / nograph.
        assert m("marginsplot", 0) == (0, 0, "dash ", "rewritten")
        assert m("qui estat coefplot", 4) == (4, 4, "dash ", "rewritten")
        assert m("fp plot, residuals(none)", 0) == (0, 0, "dash ",
                                                    "rewritten")
        assert m("roctab a b, summary gr", 0) == (0, 0, "dash ", "rewritten")
        for masked in ("avplot", "fp plot", "fp plo, x", "estat coef",
                       "roctab a b", "roccomp a b, plot1opts(graph)",
                       "lroc, nograph", "lsens, title(x) nog",
                       "grmap, activate"):
            assert m(masked, 0) is None, masked
        # (WP-58: a forest plot, in Stata's short spelling too, and a
        # map are drawn by dash.)
        assert m("meta forestplot, subgroup(g)", 0) == (0, 0, "dash ",
                                                        "rewritten")
        assert m("meta forest", 0) == (0, 0, "dash ", "rewritten")
        assert m("grmap v using shp, id(_ID)", 0) == (0, 0, "dash ",
                                                      "rewritten")
        # (WP-59: the graph types Stata does not have are dash's words,
        # not graph's; the community-contributed parallel command's own
        # lines are left to Stata.)
        for word in sorted(dm._EXTRA_WORDS):
            assert m(word + " a b, over(g)", 0) == (0, 0, "dash ",
                                                    "rewritten"), word
            assert m(word, 0) is None, word
            assert m("graph " + word + " a b", 0) is None, word
        assert len(dm._EXTRA_WORDS) == 16
        # (WP-60: dash network; the network meta-analysis suite's own
        # lines are left to Stata.)
        assert m("network, edges(e, from(a) to(b))", 0) == (
            0, 0, "dash ", "rewritten")
        for masked in ("network setup d n, studyvar(s)", "network meta c",
                       "network forest", "network map"):
            assert m(masked, 0) is None, masked
        assert m("treemap, over(g)", 0) == (0, 0, "dash ", "rewritten")
        for masked in ("parallel setclusters 4", "parallel do f.do",
                       "parallel: gen x = 1", "parallel, by(g): reg y x"):
            assert m(masked, 0) is None, masked
        assert dm._top_options("a b (c, d) if e, f(g, h) ij  k", 0) == [
            "f", "ij", "k"]
        assert dm._top_options("a b", 0) == []
        assert dm._draws("c_roctab", "roctab a b, g", 6)
        assert not dm._draws("c_roctab", "roctab a b, gx", 6)
        assert dm._draws("c_lroc", "lroc, no", 4)
        assert not dm._draws("c_lsens", "lsens, nogra", 5)
        assert dm._draws("c_rvfplot", "rvfplot", 7)
        assert dm._draws("c_tabodds", "tabodds a b, ci", 7)
        assert not dm._draws("c_varstable", "varstable, gr", 9)
        assert not dm._draws("c_estat_phtest", "estat pht, detail", 9)
        assert not dm._draws("c_xcorr", "xcorr a b, t", 5)
        for masked in ("graph expo x.png", "graph comb g1", "graph sav g1",
                       "graph d g1", "graph dir", "gra export x",
                       "graph exportx x", "Graph export x"):
            assert m(masked, 0) is None, masked
        for masked in ("scatter", "scatter   ", "twoway", "graph twoway  ",
                       "tw clear", "two build", "graph twoway notebook",
                       "tw serve", "tw kpi x", "gr tw image a",
                       "twoway twoway scatter", "twoway Twoway s", "tw G x",
                       "tw graph x", "tw t x", "scatter[aw=price] mpg",
                       "twowayx a", "do", "display 1", "graph bar",
                       "graph box", "graph ma a b", "matrix dir",
                       "pie a b", "twoway box mpg", "twoway hbar mpg",
                       "qnorm", "histogram  ", "graph qnorm mpg",
                       "gr gladder mpg", "twoway qnorm mpg", "kdens mpg",
                       "twoway graph bar mpg", "gra bar mpg",
                       "dash scatter a b", "gra twoway x", "twow x",
                       "TWOWAY x", "Scatter a b", "line\n"):
            assert m(masked, 0) is None, masked


class TestStdlibOnly:

    def test_module_level_imports_are_stdlib(self):
        with open(os.path.join(ROOT, "dash_magic.py"), encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        names = []
        for node in tree.body:
            if isinstance(node, ast.Import):
                names += [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names.append((node.module or "").split(".")[0])
        assert names, "no module-level import found"
        bad = [n for n in names if n not in sys.stdlib_module_names]
        assert not bad, bad

    def test_importing_loads_no_ipython(self):
        code = ("import sys; sys.path.insert(0, %r); import dash_magic; "
                "print(sorted({m.split('.')[0] for m in sys.modules} & "
                "{'IPython', 'pystata', 'bokeh', 'numpy', 'pandas'}))" % ROOT)
        out = subprocess.run([sys.executable, "-I", "-c", code],
                             capture_output=True, text=True, timeout=60,
                             check=True).stdout
        assert out.strip() == "[]", out
