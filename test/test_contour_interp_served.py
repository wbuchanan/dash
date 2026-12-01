"""The served application's tests of test_contour_interp.py.

Split from test_contour_interp.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_contour_interp.py.
"""
import pytest  # noqa: F401

from test_contour_interp import (  # noqa: F401
    _CONSTANTS, _NAMES, ast, dr, math, np)


class TestServedCarries:
    def test_names_copied(self):
        lines = dr.ServerAppBuilder._shared_stat_lines()
        src = "\n".join(lines)
        tree = ast.parse(src)
        defined = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
        defined |= {t.id for n in tree.body if isinstance(n, ast.Assign)
                    for t in n.targets if isinstance(t, ast.Name)}
        assert set(_NAMES) | set(_CONSTANTS) <= defined
        # The copied text runs on its own: the constants precede the
        # defaults that read them.  Since the build runs the page's rules
        # in an engine (ARCH-4 option B) the text carries the engine too,
        # which reads the modules the app imports.
        import atexit
        import base64
        import hashlib
        import json
        import os
        import re
        import warnings
        import zlib
        from decimal import Decimal
        ns = {"np": np, "math": math, "atexit": atexit, "base64": base64,
              "hashlib": hashlib, "json": json, "os": os, "re": re,
              "warnings": warnings, "zlib": zlib, "Decimal": Decimal}
        exec(compile(src, "<served stat helpers>", "exec"), ns)  # noqa: S102
        s = ns["_dash_contour_surface"]([1, 3, 1, 2, 3], [1, 1, 3, 2, 3],
                                        [1, 2, 3, 10, 4])
        ref = dr._dash_contour_surface([1, 3, 1, 2, 3], [1, 1, 3, 2, 3],
                                       [1, 2, 3, 10, 4])
        assert np.array_equal(s["gz"], ref["gz"])
