"""Helpers of ``test/test_arrowheads.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_arrowheads`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
#: The extract script's five rows, y1 x1 y2 x2.
ROWS = [(1, 1, 2, 2), (2, 1, 3, 3), (3, 2, 4, 2), (4, 3, 5, 4), (5, 4, 6, 6)]


def _rows_data(rows=ROWS):
    return {"y1": [float(r[0]) for r in rows], "x1": [float(r[1]) for r in rows],
            "y2": [float(r[2]) for r in rows], "x2": [float(r[3]) for r in rows]}
