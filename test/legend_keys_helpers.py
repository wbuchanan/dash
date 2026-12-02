"""Helpers of ``test/test_legend_keys.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_legend_keys`` takes them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import by_axes_keys_helpers as bk  # noqa: E402


def _sc(y="mpg", **o):
    return bk._p("scatter", y=y, **o)
