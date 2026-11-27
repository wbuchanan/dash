"""The served application's tests of test_qualifier_logic.py.

Split from test_qualifier_logic.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_qualifier_logic.py.
"""
import pytest  # noqa: F401

import test_qualifier_logic as _src
from split_helpers import helpers_of
from test_qualifier_logic import (  # noqa: F401
    _APPLIED, _APPLIED_IDS, _E, _EX, _INVALID, _LG_ROWS, _MISMATCH,
    _ODD, _SAMPLE, _UNICODE_CASES, _UNKNOWN, _doc_scatter, _frame, _kpi,
    _page_scatter, _refused_in_both_modes, _saved, _served, _skips,
    _spec, _w_sum, dr, os, served_app, time, warnings)

pytestmark = pytest.mark.batch


class TestEachModeDrawsStatasRows(helpers_of(_src.TestEachModeDrawsStatasRows)):
    @pytest.mark.parametrize("label,qualifier,rows", _APPLIED,
                             ids=_APPLIED_IDS)
    def test_the_served_app(self, tmp_path, label, qualifier, rows):
        doc, msgs = _served(tmp_path, _spec(qualifier))
        carried, drawn = _doc_scatter(doc.roots)
        assert not _skips(msgs), (label, _skips(msgs))
        assert drawn == sorted(rows), (
            f"{label}: `if {qualifier}' drew rows {drawn} in the served "
            f"app; Stata selects {sorted(rows)}")
        assert carried == len(rows), (label, carried, len(rows))


class TestAKpiSumsStatasRows(helpers_of(_src.TestAKpiSumsStatasRows)):
    @pytest.mark.parametrize("label,qualifier,rows", _SAMPLE,
                             ids=[c[0] for c in _SAMPLE])
    def test_in_both_modes(self, tmp_path, label, qualifier, rows):
        from bokeh.models import Div
        spec = _spec(qualifier, kpi=True)
        _page, r, _ = _saved(tmp_path, spec)
        saved = _kpi(r.kpi_divs.values())
        doc, _ = _served(tmp_path, spec)
        served = _kpi([d for root in doc.roots
                       for d in root.select({"type": Div})])
        want = "%.0f" % _w_sum(rows)
        assert (saved, served) == (want, want), (
            f"{label}: `dash kpi sum(w) if {qualifier}' reads saved "
            f"{saved!r}, served {served!r}; Stata sums {want}")


class TestAFilterMoveKeepsTheQualifier(helpers_of(_src.TestAFilterMoveKeepsTheQualifier)):
    @pytest.mark.parametrize("label,qualifier,rows", _SAMPLE,
                             ids=[c[0] for c in _SAMPLE])
    def test_a_range_move(self, tmp_path, label, qualifier, rows):
        from bokeh.models import RangeSlider
        doc, _ = _served(tmp_path, _spec(qualifier, filt="m, type(range)"))
        sliders = [s for root in doc.roots
                   for s in root.select({"type": RangeSlider})]
        assert len(sliders) == 1, sliders
        w = sliders[0]
        lo, hi = 10.0, 21.0
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            w.value = (lo, hi)
            for key in ("value", "value_throttled"):
                for cb in list(w._callbacks.get(key, [])):
                    cb("value", None, (lo, hi))
        _carried, drawn = _doc_scatter(doc.roots)
        m_of = {r[0]: r[5] for r in _LG_ROWS}
        kept = sorted(i for i in rows if lo <= m_of[i] <= hi)
        assert drawn == kept, (
            f"{label}: after the move the served scatter drew {drawn}; the "
            f"qualifier and the range keep {kept}")
        assert not _skips([str(c.message) for c in caught])


class TestATypeMismatchIsRefusedAloud(helpers_of(_src.TestATypeMismatchIsRefusedAloud)):
    @pytest.mark.parametrize("qualifier", _MISMATCH)
    def test_in_both_modes(self, tmp_path, qualifier):
        _refused_in_both_modes(tmp_path, qualifier, "type mismatch")


