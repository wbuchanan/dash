"""Helpers of ``test/test_axis_look_options.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_axis_look_options`` takes
them back by name."""
import json
import os
import sys
import warnings
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
import by_scales_helpers as tda_tb  # noqa: E402
import default_axes_helpers as tda_h  # noqa: E402
tb = tda_tb
P = tb._plot
_FIXTURE = os.path.join(_HERE, "fixtures", "axis_look_truth.json")
with open(_FIXTURE, encoding="utf-8") as _fh:
    _T = json.load(_fh)
_SC = [P("scatter", "mpg", "weight")]
_FORMATS = {"weight": "%8.0gc", "mpg": "%8.0g", "turn": "%8.0g"}


def _figs(mode, go, plots=None):
    """The first figure and every warning the build printed (the saved
    renderer is built here, not through test_default_axes, which silences
    them)."""
    from conftest import render_models
    spec = tda_h._spec(plots or _SC, go, formats=_FORMATS)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        if mode == "saved":
            _tag, sp, dp = tda_h._write(spec, "auto")
            r = render_models(dr.DashRenderer(sp, dp))
            figs = tb._panels(list(r.figures.values()))
        else:
            figs = tda_h._figs(mode, spec)
    return figs[0], [str(x.message) for x in w]


def _axis(f, letter):
    return tda_h._axis(f, letter)


def _grid(f, letter):
    return [g for g in (f.xgrid if letter == "x" else f.ygrid)
            if getattr(g, letter + "_range_name", "default") == "default"][0]
