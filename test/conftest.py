"""
conftest.py — Shared pytest fixtures for the dash test suite.

Centralises commonly-used fixtures so individual test files don't each
define their own copy of auto_df, make_spec, make_dr, etc.
"""
import os

# numpy's BLAS on one thread per test process, set before anything imports
# numpy; xdist workers and subprocesses inherit it (test_blas_threads.py).
# Stata's Python links OpenBLAS, which opened a 12-thread pool in each of
# the 8 workers: the four contour files took 175 s of wall at -n 8, 12 s
# with one thread (WP-50 50-03, 13nov2026).
for _var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
             "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_var, "1")
del _var

import __future__
import contextlib
import functools
import importlib.util
import itertools
import sys
import os
import json
import re
import symtable
import tempfile
import time
import types
import warnings
from pathlib import Path

try:
    import fcntl
except ImportError:          # Windows: no advisory locks, no guard
    fcntl = None

import numpy as np
import pandas as pd
import pytest

# The helper modules (test/<x>_helpers.py) hold assertions that test files
# held before ARCH-6: pytest rewrites theirs as it rewrites a test file's,
# so a failure there still shows the values compared.
pytest.register_assert_rewrite(*sorted(
    _fn[:-3] for _fn in os.listdir(os.path.dirname(os.path.abspath(__file__)))
    if _fn.endswith("_helpers.py") and not _fn.startswith("test_")))

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
# memory_guard and the other helpers beside this file.
if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def _cache_rewrites(folder):
    """While the test modules are collected, let pytest keep its rewritten
    modules (assertion rewriting) in *folder*: with PYTHONDONTWRITEBYTECODE
    set, as in the agents' shells, every worker re-parsed and rewrote all
    of them on every run, about half of the 19 s a worker spent collecting
    (02nov2026).  Only where bytecode is off; returns the settings
    ``_stop_caching_rewrites`` restores, or None."""
    if not sys.dont_write_bytecode:
        return None
    saved = (sys.dont_write_bytecode, sys.pycache_prefix)
    sys.pycache_prefix = folder
    sys.dont_write_bytecode = False
    return saved


def _stop_caching_rewrites(saved):
    """Put back what ``_cache_rewrites`` changed, before any test runs: a
    test that writes a module and imports it (two of the same size in one
    second once replayed a stale cache, test_server_build_options) must
    import its text, never a cache."""
    if saved is not None:
        sys.dont_write_bytecode, sys.pycache_prefix = saved


_REWRITES_SAVED = _cache_rewrites(os.path.join(
    os.environ.get("TMPDIR") or tempfile.gettempdir(), "dash_pytest_pyc"))


def pytest_collection_finish(session):
    _stop_caching_rewrites(_REWRITES_SAVED)



# Every temporary file the suite makes goes to one folder per test process
# (each xdist worker and the controller), removed when the process ends.
# Dozens of modules call tempfile.mkdtemp at import or per test and never
# remove the folder; before this, each full run left 15-20 GB in the
# system temporary directory and filled the disk (18oct2026).  TMPDIR is
# set too, so served apps, Stata-free subprocesses and headless Chrome
# write there as well.  A folder an interrupted run left behind is swept
# once it is a day old.
_TMP_PREFIX = "dash_pytest_"


def _remove_tmp(path):
    import shutil
    shutil.rmtree(path, ignore_errors=True)


def _sweep_stale_tmp(root, age=86400):
    now = time.time()
    try:
        names = os.listdir(root)
    except OSError:
        return
    for name in names:
        p = os.path.join(root, name)
        try:
            if (name.startswith(_TMP_PREFIX) and os.path.isdir(p)
                    and now - os.stat(p).st_mtime > age):
                _remove_tmp(p)
        except OSError:
            pass


def _use_process_tmp():
    import atexit
    root = tempfile.gettempdir()
    _sweep_stale_tmp(root)
    d = tempfile.mkdtemp(prefix=_TMP_PREFIX, dir=root)
    os.environ["TMPDIR"] = d
    tempfile.tempdir = d
    atexit.register(_remove_tmp, d)


if not os.path.basename(tempfile.gettempdir()).startswith(_TMP_PREFIX):
    _use_process_tmp()

from bokeh.models import ColumnDataSource
from bokeh.plotting import figure

from dash_render import DashRenderer, GlyphMapper, OptionTranslator, SchemeParser


def _start_memory_guard(config):
    """The controlling process watches the machine's memory (memory_guard;
    a run's workers once exhausted it, 01nov2026).  Once per process, and
    never in a worker: a nested pytest run inside a worker configures with
    no ``workerinput``, and started a second watchdog there (02nov2026)."""
    if (hasattr(config, "workerinput") or os.environ.get("PYTEST_XDIST_WORKER")
            or os.environ.get("DASH_NO_MEMORY_GUARD")):
        return
    try:
        import memory_guard
    except ImportError:   # a copied conftest run elsewhere (test_strict_mode)
        return
    if getattr(memory_guard, "_STARTED", False):
        return
    memory_guard._STARTED = True
    memory_guard.start_watchdog()


@pytest.fixture(autouse=True, scope="module")
def _trim_worker_memory():
    """After each module, a worker past memory_guard's cap drops the test
    modules' build caches -- once, then again only after it has grown
    (memory_guard.trim_due)."""
    yield
    try:
        import memory_guard
    except ImportError:
        return
    memory_guard.trim_worker()


def pytest_configure(config):
    """Register the markers this suite uses.

    Declared here rather than in pytest.ini because the repository's
    ``.git/info/exclude`` carries ``*.ini``, so a pytest.ini would not be
    tracked and the marker would be unregistered for everyone else -- pytest
    would then warn on every run and ``-m 'not serve'`` would silently select
    nothing.

    It also decides, once, whether this run is a CI shard (DASH_SHARD).
    """
    _start_memory_guard(config)
    config._dash_shard = _shard_for(config)
    config.addinivalue_line(
        "markers",
        "serve: starts a real `bokeh serve` subprocess; slow. "
        "Deselect with -m 'not serve'.",
    )
    config.addinivalue_line(
        "markers",
        "release: the release tier (Chrome, nested pytest runs, subprocess "
        "sweeps, large files).  A run of the whole suite leaves it out "
        "unless DASH_TEST_TIER=release or -m names release (make "
        "test-release); a file, a node id, -k or --lf runs it.",
    )
    config.addinivalue_line(
        "markers",
        "batch: the batch-end tier (test_mode_parity.py and the 52 files "
        "WP-50 50-03 moved).  A run of the "
        "whole suite leaves it out unless DASH_TEST_TIER is batch or "
        "release or -m names batch (make test-batch, make release; make "
        "test-all left it out from 22nov2026); a file, a node id, -k or "
        "--lf runs it.",
    )
    config.addinivalue_line(
        "markers",
        "notebook: needs IPython, not Stata (WP-51).  Collected only under "
        "DASH_NOTEBOOK=1: make test-notebook, and CI's notebook step.",
    )
    config.addinivalue_line(
        "markers",
        "notebook_e2e: runs a kernel on .venv-notebook through "
        "test/notebook_kernel.py, most with pystata, Stata and Chrome "
        "(WP-51).  Collected only under DASH_NOTEBOOK=1: make test-notebook.",
    )
    config.addinivalue_line(
        "markers",
        "served_guard: builds a served app only to guard or inventory the "
        "dormant served code (suspended 25nov2026); never deselected, and "
        "exempt from the check that fails a test which builds an app "
        "without DASH_SERVED_TESTS=1.",
    )
    if not config.pluginmanager.hasplugin("xdist"):
        # xdist registers this itself; without xdist the marks on the parity
        # corpus must still be known, or every run warns.
        config.addinivalue_line(
            "markers", "xdist_group(name): run these tests on one worker")
    # DASH_SUITE_TIMING=<path>: write a per-test/file/worker timing report.
    from test import suite_timing
    suite_timing.register(config)


# ============================================================
# One full-suite run at a time
# ============================================================
# A full run is CPU-bound and, under xdist, saturates every core: two at
# once each take twice as long, and agents were launching a second run to
# "check on" the first.  The invocation that covers the whole suite takes a
# per-user, machine-wide advisory lock at session start and a second one
# exits at once, naming the holder.  A targeted run (a file, a node id, -k,
# --lf) or a collect-only run never takes it.  xdist workers never take it;
# the controller holds it for them.

_SUITE_LOCK = os.environ.get(
    "DASH_SUITE_LOCK",
    os.path.join("/tmp", "dash-full-suite-%s.lock" % os.getuid()),
)


def _covers_whole_suite(args, rootpath, *, keyword="", lastfailed=False,
                        collectonly=False):
    """True when a pytest invocation runs the entire suite.

    ``args`` are the positional arguments pytest received (``config.args``)
    and ``rootpath`` is ``config.rootpath``.  No arguments means the root,
    which is the whole suite; so is the ``test`` directory.  A file, a node
    id, ``-k``, ``--lf`` or ``--collect-only`` is not.
    """
    if keyword or lastfailed or collectonly:
        return False
    root = os.path.abspath(str(rootpath))
    whole = {root, os.path.join(root, "test")}
    for a in (args or [root]):
        p = os.path.abspath(str(a).split("::", 1)[0].rstrip("/"))
        if p not in whole:
            return False
    return True


