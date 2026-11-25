"""Executed notebooks, end to end (WP-51 TL-2, section 51-07).

Four notebooks, written by scripts/make_notebook_e2e.py into
test/fixtures/, run on a real kernel from test/notebook_kernel.py: the
project's .venv-notebook Python, pystata, Stata and this checkout's dash.
The tests read the executed notebooks and check what a user sees: the
display rule (the cell's last unnamed graph, then every ``dash build``
page, after Stata's text, the notes below), each skip note in each
way-back mode, ``%%stata -nodash``, ``%dash off``, ``-nogr``, ``quietly``,
``$dash_nbdisplay``, a cell that stops on an error in both orders, a
program defined in a cell, ``dash serve`` in a kernel, the saved-to lines,
the notices, the preference, the namespace, and that no browser opened
and nothing persistent changed.

The notebooks run once per process, holding one Stata slot
(``executed_runs``): whichever of this file and test_notebook_browser.py
runs first executes them and keeps them on the pytest config, and the
other reuses them.  Every message is built here from index.md's "Exact
user-visible text", once.  Lines count as the notebook numbers them: the
``%%stata`` line is line 1.  Set DASH_NB_E2E_KEEP=<folder> to keep a copy
of each executed notebook there, its consecutive streams merged as
Jupyter saves them (``notebook_kernel.write_executed``, WP-51 Q-11).

Only the standard library, pytest and notebook_kernel are imported at
module level; nbformat is imported where it is used.
"""
import html
import os
import re
import subprocess
import sys
import time

import pytest

pytestmark = pytest.mark.notebook_e2e

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import notebook_kernel as NK  # noqa: E402

_GENERATOR = os.path.join(NK.REPO, "scripts", "make_notebook_e2e.py")
_FIXTURES = os.path.join(NK.REPO, "test", "fixtures")
#: The four notebooks, in the order they run (pref2 after pref1).
FIXTURE_FILES = ("notebook_e2e.ipynb", "notebook_e2e_plain.ipynb",
                 "notebook_e2e_pref1.ipynb", "notebook_e2e_pref2.ipynb")
STEMS = tuple(f[:-len(".ipynb")] for f in FIXTURE_FILES)
_STARTUP = os.path.join("ipython", "profile_default", "startup",
                        "60-dash-notebook.py")
_STARTUP_MARKER = ("# written by dash_setup; dash_setup, nonotebook "
                   "removes it")
_SANDBOX = 'sandbox="allow-scripts allow-downloads allow-popups"'
_STATA_RC = os.path.expanduser("~/.stata19/console/stata19.rc")
#: The do-file the dofile cell runs, written into the run folder.
_INNER_DO = ('twoway scatter mpg weight, title("Inner")\n'
             'graph export "inner.png", replace\n')

# ---------------------------------------------------------------------------
# index.md's exact user-visible text, built once
# ---------------------------------------------------------------------------
_WAY = {"switch-cell": "run the cell as %%stata -nodash, or turn dash off "
                       "with %dash off",
        "switch-line": "run the line as %stata -nodash, or turn dash off "
                       "with %dash off",
        "cell": "run the cell as %%stata",
        "line": "run the line with %stata"}

_SKIP = {
    "export": ("dash: graph export on {lines} was skipped: it cannot export "
               "a graph dash draws.  Save a dash graph with the save button "
               "on its toolbar.  To have Stata's twoway draw this cell's "
               "graphs, so that graph export writes a file, {way}."),
    "combine": ("dash: graph combine on {lines} was skipped: it cannot "
                "combine graphs dash draws.  To put several dash graphs on "
                "one page, give each a name() and run dash build.  To have "
                "Stata's twoway draw this cell's graphs, so that graph "
                "combine draws them, {way}."),
    "save": ("dash: graph save on {lines} was skipped: a graph dash draws is "
             "not in Stata's graph memory.  dash saves a page with "
             "saving(file.html).  To have Stata's twoway draw this cell's "
             "graphs, so that graph save writes a .gph file, {way}."),
    "display": ("dash: graph display on {lines} was skipped: a graph dash "
                "draws is not in Stata's graph memory; a named dash graph is "
                "drawn by dash build.  To have Stata's twoway draw this "
                "cell's graphs, so that graph display shows them, {way}."),
}

