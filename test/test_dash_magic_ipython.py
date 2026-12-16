"""test_dash_magic_ipython.py -- dash_magic.py's IPython part (WP-51 NB-5,
NB-6; section 51-05).

dash_magic.py gives a notebook one ``dash`` magic, line and cell
(``%dash``, ``%%dash``), the switch ``%dash on|off|status``, and a cleanup
input transformer that, while the switch is on, hands every ``%%stata``
cell and ``%stata`` line to ``%%dash --switch``/``%dash --switch``, and
always strips ``-nodash``.  The magic rewrites the cell's twoway words with
51-03's rewriter, calls pystata's own ``stata`` magic (found at call time),
and shows the queued pages (51-04's ``_dash_nb_flush``) after the run.

Each test runs cells in a real ``InteractiveShell`` from
``notebook_kernel.isolated_shell`` (R1-6: a temporary IPYTHONDIR, history
off), with fakes for what a kernel running Stata would hold: a ``stata``
magic that logs what it is given, ``sfi`` (Stata's globals), pystata's
``config`` and dash's renderer module.  No Stata, pystata or kernel runs;
51-07 runs the magics under pystata.  The user-visible strings are copied
here from the index's exact text, never imported from dash_magic.  IPython
is imported inside the fixtures and tests: a run without DASH_NOTEBOOK=1
that names this file still imports it, also where IPython is missing.
"""
import dataclasses
import os
import re
import sys
import time
import types

import pytest

pytestmark = pytest.mark.notebook

#: The module's start: nothing under ~/.ipython may be newer.
_START = time.time()

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _HERE)
sys.path.insert(0, ROOT)

import dash_magic as dm  # noqa: E402
import notebook_kernel  # noqa: E402

#: The InteractiveShell is a process-wide singleton: this file's tests run
#: on the same xdist worker as test_notebook_ipython_api.py's, one module
#: after the other, never interleaved.
_GROUP = pytest.mark.xdist_group(name="notebook-ipython-api")

# ---- the index's exact text (TR-51-05.2), copied literally -------------
N1 = ("dash: from here on, graphs in %%stata cells are drawn by dash.\n"
      "      graph export, combine, save and display cannot use a graph dash\n"
      "      draws, so in these cells they are skipped, with a note below the\n"
      "      graphs.  Each graph carries the data it plots into the notebook.\n"
      "      The notebook holds one copy of the plotting library, which the\n"
      "      graphs share; they are drawn in the notebook's own page.  To seal\n"
      "      each graph in its own frame under its own security policy, at\n"
      "      about 1.2 MB more a graph, type: global dash_nbdisplay notshared\n"
      "      Run a cell as %%stata -nodash to have Stata draw it; %dash off\n"
      "      turns dash off.  A notebook you did not run yourself shows its\n"
      "      graphs once you trust it.")
OFF = "dash: off; %%stata cells are drawn by Stata again."
STATUS_OFF = ("dash: the switch is off; %%dash cells and %dash lines are "
              "drawn by dash.")
DISPLAY = {
    "": "dash: graphs are shown in the notebook, sharing one copy of the "
        "plotting library (global dash_nbdisplay: shared).",
    "notshared": "dash: graphs are shown in the notebook, each sealed in its "
                 "own frame (global dash_nbdisplay: notshared).",
    "text": "dash: graphs are shown as a line of text (global "
            "dash_nbdisplay: text).",
    "browser": "dash: graphs are shown in a browser window (global "
               "dash_nbdisplay: browser).",
}
NO_PYSTATA = ("dash: run stata_setup.config() first; %%dash runs its cell "
              "through pystata's %%stata.")
IPY_OLD_7 = "dash notebook needs IPython 8 or later; this kernel has 7.34.0."

_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_ERROR = "variable nosuch not found"


def _plain(out):
    return _ANSI.sub("", out)


def _cell(shell, capsys, text):
    """Run *text* as one cell; its output, ANSI escapes removed."""
    capsys.readouterr()
    shell.run_cell(text)
    return _plain(capsys.readouterr().out)


def _reset_session():
    for f in dataclasses.fields(dm.SESSION):
        setattr(dm.SESSION, f.name, f.default)


def _marked(shell):
    return [t for t in shell.input_transformers_cleanup
            if getattr(t, "_dash_magic_cleanup", False)]


from common_helpers import _newer_than  # noqa: E402,F401


@pytest.fixture(scope="module")
def shell(tmp_path_factory):
    with notebook_kernel.isolated_shell(
            str(tmp_path_factory.mktemp("ipy"))) as sh:
        yield sh


