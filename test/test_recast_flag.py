"""BUGS.md "recast() with a flag name taken and another name kept draws that
name's own picture; twoway draws another" (D80 batch 8).

twoway's answers are test/fixtures/recast_flag_truth.json (scripts/
extract_recast_flag_truth.do, stcolor).  A recast() name reached through
its class's flag names -- a flag taken beside the name kept (rline yl yh
weight, recast(rbar rline); pcspike ..., recast(pcarrow pcarrow)) or a
flag's abbreviation alone (scatter recast(b), pcspike recast(pcar)) -- is
drawn in the plain p# style, not its type's own:

* a bar (rbar, bar) is outlined at p#'s width, 9.72 units where its own
  p#bar's is 6.48, its axis is not widened by half a bar (the data area's
  low end is the lowest x, 1760, where the bar's own is 1759.56), and
  barwidth() and base() are refused, "option barwidth() not allowed",
  r(198);
* a pcarrow or pcbarrow head is p#'s symbol size, its barbs 33.75 units
  where p#arrow's are 49.5;
* every other name draws its own picture (rcap, line, rarea, rspike,
  scatter, pcspike).

dash.ado marks such a layer ``typesfx generic`` (_dash_recast_opt's
s(_recast_generic)); these tests pin what the renderer draws for it, in
the saved page and the served app.
"""
import json
import os
import sys
import tempfile

import numpy as np
import pandas as pd
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import bar_range_geometry_helpers as bg  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
from conftest import drawn_renderers  # noqa: E402

with open(os.path.join(_HERE, "fixtures", "recast_flag_truth.json"),
          encoding="utf-8") as _fh:
    _FX = json.load(_fh)
T = _FX["probes"]
with open(os.path.join(_HERE, "fixtures", "lpoly_rot_truth.json"),
          encoding="utf-8") as _fh:
    _AUTO = json.load(_fh)["datasets"]["auto"]

_MODES = ("saved", "served")
_G = {"typesfx": "generic"}

#: The bar probes drawn through a flag, and the pc probes with the base
#: each equals (the name under pstyle(p#)).
_FLAG_BARS = ("rl-rbar-rline", "rl-rline-rbar", "rl-rline-bar",
              "rl-rconnected-rbar", "rl-rscatter-bar", "rb-rline-rbar",
              "sc-b", "sc-line-bar-bar", "m2-rbar-rline")
_FLAG_PC = {"pc-pcarrow-pcarrow": "base-pcarrow-p1",
            "pc-pcarrow-pcarrow-pcspike": "base-pcarrow-p1",
            "pc-pcspike-pcarrow-pcarrow": "base-pcarrow-p1",
            "pc-pcar": "base-pcarrow-p1", "pc-pcarr": "base-pcarrow-p1",
            "pca-pcarrow-pcarrow": "base-pcarrow-p1",
            "pc-pcbarrow-pcbarrow": "base-pcbarrow-p1",
            "pc-pcbar": "base-pcbarrow-p1", "pc-pcbarr": "base-pcbarrow-p1",
            "pci-pcarrow-pcarrow": "base-pcarrowi-p1",
            "m2-pcarrow-pcarrow": "base-m2-pcarrow-p2"}


def _auto():
    df = pd.DataFrame({k: _AUTO[k] for k in ("mpg", "weight", "trunk")},
                      dtype=float)
    df["yl"] = df["mpg"] - 1.0
    df["yh"] = df["mpg"] + 1.0
    df["x2"] = df["weight"] - 300.0
    return df


def _figs(mode, plots):
    figs, _ = bg._figs(mode, tempfile.mkdtemp(),
                       bg._spec(plots, bo={"scheme": "stcolor"}), _auto())
    return figs


def _rbar(**o):
    return {"type": "rbar", "yvar1": "yl", "yvar2": "yh", "xvar": "weight",
            "options": o}


def _bar(**o):
    return {"type": "bar", "yvar": "mpg", "xvar": "weight", "options": o}


def _pc(t, **o):
    return {"type": t, "y1var": "mpg", "x1var": "weight", "y2var": "trunk",
            "x2var": "x2", "options": o}


def _bars(fig):
    return [r for r in drawn_renderers(fig)
            if type(r.glyph).__name__ in ("VBar", "HBar")]


def _num(v):
    v = v.get("value") if isinstance(v, dict) else getattr(v, "value", v)
    return float(v)


def _range(fig, letter):
    r = fig.x_range if letter == "x" else fig.y_range
    return (float(r.start), float(r.end))


