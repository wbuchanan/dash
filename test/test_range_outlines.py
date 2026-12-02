"""rarea and rbar outlines from the scheme (WP-31 E8).

Measured in StataNow 19.5 (`graph export' SVG, 16oct2026;
test/fixtures/colour_width_edges_truth.json ol.*,
scripts/extract_colour_width_edges_truth.do): twoway strokes rarea's
polygon in color p# (navy #1a476f under s2color, #90353b under
pstyle(p2), #1a85ff under stcolor) at twice the medium line's width,
clipped to the polygon so its inner half shows -- as wide as `line ...,
lwidth(medium)' (8.64 of 17.28 SVG units) -- and outlines each rbar in
color p# (the fill is that colour at inten80).  dash drew rarea with no
stroke and rbar with an invisible (alpha 0) Bokeh-default line.

rarea's outline is two Lines on the layer's own source, the lower and
upper bounds, styled from SchemeParser.p_other_band_styles (the
linestyle p#other chain, which ends at the same colour and width as
twoway's p#area chain); twoway's closing edges at the two x ends are not
drawn (documented).
"""
import json
import os
import sys

import pytest
from bokeh.models import GlyphRenderer

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
from scheme_resolution_helpers import MODES, _draw  # noqa: E402
from server_layer_defects_helpers import plot_for  # noqa: E402

with open(os.path.join(_HERE, "fixtures", "colour_width_edges_truth.json"),
          encoding="utf-8") as _fh:
    TRUTH = json.load(_fh)

T = dr.OptionTranslator
#: dash's pixels per twoway SVG unit (0.1 pt).
PX_PER_UNIT = 0.1 * T.PX_PER_PT


def _stroke(key, tag):
    """(colour, visible width in SVG units) of the probe's stroked shape."""
    for e in TRUTH[key]["elements"]:
        if e[0] == tag and e[2] not in ("", "none", "#eaf2f3", "#ffffff",
                                        "#f0f0f0", "#000000"):
            w = float(e[3])
            return e[2], (w / 2 if e[7] == "clip" else w)
    raise AssertionError(key)


def _renderers(mode, plots, scheme="s2color"):
    d = _draw(tp._spec(plots, {"scheme": scheme}), mode)
    return [r for r in d.figures[0].renderers
            if isinstance(r, GlyphRenderer) and not dr._dash_is_swatch(r)]


def _rarea(mode, options=None, scheme="s2color"):
    return _renderers(mode, [plot_for("rarea", dict(options or {}))], scheme)


@pytest.mark.parametrize("mode", MODES)
class TestRareaOutline:
    @pytest.mark.parametrize("key, options, scheme", [
        ("ol.rarea", {}, "s2color"),
        ("ol.rarea_p2", {"pstyle": "p2"}, "s2color"),
        ("ol.rarea_stcolor", {}, "stcolor")])
    def test_two_outlines(self, mode, key, options, scheme):
        rs = _rarea(mode, options, scheme)
        # Flipped (S3 batch 6): the closing edges twoway strokes at the
        # first and last x (marker_fidelity_truth.json E01) are a Segment
        # after the two bounds, styled as they are.
        assert [type(r.glyph).__name__ for r in rs] == ["VArea", "Line",
                                                        "Line", "Segment"]
        assert "dash_rarea_closing" in rs[3].tags
        for p in ("line_color", "line_width", "line_alpha"):
            assert getattr(rs[3].glyph, p) == getattr(rs[2].glyph, p)
        rs = rs[:3]
        colour, width = _stroke(key, "use")
        # As wide as the scheme's medium line, as twoway's visible half is
        # (ol.line_medium).  Under stcolor twoway's units follow its
        # 4.5-inch graph (9.72) while dash draws relative widths at 2.88 pt
        # per unit on a browser-sized figure (D29), so there the outline is
        # held to dash's own line (test_subopt_colours.py::
        # TestWidthsUnderTheSchemesReference).
        line_w = _renderers(mode, [plot_for("line")], scheme)[0].glyph.line_width
        for r in rs[1:]:
            assert "dash_rarea_outline" in r.tags
            assert r.glyph.line_color == colour
            assert r.glyph.line_width == pytest.approx(line_w)
            if scheme == "s2color":
                assert r.glyph.line_width == pytest.approx(
                    width * PX_PER_UNIT)
            assert list(r.glyph.line_dash) == []
            assert r.data_source is rs[0].data_source
        # Flipped (WP-47 basic:PT-4): the bounds' y is the inset expression
        # over the same columns.  Flipped (D80 batch 6): an unsorted
        # layer's (this one: no sort) are its outline columns, each bound
        # over its own points (rarea_gap_truth.json G08, G21), holding
        # mpg's and price's values where no bound is missing.
        from conftest import stroke_field
        oc = dr._DASH_RAREA_OUTLINE_COLS
        assert [stroke_field(rs[1], "y"), stroke_field(rs[2], "y")] == \
            [oc[1], oc[3]]
        d = rs[0].data_source.data
        g = rs[0].glyph
        for k, f in ((1, g.y1), (2, g.y2)):
            assert list(d[oc[2 * k - 1]]) == pytest.approx(list(d[f]))

    def test_alcolor_wins(self, mode):
        rs = _rarea(mode, {"alcolor": "red", "alwidth": "thick"})
        # Flipped (S3 batch 6): the closing edges' Segment is the fourth,
        # restyled with the bounds.
        assert len(rs) == 4
        for r in rs[1:]:
            assert r.glyph.line_color == "#ff0000"
            assert r.glyph.line_width > _rarea(mode)[1].glyph.line_width

    def test_lcolor_and_color_reach_it(self, mode):
        assert _rarea(mode, {"lcolor": "red"})[1].glyph.line_color == \
            "#ff0000"
        assert _rarea(mode, {"color": "red"})[1].glyph.line_color == \
            "#ff0000"


@pytest.mark.parametrize("mode", MODES)
class TestRbarOutline:
    @pytest.mark.parametrize("key, options, scheme", [
        ("ol.rbar", {}, "s2color"),
        ("ol.rbar_stcolor", {}, "stcolor")])
    def test_default_outline(self, mode, key, options, scheme):
        rs = _renderers(mode, [plot_for("rbar", options)], scheme)
        # Flipped (WP-47 basic:PT-4): the stroke is drawn by the outline
        # renderer inset inside the bar (the fill's line_alpha is 0).
        g = rs[0]._dash_outline.glyph
        colour, width = _stroke(key, "rect")
        assert g.line_color == colour
        assert g.line_alpha == 1.0
        if scheme == "s2color":
            # stcolor's rbar outline is 6.48 units, the same share of its
            # 4.5-inch graph as 5.76 of a 4-inch one; dash draws relative
            # widths in 4-inch units (test_subopt_colours.py::
            # TestWidthsUnderTheSchemesReference).
            assert g.line_width == pytest.approx(width * PX_PER_UNIT)

    def test_blcolor_wins(self, mode):
        rs = _renderers(mode, [plot_for("rbar", {"blcolor": "red"})])
        assert rs[0].glyph.line_color == "#ff0000"
