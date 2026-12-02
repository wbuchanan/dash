"""The served application's tests of test_server_scheme.py.

Split from test_server_scheme.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_server_scheme.py.
"""
import pytest  # noqa: F401

from server_scheme_helpers import _build_doc, _figures, _first_glyph_colour
from test_server_scheme import dr, json, os


class TestSchemeColour:
    def test_the_scheme_decides_the_glyph_colour(self, tmp_path):
        doc = _build_doc(tmp_path, {"scheme": "s1mono"})
        expected = dr.SchemeParser("s1mono").default_color(0, "scatter")
        assert _first_glyph_colour(doc) == expected.lower()

    def test_two_schemes_give_two_colours(self, tmp_path):
        a = _first_glyph_colour(_build_doc(tmp_path, {"scheme": "s1mono"}))
        b = _first_glyph_colour(_build_doc(tmp_path, {"scheme": "economist"}))
        assert a != b, "the scheme changed nothing in server mode"

    def test_theme_is_honoured_when_no_scheme_is_given(self, tmp_path):
        doc = _build_doc(tmp_path, {"theme": "mono"})
        expected = dr.SchemeParser("s1mono").default_color(0, "scatter")
        assert _first_glyph_colour(doc) == expected.lower()

    def test_the_session_scheme_applies_when_nothing_else_is_asked(
            self, tmp_path):
        doc = _build_doc(tmp_path, {"session_scheme": "economist"})
        expected = dr.SchemeParser("economist").default_color(0, "scatter")
        assert _first_glyph_colour(doc) == expected.lower()

    def test_an_explicit_mcolor_still_wins_over_the_scheme(self, tmp_path):
        doc = _build_doc(tmp_path, {"scheme": "economist"},
                         plots=[{"type": "scatter", "yvar": "mpg",
                                 "xvar": "weight",
                                 "options": {"mcolor": "red"}}])
        assert _first_glyph_colour(doc) == "#ff0000"

    def test_successive_plots_walk_the_scheme_sequence(self, tmp_path):
        doc = _build_doc(tmp_path, {"scheme": "s2color"}, plots=[
            {"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}},
            {"type": "scatter", "yvar": "weight", "xvar": "mpg", "options": {}},
        ])
        figs = _figures(doc)
        cols = []
        for r in figs[0].renderers:
            c = getattr(getattr(r, "glyph", None), "fill_color", None)
            if isinstance(c, str) and c.startswith("#"):
                cols.append(c.lower())
        assert len(cols) >= 2 and cols[0] != cols[1], (
            "every plot in a graph got the same colour"
        )


class TestSchemeChrome:
    def test_the_plot_region_takes_the_schemes_colour(self, tmp_path):
        doc = _build_doc(tmp_path, {"scheme": "economist"})
        sch = dr.SchemeParser("economist")
        assert _figures(doc)[0].background_fill_color == sch.plotregion_color

    def test_a_scheme_that_draws_no_grid_draws_no_grid(self, tmp_path):
        """s1mono draws neither grid; dash drew both regardless."""
        doc = _build_doc(tmp_path, {"scheme": "s1mono"})
        fig = _figures(doc)[0]
        assert all(g.grid_line_color is None for g in fig.xgrid)
        assert all(g.grid_line_color is None for g in fig.ygrid)

    def test_a_scheme_that_draws_a_grid_draws_it(self, tmp_path):
        doc = _build_doc(tmp_path, {"scheme": "s2color"})
        fig = _figures(doc)[0]
        # The expected value comes from the ground-truth fixture, NOT from
        # SchemeParser("s2color") -- the very parser the served app uses.
        # Comparing the served grid against the parser's own reading passed
        # even if the parser were wrong about the grid, since both sides
        # would then agree (24sep2026).  Stata's s2color draws the y-axis
        # (vertical) major grid and not the x-axis one.
        with open(os.path.join(os.path.dirname(__file__), "fixtures",
                               "scheme_truth.json"), encoding="utf-8") as fh:
            truth = json.load(fh)["s2color"]
        expect_grid = (truth["draw_major_hgrid"] == "yes"
                       or truth["draw_major_vgrid"] == "yes")
        assert expect_grid is True          # s2color draws its vgrid
        drawn = [g.grid_line_color for g in fig.xgrid] + \
                [g.grid_line_color for g in fig.ygrid]
        assert any(c is not None for c in drawn) == expect_grid


class TestSchemeMarkersAndDashes:
    """The scheme decides more than colour, and none of it reached here."""

    def test_the_marker_comes_from_the_scheme(self, tmp_path):
        doc = _build_doc(tmp_path, {"scheme": "s2color"})
        expected = dr.SchemeParser("s2color").default_symbol(0)
        markers = [r.glyph.marker for r in _figures(doc)[0].renderers
                   if hasattr(getattr(r, "glyph", None), "marker")]
        assert markers and markers[0] == expected

    def test_a_second_series_gets_the_second_marker(self, tmp_path):
        """Every scatter was a circle, however many shared the figure."""
        doc = _build_doc(tmp_path, {"scheme": "s2color"}, plots=[
            {"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}},
            {"type": "scatter", "yvar": "weight", "xvar": "mpg", "options": {}},
        ])
        sch = dr.SchemeParser("s2color")
        markers = [r.glyph.marker for r in _figures(doc)[0].renderers
                   if hasattr(getattr(r, "glyph", None), "marker")]
        assert markers[:2] == [sch.default_symbol(0), sch.default_symbol(1)]

    def test_an_explicit_msymbol_still_wins(self, tmp_path):
        doc = _build_doc(tmp_path, {"scheme": "s2color"},
                         plots=[{"type": "scatter", "yvar": "mpg",
                                 "xvar": "weight",
                                 "options": {"msymbol": "square"}}])
        markers = [r.glyph.marker for r in _figures(doc)[0].renderers
                   if hasattr(getattr(r, "glyph", None), "marker")]
        assert markers and markers[0] == "square"

    def test_the_marker_size_comes_from_the_scheme(self, tmp_path):
        doc = _build_doc(tmp_path, {"scheme": "s2color"})
        expected = dr.SchemeParser("s2color").default_marker_size(0)
        sizes = [r.glyph.size for r in _figures(doc)[0].renderers
                 if hasattr(getattr(r, "glyph", None), "size")]
        assert sizes and sizes[0] == expected

    def test_a_line_takes_the_schemes_dash_pattern(self, tmp_path):
        doc = _build_doc(tmp_path, {"scheme": "s2color"},
                         plots=[{"type": "line", "yvar": "mpg",
                                 "xvar": "weight", "options": {}}])
        expected = dr.SchemeParser("s2color").default_line_pattern(0)
        dashes = [r.glyph.line_dash for r in _figures(doc)[0].renderers
                  if hasattr(getattr(r, "glyph", None), "line_dash")]
        assert dashes and list(dashes[0]) == list(expected)

    def test_an_explicit_lpattern_still_wins(self, tmp_path):
        doc = _build_doc(tmp_path, {"scheme": "s2color"},
                         plots=[{"type": "line", "yvar": "mpg",
                                 "xvar": "weight",
                                 "options": {"lpattern": "dash"}}])
        dashes = [r.glyph.line_dash for r in _figures(doc)[0].renderers
                  if hasattr(getattr(r, "glyph", None), "line_dash")]
        assert dashes and list(dashes[0]) == [8, 4]
