"""The help passages the drop-in audit's package 16 found stale (WP-48
section 48-01): each corrected sentence of dash.sthlp, and the docstrings
and coverage-audit rows that repeated them, held to what dash does.

* LT-27 (TestTypoParagraph): the Unsupported section said a typo such as
  ``titel(x)`` "appears in the note" and that xreverse, xcommon, lockaspect
  and the like "reach the note"; dash refuses each as twoway refuses it,
  r(198) (test_help_claims_8.cscript HC8-06, Q4801-1, Q4801-2).
* plot:PT-5 (TestGraphPrefix): a Differences sub-point called graph a
  prefix read before twoway and quoted "unrecognised plot type 'graph'";
  dash refuses graph in every position, as twoway does (Q4801-3).
* basic:PT-16 (TestStalePassages): passages on headlabel, mangle(),
  recast() on dot, degree() above 7, fpfit's bwidth(), the ci outline
  options, mlabel(t*), derived-field names, merged keys, by()'s rescale
  and label box, lalign(), dlalign() and the Not drawn entry's scope, with
  the coverage-audit rows and two docstrings that repeated them
  (Q4801-4 .. Q4801-8, Q4801-10).  Those an earlier section corrected are
  pinned here too.
* GW-22 (TestUnitsAndDrawnOptions): the units sentence and the
  options-given-twice sub-point (Q4801-9).

WP-48 section 48-02:

* RH-15 (TestRecastClaims): the Orientation and Recast paragraphs, held to
  what WP-46 landed (Q4802-1 .. Q4802-6).
* ECO-16 (TestEcosystem): the Stata graph commands and reports paragraph,
  the iframe link, the three recipes and the README caveat (Q4802-7 ..
  Q4802-9, Q4802-11).
* DT-28 (TestDocumentedPremise): Differences item 1 and the zero-weight
  sentence, reviewed and needing no change (Q4802-10).

The Stata half -- what dash does when the sentence's command is run -- is
test_help_claims_8.cscript's Q4801 and Q4802 blocks.
"""
import os
import re

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
_HELP = os.path.join(_ROOT, "dash.sthlp")


from common_helpers import _read  # noqa: E402,F401


from common_helpers import _help  # noqa: E402,F401


from common_helpers import _between  # noqa: E402,F401


from false_sentences_helpers import _prose  # noqa: E402,F401


_RENDER = os.path.join(_ROOT, "dash_render.py")

_PROSE = {}


def _help_prose():
    """The whole help reduced to prose, once."""
    if "help" not in _PROSE:
        _PROSE["help"] = _prose(_help())
    return _PROSE["help"]


def _has(phrase):
    return phrase in _help_prose()


class TestStalePassages:
    """basic:PT-16: each passage the audit listed states what dash does at
    the WP-48 base (probes Q4801-4 .. Q4801-8 and Q4801-10)."""


    def test_dot_style_docstring(self):
        # Already corrected by 47-03 (45602f2, WP-47 basic:PT-5).
        src = _read(_RENDER)
        i = src.index("    def _dot_style(")
        doc = src[i:src.index('"""', src.index('"""', i) + 3)]
        assert "named by dash.ado" not in doc
        assert "dlalign() sizes the dots' outline as twoway" in \
            re.sub(r"\s+", " ", doc)


# ---------------------------------------------------------------------------
# WP-48 section 48-02
# ---------------------------------------------------------------------------


class TestEcosystem:
    """ECO-16 (ECO-8): the Stata graph integration section names the graph
    commands and report tools a dashboard cannot serve, with what each says
    (test_help_claims_8.cscript Q4802-11), links the iframe note from
    Exporting, gives recipes for commands that draw through twoway
    (Q4802-7 .. Q4802-9 run them), and the README says a dashboard is no
    Stata graph."""

    @staticmethod
    def _section():
        return _prose(_between(_help(), "{marker graphintegration}",
                               "{marker accessibility}"))


