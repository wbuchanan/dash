"""Helpers of ``test/test_msangle_mlabstyle.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_msangle_mlabstyle`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))


from common_helpers import _mls_select  # noqa: E402,F401


def _labelsets(fs):
    return [ls for f in fs for ls in _mls_select(f)]
