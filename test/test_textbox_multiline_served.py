"""The served application's tests of test_textbox_multiline.py.

Split from test_textbox_multiline.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_textbox_multiline.py.
"""
import pytest  # noqa: F401

import test_textbox_multiline as _src
from split_helpers import helpers_of
from textbox_multiline_helpers import _AP, _BT, _both_modes, _cq
from test_textbox_multiline import (
    _legend_both_modes,
    _page_legend_labels,
    _page_titles,
    _twoway_line,
    dr,
    time,
    warnings)


class TestBothModesDrawTheTextAsTyped:
    """The generated app copies _parse_textbox_opt and its helpers
    (ServerAppBuilder's copy list), so both modes read a text one way.
    Measured 24sep2026 before the fix: title(`"a "b" c"') drew "a \\n c"
    saved and served alike, and so did the saved page's document."""

    @pytest.mark.parametrize("raw,want", [
        (_cq('a "b" c'), 'a "b" c'),
        (_cq('a "b"') + ' "second"', 'a "b"\nsecond'),
        (_cq("it's"), "it's"),
        (_cq("'90s cars"), "'90s cars"),
        ("\"'90s cars\"", "'90s cars"),
        (_cq("the 90s'"), "the 90s'"),
        ('a "b" c', "a\nb\nc"),
    ], ids=["compound-holding-quotes", "multi-line-mix",
            "compound-apostrophe", "compound-apostrophe-first",
            "plain-apostrophe-first", "compound-ending-in-apostrophe",
            "bare-words-around-a-string"])
    def test_the_title_is_the_same_saved_and_served(self, tmp_path, raw,
                                                    want):
        saved, served, page = _both_modes(tmp_path, {"title": raw})
        assert saved["title"] == want
        assert served["title"] == want
        assert _page_titles(page) == [want]

    def test_subtitle_note_and_caption_are_the_same_saved_and_served(
            self, tmp_path):
        saved, served, _ = _both_modes(tmp_path, {
            "subtitle": _cq('a "b"') + ' "second"',
            "note": _cq("it's") + " " + _cq("'90s"),
            "caption": _cq('x "y" z'),
        })
        want = sorted(['a "b"\nsecond', "it's\n'90s", 'x "y" z'])
        assert saved["labels"] == want
        assert served["labels"] == want

    def test_an_axis_title_is_the_same_saved_and_served(self, tmp_path):
        # Measured: xtitle(`"a "b" c"') draws a "b" c, and ytitle(`"x"'
        # "y") x and y (m06, m09), as title() does.
        saved, served, _ = _both_modes(tmp_path, {
            "xtitle": _cq('a "b" c'), "ytitle": _cq("x") + ' "y"'})
        assert saved["xtitle"] == served["xtitle"] == 'a "b" c'
        assert saved["ytitle"] == served["ytitle"] == "x\ny"


