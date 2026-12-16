#!/usr/bin/env python3
"""Write the end-to-end notebooks of the notebook tier (WP-51 TL-2).

test/test_notebook_e2e.py and test/test_notebook_browser.py run four
notebooks on a real kernel, with pystata, Stata and dash, and check what a
user sees.  This script holds their cells as data and writes them, with
empty outputs, into test/fixtures/:

* ``notebook_e2e.ipynb``: the switch (``dash notebook, on``), the display
  rule, the skips, the way back, a failed cell, the display modes, the
  namespace; its executed copy is also the page Chrome opens;
* ``notebook_e2e_plain.ipynb``: a kernel with no switch: a dash command
  without the magics, ``dash notebook``, ``%%dash`` and ``%dash``;
* ``notebook_e2e_pref1.ipynb`` and ``notebook_e2e_pref2.ipynb``: the
  notebook preference, two kernels sharing one IPYTHONDIR.

No fixture holds a machine path.  The cells name three placeholders, which
the tests replace before running: ``@@REPO@@`` (the checkout under test),
``@@WORK@@`` (the run's folder) and ``@@STATA_UTILITIES@@`` (pystata's
folder).  The first cell starts pystata with the one Stata library the
installation holds.  Each cell's metadata names its tag (``dash_e2e``),
which the tests find it by; a cell that stops with an error on purpose
is also tagged ``raises-exception`` (``RAISES``), so a front-end's Run All
goes on past it.

Run with no argument it writes the four files (the form ``make truth``
runs); ``--check`` compares them with the files on disk and exits 1,
naming the first that differs.  Standard library only.
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURES = os.path.join(REPO, "test", "fixtures")
GENERATOR = "scripts/make_notebook_e2e.py"
PLACEHOLDERS = ["@@REPO@@", "@@WORK@@", "@@STATA_UTILITIES@@"]

#: S1: pystata, started on the Stata library the installation holds.
S1 = ("python", "start", [
    "import glob, os, re, sys",
    'sys.path.insert(0, "@@STATA_UTILITIES@@")',
    "from pystata import config",
    "_lib = sorted(glob.glob(os.path.join(os.path.dirname("
    '"@@STATA_UTILITIES@@"), "Stata*.app", "Contents", "MacOS", '
    '"libstata-*.dylib")))[0]',
    'config.init(re.search(r"libstata-(\\w+)\\.dylib$", _lib).group(1), '
    "splash=False)",
])

#: S2: no browser, this checkout's dash, the run's folder, the data.
S2 = ("code", "setup", [
    "%%stata",
    "global dash_nobrowser 1",
    'adopath ++ "@@REPO@@"',
    'cd "@@WORK@@"',
    "sysuse auto, clear",
])

E2E = [S1, S2,
       ("code", "on", ["%stata dash notebook, on"]),
       ("code", "status", ["%dash status"]),
       ("code", "draw", [
           "%%stata",
           'scatter mpg weight, title("Switch one")',
           'display "draw-end"']),
       ("code", "rule", [
           "%%stata",
           'display "rule-start"',
           "forvalues i = 1/3 {",
           '    scatter mpg weight, title("Loop `i\'")',
           "}",
           'scatter price weight, name(g1) title("Named one")',
           'twoway scatter mpg price, name(g2) title("Named two")',
           'dash build, saving("@@WORK@@/rule_build.html") replace '
           'title("Rule build")',
           'dash build, saving("@@WORK@@/rule_build2.html") replace '
           'title("Rule build two")']),
       ("code", "bs", [
           "%%stata",
           'dash build, layout(bs) saving("@@WORK@@/bs_build.html") replace '
           'title("BS build")',
           'display "bs-end"']),
       ("code", "quiet", [
           "%%stata",
           'quietly scatter mpg weight, title("Quiet one")',
           'display "quiet-end"']),
       ("code", "qui", [
           "%%stata -qui",
           'scatter mpg weight, title("Qui one")',
           'display "qui-end"']),
       ("code", "skips", [
           "%%stata",
           'scatter mpg weight, title("Skip one")',
           'graph export "@@WORK@@/skip.png", replace',
           "graph combine g1 g2",
           'graph save g1 "@@WORK@@/skip.gph", replace',
           "graph display g1",
           'graph export "@@WORK@@/skip2.png", replace']),
       ("code", "dofile", [
           "%%stata",
           'do "@@WORK@@/inner.do"',
           'display "dofile-end"']),
       ("code", "program", [
           "%%stata",
           "capture program drop e2ep",
           "program e2ep",
           '    scatter mpg weight, title("Program one")',
           '    graph export "@@WORK@@/prog.png", replace',
           "end",
           "e2ep"]),
       ("code", "program-nodash", [
           "%%stata -nodash",
           "e2ep",
           'display "prog-nodash-end"']),
       ("code", "lineskip", [
           '%stata graph export "@@WORK@@/line.png", replace']),
       ("code", "nodash", [
           "%%stata -nodash",
           'twoway scatter mpg weight, title("Stata one")',
           'graph export "@@WORK@@/nodash.png", replace']),
       ("code", "nogr", [
           "%%stata -nogr",
           'scatter mpg weight, title("Nogr one")',
           'display "nogr-end"']),
       ("code", "error", [
           "%%stata",
           'scatter mpg weight, title("Before error")',
           'graph export "@@WORK@@/err.png", replace',
           "nosuchcommand_e2e",
           'scatter price weight, title("After error")',
           "graph combine g1 g2"]),
       ("code", "text", [
           "%%stata",
           "global dash_nbdisplay text",
           'scatter mpg weight, title("Text one")',
           "global dash_nbdisplay"]),
       ("code", "browser", [
           "%%stata",
           "global dash_nbdisplay browser",
           'scatter mpg weight, title("Browser mode")',
           "global dash_nbdisplay"]),
       ("code", "notshared", [
           "%%stata",
           "global dash_nbdisplay notshared",
           'scatter mpg weight, title("Framed one")',
           "global dash_nbdisplay"]),
       ("code", "gbar", [
           "%%stata",
           'graph bar mpg, over(foreign) title("Mean mileage")']),
       ("code", "gpie", [
           "%%stata",
           'graph pie, over(rep78) title("Repair shares")']),
       ("code", "cqnorm", [
           "%%stata",
           'qnorm mpg, title("Normal quantiles")']),
       ("code", "cgladder", [
           "%%stata",
           'gladder mpg, title("Ladder of powers")']),
       ("code", "cmargins", [
           "%%stata",
           "quietly regress price i.foreign mpg",
           "quietly margins foreign",
           'marginsplot, title("Margins plot")']),
       ("code", "off", ["%dash off"]),
       ("code", "after-off", [
           "%%stata",
           'twoway scatter mpg weight, title("After off")',
           'display "after-off-end"']),
       ("python", "ns", [
           'print(sorted(n for n in get_ipython().user_ns '
           'if n.startswith("_dash")))',
           'print("_dash_render_export" in sys.modules)']),
       ]

PLAIN = [S1, S2,
         ("code", "plain-dash", [
             "%%stata",
             'dash scatter mpg weight, title("Plain one")',
             'display "plain-end"']),
         ("code", "plain-twoway", [
             "%%stata",
             'twoway scatter mpg weight, title("Plain Stata")',
             'display "pt-end"']),
         ("code", "ready", ["%stata dash notebook"]),
         ("code", "status-off", ["%dash status"]),
         ("code", "cell", [
             "%%dash",
             'scatter mpg weight, title("Cell one")',
             'graph export "@@WORK@@/cell.png", replace']),
         ("code", "line", [
             '%dash graph export "@@WORK@@/line2.png", replace']),
         ("code", "plain-error", [
             "%%stata",
             'dash scatter mpg weight, title("Plain before error")',
             "nosuchcommand_e2e"]),
         ("code", "serve", [
             "%%stata",
             "capture noisily dash serve",
             'display "serve rc=" _rc']),
         ("code", "bad-display", [
             "%%stata",
             "global dash_nbdisplay nonsense",
             'capture noisily dash scatter mpg weight, title("Bad mode")',
             'display "bad rc=" _rc',
             "global dash_nbdisplay"]),
         ("code", "nogr-error", [
             "%%dash -nogr",
             'scatter mpg weight, title("Nogr error")',
             "nosuchcommand_e2e"]),
         ("code", "after-nogr", [
             "%%dash",
             'scatter mpg weight, title("After nogr")',
             'display "after-nogr-end"']),
         ("python", "pyname", ['t51x = "python"']),
         ("code", "dollar", [
             "%%stata",
             'global t51x "Dollar one"',
             'display "dollar-end"']),
         ("code", "dollar-line", [
             '%dash scatter mpg weight, title("$t51x")']),
         ("code", "off-cell", [
             "%%stata",
             'twoway scatter mpg weight, title("Off cell")',
             'display "off-end"']),
         ]

PREF1 = [S1, S2,
         ("code", "prefset", [
             "%%stata",
             "dash_setup, notebook(on)",
             'display "pref1-end"']),
         ]

PREF2 = [S1, S2,
         ("code", "pref-first", [
             "%%stata",
             'scatter mpg weight, title("Pref one")',
             'display "pref-first-end"']),
         ("code", "pref-second", [
             "%%stata",
             'scatter mpg weight, title("Pref two")',
             'display "pref-second-end"']),
         ("code", "prefunset", [
             "%%stata",
             "dash_setup, nonotebook",
             'display "pref-unset-end"']),
         ]

#: {file name: cells}; each cell is (kind, tag, lines).
NOTEBOOKS = {
    "notebook_e2e.ipynb": E2E,
    "notebook_e2e_plain.ipynb": PLAIN,
    "notebook_e2e_pref1.ipynb": PREF1,
    "notebook_e2e_pref2.ipynb": PREF2,
}


#: The cells that stop with an error on purpose: tagged ``raises-exception``,
#: so JupyterLab's and Notebook 7's Run All go on past them as nbclient
#: does (the front-end check runs notebook_e2e.ipynb live, WP-51 TL-3).
RAISES = ("error", "plain-error", "nogr-error")


def _source(lines):
    """Jupyter's form: one string per line, each but the last ending in a
    newline."""
    return [line + "\n" for line in lines[:-1]] + lines[-1:]


def notebook(name, cells):
    """The nbformat 4.5 notebook *name* holds, as a dict."""
    stem = name[:-len(".ipynb")]
    out = []
    for k, (_kind, tag, lines) in enumerate(cells, 1):
        meta = {"dash_e2e": tag}
        if tag in RAISES:
            meta["tags"] = ["raises-exception"]
        out.append({"cell_type": "code", "execution_count": None,
                    "id": "%s-%02d" % (stem, k),
                    "metadata": meta, "outputs": [],
                    "source": _source(lines)})
    return {"cells": out,
            "metadata": {
                "dash_fixture": {"generator": GENERATOR,
                                 "placeholders": list(PLACEHOLDERS)},
                "kernelspec": {"display_name": "dash notebook tests",
                               "language": "python", "name": "dash-nb"},
                "language_info": {"name": "python"}},
            "nbformat": 4, "nbformat_minor": 5}


def text(name):
    """The file *name* as this script writes it."""
    return json.dumps(notebook(name, NOTEBOOKS[name]), indent=1,
                      sort_keys=True, ensure_ascii=False) + "\n"


def main(argv):
    check = argv[1:] == ["--check"]
    if argv[1:] and not check:
        print("usage: make_notebook_e2e.py [--check]", file=sys.stderr)
        return 2
    for name in NOTEBOOKS:
        path = os.path.join(FIXTURES, name)
        want = text(name)
        if check:
            try:
                with open(path, encoding="utf-8") as fh:
                    got = fh.read()
            except OSError:
                got = None
            if got != want:
                print("make_notebook_e2e.py: test/fixtures/%s differs from "
                      "its generator" % name)
                return 1
            continue
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(want)
        print("make_notebook_e2e.py: wrote test/fixtures/%s" % name)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
