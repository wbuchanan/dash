"""WP-51 NB-7, NB-8, NB-9: loading dash's notebook magics.

* NB-7: ``dash notebook [, on]`` loads ``dash_magic.py`` by path in a
  Jupyter kernel (dash.ado ``_dash_notebook``).  The tests run dash.ado's
  own ``python:`` lines, read between their marker comments, in one dict
  holding the fakes: a fake ``sfi.Macro``, a fake ``IPython`` whose
  ``get_ipython()`` returns a recording shell, and a fake ``dash_magic.py``
  written to a temp folder (section 51-06, "TDD test stubs").
* NB-8: ``dash_setup, notebook | notebook(on) | nonotebook`` writes or
  removes the IPython startup file dash owns (dash_setup_lib.py
  ``startup_dir`` .. ``stata_notebook``).  Every test puts ``IPYTHONDIR``
  (or ``HOME``) under ``tmp_path`` and asserts the folder is there before
  anything writes: the real ``~/.ipython`` is never touched.

Fakes only, installed with ``monkeypatch``; no IPython and no Stata are
needed, so this runs in every tier (PD-51.9).
"""
import ast
import importlib
import importlib.util
import os
import sys
import types

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
_ADO = os.path.join(_ROOT, "dash.ado")


# ---------------------------------------------------------------------------
# Reading dash.ado's own lines
# ---------------------------------------------------------------------------
def _program_lines(path, name):
    """The stripped physical lines of ``program define <name>`` in *path*,
    comments kept (the markers are comments)."""
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    out, inside = [], False
    for ln in lines:
        s = ln.strip()
        if not inside:
            words = s.replace(",", " ").split()
            if words[:3] == ["program", "define", name]:
                inside = True
            continue
        if s == "end":
            break
        out.append(s)
    assert inside, "%s defines no program %s" % (os.path.basename(path), name)
    return out


def _between(lines, start, stop):
    """The lines strictly between the marker comments *start* and *stop*."""
    assert start in lines and stop in lines, (
        "marker comments not found: %r .. %r" % (start, stop))
    i, j = lines.index(start), lines.index(stop)
    assert i < j, (start, stop)
    return lines[i + 1:j]


_LOAD = ("// WP-51 NB-7: load dash_magic", "// WP-51 NB-7: end of load")
_FAILED = ("// WP-51 NB-7: on a failed load",
           "// WP-51 NB-7: end of failed load")
_VERSION = ("// WP-51 NB-7: IPython version",
            "// WP-51 NB-7: end of IPython version")


def _py(line):
    """The Python of a ``python:`` or ``capture noisily python:`` line,
    else None (a Stata line)."""
    for head in ("capture noisily python: ", "python: "):
        if line.startswith(head):
            return line[len(head):]
    return None


def _run_load(ns):
    """Run the load lines as Stata runs them on the normal flow: every
    ``python:`` line in order, Stata lines and the failed-load pair skipped.
    When the ``capture noisily`` line raises, the failed-load pair runs, as
    the ado's ``if _rc`` branch does, and the exception goes on."""
    body = _program_lines(_ADO, "_dash_notebook")
    load = _between(body, *_LOAD)
    failed = [_py(x) for x in _between(load, *_FAILED) if _py(x)]
    assert failed, "the failed-load pair holds no python: line"
    skip = False
    for ln in load:
        if ln == _FAILED[0]:
            skip = True
            continue
        if ln == _FAILED[1]:
            skip = False
            continue
        code = _py(ln)
        if skip or code is None:
            continue
        if ln.startswith("capture noisily python: "):
            try:
                exec(code, ns)
            except Exception:
                for f in failed:
                    exec(f, ns)
                raise
        else:
            exec(code, ns)


# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------
class _Macro:
    """sfi.Macro over a dict."""

    def __init__(self, loc=None):
        self.loc = dict(loc or {})

    def getLocal(self, k):
        return self.loc.get(k, "")

    def setLocal(self, k, v):
        assert isinstance(v, str), (k, v)
        self.loc[k] = v


