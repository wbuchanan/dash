"""The served application's tests of test_lpoly_rot.py.

Split from test_lpoly_rot.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_lpoly_rot.py.
"""
import pytest  # noqa: F401

import test_lpoly_rot as _src
from split_helpers import helpers_of

from test_lpoly_rot import (  # noqa: F401
    _auto_df, _plot, _row, _sample, _served_doc, _spec, dr, exec_app,
    warnings)


class TestTheServedAppCarriesTheRule:
    def test_the_app_defines_the_new_helpers_and_constants(self, tmp_path):
        _doc, _w, ap = _served_doc(tmp_path, _spec([_plot()]), _auto_df())
        text = open(ap).read()
        for s in ("def _stata_invsym_keep(", "def _lpoly_rot_constant(",
                  "def _lpoly_rot_detail(", "def _lpoly_rot_float(",
                  "def _lpoly_kept_columns(", "_LPOLY_ROT_GRID =",
                  "_LPOLY_ROT_CONSTANTS ="):
            assert s in text, s
        assert "\n_LPOLY_ROT_C =" not in text and not text.startswith("_LPOLY_ROT_C =")
        assert not [ln for ln in text.splitlines() if ln.startswith("Fraction(")
                    or (ln and not ln[0].isspace() and "= Fraction(" in ln)]
        ns = {"__name__": "_lprot_exec"}
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            exec_app(text, ap, ns)
        r = _row("auto-mpg-weight--biweight-d2-n74")
        x, y, _ = _sample(r)
        h = ns["GlyphMapper"]._default_lpoly_bwidth(x, y, None, 2, "biweight")
        # The served rule is the saved one, bit for bit; against Stata the
        # row's own tier holds (degree 2: 5e-5; measured 2.3e-6, section 11
        # Evidence "auto mpg weight 2.3e-6").
        assert h == dr.GlyphMapper._default_lpoly_bwidth(x, y, None, 2,
                                                         "biweight")
        assert abs(h / 302.44936813331043 - 1) <= r["tol"]


class TestMapLpolyUsesTheRule(helpers_of(_src.TestMapLpolyUsesTheRule)):
    # Parametrized over both formats: written in test_lpoly_rot.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_missing_bandwidth_draws_a_zero_line = _src.TestMapLpolyUsesTheRule.test_a_missing_bandwidth_draws_a_zero_line
    test_by_panels_use_their_own_bandwidth = _src.TestMapLpolyUsesTheRule.test_by_panels_use_their_own_bandwidth


class TestRotDegenerate(helpers_of(_src.TestRotDegenerate)):
    # Parametrized over both formats: written in test_lpoly_rot.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_x_of_zeros_and_ones_draws_a_line_at_zero = _src.TestRotDegenerate.test_x_of_zeros_and_ones_draws_a_line_at_zero
