"""The served application's tests of test_colorvar_steps.py.

Split from test_colorvar_steps.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colorvar_steps.py.
"""
import pytest  # noqa: F401

import test_colorvar_steps as _src
from split_helpers import helpers_of
from test_colorvar_steps import (  # noqa: F401
    _cvar_state, dr, js_runner, json, tp)


class TestTheStepmapRelevel(helpers_of(_src.TestTheStepmapRelevel)):
    @pytest.mark.parametrize("ptype", ["scatter", "bar"])
    def test_python_and_js_agree(self, ptype):
        spec = tp._spec([tp.plot_for(ptype, {"colorvar": "price"})],
                        {"filter": "foreign, type(dropdown)"})
        oracle = json.loads(json.dumps(spec))
        oracle["build_options"]["filter"] = ""
        for g in oracle["graphs"]:
            g["if_expr"] = "foreign == 1"
        r0, _ = tp._standalone(oracle)
        want = _cvar_state(r0._last_layout_root.references())
        before, _ = tp._standalone(spec)
        assert want != _cvar_state(before._last_layout_root.references())
        # Served (Python twin).
        doc, _ = tp._served(spec)
        w = [x for x in tp._widgets_of(doc)
             if type(x).__name__ == "Select"][0]
        tp._fire(w, tp._move_widget_value(w, "Select", "Foreign"))
        assert _cvar_state([m for root in doc.roots
                            for m in root.references()]) == want
        # Saved (JS twin, under node).
        r, _ = tp._standalone(spec)
        w, cbk = [(w, c) for w, c in zip(r.filter_widgets,
                                         r.filter_callbacks)
                  if type(w).__name__ == "Select"][0]
        session = js_runner.JsSession(r.filter_callbacks)
        session.set(w, tp._move_widget_value(w, "Select", "Foreign"))
        session.run(cbk)
        assert _cvar_state(r._last_layout_root.references()) == want


class TestTheBarHelpers(helpers_of(_src.TestTheBarHelpers)):
    def test_the_step_bar(self):
        from bokeh.models import LinearColorMapper
        b = LinearColorMapper(palette=["#000000"], low=0.0, high=1.0)
        dr._dash_cvar_step_bar({"bar": b}, ["#0000ff", "#ff0000"], [4.0],
                               2.0)
        assert (list(b.palette), b.low, b.high) == (
            ["#0000ff", "#ff0000"], 2.0, 6.0)
        dr._dash_cvar_step_bar({}, ["#0000ff"], [1.0], 1.0)
