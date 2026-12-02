"""The served application's tests of test_unread_scheme_directives.py.

Split from test_unread_scheme_directives.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_unread_scheme_directives.py.
"""
import pytest  # noqa: F401

import test_unread_scheme_directives as _src
from split_helpers import helpers_of
from test_unread_scheme_directives import (
    W33S,
    _missing,
    _user_scheme,
    ast,
    dr,
    os,
    plot_for,
    tp,
    warnings)
import served_linked_views_helpers as tlv  # noqa: E402


class TestUnreadDirectivesAreRetained(helpers_of(_src.TestUnreadDirectivesAreRetained)):
    def test_the_served_app_carries_them(self, tmp_path, monkeypatch):
        _user_scheme(tmp_path, monkeypatch, "w33s.scheme", W33S)
        spec = tp._spec([plot_for("scatter")], {"scheme": "w33s"})
        sp, dp = tlv._write_inputs(tmp_path, spec)
        app = os.path.join(str(tmp_path), "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(app)
        with open(app, encoding="utf-8") as fh:
            [line] = [ln for ln in fh if ln.startswith("_SCHEME_PROPS = ")]
        props = ast.literal_eval(line.split("=", 1)[1].strip())
        assert _missing(props, W33S) == {}


class TestNoNoteForUnreadDirectives(helpers_of(_src.TestNoNoteForUnreadDirectives)):
    # Parametrized over both formats: written in test_unread_scheme_directives.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_builds_are_silent = _src.TestNoNoteForUnreadDirectives.test_builds_are_silent
