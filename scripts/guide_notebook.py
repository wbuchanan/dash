"""Write, run and export the user's guide's example notebook (WP-51 NB-10).

    <repo>/.venv-notebook/bin/python scripts/guide_notebook.py
    python3 scripts/guide_notebook.py --write-only

make guide-notebook runs the first (and make guide runs it after its
do-file examples).  The notebook's cells are the lists in CELLS; this
writes them, outputs stripped, to docs/guide/examples/jupyter-notebook.ipynb
as nbformat 4.5 JSON with the standard library alone (``--write-only``
stops there, on any Python), so test/test_guide_notebook.py can hold the
committed file to CELLS on every Python.

A full run, on the project's .venv-notebook only (pystata, ipykernel,
nbclient and nbconvert; CLAUDE.md rule 9 allows pystata for this page):

* refuses while a file dash.pkg ships, other than its help files, differs
  from HEAD, so the page is drawn by committed dash, as
  scripts/guide_examples.py refuses a dirty commit (the docs being written,
  the help included, may stay uncommitted);
* runs a copy of the notebook in a temporary folder on test/notebook_kernel.py's
  isolated ``dash-nb`` kernel, holding one of scripts/stata_slot.sh's Stata
  slots, with two cells tagged ``dash-setup`` put first: one starts
  pystata without its splash, one sets ``global dash_nobrowser 1``, puts
  this checkout first on the ado-path and moves to the run's folder;
* deletes those cells, writes ``<tmp>`` for the run folder's path in the
  outputs' text (never inside a page's ``srcdoc``, whose bytes its CSP
  hashes cover), and exports the result with nbconvert's lab template to
  docs/guide/examples/jupyter-notebook.html;
* refuses (exit 1, one line) when the notebook or the page holds text of
  this machine -- a path, Stata's licence lines, the setup cells, an
  edition -- (``machine_text``);
* writes docs/guide/examples/NOTEBOOK-BUILD.md: the notebook's SHA-256 and
  the dash commit that drew it.

Nothing is written under ~/.ipython or ~/Library/Jupyter.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLES = os.path.join(ROOT, "docs", "guide", "examples")
NOTEBOOK = os.path.join(EXAMPLES, "jupyter-notebook.ipynb")
PAGE = os.path.join(EXAMPLES, "jupyter-notebook.html")
RECORD = os.path.join(EXAMPLES, "NOTEBOOK-BUILD.md")
SETUP_TAG = "dash-setup"

#: The published notebook (section 51-08 D-51-08.g; widened 16dec2026 from
#: twoway alone to Stata's other graph commands and the graph types Stata
#: does not have): one graph a cell, and one dash build page (P4-8).  The
#: graphs share the one copy of the plotting library the notebook holds
#: (WP-61).
CELLS = [
    ("markdown", [
        "# Stata graphs in a Jupyter notebook, drawn by dash",
        "",
        "This notebook runs Stata through Stata's own Python link and has "
        "`dash` draw each cell's graphs in the notebook, below the cell's "
        "text: `twoway` graphs, Stata's other graph "
        "commands, graphs from a fitted model, and graph types Stata does "
        "not have.  Each graph's toolbar can zoom and save a PNG.  The "
        "notebook holds one copy of the plotting library, written with its "
        "first graph, which every graph shares; `global dash_nbdisplay "
        "notshared` seals each graph in a frame of its own instead.",
        "",
        "Start Stata in this notebook first, with stata_setup.config() as "
        "Stata's PyStata documentation describes.",
    ]),
    ("markdown", [
        "`dash notebook, on` loads `%dash` and `%%dash` and turns the "
        "switch on: from here on, every `%%stata` cell's graphs are "
        "drawn by `dash`.",
    ]),
    ("code", ["%%stata", "dash notebook, on"]),
    ("markdown", [
        "## twoway graphs",
        "",
        "The cell's graph shows below its text.  `graph export` cannot use "
        "a graph `dash` draws, so it is skipped, with a note naming its "
        "line.",
    ]),
    ("code", [
        "%%stata",
        "sysuse auto, clear",
        'twoway scatter mpg weight || lfit mpg weight, title("Mileage and '
        'weight")',
        "graph export mileage.png, replace",
    ]),
    ("markdown", [
        "## Stata's other graph commands",
        "",
        "The commands are typed as Stata takes them.  A bar chart of means:",
    ]),
    ("code", [
        "%%stata",
        'graph bar (mean) mpg, over(rep78) title("Mean mileage by repair '
        'record")',
    ]),
    ("markdown", ["A box plot:"]),
    ("code", ["%%stata", "graph box mpg, over(foreign)"]),
    ("markdown", ["A distribution command, the normal quantile plot:"]),
    ("code", ["%%stata", "qnorm mpg"]),
    ("markdown", [
        "## Graphs from a fitted model",
        "",
        "A postestimation graph is drawn from the model fitted before it, "
        "here the residuals against the fitted values:",
    ]),
    ("code", [
        "%%stata",
        "quietly regress price mpg weight i.foreign",
        "rvfplot, yline(0)",
    ]),
    ("markdown", ["The margins Stata last computed:"]),
    ("code", [
        "%%stata",
        "quietly margins foreign, at(mpg = (15(5)35))",
        "marginsplot",
    ]),
    ("markdown", ["Survivor curves, after `stset`:"]),
    ("code", [
        "%%stata",
        "sysuse cancer, clear",
        "quietly stset studytime, failure(died)",
        "sts graph, by(drug)",
    ]),
    ("markdown", [
        "## Graph types Stata does not have",
        "",
        "`dash` draws sixteen graph types of its own.  Each is typed by its "
        "name, as a Stata graph command would be.  A violin plot:",
    ]),
    ("code", ["%%stata", "sysuse auto, clear", "violin mpg, over(foreign)"]),
    ("markdown", ["A ridgeline plot, one density for each repair record:"]),
    ("code", ["%%stata", "ridgeline mpg, over(rep78)"]),
    ("markdown", [
        "A treemap, each tile's area the total price of its group:",
    ]),
    ("code", [
        "%%stata",
        "treemap price, over(rep78) over(foreign) labels(value)",
    ]),
    ("markdown", ["Hexagonal bins, coloured by how many cars each holds:"]),
    ("code", ["%%stata", "hexbin mpg weight"]),
    ("markdown", [
        "## A dashboard in a cell",
        "",
        "A graph with `name()` is registered, not drawn; `dash build` "
        "draws every registered graph on one page, which shows in the "
        "cell.  The page can mix Stata's graph types with `dash`'s own.",
    ]),
    ("code", [
        "%%stata",
        "scatter price weight, name(g1)",
        "donut, over(rep78) name(g2)",
        "graph bar (mean) price, over(foreign) name(g3)",
        "radialbar price, over(rep78) name(g4)",
        "dash build, saving(cars.html) replace",
    ]),
    ("markdown", [
        "## Stata's own picture",
        "",
        "`%%stata -nodash` runs one cell through Stata's own twoway.",
    ]),
    ("code", ["%%stata -nodash", "twoway scatter mpg weight"]),
    ("code", ["%dash off"]),
    ("code", ["%dash status"]),
]

#: Home-folder roots, built in pieces so that test_runner_portability's
#: home-path guard never takes this scanner for a maintainer's path.
_HOMES = "/" + "Users/|/" + "home/"
_MACHINE = re.compile(
    _HOMES + r"|/private/|/var/folders/|dash-\d+/|Serial number"
    r"|Licensed to|config\.init|stata_setup\.config\(\s*[^)\s]"
    r"|dash_nobrowser|profile\.do")
_EDITION = re.compile(r"\b(?:MP|SE|BE|StataMP|StataSE|StataBE)\b"
                      r"|\"(?:mp|se|be)\"")
_PATHS = re.compile(_HOMES + r"|/private/|/var/folders/")
_SRCDOC = re.compile(r'srcdoc="[^"]*"')
_PRE = re.compile(r"<pre\b[^>]*>(.*?)</pre>", re.S)


def _source(lines):
    """nbformat's source list: every line but the last ends in a newline."""
    return [ln + "\n" for ln in lines[:-1]] + lines[-1:]


