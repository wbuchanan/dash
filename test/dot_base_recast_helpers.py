"""Helpers of ``test/test_dot_base_recast.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_dot_base_recast`` takes them back by name."""


def _dot(**o):
    return {"type": "dot", "yvar": "mpg", "xvar": "weight", "options": o}
