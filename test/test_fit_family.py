"""The plot mappers' family skeletons (ARCH-5).

A family's types are rows of one skeleton and a compute function each:
the skeleton holds what every type of the family does (axis placement,
date drops, the layer's source, recast(), the glyph, the page's refit
tag), a row what one type does differently.  These tests pin each row's
exceptions, named in the skeleton's docstring (TR-5.2), and the mappers
the rows make.
"""
import os
import sys
import warnings

import numpy as np
import pytest
from bokeh.models import ColumnDataSource
from bokeh.plotting import figure

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))

import dash_render as dr  # noqa: E402

FITS = ("lfit", "qfit", "fpfit", "lowess", "lpoly", "mspline", "mband")


@pytest.fixture
def gm():
    return dr.GlyphMapper()


def _src(n=12, seed=3):
    rng = np.random.default_rng(seed)
    x = np.round(rng.uniform(1.0, 9.0, n), 2)
    return ColumnDataSource({"x1": x, "y1": 3 + 2 * x + rng.normal(0, 1, n)})


def _draw(gm, ptype, source, options=None):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return getattr(gm, "map_" + ptype)(figure(), source, "y1", "x1",
                                           dict(options or {}))


def _one(got):
    return got[0] if isinstance(got, list) else got


class TestTheFitMappers:

    @pytest.mark.parametrize("ptype", FITS)
    def test_a_row_makes_a_mapper_named_for_its_type(self, ptype):
        m = getattr(dr.GlyphMapper, "map_" + ptype)
        assert m.__name__ == "map_" + ptype
        assert m.__qualname__ == "GlyphMapper.map_" + ptype
        assert "_fit_" + ptype in m.__doc__
        assert set(dr.GlyphMapper._FIT_ROWS) == set(FITS)
        assert ptype in dr._dash_plot_type_names()

    def test_the_factory_binds_the_type_and_its_function(self, gm):
        seen = []

        def compute(self, fig, source, yvar, xvar, options, view, cidx):
            seen.append((yvar, xvar, view, cidx))
            return ("drawn", "as it is")
        m = dr.GlyphMapper._fit_mapper("lfit", compute, "A summary.")
        assert m.__doc__.startswith("A summary.")
        assert m(gm, figure(), _src(), "y1", "x1", {}, color_idx=2) == \
            "as it is"
        assert seen == [("y1", "x1", None, 2)]

    @pytest.mark.parametrize("ptype", FITS)
    def test_the_skeleton_draws_the_line_in_the_row_s_columns(self, gm,
                                                              ptype):
        row = dr.GlyphMapper._FIT_ROWS[ptype]
        fig = figure()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            got = getattr(gm, "map_" + ptype)(fig, _src(), "y1", "x1", {})
        assert isinstance(got, list) == bool(row.get("listed"))
        r = _one(got)
        # one line, and nothing else drawn
        assert type(r.glyph).__name__ == "Line"
        assert fig.renderers == [r]
        data = r.data_source.data
        assert list(data) == list(row["cols"])
        assert len(data[row["cols"][0]]) >= 2
        assert isinstance(data[row["cols"][0]], list) == \
            bool(row.get("tolist"))
        assert (r.glyph.x, r.glyph.y) == row["cols"]
        # tagged for the page's refit, with its own source
        assert r._dash_agg_source is r.data_source
        assert r._dash_agg_config["type"] == ptype

    @pytest.mark.parametrize("ptype", FITS)
    def test_recast_draws_the_target_untagged(self, gm, ptype):
        r = _one(_draw(gm, ptype, _src(), {"recast": "scatter"}))
        assert type(r.glyph).__name__ == "Scatter"
        assert not hasattr(r, "_dash_agg_config")