class _Shell:
    def __init__(self):
        self.kernel = object()


def _fake_ipython(monkeypatch, shell, version=(9, 7, 0), text="9.7.0"):
    mod = types.ModuleType("IPython")
    mod.get_ipython = lambda: shell
    if version is not None:
        mod.version_info = version
    if text is not None:
        mod.__version__ = text
    monkeypatch.setitem(sys.modules, "IPython", mod)
    return mod


#: The fake dash_magic.py: records its executions, loads, unloads and
#: switch calls into the recorder module the test puts in sys.modules.
_FAKE_MAGIC = '''\
import sys
_rec = sys.modules["_t5106_rec"]
_rec.execs.append(__file__)
SESSION = {"switch": False}
def load_ipython_extension(ip):
    _rec.loads.append((__file__, ip))
def unload_ipython_extension(ip):
    _rec.unloads.append((__file__, ip))
def set_switch(on, *, announce=True):
    SESSION["switch"] = bool(on)
    _rec.switches.append((__file__, bool(on), announce))
'''


@pytest.fixture
def rec(monkeypatch):
    """A recorder, and sys.path and sys.modules["dash_magic"] put back."""
    r = types.SimpleNamespace(execs=[], loads=[], unloads=[], switches=[])
    monkeypatch.setitem(sys.modules, "_t5106_rec", r)
    saved = sys.modules.get("dash_magic")
    path = list(sys.path)
    sys.modules.pop("dash_magic", None)
    yield r
    sys.path[:] = path
    if saved is None:
        sys.modules.pop("dash_magic", None)
    else:
        sys.modules["dash_magic"] = saved


def _magic(folder, text=_FAKE_MAGIC):
    os.makedirs(folder, exist_ok=True)
    p = os.path.join(folder, "dash_magic.py")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(text)
    return p


def _ns(path):
    return {"sys": sys, "os": os, "importlib": importlib,
            "_dash_M": _Macro({"_nb_p": path})}


# ---------------------------------------------------------------------------
# NB-7: dash notebook
# ---------------------------------------------------------------------------
class TestDashNotebookLoad:
    def test_the_load_lines(self, rec, monkeypatch, tmp_path):
        shell = _Shell()
        _fake_ipython(monkeypatch, shell)
        a = _magic(str(tmp_path / "a"))
        _run_load(_ns(a))
        mod = sys.modules["dash_magic"]
        assert os.path.realpath(mod.__file__) == os.path.realpath(a)
        assert sys.path[-1] == os.path.dirname(a)
        assert sys.path.count(os.path.dirname(a)) == 1
        assert rec.execs == [a] and rec.loads == [(a, shell)]
        # A second dash notebook reuses the module: one exec, its SESSION
        # untouched, the extension loaded again, the folder not added twice.
        mod.SESSION["switch"] = True
        _run_load(_ns(a))
        assert sys.modules["dash_magic"] is mod
        assert rec.execs == [a] and mod.SESSION == {"switch": True}
        assert rec.loads == [(a, shell), (a, shell)]
        assert sys.path.count(os.path.dirname(a)) == 1 and rec.unloads == []
        # dash moved: the old module is unloaded first, the new one loaded.
        b = _magic(str(tmp_path / "b"))
        _run_load(_ns(b))
        assert rec.unloads == [(a, shell)]
        assert rec.execs == [a, b] and rec.loads[-1] == (b, shell)
        assert sys.modules["dash_magic"] is not mod
        assert sys.path[-1] == os.path.dirname(b)

    def test_registered_before_exec(self, rec, monkeypatch, tmp_path):
        _fake_ipython(monkeypatch, _Shell())
        text = ('import sys\n'
                'assert sys.modules["dash_magic"].__dict__ is globals()\n'
                + _FAKE_MAGIC)
        p = _magic(str(tmp_path), text)
        _run_load(_ns(p))
        assert rec.execs == [p] and len(rec.loads) == 1

    def test_a_failed_exec_leaves_no_module(self, rec, monkeypatch, tmp_path):
        _fake_ipython(monkeypatch, _Shell())
        p = _magic(str(tmp_path), 'raise RuntimeError("broken")\n')
        with pytest.raises(RuntimeError):
            _run_load(_ns(p))
        assert "dash_magic" not in sys.modules
        assert rec.loads == []

    def test_the_ipython_version_lines(self, monkeypatch):
        body = _program_lines(_ADO, "_dash_notebook")
        lines = [_py(x) for x in _between(body, *_VERSION) if _py(x)]
        assert len(lines) == 2, lines
        rows = [((7, 34, 0), "7.34.0", "0", "7.34.0"),
                ((9, 7, 0), "9.7.0", "1", "9.7.0"),
                ((8, 0, 0), "8.0.0", "1", "8.0.0"),
                (None, None, "0", "")]
        for version, text, i8, iv in rows:
            _fake_ipython(monkeypatch, _Shell(), version, text)
            ns = {"sys": sys, "_dash_M": _Macro()}
            for code in lines:
                exec(code, ns)
            assert ns["_dash_M"].loc == {"_nb_i8": i8, "_nb_iv": iv}, version


