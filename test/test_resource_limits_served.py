"""The served application's tests of test_resource_limits.py.

Split from test_resource_limits.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_resource_limits.py.
"""
import pytest  # noqa: F401

import test_resource_limits as _src
from split_helpers import helpers_of
from test_resource_limits import (  # noqa: F401
    RangeSlider, Select, _HERE, _SERVED_PROBE, _fire, _frame, _graph,
    _kpi, _named, _served, _spec, _standalone, _walk, _warns,
    _widest_rows, _write, dr, drawn_renderers, exec_app, importlib,
    itertools, make_data_json, np, os, pd, re, src, subprocess,
    symtable, sys, warnings)

pytestmark = pytest.mark.batch


class TestMbandBandsIsBounded(helpers_of(_src.TestMbandBandsIsBounded)):
    @pytest.mark.parametrize("bands, drawn, noted", [
        ("1000", 1000, False), ("1001", 37, True)])
    def test_the_two_modes_use_the_same_limit(self, tmp_path, bands, drawn,
                                              noted):
        """The server's bound is the contract; standalone must match it:
        bands(1000) is drawn in both modes, and bands(1001) in neither --
        each says so and draws Stata's default instead.

        This read ``"1000" in`` the builder's source and ``"hi=" in``
        map_mband's.  The builder's text holds no bands bound at all --
        its "1000" was in 10000 (the limiter's key cap), 1000000 and a
        comment's xlabel(2000(1000)4000) -- and any ``hi=`` passed.
        Measured 24sep2026: with map_mband's bound raised to 10,000 (both
        modes run it; the served app copies it), and with the served app
        given its own ``_MAX_MBANDS = 10000``, it passed.  Now both modes
        draw the band medians of 5,000 distinct x, at the bound and one
        past it: bands(1000) is 1,000 knots in each; bands(1001) is outside
        [1, 1000], so each notes it and uses the default rule,
        round(min(10*log10(5000), sqrt(5000))) = 37 bands."""
        from bokeh.models import GlyphRenderer
        n = 5000
        df = pd.DataFrame({"x": np.arange(n, dtype=float),
                           "y": np.sin(np.arange(n) / 50.0)})
        spec = _spec([_graph("g1", [{"type": "mband", "yvar": "y",
                                     "xvar": "x",
                                     "options": {"bands": bands}}])])

        def knots(models):
            return [len(m.data_source.data["x_mb"]) for m in models
                    if isinstance(m, GlyphRenderer)
                    and "x_mb" in m.data_source.data]

        r, _html, msgs = _standalone(tmp_path, spec, df)
        doc, built, session, _src = _served(tmp_path, spec, df)
        saved = knots(r.figures["g1"].renderers)
        served = knots(doc.select({"type": GlyphRenderer}))
        assert saved == served == [drawn], (saved, served)
        note = "mband option bands(%s) is outside [1.0, 1000.0]" % bands
        assert len(_named(msgs, note)) == int(noted), msgs
        assert len(_named(built + session, note)) == int(noted), (
            built, session)
        assert dr._MAX_MBANDS == 1000


