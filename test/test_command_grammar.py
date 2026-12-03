"""
test_command_grammar.py -- the command grammar dash reads before any
option, held to twoway's (WP-35 section 35-09).

test/fixtures/command_grammar_truth.json (scripts/
extract_command_grammar_truth.do) records twoway's answers: a plot-type
word with a capital letter, the graph with no plot and its axis options,
a bare plot after a parenthesised group, and || inside one group.  The
refusals are certified in test/test_parser.cscript (Q3509-2, -3, -5, -7,
-9), the drawings in test/test_wp35_truth.cscript (S09 blocks).
"""
import json
import os
import re
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.join(_HERE, "..")

with open(os.path.join(_HERE, "fixtures", "command_grammar_truth.json"),
          encoding="utf-8") as _fh:
    _T = json.load(_fh)


from common_helpers import _repo_read as _read  # noqa: E402,F401


class TestTheFixture:

    def test_readings(self):
        """The readings each section-35-09 rule rests on."""
        assert _T["_meta"]["source"] == \
            "scripts/extract_command_grammar_truth.do"
        assert (_T["case.Sc"]["rc"], _T["case.Sc"]["message"]) == (
            198, "Sc is not a twoway plot type")
        assert _T["case.Sc"]["lc_rc"] == 0
        assert _T["empty.svg.title"]["rc"] == 0
        assert _T["empty.svg.title"]["lines"] == 0
        assert _T["empty.svg.title"]["texts"] == ["T"]
        assert (_T["empty.xlabel_1_2"]["rc"],
                _T["empty.xlabel_1_2"]["message"]) == (
            198, "xlabels(1 2) not allowed, xaxis1 does not exist")
        assert (_T["group.bare_after"]["rc"],
                _T["group.bare_after"]["nplots"]) == (0, 2)
        assert _T["inner.bare"]["rc"] == 0
        assert _T["inner.piece_comma"]["message"] == "option | not allowed"
        assert (_T["generic.nosuchtype"]["rc"],
                _T["generic.nosuchtype"]["message"]) == (
            198, "nosuchtype is not a twoway plot type")


def _figures(tmp_path, mode, title=""):
    """The figures one mode draws for a graph with no plot
    (test_bare_dash.py's reader)."""
    sys.path.insert(0, _HERE)
    from bare_dash_helpers import _figures as _bare_figures
    return _bare_figures(tmp_path, mode, title=title)


class TestEmpty:

    @pytest.mark.parametrize("mode", ["saved", "served"])
    def test_no_axis_visible(self, tmp_path, mode):
        """twoway, title(T) draws no axis, tick, label or grid
        (command_grammar_truth.json empty.svg.title: no <line>, the text
        T alone); both modes draw the figure with every axis and grid
        hidden, and the title (plot:PT-4)."""
        from bokeh.models import Axis, Grid
        figs = _figures(tmp_path, mode, title="T")
        assert len(figs) == 1, figs
        f = figs[0]
        axes = list(f.select({"type": Axis}))
        grids = list(f.select({"type": Grid}))
        assert axes and grids, (axes, grids)
        assert [a for a in axes if a.visible] == []
        assert [g for g in grids if g.visible] == []
        assert f.title is not None and f.title.text == "T"
        assert _T["empty.svg.title"]["lines"] == 0