# ---------------------------------------------------------------------------
# NB-8: dash_setup, notebook | notebook(on) | nonotebook
# ---------------------------------------------------------------------------
_LIB = os.path.join(_ROOT, "dash_setup_lib.py")


def _load_lib():
    spec = importlib.util.spec_from_file_location("dash_setup_lib_nb", _LIB)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def lib():
    return _load_lib()


@pytest.fixture
def ipydir(monkeypatch, tmp_path):
    """IPYTHONDIR under tmp_path, asserted there before anything writes."""
    d = str(tmp_path / "ipython")
    monkeypatch.setenv("IPYTHONDIR", d)
    assert os.environ["IPYTHONDIR"].startswith(str(tmp_path))
    return d


def _startup(lib, tmp_path):
    folder = lib.startup_dir(os.environ)
    assert folder.startswith(str(tmp_path)), folder
    return folder, os.path.join(folder, lib.STARTUP_NAME)


class _FakeSfi:
    def __init__(self, monkeypatch, loc=None, exec_="", pwd=""):
        self.loc = dict(loc or {})
        store = self

        class Macro:
            @staticmethod
            def getLocal(k):
                return store.loc.get(k, "")

            @staticmethod
            def setLocal(k, v):
                assert isinstance(v, str), (k, v)
                store.loc[k] = v

        class SFIToolkit:
            @staticmethod
            def macroExpand(s):
                return {"\x60c(python_exec)'": exec_, "\x60c(pwd)'": pwd}[s]

        mod = types.ModuleType("sfi")
        mod.Macro = Macro
        mod.SFIToolkit = SFIToolkit
        monkeypatch.setitem(sys.modules, "sfi", mod)


