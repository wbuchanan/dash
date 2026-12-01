"""The page's rules with the build's old Python types, for tests whose
Python copy went once the build called the page (ARCH-4 option B)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import dash_render as dr  # noqa: E402


def each(name, cases):
    """The page's function *name* over the argument lists *cases* in one
    crossing to the build's engine: ``[name(*c) for c in cases]``, each
    result as ``_dash_js`` gives it.  A test that sweeps a rule over
    thousands of values crossed once a value before (about 0.5 ms each)."""
    dr._dash_js_engine()["ctx"].eval(
        "LIB.__dash_test_each = function (name, cases) {"
        " const f = LIB[name]; return cases.map((c) => f(...c)); }; 0")
    return dr._dash_js("__dash_test_each", name, [list(c) for c in cases])


def count_ticks(lo, hi, n, table=None):
    """twoway's ticks for ``#n`` over *lo* .. *hi* on a number axis: the
    page's ``dash_count_ticks`` (the natscale model), with Stata's own
    answer for a range *table* holds or Stata gives as the page is built
    (``_dash_js_stata``)."""
    return dr._dash_js_stata(table, "dash_count_ticks", lo, hi, n, None)


def cvar_ticks(lo, hi, spec=None):
    """The page's colour-key ticks over *lo* .. *hi* by the tick *spec*
    (``dash_cvar_ticks``: natscale #5, zlabel(#N)'s count with its
    listed values, or zlabel(minmax)'s ends)."""
    return dr._dash_js("dash_cvar_ticks", float(lo), float(hi), spec)


def dot_positions(lo, hi, vals, extend=True, ndots=75, limit=None):
    """The page's dash_dot_positions as ``(positions, rows, ndots used)``:
    float positions, the index into *vals* each dot belongs to."""
    try:
        lo, hi, nd = float(lo), float(hi), float(ndots)
    except (TypeError, ValueError):
        return np.empty(0, dtype=float), np.empty(0, dtype=np.int64), ndots
    pos, rows, used = dr._dash_js(
        "dash_dot_positions", lo, hi, np.asarray(vals, dtype=float).ravel(),
        bool(extend), nd, None if limit is None else float(limit),
        arrays="numpy")
    return (np.asarray(pos, dtype=float), np.asarray(rows, dtype=np.int64),
            used)
