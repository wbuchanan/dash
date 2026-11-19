"""WP-51 NB-10: the user's guide's example notebook and its page.

scripts/guide_notebook.py writes docs/guide/examples/jupyter-notebook.ipynb
from its cell lists (outputs stripped), runs it under pystata with two
setup cells it never publishes, and exports it to jupyter-notebook.html
beside the do-file examples, recording the build in NOTEBOOK-BUILD.md
(section 51-08 D-51-08.d .. h).  These tests hold the committed files to
the builder, the page to two dash frames under 15 MB with no text of the
machine that built it, and the make targets to P4-20.  Standard library
only: they run on every Python, without IPython.
"""
import json
import os
import re
import subprocess
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(_ROOT, "scripts"))

import guide_notebook as gn  # noqa: E402


def _read(*parts):
    with open(os.path.join(_ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def _git(*args):
    return subprocess.run(("git", "-C", _ROOT) + args, capture_output=True,
                          text=True, check=True).stdout


def _rules():
    mk = _read("Makefile")
    return mk, {m.group(1): (m.group(2), m.group(3)) for m in re.finditer(
        r"^([A-Za-z][\w-]*):([^\n=]*)\n((?:\t[^\n]*\n)*)", mk, re.M)}


class TestTheNotebook:

    def test_in_step(self):
        """The committed notebook is the builder's, byte for byte."""
        assert _read("docs", "guide", "examples",
                     "jupyter-notebook.ipynb") == gn.notebook_text()

    def test_outputs_stripped(self):
        nb = json.loads(gn.notebook_text())
        assert (nb["nbformat"], nb["nbformat_minor"]) == (4, 5)
        code = [c for c in nb["cells"] if c["cell_type"] == "code"]
        assert code
        for c in code:
            assert c["outputs"] == [] and c["execution_count"] is None
        assert [c["id"] for c in nb["cells"]] == [
            "cell-%02d" % k for k in range(1, len(nb["cells"]) + 1)]

    def test_no_setup_cell_published(self):
        """P4-19: the cells that start Stata are put in at run time only."""
        text = gn.notebook_text()
        for word in ("stata_setup.config(", "config.init", "pystata",
                     "dash_nobrowser", "adopath", gn.SETUP_TAG):
            hits = [c for c in json.loads(text)["cells"]
                    if c["cell_type"] == "code"
                    and word in "".join(c["source"])]
            assert not hits, word
        intro = "".join(json.loads(text)["cells"][0]["source"])
        assert ("Start Stata in this notebook first, with "
                "stata_setup.config() as Stata's PyStata documentation "
                "describes.") in intro

    def test_two_dash_frames_are_asked_for(self):
        """P4-8: one unnamed graph and one dash build page."""
        cells = ["".join(c["source"]) for c in
                 json.loads(gn.notebook_text())["cells"]
                 if c["cell_type"] == "code"]
        dash_cells = [c for c in cells if c.startswith("%%stata\n")]
        assert any("twoway scatter" in c and "name(" not in c
                   for c in dash_cells)
        assert sum("dash build" in c for c in cells) == 1
        assert any(c.startswith("%%stata -nodash\n") for c in cells)


_PAGE = os.path.join(gn.EXAMPLES, "jupyter-notebook.html")


class TestThePage:

    def test_built_and_recorded(self):
        tracked = set(_git("ls-files", "docs/guide/examples").split())
        for name in ("jupyter-notebook.ipynb", "jupyter-notebook.html",
                     "NOTEBOOK-BUILD.md"):
            assert "docs/guide/examples/" + name in tracked, name
        sha, commit = gn.read_record()
        assert sha == gn.sha256_of(gn.NOTEBOOK)
        assert re.match(r"^[0-9a-f]{8}$", commit) and \
            not commit.endswith("-dirty")

    def test_two_frames(self):
        page = _read("docs", "guide", "examples", "jupyter-notebook.html")
        assert page.count('class="dash-nb"') == 2
        assert page.count("<iframe ") == 2

    def test_the_page_is_under_15_mb(self):
        assert os.path.getsize(_PAGE) < 15 * 1024 * 1024

    def test_the_notebook_page_holds_no_machine_text(self):
        """R2-17, P4-19: no path, licence line, setup cell or edition."""
        assert gn.machine_text(_read("docs", "guide", "examples",
                                     "jupyter-notebook.ipynb")) is None
        page = _read("docs", "guide", "examples", "jupyter-notebook.html")
        assert gn.page_problems(page) == []
        bare = gn._SRCDOC.sub('srcdoc=""', page)
        for word in ("Serial number", "Licensed to", "/Users/", "<tmp>/"):
            assert word not in bare, word
        assert not re.search(r"\b(?:StataMP|StataSE|StataBE)\b", bare)


class TestTheTarget:

    def test_linked_and_published(self):
        guide = _read("docs", "guide", "guide.md")
        assert "](docs/guide/examples/jupyter-notebook.html)" in guide
        assert "](docs/guide/examples/jupyter-notebook.ipynb)" in guide
        # pages_index writes them examples/... on the guide's page.
        sys.path.insert(0, os.path.join(_ROOT, "scripts"))
        import pages_index as pi
        page = pi.guide_page(guide, pi.read_examples(gn.EXAMPLES))
        for f in ("html", "ipynb"):
            assert 'href="examples/jupyter-notebook.%s"' % f in page
        assert "docs/guide/examples/*.ipynb _site/guide/examples/" in _read(
            ".github", "workflows", "pages.yml")

    def test_the_rules_and_no_gate(self):
        mk, rules = _rules()
        assert re.search(r"^\.PHONY:.*\bguide-notebook\b", mk, re.M)
        assert rules["guide-notebook"][1] == (
            "\t@py=\"$$(sh scripts/notebook_python.sh '$(NB_PY)')\" || "
            "exit 2; \"$$py\" scripts/guide_notebook.py\n")
        assert rules["guide"][1] == ("\t$(PYTHON) scripts/guide_examples.py"
                                     "\n\t$(MAKE) guide-notebook\n")
        assert "make guide-notebook" in rules["help"][1]
        for gate in ("check", "test", "test-dev", "test-all", "cert", "gate",
                     "release", "test-notebook"):
            assert not re.search(r"\bguide", rules[gate][0] + rules[gate][1]), \
                gate


class TestFunctions:

    def test_strip_setup_scrub_check_and_record(self, tmp_path):
        cells = gn.setup_cells("/S/utilities", "/r/dash", "/t/work")
        assert len(cells) == 2
        assert all(c["metadata"]["tags"] == [gn.SETUP_TAG] for c in cells)
        start = "".join(cells[0]["source"])
        assert "splash=False" in start and "'/S/utilities'" in start
        assert "".join(cells[1]["source"]).startswith(
            "%%stata\nglobal dash_nobrowser 1\n")
        nb = gn.notebook_dict()
        nb["cells"] = cells + nb["cells"]
        nb["cells"][2 + 2]["outputs"] = [{"output_type": "stream",
                                          "name": "stdout", "text": "x"}]
        nb["cells"][2 + 2]["execution_count"] = 3
        assert gn.strip_outputs(nb) == gn.notebook_dict()
        tmp = str(tmp_path)
        page = ('<div><iframe srcdoc="&lt;p&gt;%s/a&lt;/p&gt;"></iframe>'
                '%s/b</div>' % (tmp, tmp))
        nb = {"cells": [{"cell_type": "code", "outputs": [
            {"output_type": "stream", "text": ["saved to %s/c.html\n" % tmp]},
            {"output_type": "display_data",
             "data": {"text/plain": "dash graph, saved to %s" % tmp,
                      "text/html": page}}]}]}
        out = gn.scrub(nb, tmp)["cells"][0]["outputs"]
        assert out[0]["text"] == "saved to <tmp>c.html\n"
        assert out[1]["data"]["text/plain"] == "dash graph, saved to <tmp>"
        assert out[1]["data"]["text/html"] == (
            '<div><iframe srcdoc="&lt;p&gt;%s/a&lt;/p&gt;"></iframe>'
            '<tmp>b</div>' % tmp)
        rows = (
            # In pieces: the home-path guard reads this file too.
            ("in /" + "Users/someone/x", "/Users/"),
            ("/home/u", "/home/"),
            ("/private/var/x", "/private/"),
            ("/var/folders/ab", "/var/folders/"),
            ("c(tmpdir)dash-501/run", "dash-501/"),
            ("Serial number: 1", "Serial number"),
            ("Licensed to: someone", "Licensed to"),
            ("config.init(x)", "config.init"),
            ("stata_setup.config('/x')", "stata_setup.config('"),
            ("global dash_nobrowser 1", "dash_nobrowser"),
            ("running profile.do", "profile.do"),
            ("StataNow/MP 19", "MP"),
            ('init("se")', '"se"'),
            ("with stata_setup.config() first", None),
            ("plain text, mpg and weight", None),
        )
        for text, hit in rows:
            assert gn.machine_text(text) == hit, text
        assert gn.machine_text('var a = "se";', srcdoc=True) is None
        assert gn.machine_text("/Users/x", srcdoc=True) == "/Users/"
        assert gn.page_problems('<pre>mpg</pre><iframe srcdoc="a &quot;se'
                                '&quot;"></iframe>') == []
        assert gn.page_problems('<iframe srcdoc="/' + 'home/x"></iframe>') == [
            ("frame", "/home/")]
        rec = gn.record(str(tmp_path / "R.md"), "a" * 64, "0123abcd")
        assert gn.read_record(rec) == ("a" * 64, "0123abcd")
        shipped = gn.shipped_files()
        assert "dash.ado" in shipped and "dash_magic.py" in shipped
        assert not [f for f in shipped if f.endswith(".sthlp")]
        written = gn.write_notebook(str(tmp_path / "n.ipynb"))
        assert open(written, encoding="utf-8").read() == gn.notebook_text()

    def test_main_refuses_another_python(self, monkeypatch, capsys):
        monkeypatch.setattr(gn.sys, "executable", "/x/bin/python3")
        assert gn.main(["guide_notebook.py"]) == 2
        assert "run it on the project's .venv-notebook" in \
            capsys.readouterr().out

    def test_write_only_writes_the_notebook(self, monkeypatch, tmp_path,
                                            capsys):
        target = str(tmp_path / "nb.ipynb")
        monkeypatch.setattr(gn, "NOTEBOOK", target)
        monkeypatch.setattr(gn.write_notebook, "__defaults__", (target,))
        assert gn.main(["guide_notebook.py", "--write-only"]) == 0
        assert open(target, encoding="utf-8").read() == gn.notebook_text()
