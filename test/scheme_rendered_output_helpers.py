"""Helpers of ``test/test_scheme_rendered_output.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_scheme_rendered_output`` takes them back by name."""


def _legend(fig):
    lgs = list(fig.legend)
    assert len(lgs) == 1, f"{len(lgs)} legends"
    return lgs[0]
