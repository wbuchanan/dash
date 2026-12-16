"""The page-script function record's own functions (scripts/arch/jsvec.py,
jsdrive.py, extra_moves.py and inputs.append_moves; ARCH-4 task 1).

The record is what shows a replaced script function returns what the
hand-written one did, so its reader of JavaScript text, its recorder and its
comparison are pinned here on small inputs.
"""
import json
import os
import subprocess
import sys
import types

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, ".."))
sys.path.insert(0, _REPO)
sys.path.insert(0, _HERE)

from js_runner import requires_node  # noqa: E402
from scripts.arch import extra_moves, inputs, jsdrive, jsvec  # noqa: E402

SMALL = """
// a table
var DASH_T = [1, 2, 3];
const lower = 5;
function dash_add(a, b) {
    // adds } "
    return a + b + DASH_T[0];
}
function dash_twice(v) { return v.map((x) => dash_add(x, x)); }
function dash_push(xs, v) { xs.push(v); return xs.length; }
try {
    const state = cb_obj.value;
    if (state) { dash_never(); }
    function dash_scaled(v) { return v * state; }
    function dash_add(a, b) { return a - b; }
    function dash_outer(v) {
        function dash_inner(w) { return w + 1; }
        return dash_inner(v) / 2;
    }
} catch (e) { throw e; }
"""


def _fake(**blocks):
    """A stand-in for dash_render: a module holding script constants."""
    return types.SimpleNamespace(**blocks)


class TestSkip:

    @pytest.mark.parametrize("src,end", [
        ('"a\\"}b" x', 7), ("'{' x", 3), ("`a${ {b: `}`} }c` x", 17),
        ("// }\nx", 4), ("/* } */ x", 7), ("x", 0), ("{", 0)])
    def test_the_end_of_what_starts_here(self, src, end):
        assert jsvec.skip(src, 0) == end

    def test_a_regular_expression_after_an_operator(self):
        src = "x = /[/}]\\//g;"
        assert jsvec.skip(src, 4) == src.index("g")

    def test_a_division_is_not_one(self):
        src = "a / b / c"
        assert jsvec.skip(src, 2) == 2

    def test_a_comment_that_ends_the_text(self):
        assert jsvec.skip("// end", 0) == 6


class TestMatch:

    def test_the_closing_bracket(self):
        src = "f({a: [1, '}'], b: /\\)/}) + 1"
        assert src[jsvec.match(src, 1) - 1] == ")"
        assert jsvec.match(src, 1) == src.index(" +")

    def test_brackets_in_comments_do_not_count(self):
        src = "{ // }\n x }"
        assert jsvec.match(src, 0) == len(src)


def test_bare_drops_the_comments_in_front():
    assert jsvec.bare("\n // a\n /* b */\n  var x;") == "var x;"
    assert jsvec.bare("x") == "x"


class TestTopLevel:

    def test_each_statement_once(self):
        got = [jsvec.bare(c).split("(")[0].split("=")[0].split("\n")[0].strip()
               for c in jsvec.top_level(SMALL)]
        assert got == ["var DASH_T", "const lower", "function dash_add",
                       "function dash_twice", "function dash_push", "try {"]

    def test_a_block_statement_ends_at_its_brace(self):
        got = jsvec.top_level("if (a) { b(); } else { c(); }\n"
                              "for (;;) { d(); }\nfunction dash_f() {}\n"
                              "do { e(); } while (x);\nconst o = {k: 1};")
        assert [g.split()[0] for g in got] == ["if", "for", "function", "do",
                                               "const"]

    def test_a_try_keeps_its_catch(self):
        got = jsvec.top_level("try { a(); } catch (e) { b(); } finally { c(); }\nd();")
        assert len(got) == 2 and got[0].endswith("c(); }")


