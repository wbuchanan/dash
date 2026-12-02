"""test_csp.py -- every dashboard page carries its Content-Security-Policy.

ROADMAP.md WP-20: TR-20.1 (emit the CSP in server mode), TR-20.2 (strengthen
the policy itself) and AC-20.1 ("A served document carries the CSP").

Before this, the only policy was ``script-src 'unsafe-inline'
'unsafe-eval'`` in a <meta>, written into the two standalone pages alone.
With no ``default-src``, everything it did not name -- styles, images,
fonts, connections, plugins, <base>, form targets -- was unrestricted, and
on the layout(bs) page the <meta> sat after the inlined BokehJS, which a
<meta> policy does not govern.  A served dashboard carried no policy and no
security header at all.

The policies are now module constants in dash_render.py:

* ``_DASH_CSP_STANDALONE`` -- the saved page: everything is inline and
  nothing may load from anywhere;
* ``_DASH_CSP_SERVED`` -- the served page, which also loads BokehJS from its
  own server's /static and opens a websocket back to it (``'self'``);
* ``_DASH_SECURITY_HEADERS`` -- what the ``python app.py`` launcher adds to
  every response: the served policy plus ``frame-ancestors 'none'`` (which
  the CSP specification ignores in a <meta>), nosniff, DENY and no-referrer.

The served <meta> is written by a Bokeh document template that extends
Bokeh's own page (``bokeh.core.templates.FILE``), so it holds under both
``python app.py`` and ``bokeh serve app.py``.  Only the launcher can add
headers: ``bokeh serve`` gives an app script no hook into its responses.

WP-30 P1.29 took 'unsafe-inline' out of every script-src a page carries:
the saved page names each script Bokeh wrote by its SHA-256 hash
(``_dash_saved_head``) and dash refuses to write a page holding any other
inline script (``_dash_seal_saved_page``); the served page's <meta> names a
nonce made for that page, which every script of the page carries
(``_dash_served_template(nonce)``).  The launcher's header keeps its
policy, which cannot know the nonce (A99).

These tests pin the policy text, where it sits in each page, that the
served app carries the same constants, and that each real server sends
what it should.  Whether a browser runs a dashboard under these policies,
and refuses an injected script, is ``test_csp_browser.py``'s: it drives
both modes in headless Chrome.  The live-server classes here start
subprocesses and are marked ``serve`` (deselect with ``-m 'not serve'``);
no browser is opened here.
"""
import ast
import asyncio
import html
import inspect
import json
import mimetypes
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import threading
import types
import urllib.error
import urllib.request

import pytest
from bokeh.document import Document
from bokeh.io import curdoc
from bokeh.io.doc import patch_curdoc

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
from conftest import exec_app, make_data_json, make_spec  # noqa: E402
from server_serves_helpers import _Launched, _Served, _build_app, _free_port


# ---------------------------------------------------------------------------
# What each page must carry -- exactly these directives, exactly these sources
# ---------------------------------------------------------------------------

# Flipped (WP-30 P1.29): script-src lost 'unsafe-inline'; each page inserts
# the hashes of its own scripts (_dash_csp_standalone).
STANDALONE_TEXT = (
    "default-src 'none'; script-src 'unsafe-eval'; "
    "style-src 'unsafe-inline'; img-src data: blob:; font-src data:; "
    "connect-src 'none'; object-src 'none'; base-uri 'none'; "
    "form-action 'none'")

SERVED_TEXT = (
    "default-src 'none'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
    "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
    "font-src 'self' data:; connect-src 'self'; object-src 'none'; "
    "base-uri 'none'; form-action 'none'")

from csp_helpers import (  # noqa: E402,F401
    HEADER, OTHER_HEADERS, SERVED, STANDALONE, _HASH_RE, _JS_TYPES,
    _KEYWORDS, _META_RE, _NONCE_RE, _SCHEMES, _assert_headers,
    _assert_no_other_origin, _assert_policy, _assert_saved_policy,
    _directives, _executable_inline_hashes, _file_context, _frame,
    _page_for, _saved_spec_files, _script_elements, _standalone_page,
    _the_meta_policy)


#: The served page's own <meta> base (WP-30 P1.29): script-src names only
#: the page's nonce, inserted per page, and 'unsafe-eval'.
SERVED_META_TEXT = (
    "default-src 'none'; script-src 'unsafe-eval'; "
    "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
    "font-src 'self' data:; connect-src 'self'; object-src 'none'; "
    "base-uri 'none'; form-action 'none'")

