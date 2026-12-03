"""Every function dash_render.py defines names the test that exercises it.

WP-24, AC-24.3, and CLAUDE.md rule 4: "Every function for every feature must
have a unit test."  ``test/function_test_map.py`` holds the names:

* ``FUNCTIONS`` maps every function to one pytest node id -- every ``def`` in
  dash_render.py at any depth (module-level functions, methods, functions
  nested in either), and every function the generated server app defines
  for itself (the template's ``make_document``, its callbacks, the rate
  limiter; keyed ``app:<qualname>``).  The app's other functions are copies
  of dash_render.py's, written by ``inspect.getsource``, and are the same
  entries.
* ``DEAD`` listed the functions nothing calls in either mode and no test
  runs, each with the evidence, for WP-26 (dead code removal) -- which
  deleted all ten (24sep2026).  It stays, empty: a function nothing calls
  is deleted, not listed.
* ``TEST_ONLY`` lists the functions only tests call, KEPT ON PURPOSE, each
  with the reason: the two test seams and the parity guards' plot-type
  oracle WP-26 kept.  Each has a test, so each is in ``FUNCTIONS`` too.

This file keeps the map honest on every ordinary run, in a second or two:

* a function added to dash_render.py -- or to the app template -- without an
  entry fails ``test_every_function_has_an_entry``;
* an entry for a function that is gone fails ``test_no_entry_is_stale``;
* an entry naming a test file, class or function that does not exist fails
  ``test_every_named_test_exists``;
* a ``DEAD`` or ``TEST_ONLY`` function that code which runs in either mode
  has started to reach fails ``test_dead_and_test_only_stay_unreachable``:
  it needs a behavioural test (and a ``FUNCTIONS`` entry) now;
* a function that no code which runs in either mode reaches, and that
  ``TEST_ONLY`` does not keep with a reason -- one only its tests call, or
  one nothing calls at all -- fails
  ``test_what_nothing_runs_is_kept_on_purpose`` (WP-26): delete it, or keep
  it in ``TEST_ONLY`` with the reason;
* anything in ``DEAD`` fails ``test_nothing_is_listed_dead``.

Whether each named test really executes its function is MEASURED, not
checked here: ``scripts/fncov/run_fncov.sh`` runs the whole suite under a
standard-library recorder and lists every function never executed;
``DASH_FNCOV_PER_TEST=1`` with ``scripts/fncov/fncov_report.py --check-map``
lists every entry whose test did not execute it; and
``scripts/fncov/fncov_mutate.py`` breaks each function and runs the tests
that execute it.
"""
import ast
import os
import re
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(_ROOT, "scripts", "fncov"))
sys.path.insert(0, _HERE)

import fncov_reach  # noqa: E402
import fncov_report as fr  # noqa: E402
import function_test_map  # noqa: E402
from function_test_map import (DASH_MAGIC_FUNCTIONS, DEAD,  # noqa: E402
                               DORMANT_SERVED, FUNCTIONS,
                               NAMED_TEST_SUSPENDED, SETUP_FUNCTIONS,
                               TEST_ONLY)
from common_helpers import _render_open  # noqa: E402

_RENDER = os.path.join(_ROOT, "dash_render.py")

#: These tests draw one app only to list the functions its template
#: defines (``universe``): they guard the map over the dormant served
#: code and stay active while the served application is suspended.
pytestmark = pytest.mark.served_guard
_NODE = re.compile(r"^test/(test_\w+\.py)::(\w+)(?:::(\w+))?$")


def xdist_group_of(item):
    """One worker for the file (conftest reads this name): its module
    fixtures (the reachable functions, about 8 s) then run once, not once
    on each worker its tests land on (27nov2026: 35 s for 13 tests)."""
    return "function-test-map"


@pytest.fixture(scope="module")
def universe():
    """Every function key, dash_render.py's inventory, the template's
    functions, and the keys code that runs in either mode can reach."""
    render = fr.render_inventory(_RENDER)
    app_src = fr.sample_app_source()
    amap = fr.app_map(render, app_src)
    template = {fr.TEMPLATE + q for q, t in amap.items() if t is None}
    with _render_open() as fh:
        render_reach, _ = fncov_reach.reachable(ast.parse(fh.read()))
    app_reach, _ = fncov_reach.reachable(ast.parse(app_src))
    reach = set(render_reach)
    for q in app_reach:
        if q in amap:
            reach.add(amap[q] or fr.TEMPLATE + q)
    return {"everything": set(render) | template, "render": render,
            "template": template, "reach": reach}


