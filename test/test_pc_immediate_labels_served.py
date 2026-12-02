"""The served application's tests of test_pc_immediate_labels.py.

Split from test_pc_immediate_labels.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_pc_immediate_labels.py.
"""
import pytest  # noqa: F401

import test_pc_immediate_labels as _src
from split_helpers import helpers_of
from test_pc_immediate_labels import (  # noqa: F401
    _points, plot_for)


class TestHeadlabel(helpers_of(_src.TestHeadlabel)):
    def test_served_move_keeps_the_head(self):
        """The served app's own widget callback: after a move the labels
        kept are at their second points."""
        from bokeh.plotting import figure as _Figure
        from mode_parity_helpers import (
            _DF as PDF,
            _fire,
            _served,
            _spec,
            _walk_models,
            _widgets_of)
        spec = _spec([plot_for("pcscatter", {"mlabel": "rep",
                                             "headlabel": "headlabel"})],
                     {"filter": "price, type(range)"})
        doc, _ = _served(spec)
        w = [w for w in _widgets_of(doc)
             if type(w).__name__ == "RangeSlider"][0]
        _fire(w, (4500.0, 11385.0))
        figs = [m for m in _walk_models(doc) if isinstance(m, _Figure)]
        keep = PDF[(PDF["price"] >= 4500) & (PDF["price"] <= 11385)]
        want = set(zip(keep["foreign"].astype(float),
                       keep["price"].astype(float)))
        assert figs and _points(figs) == want

    # Parametrized over both formats: written in test_pc_immediate_labels.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_labels_the_second_point = _src.TestHeadlabel.test_labels_the_second_point
    test_pcarrowi_labels_the_head = _src.TestHeadlabel.test_pcarrowi_labels_the_head
    test_pcarrowi_recast_pcbarrow = _src.TestHeadlabel.test_pcarrowi_recast_pcbarrow
    test_without_headlabel_the_first_point = _src.TestHeadlabel.test_without_headlabel_the_first_point


class TestImmediateRecast(helpers_of(_src.TestImmediateRecast)):
    # Parametrized over both formats: written in test_pc_immediate_labels.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_pci_labels_under_recast = _src.TestImmediateRecast.test_pci_labels_under_recast
    test_pci_plain_draws_none = _src.TestImmediateRecast.test_pci_plain_draws_none
    test_pci_recast_headlabel_labels_the_head = _src.TestImmediateRecast.test_pci_recast_headlabel_labels_the_head
    test_scatteri_labels_under_recast = _src.TestImmediateRecast.test_scatteri_labels_under_recast