class TestFunctionsOfABlock:

    def test_function_text_is_the_whole_declaration(self):
        m = jsvec._HEADER.search(SMALL)
        text = jsvec.function_text(SMALL, m)
        assert text.startswith("function dash_add(a, b) {")
        assert text.endswith("DASH_T[0];\n}")

    def test_declared_finds_nested_ones_and_each_text(self):
        got = jsvec.declared(SMALL)
        assert sorted(got) == ["dash_add", "dash_inner", "dash_outer",
                               "dash_push", "dash_scaled", "dash_twice"]
        assert len(got["dash_add"]) == 2

    def test_a_name_with_two_texts_is_shared(self):
        assert jsvec.shared_names({"_A_JS": SMALL}) == {"dash_add"}
        assert jsvec.shared_names({"_A_JS": "function dash_a() {}",
                                   "_B_JS": "function dash_a() {}"}) == set()

    def test_key_of(self):
        assert jsvec.key_of("dash_x", "t", set()) == "dash_x"
        k = jsvec.key_of("dash_x", "t", {"dash_x"})
        assert k.startswith("dash_x#") and len(k) == len("dash_x#") + 8
        assert k != jsvec.key_of("dash_x", "u", {"dash_x"})

    def test_blocks_leaves_out_a_block_held_by_another(self):
        dr = _fake(_PART_JS="function dash_a() {}",
                   _WHOLE_JS="function dash_a() {}\nfunction dash_b() {}",
                   _OTHER_JS="function dash_c() {}", _NOT_JS="var x = 1;",
                   OTHER="function dash_d() {}")
        assert sorted(jsvec.blocks(dr)) == ["_OTHER_JS", "_WHOLE_JS"]

    def test_is_table(self):
        assert jsvec._is_table("// c\nvar DASH_T = [1];")
        assert jsvec._is_table("const _DASH_RE = /^a$/;")
        assert not jsvec._is_table("const lower = 5;")
        assert not jsvec._is_table("const DASH_X = cb_obj.value;")
        assert not jsvec._is_table("dash_never();")

    def test_all_functions_names_each_declaration_and_its_blocks(self):
        got = jsvec.all_functions(_fake(_A_JS=SMALL))
        assert len(got) == 7
        assert got["dash_twice"] == {"blocks": ["_A_JS"]}
        assert len([k for k in got if k.startswith("dash_add#")]) == 2


@requires_node
class TestTheLibrary:

    def test_it_holds_what_can_be_called_alone(self):
        lib, index = jsvec.library(_fake(_A_JS=SMALL))
        assert index["dash_twice"] == ["v"] and index["dash_push"] == ["xs", "v"]
        assert "dash_inner" not in index and "dash_outer" in index
        assert "cb_obj" not in lib and "lower" not in lib

    def test_a_block_s_function_shadows_the_one_outside_it(self):
        dr = _fake(_A_JS=SMALL)
        outer, inner = sorted(k for k in jsvec.all_functions(dr)
                              if k.startswith("dash_add#"))
        got = jsvec.replay(dr, {outer: ["[5, 2]"], inner: ["[5, 2]"],
                                "dash_twice": ["[[1, 2]]"]})
        assert sorted([got[outer][0][0], got[inner][0][0]]) == ["3", "8"]
        assert got["dash_twice"] == [["[3,5]"]]

    def test_replay_reports_changed_arguments_errors_and_absences(self):
        dr = _fake(_A_JS=SMALL)
        got = jsvec.replay(dr, {"dash_push": ["[[1], 2]"],
                                "dash_scaled": ["[2]"], "dash_gone": ["[]"]})
        assert got["dash_push"] == [["2", "[[1,2],2]"]]
        assert "error" in got["dash_scaled"][0]
        assert got["dash_gone"] == [{"missing": 1}]

    def test_values_json_cannot_hold_go_through(self):
        dr = _fake(_A_JS="function dash_id(v) { return v; }")
        text = json.dumps([[{"$n": "NaN"}, {"$n": "-0"}, {"$n": "-Infinity"},
                            {"$u": 1}, {"$t": ["Float64Array", [1.5]]},
                            {"$o": [["b", 1], ["__proto__", 2]]}, None, "s"]],
                          separators=(",", ":"))
        assert jsvec.replay(dr, {"dash_id": [text]})["dash_id"] == [[text[1:-1]]]


