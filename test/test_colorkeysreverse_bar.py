"""
test_colorkeysreverse_bar.py -- colorkeysreverse on a colorvar() colour key
that is not discrete (WP-31 C8e, section 26; DECISIONS D18).

The defect (S17's residual, at b1810e4): ``dash scatter mpg weight,
colorvar(price) colorkeysreverse`` drew the colour bar and named the option
in the note, "drawn unreversed", as if twoway reversed that key.

twoway (StataNow 19.5, scripts/extract_colorvar_options_truth.do probes
D14, D14r, D14br and D14kr, fixture test/fixtures/colorvar_options_truth.json):
on a key that is not discrete -- unbinned (colorvar(price)), binned by
colorlevels(4), and with colorkeysrange -- colorkeysreverse changes nothing:
the same swatches in the same order, the same texts.  Only a discrete key
(colordiscrete, D12) is reversed, which dash already draws.

dash's colour bar is therefore drawn as it is without the option, and the
option is taken in silence, in both modes.
"""
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))


from server_layer_defects_helpers import plot_for  # noqa: E402
import colorvar_options_helpers as cvo_h  # noqa: E402
from colorvar_options_helpers import tmp  # noqa: E402,F401  (the fixture)

PROBES = cvo_h.PROBES
_REV = {"colorkeysreverse": "colorkeysreverse"}

#: The key with colorkeysreverse and the same key without it.
_PAIRS = [("D14r", "D14"), ("D14br", "D11b"), ("D14kr", "D11")]

#: dash's options for the measured keys that are colour bars.
_BARS = {"unbinned": {"colorvar": "price"}}


class TestTheMeasurement:

    @pytest.mark.parametrize("rev,plain", _PAIRS)
    def test_twoway_draws_the_same_key(self, rev, plain):
        a, b = PROBES[rev], PROBES[plain]
        assert a["rc"] == b["rc"] == 0
        assert a["key"] == b["key"], (a["key"], b["key"])
        # The discrete key is the one twoway reverses.
        assert PROBES["D12"]["key"]["fills"] != \
            PROBES["D01"]["key"]["fills"]


def _bar(fig):
    # Flipped (WP-42 CV-3): dash's colour key was a ColorBar; twoway draws
    # swatches beside a z axis (CV-3): the figure's key cell.
    import colour_bins
    [kv] = colour_bins.key_views(fig)
    return kv


def _bar_view(kv):
    return (kv.colours, kv.levels, list(kv.ticker.ticks),
            dict(kv.major_label_overrides), kv.title)


class TestDashDrawsItSilently:

    @pytest.mark.parametrize("mode", cvo_h.MODES)
    @pytest.mark.parametrize("name", sorted(_BARS))
    def test_the_bar_is_unchanged_and_nothing_is_named(self, tmp, mode,
                                                       name):
        opts = _BARS[name]
        plain_figs, _w0 = cvo_h._figs(tmp, mode, [plot_for("scatter",
                                                             dict(opts))])
        rev_figs, w = cvo_h._figs(tmp, mode, [plot_for(
            "scatter", dict(opts, **_REV))])
        assert _bar_view(_bar(rev_figs[0])) == _bar_view(_bar(plain_figs[0]))
        assert not [x for x in w if "colorkeysreverse" in x], w
