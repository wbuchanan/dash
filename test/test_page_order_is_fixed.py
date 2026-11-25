"""The same command writes the same page every time.

BUGS.md "A page lists some of its models in an order that differs from one
run to the next" (found 25nov2026 while the architecture work's baseline was
taken): four lists of a page followed the memory addresses Python happened
to give the models, or a set of names, so two runs of one command wrote two
different pages -- the same models, listed in another order:

1. the width-scale callback's ``plots``, ``entries`` and ``follows``
   (``_dash_width_scale``: the plots came from ``_dash_refs``, a set);
2. the tools inside each grouped tool of a grid's toolbar, and
3. which of two groups of one kind of tool (a by() graph's two hover
   groups) came first (Bokeh's ``gridplot()`` finds a cell's plots through
   ``select()``, which walks a set; ``_dash_tool_order`` puts them back);
4. the columns of the source a served link() group shares (the names were
   gathered in a set).

Nothing drawn differed (.archplan/arch0-report.md section 3).  Each list is
now in the order the models were made, which their ids carry, and the
columns in the order the graphs name them.
"""
import json
import os
import subprocess
import sys

import pytest
from bokeh.layouts import column, gridplot
from bokeh.models import HoverTool, PanTool, Plot, ToolProxy
from bokeh.plotting import figure

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, ".."))
sys.path.insert(0, _REPO)
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402


def _n(model):
    return int(model.id[1:])


def _fig():
    f = figure(width=300, height=200, tools="pan")
    f.scatter([1, 2], [1, 2])
    return f


class TestMadeOrder:

    def test_models_sort_in_the_order_they_were_made(self):
        figs = [_fig() for _ in range(12)]
        assert sorted(reversed(figs), key=dr._dash_made_order) == figs

    def test_the_number_is_read_as_a_number(self):
        class M:
            def __init__(self, i):
                self.id = i
        ids = ["p10000", "p999", "p1001"]
        assert [m.id for m in sorted(map(M, ids), key=dr._dash_made_order)] == \
            ["p999", "p1001", "p10000"]

    def test_an_id_of_another_form_sorts_after_by_its_text(self):
        class M:
            def __init__(self, i):
                self.id = i
        ids = ["b-uuid", "p12", "a-uuid", ""]
        assert [m.id for m in sorted(map(M, ids), key=dr._dash_made_order)] == \
            ["p12", "", "a-uuid", "b-uuid"]


class TestTheWidthScaleLists:
    """``_dash_width_scale`` reads the plots through ``_dash_refs``; the
    lists it writes must not follow the order that walk happens to take."""

    def _lists(self, monkeypatch, reverse, grid=False):
        figs = [_fig() for _ in range(4)]
        for f in figs:
            f._dash_by_mb = True
            f.min_border_left = 7
            f.min_border_right = 9
        root = gridplot([figs]) if grid else column(*figs)
        real = dr._dash_refs

        def walked(model):
            return sorted(real(model), key=_n, reverse=reverse)

        monkeypatch.setattr(dr, "_dash_refs", walked)
        cb = dr._dash_width_scale(figs[0], [root], 720.0,
                                  grid=root if grid else None)
        assert cb is not None
        plots = [m.id for m in cb.args["plots"]]
        borders = [(e[0].id, e[1]) for e in cb.args["entries"]
                   if isinstance(e[0], Plot) and e[1].startswith("min_border_")]
        return figs, plots, borders

    def test_the_plots_are_listed_in_the_order_they_were_made(self, monkeypatch):
        figs, forward, _ = self._lists(monkeypatch, reverse=False)
        assert forward == sorted(forward, key=lambda i: int(i[1:]))
        assert set(f.id for f in figs) <= set(forward)

    def test_the_plots_do_not_follow_the_walk(self, monkeypatch):
        _, plots, _ = self._lists(monkeypatch, reverse=True)
        assert plots == sorted(plots, key=lambda i: int(i[1:]))

    def test_a_by_grids_panel_borders_do_not_follow_the_walk(self, monkeypatch):
        _, _, borders = self._lists(monkeypatch, reverse=True, grid=True)
        assert len(borders) == 8
        assert borders == sorted(borders, key=lambda b: (int(b[0][1:]), b[1]))


