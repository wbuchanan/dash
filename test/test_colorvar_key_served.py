"""The served application's tests of test_colorvar_key.py.

Split from test_colorvar_key.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colorvar_key.py.
"""
import pytest  # noqa: F401

import test_colorvar_key as _src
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
        dr._dash_cvar_keycell_update(kc, 2.0, 4.0, [2.0, 3.0, 4.0],
                                     ["a", "b", "c"], [2.0, 4.0],
                                     {2.0: "2", 4.0: "4"})
        assert list(kc["src"].data["y"]) == [2.0, 3.0, 4.0]
        assert c._dash_key_axis.bounds == (2.0, 4.0)
        assert list(kc["ticker"].ticks) == [2.0, 4.0]
        assert kc["range"].start < 2.0 < 4.0 < kc["range"].end
        dr._dash_cvar_keycell_update(None, 0, 1, [], [], [], {})

    def test_the_level_and_bin_relevels(self):
        c = self._cell()
        plan = {"keycell": dict(c._dash_keycell, pos={"1": 1.0, "3": 3.0},
                                numeric=True, fmt="%8.0gc", dp="period")}
        plan["keycell"]["src"] = c._dash_keycell["src"]
        dr._dash_cvar_keycell_levels(plan, ["1", "3"], ["#a", "#b"])
        assert list(c._dash_keycell["src"].data["y"]) == [1.0, 3.0]
        plan = {"keycell": c._dash_keycell, "discrete": False,
                "fmt": "%8.0gc"}
        dr._dash_cvar_keycell_bins(plan, [1.0, 5.0], [3.0], ["#a", "#b"])
        assert list(c._dash_keycell["src"].data["y"]) == [2.0, 4.0]

    def test_the_step_relevel(self):
        c = self._cell()
        ax = c._dash_key_axis
        ax.ticker.ticks = [0.0, 5000.0]
        ax.major_label_overrides = {0.0: "0", 5000.0: "5,000"}
        plan = {"keycell": c._dash_keycell, "cbar": ax, "zrange": None}
        dr._dash_cvar_keycell_steps(plan, 3000.0, 6000.0, [5000.0],
                                    ["#a", "#b"])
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
