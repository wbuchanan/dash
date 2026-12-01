"""The restricted-Python-to-JavaScript translator (scripts/py2js.py; ARCH-4,
TR-4.2) and trial 4-T1's three sources (scripts/arch/trial4t1).

The translator must refuse what it cannot translate exactly, so each rule of
the restricted form is pinned from both sides: what it writes, and what it
refuses.  The trial's sources are held to today's JavaScript on the recorded
vectors.
"""
import json
import math
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, ".."))
sys.path.insert(0, _REPO)
sys.path.insert(0, _HERE)

import js_twins as T  # noqa: E402
from js_runner import requires_node  # noqa: E402
from scripts import py2js  # noqa: E402
from scripts.arch import jsvec  # noqa: E402
from scripts.arch.trial4t1 import cal_r, cvar_r, fit_r  # noqa: E402
from scripts.arch.trial4t1 import run as trial  # noqa: E402


def _js(body, names=None, params="a, b"):
    src = "def f(%s):\n%s" % (params, "".join("    %s\n" % ln
                                              for ln in body.split("\n")))
    return py2js.translate(src, dict({"f": "dash_f"}, **(names or {})))


def _refused(body, **kw):
    with pytest.raises(py2js.Refused) as info:
        _js(body, **kw)
    return str(info.value)


class TestTheHelpers:

    def test_div_is_ieee_division(self):
        assert py2js.div(1, 4) == 0.25
        assert py2js.div(1, 0) == math.inf and py2js.div(-1, 0) == -math.inf
        assert py2js.div(1, -0.0) == -math.inf
        assert math.isnan(py2js.div(0, 0)) and math.isnan(py2js.div(math.nan, 0))

    def test_fdiv_and_pmod_floor(self):
        assert py2js.fdiv(7, 2) == 3 and py2js.fdiv(-7, 2) == -4
        assert py2js.pmod(7, 5) == 2 and py2js.pmod(-7, 5) == 3
        assert py2js.pmod(-120, 1000) == 880

    @requires_node
    def test_the_javascript_helpers_agree(self):
        lib = py2js.PRELUDE_JS + 'LIB["d"] = dash_r_fdiv; LIB["m"] = dash_r_pmod;'
        cases = [[7, 2], [-7, 2], [-120, 1000], [0, 7], [146096, 146097]]
        got = jsvec.replay_source(lib, {"d": [json.dumps(c) for c in cases],
                                        "m": [json.dumps(c) for c in cases]})
        assert [json.loads(r[0]) for r in got["d"]] == [py2js.fdiv(*c) for c in cases]
        assert [json.loads(r[0]) for r in got["m"]] == [py2js.pmod(*c) for c in cases]


