"""Helpers of ``test/test_computed_layer_rows.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_computed_layer_rows`` takes them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
from bokeh.models import ColumnDataSource  # noqa: E402
import dash_render as dr  # noqa: E402


def _source(frame):
    """A ColumnDataSource carrying the row-identity column the views use."""
    data = {c: list(frame[c]) for c in frame.columns}
    data[dr._ROW_ID_COLUMN] = list(range(len(frame)))
    return ColumnDataSource(data)
