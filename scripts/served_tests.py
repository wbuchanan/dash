#!/usr/bin/env python3
"""Which tests exercise the served application (suspended 25nov2026).

``dash serve`` and ``dash build, server`` stop with an error while the
served application is suspended; its Python stays in dash_render.py and its
tests stay in test/, switched off.  This script reads the test files -- it
imports none and runs nothing -- and decides, test by test, whether a test
exercises the served application.  It writes ``test/served_suspended.json``,
which ``test/conftest.py`` reads: without ``DASH_SERVED_TESTS=1`` the
listed tests are deselected at collection and a wholly served file is not
collected.  ``test/test_served_tests.py`` fails when the committed list is
not what this script writes.

    python3 scripts/served_tests.py --write     rewrite the list
    python3 scripts/served_tests.py --check     exit 1 when it is stale
    python3 scripts/served_tests.py --summary   the counts

A test is served when its body, its decorators, its class's or module's
setup, a fixture it takes or a helper it calls (through any number of
calls, in any test module) refers to:

* ``ServerAppBuilder``, one of its own methods, the launcher or the
  trial draw (``SERVED_ROOTS``);
* a conftest helper that compiles or runs a generated app (``APP_HELPERS``),
  or a module that is a generated app (``SERVED_MODULES``);
* the served mode by name: ``mode="server"``, ``"--mode", "server"``,
  ``"--launch"``, or the ``serve`` mark;
* a function of dash_render.py that only the served application reaches
  (``render_names``: reached from ``SERVED_ROOTS`` and not from
  ``SAVED_ROOTS`` without passing through a served root) -- unless the
  test also draws a saved page (``SAVED_CLASSES``): that is a saved-page
  test reading a dormant function as its oracle, and it stays active.

The files of the ``dash serve`` command itself (``SERVE_COMMAND_FILES``)
and every ``test_<x>_served.py`` (``SERVED_FILE_END``: the served tests of
``test_<x>.py``, which keeps the saved page's) are listed whole.  The list also names, under ``functions``, the functions
of test/function_test_map.py whose named test it suspends
(``suspended_functions``).

A helper that takes the mode as an argument (``if mode == "saved": ...``)
is read with the value each caller passes, so a test that asks for the
saved page through it is not served.  A test parametrized over modes --
its own parameter or a fixture's -- is split: only the parameter values
under which it reaches the served application are listed.

What it cannot see is caught when the test runs: conftest fails a test
that constructs ``ServerAppBuilder`` or calls an app helper while the
served application is suspended, naming this script.  A test this script
gets wrong is named in ``FORCED``, with the reason.

Pure standard library.
"""
import argparse
import ast
import json
import os
import sys

#: The environment variable that switches the served tests back on.
SWITCH = "DASH_SERVED_TESTS"

#: The committed list, relative to the repository root.
LIST = "test/served_suspended.json"

#: The map of each function to the test that exercises it, and its
#: tables (dash_render.py's functions, dash_setup_lib.py's, dash_magic.py's).
MAP = "test/function_test_map.py"
MAP_TABLES = ("FUNCTIONS", "SETUP_FUNCTIONS", "DASH_MAGIC_FUNCTIONS")

#: The map's table of test seams: functions no code that runs reaches,
#: kept for the tests that read them.  None is a served-only function,
#: though the builder's own lists may name one.
MAP_SEAMS = "TEST_ONLY"

#: dash_render.py's served entry points: the builder of the app, the
#: launcher that runs it, and the builder's trial draw.
SERVED_ROOTS = ("ServerAppBuilder", "_dash_launch_app", "_dash_trial_render")

#: What runs for a saved page or a notebook: the renderer, ``main`` (which
#: reaches the served application only through a served root), and the
#: functions dash.ado and the notebook hook call by name.
SAVED_ROOTS = ("DashRenderer", "main", "_DASH_ADO_ENTRY_POINTS",
               "_DASH_NB_ENTRY_POINTS")

#: conftest's helpers that compile, load or run a generated app's text.
APP_HELPERS = ("compile_app", "exec_app", "load_app", "undrawn_app",
               "trial_by_blocks")

#: Test-folder modules that are themselves a generated app.
SERVED_MODULES = ("serve_dashboard_app",)

#: Test files of the ``dash serve`` command itself (its launcher, its
#: key, its lifecycle, its options), suspended whole: beside the tests
#: that run an app they read dash.ado's and the help file's text about
#: the command, which this script cannot tell from any other text check.
SERVE_COMMAND_FILES = "test_serve_"
#: The end of a file's name that holds the served application's tests of
#: the file named without it (split 27nov2026): test_x_served.py beside
#: test_x.py.  Every test in such a file is served.
SERVED_FILE_END = "_served.py"

#: Test files that guard the dormant served code and stay active whole:
#: the architecture record's tests (ruled 25nov2026).
GUARD_FILES = ("test_arch_record.py",)

#: The mark of a test that builds an app only to guard the dormant code or
#: to inventory it; never listed, and exempt from conftest's runtime check.
GUARD_MARK = "served_guard"

#: Tests this script reads wrongly, by hand: ``{"test/test_x.py":
#: {"Class::test": (True or False, "why")}}``.  True lists the test whole;
#: False keeps it active.
FORCED = {
    "test/test_bokeh_window.py": {
        "TestTheRuntimeCheck::"
        "test_above_the_window_is_one_note_and_the_page_is_written": (
            {"arg": "mode", "served": ["server"], "saved": ["standalone"],
             "other": False},
            "dr.main(..., mode=mode): the mode reaches the renderer through "
            "the test's own parameter, which the reading of a call does "
            "not follow"),
    },
}

#: The values tried for a mode parameter whose list this script cannot
#: read (one built by a function call).
MODE_WORDS = ("saved", "served", "standalone", "server", "inline", "app",
              True, False)

#: dash_render.py's classes that draw the saved page.  A test that draws
#: with one and also calls a function only the served application reaches
#: (as its oracle) is a saved-page test and stays active.
SAVED_CLASSES = ("DashRenderer", "GlyphMapper", "FilterBuilder")

#: What a piece of test code reaches, as bits: APP, the served
#: application itself (the builder, the launcher, an app helper, the
#: served mode by name); HELPER, a function only the served application
#: reaches; SAVED, a class that draws the saved page.
APP, HELPER, SAVED = 1, 2, 4


def is_served(reached):
    """The verdict on what a test reaches: it builds or runs the app, or
    it calls a served-only function and draws no saved page."""
    return bool(reached & APP) or (bool(reached & HELPER)
                                   and not reached & SAVED)


#: Folders, beside test/, whose modules a test may import a helper from.
HELPER_DIRS = ("scripts", "scripts/fncov", "scripts/arch", "scripts/corpus")

#: Files never parsed: generated apps (``SERVED_MODULES``).
_SKIP_PARSE = tuple(m + ".py" for m in SERVED_MODULES)


class _Unknown:
    def __repr__(self):
        return "UNKNOWN"


class _Other:
    """A parameter value equal to no literal: "any other value"."""

    def __repr__(self):
        return "OTHER"


