"""Helpers of ``test/test_contour_outlines.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_contour_outlines`` takes
them back by name."""
import os
import sys
import numpy as np
import pandas as pd
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))
import contour_gen_helpers as cg  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402


def _scatter_df(n=60):
    """Scattered points: dash fits the surface itself."""
    rng = np.random.default_rng(20261029)
    df = pd.DataFrame({"x": rng.uniform(0, 10, n), "y": rng.uniform(0, 10, n)})
    df["z"] = np.sin(df["x"] / 2) + np.cos(df["y"] / 3)
    df["half"] = (df["y"] >= 5).astype(float)
    return df


def _draw(mode, plot, df):
    figs, msgs = cg._figs_msgs(mode, tp._spec([plot]), df)
    [fig] = figs
    return fig, msgs