#: D-51-06.d, the startup file, with its three values as {path}, {me}, {on}.
_STARTUP = '''\
# written by dash_setup; dash_setup, nonotebook removes it
def _dash_notebook_startup():
    import importlib.util, os, sys
    path = {path}
    me = {me}
    on = {on}
    if sys.version_info < (3, 11):
        return
    try:
        import IPython
        ip = IPython.get_ipython()
    except Exception:
        return
    if ip is None:
        return
    try:
        if tuple(IPython.version_info)[:1] < (8,):
            print("dash: dash notebook needs IPython 8 or later; this kernel has " + str(IPython.__version__) + ".")
            return
        if not os.path.isfile(path):
            print("dash: 60-dash-notebook.py names " + path + ", which is gone; reinstall dash and run dash_setup, notebook again, or delete " + me + ".")
            return
        folder = os.path.dirname(path)
        if folder not in sys.path:
            sys.path.append(folder)
        mod = sys.modules.get("dash_magic")
        if mod is None or os.path.realpath(getattr(mod, "__file__", "") or "") != os.path.realpath(path):
            spec = importlib.util.spec_from_file_location("dash_magic", path)
            mod = importlib.util.module_from_spec(spec)
            sys.modules["dash_magic"] = mod
            try:
                spec.loader.exec_module(mod)
            except BaseException:
                sys.modules.pop("dash_magic", None)
                raise
        mod.load_ipython_extension(ip)
        if on:
            mod.set_switch(True, announce=False)
    except Exception as e:
        print("dash: " + me + " could not load dash's notebook magics (" + type(e).__name__ + "); delete that file, or run dash_setup, nonotebook, to stop it.")
try:
    _dash_notebook_startup()
finally:
    del _dash_notebook_startup
'''


def _exec_startup(path):
    """Run a startup file as IPython does, in a fresh namespace; the
    namespace afterwards."""
    with open(path, encoding="utf-8") as fh:
        code = compile(fh.read(), path, "exec")
    ns = {"__name__": "__main__"}
    exec(code, ns)
    return ns


