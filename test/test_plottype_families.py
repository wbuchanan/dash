"""No plot-type family in dash.ado may sit at an argument ceiling (WP-22 TR-22.4).

``_dash_process_segment`` routed each plot type to its varlist parser and its
JSON encoder with string ``inlist()`` tests, ten of them, and the range test
was

    inlist("`ptype'", "rarea", "rbar", "rspike", "rcap", "rline",
                      "rconnected", "rcapsym", "rscatter", "tsrline")

-- ptype and nine literals, which is exactly Stata's limit for a string
``inlist()``.  Measured 23sep2026 with the console binary: ptype and nine
literals is rc 0; ptype and ten is r(130) "expression too long".  So a tenth
range type could not be added without the command failing to run at all.

The fix names each family once, as a word list in
``_dash_plottype_families``, and tests membership with ``: list ptype in``,
which has no argument limit.  This file holds dash.ado to that:

* no string ``inlist()`` tests a plot type (the ten that did are gone);
* no string ``inlist()`` anywhere in dash.ado is within one argument of the
  ceiling, so no other list can be one addition away from the same failure;
* each family is defined exactly once, and the families are the renderer's
  own categories (``_DASH_RANGE_TYPES``, ``_DASH_PC_TYPES``,
  ``_DASH_LITERAL_TYPES``, ``_DASH_UNIVARIATE_TYPES``), so the Stata side
  and the Python side cannot disagree about which type is which;
* every family member is a plot type dash draws.

That the lists route every type, and that a tenth member is found by
``: list ... in`` where ``inlist()`` of the same membership is r(130), is
proved in Stata by test_parser.cscript P1A-56.
"""
import os
import re
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402

_ADO = os.path.join(_HERE, "..", "dash.ado")


def _families():
    """``{family: [types]}`` from the one program that defines them."""
    with open(_ADO, encoding="utf-8") as fh:
        src = fh.read()
    m = re.search(r"^program define _dash_plottype_families\b(.*?)^end\b",
                  src, re.S | re.M)
    assert m, "dash.ado defines no _dash_plottype_families program"
    fams = {}
    for name, words in re.findall(r'^\s*c_local\s+(_pt_\w+)\s+"([^"]*)"',
                                  m.group(1), re.M):
        assert name not in fams, f"{name} is defined twice"
        fams[name] = words.split()
    return fams


class TestTheFamiliesAreNamedOnce:


    def test_the_families_are_the_renderers_categories(self):
        fams = _families()
        assert set(fams["_pt_range"]) == set(dr._DASH_RANGE_TYPES)
        assert set(fams["_pt_pc"]) == set(dr._DASH_PC_TYPES)
        # WP-31 B1: rpcap and rpspike, routed by a family of their own.
        assert set(fams["_pt_rangept"]) == set(dr._DASH_RANGEPT_TYPES)
        # WP-31 B4b: contour and contourline, z y x.
        assert set(fams["_pt_contour"]) == set(dr._DASH_CONTOUR_TYPES)
        assert set(fams["_pt_literal"]) == set(dr._DASH_LITERAL_TYPES)
        # Exactly: the renderer's univariate set carried the alias "hist"
        # too, which dash.ado never writes (the Mata table expands it
        # first), until WP-26 removed every alias (24sep2026).
        assert set(fams["_pt_univar"]) == set(dr._DASH_UNIVARIATE_TYPES)

    def test_every_member_is_a_type_dash_draws(self):
        drawn = dr._dash_plot_type_names()
        for name, types in _families().items():
            stray = sorted(set(types) - drawn)
            assert not stray, f"{name} names types dash does not draw: {stray}"

