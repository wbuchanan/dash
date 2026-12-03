"""The served application's tests of test_helper_source_cache.py.

Split from test_helper_source_cache.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_helper_source_cache.py.
"""
import pytest  # noqa: F401

import test_helper_source_cache as _src
from split_helpers import helpers_of
from common_helpers import _copy_renderer, _render_file_of  # noqa: E402
from test_helper_source_cache import (  # noqa: F401
    _ROOT, _build, _counting_getsource, _import_from, _write_module, dr,
    importlib, inspect, os, shutil, sys)


class TestTheTextIsInspects(helpers_of(_src.TestTheTextIsInspects)):
    def test_an_object_with_no_source_file_raises_as_inspect_does(self):
        with pytest.raises(TypeError):
            inspect.getsource(len)
        with pytest.raises(TypeError):
            dr._dash_source_of(len)
        assert id(len) not in dr._DASH_SOURCE_CACHE


class TestItIsReadOnce(helpers_of(_src.TestItIsReadOnce)):
    def test_a_second_read_does_not_ask_inspect(self, monkeypatch):
        dr._DASH_SOURCE_CACHE.pop(id(dr._fit_grid), None)
        calls = _counting_getsource(monkeypatch)
        first = dr._dash_source_of(dr._fit_grid)
        second = dr._dash_source_of(dr._fit_grid)
        assert first == second
        assert calls == [dr._fit_grid]

    def test_a_warm_build_reads_nothing(self, tmp_path, monkeypatch):
        _build(tmp_path)
        calls = _counting_getsource(monkeypatch)
        _build(tmp_path)
        assert calls == []


class TestTheSplitIsKeptWithItsText(helpers_of(_src.TestTheSplitIsKeptWithItsText)):
    def test_the_lines_are_the_texts_and_split_once(self, monkeypatch):
        want = dr._dash_source_of(dr).splitlines()
        dr._DASH_SOURCE_LINES.pop(id(dr), None)
        first = dr._dash_source_lines_of(dr)
        held = dr._DASH_SOURCE_LINES[id(dr)][1]
        second = dr._dash_source_lines_of(dr)
        assert first == second == want
        assert dr._DASH_SOURCE_LINES[id(dr)][1] is held
        first.append("x")
        assert dr._dash_source_lines_of(dr) == want

    def test_a_text_read_anew_is_split_anew(self, tmp_path):
        path = tmp_path / "dash_probe_lines.py"
        _write_module(path, "X = 1\n")
        mod = _import_from(str(path), "dash_probe_lines")
        try:
            assert dr._dash_source_lines_of(mod) == ["X = 1"]
            _write_module(path, "X = 1\nY = 2\n")
            assert dr._dash_source_lines_of(mod) == ["X = 1", "Y = 2"]
        finally:
            sys.modules.pop("dash_probe_lines", None)


class TestTheCopiedLines(helpers_of(_src.TestTheCopiedLines)):
    def test_a_text_read_anew_is_dedented_anew(self, tmp_path):
        path = tmp_path / "dash_probe_copied.py"
        _write_module(path, "def f():\n    return 1\n")
        mod = _import_from(str(path), "dash_probe_copied")
        try:
            assert dr._dash_copied_lines(mod.f) == ["def f():", "    return 1"]
            _write_module(path, "def f():\n    return 22\n")
            assert dr._dash_copied_lines(mod.f) == ["def f():", "    return 22"]
        finally:
            sys.modules.pop("dash_probe_copied", None)


class TestTheKernelsSlice(helpers_of(_src.TestTheKernelsSlice)):
    def test_it_is_the_assignment(self):
        src = dr._dash_source_lines_of(dr)
        start = src.index(next(l for l in src
                               if l.startswith("_KERNELS: dict = {")))
        end = next(i for i in range(start, len(src)) if src[i].rstrip() == "}")
        got = dr._dash_kernels_lines()
        assert got == src[start:end + 1]
        got.append("x")
        assert dr._dash_kernels_lines() == src[start:end + 1]


class TestTheLiteralText(helpers_of(_src.TestTheLiteralText)):
    @pytest.mark.parametrize("val,want", [
        (3, "3"), ((1, "a"), "(1, 'a')"), ({"k": [1.5]}, "{'k': [1.5]}"),
        (float("nan"), None), (len, None)])
    def test_the_answer(self, val, want):
        assert dr._dash_literal_text(val) == want

    def test_a_value_is_checked_once(self, monkeypatch):
        import ast
        val = ("probe", 7)
        dr._DASH_LITERAL_ROUND_TRIP.pop(repr(val), None)
        calls = []
        real = ast.literal_eval
        monkeypatch.setattr(ast, "literal_eval",
                            lambda t: calls.append(t) or real(t))
        assert dr._dash_literal_text(val) == dr._dash_literal_text(val)
        assert calls == [repr(val)]
        other = tuple(["probe", 7])     # an equal value, another object
        assert other is not val
        assert dr._dash_literal_text(other) == repr(val)
        assert len(calls) == 2