class _Factory:
    """The function a fixture hands its test (``def get(mode): ...;
    return get``), so that the test's call of the fixture's name is read
    as a call of that function."""

    def __init__(self, module, cls, fn, method=False):
        self.module, self.cls, self.fn = module, cls, fn
        self.method = method

    def __repr__(self):
        return "<factory %d>" % id(self.fn)


UNKNOWN = _Unknown()
OTHER = _Other()


# ============================================================
# dash_render.py: what only the served application reaches
# ============================================================

def _identifiers(node):
    """Every name a syntax tree mentions: names, attribute names, and
    strings that are an identifier (the app's copy lists name functions as
    text)."""
    out = set()
    for x in ast.walk(node):
        if isinstance(x, ast.Name):
            out.add(x.id)
        elif isinstance(x, ast.Attribute):
            out.add(x.attr)
        elif (isinstance(x, ast.Constant) and isinstance(x.value, str)
              and x.value.isidentifier()):
            out.add(x.value)
    return out


def _reach(graph, roots, blocked=()):
    """The nodes of *graph* (``{name: names it mentions}``) reached from
    *roots* without passing through a *blocked* node."""
    seen, stack = set(), [r for r in roots if r in graph]
    while stack:
        n = stack.pop()
        if n in seen or n in blocked:
            continue
        seen.add(n)
        stack.extend(m for m in graph[n] if m in graph and m not in seen)
    return seen


def render_names(source):
    """What of dash_render.py (*source*, its text) only the served
    application reaches: ``{"functions": [...], "methods": [...]}``.

    ``functions``: the module-level functions and classes reached from
    ``SERVED_ROOTS`` and not from ``SAVED_ROOTS`` when the walk may not
    pass through a served root.  ``methods``: ``ServerAppBuilder``'s own
    methods whose name nothing outside the served code mentions (so
    ``build``, which other classes define too, is not one)."""
    tree = ast.parse(source)
    graph, defs, methods = {}, set(), []
    for st in tree.body:
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef,
                           ast.ClassDef)):
            graph.setdefault(st.name, set()).update(_identifiers(st))
            defs.add(st.name)
            if isinstance(st, ast.ClassDef) and st.name == SERVED_ROOTS[0]:
                methods = [m.name for m in st.body if isinstance(
                    m, (ast.FunctionDef, ast.AsyncFunctionDef))]
        else:
            targets = [x.id for x in ast.walk(st) if isinstance(x, ast.Name)
                       and isinstance(x.ctx, ast.Store)]
            refs = _identifiers(st)
            for t in targets:
                graph.setdefault(t, set()).update(refs - {t})
    served = _reach(graph, SERVED_ROOTS)
    saved = _reach(graph, SAVED_ROOTS, blocked=set(SERVED_ROOTS))
    only = served - saved
    outside = set()
    for name, refs in graph.items():
        if name not in only:
            outside |= refs
    return {"functions": sorted(n for n in only if n in defs),
            "methods": sorted(m for m in methods
                              if m not in outside and m not in graph
                              and not (m.startswith("__")
                                       and m.endswith("__")))}


# ============================================================
# The test modules
# ============================================================

class Module:
    """One parsed module: its top-level names and its imports."""

    def __init__(self, name, rel, tree):
        self.name, self.rel, self.tree = name, rel, tree
        self.top = {}        # name -> ast node (def, class) or ("assign", expr)
        self.imports = {}    # alias -> ("module", mod) | ("name", mod, attr)
        self.loose = []      # top-level statements that are not definitions
        _fill(self, tree.body, self.top)
        # An import inside a function names the same thing for this
        # script, where no top-level name is spelt the same.
        inner = Module.__new__(Module)
        inner.imports, inner.loose = {}, []
        _fill(inner, [x for x in ast.walk(tree) if isinstance(
            x, (ast.Import, ast.ImportFrom))], {})
        for alias, what in inner.imports.items():
            if alias not in self.top:
                self.imports.setdefault(alias, what)


def _modname(dotted):
    """``test.test_x`` and ``scripts.arch.record`` by their last part."""
    return dotted.rsplit(".", 1)[-1]


