"""WP-51 NB-7, NB-8, NB-9: loading dash's notebook magics.

* NB-7: ``dash notebook [, on]`` loads ``dash_magic.py`` by path in a
  Jupyter kernel (dash.ado ``_dash_notebook``).  The tests run dash.ado's
  own ``python:`` lines, read between their marker comments, in one dict
  holding the fakes: a fake ``sfi.Macro``, a fake ``IPython`` whose
  ``get_ipython()`` returns a recording shell, and a fake ``dash_magic.py``
  written to a temp folder (section 51-06, "TDD test stubs").

Fakes only, installed with ``monkeypatch``; no IPython and no Stata are
needed, so this runs in every tier (PD-51.9).
"""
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