@requires_node
class TestTheRecorder:

    def _run(self, tmp_path, body):
        out = str(tmp_path / "vec.json")
        # the calls go inside the block, where its functions are in scope
        text = SMALL.replace("cb_obj.value", "3").replace(
            "} catch (e)", body + "\n} catch (e)")
        code = jsvec.instrument(text, {"dash_add"}, out, cap=3)
        path = str(tmp_path / "run.cjs")
        with open(path, "w", encoding="utf-8") as fh:
            # strict, as the page runs it: a block's function stays in it
            fh.write('"use strict";\n' + code.replace("dash_never();", ""))
        subprocess.run([jsvec.node(), path], check=True)
        with open(out, encoding="utf-8") as fh:
            return json.load(fh)

    def test_calls_made_inside_the_script_are_written_down(self, tmp_path):
        got = self._run(tmp_path, "dash_twice([1, 2]); dash_push([1], 2);"
                                  "dash_outer(3);")
        assert got["dash_twice"] == {"calls": 1, "v": {"[[1,2]]": ["[3,5]"]}}
        assert got["dash_push"]["v"] == {"[[1],2]": ["2", "[[1,2],2]"]}
        assert got["dash_inner"]["v"] == {"[3]": ["4"]}
        outer = [k for k in got if k.startswith("dash_add#")]
        assert len(outer) == 1 and got[outer[0]]["calls"] == 2

    def test_a_call_with_a_function_or_a_model_is_counted_not_kept(self, tmp_path):
        got = self._run(tmp_path, "dash_twice({map: (f) => [f(1)]});"
                                  "dash_push([() => 1], 2);")
        assert got["dash_twice"] == {"calls": 1, "v": {}}
        assert got["dash_push"] == {"calls": 1, "v": {}}

    def test_no_more_than_the_cap_is_kept(self, tmp_path):
        got = self._run(tmp_path, "for (let i = 0; i < 9; i++) dash_scaled(i);"
                                  "dash_scaled(0);")
        assert got["dash_scaled"]["calls"] == 10
        assert sorted(got["dash_scaled"]["v"]) == ["[0]", "[1]", "[2]"]

    def test_drive_records_what_a_hand_written_call_reaches(self):
        dr = _fake(_A_JS=SMALL)
        vecs, calls = jsvec.drive(dr, [("dash_twice", [[1, 2]]),
                                       ("dash_scaled", [2]),
                                       ("dash_gone", [])])
        assert vecs["dash_twice"] == {"[[1,2]]": ["[3,5]"]}
        assert calls["dash_twice"] == 1
        assert [calls[k] for k in calls if k.startswith("dash_add#")] == [2]
        assert vecs.get("dash_scaled", {}) == {}


class TestChoose:

    def test_the_choice_does_not_depend_on_order(self):
        calls = {"[%d]" % i: ["0"] for i in range(30)}
        again = dict(reversed(list(calls.items())))
        assert jsvec.choose(calls, 5) == jsvec.choose(again, 5)
        assert len(jsvec.choose(calls, 5)) == 5
        assert jsvec.choose({}, 5) == []


