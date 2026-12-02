"""Helpers of ``test/test_second_axis_moves.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_second_axis_moves`` takes
them back by name."""
import json
import os
import sys
import warnings
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
from mode_parity_helpers import (
    _layout_tree,
    _served,
    _served_after_move)
from saved_filter_layers_helpers import _move, _render  # noqa: E402
_FIXTURE = os.path.join(_HERE, "fixtures", "axis2_move_truth.json")
with open(_FIXTURE, encoding="utf-8") as _fh:
    _TRUTH = json.load(_fh)


def _extra(fig):
    """``{name: (start, end)}`` of a Bokeh figure's extra ranges."""
    return {k: (float(v.start), float(v.end)) for k, v in
            list(fig.extra_y_ranges.items())
            + list(fig.extra_x_ranges.items())}


def _extra_of_profile(p):
    a = p["axes"]
    return {k: (v["start"], v["end"])
            for k, v in list(a["extra_y"].items()) + list(a["extra_x"].items())}


def _figs(r):
    return list(r.figures.values())


def _saved_moved(spec, action):
    r = _render(spec)
    _move(r, action)
    return [_extra(f) for f in _figs(r)]


def _served_moved(spec, action):
    figs, _ = _served_after_move(spec, action)
    return [_extra_of_profile(f) for f in figs]


def _profiles(mode, spec):
    """The figure profiles of *spec* in *mode*."""
    figs = []
    if mode == "saved":
        _layout_tree(_render(spec)._last_layout_root, figs)
    else:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            doc, _ = _served(spec)
        _layout_tree(doc.roots[0], figs)
    return figs


def _sides(profile, letter):
    """``[(panel, title, range name)]`` of the visible axes of *letter*."""
    which = 1 if letter == "y" else 0
    return [(a["panel"], a["label"], a["range_names"][which])
            for a in profile["axes"][letter] if a["visible"]]
