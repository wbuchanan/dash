"""The renderer is dash_render.py and its parts (ARCH-7).

dash_render.py holds the import guard and a loader; everything else is in
the files dash_render_<name>.py beside it, which the loader runs, in a
fixed order, in dash_render.py's own namespace.  These pin the loader's
functions, the two readers of a class's file and text, and the helpers
through which the setup library, the scripts and the tests read the
renderer's source.

The loader's functions read ``__file__`` of the namespace they stand in,
so most tests point it at a small folder of stand-in parts.
"""
import glob
import importlib.util
import inspect
import os
import py_compile
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_ROOT, "scripts"))
sys.path.insert(0, os.path.join(_ROOT, "scripts", "arch"))
sys.path.insert(0, os.path.join(_ROOT, "scripts", "fncov"))

import dash_render as dr  # noqa: E402
import dash_setup_lib as lib  # noqa: E402
import render_parts  # noqa: E402
from common_helpers import _copy_renderer, _render_file_of  # noqa: E402


def _part(folder, name):
    return os.path.join(str(folder), "dash_render_%s.py" % name)


@pytest.fixture
def standin(tmp_path, monkeypatch):
    """A folder that holds a stand-in for every part -- each adds its name
    to ``ORDER`` -- and that ``dr`` takes for its own."""
    for name in dr._DASH_RENDER_PARTS:
        with open(_part(tmp_path, name), "w", encoding="utf-8") as fh:
            fh.write("ORDER = globals().get('ORDER', ()) + (%r,)\n" % name)
    loader = tmp_path / "dash_render.py"
    loader.write_text("# the loader's stand-in\n", encoding="utf-8")
    monkeypatch.setattr(dr, "__file__", str(loader))
    return tmp_path


def _compiled(path):
    """Leave the part at *path* as its compiled file alone; that file."""
    py_compile.compile(path, cfile=path + "c", doraise=True)
    os.unlink(path)
    return path + "c"


class TestTheFiles:

    def test_they_are_the_loader_then_each_part(self):
        files = dr._dash_render_files()
        assert files[0] == os.path.abspath(dr.__file__)
        assert [os.path.basename(p) for p in files[1:]] == [
            "dash_render_%s.py" % n for n in dr._DASH_RENDER_PARTS]
        # every part beside the loader is one the loader runs
        assert sorted(files[1:]) == sorted(
            glob.glob(os.path.join(_ROOT, "dash_render_*.py")))

    def test_a_compiled_part_stands_for_its_absent_source(self, standin):
        first = dr._DASH_RENDER_PARTS[0]
        pyc = _compiled(_part(standin, first))
        files = dr._dash_render_files()
        assert files[1] == pyc
        assert all(p.endswith(".py") for p in files[2:])

    def test_the_stamp_follows_every_file(self, standin):
        before = dr._dash_render_stamp()
        assert [s[0] for s in before] == [
            os.path.realpath(p) for p in dr._dash_render_files()]
        last = _part(standin, dr._DASH_RENDER_PARTS[-1])
        with open(last, "a", encoding="utf-8") as fh:
            fh.write("# longer\n")
        after = dr._dash_render_stamp()
        assert after[:-1] == before[:-1] and after[-1] != before[-1]
        os.unlink(last)
        with pytest.raises(OSError):
            dr._dash_render_stamp()

    def test_the_source_is_every_text_joined(self, standin):
        want = "# the loader's stand-in\n" + "".join(
            "ORDER = globals().get('ORDER', ()) + (%r,)\n" % n
            for n in dr._DASH_RENDER_PARTS)
        assert dr._dash_render_source() == want
        _compiled(_part(standin, dr._DASH_RENDER_PARTS[3]))
        with pytest.raises(OSError, match="source code not available"):
            dr._dash_render_source()


