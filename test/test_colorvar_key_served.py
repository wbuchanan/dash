"""The served application's tests of test_colorvar_key.py.

Split from test_colorvar_key.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colorvar_key.py.
"""
import pytest  # noqa: F401

import test_colorvar_key as _src
from test_colorvar_key import (  # noqa: F401  (fixtures of the reused tests)
    _auto)
from split_helpers import helpers_of
from test_colorvar_key import (  # noqa: F401
    _EXTRA_MOVES, _cell_record, cb, dr, tp)


@pytest.mark.parametrize("name", [
    "scatter colordiscrete, range to 4500-11385",
    "scatter colorlevels(4), rep dropdown to 3",
    "scatter colorcuts(), rep dropdown to 3",
    "scatter colorvar stepped price, rep dropdown to 3",
    "line colorvar levels (D-15f), rep dropdown to 3",
    "CV-15 colordiscrete zlabel() zscale(reverse), range",
    "AX-12 stepped price ztick() zmtick() zmlabel(), rep dropdown to 3"],
    ids=["levels", "bins", "cuts", "stepmap", "steps", "zlabel", "ztick"])
class TestTheKeyAfterAMove:
    """CV-3 (D-42-03.d): after a filter move the key cell's labels and
    swatches equal a fresh build over the kept rows, served (the Python
    twin) and saved (the page's script under node)."""

    def test_twins_agree(self, name):
        import json as _json
        import js_runner
        if name in _EXTRA_MOVES:
            case = _EXTRA_MOVES[name]
        else:
            case = [c for c in tp.MOVE_CORPUS if c.values[0] == name][0]
        _name, spec, action, oracle = case.values
        q = _json.loads(_json.dumps(spec))
        q["build_options"]["filter"] = ""
        for g in q["graphs"]:
            g["if_expr"] = oracle
        r0, _ = tp._standalone(q)
        want = _cell_record(r0._last_layout_root.references())
        before, _ = tp._standalone(spec)
        assert want and want != _cell_record(
            before._last_layout_root.references())
        doc, _ = tp._served(spec)
        kind, label = action
        w = [x for x in tp._widgets_of(doc) if type(x).__name__ == kind][0]
        tp._fire(w, tp._move_widget_value(w, kind, label))
        assert _cell_record([m for root in doc.roots
                             for m in root.references()]) == want
        r, _ = tp._standalone(spec)
        w, cb = [(w, cb) for w, cb in zip(r.filter_widgets,
                                          r.filter_callbacks)
                 if type(w).__name__ == kind][0]
        session = js_runner.JsSession(r.filter_callbacks)
        session.set(w, tp._move_widget_value(w, kind, label))
        session.run(cb)
        assert _cell_record(r._last_layout_root.references()) == want


