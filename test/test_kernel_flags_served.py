"""The served application's tests of test_kernel_flags.py.

Split from test_kernel_flags.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_kernel_flags.py.
"""
import pytest  # noqa: F401

import test_kernel_flags as _src
from split_helpers import helpers_of
from test_kernel_flags import (  # noqa: F401
    KERNELS, _curve, np)


class TestBothModesDrawTheNamedKernel(helpers_of(_src.TestBothModesDrawTheNamedKernel)):
    @pytest.mark.parametrize("ptype", ["lpoly", "lpolyci", "kdensity"])
    @pytest.mark.parametrize("kernel", KERNELS)
    def test_the_served_curve_is_the_standalone_curve(self, tmp_path, ptype,
                                                      kernel):
        sx, sy = _curve(tmp_path, ptype, kernel, served=True)
        tx, ty = _curve(tmp_path, ptype, kernel, served=False)
        on = np.interp(sx, tx, ty)
        worst = float(np.nanmax(np.abs(on - sy)))
        scale = max(1.0, float(np.nanmax(np.abs(ty))))
        tol = 0.02 if ptype == "kdensity" else 1e-9
        assert worst <= tol * scale, (
            f"{ptype} kernel({kernel}): served differs from standalone by "
            f"{worst:.3g}"
        )