class TestWhatItWrites:

    def test_a_function_with_its_locals_declared_once(self):
        js = _js("s = a + b\ns = s * 2\nreturn s - 1")
        assert js == ("function dash_f(a, b) {\nlet s;\ns = a + b;\n"
                      "s = s * 2;\nreturn s - 1;\n}\n")

    def test_division_goes_through_the_helpers(self):
        js = _js("return div(a, b) + fdiv(a, b) + pmod(a, b)")
        assert "return a / b + dash_r_fdiv(a, b) + dash_r_pmod(a, b);" in js

    def test_comparisons_are_strict(self):
        js = _js("if a == b or a != 1 and not (a < b):\n    return 1\nreturn 0")
        assert "((a === b) || ((a !== 1) && (!(a < b))))" in js

    def test_none_is_compared_by_is(self):
        js = _js("if a is None or b is not None:\n    return None\nreturn True")
        assert "(a === null)" in js and "(b !== null)" in js
        assert "return null;" in js and "return true;" in js

    def test_a_flag_is_tested_by_is(self):
        js = _js("if a is True and b is not False:\n    return 1\nreturn 0")
        assert "((a === true) && (b !== false))" in js

    def test_a_chained_comparison_is_both_halves(self):
        assert "((0 <= a) && (a < b))" in _js("if 0 <= a < b:\n    return 1\nreturn 0")

    def test_loops(self):
        js = _js("s = 0\nfor i in range(a):\n    s += i\n"
                 "for j in range(b, 0, -1):\n    s -= j\n"
                 "for v in [1, 2]:\n    s *= v\n"
                 "while s > 9:\n    s -= 9\n    if s == 3:\n        break\n"
                 "    continue\nreturn s")
        assert "for (i = 0; i < a; i += 1) {" in js
        assert "for (j = b; j > 0; j += -1) {" in js
        assert "for (v of [1, 2]) {" in js
        assert "while (s > 9) {" in js and "break;" in js and "continue;" in js
        assert "let s, i, j, v;" in js

    def test_lists_and_dicts(self):
        js = _js('x = [0] * a\nx[0] = b\ny = x.copy()\ny.append(len(x))\n'
                 'return {"x": x, "n": y[1]}')
        assert "x = new Array(a).fill(0);" in js and "x[0] = b;" in js
        assert "y = x.slice();" in js and "y.push(x.length);" in js
        assert 'return {"x": x, "n": y[1]};' in js

    def test_the_maths_both_languages_share(self):
        js = _js("return [math.sqrt(a), math.floor(a), math.ceil(a), "
                 "math.trunc(a), abs(a), math.inf, -math.inf, math.nan]")
        for word in ("Math.sqrt(a)", "Math.floor(a)", "Math.ceil(a)",
                     "Math.trunc(a)", "Math.abs(a)", "Infinity", "(-Infinity)",
                     "NaN"):
            assert word in js

    def test_predicates_are_conditions(self):
        js = _js("if math.isfinite(a) and not math.isnan(b):\n    return 1\nreturn 0")
        assert "(Number.isFinite(a) && (!Number.isNaN(b)))" in js

    def test_min_and_max_follow_python_s_rule(self):
        js = _js("return [min(a, b), max(a, b)]")
        assert "(b < a ? b : a)" in js and "(b > a ? b : a)" in js

    def test_a_conditional_value(self):
        assert "return (a > b) ? a : b;" in _js("return a if a > b else b")

    def test_tables_and_the_module_s_own_functions(self):
        src = ('"""doc"""\nimport math\nLIMITS = {"d": [1, 2.5], "s": "x"}\n'
               "def g(v):\n    return v + LIMITS[\"d\"][0]\n"
               "def f(a):\n    return g(a)\n")
        js = py2js.translate(src, {"f": "dash_f", "g": "dash_g"})
        assert js.startswith('const LIMITS = {"d": [1, 2.5], "s": "x"};\n')
        assert 'return v + LIMITS["d"][0];' in js and "return dash_g(a);" in js

    @pytest.mark.parametrize("python,javascript", [
        # a product in a sum, and a left operand of the same level, stand bare
        ("a + b * c", "a + b * c"),
        ("a * b + c", "a * b + c"),
        ("a - b + c", "a - b + c"),
        ("a * b * c", "a * b * c"),
        ("div(a, b) * c", "a / b * c"),
        ("a + div(b, c)", "a + b / c"),
        # the order of the arithmetic is the text's: these keep their brackets
        ("a + (b + c)", "a + (b + c)"),
        ("a - (b - c)", "a - (b - c)"),
        ("a * (b * c)", "a * (b * c)"),
        ("a * (b + c)", "a * (b + c)"),
        ("(a + b) * c", "(a + b) * c"),
        ("a * div(b, c)", "a * (b / c)"),
        ("div(a, b * c)", "a / (b * c)"),
        ("div(a, div(b, c))", "a / (b / c)"),
        ("div(a * b, c)", "a * b / c"),
        ("div(a + b, c)", "(a + b) / c"),
        ("a - -b", "a - (-b)"),
        ("-(a + b)", "-(a + b)"),
        ("-a * b", "(-a) * b"),
        # where a comma or a bracket bounds it, a sum needs none of its own
        ("[a + b, a * b][c + 1]", "[a + b, a * b][c + 1]"),
        ("abs(a - b)", "Math.abs(a - b)"),
        ("math.floor(div(a, b) + 0.5) * c", "Math.floor(a / b + 0.5) * c"),
        ("fdiv(a + 1, 2)", "dash_r_fdiv(a + 1, 2)"),
        ("max(0.0, a - b)", "a - b > 0.0 ? a - b : 0.0"),
        ("min(-a, b)", "b < -a ? b : -a"),
        ("max(a if b > c else c, 1)", "1 > ((b > c) ? a : c) ? 1 : ((b > c) ? a : c)"),
    ])
    def test_brackets_keep_the_order_and_nothing_more(self, python, javascript):
        js = _js("return " + python, params="a, b, c")
        assert js.splitlines()[1] == "return %s;" % javascript

    @requires_node
    def test_the_bracket_rule_changes_no_value(self):
        """Each expression above, evaluated in Python and by the generated
        JavaScript on numbers chosen so that a wrong grouping shows."""
        exprs = ["a + b * c", "a - b + c", "a + (b + c)", "a - (b - c)",
                 "a * (b * c)", "a * b * c", "div(a, b) * c", "a * div(b, c)",
                 "div(a, b * c)", "div(a, div(b, c))", "div(a * b, c)",
                 "div(a + b, c)", "a - -b", "-(a + b)", "-a * b",
                 "max(0.0, a - b)", "min(-a, b)"]
        src = "".join("def f%d(a, b, c):\n    return %s\n" % (i, e)
                      for i, e in enumerate(exprs))
        names = {"f%d" % i: "dash_f%d" % i for i in range(len(exprs))}
        lib = py2js.PRELUDE_JS + py2js.translate(src, names) + "".join(
            'LIB["%s"] = %s;\n' % (n, n) for n in names.values())
        scope = {"div": py2js.div}
        exec(src, scope)
        cases = [[0.1, 0.2, 0.3], [1e16, 1.0, -1e16], [3.0, 7.0, 1e-3],
                 [-2.5, 1e308, 10.0], [1e-320, 3.0, 7.0]]
        got = jsvec.replay_source(lib, {n: [json.dumps(c) for c in cases]
                                        for n in names.values()})
        for py_name, js_name in names.items():
            for c, r in zip(cases, got[js_name]):
                assert T.canon(T.decode(json.loads(r[0]))) == \
                    T.canon(scope[py_name](*c)), (py_name, c)

    def test_text_is_read_like_a_list(self):
        js = _js('out = ""\nfor i in range(len(a)):\n    out += a[i]\n'
                 'if a.startswith(b, 2) and a.find(b) >= 0:\n'
                 '    out = out + a[1:3] + a[2:] + "0" * (len(b) - 1)\n'
                 'return out')
        assert 'out = "";' in js and "out += a[i];" in js
        assert "if (a.startsWith(b, 2) && (a.indexOf(b) >= 0)) {" in js
        assert ('out = out + a.slice(1, 3) + a.slice(2) + '
                '"0".repeat(b.length - 1 > 0 ? b.length - 1 : 0);') in js

    @requires_node
    def test_text_means_the_same_in_both_languages(self):
        src = ('def f(a, b):\n    out = ""\n    for i in range(len(a)):\n'
               '        if a.startswith(b, i):\n            out += "[" + a[i:i + 2] + "]"\n'
               '        else:\n            out += a[i]\n'
               '    return out + "|" + a[2:] + "|" + "ab" * (a.find(b) - 1)\n')
        lib = py2js.translate(src, {"f": "dash_f"}) + 'LIB["dash_f"] = dash_f;\n'
        scope = {}
        exec(src, scope)
        cases = [["abcabc", "bc"], ["", "x"], ["aaa", "a"], ["x,y.z", ","],
                 ["abc", "zz"], ["ab", ""], ["héllo wörld", "ö"]]
        got = jsvec.replay_source(lib, {"dash_f": [json.dumps(c) for c in cases]})
        for c, r in zip(cases, got["dash_f"]):
            assert json.loads(r[0]) == scope["f"](*c), c

    def test_a_docstring_is_dropped(self):
        assert '"""' not in _js('"""what it does"""\nreturn a') \
            and "what it does" not in _js('"""what it does"""\nreturn a')


