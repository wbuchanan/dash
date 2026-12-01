"""A date's place on a colour key's axis outside Stata's dates (BUGS.md "The
page's dash_cvar_to_ms placed a %td or %tc value outside Stata's dates on
the axis").

The page's dash_cvar_to_ms turns a date kind's Stata units into the
milliseconds the axis is drawn in; its comment calls it
_dash_units_to_axis for one value, whose contract is a missing position
(NaN) for a value outside Stata's dates, 01jan0100 to 31dec9999, where
there is no date to draw.  For %td and %tc the page returned a position
all the same (found 01dec2026 by ARCH-4 option B's old-against-new
comparison of the two copies).  Run in the engine the build uses, so no
node is needed.  Since ARCH-4 task 5a the page holds that rule once, in
dash_axis_value_of, which the colour key's ticks call (dash_cvar_to_ms is
gone); these tests read it there.
"""
import math
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(_HERE, "..")))

import dash_render as dr  # noqa: E402

_LO_D, _HI_D = dr._DASH_FMT_RANGE["d"]        # 01jan0100, 31dec9999 in days


def _page(values, kind):
    return dr._dash_js_map("dash_axis_value_of", [float(v) for v in values],
                            kind)


class TestOutsideStataSDatesThereIsNoPosition:

    @pytest.mark.parametrize("kind,values", [
        ("td", [_LO_D - 1, _HI_D + 1, -3e6, 3e6, math.inf, -math.inf]),
        ("tc", [dr._STATA_MS_MIN - 1, dr._STATA_MS_MAX + 1, 1e20,
                math.inf, -math.inf]),
        ("tC", [dr._STATA_MS_MAX + 1, math.inf]),
        ("tm", [1e7, -1e7, math.inf]),
    ])
    def test_a_value_past_either_end_has_no_position(self, kind, values):
        assert all(math.isnan(v) for v in _page(values, kind)), _page(values, kind)

    @pytest.mark.parametrize("kind,values", [
        ("td", [_LO_D, _HI_D, 0.0, 14977.5]),
        ("tc", [dr._STATA_MS_MIN, dr._STATA_MS_MAX, 0.0]),
        ("tm", [492.5, 745.0]),
    ])
    def test_a_value_inside_is_placed(self, kind, values):
        got = _page(values, kind)
        assert all(math.isfinite(v) for v in got), got

    def test_inside_it_is_the_python_s_position(self):
        # the two copies agree where both draw (the Python's own contract)
        for kind, values in (("td", [_LO_D, 14977.5, _HI_D]),
                             ("tc", [0.0, 1.5e12]), ("tm", [492.5, 745.0])):
            assert _page(values, kind) == list(
                dr._dash_units_to_axis(values, kind))
