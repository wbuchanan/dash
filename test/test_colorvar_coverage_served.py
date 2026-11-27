"""The served application's tests of test_colorvar_coverage.py.

Split from test_colorvar_coverage.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colorvar_coverage.py.
"""
import pytest  # noqa: F401

import test_colorvar_coverage as _src
from split_helpers import helpers_of
from test_colorvar_coverage import (  # noqa: F401
    JIT_TYPES, _JIT, _fig, _markers, np, tmp)


class TestJitterFourTypes(helpers_of(_src.TestJitterFourTypes)):
    @pytest.mark.parametrize("ptype", JIT_TYPES)
    def test_seeded(self, tmp, ptype):
        a = _markers(_fig(tmp, "saved", ptype, _JIT))
        b = _markers(_fig(tmp, "served", ptype, _JIT))
        assert len(a) == len(b)
        for (xa, ya), (xb, yb) in zip(a, b):
            assert np.allclose(xa, xb) and np.allclose(ya, yb)

    # Parametrized over both formats: written in test_colorvar_coverage.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_labels_stay_at_the_data = _src.TestJitterFourTypes.test_labels_stay_at_the_data
    test_moves = _src.TestJitterFourTypes.test_moves
    test_spine_unjittered = _src.TestJitterFourTypes.test_spine_unjittered


class TestArrowHeads(helpers_of(_src.TestArrowHeads)):
    # Parametrized over both formats: written in test_colorvar_coverage.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_heads_take_the_shaft_colours = _src.TestArrowHeads.test_heads_take_the_shaft_colours


class TestEveryColouredType(helpers_of(_src.TestEveryColouredType)):
    # Parametrized over both formats: written in test_colorvar_coverage.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_discrete_key_on_bars = _src.TestEveryColouredType.test_a_discrete_key_on_bars
    test_coloured = _src.TestEveryColouredType.test_coloured
    test_every_part_is_coloured = _src.TestEveryColouredType.test_every_part_is_coloured
    test_one_key = _src.TestEveryColouredType.test_one_key


class TestLinePerLevel(helpers_of(_src.TestLinePerLevel)):
    # Parametrized over both formats: written in test_colorvar_coverage.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_connected_line_and_markers = _src.TestLinePerLevel.test_connected_line_and_markers
    test_each_line_is_one_level = _src.TestLinePerLevel.test_each_line_is_one_level


class TestSilentTypes(helpers_of(_src.TestSilentTypes)):
    # Parametrized over both formats: written in test_colorvar_coverage.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_nothing_drawn_nothing_said = _src.TestSilentTypes.test_nothing_drawn_nothing_said


class TestTooltips(helpers_of(_src.TestTooltips)):
    # Parametrized over both formats: written in test_colorvar_coverage.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_colour_column = _src.TestTooltips.test_no_colour_column
