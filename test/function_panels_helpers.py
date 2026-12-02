"""Helpers of ``test/test_function_panels.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_function_panels`` takes
them back by name."""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def _figures(model, out):
    """Every figure under *model*, in layout order."""
    if type(model).__name__.lower() == "figure":
        out.append(model)
        return out
    for kid in getattr(model, "children", None) or []:
        if isinstance(kid, tuple):
            kid = kid[0]
        _figures(kid, out)
    return out
