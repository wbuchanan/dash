"""Helpers of ``test/test_colorvar_steps.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_colorvar_steps`` takes
them back by name."""
from __future__ import annotations
import datetime
import math
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)


def _hex(c):
    c = str(c).strip().lower()
    if c.startswith("#") and len(c) == 9:
        c = c[:7]
    return c


def _ms(value):
    """A number, or a date the page holds as a datetime as epoch ms."""
    if type(value).__name__ == "datetime64":
        return float(value.astype("datetime64[ms]").astype("int64"))
    if isinstance(value, datetime.datetime):
        if value.tzinfo is not None:
            value = value.replace(tzinfo=None) - value.utcoffset()
        return (value - datetime.datetime(1970, 1, 1)).total_seconds() * 1e3
    return float(value)


def _colour_of(mapper, value):
    """The colour Bokeh draws *value* in through *mapper* (BokehJS's
    linear and log scan: equal bins over low .. high, closed below)."""
    if value is None or (isinstance(value, float) and value != value):
        return _hex(mapper.nan_color)
    pal = [_hex(c) for c in mapper.palette]
    name = type(mapper).__name__
    if name == "CategoricalColorMapper":
        fac = list(mapper.factors)
        return pal[fac.index(value)] if value in fac else _hex(
            mapper.nan_color)
    v, lo, hi = _ms(value), _ms(mapper.low), _ms(mapper.high)
    if name == "LogColorMapper":
        v, lo, hi = math.log(v), math.log(lo), math.log(hi)
    if v < lo:
        return pal[0]
    if v > hi:
        return pal[-1]
    k = int((v - lo) / (hi - lo) * len(pal))
    return pal[min(k, len(pal) - 1)]


from colorvar_options_helpers import _rgb  # noqa: E402,F401


def _canonical(labels):
    seen, out = {}, []
    for lab in labels:
        seen.setdefault(lab, len(seen))
        out.append(seen[lab])
    return out