@pytest.fixture
def nb(shell, monkeypatch, capsys):
    """The extension loaded on *shell*, with a fake ``stata`` magic, a fake
    ``sfi``, a fake ``pystata.config`` and a fake renderer module; yields
    the log the fakes write."""
    load = dm.load_ipython_extension
    from IPython.core.magic import (Magics, line_cell_magic, magics_class,
                                    needs_local_scope)
    _reset_session()
    log = types.SimpleNamespace(calls=[], fail=False, ran_skips="", glob={},
                                flushes=0, shows=[], flush_error=None)
    sfi = types.ModuleType("sfi")
    sfi.Macro = types.SimpleNamespace(
        getGlobal=lambda name: log.glob.get(name, ""),
        setGlobal=lambda name, value: log.glob.__setitem__(name, value))
    monkeypatch.setitem(sys.modules, "sfi", sfi)

    config = types.ModuleType("pystata.config")
    config.stconfig = {"grshow": True}

    def set_graph_show(show, perm=False):
        log.shows.append(show)
        config.stconfig["grshow"] = show
    config.set_graph_show = set_graph_show
    monkeypatch.setitem(sys.modules, "pystata.config", config)
    log.config = config

    render = types.ModuleType("_dash_render_export")

    def flush():
        log.flushes += 1
        print("FLUSH")
        if log.flush_error is not None:
            raise log.flush_error
        return 0
    render._dash_nb_flush = flush
    monkeypatch.setitem(sys.modules, "_dash_render_export", render)

    @magics_class
    class FakeStata(Magics):
        @needs_local_scope
        @line_cell_magic
        def stata(self, line, cell=None, local_ns=None):
            log.calls.append((line, cell, local_ns,
                              log.glob.get("dash__nbskip")))
            print("STATA-TEXT")
            if log.fail:
                log.glob["dash__nbskip"] = log.ran_skips
                if cell is not None and "-nogr" in line.split():
                    config.stconfig["grshow"] = False
                raise SystemError(_ERROR + "\nr(111);")

    shell.register_magics(FakeStata)
    load(shell)
    capsys.readouterr()
    yield log
    dm.unload_ipython_extension(shell)
    for kind in ("line", "cell"):
        shell.magics_manager.magics[kind].pop("stata", None)
    shell.magics_manager.registry.pop("FakeStata", None)
    shell.user_ns.pop("x", None)
    _reset_session()


def _no_stata(shell):
    for kind in ("line", "cell"):
        shell.magics_manager.magics[kind].pop("stata", None)


@_GROUP
class TestTheMagic:

    def test_the_decorators(self, shell, nb):
        line = shell.find_line_magic("dash")
        cell = shell.find_cell_magic("dash")
        assert line is not None and cell is not None
        assert line.__func__ is cell.__func__
        assert getattr(line, "_ipython_magic_no_var_expand", False) is True
        assert getattr(line, "needs_local_scope", False) is True
        assert type(line.__self__).__name__ == "DashMagics"
        assert dm._magics_class().__name__ == "DashMagics"


@_GROUP
class TestCellForm:

    def test_flags_and_namespace_pass_through(self, shell, nb, capsys):
        _cell(shell, capsys, "%%dash -qui -gw 6in\nscatter mpg weight\n")
        assert len(nb.calls) == 1
        line, cell, ns, _skips = nb.calls[0]
        assert (line, cell) == ("-qui -gw 6in", "dash scatter mpg weight\n")
        assert ns is shell.user_ns

    def test_the_flag_line_is_not_expanded(self, shell, nb, capsys):
        shell.user_ns["x"] = "PY"
        _cell(shell, capsys, "%%dash -d $x\nscatter mpg weight\n")
        assert [c[0] for c in nb.calls] == ["-d $x"]

    def test_the_body_is_numbered_from_line_2(self, shell, nb, capsys):
        _cell(shell, capsys,
              "%%dash\nscatter mpg weight\ngraph export x.png\n")
        assert [c[1] for c in nb.calls] == [
            "dash scatter mpg weight\n_dash_skip 3 graph export x.png\n"]

    def test_blank_lines_above_the_magic_count_as_the_notebook_counts(
            self, shell, nb, capsys):
        """P4-1 (maintainer, 19nov2026): IPython drops blank lines above a
        %% line before the magic runs, but the notebook numbers them, so
        the notes count them too, in a %%dash cell and in a switched
        %%stata cell."""
        body = "scatter mpg weight\ngraph export x.png\n"
        rows = (("%%dash\n", False, 3), ("\n%%dash\n", False, 4),
                ("\n \n\t\n%%dash\n", False, 6), ("\n\n%%stata\n", True, 5))
        for head, switch, n in rows:
            dm.set_switch(switch, announce=False)
            nb.calls.clear()
            out = _cell(shell, capsys, head + body)
            assert [c[1] for c in nb.calls] == [
                "dash scatter mpg weight\n_dash_skip %d graph export x.png\n"
                % n], head
            assert "graph export on line %d was skipped" % n in out, head
        dm.set_switch(False, announce=False)
        assert dm._lines_above("\n\nx = 1\n%%dash\n") == 0
        assert dm._lines_above("") == 0

    def test_a_failed_nogr_cell_restores_grshow(self, shell, nb, capsys):
        nb.fail = True
        out = _cell(shell, capsys, "%%dash -nogr\nscatter mpg weight\n")
        assert _ERROR in out
        assert nb.config.stconfig["grshow"] is True
        assert nb.shows == [True]
        nb.fail = False
        nb.shows.clear()
        _cell(shell, capsys, "%%dash -nogr\nscatter mpg weight\n")
        assert nb.config.stconfig["grshow"] is True
        assert nb.shows == []


@_GROUP
class TestLineForm:

    def test_one_command_is_rewritten(self, shell, nb, capsys):
        _cell(shell, capsys, "%dash scatter mpg weight\n")
        assert [c[:2] for c in nb.calls] == [("dash scatter mpg weight",
                                              None)]

    def test_globals_are_not_expanded(self, shell, nb, capsys):
        shell.user_ns["x"] = "PY"
        _cell(shell, capsys, '%dash display "$x {x}"\n')
        assert [c[0] for c in nb.calls] == ['display "$x {x}"']


