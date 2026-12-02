"""Helpers of ``test/test_arrowhead_schemes.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_arrowhead_schemes`` takes them back by name."""


def _chrome_ok():
    try:
        import responsive_probe as rp
        return rp.find_chrome() is not None
    except ImportError:
        return False
