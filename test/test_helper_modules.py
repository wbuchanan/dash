"""A test file takes helpers from a helper module, never from another test
file (ARCH-6, TR-6.2).

Before ARCH-6, 122 test files were imported by other test files for their
helpers (``test_server_layer_defects`` by 140 of them): running one file
imported, and so collected the fixtures and module state of, files it had
nothing to do with.  The helpers other files use now live in
``test/<x>_helpers.py`` beside ``test/test_<x>.py``.  This file fails when
a test file reads a name from another test file again.

The one pairing left is by design: ``test_<x>_served.py`` holds the served
application's tests of ``test_<x>.py`` and reads that file's own helpers
(test/split_helpers.py).

Nor is a helper written twice: a function that is no test, at the top of
a file or in a class, stands under one name with one body in one place.
What two files share is in a helper module; what they share but for a
path or a value of their own is one function of that path or value
(test/common_helpers.py), bound in each file.
"""
import ast
import functools
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))

#: The reads that stay, each with its reason.
ALLOWED = {
    # a test class's own helper methods, called through the class
    ("test_js_runner", "test_filter_exclude", "TestThePrimarySourceFallback"),
    ("test_js_runner", "test_help_claims_3", "TestAKpiCardCanBeExcluded"),
    ("test_js_runner", "test_help_claims_3",
     "TestAnExclusionHoldsAgainstEveryMove"),
    ("test_filter_exclusion_sets", "test_help_claims_3",
     "TestAnExclusionHoldsAgainstEveryMove"),
    ("test_qualifier_columns", "test_served_filter_move",
     "TestTheReportedCase"),
    ("test_dependency_guards", "test_version_floor",
     "TestTheGeneratedAppEvaluatesNoAnnotationAtImport"),
    # a suspended served file's reads of a helper only served tests use
    ("test_embedded_rows_served", "test_served_filter_move",
     "_served_selection"),
    ("test_help_claims_3_served", "test_filter_exclude", "_served"),
    ("test_style_value_notes_served", "test_option_validation", "_both"),
    # a name the reader itself sets on the module for one test
    ("test_date_range", "test_filter_exclude", "_plain_orig"),
    # the module handed whole to a reader of its names
    ("export_composite_helpers", "test_csp_browser",
     MODULE := "<the module>"),
    ("test_arch_jsvec", "test_mode_parity", MODULE),
    ("test_by_remainder", "test_mode_parity", MODULE),
}


def _twins(a, b):
    """True for ``test_<x>`` and ``test_<x>_served`` (either order), and for
    a file and itself."""
    return a.replace("_served", "") == b.replace("_served", "")


def _owner(name):
    """The test file a module belongs to: ``<x>_helpers`` is
    ``test_<x>``'s."""
    if name.endswith("_helpers") and not name.startswith("test_"):
        return "test_" + name[:-len("_helpers")]
    return name


def reads_of(source, name, test_files):
    """``{(test file, name read)}``: what module *name* (its text *source*)
    reads from the test files in *test_files* other than its own twin.

    ``from test_x import a`` reads ``a``; ``import test_x as t`` reads each
    ``t.a``, each ``setattr(t, "a", ...)`` and, where ``t`` is used any
    other way or not at all, the module itself.  An alias is followed in
    the function that imports it.
    """
    tree = ast.parse(source)
    me = _owner(name)
    parents = {}
    for p in ast.walk(tree):
        for c in ast.iter_child_nodes(p):
            parents[c] = p

    def scope(n):
        p = parents.get(n)
        while p is not None and not isinstance(
                p, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Module)):
            p = parents.get(p)
        return p

    def other(mod):
        return mod in test_files and not _twins(me, mod)
    out, bound, aliases = set(), {}, set()
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module and n.level == 0 \
                and other(n.module):
            out.update((n.module, a.name) for a in n.names)
        elif isinstance(n, ast.Import):
            for a in n.names:
                al = a.asname or a.name
                bound[(scope(n), al)] = a.name if other(a.name) else None
                aliases.add(al)
    seen = {k: set() for k, v in bound.items() if v}
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Name) and n.id in aliases
                and isinstance(n.ctx, ast.Load)):
            continue
        sc = scope(n)
        while sc is not None and (sc, n.id) not in bound:
            sc = scope(sc)
        if sc is None or not bound[(sc, n.id)]:
            continue
        p = parents.get(n)
        if isinstance(p, ast.Attribute) and p.value is n:
            seen[(sc, n.id)].add(p.attr)
        elif isinstance(p, ast.Call) and len(p.args) >= 2 and p.args[0] is n \
                and isinstance(p.args[1], ast.Constant) \
                and isinstance(p.args[1].value, str):
            seen[(sc, n.id)].add(p.args[1].value)
        else:
            seen[(sc, n.id)].add(MODULE)
    for key, names in seen.items():
        out.update((bound[key], a) for a in (names or {MODULE}))
    return out


def repeats(sources):
    """``[(name, [where, ...])]``: the functions of *sources* (``{module:
    text}``) that are no test, stand at the top of a module or in a class,
    and share both name and body with another; *where* is ``module`` or
    ``module:Class``."""
    seen = {}

    def visit(mod, body, cls):
        for n in body:
            if isinstance(n, ast.ClassDef):
                visit(mod, n.body, n.name)
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                    and not n.name.startswith("test_"):
                text = ast.unparse(ast.Module(body=n.body, type_ignores=[]))
                seen.setdefault((n.name, text), []).append(
                    mod + (":" + cls if cls else ""))
    for mod in sorted(sources):
        visit(mod, ast.parse(sources[mod]).body, None)
    return sorted((name, where) for (name, _text), where in seen.items()
                  if len(where) > 1)


