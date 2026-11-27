"""The served application's tests of test_saving_chars.py.

Split from test_saving_chars.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_saving_chars.py.
"""
import pytest  # noqa: F401

from test_saving_chars import (  # noqa: F401
    _S04_KEYS, _stem, dr, truth)


class TestTheRendererAcceptsWhatTwowayWrites:

    @pytest.mark.parametrize("key", _S04_KEYS)
    def test_the_four_s04_characters_pass_the_python_route(self, truth, key):
        stem = _stem(truth["probes"][key])
        html = "/tmp/x/%s.html" % stem
        py = "%s.py" % stem
        assert dr._validate_output_path(html, "standalone") == html
        assert dr._validate_output_path(py, "server") == py
