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
N1 = ("dash: from here on, twoway graphs in %%stata cells are drawn by dash.\n"
      "      graph export, combine, save and display cannot use a graph dash\n"
      "      draws, so in these cells they are skipped, with a note below the\n"
      "      graphs.  Each graph carries the data it plots into the notebook.\n"
      "      Run a cell as %%stata -nodash to have Stata draw it; %dash off\n"
      "      turns dash off.  A notebook you did not run yourself shows its\n"
      "      graphs once you trust it.")
OFF = "dash: off; %%stata cells are drawn by Stata again."
STATUS_OFF = ("dash: the switch is off; %%dash cells and %dash lines are "
              "drawn by dash.")
DISPLAY = {
    "": "dash: graphs are shown in the notebook (global dash_nbdisplay: "
        "embed).",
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


def _newer_than(folder, since):
    """The files and folders under *folder* modified after *since*."""
    found = []
    for base, dirs, names in os.walk(folder):
        for n in dirs + names:
            p = os.path.join(base, n)
            try:
                if os.lstat(p).st_mtime > since:
                    found.append(p)
            except OSError:
                pass
    return found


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
        ("text", DISPLAY["text"]),
        ("browser", DISPLAY["browser"]),
        ("Text", 'dash: global dash_nbdisplay must be empty, text or '
                 'browser, not "Text".'),
    ])
    def test_status_names_the_display_mode(self, shell, nb, capsys, value,
                                           expected):
        nb.glob["dash_nbdisplay"] = value
        out = _cell(shell, capsys, "%dash status\n")
        assert out.splitlines()[-1] == expected
        assert dm._display_line() == expected

    def test_status_before_stata_starts_says_embed(self, shell, nb, capsys,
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


# Keep this class last: it checks the whole module's runs.
@_GROUP
class TestIsolation:

    def test_nothing_under_the_home_ipython(self):
        home = os.path.join(os.path.expanduser("~"), ".ipython")
        assert _newer_than(home, _START) == []
