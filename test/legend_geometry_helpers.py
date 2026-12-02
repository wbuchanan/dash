"""Helpers of ``test/test_legend_geometry.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_legend_geometry`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))
import dash_render as dr  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
from server_layer_defects_helpers import plot_for  # noqa: E402
MODES = ("saved", "served")
#: One Stata relative unit in pixels at dash's 4-inch reference.
_PX_PER_UNIT = 2.88 * 4.0 / 3.0


def _px(units):
    return int(round(units * _PX_PER_UNIT))


def _sc(y="mpg", **o):
    return plot_for("scatter", dict(o), yvar=y, xvar="weight")


def _ln(y="mpg", **o):
    return plot_for("line", dict(o), yvar=y, xvar="weight")
TWO = [_sc(), _sc("price")]
THREE = [_sc(), _sc("price"), _sc("rep")]


def _build(mode, plots, legend="", scheme="s2color", go=None):
    """``(fig, warnings)``: the one figure *mode* draws."""
    g = dict(go or {})
    if legend:
        g["legend"] = legend
    spec = tp._spec(plots, {"scheme": scheme}, g)
    figs, caught = tp._figures_in(mode, spec)
    assert len(figs) == 1, len(figs)
    return figs[0], [str(w) for w in caught]


def _legend(fig):
    from bokeh.models import Legend
    lgs = [m for m in fig.select({"type": Legend})
           if str(getattr(m, "name", "") or "") != dr._COLORVAR_LEGEND_NAME]
    assert len(lgs) == 1, lgs
    return lgs[0]


def _panel_of(fig, lg):
    for side in ("above", "below", "left", "right", "center"):
        if lg in list(getattr(fig, side)):
            return side
    return None


def _text(it):
    lab = it.label
    return lab.get("value") if isinstance(lab, dict) else getattr(
        lab, "value", lab)


def _fig_legend(mode, plots, legend="", **kw):
    fig, caught = _build(mode, plots, legend, **kw)
    return fig, _legend(fig), caught
