"""The graph families' part of the renderer (dash_render_graph.py, WP-52
GW-1) and the command forms' (dash_render_cmd.py, WP-54): a part's table
of plot types is read when the tables before it hold no such type, and
never before them.
"""
from __future__ import annotations

import os
import sys
import warnings

import pandas as pd
from bokeh.models import ColumnDataSource
from bokeh.plotting import figure

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import dash_render as dr  # noqa: E402
from colorvar_options_helpers import _main  # noqa: E402
from conftest import render_models  # noqa: E402
from server_layer_defects_helpers import _write, make_spec  # noqa: E402


def _draw(ptype):
    """What ``_dash_add_glyph`` drew for a layer of *ptype* on y and x, the
    figure, and the warnings it gave."""
    fig = figure()
    source = ColumnDataSource(pd.DataFrame(
        {"x": [1.0, 2.0, 3.0], "y": [2.0, 4.0, 3.0]}))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        out = dr._dash_add_glyph(dr.GlyphMapper(), fig, source, ptype,
                                 "y", "x", {})
    return out, fig, [str(w.message) for w in caught]


class TestTheFamilyTable:

    def test_a_family_key_draws_after_the_twoway_tables_miss(
            self, monkeypatch):
        def shape(fig, source, yvar, xvar, options, view=None, color_idx=0):
            return fig.scatter(xvar, yvar, source=source, size=7)

        def never(*args, **kwargs):
            raise AssertionError("a family key replaced a twoway type")

        monkeypatch.setattr(
            dr, "_dash_family_dispatch",
            lambda mapper: {"q5203shape": shape, "scatter": never},
            raising=False)

        def layers(fig, source, yvar, xvar, options, view=None, color_idx=0):
            return fig.scatter(xvar, yvar, source=source, size=9)

        monkeypatch.setattr(
            dr, "_dash_cmd_dispatch",
            lambda mapper: {"q5402cmd": layers, "q5203shape": never,
                            "scatter": never},
            raising=False)

        def extra(fig, source, yvar, xvar, options, view=None, color_idx=0):
            return fig.scatter(xvar, yvar, source=source, size=11)

        monkeypatch.setattr(
            dr, "_dash_extra_dispatch",
            lambda mapper: {"q5902type": extra, "q5402cmd": never,
                            "q5203shape": never, "scatter": never},
            raising=False)

        out, fig, said = _draw("q5203shape")
        assert out.glyph.size == 7
        assert not [s for s in said if "no glyph mapper" in s], said

        out, fig, said = _draw("q5402cmd")
        assert out.glyph.size == 9
        assert not [s for s in said if "no glyph mapper" in s], said

        out, fig, said = _draw("q5902type")
        assert out.glyph.size == 11
        assert not [s for s in said if "no glyph mapper" in s], said

        out, fig, said = _draw("scatter")
        assert _main(fig).glyph.size != 7

        out, fig, said = _draw("q5203none")
        assert out is None
        assert [s for s in said if "no glyph mapper" in s], said

    def test_a_page_builds_and_no_family_key_is_a_twoway_type(
            self, tmp_path):
        spec = make_spec([{"type": "scatter", "yvar": "mpg",
                           "xvar": "weight", "options": {}}])
        _, sp, dp = _write(tmp_path, spec)
        r = render_models(dr.DashRenderer(sp, dp))
        fig = list(r.figures.values())[0]
        assert type(_main(fig).glyph).__name__ == "Scatter"

        table = dr._dash_family_dispatch(dr.GlyphMapper())
        assert isinstance(table, dict)
        assert not set(table) & set(dr._dash_plot_type_names())

        cmds = dr._dash_cmd_dispatch(dr.GlyphMapper())
        assert isinstance(cmds, dict)
        assert not set(cmds) & (set(table) | set(dr._dash_plot_type_names()))
        assert all(k.startswith("c_") for k in cmds)

        extras = dr._dash_extra_dispatch(dr.GlyphMapper())
        assert isinstance(extras, dict)
        assert not set(extras) & (set(cmds) | set(table)
                                  | set(dr._dash_plot_type_names()))
