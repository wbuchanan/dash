"""An isolated Jupyter kernel for the notebook tests (WP-51 PD-51.10, TL-1).

Every notebook test, and the guide's notebook page builder, runs its
kernel through this module, never through Jupyter's own ``python3``
kernelspec (here it points at another Python):

* ``write_kernelspec`` writes a temp kernelspec ``dash-nb`` whose argv is
  ``[<.venv-notebook's python>, -m, ipykernel_launcher, -f,
  {connection_file}]``, and ``kernel_manager`` reads it through a
  ``KernelSpecManager(kernel_dirs=[<tmp>/kernels])``, which sees nothing
  else.
* The kernel's environment sets ``STATATMP=<tmp>/`` (trailing slash),
  ``dash_nobrowser`` and ``IPYTHONDIR``, ``JUPYTER_RUNTIME_DIR``,
  ``JUPYTER_DATA_DIR`` and ``JUPYTER_CONFIG_DIR`` under ``<tmp>``;
  ``run_notebook`` sets the same four in this process while it runs (the
  connection file is written under ``jupyter_runtime_dir()``) and restores
  them after.  ``<tmp>/bin`` comes first on the kernel's ``PATH``, with
  ``open`` and ``xdg-open`` stubs that record the page dash asked to open
  in ``<tmp>/opened.log`` and open nothing (``opened_pages``).
* So nothing is written under ``~/Library/Jupyter`` or ``~/.ipython``.

``nb`` is an nbformat notebook; its first Stata cell sets ``global
dash_nobrowser 1`` (dash reads the global, not the environment).  A test
whose kernel runs Stata holds one of ``scripts/stata_slot.sh``'s three
slots with ``stata_slot()``.  An in-process IPython test takes its shell
from ``isolated_shell(tmp)``: ``InteractiveShell.instance()`` with no
settings would create ``~/.ipython/profile_default`` and its history
database, and leave its singleton to the next caller (R1-6).

Only the standard library is imported here at module level; jupyter_client,
nbclient and IPython are imported by the functions that use them.
"""
import contextlib
import json
import os
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
#: The project's notebook environment, built on Stata's Python.
VENV_PYTHON = os.path.join(REPO, ".venv-notebook", "bin", "python")
#: pystata's folder, which a kernel's first cell adds to sys.path.
STATA_UTILITIES = os.environ.get("DASH_STATA_UTILITIES",
                                 "/Applications/StataNow/utilities")
KERNEL_NAME = "dash-nb"
#: scripts/stata_slot.sh's three slots.
SLOT_DIRS = tuple("/tmp/dash-stata-slot-%d.d" % n for n in (1, 2, 3))

_STUB = ("#!/bin/sh\n"
         "# test/notebook_kernel.py: opens nothing; records the\n"
         "# page dash asked to open.\n"
         "printf '%%s\\n' \"$*\" >> '%s'\n")


def _tmp(tmp):
    return os.path.abspath(str(tmp))


def kernel_python():
    """The kernel's Python: this process's when it runs from a folder named
    .venv-notebook (make test-notebook, also from a worktree given NB_PY),
    else this checkout's .venv-notebook (D-51-02.d)."""
    if ".venv-notebook" in sys.executable.split(os.sep):
        return sys.executable
    return VENV_PYTHON


def jupyter_env(tmp):
    """IPython's and Jupyter's folders under *tmp*."""
    tmp = _tmp(tmp)
    return {"IPYTHONDIR": os.path.join(tmp, "ipython"),
            "JUPYTER_RUNTIME_DIR": os.path.join(tmp, "runtime"),
            "JUPYTER_DATA_DIR": os.path.join(tmp, "data"),
            "JUPYTER_CONFIG_DIR": os.path.join(tmp, "config")}


def kernel_env(tmp, extra=None):
    """The kernel's environment: ``jupyter_env``, STATATMP=<tmp>/,
    dash_nobrowser, <tmp>/bin first on PATH, then *extra*."""
    tmp = _tmp(tmp)
    env = jupyter_env(tmp)
    env.update({"STATATMP": os.path.join(tmp, ""),
                "dash_nobrowser": "1",
                "PATH": os.path.join(tmp, "bin") + os.pathsep
                + os.environ.get("PATH", os.defpath)})
    env.update(extra or {})
    return env


