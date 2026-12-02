"""Helpers of ``test/test_date_axis_ticks.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_date_axis_ticks`` takes them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import default_axes_helpers as tda_h  # noqa: E402


def _move(mode, obj, value):
    if mode == "saved":
        return tda_h._move_saved(obj, "RangeSlider", value)
    return tda_h._move_served(obj, "RangeSlider", value)
