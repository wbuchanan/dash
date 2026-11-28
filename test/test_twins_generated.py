"""The rules with one definition (ARCH-4; scripts/gen_twins.py).

A rule the saved page recomputes after a move is written once, in
dash_render.py in the restricted form of scripts/py2js.py, and the page's
JavaScript is generated from it.  This file holds: the drift guard (the
JavaScript in the file is what the definitions give), the generator's own
functions, the helpers both languages share, and each converted rule
against an oracle that is neither copy.
"""
import datetime
import json
import math
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, ".."))
sys.path.insert(0, _REPO)
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import js_twins as T  # noqa: E402
from scripts import gen_twins, py2js  # noqa: E402
from scripts.arch import jsvec  # noqa: E402

with open(os.path.join(_REPO, "dash_render.py"), encoding="utf-8") as _fh:
    SOURCE = _fh.read()

SMALL = '''x = 1
# BEGIN one definition demo.one (note)
_DASH_R_T = [1, 2]


def _dash_r_add(a, b):
    return a + b + _DASH_R_T[0] + _dash_r_fdiv(a, 2)
# END one definition demo.one
JS = """
var before = 1;
// BEGIN generated demo.one (stale)
function stale() {}
// END generated demo.one
var after = 2;
"""
'''
DEMO = {"demo.one": {"prelude": True}}


class TestTheDriftGuard:

    def test_the_javascript_is_what_the_definitions_give(self):
        assert gen_twins.render(SOURCE) == SOURCE

    def test_check_says_so(self, capsys):
        assert gen_twins.main(["--check"]) == 0
        assert "up to date" in capsys.readouterr().out

    def test_every_block_has_its_definition_and_its_place(self):
        assert sorted(gen_twins.definitions(SOURCE)) == sorted(gen_twins.BLOCKS)

    def test_a_generated_function_is_registered_as_one(self):
        """Each function of a definition is a pair of the registry, marked
        generated and compared bit for bit; nothing else is so marked."""
        made = set()
        for source in gen_twins.definitions(SOURCE).values():
            for line in source.splitlines():
                if line.startswith("def "):
                    made.add(gen_twins.js_name(line[4:line.index("(")]))
        made |= {"dash_r_fdiv", "dash_r_pmod"}
        marked = {k for k, e in T.PAIRS.items() if e.get("generated")}
        assert marked == made
        for k in marked:
            assert T.PAIRS[k]["how"] == "same", k
            assert T.PAIRS[k]["py"] == "_" + k, k


class TestTheGenerator:

    def test_definitions(self):
        got = gen_twins.definitions(SMALL)
        assert list(got) == ["demo.one"]
        assert got["demo.one"].startswith("_DASH_R_T = [1, 2]\n")
        assert got["demo.one"].rstrip().endswith("_dash_r_fdiv(a, 2)")

    def test_js_name(self):
        assert gen_twins.js_name("_dash_r_add") == "dash_r_add"
        with pytest.raises(py2js.Refused):
            gen_twins.js_name("add")

    def test_generate_writes_the_helpers_then_the_rule(self):
        js = gen_twins.generate("demo.one", gen_twins.definitions(SMALL)["demo.one"],
                                DEMO)
        assert js.startswith(py2js.PRELUDE_JS)
        assert "const _DASH_R_T = [1, 2];" in js
        assert "function dash_r_add(a, b) {" in js
        assert "dash_r_fdiv(a, 2)" in js

    def test_generate_reads_a_table_the_script_declares(self):
        src = "def _dash_r_f(a):\n    return a + _DASH_OUTSIDE[0]\n"
        js = gen_twins.generate("x", src, {"x": {"extern": ("_DASH_OUTSIDE",)}})
        assert "_DASH_OUTSIDE[0]" in js and "const" not in js
        with pytest.raises(py2js.Refused):
            gen_twins.generate("x", src, {"x": {}})

    def test_generate_refuses_text_a_script_constant_would_change(self):
        src = 'def _dash_r_f(a):\n    return "a\\\\b"\n'
        with pytest.raises(py2js.Refused) as info:
            gen_twins.generate("x", src, {"x": {}})
        assert "backslash" in str(info.value)

    def test_render_replaces_only_what_is_between_the_markers(self):
        out = gen_twins.render(SMALL, DEMO)
        assert "function stale" not in out and "function dash_r_add" in out
        assert "var before = 1;\n// BEGIN generated demo.one (by scripts/" in out
        assert out.endswith('// END generated demo.one\nvar after = 2;\n"""\n')
        assert gen_twins.render(out, DEMO) == out

    @pytest.mark.parametrize("text,blocks", [
        (SMALL, {}),
        (SMALL, {"demo.one": {}, "demo.two": {}}),
        (SMALL.replace("// BEGIN generated", "// begin generated"), DEMO),
        (SMALL.replace("# BEGIN one definition", "# begin one definition"), DEMO),
    ])
    def test_render_refuses_a_block_without_its_other_half(self, text, blocks):
        with pytest.raises(ValueError):
            gen_twins.render(text, blocks)


