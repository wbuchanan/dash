"""WP-51 NB-10: the help's Jupyter notebooks section, dash_setup's notebook
options and README's notebook section, each claim held to the code that
makes it true.

dash.sthlp's ``{marker notebooks}`` section (index PD-51.12) documents the
notebook magics of dash_magic.py (NB-1, NB-2, NB-5, NB-6), the inline frame
and its lines of dash_render.py and dash.ado (NB-3, NB-4), ``dash notebook``
and dash_setup's notebook options and kernel install (NB-7, NB-8, NB-9).
Every message the help quotes is compared with what the code prints: the
constants and pure functions of dash_magic.py (standard library at module
level, PD-51.4), dash_render.py's ``_dash_nb_lines`` and
``_dash_nb_frame_html``, dash_setup_lib.py's startup file, and the display
lines of dash.ado and dash_setup.ado read from the files.  Each class loops
over a table of rows (section 51-08 D-51-08.c).
"""
import os
import re
import sys
import types

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _ROOT)

import dash_magic as dm  # noqa: E402
import dash_render as dr  # noqa: E402
import dash_setup_lib as dsl  # noqa: E402


def _read(*parts):
    with open(os.path.join(_ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def _help():
    return _read("dash.sthlp")


def _trial_facts():
    """The rows of the notebook trial's record the help quotes, by their
    id (test/fixtures/notebook_trial_facts.txt)."""
    rows = [ln for ln in _read("test", "fixtures",
                               "notebook_trial_facts.txt").splitlines()
            if ln.startswith("| ")]
    return {ln.split("|")[1].strip(): ln for ln in rows}


def _setup_help():
    return _read("dash_setup.sthlp")


def _between(text, start, end):
    i = text.index(start)
    j = text.index(end, i + len(start))
    return text[i:j]


def _text(smcl):
    """SMCL reduced to the words a reader sees: text directives unwrapped,
    every other directive dropped, escapes undone, whitespace folded."""
    t = smcl.replace("{c -(}", "\x01").replace("{c )-}", "\x02") \
        .replace("{c S|}", "$")
    prev = None
    while prev != t:
        prev = t
        t = re.sub(r"\{(?:cmd|it|opt|bf|ul|res|txt|cmdab):([^{}]*)\}",
                   r"\1", t)
        t = re.sub(r"\{p2col:([^{}]*)\}", r"\1 ", t)
        t = re.sub(r"\{helpb? [^:{}]*:([^{}]*)\}", r"\1", t)
        t = re.sub(r"\{helpb? ([^:{}]*)\}", r"\1", t)
    t = re.sub(r"\{[^{}]*\}", " ", t)
    t = t.replace("\x01", "{").replace("\x02", "}")
    return " ".join(t.split())


def _norm(s):
    return " ".join(str(s).split())


def _section():
    return _between(_help(), "{marker notebooks}", "{marker tempfiles}")


#: The section's 18 parts in order (TR-51-08.1), each with one key
#: fragment the part must hold (P5-1).
PARTS = (
    ("What it is.", "remote kernels are expected to work"),
    ("Loading.", "to the end of Python's path"),
    ("The magics.", "reach Stata as typed, with no Python substitution"),
    ("What is rewritten.", "draws its twoway graphs with dash wherever it "
                           "later runs"),
    ("What is not rewritten.", "stata.run() called from Python is not "
                               "rewritten"),
    ("Skipped commands and the way back.", "the notes name only the "
                                           "skipped lines that ran"),
    ("The notices.", "The skip notes print in every cell that has a skip."),
    ("When graphs show.", "the cell's last unnamed graph, then every dash "
                          "build page, in order"),
    ("The frame, its line and trust.", "A notebook you did not run "
                                       "yourself shows its graphs once you "
                                       "trust it."),
    ("Display modes.", "before anything is drawn or saved"),
    ("What dash prints in a notebook.", "no temporary-preview line prints"),
    ("Python names.", "the notebook's own names are left alone"),
    ("Size and data.", "clear outputs before sharing"),
    ("JupyterLab 4.0 to 4.4.", "Windowing mode to contentVisibility"),
    ("dash serve.", "does not run in a notebook"),
    ("dash_setup in a notebook.", "installs into the notebook's own Python"),
    ("Limits.", "No flag prints the rewritten cell."),
    ("Where it was tested.", "tested on macOS with Stata, end to end, and "
                             "on Linux for the parts that need no Stata"),
)


def _part(title):
    sec = _section()
    titles = [t for t, _ in PARTS]
    k = titles.index(title)
    start = "{ul:%s}" % title
    i = sec.index(start)
    end = ("{ul:%s}" % titles[k + 1]) if k + 1 < len(titles) else None
    j = sec.index(end, i) if end else len(sec)
    return _text(sec[i:j])


class TestSectionAndLinks:
    """The section exists once, before Temporary files, after the iframe
    passage it builds on, and is linked from the Description, the Jump To
    list and dash_setup's help."""

    def test_marker_and_links(self):
        h = _help()
        desc = _between(h, "{marker description}", "{marker install}")
        sh = _setup_help()
        rows = (
            ("one marker", h.count("{marker notebooks}") == 1),
            ("titled", "{marker notebooks}{...}\n{title:Jupyter notebooks}"
             in h),
            ("after the iframe passage",
             h.index("{marker iframe}") < h.index("{marker notebooks}")),
            ("before Temporary files",
             h.index("{marker notebooks}") < h.index("{marker tempfiles}")),
            ("Description links it",
             "{help dash##notebooks:Jupyter notebooks}" in desc),
            ("the Description sentence",
             "In a Jupyter notebook, dash draws twoway's graphs in the cell; "
             "see Jupyter notebooks." in _text(desc)),
            ("Jump To names it",
             '{viewerjumpto "Jupyter notebooks" "dash##notebooks"}' in h),
            ("dash_setup's help links it",
             "{help dash##notebooks:Jupyter notebooks}" in sh),
            ("the link to dash_setup's options lands",
             "{help dash_setup##notebook:" in _section()
             and "{marker notebook}" in sh),
        )
        bad = [name for name, ok in rows if not ok]
        assert not bad, bad


class TestLoading:
    """Each way of loading the help shows is one the code implements."""

    def test_lines(self):
        sec = _text(_section())
        ado = _read("dash.ado")
        prog = _between(ado, "program define _dash_notebook\n", "\nend\n")
        setup_ado = _read("dash_setup.ado")
        sh = _text(_setup_help())
        start = dsl.startup_text("/M/dash_magic.py", False, "/S/x.py")
        rows = (
            ("%stata dash notebook", "syntax [, ON]" in prog),
            ("%stata dash notebook, on",
             "set_switch(True)" in prog),
            ("dash_setup, notebook",
             '== "notebook" {' in setup_ado),
            ("dash_setup, notebook(on)",
             '== "notebook(on)" {' in setup_ado),
            ("dash_setup, nonotebook",
             '== "nonotebook" {' in setup_ado),
            ("%load_ext dash_magic",
             callable(dm.load_ipython_extension)),
            ("%reload_ext dash_magic",
             callable(dm.unload_ipython_extension)),
            (dsl.STARTUP_NAME, dsl.STARTUP_NAME == "60-dash-notebook.py"),
            ("in profile_default/startup under the folder IPYTHONDIR names, "
             "else under ~/.ipython",
             dsl.startup_dir({"IPYTHONDIR": "/i"})
             == os.path.join("/i", "profile_default", "startup")
             and dsl.startup_dir({}) == os.path.join(
                 os.path.expanduser("~/.ipython"), "profile_default",
                 "startup")),
            ("to the end of Python's path, sys.path, when it is not there "
             "yet", "else sys.path.append(_dash_nbd)" in prog),
            ("Run again, it reuses the magics it loaded, and the switch "
             "stays as it was", "_dash_nbo if _dash_nbr else" in prog),
            ("It does nothing in a Python older than 3.11 or where no "
             "IPython shell runs",
             "if sys.version_info < (3, 11):\n        return" in start
             and "if ip is None:\n        return" in start),
            ("The file runs in every IPython that uses that folder, "
             "terminals included", "get_ipython()" in start),
        )
        bad = [frag for frag, ok in rows if frag not in sec or not ok]
        assert not bad, bad
        # dash_setup's help shows the three options and the file's guards.
        for frag in ("dash_setup, notebook", "dash_setup, notebook(on)",
                     "dash_setup, nonotebook", dsl.STARTUP_NAME,
                     "It does nothing in a Python older than 3.11 or where "
                     "no IPython shell runs",
                     "they check no dependency and install nothing"):
            assert frag in sh, frag
        # The notebook options install nothing: they exit before any pip.
        nb = _between(setup_ado, 'if "`_ds_nb\'" != "" {', "exit `nb_rc'")
        assert "stata_pip" not in nb and "_dash_setup_lib" in nb


class TestGrammar:
    """The magic's words are the ones dash_magic.py reads, and it has no
    flag of its own but -nodash (no -show, P4-24)."""

    def test_words(self):
        sec = _text(_section())
        src = _read("dash_magic.py")
        body = _between(src, "def _dash(shell, line, cell, local_ns):",
                        "\ndef _run(")
        rows = (
            ("%dash on", 'word in ("on", "off")' in body),
            ("%dash off", 'set_switch(word == "on")' in body),
            ("%dash status", 'word in ("", "status")' in body),
            ("%dash alone is the same", 'word in ("", "status")' in body),
            ("%%dash [options] this one cell", "cell=None" in src),
            ("%%stata -nodash", dm._NODASH.pattern.find("-nodash") >= 0),
            ("the words on, off and status are the switch",
             'word in ("on", "off")' in body),
        )
        bad = [frag for frag, ok in rows if frag not in sec or not ok]
        assert not bad, bad
        assert "-show" not in src and "-show" not in sec
        # No Python substitution after %dash: the magic expands only in the
        # switch modes.
        assert "@no_var_expand" in src
        assert '_run(shell, "line", None, line, local_ns)' in body
        assert '_run(shell, "cell", line, cell, local_ns)' in body


def _table():
    """[(words typed, result)] for each row of the rewrite table."""
    part = _between(_section(), "{ul:What is rewritten.}",
                    "{ul:What is not rewritten.}")
    out = []
    for ln in _between(part, "{p2line}", "{p2colreset}").splitlines():
        if not ln.startswith("{p2col:"):
            continue
        depth, k = 0, 0
        for k, ch in enumerate(ln):
            depth += {"{": 1, "}": -1}.get(ch, 0)
            if depth == 0:
                break
        c1, c2 = ln[len("{p2col:"):k], ln[k + 1:]
        out.append((re.findall(r"\{cmd:([^}]*)\}", c1), _text(c2)))
    return out


class TestRewriteTable:
    """The help's table is dash_magic's: each row's spellings are the
    module's set, and rewriting one gives the row's result."""

    def test_rows(self):
        rows = _table()
        graph = sorted(dm._GRAPH_WORDS)
        want = [
            (sorted(dm._TWOWAY_WORDS), "dash"),
            (graph + sorted(dm._GRAPH_TWOWAY_WORDS), "dash"),
            (sorted(dm._SHORTCUT_WORDS), "the same, with dash in front"),
            (graph + sorted(dm._EXPORT_WORDS), "skipped"),
            (graph + sorted(dm._COMBINE_WORDS), "skipped"),
            (graph + sorted(dm._SAVE_WORDS), "skipped"),
            (graph + sorted(dm._DISPLAY_WORDS), "skipped"),
        ]
        got = [(sorted(w[:2]) + sorted(w[2:]) if w[0] in ("graph", "gr")
                else sorted(w), how) for w, how in rows]
        assert got == want
        for words, how in rows:
            if words[0] in ("graph", "gr"):
                typed = [g + " " + w for g in words[:2] for w in words[2:]]
            else:
                typed = words
            for t in typed:
                new = dm.rewrite_line(t + " mpg weight").text
                if how == "dash":
                    assert new == "dash mpg weight", t
                elif how == "skipped":
                    assert new.startswith("_dash_skip "), t
                else:
                    assert new == "dash " + t + " mpg weight", t

    def test_mixed_cells_and_subcommand_words(self):
        """Only twoway commands go to dash (P4-23); a twoway word alone or
        before one of dash's subcommand words is left (P4-14)."""
        typed = {w for words, _ in _table() for w in words}
        for cmd in ("graph bar mpg", "graph box mpg", "histogram mpg"):
            assert cmd.split()[1] not in typed or cmd.startswith("hist")
            assert dm.rewrite_line(cmd).text == cmd
        part = _part("What is rewritten.")
        listed = set(re.findall(
            r"\{cmd:(\w+)\}", _between(_section(), "dash's own subcommand "
                                       "words (", ")")))
        assert listed == set(dm._DASH_SUBCOMMANDS)
        for w in sorted(dm._DASH_SUBCOMMANDS):
            assert dm.rewrite_line("twoway " + w).text == "twoway " + w
        assert dm.rewrite_line("twoway").text == "twoway"
        assert "a twoway word alone" in part


def _ado_line(src, start):
    """The text of the first display line of *src* whose string begins
    with *start*."""
    m = re.search(r'display as (?:text|error) "(%s[^"]*)"' % re.escape(start),
                  src)
    assert m, start
    return m.group(1)


class TestMessages:
    """Each message the help quotes is the code's, byte for byte once SMCL
    is read as text."""

    def test_each_message(self):
        sec = _text(_section())
        E = dm.Event
        skip = [dm.skip_messages((E(4, k, "x"),), "switch-cell", False)[0]
                for k in ("skipped-export", "skipped-combine",
                          "skipped-save", "skipped-display")]
        rows = skip + [
            dm.skip_messages((E(1, "skipped-export", "x"),), "line",
                             False)[0],
            dm.skip_messages((E(4, "do-file", "do"),), "cell", False)[0],
            dm.skip_messages((E(4, "do-file", "do"), E(6, "do-file", "do")),
                             "cell", False)[0],
            dm.skip_messages((E(2, "program", "myplot skips"),), "cell",
                             False)[0],
            dm.skip_messages((E(3, "rewritten", "twoway"),), "switch-cell",
                             True)[-1],
            dm.N1, dm.N2, dm.OFF, dm.STATUS_OFF, dm.NO_PYSTATA,
            dm.IPY_OLD.format(version="7.34.0"),
            dm.BAD_DISPLAY.format(value="pages"),
        ] + [dm.DISPLAY[k] for k in ("", "text", "browser")]
        for name in ("switch-line", "cell", "line"):
            rows.append(dm.WAY[name])
        for title, saved in (("Mileage and weight", ""), ("", "cars.html")):
            lines = dr._dash_nb_lines(title, saved)
            rows += [lines["covered"], lines["plain"], lines["text"]]
        missing = [r for r in rows if _norm(r) not in sec]
        assert not missing, missing

    def test_the_ado_lines(self):
        sec = _text(_section())
        ado = _read("dash.ado")
        prog = _between(ado, "program define _dash_notebook\n", "\nend\n")
        rows = [
            _ado_line(prog, "dash: %dash and %%dash are ready"),
            _ado_line(prog, "dash notebook: no Jupyter kernel"),
            _ado_line(ado, "dash serve: it does not run"),
        ]
        # The two lines dash.ado builds with _dash_say.
        say = re.search(r'_dash_say\("err", "(dash notebook needs IPython '
                        r'8 or later; this kernel has )", st_local\('
                        r'"_nb_iv"\), "\."\)', prog)
        assert say
        rows.append(say.group(1) + "7.34.0.")
        chk = _between(ado, "program define _dash_nbdisplay_check",
                       "\nend\n")
        say = re.search(r'_dash_say\("err", "(dash: global dash_nbdisplay '
                        r'must be empty, text or browser, not )" \+ char'
                        r'\(34\), st_local\("_nb_d"\), char\(34\) \+ "\."\)',
                        chk)
        assert say
        rows.append(say.group(1) + '"pages".')
        missing = [r for r in rows if _norm(r) not in sec]
        assert not missing, missing

    def test_the_setup_lines(self):
        """dash_setup's lines (51-06) and the startup file's, in both
        helps."""
        sec = _text(_section())
        sh = _text(_setup_help())
        lib = _read("dash_setup_lib.py")
        setup_ado = _read("dash_setup.ado")
        kernel = re.search(r'print\("(dash_setup: installing into this '
                           r'notebook\'s Python, )%s\."', lib)
        assert kernel
        kline = kernel.group(1) + "python."
        venv = _ado_line(setup_ado, "dash_setup: venv() makes a Python")
        for r in (kline, venv):
            assert r in sec and r in sh, r
        nb = _between(lib, "def stata_notebook():", "sfi.Macro.setLocal("
                      '"nb_rc", rc)')
        fmts = re.findall(r'print\("(dash_setup: [^"]*)"', nb)
        assert len(fmts) == 6, fmts
        for f in fmts:
            if f.startswith("dash_setup: could not write"):
                continue
            text = f.replace("%%", "%").replace("(%s)", "(file)") \
                .replace("%s", "file")
            assert _norm(text) in sh, text
        start = dsl.startup_text("/M/dash_magic.py", False, "/S/x.py")
        ipy = re.search(r'print\("(dash: dash notebook needs IPython 8 or '
                        r'later; this kernel has )"', start)
        assert ipy and ipy.group(1) + "7.34.0." in sec
        gone = re.search(r'print\("(dash: 60-dash-notebook\.py names )" \+ '
                         r'path \+ "(, which is gone; [^"]*)" \+ me \+ '
                         r'"(\.)"\)', start)
        assert gone
        assert gone.group(1) + "file" + gone.group(2) + "startup file" \
            + gone.group(3) in sec
        fail = re.search(r'print\("(dash: )" \+ me \+ "( could not load '
                         r'[^"]*\()" \+ type\(e\)\.__name__ \+ "(\)[^"]*)"\)',
                         start)
        assert fail
        assert fail.group(1) + "startup file" + fail.group(2) + "error" \
            + fail.group(3) in sec


class TestFrameClaims:
    """The frame's sandbox and the three display modes are the code's."""

    def test_sandbox_and_modes(self, monkeypatch):
        sec = _text(_section())
        page = dr._dash_nb_frame_html("<p>x</p>", 640, 480, "", "line")
        tokens = set(re.search(r'sandbox="([^"]*)"', page).group(1).split())
        assert tokens == {"allow-scripts", "allow-downloads", "allow-popups"}
        words = {"allow-scripts": "may run scripts",
                 "allow-downloads": "download files",
                 "allow-popups": "open pop-ups, and nothing else"}
        for t in sorted(tokens):
            assert words[t] in sec, t
        assert 'title="dash graph"' in page and "titled from the graph's " \
            "title" in sec
        assert "overflow-x:auto" in page and "scrolls sideways" in sec
        chk = _between(_read("dash.ado"),
                       "program define _dash_nbdisplay_check", "\nend\n")
        assert 'anyof(("", "text", "browser")' in chk
        assert set(dm.DISPLAY) == {"", "text", "browser"}
        for frag in ("Empty, the default, it shows the frame",
                     "global dash_nbdisplay text shows one line of text",
                     "global dash_nbdisplay browser opens a browser window"):
            assert frag in sec, frag
        # Flipped: the help said the toolbar "is always shown in notebook
        # frames" (A-3 (b)), with autohide off in a kernel; shown always it
        # covered the title in the page's top-right corner (G3 recheck,
        # 20nov2026; index Q-12).  The page's one toolbar hides until the
        # pointer is over it everywhere: _dash_one_toolbar is the only
        # place dash sets autohide.  test_notebook_display and
        # test_notebook_frame_chrome render a kernel's page and read it.
        src = _read("dash_render.py")
        one = _between(src, "def _dash_one_toolbar(", "\ndef ")
        assert "tb.autohide = True" in one
        assert len(re.findall(r"\.autohide\s*=", src)) == 1
        assert "its toolbar shows when the pointer is over the frame, " \
            "as in a browser" in sec


class TestBehaviourClaims:
    """Each behaviour the help states, beside the code that does it."""

    def test_rows(self, monkeypatch):
        sec = _text(_section())
        ado = _read("dash.ado")
        src = _read("dash_magic.py")
        start = dsl.startup_text("/M/dash_magic.py", False, "/S/x.py")
        nbc = _read("test", "test_notebook.cscript")
        nb_prog = _between(ado, "program define _dash_notebook\n", "\nend\n")
        result = _between(ado, "WP-51 NB-4 (P4-12)", "return local filename")
        monkeypatch.setattr(dm.SESSION, "switch", True)
        quoted = dm._dash_cleanup(['s = """\n', "%stata scatter y x\n",
                                   '"""\n'])
        rows = (
            ("only for a page that saving() or dash build named, and no "
             "temporary-preview line prints",
             "if !(`_nb_in' & \"`_dash_preview'\" == \"1\") {" in ado
             and "if \"`_dash_preview'\" == \"1\" & !`_nb_in' {" in ado),
            ("is not printed in a notebook, which has no Graph window",
             'if "`_nb_k\'" != "1" {' in result
             and "Graph window" in result),
            # A-1: dash's names stay in Stata's own dicts; measured by
            # test_notebook.cscript Q5104-10 (dash) and Q5106-9 (dash_setup).
            ("a variable of yours named os, sys or _dash_M keeps its value",
             "Q5104-10 PASS" in nbc and 'python: _dash_M = "u-M"' in nbc
             and "__stata_dash_ado__" in nbc),
            ("__stata_dash_setup_ado__ for dash_setup",
             "Q5106-9" in nbc and "__stata_dash_setup_ado__" in nbc),
            ("then Stata's error, then the notes",
             "_dash_magic_pending" in src
             and 'ip.events.register("post_execute", after)' in src),
            ("the notes name only the skipped lines that ran",
             "dash__nbskip" in src
             and "global dash__nbskip" in _read("_dash_skip.ado")
             and dm._ran_events((dm.Event(3, "skipped-save", "s"),
                                 dm.Event(5, "skipped-save", "s")), {3})
             == (dm.Event(3, "skipped-save", "s"),)),
            ("that fails leaves later cells' graphs showing",
             "config.set_graph_show(before)" in src),
            ("It needs IPython 8 or later",
             "IPython.version_info[0] < 8" in src and "(8,)" in nb_prog
             and "< (8,)" in start),
            ("and blank lines above it count too",
             dm._lines_above("\n \n%%stata\nscatter y x") == 2),
            ("even inside a Python triple-quoted string",
             quoted[1] == "%dash --switch scatter y x\n"),
            ("twoway is echoed as dash, and a skipped command after "
             "_dash_skip and its line number",
             dm.rewrite_line("twoway scatter y x").text == "dash scatter y x"
             and dm.rewrite_cell("sysuse auto\ngraph export a.png",
                                 first_line=2).text
             == "sysuse auto\n_dash_skip 3 graph export a.png"),
            ("lines 3 and 7", dm._lines_phrase([7, 3]) == "lines 3 and 7"),
            ('"lines 3, 7 and 9"', dm._lines_phrase([9, 3, 7])
             == "lines 3, 7 and 9"),
            ("a command dash refuses stops the cell",
             "raise\n    finally:" in src),
            ("a dash command typed in any %%stata cell of a notebook kernel "
             "shows its graph in the cell",
             "_dash_notebook_wanted, kernel(`_nb_k')" in ado),
            ("one wider than the column scrolls sideways",
             "overflow-x:auto" in dr._dash_nb_frame_html("", 1, 1, "", "")),
            # F-3 (20nov2026): _dash_nb_measure gives a bs page its least
            # width (test_notebook_display, test_notebook_frame_chrome).
            ("A layout(bs) page's frame is at least 992 pixels wide, the "
             "width its columns are laid out for, so a narrower column "
             "scrolls sideways",
             dr._DASH_BS_LG_FROM_PX == 992 and '<div style="min-width:992px">'
             in dr._dash_nb_frame_html("", None, 1, "", "", per_width=0.5,
                                       min_width=dr._DASH_BS_LG_FROM_PX)),
            # Q-13 (20nov2026): -nodash leaves a program defined in a dash
            # cell drawing with dash (P4-9); its body was rewritten when it
            # was defined.  test_notebook_e2e's
            # test_the_program_draws_with_dash_wherever_it_runs runs it.
            ("a program defined in a dash cell still draws with dash here, "
             "so define it in a -nodash cell to have Stata draw it",
             dm.rewrite_cell("program p\nscatter y x\nend").text
             == "program p\ndash scatter y x\nend"),
        )
        bad = [frag for frag, ok in rows if frag not in sec or not ok]
        assert not bad, bad

    def test_the_missing_magics_file_is_documented(self):
        """F-1 (20nov2026): dash notebook and dash_setup's notebook options
        stop with r(601) when dash_magic.py is not on the ado-path; each
        help file gives the message."""
        rows = (("dash.ado", "dash.sthlp", "dash notebook",
                 "If dash_magic.py is not on the ado-path, dash notebook "
                 "stops with r(601):"),
                ("dash_setup.ado", "dash_setup.sthlp", "dash_setup",
                 "If dash_magic.py is not on the ado-path, notebook and "
                 "notebook(on) stop with r(601):"))
        for ado, sthlp, who, lead in rows:
            msg = ("%s: dash_magic.py was not found on the ado-path; "
                   "reinstall dash." % who)
            src = _read(ado)
            at = src.index('display as error "%s"' % msg)
            assert "exit 601" in src[at:at + 200], ado
            # {opt x} (no colon) is dash_setup.sthlp's form for options.
            text = _text(re.sub(r"\{opt ([^{}]*)\}", r"\1", _read(sthlp)))
            assert lead + " " + msg in text, sthlp

    def test_the_size_is_the_measured_one(self):
        """Size and data: about 1.1 times the page, 1.7 MB for a scatter of
        74 points (trial-run.md M6, which measured 1,723,757 bytes a
        frame for a 1,537,490-byte page)."""
        m6 = _trial_facts()["M6"]
        assert "adds 1,723,757 bytes" in m6 and "about 1.12 times" in m6
        assert round(1723757 / 1e6, 1) == 1.7
        assert "about 1.1 times the page's own size: 1.7 MB for a scatter " \
            "of 74 points" in _part("Size and data.")


class TestFrontEnds:
    """P4-7, Q-1, Q-2, P5-3: what was tested and what is expected to
    work, as trial-run.md records the maintainer's checks."""

    def test_named(self):
        part = _part("What it is.")
        m13, m14 = _trial_facts()["M13"], _trial_facts()["M14"]
        assert "Not checked" in m13 and "(not checked)" in m14
        for frag in ("JupyterLab 4 and Notebook 7, both tested",
                     "VS Code is expected to work (not checked)",
                     "nbconvert tested; Quarto expected to work (not "
                     "checked)",
                     "dash was tested with local kernels; remote kernels "
                     "are expected to work"):
            assert frag in part, frag
        sec = _text(_section())
        assert not re.search(r"VS Code[^.]*\btested\b", sec)
        assert not re.search(r"Quarto[^.;]*\btested\b", sec)


class TestBanned:
    """The section names no Stata edition, no browser but Chrome, and says
    nothing about letter case (Q-3, Q-4)."""

    def test_none(self):
        for text in (_text(_section()), _text(_setup_help().split(
                "{marker notebook}")[1].split("{marker dependencies}")[0])):
            assert not re.search(r"\b(?:MP|SE|BE|StataMP|StataSE|StataBE)\b",
                                 text)
            assert not re.search(r"Firefox|Safari|Edge\b|Opera", text)
            assert not re.search(r"lower case|lower-case|capital|upper case",
                                 text, re.I)


class TestEveryPart:
    """P5-1 (AC-51-08.4): the 18 parts of TR-51-08.1, in order, each with
    its key sentence."""

    def test_parts(self):
        sec = _section()
        at = [sec.index("{ul:%s}" % t) for t, _ in PARTS]
        assert at == sorted(at)
        missing = [(t, frag) for t, frag in PARTS if frag not in _part(t)]
        assert not missing, missing


class TestReadmeAndChangelog:
    """P5-1: README's notebook section and CHANGELOG's WP-51 heading,
    credit and one line per NB item."""

    def test_readme_section(self):
        readme = _read("README.md")
        sec = readme.split("## In a Jupyter notebook\n", 1)
        assert len(sec) == 2
        body = sec[1].split("\n## ", 1)[0]
        assert "```stata\n%stata dash notebook, on\n```" in body
        assert re.search(r"```stata\n%%stata\n(?:[^`]*\n)?twoway scatter "
                         r"[^`]*```", body)
        assert "Jupyter notebooks section of `help dash`" in _norm(body)
        assert "(https://wbuchanan.github.io/dash/guide/)" in body
        assert readme.index("## Example\n") < readme.index(
            "## In a Jupyter notebook\n") < readme.index("## Gallery\n")

    @pytest.mark.parametrize("n", range(1, 11))
    def test_changelog_heading_credit_and_lines(self, n):
        log = _read("CHANGELOG.md")
        part = log.split("## 0.1.0", 1)[1]
        wp51 = _between(part, "### New in WP-51\n", "\n### ")
        lead = wp51.split("\n")[2]
        assert lead.startswith("Twoway graphs in Jupyter notebooks")
        assert "Phil Schumm" in lead
        ends = [ln for ln in wp51.splitlines()
                if ln.endswith("(WP-51, NB-%d)" % n)]
        assert len(ends) == 1, ends
