"""Trial 4-T2's own functions (scripts/arch/trial_first_draw.py; ARCH-4).

The trial says whether the saved page's own script redraws what Python drew
(.archplan/arch4-trial-4T2.md).  Its value reader and its comparison decide
that, so they are pinned here on small values, and one move entry is run
whole.
"""
import base64
import json
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, ".."))
sys.path.insert(0, _REPO)
sys.path.insert(0, _HERE)

from js_runner import requires_node  # noqa: E402
from scripts.arch import inputs  # noqa: E402
from scripts.arch import trial_first_draw as t  # noqa: E402


def _array(values, dtype, data):
    return {"type": "ndarray", "array": {"type": "bytes", "data": data},
            "dtype": dtype, "order": "little", "shape": [len(values)]}


class TestDecode:
    def test_a_buffer_held_as_hex_is_its_numbers(self):
        raw = np.array([1.5, -2.0, np.nan], dtype="<f8").tobytes()
        got = t._decode(_array([1, 2, 3], "float64", raw.hex()))
        assert got[:2] == [1.5, -2.0] and got[2] != got[2]

    def test_a_buffer_held_as_base64_is_its_numbers(self):
        raw = np.array([3, 4], dtype="<i4").tobytes()
        data = base64.b64encode(raw).decode("ascii")
        assert t._decode(_array([3, 4], "int32", data)) == [3, 4]

    def test_a_written_out_number_is_a_float(self):
        nan = t._decode({"type": "number", "value": "nan"})
        assert nan != nan
        assert t._decode({"type": "number", "value": "-inf"}) == float("-inf")

    def test_a_map_is_read_in_key_order(self):
        a = t._decode({"type": "map", "entries": [["y", [1]], ["x", [2]]]})
        b = t._decode({"type": "map", "entries": [["x", [2]], ["y", [1]]]})
        assert a == b

    def test_it_reads_inside_lists_and_objects(self):
        got = t._decode({"k": [{"type": "number", "value": "inf"}, 2]})
        assert got == {"k": [float("inf"), 2]}


class TestClose:
    def test_a_missing_number_written_either_way(self):
        assert t._close(None, float("nan"))
        assert t._close([None, 1], [float("nan"), 1.0], 0.0)

    def test_an_int_and_its_float_are_the_same(self):
        assert t._close(3, 3.0, 0.0)

    def test_numbers_within_the_tolerance(self):
        assert t._close(1.0, 1.0 + 1e-12)
        assert not t._close(1.0, 1.0 + 1e-6)
        assert not t._close(1.0, 1.0 + 1e-12, 0.0)

    def test_a_bool_is_not_a_number(self):
        assert not t._close(True, 1)
        assert t._close(False, False)

    def test_lists_need_their_length_and_objects_their_keys(self):
        assert not t._close([1], [1, 2])
        assert not t._close({"a": 1}, {"b": 1})
        assert not t._close([1], {"a": 1})

    def test_text_is_compared_as_it_is(self):
        assert t._close("a", "a") and not t._close("a", "b")


class TestWhere:
    def test_it_names_the_first_differing_column(self):
        x = {"type": "map", "entries": [["a", [1, 2]], ["b", [1]]]}
        y = {"type": "map", "entries": [["a", [1, 3]], ["b", [1]]]}
        assert t._where(x, y).startswith("column a: python list of 2")

    def test_it_names_a_key(self):
        assert t._where({"k": 1, "j": 2}, {"k": 1, "j": 3}) == \
            "j: python 2 / script 3"

    def test_two_plain_values(self):
        assert t._where(1, 2) == t._pair(1, 2) == "python 1 / script 2"


def test_summary_counts_results_and_where_entries_differ():
    out = {"a": {"result": "near"},
           "b": {"result": "differs",
                 "changed": [["T", "p", "x"], ["T", "p", "y"], ["U", "q", "z"]]},
           "c": {"result": "differs", "changed": [["T", "p", "w"]]}}
    tally, what = t.summary(out)
    assert tally == {"near": 1, "differs": 2}
    assert what == {("T", "p"): 2, ("U", "q"): 1}


@requires_node
def test_an_lfit_page_redraws_what_python_drew():
    e = [x for x in inputs.load() if x["id"] == "move/lfit, dropdown to Foreign"][0]
    i, res = t._entry((e, inputs.REPO, inputs.FIX))
    assert i == e["id"]
    assert res["result"] in ("same values", "near"), res


@requires_node
def test_main_writes_and_counts_each_result(tmp_path, capsys):
    out = tmp_path / "out.json"
    one = "move/lfit, dropdown to Foreign"
    assert t.main(["--jobs", "1", "--only", one, "--out", str(out)]) == 0
    got = json.loads(out.read_text())
    assert one in got and {v["result"] for v in got.values()} <= \
        {"same values", "near"}
    assert "entries: %d" % len(got) in capsys.readouterr().out
