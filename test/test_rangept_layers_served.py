"""The served application's tests of test_rangept_layers.py.

Split from test_rangept_layers.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_rangept_layers.py.
"""
import pytest  # noqa: F401

import test_rangept_layers as _src
from split_helpers import helpers_of

from test_rangept_layers import (  # noqa: F401
    _DF, _plot, bg, dr, os, re, warnings)


class TestServedCarries:

    def test_constant_copied(self, tmp_path):
        assert dr._DASH_RANGEPT_TYPES == frozenset({"rpcap", "rpspike"})
        sp, dp = bg._write(tmp_path, bg._spec([_plot("rpcap")]), _DF)
        app = os.path.join(str(tmp_path), "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(app)
        with open(app, encoding="utf-8") as fh:
            src = fh.read()
        assert re.search(r"^_DASH_RANGEPT_TYPES = ", src, re.M)


class TestCapWidthIsMarkerSize(helpers_of(_src.TestCapWidthIsMarkerSize)):
    # Parametrized over both formats: written in test_rangept_layers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_default_and_msize = _src.TestCapWidthIsMarkerSize.test_default_and_msize


class TestHorizontal(helpers_of(_src.TestHorizontal)):
    # Parametrized over both formats: written in test_rangept_layers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_turned = _src.TestHorizontal.test_turned


class TestLegendKey(helpers_of(_src.TestLegendKey)):
    # Parametrized over both formats: written in test_rangept_layers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_one_key_two_renderers = _src.TestLegendKey.test_one_key_two_renderers


class TestMoves(helpers_of(_src.TestMoves)):
    # Parametrized over both formats: written in test_rangept_layers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_rows_follow_the_filter = _src.TestMoves.test_rows_follow_the_filter


class TestRpcapDraws(helpers_of(_src.TestRpcapDraws)):
    # Parametrized over both formats: written in test_rangept_layers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_spike_caps_and_marker = _src.TestRpcapDraws.test_spike_caps_and_marker


class TestRpspikeDraws(helpers_of(_src.TestRpspikeDraws)):
    # Parametrized over both formats: written in test_rangept_layers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_spike_and_marker = _src.TestRpspikeDraws.test_spike_and_marker


class TestTheReaders(helpers_of(_src.TestTheReaders)):
    # Parametrized over both formats: written in test_rangept_layers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_axis_names_and_range = _src.TestTheReaders.test_axis_names_and_range


class TestWeightMeasured(helpers_of(_src.TestWeightMeasured)):
    # Parametrized over both formats: written in test_rangept_layers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_marker_is_sized_and_the_caps_are_not = _src.TestWeightMeasured.test_the_marker_is_sized_and_the_caps_are_not
