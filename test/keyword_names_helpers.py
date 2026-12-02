"""Helpers of ``test/test_keyword_names.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_keyword_names`` takes them back by name."""
from dash_render import DashRenderer  # noqa: E402
from adversarial_matrix_helpers import _write_inputs  # noqa: E402
import warnings  # noqa: E402


def _kpi(name, **kw):
    k = {"name": name, "stat": "mean", "var": "mpg", "fmt": "%9.2f",
         "title": name, "subtitle": "", "color": "", "bgcolor": "",
         "update": "filter", "if_expr": "", "in_expr": ""}
    k.update(kw)
    return k


def _saved(tmp_path, spec):
    """(renderer, page, warnings) from the saved-dashboard renderer."""
    sp, dp = _write_inputs(tmp_path, spec)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = DashRenderer(sp, dp)
        page = r.render()
    return r, page, [str(w.message) for w in caught]