N1 = ("dash: from here on, twoway graphs in %%stata cells are drawn by dash.\n"
      "      graph export, combine, save and display cannot use a graph dash\n"
      "      draws, so in these cells they are skipped, with a note below the\n"
      "      graphs.  Each graph carries the data it plots into the notebook.\n"
      "      Run a cell as %%stata -nodash to have Stata draw it; %dash off\n"
      "      turns dash off.  A notebook you did not run yourself shows its\n"
      "      graphs once you trust it.")
N2 = ("dash: twoway graphs in %%dash cells and %dash lines are drawn by dash.\n"
      "      graph export, combine, save and display cannot use a graph dash\n"
      "      draws, so there they are skipped, with a note below the graphs.\n"
      "      Each graph carries the data it plots into the notebook.  Use\n"
      "      %%stata or %stata to have Stata draw them.  A notebook you did\n"
      "      not run yourself shows its graphs once you trust it.")
_OFF = "dash: off; %%stata cells are drawn by Stata again."
_STATUS_OFF = ("dash: the switch is off; %%dash cells and %dash lines are "
               "drawn by dash.")
_EMBED_LINE = ("dash: graphs are shown in the notebook (global "
               "dash_nbdisplay: embed).")
_READY = ("dash: %dash and %%dash are ready; %dash on draws every %%stata "
          "cell's twoway graphs with dash.")
# 25nov2026: the served application is suspended, so dash serve is refused
# before its notebook check, in a kernel as anywhere, with r(199).
_SERVE = ("dash serve: the served application is not available in this "
          "version of dash.  Use dash build to write the dashboard as a page.")
_SAVED = "dash: dashboard saved to "
_PREVIEW = "dash: this page is a temporary preview"
_GRAPH_WINDOW = "graph export writes the graph in Stata's Graph window"

#: The frames of the executed notebook_e2e.ipynb, in output order (the
#: page Chrome opens; R1-27).  A row added to that notebook updates it.
_FRAME_TITLES = ["Switch one", "Loop 3", "Rule build", "Rule build two",
                 "BS build", "Quiet one", "Qui one", "Skip one",
                 "Program one", "Program one", "Before error"]
#: The frames whose page dash build named, as {title: file in the run
#: folder}: their lines name it.
_SAVED_FRAMES = {"Rule build": "rule_build.html",
                 "Rule build two": "rule_build2.html",
                 "BS build": "bs_build.html"}


def _BAD_DISPLAY(value):
    return ('dash: global dash_nbdisplay must be empty, text or browser, '
            'not "%s".' % value)


def _lines(ns):
    """``line 3``, ``lines 3 and 7``, ``lines 3, 7 and 9``; a string (the
    line forms' ``this line``) is returned as it is."""
    if isinstance(ns, str):
        return ns
    ns = sorted(set(ns))
    if len(ns) == 1:
        return "line %d" % ns[0]
    return "lines %s and %d" % (", ".join(str(n) for n in ns[:-1]), ns[-1])


def _skip(kind, lines, mode):
    return _SKIP[kind].format(lines=_lines(lines), way=_WAY[mode])


def _dofile(lines, several=False):
    if several:
        return ("dash: %s run do-files; only this cell's text is rewritten, "
                "so their graphs are drawn by Stata, and their graph export, "
                "combine, save and display run." % _lines(lines))
    return ("dash: %s runs a do-file; only this cell's text is rewritten, so "
            "the do-file's graphs are drawn by Stata, and its graph export, "
            "combine, save and display run." % _lines(lines))


def _program(name, line, skips):
    out = ("dash: program %s, defined on line %d, draws its twoway graphs "
           "with dash wherever it runs." % (name, line))
    if skips:
        out += "  Its graph export, combine, save and display are skipped."
    return out


def _failed(mode):
    return ("dash: this cell stopped with an error.  If dash refused a "
            "command it was given in place of twoway, %s to have Stata's "
            "twoway draw it." % _WAY[mode])


