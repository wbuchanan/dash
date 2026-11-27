"""Server mode ignored the scheme entirely.

``grep scheme`` over the generated app returned nothing: the builder never
read ``build_options['scheme']`` or ``['theme']``, and the app hardcoded
``color = '#1f77b4'`` for every plot. Measured — two apps whose specs
differed only in ``scheme`` were byte-identical apart from the base64 spec
blob, which the app decodes and then does not consult for this.

So a user who set a scheme, or simply had one set in their Stata session,
got Bokeh's default blue on a white plot region in server mode and their
scheme's colours in standalone. The same command, two colours.

The precedence — scheme(), then theme(), then c(scheme); a scheme named on
a graph draws that graph only (14nov2026) — is resolved by one function now
(``_resolve_scheme_name``), so the two modes cannot disagree about which
scheme was asked for.
"""
import importlib.util
import itertools
import json
import os
import sys

import pandas as pd
import pytest
from bokeh.document import Document

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr
from conftest import make_data_json

_DF = pd.DataFrame({
    "mpg": [22.0, 18.0, 25.0, 30.0, 21.0, 19.0],
    "weight": [2930.0, 3350.0, 2200.0, 1800.0, 3000.0, 3100.0],
})

_SEQ = itertools.count()


def _build_doc(tmp_path, build_options, plots=None):
    tag = next(_SEQ)
    bo = {"layout": "auto", "link": "", "filter": "", "theme": "",
          "scheme": "", "session_scheme": "", "title": "", "subtitle": "",
          "registry": "g1", "tabs": "", "filter_position": "top",
          "level": "95", "formats": {}}
    bo.update(build_options)
    plots = plots or [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}]
    spec = tmp_path / f"spec_{tag}.json"
    data = tmp_path / f"data_{tag}.json"
    app = tmp_path / f"app_{tag}.py"
    spec.write_text(json.dumps({
        "graphs": [{"name": "g1", "graph_options": {"name": "g1"},
                    "plots": plots, "options": {}}],
        "kpis": [], "build_options": bo}))
    data.write_text(json.dumps(make_data_json(_DF)))
    dr.ServerAppBuilder(str(spec), str(data)).build(str(app))
    mspec = importlib.util.spec_from_file_location(f"_sch_app_{tag}", str(app))
    mod = importlib.util.module_from_spec(mspec)
    mspec.loader.exec_module(mod)
    doc = Document()
    mod.make_document(doc)
    return doc


def _figures(doc):
    """Every figure reachable from a root.

    A GridPlot's `children' are (child, row, col) TUPLES, not models, so a
    walker that recurses straight into them never reaches a figure and the
    test reports an empty document instead of a wrong colour.
    """
    out, seen = [], set()

    def walk(m):
        if isinstance(m, (list, tuple)):
            for x in m:
                if x is not None and not isinstance(x, (int, float, str)):
                    walk(x)
            return
        if m is None or id(m) in seen:
            return
        seen.add(id(m))
        if type(m).__name__ == "figure":
            out.append(m)
        for attr in ("children", "tabs", "child"):
            kids = getattr(m, attr, None)
            if kids is not None:
                walk(kids)

    for r in doc.roots:
        walk(r)
    return out


def _first_glyph_colour(doc):
    figs = _figures(doc)
    assert figs, "no figure in the served document"
    for r in figs[0].renderers:
        g = getattr(r, "glyph", None)
        for attr in ("fill_color", "line_color"):
            c = getattr(g, attr, None)
            if isinstance(c, str) and c.startswith("#"):
                return c.lower()
    raise AssertionError("no coloured glyph found")


class TestPrecedenceIsSharedWithStandalone:
    @pytest.mark.parametrize("bo,expected", [
        ({"scheme": "s1mono", "theme": "economist",
          "session_scheme": "s2color"}, "s1mono"),
        ({"theme": "economist", "session_scheme": "s2color"}, "economist"),
        ({"session_scheme": "s1rcolor"}, "s1rcolor"),
        ({}, "s2color"),
    ])
    def test_one_function_answers_for_both_modes(self, bo, expected):
        spec = {"graphs": [], "build_options": bo}
        assert dr._resolve_scheme_name(spec) == expected