class TestStartupFile:
    def test_dir(self, lib, monkeypatch, tmp_path):
        monkeypatch.setenv("IPYTHONDIR", str(tmp_path / "ipy"))
        assert lib.startup_dir(os.environ) == os.path.join(
            str(tmp_path / "ipy"), "profile_default", "startup")
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("IPYTHONDIR", "rel")
        got = lib.startup_dir(os.environ)
        assert got == os.path.join(os.getcwd(), "rel", "profile_default", "startup")
        assert os.path.isabs(got) and got.startswith(os.getcwd())
        monkeypatch.delenv("IPYTHONDIR")
        monkeypatch.setenv("HOME", str(tmp_path))
        got = lib.startup_dir(os.environ)
        assert got == os.path.join(str(tmp_path), ".ipython", "profile_default", "startup")
        assert lib.startup_dir({"IPYTHONDIR": ""}) == got

    def test_text_exact(self, lib, tmp_path):
        magic = os.path.join(str(tmp_path), "it's", "a\\b", "dash_magic.py")
        me = os.path.join(str(tmp_path), "s\"u", "60-dash-notebook.py")
        for on in (False, True):
            text = lib.startup_text(magic, on, me)
            assert text == _STARTUP.format(path=repr(magic), me=repr(me), on=repr(on))
            assert text.split("\n", 1)[0] == lib.STARTUP_MARKER
            fn = ast.parse(text).body[0]
            vals = {a.targets[0].id: a.value.value for a in fn.body[1:4]}
            assert vals == {"path": magic, "me": me, "on": on}
            assert os.path.isabs(vals["path"]) and os.path.isabs(vals["me"])

    def test_write_then_remove(self, lib, ipydir, tmp_path):
        folder, path = _startup(lib, tmp_path)
        magic = os.path.join(str(tmp_path), "dash_magic.py")
        assert lib.owned(path) == "none"
        assert lib.write_startup(folder, magic, False) == "written"
        assert lib.owned(path) == "dash"
        with open(path, encoding="utf-8") as fh:
            assert fh.read() == lib.startup_text(magic, False, path)
        assert lib.remove_startup(folder) == "removed"
        assert not os.path.lexists(path)
        assert lib.remove_startup(folder) == "absent"

    def test_rewrite_keeps_one_file(self, lib, ipydir, tmp_path):
        folder, path = _startup(lib, tmp_path)
        magic = os.path.join(str(tmp_path), "dash_magic.py")
        assert lib.write_startup(folder, magic, False) == "written"
        assert lib.write_startup(folder, magic, True) == "written"
        assert os.listdir(folder) == [lib.STARTUP_NAME]
        with open(path, encoding="utf-8") as fh:
            assert fh.read() == lib.startup_text(magic, True, path)

    def test_foreign_file_left(self, lib, ipydir, tmp_path):
        folder, path = _startup(lib, tmp_path)
        magic = os.path.join(str(tmp_path), "dash_magic.py")
        os.makedirs(folder)
        with open(path, "wb") as fh:
            fh.write(b"print('mine')\n")
        assert lib.owned(path) == "foreign"
        assert lib.write_startup(folder, magic, True) == "foreign"
        assert lib.remove_startup(folder) == "foreign"
        with open(path, "rb") as fh:
            assert fh.read() == b"print('mine')\n"
        # A link is foreign, even to a file dash wrote.
        os.remove(path)
        real = str(tmp_path / "real.py")
        with open(real, "w", encoding="utf-8") as fh:
            fh.write(lib.startup_text(magic, False, real))
        os.symlink(real, path)
        assert lib.owned(path) == "foreign"
        assert lib.write_startup(folder, magic, True) == "foreign"
        assert lib.remove_startup(folder) == "foreign"
        assert os.path.islink(path) and os.readlink(path) == real
        with open(real, encoding="utf-8") as fh:
            assert fh.read() == lib.startup_text(magic, False, real)

    def test_runs_in_a_fake_kernel(self, lib, ipydir, rec, monkeypatch, tmp_path):
        shell = _Shell()
        _fake_ipython(monkeypatch, shell)
        magic = _magic(str(tmp_path / "pkg"))
        folder, path = _startup(lib, tmp_path)
        for on, switches in ((False, []), (True, [(magic, True, False)])):
            sys.modules.pop("dash_magic", None)
            rec.loads[:] = []
            lib.write_startup(folder, magic, on)
            ns = _exec_startup(path)
            assert set(ns) == {"__name__", "__builtins__"}, sorted(ns)
            assert os.path.realpath(sys.modules["dash_magic"].__file__) == os.path.realpath(magic)
            assert rec.loads == [(magic, shell)] and rec.switches == switches
            assert sys.path.count(os.path.dirname(magic)) == 1

    def test_guards(self, lib, ipydir, rec, monkeypatch, tmp_path, capsys):
        magic = _magic(str(tmp_path / "pkg"))
        folder, path = _startup(lib, tmp_path)
        lib.write_startup(folder, magic, True)
        rows = ("python 3.9", "no shell", "no IPython")
        for why in rows:
            with monkeypatch.context() as m:
                if why == "python 3.9":
                    _fake_ipython(m, _Shell())
                    m.setattr(sys, "version_info", (3, 9, 0, "final", 0))
                    ns = _exec_startup(path)
                elif why == "no shell":
                    _fake_ipython(m, None)
                    ns = _exec_startup(path)
                else:
                    m.setitem(sys.modules, "IPython", None)
                    ns = _exec_startup(path)
            assert set(ns) == {"__name__", "__builtins__"}, why
            assert capsys.readouterr().out == "", why
            assert rec.execs == [] and rec.loads == [] and rec.switches == [], why
            assert "dash_magic" not in sys.modules, why

    def test_old_ipython_line(self, lib, ipydir, rec, monkeypatch, tmp_path, capsys):
        _fake_ipython(monkeypatch, _Shell(), (7, 34, 0), "7.34.0")
        magic = _magic(str(tmp_path / "pkg"))
        folder, path = _startup(lib, tmp_path)
        lib.write_startup(folder, magic, False)
        _exec_startup(path)
        assert capsys.readouterr().out == (
            "dash: dash notebook needs IPython 8 or later; this kernel has 7.34.0.\n")
        assert rec.execs == [] and "dash_magic" not in sys.modules

    def test_gone_path_line(self, lib, ipydir, rec, monkeypatch, tmp_path, capsys):
        _fake_ipython(monkeypatch, _Shell())
        magic = _magic(str(tmp_path / "pkg"))
        folder, path = _startup(lib, tmp_path)
        lib.write_startup(folder, magic, False)
        os.remove(magic)
        _exec_startup(path)
        assert capsys.readouterr().out == (
            "dash: 60-dash-notebook.py names " + magic + ", which is gone; "
            "reinstall dash and run dash_setup, notebook again, or delete "
            + path + ".\n")
        assert rec.execs == [] and "dash_magic" not in sys.modules

    def test_a_raising_module_prints_one_line(self, lib, ipydir, rec, monkeypatch,
                                              tmp_path, capsys):
        _fake_ipython(monkeypatch, _Shell())
        magic = _magic(str(tmp_path / "pkg"), 'raise RuntimeError("broken")\n')
        folder, path = _startup(lib, tmp_path)
        lib.write_startup(folder, magic, True)
        ns = _exec_startup(path)
        cap = capsys.readouterr()
        assert cap.out == (
            "dash: " + path + " could not load dash's notebook magics "
            "(RuntimeError); delete that file, or run dash_setup, nonotebook, "
            "to stop it.\n")
        assert "Traceback" not in cap.err and "Traceback" not in cap.out
        assert "dash_magic" not in sys.modules
        assert set(ns) == {"__name__", "__builtins__"}

    def test_stata_notebook_lines(self, lib, ipydir, monkeypatch, tmp_path, capsys):
        folder, path = _startup(lib, tmp_path)
        magic = os.path.join(str(tmp_path), "dash_magic.py")
        rows = [
            ("load", "dash_setup: every new notebook kernel loads %dash and %%dash ("
             + path + ").", "0"),
            ("on", "dash_setup: every new notebook kernel loads %dash and %%dash "
             "with the switch on (" + path + ").", "0"),
            ("remove", "dash_setup: removed " + path
             + "; new notebook kernels no longer load dash.", "0"),
            ("remove", "dash_setup: no dash notebook preference to remove.", "0"),
        ]
        for mode, line, rc in rows:
            sfi = _FakeSfi(monkeypatch, {"nb_magic": magic, "nb_pwd": str(tmp_path),
                                         "nb_mode": mode})
            lib.stata_notebook()
            assert capsys.readouterr().out == line + "\n", mode
            assert sfi.loc["nb_rc"] == rc, mode
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("mine\n")
        for mode in ("load", "on", "remove"):
            sfi = _FakeSfi(monkeypatch, {"nb_magic": magic, "nb_pwd": str(tmp_path),
                                         "nb_mode": mode})
            lib.stata_notebook()
            assert capsys.readouterr().out == (
                "dash_setup: " + path + " was not written by dash_setup; it is left as "
                "it is.\n"), mode
            assert sfi.loc["nb_rc"] == "602", mode
        os.remove(path)
        # An OSError: the profile folder is a file.
        blocker = str(tmp_path / "blocker")
        with open(blocker, "w", encoding="utf-8") as fh:
            fh.write("")
        monkeypatch.setenv("IPYTHONDIR", blocker)
        bad = os.path.join(lib.startup_dir(os.environ), lib.STARTUP_NAME)
        assert bad.startswith(str(tmp_path))
        sfi = _FakeSfi(monkeypatch, {"nb_magic": magic, "nb_pwd": str(tmp_path),
                                     "nb_mode": "load"})
        lib.stata_notebook()
        out = capsys.readouterr().out
        assert out.startswith("dash_setup: could not write " + bad + ": ") and out.endswith(".\n")
        assert out.count("\n") == 1
        assert sfi.loc["nb_rc"] == "603"

    def test_a_relative_path_is_made_absolute(self, lib, ipydir, monkeypatch, tmp_path,
                                              capsys):
        folder, path = _startup(lib, tmp_path)
        _FakeSfi(monkeypatch, {"nb_magic": "dash_magic.py", "nb_pwd": str(tmp_path),
                               "nb_mode": "on"})
        lib.stata_notebook()
        capsys.readouterr()
        with open(path, encoding="utf-8") as fh:
            assert fh.read() == lib.startup_text(
                os.path.join(str(tmp_path), "dash_magic.py"), True, path)