@_GROUP
class TestSwitch:

    def test_replies(self, shell, nb, capsys):
        nb.glob["dash_nbdisplay"] = ""
        assert _cell(shell, capsys, "%dash on\n") == N1 + "\n"
        assert dm.SESSION.switch is True
        assert _cell(shell, capsys, "%dash status\n") == (
            N1 + "\n" + DISPLAY[""] + "\n")
        assert _cell(shell, capsys, "%dash off\n") == OFF + "\n"
        assert dm.SESSION.switch is False
        assert _cell(shell, capsys, "%dash status\n") == (
            STATUS_OFF + "\n" + DISPLAY[""] + "\n")
        assert _cell(shell, capsys, "%dash\n") == (
            STATUS_OFF + "\n" + DISPLAY[""] + "\n")
        assert nb.calls == []

    @pytest.mark.parametrize("value,expected", [
        ("", DISPLAY[""]),
        ("notshared", DISPLAY["notshared"]),
        ("text", DISPLAY["text"]),
        ("browser", DISPLAY["browser"]),
        ("Text", 'dash: global dash_nbdisplay must be empty, notshared, '
                 'text or browser, not "Text".'),
        ("shared", 'dash: global dash_nbdisplay must be empty, notshared, '
                   'text or browser, not "shared".'),
    ])
    def test_status_names_the_display_mode(self, shell, nb, capsys, value,
                                           expected):
        nb.glob["dash_nbdisplay"] = value
        out = _cell(shell, capsys, "%dash status\n")
        assert out.splitlines()[-1] == expected
        assert dm._display_line() == expected

    def test_library_writes_what_the_session_drew(self, shell, nb, capsys,
                                                  monkeypatch):
        """``%dash library`` asks the renderer for the library again, and
        says so; before any graph, or with no renderer loaded, it says
        there is nothing yet (WP-61)."""
        import types
        none = ("dash: no graph has been drawn in this session yet; the "
                "plotting library is written with the first graph.\n")
        monkeypatch.delitem(sys.modules, "_dash_render_export",
                            raising=False)
        assert _cell(shell, capsys, "%dash library\n") == none
        mod = types.ModuleType("_dash_render_export")
        calls = []
        mod._dash_nb_library = lambda: calls.append(1) or n[0]
        monkeypatch.setitem(sys.modules, "_dash_render_export", mod)
        n = [0]
        assert _cell(shell, capsys, "%dash library\n") == none
        n = [3]
        assert _cell(shell, capsys, "%dash library\n") == (
            "dash: the plotting library is written in this cell's output; "
            "the notebook's graphs share it.\n")
        assert calls == [1, 1] and nb.calls == []

    def test_status_before_stata_starts_says_shared(self, shell, nb, capsys,
                                                   monkeypatch):
        monkeypatch.setitem(sys.modules, "sfi", None)
        out = _cell(shell, capsys, "%dash status\n")
        assert out == STATUS_OFF + "\n" + DISPLAY[""] + "\n"

    def test_stata_cells_and_lines_go_through_dash_when_on(self, shell, nb,
                                                           capsys):
        _cell(shell, capsys, "%dash on\n")
        _cell(shell, capsys, "%%stata -qui\ntwoway scatter mpg weight\n")
        _cell(shell, capsys, "%stata scatter mpg weight\n")
        assert [c[:2] for c in nb.calls] == [
            ("-qui", "dash scatter mpg weight\n"),
            ("dash scatter mpg weight", None)]
        assert nb.calls[0][2] is shell.user_ns
        assert not any("--switch" in (c[0] or "") + (c[1] or "")
                       for c in nb.calls)

    def test_switch_modes_expand_as_pystata_does(self, shell, nb, capsys):
        shell.user_ns["x"] = "PY"
        rows = ['%stata display "$x"\n', "%%stata -d $x\nscatter y x\n"]
        for text in rows:
            _cell(shell, capsys, text)
        plain = [c[0] for c in nb.calls]
        assert plain == ['display "PY"', "-d PY"]
        nb.calls.clear()
        dm.set_switch(True, announce=False)
        for text in rows:
            _cell(shell, capsys, text)
        assert [c[0] for c in nb.calls] == plain

    @pytest.mark.parametrize("on", [True, False])
    def test_nodash_runs_plain(self, shell, nb, capsys, on):
        dm.set_switch(on, announce=False)
        _cell(shell, capsys,
              "%%stata -nodash -qui\ntwoway scatter mpg weight\n")
        _cell(shell, capsys, "%stata -nodash tw scatter mpg weight\n")
        assert [c[:2] for c in nb.calls] == [
            ("-qui", "twoway scatter mpg weight\n"),
            ("tw scatter mpg weight", None)]

    def test_off_leaves_stata_alone(self, shell, nb, capsys):
        _cell(shell, capsys, "%%stata\ntwoway scatter mpg weight\n")
        _cell(shell, capsys, "%stata tw scatter mpg weight\n")
        assert [c[:2] for c in nb.calls] == [
            ("", "twoway scatter mpg weight\n"),
            ("tw scatter mpg weight", None)]