def test_the_universe_is_the_whole_file(universe):
    """Guards the guard: a walk that found nothing would pass the rest."""
    everything, render = universe["everything"], universe["render"]
    kinds = {info["kind"] for info in render.values()}
    assert kinds == {"module", "method", "nested"}, kinds
    assert len(render) >= 400, len(render)
    assert len(universe["template"]) >= 30, sorted(universe["template"])
    for key in ("DashRenderer.render", "GlyphMapper.map_scatter",
                "ServerAppBuilder._generate_app_source",
                "_dash_build_hover.<locals>._cols_of",
                "app:make_document",
                "app:make_document.<locals>._make_filter_cb."
                "<locals>._on_filter_change",
                "app:_RateLimiter.is_allowed"):
        assert key in everything, key
    # A copy is not a template function: the app's GlyphMapper is
    # dash_render.py's, and so is the static method it writes as a plain
    # function.
    assert "app:GlyphMapper.map_scatter" not in everything
    assert "app:_histogram_grid" not in everything
    # And the call graph reaches what production obviously runs, so an
    # empty one cannot pass the unreachability check below.
    for key in ("main", "DashRenderer.render", "ServerAppBuilder.build",
                "app:make_document", "GlyphMapper.map_scatter"):
        assert key in universe["reach"], key


def test_every_function_has_an_entry(universe):
    missing = sorted(universe["everything"] - set(FUNCTIONS) - set(DEAD))
    assert not missing, (
        "%d function(s) in dash_render.py (or the app it generates) have no "
        "entry in test/function_test_map.py -- write a behavioural test for "
        "each and name it in FUNCTIONS (CLAUDE.md rule 4), or, if nothing "
        "calls it, delete it (WP-26):\n  %s"
        % (len(missing), "\n  ".join(missing)))


def test_no_entry_is_stale(universe):
    stale = sorted((set(FUNCTIONS) | set(DEAD) | set(TEST_ONLY))
                   - universe["everything"])
    assert not stale, (
        "test/function_test_map.py names function(s) dash_render.py no "
        "longer defines; remove or rename them:\n  %s" % "\n  ".join(stale))


def test_the_three_lists_agree():
    """DEAD has no test; TEST_ONLY has one, so it is in FUNCTIONS too, and
    each kept function says why it is kept."""
    assert not sorted(set(FUNCTIONS) & set(DEAD))
    assert not sorted(set(TEST_ONLY) - set(FUNCTIONS))
    assert not sorted(set(TEST_ONLY) & set(DEAD))
    for key, why in list(DEAD.items()) + list(TEST_ONLY.items()):
        assert "WP-26" in why and len(why) > 40, (
            "%s: say why, and for WP-26" % key)
    for key, why in TEST_ONLY.items():
        assert "keep" in why, (
            "%s: TEST_ONLY holds what is kept on purpose; say that it is "
            "kept, and why" % key)


def test_nothing_is_listed_dead():
    """WP-26 deleted every function DEAD listed (24sep2026).  A function
    nothing calls is deleted too, not parked here (BR-26.1: every
    definition has a caller or a test)."""
    assert not DEAD, (
        "DEAD lists %s: delete each (WP-26, BR-26.1)" % sorted(DEAD))


def test_what_nothing_runs_is_kept_on_purpose(universe):
    """Every function no code that runs in either mode reaches is one
    TEST_ONLY keeps, with its reason.

    WP-26: a function only its tests call -- a wrapper of the function
    production runs, a second copy of it, a fallback no render takes -- is
    false assurance, a test of code that never runs; so it is deleted and
    its tests pointed at what runs, or kept here with the reason.  The
    reachability is ``fncov_reach``'s name-based call graph, which errs
    only towards "reachable", so what it reports unreached no code that
    runs refers to.  A function nothing calls at all, test or code, fails
    here as well as in ``test_every_function_has_an_entry``."""
    unreached = universe["everything"] - universe["reach"]
    loose = sorted(unreached - set(TEST_ONLY) - set(DEAD))
    assert not loose, (
        "no code that runs in either mode reaches %d function(s) -- only "
        "tests call them, or nothing does.  Delete each and point its tests "
        "at the function production runs, or, if it is a test seam kept on "
        "purpose, list it in TEST_ONLY with the reason:\n  %s"
        % (len(loose), "\n  ".join(loose)))


