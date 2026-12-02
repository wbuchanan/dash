"""A by() panel a filter move empties is hidden whatever the order of its
layers (BUGS.md, 28nov2026: "A by() panel emptied by a filter stayed on the
page when its first layer had an if").

`dash (scatter y x if ...) (scatter y x), by(g) filter(...)' left an emptied
panel on the page; with the two layers in the other order the panel was
hidden.  `_dash_panel_source_rows' gave up on a figure at the first
renderer drawn through a filtered view, so the answer depended on which
layer came first.
"""
import os
import sys
import warnings

import pytest
from bokeh.models import BooleanFilter, CDSView, ColumnDataSource, Plot
from bokeh.plotting import figure

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import js_runner  # noqa: E402
from conftest import render_models  # noqa: E402
from js_runner import requires_node  # noqa: E402
from mode_parity_helpers import _spec, _write  # noqa: E402
from server_layer_defects_helpers import plot_for  # noqa: E402

PLAIN = plot_for("scatter")
WITH_IF = plot_for("scatter", if_expr="price > 4000")
ORDERS = {"plain first": [PLAIN, WITH_IF], "if first": [WITH_IF, PLAIN]}


def _view(flags):
    return CDSView(filter=BooleanFilter(flags))


class TestTheRowsAFigureHolds:

    def test_a_source_held_plain_counts_in_either_order(self):
        for first_filtered in (False, True):
            f = figure()
            s = ColumnDataSource({"x": [1, 2, 3], "y": [1, 2, 3]})
            kinds = [_view([True, False, True]), None]
            for v in (kinds if first_filtered else kinds[::-1]):
                if v is None:
                    f.scatter("x", "y", source=s)
                else:
                    f.scatter("x", "y", source=s, view=v)
            assert dr._dash_panel_source_rows(f) == 3, first_filtered

    def test_a_source_held_only_through_a_view_is_the_view_s(self):
        """A linked by() graph's panels share one source through views: the
        figure's own rows are the view's, whatever else it holds, in either
        order."""
        for first_filtered in (False, True):
            f = figure()
            shared = ColumnDataSource({"x": [1, 2, 3], "y": [1, 2, 3]})
            own = ColumnDataSource({"x": [1, 2], "y": [1, 2]})
            if first_filtered:
                f.scatter("x", "y", source=shared, view=_view([True, False, True]))
                f.line("x", "y", source=own)
            else:
                f.line("x", "y", source=own)
                f.scatter("x", "y", source=shared, view=_view([True, False, True]))
            assert dr._dash_panel_source_rows(f) is None, first_filtered


@requires_node
class TestAnEmptiedPanelIsHidden:

    @pytest.mark.parametrize("order", sorted(ORDERS))
    def test_after_a_move_that_empties_it(self, order):
        spec = _spec([dict(p) for p in ORDERS[order]],
                     {"filter": "foreign, type(dropdown)"}, {"by": "foreign"},
                     None, None, "")
        _, sp, dp = _write(spec)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = render_models(dr.DashRenderer(sp, dp))
        panels = [f for f in r._last_layout_root.select({"type": Plot})
                  if getattr(f, "_dash_by_panel", False)]
        assert len(panels) == 2 and all(f.visible for f in panels)
        w, cb = next((w, cb) for w, cb in zip(r.filter_widgets, r.filter_callbacks)
                     if type(w).__name__ == "Select")
        session = js_runner.JsSession(r.filter_callbacks)
        value = next(v for v, lab in w.options if lab == "Foreign")
        session.set(w, value)
        session.run(cb)

        def rows(f):
            return max((len(v) for rr in f.renderers
                        if getattr(rr, "data_source", None) is not None
                        for v in rr.data_source.data.values()), default=0)
        assert sorted(rows(f) for f in panels) == [0, 5]
        for f in panels:
            assert f.visible == (rows(f) > 0), order
