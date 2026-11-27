"""The Bokeh internals dash's protections rely on fail closed (WP-30 P1.30,
A109).

The defect (GAPS2 H4e, K5): dash's Content-Security-Policy, its websocket
origin check and its key check ride on Bokeh internals -- the page
template's ``preamble``, ``js_resources`` and ``inner_body`` blocks, the
saved page's ``<head>``, ``bokeh.server.util.match_host`` and
``check_allowlist``, the AuthProvider hook and the session token's
layout.  Measured at the window's commit: a template without
``preamble`` served a page with no policy and raised nothing; a missing
``match_host`` was a bare AttributeError; a ``check_allowlist`` that stopped
calling ``match_host`` kept Bokeh 3.8's lenient matcher; a renamed hook was
ignored, so Gate A admitted everything; ``bokeh serve`` never hardened the
origin check at all (Q-41.1).

Now each refuses with one message naming the internal, the bokeh version
and dash_setup: the server does not start, a served session is refused or
the saved page is not written.  ``_DASH_BOKEH_INTERNALS`` lists them.
"""
import ast
import json
import os
import subprocess
import sys
import tempfile
import warnings

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.join(_HERE, "..")
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HERE)

import bokeh  # noqa: E402
import bokeh.core.templates  # noqa: E402
import bokeh.embed  # noqa: E402,F401
import bokeh.models  # noqa: E402,F401
import bokeh.plotting  # noqa: E402,F401
import bokeh.resources  # noqa: E402,F401
import bokeh.server.server  # noqa: E402,F401
import bokeh.server.util as bk_util  # noqa: E402
import bokeh.util.token as bk_token  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from bokeh.io import curdoc  # noqa: E402
from bokeh.server.auth_provider import AuthProvider  # noqa: E402
from markupsafe import Markup  # noqa: E402

import dash_render as dr  # noqa: E402
from conftest import load_app, make_data_json, make_spec  # noqa: E402

PROBE = ("localhost.dash-origin-check.invalid:1", ["localhost:1"])
KEY = "dashTestKey_0123456789abcdefghijklmnopqrstuvwxyz"


