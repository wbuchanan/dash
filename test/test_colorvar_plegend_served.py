"""The served application's tests of test_colorvar_plegend.py.

Split from test_colorvar_plegend.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colorvar_plegend.py.
"""
import pytest  # noqa: F401

import test_colorvar_plegend as _src
from test_colorvar_plegend import (  # noqa: F401  (fixtures of the reused tests)
    tmp)
from split_helpers import helpers_of
from test_colorvar_plegend import (  # noqa: F401
    _CELL_MOVES, _MOVE_CASES, _cell_record, _legend_record, json, tp)


class TestAfterAMove(helpers_of(_src.TestAfterAMove)):
    def test_twins_agree(self, name):
        import js_runner
        _name, spec, action, oracle = _MOVE_CASES[name].values
        q = json.loads(json.dumps(spec))
        q["build_options"]["filter"] = ""
        for g in q["graphs"]:
            g["if_expr"] = oracle
        r0, _ = tp._standalone(q)
        want = _legend_record(r0._last_layout_root.references())
        assert want and [t for t, _c in want[0]][:2] == ["5", "4"], want
        before, _ = tp._standalone(spec)
        assert want != _legend_record(
            before._last_layout_root.references())
        doc, _ = tp._served(spec)
        kind, label = action
        w = [x for x in tp._widgets_of(doc) if type(x).__name__ == kind][0]
        tp._fire(w, tp._move_widget_value(w, kind, label))
        assert _legend_record([m for root in doc.roots
                               for m in root.references()]) == want
        r, _ = tp._standalone(spec)
        w, cb = [(w, cb) for w, cb in zip(r.filter_widgets,
                                          r.filter_callbacks)
                 if type(w).__name__ == kind][0]
        session = js_runner.JsSession(r.filter_callbacks)
        session.set(w, tp._move_widget_value(w, kind, label))
        session.run(cb)
        assert _legend_record(r._last_layout_root.references()) == want


@pytest.mark.parametrize("name", sorted(_CELL_MOVES))
class TestTheKeyCellAfterAMove:
    """After a filter move a reversed key keeps its colours reversed and a
    move to one value cuts it at zero width, served (the Python twin) and
    saved (the page's script under node), equal to a fresh build over the
    kept rows."""

    def test_twins_agree(self, name):
        import js_runner
        _name, spec, action, oracle = _CELL_MOVES[name].values
        q = json.loads(json.dumps(spec))
        q["build_options"]["filter"] = ""
        for g in q["graphs"]:
            g["if_expr"] = oracle
        r0, _ = tp._standalone(q)
        want = _cell_record(r0._last_layout_root.references())
        if name == "one value":
            # twoway's I5: the value written once, no swatch.
            assert want == [([(3.0, "3")], [])], want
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


class TestLegendLeavesTheKey(helpers_of(_src.TestLegendLeavesTheKey)):
    # Parametrized over both formats: written in test_colorvar_plegend.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_cell = _src.TestLegendLeavesTheKey.test_cell
    test_contourline_levels = _src.TestLegendLeavesTheKey.test_contourline_levels
    test_probe = _src.TestLegendLeavesTheKey.test_probe
    test_the_plot_legend_takes_it = _src.TestLegendLeavesTheKey.test_the_plot_legend_takes_it


class TestOneValue(helpers_of(_src.TestOneValue)):
    # Parametrized over both formats: written in test_colorvar_plegend.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestOneValue.test_probe


class TestReverse(helpers_of(_src.TestReverse)):
    # Parametrized over both formats: written in test_colorvar_plegend.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_plegend_unchanged = _src.TestReverse.test_plegend_unchanged
    test_probe = _src.TestReverse.test_probe


class TestThePlegendKey(helpers_of(_src.TestThePlegendKey)):
    # Parametrized over both formats: written in test_colorvar_plegend.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestThePlegendKey.test_probe