def notebook_dict():
    """The published notebook, outputs stripped, as a dict."""
    cells = []
    for k, (kind, lines) in enumerate(CELLS, 1):
        cell = {"cell_type": kind, "id": "cell-%02d" % k, "metadata": {},
                "source": _source(lines)}
        if kind == "code":
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)
    return {"cells": cells,
            "metadata": {"kernelspec": {"display_name": "Python 3",
                                        "language": "python",
                                        "name": "python3"},
                         "language_info": {"name": "python"}},
            "nbformat": 4, "nbformat_minor": 5}


def notebook_text():
    """The committed .ipynb's text."""
    return json.dumps(notebook_dict(), indent=1, sort_keys=True,
                      ensure_ascii=False) + "\n"


def write_notebook(path=NOTEBOOK):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(notebook_text())
    return path


def strip_outputs(nb):
    """*nb* (a dict) with every code cell's outputs and count cleared and
    every cell tagged ``dash-setup`` removed."""
    out = dict(nb)
    cells = []
    for c in nb.get("cells", []):
        if SETUP_TAG in (c.get("metadata", {}).get("tags") or []):
            continue
        c = dict(c)
        if c.get("cell_type") == "code":
            c["outputs"] = []
            c["execution_count"] = None
        cells.append(c)
    out["cells"] = cells
    return out


