"""The served application's tests of test_title_escaping.py.

Split from test_title_escaping.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_title_escaping.py.
"""
import pytest  # noqa: F401

import test_title_escaping as _src
from split_helpers import helpers_of
from test_title_escaping import (  # noqa: F401
    _MODES, _models, _spec, _subtitle_div, _tab_titles)


class TestTheHarnessIsHonest(helpers_of(_src.TestTheHarnessIsHonest)):
    def test_a_plain_subtitle_reaches_the_div_unchanged(self):
        for mode in _MODES:
            div = _subtitle_div(_models(mode, _spec(subtitle="Plain sub")))
            assert "Plain sub" in div.text, mode

    def test_a_plain_tab_title_reaches_the_panel(self):
        for mode in _MODES:
            titles = _tab_titles(_models(mode, _spec(tabs="One: g1 / Two: g2")))
            assert titles == ["One", "Two"], (mode, titles)


class TestTheSubtitleIsAnHtmlSink(helpers_of(_src.TestTheSubtitleIsAnHtmlSink)):
    # Parametrized over both formats: written in test_title_escaping.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_subtitle_div_disables_math = _src.TestTheSubtitleIsAnHtmlSink.test_the_subtitle_div_disables_math
    test_the_subtitle_is_escaped_once = _src.TestTheSubtitleIsAnHtmlSink.test_the_subtitle_is_escaped_once


class TestTheTabTitleIsATextNode(helpers_of(_src.TestTheTabTitleIsATextNode)):
    # Parametrized over both formats: written in test_title_escaping.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_title_reaches_the_tabpanel_raw = _src.TestTheTabTitleIsATextNode.test_the_title_reaches_the_tabpanel_raw
