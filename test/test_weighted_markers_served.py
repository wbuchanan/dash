"""The served application's tests of test_weighted_markers.py.

Split from test_weighted_markers.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_weighted_markers.py.
"""
import pytest  # noqa: F401

import test_weighted_markers as _src
from split_helpers import helpers_of
from test_weighted_markers import (  # noqa: F401
    _base, _markers, _sizes, _want, _wspec, dr, np, os, tp, warnings)


class TestAfterAMove(helpers_of(_src.TestAfterAMove)):
    def test_served(self):
        """The served app sizes the markers from the rows a move keeps."""
        doc, _ = tp._served(_wspec("scatter", filt=self._FILT))
        from bokeh.models import Plot, Select
        ws = [w for w in tp._widgets_of(doc) if isinstance(w, Select)]
        raw = [v for v, lab in ws[0].options if lab == "Foreign"]
        tp._fire(ws[0], raw[0])
        figs = [m for root in doc.roots for m in root.select({"type": Plot})]
        (r,) = _markers(figs)
        kept = tp._DF.loc[tp._DF["foreign"] == 1, "price"]
        want = _want(_base("served", "scatter"), kept)
        assert np.allclose(np.sort(_sizes(r)), want)


class TestTheServedCopy:
    def test_name(self, tmp_path):
        _, sp, dp = tp._write(_wspec("scatter"))
        ap = os.path.join(str(tmp_path), "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            # The sizes are the page's (dash_rescale_wsizes, ARCH-4 5a).
            assert "def _dash_rescale_wsizes(" in fh.read()


class TestBadWeights(helpers_of(_src.TestBadWeights)):
    # Parametrized over both formats: written in test_weighted_markers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_missing = _src.TestBadWeights.test_missing
    test_negative = _src.TestBadWeights.test_negative
    test_none_positive = _src.TestBadWeights.test_none_positive
    test_zero = _src.TestBadWeights.test_zero


class TestEveryMarkerType(helpers_of(_src.TestEveryMarkerType)):
    # Parametrized over both formats: written in test_weighted_markers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_sized = _src.TestEveryMarkerType.test_sized


class TestScatter(helpers_of(_src.TestScatter)):
    # Parametrized over both formats: written in test_weighted_markers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_point_keeps_its_size = _src.TestScatter.test_a_point_keeps_its_size
    test_brushed_copies_carry_the_size = _src.TestScatter.test_brushed_copies_carry_the_size
    test_every_weight_type = _src.TestScatter.test_every_weight_type
    test_marker_labels_keep_one_size = _src.TestScatter.test_marker_labels_keep_one_size
    test_msize_rule = _src.TestScatter.test_msize_rule
    test_size_field = _src.TestScatter.test_size_field


class TestTheMarkerlessTypes(helpers_of(_src.TestTheMarkerlessTypes)):
    # Parametrized over both formats: written in test_weighted_markers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_nothing_sized_nothing_said = _src.TestTheMarkerlessTypes.test_nothing_sized_nothing_said
