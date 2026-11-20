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
* ``jupyter_server`` runs JupyterLab and Notebook 7 for the front-end
  check (WP-51 TL-3), only as index Q-9 allows: bound to 127.0.0.1 with a
  random token, rooted in a fresh folder holding only the given
  notebooks, with ``jupyter_env``'s folders and the ``dash-nb`` kernelspec
  in its data folder, shut down and its folder deleted on exit.
* ``merge_streams`` merges a cell's consecutive stream outputs of one
  name, as Jupyter's own saves do, and ``write_executed`` writes an
  executed notebook so (index Q-11): JupyterLab 4.4.7 shows a cell's
  frames twice when it loads a file whose cell has two or more
  consecutive ``stdout`` outputs before them.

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


def merge_streams(nb):
    """Merge each cell's consecutive stream outputs of one name into the
    first of them, in place, as JupyterLab and Notebook 7 hold a cell's
    output while it runs and so save it (WP-51 Q-11); returns *nb*.  A
    stream after any other output, or of another name, starts a new one.
    *nb* is an nbformat notebook or a plain dict; a stream's ``text`` may
    be a string or a list of strings, and the merged one is a string."""
    def _join(v):
        return "".join(v) if isinstance(v, list) else str(v)

    for cell in nb["cells"]:
        outs = cell.get("outputs")
        if not outs:
            continue
        merged = []
        for o in outs:
            last = merged[-1] if merged else None
            if o.get("output_type") == "stream" and last is not None and \
                    last.get("output_type") == "stream" and \
                    last.get("name") == o.get("name"):
                last["text"] = _join(last["text"]) + _join(o["text"])
            else:
                merged.append(o)
        cell["outputs"] = merged
    return nb


def write_executed(nb, path):
    """Write the executed notebook *nb* to *path* with its streams merged
    (``merge_streams``, on a copy), as every executed copy dash's tooling
    keeps is written; returns *path*."""
    import copy

    import nbformat
    nbformat.write(merge_streams(copy.deepcopy(nb)), path)
    return path


#: The command-line settings of the front-end check's server (index Q-9);
#: the address, the port, the token and the root are added per run.  The
#: notebook extension serves Notebook 7's pages beside JupyterLab's; no
#: terminal is served; dash-nb is the only kernel.
_SERVER_FLAGS = (
    "--no-browser",
    "--ServerApp.allow_remote_access=False",
    "--ServerApp.port_retries=0",
    "--ServerApp.terminals_enabled=False",
    "--ServerApp.jpserver_extensions={'jupyterlab': True, "
    "'notebook': True}",
    "--LabApp.expose_app_in_browser=True",
    "--JupyterNotebookApp.expose_app_in_browser=True",
    "--KernelSpecManager.ensure_native_kernel=False",
    "--KernelSpecManager.allowed_kernelspecs=['%s']" % KERNEL_NAME,
)
#: Variables a user's environment may hold that would point the server
#: at their own Jupyter settings or modules; the server runs without them.
_SERVER_UNSET = ("JUPYTER_CONFIG_PATH", "JUPYTER_PREFER_ENV_PATH",
                 "JUPYTER_TOKEN", "JUPYTER_PLATFORM_DIRS", "PYTHONPATH")


def venv_base(python):
    """The installation the venv *python* was built on: its pyvenv.cfg's
    ``home`` folder's parent (``/opt/anaconda3`` for ``.venv-notebook``);
    for a Python that is no venv, the folder above its ``bin``."""
    bindir = os.path.dirname(os.path.abspath(python))
    try:
        with open(os.path.join(os.path.dirname(bindir), "pyvenv.cfg"),
                  encoding="utf-8") as fh:
            for line in fh:
                key, _sep, value = line.partition("=")
                if key.strip() == "home" and value.strip():
                    return os.path.dirname(value.strip())
    except OSError:
        pass
    return os.path.dirname(bindir)


def jupyter_server_argv(python, port, token, root):
    """The server's command (index Q-9): *python* runs JupyterLab's own
    module -- what ``python -m jupyter lab`` names, without the
    ``jupyter`` launcher's search of ``PATH`` for a ``jupyter-lab`` script
    of another Python -- bound to 127.0.0.1 at *port*, *token* required,
    rooted at *root*, remote access refused, the front-ends' application
    objects exposed to the page (``window.jupyterapp``)."""
    return [python, "-m", "jupyterlab",
            "--ServerApp.ip=127.0.0.1", "--ServerApp.port=%d" % int(port),
            "--IdentityProvider.token=%s" % token,
            "--ServerApp.root_dir=%s" % root, *_SERVER_FLAGS]


