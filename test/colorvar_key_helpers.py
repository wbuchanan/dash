"""Helpers of ``test/test_colorvar_key.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_colorvar_key`` takes
them back by name."""
import os
import sys
import numpy as np
import pandas as pd
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))


def _surface():
    """A two-date surface: z = x + y on a 6 x 6 grid, each date its own
    offset (sysuse surface's shape, small)."""
    xs, ys = np.meshgrid(np.arange(6.0), np.arange(6.0))
    rows = []
    for d, off in ((1.0, 0.0), (2.0, 3.0)):
        for x, y in zip(xs.ravel(), ys.ravel()):
            rows.append({"date": d, "lon": x, "lat": y, "temp": x + y + off})
    return pd.DataFrame(rows)
import json  # noqa: E402
_KEY_FIXTURE = os.path.join(_HERE, "fixtures", "colorvar_key_truth.json")


def _key_truth():
    with open(_KEY_FIXTURE, encoding="utf-8") as fh:
        return json.load(fh)
#: The probes' plot options (colorvar_key_truth.json "command").
_KEY_OPTS = {
    "K1": {"colorvar": "rep78", "colordiscrete": "colordiscrete"},
    "K2": {"colorvar": "foreign", "colordiscrete": "colordiscrete"},
    "K3": {"colorvar": "rep78", "colorlevels": "3"},
    "K4": {"colorvar": "rep78", "colorcuts": "2 4"},
    "K8": {"colorvar": "rep78", "colordiscrete": "colordiscrete",
           "colorcuts": "3 4", "colorotherlabel": '"rest"'},
    "K_cont": {"colorvar": "price"},
}
_P_OPTS = {
    "P_alt": "altaxis",
    "P_reg": "region(fcolor(gs14) lcolor(red))",
    "P_bm": "bmargin(large)",
    "P_bm_m": "bmargin(medium)",
    "P_bm_v": "bmargin(vlarge)",
    "P_sub": 'subtitle("S") note("N") caption("C")',
    "P_bp_7": "ring(0) position(7) bplacement(sw)",
    "P_bp_7c": "ring(0) position(7)",
    "P_bp_n": "bplacement(north)",
    "P_bp_s": "bplacement(south)",
    "K1": "",
    "P_ti": 'title("Z")',
    "P_tbx": 'title("Z", box)',
    "P_tbx2": 'title("Price in dollars", box)',
    "P_tbx3": 'title("WWW", box)',
    "P_tbx4": 'title("iii", box)',
}
