"""The served application's tests of test_recast_range_pc.py.

Split from test_recast_range_pc.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_recast_range_pc.py.
"""
import pytest  # noqa: F401

from test_recast_range_pc import (  # noqa: F401
    _MODES, _T, _figs, _hist, _read, _types)


class TestUnknownName:

    def test_histogram_notes_and_rspike(self):
        """twoway's answer to recast(bogus) on histogram: its two notes and
        rspike (H02); dash.ado writes rspike after the same notes, so the
        spec's recast is rspike and spikes are drawn."""
        assert _T["H02"]["type"] == "rspike"
        assert len(_T["H02"]["lines"]) == 2
        for mode in _MODES:
            fig = _figs(mode, [_hist(recast="rspike")])[0]
            assert "Segment" in _types(fig) and "Quad" not in _types(fig)
        ado = _read("dash.ado")
        body = ado[ado.index("program define _dash_recast_opt"):]
        body = body[:body.index("\nend\n")]
        # No histogram special case: the class's fallback is taken.
        assert 'if "`ptype\'" == "histogram" {' not in body