def jupyter_server_env(tmp, python, environ=None):
    """The server's environment: *environ* (default ``os.environ``)
    without ``_SERVER_UNSET``, with ``jupyter_env(tmp)``'s folders, and
    JupyterLab's application and the shared Jupyter files read from the
    installation *python*'s venv was built on (a venv holds neither)."""
    base = venv_base(python)
    env = {k: v for k, v in (os.environ if environ is None
                             else environ).items()
           if k not in _SERVER_UNSET}
    env.update(jupyter_env(tmp))
    env["JUPYTERLAB_DIR"] = os.path.join(base, "share", "jupyter", "lab")
    env["JUPYTER_PATH"] = os.path.join(base, "share", "jupyter")
    return env


def _free_port():
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]
    finally:
        s.close()


def server_call(base, token, path, method="GET", timeout=5):
    """One request to the server at *base* (never through a proxy), its
    token in the header; returns the parsed JSON answer, or None when the
    answer has no body."""
    import urllib.request
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(
        base + path, method=method, data=b"" if method != "GET" else None,
        headers={"Authorization": "token " + token})
    with opener.open(req, timeout=timeout) as r:
        body = r.read()
    return json.loads(body) if body.strip() else None


@contextlib.contextmanager
def jupyter_server(tmp, notebooks, *, python=None, timeout=90):
    """A JupyterLab and Notebook 7 server for the front-end check (WP-51
    TL-3, index Q-9), yielding ``(base_url, token, root)``.

    *notebooks* is a list of paths, each copied in, or a dict
    ``{name: text}``, each written.  The root is a fresh folder under
    *tmp* holding only them; the server reads its settings from
    ``jupyter_env(tmp)``'s folders, whose data folder carries the
    ``dash-nb`` kernelspec (``write_kernelspec``), so a notebook naming it
    runs on the project's kernel.  It listens on 127.0.0.1 alone, at a
    free port, with a random token; its log is ``<tmp>/server.log``.  On
    exit its kernels and the server are shut down (killed if the server
    does not stop) and the root is deleted."""
    import secrets
    import shutil
    import subprocess
    import tempfile
    tmp = _tmp(tmp)
    python = python or kernel_python()
    kernels = write_kernelspec(tmp, python=python)
    shutil.copytree(os.path.join(kernels, KERNEL_NAME),
                    os.path.join(jupyter_env(tmp)["JUPYTER_DATA_DIR"],
                                 "kernels", KERNEL_NAME),
                    dirs_exist_ok=True)
    root = tempfile.mkdtemp(prefix="root-", dir=tmp)
    proc = log = None
    base = token = ""
    try:
        if isinstance(notebooks, dict):
            for name, body in notebooks.items():
                with open(os.path.join(root, os.path.basename(name)), "w",
                          encoding="utf-8") as fh:
                    fh.write(body)
        else:
            for path in notebooks:
                shutil.copy(path, os.path.join(root, os.path.basename(path)))
        port = _free_port()
        token = secrets.token_hex(24)
        base = "http://127.0.0.1:%d/" % port
        log = open(os.path.join(tmp, "server.log"), "ab")
        proc = subprocess.Popen(
            jupyter_server_argv(python, port, token, root),
            env=jupyter_server_env(tmp, python), cwd=root,
            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        end = time.monotonic() + timeout
        while True:
            if proc.poll() is not None:
                raise RuntimeError("the Jupyter server stopped (rc %s); see "
                                   "%s" % (proc.returncode, log.name))
            try:
                server_call(base, token, "api/status")
                break
            except OSError:
                if time.monotonic() > end:
                    raise RuntimeError("the Jupyter server did not answer "
                                       "in %d s; see %s" % (timeout,
                                                            log.name))
                time.sleep(0.25)
        yield base, token, root
    finally:
        if proc is not None:
            if proc.poll() is None:
                try:
                    server_call(base, token, "api/shutdown", "POST")
                except OSError:
                    pass
                try:
                    proc.wait(30)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(10)
        if log is not None:
            log.close()
        shutil.rmtree(root, True)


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
