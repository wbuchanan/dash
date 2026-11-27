"""The served application's tests of test_server_build_options.py.

Split from test_server_build_options.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_server_build_options.py.
"""
import pytest  # noqa: F401

import test_server_build_options as _src
from split_helpers import helpers_of
from test_server_build_options import (  # noqa: F401
    Div, Row, Tabs, _app_source, _find, _grid_shape, _has_sidebar,
    _make_doc)


class TestLayout:
    def test_layout_n_by_m_is_honoured(self, tmp_path):
        """layout() is rows then columns, as the standalone path reads it."""
        doc = _make_doc(tmp_path, {"layout": "1 4"}, n_graphs=4)
        assert _grid_shape(doc) == (1, 4)
        doc = _make_doc(tmp_path, {"layout": "4 1"}, n_graphs=4)
        assert _grid_shape(doc) == (4, 1)

    def test_a_different_layout_gives_a_different_grid(self, tmp_path):
        wide = _make_doc(tmp_path, {"layout": "4 1"}, n_graphs=4)
        tall = _make_doc(tmp_path, {"layout": "1 4"}, n_graphs=4)
        assert _grid_shape(wide) != _grid_shape(tall)

    def test_auto_still_squares_the_grid(self, tmp_path):
        doc = _make_doc(tmp_path, {"layout": "auto"}, n_graphs=4)
        assert _grid_shape(doc) == (2, 2)

    def test_a_malformed_layout_falls_back_to_auto(self, tmp_path):
        doc = _make_doc(tmp_path, {"layout": "not a grid"}, n_graphs=4)
        assert _grid_shape(doc) == (2, 2)


class TestTabs:
    def test_tabs_produce_a_tab_strip(self, tmp_path):
        doc = _make_doc(tmp_path, {"tabs": "First: g1 g2 / Second: g3 g4"},
                        n_graphs=4)
        tabs = _find(doc, Tabs)
        assert tabs, "tabs() produced no Tabs widget in server mode"
        assert [p.title for p in tabs[0].tabs] == ["First", "Second"]

    def test_no_tabs_option_means_no_tab_strip(self, tmp_path):
        doc = _make_doc(tmp_path, {}, n_graphs=4)
        assert not _find(doc, Tabs)

    def test_a_name_that_is_not_registered_is_dropped(self, tmp_path):
        """Only registered names may be placed — same rule as standalone."""
        doc = _make_doc(tmp_path, {"tabs": "Only: g1 no_such_graph"},
                        n_graphs=4)
        tabs = _find(doc, Tabs)
        assert tabs and [p.title for p in tabs[0].tabs] == ["Only"]


class TestFilterPosition:
    def test_filterposition_left_builds_a_sidebar(self, tmp_path):
        """The same fixed-width column the standalone path builds.

        A bare `assert some Row exists' passes either way -- the top bar is
        itself a row -- so this asserts the sidebar's own shape.
        """
        doc = _make_doc(tmp_path,
                        {"filter": "foreign, type(dropdown)",
                         "filter_position": "left"}, n_graphs=2)
        assert _has_sidebar(doc), (
            "filterposition(left) produced no sidebar in server mode"
        )

    def test_filterposition_top_does_not(self, tmp_path):
        doc = _make_doc(tmp_path,
                        {"filter": "foreign, type(dropdown)",
                         "filter_position": "top"}, n_graphs=2)
        assert not _has_sidebar(doc)
        assert _find(doc, Row), "the top filter bar is still a row"


class TestSubtitle:
    def test_subtitle_is_rendered(self, tmp_path):
        doc = _make_doc(tmp_path, {"title": "T", "subtitle": "S"}, n_graphs=2)
        text = " ".join(d.text for d in _find(doc, Div))
        assert "S" in text, "subtitle() is drawn nowhere in server mode"

    def test_subtitle_is_escaped(self, tmp_path):
        doc = _make_doc(tmp_path,
                        {"title": "T", "subtitle": "<script>alert(1)</script>"},
                        n_graphs=2)
        text = " ".join(d.text for d in _find(doc, Div))
        assert "<script>" not in text


class TestTheAppHeader(helpers_of(_src.TestTheAppHeader)):
    def test_it_names_how_dash_runs_it(self, tmp_path):
        src = _app_source(tmp_path)
        head = src.split('"""', 2)[1]
        assert "# Launch with: python <this_file.py>" in head, head
        assert "dash serve" in head, head
        assert "bokeh serve <this_file.py>" not in src

    def test_no_size_map_is_emitted(self, tmp_path):
        assert "_SIZE_MAP =" not in _app_source(tmp_path)
