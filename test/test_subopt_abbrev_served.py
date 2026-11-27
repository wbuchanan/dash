"""The served application's tests of test_subopt_abbrev.py.

Split from test_subopt_abbrev.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_subopt_abbrev.py.
"""
import pytest  # noqa: F401

import test_subopt_abbrev as _src
from split_helpers import helpers_of


class TestTheMoveKeepsIt(helpers_of(_src.TestTheMoveKeepsIt)):
    def test_served_after_a_move(self):
        # _served imports the generated app outside its warning capture.
        from test_mode_parity import _fire, _served, _widgets_of
        from bokeh.models import Select
        doc, _ = _served(self._spec())

        def models():
            return [m for root in doc.roots for m in root.references()]
        before = self._look(models())
        w = [x for x in _widgets_of(doc) if isinstance(x, Select)][0]
        raw = [v for v, lab in w.options if lab == "Foreign"][0]
        _fire(w, raw)
        self._check(before, self._look(models()))