def pytest_sessionstart(session):
    cfg = session.config
    # Strict mode (WP-25): a run under another environment than its
    # baseline stops before any test.  The controller decides; xdist
    # workers inherit its verdict by never starting.
    if _strict() and not hasattr(cfg, "workerinput"):
        problem = _drift_problem(_running_env(),
                                 os.environ.get("DASH_BASELINE", ""))
        if problem:
            raise pytest.UsageError("strict mode (DASH_STRICT=1): " + problem)
    if fcntl is None or hasattr(cfg, "workerinput"):
        return
    if not _covers_whole_suite(
            cfg.args, cfg.rootpath,
            keyword=cfg.getoption("keyword", ""),
            lastfailed=cfg.getoption("lf", False),
            collectonly=cfg.getoption("collectonly", False)):
        return
    fh = open(_SUITE_LOCK, "a+")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        fh.seek(0)
        holder = fh.read().strip() or "unknown"
        fh.close()
        raise pytest.UsageError(
            "a full test-suite run is already in progress (%s). Wait for it "
            "and read its log, or run only the tests you changed: a file, a "
            "node id, -k, or --lf." % holder)
    fh.seek(0)
    fh.truncate()
    fh.write("pid %d, started %s, argv %s" % (
        os.getpid(), time.strftime("%Y-%m-%d %H:%M:%S"),
        " ".join(sys.argv[1:])[:200]))
    fh.flush()
    cfg._dash_suite_lock = fh


def pytest_sessionfinish(session, exitstatus):
    # Strict mode (WP-25): any skip turns a run that passed red.
    cfg = session.config
    if _strict() and not hasattr(cfg, "workerinput"):
        lines = _strict_verdict(_SKIPPED)
        if lines:
            tr = cfg.pluginmanager.get_plugin("terminalreporter")
            for line in lines:
                if tr is not None:
                    tr.write_line(line)
                else:
                    print(line)
            if session.exitstatus == 0:
                session.exitstatus = pytest.ExitCode.TESTS_FAILED
    fh = getattr(session.config, "_dash_suite_lock", None)
    if fh is not None:
        try:
            fcntl.flock(fh, fcntl.LOCK_UN)
            fh.close()
        except OSError:
            pass



#: DASH_TEST_TIER: "batch" keeps the batch tier in a run of the whole
#: suite; "release" keeps the release tier and the batch tier.
TIER_ENV = "DASH_TEST_TIER"

#: The tiers a value of DASH_TEST_TIER keeps.
_TIERS_KEPT = {"batch": ("batch",), "release": ("batch", "release")}


def _runs_tier(mark, args, rootpath, *, keyword="", lastfailed=False,
               collectonly=False, markexpr="", tier=""):
    """Whether a run keeps the tests marked *mark* (``release``: WP-30 test
    performance D; ``batch``: test_mode_parity.py and the files WP-50 50-03
    moved there, run by make test-batch and at release).  A run of the whole suite (``_covers_whole_suite``) is the
    fast default and leaves them out, unless *tier* (DASH_TEST_TIER) keeps
    *mark* or the mark expression *markexpr* names it; any narrower run --
    a file, a node id, -k, --lf, --collect-only -- keeps them."""
    if mark in _TIERS_KEPT.get(tier, ()) or re.search(
            r"\b%s\b" % re.escape(mark), markexpr or ""):
        return True
    return not _covers_whole_suite(args, rootpath, keyword=keyword,
                                   lastfailed=lastfailed,
                                   collectonly=collectonly)


def _runs_release_tier(args, rootpath, **kw):
    """``_runs_tier`` for the release tier."""
    return _runs_tier("release", args, rootpath, **kw)


def _deselect_tier(config, items, mark):
    """Drop the tests marked *mark* from *items* when this run leaves that
    tier out, and report them as deselected; returns them."""
    if _runs_tier(
            mark, config.args, config.rootpath,
            keyword=config.getoption("keyword", ""),
            lastfailed=config.getoption("lf", False),
            collectonly=config.getoption("collectonly", False),
            markexpr=config.getoption("markexpr", ""),
            tier=os.environ.get(TIER_ENV, "")):
        return []
    dropped = [i for i in items if i.get_closest_marker(mark)]
    if dropped:
        keep = [i for i in items if not i.get_closest_marker(mark)]
        items[:] = keep
        config.hook.pytest_deselected(items=dropped)
    return dropped


#: A test file's own module-level batch mark, alone or in a list.
_BATCH_MARK = re.compile(r"(?m)^pytestmark = (pytest\.mark\.batch"
                         r"|\[[^\]\n]*\bpytest\.mark\.batch\b[^\]\n]*\])$")


@functools.lru_cache(maxsize=None)
def _batch_file(path):
    """True when the test file at *path* marks its whole module ``batch``."""
    try:
        with open(path, encoding="utf-8") as fh:
            return bool(_BATCH_MARK.search(fh.read()))
    except OSError:
        return False


#: DASH_NOTEBOOK=1 (make test-notebook, CI's notebook step): collect the
#: notebook tier's files (WP-51 PD-51.9).  Without it no run collects them.
NOTEBOOK_ENV = "DASH_NOTEBOOK"

#: A test file's own module-level notebook or notebook_e2e mark, alone or
#: in a list (D-51-02.a).  A notebook file carries no batch or release mark.
_NOTEBOOK_MARK = re.compile(
    r"(?m)^pytestmark = (pytest\.mark\.notebook(?:_e2e)?"
    r"|\[[^\]\n]*\bpytest\.mark\.notebook(?:_e2e)?\b[^\]\n]*\])$")

#: A mark expression that runs the notebook tier begins with a notebook
#: mark: make test-notebook's "notebook or notebook_e2e", CI's "notebook
#: and not notebook_e2e".
_NOTEBOOK_RUN = re.compile(r"\s*\(?\s*notebook")


@functools.lru_cache(maxsize=None)
def _notebook_file(path):
    """True when the test file at *path* marks its whole module notebook or
    notebook_e2e."""
    try:
        with open(path, encoding="utf-8") as fh:
            return bool(_NOTEBOOK_MARK.search(fh.read()))
    except OSError:
        return False


def _notebook_ignored(collection_path, config):
    """The notebook tier's collection rule (D-51-02.b).  True: leave the
    file uncollected -- a notebook file without DASH_NOTEBOOK=1, in any
    run; any other file in a notebook run (DASH_NOTEBOOK=1 and a mark
    expression that begins with a notebook mark), so that make
    test-notebook imports none of the other files.  False: a notebook file
    this run collects.  None: this rule does not decide."""
    notebook = _notebook_file(str(collection_path))
    if os.environ.get(NOTEBOOK_ENV) != "1":
        return True if notebook else None
    if _NOTEBOOK_RUN.match(config.getoption("markexpr", "") or ""):
        return not notebook
    return False if notebook else None


def _deselect_notebook_files(config, items):
    """Without DASH_NOTEBOOK=1, drop the tests of a notebook file pytest
    collected anyway -- one named on the command line, about which pytest
    never asks ``pytest_ignore_collect`` -- and report them as deselected,
    so that the run ends "no tests ran".  Returns them."""
    if os.environ.get(NOTEBOOK_ENV) == "1":
        return []

    def notebook(item):
        return _notebook_file(str(getattr(item, "path", "")))
    dropped = [i for i in items if notebook(i)]
    if dropped:
        items[:] = [i for i in items if not notebook(i)]
        config.hook.pytest_deselected(items=dropped)
    return dropped


# ============================================================
# The served application's tests, suspended (25nov2026)
# ============================================================
# `dash serve' and `dash build, server' stop with an error; the served
# application's Python stays in dash_render.py and its tests stay in the
# test files, switched off.  scripts/served_tests.py reads the test files
# and writes test/served_suspended.json: the wholly served files, and for
# the others each served test -- whole, or the values of its mode
# parameter under which it reaches the served application.  Without
# DASH_SERVED_TESTS=1 every run -- the whole suite, a file, a node id, -k,
# --lf -- leaves those files uncollected and deselects those tests; the
# saved half of a both-mode test keeps running.  A test the list misses
# fails when it builds an app (``_served_guard``).  test_arch_record.py
# and a test marked ``served_guard`` are never touched: the architecture
# record keeps drawing the app, the one guard on the dormant code.

#: DASH_SERVED_TESTS=1 switches the served application's tests back on.
SERVED_ENV = "DASH_SERVED_TESTS"

#: The list scripts/served_tests.py writes.
SERVED_LIST = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "served_suspended.json")

#: Test files never touched by the suspension (scripts/served_tests.py's
#: GUARD_FILES).
SERVED_GUARD_FILES = ("test_arch_record.py",)