class TestTheKeyCellHelpers(helpers_of(_src.TestTheKeyCellHelpers)):
    def test_update(self):
        c = self._cell()
        kc = c._dash_keycell
        dr._dash_js_on_models("dash_cvar_keycell_update", kc, 2.0, 4.0,
                              [2.0, 3.0, 4.0], ["a", "b", "c"], [2.0, 4.0],
                              {2.0: "2", 4.0: "4"}, None)
        assert list(kc["src"].data["y"]) == [2.0, 3.0, 4.0]
        assert c._dash_key_axis.bounds == (2.0, 4.0)
        assert list(kc["ticker"].ticks) == [2.0, 4.0]
        assert kc["range"].start < 2.0 < 4.0 < kc["range"].end
        dr._dash_js_on_models("dash_cvar_keycell_update", None, 0, 1, [],
                              [], [], {}, None)

    def test_the_level_and_bin_relevels(self):
        c = self._cell()
        plan = {"keycell": dict(c._dash_keycell, pos={"1": 1.0, "3": 3.0},
                                numeric=True, fmt="%8.0gc", dp="period")}
        plan["keycell"]["src"] = c._dash_keycell["src"]
        dr._dash_js_on_models("dash_cvar_keycell_levels", plan, ["1", "3"],
                              ["#a", "#b"])
        assert list(c._dash_keycell["src"].data["y"]) == [1.0, 3.0]
        plan = {"keycell": c._dash_keycell, "discrete": False,
                "fmt": "%8.0gc"}
        dr._dash_js_on_models("dash_cvar_keycell_bins", plan, [1.0, 5.0],
                              [3.0], ["#a", "#b"])
        assert list(c._dash_keycell["src"].data["y"]) == [2.0, 4.0]

    def test_the_step_relevel(self):
        c = self._cell()
        ax = c._dash_key_axis
        ax.ticker.ticks = [0.0, 5000.0]
        ax.major_label_overrides = {0.0: "0", 5000.0: "5,000"}
        plan = {"keycell": c._dash_keycell, "cbar": ax, "zrange": None}
        dr._dash_js_on_models("dash_cvar_keycell_steps", plan, 3000.0,
                              6000.0, [5000.0], ["#a", "#b"])
        assert list(c._dash_keycell["src"].data["y"]) == [2500.0, 5500.0]
        assert ax.bounds == (0.0, 6000.0)

    def test_the_contour_helpers(self):
        from bokeh.plotting import figure
        f = figure()
        cr = f.contour(x=[[0, 1], [0, 1]], y=[[0, 0], [1, 1]],
                       z=[[0, 1], [1, 2]], levels=[0, 1, 2],
                       fill_color=["#ff0000", "#0000ff"])
        assert dr._dash_contour_band_colours(cr, 3) == [
            "#ff0000", "#0000ff", "#0000ff"]
        c = self._cell()
        assert dr._dash_contour_key_state(c._dash_keycell) == (
            [1.0, 5.0], {1.0: "1", 5.0: "5"})
        assert dr._dash_contour_key_state(None) == ([], {})


class TestClegendSuboptions(helpers_of(_src.TestClegendSuboptions)):
    # Parametrized over both formats: written in test_colorvar_key.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_altaxis = _src.TestClegendSuboptions.test_altaxis
    test_bmargin = _src.TestClegendSuboptions.test_bmargin
    test_bplacement_is_silent = _src.TestClegendSuboptions.test_bplacement_is_silent
    test_region = _src.TestClegendSuboptions.test_region
    test_subtitle_note_caption = _src.TestClegendSuboptions.test_subtitle_note_caption


class TestClegendTitle(helpers_of(_src.TestClegendTitle)):
    # Parametrized over both formats: written in test_colorvar_key.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_wide_title_s_box_is_capped = _src.TestClegendTitle.test_a_wide_title_s_box_is_capped
    test_box = _src.TestClegendTitle.test_box
    test_no_box_without_box = _src.TestClegendTitle.test_no_box_without_box
    test_the_title_above_the_key = _src.TestClegendTitle.test_the_title_above_the_key


class TestColorkeysreverse(helpers_of(_src.TestColorkeysreverse)):
    # Parametrized over both formats: written in test_colorvar_key.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_continuous_key_is_unchanged = _src.TestColorkeysreverse.test_a_continuous_key_is_unchanged
    test_a_discrete_key_reverses_its_colours = _src.TestColorkeysreverse.test_a_discrete_key_reverses_its_colours


class TestContourlineLegend(helpers_of(_src.TestContourlineLegend)):
    # Parametrized over both formats: written in test_colorvar_key.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_colorlines_keys_its_levels = _src.TestContourlineLegend.test_colorlines_keys_its_levels
    test_plain_contourline_draws_no_legend_and_no_note = _src.TestContourlineLegend.test_plain_contourline_draws_no_legend_and_no_note
    test_plegend_places_it = _src.TestContourlineLegend.test_plegend_places_it


class TestIlegendsKeys(helpers_of(_src.TestIlegendsKeys)):
    # Parametrized over both formats: written in test_colorvar_key.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_panel_draws_its_key = _src.TestIlegendsKeys.test_each_panel_draws_its_key


