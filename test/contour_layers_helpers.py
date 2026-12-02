"""Helpers of ``test/test_contour_layers.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_contour_layers`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.join(_HERE, "..")
sys.path.insert(0, _HERE)
sys.path.insert(0, _ROOT)


def _contours(fig):
    return [r for r in fig.renderers if type(r).__name__ == "ContourRenderer"]


from common_helpers import _bars  # noqa: E402,F401
#: The fixture's draw probes: (options, graph options) dash is given.
_CUT_PROBES = {
    "default": ({}, {}),
    "ccuts": ({"ccuts": "15 20 25 30"}, {}),
    "ccuts_unsorted": ({"ccuts": "30 15 25 20"}, {}),
    "levels5": ({"levels": "5"}, {}),
    "levels5_minmax": ({"levels": "5", "minmax": "minmax"}, {}),
    "levels1": ({"levels": "1"}, {}),
    "levels2": ({"levels": "2"}, {}),
    "minmax_alone": ({"minmax": "minmax"}, {}),
    "zlabel5": ({}, {"zlabel": "#5"}),
    "zlabel_list": ({}, {"zlabel": "15(5)35"}),
    "zlabel_plain": ({}, {"zlabel": "15 20 25 30 35"}),
    "zlabel_minmax": ({}, {"zlabel": "minmax"}),
}
