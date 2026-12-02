"""The served application's tests of test_added_text.py.

Split from test_added_text.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_added_text.py.
"""
import pytest  # noqa: F401

import test_added_text as _src
from split_helpers import helpers_of
from added_text_helpers import _at, _spec
from test_added_text import dr, jo, sfl, warnings
import mode_parity_helpers as tp  # noqa: E402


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


class TestAgainstTwoway(helpers_of(_src.TestAgainstTwoway)):
    # Parametrized over both formats: written in test_added_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestAgainstTwoway.test_probe


class TestAxes(helpers_of(_src.TestAxes)):
    # Parametrized over both formats: written in test_added_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_dates = _src.TestAxes.test_dates
    test_second_axis = _src.TestAxes.test_second_axis


class TestByPanels(helpers_of(_src.TestByPanels)):
    # Parametrized over both formats: written in test_added_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_panel = _src.TestByPanels.test_every_panel


class TestLongText(helpers_of(_src.TestLongText)):
    # Parametrized over both formats: written in test_added_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_line_that_is_no_string_is_still_refused = _src.TestLongText.test_a_line_that_is_no_string_is_still_refused
    test_drawn_whole = _src.TestLongText.test_drawn_whole


class TestSchemeDefaults(helpers_of(_src.TestSchemeDefaults)):
    # Parametrized over both formats: written in test_added_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_text_option_keys = _src.TestSchemeDefaults.test_text_option_keys


class TestTheHull(helpers_of(_src.TestTheHull)):
    # Parametrized over both formats: written in test_added_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_texts_never_widen_an_axis = _src.TestTheHull.test_texts_never_widen_an_axis


class TestTheLimit(helpers_of(_src.TestTheLimit)):
    # Parametrized over both formats: written in test_added_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_row_and_the_renderer_bound = _src.TestTheLimit.test_the_row_and_the_renderer_bound


class TestTheTextIsDrawn(helpers_of(_src.TestTheTextIsDrawn)):
    # Parametrized over both formats: written in test_added_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_one_point = _src.TestTheTextIsDrawn.test_one_point