def setup_cells(utilities, repo, work):
    """The two cells a run puts first, both tagged ``dash-setup`` (P4-19):
    pystata started on the Stata library *utilities*' installation holds,
    without its splash; then no browser, *repo* first on the ado-path and
    the run's folder *work*.  Never published."""
    meta = {"tags": [SETUP_TAG]}
    start = [
        "import glob, os, re, sys",
        "sys.path.insert(0, %r)" % utilities,
        "from pystata import config",
        "_lib = sorted(glob.glob(os.path.join(os.path.dirname(%r), "
        "'Stata*.app', 'Contents', 'MacOS', 'libstata-*.dylib')))[0]"
        % utilities,
        "config.init(re.search(r'libstata-(\\w+)\\.dylib$', _lib).group(1), "
        "splash=False)",
    ]
    stata = ["%%stata", "global dash_nobrowser 1",
             'adopath ++ "%s"' % repo, 'cd "%s"' % work]
    return [{"cell_type": "code", "id": "setup-%d" % k, "metadata": dict(meta),
             "execution_count": None, "outputs": [],
             "source": _source(lines)}
            for k, lines in enumerate((start, stata), 1)]


def _tmp_forms(tmp):
    """The run folder's spellings, longest first."""
    forms = set()
    for p in (tmp, os.path.realpath(tmp)):
        p = p.rstrip("/")
        forms.update((p + "/", p))
    return sorted(forms, key=len, reverse=True)


def _sub(text, forms):
    for f in forms:
        text = text.replace(f, "<tmp>")
    return text


def _sub_html(text, forms):
    """*text* with the run folder written <tmp>, outside srcdoc values."""
    out, at = [], 0
    for m in _SRCDOC.finditer(text):
        out.append(_sub(text[at:m.start()], forms))
        out.append(m.group(0))
        at = m.end()
    out.append(_sub(text[at:], forms))
    return "".join(out)


def _join(v):
    return "".join(v) if isinstance(v, list) else v


def scrub(nb, tmp):
    """*nb* (a dict) with the run folder *tmp* written ``<tmp>`` in every
    stream's text, ``text/plain`` and ``text/html`` value, and never inside
    a ``srcdoc`` attribute (D-51-08.h)."""
    forms = _tmp_forms(tmp)
    for c in nb.get("cells", []):
        for o in c.get("outputs", []) or []:
            if "text" in o:
                o["text"] = _sub(_join(o["text"]), forms)
            data = o.get("data") or {}
            if "text/plain" in data:
                data["text/plain"] = _sub(_join(data["text/plain"]), forms)
            if "text/html" in data:
                data["text/html"] = _sub_html(_join(data["text/html"]), forms)
    return nb


def machine_text(text, *, srcdoc=False):
    """The first text of this machine in *text*, else None: a path, a
    licence line, the setup cells' words or an edition (D-51-08.h); in a
    page's ``srcdoc`` value (*srcdoc*), a path only."""
    rx = (_PATHS,) if srcdoc else (_MACHINE, _EDITION)
    for r in rx:
        m = r.search(text)
        if m:
            return m.group(0)
    return None


def page_problems(page):
    """[(where, match)] for the exported HTML *page*: the page without its
    srcdoc values for paths, licence lines and the setup cells; its <pre>
    blocks (the outputs' and cells' text) for editions; every srcdoc
    value for paths."""
    out = []
    bare = _SRCDOC.sub('srcdoc=""', page)
    m = _MACHINE.search(bare)
    if m:
        out.append(("page", m.group(0)))
    for pre in _PRE.findall(bare):
        m = _EDITION.search(pre)
        if m:
            out.append(("page text", m.group(0)))
            break
    for s in _SRCDOC.findall(page):
        m = machine_text(s, srcdoc=True)
        if m:
            out.append(("frame", m))
            break
    return out


