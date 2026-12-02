"""The served application's tests of test_subopt_abbrev.py.

Split from test_subopt_abbrev.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_subopt_abbrev.py.
"""
import pytest  # noqa: F401

import test_subopt_abbrev as _src
from split_helpers import helpers_of


class TestTheMoveKeepsIt(helpers_of(_src.TestTheMoveKeepsIt)):
    def test_served_after_a_move(self):
        # _served imports the generated app outside its warning capture.
        from mode_parity_helpers import _fire, _served, _widgets_of
        from bokeh.models import Select
        doc, _ = _served(self._spec())

        def models():
            return [m for root in doc.roots for m in root.references()]
        before = self._look(models())
        w = [x for x in _widgets_of(doc) if isinstance(x, Select)][0]
        raw = [v for v, lab in w.options if lab == "Foreign"][0]
        _fire(w, raw)
        self._check(before, self._look(models()))


class TestAxisAbbreviations(helpers_of(_src.TestAxisAbbreviations)):
    # Parametrized over both formats: written in test_subopt_abbrev.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_spelling_draws_as_the_full_name = _src.TestAxisAbbreviations.test_each_spelling_draws_as_the_full_name
    test_undrawn_spellings_are_named_as_typed = _src.TestAxisAbbreviations.test_undrawn_spellings_are_named_as_typed


class TestAxisInOneCopy(helpers_of(_src.TestAxisInOneCopy)):
    # Parametrized over both formats: written in test_subopt_abbrev.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_capitals_are_unread = _src.TestAxisInOneCopy.test_capitals_are_unread
    test_grid_beats_nogrid = _src.TestAxisInOneCopy.test_grid_beats_nogrid
    test_quoted_text_is_text = _src.TestAxisInOneCopy.test_quoted_text_is_text
    test_the_note_names_the_typed_spelling = _src.TestAxisInOneCopy.test_the_note_names_the_typed_spelling


class TestLegendAbbreviations(helpers_of(_src.TestLegendAbbreviations)):
    # Parametrized over both formats: written in test_subopt_abbrev.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_spelling_draws_as_the_full_name = _src.TestLegendAbbreviations.test_each_spelling_draws_as_the_full_name
    test_la_is_lalign_and_named = _src.TestLegendAbbreviations.test_la_is_lalign_and_named


class TestLegendInOneCopy(helpers_of(_src.TestLegendInOneCopy)):
    # Parametrized over both formats: written in test_subopt_abbrev.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_non_integer_order_word_voids_order = _src.TestLegendInOneCopy.test_a_non_integer_order_word_voids_order
    test_a_one_value_numlist = _src.TestLegendInOneCopy.test_a_one_value_numlist
    test_a_second_c_is_color = _src.TestLegendInOneCopy.test_a_second_c_is_color
    test_a_signed_key = _src.TestLegendInOneCopy.test_a_signed_key
    test_on_beats_off = _src.TestLegendInOneCopy.test_on_beats_off
    test_position_takes_twoways_names = _src.TestLegendInOneCopy.test_position_takes_twoways_names
    test_rows_beat_cols = _src.TestLegendInOneCopy.test_rows_beat_cols


class TestReflineAbbreviations(helpers_of(_src.TestReflineAbbreviations)):
    # Parametrized over both formats: written in test_subopt_abbrev.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_spelling_draws_as_the_full_name = _src.TestReflineAbbreviations.test_each_spelling_draws_as_the_full_name
    test_refused_spellings_are_named = _src.TestReflineAbbreviations.test_refused_spellings_are_named
    test_the_note_names_the_typed_spelling = _src.TestReflineAbbreviations.test_the_note_names_the_typed_spelling


class TestTextboxShortSize(helpers_of(_src.TestTextboxShortSize)):
    # Parametrized over both formats: written in test_subopt_abbrev.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_s_is_size = _src.TestTextboxShortSize.test_s_is_size
