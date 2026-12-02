"""Helpers of ``test/test_accessibility.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_accessibility`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
from mode_parity_helpers import _kpi, _spec
_SCATTER = {"type": "scatter", "yvar": "mpg", "xvar": "weight",
            "options": {}}
_LFIT = {"type": "lfit", "yvar": "mpg", "xvar": "weight", "options": {}}
_HIST = {"type": "histogram", "var": "mpg", "options": {}}


def _filters(*rows):
    return [dict({"exclude": [], "label": ""}, **r) for r in rows]
#: Page A: a titled scatter and an untitled two-layer graph in two tabs, a
#: dropdown filter and a KPI.
SPEC_A = _spec(
    graphs=[("g1", [_SCATTER], {"title": "Mileage by weight"}),
            ("g2", [_SCATTER, _LFIT], {})],
    kpis=[_kpi("k1", title="Average mileage")],
    build_options={"tabs": "One: g1 / Two: g2",
                   "filters": _filters({"varname": "foreign",
                                        "type": "dropdown"})})
#: Page B: a histogram, a scatter with its data table, a multi filter, a
#: range read right to left and a slider.
SPEC_B = _spec(
    graphs=[("g1", [_HIST], {}), ("g2", [_SCATTER], {"table": "on"})],
    build_options={"filters": _filters(
        {"varname": "rep", "type": "multi"},
        {"varname": "weight", "type": "range", "direction": "rtl"},
        {"varname": "price", "type": "slider"})})
