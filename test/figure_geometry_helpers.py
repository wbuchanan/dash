"""Helpers of ``test/test_figure_geometry.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_figure_geometry`` takes
them back by name."""
import json
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))
_FIX = os.path.join(_HERE, "fixtures", "figure_geometry_truth.json")


def _truth():
    with open(_FIX, encoding="utf-8") as fh:
        return json.load(fh)["probes"]