_DEFS = {}


def _defs_of(rel):
    """{(class or None, function)} a test file defines, parsed once -- a
    class's methods including those it inherits from the file's own
    classes, as pytest collects them."""
    if rel not in _DEFS:
        path = os.path.join(_ROOT, rel)
        found = set()
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            own, bases = {}, {}
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    found.add((None, node.name))
                elif isinstance(node, ast.ClassDef):
                    own[node.name] = {
                        s.name for s in node.body
                        if isinstance(s, (ast.FunctionDef,
                                          ast.AsyncFunctionDef))}
                    bases[node.name] = [b.id for b in node.bases
                                        if isinstance(b, ast.Name)]

            def methods(cls, seen=()):
                if cls not in own or cls in seen:
                    return set()
                out = set(own[cls])
                for b in bases[cls]:
                    out |= methods(b, seen + (cls,))
                return out

            for cls in own:
                found |= {(cls, m) for m in methods(cls)}
        _DEFS[rel] = found
    return _DEFS[rel]


def test_every_named_test_exists():
    bad = []
    for key, node in sorted(FUNCTIONS.items()):
        m = _NODE.match(node)
        if not m:
            bad.append("%s: %r is not test/test_x.py::[Class::]test" % (
                key, node))
            continue
        rel = "test/" + m.group(1)
        cls, fn = (m.group(2), m.group(3)) if m.group(3) else (
            None, m.group(2))
        if not fn.startswith("test"):
            bad.append("%s: %s does not name a test function" % (key, node))
        elif (cls, fn) not in _defs_of(rel):
            bad.append("%s: %s does not exist" % (key, node))
    assert not bad, "\n".join(bad)


def test_dead_and_test_only_stay_unreachable(universe):
    """Nothing that runs in either mode -- dash_render.py's module code and
    ``main``, or a generated app's module code, ``make_document`` and its
    launcher -- reaches a DEAD or TEST_ONLY function, by a name-based call
    graph that can only err towards "reachable" (``fncov_reach.py``)."""
    revived = sorted((set(DEAD) | set(TEST_ONLY)) & universe["reach"])
    assert not revived, (
        "code that runs in either mode now reaches these; give each a "
        "behavioural test, name it in FUNCTIONS, and take it off DEAD or "
        "TEST_ONLY:\n  " + "\n  ".join(revived))


def test_every_dash_setup_lib_function_names_its_test():
    """dash_setup_lib.py (WP-29 P0.19) is held as dash_render.py is: every
    function and method it defines, by qualified name (<locals> included),
    is a key of SETUP_FUNCTIONS, and each names a test that exists."""
    path = os.path.join(_ROOT, "dash_setup_lib.py")
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    names = set()

    def walk(node, prefix):
        for n in ast.iter_child_nodes(node):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                names.add(prefix + n.name)
                walk(n, prefix + n.name + ".<locals>.")
            elif isinstance(n, ast.ClassDef):
                walk(n, prefix + n.name + ".")
            else:
                walk(n, prefix)
    walk(tree, "")
    assert len(names) >= 20, sorted(names)
    assert "stata_venv" in names and "VenvPathError.__init__" in names
    assert names == set(SETUP_FUNCTIONS), (
        sorted(names - set(SETUP_FUNCTIONS)), sorted(set(SETUP_FUNCTIONS) - names))
    bad = []
    for key, node in sorted(SETUP_FUNCTIONS.items()):
        m = _NODE.match(node)
        if not m or not m.group(3):
            bad.append("%s: %r is not test/test_x.py::Class::test" % (key, node))
            continue
        if (m.group(2), m.group(3)) not in _defs_of("test/" + m.group(1)):
            bad.append("%s: %s does not exist" % (key, node))
    assert not bad, "\n".join(bad)