class TestWhatItRefuses:

    @pytest.mark.parametrize("body,word", [
        ("return a / b", "div()"),
        ("return a // b", "div()"),
        ("return a % b", "div()"),
        ("return a ** 2", "div()"),
        ("return math.exp(a)", "math.exp"),
        ("return math.log(a)", "math.log"),
        ("return sum([a, b])", "sum()"),
        ("return sorted([a, b])", "sorted()"),
        ("return a[-1]", "negative index"),
        ("return a[:2]", "x[a:b] or x[a:]"),
        ("return a[1:5:2]", "x[a:b] or x[a:]"),
        ("return a[-2:]", "negative bound"),
        ("return a[1:-1]", "negative bound"),
        ("return a * \"ab\"", "no other arithmetic on text"),
        ("return \"ab\" - a", "no other arithmetic on text"),
        ("return a.startswith(b)", "startswith(t, i)"),
        ("return a.upper()", "startswith(t, i)"),
        ("return f\"{a}\"", "JoinedStr"),
        ("return \"%d\" % a", "div()"),
        ("return a[-b]", "negative index"),
        ("if a:\n    return 1\nreturn 0", "bare value"),
        ("while a:\n    a -= 1\nreturn a", "bare value"),
        ("return not a", "bare value"),
        ("return a and b", "bare value"),
        ("if a == None:\n    return 1\nreturn 0", "by `is'"),
        ("if a is b:\n    return 1\nreturn 0", "True or False only"),
        ("if a is 1:\n    return 1\nreturn 0", "True or False only"),
        ("return a in b", "only <"),
        ("return [0, 1] * a", "[c] * n"),
        ("return [b] * a", "[c] * n"),
        ("return [a] + [b]", "[c] * n"),
        ("return {a: 1}", "string constants"),
        ("return (a, b)", "Tuple"),
        ("x, y = a, b\nreturn x", "a name or to an item"),
        ("x = y = a\nreturn x", "one target"),
        ("return undefined_name", "not a parameter"),
        ("return a.real", "no attribute"),
        ("return a.sort()", "append, copy"),
        ("return min(a, b, 1)", "min()"),
        ("return f(a, b=1)", "keyword"),
        ("return float(a)", "float()"),
        ("return str(a)", "str()"),
        ("return 2 ** 60 if a > b else 0", "div()"),
        ("return 9007199254740993", "2**53"),
        ("for i in range(a, b, a):\n    pass\nreturn 0", "literal whole number"),
        ("for i in range(a):\n    pass\nelse:\n    pass\nreturn 0", "no else"),
        ("try:\n    return a\nexcept Exception:\n    return b", "Try"),
        ("with a:\n    return b", "With"),
        ("return [v for v in a]", "ListComp"),
        ("return lambda: a", "Lambda"),
        ("a\nreturn b", "does nothing"),
        ("a /= b\nreturn a", "only +="),
    ])
    def test_what_is_outside_the_form(self, body, word):
        assert word in _refused(body)

    def test_the_message_names_the_line(self):
        assert _refused("x = a\nreturn x / b").startswith("line 3:")

    @pytest.mark.parametrize("src,word", [
        ("def f(a, b=1):\n    return a\n", "positional"),
        ("def f(*a):\n    return a\n", "positional"),
        ("def g(a):\n    return a\n", "no JavaScript name"),
        ("@staticmethod\ndef f(a):\n    return a\n", "decorators"),
        ("limits = [1]\n", "capitals"),
        ("LIMITS = [1, x]\n", "literal"),
        ("LIMITS = {1: 2}\n", "keys are strings"),
        ("LIMITS = [float('nan')]\n", "literal"),
        ("class A:\n    pass\n", "tables and functions"),
        ("LIMITS = [1]\ndef f(a):\n    LIMITS = a\n    return a\n", "is a table"),
    ])
    def test_what_a_module_may_not_hold(self, src, word):
        with pytest.raises(py2js.Refused) as info:
            py2js.translate(src, {"f": "dash_f"})
        assert word in str(info.value)


