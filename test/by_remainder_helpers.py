"""Helpers of ``test/test_by_remainder.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_by_remainder`` takes
them back by name."""
import json
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import by_grid_helpers as tg  # noqa: E402
_FIXTURE = os.path.join(_HERE, "fixtures", "by_remainder_truth.json")
_FIX = None


def _fix():
    global _FIX
    if _FIX is None:
        with open(_FIXTURE, encoding="utf-8") as fh:
            _FIX = json.load(fh)
    return _FIX


def _probe(pid):
    return _fix()["probes"][pid]


def _data():
    """by_grid's auto data with g4 = mod(_n, 4) and onee = 1 labelled
    "" (the extractor's empty value label)."""
    data = tg._data()
    for i, row in enumerate(data["values"], start=1):
        row["g4"] = float(i % 4)
        row["onee"] = 1.0
    for v in ("g4", "onee"):
        data["variableNames"].append(v)
        data["storageTypes"][v] = "float"
        data["variableIsString"][v] = False
        data["variableLabels"][v] = ""
    data["numberOfVariables"] += 2
    data["variableIndices"] = list(range(1, data["numberOfVariables"] + 1))
    data["valueLabels"]["brempty"] = {"1": ""}
    data["valueLabelNames"]["onee"] = "brempty"
    return data


def _box(fig):
    from bokeh.models import ColorBar
    # WP-41 BY-18: at 2-4 and 8-10 o'clock the box is beside the region.
    for s in ("above", "below", "left", "right"):
        for m in getattr(fig, s):
            if isinstance(m, ColorBar) and m.name == "dash_by_label_box":
                return m
    return None