class TestTheRows:
    """What a type does differently from the skeleton's rule."""

    def test_lfit(self, gm):
        r = _draw(gm, "lfit", _src())
        assert r.glyph.line_dash == "solid" or list(r.glyph.line_dash) == []
        assert dr.GlyphMapper._FIT_ROWS["lfit"]["dash"] == "solid"
        assert len(r.data_source.data["x"]) == 100
        # three points under a stair join (five vertices) or recast()
        # with no n()
        assert len(_draw(gm, "lfit", _src(), {"connect": "stairstep"}
                         ).data_source.data["x"]) == 5
        assert len(_draw(gm, "lfit", _src(), {"recast": "scatter"}
                         ).data_source.data["x"]) == 3
        assert len(_draw(gm, "lfit", _src(), {"recast": "scatter", "n": "7"}
                         ).data_source.data["x"]) == 7
        # one row: unfit, then insufficient
        one = ColumnDataSource({"x1": [1.0], "y1": [2.0]})
        r = _draw(gm, "lfit", one)
        assert (r._dash_unfit, r._dash_insufficient) == ("regress", True)
        none = ColumnDataSource({"x1": [], "y1": []})
        assert not hasattr(_draw(gm, "lfit", none), "_dash_insufficient")

    def test_the_empty_marks(self, gm):
        none = ColumnDataSource({"x1": [], "y1": []})
        for ptype in ("lfit", "qfit"):
            r = _draw(gm, ptype, none)
            assert r._dash_unfit == "regress"
            assert not hasattr(r, "_dash_silent")
            assert r._dash_agg_config["type"] == ptype
            # under recast() the empty line is not handed to the refit
            r = _draw(gm, ptype, none, {"recast": "scatter"})
            assert not hasattr(r, "_dash_agg_config")
        one = ColumnDataSource({"x1": [1.0], "y1": [2.0]})
        assert not hasattr(_draw(gm, "qfit", one), "_dash_insufficient")

    def test_fpfit(self, gm):
        none = ColumnDataSource({"x1": [], "y1": []})
        r = _draw(gm, "fpfit", none)
        assert r._dash_unfit == "fracpoly"
        # its own tagger, which follows the fp config: none under recast()
        assert r._dash_agg_config["type"] == "fpfit"
        r = _draw(gm, "fpfit", none, {"recast": "scatter"})
        assert not hasattr(r, "_dash_agg_config")
        # a constant y fits nothing, with rows enough: empty, not "unfit"
        flat = ColumnDataSource({"x1": [1.0, 2.0, 3.0], "y1": [5.0] * 3})
        r = _draw(gm, "fpfit", flat)
        assert len(r.data_source.data["x_fp"]) == 0
        assert not hasattr(r, "_dash_unfit")

    def test_the_silent_lines(self, gm):
        two = ColumnDataSource({"x1": [1.0, 2.0], "y1": [2.0, 3.0]})
        r = _draw(gm, "lowess", two)
        assert r._dash_silent is True and not hasattr(r, "_dash_unfit")
        one = ColumnDataSource({"x1": [1.0], "y1": [2.0]})
        r = _draw(gm, "lpoly", one)
        assert r._dash_silent is True
        assert r._dash_agg_config["type"] == "lpoly"
        for ptype in ("lowess", "lpoly"):
            assert not hasattr(_draw(gm, ptype, _src()), "_dash_silent")

    def test_the_median_types(self, gm):
        none = ColumnDataSource({"x1": [], "y1": []})
        for ptype in ("mspline", "mband"):
            got = _draw(gm, ptype, none)
            assert isinstance(got, list) and len(got) == 1
            assert got[0]._dash_silent is True
            drawn = _draw(gm, ptype, _src())[0]
            assert drawn.glyph.line_width == gm.scheme.plot_line_width(0, "")
            got = _draw(gm, ptype, _src(), {"recast": "scatter"})
            assert isinstance(got, list) and len(got) == 1


# ---------------------------------------------------------------------------
# The fit-with-interval family
# ---------------------------------------------------------------------------

FITCIS = ("lfitci", "qfitci", "fpfitci")


class TestTheIntervalMappers:

    @pytest.mark.parametrize("ptype", FITCIS)
    def test_a_row_makes_a_mapper_named_for_its_type(self, ptype):
        m = getattr(dr.GlyphMapper, "map_" + ptype)
        assert (m.__name__, m.__qualname__) == (
            "map_" + ptype, "GlyphMapper.map_" + ptype)
        assert "_fitci_" + ptype in m.__doc__
        assert set(dr.GlyphMapper._FITCI_ROWS) == set(FITCIS)

    def test_the_factory_binds_the_type_and_its_function(self, gm):
        def compute(self, fig, source, yvar, xvar, options, view, cidx):
            return ("drawn", (yvar, xvar, cidx))
        m = dr.GlyphMapper._fitci_mapper("lfitci", compute, "A summary.")
        assert m.__doc__.startswith("A summary.")
        assert m(gm, figure(), _src(), "y1", "x1", {}, color_idx=1) == \
            ("y1", "x1", 1)

    @pytest.mark.parametrize("ptype", FITCIS)
    def test_the_skeleton_draws_band_and_line_from_the_row_s_columns(
            self, gm, ptype):
        row = dr.GlyphMapper._FITCI_ROWS[ptype]
        xc, yc = row["cols"]
        fig = figure()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            got = getattr(gm, "map_" + ptype)(fig, _src(), "y1", "x1", {})
        assert len(got) == 2
        line = next(r for r in got if type(r.glyph).__name__ == "Line")
        band = next(r for r in got if r is not line)
        assert type(band.glyph).__name__ == "VArea"
        # the band, its outline and the line
        assert len(fig.renderers) == 3
        assert {id(r) for r in got} <= {id(r) for r in fig.renderers}
        data = line.data_source.data
        assert list(data) == [xc, yc, "y_lower", "y_upper"]
        assert isinstance(data[xc], list) == bool(row.get("tolist"))
        assert len(data[xc]) >= 2
        assert all(lo <= y <= hi for lo, y, hi in zip(
            data["y_lower"], data[yc], data["y_upper"]))
        # no gap: the band reads the line's source
        assert band.data_source is line.data_source
        assert line._dash_agg_config["type"] == ptype