class TestTheTrialSources:
    """Trial 4-T1: each source, run as Python, gives today's JavaScript's
    recorded results; its generated JavaScript does too (under node).  The
    fit pair is held to the JavaScript it was written from, as the trial
    recorded it (scripts/arch/trial4t1/fit_record.json): the page's least
    squares has since taken the Python's rules (BUGS.md, "The page's least
    squares kept every column of a nearly collinear design")."""

    FIT = {"weight_norm": "dash_weight_norm", "solve": "dash_solve",
           "wls": "dash_wls"}

    @pytest.fixture(scope="class")
    def record(self):
        return jsvec.read()["functions"]

    @pytest.fixture(scope="class")
    def fit_record(self):
        return jsvec.read(trial.FIT_RECORD)["functions"]

    @pytest.mark.parametrize("key,fn", [
        ("dash_wls", fit_r.wls), ("dash_solve", fit_r.solve),
        ("dash_weight_norm", fit_r.weight_norm),
        ("dash_fmt_calendar", cal_r.calendar)])
    def test_the_python_gives_the_recorded_result(self, record, fit_record,
                                                   key, fn):
        vectors = (fit_record if key in self.FIT.values() else record)[key]["vectors"]
        assert vectors
        for v in vectors:
            got = T.canon(fn(*T.decode(v["args"])))
            assert got == T.canon(T.decode(v["ret"])), v["args"]

    @requires_node
    def test_the_generated_fit_gives_the_recorded_results(self, fit_record):
        lib, js = trial.generated("fit_r", self.FIT)
        doc = {"functions": {k: fit_record[k] for k in self.FIT.values()}}
        got = jsvec.replay_source(lib, jsvec.vectors_of(doc))
        for key in self.FIT.values():
            for v, r in zip(fit_record[key]["vectors"], got[key]):
                assert json.loads(r[0]) == v["ret"], (key, v["args"])

    @requires_node
    def test_the_generated_calendar_gives_the_recorded_results(self, record):
        lib, _ = trial.generated("cal_r", {
            "ymd": "dash_r_ymd", "first_weekday": "dash_r_first_weekday",
            "calendar": "dash_fmt_calendar"})
        doc = {"functions": {"dash_fmt_calendar": record["dash_fmt_calendar"]}}
        got = jsvec.replay_source(lib, jsvec.vectors_of(doc))["dash_fmt_calendar"]
        for v, r in zip(record["dash_fmt_calendar"]["vectors"], got):
            assert json.loads(r[0]) == v["ret"], v["args"]

    def test_the_calendar_is_python_s_own(self):
        import dash_render as dr
        for kind, values in (("d", (0, 15341, -679350, 2936549, 59.5)),
                             ("c", (0, -120, 1325376000123)),
                             ("w", (2251, -1)), ("m", (-13, 719)),
                             ("q", (-5, 239)), ("h", (119,)), ("y", (100, 9999)),
                             ("d", (3000000, math.nan)), ("x", (1,))):
            for v in values:
                # the page's dash_fmt_calendar (its Python wrapper is gone,
                # ARCH-4 option B): the numbers it gives are doubles
                assert T.canon(cal_r.calendar(v, kind)) == T.canon(
                    dr._dash_js("dash_fmt_calendar", v, kind))

    def test_the_cuts_and_bins_are_python_s_own(self):
        import numpy as np
        import dash_render as dr
        nan = math.nan
        for dom, given, nlevels, minmax, discrete in (
                ([1, 2, 3, 4, 5, nan], None, 4, False, False),
                ([1, 2, 3, 4, 5], None, 4, True, True),
                ([7, 7, nan], None, 3, True, False),
                ([0.5, 2.5, 9], [9, 0, 2.5, 2.5, 4], None, False, True),
                ([3, 4], [1, 2], None, True, False),
                ([nan], None, 3, False, False), ([], [1], None, False, False)):
            eff = cvar_r.cuts(dom, given, nlevels, minmax, discrete)
            arr = np.array(dom, dtype=float)
            assert eff == dr._dash_colorvar_cuts(arr, given, nlevels, minmax,
                                                 discrete=discrete)
            labels, binned, _ = dr._dash_colorvar_bins(
                arr, eff, discrete, lambda v: "L%r" % float(v),
                number_text=lambda v: "L%r" % float(v))
            if len(set(labels)) == len(labels):
                assert cvar_r.bins(dom, dom, eff, discrete) == [
                    -1 if b is None else labels.index(b) for b in binned]

    @pytest.mark.parametrize("name", ["group_thousands", "swap_decimal_comma",
                                      "sci_decimals", "tokenize_picture"])
    def test_the_format_trial_s_text_rules_are_python_s_own(self, record, name):
        """The number-format trial: each text rule, run as Python, gives
        today's JavaScript's recorded results and today's Python's."""
        import dash_render as dr
        from scripts.arch.trial4t1 import fmt_r, run_fmt
        key = run_fmt.NAMES[name]
        for v in record[key]["vectors"]:
            got = T.canon(getattr(fmt_r, name)(*T.decode(v["args"])))
            assert got == T.canon(T.decode(v["ret"])), v["args"]
        # today's rule is the page's own (ARCH-4 option B: its generated
        # Python definition is gone), called in the engine
        for args in run_fmt.text_inputs()[key][:300]:
            assert T.canon(getattr(fmt_r, name)(*args)) == T.canon(
                dr._dash_js(key, *args)), args

    def test_the_format_trial_s_codes_are_the_writer_s(self):
        import dash_render as dr
        from scripts.arch.trial4t1 import fmt_r
        assert fmt_r.CODES == list(dr._DASH_FMT_CODES)

    @requires_node
    def test_the_format_trial_s_generated_script_gives_the_recorded_results(
            self, record):
        from scripts.arch.trial4t1 import run_fmt
        lib, _ = trial.generated("fmt_r", run_fmt.NAMES)
        doc = {"functions": {k: record[k] for k in run_fmt.NAMES.values()}}
        got = jsvec.replay_source(lib, jsvec.vectors_of(doc))
        for key in run_fmt.NAMES.values():
            for v, r in zip(record[key]["vectors"], got[key]):
                assert json.loads(r[0]) == v["ret"], (key, v["args"])

    def test_the_format_trial_s_digits_are_exact(self):
        import decimal
        from scripts.arch.trial4t1 import digits_r, run_fmt
        for a in run_fmt.digit_values()[:200]:
            ip, fp = digits_r.exact_digits(a)
            text = "".join(map(str, ip)) + "." + "".join(map(str, fp or [0]))
            assert decimal.Decimal(text) == decimal.Decimal(a), a
        assert digits_r.exact_digits(0.5) == [[0], [5]]
        assert digits_r.exact_digits(22.0) == [[2, 2], []]

    def test_the_trial_s_streams_are_fixed(self):
        a, b = trial.Lcg(5), trial.Lcg(5)
        assert [a.next() for _ in range(3)] == [b.next() for _ in range(3)]
        assert 0 <= a.next() < 1 and 2 <= a.between(2, 3) < 3
        assert a.whole(4, 6) in (4, 5, 6)
        assert trial.cvar_cases() == trial.cvar_cases()
        assert trial.calendar_inputs() == trial.calendar_inputs()

    def test_tally_counts_and_measures(self):
        a = [T.canon(1.0), T.canon([1.0]), T.canon("x")]
        b = [T.canon(1.0), T.canon([math.nextafter(1.0, 2)]), T.canon("x")]
        same, diff, worst = trial.tally(a, b, T)
        assert (same, diff) == (2, 1) and 0 < worst < 1e-15
        assert trial.tally([T.canon("x")], [T.canon("y")], T) == (0, 1, None)

    def test_results_keeps_a_failure_as_one(self):
        got = trial.results([["[1,2]"], {"error": "boom"}])
        assert got[0] == T.canon([1, 2]) and got[1][0] == "failed"
        assert trial.texts([[1, None]]) == ["[1, null]"]
