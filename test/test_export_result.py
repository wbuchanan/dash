"""WP-30 P1.28a: what dash leaves in r() and what it says about graph export.

dash is rclass: a command that writes a file stores its absolute path in
r(filename) and nothing else reaches r(); a command that writes a file
notes, when Stata holds a graph in memory, that graph export writes that
graph and not the dashboard; saving() with a suffix graph export writes
writes HTML (or .py) with a note.  These tests read dash.ado,
dash_parse.mata and dash.sthlp as text; the behaviour is certified by
test_export.cscript GE-01..GE-15, test_path_validation.cscript
GE-16..GE-19, test_serve_launch.cscript GE-20 and test_wp30_truth.cscript
GE-21..GE-24.  test/fixtures/graph_export_truth.json is graph export's
measured behaviour (scripts/extract_graph_export_truth.do).
"""

import json
import os
import re

import ado_reads

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIXTURE = os.path.join(HERE, "fixtures", "graph_export_truth.json")


from common_helpers import _repo_read as _read  # noqa: E402,F401


def _code(text):
    """Text with // comments and comment-only lines removed."""
    out = []
    for ln in text.splitlines():
        if ln.lstrip().startswith(("//", "*")):
            continue
        out.append(re.sub(r"\s//.*$", "", ln))
    return "\n".join(out)


def _program_body(src, name):
    # With its stages put back in place (ARCH-2).
    assert re.search(r"(?m)^program define %s\b" % re.escape(name), src), (
        "program %s not found" % name)
    return "\n" + ado_reads.inlined(src, name) + "\n"


def _mata_body(src, name):
    m = re.search(r"^[a-z ]*\b%s\([^)]*\)\s*\{" % re.escape(name), src, re.M)
    assert m, "Mata function %s not found" % name
    depth, i = 0, m.end() - 1
    while True:
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
            if depth == 0:
                return src[m.end():i]
        i += 1


def _statements(body):
    return [ln.strip() for ln in _code(body).splitlines() if ln.strip()]


ADO = _read("dash.ado")
MATA = _read("dash_parse.mata")
HELP = _read("dash.sthlp")


class TestDashIsRclass:

    def test_every_writing_route_posts_the_result(self):
        body = _code(_program_body(ADO, "dash"))
        # Flipped (14oct2026): the twoway-prefix route ("strip") is gone --
        # dash replaces twoway, so `dash twoway ...' is refused r(198).
        assert "_dash_strip_prefix" not in body
        # Flipped (WP-31 H7): the route straight to _dash_result was wrong
        # because _dash_py_tidy now forgets dash's Python names after the
        # build and the plot route; _dash_result still runs last.
        # Flipped (D80 batch 18): the plot route runs _dash_plot under
        # capture noisily, prints the graph's held notes, then exits with
        # _dash_plot's code, so a failed plot still posts nothing.
        routes = {
            "build": r'_dash_build `macval\(_args\)\'\n\s*_dash_py_tidy\n\s*_dash_result\n\s*return add\n\s*exit',
            "plot": (r"capture noisily _dash_plot `macval\(0\)'\n"
                     r"\s*local _pn_rc = _rc\n"
                     r"\s*mata: _dash_pn_flush\(1\)\n"
                     r"\s*if `_pn_rc' exit `_pn_rc'\n"
                     r"\s*_dash_py_tidy\n\s*_dash_result\n\s*return add\s*$"),
        }
        missing = [k for k, pat in routes.items() if not re.search(pat, body)]
        assert not missing, "routes that do not post the result: %s" % missing
        for sub in ("kpi", "clear", "serve"):
            seg = re.search(r'"%s" \{(.*?)\}' % sub, body, re.S).group(1)
            assert "_dash_result" not in seg and "return" not in seg, sub


class TestTheWritersSetTheResultLast:
    def test_each_writer_sets_it_last(self):
        for prog, local in (("_dash_render_immediate", "saving_path"),
                            ("_dash_build", "saving")):
            last = _statements(_program_body(ADO, prog))[-1]
            assert last == ('mata: st_global("dash__rfile", _dash_abs_path('
                            'st_local("%s"), c("pwd"), c("os")))' % local), prog

    def test_each_route_clears_it_first(self):
        # _dash_plot clears it through _dash_plot_reset, its first
        # statement since WP-52 EN-3 moved the resets there.
        st = _statements(_program_body(ADO, "_dash_plot"))
        assert st[:2] == ["version 19", "_dash_plot_reset"]
        for prog in ("_dash_plot_reset", "_dash_build"):
            st = _statements(_program_body(ADO, prog))
            assert st[:2] == ["version 19", "capture macro drop dash__rfile"], prog


class TestTheImageSuffixes:

    def test_both_routes_note_a_replaced_suffix(self):
        for prog in ("_dash_render_immediate", "_dash_build"):
            body = _code(_program_body(ADO, prog))
            m = re.search(r'if "`_sv_img\'" != "" \{\s*mata: _dash_note\((.*?)\n', body)
            assert m and 'st_local("_sv_img")' in m.group(1), prog


class TestTheGraphExportFixture:
    def test_it_holds_the_measured_answers(self):
        with open(FIXTURE, encoding="utf-8") as fh:
            fx = json.load(fh)
        bad = []
        if sorted(fx["_meta"]) != ["born_date", "dash_commit", "extracted",
                                   "mode", "os", "source", "stata_version"]:
            bad.append("_meta keys %s" % sorted(fx["_meta"]))
        want = {"no_graph": (601, "no Graph window open"),
                "no_such_name": (693, "could not find Graph window"),
                "nodraw_only": (601, "no Graph window open")}
        for k, (rc, first) in want.items():
            if (fx["cases"][k]["rc"], fx["cases"][k]["first"]) != (rc, first):
                bad.append("%s %s" % (k, fx["cases"][k]))
        if fx["cases"]["nodraw_only"]["memory"] != "Graph":
            bad.append("nodraw_only memory")
        if (fx["cases"]["dropped"]["rc"], fx["cases"]["dropped"]["memory"]) != (0, ""):
            bad.append("dropped %s" % fx["cases"]["dropped"])
        s6 = fx["cases"]["saving_png"]
        if (s6["named_as_typed"], s6["gph_appended"]) != (1, 0):
            bad.append("saving_png %s" % s6)
        if fx["return_after_twoway"] != {"macros": 0, "scalars": 0}:
            bad.append("return_after_twoway %s" % fx["return_after_twoway"])
        if len(fx["suffixes"]) != 17:
            bad.append("%d suffix spellings" % len(fx["suffixes"]))
        written = sorted(k for k, v in fx["suffixes"].items()
                         if "not recognized" not in v["first"])
        if written != ["emf", "eps", "gif", "jpeg", "jpg", "pdf", "png", "ps",
                       "svg", "tif", "wmf"]:
            bad.append("recognised %s" % written)
        assert not bad, bad
