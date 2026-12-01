"""A period bar at Stata's first or last period keeps its half on the scale
(BUGS.md "The Python's bar half-ends cut a period bar's half at Stata's
first and last periods").

twoway's bar scale runs over x plus or minus half a bar and |baroffset()|
bars in the axis's units (yxview.class minmax_range), unclipped; the
page's dash_axis_period_ends places those ends so, a fraction of a period
linearly within it.  _dash_bar_half_ends clipped u - d and u + d to
Stata's period range, so a bar at 9999q4 ended at its own centre, half of
it off the scale (found 01dec2026 by ARCH-4 option B's comparison of the
two copies; inside the range they agree exactly).  The expected ends are
calendar arithmetic: half of 9999q4 is 46 of its 92 days.
"""
import os
import sys
from datetime import datetime, timedelta

import numpy as np
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(_HERE, "..")))

import dash_render as dr  # noqa: E402


def _ms(*when):
    return (datetime(*when) - datetime(1970, 1, 1)) / timedelta(milliseconds=1)


# (kind, the bar's period start, its low end, its high end), half 0.5
_CASES = [
    ("tq", (9999, 10, 1), (9999, 8, 16), (9999, 11, 16)),
    ("tq", (100, 1, 1), (99, 11, 16), (100, 2, 15)),
    ("ty", (9999, 1, 1), (9998, 7, 2, 12), (9999, 7, 2, 12)),
    ("ty", (100, 1, 1), (99, 7, 2, 12), (100, 7, 2, 12)),
]


@pytest.mark.parametrize("kind,at,lo,hi", _CASES)
def test_the_half_bar_at_statas_first_and_last_period(kind, at, lo, hi):
    got_lo, got_hi = dr._dash_bar_half_ends(np.array([_ms(*at)]), (0.5, kind))
    assert (float(got_lo[0]), float(got_hi[0])) == (_ms(*lo), _ms(*hi))
