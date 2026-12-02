"""Helpers of ``test/test_colorvar_parts.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_colorvar_parts`` takes them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
from colorvar_steps_helpers import _rgb  # noqa: E402


def _close(got, want):
    """Sorted colour lists equal to within 1/255 a channel."""
    got, want = sorted(got), sorted(want)
    return len(got) == len(want) and all(
        abs(a - b) <= 1 for g, w in zip(got, want)
        for a, b in zip(_rgb(g), _rgb(w)))
