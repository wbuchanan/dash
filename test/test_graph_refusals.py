"""Graph-wide refusals in twoway's words (WP-35 section 35-06).

twoway refuses two omit options anywhere in one command, aspectratio()
with xoverhangs or yoverhangs, a maxaxes() that is no integer or below an
axis a layer asks for, a title with notitling, and factor-variable
notation in by(), colorvar() and mlabel(); it reads fxsiz() and fysiz()
as fxsize() and fysize() (test/fixtures/graph_refusal_truth.json, written
by scripts/extract_graph_refusal_truth.do).

No pytest runs Stata: these pin the fixture's readings and the code's
shape.  The Q3506 cases of test_option_validation.cscript,
test_twoway_option_parity.cscript, test_varlist_expansion.cscript and
test_wp35_truth.cscript's S06 block compare dash's rc and first line with
the fixture's on the one-line and the named route.
"""
import json
import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

from abbreviations_helpers import _program_body  # noqa: E402

_ROOT = os.path.join(_HERE, "..")
_ADO = os.path.join(_ROOT, "dash.ado")
_MATA = os.path.join(_ROOT, "dash_parse.mata")
_FIX = os.path.join(_HERE, "fixtures", "graph_refusal_truth.json")


from common_helpers import _read  # noqa: E402,F401


def _fix():
    with open(_FIX, encoding="utf-8") as fh:
        return json.load(fh)


def _needed():
    body = _program_body(_read(_ADO), "_dash_require_mata")
    return body[body.index("local _needed"):body.index("local _missing")]


class TestTheFixture:
    def test_readings(self):
        f = _fix()
        for k in ("stata_version", "born_date", "dash_commit", "extracted",
                  "source"):
            assert f["_meta"][k], k
        assert f["_meta"]["source"] == "scripts/extract_graph_refusal_truth.do"
        om = f["omit.omitanymiss_omitallmiss"]
        assert (om["rc"], om["first"]) == (
            198, "option omitanymissomitallmiss not allowed")
        # The words in twoway's fixed order, distinct, whatever was typed.
        assert f["omit.reversed"]["first"] == om["first"]
        assert f["omit.two_lists"]["first"] == om["first"]
        assert f["omit.twice"]["first"] == "option omitanymiss not allowed"
        assert f["omit.alone"]["rc"] == 0
        assert f["maxaxes.1_y2"]["rc"] == 125
        assert f["notitling.title"]["rc"] == 4018
        assert f["fv.by_i_foreign"]["rc"] == 101


from common_helpers import _help  # noqa: E402,F401


def _between(text, a, b):
    i = text.index(a)
    return text[i:text.index(b, i + len(a))]


class TestContourLeniency:
    """syn:SD-22 (ruling D54): twoway's contour with levels() ignores an
    option it does not know; dash keeps refusing it, and the help says so."""

    def test_the_fixture_shows_twoways_leniency(self):
        f = _fix()
        for t in ("contour", "contourline"):
            assert f[t + ".levels_bogus"]["rc"] == 0, t
            assert (f[t + ".bogus"]["rc"], f[t + ".bogus"]["first"]) == (
                198, "option bogus() not allowed"), t
        assert f["contour.levels_region"]["rc"] == 0