#: The mark of a test that builds an app as the dormant code's guard.
SERVED_GUARD_MARK = "served_guard"


def _served_suspended():
    """True unless DASH_SERVED_TESTS=1."""
    return os.environ.get(SERVED_ENV) != "1"


@functools.lru_cache(maxsize=None)
def _served_list(path=SERVED_LIST):
    """``{"files": frozenset, "tests": {file: {test: True or split}}}``
    from the committed list at *path*; empty when it cannot be read (every
    served test then fails at ``_served_guard``, naming the scanner)."""
    try:
        with open(path, encoding="utf-8") as fh:
            got = json.load(fh)
        return {"files": frozenset(got["files"]), "tests": got["tests"]}
    except (OSError, ValueError, KeyError, TypeError):
        return {"files": frozenset(), "tests": {}}


def _served_same(a, b):
    """``a == b`` with True never equal to 1."""
    return isinstance(a, bool) == isinstance(b, bool) and a == b


def _served_entry(entry, params):
    """Whether a test item is served: *entry* is its test's entry in the
    list (None: not listed; True: served whole; or the split ``{"arg",
    "served", "saved", "other"}``) and *params* the item's parameter
    values.  A split entry whose parameter the item does not have is
    served, as the scanner read the test without it."""
    if entry is None:
        return False
    if entry is True:
        return True
    if entry["arg"] not in params:
        return True
    value = params[entry["arg"]]
    try:
        if any(_served_same(value, v) for v in entry["served"]):
            return True
        if any(_served_same(value, v) for v in entry["saved"]):
            return False
    except Exception:
        pass
    return bool(entry["other"])


def _served_key(nodeid):
    """``("test/test_x.py", "Class::test")`` of a node id, its parameter
    id dropped."""
    rel, _, rest = nodeid.partition("::")
    return rel.replace(os.sep, "/"), rest.split("[", 1)[0]


def _served_item(item, listing=None):
    """True when the suspension leaves the test item *item* out: it is in
    a wholly served file or the list names it, and it is neither in a
    guard file nor marked ``served_guard``."""
    listing = _served_list() if listing is None else listing
    rel, name = _served_key(item.nodeid)
    if os.path.basename(rel) in SERVED_GUARD_FILES \
            or item.get_closest_marker(SERVED_GUARD_MARK):
        return False
    if rel in listing["files"]:
        return True
    params = getattr(getattr(item, "callspec", None), "params", {})
    return _served_entry(listing["tests"].get(rel, {}).get(name), params)


def _deselect_served(config, items, listing=None):
    """Without DASH_SERVED_TESTS=1, drop the served application's tests
    from *items* and report them as deselected; returns them."""
    if not _served_suspended():
        return []
    dropped = [i for i in items if _served_item(i, listing)]
    if dropped:
        gone = {id(i) for i in dropped}
        items[:] = [i for i in items if id(i) not in gone]
        config.hook.pytest_deselected(items=dropped)
    return dropped


#: The end of the name of a file holding the served application's tests
#: of the file named without it (scripts/served_tests.py SERVED_FILE_END).
SERVED_FILE_END = "_served.py"


def _served_twin_rows(config, items, listing=None):
    """Keep each format's rows of a test parametrized over both formats
    in that format's file (27nov2026), whatever DASH_SERVED_TESTS says.

    Such a test is written once, in ``test_<x>.py``, and reused by name in
    ``test_<x>_served.py`` (``test_a = _src.test_a``).  Its list entry is
    the split ``{"arg", "served", "saved", "other"}``.  In the first file
    its served rows are dropped; in the second, the reused test's saved
    rows.  A dropped row is not reported as deselected: it runs, or is
    suspended, in the twin file.  Returns the rows dropped."""
    listing = _served_list() if listing is None else listing
    dropped = []
    for item in items:
        rel, name = _served_key(item.nodeid)
        params = getattr(getattr(item, "callspec", None), "params", {})
        if rel.endswith(SERVED_FILE_END):
            twin = rel[:-len(SERVED_FILE_END)] + ".py"
            entry = listing["tests"].get(twin, {}).get(name)
            if isinstance(entry, dict) and not _served_entry(entry, params):
                dropped.append(item)
        else:
            entry = listing["tests"].get(rel, {}).get(name)
            if isinstance(entry, dict) and _served_entry(entry, params) \
                    and os.path.basename(rel) not in SERVED_GUARD_FILES \
                    and not item.get_closest_marker(SERVED_GUARD_MARK):
                dropped.append(item)
    if dropped:
        gone = {id(i) for i in dropped}
        items[:] = [i for i in items if id(i) not in gone]
    return dropped


def _served_ignored(collection_path, config, listing=None):
    """True for a wholly served test file of this repository's test
    folder while the served application is suspended: it is not
    collected."""
    if not _served_suspended():
        return False
    listing = _served_list() if listing is None else listing
    return (os.path.dirname(str(collection_path))
            == os.path.join(str(config.rootpath), "test")
            and "test/" + collection_path.name in listing["files"])


#: The test now running, when the suspension applies to it: its node id.
_SERVED_NET = {"item": None}


def _served_guard(what):
    """Fail the running test when it builds or runs a served app (*what*
    names how) while the served application is suspended: the scanner
    missed it, and it must be listed, not run.  Does nothing outside a
    test, in a guard file, under ``served_guard`` or with
    DASH_SERVED_TESTS=1."""
    nodeid = _SERVED_NET["item"]
    if nodeid is None:
        return
    pytest.fail(
        "%s reached the served application (%s), which is suspended "
        "(25nov2026), and test/served_suspended.json does not list it.  "
        "Run scripts/served_tests.py --write (the scanner; name the test "
        "in its FORCED table if it cannot see why), or mark the test "
        "served_guard if it guards the dormant code.  %s=1 runs the "
        "served tests." % (nodeid, what, SERVED_ENV), pytrace=False)


def _served_net_on(item):
    """Whether ``_served_guard`` applies to *item*."""
    return (_served_suspended()
            and os.path.basename(_served_key(item.nodeid)[0])
            not in SERVED_GUARD_FILES
            and not item.get_closest_marker(SERVED_GUARD_MARK))


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    """Arm ``_served_guard`` for the test's setup, call and teardown."""
    _SERVED_NET["item"] = item.nodeid if _served_net_on(item) else None
    try:
        yield
    finally:
        _SERVED_NET["item"] = None


def _guard_builder(cls):
    """Wrap ``cls.__init__`` (dash_render.ServerAppBuilder's) so that
    constructing it calls ``_served_guard`` first; once only.  Returns
    *cls*."""
    init = cls.__init__
    if getattr(init, "_dash_served_guard", False):
        return cls

    @functools.wraps(init)
    def __init__(self, *args, **kwargs):
        _served_guard("ServerAppBuilder")
        init(self, *args, **kwargs)

    __init__._dash_served_guard = True
    cls.__init__ = __init__
    return cls


if _served_suspended():
    # Only while suspended: with DASH_SERVED_TESTS=1 the class is as
    # dash_render.py defines it.
    _guard_builder(sys.modules[DashRenderer.__module__].ServerAppBuilder)


#: DASH_SHARD=k/N (the CI workflow): a run of the whole suite collects only
#: shard k's test files (ci_shards.py).
SHARD_ENV = "DASH_SHARD"
#: The pid of the process that took DASH_SHARD.  A nested pytest run a test
#: starts inherits both variables and runs whole, and so do its workers; an
#: xdist worker (it has ``workerinput``) whose parent is the owner takes the
#: shard as its controller did.
SHARD_OWNER_ENV = "DASH_SHARD_OWNER"


def _shard_candidates(config):
    """The test files a run of the whole suite collects, as
    "test/test_x.py": the batch tier's only when the run keeps it, which
    --collect-only alone does not decide (it lists the shard a run
    collects).  The notebook tier's files only under DASH_NOTEBOOK=1, so
    that they never weigh in CI's shard balance (WP-51 D-51-02.b).  A file
    of the served application that is switched off whole is left out for
    the same reason, unless DASH_SERVED_TESTS=1 runs it."""
    folder = os.path.join(str(config.rootpath), "test")
    batch = _runs_tier("batch", config.args, config.rootpath,
                       markexpr=config.getoption("markexpr", ""),
                       tier=os.environ.get(TIER_ENV, ""))
    notebook = os.environ.get(NOTEBOOK_ENV) == "1"
    off = _served_list()["files"] if _served_suspended() else frozenset()
    return sorted("test/" + n for n in os.listdir(folder)
                  if n.startswith("test_") and n.endswith(".py")
                  and "test/" + n not in off
                  and (batch or not _batch_file(os.path.join(folder, n)))
                  and (notebook
                       or not _notebook_file(os.path.join(folder, n))))


