"""The served application's tests of test_added_text.py.

Split from test_added_text.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_added_text.py.
"""
import pytest  # noqa: F401

import test_added_text as _src
from split_helpers import helpers_of
from test_added_text import (  # noqa: F401
    _at, _spec, dr, jo, sfl, tp, warnings)


class TestFilterMove(helpers_of(_src.TestFilterMove)):
    def test_labels_survive_served(self):
        spec = _spec(self._REC, bo={"filter": sfl._MOVES[0][1]})
        figs, _ = tp._served_after_move(spec, sfl._MOVES[0][2])
        labs = sorted((a["text"], a["x"], a["y"]) for f in figs
                      for a in f["annotations"] if a["kind"] == "Label"
                      and a["text"] in ("MV", "MW"))
        assert labs == [("MV", 3000, 30), ("MW", 2000, 20)]


class TestTheServedCopy:
    def test_the_app_defines_the_names(self, tmp_path):
        _, sp, dp = jo._write(_spec([_at(30, 3000, ["x"])]), tp._DF)
        ap = tmp_path / "app.py"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(str(ap))
        src = ap.read_text(encoding="utf-8")
        for name in ("def _dash_added_text(", "def _dash_added_text_opts(",
                     "_DASH_ADDED_TEXT_PLACE =", "_DASH_ADDED_TEXT_ORIENT =",
                     "_DASH_ADDED_TEXT_HONOURED ="):
            assert name in src, name