def _fill(module, body, top):
    for st in body:
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef,
                           ast.ClassDef)):
            top[st.name] = st
        elif isinstance(st, ast.Import):
            for a in st.names:
                module.imports[a.asname or a.name.split(".")[0]] = (
                    "module", _modname(a.name) if a.asname
                    else a.name.split(".")[0])
        elif isinstance(st, ast.ImportFrom):
            for a in st.names:
                module.imports[a.asname or a.name] = (
                    "name", _modname(st.module or ""), a.name)
        elif isinstance(st, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = st.targets if isinstance(st, ast.Assign) else [st.target]
            value = st.value
            for t in targets:
                for x in ast.walk(t):
                    if isinstance(x, ast.Name) and value is not None:
                        top[x.id] = ("assign", value)
        elif isinstance(st, (ast.If, ast.Try, ast.With, ast.For, ast.While)):
            # A guarded import or definition is still a top-level name.
            for field in ("body", "orelse", "finalbody"):
                _fill(module, getattr(st, field, []) or [], top)
            for h in getattr(st, "handlers", []) or []:
                _fill(module, h.body, top)
            if not isinstance(st, (ast.If, ast.Try)):
                module.loose.append(st)
        else:
            module.loose.append(st)


def load_modules(root):
    """``{module name: Module}`` for test/*.py and the helper folders of
    *root*; a test-folder module wins a name clash."""
    out = {}
    for folder in HELPER_DIRS[::-1] + ("test",):
        path = os.path.join(root, folder)
        if not os.path.isdir(path):
            continue
        for fn in sorted(os.listdir(path)):
            if not fn.endswith(".py") or fn in _SKIP_PARSE:
                continue
            with open(os.path.join(path, fn), encoding="utf-8") as fh:
                try:
                    tree = ast.parse(fh.read())
                except SyntaxError:
                    continue
            out[fn[:-3]] = Module(fn[:-3], folder + "/" + fn, tree)
    return out


def _decorator_name(dec):
    """``pytest.mark.parametrize`` for ``@pytest.mark.parametrize(...)``."""
    node = dec.func if isinstance(dec, ast.Call) else dec
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    return ".".join(reversed(parts))


def _is_fixture(fn):
    return any(_decorator_name(d).split(".")[-1] == "fixture"
               for d in getattr(fn, "decorator_list", []))


def _fixture_call(fn):
    for d in fn.decorator_list:
        if _decorator_name(d).split(".")[-1] == "fixture":
            return d if isinstance(d, ast.Call) else None
    return None


def _kw(call, name):
    if call is None:
        return None
    for k in call.keywords:
        if k.arg == name:
            return k.value
    return None


def _params_of(fn):
    a = fn.args
    return [x.arg for x in a.posonlyargs + a.args + a.kwonlyargs]


def _defaults_of(fn):
    """``{parameter: default expression}``."""
    a = fn.args
    pos = a.posonlyargs + a.args
    out = dict(zip([x.arg for x in pos[len(pos) - len(a.defaults):]],
                   a.defaults))
    for x, d in zip(a.kwonlyargs, a.kw_defaults):
        if d is not None:
            out[x.arg] = d
    return out


class Scanner:
    """Decides which tests under *root* exercise the served application."""

    def __init__(self, root, modules=None, names=None):
        self.root = root
        self.modules = modules if modules is not None else load_modules(root)
        if names is None:
            names = served_names(root)
        self.functions = set(names["functions"]) | set(SERVED_ROOTS)
        self.core = set(SERVED_ROOTS) | set(names["methods"])
        # As a bare attribute (``x._glyph_layer_lines``, whatever x is) a
        # served name counts only when no scanned module defines a name
        # of its own spelt the same (a test helper called ``_frame``).
        self.attrs = (self.functions | set(names["methods"])) - _defined(
            self.modules)
        self._memo = {}
        self._busy = set()
        self._skip = frozenset()
        self._assigned = {}

    # ---------------------------------------------------- name lookup

    def lookup(self, module, name, seen=()):
        """What *name* is in *module*: ``("reached", bits)``, ``("def",
        module, node)``, ``("assign", module, expr)``, ``("module", name)`` or
        None."""
        if (module.name, name) in seen:
            return None
        if name in module.top:
            node = module.top[name]
            if isinstance(node, tuple):
                # ``_figs = other._figs``: the function itself.
                expr, got = node[1], None
                here = seen + ((module.name, name),)
                if isinstance(expr, ast.Name):
                    got = self.lookup(module, expr.id, here)
                elif isinstance(expr, ast.Attribute) and isinstance(
                        expr.value, ast.Name):
                    what = self.lookup(module, expr.value.id, here)
                    if what and what[0] == "module":
                        got = self.attr_of(what[1], expr.attr, here)
                if got and got[0] in ("def", "reached"):
                    return got
                return ("assign", module, node[1])
            return ("def", module, node)
        imp = module.imports.get(name)
        if imp is None:
            return None
        if imp[0] == "module":
            return ("module", imp[1])
        mod, attr = imp[1], imp[2]
        if attr in self.modules and mod in ("test", "scripts", ""):
            return ("module", attr)
        return self.attr_of(mod, attr, seen + ((module.name, name),))

    def attr_of(self, modname, attr, seen=()):
        """What ``<modname>.<attr>`` is, as ``lookup`` answers."""
        if modname in SERVED_MODULES:
            return ("reached", APP)
        if modname == "dash_render":
            bits = self.bits(attr)
            return ("reached", bits) if bits else None
        if modname == "conftest" and attr in APP_HELPERS:
            return ("reached", APP)
        other = self.modules.get(modname)
        if other is None:
            return None
        return self.lookup(other, attr, seen)

    def bits(self, name):
        """What a dash_render.py name reaches: APP for a served entry
        point or a method of the builder, HELPER for any other function
        only the served application reaches, SAVED for a class that draws
        the saved page, else 0."""
        if name in self.core:
            return APP
        if name in self.functions:
            return HELPER
        return SAVED if name in SAVED_CLASSES else 0

    def mro(self, module, cls, seen=()):
        """``[(module, class node)]``: *cls* and the bases this script can
        find, nearest first."""
        if seen:
            return self._mro(module, cls, seen)
        key = ("mro", id(module), id(cls))
        if key not in self._memo:
            self._memo[key] = self._mro(module, cls, ())
        return self._memo[key]

    def _mro(self, module, cls, seen):
        out = [(module, cls)]
        for b in cls.bases:
            got = None
            if isinstance(b, ast.Name):
                got = self.lookup(module, b.id)
            elif isinstance(b, ast.Attribute) and isinstance(b.value,
                                                             ast.Name):
                m = self.lookup(module, b.value.id)
                if m and m[0] == "module":
                    got = self.attr_of(m[1], b.attr)
            if (got and got[0] == "def" and isinstance(got[2], ast.ClassDef)
                    and id(got[2]) not in seen):
                out += self._mro(got[1], got[2], seen + (id(cls),))
        return out

    def member(self, module, cls, name):
        """``(module, node or ("assign", expr))`` for ``self.<name>`` in
        *cls* or a base, else None."""
        for mod, c in self.mro(module, cls):
            for st in c.body:
                if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef,
                                   ast.ClassDef)) and st.name == name:
                    return mod, st
                if isinstance(st, ast.Assign):
                    for t in st.targets:
                        if isinstance(t, ast.Name) and t.id == name:
                            return mod, ("assign", st.value)
        return None

    # ------------------------------------------------- constant values

    def value(self, node, env, ctx=None):
        """The value of an expression under *env* (``{name: value}``), or
        UNKNOWN.  Truth values are three-valued.  With *ctx* (``(module,
        class)``) the name of a helper function is that function (a
        ``_Factory``), so ``run = _saved if mode == "saved" else _served``
        is read."""
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in env or ctx is None:
                return env.get(node.id, UNKNOWN)
            return self.helper(self.lookup(ctx[0], node.id))
        if isinstance(node, ast.IfExp):
            t = self.truth(node.test, env)
            if t is UNKNOWN:
                return UNKNOWN
            return self.value(node.body if t else node.orelse, env, ctx)
        if (isinstance(node, ast.Attribute) and node.attr == "param"
                and isinstance(node.value, ast.Name)
                and node.value.id == "request"):
            return env.get("request.param", UNKNOWN)
        if isinstance(node, ast.Attribute) and ctx is not None:
            return self.helper(self.attribute(node, ctx))
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            vals = [self.value(e, env) for e in node.elts]
            return UNKNOWN if any(v is UNKNOWN for v in vals) else tuple(vals)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            v = self.truth(node.operand, env)
            return UNKNOWN if v is UNKNOWN else not v
        if isinstance(node, ast.BoolOp):
            vals = [self.truth(v, env) for v in node.values]
            if isinstance(node.op, ast.And):
                if any(v is False for v in vals):
                    return False
                return UNKNOWN if any(v is UNKNOWN for v in vals) else True
            if any(v is True for v in vals):
                return True
            return UNKNOWN if any(v is UNKNOWN for v in vals) else False
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            a = self.value(node.left, env)
            b = self.value(node.comparators[0], env)
            if a is UNKNOWN or b is UNKNOWN:
                return UNKNOWN
            op = node.ops[0]
            if isinstance(op, (ast.Eq, ast.Is)):
                return _same(a, b)
            if isinstance(op, (ast.NotEq, ast.IsNot)):
                return not _same(a, b)
            if isinstance(op, (ast.In, ast.NotIn)) and isinstance(b, tuple):
                inside = any(_same(a, x) for x in b)
                return inside if isinstance(op, ast.In) else not inside
        return UNKNOWN

    def helper(self, got):
        """The ``_Factory`` of a function ``lookup`` or ``attribute``
        found, else UNKNOWN."""
        if got and got[0] in ("def", "method") and isinstance(
                got[2], (ast.FunctionDef, ast.AsyncFunctionDef)):
            return _Factory(got[1], got[3] if got[0] == "method" else None,
                            got[2], got[0] == "method")
        return UNKNOWN

    def truth(self, node, env):
        v = self.value(node, env)
        if v is UNKNOWN or v is OTHER:
            return UNKNOWN
        if isinstance(v, bool):
            return v
        try:
            return bool(v)
        except Exception:
            return UNKNOWN

    # ---------------------------------------------------- expressions

    def expr(self, node, ctx, env):
        """What the expression *node* reaches (``APP | HELPER | SAVED``
        bits).  *ctx* is ``(module, class node or None)``."""
        if node is None:
            return 0
        module, cls = ctx
        if isinstance(node, ast.IfExp):
            t = self.truth(node.test, env)
            hit = self.expr(node.test, ctx, env)
            if t is not False:
                hit |= self.expr(node.body, ctx, env)
            if t is not True:
                hit |= self.expr(node.orelse, ctx, env)
            return hit
        if isinstance(node, ast.BoolOp):
            hit = 0
            for v in node.values:
                hit |= self.expr(v, ctx, env)
                t = self.truth(v, env)
                if (isinstance(node.op, ast.And) and t is False) or (
                        isinstance(node.op, ast.Or) and t is True):
                    break
            return hit
        if isinstance(node, ast.Call):
            return self.call(node, ctx, env)
        if isinstance(node, ast.Name):
            if isinstance(node.ctx, ast.Load) and node.id not in env:
                return self.named(self.lookup(module, node.id), ctx)
            fac = env.get(node.id)
            if isinstance(fac, _Factory):
                return self.function(fac.module, fac.cls, fac.fn, {})
            return 0
        if isinstance(node, ast.Attribute):
            if node.attr in self.attrs:
                return self.bits(node.attr)
            if node.attr == "serve" and isinstance(
                    node.value, ast.Attribute) and node.value.attr == "mark":
                return APP
            got = self.attribute(node, ctx)
            if got is not None:
                return self.named(got, ctx)
            return self.expr(node.value, ctx, env) | (
                SAVED if node.attr in SAVED_CLASSES else 0)
        if isinstance(node, ast.Subscript):
            picked = self.picked(node, ctx, env)
            if picked is not None:
                return self.expr(picked[1], (picked[0], None), {})
        if isinstance(node, (ast.List, ast.Tuple)):
            words = [e.value for e in node.elts
                     if isinstance(e, ast.Constant)]
            if "--launch" in words or ("--mode" in words
                                       and "server" in words):
                return APP
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                             ast.Lambda)):
            inner = dict(env)
            for p in _params_of(node):
                inner.pop(p, None)
            if isinstance(node, ast.Lambda):
                return self.expr(node.body, ctx, inner)
            hit = self.block(node.body, ctx, inner)[0]
            for d in node.decorator_list:
                hit |= self.expr(d, ctx, env)
            return hit
        hit = 0
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.stmt):
                hit |= self.block([child], ctx, dict(env))[0]
            elif isinstance(child, (ast.expr, ast.comprehension, ast.keyword,
                                    ast.arguments, ast.arg, ast.withitem)):
                hit |= self.expr(child, ctx, env)
            if hit & APP:
                return hit
        return hit

    def picked(self, node, ctx, env):
        """``(module, value expression)`` for ``TABLE[key]`` when TABLE is
        a module-level dict literal and the key is known, else None."""
        if not isinstance(node.value, ast.Name) or node.value.id in env:
            return None
        got = self.lookup(ctx[0], node.value.id)
        if not got or got[0] != "assign" or not isinstance(got[2], ast.Dict):
            return None
        key = self.value(node.slice, env)
        if key is UNKNOWN or key is OTHER:
            return None
        for k, v in zip(got[2].keys, got[2].values):
            if k is None:
                return None
            kv = self.value(k, {})
            if kv is UNKNOWN:
                return None
            if _same(kv, key):
                return got[1], v
        return None

    def attribute(self, node, ctx):
        """What ``a.b`` names when ``a`` is a module or ``self``."""
        module, cls = ctx
        if isinstance(node.value, ast.Attribute):
            what = self.attribute(node.value, ctx)     # module.Class.attr
        elif not isinstance(node.value, ast.Name):
            return None
        elif node.value.id in ("self", "cls") and cls is not None:
            what = ("def", module, cls)
        else:
            what = self.lookup(module, node.value.id)
        if what and what[0] == "module":
            return self.attr_of(what[1], node.attr)
        if what and what[0] == "def" and isinstance(what[2], ast.ClassDef):
            got = self.member(what[1], what[2], node.attr)
            if got is None:
                return None
            mod, st = got
            if isinstance(st, tuple):
                return ("assign", mod, st[1])
            return ("method", mod, st, what[2])
        return None

    def named(self, got, ctx, bound=None):
        """What the thing ``lookup`` found reaches; *bound* is the
        environment of a call to it (None: it is referred to, not called
        here)."""
        if got is None:
            return 0
        kind = got[0]
        if kind == "reached":
            return got[1]
        if kind == "module":
            return APP if got[1] in SERVED_MODULES else 0
        if kind == "assign":
            key = ("assign", id(got[2]))
            if key not in self._memo:
                if key in self._busy:
                    return 0
                self._busy.add(key)
                self._memo[key] = self.expr(got[2], (got[1], None), {})
                self._busy.discard(key)
            return self._memo[key]
        mod, node = got[1], got[2]
        cls = got[3] if kind in ("method", "factory") else None
        if isinstance(node, ast.ClassDef):
            return self.whole_class(mod, node)
        return self.function(mod, cls, node, bound or {})

    def whole_class(self, module, cls):
        """A helper class referred to by name: what its body and all of
        its methods reach, whatever the arguments."""
        key = ("class", id(cls))
        if key in self._memo:
            return self._memo[key]
        if key in self._busy:
            return 0
        self._busy.add(key)
        hit = 0
        for d in cls.decorator_list:
            hit |= self.expr(d, (module, None), {})
        for mod, c in self.mro(module, cls):
            for st in c.body:
                if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    hit |= self.function(mod, cls, st, {})
                elif isinstance(st, ast.ClassDef):
                    hit |= self.whole_class(mod, st)
                else:
                    hit |= self.block([st], (mod, cls), {})[0]
        self._busy.discard(key)
        self._memo[key] = hit
        return hit

    def function(self, module, cls, fn, env, skip=()):
        """What a call of *fn* under *env* (its parameters' known values)
        reaches.  *skip*: decorators and nested functions not read (a
        test's own parametrize, when a parameter is being tried; the
        function a fixture hands its test)."""
        params = set(_params_of(fn)) | {"request.param"}
        env = {k: v for k, v in env.items() if k in params}
        try:
            frozen = tuple(sorted((k, repr(v)) for k, v in env.items()))
        except Exception:
            frozen = None
        key = ("fn", id(fn), id(cls), frozen, tuple(id(s) for s in skip))
        if key in self._memo:
            return self._memo[key]
        if key in self._busy:
            return 0
        self._busy.add(key)
        ctx = (module, cls)
        held, self._skip = self._skip, self._skip | {id(x) for x in skip}
        try:
            hit = 0
            for d in fn.decorator_list:
                if d not in skip:
                    hit |= self.expr(d, ctx, {})
            for d in _defaults_of(fn).values():
                hit |= self.expr(d, ctx, {})
            hit |= self.block(fn.body, ctx, dict(env))[0]
        finally:
            self._skip = held
        self._busy.discard(key)
        self._memo[key] = hit
        return hit

    def call(self, node, ctx, env):
        module, cls = ctx
        func = node.func
        fname = func.attr if isinstance(func, ast.Attribute) else (
            func.id if isinstance(func, ast.Name) else "")
        hit = 0
        # The served mode, or a served function, named in the arguments.
        for k in node.keywords:
            if (k.arg == "mode" and isinstance(k.value, ast.Constant)
                    and k.value.value == "server" and fname != "Resources"):
                return APP
        got = None
        if isinstance(func, ast.Name) and isinstance(env.get(func.id),
                                                     _Factory):
            fac = env[func.id]
            got = ("method" if fac.method else "factory", fac.module,
                   fac.fn, fac.cls)
        elif isinstance(func, ast.Name) and func.id not in env:
            got = self.lookup(module, func.id)
        elif isinstance(func, ast.Attribute):
            if func.attr in self.attrs:
                hit |= self.bits(func.attr)
            got = self.attribute(func, ctx)
        from_render = False
        if isinstance(func, ast.Attribute) and isinstance(func.value,
                                                          ast.Name):
            what = self.lookup(module, func.value.id)
            from_render = bool(what and what[0] == "module"
                               and what[1] == "dash_render")
        elif isinstance(func, ast.Name):
            imp = module.imports.get(func.id)
            from_render = bool(imp and imp[0] == "name"
                               and imp[1] == "dash_render")
        for a in node.args:
            if isinstance(a, ast.Constant) and isinstance(a.value, str):
                word = a.value.rsplit(".", 1)[-1]
                if word in self.functions and (
                        a.value == word
                        or a.value.startswith("dash_render.")):
                    hit |= self.bits(word)
                if a.value == "server" and (from_render
                                            or fname in _MODE_TAKERS):
                    return APP
        if got is not None and got[0] in ("def", "method",
                                          "factory") and isinstance(
                got[2], (ast.FunctionDef, ast.AsyncFunctionDef)):
            hit |= self.named(got, ctx, self.bind(got, node, env, ctx))
        elif got is not None:
            hit |= self.named(got, ctx)
        else:
            hit |= self.expr(func, ctx, env)
        if hit & APP:
            return hit
        for a in node.args:
            hit |= self.expr(a.value if isinstance(a, ast.Starred) else a,
                             ctx, env)
        for k in node.keywords:
            hit |= self.expr(k.value, ctx, env)
        return hit

    def bind(self, got, call, env, ctx=None):
        """The callee's environment for *call*: each parameter whose
        argument is known, and each unpassed one with a constant default
        (unless the call spreads ``*args`` or ``**kwargs``)."""
        fn = got[2]
        a = fn.args
        pos = [x.arg for x in a.posonlyargs + a.args]
        static = any(_decorator_name(d) == "staticmethod"
                     for d in fn.decorator_list)
        if got[0] == "method" and pos and not static:
            pos = pos[1:]
        spread = any(isinstance(x, ast.Starred) for x in call.args) or any(
            k.arg is None for k in call.keywords)
        out, given = {}, set()
        for name, arg in zip(pos, call.args):
            if isinstance(arg, ast.Starred):
                break
            given.add(name)
            v = self.value(arg, env, ctx)
            if v is not UNKNOWN:
                out[name] = v
        for k in call.keywords:
            if k.arg is not None:
                given.add(k.arg)
                v = self.value(k.value, env, ctx)
                if v is not UNKNOWN:
                    out[k.arg] = v
        if not spread:
            for name, d in _defaults_of(fn).items():
                if name not in given:
                    v = self.value(d, {})
                    if v is not UNKNOWN:
                        out[name] = v
        return out

    # ------------------------------------------------------ statements

    def block(self, stmts, ctx, env):
        """``(reached, ended)`` for a list of statements run under *env*
        (changed in place): *ended* when every path returns or raises."""
        hit = 0
        for st in stmts:
            if isinstance(st, ast.If):
                t = self.truth(st.test, env)
                hit |= self.expr(st.test, ctx, env)
                if t is True:
                    h, ended = self.block(st.body, ctx, env)
                elif t is False:
                    h, ended = self.block(st.orelse, ctx, env)
                else:
                    e1, e2 = dict(env), dict(env)
                    h1, end1 = self.block(st.body, ctx, e1)
                    h2, end2 = self.block(st.orelse, ctx, e2)
                    h, ended = h1 | h2, end1 and end2
                    if end1 and not end2:
                        merged = e2
                    elif end2 and not end1:
                        merged = e1
                    else:
                        merged = {k: v for k, v in e1.items()
                                  if k in e2 and _same(v, e2[k])}
                    env.clear()
                    env.update(merged)
                hit |= h
                if ended:
                    return hit, True
            elif isinstance(st, (ast.Return, ast.Raise)):
                for field in ("value", "exc", "cause"):
                    hit |= self.expr(getattr(st, field, None), ctx, env)
                return hit, True
            elif isinstance(st, ast.Assign):
                hit |= self.expr(st.value, ctx, env)
                v = self.value(st.value, env, ctx)
                for t in st.targets:
                    if isinstance(t, ast.Name):
                        if v is UNKNOWN:
                            env.pop(t.id, None)
                        else:
                            env[t.id] = v
                    else:
                        self.forget(t, env)
                        hit |= self.expr(t, ctx, env)
            elif isinstance(st, (ast.For, ast.AsyncFor, ast.While)):
                self.forget(st, env)
                hit |= self.expr(getattr(st, "iter", None)
                                 or getattr(st, "test", None), ctx, env)
                hit |= self.block(st.body, ctx, env)[0]
                hit |= self.block(st.orelse, ctx, env)[0]
                self.forget(st, env)
            elif isinstance(st, (ast.With, ast.AsyncWith)):
                for item in st.items:
                    hit |= self.expr(item.context_expr, ctx, env)
                    if item.optional_vars is not None:
                        self.forget(item.optional_vars, env)
                h, ended = self.block(st.body, ctx, env)
                hit |= h
                if ended and not any(_swallows(i.context_expr)
                                     for i in st.items):
                    return hit, True
            elif isinstance(st, ast.Try) or type(st).__name__ == "TryStar":
                self.forget(st, env)
                for part in (st.body, st.orelse, st.finalbody):
                    hit |= self.block(part, ctx, env)[0]
                for h in st.handlers:
                    hit |= self.expr(h.type, ctx, env)
                    hit |= self.block(h.body, ctx, env)[0]
            elif isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef,
                                 ast.ClassDef)):
                env.pop(st.name, None)
                if id(st) not in self._skip:
                    hit |= self.expr(st, ctx, env)
            elif isinstance(st, (ast.Import, ast.ImportFrom)):
                # Importing is not using: the name is read where it is
                # used (``Module`` holds a function's own imports too).
                for a in st.names:
                    env.pop(a.asname or a.name.split(".")[0], None)
            else:
                self.forget(st, env)
                hit |= self.expr(st, ctx, env)
        return hit, False

    def forget(self, node, env):
        """Drop from *env* every name *node* assigns."""
        if not env:
            return
        names = self._assigned.get(id(node))
        if names is None:
            names = set()
            for x in ast.walk(node):
                if isinstance(x, ast.Name) and isinstance(
                        x.ctx, (ast.Store, ast.Del)):
                    names.add(x.id)
                elif isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef,
                                    ast.ClassDef)):
                    names.add(x.name)
            self._assigned[id(node)] = names
        for name in names:
            env.pop(name, None)

    # ----------------------------------------------------------- tests

    def fixture(self, module, cls, name):
        """``(module, class or None, function)`` of the fixture *name* as a
        test of *cls* in *module* sees it, else None."""
        key = ("fixture", id(module), id(cls), name)
        if key not in self._memo:
            self._memo[key] = self._fixture(module, cls, name)
        return self._memo[key]

    def _fixture(self, module, cls, name):
        if cls is not None:
            for mod, c in self.mro(module, cls):
                for st in c.body:
                    if isinstance(st, (ast.FunctionDef,
                                       ast.AsyncFunctionDef)) and \
                            _is_fixture(st) and _fixture_name(st) == name:
                        return mod, cls, st
        for mod in (module, self.modules.get("conftest")):
            if mod is None:
                continue
            for st in mod.top.values():
                if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                        and _is_fixture(st) and _fixture_name(st) == name:
                    return mod, None, st
            got = self.lookup(mod, name)
            if got and got[0] == "def" and isinstance(
                    got[2], (ast.FunctionDef, ast.AsyncFunctionDef)) \
                    and _is_fixture(got[2]):
                return got[1], None, got[2]
        return None

    def autouse(self, module, cls):
        """The fixtures and setup functions every test of *cls* (or of the
        module, when None) runs: ``[(module, class, function)]``."""
        key = ("autouse", id(module), id(cls))
        if key not in self._memo:
            self._memo[key] = self._autouse(module, cls)
        return list(self._memo[key])

    def _autouse(self, module, cls):
        out = []
        scopes = [(module, None, list(module.top.values()))]
        if cls is not None:
            scopes += [(mod, cls, c.body) for mod, c in self.mro(module, cls)]
        cmod = self.modules.get("conftest")
        if cmod is not None and cmod is not module:
            scopes.append((cmod, None, list(cmod.top.values())))
        for mod, c, body in scopes:
            for st in body:
                if not isinstance(st, (ast.FunctionDef,
                                       ast.AsyncFunctionDef)):
                    continue
                auto = _kw(_fixture_call(st), "autouse") if _is_fixture(
                    st) else None
                if (isinstance(auto, ast.Constant) and auto.value) or \
                        st.name in _SETUPS:
                    out.append((mod, c, st))
        return out

    def marks(self, module, cls, fn):
        """The mark expressions that apply to a test: its decorators, its
        classes' decorators and ``pytestmark``, the module's
        ``pytestmark``."""
        key = ("marks", id(module), id(cls), id(fn))
        if key not in self._memo:
            self._memo[key] = self._marks(module, cls, fn)
        return self._memo[key]

    def _marks(self, module, cls, fn):
        out = [(d, (module, cls)) for d in getattr(fn, "decorator_list", [])]
        if cls is not None:
            for mod, c in self.mro(module, cls):
                out += [(d, (mod, None)) for d in c.decorator_list]
                for st in c.body:
                    if isinstance(st, ast.Assign) and any(
                            isinstance(t, ast.Name) and t.id == "pytestmark"
                            for t in st.targets):
                        out += [(m, (mod, None)) for m in _mark_list(st.value)]
        pm = module.top.get("pytestmark")
        if isinstance(pm, tuple):
            out += [(m, (module, None)) for m in _mark_list(pm[1])]
        return out

    def rows(self, node, module, depth=0):
        """The parameter rows of a parametrize list: a list of tuples of
        values (UNKNOWN for a cell that is no literal), or None when the
        list itself cannot be read."""
        if depth > 6:
            return None
        if isinstance(node, (ast.List, ast.Tuple)):
            out = []
            for e in node.elts:
                if isinstance(e, ast.Starred):
                    more = self.rows(e.value, module, depth + 1)
                    if more is None:
                        return None
                    out += more
                    continue
                if isinstance(e, ast.Call) and _decorator_name(e).split(
                        ".")[-1] == "param":
                    out.append(tuple(self.value(a, {}) for a in e.args))
                elif isinstance(e, (ast.Tuple, ast.List)):
                    out.append(tuple(self.value(a, {}) for a in e.elts))
                else:
                    out.append((self.value(e, {}),))
            return out
        if isinstance(node, ast.Name):
            got = self.lookup(module, node.id)
            if got and got[0] == "assign":
                return self.rows(got[2], got[1], depth + 1)
            return None
        if isinstance(node, ast.Attribute) and isinstance(node.value,
                                                          ast.Name):
            what = self.lookup(module, node.value.id)
            if what and what[0] == "module":
                got = self.attr_of(what[1], node.attr)
                if got and got[0] == "assign":
                    return self.rows(got[2], got[1], depth + 1)
            return None
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            a = self.rows(node.left, module, depth + 1)
            b = self.rows(node.right, module, depth + 1)
            return None if a is None or b is None else a + b
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in ("list", "tuple", "sorted")
                and len(node.args) == 1):
            return self.rows(node.args[0], module, depth + 1)
        return None

    def parameters(self, module, cls, fn):
        """A test's parameters: ``[(name, values or None, decorator or
        None)]`` from the parametrize marks that apply to it and from the
        ``params`` of the fixtures it takes (the name is the
        fixture's)."""
        key = ("parameters", id(module), id(cls), id(fn))
        if key not in self._memo:
            self._memo[key] = self._parameters(module, cls, fn)
        return self._memo[key]

    def _parameters(self, module, cls, fn):
        out = []
        for dec, (mod, _c) in self.marks(module, cls, fn):
            if not isinstance(dec, ast.Call) or _decorator_name(dec).split(
                    ".")[-1] != "parametrize" or not dec.args:
                continue
            names = self.value(dec.args[0], {})
            if isinstance(names, str):
                names = [n.strip() for n in names.split(",") if n.strip()]
            elif isinstance(names, tuple):
                names = list(names)
            else:
                continue
            values = dec.args[1] if len(dec.args) > 1 else _kw(
                dec, "argvalues")
            rows = self.rows(values, mod) if values is not None else None
            for i, name in enumerate(names):
                vals = None
                if rows is not None:
                    vals = []
                    for r in rows:
                        cell = r[i] if len(names) > 1 and i < len(r) else (
                            r[0] if len(names) == 1 and len(r) == 1
                            else (r if len(names) == 1 else UNKNOWN))
                        vals.append(cell)
                    if any(not _scalar(v) for v in vals):
                        vals = None
                out.append((name, vals, dec))
        for mod, c, fx in self.fixtures_of(module, cls, fn):
            params = _kw(_fixture_call(fx), "params")
            if params is None:
                continue
            rows = self.rows(params, mod)
            vals = None
            if rows is not None and all(len(r) == 1 and _scalar(r[0])
                                        for r in rows):
                vals = [r[0] for r in rows]
            out.append((_fixture_name(fx), vals, None))
        return out

    def fixtures_of(self, module, cls, fn):
        """Every fixture and setup function a test runs, through the
        fixtures' own arguments: ``[(module, class, function)]``."""
        key = ("fixtures", id(module), id(cls), id(fn))
        if key not in self._memo:
            self._memo[key] = self._fixtures_of(module, cls, fn)
        return self._memo[key]

    def _fixtures_of(self, module, cls, fn):
        out, seen = [], set()
        names = list(_params_of(fn)) if isinstance(
            fn, (ast.FunctionDef, ast.AsyncFunctionDef)) else []
        for dec, _ctx in self.marks(module, cls, fn):
            if isinstance(dec, ast.Call) and _decorator_name(dec).split(
                    ".")[-1] == "usefixtures":
                names += [a.value for a in dec.args
                          if isinstance(a, ast.Constant)]
        todo = [self.fixture(module, cls, n) for n in names]
        todo += self.autouse(module, cls)
        while todo:
            got = todo.pop()
            if got is None or id(got[2]) in seen:
                continue
            seen.add(id(got[2]))
            out.append(got)
            for n in _params_of(got[2]):
                if n != _fixture_name(got[2]):
                    todo.append(self.fixture(got[0], got[1], n))
        return out

    def reached(self, module, cls, fn, given=None, skip=()):
        """What the test *fn* reaches with the parameter values *given*
        (``{name: value}``): its marks, its body, its fixtures and setup."""
        given = given or {}
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return self.expr(fn[1], (module, cls), {})
        hit = 0
        for dec, ctx in self.marks(module, cls, fn):
            if dec in fn.decorator_list or dec in skip:
                continue
            hit |= self.expr(dec, ctx, {})
        env = {}
        for name, d in _defaults_of(fn).items():
            v = self.value(d, {})
            if v is not UNKNOWN:
                env[name] = v
        env.update({k: v for k, v in given.items()
                    if k in _params_of(fn)})
        fixtures = self.fixtures_of(module, cls, fn)
        made = {}
        for mod, c, fx in fixtures:
            name, inner = _fixture_name(fx), _factory(fx)
            if inner is not None and name in _params_of(fn) \
                    and name not in env:
                env[name] = _Factory(mod, c, inner)
                made[id(fx)] = (inner,)
        hit |= self.function(module, cls, fn, env, skip=skip)
        for mod, c, fx in fixtures:
            if hit & APP:
                break
            fenv = {}
            name = _fixture_name(fx)
            if name in given:
                fenv["request.param"] = given[name]
            fenv.update({k: v for k, v in given.items()
                         if k in _params_of(fx)})
            hit |= self.function(mod, c, fx, fenv,
                                 skip=made.get(id(fx), ()))
        return hit

    def served(self, module, cls, fn, given=None, skip=()):
        """True when the test *fn* exercises the served application with
        the parameter values *given* (``is_served`` of what it reaches)."""
        return is_served(self.reached(module, cls, fn, given, skip))

    def verdict(self, module, cls, fn):
        """False (not served), True (served whole) or the split
        ``{"arg", "served", "saved", "other"}``: the test is served under
        the values of its parameter ``arg`` listed in ``served``, not
        under those in ``saved``, and under any other value when ``other``
        is true."""
        if not self.served(module, cls, fn):
            return False
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return True
        for name, vals, dec in self.parameters(module, cls, fn):
            skip = (dec,) if dec is not None else ()
            tried = list(vals) if vals is not None else list(MODE_WORDS)
            served, saved = [], []
            for v in tried:
                if any(_same(v, x) for x in served + saved):
                    continue
                (served if self.served(module, cls, fn, {name: v}, skip)
                 else saved).append(v)
            other = self.served(module, cls, fn, {name: OTHER}, skip)
            if not saved or (vals is None and not served):
                # No value of this parameter keeps the test off the
                # served application (or none tried reaches it).
                continue
            return {"arg": name, "served": served, "saved": saved,
                    "other": other}
        return True

    def tests(self, module):
        """``[(node name, class node or None, test)]`` as pytest collects
        *module*: ``Class::test`` for a method, inherited ones included."""
        out = []
        for name, node in module.top.items():
            if isinstance(node, tuple):
                if name.startswith("test"):
                    out.append((name, None, node))
            elif isinstance(node, ast.ClassDef):
                if name.startswith("Test"):
                    out += self.class_tests(module, node, name + "::")
            elif name.startswith("test") and not _is_fixture(node):
                out.append((name, None, node))
        return out

    def class_tests(self, module, cls, prefix):
        out, seen = [], set()
        for mod, c in self.mro(module, cls):
            if any(isinstance(st, ast.FunctionDef) and st.name == "__init__"
                   for st in c.body):
                return []
        for mod, c in self.mro(module, cls):
            for st in c.body:
                name = getattr(st, "name", None)
                if isinstance(st, ast.Assign):
                    for t in st.targets:
                        if isinstance(t, ast.Name) and t.id.startswith(
                                "test") and t.id not in seen:
                            seen.add(t.id)
                            out.append((prefix + t.id, cls,
                                        ("assign", st.value)))
                    continue
                if name is None or name in seen:
                    continue
                seen.add(name)
                if isinstance(st, ast.ClassDef) and name.startswith("Test"):
                    out += self.class_tests(mod, st, prefix + name + "::")
                elif isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                        and name.startswith("test") and not _is_fixture(st):
                    out.append((prefix + name, cls, st))
        return out

    def guarded(self, module, cls, fn):
        """True when the test carries ``GUARD_MARK``."""
        return any(_decorator_name(d).split(".")[-1] == GUARD_MARK
                   for d, _ctx in self.marks(module, cls, fn))

    def scan(self):
        """The list: ``{"switch", "files", "tests", "counts"}``."""
        files, tests = [], {}
        whole = split = active = 0
        for name in sorted(self.modules):
            module = self.modules[name]
            if not (module.rel.startswith("test/test_")):
                continue
            base = os.path.basename(module.rel)
            forced = FORCED.get(module.rel, {})
            found, entries = self.tests(module), {}
            for node, cls, fn in found:
                if base in GUARD_FILES or self.guarded(module, cls, fn):
                    v = False
                elif node in forced:
                    # A dict is a split entry, kept as written.
                    v = forced[node][0] if isinstance(forced[node][0], dict) \
                        else bool(forced[node][0])
                elif base.startswith(SERVE_COMMAND_FILES) \
                        or base.endswith(SERVED_FILE_END):
                    v = True
                else:
                    v = self.verdict(module, cls, fn)
                if v is not False:
                    entries[node] = v
            n_whole = sum(1 for v in entries.values() if v is True)
            if found and n_whole == len(found):
                files.append(module.rel)
                whole += n_whole
                continue
            if entries:
                tests[module.rel] = dict(sorted(entries.items()))
            whole += n_whole
            split += len(entries) - n_whole
            active += len(found) - len(entries)
        return {"switch": SWITCH, "files": files, "tests": tests,
                "counts": {"files_whole": len(files),
                           "files_mixed": len(tests),
                           "tests_whole": whole, "tests_split": split,
                           "tests_active": active}}


