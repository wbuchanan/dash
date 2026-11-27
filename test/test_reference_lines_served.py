"""The served application's tests of test_reference_lines.py.

Split from test_reference_lines.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_reference_lines.py.
"""
import pytest  # noqa: F401

from test_reference_lines import (  # noqa: F401
    _sc, _spec, dr, warnings)


class TestTheServedCopy:
    def test_the_app_carries_the_helpers(self, tmp_path):
        spec = _spec([_sc()], {"scheme": "s2color"}, {"xline": "1/3"})
        from test_mode_parity import _write
        _, sp, dp = _write(spec)
        ap = tmp_path / "app.py"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(str(ap))
        src = ap.read_text(encoding="utf-8")
        for name in ("_dash_refline_copies", "_dash_refline_positions",
                     "_dash_refline_tally"):
            assert f"def {name}(" in src, name