@_GROUP
class TestSetSwitch:

    def test_announce_and_silent(self, nb, capsys):
        dm.set_switch(True)
        assert capsys.readouterr().out == N1 + "\n"
        assert dm.SESSION.switch is True and dm.SESSION.n1_shown is True
        dm.set_switch(False)
        assert capsys.readouterr().out == OFF + "\n"
        assert dm.SESSION.switch is False
        _reset_session()
        dm.set_switch(True, announce=False)
        assert capsys.readouterr().out == ""
        assert dm.SESSION.switch is True and dm.SESSION.n1_shown is False


@_GROUP
class TestGlobals:

    def test_get_and_set_go_through_sfi(self, nb):
        dm._set_global("dash__nbskip", " 4")
        assert nb.glob["dash__nbskip"] == " 4"
        assert dm._global("dash__nbskip") == " 4"
        assert dm._global("nosuch") == ""

    def test_a_missing_sfi_reads_empty_and_writes_nothing(self, nb,
                                                          monkeypatch):
        monkeypatch.setitem(sys.modules, "sfi", None)
        assert dm._global("dash_nbdisplay") == ""
        assert dm._set_global("dash__nbskip", "") is None


_ROWS = [
    # (switch, lines, expected)
    (True, ["%%stata\n", "scatter y x\n"],
     ["%%dash --switch\n", "scatter y x\n"]),
    (True, ["%%stata -qui\n", "scatter y x\n"],
     ["%%dash --switch -qui\n", "scatter y x\n"]),
    (True, ["%%stata -qui\r\n", "scatter y x\r\n"],
     ["%%dash --switch -qui\r\n", "scatter y x\r\n"]),
    (True, ["%%stata"], ["%%dash --switch"]),
    (True, ["%%stata?\n"], ["%%stata?\n"]),
    (True, ["%%statax\n", "y\n"], ["%%statax\n", "y\n"]),
    (True, ["%%time\n", "%stata x\n"], ["%%time\n", "%stata x\n"]),
    (True, ["%%stata -nodash -qui\n", "scatter y x\n"],
     ["%%stata -qui\n", "scatter y x\n"]),
    (False, ["%%stata -nodash -qui\n", "scatter y x\n"],
     ["%%stata -qui\n", "scatter y x\n"]),
    (True, ["%%stata -qui -nodash\n", "y\n"], ["%%stata -qui\n", "y\n"]),
    (True, ["for i in range(2):\n", "    %stata display 1\n"],
     ["for i in range(2):\n", "    %dash --switch display 1\n"]),
    (True, ["%stata?\n"], ["%stata?\n"]),
    (True, ["%stata\n"], ["%dash --switch\n"]),
    (True, ["%stata -nodash tw scatter y x\n"], ["%stata tw scatter y x\n"]),
    (False, ["%stata -nodash tw scatter y x\n"], ["%stata tw scatter y x\n"]),
    (True, ["%%dash --switch -qui\n", "y\n"], ["%%dash --switch -qui\n", "y\n"]),
    (False, ["%%stata\n", "scatter y x\n"], ["%%stata\n", "scatter y x\n"]),
    (False, ["%stata x\n", "y = 1\n"], ["%stata x\n", "y = 1\n"]),
    (True, ["x = 1\n", "%stata x\n", "%stata -nodash y\n"],
     ["x = 1\n", "%dash --switch x\n", "%stata y\n"]),
    (True, ["s = '%stata x'\n"], ["s = '%stata x'\n"]),
]


@_GROUP
class TestTransformer:

    @pytest.mark.parametrize("on,lines,expected", _ROWS)
    def test_rows(self, nb, on, lines, expected):
        dm.set_switch(on, announce=False)
        assert dm._dash_cleanup(list(lines)) == expected

    def test_it_is_pure(self, nb, capsys):
        dm.set_switch(True, announce=False)
        capsys.readouterr()
        for _on, lines, _expected in _ROWS:
            before = dataclasses.asdict(dm.SESSION)
            given = list(lines)
            first = dm._dash_cleanup(given)
            assert given == lines
            assert dm._dash_cleanup(given) == first
            assert dataclasses.asdict(dm.SESSION) == before
        untouched = ["x = 1\n", "y = 2\n"]
        assert dm._dash_cleanup(untouched) is untouched
        assert capsys.readouterr().out == ""
        assert dm._dash_cleanup._dash_magic_cleanup is True
        assert not getattr(dm._dash_cleanup, "has_side_effects", False)

    def test_completeness_check_is_unchanged(self, shell, nb):
        dm.set_switch(True, announce=False)
        mgr = shell.input_transformer_manager
        cells = ["%%stata\nscatter y x\n", "%%stata\nscatter y x\n\n",
                 "x = 1\n", "%stata scatter y x\n"]
        with_it = [mgr.check_complete(c) for c in cells]
        marked = _marked(shell)
        assert len(marked) == 1
        for t in marked:
            mgr.cleanup_transforms.remove(t)
        try:
            without = [mgr.check_complete(c) for c in cells]
        finally:
            mgr.cleanup_transforms.extend(marked)
        assert with_it == without


@_GROUP
class TestNoPystata:

    def test_both_forms_say_so_and_run_nothing(self, shell, nb, capsys):
        _no_stata(shell)
        assert _cell(shell, capsys, "%%dash\nscatter mpg weight\n") == (
            NO_PYSTATA + "\n")
        assert _cell(shell, capsys, "%dash scatter mpg weight\n") == (
            NO_PYSTATA + "\n")
        assert nb.calls == [] and nb.flushes == 0
        assert _cell(shell, capsys, "%dash on\n") == N1 + "\n"
        assert _cell(shell, capsys, "%dash off\n") == OFF + "\n"