def _base(title, path):
    base = 'dash graph "%s"' % title if title else "dash graph"
    return base + (", saved to " + path if path else "")


def _covered(title, path):
    return (_base(title, path) + ".  Trust this notebook to see it: in "
            "Notebook 7, File > Trust Notebook; in JupyterLab, Trust "
            "Notebook in the command palette.")


def _plain(title, path):
    if path:
        return (_base(title, path) + ".  Open the notebook in Jupyter, or "
                "the saved page in a browser, to see it.")
    return _base(title, path) + ".  Open the notebook in Jupyter to see it."


def _textmode(title, path):
    if path:
        return _base(title, path) + "."
    return _base(title, path) + " (not kept: give saving() to keep the page)."


# ---------------------------------------------------------------------------
# Running the notebooks, once per process
# ---------------------------------------------------------------------------
def _pyexec_lines():
    """The lines of Stata's console settings file naming pyexec (R1-36)."""
    try:
        with open(_STATA_RC, encoding="utf-8", errors="replace") as fh:
            return [ln.rstrip("\n") for ln in fh if "pyexec" in ln]
    except FileNotFoundError:
        return []


def _substitute(nb, work):
    for cell in nb.cells:
        cell.source = (cell.source.replace("@@REPO@@", NK.REPO)
                       .replace("@@WORK@@", work)
                       .replace("@@STATA_UTILITIES@@", NK.STATA_UTILITIES))
    return nb


