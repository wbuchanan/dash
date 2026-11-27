"""The served application's tests of test_selected_rows.py.

Split from test_selected_rows.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_selected_rows.py.
"""
import pytest  # noqa: F401

import test_selected_rows as _src
from split_helpers import helpers_of
from test_selected_rows import (  # noqa: F401
    _foreign, _lpoly_cfgs, _lpoly_spec, _x_lp, jo, tp)


class TestTheLpolyGrid(helpers_of(_src.TestTheLpolyGrid)):
    def test_the_grid_follows_n_obs_in_both_modes(self):
        spec = _lpoly_spec(74)
        r = jo._saved(spec, _foreign(), labels=True)
        figs = jo._saved_figs(r)
        assert _x_lp(figs) == [50]
        assert [c["n_dataset"] for c in _lpoly_cfgs(figs)] == [74]
        doc = jo._served(spec, _foreign(), labels=True)
        assert _x_lp(jo._served_figs(doc)) == [50]

    def test_a_served_move_keeps_n_obs(self):
        spec = _lpoly_spec(22, {"filter": "foreign, type(dropdown)"})
        doc = jo._served(spec, tp._DF, labels=True)
        [w] = [w for w in tp._widgets_of(doc) if type(w).__name__ == "Select"]
        want = [v for v, lab in w.options if lab == "Foreign"][0]
        tp._fire(w, want)
        assert _x_lp(jo._served_figs(doc)) == [22]
