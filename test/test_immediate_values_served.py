"""The served application's tests of test_immediate_values.py.

Split from test_immediate_values.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_immediate_values.py.
"""
import pytest  # noqa: F401

import test_immediate_values as _src
from split_helpers import helpers_of
from test_immediate_values import (  # noqa: F401
    _D, _SEQ, _all_labels, _app_source, _glyphs, _load_app, _mls_select,
    _notes, _session, _text_field, make_spec)


class TestBothModesDrawTheSame(helpers_of(_src.TestBothModesDrawTheSame)):
    def test_scatteri_with_labels_clocks_and_a_missing_point(self, tmp_path):
        plot = {"type": "scatteri", "options": {"mlabcolor": "navy"},
                "values": [[20.0, 3000.0, "A", 9], [30.0, 4000.0, "B", None],
                           [25.0, 3500.0, "C", 3.5], [None, 2000.0, "D", 3],
                           [22.0, 2500.0]]}
        s, v, sw, vw = self._pair(tmp_path, plot)
        assert _glyphs(s) == _glyphs(v) and _glyphs(s)
        assert _all_labels(s) == _all_labels(v)
        assert [t for (_, _, t, _, _) in _all_labels(s)] == \
            [("A",), ("C",), ("B",)]
        assert _notes(sw, "scatteri") == _notes(vw, "scatteri")
        assert len(_notes(sw, "clock")) == 1

    def test_pci_with_labels_clocks_and_a_missing_coordinate(self, tmp_path):
        plot = {"type": "pci", "options": {"lcolor": "maroon"},
                "values": [[20.0, 3000.0, 30.0, 4000.0, "A", 3],
                           [25.0, 2000.0, 22.0, 3500.0],
                           [None, 1.0, 2.0, 3.0, "B", None]]}
        s, v, sw, vw = self._pair(tmp_path, plot)
        assert _glyphs(s) == _glyphs(v)
        assert _glyphs(s) == [("Segment", {"x0": [3000.0, 2000.0],
                                           "y0": [20.0, 25.0],
                                           "x1": [4000.0, 3500.0],
                                           "y1": [30.0, 22.0]})]
        assert _all_labels(s) == _all_labels(v) == []
        assert _notes(sw, "pci") == _notes(vw, "pci")

    def test_pcarrowi_with_an_odd_clock_position(self, tmp_path):
        plot = {"type": "pcarrowi", "options": {},
                "values": [[20.0, 3000.0, 30.0, 4000.0, "A", 3.5],
                           [25.0, 2000.0, 22.0, 3500.0, "B", 6]]}
        s, v, sw, vw = self._pair(tmp_path, plot)
        assert _all_labels(s) == _all_labels(v)
        # WP-30 P1.12a (Evidence E5, twoway measured): pcarrow's origin is
        # half the scheme marker size, 2.93334 + gap 2.66667 = 5.6 px.
        assert [(dx, dy) for (dx, dy, _, _, _) in _all_labels(s)] == \
            [(0, -_D), (0, _D)]
        assert _notes(sw, "pcarrowi") == _notes(vw, "pcarrowi")
        assert len(_notes(sw, "clock")) == 1

    def test_a_scatteri_label_reaches_the_served_page_as_text(self, tmp_path):
        """The label is data in the served document, drawn at its clock
        position, whatever it holds."""
        payload = "</script><script>alert(1)</script>{bf:X}"
        spec = make_spec([{"type": "scatteri", "options": {},
                           "values": [[1.0, 2.0, payload, 9]]}])
        doc = _session(_load_app(_app_source(tmp_path, spec),
                                 "imm_%d" % next(_SEQ)))
        got = [(round(ls.x_offset, 4), round(ls.y_offset, 4),
                list(ls.source.data[_text_field(ls)]))
               for ls in _mls_select(doc)]
        # WP-30 P1.12a (Evidence E5, twoway measured): 9 o'clock is
        # -(radius + default gap), -(2.93334 + 2.66667) px.
        # Flipped (WP-30 P1.11b): {bf:X} is graph-text markup, which twoway
        # draws as the bold text; the label stays text, never HTML or
        # script.
        assert got == [(-_D, 0, [payload.replace("{bf:X}", "X")])]