@_GROUP
class TestFlush:

    @pytest.mark.parametrize("text", ["%%dash\nscatter mpg weight\n",
                                      "%dash scatter mpg weight\n"])
    def test_pages_are_flushed_after_the_run(self, shell, nb, capsys, text):
        out = _cell(shell, capsys, text)
        assert out.index("STATA-TEXT") < out.index("FLUSH")
        assert nb.flushes == 1
        nb.fail = True
        out = _cell(shell, capsys, text)
        assert nb.flushes == 2
        assert out.index("STATA-TEXT") < out.index("FLUSH") < out.index(
            _ERROR)

    def test_no_renderer_module_is_fine(self, shell, nb, capsys,
                                        monkeypatch):
        monkeypatch.delitem(sys.modules, "_dash_render_export")
        capsys.readouterr()
        result = shell.run_cell("%%dash\nscatter mpg weight\n")
        assert result.success
        out = _plain(capsys.readouterr().out)
        assert "STATA-TEXT" in out and "FLUSH" not in out
        assert dm._flush_pages() is None

    def test_a_failing_flush_is_raised_after_a_good_run(self, shell, nb,
                                                        capsys):
        nb.flush_error = RuntimeError("t51 flush broke")
        capsys.readouterr()
        result = shell.run_cell("%%dash\nscatter mpg weight\n")
        out = _plain(capsys.readouterr().out)
        assert not result.success
        assert isinstance(result.error_in_exec, RuntimeError)
        assert out.index("STATA-TEXT") < out.index("FLUSH") < out.index(
            "t51 flush broke")
        assert isinstance(dm._flush_pages(), RuntimeError)


@_GROUP
class TestLoad:

    def test_loading_twice_adds_one_transformer(self, shell, nb):
        dm.load_ipython_extension(shell)
        dm.load_ipython_extension(shell)
        assert _marked(shell) == [dm._dash_cleanup]
        assert shell.find_line_magic("dash") is not None

    def test_unload_removes_everything(self, shell, nb):
        dm.set_switch(True, announce=False)
        dm.unload_ipython_extension(shell)
        assert shell.find_line_magic("dash") is None
        assert shell.find_cell_magic("dash") is None
        assert "DashMagics" not in shell.magics_manager.registry
        assert _marked(shell) == []
        assert dm.SESSION.switch is False
        dm.unload_ipython_extension(shell)
        assert shell.find_line_magic("dash") is None
        assert shell.find_line_magic("stata") is not None

    def test_ipython_below_8_is_refused(self, shell, nb, monkeypatch):
        import IPython
        dm.unload_ipython_extension(shell)
        monkeypatch.setattr(IPython, "version_info", (7, 34, 0, ""))
        monkeypatch.setattr(IPython, "__version__", "7.34.0")
        with pytest.raises(ImportError) as exc:
            dm.load_ipython_extension(shell)
        assert str(exc.value) == IPY_OLD_7
        assert shell.find_line_magic("dash") is None
        assert shell.find_cell_magic("dash") is None
        assert _marked(shell) == []
        assert _callbacks(shell) == []

    def test_loading_twice_registers_one_callback(self, shell, nb):
        dm.load_ipython_extension(shell)
        dm.load_ipython_extension(shell)
        cbs = _callbacks(shell)
        assert len(cbs) == 1 and cbs[0] is shell._dash_magic_after
        assert shell._dash_magic_pending == []
        dm.unload_ipython_extension(shell)
        assert _callbacks(shell) == []
        assert not hasattr(shell, "_dash_magic_pending")
        assert not hasattr(shell, "_dash_magic_after")


# ---- NB-6: notices and the notes below the graphs ----------------------
N2 = ("dash: graphs in %%dash cells and %dash lines are drawn by dash.\n"
      "      graph export, combine, save and display cannot use a graph dash\n"
      "      draws, so there they are skipped, with a note below the graphs.\n"
      "      Each graph carries the data it plots into the notebook.\n"
      "      The notebook holds one copy of the plotting library, which the\n"
      "      graphs share; they are drawn in the notebook's own page.  To seal\n"
      "      each graph in its own frame under its own security policy, at\n"
      "      about 1.2 MB more a graph, type: global dash_nbdisplay notshared\n"
      "      Use %%stata or %stata to have Stata draw them.  A notebook you did\n"
      "      not run yourself shows its graphs once you trust it.")
WAY = {"switch-cell": "run the cell as %%stata -nodash, or turn dash off "
                      "with %dash off",
       "switch-line": "run the line as %stata -nodash, or turn dash off "
                      "with %dash off",
       "cell": "run the cell as %%stata",
       "line": "run the line with %stata"}
SKIP_EXPORT = ("dash: graph export on {lines} was skipped: it cannot export a "
               "graph dash draws.  Save a dash graph with the save button on "
               "its toolbar.  To have Stata's twoway draw this cell's graphs, "
               "so that graph export writes a file, {way}.")
SKIP_COMBINE = ("dash: graph combine on {lines} was skipped: it cannot combine "
                "graphs dash draws.  To put several dash graphs on one page, "
                "give each a name() and run dash build.  To have Stata's "
                "twoway draw this cell's graphs, so that graph combine draws "
                "them, {way}.")
