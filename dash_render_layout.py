"""dash_render_layout.py -- a part of dash's renderer: the page's layout, sizes, saving and printing.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations

# Bootstrap KPI cards per row.  A design choice about legibility, not
# something derivable from the content.
_MAX_KPIS_PER_ROW = 4

# The layout(bs) grid: Bootstrap's twelve columns, the db-col-*-1..12
# classes of _DASH_GRID_CSS.  The served app draws the same rows and spans
# on a GridBox of this many columns (_dash_bs_grid).
_DASH_BS_COLUMNS = 12
# One served column.  A saved page's column is `flex:0 0 N/12; max-width;
# min-width:0' -- a fixed share of its row whatever it holds -- and this is
# the CSS grid spelling of that; a bare `1fr' is minmax(auto, 1fr), which
# lets a wide child widen its own column and narrow the rest.
_DASH_BS_TRACK = "minmax(0, 1fr)"
# A grid column narrower than this stacks its grid into one column
# (_dash_reflow): a figure's natural minimum is about 220 px, and a panel
# under this reads poorly.  In pixels.
_DASH_MIN_COLUMN_PX = 240
# The window width below which the served layout(bs) grid stacks, the
# saved layout(bs) page's own md breakpoint (the db-col-md-* classes).
_DASH_BS_STACK_BELOW_PX = 768
# The saved page's gutter: `.db-row>[class*="db-col"]' pads each cell 8px a
# side, 16px between two cells, and `.db-section' puts 16px under a row.
_DASH_BS_GUTTER_PX = 16
# The saved layout(bs) page's lg breakpoint (the db-col-lg-* classes,
# _DASH_GRID_CSS `@media(min-width:992px)`): between _DASH_BS_STACK_BELOW_PX
# and here a cell takes its md span; from here it keeps the span it was
# given (WP-28 E14).
_DASH_BS_LG_FROM_PX = 992
# A KPI card's cell keeps at least this many pixels, keyed to its span
# (_DASH_GRID_CSS's .db-cell-h-sm/-md/-lg): "lg" from a span of 12, "md"
# from 6, else "sm" (_cell_height_class).  WP-28 E14: the served grid's
# stylesheet is built from these, so the saved and served numbers cannot
# drift apart.
_DASH_KPI_CELL_MIN_PX = (("sm", 130), ("md", 150), ("lg", 170))
# Below _DASH_BS_STACK_BELOW_PX every cell -- KPI card or not -- stacks to
# the grid's full width, and a KPI card's minimum height narrows to this
# (_DASH_GRID_CSS `@media(max-width:767px)`).
_DASH_KPI_CELL_MIN_NARROW_PX = 120


def _dash_kpi_column(col, stat, varname, kind=None):
    """A KPI column as a statistic is taken of it, in both render modes.

    A date column is read in its Stata values -- days for ``%td``, ms after
    01jan1960 for ``%tc``, periods for the others, the *kind* -- as
    ``summarize`` takes every statistic of it (WP-29 P0.20): sd(date) on
    sysuse sp500 is 105.3335 days, where the epoch milliseconds dash read
    gave 9.10e+09.  A date-valued result (mean, min, max, a percentile) is
    then itself a Stata date the card writes in its picture.  ``count`` and
    ``dcount`` are unit-free and keep the milliseconds.  A date column with
    no Stata date kind is refused: no unit can be chosen for it.  ``sum``
    of dates is named, with its units.
    """
    if not pd.api.types.is_datetime64_any_dtype(col):
        return col
    s = str(stat).lower().strip()
    if s in ("count", "dcount"):
        # As floats, which hold every millisecond of Stata's range exactly
        # (under 2**53): an int64 sum wrapped silently past 9.2e18, about
        # 36,000 dates in 9999 (24sep2026).
        return (col.dropna().astype("datetime64[ms]").astype("int64")
                .astype("float64"))
    if kind not in _STATA_DATE_KINDS:
        raise ValueError(f"_dash_kpi_column: {varname!r} is a date column "
                         f"with no Stata date kind")
    if s == "sum":
        units = {"td": "days since 01jan1960",
                 "tc": "milliseconds since 01jan1960",
                 "tC": "milliseconds since 01jan1960",
                 "tw": "weeks since 1960w1", "tm": "months since 1960m1",
                 "tq": "quarters since 1960q1",
                 "th": "half-years since 1960h1", "ty": "years"}[kind]
        warnings.warn(
            f"dash: sum({varname}) adds up dates, which has no meaning. "
            f"The result is the sum of its Stata values ({units}), as "
            f"summarize reports it.",
            UserWarning,
        )
    u = _dash_date_units(col.dropna(), kind)
    return pd.Series(u[~np.isnan(u)], dtype="float64")


class DashScriptPolicyError(RuntimeError):
    """A saved page holding an inline script dash did not write (WP-30
    P1.29).

    The saved page's policy names each script Bokeh wrote by its hash;
    ``_dash_seal_saved_page`` raises this, and nothing is written, when the
    finished page holds any other inline script -- which only an escaping
    fault in dash's own HTML could put there.
    """


#: The blanks a layout() may carry: the six ASCII ones.  str.strip(),
#: str.split() and an un-flagged \s also take the ideographic and no-break
#: spaces, which Stata's layout() grammar and dash.ado's Mata count do not.
_DASH_ASCII_BLANKS = " \t\n\r\f\v"


def _dash_layout_cells(layout):
    """How many cells an explicit ``layout()`` grid asks for, or None.

    ``layout(rows cols)`` asks for rows x cols (each at least 1, as the grid
    is built); ``layout(name:row,col ...)`` for the rectangle its placements
    span, read 1-based unless an index is 0 (``_dash_placement_map``'s rule).
    An index too long to be read is taken as larger than any limit.  Every
    other layout (auto, bs, bs: ...) is None: it has no size of its own.
    ASCII digits and blanks only, as ``_dash_grid_dims`` and
    ``_dash_placement_map`` read them; dash.ado's Mata _dash_layout_cells()
    is the same rule, and test_echo_text.cscript checks the two agree.
    """
    text = str(layout or "").strip(_DASH_ASCII_BLANKS)
    huge = 10 ** 18
    m = re.fullmatch(r"(\d+)\s+(\d+)", text, re.ASCII)
    if m:
        if len(m.group(1)) > 9 or len(m.group(2)) > 9:
            return huge
        return max(1, int(m.group(1))) * max(1, int(m.group(2)))
    pairs = re.findall(r"([A-Za-z_]\w*)\s*:\s*(\d+)\s*,\s*(\d+)", text,
                       re.ASCII)
    if not pairs or re.sub(r"[A-Za-z_]\w*\s*:\s*\d+\s*,\s*\d+", "",
                           text, flags=re.ASCII).strip(_DASH_ASCII_BLANKS):
        return None
    if any(len(x) > 9 for _n, r, c in pairs for x in (r, c)):
        return huge
    cells = [(int(r), int(c)) for _n, r, c in pairs]
    if all(r > 0 and c > 0 for r, c in cells):
        cells = [(r - 1, c - 1) for r, c in cells]
    return (max(r for r, _c in cells) + 1) * (max(c for _r, c in cells) + 1)


#: The forms layout() takes, as a report names them.
_DASH_LAYOUT_FORMS = ("auto, rows cols, name:row,col placements or "
                      "bs[: name=span ...]")


def _dash_bs_layout_check(layout, text, names, shown):
    """``(layout to draw, problem or None)`` for a ``bs`` layout; see
    ``_dash_layout_check``.  The spec's reader (``_dash_parse_bs_layout``) keeps
    what it can read -- it drops an unknown name and clamps a span -- so the
    layout is kept and the problem said; a value that is neither ``bs`` nor
    ``bs: spec`` is drawn as ``bs``, as the reader drew it."""
    if re.fullmatch(r"bs", text, re.IGNORECASE):
        return layout, None
    m = re.fullmatch(r"bs\s*:\s*(.+)", text, re.IGNORECASE | re.DOTALL | re.ASCII)
    if not m:
        return "bs", (f"dash: layout({shown}) is not bs or bs: name=span "
                      f"...; it is drawn as layout(bs).")
    problems = []
    seen, repeated = set(), []
    for tok in re.split(r"[\s/]+", m.group(1)):
        if not tok:
            continue
        name, eq, span = tok.partition("=")
        if name in seen and name not in repeated:
            repeated.append(name)
        seen.add(name)
        if name not in names:
            problems.append(f"{_dash_display(name) or '(no name)'} is not a "
                            f"registered graph or KPI card")
        if eq and not (span.isascii() and span.isdigit() and len(span) <= 2
                       and 1 <= int(span) <= 12):
            problems.append(f"{_dash_display(tok)}: the span must be a whole "
                            f"number from 1 to 12 (got '{_dash_display(span)}')")
    problems += [f"{_dash_display(n)} is placed more than once; its first "
                 f"place is kept" for n in repeated]
    if not problems:
        return layout, None
    return layout, f"dash: layout({shown}): {'; '.join(problems)}."


def _dash_layout_check(layout, names, registered=None):
    """``(layout to draw, problem or None)`` for a spec's ``layout()``.

    dash.ado refuses a layout it cannot read whole, and a name its registry
    does not hold (P20-30); this is the renderer's reading of a spec that did
    not come through it, run by ``_dash_cap_spec`` so that both modes draw
    what it returns.  Measured at f2ecdd4, all in silence: layout(g1:1,1\\)
    and layout(3 4 5) were drawn as auto, and layout(nosuch:1,1) was a
    3 x 1 grid when saved -- ``_compute_grid`` sized the grid for the
    unknown name -- and 1 x 2 when served, whose reader drops it.

    A layout that is none of the forms is drawn as ``auto``.  A placement of
    a name not in *names* (the items left after the limits) is left out, and
    the layout is ``auto`` when none is left; a name not in *registered*
    (every item the spec has, before the limits; *names* when not given) is
    the problem reported -- one the graphs limit dropped has been reported
    by it.  A ``bs`` layout goes to ``_dash_bs_layout_check``.  Readings are
    ASCII, as ``_dash_grid_dims`` and ``_dash_placement_map`` read.
    """
    registered = set(names) if registered is None else set(registered)
    text = str(layout or "").strip(_DASH_ASCII_BLANKS)
    if text == "" or text.lower() == "auto":
        return layout, None
    shown = _dash_display(str(layout))
    if _dash_is_bs_layout(text):
        return _dash_bs_layout_check(layout, text, registered, shown)
    if re.fullmatch(r"\d+\s+\d+", text, re.ASCII):
        return layout, None
    pairs = re.findall(r"([A-Za-z_]\w*)\s*:\s*(\d+)\s*,\s*(\d+)", text,
                       re.ASCII)
    if not pairs or re.sub(r"[A-Za-z_]\w*\s*:\s*\d+\s*,\s*\d+", "", text,
                           flags=re.ASCII).strip(_DASH_ASCII_BLANKS):
        return "auto", (f"dash: layout({shown}) is not "
                        f"{_DASH_LAYOUT_FORMS}; it is drawn as "
                        f"layout(auto).")
    # A name placed twice kept its LAST place (a dict), without a word;
    # the first is kept now, as the bs reader keeps it.
    firsts, taken, repeated = [], set(), []
    for n, r, c in pairs:
        if n in taken:
            if n not in repeated:
                repeated.append(n)
            continue
        taken.add(n)
        firsts.append((n, r, c))
    # Two names in one cell: the served grid drew the second and the saved
    # one the second too, and the first vanished without a word (WP-31
    # D14).  The first keeps the cell in both; dash.ado refuses it.
    owner, collided = {}, []
    for n, r, c in firsts:
        if n not in names:
            continue
        # Compared as digits less leading zeros: an index may be longer
        # than int() reads.
        cell = (r.lstrip("0") or "0", c.lstrip("0") or "0")
        if cell in owner:
            collided.append((owner[cell], n, f"{cell[0]},{cell[1]}"))
        else:
            owner[cell] = n
    lost = {b for _a, b, _rc in collided}
    if not repeated and not collided and all(n in names
                                             for n, _r, _c in firsts):
        return layout, None
    kept = " ".join(f"{n}:{r},{c}" for n, r, c in firsts
                    if n in names and n not in lost)
    unknown = list(dict.fromkeys(n for n, _r, _c in firsts
                                 if n not in registered))
    problems = [f"{_dash_display(n)} is placed more than once, so its first "
                f"place is kept" for n in repeated]
    problems += [f"{_dash_display(a)} and {_dash_display(b)} are placed in "
                 f"the same cell {rc}, so {_dash_display(b)} is drawn in the next free cell"
                 for a, b, rc in collided]
    if unknown:
        listed = ", ".join(_dash_display(n) for n in unknown)
        verb = "is" if len(unknown) == 1 else "are"
        problems.append(
            f"{listed} {verb} not a registered graph or KPI card, so "
            f"{'it is' if len(unknown) == 1 else 'they are'} not placed")
    if not problems:
        return kept or "auto", None
    return kept or "auto", f"dash: layout({shown}): {'; '.join(problems)}."


def _dash_seal_saved_page(page: str, hashes) -> str:
    """``page``, once every inline script in it is one of ``hashes``
    (WP-30 P1.29).

    Threat: an inline script an escaping fault let into dash's own HTML --
    the header, the filter bar, the tabs, the grid, the scheme's CSS --
    which are spliced in after Bokeh's fragments were hashed.  The browser
    would refuse such a script anyway; the page is refused here so that
    the fault is reported rather than shipped (fail closed).  The message
    names the count and the digests (at most 200 characters), never the
    page's text.

    WP-30 P1.30 (A109): the page's head must hold exactly one
    Content-Security-Policy <meta>.  dash splices its policy in at Bokeh's
    literal ``<head>``; a Bokeh writing that tag otherwise would get none,
    which the digests alone do not show.  Only the head is counted, so
    user text (the body's JSON) cannot move the count.

    Raises:
        DashScriptPolicyError: if the page holds an inline script whose
            digest is not in ``hashes``, or its head does not hold exactly
            one policy; nothing is written.
    """
    end = page.lower().find("</head>")
    head = page if end < 0 else page[:end]
    n = len(re.findall(r'<meta\s+http-equiv="Content-Security-Policy"',
                       head, re.I))
    if n != 1:
        raise DashScriptPolicyError(
            "dash: refusing to write a page whose head holds %d "
            "Content-Security-Policy elements (bokeh %s); dash writes "
            "exactly one, so this Bokeh's page is not one dash was verified "
            "on; nothing was written." % (n, _dash_bokeh_shown()))
    extra = sorted(set(_dash_script_hashes(page)) - set(hashes))
    if extra:
        shown = " ".join(extra)
        if len(shown) > 200:
            shown = shown[:197] + "..."
        raise DashScriptPolicyError(
            "dash: refusing to write a page holding %d inline script(s) "
            "dash did not write (sha256 %s); nothing was written."
            % (len(extra), shown))
    return page
#: P0.12a (K-5): plain bokeh serve admits only localhost, so under a
#: tornado before 6.6 the 127.0.0.1 link's websocket is refused unless the
#: operator widens it.  6.6 admits it unasked (same origin), and the hint
#: is then not said (_dash_tornado_admits_same_origin).
_DASH_BS_ORIGIN_HINT = ("dash: under bokeh serve the link's page stays blank "
                        "unless the server was started with "
                        "--allow-websocket-origin 127.0.0.1:%d (Bokeh admits "
                        "only localhost by default).")


def _dash_redirect_page(url):
    """A page that forwards to *url* and sends no referrer (WP-29 P0.12a);
    the link file and the browser's redirect page.  Threat: markup in the
    link."""
    import html as _html
    e = _html.escape(url, quote=True)
    # It runs no script, so default-src 'none' costs it nothing (WP-30
    # P1.29.8).  A refresh <meta> is not governed by a policy.
    return ('<!doctype html><html><head><meta charset="utf-8">'
            + _dash_csp_meta(_DASH_CSP_NO_SCRIPTS) +
            '<meta name="referrer" content="no-referrer">'
            '<meta http-equiv="refresh" content="0;url=' + e + '">'
            '<title>dash</title></head><body><p><a href="' + e + '">' + e +
            '</a></p></body></html>')


def _dash_private_page(text, prefix, name, out=None):
    """Write *text* to *name*, 0600, in a fresh 0700 ``mkdtemp`` folder,
    and return ``(folder, path)`` (WP-29 P0.12a, ratified 01oct2026).
    The one writer of every page holding the key: the self-made key's
    link.html, the browser's open.html and the launcher's fallback.
    Anti-hijack (kept): ``O_EXCL|O_NOFOLLOW``, and the open file must be a
    regular file of this account.  Privacy (K-8, answer 2): a disk that
    will not keep 0600 even after ``fchmod`` is noted on one line naming
    the file, never refused.  Any failure removes the folder and raises.
    Threat: the key at rest readable by another account.
    That note is a note (WP-30 P1.26b): it goes through
    :func:`_dash_emit_note`, so *out* is no longer written to and is kept
    only for its callers."""
    import errno
    import os
    import shutil
    import stat
    import tempfile
    d = tempfile.mkdtemp(prefix=prefix)
    p = os.path.join(d, name)
    try:
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                      | getattr(os, "O_NOFOLLOW", 0)
                      | getattr(os, "O_CLOEXEC", 0), 0o600)
        try:
            st = os.fstat(fd)
            _uid = getattr(os, "geteuid", None)
            if not stat.S_ISREG(st.st_mode) or (
                    _uid is not None and st.st_uid != _uid()):
                raise OSError(errno.EPERM,
                              "not a regular file of this account")
            loose = False
            if st.st_mode & 0o077:
                if hasattr(os, "fchmod"):
                    try:
                        os.fchmod(fd, 0o600)
                    except OSError:
                        pass
                loose = bool(os.fstat(fd).st_mode & 0o077)
        except BaseException:
            os.close(fd)
            raise
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        if loose:
            _dash_emit_note(
                "dash: note: " + p + " holds the dashboard's link, but "
                "its disk keeps no file permissions, so other accounts of "
                "this machine may read it; set TMPDIR to a folder on a "
                "disk that keeps them.")
    except BaseException:
        shutil.rmtree(d, True)
        raise
    return d, p


def _cell_height_class(span: int) -> str:
    """A height class keyed to a cell's span.

    Every Bootstrap cell used to get the same height, so a col-4 cell was as
    tall as a col-12 one and the narrow one looked stretched.  Height follows
    width so cells keep a sensible shape.

    Args:
        span: The cell's 12-column span.

    Returns:
        The class suffix.
    """
    if span >= 12:
        return "lg"
    if span >= 6:
        return "md"
    return "sm"


def _dash_kpi_card_html(title, value, subtitle, color, bgcolor, name,
                        scheme):
    """One KPI card's markup, for the saved page, the served app and the
    JS rebuild alike.

    The card is Stata's legend box, so its background, border and text
    colour come from the scheme's ``color legend``, ``color legend_line``
    and ``color text`` -- as the ``.db-kpi-card`` rule of
    ``scheme.css_block()``, which the caller attaches to the Div as an
    InlineStyleSheet (a Bokeh 3 Div renders in a shadow root, so a page
    stylesheet never reaches it).  Only the layout is inline; the card
    used to carry ``background:#f8f9fa`` and ``border:1px solid #dee2e6``
    inline under every scheme, and no scheme rule could win against that.

    An explicit ``bgcolor()`` IS inline, so the option beats the scheme;
    the value's colour is ``color()`` when given, else ``color text``.

    Args:
        title, value, subtitle: Raw text; escaped here.
        color, bgcolor:         The KPI's ``color()`` / ``bgcolor()``, ''
                                when not given.
        name:                   The KPI's name, for the value div's id.
        scheme:                 The dashboard's SchemeParser, or None for
                                a spec-JSON caller with no scheme.

    Returns:
        The card's HTML: the page's ``dash_kpi_card`` (the markup a move
        rebuilds), handed what ``DashRenderer._kpi_callback_config`` hands
        the page.  min(): a card narrows below 160px in a narrower cell
        (TR-27.2).
    """
    text_color = _sanitize_css_color(
        getattr(scheme, "text_color", "") or "#000000", "#000000")
    # Sanitised, not merely escaped -- see _resolve_kpi_color.  These are
    # interpolated into a style attribute, where html.escape does not stop
    # a CSS property injection.  No default bgcolor: an absent (or
    # refused) bgcolor() leaves the class rule to colour the card.
    _c = _resolve_kpi_color(color, text_color, "color")
    _bg = _resolve_kpi_color(bgcolor, "", "bgcolor")
    return _dash_js("dash_kpi_card", {
        "bgcolor": _bg, "text_color": text_color,
        "title": html.escape(title or ""),
        "name_html": html.escape(name or "kpi"), "color": _c,
        "subtitle": html.escape(subtitle or "")}, str(value))


def _resolve_kpi_color(val: str, default: str, option: str = "") -> str:
    """Resolve a KPI colour to something safe to put in a style attribute.

    Two bugs met here.

    SECURITY: ``_make_kpi_div`` applied only ``html.escape`` before
    interpolating the value into ``style="...color:{color};"``.  html.escape
    neutralises the quote characters, so it does block an attribute breakout
    -- but a CSS *property* injection needs none of them.  ``;``, ``(`` and
    ``)`` pass straight through, so ``red; background:url(http://evil/x)``
    became a second declaration and the browser honoured it.  The project
    already had ``_sanitize_css_color`` and the JS filter-callback path called
    it; only the initial render did not, so a KPI was unsafe until the first
    time a filter moved.

    CORRECTNESS: the value is a STATA colour name, not a CSS one.  ``navy``
    reached the browser as CSS navy (#000080) where Stata's navy is #1a476f,
    and ``gs10`` or ``red%50`` -- both legitimate in Stata -- are not CSS at
    all, so sanitising without translating first turned them into the default
    grey.  Worse, the two paths then disagreed and the card changed colour on
    the first filter interaction.

    Translate first, then sanitise: a Stata name becomes a hex value, which
    the sanitiser accepts, and anything the translator cannot resolve still
    faces the sanitiser.

    Args:
        val:     The raw ``color()``/``bgcolor()`` value.
        default: A trusted fallback.
        option:  ``color`` or ``bgcolor``; when given, a name the translator
                 does not know is reported (``dash kpi: color(x) is not a
                 recognised colour; using the default.``) -- it used to fall
                 to the default without a word in both modes.

    Returns:
        A CSS colour that is safe to interpolate.
    """
    raw = (val or "").strip()
    if not raw:
        return default
    # A bare *#/%# adjusts the default when it is #rrggbb (WP-30 P1.13b);
    # bgcolor()'s default is "", so a bare form there keeps it, silently.
    _kb = (default if isinstance(default, str)
           and OptionTranslator._HEX6_RE.fullmatch(default) else None)
    if _kb is None and OptionTranslator.stata_colour(raw)[:2] == ("ok", None):
        return default
    try:
        return _sanitize_css_color(
            OptionTranslator.translate_mcolor(raw, base=_kb), default)
    except (ValueError, TypeError):
        pass
    # The card is dash's own, so it keeps the leniency it always had (WP-30
    # P1.13a, D-30g): a Stata name in any case, a British spelling and a
    # 3-digit hex, then Stata's grammar on the lower-cased text -- every
    # colour accepted before keeps its colour, ahead of CSS.
    low = raw.lower()
    low = OptionTranslator._BRITISH_SPELLINGS.get(low, low)
    if low in OptionTranslator._COLOR_MAP:
        return _sanitize_css_color(OptionTranslator._COLOR_MAP[low], default)
    if re.fullmatch(r"#[0-9a-f]{3}", low):
        return low
    try:
        return _sanitize_css_color(OptionTranslator.translate_mcolor(low),
                                   default)
    except (ValueError, TypeError):
        pass
    # Not a Stata colour.  A CSS one the browser can draw -- a name it
    # knows, or a hex or functional form the sanitiser accepts -- passes
    # through, as it always has.  The sanitiser's letters-only branch alone
    # let ANY word through, so an unknown name reached the stylesheet as an
    # invalid declaration the browser drops, and no note said so.
    safe = _sanitize_css_color(raw, "")
    if safe and (not raw.isalpha() or raw.lower() in _CSS_NAMED_COLORS):
        return safe
    if option:
        _dash_style_note(option, raw, "colour", "the default", "dash kpi")
    return default


#: The colour names CSS defines (Color Module Level 4's 148, plus the two
#: keywords), for _resolve_kpi_color: a KPI colour that is not a Stata name
#: is honoured when a browser can draw it and named otherwise.  A tuple, so
#: the generated app's copy is written in one order.
_CSS_NAMED_COLORS: tuple = (
    "aliceblue", "antiquewhite", "aqua", "aquamarine", "azure", "beige",
    "bisque", "black", "blanchedalmond", "blue", "blueviolet", "brown",
    "burlywood", "cadetblue", "chartreuse", "chocolate", "coral",
    "cornflowerblue", "cornsilk", "crimson", "cyan", "darkblue", "darkcyan",
    "darkgoldenrod", "darkgray", "darkgreen", "darkgrey", "darkkhaki",
    "darkmagenta", "darkolivegreen", "darkorange", "darkorchid", "darkred",
    "darksalmon", "darkseagreen", "darkslateblue", "darkslategray",
    "darkslategrey", "darkturquoise", "darkviolet", "deeppink",
    "deepskyblue", "dimgray", "dimgrey", "dodgerblue", "firebrick",
    "floralwhite", "forestgreen", "fuchsia", "gainsboro", "ghostwhite",
    "gold", "goldenrod", "gray", "green", "greenyellow", "grey", "honeydew",
    "hotpink", "indianred", "indigo", "ivory", "khaki", "lavender",
    "lavenderblush", "lawngreen", "lemonchiffon", "lightblue", "lightcoral",
    "lightcyan", "lightgoldenrodyellow", "lightgray", "lightgreen",
    "lightgrey", "lightpink", "lightsalmon", "lightseagreen", "lightskyblue",
    "lightslategray", "lightslategrey", "lightsteelblue", "lightyellow",
    "lime", "limegreen", "linen", "magenta", "maroon", "mediumaquamarine",
    "mediumblue", "mediumorchid", "mediumpurple", "mediumseagreen",
    "mediumslateblue", "mediumspringgreen", "mediumturquoise",
    "mediumvioletred", "midnightblue", "mintcream", "mistyrose", "moccasin",
    "navajowhite", "navy", "oldlace", "olive", "olivedrab", "orange",
    "orangered", "orchid", "palegoldenrod", "palegreen", "paleturquoise",
    "palevioletred", "papayawhip", "peachpuff", "peru", "pink", "plum",
    "powderblue", "purple", "rebeccapurple", "red", "rosybrown", "royalblue",
    "saddlebrown", "salmon", "sandybrown", "seagreen", "seashell", "sienna",
    "silver", "skyblue", "slateblue", "slategray", "slategrey", "snow",
    "springgreen", "steelblue", "tan", "teal", "thistle", "tomato",
    "turquoise", "violet", "wheat", "white", "whitesmoke", "yellow",
    "yellowgreen", "transparent", "currentcolor",
)


def _sanitize_css_color(val: str, default: str) -> str:
    """Return *val* if it matches a safe CSS color pattern, else return *default*.

    Prevents CSS style-attribute injection when KPI color/bgcolor values are
    embedded directly into inline-style HTML by the JS filter callback.  Only
    hex, rgb/rgba, hsl/hsla, and letter-only named colors are accepted; any
    value containing quotes, semicolons, parentheses that don't match the
    expected patterns, or other shell/HTML special characters is rejected.

    Args:
        val:     The raw color string from the spec.
        default: A trusted fallback color to use when val is unsafe/empty.

    Returns:
        A CSS-safe color string.
    """
    if not isinstance(val, str) or not val.strip():
        return default
    if _CSS_COLOR_RE.match(val):
        return val.strip()
    return default


def _dash_page_dp(dp=None):
    """*dp* when given; else the decimal mark of the generated app's one
    page (its ``_DASH_MAPPER``, set by ``_dash_page_settings`` from the
    app's own spec), else ``"period"``.  The saved renderer passes *dp*;
    only a writer the app calls without it reads the app's (WP-31 G2)."""
    if dp:
        return dp
    return getattr(globals().get("_DASH_MAPPER"), "dp", "period") or "period"


def _dash_page_settings(mapper, cache, build_options):
    """Hand one page's settings from its spec's *build_options* to the
    page's *mapper* and formatter *cache* (WP-31 G2): ``set dp``
    (``mapper.dp``, ``cache["dp"]``) and the faces ``graph set`` gives the
    font tags (``mapper._dash_gt_fonts``).  Both modes call it once per
    document."""
    dp = _dash_build_dp({"build_options": build_options})
    if mapper is not None:
        mapper.dp = dp
        mapper._dash_gt_fonts = _dash_gt_fonts_of(build_options)
        # WP-31 D15: Stata's own ticks for the ranges the export summarized,
        # stamped on each figure before its axes are finished.
        mapper._dash_stata_ticks = _dash_stata_tick_table(build_options) \
            or ([] if _DASH_STATA_ORACLE.get("on") else None)
    if isinstance(cache, dict):
        cache["dp"] = dp
        # WP-31 G7: the business calendars dash.ado embedded, for the
        # %tb formatters' args.
        bc = (build_options or {}).get("bcal")
        cache["bcal"] = bc if isinstance(bc, dict) else {}
    return dp


def _dash_column_share(left, right, need, room):
    """twoway's share of each column's natural width when a legend above
    or below the plot, not spanned, needs a plot column *need* wide (its
    estimated width plus ``_DASH_LEGEND_FIT_RS`` times scale() a side)
    beside side columns *left* and *right* wide, in a graph whose width
    less its region's margin is *room* (S3 batch 5): every column is
    drawn ``room / (left + right + need)`` of its natural width when that
    is under 1, else 1 (measured: legend_box_truth.json sb_1_75 .. sb_3,
    sb_wide, sb_vwide, legend_column_truth.json y2_2, noyt_2, yh_2,
    above_2; the plot region's edges and the legend's box within 0.5 SVG
    units)."""
    tot = float(left) + float(right) + float(need)
    if room <= 0 or tot <= float(room) + 1e-9:
        return 1.0
    return float(room) / tot


def _dash_side_room(fig, side):
    """The px *fig*'s *side* (``"left"`` or ``"right"``) panels are
    estimated to take beside the frame (S3 batch 5): the sum of each
    panel's ``_dash_panel_room``.  None when the side holds anything else
    (a legend, a colour key)."""
    tot = 0.0
    for m in list(getattr(fig, side, None) or ()):
        px = _dash_panel_room(m)
        if px is None:
            return None
        tot += px
    return tot


def _dash_panel_room(m):
    """The px side panel *m* is estimated to take beside the frame (S3
    batch 5; one panel since S3 batch 15): a visible axis its ticks, its
    labels' standoff and extent (across the axis
    ``_DASH_AXIS_LABEL_EXTENT``, along it twoway's estimate of the widest
    label) and its title's standoff and extent
    (``_DASH_AXIS_TITLE_EXTENT``), a title its lines and standoff, as
    first drawn (``_dash_side_shrink`` keeps the standoff it narrowed); 0
    for a hidden axis or an empty title; None for anything else (a
    legend, a colour key)."""
    from bokeh.models import Axis, Title
    T = OptionTranslator
    if isinstance(m, Axis):
        if not m.visible:
            return 0.0
        tick = float(m.major_tick_out or 0) \
            if m.major_tick_line_color is not None else 0.0
        fl = (T.css_to_pt(m.major_label_text_font_size) or 0.0) \
            * T.PX_PER_PT
        ticks = getattr(m.ticker, "ticks", None) or []
        lab = 0.0
        if fl > 0 and ticks and m.major_label_text_color is not None:
            o = m.major_label_orientation
            across = (o in ("vertical", "parallel")
                      or (isinstance(o, (int, float))
                          and abs(abs(float(o)) - math.pi / 2) < 0.01))
            if across:
                a, b = _DASH_AXIS_LABEL_EXTENT
                lab = a * fl + b
            else:
                ov = m.major_label_overrides or {}
                texts = [str(ov.get(t, ov.get(str(t), "%g" % t)))
                         for t in ticks]
                lab = max(_dash_tw_text_em(t) for t in texts) * fl
            lab += float(m.major_label_standoff or 0)
        ttl = 0.0
        text = str(m.axis_label or "")
        if text.strip():
            ft = (T.css_to_pt(m.axis_label_text_font_size) or 0.0) \
                * T.PX_PER_PT
            a, b = _DASH_AXIS_TITLE_EXTENT
            std = getattr(m, "_dash_std0", m.axis_label_standoff)
            ttl = float(std or 0) + (text.count("\n") + 1) * a * ft + b
        return tick + lab + ttl
    if isinstance(m, Title):
        text = str(m.text or "")
        if not text.strip():
            return 0.0
        ft = (T.css_to_pt(m.text_font_size) or 0.0) * T.PX_PER_PT
        a, b = _DASH_AXIS_TITLE_EXTENT
        std = m.standoff if isinstance(m.standoff, (int, float)) else 0
        return (text.count("\n") + 1) * a * ft + b + float(std)
    return None


def _dash_side_shrink(fig, side, px, axis=None):
    """Narrow *fig*'s *side* panels by *px* as twoway narrows a side
    column for a wide legend (S3 batch 5): the outer titled axis's title
    standoff (*axis*'s when given, S3 batch 15) less *px* (it may go below
    zero), so the title stays where it was drawn and the labels and the
    frame move out, at most to the title's own extent.  The first
    standoff is kept (``_dash_std0``), so a second call narrows from it,
    and *px* 0 gives it back.  Returns the px taken."""
    from bokeh.models import Axis
    T = OptionTranslator
    axes = [m for m in list(getattr(fig, side, None) or ())
            if isinstance(m, Axis) and m.visible
            and str(m.axis_label or "").strip()]
    if axis is not None:
        axes = [m for m in axes if m is axis]
    if not axes:
        return 0
    ax = axes[-1]
    std0 = getattr(ax, "_dash_std0", None)
    if std0 is None:
        std0 = int(ax.axis_label_standoff or 0)
        ax._dash_std0 = std0
    ft = (T.css_to_pt(ax.axis_label_text_font_size) or 0.0) * T.PX_PER_PT
    a, b = _DASH_AXIS_TITLE_EXTENT
    lo = -int(math.floor(a * ft + b))
    new = max(lo, min(std0, int(round(std0 - max(0.0, float(px))))))
    ax.axis_label_standoff = new
    return std0 - new


def _dash_column_fit(fig, legs, graph_opts=None):
    """twoway's plot column for the legends above or below *fig*'s plot
    that are not spanned (S3 batch 5): ``(share, need, margin)`` in px of
    the figure's models -- ``_dash_column_share`` of the widest legend's
    need (twoway's estimate, ``_dash_legend_tracks``, plus
    ``_DASH_LEGEND_FIT_RS`` times scale() a side) beside the side panels
    (``_dash_side_room``) -- after narrowing the left side by its part
    (``_dash_side_shrink``, each titled axis its own) and recording the
    right side's as the canvas's reach (``fig._dash_reach``, S3 batch
    15); None when no such legend is drawn or a side cannot be estimated.
    Run once the figure's box is known."""
    T = OptionTranslator
    nom = getattr(fig, "_dash_nominal_px", None)
    if not nom:
        return None
    unit = T.size_ref_of(fig) / 4.0
    scale = _dash_scale_factor(graph_opts or {}) or 1.0
    W, H = float(nom[0]), float(nom[1])
    rs = min(W, H) / 100.0 / unit
    bm = _DASH_LEGEND_FIT_RS * scale * rs
    need = 0.0
    for lg in legs:
        fs = (T.css_to_pt(lg.label_text_font_size) or 0.0) * T.PX_PER_PT
        if (getattr(lg, "_dash_spans", False) or not lg.items or fs <= 0
                or not isinstance(lg.glyph_width, int)
                or getattr(lg, "_dash_hole_tracks", None)
                or not lg.visible):
            continue
        tr, sp, pw, bw = _dash_legend_tracks(lg, fs, scale)
        if tr:
            need = max(need, sum(tr) + (len(tr) - 1) * sp + pw + bw
                       + 2.0 * bm)
    if need <= 0:
        return None
    left, right = _dash_side_room(fig, "left"), _dash_side_room(fig, "right")
    if left is None or right is None:
        return None
    sides = _dash_span_sides(fig)
    room = W / unit - (float(sides[0]) + float(sides[1])) * rs
    f = _dash_column_share(left, right, need, room)
    # S3 batch 15 (legend_column_truth.json y2l_2): each titled axis on
    # the left gives up its own column's part at its title's standoff, as
    # twoway draws each axis column the share with its title kept at its
    # offset from the column's outer edge; what the side's other panels
    # give up comes off the outermost titled axis's.
    from bokeh.models import Axis
    titled = [m for m in list(fig.left or ()) if isinstance(m, Axis)
              and m.visible and str(m.axis_label or "").strip()]
    rest = left * (1.0 - f)
    for ax in titled[:-1]:
        rest -= _dash_side_shrink(fig, "left", (1.0 - f) * float(
            _dash_panel_room(ax) or 0.0), ax)
    _dash_side_shrink(fig, "left", max(0.0, rest))
    # S3 batch 15 (y2_2, alt_2, y2sw_2, sty2_2): twoway keeps the right
    # side's labels and titles at their offsets from the plot region, past
    # the graph region's margin, so the right panels keep their room and
    # the canvas reaches past the region's padding by what the column
    # gives up (fig._dash_reach, drawn by _dash_reach_share) -- unless a
    # colour key's cell is beside the figure or aspectratio(), fxsize() or
    # fysize() sizes it from its drawn width: there the outer right title
    # stays where it is drawn, as before.
    go = graph_opts or {}
    if (getattr(fig, "_dash_key_cell", None) is None
            and _dash_frame_aspect(go) is None
            and not str(go.get("fxsize", "") or "").strip()
            and not str(go.get("fysize", "") or "").strip()):
        fig._dash_reach = right * (1.0 - f)
        _dash_side_shrink(fig, "right", 0.0)
    else:
        fig._dash_reach = 0.0
        _dash_side_shrink(fig, "right", right * (1.0 - f))
    return f, need, bm


def _dash_reach_share(fig, nominal_w, ref_in=4.0):
    """The share of *fig*'s nominal canvas width *nominal_w* by which its
    canvas reaches past its graph region's padding (S3 batch 15): the px
    its right column gives up to a wide legend's plot column
    (``fig._dash_reach``, ``_dash_column_fit``) at twoway's unit (*ref_in*
    / 4), over *nominal_w*.  The figure's own CSS draws it: a stretched
    figure's right margin is minus that share of its region box's
    content width (a CSS percentage), a fixed one (xsize(), ysize()) is
    that many px wider with the same px margin, and neither keeps
    Bokeh's max-width, so the canvas is wider and its box is not; its
    caller widens the width scale's nominal width and the figure's
    aspect ratio by the share, so every size and the frame are drawn as
    without it, and the region box clips what passes the graph's edge.
    0.0, with the figure untouched, when it reaches nothing."""
    try:
        reach = float(getattr(fig, "_dash_reach", 0.0) or 0.0)
        nw = float(nominal_w)
        unit = float(ref_in) / 4.0
    except (TypeError, ValueError):
        return 0.0
    if not (math.isfinite(reach) and math.isfinite(nw) and math.isfinite(
            unit) and reach > 0 and nw > 0 and unit > 0):
        return 0.0
    st = dict(fig.styles or {})
    if getattr(fig, "sizing_mode", None) == "fixed":
        px = getattr(fig, "_dash_reach_px", None)
        if px is None:
            px = int(round(reach * unit))
            fig.width = int(fig.width or 0) + px
            fig._dash_reach_px = px
        if px <= 0:
            return 0.0
        st["margin-right"] = "-%dpx" % px
        e = px / nw
    else:
        e = reach * unit / nw
        st["margin-right"] = "-%.6g%%" % (100.0 * e)
    st["max-width"] = "none"
    fig.styles = st
    return e

#: The file stem every save writes (ARCH-4 task 5a: one definition): the
#: page's dash_save_stem, written into each script that saves -- the Save
#: as SVG action (_DASH_SVG_SAVE_JS), a key cell's PNG save
#: (_DASH_KEY_PNG_SAVE_JS) and the whole dashboard's (_DASH_COMPOSITE_JS)
#: -- and run by the build for every save button's name
#: (_dash_save_filename).  The Save as SVG action of a top-level grid,
#: _DASH_COMPOSITE_JS + _DASH_SVG_SAVE_JS, declares it twice, the same
#: text.
_DASH_SAVE_STEM_JS = r"""// The file stem a save writes: name when it is a Stata name (a letter or
// _, then at most 31 letters, digits or _), "dashboard" otherwise.
// _dash_save_filename calls it for every save button's file name; the
// Save as SVG action, a key cell's PNG save and dash_composite_save for
// the files they write.
function dash_save_stem(name) {
  return (typeof name === "string"
          && /^[A-Za-z_][A-Za-z0-9_]{0,31}$/.test(name)) ? name : "dashboard";
}
"""

#: The Save as SVG action's callback (WP-30 P1.28b; M8, register P1.28.2,
#: research p1-28 section 3).  ``_dash_name_save`` puts it beside every save
#: button.  It asks BokehJS for a vector SVG of the model whose toolbar
#: holds it (``grid``: the whole grid, a tab's grid, a by() graph's panels
#: or one layout(bs) item, as the PNG save writes) and downloads it as
#: ``<name>.svg``, from what is on screen.  A figure drawn with an SVG
#: backend instead breaks the grid's PNG save (BokehJS drawImage TypeError,
#: bokeh 3.8.0 and 3.9.0).  The stem is held to a Stata name again here
#: (dash_save_stem, _DASH_SAVE_STEM_JS, before the code); no page data
#: reaches the code.  A Bokeh that cannot export says so once.
#: The three BokehJS calls are on _DASH_BOKEH_INTERNALS.
_DASH_SVG_SAVE_JS = _DASH_SAVE_STEM_JS + r"""
if (typeof header !== "undefined" && header !== null) {
  dash_composite_save("svg", grid, name, dash_composite_models(grid, header,
    header_ids, widget_ids, tabs_id, kpi_ids, table_ids));
  return;
}
const stem = dash_save_stem(name);
const say = () => window.alert("dash: this browser could not write an SVG "
  + "of these figures; use the save button for a PNG.");
try {
  const view = Bokeh.index.find_one(grid);
  if (view == null) { say(); return; }
  view.export("svg").to_blob().then((blob) => {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = stem + ".svg";
    a.style.display = "none";
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }, say);
} catch (e) {
  say();
}
"""

#: The Save as SVG button's icon (WP-30 P1.28b): a page outline holding
#: "SVG", 18 by 18, as a data: URI both policies' img-src admit.
_DASH_SVG_SAVE_ICON = "data:image/svg+xml;base64," + base64.b64encode(
    b'<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" '
    b'viewBox="0 0 18 18"><path d="M3.5 1.5h7l4 4v11h-11z" fill="none" '
    b'stroke="#666" stroke-width="1.2"/><text x="9" y="13.5" '
    b'font-family="sans-serif" font-size="5.5" font-weight="bold" '
    b'text-anchor="middle" fill="#666">SVG</text></svg>').decode("ascii")


#: The whole dashboard as one image (WP-31 H2x, DECISIONS A30): the
#: header, the filters' titles and current values, the tab strip with the
#: active tab marked, the KPI cards and then the grid's own exported
#: image, top to bottom.  BokehJS exports a layout's canvases only (a Div,
#: a widget and a tab strip are DOM, not canvas), so everything above the
#: grid is drawn here from the Bokeh models' values -- never read from the
#: page -- with the fixed fonts and arithmetic of section 53's D-53b.
#: ``dash_composite_layout`` returns ``{W, H, items}`` in CSS pixels;
#: ``dash_composite_png`` paints it onto a canvas and
#: ``dash_composite_svg`` writes it as SVG, every text body and every
#: attribute value through ``dash_html_escape`` and a colour held to
#: ``#rrggbb[aa]`` or a colour word (``dash_svg_attr``).  A data table is
#: a DOM widget, blank in the grid's image, so each open one is drawn
#: over its place there (D39, D-53d): ``dash_composite_tables`` reads its
#: box against the grid's and its titles and rows from its own columns,
#: source and view filter -- as many rows as its height shows, in the
#: order of its view, not a reader's sort.
#: The calls into BokehJS are on _DASH_BOKEH_INTERNALS.
_DASH_COMPOSITE_JS = (
    _DASH_FMT_JS[_DASH_FMT_JS.index("function dash_html_escape("):
                 _DASH_FMT_JS.index("function dash_stata_number_of(")]
    + r"""
const DASH_COMPOSITE_FONTS = ["bold 20px sans-serif", "14px sans-serif",
  "bold 14px sans-serif", "13px sans-serif", "bold 36px sans-serif",
  "11px sans-serif", "bold 13px sans-serif"];
// Keyed by the entity's name alone: an entity spelled out in this code
// would reach the page's JSON escaped a second time.
const DASH_COMPOSITE_ENTITIES = {"amp": "&", "lt": "<", "gt": ">",
  "quot": "\"", "#x27": "'", "#39": "'", "nbsp": " "};
function dash_text_of_html(s) {
  return String(s == null ? "" : s).replace(/<[^>]*>/g, "")
    .replace(/&(amp|lt|gt|quot|#x27|#39|nbsp);/g,
             (e, name) => DASH_COMPOSITE_ENTITIES[name])
    .replace(/\s+/g, " ").trim();
}
function dash_text_of_div(d) {
  if (d == null) return "";
  if (typeof d === "string") return d.replace(/\s+/g, " ").trim();
  if (d.visible === false) return "";
  return dash_text_of_html(d.text);
}
function dash_composite_number(x) {
  const n = Number(x);
  return isFinite(n) ? String(Number(n.toPrecision(6))) : String(x);
}
function dash_widget_value_text(w) {
  const v = w.value;
  if (Array.isArray(w.options)) {
    // A multi filter's labels (its value a list) reach Choices.js
    // HTML-escaped (_dash_multi_label: &, < and > as entities), so its
    // text is the label decoded; a dropdown's label is plain text (BUGS.md
    // "The composite export showed a multi filter's selected label
    // HTML-escaped").
    const lab = (val, escaped) => {
      for (const o of w.options) {
        const ov = Array.isArray(o) ? o[0] : o;
        if (String(ov) !== String(val)) continue;
        const t = String(Array.isArray(o) ? o[1] : o);
        // one pass over the page's entity table, each entity once
        return (escaped && Array.isArray(o))
          ? t.replace(/&(amp|lt|gt);/g, (e, name) => DASH_COMPOSITE_ENTITIES[name])
          : t;
      }
      return String(val);
    };
    if (Array.isArray(v)) return v.length ? v.map((x) => lab(x, true)).join(", ") : "(all)";
    return v == null ? "" : lab(v, false);
  }
  const date = /Date/.test(String(w.type || ""));
  const one = (x) => (date && isFinite(Number(x)))
    ? new Date(Number(x)).toISOString().slice(0, 10)
    : dash_composite_number(x);
  if (Array.isArray(v)) return v.map(one).join(" - ");
  return v == null ? "" : one(v);
}
function dash_style_of(attrs) {
  const m = /style="([^"]*)"/.exec(attrs || "");
  return m ? m[1] : "";
}
function dash_css_value(style, prop) {
  const m = new RegExp("(?:^|;)\\s*" + prop + ":\\s*([^;]+)").exec(style || "");
  return m ? m[1].trim() : "";
}
function dash_kpi_cards_of(div) {
  const out = [];
  if (div == null || div.visible === false) return out;
  const parts = String(div.text || "").split('class="db-kpi-card"').slice(1);
  for (const part of parts) {
    const head = /^\s*style="([^"]*)"/.exec(part);
    const leaves = [];
    const re = /<div\b([^>]*)>([^<]*)<\/div>/g;
    let m;
    while (leaves.length < 3 && (m = re.exec(part)) !== null) leaves.push(m);
    if (leaves.length < 3) continue;
    out.push({title: dash_text_of_html(leaves[0][2]),
              value: dash_text_of_html(leaves[1][2]),
              subtitle: dash_text_of_html(leaves[2][2]),
              fill: dash_css_value(head ? head[1] : "", "background"),
              color: dash_css_value(dash_style_of(leaves[1][1]), "color")});
  }
  return out;
}
function dash_svg_colour(c, fallback) {
  const s = String(c == null ? "" : c);
  return /^#[0-9a-fA-F]{6,8}$|^[a-zA-Z]+$/.test(s) ? s : fallback;
}
function dash_svg_attr(v, kind) {
  if (kind === "fill") return dash_html_escape(dash_svg_colour(v, "#ffffff"));
  if (kind === "color") return dash_html_escape(dash_svg_colour(v, "#000000"));
  if (kind === "number") {
    const n = Number(v);
    return dash_html_escape(String(isFinite(n) ? n : 0));
  }
  return dash_html_escape(v);
}
function dash_composite_models(grid, header, header_ids, widget_ids,
                               tabs_id, kpi_ids, table_ids) {
  const doc = grid == null ? null : grid.document;
  const get = (id) => (id && doc != null) ? (doc.get_model_by_id(id) || null) : null;
  const all = (ids) => (ids || []).map(get).filter((x) => x != null);
  const ht = header || [], hi = header_ids || [];
  return {header: [0, 1].map((i) => get(hi[i]) || String(ht[i] || "")),
          widgets: all(widget_ids), tabs: get(tabs_id), kpis: all(kpi_ids),
          tables: all(table_ids)};
}
function dash_composite_tables(view, tables) {
  const out = [];
  if (view == null || view.el == null) return out;
  const g = view.el.getBoundingClientRect();
  for (const dt of (tables || [])) {
    if (dt == null || dt.visible === false) continue;
    const tv = Bokeh.index.find_one(dt);
    if (tv == null || tv.el == null || !tv.el.isConnected) continue;
    const r = tv.el.getBoundingClientRect();
    if (!(r.width > 0 && r.height > 0)) continue;
    if (r.left < g.left - 1 || r.top < g.top - 1
        || r.left + r.width > g.left + g.width + 1
        || r.top + r.height > g.top + g.height + 1) continue;
    const cols = dt.columns || [];
    const data = (dt.source && dt.source.data) || {};
    const first = cols.length ? data[cols[0].field] : null;
    const f = dt.view != null ? dt.view.filter : null;
    const idx = (f != null && f.indices != null) ? Array.from(f.indices)
      : Array.from({length: first ? first.length : 0}, (_x, i) => i);
    const fit = Math.max(0, Math.floor((r.height - 28) / 25));
    const rows = idx.slice(0, fit).map((i) => cols.map((c) => {
      const v = (data[c.field] || [])[i];
      return v == null ? "" : String(v);
    }));
    out.push({x: r.left - g.left, y: r.top - g.top, w: r.width, h: r.height,
              titles: cols.map((c) => String(c.title == null ? "" : c.title)),
              rows: rows});
  }
  return out;
}
function dash_composite_layout(m, gridW, gridH, measure) {
  const M = 16, W = Math.max(gridW, 960);
  const items = [];
  let y = M;
  const text = (t, x, ty, font, color, align) => items.push(
    {kind: "text", text: t, x: x, y: ty, font: font,
     color: color || "#000000", align: align || "left"});
  const head = m.header || [];
  const title = dash_text_of_div(head[0]), sub = dash_text_of_div(head[1]);
  if (title) { text(title, M, y + 20, DASH_COMPOSITE_FONTS[0]); y += 28; }
  if (sub) { text(sub, M, y + 14, DASH_COMPOSITE_FONTS[1], "#444444"); y += 22; }
  const ws = m.widgets || [];
  if (ws.length) {
    let x = M;
    for (const w of ws) {
      const val = dash_widget_value_text(w);
      const t = w.title ? String(w.title) + ": " + val : val;
      const width = measure(t, DASH_COMPOSITE_FONTS[3]);
      if (x > M && x + width > W - M) { y += 20; x = M; }
      text(t, x, y + 13, DASH_COMPOSITE_FONTS[3]);
      x += width + 24;
    }
    y += 24;
  }
  const tabs = m.tabs;
  if (tabs != null && tabs.tabs && tabs.tabs.length) {
    let x = M;
    tabs.tabs.forEach((p, i) => {
      const t = String(p.title == null ? "" : p.title);
      const on = i === tabs.active;
      const font = on ? DASH_COMPOSITE_FONTS[2] : DASH_COMPOSITE_FONTS[1];
      const width = measure(t, font);
      text(t, x, y + 14, font);
      if (on) items.push({kind: "line", x1: x, y1: y + 18, x2: x + width,
                          y2: y + 18, color: "#000000", width: 2});
      x += width + 24;
    });
    y += 28;
  }
  const cards = [];
  for (const d of (m.kpis || [])) cards.push(...dash_kpi_cards_of(d));
  if (cards.length) {
    const cw = 220, ch = 110, gap = 16;
    const n = Math.max(1, Math.floor((W - 2 * M + gap) / (cw + gap)));
    cards.forEach((c, i) => {
      const cx = M + (i % n) * (cw + gap), cy = y + Math.floor(i / n) * (ch + gap);
      items.push({kind: "card", x: cx, y: cy, w: cw, h: ch,
                  fill: c.fill || "#ffffff"});
      text(c.title, cx + cw / 2, cy + 20, DASH_COMPOSITE_FONTS[3], "#000000", "center");
      text(c.value, cx + cw / 2, cy + 62, DASH_COMPOSITE_FONTS[4],
           c.color || "#000000", "center");
      text(c.subtitle, cx + cw / 2, cy + 92, DASH_COMPOSITE_FONTS[5], "#000000", "center");
    });
    y += Math.ceil(cards.length / n) * (ch + gap);
  }
  items.push({kind: "grid", x: 0, y: y, w: gridW, h: gridH});
  const fit = (t, font, room) => {
    const s = String(t);
    if (measure(s, font) <= room) return s;
    let n = s.length;
    while (n > 0 && measure(s.slice(0, n) + "...", font) > room) n--;
    return s.slice(0, n) + "...";
  };
  for (const t of (m.tables || [])) {
    if (t == null || !isFinite(Number(t.x)) || !isFinite(Number(t.y))) continue;
    const tx = Number(t.x), ty = y + Number(t.y);
    const tw = Number(t.w), th = Number(t.h);
    const titles = t.titles || [];
    const cw = tw / Math.max(1, titles.length);
    items.push({kind: "rect", x: tx, y: ty, w: tw, h: th,
                fill: "#ffffff", color: "#cccccc"});
    titles.forEach((s, k) => text(fit(s, DASH_COMPOSITE_FONTS[6], cw - 12),
                                  tx + k * cw + 6, ty + 19, DASH_COMPOSITE_FONTS[6]));
    items.push({kind: "line", x1: tx, y1: ty + 28, x2: tx + tw, y2: ty + 28,
                color: "#cccccc", width: 1});
    (t.rows || []).slice(0, Math.max(0, Math.floor((th - 28) / 25)))
      .forEach((row, j) => row.forEach((s, k) => text(
      fit(s, DASH_COMPOSITE_FONTS[3], cw - 12), tx + k * cw + 6,
      ty + 28 + 25 * j + 17, DASH_COMPOSITE_FONTS[3])));
  }
  return {W: W, H: y + gridH + M, items: items};
}
function dash_composite_round_rect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}
function dash_composite_png(lay, gridCanvas, dpr) {
  const c = document.createElement("canvas");
  c.width = Math.ceil(lay.W * dpr);
  c.height = Math.ceil(lay.H * dpr);
  const ctx = c.getContext("2d");
  ctx.scale(dpr, dpr);
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, lay.W, lay.H);
  for (const it of lay.items) {
    if (it.kind === "card") {
      dash_composite_round_rect(ctx, it.x, it.y, it.w, it.h, 8);
      ctx.fillStyle = dash_svg_colour(it.fill, "#ffffff");
      ctx.fill();
      ctx.strokeStyle = "#999999";
      ctx.lineWidth = 1;
      ctx.stroke();
    } else if (it.kind === "rect") {
      ctx.fillStyle = dash_svg_colour(it.fill, "#ffffff");
      ctx.fillRect(it.x, it.y, it.w, it.h);
      ctx.strokeStyle = dash_svg_colour(it.color, "#cccccc");
      ctx.lineWidth = 1;
      ctx.strokeRect(it.x, it.y, it.w, it.h);
    } else if (it.kind === "text") {
      ctx.font = DASH_COMPOSITE_FONTS.includes(it.font) ? it.font : "13px sans-serif";
      ctx.fillStyle = dash_svg_colour(it.color, "#000000");
      ctx.textAlign = it.align === "center" ? "center" : "left";
      ctx.textBaseline = "alphabetic";
      ctx.fillText(it.text, it.x, it.y);
    } else if (it.kind === "line") {
      ctx.strokeStyle = dash_svg_colour(it.color, "#000000");
      ctx.lineWidth = it.width;
      ctx.beginPath();
      ctx.moveTo(it.x1, it.y1);
      ctx.lineTo(it.x2, it.y2);
      ctx.stroke();
    } else if (it.kind === "grid" && gridCanvas != null) {
      ctx.drawImage(gridCanvas, it.x, it.y, it.w, it.h);
    }
  }
  return c;
}
function dash_composite_svg(lay, gridSvg) {
  const a = dash_svg_attr;
  const out = ['<svg xmlns="http://www.w3.org/2000/svg" width="' + a(lay.W, "number")
    + '" height="' + a(lay.H, "number") + '" viewBox="0 0 ' + a(lay.W, "number")
    + " " + a(lay.H, "number") + '">',
    '<rect x="0" y="0" width="' + a(lay.W, "number") + '" height="'
    + a(lay.H, "number") + '" fill="#ffffff"/>'];
  for (const it of lay.items) {
    if (it.kind === "card") {
      out.push('<rect x="' + a(it.x, "number") + '" y="' + a(it.y, "number")
        + '" width="' + a(it.w, "number") + '" height="' + a(it.h, "number")
        + '" rx="8" ry="8" fill="' + a(it.fill, "fill") + '" stroke="#999999"/>');
    } else if (it.kind === "rect") {
      out.push('<rect x="' + a(it.x, "number") + '" y="' + a(it.y, "number")
        + '" width="' + a(it.w, "number") + '" height="' + a(it.h, "number")
        + '" fill="' + a(it.fill, "fill") + '" stroke="'
        + a(it.color, "color") + '"/>');
    } else if (it.kind === "text") {
      const font = DASH_COMPOSITE_FONTS.includes(it.font) ? it.font : "13px sans-serif";
      const bold = font.startsWith("bold ");
      const size = /(\d+)px/.exec(font)[1];
      out.push('<text x="' + a(it.x, "number") + '" y="' + a(it.y, "number")
        + '" font-family="sans-serif" font-size="' + a(size, "number") + '"'
        + (bold ? ' font-weight="bold"' : "")
        + ' text-anchor="' + (it.align === "center" ? "middle" : "start")
        + '" fill="' + a(it.color, "color") + '">' + dash_html_escape(it.text)
        + "</text>");
    } else if (it.kind === "line") {
      out.push('<line x1="' + a(it.x1, "number") + '" y1="' + a(it.y1, "number")
        + '" x2="' + a(it.x2, "number") + '" y2="' + a(it.y2, "number")
        + '" stroke="' + a(it.color, "color") + '" stroke-width="'
        + a(it.width, "number") + '"/>');
    } else if (it.kind === "grid") {
      const g = String(gridSvg || "").replace(/^\s*<\?xml[^>]*\?>\s*/, "");
      out.push('<g transform="translate(' + a(it.x, "number") + ","
        + a(it.y, "number") + ')">' + g + "</g>");
    }
  }
  out.push("</svg>");
  return out.join("");
}
function dash_composite_download(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.style.display = "none";
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}
""" + _DASH_SAVE_STEM_JS + r"""function dash_composite_save(kind, grid, name, m) {
  const stem = dash_save_stem(name);
  const say = () => window.alert("dash: this browser could not write an image "
    + "of the whole dashboard; use the save button for a PNG of the graphs.");
  try {
    const view = Bokeh.index.find_one(grid);
    if (view == null) { say(); return; }
    const dpr = window.devicePixelRatio || 1;
    const scratch = document.createElement("canvas").getContext("2d");
    const measure = (t, font) => { scratch.font = font; return scratch.measureText(t).width; };
    m = Object.assign({}, m, {tables: dash_composite_tables(view, m.tables)});
    if (kind === "png") {
      const gc = view.export("png").canvas;
      const lay = dash_composite_layout(m, gc.width / dpr, gc.height / dpr, measure);
      dash_composite_png(lay, gc, dpr).toBlob((blob) => {
        if (blob == null) { say(); return; }
        dash_composite_download(blob, stem + "-full.png");
      }, "image/png");
      return;
    }
    view.export("svg").to_blob().then((blob) => blob.text()).then((svg) => {
      const wm = /<svg\b[^>]*\bwidth="([\d.]+)/.exec(svg);
      const hm = /<svg\b[^>]*\bheight="([\d.]+)/.exec(svg);
      const r = view.el.getBoundingClientRect();
      const lay = dash_composite_layout(m, wm ? Number(wm[1]) : r.width,
                                        hm ? Number(hm[1]) : r.height, measure);
      dash_composite_download(new Blob([dash_composite_svg(lay, svg)],
                                       {type: "image/svg+xml"}),
                              stem + "-full.svg");
    }).catch(say);
  } catch (e) {
    say();
  }
}
""")

#: The Save dashboard action's callback (WP-31 H2x): the composite as a
#: PNG, ``<name>-full.png``, after ``_DASH_COMPOSITE_JS``.
_DASH_COMPOSITE_SAVE_JS = r"""
dash_composite_save("png", grid, name, dash_composite_models(grid, header,
  header_ids, widget_ids, tabs_id, kpi_ids, table_ids));
"""

#: The Save dashboard button's icon: a page outline holding a small
#: picture, 18 by 18, a data: URI as _DASH_SVG_SAVE_ICON is.
_DASH_COMPOSITE_PNG_ICON = "data:image/svg+xml;base64," + base64.b64encode(
    b'<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" '
    b'viewBox="0 0 18 18"><path d="M3.5 1.5h7l4 4v11h-11z" fill="none" '
    b'stroke="#666" stroke-width="1.2"/><path d="M5.5 5h4M5.5 7h3" '
    b'stroke="#666" stroke-width="1"/><path d="M5.5 14l2.5-3 2 2 1.5-1.5 '
    b'1 2.5z" fill="#666"/></svg>').decode("ascii")

#: The print layout (WP-31 H2x, D-53e): ``_DASH_PRINT_WIDTH_PX`` wide.  The
#: page-level rules reach the layout(bs) page's own markup (its container
#: and filter bar); a Bokeh model renders in a shadow root, which the
#: ``:host`` rule of ``_DASH_PRINT_HIDE_CSS`` reaches from inside: it is
#: attached to every shown toolbar and every filter control, so neither is
#: printed.  The plain grid's width is fixed by ``_DASH_PRINT_HOOK_JS``.
_DASH_PRINT_WIDTH_PX = 1000
_DASH_PRINT_CSS = ("@media print { .db-container { width: 1000px !important; "
                   "max-width: 1000px !important; } .db-filter-bar "
                   "{ display: none !important; } }")
_DASH_PRINT_HIDE_CSS = "@media print { :host { display: none !important; } }"

#: The document_ready hook that fixes each root at the print width while
#: the page prints and gives it back its own sizing afterwards.  It runs
#: after ``_DASH_COMPOSITE_JS`` (D39, D-53e): a Tabs shows one tab, so
#: while the page prints each Tabs under *tabs* is hidden and replaced by
#: one canvas per tab -- that tab's grid laid out and drawn at once, its
#: open tables (*tables*) over it and the strip with that tab marked, as
#: Save dashboard draws it -- each on a page of its own, scaled to the
#: page's width and height.  The tabs are shown and hidden through their
#: views, never through ``active``, so no tab change reaches a callback or
#: the server.  A tab that cannot be drawn leaves the Tabs as it is.
_DASH_PRINT_HOOK_JS = r"""
const dash_print_done = [];
function dash_print_tab_canvas(t, tv, i, dpr, measure) {
  tv.child_views.forEach((v, j) => { v.el.style.display = j === i ? "" : "none"; });
  tv.invalidate_layout();
  const cv = tv.child_views[i];
  if (cv == null || !(cv.bbox.width > 0 && cv.bbox.height > 0)) return null;
  const gc = cv.export("png").canvas;
  const m = {header: ["", ""], widgets: [], kpis: [],
             tabs: {tabs: t.tabs, active: i},
             tables: dash_composite_tables(cv, tables)};
  const c = dash_composite_png(dash_composite_layout(m, gc.width / dpr,
                                                     gc.height / dpr, measure), gc, dpr);
  c.className = "dash-print-tab";
  c.setAttribute("role", "img");
  c.setAttribute("aria-label", String(t.tabs[i].title == null ? "" : t.tabs[i].title));
  Object.assign(c.style, {display: "block", width: "100%", height: "auto",
                          maxHeight: "100vh", objectFit: "contain",
                          objectPosition: "left top", breakBefore: "page",
                          breakInside: "avoid"});
  return c;
}
window.addEventListener('beforeprint', () => {
  for (const r of roots) {
    r._dash_sm = r.sizing_mode; r._dash_w = r.width;
    r.sizing_mode = 'fixed'; r.width = 1000;
  }
  if (!(tabs || []).length) return;
  const dpr = window.devicePixelRatio || 1;
  const scratch = document.createElement("canvas").getContext("2d");
  const measure = (s, font) => { scratch.font = font; return scratch.measureText(s).width; };
  for (const t of tabs) {
    const tv = Bokeh.index.find_one(t);
    if (tv == null || tv.el == null || !tv.el.isConnected) continue;
    const shown = tv.child_views.map((v) => v.el.style.display);
    let made = [];
    try {
      for (let i = 0; i < tv.child_views.length; i++) {
        const c = dash_print_tab_canvas(t, tv, i, dpr, measure);
        if (c == null) { made = null; break; }
        made.push(c);
      }
    } catch (e) {
      made = null;
    }
    tv.child_views.forEach((v, j) => { v.el.style.display = shown[j]; });
    if (made == null || !made.length) { tv.invalidate_layout(); continue; }
    const display = tv.el.style.display;
    tv.el.after(...made);
    tv.el.style.display = "none";
    dash_print_done.push({tv: tv, made: made, display: display});
  }
});
window.addEventListener('afterprint', () => {
  for (const d of dash_print_done.splice(0)) {
    for (const c of d.made) c.remove();
    d.tv.el.style.display = d.display;
    d.tv.invalidate_layout();
  }
  for (const r of roots) {
    if (r._dash_sm === undefined) continue;
    r.sizing_mode = r._dash_sm; r.width = r._dash_w;
    r._dash_sm = undefined;
  }
});
"""


def _dash_save_filename(name=None):
    """The file name, without extension, a save button writes.

    *name* when it is a Stata name -- the registered name of an item that
    ``layout(bs)`` embeds on its own -- and ``dashboard`` otherwise, which is
    also what every grid is saved as.  The name reaches the page only as a
    Bokeh model property, and the browser uses it as the download's file
    name; holding it to a Stata name keeps a hand-built spec from putting a
    path separator, a control character or a very long string there.  The
    rule is the page's ``dash_save_stem`` (``_DASH_SAVE_STEM_JS``), which
    its Save as SVG action, a key cell's PNG save and its whole-dashboard
    save (``dash_composite_save``) call too (ARCH-4 option B, task 5a).
    """
    return str(_dash_js("dash_save_stem",
                        name if isinstance(name, str) else None))


#: The page's one toolbar (the maintainer's ruling of 01nov2026, DECISIONS
#: D67): laid over the grid's top right corner, out of the layout's flow,
#: so the graph area is twoway's box, and shown only while the pointer is
#: over the page (``autohide``).
_DASH_TOOLBAR_OVERLAY_CSS = (
    ":host { position: relative; } "
    ".bk-Toolbar { position: absolute !important; top: 0; right: 0; "
    "z-index: 20; background: rgba(255, 255, 255, 0.85); }")

#: WP-51 A-3, G3: every saved page's one script of dash's own.  Bokeh
#: draws a toolbar whose frame is hidden (display:none: JupyterLab 4.4 and
#: Notebook 7.4 hide a cell's outputs while the cell is out of view) at no
#: width, every tool in the overflow menu, and once the frame is shown it
#: measures the row against the toolbar's own box, which on dash's overlay
#: is as wide as the overflow button alone (15 px): the row stays cut
#: down, and a resize event, resize_layout() and invalidate_layout() leave
#: it so; rendering the Toolbar view again brings the whole row back
#: (measured in Chrome, 19-20nov2026).  The front-ends hide a frame at
#: load and later, before or after its page has parsed, so the page
#: watches each Toolbar view's box -- the views found through Bokeh.index's
#: root views (children(), child_views, toolbar_view), looked for every
#: 250 ms until there is one (at most 30 s) and again when the page's size
#: changes -- and renders a view again, after the frame's own layout has
#: run, whenever its box changes while the page has a width and its row
#: shows no tool.  A toolbar that shows a tool is left alone, so a page
#: shown whole does nothing.  No user text reaches it; the page's policy
#: names it by hash.
_DASH_TOOLBAR_RERENDER_SCRIPT = (
    "<script>(function () {\n"
    "  if (typeof ResizeObserver !== \"function\") return;\n"
    "  var root = document.documentElement, seen = new WeakSet(), views = new WeakMap(), tries = 0;\n"
    "  var bare = function (t) {\n"
    "    var items = t._items || [];\n"
    "    for (var i = 0; i < items.length; i++)\n"
    "      if (t.shadow_el.contains(items[i])) return false;\n"
    "    return items.length > 0;\n"
    "  };\n"
    "  var ro = new ResizeObserver(function (entries) {\n"
    "    requestAnimationFrame(function () {\n"
    "      if (root.clientWidth === 0) return;\n"
    "      for (var e of entries) {\n"
    "        var t = views.get(e.target);\n"
    "        if (t && e.target.isConnected && bare(t)) { t.render(); t.r_after_render(); }\n"
    "      }\n"
    "    });\n"
    "  });\n"
    "  var find = function () {\n"
    "    var n = 0, done = new Set();\n"
    "    var walk = function (v) {\n"
    "      if (!v || done.has(v)) return;\n"
    "      done.add(v);\n"
    "      if (v.model && v.model.type === \"Toolbar\" && v.el) {\n"
    "        n += 1;\n"
    "        if (!seen.has(v)) { seen.add(v); views.set(v.el, v); ro.observe(v.el); }\n"
    "      }\n"
    "      if (typeof v.children === \"function\") for (var c of v.children()) walk(c);\n"
    "      if (v.toolbar_view) walk(v.toolbar_view);\n"
    "      var kids = v.child_views;\n"
    "      if (kids) for (var k of kids) walk(k);\n"
    "    };\n"
    "    if (window.Bokeh && Bokeh.index) for (var v of Bokeh.index) walk(v);\n"
    "    return n;\n"
    "  };\n"
    "  var poll = setInterval(function () {\n"
    "    if (find() > 0 || ++tries >= 120) clearInterval(poll);\n"
    "  }, 250);\n"
    "  new ResizeObserver(function () { find(); }).observe(root);\n"
    "})();</script>")


def _dash_one_toolbar(grid):
    """One toolbar per page, outside the graph's box (D67): every grid
    nested in the page's *grid* (a by() graph's sub-grid) loses its own
    toolbar -- ``gridplot()`` already merged its panels' tools into the
    page's -- and the page's toolbar is laid over the grid's top right
    corner (:data:`_DASH_TOOLBAR_OVERLAY_CSS`), hidden until the pointer
    is over the page.  Returns *grid*.

    The grids are found through the layout (``_dash_layout_walk``), not
    ``select()``, which walks every glyph, source and callback the page
    holds: one such walk was a seventh of a by() page's render; on the 585
    grids the parity corpus builds the two find the same grids (02nov2026)."""
    from bokeh.models import GridPlot, InlineStyleSheet
    if grid is None:
        return grid
    from bokeh.models import CustomAction, HoverTool, ToolProxy
    for m in [m for m, _inside in _dash_layout_walk(grid)
              if isinstance(m, GridPlot)]:
        if m is not grid:
            m.toolbar_location = None
            # Its hidden toolbar keeps no export action of its own, and
            # no group of hover tools: the page's toolbar holds that
            # group, and a hover tool whose renderer reaches this grid (a
            # bar's outline expression holds its figure, whose callbacks
            # hold the grid) met the group while BokehJS was still
            # building the tool -- "HoverTool.visible is unset", and the
            # page drew nothing (dash bar y x, by(g); BUGS.md 13dec2026).
            m.toolbar.tools = [
                t for t in m.toolbar.tools
                if not (isinstance(t, CustomAction) and {
                    "dash_svg_save", "dash_composite_png"} & set(
                        t.tags or ()))
                and not (isinstance(t, ToolProxy) and any(
                    isinstance(x, HoverTool) for x in t.tools))
                and not isinstance(t, HoverTool)]
    tb = getattr(grid, "toolbar", None)
    if tb is not None:
        tb.autohide = True
    grid.stylesheets = list(grid.stylesheets) + [
        InlineStyleSheet(css=_DASH_TOOLBAR_OVERLAY_CSS)]
    return grid


def _dash_name_save(model, name=None, composite=None):
    """Name the PNG the save button on *model*'s own toolbar writes.

    *model* is a figure, or a grid from ``gridplot()``, which merges every
    figure's save tool into ONE new ``SaveTool`` on the grid's toolbar.
    BokehJS exports that tool's parent -- the whole grid -- as one image.
    The merged tool has no file name, and with none BokehJS stops to
    ``prompt()`` for one, with ``bokeh_plot`` filled in.  The name is
    ``_dash_save_filename(name)``.  Returns *model*, so a call can wrap the
    ``gridplot()`` it names.

    Beside a save button it also puts ONE Save as SVG action (WP-30
    P1.28b): a ``CustomAction`` tagged ``dash_svg_save`` whose callback,
    ``_DASH_SVG_SAVE_JS``, exports *model* as a vector SVG named
    ``<name>.svg``.  An action, not an SVG backend, because a grid of SVG
    figures cannot be saved as a PNG.  A model named twice (a by() graph's
    sub-grid) keeps one action, whose name is the last one given, as its
    save button's file name is.

    *composite* (WP-31 H2x, DECISIONS A30) is ``_dash_add_composites``'s
    dict -- the header's text and the ids of the header Divs, filters,
    Tabs, KPI Divs and data tables -- for a top-level grid.  With it the Save as SVG action
    writes the whole dashboard (``_DASH_COMPOSITE_JS`` before its code)
    and ONE more action, "Save dashboard" (tag ``dash_composite_png``),
    writes it as a PNG: three controls.  A second call updates both
    actions' arguments and adds nothing.
    """
    from bokeh.models import CustomAction, CustomJS, SaveTool
    filename = _dash_save_filename(name)
    # A figure's graph region box (GW-6's margin round it) names its
    # figure's save button.
    target = model
    export = None
    kids = getattr(model, "children", None) or []
    if getattr(model, "toolbar", None) is None and len(kids) == 1 \
            and "dash_graph_region" in (getattr(model, "tags", None) or []) \
            and getattr(kids[0], "toolbar", None) is not None:
        target = kids[0]
    elif getattr(model, "toolbar", None) is None and len(kids) == 1 \
            and "dash_graph_region" in (getattr(model, "tags", None) or []) \
            and "dash_key_row" in (getattr(kids[0], "tags", None) or []):
        # WP-42 CV-3: a figure and its key cell -- the figure's save
        # button, and the Save as SVG action exports both.
        figs = [k for k in kids[0].children
                if getattr(k, "toolbar", None) is not None
                and "dash_key_cell" not in (getattr(k, "tags", None) or [])]
        if figs:
            target, export = figs[0], kids[0]
    toolbar = getattr(target, "toolbar", None)
    saved = False
    for tool in (getattr(toolbar, "tools", None) or ()):
        if isinstance(tool, SaveTool):
            tool.filename = filename
            saved = True
    if not saved:
        return model
    args = {"grid": export if export is not None else target,
            "name": filename, **(composite or {})}
    svg_code = (_DASH_COMPOSITE_JS + _DASH_SVG_SAVE_JS if composite
                else _DASH_SVG_SAVE_JS)
    actions = {}
    for tool in toolbar.tools:
        if isinstance(tool, CustomAction):
            for tag in ("dash_svg_save", "dash_composite_png"):
                if tag in tool.tags:
                    actions[tag] = tool
    new = []
    if "dash_svg_save" in actions:
        act = actions["dash_svg_save"]
        act.callback.args = {**act.callback.args, **args}
        if composite:
            act.callback.code = svg_code
    else:
        new.append(CustomAction(
            description="Save as SVG", icon=_DASH_SVG_SAVE_ICON,
            tags=["dash_svg_save"],
            callback=CustomJS(args=dict(args), code=svg_code)))
    if composite:
        if "dash_composite_png" in actions:
            act = actions["dash_composite_png"]
            act.callback.args = {**act.callback.args, **args}
        else:
            new.append(CustomAction(
                description="Save dashboard", icon=_DASH_COMPOSITE_PNG_ICON,
                tags=["dash_composite_png"],
                callback=CustomJS(args=dict(args),
                                  code=(_DASH_COMPOSITE_JS
                                        + _DASH_COMPOSITE_SAVE_JS))))
    if export is not None:
        # WP-42 CV-3: the save button writes the figure with its key cell
        # (BokehJS's SaveTool exports its own plot alone): a PNG action of
        # the key row in its place.
        tools = [t for t in toolbar.tools if not isinstance(t, SaveTool)]
        if not any("dash_key_png" in (getattr(t, "tags", None) or [])
                   for t in tools):
            tools.append(CustomAction(
                description="Save", icon="save", tags=["dash_key_png"],
                callback=CustomJS(args={"grid": export, "name": filename},
                                  code=_DASH_KEY_PNG_SAVE_JS)))
        toolbar.tools = tools
    if new:
        toolbar.tools = list(toolbar.tools) + new
    return model


def _dash_layout_walk(model, inside=False):
    """``(model, inside_a_grid)`` for *model* and every model its layout
    holds, in reading order: a grid's cells by (row, column), each tab's
    content, a row's or a column's children.  *inside_a_grid* is True
    under a ``GridPlot`` or a figure, so a by() sub-grid and a figure in
    a grid are told apart from a top-level grid (WP-31 H2x)."""
    from bokeh.models import GridBox, GridPlot, Plot, Tabs
    if model is None:
        return
    yield model, inside
    if isinstance(model, (GridPlot, GridBox)):
        kids = sorted((c for c in model.children if c and c[0] is not None),
                      key=lambda c: (c[1], c[2]))
        for c in kids:
            yield from _dash_layout_walk(
                c[0], inside or isinstance(model, GridPlot))
    elif isinstance(model, Tabs):
        for panel in model.tabs:
            yield from _dash_layout_walk(panel.child, inside)
    elif not isinstance(model, Plot):
        for child in getattr(model, "children", None) or []:
            yield from _dash_layout_walk(child, inside)


def _dash_add_composites(roots, header=None, kpis=True):
    """Give every top-level grid under *roots* the composite export (WP-31
    H2x, DECISIONS A30); returns the grids.

    A top-level grid is a ``GridPlot`` or a figure that no grid holds and
    whose shown toolbar has a save button: the dashboard's grid, each
    tab's grid, each layout(bs) item.  Its composite draws the header
    (*header*, two raw strings, for the layout(bs) page whose title is
    markup; else the title and subtitle Divs found under *roots*), every
    filter control, the first ``Tabs``, the KPI cards (none when *kpis*
    is False: under layout(bs) a card is an item of its own, D-53f) and
    the data tables, each drawn where it sits when it is open (D-53d).  The
    action is given their ids, which ``dash_composite_models`` looks up
    in the grid's document when it runs, so it reads their values then
    and only through their properties (BR-53.4); a by() sub-grid keeps
    the grid-alone SVG.
    """
    from bokeh.models import (AbstractSlider, DataTable, Div, GridPlot,
                              InputWidget, Plot, SaveTool, Tabs)
    seen, grids, widgets, kpi_divs, tables = set(), [], [], [], []
    heads, tabs = ["", ""], None
    for root in roots or ():
        for m, inside in _dash_layout_walk(root):
            if id(m) in seen:
                continue
            seen.add(id(m))
            if isinstance(m, (GridPlot, Plot)) and not inside:
                tools = getattr(getattr(m, "toolbar", None), "tools", ())
                if m.toolbar_location is not None and any(
                        isinstance(t, SaveTool) and t.filename
                        for t in tools):
                    grids.append(m)
            elif isinstance(m, Tabs) and tabs is None:
                tabs = m
            elif isinstance(m, DataTable) and "dash_table" in m.tags:
                tables.append(m)
            elif isinstance(m, (InputWidget, AbstractSlider)) and not inside:
                widgets.append(m)
            elif isinstance(m, Div):
                text = m.text or ""
                if text.startswith('<h2 class="db-title"') and not heads[0]:
                    heads[0] = m
                elif (text.startswith('<p class="db-subtitle"')
                      and not heads[1]):
                    heads[1] = m
                elif 'class="db-kpi-card"' in text and kpis:
                    kpi_divs.append(m)
    text = ["", ""]
    if header is not None:
        text = [str(h or "") for h in list(header)[:2]]
        text += [""] * (2 - len(text))
        heads = ["", ""]
    # Ids, not the models: an action's args are references, and a grid
    # whose action held the Tabs or the filters would hold every tab's
    # figures and the filter bar in its reference graph.
    for g in grids:
        save = [t for t in g.toolbar.tools if isinstance(t, SaveTool)][0]
        _dash_name_save(g, save.filename, composite={
            "header": list(text),
            "header_ids": [h.id if h else "" for h in heads],
            "widget_ids": [w.id for w in widgets],
            "tabs_id": tabs.id if tabs is not None else "",
            "kpi_ids": [k.id for k in kpi_divs],
            "table_ids": [t.id for t in tables]})
    return grids


def _dash_print_models(roots, fixed=True):
    """The print layout (WP-31 H2x, D-53e): ``(css or None, CustomJS)``.

    ``_DASH_PRINT_HIDE_CSS`` goes on every shown toolbar and every filter
    control under *roots*.  The hook (named ``dash_print``) is the
    caller's to append to its ``document_ready`` list; it fixes *roots*
    at ``_DASH_PRINT_WIDTH_PX`` while printing and draws every tab of
    each ``Tabs`` under *roots* on a page of its own (D39, D-53e; its
    code is ``_DASH_COMPOSITE_JS`` then ``_DASH_PRINT_HOOK_JS``, its
    args *roots*, the Tabs and the data tables).  With *fixed* False --
    the saved layout(bs) page, whose items sit in dash's own markup --
    it fixes none of them, and *css* (``_DASH_PRINT_CSS``) is returned
    for that page's own ``<style>``, beside ``_DASH_GRID_CSS``: its
    rules name only that markup (on a Bokeh root it would also be a
    stylesheet the two modes' models differ by).
    """
    from bokeh.models import (AbstractButton, AbstractSlider, CustomJS,
                              DataTable, GridPlot, InlineStyleSheet,
                              InputWidget, Plot, Tabs)
    hide = InlineStyleSheet(css=_DASH_PRINT_HIDE_CSS)
    roots = [r for r in (roots or ()) if r is not None]
    seen, tabs, tables = set(), [], []
    for root in roots:
        for m, inside in _dash_layout_walk(root):
            if id(m) in seen:
                continue
            seen.add(id(m))
            if isinstance(m, Tabs):
                tabs.append(m)
            elif isinstance(m, DataTable) and "dash_table" in m.tags:
                tables.append(m)
            if (isinstance(m, (GridPlot, Plot))
                    and m.toolbar_location is not None):
                m.toolbar.stylesheets = list(m.toolbar.stylesheets) + [hide]
            elif (isinstance(m, (InputWidget, AbstractSlider,
                                 AbstractButton)) and not inside):
                m.stylesheets = list(m.stylesheets) + [hide]
    hook = CustomJS(args={"roots": list(roots) if fixed else [],
                          "tabs": tabs, "tables": tables},
                    code=_DASH_COMPOSITE_JS + _DASH_PRINT_HOOK_JS,
                    name="dash_print")
    return (None if fixed else _DASH_PRINT_CSS), hook


def _dash_reflow(grid, stack=True):
    """*grid*, made to fit the width it is given (TR-27.2); returns *grid*.

    A ``gridplot()`` grid sized its columns ``auto``, so no column could be
    narrower than its figure's natural minimum (about 220 px): measured in
    Chrome at a 375 px viewport, layout(3 2) kept two 220 px columns and
    the page was 440 px wide, and a by(foreign) facet under layout(bs) kept
    two 266 px panels side by side, 545 px wide -- figures offscreen,
    although layout(bs) promises that below 768 every item takes the whole
    row.  A 1 x 4 grid overflowed a 768 px window the same way.

    Now every column is an equal share of the grid (``_DASH_BS_TRACK``,
    minmax(0, 1fr)), so a grid can never be wider than its container, and
    a grid of *n* columns whose width is under n x ``_DASH_MIN_COLUMN_PX``
    stacks its cells into one column, each the grid's full width, in
    reading order.  The test is on the grid's own width (a CSS container
    query), not the window's, so a facet grid inside a narrow cell or tab
    stacks too.  The served ``layout(bs)`` GridBox, whose spans already
    shrink, stacks below ``_DASH_BS_STACK_BELOW_PX`` of window, the saved
    layout(bs) page's own breakpoint.  A Row wraps its children onto
    further lines (the filter bar was 411 px at 375); with *stack* (the
    filterposition(left) row) it also stacks them below that breakpoint,
    each at its own height -- a Bokeh row child's flex basis is 0, and
    stacked without ``flex: 0 0 auto`` the grid collapsed to 0 px tall.
    A gridplot grid stacks only with *stack* (WP-45 VF-4: a by() grid at
    its xsize()/ysize() box does not).  Nothing here reads user input: the CSS is built from integers.

    A by() grid's side cells (WP-30 P1.15c: ``dash_by_ytitle``,
    ``dash_by_legend``, ``dash_by_clegend``, each in a column of its own)
    get a ``max-content`` track, so a title or legend column is as wide as
    what it holds rather than a panel's share, and only the columns that
    hold panels count towards the stacking width.

    A ``layout(bs)`` GridBox gets one more stylesheet after this: WP-28
    E14's ``_dash_bs_grid`` appends ``_dash_bs_grid_css()`` to the stacking
    rule this function adds, so the grid takes the saved page's md half
    rows and KPI cell heights between 768 and 991 px too.
    """
    from bokeh.models import GridBox, InlineStyleSheet, Row
    below = int(_DASH_BS_STACK_BELOW_PX) - 0.02
    if isinstance(grid, GridBox):
        css = ("@media (max-width: %.2fpx) { :host { display: flex "
               "!important; flex-direction: column !important; } }" % below)
    elif isinstance(grid, Row):
        css = ":host { flex-wrap: wrap !important; }"
        if stack:
            css += (" @media (max-width: %.2fpx) { :host { flex-direction: "
                    "column !important; height: auto !important; } "
                    ":host > * { flex: 0 0 auto; } }" % below)
    else:
        ncols, total, side_cols, panel_cols = 1, 1, set(), set()
        ruler_cols = set()
        for child in (getattr(grid, "children", None) or ()):
            try:
                col = int(child[2])
                span = int(child[4]) if len(child) >= 5 else 1
            except (TypeError, ValueError, IndexError):
                continue
            total = max(total, col + span)
            nm = str(getattr(child[0], "name", "") or "")
            if nm in ("dash_by_ytitle", "dash_by_legend",
                      "dash_by_clegend", "dash_by_plegend",
                      "dash_by_l2title",
                      "dash_by_r1title", "dash_by_r2title",
                      # WP-41 BY-18: by()'s texts beside the panels.
                      "dash_by_rtext", "dash_by_ltext") and span == 1:
                side_cols.add(col)
            elif nm.startswith("dash_by_yaxis_") and span == 1:
                # WP-41 VF-6: a row's outer y axis, as wide as its labels.
                side_cols.add(col)
            elif nm == "dash_by_ruler":
                ruler_cols.add(col)
            elif not nm.startswith("dash_by_"):
                panel_cols.add(col)
                ncols = max(ncols, col + 1)
        side_cols -= panel_cols
        ruler_cols -= panel_cols | side_cols
        if side_cols or ruler_cols:
            # A by() grid's own title, legend and key columns (WP-30
            # P1.15c) are as wide as what they hold; only the panel
            # columns share the width and decide when it stacks.
            # The stacked view's ruler (_DASH_BY_STACK_JS) keeps a 1 px
            # track, so its width never follows what it was stacked.
            grid.cols = ["max-content" if c in side_cols else
                         "1px" if c in ruler_cols else _DASH_BS_TRACK
                         for c in range(total)]
            ncols = len(panel_cols)
        else:
            grid.cols = _DASH_BS_TRACK
        if ncols < 2 or not stack:
            # WP-45 VF-4: a by() grid held to its xsize() box keeps
            # twoway's array at that size; it never stacks.
            return grid
        css = (":host { container-type: inline-size; } "
               "@container (max-width: %.2fpx) { :host > .bk-GridBox { "
               "display: flex; flex-direction: column; } }"
               % (ncols * int(_DASH_MIN_COLUMN_PX) - 0.02))
    grid.stylesheets = list(grid.stylesheets) + [InlineStyleSheet(css=css)]
    return grid


# ---- The document: order, cells, tabs, header ----------------------------------

def _dash_layout_order(registry, graphs, kpis):
    """Display order of the registered items: the registry, as typed.

    ``dash.ado`` appends every name() -- graph or KPI -- to ONE registry in
    the order the user issued it, so that order is the user's.  A spec with
    no registry (hand-built) falls back to graphs then KPIs in spec order.
    A registered name that is neither is dropped; a graph or KPI the
    registry omits is appended, so nothing vanishes.

    The saved renderer used to put every KPI first whatever the registry
    said -- a Bootstrap hero-row policy that had leaked into every layout
    -- so the same spec placed a card above its graph when saved and below
    it when served.
    """
    gnames = [str((g.get("graph_options") or {}).get("name")
                  or g.get("name") or "") for g in graphs]
    knames = [str(k.get("name") or "") for k in kpis if k.get("name")]
    # An immediate render -- `dash scatter mpg weight, saving()' -- writes
    # ONE graph with no name and no registry; its figure is keyed '' and
    # must still be placed.  Dropping the empty name here produced a
    # saved dashboard with no figure and rc 0, which the certification
    # suite caught and the Python suite, whose every spec is named, did not.
    known = gnames + knames
    order = [n for n in str(registry or "").split() if n in known]
    seen = set(order)
    for n in known:
        if n not in seen:
            order.append(n)
            seen.add(n)
    return order


def _dash_layout_cell(name, figures, facet_map, kpi_divs, gopts_of,
                      image_divs=None):
    """The ONE renderable a registered name owns, or None.

    A faceted graph is one cell: its panels in a sub-grid that honours
    by(, cols(#)).  A plain graph is its figure.  A KPI is its card, and
    an image panel its Div (``image_divs``, WP-33 33-06).  The
    grid AND the tab panels call this,
    in both modes -- the saved tabs used to flatten a faceted graph's
    panels into the tab's own grid, ignoring cols(), while the saved grid
    and the served app nested them.  The sub-grid keeps a toolbar of its
    own, whose save button writes dashboard.png like every grid's.
    """
    if name in facet_map:
        figs = [figures[fk] for fk, _ in facet_map[name] if fk in figures]
        if not figs:
            return None
        # twoway's cells, size and spacing (WP-30 P1.15b): the panels sit
        # where bygraph_g.class places them (_dash_by_positions, empty
        # rows and columns not drawn, as twoway draws none), each drawn at
        # twoway's by() size or iscale() (_dash_by_scale_panel, once per
        # panel), spaced by the scheme's margin by_indiv, compact or
        # imargin(), and -- without aspectratio() -- proportioned so the
        # whole array has the graph's xsize()/ysize() ratio.
        go = gopts_of(name) or {}
        opts = _dash_by_layout_options(go)
        # by()'s shared chrome (WP-30 P1.15c): its legend's and colour
        # key's at() holes count in twoway's full_n, so they move the
        # panels and the size multiplier.
        side = getattr(figs[0], "_dash_by_side", None)
        side = side if isinstance(side, dict) else None
        _cells, _r, _c, extra = _dash_by_positions(
            len(figs), opts,
            legend_at=(side or {}).get("legend_at", 0),
            clegend_at=(side or {}).get("clegend_at", 0))
        cells, nr, nc = extra["drawn"]
        if side is not None:
            # The holes' cells on the drawn grid (no empty row or column).
            used = list(_cells) + [extra[k] for k in ("legend", "clegend")
                                   if k in extra]
            rmap = {v: i for i, v in enumerate(sorted({p[0] for p in used}))}
            cmap = {v: i for i, v in enumerate(sorted({p[1] for p in used}))}
            side["at_cells"] = {k: (rmap[extra[k][0]], cmap[extra[k][1]])
                                for k in ("legend", "clegend") if k in extra}
            nr = max(nr, len(rmap))
            nc = max(nc, len(cmap))
        m = _dash_by_size_mult(go.get("by"), extra["full_n"])
        own_ar = str(go.get("aspectratio", "") or "").strip()
        for f in figs:
            if getattr(f, "_dash_array_ar", None) is None:
                f._dash_array_ar = getattr(f, "aspect_ratio", None) or 0.0
            _dash_by_scale_panel(f, m)
            if not own_ar and f._dash_array_ar:
                f.aspect_ratio = float(f._dash_array_ar) * nr / nc
        # D80 batch 4: one label box height a row, as twoway's.
        _dash_by_label_rows(figs, cells)
        # WP-45 VF-4 (DECISIONS A-1): no panel carries a height bound;
        # the array keeps the graph's shape through _dash_by_fit_hook.
        grid = _dash_tool_order(gridplot([figs], sizing_mode="stretch_width"))
        grid.children = [(f, r, c) for f, (r, c) in zip(figs, cells)]
        # The graph keeps its size: a legend, key or text row shortens the
        # panels, as twoway's does (BUGS.md "A by() legend, key or text
        # row was added under panels that kept their proportion, where
        # twoway shortens the panels"), set as the grid is laid out.
        _fit_cb = None
        if not own_ar and figs[0]._dash_array_ar:
            # WP-45 VF-11: fxsize()/fysize() narrow or shorten the array
            # to # percent of the scheme's reference side (VF-4: twoway's
            # G_fx50_by and G_fy50_by are 2.25 of stcolor's 4.5 in), in
            # nominal px, scaled to the drawn width by the hook (D66).
            _fxy = _dash_by_fxy_px(go, OptionTranslator.size_ref_of(
                figs[0]))
            # WP-45 GW-6: the array is what the graph region holds inside
            # the scheme's margin (unless xsize()/ysize() fix its box).
            _ratio = float(figs[0]._dash_array_ar)
            _gm = getattr(figs[0], "_dash_gmargin", None)
            _gsz = getattr(figs[0], "_dash_gsize", None) or (7.5, 4.5)
            _gbx = _dash_graph_box_in(go, *_gsz)
            _cnom = float((_gbx or _gsz)[0]) * 96.0
            if _gm and _gbx is None:
                _ratio = _dash_inner_ratio(_ratio, _gm)
                _cnom *= 1.0 - (_gm[0] + _gm[1]) / 100.0
            _fit_cb = _dash_by_fit_hook(figs, _ratio, nr, nc, cnom=_cnom,
                                        rows=[rc[0] for rc in cells],
                                        **_fxy)
        elif own_ar:
            # WP-41 BY-18: aspectratio(#) shapes each panel's plot region,
            # as twoway does.
            _dash_by_fit_hook(figs, float(figs[0]._dash_array_ar or 1.0),
                              nr, nc, frame_ar=own_ar)
        _rows_px, _cols_px = _dash_by_spacing(figs[0], opts)
        # WP-41 41-05: each panel's by_indiv margin left and right is its
        # own border (the grid's columns touch), so the panels are
        # twoway's 7 units apart (stcolor: 58.8 px at 1400 x 840,
        # figure_geometry_truth.json G_by_stcolor) and the y title and
        # the y labels' cell, beside them, are not; compact's touch (P1).
        # A panel's own 5 px border no longer adds to it.
        # style(combine) keeps graph combine's own regions (BY-18): its
        # array's padding holds the panels' outer margins already.
        _comb = bool(opts.get("combine"))
        grid.spacing = (_rows_px, _cols_px if _comb else 0)
        _lb, _rb = (0, 0) if _comb else (_cols_px // 2,
                                         _cols_px - _cols_px // 2)
        # D80 batch 9: twoway's margin each side, unrounded, which the
        # width scale draws (stcolor's 3.5 units, 13.44 px: 13 and 14
        # drew a panel 1.6 px narrower at 1400 px).
        _half = 0.0 if _comb else \
            _dash_by_spacing(figs[0], opts, exact=True)[1] / 2.0
        for _f in figs:
            if _comb:
                break
            _f.min_border_left = _lb
            _f.min_border_right = _rb
            _f._dash_by_mb = True
            _f._dash_by_mb_frac = {"min_border_left": _half - _lb,
                                   "min_border_right": _half - _rb}
        # The axis titles, legend and colour key beside the panels (WP-30
        # P1.15c); the overall text then spans every column.
        cn = _dash_by_side_grid(grid, side, nr, nc) if side else nc
        _dash_by_panel_borders(grid.children, _half if not _comb else _lb)
        if not _comb:
            # D80 batch 4: labels at 2-4 o'clock beside their strips.
            _dash_by_beside_borders(grid.children)
            # BUGS.md 11dec2026: BokehJS moves an axis's first and last
            # tick label inside the figure's own canvas, where twoway
            # lets them run into the room between the panels.  Each
            # panel's canvas reaches a fixed whole number of px over that
            # room either side: its borders are wider by them (a length
            # the width scale leaves alone, _dash_by_reach), a negative
            # margin and a wider box keep its plot region where it was,
            # and its border paints no fill (the graph region's own lies
            # under it), so two panels' labels in one room are both
            # drawn.  Only where every panel's graph region is the one
            # fill the graph's region paints under them, with no line of
            # its own, and no panel has a margin of its own (a label
            # strip beside it).
            _fill0 = str(getattr(figs[0], "_dash_gfill_outer", None)
                         or figs[0].border_fill_color or "").lower()
            _e0 = int(_lb)
            if _e0 > 0 and all(
                    str(_f.border_fill_color or "").lower() == _fill0
                    and str(getattr(_f, "_dash_gfill_outer", None)
                            or _fill0).lower() == _fill0
                    and (_f.border_fill_alpha is None
                         or _f.border_fill_alpha >= 1)
                    and getattr(_f, "border_line_color", None) is None
                    and not any(str(_k).startswith(("margin", "min-width"))
                                for _k in dict(_f.styles or {}))
                    for _f in figs):
                for _f in figs:
                    _f.min_border_left += _e0
                    _f.min_border_right += _e0
                    _f._dash_by_reach = _e0
                    _f.border_fill_alpha = 0.0
                    _f.styles = {**dict(_f.styles or {}),
                                 "margin-left": "-%dpx" % _e0,
                                 "margin-right": "-%dpx" % _e0,
                                 "min-width": "calc(100%% + %dpx)"
                                 % (2 * _e0)}
        if _comb and int(_cols_px) > 0:
            # BUGS.md 12dec2026: a combined graph's panel ends 1 px past
            # its plot region, and a marker or arrow label running past
            # it was cut there (biplot, separate: "mpg" drawn "m"); twoway
            # draws it into the room beside the panel.  A panel with such
            # labels reaches over the room between the columns on its
            # right, as a by() panel does (above), on the same conditions.
            _fill0 = str(getattr(figs[0], "_dash_gfill_outer", None)
                         or figs[0].border_fill_color or "").lower()
            _e0 = min(int(_cols_px), 40)
            if all(str(_f.border_fill_color or "").lower() == _fill0
                   and (_f.border_fill_alpha is None
                        or _f.border_fill_alpha >= 1)
                   and getattr(_f, "border_line_color", None) is None
                   and not any(str(_k).startswith(("margin", "min-width"))
                               for _k in dict(_f.styles or {}))
                   for _f in figs):
                for _f in figs:
                    if any(getattr(_m, "visible", True)
                           for _m in (_f.right or ())) or not any(
                            _DASH_MLABEL_TAG in (getattr(getattr(
                                _r, "glyph", None), "tags", None) or ())
                            for _r in _f.renderers):
                        continue
                    _cur = _f.min_border_right if isinstance(
                        _f.min_border_right, int) else (
                        _f.min_border if isinstance(_f.min_border, int)
                        else 5)
                    _f.min_border_right = _cur + _e0
                    _f.border_fill_alpha = 0.0
                    _f.styles = {**dict(_f.styles or {}),
                                 "margin-right": "-%dpx" % _e0,
                                 "min-width": "calc(100%% + %dpx)" % _e0}
        # A row's outer y axis (VF-6) is a copy of a panel's axis made
        # before the panels took by()'s size: it takes it now, once.
        for _ch in list(grid.children):
            if str(getattr(_ch[0], "name", "") or "").startswith(
                    "dash_by_yaxis_"):
                _dash_by_scale_panel(_ch[0], m)
        if side and side.get("hook") is not None:
            # The stacked view's ruler, a column of its own (see
            # _DASH_BY_STACK_JS).
            ruler = side["hook"].args.get("ruler")
            if getattr(ruler, "name", None) == "dash_by_ruler":
                grid.children = _dash_by_ruler_column(grid.children, ruler)
                cn += 1
        # by()'s overall text above and below the panels (WP-30 P1.15a).
        _dash_by_frame_grid(grid, getattr(figs[0], "_dash_by_chrome", None),
                            cn)
        _dash_by_band_sheet(grid, go.get("by"),
                            getattr(figs[0], "_dash_scheme", None),
                            figs[0].border_fill_color)
        if not _comb:
            _dash_by_row_gaps(grid.children, _rows_px)
        # WP-42 CV-3: by(, ilegends)'s panels each keep their key cell
        # (_dash_by_keys), drawn beside the panel.
        from bokeh.models import CustomJS
        _kids = list(grid.children)
        for _i, _ch in enumerate(_kids):
            _kc = getattr(_ch[0], "_dash_key_cell", None)
            if _kc is None or type(_ch[0]).__name__ != "figure":
                continue
            _kc.sizing_mode = None
            _kc.width_policy, _kc.height_policy = "fixed", "max"
            _kcb = CustomJS(args={"fig": _ch[0], "cell": _kc, "vert": True,
                                  "ar": 0.0}, code=_DASH_KEY_CELL_JS)
            for _p in ("outer_height", "inner_height"):
                _ch[0].js_on_change(_p, _kcb)
            _kids[_i] = (row(_ch[0], _kc, sizing_mode="stretch_both"),) \
                + tuple(_ch[1:])
        grid.children = _kids
        # WP-41 BY-2: by(, scale(#)) scales by()'s overall cells -- its
        # texts, the outer axis titles, the legend and the colour key --
        # once; the panels took it in their size multiplier above.
        _bys = _dash_by_scale_mult(go.get("by"))
        if _bys != 1.0:
            _own = set()
            for f in figs:
                _own |= {id(x) for x in f.references()}
            for _ch in list(grid.children):
                if id(_ch[0]) not in _own:
                    _dash_apply_scale(_ch[0], _bys, keep=_own)
        # D80 batch 9: the first column's strips at 8-10 o'clock left of
        # the outer y axis, as twoway draws them.
        _hosts = [] if _comb else _dash_by_left_strips(
            grid.children, (side or {}).get("hook"), _half, m)
        _hosted = bool(_hosts)
        if _hosted:
            # The save button's picture paints the grid's cells in their
            # order, not the page's stacking: an outer y axis cell that
            # draws a strip goes after every other, so its clear canvas
            # is painted over the y title's opaque one it reaches across,
            # as the page stacks it.
            _ids = {id(c) for c in _hosts}
            grid.children = [c for c in grid.children if id(c[0]) not in _ids] \
                + [c for c in grid.children if id(c[0]) in _ids]
        # D86 (S3 batch 4): the shared y title at twoway's place and gap,
        # from the cells' final sizes.
        # Hosted, the strip follows twoway's unrounded margin past the
        # title's box (Y12: 339.36 of 5400); the labels' place, measured
        # with the whole px (D86), keeps them.
        _ytc = _dash_by_ytitle_room(grid.children,
                                    _half if _hosted else _lb, m,
                                    hosted=_hosted)
        if not _comb:
            # twoway's room before the y labels with no y title, and
            # round a panel that draws its own y axis.
            _dash_by_axis_room(grid.children, _half, m, _ytc is not None,
                               hosted=_hosted)
        # D80 batch 9: the outer y axis's labels twoway's room from the
        # plot regions.
        _dash_by_yaxis_span(grid.children)
        # WP-45 VF-4: xsize()/ysize() hold the array to the box's width
        # (its height follows through _dash_by_fit_hook's ratio).
        _box = _dash_graph_box_in(go, *(getattr(figs[0], "_dash_gsize",
                                                None) or (7.5, 4.5)))
        if _box is not None:
            _bw = int(round(_box[0] * 96.0))
            grid.styles = {**dict(grid.styles or {}), "width": f"{_bw}px",
                           "max-width": f"{_bw}px"}
        _gm = getattr(figs[0], "_dash_gmargin", None) if _box is None \
            else None
        _dash_fxy_size(grid, gopts_of(name) or {}, gmargin=_gm,
                       gsize=(_box or getattr(figs[0], "_dash_gsize", None)
                              or (7.5, 4.5)),
                       ref_in=OptionTranslator.size_ref_of(figs[0]))
        # D66: the graph drawn as one picture, its array's width against
        # the graph's inch width (WP-45 VF-4: an fxsize() array's own).
        _gw = (_box[0] if _box is not None else
               (getattr(figs[0], "_dash_gsize", None) or (7.5, 4.5))[0])
        if _gm:
            _gw = _gw * (1.0 - (_gm[0] + _gm[1]) / 100.0)
        _gw = float(_gw) * 96.0
        if getattr(grid, "_dash_fx_px", None):
            _gw = float(grid._dash_fx_px)
        _dash_width_scale(figs[0], [grid], _gw,
                          OptionTranslator.size_ref_of(figs[0]), grid=grid)
        # WP-45 VF-4: an fxsize() array keeps its panels side by side, as
        # twoway's, however narrow it is drawn.  So does a panel grid
        # (gladder, qladder): Stata's graph combine keeps its columns at
        # any size (WP-54, 10dec2026).
        cell = _dash_name_save(_dash_reflow(
            grid, stack=_box is None
            and not getattr(grid, "_dash_fx_px", None)
            and _dash_panel_grid(gopts_of(name) or {}) is None))
        _fxy_wrap = _gm and (getattr(grid, "_dash_fx_px", None)
                             or getattr(grid, "_dash_fy_px", None))
        if _fxy_wrap:
            # WP-45 VF-4: fxsize()/fysize() keep the graph's size, the
            # array inside it centred: the graph region is a column of its
            # own round the narrowed or shortened grid.
            cell = column(cell, sizing_mode="stretch_width")
        if _gm:
            # WP-45 GW-6: the scheme's graph margin round the array, with
            # graphregion(margin())'s change; the fit hook keeps the
            # graph's shape over what the two leave.
            # WP-41 41-05: the first panel row's by_indiv top margin
            # (stcolor 1.2 units) between the graph margin and its label
            # strips, as twoway's (G_by_stcolor: the strips at 39.5 px of
            # 840, the margin 29.4); the rows below are the grid's row
            # spacing apart.
            _top = 0.0 if _comb else _rows_px / 2.0 / (
                OptionTranslator.PT_PER_RS * OptionTranslator.PX_PER_PT)
            _sch = getattr(figs[0], "_dash_scheme", None)
            _gm = list(_gm)
            _gm[3] += _top * _dash_short_side_share(
                go, _sch if _sch is not None else SchemeParser.fallback())
            cell = _dash_graph_region_box(cell, _gm,
                                          figs[0].border_fill_color)
            # WP-45 GW-6: the graph region's outline round the array, in
            # the scheme's line (by()'s own regions are the panels').
            _dash_graph_outline(cell, None, _sch,
                                OptionTranslator.size_ref_of(figs[0]) / 4.0)
            if _fxy_wrap:
                _gs = getattr(figs[0], "_dash_gsize", None) or (7.5, 4.5)
                cell.styles = {**dict(cell.styles or {}),
                               "aspect-ratio": "%.6g / %.6g" % (
                                   float(_gs[0]), float(_gs[1])),
                               "justify-content": "center"}
                if _fit_cb is not None and _fit_cb.args.get("fy_px"):
                    # The first row's by_indiv top margin is the region's
                    # padding: the array's own height is the rest.
                    _fit_cb.args = dict(_fit_cb.args, fy_px=max(
                        1.0, float(_fit_cb.args["fy_px"])
                        - _top * _dash_short_side_share(go, _sch if _sch
                                                        is not None else
                                                        SchemeParser
                                                        .fallback())
                        / 100.0 * float(_gs[0]) * 96.0))
            if own_ar:
                # WP-41 41-05: aspectratio()'s panels leave height over;
                # twoway centres the array in it (figure_geometry_truth
                # .json P5: the strips 63.7 px down at 1400 x 840).
                _gs = getattr(figs[0], "_dash_gsize", None) or (7.5, 4.5)
                cell.styles = {**dict(cell.styles or {}),
                               "aspect-ratio": "%.6g / %.6g" % (
                                   float(_gs[0]), float(_gs[1])),
                               "align-items": "center"}
            _cb = _fit_cb
            if _cb is not None and figs[0]._dash_array_ar:
                _cb.args = dict(_cb.args, ratio=_dash_inner_ratio(
                    float(figs[0]._dash_array_ar), cell._dash_gm_total))
        # A by() graph's data table, once under its grid (WP-31 H2t, D6).
        tbl = getattr(figs[0], "_dash_table", None)
        return column(cell, *tbl, sizing_mode="stretch_width") if tbl \
            else cell
    if name in figures:
        _dash_fxy_size(figures[name], gopts_of(name) or {})
        # A graph's data table under its figure (WP-31 H2t).
        tbl = getattr(figures[name], "_dash_table", None)
        # WP-60 60-07: its overview strip, under it (x) or beside it (y).
        # (A generated app holds this function's copy and no tools.)
        _ov = (_dash_tool_overview_strip(figures[name])
               if "_dash_tool_overview_strip" in globals() else None)
        if _ov and _ov[1] == "x":
            tbl = (_ov[0],) + tuple(tbl or ())
        _nom = getattr(figures[name], "_dash_nominal_px", None)
        _gm = getattr(figures[name], "_dash_gmargin", None)
        # WP-42 CV-3: the figure and its colour key cell, the key inside
        # the graph region as twoway draws it.
        _kcell = getattr(figures[name], "_dash_key_cell", None)
        _kw = _dash_key_wrap(figures[name], gopts_of(name) or {})
        _cell = _kw
        if _nom and getattr(figures[name], "sizing_mode", None) != "fixed":
            _f = figures[name]
            # S3 batch 15: the canvas's reach past the graph region's
            # padding (a wide legend's plot column), as a share of the
            # canvas's nominal width.
            # BUGS.md 12dec2026: a marker or arrow label that runs past
            # the plot region on the right is drawn into the graph
            # region's margin, as twoway draws it (the canvas ended 1 px
            # past the plot region and cut it there): the canvas reaches
            # over the right margin and the figure's right border takes
            # the margin's px, so the plot region stays where it was.
            # Not where the right side holds an axis or a legend, or the
            # plot region's shape is fixed: their room is not the border's.
            _lreach = None
            if _gm and _kw is _f and _gm[1] > 0 \
                    and not getattr(_f, "_dash_reach", 0.0) \
                    and not any(getattr(_m, "visible", True)
                                for _m in (_f.right or ())) \
                    and _dash_frame_aspect(gopts_of(name) or {}) is None \
                    and any(_DASH_MLABEL_TAG in (getattr(getattr(
                        _r, "glyph", None), "tags", None) or ())
                        for _r in _f.renderers):
                _lpx = float(_nom[0]) * _gm[1] / 100.0
                _lcur = _f.min_border_right if isinstance(
                    _f.min_border_right, int) else (
                    _f.min_border if isinstance(_f.min_border, int) else 5)
                _f._dash_reach = _lpx / (
                    OptionTranslator.size_ref_of(_f) / 4.0)
                _f.min_border_right = int(_lcur + round(_lpx))
                _lreach = [_f, "min_border_right", _lpx, "int",
                           -float(_lcur)]
            _rch = _dash_reach_share(
                _f, float(_nom[0]) * (1.0 - (_gm[0] + _gm[1]) / 100.0),
                OptionTranslator.size_ref_of(_f)) \
                if (_gm and _kw is _f) else 0.0
            if _gm:
                # WP-45 GW-6: the graph region keeps the graph's shape and
                # draws the scheme's margin as its CSS padding round the
                # figure, which keeps what the margin leaves.  The padding
                # is a box's of its own: BokehJS lays a figure out in its
                # whole box, padding included, but draws on a canvas only
                # the padding's inside, so a padded figure lost its bottom
                # and right margin's worth -- its x labels, x title and
                # colour key labels (BUGS.md "A graph's canvas ended
                # before its own x axis, x title and colour key labels").
                _cell = getattr(_f, "_dash_region_cell", None)
                if _cell is None:
                    if isinstance(_f.aspect_ratio, (int, float)) \
                            and _f.aspect_ratio > 0:
                        _f.aspect_ratio = _dash_inner_ratio(
                            float(_f.aspect_ratio), _gm) * (1.0 + _rch)
                        # In the box's flex column a figure's fixed
                        # height would be its flex basis, over its ratio.
                        _f.height_policy = "fit"
                    _cell = column(_kw, sizing_mode="stretch_width")
                    _dash_graph_region_box(_cell, _gm, getattr(
                        _f, "_dash_gfill_outer", None) or _f.border_fill_color)
                    # WP-45 GW-6: the graph region's outline at its edge.
                    _dash_graph_outline(
                        _cell, _f, getattr(_f, "_dash_scheme", None),
                        OptionTranslator.size_ref_of(_f) / 4.0)
                    _f._dash_region_cell = _cell
                # D66: the graph drawn as one picture (the figure's width
                # against what the margin leaves of the graph's inch width).
                _nw = float(_nom[0]) * (1.0 - (_gm[0] + _gm[1]) / 100.0) \
                    * (1.0 + _rch)
            else:
                # D66: the graph drawn as one picture (its box's width
                # against the graph's inch width).
                _nw = float(_nom[0])
            _wmodels = [_f]
            if _kcell is not None and _kw is not _f:
                if not getattr(_kcell, "_dash_key_ring0", None):
                    _nw = _dash_key_hold_shape(_f, _kcell, _nw)
                _wmodels.append(_kcell)
            _wcb = _dash_width_scale(_f, _wmodels, _nw,
                                     OptionTranslator.size_ref_of(_f))
            if _wcb is not None and _lreach is not None:
                # the border follows the margin it stands for
                _wcb.args = dict(_wcb.args, entries=list(
                    _wcb.args["entries"]) + [_lreach])
            if _wcb is not None and len(_wmodels) > 1:
                # The cell's thickness scales with its text (D66), and so
                # does the figure's border on its side (the plot region to
                # the key).
                _fb = []
                _bs = getattr(_f, "_dash_key_border", None)
                if _bs:
                    _p = "min_border_" + _bs
                    _fb = [[_f, _p, float(getattr(_f, _p) or 0), "int"]]
                _wcb.args = dict(_wcb.args, entries=list(
                    _wcb.args["entries"]) + _dash_key_scale_entries(_kcell)
                    + _fb)
        elif _nom:
            # A box at 96 px an inch: twoway's unit only (the figure's
            # width is what the box's graph margin leaves, WP-45 GW-6).
            _bm = getattr(figures[name], "_dash_box_margin", None) or [0.0] * 4
            _fnw = float(_nom[0]) - _bm[0] - _bm[1]
            # S3 batch 15: the canvas's reach, in px of the box.
            _rch = _dash_reach_share(
                figures[name], _fnw,
                OptionTranslator.size_ref_of(figures[name])) \
                if _kw is figures[name] else 0.0
            _dash_width_scale(figures[name], [figures[name]],
                              _fnw * (1.0 + _rch),
                              OptionTranslator.size_ref_of(figures[name]))
        if getattr(figures[name], "sizing_mode", None) == "fixed":
            _bm = getattr(figures[name], "_dash_box_margin", None)
            if _bm and any(v > 0 for v in _bm):
                # WP-45 GW-6: the box's graph region -- the scheme's
                # margin in px round the figure, its fill and outline.
                _f = figures[name]
                _rc = getattr(_f, "_dash_region_cell", None)
                if _rc is None:
                    # Its own size is the figure's and the padding's (a
                    # fixed sizing mode would ask for a width and height).
                    _rc = column(_kw)
                    _rc.styles = {
                        "padding": "%.4gpx %.4gpx %.4gpx %.4gpx" % (
                            _bm[3], _bm[1], _bm[2], _bm[0]),
                        "box-sizing": "content-box",
                        "background-color": str(getattr(
                            _f, "_dash_gfill_outer", None)
                            or _f.border_fill_color),
                        "flex": "0 0 auto"}
                    if getattr(_f, "_dash_reach_px", None):
                        # S3 batch 15: the canvas's reach is clipped at
                        # the graph's edge.
                        _rc.styles = dict(_rc.styles, overflow="hidden")
                    _rc.tags = ["dash_graph_region"]
                    _dash_graph_outline(
                        _rc, _f, getattr(_f, "_dash_scheme", None),
                        OptionTranslator.size_ref_of(_f) / 4.0)
                    _f._dash_region_cell = _rc
                _kw = _rc
            # WP-45 VF-4: a figure at its xsize()/ysize() box keeps its
            # size in a narrower cell, which scrolls sideways (the page
            # does not).
            _out = column(_kw, *(tbl or ()),
                          sizing_mode="stretch_width",
                          styles={"overflow-x": "auto", "max-width": "100%"})
        else:
            _out = column(_cell, *tbl, sizing_mode="stretch_width") \
                if tbl else _cell
        if _ov and _ov[1] == "y":
            from bokeh.layouts import row as _ov_row
            _out.styles = {**dict(_out.styles or {}), "flex": "1 1 0",
                           "min-width": "0"}
            _out = _ov_row(_out, _ov[0], sizing_mode="stretch_width")
        return _out
    if name in kpi_divs:
        return kpi_divs[name]
    return (image_divs or {}).get(name)


def _dash_parse_tabs(tabs_str, all_names, limit=None):
    """``'Title: a b, layout(1 2) / Title2: c'`` -> ``[(title, [names],
    layout or None)]``, or None.

    Tab titles are the user's text, verbatim; a title ends at the tab's
    first colon and its names at the first comma after it.  What follows
    that comma is the tab's own ``layout()``, in the grid (``rows cols``)
    or the placement (``name:row,col ...``) form over the tab's names
    (WP-31 D14); a tab without one keeps its automatic grid.  Only
    registered names are accepted, so a tabs() option cannot place
    something that was never registered.  dash.ado refuses an unknown name
    and a per-tab layout() it cannot read (Mata ``_dash_tabs_refusal``);
    for a spec that did not come through it, the names are dropped and the
    layout drawn as the automatic grid, each with one note -- they were
    dropped without a word.  At most *limit* tabs are kept (the ``tabs``
    limit, its default when None): a name may sit in any number of tabs,
    so tabs() alone could ask for thousands -- 3,000 took 14.4 s --
    whatever the registry holds.
    """
    if limit is None:
        limit = _DASH_LIMITS["tabs"][0]
    if not tabs_str or not str(tabs_str).strip():
        return None
    valid = set(all_names)
    result, unknown, bad = [], [], []
    for i, segment in enumerate(str(tabs_str).split("/")):
        segment = segment.strip()
        if not segment:
            continue
        if ":" in segment:
            raw_title, _, body = segment.partition(":")
            title = raw_title.strip()
        else:
            body, title = segment, "Tab %d" % (i + 1)
        body, comma, opts = body.partition(",")
        items = [x.strip() for x in body.split() if x.strip()]
        for x in items:
            if x not in valid and x not in unknown:
                unknown.append(x)
        safe = [x for x in items if x in valid]
        layout = None
        if comma:
            layout = _dash_tab_layout(opts, items)
            if layout is None:
                bad.append(f"{_dash_display(title)}: {_dash_display(opts.strip())}")
        if safe:
            result.append((title, safe, layout))
    if unknown:
        listed = ", ".join(_dash_display(n) for n in unknown)
        verb = "is not a registered graph or KPI card" if len(unknown) == 1 \
            else "are not registered graphs or KPI cards"
        _dash_warn_once(
            ("tabs", "unknown"),
            f"dash: tabs(): {listed} {verb}, so "
            f"{'it is' if len(unknown) == 1 else 'they are'} not placed.",
            stacklevel=3)
    if bad:
        _dash_warn_once(
            ("tabs", "layout"),
            f"dash: tabs(): {'; '.join(bad)} is not layout() in the "
            f"rows cols or name:row,col form over the tab's own names, each "
            f"cell used once; the tab is drawn in its automatic grid.",
            stacklevel=3)
    if len(result) > limit:
        _dash_warn_once(
            ("limit", "tabs"),
            f"dash: tabs() has {len(result):,} tabs, more than the "
            f"{limit:,} a dashboard draws; the first {limit:,} are drawn. "
            f"{_dash_limit_hint('tabs', 'draw more', start=True)}.",
            stacklevel=3)
        result = result[:limit]
    return result or None


def _dash_tab_layout(opts, names):
    """A tab's ``layout()`` value from the text after its first comma, or
    None when that text is not one ``layout()`` in the grid or placement
    form over *names*, each name and each cell placed once (WP-31 D14;
    dash.ado's ``_dash_tabs_refusal`` refuses the same texts)."""
    m = re.fullmatch(r"\s*layout\((.*)\)\s*", str(opts or ""), re.S)
    if not m:
        return None
    lay = m.group(1).strip(_DASH_ASCII_BLANKS)
    if _dash_grid_dims(lay):
        return lay
    pairs = re.findall(r"([A-Za-z_]\w*)\s*:\s*(\d+)\s*,\s*(\d+)", lay,
                       re.ASCII)
    if not pairs or re.sub(r"[A-Za-z_]\w*\s*:\s*\d+\s*,\s*\d+", "", lay,
                           flags=re.ASCII).strip(_DASH_ASCII_BLANKS):
        return None
    seen, cells = set(), set()
    for n, r, c in pairs:
        cell = (r.lstrip("0") or "0", c.lstrip("0") or "0")
        if n not in names or n in seen or cell in cells:
            return None
        seen.add(n)
        cells.add(cell)
    return lay


def _dash_tab_panels(tabs_spec, cell_of):
    """``(Tabs or None, registered names placed)`` from ``[(title, [names],
    layout)]`` (``_dash_parse_tabs``).  Each tab is the grid
    ``_dash_tab_grid`` lays out of the cells its names own, with its own
    toolbar, whose save button writes that tab's grid to dashboard.png."""
    from bokeh.models import TabPanel, Tabs
    panels, placed = [], set()
    for title, names, *rest in (tabs_spec or []):
        layout = rest[0] if rest else None
        if not any(cell_of(n) is not None for n in names):
            continue
        placed.update(names)
        rows = _dash_tab_grid(names, layout, cell_of)
        panels.append(TabPanel(
            child=_dash_one_toolbar(_dash_name_save(_dash_reflow(_dash_tool_order(gridplot(rows, sizing_mode="stretch_width"))))),
            title=title))
    if not panels:
        return None, placed
    # WP-31 K6: the strip is a named region; its header row becomes the
    # tablist, and each header a tab, in _DASH_TABS_KEYS_JS.
    return Tabs(tabs=panels, sizing_mode="stretch_width",
                html_attributes={"role": "region",
                                 "aria-label": "Dashboard tabs"}), placed


# ---- layout(bs): one reading of the rows, for both render modes ------------

def _dash_is_bs_layout(layout_opt):
    """True when *layout_opt* asks for the Bootstrap grid.

    Bootstrap layouts start with the literal token ``bs`` (case-insensitive),
    optionally followed by a colon and an explicit column-span
    specification::

        layout(bs)                              # auto layout
        layout(bs: k1=3 k2=3 / s1=8 h1=4)       # explicit layout

    A value that reads whole as placements or a grid is not one, whatever
    its first letters: every reader took any value starting with ``bs``
    for the Bootstrap form, so ``layout(bsales:1,1 g2:1,2)`` -- a graph
    named bsales, placed -- was refused by dash.ado and drawn as
    layout(bs) by both modes (measured 23sep2026).  dash.ado's Mata
    ``_dash_layout_refusal`` reads it by the same rule.
    ``_dash_layout_check`` has already made any other value that starts with
    ``bs`` plain ``bs``.
    """
    text = str(layout_opt or "").strip(_DASH_ASCII_BLANKS)
    return text[:2].lower() == "bs" and _dash_layout_cells(text) is None


def _dash_auto_bs_layout(all_names, kpi_names, figures=None):
    """Generate an automatic Bootstrap layout.

    KPI cards are placed in a first row with equal column spans (up to 4 per
    row).  Graphs fill the rows after them: a graph at least 2.5 times as
    wide as it is tall takes a row of its own; of the rest, one alone takes
    the whole row, and otherwise they go two to a row (``col-6`` each) --
    three (``col-4``) when there are five or more and none is at least 1.8
    times as wide as it is tall.

    Only the names in *all_names* are laid out.  A KPI card in *kpi_names*
    that *all_names* does not hold -- one tabs() placed, which both modes
    leave out of the grid -- used to get a row anyway: the saved page drew
    the card in its tab and again, full width, in the grid.

    Args:
        all_names:  All dashboard element names in display order.
        kpi_names:  The names of *all_names* that are KPI cards.
        figures:    ``{figure key: figure}``; a graph's aspect ratio decides
                    how many share a row.  None reads every ratio as 0.

    Returns:
        A list of rows, each row being a list of ``(name, col_span)`` tuples.
    """
    _present = set(all_names)
    kpi_names = [n for n in kpi_names if n in _present]
    graph_names = [n for n in all_names if n not in kpi_names]
    rows: list[list[tuple[str, int]]] = []

    # ---- KPI row(s) ----
    if kpi_names:
        n_kpis = len(kpi_names)
        # A KPI card has no aspect ratio to derive a count from -- four
        # per row is a legibility judgement, not a derivable quantity, so
        # it is a named constant rather than a bare literal.
        per_row = min(n_kpis, _MAX_KPIS_PER_ROW)
        span = max(1, 12 // per_row)
        for i in range(0, n_kpis, per_row):
            chunk = kpi_names[i : i + per_row]
            rows.append([(name, span) for name in chunk])

    # ---- Graph row(s) ----
    if graph_names:
        n_graphs = len(graph_names)  # noqa: F841  # kept as written (S60 baseline: no behaviour change in a lint pass)
        # Derived from each figure's OWN proportions, not from the
        # count alone and not from the widest figure on the dashboard: a
        # panel wide enough to need a full row should take one without
        # pushing every other graph onto a row of its own.
        def _ar_of(nm):
            _f = (figures or {}).get(nm)
            if _f is None:
                # A by() graph's panels are keyed <name>__by__<k>; the
                # graph's ratio is its array's (WP-30 P1.15b, REM-10-03).
                _pre = f"{nm}__by__"
                _ks = sorted(int(k[len(_pre):]) for k in (figures or {})
                             if k.startswith(_pre) and k[len(_pre):].isdigit())
                if _ks:
                    _f = figures[f"{_pre}{_ks[0]}"]
                    _a = getattr(_f, "_dash_array_ar", None)
                    if _a:
                        return float(_a)
            _a = getattr(_f, "aspect_ratio", None) if _f else None
            if not _a and _f is not None and \
                    getattr(_f, "sizing_mode", None) == "fixed" and \
                    getattr(_f, "width", None) and getattr(_f, "height", None):
                # WP-45 VF-4: a figure at its xsize()/ysize() box.
                _a = float(_f.width) / float(_f.height)
            return float(_a) if _a else 0.0

        _wide = [n for n in graph_names if _ar_of(n) >= 2.5]
        _rest = [n for n in graph_names if n not in _wide]

        for name in _wide:
            rows.append([(name, 12)])

        if _rest:
            n_rest = len(_rest)
            if n_rest == 1:
                per_row = 1
            elif max((_ar_of(n) for n in _rest), default=0.0) >= 1.8:
                per_row = min(2, n_rest)
            elif n_rest <= 4:
                per_row = 2
            else:
                per_row = 3
            span = max(1, 12 // per_row)
            for i in range(0, n_rest, per_row):
                chunk = _rest[i : i + per_row]
                rows.append([(name, span) for name in chunk])

    return rows if rows else [[(n, 12 // max(1, len(all_names))) for n in all_names]]


def _dash_parse_bs_layout(layout_opt, all_names, kpi_names, figures=None):
    """Parse a Bootstrap layout string into rows of ``(name, col_span)`` pairs.

    Syntax::

        bs                              # automatic layout
        bs: name=N ...                  # explicit; / separates rows
        bs: k1=3 k2=3 / s1=8 h1=4

    Column spans are integers in ``[1, 12]``.  Items missing from the spec
    that are present in *all_names* are appended as full-width (``col-12``)
    entries after the last explicit row.

    The saved page and the served app both lay their grid out from what this
    returns: the saved page as rows of ``db-col-lg-N`` cells, the served app
    through ``_dash_bs_grid``.

    Security:
        Name tokens are validated against *all_names*; unknown tokens are
        dropped here.  Span values are clamped to ``[1, 12]``.  Both are
        reported before this runs, by ``_dash_layout_check`` (dash.ado
        refuses them).

    Args:
        layout_opt:  The raw ``layout()`` option string, must start with ``bs``.
        all_names:   The names the grid holds, in display order: the
                     registry as typed, less what tabs() placed.
        kpi_names:   The KPI card names, for the automatic layout.
        figures:     ``{figure key: figure}``, for the automatic layout.

    Returns:
        List of rows, each a list of ``(name, col_span)`` tuples.
    """
    stripped = layout_opt.strip()
    # Pure "bs" or "bs " — auto layout
    if re.match(r"^bs\s*$", stripped, re.IGNORECASE):
        return _dash_auto_bs_layout(all_names, kpi_names, figures)

    # Explicit: "bs: <spec>"
    m = re.match(r"^bs\s*:\s*(.+)$", stripped, re.IGNORECASE | re.DOTALL)
    if not m:
        return _dash_auto_bs_layout(all_names, kpi_names, figures)

    spec_str = m.group(1)
    valid_names = set(all_names)
    placed: set[str] = set()
    rows: list[list[tuple[str, int]]] = []

    for row_str in spec_str.split("/"):
        row: list[tuple[str, int]] = []
        for token in row_str.split():
            token = token.strip()
            if not token:
                continue
            if "=" in token:
                parts = token.split("=", 1)
                name = parts[0].strip()
                try:
                    span = max(1, min(12, int(parts[1].strip())))
                except (ValueError, TypeError):
                    span = 6
            else:
                name = token
                span = 6  # default span when not specified
            # Security: only accept names present in the registry -- and
            # each once, at its first place.  A repeated name was placed
            # again for every repeat: 100,000 repeats made an 18.1 MB saved
            # page of duplicate element ids (WP-21, test_adversarial_matrix).
            if name in valid_names and name not in placed:
                row.append((name, span))
                placed.add(name)
        if row:
            rows.append(row)

    # Append any names not mentioned in the spec as full-width rows
    unplaced = [n for n in all_names if n not in placed]
    for name in unplaced:
        rows.append([(name, 12)])

    return rows if rows else _dash_auto_bs_layout(all_names, kpi_names, figures)


def _dash_bs_cell_classes(span, is_kpi, first):
    """The Bootstrap classes one served ``layout(bs)`` cell carries.

    Built only from *span* (an int, clamped 1-12 as ``_dash_bs_grid_cells``
    clamps it), *is_kpi* and *first* -- never from the cell's name -- so a
    hostile registered name cannot reach a class or the stylesheet
    (BR-10.8).  ``db-bs-cell`` and, on the first placed cell of each bs row,
    ``db-bs-first`` are read by ``_dash_bs_grid_css``'s stylesheet, which
    turns Bokeh's explicit grid placement into the saved page's flex-wrap
    reflow between 768 and 991 px; ``db-col-md-N``/``db-col-lg-N`` and, for
    a KPI card, ``db-cell-h-*`` are the saved page's own classes
    (``_render_bootstrap_html``), read by the same stylesheet's numbers.

    Args:
        span:   The cell's 12-column span at the large breakpoint.
        is_kpi: Whether the cell is a KPI card (a cell height class only
            applies to those, as on the saved page).
        first:  Whether this is the first placed cell of its bs row (a name
            ``_dash_bs_grid_cells`` dropped, or a repeat, is never first).

    Returns:
        A list of class names.
    """
    span = min(_DASH_BS_COLUMNS, max(1, int(span)))
    classes = ["db-bs-cell", "db-col-md-%d" % _md_span(span),
              "db-col-lg-%d" % span]
    if is_kpi:
        classes.append("db-cell-h-%s" % _cell_height_class(span))
    if first:
        classes.append("db-bs-first")
    return classes


def _dash_tool_order(grid):
    """*grid*'s toolbar with its tools in a fixed order; returns *grid*.

    ``gridplot()`` gathers the toolbars of the plots in each cell through
    ``select()``, which walks a set: for a cell holding more than one plot
    (a figure beside its colour key, a by() graph's own grid) the order of
    their tools, and so the order inside each grouped tool and the order of
    two groups of one kind of tool (a by() graph's two hover groups),
    followed the addresses Python gave the plots.  Each grouped tool's
    members are put in the order they were made, and neighbouring groups of
    one kind of tool in the order of their first-made member.  Tools of
    different kinds keep their places.  A model with no toolbar is returned
    as it is."""
    from bokeh.models import ToolProxy
    toolbar = getattr(grid, "toolbar", None)
    tools = list(getattr(toolbar, "tools", None) or ())
    if not tools:
        return grid

    def kind(t):
        return type(t.tools[0]) if isinstance(t, ToolProxy) and t.tools else None

    for t in tools:
        if isinstance(t, ToolProxy) and len(t.tools) > 1:
            made = sorted(t.tools, key=_dash_made_order)
            if [x.id for x in made] != [x.id for x in t.tools]:
                t.tools = made
    out, i = [], 0
    while i < len(tools):
        k, j = kind(tools[i]), i + 1
        while k is not None and j < len(tools) and kind(tools[j]) is k:
            j += 1
        run = tools[i:j]
        if len(run) > 1:
            run = sorted(run, key=lambda t: min(
                _dash_made_order(x) for x in t.tools))
        out += run
        i = j
    if [t.id for t in out] != [t.id for t in tools]:
        toolbar.tools = out
    return grid


def _dash_inner_ratio(ratio, pct):
    """The width/height of what a graph region of width/height *ratio*
    holds inside its margin *pct* (``_dash_graph_margin_pct``)."""
    try:
        w = 1.0 - (pct[0] + pct[1]) / 100.0
        h = 1.0 / float(ratio) - (pct[2] + pct[3]) / 100.0
    except (TypeError, ValueError, ZeroDivisionError):
        return ratio
    return w / h if w > 0 and h > 0 else ratio


def _dash_graph_outline(item, fig=None, scheme=None, unit=1.0):
    """The graph region's outline on its box *item* (WP-45 GW-6): twoway
    strokes it unasked, in the scheme's graphregion line, inside the
    graph's edge (figure_geometry_truth.json M_*: a rect half its width
    in from the edge; graphregion(fcolor(red)) keeps the scheme's line).
    ``fig._dash_gline`` -- the line :func:`_dash_apply_regions` read from
    graphregion(), None for style(none) or color(none) -- gives it, else
    the scheme's background colour at ``thin``; the figure's own border
    line is cleared, as it would stroke the canvas inside the margin.  Drawn as
    the box's CSS ``outline`` with an equal negative ``outline-offset``
    (no layout change), its width times ``--dash-k``, the width scale
    :data:`_DASH_WIDTH_SCALE_JS` writes on the box (D66; *unit*, twoway's
    unit for the reference side, before it does).  Returns *item*."""
    T = OptionTranslator
    sch = scheme if scheme is not None else SchemeParser.fallback()
    ref_in = T.size_ref_of(fig) if fig is not None else 4.0
    read = getattr(fig, "_dash_gline", None) if fig is not None else None
    align = getattr(fig, "_dash_galign", None) if fig is not None else None
    if fig is not None:
        fig.border_line_color = None
        # WP-45 ST-21: the inner box's line, round the figure itself.
        inner = getattr(fig, "_dash_giline", None)
        if inner is not None:
            ic, ia, iw, idash, ialign = inner
            css = _dash_outline_css(ic, ia, iw, idash, unit,
                                    {"inside": -1.0, "center": -0.5,
                                     "outside": 0.0}.get(ialign, -1.0), 1.0)
            if css:
                fig.styles = {**dict(fig.styles or {}), **css}
    if read is not None:
        col, alpha, width, dash = read
        dash = list(dash or [])
        if col is None:
            return item  # graphregion(style(none)), color(none)
    else:
        col, alpha, dash = sch.background_color, 1.0, []
        width = T.translate_lwidth("thin", ref_in=ref_in)
    # lalign(): twoway's line inside the graph's edge by default; centred
    # on the edge, its outer half falls off the graph (I_glc), and outside
    # all of it (I_glo).
    if align == "outside":
        return item
    css = _dash_outline_css(col, alpha, width, dash, unit, -1.0,
                            0.5 if align == "center" else 1.0)
    if css:
        item.styles = {**dict(item.styles or {}), **css}
    return item


def _dash_outline_css(col, alpha, width, dash, unit, offset, share):
    """A CSS ``outline`` and ``outline-offset`` for a line of colour
    *col*, *alpha*, *width* px (nominal) and *dash*: the visible *share*
    of the width, offset by *offset* times that (-1 inside the box's edge,
    0 outside it), both times ``--dash-k`` (fallback *unit*); {} for no
    line (WP-45 GW-6, ST-21)."""
    try:
        width = float(width)
        alpha = 1.0 if alpha is None else float(alpha)
    except (TypeError, ValueError):
        return {}
    hx = str(col or "").strip().lower()
    if not re.fullmatch(r"#[0-9a-f]{6}", hx) or not (width > 0) \
            or not (alpha > 0):
        return {}
    if alpha < 1.0:
        hx = "rgba(%d,%d,%d,%.4g)" % (int(hx[1:3], 16), int(hx[3:5], 16),
                                      int(hx[5:7], 16), alpha)
    kind = "solid"
    if dash:
        kind = "dotted" if max(float(v) for v in dash) <= 2 else "dashed"
    try:
        u = float(unit)
    except (TypeError, ValueError):
        u = 1.0
    u = u if math.isfinite(u) and u > 0 else 1.0
    w = width * share
    return {"outline": "calc(var(--dash-k, %.6g) * %.6gpx) %s %s" % (
                u, w, kind, hx),
            "outline-offset": "calc(var(--dash-k, %.6g) * %.6gpx)" % (
                u, offset * w if offset else 0.0)}


#: The KPI statistics the page's dash_kpi_value knows by name; a pNN is
#: read by :func:`_dash_kpi_pctile`.
_DASH_KPI_RULE_STATS = ("count", "dcount", "sum", "min", "max", "range",
                        "mean", "sd", "var", "cv", "skewness", "kurtosis",
                        "semean", "iqr", "median")


def _dash_kpi_pctile(stat):
    """The percentile a KPI statistic asks for, or None when it is none.

    ``p`` and a number greater than 0 and less than 100 -- ``p25``,
    ``p97.5``, ``p0.5`` -- as dash.ado writes it: one or two whole digits
    and an optional fraction.  ASCII digits only: ``\\d`` also matches an
    Arabic-Indic digit, which ``float()`` reads and the page's JavaScript
    does not, so a hand-edited spec opened on one number and changed to
    another on the first filter move.  The pattern is a literal rather than
    a module constant because the served app copies this function by source.

    Args:
        stat: The KPI's statistic.

    Returns:
        The percentile as a float, or None.
    """
    m = re.fullmatch(r"p([0-9]{1,2}(?:\.[0-9]+)?)",
                     str(stat).lower().strip())
    return float(m.group(1)) if m else None


def _dash_kpi_unit_kind(stat, kind):
    """The Stata date kind a KPI statistic of a date is taken in, or ``""``.

    Every statistic but ``count`` and ``dcount`` is taken of the date's
    Stata values (WP-29 P0.20); the page's ``dash_apply_kpis`` converts each
    value with ``dash_stata_value_of(v, unitkind)``.  A kind outside
    ``_STATA_DATE_KINDS`` is ``""``, so nothing unvalidated reaches the
    page.
    """
    k = str(kind or "")
    if k in _STATA_DATE_KINDS and str(stat).lower().strip() not in (
            "count", "dcount"):
        return k
    return ""


def _dash_page_index(index, rows):
    """The served frame's row labels under the page plan (WP-29 P0.11):
    the rows *rows* keeps are numbered 0..m-1 in the data's order --
    the saved page's __dash_row__ ranks -- and every other row m..N-1,
    also in the data's order.  A source holds planned rows only, so no
    browser receives a label of m or more, and no label shows where an
    excluded observation was.  The order of the rows is not changed:
    `in' (iloc) and every label-aligned mask keep their meaning.  The
    identity when *rows* keeps every row."""
    keep = rows.reindex(index, fill_value=False).to_numpy(dtype=bool)
    order = np.concatenate([np.flatnonzero(keep), np.flatnonzero(~keep)])
    new = np.empty(len(index), dtype=np.int64)
    new[order] = np.arange(len(index), dtype=np.int64)
    return pd.Index(new)
