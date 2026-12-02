"""Helpers of ``test/test_axis_titles_p9.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file."""
import warnings

import dash_render as dr  # noqa: E402
import by_scales_helpers as tb  # noqa: E402
import default_axes_helpers as tda_h  # noqa: E402


_SC = [tb._plot("scatter", "mpg", "weight")]
_FORMATS = {"weight": "%8.0gc", "mpg": "%8.0g", "price": "%8.0gc"}


def _figs(mode, go, plots=None, scheme=""):
    """The first figure and every warning the build printed."""
    from conftest import render_models
    spec = tda_h._spec(plots or _SC, go, scheme=scheme, formats=_FORMATS)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        if mode == "saved":
            _tag, sp, dp = tda_h._write(spec, "auto")
            r = render_models(dr.DashRenderer(sp, dp))
            figs = tb._panels(list(r.figures.values()))
        else:
            figs = tda_h._figs(mode, spec)
    return figs[0], [str(x.message) for x in w]