SERVED_META = dict(SERVED, **{"script-src": {"'unsafe-eval'"}})


# ---------------------------------------------------------------------------
# Reading a policy
# ---------------------------------------------------------------------------


def _assert_first(page, what):
    """The policy comes before every script, stylesheet and style element.

    A <meta> policy governs only what the page parses after it (CSP3 3.3),
    so a <script> ahead of it runs unchecked.
    """
    low = page.lower()
    at = low.find('http-equiv="content-security-policy"')
    assert at >= 0, f"{what}: no CSP <meta>"
    for tag in ("<script", "<style", "<link"):
        first = low.find(tag)
        if first >= 0:
            assert at < first, (
                f"{what}: the policy follows the first {tag} (at {at} vs "
                f"{first}); a <meta> policy does not govern what precedes it")


def _script_srcs(page):
    return re.findall(r'<script[^>]*\bsrc="([^"]*)"', page)


# ---------------------------------------------------------------------------
# A page's own scripts, read the way a browser's parser reads them (WP-30
# P1.29) -- html.parser, not the renderer's scan, so the two are checked
# against each other
# ---------------------------------------------------------------------------


def _the_page_nonce(page):
    """The one nonce the page's policy names."""
    srcs = _directives(_the_meta_policy(page)).get("script-src", [])
    found = [s for s in srcs if s.startswith("'nonce-")]
    assert len(found) == 1, (
        f"the page's script-src names {len(found)} nonces, not one: {srcs}")
    return found[0][len("'nonce-"):-1]


def _assert_scripts_carry(page, nonce):
    """Every script element of ``page`` carries ``nonce``."""
    elements = _script_elements(page)
    assert elements, "the page has no script"
    for attrs, body in elements:
        assert attrs.get("nonce") == nonce, (
            f"a script without the page's nonce: {attrs} {body[:80]!r}")


def _assert_served_policy(page):
    """The served page's <meta> policy: SERVED_META, with script-src naming
    the page's one nonce and 'unsafe-eval', and every script of the page
    carrying that nonce (WP-30 P1.29)."""
    nonce = _the_page_nonce(page)
    _assert_policy(_the_meta_policy(page), dict(
        SERVED_META, **{"script-src": {"'unsafe-eval'",
                                       "'nonce-%s'" % nonce}}))
    _assert_scripts_carry(page, nonce)


# ---------------------------------------------------------------------------
# Pages and apps
# ---------------------------------------------------------------------------


