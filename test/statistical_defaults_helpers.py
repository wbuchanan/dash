"""Helpers of ``test/test_statistical_defaults.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_statistical_defaults`` takes them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
from dash_render import GlyphMapper  # noqa: E402
from dash_render import OptionTranslator  # noqa: E402
from dash_render import SchemeParser  # noqa: E402
import pytest  # noqa: E402


@pytest.fixture
def mapper():
    return GlyphMapper(OptionTranslator(), SchemeParser("s2color"))
