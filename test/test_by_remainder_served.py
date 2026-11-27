"""The served application's tests of test_by_remainder.py.

Split from test_by_remainder.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_remainder.py.
"""
import pytest  # noqa: F401

import test_by_remainder as _src
from split_helpers import helpers_of
from test_by_remainder import (  # noqa: F401
    dr)

pytestmark = pytest.mark.batch


class TestEmptiedPanels(helpers_of(_src.TestEmptiedPanels)):
    def test_served_hidden(self):
        tp, w, panels = self._served()
        tp._fire(w, 11000.0)
        assert [f.visible for f in panels] == [False, True]

    def test_served_restored(self):
        tp, w, panels = self._served()
        tp._fire(w, 11000.0)
        tp._fire(w, 3000.0)
        assert [f.visible for f in panels] == [True, True]


class TestTheWiring(helpers_of(_src.TestTheWiring)):
    def test_template_call(self):
        # WP-32: the template is _generate_app_source_body's; the method
        # of the old name wraps it (the sourceless renderer's stubs).
        src = "\n".join(l for l in dr.__dict__["ServerAppBuilder"]
                        ._generate_app_source_body.__code__.co_consts
                        if isinstance(l, str))
        assert "_dash_panel_visibility(_axis_figs, _axis_fmap)" in src


def test_panel_visibility_unit():
    from bokeh.models import ColumnDataSource
    from bokeh.plotting import figure
    f = figure()
    src = ColumnDataSource({"x": [1.0], "y": [2.0]})
    f.scatter("x", "y", source=src)
    f._dash_by_panel = True
    dr._dash_panel_visibility({"a": f}, {"g": [("a", "A")]})
    assert f.visible is True
    src.data = {"x": [], "y": []}
    dr._dash_panel_visibility({"a": f}, {"g": [("a", "A")]})
    assert f.visible is False
    assert dr._dash_panel_source_rows(figure()) is None