def _read(rel):
    with open(os.path.join(_ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def _files(labels=None):
    df = pd.DataFrame({"mpg": np.linspace(12.0, 41.0, 12),
                       "weight": np.linspace(1760.0, 4840.0, 12)})
    spec = make_spec([{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}])
    d = tempfile.mkdtemp(prefix="dash_bki_")
    sp, dp = os.path.join(d, "spec.json"), os.path.join(d, "data.json")
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    with open(dp, "w") as fh:
        json.dump(make_data_json(df, variable_labels=labels), fh)
    return d, sp, dp, spec


@pytest.fixture(scope="module")
def app():
    d, sp, dp, _s = _files()
    op = os.path.join(d, "app.py")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(sp, dp).build(op)
    return op


#: A Bokeh page template lacking one of the blocks dash overrides.
_WITHOUT = {
    "preamble": "<html><head>{% block js_resources %}{% endblock %}</head>"
                "<body>{% block inner_body %}{% endblock %}</body></html>",
    "inner_body": "<html><head>{% block preamble %}{% endblock %}"
                  "{% block js_resources %}{% endblock %}</head>"
                  "<body></body></html>",
}


def _without(block):
    return bokeh.core.templates.FILE.environment.from_string(_WITHOUT[block])


def _boot(tmp_path, app_path, patch):
    p = tmp_path / "boot.py"
    p.write_text(
        "import os, runpy, sys\n"
        "import bokeh, bokeh.embed, bokeh.resources, bokeh.plotting\n"
        "import bokeh.models, bokeh.server.server, bokeh.core.templates\n"
        "from bokeh.server.auth_provider import AuthProvider\n"
        + patch + "\n"
        "app = %r\n"
        "sys.argv = [app] + sys.argv[1:]\n"
        "sys.path[0] = os.path.dirname(app)\n"
        "runpy.run_path(app, run_name='__main__')\n" % app_path)
    return str(p)


class TestTheTemplateFailsClosed:

    pass


class TestTheSavedHeadFailsClosed:

    def test_a_page_without_its_policy_is_not_written(self, monkeypatch,
                                                      tmp_path):
        real = bokeh.embed.file_html
        edits = {
            "HEAD": lambda page: page.replace("<head>", "<HEAD>", 1),
            "two policies": lambda page: page.replace(
                "<head>", '<head><meta http-equiv="Content-Security-Policy"'
                ' content="x">', 1)}
        # layout(bs) writes its own <head>, so only Bokeh's head content
        # (a second policy) reaches it.
        for layout, name in (("auto", "HEAD"), ("auto", "two policies"),
                             ("bs", "two policies")):
            edit = edits[name]
            if True:
                monkeypatch.setattr(dr, "file_html",
                                    lambda *a, _e=edit, **k: _e(real(*a, **k)))
                d, sp, dp, spec = _files()
                spec["build_options"]["layout"] = layout
                with open(sp, "w") as fh:
                    json.dump(spec, fh)
                out = tmp_path / ("%s_%s.html" % (layout, name[:3]))
                try:
                    with pytest.raises(dr.DashScriptPolicyError) as err:
                        with warnings.catch_warnings():
                            warnings.simplefilter("ignore")
                            dr.main(sp, dp, str(out))
                finally:
                    curdoc().clear()
                assert "Content-Security-Policy" in str(err.value), name
                assert not out.exists(), (layout, name)

    def test_user_text_is_not_counted(self, tmp_path):
        """Guard: a label spelling a policy element is the body's data."""
        _d, sp, dp, _s = _files(labels={
            "mpg": '<meta http-equiv="Content-Security-Policy" content="x">'})
        out = tmp_path / "page.html"
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dr.main(sp, dp, str(out))
        finally:
            curdoc().clear()
        assert out.exists()


class TestTheOriginCheckFailsClosed:

    pass


class TestTheKeyCheckFailsClosed:

    pass


class TestTheInternalsList:

    def test_every_entry_names_a_guard_and_a_test(self):
        entries = dr._DASH_BOKEH_INTERNALS
        assert ast.literal_eval(repr(entries)) == entries
        assert all(isinstance(e, tuple) and len(e) == 3 and
                   all(isinstance(x, str) and x for x in e)
                   for e in entries), entries
        trees = {}
        for _what, guard, test in entries:
            for g in guard.split(","):
                g = g.split("(")[0].strip()
                if g != "browser test":
                    assert callable(getattr(dr, g, None)), g
            path, *names = test.split("::")
            assert os.path.isfile(os.path.join(_ROOT, path)), test
            # A test of the served application may have moved to the
            # file's _served.py twin (split 27nov2026); the entry names
            # the file it was written in.
            twin = path[:-3] + "_served.py"
            found = False
            for where in (path, twin):
                if not os.path.isfile(os.path.join(_ROOT, where)):
                    continue
                if where not in trees:
                    trees[where] = ast.parse(_read(where))
                scope = trees[where].body
                for n in names:
                    hit = [x for x in scope if getattr(x, "name", None) == n]
                    if not hit:
                        break
                    scope = hit[0].body
                else:
                    found = True
                    break
            assert found, test


class TestTheDocuments:

    def test_help_and_changelog_name_what_fails_closed(self):
        help_ = " ".join(_read("dash.sthlp").split())
        assert "page template's blocks" in help_
        assert "refuses to start" in help_
        log = _read("CHANGELOG.md")
        req = log[log.index("### Requirements"):]
        req = req[:req.index("\n### ")]
        sec = log[log.index("### Security"):]
        sec = sec[:sec.index("\n### ")]
        assert "bokeh>=3.8,<3.10" in req and "(WP-30, P1.30)" in req
        assert "refuses to start" in sec and "(WP-30, P1.30)" in sec