class TestAPartsCode:

    def test_it_is_compiled_once_while_the_bytes_stand(self, standin):
        path = _part(standin, "core")
        code = dr._dash_render_part_code(path)
        assert code.co_filename == path
        assert dr._dash_render_part_code(path) is code
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("ORDER = ('edited',)\n")
        ns = {}
        exec(dr._dash_render_part_code(path), ns)
        assert ns["ORDER"] == ("edited",)

    def test_a_part_states_its_own_future_import(self, standin):
        # dont_inherit: the loader's `from __future__ import annotations'
        # does not pass to a part that does not state it
        path = _part(standin, "core")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("def f(a: int): pass\nNOTE = f.__annotations__\n")
        ns = {}
        exec(dr._dash_render_part_code(path), ns)
        assert ns["NOTE"] == {"a": int}

    def test_a_compiled_part_is_unpacked(self, standin):
        pyc = _compiled(_part(standin, "core"))
        ns = {}
        exec(dr._dash_render_part_code(pyc), ns)
        assert ns["ORDER"] == ("core",)

    def test_another_pythons_compiled_part_is_refused(self, standin):
        pyc = _compiled(_part(standin, "core"))
        with open(pyc, "rb") as fh:
            data = fh.read()
        assert dr._dash_render_part_compiled(pyc, data).co_names
        with pytest.raises(ImportError, match="another Python"):
            dr._dash_render_part_compiled(pyc, b"\0\0\0\0" + data[4:])

    def test_the_bytecode_file_is_kept_and_read_back(self, standin,
                                                     monkeypatch):
        monkeypatch.setattr(sys, "dont_write_bytecode", False)
        path = _part(standin, "core")
        with open(path, "rb") as fh:
            src = fh.read()
        code = compile(src, path, "exec", dont_inherit=True)
        assert dr._dash_render_part_cached(path, src) is None
        dr._dash_render_part_keep(path, src, code)
        target = importlib.util.cache_from_source(path)
        assert os.path.isfile(target)
        assert os.listdir(os.path.dirname(target)) == [
            os.path.basename(target)]
        back = dr._dash_render_part_cached(path, src)
        assert back.co_filename == path and back.co_code == code.co_code
        # other bytes, or another path, are not this file's code
        assert dr._dash_render_part_cached(path, src + b"\n") is None
        other = _part(standin, "main")
        os.makedirs(os.path.dirname(importlib.util.cache_from_source(other)),
                    exist_ok=True)
        with open(target, "rb") as fh:
            data = fh.read()
        with open(importlib.util.cache_from_source(other), "wb") as fh:
            fh.write(data)
        assert dr._dash_render_part_cached(other, src) is None

    @pytest.mark.parametrize("how", ["bytecode off", "run as a program"])
    def test_nothing_is_kept_where_python_keeps_none(self, standin,
                                                     monkeypatch, how):
        monkeypatch.setattr(sys, "dont_write_bytecode", how == "bytecode off")
        if how == "run as a program":
            monkeypatch.setattr(dr, "__name__", "__main__")
        path = _part(standin, "core")
        with open(path, "rb") as fh:
            src = fh.read()
        dr._dash_render_part_keep(path, src, compile(src, path, "exec"))
        assert not os.path.exists(os.path.join(str(standin), "__pycache__"))


class TestTheLoad:

    def test_every_part_runs_in_order_in_the_one_namespace(self, standin):
        _compiled(_part(standin, dr._DASH_RENDER_PARTS[1]))
        ns = {}
        dr._dash_render_load(ns)
        assert ns["ORDER"] == dr._DASH_RENDER_PARTS

    def test_a_function_names_its_part_and_a_class_the_loader(self):
        # what the namespace is: one module, whose functions say where
        # their text is
        assert dr.GlyphMapper.__module__ == "dash_render"
        assert os.path.basename(inspect.getsourcefile(dr._fit_grid)) != (
            "dash_render.py")
        assert inspect.getsource(dr._fit_grid).startswith("def _fit_grid(")


class TestAClasssFileAndText:

    def test_a_class_is_in_the_part_that_defines_it(self):
        for cls in (dr.GlyphMapper, dr.DashJsError):
            assert dr._dash_source_file_of(cls) == _render_file_of(
                "\nclass %s" % cls.__name__)
        # a function-less class is searched for once
        assert dr._DASH_CLASS_FILES[id(dr.DashJsError)][0] is dr.DashJsError

    def test_another_object_is_where_inspect_says(self):
        assert dr._dash_source_file_of(dr._fit_grid) == (
            inspect.getsourcefile(dr._fit_grid))
        assert dr._dash_source_file_of(pytest.fixture) == (
            inspect.getsourcefile(pytest.fixture))

    def test_the_text_is_the_classs_block(self, tmp_path):
        path = tmp_path / "holds.py"
        path.write_text("X = 1\n\n\nclass DashJsError(ValueError):\n"
                        "    '''doc'''\n\n    Y = 2\n\n\nZ = 3\n",
                        encoding="utf-8")
        assert dr._dash_class_source(dr.DashJsError, str(path)) == (
            "class DashJsError(ValueError):\n    '''doc'''\n\n    Y = 2\n")
        with pytest.raises(OSError, match="class definition"):
            dr._dash_class_source(dr.GlyphMapper, str(path))


class TestTheSetupLibraryReadsTheParts:

    def test_from_the_loaders_text_alone(self, tmp_path):
        assert [os.path.abspath(p) for p in lib.render_files(
            os.path.join(_ROOT, "dash_render.py"))] == list(
                dr._dash_render_files())
        one = tmp_path / "dash_render.py"
        one.write_text("X = 1\n", encoding="utf-8")
        assert lib.render_files(str(one)) == [str(one)]
        one.write_text("_DASH_RENDER_PARTS = ('a', 'b')\nraise SystemExit\n",
                       encoding="utf-8")
        assert lib.render_files(str(one)) == [
            str(one), str(tmp_path / "dash_render_a.py"),
            str(tmp_path / "dash_render_b.py")]


