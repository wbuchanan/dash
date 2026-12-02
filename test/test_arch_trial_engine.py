"""Trial 4-T3's own functions (scripts/arch/trial_engine.py; ARCH-4).

The trial runs the page's function library in an embedded JavaScript
engine (mini-racer), which is not one of the project's packages: it was
installed into a trial folder only (.archplan/arch4-trial-4T3.md).  So the
functions that need the engine itself (the parts, run, main and the move
entries) are checked by the trial's recorded runs, in this Python and
inside Stata; the functions here run without it, with a stand-in context
where they talk to one.
"""
import base64
import os
import sys

import numpy as np
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, ".."))
sys.path.insert(0, _REPO)
sys.path.insert(0, _HERE)

from scripts.arch import trial_engine as t  # noqa: E402


class _Ctx:
    """A stand-in for the engine's context: answers eval from a table."""

    def __init__(self, answers=None, fail=None):
        self.answers = dict(answers or {})
        self.fail = fail
        self.evals = []

    def eval(self, text):
        self.evals.append(text)
        if self.fail and self.fail in text:
            raise RuntimeError("JSEvalException: boom")
        return self.answers.get(text)


def test_timed_returns_the_result_and_its_seconds():
    out, secs = t.timed(lambda a, b=0: a + b, 2, b=3)
    assert out == 5 and 0.0 <= secs < 1.0


def test_b64_is_little_endian_doubles():
    text = t.b64([1.5, -2.0])
    assert base64.b64decode(text) == np.array([1.5, -2.0], "<f8").tobytes()


def test_get_reads_the_engines_buffer():
    want = np.array([1.5, np.inf, -0.0])
    ctx = _Ctx({"Float64Array.from(__c).buffer": memoryview(want.astype("<f8").tobytes())})
    got = t.get(ctx, "__c")
    assert got.tolist() == want.tolist() and np.signbit(got[2])


class TestForEngine:
    def test_node_calls_become_the_engines(self):
        h = ("const _t0 = process.hrtime.bigint();\nwork();\n"
             "const _ms = Number(process.hrtime.bigint() - _t0) / 1e6;\n"
             "process.stdout.write(JSON.stringify(src.data));")
        got = t.for_engine(h)
        assert "process." not in got
        assert "const _t0 = Date.now();" in got and "const _ms = Date.now() - _t0;" in got
        assert "globalThis.__dash_out = (JSON.stringify(src.data));" in got
        assert got.startswith("(function () {\n") and got.endswith("})(); 0")

    def test_any_other_use_of_process_is_refused(self):
        with pytest.raises(ValueError):
            t.for_engine("process.exit(1);")


class TestRelDiff:
    def test_relative_to_the_larger(self):
        assert t.rel_diff([1.0, 100.0], [1.0, 101.0]) == pytest.approx(1 / 101)

    def test_missing_at_the_same_places_is_no_difference(self):
        assert t.rel_diff([None, 2.0], [float("nan"), 2.0]) == 0.0
        assert t.rel_diff([None], [None]) == 0.0

    def test_missing_on_one_side_or_another_length_is_infinite(self):
        assert t.rel_diff([None, 2.0], [1.0, 2.0]) == float("inf")
        assert t.rel_diff([1.0], [1.0, 2.0]) == float("inf")


def test_designs_are_test_js_fit_refits_nine():
    import js_fit_refit_helpers as test_js_fit_refit
    mine = t.designs()
    theirs = test_js_fit_refit._designs()
    assert [d[0] for d in mine] == [d[0] for d in theirs]
    for a, b in zip(mine, theirs):
        assert np.array_equal(np.asarray(a[1]), np.asarray(b[1]))
        assert list(a[2]) == list(b[2]) and a[3] == b[3] and a[4] == b[4]


def test_lfit_design_centres_on_the_data_mean():
    X, Xg = t.lfit_design(np.array([1.0, 2.0, 6.0]), np.array([3.0]))
    assert X.tolist() == [[1.0, -2.0], [1.0, -1.0], [1.0, 3.0]]
    assert Xg.tolist() == [[1.0, 0.0]]


class TestEngineRun:
    def test_it_hands_back_what_node_would(self, tmp_path):
        f = tmp_path / "run.cjs"
        f.write_text("const RAW = 1;\n", encoding="utf-8")
        ctx = _Ctx({"globalThis.__dash_rc": 1, "globalThis.__dash_out": "{}",
                    "globalThis.__dash_err": "trace"})
        got = t.engine_run(ctx)(["node", str(f)], capture_output=True)
        assert isinstance(got, t._Ran)
        assert (got.returncode, got.stdout, got.stderr) == (1, "{}", "trace")
        body = ctx.evals[1]
        assert body.startswith("(function () {\n" + t._PROCESS_JS)
        assert "const RAW = 1;" in body
        assert body.endswith("globalThis.__dash_rc = process.exitCode;\n})(); 0")

    def test_a_script_that_throws_is_an_exit_of_one(self, tmp_path):
        f = tmp_path / "run.cjs"
        f.write_text("bad(\n", encoding="utf-8")
        got = t.engine_run(_Ctx(fail="bad("))(["node", str(f)])
        assert got.returncode == 1 and "boom" in got.stderr and got.stdout == ""


def test_roles_harness_takes_the_text_without_running_node():
    import js_runner
    import js_fit_refit_helpers as fr
    import pandas as pd
    df = pd.DataFrame({"x": np.arange(1.0, 31.0),
                       "y": np.arange(1.0, 31.0) ** 0.5})
    rr = fr._map("lpolyci", df, {})[0]
    xs, ys, ws = fr._rows(df, {})
    text = t._roles_harness(js_runner, rr._dash_agg_config, xs, ys, ws)
    assert "const _acs = [" in text and '"role": "band"' in text
    assert js_runner.run_js is not None and js_runner.run_js.__name__ == "run_js"


def test_setup_puts_the_trial_folder_and_the_tree_on_the_path(tmp_path, monkeypatch):
    pkg = tmp_path / "py_mini_racer"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("class MiniRacer:\n    pass\n", encoding="utf-8")
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.delitem(sys.modules, "py_mini_racer", raising=False)
    try:
        MiniRacer, dr, jsvec = t.setup(str(tmp_path), _REPO)
        assert MiniRacer.__module__ == "py_mini_racer"
        assert sys.path[0] == str(tmp_path)
        assert hasattr(dr, "_dash_wls") and hasattr(jsvec, "library")
    finally:
        sys.modules.pop("py_mini_racer", None)