def write_kernelspec(tmp, python=None, extra_env=None):
    """Write the kernelspec ``dash-nb`` and the stub openers under *tmp*,
    and make the folders ``jupyter_env`` names; returns <tmp>/kernels."""
    tmp = _tmp(tmp)
    kernels = os.path.join(tmp, "kernels")
    for d in [os.path.join(kernels, KERNEL_NAME), os.path.join(tmp, "bin")] \
            + list(jupyter_env(tmp).values()):
        os.makedirs(d, exist_ok=True)
    spec = {"argv": [python or kernel_python(), "-m", "ipykernel_launcher",
                     "-f", "{connection_file}"],
            "display_name": "dash notebook tests",
            "language": "python",
            "env": kernel_env(tmp, extra_env)}
    with open(os.path.join(kernels, KERNEL_NAME, "kernel.json"), "w",
              encoding="utf-8") as fh:
        json.dump(spec, fh, indent=1, sort_keys=True)
    log = os.path.join(tmp, "opened.log").replace("'", "'\\''")
    for name in ("open", "xdg-open"):
        path = os.path.join(tmp, "bin", name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(_STUB % log)
        os.chmod(path, 0o755)
    return kernels


def kernel_manager(tmp):
    """A KernelManager for ``dash-nb`` that reads <tmp>/kernels alone and
    writes its connection file under <tmp>/runtime (a KernelManager given
    none writes it with tempfile.mkstemp, in the system's temp folder)."""
    import uuid

    from jupyter_client.kernelspec import KernelSpecManager
    from jupyter_client.manager import KernelManager
    tmp = _tmp(tmp)
    ksm = KernelSpecManager(kernel_dirs=[os.path.join(tmp, "kernels")])
    connection = os.path.join(tmp, "runtime", "kernel-%s.json" % uuid.uuid4())
    return KernelManager(kernel_name=KERNEL_NAME, kernel_spec_manager=ksm,
                         connection_file=connection)


def run_notebook(nb, tmp, *, cwd=None, timeout=600, allow_errors=True):
    """Execute *nb* on the ``dash-nb`` kernel (written when missing) from
    *cwd* (default *tmp*), with ``jupyter_env(tmp)`` set in this process for
    the run and restored after; returns the executed notebook."""
    tmp = _tmp(tmp)
    if not os.path.isdir(os.path.join(tmp, "kernels", KERNEL_NAME)):
        write_kernelspec(tmp)
    env = jupyter_env(tmp)
    saved = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        import nbclient
        client = nbclient.NotebookClient(
            nb, km=kernel_manager(tmp), timeout=timeout, startup_timeout=120,
            allow_errors=allow_errors,
            resources={"metadata": {"path": cwd or tmp}})
        return client.execute()
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def opened_pages(tmp):
    """The pages the stub openers were asked to open, one per call."""
    try:
        with open(os.path.join(_tmp(tmp), "opened.log"),
                  encoding="utf-8") as fh:
            return fh.read().splitlines()
    except FileNotFoundError:
        return []


@contextlib.contextmanager
def stata_slot(dirs=SLOT_DIRS, poll=5.0, timeout=None):
    """Hold one of scripts/stata_slot.sh's slots while the block runs: the
    first of *dirs* that ``os.mkdir`` makes, removed after; every *poll*
    seconds a new round, and TimeoutError after *timeout* seconds
    (D-51-02.g).  Yields the folder held."""
    start = time.monotonic()
    while True:
        for d in dirs:
            try:
                os.mkdir(d)
            except FileExistsError:
                continue
            try:
                yield d
            finally:
                try:
                    os.rmdir(d)
                except FileNotFoundError:
                    pass
            return
        if timeout is not None and time.monotonic() - start >= timeout:
            raise TimeoutError("no Stata slot is free: %s" % ", ".join(dirs))
        time.sleep(poll)


@contextlib.contextmanager
def isolated_shell(tmp, config=None):
    """An in-process IPython shell that writes nothing under ~/.ipython
    (D-51-02.i, R1-6): IPYTHONDIR=<tmp>/ipython while it is open, history
    off, *config* ({section: {name: value}}) merged in, and the
    InteractiveShell singleton cleared before and after; IPYTHONDIR (or its
    absence) is restored."""
    from IPython.core.interactiveshell import InteractiveShell
    from traitlets.config import Config
    saved = os.environ.get("IPYTHONDIR")
    ipdir = os.path.join(_tmp(tmp), "ipython")
    os.makedirs(ipdir, exist_ok=True)
    os.environ["IPYTHONDIR"] = ipdir
    try:
        InteractiveShell.clear_instance()
        merged = {"HistoryManager": {"enabled": False}}
        for section, values in (config or {}).items():
            merged.setdefault(section, {}).update(values)
        c = Config(merged)
        yield InteractiveShell.instance(config=c)
    finally:
        InteractiveShell.clear_instance()
        if saved is None:
            os.environ.pop("IPYTHONDIR", None)
        else:
            os.environ["IPYTHONDIR"] = saved
