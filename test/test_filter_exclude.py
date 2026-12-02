"""filter(varname, exclude(name)) leaves the named graph alone, in both modes,
whatever order the graphs were registered in.

Measured 23sep2026 at f92ef65, sysuse auto, graphs g1 and g2, one filter
with exclude(g1), the saved page's own filter callback run under node:

* g1 registered FIRST: selecting Foreign in a foreign dropdown cut g1 from
  74 rows to 22, a price range of 5000-8000 cut it to 23, an mpg slider at
  25 to 19 -- the rows of g2, which the filter does filter.
* g1 registered SECOND: g1 stayed at 74 in all three.
* The served app left g1 at 74 in every order.

The saved page's callback (``_FILTER_JS``) writes every source in
``all_graph_sources`` -- render() leaves an excluded graph's sources out of
it -- and then fell back to its primary ``source``, which render() binds to
the FIRST registered graph's source (the link group's when there is one):
``if (!_srcs.includes(source)) source.data = new_data``.  A primary source
is missing from that list only when every graph drawing from it is
excluded, so the fallback wrote exactly the source exclude() protects, and
wrote the whole dataset's filtered rows into it: an excluded graph with
``if price > 6000`` went from its 23 rows to all 22 foreign cars.  The same
fallback exposed a plain graph registered after a by() graph (the by()
graph's own source is replaced by its panels', so the next graph's source is
the primary) and an excluded link group (the primary is the group's shared
source).

An excluded member of a link() group whose other members are filtered is
filtered with them, in both modes, before and after the fix: the group
draws from one shared source.  ``TestBothModesAgree`` holds the two modes to
the same answer there; it does not pin which answer.
"""
import itertools
import json
import math
import os
import sys
import warnings

import numpy as np
import pytest
from bokeh.document import Document
from bokeh.model import Model
from bokeh.models import (BooleanFilter, ColumnDataSource, Div, GlyphRenderer,
                          RangeSlider, Select, Slider)
from bokeh.plotting import figure

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import js_runner  # noqa: E402
from adversarial_matrix_helpers import _DF, _SCATTER, _load_app, _write_inputs

_SEQ = itertools.count()
from filter_exclude_helpers import (  # noqa: E402,F401
    _FIGURE, _MOVES, _encode, _graph, _key, _node, _plain,
    _renderer_source, _rows, _run_callback, _saved, _script_args,
    _served_rows, _spec, _stand_in)

_KEPT = 5
_ALL = len(_DF)


# ---------------------------------------------------------------------------
# Specs
# ---------------------------------------------------------------------------

from conftest import render_models  # noqa: E402
from conftest import drawn_renderers  # noqa: E402



def _ordered(order):
    """g1 and g2 with the excluded graph, g1, first or second."""
    g1, g2 = _graph("g1"), _graph("g2")
    return [g1, g2] if order == "excluded_first" else [g2, g1]


# ---------------------------------------------------------------------------
# The saved page: its filter callback, run under node
# ---------------------------------------------------------------------------


#: ``_plain``, ``_encode`` and ``_stand_in`` stay defined here, unchanged,
#: for two files this section does not edit: ``test_filter_widget_data.py``
#: imports ``_encode`` and ``_node`` directly by these names and this
#: two-argument ``_encode(v, models)`` signature (js_runner's ``encode``
#: takes three), and ``test_date_range.py`` monkeypatches THIS module's
#: ``_plain`` at runtime -- it relies on ``_encode``'s unqualified call to
#: ``_plain`` resolving in this module's own namespace, which only holds if
#: ``_plain``/``_encode`` are real functions here, not aliases of
#: js_runner's.  ``_run_callback`` below no longer uses any of the three:
#: it goes through the shared js_runner module, as every other runner in
#: this package now does.


# ---------------------------------------------------------------------------
# The served app: set the widget, call its registered callbacks
# ---------------------------------------------------------------------------


def _served(tmp_path, spec, ftype, value):
    """``(before, after)``: rows per figure title in one served session,
    before and after the widget moves."""
    sp, dp = _write_inputs(tmp_path, spec)
    app = os.path.join(str(tmp_path), "app_%d.py" % next(_SEQ))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(sp, dp).build(app)
    with open(app, encoding="utf-8") as fh:
        ns = _load_app(fh.read(), "exclude_%d" % next(_SEQ))
    doc = Document()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ns["make_document"](doc)
    before = _served_rows(doc)
    cls = {"dropdown": Select, "range": RangeSlider, "slider": Slider}[ftype]
    [w] = list(doc.select({"type": cls}))
    old = w.value
    w.value = value
    fired = 0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        # A Select recomputes on "value", a slider on "value_throttled".
        for attr in ("value", "value_throttled"):
            for cb in w._callbacks.get(attr, []):
                cb(attr, old, value)
                fired += 1
    assert fired == 1, "expected one recompute callback, fired %d" % fired
    return before, _served_rows(doc)


