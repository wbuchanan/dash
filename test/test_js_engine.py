"""The page's library in the build (ARCH-4, option B; .archplan/PLAN.md).

The build computes the first draw with the saved page's own JavaScript,
run in an engine embedded in Python (mini-racer).  These tests pin the
engine's own functions in dash_render.py: the library cut from the page's
script blocks, the codec that carries values both ways, one call, a
remembered call, a call over a column, the errors, and the engine's life in
a process.  The reader of JavaScript text the library is cut with
(_dash_js_skip, _dash_js_top_level and the rest) is pinned through
scripts/arch/jsvec.py in test_arch_jsvec.py, which uses it.
"""
import json
import math
import os
import subprocess
import sys
import textwrap

import numpy as np
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, ".."))
sys.path.insert(0, _REPO)

import dash_render as dr  # noqa: E402


@pytest.fixture
def ident():
    """The name of a function that returns its argument, put in the
    process's library for one test and taken out after it."""
    st = dr._dash_js_engine()
    st["ctx"].eval("LIB.__dash_test_id = function (a) { return a; }; 0")
    yield "__dash_test_id"
    if dr._DASH_JS["ctx"] is not None:
        dr._DASH_JS["ctx"].eval("delete LIB.__dash_test_id; 0")


def _same(a, b):
    """Equal with every float's bits held (NaN equals NaN, -0.0 is not
    0.0) and every type held."""
    if type(a) is not type(b):
        return False
    if isinstance(a, float):
        return a.hex() == b.hex() if a == a else b != b
    if isinstance(a, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return list(a) == list(b) and all(_same(a[k], b[k]) for k in a)
    return a == b


class TestTheLibrary:

    def test_it_holds_every_page_function_with_its_blocks_text(self):
        lib, index = dr._dash_js_library(dr)
        blks = dr._dash_js_blocks(dr)
        want = {}
        for text in blks.values():
            for name, texts in dr._dash_js_declared(text).items():
                want.setdefault(name, set()).update(texts)
        for key in index:
            assert key in want, key
            assert any(t in lib for t in want[key]), key
        assert len(index) > 200

    def test_no_name_is_declared_with_two_texts(self):
        # The build calls a function by its name: a second text would
        # leave the name to a digest key that no call reaches.
        assert dr._dash_js_shared_names(dr._dash_js_blocks(dr)) == set()

    def test_the_text_the_engine_loads_is_the_library(self):
        assert dr._dash_js_library_text() == dr._dash_js_library(dr)[0]

    def test_a_generated_app_carries_it_compressed(self, monkeypatch):
        import base64
        import zlib
        z = dr._dash_js_library_z()
        assert zlib.decompress(base64.b64decode(z)).decode() == \
            dr._dash_js_library_text()
        assert len(z) < len(dr._dash_js_library_text()) / 2
        # an app reads its own copy, not the page's blocks
        small = base64.b64encode(zlib.compress(b"LIB.x = 1;")).decode()
        monkeypatch.setattr(dr, "_DASH_JS_LIBRARY_Z", small, raising=False)
        assert dr._dash_js_library_text() == "LIB.x = 1;"

    def test_a_table_the_page_parses_from_json_is_in_it(self):
        # lpoly's kernel supports and rule-of-thumb constants are spliced
        # into the page as JSON.parse('...') from the Python tables; a
        # rule that reads them must find them in the build too.
        assert dr._dash_js_is_table("const _DASH_T = JSON.parse('{\"a\": 1}');")
        assert not dr._dash_js_is_table("const _DASH_T = JSON.parse(text);")
        assert not dr._dash_js_is_table("const t = JSON.parse('[1]');")
        lib = dr._dash_js_library(dr)[0]
        assert "const _DASH_LPOLY_SUPPORT = JSON.parse(" in lib
        # Stata's epanechnikov: 0.75 (1 - z^2/5) / sqrt(5) inside its
        # support, |z| < sqrt(5), read from the table
        r5 = math.sqrt(5.0)
        assert dr._dash_js("dash_lpoly_kw", [0.0, 2.0, 3.0], 0.0, 1.0,
                           "epanechnikov") == pytest.approx(
            [0.75 / r5, 0.75 * (1 - 4.0 / 5) / r5, 0.0], rel=1e-15)

    def test_the_engines_glue_is_not_in_any_page_block(self):
        for text in dr._dash_js_blocks(dr).values():
            assert "dashjs_call" not in text and "dashjs_enc" not in text


class TestStandIns:
    """A page function run on stand-ins for the page objects it sets: the
    build runs the page's own function and copies back what it set
    (ARCH-4 option B)."""

    def test_the_function_sets_the_stand_in(self):
        S = dr.DashStandIn
        out, after = dr._dash_js_after(
            "dash_axis_bounds", {"noext": 0, "noext_ticks": 1},
            [S(bounds=None), S(ticks=[0.0, 10.0, 20.0, 30.0, 40.0])], 5.0, 35.0)
        assert out is None
        assert after[1][0] == {"bounds": [10.0, 30.0]}
        assert after[1][1] == {"ticks": [0.0, 10.0, 20.0, 30.0, 40.0]}

    def test_setv_and_the_change_signal_stay_in_the_engine(self):
        # the page's setv sets the property, its change signal does nothing,
        # and neither comes back
        S = dr.DashStandIn
        _out, after = dr._dash_js_after(
            "dash_rescale_wsizes", S(data={"x": [1.0]}))
        assert set(after[0]) <= {"data"}

    def test_a_stand_in_is_an_object_to_the_page(self):
        assert dr._dash_js_enc(dr.DashStandIn(a=1.0)) == {"$s": [["a", 1.0]]}
        assert dr._dash_js_enc({"a": 1.0}) == {"$o": [["a", 1.0]]}


class TestTheCodec:

    @pytest.mark.parametrize("value", [
        None, True, False, "a \"quoted\" text \\ é", 1.5, -2.25, 0.0, -0.0,
        math.nan, math.inf, -math.inf, 1e-300, 2.0 ** 60,
        [1.0, [2.0, None, "x"], []],
        {"a": 1.0, "__proto__": [2.0], "b": {"c": math.nan}},
        [float(i) / 7 for i in range(20)] + [math.nan, -0.0, math.inf],
    ])
    def test_a_value_comes_back_as_it_went(self, ident, value):
        assert _same(dr._dash_js(ident, value), value)

    def test_a_whole_number_comes_back_a_float(self, ident):
        # JavaScript has doubles only: what Python called 3 comes back 3.0
        got = dr._dash_js(ident, [3, np.int64(4), 5.0])
        assert _same(got, [3.0, 4.0, 5.0])

    def test_numpy_values_go_as_plain_ones(self, ident):
        got = dr._dash_js(ident, [np.float64(1.5), np.float32(0.5),
                                  np.bool_(True), np.int32(-7)])
        assert _same(got, [1.5, 0.5, True, -7.0])

    def test_a_numeric_array_goes_as_doubles_and_comes_back_whole(self, ident):
        a = np.random.default_rng(3).normal(size=200_000)
        a[[5, 9]] = [np.nan, -0.0]
        got = dr._dash_js(ident, a, arrays="numpy")
        assert isinstance(got, np.ndarray)
        assert got.tobytes() == a.tobytes()
        assert dr._dash_js(ident, np.array([1, 2], dtype=np.int64)) == [1.0, 2.0]

    def test_a_two_dimensional_array_goes_as_rows(self, ident):
        got = dr._dash_js(ident, np.array([[1.0, 2.0], [3.0, 4.0]]))
        assert got == [[1.0, 2.0], [3.0, 4.0]]

    def test_a_dicts_number_keys_are_written_as_javascript_writes_them(self, ident):
        got = dr._dash_js(ident, {5000.0: "a", 0.5: "b", 2: "c", True: "d"})
        # An object lists its whole-number keys first, in ascending order,
        # then the others in the order given (JavaScript's own rule).
        assert list(got) == ["2", "5000", "0.5", "true"]
        assert got == {"5000": "a", "0.5": "b", "2": "c", "true": "d"}

    def test_what_has_no_javascript_form_is_refused(self):
        with pytest.raises(TypeError, match="complex"):
            dr._dash_js_enc(1 + 2j)
        # a set is the page's Set, the identity a function x -> x
        assert dr._dash_js_enc({2.0, 1.0}) == {"$e": [1.0, 2.0]}
        assert dr._dash_js_enc(dr.DASH_JS_IDENTITY) == {"$f": "identity"}
        with pytest.raises(TypeError, match="object"):
            dr._dash_js_key(object())

    def test_the_scripts_typed_arrays_and_maps_come_back(self):
        st = dr._dash_js_engine()
        st["ctx"].eval(
            "LIB.__dash_test_kinds = function () { return ["
            "  new Float64Array([1.5, NaN]), new Int32Array([1, 2]),"
            "  new Map([[1, 'a'], [2, 'b']]), undefined, [1, , 2]]; }; 0")
        try:
            got = dr._dash_js("__dash_test_kinds")
            assert _same(got[0][:1], [1.5]) and math.isnan(got[0][1])
            assert got[1] == [1.0, 2.0] and got[2] == {1.0: "a", 2.0: "b"}
            assert got[3] is None and got[4] == [1.0, None, 2.0]
            arr = dr._dash_js("__dash_test_kinds", arrays="numpy")[0]
            assert isinstance(arr, np.ndarray)
        finally:
            st["ctx"].eval("delete LIB.__dash_test_kinds; 0")

    def test_dec_reads_each_tag(self):
        assert dr._dash_js_dec({"$n": "-0"}).hex() == (-0.0).hex()
        assert dr._dash_js_dec({"$u": 1}) is None
        assert dr._dash_js_dec({"$o": [["k", [1.0]]]}) == {"k": [1.0]}
        assert dr._dash_js_dec({"$m": [[1.0, "x"]]}) == {1.0: "x"}
        assert dr._dash_js_dec(["a", 2.0]) == ["a", 2.0]


class TestNumberText:

    VALUES = [5e-05, 1e21, 1e-7, 1e-6, 123.456, 100.0, -0.0, 0.0, 1.5e300,
              1e20, 0.1, -2.5e-8, 123456789012345680000.0, 1 / 3, 2.0 ** -1074,
              math.nan, math.inf, -math.inf, -1234.5]

    def test_it_is_what_javascript_writes(self):
        st = dr._dash_js_engine()
        js = json.loads(st["ctx"].eval(
            "JSON.stringify([%s].map(String))" % ", ".join(
                "NaN" if v != v else ("Infinity" if v == math.inf else
                                      "-Infinity" if v == -math.inf else
                                      repr(v)) for v in self.VALUES)))
        assert [dr._dash_js_number_text(v) for v in self.VALUES] == js

    def test_a_key_is_its_text(self):
        assert dr._dash_js_key("k") == "k"
        assert dr._dash_js_key(np.int64(7)) == "7"
        assert dr._dash_js_key(False) == "false"
        assert dr._dash_js_key(np.float64(2.5)) == "2.5"


class TestCalls:

    def test_a_page_function_answers_as_the_page_would(self):
        assert dr._dash_js("dash_fmt_text", 1234.5678, "%9.2f") == "1234.57"

    def test_a_column_goes_through_in_one_call(self, monkeypatch):
        seen = []
        real = dr._dash_js_run
        monkeypatch.setattr(dr, "_dash_js_run",
                            lambda *a: seen.append(a[0]) or real(*a))
        got = dr._dash_js_map("dash_fmt_text", [1.0, 2.5, math.nan], "%9.2f")
        assert got == ["1.00", "2.50", "."] and seen == ["dashjs_map"]

    def test_an_exception_in_the_script_names_the_function(self):
        with pytest.raises(dr.DashJsError, match="dash_no_such_function"):
            dr._dash_js("dash_no_such_function", 1.0)
        assert issubclass(dr.DashJsError, ValueError)

    def test_a_throwing_function_is_a_dash_error(self):
        st = dr._dash_js_engine()
        st["ctx"].eval("LIB.__dash_test_throw = function () {"
                       " throw new RangeError('out of range'); }; 0")
        try:
            with pytest.raises(dr.DashJsError,
                               match="__dash_test_throw.*out of range"):
                dr._dash_js("__dash_test_throw")
        finally:
            st["ctx"].eval("delete LIB.__dash_test_throw; 0")


class TestTheMemo:

    @pytest.fixture
    def counted(self, monkeypatch):
        seen = []
        real = dr._dash_js_run
        monkeypatch.setattr(dr, "_dash_js_run",
                            lambda *a: seen.append(a[1]) or real(*a))
        dr._DASH_JS["memo"].clear()
        return seen

    def test_a_repeated_small_call_crosses_once(self, counted):
        a = dr._dash_js_memo("dash_fmt_kind", "%9.0g")
        b = dr._dash_js_memo("dash_fmt_kind", "%9.0g")
        assert a == b == "g" and counted == ["dash_fmt_kind"]

    def test_minus_zero_and_zero_are_two_calls(self, counted):
        dr._dash_js_memo("dash_fmt_text", 0.0, "%9.1f")
        dr._dash_js_memo("dash_fmt_text", -0.0, "%9.1f")
        assert len(counted) == 2

    def test_a_call_with_a_list_is_not_remembered(self, counted):
        dr._dash_js_memo("dash_r_sorted", [3.0, 1.0])
        dr._dash_js_memo("dash_r_sorted", [3.0, 1.0])
        assert len(counted) == 2

    def test_a_caller_changing_the_result_changes_nothing_kept(self, ident, counted):
        first = dr._dash_js_memo(ident, "abc")
        assert first == "abc"
        out = dr._dash_js_memo("dash_fmt_parse", "%9.2f")
        out["mutated"] = True
        assert "mutated" not in dr._dash_js_memo("dash_fmt_parse", "%9.2f")

    def test_a_full_memo_starts_afresh(self, counted, monkeypatch):
        monkeypatch.setattr(dr, "_DASH_JS_MEMO_MAX", 2)
        for f in ("%9.0g", "%9.1f", "%9.2f"):
            dr._dash_js_memo("dash_fmt_kind", f)
        assert len(dr._DASH_JS["memo"]) == 1


class TestTheEngineInAProcess:

    def test_one_engine_a_process(self):
        a = dr._dash_js_engine()["ctx"]
        dr._dash_js("dash_fmt_kind", "%9.0g")
        assert dr._dash_js_engine()["ctx"] is a

    def test_close_then_a_call_makes_a_new_one(self):
        old = dr._dash_js_engine()["ctx"]
        dr._dash_js_close()
        assert dr._DASH_JS["ctx"] is None and dr._DASH_JS["memo"] == {}
        assert dr._dash_js("dash_fmt_kind", "%td") == "t"
        assert dr._DASH_JS["ctx"] is not old

    def test_a_forked_process_is_refused(self, monkeypatch):
        dr._dash_js_engine()
        monkeypatch.setitem(dr._DASH_JS, "pid", -1)
        with pytest.raises(RuntimeError, match="fork"):
            dr._dash_js_engine()

    def test_without_mini_racer_it_names_dash_setup(self, monkeypatch):
        dr._dash_js_close()
        monkeypatch.setitem(sys.modules, "py_mini_racer", None)
        with pytest.raises(ImportError, match="mini-racer.*dash_setup"):
            dr._dash_js("dash_fmt_kind", "%9.0g")
        monkeypatch.undo()
        assert dr._dash_js("dash_fmt_kind", "%9.0g") == "g"

    def test_a_fresh_process_starts_it_quietly_and_exits(self, tmp_path):
        # The first engine imports mini-racer, whose ctypes structures warn
        # under Python 3.14: no warning may reach a build's notes.  Python
        # 3.13 waited for ever at exit on an engine left open (01dec2026):
        # the engine is closed by an atexit handler.
        script = tmp_path / "use.py"
        script.write_text(textwrap.dedent("""
            import json, sys, warnings
            sys.path.insert(0, %r)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                import dash_render as dr
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                out = dr._dash_js("dash_fmt_text", 2.5, "%%9.1f")
            print(json.dumps([out, [str(w.message) for w in caught]]))
        """ % _REPO), encoding="utf-8")
        res = subprocess.run([sys.executable, str(script)], capture_output=True,
                             text=True, timeout=120)
        assert res.returncode == 0, res.stderr[-2000:]
        assert json.loads(res.stdout) == ["2.5", []]


class TestTheFormatWriterInTheEngine:
    """The format writer is the page's own (ARCH-4 option B, E1): the
    Python names read their arguments as Python does and call it; a column
    goes in one call.  The expected texts are what the deleted Python copy
    gave on the same values (01dec2026)."""

    VALUES = [None, "3", 1234.5678, math.nan, "abc", np.float32(0.1),
              1e100, -0.0]

    def test_a_value_is_read_as_python_reads_it(self):
        assert dr._dash_fmt_value("3") == 3.0
        assert dr._dash_fmt_value(np.float32(0.5)) == 0.5
        for v in (None, "abc", "0x10", object()):
            assert math.isnan(dr._dash_fmt_value(v))

    def test_a_format_that_is_no_text_goes_as_null(self):
        assert dr._dash_fmt_arg("%9.2f") == "%9.2f"
        assert dr._dash_fmt_arg(None) is None and dr._dash_fmt_arg(5) is None

    @pytest.mark.parametrize("fmt,storage,want", [
        ("%9.2f", None, [".", "3.00", "1234.57", ".", ".", "0.10",
                         "1.0e+100", "0.00"]),
        ("%12.0g", "float", [".", "3", "1234.567749", ".", ".",
                             ".1000000015", ".", "0"]),
        ("%8.0gc", None, [".", "3", "1,234.6", ".", ".", ".1", "1.e+100",
                          "0"]),
        (None, None, [".", "3", "1234.568", ".", ".", ".1", "1.0e+100",
                      "0"])])
    def test_a_column_is_written_as_each_value_is(self, fmt, storage, want):
        assert dr._dash_fmt_texts(self.VALUES, fmt, storage) == want
        assert [dr._dash_fmt_text(v, fmt, storage)
                for v in self.VALUES] == want
        assert dr._dash_fmt_texts([], fmt) == []

    def test_a_business_calendar_column(self):
        bc = {"min": 0, "td": [15000.0, 15001.0, None, 15003.0]}
        assert dr._dash_fmt_texts([0, 1, 2, 3.5, 9, None], "%tbu46",
                                  bcal=bc) == [
            "25jan2001", "26jan2001", "2", "28jan2001", "9", "."]

    @pytest.mark.parametrize("kind,want", [
        ("td", [15341.0, 15341.000000005786]),
        ("tc", [1325462400000.0, 1325462400000.5]),
        ("tm", [504.0, 504.0]), ("tw", [2184.0, 2184.0]),
        ("ty", [2002.0, 2002.0])])
    def test_a_column_of_dates_back_to_stata_values(self, kind, want):
        ms = [None, "abc", math.inf, 1009843200000.0, 1009843200000.5, -1e20]
        got = dr._dash_stata_values_of(ms, kind)
        assert got == [None, None, None] + want + [None]
        assert [dr._dash_stata_value_of(v, kind) for v in ms] == got

    @pytest.mark.parametrize("fmt,want", [
        ("%td", ["01jan2002", "01jan2002", "01jan1960", "01jan2002",
                 "01jan2002"]),
        ("%tdCCYY-NN-DD", ["2002-01-01", "2002-01-01", "1960-01-01",
                           "2002-01-01", "2002-01-01"]),
        ("tc", ["01jan1960 00:00:15", "01jan1960 00:00:15",
                "01jan1960 00:00:00", "01jan2002 00:00:00",
                "01jan2002 13:05:09"]),
        ("%tm", ["3238m6", "3238m6", "1960m1", "2002m1", "2002m1"])])
    def test_a_column_of_dates_is_written(self, fmt, want):
        import pandas as pd
        vals = [None, True, math.nan, 15341, 15341.5, np.int64(0),
                pd.Timestamp("2002-01-01"), pd.Timestamp("2002-01-01 13:05:09"),
                "text", -1e308]
        got = dr._dash_stata_date_texts(vals, fmt)
        assert got == [".", "True", "."] + want + ["text", "."]
        assert [dr._dash_stata_date_text(v, fmt) for v in vals] == got


class TestStataAnswersDuringTheBuild:
    """_dash_js_stata (ARCH-4 option B): while the build runs a rule that
    ticks an axis, the page's natscale takes Stata's own answer for a range
    the build holds, and asks Python about the others, as the tick funnel
    did (WP-31 D15, WP-34 AX-3)."""

    def test_a_row_of_the_table_is_stata_s_answer(self):
        tab = [(1.0, 9.0, 5, "", (2.0, 4.0))]
        assert dr._dash_js_stata(tab, "dash_natscale", 1.0, 9.0, 5) == [2.0, 4.0]
        # a row for another count is not this range's answer
        tab = [(1.0, 9.0, 4, "", (2.0, 4.0))]
        assert dr._dash_js_stata(tab, "dash_natscale", 1.0, 9.0, 5) == \
            dr._dash_natscale_ticks(1.0, 9.0, 5)

    def test_a_range_no_row_holds_is_asked_and_the_rule_runs_again(
            self, monkeypatch):
        asked = []

        def oracle(table, lo, hi, n, unit):
            asked.append((lo, hi, n, unit))
            return [3.0, 6.0] if (lo, hi) == (1.0, 7.0) else None
        monkeypatch.setattr(dr, "_dash_stata_oracle_kept", oracle)
        assert dr._dash_js_stata(None, "dash_natscale", 1.0, 7.0, 5) == [3.0, 6.0]
        assert asked == [(1.0, 7.0, 5, "")]
        # a date unit is asked in that unit, the range the rule reaches
        asked.clear()
        dr._dash_js_stata(None, "dash_tsnatscale", 500.0, 520.0, 5, "m")
        assert asked == [(500.0, 520.0, 5, "m")]

    def test_the_answers_hold_for_that_call_alone(self):
        tab = [(1.0, 9.0, 5, "", (2.0, 4.0))]
        dr._dash_js_stata(tab, "dash_natscale", 1.0, 9.0, 5)
        assert dr._dash_js("dash_natscale", 1.0, 9.0, 5) == \
            dr._dash_natscale_ticks(1.0, 9.0, 5)

    def test_no_page_block_defines_the_hook(self):
        for text in dr._dash_js_blocks(dr).values():
            assert "function dashjs_stata" not in text