class TestWhatEveryFitTakes:
    """What the skeletons do for every fit, with an interval or without."""

    @staticmethod
    def _line(got):
        rs = got if isinstance(got, list) else [got]
        return next(r for r in rs if type(r.glyph).__name__ == "Line")

    @pytest.mark.parametrize("ptype", FITS + FITCIS)
    def test_lcolor_is_the_line_s(self, gm, ptype):
        line = self._line(_draw(gm, ptype, _src(), {"lcolor": "magenta"}))
        assert line.glyph.line_color == "#ff00ff"
        plain = self._line(_draw(gm, ptype, _src()))
        assert plain.glyph.line_color != "#ff00ff"

    @pytest.mark.parametrize("ptype", FITS + FITCIS)
    def test_the_legend_names_the_y_variable(self, gm, ptype):
        fig = figure()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            getattr(gm, "map_" + ptype)(fig, _src(), "y1", "x1", {})
        labels = [getattr(i.label, "value", i.label)
                  for leg in fig.legend for i in leg.items]
        assert "y1" in labels


class TestTheIntervalRows:
    """What a type does differently from the skeleton's rule."""

    def test_lfitci(self, gm):
        one = ColumnDataSource({"x1": [1.0], "y1": [2.0]})
        for r in _draw(gm, "lfitci", one):
            assert (r._dash_unfit, r._dash_insufficient) == ("regress", True)
        for r in _draw(gm, "qfitci", one):
            assert r._dash_unfit == "regress"
            assert not hasattr(r, "_dash_insufficient")

    @pytest.mark.parametrize("ptype", ["lfitci", "qfitci"])
    def test_the_empty_layer(self, gm, ptype):
        none = ColumnDataSource({"x1": [], "y1": []})
        got = _draw(gm, ptype, none)
        line = next(r for r in got if type(r.glyph).__name__ == "Line")
        assert list(line.data_source.data) == [
            "x_fit", "y_fit", "y_lower", "y_upper"]
        assert all(r._dash_unfit == "regress" for r in got)
        assert line.visible and line._dash_agg_config["type"] == ptype
        hidden = next(r for r in _draw(gm, ptype, none, {"nofit": "nofit"})
                      if type(r.glyph).__name__ == "Line")
        assert hidden.visible is False and hidden._dash_nofit is True

    def test_fpfitci(self, gm):
        none = ColumnDataSource({"x1": [], "y1": []})
        got = _draw(gm, "fpfitci", none)
        line = next(r for r in got if type(r.glyph).__name__ == "Line")
        band = next(r for r in got if r is not line)
        assert all(r._dash_unfit == "fracpoly" for r in got)
        assert band.data_source is line.data_source
        # nofit leaves an empty layer's line as it is
        again = next(r for r in _draw(gm, "fpfitci", none,
                                      {"nofit": "nofit"})
                     if type(r.glyph).__name__ == "Line")
        assert again.visible and not hasattr(again, "_dash_nofit")
        # cmissing(n): the band has a source of its own, also when empty
        got = _draw(gm, "fpfitci", none, {"cmissing": "n"})
        line = next(r for r in got if type(r.glyph).__name__ == "Line")
        band = next(r for r in got if r is not line)
        assert band.data_source is not line.data_source
        got = _draw(gm, "fpfitci", _src(), {"cmissing": "n"})
        line = next(r for r in got if type(r.glyph).__name__ == "Line")
        band = next(r for r in got if r is not line)
        assert band.data_source is not line.data_source
        assert band._dash_agg_config.get("split") is True
        # enough rows and nothing to fit: empty, not "unfit"
        flat = ColumnDataSource({"x1": [1.0, 2.0, 3.0], "y1": [5.0] * 3})
        assert not any(hasattr(r, "_dash_unfit")
                       for r in _draw(gm, "fpfitci", flat))

    def test_lpolyci_is_not_a_row(self, gm):
        assert "lpolyci" not in dr.GlyphMapper._FITCI_ROWS
        got = _draw(gm, "lpolyci", _src(40))
        line = next(r for r in got if type(r.glyph).__name__ == "Line")
        band = next(r for r in got if r is not line)
        assert band.data_source is not line.data_source
        assert (line._dash_agg_config["role"],
                band._dash_agg_config["role"]) == ("line", "band")


