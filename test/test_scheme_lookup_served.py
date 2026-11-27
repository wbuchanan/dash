"""The served application's tests of test_scheme_lookup.py.

Split from test_scheme_lookup.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_lookup.py.
"""
import pytest  # noqa: F401

import test_scheme_lookup as _src
from split_helpers import helpers_of
from test_scheme_lookup import (  # noqa: F401
    _TWO, _served_mod, _spec, ado, dr, os, plot_for, tp, warnings)


class TestTheGuards(helpers_of(_src.TestTheGuards)):
    def test_the_directories_never_reach_the_page_or_the_app(self, tmp_path,
                                                             monkeypatch):
        import base64
        import re
        mark = tmp_path / "zz_s34_dirmark"
        mark.mkdir()
        monkeypatch.chdir(tmp_path)
        spec = tp._spec([plot_for("scatter")],
                        {"scheme_dirs": [str(mark)]}, {})
        _r, _w, page = tp._standalone_page(spec)
        tag, sp, dp = tp._write(spec)
        ap = os.path.join(tp._TMP, "app_%s.py" % tag)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            app = fh.read()
        blobs = re.findall(r'_SPEC_B64 = "([A-Za-z0-9+/=]*)"', app)
        app += "".join(base64.b64decode(b).decode("utf-8") for b in blobs)
        assert "zz_s34_dirmark" not in page
        assert "zz_s34_dirmark" not in app

    def test_hostile_directives_are_data(self, ado, monkeypatch):
        import builtins
        import subprocess
        hostile = ("#include s2color\n#delimit ;\nprogram define x\n"
                   "shell rm -rf /\n`=exec(\"1\")'\npython: import os\n"
                   "color p1 <script>alert(1)</script>\n"
                   "color background \"</style><script>\"\n"
                   + " ".join(["x"] * 10000) + "\n\x00\x00color p2 red\x00\n")
        (ado["add"] / "scheme-w34h.scheme").write_text(hostile)
        spec = _spec(ado, {"scheme": "w34h"})

        marks = ("rm -rf", "alert(1)", 'exec("1")', "program define x",
                 "import os")

        def guard(real):
            # Imports run exec on their own code objects; only the scheme
            # file's text reaching one of these is code execution.
            def call(*a, **k):
                flat = []
                for x in a:
                    flat += list(x) if isinstance(x, (list, tuple)) else [x]
                text = " ".join(x for x in flat if isinstance(x, str))
                if any(t in text for t in marks):
                    raise AssertionError("a scheme file ran code: %r"
                                         % text[:80])
                return real(*a, **k)
            return call

        with monkeypatch.context() as m:
            for obj, attr in ((subprocess, "Popen"), (os, "system"),
                              (builtins, "exec"), (builtins, "eval")):
                m.setattr(obj, attr, guard(getattr(obj, attr)))
            _r, _w, page = tp._standalone_page(spec)
            tag, sp, dp = tp._write(spec)
            ap = os.path.join(tp._TMP, "app_%s.py" % tag)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            app = fh.read()
        doc, _mod, _msgs = _served_mod(spec)
        assert "<script>alert" not in page
        # The app carries the parsed directives as data (S33's D-33d): only
        # inside the %r literal of a property dict, never in the document
        # it serves.
        assert all(ln.startswith(("_SCHEME_PROPS = ",
                                  "_GRAPH_SCHEME_PROPS = "))
                   for ln in app.splitlines() if "<script>alert" in ln)
        assert "<script>alert" not in str(doc.to_json())


class TestPerGraphSchemes(helpers_of(_src.TestPerGraphSchemes)):
    def test_the_served_move_keeps_each_graphs_scheme(self):
        _n, filt, action, oracle = tp._MOVES[0]
        spec = tp._spec(graphs=_TWO, build_options={"filter": filt})
        figs, _k = tp._served_after_move(spec, action)
        saved, _k2 = tp._saved_with_qualifier(spec, oracle)

        def fills(f):
            return [(g.get("fill_color"), g.get("line_color"))
                    for g in f["glyphs"]]

        assert len(figs) == len(saved) == 2
        assert fills(figs[1]) == fills(saved[1]), (fills(figs[1]),
                                                   fills(saved[1]))

    def test_one_parse_per_name_served(self, tmp_path, monkeypatch):
        (tmp_path / "b2inc.scheme").write_text("#include nowhere34\n")
        monkeypatch.chdir(tmp_path)
        graphs = [("g%d" % i, [plot_for("scatter")], {"scheme": "b2inc"})
                  for i in (1, 2, 3)]
        _doc, msgs = tp._served(tp._spec(graphs=graphs))
        assert len([m for m in msgs if "nowhere34 not found" in m]) == 1, msgs

    # Parametrized over both formats: written in test_scheme_lookup.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_graphs_scheme_draws_that_graph_only = _src.TestPerGraphSchemes.test_a_graphs_scheme_draws_that_graph_only
    test_a_graphs_scheme_sets_that_graphs_size = _src.TestPerGraphSchemes.test_a_graphs_scheme_sets_that_graphs_size
    test_a_graphs_unknown_scheme_is_reported_once_for_it_alone = _src.TestPerGraphSchemes.test_a_graphs_unknown_scheme_is_reported_once_for_it_alone
    test_each_graph_is_drawn_in_its_own_scheme = _src.TestPerGraphSchemes.test_each_graph_is_drawn_in_its_own_scheme
    test_no_one_scheme_warning = _src.TestPerGraphSchemes.test_no_one_scheme_warning


class TestIncludeWalksTheAdoPath(helpers_of(_src.TestIncludeWalksTheAdoPath)):
    # Parametrized over both formats: written in test_scheme_lookup.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_include_nowhere_still_notes_once = _src.TestIncludeWalksTheAdoPath.test_an_include_nowhere_still_notes_once
    test_an_include_of_a_prefixed_file = _src.TestIncludeWalksTheAdoPath.test_an_include_of_a_prefixed_file


class TestStatasFileName(helpers_of(_src.TestStatasFileName)):
    # Parametrized over both formats: written in test_scheme_lookup.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_graph_level_name_is_found = _src.TestStatasFileName.test_a_graph_level_name_is_found
    test_a_prefixed_file_is_found_in_both_modes = _src.TestStatasFileName.test_a_prefixed_file_is_found_in_both_modes
    test_the_session_scheme_is_found = _src.TestStatasFileName.test_the_session_scheme_is_found


class TestThemeNamesAndFiles(helpers_of(_src.TestThemeNamesAndFiles)):
    # Parametrized over both formats: written in test_scheme_lookup.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_graph_level_alias_is_the_alias_in_both_modes = _src.TestThemeNamesAndFiles.test_a_graph_level_alias_is_the_alias_in_both_modes
    test_an_explicit_alias_loses_to_a_file = _src.TestThemeNamesAndFiles.test_an_explicit_alias_loses_to_a_file
    test_an_explicit_alias_without_a_file_is_the_alias = _src.TestThemeNamesAndFiles.test_an_explicit_alias_without_a_file_is_the_alias
    test_an_inherited_theme_named_file_is_the_file = _src.TestThemeNamesAndFiles.test_an_inherited_theme_named_file_is_the_file


class TestThirdPartySchemes(helpers_of(_src.TestThirdPartySchemes)):
    # Parametrized over both formats: written in test_scheme_lookup.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_ado_path_schemes_unread_directives_are_kept_silently = _src.TestThirdPartySchemes.test_an_ado_path_schemes_unread_directives_are_kept_silently
