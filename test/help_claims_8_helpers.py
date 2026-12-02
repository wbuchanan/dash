"""Helpers of ``test/test_help_claims_8.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_help_claims_8`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HERE)
from conftest import stata_base                       # noqa: E402
#: Stata's base ado tree: DASH_STATA_BASE, else StataNow's (WP-30 P1.34).
_STATA_BASE = stata_base()