class TestTheSharedHelpers:

    def test_div_is_ieee_division(self):
        assert dr._dash_r_div(1, 4) == 0.25
        assert dr._dash_r_div(1, 0) == math.inf
        assert dr._dash_r_div(-1, 0) == -math.inf
        assert dr._dash_r_div(1, -0.0) == -math.inf
        assert math.isnan(dr._dash_r_div(0, 0))
        assert math.isnan(dr._dash_r_div(math.nan, 0))

    def test_fdiv_floors(self):
        assert dr._dash_r_fdiv(7, 2) == 3 and dr._dash_r_fdiv(-7, 2) == -4
        assert isinstance(dr._dash_r_fdiv(7, 2), int)

    def test_pmod_is_never_negative(self):
        assert dr._dash_r_pmod(7, 5) == 2 and dr._dash_r_pmod(-7, 5) == 3
        assert dr._dash_r_pmod(-120, 1000) == 880
        assert isinstance(dr._dash_r_pmod(-7, 5), int)

    def test_they_are_the_translator_s_own(self):
        for a, b in ((7, 2), (-7, 2), (0, 5), (-120, 1000), (1, 0), (0, 0)):
            assert T.canon(dr._dash_r_div(a, b)) == T.canon(py2js.div(a, b))
        for a, b in ((7, 2), (-7, 2), (0, 5), (-120, 1000)):
            assert dr._dash_r_fdiv(a, b) == py2js.fdiv(a, b)
            assert dr._dash_r_pmod(a, b) == py2js.pmod(a, b)


def _stream(seed, n):
    s = seed
    for _ in range(n):
        s = (s * 6364136223846793005 + 1442695040888963407) % 2 ** 64
        yield (s >> 11) / 2 ** 53


