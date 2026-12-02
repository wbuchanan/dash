"""Helpers of ``test/test_horizontal.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_horizontal`` takes them back by name."""


def _num(v):
    v = v.get("value") if isinstance(v, dict) else getattr(v, "value", v)
    return float(v)
