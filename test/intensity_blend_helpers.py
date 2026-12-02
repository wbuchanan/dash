"""Helpers of ``test/test_intensity_blend.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_intensity_blend`` takes them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)
from bokeh.models import GlyphRenderer  # noqa: E402


def _renderers(d):
    return [r for f in d.figures for r in f.renderers
            if isinstance(r, GlyphRenderer)]
