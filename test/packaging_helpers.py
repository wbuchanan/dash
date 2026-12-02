"""Helpers of ``test/test_packaging.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_packaging`` takes
them back by name."""
from __future__ import annotations
import importlib.util
import itertools
import os
import sys
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_LOAD_COUNTER = itertools.count()


def load_staged_render(install_dir: str):
    """Import ``dash_render.py`` from *install_dir* by path, not from the repo.

    A fresh module name per call keeps each staged copy independent of both the
    repo's ``dash_render`` and of other staged copies, so ``_SCHEMES_DIR`` is
    recomputed from the staged file's own location.
    """
    path = os.path.join(install_dir, "dash_render.py")
    assert os.path.isfile(path), (
        f"dash_render.py was not staged into {install_dir}; "
        "check the f-lines in dash.pkg."
    )
    name = f"dash_render_staged_{next(_LOAD_COUNTER)}"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return name, module
