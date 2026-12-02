"""Helpers of ``test/test_export_composite.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_export_composite`` takes them back by name."""


def _cb():
    import test_csp_browser
    return test_csp_browser