def _modules():
    return {fn[:-3]: os.path.join(HERE, fn) for fn in sorted(os.listdir(HERE))
            if fn.endswith(".py")}


def _helper_modules():
    """The helper modules: ``<x>_helpers.py`` that is not itself a test
    file, less the one that serves the served twins."""
    return sorted(m for m in _modules() if m.endswith("_helpers")
                  and not m.startswith("test_") and m != "split_helpers")


@functools.lru_cache(maxsize=None)
def _all_reads():
    mods = _modules()
    tests = {m for m in mods if m.startswith("test_")}
    out = set()
    for name, path in mods.items():
        with open(path, encoding="utf-8") as fh:
            for mod, attr in reads_of(fh.read(), name, tests):
                out.add((name, mod, attr))
    return frozenset(out)


class TestTheReader:

    TESTS = {"test_a", "test_a_served", "test_b"}

    def test_a_from_import_and_an_alias(self):
        src = ("from test_b import one, two as deux\n"
               "import test_b as tb\n"
               "x = tb.three\n"
               "def f(mp):\n"
               "    mp.setattr(tb, 'four', 1)\n")
        assert reads_of(src, "test_a", self.TESTS) == {
            ("test_b", "one"), ("test_b", "two"), ("test_b", "three"),
            ("test_b", "four")}

    def test_the_module_itself(self):
        assert reads_of("import test_b\n", "test_a", self.TESTS) == {
            ("test_b", MODULE)}
        assert reads_of("import test_b as tb\nuse(tb)\n", "test_a",
                        self.TESTS) == {("test_b", MODULE)}

    def test_an_alias_is_followed_in_its_own_function(self):
        src = ("def f():\n"
               "    import b_helpers as tb\n"
               "    return tb.one\n"
               "def g():\n"
               "    import test_b as tb\n"
               "    return tb.two\n")
        assert reads_of(src, "test_a", self.TESTS) == {("test_b", "two")}

    def test_a_twin_and_a_helper_module_s_own_file_are_not_another_file(self):
        assert reads_of("from test_a import one\n", "test_a_served",
                        self.TESTS) == set()
        assert reads_of("import test_a_served as s\ns.one\n", "test_a",
                        self.TESTS) == set()
        assert reads_of("from test_a import one\n", "a_helpers",
                        self.TESTS) == set()
        assert reads_of("from test_b import one\n", "a_helpers",
                        self.TESTS) == {("test_b", "one")}

    def test_a_repeat_is_one_name_with_one_body(self):
        one = "def _h(a):\n    return a + 1\n"
        src = {"test_a": one + "def test_x():\n    pass\n",
               "b_helpers": "class K:\n    def _h(self, a):\n"
                            "        return a + 1\n",
               # another body under the name, the body under another name
               "test_c": "def _h(a):\n    return a + 2\n"
                         "def _g(a):\n    return a + 1\n"
                         "def test_x():\n    pass\n"}
        assert repeats(src) == [("_h", ["b_helpers:K", "test_a"])]
        assert repeats({"test_a": one, "test_c": src["test_c"]}) == []

    def test_twins_and_owners(self):
        assert _twins("test_a", "test_a_served") and _twins("test_a", "test_a")
        assert not _twins("test_a", "test_b")
        assert _owner("a_helpers") == "test_a" and _owner("test_a") == "test_a"
        assert _owner("test_a_helpers") == "test_a_helpers"

    def test_the_scan_reads_this_folder(self):
        mods = _modules()
        assert "test_helper_modules" in mods and "conftest" in mods
        assert len(_helper_modules()) > 100
        assert "split_helpers" not in _helper_modules()
        assert not [m for m in _helper_modules() if m.startswith("test_")]
        assert all(len(r) == 3 for r in _all_reads())


def test_no_test_file_reads_another_test_file():
    extra = sorted(_all_reads() - ALLOWED)
    assert not extra, (
        "a test file reads names from another test file; move what it "
        "reads to that file's helper module (test/<x>_helpers.py) and "
        "import it from there:\n" + "\n".join(
            "  %s reads %s.%s" % r for r in extra))


def test_every_allowed_read_is_still_there():
    gone = sorted(ALLOWED - _all_reads())
    assert not gone, "remove from ALLOWED: %r" % (gone,)


def test_no_helper_is_written_twice():
    src = {}
    for name, path in _modules().items():
        if name.startswith("test_") or name.endswith("_helpers"):
            with open(path, encoding="utf-8") as fh:
                src[name] = fh.read()
    again = repeats(src)
    assert not again, (
        "a helper stands more than once; keep it in one helper module "
        "(test/<x>_helpers.py, or test/common_helpers.py) and import it:\n"
        + "\n".join("  %s in %s" % (n, ", ".join(w)) for n, w in again))


@pytest.mark.parametrize("name", _helper_modules())
def test_a_helper_module_holds_no_test(name):
    """pytest collects ``test_*.py`` alone, so a test left in a helper
    module would never run."""
    with open(_modules()[name], encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    for n in tree.body:
        if isinstance(n, ast.ClassDef):
            assert not n.name.startswith("Test"), n.name
        elif isinstance(n, ast.FunctionDef):
            assert not n.name.startswith("test_"), n.name
