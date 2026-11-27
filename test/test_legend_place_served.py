"""The served application's tests of test_legend_place.py.

Split from test_legend_place.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_place.py.
"""
import pytest  # noqa: F401

from test_legend_place import (  # noqa: F401
    MODES, TRUTH, _by_cell_sig)

pytestmark = pytest.mark.batch


def test_cols_inside_by():
    """by(, legend(cols(1))): twoway draws by()'s two keys in one row, as
    without cols() (legend_place_truth.json by_scale_0 against by_default:
    the same regions and key texts, nothing noted); dash's by() cell is
    the same in both modes, two columns in one row."""
    for k in ("regions", "key_texts", "log"):
        assert TRUTH["by_scale_0"][k] == TRUTH["by_default"][k], k
    for mode in MODES:
        got, notes = _by_cell_sig(mode, "foreign, legend(cols(1))", "")
        assert got == _by_cell_sig(mode, "foreign", "")[0]
        assert got[4:6] == (2, 1), got[4:6]
        assert notes == []
