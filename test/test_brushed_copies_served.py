"""The served application's tests of test_brushed_copies.py.

Split from test_brushed_copies.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_brushed_copies.py.
"""
import pytest  # noqa: F401

import test_brushed_copies as _src
from split_helpers import helpers_of


class TestBrushedCopiesFollowTheGlyph(helpers_of(_src.TestBrushedCopiesFollowTheGlyph)):
    # Parametrized over both formats: written in test_brushed_copies.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_bars_copies_keep_its_width_after_a_move = _src.TestBrushedCopiesFollowTheGlyph.test_a_bars_copies_keep_its_width_after_a_move
    test_a_copy_is_never_more_opaque_than_the_glyph = _src.TestBrushedCopiesFollowTheGlyph.test_a_copy_is_never_more_opaque_than_the_glyph
    test_fill_and_colorvar_reach_the_copies = _src.TestBrushedCopiesFollowTheGlyph.test_fill_and_colorvar_reach_the_copies
    test_line_and_outline_options_reach_the_copies = _src.TestBrushedCopiesFollowTheGlyph.test_line_and_outline_options_reach_the_copies
    test_marker_options_reach_the_copies = _src.TestBrushedCopiesFollowTheGlyph.test_marker_options_reach_the_copies
    test_paired_and_by_panel_layers = _src.TestBrushedCopiesFollowTheGlyph.test_paired_and_by_panel_layers
    test_the_copies_hold_after_a_move = _src.TestBrushedCopiesFollowTheGlyph.test_the_copies_hold_after_a_move
    test_the_dimming_alphas_are_kept = _src.TestBrushedCopiesFollowTheGlyph.test_the_dimming_alphas_are_kept