# ---------------------------------------------------------------------------
# NB-9: dash_setup in a kernel installs into the kernel's Python
# ---------------------------------------------------------------------------
_SETUP_ADO = os.path.join(_ROOT, "dash_setup.ado")
_KERNEL = ("// WP-51 NB-9: the kernel's Python",
           "// WP-51 NB-9: end of the kernel's Python")


def _ipython_rows(monkeypatch):
    """(why, install, want): each installs a fake IPython state."""
    def none(m):
        m.delitem(sys.modules, "IPython", raising=False)

    def mod(shell=None, raises=False, getter=True):
        def install(m):
            ip = types.ModuleType("IPython")
            if getter:
                def get_ipython():
                    if raises:
                        raise RuntimeError("no shell")
                    return shell
                ip.get_ipython = get_ipython
            m.setitem(sys.modules, "IPython", ip)
        return install

    return [
        ("no IPython", none, False),
        ("IPython is None", lambda m: m.setitem(sys.modules, "IPython", None), False),
        ("get_ipython() is None", mod(None), False),
        ("a shell without kernel", mod(types.SimpleNamespace()), False),
        ("a shell with kernel", mod(_Shell()), True),
        ("get_ipython raises", mod(_Shell(), raises=True), False),
        ("no get_ipython", mod(getter=False), False),
    ]


