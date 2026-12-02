"""Helpers of ``test/test_csp.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_csp`` takes
them back by name."""
import html
import json
import os
import re
import sys
import tempfile
import numpy as np
import pandas as pd
from bokeh.io import curdoc
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from conftest import make_data_json, make_spec  # noqa: E402
STANDALONE = {
    "default-src": {"'none'"},
    "script-src": {"'unsafe-eval'"},
    "style-src": {"'unsafe-inline'"},
    "img-src": {"data:", "blob:"},
    "font-src": {"data:"},
    "connect-src": {"'none'"},
    "object-src": {"'none'"},
    "base-uri": {"'none'"},
    "form-action": {"'none'"},
}
SERVED = {
    "default-src": {"'none'"},
    "script-src": {"'self'", "'unsafe-inline'", "'unsafe-eval'"},
    "style-src": {"'self'", "'unsafe-inline'"},
    "img-src": {"'self'", "data:", "blob:"},
    "font-src": {"'self'", "data:"},
    "connect-src": {"'self'"},
    "object-src": {"'none'"},
    "base-uri": {"'none'"},
    "form-action": {"'none'"},
}
#: The header policy: the served one, and frame-ancestors, which only a
#: header can carry.
HEADER = dict(SERVED, **{"frame-ancestors": {"'none'"}})
#: The three headers besides the policy, by exact value.
OTHER_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}
#: Every source any dash policy may name.  Anything else -- a host, a
#: wildcard, http:, https: -- would admit another origin.
_KEYWORDS = {"'none'", "'self'", "'unsafe-inline'", "'unsafe-eval'"}
_SCHEMES = {"data:", "blob:"}
_META_RE = re.compile(
    r'<meta\s+http-equiv="Content-Security-Policy"\s+content="([^"]*)"\s*/?>')


def _directives(policy):
    """``{directive: [sources]}`` for a serialized policy.

    CSP3 2.2.1: split on ``;``, drop empty parts, the first token names the
    directive (case-insensitively) and the rest are its sources.  A
    repeated directive fails here: a browser ignores the repeat, so the
    text would claim more than it enforces.
    """
    out = {}
    for part in policy.split(";"):
        tokens = part.split()
        if not tokens:
            continue
        name = tokens[0].lower()
        assert name not in out, f"{name!r} appears twice in {policy!r}"
        out[name] = tokens[1:]
    return out


def _assert_policy(policy, expected):
    """Exactly ``expected``'s directives, each with exactly its sources."""
    got = _directives(policy)
    assert set(got) == set(expected), (
        f"directives {sorted(got)} != {sorted(expected)} in {policy!r}")
    for name, sources in got.items():
        assert len(set(sources)) == len(sources), (
            f"{name} repeats a source: {sources}")
        assert set(sources) == expected[name], (
            f"{name}: {sorted(sources)} != {sorted(expected[name])}")


def _assert_no_other_origin(policy):
    """No directive admits a wildcard, http:, https: or any host.

    Flipped (WP-30 P1.29): a script hash or a nonce, in exactly their
    forms, names no origin and is admitted too."""
    for name, sources in _directives(policy).items():
        for src in sources:
            assert "*" not in src, f"{name} admits a wildcard: {src!r}"
            assert src.lower() not in ("http:", "https:", "ws:", "wss:"), (
                f"{name} admits every {src} origin")
            assert (src in _KEYWORDS or src in _SCHEMES
                    or _HASH_RE.fullmatch(src) or _NONCE_RE.fullmatch(src)), (
                f"{name} admits {src!r}, which names another origin")


def _the_meta_policy(page):
    """The one CSP <meta> in ``page``, as policy text."""
    count = page.lower().count('http-equiv="content-security-policy"')
    found = _META_RE.findall(page)
    assert count == 1 and len(found) == 1, (
        f"{count} CSP <meta> elements ({len(found)} in dash's form); "
        f"exactly one expected")
    return html.unescape(found[0])
#: The type values under which a browser runs an inline script: none or an
#: empty one, a JavaScript MIME type, or ``module`` (HTML, "prepare the
#: script element").
_JS_TYPES = {"", "module", "application/ecmascript", "application/javascript",
             "application/x-ecmascript", "application/x-javascript",
             "text/ecmascript", "text/javascript", "text/javascript1.0",
             "text/javascript1.1", "text/javascript1.2", "text/javascript1.3",
             "text/javascript1.4", "text/javascript1.5", "text/jscript",
             "text/livescript", "text/x-ecmascript", "text/x-javascript"}
_HASH_RE = re.compile(r"'sha256-[A-Za-z0-9+/]{43}='")
_NONCE_RE = re.compile(r"'nonce-[A-Za-z0-9_-]{22,64}'")