def sha256_of(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def record(path, sha, commit):
    """Write NOTEBOOK-BUILD.md at *path*: the notebook's SHA-256 and the
    dash commit that drew its page."""
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(
            "# How the guide's example notebook was built\n\n"
            "Written by scripts/guide_notebook.py (make guide-notebook); do "
            "not edit by hand.\nThe row is jupyter-notebook.ipynb's SHA-256 "
            "when jupyter-notebook.html was\nbuilt from it and the dash "
            "commit that drew its graphs.  Two setup cells ran\nfirst, "
            "starting Stata, and are not published.\n\n"
            "| Notebook | SHA-256 | dash commit |\n|---|---|---|\n"
            "| jupyter-notebook | %s | %s |\n" % (sha, commit))
    return path


def read_record(path=RECORD):
    """(sha, commit) from NOTEBOOK-BUILD.md."""
    with open(path, encoding="utf-8") as fh:
        for ln in fh:
            m = re.match(r"^\| jupyter-notebook \| ([0-9a-f]{64}) \| (\S+) \|$",
                         ln.rstrip("\n"))
            if m:
                return m.group(1), m.group(2)
    raise ValueError("NOTEBOOK-BUILD.md holds no row")


def shipped_files(pkg=None):
    """The files dash.pkg ships (its ``f`` lines) that draw: every one but
    the help files, which a page does not read."""
    with open(pkg or os.path.join(ROOT, "dash.pkg"), encoding="utf-8") as fh:
        return [ln.split()[1] for ln in fh if ln.startswith("f ")
                and not ln.split()[1].endswith(".sthlp")]


def _git(*args):
    return subprocess.run(("git", "-C", ROOT) + args, capture_output=True,
                          text=True)


def _on_the_venv():
    return ".venv-notebook" in sys.executable.split(os.sep)


def _run(tmp):
    sys.path.insert(0, os.path.join(ROOT, "test"))
    import nbformat
    import notebook_kernel as nk
    work = os.path.join(tmp, "work")
    os.makedirs(work)
    nb = notebook_dict()
    nb["cells"] = setup_cells(nk.STATA_UTILITIES, ROOT, work) + nb["cells"]
    nk.write_kernelspec(tmp)
    with nk.stata_slot():
        done = nk.run_notebook(nbformat.reads(json.dumps(nb), 4), tmp,
                               cwd=work, timeout=600, allow_errors=False)
    out = json.loads(nbformat.writes(done))
    out["cells"] = [c for c in out["cells"]
                    if SETUP_TAG not in (c.get("metadata", {}).get("tags")
                                         or [])]
    for c in out["cells"]:
        c.get("metadata", {}).pop("execution", None)
    out["metadata"]["kernelspec"] = notebook_dict()["metadata"]["kernelspec"]
    return scrub(out, tmp)


def _export(nb, tmp):
    import nbconvert
    import nbformat
    saved = {k: os.environ.get(k) for k in ("JUPYTER_PATH",
                                            "JUPYTER_DATA_DIR")}
    # The lab template, read from Stata's Python's shared folder; nothing
    # is read from or written to the user's own Jupyter folders.
    os.environ["JUPYTER_PATH"] = os.path.join(sys.base_prefix, "share",
                                              "jupyter")
    os.environ["JUPYTER_DATA_DIR"] = os.path.join(tmp, "data")
    try:
        exporter = nbconvert.HTMLExporter(template_name="lab")
        exporter.sanitize_html = False
        body, _res = exporter.from_notebook_node(
            nbformat.reads(json.dumps(nb), 4))
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return body


def main(argv):
    if "--write-only" in argv[1:]:
        print("guide_notebook: wrote %s" % os.path.relpath(write_notebook(),
                                                           ROOT))
        return 0
    if not _on_the_venv():
        print("guide_notebook: run it on the project's .venv-notebook "
              "Python (make guide-notebook), not %s" % sys.executable)
        return 2
    write_notebook()
    dirty = _git("diff", "--quiet", "HEAD", "--", *shipped_files())
    if dirty.returncode != 0:
        print("guide_notebook: a file dash.pkg ships differs from HEAD; "
              "commit it first, so the page is drawn by committed dash")
        return 1
    commit = _git("rev-parse", "--short=8", "HEAD").stdout.strip()
    tmp = tempfile.mkdtemp(prefix="dash_guide_nb_")
    try:
        nb = _run(tmp)
        page = _export(nb, tmp)
    finally:
        shutil.rmtree(tmp, True)
    with open(NOTEBOOK, encoding="utf-8") as fh:
        hit = machine_text(fh.read())
    if hit:
        print("guide_notebook: %s holds %r" % (os.path.relpath(NOTEBOOK, ROOT),
                                               hit))
        return 1
    bad = page_problems(page)
    if bad:
        print("guide_notebook: the page's %s holds %r" % bad[0])
        return 1
    with open(PAGE, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page)
    record(RECORD, sha256_of(NOTEBOOK), commit)
    print("guide_notebook: wrote %s (%d bytes) and %s"
          % (os.path.relpath(PAGE, ROOT), os.path.getsize(PAGE),
             os.path.relpath(RECORD, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
