"""The served application's tests of test_stylelists.py.

Split from test_stylelists.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_stylelists.py.
"""
import pytest  # noqa: F401

import test_stylelists as _src
from split_helpers import helpers_of
from test_stylelists import (  # noqa: F401
    GlyphRenderer, _both, _check, _figures, _plots, _series, _twoway,
    drawn_renderers, mp)


class TestBothModesDrawTwowaysSeries:
    def test_marker_lists(self):
        for c in ("T01", "T03"):
            _check(c)

    def test_padding_and_extras(self):
        for c in ("T02", "T04"):
            _check(c)

    def test_shorthands(self):
        for c in ("T05", "T06", "T07", "T08", "T12", "T13", "T15", "T16",
                  "T17", "T18"):
            _check(c)

    def test_quoted_elements(self):
        for c in ("T11", "T20", "T21", "T22"):
            _check(c)

    def test_line_lists(self):
        for c in ("T10", "W30", "W36", "U40"):
            _check(c)

    def test_single_y_takes_the_first(self):
        for c in ("T09", "T19", "T26", "T32", "T33"):
            _check(c)

    def test_no_unrecognised_note(self):
        for c in ("T01", "T10", "T11", "T09"):
            for mode, (_f, w) in _both(c).items():
                assert not [m for m in w if "not a recognised" in m
                            or "not found in class color" in m], (
                    c, mode, w)


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_served_range_move_keeps_each_series_style(self):
        import served_filter_move_helpers as sfm
        spec = mp._spec(_plots("T01"), build_options={
            "scheme": "s2color", "filter": "weight, type(range)"})
        doc, _w = mp._served(spec)
        figs = _figures([m for root in doc.roots for m in root.references()])
        before = _series(figs[0])

        def rows():
            return [len(next(iter(r.data_source.data.values())))
                    for r in drawn_renderers(figs[0])
                    if isinstance(r, GlyphRenderer)]
        n0 = rows()
        sfm._move(doc, "RangeSlider", (2500.0, 4000.0))
        want = [(c, k, None) for c, k in _twoway("T01")]
        assert _series(figs[0]) == before == want
        assert rows() != n0


class TestByPanels:
    def test_every_panel_draws_each_series_style(self):
        both = _both("T01", graph_options={"by": "foreign"})
        for mode, (figs, _w) in both.items():
            panels = [f for f in figs if _series(f)]
            assert len(panels) >= 2, (mode, panels)
            want = [(c, k, None) for c, k in _twoway("T01")]
            for f in panels:
                assert _series(f) == want, mode
