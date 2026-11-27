"""The served application's tests of test_webgl_backend.py.

Split from test_webgl_backend.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_webgl_backend.py.
"""
import pytest  # noqa: F401

import test_webgl_backend as _src
from split_helpers import helpers_of
from test_webgl_backend import (  # noqa: F401
    _backends, _data, _graph, _plot, _spec, _std, dr)


class TestTheSwitchCountsDrawnRows(helpers_of(_src.TestTheSwitchCountsDrawnRows)):
    def test_a_view_counts_its_kept_rows(self):
        """A linked graph draws the link group's shared source through its
        qualifier's view: it counts the rows the view keeps, in both
        modes; the helper reads a BooleanFilter's True values, an
        IndexFilter's indices, else the source's row-id column."""
        from bokeh.models import (BooleanFilter, CDSView,
                                  ColumnDataSource, IndexFilter)
        rid = dr._dash_row_id({})
        src = ColumnDataSource({rid: list(range(30)), "y": [0.0] * 30})
        assert dr._dash_drawn_rows(src, None, rid) == 30
        assert dr._dash_drawn_rows(ColumnDataSource({"z": [0.0] * 40})) \
            == 40
        assert dr._dash_drawn_rows(src, CDSView(filter=BooleanFilter(
            booleans=[True, False, True] * 10)), rid) == 20
        assert dr._dash_drawn_rows(src, CDSView(filter=IndexFilter(
            indices=[1, 4, 9])), rid) == 3
        assert dr._dash_drawn_rows(ColumnDataSource({}), None, rid) == 0
        spec = _spec([_graph("g1", [_plot("scatter")]),
                      _graph("g2", [_plot("scatter")], in_expr="1/50")],
                     link="g1 g2")
        assert _std(spec, _data()) == {"g1": "webgl", "g2": "canvas"}
        assert _backends("srv", spec, _data()) == ["canvas", "webgl"]
