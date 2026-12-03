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
from common_helpers import _copy_renderer  # noqa: E402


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

    def test_a_compressed_copy_reads_back(self):
        # what a generated app's reader decompresses (BUGS.md "The served
        # app's copy of the engine named a function the app does not
        # carry")
        import base64
        import zlib
        z = base64.b64encode(zlib.compress(b"LIB.y = 2;")).decode()
        assert dr._dash_js_library_unz(z) == "LIB.y = 2;"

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

    def test_a_stand_in_passed_twice_is_one_object(self):
        S = dr.DashStandIn
        refs = dr._DashJsRefs()
        s = S(a=1.0)
        assert dr._dash_js_enc([s, s], refs) == [
            {"$s": [["a", 1.0]], "$k": 0}, {"$K": 0}]
        assert refs.ref(s) == (0, False) and refs.items == [s]
        # the page sets it once and it comes back as itself
        b = S(palette=[], low=0.0, high=1.0)
        _out, after = dr._dash_js_after(
            "dash_cvar_step_bar", {"bar": b, "zrange": None},
            ["#0000ff", "#ff0000"], [4.0], 2.0)
        assert after[0]["bar"] is b
        assert b == {"palette": ["#0000ff", "#ff0000"], "low": 2.0,
                     "high": 6.0}

    def test_a_model_goes_as_a_stand_in_of_its_properties(self):
        from bokeh.models import ColumnDataSource, LinearColorMapper
        from bokeh.plotting import figure
        fig = figure()
        src = ColumnDataSource({"x": np.array([0, 86400000],
                                              dtype="datetime64[ms]"),
                                "y": [1.0, 2.0]})
        r = fig.scatter("x", "y", source=src)
        m = LinearColorMapper(palette=["#000000"], low=0.0, high=1.0)
        made = {}
        got = dr._dash_standin_of({"r": r, "m": m, "f": fig, "again": m},
                                  made)
        assert got["m"] is got["again"] and got["m"].model is m
        assert got["m"]["low"] == 0.0 and got["m"]["palette"] == ["#000000"]
        # the data is a stand-in of its own; a date column in epoch ms
        d = got["r"]["data_source"]["data"]
        assert isinstance(d, dr.DashStandIn)
        assert list(d["x"]) == [0.0, 86400000.0]
        # a figure's renderers go bare unless met elsewhere: this one is
        assert got["f"]["renderers"][0] is got["r"]
        # a value spec as {"value"}; anything else as a bare stand-in
        assert dr._dash_standin_of(dr._dash_standin_of, {}) == {}

    def test_same_compares_values_not_containers(self):
        same = dr._dash_standin_same
        assert same(np.array([1.0, np.nan]), [1.0, math.nan])
        assert same([None, "a"], [None, "a"])
        assert not same([1.0], [1.0, 2.0])
        assert same({"a": [1, 2]}, {"a": np.array([1.0, 2.0])})
        assert not same(dr.DashStandIn(), dr.DashStandIn())
        assert same(2, 2.0) and not same("a", "b")

    def test_stand_ins_come_back_as_their_models(self):
        from bokeh.models import Range1d
        rng = Range1d(start=0, end=1)
        st = dr._dash_standin_of(rng, {})
        assert dr._dash_standin_models([st, {"k": st}, np.array([1.0])]) \
            == [rng, {"k": rng}, [1.0]]
        bare = dr.DashStandIn(a=1.0)
        assert dr._dash_standin_models(bare) == {"a": 1.0}

    def test_what_the_page_set_goes_back_in_the_model_s_types(self):
        from bokeh.models import ColumnDataSource, FixedTicker, LinearAxis
        ax = LinearAxis(ticker=FixedTicker(ticks=[0.0, 5.0]),
                        major_label_overrides={0.0: "0", 5.0: "5"})
        src = ColumnDataSource({"id": np.array([3, 4]), "v": [1.0, 2.0]})
        made = {}
        sa = dr._dash_standin_of(ax, made)
        ss = dr._dash_standin_of(src, made)
        # as the page leaves them: new labels, bounds, rows
        sa["major_label_overrides"] = {"5": "five", "10": "10"}
        sa["bounds"] = [0.0, 10.0]
        ss["data"] = {"id": [4.0], "v": [2.0]}
        dr._dash_standin_back(sa)
        dr._dash_standin_back(ss, {"id"})
        assert ax.major_label_overrides == {5.0: "five", 10.0: "10"}
        assert ax.bounds == (0.0, 10.0)
        assert src.data["id"] == [4] and isinstance(src.data["id"][0], int)
        # a value it left as it was is not written again
        before = ax.ticker
        dr._dash_standin_back(made[id(ax.ticker)])
        assert ax.ticker is before and list(before.ticks) == [0.0, 5.0]

    def test_a_column_the_page_passes_on_stays_the_model_s_own(self):
        # the page's key cell writes its text source anew with
        # Object.assign: the column it passes on comes back as the very
        # column the model holds, the one it made as a list
        from bokeh.models import (ColumnDataSource, FixedTicker, LinearAxis,
                                  Range1d)
        texts = ColumnDataSource({"x": np.array([1.0]), "y": [0.0],
                                  "text": ["t"]})
        x = texts.data["x"]
        tk = FixedTicker(ticks=[0.0, 10.0])
        kc = {"src": ColumnDataSource({"y": []}), "ticker": tk,
              "axis": LinearAxis(ticker=tk), "range": Range1d(0, 1),
              "texts": [[texts, 0.5]], "mid": 12.0, "vert": True,
              "inset": float(dr._DASH_KEY_AXIS_INSET)}
        dr._dash_js_on_models("dash_cvar_keycell_update", kc, 0.0, 10.0,
                              [5.0], ["#ff0000"], [0.0, 10.0],
                              {0.0: "0", 10.0: "10"})
        assert texts.data["x"] is x
        rng = kc["range"]
        assert texts.data["y"] == [rng.start + 0.5 * (rng.end - rng.start)]
        assert isinstance(texts.data["y"], list)

    def test_the_page_relevels_the_build_s_models(self):
        # the page's own discrete relevel on the build's models: the mapper
        # keeps the levels the rows hold, the legend their items (the same
        # objects), each swatch its colour, the figure only their swatches
        from bokeh.models import (CategoricalColorMapper, ColumnDataSource,
                                  Legend, LegendItem)
        from bokeh.plotting import figure
        fig = figure()
        src = ColumnDataSource({"c": ["a", "c", "a"], "y": [1.0, 2.0, 3.0]})
        r = fig.scatter("y", "y", source=src)
        sw = [fig.scatter([0.0], [0.0], fill_color="#999999",
                          line_color="#999999") for _ in range(3)]
        items = [LegendItem(label=k, renderers=[w]) for k, w in
                 zip("abc", sw)]
        lg = Legend(items=list(items))
        m = CategoricalColorMapper(factors=["a", "b", "c"],
                                   palette=["#aaaaaa", "#bbbbbb", "#cccccc"])
        plan = {"renderer": r, "field": "c", "kind": "levels",
                "levels": ["a", "b", "c"], "mapper": m,
                "pals": {"2": ["#111111", "#222222"],
                         "3": ["#111111", "#222222", "#333333"]},
                "keys": [{"items": items, "legend": lg, "fig": fig,
                          "anchor": r, "miss": None}]}
        dr._dash_js_on_models("dash_cvar_relevel", [plan], False)
        assert list(m.factors) == ["a", "c"]
        assert list(m.palette) == ["#111111", "#222222"]
        assert lg.items == [items[0], items[2]]
        assert sw[2].glyph.fill_color == "#222222"
        assert sw[1] not in fig.renderers and sw[0] in fig.renderers
        assert fig.renderers.index(sw[0]) == fig.renderers.index(r) + 1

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

    def test_the_scripts_rows_come_back_as_one_block(self):
        # BUGS.md "A page function's rows came back one number at a time":
        # qfit's design, 100,000 rows of three numbers, crossed as 400,000
        # JSON values decoded one by one (0.2 s), where Python's matrices
        # go to the page as one block of doubles.  Eight or more numeric
        # rows of one length now come back as one block ($r), in the types
        # a row at a time gave: lists of floats, and under arrays="numpy"
        # a numpy array for each row of eight or more.
        st = dr._dash_js_engine()
        st["ctx"].eval(
            "LIB.__dash_test_rows = function (n, c, odd) { const o = [];"
            " for (let i = 0; i < n; i++) { const r = [];"
            "  for (let j = 0; j < c; j++) r.push(i * 10 + j + 0.5);"
            "  o.push(r); }"
            " if (n > 3) { o[1][0] = NaN; o[2][0] = -0; o[3][0] = Infinity; }"
            " if (odd === 1) o[5].push(1); if (odd === 2) o[5][0] = 'x';"
            " return o; }; 0")
        try:
            def run(*args):
                return dr._dash_js_run("dashjs_call", "__dash_test_rows",
                                       list(args))
            want = [[i * 10 + j + 0.5 for j in range(3)] for i in range(9)]
            want[1][0], want[2][0], want[3][0] = math.nan, -0.0, math.inf
            assert '"$r"' in run(9.0, 3.0, 0.0)
            got = dr._dash_js("__dash_test_rows", 9.0, 3.0, 0.0)
            assert _same(got, want) and got[2][0].hex() == (-0.0).hex()
            assert all(type(r) is list for r in got)
            wide = dr._dash_js("__dash_test_rows", 9.0, 8.0, 0.0,
                               arrays="numpy")
            assert all(isinstance(r, np.ndarray) and r.shape == (8,)
                       for r in wide)
            assert wide[4].tolist() == [40.5 + j for j in range(8)]
            narrow = dr._dash_js("__dash_test_rows", 9.0, 3.0, 0.0,
                                 arrays="numpy")
            assert _same(narrow, want)
            assert all(type(r) is list for r in narrow)
            # fewer than eight rows, rows of two lengths, a row with a
            # text: a row at a time, as before
            for args in ((3.0, 3.0, 0.0), (9.0, 3.0, 1.0), (9.0, 3.0, 2.0)):
                assert '"$r"' not in run(*args)
            odd = dr._dash_js("__dash_test_rows", 9.0, 3.0, 2.0)
            assert odd[5][0] == "x" and odd[6] == [60.5, 61.5, 62.5]
        finally:
            st["ctx"].eval("delete LIB.__dash_test_rows; 0")

    def test_a_large_result_comes_back_as_binary(self):
        # BUGS.md "A large result crossed back as base64 text": dot's rows,
        # 2,000,000 values a column, came back as 64 MB of base64 in JSON
        # that Python parsed and decoded (0.5 s of a 100,000-row build).
        # An array of 4,096 numbers or more now comes back as the engine's
        # own buffer, copied out after the call ($B; rows as one block,
        # $R): the same doubles, in the same types, and the engine keeps
        # none of them after.
        st = dr._dash_js_engine()
        st["ctx"].eval(
            "LIB.__dash_test_big = function (n, c) {"
            " const a = Array.from({length: n}, (_, i) => i / 7);"
            " a[1] = NaN; a[2] = -0; a[3] = -Infinity;"
            " const rows = [];"
            " for (let i = 0; i < n; i++) rows.push([i, i / 3, -i].slice(0, c));"
            " return {a: a, t: Float64Array.from(a), rows: rows, small: [1, 2]};"
            " }; 0")
        try:
            want = [i / 7 for i in range(5000)]
            want[1], want[2], want[3] = math.nan, -0.0, -math.inf
            text = dr._dash_js_run("dashjs_call", "__dash_test_big",
                                   [5000.0, 3.0])
            assert '"$B"' in text and '"$R"' in text and '"$b"' not in text
            got = dr._dash_js("__dash_test_big", 5000.0, 3.0)
            assert _same(got["a"], want) and _same(got["t"], want)
            assert _same(got["small"], [1.0, 2.0])
            assert got["rows"][7] == [7.0, 7 / 3, -7.0]
            assert all(type(r) is list for r in got["rows"])
            num = dr._dash_js("__dash_test_big", 5000.0, 3.0, arrays="numpy")
            assert isinstance(num["a"], np.ndarray)
            assert num["a"].tobytes() == np.array(want).tobytes()
            assert num["a"].flags.writeable
            assert all(type(r) is list for r in num["rows"])
            assert st["call"]("DASHJS_BIG.length") == 0
            # under 4,096 numbers: base64 text as before
            small = dr._dash_js_run("dashjs_call", "__dash_test_big",
                                    [100.0, 3.0])
            assert '"$B"' not in small and '"$R"' not in small
        finally:
            st["ctx"].eval("delete LIB.__dash_test_big; 0")

    def test_a_large_argument_crosses_in_the_engine_s_buffer(self, ident):
        # A column of 100,000 doubles took 5 ms to cross as base64 text in
        # the call's line, ten builds' worth of axis, row and grid rules on
        # a large layer.  An array of 4,096 numbers or more now crosses in
        # one buffer of the engine's that Python writes the doubles into
        # ($X; a block of rows $Y): the same values, and the engine lets
        # the buffer go once the call has read them.
        a = np.random.default_rng(4).normal(size=5000)
        a[[1, 2, 3]] = [np.nan, -0.0, -np.inf]
        m = np.arange(6000.0).reshape(2000, 3) / 7
        ins = dr._DashJsIn()
        assert dr._dash_js_enc([a, m, a[:10]], None, ins) == [
            {"$X": [0, 5000]}, {"$Y": [5000, 2000, 3]},
            {"$b": dr._dash_js_enc(a[:10])["$b"]}]
        assert ins.n == 11000
        got = dr._dash_js(ident, {"a": a, "m": m, "n": [a, 2.0]},
                          arrays="numpy")
        assert got["a"].tobytes() == a.tobytes()
        assert got["n"][0].tobytes() == a.tobytes() and got["n"][1] == 2.0
        assert np.array(got["m"]).tobytes() == m.tobytes()
        assert dr._dash_js_engine()["call"]("DASHJS_IN === null") is True
        # a stand-in's columns cross the same way
        st = dr.DashStandIn(x=a)
        out, after = dr._dash_js_after(ident, st, arrays="numpy")
        assert out is st and st["x"].tobytes() == a.tobytes()

    def test_numbers_with_nulls_come_back_as_a_list(self):
        # A column the page fills with nulls where a row has no value came
        # back one tagged value at a time, a Python call for each (80 ms
        # of a 122 ms call on 100,000 rows).  It now comes back as its
        # doubles and the nulls' places ($z): the same list, None at each
        # null, NaN, minus zero and infinity kept.
        st = dr._dash_js_engine()
        st["ctx"].eval(
            "LIB.__dash_test_holes = function (n) {"
            " const a = Array.from({length: n}, (_, i) => i / 7);"
            " a[1] = NaN; a[2] = -0; a[3] = Infinity; a[4] = null;"
            " a[n - 1] = null; return [a, [null, null, null, null, null,"
            " null, null, null], [1, null, 'x', 2, 3, 4, 5, 6, 7]];"
            " }; 0")
        try:
            for n in (10, 5000):
                want = [i / 7 for i in range(n)]
                want[1], want[2], want[3] = math.nan, -0.0, math.inf
                want[4] = want[n - 1] = None
                text = dr._dash_js_run("dashjs_call", "__dash_test_holes",
                                       [float(n)])
                assert '"$z"' in text
                for arrays in ("list", "numpy"):
                    got = dr._dash_js("__dash_test_holes", float(n),
                                      arrays=arrays)
                    assert type(got[0]) is list and _same(got[0], want)
                    assert got[1] == [None] * 8
                    assert got[2] == [1.0, None, "x", 2.0, 3.0, 4.0, 5.0,
                                      6.0, 7.0]
        finally:
            st["ctx"].eval("delete LIB.__dash_test_holes; 0")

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

    def test_a_call_with_a_column_is_not_remembered(self, counted):
        col = [3.0, 1.0, 2.0, 5.0, 4.0]
        assert dr._dash_js_memo("dash_r_sorted", col) == sorted(col)
        dr._dash_js_memo("dash_r_sorted", col)
        dr._dash_js_memo("dash_r_sorted", [[3.0, 1.0]])
        dr._dash_js_memo("dash_r_sorted", [[3.0, 1.0]])
        assert len(counted) == 4

    def test_a_short_list_of_small_values_is_remembered(self, counted):
        """Flipped (ARCH-4 task 8): a pair of margins went as a list and so
        crossed every time, 40 times in the guard build."""
        a = dr._dash_js_memo("dash_axis_margin_pair", [0.1, 0.2])
        b = dr._dash_js_memo("dash_axis_margin_pair", (0.1, 0.2))
        c = dr._dash_js_memo("dash_axis_margin_pair", [0.1, 0.2])
        assert a == b == c and counted == ["dash_axis_margin_pair"] * 2
        # an int and its float, a list and its number, are other calls
        dr._dash_js_memo("dash_r_sorted", [1, 2.0])
        dr._dash_js_memo("dash_r_sorted", [1.0, 2.0])
        assert len(counted) == 4

    def test_a_caller_changing_the_result_changes_nothing_kept(self, ident, counted):
        first = dr._dash_js_memo(ident, "abc")
        assert first == "abc"
        out = dr._dash_js_memo("dash_fmt_parse", "%9.2f")
        out["mutated"] = True
        assert "mutated" not in dr._dash_js_memo("dash_fmt_parse", "%9.2f")

    def test_a_remembered_large_result_is_read_afresh(self, counted):
        # the memo keeps the text and the arrays it names; each use gets
        # its own copy, so a caller that changes one changes nothing kept
        st = dr._dash_js_engine()
        st["ctx"].eval(
            "LIB.__dash_test_grid = function (n) {"
            " return Array.from({length: n}, (_, i) => i * 0.5); }; 0")
        try:
            first = dr._dash_js_memo("__dash_test_grid", 6000.0)
            first[0] = 99.0
            again = dr._dash_js_memo("__dash_test_grid", 6000.0)
            assert again[:3] == [0.0, 0.5, 1.0] and len(again) == 6000
        finally:
            st["ctx"].eval("delete LIB.__dash_test_grid; 0")

    def test_a_full_memo_starts_afresh(self, counted, monkeypatch):
        monkeypatch.setattr(dr, "_DASH_JS_MEMO_MAX", 2)
        for f in ("%9.0g", "%9.1f", "%9.2f"):
            dr._dash_js_memo("dash_fmt_kind", f)
        assert len(dr._DASH_JS["memo"]) == 1