class TestTextboxAdversarial(helpers_of(_src.TestTextboxAdversarial)):
    def test_text_inside_a_string_never_becomes_a_suboption(self, tmp_path):
        """Bypass: text that looks like the end of its string and a
        sub-option after it.  Measured 24sep2026, twoway draws each value
        below whole, in the colour and size title("T") gets (black,
        157.44px in the SVG), and applies a real color(red) size(huge) --
        red, 224.94px.  dash drew title(`"a "b, color(red) size(huge)"')
        as "a " in red and x (a, color(red) size(huge)) y as "x (a" in red,
        in both modes."""
        def _in(name):
            (tmp_path / name).mkdir()
            return tmp_path / name

        control, control_served, _ = _both_modes(_in("control"),
                                                 {"title": '"T"'})
        real, real_served, _ = _both_modes(
            _in("real"), {"title": '"T", color(red) size(huge)'})
        # The check can see a sub-option applied.
        assert real["title_color"] != control["title_color"]
        assert real["title_size"] != control["title_size"]
        assert real_served["title_color"] == real["title_color"]
        attempts = [
            (_cq('a "b, color(red) size(huge)'),
             'a "b, color(red) size(huge)'),
            ("x (a, color(red) size(huge)) y",
             "x (a, color(red) size(huge)) y"),
            (_cq(_cq("n") + ", color(red) size(huge)"),
             _cq("n") + ", color(red) size(huge)"),
            ('a"b, color(red) size(huge) c"d',
             'a"b, color(red) size(huge) c"d'),
        ]
        for i, (raw, want) in enumerate(attempts):
            saved, served, _ = _both_modes(_in(str(i)), {"title": raw})
            for got in (saved, served):
                assert got["title"] == want, raw
                assert got["title_color"] == control["title_color"], raw
                assert got["title_size"] == control["title_size"], raw
        assert control_served["title_color"] == control["title_color"]

    def test_macro_smcl_markup_and_python_in_a_string_arrive_as_written(
            self, tmp_path):
        """Injection: Stata macro syntax, SMCL, markup, JSON and Python
        escapes and Python code, inside a compound string with double
        quotes of its own, are the title's and the note's text exactly --
        nothing expanded, decoded or run -- in both modes and on the saved
        page.  Before the fix the text was cut at every inner quote."""
        sentinel = tmp_path / "executed"
        payload = ("`x' $HOME ${HOME} `=2+2' {bf:\"z\"} {stata dash clear} "
                   "<script>alert(\"x\")</script> <b>'q'</b> & &amp; "
                   "__import__('os').system(\"touch " + str(sentinel)
                   + "\") \\n \\u0022 %s {0}")
        # One compound string: the payload holds no "' and no `" of its own.
        assert '"' + _AP not in payload and _BT + '"' not in payload
        saved, served, page = _both_modes(tmp_path, {"title": _cq(payload),
                                                     "note": _cq(payload)})
        # Flipped (WP-30 P1.11b): {bf:...} is graph-text markup, which
        # twoway draws as the bold text; the title stays text, never HTML
        # or script, and nothing else in it is read.
        drawn = payload.replace('{bf:"z"}', '"z"')
        # Flipped (WP-31 E9): {stata c} is drawn as c, as twoway draws a
        # link, and a line past 254 characters as its last wrapped piece
        # after "> " (smcl_text_truth.json smcl.stata, plain300); nothing
        # in the text is run.
        drawn = _twoway_line(drawn.replace("{stata dash clear}", "dash clear"))
        for got in (saved, served):
            assert got["title"] == drawn
            assert got["labels"] == [drawn]
        # Flipped (WP-30 P1.2a): [payload] was wrong because the note is
        # now a side-panel Title too, so the page holds the title and the
        # note, each the payload as typed.
        assert _page_titles(page) == [drawn, drawn]
        assert not sentinel.exists()

    def test_long_runs_of_quotes_and_apostrophes_are_read_in_bounded_time(
            self, tmp_path):
        """Exhaustion: long runs of "' pairs, of apostrophes, of nested and
        of unclosed compound quotes, each read whole and at once; and the
        sub-options after a comma.  Measured 24sep2026 before the fix, the
        sub-option reader took 32.5 s on '"x", size(' and 50,000 "a(", and
        71.6 s on 40,000 "a( " -- quadratic in the text -- and the saved
        renderer reads a title twice (counted: the figure's, and
        _dash_figure_title's)."""
        dq = '"'
        pairs = (dq + _AP) * 100000
        nested = (_BT + dq) * 50000 + "x" + (dq + _AP) * 50000
        unclosed = (_BT + dq + _AP) * 70000
        cases = [
            ('"x", size(' + "a(" * 50000, "x", {}),
            ('"x", size(' + "a( " * 40000, "x", {}),
            ('"x", size(' + " " * 100000 + "large)", "x",
             {"size": "large"}),
            (pairs, _AP + "\n" + pairs[3:], {}),
            (nested, nested[2:-2], {}),
            (_AP * 200000, _AP * 200000, {}),
            (unclosed, unclosed[2:], {}),
        ]
        for raw, text, opts in cases:
            t0 = time.monotonic()
            got = dr._parse_textbox_opt(raw)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dr._dash_textbox(raw, "title")
            dr._textbox_split_point(raw)
            elapsed = time.monotonic() - t0
            assert elapsed < 5, (len(raw), elapsed)
            assert got == (text, opts), len(raw)
        # And a whole render in both modes, on the slowest of them.
        t0 = time.monotonic()
        saved, served, _ = _both_modes(
            tmp_path, {"title": '"x", size(' + "a( " * 40000})
        assert time.monotonic() - t0 < 60
        assert saved["title"] == served["title"] == "x"