@requires_node
class TestBuildAndCompare:

    def _doc(self):
        dr = _fake(_A_JS=SMALL)
        outer = [k for k in jsvec.all_functions(dr) if k.startswith("dash_add#")]
        captured = {"dash_twice": {"[[1,2]]": ["[3,5]"]},
                    "dash_push": {"[[1],2]": ["2", "[[1,2],2]"]},
                    "dash_scaled": {"[2]": ["6"]},
                    "dash_inner": {"[3]": ["4"]}}
        calls = {"dash_twice": 1, "dash_push": 1, "dash_scaled": 1,
                 "dash_inner": 1, "dash_outer": 4}
        return dr, jsvec.build(dr, captured, calls=calls), outer

    def test_each_function_gets_its_kind(self):
        _, doc, outer = self._doc()
        f = doc["functions"]
        assert f["dash_twice"]["kind"] == "vectors"
        assert f["dash_twice"]["vectors"] == [{"args": [[1, 2]], "ret": [3, 5]}]
        assert f["dash_push"]["vectors"][0]["after"] == [[1, 2], 2]
        assert f["dash_scaled"]["kind"] == "state"
        assert f["dash_outer"]["kind"] == "models"
        assert f["dash_inner"]["kind"] == "nested"
        assert {f[k]["kind"] for k in outer} == {"uncalled"}
        assert f["dash_twice"]["params"] == ["v"]

    def test_hand_written_inputs_are_kept_with_today_s_result(self):
        dr = _fake(_A_JS=SMALL)
        doc = jsvec.build(dr, {}, extra={"dash_twice": ["[[4]]"]})
        assert doc["functions"]["dash_twice"]["vectors"] == [
            {"args": [[4]], "ret": [9], "hand": True}]

    def test_the_tree_that_made_the_record_matches_it(self):
        dr, doc, _ = self._doc()
        assert jsvec.vectors_of(doc) == {"dash_twice": ["[[1, 2]]"],
                                         "dash_push": ["[[1], 2]"]}
        assert jsvec.compare(doc, dr) == []
        # Another engine's last digits are the recorded result; a
        # different number, kind or length is not.
        assert jsvec.same({"a": [0.1 + 0.2, None, True]},
                          {"a": [0.3, None, True]})
        for other in ([0.3001], [0.3, 1], ["0.3"], [True]):
            assert not jsvec.same([0.3], other)
        assert not jsvec.same([1], [True])

    def test_a_changed_function_is_named(self):
        dr, doc, _ = self._doc()
        changed = _fake(_A_JS=SMALL.replace("dash_add(x, x)", "dash_add(x, 1)"))
        diff = jsvec.compare(doc, changed)
        assert len(diff) == 1 and diff[0].startswith("dash_twice(")
        assert "recorded [3, 5]" in diff[0] and "now [3, 4]" in diff[0]

    def test_an_added_and_a_removed_function_are_named(self):
        dr, doc, _ = self._doc()
        changed = _fake(_A_JS=SMALL.replace("function dash_push", "function dash_put"))
        diff = jsvec.compare(doc, changed)
        assert 'dash_push: {"missing": 1}' in diff
        assert "dash_push: recorded, no longer in the script" in diff
        assert "dash_put: in the script, not recorded" in diff

    def test_merge_adds_new_functions_and_keeps_held_records(self):
        _, doc, _ = self._doc()
        new = {"functions": dict(doc["functions"],
                                 dash_new={"kind": "vectors", "vectors": []},
                                 dash_twice={"kind": "state"})}
        del new["functions"]["dash_push"]
        got = jsvec.merge(doc, new, [
            "dash_new: in the script, not recorded",
            "dash_push: recorded, no longer in the script"])["functions"]
        assert got["dash_twice"] == doc["functions"]["dash_twice"]
        assert "dash_new" in got and "dash_push" not in got

    def test_merge_gives_vectors_to_a_function_held_without_any(self):
        _, doc, _ = self._doc()
        held = {"functions": dict(doc["functions"], dash_twice={"kind": "uncalled"})}
        got = jsvec.merge(held, doc, [])["functions"]
        assert got["dash_twice"] == doc["functions"]["dash_twice"]

    def test_merge_reads_a_removed_function_s_misses_as_its_removal(self):
        _, doc, _ = self._doc()
        new = {"functions": {k: f for k, f in doc["functions"].items()
                             if k != "dash_push"}}
        got = jsvec.merge(doc, new, [
            'dash_push: {"missing": 1}',
            "dash_push: recorded, no longer in the script"])
        assert "dash_push" not in got["functions"]
        with pytest.raises(ValueError):
            jsvec.merge(doc, new, ['dash_twice: {"missing": 1}'])

    def test_carry_keeps_held_vectors_under_a_changed_key(self):
        """A name with two texts is keyed by its text; one text edited
        without changing what it returns keeps its vectors."""
        dr, doc, outer = self._doc()
        text = SMALL.replace("return a + b + DASH_T[0];",
                             "return DASH_T[0] + (a + b);")
        changed = _fake(_A_JS=text)
        was = next(k for k in outer
                   if k not in jsvec.all_functions(changed))
        held = {"functions": dict(doc["functions"])}
        held["functions"][was] = dict(held["functions"][was], kind="vectors",
                                      vectors=[{"args": [5, 2], "ret": 8}])
        fresh = jsvec.build(changed, {})
        got, moved = jsvec.carry(held, fresh, changed)
        assert len(moved) == 1 and moved[0][0] == was
        assert got["functions"][moved[0][1]]["vectors"] == [
            {"args": [5, 2], "ret": 8}]

    def test_carry_drops_vectors_the_new_text_does_not_give(self):
        dr, doc, outer = self._doc()
        changed = _fake(_A_JS=SMALL.replace("return a + b + DASH_T[0];",
                                            "return a + b;"))
        was = next(k for k in outer
                   if k not in jsvec.all_functions(changed))
        held = {"functions": dict(doc["functions"])}
        held["functions"][was] = dict(held["functions"][was], kind="vectors",
                                      vectors=[{"args": [5, 2], "ret": 8}])
        got, moved = jsvec.carry(held, jsvec.build(changed, {}), changed)
        assert moved == []

    def test_merge_is_refused_while_a_held_record_does_not_replay(self):
        _, doc, _ = self._doc()
        with pytest.raises(ValueError):
            jsvec.merge(doc, doc, ["dash_twice([[1, 2]]): recorded [3, 5], now [3, 4]"])

    def test_write_then_read(self, tmp_path):
        _, doc, _ = self._doc()
        path = str(tmp_path / "v.json")
        jsvec.write(doc, path)
        assert jsvec.read(path) == doc


