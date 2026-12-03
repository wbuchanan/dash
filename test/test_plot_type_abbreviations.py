"""WP-31 A2: dash takes twoway's plot-type spellings and nothing shorter.

twoway reads its plot types with one declaration (twowaygraph_g.class,
program _unab_cmd): `syntax [, SCatter LIne CONnected HISTogram RSCatter
RLine RCONnected MBANDs FN FUNction *]'.  Those eight minimums, mbands and
fn are the only spellings it takes short of a type's full name; every other
word is "<word> is not a twoway plot type", r(198).  Measured 13oct2026
(test/fixtures/bare_prefix_truth.json, scripts/extract_bare_prefix_truth.do):
ar ba sp lfi qfi low lpo fp kde dr tsl tsrl msp are each refused so, and
dash took all thirteen as the type they began (DISCOVERY Q28).

The behaviour is pinned by test/test_parser.cscript U08-5/U08-6,
test/test_help_claims_1.cscript HC1-07/HC1-08 and test_wp31_truth.cscript
U08-1/U08-2; this file reads the table and the refusal from the source.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MATA = os.path.join(ROOT, "dash_parse.mata")
ADO = os.path.join(ROOT, "dash.ado")
FIXTURE = os.path.join(HERE, "fixtures", "bare_prefix_truth.json")

#: twoway's minimums (_unab_cmd); every other type is its full name only.
TWOWAY_MINIMUMS = {"scatter": "sc", "line": "li", "connected": "con",
                   "histogram": "hist", "rscatter": "rsc", "rline": "rl",
                   "rconnected": "rcon", "function": "fun"}

EXTRAS = ("ar", "ba", "sp", "lfi", "qfi", "low", "lpo", "fp", "kde", "dr",
          "tsl", "tsrl", "msp")


from common_helpers import _read  # noqa: E402,F401


def _table():
    """[(full, minimum), ...] of _dash_expand_plottype_str, in order."""
    src = _read(MATA)
    k = src.index("string scalar _dash_expand_plottype_str")
    block = src[k:src.index("\n}\n", k)]
    return re.findall(r'\("([a-z]+)","([a-z]+)"\)', block), block


class TestTheFixture:
    def test_bare_prefix_is_stamped(self):
        with open(FIXTURE, encoding="utf-8") as fh:
            d = json.load(fh)
        assert sorted(d) == ["_meta", "bare", "extras", "mla", "twoways"]
        assert sorted(d["_meta"]) == ["born_date", "dash_commit",
                                      "extracted", "source",
                                      "stata_version"]
        assert d["_meta"]["source"] == "scripts/extract_bare_prefix_truth.do"
        assert sorted(d["extras"]) == sorted(EXTRAS)
        for w, r in d["extras"].items():
            assert r["rc"] == 198, (w, r)
            assert r["message"] == w + " is not a twoway plot type", (w, r)
        assert sorted(d["twoways"]) == sorted(
            list(TWOWAY_MINIMUMS.values()) + ["mbands", "fn"])
        assert all(r["rc"] == 0 for r in d["twoways"].values())


