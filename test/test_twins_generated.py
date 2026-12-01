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
import re
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, ".."))
sys.path.insert(0, _REPO)
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import page_calls  # noqa: E402
import js_twins as T  # noqa: E402
from scripts import gen_twins, py2js  # noqa: E402
from scripts.arch import jsvec  # noqa: E402

with open(os.path.join(_REPO, "dash_render.py"), encoding="utf-8") as _fh:
    SOURCE = _fh.read()

#: A page function called in the engine (ARCH-4 option B): the calendar
#: and the format writer's text helpers were generated from a Python
#: definition until their last Python caller went; their JavaScript is now
#: their one text, and these tests hold it to the same oracles.
_js = dr._dash_js


def _r(name, *args):
    """The page's dash_r_<name>: the one definition the build runs through
    its engine since the generated blocks became the page's own text
    (ARCH-4 option B, E4)."""
    return _js("dash_r_" + name, *args)


def _js_table(name):
    """A table the page's script declares (``const NAME = [...]``)."""
    m = re.search(r"const %s = (\[[^\]]*\]);" % re.escape(name),
                  dr._dash_js_library_text())
    return json.loads(m.group(1))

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
        marked = {k for k, e in T.PAIRS.items() if e.get("generated")}
        assert marked == made
        for k in marked:
            # a definition that uses exp or log (libm) agrees across the
            # two languages closely, not bit for bit
            assert T.PAIRS[k]["how"] in ("same", "near"), k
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
        assert py2js.div(1, 4) == 0.25
        assert py2js.div(1, 0) == math.inf
        assert py2js.div(-1, 0) == -math.inf
        assert py2js.div(1, -0.0) == -math.inf
        assert math.isnan(py2js.div(0, 0))
        assert math.isnan(py2js.div(math.nan, 0))

    def test_fdiv_floors(self):
        # the page's own (its Python copy went with the last block that
        # used it, ARCH-4 option B)
        assert _js("dash_r_fdiv", 7, 2) == 3 and _js("dash_r_fdiv", -7, 2) == -4

    def test_pmod_is_never_negative(self):
        assert _js("dash_r_pmod", 7, 5) == 2 and _js("dash_r_pmod", -7, 5) == 3
        assert _js("dash_r_pmod", -120, 1000) == 880

    def test_they_are_the_translator_s_own(self):
        for a, b in ((7, 2), (-7, 2), (0, 5), (-120, 1000), (1, 0), (0, 0)):
            assert T.canon(py2js.div(a, b)) == T.canon(py2js.div(a, b))
        for a, b in ((7, 2), (-7, 2), (0, 5), (-120, 1000)):
            assert _js("dash_r_fdiv", a, b) == py2js.fdiv(a, b)
            assert _js("dash_r_pmod", a, b) == py2js.pmod(a, b)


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
        assert _js_table("_DASH_R_MS_RANGE") == [dr._STATA_MS_MIN, dr._STATA_MS_MAX]
        import calendar
        days, total = [], 0
        for m in range(1, 13):
            days.append(total)
            total += calendar.monthrange(2001, m)[1]
        assert _js_table("_DASH_R_CUM") == days

    def test_a_day_is_datetime_s_day(self):
        lo, hi = dr._DASH_FMT_RANGE["d"]
        values = [lo, hi, 0, -1, 59, 60, 365, 366, 14609, 14610] + [
            math.floor(lo + (hi - lo) * u) for u in _stream(11, 3000)]
        got = page_calls.each("dash_r_ymd", [(n - 3653,) for n in values])
        for n, g in zip(values, got):
            d = self.EPOCH + datetime.timedelta(days=n)
            assert g == [d.year, d.month, d.day, d.weekday(),
                         d.timetuple().tm_yday], n

    def test_a_month_s_first_weekday_is_datetime_s(self):
        for year in (100, 101, 1600, 1900, 1959, 1960, 2000, 2024, 9999):
            for month in range(1, 13):
                assert _js("dash_r_first_weekday", year, month) == \
                    datetime.date(year, month, 1).weekday()

    def test_a_date_time_is_datetime_s(self):
        lo, hi = _js_table("_DASH_R_MS_RANGE")
        values = [lo, hi, 0, -1, -120, 999, 1000, 1325376000123] + [
            math.floor(lo + (hi - lo) * u) for u in _stream(13, 2000)]
        base = datetime.datetime(1960, 1, 1)
        got = page_calls.each("dash_fmt_calendar", [(ms, "c") for ms in values])
        got_c = page_calls.each("dash_fmt_calendar",
                                [(ms + 0.5, "C") for ms in values])
        for ms, g, gc in zip(values, got, got_c):
            t = base + datetime.timedelta(milliseconds=ms)
            assert g == {
                "year": t.year, "month": t.month, "day": t.day,
                "hour": t.hour, "minute": t.minute, "second": t.second,
                "ms": ms % 1000, "weekday": t.weekday(),
                "doy": t.timetuple().tm_yday, "quarter": (t.month - 1) // 3 + 1,
                "half": (t.month - 1) // 6 + 1, "week": None}, ms
            assert gc == g or ms == hi

    @pytest.mark.parametrize("kind,per", [("m", 12), ("q", 4), ("h", 2)])
    def test_a_period_starts_on_its_first_month(self, kind, per):
        lo, hi = dr._DASH_FMT_RANGE[kind]
        for n in [lo, hi, 0, -1, 1] + [math.floor(lo + (hi - lo) * u)
                                       for u in _stream(17, 500)]:
            year, month = 1960 + n // per, (n % per) * (12 // per) + 1
            got = _js("dash_fmt_calendar", n, kind)
            assert (got["year"], got["month"], got["day"]) == (year, month, 1)
            assert got["weekday"] == datetime.date(year, month, 1).weekday()
            assert got["quarter"] == (month - 1) // 3 + 1
            assert got["half"] == (month - 1) // 6 + 1
            assert got["doy"] is None and got["week"] is None

    def test_a_week_and_a_year(self):
        w = _js("dash_fmt_calendar", 2251, "w")
        d = self.EPOCH + datetime.timedelta(days=2251 * 7)
        assert (w["year"], w["week"], w["month"], w["day"]) == (
            1960 + 2251 // 52, 2251 % 52 + 1, d.month, d.day)
        y = _js("dash_fmt_calendar", 2024.7, "y")
        assert (y["year"], y["month"], y["day"], y["doy"]) == (2024, 1, 1, 1)
        assert y["weekday"] == datetime.date(2024, 1, 1).weekday()

    @pytest.mark.parametrize("value,kind", [
        (math.nan, "d"), (math.inf, "c"), (2936550, "d"), (-679351, "d"),
        (99, "y"), (10000, "y"), (253717919999999 + 1, "c"), (1, "x")])
    def test_no_date_is_none(self, value, kind):
        assert _js("dash_fmt_calendar", value, kind) is None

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


def _tick_ranges():
    """A fixed list of (lo, hi, n, unit): 300 ranges a unit, of every size."""
    out = []
    for u, unit in enumerate("dwmqhy"):
        lo_l, hi_l = dr._DASH_TS_LIMITS[unit]
        us = list(_stream(100 + u, 900))
        for i in range(300):
            a = lo_l + (hi_l - lo_l) * us[3 * i]
            width = [(hi_l - lo_l) * us[3 * i + 1], 1 + 30 * us[3 * i + 1],
                     200 * us[3 * i + 1], 3000 * us[3 * i + 1],
                     float(int(12 * us[3 * i + 1])), 0.001 + us[3 * i + 1]][i % 6]
            b = min(hi_l, a + width)
            if i % 3 == 0:
                a, b = float(math.floor(a)), float(math.floor(b))
            out.append((a, b, [5, 3, 10, 2, 7, 1, 25, 4, 6][i % 9], unit))
    return out


class TestTheDateTicks:
    """dates.ticks: each function against something that is not its own
    text, and the whole rule against what the hand-written copies gave."""

    EPOCH = datetime.date(1960, 1, 1)
    UNIX = datetime.date(1970, 1, 1)

    def test_its_tables(self):
        assert _js_table("_DASH_R_YEARS") == [dr._STATA_YEAR_MIN, dr._STATA_YEAR_MAX]

    def test_round_half_even_is_python_s_round(self):
        vs = []
        for u in _stream(3, 4000):
            x = (u - 0.5) * 2e6
            vs += [x, math.floor(x) + 0.5, float(math.floor(x))]
        got = page_calls.each("dash_r_round_half_even", [(v,) for v in vs])
        bad = [(v, g) for v, g in zip(vs, got) if g != round(v)]
        assert not bad, bad[:5]

    def test_the_pair_is_cpython_s_set_order(self):
        xs = [(u - 0.5) * 6e6 for u in _stream(5, 4000)]
        got = page_calls.each("dash_r_ts_pair", [(x,) for x in xs])
        bad = [(x, g) for x, g in zip(xs, got)
               if g != list({math.floor(x), math.ceil(x)})]
        assert not bad, bad[:5]
        assert dr._dash_js("dash_r_ts_pair", 7.0) == [7]
        assert dr._dash_js("dash_r_ts_pair", 7.5) == [8, 7]
        assert dr._dash_js("dash_r_ts_pair", 6.5) == [6, 7]

    def test_the_civil_calendar_is_datetime_s(self):
        lo, hi = -719162, 2932896          # 0001-01-01 and 9999-12-31
        ns = [math.floor(lo + (hi - lo) * u)
              for u in list(_stream(7, 4000)) + [0.0, 1.0]]
        ds = [self.UNIX + datetime.timedelta(days=n) for n in ns]
        civ = page_calls.each("dash_r_civil_from_days", [(n,) for n in ns])
        back = page_calls.each("dash_r_days_from_civil",
                               [(d.year, d.month, d.day) for d in ds])
        bad = [n for n, d, c, b in zip(ns, ds, civ, back)
               if c != [d.year, d.month, d.day] or b != n]
        assert not bad, bad[:5]

    def test_the_next_month_is_datetime_s(self):
        for y in (100, 1900, 1960, 2000, 2023, 2024, 9998):
            for m in range(1, 13):
                want = (datetime.date(y + (m == 12), m % 12 + 1, 1) - self.UNIX).days
                assert dr._dash_js("dash_r_ts_next_month", y, m) == want

    def test_days_weeks_and_months_are_datetime_s(self):
        # (argument, want) for each rule; each rule crosses once
        rows = {k: [] for k in ("day_week", "frac_month", "month_day",
                                "month_week", "week_day")}
        for u in _stream(9, 3000):
            td = -679350 + (2936549 + 679350) * u
            x = self.EPOCH + datetime.timedelta(days=math.floor(td))
            week = (x.year - 1960) * 52 + min((x.timetuple().tm_yday - 1) // 7, 51)
            rows["day_week"].append((td, week))
            first = datetime.date(x.year, x.month, 1)
            dim = 31 if (x.year == 9999 and x.month == 12) else (
                datetime.date(x.year + (x.month == 12), x.month % 12 + 1, 1)
                - first).days
            rows["frac_month"].append((td, (
                (x.year - 1960) * 12 + x.month - 1
                + (x.day - 1 + (td - math.floor(td))) / dim)))
            j = (x.year - 1960) * 12 + x.month - 1
            rows["month_day"].append((j, (first - self.EPOCH).days))
            rows["month_week"].append((j, (first.year - 1960) * 52 + min(
                (first.timetuple().tm_yday - 1) // 7, 51)))
            rows["week_day"].append((week, (
                datetime.date(x.year, 1, 1) - self.EPOCH).days + 7 * (week % 52)))
        for name, pairs in rows.items():
            got = page_calls.each("dash_r_ts_" + name, [(a,) for a, _w in pairs])
            bad = [(a, g, w) for (a, w), g in zip(pairs, got) if g != w]
            assert not bad, (name, bad[:3])

    def test_no_date_is_none(self):
        assert dr._dash_js("dash_r_ts_week_day", -200000.0) is None
        assert dr._dash_js("dash_r_ts_frac_month", -800000.0) is None
        assert dr._dash_js("dash_r_ts_month_day", -30000) is None
        assert dr._dash_js("dash_r_ts_month_week", -30000) is None
        assert dr._dash_js("dash_r_ts_daily", "w", -96720.0, -96700.0, 5) is not None
        assert dr._dash_js("dash_tsnatscale", -96720.0 - 1, -96700.0, 5, "w") is None

    def test_the_ladder(self):
        got = dr._dash_js("dash_r_ts_ladder", "m")
        assert got[:4] == [[1, 1.0, 0.0], [2, 1.0, 0.0], [3, 3, 0.0], [6, 6, 0.0]]
        assert got[4] == [12, 12, 0] and len(got) == 4 + len(dr._DASH_TS_YEARS)
        fifty = got[4 + dr._DASH_TS_YEARS.index(50)]
        assert fifty == [600, 600, (-(1960 % 50) * 12) % 600]
        assert dr._dash_js("dash_r_ts_ladder", "q")[0] == [1, 1.0, 0.0]

    def test_the_cost_is_the_weighted_sum(self):
        params = dr._DASH_TS_PARAMS["m"]
        lo, hi, n, d, t0, k = 500.25, 530.5, 5, 6.0, 498.0, 7
        t1 = t0 + (k - 1) * d
        r, dk = hi - lo, k - n
        ulo, wlo = max(0.0, t0 - lo), max(0.0, lo - t0)
        uhi, whi = max(0.0, hi - t1), max(0.0, t1 - hi)
        f = [ulo / r, wlo / r, uhi / r, whi / r, max(dk, 0), max(-dk, 0),
             max(dk - 2, 0), max(-dk - 2, 0), max(dk, 0) / n, max(-dk, 0) / n,
             1.0, abs(dk), ulo / d, uhi / d, wlo / d, whi / d, 0.0, 0.0]
        want = 0
        for wt, x in zip(params[0], f):
            want += wt * x
        assert dr._dash_js("dash_r_ts_cost", lo, hi, n, d, t0, t1, k, 1.0, params) == want
        assert dr._dash_js("dash_r_ts_cost", lo, hi, n, d, t0, t1, 1, 0.0, params) is None
        assert dr._dash_js("dash_r_ts_cost", lo, hi, n, d, t0, t1, dr._MAX_AXIS_TICKS + 2,
                                  0.0, params) is None
        assert dr._dash_js("dash_r_ts_cost", lo, hi, n, d, t0, t1, n + 99, 0.0, params) is None

    def test_the_candidates_stay_in_their_bounds(self):
        for lo, hi, n, unit in ((480.0, 720.0, 5, "m"), (100.2, 104.9, 3, "q"),
                                (0.0, 2000.0, 10, "m"), (80.0, 81.5, 6, "h")):
            kcap = math.trunc(dr._DASH_TS_PARAMS[unit][1][0])
            got = dr._dash_js("dash_r_ts_candidates", unit, lo, hi, n, kcap)
            assert got
            kmax = min(dr._MAX_AXIS_TICKS + 1, n + kcap)
            for d, t0, k, fb in got:
                assert d > 0 and fb in (0.0, 1.0)
                assert 2 <= k and (fb == 1.0 or k <= kmax)
                if fb == 0.0:
                    assert t0 <= lo or t0 - lo < d

    def test_every_period_of_a_short_range(self):
        assert dr._dash_js("dash_r_ts_tiny", 500.0, 503.0, 5, "m") == [500, 501, 502, 503]
        assert dr._dash_js("dash_r_ts_tiny", 500.0, 502.0, 10, "m") == list(range(498, 505))
        # a quarter axis asked for 4 to 6 ticks is extended to 4 - r more:
        # r = 1, so 3 more, two of them after the data.
        assert dr._dash_js("dash_r_ts_tiny", 160.0, 161.0, 5, "q") == [159, 160, 161, 162, 163]

    def test_the_whole_rule_is_what_it_was(self):
        """1,800 ranges through _dash_tsnatscale_ticks: the digest is the
        one the hand-written copies gave at cd5b4535, before dates.ticks
        (the calendar, yearly, daily and short-range branches all run)."""
        import hashlib
        text = repr([dr._dash_js("dash_tsnatscale", *c) for c in _tick_ranges()])
        assert hashlib.sha256(text.encode()).hexdigest() == "8854dfd2235932029fa5b4b7226e9c82eb7e9f86e49090d5d6778088900f1063"

    @pytest.mark.skipif(not __import__("shutil").which("node"),
                        reason="node is not installed")
    def test_the_page_gives_the_same_ticks(self):
        cases = _tick_ranges()
        got = jsvec.replay(dr, {"dash_tsnatscale": [json.dumps(list(c))
                                                    for c in cases]})
        for c, r in zip(cases, got["dash_tsnatscale"]):
            assert T.canon(T.decode(json.loads(r[0]))) == T.canon(
                dr._dash_js("dash_tsnatscale", *c)), c


def _count_cases():
    """Fixed inputs: (ascending values, percentile) and (domain, colorcuts,
    colorlevels, colorvarminmax, colordiscrete)."""
    us = _stream(41, 400000)
    pct, cuts = [], []
    for i in range(3000):
        n = [0, 1, 2, 3, 7, 10, 100][i % 7]
        xs = sorted(round((next(us) - 0.5) * 200, i % 3) for _ in range(n))
        p = [25, 50, 75, 10, 90, 0, 100, 81.93, 33.3][i % 9]
        pct.append((xs, p))
    for i in range(1200):
        n = int(next(us) * 25)
        dom = [math.nan if next(us) < 0.1 else
               (float(int(next(us) * 6)) if i % 2 else (next(us) - 0.5) * 40)
               for _ in range(n)]
        if i % 3:
            cuts.append((dom, None, 1 + int(next(us) * 9), bool(i & 1), bool(i & 2)))
        else:
            given = [(next(us) - 0.5) * 50 for _ in range(int(next(us) * 6))]
            cuts.append((dom, given, None, bool(i & 1), bool(i & 2)))
    return pct, cuts


class TestTheCountingRules:
    """counts.percentile and counts.cuts: each against values measured in
    Stata or worked by hand, and against what the hand-written copies gave."""

    def test_the_percentile_is_stata_s(self):
        """[R] summarize's rule, and the case an absolute tolerance got
        wrong (p81.93 of 1..10000 is 8193.5 in Stata)."""
        assert _r("pctl", [1, 2, 3, 4], 50) == 2.5
        assert _r("pctl", [1, 2, 3, 4], 25) == 1.5
        assert _r("pctl", [1, 2, 3, 4, 5], 50) == 3
        assert _r("pctl", [1, 2, 3, 4, 5], 10) == 1
        assert _r("pctl", [7], 99) == 7
        assert _r("pctl", [1, 2, 3], 0) == 1
        assert _r("pctl", [1, 2, 3], 100) == 3
        assert _r("pctl", list(range(1, 10001)), 81.93) == 8193.5
        assert math.isnan(_r("pctl", [], 50))

    def test_the_old_name_gives_a_float(self):
        import numpy as np
        got = dr._dash_js("dash_pctl", np.array([1, 2, 3, 4]), 50)
        assert got == 2.5 and type(got) is float

    def test_colorlevels_cuts_the_range_evenly(self):
        """Measured (colorvar_refusal_truth.json L1-L5): z 0..100 with
        colorlevels(4) under colordiscrete cuts at 20 40 60 80."""
        assert _r("cvar_cuts", 0.0, 100.0, None, 4, False, True) == [
            20.0, 40.0, 60.0, 80.0]
        assert _r("cvar_cuts", 0.0, 100.0, None, 4, False, False) == [
            25.0, 50.0, 75.0]
        assert _r("cvar_cuts", 0.0, 100.0, None, 2, True, False) == [
            0.0, 50.0, 100.0]

    def test_colorcuts_below_the_minimum_are_ignored(self):
        assert _r("cvar_cuts", 3.0, 9.0, [9.0, 1.0, 5.0, 5.0], None, False,
                                    False) == [5.0, 9.0]
        assert _r("cvar_cuts", 3.0, 9.0, [1.0, 2.0], None, False, False) == [3.0]
        assert _r("cvar_cuts", 3.0, 9.0, [], None, True, False) == [3.0, 9.0]
        assert _r("cvar_cuts", 3.0, 9.0, None, None, False, False) == []

    def test_one_value_keeps_its_repeats(self):
        """WP-42 CV-12 (colorvar_plegend_truth.json I5, I5m)."""
        assert _r("cvar_cuts", 3.0, 3.0, None, 3, False, False) == [3.0, 3.0]
        assert _r("cvar_cuts", 3.0, 3.0, None, 3, True, False) == [
            3.0, 3.0, 3.0, 3.0]

    def test_a_value_s_bin(self):
        eff = [2.0, 4.0]
        got = [_r("cvar_bin", v, eff, False, 1.0, 5.0)
               for v in (1.0, 2.0, 2.5, 4.0, 4.5, 5.0, 0.5, 5.5, math.nan)]
        assert got == [0, 0, 1, 1, 2, 2, -1, -1, -1]
        got = [_r("cvar_bin", v, eff, True, 1.0, 5.0)
               for v in (2.0, 4.0, 3.0, 1.0)]
        assert got == [0, 1, -1, -1]
        assert _r("cvar_bin", 1.0, [], False, 1.0, 5.0) == -1
        assert _r("cvar_bin", 1.0, eff, False, None, None) == -1

    def test_the_rules_are_what_they_were(self):
        """The digest of the old names' results on fixed inputs, taken from
        the hand-written copies at a450960d, before counts.*."""
        import hashlib
        import numpy as np
        pct, cuts = _count_cases()
        out = [repr(dr._dash_js("dash_pctl", np.array(xs, dtype=float), p))
               for xs, p in pct]
        for dom, given, nlevels, minmax, discrete in cuts:
            arr = np.array(dom, dtype=float)
            eff = dr._dash_colorvar_cuts(arr, given, nlevels, minmax,
                                         discrete=discrete)
            out.append(repr(eff))
            out.append(repr(_tagged_bins(arr, eff, discrete)))
        assert hashlib.sha256("\n".join(out).encode()).hexdigest() == "06b22f8194c44de6f57d1bcdd39ce386830fb9090a66d5a3c62a929808852bff"


def _tagged_bins(arr, eff, discrete):
    """``_dash_colorvar_bins``' result as the hand-written copy at a450960d
    gave it with every number tagged ``L%r``: its labels are the page's
    dash_cvar_bin_key now, which writes numbers in a format, so the tags
    are rebuilt here around the page's bins (dash_r_cvar_bin) and its
    missing flag (the wrapper's), each label as that copy composed it."""
    import numpy as np
    labels, _b, has_missing = dr._dash_colorvar_bins(arr, eff, discrete)
    if not eff:
        return [], [None for _ in arr], has_missing
    tag = lambda v: "L%r" % float(v)  # noqa: E731
    if discrete:
        tags = [tag(c) for c in eff]
    else:
        def _make(nt):
            return (["\u2264" + nt(eff[0])]
                    + [nt(a) + "\u2013" + nt(b) for a, b in zip(eff, eff[1:])]
                    + [">" + nt(eff[-1])])
        tags = _make(tag)
        if len(set(tags)) < len(tags):
            tags = _make(lambda v: f"{v:g}")
    assert len(tags) == len(labels)
    fin = arr[~np.isnan(arr)]
    lo, hi = (float(fin.min()), float(fin.max())) if len(fin) else (None, None)
    idx = dr._dash_js_map("dash_r_cvar_bin", arr, [float(c) for c in eff],
                          bool(discrete), lo, hi)
    return tags, [None if i < 0 else tags[int(i)] for i in idx], has_missing


def _minor_cases():
    """Fixed inputs for the minor ticks and the key's level centres."""
    us = _stream(271, 200000)
    between, centres = [], []
    for i in range(1500):
        gap = [1.0, 5.0, 10.0, 1000.0, 0.25, 2.5, 0.1][i % 7]
        rmin = float(int(next(us) * 40) - 20) * gap
        rmax = rmin + gap * (1 + int(next(us) * 12))
        lo = rmin - gap * (next(us) * 4 - 1) if i % 5 else None
        hi = rmax + gap * (next(us) * 4 - 1) if i % 6 else None
        between.append(((rmin, rmax, gap), 1 + int(next(us) * 10), lo, hi,
                        bool(i & 1), "log" if i % 4 == 0 else None))
    for i in range(1500):
        lo = (next(us) - 0.5) * 100
        hi = lo if i % 11 == 0 else lo + next(us) * 100
        cuts = sorted(lo - 20 + next(us) * (hi - lo + 40)
                      for _ in range(int(next(us) * 7)))
        log = i % 3 == 0
        if log:
            lo, hi = abs(lo) + 1, abs(lo) + 1 + (hi - lo)
            cuts = [abs(c) + 0.5 for c in cuts]
        centres.append((lo, hi, cuts, log))
    return between, centres


class TestTheMinorTicksAndTheKey:
    """counts.minor and counts.key against worked values and against what
    the hand-written copies gave."""

    def test_evenly_spaced_majors_give_their_gap(self):
        assert _r("even_gap", [0.0, 1000.0, 2000.0, 3000.0]) == [
            0.0, 3000.0, 1000.0]
        assert _r("even_gap", [1000.0, 2000.0, 4000.0]) is None
        assert _r("even_gap", [5.0]) is None and _r("even_gap", []) is None
        assert _r("even_gap", [2.0, 2.0, 2.0]) is None
        assert _r("even_gap", [0.0, 1.0, 2.0000001]) == [0.0, 2.0000001, 1.0]
        assert dr._dash_minor_rule([0, 1000, 2000, 3000]) == (0.0, 3000.0, 1000.0)

    def test_minor_ticks_between_majors(self):
        """Four to a step of 1,000 from 0 to 3,000: every 250."""
        got = _r("minor_between", 0.0, 3000.0, 1000.0, 4, 0.0, 3000.0,
                                       False, False)
        assert got == [250.0 * i for i in range(13)]
        # labelled minors leave the majors out
        got = _r("minor_between", 0.0, 3000.0, 1000.0, 4, 0.0, 3000.0,
                                       True, False)
        assert got == [250.0 * i for i in range(13) if i % 4]
        # a log axis draws none at or below zero
        got = _r("minor_between", 0.0, 20.0, 10.0, 2, -10.0, 20.0, False,
                                       True)
        assert got == [5.0, 10.0, 15.0, 20.0]
        assert _r("minor_between", 0.0, 1.0, 1.0, 1, 0.0, 1e9, False,
                                        False) == []

    def test_a_level_s_centre(self):
        """K3: colorlevels(3) of 1..5 centred at 1.67, 3 and 4.33."""
        e = [1.0, 1.0 + 4 / 3, 1.0 + 8 / 3, 5.0]
        got = _r("key_centres", 1.0, 5.0, e, False)
        assert [round(v, 2) for v in got] == [1.67, 3.0, 4.33]
        assert _r("key_centres", 1.0, 100.0, [1.0, 10.0, 100.0], True) == [
            math.sqrt(10.0), math.sqrt(1000.0)]
        # a level the values do not reach, and a level of no width
        got = _r("key_centres", 5.0, 9.0, [2.0, 4.0, 6.0, 10.0], False)
        assert math.isnan(got[0]) and got[1:] == [5.0, 8.0]
        got = _r("key_centres", 3.0, 3.0, [3.0, 3.0, 3.0], False)
        assert all(math.isnan(v) for v in got)

    def test_the_rules_are_what_they_were(self):
        """The digest of the old names' results on fixed inputs, taken from
        the hand-written copies at 51af1f17, before counts.minor and
        counts.key."""
        import hashlib
        between, centres = _minor_cases()
        # the page's own dash_minor_between (its Python wrapper is gone)
        out = [repr(dr._dash_js("dash_minor_between", list(rule), n, lo, hi,
                                lab, kind))
               for rule, n, lo, hi, lab, kind in between]
        out += [repr(dr._dash_key_bin_centres(lo, hi, cuts, log=log))
                for lo, hi, cuts, log in centres]
        assert hashlib.sha256("\n".join(out).encode()).hexdigest() == "e1954f9acf6184aa3b89dd4b6a851feac0e0fddac666160868ec4db29ad50257"


def _format_cases():
    """Fixed (value, format) pairs: every picture code under every date
    kind, and the number formats that use the text helpers."""
    us = _stream(1128, 200000)
    pictures = ["", "DDmonCCYY", "NN/DD/YY", "Dayname,_Month_dd,_CCYY",
                "JJJ_jjj", "DAYNAME_Day_day_Da_da_Mon_mon_Month_month",
                "cc_CC_yy_YY_nn_NN_dd_DD", "CCYY-NN-DD!THH:MM:SS.sss",
                "hh:MM_am", "Hh:mm:ss_AM", "hH.MM_a.m.", "HH:MM:SS.s_A.M.",
                "SS.ss", "CCYY!www", "CCYY!WW", "CCYY!qq_h", "+DD+mon+",
                "!D!D_x-y/z"]
    out = []
    for kind in "dwmqhycC":
        lo, hi = (dr._DASH_FMT_RANGE[kind] if kind in dr._DASH_FMT_RANGE
                  else _js_table("_DASH_R_MS_RANGE"))
        for pic in pictures:
            for left in ("", "-"):
                for v in [lo, hi, 0, lo - 1, 1e300] + [
                        float(int(lo + (hi - lo) * next(us))) for _ in range(6)]:
                    out.append((v, "%" + left + "t" + kind + pic))
    for fmt in ("%12.0gc", "%12.2fc", "%9,2f", "%10.3e", "%6.2e", "%12,0gc",
                "%9.0g", "%15.0fc"):
        for v in [0, 1234567.891, -0.5, 1e15, 3.0e21, 99.995] + [
                (next(us) - 0.3) * 10 ** int(next(us) * 12) for _ in range(40)]:
            out.append((v, fmt))
    return out


class TestTheFormatText:
    """formats.text: the writer's text helpers and its date writer, against
    worked values and against what the hand-written copies gave."""

    def test_its_tables_hold_every_code(self):
        """A code's width is read straight from the table."""
        assert set(dr._DASH_FMT_CODES) <= set(dr._DASH_FMT_WIDTHS)

    def test_a_whole_number_as_text(self):
        assert _js("dash_r_pad", 7, 2) == "07" and _js("dash_r_pad", 7, 3) == "007"
        assert _js("dash_r_pad", 123, 2) == "123" and _js("dash_r_pad", 0, 2) == "00"

    def test_thousands_separators(self):
        for digits, want in (("", ""), ("1", "1"), ("123", "123"),
                             ("1234", "1,234"), ("123456", "123,456"),
                             ("1234567", "1,234,567")):
            assert _js("dash_r_group_thousands", digits) == want

    def test_the_decimal_comma(self):
        assert _js("dash_r_swap_decimal_comma", "1,234.50") == "1.234,50"
        assert _js("dash_r_swap_decimal_comma", "-1e+10") == "-1e+10"

    def test_an_e_format_s_decimals(self):
        """WP-30 P1.5.7: %6.2e of 12345 is 1.2e+04."""
        assert _js("dash_r_sci_decimals", 6, 2, 2, False) == 1
        assert _js("dash_r_sci_decimals", 6, 2, 4, True) == 1
        assert _js("dash_r_sci_decimals", 9, 3, 4, True) == 1
        assert _js("dash_r_sci_decimals", 12, 2, 0, False) == 5
        assert _js("dash_r_sci_decimals", 10, 2, 3, False) == 3
        assert _js("dash_r_sci_decimals", 5, 3, 0, False) == 0

    def test_a_picture_s_codes(self):
        got = _js("dash_r_tokenize_picture", "DDmon!x_CCYY+")
        assert got == [["code", "DD"], ["code", "mon"], ["lit", "x"],
                       ["lit", " "], ["code", "CC"], ["code", "YY"], ["lit", ""]]
        assert _js("dash_r_tokenize_picture", "!") == [["lit", "!"]]
        assert _js("dash_r_tokenize_picture", "Monthx") == [["code", "Month"],
                                                         ["lit", "x"]]
        assert _js("dash_r_picture_width", "DDmonCCYY") == 9
        # 9 + 1 + 1 + 9 + 1 + 2 + 1 + 1 + 2 + 2, and nothing for the +
        assert _js("dash_r_picture_width", "Dayname,_Month_dd,_CCYY+") == 29
        assert _js("dash_r_picture_width", "") == 0

    def test_each_code_s_text(self):
        """24jan2001 13:05:09.047, a Wednesday (weekday 2)."""
        ctx = {"year": 2001, "month": 1, "day": 24, "hour": 13, "minute": 5,
               "second": 9, "ms": 47, "weekday": 2, "doy": 24, "quarter": 1,
               "half": 1, "week": 4}
        want = {"CC": "20", "cc": "20", "YY": "01", "yy": "1", "NN": "01",
                "nn": "1", "DD": "24", "dd": "24", "Month": "January",
                "month": "january", "Mon": "Jan", "mon": "jan",
                "Dayname": "Wednesday", "DAYNAME": "Wednesday", "Day": "Wed",
                "day": "wed", "Da": "We", "da": "we", "WW": "04", "ww": "4",
                "HH": "13", "hH": "13", "hh": "01", "Hh": "1", "MM": "05",
                "mm": "5", "SS": "09", "ss": "9", ".s": ".0", ".ss": ".04",
                ".sss": ".047", "am": "pm", "AM": "PM", "a.m.": "p.m.",
                "A.M.": "P.M.", "JJJ": "024", "jjj": "24", "h": "1", "q": "1",
                "zz": "zz"}
        assert set(want) - {"zz"} == set(dr._DASH_FMT_CODES)
        for code, text in want.items():
            assert _js("dash_r_render_code", code, ctx) == text, code
        noon = dict(ctx, hour=0, week=None, doy=None)
        assert _js("dash_r_render_code", "hh", noon) == "12"
        assert _js("dash_r_render_code", "am", noon) == "am"
        assert _js("dash_r_render_code", "WW", noon) == "00"
        assert _js("dash_r_render_code", "JJJ", noon) == "001"

    def test_a_date_written_in_its_picture(self):
        ctx = _js("dash_r_calendar", 15341, "d")
        assert _js("dash_r_date_text", "DDmonCCYY", ctx, False) == "01jan2002"
        assert _js("dash_r_date_text", "Dayname", ctx, False) == "  Tuesday"
        assert _js("dash_r_date_text", "Dayname", ctx, True) == "Tuesday  "
        assert dr._dash_fmt(15341, "%td") == "01jan2002"

    def test_the_writer_is_what_it_was(self):
        """The digest of _dash_fmt on fixed dates and numbers, taken from
        the hand-written copies at 6dd1ade0, before formats.text."""
        import hashlib
        out = [repr(dr._dash_fmt(v, f)) for v, f in _format_cases()]
        assert len(out) > 3000
        assert hashlib.sha256("\n".join(out).encode()).hexdigest() == "61a7ad1e6054045cd0d2b06ba0f1b7bdd33e4442aac53ffa98d4d7be1916938c"


class TestTheTDistribution:
    """fits.tdist: the functions behind a confidence band's t quantile,
    against closed forms and the standard library, which neither the
    definition nor its JavaScript uses."""

    def test_its_table_is_lanczos_s(self):
        lanczos = _js_table("_DASH_R_LANCZOS")
        assert len(lanczos) == 9
        assert lanczos[0] == 0.99999999999980993

    def test_lgamma_is_the_library_s_to_twelve_digits(self):
        xs = [0.5 + 300 * u for u in _stream(31, 3000)]
        got = page_calls.each("dash_r_lgamma", [(x,) for x in xs])
        bad = [x for x, g in zip(xs, got)
               if not abs(g - math.lgamma(x)) <= 1e-12 * max(abs(math.lgamma(x)), 1.0)]
        assert not bad, bad[:5]
        # whole numbers: the logarithm of a factorial
        assert _r("lgamma", 5) == pytest.approx(math.log(24), rel=1e-13)
        # below one half, by reflection
        assert _r("lgamma", 0.25) == pytest.approx(math.lgamma(0.25), rel=1e-12)

    def test_the_incomplete_beta_s_identities(self):
        """I_x(1, 1) = x; I_x(a, b) = 1 - I_(1-x)(b, a); I_x(a, 1) = x^a."""
        us = _stream(37, 6000)
        abx = [(0.5 + 20 * next(us), 0.5 + 20 * next(us), next(us))
               for _ in range(1500)]
        one = page_calls.each("dash_r_betainc", [(1, 1, x) for _a, _b, x in abx])
        fwd = page_calls.each("dash_r_betainc", [(a, b, x) for a, b, x in abx])
        rev = page_calls.each("dash_r_betainc", [(b, a, 1 - x) for a, b, x in abx])
        pw = page_calls.each("dash_r_betainc", [(a, 1, x) for a, _b, x in abx])
        for (a, b, x), o, f, r, p in zip(abx, one, fwd, rev, pw):
            assert o == pytest.approx(x, rel=1e-13)
            assert f == pytest.approx(1 - r, abs=1e-13)
            assert p == pytest.approx(x ** a, rel=1e-12, abs=1e-300)
        assert _r("betainc", 2, 3, 0) == 0 and _r("betainc", 2, 3, 1) == 1
        # I_x(1, 1) = x (1 - x) cf / 1, so the fraction is 1 / (1 - x)
        assert _r("betacf", 1, 1, 0.5) == pytest.approx(2.0, rel=1e-14)

    def test_the_cdf_s_closed_forms(self):
        """One degree of freedom is the Cauchy distribution; two has the
        closed form 1/2 + t / (2 sqrt(2 + t^2))."""
        ts = [(u - 0.5) * 40 for u in _stream(41, 2000)]
        one = page_calls.each("dash_r_t_cdf", [(t, 1) for t in ts])
        two = page_calls.each("dash_r_t_cdf", [(t, 2) for t in ts])
        for t, c1, c2 in zip(ts, one, two):
            assert c1 == pytest.approx(0.5 + math.atan(t) / math.pi, abs=1e-13)
            assert c2 == pytest.approx(
                0.5 + t / (2 * math.sqrt(2 + t * t)), abs=1e-13)
        assert _r("t_cdf", 0, 7) == 0.5

    def test_the_quantile_s_closed_forms(self):
        ps = [0.001 + 0.998 * u for u in _stream(43, 2000)]
        one = page_calls.each("dash_r_t_ppf", [(p, 1) for p in ps])
        two = page_calls.each("dash_r_t_ppf", [(p, 2) for p in ps])
        for p, q1, q2 in zip(ps, one, two):
            assert q1 == pytest.approx(
                math.tan(math.pi * (p - 0.5)), rel=1e-10, abs=1e-12)
            assert q2 == pytest.approx(
                (2 * p - 1) / math.sqrt(2 * p * (1 - p)), rel=1e-10, abs=1e-12)
        # Stata: invttail(10, .025) = 2.2281389, invttail(30, .025) = 2.0422725
        assert _r("t_ppf", 0.975, 10) == pytest.approx(2.2281388519649385,
                                                            rel=1e-11)
        assert _r("t_ppf", 0.975, 30) == pytest.approx(2.0422724563012373,
                                                            rel=1e-11)
        assert _r("t_ppf", 0.5, 9) == 0
        # a large sample's quantile is the normal's
        from statistics import NormalDist
        assert _r("t_ppf", 0.975, 1e7) == pytest.approx(
            NormalDist().inv_cdf(0.975), rel=1e-6)

    def test_the_old_name_checks_what_it_is_given(self):
        # The old name _t_ppf is gone (ARCH-4 task 5a: only tests called
        # it); the build reads the page's dash_t_ppf, which checks what it
        # is given and answers NaN outside its domain.
        page = lambda p, df: dr._dash_js("dash_t_ppf", float(p), float(df))  # noqa: E731
        assert page(0.975, 10) == _r("t_ppf", 0.975, 10)
        assert type(page(0.5, 3)) is float
        for p, df in ((0, 5), (1, 5), (0.5, 0), (0.5, -1)):
            assert math.isnan(page(p, df))

    @pytest.mark.skipif(not __import__("shutil").which("node"),
                        reason="node is not installed")
    def test_the_page_agrees_to_eleven_digits(self):
        """The two languages run one text; their exp and log differ in the
        last bits, so the quantiles agree closely, not bit for bit."""
        cases = [[0.5 + lev / 200, df] for lev in (90, 95, 99)
                 for df in (1, 2, 3, 5, 10, 30, 100, 1000)]
        got = jsvec.replay(dr, {"dash_t_ppf": [json.dumps(c) for c in cases]})
        for c, r in zip(cases, got["dash_t_ppf"]):
            assert json.loads(r[0]) == pytest.approx(
                dr._dash_js("dash_t_ppf", *c), rel=1e-11), c
        bad = jsvec.replay(dr, {"dash_t_ppf": ["[0, 5]", "[0.5, 0]"]})["dash_t_ppf"]
        assert [json.loads(r[0]) for r in bad] == [{"$n": "NaN"}, {"$n": "NaN"}]


class TestTheSmallHelpers:
    """counts.minor, counts.key and fits.helpers (29nov2026): the small
    rules of the key, the minor ticks, Stata's tick table and the fits'
    grids, against worked values and against what the hand-written copies
    gave."""

    def test_sorting_and_unique_values(self):
        assert _r("sorted", [3.0, 1.0, 2.0, 1.0]) == [1.0, 1.0, 2.0, 3.0]
        assert _r("sorted", []) == []
        assert _r("unique_sorted", [3.0, 1.0, 3.0, 2.0, 1.0]) == [1.0, 2.0, 3.0]
        for vals in ([5.0, -2.5, 0.0, 5.0, 1e9], [1.0] * 4, [-0.0, 0.0]):
            assert _r("unique_sorted", vals) == sorted(set(vals))

    def test_the_minor_rule(self):
        """WP-31 D1: an evenly spaced axis gives its rule; one value a label
        option added (xlabel(#5 2500)) is read past."""
        assert _r("minor_rule", [0.0, 1000.0, 2000.0, 3000.0], []) == [
            0.0, 3000.0, 1000.0]
        assert _r("minor_rule", [0.0, 1000.0, 2000.0, 2500.0, 3000.0],
                                     [2500.0]) == [0.0, 3000.0, 1000.0]
        assert _r("minor_rule", [1000.0, 2000.0, 4000.0], []) is None
        assert _r("minor_rule", [5.0], []) is None

    def test_stata_s_own_ticks_by_range(self):
        rows = [[0.0, 10.0, "", [0, 5, 10]], [15341.0, 15371.0, "d", [1, 2]]]
        assert _r("stata_pick", rows, 10.0, 0.0, "") == [0, 5, 10]
        assert _r("stata_pick", rows, 0.0, 10.0 + 1e-9, "") == [0, 5, 10]
        assert _r("stata_pick", rows, 0.0, 10.1, "") is None
        assert _r("stata_pick", rows, 15341.0, 15371.0, "") is None
        assert _r("stata_pick", rows + [[1, 2, 3]], 15341.0, 15371.0,
                                     "d") == [1, 2]
        table = [(0.0, 10.0, 5, "", (0, 5, 10)), (0.0, 10.0, 3, "", (0, 10))]
        assert dr._dash_stata_pick(table, 0, 10, 3, "") == [0, 10]

    def test_the_key_s_ends_and_range(self):
        assert _r("key_ends", [3.0, float("nan"), -1.0, 7.0]) == [-1.0, 7.0]
        assert _r("key_ends", [float("inf")]) == [None, None]
        assert dr._dash_key_ends(None, "x", [2, 9]) == (2.0, 9.0)
        inset = dr._DASH_KEY_AXIS_INSET
        lo, hi = _r("key_range", 0.0, 100.0, inset, inset, False, False)
        assert lo == pytest.approx(-100 * inset / (1 - 2 * inset))
        assert _r("key_range", 5.0, 5.0, 0.0, 0.0, False, False) == [4.5, 5.5]
        assert _r("key_range", 0.0, 10.0, 0.1, 0.2, True, False) == [
            pytest.approx(-20 / 7), pytest.approx(10 + 10 / 7)]
        assert _r("key_range", -1.0, 10.0, 0.0, 0.0, False, True) == [1, 10]
        a, b = _r("key_range", 1.0, 100.0, 0.0, 0.0, False, True)
        assert a == pytest.approx(1.0) and b == pytest.approx(100.0)
        assert dr._dash_key_range(None, 1) == (0.0, 1.0)

    def test_a_key_s_centres_and_swatches(self):
        """K_cont: price's levels at 2,500, 7,500, 12,500 and 15,453 on an
        axis from its 0 tick to 15,906."""
        got = _r("key_bin_centres", 3291.0, 15906.0, [15000.0, 5000.0, 10000.0],
                                         0.0, 15906.0, False)
        assert got == [2500.0, 7500.0, 12500.0, 15453.0]
        cell = _r("key_cell_data", [1.0, float("nan"), 3.0], ["a", "b", "c"],
                                        True, 6.0, [], 0.0, False)
        assert cell == {"x": [6.0, 6.0], "y": [1.0, 3.0], "c": ["a", "c"],
                        "l": [0.0, 0.0], "r": [12.0, 12.0], "b": [1.0, 3.0],
                        "t": [1.0, 3.0]}

    def test_a_key_s_ticks_and_bins(self):
        pos, txt = _r("key_ticks", [2.0, 1.0, 2.0, float("nan")],
                                        [2.0, 1.0, 2.0, float("nan")],
                                        [None, "one", None, None], "%9.0g", "period")
        assert (pos, txt) == ([1.0, 2.0], ["one", "2"])
        lay = _r("key_bins_layout", [1.0, 5.0, 3.0], [2.0, 4.0], False,
                                         "%9.0g", "period")
        assert lay == [1.0, 5.0, [1.5, 3.0, 4.5], [2.0, 4.0], ["2", "4"]]
        assert _r("key_bins_layout", [], [2.0], False, "%9.0g",
                                          "period")[:2] == [None, None]

    def test_the_colour_key_s_ticks(self):
        assert _r("cvar_ticks", 0.0, 41.0, "minmax", 5, [], False) == [0.0, 41.0]
        assert _r("cvar_ticks", 12.0, 41.0, "auto", 5, [], False) == [
            10.0, 20.0, 30.0, 40.0]
        assert _r("cvar_ticks", 12.0, 41.0, "auto", 5, [], True) == [
            10.0, 12.0, 20.0, 30.0, 40.0, 41.0]
        got = _r("cvar_ticks", 12.0, 41.0, "count", 3, [25.0], False)
        assert 25.0 in got and got == sorted(set(got))

    def test_contour_cuts_and_levels(self):
        rule = {"kind": "levels", "n": 4, "minmax": False}
        assert _r("contour_cuts", rule, 0.0, 40.0, None) == [
            [10.0, 20.0, 30.0], [10.0, 20.0, 30.0]]
        assert _r("contour_cuts", {"kind": "count", "n": 5}, 12.0, 41.0,
                                       None) == [[20.0, 30.0], [10.0, 20.0, 30.0, 40.0]]
        assert _r("contour_cuts", {"kind": "ticks", "ticks": [15.0, 25.0],
                                        "rule": False}, 12.0, 41.0, None) == [
            [15.0, 25.0], [15.0, 25.0]]
        assert _r("contour_cuts", {"kind": "minmax"}, 12.0, 41.0, None) == [
            [41.0], [12.0, 41.0]]
        lv = _r("contour_fill_levels", [20.0, 30.0], [10.0, 40.0], 12.0, 41.0)
        assert lv[1:3] == [20.0, 30.0] and lv[0] == 10.0 and lv[3] > 41.0

    def test_the_fits_grids(self):
        """mband: 9 bands on auto (74 rows); lpoly: _N under 50 rows wins,
        else n() capped at _N."""
        assert _r("mband_default_bands", 74) == 9
        assert _r("mband_default_bands", 2) == 2
        assert _r("mband_default_bands", 0) == 1
        assert _r("lpoly_grid_n", 40, 100) == 40
        assert _r("lpoly_grid_n", 74, None) == 50
        assert _r("lpoly_grid_n", 74, 100) == 74
        assert _r("lpoly_grid_n", 500, 37.9) == 37
        assert _r("lpoly_grid_n", 500, 1) == 50

    def test_count_ticks_are_the_model_outside_stata(self):
        assert page_calls.count_ticks(12.0, 41.0, 5, None) == \
            dr._dash_natscale_ticks(12.0, 41.0, 5)

    def test_the_rules_are_what_they_were(self):
        """The digest of the old names' results on fixed inputs, taken from
        the hand-written copies at 85a79208, before these rules had one
        definition."""
        import hashlib
        assert hashlib.sha256(_small_helper_results(dr).encode()).hexdigest() \
            == "f80c3f1d70d24883621165ff494ab1b989702cf680bb3f64352e35c60c4aedaa"
        # e2fd7502 -> f80c3f1d (ARCH-4 option B, E4: the
        # page's rules run in the engine): 400 lines give floats where the
        # Stata-ticks pick was handed an int table (the same values; the
        # build's tables hold floats), 7 log key ranges differ in their last
        # bits (at most 5e-16 relative: JavaScript's log10 and pow against
        # Python's), every other line as it was.


def _small_helper_results(mod):
    """The old names' answers on fixed inputs, one line each."""
    us = _stream(2911, 400000)
    out = []
    for i in range(400):
        lo = (next(us) - 0.4) * 100
        hi = lo + next(us) * 100
        tk = [(next(us) - 0.4) * 100 for _ in range(int(next(us) * 4))]
        cuts = sorted((next(us) - 0.4) * 100 for _ in range(int(next(us) * 5)))
        out.append(repr(mod._dash_key_ends(lo, hi, tk)))
        inset = [next(us) * 0.2, next(us) * 0.2] if i % 3 == 0 else next(us) * 0.3
        out.append(repr(mod._dash_key_range(lo, hi, inset, log=i % 4 == 0)))
        out.append(repr(mod._dash_key_bin_centres(lo, hi, cuts, tk)))
        out.append(repr(mod._dash_key_bins_layout(tk + [lo, hi], cuts, i % 2 == 0,
                                                  "%9.2f")))
        out.append(repr(mod._dash_key_ticks(tk + cuts, "", "%8.0gc")))
        out.append(repr(mod._dash_key_cell_data(cuts, ["a", "b", "c", "d"], i % 2 == 0,
                                                6.0)))
        spec = [None, {"mode": "minmax"}, {"mode": "count", "n": 3, "extra": tk},
                {"mode": "auto", "minmax": True}][i % 4]
        out.append(repr(page_calls.cvar_ticks(lo, hi, spec)))
        opts = [{"levels": "4"}, {"ccuts": "1 5 9"}, {}, {"levels": "3",
                                                          "minmax": "on"}][i % 4]
        out.append(repr(mod._dash_contour_cuts(opts, lo, hi, {"zlabel": ["", "#3",
                                                              "minmax"][i % 3]})))
        if cuts:
            out.append(repr(mod._dash_contour_fill_levels(cuts, tk, lo, hi)))
        out.append(repr(mod._mband_default_bands(int(next(us) * 3000))))
        out.append(repr(mod._dash_minor_rule([lo + 10.0 * k for k in range(i % 6)],
                                             [lo + 10.0] if i % 3 else [])))
        out.append(repr(mod._dash_stata_pick([(lo, hi, 5, "", (1, 2))], hi, lo, 5, "")))
    return "\n".join(out)
