"""dash_render_serve.py -- a part of dash's renderer: ServerAppBuilder and the served application (suspended; .archplan/served-revival.md).

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations

#: dash's version, as dash.ado's ``*! Version:`` line states it; the served
#: app's /health reports it (WP-31 H4, D-55c).  test_served_env.py pins the
#: two equal.
_DASH_VERSION = "0.11.0"

# Stata's own date range, measured 24sep2026 with the console binary
# (arch -arm64 stata-mp -b).  Every date format runs from 01jan0100 to
# 31dec9999: %td -679350 to 2936549, %tc -58695840000000 to 253717919999999
# (%tC ends 27 leap seconds later, 253717920026999), %tw -96720 to 418079,
# %tm -22320 to 96479, %tq -7440 to 32159, %th -3720 to 16079 and %ty 100
# to 9999.  Past either end Stata prints the bare number, not a date
# (`display %td 2936550' prints 2936550, `display %td -679351' -679351).
# pandas' nanosecond datetime64 holds only 1677-09-21 to 2262-04-11 --
# %td 1000000, 27nov4697, did not fit, and under pandas 2.3 that one value
# emptied its whole column -- so dash holds dates in MILLISECONDS, which
# hold all of Stata's range and are %tc's own unit.
_STATA_YEAR_MIN = 100
_STATA_YEAR_MAX = 9999
#: WP-32: the served page's status line for a fit drawn from Stata's own
#: points (estopts()/predopts()/estcmd()) that a filter move has left
#: stale: the saved line's look, worded for dash serve, which refits every
#: other layer.  Fixed text (no user text is spliced in).
_DASH_STALE_SERVED_HTML = (
    '<p role="status" aria-live="polite" aria-atomic="true" '
    'style="margin:0;padding:2px 6px;background:#fff4ce;color:#3d2f00;'
    'font-size:12px">Layers marked (unfiltered) were computed by Stata '
    'when the dashboard was registered, and dash serve does not recompute '
    'them after a filter move.</p>')


def _dash_points_stale_models(aggs):
    """The served page's stale-cue models for the fits drawn from Stata's
    own points (WP-32, BUGS.md "Found by the runtime-notes parity entry: a
    fit drawn from Stata's points is stale after a move and the served page
    does not say so"), or None when no layer of *aggs* is one.

    *aggs* is the served app's ``{(graph, layer): agg}`` redraw table; an
    agg whose ``"frozen"`` lists the layer's renderers gets ``"cue"``, its
    figure's hidden caption (:func:`_dash_stale_cue_title`, one per
    figure, at index 0 of ``fig.above`` as on the saved page), and
    ``"status"``, the one hidden status Div, which is returned for the
    filter row.  :func:`_dash_points_stale_follow` shows them."""
    from bokeh.models import Div
    status, cues = None, {}
    for agg in aggs.values():
        if not agg.get("frozen"):
            continue
        fig = agg["fig"]
        if id(fig) not in cues:
            cues[id(fig)] = _dash_stale_cue_title()
            fig.above = [cues[id(fig)]] + list(fig.above)
        if status is None:
            # disable_math: the note is fixed HTML, never maths.
            status = Div(text=_DASH_STALE_SERVED_HTML, visible=False,
                         tags=["dash_stale_status"],
                         sizing_mode="stretch_width", disable_math=True)
        agg["cue"], agg["status"] = cues[id(fig)], status
    return status


def _dash_points_stale_follow(aggs):
    """After a served move, the cue :func:`_dash_points_stale_models` made,
    shown as the saved page shows its own (WP-29 P0.17): each legend key of
    a stale layer (``agg["stale"]``, from the redraw's
    ``_dash_points_stale``) gains ``_DASH_STALE_SUFFIX["fit"]``, its
    figure's caption and the status line show; a layer whose rows are all
    kept again loses them.  Only string labels are touched; never raises
    on an agg without the cue."""
    from bokeh.models import Legend
    cues, status, any_stale = {}, None, False
    for agg in aggs.values():
        rends, cue = agg.get("frozen"), agg.get("cue")
        if not rends or cue is None:
            continue
        stale = bool(agg.get("stale"))
        any_stale = any_stale or stale
        status = agg.get("status") or status
        cues[id(cue)] = (cue, stale or cues.get(id(cue), (cue, False))[1])
        fig, ids = agg["fig"], {id(r) for r in rends}
        for side in (fig.center, fig.above, fig.below, fig.left, fig.right):
            for leg in side:
                if not isinstance(leg, Legend):
                    continue
                for it in leg.items:
                    # WP-43 LT-21: a painted key holds its layer's proxy.
                    if not any(id(getattr(x, "_dash_key_for", x)) in ids
                               for x in it.renderers):
                        continue
                    base = getattr(it, "_dash_stale_base", None)
                    if base is None:
                        lab = it.label
                        base = (lab.get("value") if isinstance(lab, dict)
                                else getattr(lab, "value", None))
                        if not isinstance(base, str):
                            continue  # a field label
                        it._dash_stale_base = base
                    want = base + (_DASH_STALE_SUFFIX["fit"] if stale
                                   else "")
                    lab = it.label
                    now = (lab.get("value") if isinstance(lab, dict)
                           else getattr(lab, "value", None))
                    if now != want:
                        it.label = {"value": want}
    for cue, shown in cues.values():
        cue.visible = shown
    if status is not None:
        status.visible = any_stale


def _dash_reserved_name(name):
    """True for a name dash keeps for what it names itself: one that holds
    two underscores in a row.

    Every name dash makes up holds them -- a by() graph g1's panels are
    ``g1__by__0``, ``g1__by__1``, ..., a KPI's per-panel cards the same, and
    the saved layout(bs) page keys its tab strip ``__tabs__`` and its
    filters ``__fw_0__``, ``__fw_1__`` -- so a registered name that holds
    none cannot be one of them.  dash.ado refuses such a name at
    registration; ``_dash_named_once`` refuses it in a spec that did not
    come through dash.ado.
    """
    return "__" in str(name)

# The `python app.py` launcher's header policy: the saved page's, plus
# 'self', because the served page loads BokehJS from its own server's
# /static and opens its websocket back to that server.  It stays exactly
# as it was (A99): a header cannot know each page's nonce, so it keeps
# 'unsafe-inline', and the page's own <meta> policy (_DASH_CSP_SERVED_META
# with the page's nonce) is what refuses an injected script -- a browser
# enforces both.  Checked in Chromium on a Bokeh 3.9 server under this
# policy: no violation, the websocket opened under connect-src 'self', a
# server callback round-tripped and a CustomJS callback ran.
_DASH_CSP_SERVED = (
    "default-src 'none'; "
    "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "font-src 'self' data:; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "form-action 'none'"
)

# The served page's own <meta> policy, the base _dash_csp_served inserts the
# page's nonce into (WP-30 P1.29).  script-src is the nonce and
# 'unsafe-eval' only, not 'self': a script from the server itself runs only
# with the nonce (A102).  Measured in Chrome on 03oct2026 and by
# test_csp_browser.py, under python app.py and bokeh serve, bokeh 3.8 and
# 3.9: no violation of the page's own, a Select move round-trips, and an
# injected inline script, handler or same-origin script is refused.
_DASH_CSP_SERVED_META = (
    "default-src 'none'; "
    "script-src 'unsafe-eval'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "font-src 'self' data:; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "form-action 'none'"
)

# What the `python app.py` launcher adds to every response.  frame-ancestors
# is here and in no <meta>: the CSP specification ignores it in a <meta>.
# A tuple of pairs, so that nothing can change it in place.
_DASH_SECURITY_HEADERS = (
    ("Content-Security-Policy", _DASH_CSP_SERVED + "; frame-ancestors 'none'"),
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "DENY"),
    ("Referrer-Policy", "no-referrer"),
)


def _dash_new_nonce() -> str:
    """A served page's nonce: 18 random bytes, URL-safe base64, so 24
    characters and 144 bits (WP-30 P1.29).

    Threat: an injected inline script on the served page.  A script runs
    there only if it carries the nonce its page's policy names, so the
    nonce must be one an attacker cannot guess and is never reused:
    ``make_document`` asks for a fresh one for every document, which is one
    per session and so one per page.
    """
    import secrets
    return secrets.token_urlsafe(18)


def _dash_csp_served(nonce: str) -> str:
    """The served page's <meta> policy: ``_DASH_CSP_SERVED_META`` with
    ``'nonce-<nonce>'`` first in script-src (WP-30 P1.29).

    Threat: an injected inline script or handler, or an injected script
    from the server itself: script-src names the nonce and 'unsafe-eval'
    only (A102).  The nonce is held to ``[A-Za-z0-9_-]{22,64}`` -- what
    :func:`_dash_new_nonce` makes -- because it is spliced into the
    policy, an attribute and a template's source.

    Raises:
        TypeError: if ``nonce`` is not a string.
        ValueError: if it is of any other form.
    """
    if not isinstance(nonce, str):
        raise TypeError("dash: a nonce must be a string, not %s"
                        % (type(nonce).__name__,))
    if not re.fullmatch(r"[A-Za-z0-9_-]{22,64}", nonce):
        raise ValueError("dash: refusing a nonce that is not 22 to 64 "
                         "URL-safe characters")
    if _DASH_CSP_SERVED_META.count("script-src ") != 1:
        raise ValueError("dash: the served page's policy must hold one "
                         "script-src")
    return _DASH_CSP_SERVED_META.replace(
        "script-src ", "script-src 'nonce-%s' " % nonce, 1)


def _dash_nonce_scripts(markup, nonce):
    """``markup`` with ``nonce="<nonce>"`` added to each script element's
    opening tag (WP-30 P1.29).

    Threat: an injected inline script on the served page, which runs only
    if it carries the page's nonce.  Each element opens at ``<script``
    followed by a space, ``>`` or ``/`` (any case); the attribute goes
    directly after that name, and the element's text is then copied
    unchanged through its ``</script``, or to the end.  So a script's body
    is never edited, even where it holds the text of a tag -- an INLINE
    bundle does (``bokeh-tables.min.js`` twice, measured) -- and text
    outside the elements is unchanged.  The only user text in the blocks
    this is applied to is escaped by Bokeh (the document JSON), so it
    cannot spell an element.  The nonce is checked as
    :func:`_dash_csp_served` checks it.

    Returns:
        A ``markupsafe.Markup``, so the template does not escape it.
    """
    from markupsafe import Markup
    _dash_csp_served(nonce)
    text = str(markup)
    open_re = re.compile(r"<script(?=[\s>/])", re.I)
    close_re = re.compile(r"</script", re.I)
    attr = ' nonce="%s"' % nonce
    out, pos = [], 0
    while True:
        m = open_re.search(text, pos)
        if m is None:
            out.append(text[pos:])
            break
        close = close_re.search(text, m.end())
        stop = len(text) if close is None else close.end()
        out.append(text[pos:m.end()] + attr + text[m.end():stop])
        pos = stop
    return Markup("".join(out))


def _dash_drop_mathjax(markup):
    """``markup`` without its ``bokeh-mathjax`` script element (WP-31 H3).

    Bokeh's server writes every BokehJS component into a served page
    (``bundle_for_objs_and_resources(None, ...)`` forces them all on),
    MathJax included: 1.79 MB per session that dash never uses, since every
    TeX pair it writes is broken (:func:`_dash_inert_tex`).  Only an element
    whose opening tag has a ``src`` naming ``bokeh-mathjax`` and whose body
    is empty is removed; an inline script, whatever its text, is copied
    unchanged, as is everything else.

    Returns:
        A ``markupsafe.Markup``, so the template does not escape it.
    """
    from markupsafe import Markup
    return Markup(re.sub(
        r'<script\b[^>]*\bsrc="[^"]*/bokeh-mathjax[^"]*"[^>]*>\s*'
        r'</script\s*>[ \t]*\n?', "", str(markup), flags=re.I))


def _dash_served_template(nonce=None):
    """The served page's template: Bokeh's own page, plus the CSP <meta>
    and the saved page's viewport <meta> (WP-28 E14), with every script
    element carrying the page's nonce (WP-30 P1.29).

    ``{% extends base %}`` over ``bokeh.core.templates.FILE`` -- the page
    Bokeh writes anyway.  Three of its blocks are overridden, each through
    ``{{ super() }}``, so whatever a later Bokeh puts in them is kept (S41
    guards that FILE still has them):

    * ``preamble`` gains the policy and the viewport tag.  It sits in the
      page's head after its title and ahead of every style element and
      script Bokeh writes, so the policy governs all of them and the
      viewport is declared before anything else parses.  The CSP <meta>
      comes first, so ``test_csp.py``'s ``_assert_first`` still finds the
      policy ahead of everything it governs.
    * ``js_resources`` (BokehJS) and ``inner_body`` (the page's own
      scripts) pass through :func:`_dash_nonce_scripts`, which gives each
      script element the nonce and edits nothing else.
      ``js_resources`` first loses its MathJax element
      (:func:`_dash_drop_mathjax`, WP-31 H3).

    The policy is :func:`_dash_csp_served` of the page's nonce: only a
    script carrying it runs.  The nonce is written into the template's
    text through ``_dash_csp_meta``, whose character rule refuses a brace,
    never passed as a template variable.  ``nonce`` None means a fresh
    one; make_document passes a fresh one for every document, so every
    page has its own (one page per session).  ``base`` is bound in the
    template's own globals, so the template does not depend on Bokeh
    passing it (Bokeh 3.9 passes it).  ``functools.partial``, not a
    lambda, binds the nonce to the helper.  No complete script tag (``<``
    + ``script>``) appears here: this text is copied into the generated
    app, whose source is checked for one (test_server.py:599-607).

    A <meta> rather than a header because it is the one form that also
    holds under ``bokeh serve app.py``: make_document sets this template
    on every document it builds, and Bokeh renders the page with it.  A
    served dashboard used to have no viewport at all, so every breakpoint
    below 980px was unreachable on a phone (dash.sthlp used to list this as
    a limitation).

    Args:
        nonce: The page's nonce, as :func:`_dash_new_nonce` makes it.

    Returns:
        A ``jinja2.Template``.

    Raises:
        TypeError, ValueError: as :func:`_dash_csp_served` does.
        RuntimeError: if Bokeh's FILE lacks one of the three blocks (WP-30
            P1.30, A109: fail closed rather than serve without a policy).
    """
    import functools
    from bokeh.core.templates import FILE
    # WP-30 P1.30 (A109): Jinja drops a child block its parent lacks, so a
    # Bokeh whose FILE had no preamble would serve a page with no policy
    # and raise nothing.  One dict lookup per session.
    missing = [b for b in ("preamble", "js_resources", "inner_body")
               if b not in getattr(FILE, "blocks", {})]
    if missing:
        raise RuntimeError(
            "dash: this Bokeh's page template (bokeh %s) has no %s block, "
            "where dash puts the page's Content-Security-Policy and script "
            "nonce; the served page would have no policy, so it is not "
            "served. Run dash_setup for a verified bokeh."
            % (_dash_bokeh_shown(), ", ".join(missing)))
    if nonce is None:
        nonce = _dash_new_nonce()
    policy = _dash_csp_served(nonce)
    return FILE.environment.from_string(
        "{% extends base %}\n"
        "{% block preamble %}{{ super() }}    "
        + _dash_csp_meta(policy)
        + "\n    " + _DASH_VIEWPORT_META
        + "\n{% endblock %}\n"
        "{% block js_resources %}"
        "{{ dash_nonce_scripts(dash_drop_mathjax(super())) }}"
        "{% endblock %}\n"
        "{% block inner_body %}{{ dash_nonce_scripts(super()) }}"
        "{% endblock %}",
        globals={"base": FILE,
                 "dash_drop_mathjax": _dash_drop_mathjax,
                 "dash_nonce_scripts": functools.partial(
                     _dash_nonce_scripts, nonce=nonce)})


def _dash_bokeh_shown():
    """The running bokeh's version for a message: at most 40 printable
    characters (WP-30 P1.30)."""
    import sys
    v = getattr(sys.modules.get("bokeh"), "__version__", "")
    return "".join(c for c in str(v)[:40] if c.isprintable()) or "unknown"


def _dash_unsigned_scripts(markup, nonce):
    """How many script elements of ``markup`` lack ``nonce="<nonce>"`` in
    their opening tag (WP-30 P1.30).  Elements are found as
    :func:`_dash_nonce_scripts` finds them -- the opening tag, then on to
    the next ``</script`` -- so the text of a tag inside a script's body is
    never counted as an element."""
    text = str(markup)
    open_re = re.compile(r"<script(?=[\s>/])", re.I)
    close_re = re.compile(r"</script", re.I)
    want = 'nonce="%s"' % nonce
    n, pos = 0, 0
    while True:
        m = open_re.search(text, pos)
        if m is None:
            return n
        end = text.find(">", m.end())
        tag = text[m.start():len(text) if end < 0 else end]
        if want not in tag:
            n += 1
        close = close_re.search(text, m.end())
        pos = len(text) if close is None else close.end()


def _dash_check_served_template():
    """Render one probe page through :func:`_dash_served_template` and
    check what dash's served policy rests on (WP-30 P1.30, A109).

    Threat: a Bokeh release whose page no longer carries the policy or the
    nonce where dash puts them, so a served page has no CSP.  The page's
    head must hold exactly one Content-Security-Policy <meta> naming the
    nonce, and every script element must carry it.  The probe is a real
    ``file_html`` page with server resources (3 ms measured), never a
    template rendered on an empty context.  Called by the ``python app.py``
    launcher before the Server and by the ``bokeh serve`` branch per
    session.

    Raises:
        RuntimeError: naming what was found, the bokeh version and
            dash_setup.
    """
    from bokeh.embed import file_html
    from bokeh.models import Div
    from bokeh.resources import Resources
    nonce = _dash_new_nonce()
    page = file_html(Div(text=""), Resources(mode="server", root_url="/"),
                     "dash", template=_dash_served_template(nonce))
    i = page.lower().find("</head>")
    head = page[:i] if i >= 0 else ""
    metas = len(re.findall(r'<meta\s+http-equiv="Content-Security-Policy"',
                           head, re.I))
    scripts = len(re.findall(r"<script(?=[\s>/])", page, re.I))
    unsigned = _dash_unsigned_scripts(page, nonce)
    if i < 0 or metas != 1 or ("'nonce-%s'" % nonce) not in head or \
            scripts == 0 or unsigned:
        raise RuntimeError(
            "dash: this Bokeh's served page (bokeh %s) holds %d "
            "Content-Security-Policy element(s) in its head and %d of %d "
            "script element(s) without the page's nonce; dash writes one "
            "policy and signs every script, so it is not served. Run "
            "dash_setup for a verified bokeh."
            % (_dash_bokeh_shown(), metas, unsigned, scripts))


def _dash_server_transforms(settings: "dict | None" = None) -> list:
    """Output transforms for the Server the ``python app.py`` launcher
    builds: Tornado's own, then one that sets ``_DASH_SECURITY_HEADERS``.

    ``Server`` hands ``transforms=`` through ``BokehTornado`` to
    ``tornado.web.Application``, which then adds none of its own.  Left
    alone, it adds ``GZipContentEncoding`` when ``compress_response`` (or
    ``gzip``) is set and nothing otherwise; the same rule is applied here,
    to the same settings, so passing the list loses nothing.

    The added transform runs on every response the application's handlers
    write -- the page, /static, /health, an error page -- and sets each
    header to dash's value, replacing any value a handler set.  Tornado is
    imported here, not at the top of the module, so that importing
    dash_render does not import it.

    Args:
        settings: The keyword arguments the Server is given; Tornado reads
            ``compress_response`` and ``gzip`` from them.

    Returns:
        A list of ``tornado.web.OutputTransform`` subclasses.
    """
    from tornado.web import GZipContentEncoding, OutputTransform

    class _DashSecurityHeaders(OutputTransform):
        """Sets every header in _DASH_SECURITY_HEADERS on a response."""

        def transform_first_chunk(self, status_code, headers, chunk,
                                  finishing):
            for _name, _value in _DASH_SECURITY_HEADERS:
                headers[_name] = _value
            return status_code, headers, chunk

    settings = settings or {}
    out = []
    if settings.get("compress_response") or settings.get("gzip"):
        out.append(GZipContentEncoding)
    out.append(_DashSecurityHeaders)
    return out


def _dash_strict_match_host(host: str, pattern: str) -> bool:
    """Whether *host* matches the allowed-host *pattern*, label for label.

    Bokeh's ``bokeh.server.util.match_host`` follows these rules from 3.9
    on.  Before 3.9 it compared only as many dot-separated labels as the
    pattern has, so ``localhost.evil.example:5006`` matched
    ``localhost:5006`` and ``127.0.0.1.nip.io:5006`` matched
    ``127.0.0.1:5006``: measured 24sep2026 under bokeh 3.8.0, the version
    Stata's Python ships, the served app opened a websocket session for a
    page from either name, so a site whose DNS name begins with localhost,
    or a rebinding service's name for 127.0.0.1, could read the dashboard.
    The rules: ``*`` matches every host; a port in the pattern must equal
    the host's (``*`` matches any port); each label must equal the
    pattern's or the pattern's be ``*``; and the counts must be equal.

    Args:
        host: ``name[:port]``, as Bokeh's origin check passes it.
        pattern: An allowed-host pattern.

    Returns:
        True when the host matches the pattern.
    """
    if pattern == "*":
        return True
    host_port = None
    if ":" in host:
        host, host_port = host.rsplit(":", 1)
    pattern_port = None
    if ":" in pattern:
        pattern, pattern_port = pattern.rsplit(":", 1)
        if pattern_port == "*":
            pattern_port = None
    if pattern_port is not None and host_port != pattern_port:
        return False
    if pattern == "*":
        return True
    host_parts = host.split(".")
    pattern_parts = pattern.split(".")
    if len(host_parts) != len(pattern_parts):
        return False
    return all(h == p or p == "*" for h, p in zip(host_parts, pattern_parts))


# ---------------------------------------------------------------------------
# The served dashboard's key (WP-29 P0.12a)
# ---------------------------------------------------------------------------
# Measured at 7421d3d: `python app.py', `bokeh serve app.py' and `dash
# serve' served every session to any client on the machine -- a second
# local client with no credential and no Origin pulled every row of mpg
# through bokeh.client.  Every launch now has a 256-bit key; Gate A
# (_dash_token_auth, a Bokeh AuthProvider) refuses every page, autoload,
# metadata and websocket request without it, and Gate B
# (_dash_session_token_ok, in make_document) every session, before the
# limiter and before the data is decoded.  The app never runs without a key
# (ratified 01oct2026): started with none, it makes one, writes its link to
# a 0600 link.html in a fresh 0700 folder, and prints only that file's
# path; when no file can be written anywhere it prints the link once after
# a warning and keeps serving (round 2).  These are copied into the app;
# each reads its module constants in its body, so the copy order does not
# matter, and imports tornado and bokeh lazily (`import dash_render' loads
# no tornado).

#: P0.12a: the query parameter that carries the key (threat: none; its name).
_DASH_TOKEN_ARG = "token"
#: P0.12a: the variable an operator chooses the key with; it is popped from
#: the environment at start so no child inherits it.
_DASH_TOKEN_ENV = "DASH_SERVE_TOKEN"
#: P0.12a: the key's form -- 32 to 128 of A-Z a-z 0-9 _ -; anything else
#: (homoglyphs, NUL, padding, an overlong value) is refused before use.
_DASH_TOKEN_RE = re.compile(r"[A-Za-z0-9_-]{32,128}")
#: P0.12a: the most bytes the app reads for the --token-stdin line, so a
#: pipe that never sends a newline cannot grow memory.
_DASH_TOKEN_LINE_MAX = 256
#: P0.12a: Gate A's constant 403 reason; nothing from the request is
#: reflected.
_DASH_TOKEN_REFUSAL = ("Forbidden: this dashboard opens only through the "
                       "link that holds its key")
#: P0.12a: Gate B's constant refusal page (no request data, no path, no key).
_DASH_TOKEN_REFUSED_HTML = (
    '<h2 style="font-family:sans-serif;color:#c00">403 Forbidden</h2>'
    '<p style="font-family:sans-serif">This dashboard opens only through '
    'the link that holds its key.  When it was started without a key, it '
    'made one, wrote the link to a file named link.html that only the '
    'account that started it can read, and printed that file\'s path where '
    'it was started: open that file.  To choose the key instead, set '
    'DASH_SERVE_TOKEN to 32 to 128 of the characters A-Z a-z 0-9 _ - before '
    'starting it, and open its address followed by ?token= and that '
    'value.</p>')
#: P0.12a: the longest Sec-WebSocket-Protocol header decoded before the
#: client is authenticated (a decompression bomb before auth).
_DASH_WS_PROTOCOL_MAX = 16384
#: P0.12a: the most a session JWT's zlib member may inflate to before it is
#: refused unread.
_DASH_JWT_PAYLOAD_MAX = 262144
#: P0.12a: a URL's query string, which a log line must never carry (the
#: key travels in ?token=).
_DASH_QUERY_RE = re.compile(r"(?<=\S)\?[^\s?#]*=[^\s#]*")
#: P0.12a: seconds the browser's 0600 redirect page lives (A8).
_DASH_REDIRECT_TTL_S = 60
#: The launcher's line after its BOKEH_ALLOW_WS_ORIGIN note, under a
#: tornado that admits a same-origin handshake unasked.  %s is
#: tornado.version.
_DASH_SAME_ORIGIN_NOTE = ("dash: tornado %s admits a websocket from a page "
                          "at the address it connects to without asking "
                          "that list, so the link's page still opens.")


def _dash_tornado_admits_same_origin(version_info=None):
    """Whether tornado admits a same-origin websocket handshake without
    asking the handler's check_origin: 6.6.0 and later, which skip it when
    the browser marks the request same-origin (Sec-Fetch-Site) or its
    Origin names the Host it was sent to (tornado 6.6.0's release notes;
    GitHub's runner, 15nov2026).  Bokeh's allow-list -- the app's, or
    BOKEH_ALLOW_WS_ORIGIN's -- then decides only for a page served from
    another address.  *version_info* defaults to tornado's own."""
    if version_info is None:
        import tornado
        version_info = tornado.version_info
    return tuple(version_info[:2]) >= (6, 6)


def _dash_token_valid(value):
    """True when *value* has the key's form (WP-29 P0.12a): 32 to 128 of
    A-Z a-z 0-9 _ -.  Bytes are decoded as ASCII first.  Threat: a doubled,
    overlong, homoglyph or NUL key reaching a comparison."""
    if isinstance(value, (bytes, bytearray)):
        try:
            value = bytes(value).decode("ascii")
        except UnicodeDecodeError:
            return False
    return isinstance(value, str) and len(value) <= 128 and \
        _DASH_TOKEN_RE.fullmatch(value) is not None


def _dash_token_matches(given, expected):
    """True when *given* is the key *expected* (WP-29 P0.12a), compared in
    constant time.  Both must have the key's form.  Threat: timing."""
    import hmac
    if not (_dash_token_valid(given) and _dash_token_valid(expected)):
        return False
    if isinstance(given, (bytes, bytearray)):
        given = bytes(given).decode("ascii")
    return hmac.compare_digest(given.encode("ascii"),
                               expected.encode("ascii"))


def _dash_one_value(values):
    """Exactly one value (WP-29 P0.12a): a list or tuple of one element
    gives it, any other list or tuple None, anything else itself.  Threat:
    ``?token=x&token=T`` read as T."""
    if isinstance(values, (list, tuple)):
        return values[0] if len(values) == 1 else None
    return values


def _dash_env_token(environ=None):
    """``DASH_SERVE_TOKEN`` when it has the key's form, else None (WP-29
    P0.12a).  Threat: a weak operator key used as given."""
    if environ is None:
        environ = os.environ
    v = environ.get(_DASH_TOKEN_ENV)
    return v if _dash_token_valid(v) else None


def _dash_ws_payload(protocol):
    """The payload of a browser websocket's session JWT, read from its
    ``Sec-WebSocket-Protocol`` header (``bokeh, <jwt>``), or None (WP-29
    P0.12a).  Bokeh's own decoder inflates the JWT's zlib member without a
    bound, and this runs before the client is authenticated, so the header
    and the inflated size are bounded first.  Never raises.  Threat: a
    decompression bomb before auth."""
    import base64
    import json
    import zlib
    try:
        if not isinstance(protocol, str) or \
                len(protocol) > _DASH_WS_PROTOCOL_MAX:
            return None
        parts = [p.strip() for p in protocol.split(",")]
        if len(parts) != 2 or parts[0] != "bokeh" or not parts[1]:
            return None
        jwt = parts[1]
        s = jwt.split(".")[0]
        head = json.loads(base64.urlsafe_b64decode(s + "=" * (-len(s) % 4)))
        if not isinstance(head, dict):
            return None
        if "__bk__zlib_" in head:
            m = head["__bk__zlib_"]
            raw = base64.urlsafe_b64decode(m + "=" * (-len(m) % 4))
            d = zlib.decompressobj()
            d.decompress(raw, _DASH_JWT_PAYLOAD_MAX)
            if d.unconsumed_tail:
                return None
        from bokeh.util.token import get_token_payload
        return get_token_payload(jwt)
    except Exception:
        return None


def _dash_request_token(handler):
    """The key a request carries, or None (WP-29 P0.12a): its ``?token=``
    (the page, /autoload.js, /metadata, bokeh.client's /ws), else the
    ``arguments`` of the browser websocket's session JWT, which carry the
    page's own ``?token=``.  Threat: a request without the key."""
    try:
        req = getattr(handler, "request", None)
        args = getattr(req, "arguments", None) or {}
        if _DASH_TOKEN_ARG in args:
            return _dash_one_value(args[_DASH_TOKEN_ARG])
        payload = _dash_ws_payload(
            req.headers.get("Sec-WebSocket-Protocol", ""))
        return _dash_one_value(((payload or {}).get("arguments") or {})
                               .get(_DASH_TOKEN_ARG))
    except Exception:
        return None


def _dash_session_token_ok(doc, expected):
    """Gate B (WP-29 P0.12a): True when *doc*'s session was asked for with
    the key *expected*.  A document with no session context is an
    in-process build with no network path, and is admitted; a context
    without a request, or a key of None, fails closed.  Threat: a session
    without the key, under bokeh serve the only gate."""
    ctx = getattr(doc, "session_context", None)
    if ctx is None:
        return True
    req = getattr(ctx, "request", None)
    if req is None:
        return False
    args = getattr(req, "arguments", None)
    if not isinstance(args, dict):
        return False
    return _dash_token_matches(_dash_one_value(args.get(_DASH_TOKEN_ARG)),
                               expected)


def _dash_redact_query(text, secret=None):
    """*text* with every URL query replaced by ``?<query redacted>``, and
    *secret* by ``<key>`` (WP-29 P0.12a).  Threat: the key in a log."""
    out = _DASH_QUERY_RE.sub("?<query redacted>", text)
    if secret:
        out = out.replace(secret, "<key>")
    return out


def _dash_redact_access_record(record):
    """A logging filter (WP-29 P0.12a): rewrites the record's message and
    its str arguments through ``_dash_redact_query``.  Always True, so no
    record is dropped.  Threat: Tornado logs a 403 with its raw URI."""
    try:
        if isinstance(record.msg, str):
            record.msg = _dash_redact_query(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(_dash_redact_query(a) if isinstance(a, str)
                                else a for a in record.args)
        elif isinstance(record.args, dict):
            record.args = {k: (_dash_redact_query(v) if isinstance(v, str)
                               else v) for k, v in record.args.items()}
    except Exception:
        pass
    return True


def _dash_install_access_log_redaction():
    """Put ``_dash_redact_access_record`` on Tornado's three loggers, once
    (WP-29 P0.12a); returns how many were added.  bokeh serve runs the app
    afresh for every session, so a filter already marked is never added
    again.  Threat: filters piling up per session (exhaustion)."""
    import logging
    _dash_redact_access_record._dash_redacts_queries = True
    # On Tornado's loggers past this module (bokeh serve clears it).
    redact = _dash_rehome(_dash_redact_access_record)
    added = 0
    for name in ("tornado.access", "tornado.general", "tornado.application"):
        lg = logging.getLogger(name)
        if any(getattr(f, "_dash_redacts_queries", False)
               for f in lg.filters):
            continue
        lg.addFilter(redact)
        added += 1
    return added


def _dash_tokenized_url(port, token, address=None, path="/"):
    """The dashboard's link, ``http://<host>:<port><path>?token=<key>``
    (WP-29 P0.12a).  Loopback is always 127.0.0.1, never localhost, which
    another account can answer on ::1 (A1); ``::`` and ``::1`` are
    ``[::1]`` (TD-1).  ValueError for a bad port, key, path or address.
    Threat: the link reaching an IPv6 squatter."""
    import ipaddress
    import urllib.parse
    try:
        port = _dash_port_value(port)
    except Exception:
        raise ValueError("dash: not a port from 1024 to 65535")
    if not isinstance(path, str) or not path.startswith("/"):
        raise ValueError("dash: not an app path")
    qpath = urllib.parse.quote(path, safe="/")
    if not _dash_token_valid(token):
        raise ValueError("dash: not a valid key")
    if address in (None, "", "0.0.0.0", "127.0.0.1", "localhost"):
        host = "127.0.0.1"
    elif address in ("::", "::1"):
        host = "[::1]"
    elif not isinstance(address, str) or "%" in address:
        raise ValueError("dash: no link can name this address")
    else:
        try:
            ip = ipaddress.ip_address(address)
            host = ("[%s]" % ip.compressed) if ip.version == 6 else \
                ip.compressed
        except ValueError:
            if not re.fullmatch(
                    r"[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?",
                    address):
                raise ValueError("dash: no link can name this address")
            host = address
    return "http://%s:%d%s?%s=%s" % (host, port, qpath, _DASH_TOKEN_ARG,
                                     token)


def _dash_open_tokenized(url, platform=None, environ=None, opener=None,
                         osa=None, out=None):
    """Open the dashboard's link without putting it on any command line
    (WP-29 P0.12a): on macOS with no ``BROWSER``, through osascript's
    standard input; otherwise through a 0600 redirect page in a fresh 0700
    folder, whose folder is returned for removal.  A page that cannot be
    written (round 2, K-9) opens nothing and prints one key-free line; it
    never falls back to the URL itself.  Threat: the key in argv, ``ps``
    or /proc."""
    import os
    import pathlib
    import sys
    import webbrowser
    if platform is None:
        platform = sys.platform
    if environ is None:
        environ = os.environ
    if out is None:
        out = sys.stdout
    if platform == "darwin" and not environ.get("BROWSER") and (
            osa is not None or hasattr(webbrowser, "MacOSXOSAScript")):
        (osa or webbrowser.MacOSXOSAScript("default").open)(url)
        return None
    try:
        d, p = _dash_private_page(_dash_redirect_page(url), "dash-open-",
                                  "open.html", out=out)
    except OSError as e:
        print("dash: the browser was not opened: its page could not be "
              "written (" + type(e).__name__ + "); open the dashboard's "
              "link instead.", file=out, flush=True)
        return None
    (opener or webbrowser.open)(pathlib.Path(p).as_uri())
    return d


def _dash_read_token_line(fd, limit=None):
    """One key line from descriptor *fd*, read a byte at a time so nothing
    after its newline is consumed (the parent watch reads the rest), or
    None (WP-29 P0.12a).  At most *limit* bytes; one trailing CR is
    dropped.  Threat: an endless line growing memory."""
    import os
    if limit is None:
        limit = _DASH_TOKEN_LINE_MAX
    buf = b""
    while True:
        b = os.read(fd, 1)
        if not b:
            return None
        if b == b"\n":
            break
        buf += b
        if len(buf) > limit:
            return None
    try:
        s = buf.decode("ascii")
    except UnicodeDecodeError:
        return None
    return s[:-1] if s.endswith("\r") else s


def _dash_bokeh_serve_key(doc, out=None):
    """The key Gate B uses under bokeh serve when neither the app's global
    nor ``DASH_SERVE_TOKEN`` gives one, or None (WP-29 P0.12a, ratified
    01oct2026, K-1, K-4, K-9).  The process makes one key; the first page
    request of each app path writes its link (host and port from the
    server side of the connection, never the Host header) and prints the
    file's path, or, when no file can be written, the link once.  A set but
    invalid variable fails closed with one warning.  Never raises.  Threat:
    a bokeh serve app served with no key."""
    import atexit
    import os
    import shutil
    try:
        ctx = getattr(doc, "session_context", None)
        if ctx is None:
            return None
        h = _dash_process_key()
        if os.environ.get(_DASH_TOKEN_ENV) is not None:
            if not h.warned:
                h.warned = True
                print("dash: " + _DASH_TOKEN_ENV + " is set but is not 32 to "
                      "128 of A-Z a-z 0-9 _ -; its value is not shown, and "
                      "every session is refused.", file=out, flush=True)
            return None
        try:
            app_path = ctx.server_context.application_context.url
            local = ctx.request.connection.stream.socket.getsockname()
        except Exception:
            return h.key
        if app_path in h.linked:
            return h.key
        h.linked.add(app_path)
        try:
            if not (isinstance(local, tuple) and len(local) >= 2 and
                    isinstance(local[1], int)):
                raise ValueError("no address")
            host = "127.0.0.1" if local[0] in (
                "127.0.0.1", "::1", "::ffff:127.0.0.1") else local[0]
            port = local[1]
            url = _dash_tokenized_url(port, h.key, host, path=app_path)
        except ValueError:
            print("dash: the dashboard's key was made but no link can name "
                  "this server's address; set " + _DASH_TOKEN_ENV +
                  " and restart to choose the key.", file=out, flush=True)
            return h.key
        d = _dash_announce_key(url, out=out,
                               hint=None if _dash_tornado_admits_same_origin()
                               else _DASH_BS_ORIGIN_HINT % port)
        if d:
            atexit.register(shutil.rmtree, d, True)
        return h.key
    except Exception:
        return None


def _source_frame(source, fallback: "pd.DataFrame") -> "pd.DataFrame":
    """Return the rows a figure is actually drawing, as a DataFrame.

    Args:
        source:   The figure's ColumnDataSource.
        fallback: Used when the source has no usable data.

    Returns:
        A DataFrame view of the source.
    """
    try:
        data = dict(source.data)
    except (AttributeError, TypeError):
        return fallback
    if not data:
        return fallback
    try:
        return pd.DataFrame(data)
    except (ValueError, TypeError):
        return fallback


def _dash_note_hold():
    """Hold the notes raised next, for :func:`_dash_note_release`.

    D80 batch 18 (BUGS.md "Within a graph dash prints its notes in another
    order than twoway"; note_repeat_truth.json order one|connect_lalign,
    two_y, all, titles): twoway prints the notes dash raises as it draws a
    figure among the notes dash.ado reads as it parses, in its own order,
    not the order dash draws in -- a plot's after its recast() pair and
    before its label layout's line, each y in turn; a title's size() in
    the second round of title notes, after its position(); the plots'
    before the titles'.  Each figure (a graph, or one by() panel) is drawn
    holding its notes, each under its key (:func:`_dash_warn_once`), and
    released after it.  Holds nest: a figure drawn inside another's hold
    releases into it.  Reads no module-level name but ``_DASH_NOTE_PLACE``,
    so the served app carries a copy."""
    st = getattr(_DASH_NOTE_PLACE, "held", None)
    if not isinstance(st, list):
        st = []
        _DASH_NOTE_PLACE.held = st
    st.append([])


def _dash_note_release(g=None):
    """Raise the notes :func:`_dash_note_hold` held, with graph *g*'s
    ``held_notes``, sorted by key: twoway's order (D80 batch 18).

    ``held_notes`` are the notes dash.ado read as it parsed a one-line
    form's graph, which it held rather than printed (dash_parse.mata
    _dash_pn_graph), each ``[section, plot, a, b, c, kind, text]``:
    section 1 a plot's (its number, then its y and the place among its
    notes), 2 those after the plots, 3 the titles' rounds, 4 after them.
    The figure's own notes are a plot's (section 1, after the y's recast()
    pair), a title's size() (section 3, second round, after its position
    and orientation), a later by() panel's copies (section 0) and the rest
    (section 9, as raised).  Each by() panel prints them all again, but a
    "note" (printed once a graph) the first panel only.  Raised through
    :func:`_dash_warn_once`, so each copy of a sentence is numbered and
    printed; into an enclosing hold when there is one."""
    import warnings
    st = getattr(_DASH_NOTE_PLACE, "held", None)
    if not isinstance(st, list) or not st:
        return
    rows = [(tuple(k), 1, i, msg, None)
            for i, (k, msg) in enumerate(st.pop())]
    held = g.get("held_notes") if isinstance(g, dict) else None
    panel = getattr(_DASH_NOTE_PLACE, "panel", None)
    first = panel is None or str(panel) == "0"
    name = ""
    if isinstance(g, dict) and isinstance(g.get("graph_options"), dict):
        name = str(g["graph_options"].get("name", "") or "")
    if isinstance(held, list):
        for j, r in enumerate(held):
            try:
                k = tuple(float(x) for x in r[:5])
                kind, text = str(r[5]), str(r[6])
            except (TypeError, ValueError, IndexError):
                continue
            if len(k) != 5 or (kind == "note" and not first):
                continue
            msg = text if text.startswith("dash: ") else "dash: " + text
            rows.append((k, 0, j, msg, ("dash_held", name, str(panel), j)))
    rows.sort(key=lambda r: (r[0], r[1], r[2]))
    if isinstance(held, list) and held:
        # The graph's held notes are printed: main() need not print them
        # (_dash_held_on_failure), nor dash.ado (its dash__pn_said).
        done = getattr(_DASH_NOTE_PLACE, "released", None)
        if isinstance(done, set):
            done.add(name)
        try:
            import threading
            if threading.current_thread() is threading.main_thread():
                from sfi import Macro
                Macro.setGlobal("dash__pn_said", "1")
        except Exception:
            pass
    prev = getattr(_DASH_NOTE_PLACE, "order", None)
    try:
        for k, _, _, msg, wkey in rows:
            if wkey is not None:
                _DASH_NOTE_PLACE.order = k
                _dash_warn_once(wkey, msg)
            elif st:
                st[-1].append((k, msg))
            else:
                warnings.warn(msg, UserWarning, stacklevel=2)
    finally:
        _DASH_NOTE_PLACE.order = prev


def _dash_graph_color(option, raw):
    """A graph-level colour as CSS, or ``""`` with a note.

    bgcolor(), plotbgcolor(), plotregion(color()/lcolor()) and
    graphregion(color()) were each an ``except ...: pass`` in the saved
    figure body, and the served app's own resolver returned ``""`` without
    a word, so an unknown colour name at graph level was silent in both
    modes.  One reader for both, through the same translator the plot
    options use, so the two modes accept exactly the same spellings.

    Args:
        option: As written, e.g. ``plotregion(lcolor)``.
        raw:    The colour text.
    """
    # Stata's colour grammar (WP-30 P1.13a): an unknown colour is black
    # with the note, as twoway draws graphregion(color(bogus)); a
    # malformed one is "" (the default), silently.
    hx, _alpha = OptionTranslator.parse_color_alpha(str(raw), option)
    return hx or ""
#: The served rows-hull source's tag: left out of the brush wiring.
_DASH_ROWS_HULL_TAG = "dash_rows_hull"


def _dash_rows_source(frame, plot):
    """The served app's rows-hull source of one layer (WP-44 AX-19): the
    columns of :func:`_dash_layer_rows_vars` over every row of *frame*
    (the layer's qualified rows), a row its partner misses included, with
    the frame's row labels as ``index`` -- the form of a layer source, so
    a filter move rewrites it as it rewrites them
    (:func:`_dash_refresh_unlinked`).  None when the layer reads none."""
    want = _dash_layer_rows_vars(plot)
    cols = [c for c in dict.fromkeys(want["x"] + want["y"])
            if c in getattr(frame, "columns", ())]
    if not cols or not _dash_rows_partial(plot, frame):
        return None
    # Tagged: no glyph draws it, so a brush never selects on it.
    return ColumnDataSource(frame[cols], tags=[_DASH_ROWS_HULL_TAG])


def _dash_panel_source_lens(fig):
    """The column lengths of each source *fig*'s own data renderers draw
    (WP-31 D10), a list for each source, in the order the renderers first
    name it; a legend swatch (``_dash_is_swatch``) counts nothing.  None
    when the figure has no such renderer, and when it holds a source only
    through a filtered view (a linked by() graph's panels, which share one
    source: the view decides the panel's rows, not the source).

    A source some layer of the figure draws whole is the figure's own, in
    whatever order its layers come: a layer with an ``if`` draws the same
    source through a view, and used to decide the answer when it came
    first (BUGS.md, 28nov2026)."""
    srcs, plain = [], set()
    for r in getattr(fig, "renderers", None) or ():
        src = getattr(r, "data_source", None)
        if src is None or _dash_is_swatch(r):
            continue
        if not any(src is s for s in srcs):
            srcs.append(src)
        view = getattr(r, "view", None)
        if view is None or getattr(view, "filter", None) is None \
                or type(view.filter).__name__ == "AllIndices":
            plain.add(id(src))
    if not srcs or any(id(s) not in plain for s in srcs):
        return None
    return [[len(v) for v in (getattr(s, "data", None) or {}).values()]
            for s in srcs]


def _dash_panel_source_rows(fig):
    """The rows *fig*'s own data renderers hold (WP-31 D10), or None
    (:func:`_dash_panel_source_lens`): the page's ``dash_panel_rows``, the
    longest column of each source, summed."""
    lens = _dash_panel_source_lens(fig)
    if lens is None:
        return None
    return int(_dash_js("dash_panel_rows", lens))


# How often a served session may recompute.  A filter move reruns every
# aggregated layer, per by() panel, and every KPI; BUGS.md measured
# _stata_lowess at 4.8 s on 20k rows and fpfit at about 2 s on 1e6.  The
# server is one process, so while a recompute runs every other session waits,
# and a scripted websocket client can send changes as fast as it likes.  Ten
# at once lets a person click through a dropdown unhindered; two a second
# after that turns a flood into a trickle.
_DASH_EVENT_RATE = 2.0
_DASH_EVENT_BURST = 10


def _dash_event_throttle(doc, fn, rate=None, burst=None, clock=None):
    """Wrap a served ``on_change`` callback in a token bucket.

    The bucket holds *burst* tokens, starts full and refills at *rate* a
    second.  An event that finds a token runs ``fn`` at once.  One that finds
    none schedules ONE trailing call on *doc*, timed for the next token;
    every event before it runs is folded into it, and it passes the latest
    ``(attr, old, new)``.  Folding loses nothing: the filter callback reads
    every widget's current value itself, and a brush's latest selection is
    the one that counts.

    Args:
        doc:   The session's Document.  The trailing call is its timeout
               callback, so it runs under the session's lock and is dropped
               with the session.
        fn:    The callback, ``fn(attr, old, new)``.  Its exceptions
               propagate, as they would unwrapped; Bokeh logs them.
        rate:  Tokens a second; ``_DASH_EVENT_RATE`` when None.
        burst: The bucket's capacity; ``_DASH_EVENT_BURST`` when None.
        clock: Monotonic seconds; ``time.monotonic`` when None.  For tests.

    Returns:
        The throttled callback, ``(attr, old, new)``.
    """
    rate = float(_DASH_EVENT_RATE if rate is None else rate)
    burst = float(_DASH_EVENT_BURST if burst is None else burst)
    if not (rate > 0 and burst >= 1):
        # NaN fails both.  A zero rate never refills, and a bucket that
        # cannot hold a whole token never runs an event at once.
        raise ValueError("dash: an event throttle needs rate > 0 and "
                         "burst >= 1; got rate=%r, burst=%r" % (rate, burst))
    if clock is None:
        # Imported here: the served app is given this function's source and
        # imports time under another name.
        import time
        clock = time.monotonic
    tokens, stamp = burst, clock()
    pending, latest = False, None

    def _refill():
        nonlocal tokens, stamp
        now = clock()
        tokens = min(burst, tokens + (now - stamp) * rate)
        stamp = now

    def _trailing():
        nonlocal tokens, pending, latest
        _refill()
        tokens -= 1.0                       # the token it waited for
        # Cleared BEFORE fn runs: if fn raises, the next event must schedule
        # a new call, not fold into this finished one and vanish.
        args, pending, latest = latest, False, None
        fn(*args)

    def _on_change(attr, old, new):
        nonlocal tokens, pending, latest
        if pending:
            latest = (attr, old, new)
            return
        _refill()
        if tokens >= 1.0:
            tokens -= 1.0
            fn(attr, old, new)
            return
        doc.add_timeout_callback(
            _trailing, max(1, math.ceil((1.0 - tokens) / rate * 1000.0)))
        # Set once the call exists: a pending flag with nothing scheduled
        # behind it would swallow every later event.
        pending, latest = True, (attr, old, new)

    return _on_change


# ---- Served session capacity and memory (WP-30 P1.31a) ----------------------
# Threat (rule 1, G9): memory exhaustion of a served app by open sessions.
# Measured at c96facd: 25 held sessions of a 200k-row app took 2 GB, every
# session decoded the whole dataset again, and a connected tab was never
# discarded.

#: Sessions one app process holds open at once; beyond it a page request
#: gets a static 503.  --max-sessions, dash serve maxsessions(),
#: DASH_MAX_SESSIONS.  Threat: one reader opening tabs until memory runs out.
_DASH_MAX_SESSIONS = 20
#: Minutes without a filter, brush or CSV event before a session is closed
#: (0 = never; at most a year).  Threat: forgotten tabs holding memory.
_DASH_IDLE_MINUTES = 60
_DASH_IDLE_MINUTES_MAX = 525600
#: How often a session checks its own idle time, in milliseconds.
_DASH_IDLE_CHECK_MS = 60000
#: Bokeh's unused-session lifetime and its check, set explicitly so a
#: closed tab frees its place within about 20 s on every Bokeh release.
_DASH_UNUSED_SESSION_MS = 15000
_DASH_CHECK_UNUSED_MS = 5000
#: The busy page's Retry-After, in seconds.
_DASH_BUSY_RETRY_S = 30
#: The estimator memo's bound per process (lowess, fpfit, lpoly); least
#: recently used results go first.  Threat: the memo itself filling memory.
_DASH_MEMO_BYTES = 64 * 1024 * 1024
#: The environment variables that set the cap and the idle time where no
#: command line reaches the app (bokeh serve).  Digits only; anything else
#: stops the app (fail closed).
_DASH_SESSION_ENV = ("DASH_MAX_SESSIONS", "DASH_IDLE_TIMEOUT")
#: The name of the generated app's trial flag (WP-30 P1.26b), read with
#: globals().get: a copied helper that named the flag itself would have the
#: app's constant scanner define it a second time, as None.
_DASH_TRIAL_FLAG = "_DASH_" + "TRIAL"
#: The busy page: a constant, with no request data, no script and no
#: refresh.  Threat: a refusal that echoes or runs anything.
_DASH_BUSY_HTML = (
    "503 Server busy: this dashboard already has the most sessions open "
    "that it allows (dash serve maxsessions(), --max-sessions). Close "
    "another tab of it, or wait half a minute and reload.")
#: What a session closed for idleness shows.  The one %d is filled only
#: with the validated whole number of minutes; no other % is in the text.
_DASH_IDLE_HTML = (
    "This session was closed after %d minutes without a filter, brush or "
    "download; reload the page to open a new one.")


def _dash_session_cap_value(text):
    """The open-session cap from *text*: ASCII digits only, 1 to
    1,000,000, else ``argparse.ArgumentTypeError`` quoting at most 40
    characters (WP-30 P1.31a).  An int is read as its digits.  Threat: a
    cap the operator did not mean (a sign, a space, a non-ASCII digit)."""
    import argparse
    if isinstance(text, int) and not isinstance(text, bool):
        text = str(text)
    s = text if isinstance(text, str) else ""
    n = None
    if 0 < len(s) <= 12 and all(c in "0123456789" for c in s):
        n = int(s)
    if n is None or not 1 <= n <= 1000000:
        raise argparse.ArgumentTypeError(
            "%r is not an integer from 1 to 1,000,000" % (str(text)[:40],))
    return n


def _dash_minutes_value(text):
    """The idle time in minutes from *text*: ASCII digits only, 0 (never)
    to ``_DASH_IDLE_MINUTES_MAX``, else ``argparse.ArgumentTypeError``
    quoting at most 40 characters (WP-30 P1.31a)."""
    import argparse
    if isinstance(text, int) and not isinstance(text, bool):
        text = str(text)
    s = text if isinstance(text, str) else ""
    n = None
    if 0 < len(s) <= 12 and all(c in "0123456789" for c in s):
        n = int(s)
    if n is None or not 0 <= n <= _DASH_IDLE_MINUTES_MAX:
        raise argparse.ArgumentTypeError(
            "%r is not a whole number of minutes from 0 to %d"
            % (str(text)[:40], _DASH_IDLE_MINUTES_MAX))
    return n


def _dash_session_defaults(environ):
    """``(cap, idle)`` from ``_DASH_SESSION_ENV`` in *environ*, else the
    constants (WP-30 P1.31a).  A value that is set but invalid raises
    ValueError naming the variable, never its value: the app does not
    start with a cap it was not meant to have (fail closed)."""
    import argparse
    out = []
    for name, check, default in (
            (_DASH_SESSION_ENV[0], _dash_session_cap_value, _DASH_MAX_SESSIONS),
            (_DASH_SESSION_ENV[1], _dash_minutes_value, _DASH_IDLE_MINUTES)):
        raw = environ.get(name)
        if raw is None:
            out.append(default)
            continue
        try:
            out.append(check(raw))
        except argparse.ArgumentTypeError:
            raise ValueError(
                "dash: %s is set but is not %s; the app was not started"
                % (name, "an integer from 1 to 1,000,000" if check is
                   _dash_session_cap_value else
                   "a whole number of minutes from 0 to %d"
                   % _DASH_IDLE_MINUTES_MAX)) from None
    return tuple(out)


def _dash_served_state():
    """The one per-process holder of the served app's shared state (WP-30
    P1.31a), kept as ``sys.modules["_dash_served_state"]`` so ``bokeh
    serve``, which runs the app module afresh per session, shares it:
    ``payload_key``/``payload`` (the one decoded dataset), ``open`` (session
    id -> True), ``cap``, ``idle``, ``memo`` (an OrderedDict),
    ``memo_bytes`` and ``memo_lock`` (a ``threading.Lock`` every memo get
    and put holds; section 57's worker relies on it).  Threat: per-session
    state that grows with the sessions."""
    import collections
    import sys
    import threading
    import types
    st = sys.modules.get("_dash_served_state")
    if st is None or not hasattr(st, "memo_lock"):
        st = types.ModuleType("_dash_served_state")
        st.payload_key = None
        st.payload = None
        st.open = {}
        st.cap = _DASH_MAX_SESSIONS
        st.idle = _DASH_IDLE_MINUTES
        st.memo = collections.OrderedDict()
        st.memo_bytes = 0
        st.memo_lock = threading.Lock()
        st.refused_said = 0.0
        sys.modules["_dash_served_state"] = st
    return st


def _dash_rehome(fn):
    """A copy of *fn* that keeps working once its module is cleared.

    bokeh serve runs the app in a fresh module per session and, when the
    session ends, clears that module's namespace (``module.__dict__
    .clear()``) before it runs the session's ``on_session_destroyed``
    callbacks.  A function one session's module puts in the process -- a
    warnings or logging hook, a destroyed callback -- would then raise
    NameError on its first module name.  The copy reads those names from a
    namespace of its own: every function of *fn*'s module that it reaches
    is copied the same way (one copy each), any other value is shared.
    Closure cells, defaults and attributes are kept.  Threat: a later
    session's build, notes, log redaction or slot release failing."""
    import builtins
    import types
    g = fn.__globals__
    ns = {"__builtins__": g.get("__builtins__", builtins),
          "__name__": g.get("__name__")}
    done = {}

    def _names(code):
        out, todo = set(), [code]
        while todo:
            c = todo.pop()
            out.update(c.co_names)
            todo.extend(k for k in c.co_consts if isinstance(k, types.CodeType))
        return out

    def _copy(f):
        if id(f) in done:
            return done[id(f)]
        nf = types.FunctionType(f.__code__, ns, f.__name__, f.__defaults__,
                                f.__closure__)
        nf.__kwdefaults__ = f.__kwdefaults__
        nf.__qualname__ = f.__qualname__
        nf.__dict__.update(f.__dict__)
        done[id(f)] = nf
        for n in _names(f.__code__):
            if n in ns or n not in g:
                continue
            v = g[n]
            ns[n] = (_copy(v) if isinstance(v, types.FunctionType)
                     and v.__globals__ is g else v)
        return nf

    return _copy(fn)


def _dash_sel_snapshot(sources) -> dict:
    """``{id(src): (src, selected indices)}`` for *sources*: what a served
    move's plan records, on the loop, before the move waits on the
    recompute worker (WP-32)."""
    out = {}
    for src in sources or ():
        sel = getattr(src, "selected", None)
        if sel is not None:
            out[id(src)] = (src, tuple(sel.indices or ()))
    return out


def _dash_sel_held(snapshot, sources) -> dict:
    """The brushes made since *snapshot* (WP-32): ``{id(src): (src,
    frozenset of row labels)}`` for each of *sources* whose selection is
    not empty and not the one the plan recorded, read by its rows'
    ``index`` labels before the move rewrites them.  A source without an
    ``index`` column, or one the plan did not see, is not held."""
    out = {}
    for src in sources or ():
        then = (snapshot or {}).get(id(src))
        sel = getattr(src, "selected", None)
        labels = (getattr(src, "data", None) or {}).get("index")
        if then is None or sel is None or labels is None:
            continue
        now = tuple(sel.indices or ())
        if not now or now == then[1]:
            continue
        labels = list(labels)
        out[id(src)] = (src, frozenset(labels[i] for i in now
                                       if 0 <= i < len(labels)))
    return out


def _dash_sel_restore(held) -> None:
    """Select again, in each held source's rows after the move, the rows
    whose ``index`` label the brush named (WP-32); a row the move dropped
    stays unselected."""
    for src, want in (held or {}).values():
        labels = (getattr(src, "data", None) or {}).get("index")
        if labels is None:
            continue
        src.selected.indices = [i for i, lab in enumerate(labels)
                                if lab in want]


def _dash_session_open(state, doc):
    """Take a slot for *doc*'s session; False when the slots are full
    (WP-30 P1.31a).  Only a document served to a session (one whose
    session context carries Bokeh's session id) takes a slot, and it is
    released once when Bokeh destroys the session; an in-process document
    (the warm-up, a build's trial, a test) has no session to destroy and
    takes none.  Threat: sessions beyond the cap exhausting memory."""
    ctx = getattr(doc, "session_context", None)
    key = getattr(ctx, "id", None) if ctx is not None else None
    if not isinstance(key, str) or not key:
        return True
    if key in state.open:
        return True
    if len(state.open) >= state.cap:
        return False
    state.open[key] = True
    # Run after bokeh serve clears the session's module: no module name.
    doc.on_session_destroyed(
        lambda session_context, _k=key, _rel=_dash_rehome(
            _dash_session_release): _rel(state, _k))
    return True


def _dash_session_release(state, key):
    """Free *key*'s slot; idempotent (WP-30 P1.31a)."""
    state.open.pop(key, None)


def _dash_idle_due(last_active, now, minutes):
    """Whether a session last active at *last_active* is idle at *now*
    (monotonic seconds) under an idle time of *minutes* (0 = never)."""
    return minutes > 0 and now - last_active >= minutes * 60


def _dash_shared_payload(state, spec_b64, data_b64, loader):
    """``(spec, df, meta)`` for one session, decoded once per process
    (WP-30 P1.31a).  The key is the sha256 of the two embedded literals;
    one entry is kept, replaced by a new key.  The shared frame's arrays
    and the qualifier masks are made read-only, and each session gets a
    deep copy of the spec, a shallow copy of the frame and copies of the
    meta's dicts.  In a build's trial (the app's trial flag) and inside Stata
    (``sfi`` imported) nothing is kept.  Threats: a session changing what
    another draws through shared state; a cache that grows."""
    import copy
    import hashlib
    import sys
    if globals().get(_DASH_TRIAL_FLAG, False) or "sfi" in sys.modules:
        return loader()
    h = hashlib.sha256()
    h.update(str(spec_b64).encode("utf-8"))
    h.update(b"\0")
    h.update(str(data_b64).encode("utf-8"))
    key = h.hexdigest()
    if state.payload_key != key or state.payload is None:
        state.payload_key, state.payload = None, None
        spec, df, meta = loader()
        try:
            arrays = [b.values for b in df._mgr.blocks]
        except AttributeError:
            arrays = []
        masks = meta.get("qual_masks") if isinstance(meta, dict) else None
        if isinstance(masks, dict):
            arrays += list(masks.values())
        for arr in arrays:
            flags = getattr(arr, "flags", None)
            if flags is not None and hasattr(flags, "writeable"):
                flags.writeable = False
        state.payload_key, state.payload = key, (spec, df, meta)
    spec, df, meta = state.payload
    return (copy.deepcopy(spec), df.copy(deep=False),
            {k: (dict(v) if isinstance(v, dict) else v)
             for k, v in meta.items()})


def _dash_memo_wrap(fn, name, state, method=False):
    """*fn* memoised in ``state.memo`` (WP-30 P1.31a): results whose arrays
    total at most ``_DASH_MEMO_BYTES`` are kept, least recently used first
    out, stored read-only and handed out as copies, so NaN bit patterns are
    kept and no caller reaches the stored arrays.  Every get and put holds
    ``state.memo_lock``; *fn* runs outside it.  With *method* the first
    argument (the class) is left out of the key.  Inert in a build's trial
    and inside Stata (``sfi`` imported).  Threat: a memo that grows."""
    import copy
    import functools
    import sys
    import numpy as _np

    def _nbytes(v):
        if isinstance(v, _np.ndarray):
            return int(v.nbytes)
        if isinstance(v, dict):
            return 64 + sum(_nbytes(x) for x in v.values())
        if isinstance(v, (tuple, list)):
            return 64 + sum(_nbytes(x) for x in v)
        return 64

    def _frozen(v):
        if isinstance(v, _np.ndarray):
            v.flags.writeable = False
        elif isinstance(v, dict):
            for x in v.values():
                _frozen(x)
        elif isinstance(v, (tuple, list)):
            for x in v:
                _frozen(x)
        return v

    def _thawed(v):
        if isinstance(v, _np.ndarray):
            return v.copy()
        if isinstance(v, dict):
            return {k: _thawed(x) for k, x in v.items()}
        if isinstance(v, tuple):
            return tuple(_thawed(x) for x in v)
        if isinstance(v, list):
            return [_thawed(x) for x in v]
        return copy.deepcopy(v)

    @functools.wraps(fn)
    def _memo(*args, **kwargs):
        if globals().get(_DASH_TRIAL_FLAG, False) or "sfi" in sys.modules:
            return fn(*args, **kwargs)
        key = _dash_memo_key(name, args[1:] if method else args, kwargs)
        if key is None:
            return fn(*args, **kwargs)
        with state.memo_lock:
            hit = state.memo.get(key)
            if hit is not None:
                state.memo.move_to_end(key)
        if hit is not None:
            return _thawed(hit[0])
        result = fn(*args, **kwargs)
        size = _nbytes(result)
        if size <= _DASH_MEMO_BYTES:
            stored = _frozen(_thawed(result))
            with state.memo_lock:
                old = state.memo.pop(key, None)
                if old is not None:
                    state.memo_bytes -= old[1]
                state.memo[key] = (stored, size)
                state.memo_bytes += size
                while state.memo_bytes > _DASH_MEMO_BYTES and state.memo:
                    _k, (_v, _s) = state.memo.popitem(last=False)
                    state.memo_bytes -= _s
        return result

    _memo._dash_memo_of = fn
    return _memo

#: The name the save button gives the PNG of a grid: dashboard.png.  The
#: browser adds the extension from the image's type.  A Stata name may
#: name the PNG of one layout(bs) item instead (the page's
#: dash_save_stem: dash.ado admits at most 22 characters for a graph; 32
#: is Stata's own ceiling for a name, and anything else falls back to
#: this).
_DASH_SAVE_NAME = "dashboard"


def _dash_link_names(link, graph_names):
    """The graphs ``link()`` ties together, by one rule in both modes: the
    names it gives, or every graph when one of them is ``_all``.

    dash.ado takes ``link(_all)`` alone, and refuses it beside other names.
    The saved renderer expanded ``_all`` wherever it stood and the served
    app only when it stood alone, so ``link(_all g2)`` linked every graph
    when saved and none when served (measured 23sep2026).  Names may be
    separated by ``;``, as older specs wrote them.
    """
    return [n for g in _dash_link_groups(link, graph_names) for n in g]


def _dash_widgets_for(target, widgets, owner_of, members=None):
    """The filter widgets that apply to *target* (GAPS2 E2): those whose
    ``exclude()`` does not remove it, tested by :func:`_dash_filter_applies`
    with each widget's own ``_dash_exclude`` list.  The served twin of the
    saved page's per-target ``use`` index list.
    """
    return [w for w in widgets
            if _dash_filter_applies(
                target, getattr(w, "_dash_exclude", []), owner_of, members)]


# ---- A link group's views, after a filter move (served) -----------------------
#
# Every member of a link() group draws from ONE ColumnDataSource.  A member
# that must not draw all of it -- a by() panel, a graph or a layer with its
# own if()/in() -- draws through a CDSView whose IndexFilter holds positions
# in that source (_dash_layer_source).  The served recompute used to write
# each linked graph's and each panel's own filtered rows into the shared
# source in turn, so whichever was written last decided what every linked
# graph showed, and it never recounted a view's positions against the rows
# the source then held: measured 23sep2026 on sysuse auto, link(g1 g2) with
# g1 by(foreign) and a price range of 5000-8000 drew panels of 9 and 0 rows
# and g2 9, where the saved page draws 14, 9 and 23.  The saved page's
# callback (_FILTER_JS) writes the shared source once with the rows every
# filter keeps and rebuilds each view from the rows it owns; these helpers
# do the same when served.

def _dash_view_positions(position_of, members):
    """Where a view's own rows now sit in the source it draws from.

    A view owns a fixed set of rows -- those its graph's qualifier, its by()
    group and its layer's qualifier select from the whole dataset -- and a
    filter move rewrites the source with fewer, so its positions are counted
    again against the rows the source holds now.

    Args:
        position_of: ``{row label: position}`` for the rows the source holds
                     now.
        members:     The row labels the view owns.

    Returns:
        Ascending positions.  An owned row the source no longer holds -- a
        filter dropped it -- is not drawn.
    """
    return sorted(position_of[m] for m in members if m in position_of)


def _dash_refresh_linked(source, frame, views, snapshot=None, pos_of=None,
                         need=None):
    """Write one filter move's rows into a link group's source, once, and
    point every view over it at the rows it owns.

    *frame* is the rows every active filter keeps: the whole dataset masked,
    before any graph's if()/in() or by() group -- those live in the views.
    A graph drawing the source without a view draws all of it.

    The views are written before the data when the source shrinks and after
    it when it grows: the browser applies the changes in order, and a view
    naming a row past its source's end is ignored with an out-of-bounds
    warning in the console.

    Args:
        source:   The shared ColumnDataSource; its ``index`` column is the
                  row labels.
        frame:    The filtered DataFrame, indexed by row label.
        views:    ``_dash_linked_views``' list.
        snapshot: ``{column: values}`` the source held before any move; a
                  column *frame* does not carry is taken from it by row.
        pos_of:   ``{row label: position in snapshot}``.
        need:     The page plan's ``need`` (WP-29 P0.11): a column written
                  from *frame* is blanked on every row it does not flag
                  (``_dash_embed_values``), so a move never sends a cell
                  the page does not hold.
    """
    labels = list(frame.index)
    old_n = len(next(iter(source.data.values()), [])) if source.data else 0
    new_data = {}
    rows = None
    for col in list(source.data):
        if col == "index":
            new_data[col] = labels
        elif col in frame.columns:
            if need is not None and col in need:
                new_data[col] = _dash_column_values(
                    _dash_embed_values(frame[col], need[col]))
            else:
                new_data[col] = _dash_column_values(frame[col])
        else:
            if rows is None:
                at_snap = pos_of or {}
                rows = [at_snap.get(lbl, -1) for lbl in labels]
            orig = (snapshot or {}).get(col, [])
            new_data[col] = [orig[i] if 0 <= i < len(orig) else None
                             for i in rows]
    at = {lbl: i for i, lbl in enumerate(labels)}
    positions = [_dash_view_positions(at, members) for _flt, members in views]

    def _point():
        for (flt, _members), pos in zip(views, positions):
            flt.indices = pos

    if len(labels) < old_n:
        _point()
        source.data = new_data
    else:
        source.data = new_data
        _point()
    # WP-31 C9: weighted markers rescaled to the kept rows.
    _dash_rescale_wsizes(source)


def _dash_own_redrawn_views(figures, redrawn_ids):
    """Give each renderer that draws a REDRAWN source through a view a filter
    of its own, and return those filters by source.

    A linked layer's mapper can draw from a copy of the shared source -- a
    line in its join order, connected's line, a jittered scatter, dropline's
    segments -- and keep the view it was handed.  A filter move redraws the
    copy from the layer's own filtered rows, which are exactly the rows to
    draw, so after one its view selects every row.  The view is often the
    very one a renderer on the shared source draws through (connected's
    markers), whose positions a move recounts for that source, so each
    renderer here gets a copy first: a line exclude() protects, never
    redrawn, then keeps the positions it was drawn with.  Called once,
    before any move.

    Args:
        figures:     The figures, each with ``.renderers``.
        redrawn_ids: ``id()`` of every source the recompute redraws.

    Returns:
        ``{id(source): [IndexFilter, ...]}``.
    """
    out = {}
    for fig in figures:
        for r in getattr(fig, "renderers", []):
            src = getattr(r, "data_source", None)
            if src is None or id(src) not in redrawn_ids:
                continue
            flt = getattr(getattr(r, "view", None), "filter", None)
            if not isinstance(flt, IndexFilter) or flt.indices is None:
                continue
            own = IndexFilter(indices=list(flt.indices))
            r.view = CDSView(filter=own)
            out.setdefault(id(src), []).append(own)
    return out


# ---- An unlinked layer's source, after a filter move (served) ----------------
#
# An unlinked layer draws from a ColumnDataSource of its own rows: the graph's
# qualifier, the by() panel's group, the layer's own if()/in() -- counted over
# the whole dataset at the first draw (_dash_layer_frame) -- and without the
# rows whose plotted variables are missing (_dash_layer_source).  The served
# recompute used to write into it every row the move kept for the graph or
# panel, so a layer's own qualifier was lost at the first move: measured
# 24sep2026 on sysuse auto, `(scatter mpg weight in 40/60) (lfit mpg weight
# in 40/60)' with the dropdown on Foreign drew all 22 foreign cars where
# Stata's `count if foreign == 1 in 40/60' and the saved page give 8.  A
# column the layer derives -- the marker-label text, a colour bin -- was
# taken from the source's snapshot at the ROW LABEL, read as a position, so
# under any qualifier its values belonged to other rows and the column came
# out shorter than the rest (Bokeh: "columns must be of the same length").
# The saved page's callback (_FILTER_JS) filters each source's own snapshot
# by row identity; this does the same when served.

def _dash_refresh_unlinked(source, frame, snapshot):
    """Write one filter move's rows into an unlinked layer's source: the rows
    of its own that *frame* keeps, by identity.

    The rows a source was built with are its ``index`` column (row labels)
    in the snapshot taken before any move; they already carry the layer's
    own if()/in(), counted over the whole dataset once, at the first draw.
    A move keeps those of them that *frame* holds, in the source's own
    order, so a qualifier, a by() panel's group and a dropped missing value
    all survive it.  A column of *frame* is read from *frame*; a column the
    layer derived (the marker-label text, a colour bin) is read from the
    snapshot at the row's own position, so every column keeps one value per
    row.  A source built without row labels (a graph's placeholder) is
    written with *frame*'s rows, as before.

    Args:
        source:   The layer's ColumnDataSource.
        frame:    The rows the move keeps for this source's graph or panel:
                  the dataset masked by every active filter, a by() panel's
                  group and the graph's if()/in(), indexed by row label.
        snapshot: ``{column: values}`` the source held before any move.

    Returns:
        The data written.
    """
    snapshot = snapshot or {}
    ids = snapshot.get("index")
    if ids is None:
        rows, pos = frame, None
    else:
        keep = pd.Index(ids).isin(frame.index)
        pos = [int(p) for p in np.flatnonzero(keep)]
        rows = frame.loc[[ids[p] for p in pos]]
    labels = rows.index.tolist()
    new_data = {}
    for col in list(source.data):
        if col == 'index':
            new_data[col] = labels
        elif col in rows.columns:
            new_data[col] = _dash_column_values(rows[col])
        else:
            orig = snapshot.get(col, [])
            n = len(orig)
            # Without row labels the source is the dataset in order, and a
            # label is its position (the placeholder's case, unchanged).
            at = pos if pos is not None else labels
            new_data[col] = [orig[i] if 0 <= i < n else None for i in at]
    source.data = new_data
    # WP-31 C9: weighted markers rescaled to the kept rows.
    _dash_rescale_wsizes(source)
    return new_data


def _dash_keep_jitter(new_data, snapshot):
    """Keep each kept row's jittered point where the first draw put it.

    A served filter move redraws a jittered scatter through its mapper from
    the kept rows, and ``_apply_jitter`` then drew fresh noise over fewer
    rows -- a narrower range, a shorter draw -- so every kept point moved.
    The saved page keeps a move's rows of the jittered copy by row id and
    moves none (``_FILTER_JS``).  Stata jitters once, when it draws; a
    filter is dash's own, and a point should not wander when it is kept.
    Each ``__dash_xjit``/``__dash_yjit`` column of *new_data* takes the value the
    snapshot held for the same row label; a row the snapshot never held
    keeps its fresh value.

    Args:
        new_data: The redrawn source's ``{column: values}``; changed in
                  place.  Its ``index`` column holds the rows' labels.
        snapshot: ``{column: values}`` the live source held before any move.

    Returns:
        *new_data*.
    """
    snapshot = snapshot or {}
    ids, labels = snapshot.get("index"), new_data.get("index")
    if ids is None or labels is None:
        return new_data
    pos = {}
    for i, lab in enumerate(ids):
        pos.setdefault(lab, i)
    for col in list(new_data):
        if not (col.startswith(_DASH_JITTER_X) or col.startswith(_DASH_JITTER_Y)):
            continue
        orig = snapshot.get(col)
        if orig is None:
            continue
        fresh = list(new_data[col])
        new_data[col] = [
            orig[pos[lab]] if lab in pos and pos[lab] < len(orig) else v
            for lab, v in zip(labels, fresh)]
    # A coded variable's tooltip text (WP-31 G1, _dash_add_code_text) is
    # derived, so a redraw from the frame lacks it: each kept row takes
    # the text the snapshot held for it.
    for col, orig in snapshot.items():
        if not str(col).startswith(_DASH_CODE_TEXT_PREFIX) or col in new_data:
            continue
        new_data[col] = [
            orig[pos[lab]] if lab in pos and pos[lab] < len(orig) else ""
            for lab in labels]
    return new_data


# ---- The dashboard's confidence level ------------------------------------------

def _dash_session_level(build_options, default=_DEFAULT_LEVEL):
    """The dashboard's confidence level: c(level) as dash.ado serialised it.

    A per-plot level() overrides this in ``_resolve_level``; an absent,
    blank, non-numeric or out-of-range value falls back to Stata's factory
    95 with a warning, in BOTH modes.  The served app used to read it,
    unvalidated, for the legend key and not at all for the band -- so a
    served lfitci under `set level 90' drew a 95% band labelled "90% CI".
    """
    raw = str((build_options or {}).get("level", "") or "").strip()
    if not raw:
        return float(default)
    try:
        val = float(raw)
    except ValueError:
        warnings.warn(
            f"dash: could not read the confidence level {raw!r}; "
            f"using {default}.", UserWarning, stacklevel=2)
        return float(default)
    if not (0.0 < val < 100.0):
        warnings.warn(
            f"dash: c(level) of {raw} is outside (0, 100); using {default}.",
            UserWarning, stacklevel=2)
        return float(default)
    return val


def _dash_pc_source(g_df, y1var, x1var, y2var, x2var, label_var="",
                    extra_cols=()):
    """Build the ColumnDataSource for one paired-coordinate layer.

    All four variables are required; a row missing its first point draws
    nothing, and one missing only its second is left to the mapper.  De-duplicated, because
    ``pcspike y x y x`` is a legal command and ``g_df[[c, c, c, c]]`` is not
    a legal selection -- the branch that forgot this crashed the served app.

    ``label_var`` is the layer's ``mlabel()`` column (WP-22: pccapsym labels
    its first coordinate).  It is carried when the data has it, so a served
    label is drawn where the saved page draws it, and it never decides
    which rows survive: a missing label is not a missing observation.
    ``extra_cols`` -- the variables ``hover()`` names -- ride along the
    same way, as ``_dash_range_source`` carries them, so the tooltip can
    read them.

    Returns ``(source, ok)``.
    """
    if not (y1var and x1var and y2var and x2var):
        return None, False
    names = [y1var, x1var, y2var, x2var]
    if not all(v in g_df.columns for v in names):
        return None, False
    cols = list(dict.fromkeys(names))
    keep = _dash_with_codes(dict.fromkeys(
        cols + [c for c in [label_var] + list(extra_cols)
                if c and c in g_df.columns]), g_df.columns)
    # WP-47 basic:PT-15: a row is dropped for a missing FIRST point only;
    # each mapper drops what it cannot draw (pcspike and the arrows a row
    # missing either point, as twoway does), and pcscatter and pccapsym
    # keep the first point's marker and label (H01, H02), as on the saved
    # page.
    return ColumnDataSource(g_df[keep].dropna(
        subset=list(dict.fromkeys([y1var, x1var])))), True
#: A join-order column's whole name, as dash.ado writes it.
_DASH_SORT_NAME_RE = re.compile(re.escape(_DASH_RP) + r"s[1-9][0-9]{0,4}\Z")


#: WP-33 33-07: a split column's name, ``__dashm<k>`` (DECISIONS A-23).
_DASH_FRAME_COL_RE = re.compile(re.escape(_DASH_RP) + r"m[1-9][0-9]{0,3}\Z")


def _dash_layer_frame(dataset, frame, if_expr, in_expr, where="", qual=None):
    """The rows of *frame* that a qualifier selects, ``in`` counted over
    *dataset*.

    Stata's ``in N/M`` names observations: positions in the data dash
    exported (*dataset*), never positions in *frame*, which may arrive
    already narrowed -- by the graph's own qualifier, a by() panel or a
    filter move.  twoway agrees, measured 23sep2026:
    ``twoway (scatter mpg weight in 1/30) (line mpg weight) in 11/50``
    draws auto's observations 11-30 in the scatter (20 of them) and 11-50
    in the line.  The served app applied a layer's ``in`` to the graph's
    rows by position, so the scatter drew the graph's first thirty rows;
    the saved renderer masks by row identity and always drew 11-30.

    The ``if`` is read on *frame*, where it means the same thing; the
    ``in`` selects rows of *dataset* by position, and *frame* keeps those
    of them it holds, by index -- every frame either renderer hands on is a
    slice of the dataset and keeps its index.

    Args:
        dataset:  The whole dataset, in its exported order.
        frame:    The rows to restrict: a slice of *dataset*.
        if_expr:  Stata ``if`` expression, or "".
        in_expr:  Stata ``in`` range as ``"N/M"``, or "".
        where:    Short phrase naming the caller, for the warning text.
        qual:     The qualifier column's mask (``_dash_qualified_frame``):
                  Stata counted the ``in`` over the exported data when it
                  filled the column, so the mask is all there is to apply.

    Returns:
        A (possibly smaller) DataFrame, a slice of *frame*.
    """
    if qual is not None:
        return _dash_qualified_frame(frame, "", "", where, copy=False,
                                     qual=qual)
    out = _dash_qualified_frame(frame, if_expr, "", where, copy=False)
    if (in_expr or "").strip():
        rows = _dash_qualified_frame(dataset, "", in_expr, where, copy=False)
        out = out[out.index.isin(rows.index)]
    return out


def _dash_relabel(obj, old, new):
    """*obj* with every pandas Series in it -- itself, or nested in dicts
    and lists -- given the labels *new* in place of *old*, row for row
    (WP-29 P0.11).  Anything else is returned unchanged.

    Raises:
        ValueError: a Series is not indexed exactly like *old*, so
            re-pairing it by position would mix rows.
    """
    if isinstance(obj, pd.Series):
        if not obj.index.equals(old):
            raise ValueError("dash: a row map is not indexed like the data.")
        return obj.set_axis(new)
    if isinstance(obj, dict):
        return {k: _dash_relabel(v, old, new) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_dash_relabel(v, old, new) for v in obj]
    return obj


def _dash_app_note_hook():
    """Print this process's dash notes once each, as twoway prints notes.

    Installed by the served app only when it owns its process -- run as
    ``python app.py``, as ``dash serve``'s child, or under ``bokeh serve``
    -- and never under a build's trial or in a process that imports the
    app (WP-30 P1.26b).  A ``UserWarning`` whose text starts ``dash: ``
    (or ``dash_render``, ``dash scheme``, ``dash kpi``, ``dash build``,
    ``dash serve``) goes through :func:`_dash_emit_note` -- one
    ``(note:  dash: ...)`` line on stderr, braces kept and controls
    replaced -- once per process, at most 1,000 texts; any other warning
    goes to the previous ``warnings.showwarning`` unchanged.  An
    ``"always"`` filter for those texts goes first, so ``PYTHONWARNINGS=
    error`` cannot make a note fail a session and the registry cannot hide
    a repeat raised from another module.

    The texts said live in ``sys.modules["_dash_app_notes"]``, because
    ``bokeh serve`` runs the app in a fresh module per session.  Calling it
    again is a no-op while the hook is in place, and re-installs it with
    the same texts after a ``catch_warnings`` block restored the previous
    one.  Returns that holder.
    """
    import re
    import sys
    import types
    import warnings
    pat = r"dash(?:_render| scheme| kpi| build| serve| twoway#[0-9]+)?: "
    holder = sys.modules.get("_dash_app_notes")
    if not (isinstance(holder, types.ModuleType)
            and isinstance(getattr(holder, "said", None), set)):
        holder = types.ModuleType("_dash_app_notes")
        holder.said = set()
        sys.modules["_dash_app_notes"] = holder
    if getattr(warnings.showwarning, "_dash_app_note_hook", False) is True:
        return holder
    said = holder.said
    orig = warnings.showwarning

    def _show(message, category, filename, lineno, file=None, line=None):
        text = str(message)
        if (isinstance(category, type) and issubclass(category, UserWarning)
                and re.match(pat, text)):
            if text not in said and len(said) < 1000:
                said.add(text)
                _dash_emit_note(text)
            return
        orig(message, category, filename, lineno, file, line)

    # In the process past this module (bokeh serve clears it).
    _show = _dash_rehome(_show)
    _show._dash_app_note_hook = True
    warnings.showwarning = _show
    warnings.filterwarnings("always", message=pat, category=UserWarning)
    return holder


# ===========================================================================
# ServerAppBuilder — generates a standalone Bokeh Server app .py file
# ===========================================================================

#: The source text of each object ServerAppBuilder copies into an app,
#: keyed by ``id(obj)``: ``(obj, stamp, text)``, where *stamp* is the
#: ``(path, st_mtime_ns, st_size)`` of the file the text was read from
#: (``_dash_source_of``).
_DASH_SOURCE_CACHE: dict = {}


def _dash_source_file_of(obj):
    """``inspect.getsourcefile(obj)``; for a class, the file its first own
    function was compiled from.

    A class's module is dash_render.py, which holds the guard and the
    loader alone (ARCH-7): the class's text is in the part that defines
    it, and that is the file its functions name.  A class with no function
    of its own (an exception class) is looked for in each part's text; one
    no part holds, as ``inspect`` looks.
    """
    import inspect as _inspect
    import linecache as _linecache

    if _inspect.isclass(obj):
        for v in vars(obj).values():
            f = v
            if isinstance(f, (staticmethod, classmethod)):
                f = f.__func__
            elif isinstance(f, property):
                f = f.fget
            code = getattr(f, "__code__", None)
            if code is not None and getattr(f, "__qualname__", "").startswith(
                    obj.__qualname__ + "."):
                return code.co_filename
        hit = _DASH_CLASS_FILES.get(id(obj))
        if hit is not None and hit[0] is obj:
            return hit[1]
        head = re.compile(r"class\s+%s\b" % re.escape(obj.__name__))
        try:
            paths = _dash_render_files()
        except NameError:
            paths = ()
        for path in paths:
            _linecache.checkcache(path)
            if any(head.match(line) for line in _linecache.getlines(path)):
                # found once per class: the search reads every part
                _DASH_CLASS_FILES[id(obj)] = (obj, path)
                return path
    return _inspect.getsourcefile(obj)


#: ``_dash_source_file_of``'s finds for classes with no function of their
#: own: id(class) -> (class, path).  The class is held, so its id is its.
_DASH_CLASS_FILES: dict = {}


def _dash_class_source(cls, path) -> str:
    """The text of the top-level class *cls* in the file *path*: what
    ``inspect.getsource(cls)`` returned while the class's module was the
    file that held it (its block, from the ``class`` line).

    Raises:
        OSError: *path* holds no such class.
    """
    import inspect as _inspect
    import linecache as _linecache

    _linecache.checkcache(path)
    lines = _linecache.getlines(path)
    head = re.compile(r"class\s+%s\b" % re.escape(cls.__name__))
    for i, line in enumerate(lines):
        if head.match(line):
            return "".join(_inspect.getblock(lines[i:]))
    raise OSError("could not find class definition")


def _dash_source_of(obj) -> str:
    """``inspect.getsource(obj)``, read once per object and file version.

    Two objects are read otherwise, since the renderer is this file's
    parts (ARCH-7): the module itself, whose text is that of dash_render.py
    and its parts joined (_dash_render_source), and a class, whose text is
    in the part that defines it (_dash_class_source).

    ``ServerAppBuilder`` copies about 410 functions, three classes and a
    slice of this module's own text into every app it writes, and reading
    them through ``inspect.getsource`` -- which tokenizes the file to find
    each block -- was two thirds of a build: 0.11 of 0.166 s, measured
    07oct2026, paid by every ``dash build, server`` and ``dash serve``.

    The text is read again whenever it could differ.  An entry holds the
    object itself, so its id cannot pass to another object while the entry
    lives; a function a test replaces, or one a reload of this module
    defines, is a new object and is read anew (a reload also empties this
    cache, which is rebound with the module).  The stamp is the file's
    path, size and modification time -- what ``linecache``, and so
    ``inspect``, checks -- so a file edited on disk is read again too, as
    ``inspect.getsource`` itself would read it.  An object whose file cannot
    be found is not cached: ``inspect.getsource`` answers, or raises, as it
    always did.
    """
    import inspect as _inspect

    whole = (_inspect.ismodule(obj)
             and callable(vars(obj).get("_dash_render_stamp")))
    path = None
    sourceless = False
    try:
        if whole and not all(p.endswith(".py")
                             for p in obj._dash_render_files()):
            # a part kept as its compiled file alone (WP-32)
            sourceless, stamp = True, None
        elif whole:
            stamp = obj._dash_render_stamp()
        else:
            path = _dash_source_file_of(obj)
            st = os.stat(path) if path else None
            stamp = ((path, st.st_mtime_ns, st.st_size)
                     if st is not None else None)
    except (OSError, TypeError):
        stamp = None
    if stamp is None:
        try:
            if sourceless:
                raise OSError("source code not available")
            return _inspect.getsource(obj)
        except OSError:
            # WP-32 (BUGS.md "A renderer without its source file cannot
            # write a served app"): inside an app build, an object of a
            # renderer imported without its .py is written as a stub
            # bound to its compiled code.
            sink = _DASH_STUB_SINK.get()
            if sink is None:
                raise
            return _dash_stub_source(obj, sink)
    hit = _DASH_SOURCE_CACHE.get(id(obj))
    if hit is not None and hit[0] is obj and hit[1] == stamp:
        return hit[2]
    if whole:
        text = obj._dash_render_source()
    elif _inspect.isclass(obj):
        text = _dash_class_source(obj, path)
    else:
        text = _inspect.getsource(obj)
    _DASH_SOURCE_CACHE[id(obj)] = (obj, stamp, text)
    return text


def _dash_source_lines_of(obj) -> "list[str]":
    """``_dash_source_of(obj).splitlines()``, split once per text.

    ``_shared_stat_lines`` slices ``_KERNELS`` out of this module's whole
    text, twice per app build; splitting the 3 MB text was a fifth of a
    build.  The split is kept with the text it came from and reused only
    while ``_dash_source_of`` hands back that same text object, so a text
    read anew is split anew.  Returns a new list each call.
    """
    text = _dash_source_of(obj)
    hit = _DASH_SOURCE_LINES.get(id(obj))
    if hit is None or hit[0] is not text:
        hit = (text, tuple(text.splitlines()))
        _DASH_SOURCE_LINES[id(obj)] = hit
    return list(hit[1])


def _dash_copied_lines(obj) -> "list[str]":
    """``textwrap.dedent(_dash_source_of(obj)).rstrip("\\n").split("\\n")``,
    worked out once per text: the lines ``ServerAppBuilder`` copies for a
    function into every app.  Dedenting the 840 or so copied texts was a
    sixth of a build (02nov2026).  As ``_dash_source_lines_of``, the lines
    are reused only while ``_dash_source_of`` hands back the same text
    object.  Returns a new list each call."""
    import textwrap as _textwrap
    text = _dash_source_of(obj)
    hit = _DASH_COPIED_LINES.get(id(obj))
    if hit is None or hit[0] is not text:
        hit = (text, tuple(_textwrap.dedent(text).rstrip("\n").split("\n")))
        _DASH_COPIED_LINES[id(obj)] = hit
    return list(hit[1])


#: ``_dash_copied_lines``' texts: id(obj) -> (text, lines).
_DASH_COPIED_LINES: dict = {}


#: ``_dash_source_lines_of``'s splits: id(obj) -> (text, lines).
_DASH_SOURCE_LINES: dict = {}


#: The stubs' compiled code an app build collects while it is written from
#: a renderer with no source file (``_dash_stub_source``); None outside a
#: build, so ``_dash_source_of`` raises as ``inspect.getsource`` does.  A
#: context variable: each build, in whatever thread, has its own.
_DASH_STUB_SINK = contextvars.ContextVar("_DASH_STUB_SINK", default=None)


def _dash_code_names(code) -> "set[str]":
    """Every global name *code* and the code nested in it read."""
    import types as _types
    names = set(code.co_names)
    for c in code.co_consts:
        if isinstance(c, _types.CodeType):
            names |= _dash_code_names(c)
    return names


def _dash_stub_source(obj, sink) -> str:
    """The app text for *obj* when the renderer has no source file (WP-32).

    *obj* is what the app builder copies: a function (a staticmethod's,
    as read through its class), a class, or this module, from which the
    builder slices ``_KERNELS``.  A function is written as ``name =
    _dash_stub_fn(key)`` and a class as ``Name = _dash_stub_class(key)``,
    each followed by a comment naming the globals its code reads (the
    builder's scan for the constants a copy needs reads the text); the
    module as ``_KERNELS``'s assignment of stubs.  *sink* collects, by
    key, ``("fn", code, defaults, kwdefaults)`` or ``("class", body code,
    base names)``: a class's body is the code object the module's own code
    runs for its ``class`` statement, read from the compiled module.  A
    key holds ``/`` where the qualified name holds ``.``, so the builder's
    ``GlyphMapper._`` rewrite of a staticmethod's text leaves it whole.
    ``_dash_stub_prelude`` writes the code the stubs bind.  Raises OSError
    for an object that cannot be written so.
    """
    import types as _types

    def names_of(code):
        return " ".join(sorted(_dash_code_names(code)))

    def fn_entry(f, key):
        code = getattr(f, "__code__", None)
        if code is None or getattr(f, "__wrapped__", None) is not None:
            raise OSError("dash: %s has no source file and cannot be "
                          "written into a served app" % key)
        sink[key] = ("fn", code, f.__defaults__, f.__kwdefaults__)
        return code

    if isinstance(obj, _types.ModuleType):
        lines = ["_KERNELS: dict = {"]
        for k, (support, f) in obj._KERNELS.items():
            key = "_KERNELS/%s" % k
            code = fn_entry(f, key)
            lines.append("    %r: (float(%r), _dash_stub_fn(%r)),  # names: %s"
                         % (k, repr(float(support)), key, names_of(code)))
        lines.append("}")
        return "\n".join(lines) + "\n"
    key = str(getattr(obj, "__qualname__", "")).replace(".", "/")
    if isinstance(obj, type):
        import sys as _sys
        mod = _sys.modules.get(obj.__module__)
        loader = getattr(mod, "__loader__", None)
        top = loader.get_code(mod.__name__) if loader is not None else None
        body = next((c for c in (top.co_consts if top is not None else ())
                     if isinstance(c, _types.CodeType)
                     and c.co_qualname == obj.__qualname__), None)
        if body is None:
            raise OSError("dash: class %s has no source file and its "
                          "compiled body was not found" % obj.__qualname__)
        sink[key] = ("class", body, tuple(b.__name__ for b in obj.__bases__))
        return "%s = _dash_stub_class(%r)  # names: %s\n" % (
            obj.__name__, key, names_of(body))
    code = fn_entry(obj, key)
    return "%s = _dash_stub_fn(%r)  # names: %s\n" % (
        obj.__name__, key, names_of(code))


def _dash_stub_prelude(sink) -> "list[str]":
    """The app lines that define what ``_dash_stub_source``'s stubs bind
    (WP-32): the collected code, marshalled, zlib-compressed and base64
    encoded, and ``_dash_stub_fn`` and ``_dash_stub_class``, which make
    each function and class anew with the app's own globals, as its copied
    text would be.  Compiled code runs only on the Python version that
    compiled it, so the app first checks that it is that one
    (``_DASH_STUB_PYTHON``) and says so in one line when it is not."""
    import base64 as _b64
    import marshal as _marshal
    import zlib as _zlib
    try:
        blob = _b64.b64encode(_zlib.compress(_marshal.dumps(dict(sink)), 9))
    except ValueError as e:
        raise OSError("dash: the renderer has no source file and a default "
                      "value of a copied function cannot be written into "
                      "the served app (%s)" % e) from None
    import sys as _sys
    blob = blob.decode("ascii")
    ver = tuple(_sys.version_info[:2])
    return [
        "# ---- Compiled code (WP-32) ----",
        "#",
        "# This app was written by a dash_render installed without its",
        "# source file, so each function and class copied from it is a",
        "# stub bound to its compiled code, which runs only on the Python",
        "# version that compiled it.",
        "_DASH_STUB_PYTHON = %r" % (ver,),
        "if tuple(__import__('sys').version_info[:2]) != _DASH_STUB_PYTHON:",
        "    raise SystemExit('dash: this served app was written by a dash "
        "installed without dash_render.py and runs only under Python "
        "%d.%d; reinstall dash and write it again.' % _DASH_STUB_PYTHON)",
        "import base64 as _dash_stub_b64",
        "import builtins as _dash_stub_builtins",
        "import marshal as _dash_stub_marshal",
        "import types as _dash_stub_types",
        "import zlib as _dash_stub_zlib",
        "_DASH_STUBS = _dash_stub_marshal.loads(_dash_stub_zlib.decompress(",
        "    _dash_stub_b64.b64decode(",
    ] + ["        %r" % blob[i:i + 76] for i in range(0, len(blob), 76)] + [
        "    )))",
        "",
        "",
        "def _dash_stub_fn(key):",
        "    _kind, code, defaults, kwdefaults = _DASH_STUBS[key]",
        "    f = _dash_stub_types.FunctionType(code, globals(), code.co_name,",
        "                                      defaults)",
        "    if kwdefaults:",
        "        f.__kwdefaults__ = dict(kwdefaults)",
        "    f.__qualname__ = code.co_qualname",
        "    return f",
        "",
        "",
        "def _dash_stub_class(key):",
        "    _kind, body, bases = _DASH_STUBS[key]",
        "    g = globals()",
        "    return _dash_stub_builtins.__build_class__(",
        "        _dash_stub_types.FunctionType(body, g, body.co_name),",
        "        body.co_name,",
        "        *[g[b] if b in g else getattr(_dash_stub_builtins, b)",
        "          for b in bases])",
        "",
    ]


def _dash_trial_render(source):
    """Draw the generated app once in this process; raise its notes.

    ``dash build, server`` printed none of the notes ``dash build`` prints
    for the same graphs, because the served app decides them when a
    session draws, in a process whose output never reached Stata (WP-30
    P1.26b, A83).  This runs *source* -- the text ``build`` generated and
    wrote, never user text; user values travel inside it as base64 data --
    under ``_DASH_TRIAL`` in a ``_dash_trial_app`` namespace, so the
    module's own ``make_document(curdoc())`` is the one drawing, into a
    throwaway document Bokeh's ``patch_curdoc`` supplies.  Its dash notes
    are re-raised here, in order, so the caller's scope prints them.  A
    trial that fails is one note, and the app stays written (A85).

    Threats (rule 1): no server starts (the module is never ``__main__``);
    no hook, logger filter or root is left in the building process
    (``_DASH_TRIAL``, ``catch_warnings``, the patched document); every
    exception is caught inside the ``patch_curdoc`` block, which has no
    ``try``/``finally`` of its own, or every later ``curdoc()`` of the
    session would raise; the failure text is cut to 300 characters.
    Returns the notes raised, the failure note last.
    """
    import re
    import warnings
    from bokeh.document import Document
    from bokeh.io.doc import patch_curdoc
    pat = re.compile(r"dash(?:_render| scheme| kpi| build| serve| twoway#[0-9]+)?: ")
    ns = {"__name__": "_dash_trial_app", "_DASH_TRIAL": True}
    rec = []
    failure = stop = None
    doc = Document()
    with patch_curdoc(doc):
        try:
            code = compile(source, "<dash served app>", "exec")
            with warnings.catch_warnings(record=True) as rec:
                warnings.simplefilter("always")
                exec(code, ns)
        except Exception as exc:
            failure = (
                "dash: the served app could not draw this dashboard when "
                "dash build tried it (%s: %s); the app was written, and its "
                "sessions may fail the same way."
                % (type(exc).__name__, " ".join(str(exc).split())[:300]))
        except BaseException as exc:
            stop = exc
        finally:
            ns.clear()
    del doc
    if stop is not None:
        raise stop
    notes = [str(w.message) for w in (rec or ())
             if issubclass(w.category, UserWarning)
             and pat.match(str(w.message))]
    if failure is not None:
        notes.append(failure)
    for n in notes:
        warnings.warn(n, UserWarning, stacklevel=2)
    return notes


_DASH_USED_RE = re.compile(r"\b_[A-Z][A-Z0-9_]*\b")
_DASH_ASSIGNED_RE = re.compile(
    r"^([A-Za-z_][A-Za-z0-9_]*)\s*(?::[^=\n]+)?=", re.MULTILINE)
#: A text whose last line is a bare name: the assignment regex's ``\s*``
#: could carry it into the next text, so its lines are scanned joined.
_DASH_OPEN_NAME_RE = re.compile(r"(?m)^[A-Za-z_][A-Za-z0-9_]*\s*\Z")
#: text -> (names used, names assigned, whether it ends in a bare name).
_DASH_SCAN_CACHE: dict = {}


def _dash_scan_constants(lines):
    """``(used, assigned)``: the ``_UPPERCASE`` names ``"\\n".join(lines)``
    uses and the names it assigns at the start of a line, as
    ``ServerAppBuilder._supply_missing_constants`` finds them.  A generated
    app is about 55,000 lines, nearly all the same from one build to the
    next, and the two regexes over its 3 MB were three fifths of a build;
    each line's names are kept, and the whole text is scanned only when a
    line ends in a bare name, where an assignment could span lines."""
    used, assigned = set(), set()
    for text in lines:
        hit = _DASH_SCAN_CACHE.get(text)
        if hit is None:
            hit = (frozenset(_DASH_USED_RE.findall(text)),
                   frozenset(_DASH_ASSIGNED_RE.findall(text)),
                   _DASH_OPEN_NAME_RE.search(text) is not None)
            if len(_DASH_SCAN_CACHE) >= 200000:
                _DASH_SCAN_CACHE.clear()
            _DASH_SCAN_CACHE[text] = hit
        if hit[2]:
            src = "\n".join(lines)
            return (set(_DASH_USED_RE.findall(src)),
                    set(_DASH_ASSIGNED_RE.findall(src)))
        used |= hit[0]
        assigned |= hit[1]
    return used, assigned


class ServerAppBuilder:
    """Generates a self-contained Bokeh Server application Python source file.

    Unlike ``DashRenderer`` (which produces a standalone HTML file with
    ``CustomJS`` callbacks), ``ServerAppBuilder`` produces a ``.py`` file
    that:

    * Embeds all data as base64-encoded JSON — no external file dependencies
      at run time.
    * Uses Python ``on_change`` callbacks for filter widgets and brush
      selection, enabling true dynamic recomputation of aggregated plots
      (every computed layer) and KPI statistics.
    * Is run by ``dash serve`` through ``python <app.py>`` (``bokeh serve
      <app.py>`` also works).

    Security notes
    --------------
    * All user-supplied strings (title, KPI labels, variable names in Div
      text) are passed through ``html.escape()`` before being embedded in
      the generated Python file's string literals.
    * The entire data payload is base64-encoded, preventing any special
      characters in data values (quotes, backslashes, newlines) from
      breaking the generated file's syntax.
    * ``allow_websocket_origin`` is restricted to ``['localhost:{port}']``.
    """

    def __new__(cls, *args, **kwargs):
        # WP-35 DT-19: as DashRenderer, the module of the spec's prefix.
        alt = _dash_class_for(
            cls, args[0] if args else kwargs.get("spec_path"))
        if alt is not None:
            obj = object.__new__(alt)
            obj.__init__(*args, **kwargs)
            return obj
        return object.__new__(cls)

    def __init__(self, spec_path: str, data_path: str) -> None:
        """Load and parse spec and data files.

        Args:
            spec_path:  Path to the master specification JSON.
            data_path:  Path to the jsonio data JSON.
        """
        with open(spec_path, "r", encoding="utf-8") as f:
            self.spec: dict = json.load(f)
        _dash_own_prefix(self.spec)
        # The ado-path schemes are looked for along (WP-30 P1.25b), read
        # and dropped before the spec is embedded: the app receives scheme
        # properties, never a directory name.
        _bo = self.spec.get("build_options")
        self._scheme_dirs: "tuple[str, ...]" = _dash_scheme_dirs_of(
            _bo if isinstance(_bo, dict) else {})
        # WP-31 E10 (A24): the style rows embedded at registration, and
        # those this build reads itself, travel into the app as data.
        self._style_rows_emb: dict = _dash_style_rows_of(
            _bo if isinstance(_bo, dict) else {})
        self._stata_props_emb: dict = _dash_stata_props_of(
            _bo if isinstance(_bo, dict) else {})
        if isinstance(_bo, dict):
            _bo.pop("scheme_dirs", None)
            _bo.pop("_style_rows", None)
            _bo.pop("_stata_props", None)
            _dash_style_archive_note(_bo)
        # Each function layer's stored points onto its plot (WP-29 P0.6),
        # before the spec is capped and embedded: the app draws them.
        self.spec = _dash_attach_function_points(self.spec)
        # Image panels read here, before the spec is embedded: the app
        # draws their data addresses and reads no file (WP-33 33-06).
        if "images" in self.spec:
            self.spec["images"] = _dash_resolve_images(self.spec.get("images"))

        with open(data_path, "r", encoding="utf-8") as f:
            self._raw_data_str: str = f.read()

        # The resource limits (WP-19), and the spec held to the graph and
        # plot limits BEFORE it is embedded: the app draws what it is given.
        self.limits: dict = _dash_limits(self.spec.get("build_options", {}))
        self.spec = _dash_cap_spec(self.spec, self.limits)
        # A lone second axis drawn as the first, as the saved renderer
        # draws it (_dash_lone_second_axes), before the spec is embedded.
        self.spec = _dash_route_axis_titles(self.spec)
        # WP-31 D10c: econ, stata7 and rescale as the options they draw.
        self.spec = _dash_bystyle_route(self.spec)
        self.spec = _dash_route_axis_options(self.spec)
        self.spec = _dash_lone_second_axes(self.spec)
        # The data parsed, and as the saved renderer loads it -- each made
        # only if a build-time check needs it (see _data and _frame), and
        # dropped when the build is written.
        self._data_cache = None
        self._frame_cache = None

        self._spec_str: str = json.dumps(self.spec)

        # The same scheme the standalone renderer would resolve, from the
        # same function.  This builder used to consult neither `scheme' nor
        # `theme': `grep scheme' over a generated app returned nothing, and
        # every plot came out Bokeh's default blue no matter what the user
        # had set -- in their session or on the command.
        # The requested name is kept as well as the resolved one.  When
        # resolution falls back, `self.scheme.name' is the literal "s2color"
        # (SchemeParser.fallback sets it), so a message built from it would
        # tell the user they got what they asked for.  Only this string can
        # name what they did NOT get.
        self.scheme_requested: str = _resolve_scheme_name(
            self.spec, self._scheme_dirs)
        self.scheme: SchemeParser = SchemeParser.resolve_or_fallback(
            self.scheme_requested, "the dashboard",
            ado_dirs=self._scheme_dirs,
        )
        if self._style_rows_emb:
            self.scheme.__dict__["_embedded_style_rows"] = \
                self._style_rows_emb
        _dash_apply_stata_props(
            self.scheme, self._stata_props_emb.get(self.scheme_requested))
        self._resolve_graph_schemes()
        _own = _dash_style_rows_of({"_style_rows": (
            SchemeParser.style_rows_for_spec(self.spec, self._scheme_dirs)
            if self._scheme_dirs else {})})
        self._style_rows_app: dict = dict(_own)
        self._style_rows_app.update(self._style_rows_emb)

    def _resolve_graph_schemes(self) -> None:
        """Each graph's own ``scheme()``, by the saved renderer's rule
        (``_dash_scheme_choice``, as ``DashRenderer._make_figure`` names
        it), into ``self.graph_schemes``: one parser per distinct name that
        is not the dashboard's, parsed once, so its notes print once
        (WP-30 P1.25.6).  ``_glyph_layer_lines`` writes their properties
        into the app."""
        self.graph_schemes: "dict[str, SchemeParser]" = {}
        cache: "dict[str, SchemeParser]" = {
            self.scheme_requested: self.scheme}
        for g in self.spec.get("graphs", []) or []:
            if not isinstance(g, dict):
                continue
            go = g.get("graph_options") or {}
            if not isinstance(go, dict):
                continue
            raw = str(go.get("scheme", "") or "").strip()
            if not raw or raw in self.graph_schemes:
                continue
            choice = _dash_scheme_choice(raw, "graph", self._scheme_dirs)
            parser = cache.get(choice)
            if parser is None:
                parser = SchemeParser.resolve_or_fallback(
                    choice, f"graph {go.get('name', '') or '(unnamed)'}",
                    ado_dirs=self._scheme_dirs)
                if self._style_rows_emb:
                    parser.__dict__["_embedded_style_rows"] = \
                        self._style_rows_emb
                _dash_apply_stata_props(
                    parser, getattr(self, "_stata_props_emb", {}).get(choice))
                cache[choice] = parser
            if parser is not self.scheme:
                self.graph_schemes[raw] = parser

    def _glyph_layer_lines(self) -> "list[str]":
        """Emit the renderer's own glyph layer into the app, verbatim.

        S15-03. The generated app used to carry 46 hand-written ``ptype``
        branches that re-implemented what ``GlyphMapper``'s 39 ``map_*``
        methods already do. They drifted, repeatedly and silently: served
        scatters at alpha 0.7 where the scheme says 0.8, areas at 0.4 against
        1.0, bars outlined white, a served ``lpolyci`` that drew no band at
        all. Each was found by measurement after the fact.

        So the app gets ONE implementation -- this one, copied by
        ``inspect.getsource`` as the statistical helpers already are -- and
        the branches call into it.

        The app stays self-contained, which ``dash.sthlp`` promises in three
        places: nothing is imported from the package, the classes are written
        into the file, and the scheme arrives as a property dict rather than
        as a ``.scheme`` file the app would have to find on disk.

        Returns:
            The lines to write, in dependency order.
        """
        import sys as _sys

        _mod = _sys.modules[__name__]
        out: "list[str]" = [
            "",
            "# ---- The glyph layer, copied verbatim from dash_render.py ----",
            "#",
            "# inspect.getsource, not a transcription: the standalone renderer",
            "# and this file run the SAME map_* methods, so a change to one",
            "# cannot land without the other. S15-03.",
            "",
            "# SchemeParser resolves its bundled dash-<name>.scheme files relative",
            "# to __file__. This app is normally imported, and __file__ is",
            "# then set -- but it is also exec()'d, by tests and by anything",
            "# that reads the source and runs it, and there __file__ does not",
            "# exist and the class body raises on definition. The scheme",
            "# arrives below as a property dict, so the directory is never",
            "# read; this only lets the class be defined.",
            "if '__file__' not in globals():",
            "    __file__ = '<dash server app>'",
            "",
        ]

        # Constants these classes reference that are not already written out
        # by _shared_stat_lines and are not modules the app imports.
        _already = set(self._shared_stat_lines())
        # The names those lines assign ("NAME = ..."), so each constant
        # below is looked up once, not against every line (the scan was a
        # tenth of a build).
        _already_names = {_l.partition(" =")[0] for _l in _already
                          if " =" in _l}
        for _name in ("_TEXTBOX_SUBOPTS", "_TEXTBOX_SUBOPT_RE",
                      # _dash_route_axis_titles' axis-number rule (P0.5).
                      "_DASH_AXIS_NUM_RE",
                      "_COLORVAR_LEGEND_NAME", "_KDE_BANDWIDTH_RULE",
                      # _dash_layer_all_missing's plain types (WP-32).
                      "_DASH_PLAIN_TYPES", "_DASH_LAYER_VAR_KEYS",
                      "_FP_GRID_MAX", "_MAX_MBANDS",
                      "_MAX_EXPR_CHARS", "_FN_EXPR_MAX_NEST",
                      # _IF_EXPR_ALLOWED_NODES is deliberately absent: it is
                      # a frozenset of AST CLASSES, and repr() of a class is
                      # not source. It is written out by name below.
                      "_IF_EXPR_SAFE_NAMES",
                      # _dash_legend_entries' own type tables.
                      "_DASH_FIT_TYPES", "_DASH_CI_TYPES",
                      "_DASH_FIT_KEYS",
                      "_DASH_DATE_VALUED_STATS",
                      # _dash_parse_by's own tables; the regex is written
                      # out as re.compile(pattern, flags) below.
                      "_DASH_UNSAFE_BY", "_DASH_BY_SUPPORTED",
                      "_NONSELECTION_ALPHA", "_ROW_ID_COLUMN",
                      # The columns a stand-in for a page object carries
                      # for the page's own functions (ARCH-4 option B).
                      "_DASH_SI_POS", "_DASH_SI_RID", "_DASH_SI_PIN",
                      "_DASH_SI_ORDER", "_DASH_SI_INC",
                      # GlyphMapper._dot_fill's cap on a dot layer's dots
                      # (WP-31 B5b).
                      "_DASH_DOTS_MAX",
                      # A zscale(log) line's stepped key bins (WP-32).
                      "_DASH_LOG_STEP_BINS",
                      # The __dash-prefixed column names GlyphMapper reads
                      # (G1, WP-28): the pc row identity, the marker-label
                      # columns and the jitter columns, and the suffix the
                      # literal-label columns share.
                      "_DASH_PC_ROW_COLUMN", "_DASH_MLABEL_PREFIX",
                      # D80 batch 6: an unsorted rarea's outline columns.
                      "_DASH_RAREA_OUTLINE_COLS",
                      "_DASH_MLABEL_VALUES", "_DASH_MLABEL_X",
                      "_DASH_MLABEL_Y", "_DASH_JITTER_X", "_DASH_JITTER_Y",
                      "_DASH_CVAR_PREFIX",
                      # WP-47 MS-15: the marker-label glyphs' tag and
                      # their in-frame filter.
                      "_DASH_MLABEL_TAG", "_DASH_MLABEL_IN_FRAME_JS",
                      "_DASH_LABEL_SUFFIX",
                      # The plot-type categories.  The app used to carry its
                      # own copies inside an if/elif chain, which is how the
                      # two modes came to disagree about which types exist.
                      "_DASH_RANGE_TYPES", "_DASH_UNIVARIATE_TYPES",
                      "_DASH_PC_TYPES", "_DASH_LITERAL_TYPES",
                      # WP-47 MS-7: the immediate labels under recast().
                      "_DASH_SCATTERI_LABEL_RECASTS",
                      "_DASH_PCI_LABEL_RECASTS",
                      # WP-31 B1: rpcap and rpspike.
                      "_DASH_RANGEPT_TYPES",
                      # WP-31 B4b: contour and contourline.
                      "_DASH_CONTOUR_TYPES",
                      # The shared legend, axis, column and swatch tables.
                      "_DASH_CLOCK_SIDE", "_DASH_CLOCK_INSIDE",
                      "_DASH_CLOCK_PANEL_LOCATION", "_DASH_BPLACEMENT_LOCATION",
                      # WP-43 LT-4: compass2dir's reader (its names moved
                      # into _DASH_STYLE_NAMES, WP-45 ST-1).
                      "_DASH_COMPASS_CAPS",
                      "_DASH_COMPASS_CLOCK",
                      "_DASH_LEGEND_REGION_NAMES", "_DASH_KEY_STYLE_OPTS",
                      "_DASH_LEGEND_KEY_ALIGN", "_DASH_LEGENDSTYLES",
                      "_DASH_ZYX2_DEFAULTS",
                      "_DASH_KEY_VIEW_TYPE",
                      # WP-43 LT-21: the key painter.
                      "_DASH_KEY_PAINT_JS", "_DASH_KEY_PAINT_MARKERS",
                      "_DASH_KEY_SYMBOL_HALF_RS",
                      # WP-43: twoway's text-width estimate, the legend's fit.
                      "_DASH_TW_CHAR_STEPS", "_DASH_TW_CHAR_STEP",
                      "_DASH_LEGEND_FIT_RS",
                      # S3 batch 5: BokehJS's axis extents, the plot
                      # column's share.
                      "_DASH_AXIS_TITLE_EXTENT", "_DASH_AXIS_LABEL_EXTENT",
                      # WP-43 PIC-11: twoway's key shapes.
                      "_DASH_KEY_SHAPES", "_DASH_KEY_PROPS",
                      "_DASH_HIST_YTITLES",
                      "_DASH_OPT_VAR_KEYS", "_DASH_PLOT_VAR_KEYS",
                      "_DASH_SWATCH_PREFIX",
                      # colorvar()'s rules and clegend()'s sub-options
                      # (WP-31 C8b).
                      "_DASH_COLORRULES", "_DASH_ZYX2_SCHEME_RULES",
                      "_DASH_CLEGEND_SUBOPTS",
                      # WP-42 CV-3: twoway's axis-style colour key.
                      "_DASH_KEY_SWATCH_KIND", "_DASH_KEY_AXIS_INSET",
                      "_DASH_KEY_TITLE_UP", "_DASH_KEY_SWATCH_PX",
                      "_DASH_KEY_CELL_JS", "_DASH_KEY_BELOW_SHARE",
                      "_DASH_KEY_BELOW_INSET", "_DASH_KEY_TITLE_INK", "_DASH_KEY_GAP_PLOT",
                      "_DASH_KEY_GAP_TITLE",
                      "_DASH_KEY_GAP_END", "_DASH_KEY_S2_TITLE_GAP_PX",
                      "_DASH_KEY_ALT_PLOT_AXIS", "_DASH_KEY_ALT_AXIS_TITLE",
                      "_DASH_KEY_ALT_END", "_DASH_KEY_BOX_INSET",
                      "_DASH_KEY_BOX_MARGIN_RS", "_DASH_KEY_BM_AXIS",
                      "_DASH_KEY_BM_BAND", "_DASH_KEY_SUB_TOP",
                      "_DASH_KEY_SUB_BASE", "_DASH_KEY_NOTE_BOTTOM",
                      "_DASH_KEY_NOTE_BASE", "_DASH_KEY_NOTE_STEP",
                      "_DASH_KEY_NOTE_X", "_DASH_KEY_BOX_W",
                      "_DASH_KEY_TITLE_TOP", "_DASH_KEY_TITLE_BASE",
                      "_DASH_KEY_TITLE_PAD", "_DASH_KEY_TITLE_LINE",
                      "_DASH_KEY_TITLE_BOX_MAX", "_DASH_KEY_ZML_SIZE",
                      "_DASH_KEY_ZML_OUT",
                      # twoway's weight acceptance per layer, read by
                      # GlyphMapper._layer_weights.
                      "_DASH_WEIGHT_ACCEPTS", "_DASH_WEIGHT_INERT",
                      "_DASH_WEIGHT_NAMES", "_DASH_WEIGHT_NEG_EXCLUDED",
                      "_DASH_FW_NONINT_NOTHING",
                      # map_lowess writes the saved page's lowess cap into
                      # its refit config (WP-31 F1c).
                      "_DASH_LOWESS_JS_MAX_OPS",
                      # The saved page's error line (WP-31 H1), beside the
                      # stale constants.
                      "_DASH_JS_ERROR_HTML",
                      # WP-31 K6: the name cap and the tabs' keyboard script.
                      "_DASH_ARIA_MAX", "_DASH_TABS_KEYS_JS",
                      "_DASH_SLIDER_NAMES_JS",
                      "_DASH_LEGEND_TITLE_PNG_JS", "_DASH_BY_PNG_JS",
                      # S3 batch 17: the right-hand y title's paint.
                      "_DASH_AXIS_TITLE_UP_JS",
                      # _stata_date_kind's own pattern, for an axis format().
                      "_MS_PER_DAY", "_DATE_FMT_RE",
                      # _dash_anglestyle_degrees' table of Stata's
                      # anglestyles, for mlabangle() (WP-22).
                      "_DASH_ANGLESTYLES",
                      # SchemeParser's style-file memo (WP-31 E10, A24),
                      # written empty: no path reaches an app.
                      "_DASH_STYLE_FILE_MEMO",
                      # WP-45 ST-7: the leaf readers' parser, written
                      # [None] (the app sets its own).
                      "_DASH_LEAF_SOURCE",
                      # The sub-option tables and the filter parser's own.
                      "_DASH_LEGEND_SUBOPTS", "_DASH_LEGEND_LABEL_RE",
                      "_DASH_ORDER_WORD_RE", "_DASH_ORDER_BLANK_RE",
                      "_DASH_TEXTBOX_HONOURED", "_DASH_TEXTBOX_BOX_HONOURED",
                      # D80 batch 14: a text box colour's note count.
                      "_DASH_TEXTBOX_COLOUR_NOTES",
                      "_DASH_AXTITLE_HONOURED", "_DASH_AXTITLE_BOX_WORDS",
                      "_DASH_AXTITLE_PLACE", "_DASH_AXTITLE_BLANK",
                      "_DASH_RING_WORDS", "_DASH_RING_NUMBER_RE",
                      "_DASH_TEXTBOX_PLACEMENT", "_DASH_TEXTBOX_SIDE_CLOCK",
                      "_DASH_GRAPH_MARGIN_JS",
                      "_DASH_SPAN_JS", "_DASH_SPAN_KEYS",
                      "_DASH_LEGEND_TITLE_DRAWN", "_DASH_LEGEND_TITLE_SILENT",
                      "_DASH_LEGEND_TITLE_CLOCK", "_DASH_HEX_RE",
                      "_DASH_LEGEND_TITLE_GAP_RS",
                      "_DASH_BY_HOLE_PLACE", "_DASH_BY_FIT_JS",
                      # WP-41 VF-6: what a moved y axis keeps.
                      "_DASH_BY_YAXIS_SKIP",
                      # D80 batch 9: the outer y axis's span.
                      "_DASH_BOKEH_LABEL_STANDOFF", "_DASH_BY_YAXIS_FRAME_PX",
                      # WP-41 BY-18: combine's regions.
                      "_DASH_BY_COMBINE_INSET_RS",
                      "_DASH_BY_COMBINE_PANEL_MARGIN_RS",
                      "_DASH_CVAR_LINE_POOL",
                      "_DASH_ADDED_TEXT_PLACE", "_DASH_ADDED_TEXT_ORIENT",
                      # WP-45 ST-1: the style-word readers' tables.
                      "_DASH_COMPASS_FULL", "_DASH_STYLE_NAMES",
                      "_DASH_STYLE_EXACT",
                      "_DASH_ADDED_TEXT_HONOURED",
                      "_DASH_ADDED_TEXT_VSHIFT",
                      "_DASH_TEXTBOX_DEFAULTS", "_DASH_EDGE_TITLES",
                      "_DASH_TITLE_LINE_EXCESS", "_DASH_TITLE_ROOM_KEYS",
                      "_DASH_NOTE_BOX_MARGIN_RS",
                      # D86 (S3 batch 4): by()'s y title place and gap.
                      "_DASH_TW_BASELINE_EM", "_DASH_BOKEH_ASCENT_EM",
                      "_DASH_BY_YLABEL_ROOM", "_DASH_BOKEH_AXIS_PAD_PX",
                      "_DASH_AXIS_ROOM_RS",
                      # S3 batch 10: a marker key's width.
                      "_DASH_MARKER_KEY_TYPES",
                      "_DASH_SCALE_SUBOPTS",
                      "_DASH_TEXT_BOX_JS",
                      "_DASH_TBSTYLE_ROWS", "_DASH_LEGEND_SUBOPT_TABLE",
                      "_DASH_AXLABEL_SUBOPT_TABLE",
                      "_DASH_AXSCALE_SUBOPT_TABLE",
                      "_DASH_REFLINE_SUBOPT_TABLE", "_DASH_AXLABEL_HONOURED",
                      # WP-49 basic:PT-12: the generated silent sub-options.
                      "_DASH_TW_SILENT_SUB",
                      # WP-49 LT-25: the shipped bystyles.
                      "_DASH_BYSTYLE_SHIPPED",
                      # WP-31 D1: minor ticks and minor labels.
                      "_DASH_MINOR_RULE_RE", "_DASH_MTICK_JS",
                      # WP-44 AX-5: a custom option's edits.
                      "_DASH_CUSTOM_GRID_KEYS",
                      # WP-44 AX-8: labelminlen()'s formatter.
                      "_DASH_LABEL_MINLEN_JS",
                      # WP-44 AX-14: the axis style names.
                      "_DASH_AXIS_STYLE_ORDER",
                      "_DASH_AXIS_STYLE_LABEL_WORDS",
                      "_DASH_AXIS_STYLE_HINT",
                      # WP-31 D10c: the major-length minor tick styles.
                      "_DASH_MTICK_MAJOR_STYLES",
                      "_DASH_SUBOPT_REAL_RE", "_DASH_SUBOPT_INT_RE",
                      # The second axes' coordinate names and the
                      # yscale2()/xscale2() sub-options honoured (WP-23).
                      "_DASH_Y_COORDS", "_DASH_X_COORDS",
                      "_DASH_SCALE2_SUBOPTS",
                      # WP-30 P1.18a: the axis look
                      "_DASH_SCALE_LOOK_SUBOPTS",
                      # range()'s spellings (WP-28 B2).
                      "_DASH_SCALE_RANGE_RE",
                      # xtick()/ytick()'s constant CustomJSTicker code.
                      "_DASH_TICK_MAJOR_JS", "_DASH_TICK_EXTRA_JS",
                      "_DASH_TICK_UNION_JS", "_DASH_MTICK_OWN_JS",
                      "_DASH_TICK_BLANK_JS", "_DASH_TICK_GRID_MAJOR_JS",
                      "_DASH_TICK_GRID_MINOR_JS",
                      "_DASH_TICK_EVERY_JS",
                      # WP-31 D10: a by() panel label's box words.
                      "_DASH_BY_LABEL_BOX_WORDS",
                      # WP-41 BY-10: its row words and alignment() shift.
                      "_DASH_BY_LABEL_ROW_WORDS",
                      "_DASH_BY_LABEL_ALIGN_SHIFT",
                      # WP-31 D6: alternate's and nogmin/nogmax's code.
                      "_DASH_ALT_LABEL_JS", "_DASH_GRID_NOEND_JS",
                      "_DASH_TICKGAP_PT", "_DASH_LABJUST", "_DASH_LABALIGN",
                      "_DASH_OUTERGAP_PT",
                      "_DASH_ALT_TITLE_PROPS", "_DASH_ALT_LABEL_PROPS",
                      "_DASH_AXIS_VAR_KEYS",
                      # WP-30 P1.3a: default axes, twoway's margin and
                      # the zoom code's finisher twin.
                      "_DASH_DEFAULT_TAG", "_DASH_MARGIN_RS",
                      "_DASH_BY_GMETRIC", "_DASH_BY_SHRINK_SHARES",
                      "_DASH_BY_SCALE_NUM",
                      "_DASH_AXIS_FINISH_JS",
                      "_DASH_AXIS_ZOOM_JS",
                      "_DASH_REFLINE_SUBOPTS", "_DASH_FILTER_TYPES",
                      "_DASH_FILTER_SUBOPTS",
                      # The resource limits (WP-19): the app groups by(),
                      # lists a dropdown and parses tabs() under them.
                      "_DASH_LIMITS",
                      # WP-31 H2t: a graph's data table.
                      "_DASH_TABLE_PREFIX", "_DASH_TABLE_CAP_NOTE",
                      "_DASH_TABLE_TOGGLE_JS",
                      # The recompute's pace, _dash_event_throttle's defaults.
                      "_DASH_EVENT_RATE", "_DASH_EVENT_BURST",
                      # WP-30 P1.31a: the session cap, the idle close,
                      # Bokeh's lifetimes, the busy and idle pages and the
                      # estimator memo's bound.
                      "_DASH_MAX_SESSIONS", "_DASH_IDLE_MINUTES",
                      "_DASH_IDLE_MINUTES_MAX", "_DASH_IDLE_CHECK_MS",
                      "_DASH_UNUSED_SESSION_MS", "_DASH_CHECK_UNUSED_MS",
                      "_DASH_BUSY_RETRY_S", "_DASH_MEMO_BYTES",
                      "_DASH_SESSION_ENV", "_DASH_BUSY_HTML",
                      "_DASH_IDLE_HTML", "_DASH_TRIAL_FLAG",
                      # The served page's policy and the launcher's headers
                      # (WP-20), read by _dash_served_template and
                      # _dash_server_transforms; the viewport tag both pages
                      # declare (WP-28 E14), read by the same template; and
                      # the meta's own base and the no-script pages' policy
                      # (WP-30 P1.29).
                      "_DASH_CSP_SERVED", "_DASH_SECURITY_HEADERS",
                      "_DASH_CSP_SERVED_META", "_DASH_CSP_NO_SCRIPTS",
                      "_DASH_VIEWPORT_META",
                      # The served dashboard's key (WP-29 P0.12a): its
                      # form, its refusals, the JWT and line bounds, the
                      # log redaction, the redirect's life, the bokeh serve
                      # holder, and the lines that name the link file, the
                      # bokeh serve origin flag and the once-only print.
                      "_DASH_TOKEN_ARG", "_DASH_TOKEN_ENV", "_DASH_TOKEN_RE",
                      "_DASH_TOKEN_LINE_MAX", "_DASH_TOKEN_REFUSAL",
                      "_DASH_TOKEN_REFUSED_HTML", "_DASH_WS_PROTOCOL_MAX",
                      "_DASH_JWT_PAYLOAD_MAX", "_DASH_QUERY_RE",
                      "_DASH_REDIRECT_TTL_S", "_DASH_KEY_HOLDER",
                      "_DASH_LINK_SAID", "_DASH_BS_ORIGIN_HINT",
                      "_DASH_SAME_ORIGIN_NOTE", "_DASH_LINK_UNWRITTEN",
                      # WP-30 P1.30: the verified bokeh window.
                      "_DASH_BOKEH_FLOOR", "_DASH_BOKEH_CEIL", "_DASH_BOKEH_VERIFIED",
                      # WP-31 I4: _dash_dep_versions' floors.
                      "_DASH_MIN_PACKAGES",
                      "_DASH_BOKEH_INTERNALS",
                      # SchemeParser._parse_file's include bound; the app
                      # is handed properties and never parses a file, but
                      # the method's source travels with the class.
                      "_MAX_SCHEME_INCLUDE_DEPTH",
                      # _validate_if_expr's tree-depth bound (WP-20).
                      "_IF_EXPR_MAX_DEPTH",
                      # The qualifier columns dash.ado exports: their
                      # reserved prefix and whole name; and the wider
                      # prefix reserved for every column dash makes (G1).
                      "_DASH_RESERVED_PREFIX",
                      # Extended missing values' columns (WP-31 G1).
                      "_DASH_CODE_PREFIX", "_DASH_CODE_TEXT_PREFIX",
                      "_DASH_USER_ALIAS_PREFIX",
                      "_DASH_CODE_LETTERS", "_DASH_MISSING_LABEL_KEY",
                      # The data file's column layout (WP-32, G3b).
                      "_DASH_DATA_FORMAT", "_DASH_COLUMN_DTYPES",
                      # Stata's leap seconds for %tC (WP-31 G2).
                      "_STATA_LEAP_SECONDS_TC_MS",
                      # twoway's number-labelling first types (WP-44 AX-18).
                      "_DASH_NUMBER_FIRST_TYPES",
                      "_DASH_QUAL_PREFIX", "_DASH_QUAL_NAME_RE",
                      # The time-series columns (WP-30 P1.7).
                      "_DASH_TSOP_PREFIX", "_DASH_TSOP_NAME_RE",
                      "_DASH_TSOP_EXPR_RE", "_DASH_TSOP_LABEL_MAX",
                      # The split columns of several frames (WP-33 33-07).
                      "_DASH_FRAME_COL_RE", "_DASH_FRAME_META_KEYS",
                      # WP-35 DT-19: the working-column prefixes.
                      "_DASH_PREFIX_RE", "_DASH_ANY_COL_RE",
                      "_DASH_RP_DEFAULT", "_DASH_RP",
                      # The join-order columns and the joining types
                      # (WP-29 P0.1).
                      "_DASH_SORT_PREFIX", "_DASH_SORT_NAME_RE",
                      "_DASH_JOIN_TYPES",
                      # WP-32: the marker types drawn in sort order.
                      "_DASH_ORDER_TYPES",
                      # WP-32: rbar mwidth's baroffset() script.
                      "_DASH_RBO_JS",
                      # _dash_parse_axis_spec's tick bound (WP-20).
                      "_MAX_AXIS_TICKS",
                      # WP-34 AX-3: the build-time oracle (off in the app).
                      "_DASH_STATA_ORACLE", "_DASH_STATA_ORACLE_MAX",
                      # WP-34 DG-3: numlist's relative tolerance.
                      "_DASH_NUMLIST_TOL",
                      # WP-32: the empty axis's extent.
                      "_DASH_EMPTY_SCALE", "_DASH_CLEAR_TEXT",
                      "_DASH_ROWS_CC_TYPES", "_DASH_ROWS_X_ONLY",
                      "_DASH_ROWS_NONE", "_DASH_ROWS_HULL_TAG",
                      # WP-32: the served stale cue's texts.
                      "_DASH_STALE_CUE_TEXT", "_DASH_STALE_SUFFIX",
                      "_DASH_STALE_SERVED_HTML",
                      # WP-32: the fits scaled by their evaluation x.
                      "_DASH_EVAL_X_TYPES",
                      # WP-28 S14 (B1): _dash_parse_axis_spec's leading
                      # rule, and _dash_expand_numlist's three numlist
                      # forms.
                      "_DASH_AXIS_RULE_RE", "_DASH_AXIS_INCR_RE",
                      "_DASH_AXIS_SLASH_RE", "_DASH_AXIS_COLON_RE",
                      # twoway's #N rule and its placeholder's tag.
                      "_DASH_NATSCALE_UNCOVERED", "_DASH_NATSCALE_DENSITY",
                      "_DASH_NATSCALE_SIDE", "_DASH_COUNT_TAG",
                      # ... natscale's overflow, and the date units whose
                      # #N ticks _tsnatscale gives (BUGS.md, S3).
                      "_DASH_NATSCALE_INT_LIMIT", "_DASH_TS_UNITS",
                      "_DASH_TS_PARAMS", "_DASH_TS_PER", "_DASH_TS_SUB",
                      "_DASH_TS_GRIDS", "_DASH_TS_YEARS", "_DASH_TS_LIMITS",
                      # WP-30 P1.3b: the date model's JavaScript port.
                      "_DASH_TSNATSCALE_JS",
                      # WP-31 D15: the stata_ticks table's bounds.
                      "_DASH_STATA_TICK_MAX", "_DASH_STATA_TICK_UNITS",
                      # D-45c: a placed xtick(#N)'s FixedTicker.
                      "_DASH_TICK_EFIX_JS", "_DASH_COUNT_TICK_TAG",
                      "_DASH_MINMAX_TAG",
                      # The blanks _dash_grid_dims and _dash_placement_map
                      # strip (WP-20).
                      "_DASH_ASCII_BLANKS",
                      # Graph-text markup (WP-30 P1.11b).
                      "_DASH_GT_SYMBOLS", "_DASH_GT_CNAMES", "_DASH_GT_STSYMBOL",
                      "_DASH_GT_SUP", "_DASH_GT_SUB", "_DASH_GT_FONTS", "_DASH_GT_TAGS",
                      "_DASH_GT_STYLE_PROPS", "_DASH_MLABSTYLE_PREFIX",
                      # SMCL in graph text (WP-31 E9).
                      "_DASH_GT_SMCL", "_DASH_GT_LINE_WIDTH",
                      "_DASH_GT_TEXT_BUDGET",
                      # The CSV download (WP-21): the page-side writer, the
                      # file's name, the button and the session's pace; and
                      # what _stata_dates_to_datetime reads to convert the
                      # served frame's Stata dates for it.
                      "_DASH_CSV_SERVED_JS",
                      # The Stata display-format writer's JS twin and the
                      # tables the Python writer reads (WP-28 S04).
                      "_DASH_FMT_JS", "_DASH_FMT_MODEL_JS", "_DASH_FMT_CODES", "_DASH_FMT_WIDTHS",
                      "_DASH_FMT_MONTHS", "_DASH_FMT_DAYS",
                      "_DASH_FMT_NUM_RE", "_DASH_FMT_DATE_RE",
                      "_DASH_FMT_TB_RE",
                      "_DASH_FMT_X_RE", "_DASH_FMT_H_RE",
                      "_DASH_FMT_DUMP_RE",
                      "_DASH_FMT_RANGE",
                      "_DASH_FMT_FALLBACK_WIDTH", "_DASH_FMT_DEFAULT_PICTURE",
                      "_DASH_CSV_FILENAME",
                      "_DASH_CSV_BUTTON_WIDTH", "_DASH_CSV_RATE",
                      "_DASH_CSV_BURST", "_STATA_DATE_KINDS",
                      # ... Stata's date range, in years and in
                      # milliseconds, which it and
                      # _dash_stata_value_of hold a date to, and
                      # 01jan1960 in epoch milliseconds, which replaced the
                      # Timestamp _STATA_EPOCH (24sep2026).
                      "_STATA_YEAR_MIN", "_STATA_YEAR_MAX", "_STATA_MS_MIN",
                      "_STATA_MS_MAX", "_STATA_EPOCH_UNIX_MS",
                      # WP-30 P1.23a: the date transform's tag and code,
                      # and the browser's date bound.
                      "_DASH_DATE_UNITS_TAG", "_DASH_DATE_UNITS_JS",
                      "_DASH_JS_MS_LIMIT",
                      # The toolbar every figure carries and the names its
                      # save button writes (WP-21), read by the figure
                      # block and by _dash_save_filename, and the SVG
                      # action beside it (WP-30 P1.28b).
                      "_DASH_FIGURE_TOOLS", "_DASH_SAVE_NAME",
                      "_DASH_SVG_SAVE_JS", "_DASH_SVG_SAVE_ICON",
                      "_DASH_KEY_PNG_SAVE_JS",
                      "_DASH_TOOLBAR_OVERLAY_CSS", "_DASH_WIDTH_SCALE_JS",
                      "_DASH_WIDTH_SCALE_PROPS",
                      # The whole-dashboard export and the print layout
                      # (WP-31 H2x).
                      "_DASH_COMPOSITE_JS", "_DASH_COMPOSITE_SAVE_JS",
                      "_DASH_COMPOSITE_PNG_ICON", "_DASH_PRINT_WIDTH_PX",
                      "_DASH_PRINT_CSS", "_DASH_PRINT_HIDE_CSS",
                      "_DASH_PRINT_HOOK_JS",
                      # layout(bs): the automatic rows' KPI count, and the
                      # served grid's columns, track and gutter (WP-21).
                      "_MAX_KPIS_PER_ROW", "_DASH_BS_COLUMNS",
                      "_DASH_BS_TRACK", "_DASH_BS_GUTTER_PX",
                      # Every grid's stacking widths (_dash_reflow).
                      "_DASH_MIN_COLUMN_PX", "_DASH_BS_STACK_BELOW_PX",
                      # layout(bs)'s served half rows and KPI cell heights,
                      # the saved page's own numbers (WP-28 E14).
                      "_DASH_BS_LG_FROM_PX", "_DASH_KPI_CELL_MIN_PX",
                      "_DASH_KPI_CELL_MIN_NARROW_PX",
                      # The arrowheads' script and default angle (WP-31 C1).
                      "_DASH_ARROW_HEAD_JS", "_DASH_ARROW_ANGLE_DEG",
                      # An area's outline ring script (WP-34 PIC-1).
                      "_DASH_AREA_RING_JS",
                      # WP-47 basic:PT-4: the aligned outlines' edges.
                      "_DASH_STROKE_EXPR_JS", "_DASH_STROKE_REFRESH_JS",
                      "_DASH_STROKE_RING_JS",
                      # S3 batch 6: rarea's closing edges.
                      "_DASH_CLOSING_EDGE_JS",
                      "_DASH_STROKE_RECT_SPECS",
                      # WP-47 MS-3: the types that keep their own labels.
                      "_DASH_VARLABEL_OWN_TYPES"):
            _val = getattr(_mod, _name, None)
            if _val is None:
                continue
            if _name in _already_names:
                continue
            if _name == "_DASH_STYLE_FILE_MEMO":
                out.append("%s = {}" % (_name,))
                continue
            if _name == "_DASH_LEAF_SOURCE":
                out.append("%s = [None]" % (_name,))
                continue
            if _name == "_DASH_STATA_ORACLE":
                # WP-34 AX-3: the app starts with the oracle off and none
                # of the build's answers (no main() there turns it on).
                out.append('_DASH_STATA_ORACLE = {"on": False, "calls": 0, '
                           '"cache": {}, "rows": []}')
                continue
            if isinstance(_val, pd.Timestamp):
                # repr() is Timestamp('...'), a name the app has not got.
                out.append("%s = pd.Timestamp(%r)" % (_name, _val.isoformat()))
                continue
            if hasattr(_val, "pattern") and hasattr(_val, "flags"):
                # repr() of a compiled pattern TRUNCATES anything over 200
                # characters with an ellipsis, which then compiles to a
                # different regex or not at all.
                out.append("%s = re.compile(%r, %d)"
                           % (_name, _val.pattern, int(_val.flags)))
                continue
            out.append("%s = %r" % (_name, _val))
        # _validate_if_expr's node whitelist, written by class name and
        # rebuilt from the `ast` module in the app.  Derived from the LIVE
        # frozenset, so a node added here is added there; repr() of the set
        # itself is not valid source, which is why it is not in the list
        # above.
        out += [
            "_IF_EXPR_ALLOWED_NODES = frozenset(",
            "    getattr(_ast, _n) for _n in %r)" % (
                tuple(sorted(_c.__name__ for _c in _IF_EXPR_ALLOWED_NODES)),),
            "",
        ]

        out += [""]

        # Module-level helpers the classes call. Those _shared_stat_lines
        # already writes are skipped; emitting a def twice is legal but
        # leaves two texts to keep in step, which is the whole problem.
        _emitted_names = {
            _l.split("(")[0][4:] for _l in _already if _l.startswith("def ")
        }
        for _fn_name in ("_parse_textbox_opt", "_textbox_split_point",
                         "_textbox_has_text",
                         # The strings of a text, read as Stata reads
                         # them: the lines and the sub-option comma.
                         "_textbox_lines", "_textbox_string_end",
                         # _extract_finite was listed here, and nothing in
                         # the app called it (WP-26 deleted it, 24sep2026):
                         # its callers had moved to _dash_finite_column.
                         "_apply_jitter",
                         # The one float reader of a column, a date in
                         # milliseconds (24sep2026): GlyphMapper's masks
                         # and the axis helpers call it.
                         "_dash_float_values",
                         # sort(varlist)'s join key (WP-29 P0.1): the load
                         # takes the rank columns out, each layer reads its.
                         "_dash_join_key", "_dash_sort_col_of",
                         "_dash_sorted_copy",
                         "_dash_sort_cols_named", "_dash_take_sort_columns",
                         "_dash_join_glyph", "_dash_vertex_rows",
                         "_dash_vertex_columns",
                         "_dash_join_spec", "_dash_join_hide",
                         # WP-47 PIC-10: dotextend(yes) keeps a missing y's row.
                         "_dash_dot_extends",
                         # One column reader for both modes' loaders, and
                         # the date axes it makes possible (WP-27): the
                         # axis kind, its tick formatter, a number given
                         # for a date axis, a KPI of a date, a column as a
                         # source holds it, and a widget's value.
                         "_dash_load_columns", "_dash_column_values",
                         # An empty dataset's columns, and the data file
                         # read as Stata holds its numbers (S3 batch).
                         "_dash_empty_frame", "_dash_read_data_json",
                         # The column layout's readers (WP-32, G3b).
                         "_dash_decode_columns", "_dash_columns_frame",
                         "_dash_finite_numeric",
                         "_dash_figure_date_kind", "_dash_mark_date_axes",
                         "_dash_log_date", "_dash_unmark_date_axis",
                         "_dash_axis_date_kind", "_dash_axis_positions",
                         "_dash_layer_axis_names", "_dash_date_transform",
                         "_dash_spec_units", "_dash_spec_field",
                         "_dash_layer_in_axis_units", "_dash_axis_unit_format",
                         "_dash_literal_to_ms",
                         "_dash_stata_number_of", "_dash_off_date_ticks",
                         "_dash_finish_off_date_axes",
                         "_dash_note_not_dates", "_dash_date_axis_spec",
                         "_fmt_num",
                         "_dash_kpi_column", "_dash_widget_number",
                         "_with_color_alias", "_jitter_seed",
                         # _dash_build_hover's own callees. A copied
                         # function whose callee stays behind is a NameError
                         # on the served page, not here.
                         "_tooltip_precision",
                         "_fp_grid",
                         "_fp_report_unsupported",
                         # The shared dispatch.  Copied verbatim, like the
                         # statistical helpers above and for the same reason:
                         # both modes then run the SAME table, so a plot type
                         # added to one is added to both.
                         "_dash_layer_source", "_dash_range_source",
                         "_dash_pc_source", "_dash_function_args",
                         # A function layer's stored points, and the
                         # points-free fallback's parser and evaluator
                         # (WP-29 P0.6).
                         "_dash_function_points",
                         "_stata_fn_parse", "_stata_fn_eval",
                         # function droplines(): the stored pairs and the
                         # option's numbers (WP-31 C5).
                         "_dash_function_drops", "_dash_numlist_floats",
                         # The p# each layer draws in (a ci fit is two).
                         "_dash_plot_style_indices",
                         # The graph with no plot draws no axis (WP-35
                         # plot:PT-4).
                         "_dash_hide_empty_axes",
                         "_dash_glyph_dispatch",
                         # The graph families' table, which
                         # _dash_add_glyph reads when twoway's hold no
                         # such type (WP-52 GW-1).
                         "_dash_family_dispatch",
                         "_dash_pc_dispatch", "_dash_add_glyph",
                         "_dash_add_pc_glyph", "_dash_note_no_second_y",
                         # horizontal (WP-30 P1.9a).
                         "_dash_is_horizontal", "_dash_role_letter",
                         "_dash_transpose_layer",
                         # WP-47 basic:PT-4: outlines aligned as twoway's.
                         "_dash_stroke_axis", "_dash_stroke_refresh",
                         "_dash_stroke_rehook",
                         "_dash_stroke_spec", "_dash_stroke_polygon",
                         "_dash_stroke_outlines",
                         "_dash_rarea_closing", "_rarea_closing_edges",
                         # A layer that drew nothing has to say so in BOTH
                         # modes, in the same words.
                         "_dash_layer_drew_anything",
                         "_dash_report_empty_layer",
                         "_dash_note_empty_layer",
                         "_dash_layer_all_missing",
                         # WP-30 P1.26b: the note channel and the hook that
                         # sends this process's notes through it.
                         "_dash_smcl_escape", "_dash_emit_note",
                         "_dash_app_note_hook",
                         # One qualifier reader and ONE whitelist.  The
                         # generated app used to carry its own `_safe_g',
                         # written out as string literals, and applied it at
                         # the graph level only -- a per-plot or per-KPI
                         # `if' was not read at all when served.
                         "_validate_if_expr", "_dash_qualified_frame",
                         # ... and the two that name why a qualifier is
                         # not applied, in the same words in both modes.
                         "_dash_if_unknown_name", "_dash_if_type_problem",
                         # A layer's `in' counts the dataset's observations,
                         # not the rows the graph's qualifier left.
                         "_dash_layer_frame",
                         "_dash_embed_rows_of", "_dash_embed_plan", "_dash_embed_values", "_dash_embed_frame", "_dash_page_index", "_dash_relabel",
                         # The qualifier columns Stata filled: validated,
                         # taken out of the frame, and read as masks.
                         "_dash_qual_cols_named", "_dash_take_qual_columns",
                         # WP-35 DT-19: the spec's working-column prefix.
                         "_dash_prefix_of", "_dash_col_name_re",
                         "_dash_row_id",
                         # The time-series columns (WP-30 P1.7).
                         "_dash_tsop_cols_named", "_dash_take_tsop_columns",
                         "_dash_tsop_labels", "_dash_col_display",
                         "_dash_frame_cols_named", "_dash_frame_view", "_dash_filter_frame_column",
                         "_dash_qual_mask",
                         # A by(, total) Total panel's own qualifier
                         # columns, as the saved page reads them.
                         "_dash_total_spec", "_dash_tool_click_var", "_dash_shape_row", "_dash_key_label_em",
                         # The figure's one HoverTool.  HoverTool was
                         # imported into this app and never instantiated.
                         "_dash_hover_row",
                         # Stata's display text on the page (WP-28 S12):
                         # formatter models, a date's own format, a
                         # period slider's numbers.
                         "_dash_fmt_model_args", "_dash_fmt_tick_formatter",
                         "_dash_fmt_hover", "_dash_date_fmt",
                         "_dash_date_axis_formatter", "_dash_period_values",
                         # Stata units for computed layers (WP-29 P0.8)
                         "_dash_date_units", "_dash_units_to_axis",
                         "_dash_axis_vars",
                         "_dash_hover_layer_vars",
                         "_dash_build_hover",
                         # ... and the note for a layer it cannot reach.
                         "_dash_note_hover_unreached",
                         # Stata's legend keying rules.
                         "_dash_legend_key", "_dash_key_style_id",
                         "_dash_key_painter", "_dash_spec_value",
                         "_dash_key_shape", "_dash_key_proxy",
                         "_dash_key_empty_proxies", "_dash_key_no_range",
                         "_dash_key_props",
                         "_dash_legend_entries",
                         "_dash_layer_series", "_dash_function_yname",
                         # twoway's label-or-name rule (WP-29 P0.3).
                         "_dash_var_label", "_dash_clean_var_labels",
                         "_dash_legend_keys", "_dash_parse_legend_order",
                         # a nofit ci fit is one plot (WP-34 PIC-3).
                         "_dash_ci_plot_count",
                         # layout(name:row,col), one parser for one spec,
                         # and layout(rows cols), one reading of the grid.
                         "_dash_placement_map", "_dash_grid_dims",
                         # The CSV download (WP-21): the flag, the column
                         # metadata and the rows, read the saved page's way,
                         # and the filters' mask the recompute shares.
                         "_dash_csv_wanted", "_dash_json_value",
                         "_dash_csv_text_value", "_dash_csv_meta",
                         "_dash_csv_payload", "_dash_frame_filter_mask",
                         # hover() names absent from the data (WP-29 P0.10).
                         "_dash_note_hover_missing",
                         "_stata_dates_to_datetime",
                         # The KPI card's format resolution and rendering,
                         # and the percentile reader _kpi_statistic and the
                         # formatter share.
                         "_dash_effective_kpi_fmt",
                         "_dash_format_kpi_value",
                         "_dash_kpi_pctile", "_dash_kpi_date_valued",
                         "_dash_kpi_unit_kind",
                         # by(): one parser, one panel-label rule.
                         "_dash_by_tokens", "_dash_parse_by",
                         "_dash_by_band_sheet", "_dash_by_grid_band",
                         "_dash_by_axis_room",
                         "_dash_by_rescale",
                         # by() grid and size (WP-30 P1.15b).
                         "_dash_by_word", "_dash_by_grid_options",
                         "_dash_by_is_combine",
                         "_dash_by_positions", "_dash_by_size_mult",
                         "_dash_by_hole_ats", "_dash_has_colour_key",
                         "_dash_by_scale_mult", "_dash_by_scale_arg",
                         "_dash_by_spacing", "_dash_by_scale_value",
                         "_dash_by_scale_panel",
                         "_dash_facet_label", "_dash_quoted_lines",
                         "_dash_stata_date_text",
                         # by() panel labels and overall text (WP-30 P1.15a).
                         "_dash_by_value_missing", "_dash_by_nonmissing",
                         "_dash_by_text_key", "_dash_by_text_options",
                         "_dash_by_note_list",
                         "_dash_by_panel_label", "_dash_by_label_just",
                         "_dash_by_text_cell",
                         "_dash_by_beside_cell",
                         "_dash_by_yaxis_cell",
                         "_dash_by_tw_span", "_dash_by_yaxis_span",
                         "_dash_by_chrome",
                         "_dash_by_frame_grid", "_dash_by_chrome_figures",
                         # The Stata display-format writer (WP-28 S04).
                         "_dash_fmt_parse", "_dash_fmt_kind",
                         "_dash_fmt_refusal",
                         "_dash_stata_value_of",
                         "_dash_fmt", "_dash_fmt_writes_number",
                         "_dash_fmt_text", "_dash_fmt_dump_writes",
                         # Explicit-digit g and axis formats from the
                         # plots (WP-30 P1.5, P1.5.7).
                         "_dash_axis_format_text", "_dash_layer_tick_format",
                         "_dash_axis_tick_formats",
                         "_dash_format_layer_of", "_dash_axis_format_layer",
                         "_dash_fmt_label_tick_formatter",
                         "_dash_varformat_writable",
                         # _dash_plot_type_names is NOT copied: the parity
                         # guards read it from dash_render.py, and nothing
                         # in the app called its copy (WP-26, 24sep2026).
                         # The legend, whole: keys, rule, every sub-option,
                         # and the scheme's chrome for it.
                         "_dash_move_legend", "_dash_span",
                         "_dash_span_move", "_dash_textbox_span",
                         "_dash_span_sides", "_dash_span_keep",
                         "_dash_scheme_chrome", "_dash_legend_text_box",
                         "_dash_legend_parts", "_dash_legend_arg",
                         "_dash_compass_dir",
                         "_dash_legend_bmargin", "_dash_legend_box",
                         "_dash_legend_key_text", "_dash_legend_layout",
                         "_dash_legendstyle_chrome",
                         "_dash_legend_key_order",
                         "_dash_legend_key_boxes",
                         "_dash_tw_text_em", "_dash_legend_fit",
                         # S3 batch 5: the plot column's share.
                         "_dash_legend_tracks", "_dash_column_share",
                         "_dash_side_room", "_dash_side_shrink",
                         "_dash_column_fit",
                         # S3 batch 15: one panel's room, the reach.
                         "_dash_panel_room", "_dash_reach_share",
                         "_dash_legend_grid_columns",
                         "_dash_margin_px",
                         "_dash_legend_title_block",
                         "_dash_legend_title_gap",
                         # WP-45 ST-17 follow-up: a grid's column gap.
                         "_dash_legend_colgap",
                         "_dash_legend_hole_sheet", "_dash_legend_holes",
                         "_dash_apply_legend",
                         # Axis titles, Stata's tick grammar, second axes.
                         "_parse_axis_angle", "_stata_date_kind",
                         # mlabangle()'s anglestyle reader (WP-22).
                         "_dash_anglestyle_degrees",
                         # WP-45 ST-1: one reader per style class.
                         "_dash_style_word",
                         # WP-45 ST-7: a leaf style file's value.
                         "_dash_leaf_value",
                         "_source_frame",
                         "_compute_secondary_range",
                         "_dash_axis_labels",
                         "_dash_axis_default_titles",
                         "_dash_parse_axis_label_opt",
                         "_dash_parse_axis_spec", "_dash_apply_axis_spec",
                         # WP-44 AX-5.
                         "_dash_axis_custom",
                         # WP-44 AX-6.
                         "_dash_tick_grid_look",
                         # WP-44 AX-8.
                         "_dash_label_minlen",
                         "_dash_tick_union",
                         # WP-44 AX-14.
                         "_dash_axis_style_text", "_dash_axis_styles_expand",
                         "_dash_grid_nogextend", "_dash_nogextend_grids",
                         # WP-28 S14 (B1): the quote-aware tokenizer and
                         # numlist expander _dash_parse_axis_label_opt is
                         # rebuilt on, and the too-many pre-check
                         # _dash_parse_axis_spec calls before it.
                         "_dash_axis_tokens", "_dash_axis_head_split",
                         "_dash_expand_numlist", "_dash_axis_too_many",
                         # WP-34 DG-3: each numlist value as Stata's.
                         "_dash_numlist_value", "_dash_numlist_step",
                         # WP-28 S14 (G16): the one label-set lookup five
                         # sites used to write for themselves, and the
                         # hover text column it feeds.
                         "_dash_value_labels_for",
                         "_dash_hover_text_column", "_dash_add_hover_text",
                         "_dash_primary_axes", "_dash_apply_tick_option",
                         # WP-44 AX-9: xscale()/yscale() style().
                         "_dash_scale_style_expand",
                         "_dash_label_tokens_first",
                         # WP-31 D1: minor ticks and minor labels.
                         "_dash_note_major_between",
                         "_dash_minor_rule", "_dash_axis_majors",
                         "_dash_minor_text", "_dash_minor_text_spec",
                         "_dash_axis_side_of",
                         "_dash_minor_label_model", "_dash_apply_minor_ticks",
                         "_dash_finish_minor_ticks",
                         "_dash_apply_axis_options",
                         # WP-44 MS-12: a lone second axis's own look.
                         "_dash_lone_axis_look",
                         # WP-30 P1.18a: the axis look
                         "_dash_tick_geometry", "_dash_tick_position",
                         "_dash_tick_look", "_dash_scale_look",
                         "_dash_apply_scale_look", "_dash_axis_alternate",
                         # WP-31 D6
                         "_dash_alt_axes", "_dash_axis_layer_values",
                         "_dash_axis_label_look", "_dash_tick_line_look",
                         "_dash_grid_look", "_dash_axis_bounds", "_dash_axis_major_ticks",
                         "_dash_look_pt",
                         "_dash_add_secondary_axes",
                         "_dash_secondary_values",
                         "_dash_finish_secondary_axes",
                         # D80 batch 2: axis 1 drawn second keeps its grid.
                         "_dash_axis1_grid",
                         "_dash_keep_primary_ranges",
                         "_dash_assign_axis_ranges",
                         # twoway's #N ticks (BUGS.md, S3).
                         "_dash_natscale_ticks", "_dash_count_ticker",
                         "_dash_count_of",
                         "_dash_clear_off_fill", "_dash_finish_count_ticks",
                         # WP-30 P1.3a: default axes and the re-finish.
                         "_dash_default_ticker", "_dash_plot_margin",
                         "_dash_graph_margin", "_dash_plot_room_rs",
                         # S3 batch 10: the legend's room, beside too.
                         "_dash_legend_room_rs",
                         # S3 batch 17: the legend's clock, both readers.
                         "_dash_legend_clock",
                         "_dash_by_numticks",
                         "_dash_axis_plan_entry", "_dash_axis_plan",
                         "_dash_layer_extent",
                         "_dash_axis_layers", "_dash_axis_columns",
                         "_dash_has", "_dash_prop",
                         "_dash_tag_hull_roles", "_dash_refinish_axes",
                         # WP-44 AX-19: each variable over its layer's rows.
                         "_dash_layer_rows_vars", "_dash_stamp_layer_rows",
                         "_dash_rows_source", "_dash_rows_hull_units",
                         "_dash_rows_partial",
                         "_dash_rows_hull_values",
                         # D80 batch 2: a bar's half bar over its rows.
                         "_dash_bar_half_ends", "_dash_rows_hull_bar_ends",
                         # WP-31 D10: an emptied by() panel is hidden.
                         "_dash_panel_source_lens", "_dash_panel_source_rows",
                         "_dash_panel_visibility",
                         # WP-30 P1.17b: twoway's default base.
                         "_dash_base_spec", "_dash_auto_base_props",
                         "_dash_axis_scale", "_dash_finish_auto_bases",
                         # WP-34 PIC-1: an area's outline ring.
                         "_dash_area_ring", "_dash_area_ring_write",
                         # WP-30 P1.3b: the date model's explicit order.
                         # WP-30 P1.20b: plot-region margin and inner box.
                         "_dash_margin_sides", "_dash_margin_pair",
                         "_dash_inner_box", "_dash_ts_kind",
                         # WP-30 P1.18b: add joins the default ticks.
                         "_dash_axis_add",
                         # WP-28 B2: the extent after the layers, the
                         # scale sub-option names and the shared
                         # primary-renderers limit.
                         "_dash_scale_name",
                         "_dash_padded_range", "_dash_range_hull",
                         "_dash_range_reversed", "_dash_hull_ranges",
                         # WP-32: an axis whose layers draw nothing.
                         "_dash_empty_range", "_dash_empty_ticks",
                         # D80 batch 2: an emptied minmax axis's labels.
                         "_dash_empty_minmax_ends",
                         "_dash_minmax_empty_labels", "_dash_minmax_base",
                         "_dash_limit_ranges_to_primary",
                         # ... on log and date axes, and on one scale over
                         # a by() graph's panels.
                         "_dash_unix_ms_to_unit",
                         "_dash_axis_count_ticks", "_dash_off_date_answer",
                         "_dash_count_axes", "_dash_write_count_ticks",
                         "_dash_axis_finish_run",
                         "_dash_common_count_ticks",
                         "_dash_share_by_scales", "_dash_share_repoint",
                         # The filter widgets and the rows they select.
                         "_whole_number_step", "_is_clock_kind",
                         "_date_slider_step_days", "_clock_slider_step_ms",
                         "_dash_option_value",
                         # _dash_filter_title neutralises TeX in the title;
                         # _dash_inert_tex is its callee and must travel too.
                         "_dash_inert_tex",
                         # The canvas-text pass (WP-30 P1.11a) and its helpers.
                         "_dash_finish_graph_text", "_dash_graph_text_models",
                         "_dash_graph_text_props", "_dash_finish_text_value",
                         # graph set svg fontface on untagged text (WP-45 GW-10).
                         "_dash_plain_font",
                         # The graph-text scanner and its pass helpers (WP-30 P1.11b).
                         "_dash_gt_char", "_dash_gt_head", "_dash_gt_smcl_head",
                         "_dash_gt_column", "_dash_graph_text_runs",
                         "_dash_graph_text_parts", "_dash_graph_text", "_dash_graph_text_plain",
                         "_dash_finish_text_runs", "_dash_graph_text_style", "_dash_graph_text_note",
                         "_dash_filter_title",
                         "_dash_filter_base_title",
                         "_dash_finite_column",
                         "_dash_filter_widget",
                         # The token bucket make_document wraps every filter
                         # and brush callback in.
                         "_dash_event_throttle",
                         # The page's CSP <meta>, the template make_document
                         # sets it in, and the launcher's header transform
                         # (WP-20); and the page's nonce helpers (WP-30
                         # P1.29).
                         "_dash_csp_meta", "_dash_served_template",
                         "_dash_csp_served", "_dash_new_nonce", "_dash_nonce_scripts",
                         "_dash_server_transforms",
                         # The served dashboard's key (WP-29 P0.12a): made,
                         # checked, compared in constant time, and named in
                         # a 127.0.0.1 link.
                         "_dash_new_token", "_dash_token_valid",
                         "_dash_token_matches", "_dash_tokenized_url",
                         # The websocket origin check made exact under a
                         # Bokeh whose matcher is not (bokeh 3.8).
                         "_dash_strict_match_host",
                         "_dash_harden_origin_check",
                         # Whether tornado asks that check about a
                         # same-origin page at all (6.6 does not).
                         "_dash_tornado_admits_same_origin",
                         "_dash_bokeh_window", "_dash_bokeh_check",
                         # WP-31 I4: the version note of a hand-run app.
                         "_dash_dep_versions", "_dash_hand_run_note",
                         "_dash_bokeh_shown", "_dash_unsigned_scripts",
                         "_dash_check_served_template", "_dash_check_auth_internals",
                         # The resource limits, read from the spec and
                         # applied where the app groups and lists (WP-19).
                         "_dash_limits", "_dash_limit_hint",
                         # WP-30 P1.31a: the session cap and idle time,
                         # the process holder, the slots, the 503 gate and
                         # the data decoded once per process.
                         "_dash_session_cap_value", "_dash_minutes_value",
                         "_dash_session_defaults", "_dash_served_state",
                         # bokeh serve clears a session's module: what it
                         # leaves in the process reads names of its own.
                         "_dash_rehome",
                         "_dash_session_open", "_dash_session_release",
                         "_dash_idle_due", "_dash_cap_auth",
                         "_dash_shared_payload",
                         "_dash_dropdown_values",
                         # GAPS2 X1: the one test of "numeric column" a
                         # dropdown's value and mask share.
                         "_dash_filter_numeric",
                         # GAPS2 E2: which filters apply to a target (a
                         # graph, a by() panel, a link group's shared
                         # source, a KPI, an aggregate or a derived layer),
                         # so every target is masked on every move by
                         # exactly the filters that do not exclude it.
                         "_dash_filter_applies", "_dash_widgets_for",
                         "_dash_filter_truncation_note", "_dash_by_groups",
                         # The by() panels twoway leaves out (S3 batch).
                         "_dash_by_panel_dropped",
                         # The document: order, cells, tabs, header.
                         "_dash_layout_order", "_dash_auto_grid_cols",
                         "_dash_kpi_keys",
                         "_dash_layout_cell",
                         "_dash_graph_options_of",
                         # link() and exclude(), read by the saved
                         # renderer's rules.
                         "_dash_link_names", "_dash_excluded",
                         # A link group's source and views after a move.
                         "_dash_view_positions", "_dash_linked_views",
                         "_dash_refresh_linked", "_dash_own_redrawn_views",
                         # A linked figure's own alpha when nothing is
                         # selected, the same in both renderers (WP-28 E14).
                         "_dash_dim_nonselection",
                         # An unlinked layer's own rows after a move.
                         "_dash_refresh_unlinked", "_dash_keep_jitter",
                         "_dash_parse_tabs", "_dash_tab_panels",
                         # by()'s shrink and its array's CSS (WP-31 D10b).
                         "_dash_by_shrink_factor", "_dash_short_side_share",
                         # WP-45 GW-6: the graph region's margin box.
                         "_dash_graph_margin_pct", "_dash_inner_ratio",
                         "_dash_graph_region_box",
                         # WP-45 GW-6: its outline, and a box's margin.
                         "_dash_graph_outline", "_dash_outline_css",
                         "_dash_by_array_styles",
                         # A tab's own layout() (WP-31 D14).
                         "_dash_tab_layout", "_dash_tab_grid",
                         "_dash_header_fragments", "_dash_header_models",
                         # layout(bs): the saved page's reader of the rows
                         # and spans, and the 12-column grid they are
                         # placed on when served (WP-21).
                         "_dash_is_bs_layout", "_dash_layout_cells",
                         "_dash_auto_bs_layout",
                         "_dash_parse_bs_layout", "_dash_bs_grid_cells",
                         "_dash_bs_grid",
                         # The saved page's own class rules for a bs cell's
                         # span and KPI cell height, and the served grid's
                         # stylesheet built from them (WP-28 E14): without
                         # these the served grid calls a name that is not
                         # in the app, a NameError in every session.
                         "_md_span", "_cell_height_class",
                         "_dash_bs_cell_classes", "_dash_bs_grid_css",
                         # The name every grid's save button writes: the
                         # cell and tab helpers above call it, and so does
                         # the grid make_document builds (WP-21).
                         "_dash_save_filename", "_dash_name_save",
                         # D67: the page's one toolbar, laid over it.
                         "_dash_one_toolbar",
                         # WP-31 H2x: the composite export and print.
                         "_dash_layout_walk", "_dash_add_composites",
                         # WP-32: a brush made while a move waits.
                         "_dash_sel_snapshot", "_dash_sel_held",
                         "_dash_sel_restore",
                         "_dash_print_models",
                         # Every grid's fit to its width (TR-27.2).
                         "_dash_reflow",
                         # by() axes and keys (WP-30 P1.15c).
                         "_dash_by_axes_options", "_dash_by_axis_flags",
                         "_dash_by_axis_side", "_dash_by_outer_axes",
                         "_dash_by_cell", "_dash_by_title_cell",
                         "_dash_by_glyph_fields", "_dash_by_clone_renderers",
                         "_dash_by_clock_side", "_dash_by_legend_cell",
                         "_dash_by_key_share", "_dash_by_indiv_sides",
                         "_dash_cvar_relevel", "_dash_cvar_plans",
                         "_dash_cvar_tick_spec",
                         "_dash_cvar_bins_layer",
                         "_dash_cvar_bar_palette",
                         "_dash_cvar_drop_nonpositive_ticks",
                         "_dash_cvar_kept_ids",
                         "_dash_by_fit_hook",
                         "_dash_by_keys", "_dash_by_layout_options",
                         "_dash_by_colour_bar_cell",
                         # WP-31 D10: by()'s regions, legend, labels.
                         "_dash_by_region_options", "_dash_by_apply_regions",
                         "_dash_by_panel_matches",
                         "_dash_by_compass_location",
                         "_dash_by_subtitle_format",
                         # WP-31 D3b: a panel label at ring(0).
                         "_dash_by_label_inside",
                         "_dash_by_side", "_dash_by_side_grid",
                         # WP-54 TR-54.9a: _dash_by_side asks whether the
                         # graph is a panel grid.
                         "_dash_panel_grid",
                         "_dash_by_ruler_column", "_dash_by_panel_borders",
                         "_dash_by_ytitle_room", "_dash_by_ylabel_room",
                         "_dash_by_left_strips",
                         "_dash_by_beside_borders", "_dash_by_row_gaps",
                         "_dash_by_stack_hook", "_dash_by_stack_hooks",
                         "_dash_walked", "_dash_refs",
                         "_dash_made_order", "_dash_tool_order",
                         # The arrowheads' document_ready hooks (WP-31 C1).
                         "_dash_arrow_head_hooks",
                         # D80 batch 17: whether a filled head's outline
                         # covers it.
                         "_dash_arrow_band",
                         "_dash_by_label_box", "_dash_by_label_rows",
                         # The columns a layer's options name.
                         "_dash_mlabel_names", "_dash_option_columns",
                         "_dash_mlabvpos_name",
                         "_dash_attach_labels",
                         "_dash_is_swatch",
                         # Sub-options: honoured or named, in one text.
                         "_textbox_size", "_textbox_color",
                         # D80 batch 14: a text box's colour notes.
                         "_dash_textbox_colour_notes",
                         "_parse_scale_range",
                         "_dash_report_suboptions",
                         # colorcuts()/colorlevels()/colorvarminmax and the
                         # colour key's own zlabel()/ztitle()/zscale()
                         # (GAPS2 X2): the cut arithmetic, the binning and
                         # the colour-key applier -- one text, both modes.
                         "_dash_colorvar_cuts", "_dash_colorvar_bins",
                         "_dash_colorvar_step_index",
                         "_dash_colorvar_domain", "_dash_colorvar_domain_ids",
                         "_dash_colorvar_field",
                         # WP-30 P1.23b: the colour key's units and
                         # text, the computed tooltips' formats.
                         "_dash_key_format", "_dash_key_ticks",
                         "_dash_hist_measure", "_dash_fallback_format",
                         "_dash_apply_z_options",
                         "_dash_subopt_name", "_dash_silent_subopt",
                         "_dash_subopt_canon", "_dash_subopt_resolve",
                         "_dash_subopt_arg",
                         "_dash_legend_unsupported", "_dash_textbox",
                         "_dash_textbox_or_default",
                         "_dash_textbox_place",
                         "_dash_textbox_position", "_dash_textbox_margin_px",
                         "_dash_ring_value", "_dash_legend_ring",
                         "_dash_ring_tag", "_dash_ring_of_tag",
                         "_dash_textbox_place_align",
                         "_dash_textbox_angle", "_dash_textbox_turned_anchor",
                         "_dash_textbox_label", "_dash_textbox_needs_label",
                         "_dash_textbox_margin_rel",
                         "_dash_textbox_style",
                         "_dash_textbox_insert", "_dash_textbox_draw",
                         "_textbox_canon", "_dash_route_axis_titles",
                         "_dash_figure_title", "_dash_style_axis_titles",
                         "_dash_axis_title_look", "_dash_tb_orient",
                         "_dash_axis_title_label",
                         "_dash_axis_title_slot", "_dash_axis_title_room",
                         "_dash_axis_title_screen_pad",
                         "_dash_axis_title_label_pad",
                         "_dash_is_axis_title_option",
                         "_dash_text_annotations", "_dash_edge_titles",
                         # S3 batch 10: the note box's margin.
                         "_dash_note_box_room",
                         "_dash_edge_title_up",
                         "_dash_scale_spec",
                         "_dash_added_text", "_dash_added_text_opts",
                         "_dash_text_box_fit", "_dash_added_text_edge",
                         "_dash_apply_scale_ranges",
                         # the copied _dash_route_axis_titles reads the
                         # axis word as twoway does (WP-29 P0.5)
                         "_dash_axis_number", "_dash_axis_word",
                         "_dash_axis_words",
                         "_dash_reference_lines",
                         "_dash_contour_gen_of",
                         "_dash_contour_gen_lines",
                         # WP-31 K6: accessible names and the tabs' keys.
                         "_dash_aria", "_dash_figure_name",
                         "_dash_name_figure", "_dash_tabs_keys_hook",
                         "_dash_slider_names_hook",
                         "_dash_legend_title_png_hook",
                         # S3 batch 15: a by() graph's PNG export.
                         "_dash_by_png_hook",
                         # S3 batch 17: the right-hand y title's paint.
                         "_dash_axis_title_up_hook",
                         # WP-31 H3: the served bundle without MathJax.
                         "_dash_drop_mathjax",
                         # WP-31 H4: the bundle note.
                         "_dash_env_bundle_note",
                         # WP-31 H2t: a graph's data table.
                         "_dash_table_spec", "_dash_table_vars",
                         "_dash_table_text_frame", "_dash_data_table",
                         # WP-31 H2f: the filter options, the MultiChoice
                         # label and the reset button.
                         "_dash_dropdown_options", "_dash_multi_label",
                         "_dash_filter_reset_button",
                         # WP-31 H2l: link groups, brush(filter), bin rows.
                         "_dash_link_groups", "_dash_brush_mode",
                         "_dash_hist_bin_rows",
                         # Stata's own #N ticks at build (WP-31 D15).
                         "_dash_stata_pick", "_dash_stata_tick_table",
                         "_dash_stata_num",
                         "_dash_stata_oracle", "_dash_stata_oracle_kept",
                         "_dash_stata_row_key",
                         "_dash_stata_ticks_of",
                         # D1d: the outer axes' minor-label pool.
                         "_dash_minor_pool_size",

                         "_dash_lpoly_degree_frozen",
                         "_lpoly_fit_degree",
                         "_dash_fn_panel_spec",
                         "_dash_contour_zrange_of", "_dash_by_contour_zranges",
                         "_dash_by_contour_gen_cuts", "_dash_by_zrange_spec",
                         "_dash_by_first_zranges",
                         "_dash_by_key_of", "_dash_fit_panel_spec",
                         "_dash_contour_panel_spec",
                         "_dash_rarea_one_bound",
                         # D80 batch 6: rarea's stairs under cmissing(y).
                         "_dash_rarea_stairs_columns",
                         # extended missing values .a-.z (WP-31 G1).
                         "_dash_attach_missing_codes", "_dash_code_text",
                         "_dash_add_code_text", "_dash_label_key",
                         "_dash_with_codes",
                         # %tC through Stata's leap seconds and the graph
                         # set font faces (WP-31 G2).
                         "_dash_tc_from_tC",
                         "_dash_build_dp",
                         "_dash_gt_fonts_of", "_dash_page_fonts",
                         "_dash_dp_fmt", "_dash_cache_dp",
                         "_dash_page_settings", "_dash_page_dp",
                         # dot's rows in the axis plan (WP-31 B5c).
                         "_dash_dots_plan",
                         # minor labels on an outer axis (WP-31 D1b).
                         "_dash_axis_innermost",
                         # axes 3-9 of dates (WP-31 C10e).
                         "_dash_extra_date_axes",
                         # weighted marker sizes (WP-31 C9).
                         "_dash_rescale_wsizes",
                         # colorvar()'s colour rule, clegend() and
                         # pcycle() (WP-31 C8b).
                         "_dash_colorrule_parse", "_dash_colour_intensity",
                         "_dash_colorrule_palette", "_dash_colorrule_default",
                         # WP-31 C8c: a hue keeps the begin shade.
                         "_dash_colorrule_sv",
                         # SchemeParser's own reads: a user scheme's
                         # colorvar() default (C8c) and the style rows a
                         # spec reaches (E10), named as both renderers
                         # name a scheme.
                         "_dash_zyx2_derive", "_dash_scheme_choice",
                         "_resolve_scheme_name", "_dash_scheme_dirs_of",
                         "_dash_clegend_opts", "_dash_pcycle",
                         # WP-42 CV-3: the axis-style colour key cell.
                         "_dash_key_range", "_dash_key_ends",
                         "_dash_key_cell_extent", "_dash_key_cell",
                         "_dash_key_bin_centres",
                         "_dash_key_levels_layout", "_dash_key_bins_layout",
                         "_dash_key_zlabel", "_dash_key_zextras",
                         "_dash_key_zx_ends",
                         "_dash_key_wrap",
                         "_dash_key_hold_shape", "_dash_key_scale_entries",
                         "_dash_key_below_fit", "_dash_key_suboptions",
                         "_dash_key_cell_data", "_dash_key_cell_reside",
                         "_dash_clegend_px", "_dash_clegend_size",
                         # a filled layer's vertices under cmissing(n) and
                         # rarea's connect() (WP-31 C6).
                         "_dash_fill_rebuild",
                         "_dash_insert_breaks",
                         "_dash_fill_split",
                         # the saved rebuild's gap record (WP-31 H1).
                         "_dash_fill_join",
                         "_dash_fit_points_of",
                         # a layer's yaxis()/xaxis() numbers (WP-31 C10b;
                         # the tie is _dash_axis_groups', C10c).
                         "_dash_axis_numbers",
                         # axes 3-9: numbers, tied groups, the axisn
                         # options, sides, tied range names (WP-31 C10c).
                         "_dash_axis_nos", "_dash_axis_no",
                         "_dash_axis_groups", "_dash_axisn_value",
                         "_dash_axis_side_default", "_dash_range_canonical",
                         "_dash_refline_instances", "_dash_by_tokens_commas",
                         "_dash_refline_draw",
                         # xline/yline extent (WP-30 P1.21b).
                         "_dash_refline_extent_flags",
                         "_dash_refline_extents", "_dash_refline_margin",
                         "_dash_refline_copies", "_dash_refline_positions",
                         "_dash_refline_tally", "DashLimitError",
                         "_dash_display",
                         # plotregion()/graphregion()/bgcolor(): the
                         # saved renderer's region reader, one for both
                         # modes (WP-30 P1.20a), quotes off an RGB triplet.
                         "_dash_unquoted", "_dash_region_table",
                         "_dash_region_spec", "_dash_region_blend",
                         "_dash_apply_regions",
                         # WP-45 ST-21: graphregion's inner line, lalign().
                         "_dash_region_align", "_dash_graph_inner_line",
                         "_dash_plot_line_align",
                         "_resolve_kpi_color", "_sanitize_css_color",
                         "_dash_kpi_card_html",
                         # An image panel's markup and Div (WP-33 33-06).
                         "_dash_image_html", "_dash_image_div",
                         "_dash_image_link_ok",
                         "_dash_warn_filter_missing", "_dash_warn_filter_type",
                         # The filter() reader and the two helpers it calls.
                         "_dash_filter_split", "_dash_filter_label",
                         "_dash_parse_filter_raw",
                         # G5 (WP-28): every renderer name check (by(),
                         # filter(), exclude(), hover(), _drawn_field,
                         # colorvar) now calls this Unicode-aware check.
                         "_dash_is_stata_name",
                         # --port validator: the app's own _dash_arg_parser
                         # and __main__ share this with the launcher and
                         # main() (GAPS2 F1), so the range is refused the
                         # same way everywhere a port is read.
                         "_dash_port_value",
                         # WP-29 P0.13 F2: the app stops when the program
                         # that started it ends (--parent-watch).
                         "_dash_watch_parent",
                         # WP-29 P0.12a: the two gates and what they read,
                         # the log redaction, the opener and the key line
                         # (_dash_one_value .. _dash_read_token_line); the
                         # self-made key's private page, announcement,
                         # process holder and bokeh serve key (ratified
                         # 01oct2026).
                         "_dash_one_value", "_dash_env_token",
                         "_dash_ws_payload", "_dash_request_token",
                         "_dash_token_auth", "_dash_session_token_ok",
                         "_dash_redact_query", "_dash_redact_access_record",
                         "_dash_install_access_log_redaction",
                         "_dash_redirect_page", "_dash_open_tokenized",
                         "_dash_read_token_line", "_dash_private_page",
                         "_dash_announce_key", "_dash_process_key",
                         "_dash_bokeh_serve_key",
                         # WP-47 47-02: the varlabel strings (MS-2) and
                         # a variable's label graph-wide (MS-3).
                         "_dash_varlabel_words", "_dash_varlabel_group",
                         "_dash_graph_varlabels",
                         # and the marker labels' varformat (MS-5).
                         "_dash_mlabel_varformat",
                         # and the emptied layers' titles (DG-7).
                         "_dash_empty_layers", "_dash_mark_empty_layers"):
            if _fn_name in _emitted_names:
                continue
            _fn = getattr(_mod, _fn_name, None)
            if _fn is None:
                continue
            out += _dash_copied_lines(_fn)
            out += ["", ""]

        # The three classes, in dependency order.
        for _cls in (OptionTranslator, SchemeParser, GlyphMapper):
            out += _dash_source_of(_cls).rstrip("\n").split("\n")
            out += ["", ""]

        # The scheme, as a property dict rather than a file. SchemeParser
        # reads .scheme files from disk; an app that has been moved, or a
        # machine without dash installed, has none. __new__ plus the parsed
        # properties gives a REAL SchemeParser with no file access, so the
        # served figure is styled by the same code the saved one is.
        out += [
            "_SCHEME_PROPS = %r" % (dict(getattr(self.scheme, "_props", {})),),
            "# WP-31 E10 (A24): the style files' rows, read where the app",
            "# was built; the app reads no style file.",
            "_DASH_STYLE_ROWS = %r" % (
                dict(getattr(self, "_style_rows_app", {}) or {}),),
            "_DASH_SCHEME_IS_FALLBACK = %r"
            % (bool(getattr(self.scheme, "is_fallback", False)),),
            "_DASH_SCHEME_REQUESTED = %r" % (self.scheme_requested,),
            "",
            "",
            "def _dash_build_scheme():",
            '    """The dashboard\'s scheme, rebuilt without touching the disk."""',
            "    _s = SchemeParser.__new__(SchemeParser)",
            "    _s._props = dict(_SCHEME_PROPS)",
            "    _s.name = %r" % (getattr(self.scheme, "name", "s2color"),),
            "    _s.is_fallback = _DASH_SCHEME_IS_FALLBACK",
            "    _s._embedded_style_rows = _DASH_STYLE_ROWS",
            "    _s._init_properties()",
            "    return _s",
            "",
            "",
            "# Provenance travels with the properties.  This used to be\n"
            "# the literal False, so an app built where no .scheme file\n"
            "# could be read was indistinguishable from a healthy one --\n"
            "# and the resolution warning is emitted in the BUILDER's\n"
            "# process, so whoever later runs the app was told nothing.",
            "# WP-30 P1.26b: a process this app owns -- python app.py, dash",
            "# serve's child, bokeh serve -- prints each of its dash notes once",
            "# as a (note:  dash: ...) line on stderr, whatever its warnings",
            "# filters say; a process that imports the app, and a build's trial,",
            "# keep their own warnings.",
            "if not _DASH_TRIAL and (__name__ == '__main__'",
            "                        or __name__.startswith('bokeh_app_')):",
            "    _dash_app_note_hook()",
            "",
            "if _DASH_SCHEME_IS_FALLBACK and not _DASH_TRIAL:",
            "    warnings.warn(",
            "        \"dash: this app was built where no .scheme file \"",
            "        \"could be read. You asked for %s; it is drawing \"",
            "        \"dash's built-in fallback properties, not that \"",
            "        \"scheme. Reinstall dash or run dash_setup, then \"",
            "        \"rebuild the app.\" % (_DASH_SCHEME_REQUESTED,),",
            "        UserWarning, stacklevel=2,",
            "    )",
            "",
            "",
            "_DASH_SCHEME = _dash_build_scheme()",
            "# WP-45 ST-7: the leaf style rows the readers look in.",
            "_DASH_LEAF_SOURCE[0] = _DASH_SCHEME",
            "_DASH_MAPPER = GlyphMapper(scheme=_DASH_SCHEME)",
            "",
            "",
            "# Each graph's own scheme(), as a property dict per distinct name",
            "# (WP-30 P1.25.6), swapped in for each figure and each redraw as",
            "# the saved renderer's _make_figure swaps it.",
            "_GRAPH_SCHEME_PROPS = %r" % ({
                raw: {"name": s.name, "is_fallback": bool(s.is_fallback),
                      "props": dict(s._props)}
                for raw, s in sorted(
                    getattr(self, "graph_schemes", {}).items())},),
            "",
            "_DASH_GRAPH_SCHEMES = {}",
            "# Each (scheme, size reference) a figure draws at (WP-31 E11).",
            "_DASH_REF_SCHEMES = {}",
            "",
            "",
            "def _dash_graph_scheme(raw):",
            '    """The parser for a graph\'s scheme() *raw*, rebuilt as',
            "    _dash_build_scheme builds one, or None for the dashboard's.\"\"\"",
            "    _e = _GRAPH_SCHEME_PROPS.get(raw)",
            "    if _e is None:",
            "        return None",
            "    _s = _DASH_GRAPH_SCHEMES.get(raw)",
            "    if _s is None:",
            "        _s = SchemeParser.__new__(SchemeParser)",
            "        _s._props = dict(_e['props'])",
            "        _s.name = _e['name']",
            "        _s.is_fallback = _e['is_fallback']",
            "        _s._embedded_style_rows = _DASH_STYLE_ROWS",
            "        _s._init_properties()",
            "        _DASH_GRAPH_SCHEMES[raw] = _s",
            "    return _s",
            "",
            "",
            "def _dash_under_graph_scheme(g, fn, *args, **kwargs):",
            '    """fn(*args, **kwargs) drawn in graph g\'s own scheme, its',
            "    notes in twoway's order (D80 batch 18, _dash_note_hold).\"\"\"",
            "    _dash_note_hold()",
            "    try:",
            "        return _dash_under_graph_scheme_1(g, fn, *args, **kwargs)",
            "    finally:",
            "        # A figure's own: the graph's held notes with it.",
            "        _dash_note_release(g if getattr(fn, '__name__', '')",
            "                           == '_dash_figure_for' else None)",
            "",
            "",
            "def _dash_under_graph_scheme_1(g, fn, *args, **kwargs):",
            '    """fn(*args, **kwargs) drawn in graph g\'s own scheme."""',
            "    global _DASH_SCHEME",
            "    _go = (g or {}).get('graph_options')",
            "    if not isinstance(_go, dict):",
            "        _go = {}",
            "    _s = _dash_graph_scheme(str(_go.get('scheme', '') or '').strip())",
            "    # On the recompute worker (WP-30 P1.31b): the plan's own mapper and",
            "    # scheme, never the module's, which a build on the loop may swap.",
            "    _cm = getattr(_DASH_CTX, 'mapper', None)",
            "    # WP-31 E11 (D29): the figure's own size reference, min(xsize,",
            "    # ysize), through a copy of the scheme drawn at it.",
            "    _b = _s if _s is not None else (",
            "        _DASH_CTX.scheme if _cm is not None else _DASH_SCHEME)",
            "    _r = _dash_scheme_at_ref(_b, _dash_ref_in(_go,",
            "        getattr(_b, 'graphsize_x', None), getattr(_b, 'graphsize_y', None)),",
            "        _DASH_REF_SCHEMES)",
            "    if _r is not _b:",
            "        _s = _r",
            "    if _s is None:",
            "        return fn(*args, **kwargs)",
            "    if _cm is not None:",
            "        _csaved = (_DASH_CTX.scheme, _cm.scheme)",
            "        _DASH_CTX.scheme = _cm.scheme = _s",
            "        try:",
            "            return fn(*args, **kwargs)",
            "        finally:",
            "            _DASH_CTX.scheme, _cm.scheme = _csaved",
            "    _saved = (_DASH_SCHEME, _DASH_MAPPER.scheme)",
            "    _DASH_SCHEME = _s",
            "    _DASH_MAPPER.scheme = _s",
            "    try:",
            "        return fn(*args, **kwargs)",
            "    finally:",
            "        _DASH_SCHEME, _DASH_MAPPER.scheme = _saved",
            "",
        ]
        return out

    @staticmethod
    def _shared_stat_lines() -> "list[str]":
        """Emit the renderer's own statistical helpers into the app.

        Not a transcription -- ``inspect.getsource`` copies the SAME source
        text the standalone renderer runs, so the two cannot drift.  Every
        one of these is a module-level function (or, for ``_KERNELS``, a
        module-level literal) with no dependency beyond ``math`` and
        ``numpy``, both of which the generated app already imports.

        They existed here before as hand-written copies that had been left
        behind when S07 rewrote the originals to Stata's rules.  Measured on
        a 74-observation fixture:

        * kdensity used ``scipy.stats.gaussian_kde`` -- a Gaussian kernel on
          Scott's rule, neither Stata's kernel nor Stata's bandwidth -- and
          read neither ``kernel()`` nor ``bwidth()``.
        * mband drew 15 bands where Stata draws 9, each at the bin midpoint
          rather than the band's own median x.
        * lowess ran at ``frac=0.5``; Stata's default is 0.8.
        * the lfitci band was 0.0015 wide where standalone's is 1.39, and
          did not move with ``level()``.
        """
        import sys as _sys

        out: "list[str]" = [
            "# ---- Statistical helpers, copied verbatim from dash_render.py ----",
            "#",
            "# inspect.getsource, not a transcription: the standalone renderer",
            "# and this file run the SAME text, so a change to Stata's rules",
            "# cannot land in one mode and not the other.",
            "",
        ]

        # _KERNELS is a module-level dict of lambdas, so repr() cannot carry
        # it; the assignment's own source is sliced out of the file instead.
        out += _dash_kernels_lines()
        out += ["", ""]

        out += ["_FIT_GRID = %d" % _FIT_GRID, "",
                # WP-31 C11: lpoly's weight threshold (the page's
                # lpoly rules read their own spliced copy).
                "_LPOLY_WEIGHT_EPS = %r" % (_LPOLY_WEIGHT_EPS,), "",
                # WP-31 D35: lpoly's fitted-degree bound.
                "_LPOLY_DEGREE_FIT_MAX = %d" % _LPOLY_DEGREE_FIT_MAX, "",
                "# The style notes already raised this document, keyed",
                "# (option, value, what); _dash_reset_notes clears it at the",
                "# top of make_document, as DashRenderer.render() does.",
                "_DASH_NOTED = set()",
                "# D80 batch 7: the place the notes raised next belong to.",
                "_DASH_NOTE_PLACE = __import__('threading').local()",
                # D80 batch 14: the stylelist options noted once each y.
                "_DASH_STYLELIST_NOTE_OPTS = %r" % (
                    _DASH_STYLELIST_NOTE_OPTS,), "",
                # WP-47 basic:PT-6: the marker size floor and the words.
                "_DASH_MIN_MARKER_PX = %r" % (_DASH_MIN_MARKER_PX,),
                "_DASH_STROKE_ALIGNS = %r" % (_DASH_STROKE_ALIGNS,),
                # WP-47 DG-12: the size-zero weighted marker's ring.
                "_DASH_ZERO_WEIGHT_PX = %r" % (_DASH_ZERO_WEIGHT_PX,), "",
                # WP-47 PIC-2: twoway's marker shapes.
                "_DASH_MARKER_PATHS = %r" % (_DASH_MARKER_PATHS,),
                "_DASH_MARKER_DEFS = %r" % (_DASH_MARKER_DEFS,),
                # WP-47 PIC-9: an empty histogram bin draws nothing.
                "_DASH_EMPTY_BIN_JS = %r" % (_DASH_EMPTY_BIN_JS,), "",
                # The contour surface's bounds (WP-31 B4a): before the
                # helpers whose defaults read them.
                "_DASH_CONTOUR_EXACT_MAX = %d" % _DASH_CONTOUR_EXACT_MAX,
                "_DASH_CONTOUR_FALLBACK_N = %d" % _DASH_CONTOUR_FALLBACK_N,
                "_DASH_CONTOUR_HAIRLINE = %r" % (_DASH_CONTOUR_HAIRLINE,),
                "_DASH_CONTOUR_INTERPS = %r" % (_DASH_CONTOUR_INTERPS,),
                # WP-31 B4b: the note a contour above the cap prints.
                "_DASH_CONTOUR_CAP_NOTE = %r" % (_DASH_CONTOUR_CAP_NOTE,),
                "", ""]

        # ARCH-4 option B: the page's library and the engine that runs it,
        # for the copied functions that call the page's rules.  The app
        # imports nothing from the package, so the library's text is
        # written in, compressed.
        out += ["_DASH_JS_LOCK = __import__('threading').RLock()"]
        out += ["_DASH_JS = %r" % ({k: ({} if k == "memo" else None)
                                    for k in _DASH_JS},),
                "_DASH_JS_MEMO_MAX = %d" % _DASH_JS_MEMO_MAX,
                "_DASH_JS_HEAP_MB = %d" % _DASH_JS_HEAP_MB,
                "_DASH_JS_HARD_LIMIT = %d" % _DASH_JS_HARD_LIMIT,
                "_DASH_JS_STATA_RUNS = %d" % _DASH_JS_STATA_RUNS,
                "_DASH_JS_IN_MIN = %d" % _DASH_JS_IN_MIN,
                "_DASH_JS_GLUE = %r" % (_DASH_JS_GLUE,),
                "_DASH_JS_LIBRARY_Z = %r" % (_dash_js_library_z(),), "", "",
                # The app's own reader: it carries the library compressed
                # and nothing to cut it from (the package's reader does).
                "def _dash_js_library_text():",
                '    """The page\'s library: the app\'s own compressed copy."""',
                "    return _dash_js_library_unz(_DASH_JS_LIBRARY_Z)", "", ""]
        out += _dash_copied_lines(DashJsError) + ["", ""]
        out += _dash_copied_lines(DashStandIn) + ["", ""]
        out += _dash_copied_lines(_DashJsRefs) + ["", ""]
        out += _dash_copied_lines(_DashJsText) + ["", ""]
        out += _dash_copied_lines(_DashJsIn) + ["", ""]
        out += ["DASH_JS_IDENTITY = object()",
                "_DASH_STANDIN_PROPS = %r" % (_DASH_STANDIN_PROPS,), "", ""]
        for _fn in (_dash_js_library_unz, _dash_js_engine, _dash_js_start,
                    _dash_js_close,
                    _dash_js_number_text, _dash_js_key, _dash_js_enc,
                    _dash_js_rows, _dash_js_dec, _dash_js_big, _dash_js_run,
                    _dash_js, _dash_js_map,
                    _dash_js_after, _dash_standin_of, _dash_standin_same,
                    _dash_standin_models, _dash_standin_back,
                    _dash_js_on_models,
                    _dash_js_memo, _dash_js_stata,
                    _dash_fmt_value, _dash_fmt_arg, _dash_fmt_texts,
                    _dash_stata_values_of, _dash_stata_date_texts,
                    _stat_option_float,
                    # The style note: GlyphMapper and OptionTranslator are
                    # copied by source and call it by name.  With it the
                    # once-per-render set's helpers, and the graph-level
                    # colour and proportion readers the figure block calls.
                    _dash_style_note, _dash_warn_once, _dash_reset_notes,
                    _dash_note_place, _dash_by_notes, _dash_note_folds,
                    # D80 batch 18: a figure's notes in twoway's order.
                    _dash_note_hold, _dash_note_release,
                    # WP-47 basic:PT-6: the outline alignment's rule.
                    _dash_stroke_grow, _dash_stroke_align,
                    # WP-47 PIC-2: the marker shapes' defs.
                    _dash_marker_defs,
                    # WP-47 basic:PT-11: contour's zvarlabel() key title.
                    _dash_zvarlabel,
                    _dash_numkeys, _dash_kde_omit_keep, _dash_bar_span,
                    _dash_graph_color, _dash_ref_in, _dash_scheme_at_ref,
                    _dash_figure_aspect, _dash_scale_factor,
                    _dash_scale_columns, _dash_apply_scale, _dash_frame_aspect,
                    # S3 batch 3: bmargin()'s move under scale().
                    _dash_legend_bm_scale,
                    # S3 batch 11: each side's whole px under scale().
                    _dash_stack_px,
                    # WP-45 VF-4 residual: twoway's title room; S3
                    # batch 5: the row an in-band note gives back.
                    _dash_title_standoffs, _dash_band_note_room,
                    _dash_pad_sides,
                    # S3 batch 15: the text's place in its box's margins.
                    _dash_title_rows, _dash_title_inset,
                    _dash_outline_border,
                    _dash_frame_borders, _dash_frame_sizes,
                    _dash_apply_frame_aspect, _dash_overhangs, _dash_fxy_size,
                    _dash_by_fxy_px,
                    # WP-45 VF-4: the box, the unit and the follow.
                    _dash_graph_box_in, _dash_graph_follow,
                    _dash_box_margin_px,
                    _dash_border_base, _dash_frame_slack,
                    _dash_apply_figure_size,
                    # D66: the graph drawn as one picture.
                    _dash_width_scale_entries, _dash_width_scale,
                    _dash_axis_pad_less,
                    _dash_dashes_on_canvas,
                    _fit_grid,
                    # WP-31 C10a: range(. #) on the fits, and the t of a
                    # confidence level twoway draws at any value.
                    _dash_range_arg, _dash_ci_t,
                    # range(# #), read the one way for the fitted lines'
                    # grid and for kdensity's span (WP-23).
                    _dash_range_pair,
                    # lpolyci's level and seed readers (its band was a
                    # bootstrap until WP-29 P0.9; qfitci's fallback and
                    # jitter still read the seed).
                    _resolve_level, _dash_session_level,
                    _dash_histogram_ymode, _resolve_seed, _jitter_seed,
                    _stata_kde_bandwidth, _kde_curve,
                    # _KERNELS' entries call the page's kernel.
                    _dash_kernel,
                    _mband_default_bands,
                    _histogram_heights,
                    # WP-18: the weight readers, the one weighted least
                    # squares the fitted lines' bands are built from, the
                    # band's standard-error choice and the median spline's
                    # natural cubic spline.  GlyphMapper calls every one of
                    # them by name; a helper left behind here is a NameError
                    # on the served page at draw time, not at build time.
                    _dash_weight_spec, _dash_weight_norm,
                    _dash_lpoly_weights,
                    # WP-29 P0.7: lpoly's rule-of-thumb bandwidth and the
                    # local fit's kept columns; the served recompute after
                    # every filter move calls them.
                    _lpoly_rot_constant,
                    _lpoly_rot_detail,
                    _lpoly_kept_columns,
                    # WP-29 P0.9: lpolyci's analytic band (eq. 4) -- the
                    # kernel weights, the local fits on Part C's columns,
                    # the standard error and Stata's invnormal.
                    _lpoly_se,
                    _dash_invnormal,
                    _dash_wls, _dash_fitci_std,
                    _dash_fitci_se, _natural_cubic_spline,
                    # lfit's line, mspline's points and the grids of
                    # kdensity, lpoly and lpolyci: the page's own rules.
                    _dash_lfit_line, _dash_mspline_grid, _dash_linspace,
                    # WP-31 B4a: twoway contour's surface (grid, duplicate
                    # rule, thin-plate spline, Shepard, the cap); S26's
                    # mappers call it in both renderers.
                    _dash_contour_points,
                    _dash_contour_fallback_grid, _dash_contour_interp,
                    _dash_contour_surface,
                    # WP-31 B4b: the cuts, colours, lines and key ends
                    # map_contour draws with, in both renderers.
                    _dash_contour_zticks, _dash_contour_cuts,
                    _dash_contour_cut_rule, _dash_contour_bar_follow,
                    _dash_contourline_legend_follow,
                    _dash_contour_band_colours, _dash_contour_key_state,
                    # WP-32: the stale cue of a fit drawn from Stata's
                    # points, built and followed on the served page.
                    _dash_stale_cue_title, _dash_points_stale_models,
                    _dash_points_stale_follow,
                    # WP-32: what a layer evaluates, on its scale.
                    _dash_tag_eval_extent, _dash_eval_values,
                    _dash_contour_colours, _dash_contour_line_style,
                    # S3 batch 5: a colour list extended as twoway does.
                    _dash_colorlist_count, _dash_colorlist_extend,
                    _dash_contour_fill_levels, _dash_is_horizontal_opts,
                    # ARCH-4 option B task 5a: the page's cutter draws
                    # contour's bands and lines.
                    _dash_contour_page_cut,
                    # WP-32: contour's boundary lines.
                    _dash_contour_parts,
                    # qfit's and qfitci's shared design (the WP-18 review).
                    _qfit_design,
                    # Stata's `if' grammar and its arithmetic operators.  The
                    # standalone renderer translates both before parsing; this
                    # file did neither, so `if inlist(rep78,1,2)' filtered
                    # nothing and `function y = x^2' drew nothing at all.
                    #
                    # The two masking helpers come WITH _stata_if_to_pandas:
                    # it calls them, and a copied function whose callees stay
                    # behind raises NameError on the served page rather than
                    # here, where it would be noticed.  So does the reader of
                    # Stata's logical operators (24sep2026).
                    _mask_string_literals, _unmask_string_literals,
                    _stata_logic_to_pandas,
                    _stata_if_to_pandas,
                    # WP-30 P1.31a: the estimator memo the app wraps
                    # lowess, fpfit and lpoly in.
                    _dash_memo_key, _dash_memo_wrap,
                    # WP-46 RH-3: a recast range layer's second bound.
                    _dash_bound_extent):
            out += _dash_copied_lines(_fn)
            out += ["", ""]

        # Four of them are staticmethods on a class.  Their bodies reference
        # no self or cls, so dropping the decorator makes each a module-level
        # function of the same name -- again the SAME text.
        #
        # _kpi_statistic is here because `dash kpi' accepts fifteen statistics
        # (dash.ado's `valid_stats') and the hand-written copy this file used
        # to carry knew ten.  var(), cv(), iqr() and skewness() each drew a
        # card reading `.' under `dash serve' and a number under `dash build',
        # p25/p75 disagreed because the copy used pandas' linear interpolation
        # rather than Stata's percentile, and `count' over a filtered-to-empty
        # selection read `.' where standalone reads 0.
        for _sm in (GlyphMapper._histogram_grid,
                    GlyphMapper._default_lpoly_bwidth,
                    GlyphMapper._compute_lpoly_fit,
                    GlyphMapper._bootstrap_ci,
                    DashRenderer._kpi_statistic):
            _lines = _dash_copied_lines(_sm)
            while _lines and _lines[0].strip().startswith("@"):
                _lines = _lines[1:]
            _lines = [_l.replace("GlyphMapper._", "_")
                       .replace("DashRenderer._", "_") for _l in _lines]
            out += _lines + ["", ""]

        # Whatever module-level CONSTANTS those bodies reference must come
        # with them.  Found by scanning rather than listed, so adding a
        # constant to one of the copied functions cannot leave the generated
        # app raising NameError at import -- which lpoly's old rule-of-thumb
        # constant (gone since WP-29 P0.7) did.
        _mod = _sys.modules[__name__]
        # The names used, read per line through _dash_scan_constants' cache
        # (the same pattern, line by line, as this loop ran it every build).
        _names = _dash_scan_constants(out)[0]
        _consts = []
        # The names *out* already assigns, as a plain ("NAME = ...") or an
        # annotated ("NAME: ...") assignment, read once.
        _assigned = set()
        for _l in out:
            if " =" in _l:
                _assigned.add(_l.partition(" =")[0])
            if ":" in _l:
                _assigned.add(_l.partition(":")[0])
        for _nm in sorted(_names):
            # Already written out above, as a plain or an annotated
            # assignment.  _KERNELS is the annotated one, and it holds
            # lambdas, so repr() of it is not even valid Python.
            if _nm in _assigned:
                continue
            _val = getattr(_mod, _nm, None)
            _text = _dash_literal_text(_val)
            if _text is None:
                continue                      # not expressible as a literal
            _consts.append("%s = %s" % (_nm, _text))
        if _consts:
            out = (out[:1]
                   + ["", "# Constants the copied helpers reference."]
                   + _consts + [""] + out[1:])
        return out

    def _scheme_lines(self) -> "list[str]":
        """Emit the build-time constants the generated app reads.

        The scheme itself travels as ``_SCHEME_PROPS`` (see
        ``_glyph_layer_lines``), from which the app rebuilds a real
        ``SchemeParser`` as ``_DASH_SCHEME``; every figure, legend, label
        and KPI card is styled through that object by the same methods the
        saved renderer runs.  This used to emit a second, hand-copied
        rendering of the scheme -- ``_SCHEME_COLORS``, ``_SCHEME_SYMBOLS``,
        ``_SCHEME_LINE_WIDTH``, ``_SCHEME_CHROME`` and an
        ``_dash_apply_scheme`` that re-implemented ``apply_to_figure`` --
        none of which anything read once ``_DASH_MAPPER`` existed, and
        whose one live copy drifted from the method it shadowed.
        """
        sch = self.scheme
        return [
            "# ---- Build-time constants ----",
            "#",
            "# The scheme's graphsize, for xsize() or ysize() given alone (the",
            "# other dimension is the scheme's) and for the default",
            "# proportions when neither is given, as in the saved figure.",
            "_SCHEME_GRAPHSIZE_X = %r" % (getattr(sch, "graphsize_x", None),),
            "_SCHEME_GRAPHSIZE_Y = %r" % (getattr(sch, "graphsize_y", None),),
            # Same crossover the standalone renderer uses. It was written
            # here as a bare 10000 in three places, so changing it in one
            # mode changed it in one mode.
            "_WEBGL_THRESHOLD = %r" % (_WEBGL_THRESHOLD,),
            # The dataset's Stata display formats, filtered to the ones that
            # mean something numerically.  A module-level constant because
            # _format_kpi is module-level here and has to resolve a KPI's
            # effective format the same way the saved renderer does.  The
            # dump formats _dash_load_columns keeps are kept too (WP-44
            # AX-15 residual), so an axis is written alike in both modes.
            "_NUM_FORMATS = %r" % ({
                str(_k): str(_v)
                for _k, _v in (self.spec.get("build_options", {})
                               .get("formats", {}) or {}).items()
                if _dash_fmt_writes_number(str(_v))
                or _dash_fmt_dump_writes(str(_v))},),
            # The full display-format map, custom %t pictures included
            # (WP-28 S04): _NUM_FORMATS keeps only what the writer places.
            "_FORMATS = %r" % ({
                str(_k): str(_v)
                for _k, _v in (self.spec.get("build_options", {})
                               .get("formats", {}) or {}).items()},),
            # Each variable's storage type, filled by make_document from
            # the data it loads, for the KPI writer (WP-28, GAPS2 E1).
            "_STORAGE_TYPES = {}",
        ]

    def build(self, output_path: str, port: int = 5006,
              private: bool = False,
              trial: bool = False) -> "_DashWrittenApp | None":
        """Generate the Bokeh Server app file and write it to *output_path*.

        Args:
            output_path: Destination path for the generated ``.py`` file.
            port:        Port number to embed in the ``__main__`` launch block.
            private:     Write the app 0600, as a new file, never through a
                         link (WP-29 P0.12b, M4, R-7).  The app embeds every
                         observation, so ``main()`` passes it on every server
                         route.  Once the source is complete -- so a refused
                         port leaves an existing file untouched -- this
                         account's file at the name is removed
                         (``_dash_private_clear_name``, which refuses a link,
                         a non-regular or another account's file) and the
                         app created with ``O_EXCL`` (``_dash_private_write``).
                         Off by default for the tests that call ``build``
                         directly.
            trial:       After the app is written, draw it once in this
                         process (``_dash_trial_render``) and raise the notes
                         a session would raise (WP-30 P1.26b, A83).  Off by
                         default for the tests that call ``build`` directly.

        Returns:
            With *private*, the ``_DashWrittenApp`` (the file's
            ``os.stat_result`` and the SHA-256 of its bytes) the launcher
            verifies before it runs the app; otherwise None.
        """
        # A build is a render of its own: the notes an earlier render in
        # this process made must not silence this one's (the saved renderer
        # and the app each reset at their start too).
        _dash_reset_notes()

        # Override port from build_options if present.  Refused, not
        # clamped or silently ignored (GAPS2 F1): an out-of-range or
        # non-numeric build_options["port"] used to pass untouched here and
        # reach only the app's own launcher, several steps downstream.
        bo = self.spec.get("build_options", {})
        if bo.get("port"):
            port = _dash_port_value(bo["port"])

        # ServerAppBuilder holds the data as a JSON string, not a frame.
        # Parsing a large one costs about a second, so it is only parsed when
        # it COULD reach the large-dataset report: the smallest plausible
        # cell is three
        # bytes of JSON -- an empty text in the column layout's list
        # (`"",'; WP-32, G3b), where a float32 is 5 1/3 bytes of base64 and
        # the row layout's cell six (`"a":1,') -- so a shorter string cannot
        # hold that many cells and needs no parse.
        _floor = _LARGE_DATASET_CELLS
        if len(self._raw_data_str) >= _floor * 3:
            _shape = None
            try:
                _d = self._data()
                # jsonio wraps everything in a "StataJSON" object.
                _d = _d.get("StataJSON", _d)
                _vals = _d.get("values") or []
                _cols = _d.get("variableNames") or (
                    list(_vals[0]) if _vals else [])
                _shape = (len(_vals), len(_cols))
                if "dataFormat" in _d:
                    # The column layout: its count, no rows.
                    _shape = (int(_d["numberOfRecords"]), len(_cols))
            except (ValueError, TypeError, KeyError, IndexError,
                    AttributeError):
                pass
            if _shape is not None:
                _report_dataset_shape(_shape[0], _shape[1], "server app")
        # A string plot variable is refused here too (GAPS2 G2), before
        # anything is embedded.  Unlike the size report above this is a
        # correctness gate, not an optimisation, so it runs whatever the
        # dataset's size: the metadata this reads (variableTypeIsString /
        # variableIsString) is a small dict, never the row values, and
        # _data() is cached so a build that also needs the size report or
        # the qualifier columns parses the JSON only once.
        _sd = self._data()
        _sd = _sd.get("StataJSON", _sd)
        _sisstr = dict(_sd.get("variableTypeIsString", {}) or {})
        _sisstr.update(_sd.get("variableIsString", {}) or {})
        _dash_refuse_string_plot_vars(
            self.spec, {k for k, v in _sisstr.items() if v}, "server app")

        # The qualifier columns the spec names, and any column under the
        # reserved __dash prefix (G1, WP-28), are validated now, where the
        # user who built the app reads the refusal, and not first when a
        # session opens (the app validates them again as it loads).
        if _dash_qual_cols_named(self.spec) or (
                _dash_prefix_of(self.spec) in self._raw_data_str):
            self._frame()

        try:
            # by() over the group limit: the app draws the first groups when
            # a session opens, in a process whose output the user may never
            # see, so they are told here, at build time, as the saved
            # renderer tells them at render time.
            self._plan_by_groups()
            self._plan_graph_notes()
            source = self._generate_app_source(port)
        finally:
            # The parsed data is the size of the dataset again; the file
            # being written needs none of it.
            self._data_cache = None
            self._frame_cache = None
        written = None
        if private:
            _dash_private_clear_name(output_path)
            st = _dash_private_write(output_path, source, exclusive=True)
            written = _DashWrittenApp(
                st, hashlib.sha256(source.encode("utf-8")).hexdigest())
        else:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(source)
        # After the write and after the caches are freed: the app is on
        # disk whatever the trial finds (A85), and the trial's peak is one
        # session's frame and document, not two datasets.
        if trial:
            _dash_trial_render(source)
        return written

    def _frame(self) -> "pd.DataFrame":
        """The dataset as the saved renderer loads it, for build-time plans.

        ``DashRenderer._load_data`` itself, so a date or string column has
        the type the app will give it.  Parsed once and only on demand: most
        builds need no plan.
        """
        if getattr(self, "_frame_cache", None) is None:
            loader = DashRenderer.__new__(DashRenderer)
            loader.master_spec = self.spec
            loader.data_json = self._data()
            loader._load_data()
            self._frame_cache = loader.df
            # The qualifier columns' masks, taken out of the frame as the
            # app takes them (_dash_take_qual_columns).
            self._qual_masks_cache = loader.qual_masks
        return self._frame_cache

    def _data(self) -> dict:
        """The data JSON, parsed once for every build-time check."""
        if getattr(self, "_data_cache", None) is None:
            self._data_cache = _dash_read_data_json(self._raw_data_str)
        return self._data_cache

    def _plan_graph_notes(self) -> None:
        """Raise, at build time, the notes a graph's spec alone decides --
        a second-axis option no layer can use
        (``_dash_unused_second_axis_notes``, WP-29 P0.5) -- as the saved
        renderer raises them when it renders.  The app never repeats them:
        a session's output never reaches the Stata log of the user who
        built it (HC5-08).  The frame is never loaded."""
        for g in self.spec.get("graphs", []) or []:
            for key, text in (_dash_unused_second_axis_notes(g)
                              + _dash_by_range_notes(g)):
                _dash_warn_once(key, text)

    def _plan_by_groups(self) -> None:
        """Say, at build time, which by() graphs are over the group limit,
        and which by() sub-options dash does not implement.

        The count is the app's own: the graph's qualifier applied, missing
        by() values dropped unless ``missing`` was given, then
        ``_dash_by_groups`` -- which warns, once per graph -- on the result.

        The sub-options are named here, by the one parser, as the saved
        renderer names them when it renders: the app named them only when
        a session opened, in a process whose output never reaches the
        Stata log, so ``dash build, server`` wrote an app that ignored
        ``by(foreign, rows(2))`` without a word to the user who built it
        (measured, test_help_claims_5.cscript HC5-08).  The app does not
        repeat the note.
        """
        graphs = [g for g in self.spec.get("graphs", [])
                  if ((g.get("graph_options") or {}).get("by") or "").strip()]
        if not graphs:
            return
        try:
            df = self._frame()
        except (ValueError, TypeError, KeyError, AttributeError):
            return
        for g in graphs:
            go = g.get("graph_options") or {}
            gname = go.get("name", "") or ""
            bv, _bcols, _btotal, bmissing, _ = _dash_parse_by(
                (go.get("by") or "").strip())
            bmissing = bmissing or go.get("by_missing", "0") == "1"
            by_vars = [v for v in bv.split() if v in df.columns]
            if not by_vars:
                continue
            with warnings.catch_warnings():
                # A qualifier the app cannot apply is reported by the app;
                # the count here only needs its rows.
                warnings.simplefilter("ignore")
                g_df = _dash_qualified_frame(
                    df, (go.get("if_expr") or g.get("if_expr") or ""),
                    (go.get("in_expr") or g.get("in_expr") or ""),
                    "graph %r" % gname, copy=False,
                    qual=_dash_qual_mask(
                        g, getattr(self, "_qual_masks_cache", None)))
            work = g_df if bmissing else _dash_by_nonmissing(g_df, by_vars)
            if not work.empty:
                _dash_by_groups(work, by_vars, bmissing,
                                self.limits["by_groups"], gname)

    def _embed_data(self) -> tuple[str, str]:
        """Base64-encode spec and data JSON strings.

        Returns:
            Tuple of (spec_b64, data_b64) — ASCII-safe base64 strings safe to
            embed in Python string literals without any escaping.
        """
        import base64
        spec_b64 = base64.b64encode(self._spec_str.encode("utf-8")).decode("ascii")
        data_b64 = base64.b64encode(self._raw_data_str.encode("utf-8")).decode("ascii")
        return spec_b64, data_b64

    def _generate_app_source(self, port: int) -> str:
        """Return the full Python source string for the Bokeh Server app
        (``_generate_app_source_body``).  From a renderer with no source
        file (WP-32) every copied object is a stub, and the code the
        stubs bind (``_dash_stub_prelude``) is written in before the first
        of them."""
        sink: dict = {}
        tok = _DASH_STUB_SINK.set(sink)
        try:
            source = self._generate_app_source_body(port)
        finally:
            _DASH_STUB_SINK.reset(tok)
        if not sink:
            return source
        lines = source.split("\n")
        at = next(i for i, l in enumerate(lines) if "= _dash_stub_" in l)
        return "\n".join(lines[:at] + _dash_stub_prelude(sink)
                         + lines[at:])

    def _generate_app_source_body(self, port: int) -> str:  # noqa: C901 (complexity OK for codegen)
        """Return the full Python source string for the Bokeh Server app.

        The generated file is structured as:
          1. Module docstring + imports
          2. Embedded base64 data constants
          3. Helper functions (_load_spec_and_data, _compute_*, _compute_kpi)
          4. make_document(doc) — Bokeh Server document factory
          5. __main__ launch block

        Args:
            port: Server port number to embed.

        Returns:
            Complete Python source as a string.
        """
        spec_b64, data_b64 = self._embed_data()

        # Gather build options
        bo = self.spec.get("build_options", {})
        layout_opt = bo.get("layout", "auto") or "auto"  # noqa: F841  # kept as written (S60 baseline: no behaviour change in a lint pass)
        link_opt = bo.get("link", "") or ""
        filter_raw = bo.get("filter", "") or ""

        graphs = self.spec.get("graphs", [])
        kpis = self.spec.get("kpis", [])  # noqa: F841  # kept as written (S60 baseline: no behaviour change in a lint pass)

        # Determine linked graph names, by the saved renderer's rule
        linked_names: set[str] = set(_dash_link_names(  # noqa: F841  # kept as written (S60 baseline: no behaviour change in a lint pass)
            link_opt, [g.get("graph_options", {}).get("name", "")
                       for g in graphs]))

        # Filters, taken the SAME way the standalone path takes them.
        #
        # This read only build_options["filter"], the raw option string, and
        # never build_options["filters"], the already-parsed list that
        # DashRenderer prefers.  A spec carrying the parsed form therefore
        # produced a server app with no filter widgets at all -- measured on
        # a served document: not one Select model, for the feature server
        # mode is sold on.
        #
        # label() is carried through too; it was dropped here, so a filter
        # would have fallen back to the variable name even once the parser
        # learned to read it.
        filter_specs: list[dict] = []
        _pre = bo.get("filters", []) or []
        if _pre:
            for _fs in _pre:
                _v = str(_fs.get("varname") or _fs.get("var") or "").strip()
                if not _v:
                    continue
                filter_specs.append({
                    "var": _v,
                    "type": _fs.get("type", "dropdown"),
                    "exclude": _fs.get("exclude", []) or [],
                    "label": (_fs.get("label") or "").strip(),
                })
                if _fs.get("direction"):
                    filter_specs[-1]["direction"] = str(_fs["direction"])
        elif filter_raw and filter_raw != '"':
            # DashRenderer._parse_filter_raw handles both "||" (Mata-joined)
            # and ";" (legacy) separators, and now label() too.
            for _fs in DashRenderer._parse_filter_raw(filter_raw):
                # DashRenderer uses "varname"; ServerAppBuilder uses "var".
                filter_specs.append({
                    "var": _fs["varname"],
                    "type": _fs["type"],
                    "exclude": _fs["exclude"],
                    "label": (_fs.get("label") or "").strip(),
                })
                if _fs.get("direction"):
                    filter_specs[-1]["direction"] = _fs["direction"]

        # The filter limits (WP-19), planned here where the data is at hand
        # so the user is told at build time.  A dropdown over the option
        # limit on a numeric or date variable is served as a range; a string
        # one keeps its dropdown and the app lists its first values.
        filter_specs = _dash_cap_filters(filter_specs, self.limits["filters"])
        if any(_fs.get("type") in ("dropdown", "multi")
               for _fs in filter_specs):
            try:
                _fdf = self._frame()
            except (ValueError, TypeError, KeyError, AttributeError):
                _fdf = None
            # The page plan the app will run (WP-29 P0.11): a dropdown's
            # type is judged on its reach, as the saved page judges it.
            _eplan = None
            if _fdf is not None:
                try:
                    _eplan = _dash_embed_plan(
                        self.spec, _fdf,
                        getattr(self, "_qual_masks_cache", None),
                        bo.get("link", "") or "", filter_specs,
                        _dash_csv_wanted(bo))
                except ValueError:
                    _eplan = None
            if _fdf is not None:
                for _fi, _fs in enumerate(filter_specs):
                    if (_fs.get("type") in ("dropdown", "multi")
                            and _fs["var"] in _fdf.columns):
                        _fcol = _fdf[_fs["var"]]
                        if _eplan is not None:
                            _fcol = _fcol[_eplan["filter_rows"][_fi]
                                          .to_numpy(dtype=bool)]
                        _fs["type"] = _dash_filter_effective_type(
                            _fs["type"], _fs["var"], _fcol,
                            self.limits["filter_options"])

        lines: list[str] = []

        # ----------------------------------------------------------------
        # 1. Header + imports
        # ----------------------------------------------------------------
        lines += [
            '"""',
            '# Auto-generated Bokeh Server dashboard — do not edit manually.',
            '# Generated by dash_render.py',
            '# Launch with: python <this_file.py>  (or: dash serve, which runs it for you)',
            '"""',
            "",
            # GAPS2 K2: the first statement after the docstring, so every
            # annotation below -- PEP 585 (list[int]) and PEP 604 (int |
            # None) among them -- is a string, never evaluated at import.
            # Without it the app raised TypeError on Python 3.8 and 3.9.
            "from __future__ import annotations  # dash needs Python %d.%d "
            "or later: link a newer Python, then run dash_setup" % _DASH_MIN_PYTHON,
            "",
            "import argparse as _argparse",
            "import base64",
            "import bisect",
            "import ipaddress as _ipaddress",
            "import html",
            "import json",
            "import logging",
            "import math",
            "import os",
            "import re",
            "import ast as _ast",
            # The display-format writer's calendar and exact rounding
            # (WP-28 S04).
            "import datetime as _dt",
            "from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Context, Decimal",
            # GlyphMapper's signatures annotate with Any, Callable and List.
            # The typing import stays for those names -- the served-app
            # name checks read them -- not because Python evaluates the
            # annotations: the future import above defers that.
            "from typing import Any, Callable, Iterable, List",
            "import warnings",
            "import collections as _collections",
            "import time as _time",
            "import copy as _copy",
            "import functools as _functools",
            "import sys as _sys",
            "import threading as _threading",
            "",
            "# WP-30 P1.32: a Python older than dash needs, or a missing or broken",
            "# package, stops here in one line naming dash_setup.",
            "_DASH_MIN_PYTHON = %r" % (_DASH_MIN_PYTHON,),
            "",
        ]
        # _dash_dep_fail's exact source, as the copy loop writes a function
        # (_glyph_layer_lines), so the app's guard is the renderer's.
        lines += _dash_copied_lines(_dash_dep_fail)
        lines += [
            "",
            "if tuple(__import__('sys').version_info[:2]) < _DASH_MIN_PYTHON:",
            "    _dash_dep_fail('python')",
            "",
            "try:",
            "    import numpy as np",
            "except Exception as _dash_e:",
            "    _dash_dep_fail('numpy', _dash_e)",
            "try:",
            "    import pandas as pd",
            "except Exception as _dash_e:",
            "    _dash_dep_fail('pandas', _dash_e)",
            "# No scipy and no statsmodels: every statistical layer is",
            "# computed with numpy in the GlyphMapper text copied below",
            "# (WP-18).  A guarded `from scipy import stats' stood here, read",
            "# by nothing once the served layers were drawn through the",
            "# mapper; before it was guarded, a missing scipy aborted the",
            "# whole app, a plain scatter included.",
            "",
            "try:",
            "    from bokeh.application import Application",
            "    from bokeh.application.handlers.function import FunctionHandler",
            "    from bokeh.layouts import column, gridplot, row",
            "    from bokeh.models import (",
            "        Arrow,",
            "        BooleanFilter,",
            "        BoxSelectTool,",
            "        CDSView,",
            "        ColumnDataSource,",
            "        Div,",
            "        CustomJSHover,",
            "        CustomJSTickFormatter,",
            "        HoverTool,",
            "        IndexFilter,",
            "        InlineStyleSheet,",
            "        LabelSet,",
            "        LassoSelectTool,",
            "        NormalHead,",
            "        OpenHead,",
            "        PanTool,",
            "        Range1d,",
            "        RangeSlider,",
            "        ResetTool,",
            "        Select,",
            "        Slider,",
            "        Legend,",
            "        LegendItem,",
            "        Span,",
            "        TabPanel,",
            "        Tabs,",
            "        WheelZoomTool,",
            "    )",
            "    from bokeh.io import curdoc",
            "    from bokeh.plotting import figure as bokeh_figure",
            "    from bokeh.server.server import Server",
            "    from tornado.web import RequestHandler as _RequestHandler",
            "    # The CSV download's button and its page-side writer (WP-21).",
            "    from bokeh.models import Button as _DashButton, CustomJS as _DashCustomJS",
            "except Exception as _dash_e:",
            "    _dash_dep_fail('bokeh', _dash_e)",
            "",
        ]
        # The renderer's per-class defaults (11nov2026), so a served
        # document is drawn as cheaply as a saved page.
        lines += _dash_copied_lines(_dash_fast_defaults)
        lines += [
            "",
            "_dash_fast_defaults()",
            "",
            "# True only when ServerAppBuilder.build(trial=True) runs this module in",
            "# the building process to hear its notes (WP-30 P1.26b); the app then",
            "# touches no logger, raises no fallback note and installs no note hook,",
            "# and its one drawing goes to the document the trial patched in.",
            "_DASH_TRIAL = bool(globals().get('_DASH_TRIAL', False))",
            "",
            "# ---- Rate limiter configuration ----",
            "# Width of the filterposition(left) sidebar, shared with the",
            "# standalone renderer so the two documents match.",
            "_SIDEBAR_WIDTH_PX = %d" % _SIDEBAR_WIDTH_PX,
            "",
            # _resolve_color and its own colour table (_SCOLOR, read through
            # `import re as _re_clr') were written here, and nothing in the
            # app called them: every colour goes through the saved
            # renderer's readers, copied in by name (_dash_graph_color,
            # _resolve_kpi_color, OptionTranslator).  Deleted by WP-26
            # (24sep2026).
            "",
            "# A KPI colour lands inside style=\"...color:{c};\", where",
            "# html.escape does NOT stop a CSS *property* injection: ';', '('",
            "# and ')' pass straight through.  Measured before this existed,",
            "#   color(red; background:url(http://evil/x))",
            "# reached the served document as a second declaration the browser",
            "# honours.  The standalone renderer resolved this long ago; only",
            "# the generated app had not.",
            "#",
            "# The value is also a STATA colour name, not a CSS one -- navy is",
            "# #1a476f, not #000080, and gs10 and red%50 are not CSS at all --",
            "# so it is translated first and sanitised after.",
            "_CSS_COLOR_RE_SRC = %r" % (_CSS_COLOR_RE.pattern,),
            "import re as _re_kpi",
            "_CSS_COLOR_RE_APP = _re_kpi.compile(_CSS_COLOR_RE_SRC)",
            "# _sanitize_css_color, copied by name below, reads it under the",
            "# saved renderer's name.",
            "_CSS_COLOR_RE = _CSS_COLOR_RE_APP",
            "",
            "",
            "def _dash_kpi_card(title, value, subtitle, color, bgcolor, name=''):",
            "    # One card, the standalone one, through the builder the saved",
            "    # renderer runs (copied by name), with this dashboard's scheme:",
            "    # the card is the scheme's legend box.  There were five",
            "    # builders and the server's drew the value at 28px where",
            "    # standalone drew it at 36px, with different padding, border",
            "    # and label colours.",
            "    return _dash_kpi_card_html(title, value, subtitle, color, bgcolor,",
            "                               name, _DASH_SCHEME)",
            "",
            "",
            "def _dash_kpi_stylesheets():",
            "    # The scheme's CSS for a KPI Div: a Bokeh 3 Div renders in a",
            "    # shadow root, so the .db-kpi-card rule has to travel on the Div.",
            "    return [InlineStyleSheet(css=_DASH_SCHEME.css_block())]",
            "",
        ] + self._scheme_lines() + self._shared_stat_lines() \
          + self._glyph_layer_lines() + [
            "",
            "# Session limits, each raised by the launcher flag named beside it.",
            "_RATE_LIMIT_RPM = 60       # sessions one client may open per minute (--sessions-per-client)",
            "_NEW_CLIENTS_RPM = 60      # first sessions per minute from clients not seen in the last minute, all together (--new-clients-per-minute)",
            "_SESSIONS_TOTAL_RPM = 600  # sessions per minute across all clients (--sessions-per-minute)",
            "_HEALTH_LIMIT_RPM = 600  # max /health requests per IP per minute (infrastructure checks)",
            "# The flag a session refusal names for the bound that refused it.",
            "_SESSION_LIMIT_FLAGS = {",
            "    'per_client': '--sessions-per-client',",
            "    'new_clients': '--new-clients-per-minute',",
            "    'total': '--sessions-per-minute',",
            "}",
            "",
            "",
            "class _RateLimiter:",
            "    '''Sliding-window rate limiter: three bounds, bounded memory, and",
            "    no live key is ever evicted.",
            "",
            "    1. Per key: at most max_rpm grants in any window (60 s).",
            "    2. First contact: a key this limiter is not tracking -- no grant",
            "       inside the window -- is charged to ONE shared window of",
            "       new_clients grants (default max_rpm).  Refused there, the key",
            "       is not tracked; granted, it is tracked, with that grant as",
            "       the first entry of its own window.  So cycling fresh keys",
            "       shares one client's budget.",
            "    3. Total: at most total_rpm grants in the window across all keys",
            "       (default 10 x max_rpm), which bounds keys established at the",
            "       first-contact rate and then reused.",
            "",
            "    Memory: at most _MAX_IPS tracked keys.  A key with no grant inside",
            "    the window is stale and is deleted: when it is next seen, in a",
            "    sweep at most once per window, and when the table is full.  A new",
            "    key that finds the table full of live keys is not tracked; it is",
            "    served from the first-contact window, or refused.",
            "",
            "    This replaced a cap that evicted the least-recently-seen key when",
            "    the table was full, and that eviction was the defect (TR-19.5).",
            "    Behind a proxy that passes X-Forwarded-For through, with the",
            "    header trusted, one machine cycling 10,000 forged values got",
            "    10,120 sessions in 60 s against a nominal 60, and the flood",
            "    evicted the real client's own key, which then got 120 of 120.",
            "    '''",
            "    _MAX_IPS = 10000  # max tracked keys; a live key is never evicted",
            "",
            "    def __init__(self, max_rpm=60, new_clients=None, total_rpm=None,",
            "                 *, what='request', flags=None):",
            "        self._max = max_rpm",
            "        self._new_max = max_rpm if new_clients is None else new_clients",
            "        self._total_max = (10 * max_rpm if total_rpm is None",
            "                           else total_rpm)",
            "        self._window = 60.0",
            "        # key -> a list of its grant times inside the window, oldest",
            "        # first.  The dict is kept in order of each key's LATEST grant",
            "        # (a grant moves its key to the end), so the stale keys are the",
            "        # ones at the front and _sweep_oldest need not read the rest.",
            "        self._store = {}",
            "        # Deques: each expired entry costs one popleft.  bisect over a",
            "        # deque is not O(log n), and these hold up to total_rpm entries.",
            "        self._new = _collections.deque()   # first-contact grant times",
            "        self._all = _collections.deque()   # every grant time",
            "        self._swept = float('-inf')        # time of the last full sweep",
            "        # What is refused ('session'), and the flag that raises each",
            "        # bound, for the refusal log.  The /health limiter has no flags.",
            "        self._what = what",
            "        self._flags = dict(flags or {})",
            "        self._logged = {}   # bound -> when a refusal by it was last logged",
            "        self._quiet = {}    # bound -> its refusals not logged since then",
            "",
            "    def is_allowed(self, key):",
            "        now = _time.monotonic()",
            "        cutoff = now - self._window",
            "        if now - self._swept >= self._window:",
            "            self._sweep(cutoff)",
            "            self._swept = now",
            "        grants = self._all",
            "        while grants and grants[0] < cutoff:",
            "            grants.popleft()",
            "        store = self._store",
            "        ts = store.get(key)",
            "        if ts is not None:",
            "            del ts[:bisect.bisect_left(ts, cutoff)]",
            "            if not ts:",
            "                del store[key]  # stale: no grant inside the window",
            "                ts = None",
            "        if ts is not None:",
            "            if len(ts) >= self._max:",
            "                return self._refuse('per_client', now)",
            "            if len(grants) >= self._total_max:",
            "                return self._refuse('total', now)",
            "            del store[key]      # re-inserted last: latest grant last",
            "            ts.append(now)",
            "            store[key] = ts",
            "            grants.append(now)",
            "            return True",
            "        # First contact.  Bound 1 covers this grant as well.",
            "        if self._max <= 0:",
            "            return self._refuse('per_client', now)",
            "        new = self._new",
            "        while new and new[0] < cutoff:",
            "            new.popleft()",
            "        if len(new) >= self._new_max:",
            "            return self._refuse('new_clients', now)",
            "        if len(grants) >= self._total_max:",
            "            return self._refuse('total', now)",
            "        new.append(now)",
            "        grants.append(now)",
            "        if len(store) >= self._MAX_IPS:",
            "            self._sweep_oldest(cutoff)",
            "        if len(store) < self._MAX_IPS:",
            "            store[key] = [now]",
            "        # Otherwise every tracked key is live: this one is served from",
            "        # the first-contact window without being tracked, and nothing",
            "        # live is evicted to make room for it.",
            "        return True",
            "",
            "    def _sweep(self, cutoff):",
            "        '''Delete every key with no grant inside the window.  It reads",
            "        every key, so is_allowed runs it at most once per window.'''",
            "        store = self._store",
            "        for k in [k for k, ts in store.items()",
            "                  if not ts or ts[-1] < cutoff]:",
            "            del store[k]",
            "",
            "    def _sweep_oldest(self, cutoff):",
            "        '''Delete the stale keys at the front of _store, which is in",
            "        order of each key's latest grant, stopping at the first live",
            "        key.  A full table costs only the keys it deletes.'''",
            "        store = self._store",
            "        stale = []",
            "        for k, ts in store.items():",
            "            if ts and ts[-1] >= cutoff:",
            "                break",
            "            stale.append(k)",
            "        for k in stale:",
            "            del store[k]",
            "",
            "    def _refuse(self, bound, now):",
            "        '''Refuse, logging the bound, its value and the flag that",
            "        raises it -- once per window per bound, so a flood of refusals",
            "        is one line a minute, not a flood of lines.'''",
            "        last = self._logged.get(bound)",
            "        if last is not None and now - last < self._window:",
            "            self._quiet[bound] = self._quiet.get(bound, 0) + 1",
            "            return False",
            "        quiet = self._quiet.pop(bound, 0)",
            "        self._logged[bound] = now",
            "        things = self._what + 's'",
            "        if bound == 'per_client':",
            "            limit = 'the per-client limit of %d %s per minute' % (",
            "                self._max, things)",
            "        elif bound == 'new_clients':",
            "            limit = 'the new-client limit of %d new clients per minute' % (",
            "                self._new_max,)",
            "        else:",
            "            limit = 'the limit of %d %s per minute across all clients' % (",
            "                self._total_max, things)",
            "        msg = 'dash refused a %s: %s is reached' % (self._what, limit)",
            "        flag = self._flags.get(bound)",
            "        if flag:",
            "            msg += '; raise it with %s' % flag",
            "        msg += ('. Refusals by this limit are logged at most once '",
            "                'every %g s' % self._window)",
            "        if quiet:",
            "            msg += '; %d more were refused since the last line' % quiet",
            "        logging.getLogger('dash.serve').warning('%s.', msg)",
            "        return False",
            "",
            "",
            "# Separate limiters so health checks and dashboard sessions do not",
            "# compete for the same per-IP budget.  Infrastructure liveness probes",
            "# poll /health frequently; exhausting the shared bucket would cause",
            "# false-negative health signals even when the service is fully healthy.",
            "_SESSION_LIMITER = _RateLimiter(_RATE_LIMIT_RPM, _NEW_CLIENTS_RPM,",
            "                                _SESSIONS_TOTAL_RPM, what='session',",
            "                                flags=_SESSION_LIMIT_FLAGS)",
            "_HEALTH_LIMITER = _RateLimiter(_HEALTH_LIMIT_RPM, _HEALTH_LIMIT_RPM,",
            "                               10 * _HEALTH_LIMIT_RPM,",
            "                               what='/health request')",
            "# Legacy alias kept for backwards compat with any external scripts that",
            "# reference _LIMITER directly (deprecated — use _SESSION_LIMITER instead).",
            "_LIMITER = _SESSION_LIMITER",
            "",
            "# X-Forwarded-For is set by the CLIENT unless a proxy you control",
            "# overwrites it, so trusting it by default made the rate limiter",
            "# bypassable by one header.  Measured against a running server,",
            "# 700 requests each: no header gave 599 x 200 then 101 x 429; a",
            "# varying spoofed header gave 700 x 200 and not one 429.  A",
            "# CONSTANT spoofed value was limited, which proves the header was",
            "# the bucket key rather than ignored.",
            "#",
            "# The handling is kept, because behind a real reverse proxy",
            "# remote_ip collapses every end user into one bucket (BUGS.md,",
            "# BUG-41).  It is opt-in: --trust-forwarded-for, or set this to",
            "# True, only when a proxy you control rewrites the header.",
            "_TRUST_FORWARDED_FOR = False",
            "",
            "# The dashboard's key (WP-29 P0.12a): the one _dash_server_app",
            "# installed, which make_document's Gate B reads, else the",
            "# environment's, else (under bokeh serve) the process's own",
            "# (_dash_bokeh_serve_key, ratified 01oct2026); and the folder of",
            "# the link file the app wrote for a key it made itself (K-2).",
            "_DASH_SERVE_TOKEN = None",
            "_DASH_LINK_DIR = None",
            "",
            "",
            "def _client_ip_from_request(req):",
            "    '''Return the bucket key for rate-limiting.",
            "",
            "    remote_ip, which the peer cannot forge, unless the operator has",
            "    said an upstream proxy may be trusted -- in which case the",
            "    forwarded client address is used, validated as an IP and kept in",
            "    its own key space so a forged value cannot land in a real",
            "    peer's bucket.",
            "    '''",
            "    try:",
            "        remote = getattr(req, 'remote_ip', None) or '0.0.0.0'",
            "        if not _TRUST_FORWARDED_FOR:",
            "            return remote",
            "        headers = getattr(req, 'headers', None) or {}",
            "        xff = headers.get('X-Forwarded-For', '')",
            "        if xff:",
            "            # The LAST token is the hop our own proxy appended;",
            "            # earlier ones are whatever the client sent.",
            "            tok = xff.split(',')[-1].strip()",
            "            # No address is longer than 45 characters, and none of",
            "            # them needs an IPv6 zone: ip_address accepts",
            "            # fe80::1%<anything> at any length, so a 60,012-character",
            "            # key and a control character were both taken.",
            "            if len(tok) > 45 or '%' in tok:",
            "                return remote",
            "            try:",
            "                addr = _ipaddress.ip_address(tok)",
            "            except ValueError:",
            "                return remote",
            "            # One key per address, however it is spelled:",
            "            # 2001:db8::1 and 2001:0db8:0::1 were two clients, and so",
            "            # were ::ffff:203.0.113.9 and 203.0.113.9.",
            "            addr = getattr(addr, 'ipv4_mapped', None) or addr",
            "            # Prefixed: a forwarded 10.0.0.1 and a real peer",
            "            # 10.0.0.1 are different clients and must not share a",
            "            # bucket.",
            "            return 'xff:' + str(addr)",
            "        return remote",
            "    except Exception:",
            "        return '0.0.0.0'",
            "",
            "#: WP-31 H4: /health's uptime counts from the app's import, and",
            "#: its dash is dash.ado's version line.",
            "_DASH_START = _time.monotonic()",
            "_DASH_VERSION = %r" % (_DASH_VERSION,),
            "",
            "",
            "class _HealthHandler(_RequestHandler):",
            "    '''Health check HTTP handler — returns 200 OK or 429 when rate-limited.",
            "    Uses _HEALTH_LIMITER (separate from _SESSION_LIMITER) so infrastructure",
            "    liveness probes never deplete the dashboard session budget.'''",
            "    def prepare(self):",
            "        _ip = _client_ip_from_request(self.request)",
            "        if not _HEALTH_LIMITER.is_allowed(_ip):",
            "            self.set_status(429)",
            "            self.set_header('Content-Type', 'application/json')",
            "            self.finish('{\"status\": \"rate_limited\", \"message\": \"Too Many Requests\"}')",
            "    def get(self):",
            "        import datetime as _dt",
            "        self.set_header('Content-Type', 'application/json')",
            "        self.set_status(200)",
            "        # datetime.utcnow() is deprecated and warns on 3.12+; the",
            "        # timezone-aware form is the replacement and gives the",
            "        # same Z-suffixed UTC string.",
            "        ts = _dt.datetime.now(_dt.timezone.utc).strftime(",
            "            '%Y-%m-%dT%H:%M:%SZ')",
            "        # WP-31 H4 (D-55c): liveness and load, nothing a probe without",
            "        # the key should learn beyond them -- no rows (DECISIONS A30),",
            "        # no paths, no host, nothing from the request.",
            "        import bokeh as _bk",
            "        self.write(json.dumps({",
            "            'status': 'ok', 'timestamp': ts,",
            "            'sessions': len(_DASH_STATE.open),",
            "            'max_sessions': int(_DASH_STATE.cap),",
            "            'bokeh': str(getattr(_bk, '__version__', '')),",
            "            'dash': _DASH_VERSION,",
            "            'uptime_s': int(_time.monotonic() - _DASH_START)}))",
            "",
            "",
            "# ---- Launcher command line ----",
            "# Functions rather than code in the __main__ block, so the flags",
            "# can be tested without starting a server.  A limit is an integer",
            "# from 1 to 1,000,000: 0 would refuse every session, and much more",
            "# than a million is no limit at all.",
            "_LIMIT_ARG_MIN = 1",
            "_LIMIT_ARG_MAX = 1000000",
            "",
            "",
            "def _dash_limit_value(text):",
            "    '''argparse type= for the rate-limit flags: an integer from 1 to",
            "    1,000,000, in ASCII digits.  int() alone would also take '1_000',",
            "    ' 60' and non-ASCII digits.'''",
            "    s = str(text)",
            "    n = None",
            "    if re.fullmatch('[0-9]+', s):",
            "        try:",
            "            n = int(s)",
            "        except ValueError:  # more digits than int() will convert",
            "            n = None",
            "    if n is None or not _LIMIT_ARG_MIN <= n <= _LIMIT_ARG_MAX:",
            "        raise _argparse.ArgumentTypeError(",
            "            '%r is not an integer from 1 to 1,000,000' % (s[:40],))",
            "    return n",
            "",
            "",
            "def _dash_arg_parser():",
            "    '''The launcher's command line, every flag old and new.'''",
            "    p = _argparse.ArgumentParser(description='Serve this dash dashboard.')",
            "    p.add_argument('--port', type=_dash_port_value, default=_port,",
            "                   help='TCP port to listen on.')",
            "    p.add_argument('--address', default=None,",
            "                   help='Interface to bind (default: loopback).')",
            "    p.add_argument('--allow-websocket-origin', action='append',",
            "                   default=None, dest='origins',",
            "                   help='Extra Host values to accept; repeatable. '",
            "                        'Needed to reach the app as 127.0.0.1 or "
            "over a LAN.')",
            "    p.add_argument('--trust-forwarded-for', action='store_true',",
            "                   dest='trust_xff',",
            "                   help='Believe X-Forwarded-For for rate limiting. '",
            "                        'Only behind a proxy you control: the header '",
            "                        'is client-settable otherwise.')",
            "    p.add_argument('--show', action='store_true',",
            "                   help='Open a browser window once the server is up.')",
            "    p.add_argument('--timeout', type=int, default=0,",
            "                   help='Shut down after N minutes (0 = never).')",
            "    p.add_argument('--parent-watch', action='store_true',",
            "                   dest='parent_watch',",
            "                   help='Stop when standard input reaches end of '",
            "                        'file.  dash serve passes this so the '",
            "                        'server ends with the Stata session that '",
            "                        'started it; started by hand, the server '",
            "                        'stops on Ctrl+D.')",
            "    p.add_argument('--token-stdin', action='store_true',",
            "                   dest='token_stdin',",
            "                   help='Read the dashboard key as one line on '",
            "                        'standard input instead of making one.  '",
            "                        'dash serve passes this; it never puts '",
            "                        'the key on a command line.')",
            "    p.add_argument('--sessions-per-client', type=_dash_limit_value,",
            "                   default=_RATE_LIMIT_RPM, metavar='N',",
            "                   help='Dashboard sessions one client may open per '",
            "                        'minute (default %(default)s; 1 to 1,000,000).')",
            "    p.add_argument('--new-clients-per-minute', type=_dash_limit_value,",
            "                   default=_NEW_CLIENTS_RPM, metavar='N',",
            "                   help='Clients not seen in the last minute that may '",
            "                        'open a session, per minute, all of them '",
            "                        'together (default %(default)s; 1 to '",
            "                        '1,000,000).')",
            "    p.add_argument('--sessions-per-minute', type=_dash_limit_value,",
            "                   default=_SESSIONS_TOTAL_RPM, metavar='N',",
            "                   help='Dashboard sessions per minute across all '",
            "                        'clients (default %(default)s; 1 to '",
            "                        '1,000,000).')",
            "    # WP-30 P1.31a: the open-session cap and the idle close.",
            "    p.add_argument('--max-sessions', type=_dash_session_cap_value,",
            "                   default=_DASH_STATE.cap, metavar='N',",
            "                   help='Dashboard sessions open at once; a page '",
            "                        'past it gets HTTP 503 (default %(default)s; '",
            "                        '1 to 1,000,000).')",
            "    p.add_argument('--idle-timeout', type=_dash_minutes_value,",
            "                   default=_DASH_STATE.idle, metavar='MINUTES',",
            "                   dest='idle_timeout',",
            "                   help='Close a session after this many minutes '",
            "                        'with no filter, brush or download (default '",
            "                        '%(default)s; 0 = never).')",
            "    return p",
            "",
            "",
            "def _dash_apply_limits(args):",
            "    '''Rebuild the session limiter from the parsed",
            "    --sessions-per-client, --new-clients-per-minute and",
            "    --sessions-per-minute, and return it.",
            "",
            "    make_document reads _SESSION_LIMITER as each session opens, so",
            "    rebinding the module global is enough.  The values are checked",
            "    again: a caller need not have come through the parser.'''",
            "    global _SESSION_LIMITER, _LIMITER",
            "    _SESSION_LIMITER = _RateLimiter(",
            "        _dash_limit_value(args.sessions_per_client),",
            "        _dash_limit_value(args.new_clients_per_minute),",
            "        _dash_limit_value(args.sessions_per_minute),",
            "        what='session', flags=_SESSION_LIMIT_FLAGS)",
            "    _LIMITER = _SESSION_LIMITER",
            "    return _SESSION_LIMITER",
            "",
            "",
            "def _dash_resolve_token(args, fd=None, environ=None):",
            "    \"\"\"The key the operator supplied, or None (WP-29 P0.12a): the",
            "    --token-stdin line (dash serve), else DASH_SERVE_TOKEN.  The",
            "    variable is popped either way, so no child inherits it.  A",
            "    supplied key of any other form is a ValueError naming where it",
            "    came from, never its value.  It makes no key: _dash_server_app",
            "    makes, installs and announces one when none is supplied",
            "    (ratified 01oct2026).\"\"\"",
            "    if environ is None:",
            "        environ = os.environ",
            "    env = environ.pop(_DASH_TOKEN_ENV, None)",
            "    if getattr(args, 'token_stdin', False):",
            "        if fd is None:",
            "            import sys",
            "            try:",
            "                fd = sys.stdin.fileno()",
            "            except (AttributeError, OSError, ValueError):",
            "                raise ValueError('dash: --token-stdin was given but there is no standard input to read the key from')",
            "        tok = _dash_read_token_line(fd)",
            "        if not _dash_token_valid(tok):",
            "            raise ValueError('dash: the key on standard input is not 32 to 128 of A-Z a-z 0-9 _ -')",
            "        return tok",
            "    if env is not None:",
            "        if not _dash_token_valid(env):",
            "            raise ValueError('dash: ' + _DASH_TOKEN_ENV + ' is set but is not 32 to 128 of A-Z a-z 0-9 _ -; its value is not shown')",
            "        return env",
            "    return None",
            "",
        ]

        # ----------------------------------------------------------------
        # 2. Embedded data
        # ----------------------------------------------------------------
        lines += [
            "# ---- Embedded data (base64-encoded to ensure safe embedding) ----",
            f'_SPEC_B64 = "{spec_b64}"',
            f'_DATA_B64 = "{data_b64}"',
            "",
        ]

        # ----------------------------------------------------------------
        # 3. Helper functions
        # ----------------------------------------------------------------
        lines += [
            "# ---- Data loading ----",
            "def _load_spec_and_data():",
            '    """Decode embedded data and return (spec_dict, DataFrame, meta_dict)."""',
            "    spec = json.loads(base64.b64decode(_SPEC_B64).decode('utf-8'))",
            "    # Each number as Stata holds it: a double, or missing.",
            "    data_json = _dash_read_data_json(base64.b64decode(_DATA_B64).decode('utf-8'))",
            "    # jsonio has emitted the payload both flat and wrapped in a",
            "    # 'StataJSON' key over its life.  DashRenderer accepts both;",
            "    # this read only the top level, so a wrapped payload gave the",
            "    # app zero rows, an empty ColumnDataSource, and glyphs",
            "    # referring to columns that do not exist (Bokeh logs",
            "    # BAD_COLUMN_NAME and serves a blank plot).",
            "    data_json = data_json.get('StataJSON', data_json)",
            "    values = data_json.get('values', [])",
            "    var_names = data_json.get('variableNames', [])",
            "    var_labels = _dash_clean_var_labels(data_json.get('variableLabels', {}))",
            "    val_label_names = data_json.get('valueLabelNames', {})",
            "    val_labels = data_json.get('valueLabels', {})",
            "    # jsonio emits 'variableIsString'.  This asked for",
            "    # 'variableTypeIsString', which real jsonio output does not",
            "    # contain, so the lookup defaulted to False for every column",
            "    # and pd.to_numeric(errors='coerce') turned EVERY STRING",
            "    # VARIABLE INTO NaN -- measured: make became float64 nan where",
            "    # the standalone renderer keeps 'car0'.  A dropdown filter on",
            "    # a string variable therefore had no values, mlabel() labelled",
            "    # nothing and by() on a string grouped nothing, silently.",
            "    type_is_str = data_json.get('variableIsString') \\",
            "                  or data_json.get('variableTypeIsString', {})",
            "    # The column layout (WP-32, G3b): one frame column per",
            "    # variable, the saved loader's reader.",
            "    df = _dash_columns_frame(data_json)",
            "    if df is not None:",
            "        pass",
            "    elif values and var_names:",
            "        rows = []",
            "        for obs in values:",
            "            if isinstance(obs, dict):",
            "                row = {v: obs.get(v) for v in var_names}",
            "            elif isinstance(obs, list):",
            "                row = dict(zip(var_names, obs))",
            "            else:",
            "                row = {}",
            "            rows.append(row)",
            "        df = pd.DataFrame(rows, columns=var_names)",
            "    elif not values:",
            "        # No observations: the variables are still the columns",
            "        # (the saved loader's rule, _dash_empty_frame).",
            "        df = _dash_empty_frame(",
            "            var_names, {k for k, v in (type_is_str or {}).items() if v})",
            "    else:",
            "        df = pd.DataFrame()",
            "    # Every column read by the saved loader's own reader: text",
            "    # for a string variable, datetime64[ms] for one with a Stata",
            "    # date format, numbers otherwise.  This coerced every column",
            "    # to a number, so a served figure drew Stata's day",
            "    # numbers on a numeric axis where the saved one drew dates.",
            "    _bo = spec.get('build_options', {}) if isinstance(spec, dict) else {}",
            "    _formats = _bo.get('formats', {}) if isinstance(_bo, dict) else {}",
            "    date_vars, _ = _dash_load_columns(",
            "        df, _formats if isinstance(_formats, dict) else {},",
            "        {k for k, v in (type_is_str or {}).items() if v},",
            "        display_names={k: v['expr'] for k, v in",
            "                       _dash_tsop_cols_named(spec).items()})",
            "    # The qualifier columns dash.ado exported: validated and taken",
            "    # out of the frame as masks, as the saved renderer takes them,",
            "    # so no source, tooltip, filter or download holds one.",
            "    # The join-order columns too, first (_dash_take_sort_columns):",
            "    # the qualifier take-out refuses a reserved column it does not name.",
            "    df, sort_keys = _dash_take_sort_columns(df, spec)",
            "    # The time-series columns (WP-30 P1.7): data, labelled with",
            "    # twoway's text, as the saved page takes them.",
            "    df, _tsop_cols = _dash_take_tsop_columns(df, spec)",
            "    # The split columns of a build of several frames (WP-33 33-07):",
            "    # data, each read by its own graphs, as the saved page keeps them.",
            "    _frame_cols = _dash_frame_cols_named(spec)",
            "    _fcs = []",
            "    for _fm in _frame_cols.values():",
            "        for _fe in _fm.values():",
            "            if _fe['col'] not in df.columns:",
            "                raise ValueError('dash: the spec names the frame column %s, which is not in the data.' % _fe['col'])",
            "            if _fe['col'] not in _fcs:",
            "                _fcs.append(_fe['col'])",
            "    df, qual_masks = _dash_take_qual_columns(df, spec, keep=tuple(_tsop_cols) + tuple(_fcs))",
            "    var_labels = _dash_tsop_labels(var_labels, _tsop_cols)",
            "    for _qc in list(qual_masks) + list(sort_keys):",
            "        for _qm in (var_labels, val_label_names, type_is_str):",
            "            if isinstance(_qm, dict):",
            "                _qm.pop(_qc, None)",
            "        if isinstance(date_vars, dict):",
            "            date_vars.pop(_qc, None)",
            "    _st = data_json.get('storageTypes', {})",
            "    storage_types = ({str(k): str(v) for k, v in _st.items()}",
            "                     if isinstance(_st, dict) else {})",
            "    for _qc in list(qual_masks) + list(sort_keys):",
            "        storage_types.pop(_qc, None)",
            "    meta = {",
            "        'var_labels': var_labels,",
            "        'val_label_names': val_label_names,",
            "        'val_labels': val_labels,",
            "        'type_is_str': type_is_str,",
            "        'date_vars': date_vars,",
            "        'qual_masks': qual_masks,",
            "        'sort_keys': sort_keys,",
            "        'storage_types': storage_types,",
            "        'tsop_cols': _tsop_cols,",
            "        'frame_cols': _frame_cols,",
            "    }",
            "    return spec, df, meta",
            "",
            "",
            "# ---- Aggregate compute helpers ----",
            # _compute_histogram, _compute_lfit and _compute_qfit stood
            # here: textual copies no call site reached (the layers are
            # drawn and redrawn through GlyphMapper), all three blind to a
            # weight.  Deleted with WP-18's other dead statistical copies.
            # _compute_rscatter and _compute_pcscatter followed them, as
            # WP-26 (24sep2026): written into every app and called by
            # nothing in it -- rscatter and pcscatter are drawn, and
            # redrawn after a filter move, by GlyphMapper.map_rscatter and
            # map_pcscatter.
            "def _compute_kpi(df, stat, varname, date_vars=None, wexp='', wkind=''):",
            '    """Compute a KPI statistic from df[varname]. Returns float.',
            "",
            "    *wexp* and *wkind* are the card's weight variable and class",
            "    (WP-31 H2k), '' for none; the weights are df[wexp].",
            "",
            "    Delegates to _kpi_statistic, which is the standalone",
            "    renderer's own function copied in verbatim above -- so a",
            "    served card and a saved one cannot compute differently.",
            "    An unknown statistic raises there and is reported as a",
            "    missing value here, exactly as an empty column is.",
            '    """',
            "    try:",
            "        series = (df[varname].dropna() if varname in df.columns",
            "                  else pd.Series([], dtype=float))",
            "        # A date in its Stata values, the saved card's rule (WP-29",
            "        # P0.20).",
            "        series = _dash_kpi_column(series, stat, varname,",
            "                                  (date_vars or {}).get(varname))",
            "        if wexp:",
            "            return float(_kpi_statistic(series, stat,",
            "                                        weights=df[wexp], kind=wkind))",
            "        return float(_kpi_statistic(series, stat))",
            "    except Exception:",
            "        return float('nan')",
            "",
            "",
            "def _format_kpi(value, fmt_str, varname='', stat='', date_vars=None):",
            '    """Format a KPI value, through the saved renderer\'s own formatter.',
            "",
            "    This used to be three lines that matched %[w].[d][fge],",
            "    ALWAYS comma-grouped an `f', ignored the `c' suffix that",
            "    ASKS for grouping, and fell back to round(value, 4) with no",
            "    %9.0g default -- so fmt(%12.0fc) was identical to",
            "    fmt(%12.0f) when served, and a card with no fmt() showed a",
            "    different number of digits than the saved dashboard.",
            '    """',
            "    return _dash_format_kpi_value(",
            "        value, _dash_effective_kpi_fmt(",
            "            {'fmt': fmt_str}, varname, _FORMATS, stat, date_vars),",
            "        varname, stat, date_vars=date_vars,",
            "        storage=_STORAGE_TYPES.get(varname))",
            "",
            "",
        ]

        # ----------------------------------------------------------------
        # 4. make_document(doc)
        # ----------------------------------------------------------------
        lines += [
            "# ---- Served session capacity and memory (WP-30 P1.31a) ----",
            "# One holder per process (bokeh serve runs this module per",
            "# session and shares it): the decoded data, the open sessions'",
            "# slots, the cap and idle time (DASH_MAX_SESSIONS and",
            "# DASH_IDLE_TIMEOUT, else 20 and 60; an invalid value stops the",
            "# app), and the estimator memo.",
            "_DASH_STATE = _dash_served_state()",
            "_DASH_STATE.cap, _DASH_STATE.idle = _dash_session_defaults(os.environ)",
            "# lowess, fpfit and lpoly memoised per process within",
            "# _DASH_MEMO_BYTES; the saved renderer's own are never touched.",
            "if not getattr(GlyphMapper._stata_lowess, '_dash_memo_of', None):",
            "    GlyphMapper._stata_lowess = staticmethod(_dash_memo_wrap(",
            "        GlyphMapper.__dict__['_stata_lowess'].__func__, '_stata_lowess', _DASH_STATE))",
            "    GlyphMapper._compute_lpoly_fit = staticmethod(_dash_memo_wrap(",
            "        GlyphMapper.__dict__['_compute_lpoly_fit'].__func__, '_compute_lpoly_fit', _DASH_STATE))",
            "    GlyphMapper._fp_fit = classmethod(_dash_memo_wrap(",
            "        GlyphMapper.__dict__['_fp_fit'].__func__, '_fp_fit', _DASH_STATE, method=True))",
            "    _compute_lpoly_fit = _dash_memo_wrap(_compute_lpoly_fit, '_compute_lpoly_fit', _DASH_STATE)",
            "    _lpoly_se = _dash_memo_wrap(_lpoly_se, '_lpoly_se', _DASH_STATE)",
            "",
            "",
            "# ---- The recompute worker (WP-30 P1.31b) ----",
            "# A served filter move used to recompute on the server's one event",
            "# loop: one reader's lowess move at 100,000 rows held /health, every",
            "# other session and new sessions for 8.1 s.  A served move now plans on",
            "# the loop, recomputes on one worker thread per process, and is drawn",
            "# in a next-tick callback under the document lock.",
            "class _DashRecomputeWorker:",
            "    \"\"\"One worker thread per process and a queue of one waiting move per",
            "    session slot, latest move first come first served (WP-30 P1.31b).",
            "",
            "    submit() and forget() run on the loop thread; _run() is the worker",
            "    thread.  Past *ceiling* waiting sessions submit() refuses, and the",
            "    caller recomputes inline: never dropped, never queued without bound.",
            "    The condition is never held while a job runs.\"\"\"",
            "",
            "    def __init__(self, ceiling):",
            "        self._cond = _threading.Condition()",
            "        self._pending = _collections.OrderedDict()",
            "        self._thread = None",
            "        self.ceiling = int(ceiling)",
            "        # Held here: bokeh serve clears the module that made the",
            "        # process's one worker once its session ends.",
            "        self._new_thread = _threading.Thread",
            "        self._log = logging.getLogger('dash')",
            "",
            "    def submit(self, slot, job):",
            "        \"\"\"Loop thread: queue *job* for *slot*, replacing its waiting one",
            "        in place; False when *slot* is new and the queue is full.\"\"\"",
            "        with self._cond:",
            "            if slot in self._pending:",
            "                self._pending[slot] = job",
            "                return True",
            "            if len(self._pending) >= self.ceiling:",
            "                return False",
            "            self._pending[slot] = job",
            "            if self._thread is None or not self._thread.is_alive():",
            "                self._thread = self._new_thread(",
            "                    target=self._run, name='dash-recompute', daemon=True)",
            "                self._thread.start()",
            "            self._cond.notify()",
            "            return True",
            "",
            "    def forget(self, slot):",
            "        \"\"\"Loop thread: drop *slot*'s waiting job, if any.\"\"\"",
            "        with self._cond:",
            "            self._pending.pop(slot, None)",
            "",
            "    def _run(self):",
            "        \"\"\"Worker thread: run the oldest waiting job, forever.\"\"\"",
            "        while True:",
            "            with self._cond:",
            "                while not self._pending:",
            "                    self._cond.wait()",
            "                _slot, job = self._pending.popitem(last=False)",
            "            try:",
            "                job()",
            "            except Exception:",
            "                # A closed session's job is dropped unsaid.",
            "                if getattr(_slot, 'alive', True):",
            "                    self._log.exception('dash: a recompute failed')",
            "",
            "",
            "def _dash_recompute_worker():",
            "    \"\"\"Loop thread: the process's one worker, kept in S46's holder as",
            "    ``recompute`` (bokeh serve runs this module once per session, and",
            "    every run shares it), made on first use with the session cap as its",
            "    ceiling.\"\"\"",
            "    _w = getattr(_DASH_STATE, 'recompute', None)",
            "    if _w is None:",
            "        _w = _DASH_STATE.recompute = _DashRecomputeWorker(_DASH_STATE.cap)",
            "    return _w",
            "",
            "",
            "def _dash_worker_wanted(doc):",
            "    \"\"\"Whether *doc*'s moves recompute on the worker: only a document a",
            "    Bokeh server session holds -- the one kind whose next-tick callbacks",
            "    run -- never under a build's trial, and only where the GIL makes the",
            "    worker's shared dict and set operations atomic.  Any other document",
            "    (a test's, the warm-up, Stata's process) recomputes inline.\"\"\"",
            "    _ctx = getattr(doc, 'session_context', None)",
            "    if _ctx is None or _DASH_TRIAL:",
            "        return False",
            "    try:",
            "        from bokeh.server.contexts import BokehSessionContext",
            "    except ImportError:",
            "        return False",
            "    if not isinstance(_ctx, BokehSessionContext):",
            "        return False",
            "    return bool(getattr(_sys, '_is_gil_enabled', lambda: True)())",
            "",
            "",
            "class _DashSlot:",
            "    \"\"\"One served session's place in the recompute queue.  ``gen`` (the",
            "    latest move), ``alive``, ``applied`` and ``failed`` are written on the",
            "    loop thread only; the worker reads ``gen`` to skip a stale job.\"\"\"",
            "    __slots__ = ('gen', 'cue', 'alive', 'applied', 'failed')",
            "",
            "    def __init__(self):",
            "        self.gen, self.cue, self.alive = 0, None, True",
            "        self.applied, self.failed = 0, None",
            "",
            "",
            "def _dash_current_loop():",
            "    \"\"\"Loop thread: the IOLoop a move's result goes back to.\"\"\"",
            "    from tornado.ioloop import IOLoop",
            "    return IOLoop.current()",
            "",
            "",
            "# The worker draws with the mapper and scheme its plan took on the loop,",
            "# never the module's, which S34's per-graph scheme swaps during a build.",
            "_DASH_CTX = _threading.local()",
            "",
            "",
            "def _dash_cur_mapper():",
            "    \"\"\"The plan's mapper on the recompute worker, else _DASH_MAPPER.\"\"\"",
            "    _m = getattr(_DASH_CTX, 'mapper', None)",
            "    return _DASH_MAPPER if _m is None else _m",
            "",
            "",
            "def _dash_cur_scheme():",
            "    \"\"\"The scheme drawn with beside _dash_cur_mapper(): the thread's own",
            "    (a recompute or a build off the loop, WP-32), else _DASH_SCHEME.\"\"\"",
            "    if getattr(_DASH_CTX, 'mapper', None) is None:",
            "        return _DASH_SCHEME",
            "    _s = getattr(_DASH_CTX, 'scheme', None)",
            "    return _DASH_SCHEME if _s is None else _s",
            "",
            "",
            "# WP-32: the session limiter and the open-session cap are read and",
            "# written by one build at a time.",
            "_DASH_BUILD_GATE = getattr(_DASH_STATE, 'build_gate', None)",
            "if _DASH_BUILD_GATE is None:",
            "    _DASH_BUILD_GATE = _DASH_STATE.build_gate = _threading.Lock()",
            "",
            "",
            "def _dash_plan_mapper(mapper, scheme):",
            "    \"\"\"Loop thread: a copy of *mapper* with mutable state of its own --",
            "    the per-layer colour rows, the z options and a translator reading",
            "    the copy's scheme -- for one recompute on the worker.\"\"\"",
            "    _m = _copy.copy(mapper)",
            "    _m.z_options = {}",
            "    _m.z_context = (None, '')",
            "    _m.colorvar_domain = None",
            "    _m.colorvar_rows = None",
            "    _m.scheme = scheme",
            "    if type(getattr(mapper, 'tr', None)) is OptionTranslator:",
            "        _m.tr = OptionTranslator(scheme_of=lambda: _m.scheme)",
            "    return _m",
            "",
            "",
            "# dash's own catch_warnings blocks, serialised across threads: each swaps",
            "# the process's warning filters, and two overlapping blocks can leave an",
            "# `ignore' installed for good.  Every block wraps a vectorised step, never",
            "# an estimator, so the loop waits at most one such step.",
            "_DASH_WARN_LOCK = getattr(_DASH_STATE, 'warn_lock', None)",
            "if _DASH_WARN_LOCK is None:",
            "    _DASH_WARN_LOCK = _DASH_STATE.warn_lock = _threading.RLock()",
            "_DASH_WARN_LOCK_STATS = {'max_hold': 0.0}",
            "",
            "",
            "# The real catch_warnings, kept in the process's holder: once a serving",
            "# process locks the library's blocks too (_dash_lock_library_warnings),",
            "# warnings.catch_warnings is the locked class, and an app loaded again",
            "# (bokeh serve runs it per session) must not build on that.",
            "_DASH_CATCH_BASE = getattr(_DASH_STATE, 'orig_catch_warnings', None) or warnings.catch_warnings",
            "",
            "",
            "class _DashLockedCatchWarnings(_DASH_CATCH_BASE):",
            "    \"\"\"warnings.catch_warnings held under the process's warn lock.",
            "    Its names are its own: it is the process's catch_warnings past",
            "    the module that made it, which bokeh serve clears.\"\"\"",
            "    _dash_lock = _DASH_WARN_LOCK",
            "    _dash_clock = staticmethod(_time.perf_counter)",
            "    _dash_stats = _DASH_WARN_LOCK_STATS",
            "",
            "    def __enter__(self):",
            "        self._dash_lock.acquire()",
            "        self._dash_t0 = self._dash_clock()",
            "        try:",
            "            return super().__enter__()",
            "        except BaseException:",
            "            self._dash_lock.release()",
            "            raise",
            "",
            "    def __exit__(self, *exc):",
            "        try:",
            "            return super().__exit__(*exc)",
            "        finally:",
            "            _held = self._dash_clock() - self._dash_t0",
            "            if _held > self._dash_stats['max_hold']:",
            "                self._dash_stats['max_hold'] = _held",
            "            self._dash_lock.release()",
            "",
            "",
            "class _DashWarnings:",
            "    \"\"\"The app's name ``warnings``: the real module, but catch_warnings",
            "    serialised.  Attributes set through it reach the real module.\"\"\"",
            "    catch_warnings = _DashLockedCatchWarnings",
            "",
            "    def __init__(self, real):",
            "        object.__setattr__(self, '_dash_real', real)",
            "",
            "    def __getattr__(self, name):",
            "        return getattr(object.__getattribute__(self, '_dash_real'), name)",
            "",
            "    def __setattr__(self, name, value):",
            "        setattr(object.__getattribute__(self, '_dash_real'), name, value)",
            "",
            "",
            "def _dash_lock_library_warnings():",
            "    \"\"\"A serving process only (WP-32): every catch_warnings block in the",
            "    process -- pandas', numpy's, Bokeh's, read through the warnings",
            "    module when they run -- held under the warn lock as dash's own are,",
            "    so a block on a build or recompute thread and one on the loop never",
            "    interleave and leave a filter swapped.  Once per process; never in",
            "    Stata's process, a trial or a test that does not ask.\"\"\"",
            "    # The real module (the app's name warnings is the _DashWarnings proxy).",
            "    _w = _sys.modules['warnings']",
            "    _orig = getattr(_DASH_STATE, 'orig_catch_warnings', None)",
            "    if _orig is None:",
            "        _orig = _DASH_STATE.orig_catch_warnings = _w.catch_warnings",
            "    if _w.catch_warnings is _orig:",
            "        _w.catch_warnings = _DashLockedCatchWarnings",
            "",
            "",
            "if not isinstance(warnings, _DashWarnings):",
            "    warnings = _DashWarnings(warnings)",
            "def make_document(doc):",
            '    """Bokeh Server document factory — called once per browser connection.',
            "",
            "    Builds the full dashboard layout including figures, KPI cards,",
            "    filter widgets, and wires all Python callbacks.",
            '    """',
            "    # The page's Content-Security-Policy, as a <meta> in Bokeh's own",
            "    # page template (WP-20).  A <meta> because it is the one form",
            "    # that also holds under `bokeh serve app.py', which gives an app",
            "    # no hook into its responses; `python app.py' sends the policy",
            "    # as a header too.  Set first, so that a session refused below",
            "    # is served under the policy as well.  One nonce per document,",
            "    # so one per page: Bokeh renders one page per session (WP-30 P1.29).",
            "    doc.template = _dash_served_template(_dash_new_nonce())",
            "    # The previous document's style notes, forgotten: one note per",
            "    # (option, value) per render, as DashRenderer.render() does.",
            "    _dash_reset_notes()",
            "    # WP-31 H4: a bundle other than the shipped one, said once a",
            "    # process (the holder remembers), not once a session.",
            "    if not getattr(_DASH_STATE, 'bundle_noted', False):",
            "        _DASH_STATE.bundle_noted = True",
            "        _dash_bn = _dash_env_bundle_note()",
            "        if _dash_bn:",
            "            warnings.warn(_dash_bn, UserWarning)",
            "    # ---- The dashboard's key (WP-29 P0.12a) ----",
            "    # Before the limiter, so a client without the key spends no",
            "    # session budget, and before the data is decoded.  With no key",
            "    # installed and none in the environment (bokeh serve), the",
            "    # process makes its own (ratified 01oct2026): never no key.",
            "    if not _dash_session_token_ok(doc, _DASH_SERVE_TOKEN or _dash_env_token() or _dash_bokeh_serve_key(doc)):",
            "        doc.add_root(Div(text=_DASH_TOKEN_REFUSED_HTML))",
            "        return",
            "    # ---- Rate-limit enforcement at session creation ----",
            "    # The bucket key comes from the shared helper: the peer's",
            "    # remote_ip, which the client cannot forge.  X-Forwarded-For is",
            "    # used only with --trust-forwarded-for, and then only its last",
            "    # hop, validated as an IP and kept in its own key space.",
            "    try:",
            "        _req = doc.session_context.request",
            "        _client_ip = _client_ip_from_request(_req)",
            "    except Exception:",
            "        _client_ip = '0.0.0.0'",
            "    # The limiter and the cap, one build at a time (WP-32: builds",
            "    # run on the build threads).",
            "    with _DASH_BUILD_GATE:",
            "        _dash_allowed = _SESSION_LIMITER.is_allowed(_client_ip)",
            "        _dash_opened = _dash_allowed and _dash_session_open(_DASH_STATE, doc)",
            "    if not _dash_allowed:",
            "        doc.add_root(Div(text=(",
            "            '<h2 style=\"font-family:sans-serif;color:#c00\">429 Too Many Requests</h2>'",
            "            '<p style=\"font-family:sans-serif\">Rate limit exceeded. '",
            "            'Please wait a moment before reconnecting.</p>'",
            "        )))",
            "        return",
            "    # ---- The open-session cap (WP-30 P1.31a) ----",
            "    # python app.py answers a page past the cap with a 503 before",
            "    # any session; bokeh serve has no such hook, and a session can",
            "    # race past it, so the cap holds here too: the busy text alone.",
            "    if not _dash_opened:",
            "        doc.add_root(Div(text=_DASH_BUSY_HTML))",
            "        return",
            "    # ---- The session's place in the recompute queue (WP-30 P1.31b) ----",
            "    _slot = _DashSlot()",
            "",
            "    def _dash_worker_forget(session_context, _st=_DASH_STATE):",
            "        # Loop thread: the session closed or idled out; its waiting",
            "        # move is forgotten and a running one's result dropped.  Run",
            "        # after bokeh serve clears this module: no module name.",
            "        _slot.alive = False",
            "        _slot.gen += 1",
            "        _w = getattr(_st, 'recompute', None)",
            "        if _w is not None:",
            "            _w.forget(_slot)",
            "    if _dash_worker_wanted(doc):",
            "        doc.on_session_destroyed(_dash_worker_forget)",
            "",
            "    # Decoded once per process and shared read-only (WP-30 P1.31a).",
            "    spec, df, meta = _dash_shared_payload(_DASH_STATE, _SPEC_B64, _DATA_B64, _load_spec_and_data)",
            "    # A session's last filter, brush or CSV event: the idle clock.",
            "    _dash_last = [_time.monotonic()]",
            "",
            "    def _dash_touch(fn):",
            "        def _touched(*a, **k):",
            "            _dash_last[0] = _time.monotonic()",
            "            return fn(*a, **k)",
            "        return _touched",
            "    # The masks of the qualifier columns dash.ado exported: every",
            "    # qualifier of a spec it wrote selects its rows with one, and",
            "    # none is translated (_dash_qualified_frame's qual).",
            "    _qual_masks = meta['qual_masks']",
            "    # The split columns' map (WP-33 33-07), as the saved page reads it.",
            "    _frame_cols = meta.get('frame_cols', {}) or {}",
            "    # This document's own copies of the format maps, so a graph's",
            "    # frame view (_dash_frame_in) rebinds them for this document only.",
            "    _FORMATS = dict(globals()['_FORMATS'])",
            "    _NUM_FORMATS = dict(globals()['_NUM_FORMATS'])",
            "    # sort(varlist)'s ranks, by frame label (_dash_join_key).",
            "    _sort_keys = meta['sort_keys']",
            "    graphs = spec.get('graphs', [])",
            "    kpi_defs = spec.get('kpis', [])",
            "    bo = spec.get('build_options', {})",
            "    # The resource limits (WP-19), as the build resolved them.",
            "    _dash_lim = _dash_limits(bo)",
            "    link_opt = bo.get('link', '') or ''",
            "    # Raw: the header builder escapes it exactly once.",
            "    title_text = bo.get('title', '') or ''",
            "",
            "    var_labels = meta['var_labels']",
            "    # The dataset's Stata display formats, for the tooltip's",
            "    # own number formatting.  Resolved at build time into",
            "    # _NUM_FORMATS with the SAME predicate the saved renderer",
            "    # uses, so `%9.0fc' reads the same in both.",
            "    _num_formats = _NUM_FORMATS",
            "    val_label_names = meta['val_label_names']",
            "    val_labels = meta['val_labels']",
            "    # The date variables, as the loader read them: the frame holds",
            "    # them as datetime64[ms], exactly as the saved renderer's does,",
            "    # so axes, tooltips, cards, widgets and moves read dates.",
            "    _date_vars = dict(meta.get('date_vars', {}) or {})",
            "    # Each variable's storage type (WP-28 S04), for the writer.",
            "    _storage_types = dict(meta.get('storage_types', {}) or {})",
            "    # The KPI writer's module-level view of the same map",
            "    # (_format_kpi is module-level; WP-28, GAPS2 E1).",
            "    # Never emptied on the way (WP-32): a build off the loop",
            "    # rewrites it while the loop may format another session's card.",
            "    for _st_k in [k for k in _STORAGE_TYPES if k not in _storage_types]:",
            "        _STORAGE_TYPES.pop(_st_k, None)",
            "    _STORAGE_TYPES.update(_storage_types)",
            "    # One Stata formatter model per format, for this document",
            "    # only: a Bokeh model belongs to one document (WP-28 S12).",
            "    _fmt_cache = {}",
            "    # The mapper and scheme this build draws with (WP-32): the",
            "    # module's on the loop, a copy of its own on a build thread",
            "    # (_dash_build_off_loop); the session's moves copy them.",
            "    _doc_mapper, _doc_scheme = _dash_cur_mapper(), _dash_cur_scheme()",
            "    _dash_page_settings(_dash_cur_mapper(), _fmt_cache, spec.get('build_options', {}))",
            "    # The dataset's Stata metadata reaches the mapper, as it does",
            "    # when the saved renderer builds one: a served colour key used",
            "    # to read '0'/'1' where the saved one reads the value labels.",
            "    _dash_attach_labels(_dash_cur_mapper(), var_labels, val_labels,",
            "                        val_label_names, date_vars=_date_vars,",
            "                        numeric_formats=_NUM_FORMATS,",
            "                        storage_types=_storage_types,",
            "                        formats=_FORMATS)",
            "    # WP-33 33-07 (DECISIONS A-23): a graph the spec's frame_cols",
            "    # map names is built from its own frame's view -- the frame and",
            "    # every metadata map, the saved renderer's _dash_graph_frame --",
            "    # and everything is put back after it.",
            "    def _dash_frame_in(gname):",
            "        nonlocal df, var_labels, val_labels, val_label_names, _date_vars",
            "        nonlocal _storage_types, _FORMATS, _NUM_FORMATS, _num_formats, meta",
            "        _cols = {v: e['col'] for v, e in (_frame_cols.get(gname) or {}).items()}",
            "        if not _cols:",
            "            return None",
            "        _saved = (df, var_labels, val_labels, val_label_names, _date_vars,",
            "                  _storage_types, _FORMATS, _NUM_FORMATS, _num_formats, meta)",
            "        _tis = meta.get('type_is_str') or {}",
            "        _m = {'variable_labels': var_labels, 'value_labels': val_labels,",
            "              'value_label_names': val_label_names, 'formats': _FORMATS,",
            "              'numeric_formats': _NUM_FORMATS, 'date_vars': _date_vars,",
            "              'storage_types': _storage_types,",
            "              'string_vars': {k for k, v in _tis.items() if v}}",
            "        df, _v = _dash_frame_view(df, _m, _cols)",
            "        var_labels, val_labels = _v['variable_labels'], _v['value_labels']",
            "        val_label_names, _FORMATS = _v['value_label_names'], _v['formats']",
            "        _NUM_FORMATS = _num_formats = _v['numeric_formats']",
            "        _date_vars, _storage_types = _v['date_vars'], _v['storage_types']",
            "        _tis2 = {k: (k in _v['string_vars']) for k in set(_tis) | set(_v['string_vars'])}",
            "        meta = dict(meta, var_labels=var_labels, val_labels=val_labels,",
            "                    val_label_names=val_label_names, date_vars=_date_vars,",
            "                    storage_types=_storage_types, type_is_str=_tis2)",
            "        _dash_attach_labels(_dash_cur_mapper(), var_labels, val_labels,",
            "                            val_label_names, date_vars=_date_vars,",
            "                            numeric_formats=_NUM_FORMATS,",
            "                            storage_types=_storage_types, formats=_FORMATS)",
            "        _dash_cur_mapper().dataset = df",
            "        return _saved",
            "    def _dash_frame_out(_saved):",
            "        nonlocal df, var_labels, val_labels, val_label_names, _date_vars",
            "        nonlocal _storage_types, _FORMATS, _NUM_FORMATS, _num_formats, meta",
            "        if _saved is None:",
            "            return",
            "        (df, var_labels, val_labels, val_label_names, _date_vars,",
            "         _storage_types, _FORMATS, _NUM_FORMATS, _num_formats, meta) = _saved",
            "        _dash_attach_labels(_dash_cur_mapper(), var_labels, val_labels,",
            "                            val_label_names, date_vars=_date_vars,",
            "                            numeric_formats=_NUM_FORMATS,",
            "                            storage_types=_storage_types, formats=_FORMATS)",
            "        _dash_cur_mapper().dataset = df",
            "    def _dash_frame_rows(gname, frame):",
            "        # A move's rows of one graph, its split columns read under",
            "        # the variables' names (the data of _dash_frame_in's view).",
            "        _cols = {v: e['col'] for v, e in (_frame_cols.get(gname) or {}).items()}",
            "        if not _cols:",
            "            return frame",
            "        return frame.assign(**{v: frame[c] for v, c in _cols.items()})",
            "    # The session's c(level): a band with no level() of its own",
            "    # draws at it.  It used to reach the legend key and never",
            "    # the band, so `set level 90' served a 95% band labelled 90%.",
            "    _dash_cur_mapper().default_level = _dash_session_level(bo)",
            "    # Stata's data in memory -- the whole frame, not a filter's",
            "    # rows -- for lowess adjust and lpoly's grid, as the saved",
            "    # renderer sets it.",
            "    _dash_cur_mapper().dataset = df",
            "    # WP-31 H2t: every table graph's variables as display text,",
            "    # before the page plan and any source, as the saved renderer adds them.",
            "    _tbl_want = []",
            "    for _gt in graphs:",
            "        if _dash_table_spec(_gt.get('graph_options', {}) or {}, _dash_lim):",
            "            _tbl_want += [_v for _v in _dash_table_vars(_gt) if _v not in _tbl_want]",
            "    if _tbl_want:",
            "        _dash_table_text_frame(df, _tbl_want, _FORMATS, _storage_types,",
            "                               val_labels, val_label_names, var_labels,",
            "                               _date_vars, dp=_dash_cache_dp(_fmt_cache),",
            "                               bcal=_fmt_cache.get('bcal'))",
            "    # WP-33 33-07: a table graph that reads a variable from its",
            "    # frame's split column writes that frame's text on its own rows.",
            "    for _gt in graphs:",
            "        _gtn = _gt.get('graph_options', {}).get('name', '')",
            "        if _gtn not in _frame_cols or not _dash_table_spec(_gt.get('graph_options', {}) or {}, _dash_lim):",
            "            continue",
            "        _gtv = [_v for _v in _dash_table_vars(_gt) if _v in _frame_cols[_gtn]]",
            "        _gtr = _dash_qual_mask(_gt, _qual_masks)",
            "        if not _gtv or _gtr is None:",
            "            continue",
            "        _fsv = _dash_frame_in(_gtn)",
            "        try:",
            "            _vdf = df.copy()",
            "            _dash_table_text_frame(_vdf, _gtv, _FORMATS, _storage_types,",
            "                                   val_labels, val_label_names, var_labels,",
            "                                   _date_vars, dp=_dash_cache_dp(_fmt_cache),",
            "                                   bcal=_fmt_cache.get('bcal'))",
            "        finally:",
            "            _dash_frame_out(_fsv)",
            "        _gtr = _gtr.reindex(df.index, fill_value=False).to_numpy(dtype=bool)",
            "        for _v in _gtv:",
            "            _c = _DASH_TABLE_PREFIX + _v",
            "            if _c in _vdf.columns and _c in df.columns:",
            "                df.loc[_gtr, _c] = _vdf.loc[_gtr, _c]",
            "",
            "    # ---- Determine linked graphs, by the saved renderer's rule ----",
            "    # WP-31 H2l: each link() copy is a group with a source of its own.",
            "    _link_groups = _dash_link_groups(",
            "        link_opt, [g.get('graph_options', {}).get('name', '')",
            "                   for g in graphs])",
            "    linked_names = set(n for _lg in _link_groups for n in _lg)",
            "    # brush(filter) hides what a selection leaves out (WP-31 H2l).",
            "    _brush_filter = _dash_brush_mode(bo) == 'filter'",
            "    _BRUSH_ALPHA = 0.0 if _brush_filter else _NONSELECTION_ALPHA",
            "",
            "    # The filters, parsed at build time; the page plan reads them.",
            "    _filter_specs = " + repr(filter_specs),
            "    # WP-29 P0.11: the rows and cells this document may send --",
            "    # the saved page's plan, by the one function both modes run.",
            "    _EMBED = _dash_embed_plan(spec, df, _qual_masks,",
            "                              link_opt, _filter_specs,",
            "                              _dash_csv_wanted(bo))",
            "    # WP-29 P0.11: the browser receives the saved page's row numbers,",
            "    # never an observation's own (_dash_page_index).  Every map keyed",
            "    # by row is relabelled with the frame, row for row.",
            "    _dash_old_index = df.index",
            "    df.index = _dash_page_index(_dash_old_index, _EMBED['rows'])",
            "    _qual_masks = _dash_relabel(_qual_masks, _dash_old_index, df.index)",
            "    _sort_keys = _dash_relabel(_sort_keys, _dash_old_index, df.index)",
            "    _EMBED = _dash_relabel(_EMBED, _dash_old_index, df.index)",
            "    # Each graph's rows (page ranks) and each link group's mask.",
            "    _EMBED_GROWS = {_g: df.index[_m.to_numpy(dtype=bool)]",
            "                    for _g, _m in _EMBED['graph_rows'].items()}",
            "    _EMBED_LINKS = [_m.to_numpy(dtype=bool)",
            "                    for _m in (_EMBED.get('link_group_rows') or [])]",
            "",
            "    # ---- Collect all variable names ----",
            "    # A dict, for its order: the columns of a linked source are in",
            "    # the order the graphs name them, the same every run.",
            "    all_vars = {}",
            "    for g in graphs:",
            "        for p in g.get('plots', []):",
            "            for k in _DASH_PLOT_VAR_KEYS:",
            "                v = p.get(k, '')",
            "                if v and v in df.columns: all_vars[v] = None",
            "            # colorvar() and mlabel() name columns too, and so does",
            "            # hover(): a linked graph draws from the shared source,",
            "            # which must carry them.  Measured without this: a linked",
            "            # hover(price) had no price and a linked mlabel(rep) no labels.",
            "            for _cv in _dash_option_columns(p.get('options', {}), df.columns):",
            "                all_vars[_cv] = None",
            "        for _hc in (g.get('graph_options', {}).get('hover', '') or '').split():",
            "            if _hc in df.columns: all_vars[_hc] = None",
            "    for kpi in kpi_defs:",
            "        v = kpi.get('var', '')",
            "        if v and v in df.columns: all_vars[v] = None",
            "",
            "    # ---- Build shared ColumnDataSource for linked graphs ----",
            "    #",
            "    # 'index' carries the frame's own row labels.  Without it a",
            "    # selection on this source cannot be mapped back to rows, and",
            "    # a linked graph's brush would compute over the wrong ones.",
            "    linked_vars = _dash_with_codes(list(all_vars), df.columns)",
            "    # Each link group's rows only, each column blanked where the",
            "    # page does not read it (WP-29 P0.11); one source per group",
            "    # (WP-31 H2l), and each group's member names to it.",
            "    _shared_sources = []",
            "    _shared_of = {}",
            "    _shared_pos_of = {}",
            "    for _k, _lg in enumerate(_link_groups):",
            "        _ldf = df[_EMBED_LINKS[_k]]",
            "        _shared_data = {v: _dash_column_values(_dash_embed_values(",
            "                            _ldf[v], _EMBED['need'].get(v)))",
            "                        if v in df.columns else []",
            "                        for v in linked_vars}",
            "        _shared_data['index'] = list(_ldf.index)",
            "        _ss = ColumnDataSource(_shared_data)",
            "        # A jittered scatter puts its points on it, as on the saved",
            "        # page (GlyphMapper._linked_jitter_columns).",
            "        _ss._dash_link_source = True",
            "        _ss._dash_link_group = _k",
            "        _shared_sources.append(_ss)",
            "        # Positions in it, by row label, for the CDSView a",
            "        # qualified linked graph needs.",
            "        _shared_pos_of[id(_ss)] = {_lbl: _i for _i, _lbl",
            "                                   in enumerate(_ldf.index)}",
            "        for _n in _lg:",
            "            _shared_of[_n] = _ss",
            "",
            "    # ---- Per-graph independent sources (for non-linked) ----",
            "    graph_sources: dict = {}",
            "    for g in graphs:",
            "        # WP-33 33-07: the graph's own frame view (A-23).",
            "        _fsv = _dash_frame_in(g.get('graph_options', {}).get('name', ''))",
            "        try:",
            "            gname = g.get('graph_options', {}).get('name', '')",
            "            if gname in linked_names:",
            "                graph_sources[gname] = [_shared_of[gname]]",
            "            else:",
            "                gvars = []",
            "                for p in g.get('plots', []):",
            "                    for k in _DASH_PLOT_VAR_KEYS:",
            "                        v = p.get(k, '')",
            "                        if v and v in df.columns and v not in gvars:",
            "                            gvars.append(v)",
            "                # The graph's planned rows, blanked, with their labels so",
            "                # a move refreshes it by identity (WP-29 P0.11).",
            "                _pdf = df[df.index.isin(_EMBED_GROWS.get(gname, df.index[0:0]))]",
            "                _pdata = {v: _dash_column_values(_dash_embed_values(",
            "                              _pdf[v], _EMBED['need'].get(v)))",
            "                          for v in gvars}",
            "                if gvars:",
            "                    _pdata['index'] = list(_pdf.index)",
            "                graph_sources[gname] = [ColumnDataSource(_pdata)",
            "                                        if gvars else ColumnDataSource({})]",
            "        finally:",
            "            _dash_frame_out(_fsv)",
            "",
            "    # ---- Aggregated plot ColumnDataSources ----",
            "    # key: (gname, plot_index) → {'source': CDS, 'compute': callable}",
            "    agg_sources: dict = {}",
            "",
            "    # ---- Color resolution helper (handles named Stata colors + hex + RGB) ----",
            "    # ---- The if_expr whitelist ----",
            "    # _validate_if_expr is copied in above, from the same",
            "    # source the saved renderer runs.  This app used to carry",
            "    # its own `_safe_g' written out as string literals: the",
            "    # two node sets happened to agree, and nothing made them.",
            "    _safe_g = _validate_if_expr",
            "",
            "    # ---- Build figures ----",
            "    figures: dict = {}",
            "    # Each figure's tools come from _DASH_FIGURE_TOOLS, the saved",
            "    # renderer's string, which bokeh_figure() turns into new tools",
            "    # on every call.  A TOOLS list of five instances stood here and",
            "    # was handed to every figure, so all of them shared one set.",
            "",
            "    _redrawn_ids = set()",
            "    # Sub-option reports already made this render, so a by()",
            "    # panel does not repeat its graph's.",
            "    _reported_subopts = set()",
            "    # text() and ttext() Labels drawn this render (WP-30 P1.10).",
            "    _at_budget = {'n': 0}",
            "",
            "    def _dash_draw_layer(fig, g_df, plot, pi, gname, _ln, _shared, _fallback,",
            "                         sidx=None, cv_domain=None):",
            '        """Draw one layer of one figure; return (layer_source, [drawn sources]).',

            "        The one place a plot type is dispatched to its mapper,",
            "        for the live figure, for every by() panel, and for the",
            "        redraw a filter move triggers.  Family order is the",
            "        saved renderer's: literal, function, pc, range, else.",
            '        """',
            "        # The p# twoway draws the layer in, a ci fit counting as two",
            "        # plots (_dash_plot_style_indices); pi when no caller says.",
            "        # The plan's mapper on the recompute worker (WP-30 P1.31b).",
            "        _m = _dash_cur_mapper()",
            "        _sidx = pi if sidx is None else sidx",
            "        ptype = str(plot.get('type', '') or '').lower()",
            "        opts = plot.get('options', {})",
            "        yvar = plot.get('yvar', '') or plot.get('var', '')",
            "        xvar = plot.get('xvar', '')",
            "        _hv = _hover_cols_of(gname)",
            "        _before = len(fig.renderers)",
            "        _before_c = len(fig.center)",
            "        _ly_src = None",
            "        # WP-29 P0.16: the layer's colour rows, the frame before",
            "        # any missing x or y is dropped (twoway counts those rows);",
            "        # a redraw hands in the build's.  Reset after the layer.",
            "        _m.colorvar_domain = (",
            "            cv_domain if cv_domain is not None",
            "            else _dash_colorvar_domain(g_df, opts))",
            "        # The colour rows' identities and the graph whose mask a",
            "        # move keeps them by (BUGS.md \"After a filter move a colour",
            "        # key leaves out the kept rows whose x or y is missing\");",
            "        # none on a redraw, whose plans are thrown away.",
            "        _m.colorvar_rows = (",
            "            {'ids': _dash_colorvar_domain_ids(g_df), 'graph': gname}",
            "            if cv_domain is None and str(opts.get('colorvar') or '').strip()",
            "            else None)",
            "        _m.colorvar_type = str(ptype or '').lower()",
            "        try:",
            "            if ptype == 'scatteri':",
            "                _m.map_scatteri(fig, plot.get('values', []), opts, color_idx=_sidx)",
            "            elif ptype == 'pci':",
            "                _m.map_pci_literal(fig, plot.get('values', []), opts, color_idx=_sidx)",
            "            elif ptype == 'pcarrowi':",
            "                _m.map_pcarrowi(fig, plot.get('values', []), opts, color_idx=_sidx)",
            "            elif ptype == 'function':",
            "                _fn_range, _fn_n = _dash_function_args(opts)",
            "                _m.map_function(fig, plot.get('expr', ''), _fn_range, _fn_n, opts,",
            "                                          color_idx=_sidx, points=plot.get('points'))",
            "            elif ptype in _DASH_PC_TYPES:",
            "                # The mlabel() column rides along, as the saved page's",
            "                # source carries it (pccapsym labels its first point).",
            "                _ly_src, _ok = _dash_pc_source(",
            "                    g_df, plot.get('y1var', ''), plot.get('x1var', ''),",
            "                    plot.get('y2var', ''), plot.get('x2var', ''),",
            "                    _dash_mlabel_names(opts)[0],",
            "                    extra_cols=_hv + _dash_option_columns(opts, g_df.columns))",
            "                if _ok:",
            "                    # sort(varlist)'s rank, by frame label (WP-32).",
            "                    _jo = _dash_join_key(_ly_src, _sort_keys, _dash_sort_col_of(plot, spec))",
            "                    _dash_add_pc_glyph(",
            "                        _m, fig, _ly_src, ptype,",
            "                        plot.get('y1var', ''), plot.get('x1var', ''),",
            "                        plot.get('y2var', ''), plot.get('x2var', ''),",
            "                        opts, color_idx=_sidx, order=_jo)",
            "            elif ptype in _DASH_CONTOUR_TYPES:",
            "                # WP-31 B4b: z cut over the (x, y) plane; the mapper",
            "                # builds its own sources from the layer's rows.",
            "                _ly_src, _ly_view = _dash_layer_source(",
            "                    g_df, df, xvar, yvar, '',",
            "                    gname, _ln, _shared, _shared_pos_of.get(id(_shared)), _fallback,",
            "                    extra_cols=_hv + [plot.get('zvar', '')]",
            "                    + _dash_option_columns(opts, df.columns))",
            "                if _ly_src is not None:",
            "                    _dash_add_glyph(",
            "                        _m, fig, _ly_src, ptype, yvar, xvar, opts,",
            "                        view=_ly_view, color_idx=_sidx,",
            "                        zvar=plot.get('zvar', ''))",
            "            elif ptype in _DASH_RANGE_TYPES or ptype in _DASH_RANGEPT_TYPES:",
            "                y1var = plot.get('yvar1', '') or plot.get('yvar', '') or plot.get('y1var', '')",
            "                y2var = plot.get('yvar2', '') or plot.get('y2var', '')",
            "                # WP-31 B1: a range-point layer's marker variable (y3)",
            "                # rides along in its source.",
            "                y3var = (plot.get('yvar', '') or ''",
            "                         if ptype in _DASH_RANGEPT_TYPES else '')",
            "                if not y2var:",
            "                    # The saved page's words (_dash_add_glyph).",
            "                    _dash_note_no_second_y(ptype)",
            "                _ly_src, _ly_view, _ok = _dash_range_source(",
            "                    g_df, y1var, y2var, xvar, opts.get('mlabel', ''),",
            "                    extra_cols=_hv + ([y3var] if y3var else [])",
            "                    + _dash_option_columns(opts, df.columns),",
            "                    df=df, gname=gname, linked_names=_ln,",
            "                    shared_source=_shared, shared_pos=_shared_pos_of.get(id(_shared)))",
            "                # A joining layer's join key, read by frame label.",
            "                _jo = (_dash_join_key(_ly_src, _sort_keys, _dash_sort_col_of(plot, spec))",
            "                       if (ptype in _DASH_JOIN_TYPES or ptype in _DASH_ORDER_TYPES) and _ok else None)",
            "                if _ok:",
            "                    # WP-28 E14: a linked rspike/rconnected draws _shared",
            "                    # through _ly_view, as an ordinary linked layer does",
            "                    # (_dash_layer_source), so a selection reaches it too.",
            "                    _dash_add_glyph(",
            "                        _m, fig, _ly_src, ptype, y1var, xvar,",
            "                        opts, y2var=y2var, view=_ly_view, color_idx=_sidx,",
            "                        order=_jo, y3var=y3var)",
            "            else:",
            "                _ly_src, _ly_view = _dash_layer_source(",
            "                    g_df, df, xvar, yvar, opts.get('mlabel', ''),",
            "                    gname, _ln, _shared, _shared_pos_of.get(id(_shared)), _fallback,",
            "                    extra_cols=_hv + _dash_option_columns(opts, df.columns),",
            "                    # mband and mspline read the rows missing y or x too:",
            "                    # the band count and range are twoway's (WP-31 C6b).",
            "                    # WP-47 PIC-10: a dot row for a missing y.",
            "                    keep_missing=('y' if ptype == 'dot' and _dash_dot_extends(opts)",
            "                                  else _dash_join_spec(opts)[1] == 'n'",
            "                                  or ptype in ('mband', 'mspline')))",
            "                _jo = (_dash_join_key(_ly_src, _sort_keys, _dash_sort_col_of(plot, spec))",
            "                       if (ptype in _DASH_JOIN_TYPES or ptype in _DASH_ORDER_TYPES) and _ly_src is not None else None)",
            "                if _ly_src is not None:",
            "                    _dash_add_glyph(",
            "                        _m, fig, _ly_src, ptype, yvar, xvar, opts,",
            "                        view=_ly_view, color_idx=_sidx, order=_jo)",
            "        finally:",
            "            _m.colorvar_domain = None",
            "            _m.colorvar_rows = None",
            "        # colorlevels()/colorcuts(): the layer's relevel plan.",
            "        _dash_cvar_bins_layer(fig.renderers[_before:])",
            "        # A yaxis(2)/xaxis(2) layer draws on the secondary range, its",
            "        # marker labels and arrowheads with it.",
            "        # WP-44 AX-19: the rows each of its variables is read over, on a",
            "        # source of its own a filter move rewrites (graph_sources).",
            "        _rh_src = _dash_rows_source(g_df, plot)",
            "        if _rh_src is not None:",
            "            _dash_stamp_layer_rows(fig.renderers[_before:], plot, _rh_src, checked=True)",
            "        # A horizontal layer, drawn upright, is turned once (WP-30 P1.9a).",
            "        if _dash_is_horizontal(plot):",
            "            _dash_transpose_layer(fig, fig.renderers[_before:],",
            "                                  list(fig.center[_before_c:]), ptype)",
            "        _dash_assign_axis_ranges(fig, fig.renderers[_before:], opts,",
            "                                 list(fig.center[_before_c:]))",
            "        # A raw date on an axis that is no date axis, in its Stata",
            "        # units through the date transform (WP-30 P1.23a).",
            "        _dash_layer_in_axis_units(fig, fig.renderers[_before:],",
            "                                  list(fig.center[_before_c:]), plot,",
            "                                  _date_vars, _fmt_cache)",
            "        # Outlines where twoway's alignment puts them (WP-47 basic:PT-4).",
            "        _dash_stroke_outlines(fig, fig.renderers[_before:])",
            "        _srcs = []",
            "        for _rr in fig.renderers[_before:]:",
            "            # A colour key's invisible swatches are not a layer",
            "            # source: not refreshed, not redrawn.",
            "            if _dash_is_swatch(_rr):",
            "                continue",
            "            # A contour renderer has no source of its own: its fill",
            "            # and line children's, in that order (WP-31 B4b).",
            "            for _rs in ([getattr(_rr, 'data_source', None)]",
            "                        + list(getattr(_rr, '_dash_contour_sources', []))):",
            "                if _rs is not None and all(_rs is not _s for _s in _srcs):",
            "                    _srcs.append(_rs)",
            "        return _ly_src, _srcs",
            "",
            "    def _dash_table_copy(gname, frame, cols):",
            "        # A source of a data table's text over *frame*'s rows the",
            "        # document holds, with their labels (WP-31 H2t).",
            "        _f = frame[frame.index.isin(_EMBED_GROWS.get(gname, frame.index[0:0]))]",
            "        _d = {_DASH_TABLE_PREFIX + _v: _dash_column_values(",
            "                  _dash_embed_values(_f[_DASH_TABLE_PREFIX + _v],",
            "                                     _EMBED['need'].get(_DASH_TABLE_PREFIX + _v)))",
            "              for _v, _t in cols}",
            "        _d['index'] = list(_f.index)",
            "        return ColumnDataSource(_d)",
            "",
            "    def _dash_table_cols(g):",
            "        # [(var, title)] for a graph's data table (WP-31 H2t).",
            "        return [(_v, var_labels.get(_v) or _v) for _v in _dash_table_vars(g)",
            "                if _DASH_TABLE_PREFIX + _v in df.columns]",
            "",
            "    def _hover_cols_of(gname):",
            "        # The columns the tooltip reads -- the first layer's",
            "        # variables, which _dash_build_hover names, and the ones",
            "        # hover() asks for -- carried into every layer source.  The",
            "        # saved page draws every layer from one source holding every",
            "        # variable, so a layer of price on weight beside a scatter",
            "        # of mpg carried mpg there and not here, and the two modes",
            "        # gave the layer different tooltips.",
            "        for _gx in graphs:",
            "            if _gx.get('graph_options', {}).get('name', '') == gname.split('__by__')[0]:",
            "                _raw = (_gx.get('graph_options', {}).get('hover', '') or '').strip()",
            "                _p0 = (_gx.get('plots') or [{}])[0] or {}",
            "                _tip = [_p0.get(_k, '') for _k in ('xvar', 'yvar', 'yvar1', 'yvar2', 'zvar')]",
            "                # A data table's text columns ride along (WP-31 H2t).",
            "                _tbl = ([_DASH_TABLE_PREFIX + _v for _v in _dash_table_vars(_gx)]",
            "                        if str(_gx.get('graph_options', {}).get('table', '') or '').strip()",
            "                        else [])",
            "                return [_c for _c in dict.fromkeys(_tip + _raw.split() + _tbl)",
            "                        if _c and _c in df.columns]",
            "        return []",
            "",
            "    def _dash_redraw_for(g, plot, pi, gname, cv_domain=None):",
            '        """A closure that redraws one layer from a frame the callback hands it.',

            "        The frame arrives filtered and, for a by() panel, masked to",
            "        the panel's group.  The layer's own if()/in() is applied",
            "        here, so a qualified fit stays qualified after a filter",
            "        move.  Drawn on a throwaway figure with no linking, because",
            "        only the DATA the mapper produces is wanted.",
            '        """',
            "        _go = g.get('graph_options', {})",
            "        _g_if = (_go.get('if_expr') or g.get('if_expr') or '').strip()",
            "        _g_in = (_go.get('in_expr') or g.get('in_expr') or '').strip()",
            "        _p_if = (plot.get('if_expr') or '').strip()",
            "        _p_in = (plot.get('in_expr') or '').strip()",
            "        # The columns Stata filled, in a spec dash.ado wrote.",
            "        _g_qc = str(g.get('qual_col') or '')",
            "        _p_qc = str(plot.get('qual_col') or '')",
            "        _g_q = _dash_qual_mask(g, _qual_masks)",
            "        _p_q = _dash_qual_mask(plot, _qual_masks)",
            "        _sidx = _dash_plot_style_indices(",
            "            g.get('plots', []),",
            "            _dash_pcycle(g.get('graph_options', {})))[pi]",
            "        # The literal family draws from its own values, which no",
            "        # qualifier reaches, as in twoway and the live figure.",
            "        _p_lit = (str(plot.get('type', '') or '').lower()",
            "                  in _DASH_LITERAL_TYPES)",
            "        # WP-29 P0.16: the build's colour rows, so a redrawn copy",
            "        # keeps the key's bins (BR-07.4), never the moved frame's.",
            "        _cv_dom = cv_domain",
            "        # The live figure's axis kinds, by the same calls it made",
            "        # (WP-29 P0.8): a date layer on a mixed numeric axis redraws",
            "        # in Stata units, one on a date axis at its dates.",
            "        _rax = _dash_axis_vars(g.get('plots', []))",
            "        _rax2 = _dash_axis_vars(g.get('plots', []), axis_no=2)",
            "        _rkinds = (_dash_figure_date_kind(g.get('plots', []), 'xvar',",
            "                                          _rax[0], _date_vars),",
            "                   _dash_figure_date_kind(g.get('plots', []), 'yvar',",
            "                                          _rax[1], _date_vars),",
            "                   _dash_figure_date_kind(g.get('plots', []), 'xvar',",
            "                                          _rax2[0], _date_vars, 2),",
            "                   _dash_figure_date_kind(g.get('plots', []), 'yvar',",
            "                                          _rax2[1], _date_vars, 2))",
            "        def _qual(frame):",
            "            # The graph's qualifier, then the layer's own where it",
            "            # differs -- the same two steps the live figure took.",
            "            # An `in' counts the dataset's observations, never the",
            "            # rows a filter or the graph's qualifier left in frame.",
            "            _fr = _dash_layer_frame(df, frame, _g_if, _g_in,",
            "                                    'graph %r' % gname, qual=_g_q)",
            "            if not _p_lit and (",
            "                    (_p_if and _p_if != _g_if) or (_p_in and _p_in != _g_in)",
            "                    or (_p_qc and _p_qc != _g_qc)):",
            "                _fr = _dash_layer_frame(df, _fr, _p_if, _p_in,",
            "                                        'graph %r plot %d' % (gname, pi + 1),",
            "                                        qual=_p_q)",
            "            return _fr",
            "        # WP-41 BY-28: a by() contour panel, cut after a move at the",
            "        # first panel's kept range (_dash_by_first_zranges); the cuts",
            "        # then follow the kept rows, so Stata's build cuts are dropped.",
            "        def _redraw(frame, zrange=None):",
            "            _fr = _qual(frame)",
            "            _plot_d = plot",
            "            _po = plot.get('options') or {}",
            "            if isinstance(_po, dict) and (zrange is not None or any(",
            "                    _k in _po for _k in ('_dash_by_zrange', '_dash_by_zcuts'))):",
            "                _o = {_k: _v for _k, _v in _po.items()",
            "                      if _k not in ('_dash_by_zrange', '_dash_by_zcuts')}",
            "                if isinstance(zrange, (list, tuple)) and len(zrange) == 2:",
            "                    _o['_dash_by_zrange'] = list(zrange)",
            "                _plot_d = dict(plot, options=_o)",
            "            _tfig = bokeh_figure()",
            "            _dash_mark_date_axes(_tfig, *_rkinds)",
            "            _n_obs0 = getattr(_dash_cur_mapper(), 'n_obs', None)",
            "            _dash_cur_mapper()._set_graph_n_obs(g)",
            "            _ly, _srcs = _dash_draw_layer(_tfig, _fr, _plot_d, pi, gname,",
            "                                          set(), None, None, sidx=_sidx,",
            "                                          cv_domain=_cv_dom)",
            "            _dash_cur_mapper().n_obs = _n_obs0",
            "            _out = [_s for _s in _srcs if _s is not _ly]",
            "            # WP-31 D5: the weighted sizes at the graph's scale().",
            "            _dash_scale_columns(_out, _dash_scale_factor(_go))",
            "            # WP-31 B4d: a contour's redrawn levels and its key's",
            "            # ticks ride on the first source, for the live key.",
            "            for _rr in _tfig.renderers:",
            "                if _out and hasattr(_rr, '_dash_contour_sources'):",
            "                    _kb = getattr(_rr, '_dash_contour_bar', None)",
            "                    _clv = getattr(_rr, '_dash_clevels', None)",
            "                    if _clv:",
            "                        _out[0]._dash_clevels_state = _clv.get('state')",
            "                    _out[0]._dash_ckey = (",
            "                        (list(_rr.levels),)",
            "                        + tuple(_dash_contour_key_state(_kb))",
            "                        + (_dash_contour_band_colours(",
            "                            _rr, len(list(_rr.levels)) - 1),))",
            "            # WP-32: a fit drawn from Stata's points over fewer rows",
            "            # than Stata's sample is stale; the page says so.",
            "            if _out:",
            "                _out[0]._dash_points_stale = any(",
            "                    getattr(_rr, '_dash_points_stale', False)",
            "                    for _rr in _tfig.renderers)",
            "                # WP-32: what the layer evaluates, for the live hull.",
            "                _evs = [getattr(_rr, '_dash_eval_extent', None)",
            "                        for _rr in _tfig.renderers]",
            "                _evs = [_e for _e in _evs if isinstance(_e, dict)]",
            "                _out[0]._dash_eval_v = (list(_evs[0]['source'].data.get('v', []))",
            "                                        if _evs else [])",
            "            return _out",
            "        def _redraw_one(frame, zrange=None):",
            "            return _dash_under_graph_scheme(g, _redraw, frame, zrange)",
            "        def _zrange_of(frame):",
            "            # The layer's qualified rows, as the redraw reads them; a",
            "            # qualifier's notes are the redraw's own.",
            "            with warnings.catch_warnings():",
            "                warnings.simplefilter('ignore')",
            "                return _dash_contour_zrange_of(_qual(frame), plot, _date_vars)",
            "        _redraw_one.zrange = _zrange_of",
            "        return _redraw_one",
            "",
            "    def _dash_figure_for(g, gname, g_df, _fac_label=None,",
            "                         _rescale=frozenset()):",
            '        """Build one figure: a graph, or one by() panel of it.',

            "        This is the body of what used to be the per-graph loop.",
            "        The by() panels used to be drawn by two REDUCED copies",
            "        of it -- eighteen plot types, hardcoded marker sizes,",
            "        no hover, Bokeh's default legend -- and the other twenty",
            "        types fell off the end of them and drew nothing.  One",
            "        body, called once per panel, is the only way the panels",
            "        can be the graph.",
            '        """',
            "        # D80 batch 7: twoway prints each note once a by() panel.",
            "        _dash_note_place(panel=(gname.split('__by__', 1)[1]",
            "                                if '__by__' in gname else None))",
            "        # D80 batch 8: the notes dash.ado printed for the first",
            "        # panel, again before a later panel's own, as saved.",
            "        if '__by__' in gname:",
            "            _dash_by_notes(g, gname.rsplit('__by__', 1)[1])",
            "        go = g.get('graph_options', {})",
            "        # WP-44 AX-14/AX-8: the axis options' style names.",
            "        go = _dash_axis_styles_expand(go, _dash_cur_scheme())",
            "        # zlabel()/ztitle()/zscale() (GAPS2 X2): read once per",
            "        # figure so _apply_colorvar draws them on this graph's",
            "        # colour key; reset after the layer loop below.",
            "        _dash_cur_mapper().z_options = {k: go.get(k, '')",
            "                                  for k in ('zlabel', 'ztitle', 'zscale',",
            "                                            'clegend', 'plegend', 'ztick',",
            "                                            'zmlabel', 'zmtick')}",
            "        _dash_cur_mapper().z_context = (_reported_subopts, gname)",
            "        _dash_cur_mapper()._set_graph_n_obs(g)",
            "        _src_list = graph_sources.get(gname)",
            "        src = (_src_list[-1] if isinstance(_src_list, list) and _src_list else _shared_of.get(gname))",
            "        # ---- Per-graph if_expr / in_expr filtering ----",
            "        # Read from graph_options first; fall back to top-level graph key",
            "        # so that qualifiers set by dash.ado at the graph level are honoured.",
            "        _g_if = (go.get('if_expr') or g.get('if_expr') or '').strip()",
            "        _g_in = (go.get('in_expr') or g.get('in_expr') or '').strip()",
            "        # g_df arrives QUALIFIED from the caller: the graph's own",
            "        # rows, or one by() panel's share of them.  It is not",
            "        # re-qualified here -- `in 3/5' is not idempotent.",
            "        # The graph's own rows, before any per-LAYER qualifier",
            "        # narrows them further.  Each layer starts from here.",
            "        _g_df_graph = g_df",
            "",
            "        plots = g.get('plots', [])",
            "        _pstyle_idx = _dash_plot_style_indices(plots, _dash_pcycle(go))",
            "        xv = plots[0].get('xvar', '') if plots else ''",
            "        yv = plots[0].get('yvar', '') if plots else ''",
            "        # The axes' variables: a univariate first layer's is on x",
            "        # (WP-29 P0.8), as the saved renderer reads them.",
            "        _xa, _ya = _dash_axis_vars(plots)",
            "        _xa2, _ya2 = _dash_axis_vars(plots, axis_no=2)",
            "        # Canvas text, through the helper the saved renderer runs:",
            "        # this used to html.escape the user's title and to title a",
            "        # histogram's y axis with the variable, where the saved",
            "        # figure titled it nothing and Stata writes 'Density'.",
            "        # WP-47 DG-7: the layers the build's rows leave empty, marked",
            "        # for their titles and keys, as the saved renderer marks them.",
            "        _dash_mark_empty_layers(plots, df, _qual_masks, g)",
            "        x_label, y_label = _dash_axis_labels(plots, go, var_labels,",
            "                                             _reported_subopts, gname)",
            "",
            "        # The rows this figure draws, not the dataset's (WP-36 DG-14).",
            "        n_rows = len(g_df)",
            "        backend = 'webgl' if n_rows > _WEBGL_THRESHOLD else 'canvas'",
            "        _fig_kw = dict(",
            "            title=_parse_textbox_opt(go.get('title', '') or '')[0],",
            "            x_axis_label=x_label,",
            "            y_axis_label=y_label,",
            "            tools=_DASH_FIGURE_TOOLS,",
            "            sizing_mode='stretch_width',",
            "            output_backend=backend,",
            "            # WP-45 GW-6: no border of Bokeh's own (min_border 0).",
            "            min_border=0,",
            "        )",
            "        # xsize()/ysize(): the helper the saved renderer runs, which",
            "        # names a bad aspectratio() too.  With neither given, the",
            "        # scheme's own graphsize ratio, as the saved figure",
            "        # (_resolve_aspect_ratio), with no height band (WP-45 VF-4).",
            "        # The graph's own scheme's size, as the saved renderer reads",
            "        # self.scheme inside _make_figure (14nov2026): the page's was",
            "        # every figure's, so scheme(stcolor) under an s2color session",
            "        # drew at 5.5 x 4.",
            "        _gsx = getattr(_dash_cur_scheme(), 'graphsize_x', None)",
            "        _gsy = getattr(_dash_cur_scheme(), 'graphsize_y', None)",
            "        _ar = _dash_figure_aspect(go, _gsx, _gsy)",
            "        if _ar is None and _gsx and _gsy:",
            "            _ar = float(_gsx) / float(_gsy)",
            "        if _ar is not None:",
            "            _fig_kw['aspect_ratio'] = _ar",
            "        _xsc = _dash_scale_spec(go.get('xscale', ''), 'xscale', _reported_subopts, gname)",
            "        _ysc = _dash_scale_spec(go.get('yscale', ''), 'yscale', _reported_subopts, gname)",
            "        # A date axis, by the saved renderer's rule and in its words:",
            "        # every layer's x (or y) a date variable of one kind.  The",
            "        # served figure used to draw every date on a numeric axis.",
            "        _x_date = _dash_figure_date_kind(plots, 'xvar', _xa, _date_vars)",
            "        _y_date = _dash_figure_date_kind(plots, 'yvar', _ya, _date_vars)",
            "        _x2_date = _dash_figure_date_kind(plots, 'xvar', _xa2, _date_vars, 2)",
            "        _y2_date = _dash_figure_date_kind(plots, 'yvar', _ya2, _date_vars, 2)",
            "        _xs_log, _ys_log = _xsc['log'], _ysc['log']",
            "        # WP-44 AX-18: a log date axis is a numeric log axis.",
            "        _x_date = _dash_log_date(_x_date, _xs_log)[0]",
            "        _y_date = _dash_log_date(_y_date, _ys_log)[0]",
            "        if _x_date: _fig_kw['x_axis_type'] = 'datetime'",
            "        elif _xs_log: _fig_kw['x_axis_type'] = 'log'",
            "        if _y_date: _fig_kw['y_axis_type'] = 'datetime'",
            "        elif _ys_log: _fig_kw['y_axis_type'] = 'log'",
            "        fig = bokeh_figure(**_fig_kw)",
            "        # WP-31 K6: the figure's host is an image named from its graph.",
            "        _dash_name_figure(fig, go, plots)",
            "        # WP-34 AX-3: the page's Stata table, stamped before the layers so the colour keys read it (A-16).",
            "        fig._dash_stata_ticks = getattr(_dash_cur_mapper(), '_dash_stata_ticks', None)",
            "        # WP-30 P1.3a: twoway's margin and the scheme's tick counts.",
            "        # S3 batch 10: the legend's keys' texts from the page's variable labels.",
            "        _mlevel = _dash_cur_mapper().default_level",
            "        fig._dash_margin = _dash_plot_margin(_dash_cur_scheme(), go, plots=plots,",
            "                                             var_labels=var_labels, level=_mlevel)",
            "        fig._dash_margin_args = (_dash_cur_scheme(), go, plots, var_labels, _mlevel)",
            "        fig._dash_numticks = _dash_by_numticks(_dash_cur_scheme(), go)",
            "        fig._dash_by_graph = bool(str((go or {}).get('by', '') or '').strip())",
            "        _dash_mark_date_axes(fig, _x_date, _y_date, _x2_date, _y2_date)",
            "        for _axis, _kind, _avar in ((fig.xaxis, _x_date, _xa),",
            "                                    (fig.yaxis, _y_date, _ya)):",
            "            if _kind:",
            "                _axis.formatter = _dash_date_axis_formatter(",
            "                    _dash_date_fmt(_FORMATS.get(_avar), _kind), '',",
            "                    _fmt_cache)",
            "        # Scheme first, so an explicit graph option still wins --",
            "        # through the SchemeParser method the saved figure uses,",
            "        # not a hand-copied rendering of it.",
            "        _dash_cur_scheme().apply_to_figure(fig)",
            "        # yaxis(2)/xaxis(2): the second axis, from the rows this",
            "        # figure draws.  There used to be none when served.",
            "        _dash_add_secondary_axes(fig, plots, go, g_df,",
            "                                 _reported_subopts, gname,",
            "                                 var_labels, _dash_cur_scheme(),",
            "                                 date_axes={_nm: (_v, _dash_date_fmt(",
            "                                     _FORMATS.get(_v), _k))",
            "                                     for _nm, _v, _k in (",
            "                                         ('y2', _ya2, _y2_date),",
            "                                         ('x2', _xa2, _x2_date)) if _k}",
            "                                 # WP-31 C10e: axes 3-9 of dates too.",
            "                                 | _dash_extra_date_axes(plots, _date_vars,",
            "                                                         _FORMATS, 3),",
            "                                 fmt_cache=_fmt_cache)",
            "        # title(), xtitle()/ytitle() sub-options, after the scheme so",
            "        # the user's size() and color() win; the rest named.",
            "        _dash_figure_title(fig, go, _reported_subopts, gname)",
            "        _dash_style_axis_titles(fig, go, _reported_subopts, gname)",
            "        # Initialised with the figure, not with the plot loop: a",
            "        # faceted graph never enters that loop and would reach the",
            "        # legend block with the name unbound.",
            "        _leg_bounds = []",
            "        # range() and reverse are applied by _dash_apply_scale_ranges,",
            "        # after the region colours below, as the saved figure does.",
            "        # plotregion(), graphregion(), bgcolor(), plotbgcolor(): the",
            "        # saved figure's one reader (WP-30 P1.20a).",
            "        _dash_apply_regions(fig, go, _dash_cur_scheme(), _reported_subopts, gname)",
            "        _dash_apply_scale_ranges(fig, _xsc, _ysc, g_df, xv, yv,",
            "                                 rescale=_rescale)",
            "        # note(), caption(), subtitle(): the helper the saved renderer",
            "        # runs, at the scheme's text-box sizes and colours.",
            "        _dash_text_annotations(fig, go, _reported_subopts, gname, _dash_cur_scheme())",
            "        # t1title() .. r2title(): the helper the saved renderer runs.",
            "        _dash_edge_titles(fig, go, _reported_subopts, gname, _dash_cur_scheme())",
            "        # xline()/yline(): the helper the saved renderer runs.",
            "        _dash_reference_lines(fig, go, _reported_subopts, gname, _dash_cur_scheme())",
            "        # text() and ttext(): the helper the saved renderer runs, last",
            "        # of the three in both modes (WP-30 P1.10).",
            "        _dash_added_text(fig, go, _dash_cur_scheme(), _reported_subopts, gname,",
            "                         _at_budget, _dash_lim)",
            "        # xlabel()/ylabel()/xtick()/ytick(): Stata's full grammar,",
            "        # through the helper the saved renderer runs.  A 14-line",
            "        # parser here read a bare numlist and angle() and nothing",
            "        # else, so xlabel(2000(1000)4000) was ignored when served.",
            "        _dash_apply_axis_options(fig, go, _xa, _ya, g_df, _num_formats,",
            "                                 _reported_subopts, gname,",
            "                                 grid_color=_dash_cur_scheme().grid_color,",
            "                                 value_labels=val_labels,",
            "                                 value_label_names=val_label_names,",
            "                                 plots=plots, date_vars=_date_vars,",
            "                                 fmt_cache=_fmt_cache, formats=_FORMATS)",
            "",
            '        # Legend boundaries.  NOT ONE of the 44 glyph calls in this loop',
            '        # passed legend_label, so a served figure had no legend at all --',
            '        # measured on a scatter with an lfit over it: standalone drew one',
            '        # legend with two items, the served document drew none, and there',
            '        # was no way to tell the fit from the points.  Recording where each',
            "        # layer's renderers begin lets the legend be built once, below,",
            '        # instead of threading a label through every call.',
            "        # The sources whose rows are data rows -- the graph's own and",
            "        # each layer's -- for the primary-renderers limit (WP-28 B2).",
            "        _prim_srcs = [src]",
            "        if not plots:",
            "            # Bare dash, as bare twoway: no plot.  An annotation",
            "            # drawing nothing keeps Bokeh's MISSING_RENDERERS",
            "            # warning out of the output, as the saved renderer does.",
            "            from bokeh.models import BoxAnnotation",
            "            fig.add_layout(BoxAnnotation(visible=False,",
            "                                         name='dash_empty_graph'))",
            "            # ... and no axis, as twoway draws none (WP-35 plot:PT-4).",
            '            _dash_hide_empty_axes(fig)',
            "        # D80 batch 7: a twoway plot's notes are its own (seg_y:",
            "        # the later y of a plot of several), as saved.",
            "        _note_seg = 0",
            '        for pi, plot in enumerate(plots):',
            "            _note_seg += 0 if plot.get('seg_y') else 1",
            "            # D80 batch 8: the colour options dash.ado folded;",
            "            # D80 batch 14: the y, for a stylelist's notes.",
            "            _dash_note_place(plot=_note_seg, folds=_dash_note_folds(",
            "                plot.get('options') or {}), y=plot.get('seg_y') or 1)",
            "            # Lower-cased, exactly as _dash_draw_layer and the saved",
            "            # renderer read it.  `hist' was re-spelled `histogram'",
            "            # here and there until WP-26 (TR-26.5): dash.ado writes",
            "            # the full name, the shared tables no longer carry an",
            "            # alias, and an alias is a type neither mode draws.",
            "            ptype = str(plot.get('type', '') or '').lower()",
            "            yvar = plot.get('yvar', '') or plot.get('var', '')",
            "            xvar = plot.get('xvar', '')",
            "            y1var = plot.get('yvar1', '')",
            "            y2var = plot.get('yvar2', '')",
            "            opts = plot.get('options', {})",
            '',
            '            # The PLOT, not a label computed here.  This used to',
            "            # read the y-variable name for every layer, so a",
            '            # served lfitci was keyed "mpg" where the saved',
            '            # dashboard keys it "95%% CI" and "Fitted values".',
            '            # _dash_legend_entries applies Stata\'s own rules,',
            '            # below, once the renderers exist.',
            '            _leg_bounds.append((len(fig.renderers), plot))',
            '            _r_before = len(fig.renderers)',
            '',
            '            # ---- This layer\'s own if()/in() ----',
            '            # GAPS.md D3: no per-plot qualifier was read here at',
            "            # all.  dash.ado promotes the FIRST segment's",
            '            # qualifier to the graph level and leaves every',
            '            # segment carrying its own, because the saved',
            '            # renderer applies them per layer -- so a second',
            "            # segment's `if' was simply discarded when served,",
            '            # and the layer drew every observation.',
            '            #',
            '            # Applied only when it DIFFERS from the graph-level',
            "            # one, which _g_df_graph already carries; that is the",
            '            # same test the saved renderer makes.  A linked',
            '            # graph keeps drawing from the shared source:',
            '            # _dash_layer_source turns a shorter frame into a',
            '            # CDSView over it rather than a source of its own.',
            "            _p_if = (plot.get('if_expr') or '').strip()",
            "            _p_in = (plot.get('in_expr') or '').strip()",
            '            # The layer\'s `in\' counts the dataset\'s observations,',
            "            # as twoway counts them and the saved renderer masks",
            "            # them by row identity: `(scatter y x in 1/30) (line",
            "            # y x) in 11/50' draws observations 11-30, not the",
            "            # first thirty of the graph's rows.  The literal",
            "            # family -- scatteri, pci, pcarrowi, function -- draws",
            "            # from its own values, which twoway's if and in do not",
            "            # reach (measured 24sep2026), and the saved renderer",
            "            # skips its qualifier: with no data this said the",
            "            # layer's `if' was skipped.",
            "            # A spec dash.ado wrote names the column Stata filled.",
            "            _p_qc = str(plot.get('qual_col') or '')",
            "            _g_qc = str(g.get('qual_col') or '')",
            '            if ptype not in _DASH_LITERAL_TYPES and (',
            '                    (_p_if and _p_if != _g_if) or (_p_in and _p_in != _g_in)',
            '                    or (_p_qc and _p_qc != _g_qc)):',
            '                g_df = _dash_layer_frame(',
            "                    df, _g_df_graph, _p_if, _p_in,",
            "                    'graph %r plot %d' % (gname, pi + 1),",
            "                    qual=_dash_qual_mask(plot, _qual_masks))",
            '            else:',
            '                g_df = _g_df_graph',
            '',
            "            # ---- One dispatch, by plot-type family ----",
            "            # WP-09 routed all 38 types through GlyphMapper but left one",
            "            # branch per type standing, each the same eleven lines with",
            "            # a different name in them.  WP-11 folds them into",
            "            # _dash_draw_layer, which the by() panels and the filter",
            "            # callback call as well, so there is exactly one place that",
            "            # decides how a layer is drawn.",
            "            _drawn = _dash_draw_layer(fig, g_df, plot, pi, gname,",
            "                                      linked_names, _shared_of.get(gname), src,",
            "                                      sidx=_pstyle_idx[pi])",
            "            _ly_src = _drawn[0]",
            "            if _ly_src is not None:",
            "                _prim_srcs.append(_ly_src)",
            "            _r_srcs = _drawn[1]",
            "            if _ly_src is not None and _r_srcs and _ly_src not in _r_srcs:",
            "                # The mapper drew from a source it built.  The layer",
            "                # source is registered as well: graph_sources feeds the",
            "                # brush-to-KPI wiring, which wants a source whose rows",
            "                # ARE data rows (one carrying 'index').",
            "                graph_sources[gname].append(_ly_src)",
            "            for _rs in _r_srcs:",
            "                graph_sources[gname].append(_rs)",
            "            # WP-44 AX-19: the layer's rows-hull source, rewritten by a",
            "            # move as a layer source is (_dash_refresh_unlinked).",
            "            for _rr in fig.renderers:",
            "                _rhs = (getattr(_rr, '_dash_rows_hull', None) or {}).get('source')",
            "                if _rhs is not None and all(_rhs is not _x for _x in graph_sources[gname]):",
            "                    graph_sources[gname].append(_rhs)",
            "            if _r_srcs and any(_rs is not _ly_src for _rs in _r_srcs):",
            "                # A source the mapper BUILT -- a fitted line, a histogram,",
            "                # a line in its join order -- cannot be refreshed by swapping",
            "                # its columns for the filtered rows: the columns are not",
            "                # dataset columns, or are not in dataset order.  Measured",
            "                # after one filter move: a served lfit was ten points of",
            "                # the OLD line, and a served line was drawn in dataset",
            "                # order, crossing itself.  Such a layer is REDRAWN: the",
            "                # same mapper, the filtered frame, a throwaway figure,",
            "                # and the fresh data copied onto the live sources.",
            "                agg_sources[(gname, pi)] = {",
            "                    'type': ptype,",
            "                    'sources': [_rs for _rs in _r_srcs if _rs is not _ly_src],",
            "                    'redraw': _dash_redraw_for(",
            "                        g, plot, pi, gname,",
            "                        cv_domain=_dash_colorvar_domain(",
            "                            g_df, plot.get('options', {}))),",
            "                    # WP-41 BY-28: the by() contour layer's panels.",
            "                    'zshare': (plot.get('options') or {}).get('_dash_by_zshare'),",
            "                    'zpanel': (plot.get('options') or {}).get('_dash_by_zpanel', 0),",
            "                }",
            "                for _rs in agg_sources[(gname, pi)]['sources']:",
            "                    _redrawn_ids.add(id(_rs))",
            "                # WP-32: a fit drawn from Stata's own points is never",
            "                # refitted; its renderers carry the page's stale cue.",
            "                _pf = [_rr for _rr in fig.renderers[_r_before:]",
            "                       if getattr(_rr, '_dash_points_frozen', False)]",
            "                if _pf:",
            "                    agg_sources[(gname, pi)].update(frozen=_pf, fig=fig)",
            "                # WP-32: the layer's evaluation extent, rewritten by",
            "                # each redraw before the axes are finished again.",
            "                _evl = [getattr(_rr, '_dash_eval_extent', None)",
            "                        for _rr in fig.renderers[_r_before:]]",
            "                _evl = [_e for _e in _evl if isinstance(_e, dict)]",
            "                if _evl:",
            "                    agg_sources[(gname, pi)]['evalext'] = _evl[0]['source']",
            "                # WP-31 B4d: the contour's colour key, moved with it",
            "                # (WP-42 CV-3: its key cell's record).",
            "                for _rr in fig.renderers[_r_before:]:",
            "                    # WP-42 LT-22: contourline's level legend.",
            "                    if getattr(_rr, '_dash_clevels', None):",
            "                        agg_sources[(gname, pi)]['clevels'] = _rr._dash_clevels",
            "                    _kr = getattr(_rr, '_dash_contour_bar', None)",
            "                    if isinstance(_kr, dict):",
            "                        agg_sources[(gname, pi)]['ckey'] = _kr",
            "                for _side in ('right', 'left', 'above', 'below', 'center'):",
            "                    for _km in getattr(fig, _side, None) or []:",
            "                        if (type(_km).__name__ == 'ContourColorBar'",
            "                                and any(_km.fill_renderer.data_source is _rs",
            "                                        for _rs in _r_srcs)):",
            "                            agg_sources[(gname, pi)]['ckey'] = _km",
            # Marker labels are the MAPPER's business, in both modes.
            # This is where a second implementation of mlabel() used to
            # live: a hand-written block that ran after the dispatch and
            # added its own LabelSet.  Once every type went through
            # GlyphMapper it became a DUPLICATE -- `dash line mpg weight,
            # mlabel(foreign)' served two LabelSets at the same
            # coordinates, and lpolyci, fpfitci and mband were labelled
            # when the saved dashboard labels neither -- so it is gone,
            # not merely narrowed.  _dash_layer_source already carries the
            # label column into the layer source for the mapper to use.

            # A layer that drew nothing used to say nothing when served,
            # which is why every divergence GAPS.md D2 lists was silent:
            # `pci' produced a titled, axed, empty plot region and rc 0.
            # The saved dashboard has warned since WP-02; this is the same
            # helper, so the two modes decide and word it identically.
            "            # Each layer's role in the axis hull (WP-30 P1.3a).",
            "            _dash_tag_hull_roles(list(fig.renderers[_r_before:]), ptype, opts)",
            "            # M6 (WP-30 P1.26b): the figure's rows, and the rows the",
            "            # layer's own if/in keeps of them; none kept is silent.",
            "            # A by() panel's note names the graph, as the saved one.",
            "            # D80 batch 1: twoway's notes for a style value it cannot",
            "            # read, on every type (GlyphMapper._value_notes).",
            "            _dash_cur_mapper()._value_notes(opts)",
            "            _dash_note_empty_layer(gname.split('__by__')[0], pi + 1,",
            "                                   ptype, len(_g_df_graph),",
            "                                   list(fig.renderers[_r_before:]),",
            "                                   layer_rows=len(g_df),",
            "                                   all_missing=_dash_layer_all_missing(plot, g_df))",
            "",
            "        _dash_note_place(plot=None, y=None)",
            "        # z options apply to this graph's colour key only",
            "        # (GAPS2 X2); reset before the next figure builds.",
            "        _dash_cur_mapper().z_options = {}",
            "        _dash_cur_mapper().z_context = (None, '')",
            "        _dash_cur_mapper().n_obs = None",
            "",

            "        # The second axes, fitted to what their layers drew and",
            "        # labelled through ylabel()'s grammar: the saved renderer's",
            "        # helper, copied in above.",
            "        _dash_finish_secondary_axes(fig, go, _reported_subopts, gname,",
            "                                    grid_color=_dash_cur_scheme().grid_color,",
            "                                    plots=plots,",
            "                                    value_labels=val_labels,",
            "                                    value_label_names=val_label_names,",
            "                                    numeric_formats=_num_formats, date_vars=_date_vars,",
            "                                    fmt_cache=_fmt_cache, formats=_FORMATS)",
            "        # A date axis reaching past Stata's dates: natscale ticks over",
            "        # its Stata numbers (WP-30 P1.23a).",
            "        _dash_finish_off_date_axes(fig)",
            "        # The autoranges over the graph's own source only, as the",
            "        # saved figure's are (WP-28 B2).",
            "        _dash_limit_ranges_to_primary(fig, _prim_srcs)",
            "        # Beside a second axis, the figure's own axes range over the",
            "        # layers drawn on them only, as the saved figure's do.",
            "        _dash_keep_primary_ranges(fig)",
            "        # #N ticks where twoway puts them, as the saved figure's are:",
            "        # Stata's own for a range the export summarized (WP-31 D15).",
            "        _dash_finish_count_ticks(fig)",
            "",
            '        # ---- Build the legend ----',
            '        #',
            '        # NOT ONE of the 44 glyph calls in the plot loop passed',
            '        # legend_label, so a served figure had no legend at all -- measured',
            '        # on a scatter with an lfit over it, standalone drew one legend with',
            '        # two items and the served document drew none.  Recording where each',
            "        # layer's renderers begin lets the legend be built once, here,",
            '        # instead of threading a label through every call.',
            "        # A legend is drawn only where the MAPPER made one, which",
            "        # is the rule the saved renderer follows: it rebuilds the",
            "        # keys of a legend Bokeh has already created from the",
            "        # glyphs' legend_label, and returns without building one",
            "        # when there is none.  lowess, scatteri and pci pass no",
            "        # label, and a served figure used to carry a Legend model",
            "        # for them where the saved one carries nothing.",
            "        _plot_rends = []",
            "        for _bi, (_start, _lplot) in enumerate(_leg_bounds):",
            "            _end = (_leg_bounds[_bi + 1][0]",
            "                    if _bi + 1 < len(_leg_bounds) else len(fig.renderers))",
            "            _plot_rends.append((_lplot, [",
            "                fig.renderers[_ri] for _ri in range(_start, _end)",
            "                if 0 <= _ri < len(fig.renderers)]))",
            "        # Keys, Stata's drawing rule and every legend() sub-option,",
            "        # through the helper the saved renderer runs.  This file's",
            "        # own block knew off, four keywords, label() and cols()/rows();",
            "        # position(), ring(0), size(), order() and legend(on) were",
            "        # ignored, the keys were HTML-escaped, and every legend was",
            "        # clickable where the saved one is not.",
            "        _dash_apply_legend(fig, _plot_rends, go.get('legend', ''),",
            "                           var_labels, _dash_cur_mapper().default_level,",
            "                           _dash_scheme_chrome(_dash_cur_scheme()),",
            "                           _reported_subopts, gname,",
            "                           pcycle=_dash_pcycle(go))",
            "",
            '        # ---- The figure\'s one HoverTool ----',
            '        # GAPS.md D2: HoverTool was imported into this file and',
            '        # never instantiated, so the only tooltips a served',
            "        # figure had were the ones map_scatter and map_line add",
            '        # for themselves -- bar, histogram, area, every range',
            '        # type and every fit had none, and hover() was ignored.',
            '        # _dash_build_hover is the saved renderer\'s own builder,',
            '        # copied in above, so the two cannot word a tooltip',
            '        # differently.',
            "        _hv = (go.get('hover', '') or '').strip()",
            "        _p0 = plots[0] if plots else {}",
            '        _dash_build_hover(',
            "            fig, _p0.get('xvar', ''),",
            "            _p0.get('yvar', '') or _p0.get('yvar1', ''),",
            "            _p0.get('yvar2', ''),",
            '            _hv.split() if _hv else [],',
            '            var_labels=var_labels,',
            '            date_vars=_date_vars,',
            '            numeric_formats=_num_formats,',
            "            univar=_p0.get('var', ''),",
            "            # Each layer's tooltip names its own variables, as",
            "            # the saved renderer's does.",
            "            layers=_plot_rends,",
            '            value_labels=val_labels,',
            '            value_label_names=val_label_names,',
            '            formats=_FORMATS,',
            '            storage_types=_storage_types,',
            '            fmt_cache=_fmt_cache,',
            '        )',
            "        # G16 (WP-28 S14): this graph's own hover() variables",
            "        # that carry value labels, added to the document-wide map",
            "        # the redraw hook reads.",
            "        for _hlv in (_hv.split() if _hv else []):",
            "            _hlvl = _dash_value_labels_for(_hlv, val_labels, val_label_names)",
            "            if _hlvl:",
            "                _hover_label_vars[_hlv] = _hlvl",
            "        # A layer hover() cannot reach says so, in the saved",
            "        # renderer's words, once per layer across the panels.",
            "        # Named for the graph, not for the panel's key.",
            "        _dash_note_hover_unreached(",
            "            go.get('name', '') or g.get('name', '') or gname, plots,",
            "            _hv.split() if _hv else [])",
            "        # hover() names the data does not hold, once per graph, in the",
            "        # saved renderer's words (WP-29 P0.10).",
            "        _dash_note_hover_missing(",
            "            go.get('name', '') or g.get('name', '') or gname,",
            "            _hv.split() if _hv else [], list(df.columns))",
            '',
            "        if _fac_label is not None:",
            "            # The panel label: a row of its own under the graph's",
            "            # title(), merged with subtitle() (WP-30 P1.15a).",
            "            _dash_by_panel_label(fig, _fac_label, go, _dash_cur_scheme(),",
            "                                 _reported_subopts,",
            "                                 go.get('name', '') or gname)",
            "        # gname is the panel's own key for a by() panel (below,",
            "        # linked_names gains that key when the graph is linked), so",
            "        # this gate covers a plain linked graph and every panel of a",
            "        # linked faceted one alike, as the saved renderer's two call",
            "        # sites do (WP-28 E14).",
            "        if gname in linked_names:",
            "            _dash_dim_nonselection(fig, _BRUSH_ALPHA)",
            "            fig._dash_link_group = _shared_of[gname]._dash_link_group",
            "        # WP-31 D5: scale(), the overhangs and the figure's box and",
            "        # plot region (WP-45 VF-4), last, as the saved renderer",
            "        # applies them.",
            "        _dash_title_standoffs(fig)",
            "        _dash_outline_border(fig)",
            "        _dash_apply_scale(fig, _dash_scale_factor(go))",
            "        fig._dash_gsize = (_gsx or 5.5, _gsy or 4.0)",
            "        fig._dash_gmargin = _dash_graph_margin_pct(go, _dash_cur_scheme())",
            "        _dash_overhangs(fig, go)",
            "        _dash_dashes_on_canvas(fig)",
            "        if _fac_label is None:",
            "            _dash_apply_figure_size(fig, go, _gsx, _gsy)",
            "            # WP-43: a legend wider than twoway's limit kept",
            "            # inside the graph, as the saved renderer does.",
            "            _dash_legend_fit(fig, go)",
            "            # WP-31 H2t: the graph's data table, under its figure.",
            "            _tspec = _dash_table_spec(go, _dash_lim)",
            "            if _tspec and gname in linked_names:",
            "                # A linked graph draws the link group's source through",
            "                # views: the table lists a copy of the graph's own rows,",
            "                # refreshed by a move as a graph's source is.",
            "                _tsrc = _dash_table_copy(gname, g_df, _dash_table_cols(g))",
            "                graph_sources.setdefault(gname, []).append(_tsrc)",
            "                _dash_data_table(fig, _dash_table_cols(g), _tspec, source=_tsrc)",
            "            elif _tspec:",
            "                _dash_data_table(fig, _dash_table_cols(g), _tspec)",
            "        return fig",

            "    # ---- Build figures: one call per graph, or per by() panel ----",
            "    _facet_map = {}         # gname -> [(panel_key, label)]",
            "    _facet_group_vals = {}  # panel_key -> (by_vars, group_key)",
            "    # A Total panel's own graph qualifier, by its key.",
            "    _total_quals = {}",
            "    # The rows each graph or panel shows, by its key: what a",
            "    # selection cleared on one of its sources counts (_brush_rows).",
            "    _owner_rows = {}",
            "    # G16 (WP-28 S14): every hover() variable, across every graph,",
            "    # that carries value labels -- _on_filter_change's redraw hook",
            "    # re-adds each one's derived column, since a redrawn source is",
            "    # rebuilt from the frame, which has none.",
            "    _hover_label_vars = {}",
            "    for g in graphs:",
            "        # WP-33 33-07: the graph's own frame view (A-23).",
            "        _fsv = _dash_frame_in(g.get('graph_options', {}).get('name', ''))",
            "        try:",
            "            go = g.get('graph_options', {})",
            "            gname = go.get('name', '')",
            "            _g_if = (go.get('if_expr') or g.get('if_expr') or '').strip()",
            "            _g_in = (go.get('in_expr') or g.get('in_expr') or '').strip()",
            "            g_df = _dash_qualified_frame(df, _g_if, _g_in, 'graph %r' % gname,",
            "                                         qual=_dash_qual_mask(g, _qual_masks))",
            "            _owner_rows[gname] = g_df.index",
            "            # One parser for both render modes.  It rejects an",
            "            # injection pattern by returning no variables.  The",
            "            # sub-options dash does not implement were named when",
            "            # this app was built, where the user reads it; a",
            "            # session does not repeat it.",
            "            _bv, _bcols, _btotal, _bmissing, _ = _dash_parse_by(",
            "                (go.get('by') or '').strip(), warn=False)",
            "            # The letters the panels draw on their own scales (P0.2).",
            "            _brs = _dash_by_rescale((go.get('by') or '').strip())",
            "            by_vars = [v for v in _bv.split() if v in df.columns]",
            "            if not by_vars:",
            "                figures[gname] = _dash_under_graph_scheme(g, _dash_figure_for, g, gname, g_df)",
            "                continue",
            "            _btotal = _btotal or go.get('by_total', '0') == '1'",
            "            _bmissing = _bmissing or go.get('by_missing', '0') == '1'",
            "            # The QUALIFIED frame is what is grouped -- the saved",
            "            # renderer grouped the whole dataset until WP-11, and",
            "            # `if price > 4500, by(foreign)' faceted every row.",
            "            work_df = g_df if _bmissing else _dash_by_nonmissing(g_df, by_vars)",
            "            # by(, total)'s Total panel evaluates its qualifiers in the",
            "            # data's order, the groups sorted on the by() variables, as",
            "            # twoway does and as saved (_dash_total_spec; QS-16..).",
            "            _g_tot = _dash_total_spec(g) if _btotal else g",
            "            _t_df = work_df",
            "            if _g_tot is not g:",
            "                _t_df = _dash_qualified_frame(",
            "                    df, _g_if, _g_in, 'graph %r' % gname,",
            "                    qual=_dash_qual_mask(_g_tot, _qual_masks))",
            "                if not _bmissing:",
            "                    _t_df = _dash_by_nonmissing(_t_df, by_vars)",
            "            if work_df.empty and (_g_tot is g or _t_df.empty):",
            "                # Every by() value is missing: one empty panel, as saved.",
            "                _owner_rows[gname] = work_df.index",
            "                figures[gname] = _dash_under_graph_scheme(g, _dash_figure_for, g, gname, work_df,",
            "                                                  _rescale=_brs)",
            "                continue",
            "            if gname not in linked_names:",
            "                graph_sources.pop(gname, None)",
            "            _gvars = []",
            "            for _pp in g.get('plots', []):",
            "                for _k in _DASH_PLOT_VAR_KEYS:",
            "                    _v = _pp.get(_k, '')",
            "                    if _v and _v in df.columns and _v not in _gvars:",
            "                        _gvars.append(_v)",
            "            _panels = []",
            "            # The saved renderer's grouping, under the same by_groups",
            "            # limit (the build said so when it was over).",
            "            for _key, _gdf in (() if work_df.empty else _dash_by_groups(",
            "                    work_df, by_vars, _bmissing, _dash_lim['by_groups'], gname)):",
            "                # A panel twoway leaves out, as the saved renderer does.",
            "                if _dash_by_panel_dropped(_gdf, df, g.get('plots', []),",
            "                                          _qual_masks, gname):",
            "                    continue",
            "                _panels.append((_dash_facet_label(",
            "                    by_vars, _key, val_label_names, val_labels,",
            "                    date_vars=_date_vars,",
            "                    date_formatter=_dash_stata_date_text,",
            "                    formats=_FORMATS, subtitle_format=_dash_by_subtitle_format(",
            "                        go.get('by', ''))), _gdf, _key))",
            "            # The Total panel is one more panel, answered as the groups",
            "            # are, as saved (P1A-84).",
            "            _t_idx = -1",
            "            if _btotal and not _t_df.empty and not _dash_by_panel_dropped(",
            "                    _t_df, df, _g_tot.get('plots', []), _qual_masks, gname):",
            "                _panels.append(('Total', _t_df, None))",
            "                _t_idx = len(_panels) - 1",
            "            if not _panels:",
            "                # Every panel left out: one empty panel, as saved.",
            "                warnings.warn(f'dash: graph {gname!r}: nothing to graph.',",
            "                              UserWarning, stacklevel=2)",
            "                _panels.append(('', work_df.iloc[0:0], None))",
            "            # WP-41 BY-28: every panel's contour cut at the first panel's",
            "            # cuts, as saved (_dash_by_zrange_spec).",
            "            _zr_by = _dash_by_contour_zranges(_panels[0][1], df, (_g_tot if _t_idx == 0 else g).get('plots', []), _qual_masks, _date_vars)",
            "            _zk_by = _dash_by_contour_gen_cuts(g.get('plots', []))",
            "            _entries = []",
            "            for _fi, (_label, _gdf, _key) in enumerate(_panels):",
            "                _fname = f'{gname}__by__{_fi}'",
            "                if gname in linked_names:",
            "                    # A panel of a linked graph draws from the shared",
            "                    # source through a view, as the saved one does.",
            "                    linked_names.add(_fname)",
            "                    _shared_of[_fname] = _shared_of[gname]",
            "                    graph_sources[_fname] = [_shared_of[gname]]",
            "                else:",
            "                    _pgdf = _gdf[_gdf.index.isin(",
            "                        _EMBED_GROWS.get(gname, _gdf.index[0:0]))]",
            "                    _pgdata = {_v: _dash_column_values(_dash_embed_values(",
            "                                   _pgdf[_v], _EMBED['need'].get(_v)))",
            "                               for _v in _gvars}",
            "                    _pgdata['index'] = list(_pgdf.index)",
            "                    graph_sources[_fname] = [ColumnDataSource(_pgdata)]",
            "                _owner_rows[_fname] = _gdf.index",
            "                # WP-31 C12: the panel's own function points.",
            "                _g_pan = _dash_fn_panel_spec(g, _fi)",
            "                # WP-37 stat:PT-12: the panel's own fit points.",
            "                _g_pan = _dash_fit_panel_spec(_g_pan, _dash_by_key_of(_gdf, go.get('by', '')), _fi == _t_idx)",
            "                _g_pan = _dash_contour_panel_spec(_g_pan, _dash_by_key_of(_gdf, go.get('by', '')), _fi == _t_idx)",
            "                _g_pan = _dash_by_zrange_spec(_g_pan, _zr_by, _fi, gname, _zk_by)",
            "                if _fi == _t_idx and _g_tot is not g:",
            "                    # The Total panel: its own qualifier columns, drawn",
            "                    # and reapplied after a filter move (_total_quals).",
            "                    _g_pan = _dash_fn_panel_spec(_g_tot, _fi)",
            "                    _g_pan = _dash_fit_panel_spec(_g_pan, None, True)",
            "                    _g_pan = _dash_contour_panel_spec(_g_pan, None, True)",
            "                    _g_pan = _dash_by_zrange_spec(_g_pan, _zr_by, _fi, gname, _zk_by)",
            "                    _total_quals[_fname] = {",
            "                        'if_expr': _g_if, 'in_expr': _g_in,",
            "                        'qual_col': str(_g_tot.get('qual_col') or '')}",
            "                figures[_fname] = _dash_under_graph_scheme(_g_pan, _dash_figure_for,",
            "                    _g_pan, _fname, _gdf, _fac_label=_label, _rescale=_brs)",
            "                _entries.append((_fname, _label))",
            "                _facet_group_vals[_fname] = (by_vars, _key)",
            "            _facet_map[gname] = _entries",
            "            _dash_note_place(panel=None)",
            "            # D80 batch 8: by()'s own sub-options' notes, once, last.",
            "            _dash_by_notes(g, after=True)",
            "            # twoway draws a by() graph's panels on one scale per",
            "            # axis unless rescaled, as the saved figure's are.",
            "            _dash_share_by_scales([figures[_f] for _f, _ in _entries",
            "                                   if _f in figures], _brs)",
            "            # by()'s overall text, once over the panels (P1.15a).",
            "            _f0 = next((_f for _f, _ in _entries if _f in figures), None)",
            "            if _f0 is not None:",
            "                figures[_f0]._dash_by_chrome = _dash_by_chrome(",
            "                    go, by_vars, var_labels, _dash_cur_scheme(),",
            "                    _reported_subopts, gname)",
            "                # WP-31 H2t (D6): one data table under the grid, over",
            "                # every panel's rows (a Total panel's are theirs already).",
            "                _tspec = _dash_table_spec(go, _dash_lim)",
            "                if _tspec:",
            "                    _tidx = work_df.index[0:0]",
            "                    for _fi, (_label, _gdf, _key) in enumerate(_panels):",
            "                        if _fi != _t_idx:",
            "                            _tidx = _tidx.union(_gdf.index)",
            "                    _tcols = _dash_table_cols(g)",
            "                    _tsrc = _dash_table_copy(gname, work_df[work_df.index.isin(_tidx)],",
            "                                             _tcols)",
            "                    # Under the graph's name, so a move rewrites it with the",
            "                    # graph's own mask, as a graph's source (beside the link",
            "                    # group's, for a linked graph).",
            "                    graph_sources.setdefault(gname, []).append(_tsrc)",
            "                    _dash_data_table(figures[_f0], _tcols, _tspec, source=_tsrc)",
            "        finally:",
            "            _dash_frame_out(_fsv)",
            "",
            "    # Every canvas text drawn as typed (WP-30 P1.11a): last, once",
            "    # every figure, by() panel title and shared scale is built,",
            "    # as the saved renderer's _build_sources_and_figures ends.",
            "    _dash_finish_graph_text(figures)",
            "    _dash_finish_graph_text(_dash_by_chrome_figures(figures, _facet_map))",
            "    # by()'s shared axes and keys (WP-30 P1.15c), after the text",
            "    # pass, in each graph's own scheme, as saved.",
            "    for _g53 in graphs:",
            "        _go53 = _g53.get('graph_options', {})",
            "        _n53 = _go53.get('name', '')",
            "        if _n53 in _facet_map:",
            "            _f53 = [figures[_f] for _f, _ in _facet_map[_n53] if _f in figures]",
            "            _dash_under_graph_scheme(_g53, lambda _f53=_f53, _go53=_go53, _n53=_n53:",
            "                _dash_by_side(_f53, _go53, _dash_cur_scheme(), _reported_subopts, _n53))",
            "    # WP-30 P1.3a: a zoom or pan re-ticks a counted axis by natscale",
            "    # (one CustomJS for the document); a move re-finishes in Python.",
            "    _dash_axis_plan(figures, _facet_map, zoom=True)",
            "",
            "    # ---- Persist per-graph qualifier metadata for filter callbacks ----",
            "    # Graph-level if_expr/in_expr are applied during initial rendering",
            "    # but must also be reapplied after each filter interaction so that",
            "    # qualified-out rows are not reintroduced by the callback.",
            "    _graph_qualifiers = {}  # gname → {'if_expr': ..., 'in_expr': ...}",
            "    for _gq in graphs:",
            "        _goq = _gq.get('graph_options', {})",
            "        _gnq = _goq.get('name', '')",
            "        _qi = (_goq.get('if_expr') or _gq.get('if_expr') or '').strip()",
            "        _qn = (_goq.get('in_expr') or _gq.get('in_expr') or '').strip()",
            "        _qc = str(_gq.get('qual_col') or '')",
            "        if _qi or _qn or _qc:",
            "            _graph_qualifiers[_gnq] = {'if_expr': _qi, 'in_expr': _qn,",
            "                                       'qual_col': _qc}",
            "    # A Total panel's own, by the panel's key: no graph name holds",
            "    # two underscores in a row, so none is a panel's key.",
            "    _graph_qualifiers.update(_total_quals)",
            "",
            "",
            "    # ---- Build KPI Divs ----",
            "    kpi_divs: dict = {}",
            "    # The rows each card's OWN if/in selects, read once, on the",
            "    # whole frame.  `in N/M' names observations N to M of the",
            "    # data, so the filter and brush callbacks intersect with these",
            "    # rows rather than read the range again on the rows that",
            "    # survived: that took the first rows of the FILTERED frame,",
            "    # and a card `in 1/50' counted 31 rows after a slider moved",
            "    # where Stata counts 15 (test_help_claims_4.py).",
            "    _kpi_qual_rows: dict = {}",
            "    for kpi in kpi_defs:",
            "        kname = kpi.get('name', '')",
            "        kstat = kpi.get('stat', 'mean')",
            "        kvar  = kpi.get('var', '')",
            "        kfmt  = kpi.get('fmt', '')",
            "        # A hand-edited fmt() the page cannot write: %9.0g, said",
            "        # once (WP-28, GAPS2 E1), as the saved renderer says it.",
            "        _kfs = str(kfmt or '').strip()",
            "        if _kfs and _dash_fmt_refusal(_kfs) is not None:",
            "            _dash_warn_once(",
            "                ('kpi-format', kname),",
            "                \"dash: KPI '%s': fmt(%s) cannot be written by the \"",
            "                \"dashboard; shown in %%9.0g.\"",
            "                % (_dash_display(kname), _dash_display(_kfs)))",
            "        ktitle = kpi.get('title', '') or ''",
            "        ksub   = kpi.get('subtitle', '') or ''",
            "        kcolor = kpi.get('color', '') or ''",
            "        kbg    = kpi.get('bgcolor', '') or ''",
            "        # The card's OWN if()/in().  _compute_kpi used to be",
            "        # handed the whole frame, so a KPI qualified with",
            "        # `if foreign==1' served the unconditional number --",
            "        # a wrong answer presented as a right one.",
            "        _k_df = _dash_qualified_frame(",
            "            df, kpi.get('if_expr', ''), kpi.get('in_expr', ''),",
            "            'kpi %r' % kname, copy=False,",
            "            qual=_dash_qual_mask(kpi, _qual_masks))",
            "        if ((kpi.get('if_expr') or '').strip()",
            "                or (kpi.get('in_expr') or '').strip()",
            "                or kpi.get('qual_col')):",
            "            _kpi_qual_rows[kname] = _k_df.index",
            "        val = _compute_kpi(_k_df, kstat, kvar, _date_vars,",
            "                           kpi.get('wexp', '') or '', kpi.get('weight', '') or '')",
            "        disp = _format_kpi(val, kfmt, kvar, kstat, _date_vars)",
            "        div_html = _dash_kpi_card(ktitle, disp, ksub, kcolor, kbg, kname)",
            "        # disable_math: the card is escaped HTML, not maths; a",
            "        # Div otherwise hands its text to MathJax, whose html",
            "        # package makes `$$\\href{javascript:...}{x}$$' a live link.",
            "        kpi_divs[kname] = Div(text=div_html, sizing_mode='stretch_width',",
            "                              disable_math=True,",
            "                              stylesheets=_dash_kpi_stylesheets())",
            "        # WP-31 K6: the card is a named group, as the saved one.",
            "        _dash_aria(kpi_divs[kname], _dash_graph_text_plain(ktitle or '') or kname,",
            "                   role='group')",
            "    # Image panels, by the saved page's own builder (WP-33 33-06).",
            "    image_divs = {im.get('name', ''): _dash_image_div(im)",
            "                  for im in (spec.get('images') or [])}",
            "",
            "    # Reverse map: faceted gname → original gname (for qualifier lookup).",
            "    # Faceted graph names (e.g. 'g1 — 0') are children of original names;",
            "    # the qualifier from the original graph applies to all its facets.",
            "    _facet_to_orig = {}",
            "    for _orig_gn, _fentries in _facet_map.items():",
            "        for _fgn, _ in _fentries:",
            "            _facet_to_orig[_fgn] = _orig_gn",
            "",
            "    # ---- Filter widgets + Python callbacks ----",
            "    filter_widgets: list = []",
            "    filter_var_widgets: dict = {}  # var -> widget",
            "    filter_specs_local = []",
            "",
        ]

        # _filter_specs is emitted beside the page plan, above (WP-29 P0.11).
        lines += [
            "    for _fi, fspec in enumerate(_filter_specs):",
            "        fvar = fspec['var']",
            "        ftype = fspec['type']",
            "        fexcl = fspec.get('exclude', [])",
            "        # The explicit label(), then the Stata variable label,",
            "        # then the bare name -- the same three steps the",
            "        # standalone renderer resolves a widget title by.  This",
            "        # file read only the last two, so",
            "        # filter(rep78, label(\"Repair record\")) showed up",
            "        # titled `rep78'.",
            "        _ftitle = _dash_filter_title(",
            "            _dash_filter_base_title(fspec.get('label', ''),",
            "                                    var_labels, fvar),",
            "            fvar, ftype)",
            "        if fvar not in df.columns:",
            "            _dash_warn_filter_missing(fvar)",
            "            continue",
            "        # Value labels, by label set or directly by variable name.",
            "        lset = meta['val_label_names'].get(fvar, '')",
            "        vlabels = meta['val_labels'].get(lset, {}) if lset else {}",
            "        if not vlabels and isinstance(meta['val_labels'].get(fvar), dict):",
            "            vlabels = meta['val_labels'][fvar]",
            "        # The widget itself comes from the builder the saved renderer",
            "        # runs: option values, titles, steps and bounds are one rule.",
            "        widget, _sent = _dash_filter_widget(",
            "            ftype, fvar, _dash_filter_frame_column(df, fvar, _frame_cols, _EMBED['graph_rows'])[_EMBED['filter_rows'][_fi].to_numpy(dtype=bool)],",
            "            _ftitle, vlabels,",
            "            date_kind=_date_vars.get(fvar, ''),",
            "            max_options=_dash_lim['filter_options'],",
            "            fmt=_FORMATS.get(fvar, ''),",
            "            storage=_storage_types.get(fvar, ''),",
            "            fmt_cache=_fmt_cache,",
            "            direction=fspec.get('direction') or 'ltr')",
            "        if widget is None:",
            "            if ftype not in _DASH_FILTER_TYPES:",
            "                _dash_warn_filter_type(fvar, ftype)",
            "            elif ftype in ('range', 'slider'):",
            "                warnings.warn(",
            "                    f\"dash: filter '{fvar}' type '{ftype}' requires numeric \"",
            "                    f\"data; skipping widget (use type(dropdown) for string \"",
            "                    f\"columns).\",",
            "                    stacklevel=2,",
            "                )",
            "            continue",
            "        widget._dash_var = fvar",
            "        widget._dash_exclude = fexcl",
            "        filter_widgets.append(widget)",
            "        filter_var_widgets[fvar] = widget",
            "",
            "    # ---- Wire filter callbacks ----",
            "    # Snapshot original (pre-filter) data for every raw source so that",
            "    # derived columns that are not in _df_ref (e.g. __dash_xjit/__dash_yjit from",
            "    # jitter()) can be correctly filtered by row index instead of being",
            "    # blanked with [] after each filter interaction.",
            "    _orig_src_data: dict = {}",
            "    for _gs_list in graph_sources.values():",
            "        for _s in (_gs_list if isinstance(_gs_list, list) else [_gs_list]):",
            "            _orig_src_data[id(_s)] = {c: list(v) for c, v in _s.data.items()}",
            "",
            "    # The rows a brushed source counts when nothing is selected, by",
            "    # id(): its graph's or panel's rows, and for the link group's",
            "    # source every row -- the rows the saved page's source holds,",
            "    # whose brush script counts that source whole (_BRUSH_JS).  A",
            "    # move writes them afresh before it clears the selection; only",
            "    # when a card follows the brush, since nothing else reads them.",
            "    _brush_on = _brush_filter or any(",
            "        k.get('update', 'filter') in ('brush', 'both') for k in kpi_defs)",
            "    _brush_rows: dict = {}",
            "    for _bgn, _bsl in graph_sources.items():",
            "        for _bs in (_bsl if isinstance(_bsl, list) else [_bsl]):",
            "            if _bgn in _owner_rows:",
            "                # The rows the graph draws (WP-29 P0.11), as the",
            "                # saved page's source holds them.",
            "                _brush_rows[id(_bs)] = _owner_rows[_bgn].intersection(",
            "                    _EMBED_GROWS.get(_facet_to_orig.get(_bgn, _bgn), df.index))",
            "    for _k, _ss in enumerate(_shared_sources):",
            "        _brush_rows[id(_ss)] = df.index[_EMBED_LINKS[_k]]",
            "",
            "    # The views over the link group's ONE source, with the rows each",
            "    # owns -- a by() panel's, a qualified graph's or layer's -- read",
            "    # now, while the source holds every row.  A move writes the",
            "    # source once and recounts each view (_dash_refresh_linked).",
            "    _linked_views = {id(_ss): _dash_linked_views(figures.values(), _ss)",
            "                     for _ss in _shared_sources}",
            "    # A linked layer drawn from a COPY of that source (a line in its join order,",
            "    # a jittered scatter) keeps its view; the redraw a move triggers",
            "    # is that layer's own rows, so the view then selects them all.",
            "    _redrawn_views = _dash_own_redrawn_views(figures.values(), _redrawn_ids)",
            "",
            "    def _make_filter_cb(_trig_widget, _all_widgets, _all_sources, _agg_srcs, _kpi_divs, _kpi_defs, _df_ref, _fmap, _fgvals, _orig_src_data, _gquals, _gfac_to_orig, _redrawn=frozenset(), _shared=None, _linked_views=(), _shared_pos=None, _redrawn_views=None, _axis_figs=None, _axis_fmap=None, _doc=None, _slot=None):",
            "        _redrawn_views = _redrawn_views or {}",
            "        # WP-33 33-07 (DECISIONS A-27): each filter tests a graph's",
            "        # own frame's values -- a split column on that graph's rows.",
            "        _df_fmask = _df_ref",
            "        if _frame_cols:",
            "            _fvs = {f.get('var') or f.get('varname') or '' for f in _filter_specs}",
            "            _df_fmask = _df_ref.assign(**{",
            "                _fv: _dash_filter_frame_column(_df_ref, _fv, _frame_cols, _EMBED['graph_rows'])",
            "                for _fv in _fvs if _fv in _df_ref.columns})",
            "        # GAPS2 E2: the graph names sharing each link group's source",
            "        # (WP-31 H2l: _shared is the list of them), so a group's own",
            "        # mask is the AND of the filters that apply to at least one",
            "        # member -- unless every member is excluded.",
            "        _shared = list(_shared or [])",
            "        _shared_ids = {id(_ss) for _ss in _shared}",
            "        _linked_views = _linked_views or {}",
            "        _shared_pos = _shared_pos or {}",
            "        _shared_members = {id(_ss): [_gn for _gn, _srcs in _all_sources.items()",
            "                                     if any(_s is _ss for _s in",
            "                                            (_srcs if isinstance(_srcs, list) else [_srcs]))]",
            "                           for _ss in _shared}",
            "        def _mask_for(target, members=None, _masks=None):",
            "            # Every target's OWN mask -- the AND of the filters whose",
            "            # exclude() does not remove it -- recomputed on every move,",
            "            # whichever widget triggered it, not the mask of every",
            "            # widget: before this fix, a target excluded from one",
            "            # filter kept whatever the last OTHER filter's move had",
            "            # written, because every trigger masked with every widget",
            "            # and only the WRITE targets differed by trigger.  Cached",
            "            # by widget identity so several targets sharing one",
            "            # applicable-widget set reuse one computation.",
            "            ws = _dash_widgets_for(target, _all_widgets, _gfac_to_orig,",
            "                                   members)",
            "            key = tuple(id(w) for w in ws)",
            "            if key not in _masks:",
            "                _masks[key] = _dash_frame_filter_mask(_df_fmask, ws)",
            "            return _masks[key]",
            "        def _dash_kpi_wanted(kpi):",
            "            # A card a move recounts: update(filter) or update(both),",
            "            # and drawn on this page.",
            "            return (kpi.get('update', 'filter') in ('filter', 'both')",
            "                    and kpi.get('name', '') in _kpi_divs)",
            "        def _dash_move_srcs():",
            "            # Every source a move writes, once each (WP-32).",
            "            _seen, _out = set(), []",
            "            _groups = [(v if isinstance(v, list) else [v]) for v in _all_sources.values()]",
            "            _groups.append(list(_shared or ()))",
            "            _groups += [list(a.get('sources', ())) for a in _agg_srcs.values()]",
            "            for _g in _groups:",
            "                for _s in _g:",
            "                    if _s is not None and id(_s) not in _seen:",
            "                        _seen.add(id(_s))",
            "                        _out.append(_s)",
            "            return _out",
            "        def _dash_move_plan(worker=False):",
            "            \"\"\"Loop thread (WP-30 P1.31b): read every widget once.",
            "",
            "            Every target's own mask, from a mask cache of this plan's",
            "            own, so a plan waiting for the worker is never changed by",
            "            a later move; with *worker*, the mapper copy and scheme",
            "            the worker draws with (_dash_plan_mapper), taken here, on",
            "            the loop, where no build is part-way through.",
            "            \"\"\"",
            "            _masks = {}",
            "            _tm = {}",
            "            for gname in _all_sources:",
            "                _tm[gname] = _mask_for(gname, _masks=_masks)",
            "            for _sid, _sm in _shared_members.items():",
            "                if _sm:",
            "                    _tm[('link', _sid)] = _mask_for(None, _sm, _masks=_masks)",
            "            for key in _agg_srcs:",
            "                _tm[key[0]] = _mask_for(key[0], _masks=_masks)",
            "            for kpi in _kpi_defs:",
            "                if _dash_kpi_wanted(kpi):",
            "                    _tm[kpi.get('name', '')] = _mask_for(kpi.get('name', ''),",
            "                                                         _masks=_masks)",
            "            plan = {'masks': _tm, 'gen': None, 'loop': None,",
            "                    'mapper': None, 'scheme': None,",
            "                    # WP-32: each source's selection now, so a brush",
            "                    # made while the move waits is told apart.",
            "                    'sel': _dash_sel_snapshot(_dash_move_srcs())}",
            "            # The document's own mapper and scheme (WP-32): a build",
            "            # off the loop drew with a copy of its own.",
            "            if worker or _doc_mapper is not _DASH_MAPPER:",
            "                plan['scheme'] = _doc_scheme",
            "                plan['mapper'] = _dash_plan_mapper(_doc_mapper, _doc_scheme)",
            "            return plan",
            "        _df_ref_all = _df_ref",
            "        def _dash_agg_frame(plan, key):",
            "            # The rows one aggregated layer redraws from (worker or loop).",
            "            gname = key[0]",
            "            # This layer's OWN mask (GAPS2 E2), not every widget's.",
            "            mask = plan['masks'][gname]",
            "            # The graph's own frame's columns (WP-33 33-07).",
            "            _df_ref = _dash_frame_rows(_gfac_to_orig.get(gname, gname), _df_ref_all)",
            "            fdf = _df_ref[mask]",
            "            # Derive per-facet data frame analogously to raw source update.",
            "            # Faceted aggregates must recompute from the facet's subgroup,",
            "            # not from global fdf, to stay in sync after filter changes.",
            "            if gname in _fgvals:",
            "                _bvs_a, _gkey_a = _fgvals[gname]",
            "                if _gkey_a is None:",
            "                    # The Total panel: its own rows the move",
            "                    # keeps.  fdf holds a missing by() value,",
            "                    # which Total never draws (by(), missing",
            "                    # aside): a Total lfit after a move was",
            "                    # fitted on it, 29.4709 at weight 1800",
            "                    # where Stata's regress on the panel's 5",
            "                    # rows and the saved page give 29.5622",
            "                    # (measured 24sep2026).",
            "                    _own_a = _owner_rows.get(gname)",
            "                    agg_fdf = (fdf if _own_a is None",
            "                               else fdf[fdf.index.isin(_own_a)])",
            "                else:",
            "                    _fmask_a = mask.copy()",
            "                    if len(_bvs_a) == 1:",
            "                        _fmask_a = mask & (_df_ref[_bvs_a[0]] == _gkey_a)",
            "                    else:",
            "                        for _bv_a, _gv_a in zip(_bvs_a, _gkey_a):",
            "                            _fmask_a = _fmask_a & (_df_ref[_bv_a] == _gv_a)",
            "                    agg_fdf = _df_ref[_fmask_a]",
            "            else:",
            "                agg_fdf = fdf",
            "            return agg_fdf",
            "        def _dash_kpi_value(plan, kpi):",
            "            # One card's statistic over its own rows (worker or loop).",
            "            kname = kpi.get('name', '')",
            "            # The card's OWN mask (GAPS2 E2): the filters whose",
            "            # exclude() does not name it, whichever widget moved.",
            "            _k_all = _df_ref[plan['masks'][kname]]",
            "            # The card's own if/in: the rows it selected on the",
            "            # whole frame (_kpi_qual_rows), among those kept.",
            "            _k_rows = _kpi_qual_rows.get(kname)",
            "            _k_fdf = (_k_all if _k_rows is None",
            "                      else _k_all[_k_all.index.isin(_k_rows)])",
            "            return _compute_kpi(_k_fdf, kpi.get('stat', 'mean'), kpi.get('var', ''), _date_vars,",
            "                                kpi.get('wexp', '') or '', kpi.get('weight', '') or '')",
            "        def _dash_move_compute(plan):",
            "            \"\"\"Worker thread, or the loop inline (WP-30 P1.31b): every",
            "            layer redraw and card statistic of *plan*.  It builds only",
            "            models no document holds (the redraw's throwaway figure)",
            "            and formats nothing; it draws with the plan's mapper and",
            "            scheme through _DASH_CTX.\"\"\"",
            "            _DASH_CTX.mapper, _DASH_CTX.scheme = plan['mapper'], plan['scheme']",
            "            try:",
            "                # WP-41 BY-28: each by() contour layer's first kept range.",
            "                _zf = _dash_by_first_zranges(_agg_srcs, lambda k: _dash_agg_frame(plan, k))",
            "                fresh = {key: agg['redraw'](_dash_agg_frame(plan, key),",
            "                                            zrange=_zf.get(agg.get('zshare')))",
            "                         for key, agg in _agg_srcs.items()}",
            "                kpis = {kpi.get('name', ''): _dash_kpi_value(plan, kpi)",
            "                        for kpi in _kpi_defs if _dash_kpi_wanted(kpi)}",
            "            finally:",
            "                _DASH_CTX.mapper = _DASH_CTX.scheme = None",
            "            return {'fresh': fresh, 'kpi': kpis}",
            "        def _dash_move_apply(plan, res):",
            "            \"\"\"Loop thread, under the document lock (WP-30 P1.31b): every",
            "            model write of a move, in the order the move always made",
            "            them.  With *res* None (a document with no server session,",
            "            or the worker's queue full) each redraw and statistic is",
            "            computed here, at its step, as before.  A brush made while",
            "            the move waited (WP-32) is kept: its rows, by label, are",
            "            selected again in the rows the move draws.\"\"\"",
            "            _held_sel = _dash_sel_held(plan.get('sel'), _dash_move_srcs())",
            "            # 2. Replace raw source data (facet-aware); each target's",
            "            # own mask below (the download's rule, _dash_frame_filter_",
            "            # mask, is the same function, over that target's own",
            "            # applicable widgets rather than every one).",
            "            _shared_hit = set()",
            "            for gname, srcs in _all_sources.items():",
            "                srcs = srcs if isinstance(srcs, list) else [srcs]",
            "                if any(id(s) in _shared_ids for s in srcs):",
            "                    # The link group's ONE source, which every member",
            "                    # and panel draws from: written once, below, with",
            "                    # every row the filters keep.  Each member used to",
            "                    # write its own rows into it in turn, and the last",
            "                    # one written was what every linked graph showed.",
            "                    _shared_hit.update(id(s) for s in srcs if id(s) in _shared_ids)",
            "                    srcs = [s for s in srcs if id(s) not in _shared_ids]",
            "                    if not srcs:",
            "                        continue",
            "                # A by() graph's panels answer to its name, as on the",
            "                # saved page (_dash_widgets_for/_dash_excluded).",
            "                mask = plan['masks'][gname]",
            "                # The graph's own frame's columns (WP-33 33-07).",
            "                _df_g = _dash_frame_rows(_gfac_to_orig.get(gname, gname), _df_ref)",
            "                fdf = _df_g[mask]",
            "                # For faceted sources, further filter by group value",
            "                if gname in _fgvals:",
            "                    _bvs, _gkey = _fgvals[gname]",
            "                    if _gkey is None:",
            "                        # Total facet: use global filtered data",
            "                        _gdf = fdf",
            "                    else:",
            "                        # Apply group filter on top of global mask",
            "                        _facet_mask = mask.copy()",
            "                        if len(_bvs) == 1:",
            "                            _facet_mask = mask & (_df_g[_bvs[0]] == _gkey)",
            "                        else:",
            "                            for _bv, _gv in zip(_bvs, _gkey):",
            "                                _facet_mask = _facet_mask & (_df_g[_bv] == _gv)",
            "                        _gdf = _df_g[_facet_mask]",
            "                else:",
            "                    _gdf = fdf",
            "                # Reapply graph-level if_expr/in_expr qualifier so that",
            "                # rows excluded by the qualifier are not reintroduced after",
            "                # each filter interaction (Bug #33 fix).  Through the",
            "                # helper the first draw uses: this block was a copy of its",
            "                # own, and it read `in' by position in the FILTERED rows",
            "                # (in 3/8 after a move drew the move's 3rd to 8th rows,",
            "                # not observations 3 to 8), translated ~= inside string",
            "                # literals, and its whitelist caught SyntaxError alone, so",
            "                # a qualifier too deep to parse raised MemoryError out of",
            "                # every move (measured 24sep2026).",
            "                _orig_gn_cb = _gfac_to_orig.get(gname, gname)",
            "                # A Total panel's own first (_total_quals).",
            "                _qual_cb = (_gquals[gname] if gname in _gquals",
            "                            else _gquals.get(_orig_gn_cb, {}))",
            "                _in_cb = _qual_cb.get('in_expr', '').strip()",
            "                _if_cb = _qual_cb.get('if_expr', '').strip()",
            "                # The column Stata filled, in a spec dash.ado wrote: the",
            "                # move keeps only rows it selects, intersected by index.",
            "                _q_cb = _dash_qual_mask(_qual_cb, _qual_masks)",
            "                if _in_cb or _if_cb or _q_cb is not None:",
            "                    _gdf = _dash_layer_frame(_df_g, _gdf, _if_cb, _in_cb,",
            "                                             'graph %r' % _orig_gn_cb,",
            "                                             qual=_q_cb)",
            "                # What a selection cleared below counts: the rows this",
            "                # graph or panel showed before any move that the move",
            "                # keeps -- a by() Total panel's never hold a missing",
            "                # by() value, which _gdf does.",
            "                if _brush_on:",
            "                    _own_rows = _owner_rows.get(gname)",
            "                    _kept_rows = (_gdf.index if _own_rows is None",
            "                                  else _own_rows.intersection(fdf.index))",
            "                    # Of them, the rows the graph draws (WP-29 P0.11).",
            "                    _kept_rows = _kept_rows.intersection(",
            "                        _EMBED_GROWS.get(_orig_gn_cb, _kept_rows))",
            "                for src in srcs:",
            "                    if _brush_on:",
            "                        _brush_rows[id(src)] = _kept_rows",
            "                    if id(src) in _redrawn:",
            "                        # A mapper-built source; the redraw below",
            "                        # refreshes it from the filtered frame.",
            "                        continue",
            "                    # The rows of its OWN that the move keeps, by",
            "                    # identity against the snapshot taken before any",
            "                    # move, as the saved page's callback filters each",
            "                    # source.  This wrote every row _gdf holds, so a",
            "                    # layer's own if()/in() was lost at the first move",
            "                    # -- (scatter mpg weight in 40/60) drew all 22",
            "                    # foreign cars where Stata and the saved page draw",
            "                    # 8 -- and it read a derived column (the marker-",
            "                    # label text) at the row label as a position, so",
            "                    # under any qualifier the labels named other rows",
            "                    # (measured 24sep2026).",
            "                    _dash_refresh_unlinked(",
            "                        src, _gdf, _orig_src_data.get(id(src), {}))",
            "                    # A selection names positions in the rows it",
            "                    # was made on; these are other rows now.  It",
            "                    # stayed, and after a move to Foreign a brush",
            "                    # of observations 1-3 lit up 2, 4 and 6 and an",
            "                    # update(brush) card kept 21.3333, where the",
            "                    # saved page clears it and the card reads 23.4",
            "                    # (measured 24sep2026).  Cleared after the",
            "                    # data, as the saved page does; the brush",
            "                    # callback then counts _brush_rows.",
            "                    src.selected.indices = []",
            "            # 2b. The link group's source, once: every row the filters",
            "            # keep, and each view over it -- a by() panel, a graph or a",
            "            # layer with its own if()/in() -- recounted from the rows it",
            "            # owns, as the saved page rebuilds each view's BooleanFilter.",
            "            # Written whenever a member the filter does not exclude",
            "            # draws from it; a member exclude() names shares it, and is",
            "            # filtered with the group, in both modes.",
            "            for _k, _ss in enumerate(_shared):",
            "                if id(_ss) not in _shared_hit:",
            "                    continue",
            "                # The link group's OWN mask: every filter that",
            "                # applies to at least one member (GAPS2 E2), not",
            "                # necessarily the same as any one member's own.",
            "                _shared_mask = plan['masks'][('link', id(_ss))]",
            "                _shared_fdf = _df_ref[_shared_mask & _EMBED_LINKS[_k]]",
            "                if _brush_on:",
            "                    _brush_rows[id(_ss)] = _shared_fdf.index",
            "                _dash_refresh_linked(",
            "                    _ss, _shared_fdf, _linked_views.get(id(_ss), []),",
            "                    snapshot=_orig_src_data.get(id(_ss), {}),",
            "                    pos_of=_shared_pos.get(id(_ss)), need=_EMBED['need'])",
            "                _ss.selected.indices = []",
            "            # 3. Recompute aggregated sources",
            "            # WP-41 BY-28: each by() contour layer's first kept range.",
            "            _zf = (_dash_by_first_zranges(_agg_srcs, lambda k: _dash_agg_frame(plan, k))",
            "                   if res is None else {})",
            "            for key, agg in _agg_srcs.items():",
            "                # Redraw through the mapper.  This used to dispatch on",
            "                # agg['type'] to a second set of statistical helpers,",
            "                # _compute_<type>, that had drifted from the mappers",
            "                # they twinned: lowess returned x/y for a glyph bound",
            "                # to x_lw/y_lw, lfitci ignored n(), no site registered",
            "                # the plot options at all, and five branches were",
            "                # unreachable.  The mapper that drew the layer draws",
            "                # it again from the filtered frame, and its data is",
            "                # copied onto the live sources, so nothing can drift.",
            "                _fresh = (agg['redraw'](_dash_agg_frame(plan, key),",
            "                                        zrange=_zf.get(agg.get('zshare')))",
            "                          if res is None else res['fresh'][key])",
            "                for _live, _new in zip(agg['sources'], _fresh):",
            "                    # A copy of the link group's source drawn through",
            "                    # the view it was built with: the redraw is the",
            "                    # layer's own rows, so the view selects them all --",
            "                    # set first, so it never names a row past the end.",
            "                    for _vf in _redrawn_views.get(id(_live), ()):",
            "                        _vf.indices = None",
            "                    # A jittered point stays where it was drawn",
            "                    # (_dash_keep_jitter), as on the saved page.",
            "                    _live.data = _dash_keep_jitter(",
            "                        dict(_new.data), _orig_src_data.get(id(_live), {}))",
            "                    # G16 (WP-28 S14): a redraw rebuilds _live from the",
            "                    # frame, which carries no derived label column.",
            "                    for _hlv, _hlvl in _hover_label_vars.items():",
            "                        _dash_add_hover_text(_live, _hlv, _hlvl)",
            "                    # Its rows are new too: a selection on them (a",
            "                    # jittered scatter's) is cleared, as in step 2.",
            "                    _live.selected.indices = []",
            "                _ck = getattr(_fresh[0], '_dash_ckey', None) if _fresh else None",
            "                if _ck is not None and agg.get('ckey') is not None:",
            "                    _dash_contour_bar_follow(agg['ckey'], *_ck)",
            "                _cls = getattr(_fresh[0], '_dash_clevels_state', None) if _fresh else None",
            "                if _cls is not None and agg.get('clevels') is not None:",
            "                    _dash_contourline_legend_follow(agg['clevels'], *_cls)",
            "                if agg.get('evalext') is not None:",
            "                    agg['evalext'].data = {'v': list(getattr(",
            "                        _fresh[0], '_dash_eval_v', []) if _fresh else [])}",
            "                if agg.get('frozen'):",
            "                    agg['stale'] = bool(_fresh) and getattr(",
            "                        _fresh[0], '_dash_points_stale', False)",
            "                if len(_fresh) != len(agg['sources']):",
            "                    warnings.warn(",
            "                        'dash: %s layer %d redrew %d source(s) where %d were '",
            "                        'expected; the layer may be stale.' % (",
            "                            agg.get('type'), key[1] + 1, len(_fresh), len(agg['sources'])),",
            "                        UserWarning)",
            "            # 3a. The stale cue of a fit drawn from Stata's points",
            "            # (WP-32), as the saved page shows its own.",
            "            _dash_points_stale_follow(_agg_srcs)",
            "            # 3c. A colour layer of its own levels, levelled again",
            "            # over the rows kept, as twoway levels them (WP-32).",
            "            for _cvp in _dash_cvar_plans(_doc.roots):",
            "                _dash_cvar_relevel(_cvp, _dash_cvar_kept_ids(",
            "                    _cvp, plan['masks'], _df_ref))",
            "            # 3b. Tick and range the axes again over the rows kept,",
            "            # as twoway does under the same `if' (WP-30 P1.3a).",
            "            if _axis_figs is not None:",
            "                _dash_refinish_axes(_axis_figs, _axis_fmap)",
            "                _dash_panel_visibility(_axis_figs, _axis_fmap)",
            "            # 4. Recompute filter-mode KPIs",
            "            for kpi in _kpi_defs:",
            "                if not _dash_kpi_wanted(kpi):",
            "                    continue",
            "                kname = kpi.get('name', '')",
            "                val = (_dash_kpi_value(plan, kpi) if res is None",
            "                       else res['kpi'][kname])",
            "                disp = _format_kpi(val, kpi.get('fmt', ''),",
            "                                   kpi.get('var', ''),",
            "                                   kpi.get('stat', 'mean'), _date_vars)",
            "                ktitle = kpi.get('title', '') or ''",
            "                ksub = kpi.get('subtitle', '') or ''",
            "                kcolor = kpi.get('color', '') or ''",
            "                kbg = kpi.get('bgcolor', '') or ''",
            "                _kpi_divs[kname].text = _dash_kpi_card(ktitle, disp, ksub, kcolor, kbg, kname)",
            "            _dash_sel_restore(_held_sel)",
            "        def _dash_move_finish(plan, res, exc):",
            "            \"\"\"Loop thread, a next-tick callback under the document",
            "            lock: draw the session's latest result; drop one a newer",
            "            move, an idle close or a closed session overtook.  A failed",
            "            recompute hides the cue, keeps the drawing and is logged",
            "            with its traceback; it is not raised, because Bokeh's",
            "            curdoc patch is never undone for a callback that raises.\"\"\"",
            "            if plan['gen'] != _slot.gen or not _slot.alive:",
            "                return",
            "            if _slot.cue is not None:",
            "                _slot.cue.visible = False",
            "            if exc is not None:",
            "                _slot.failed = plan['gen']",
            "                logging.getLogger('dash').error(",
            "                    'dash: a filter move could not be recomputed; the '",
            "                    'dashboard keeps its previous drawing', exc_info=exc)",
            "                return",
            "            _dash_move_apply(plan, res)",
            "            _slot.applied = plan['gen']",
            "        def _dash_move_post(plan, res, exc):",
            "            \"\"\"Worker thread: hand the result to the loop through",
            "            IOLoop.add_callback, the one IOLoop call made safe from",
            "            another thread; on the loop, _hop schedules the apply as a",
            "            next-tick callback.  A closed loop or document drops it.\"\"\"",
            "            def _hop():",
            "                if plan['gen'] != _slot.gen or not _slot.alive:",
            "                    return",
            "                try:",
            "                    _doc.add_next_tick_callback(",
            "                        _functools.partial(_dash_move_finish, plan, res, exc))",
            "                except RuntimeError:",
            "                    pass",
            "            try:",
            "                plan['loop'].add_callback(_hop)",
            "            except RuntimeError:",
            "                pass",
            "        def _dash_move_job(plan):",
            "            def _job():",
            "                # Worker thread: skip a move already overtaken.",
            "                if plan['gen'] != _slot.gen or not _slot.alive:",
            "                    return",
            "                try:",
            "                    res, exc = _dash_move_compute(plan), None",
            "                except Exception as e:",
            "                    res, exc = None, e",
            "                _dash_move_post(plan, res, exc)",
            "            return _job",
            "        def _on_filter_change(attr, old, new):",
            "            # A served session's move (WP-30 P1.31b): planned here, on the",
            "            # loop, recomputed on the process's one worker thread, drawn",
            "            # in a next-tick callback; the page shows Updating... and keeps",
            "            # its drawing meanwhile.  Every other document, or a move the",
            "            # worker's queue cannot hold, recomputes here, as before.",
            "            if _slot is not None and _dash_worker_wanted(_doc):",
            "                _plan = _dash_move_plan(True)",
            "                _slot.gen += 1",
            "                _plan['gen'] = _slot.gen",
            "                _plan['loop'] = _dash_current_loop()",
            "                if _dash_recompute_worker().submit(_slot, _dash_move_job(_plan)):",
            "                    if _slot.cue is not None:",
            "                        _slot.cue.visible = True",
            "                    return",
            "            else:",
            "                _plan = _dash_move_plan()",
            "            _dash_move_apply(_plan, None)",
            "            if _slot is not None:",
            "                _slot.applied = _slot.gen",
            "        return _on_filter_change",
            "",
            "    _wired = []",
            "    for w in filter_widgets:",
            "        _cb_for_w = _make_filter_cb(",
            "            w, filter_widgets, graph_sources, agg_sources, kpi_divs, kpi_defs, df,",
            "            _facet_map, _facet_group_vals, _orig_src_data,",
            "            _graph_qualifiers, _facet_to_orig, _redrawn_ids,",
            "            _shared=_shared_sources, _linked_views=_linked_views,",
            "            _shared_pos=_shared_pos_of, _redrawn_views=_redrawn_views,",
            "            _axis_figs=figures, _axis_fmap=_facet_map,",
            "            _doc=doc, _slot=_slot,",
            "        )",
            "        # Every widget the builder made, whatever its class: a date",
            "        # slider is not a Slider subclass.",
            "        if hasattr(w, '_dash_var'):",
            "            # A slider recomputes when the drag ENDS.  Its `value'",
            "            # changes on every mouse move, so one drag queued dozens",
            "            # of full recomputes, and lowess alone takes 4.8 s at 20k",
            "            # rows (BUGS.md).  Every Bokeh slider carries",
            "            # value_throttled, set once on release; the Select has",
            "            # none and keeps `value'.  The callback reads each",
            "            # widget's .value itself, never `new', so either may fire it.",
            "            _attr = ('value_throttled'",
            "                     if 'value_throttled' in w.properties() else 'value')",
            "            # And a token bucket per callback per session, for changes",
            "            # sent faster than any hand moves a widget.",
            "            _fire = _dash_event_throttle(doc, _dash_touch(_cb_for_w))",
            "            _wired.append((w, _attr, _fire))",
            "            w.on_change(_attr, _fire)",
            "",
            "    # ---- Reset filters (WP-31 H2f) ----",
            "    # Every widget back to its opening value, then ONE recompute:",
            "    # the widgets' own callbacks are taken off while the values are",
            "    # written under one hold (a slider's value_throttled is read-only",
            "    # here, and its callback reads .value), then the first widget's",
            "    # callback, which reads every widget, runs once.",
            "    _reset_btn = _dash_filter_reset_button(filter_widgets)",
            "    if _reset_btn is not None:",
            "        _reset_widgets = list(filter_widgets)",
            "        def _dash_reset_filters():",
            "            for _rw, _ra, _rf in _wired:",
            "                _rw.remove_on_change(_ra, _rf)",
            "            doc.hold('combine')",
            "            try:",
            "                for _rw in _reset_widgets:",
            "                    _init = getattr(_rw, '_dash_initial', _rw.value)",
            "                    if isinstance(_init, (list, tuple)) and isinstance(",
            "                            _rw.value, list):",
            "                        _init = list(_init)",
            "                    if _rw.value != _init:",
            "                        _rw.value = _init",
            "            finally:",
            "                doc.unhold()",
            "                for _rw, _ra, _rf in _wired:",
            "                    _rw.on_change(_ra, _rf)",
            "            if _wired:",
            "                _wired[0][2]('value', None, None)",
            "        _reset_btn.on_click(lambda event: _dash_reset_filters())",
            "",
            "    # ---- Wire brush selection callbacks ----",
            "    # WP-31 H2l: every brushed source's selected rows (labels), so",
            "    # concurrent selections intersect by row identity, as the saved",
            "    # page's brush_state does; and brush(filter)'s views per group.",
            "    _brush_sel: dict = {}",
            "    _brush_views: dict = {}",
            "    _brush_tables: list = []",
            "    if _brush_filter:",
            "        from bokeh.models import AllIndices, IndexFilter, IntersectionFilter",
            "        for _bf_fig in figures.values():",
            "            _bk = getattr(_bf_fig, '_dash_link_group', None)",
            "            if _bk is None:",
            "                continue",
            "            for _bf_r in getattr(_bf_fig, 'renderers', []) or []:",
            "                _bf_ds = getattr(_bf_r, 'data_source', None)",
            "                _bf_v = getattr(_bf_r, 'view', None)",
            "                if _bf_ds is None or _bf_v is None or 'index' not in _bf_ds.data:",
            "                    continue",
            "                _bf_f = IndexFilter(indices=None, tags=['dash_brush_view'])",
            "                _bf_old = _bf_v.filter",
            "                _bf_v.filter = (_bf_f if _bf_old is None or isinstance(_bf_old, AllIndices)",
            "                                else IntersectionFilter(operands=[_bf_old, _bf_f]))",
            "                _brush_views.setdefault(_bk, []).append((_bf_f, _bf_ds))",
            "            # A linked graph's data table lists the rows kept, as on",
            "            # the saved page (its IndexFilter, capped by its tag).",
            "            _bf_tb = getattr(_bf_fig, '_dash_table', None)",
            "            if _bf_tb and _bf_tb[1] is not None:",
            "                _brush_tables.append(_bf_tb[1])",
            "    def _make_brush_cb(_kpi_divs, _kpi_defs, _df_ref, _src, _raw=None):",
            "        def _on_selection_change(attr, old, new):",
            "            indices = new",
            "            _bins = _src.data.get(%r)" % (_DASH_RP + "_bin_rows"),
            "            if _bins is not None and _raw is not None:",
            "                # A selection on histogram bars selects the rows each",
            "                # bar counts in the layer's own source, whose own",
            "                # callback does the rest (WP-31 H2l).",
            "                _want = set()",
            "                for _b in (indices or []):",
            "                    if 0 <= _b < len(_bins):",
            "                        _want.update(_bins[_b])",
            "                _rl = list(_raw.data.get('index', []))",
            "                _raw.selected.indices = [i for i, l in enumerate(_rl) if l in _want]",
            "                return",
            "            _ids = _src.data.get('index')",
            "            if indices and _ids is not None:",
            "                _brush_sel[id(_src)] = frozenset(",
            "                    _ids[i] for i in indices if 0 <= i < len(_ids))",
            "            else:",
            "                _brush_sel.pop(id(_src), None)",
            "            _keep = None",
            "            for _ls in _brush_sel.values():",
            "                _keep = _ls if _keep is None else (_keep & _ls)",
            "            # Selection indices are positions in THIS source, and a",
            "            # plot's source is g_df[cols].dropna() -- not the frame.",
            "            # Reading them as positions in _df_ref therefore named",
            "            # the wrong rows whenever anything had been dropped.",
            "            # Bokeh keeps the original labels in the 'index' column,",
            "            # so the mapping is by row identity, as the standalone",
            "            # path does it.",
            "            if _keep is not None and _ids is not None:",
            "                # The rows every selection holds (WP-31 H2l).",
            "                sel_df = _df_ref[_df_ref.index.isin(_keep)]",
            "            elif not indices:",
            "                # Nothing selected: every row the brushed graph or",
            "                # panel shows, as the saved page's brush script",
            "                # counts its brushed source whole (_BRUSH_JS) --",
            "                # after a move, the rows the filters keep.  This",
            "                # counted the whole frame: a brush cleared on a",
            "                # graph `if foreign == 1' read 21.5 where the saved",
            "                # page reads 23.4, Stata's mean over the graph's",
            "                # rows, and so would every selection a move clears",
            "                # (measured 24sep2026).",
            "                _own = _brush_rows.get(id(_src))",
            "                sel_df = (_df_ref if _own is None",
            "                          else _df_ref[_df_ref.index.isin(_own)])",
            "            else:",
            "                _ids = _src.data.get('index')",
            "                if _ids is None:",
            "                    _n = len(_df_ref)",
            "                    sel_df = _df_ref.iloc[[i for i in indices",
            "                                           if 0 <= i < _n]]",
            "                else:",
            "                    _labels = [_ids[i] for i in indices",
            "                               if 0 <= i < len(_ids)]",
            "                    _idx = _df_ref.index",
            "                    sel_df = _df_ref.loc[[l for l in _labels",
            "                                          if l in _idx]]",
            "            for kpi in _kpi_defs:",
            "                kupdate = kpi.get('update', 'filter')",
            "                # Under brush(filter) every card follows (WP-31 H2l).",
            "                if not _brush_filter and kupdate not in ('brush', 'both'):",
            "                    continue",
            "                kname = kpi.get('name', '')",
            "                if kname not in _kpi_divs:",
            "                    continue",
            "                # The card's own if/in, as in the filter callback.",
            "                _k_rows = _kpi_qual_rows.get(kname)",
            "                _k_sel = (sel_df if _k_rows is None",
            "                          else sel_df[sel_df.index.isin(_k_rows)])",
            "                val = _compute_kpi(_k_sel, kpi.get('stat', 'mean'), kpi.get('var', ''), _date_vars,",
            "                                   kpi.get('wexp', '') or '', kpi.get('weight', '') or '')",
            "                disp = _format_kpi(val, kpi.get('fmt', ''),",
            "                                   kpi.get('var', ''),",
            "                                   kpi.get('stat', 'mean'), _date_vars)",
            "                ktitle = kpi.get('title', '') or ''",
            "                ksub = kpi.get('subtitle', '') or ''",
            "                kcolor = kpi.get('color', '') or ''",
            "                kbg = kpi.get('bgcolor', '') or ''",
            "                _kpi_divs[kname].text = _dash_kpi_card(ktitle, disp, ksub, kcolor, kbg, kname)",
            "            if _brush_filter:",
            "                for _vl in _brush_views.values():",
            "                    for _flt, _vs in _vl:",
            "                        if _keep is None:",
            "                            _flt.indices = None",
            "                        else:",
            "                            _vi = list(_vs.data.get('index', []))",
            "                            _flt.indices = [i for i, l in enumerate(_vi) if l in _keep]",
            "                for _tb in _brush_tables:",
            "                    _cap = None",
            "                    for _tg in (_tb.tags or []):",
            "                        if str(_tg).startswith('dash_table_cap='):",
            "                            _cap = int(str(_tg).split('=', 1)[1])",
            "                    _tl = list(_tb.source.data.get('index', []))",
            "                    _tp = [i for i, l in enumerate(_tl) if _keep is None or l in _keep]",
            "                    _tb.view.filter.indices = _tp if _cap is None else _tp[:_cap]",
            "        return _on_selection_change",
            "",
            "    # Wire the brush to every source a glyph actually draws from.",
            "    #",
            "    # This used to be one line -- the link group's source's",
            "    # selected.on_change -- and that source was rendered by nothing: each plot builds",
            "    # its own ColumnDataSource from the cleaned frame.  Measured:",
            "    # with a KPI declared update(brush), the served document",
            "    # contained exactly one ColumnDataSource, the graph's own, and",
            "    # the link source was not in the document at all.  Nothing could",
            "    # select it, so the KPI never changed -- with or without",
            "    # link(), which the earlier reading of this blamed.",
            "    #",
            "    # Only sources carrying an 'index' column are wired: that is",
            "    # what marks a source whose rows ARE data rows.  A histogram's",
            "    # bins or a fitted line's points have no row identity, and",
            "    # mapping a selection on them back to observations would",
            "    # produce a confident, wrong number.",
            "    if _brush_on:",
            "        _brush_wired = set()",
            "        for _bsrcs in graph_sources.values():",
            "            for _bsrc in (_bsrcs if isinstance(_bsrcs, list) else [_bsrcs]):",
            "                if id(_bsrc) in _brush_wired:",
            "                    continue",
            "                if 'index' not in getattr(_bsrc, 'data', {}):",
            "                    continue",
            "                # WP-44 AX-19: a rows-hull source draws nothing.",
            "                if _DASH_ROWS_HULL_TAG in (getattr(_bsrc, 'tags', None) or []):",
            "                    continue",
            "                _brush_wired.add(id(_bsrc))",
            "                # A token bucket of its own, as each filter has: a client",
            "                # can send selections as fast as it can send values.",
            "                _bsrc.selected.on_change('indices', _dash_event_throttle(",
            "                    doc, _dash_touch(_make_brush_cb(kpi_divs, kpi_defs, df, _bsrc))))",
            "        # Histogram bars, whose selection selects the rows each bar",
            "        # counts in the layer's own source (WP-31 H2l).",
            "        for _bfig in figures.values():",
            "            for _br in getattr(_bfig, 'renderers', []) or []:",
            "                _braw = getattr(_br, '_dash_bin_raw', None)",
            "                _bds = getattr(_br, 'data_source', None)",
            "                if _braw is None or _bds is None or id(_bds) in _brush_wired:",
            "                    continue",
            "                _brush_wired.add(id(_bds))",
            "                _bds.selected.on_change('indices', _dash_event_throttle(",
            "                    doc, _dash_touch(_make_brush_cb(kpi_divs, kpi_defs, df, _bds,",
            "                                                    _raw=_braw))))",
            "",
            "    # ---- CSV download (WP-21) ----",
            "    # Opt-in (dash build, csv).  The server masks its frame with",
            "    # the filters' own rule and puts the rows in a source; then it",
            "    # bumps the button's tags, which fires the page, where the",
            "    # saved page's formatter writes them -- a new tag each click,",
            "    # so the same rows twice are two files.  The source rides in",
            "    # that callback's args, which is what makes it part of the",
            "    # document: one referenced by nothing on the page would never",
            "    # reach the browser.  A token bucket holds a session to two",
            "    # downloads at once and one every five seconds after.",
            "    if _dash_csv_wanted(bo):",
            "        _csv_meta = _dash_csv_meta(",
            "            list(df.columns), bo.get('formats', {}) or {},",
            "            meta.get('type_is_str', {}) or {}, val_labels,",
            "            val_label_names, storage_types=_storage_types,",
            "            display_names=dict({k: v['expr'] for k, v in",
            "                                (meta.get('tsop_cols') or {}).items()},",
            "                               **{e['col']: '%s [frame %s]' % (v, e['frame'])",
            "                                  for m in _frame_cols.values() for v, e in m.items()}))",
            "        _csv_src = ColumnDataSource(data={})",
            "        _csv_btn = _DashButton(label='Download CSV',",
            "                               name='dash_csv_download',",
            "                               width=_DASH_CSV_BUTTON_WIDTH)",
            "        _csv_btn.js_on_change('tags', _DashCustomJS(",
            "            args={'src': _csv_src, 'meta_json': json.dumps(_csv_meta)},",
            "            code=_DASH_CSV_SERVED_JS))",
            "        _csv_widgets = list(filter_widgets)",
            "        _csv_seq = [0]",
            "        def _send_csv(attr, old, new):",
            "            _csv_rows = df[_dash_frame_filter_mask(df, _csv_widgets)]",
            "            _csv_seq[0] += 1",
            "            _csv_src.data = _dash_csv_payload(_csv_rows, _csv_meta)",
            "            _csv_btn.tags = [_csv_seq[0]]",
            "        _csv_send = _dash_event_throttle(doc, _dash_touch(_send_csv),",
            "                                         rate=_DASH_CSV_RATE,",
            "                                         burst=_DASH_CSV_BURST)",
            "        _csv_btn.on_click(lambda event: _csv_send('clicks', None, None))",
            "        # After the filters in their bar or sidebar; a dashboard with",
            "        # no filter gets a bar of its own.  A new list: the recompute",
            "        # callbacks keep the filters' own.",
            "        filter_widgets = list(filter_widgets) + [_csv_btn]",
            "    # WP-32: the stale cue's status line, before the reset button",
            "    # as on the saved page, for a fit drawn from Stata's points.",
            "    _stale_status = _dash_points_stale_models(agg_sources)",
            "    if _stale_status is not None and filter_widgets:",
            "        filter_widgets = list(filter_widgets) + [_stale_status]",
            "    # The row ends in Reset filters (WP-31 H2f), as the saved one does.",
            "    if _reset_btn is not None:",
            "        filter_widgets = list(filter_widgets) + [_reset_btn]",
            "",
            "    # The recompute cue (WP-30 P1.31b): a served session's move waits",
            "    # for the worker with its drawing kept, and says so.  Constant text,",
            "    # no style and no script (the page's policy); a document with no",
            "    # server session recomputes inline and gets none.",
            "    if _dash_worker_wanted(doc) and any(hasattr(_w, '_dash_var') for _w in filter_widgets):",
            "        _slot.cue = Div(text='Updating...', name='dash_updating', visible=False,",
            "                        html_attributes={'role': 'status', 'aria-live': 'polite'})",
            "        filter_widgets = list(filter_widgets) + [_slot.cue]",
            '    # ---- Assemble grid layout ----',
            '    #',
            '    # layout(), tabs(), filterposition() and subtitle() used to be read by',
            '    # nothing here: the grid came from len(all_names) alone and the other',
            '    # three keys were decoded out of the spec and dropped.  Two apps whose',
            '    # specs differed only in these were byte-identical.',
            "    layout_opt = (bo.get('layout', '') or 'auto').strip()",
            "    tabs_opt = bo.get('tabs', '') or ''",
            "    filter_position = (bo.get('filter_position', '') or 'top').strip().lower()",
            "    # Raw: the header builder escapes it exactly once.",
            "    subtitle_text = bo.get('subtitle', '') or ''",
            '',
            "    registry = bo.get('registry', '') or ''",
            "    # The registry as typed, graphs and KPI cards alike -- the",
            "    # saved renderer's rule as well now.",
            "    all_names = _dash_layout_order(registry, graphs,",
            "                                   kpi_defs + (spec.get('images') or []))",
            '',
            '    def _gopts_of(name):',
            '        return _dash_graph_options_of(graphs, name)',
            '',
            '    def _dash_cell(name):',
            '        """The renderable for one registered name, or None -- the',
            '        resolver the saved grid and tabs use as well."""',
            '        return _dash_layout_cell(name, figures, _facet_map, kpi_divs, _gopts_of,',
            '                                 image_divs)',
            '',
            '    def _dash_placements(spec_str):',
            '        """Placements, through the saved renderer\'s own parser.',
            '',
            '        This used to be a second parser that required every',
            '        index to be at least 1, so layout(g1:0,0 g2:0,1) placed',
            '        both graphs when the dashboard was saved and was',
            '        discarded without a word when it was served.',
            '        """',
            '        return _dash_placement_map(spec_str, set(all_names))',
            '',
            '    # ---- tabs() first: a tabbed element is not also in the grid ----',
            "    tabs_spec = _dash_parse_tabs(tabs_opt, all_names, _dash_lim['tabs'])",
            '    tabs_widget, placed_in_tabs = _dash_tab_panels(tabs_spec, _dash_cell)',
            '',
            '    grid_names = [n for n in all_names if n not in placed_in_tabs]',
            '',
            "    # ---- layout(): 'auto', 'N M', 'name:row,col' placements, or bs ----",
            '    #',
            '    # layout(bs): the saved page\'s rows and spans.  This path used to',
            '    # read a Bootstrap spec with the placement parser, find no',
            '    # placements and draw the automatic grid, without a word:',
            '    # measured at ed41e8a, layout(bs) of two graphs and four KPI',
            '    # cards was a 2 x 3 grid in registry order where the saved page',
            '    # draws the cards in one row at span 3 and the graphs under them',
            '    # at span 6, and bs: spans and rows were ignored.  The rows now',
            '    # come from the saved page\'s own reader, over the names tabs()',
            '    # left, and each item takes its span of a GridBox\'s 12 columns',
            '    # where the saved page\'s markup puts it at its large breakpoint.',
            '    # Unlike that page it keeps those spans down to a 768 px window,',
            '    # then stacks every item into one column (_dash_reflow;',
            '    # dash.sthlp says so).  Between 768 and 991 px it takes the saved',
            '    # page\'s md half rows and KPI cell minimum heights, from one',
            '    # stylesheet on the grid and the saved page\'s own classes on its',
            '    # children (WP-28 E14).  Each item keeps its own toolbar, and its',
            '    # save button writes the item under its own name, as on the',
            '    # saved page (_dash_name_save).',
            '    if _dash_is_bs_layout(layout_opt):',
            '        _kpi_names = [n for n in all_names if _dash_kpi_keys(n, kpi_divs)]',
            '        grid = _dash_bs_grid(',
            '            _dash_parse_bs_layout(layout_opt, grid_names, _kpi_names,',
            '                                  figures),',
            '            lambda _n: _dash_name_save(_dash_cell(_n), _n),',
            '            kpi_names=_kpi_names)',
            '    else:',
            "        placement = {} if layout_opt.lower() in ('', 'auto') else _dash_placements(layout_opt)",
            '        placement = {k: v for k, v in placement.items() if k in grid_names}',
            '        # The saved page\'s reading (_dash_grid_dims): ASCII digits, each',
            '        # clamped to 1, as the cell limit measured them.',
            '        rows_n = cols_n = 0',
            '        _dims = _dash_grid_dims(layout_opt)',
            "        if layout_opt.lower() not in ('', 'auto') and _dims:",
            '            rows_n, cols_n = _dims',
            '        if not rows_n and placement:',
            '            rows_n = max(r for r, _ in placement.values()) + 1',
            '            cols_n = max(c for _, c in placement.values()) + 1',
            '            _extra = [n for n in grid_names if n not in placement]',
            '            if _extra:',
            '                rows_n += math.ceil(len(_extra) / max(1, cols_n))',
            '        if not rows_n:',
            '            # auto, or placements of names tabs() took; a layout()',
            '            # this path cannot read was made auto by _dash_layout_check.',
            '            # The saved page\'s rule, which reads the figures\'',
            '            # proportions: this used to be ceil(sqrt(n)) alone, so',
            '            # four graphs drawn xsize(12) ysize(3) were a 2 x 2 grid',
            '            # served and one column saved.',
            '            cols_n = _dash_auto_grid_cols(len(grid_names), figures)',
            '            rows_n = math.ceil(len(grid_names) / cols_n) if cols_n > 0 else 1',
            '',
            '        if len(grid_names) > rows_n * cols_n:',
            '            rows_n = math.ceil(len(grid_names) / max(1, cols_n))',
            '',
            '        if placement:',
            '            _slots = [[None] * cols_n for _ in range(rows_n)]',
            '            _taken = set()',
            '            for _nm, (_r, _c) in placement.items():',
            '                if 0 <= _r < rows_n and 0 <= _c < cols_n:',
            '                    if _slots[_r][_c] is None:',
            '                        _slots[_r][_c] = _dash_cell(_nm)',
            '                    _taken.add(_nm)',
            '            _free = [(r, c) for r in range(rows_n) for c in range(cols_n)',
            '                     if _slots[r][c] is None]',
            '            for _nm in [n for n in grid_names if n not in _taken]:',
            '                if not _free:',
            '                    break',
            '                _r, _c = _free.pop(0)',
            '                _slots[_r][_c] = _dash_cell(_nm)',
            '            grid_rows = _slots',
            '        else:',
            '            cells = [_dash_cell(n) for n in grid_names]',
            '            while len(cells) < rows_n * cols_n:',
            '                cells.append(None)',
            '            grid_rows = [cells[i * cols_n:(i + 1) * cols_n] for i in range(rows_n)]',
            '',
            "        # The grid's one save button writes the whole grid to",
            "        # dashboard.png, through the helper the saved grid uses.",
            "        grid = _dash_one_toolbar(_dash_name_save(_dash_reflow(_dash_tool_order(gridplot(grid_rows, sizing_mode='stretch_width')))))",
            '',
            '    # A tab strip sits above whatever grid is left.  An empty grid -- every',
            '    # element tabbed -- would otherwise contribute a blank row.',
            '    if tabs_widget is not None:',
            "        content = (column(tabs_widget, grid, sizing_mode='stretch_width')",
            '                   if grid_names else tabs_widget)',
            '    else:',
            '        content = grid',
            '',
            '    if filter_widgets:',
            "        if filter_position == 'left':",
            '            # The plain-path equivalent of the Bootstrap sidebar: a',
            '            # fixed-width column beside the content, exactly as the',
            '            # standalone renderer builds it.',
            '            # A fixed width and the height of its widgets, with no',
            '            # sizing mode that asks for a height (W-1005, BUGS.md).',
            "            sidebar = column(*filter_widgets, width=_SIDEBAR_WIDTH_PX,",
            "                             width_policy='fixed', height_policy='auto')",
            "            layout = _dash_reflow(row(sidebar, content, sizing_mode='stretch_width'))",
            '        else:',
            "            filter_bar = _dash_reflow(row(filter_widgets, sizing_mode='stretch_width'), stack=False)",
            "            layout = column(filter_bar, content, sizing_mode='stretch_width')",
            '    else:',
            '        layout = content',
            '',
            '    if title_text or subtitle_text:',
            "        # The same two classed Divs the saved renderer builds, with",
            "        # the scheme's CSS attached to them.",
            "        layout = column(*_dash_header_models(title_text, subtitle_text,",
            "                                             _dash_cur_scheme().css_block()),",
            "                        layout, sizing_mode='stretch_width')",
            '',
            "    # The whole dashboard as one PNG or SVG (WP-31 H2x); under",
            "    # layout(bs) a KPI card is an item of its own (D-53f).",
            "    _dash_add_composites([layout], kpis=not _dash_is_bs_layout(layout_opt))",
            '    doc.add_root(layout)',
            "    # The stacked view of every by() grid (WP-30 P1.15c).",
            "    _walk = _dash_walked([layout])",
            "    _by_hooks = (_dash_by_stack_hooks(_walk)",
            "                 + _dash_arrow_head_hooks(_walk))",
            "    # WP-31 H1: the served app logs a script error server-side;",
            "    # S53/S54 append their document_ready hooks to this list.",
            "    _err_hooks = []",
            "    # WP-31 H2x: the print layout's stylesheet and hook.",
            "    _print_css, _print_hook = _dash_print_models([layout])",
            "    _hooks = [*_by_hooks, *_err_hooks]",
            "    _hooks += [_print_hook]",
            "    # WP-31 K6: the tab strips' keyboard and slider names scripts.",
            "    _hooks += (_dash_tabs_keys_hook(_walk)",
            "               + _dash_slider_names_hook(_walk))",
            "    # S3 batch 3 (D83): the legend title's PNG paint.",
            "    _hooks += _dash_legend_title_png_hook(_walk)",
            "    # S3 batch 15: a by() graph's PNG with every ink the page shows.",
            "    _hooks += _dash_by_png_hook(_walk)",
            "    # S3 batch 17: a right-hand y title read upward, twoway's place.",
            "    _hooks += _dash_axis_title_up_hook(_walk)",
            "    if _hooks:",
            "        doc.js_on_event('document_ready', *_hooks)",
            "    doc.title = title_text or 'dash'",
            "    # ---- The idle close (WP-30 P1.31a) ----",
            "    # Only a served session: its document is cleared, says why,",
            "    # and frees its slot.",
            "    if getattr(doc, 'session_context', None) is not None and _DASH_STATE.idle > 0:",
            "        def _dash_idle_check():",
            "            if not _dash_idle_due(_dash_last[0], _time.monotonic(), _DASH_STATE.idle):",
            "                return",
            "            for _dcb in list(doc.session_callbacks):",
            "                try:",
            "                    doc.callbacks.remove_session_callback(_dcb)",
            "                except (KeyError, ValueError):",
            "                    pass",
            "            _dash_worker_forget(None)",
            "            doc.clear()",
            "            doc.add_root(Div(text=_DASH_IDLE_HTML % int(_DASH_STATE.idle)))",
            "            _dash_session_release(_DASH_STATE, getattr(doc.session_context, 'id', None))",
            "        doc.add_periodic_callback(_dash_idle_check, _DASH_IDLE_CHECK_MS)",
            "",
            "",
        ]

        # ----------------------------------------------------------------
        # 5. __main__ block
        # ----------------------------------------------------------------
        lines += [
            "# ----------------------------------------------------------------",
            "# Attach the document.",
            "#",
            "# This used to live ONLY inside `if __name__ == \"__main__\"`, and",
            "# nothing here called curdoc().  Bokeh's CodeRunner executes an app",
            "# script under a synthetic module name (bokeh_app_<uuid>), so that",
            "# guard is never satisfied and nothing attached the document.",
            "# Measured under `bokeh serve app.py`: docs_json was literally {},",
            "# zero roots, the title absent and /health 404 -- an entirely blank",
            "# page from the only workflow dash documents.  `python app.py`",
            "# worked, and nothing tells a user to run it that way.",
            "#",
            "# curdoc() under `bokeh serve` is the per-session document Bokeh",
            "# has already created.  Run as a plain script it is a throwaway",
            "# document nothing serves, so the __main__ launcher below still",
            "# builds its own Server and is unaffected.",
            "_port = %d" % port,
            "",
            "# WP-29 P0.12a: Tornado's logs never carry a query string (the",
            "# key travels in ?token=).  Idempotent; under bokeh serve, which",
            "# runs this module afresh per session, the only hook there is.",
            "if not _DASH_TRIAL:",
            "    _dash_install_access_log_redaction()",
            "",
            "# WP-30 P1.30 (M9): the bokeh this app runs under, checked at start.",
            "# Below dash's floor it stops (python app.py: exit status 1, one line;",
            "# bokeh serve: every session refused); above the verified window it",
            "# notes once per process (the note hook's holder) and serves on.",
            "_dash_bk_refuse, _dash_bk_note = _dash_bokeh_check()",
            "if _dash_bk_refuse:",
            "    raise (SystemExit if __name__ == '__main__' else RuntimeError)(_dash_bk_refuse)",
            "if _dash_bk_note and not _DASH_TRIAL:",
            "    warnings.warn(_dash_bk_note, UserWarning)",
            "",
            "# WP-30 P1.30 (A109, Q-41.1): bokeh serve runs this module for each",
            "# session before its websocket connects, so the page template is",
            "# checked and the origin check made exact here too (idempotent).",
            "if __name__ != '__main__':",
            "    _dash_check_served_template()",
            "    _dash_harden_origin_check()",
            "",
            "# A bokeh serve session: the process serves (WP-32).",
            "if __name__ != '__main__' and not _DASH_TRIAL and \\",
            "        getattr(curdoc(), 'session_context', None) is not None:",
            "    _dash_lock_library_warnings()",
            "if __name__ != '__main__':",
            "    make_document(curdoc())",
            "",
            "",
            "# ---- The build off the event loop (WP-32) ----",
            "# Builds a served session's document on a build thread, in the",
            "# hook Bokeh awaits before the session exists.  Two at a time.",
            "_DASH_BUILD_THREADS = 2",
            "# (No import line here: the missing-constant pass inserts after the last.)",
            "_DASH_BUILDS = __import__('weakref').WeakKeyDictionary()",
            "",
            "",
            "def _dash_build_pool():",
            "    \"\"\"The process's build threads (named dash-build), made once.\"\"\"",
            "    _p = getattr(_DASH_STATE, 'build_pool', None)",
            "    if _p is None:",
            "        import concurrent.futures as _cf",
            "        _p = _DASH_STATE.build_pool = _cf.ThreadPoolExecutor(",
            "            max_workers=_DASH_BUILD_THREADS, thread_name_prefix='dash-build')",
            "    return _p",
            "",
            "",
            "def _dash_build_off_loop(doc):",
            "    \"\"\"A build thread: make_document(doc) drawn with a mapper and a",
            "    scheme of this thread's own (_DASH_CTX), so the module's, which the",
            "    loop's moves copy, are never swapped mid-build.  True, or the",
            "    exception the build raised.\"\"\"",
            "    _DASH_CTX.mapper = _dash_plan_mapper(_DASH_MAPPER, _DASH_SCHEME)",
            "    _DASH_CTX.scheme = _DASH_SCHEME",
            "    try:",
            "        make_document(doc)",
            "        return True",
            "    except Exception as _dash_e:",
            "        return _dash_e",
            "    finally:",
            "        _DASH_CTX.mapper = _DASH_CTX.scheme = None",
            "",
            "",
            "class _DashBuildHandler(FunctionHandler):",
            "    \"\"\"python app.py's handler (WP-32): on_session_created, which Bokeh",
            "    awaits before the session exists and while it alone holds the",
            "    document, builds it on a build thread; modify_document then has",
            "    nothing left to do.  A build that failed is logged; one that never",
            "    ran is made inline, as FunctionHandler makes it.\"\"\"",
            "",
            "    async def on_session_created(self, session_context):",
            "        await super().on_session_created(session_context)",
            "        import asyncio as _aio",
            "        _loop = _aio.get_running_loop()",
            "",
            "        async def _build(doc):",
            "            _DASH_BUILDS[doc] = await _loop.run_in_executor(",
            "                _dash_build_pool(), _dash_build_off_loop, doc)",
            "        await session_context.with_locked_document(_build)",
            "",
            "    def modify_document(self, doc):",
            "        _r = _DASH_BUILDS.pop(doc, None)",
            "        if _r is True:",
            "            return",
            "        if _r is not None:",
            "            logging.getLogger('dash').error(",
            "                'dash: a session could not be built', exc_info=_r)",
            "            return",
            "        super().modify_document(doc)",
            "",
            "",
            "def _dash_server_app(port=None, address=None, origins=None, token=None):",
            "    \"\"\"Build the Server used by the `python app.py` launcher.",
            "",
            "    allow_websocket_origin used to be the single literal",
            "    localhost:<port>, so reaching the app as 127.0.0.1 or from",
            "    another machine got a blank page with no way to widen it.",
            "    Both spellings of loopback are accepted by default and",
            "    --allow-websocket-origin adds more.",
            "",
            "    WP-29 P0.12a: every Server it builds has Gate A, the key's",
            "    AuthProvider, and the key it uses is the global",
            "    _DASH_SERVE_TOKEN, the one Gate B reads (A5).  With no key",
            "    given, installed or in the environment, it makes one, installs",
            "    it for both gates and announces its link file before any",
            "    session (ratified 01oct2026); when no file can be written it",
            "    prints the link once after a warning and serves on (round 2,",
            "    K-9).  An address no link can name stops the Server and",
            "    raises RuntimeError.",
            "    \"\"\"",
            "    _p = int(port or _port)",
            "    global _DASH_SERVE_TOKEN, _DASH_LINK_DIR",
            "    if token is not None and not _dash_token_valid(token):",
            "        raise ValueError('dash: the key given to _dash_server_app is not 32 to 128 of A-Z a-z 0-9 _ -')",
            "    _dash_made = not (token or _DASH_SERVE_TOKEN or _dash_env_token())",
            "    _DASH_SERVE_TOKEN = token or _DASH_SERVE_TOKEN or _dash_env_token() or _dash_new_token()",
            "    _origins = [f'localhost:{_p}', f'127.0.0.1:{_p}']",
            "    for _o in (origins or []):",
            "        if _o and _o not in _origins:",
            "            _origins.append(_o)",
            "    # Bind loopback unless the operator asks otherwise.",
            "    # Passing no address at all makes Bokeh listen on every",
            "    # interface -- measured as ('0.0.0.0', port) and",
            "    # ('::', port) -- so `dash serve' on a laptop served the",
            "    # whole embedded dataset to the local network. The only",
            "    # gate was allow_websocket_origin, which filters a header",
            "    # the CLIENT supplies: a client that omits Origin, or",
            "    # forges localhost:<port>, completed the handshake.",
            "    # --address 0.0.0.0 still opens it deliberately.",
            "    _kw = {'address': address or '127.0.0.1'}",
            "    # Every response carries _DASH_SECURITY_HEADERS (WP-20): the",
            "    # page's policy again, now with frame-ancestors 'none', which a",
            "    # <meta> cannot carry, and nosniff, DENY and no-referrer.",
            "    # Server hands transforms= through BokehTornado to Tornado's",
            "    # Application, which then adds none of its own;",
            "    # _dash_server_transforms puts back what it would have added",
            "    # (GZipContentEncoding, were compress_response set; it is not).",
            "    # `bokeh serve app.py' runs no launcher and gives an app script",
            "    # no way to reach its Tornado application, so there only the",
            "    # page's <meta> policy applies.",
            "    _kw['transforms'] = _dash_server_transforms(_kw)",
            "    # nosniff makes a browser refuse a script or stylesheet served",
            "    # under any other type, and Tornado types /static by mimetypes,",
            "    # which on Windows reads the registry, where .js is sometimes",
            "    # text/plain: BokehJS would be refused and the page left blank.",
            "    import mimetypes as _mimetypes",
            "    _mimetypes.add_type('text/javascript', '.js')",
            "    _mimetypes.add_type('text/css', '.css')",
            "    # Bokeh before 3.9 matched a websocket origin by its first",
            "    # labels only: localhost.evil.example was admitted as",
            "    # localhost and 127.0.0.1.nip.io as 127.0.0.1 (measured",
            "    # 24sep2026 under bokeh 3.8.0, which Stata's Python ships).",
            "    if _dash_harden_origin_check():",
            "        print('dash: this Bokeh admits a websocket origin that '",
            "              'only begins with an allowed host; dash checks '",
            "              'each websocket origin label for label instead.',",
            "              flush=True)",
            "    # WP-30 P1.30 (A109): no server for a page without its policy.",
            "    _dash_check_served_template()",
            "    _dash_srv = Server(",
            "        {'/': Application(_DashBuildHandler(make_document))},",
            "        port=_p,",
            "        allow_websocket_origin=_origins,",
            "        num_procs=1,",
            "        extra_patterns=[('/health', _HealthHandler)],",
            "        # WP-30 P1.31a: the key first, then the open-session cap;",
            "        # and Bokeh's unused-session lifetimes, set explicitly.",
            "        auth_provider=_dash_cap_auth(_dash_token_auth(_DASH_SERVE_TOKEN), _DASH_STATE),",
            "        unused_session_lifetime_milliseconds=_DASH_UNUSED_SESSION_MS,",
            "        check_unused_sessions_milliseconds=_DASH_CHECK_UNUSED_MS,",
            "        **_kw",
            "    )",
            "    if _dash_made:",
            "        try:",
            "            _dash_link_url = _dash_tokenized_url(_p, _DASH_SERVE_TOKEN, address)",
            "        except ValueError:",
            "            _dash_srv.stop()",
            "            raise RuntimeError('dash: the dashboard\\'s key was made but no link can name the address ' + repr(address) + '; set DASH_SERVE_TOKEN or pass --token-stdin to choose the key')",
            "        _DASH_LINK_DIR = _dash_announce_key(_dash_link_url)",
            "    return _dash_srv",
            "",
            "",
            "if __name__ == '__main__':",
            "    # Run as a script, this app serves ITSELF, which is how",
            "    # /health exists at all: `bokeh serve' owns its Tornado",
            "    # application and gives an app script no supported way to add",
            "    # a route, so an app served that way has a working dashboard",
            "    # and no health endpoint.  Project rule 17 asks for one, so",
            "    # this is the launcher dash points users at.",
            "    _p = _dash_arg_parser()",
            "    _a = _p.parse_args()",
            "    # WP-31 I4: numpy or pandas below dash_setup's minimum, said",
            "    # once; dash serve's child (--parent-watch) leaves it to Stata,",
            "    # which said it when it loaded the renderer.",
            "    if not _a.parent_watch:",
            "        _dash_hand_run_note()",
            "    # WP-31 H4 (D-55b): this app serves BokehJS from its own",
            "    # /static (mode server); BOKEH_RESOURCES=cdn made the page ask a",
            "    # CDN the policy refuses, and it was blank with nothing said.",
            "    # Refused, not overridden, before anything is built.",
            "    _dash_res = os.environ.get('BOKEH_RESOURCES', '')",
            "    if _dash_res not in ('', 'server', 'inline'):",
            "        print(\"dash: BOKEH_RESOURCES is set to '%s'; this app serves \"",
            "              \"Bokeh from itself (mode server) and cannot run with \"",
            "              \"another resource mode. Unset it and start again.\"",
            "              % _dash_display(_dash_res, 40), flush=True)",
            "        _sys.exit(2)",
            "    if _a.trust_xff:",
            "        _TRUST_FORWARDED_FOR = True",
            "    # WP-30 P1.31a: warm up before the server exists -- the data",
            "    # decoded and the slow fits memoised -- saying so first, so a",
            "    # long start is not read as a failure.  Its notes reach the",
            "    # note hook as a first session's would (IR-10).  Before the",
            "    # limits are applied, so it spends no session's budget.",
            "    _dash_w_spec, _dash_w_df, _ = _dash_shared_payload(",
            "        _DASH_STATE, _SPEC_B64, _DATA_B64, _load_spec_and_data)",
            "    _dash_w_est = sorted({str(_l.get('type')) for _g in (_dash_w_spec.get('graphs') or [])",
            "                          if isinstance(_g, dict) for _l in (_g.get('plots') or [])",
            "                          if isinstance(_l, dict) and _l.get('type') in",
            "                          ('lowess', 'lpoly', 'lpolyci', 'fpfit', 'fpfitci', 'kdensity')})",
            "    print('preparing the dashboard (%d rows, %s)' % (len(_dash_w_df),",
            "          ', '.join(_dash_w_est) or 'no estimators'), flush=True)",
            "    del _dash_w_spec, _dash_w_df",
            "    try:",
            "        from bokeh.document import Document as _DashDocument",
            "        make_document(_DashDocument())",
            "    except Exception as _e:",
            "        print('dash: the warm-up could not draw this dashboard (%s); '",
            "              'sessions may fail the same way.' % type(_e).__name__,",
            "              flush=True)",
            "    # Before the server starts, so no session is ever admitted",
            "    # under limits other than the ones asked for.",
            "    _dash_apply_limits(_a)",
            "    # WP-30 P1.31a: checked again, as the limits are.",
            "    _DASH_STATE.cap = _dash_session_cap_value(_a.max_sessions)",
            "    _DASH_STATE.idle = _dash_minutes_value(_a.idle_timeout)",
            "    # argparse applies type= to a value given on the command",
            "    # line, never to a non-string default -- so an embedded",
            "    # build_options['port'] out of range (read with int() alone",
            "    # by ServerAppBuilder.build, GAPS2 F1) reached this default",
            "    # untouched.  This is the second check for exactly that case.",
            "    try:",
            "        _port = _dash_port_value(_a.port)",
            "    except _argparse.ArgumentTypeError as _e:",
            "        _p.error(str(_e))",
            "    # WP-29 P0.12a: the key, before any server exists -- the",
            "    # --token-stdin line (dash serve), else DASH_SERVE_TOKEN, else",
            "    # none, and _dash_server_app makes one.  A supplied key of any",
            "    # other form stops the app (exit status 2) without its value.",
            "    _dash_install_access_log_redaction()",
            "    try:",
            "        _DASH_SERVE_TOKEN = _dash_resolve_token(_a)",
            "    except ValueError as _e:",
            "        _p.error(str(_e))",
            "    # BOKEH_ALLOW_WS_ORIGIN, when set, REPLACES the websocket",
            "    # origins this launcher admits: Bokeh's handler reads it at",
            "    # every handshake and uses it instead of the list passed to",
            "    # Server (bokeh/server/views/ws.py, check_origin).  It is the",
            "    # operator's to set (WP-20), and it is verified here, at start",
            "    # (CLAUDE.md rule 15): measured 24sep2026, set to another host",
            "    # it left the page at the address printed below blank, and set",
            "    # to * it let any web site open a session -- with nothing said.",
            "    # Tornado 6.6 admits that page unasked (same origin), and the",
            "    # second line says so.",
            "    # Flushed: a server stopped by a signal writes no buffer.",
            "    _dash_env_origins = ''.join(",
            "        _c for _c in os.environ.get('BOKEH_ALLOW_WS_ORIGIN', '')",
            "        if _c.isprintable()).strip()",
            "    if _dash_env_origins:",
            "        print('dash: BOKEH_ALLOW_WS_ORIGIN is set, so Bokeh admits '",
            "              'websocket origins from it instead of this app\\'s '",
            "              'list (localhost and 127.0.0.1 on this port, and '",
            "              '--allow-websocket-origin): ' + _dash_env_origins,",
            "              flush=True)",
            "        if _dash_tornado_admits_same_origin():",
            "            import tornado as _dash_tornado",
            "            print(_DASH_SAME_ORIGIN_NOTE % _dash_tornado.version,",
            "                  flush=True)",
            "        if any('*' in _o for _o in _dash_env_origins.split(',')):",
            "            print('dash: WARNING -- it holds *, so the websocket '",
            "                  'origin check admits every web site; only the '",
            "                  'dashboard\\'s key, in its link, still keeps other '",
            "                  'pages out.  Unset BOKEH_ALLOW_WS_ORIGIN to admit '",
            "                  'only this app\\'s list.', flush=True)",
            "    try:",
            "        # WP-32: this process serves; the library's catch_warnings",
            "        # blocks are serialised with dash's own.",
            "        _dash_lock_library_warnings()",
            "        _server = _dash_server_app(port=_port, address=_a.address,",
            "                                   origins=_a.origins,",
            "                                   token=_DASH_SERVE_TOKEN)",
            "    except RuntimeError as _e:",
            "        _p.error(str(_e))",
            "    # WP-29 P0.13 F2: under dash serve, stop with the Stata that",
            "    # started this server, however it ends (_dash_watch_parent).",
            "    if _a.parent_watch:",
            "        _dash_watch_parent(_server.io_loop)",
            "    _server.start()",
            "    # A browser opens only when asked.  It used to open",
            "    # unconditionally, so every scripted or batch run took over the",
            "    # user's screen.",
            "    # WP-29 P0.12a: it opens the 127.0.0.1 link with the key, never",
            "    # on a command line; its 0600 redirect page is removed after a",
            "    # minute and at stop.",
            "    import shutil as _shutil",
            "    _dash_url = _dash_tokenized_url(_port, _DASH_SERVE_TOKEN, _a.address)",
            "    _dash_base = _dash_url.split('?', 1)[0]",
            "    _dash_open_dir = None",
            "    if _a.show:",
            "        _dash_open_dir = _dash_open_tokenized(_dash_url)",
            "        if _dash_open_dir:",
            "            _server.io_loop.call_later(_DASH_REDIRECT_TTL_S, _shutil.rmtree, _dash_open_dir, True)",
            "    if _a.timeout > 0:",
            "        _server.io_loop.call_later(_a.timeout * 60,",
            "                                   _server.io_loop.stop)",
            "    # Flushed: the launcher erases the app file only once this",
            "    # banner and /health have both reached it (WP-29 P0.13 F2).",
            "    # WP-29 P0.12a: the address without the key; a key the app made",
            "    # has its link in the file _dash_server_app named.",
            "    print(f'Bokeh Server running at {_dash_base} -- the dashboard opens only through the link that holds its key.', flush=True)",
            "    print(f'Health check:  {_dash_base}health', flush=True)",
            "    print(f'Session limits per minute: {_a.sessions_per_client} per '",
            "          f'client, {_a.new_clients_per_minute} new clients, '",
            "          f'{_a.sessions_per_minute} in all.', flush=True)",
            "    print(f'Sessions open at once: {_DASH_STATE.cap}; idle sessions '",
            "          f'close after {_DASH_STATE.idle} minutes (0 = never).', flush=True)",
            "    print('Stops when the program that started it ends.'",
            "          if _a.parent_watch else 'Press Ctrl+C to stop.',",
            "          flush=True)",
            "    # WP-29 P0.13 F4: interrupted under dash serve, exit 130, which",
            "    # the launcher reads as Break (r(1)), not as a timeout.",
            "    _dash_int = False",
            "    try:",
            "        _server.io_loop.start()",
            "    except KeyboardInterrupt:",
            "        _dash_int = True",
            "    finally:",
            "        _server.stop()",
            "        if _dash_open_dir:",
            "            _shutil.rmtree(_dash_open_dir, True)",
            "        if _DASH_LINK_DIR:",
            "            _shutil.rmtree(_DASH_LINK_DIR, True)",
            "        print('Server stopped.', flush=True)",
            "    if _dash_int and _a.parent_watch:",
            "        raise SystemExit(130)",
        ]

        lines = self._supply_missing_constants(lines)
        return "\n".join(lines) + "\n"

    @staticmethod
    def _supply_missing_constants(lines: "list[str]") -> "list[str]":
        """Define any module constant the generated app refers to but lacks.

        The app is assembled from many separate blocks of emitted text, and a
        block that uses one of this module's UPPERCASE constants has no way to
        say so.  Two landed at once -- lpoly's old rule-of-thumb constant (gone
        since WP-29 P0.7) and ``_FP_POWERS`` --
        each raising ``NameError`` at import of the generated file, which is
        the worst place to find out.

        Scanned rather than listed, so the next one cannot repeat it.  Only
        values whose ``repr`` round-trips through ``ast.literal_eval`` are
        written; anything else (``_KERNELS`` holds lambdas) is left to the
        block that copies its source.

        Args:
            lines: The assembled source, one line each.

        Returns:
            The same lines, with any missing definitions inserted after the
            imports.
        """
        import sys as _sys_sup

        used, assigned = _dash_scan_constants(lines)
        mod = _sys_sup.modules[__name__]

        missing = []
        for name in sorted(used - assigned):
            val = getattr(mod, name, None)
            if val is None:
                continue
            text = _dash_literal_text(val)
            if text is None:
                continue
            missing.append("%s = %s" % (name, text))
        if not missing:
            return lines

        last_import = [i for i, line in enumerate(lines)
                       if line.startswith(("import ", "from "))][-1]
        out = list(lines)
        out[last_import + 1:last_import + 1] = (
            ["", "# Constants the copied helpers refer to."] + missing + [""])
        return out


def _dash_port_value(value):
    """argparse ``type=`` / validator for ``--port``: an integer from 1024
    to 65535, written in ASCII digits only.

    Not ``int()`` alone -- which also accepts non-ASCII digits ("٥٠٠٦")
    and Python's ``_`` digit grouping ("5_006") -- and not ``str.isdigit()``,
    which is true of non-ASCII digits too.  Used as the CLI's ``type=``, in
    ``main()``, for a ``build_options`` port, and copied into the generated
    app for its own ``--port`` (GAPS2 F1; a port outside this range used to
    be clamped to it instead of refused, so ``--port 80`` served on 1024).
    """
    s = str(value).strip()
    _digits = s != "" and all(c in "0123456789" for c in s)
    n = int(s) if _digits else None
    if n is None or not 1024 <= n <= 65535:
        import argparse as _ap
        raise _ap.ArgumentTypeError(
            "--port must be an integer from 1024 to 65535 (got: %r)"
            % (s[:40],))
    return n


def _dash_watch_parent(io_loop, fd=None, grace=5.0, _exit=None):
    """Stop the served app when the program that started it ends (WP-29
    P0.13 F2).

    Measured at 7421d3d: a SIGKILL or SIGTERM of Stata left the app
    answering /health with ppid 1, holding its port, beside the data (t3,
    t4).  ``dash serve`` starts the app with a pipe on its stdin
    (``--parent-watch``) that only Stata's process holds; the OS closes it
    however Stata ends.  A daemon thread reads that pipe (fd 0, after the
    app's own frame, which the bootstrap consumed exactly) and discards
    every byte; at end of file it asks the loop to stop through Tornado's
    one thread-safe call, ``add_callback``, and starts a daemon timer that
    exits the process after *grace* seconds, a backstop for a loop stuck in
    a recompute (the u12 p6 prototype: /health stopped within one 0.1 s
    poll after a SIGKILL of the parent, and a graceful close gave rc 0
    after 0.08 s).  With no stdin it prints one line and returns None.
    Copied into the generated app (R-3)."""
    import os
    import sys
    import threading

    if fd is None:
        try:
            if sys.stdin is None:
                raise ValueError("no standard input")
            fd = sys.stdin.fileno()
        except (AttributeError, ValueError, OSError):
            print("dash: no standard input to watch; the server will not "
                  "stop with the program that started it.", flush=True)
            return None

    def _watch():
        while True:
            try:
                b = os.read(fd, 4096)
            except OSError:
                break
            if not b:
                break
        io_loop.add_callback(io_loop.stop)
        t = threading.Timer(grace, _exit or os._exit, (0,))
        t.daemon = True
        t.start()

    th = threading.Thread(target=_watch, name="dash-parent-watch",
                          daemon=True)
    th.start()
    return th


def _dash_held_on_failure(spec_path):
    """Print the one-line form's held notes of every graph whose figure
    never printed them, when the render fails first (D80 batch 18).

    dash.ado hands the notes it read from the command to the renderer
    (each graph's ``held_notes``), which prints them as a figure is
    released (:func:`_dash_note_release`, which records the graph in
    ``_DASH_NOTE_PLACE.released``).  A failure before that -- the spec,
    the data, the sources -- would lose them: they are printed here, each
    graph's sorted by key as the first panel would print them, before the
    failure is reported, and dash.ado told (its ``dash__pn_said``).  A spec
    that cannot be read prints nothing here; dash.ado prints them then."""
    import json
    try:
        with open(spec_path, encoding="utf-8") as fh:
            spec = json.load(fh)
    except (OSError, ValueError, TypeError):
        return
    graphs = spec.get("graphs") if isinstance(spec, dict) else None
    if not isinstance(graphs, list):
        return
    done = getattr(_DASH_NOTE_PLACE, "released", None)
    done = done if isinstance(done, set) else set()
    _DASH_NOTE_PLACE.held = None
    for attr in ("panel", "plot", "y", "order"):
        setattr(_DASH_NOTE_PLACE, attr, None)
    for g in graphs:
        if not isinstance(g, dict) or not g.get("held_notes"):
            continue
        go = g.get("graph_options")
        name = str((go if isinstance(go, dict) else {}).get("name", "")
                   or "")
        if name in done:
            continue
        _dash_note_hold()
        _dash_note_release(g)


# ---------------------------------------------------------------------------
# Launch from the open file (WP-29 P0.12b, section 08 R-9; ratified
# 01oct2026, round 2, answer B).  Launcher-only: none of these is copied
# into the generated app (R-3).
#
# Measured (section 08, §3b): `python app.py' ran an app.py swapped in
# after dash had written it (A: rc 3, "EVIL RAN"), and imported a
# linecache.py planted beside it (C); `python -c' imports one planted in the
# working folder at start-up (F).  So dash never starts its app by name: it
# reads the app.py main() wrote through a descriptor it opened and checked,
# and hands those bytes to `python -P -c _DASH_BOOT' on the child's stdin.
# The child never opens a path, and -P keeps both folders off sys.path
# (B, D, F with -P, G).  An anti-hijack guard (R-8): every refusal is a
# _DashUnsafePath, r(7102).
# ---------------------------------------------------------------------------

#: The bootstrap ``python -P -c`` runs (R-9 item 2): it reads one frame,
#: ``DASHAPP1 <n> <sha256>`` and a newline, then exactly *n* bytes, from
#: fd 0 with ``os.read`` only (so whatever follows the frame -- S13's key
#: line, F2's watch -- is left on stdin, §3b 3), checks the length and the
#: SHA-256 (a short or damaged frame exits 1 and runs nothing, §3b 5, 5b),
#: and runs the text as ``__main__`` compiled under the app's own name, so
#: tracebacks, ``__file__``, argv and exit statuses are those of ``python
#: app.py`` (§3b 1-3).  An uncaught exception is printed by the traceback
#: module below 3.13, which reads the handed-over text through linecache:
#: there the default hook read the line from disk, so the floor matrix's
#: 3.11 and 3.12 legs showed no text (WP-30 P1.33).  3.13's own hook already
#: reads linecache, and replacing it would turn an uncaught
#: KeyboardInterrupt's -SIGINT exit into 1.  It holds no double quote and
#: no backslash, so Windows' list2cmdline only wraps it in quotes, and no
#: secret (argv is visible through ``ps``).
_DASH_BOOT = "\n".join([
    "import sys",
    "if not getattr(sys.flags, 'safe_path', False) and sys.path[:1] == ['']:",
    "    del sys.path[0]",
    "def _dash_boot():",
    "    import os, hashlib, linecache, types, builtins, traceback",
    "    bad = 'dash: the app was not handed over on standard input'",
    "    nl = bytes([10])",
    "    head = b''",
    "    while not head.endswith(nl):",
    "        if len(head) >= 128:",
    "            raise SystemExit(bad)",
    "        c = os.read(0, 1)",
    "        if not c:",
    "            raise SystemExit(bad)",
    "        head += c",
    "    try:",
    "        tag, n, digest = head.decode('ascii').split()",
    "    except ValueError:",
    "        raise SystemExit(bad)",
    "    if tag != 'DASHAPP1' or not n.isdigit() or len(digest) != 64 or "
    "digest.strip('0123456789abcdef'):",
    "        raise SystemExit(bad)",
    "    left = int(n)",
    "    parts = []",
    "    while left > 0:",
    "        b = os.read(0, min(left, 1048576))",
    "        if not b:",
    "            raise SystemExit(bad)",
    "        parts.append(b)",
    "        left -= len(b)",
    "    data = b''.join(parts)",
    "    del parts",
    "    if hashlib.sha256(data).hexdigest() != digest:",
    "        raise SystemExit('dash: the app handed over on standard input "
    "was damaged')",
    "    app = sys.argv[1]",
    "    src = data.decode('utf-8')",
    "    code = compile(src, app, 'exec', dont_inherit=True)",
    "    linecache.cache[app] = (len(src), None, src.splitlines(True), app)",
    "    if sys.version_info < (3, 13):",
    "        sys.excepthook = traceback.print_exception",
    "    mod = types.ModuleType('__main__')",
    "    mod.__file__ = app",
    "    mod.__builtins__ = builtins",
    "    old = sys.modules.get('__main__')",
    "    sys.modules['__main__'] = mod",
    "    sys.argv = sys.argv[1:]",
    "    del data, src",
    "    exec(code, mod.__dict__)",
    "    return old",
    "_dash_boot()",
    ""])
assert '"' not in _DASH_BOOT and "\\" not in _DASH_BOOT


def _dash_read_verified_app(app_path, expect=None):
    """The bytes of the app ``main()`` wrote, read through a descriptor
    opened and checked here; the launcher hands exactly these to Python.

    Anti-hijack (``_DashUnsafePath``, ``dash: refused to run <path> (<why>);
    dash runs only the application it wrote.``): a link (``O_NOFOLLOW``; on
    Windows, which has none, an ``lstat`` link or reparse point is refused
    first and a swap after it is caught by the checks below), anything but a
    regular file (a FIFO opened ``O_NONBLOCK`` does not block, A3), another
    account's file, and -- with *expect*, the ``_DashWrittenApp`` main()
    returned -- another ``(st_dev, st_ino)`` (a renamed and replaced folder,
    measured §3a R9), another size, or other bytes (SHA-256).  Every check
    after the open is on the descriptor, and the path is never read twice
    (§3b B).  An OSError from the open or the read (the file is gone) is
    the launch-failure class and propagates.  ``O_NOFOLLOW``,
    ``O_NONBLOCK``, ``O_CLOEXEC`` and ``os.getuid`` are read with
    ``getattr`` (Windows, A13)."""
    why = ""
    if os.name == "nt":
        lst = os.lstat(app_path)
        if stat.S_ISLNK(lst.st_mode) or (
                getattr(lst, "st_file_attributes", 0)
                & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)):
            why = "it is a link"
    fd = None
    if not why:
        try:
            fd = os.open(app_path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                         | getattr(os, "O_NONBLOCK", 0)
                         | getattr(os, "O_CLOEXEC", 0)
                         | getattr(os, "O_BINARY", 0))
        except OSError as exc:
            if exc.errno == errno.ELOOP:
                why = "it is a link"
            elif exc.errno in (errno.ENOTDIR, errno.EMLINK):
                try:
                    if stat.S_ISLNK(os.lstat(app_path).st_mode):
                        why = "it is a link"
                except OSError:
                    pass
            if not why:
                raise
    data = b""
    if fd is not None:
        try:
            st = os.fstat(fd)
            _uid = getattr(os, "getuid", None)
            if not stat.S_ISREG(st.st_mode):
                why = "it is not a regular file"
            elif _uid is not None and st.st_uid != _uid():
                why = "it belongs to another account"
            elif expect is not None and (st.st_dev, st.st_ino) != (
                    expect.st.st_dev, expect.st.st_ino):
                why = "it was replaced after dash wrote it"
            elif expect is not None and st.st_size != expect.st.st_size:
                why = "it changed after dash wrote it"
            else:
                parts = []
                left = st.st_size
                while left > 0:
                    b = os.read(fd, min(left, 1 << 20))
                    if not b:
                        break
                    parts.append(b)
                    left -= len(b)
                if left > 0 or os.read(fd, 1):
                    why = "it changed after dash wrote it"
                data = b"".join(parts)
        finally:
            os.close(fd)
    if not why and expect is not None and \
            hashlib.sha256(data).hexdigest() != expect.sha256:
        why = "it changed after dash wrote it"
    if why:
        refusal = _DashUnsafePath(_DASH_RUN_REFUSAL % (app_path, why))
        refusal.why = why
        raise refusal
    return data


def _dash_app_frame(data):
    """One ``DASHAPP1 <n> <sha256>`` header line and the *n* bytes of
    *data*: what ``_DASH_BOOT`` reads from stdin.  Pure."""
    return ("DASHAPP1 %d %s\n" % (len(data), hashlib.sha256(data).hexdigest())
            ).encode("ascii") + data


def _dash_child_stdin(proc):
    """The binary writer of the child's stdin.  The launcher's Popen is
    ``text=True`` (its pump threads read text), so this is the text
    wrapper's ``buffer``: the frame never passes through the locale
    encoding or Windows' newline translation, either of which would break
    it.  A fake child's stdin with no ``buffer`` is used as it is."""
    return getattr(proc.stdin, "buffer", proc.stdin)


def _dash_hand_over(proc, frame):
    """Write the app's *frame* to the child's stdin and flush it; never
    close the pipe (the child reads it after the frame).  A child that
    exited first gives BrokenPipeError, which the launcher reports
    (Stata's Python ignores SIGPIPE, §3b ST2, ST4)."""
    raw = _dash_child_stdin(proc)
    raw.write(frame)
    raw.flush()


def _dash_stata_poller(sfi=None):
    """``(pollstd, (BreakError,))`` inside Stata, else ``(None, ())``.

    Measured at 7421d3d (p7): the launcher never called
    ``sfi.SFIToolkit.pollstd()``, so Break in GUI Stata could not stop
    ``dash serve`` (GAPS2 F4, H2).  Polling Stata's interface is what lets a
    pending Break be raised, as ``sfi.BreakError``.  Outside Stata (the
    renderer's command line) there is no sfi, and KeyboardInterrupt alone
    stops the launcher.  *sfi* is a stand-in module for tests."""
    if sfi is None:
        try:
            import sfi as _sfi
        except ImportError:
            return (None, ())
        sfi = _sfi
    poll = getattr(getattr(sfi, "SFIToolkit", None), "pollstd", None)
    brk = getattr(sfi, "BreakError", None)
    if poll is None or brk is None:
        return (None, ())
    return (poll, (brk,))


def _dash_stop_child(proc, grace=5.0, interrupts=(KeyboardInterrupt,)):
    """Stop the served child (WP-29 P0.13 F4): close its stdin, which its
    ``--parent-watch`` reads to end of file and stops cleanly on (0.08 s
    measured, u12 p6); wait *grace* seconds; then ``terminate`` and wait
    again; then ``kill``.  A second Break or Ctrl+C during the stop (one of
    *interrupts*) goes straight to ``kill`` (A4).  It never polls Stata
    while it stops.  Launcher-only."""
    import subprocess
    try:
        proc.stdin.close()
    except (OSError, ValueError, AttributeError):
        pass
    try:
        try:
            proc.wait(timeout=grace)
            return
        except subprocess.TimeoutExpired:
            proc.terminate()
        proc.wait(timeout=grace)
    except (subprocess.TimeoutExpired,) + tuple(interrupts):
        try:
            proc.kill()
        except OSError:
            pass
        proc.wait()


def _dash_write_link(link_dir, url):
    """Write the dashboard's link *url* where only this account can read
    it, and return ``(path, folder_made_or_None)`` (WP-29 P0.12a; launcher
    only, never copied into the app).

    In the run folder (*link_dir*, Q-2): ``link.html`` through
    ``_dash_private_write(..., exclusive=True)`` (anti-hijack: no link,
    FIFO or other account's file at the name), then checked with ``lstat``
    -- a regular file of this account with no group or other permission
    bits.  A write that is refused or fails (round 2) goes straight to a
    fresh 0700 ``dash-link-*`` folder of the system temp directory,
    through ``_dash_private_page``; so does a file that fails the check
    (K-8), which is erased first.  Without a run folder (a command-line
    ``--launch``), that fresh folder is the only one.  A disk that keeps no
    permissions anywhere gets the file anyway, with ``_dash_private_page``'s
    one note (K-8, answer 2): no location is refused for privacy.  When
    the fresh folder fails too, this prints nothing and raises, and the
    launcher prints the link once (K-9).  Threat: the key at rest readable
    by another account."""
    page = _dash_redirect_page(url)
    if link_dir is not None:
        path = os.path.join(link_dir, "link.html")
        wrote = False
        try:
            _dash_private_write(path, page, exclusive=True)
            wrote = True
        except (_DashUnsafePath, OSError):
            pass
        if wrote:
            try:
                st = os.lstat(path)
                _uid = getattr(os, "geteuid", None)
                if stat.S_ISREG(st.st_mode) and \
                        (_uid is None or st.st_uid == _uid()) and \
                        st.st_mode & 0o077 == 0:
                    return path, None
            except OSError:
                pass
            _dash_erase_quietly(path)
    d, p = _dash_private_page(page, "dash-link-", "link.html")
    return p, d


def _dash_relay_kind(line, in_traceback=False):
    """How the launcher treats one line of the served child's stderr.

    Returns ``(kind, text, in_traceback)`` (WP-30 P1.26b): ``"note"`` with
    the note's text for a ``(note:  dash: ...)`` line or one of twoway's
    two text-class notes; ``"show"`` for a traceback (its header, indented
    lines and closing exception line), an ``ERROR:``/``CRITICAL:`` line of
    bokeh's handler and Tornado's ``Uncaught exception`` line; ``"keep"``
    for anything else, the access log included.  The launcher only.
    """
    import re
    s = str(line).rstrip("\r\n")
    m = re.match(r"\(note:  (dash(?:_render| scheme| kpi| build| serve| twoway#[0-9]+)?: .*)\)$",
                 s)
    if m:
        return "note", m.group(1), False
    # WP-49 LT-25: a note in twoway's words, printed by the app without
    # dash's mark.
    m = re.match(r"\(note:  (named style .* not found in class \S+, default "
                 r"attributes used)\)$", s)
    if m:
        return "note", "dash: " + m.group(1), False
    if re.match(r"dash: .*: \(note:  (?:regress|fracpoly) could not fit "
                r"model\)$|dash scheme: \(note: scheme \S+ not found, "
                r"using s2color\)", s):
        return "note", s, False
    if s.startswith("Traceback (most recent call last):"):
        return "show", s, True
    if in_traceback:
        if s[:1] in (" ", "\t"):
            return "show", s, True
        if s:
            return "show", s, False
        return "keep", s, False
    if re.match(r"(?:ERROR|CRITICAL):|Uncaught exception ", s):
        return "show", s, False
    return "keep", s, False


#: Characters a c(python_exec) dash serve starts its app with may not
#: hold (WP-31 I3): none is needed in an interpreter's path, and each is
#: one a shell or Stata would read.
_DASH_CHILD_PY_BAD = frozenset(';|&$`<>"\'\n\r\t*?{}')


def _dash_child_python():
    """The interpreter dash serve starts its app with (WP-31 I3).

    Inside Stata, ``c(python_exec)`` -- the Python Stata is linked to, a
    venv's own bin/python under a venv link -- where ``sys.executable`` is
    the venv's base, which found the venv's packages only through the
    PYTHONPATH Stata exports.  It is taken only when it is an absolute path
    to an executable file whose name starts with "python" and that holds
    none of _DASH_CHILD_PY_BAD; otherwise ``sys.executable``, with one
    note.  Outside Stata, ``sys.executable``: the Python running this.
    """
    import sys
    exe = sys.executable
    sfi = sys.modules.get("sfi")
    if sfi is None:
        return exe
    try:
        raw = str(sfi.SFIToolkit.macroExpand("\x60c(python_exec)'") or "")
    except Exception:
        return exe
    if not raw:
        return exe
    ok = (len(raw) <= 4096 and os.path.isabs(raw)
          and not (set(raw) & _DASH_CHILD_PY_BAD)
          and os.path.basename(raw).lower().startswith("python")
          and os.path.isfile(raw) and os.access(raw, os.X_OK))
    if ok:
        return raw
    print("dash: c(python_exec) (%s) is not an absolute path to a Python "
          "dash serve can start; the app runs with %s"
          % (_dash_display(raw, 200), _dash_display(exe, 200)), flush=True)
    return exe


def _dash_launch_app(app_path, port, timeout, no_browser, *,
                      ready_seconds=30.0, prebind=True, expect=None,
                      erase_app_when_ready=False, link_dir=None, said=(),
                      max_sessions=None, idle_timeout=None):
    """Run the generated Bokeh Server app as a subprocess and block until
    it answers ``/health`` or fails, forwarding its own output as it runs.

    WP-29 P0.12b (R-9): the child runs the bytes this process read through
    a descriptor it opened and verified (``_dash_read_verified_app``;
    *expect* is the ``_DashWrittenApp`` main() returned), handed to
    ``python -P -c _DASH_BOOT <app_path>`` as one frame on its stdin
    (``_dash_hand_over``) -- never the path, so an app.py or folder swapped
    in after the check never runs, and -P keeps the app's folder and the
    working folder off ``sys.path``.  A refusal is ``_DashUnsafePath``
    (r(7102)); an app that cannot be read, or a child that cannot take it,
    is a launch failure (RuntimeError).

    WP-29 P0.13 F2: the child always gets ``--parent-watch``, and the stdin
    pipe stays open while it serves, held only by this process (Popen's
    pipes are not inheritable), so the app stops when Stata ends, however
    it ends.  The child stays in Stata's process group (A5a).  With
    *erase_app_when_ready* (``__main__`` passes it only for dash's own
    private run folder, ``_dash_private_run_of``), the app file is erased
    once /health answers AND the app's own flushed banner has been read
    (A6), so no copy of the data stays on disk while it serves.

    WP-29 P0.13 F4: inside Stata it calls sfi's ``pollstd`` before the
    prebind, on every pass of its wait and once after, outside every broad
    except (A1); Break or Ctrl+C there stops the child
    (``_dash_stop_child``: close stdin, terminate, kill) and raises
    ``_DashServeInterrupted``, as does the app's own exit 130 or -SIGINT.
    The messages name Break inside Stata and Ctrl+C outside it.

    GAPS2 F1: the old inline launch started the app with
    ``Popen(cmd).wait()`` and never read ``returncode``, so a port already
    held by another program returned rc 0 after about 1.7 seconds -- the
    child's own ``OSError: [Errno 48] Address already in use`` reached only
    its own process stderr, which nothing here read.  This raises
    ``RuntimeError`` with one line naming the port and the reason on any
    failure; the caller decides whether that reaches Stata (through the
    box TR-09.3/09.4 wires up) or the command line (``SystemExit(1)``).

    Two daemon threads drain the child's stdout and stderr as it runs --
    Bokeh logs every session to stderr, and a ``Popen`` with
    ``stdout=PIPE, stderr=PIPE`` and no reader hangs once a pipe fills.
    Only the main thread ever prints: a thread that prints under Stata's
    embedded Python is not guaranteed to reach the Results window.

    WP-29 P0.12a: each launch makes a new key (``_dash_new_token``) and
    hands it to the app as one line on the same stdin pipe, after the app
    text (``--token-stdin``; the pipe stays open, it is the parent watch),
    never in argv.  Once the server answers, the link that holds it is
    written to a 0600 ``link.html`` in *link_dir* (``_dash_write_link``)
    and only that file's path is printed; when no folder takes the file,
    the link is printed once after ``_DASH_LINK_UNWRITTEN`` and the server
    keeps serving (round 2, K-9).  Every forwarded line and the stderr tail
    are redacted (``_dash_redact_query``), and the link file is removed at
    stop.  A 429 from ``/health`` counts as answering.

    WP-30 P1.26b: the child's stderr is relayed as it serves
    (``_dash_relay_kind``).  Each dash note goes through
    ``_dash_emit_note`` once, never one in *said* (the notes the command's
    build already printed), at most 100; ERROR lines, uncaught-request
    lines and tracebacks are printed once ``/health`` has answered, within
    the 200-line budget stdout shares; every other line (the access log
    among them) is only kept.  Every line is cleaned and redacted first.
    A line relayed is never quoted again: a failed launch quotes only the
    last 20 lines that were not.
    """
    import collections
    import queue
    import re
    import signal
    import socket
    import subprocess
    import threading
    import time
    import urllib.error
    import urllib.request

    port = _dash_port_value(port)
    # WP-29 P0.12a: this launch's key, handed over stdin, never argv.
    token = _dash_new_token()
    _link_path = _link_tmp = None

    # WP-29 P0.13 F4: inside Stata, the launcher polls Stata's interface,
    # so Break (the GUI's button, Command+. or console Ctrl+C) is seen
    # while it waits -- it never was (p7: 0 pollstd calls).
    poll, brk = _dash_stata_poller()
    interrupts = (KeyboardInterrupt,) + brk
    if poll is not None:
        try:
            poll()
        except interrupts:
            print("dash: stopped by Break; no server was started.",
                  flush=True)
            raise _DashServeInterrupted("no server was started")

    if prebind:
        # The measured case (F1.5): a holder on 127.0.0.1 refuses a second
        # bind there, but a holder on 0.0.0.0 leaves 127.0.0.1 free beside
        # it on macOS -- so this checks the address the app itself binds
        # (_dash_server_app's default).  SO_REUSEADDR so a listener whose
        # last connections are in TIME_WAIT is not mistaken for "in use".
        _s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            _s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            _s.bind(("127.0.0.1", port))
        except OSError:
            _s.close()
            raise RuntimeError(
                "no server started on port %d: the port is in use" % port)
        _s.close()

    try:
        _data = _dash_read_verified_app(app_path, expect)
    except OSError as exc:
        raise RuntimeError(
            "no server started on port %d: the app could not be read (%s)"
            % (port, exc.strerror or exc))
    _frame = _dash_app_frame(_data)
    del _data

    # WP-31 I3: inside Stata, the Python Stata is linked to.
    _cmd = [_dash_child_python(), "-P", "-c", _DASH_BOOT, app_path,
            "--port", str(port)]
    if not no_browser:
        _cmd.append("--show")
    if timeout > 0:
        _cmd += ["--timeout", str(timeout)]
    # WP-30 P1.31a: the open-session cap and the idle time, as ints.
    if max_sessions is not None:
        _cmd += ["--max-sessions", str(_dash_session_cap_value(max_sessions))]
    if idle_timeout is not None:
        _cmd += ["--idle-timeout", str(_dash_minutes_value(idle_timeout))]
    _cmd.append("--parent-watch")
    # WP-29 P0.12a: the key follows the app text on stdin (L-4).
    _cmd.append("--token-stdin")

    try:
        proc = subprocess.Popen(_cmd, stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True,
                                errors="replace")
    except FileNotFoundError:
        raise RuntimeError(
            "no server started on port %d: could not launch the dashboard "
            "app (is Python available on this PATH?)" % port)

    # One queue per pipe, both drained by the main thread only: stdout is
    # printed (under the bound below); stderr is relayed (_drain_stderr,
    # WP-30 P1.26b), and only the lines it does not relay go to the deque
    # the failure message quotes (its last 20), so no line is shown twice.
    _out_q = queue.Queue()
    _err_q = queue.Queue()
    _err_dq = collections.deque(maxlen=20)

    def _pump(stream, push):
        try:
            for line in iter(stream.readline, ""):
                push(line)
        except (ValueError, OSError):
            pass

    _t_out = threading.Thread(target=_pump, args=(proc.stdout, _out_q.put),
                              daemon=True)
    _t_err = threading.Thread(target=_pump,
                              args=(proc.stderr, _err_q.put),
                              daemon=True)
    def _clean(text):
        return "".join(c for c in text if c.isprintable() or c == "\n")

    _forwarded = 0
    _banner = False

    def _drain_stdout():
        nonlocal _forwarded, _banner
        while True:
            try:
                line = _out_q.get_nowait()
            except queue.Empty:
                break
            # Before the cap: the banner counts even when not shown.
            if "Bokeh Server running at" in line:
                _banner = True
            if _forwarded >= 200:
                continue  # still drained, never printed (F-14)
            # WP-29 P0.12a: no forwarded line carries a query or the key.
            _line = _dash_redact_query(_clean(line), token).rstrip("\n")[:500]
            print(_line, flush=True)
            _forwarded += 1
            if _forwarded == 200:
                print("dash: (further app output not shown)", flush=True)

    _said_notes = {re.sub(r"^dash: note: ", "dash: ", str(t))
                   for t in (said or ())}
    _noted = set()
    _in_tb = False
    _notes_cut = False

    def _drain_stderr():
        nonlocal _forwarded, _in_tb, _notes_cut
        while True:
            try:
                line = _err_q.get_nowait()
            except queue.Empty:
                break
            text = _dash_redact_query(_clean(line), token).rstrip("\n")
            kind, body, _in_tb = _dash_relay_kind(text, _in_tb)
            if kind == "note":
                if body in _said_notes or body in _noted:
                    continue
                if len(_noted) >= 100:
                    if not _notes_cut:
                        _notes_cut = True
                        print("dash: (further app notes not shown)",
                              flush=True)
                    continue
                _noted.add(body)
                _dash_emit_note(body)
            elif kind == "show" and _ready:
                if _forwarded >= 200:
                    continue
                print(body[:500], flush=True)
                _forwarded += 1
                if _forwarded == 200:
                    print("dash: (further app output not shown)", flush=True)
            else:
                _err_dq.append(line)

    # Inside Stata the messages name Break, Ctrl+C being only console
    # Stata's Break key (F9c); outside it they keep Ctrl+C.
    if poll is not None:
        _stop_hint = "press Break (Ctrl+C in console Stata) to stop."
        _wait_hint = "(press Break, or Ctrl+C in console Stata, to stop it)."
    else:
        _stop_hint = "press Ctrl+C to stop."
        _wait_hint = "(Ctrl+C stops it)."

    _ready = False
    _erased = False
    _no_answer_shown = False
    _interrupted = False
    _handover_exc = None
    _t0 = time.monotonic()
    _next_health = _t0

    # From Popen to the final wait, one try/finally (A4): whatever ends this
    # -- Break, Ctrl+C, an error -- the child is stopped.  The pumps start
    # first, then the app is handed over (a child that writes while it reads
    # cannot fill a pipe), then the wait.  poll() runs outside every broad
    # except: sfi's BreakError is an Exception, and the /health probe's
    # `except Exception' would swallow it (A1).
    try:
        _t_out.start()
        _t_err.start()
        try:
            _dash_hand_over(proc, _frame)
        except (OSError, ValueError, AttributeError) as exc:
            _handover_exc = exc
            if proc.poll() is None:
                try:
                    proc.kill()
                except OSError:
                    pass
        del _frame
        # WP-29 P0.12a: the key line, after the app text, on the same pipe,
        # as bytes through the binary writer (L-1..L-3); the pipe stays
        # open (TD-4).  A child that cannot take it is stopped (finally).
        if _handover_exc is None:
            try:
                _raw = _dash_child_stdin(proc)
                _raw.write((token + "\n").encode("ascii"))
                _raw.flush()
            except (AttributeError, OSError, ValueError):
                raise RuntimeError("no server started on port %d: the "
                                   "dashboard's key could not be handed to "
                                   "the app" % port)
        while _handover_exc is None and proc.poll() is None:
            if poll is not None:
                poll()
            _drain_stdout()
            _drain_stderr()
            _now = time.monotonic()
            if not _ready and _now >= _next_health:
                _next_health = _now + 0.25
                _answers = False
                try:
                    urllib.request.urlopen(
                        "http://127.0.0.1:%d/health" % port, timeout=1.0)
                    _answers = True
                except urllib.error.HTTPError as _e:
                    # A /health flood answering 429 is still the server
                    # answering (A6); any other code is not (a squatter).
                    _answers = _e.code == 429
                except Exception:
                    pass
                if _answers:
                    _ready = True
                    print(
                        "dash: the server answers at http://127.0.0.1:%d/ "
                        "(health check http://127.0.0.1:%d/health); %s"
                        % (port, port, _stop_hint), flush=True)
                    # WP-29 P0.12a: the link goes to a file only this
                    # account can read, and only its path is printed.
                    _url = _dash_tokenized_url(port, token)
                    try:
                        _link_path, _link_tmp = _dash_write_link(link_dir,
                                                                 _url)
                    except (_DashUnsafePath, OSError) as _lexc:
                        # Round 2, K-9: no folder took it.  The link is
                        # printed once, after the warning, and the server
                        # keeps serving.
                        _link_path = _link_tmp = None
                        print(_DASH_LINK_UNWRITTEN % type(_lexc).__name__,
                              flush=True)
                        print(_url, flush=True)
                    else:
                        print(_DASH_LINK_SAID, flush=True)
                        print(_link_path, flush=True)
                    del _url
                else:
                    if not _no_answer_shown and \
                            _now - _t0 > ready_seconds:
                        print(
                            "dash: no answer from http://127.0.0.1:%d/"
                            "health after %d s; still waiting for the app "
                            "%s" % (port, int(ready_seconds), _wait_hint),
                            flush=True)
                        _no_answer_shown = True
            if erase_app_when_ready and _ready and _banner and not _erased:
                # The child never opens app.py (it runs the bytes handed
                # over, R-9); the rule is kept as A6 states it.
                _dash_erase_quietly(app_path)
                _erased = True
            time.sleep(0.25)
        # A Break pending when the child exited on its own.
        if _handover_exc is None and poll is not None:
            poll()
    except interrupts:
        _dash_stop_child(proc, interrupts=interrupts)
        _interrupted = True
    finally:
        try:
            if proc.poll() is None:
                _dash_stop_child(proc, interrupts=interrupts)
        finally:
            # WP-29 P0.12a: the link file goes when the server stops.
            if _link_path is not None:
                _dash_erase_quietly(_link_path)
            if _link_tmp is not None and os.path.isdir(_link_tmp):
                shutil.rmtree(_link_tmp, ignore_errors=True)

    proc.wait()
    try:
        proc.stdin.close()
    except (OSError, ValueError, AttributeError):
        pass
    _t_out.join(1)
    _t_err.join(1)
    _drain_stderr()
    _drain_stdout()

    if _handover_exc is not None:
        _reason = ("no server started on port %d: the app could not be "
                   "handed to Python (%s)" % (port, _handover_exc))
        _tail = _dash_redact_query(_clean("".join(_err_dq)), token)
        _budget = 4096 - len(_reason) - 1
        if _tail and len(_tail) > _budget > 0:
            _tail = _tail[-_budget:]
        raise RuntimeError((_reason + ("\n" + _tail if _tail else ""))[:4096])

    # Interrupted: by this launcher (Break, Ctrl+C), or the app's own
    # KeyboardInterrupt (it exits 130 under --parent-watch; -SIGINT when it
    # dies of the signal; A5b).  A timeout() expiry is 0 or -SIGTERM.
    if _interrupted or proc.returncode in (130, -signal.SIGINT):
        _said = ("dash: stopped by Break; the server has stopped."
                 if poll is not None else
                 "dash_render: interrupted; the server has stopped.")
        print(_said, flush=True)
        raise _DashServeInterrupted(_said)
    if proc.returncode in (0, -signal.SIGTERM):
        return

    _tail = _dash_redact_query(_clean("".join(_err_dq)), token)
    if any(s in _tail for s in
          ("Address already in use", "EADDRINUSE", "already in use")):
        _reason = "no server started on port %d: the port is in use" % port
    else:
        _reason = ("no server started on port %d: the app exited with "
                   "status %s" % (port, proc.returncode))
    # Cut FROM THE FRONT of the stderr tail, not the whole message: the
    # deque already keeps only the last 20 lines, and trimming the whole
    # message from the front (as a plain [:4096] slice would) can drop
    # those most-recent lines first, keeping only the reason and the
    # oldest surviving lines -- backwards from what "tail" means.
    _budget = 4096 - len(_reason) - 1
    if _tail and len(_tail) > _budget > 0:
        _tail = _tail[-_budget:]
    _msg = _reason + ("\n" + _tail if _tail else "")
    raise RuntimeError(_msg[:4096])
