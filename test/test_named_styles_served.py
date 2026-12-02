"""The served application's tests of test_named_styles.py.

Split from test_named_styles.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_named_styles.py.
"""
import pytest  # noqa: F401

import test_named_styles as _src
from split_helpers import helpers_of
from test_named_styles import (  # noqa: F401
    GlyphRenderer, P3, _hex, drawn_renderers, plot_for)

pytestmark = pytest.mark.batch


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_served_style_survives_a_move(self, tmp_path):
        import served_linked_views_helpers as lv
        spec = lv._spec([lv._graph("g1", plots=[
            plot_for("scatter", {"pstyle": "p3"})], scheme="stcolor")],
            [lv._filter("range")], link="")
        doc = lv._served_doc(tmp_path, spec)

        def look():
            [r] = [r for r in drawn_renderers(
                       doc.select({"type": GlyphRenderer}))
                   if type(r.glyph).__name__ == "Scatter"]
            return _hex(r.glyph.fill_color), lv._drawn_served(r)

        before = look()
        lv._fire(doc, "price", (4000.0, 5000.0))
        after = look()
        assert before[0] == after[0] == P3
        assert before[1] != after[1]


class TestAdversarial(helpers_of(_src.TestAdversarial)):
    # Parametrized over both formats: written in test_named_styles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_huge_name_is_bounded_in_time = _src.TestAdversarial.test_a_huge_name_is_bounded_in_time
    test_hostile_names_are_noted_shortened_and_inert = _src.TestAdversarial.test_hostile_names_are_noted_shortened_and_inert


class TestAstyleBstyle(helpers_of(_src.TestAstyleBstyle)):
    # Parametrized over both formats: written in test_named_styles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_area_astyle_p3 = _src.TestAstyleBstyle.test_area_astyle_p3
    test_bar_blstyle_p3_outline_only = _src.TestAstyleBstyle.test_bar_blstyle_p3_outline_only
    test_bar_bstyle_p3 = _src.TestAstyleBstyle.test_bar_bstyle_p3


class TestBrushedAndMutedCopies(helpers_of(_src.TestBrushedAndMutedCopies)):
    # Parametrized over both formats: written in test_named_styles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_copies_carry_the_named_style = _src.TestBrushedAndMutedCopies.test_the_copies_carry_the_named_style


class TestClstyle(helpers_of(_src.TestClstyle)):
    # Parametrized over both formats: written in test_named_styles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_connected_clstyle_is_the_connecting_line = _src.TestClstyle.test_connected_clstyle_is_the_connecting_line
    test_spike_clstyle_is_silent_and_unchanged = _src.TestClstyle.test_spike_clstyle_is_silent_and_unchanged


class TestColorvar(helpers_of(_src.TestColorvar)):
    # Parametrized over both formats: written in test_named_styles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_colorvar_keeps_its_mapping = _src.TestColorvar.test_colorvar_keeps_its_mapping


class TestFactorOrder(helpers_of(_src.TestFactorOrder)):
    # Parametrized over both formats: written in test_named_styles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_area_color_then_pstyle_is_red = _src.TestFactorOrder.test_area_color_then_pstyle_is_red
    test_color_then_astyle_on_area_is_p4 = _src.TestFactorOrder.test_color_then_astyle_on_area_is_p4
    test_color_then_mstyle_is_p4 = _src.TestFactorOrder.test_color_then_mstyle_is_p4
    test_dropline_color_then_pstyle_is_red = _src.TestFactorOrder.test_dropline_color_then_pstyle_is_red
    test_fintensity_then_astyle_keeps_30 = _src.TestFactorOrder.test_fintensity_then_astyle_keeps_30
    test_lwidth_then_lstyle_keeps_the_width = _src.TestFactorOrder.test_lwidth_then_lstyle_keeps_the_width
    test_mcolor_then_pstyle_is_red = _src.TestFactorOrder.test_mcolor_then_pstyle_is_red
    test_mlcolor_then_mstyle_keeps_the_red_outline = _src.TestFactorOrder.test_mlcolor_then_mstyle_keeps_the_red_outline
    test_pcarrow_lcolor_then_pstyle_is_red = _src.TestFactorOrder.test_pcarrow_lcolor_then_pstyle_is_red
    test_scatteri_mcolor_then_pstyle_is_red = _src.TestFactorOrder.test_scatteri_mcolor_then_pstyle_is_red


class TestLegendAndStale(helpers_of(_src.TestLegendAndStale)):
    # Parametrized over both formats: written in test_named_styles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_legend_key_is_the_named_style = _src.TestLegendAndStale.test_the_legend_key_is_the_named_style


class TestLists(helpers_of(_src.TestLists)):
    # Parametrized over both formats: written in test_named_styles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_two_y_split = _src.TestLists.test_two_y_split


class TestLstyle(helpers_of(_src.TestLstyle)):
    # Parametrized over both formats: written in test_named_styles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_s1mono_line_lstyle_p3 = _src.TestLstyle.test_s1mono_line_lstyle_p3
    test_spike_lstyle_reaches_the_outline = _src.TestLstyle.test_spike_lstyle_reaches_the_outline


class TestMeasuredRows(helpers_of(_src.TestMeasuredRows)):
    # Parametrized over both formats: written in test_named_styles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_factor_order_row = _src.TestMeasuredRows.test_each_factor_order_row
    test_each_p_row = _src.TestMeasuredRows.test_each_p_row


class TestMlstyle(helpers_of(_src.TestMlstyle)):
    # Parametrized over both formats: written in test_named_styles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_outline_only = _src.TestMlstyle.test_outline_only


class TestMstyle(helpers_of(_src.TestMstyle)):
    # Parametrized over both formats: written in test_named_styles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_s1mono_mstyle_p3_is_a_grey_square = _src.TestMstyle.test_s1mono_mstyle_p3_is_a_grey_square


class TestNumbering(helpers_of(_src.TestNumbering)):
    # Parametrized over both formats: written in test_named_styles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_pci_and_pcarrowi_take_the_index = _src.TestNumbering.test_pci_and_pcarrowi_take_the_index
    test_scatteri_and_function_take_the_index = _src.TestNumbering.test_scatteri_and_function_take_the_index
    test_the_next_layer_keeps_p2 = _src.TestNumbering.test_the_next_layer_keeps_p2


class TestOtherNames(helpers_of(_src.TestOtherNames)):
    # Parametrized over both formats: written in test_named_styles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_noted_once_and_drawn_as_the_layer = _src.TestOtherNames.test_noted_once_and_drawn_as_the_layer
    test_unused_option_is_silent = _src.TestOtherNames.test_unused_option_is_silent


class TestP(helpers_of(_src.TestP)):
    # Parametrized over both formats: written in test_named_styles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_p_on_lfitci_draws_p3 = _src.TestP.test_p_on_lfitci_draws_p3
    test_p_overrides_mcolor = _src.TestP.test_p_overrides_mcolor


class TestPstyle(helpers_of(_src.TestPstyle)):
    # Parametrized over both formats: written in test_named_styles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bar_pstyle_is_areastyle_p3 = _src.TestPstyle.test_bar_pstyle_is_areastyle_p3
    test_line_pstyle_takes_the_connect_chain = _src.TestPstyle.test_line_pstyle_takes_the_connect_chain
    test_scatter_pstyle_p3_is_p3 = _src.TestPstyle.test_scatter_pstyle_p3_is_p3
