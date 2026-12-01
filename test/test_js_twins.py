"""The single twin test (ARCH-4, TR-4.1): the Python copy of every rule the
saved page's script recomputes, called on the arguments recorded for the
script's copy (scripts/arch/baseline/jsvec.json), gives the recorded result.

The registry is test/js_twins.py.  The script's own side of the record (its
functions replayed under node against the same file) is the arch-check-fast
target and TestTheScriptStillGivesItsRecord below.
"""
import ast
import json
import math
import os
import sys

import numpy as np
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, ".."))
sys.path.insert(0, _REPO)
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import js_twins as T  # noqa: E402
from js_runner import requires_node  # noqa: E402
from scripts.arch import jsvec  # noqa: E402

with open(jsvec.BASELINE, encoding="utf-8") as _fh:
    RECORD = json.load(_fh)["functions"]

_CASES = [(key, i) for key, e in sorted(T.PAIRS.items())
          if e["how"] != "hand" and e["py"] is not None
          for i in range(len(RECORD[key]["vectors"]))]


@pytest.mark.parametrize("key,i", _CASES,
                         ids=["%s-%d" % c for c in _CASES])
def test_the_python_copy_gives_the_recorded_result(key, i):
    e, v = T.PAIRS[key], RECORD[key]["vectors"][i]
    got = T.resolve(dr, e["py"])(*T.decode(v["args"]))
    dist = T.compare(e.get("shape", e["how"]), got, T.decode(v["ret"]))
    assert dist is not None, (got, v["ret"])
    assert dist <= e.get("rtol", 0.0), (dist, got, v["ret"])


