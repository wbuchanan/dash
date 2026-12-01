"""The served application's tests of test_lpolyci_band.py.

Split from test_lpolyci_band.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_lpolyci_band.py.
"""
import pytest  # noqa: F401

import test_lpolyci_band as _src
from split_helpers import helpers_of
from test_lpolyci_band import (  # noqa: F401
    _arr, _band_of, _case, _check_band, _df, _sample, _spec_of, dr,
    exec_app, np, tl, warnings)

pytestmark = pytest.mark.batch


class TestSources(helpers_of(_src.TestSources)):
    def test_a_served_refit_that_empties_a_panel_warns_nothing(self, tmp_path):
        c = _case("a_d0_bw500_pw800")
        spec = _spec_of(c)
        spec["graphs"][0]["graph_options"]["by"] = "foreign"
        spec["graphs"][0]["options"]["by"] = "foreign"
        spec["build_options"]["filter"] = "foreign, type(dropdown)"
        doc, _w, _ap = tl._served_doc(tmp_path, spec, _df("auto"))
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            tl._move_to(doc, "Foreign")
        assert not [str(m.message) for m in caught if "redrew" in str(m.message)]

    # Parametrized over both formats: written in test_lpolyci_band.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_band_joins_across_a_missing_ci = _src.TestSources.test_the_band_joins_across_a_missing_ci
    test_the_empty_branch_keeps_line_styling = _src.TestSources.test_the_empty_branch_keeps_line_styling
    test_three_sources_drawn_or_empty = _src.TestSources.test_three_sources_drawn_or_empty


class TestServedRefit(helpers_of(_src.TestServedRefit)):
    def test_a_move_to_foreign_redraws_statas_band(self, tmp_path):
        c = _case("a_d0_foreign_bw400_pw600")
        spec = _spec_of(dict(c, cond="1"))
        spec["build_options"]["filter"] = "foreign, type(dropdown)"
        doc, _w, _ap = tl._served_doc(tmp_path, spec, _df("auto"))
        tl._move_to(doc, "Foreign")
        bx, lo, hi = _band_of(tl._doc_sources(doc))
        gy = _arr(c["gy"])
        _check_band(c, bx, lo, hi, lambda j: 1e-8 * max(1.0, abs(gy[j])))


class TestHostileValues(helpers_of(_src.TestHostileValues)):
    def test_a_bad_spec_value_is_noted_once_across_moves(self, tmp_path):
        c = _case("a_d1_bw500_pw800")
        spec = _spec_of(c, {"pwidth": "abc"})
        spec["build_options"]["filter"] = "foreign, type(dropdown)"
        doc, built, _ap = tl._served_doc(tmp_path, spec, _df("auto"))
        notes = [n for n in built if "pwidth" in n]
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            for lab in ("Foreign", "Domestic", "Foreign"):
                tl._move_to(doc, lab)
        notes += [str(m.message) for m in caught if "pwidth" in str(m.message)]
        assert len(notes) == 1, notes

    # Parametrized over both formats: written in test_lpolyci_band.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_hostile_spec_values = _src.TestHostileValues.test_hostile_spec_values


class TestTheServedAppCarriesTheBandHelpers(helpers_of(_src.TestTheServedAppCarriesTheBandHelpers)):
    def test_names_defined(self, tmp_path):
        c = _case("a_d1_bw500_pw800")
        _doc, _w, ap = tl._served_doc(tmp_path, _spec_of(c), _df("auto"))
        text = open(ap).read()
        # the band's rules are the page's (ARCH-4 option B): the app
        # carries their callers and the engine
        for s in ("def _lpoly_se(", "def _dash_invnormal(", "def _dash_js("):
            assert s in text, s
        ns = {"__name__": "_lpci_exec"}
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            exec_app(text, ap, ns)
        x, y, _ = _sample(c)
        gx = _arr(c["gx"])
        a = ns["_lpoly_se"](x, y, gx, 500.0, 800.0, 1, "epanechnikov")
        b = dr._lpoly_se(x, y, gx, 500.0, 800.0, 1, "epanechnikov")
        np.testing.assert_array_equal(a, b)


class TestFewObservations(helpers_of(_src.TestFewObservations)):
    # Parametrized over both formats: written in test_lpolyci_band.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bwidth_1000_draws_statas_smooth_and_no_band = _src.TestFewObservations.test_bwidth_1000_draws_statas_smooth_and_no_band


class TestLegendKey(helpers_of(_src.TestLegendKey)):
    # Parametrized over both formats: written in test_lpolyci_band.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_key_reads_the_level_the_band_is_drawn_at = _src.TestLegendKey.test_the_key_reads_the_level_the_band_is_drawn_at


class TestTheBandIsStatas(helpers_of(_src.TestTheBandIsStatas)):
    # Parametrized over both formats: written in test_lpolyci_band.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_at_default_bandwidths = _src.TestTheBandIsStatas.test_at_default_bandwidths
    test_at_given_bandwidths = _src.TestTheBandIsStatas.test_at_given_bandwidths
