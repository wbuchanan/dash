"""The served application's tests of test_stata_ticks.py.

Split from test_stata_ticks.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_stata_ticks.py.
"""
import pytest  # noqa: F401

import test_stata_ticks as _src
from split_helpers import helpers_of
from stata_ticks_helpers import _FakeStata, _ends
from test_stata_ticks import (
    _KEY_SPECS,
    _P_,
    _auto_lohi,
    _count_entry,
    _ends_of,
    _keys,
    _minor_pos,
    _saved_on,
    _served_main,
    dr,
    sys)
import by_scales_helpers as tb  # noqa: E402
import default_axes_helpers as tda  # noqa: E402


class TestBuildTicksAskStata(helpers_of(_src.TestBuildTicksAskStata)):
    def test_served_prepass(self, tmp_path, monkeypatch):
        """main(mode="server") under Stata embeds the pre-pass's answers in
        the app's spec, under stata_ticks_build (stata_ticks as written),
        and the served document draws the saved page's ticks; the app
        starts with its oracle off."""
        spec = tda._spec([_P_("scatter", "price", "mpg")], {"by": "foreign"})
        doc, app_spec, src = _served_main(tmp_path, monkeypatch, spec,
                                          _FakeStata(_ends))
        bo = app_spec["build_options"]
        assert "stata_ticks" not in bo
        rows = bo["stata_ticks_build"]
        assert rows and all(len(r) == 5 and r[4] == [r[0], r[1]]
                            for r in rows)
        assert '_DASH_STATA_ORACLE = {"on": False, "calls": 0, ' \
            '"cache": {}, "rows": []}' in src
        assert "'on': True" not in src
        served = tb._panels(tb._figs_of(doc.roots))
        monkeypatch.setitem(sys.modules, "sfi", _FakeStata(_ends))
        saved = tb._panels(list(_saved_on(spec).figures.values()))
        assert [tda._ticks(f, "y") for f in served] == \
            [tda._ticks(f, "y") for f in saved]
        assert tda._ticks(served[0], "y") == _ends_of(
            _count_entry(saved[0], "y"))

    @pytest.mark.parametrize("case", sorted(_KEY_SPECS))
    def test_served_colour_keys_match_saved(self, tmp_path, monkeypatch,
                                            case):
        """At build the served app's colour keys draw the saved page's
        Stata answers (DECISIONS A-16, A-19)."""
        plots, go, var = _KEY_SPECS[case]
        spec = tda._spec(plots, go)
        doc, _s, _src = _served_main(tmp_path, monkeypatch, spec,
                                     _FakeStata(_ends))
        monkeypatch.setitem(sys.modules, "sfi", _FakeStata(_ends))
        saved = _keys(list(_saved_on(spec).figures.values()))
        assert saved == [list(_auto_lohi(var))]
        assert _keys(tb._figs_of(doc.roots)) == saved

    def test_served_minor_counts_match_saved(self, tmp_path, monkeypatch):
        spec = tda._spec([_P_("scatter", "price", "mpg")], {"ymtick": "#4"})
        doc, _s, _src = _served_main(tmp_path, monkeypatch, spec,
                                     _FakeStata(_ends))
        monkeypatch.setitem(sys.modules, "sfi", _FakeStata(_ends))
        saved = tb._panels(list(_saved_on(spec).figures.values()))
        assert _minor_pos(saved[0], "y") == list(_auto_lohi("price"))
        served = tb._panels(tb._figs_of(doc.roots))
        assert _minor_pos(served[0], "y") == _minor_pos(saved[0], "y")

    @pytest.mark.parametrize("case", ["colorvar", "contour"])
    def test_colour_keys_keep_the_model_after_a_move(self, tmp_path,
                                                     monkeypatch, case):
        """After a served move and a move back to all rows, a colour key is
        the model's (as the saved page's dash_cvar_ticks and
        dash_contour_cuts draw it), not Stata's (BR-34-09.3)."""
        plots, go, var = _KEY_SPECS[case]
        spec = tda._spec(plots, go, filt="foreign, type(dropdown)")
        doc, _s, _src = _served_main(tmp_path, monkeypatch, spec,
                                     _FakeStata(_ends))
        tda._move_served(doc, "Select", "Foreign")
        figs = tda._move_served(doc, "Select", "All")
        lo, hi = _auto_lohi(var)
        model = dr._dash_axis_count_ticks(lo, hi, 5)
        got = _keys(figs)
        assert got and got[0] != [lo, hi]
        if case == "colorvar":
            assert got == [model]


class TestAfterAMove(helpers_of(_src.TestAfterAMove)):
    # Parametrized over both formats: written in test_stata_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_move_then_back = _src.TestAfterAMove.test_move_then_back


class TestBuildTicksAreStatas(helpers_of(_src.TestBuildTicksAreStatas)):
    # Parametrized over both formats: written in test_stata_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_auto_misses = _src.TestBuildTicksAreStatas.test_auto_misses
    test_probe = _src.TestBuildTicksAreStatas.test_probe


class TestCountTickAndMinmaxMove(helpers_of(_src.TestCountTickAndMinmaxMove)):
    # Parametrized over both formats: written in test_stata_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_minmax = _src.TestCountTickAndMinmaxMove.test_minmax
    test_xtick = _src.TestCountTickAndMinmaxMove.test_xtick


class TestHorizontal(helpers_of(_src.TestHorizontal)):
    # Parametrized over both formats: written in test_stata_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn_x_takes_the_y_variables_ticks = _src.TestHorizontal.test_drawn_x_takes_the_y_variables_ticks


class TestPanels(helpers_of(_src.TestPanels)):
    # Parametrized over both formats: written in test_stata_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_panel = _src.TestPanels.test_each_panel


class TestSecondaryAxes(helpers_of(_src.TestSecondaryAxes)):
    # Parametrized over both formats: written in test_stata_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_y2 = _src.TestSecondaryAxes.test_y2


class TestTheFallback(helpers_of(_src.TestTheFallback)):
    # Parametrized over both formats: written in test_stata_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_key_is_the_model = _src.TestTheFallback.test_no_key_is_the_model


class TestTheRowRule(helpers_of(_src.TestTheRowRule)):
    # Parametrized over both formats: written in test_stata_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_matches_the_drawn_range = _src.TestTheRowRule.test_matches_the_drawn_range


class TestTickMinmaxAndSharedTicks(helpers_of(_src.TestTickMinmaxAndSharedTicks)):
    # Parametrized over both formats: written in test_stata_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_shared_by_letter = _src.TestTickMinmaxAndSharedTicks.test_shared_by_letter
    test_tick_minmax = _src.TestTickMinmaxAndSharedTicks.test_tick_minmax
