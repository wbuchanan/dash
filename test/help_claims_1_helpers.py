"""Helpers of ``test/test_help_claims_1.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_help_claims_1`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HERE)
from conftest import stata_base, stata_plus  # noqa: E402
_HELP = os.path.join(_ROOT, "dash.sthlp")
#: Stata's own directories, where the help files a "see also" link names
#: live: the base ado tree, one directory per first letter, and PLUS
#: (DASH_STATA_BASE and DASH_STATA_PLUS, WP-30 P1.34).
_STATA_BASE = stata_base()
_STATA_PLUS = stata_plus()


from common_helpers import _read  # noqa: E402,F401


from common_helpers import _help  # noqa: E402,F401


from common_helpers import _between  # noqa: E402,F401
