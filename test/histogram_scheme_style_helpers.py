"""Helpers of ``test/test_histogram_scheme_style.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_histogram_scheme_style`` takes them back by name."""


def _col(v):
    return str(getattr(v, "value", v)).lower()