def _shard_for(config):
    """The ci_shards.Shard this run collects, or None: DASH_SHARD is set,
    the run covers the whole suite (--collect-only lists the shard), and
    it is not a nested run a test started.  A bad value is a usage
    error."""
    value = os.environ.get(SHARD_ENV, "")
    if not value:
        return None
    worker = hasattr(config, "workerinput")
    owner = os.environ.get(SHARD_OWNER_ENV)
    if owner not in (None, str(os.getppid() if worker else os.getpid())):
        return None
    if not _covers_whole_suite(config.args, config.rootpath,
                               keyword=config.getoption("keyword", ""),
                               lastfailed=config.getoption("lf", False)):
        return None
    import ci_shards
    try:
        k, n = ci_shards.parse(value)
    except ValueError as e:
        raise pytest.UsageError("%s=%s: %s" % (SHARD_ENV, value, e))
    files = _shard_candidates(config)
    got = ci_shards.assign(files, ci_shards.load_seconds(), n)
    if not worker:
        os.environ[SHARD_OWNER_ENV] = str(os.getpid())
    return ci_shards.Shard(k, n, frozenset(f for f in files if got[f] == k),
                           len(files))


def pytest_report_header(config):
    """Name the shard a CI job runs, and say when the served
    application's tests are left out."""
    lines = []
    shard = getattr(config, "_dash_shard", None)
    if shard:
        lines.append("%s=%d/%d: %d of %d test files" % (
            SHARD_ENV, shard.k, shard.n, len(shard.files), shard.of))
    if _served_suspended():
        lines.append("served application suspended: its tests are "
                     "deselected (%s=1 runs them)" % SERVED_ENV)
    return "\n".join(lines) or None


def pytest_ignore_collect(collection_path, config):
    """Leave the batch tier's files uncollected in a run that leaves the
    tier out (WP-50 50-04): make test spent 21 s collecting the 21,937
    tests it then deselected.  ``_deselect_tier`` still drops any batch
    test marked below module level.  A CI shard (DASH_SHARD) leaves the
    other shards' files uncollected.  The notebook tier's files are
    collected only under DASH_NOTEBOOK=1, and a notebook run collects only
    them (``_notebook_ignored``, WP-51).  A wholly served file is not
    collected while the served application is suspended
    (``_served_ignored``).  None: pytest decides as usual."""
    name = collection_path.name
    if not (name.startswith("test_") and name.endswith(".py")):
        return None
    if _notebook_ignored(collection_path, config):
        return True
    if _served_ignored(collection_path, config):
        return True
    shard = getattr(config, "_dash_shard", None)
    if (shard and os.path.dirname(str(collection_path))
            == os.path.join(str(config.rootpath), "test")
            and "test/" + name not in shard.files):
        return True
    if not _batch_file(str(collection_path)):
        return None
    if _runs_tier(
            "batch", config.args, config.rootpath,
            keyword=config.getoption("keyword", ""),
            lastfailed=config.getoption("lf", False),
            collectonly=config.getoption("collectonly", False),
            markexpr=config.getoption("markexpr", ""),
            tier=os.environ.get(TIER_ENV, "")):
        return None
    return True


def _deselect_release_tier(config, items):
    """``_deselect_tier`` for the release tier."""
    return _deselect_tier(config, items, "release")


def group_by_params(prefix, *names):
    """An ``xdist_group_of`` for a test module (see
    ``pytest_collection_modifyitems``): the items that share the values of
    the parameters *names* -- the key of the module's build cache -- run on
    one worker, in group ``prefix:<values>``; an item without them all is
    left to the scheduler."""
    def xdist_group_of(item):
        params = getattr(getattr(item, "callspec", None), "params", {})
        if not all(n in params for n in names):
            return None
        return ":".join([prefix] + [str(params[n]) for n in names])
    return xdist_group_of


def memo_build(maxsize=64):
    """A decorator for a test module's build helper (02nov2026): calls whose
    arguments have the same content (JSON, keys sorted; anything else --
    a DataFrame, whose repr is cut short -- by identity, the argument kept
    with the result so its id cannot pass to another object) return the
    first call's result, the *maxsize* latest kept.  Only
    for helpers whose callers read what they get and change nothing: the
    object is shared.  ``cache_clear`` empties it, so memory_guard's
    ``clear_caches`` trims it with the module's other caches."""
    import collections
    import functools

    def deco(fn):
        cache = collections.OrderedDict()

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            key = json.dumps([args, kwargs], sort_keys=True,
                             default=lambda o: "<%s %d>" % (type(o).__name__,
                                                            id(o)))
            if key in cache:
                cache.move_to_end(key)
                return cache[key][0]
            val = fn(*args, **kwargs)
            cache[key] = (val, args, kwargs)
            while len(cache) > maxsize:
                cache.popitem(last=False)
            return val

        wrapper.cache_clear = cache.clear
        return wrapper
    return deco


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(config, items):
    """Keep every comparison of one parity corpus entry on one xdist worker.

    test_mode_parity.py renders each corpus entry once per process and
    compares it eleven ways.  Spread across twelve workers under the default
    distribution each entry was rendered about seven times.  With
    ``--dist loadgroup`` (pyproject.toml) a group runs on a single worker,
    so an entry renders once.  A test module cannot implement this hook;
    only a conftest can.

    ``tryfirst``: an xdist worker reads the ``xdist_group`` marks in its own
    implementation of this hook, which pluggy called first because xdist
    registers it after this conftest is loaded -- so until 07oct2026 no
    mark was there to read and nothing was grouped (test_xdist_groups.py).

    First, a run of the whole suite drops the release tier and the batch
    tier (``_deselect_tier``), and a run without DASH_NOTEBOOK=1 the tests
    of a notebook file named on its command line
    (``_deselect_notebook_files``); and, without DASH_SERVED_TESTS=1,
    every run drops the served application's tests (``_deselect_served``).
    Before that, a test parametrized over both formats keeps only its own
    file's rows (``_served_twin_rows``).
    """
    _deselect_release_tier(config, items)
    _deselect_tier(config, items, "batch")
    _deselect_notebook_files(config, items)
    _served_twin_rows(config, items)
    _deselect_served(config, items)
    for item in items:
        # A module that builds one fixture per parameter combination and
        # checks it many ways names each item's group itself, as
        # ``xdist_group_of(item)`` (None: no group), so each build runs on
        # one worker rather than on every worker that draws one of its
        # checks.
        group_of = getattr(getattr(item, "module", None), "xdist_group_of",
                           None)
        if group_of is not None:
            group = group_of(item)
            if group:
                item.add_marker(pytest.mark.xdist_group(name=group))
            continue
        if not item.nodeid.startswith(("test/test_mode_parity.py",
                                       "test/test_mode_parity_served.py")):
            continue
        params = getattr(getattr(item, "callspec", None), "params", {})
        name = params.get("name")
        if name:
            item.add_marker(pytest.mark.xdist_group(name="parity:" + str(name)))

# ============================================================
# subtests under pytest 8
# ============================================================
# pytest 9 ships the subtests fixture; Stata's Python (make test) carries
# pytest 8.4 without the pytest-subtests plugin, and every test taking
# the fixture errored there.  The stand-in runs each subtest inline, so
# the first failing subtest fails its test.

class _InlineSubtests:

    def test(self, msg=None, **kwargs):
        return contextlib.nullcontext()


if (importlib.util.find_spec("_pytest.subtests") is None
        and importlib.util.find_spec("pytest_subtests") is None):
    @pytest.fixture
    def subtests():
        return _InlineSubtests()


# ============================================================
# An empty global Bokeh document for every test
# ============================================================
# A generated server app calls make_document(curdoc()) when it is imported,
# so each app a test exec's leaves 1 root and about 46 models in the
# process-global document.  Nothing cleared it, Bokeh walks it on every
# later operation, and the served render path slowed from 0.19 s to about
# 1.8 s per test over a run.  See test_bokeh_document_hygiene.py.
# Its document callbacks go too (WP-30 P1.15c): a by() app attaches its
# stacked view to document_ready, and Bokeh copies the global document's
# callbacks into every document file_html() makes (embed.util._new_doc),
# so a later test's saved page carried another app's hook.

@pytest.fixture(autouse=True)
def _clear_bokeh_curdoc():
    yield
    try:
        from bokeh.io import curdoc
        curdoc().clear()
        curdoc().callbacks._js_event_callbacks.clear()
    except Exception:
        pass


# A generated app's launcher (WP-32) locks the process's catch_warnings
# for good, as a serving process should.  A test that runs the launcher in
# this process would leave pytest's own per-test catch_warnings block
# holding that lock against every other thread of the next test, so the
# real class is put back after each test.
_REAL_CATCH_WARNINGS = warnings.catch_warnings


@pytest.fixture(autouse=True)
def _restore_catch_warnings():
    yield
    if warnings.catch_warnings is not _REAL_CATCH_WARNINGS:
        warnings.catch_warnings = _REAL_CATCH_WARNINGS