class TestTheEngineIsShared:
    """The served app computes a move on a worker thread while its loop
    may build a session: the engine starts once and its calls are made
    one at a time (_DASH_JS_LOCK)."""

    def test_two_threads_share_one_engine(self):
        import threading
        dr._dash_js_close()
        made, errors = [], []

        def work(k):
            try:
                st = dr._dash_js_engine()
                made.append(id(st["ctx"]))
                for i in range(200):
                    got = dr._dash_js("dash_fmt_text", float(k * 1000 + i),
                                      "%9.0g")
                    if got != str(k * 1000 + i):
                        errors.append((k, i, got))
            except Exception as e:  # noqa: BLE001
                errors.append(repr(e))

        threads = [threading.Thread(target=work, args=(k,)) for k in (1, 2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert errors == [] and len(set(made)) == 1


class TestTheEngineInAProcess:

    def test_one_engine_a_process(self):
        a = dr._dash_js_engine()["ctx"]
        dr._dash_js("dash_fmt_kind", "%9.0g")
        assert dr._dash_js_engine()["ctx"] is a

    def test_a_call_too_large_for_the_engine_is_a_dash_error(self):
        # BUGS.md "A page rule too large for the engine ended the whole
        # process": the call stops at the engine's limit with a dash error
        # and the next call has a new engine
        old = dr._dash_js_engine()["ctx"]
        old.set_hard_memory_limit(64 * 2 ** 20)
        with pytest.raises(dr.DashJsError, match="more memory than the "
                                                 "engine allows"):
            dr._dash_js("dash_dot_positions", 0.0, 1.0,
                        np.zeros(3_000_000), True, 75.0, None)
        assert dr._DASH_JS["ctx"] is None
        assert dr._dash_js("dash_fmt_kind", "%9.0g") == "g"
        assert dr._DASH_JS["ctx"] is not old

    def test_a_new_run_of_the_file_reuses_the_engine(self, tmp_path):
        # BUGS.md "Every dash command in Stata started the page's engine
        # afresh": Stata runs each build in a new __main__ (dash.ado's
        # _dash_run_renderer), and an engine kept in each run's namespace
        # was started again, 0.23 s, for every dash command.  It is kept on
        # the interpreter by the file's path, size and modification time:
        # another run of the same file reuses it; another file has its own.
        import runpy
        import shutil
        dr._dash_js("dash_wmean", [1.0], [1.0])
        ctx = dr._DASH_JS["ctx"]
        again = runpy.run_path(dr.__file__, run_name="_dash_second_run")
        assert again["_DASH_JS"] is dr._DASH_JS
        assert again["_DASH_JS_LOCK"] is dr._DASH_JS_LOCK
        assert again["_dash_js"]("dash_wmean", [2.0], [1.0]) == 2.0
        assert dr._DASH_JS["ctx"] is ctx
        other = _copy_renderer(tmp_path)
        own = runpy.run_path(other, run_name="_dash_other_file")
        assert own["_DASH_JS"] is not dr._DASH_JS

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
