"""The served application's tests of test_reference_lines.py.

Split from test_reference_lines.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_reference_lines.py.
"""
import pytest  # noqa: F401

import test_reference_lines as _src
from split_helpers import helpers_of

from test_reference_lines import (  # noqa: F401
    _sc, _spec, dr, warnings)


class TestTheServedCopy:
    def test_the_app_carries_the_helpers(self, tmp_path):
        spec = _spec([_sc()], {"scheme": "s2color"}, {"xline": "1/3"})
        from mode_parity_helpers import _write
        _, sp, dp = _write(spec)
        ap = tmp_path / "app.py"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(str(ap))
        src = ap.read_text(encoding="utf-8")
        for name in ("_dash_refline_copies", "_dash_refline_positions",
                     "_dash_refline_tally"):
            assert f"def {name}(" in src, name


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    # Parametrized over both formats: written in test_reference_lines.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_lines_survive = _src.TestAfterAFilterMove.test_lines_survive


class TestDrawing(helpers_of(_src.TestDrawing)):
    # Parametrized over both formats: written in test_reference_lines.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_line_never_widens_an_axis = _src.TestDrawing.test_a_line_never_widens_an_axis
    test_level_and_bulk = _src.TestDrawing.test_level_and_bulk


class TestLalign(helpers_of(_src.TestLalign)):
    # Parametrized over both formats: written in test_reference_lines.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_silent_and_noted = _src.TestLalign.test_silent_and_noted


class TestLstyle(helpers_of(_src.TestLstyle)):
    # Parametrized over both formats: written in test_reference_lines.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_unknown_name_is_noted = _src.TestLstyle.test_an_unknown_name_is_noted
    test_probe = _src.TestLstyle.test_probe


class TestPositions(helpers_of(_src.TestPositions)):
    # Parametrized over both formats: written in test_reference_lines.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestPositions.test_probe


class TestStillNamed(helpers_of(_src.TestStillNamed)):
    # Parametrized over both formats: written in test_reference_lines.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_extent_is_s50s = _src.TestStillNamed.test_extent_is_s50s


class TestTheLimit(helpers_of(_src.TestTheLimit)):
    # Parametrized over both formats: written in test_reference_lines.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_renderer_ceiling = _src.TestTheLimit.test_the_renderer_ceiling