# ---------------------------------------------------------------------------
# The paired-coordinate arrows
# ---------------------------------------------------------------------------

class TestTheArrowRows:

    def test_the_factory_binds_the_type(self):
        m = dr.GlyphMapper._pc_arrow_mapper("pcbarrow", "A summary.")
        assert (m.__name__, m.__qualname__) == (
            "map_pcbarrow", "GlyphMapper.map_pcbarrow")
        assert m.__doc__.startswith("A summary.")
        assert dr.GlyphMapper._PC_ARROW_ROWS == {"pcarrow": 1, "pcbarrow": 2}
        assert {"pcarrow", "pcbarrow"} <= set(dr._dash_plot_type_names())

    def test_the_heads(self, gm):
        """The one thing a row decides: a head at the end, or at both."""
        from bokeh.models import CustomJS
        src = ColumnDataSource({"y1": [1.0, 2.0], "x1": [1.0, 2.0],
                                "y2": [3.0, 5.0], "x2": [4.0, 6.0]})
        for ptype, ends in (("pcarrow", 1), ("pcbarrow", 2)):
            fig = figure()
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                (seg,) = getattr(gm, "map_" + ptype)(
                    fig, src, "y1", "x1", "y2", "x2", {})
            assert type(seg.glyph).__name__ == "Segment"
            assert seg.glyph.line_color == gm.scheme.default_color(0, ptype)
            got = [m.args["ends"] for m in fig.references()
                   if isinstance(m, CustomJS) and "ends" in dict(m.args)]
            assert got and set(got) == {ends}, (ptype, got)


# ---------------------------------------------------------------------------
# The range-point types
# ---------------------------------------------------------------------------

class TestTheRangePointRows:

    def test_the_factory_binds_the_type_and_its_range(self, gm):
        seen = []

        def base(self, fig, source, y1var, y2var, xvar, options, view=None,
                 color_idx=0):
            seen.append((y1var, y2var, xvar, color_idx))
            return ["the range"]
        m = dr.GlyphMapper._range_point_mapper("rpcap", base, "A summary.")
        assert (m.__name__, m.__qualname__) == (
            "map_rpcap", "GlyphMapper.map_rpcap")
        assert m.__doc__.startswith("A summary.")
        src = ColumnDataSource({"lo": [1.0], "hi": [2.0], "x1": [1.0],
                                "mid": [1.5]})
        got = m(gm, figure(), src, "lo", "hi", "x1", {}, color_idx=3,
                y3var="mid")
        assert got[0] == "the range" and len(got) == 2
        assert seen == [("lo", "hi", "x1", 3)]

    def test_the_range_then_the_marker(self, gm):
        """The one thing a type decides is its range: rcap's spine and
        two caps, or rspike's spike; then the marker at y3."""
        src = ColumnDataSource({"lo": [1.0, 2.0], "hi": [3.0, 5.0],
                                "x1": [1.0, 2.0], "mid": [2.0, 3.0]})
        for ptype, kinds in (("rpcap", ["Segment", "Scatter", "Scatter",
                                        "Scatter"]),
                             ("rpspike", ["Segment", "Scatter"])):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                got = getattr(gm, "map_" + ptype)(
                    figure(), src, "lo", "hi", "x1", {}, y3var="mid")
            assert [type(r.glyph).__name__ for r in got] == kinds, ptype
            assert got[-1].glyph.y == "mid"
            assert ptype in dr._dash_plot_type_names()


# ---------------------------------------------------------------------------
# A type that is another's with an argument fixed
# ---------------------------------------------------------------------------

