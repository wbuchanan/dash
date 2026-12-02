"""Helpers of ``test/test_minor_ticks.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_minor_ticks`` takes
them back by name."""
import json
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import by_scales_helpers as tda_tb  # noqa: E402
import default_axes_helpers as tda_h  # noqa: E402
tb = tda_tb
P = tb._plot
_FIXTURE = os.path.join(_HERE, "fixtures", "minor_tick_truth.json")
with open(_FIXTURE, encoding="utf-8") as _fh:
    _T = json.load(_fh)
_SC = [P("scatter", "mpg", "weight")]
#: auto's display formats, so the axes write what twoway writes.
_FORMATS = {"weight": "%8.0gc", "mpg": "%8.0g", "price": "%8.0gc"}


def _figs(mode, go, plots=None, filt=""):
    return tda_h._figs(mode, tda_h._spec(plots or _SC, go, filt=filt,
                                     formats=_FORMATS))


def _axis(fig, which, name="default"):
    return tda_h._axis(fig, which, name)


def _args(fig, which, name="default"):
    from bokeh.models import CustomJSTicker
    t = _axis(fig, which, name).ticker
    return dict(t.args or {}) if isinstance(t, CustomJSTicker) else {}


def _minor(fig, which, name="default"):
    """Every minor position the axis's ticker returns before the range
    filter: xtick()'s extra, the explicit minor ones and the placed
    ``##N`` ones."""
    a = _args(fig, which, name)
    out = list(a.get("extra") or []) + list(a.get("mextra") or [])
    fx = a.get("mfixed")
    if fx is not None:
        out += list(fx.ticks or [])
    return sorted(set(float(v) for v in out))
