"""The served application's tests of test_line_width_units.py.

Split from test_line_width_units.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_line_width_units.py.
"""
import pytest  # noqa: F401

import test_line_width_units as _src
from split_helpers import helpers_of
from test_line_width_units import (  # noqa: F401
    plot_for, tp)


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_served_widths_survive_a_move(self):
        _, filt, action, _ = tp._MOVES[0]
        spec = tp._spec([plot_for("line", {"lwidth": "thick"})],
                        {"filter": filt})
        doc, _ = tp._served(spec)

        def widths():
            return sorted(r.glyph.line_width for m in doc.roots
                          for r in m.references()
                          if type(r).__name__ == "GlyphRenderer"
                          and type(r.glyph).__name__ == "Line")
        before = widths()
        w = [x for x in tp._widgets_of(doc)
             if type(x).__name__ == action[0]][0]
        raw = [v for v, lab in w.options if lab == action[1]][0]
        tp._fire(w, raw)
        assert widths() == before and before


class TestAbsoluteUnits(helpers_of(_src.TestAbsoluteUnits)):
    # Parametrized over both formats: written in test_line_width_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_reference_length_scales_them = _src.TestAbsoluteUnits.test_the_reference_length_scales_them


class TestAnUnknownNameKeepsTheSchemeDefault(helpers_of(_src.TestAnUnknownNameKeepsTheSchemeDefault)):
    # Parametrized over both formats: written in test_line_width_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_economist_abc_is_the_schemes_width = _src.TestAnUnknownNameKeepsTheSchemeDefault.test_economist_abc_is_the_schemes_width


class TestEmptyOptionsChangeNothing(helpers_of(_src.TestEmptyOptionsChangeNothing)):
    # Parametrized over both formats: written in test_line_width_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_line_type_draws_the_schemes_width = _src.TestEmptyOptionsChangeNothing.test_every_line_type_draws_the_schemes_width


class TestEveryLineSiteBothModes(helpers_of(_src.TestEveryLineSiteBothModes)):
    # Parametrized over both formats: written in test_line_width_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_1pt_at_every_site = _src.TestEveryLineSiteBothModes.test_1pt_at_every_site
    test_thick_at_every_site = _src.TestEveryLineSiteBothModes.test_thick_at_every_site


class TestNamesAreCaseSensitive(helpers_of(_src.TestNamesAreCaseSensitive)):
    # Parametrized over both formats: written in test_line_width_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_capitalised_name_is_noted_and_the_default_drawn = _src.TestNamesAreCaseSensitive.test_a_capitalised_name_is_noted_and_the_default_drawn


class TestTheBandOutline(helpers_of(_src.TestTheBandOutline)):
    # Parametrized over both formats: written in test_line_width_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_wide_alwidth_is_not_dropped = _src.TestTheBandOutline.test_a_wide_alwidth_is_not_dropped


class TestTheHairlineFloor(helpers_of(_src.TestTheHairlineFloor)):
    # Parametrized over both formats: written in test_line_width_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_width_below_0_3pt_is_drawn_at_it = _src.TestTheHairlineFloor.test_a_width_below_0_3pt_is_drawn_at_it


class TestTheMultiplier(helpers_of(_src.TestTheMultiplier)):
    # Parametrized over both formats: written in test_line_width_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_star_multiplies_the_site_default = _src.TestTheMultiplier.test_star_multiplies_the_site_default


class TestTheRendererBound(helpers_of(_src.TestTheRendererBound)):
    # Parametrized over both formats: written in test_line_width_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_10000_units_is_drawn_and_more_is_noted = _src.TestTheRendererBound.test_10000_units_is_drawn_and_more_is_noted


class TestVvvthinAndNone(helpers_of(_src.TestVvvthinAndNone)):
    # Parametrized over both formats: written in test_line_width_units.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_none_draws_nothing = _src.TestVvvthinAndNone.test_none_draws_nothing
    test_vvvthin_is_the_hairline = _src.TestVvvthinAndNone.test_vvvthin_is_the_hairline
