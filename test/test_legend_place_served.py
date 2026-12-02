"""The served application's tests of test_legend_place.py.

Split from test_legend_place.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_place.py.
"""
import pytest  # noqa: F401

import test_legend_place as _src
from split_helpers import helpers_of

from legend_place_helpers import _by_cell_sig
from test_legend_place import MODES, TRUTH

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


class TestAllDrawNodraw(helpers_of(_src.TestAllDrawNodraw)):
    # Parametrized over both formats: written in test_legend_place.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_all_keeps_both_texts = _src.TestAllDrawNodraw.test_all_keeps_both_texts
    test_as_twoway = _src.TestAllDrawNodraw.test_as_twoway


class TestByBplacement(helpers_of(_src.TestByBplacement)):
    # Parametrized over both formats: written in test_legend_place.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn_as_without = _src.TestByBplacement.test_drawn_as_without
    test_graph_bogus_noted = _src.TestByBplacement.test_graph_bogus_noted


class TestGapsUnderScale(helpers_of(_src.TestGapsUnderScale)):
    # Parametrized over both formats: written in test_legend_place.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_cell = _src.TestGapsUnderScale.test_by_cell
    test_gaps_stay = _src.TestGapsUnderScale.test_gaps_stay
    test_hole_gap_stays = _src.TestGapsUnderScale.test_hole_gap_stays


class TestHolesOneColumn(helpers_of(_src.TestHolesOneColumn)):
    # Parametrized over both formats: written in test_legend_place.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_cell = _src.TestHolesOneColumn.test_by_cell
    test_keys_are_the_originals = _src.TestHolesOneColumn.test_keys_are_the_originals
    test_one_key = _src.TestHolesOneColumn.test_one_key
    test_one_row = _src.TestHolesOneColumn.test_one_row
    test_scale = _src.TestHolesOneColumn.test_scale
    test_track_sheet = _src.TestHolesOneColumn.test_track_sheet


class TestHolesTwoColumns(helpers_of(_src.TestHolesTwoColumns)):
    # Parametrized over both formats: written in test_legend_place.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_full_cell = _src.TestHolesTwoColumns.test_full_cell


class TestInsideBplacement(helpers_of(_src.TestInsideBplacement)):
    # Parametrized over both formats: written in test_legend_place.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_abbreviation_outside = _src.TestInsideBplacement.test_abbreviation_outside
    test_pos0_bplacement = _src.TestInsideBplacement.test_pos0_bplacement
    test_ring0 = _src.TestInsideBplacement.test_ring0
    test_ring0_pos1_sw = _src.TestInsideBplacement.test_ring0_pos1_sw
    test_spelling_inside = _src.TestInsideBplacement.test_spelling_inside
    test_without_bplacement = _src.TestInsideBplacement.test_without_bplacement