class TestKernelInstall:
    def test_in_kernel_agrees_with_the_renderer(self, lib, monkeypatch):
        sys.path.insert(0, _ROOT)
        try:
            import dash_render as dr
        finally:
            sys.path.remove(_ROOT)
        for why, install, want in _ipython_rows(monkeypatch):
            with monkeypatch.context() as m:
                install(m)
                assert dr._dash_nb_kernel() is want, why
                assert lib.in_kernel() is want, why
                assert lib.in_kernel(dict(sys.modules)) is want, why
        assert lib.in_kernel({}) is False

    def test_linked_is_the_kernel_python(self, lib, monkeypatch, tmp_path):
        _FakeSfi(monkeypatch, exec_="/opt/x/bin/python3", pwd=str(tmp_path))
        monkeypatch.delitem(sys.modules, "IPython", raising=False)
        assert lib._linked() == ("/opt/x/bin/python3", "/opt/x/bin/python3")
        _fake_ipython(monkeypatch, _Shell())
        assert lib._linked() == (sys.executable, "/opt/x/bin/python3")
        _FakeSfi(monkeypatch, exec_="", pwd=str(tmp_path))
        assert lib._linked() == (sys.executable, "")

    def test_stata_kernel_line(self, lib, monkeypatch, capsys):
        sfi = _FakeSfi(monkeypatch)
        monkeypatch.delitem(sys.modules, "IPython", raising=False)
        lib.stata_kernel()
        assert capsys.readouterr().out == "" and sfi.loc["ds_kernel"] == "0"
        _fake_ipython(monkeypatch, _Shell())
        lib.stata_kernel()
        assert capsys.readouterr().out == (
            "dash_setup: installing into this notebook's Python, "
            + sys.executable + ".\n")
        assert sfi.loc["ds_kernel"] == "1"

    def test_no_persistent_call(self, lib):
        import inspect
        body = _program_lines(_SETUP_ADO, "dash_setup")
        branch = _between(body, *_KERNEL)
        assert any("stata_kernel()" in ln for ln in branch), branch
        assert any("venv() makes a Python Stata links to" in ln for ln in branch), branch
        texts = ["\n".join(branch)] + [inspect.getsource(f) for f in
                                       (lib.in_kernel, lib.stata_kernel, lib._linked)]
        for text in texts:
            for bad in ("set exec", "perm=True", "graph set", "permanently"):
                assert bad not in text, (bad, text[:200])