class TestTheRegistryIsComplete:

    def _python_names(self):
        with open(os.path.join(_REPO, "dash_render.py"), encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        return {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}

    def test_every_script_function_with_a_python_namesake_is_registered(self):
        py = self._python_names()
        missing = []
        for key in RECORD:
            name = key.split("#")[0]
            if {"_" + name, name, "_" + name[5:], name[5:]} & py \
                    and key not in T.PAIRS and key not in T.NOT_TWINS:
                missing.append(key)
        assert missing == []

    def test_every_registered_function_is_in_the_script(self):
        assert sorted(set(T.PAIRS) - set(RECORD)) == []
        assert sorted(set(T.NOT_TWINS) - set(RECORD)) == []

    def test_every_python_partner_exists(self):
        for key, e in T.PAIRS.items():
            if e["py"] is not None:
                assert callable(T.resolve(dr, e["py"])), key
            else:
                assert e.get("route") == "engine", key

    def test_a_compared_pair_has_vectors(self):
        for key, e in T.PAIRS.items():
            if e["how"] != "hand":
                assert RECORD[key].get("vectors"), key

    def test_only_a_near_pair_states_a_bound(self):
        for key, e in T.PAIRS.items():
            assert ("rtol" in e) == (e["how"] == "near"), key
            assert e["how"] in ("same", "values", "near", "hand"), key

    def test_a_hand_pair_names_tests_that_mention_it(self):
        for key, e in T.PAIRS.items():
            if e["how"] != "hand":
                continue
            assert e["kind"] == RECORD[key]["kind"], key
            for name in e["tests"]:
                with open(os.path.join(_HERE, name), encoding="utf-8") as fh:
                    assert key.split("#")[0] in fh.read(), (key, name)

    def test_the_counts(self):
        """The registry's size, so a pair cannot leave it unseen."""
        hows = [e["how"] for e in T.PAIRS.values()]
        assert len(hows) == 222
        assert {h: hows.count(h) for h in set(hows)} == {
            "same": 105, "values": 6, "near": 7, "hand": 104}
        routes = [e.get("route") for e in T.PAIRS.values()]
        assert routes.count("engine") == 222

    def test_the_pairs_still_written_twice_by_hand(self):
        """ARCH-4's measure: it goes down as families get one definition."""
        by_hand = [k for k, e in T.PAIRS.items()
                   if not e.get("generated") and not e.get("over")
                   and e.get("route") != "engine"]
        assert len(by_hand) == 0

    def test_a_wrapper_pair_holds_no_rule(self):
        """An "over" pair: both copies call the generated function and the
        script's is a short wrapper; a Python copy longer than a short
        wrapper says what else it does ("keeps")."""
        import inspect
        from scripts import gen_twins
        lib = jsvec.library(dr)[0]
        over = {k: e for k, e in T.PAIRS.items()
                if e.get("over") and e.get("route") != "engine"}
        assert len(over) == 0
        for key, e in over.items():
            assert e["over"] in gen_twins.BLOCKS, key
            m = jsvec._HEADER.search(lib, lib.index("function %s(" % key))
            text = jsvec.function_text(lib, m)
            assert "dash_r_" in text and len(text.splitlines()) <= 12, key
            src = inspect.getsource(T.resolve(dr, e["py"]))
            body = src[src.index('"""', src.index('"""') + 3) + 3:]
            assert "_dash_r_" in body, key
            if len(body.strip().splitlines()) > 12:
                assert e.get("keeps"), key


class TestTheEnginePairs:
    """ARCH-4 option B (TR-B4): a pair whose rule is the page's JavaScript
    alone.  Its Python name, where callers keep one, calls its partner
    through the engine and holds no rule of its own; a Python copy coming
    back would fail here."""

    def _engine(self):
        return {k: e for k, e in T.PAIRS.items() if e.get("route") == "engine"}

    def test_a_python_name_calls_its_partner_in_the_engine(self):
        import inspect
        import re
        for key, e in self._engine().items():
            if e["py"] is None:
                continue
            src = inspect.getsource(T.resolve(dr, e["py"]))
            body = src[src.index('"""', src.index('"""') + 3) + 3:]
            assert '"%s"' % key in body and re.search(
                r"_dash_js(_memo|_map|_stata|_after|_on_models)?\(", body), key
            code = [ln for ln in body.splitlines()
                    if ln.strip() and not ln.strip().startswith("#")]
            if len(code) > 12:
                # Python-only work around the call, named in the registry
                assert e.get("keeps"), (key, len(code))

    def test_a_pair_with_no_python_name_has_no_python_function(self):
        names = {n.name for n in ast.walk(ast.parse(open(
            os.path.join(_REPO, "dash_render.py"), encoding="utf-8").read()))
            if isinstance(n, ast.FunctionDef)}
        for key, e in self._engine().items():
            if e["py"] is None:
                assert not ({"_" + key, key, "_" + key[5:]} & names), key

    def test_a_generated_pair_is_not_an_engine_pair(self):
        for key, e in self._engine().items():
            assert not e.get("generated"), key


@requires_node
class TestTheScriptStillGivesItsRecord:

    def test_every_recorded_vector_replays(self):
        assert jsvec.compare({"functions": RECORD}, dr) == []


class TestDecode:

    def test_tags(self):
        got = T.decode([{"$u": 1}, {"$n": "-0"}, {"$n": "Infinity"},
                        {"$t": ["Float64Array", [1, {"$n": "NaN"}]]},
                        {"$o": [["b", 1], ["a", [None]]]}, "s", True])
        assert got[0] is None
        assert math.copysign(1, got[1]) == -1 and got[1] == 0
        assert got[2] == math.inf
        assert got[3][0] == 1 and math.isnan(got[3][1])
        assert list(got[4]) == ["b", "a"] and got[4]["a"] == [None]
        assert got[5:] == ["s", True]


class TestCanon:

    def test_an_integer_and_its_double_agree(self):
        assert T.canon(3) == T.canon(3.0) == T.canon(np.float64(3))

    def test_a_signed_zero_is_kept(self):
        assert T.canon(0.0) != T.canon(-0.0)

    def test_a_nan_equals_a_nan(self):
        assert T.canon(math.nan) == T.canon(np.nan)

    def test_a_boolean_is_not_a_number(self):
        assert T.canon(True) is True and T.canon(np.bool_(False)) is False
        assert T.canon(True) != T.canon(1)

    def test_tuples_and_arrays_are_lists(self):
        assert T.canon((1, (2.5,))) == T.canon([1, [2.5]])
        assert T.canon(np.array([1.0, 2.0])) == T.canon([1, 2])

    def test_a_numeric_key_is_one_key_however_written(self):
        assert T.canon({5000.0: "a"}) == T.canon({"5000": "a"})
        assert T.canon({"x": 1}) == {"x": T.canon(1)}

    def test_anything_else_is_refused(self):
        with pytest.raises(TypeError):
            T.canon(object())


class TestDistance:

    def test_equal_values_are_at_zero(self):
        assert T.distance(T.canon([1, "a", None]),
                          T.canon([1.0, "a", None])) == 0.0

    def test_a_last_bit_is_a_small_distance(self):
        d = T.distance(T.canon(1.0), T.canon(math.nextafter(1.0, 2.0)))
        assert 0 < d < 1e-15

    def test_the_largest_difference_is_reported(self):
        d = T.distance(T.canon({"a": [1.0, 2.0]}), T.canon({"a": [1.0, 3.0]}))
        assert d == pytest.approx(1 / 3)

    @pytest.mark.parametrize("a,b", [
        ([1], [1, 2]), ({"a": 1}, {"b": 1}), ("a", "b"), (1, "1"),
        (math.nan, 1.0), (None, 0), (True, 1)])
    def test_a_difference_that_is_not_a_finite_number_has_no_distance(self, a, b):
        assert T.distance(T.canon(a), T.canon(b)) is None


class TestCompare:

    def test_same_is_the_distance(self):
        assert T.compare("same", (1, 2), [1.0, 2.0]) == 0.0

    def test_values_reads_an_object_as_its_values_in_order(self):
        assert T.compare("values", (1, [2]), {"shift": 1, "scale": [2]}) == 0.0
        assert T.compare("same", (1, [2]), {"shift": 1, "scale": [2]}) is None

    def test_values_of_one_key_is_the_value_itself(self):
        assert T.compare("values", [1, 2], {"cuts": [1, 2]}) == 0.0


class TestResolve:

    def test_a_module_function(self):
        assert T.resolve(dr, "_dash_wls") is dr._dash_wls

    def test_a_method_of_a_class(self):
        assert T.resolve(dr, "GlyphMapper._fp_design") == dr.GlyphMapper._fp_design
