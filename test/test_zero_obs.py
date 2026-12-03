"""
test_zero_obs.py -- a plot with no observation answered as twoway answers
it (WP-37 section 37-01, DG-1).

The defect (measured at b34f411): ``dash contour price mpg weight if price
< 0`` stopped with a Python traceback, r(7102), ``lower_level and
upper_level cannot be NaN``, where twoway draws the empty plot with its
axis titles and its key's title, rc 0.  And a graph registered on data
that had none left at ``dash build`` reached the renderer unanswered.

twoway (scripts/extract_zero_obs_truth.do, test/fixtures/
zero_obs_truth.json: 48 data types in eight cases and the four literal
types in four, 400 probes) draws an empty graph for every type but six:
lpoly and lpolyci "no observations", r(2000); fpfit and fpfitci a note
then "observation numbers out of range", r(198); mband and mspline "bands
must be between 1 and 200", r(198); and a by() graph whose every panel is
empty is "nothing to graph", r(198), for every type.

dash answers it in one check at export, on every route
(``_dash_zero_obs_check`` in dash.ado over ``_dash_zero_obs_rule`` in
dash_parse.mata), and draws the empty contour and its titled key in both
modes (``GlyphMapper._contour_key_empty``).  test_wp37_truth.cscript S01
compares dash with twoway (Q3701-1..6).
"""
import json
import os
import re
import sys

import pandas as pd
import pytest

import ado_reads

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.join(_HERE, "..")
sys.path.insert(0, _HERE)
sys.path.insert(0, _ROOT)

import bar_range_geometry_helpers as bg  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402

_FIXTURE = os.path.join(_HERE, "fixtures", "zero_obs_truth.json")
_MODES = ("saved", "served")

#: The 40 data types of the research's table and the eight horizontal
#: variants; the literal types and their four cases.
_DATA_TYPES = (
    "scatter line connected area bar spike dropline dot lowess rarea rbar "
    "rspike rcap rcapsym rscatter rline rconnected rpcap rpspike pcspike "
    "pccapsym pcarrow pcbarrow pcscatter tsline tsrline kdensity histogram "
    "contour contourline lfit qfit lfitci qfitci fpfit fpfitci lpoly lpolyci "
    "mband mspline").split()
_HORIZONTAL = "bar area spike dropline rbar rarea rcap histogram".split()
_LITERAL = ("function", "scatteri", "pci", "pcarrowi")
_CASES = ("a", "b1", "b2", "c", "d", "f", "e1", "e2")
_LIT_CASES = ("a", "b1", "c", "e2")


from common_helpers import _ado  # noqa: E402,F401


def _program_body(src, name):
    """The text of `program define <name>` up to its terminating `end`."""
    m = re.search(r"^program define %s\b.*?$" % re.escape(name), src,
                  re.MULTILINE)
    assert m, name
    tail = src[m.end():]
    e = re.search(r"^end\s*$", tail, re.MULTILINE)
    return tail[:e.start()] if e else tail


class TestTheFixture:

    def test_meta_and_size(self):
        with open(_FIXTURE, encoding="utf-8") as fh:
            d = json.load(fh)
        assert sorted(d["_meta"]) == ["born_date", "dash_commit",
                                      "extracted", "source",
                                      "stata_version"]
        assert d["_meta"]["source"] == "scripts/extract_zero_obs_truth.do"
        want = set()
        for t in _DATA_TYPES + [h + "_h" for h in _HORIZONTAL]:
            want |= {"%s.%s" % (t, c) for c in _CASES}
        for t in _LITERAL:
            want |= {"%s.%s" % (t, c) for c in _LIT_CASES}
        assert len(want) == 400
        assert set(d) - {"_meta"} == want
        # The six refusing types, and by() with every panel empty.
        assert d["lpoly.a"]["rc"] == 2000
        assert d["function.e2"]["rc"] == 198
        assert d["contour.a"]["rc"] == 0
        refusing = {k for k, v in d.items() if k != "_meta" and v["rc"]}
        assert len(refusing) == 84


def _plot(ptype="contour"):
    return {"type": ptype, "zvar": "mpg", "yvar": "weight",
            "xvar": "length", "options": {}}


#: No row: the columns the layer reads, empty.
_EMPTY = pd.DataFrame({"mpg": pd.Series([], dtype=float),
                       "weight": pd.Series([], dtype=float),
                       "length": pd.Series([], dtype=float)})


def _figs(mode, tmp_path, plots):
    spec = tp._spec(plots, {"formats": {}})
    return bg._figs(mode, tmp_path, spec, _EMPTY)


from common_helpers import _bars  # noqa: E402,F401


class TestAnEmptyContour:

    @pytest.mark.parametrize("mode", _MODES)
    def test_no_rows_draws(self, mode, tmp_path):
        figs, _notes = _figs(mode, tmp_path, [_plot()])
        assert len(figs) == 1
        assert [r for r in figs[0].renderers
                if type(r).__name__ == "ContourRenderer"]

    @pytest.mark.parametrize("mode", _MODES)
    def test_the_key_is_titled_and_empty(self, mode, tmp_path):
        figs, _notes = _figs(mode, tmp_path, [_plot()])
        [cb] = _bars(figs[0])
        assert cb.title == "mpg"
        assert list(cb.ticker.ticks) == []
        # Flipped (WP-42 CV-3): dash's colour key was a ColorBar; twoway
        # draws swatches beside a z axis (CV-3): the empty key has no
        # swatch, only its axis line and title.
        assert cb.levels == [] and cb.colours == []

    @pytest.mark.parametrize("mode", _MODES)
    def test_contourline_no_rows_draws(self, mode, tmp_path):
        figs, _notes = _figs(mode, tmp_path, [_plot("contourline")])
        assert len(figs) == 1
        assert not _bars(figs[0])


class TestTheCheckIsWired:


    def test_graph_keys_are_read_after_the_plots(self):
        body = _program_body(_ado(), "_dash_zero_obs_check")
        reads = re.findall(r"_dash_json_get_str\(([^\n]*)", body)
        graph = [r for r in reads
                 if re.search(r'"(qual_col|qual_col_total|by)"', r)
                 and "`zr'" not in r]
        assert len(graph) == 3
        for r in graph:
            assert r.startswith("substr(") and "`zp' + 1" in r, r
        assert "_dash_zo_records(" in body


    def test_the_flag_is_dropped_before_each_segment(self):
        body = _program_body(_ado(), "_dash_plot")
        lines = body.splitlines()
        calls = [i for i, ln in enumerate(lines)
                 if "_dash_process_segment `" in ln]
        assert len(calls) == 1
        i = calls[0]
        assert lines[i].strip().startswith(
            "capture noisily _dash_process_segment ")
        assert lines[i - 1].strip() == "capture macro drop dash__zo"
