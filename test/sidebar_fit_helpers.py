"""Helpers of ``test/test_sidebar_fit.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_sidebar_fit`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
#: A dropdown, a range slider and a threshold slider.
FILTERS = "foreign || price, type(range) || mpg, type(slider)"
