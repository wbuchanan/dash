"""The served application's tests are found by a scanner, not by hand.

``dash serve`` and ``dash build, server`` are suspended (25nov2026) and
their tests switched off; ``scripts/served_tests.py`` reads the test files
and writes ``test/served_suspended.json``, the list conftest deselects
from.  This file tests the scanner rule by rule on small made-up
repositories, and holds the committed list to what the scanner writes for
the real one (``TestTheCommittedList``).
"""
import ast
import json
import os
import sys
import textwrap

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(_ROOT, "scripts"))
sys.path.insert(0, _HERE)

import conftest as C  # noqa: E402
import served_tests as st  # noqa: E402

#: A dash_render.py small enough to read: a renderer, a builder with one
#: method of its own, a launcher, a function only the builder reaches, one
#: both reach, and one named in the builder's lists that is a test seam.
_RENDER = '''
    def _shared(x):
        return x

    def _only_served(x):
        return _shared(x)

    def _seam(x):
        return x

    class DashRenderer:
        def render(self):
            return _shared(1)
        def build(self):
            return 1

    class ServerAppBuilder:
        _NAMES = ["_only_served", "_seam"]
        def build(self):
            return self._app_lines()
        def _app_lines(self):
            return _shared(2)

    def _dash_launch_app(path):
        return path

    def _dash_trial_render(source):
        return source

    def main(spec, data, out, mode="standalone"):
        if mode == "server":
            return ServerAppBuilder().build()
        return DashRenderer().render()

    _DASH_ADO_ENTRY_POINTS = (main,)
    _DASH_NB_ENTRY_POINTS = ()
'''

_CONFTEST = '''
    import pytest

    def load_app(path, name):
        return path

    def render_models(r):
        return r

    @pytest.fixture
    def auto_df():
        return 1
'''


def _repo(tmp_path, **files):
    """A repository under *tmp_path*: the small dash_render.py and conftest,
    and each ``name=text`` as ``test/<name>.py``."""
    (tmp_path / "test").mkdir(exist_ok=True)
    (tmp_path / "dash_render.py").write_text(textwrap.dedent(_RENDER))
    (tmp_path / "test" / "conftest.py").write_text(
        textwrap.dedent(_CONFTEST))
    for name, text in files.items():
        (tmp_path / "test" / (name + ".py")).write_text(
            textwrap.dedent(text))
    return str(tmp_path)


def _scan(tmp_path, **files):
    return st.build(_repo(tmp_path, **files))


def _one(tmp_path, text, name="test_x"):
    """The list's entries for one test file."""
    got = _scan(tmp_path, **{name: text})
    rel = "test/%s.py" % name
    if rel in got["files"]:
        return "file"
    return got["tests"].get(rel, {})


