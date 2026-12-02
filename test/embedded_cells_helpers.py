"""Helpers of ``test/test_embedded_cells.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_embedded_cells`` takes them back by name."""


def _plot(ptype, **fields):
    p = {"type": ptype, "options": {}}
    p.update(fields)
    return p