class TestTheToolOrder:

    def _grid(self):
        figs = [_fig() for _ in range(3)]
        for f in figs:
            f.add_tools(HoverTool(tooltips=[("x", "@x")]))
        figs[2].add_tools(HoverTool(tooltips=[("y", "@y")]))
        return figs, gridplot([figs])

    def test_a_grouped_tools_members_are_in_the_order_they_were_made(self):
        _, grid = self._grid()
        for t in grid.toolbar.tools:
            if isinstance(t, ToolProxy):
                t.tools = list(reversed(t.tools))
        dr._dash_tool_order(grid)
        for t in grid.toolbar.tools:
            if isinstance(t, ToolProxy):
                assert [_n(x) for x in t.tools] == sorted(_n(x) for x in t.tools)

    def test_two_groups_of_one_kind_of_tool_keep_the_order_they_were_made_in(self):
        _, grid = self._grid()
        tools = list(grid.toolbar.tools)
        hover = [k for k, t in enumerate(tools) if isinstance(t, ToolProxy)
                 and isinstance(t.tools[0], HoverTool)]
        assert len(hover) == 2 and hover[1] == hover[0] + 1
        want = [t.id for t in tools]
        tools[hover[0]], tools[hover[1]] = tools[hover[1]], tools[hover[0]]
        grid.toolbar.tools = tools
        dr._dash_tool_order(grid)
        assert [t.id for t in grid.toolbar.tools] == want

    def test_tools_of_different_kinds_keep_their_places(self):
        _, grid = self._grid()
        kinds = [type(t.tools[0]).__name__ if isinstance(t, ToolProxy)
                 else type(t).__name__ for t in grid.toolbar.tools]
        dr._dash_tool_order(grid)
        assert kinds == [type(t.tools[0]).__name__ if isinstance(t, ToolProxy)
                         else type(t).__name__ for t in grid.toolbar.tools]
        assert kinds[0] == PanTool.__name__

    def test_a_model_with_no_toolbar_is_returned_as_it_is(self):
        col = column(_fig())
        assert dr._dash_tool_order(col) is col
        assert dr._dash_tool_order(None) is None


#: Frozen entries of the output record that showed each of the four lists
#: in two orders, and others rendered before them so that each process has
#: its own history (the order followed the addresses Python handed out).
_SHOWED_IT = (
    "corpus/contour by() shared cuts",
    "corpus/histogram under by(, total)",
    "corpus/CV-3 K1: colorvar(rep) colordiscrete key cell",
    "corpus/two graphs, link()",
    "corpus/everything at once",
)
_HISTORIES = (
    (),
    ("corpus/colorvar()", "corpus/layout(bs)"),
    ("corpus/a filter on a faceted graph", "corpus/colorvar() colordiscrete",
     "corpus/by() on two variables"),
)


@pytest.mark.batch  # three processes, each rendering up to eight dashboards
def test_three_processes_write_the_same_pages(tmp_path):
    """Both modes of five dashboards, rendered in three processes with
    different hash seeds and different histories, compared with no list
    taken as a bag (DASH_ARCH_STRICT)."""
    record = os.path.join(_REPO, "scripts", "arch", "record.py")
    got = []
    for k, before in enumerate(_HISTORIES):
        out = tmp_path / ("r%d.json" % k)
        args = [sys.executable, record, "model", "--jobs", "1", "--out", str(out)]
        for i in before + _SHOWED_IT:
            args += ["--only", i]
        env = dict(os.environ, DASH_ARCH_STRICT="1", PYTHONHASHSEED=str(k + 1))
        done = subprocess.run(args, capture_output=True, text=True, env=env)
        assert done.returncode == 0, done.stdout + done.stderr
        with open(out, encoding="utf-8") as fh:
            records = json.load(fh)["records"]
        got.append({i: records[i] for i in _SHOWED_IT})
    for i in _SHOWED_IT:
        for part in ("saved", "served"):
            assert "error" not in got[0][i][part], got[0][i][part]
            digests = {g[i][part]["full"] for g in got}
            assert len(digests) == 1, (i, part)