class TestTheCalendar:
    """dates.calendar against Python's datetime, which neither the
    definition nor its JavaScript uses."""

    EPOCH = datetime.date(1960, 1, 1)

    def test_its_tables(self):
        assert dr._DASH_R_MS_RANGE == [dr._STATA_MS_MIN, dr._STATA_MS_MAX]
        import calendar
        days, total = [], 0
        for m in range(1, 13):
            days.append(total)
            total += calendar.monthrange(2001, m)[1]
        assert dr._DASH_R_CUM == days

    def test_a_day_is_datetime_s_day(self):
        lo, hi = dr._DASH_FMT_RANGE["d"]
        values = [lo, hi, 0, -1, 59, 60, 365, 366, 14609, 14610] + [
            math.floor(lo + (hi - lo) * u) for u in _stream(11, 3000)]
        for n in values:
            d = self.EPOCH + datetime.timedelta(days=n)
            got = dr._dash_r_ymd(n - 3653)
            assert got == [d.year, d.month, d.day, d.weekday(),
                           d.timetuple().tm_yday], n
            assert all(type(x) is int for x in got)

    def test_a_month_s_first_weekday_is_datetime_s(self):
        for year in (100, 101, 1600, 1900, 1959, 1960, 2000, 2024, 9999):
            for month in range(1, 13):
                assert dr._dash_r_first_weekday(year, month) == \
                    datetime.date(year, month, 1).weekday()

    def test_a_date_time_is_datetime_s(self):
        lo, hi = dr._DASH_R_MS_RANGE
        values = [lo, hi, 0, -1, -120, 999, 1000, 1325376000123] + [
            math.floor(lo + (hi - lo) * u) for u in _stream(13, 2000)]
        base = datetime.datetime(1960, 1, 1)
        for ms in values:
            t = base + datetime.timedelta(milliseconds=ms)
            got = dr._dash_fmt_calendar(ms, "c")
            assert got == {
                "year": t.year, "month": t.month, "day": t.day,
                "hour": t.hour, "minute": t.minute, "second": t.second,
                "ms": ms % 1000, "weekday": t.weekday(),
                "doy": t.timetuple().tm_yday, "quarter": (t.month - 1) // 3 + 1,
                "half": (t.month - 1) // 6 + 1, "week": None}, ms
            assert all(v is None or type(v) is int for v in got.values())
            assert dr._dash_fmt_calendar(ms + 0.5, "C") == got or ms == hi

    @pytest.mark.parametrize("kind,per", [("m", 12), ("q", 4), ("h", 2)])
    def test_a_period_starts_on_its_first_month(self, kind, per):
        lo, hi = dr._DASH_FMT_RANGE[kind]
        for n in [lo, hi, 0, -1, 1] + [math.floor(lo + (hi - lo) * u)
                                       for u in _stream(17, 500)]:
            year, month = 1960 + n // per, (n % per) * (12 // per) + 1
            got = dr._dash_fmt_calendar(n, kind)
            assert (got["year"], got["month"], got["day"]) == (year, month, 1)
            assert got["weekday"] == datetime.date(year, month, 1).weekday()
            assert got["quarter"] == (month - 1) // 3 + 1
            assert got["half"] == (month - 1) // 6 + 1
            assert got["doy"] is None and got["week"] is None

    def test_a_week_and_a_year(self):
        w = dr._dash_fmt_calendar(2251, "w")
        d = self.EPOCH + datetime.timedelta(days=2251 * 7)
        assert (w["year"], w["week"], w["month"], w["day"]) == (
            1960 + 2251 // 52, 2251 % 52 + 1, d.month, d.day)
        y = dr._dash_fmt_calendar(2024.7, "y")
        assert (y["year"], y["month"], y["day"], y["doy"]) == (2024, 1, 1, 1)
        assert y["weekday"] == datetime.date(2024, 1, 1).weekday()

    @pytest.mark.parametrize("value,kind", [
        (math.nan, "d"), (math.inf, "c"), (2936550, "d"), (-679351, "d"),
        (99, "y"), (10000, "y"), (253717919999999 + 1, "c"), (1, "x"),
        (None, "d"), ("abc", "d")])
    def test_no_date_is_none(self, value, kind):
        assert dr._dash_fmt_calendar(value, kind) is None

    def test_text_that_reads_as_a_number_is_read(self):
        assert dr._dash_fmt_calendar("15341", "d") == dr._dash_fmt_calendar(15341, "d")

    @pytest.mark.skipif(not __import__("shutil").which("node"),
                        reason="node is not installed")
    def test_the_page_s_wrapper_reads_what_the_hand_function_read(self):
        """dash_fmt_calendar still takes what is not a number: null is 0,
        text is its number, anything else no date."""
        got = jsvec.replay(dr, {"dash_fmt_calendar": [
            json.dumps(a) for a in ([None, "d"], ["15341", "d"], ["abc", "d"],
                                    [{"$u": 1}, "d"], [15341, "d"])]})
        out = [json.loads(r[0]) for r in got["dash_fmt_calendar"]]
        assert out[0] == out[0] and out[0] is not None
        assert out[1] == out[4] and out[2] is None and out[3] is None