class TestInvalidSyntaxIsRefusedAloud(helpers_of(_src.TestInvalidSyntaxIsRefusedAloud)):
    @pytest.mark.parametrize("qualifier", _INVALID)
    def test_in_both_modes(self, tmp_path, qualifier):
        _refused_in_both_modes(tmp_path, qualifier,
                               "invalid syntax (<unknown>, line 1)")


class TestAnUnknownVariableIsNamed(helpers_of(_src.TestAnUnknownVariableIsNamed)):
    @pytest.mark.parametrize("qualifier", _UNKNOWN)
    def test_in_both_modes(self, tmp_path, qualifier):
        _refused_in_both_modes(tmp_path, qualifier,
                               "variable nosuch not found")

    @pytest.mark.parametrize("qualifier,name", [
        ("_n <= 3", "_n"), ("m > _pi", "_pi"), ("_n == _N", "_n")])
    def test_a_stata_system_value_is_not_called_a_variable(
            self, tmp_path, qualifier, name):
        """``_n``, ``_N`` and ``_pi`` are Stata's own values, not
        variables: ``count if _n <= 10`` on auto is 10, ``mpg > _pi * 7``
        31 and ``_n == _N`` 1 (measured 24sep2026), and dash.ado hands such
        a qualifier to the renderer, which cannot evaluate them.  The
        warning says so rather than "variable _n not found"."""
        _refused_in_both_modes(tmp_path, qualifier,
                               f"{name} is not supported in a qualifier")


class TestAMinusBeforeATrueFalseValueIsRefused(helpers_of(_src.TestAMinusBeforeATrueFalseValueIsRefused)):
    @pytest.mark.parametrize("qualifier", ["-!g", "-(g == 1)"])
    def test_in_both_modes(self, tmp_path, qualifier):
        _refused_in_both_modes(
            tmp_path, qualifier,
            "a minus sign before a true/false value is not supported")


class TestAMissingIdiomReadsAWholeName(helpers_of(_src.TestAMissingIdiomReadsAWholeName)):
    @pytest.mark.parametrize("label,qualifier,rows", _UNICODE_CASES,
                             ids=[c[0] for c in _UNICODE_CASES])
    def test_in_both_modes(self, tmp_path, label, qualifier, rows):
        df = _frame()
        df[_E] = df["r"]
        df[_EX] = df["x"]
        page, _r, saved_msgs = _saved(tmp_path, _spec(qualifier), df)
        doc, served_msgs = _served(tmp_path, _spec(qualifier), df)
        assert not _skips(saved_msgs + served_msgs), (label, saved_msgs,
                                                       served_msgs)
        assert _page_scatter(page)[1] == sorted(rows), label
        assert _doc_scatter(doc.roots)[1] == sorted(rows), label


class TestABackslashInALiteralIsText(helpers_of(_src.TestABackslashInALiteralIsText)):
    def test_in_both_modes(self, tmp_path):
        df = _frame()
        df.loc[0, "s"] = "C:\\data"
        q = 's == "C:\\data"'
        page, _r, saved_msgs = _saved(tmp_path, _spec(q), df)
        doc, served_msgs = _served(tmp_path, _spec(q), df)
        for tag, msgs in (("saved", saved_msgs), ("served", served_msgs)):
            assert not [m for m in msgs if "SyntaxWarning" in m
                        or "escape" in m], (tag, msgs)
            assert not _skips(msgs), (tag, msgs)
        assert _page_scatter(page)[1] == [1]
        assert _doc_scatter(doc.roots)[1] == [1]


