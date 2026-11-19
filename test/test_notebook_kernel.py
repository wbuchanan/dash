"""test/notebook_kernel.py: the isolated kernel the notebook tests run
(WP-51 TL-1, PD-51.10, D-51-02.d/f/g/i).

A test kernel runs on ``.venv-notebook``'s Python from a temp kernelspec
``dash-nb``, read through a ``KernelSpecManager`` that sees the temp
folder alone, never Jupyter's ``python3`` spec.  Its environment keeps
IPython's and Jupyter's folders under the temp folder, so nothing is
written under ``~/.ipython`` or ``~/Library/Jupyter``, and puts stub
``open``/``xdg-open`` programs first on ``PATH`` that record the page and
open nothing.  ``stata_slot`` holds one of ``scripts/stata_slot.sh``'s
three slots; ``isolated_shell`` gives an in-process IPython test a shell
that writes nothing under ``~/.ipython``.  These tests use fakes for
jupyter_client, nbclient, IPython and traitlets, so they run where none is
installed.
"""
import json
import os
import subprocess
import sys
import types

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import notebook_kernel as NK  # noqa: E402

_KEYS = ("IPYTHONDIR", "JUPYTER_RUNTIME_DIR", "JUPYTER_DATA_DIR",
         "JUPYTER_CONFIG_DIR")


def _spec(kernels):
    with open(os.path.join(kernels, "dash-nb", "kernel.json"),
              encoding="utf-8") as fh:
        return json.load(fh)


class TestTheKernelspec:

    def test_it_names_the_venv_and_the_launcher(self, tmp_path):
        py = "/x/.venv-notebook/bin/python"
        kernels = NK.write_kernelspec(str(tmp_path), python=py)
        assert kernels == str(tmp_path / "kernels")
        spec = _spec(kernels)
        assert spec["argv"] == [py, "-m", "ipykernel_launcher", "-f",
                                "{connection_file}"]
        assert spec["language"] == "python"
        assert spec["display_name"] == "dash notebook tests"
        for d in ("bin", "ipython", "runtime", "data", "config"):
            assert (tmp_path / d).is_dir(), d

    def test_the_default_python_is_the_kernel_python(self, tmp_path):
        spec = _spec(NK.write_kernelspec(str(tmp_path)))
        assert spec["argv"][0] == NK.kernel_python()

    def test_its_environment_stays_in_the_temp_folder(self, tmp_path):
        tmp = str(tmp_path)
        env = _spec(NK.write_kernelspec(tmp, python="/x/py",
                                        extra_env={"DASH_X": "1"}))["env"]
        assert env == NK.kernel_env(tmp, {"DASH_X": "1"})
        assert env["STATATMP"] == tmp + "/"
        assert env["dash_nobrowser"] == "1"
        assert env["DASH_X"] == "1"
        assert NK.jupyter_env(tmp) == {
            "IPYTHONDIR": os.path.join(tmp, "ipython"),
            "JUPYTER_RUNTIME_DIR": os.path.join(tmp, "runtime"),
            "JUPYTER_DATA_DIR": os.path.join(tmp, "data"),
            "JUPYTER_CONFIG_DIR": os.path.join(tmp, "config")}
        for k in _KEYS:
            assert env[k].startswith(tmp + os.sep), k
        assert env["PATH"].startswith(os.path.join(tmp, "bin") + os.pathsep)
        for k, v in env.items():
            assert "Library/Jupyter" not in v and "/.ipython" not in v, k

    def test_the_stub_opener_records_and_opens_nothing(self, tmp_path):
        tmp = tmp_path / "k"
        NK.write_kernelspec(str(tmp), python="/x/py")
        for name in ("open", "xdg-open"):
            stub = tmp / "bin" / name
            assert os.access(stub, os.X_OK), name
            lines = stub.read_text().splitlines()
            assert lines[0] == "#!/bin/sh"
            code = [ln for ln in lines[1:] if not ln.startswith("#")]
            assert code == ["printf '%%s\\n' \"$*\" >> '%s'"
                            % (tmp / "opened.log")]
        r = subprocess.run(["sh", str(tmp / "bin" / "open"), "a", "b"],
                           capture_output=True, text=True, timeout=30)
        assert r.returncode == 0, r.stderr
        assert NK.opened_pages(str(tmp)) == ["a b"]
        empty = tmp_path / "empty"
        empty.mkdir()
        assert NK.opened_pages(str(empty)) == []