class TestRenderNames:

    def test_the_served_only_functions_and_methods(self):
        names = st.render_names(textwrap.dedent(_RENDER))
        # _seam is named in the builder's list, so the walk reaches it;
        # served_names takes the map's seams out.
        assert names["functions"] == ["ServerAppBuilder", "_dash_launch_app",
                                      "_dash_trial_render", "_only_served",
                                      "_seam"]
        # build is DashRenderer's too.
        assert names["methods"] == ["_app_lines"]

    def test_what_the_saved_page_reaches_is_not_served(self):
        names = st.render_names(textwrap.dedent(_RENDER))
        assert "_shared" not in names["functions"]
        assert "DashRenderer" not in names["functions"]

    def test_identifiers_reads_names_attributes_and_name_strings(self):
        tree = ast.parse("a.b(c, 'd', 'not a name')")
        assert st._identifiers(tree) == {"a", "b", "c", "d"}

    def test_reach_stops_at_a_blocked_node(self):
        graph = {"a": {"b"}, "b": {"c"}, "c": set(), "d": set()}
        assert st._reach(graph, ["a"]) == {"a", "b", "c"}
        assert st._reach(graph, ["a"], blocked={"b"}) == {"a"}
        assert st._reach(graph, ["missing"]) == set()

    def test_the_maps_seams_are_not_served(self, tmp_path):
        root = _repo(tmp_path)
        (tmp_path / "test" / "function_test_map.py").write_text(
            'TEST_ONLY = {"_seam": ("kept", "for a test")}\n')
        assert "_seam" not in st.served_names(root)["functions"]
        assert "_only_served" in st.served_names(root)["functions"]

    def test_the_real_file(self):
        names = st.served_names(_ROOT)
        for name in st.SERVED_ROOTS + ("_dash_stub_source",
                                       "_dash_copied_lines",
                                       "_dash_new_token",
                                       "_dash_csp_served"):
            assert name in names["functions"], name
        for name in ("_glyph_layer_lines", "_shared_stat_lines",
                     "_generate_app_source", "_supply_missing_constants"):
            assert name in names["methods"], name
        for name in ("DashRenderer", "GlyphMapper", "main",
                     "_rarea_closing_edges"):
            assert name not in names["functions"], name
        assert "build" not in names["methods"]

    def test_the_roots_and_helpers_exist(self):
        with open(os.path.join(_ROOT, "dash_render.py"),
                  encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        top = {n.name for n in tree.body if isinstance(
            n, (ast.FunctionDef, ast.ClassDef))} | {
            t.id for n in tree.body if isinstance(n, ast.Assign)
            for t in n.targets if isinstance(t, ast.Name)}
        for name in st.SERVED_ROOTS + st.SAVED_ROOTS + st.SAVED_CLASSES \
                + st._MODE_TAKERS:
            assert name in top, name
        for name in st.APP_HELPERS:
            assert callable(getattr(C, name)), name
        for name in st.SERVED_MODULES:
            assert os.path.isfile(os.path.join(_HERE, name + ".py")), name


class TestWhatIsServed:

    def test_the_builder_by_any_spelling(self, tmp_path):
        got = _one(tmp_path, '''
            import dash_render
            import dash_render as dr
            from dash_render import ServerAppBuilder as SAB

            def test_a():
                dash_render.ServerAppBuilder()

            def test_b():
                dr.ServerAppBuilder().build()

            def test_c():
                SAB()

            def test_d(dr_module):
                dr_module._app_lines

            def test_e(monkeypatch):
                monkeypatch.setattr(dr, "_dash_launch_app", None)

            def test_saved():
                dr.DashRenderer().render()
        ''')
        assert got == {t: True for t in ("test_a", "test_b", "test_c",
                                         "test_d", "test_e")}

    def test_a_helper_and_a_helper_of_a_helper(self, tmp_path):
        got = _one(tmp_path, '''
            import dash_render as dr

            def _app(spec):
                return dr.ServerAppBuilder()

            def _doc(spec):
                return _app(spec)

            def _page(spec):
                return dr.DashRenderer()

            def test_served():
                _doc({})

            def test_saved():
                _page({})
        ''')
        assert got == {"test_served": True}

    def test_a_helper_in_another_test_module(self, tmp_path):
        got = _scan(tmp_path, test_a='''
            import dash_render as dr

            def _served(spec):
                return dr.ServerAppBuilder()

            def _saved(spec):
                return dr.DashRenderer()

            def test_one():
                _saved({})
        ''', test_b='''
            import test_a as ta
            from test_a import _served as go
            _alias = ta._served

            def test_two():
                ta._served({})

            def test_three():
                go({})

            def test_four():
                _alias({})

            def test_five():
                ta._saved({})
        ''')
        assert got["tests"] == {"test/test_b.py": {
            "test_two": True, "test_three": True, "test_four": True}}

    def test_a_conftest_app_helper_and_an_import_inside_a_function(
            self, tmp_path):
        got = _one(tmp_path, '''
            def _load(p):
                from conftest import load_app
                return load_app(p, "m")

            def _models(r):
                from conftest import render_models
                return render_models(r)

            def test_served():
                _load("x")

            def test_saved():
                _models(1)

            def test_importing_is_not_using():
                from conftest import load_app
        ''')
        assert got == {"test_served": True}

    def test_a_generated_app_module(self, tmp_path):
        root = _repo(tmp_path, test_x='''
            import serve_dashboard_app

            def test_it():
                serve_dashboard_app.make_document(None)
        ''')
        (tmp_path / "test" / "serve_dashboard_app.py").write_text(
            "this is not parsed (\n")
        assert st.build(root)["files"] == ["test/test_x.py"]

    def test_the_served_mode_by_name(self, tmp_path):
        got = _one(tmp_path, '''
            import subprocess
            import dash_render as dr
            from bokeh.resources import Resources

            def test_keyword(tmp_path):
                dr.main("s", "d", "o", mode="server")

            def test_positional(dr_module):
                dr_module.main("s", "d", "o", "server")

            def test_command_line():
                subprocess.run(["python", "dash_render.py", "--mode",
                                "server"])

            def test_launch():
                subprocess.run(["python", "dash_render.py", "--launch"])

            def test_bokehs_own_word():
                Resources(mode="server")

            def test_saved():
                dr.main("s", "d", "o", mode="standalone")
        ''')
        assert got == {t: True for t in ("test_keyword", "test_positional",
                                         "test_command_line", "test_launch")}

    def test_the_serve_mark(self, tmp_path):
        got = _one(tmp_path, '''
            import pytest

            @pytest.mark.serve
            def test_it():
                pass

            def test_other():
                pass
        ''')
        assert got == {"test_it": True}

    def test_a_fixture_setup_and_autouse(self, tmp_path):
        got = _one(tmp_path, '''
            import pytest
            import dash_render as dr

            @pytest.fixture
            def app():
                return dr.ServerAppBuilder()

            @pytest.fixture
            def doc(app):
                return app

            @pytest.fixture
            def page():
                return dr.DashRenderer()

            def test_through_a_fixture(doc):
                pass

            @pytest.mark.usefixtures("app")
            def test_usefixtures():
                pass

            def test_saved(page, auto_df):
                pass

            class TestSetup:
                def setup_method(self):
                    self.b = dr.ServerAppBuilder()

                def test_it(self):
                    pass

            class TestAutouse:
                @pytest.fixture(autouse=True)
                def _b(self):
                    self.b = dr.ServerAppBuilder()

                def test_it(self):
                    pass

            class TestPlain:
                def test_it(self):
                    pass
        ''')
        assert got == {"test_through_a_fixture": True,
                       "test_usefixtures": True, "TestSetup::test_it": True,
                       "TestAutouse::test_it": True}

    def test_methods_class_values_and_inherited_tests(self, tmp_path):
        got = _one(tmp_path, '''
            import dash_render as dr

            class _Base:
                BUILD = dr.ServerAppBuilder

                def _go(self):
                    return self.BUILD()

                def test_inherited(self):
                    self._go()

            class TestA(_Base):
                def test_own(self):
                    pass

                class TestInner:
                    def test_deep(self):
                        dr.ServerAppBuilder()

            class TestB:
                SPEC = {"a": 1}

                def test_reads_another_classes_value(self):
                    return TestB.SPEC

            class TestHasInit:
                def __init__(self):
                    pass

                def test_never_collected(self):
                    dr.ServerAppBuilder()
        ''')
        assert got == {"TestA::test_inherited": True,
                       "TestA::TestInner::test_deep": True}

    def test_a_test_assigned_not_defined(self, tmp_path):
        got = _one(tmp_path, '''
            import dash_render as dr

            def _make(builder):
                def test():
                    builder()
                return test

            test_served = _make(dr.ServerAppBuilder)
            test_saved = _make(dr.DashRenderer)
        ''')
        assert got == {"test_served": True}

    def test_a_served_only_function_alone_is_served(self, tmp_path):
        got = _one(tmp_path, '''
            import dash_render as dr

            def test_unit():
                assert dr._only_served(1) == 1

            def test_as_the_oracle_of_a_saved_page():
                assert dr.DashRenderer().render() == dr._only_served(1)

            def test_shared():
                assert dr._shared(1) == 1
        ''')
        assert got == {"test_unit": True}

    def test_a_test_helper_of_the_same_name_is_not_the_method(
            self, tmp_path):
        got = _one(tmp_path, '''
            class _Probe:
                def _app_lines(self):
                    return []

            def test_it(thing):
                thing._app_lines()
        ''')
        assert got == {}

    def test_is_served(self):
        assert st.is_served(st.APP)
        assert st.is_served(st.APP | st.SAVED)
        assert st.is_served(st.HELPER)
        assert not st.is_served(st.HELPER | st.SAVED)
        assert not st.is_served(st.SAVED)
        assert not st.is_served(0)


class TestAHelperThatTakesTheMode:

    _HELPERS = '''
        import pytest
        import dash_render as dr

        def _saved(spec):
            return dr.DashRenderer()

        def _served(spec):
            return dr.ServerAppBuilder()

        def _build(mode, spec, **kw):
            if mode == "saved":
                return _saved(spec)
            return _served(spec)

        def _figs(spec, served=False):
            return _served(spec) if served else _saved(spec)

        _BY_MODE = {"saved": _saved, "served": _served}
    '''

    def _got(self, tmp_path, tests):
        return _one(tmp_path, textwrap.dedent(self._HELPERS)
                    + textwrap.dedent(tests))

    def test_the_callers_word_decides(self, tmp_path):
        got = self._got(tmp_path, '''
            def test_saved():
                _build("saved", {}, **{})

            def test_served():
                _build("served", {})

            def test_default_is_saved():
                _figs({})

            def test_flag():
                _figs({}, served=True)

            def test_unknown(which):
                _build(which, {})

            def test_table_saved():
                _BY_MODE["saved"]({})

            def test_table_served():
                _BY_MODE["served"]({})

            def test_local_name():
                mode = "saved"
                _build(mode, {})

            def test_picked_function():
                mode = "saved"
                run = _saved if mode == "saved" else _served
                run({})

            def test_both_in_a_loop():
                for mode in ("saved", "served"):
                    _build(mode, {})
        ''')
        assert got == {"test_served": True, "test_flag": True,
                       "test_unknown": True, "test_table_served": True,
                       "test_both_in_a_loop": True}

    def test_a_parametrized_test_is_split(self, tmp_path):
        got = self._got(tmp_path, '''
            MODES = ("saved", "served")

            @pytest.mark.parametrize("mode", ["saved", "served"])
            def test_literal(mode):
                _build(mode, {})

            @pytest.mark.parametrize("mode", MODES)
            class TestOnTheClass:
                def test_it(self, mode):
                    _build(mode, {})

            @pytest.mark.parametrize("name, mode", [
                ("a", "saved"), pytest.param("b", "served", id="b")])
            def test_two_names(name, mode):
                _build(mode, {})

            @pytest.mark.parametrize("served", [False, True])
            def test_flag(served):
                _figs({}, served=served)

            @pytest.mark.parametrize("mode", MODES)
            def test_served_whatever_the_mode(mode):
                _served({})

            @pytest.mark.parametrize("mode", MODES)
            def test_saved_whatever_the_mode(mode):
                _saved({})

            @pytest.mark.parametrize("other", [1, 2])
            def test_not_a_mode(other):
                _served({})
        ''')
        split = {"arg": "mode", "served": ["served"], "saved": ["saved"],
                 "other": True}
        assert got == {
            "test_literal": split, "TestOnTheClass::test_it": split,
            "test_two_names": split,
            "test_flag": {"arg": "served", "served": [True],
                          "saved": [False], "other": True},
            "test_served_whatever_the_mode": True,
            "test_not_a_mode": True}

    def test_a_list_this_script_cannot_read_tries_the_mode_words(
            self, tmp_path):
        got = self._got(tmp_path, '''
            def _params():
                return [("saved", 1), ("served", 2)]

            @pytest.mark.parametrize("mode,n", _params())
            def test_it(mode, n):
                _build(mode, {})
        ''')
        entry = got["test_it"]
        assert entry["arg"] == "mode" and entry["saved"] == ["saved"]
        assert "served" in entry["served"] and entry["other"] is True

    def test_a_fixtures_params_split_the_test(self, tmp_path):
        got = self._got(tmp_path, '''
            @pytest.fixture(params=["saved", "served"])
            def built(request):
                return _build(request.param, {})

            def test_it(built):
                pass
        ''')
        assert got == {"test_it": {"arg": "built", "served": ["served"],
                                   "saved": ["saved"], "other": True}}

    def test_a_fixture_that_hands_back_a_function(self, tmp_path):
        got = self._got(tmp_path, '''
            @pytest.fixture
            def build():
                def get(mode, spec=None):
                    return _build(mode, spec)
                return get

            def test_saved(build):
                build("saved")

            def test_served(build):
                build("served")

            def test_passed_on(build):
                _use(build)

            def _use(fn):
                return fn("served")
        ''')
        assert got == {"test_served": True, "test_passed_on": True}

    def test_the_other_branch_of_a_returning_if(self, tmp_path):
        got = self._got(tmp_path, '''
            def _one(mode):
                if mode != "served":
                    return _saved({})
                return _served({})

            def _two(mode):
                if mode in ("served", "app"):
                    doc = _served({})
                else:
                    doc = _saved({})
                return doc

            def _three(mode):
                with pytest.raises(ValueError):
                    if mode == "saved":
                        raise ValueError
                return _served({})

            def test_a():
                _one("saved")

            def test_b():
                _two("saved")

            def test_c():
                _two("app")

            def test_d():
                _three("saved")
        ''')
        assert got == {"test_c": True, "test_d": True}


class TestTheScanner:

    def test_a_wholly_served_file_is_a_file(self, tmp_path):
        got = _scan(tmp_path, test_all='''
            import dash_render as dr

            def test_a():
                dr.ServerAppBuilder()

            def test_b():
                dr.ServerAppBuilder()
        ''', test_some='''
            import dash_render as dr

            def test_a():
                dr.ServerAppBuilder()

            def test_b():
                pass
        ''', test_none='''
            def test_a():
                pass
        ''')
        assert got["files"] == ["test/test_all.py"]
        assert got["tests"] == {"test/test_some.py": {"test_a": True}}
        assert got["switch"] == "DASH_SERVED_TESTS"
        assert got["counts"]["files_whole"] == 1
        assert got["counts"]["files_mixed"] == 1
        assert got["counts"]["tests_whole"] == 3
        assert got["counts"]["tests_active"] == 2

    def test_a_guard_file_and_the_guard_mark_are_never_listed(
            self, tmp_path):
        text = '''
            import pytest
            import dash_render as dr

            def test_a():
                dr.ServerAppBuilder()
        '''
        marked = '''
            import pytest
            import dash_render as dr

            pytestmark = pytest.mark.served_guard

            def test_a():
                dr.ServerAppBuilder()
        '''
        got = _scan(tmp_path, test_arch_record=text, test_marked=marked,
                    test_plain=text)
        assert got["files"] == ["test/test_plain.py"]
        assert got["tests"] == {}

    def test_the_serve_commands_files_are_whole(self, tmp_path):
        got = _scan(tmp_path, test_serve_options='''
            def test_the_ado_text():
                pass
        ''')
        assert got["files"] == ["test/test_serve_options.py"]

    def test_forced(self, tmp_path, monkeypatch):
        monkeypatch.setattr(st, "FORCED", {"test/test_x.py": {
            "test_a": (False, "why"), "test_b": (True, "why")}})
        got = _one(tmp_path, '''
            import dash_render as dr

            def test_a():
                dr.ServerAppBuilder()

            def test_b():
                pass

            def test_c():
                pass
        ''')
        assert got == {"test_b": True}

    def test_forced_names_real_tests(self):
        sc = st.Scanner(_ROOT, modules={})
        for rel, tests in st.FORCED.items():
            with open(os.path.join(_ROOT, rel), encoding="utf-8") as fh:
                module = st.Module(os.path.basename(rel)[:-3], rel,
                                   ast.parse(fh.read()))
            names = {n for n, _c, _f in sc.tests(module)}
            for name, (flag, why) in tests.items():
                assert name in names, (rel, name)
                assert isinstance(flag, (bool, dict)) and len(why) > 20, (
                    rel, name)

    def test_load_modules_skips_a_generated_app_and_bad_syntax(
            self, tmp_path):
        root = _repo(tmp_path, test_ok="def test_a():\n    pass\n",
                     test_bad="def (:\n")
        (tmp_path / "test" / "serve_dashboard_app.py").write_text("x = 1\n")
        assert sorted(st.load_modules(root)) == ["conftest", "test_ok"]

    def test_module_names(self):
        tree = ast.parse(textwrap.dedent('''
            import os.path
            import test_a as ta
            from test.test_b import helper as h
            try:
                import fcntl
            except ImportError:
                fcntl = None
            X = 1

            def f():
                import json as j
        '''))
        m = st.Module("m", "test/m.py", tree)
        assert m.imports["os"] == ("module", "os")
        assert m.imports["ta"] == ("module", "test_a")
        assert m.imports["h"] == ("name", "test_b", "helper")
        assert m.imports["j"] == ("module", "json")
        assert set(m.top) >= {"X", "f", "fcntl"}
        assert st._modname("scripts.arch.record") == "record"


class TestTheSmallReaders:

    def _fn(self, text):
        return ast.parse(textwrap.dedent(text)).body[0]

    def test_decorators_and_fixtures(self):
        fn = self._fn('''
            @pytest.fixture(name="other", params=[1], autouse=True)
            def f(request, a, b=2, *, c=3):
                def inner():
                    pass
                return inner
        ''')
        assert st._decorator_name(fn.decorator_list[0]) == "pytest.fixture"
        assert st._is_fixture(fn)
        assert st._fixture_name(fn) == "other"
        assert st._kw(st._fixture_call(fn), "autouse").value is True
        assert st._kw(st._fixture_call(fn), "scope") is None
        assert st._kw(None, "x") is None
        assert st._params_of(fn) == ["request", "a", "b", "c"]
        assert sorted(st._defaults_of(fn)) == ["b", "c"]
        assert st._factory(fn).name == "inner"
        plain = self._fn("def g():\n    return 1\n")
        assert not st._is_fixture(plain) and st._factory(plain) is None
        assert st._fixture_call(plain) is None

    def test_values(self):
        assert st._same("a", "a") and not st._same("a", "b")
        assert not st._same(True, 1) and st._same(1, 1)
        assert not st._same(st.OTHER, st.OTHER)
        assert st._scalar(None) and st._scalar("a") and st._scalar(True)
        assert not st._scalar((1,)) and not st._scalar(st.UNKNOWN)
        assert repr(st.UNKNOWN) == "UNKNOWN" and repr(st.OTHER) == "OTHER"

    def test_mark_list_swallows_and_defined(self):
        marks = ast.parse("[a, b]").body[0].value
        assert len(st._mark_list(marks)) == 2
        assert len(st._mark_list(marks.elts[0])) == 1
        call = ast.parse("pytest.raises(ValueError)").body[0].value
        assert st._swallows(call)
        assert not st._swallows(ast.parse("open(p)").body[0].value)
        m = st.Module("m", "test/m.py", ast.parse(
            "def f():\n    x = 1\n    self.y = 2\nclass K:\n    pass\n"))
        assert st._defined({"m": m}) == {"f", "x", "y", "K"}

    def test_the_scanners_value_reader(self, tmp_path):
        sc = st.Scanner(_repo(tmp_path))

        def val(text, env=None):
            return sc.value(ast.parse(text, mode="eval").body, env or {})
        assert val("'a'") == "a"
        assert val("m", {"m": "saved"}) == "saved"
        assert val("m") is st.UNKNOWN
        assert val("m == 'saved'", {"m": "saved"}) is True
        assert val("m != 'saved'", {"m": "saved"}) is False
        assert val("m in ('a', 'b')", {"m": "b"}) is True
        assert val("m not in ('a', 'b')", {"m": "b"}) is False
        assert val("not m", {"m": False}) is True
        assert val("m == 'a' or n", {"m": "a"}) is True
        assert val("m == 'a' and n", {"m": "b"}) is False
        assert val("m == 'a' and n", {"m": "a"}) is st.UNKNOWN
        assert val("'x' if m == 'a' else 'y'", {"m": "b"}) == "y"
        assert val("request.param", {"request.param": 3}) == 3
        assert val("m == 'saved'", {"m": st.OTHER}) is False
        truth = sc.truth(ast.parse("m", mode="eval").body, {"m": st.OTHER})
        assert truth is st.UNKNOWN

    def test_forget_drops_what_a_statement_assigns(self, tmp_path):
        sc = st.Scanner(_repo(tmp_path))
        env = {"a": 1, "b": 2, "c": 3}
        sc.forget(ast.parse("for a in x:\n    b = a\n").body[0], env)
        assert env == {"c": 3}

    def test_the_parameter_rows(self, tmp_path):
        sc = st.Scanner(_repo(tmp_path, test_x='''
            import pytest
            A = ["saved"]
            B = tuple(A) + ("served",)
            C = [pytest.param("x", 1, id="x"), ("y", 2)]
            D = make()
        '''))
        m = sc.modules["test_x"]

        def rows(name):
            return sc.rows(ast.parse(name, mode="eval").body, m)
        assert rows("B") == [("saved",), ("served",)]
        assert rows("C") == [("x", 1), ("y", 2)]
        assert rows("D") is None and rows("missing") is None
        assert rows("[*A, 'z']") == [("saved",), ("z",)]


class TestTheFunctionMap:

    _MAP = '''
        _P = "test/test_p.py::"
        FUNCTIONS = {
            "ServerAppBuilder.build": "test/test_s.py::test_a",
            "app:make_document": "test/test_whole.py::TestA::test_b",
            "_shared": "test/test_s.py::test_a",
            "_split": "test/test_s.py::test_split",
            "_active": "test/test_s.py::test_active",
        }
        SETUP_FUNCTIONS = {"venv": _P + "TestV::test_v"}
        TEST_ONLY = {"_seam": ["kept on purpose", "for a test"]}
    '''

    def test_the_tables_are_read_without_importing(self):
        got = st.function_map(textwrap.dedent(self._MAP))
        assert got["FUNCTIONS"]["_shared"] == "test/test_s.py::test_a"
        assert got["SETUP_FUNCTIONS"] == {
            "venv": "test/test_p.py::TestV::test_v"}
        assert got["TEST_ONLY"] == {"_seam": ""}

    def test_text(self):
        node = ast.parse("_P + 'x'", mode="eval").body
        assert st._text(node, {"_P": "a/"}) == "a/x"
        assert st._text(node, {}) is None
        assert st._text(ast.parse("f()", mode="eval").body, {}) is None

    def test_the_two_sets(self):
        listing = {"files": ["test/test_whole.py"], "tests": {
            "test/test_s.py": {"test_a": True, "test_split": {
                "arg": "mode", "served": ["served"], "saved": ["saved"],
                "other": True}}}}
        got = st.suspended_functions(
            listing, st.function_map(textwrap.dedent(self._MAP)),
            {"functions": ["ServerAppBuilder"], "methods": []})
        assert got == {
            "dormant_served": ["ServerAppBuilder.build",
                               "app:make_document"],
            "named_test_suspended": ["_shared"]}

    def test_tables_of_a_repository_without_the_map(self, tmp_path):
        assert st._tables(_repo(tmp_path)) == {}


class TestTheCommandLine:

    def test_write_check_and_summary(self, tmp_path, capsys):
        root = _repo(tmp_path, test_x='''
            import dash_render as dr

            def test_a():
                dr.ServerAppBuilder()

            def test_b():
                pass
        ''')
        assert "missing" in st.stale(root)
        assert st.main(["--root", root, "--check"]) == 1
        assert st.main(["--root", root, "--write"]) == 0
        assert st.stale(root) == ""
        assert st.main(["--root", root, "--check"]) == 0
        with open(os.path.join(root, st.LIST), encoding="utf-8") as fh:
            text = fh.read()
        assert text == st.render(st.build(root))
        assert json.loads(text)["tests"] == {
            "test/test_x.py": {"test_a": True}}
        (tmp_path / "test" / "test_x.py").write_text(
            "def test_a():\n    pass\n")
        why = st.stale(root)
        assert "stale" in why and "test/test_x.py::test_a" in why
        capsys.readouterr()
        assert st.main(["--root", root, "--summary"]) == 0
        assert json.loads(capsys.readouterr().out)["tests_whole"] == 0
        (tmp_path / "test" / "served_suspended.json").write_text("{")
        assert "not JSON" in st.stale(root)


class TestTheCommittedList:

    def test_it_is_what_the_scanner_writes(self):
        """The guard: a test added, moved or changed so that it now builds
        an app (or no longer does) fails here until the list is
        rewritten."""
        assert st.stale(_ROOT) == ""

    def test_conftest_and_the_scanner_agree(self):
        assert C.SERVED_ENV == st.SWITCH
        assert C.SERVED_LIST == os.path.join(_ROOT, st.LIST)
        assert C.SERVED_GUARD_FILES == st.GUARD_FILES
        assert C.SERVED_GUARD_MARK == st.GUARD_MARK

    def test_what_it_holds(self):
        with open(C.SERVED_LIST, encoding="utf-8") as fh:
            got = json.load(fh)
        assert got["switch"] == "DASH_SERVED_TESTS"
        files, tests = got["files"], got["tests"]
        assert "test/test_server_serves.py" in files
        assert "test/test_serve_token.py" in files
        assert not set(files) & set(tests)
        assert "test/test_arch_record.py" not in set(files) | set(tests)
        assert "test/test_function_test_map.py" not in set(files) | set(
            tests)
        assert "test/test_mode_parity.py" in tests
        for rel in list(files) + list(tests):
            assert os.path.isfile(os.path.join(_ROOT, rel)), rel
        for rel, entries in tests.items():
            for name, entry in entries.items():
                assert entry is True or (
                    set(entry) == {"arg", "served", "saved", "other"}
                    and entry["saved"]), (rel, name)
        counts = got["counts"]
        assert counts["files_whole"] == len(files)
        assert counts["files_mixed"] == len(tests)
        assert counts["tests_whole"] > 1000 and counts["tests_split"] > 1000
        assert counts["tests_active"] > counts["tests_whole"]