#: dash_render.py's functions that take the mode as a positional word.
_MODE_TAKERS = ("main", "_validate_output_path", "_dash_main_body")

#: xunit-style setup functions pytest runs without being asked.
_SETUPS = ("setup_module", "teardown_module", "setup_function",
           "teardown_function", "setup_method", "teardown_method",
           "setup_class", "teardown_class", "setUp", "tearDown",
           "setUpClass", "tearDownClass")


def _defined(modules):
    """Every name a module of *modules* defines or assigns, at any depth."""
    out = set()
    for module in modules.values():
        for x in ast.walk(module.tree):
            if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef,
                              ast.ClassDef)):
                out.add(x.name)
            elif isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store):
                out.add(x.id)
            elif isinstance(x, ast.Attribute) and isinstance(x.ctx,
                                                             ast.Store):
                out.add(x.attr)
    return out


def _same(a, b):
    """Python's ``==`` for the values this script holds, with True never
    equal to 1 and OTHER equal to nothing."""
    if a is OTHER or b is OTHER:
        return False
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    try:
        return bool(a == b)
    except Exception:
        return False


def _scalar(v):
    return v is None or isinstance(v, (str, bool, int))


def _fixture_name(fn):
    name = _kw(_fixture_call(fn), "name")
    if isinstance(name, ast.Constant) and isinstance(name.value, str):
        return name.value
    return fn.name