class TestTheAxisKey(helpers_of(_src.TestTheAxisKey)):
    # Parametrized over both formats: written in test_colorvar_key.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_all_missing_draws_the_title_alone = _src.TestTheAxisKey.test_all_missing_draws_the_title_alone
    test_probe = _src.TestTheAxisKey.test_probe
    test_swatch_kind = _src.TestTheAxisKey.test_swatch_kind
    test_two_layers_ring0_one_key = _src.TestTheAxisKey.test_two_layers_ring0_one_key


class TestTheByContourKey(helpers_of(_src.TestTheByContourKey)):
    # Parametrized over both formats: written in test_colorvar_key.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_key_under_by = _src.TestTheByContourKey.test_no_key_under_by
    test_one_key_below_under_pos6 = _src.TestTheByContourKey.test_one_key_below_under_pos6
    test_one_key_under_clegend_on = _src.TestTheByContourKey.test_one_key_under_clegend_on


class TestTheKeyAsTwowayDrawsIt(helpers_of(_src.TestTheKeyAsTwowayDrawsIt)):
    # Parametrized over both formats: written in test_colorvar_key.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_key_sits_at_twoways_place = _src.TestTheKeyAsTwowayDrawsIt.test_the_key_sits_at_twoways_place
    test_the_swatch_is_the_layers_marker = _src.TestTheKeyAsTwowayDrawsIt.test_the_swatch_is_the_layers_marker
    test_the_title_is_upright_black_and_centred = _src.TestTheKeyAsTwowayDrawsIt.test_the_title_is_upright_black_and_centred


class TestTheKeyCellInChrome(helpers_of(_src.TestTheKeyCellInChrome)):
    # Parametrized over both formats: written in test_colorvar_key.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_alignment = _src.TestTheKeyCellInChrome.test_alignment


class TestTheLayoutIsUnchanged(helpers_of(_src.TestTheLayoutIsUnchanged)):
    # Parametrized over both formats: written in test_colorvar_key.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_key = _src.TestTheLayoutIsUnchanged.test_no_key
    test_scale_reaches_the_key = _src.TestTheLayoutIsUnchanged.test_scale_reaches_the_key
    test_the_cell_has_a_width = _src.TestTheLayoutIsUnchanged.test_the_cell_has_a_width
    test_the_figure_keeps_its_own_top_and_foot = _src.TestTheLayoutIsUnchanged.test_the_figure_keeps_its_own_top_and_foot
    test_xsize_box_holds_the_key = _src.TestTheLayoutIsUnchanged.test_xsize_box_holds_the_key


class TestZOptionsOnTheKey(helpers_of(_src.TestZOptionsOnTheKey)):
    # Parametrized over both formats: written in test_colorvar_key.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestZOptionsOnTheKey.test_probe


class TestZTickFamily(helpers_of(_src.TestZTickFamily)):
    # Parametrized over both formats: written in test_colorvar_key.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_on_a_contour_key = _src.TestZTickFamily.test_on_a_contour_key
    test_on_a_date_key = _src.TestZTickFamily.test_on_a_date_key
    test_zmlabel = _src.TestZTickFamily.test_zmlabel
    test_zmtick = _src.TestZTickFamily.test_zmtick
    test_ztick = _src.TestZTickFamily.test_ztick


# Parametrized over both formats: written in test_colorvar_key.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_a_key_at_the_left_is_the_key_at_the_right_moved = _src.test_a_key_at_the_left_is_the_key_at_the_right_moved
test_a_ring0_key_is_a_key_cell_over_the_plot = _src.test_a_ring0_key_is_a_key_cell_over_the_plot
test_an_upright_key_below_runs_twoways_length = _src.test_an_upright_key_below_runs_twoways_length
test_save_as_svg_exports_the_key_with_its_figure = _src.test_save_as_svg_exports_the_key_with_its_figure
test_the_key_gaps_follow_the_scheme = _src.test_the_key_gaps_follow_the_scheme
test_the_save_button_writes_the_key_too = _src.test_the_save_button_writes_the_key_too