class TestAdversarialLogicalOperators(helpers_of(_src.TestAdversarialLogicalOperators)):
    @pytest.mark.parametrize("qualifier", [
        "\uff01g",          # FULLWIDTH EXCLAMATION MARK
        "\uff5eg",          # FULLWIDTH TILDE
        "\u00acg",          # NOT SIGN
        "g \uff01= 1",      # a look-alike inside not-equal
        "!\u00a0g",         # a no-break space where a blank would do
        "g !\u00a0= 1",
    ], ids=["fullwidth_bang", "fullwidth_tilde", "not_sign",
            "fullwidth_bang_equals", "nbsp_after_bang", "nbsp_in_not_equal"])
    def test_a_lookalike_operator_is_not_read_as_one(self, tmp_path,
                                                     qualifier):
        """Bypass: only the ASCII spellings are Stata's operators -- Stata
        refuses all six, r(198) "invalid name" or "invalid '!'" (measured
        24sep2026).  A look-alike reaches neither the rewrite nor pandas as
        an operator; the qualifier is refused aloud in both modes."""
        _refused_in_both_modes(tmp_path, qualifier,
                               "invalid syntax (<unknown>, line 1)")

    @pytest.mark.parametrize("qualifier", [
        "!(g == __import__('os').system('touch SENTINEL'))",
        "!g | @os.system('touch SENTINEL')",
        "~~g & (lambda: __import__('os').system('touch SENTINEL'))()",
        "!g.__class__.__init__.__globals__['os'].system('touch SENTINEL')",
        "!(g)[0] | __import__('os').system('touch SENTINEL')",
    ], ids=["call_under_bang", "at_reference", "lambda_after_tildes",
            "attribute_chain", "subscript_then_call"])
    def test_a_payload_behind_a_not_does_not_run(self, tmp_path, qualifier):
        """Injection: wrapping an operand in ``(... != 0)`` adds only a
        comparison with zero.  Whatever the operand holds still meets the
        whitelist, which refuses it: nothing runs, every row is drawn, and
        both modes say the qualifier was skipped."""
        sentinel = os.path.join(str(tmp_path), "SENTINEL")
        q = qualifier.replace("SENTINEL", sentinel)
        out = dr._stata_if_to_pandas(q)
        assert not dr._validate_if_expr(out, list(_frame().columns)), out
        _refused_in_both_modes(tmp_path, q,
                               "invalid syntax (<unknown>, line 1)")
        assert not os.path.exists(sentinel), "the qualifier ran code"

    @pytest.mark.parametrize("qualifier", [
        "!" * 20000 + "g",
        "~" * 20000 + "(g == 1)",
        " | ".join(["!g"] * 5000),
        " & ".join(["g"] * 5000),
        "!(" * 3000 + "g" + ")" * 3000,
        "10 < " * 3000 + "m",
    ], ids=["20000_bangs", "20000_tildes_before_a_comparison",
            "5000_term_or", "5000_term_and", "3000_nested_bang_groups",
            "3000_link_chain"])
    def test_a_qualifier_past_the_bound_is_refused_in_bounded_time(
            self, served_app, qualifier):
        """Exhaustion: the translation is one pass over the tokens, with no
        recursion, and its output grows by a constant per operator; a tree
        deeper than the whitelist's bound is refused aloud, not raised, in
        bounded time -- by the renderer's reader and by the served app's
        copy of it.  Stata refuses the four long ones itself, r(130)
        "expression too long", and the console binary crashed on the
        20,000 ~ (segmentation fault), so 20,000 ! was not tried; it
        applies 2,000 ! (6 rows), which dash refuses, as it refused them
        before, past the whitelist's bound (measured 24sep2026)."""
        out = dr._stata_if_to_pandas(qualifier)
        assert len(out) <= 12 * len(qualifier) + 64
        for reader in (dr._dash_qualified_frame,
                       served_app["_dash_qualified_frame"]):
            t0 = time.monotonic()
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                got = reader(_frame(), qualifier, "", "t")
            took = time.monotonic() - t0
            assert took < 20, took
            assert len(got) == len(_LG_ROWS)
            assert _skips([str(c.message) for c in caught]), qualifier

    def test_redundant_parentheses_cost_nothing(self, tmp_path):
        """Exhaustion, the other way: 3,000 parentheses around ``!g`` are
        no tree at all, and Stata applies the qualifier, 6 rows (measured
        24sep2026).  Written back as they came they would be refused by
        Python's parser, which allows 200; the reader leaves them out."""
        q = "(" * 3000 + "!g" + ")" * 3000
        t0 = time.monotonic()
        page, _r, saved_msgs = _saved(tmp_path, _spec(q))
        doc, served_msgs = _served(tmp_path, _spec(q))
        assert time.monotonic() - t0 < 60
        assert _page_scatter(page)[1] == sorted(_ODD)
        assert _doc_scatter(doc.roots)[1] == sorted(_ODD)
        assert not _skips(saved_msgs + served_msgs)
