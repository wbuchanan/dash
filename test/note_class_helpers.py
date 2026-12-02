"""Helpers of ``test/test_note_class.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_note_class`` takes them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.dirname(_HERE))
import dash_render as dr  # noqa: E402
from conftest import render_models  # noqa: E402
import option_validation_helpers as tov  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
import warnings  # noqa: E402


def _saved(plots, go=None):
    """The saved page's warnings for *plots* under graph options *go*."""
    _, sp, dp = tov._write(tp._spec(plots, None, go))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    return sorted(str(w.message) for w in caught)