SKIP_SAVE = ("dash: graph save on {lines} was skipped: a graph dash draws is "
             "not in Stata's graph memory.  dash saves a page with "
             "saving(file.html).  To have Stata's twoway draw this cell's "
             "graphs, so that graph save writes a .gph file, {way}.")
SKIP_DISPLAY = ("dash: graph display on {lines} was skipped: a graph dash "
                "draws is not in Stata's graph memory; a named dash graph is "
                "drawn by dash build.  To have Stata's twoway draw this "
                "cell's graphs, so that graph display shows them, {way}.")
DOFILE = ("dash: {lines} runs a do-file; only this cell's text is rewritten, "
          "so the do-file's graphs are drawn by Stata, and its graph export, "
          "combine, save and display run.")
DOFILES = ("dash: {lines} run do-files; only this cell's text is rewritten, "
           "so their graphs are drawn by Stata, and their graph export, "
           "combine, save and display run.")
PROGRAM = ("dash: program {name}, defined on line {line}, draws its twoway "
           "graphs with dash wherever it runs.")
PROGRAM_SKIPS = "  Its graph export, combine, save and display are skipped."
FAILED = ("dash: this cell stopped with an error.  If dash refused a command "
          "it was given in place of twoway, {way} to have Stata's twoway "
          "draw it.")

_EXPORT_CELL = "%%dash\nscatter mpg weight\ngraph export x.png\n"


def _ev(line, kind, detail="x"):
    return dm.Event(line, kind, detail)


def _callbacks(shell):
    return [cb for cb in shell.events.callbacks["post_execute"]
            if getattr(cb, "_dash_magic_after", False)]


@_GROUP
class TestSkipMessages:

    def test_each_kind_once(self, nb):
        events = []
        for kind in ("skipped-display", "skipped-save", "skipped-combine",
                     "skipped-export"):
            events += [_ev(5, kind), _ev(2, kind)]
        events.append(_ev(4, "do-file"))
        way = "run the cell as %%stata"
        assert dm.skip_messages(events, "cell", False) == [
            "dash: graph export on lines 2 and 5 was skipped: it cannot "
            "export a graph dash draws.  Save a dash graph with the save "
            "button on its toolbar.  To have Stata's twoway draw this cell's "
            "graphs, so that graph export writes a file, " + way + ".",
            "dash: graph combine on lines 2 and 5 was skipped: it cannot "
            "combine graphs dash draws.  To put several dash graphs on one "
            "page, give each a name() and run dash build.  To have Stata's "
            "twoway draw this cell's graphs, so that graph combine draws "
            "them, " + way + ".",
            "dash: graph save on lines 2 and 5 was skipped: a graph dash "
            "draws is not in Stata's graph memory.  dash saves a page with "
            "saving(file.html).  To have Stata's twoway draw this cell's "
            "graphs, so that graph save writes a .gph file, " + way + ".",
            "dash: graph display on lines 2 and 5 was skipped: a graph dash "
            "draws is not in Stata's graph memory; a named dash graph is "
            "drawn by dash build.  To have Stata's twoway draw this cell's "
            "graphs, so that graph display shows them, " + way + ".",
            "dash: line 4 runs a do-file; only this cell's text is "
            "rewritten, so the do-file's graphs are drawn by Stata, and its "
            "graph export, combine, save and display run."]

    @pytest.mark.parametrize("mode,lines", [
        ("cell", "line 3"), ("switch-cell", "line 3"),
        ("line", "this line"), ("switch-line", "this line")])
    def test_each_way(self, nb, mode, lines):
        got = dm.skip_messages([_ev(3, "skipped-export")], mode, False)
        assert got == [SKIP_EXPORT.format(lines=lines, way=WAY[mode])]
        if lines == "this line":
            assert "graph export on this line was skipped" in got[0]

    def test_lines_phrase(self, nb):
        assert dm._lines_phrase([3]) == "line 3"
        assert dm._lines_phrase([7, 3]) == "lines 3 and 7"
        assert dm._lines_phrase([9, 3, 7, 3]) == "lines 3, 7 and 9"

    def test_do_file_forms(self, nb):
        assert dm.skip_messages([_ev(4, "do-file")], "cell", False) == [
            "dash: line 4 runs a do-file; only this cell's text is "
            "rewritten, so the do-file's graphs are drawn by Stata, and its "
            "graph export, combine, save and display run."]
        assert dm.skip_messages([_ev(4, "do-file"), _ev(6, "do-file")],
                                "cell", False) == [
            "dash: lines 4 and 6 run do-files; only this cell's text is "
            "rewritten, so their graphs are drawn by Stata, and their graph "
            "export, combine, save and display run."]
        assert dm.skip_messages([_ev(1, "do-file")], "line", False) == [
            DOFILE.format(lines="this line")]
        assert dm.skip_messages([_ev(4, "do-file"), _ev(4, "do-file")],
                                "switch-cell", False) == [
            DOFILE.format(lines="line 4")]

    def test_program_lines(self, nb):
        assert dm.skip_messages([_ev(2, "program", "myg")], "cell",
                                False) == [
            "dash: program myg, defined on line 2, draws its twoway graphs "
            "with dash wherever it runs."]
        assert dm.skip_messages([_ev(2, "program", "myg skips")], "cell",
                                False) == [
            "dash: program myg, defined on line 2, draws its twoway graphs "
            "with dash wherever it runs.  Its graph export, combine, save "
            "and display are skipped."]
        assert dm.skip_messages([_ev(0, "skipped-export")], "cell",
                                False) == []

    def test_order_and_failure(self, nb):
        events = [_ev(9, "program", "pg"), _ev(8, "do-file"),
                  _ev(7, "skipped-display"), _ev(6, "skipped-save"),
                  _ev(5, "skipped-combine"), _ev(4, "skipped-export"),
                  _ev(2, "rewritten", "twoway")]
        way = WAY["cell"]
        assert dm.skip_messages(events, "cell", False) == [
            SKIP_EXPORT.format(lines="line 4", way=way),
            SKIP_COMBINE.format(lines="line 5", way=way),
            SKIP_SAVE.format(lines="line 6", way=way),
            SKIP_DISPLAY.format(lines="line 7", way=way),
            DOFILE.format(lines="line 8"),
            PROGRAM.format(name="pg", line=9)]
        failed = dm.skip_messages(events, "cell", True)
        assert failed[-1] == FAILED.format(way=way)
        assert not any(m.startswith("dash: program") for m in failed)
        assert dm.skip_messages([_ev(2, "program", "pg")], "switch-cell",
                                True) == [
            FAILED.format(way=WAY["switch-cell"])]
        assert dm.skip_messages([_ev(3, "skipped-export"),
                                 _ev(4, "do-file")], "cell", True) == [
            SKIP_EXPORT.format(lines="line 3", way=way),
            DOFILE.format(lines="line 4")]
        assert dm.skip_messages([], "cell", True) == []

    def test_unknown_mode(self, nb):
        with pytest.raises(ValueError):
            dm.skip_messages([], "plain", False)


