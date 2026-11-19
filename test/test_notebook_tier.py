"""The notebook test tier (WP-51 TL-1, PD-51.9): the guard, the make target
and CI's step.

``make test-notebook`` runs the tests marked ``notebook`` (IPython, no
Stata) and ``notebook_e2e`` (a kernel on ``.venv-notebook``) under the
project's ``.venv-notebook``, built on Stata's Python.
``scripts/notebook_python.sh`` refuses a missing environment, a folder that
is no venv, and a venv built on another Python, each with exit 2 and a
message naming the folder and the command that builds it.  The release
tier runs it (P4-21), and CI runs the IPython tests once, on shard 1,
with IPython pinned to 9.7 (P4-22).
"""
import os
import re
import subprocess

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_GUARD = os.path.join(_ROOT, "scripts", "notebook_python.sh")
_BUILD = ("/opt/anaconda3/bin/python3 -m venv --system-site-packages "
          "--without-pip")


def _read(*parts):
    with open(os.path.join(_ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def _guard(*args):
    return subprocess.run(["sh", _GUARD, *args], capture_output=True,
                          text=True, timeout=30)


def _venv(tmp_path, home=None, cfg=True):
    """A stand-in venv at <tmp>/v: an executable bin/python stub, and a
    pyvenv.cfg naming *home* when *cfg*."""
    venv = tmp_path / "v"
    (venv / "bin").mkdir(parents=True)
    py = venv / "bin" / "python"
    py.write_text("#!/bin/sh\nexit 0\n")
    py.chmod(0o755)
    if cfg:
        (venv / "pyvenv.cfg").write_text(
            "home = %s\ninclude-system-site-packages = true\n"
            "version = 3.13.9\n" % home)
    return venv, py


class TestTheGuard:

    def test_a_missing_environment_is_refused(self, tmp_path):
        py = tmp_path / "v" / "bin" / "python"
        r = _guard(str(py))
        assert r.returncode == 2, r.stdout + r.stderr
        assert r.stdout == ""
        assert r.stderr == ("make test-notebook: %s is missing; build it "
                            "with %s %s\n" % (py, _BUILD, tmp_path / "v"))

    def test_a_folder_that_is_no_venv_is_refused(self, tmp_path):
        venv, py = _venv(tmp_path, cfg=False)
        r = _guard(str(py))
        assert r.returncode == 2, r.stdout + r.stderr
        assert r.stderr == (
            "make test-notebook: %s/pyvenv.cfg is missing, so %s is not a "
            "venv; rebuild it with %s --clear %s\n"
            % (venv, venv, _BUILD, venv))

    def test_a_venv_on_another_python_is_refused(self, tmp_path):
        venv, py = _venv(tmp_path, home="/opt/homebrew/bin")
        r = _guard(str(py))
        assert r.returncode == 2, r.stdout + r.stderr
        assert r.stderr == (
            "make test-notebook: %s is built on /opt/homebrew/bin, not "
            "/opt/anaconda3/bin (Stata's Python); rebuild it with %s "
            "--clear %s\n" % (venv, _BUILD, venv))

    def test_a_venv_naming_no_home_is_refused(self, tmp_path):
        venv, py = _venv(tmp_path)
        (venv / "pyvenv.cfg").write_text("version = 3.13.9\n")
        r = _guard(str(py))
        assert r.returncode == 2, r.stdout + r.stderr
        assert "is built on an unknown Python, not /opt/anaconda3/bin" \
            in r.stderr

    def test_the_right_venv_is_named(self, tmp_path):
        venv, py = _venv(tmp_path, home="/opt/anaconda3/bin")
        r = _guard(str(py))
        assert r.returncode == 0, r.stdout + r.stderr
        assert r.stdout == "%s\n" % py
        assert r.stderr == ""

    def test_the_default_is_the_repositorys_venv(self):
        sh = _read("scripts", "notebook_python.sh")
        assert 'py="${1:-$REPO/.venv-notebook/bin/python}"' in sh
        assert 'want="/opt/anaconda3/bin"' in sh


def _recipe(mk, target):
    m = re.search(r"^%s:[^\n]*\n((?:\t[^\n]*\n?)+)" % re.escape(target),
                  mk, re.M)
    assert m, target
    return m.group(1)


class TestTheMakefile:

    def test_the_target_checks_then_runs_both_marks(self):
        mk = _read("Makefile")
        above = mk.split("\ntest-notebook:", 1)[0].rsplit("\n", 1)[-1]
        assert above == "NB_PY := $(CURDIR)/.venv-notebook/bin/python"
        recipe = _recipe(mk, "test-notebook")
        guard = "sh scripts/notebook_python.sh '$(NB_PY)'"
        assert guard in recipe
        assert recipe.index(guard) < recipe.index("|| exit 2") \
            < recipe.index("-m pytest")
        assert "DASH_NOTEBOOK=1 DASH_STRICT=1 DASH_BASELINE=stata" in recipe
        assert '-m pytest test/ -m "notebook or notebook_e2e" -n 0' in recipe
        phony = [ln for ln in mk.splitlines() if ln.startswith(".PHONY:")]
        assert phony and "test-notebook" in phony[0].split()
        assert re.search(r'^\t@echo "make test-notebook  the notebook tier',
                         _recipe(mk, "help"), re.M)

    def test_the_release_tier_runs_the_notebook_tier(self):
        mk = _read("Makefile")
        release = [ln for ln in mk.splitlines()
                   if ln.startswith("release:") and "=" not in ln]
        assert release == [
            "release: check test-batch test-release test-notebook gate"]


def _steps(wf):
    """The steps of the workflow's test job, each as its text."""
    job = wf.split("\n  test:\n", 1)[1].split("\n  lint:\n", 1)[0]
    body = job.split("\n    steps:\n", 1)[1]
    return ["      - " + s for s in re.split(r"(?m)^      - ", body)[1:]]


class TestTheWorkflow:

    def test_the_notebook_step_runs_once_after_test_dev(self):
        steps = _steps(_read(".github", "workflows", "test.yml"))
        names = [re.search(r"name: (.*)", s).group(1) if "name:" in s
                 else None for s in steps]
        dev = names.index("make test-dev")
        nb = names.index("notebook tier (IPython, no Stata)")
        assert nb == dev + 1
        step = steps[nb]
        assert re.search(r"^        if: matrix\.shard == 1$", step, re.M)
        assert re.search(r'^          DASH_SHARD: ""$', step, re.M)
        installs = re.findall(r"pip install (.*)", step)
        assert installs == ['"ipython==9.7.*"']
        assert ('DASH_NOTEBOOK=1 python -m pytest test/ -m '
                '"notebook and not notebook_e2e"') in step
        install = steps[names.index("Install the development dependencies")]
        assert names.index("Install the development dependencies") < dev
        assert "ipython" not in install.lower()