class TestTheMeasurement:
    """What twoway draws, read from the fixture: the rule the renderer
    follows."""

    def test_meta(self):
        m = _FX["_meta"]
        assert m["source"] == "scripts/extract_recast_flag_truth.do"
        assert m["scheme"] == "stcolor"
        for k in ("stata_version", "born_date", "dash_commit", "extracted",
                  "keys", "notes"):
            assert m.get(k), k

    @pytest.mark.parametrize("key", _FLAG_BARS)
    def test_a_bar_through_a_flag_is_p1s_and_not_widened(self, key):
        row = T[key]
        assert row["rc"] == 0 and row["notes"] == [], row
        assert row["outline_w"] == T["base-rbar-p1"]["outline_w"] == 9.72
        assert T["base-rbar"]["outline_w"] == 6.48
        # The data area starts at the lowest x (1760) to the SVG's two
        # decimals; the bar's own and pstyle(p1)'s half a bar lower.
        assert abs(row["lo"] - 1760.0) < 0.06, row["lo"]
        for b in ("base-rbar", "base-rbar-p1", "base-bar", "base-rl-bar"):
            assert T[b]["lo"] < 1759.6, (b, T[b]["lo"])

    def test_turned_the_bar_axis_is_not_widened_either(self):
        assert abs(T["rl-rbar-rline-h"]["lo"] - T["base-rbar-h-p1"]["lo"]
                   - (T["rl-rbar-rline"]["lo"] - T["base-rbar-p1"]["lo"])) \
            < 0.1
        assert T["rl-rbar-rline-h"]["outline_w"] == 9.72

    @pytest.mark.parametrize("key, base", sorted(_FLAG_PC.items()))
    def test_an_arrow_through_a_flag_is_p1s(self, key, base):
        row = T[key]
        assert row["rc"] == 0 and row["notes"] == [], row
        assert row["equal_to"] == base, row
        assert row["barb"] == 33.75 and T["base-pcarrow"]["barb"] == 49.5

    @pytest.mark.parametrize("key", ("rl-rline-rcap", "rl-rline-line",
                                     "rl-rline-rarea", "rl-rline-rspike",
                                     "rl-rline-scatter",
                                     "pc-pcspike-pcspike"))
    def test_every_other_name_draws_its_own(self, key):
        want = "base-" + ("pcspike" if key.startswith("pc-")
                          else "rl-" + key.rsplit("-", 1)[1])
        assert T[key]["equal_to"] == want, T[key]


class TestTheBars:
    """A generic bar: p#'s outline, and its axis not widened by half a
    bar."""

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("mk", (_rbar, _bar), ids=("rbar", "bar"))
    def test_the_outline_is_p1s(self, mode, mk):
        """The outline 9.72 / 6.48 of the bar's own, its colours the
        bar's own, as twoway draws rline recast(rbar rline) and recast(
        rline bar) (fixture rl-rbar-rline, rl-rline-bar, base-rbar)."""
        want = T["rl-rbar-rline"]["outline_w"] / T["base-rbar"]["outline_w"]
        own, gen = (_bars(_figs(mode, [p])[0])[0]
                    for p in (mk(), mk(**_G)))
        assert abs(_num(gen.glyph.line_width) / _num(own.glyph.line_width)
                   - want) < 0.01
        assert gen.glyph.fill_color == own.glyph.fill_color
        assert gen.glyph.line_color == own.glyph.line_color

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("mk, turned", ((_rbar, False), (_bar, False),
                                            (_rbar, True)),
                             ids=("rbar", "bar", "rbar-turned"))
    def test_the_axis_is_not_widened(self, mode, mk, turned):
        """The bar axis runs from the lowest x as a spike's does, where
        the bar's own runs half a bar lower (fixture rl-rbar-rline lo
        1759.95, base-rbar 1759.56; turned rl-rbar-rline-h)."""
        h = {"horizontal": "horizontal"} if turned else {}
        letter = "y" if turned else "x"
        spike = {"type": "rspike", "yvar1": "yl", "yvar2": "yh",
                 "xvar": "weight", "options": dict(h)}
        own = _range(_figs(mode, [mk(**h)])[0], letter)
        gen = _range(_figs(mode, [mk(**dict(h, **_G))])[0], letter)
        bare = _range(_figs(mode, [spike])[0], letter)
        assert gen == pytest.approx(bare, abs=1e-6), (gen, bare)
        assert own[0] < gen[0] - 0.3, (own, gen)

    def test_the_saved_page_plans_no_half_bar(self):
        """The saved page's re-finish reads no bar width for it, so a
        filter move keeps the axis unwidened."""
        import saved_filter_layers_helpers as tsfl

        def _x_bars(plot):
            r = tsfl._render(tp._spec([plot], {"scheme": "stcolor"}),
                             _auto())
            plan = json.loads(dr._dash_axis_plan(r.figures, r._facet_map,
                                                 zoom=False)[0])
            return [b for p in plan for pn in p["panels"]
                    for a in pn["axes"] if a["letter"] == "x"
                    for b in a["bars"]]
        assert _x_bars(_rbar())
        assert _x_bars(_rbar(**_G)) == []


class TestTheArrows:
    """A generic pcarrow or pcbarrow: its head p#'s symbol size."""

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("t", ("pcarrow", "pcbarrow"))
    def test_the_head_is_p1s_size(self, mode, t):
        """The head p#'s marker size: 33.75 / 49.5 of the arrow's own, as
        twoway draws pcspike recast(pcarrow pcarrow) (fixture)."""
        want = T["pc-pcarrow-pcarrow"]["barb"] / T["base-pcarrow"]["barb"]
        px = []
        for p in (_pc(t), _pc(t, **_G)):
            seg = [r for r in drawn_renderers(_figs(mode, [p])[0])
                   if type(r.glyph).__name__ == "Segment"][0]
            px.append(float(np.nanmedian(np.asarray(
                seg.data_source.data[dr.GlyphMapper._HEAD_PX],
                dtype=float))))
        assert abs(px[1] / px[0] - want) < 0.01, (px, want)

    def test_the_head_reads_the_p_symbol_size(self):
        """The rule: p#'s symbolsize (stcolor's small) where p#arrow's is
        parrow's (medium)."""
        sch = dr.SchemeParser("stcolor")
        gm = dr.GlyphMapper(scheme=sch)
        assert gm._arrow_head_px(dict(_G), 2) == sch.default_marker_size(2)
        assert gm._arrow_head_px({}, 2) == sch.default_arrow_size(2)