class TestTheServedAppHasTheSameBounds(helpers_of(_src.TestTheServedAppHasTheSameBounds)):
    def test_a_power_tower_does_not_hang_the_served_app(self, tmp_path):
        import itertools
        import json
        import warnings as _w
        import pandas as pd
        sys.path.insert(0, _HERE)
        from conftest import make_data_json
        tag = next(itertools.count(9000))
        sp = tmp_path / "s.json"
        dp = tmp_path / "d.json"
        sp.write_text(json.dumps({
            "graphs": [{"name": "g1", "graph_options": {"name": "g1"},
                        "options": {},
                        "plots": [{"type": "scatter", "yvar": "y",
                                   "xvar": "x", "options": {}},
                                  {"type": "function", "expr": "9^9^9^9",
                                   "options": {}}]}],
            "kpis": [],
            "build_options": {"layout": "auto", "registry": "g1",
                              "level": "95", "formats": {}, "theme": "",
                              "scheme": "", "session_scheme": ""}}))
        dp.write_text(json.dumps(make_data_json(
            pd.DataFrame({"x": [1.0, 2.0], "y": [3.0, 4.0]}))))
        ap = tmp_path / f"a_{tag}.py"
        with _w.catch_warnings():
            _w.simplefilter("ignore")
            dr.ServerAppBuilder(str(sp), str(dp)).build(str(ap))
        # In a child process with a timeout: this ran in-process with no
        # assertion and no timeout, so a hang -- the defect -- hung the
        # suite rather than failing it, and the GIL-holding integer power
        # it guards against cannot be interrupted from inside the process.
        try:
            p = subprocess.run(
                [sys.executable, "-c", _SERVED_PROBE % (
                    os.path.abspath(os.path.join(_HERE, "..")),
                    os.path.abspath(_HERE), str(ap))],
                capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            pytest.fail("the served app did not return within 60s from "
                        "function 9^9^9^9: an integer power bomb reached its "
                        "evaluator")
        assert p.returncode == 0, p.stderr[-1500:]
        got = json.loads(p.stdout.strip().splitlines()[-1])
        # Measured 24sep2026 at a2c7502: the scatter draws both rows; the
        # function is drawn at each of its 300 x with every y missing, and
        # nothing is said -- twoway's own answer, since 9^9^9^9 overflows
        # and is missing in Stata, which twoway draws as nothing, in
        # silence (test_the_served_evaluator_does_not_compute_integer_powers
        # pins the same for the shared map_function).
        assert got["drawn"] == [["Line", 300, 0], ["Scatter", 2, 2]], got
        assert not [n for n in got["notes"] if n.startswith("dash")], got


class TestAnOversizedDatasetIsNotRefused(helpers_of(_src.TestAnOversizedDatasetIsNotRefused)):
    def test_the_server_app_builds_past_the_old_cap(self, tmp_path):
        # Flipped: test_the_server_app_is_refused_at_build ->
        # test_the_server_app_builds_past_the_old_cap -- the refusal was
        # wrong because the maintainer removed the size caps (P4-3).
        spec = _spec([_graph("g1")], limits={"cells": 10})
        _, sp, dp = _write(tmp_path, spec, _frame(12))
        dr.ServerAppBuilder(sp, dp).build(str(tmp_path / "a.py"))
        assert (tmp_path / "a.py").exists()


class TestTheBytesOfTextAreNotLimited(helpers_of(_src.TestTheBytesOfTextAreNotLimited)):
    def test_the_server_app_builds_past_the_old_cap(self, tmp_path):
        # Flipped: test_the_server_app_is_refused_at_build ->
        # test_the_server_app_builds_past_the_old_cap -- the refusal was
        # wrong because the maintainer removed the size caps (P4-3).
        spec = _spec([_graph("g1")], limits={"bytes": 40})
        _, sp, dp = _write(tmp_path, spec, _frame(12))
        dr.ServerAppBuilder(sp, dp).build(str(tmp_path / "a.py"))
        assert (tmp_path / "a.py").exists()

    def test_the_server_app_builds_at_the_limit(self, tmp_path):
        spec = _spec([_graph("g1")], limits={"bytes": 48})
        doc, built, _, _ = _served(tmp_path, spec, _frame(12))
        assert not _named(built, "bytes of text")


class TestTheGraphAndPlotLimits(helpers_of(_src.TestTheGraphAndPlotLimits)):
    def test_both_modes_draw_only_the_graphs_within_the_limit(self, tmp_path):
        spec = _spec([_graph("a"), _graph("b"), _graph("c")],
                     limits={"graphs": 2})
        r, _, msgs = _standalone(tmp_path, spec, _frame())
        assert sorted(r.figures) == ["a", "b"]
        assert _named(msgs, "3 graphs and KPI cards", "dash_max_graphs")
        doc, built, _, _ = _served(tmp_path, spec, _frame())
        figs = [m for m in _walk(doc) if type(m).__name__ == "figure"]
        assert len(figs) == 2
        assert _named(built, "3 graphs and KPI cards", "dash_max_graphs")


class TestADropdownOnAContinuousVariable(helpers_of(_src.TestADropdownOnAContinuousVariable)):
    def test_the_served_app_draws_a_range_and_says_so_at_build(self, tmp_path):
        """The served twin of the test above: a RangeSlider, the note at
        build, and a recompute that filters by a range.

        The range type was checked only in the app's text
        (``"'type': 'range'" in src``), and the served recompute does not
        read that text: it filters by each widget's own type
        (_dash_frame_filter_mask).  Measured 24sep2026: with the
        RangeSlider's type set to "dropdown" -- its [lo, hi] compared as a
        category, every row dropped at the first move -- this passed.  Now
        the slider is moved, as a browser moves it, and the graph must
        hold the rows inside the range."""
        from bokeh.models import GlyphRenderer
        spec = _spec([_graph("g1")], build={"filter": "x, type(dropdown)"},
                     limits={"filter_options": 5})
        doc, built, _, _src = _served(tmp_path, spec, _frame(12))
        sliders = list(doc.select({"type": RangeSlider}))
        assert len(sliders) == 1, sliders
        assert not list(doc.select({"type": Select}))
        assert _named(built, "filter(x) has 12 distinct values",
                      "type(range)")
        scatters = [r for r in drawn_renderers(
                        doc.select({"type": GlyphRenderer}))
                    if type(r.glyph).__name__ == "Scatter"]
        assert len(scatters) == 1, scatters
        data = scatters[0].data_source.data
        # Before the move: every row, as the unfiltered graph draws it.
        assert sorted(data["x"]) == [float(i) for i in range(12)]
        _fire(sliders[0], (3.0, 7.0))
        data = scatters[0].data_source.data
        assert sorted(data["x"]) == [3.0, 4.0, 5.0, 6.0, 7.0], (
            f"the served range [3, 7] kept x = {sorted(data['x'])}")

    def test_a_served_string_dropdown_lists_its_first_values(self, tmp_path):
        spec = _spec([_graph("g1")], build={"filter": "s, type(dropdown)"},
                     limits={"filter_options": 5})
        doc, built, _, _ = _served(tmp_path, spec, _frame(12))
        sel = list(doc.select({"type": Select}))
        assert len(sel) == 1 and len(sel[0].options) == 6
        assert _named(built, "filter(s) has 12 distinct values",
                      "the first 5")


class TestByOnAHighCardinalityVariable(helpers_of(_src.TestByOnAHighCardinalityVariable)):
    def test_both_modes_draw_the_first_panels(self, tmp_path):
        spec = _spec([_graph("g1", by="g")], limits={"by_groups": 4})
        r, _, msgs = _standalone(tmp_path, spec, _frame(24, groups=12))
        panels = [k for k in r.figures if k.startswith("g1")]
        assert len(panels) == 4, sorted(r.figures)
        assert _named(msgs, "by(g) on graph 'g1' has 12 groups")
        doc, built, _, _ = _served(tmp_path, spec, _frame(24, groups=12))
        figs = [m for m in _walk(doc) if type(m).__name__ == "figure"]
        assert len(figs) == 4
        assert _named(built, "by(g) on graph 'g1' has 12 groups"), (
            "the served build did not say so; a server app's own output "
            "may never reach the user")

    def test_the_served_count_is_of_the_qualified_rows(self, tmp_path):
        """12 groups overall, 3 inside the qualifier: no note, 3 panels.

        The note's absence was read as "groups, more than", words no check
        in this file finds present -- the hole test_resource_limits.cscript
        RL-08 had.  Measured 24sep2026: with the served build counting the
        UNQUALIFIED rows, and the note reworded to "has 12 groups; the 4
        one graph draws are the first 4 in sort order" (which every
        positive check here still reads), this passed while the note
        fired.  Now the absence is of the note's own opening, for any
        count, and the same graph without its qualifier is the positive
        control: the reader finds that note there."""
        spec = _spec([_graph("g1", by="g", if_expr="g < 3")],
                     limits={"by_groups": 4})
        doc, built, _, _ = _served(tmp_path, spec, _frame(24, groups=12))
        figs = [m for m in _walk(doc) if type(m).__name__ == "figure"]
        assert len(figs) == 3
        assert not _named(built, "by(g) on graph 'g1' has"), built
        spec = _spec([_graph("g1", by="g")], limits={"by_groups": 4})
        _doc, built, _, _ = _served(tmp_path, spec, _frame(24, groups=12))
        assert len(_named(built, "by(g) on graph 'g1' has 12 groups")) == 1, (
            built)


class TestByColsCannotOutgrowThePanels(helpers_of(_src.TestByColsCannotOutgrowThePanels)):
    @pytest.mark.parametrize("build", [
        {"layout": "auto"}, {"layout": "bs"}, {"layout": "auto",
                                               "tabs": "A: g1"},
    ])
    def test_the_served_app_hands_gridplot_the_panels_alone(self, tmp_path,
                                                            build):
        from adversarial_matrix_helpers import _load_app, _session
        spec = _spec([_graph("g1", by="g, cols(1000000)")], build=build)
        tag, sp, dp = _write(tmp_path, spec, _frame(12, groups=4))
        ap = tmp_path / f"rl_app_{tag}.py"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(str(ap))
        ns = _load_app(ap.read_text(), f"rl_cols_{tag}")
        widths = _widest_rows(ns)
        doc = _session(ns)
        figs = [m for m in _walk(doc) if type(m).__name__ == "figure"]
        assert len(figs) == 4
        assert widths and max(widths) <= 4, (
            f"the app handed gridplot() a row of {max(widths):,} cells for "
            f"four panels")

    @pytest.mark.parametrize("cols", ["4", "5", "1000000"])
    def test_a_cols_past_the_panels_draws_one_row_as_it_always_did(
            self, tmp_path, cols):
        from bokeh.models import GridPlot
        spec = _spec([_graph("g1", by=f"g, cols({cols})")])
        want = [(0, 0), (0, 1), (0, 2), (0, 3)]

        def panels(grids):
            # Flipped (WP-30 P1.15a): the grid holds the overall text's
            # chrome cells too; the panel rows are read without them.
            from by_panel_probe import is_chrome
            [g] = [g for g in grids
                   if any(type(c[0]).__name__ == "figure"
                          for c in g.children)]
            # WP-30 P1.15c: columns from the first panel column, past the
            # y-axis title's.
            got = [(c[1], c[2]) for c in g.children if not is_chrome(c[0])]
            c0 = min((c for _, c in got), default=0)
            return [(r, c - c0) for r, c in got]

        r, _, _ = _standalone(tmp_path, spec, _frame(12, groups=4))
        assert panels(r._last_layout_root.select({"type": GridPlot})) == want
        doc, _, _, _ = _served(tmp_path, spec, _frame(12, groups=4))
        assert panels(doc.select({"type": GridPlot})) == want


class TestTheTabAndFilterLimits(helpers_of(_src.TestTheTabAndFilterLimits)):
    def test_both_modes_draw_the_tabs_within_the_limit(self, tmp_path):
        spec = _spec([_graph("a"), _graph("b"), _graph("c")],
                     build={"tabs": "A: a / B: b / C: c"},
                     limits={"tabs": 2})
        r, html, msgs = _standalone(tmp_path, spec, _frame())
        assert html.count('"name":"TabPanel"') == 2, (
            html.count('"name":"TabPanel"'))
        assert _named(msgs, "tabs() has 3 tabs")
        doc, _b, _s, _ = _served(tmp_path, spec, _frame())
        tabs = [m for m in _walk(doc) if type(m).__name__ == "Tabs"]
        assert len(tabs) == 1 and len(tabs[0].tabs) == 2

    def test_both_modes_build_the_filters_within_the_limit(self, tmp_path):
        spec = _spec([_graph("g1")],
                     build={"filter": "x, type(range) || y, type(range) || "
                                      "g, type(range)"},
                     limits={"filters": 2})
        r, _, msgs = _standalone(tmp_path, spec, _frame())
        assert len(r.filter_widgets) == 2
        assert _named(msgs, "3 filters", "dash_max_filters")
        doc, built, _, _ = _served(tmp_path, spec, _frame())
        assert len(list(doc.select({"type": RangeSlider}))) == 2
        assert _named(built, "3 filters", "dash_max_filters")

    def test_a_second_build_in_one_session_still_names_the_cap(self,
                                                                tmp_path):
        """Stata's Python lives as long as Stata, so a saved build runs
        in the module a served build used before it.  The served build's
        filter-cap note must not silence the saved page's: render() parsed
        the filters, which notes the cap, before it forgot the previous
        build's notes (WP-29 P0.11 moved the parse first), so the saved
        build after a served one said nothing (seen under make test,
        worker gw7)."""
        spec = _spec([_graph("g1")],
                     build={"filter": "x, type(range) || y, type(range) || "
                                      "g, type(range)"},
                     limits={"filters": 2})
        _served(tmp_path, spec, _frame())
        r, _, msgs = _standalone(tmp_path, spec, _frame())
        assert len(r.filter_widgets) == 2
        assert _named(msgs, "3 filters", "dash_max_filters"), msgs


class TestTheServedAppDefinesEveryNameItReads(helpers_of(_src.TestTheServedAppDefinesEveryNameItReads)):
    def test_no_function_in_the_app_reads_an_undefined_global(self, tmp_path):
        import builtins
        spec = _spec([_graph("g1", by="g")],
                     build={"filter": "s, type(dropdown) || x, type(range)",
                            "tabs": "A: g1"},
                     kpis=[_kpi("k1")])
        _, _, _, src = _served(tmp_path, spec, _frame())
        top = symtable.symtable(src, "app.py", "exec")
        defined = {s.get_name() for s in top.get_symbols()
                   if s.is_assigned() or s.is_imported()}
        used = {}

        def walk(t, path):
            for c in t.get_children():
                p = path + [c.get_name()]
                for sym in c.get_symbols():
                    if sym.is_global() and sym.is_referenced():
                        used.setdefault(sym.get_name(), "/".join(p))
                walk(c, p)

        walk(top, [])
        # Extended (WP-29 P0.13 F2, A3): the module level too -- the app's
        # __main__ calls _dash_watch_parent, and a name read only there
        # escaped the walk of child scopes.  Dunder names are skipped:
        # Python 3.14's symtable reports __conditional_annotations__.
        for sym in top.get_symbols():
            nm = sym.get_name()
            if sym.is_referenced() and not sym.is_assigned() and \
                    not sym.is_imported() and \
                    not re.match(r"^__\w+__$", nm):
                used.setdefault(nm, "<module>")
        missing = {n: where for n, where in used.items()
                   if n not in defined and not hasattr(builtins, n)}
        assert not missing, missing
        for name in ("_DASH_LIMITS", "_dash_limits", "_dash_limit_hint",
                     "_dash_by_groups", "_dash_dropdown_values",
                     "_dash_filter_truncation_note", "_dash_watch_parent",
                     # WP-29 P0.12a: the key's gates, opener and self-made
                     # key, and the globals __main__ and Gate B read.
                     "_dash_token_auth", "_dash_session_token_ok",
                     "_dash_open_tokenized", "_dash_announce_key",
                     "_dash_bokeh_serve_key", "_DASH_TOKEN_RE",
                     "_DASH_SERVE_TOKEN", "_DASH_LINK_DIR"):
            assert name in defined, name


class TestTheBoundsThatAlreadyWorkedAreKept(helpers_of(_src.TestTheBoundsThatAlreadyWorkedAreKept)):
    def test_the_served_app_carries_the_same_values(self, tmp_path):
        spec = _spec([_graph("g1")])
        tag, sp, dp = _write(tmp_path, spec, _frame())
        ap = tmp_path / f"rl_bounds_{tag}.py"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(str(ap))
            ms = importlib.util.spec_from_file_location(
                f"_rl_bounds_{tag}", str(ap))
            mod = importlib.util.module_from_spec(ms)
            ms.loader.exec_module(mod)
        for name in ("_MAX_MBANDS", "_MAX_EXPR_CHARS", "_FP_GRID_MAX",
                     "_WEBGL_THRESHOLD", "_DASH_LIMITS"):
            assert getattr(mod, name) == getattr(dr, name), name

    @pytest.mark.parametrize("given", [80, 70000])
    def test_the_port_is_refused_in_every_place_it_is_read(
            self, tmp_path, monkeypatch, given, capsys):
        """GAPS2 F1: main(), the generated app's own --port, and
        dash_render.py's --launch launcher each used to clamp an
        out-of-range port to 1024..65535 instead of refusing it -- so
        `python app.py --port 80' served on 1024, silently, with no
        message anywhere.  Each site now refuses and names the range;
        main() and the launcher write and start nothing."""
        import argparse
        import runpy
        import subprocess as _sp
        import bokeh.server.server as bss
        spec = _spec([_graph("g1")])
        _, sp, dp = _write(tmp_path, spec, _frame())

        # main(): raises, writes nothing.
        app = str(tmp_path / "app_main.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with pytest.raises(argparse.ArgumentTypeError):
                dr.main(sp, dp, app, mode="server", port=given)
        assert not os.path.exists(app), "main() wrote a file before raising"

        # A validly-built app, to drive its own --port refusal below.
        app2 = str(tmp_path / "app_ok.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.main(sp, dp, app2, mode="server", port=5006)
        with open(app2, encoding="utf-8") as fh:
            src = fh.read()

        # The app's own --port: refuses before a Server is ever built.
        seen = {}

        class _Loop:
            def add_callback(self, *a):
                pass

            def call_later(self, *a):
                pass

            def start(self):
                pass

            def stop(self):
                pass

        class _Server:
            def __init__(self, apps, **kw):
                seen["port"] = kw.get("port")
                self.io_loop = _Loop()

            def start(self):
                pass

            def show(self, *a):
                pass

            def stop(self):
                pass

        monkeypatch.setattr(bss, "Server", _Server)
        monkeypatch.setattr(sys, "argv", ["app.py", "--port", str(given)])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with pytest.raises(SystemExit) as ei:
                exec_app(src, "app.py", {"__name__": "__main__"})
        assert ei.value.code == 2
        assert "port" not in seen, (
            "a Server was built with an unbound port: %r" % seen)
        err = capsys.readouterr().err
        assert "1024" in err and "65535" in err, err

        # dash_render.py --launch: refuses before starting the app.
        started = {}

        class _Proc:
            def __init__(self, cmd, *a, **k):
                started["cmd"] = list(cmd)

            def wait(self):
                return 0

        monkeypatch.setattr(_sp, "Popen", _Proc)
        monkeypatch.setattr(sys, "argv", [
            "dash_render.py", "--spec", sp, "--data", dp,
            "--output", str(tmp_path / "app_launch.py"), "--mode", "server",
            "--launch", "--no-browser", "--port", str(given)])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with pytest.raises(SystemExit) as ei2:
                runpy.run_path(os.path.join(_HERE, "..", "dash_render.py"),
                               run_name="__main__")
        assert ei2.value.code == 2
        assert started.get("cmd") is None, (
            "the launcher started the app with %r" % started)
        err2 = capsys.readouterr().err
        assert "1024" in err2 and "65535" in err2, err2


class TestTheHelpersOneByOne(helpers_of(_src.TestTheHelpersOneByOne)):
    def test_the_builder_parses_the_data_once(self, tmp_path):
        b = self._builder(tmp_path, _spec([_graph("g1")]), _frame())
        assert b._data() is b._data()

    def test_the_builders_frame_is_the_saved_renderers(self, tmp_path):
        spec = _spec([_graph("g1")])
        b = self._builder(tmp_path, spec, _frame())
        frame = b._frame()
        _, sp, dp = _write(tmp_path, spec, _frame())
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            saved = dr.DashRenderer(sp, dp).df
        pd.testing.assert_frame_equal(frame, saved)
        assert not pd.api.types.is_numeric_dtype(frame["s"])

    def test_the_by_plan_warns_over_the_limit_only(self, tmp_path):
        spec = _spec([_graph("g1", by="g")], limits={"by_groups": 4})
        b = self._builder(tmp_path, spec, _frame(24, groups=12))
        dr._dash_reset_notes()
        _, msgs = _warns(b._plan_by_groups)
        assert _named(msgs, "by(g) on graph 'g1' has 12 groups")
        spec = _spec([_graph("g1", by="g")], limits={"by_groups": 12})
        b = self._builder(tmp_path, spec, _frame(24, groups=12))
        dr._dash_reset_notes()
        _, msgs = _warns(b._plan_by_groups)
        assert not msgs

    def test_the_build_lets_go_of_the_parsed_data(self, tmp_path):
        spec = _spec([_graph("g1", by="g")], build={"filter": "g, type(dropdown)"})
        b = self._builder(tmp_path, spec, _frame())
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            b.build(str(tmp_path / "a.py"))
        assert b._data_cache is None and b._frame_cache is None


class TestNoSizeCap(helpers_of(_src.TestNoSizeCap)):
    def test_a_page_past_the_old_caps_is_drawn_in_both_modes(self, tmp_path):
        # _frame's column s is a string variable, which the bytes cap
        # counted; at cells 1 and bytes 1 both caps refused this spec.
        spec = _spec([_graph("g1")], limits={"cells": 1, "bytes": 1})
        r, html, _ = _standalone(tmp_path, spec, _frame(12))
        assert "g1" in r.figures and len(html) > 1000
        doc, built, _, _ = _served(tmp_path, spec, _frame(12))
        assert doc.roots
        assert not _named(built, "would embed"), built
