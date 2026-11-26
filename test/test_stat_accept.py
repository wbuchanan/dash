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

from test_abbreviations import _program_body  # noqa: E402

_ROOT = os.path.join(_HERE, "..")
_ADO = os.path.join(_ROOT, "dash.ado")
_MATA = os.path.join(_ROOT, "dash_parse.mata")
_FIX = os.path.join(_HERE, "fixtures", "stat_accept_truth.json")


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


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


class TestTheFold:
    def test_fold_is_defined_and_called_before_the_refusal(self):
        """_dash_fold_stat_words runs after _dash_refuse_unbound and before
        _dash_refuse_unknown (which would refuse m): _dash_refuse_unbound
        parses the list again whenever the catch-all holds another word,
        which would put m back.  It runs again directly after
        _dash_opts_repeats, because _dash_refuse_unknown,
        _dash_refuse_foreign and _dash_opts_repeats parse the list again,
        which clears what the first call wrote."""
        src = _read(_ADO)
        body = _program_body(src, "_dash_fold_stat_words")
        assert body is not None, "_dash_fold_stat_words is not defined"
        assert re.search(r"^\s*version 19\s*$", body, re.M), body[:200]
        seg = ado_reads.inlined(src, "_dash_process_segment")
        lines = [ln.strip() for ln in seg.splitlines()]

        def at(pred):
            return [i for i, ln in enumerate(lines) if pred(ln)]

        call = at(lambda ln: ln.startswith("_dash_fold_stat_words "))
        unbound = at(lambda ln: ln.startswith("_dash_refuse_unbound "))
        # The full list's refusal; 35-07 (WP-35 DT-15) adds one on the words
        # typed before a refused dash-only word, inside its own branch.
        unknown = at(lambda ln: ln.startswith("_dash_refuse_unknown ")
                     and "macval(opts_raw)" in ln)
        rep = at(lambda ln: ln.startswith("_dash_opts_repeats "))
        assert len(call) == 2 and len(unbound) == 1 and len(unknown) == 1, (
            call, unbound, unknown)
        assert unbound[0] < call[0] < unknown[0], (unbound, call, unknown)
        assert len(rep) == 1, rep
        rest = [ln for ln in lines[rep[0] + 1:call[1]] if not ln.startswith("//")]
        assert call[1] > rep[0] and rest == [], (rep, call, rest)


class TestDeclarations:
    def test_bwidth_minimum_is_bwi(self):
        """syn:SD-5: each bandwidth type's parse class declares BWidth, and
        twoway draws bwi() as bwidth() (stat_accept_truth.json bwi.<type>);
        the plot parser declares BWIdth, and bw() stays the exact BW()."""
        d = _truth()
        for t in ("lowess", "kdensity", "lpoly", "lpolyci"):
            assert d["bwi." + t]["rc"] == 0, t
            assert _rows(d["bwi." + t]) == _rows(d["bwidth." + t]), t
        body = _program_body(_read(_ADO), "_dash_parse_plot_opts")
        assert re.search(r"\bBWIdth\(string\)", body), "BWIdth not declared"
        assert not re.search(r"\bBWIDth\(", body)
        assert re.search(r"\bBW\(string\)", body)


class TestTheTakesTable:
    def test_no_subchar_row(self):
        """stat:PT-6: subchar() is read (_dash_label_split), so the
        generated table of words twoway takes and dash leaves to its
        catch-all holds no subchar row; twoway draws subchar(t)'s t^2 as
        x^2 (stat_accept_truth.json subchar.ok)."""
        d = _truth()
        assert d["subchar.ok"]["serset"]["__000000"] == [0.0, 0.25, 1.0,
                                                          2.25, 4.0]
        assert d["subchar.twice"]["serset"] == d["subchar.ok"]["serset"]
        assert (d["subchar.bad"]["rc"], d["subchar.bad"]["message"]) == (
            198, "1t invalid name")
        assert d["subchar.order"]["message"] == "option bogus not allowed"
        assert '("subchar",' not in _read(_MATA)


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
        from test_fit_options import _layer
        from test_server_layer_defects import plot_for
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


class TestTheRecast:
    def test_only_type_in_full_is_refused(self):
        """syn:SD-7: twoway's ci parsers declare TYPE in capitals, so only
        type() in full is refused; ty(line) draws ciplot(line)'s SVG
        (stat_accept_truth.json).  _dash_fold_stat_words reads the typed
        spelling and moves any shorter one to ciplot() before
        _dash_recast_opt refuses what is left."""
        d = _truth()
        for t in ("lfitci", "qfitci", "fpfitci", "lpolyci"):
            assert d["ty." + t]["rc"] == 0, t
            assert d["ty." + t]["svg_md5"] == d["ciplot." + t]["svg_md5"], t
            assert (d["type." + t]["rc"], d["type." + t]["message"]) == (
                198, "type() option not allowed"), t
        body = _program_body(_read(_ADO), "_dash_fold_stat_words")
        assert body is not None
        assert re.search(r'_fsw_tn\b.*!= "type"', body), (
            "the fold does not read type()'s typed spelling")


class TestTheNRule:
    def test_the_measured_rule(self):
        """stat:PT-9: twoway's whole n() rule on the fit types
        (stat_accept_truth.json nr.<type>.<v>): on lfit, qfit, lfitci and
        qfitci an integer from 1 up draws that many points (no upper
        bound), 0 and one below minus the dataset's observations (74) are
        "'<n>' invalid observation number", one from -1 to -74 is an empty
        fit; fpfitci takes any integer; a number that is no integer, or
        missing, is "option n() not allowed" on all five, r(198).  dash's
        rule table holds no bound for these types: _dash_fold_stat_words
        gives twoway's refusals."""
        d = _truth()
        for t in ("lfit", "qfit", "lfitci", "qfitci"):
            for v in ("-5", "-2"):
                assert d["nr.%s.%s" % (t, v)]["rc"] == 0, (t, v)
                assert len(d["nr.%s.%s" % (t, v)]["serset"]["weight"]) == 0
            for v in ("1", "2", "10000", "10001", "100000", "1e3"):
                assert d["nr.%s.%s" % (t, v)]["rc"] == 0, (t, v)
            for v in ("-100", "-1000000"):
                assert (d["nr.%s.%s" % (t, v)]["rc"],
                        d["nr.%s.%s" % (t, v)]["message"]) == (
                    198, "'%s' invalid observation number" % v), (t, v)
            for v in ("2.5", "-1.5", "."):
                assert d["nr.%s.%s" % (t, v)]["message"] == \
                    "option n() not allowed", (t, v)
        for v in ("-1000000", "-5", "1", "100000", "1e3"):
            assert d["nr.fpfitci." + v]["rc"] == 0, v
        for v in ("2.5", "-1.5", "."):
            assert d["nr.fpfitci." + v]["message"] == "option n() not allowed"
        src = _read(_ADO)
        rules = _program_body(src, "_dash_option_rules")
        assert "n=int@lfit|qfit|lfitci|qfitci" in rules
        assert "n=int@fpfitci" in rules
        body = _program_body(src, "_dash_fold_stat_words")
        assert "c(N)" in body and '_fsw_n0 "obs"' in body
        assert '_fsw_n0 "bad"' in body
        seg = ado_reads.inlined(src, "_dash_process_segment")
        assert "' invalid observation number\")" in seg
        assert 'display as error "option n() not allowed"' in seg
