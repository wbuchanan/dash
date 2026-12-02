"""Helpers of ``test/test_glyphs.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_glyphs`` takes them back by name."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bokeh.models import ColumnDataSource  # noqa: E402
import pytest  # noqa: E402


@pytest.fixture
def range_cds(range_df):
    return ColumnDataSource(range_df)
