"""Helpers of ``test/test_colorvar_forms.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_colorvar_forms`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
from server_layer_defects_helpers import plot_for  # noqa: E402
import mode_parity_helpers as tp_h  # noqa: E402
import colour_bins as cb  # noqa: E402
from bokeh.models import ColumnDataSource  # noqa: E402
import dash_render as dr  # noqa: E402
from bokeh.plotting import figure  # noqa: E402
import warnings  # noqa: E402


def _both(bo=None, go=None, plots=None):
    """(saved renderer, served document, saved warnings, served warnings)."""
    spec = tp_h._spec(plots or [plot_for("scatter")], bo, go)
    r, std_w = tp_h._standalone(spec)
    doc, srv_w = tp_h._served(spec)
    return r, doc, std_w, srv_w


class _Range:
    def __init__(self, lo, hi):
        self.low, self.high = lo, hi


def _key_cells(fig_or_doc):
    cell = getattr(fig_or_doc, "_dash_key_cell", None)
    if cell is not None:
        return [cell]
    return cb.axis_key_cells(fig_or_doc)


def _colorbar(fig_or_doc):
    """The colour key's axis, read as the bar it replaced.

    Flipped (WP-42 CV-3): dash's colour key was a Legend or ColorBar;
    twoway draws swatches beside a z axis (CV-3): the key cell's z axis --
    its ticker, labels and title -- and its line's ends as the range."""
    (cell,) = _key_cells(fig_or_doc)
    ax = cell._dash_key_axis
    out = type("_KeyBar", (), {})()
    out.ticker = ax.ticker
    out.major_label_overrides = dict(ax.major_label_overrides or {})
    out.color_mapper = _Range(*ax.bounds)
    out.title = cb.key_title(cell)
    out.label = cell._dash_key_title
    out.axis = ax
    return out


def _bins(options, values):
    """The bin label _apply_colorvar gives each value, and the factors."""
    gm = dr.GlyphMapper(dr.OptionTranslator(), dr.SchemeParser("s2color"))
    src = ColumnDataSource({"v": list(values),
                            "y": [1.0] * len(values)})
    fig = figure()
    rend = fig.scatter(x="v", y="y", source=src)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        gm._apply_colorvar(fig, rend, src, dict(options, colorvar="v"))
    # WP-29 P0.16: the missing sentinel is None / the colour column is named under __dash_cvar.
    return cb.colour_values(rend), list(cb.colour_mapper(rend).factors)
