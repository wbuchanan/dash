"""The served application's tests of test_rangept_layers.py.

Split from test_rangept_layers.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_rangept_layers.py.
"""
import pytest  # noqa: F401

from test_rangept_layers import (  # noqa: F401
    _DF, _plot, bg, dr, os, re, warnings)


class TestServedCarries:

    def test_constant_copied(self, tmp_path):
        assert dr._DASH_RANGEPT_TYPES == frozenset({"rpcap", "rpspike"})
        sp, dp = bg._write(tmp_path, bg._spec([_plot("rpcap")]), _DF)
        app = os.path.join(str(tmp_path), "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(app)
        with open(app, encoding="utf-8") as fh:
            src = fh.read()
        assert re.search(r"^_DASH_RANGEPT_TYPES = ", src, re.M)
