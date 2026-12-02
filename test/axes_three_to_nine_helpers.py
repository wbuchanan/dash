"""Helpers of ``test/test_axes_three_to_nine.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_axes_three_to_nine`` takes them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import mode_parity_helpers as tp  # noqa: E402


def _models(mode, spec):
    if mode == "saved":
        r, _w = tp._standalone(spec)
        return list(r._last_layout_root.references())
    doc, _w = tp._served(spec)
    return [m for root in doc.roots for m in root.references()]
