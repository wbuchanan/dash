"""The served application's tests of test_label_key_chrome.py.

Split from test_label_key_chrome.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_label_key_chrome.py.
"""
import pytest  # noqa: F401

import test_label_key_chrome as _src
from split_helpers import helpers_of
from test_label_key_chrome import (
    _LABELLED,
    _key_chrome,
    _mls_select,
    plot_for)
import served_linked_views_helpers as tlv  # noqa: E402

pytestmark = pytest.mark.release


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_the_served_label_and_key_keep_their_style(self, tmp_path):
        """A served filter move redraws data, never a label's or the key's
        style: s1rcolor's labels stay #ffff00 at small and the key's labels
        #ffffff."""
        spec = tlv._spec(
            [tlv._graph("g1", [plot_for("scatter", _LABELLED)]),
             tlv._graph("g2", [plot_for("scatter", {"colorvar": "price"})])],
            [tlv._filter("dropdown")], link="")
        spec["build_options"]["scheme"] = "s1rcolor"
        doc = tlv._served_doc(tmp_path, spec)
        tlv._fire(doc, "foreign", "1")
        (ls,) = _mls_select(doc)
        # Flipped (WP-42 CV-3): the key was a ColorBar; it is a key cell.
        (cell,) = [p for p in doc.select({"tags": "dash_key_cell"})]
        bar = _key_chrome(cell)
        assert (str(ls.text_color).lower(), ls.text_font_size) == \
            ("#ffff00", "8pt")
        assert str(bar.major_label_text_color).lower() == "#ffffff"


class TestEveryLabelledTypeTakesItsLayersColour(helpers_of(_src.TestEveryLabelledTypeTakesItsLayersColour)):
    # Parametrized over both formats: written in test_label_key_chrome.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_second_layer = _src.TestEveryLabelledTypeTakesItsLayersColour.test_the_second_layer


class TestMarkerLabelsAgainstTheFixture(helpers_of(_src.TestMarkerLabelsAgainstTheFixture)):
    # Parametrized over both formats: written in test_label_key_chrome.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_probe = _src.TestMarkerLabelsAgainstTheFixture.test_each_probe


class TestTheColourKeyAgainstTheFixture(helpers_of(_src.TestTheColourKeyAgainstTheFixture)):
    # Parametrized over both formats: written in test_label_key_chrome.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_probe = _src.TestTheColourKeyAgainstTheFixture.test_each_probe