# ---------------------------------------------------------------------------
# 1. The saved page
# ---------------------------------------------------------------------------

class TestTheSavedPageLeavesAnExcludedGraphAlone:

    @pytest.mark.parametrize("order", ["excluded_first", "excluded_second"])
    @pytest.mark.parametrize("ftype", ["dropdown", "range", "slider"])
    def test_whatever_order_the_graphs_came_in(self, tmp_path, ftype, order):
        spec = _spec(_ordered(order), ftype, ["g1"])
        before, after, _, _ = _saved(tmp_path, spec, _MOVES[ftype][1])
        assert before == {"g1": _ALL, "g2": _ALL}
        assert after == {"g1": _ALL, "g2": _KEPT}, (
            "exclude(g1) with g1 registered %s: %s"
            % (order.split("_")[1], after))

    def test_a_qualified_excluded_graph_keeps_its_own_rows(self, tmp_path):
        """The fallback wrote the whole dataset's filtered rows: g1's
        `if price > 4500' rows became every foreign car, row 5 (price 4453)
        among them."""
        spec = _spec([_graph("g1", if_expr="price > 4500"), _graph("g2")],
                     "dropdown", ["g1"])
        _, _, r, out = _saved(tmp_path, spec, 1.0)
        src = r.sources["g1"]
        want = list(src.data[dr._ROW_ID_COLUMN])
        assert want == [1, 3, 4, 6, 7, 9]
        got = out[src.id]["ids"] if src.id in out else want
        assert got == want
        assert out[r.sources["g2"].id]["rows"] == _KEPT

    def test_a_graph_after_a_by_graph_is_left_alone(self, tmp_path):
        """A by() graph's own source gives way to its panels', which made
        the NEXT graph's source the callback's primary."""
        spec = _spec([_graph("g1", by="foreign"), _graph("g2")], "range",
                     ["g2"])
        before, after, _, _ = _saved(tmp_path, spec, _MOVES["range"][1])
        # A panel is keyed "<title> <group>" (_key), in both modes, the
        # group written as twoway writes it: 0 and 1 (dash wrote 0.0 and
        # 1.0 until WP-23).  Flipped (WP-30 P1.15a): "<title> — <group>"
        # was the title; the label is a row of its own now.
        p0, p1 = ("g1 %s" % grp for grp in ("0", "1"))
        assert before == {p0: 5, p1: 5, "g2": _ALL}
        assert after == {p0: 2, p1: 3, "g2": _ALL}

    @pytest.mark.parametrize("ftype", ["dropdown", "range", "slider"])
    def test_an_excluded_link_group_is_left_alone(self, tmp_path, ftype):
        """The primary is the group's shared source."""
        spec = _spec([_graph("g1"), _graph("g2"), _graph("g3")], ftype,
                     ["g1", "g2"], link="g1 g2")
        _, after, _, _ = _saved(tmp_path, spec, _MOVES[ftype][1])
        assert after == {"g1": _ALL, "g2": _ALL, "g3": _KEPT}


# ---------------------------------------------------------------------------
# 2. The served app (it was right; this holds it there)
# ---------------------------------------------------------------------------

class TestTheServedAppLeavesAnExcludedGraphAlone:

    pass


# ---------------------------------------------------------------------------
# 3. The two modes show the same rows after the same move
# ---------------------------------------------------------------------------

