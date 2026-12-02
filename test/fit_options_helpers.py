"""Helpers of ``test/test_fit_options.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_fit_options`` takes
them back by name."""
import os
import sys
from bokeh.models import GlyphRenderer, Legend, Plot
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
from mode_parity_helpers import _served, _spec, _standalone
from saved_stale_cue_helpers import _text  # noqa: E402
from conftest import drawn_renderers  # noqa: E402


def _layer(mode, plots, bo=None):
    """``(renderers of figure g1, legend labels, warnings)`` in *mode*."""
    spec = _spec(plots, bo)
    if mode == "saved":
        r, w = _standalone(spec)
        fig = r.figures["g1"]
    else:
        doc, w = _served(spec)
        figs = [m for m in doc.models if isinstance(m, Plot)
                and any(isinstance(x, GlyphRenderer) for x in drawn_renderers(m))]
        assert len(figs) == 1, len(figs)
        fig = figs[0]
    rends = [x for x in drawn_renderers(fig) if isinstance(x, GlyphRenderer)]
    labels = [_text(i.label) for side in (fig.center, fig.above, fig.below,
                                          fig.left, fig.right)
              for L in side if isinstance(L, Legend) for i in L.items]
    return rends, labels, w
