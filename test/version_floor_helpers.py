"""Helpers of ``test/test_version_floor.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_version_floor`` takes
them back by name."""
import os
import re
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.join(_HERE, "..")
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HERE)


def _read(rel):
    with open(os.path.join(_ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def _setup_ado_floor():
    text = _read("dash_setup.ado")
    pymin = re.search(r'return local pymin "([^"]+)"', text)
    bokeh = re.search(r'local\s+min_bokeh\s+"([^"]+)"', text)
    numpy = re.search(r'local\s+min_numpy\s+"([^"]+)"', text)
    pandas = re.search(r'local\s+min_pandas\s+"([^"]+)"', text)
    assert pymin and bokeh and numpy and pandas, (
        "the floor lines were not found in dash_setup.ado")
    return pymin.group(1), bokeh.group(1), numpy.group(1), pandas.group(1)