#: The saved page families whose scripts the policy must name (WP-30
#: P1.29): the default and layout(bs) pages; tabs with the CSV button and a
#: range filter; the filter sidebar; a TeX axis title, which inlines
#: MathJax; a by() graph; and the stale-cue page (an lfit beside the
#: scatter, with a title and subtitle).
_FAMILIES = {
    "auto": dict(layout="auto"),
    "bs": dict(layout="bs"),
    "csv_tabs_range": dict(layout="auto", tabs="Main: g1", csv=True,
                           range_filter=True),
    "filterposition_left": dict(layout="auto", filter_position="left"),
    "tex_title": dict(layout="auto", xtitle="$$\\beta$$"),
    "by": dict(layout="auto", by="foreign", colorvar="foreign"),
    "stale_cue": dict(layout="auto", title="T", subtitle="S", plots=[
        {"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}},
        {"type": "lfit", "yvar": "mpg", "xvar": "weight", "options": {}}]),
}


@pytest.fixture(scope="module")
def family_pages():
    """Each family's saved page, rendered once, when first asked for."""
    class _Pages(dict):
        def __missing__(self, name):
            kw = dict(_FAMILIES[name])
            self[name] = _standalone_page(kw.pop("layout"), **kw)
            return self[name]
    return _Pages()


@pytest.fixture(scope="module")
def pages():
    """The default (layout auto) page and the layout(bs) page."""
    return {"auto": _standalone_page("auto"), "bs": _standalone_page("bs")}


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    """A generated server app: its path, its source, and its namespace.

    The whole file is executed, launcher function included, under a name
    that is not ``__main__`` -- so the launcher block does not run -- and
    with ``curdoc()`` patched, so the module-level ``make_document(curdoc())``
    fills a throwaway document rather than this process's.
    """
    d = str(tmp_path_factory.mktemp("csp_app"))
    path = _build_app(d, title="CSP Dashboard",
                      filters=[{"varname": "foreign", "type": "dropdown",
                                "exclude": [], "label": ""}])
    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    ns = {"__name__": "dash_csp_app_under_test"}
    # Named: patch_curdoc holds the document by weak reference only.
    throwaway = Document()
    with patch_curdoc(throwaway):
        exec_app(src, path, ns)
    # WP-29 P0.12a: a key installed, as dash serve's is, so building a
    # Server here makes and announces none.
    ns["_DASH_SERVE_TOKEN"] = "dashTestKey_0123456789abcdefghijklmnopqrstuvwxyz"
    return types.SimpleNamespace(path=path, src=src, ns=ns)


def _in_own_loop(fn):
    """Run ``fn()`` on a thread with its own asyncio event loop, which
    Tornado's IOLoop wraps, so building a Server never touches this
    thread's loop.  Returns ``fn``'s value or raises its exception."""
    box = {}

    def run():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            box["value"] = fn()
        except BaseException as exc:          # re-raised on the caller
            box["error"] = exc
        finally:
            asyncio.set_event_loop(None)
            loop.close()

    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(60)
    assert not t.is_alive(), "building the server did not return"
    if "error" in box:
        raise box["error"]
    return box.get("value")


def _fetch(srv, path):
    """``(status, headers, body)`` for ``path``, an HTTP error's included."""
    try:
        with urllib.request.urlopen(srv.url(path), timeout=20) as r:
            return r.status, r.headers, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode("utf-8", "replace")


# ---------------------------------------------------------------------------
# The constants
# ---------------------------------------------------------------------------

class TestThePolicyConstants:
    """One module constant per policy, so the policy can be adjusted in one
    place and every page that carries it follows."""

    def test_the_standalone_policy_is_exactly_the_verified_one(self):
        assert dr._DASH_CSP_STANDALONE == STANDALONE_TEXT
        _assert_policy(dr._DASH_CSP_STANDALONE, STANDALONE)

    def test_the_served_policy_is_exactly_the_verified_one(self):
        assert dr._DASH_CSP_SERVED == SERVED_TEXT
        _assert_policy(dr._DASH_CSP_SERVED, SERVED)

    def test_the_headers_are_exactly_four(self):
        headers = dict(dr._DASH_SECURITY_HEADERS)
        assert len(headers) == len(dr._DASH_SECURITY_HEADERS) == 4
        assert headers["Content-Security-Policy"] == (
            SERVED_TEXT + "; frame-ancestors 'none'")
        _assert_policy(headers["Content-Security-Policy"], HEADER)
        assert {k: v for k, v in headers.items()
                if k != "Content-Security-Policy"} == OTHER_HEADERS

    @pytest.mark.parametrize("name", ["_DASH_CSP_STANDALONE",
                                      "_DASH_CSP_SERVED",
                                      "_DASH_CSP_SERVED_META",
                                      "_DASH_CSP_NO_SCRIPTS"])
    def test_no_meta_policy_carries_frame_ancestors(self, name):
        """The CSP specification ignores frame-ancestors in a <meta>; a
        page that carried it would claim a protection it does not have."""
        assert "frame-ancestors" not in _directives(getattr(dr, name))


    def test_the_headers_cannot_be_changed_in_place(self):
        """A tuple of pairs: a caller that mutates what it was handed must
        not change what every later response carries."""
        assert isinstance(dr._DASH_SECURITY_HEADERS, tuple)
        assert all(isinstance(p, tuple) and len(p) == 2
                   for p in dr._DASH_SECURITY_HEADERS)

    def test_the_standalone_meta_is_built_from_the_constant(self):
        """Flipped (WP-30 P1.29): the saved page's head is built per page
        from the page's script hashes, no longer a constant."""
        h = _b64sha("x")
        assert dr._dash_saved_head([]).startswith(
            dr._dash_csp_meta(dr._DASH_CSP_STANDALONE))
        assert dr._dash_saved_head([h]).startswith(
            dr._dash_csp_meta(dr._dash_csp_standalone([h])))
        assert "'sha256-%s'" % h in dr._dash_saved_head([h])

    def test_the_viewport_tag_is_kept(self):
        """Flipped (WP-30 P1.29): read from _dash_saved_head."""
        assert ('<meta name="viewport" '
                'content="width=device-width, initial-scale=1">'
                in dr._dash_saved_head([]))


class TestTheMetaWriter:
    """``_dash_csp_meta`` writes the one <meta> both modes carry."""

    def test_it_writes_the_element(self):
        assert dr._dash_csp_meta("default-src 'none'") == (
            '<meta http-equiv="Content-Security-Policy" '
            "content=\"default-src 'none'\">")


    @pytest.mark.parametrize("bad", [
        'script-src "x"',                  # closes the attribute
        "script-src <x>",                  # markup
        "script-src &quot;",               # an entity
        "script-src {{ x }}",              # a Jinja expression (served)
        "script-src {% x %}",              # a Jinja statement (served)
        "script-src 'self'\nX: y",         # a line break
        "script-src ‘self’",     # not ASCII
        "script-src 'self', 'none'",       # a comma separates policies
        "",
        "   ",
    ])
    def test_it_refuses_text_that_could_leave_the_attribute(self, bad):
        with pytest.raises(ValueError):
            dr._dash_csp_meta(bad)

    def test_it_refuses_a_non_string(self):
        with pytest.raises(TypeError):
            dr._dash_csp_meta(None)


# ---------------------------------------------------------------------------
# The saved page's script hashes (WP-30 P1.29)
# ---------------------------------------------------------------------------

def _b64sha(text):
    import base64
    import hashlib
    return base64.b64encode(
        hashlib.sha256(text.encode("utf-8")).digest()).decode("ascii")


class TestTheScriptHashes:
    """``_dash_script_hashes`` names each inline script a browser would run
    by the base64 SHA-256 of its text -- the form a policy's
    ``'sha256-...'`` source takes."""

    def test_only_executable_inline_scripts_are_hashed(self):
        page = ('<html><head><script>a();</script>'
                '<script type="application/json" id="d">{"x": 1}</script>'
                '<script src="x.js"></script>'
                '<script type="text/javascript">b();</script>'
                '</head><body><script>a();</script></body></html>')
        got = dr._dash_script_hashes(page)
        assert got == sorted({_b64sha("a();"), _b64sha("b();")})
        assert set(got) == _executable_inline_hashes(page)
        assert dr._dash_script_hashes("<p>no script</p>") == []

    def test_forms_and_line_endings(self):
        lf = dr._dash_script_hashes("<script>a();\nb();\n</script>")
        assert dr._dash_script_hashes("<script>a();\r\nb();\r\n</script>") \
            == lf == dr._dash_script_hashes("<script>a();\rb();\r</script>")
        assert lf == [_b64sha("a();\nb();\n")]
        # Upper case, a module, a JavaScript MIME type with spaces and case.
        assert dr._dash_script_hashes("<SCRIPT>c()</SCRIPT>") == \
            [_b64sha("c()")]
        assert dr._dash_script_hashes(
            "<script type='module'>m()</script>") == [_b64sha("m()")]
        assert dr._dash_script_hashes(
            '<script type=" Text/JavaScript ">t()</script>') == \
            [_b64sha("t()")]
        # Not run inline: a src= script, JSON, any other type.
        assert dr._dash_script_hashes(
            '<script src="a.js">ignored()</script>'
            '<script type="application/json">{}</script>'
            '<script type="text/template">x</script>') == []
        # An unclosed script runs to the end of the text.
        assert dr._dash_script_hashes("<p></p><script>u()") == \
            [_b64sha("u()")]
        # A tag name that only begins with "script" is not a script.
        assert dr._dash_script_hashes("<scripts>x</scripts>") == []
        with pytest.raises(TypeError):
            dr._dash_script_hashes(None)


class TestTheStandalonePolicy:

    def test_hashes_are_inserted_sorted_and_once(self):
        h1, h2 = _b64sha("one"), _b64sha("two")
        lo, hi = sorted((h1, h2))
        policy = dr._dash_csp_standalone([hi, lo, hi])
        assert _directives(policy)["script-src"] == [
            "'sha256-%s'" % lo, "'sha256-%s'" % hi, "'unsafe-eval'"]
        _assert_policy(policy, dict(STANDALONE, **{"script-src": {
            "'sha256-%s'" % lo, "'sha256-%s'" % hi, "'unsafe-eval'"}}))
        assert dr._dash_csp_standalone([]) == dr._DASH_CSP_STANDALONE
        assert _the_meta_policy(dr._dash_csp_meta(policy)) == policy
        for bad in (["x"], [h1 + "x"], ["'%s'" % h1], [h1[:-1] + "!"]):
            with pytest.raises(ValueError):
                dr._dash_csp_standalone(bad)


# ---------------------------------------------------------------------------
# The standalone pages
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("layout", ["auto", "bs"])
class TestTheStandalonePages:

    def test_the_page_carries_exactly_the_policy(self, pages, layout):
        """Flipped (WP-30 P1.29): script-src is 'unsafe-eval' and the
        hashes of exactly the page's own scripts."""
        _assert_saved_policy(pages[layout])

    def test_no_directive_admits_another_origin(self, pages, layout):
        """Flipped (WP-30 P1.29): the page's hash sources are admitted."""
        _assert_no_other_origin(_the_meta_policy(pages[layout]))

    def test_the_policy_precedes_every_script_and_style(self, pages, layout):
        """Both pages inline BokehJS in <head>.  On the layout(bs) page the
        <meta> used to follow it, so BokehJS itself ran unchecked."""
        _assert_first(pages[layout], f"layout({layout}) page")

    def test_the_page_is_the_layout_asked_for(self, pages, layout):
        assert ("db-container" in pages[layout]) == (layout == "bs")

    def test_the_viewport_tag_is_still_declared_once(self, pages, layout):
        assert pages[layout].count('name="viewport"') == 1


@pytest.mark.parametrize("family", sorted(_FAMILIES))
class TestTheSavedPageAdmitsOnlyItsOwnScripts:
    """WP-30 P1.29: script-src named 'unsafe-inline', so any inline script
    or event handler that reached a saved page ran (BUGS.md:1337 records
    one).  It now names each script dash wrote by its hash."""

    def test_script_src_has_no_unsafe_inline(self, family_pages, family):
        src = _directives(_the_meta_policy(family_pages[family]))["script-src"]
        assert "'unsafe-inline'" not in src, (
            f"{family}: script-src still admits every inline script: {src}")

    def test_the_hashes_are_exactly_the_pages_scripts(self, family_pages,
                                                       family):
        page = family_pages[family]
        src = _directives(_the_meta_policy(page))["script-src"]
        named = {s[len("'sha256-"):-1] for s in src
                 if s.startswith("'sha256-")}
        assert named, f"{family}: the policy names no script hash: {src}"
        assert named == _executable_inline_hashes(page), (
            f"{family}: the hashes the policy names are not the page's "
            f"scripts")

    def test_eval_and_inline_styles_are_kept(self, family_pages, family):
        """BokehJS compiles CustomJS and formatters with ``new Function``
        and writes its styles as it draws (measured: 884 style
        violations without 'unsafe-inline')."""
        d = _directives(_the_meta_policy(family_pages[family]))
        assert "'unsafe-eval'" in d["script-src"]
        assert set(d["style-src"]) == {"'unsafe-inline'"}


_EVIL = "<script>window.__dash_evil = 1;</script>"


@pytest.mark.parametrize("where", ["bs_header", "auto_scheme_css"])
class TestAHostileFragmentIsNotAdmitted:
    """The hashes are taken over Bokeh's own output before dash splices its
    HTML in, and the finished page is checked against them: a script an
    escaping fault let into dash's own HTML is refused, never blessed."""

    def test_render_refuses_and_writes_nothing(self, monkeypatch, tmp_path,
                                               where):
        if where == "bs_header":
            monkeypatch.setattr(dr, "_dash_header_fragments",
                                lambda t, s: (_EVIL, ""))
            layout = "bs"
        else:
            own = dr.SchemeParser.css_style_element
            monkeypatch.setattr(dr.SchemeParser, "css_style_element",
                                lambda self: own(self) + _EVIL)
            layout = "auto"
        sp, dp = _saved_spec_files(layout, title="T")
        out = tmp_path / "page.html"
        err = None
        try:
            dr.main(sp, dp, str(out))
        except Exception as exc:          # the error is the point
            err = exc
        finally:
            curdoc().clear()
        assert err is not None, (
            "the page was written with the script (%s)"
            % ("on disk" if out.exists() else "not on disk"))
        assert type(err).__name__ == "DashScriptPolicyError", repr(err)
        assert isinstance(err, dr.DashScriptPolicyError)
        assert "nothing was written" in str(err)
        assert not out.exists()

    def test_the_seal_refuses_an_unhashed_script(self, where):
        # Fixture updated (WP-30 P1.30): a saved page's head holds its one
        # policy, which the seal now also requires.
        page = ("<html><head><meta http-equiv=\"Content-Security-Policy\" "
                "content=\"x\"><script>a();</script></head><body>"
                + ("<p>x</p>" if where == "bs_header" else "")
                + "</body></html>")
        hashes = dr._dash_script_hashes(page)
        assert dr._dash_seal_saved_page(page, hashes) == page
        bad = page.replace("</body>", _EVIL + "</body>")
        with pytest.raises(dr.DashScriptPolicyError,
                           match=r"1 inline script\(s\)"):
            dr._dash_seal_saved_page(bad, hashes)
        # A JSON block and a src= script run nothing inline.
        ok = page.replace("</body>", '<script type="application/json">{}'
                          '</script><script src="x.js"></script></body>')
        assert dr._dash_seal_saved_page(ok, hashes) == ok
        assert issubclass(dr.DashScriptPolicyError, RuntimeError)


class TestTheEmptyAndRedirectPages:
    """Neither page holds a script, so ``default-src 'none'`` costs them
    nothing (WP-30 P1.29.8)."""

    def test_the_empty_page_runs_nothing(self):
        spec = make_spec([{"type": "scatter", "yvar": "mpg",
                           "xvar": "weight", "options": {}}])
        spec["graphs"], spec["build_options"]["registry"] = [], ""
        spec["build_options"]["layout"] = "bs"
        d = tempfile.mkdtemp(prefix="dash_csp_empty_")
        sp, dp = os.path.join(d, "spec.json"), os.path.join(d, "data.json")
        with open(sp, "w") as fh:
            json.dump(spec, fh)
        with open(dp, "w") as fh:
            json.dump(make_data_json(_frame()), fh)
        try:
            page = dr.DashRenderer(sp, dp).render()
        finally:
            curdoc().clear()
        assert "No dashboard content." in page
        _assert_policy(_the_meta_policy(page), {"default-src": {"'none'"}})
        head = page[page.index("<head>") + len("<head>"):]
        assert head.startswith('<meta http-equiv="Content-Security-Policy"')
        assert "style=" not in page


# ---------------------------------------------------------------------------
# The served page: its template
# ---------------------------------------------------------------------------


class TestTheNonce:
    """The served page's one-time nonce (WP-30 P1.29)."""


class TestTheServedTemplate:
    """``_dash_served_template`` extends Bokeh's own page and adds the
    <meta>; it replaces nothing."""


# ---------------------------------------------------------------------------
# The served app, in-process
# ---------------------------------------------------------------------------

class TestTheServedApp:

    pass


class TestTheHeaderTransform:
    """The Tornado output transform the launcher passes to ``Server``."""

    def _transform(self):
        return dr._dash_server_transforms({})[-1]


class TestTheLauncherServer:
    """``_dash_server_app`` builds the Server ``python app.py`` runs."""


# ---------------------------------------------------------------------------
# The real servers
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def launched(tmp_path_factory):
    """``python app.py --port N``, the launcher dash serve runs."""
    path = _build_app(str(tmp_path_factory.mktemp("csp_launched")),
                      title="CSP Launcher")
    with _Launched(path) as srv:
        yield srv


@pytest.fixture(scope="module")
def bokeh_served(tmp_path_factory):
    """``bokeh serve app.py``, which has no launcher."""
    path = _build_app(str(tmp_path_factory.mktemp("csp_served")),
                      title="CSP Bokeh Serve")
    with _Served(path) as srv:
        yield srv


# ---------------------------------------------------------------------------
# The help
# ---------------------------------------------------------------------------

class TestTheHelpSaysWhatIsSent:

    def test_the_server_mode_section_names_the_policy_and_headers(self):
        with open(os.path.join(_HERE, "..", "dash.sthlp"),
                  encoding="utf-8") as fh:
            h = fh.read()
        i = h.index("{marker server_mode}")
        sec = re.sub(r"\s+", " ", h[i:h.index("{marker examples}", i)])
        assert "Content-Security-Policy in both modes" in sec
        assert "{cmd:frame-ancestors 'none'}" in sec
        for name, value in OTHER_HEADERS.items():
            assert "{cmd:%s: %s}" % (name, value) in sec, name
        assert "{cmd:bokeh serve app.py} sends none of these headers" in sec

    def test_it_says_what_the_policy_protects(self):
        """WP-30 P1.29: the help said a saved dashboard "may run only the
        scripts and styles written into it", which 'unsafe-inline' did not
        enforce."""
        with open(os.path.join(_HERE, "..", "dash.sthlp"),
                  encoding="utf-8") as fh:
            h = fh.read()
        i = h.index("{marker server_mode}")
        sec = re.sub(r"\s+", " ", h[i:h.index("{marker examples}", i)])
        assert "may run only the scripts and styles written into it" \
            not in sec
        for phrase in ("SHA-256", "nonce", "{cmd:'unsafe-eval'}",
                       "inline styles", "CSP level 1",
                       "{cmd:default-src 'none'}"):
            assert phrase in sec, phrase