def test_node_names_an_interpreter(monkeypatch):
    monkeypatch.setenv("DASH_NODE", "/somewhere/node")
    assert jsvec.node() == "/somewhere/node"


class TestTheBaseline:

    @pytest.fixture(scope="class")
    def doc(self):
        return jsvec.read()

    def test_every_script_function_is_in_it(self, doc):
        import dash_render as dr
        assert set(doc["functions"]) == set(jsvec.all_functions(dr))
        assert all(f["kind"] != "nested" for f in doc["functions"].values())

    def test_what_it_holds(self, doc):
        kinds = [f["kind"] for f in doc["functions"].values()]
        assert {k: kinds.count(k) for k in set(kinds)} == {
            "vectors": 329, "models": 45, "state": 4, "uncalled": 68}
        assert sum(len(f.get("vectors", ())) for f in doc["functions"].values()) == 2145

    def test_no_function_holds_more_than_the_fixed_few(self, doc):
        for key, f in doc["functions"].items():
            assert len(f.get("vectors", ())) <= jsvec.KEEP, key

    def test_show_and_check_run(self, doc, capsys):
        assert jsvec.main(["show"]) == 0
        assert "vectors   329" in capsys.readouterr().out

    @requires_node
    def test_check_is_green_on_this_tree(self, capsys):
        assert jsvec.main(["check"]) == 0
        assert "jsvec: identical" in capsys.readouterr().out

    @requires_node
    def test_one_move_entry_s_run_is_captured(self):
        entry = next(e for e in inputs.load() if e["id"].startswith(
            "move/arch4 weights: histogram [fw=rep], range"))
        vecs, calls = jsvec.capture(_REPO, [entry], jobs=1)
        assert calls["dash_mask_for"] >= 1
        assert vecs and all(isinstance(v, dict) for v in vecs.values())