class TestTheScriptsHelper:

    def test_files_names_and_text(self, tmp_path):
        assert render_parts.files() == [
            os.path.join(_ROOT, os.path.basename(p))
            for p in dr._dash_render_files()]
        assert render_parts.names()[:2] == [
            "dash_render.py", "dash_render_%s.py" % dr._DASH_RENDER_PARTS[0]]
        assert render_parts.text() == dr._dash_render_source()
        # another tree: a copy
        copy = _copy_renderer(tmp_path)
        assert render_parts.files(str(tmp_path))[0] == copy
        assert len(os.listdir(tmp_path)) == len(render_parts.files())

    def test_holder_is_the_one_file_that_holds_a_text(self):
        assert os.path.basename(render_parts.holder(
            "\nclass GlyphMapper:")).startswith("dash_render_")
        with pytest.raises(ValueError, match="^0 of"):
            render_parts.holder("no file of the renderer holds this text")
        with pytest.raises(ValueError, match="of the renderer's files"):
            render_parts.holder("from __future__ import annotations")

    def test_its_command_line_joins_the_text_and_names_a_parts_tests(
            self, capsys):
        assert render_parts.main(["--joined"]) == 0
        assert capsys.readouterr().out == render_parts.text()
        assert render_parts.main([]) == 2
        assert "usage" in capsys.readouterr().err
        # a part's tests: the files the function map names for what the
        # part defines (the loader's are this file)
        assert "test/test_render_parts.py" in render_parts.tests("loader")
        stat = render_parts.tests("statistics")
        assert stat and all(os.path.isfile(os.path.join(_ROOT, t))
                            for t in stat)
        assert stat != render_parts.tests("notebook")
        assert render_parts.main(["--tests", "statistics"]) == 0
        assert capsys.readouterr().out.split() == stat
        assert render_parts.main(["--tests", "no_such_part"]) == 2
        assert "no part 'no_such_part'" in capsys.readouterr().err


class TestTheToolsSpanTheParts:

    def test_the_generated_tables_read_and_write_each_file(self, tmp_path):
        import gen_tables
        assert gen_tables.paths("dash_render.py") == render_parts.files()
        assert gen_tables.paths("dash.ado") == [
            os.path.join(_ROOT, "dash.ado")]
        _copy_renderer(tmp_path)
        text = gen_tables.read("dash_render.py", str(tmp_path))
        assert text.count(gen_tables.BREAK) == len(dr._DASH_RENDER_PARTS)
        first = _part(tmp_path, dr._DASH_RENDER_PARTS[0])
        gen_tables.write("dash_render.py", text.replace(
            gen_tables.BREAK, gen_tables.BREAK + "# written\n", 1),
            str(tmp_path))
        with open(first, encoding="utf-8") as fh:
            assert fh.readline() == "# written\n"
        with pytest.raises(ValueError, match="texts for"):
            gen_tables.write("dash_render.py", "one text", str(tmp_path))

    def test_the_seeded_change_is_made_in_the_part_that_holds_it(self,
                                                                 tmp_path):
        import seeded
        _copy_renderer(tmp_path)
        seed = {"name": "probe", "file": "dash_render.py",
                "old": "\nclass GlyphMapper:"}
        assert seeded.path_of(seed, str(tmp_path)) == os.path.join(
            str(tmp_path), os.path.basename(_render_file_of(seed["old"])))
        assert seeded.path_of(dict(seed, file="dash.ado"), "/t") == (
            "/t/dash.ado")
        with pytest.raises(ValueError, match="probe: 0 of"):
            seeded.path_of(dict(seed, old="held by no file at all"),
                           str(tmp_path))

    def test_the_coverage_tools_read_every_file(self):
        import fncov_mutate
        import fncov_report as fr
        assert fr.render_files() == render_parts.files()
        assert fr.render_text() == render_parts.text()
        inv = fr.render_inventory()
        assert inv["_fit_grid"]["file"] == os.path.basename(
            inspect.getsourcefile(dr._fit_grid))
        assert inv["_dash_render_load"]["file"] == "dash_render.py"
        pristine = {}
        for path in fr.render_files():
            with open(path, encoding="utf-8") as fh:
                pristine[os.path.basename(path)] = fh.read()
        name, text = fncov_mutate.mutant(pristine, "_fit_grid")
        assert name == inv["_fit_grid"]["file"]
        assert text != pristine[name]
        with pytest.raises(KeyError):
            fncov_mutate.mutant(pristine, "_no_such_function_anywhere")
