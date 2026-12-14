"""Helpers of ``test/test_axisn_minor.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_axisn_minor`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)


def _minor_labels(fig, letter, num):
    """Sorted positions of the visible minor labels of axis *num*."""
    pos = []
    for m in fig.renderers:
        if getattr(m, "name", None) != "dash_minor_labels" \
                or list(m.tags or []) != [letter, str(num)]:
            continue
        pos += [float(v) for v in m.data_source.data["pos"]]
    return sorted(pos)