class TestThePython:

    @pytest.mark.parametrize("exe,venv", [
        ("/a/.venv-notebook/bin/python", True),
        ("/opt/homebrew/bin/python3.14", False),
        ("/a/.venv-notebooks/bin/python", False),
    ])
    def test_a_notebook_venv_runs_its_own_kernel(self, monkeypatch, exe,
                                                 venv):
        monkeypatch.setattr(sys, "executable", exe)
        assert NK.kernel_python() == (exe if venv else NK.VENV_PYTHON)
        assert NK.VENV_PYTHON == os.path.join(
            NK.REPO, ".venv-notebook", "bin", "python")


def _fake(monkeypatch, name, **attrs):
    mod = types.ModuleType(name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    monkeypatch.setitem(sys.modules, name, mod)
    return mod


class TestTheManager:

    def test_it_reads_only_the_temp_kernelspec(self, tmp_path, monkeypatch):
        seen = {}

        class KernelSpecManager:
            def __init__(self, **kw):
                seen["ksm"] = kw

        class KernelManager:
            def __init__(self, **kw):
                seen["km"] = kw

        _fake(monkeypatch, "jupyter_client")
        _fake(monkeypatch, "jupyter_client.kernelspec",
              KernelSpecManager=KernelSpecManager)
        _fake(monkeypatch, "jupyter_client.manager",
              KernelManager=KernelManager)
        km = NK.kernel_manager(str(tmp_path))
        assert isinstance(km, KernelManager)
        assert seen["ksm"] == {"kernel_dirs": [str(tmp_path / "kernels")]}
        assert seen["km"]["kernel_name"] == "dash-nb" == NK.KERNEL_NAME
        assert isinstance(seen["km"]["kernel_spec_manager"],
                          KernelSpecManager)
        connection = seen["km"]["connection_file"]
        assert os.path.dirname(connection) == str(tmp_path / "runtime")
        assert os.path.basename(connection).startswith("kernel-")
        assert connection.endswith(".json")
        NK.kernel_manager(str(tmp_path))
        assert seen["km"]["connection_file"] != connection


class TestTheRun:

    @pytest.mark.parametrize("before", [None, "/elsewhere/runtime"])
    def test_it_runs_the_client_isolated_and_restores(self, tmp_path,
                                                      monkeypatch, before):
        if before is None:
            monkeypatch.delenv("JUPYTER_RUNTIME_DIR", raising=False)
        else:
            monkeypatch.setenv("JUPYTER_RUNTIME_DIR", before)
        environ = dict(os.environ)
        seen = {}
        km = object()
        monkeypatch.setattr(NK, "kernel_manager",
                            lambda tmp: seen.setdefault("km_tmp", tmp) and km)

        class NotebookClient:
            def __init__(self, nb, **kw):
                seen["nb"], seen["kw"] = nb, kw

            def execute(self):
                seen["env"] = {k: os.environ.get(k) for k in _KEYS}
                return "executed"

        _fake(monkeypatch, "nbclient", NotebookClient=NotebookClient)
        tmp = str(tmp_path)
        nb = {"cells": []}
        got = NK.run_notebook(nb, tmp, cwd="/some/cwd")
        assert got == "executed"
        assert seen["nb"] is nb and seen["km_tmp"] == tmp
        assert seen["env"] == NK.jupyter_env(tmp)
        assert seen["env"]["JUPYTER_RUNTIME_DIR"].startswith(tmp + os.sep)
        kw = seen["kw"]
        assert kw["km"] is km
        assert kw["allow_errors"] is True and kw["timeout"] == 600
        assert kw["startup_timeout"] == 120
        assert kw["resources"] == {"metadata": {"path": "/some/cwd"}}
        assert (tmp_path / "kernels" / "dash-nb" / "kernel.json").is_file()
        assert dict(os.environ) == environ
        NK.run_notebook(nb, tmp, timeout=5, allow_errors=False)
        assert seen["kw"]["resources"] == {"metadata": {"path": tmp}}
        assert seen["kw"]["timeout"] == 5
        assert seen["kw"]["allow_errors"] is False
        assert dict(os.environ) == environ

    def test_it_restores_after_an_error(self, tmp_path, monkeypatch):
        monkeypatch.delenv("JUPYTER_DATA_DIR", raising=False)
        environ = dict(os.environ)
        monkeypatch.setattr(NK, "kernel_manager", lambda tmp: None)

        class NotebookClient:
            def __init__(self, nb, **kw):
                pass

            def execute(self):
                raise RuntimeError("the kernel died")

        _fake(monkeypatch, "nbclient", NotebookClient=NotebookClient)
        with pytest.raises(RuntimeError, match="the kernel died"):
            NK.run_notebook({}, str(tmp_path))
        assert dict(os.environ) == environ


class TestTheSlot:

    def test_it_takes_a_free_slot_and_frees_it(self, tmp_path):
        dirs = tuple(str(tmp_path / ("slot-%d.d" % n)) for n in (1, 2, 3))
        os.mkdir(dirs[0])
        with NK.stata_slot(dirs, poll=0.05, timeout=5) as held:
            assert held == dirs[1]
            assert os.path.isdir(dirs[1])
        assert not os.path.exists(dirs[1])
        assert os.path.isdir(dirs[0]) and not os.path.exists(dirs[2])

    def test_it_gives_up_when_none_is_free(self, tmp_path):
        dirs = tuple(str(tmp_path / ("slot-%d.d" % n)) for n in (1, 2, 3))
        for d in dirs:
            os.mkdir(d)
        with pytest.raises(TimeoutError) as e:
            with NK.stata_slot(dirs, poll=0.05, timeout=0.2):
                pass
        assert str(e.value) == "no Stata slot is free: %s" % ", ".join(dirs)
        assert all(os.path.isdir(d) for d in dirs)

    def test_the_slots_are_stata_slot_shs(self):
        assert NK.SLOT_DIRS == ("/tmp/dash-stata-slot-1.d",
                                "/tmp/dash-stata-slot-2.d",
                                "/tmp/dash-stata-slot-3.d")
        with open(os.path.join(NK.REPO, "scripts", "stata_slot.sh"),
                  encoding="utf-8") as fh:
            assert 'mkdir "/tmp/dash-stata-slot-$n.d"' in fh.read()


@pytest.fixture
def fake_ipython(monkeypatch):
    """Fake IPython and traitlets modules: an InteractiveShell that records
    its clear_instance() calls, the config given to instance() and
    IPYTHONDIR at that moment."""
    calls = []

    class InteractiveShell:
        @classmethod
        def clear_instance(cls):
            calls.append("clear")

        @classmethod
        def instance(cls, config=None):
            calls.append(("instance", config, os.environ.get("IPYTHONDIR")))
            return "shell"

    class Config(dict):
        pass

    for name in ("IPython", "IPython.core", "traitlets"):
        _fake(monkeypatch, name)
    _fake(monkeypatch, "IPython.core.interactiveshell",
          InteractiveShell=InteractiveShell)
    _fake(monkeypatch, "traitlets.config", Config=Config)
    return calls, Config


class TestTheShell:

    @pytest.mark.parametrize("before", [None, "/elsewhere/ipython"])
    def test_it_isolates_and_clears(self, tmp_path, monkeypatch,
                                    fake_ipython, before):
        if before is None:
            monkeypatch.delenv("IPYTHONDIR", raising=False)
        else:
            monkeypatch.setenv("IPYTHONDIR", before)
        calls, Config = fake_ipython
        with NK.isolated_shell(str(tmp_path),
                               {"InteractiveShell": {"colors": "nocolor"},
                                "HistoryManager": {"x": 1}}) as shell:
            assert shell == "shell"
            assert calls[0] == "clear" and len(calls) == 2
        assert calls[2:] == ["clear"]
        _, config, ipdir = calls[1]
        assert ipdir == str(tmp_path / "ipython")
        assert (tmp_path / "ipython").is_dir()
        assert isinstance(config, Config)
        assert config["HistoryManager"]["enabled"] is False
        assert config["HistoryManager"]["x"] == 1
        assert config["InteractiveShell"]["colors"] == "nocolor"
        assert os.environ.get("IPYTHONDIR") == before

    def test_it_restores_after_an_error(self, tmp_path, monkeypatch,
                                        fake_ipython):
        monkeypatch.setenv("IPYTHONDIR", "/elsewhere/ipython")
        calls, _ = fake_ipython
        with pytest.raises(ValueError, match="in the cell"):
            with NK.isolated_shell(str(tmp_path)):
                raise ValueError("in the cell")
        assert calls[0] == "clear" and calls[-1] == "clear"
        assert len(calls) == 3
        assert calls[1][1] == {"HistoryManager": {"enabled": False}}
        assert os.environ["IPYTHONDIR"] == "/elsewhere/ipython"
