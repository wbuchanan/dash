"""Statistical-type options twoway accepts (WP-35 section 35-03).

twoway reads lowess m as mean (twoway_lowess_parse.class declares Mean)
and the other spellings and edge values of the statistical types this
section takes (test/fixtures/stat_accept_truth.json, written by
scripts/extract_stat_accept_truth.do); dash refused them.

No pytest runs Stata: these pin the fixture's readings and the parser's
declarations and pipeline order.  test_wp35_truth.cscript's S03 blocks
(Q3503-1 ..) show dash taking and drawing what twoway draws.
"""
import json
import os
import re
import sys

import pytest

import ado_reads

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

from abbreviations_helpers import _program_body  # noqa: E402

_ROOT = os.path.join(_HERE, "..")
_ADO = os.path.join(_ROOT, "dash.ado")
_MATA = os.path.join(_ROOT, "dash_parse.mata")
_FIX = os.path.join(_HERE, "fixtures", "stat_accept_truth.json")


from common_helpers import _read  # noqa: E402,F401


def _truth():
    return json.load(open(_FIX, encoding="utf-8"))


def _rows(probe):
    """A probe's serset as its rows, sorted: lowess writes the same
    values in another order from one run to the next."""
    s = probe["serset"]
    return sorted(zip(*[s[k] for k in sorted(s)]),
                  key=lambda r: [(v is not None, v) for v in r])


class TestTheFixture:
    def test_readings(self):
        d = _truth()
        assert sorted(d["_meta"]) == ["born_date", "dash_commit",
                                      "extracted", "source",
                                      "stata_version"]
        assert d["_meta"]["source"] == "scripts/extract_stat_accept_truth.do"
        # stat:PT-7: lowess m draws lowess mean's curve, not the plain one.
        assert d["lowess_m"]["rc"] == 0 and d["lowess_m"]["notes"] == []
        assert _rows(d["lowess_m"]) == _rows(d["lowess_mean"])
        assert _rows(d["lowess_m"]) != _rows(d["lowess_none"])


_EMPTY = {"x": [], "y": [], "nobs": 74}
_EMPTY_CI = {"x": [], "y": [], "lo": [], "hi": [], "nobs": 74}


class TestTheEmptyFit:
    """stat:PT-9: n(-1) on lfit, qfit, lfitci and qfitci is drawn from the
    points twoway's generator makes -- none -- and twoway prints nothing
    (stat_accept_truth.json n.<type>.-1 notes), so neither mode prints
    "drew nothing" for it; stored points with no row and any other n()
    still do."""

    @pytest.mark.parametrize("mode", ["saved", "served"])
    @pytest.mark.parametrize("t", ["lfit", "qfit", "lfitci", "qfitci"])
    def test_no_note_for_n_minus_one(self, mode, t):
        from fit_options_helpers import _layer
        from server_layer_defects_helpers import plot_for
        d = _truth()
        assert d["n.%s.-1" % t]["rc"] == 0 and d["n.%s.-1" % t]["notes"] == []
        pts = _EMPTY_CI if t.endswith("ci") else _EMPTY
        for n in ("-1", "-5"):
            _r, _l, w = _layer(mode, [plot_for("scatter"), plot_for(
                t, {"n": n, "points": dict(pts)})])
            assert not [m for m in w if "drew nothing" in m], (n, w)
        _r, _l, w = _layer(mode, [plot_for("scatter"), plot_for(
            t, {"estopts": "noconstant", "points": dict(pts)})])
        assert [m for m in w if "drew nothing" in m], w