class TestTheConstantScan(helpers_of(_src.TestTheConstantScan)):
    @pytest.mark.parametrize("lines", [
        ["_A = 1", "x = _B + _C", "    y = _D", "def f(): return _E"],
        ["z", "= _F"], ["w\n", "", ": int = _G"], ["a: int = 1\nb=2", "_H"],
        ["pass", "_I"], ["  v", "= 1"], [],
    ], ids=["plain", "split", "split-blank", "multi", "bare", "indent",
            "empty"])
    def test_it_is_the_joined_scan(self, lines):
        assert dr._dash_scan_constants(lines) == self._joined(lines)
        assert dr._dash_scan_constants(lines) == self._joined(lines)

    def test_a_built_app(self, tmp_path):
        lines = _build(tmp_path).split("\n")
        assert dr._dash_scan_constants(lines) == self._joined(lines)


class TestItIsReadAgainWhenItCouldDiffer:

    def test_a_replaced_function_is_read_anew(self, tmp_path, monkeypatch):
        monkeypatch.syspath_prepend(str(tmp_path))
        path = tmp_path / "dash_probe_replace.py"
        _write_module(path, "def f():\n    return 1\n")
        mod = _import_from(str(path), "dash_probe_replace")
        try:
            first = mod.f
            assert dr._dash_source_of(first) == "def f():\n    return 1\n"
            _write_module(path, "def f():\n    return 22\n")
            mod = importlib.reload(mod)
            assert mod.f is not first
            assert dr._dash_source_of(mod.f) == "def f():\n    return 22\n"
        finally:
            sys.modules.pop("dash_probe_replace", None)

    def test_an_edited_file_is_read_again_for_the_same_object(self,
                                                              tmp_path):
        """The same module object, and its file changed under it."""
        path = tmp_path / "dash_probe_edit.py"
        _write_module(path, "X = 1\n")
        mod = _import_from(str(path), "dash_probe_edit")
        try:
            assert dr._dash_source_of(mod) == "X = 1\n"
            _write_module(path, "X = 1\nY = 2\n")
            assert dr._dash_source_of(mod) == inspect.getsource(mod) \
                == "X = 1\nY = 2\n"
        finally:
            sys.modules.pop("dash_probe_edit", None)


class TestABuildWritesTheSameApp:

    def test_cold_warm_and_uncached_builds_agree(self, tmp_path,
                                                 monkeypatch):
        dr._DASH_SOURCE_CACHE.clear()
        cold = _build(tmp_path)
        warm = _build(tmp_path)
        monkeypatch.setattr(dr, "_dash_source_of", inspect.getsource)
        uncached = _build(tmp_path)
        assert cold == warm == uncached

    def test_a_reloaded_renderer_writes_its_new_text(self, tmp_path,
                                                     monkeypatch):
        """A copy of dash_render.py, built from, edited and reloaded: the
        next app carries the edit."""
        src_dir = tmp_path / "src"
        src_dir.mkdir()
        monkeypatch.syspath_prepend(str(src_dir))
        name = "dash_render_reload_probe"
        copy = src_dir / (name + ".py")
        _copy_renderer(src_dir, name + ".py")
        for fname in os.listdir(_ROOT):
            if fname.startswith("dash-") and fname.endswith(".scheme"):
                shutil.copyfile(os.path.join(_ROOT, fname), src_dir / fname)
        apps = tmp_path / "apps"
        apps.mkdir()
        mod = _import_from(str(copy), name)
        try:
            before = _build(apps, mod)
            marker = "    # reload probe: this line was added after a build\n"
            head = "def _fit_grid("
            # the copy's part that holds the function (ARCH-7)
            copy = src_dir / os.path.basename(_render_file_of(head))
            text = copy.read_text(encoding="utf-8")
            at = text.index(head)
            body = text.index('"""', text.index('"""', at) + 3) + 3
            body = text.index("\n", body) + 1
            _write_module(copy, text[:body] + marker + text[body:])
            mod = importlib.reload(mod)
            after = _build(apps, mod)
            assert marker not in before
            assert marker in after
            assert after.replace(marker, "", 1) == before
        finally:
            sys.modules.pop(name, None)