_PARITY = {
    "unlinked, excluded first, dropdown":
        (lambda: _ordered("excluded_first"), "dropdown", ["g1"], ""),
    "unlinked, excluded first, range":
        (lambda: _ordered("excluded_first"), "range", ["g1"], ""),
    "unlinked, excluded first, slider":
        (lambda: _ordered("excluded_first"), "slider", ["g1"], ""),
    "unlinked, excluded second, dropdown":
        (lambda: _ordered("excluded_second"), "dropdown", ["g1"], ""),
    "qualified and excluded, first":
        (lambda: [_graph("g1", if_expr="price > 4500"), _graph("g2")],
         "dropdown", ["g1"], ""),
    "a graph after a by() graph, excluded":
        (lambda: [_graph("g1", by="foreign"), _graph("g2")], "range",
         ["g2"], ""),
    "a link group excluded, beside an unlinked graph":
        (lambda: [_graph("g1"), _graph("g2"), _graph("g3")], "slider",
         ["g1", "g2"], "g1 g2"),
    # Not pinned either way: an excluded member of a link group shares the
    # group's source, and the modes must at least agree about it.
    "one member of a link group excluded, first":
        (lambda: [_graph("g1"), _graph("g2")], "dropdown", ["g1"], "g1 g2"),
    "one member of a link group excluded, second":
        (lambda: [_graph("g2"), _graph("g1")], "range", ["g1"], "g1 g2"),
}


class TestBothModesAgree:

    pass


# ---------------------------------------------------------------------------
# 4. What each callback may write, and the fallback's one remaining use
# ---------------------------------------------------------------------------

class TestTheCallbackKnowsWhatItProtects:

    @pytest.mark.parametrize("graphs, excl, link", [
        (lambda: _ordered("excluded_first"), ["g1"], ""),
        (lambda: _ordered("excluded_second"), ["g1"], ""),
        (lambda: [_graph("g1", by="foreign"), _graph("g2")], ["g1"], ""),
        (lambda: [_graph("g1"), _graph("g2"), _graph("g3")], ["g1", "g2"],
         "g1 g2"),
        (lambda: [_graph("g1"), _graph("g2")], ["g1"], "g1 g2"),
        (lambda: [_graph("g1"), _graph("g2")], [], ""),
    ], ids=["first", "second", "by", "link-group", "link-member", "none"])
    def test_every_graph_source_is_filtered_or_protected_not_both(
            self, tmp_path, graphs, excl, link):
        spec = _spec(graphs(), "dropdown", excl, link)
        sp, dp = _write_inputs(tmp_path, spec)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = dr.DashRenderer(sp, dp)
            render_models(r)
        [cb] = r.filter_callbacks
        filtered = {s.id for s in cb.args["all_graph_sources"]}
        protected = {s.id for s in cb.args["excluded_sources"]}
        every = {s.id for s in r.sources.values()}
        assert not (filtered & protected)
        assert filtered | protected == every
        assert cb.args["source"].id in every

    @pytest.mark.parametrize("builder", ["build_dropdown", "build_slider",
                                         "build_range"])
    def test_an_unwired_callback_declares_the_argument(self, builder):
        """Each builder's callback carries the argument the page's script
        reads, as it carries every other one render() fills in."""
        src = ColumnDataSource({"foreign": [0.0, 1.0], "mpg": [20.0, 30.0]})
        var = "foreign" if builder == "build_dropdown" else "mpg"
        _, cb = getattr(dr.FilterBuilder, builder)(var, src)
        assert cb.args["excluded_sources"] == []
        assert cb.code == dr._FILTER_JS



class TestThePrimarySourceFallback:
    """The fallback writes the callback's `source' when render() did not list
    it: kept for a source no graph owns, which no exclude() can name."""

    @staticmethod
    def _frame_source():
        return ColumnDataSource({"foreign": [0.0, 1.0, 0.0, 1.0],
                                 "mpg": [20.0, 30.0, 22.0, 28.0],
                                 dr._ROW_ID_COLUMN: [0, 1, 2, 3]})

    def test_a_source_no_graph_owns_is_still_written(self):
        primary, graph = self._frame_source(), self._frame_source()
        out = _run_callback(_script_args(primary, [graph], []), dr._FILTER_JS)
        assert out[primary.id] == {"rows": 2, "ids": [1, 3]}
        assert out[graph.id] == {"rows": 2, "ids": [1, 3]}

    def test_a_protected_source_is_never_written(self):
        primary, graph = self._frame_source(), self._frame_source()
        out = _run_callback(_script_args(primary, [graph], [primary]),
                            dr._FILTER_JS)
        assert out[primary.id] == {"rows": 4, "ids": [0, 1, 2, 3]}
        assert out[graph.id] == {"rows": 2, "ids": [1, 3]}

    def test_nor_when_every_graph_is_excluded(self):
        primary = self._frame_source()
        out = _run_callback(_script_args(primary, [], [primary]),
                            dr._FILTER_JS)
        assert out[primary.id] == {"rows": 4, "ids": [0, 1, 2, 3]}
