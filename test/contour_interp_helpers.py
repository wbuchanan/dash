"""Helpers of ``test/test_contour_interp.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_contour_interp`` takes them back by name."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import dash_render as dr  # noqa: E402
import numpy as np  # noqa: E402


def _contour_grid(x, y):
    return (np.asarray(dr._dash_js("dash_contour_grid",
                                   np.asarray(x, dtype=float)), dtype=float),
            np.asarray(dr._dash_js("dash_contour_grid",
                                   np.asarray(y, dtype=float)), dtype=float))


def _shepard(x, y, z, gx, gy):
    x, y, z = (np.asarray(a, dtype=float).ravel() for a in (x, y, z))
    return np.array([dr._dash_js("dash_shepard", x, y, z, float(a), float(b))
                     for a, b in zip(np.ravel(gx), np.ravel(gy))])


def _tps_eval(w, x, y, gx, gy):
    x, y = (np.asarray(a, dtype=float).ravel() for a in (x, y))
    return np.array([dr._dash_js("dash_tps_eval", np.asarray(w, dtype=float),
                                 x, y, float(a), float(b))
                     for a, b in zip(np.ravel(gx), np.ravel(gy))])


def _tps_fit(x, y, z):
    f = dr._dash_js("dash_tps_fit", *(np.asarray(a, dtype=float).ravel()
                                      for a in (x, y, z)))
    return np.asarray(f["w"], dtype=float), f["note"]


def _tps_kernel(d2):
    return np.array([dr._dash_js("dash_tps_kernel", float(v))
                     for v in np.ravel(d2)]).reshape(np.shape(d2))