class TestALegendLabelIsReadAsStataReadsIt(helpers_of(_src.TestALegendLabelIsReadAsStataReadsIt)):
    @pytest.mark.parametrize("text,want", [
        (_cq("'90s lc"), "'90s lc"),
        (_cq('a "b" c'), 'a "b" c'),
        ('"top" "bottom"', "top\nbottom"),
        ("Foreign cars here", " Foreign cars here"),
        ('a "b" c', "a\nb\nc"),
        ('"a" "" "b"', "a"),
        (_cq("a " + _cq("b") + " c"), "a " + _cq("b") + " c"),
        ('"plain"', "plain"),
    ], ids=["compound-apostrophe", "compound-holding-quotes",
            "two-strings-two-lines", "bare-words",
            "bare-words-around-a-string", "an-empty-string-ends-the-lines",
            "nested-compound", "plain"])
    def test_the_key_is_twoways_in_both_modes(self, tmp_path, text, want):
        saved, served, page = _legend_both_modes(
            tmp_path, "label(1 %s)" % text)
        assert saved[0][0] == want, saved
        assert served[0][0] == want, served
        assert want in _page_legend_labels(page)
        # The second key keeps its default text.
        assert saved[0][1] == served[0][1] != want

    def test_a_key_number_out_of_range_changes_nothing(self, tmp_path):
        (tmp_path / "c").mkdir()
        (tmp_path / "x").mkdir()
        control, _, _ = _legend_both_modes(tmp_path / "c", "")
        saved, served, _ = _legend_both_modes(tmp_path / "x",
                                              "label(9 %s)" % _cq("z"))
        assert saved[0] == served[0] == control[0]


class TestALegendLabelAdversarial(helpers_of(_src.TestALegendLabelAdversarial)):
    _XSS = _src.TestALegendLabelAdversarial._XSS

    @pytest.mark.parametrize("payload", _XSS, ids=[
        "script", "img-onerror", "close-script", "svg-onload",
        "attribute-break"])
    def test_markup_is_the_keys_text_and_never_raw_on_the_page(
            self, tmp_path, payload):
        saved, served, page = _legend_both_modes(
            tmp_path, "label(1 %s)" % _cq(payload))
        # A DOM text node: the raw text is what displays it inertly.
        assert saved[0][0] == served[0][0] == payload
        assert payload in _page_legend_labels(page)
        # Bokeh escapes the document it embeds: the markup never appears
        # raw in the saved file, so it cannot close the script block.
        assert payload not in page
        # The text of a tag may appear escaped (&lt;img ...); the tag never.
        assert "<script>alert" not in page
        assert "<img src=x" not in page
        assert "<svg onload" not in page

    def test_python_and_stata_in_a_label_run_nowhere(self, tmp_path):
        sentinel = tmp_path / "executed"
        payload = ("__import__('os').system(\"touch %s\") `x' $HOME "
                   "{stata dash clear} %%s {0}" % sentinel)
        saved, served, _ = _legend_both_modes(
            tmp_path, "label(1 %s)" % _cq(payload))
        # Flipped (WP-31 E9): {stata c} is drawn as c, as twoway draws a
        # link (smcl_text_truth.json smcl.stata bare); nothing runs.
        want = _twoway_line(payload.replace("{stata dash clear}",
                                            "dash clear"))
        assert saved[0][0] == served[0][0] == want
        assert not sentinel.exists()

    def test_a_labels_words_are_never_sub_options(self, tmp_path):
        """Bypass: a label that looks like its own end and more
        sub-options after it."""
        text = 'x") off pos(9) label(2 "pwn'
        saved, served, _ = _legend_both_modes(
            tmp_path, "label(1 %s)" % _cq(text))
        for keys, visible in (saved, served):
            assert keys[0] == text
            assert keys[1] != "pwn"
            assert visible is True

    def test_a_long_label_is_read_in_bounded_time(self, tmp_path):
        dq = '"'
        nested = (_BT + dq) * 20000 + "x" + (dq + _AP) * 20000
        quotes = ('a "b" ' + _AP) * 20000
        t0 = time.monotonic()
        saved, served, _ = _legend_both_modes(
            tmp_path, "label(1 %s) label(2 %s)" % (nested, _cq(quotes)))
        assert time.monotonic() - t0 < 60
        # Flipped (WP-31 E9): "the whole label" was wrong because twoway
        # draws a line past 254 characters as its last wrapped piece
        # after "> " (smcl_text_truth.json plain300).
        assert saved[0][0] == served[0][0] == _twoway_line(nested[2:-2])
        assert saved[0][1] == served[0][1] == _twoway_line(quotes)