class TestTheDriverCalls:

    def test_each_call_names_a_script_function(self):
        funcs = jsvec.read()["functions"]
        calls = jsdrive.calls()
        assert len(calls) > 800
        assert {k for k, _ in calls} <= set(funcs)
        assert all(isinstance(a, list) for _, a in calls)

    def test_the_list_is_fixed(self):
        assert jsdrive.calls() == jsdrive.calls()

    def test_obj_keeps_its_keys_in_order(self):
        assert jsdrive.obj(b=1, a=None) == {"$o": [["b", 1], ["a", None]]}


class TestAppendMoves:

    def _parity(self, tmp_path):
        def _write(spec):
            sp, dp = str(tmp_path / "s.json"), str(tmp_path / "d.json")
            with open(sp, "w", encoding="utf-8") as fh:
                json.dump(spec, fh)
            with open(dp, "w", encoding="utf-8") as fh:
                fh.write('{"x": [1]}')
            return None, sp, dp
        return types.SimpleNamespace(_write=_write)

    def test_new_entries_are_added_once(self, tmp_path):
        fix = tmp_path / "fix"
        (fix / "data").mkdir(parents=True)
        (fix / "inputs.json").write_text('{"entries": []}')
        cases = [("a", {"graphs": []}, ("Select", "Foreign")),
                 ("b", {"graphs": [1]}, ("Slider", 4500.0))]
        p = self._parity(tmp_path)
        assert inputs.append_moves(p, cases, fix=str(fix)) == ["move/a", "move/b"]
        assert inputs.append_moves(p, cases, fix=str(fix)) == []
        got = inputs.load(str(fix / "inputs.json"))
        assert [e["id"] for e in got] == ["move/a", "move/b"]
        assert got[1] == {"id": "move/b", "group": "move", "js": True,
                          "spec": {"graphs": [1]}, "data": got[0]["data"],
                          "move": ["Slider", 4500.0]}
        assert os.path.exists(str(fix / "data" / (got[0]["data"] + ".json")))

    def test_a_spec_naming_an_outside_directory_is_refused(self, tmp_path):
        fix = tmp_path / "fix"
        (fix / "data").mkdir(parents=True)
        (fix / "inputs.json").write_text('{"entries": []}')
        outside = tmp_path / "elsewhere"
        outside.mkdir()
        with pytest.raises(ValueError):
            inputs.append_moves(self._parity(tmp_path),
                                [("a", {"dir": str(outside)}, ("Select", "x"))],
                                fix=str(fix), repo=str(tmp_path / "repo"))


class TestTheWeightedMoves:

    def test_the_frozen_inputs_hold_them(self):
        ids = [e["id"] for e in inputs.load()
               if e["id"].startswith("move/arch4 weights: ")]
        assert len(ids) == 13
        both = {}
        for path in ("model-bokeh3.8.json", "model-bokeh3.9.json"):
            with open(os.path.join(inputs.FIX, path), encoding="utf-8") as fh:
                both[path] = json.load(fh)["records"]
        for i in ids:
            for records in both.values():
                assert set(records[i]) == {"saved", "served", "saved_after",
                                           "served_after"}
                assert all("error" not in v for v in records[i].values())

    def test_every_case_carries_a_weight_or_is_a_fit(self):
        import test_mode_parity
        cases = extra_moves.cases(test_mode_parity)
        assert len(cases) == 13 and len({c[0] for c in cases}) == 13
        for name, spec, move in cases:
            assert name.startswith("arch4 weights: ")
            assert spec["build_options"]["filter"]
            assert move[0] in ("Select", "RangeSlider", "Slider")
        weighted = [c for c in cases if "weight" in json.dumps(c[1])]
        assert len(weighted) >= 12

    def test_the_first_case_sits_on_the_bar_count_s_edge(self):
        """Seeded change 7 turns round(sum) into floor(sum) + 1: 24 becomes
        25, and trunc(sqrt()) goes from 4 to 5."""
        import mode_parity_helpers as p
        df = p._DF
        kept = df[(df.price >= 4099) & (df.price <= 5788)]
        assert kept.rep.sum() == 24