def _read_text(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except FileNotFoundError:
        return None


def executed_runs(request, tmp_path_factory):
    """``{stem: (executed notebook, run folder)}``, executed once per
    process (D-51-07.c) and kept on ``request.config``: the four
    notebooks in order, holding one Stata slot, each in a run folder of
    its own except pref2, which shares pref1's (so its kernel finds
    pref1's startup file).  Also kept there: the pyexec lines before the
    runs, the start time, and pref1's startup file as pref1 left it."""
    config = request.config
    runs = getattr(config, "_dash_nb_e2e_runs", None)
    if runs is not None:
        return runs
    import nbformat
    config._dash_nb_e2e_start = time.time()
    config._dash_nb_e2e_pyexec = _pyexec_lines()
    keep = os.environ.get("DASH_NB_E2E_KEEP", "")
    runs = {}
    with NK.stata_slot():
        for stem in STEMS:
            if stem == "notebook_e2e_pref2":
                work = runs["notebook_e2e_pref1"][1]
            else:
                work = os.path.realpath(str(tmp_path_factory.mktemp(stem)))
            with open(os.path.join(work, "inner.do"), "w",
                      encoding="utf-8") as fh:
                fh.write(_INNER_DO)
            nb = _substitute(nbformat.read(
                os.path.join(_FIXTURES, stem + ".ipynb"), as_version=4), work)
            out = NK.run_notebook(nb, work, timeout=600)
            runs[stem] = (out, work)
            if stem == "notebook_e2e_pref1":
                config._dash_nb_e2e_pref1 = _read_text(
                    os.path.join(work, _STARTUP))
            if keep:
                os.makedirs(keep, exist_ok=True)
                NK.write_executed(out, os.path.join(keep, stem + ".ipynb"))
    config._dash_nb_e2e_runs = runs
    return runs


@pytest.fixture(scope="module")
def runs(request, tmp_path_factory):
    return executed_runs(request, tmp_path_factory)


# ---------------------------------------------------------------------------
# Reading the outputs
# ---------------------------------------------------------------------------
def _cell(nb, tag):
    found = [c for c in nb.cells if c.metadata.get("dash_e2e") == tag]
    assert len(found) == 1, (tag, len(found))
    return found[0]


def _outs(nb, tag):
    return list(_cell(nb, tag).outputs)


def _joined(value):
    return "".join(value) if isinstance(value, list) else str(value)


def _frames(nb, tag):
    """``[(output index, title)]`` of the outputs showing a sealed frame."""
    out = []
    for i, o in enumerate(_outs(nb, tag)):
        h = _joined(o.get("data", {}).get("text/html", ""))
        if "<iframe" not in h:
            continue
        assert _SANDBOX in h and 'srcdoc="' in h, (tag, i)
        m = re.search(r'<iframe title="([^"]*)"', h)
        out.append((i, html.unescape(m.group(1)) if m else None))
    return out


def _titles(nb, tag):
    return [t for _i, t in _frames(nb, tag)]


def _svgs(nb, tag):
    return [i for i, o in enumerate(_outs(nb, tag))
            if "image/svg+xml" in o.get("data", {})]


def _streams(nb, tag):
    """``[(output index, text)]`` of the stream outputs, with Stata's
    wrapped lines joined again (Stata breaks a line longer than its
    linesize and starts the rest with ``> ``)."""
    return [(i, _joined(o.get("text", "")).replace("\n> ", ""))
            for i, o in enumerate(_outs(nb, tag))
            if o.get("output_type") == "stream"]


def _text(nb, tag):
    return "".join(t for _i, t in _streams(nb, tag))


def _errors(nb, tag):
    return [(i, o) for i, o in enumerate(_outs(nb, tag))
            if o.get("output_type") == "error"]


def _where(nb, tag, needle):
    """The output indexes of the stream outputs holding *needle*."""
    return [i for i, t in _streams(nb, tag) if needle in t]


def _plain_of(nb, tag, k=0):
    """The ``text/plain`` value of the *k*-th frame of the cell."""
    i = _frames(nb, tag)[k][0]
    return _joined(_outs(nb, tag)[i]["data"]["text/plain"])


def _nb(runs, stem="notebook_e2e"):
    return runs[stem][0]


def _work(runs, stem="notebook_e2e"):
    return runs[stem][1]


def _all_text(nb):
    """Every output of *nb* as text: streams, every MIME value, errors."""
    parts = []
    for c in nb.cells:
        for o in c.get("outputs", []):
            parts.append(_joined(o.get("text", "")))
            for v in o.get("data", {}).values():
                parts.append(_joined(v))
            parts.append(str(o.get("evalue", "")))
            parts.extend(o.get("traceback", []))
    return "\n".join(parts)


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


# ---------------------------------------------------------------------------
# The tests
# ---------------------------------------------------------------------------
class TestTheFixtures:

    def test_the_fixtures_are_the_generators(self):
        r = subprocess.run([sys.executable, _GENERATOR, "--check"],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr

    def test_each_fixture_is_valid_and_empty(self):
        import nbformat
        for stem in STEMS:
            path = os.path.join(_FIXTURES, stem + ".ipynb")
            with open(path, encoding="utf-8") as fh:
                raw = fh.read()
            nb = nbformat.reads(raw, as_version=4)
            nbformat.validate(nb)
            assert all(c.outputs == [] and c.execution_count is None
                       for c in nb.cells), stem
            for bad in ("/Users/", "/private/", "/tmp/"):
                assert bad not in raw, (stem, bad)
            assert nb.metadata["kernelspec"]["name"] == NK.KERNEL_NAME


class TestTheSwitch:

    def test_on_prints_the_notice_once(self, runs):
        nb = _nb(runs)
        assert _text(nb, "on").count(N1) == 1
        assert _all_text(nb).count(N1) == 2      # on, and status

    def test_status_prints_it_again(self, runs):
        t = _text(_nb(runs), "status")
        assert t.count(N1) == 1 and _EMBED_LINE in t

    def test_a_twoway_cell_is_one_dash_frame(self, runs):
        nb = _nb(runs)
        assert _titles(nb, "draw") == ["Switch one"]
        assert _plain_of(nb, "draw") == _plain("Switch one", None)
        assert _svgs(nb, "draw") == []
        assert N1 not in _text(nb, "draw")
        assert "draw-end" in _text(nb, "draw")


class TestTheDisplayRule:

    def test_the_last_unnamed_graph_then_every_build(self, runs):
        assert _titles(_nb(runs), "rule") == ["Loop 3", "Rule build",
                                              "Rule build two"]
        assert _svgs(_nb(runs), "rule") == []

    def test_stata_text_comes_first(self, runs):
        nb = _nb(runs)
        first = _frames(nb, "rule")[0][0]
        start = _where(nb, "rule", "rule-start")
        assert start and start[0] < first

    def test_named_graphs_register_and_show_nothing(self, runs):
        t = _text(_nb(runs), "rule")
        assert "dash: graph 'g1' registered." in t
        assert "dash: graph 'g2' registered." in t
        assert not {"Named one", "Named two"} & set(_titles(_nb(runs),
                                                          "rule"))

    def test_quietly_hides_text_not_graphs(self, runs):
        nb = _nb(runs)
        assert _titles(nb, "quiet") == ["Quiet one"]
        assert _titles(nb, "qui") == ["Qui one"]

    def test_a_bs_build_is_one_frame(self, runs):
        nb = _nb(runs)
        assert _titles(nb, "bs") == ["BS build"]
        assert _plain_of(nb, "bs") == _plain(
            "BS build", os.path.join(_work(runs), "bs_build.html"))

    def test_the_notebook_s_frames(self, runs):
        nb = _nb(runs)
        got = [t for c in nb.cells for t in _titles(nb, c.metadata.dash_e2e)]
        assert got == _FRAME_TITLES


class TestTheSkips:

    def test_each_kind_once_in_order_below_the_graphs(self, runs):
        nb = _nb(runs)
        frame = _frames(nb, "skips")
        assert [t for _i, t in frame] == ["Skip one"]
        below = "".join(t for i, t in _streams(nb, "skips") if i > frame[0][0])
        notes = [_skip("export", [3, 7], "switch-cell"),
                 _skip("combine", [4], "switch-cell"),
                 _skip("save", [5], "switch-cell"),
                 _skip("display", [6], "switch-cell")]
        at = [below.find(n) for n in notes]
        assert all(below.count(n) == 1 for n in notes), below
        assert at == sorted(at), at
        assert _text(nb, "skips").count("dash: graph ") == 4

    def test_a_do_file_runs_under_stata_with_its_note(self, runs):
        nb = _nb(runs)
        assert _svgs(nb, "dofile") and _frames(nb, "dofile") == []
        assert os.path.isfile(os.path.join(_work(runs), "inner.png"))
        assert _dofile([2]) in _text(nb, "dofile")

    @pytest.mark.parametrize("stem, tag, kind, lines, mode", [
        ("notebook_e2e", "skips", "export", [3, 7], "switch-cell"),
        ("notebook_e2e", "lineskip", "export", "this line", "switch-line"),
        ("notebook_e2e_plain", "cell", "export", [3], "cell"),
        ("notebook_e2e_plain", "line", "export", "this line", "line"),
    ])
    def test_each_mode_names_its_way_back(self, runs, stem, tag, kind,
                                          lines, mode):
        t = _text(_nb(runs, stem), tag)
        assert t.count(_skip(kind, lines, mode)) == 1, t

    def test_skipped_commands_write_no_file(self, runs):
        for stem, names in (
                ("notebook_e2e", ("skip.png", "skip2.png", "skip.gph",
                                  "prog.png", "line.png", "err.png")),
                ("notebook_e2e_plain", ("cell.png", "line2.png"))):
            for n in names:
                assert not os.path.exists(os.path.join(_work(runs, stem),
                                                       n)), n


class TestTheProgramLine:

    def test_the_definition_prints_one_program_line(self, runs):
        nb = _nb(runs)
        t = _text(nb, "program")
        assert _titles(nb, "program") == ["Program one"]
        assert t.count(_program("e2ep", 3, skips=True)) == 1
        assert "graph export on" not in t
        assert not os.path.exists(os.path.join(_work(runs), "prog.png"))

    def test_the_program_draws_with_dash_wherever_it_runs(self, runs):
        nb = _nb(runs)
        assert _titles(nb, "program-nodash") == ["Program one"]
        assert _svgs(nb, "program-nodash") == []
        assert "dash:" not in _text(nb, "program-nodash")


class TestTheWayBack:

    def test_nodash_draws_with_stata_and_exports(self, runs):
        nb = _nb(runs)
        assert _svgs(nb, "nodash") and _frames(nb, "nodash") == []
        assert os.path.isfile(os.path.join(_work(runs), "nodash.png"))
        assert "dash:" not in _text(nb, "nodash")

    def test_nogr_shows_nothing(self, runs):
        nb = _nb(runs)
        assert _frames(nb, "nogr") == [] and _svgs(nb, "nogr") == []
        assert "nogr-end" in _text(nb, "nogr")

    def test_off_hands_cells_back_to_stata(self, runs):
        nb = _nb(runs)
        assert _text(nb, "off") == _OFF + "\n"
        assert _svgs(nb, "after-off") and _frames(nb, "after-off") == []

    def test_a_plain_stata_cell_is_untouched(self, runs):
        nb = _nb(runs, "notebook_e2e_plain")
        for tag in ("plain-twoway", "off-cell"):
            assert _svgs(nb, tag) and _frames(nb, tag) == [], tag
            assert "dash:" not in _text(nb, tag), tag

    def test_a_failed_nogr_cell_leaves_graphs_on(self, runs):
        nb = _nb(runs, "notebook_e2e_plain")
        assert _frames(nb, "nogr-error") == []
        assert len(_errors(nb, "nogr-error")) == 1
        assert _titles(nb, "after-nogr") == ["After nogr"]


class TestTheErrorCell:

    def test_graphs_so_far_then_the_error_then_notes_for_lines_run(
            self, runs):
        nb = _nb(runs)
        frames = _frames(nb, "error")
        assert [t for _i, t in frames] == ["Before error"]
        (err,) = _errors(nb, "error")
        assert err[1]["ename"] == "SystemError"
        assert "r(199)" in err[1]["evalue"] + "".join(err[1]["traceback"])
        export = _where(nb, "error", _skip("export", [3], "switch-cell"))
        failed = _where(nb, "error", _failed("switch-cell"))
        assert export and failed
        assert frames[0][0] < err[0] < min(export + failed)
        assert "graph combine on" not in _text(nb, "error")
        assert not os.path.exists(os.path.join(_work(runs), "err.png"))

    def test_a_plain_cell_shows_its_graphs_after_the_error(self, runs):
        nb = _nb(runs, "notebook_e2e_plain")
        (err,) = _errors(nb, "plain-error")
        frames = _frames(nb, "plain-error")
        assert [t for _i, t in frames] == ["Plain before error"]
        assert err[0] < frames[0][0]


class TestTheDisplayModes:

    def test_text_shows_the_line_only(self, runs):
        nb = _nb(runs)
        assert _frames(nb, "text") == []
        shown = [o for o in _outs(nb, "text")
                 if o.get("output_type") == "display_data"]
        want = _textmode("Text one", None)
        assert len(shown) == 1
        assert _joined(shown[0]["data"]["text/plain"]) == want
        h = _joined(shown[0]["data"]["text/html"])
        assert h.startswith("<div") and h.endswith("</div>")
        assert html.escape(want, quote=True) in h

    def test_browser_shows_nothing_and_opens_nothing(self, runs):
        nb = _nb(runs)
        assert _frames(nb, "browser") == []
        assert [o for o in _outs(nb, "browser")
                if o.get("output_type") == "display_data"] == []
        assert 'dash graph "' not in _text(nb, "browser")
        assert _SAVED in _text(nb, "browser")
        assert NK.opened_pages(_work(runs)) == []

    def test_a_bad_value_is_refused_before_anything(self, runs):
        nb = _nb(runs, "notebook_e2e_plain")
        t = _text(nb, "bad-display")
        assert _BAD_DISPLAY("nonsense") in t and "bad rc=198" in t
        assert _frames(nb, "bad-display") == []
        assert _SAVED not in t


class TestTheSavedLines:

    def test_only_named_files_get_a_saved_to_line(self, runs):
        nb = _nb(runs)
        draw = _text(nb, "draw")
        assert _SAVED not in draw and _PREVIEW not in draw
        rule = _text(nb, "rule")
        said = [os.path.realpath(ln[len(_SAVED):].strip())
                for ln in rule.splitlines() if ln.startswith(_SAVED)]
        assert said == [os.path.realpath(os.path.join(_work(runs), n))
                        for n in ("rule_build.html", "rule_build2.html")]
        assert _PREVIEW not in rule

    def test_the_plain_text_names_the_saved_page_only_when_there_is_one(
            self, runs):
        nb = _nb(runs)
        assert _plain_of(nb, "draw") == _plain("Switch one", None)
        assert _plain_of(nb, "rule", 1) == _plain(
            "Rule build", os.path.join(_work(runs), "rule_build.html"))


class TestAnyKernel:

    def test_a_dash_command_shows_inline_without_the_magics(self, runs):
        nb = _nb(runs, "notebook_e2e_plain")
        frames = _frames(nb, "plain-dash")
        assert [t for _i, t in frames] == ["Plain one"]
        end = _where(nb, "plain-dash", "plain-end")
        assert end and end[0] < frames[0][0]

    def test_dash_notebook_says_ready(self, runs):
        t = _text(_nb(runs, "notebook_e2e_plain"), "ready")
        assert _READY in t and N1 not in t

    def test_status_while_off(self, runs):
        t = _text(_nb(runs, "notebook_e2e_plain"), "status-off")
        assert t == _STATUS_OFF + "\n" + _EMBED_LINE + "\n"

    def test_the_first_dash_cell_prints_N2_once(self, runs):
        nb = _nb(runs, "notebook_e2e_plain")
        assert _text(nb, "cell").count(N2) == 1
        assert _all_text(nb).count(N2) == 1
        assert N1 not in _all_text(nb)
        assert _titles(nb, "cell") == ["Cell one"]

    def test_a_dollar_is_stata_s_not_python_s(self, runs):
        nb = _nb(runs, "notebook_e2e_plain")
        assert _titles(nb, "dollar-line") == ["Dollar one"]

    def test_dash_serve_is_refused_in_a_kernel(self, runs):
        t = _text(_nb(runs, "notebook_e2e_plain"), "serve")
        assert _SERVE in t and "serve rc=199" in t
        assert NK.opened_pages(_work(runs, "notebook_e2e_plain")) == []


class TestThePreference:

    def test_the_preference_turns_the_switch_on_in_a_new_kernel(
            self, request, runs):
        first = request.config._dash_nb_e2e_pref1
        assert first is not None and \
            first.splitlines()[0] == _STARTUP_MARKER
        nb = _nb(runs, "notebook_e2e_pref2")
        # The notice comes with the kernel's first switched cell: the
        # setup cell is a %%stata cell, so it is that one.
        assert _all_text(nb).count(N1) == 1
        assert _text(nb, "setup").count(N1) == 1
        assert _titles(nb, "pref-first") == ["Pref one"]
        assert _titles(nb, "pref-second") == ["Pref two"]
        assert _svgs(nb, "pref-first") == _svgs(nb, "pref-second") == []

    def test_nonotebook_removes_it(self, runs):
        work = _work(runs, "notebook_e2e_pref2")
        assert "dash_setup: removed " in _text(_nb(runs, "notebook_e2e_pref2"),
                                               "prefunset")
        assert not os.path.exists(os.path.join(work, _STARTUP))

    def test_the_users_ipython_is_untouched(self, request, runs):
        since = request.config._dash_nb_e2e_start
        home = os.path.expanduser("~")
        for folder in (os.path.join(home, ".ipython"),
                       os.path.join(home, "Library", "Jupyter")):
            assert _newer_than(folder, since) == [], folder


class TestTheNamespace:

    def test_no_dash_names_are_left(self, runs):
        assert _text(_nb(runs), "ns") == "[]\nTrue\n"


class TestNoBrowser:

    def test_no_page_was_opened(self, runs):
        for stem in STEMS:
            assert NK.opened_pages(_work(runs, stem)) == [], stem


class TestTheMachine:

    def test_no_graph_window_note_in_a_kernel(self, runs):
        for stem in STEMS:
            assert _GRAPH_WINDOW not in _all_text(_nb(runs, stem)), stem

    def test_stata_s_python_setting_is_unchanged(self, request, runs):
        assert _pyexec_lines() == request.config._dash_nb_e2e_pyexec