def test_every_dash_magic_function_names_its_test():
    """dash_magic.py (WP-51) is held as dash_setup_lib.py is: every function
    and method it defines, by qualified name (<locals> included), is a key
    of DASH_MAGIC_FUNCTIONS, and each names a test that exists."""
    path = os.path.join(_ROOT, "dash_magic.py")
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    names = set()

    def walk(node, prefix):
        for n in ast.iter_child_nodes(node):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                names.add(prefix + n.name)
                walk(n, prefix + n.name + ".<locals>.")
            elif isinstance(n, ast.ClassDef):
                walk(n, prefix + n.name + ".")
            else:
                walk(n, prefix)
    walk(tree, "")
    assert len(names) >= 10, sorted(names)
    assert "rewrite_cell" in names
    assert names == set(DASH_MAGIC_FUNCTIONS), (
        sorted(names - set(DASH_MAGIC_FUNCTIONS)),
        sorted(set(DASH_MAGIC_FUNCTIONS) - names))
    bad = []
    for key, node in sorted(DASH_MAGIC_FUNCTIONS.items()):
        m = _NODE.match(node)
        if not m or not m.group(3):
            bad.append("%s: %r is not test/test_x.py::Class::test" % (key, node))
            continue
        if (m.group(2), m.group(3)) not in _defs_of("test/" + m.group(1)):
            bad.append("%s: %s does not exist" % (key, node))
    assert not bad, "\n".join(bad)



# ============================================================
# The served application, suspended (25nov2026)
# ============================================================

def _suspended_whole(node, listing):
    """Whether the list suspends the named test whole (a test split by its
    mode parameter still runs)."""
    rel, _, test = node.partition("::")
    return rel in listing["files"] or listing["tests"].get(rel, {}).get(
        test) is True


def test_the_dormant_served_functions_are_named_and_only_they_are_excused():
    """A function whose named test is suspended with the served
    application is in exactly one of two named sets: DORMANT_SERVED, the
    served application's own functions (the app template's, or one only
    the served application reaches), and NAMED_TEST_SUSPENDED, a function
    the saved page runs too whose named test builds an app.  No other
    function's named test is suspended, and no function is in a set whose
    named test still runs."""
    sys.path.insert(0, os.path.join(_ROOT, "scripts"))
    import conftest
    import served_tests
    listing = conftest._served_list()
    assert listing["tests"], "test/served_suspended.json was not read"
    suspended = {key for key, node in FUNCTIONS.items()
                 if _suspended_whole(node, listing)}
    assert suspended == set(DORMANT_SERVED) | set(NAMED_TEST_SUSPENDED), (
        sorted(suspended ^ (set(DORMANT_SERVED) | set(NAMED_TEST_SUSPENDED))))
    assert not set(DORMANT_SERVED) & set(NAMED_TEST_SUSPENDED)
    served = set(served_tests.served_names(_ROOT)["functions"]) | set(
        served_tests.SERVED_ROOTS)
    for key in DORMANT_SERVED:
        assert key.startswith(fr.TEMPLATE) or key.split(".")[0] in served, (
            "%s is not the served application's own" % key)
    for key in NAMED_TEST_SUSPENDED:
        assert not key.startswith(fr.TEMPLATE) \
            and key.split(".")[0] not in served, key
    # The sets are real: the builder and the app's own entry point are
    # dormant, and the renderer is not.
    assert "ServerAppBuilder._generate_app_source" in DORMANT_SERVED
    assert "app:make_document" in DORMANT_SERVED
    assert "DashRenderer.render" not in suspended
    assert len(DORMANT_SERVED) >= 100, len(DORMANT_SERVED)


def test_no_setup_or_magic_function_lost_its_test_to_the_suspension():
    import conftest
    listing = conftest._served_list()
    lost = sorted(key for table in (SETUP_FUNCTIONS, DASH_MAGIC_FUNCTIONS)
                  for key, node in table.items()
                  if _suspended_whole(node, listing))
    assert not lost, lost


def test_the_suspended_sets_are_read_from_the_committed_list(tmp_path,
                                                             monkeypatch):
    assert function_test_map._suspended("dormant_served") == DORMANT_SERVED
    assert function_test_map._suspended("no such set") == frozenset()
    monkeypatch.setattr(function_test_map, "__file__",
                        str(tmp_path / "function_test_map.py"))
    assert function_test_map._suspended("dormant_served") == frozenset()
