"""Helpers of ``test/test_serve_launcher.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_serve_launcher`` takes
them back by name."""
import os
import sys
import pandas as pd
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.join(_HERE, "..")
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HERE)
_DF = pd.DataFrame({"mpg": [22.0, 18.0, 25.0],
                    "weight": [2930.0, 3350.0, 2200.0]})
_SPEC = {
    "graphs": [{"name": "g1", "graph_options": {"name": "g1"},
                "plots": [{"type": "scatter", "yvar": "mpg",
                           "xvar": "weight", "options": {}}],
                "options": {}}],
    "kpis": [],
    "build_options": {"layout": "auto", "registry": "g1", "level": "95",
                      "formats": {}},
}


from common_helpers import _free_port  # noqa: E402,F401