# ============================================================
# Generated server apps: each block of text compiled once (WP-30 A3)
# ============================================================
# A generated server app is about 26,000 lines, and the tests compiled every
# one they loaded: 0.14 s of the 0.4 s a served render cost them (measured
# 07oct2026), for a text that differs from the previous app's in a line or
# two -- the embedded spec and data.  load_app and exec_app run the exact
# text of the app they are given, compiled in blocks: each top-level
# statement (with what follows it up to the next one) is compiled once per
# process, keyed by its exact text, its first line and the compiler flags
# it needs, and the blocks run in order in the module's namespace.
#
# What makes that the same program as the file compiled whole:
#   * the blocks are consecutive slices that cover the text exactly, each
#     cut where a line starts in column 0 with a name or a decorator, and
#     merged with the next until it compiles on its own -- a cut inside a
#     string, a bracket or a decorated definition does not;
#   * each block is compiled at its own line numbers, so tracebacks, the
#     code's lines and a class's __firstlineno__ are the file's;
#   * the module's __future__ flags apply from the block that imports them,
#     and every block ends with a dead ``if 0: import ...`` of the names the
#     module imports at its top level: the compiler emits a different call
#     for an attribute of an imported name, and a block compiled alone would
#     not know which names those are;
#   * the module's own annotations, which the compiler sets up at the top
#     of the module, are all in the first block;
#   * a text with a bare carriage return, one that warns as it compiles, and
#     one with any block that will not compile alone is compiled whole, as
#     before.
# test_app_loader.py checks that every function and class code object of a
# real app is equal to the whole compile's.  Nothing here patches the import
# system.

#: A line that may start a top-level statement: a name or a decorator in
#: column 0 -- not a string's prefix, and not a clause continuing a compound
#: statement.  Matched from the newline before it (the match starts one
#: before the line): a multiline ``^`` is tried at every character of the
#: 3 MB text, a ``\n`` is searched for, about seven times faster (02nov2026).
#: The text's first line is the first block's start in any case.
_APP_BLOCK_START = re.compile(
    r"\n(?![rRbBuUfFtT]{1,2}['\"])(?!(?:else|elif|except|finally)\b)"
    r"[A-Za-z_@]")
#: Every __future__ feature's compiler flag.
_APP_FUTURE_FLAGS = 0
for _feature in __future__.all_feature_names:
    _APP_FUTURE_FLAGS |= getattr(__future__, _feature).compiler_flag
#: The most blocks either cache holds; the older half goes when it is full.
_APP_CACHE_MAX = 8192
#: Block text -> (names imported at its top level, whether it annotates a
#: top-level name), None when it does not parse alone, or _APP_WARNS.
_APP_BLOCK_INFO = {}
#: (block text, compiler flags, dead-import tail, first line) -> code
#: object compiled under a placeholder file name, or None.
_APP_BLOCK_CODE = {}
#: Counters for test_app_loader.py: blocks compiled, blocks reused, and texts
#: compiled whole.
APP_LOADER_STATS = {"compiled": 0, "reused": 0, "whole": 0}
_APP_MISSING = object()
_APP_WARNS = object()
_APP_PLACEHOLDER = "<dash app block>"


