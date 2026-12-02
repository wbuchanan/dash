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
        got = _draw(gm, ptype, _src())
        assert isinstance(got, list) == bool(row.get("listed"))
        r = _one(got)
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
