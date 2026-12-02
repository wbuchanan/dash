"""Helpers of ``test/test_scheme_fidelity.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_scheme_fidelity`` takes
them back by name."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
#: The 26 schemes Stata ships in BASE/s, every one of which dash translates.
EXPECTED_SCHEMES = (
    "stcolor", "stcolor_alt", "stgcolor", "stmono1", "stmono2", "stsj",
    "s2color", "s2mono", "s2gcolor", "s1color", "s1mono", "s1rcolor",
    "economist", "sj",
    # WP-17: the six that were missing.
    "s2manual", "s1manual", "s2gmanual", "s2color8", "sttrans", "stgcolor_alt",
    # WP-30 P1.25a: StataCorp's six internal schemes
    "meta", "stcolor_meta", "stcolor_mv", "stcoloralias", "stgcolor_meta",
    "stgcolor_mv",
)