@_GROUP
class TestRanEvents:

    def test_rows(self, nb):
        events = (_ev(2, "rewritten"), _ev(3, "skipped-export"),
                  _ev(4, "do-file"), _ev(5, "skipped-combine"),
                  _ev(6, "program", "pg"))
        assert dm._ran_events(events, {3}) == (
            _ev(2, "rewritten"), _ev(3, "skipped-export"),
            _ev(6, "program", "pg"))
        assert dm._ran_events(events, set()) == (
            _ev(2, "rewritten"), _ev(6, "program", "pg"))
        assert dm._ran_events(events, {3, 5}) == (
            _ev(2, "rewritten"), _ev(3, "skipped-export"),
            _ev(5, "skipped-combine"), _ev(6, "program", "pg"))
        for value, expected in (("", set()), (" 3", {3}),
                                (" 3 5 x 5", {3, 5})):
            nb.glob["dash__nbskip"] = value
            assert dm._read_skips() == expected

    def test_an_unreadable_global_is_no_record(self, nb, monkeypatch):
        monkeypatch.setitem(sys.modules, "sfi", None)
        assert dm._read_skips() == set()


@_GROUP
class TestAfterCell:

    def test_prints_and_clears(self, nb, capsys):
        holder = types.SimpleNamespace(_dash_magic_pending=["a", "b"])
        after = dm._after_cell_for(holder)
        assert after._dash_magic_after is True
        after()
        assert capsys.readouterr().out == "a\nb\n"
        assert holder._dash_magic_pending == []
        after()
        assert capsys.readouterr().out == ""
        dm._after_cell_for(types.SimpleNamespace())()
        assert capsys.readouterr().out == ""


