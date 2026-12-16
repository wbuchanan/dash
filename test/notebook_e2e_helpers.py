"""Helpers of ``test/test_notebook_e2e.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_notebook_e2e`` takes
them back by name."""
import html
import os
import re
import sys
import time
import pytest
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import notebook_kernel as NK  # noqa: E402
_FIXTURES = os.path.join(NK.REPO, "test", "fixtures")
#: The four notebooks, in the order they run (pref2 after pref1).
FIXTURE_FILES = ("notebook_e2e.ipynb", "notebook_e2e_plain.ipynb",
                 "notebook_e2e_pref1.ipynb", "notebook_e2e_pref2.ipynb")
STEMS = tuple(f[:-len(".ipynb")] for f in FIXTURE_FILES)
_STARTUP = os.path.join("ipython", "profile_default", "startup",
                        "60-dash-notebook.py")
_SANDBOX = 'sandbox="allow-scripts allow-downloads allow-popups"'
_STATA_RC = os.path.expanduser("~/.stata19/console/stata19.rc")
#: The do-file the dofile cell runs, written into the run folder.
_INNER_DO = ('twoway scatter mpg weight, title("Inner")\n'
             'graph export "inner.png", replace\n')
#: The frames of the executed notebook_e2e.ipynb, in output order (the
#: page Chrome opens; R1-27).  A row added to that notebook updates it.
_FRAME_TITLES = ["Switch one", "Loop 3", "Rule build", "Rule build two",
                 "BS build", "Quiet one", "Qui one", "Skip one",
                 "Program one", "Program one", "Before error",
                 "Framed one", "Mean mileage", "Repair shares",
                 "Normal quantiles", "Ladder of powers", "Margins plot"]
#: The frames whose page dash build named, as {title: file in the run
#: folder}: their lines name it.
_SAVED_FRAMES = {"Rule build": "rule_build.html",
                 "Rule build two": "rule_build2.html",
                 "BS build": "bs_build.html"}


def _base(title, path):
    base = 'dash graph "%s"' % title if title else "dash graph"
    return base + (", saved to " + path if path else "")


def _covered(title, path):
    return (_base(title, path) + ".  Trust this notebook to see it: in "
            "Notebook 7, File > Trust Notebook; in JupyterLab, Trust "
            "Notebook in the command palette.")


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


_SHARED = '<div class="dash-nb dash-nb-shared"'


def _frames(nb, tag):
    """``[(output index, title)]`` of the outputs showing a dash graph:
    drawn in the notebook's page (the default, WP-61) or in a sealed
    frame (``global dash_nbdisplay notshared``)."""
    out = []
    for i, o in enumerate(_outs(nb, tag)):
        h = _joined(o.get("data", {}).get("text/html", ""))
        if _SHARED in h:
            assert "<iframe" not in h, (tag, i)
            m = re.search(r'class="dash-nb-host" role="group" '
                          r'aria-label="([^"]*)"', h)
            out.append((i, html.unescape(m.group(1))))
        elif "<iframe" in h:
            assert _SANDBOX in h and 'srcdoc="' in h, (tag, i)
            m = re.search(r'<iframe title="([^"]*)"', h)
            out.append((i, html.unescape(m.group(1)) if m else None))
    return out


def _titles(nb, tag):
    return [t for _i, t in _frames(nb, tag)]