def _script_elements(page):
    """``[(attrs, body)]`` for every script element of ``page``, in order,
    as ``html.parser`` reads them (a script's body is raw text up to its
    ``</script``)."""
    from html.parser import HTMLParser

    class _P(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=False)
            self.found, self.cur = [], None

        def handle_starttag(self, tag, attrs):
            if tag == "script":
                self.cur = [dict((k, v or "") for k, v in attrs), ""]
                self.found.append(self.cur)

        def handle_data(self, data):
            if self.cur is not None:
                self.cur[1] += data

        def handle_endtag(self, tag):
            if tag == "script":
                self.cur = None

    p = _P()
    p.feed(page)
    p.close()
    return [(a, b) for a, b in p.found]


def _executable_inline_hashes(page):
    """The base64 SHA-256 of every inline script ``page`` would run, over
    its LF text."""
    import base64
    import hashlib
    out = set()
    for attrs, body in _script_elements(page):
        if "src" in attrs:
            continue
        if attrs.get("type", "").strip().lower() not in _JS_TYPES:
            continue
        body = body.replace("\r\n", "\n").replace("\r", "\n")
        out.add(base64.b64encode(
            hashlib.sha256(body.encode("utf-8")).digest()).decode("ascii"))
    return out


def _assert_saved_policy(page):
    """The saved page's policy: STANDALONE, with script-src naming exactly
    the page's own inline scripts by hash and 'unsafe-eval' (WP-30
    P1.29)."""
    hashes = {"'sha256-%s'" % h for h in _executable_inline_hashes(page)}
    assert hashes, "the page has no inline script"
    _assert_policy(_the_meta_policy(page), dict(
        STANDALONE, **{"script-src": {"'unsafe-eval'"} | hashes}))


def _frame():
    return pd.DataFrame({
        "mpg": np.linspace(12.0, 41.0, 20),
        "weight": np.linspace(1760.0, 4840.0, 20),
        "foreign": np.array([0.0, 1.0] * 10),
    })


def _saved_spec_files(layout, *, plots=None, tabs="", csv=False,
                      filter_position="", range_filter=False, by="",
                      colorvar="", xtitle="", title="", subtitle=""):
    """``(spec path, data path)`` of a saved dashboard -- a scatter, a
    dropdown filter and a KPI card -- under ``layout``; each keyword adds
    what one page family needs (WP-30 P1.29): tabs, the CSV button, a
    range filter, the filter sidebar, a by() graph, colorvar(), a TeX axis
    title (MathJax inlined), or other layers."""
    opts = {"colorvar": colorvar} if colorvar else {}
    filters = [{"varname": "foreign", "type": "dropdown", "exclude": [],
                "label": ""}]
    if range_filter:
        filters.append({"varname": "weight", "type": "range", "exclude": [],
                        "label": ""})
    spec = make_spec(
        plots or [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                   "options": opts}],
        filters=filters,
        kpis=[{"name": "k1", "stat": "mean", "var": "mpg",
               "title": "Avg MPG", "fmt": "%9.2f"}])
    go = spec["graphs"][0]["graph_options"]
    if by:
        go["by"] = by
    if xtitle:
        go["xtitle"] = xtitle
    bo = spec["build_options"]
    bo["layout"] = layout
    bo["registry"] = "k1 g1"
    if tabs:
        bo["tabs"] = tabs
    if csv:
        bo["csv"] = "1"
    if filter_position:
        bo["filter_position"] = filter_position
    bo["title"], bo["subtitle"] = title, subtitle
    d = tempfile.mkdtemp(prefix="dash_csp_")
    sp, dp = os.path.join(d, "spec.json"), os.path.join(d, "data.json")
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    with open(dp, "w") as fh:
        json.dump(make_data_json(_frame()), fh)
    return sp, dp


def _standalone_page(layout, **kw):
    """A saved dashboard as ``DashRenderer.render()`` writes it, under
    ``layout``; ``kw`` as :func:`_saved_spec_files` takes them."""
    sp, dp = _saved_spec_files(layout, **kw)
    try:
        return dr.DashRenderer(sp, dp).render()
    finally:
        curdoc().clear()


def _page_for(doc):
    """The page Bokeh's server writes for ``doc``: the same function, with
    the document's own template and template variables."""
    from bokeh.embed.elements import html_page_for_render_items
    return html_page_for_render_items(
        ('<script type="text/javascript" '
         'src="/static/js/bokeh.min.js"></script>', ""),
        {}, [], doc.title, template=doc.template,
        template_variables=doc.template_variables)


def _assert_headers(headers, where):
    """The four security headers, each exactly once, with dash's values."""
    csp = headers.get_all("Content-Security-Policy") or []
    assert len(csp) == 1, f"{where}: {len(csp)} Content-Security-Policy headers"
    _assert_policy(csp[0], HEADER)
    _assert_no_other_origin(csp[0])
    for name, value in OTHER_HEADERS.items():
        assert (headers.get_all(name) or []) == [value], (
            f"{where}: {name} is {headers.get_all(name)!r}, not [{value!r}]")


def _file_context():
    from bokeh.core.templates import FILE, MACROS
    return dict(title="T", bokeh_js='<script src="/static/js/x.js"></script>',
                bokeh_css="", plot_script="<script>var a = 1;</script>",
                docs=[], base=FILE, macros=MACROS, plot_div="")