def _app_cache_put(cache, key, value):
    """Store *value*, dropping the older half of *cache* when it is full."""
    if len(cache) >= _APP_CACHE_MAX:
        for old in list(itertools.islice(cache, len(cache) // 2)):
            del cache[old]
    cache[key] = value


def _app_block_info(text):
    """``(imported names, annotates)`` for a block's top level, None when
    the block does not parse alone, or _APP_WARNS when parsing it warns --
    a warning the whole compile must then raise where the caller sees it."""
    hit = _APP_BLOCK_INFO.get(text, _APP_MISSING)
    if hit is not _APP_MISSING:
        return hit
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            table = symtable.symtable(text, _APP_PLACEHOLDER, "exec")
        except (SyntaxError, ValueError):
            table = None
    if caught:
        info = _APP_WARNS
    elif table is None:
        info = None
    else:
        syms = table.get_symbols()
        info = (frozenset(s.get_name() for s in syms if s.is_imported()),
                any(s.is_annotated() for s in syms))
    _app_cache_put(_APP_BLOCK_INFO, text, info)
    return info


def _app_blocks(source):
    """``([(start, end)], imported names)``: the offsets of the blocks that
    cover *source* exactly, and the names its top level imports; or None
    when it is to be compiled whole."""
    if "\r" in source:
        return None
    bounds = [0] + [m.start() + 1 for m in _APP_BLOCK_START.finditer(source)
                    ] + [len(source)]
    spans, imported, annotated = [], set(), -1
    i = 0
    while i < len(bounds) - 1:
        j = i + 1
        info = _app_block_info(source[bounds[i]:bounds[j]])
        while info is None:
            j += 1
            if j == len(bounds):
                return None
            info = _app_block_info(source[bounds[i]:bounds[j]])
        if info is _APP_WARNS:
            return None
        imported |= info[0]
        if info[1]:
            annotated = len(spans)
        spans.append((bounds[i], bounds[j]))
        i = j
    if annotated > 0:
        spans = [(0, spans[annotated][1])] + spans[annotated + 1:]
    return spans, frozenset(imported)


def _app_block_code(text, flags, tail, line):
    """*text* compiled with its first line at *line*, or None when it does
    not compile alone or warns as it compiles."""
    key = (text, flags, tail, line)
    hit = _APP_BLOCK_CODE.get(key, _APP_MISSING)
    if hit is not _APP_MISSING:
        if hit is not None:
            APP_LOADER_STATS["reused"] += 1
        return hit
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            code = compile("\n" * (line - 1) + text + tail, _APP_PLACEHOLDER,
                           "exec", flags=flags, dont_inherit=True)
        except (SyntaxError, ValueError):
            code = None
    if caught:
        code = None
    if code is not None:
        APP_LOADER_STATS["compiled"] += 1
    _app_cache_put(_APP_BLOCK_CODE, key, code)
    return code


#: id(block code) -> (the code, its plan): every code object nested in it,
#: children before parents, each with the (index in co_consts, position in
#: the plan) of the code objects it holds.  Walked once per block, not once
#: per load: the recursive walk was a third of a load (11nov2026).
_APP_CODE_PLAN = {}


def _app_code_plan(code):
    hit = _APP_CODE_PLAN.get(id(code))
    if hit is not None and hit[0] is code:
        return hit[1]
    nodes = []

    def walk(c):
        kids = tuple((i, walk(k)) for i, k in enumerate(c.co_consts)
                     if isinstance(k, types.CodeType))
        nodes.append((c, kids))
        return len(nodes) - 1

    walk(code)
    plan = tuple(nodes)
    _app_cache_put(_APP_CODE_PLAN, id(code), (code, plan))
    return plan


def _app_code_in(code, filename):
    """*code* and every code object nested in it, as compiled from
    *filename*."""
    out = []
    for c, kids in _app_code_plan(code):
        if kids:
            consts = list(c.co_consts)
            for i, k in kids:
                consts[i] = out[k]
            out.append(c.replace(co_filename=filename,
                                 co_consts=tuple(consts)))
        else:
            out.append(c.replace(co_filename=filename))
    return out[-1]


def compile_app(source, filename):
    """The code objects that run *source*, the text of a generated server
    app, as a module compiled from *filename* would run, in order."""
    _served_guard("conftest.compile_app")
    whole = None
    plan = _app_blocks(source)
    if plan is not None:
        spans, imported = plan
        tail = ("if 0: import %s\n" % ", ".join(sorted(imported))
                if imported else "")
        codes, flags, line, pos = [], 0, 1, 0
        for start, end in spans:
            text = source[start:end]
            line += source.count("\n", pos, start)
            pos = start
            sep = "" if (not tail or not text or text.endswith("\n")) else "\n"
            code = _app_block_code(text, flags, sep + tail, line)
            if code is None:
                break
            flags |= code.co_flags & _APP_FUTURE_FLAGS
            codes.append(_app_code_in(code, filename))
        else:
            whole = codes
    if whole is None:
        APP_LOADER_STATS["whole"] += 1
        whole = [compile(source, filename, "exec", dont_inherit=True)]
    return whole


def exec_app(source, filename, namespace):
    """Run *source*, a generated app's text, in *namespace* as the module
    compiled from *filename* would run; returns *namespace*."""
    _served_guard("conftest.exec_app")
    for code in compile_app(source, filename):
        exec(code, namespace)
    return namespace



def _no_page(*_a, **_k):
    """``file_html``'s stand-in where the page is not kept: a page with no
    script, so the renderer's seal and head splice still run on it."""
    return "<!DOCTYPE html>\n<html><head></head><body></body></html>"


def figure_in(model):
    """The figure *model* holds when it is a graph region box, else *model*.

    Since d088459 a padded figure sits in its graph region box (a Column
    tagged ``dash_graph_region``; BUGS.md "A graph's canvas ended before its
    own x axis, x title and colour key labels"), so a grid cell or document
    root is that box, not the figure."""
    if "dash_graph_region" in (getattr(model, "tags", None) or []):
        return model.children[0]
    return model


#: The tag every legend-only key proxy carries (WP-42 CV-7, WP-43 LT-21):
#: a ``GlyphRenderer`` on its layer's source and view filter, coordinates
#: NaN, named ``__dash_keyproxy``, which draws its layer's legend key and
#: nothing in the plot.
KEY_PROXY_TAG = "dash_key_proxy"
KEY_PROXY_NAME = "__dash_keyproxy"

#: A key proxy's own parts in the page's JSON: what it alone holds.
_KEY_PROXY_PARTS = ("glyph", "selection_glyph", "nonselection_glyph",
                    "hover_glyph", "muted_glyph", "view")


def is_key_proxy(r):
    """Whether *r* -- a renderer model, or a renderer's model dict in the
    page's JSON -- is a legend-only key proxy (tag ``dash_key_proxy`` or
    name ``__dash_keyproxy``)."""
    if isinstance(r, dict):
        attrs = r.get("attributes", r)
        if not isinstance(attrs, dict):
            return False
        name, tags = attrs.get("name"), attrs.get("tags")
    else:
        name, tags = getattr(r, "name", None), getattr(r, "tags", None)
    if str(name or "") == KEY_PROXY_NAME:
        return True
    return any(t == KEY_PROXY_TAG for t in (tags or ())
               if isinstance(t, str))


def drawn_renderers(fig):
    """*fig*'s renderers (a figure, or a list of renderers) without the
    legend-only key proxies: what the plot draws.  Since WP-43 LT-21 every
    marker layer a legend keys has a proxy, so a count or an unpacking of a
    figure's glyph renderers reads this.  Since WP-47 basic:PT-4 a bar's,
    bin's or rbar's stroke is drawn by an outline-only companion renderer
    (tagged ``dash_outline``, reached as the fill's ``_dash_outline``),
    left out here with the proxies: the layer's glyphs are the fills."""
    rends = fig.renderers if hasattr(fig, "renderers") else fig
    return [r for r in list(rends or ()) if not is_key_proxy(r)
            and "dash_outline" not in (getattr(r, "tags", None) or ())
            and MLABEL_TAG not in (getattr(r, "tags", None) or ())]


#: The tag on a marker-label renderer and its Text glyphs (WP-47 MS-15).
MLABEL_TAG = "dash_mlabel"


class MarkerLabels:
    """One layer's marker labels, read as the ``LabelSet`` they were drawn
    with until WP-47 MS-15: ``source`` is the renderer's data source,
    ``renderer`` the renderer, and every other attribute the Text glyph's
    (``text``, ``x``, ``y``, ``x_offset``, ``text_color``, ...).  The
    values are the models' own, so a pin on them reads what the page
    draws."""

    def __init__(self, renderer):
        self.renderer = renderer
        self.source = renderer.data_source

    def __getattr__(self, name):
        # The glyph's properties; the renderer's own (x_range_name, level,
        # view, visible) where the glyph has none.
        g = self.renderer.glyph
        if name in g.properties():
            return getattr(g, name)
        return getattr(self.renderer, name)

    def __repr__(self):
        return "MarkerLabels(%r)" % (self.renderer,)


def is_mlabel(r):
    """True for a marker-label renderer (WP-47 MS-15)."""
    return MLABEL_TAG in (getattr(r, "tags", None) or ())


def mlabel_sets(fig):
    """The marker labels of *fig* (a figure, a document, or an iterable of
    models or figures) as :class:`MarkerLabels`, in renderer order: what
    a reader of the old ``LabelSet`` in ``fig.center`` reads now."""
    if hasattr(fig, "renderers"):
        rends = list(fig.renderers)
    elif hasattr(fig, "roots") or hasattr(fig, "models"):
        rends = [m for m in (fig.models if hasattr(fig, "models") else ())]
    else:
        rends = []
        for m in fig:
            rends.extend(list(m.renderers) if hasattr(m, "renderers")
                         and not hasattr(m, "glyph") else [m])
    seen, out = set(), []
    for r in rends:
        if (is_mlabel(r) and getattr(r, "glyph", None) is not None
                and id(r) not in seen):
            seen.add(id(r))
            out.append(MarkerLabels(r))
    return out


def stroke_field(r, axis):
    """The source column an outline renderer *r* draws along *axis* ("x"
    or "y"): its field, or, once WP-47 basic:PT-4 insets it, the field its
    ``_DASH_STROKE_RING_JS`` expression reads (``xs``/``ys``)."""
    v = getattr(r.glyph, axis)
    if isinstance(v, str):
        return v
    f = getattr(v, "field", None)
    if isinstance(f, str):
        return f
    e = getattr(v, "expr", None)
    if e is not None and (axis + "s") in (e.args or {}):
        return e.args[axis + "s"][0]
    return v


def without_outlines(rends):
    """*rends* without WP-47 basic:PT-4's outline-only renderers (tagged
    ``dash_outline``): the layer's own glyphs."""
    return [r for r in list(rends or ())
            if "dash_outline" not in (getattr(r, "tags", None) or ())]


#: How a turned layer's names read upright (WP-47 basic:PT-4): an
#: outline expression's edge, glyph kind and spec names, and the
#: argument pairs that belong to one axis each.
# Flipped (D80 batch 6, commit 66bd6316's rarea closing edges): a rarea's
# closing-edge Segment (_dash_rarea_closing, tag dash_rarea_closing) is
# drawn by one expression a coordinate whose "which" names the Segment
# spec (x0, y0, x1, y1) and whose bounds' columns are xs1/ys1, xs2/ys2 (and
# their transforms tx1/ty1, tx2/ty2); the turned layer's carries them
# swapped, as measured on test_horizontal.py's rarea pair 21nov2026.
_STROKE_TURN = {"x": "y", "y": "x", "width": "height", "height": "width",
                "top": "right", "right": "top", "bottom": "left",
                "left": "bottom", "vbar": "hbar", "hbar": "vbar",
                "x0": "y0", "y0": "x0", "x1": "y1", "y1": "x1"}
_STROKE_PAIRS = (("xlog", "ylog"), ("wscr", "hscr"), ("xname", "yname"),
                 ("xs", "ys"), ("tx", "ty"), ("xs1", "ys1"),
                 ("xs2", "ys2"), ("tx1", "ty1"), ("tx2", "ty2"))


def stroke_args_turned(args):
    """The arguments of an upright layer's outline expression
    (``_DASH_STROKE_EXPR_JS``, ``_DASH_STROKE_RING_JS``) as the same
    layer's turned outline carries them: x and y swapped in every edge,
    spec name, glyph kind and per-axis argument."""
    a = dict(args)
    for k in ("which", "kind"):
        if k in a:
            a[k] = _STROKE_TURN.get(a[k], a[k])
    for k in ("sp", "tf"):
        if isinstance(a.get(k), dict):
            a[k] = {_STROKE_TURN.get(n, n): v for n, v in a[k].items()}
    for p, q in _STROKE_PAIRS:
        if p in a or q in a:
            a[p], a[q] = a.get(q), a.get(p)
    if a.get("oth") is not None and "othx" in a:
        a["othx"] = not a["othx"]
    return a


def stroke_expr_plain(v, turned=False):
    """``(code, args)`` of a spec drawn by an outline expression, its
    models named by their class and the figure left out (each mode and
    each figure numbers its own), the arguments turned under *turned*
    (:func:`stroke_args_turned`); None for any other spec."""
    e = getattr(v, "expr", None)
    if type(e).__name__ != "CustomJSExpr":
        return None
    a = {k: x for k, x in dict(e.args or {}).items() if k != "fig"}
    if turned:
        a = stroke_args_turned(a)
    return e.code, json.dumps(a, sort_keys=True,
                              default=lambda o: type(o).__name__)


def _page_id(v):
    return v.get("id") if isinstance(v, dict) else None


def _page_values(v):
    """The values of a JSON map (Bokeh's ``{"type": "map", "entries":
    [[k, v], ...]}`` or a plain dict)."""
    if isinstance(v, dict) and v.get("type") == "map":
        return [e[1] for e in v.get("entries", []) if len(e) == 2]
    if isinstance(v, dict):
        return list(v.values())
    return []


def drawn_page_models(models):
    """*models* -- the page's model dicts (each with ``id``, ``name`` and
    ``attributes``: a flat iterable, a walk of the nested document, or an
    ``{id: model}`` dict) without the legend-only key proxies and the parts
    only they hold (their glyph, their view, their glyph's painter): what
    the page draws.  The JSON form of :func:`drawn_renderers`; returns a
    list, or a dict for a dict."""
    items = list(models.values()) if isinstance(models, dict) \
        else list(models)
    drop = set()
    for m in items:
        if not isinstance(m, dict) or m.get("name") != "GlyphRenderer" \
                or not is_key_proxy(m):
            continue
        drop.add(m.get("id"))
        attrs = m.get("attributes", {})
        for k in _KEY_PROXY_PARTS:
            drop.add(_page_id(attrs.get(k)))
    byid = {}
    for m in items:
        if isinstance(m, dict) and m.get("id") is not None \
                and "attributes" in m:
            byid.setdefault(m["id"], m)
    for gid in list(drop):
        defs = (byid.get(gid) or {}).get("attributes", {}).get("defs")
        for v in (_page_values(defs) if defs is not None else ()):
            drop.add(_page_id(v))
    drop.discard(None)

    def kept(m):
        return not (isinstance(m, dict) and m.get("id") in drop)
    if isinstance(models, dict):
        return {k: m for k, m in models.items() if kept(m)}
    return [m for m in items if kept(m)]


def render_models(renderer):
    """``renderer.render()`` for its models alone: every model is built and
    finished as for the page, but Bokeh's serialisation of the page
    (``file_html``, about two fifths of a render) is skipped.  A test that
    reads the page, or a model's ``document``, calls ``render()``.
    Returns *renderer*."""
    from unittest import mock
    mod = sys.modules[type(renderer).__module__]
    with mock.patch.object(mod, "file_html", _no_page):
        renderer.render()
    return renderer


class _TrialSource:
    """The text ``_dash_trial_render`` compiles, held for ``exec_app``."""

    def __init__(self, source):
        self.source = source


_TRIAL_FILE = "<dash served app>"


@contextlib.contextmanager
def trial_by_blocks(renderer):
    """Inside the block, *renderer*'s ``_dash_trial_render`` runs the app's
    text through ``exec_app`` (its blocks compiled once per process) rather
    than compiling all 3 MB of it afresh: the same namespace, the same
    code, the same draw.  Every other ``compile``/``exec`` the renderer
    makes passes straight through.  ``test_app_loader.py`` pins it."""
    _served_guard("conftest.trial_by_blocks")
    import builtins

    def _compile(source, filename, mode, *a, **k):
        if filename == _TRIAL_FILE and mode == "exec" and not a and not k:
            return _TrialSource(source)
        return builtins.compile(source, filename, mode, *a, **k)

    def _exec(code, *a, **k):
        if isinstance(code, _TrialSource):
            return exec_app(code.source, _TRIAL_FILE, *a, **k)
        return builtins.exec(code, *a, **k)

    from unittest import mock
    with mock.patch.object(renderer, "compile", _compile, create=True), \
            mock.patch.object(renderer, "exec", _exec, create=True):
        yield


#: The generated app's own draw at import, into curdoc(), and the same
#: lines with the draw turned off (same line count, so every line number
#: is the file's).
_APP_IMPORT_DRAW = "\nif __name__ != '__main__':\n    make_document(curdoc())\n"
_APP_NO_IMPORT_DRAW = "\nif False:\n    make_document(curdoc())\n"


def undrawn_app(source):
    """*source*, a generated app's text, with its import-time
    ``make_document(curdoc())`` turned off and nothing else changed.  A
    test that builds its own document draws it once, not twice.  Raises
    ValueError when the text has no such draw, or more than one."""
    _served_guard("conftest.undrawn_app")
    if source.count(_APP_IMPORT_DRAW) != 1:
        raise ValueError("the app's import-time draw was not found once")
    return source.replace(_APP_IMPORT_DRAW, _APP_NO_IMPORT_DRAW)


def load_app(path, name, draw=True):
    """Import the generated app at *path* as module *name*, as
    ``spec.loader.exec_module`` would -- the same module attributes and the
    same text, read and decoded as the import system reads it -- with its
    blocks compiled once per process (see above).  Like ``exec_module`` it
    does not enter the module in ``sys.modules``.

    ``draw=False`` skips the app's import-time ``make_document(curdoc())``
    (``undrawn_app``) for a caller that builds its own document and never
    reads ``curdoc()``: every served document was otherwise built twice."""
    _served_guard("conftest.load_app")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    with open(spec.origin, "rb") as fh:
        data = fh.read()
    if b"\r" in data:
        source = importlib.util.decode_source(data)
    else:
        # decode_source's newline translation has nothing to translate:
        # the text in the encoding it detects, without its slow decoder
        # (about 6 ms of a 3 MB app, 11nov2026).
        import io
        import tokenize
        source = data.decode(tokenize.detect_encoding(
            io.BytesIO(data).readline)[0])
    if not draw:
        source = undrawn_app(source)
    exec_app(source, spec.origin, module.__dict__)
    return module


# ============================================================
# Environment pinning
# ============================================================
# The suite runs under two interpreters, with different libraries (WP-25):
#
#   stata   /Users/billy/anaconda3/bin/python, Stata's c(python_exec): the Python
#           every Stata-built dashboard is rendered with, so the one that
#           ships
#   dev     Python 3.14 with the newer pins (test/requirements-dev.txt)
#
# A green run under one proves nothing about the other.  Measured 24sep2026,
# the first time the suite ran under Stata's Python: its bokeh 3.8 let the
# served app admit a websocket origin bokeh 3.9 refuses, and its pandas 2.3
# blanked a whole date column over one far-future value.  Each run is held
# to the baseline DASH_BASELINE names, or else to the one whose Python it
# runs.  Outside strict mode a drift is a warning -- a developer on another
# machine is legitimately on another build -- but never silent.  In strict
# mode (DASH_STRICT=1, which `make check' sets) it stops the run before any
# test, and any skip turns the run red at its end: a skip is not a pass.
#
# WP-30 P1.33: py311, py311-dev, py312 and py312-dev are the floor matrix's
# stacks (scripts/floor_matrix.sh, make test-floor): the stata pins and the
# dev pins on an older Python, each held by test/requirements-stata.txt or
# test/requirements-dev.txt.  Every entry is a stack both suites pass under,
# and the lowest entry's Python is the declared floor, dash_setup's
# _dash_pymin (test/test_version_floor.py).

_BASELINES = {
    "stata": {"python": "3.13", "bokeh": "3.8", "pandas": "2.3",
              "numpy": "2.3", "scipy": "1.16"},
    "dev": {"python": "3.14", "bokeh": "3.9", "pandas": "3.0",
            "numpy": "2.4", "scipy": "1.17"},
    "py311": {"python": "3.11", "bokeh": "3.8", "pandas": "2.3",
              "numpy": "2.3", "scipy": "1.16"},
    "py311-dev": {"python": "3.11", "bokeh": "3.9", "pandas": "3.0",
                  "numpy": "2.4", "scipy": "1.17"},
    "py312": {"python": "3.12", "bokeh": "3.8", "pandas": "2.3",
              "numpy": "2.3", "scipy": "1.16"},
    "py312-dev": {"python": "3.12", "bokeh": "3.9", "pandas": "3.0",
                  "numpy": "2.4", "scipy": "1.17"},
}


def _mm(version: str) -> str:
    """Return the major.minor prefix of a version string."""
    parts = str(version).split(".")
    return ".".join(parts[:2])


def _running_env() -> dict:
    """The major.minor of the running Python and of each pinned library."""
    import importlib

    actual = {"python": _mm("%d.%d" % sys.version_info[:2])}
    for pkg in ("bokeh", "pandas", "numpy", "scipy"):
        try:
            actual[pkg] = _mm(importlib.import_module(pkg).__version__)
        except Exception:
            actual[pkg] = "missing"
    return actual


def _baseline_name(actual: dict, requested: str = "") -> str:
    """The baseline to hold *actual* to, in three steps: *requested*
    (DASH_BASELINE) when given; else the first baseline *actual* matches in
    every pin; else the first whose Python matches; else "dev".  The full
    match comes first because an older Python has two baselines (py311 and
    py311-dev, WP-30 P1.33), and the first by Python alone is wrong for the
    second's stack."""
    if requested:
        return requested
    for name, env in _BASELINES.items():
        if not _env_drift(actual, env):
            return name
    for name, env in _BASELINES.items():
        if env["python"] == actual.get("python"):
            return name
    return "dev"


def _env_drift(actual: dict, baseline: dict) -> dict:
    """``{pin: (baseline, running)}`` for each pin *actual* misses; empty
    when the running environment matches *baseline*."""
    return {k: (v, actual.get(k, "missing")) for k, v in baseline.items()
            if actual.get(k, "missing") != v}


def _strict() -> bool:
    """Whether this run is strict: DASH_STRICT=1."""
    return os.environ.get("DASH_STRICT", "") == "1"


STATA_BASE_DEFAULT = "/Applications/StataNow/ado/base"
STATA_PLUS_DEFAULT = "~/Library/Application Support/Stata/ado/plus"


def stata_base():
    """Stata's base ado tree: DASH_STATA_BASE, else StataNow's (WP-30 P1.34)."""
    return os.environ.get("DASH_STATA_BASE") or STATA_BASE_DEFAULT


def stata_plus():
    """Stata's PLUS tree: DASH_STATA_PLUS, else the macOS default."""
    return os.path.expanduser(os.environ.get("DASH_STATA_PLUS") or STATA_PLUS_DEFAULT)


def _drift_problem(actual: dict, requested: str = "") -> str:
    """Why *actual* fails its baseline, or "" when it does not."""
    name = _baseline_name(actual, requested)
    if name not in _BASELINES:
        return ("DASH_BASELINE=%s names no baseline; the baselines are %s "
                "(test/conftest.py)." % (name, ", ".join(sorted(_BASELINES))))
    drift = _env_drift(actual, _BASELINES[name])
    if not drift:
        return ""
    return ("the environment differs from the %s baseline (%s); see "
            "_BASELINES in test/conftest.py." % (name, ", ".join(
                f"{k}: baseline {want}, running {got}"
                for k, (want, got) in drift.items())))


def _skip_reason(report) -> str:
    """The reason a skipped report gives."""
    longrepr = report.longrepr
    if isinstance(longrepr, tuple) and len(longrepr) == 3:
        return str(longrepr[2])
    return str(longrepr)


#: (node id, reason) for every test or module skipped in this process.
_SKIPPED: "list[tuple[str, str]]" = []


def pytest_runtest_logreport(report):
    """Record each skipped test for strict mode's verdict.  Under xdist the
    controller receives every worker's reports through this hook."""
    if report.skipped and not hasattr(report, "wasxfail"):
        _SKIPPED.append((report.nodeid, _skip_reason(report)))


def pytest_collectreport(report):
    """Record a module skipped whole at collection (``importorskip``)."""
    if report.skipped:
        _SKIPPED.append((report.nodeid, _skip_reason(report)))


def _strict_verdict(skipped: "list[tuple[str, str]]") -> "list[str]":
    """Strict mode's report on the skips of a run: empty when there were
    none, else the lines to print."""
    if not skipped:
        return []
    lines = ["strict mode (DASH_STRICT=1): %d test(s) skipped, and a skip is "
             "not a pass:" % len(skipped)]
    lines += ["  %s -- %s" % (nodeid, reason) for nodeid, reason in skipped]
    return lines


@pytest.fixture(scope="session", autouse=True)
def pinned_environment():
    """Warn when the interpreter or its libraries drift from their baseline.
    In strict mode the drift has already stopped the run (pytest_sessionstart)."""
    import warnings

    actual = _running_env()
    problem = _drift_problem(actual, os.environ.get("DASH_BASELINE", ""))
    if problem:
        warnings.warn("dash test suite: " + problem + " Results may not be "
                      "comparable to a run under the baseline.", UserWarning)
    return actual


# ============================================================
# Core dataset fixture
# ============================================================

@pytest.fixture
def auto_df():
    """Synthetic 74-row dataset mimicking Stata's auto.dta.

    Used across GlyphMapper, filter, KPI, and pipeline tests.
    Seed is fixed so tests are deterministic.
    """
    np.random.seed(42)
    n = 74
    return pd.DataFrame({
        "mpg":    np.random.randint(12, 40, n).astype(float),
        "weight": np.random.randint(1760, 4840, n).astype(float),
        "price":  np.random.randint(3291, 15906, n).astype(float),
        "length": np.random.randint(142, 233, n).astype(float),
        "foreign": np.random.choice([0, 1], n).astype(float),
        "rep78":   np.random.choice([1.0, 2.0, 3.0, 4.0, 5.0, np.nan], n),
    })


# ============================================================
# Bokeh primitives
# ============================================================

@pytest.fixture
def cds(auto_df):
    """ColumnDataSource built from the synthetic auto DataFrame."""
    return ColumnDataSource(auto_df)


@pytest.fixture
def fig():
    """Blank Bokeh Figure suitable for mapper tests."""
    return figure()


@pytest.fixture
def gm():
    """Default GlyphMapper instance (s2color scheme)."""
    scheme = SchemeParser("s2color")
    return GlyphMapper(OptionTranslator(), scheme)


# ============================================================
# DashRenderer helpers
# ============================================================

def make_spec(
    plots: list,
    *,
    link: str = "",
    filters: "list | None" = None,
    hover: str = "",
    graph_name: str = "g1",
    theme: str = "default",
    extra_graphs: "list | None" = None,
    kpis: "list | None" = None,
) -> dict:
    """Build a minimal DashRenderer spec dict from a list of plot dicts.

    Args:
        plots:         List of plot spec dicts (type, yvar, xvar, options).
        link:          Link spec string, e.g. ``"g1"`` or ``"_all"``.
        filters:       List of filter spec dicts for build_options.filters.
        hover:         Space-separated hover variable list for graph_options.
        graph_name:    Name for the single graph (default ``"g1"``).
        theme:         Bokeh scheme name (default ``"default"``).
        extra_graphs:  Additional graph specs to include alongside the main one.
        kpis:          List of KPI spec dicts.

    Returns:
        A dict conforming to the DashRenderer spec format.
    """
    go: dict = {"name": graph_name}
    if hover:
        go["hover"] = hover

    graphs = [{"plots": plots, "graph_options": go,
                "if_expr": "", "in_expr": ""}]
    if extra_graphs:
        graphs.extend(extra_graphs)

    build: dict = {
        "layout": "auto",
        "link": link,
        "theme": theme,
        "title": "",
        "subtitle": "",
        "registry": graph_name,
    }
    if filters:
        build["filters"] = filters

    return {
        "graphs": graphs,
        "kpis": kpis or [],
        "build_options": build,
    }


def make_data_json(
    df: pd.DataFrame,
    value_labels: "dict | None" = None,
    value_label_names: "dict | None" = None,
    variable_labels: "dict | None" = None,
) -> dict:
    """Serialise a DataFrame to the StataJSON wrapper dict.

    ``variableLabels`` is written as Stata's exporter writes it: an
    unlabelled variable's label is ``""``, exactly what
    ``dash_render._dash_write_stata_data`` writes for it.  This helper used
    to give every variable a label equal to its name, which hid WP-29 P0.3
    (unlabelled variables drawn with blank titles, keys and tooltip rows).

    Args:
        df:               DataFrame whose columns become variableNames.
        value_labels:     Optional ``{labelset: {code: text}}`` mapping.
        value_label_names: Optional ``{varname: labelset}`` mapping.
        variable_labels:  Optional ``{varname: label}``; a variable not named
                          is unlabelled (``""``).

    Returns:
        A ``{"StataJSON": {...}}`` dict suitable for writing to a data JSON file.
    """
    varnames = list(df.columns)
    values = []
    for _, row in df.iterrows():
        entry: dict = {}
        for col in varnames:
            val = row[col]
            entry[col] = None if (isinstance(val, float) and np.isnan(val)) else val
        values.append(entry)

    # A column of texts is a string variable, as jsonio says of one.
    is_string = {v: bool(len(df) and all(
        isinstance(x, str) for x in df[v])) for v in varnames}
    return {"StataJSON": {
        "variableNames": varnames,
        "variableLabels": {v: (variable_labels or {}).get(v, "")
                           for v in varnames},
        "valueLabels": value_labels or {},
        "valueLabelNames": value_label_names or {},
        # BOTH keys: real jsonio emits "variableIsString", while
        # StataAllToJSON's advertised field list says "variableTypeIsString".
        # This helper used to fabricate only the latter, so dash's string-
        # column detection was never exercised against the key production
        # actually sends -- and the bug that every string and date column was
        # coerced to NaN was invisible to the whole suite.
        "variableTypeIsString": is_string,
        "variableIsString": dict(is_string),
        "values": values,
    }}


def make_dr(
    plots: list,
    df: "pd.DataFrame | None" = None,
    *,
    link: str = "",
    filters: "list | None" = None,
    hover: str = "",
    graph_name: str = "g1",
    value_labels: "dict | None" = None,
    value_label_names: "dict | None" = None,
    render: bool = True,
) -> DashRenderer:
    """Build (and optionally render) a DashRenderer from inline Python data.

    Args:
        plots:        List of plot spec dicts.
        df:           DataFrame for the data file.  Defaults to a small
                      synthetic 10-row auto-like dataset when ``None``.
        link:         Link spec for build_options.
        filters:      Filter specs for build_options.filters.
        hover:        Hover variable string for graph_options.hover.
        graph_name:   Graph name (default ``"g1"``).
        value_labels: Optional value-label mapping.
        value_label_names: Optional variable→labelset mapping.
        render:       If ``True`` (default) call ``dr.render()`` before
                      returning.

    Returns:
        A DashRenderer instance (rendered if *render* is True).
    """
    if df is None:
        np.random.seed(42)
        n = 10
        df = pd.DataFrame({
            "mpg":    np.linspace(15, 35, n),
            "weight": np.linspace(2000, 4000, n),
            "price":  np.linspace(4000, 12000, n),
            "foreign": [0.0, 1.0] * (n // 2),
        })

    spec = make_spec(
        plots, link=link, filters=filters, hover=hover, graph_name=graph_name
    )
    data = make_data_json(df, value_labels=value_labels,
                          value_label_names=value_label_names)

    sp, dp, op = [tempfile.mkstemp(s)[1] for s in (".json", ".json", ".html")]
    try:
        with open(sp, "w") as f:
            json.dump(spec, f)
        with open(dp, "w") as f:
            json.dump(data, f)
        dr = DashRenderer(sp, dp, op)
        if render:
            render_models(dr)
    finally:
        for p in (sp, dp, op):
            try:
                os.unlink(p)
            except OSError:
                pass
    return dr