def _factory(fn):
    """The function a fixture defines in its body and returns or yields,
    else None."""
    inner = {st.name: st for st in fn.body
             if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for st in fn.body:
        v = st.value if isinstance(st, ast.Return) else (
            st.value.value if isinstance(st, ast.Expr) and isinstance(
                st.value, ast.Yield) else None)
        if isinstance(v, ast.Name) and v.id in inner:
            return inner[v.id]
    return None


def _mark_list(node):
    return list(node.elts) if isinstance(node, (ast.List, ast.Tuple)) \
        else [node]


def _swallows(node):
    """True for a context manager that may swallow an exception, so the
    block after it still runs: ``pytest.raises``, ``suppress``."""
    name = _decorator_name(node).split(".")[-1]
    return name in ("raises", "suppress", "warns", "deprecated_call")


def function_map(source):
    """``{table: {function: test node id}}`` for the ``MAP_TABLES`` and
    ``MAP_SEAMS`` of test/function_test_map.py (*source*, its text), read
    without importing it: each table is a dict literal whose values are a
    string or a module-level string name plus a string ("" for anything
    else: a seam's reason in brackets)."""
    tree = ast.parse(source)
    words, out = {}, {}
    for st in tree.body:
        if not isinstance(st, ast.Assign) or len(st.targets) != 1 \
                or not isinstance(st.targets[0], ast.Name):
            continue
        name, value = st.targets[0].id, st.value
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            words[name] = value.value
        elif name in MAP_TABLES + (MAP_SEAMS,) and isinstance(value,
                                                              ast.Dict):
            table = {}
            for k, v in zip(value.keys, value.values):
                text = _text(v, words)
                if isinstance(k, ast.Constant):
                    table[k.value] = text or ""
            out[name] = table
    return out


def _text(node, words):
    """A string literal, a name of *words*, or a sum of them; else None."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name):
        return words.get(node.id)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = _text(node.left, words), _text(node.right, words)
        return None if a is None or b is None else a + b
    return None


def _tables(root):
    """``function_map`` of the repository at *root*; {} without the map."""
    path = os.path.join(root, MAP)
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        return function_map(fh.read())


def served_names(root):
    """``render_names`` of the repository's dash_render.py, less the
    map's test seams (``MAP_SEAMS``)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import render_parts
    # the renderer's whole source: dash_render.py and its parts (ARCH-7)
    names = render_names(render_parts.text(root))
    seams = set(_tables(root).get(MAP_SEAMS, {}))
    return {"functions": [n for n in names["functions"] if n not in seams],
            "methods": names["methods"]}


def suspended_functions(listing, tables, names):
    """The functions whose named test the list suspends whole, in two
    sets: ``dormant_served``, the served application's own (a function of
    the app template, ``app:...``, or one ``render_names`` says only the
    served application reaches), and ``named_test_suspended``, the others
    -- functions the saved page runs too, whose named test builds an app.
    A test split by its mode parameter still runs and suspends nothing."""
    served = set(names["functions"]) | set(SERVED_ROOTS)
    files = set(listing["files"])
    dormant, shared = [], []
    for table in MAP_TABLES:
        for key, node in tables.get(table, {}).items():
            rel, _, test = node.partition("::")
            if rel not in files and listing["tests"].get(rel, {}).get(
                    test) is not True:
                continue
            own = table == "FUNCTIONS" and (
                key.startswith("app:") or key.split(".")[0] in served)
            (dormant if own else shared).append(key)
    return {"dormant_served": sorted(dormant),
            "named_test_suspended": sorted(shared)}


def render(listing):
    """The list's text, as committed."""
    return json.dumps(listing, indent=1, sort_keys=True) + "\n"


def build(root):
    """The list for the repository at *root*: the tests, and under
    ``functions`` the functions whose named test is suspended
    (``suspended_functions``)."""
    names = served_names(root)
    listing = Scanner(root, names=names).scan()
    tables = _tables(root)
    listing["functions"] = suspended_functions(listing, tables, names)
    listing["counts"]["functions_dormant_served"] = len(
        listing["functions"]["dormant_served"])
    listing["counts"]["functions_named_test_suspended"] = len(
        listing["functions"]["named_test_suspended"])
    return listing


def stale(root):
    """Why the committed list is not what ``build`` writes, or ""."""
    path = os.path.join(root, LIST)
    if not os.path.isfile(path):
        return "%s is missing" % LIST
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    want = render(build(root))
    if text == want:
        return ""
    try:
        old, new = json.loads(text), json.loads(want)
    except ValueError:
        return "%s is not JSON" % LIST
    lines = []
    for f in sorted(set(old.get("files", [])) ^ set(new["files"])):
        lines.append("  file %s: %s" % (
            f, "now wholly served" if f in new["files"] else
            "no longer wholly served"))
    for f in sorted(set(old.get("tests", {})) | set(new["tests"])):
        a, b = old.get("tests", {}).get(f, {}), new["tests"].get(f, {})
        for t in sorted(set(a) | set(b)):
            if a.get(t) != b.get(t):
                lines.append("  %s::%s: %s" % (f, t, json.dumps(
                    b.get(t, "not served"))))
    return "%s is stale; run scripts/served_tests.py --write\n%s" % (
        LIST, "\n".join(lines[:40]))


def main(argv=None):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", default=here)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    g.add_argument("--summary", action="store_true")
    args = p.parse_args(argv)
    if args.check:
        why = stale(args.root)
        if why:
            print(why)
            return 1
        return 0
    listing = build(args.root)
    if args.write:
        with open(os.path.join(args.root, LIST), "w",
                  encoding="utf-8") as fh:
            fh.write(render(listing))
    print(json.dumps(listing["counts"], sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
