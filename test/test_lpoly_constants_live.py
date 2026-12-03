"""The lpoly rule-of-thumb constants for degree 4-7 are live (WP-31 F4).

GAPS3 F4: ``_LPOLY_ROT_CONSTANTS`` held the Fan-Gijbels constants for
pe = 5 and 7 (degree 4-7) while ``degree=int,0,3`` refused every degree
that reads them, and its comment called them dormant.  C10b bounded
degree() at 7 (test_lpoly_degree.py); here every row of the table is
shown read by the bandwidth rule at a degree the rule table accepts, and
the comment says so.
"""
import os
import re
import sys

import pandas as pd

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))

import dash_render as dr  # noqa: E402
from common_helpers import _render_open  # noqa: E402

_SRC = os.path.join(_HERE, "..", "dash_render.py")
_ADO = os.path.join(_HERE, "..", "dash.ado")
_AUTO = os.path.join(_HERE, "fixtures", "data", "auto.csv")


def _comment():
    """The comment block directly above the table."""
    with _render_open() as fh:
        lines = fh.read().split("\n")
    at = lines.index("_LPOLY_ROT_CONSTANTS = {")
    out = []
    for ln in reversed(lines[:at]):
        if not ln.startswith("#"):
            break
        out.append(ln)
    return " ".join(reversed(out))


def _degree_bound():
    # Flipped (WP-31 D35): the rule was degree=int,0,7; it is degree=int,0,
    # every nonnegative degree as twoway takes it, so the upper end is the
    # bounded fit's (_LPOLY_DEGREE_FIT_MAX) -- the table now holds pe up
    # to 31.
    with open(_ADO, encoding="utf-8") as fh:
        m = re.search(r"\bdegree=int,(\d+)(?:,(\d+))?\s", fh.read())
    hi = int(m.group(2)) if m.group(2) else dr._LPOLY_DEGREE_FIT_MAX
    return int(m.group(1)), hi


class _Reads(dict):
    """The table, counting each key ``get`` reads."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.reads = {}

    def get(self, key, default=None):
        self.reads[key] = self.reads.get(key, 0) + 1
        return super().get(key, default)


class TestTheComment:
    def test_constants_are_live(self):
        text = _comment()
        assert "dormant" not in text
        assert "live" in text and "degree 4-7" in text

    def test_every_row_is_reachable(self, monkeypatch):
        d = pd.read_csv(_AUTO)
        x = d["weight"].to_numpy(float)
        y = d["mpg"].to_numpy(float)
        lo, hi = _degree_bound()
        # Flipped (ARCH-4 option B, task 5a): the rule is the page's
        # (dash_lpoly_rot_detail), which reads the table as spliced into
        # the page, so a read of the Python dict is not seen.  Each row is
        # shown read instead by h / C: the global fit does not depend on
        # the kernel, so at one pe every kernel's h over its own row's C is
        # the same number -- a row not read, or another row read, breaks it.
        terms = {}
        for kernel, pe in sorted(dr._LPOLY_ROT_CONSTANTS):
            degree = pe - 1
            assert lo <= degree <= hi, (kernel, pe, "beyond degree()'s rule")
            h = dr.GlyphMapper._default_lpoly_bwidth(x, y, None, degree,
                                                     kernel)
            assert h == h and h > 0, (kernel, pe, h)
            terms.setdefault(pe, []).append(
                h / dr._LPOLY_ROT_CONSTANTS[(kernel, pe)])
        assert sorted(terms) == sorted({pe for _k, pe in dr._LPOLY_ROT_CONSTANTS})
        for pe, t in terms.items():
            assert len(t) == len(_Reads(dr._LPOLY_ROT_CONSTANTS)) // len(terms)
            assert max(t) / min(t) - 1 <= 1e-15, (pe, t)