class TestTheVariantRows:

    def test_the_factory_fixes_the_argument(self, gm):
        seen = []

        def base(self, fig, source, a, b=0, **kw):
            seen.append((a, b, kw))
            return "drawn"
        m = dr.GlyphMapper._variant_mapper("tsline", base, "The doc.",
                                           by_x=True)
        assert (m.__name__, m.__qualname__, m.__doc__) == (
            "map_tsline", "GlyphMapper.map_tsline", "The doc.")
        assert m(gm, "fig", "source", 1, b=2, view=None) == "drawn"
        # the fixed argument wins over one the caller gives
        m(gm, "fig", "source", 1, by_x=False)
        assert seen == [(1, 2, {"view": None, "by_x": True}),
                        (1, 0, {"by_x": True})]

    def test_each_variant_is_its_base_with_the_argument(self, gm):
        """tsline and tsrline join in time order whatever the data's
        order; contourline draws lines and no band."""
        src = ColumnDataSource({"t": [3.0, 1.0, 2.0], "y1": [30.0, 10.0, 20.0],
                                "y2": [31.0, 11.0, 21.0]})
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ts = gm.map_tsline(figure(), src, "y1", "t", {})
            plain = gm.map_line(figure(), src, "y1", "t", {"sort": ""})
            lo, hi = gm.map_tsrline(figure(), src, "y1", "y2", "t", {})
        assert list(ts.data_source.data["t"]) == [1.0, 2.0, 3.0]
        assert list(plain.data_source.data["t"]) == [3.0, 1.0, 2.0]
        assert list(lo.data_source.data["t"]) == [1.0, 2.0, 3.0]
        assert list(hi.data_source.data["y2"]) == [11.0, 21.0, 31.0]
        for t in ("tsline", "tsrline", "contourline"):
            assert t in dr._dash_plot_type_names()
        g = np.arange(5.0)
        xs, ys = np.meshgrid(g, g)
        csrc = ColumnDataSource({"x1": xs.ravel(), "y1": ys.ravel(),
                                 "z": (xs * ys).ravel()})
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            lines = gm.map_contourline(figure(), csrc, "y1", "x1", {},
                                       zvar="z")
            both = gm.map_contour(figure(), csrc, "y1", "x1", {}, zvar="z")
        fills = lambda rs: next(  # noqa: E731
            r for r in rs if type(r).__name__ == "ContourRenderer"
        ).fill_renderer.data_source.data.get("xs")
        assert not fills(lines) and len(fills(both)) > 0


# ---------------------------------------------------------------------------
# What the range and paired-coordinate mappers read in one place
# ---------------------------------------------------------------------------

class TestTheSharedReaders:

    def test_a_range_layer_s_rows(self, gm):
        from bokeh.models import BooleanFilter, CDSView
        src = ColumnDataSource({"x1": [1.0, 2.0, 3.0],
                                "lo": [1.0, float("nan"), 3.0],
                                "hi": [4.0, 5.0, 6.0]})
        x, lo, hi, sel = gm._range_rows(src, None, "x1", "lo", "hi")
        assert sel is None and x.tolist() == [1.0, 2.0, 3.0]
        assert np.isnan(lo[1]) and hi.dtype == float
        view = CDSView(filter=BooleanFilter([True, False, True]))
        x, lo, hi, sel = gm._range_rows(src, view, "x1", "lo", "hi")
        assert (x.tolist(), lo.tolist(), hi.tolist()) == (
            [1.0, 3.0], [1.0, 3.0], [4.0, 6.0])
        assert list(sel) == [True, False, True]

    def test_the_kernel_option(self, gm):
        assert gm._kernel_option({}, "lpoly") == "epanechnikov"
        assert gm._kernel_option({"kernel": " Gaussian "}, "lpoly") == \
            "gaussian"
        for ptype in ("lpoly", "lpolyci", "kdensity"):
            with pytest.warns(UserWarning, match=r"dash: %s kernel\(nosuch\) "
                              r"is not one of .*using epanechnikov" % ptype):
                assert gm._kernel_option({"kernel": "nosuch"}, ptype) == \
                    "epanechnikov"

    def test_the_paired_rows_a_layer_keeps(self, gm):
        """_pc_clean_with_label's *need*: every coordinate by default; the
        first point alone for pccapsym, which marks a first point whose
        second is missing."""
        src = ColumnDataSource({"y1": [1.0, 2.0, float("nan")],
                                "x1": [1.0, 2.0, 3.0],
                                "y2": [3.0, float("nan"), 5.0],
                                "x2": [4.0, 5.0, 6.0]})
        every = gm._pc_clean_with_label(src, "y1", "x1", "y2", "x2", {})
        first = gm._pc_clean_with_label(src, "y1", "x1", "y2", "x2", {},
                                        need=("y1", "x1"))
        assert list(every.index) == [0] and list(first.index) == [0, 1]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            seg, dots = gm.map_pccapsym(figure(), src, "y1", "x1", "y2",
                                        "x2", {})
        assert len(seg.data_source.data["x1"]) == 2