@_GROUP
class TestMessagesInCells:

    def test_success_order(self, shell, nb, capsys):
        dm.SESSION.n1_shown = True
        out = _cell(shell, capsys, _EXPORT_CELL)
        msg = SKIP_EXPORT.format(lines="line 3", way="run the cell as %%stata")
        assert out == "STATA-TEXT\nFLUSH\n" + msg + "\n"

    def test_the_skip_global_is_cleared_before_the_run(self, shell, nb,
                                                       capsys):
        nb.glob["dash__nbskip"] = " 9"
        _cell(shell, capsys, _EXPORT_CELL)
        assert [c[3] for c in nb.calls] == [""]

    def test_failure_order(self, shell, nb, capsys):
        nb.fail, nb.ran_skips = True, " 3"
        out = _cell(shell, capsys, _EXPORT_CELL)
        way = WAY["cell"]
        msg = SKIP_EXPORT.format(lines="line 3", way=way)
        failed = FAILED.format(way=way)
        assert out.index("FLUSH") < out.index(_ERROR) < out.index(msg) \
            < out.index(failed)
        assert out.endswith(msg + "\n" + failed + "\n")
        assert shell._dash_magic_pending == []

    def test_failure_names_only_recorded_lines(self, shell, nb, capsys):
        cell = ("%%dash\nscatter mpg weight\ngraph export x.png\nnosuch\n"
                "graph combine a b\n")
        way = WAY["cell"]
        nb.fail, nb.ran_skips = True, " 3"
        out = _cell(shell, capsys, cell)
        tail = out[out.index(_ERROR):]
        assert SKIP_EXPORT.format(lines="line 3", way=way) in tail
        assert "graph combine on" not in out
        assert tail.endswith(FAILED.format(way=way) + "\n")
        nb.ran_skips = ""
        out = _cell(shell, capsys, cell)
        assert "was skipped" not in out
        assert out.endswith(FAILED.format(way=way) + "\n")

    def test_without_a_pending_list_the_notes_print_at_once(
            self, shell, nb, capsys):
        del shell._dash_magic_pending
        try:
            nb.fail, nb.ran_skips = True, " 3"
            out = _cell(shell, capsys, _EXPORT_CELL)
        finally:
            shell._dash_magic_pending = []
        msg = SKIP_EXPORT.format(lines="line 3", way=WAY["cell"])
        assert out.index("FLUSH") < out.index(msg) < out.index(_ERROR)

    @pytest.mark.parametrize("on,text,lines,mode", [
        (False, _EXPORT_CELL, "line 3", "cell"),
        (False, "%dash graph export x.png\n", "this line", "line"),
        (True, "%%stata\nscatter mpg weight\ngraph export x.png\n", "line 3",
         "switch-cell"),
        (True, "%stata graph export x.png\n", "this line", "switch-line"),
    ])
    def test_each_mode_names_its_way_back(self, shell, nb, capsys, on, text,
                                          lines, mode):
        dm.set_switch(on, announce=False)
        out = _cell(shell, capsys, text)
        assert out.endswith(SKIP_EXPORT.format(lines=lines, way=WAY[mode])
                            + "\n")

    @pytest.mark.parametrize("flag", ["-qui", "-nogr"])
    def test_quiet_and_nogr_still_print(self, shell, nb, capsys, flag):
        out = _cell(shell, capsys, "%%dash " + flag
                    + "\nscatter mpg weight\ngraph export x.png\n")
        assert [c[0] for c in nb.calls] == [flag]
        assert out.endswith(SKIP_EXPORT.format(lines="line 3",
                                               way=WAY["cell"]) + "\n")

    def test_a_do_file_line_is_noted(self, shell, nb, capsys):
        out = _cell(shell, capsys, "%%dash\ndo x.do\n")
        assert out.endswith(DOFILE.format(lines="line 2") + "\n")

    def test_a_program_is_noted_once(self, shell, nb, capsys):
        cell = ("%%dash\nprogram define myg\n  twoway scatter mpg weight\n"
                "  graph export x.png\nend\nmyg\n")
        out = _cell(shell, capsys, cell)
        assert "_dash_skip 0 graph export x.png" in nb.calls[0][1]
        assert out.endswith(PROGRAM.format(name="myg", line=2)
                            + PROGRAM_SKIPS + "\n")
        assert out.count("dash: program myg") == 1
        assert "graph export on line" not in out

    def test_a_failed_program_cell_gets_the_failure_line(self, shell, nb,
                                                         capsys):
        nb.fail = True
        cell = ("%%dash\nprogram define myg\n  twoway scatter mpg weight\n"
                "  graph export x.png\nend\nmyg\n")
        out = _cell(shell, capsys, cell)
        tail = out[out.index(_ERROR):]
        assert tail.endswith(FAILED.format(way="run the cell as %%stata")
                             + "\n")
        assert "dash: program" not in out


def _on(shell, capsys):
    return _cell(shell, capsys, "%dash on\n")


def _silent_on(shell, capsys):
    dm.set_switch(True, announce=False)
    return ""


_NOTICE_ROWS = {
    # id: (steps, N1 count, N2 count)
    "dash-twice": (["%%dash\nscatter mpg weight\n"] * 2, 0, 1),
    "dash-line": (["%dash scatter mpg weight\n"], 0, 1),
    "on-then-dash": ([_on, "%%dash\nscatter mpg weight\n"], 1, 0),
    "silent-stata-twice": ([_silent_on] + ["%%stata\nscatter mpg weight\n"]
                           * 2, 1, 0),
    "silent-dash-then-stata": ([_silent_on, "%%dash\nscatter mpg weight\n",
                                "%%stata\nscatter mpg weight\n"], 1, 1),
    "status-twice": ([_silent_on, "%dash status\n", "%dash status\n"], 2, 0),
}


@_GROUP
class TestNotices:

    @pytest.mark.parametrize("row", sorted(_NOTICE_ROWS))
    def test_first_use_rows(self, shell, nb, capsys, row):
        steps, n1, n2 = _NOTICE_ROWS[row]
        out = ""
        for step in steps:
            out += step(shell, capsys) if callable(step) else _cell(
                shell, capsys, step)
        assert (out.count(N1), out.count(N2)) == (n1, n2)
        if row == "silent-dash-then-stata":
            assert out.index(N2) < out.index(N1)

    def test_the_notice_comes_before_the_cell_output(self, shell, nb,
                                                     capsys):
        out = _cell(shell, capsys, "%%dash\nscatter mpg weight\n")
        assert out.index(N2) < out.index("STATA-TEXT")
        assert out.startswith(N2 + "\n")

    def test_the_notice_function(self, nb):
        assert dm._first_use_notice("cell") == N2
        assert dm._first_use_notice("line") is None
        assert dm._first_use_notice("switch-cell") == N1
        assert dm._first_use_notice("switch-line") is None
        assert (dm.SESSION.n1_shown, dm.SESSION.n2_shown) == (True, True)


# Keep this class last: it checks the whole module's runs.
@_GROUP
class TestIsolation:

    def test_nothing_under_the_home_ipython(self):
        home = os.path.join(os.path.expanduser("~"), ".ipython")
        assert _newer_than(home, _START) == []
