"""dash_render_renderer.py -- a part of dash's renderer: DashRenderer: the page builder, and what only it uses.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations


def _tooltip_precision(values) -> str:
    """Choose a tooltip number format from the spread of *values*.

    The fallback tooltips carried three different hardcoded precisions
    (``0.2f``, ``0.3f``, ``0.4f``) in three adjacent branches, so the same
    quantity was shown to different accuracy depending on which glyph was
    under the cursor.

    Args:
        values: The column the tooltip will show.

    Returns:
        A Bokeh number format such as ``"0.00"``.
    """
    try:
        arr = np.asarray(list(values), dtype=float)
        arr = arr[np.isfinite(arr)]
    except (TypeError, ValueError):
        return "0.00"
    if arr.size == 0:
        return "0.00"
    spread = float(np.nanmax(arr) - np.nanmin(arr))
    if spread <= 0:
        spread = abs(float(arr[0])) or 1.0
    # Aim for roughly four significant figures across the visible range.
    decimals = int(min(6, max(0, 4 - math.floor(math.log10(spread)) - 1)))
    return "0" if decimals == 0 else "0." + "0" * decimals


def _dash_unpaint_zero_lines(figures):
    """A Line glyph of width zero is written with no opacity (BUGS.md "A
    line of width zero is painted as a hairline", 12dec2026): a browser's
    canvas ignores a line width of 0 and keeps the width before it, and
    BokehJS strokes a Line glyph whatever its width, so lwidth(none),
    lwidth(0), clwidth(none) and a range area's outline under lwidth(0)
    were drawn as hairlines (measured in headless Chrome; markers, bars,
    bands, caps, reference lines and regions of width 0 are not painted).
    The glyph and its selection, hover and muted copies; the width stays
    0, which is what every rule that asks the width reads.  Returns the
    number of renderers changed."""
    n = 0
    for fig in (figures or {}).values():
        for r in list(getattr(fig, "renderers", None) or ()):
            g = getattr(r, "glyph", None)
            if type(g).__name__ != "Line":
                continue
            w = g.line_width
            if isinstance(w, bool) or not isinstance(w, (int, float)) \
                    or w != 0:
                continue
            for gg in (g, getattr(r, "nonselection_glyph", None),
                       getattr(r, "selection_glyph", None),
                       getattr(r, "hover_glyph", None),
                       getattr(r, "muted_glyph", None)):
                if type(gg).__name__ == "Line":
                    gg.line_alpha = 0.0
            n += 1
    return n


def _dash_columns_frame(sj):
    """The frame of a column-layout data file (WP-32, G3b), or ``None`` for
    the row layout, which each loader reads as before.

    One column per name in ``variableNames``, in their order: a numeric
    variable float64 (NaN missing), a string one its text.  A file of no
    observations is :func:`_dash_empty_frame`'s, as in the row layout.
    *sj* is decoded first if it has not been (:func:`_dash_decode_columns`).
    """
    if not isinstance(sj, dict) or "dataFormat" not in sj:
        return None
    _dash_decode_columns(sj)
    names = list(sj["variableNames"])
    if not sj["numberOfRecords"]:
        flags = dict(sj.get("variableTypeIsString") or {})
        flags.update(sj.get("variableIsString") or {})
        return _dash_empty_frame(names, {k for k, v in flags.items() if v})
    cols = sj["columns"]
    return pd.DataFrame({v: cols[v] for v in names}, columns=names)


def _dash_empty_frame(names, string_vars=()):
    """The frame of a dataset with no observations: its variables as
    columns, none of them holding a row.

    The data file of an empty dataset names the variables and holds no
    records, and ``pd.DataFrame([])`` has no columns, so both loaders
    reported the variables a layer names as "not found in data source" and
    Bokeh logged MISSING_RENDERERS (BUGS.md, "A dataset with no observations
    is reported as missing the variables it has").  twoway draws a
    scatter's empty region in silence; with its columns the layer does too.

    Args:
        names:       The file's ``variableNames``.  Data, not trusted: only
                     strings are taken, each once, in order; anything that
                     is not a list is read as no names.
        string_vars: The string variables, held as text; the rest as
                     doubles, as Stata holds every number.

    Returns:
        A ``pandas.DataFrame`` with no rows.
    """
    cols = []
    if isinstance(names, (list, tuple)):
        cols = list(dict.fromkeys(n for n in names if isinstance(n, str)))
    sv = set(string_vars or ())
    return pd.DataFrame({c: pd.Series([], dtype=object if c in sv else float)
                         for c in cols})


def _dash_finite_numeric(col):
    """A column read as numbers, as Stata would hold them: text that is
    not a number is missing, and so is an infinity -- Stata has none, and
    ``pd.to_numeric`` reads the text "Infinity" or "inf" in a numeric
    column as one (S3 batch).  Used by :func:`_dash_load_columns`."""
    num = pd.to_numeric(col, errors="coerce")
    if pd.api.types.is_float_dtype(num):
        num = num.where(np.isfinite(num))
    return num


def _dash_load_columns(df, formats, string_vars, display_names=None):
    """Read every column of a freshly loaded frame, in place, as both render
    modes hold it: a string variable as its text, a variable with a Stata
    date format as datetime64[ms] (``_stata_dates_to_datetime``), every
    other one as numbers.

    The saved loader did this and the generated server app coerced every
    column with ``pd.to_numeric``, so a served figure drew Stata's day
    numbers on a numeric axis where the saved one drew dates (BUGS.md, "The
    generated server app has no date handling at all").  One reader, called
    by both.

    Args:
        df:          The frame, one column per variable; changed in place.
        formats:     ``{varname: Stata display format}`` from the spec's
                     ``build_options``; anything else is read as none.
        string_vars: The names of the string variables.
        display_names: ``{column: name}`` a note names a column by -- a
                     time-series column by its expression (WP-30 P1.7).

    Returns:
        ``(date_vars, numeric_formats)``: ``{varname: date kind}`` and
        ``{varname: format}`` for the numeric formats dash reproduces.
    """
    formats = formats if isinstance(formats, dict) else {}
    formats = {str(k): str(v) for k, v in formats.items()}
    string_vars = set(string_vars or ())
    date_vars, numeric_formats = {}, {}
    for col in list(df.columns):
        if col in string_vars:
            continue
        fmt = formats.get(str(col))
        kind = _stata_date_kind(fmt)
        if kind is None:
            df[col] = _dash_finite_numeric(df[col])
            if _dash_fmt_writes_number(fmt):
                # A %tb variable is held as its business-day numbers and
                # written through its calendar (WP-31 G7).
                numeric_formats[col] = fmt
            elif _dash_fmt_dump_writes(fmt):
                # WP-44 AX-15 residual: %21x, %16H, %8H, %16L, %8L and
                # their left-aligned forms are written as Stata writes
                # them (_dash_fmt_dump), on an axis as twoway writes them.
                numeric_formats[col] = fmt
            elif fmt and _dash_fmt_kind(fmt) in ("x", "H"):
                # A hexadecimal or IEEE dump the page cannot write (WP-28
                # S04, BR-04.5): drawn in %9.0g, named once per build.
                _dash_warn_once(("format", col),
                                f"dash: variable "
                                f"'{_dash_col_display(col, display_names)}' "
                                f"has display format "
                                f"{fmt!r}, which the dashboard cannot write; "
                                f"it is shown in %9.0g.")
                numeric_formats[col] = "%9.0g"
            continue
        raw = df[col]
        numeric = _dash_finite_numeric(raw)
        if numeric.notna().any() or raw.isna().all():
            converted = _stata_dates_to_datetime(numeric, kind,
                                                 fractions=True)
        else:
            # Legacy transport: jsonio renders a %t* variable THROUGH its
            # display format and emits a string ("02jan2001"), so a spec
            # from an older dash.ado carries text here.  Coercing it to
            # NaN drops every row of the dataset, which is how
            # `dash line close date` came to produce an empty dashboard.
            converted = pd.to_datetime(raw.astype(str).str.strip(),
                                       errors="coerce")
            # The unit every date column is held in (24sep2026), so
            # no consumer meets a second one: pandas parses to
            # nanoseconds under 2.3 and to whatever it infers under 3.
            converted = pd.Series(converted).astype("datetime64[ms]")
            if converted.isna().all() and raw.notna().any():
                warnings.warn(
                    f"dash: variable "
                    f"'{_dash_col_display(col, display_names)}' has display "
                    f"format {fmt!r} but arrived as text this renderer could not "
                    f"read as a date; it is shown as missing. Re-run with "
                    f"a current dash.ado.",
                    UserWarning,
                )
        df[col] = pd.Series(converted).to_numpy()
        date_vars[col] = kind
    # Each coded variable's letters, for its dropdown's options (WP-31
    # G1): on the frame's attrs, which a column or a row selection of the
    # frame keeps, so the widget builder of either mode reads them from the
    # column it is handed (_dash_filter_widget).
    _codes = {}
    for col in df.columns:
        c = str(col)
        base = c[len(_DASH_CODE_PREFIX):]
        if c.startswith(_DASH_CODE_PREFIX) and base in df.columns:
            _codes[base] = sorted({x for x in df[col].tolist()
                                   if isinstance(x, str)
                                   and x in _DASH_CODE_LETTERS})
    if _codes:
        df.attrs["_dash_codes"] = _codes
    return date_vars, numeric_formats


#: Plot types whose only output is a computed layer -- a histogram's bars,
#: a kdensity curve, a fit or a smoother's line -- rather than one glyph
#: per row (GAPS2 G3).  Equal to dash.ado's ``_pt_univar`` plus
#: ``_pt_onefit`` (``_dash_plottype_families``);
#: test/test_embedded_cells.py::TestTheTwoLanguagesAgree pins the two
#: equal.
_DASH_COMPUTED_ONLY_TYPES = frozenset({
    # BEGIN table _DASH_COMPUTED_ONLY_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "histogram", "kdensity", "lfit", "qfit", "lfitci", "qfitci", "fpfit",
    "fpfitci", "mspline", "mband", "lowess", "lpoly", "lpolyci",
    # END table _DASH_COMPUTED_ONLY_TYPES
})

# ---- The saved page's stale cue (WP-29 P0.17, decision M3) ----
# A saved page does not refit a computed layer after a filter move; while
# the filters that reach it have removed a row of its estimation sample it
# is marked instead.  Each constant below is part of that cue (M3: a
# visible cue, no JavaScript estimator).  The served app refits every
# such layer except a fit drawn from Stata's own points, which it marks
# with the caption, the suffix and _DASH_STALE_SERVED_HTML (WP-32).
#: WP-29 P0.17 (M3): a marked layer draws at this share of its own alphas.
_DASH_STALE_ALPHA = 0.3
#: WP-29 P0.17 (M3): the filter area's status line, a fixed text (no user
#: text is ever spliced in); #3d2f00 on #fff4ce is about 11.9:1.
_DASH_STALE_STATUS_HTML = (
    '<p role="status" aria-live="polite" aria-atomic="true" '
    'style="margin:0;padding:2px 6px;background:#fff4ce;color:#3d2f00;'
    'font-size:12px">Layers marked (unfiltered), (bins unfiltered), '
    '(grid unfiltered) or (groups unfiltered) were computed before the filter was applied, and a '
    'saved page does not recompute them; dash serve does.</p>')
#: WP-55 A-71: the status line of a graph Stata drew from a fitted model
#: (a command's stored points, dash_render_cmd.py), shown after a filter
#: move leaves out a row; a fixed text, the colours of the line above.
_DASH_MODEL_STATUS_HTML = (
    '<p role="status" aria-live="polite" aria-atomic="true" '
    'style="margin:0;padding:2px 6px;background:#fff4ce;color:#3d2f00;'
    'font-size:12px">This graph was drawn from a fitted model; it does '
    'not change when the page is filtered.</p>')
#: WP-56 (Q-56.8): the same line for a graph Stata computed from the data
#: (ac, pergram, xtline ...: ``_DASH_CMD_DATA_KEYS``), which no fitted
#: model stands behind.
_DASH_STATA_STATUS_HTML = (
    '<p role="status" aria-live="polite" aria-atomic="true" '
    'style="margin:0;padding:2px 6px;background:#fff4ce;color:#3d2f00;'
    'font-size:12px">This graph was computed by Stata when the page was '
    'built; it does not change when the page is filtered.</p>')
_DASH_TABLE_CAP_NOTE = "The table lists at most {cap:,} rows of those drawn."
_DASH_TABLE_TOGGLE_JS = (
    "dt.visible = cb_obj.active; note.visible = cb_obj.active && capped; "
    "try { const v = Bokeh.index.find_one(dt); "
    "if (v && v.invalidate_layout) v.invalidate_layout(); } catch (e) {}")


def _dash_stale_kind(ptype, options):
    """The stale cue's kind for a layer (WP-29 P0.17): ``"fit"``,
    ``"bins"`` (histogram), ``"grid"`` (kdensity), or None for a layer a
    saved page redraws or never computes -- for contour and contourline
    (refitted within the cap, WP-31 B4c), for a kdensity drawn over
    ``range()``, whose grid is the user's and twoway's, and for a fit the
    saved page refits (``_DASH_JS_REFIT_TYPES``, WP-31 F1) unless it is
    recast, or is a ci layer whose band or line ciplot()/fitplot() draws
    as another type (``GlyphMapper._fitci_redrawn``, WP-31 F1b)."""
    t = str(ptype or "").lower()
    if t in _DASH_CONTOUR_TYPES:
        # WP-31 B4c: the saved page refits the surface from the kept rows
        # within the cap; a layer above it is tagged "grid" by
        # _make_figure_body, which sees the row count.
        return None
    if t not in _DASH_COMPUTED_ONLY_TYPES:
        return None
    if t == "histogram":
        return "bins"
    if t == "kdensity":
        with warnings.catch_warnings():
            # The mapper has already named a range() it cannot read.
            warnings.simplefilter("ignore")
            rng = _dash_range_pair(options or {}, "kdensity", "")
        return None if rng is not None else "grid"
    if t in _DASH_JS_REFIT_TYPES and not (options or {}).get("recast") \
            and not (t in ("lfitci", "qfitci", "lpolyci", "fpfitci")  # types: ci
                     and GlyphMapper._fitci_redrawn(options)) \
            and not (t in ("lpoly", "lpolyci")
                     and _dash_lpoly_degree_frozen(options)):
        # A recast fit is drawn by _dash_draw_xy_as, which the page does
        # not refit (GAPS3 C16): it keeps the cue.  So does a ci layer's
        # band or line drawn as another type (WP-31 F1b).
        return None
    return "fit"


def _dash_stale_glyph(glyph):
    """A copy of *glyph* at ``_DASH_STALE_ALPHA`` of each of its alphas
    (WP-29 P0.17): a number is scaled (0 stays 0), anything else -- a
    field, a spec, None -- becomes the constant.  Colour, width and dash
    stay as cloned."""
    g = glyph.clone()
    props = g.properties()
    for a in ("line_alpha", "fill_alpha", "hatch_alpha"):
        if a not in props:
            continue
        v = getattr(g, a)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            setattr(g, a, v * _DASH_STALE_ALPHA)
        else:
            setattr(g, a, _DASH_STALE_ALPHA)
    return g


def _dash_image_link_ok(link):
    """True when *link* is the file name of a page in the same folder,
    ``^[A-Za-z0-9_-]+\\.html$`` read in full (no scheme, slash, ``..`` or
    trailing line feed) -- the one rule dash.ado's ``link()`` and the
    panel's markup apply (WP-33 33-06, DECISIONS A-17)."""
    import re
    if not isinstance(link, str):
        return False
    return re.fullmatch(r"[A-Za-z0-9_-]+\.html", link) is not None


def _dash_image_html(uri, caption, alt, link=""):
    """An image panel's markup: ``<figure class="dash-image" role="group"
    aria-label=alt style="margin:0"><img src=uri alt=alt width="100%"
    style="display:block"><figcaption>caption</figcaption></figure>``, the
    figure without the browser's default margins (40 px a side, which drew
    the picture narrower than a graph beside it) and the picture a block
    (an inline one leaves a line's descent below it), the caption and alt
    escaped, no figcaption
    when the caption is empty, and with *link* the ``<img>`` alone wrapped
    in ``<a href=link>`` (WP-33 33-06).  *uri* must be a base64 SVG data
    address and *link* empty or a page name (``_dash_image_link_ok``),
    else ``ValueError``."""
    import html
    import re
    uri = str(uri or "")
    if not re.fullmatch(r"data:image/svg\+xml;base64,[A-Za-z0-9+/=]+", uri):
        raise ValueError("dash image: the picture is not an SVG data address")
    link = "" if link is None else link
    if link != "" and not _dash_image_link_ok(link):
        raise ValueError("dash image: link() takes the file name of a page "
                         "in the same folder")
    a = html.escape(str(alt or ""), quote=True)
    img = f'<img src="{uri}" alt="{a}" width="100%" style="display:block">'
    if link:
        img = f'<a href="{html.escape(link, quote=True)}">{img}</a>'
    cap = str(caption or "")
    fc = (f"<figcaption>{html.escape(cap, quote=True)}</figcaption>"
          if cap else "")
    return (f'<figure class="dash-image" role="group" aria-label="{a}" '
            f'style="margin:0">{img}{fc}</figure>')


def _dash_image_div(image):
    """One image panel's Div, from a resolved ``images`` entry (WP-33
    33-06): ``_dash_image_html`` in a stretch-width Div with MathJax off,
    named for assistive technology as a KPI card is.  alt() defaults to
    the caption, else the name.  No margin (Bokeh's Div has 5 px a side)
    and a block content box, so the picture is as wide as a graph's cell
    beside it at any width.  Both modes build the panel here."""
    from bokeh.models import Div, InlineStyleSheet
    im = image if isinstance(image, dict) else {}
    name = str(im.get("name", "") or "")
    caption = str(im.get("caption", "") or "")
    alt = str(im.get("alt", "") or "") or caption or name
    # BokehJS draws a Div's text in a box styled display:inline-block (3.8
    # and 3.9), so width="100%" resolved to the picture's own width and a
    # cell wider than that drew it narrower than a graph beside it.
    div = Div(text=_dash_image_html(im.get("uri", ""), caption, alt,
                                    im.get("link") or ""),
              sizing_mode="stretch_width", disable_math=True, margin=0,
              stylesheets=[InlineStyleSheet(
                  css=".bk-clearfix { display: block !important; }")])
    return _dash_aria(div, alt, role="group")

# Opacity of the observations NOT selected by a brush.
#
# Deliberately a constant.  It is a legibility judgement -- unselected points
# must stay visible enough to give the selection context, and faint enough
# that the selection reads as the subject -- and no property of the data
# implies a number.  Stata has no equivalent to derive it from: `twoway' has
# no brushing.  A user who wants a different value sets the marker's own
# alpha with malpha() or mcolor(col%nn).
_NONSELECTION_ALPHA = 0.15

# ---------------------------------------------------------------------------
# Content-Security-Policy, and the served app's security headers (WP-20)
# ---------------------------------------------------------------------------
# ONE constant per policy: adjust it here and every page that carries it
# follows.  The saved page's <meta> is _dash_saved_head(hashes), the
# served page's comes from _dash_served_template(nonce), and the `python
# app.py` launcher's headers from _dash_server_transforms.  No page runs
# an inline script its policy does not name (WP-30 P1.29): the saved page
# names each of its scripts by hash, the served page gives each of its
# scripts a nonce made for that page.  The generated app receives the
# served constants through ServerAppBuilder's constant copy list and the
# served helpers through its helper list; a name left out of either is a
# NameError in the served app.
#
# The saved page.  Everything in it is inline -- file_html(..., INLINE)
# writes BokehJS into <script> elements and its CSS into <style> elements
# -- and nothing may load from anywhere: default-src 'none', connect-src
# 'none'.  This is the base: _dash_csp_standalone inserts a 'sha256-...'
# source for each inline script Bokeh wrote into the page, taken before
# dash splices any HTML of its own in, so an injected inline script or
# event handler does not run ('unsafe-inline' used to let both run; an
# injected <img onerror> and <script> both ran in Chrome, measured
# 03oct2026).  'unsafe-eval' stays because Bokeh compiles each CustomJS
# callback, tick formatter and tooltip formatter with `new Function(...)`
# (measured: without it the filter's CustomJS and the tick formatter are
# blocked).  style-src keeps 'unsafe-inline' because BokehJS writes its
# styles into shadow roots as it draws (measured: 884 style-src-elem and 9
# style-src-attr violations without it).  img-src data: blob: for the
# toolbar's icons and the save tool's image, font-src data: for an inline
# font.  A browser that supports only CSP level 1 does not know hash
# sources and shows a blank page (A101; no fallback is kept).
_DASH_CSP_STANDALONE = (
    "default-src 'none'; "
    "script-src 'unsafe-eval'; "
    "style-src 'unsafe-inline'; "
    "img-src data: blob:; "
    "font-src data:; "
    "connect-src 'none'; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "form-action 'none'"
)


def _dash_csp_standalone(hashes) -> str:
    """The saved page's policy: ``_DASH_CSP_STANDALONE`` with a
    ``'sha256-<h>'`` source for each of ``hashes`` (WP-30 P1.29).

    Threat: an injected inline script.  Only the scripts named here run;
    there is no 'unsafe-inline' to fall back on (a browser that knows only
    CSP level 1 shows a blank page, A101).  The sources go directly after
    ``script-src``, sorted and each once, so the same page always carries
    the same text.  Each digest is held to base64 SHA-256's form -- 43
    characters of ``[A-Za-z0-9+/]`` and ``=`` -- before it reaches the
    policy, which ``_dash_csp_meta`` then splices into an attribute.

    Args:
        hashes: Digests from :func:`_dash_script_hashes`.

    Returns:
        The policy text.

    Raises:
        ValueError: if a digest is not of that form, or the base does not
            hold exactly one ``script-src``.
    """
    distinct = sorted(set(hashes))
    for h in distinct:
        if not isinstance(h, str) or \
                not re.fullmatch(r"[A-Za-z0-9+/]{43}=", h):
            raise ValueError("dash: refusing a script hash that is not "
                             "base64 SHA-256")
    if _DASH_CSP_STANDALONE.count("script-src ") != 1:
        raise ValueError("dash: the saved page's policy must hold one "
                         "script-src")
    return _DASH_CSP_STANDALONE.replace(
        "script-src ",
        "script-src " + "".join("'sha256-%s' " % h for h in distinct), 1)


def _dash_saved_head(hashes) -> str:
    """The saved page's first <meta>s: its policy, naming ``hashes``, then
    the viewport tag (WP-30 P1.29; it replaces the constant both saved
    pages used to splice in).

    Threat: an injected inline script (see :func:`_dash_csp_standalone`).
    Both saved pages put these first in <head>, because a <meta> policy
    governs only what the page parses after it.
    """
    return (_dash_csp_meta(_dash_csp_standalone(hashes))
            + "\n" + _DASH_VIEWPORT_META)


def _dash_sidebar_label_css(scheme):
    """The layout(bs) left sidebar's "Filters" label in the scheme's text
    colour (WP-31 K6): a fixed #6c757d was 4.69:1 on white and below WCAG
    AA 4.5:1 on a darker page background, which axe reported as
    color-contrast; ``color text`` on ``color background`` meets AA on
    every shipped scheme (test_scheme_contrast.py)."""
    return (f"  .db-sidebar-label {{ color: "
            f"{html.escape(scheme.text_color)}; }}\n")


def _dash_stroke_grow(align, w) -> float:
    """How far, in px, a centred stroke of width *w* must move outward on
    each side to lie where twoway's *align* puts it (WP-47 D-47-03.a):
    ``-w/2`` for inside (and any other word), 0 for center, ``+w/2`` for
    outside.  A width that is not a finite positive number moves nothing.
    Measured on bars: twoway's inside outline lies half a width inside the
    fill's edge, a centred one on it and an outside one half a width beyond
    it (stroke_align_truth.json A01-A03).  A marker's fill is itself half a
    width larger than its size, so a marker adds *w* to twice this
    (``GlyphMapper._align_marker_size``)."""
    try:
        w = float(w)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(w) or w <= 0.0:
        return 0.0
    a = str(align or "").strip()
    if a == "center":
        return 0.0
    if a == "outside":
        return w / 2.0
    return -w / 2.0


def _dash_drawn_rows(source, facet_view=None, row_id=None):
    """The rows a figure draws (WP-36 DG-14): those *facet_view*'s filter
    keeps -- the True values of a BooleanFilter's booleans, the indices
    of an IndexFilter -- else every row *source* carries, counted on its
    row-id column *row_id* (the spec's, ``_dash_row_id``) when the
    source has it.  The figure's source is already the graph's qualified
    rows, or a by() panel's (DashRenderer.render, 'Handle by()
    faceting')."""
    f = getattr(facet_view, "filter", None)
    b = getattr(f, "booleans", None)
    if b is not None:
        return int(np.count_nonzero(np.asarray(b, dtype=bool)))
    ix = getattr(f, "indices", None)
    if ix is not None:
        return len(list(ix))
    data = getattr(source, "data", None) or {}
    if row_id and row_id in data:
        return len(data[row_id])
    return max((len(v) for v in data.values()), default=0)

#: WP-47 basic:PT-4: the body of the ``CustomJSExpr`` that draws an area's
#: outline ring (34-05), a confidence band's outline ring or one of rarea's
#: bound lines where twoway's alignment puts it (``_dash_stroke_outlines``).
#: twoway strokes the shape with twice the width clipped to it (inside) or
#: to its outside (stroke_align_truth.json A13-A21): a band ``w`` wide
#: inside or outside the edge, which a centred stroke draws on the edge
#: moved ``g`` px.  ``this`` is the outline's source; ``xs``/``ys`` are its
#: ``[field, value]`` specs and ``tx``/``ty`` their transforms or null.
#: Each run of finite vertices is mapped to screen px on its axes (linear
#: or log), each vertex moved ``g`` px along the bisector of its edges'
#: outward normals -- the miter ``g / cos(theta/2)``, capped at ``4|g|`` --
#: and mapped back.  Ring mode (``mode`` "ring"): a run is a closed
#: polygon, outward by its signed area, and a run the move turns inside
#: out collapses to its centroid.  Bound mode ("bound"): a run is an open
#: line, outward away from the other bound (``oth`` in ``osrc``), its ends
#: moved along their one edge.  Non-finite vertices stay where they are;
#: ``which`` ("x" or "y") is returned.
_DASH_STROKE_RING_JS = r"""
const src = this;
// The outline's width as drawn now (the page scales widths with its
// drawn size): the move is half of it, signed by the alignment (g).
const G = (() => {
  if (!gl) return g;
  let v = null;
  try { v = gl.line_width; } catch (e) { v = null; }
  const w = Number(v !== null && typeof v === "object" ? v.value : v);
  return Number.isFinite(w) && w >= 0 ? Math.sign(g) * w / 2 : g;
})();
// BokehJS sizes an empty source's arrays as one row (get_length() ?? 1):
// the result must be as long, or the glyph's set_data refuses it.
const n0 = src.get_length ? src.get_length() : null;
const n = n0 == null ? 1 : n0;
const col = (s, t, from) => {
  const d = (from || src).data;
  let a;
  if (s && s[0]) {
    const c = d[s[0]];
    a = c ? Array.from(c, (v) => (v === null || v === undefined) ? NaN : Number(v))
          : new Array(n).fill(NaN);
    if (t != null && t.v_compute) a = Array.from(t.v_compute(a), Number);
  } else a = new Array(n).fill(s && s[1] != null ? Number(s[1]) : NaN);
  return a;
};
const axis = (isx) => {
  // A frame not laid out yet has no inner size (BokehJS throws on an
  // unset property): no move until the size arrives (the refresh).
  let S = NaN;
  try { S = Number(isx ? fig.inner_width : fig.inner_height); } catch (e) { S = NaN; }
  // The figure's range now (the build's is replaced by the axis finish):
  // by name, the default or a second axis's.
  const nm = isx ? xname : yname;
  let r = null;
  if (!nm || nm === "default") r = isx ? fig.x_range : fig.y_range;
  else {
    const ex = isx ? fig.extra_x_ranges : fig.extra_y_ranges;
    r = ex instanceof Map ? ex.get(nm) : (ex || {})[nm];
  }
  r = r || {start: NaN, end: NaN};
  const lg = isx ? xlog : ylog, a = Number(r.start), b = Number(r.end);
  const ok = Number.isFinite(S) && S > 0 && Number.isFinite(a) && Number.isFinite(b) && a !== b
    && (!lg || (a > 0 && b > 0));
  const la = lg && ok ? Math.log(a) : 0, lb = lg && ok ? Math.log(b) : 0;
  return {
    ok: ok,
    fwd: (v) => !Number.isFinite(v) || (lg && !(v > 0)) ? NaN
      : lg ? (Math.log(v) - la) * S / (lb - la) : (v - a) * S / (b - a),
    inv: (s) => lg ? Math.exp(la + s * (lb - la) / S) : a + s * (b - a) / S,
  };
};
const X = col(xs, tx), Y = col(ys, ty);
const AX = axis(true), AY = axis(false);
const OX = Float64Array.from(X), OY = Float64Array.from(Y);
const want = which === "x" ? OX : OY;
if (!AX.ok || !AY.ok || !(G !== 0)) return want;
const SX = X.map(AX.fwd), SY = Y.map(AY.fwd);
let OSY = null, OSX = null;
if (mode === "bound" && osrc && oth) {
  const O = col(oth, toth, osrc);
  if (O.length === n) {
    if (othx) { OSX = O.map(AX.fwd); OSY = SY; } else { OSY = O.map(AY.fwd); OSX = SX; }
  }
}
const fin = (i) => Number.isFinite(SX[i]) && Number.isFinite(SY[i]);
const nrm = (p, q) => {
  const dx = q[0] - p[0], dy = q[1] - p[1], L = Math.hypot(dx, dy);
  return L > 1e-9 ? [dy / L, -dx / L] : null;
};
const area = (P) => {
  let s = 0;
  for (let k = 0; k < P.length; k++) {
    const p = P[k], q = P[(k + 1) % P.length];
    s += p[0] * q[1] - q[0] * p[1];
  }
  return s / 2;
};
const move = (p, n1, n2) => {
  if (!n1 && !n2) return p;
  n1 = n1 || n2; n2 = n2 || n1;
  let ux = n1[0] + n2[0], uy = n1[1] + n2[1], L = Math.hypot(ux, uy);
  if (L < 1e-9) { ux = n1[0]; uy = n1[1]; } else { ux /= L; uy /= L; }
  const d = Math.max(ux * n1[0] + uy * n1[1], 0.25);
  return [p[0] + G * ux / d, p[1] + G * uy / d];
};
for (let i = 0; i < n; ) {
  if (!fin(i)) { i++; continue; }
  let j = i;
  while (j + 1 < n && fin(j + 1)) j++;
  let P = [];
  for (let k = i; k <= j; k++) P.push([SX[k], SY[k]]);
  const closed = mode !== "bound" && P.length > 2
    && Math.abs(P[0][0] - P[P.length - 1][0]) < 1e-9 && Math.abs(P[0][1] - P[P.length - 1][1]) < 1e-9;
  if (closed) P = P.slice(0, P.length - 1);
  const m = P.length;
  let Q = null;
  if (m >= 2 && mode !== "bound") {
    const A0 = area(P), s = Math.sign(A0);
    if (s !== 0 && m >= 3) {
      const E = [];
      for (let k = 0; k < m; k++) {
        const e = nrm(P[k], P[(k + 1) % m]);
        E.push(e ? [s * e[0], s * e[1]] : null);
      }
      const near = (k, step) => {
        for (let t = 0; t < m; t++) {
          const e = E[((k + step * t) % m + m) % m];
          if (e) return e;
        }
        return null;
      };
      Q = P.map((p, k) => move(p, near(k - 1, -1), near(k, 1)));
      const A1 = area(Q);
      // Turned inside out: the other sign, no area, or every edge reversed.
      let rev = 0, live = 0;
      for (let k = 0; k < m; k++) {
        const a = P[k], b = P[(k + 1) % m], c = Q[k], d = Q[(k + 1) % m];
        const dx = b[0] - a[0], dy = b[1] - a[1];
        if (Math.hypot(dx, dy) < 1e-9) continue;
        live++;
        if (dx * (d[0] - c[0]) + dy * (d[1] - c[1]) < 0) rev++;
      }
      if (!(Math.sign(A1) === s) || A1 === 0 || (live > 0 && rev === live)) {
        let cx = 0, cy = 0;
        for (const p of P) { cx += p[0]; cy += p[1]; }
        Q = P.map(() => [cx / m, cy / m]);
      }
    }
  } else if (m >= 2) {
    const E = [];
    for (let k = 0; k + 1 < m; k++) E.push(nrm(P[k], P[k + 1]));
    let dot = 0;
    if (OSX && OSY) {
      for (let k = 0; k + 1 < m; k++) {
        const e = E[k];
        if (!e) continue;
        const a = i + k;
        const vx = SX[a] - OSX[a], vy = SY[a] - OSY[a];
        if (Number.isFinite(vx) && Number.isFinite(vy)) dot += e[0] * vx + e[1] * vy;
      }
    }
    if (dot !== 0) {
      const s = Math.sign(dot);
      const F = E.map((e) => e ? [s * e[0], s * e[1]] : null);
      const near = (k, step) => {
        for (let t = k; t >= 0 && t < F.length; t += step) if (F[t]) return F[t];
        return null;
      };
      Q = P.map((p, k) => move(p, near(k - 1, -1), near(k, 1)));
    }
  }
  if (Q) {
    for (let k = 0; k < Q.length; k++) {
      OX[i + k] = AX.inv(Q[k][0]);
      OY[i + k] = AY.inv(Q[k][1]);
    }
    if (closed) { OX[j] = OX[i]; OY[j] = OY[i]; }
  }
  i = j + 1;
}
return want;
"""

#: WP-47 basic:PT-4: on a figure's resize, a range's move or an outline's
#: new width, the outline expressions over each source are recomputed and
#: the source redrawn (``_dash_stroke_refresh``): BokehJS keeps an
#: expression's result until a property of its source changes, which
#: ``_clear_watchers`` stands for (every setv calls it, in 3.8 and 3.9).
#: The callback reaches only the sources, never a glyph or a figure.
_DASH_STROKE_REFRESH_JS = r"""
for (const s of srcs) {
  if (!s) continue;
  if (s._clear_watchers) s._clear_watchers();
  if (s.change) s.change.emit();
}
"""

#: S3 batch 6 (D80): the body of the ``CustomJSExpr`` that draws one
#: coordinate (``which``: x0, y0, x1 or y1) of rarea's closing edges
#: (``_dash_rarea_closing``).  twoway strokes rarea's polygon closed
#: (marker_fidelity_truth.json E01, E02): besides the two bounds, the edge
#: from the second bound's first point to the first bound's first and from
#: the first bound's last point to the second's last, one pair per polygon.
#: ``this`` is the first bound's outline source (``xs1``/``ys1`` its specs,
#: ``tx1``/``ty1`` their transforms), ``osrc`` the second's (``xs2``...).
#: The k-th run of finite vertices of one pairs with the k-th of the
#: other; a run of one vertex closes nothing, and an edge of no length
#: (the second bound's line already holds the first's end point, a
#: stand-in) is not drawn.  An edge is written at its run's first or last
#: vertex of ``this``, NaN elsewhere.  Under inside and outside
#: (``g``, 47-03's rule; its sign the alignment, its size half the drawn
#: width) each edge is moved ``g`` px along its outward normal (by the
#: polygon's signed area in screen px) and its ends ``g`` px along it, so
#: with square caps it covers the band twoway's clipped stroke covers,
#: corners included; kept exact on a resize, a range move and a filter
#: move (``_dash_stroke_refresh``).  Pure Python twin of the unmoved
#: edges: :func:`_rarea_closing_edges`.
_DASH_CLOSING_EDGE_JS = r"""
const src = this;
const G = (() => {
  if (!gl) return g;
  let v = null;
  try { v = gl.line_width; } catch (e) { v = null; }
  const w = Number(v !== null && typeof v === "object" ? v.value : v);
  return Number.isFinite(w) && w >= 0 ? Math.sign(g) * w / 2 : g;
})();
const n0 = src.get_length ? src.get_length() : null;
const n = n0 == null ? 1 : n0;
const col = (s, t, from) => {
  const d = (from || src).data;
  const m = from && from.get_length ? (from.get_length() ?? 1) : n;
  let a;
  if (s && s[0]) {
    const c = d[s[0]];
    a = c ? Array.from(c, (v) => (v === null || v === undefined) ? NaN : Number(v))
          : new Array(m).fill(NaN);
    if (t != null && t.v_compute) a = Array.from(t.v_compute(a), Number);
  } else a = new Array(m).fill(s && s[1] != null ? Number(s[1]) : NaN);
  return a;
};
const axis = (isx) => {
  let S = NaN;
  try { S = Number(isx ? fig.inner_width : fig.inner_height); } catch (e) { S = NaN; }
  const nm = isx ? xname : yname;
  let r = null;
  if (!nm || nm === "default") r = isx ? fig.x_range : fig.y_range;
  else {
    const ex = isx ? fig.extra_x_ranges : fig.extra_y_ranges;
    r = ex instanceof Map ? ex.get(nm) : (ex || {})[nm];
  }
  r = r || {start: NaN, end: NaN};
  const lg = isx ? xlog : ylog, a = Number(r.start), b = Number(r.end);
  const ok = Number.isFinite(S) && S > 0 && Number.isFinite(a) && Number.isFinite(b) && a !== b
    && (!lg || (a > 0 && b > 0));
  const la = lg && ok ? Math.log(a) : 0, lb = lg && ok ? Math.log(b) : 0;
  return {
    ok: ok,
    fwd: (v) => !Number.isFinite(v) || (lg && !(v > 0)) ? NaN
      : lg ? (Math.log(v) - la) * S / (lb - la) : (v - a) * S / (b - a),
    inv: (s) => lg ? Math.exp(la + s * (lb - la) / S) : a + s * (b - a) / S,
  };
};
const X1 = col(xs1, tx1), Y1 = col(ys1, ty1);
const O = osrc || src;
const X2 = col(xs2, tx2, O), Y2 = col(ys2, ty2, O);
const out = new Float64Array(n).fill(NaN);
const runs = (X, Y) => {
  const r = [];
  for (let i = 0; i < X.length; ) {
    if (!(Number.isFinite(X[i]) && Number.isFinite(Y[i]))) { i++; continue; }
    let j = i;
    while (j + 1 < X.length && Number.isFinite(X[j + 1]) && Number.isFinite(Y[j + 1])) j++;
    r.push([i, j]);
    i = j + 1;
  }
  return r;
};
const R1 = runs(X1, Y1), R2 = runs(X2, Y2);
const k = ["x0", "y0", "x1", "y1"].indexOf(which);
const AX = axis(true), AY = axis(false);
const live = AX.ok && AY.ok && G !== 0;
const S = (x, y) => [AX.fwd(x), AY.fwd(y)];
for (let r = 0; r < Math.min(R1.length, R2.length); r++) {
  const a1 = R1[r][0], b1 = R1[r][1], a2 = R2[r][0], b2 = R2[r][1];
  if (b1 <= a1 || b1 >= n) continue;
  let sgn = 0;
  if (live) {
    const P = [];
    for (let i = a1; i <= b1; i++) P.push(S(X1[i], Y1[i]));
    for (let i = b2; i >= a2; i--) P.push(S(X2[i], Y2[i]));
    let A = 0;
    for (let q = 0; q < P.length; q++) {
      const p = P[q], u = P[(q + 1) % P.length];
      if (Number.isFinite(p[0] + p[1] + u[0] + u[1])) A += p[0] * u[1] - u[0] * p[1];
    }
    sgn = Math.sign(A);
  }
  const edges = [[a1, X2[a2], Y2[a2], X1[a1], Y1[a1]], [b1, X1[b1], Y1[b1], X2[b2], Y2[b2]]];
  for (const [at, ax, ay, bx, by] of edges) {
    if (ax === bx && ay === by) continue;
    let E = [ax, ay, bx, by];
    if (live && sgn !== 0) {
      const p = S(ax, ay), q = S(bx, by);
      const dx = q[0] - p[0], dy = q[1] - p[1], L = Math.hypot(dx, dy);
      if (Number.isFinite(L) && L > 1e-9) {
        const nx = sgn * dy / L, ny = -sgn * dx / L, ux = dx / L, uy = dy / L;
        E = [AX.inv(p[0] + G * nx - G * ux), AY.inv(p[1] + G * ny - G * uy),
             AX.inv(q[0] + G * nx + G * ux), AY.inv(q[1] + G * ny + G * uy)];
      }
    }
    out[at] = E[k];
  }
}
return out;
"""
#: Glyph or annotation class -> (turned class, property pairs swapped):
#: the one property map of ``_dash_transpose_layer``.  A constant; no
#: property name is read from user input.
_DASH_TRANSPOSE = {
    "VBar": ("HBar", (("x", "y"), ("top", "right"), ("bottom", "left"),
                      ("width", "height"), ("width_units", "height_units"))),
    "HBar": ("VBar", (("y", "x"), ("right", "top"), ("left", "bottom"),
                      ("height", "width"), ("height_units", "width_units"))),
    "VArea": ("HArea", (("x", "y"), ("y1", "x1"), ("y2", "x2"))),
    "HArea": ("VArea", (("y", "x"), ("x1", "y1"), ("x2", "y2"))),
    "Quad": ("Quad", (("left", "bottom"), ("right", "top"))),
    "Segment": ("Segment", (("x0", "y0"), ("x1", "y1"))),
    "Scatter": ("Scatter", (("x", "y"),)),
    "Line": ("Line", (("x", "y"),)),
    "Circle": ("Circle", (("x", "y"),)),
    # WP-47 MS-15: a marker label, turned as its LabelSet was.
    "Text": ("Text", (("x", "y"),)),
    "Patch": ("Patch", (("x", "y"),)),
    "Patches": ("Patches", (("xs", "ys"),)),
    "MultiLine": ("MultiLine", (("xs", "ys"),)),
    "LabelSet": ("LabelSet", (("x", "y"),)),
    "Label": ("Label", (("x", "y"),)),
    "Arrow": ("Arrow", (("x_start", "y_start"), ("x_end", "y_end"))),
    # WP-31 C2: an mwidth rbar (its screen-unit width turns with it).
    "Rect": ("Rect", (("x", "y"), ("width", "height"),
                      ("width_units", "height_units"))),
}


def _dash_transpose_layer(fig, renderers, annotations, ptype=""):
    """Turn one layer drawn upright into twoway's ``horizontal`` drawing
    (WP-30 P1.9a, D-49a; E3: every turned type is the exact transpose).

    Each renderer that is no colour-key swatch has its five glyph slots
    rebuilt as ``_DASH_TRANSPOSE``'s class with the pairs swapped,
    keeping every other property (styles, alpha, name, tags, field specs
    and their transforms); an rcap cap (tagged ``dash_cap``) turns by
    pi/2 so it stays across the spine (P1.17.5); a default-base tag
    (``dash_base:``) and S21's ``_dash_base`` stamp are re-mapped by the
    same pairs.  Each annotation of the layer that is no Legend or
    ColorBar has its pairs swapped in place (offsets, angle and alignment
    stay physical).  A class the map does not hold leaves its renderer
    upright with one note.  Pure model edits; no data is read."""
    import bokeh.models as _bm
    for r in renderers or ():
        g = getattr(r, "glyph", None)
        if g is None or _dash_is_swatch(r):
            continue
        entry = _DASH_TRANSPOSE.get(type(g).__name__)
        if entry is None:
            _dash_warn_once(
                ("hz-unmapped", str(ptype), type(g).__name__),
                f"(note: horizontal: {_dash_display(str(ptype), 32)} is "
                f"drawn upright; dash cannot turn a {type(g).__name__})")
            continue
        cls_name, pairs = entry
        cls = getattr(_bm, cls_name)
        swap = {}
        for a, b in pairs:
            swap[a], swap[b] = b, a
        cap = "dash_cap" in (getattr(r, "tags", None) or ())
        for slot in ("glyph", "selection_glyph", "nonselection_glyph",
                     "hover_glyph", "muted_glyph"):
            m = getattr(r, slot, None)
            if not isinstance(m, _bm.Glyph):
                continue
            props = {}
            for k, v in m.properties_with_values(
                    include_defaults=False).items():
                # A Field or Value with no transform or units as it was
                # set: a field name or a number (both come back wrapped).
                tn = type(v).__name__
                if tn in ("Field", "Value") and all(
                        "Unspecified" in type(getattr(v, u, None)).__name__
                        for u in ("transform", "units")):
                    v = v.field if tn == "Field" else v.value
                elif tn in ("Field", "Value") and "Unspecified" in type(
                        getattr(v, "transform", None)).__name__:
                    # A spec with units only (an mwidth Rect's screen
                    # width, WP-31 C2) as the dict the constructor reads
                    # its units from; passed whole, the units were lost.
                    v = {("field" if tn == "Field" else "value"):
                         (v.field if tn == "Field" else v.value),
                         "units": v.units}
                props[swap.get(k, k)] = v
            if cap:
                ang = props.get("angle", 0.0)
                ang = (ang.get("value") if isinstance(ang, dict)
                       else getattr(ang, "value", ang))
                if isinstance(ang, (int, float)) \
                        and not isinstance(ang, bool):
                    props["angle"] = float(ang) + math.pi / 2
            setattr(r, slot, cls(**props))
        bs = _dash_base_spec(r)
        if bs:
            GlyphMapper._tag_base(r, swap.get(bs["prop"], bs["prop"]),
                                  bs["auto"], bs["zero"],
                                  "y" if bs["letter"] == "x" else "x")
        based = getattr(r, "_dash_base", None)
        if based:
            r._dash_base = tuple(swap.get(p, p) for p in based)
        # WP-31: the hull's extra columns turn with the glyph.
        hf = getattr(r, "_dash_hull_fields", None)
        if hf:
            r._dash_hull_fields = {("y" if k == "x" else "x"): v
                                   for k, v in hf.items()}
        # WP-44 AX-19: the rows each variable is read over.
        rh = getattr(r, "_dash_rows_hull", None)
        if isinstance(rh, dict):
            rh["x"], rh["y"] = rh.get("y", []), rh.get("x", [])
            # D80 batch 2: a bar's half bar turns with its rows.
            if isinstance(rh.get("half"), dict):
                rh["half"] = {("y" if k == "x" else "x"): v
                              for k, v in rh["half"].items()}
        # WP-34 AX-4: a histogram's tick input and span columns too.
        for _att in ("_dash_tick_fields", "_dash_span_fields",
                     "_dash_tick_consts", "_dash_bar_half"):
            tf = getattr(r, _att, None)
            if tf:
                setattr(r, _att, {("y" if k == "x" else "x"): v
                                  for k, v in tf.items()})
        inc = getattr(r, "_dash_axis_include", None)
        if inc:
            r._dash_axis_include = {("y" if k == "x" else "x"): v
                                    for k, v in inc.items()}
    for a in annotations or ():
        if isinstance(a, (_bm.Legend, _bm.ColorBar)):
            continue
        entry = _DASH_TRANSPOSE.get(type(a).__name__)
        if entry is None:
            continue
        for p, q in entry[1]:
            vp, vq = getattr(a, p, None), getattr(a, q, None)
            setattr(a, p, vq)
            setattr(a, q, vp)


def _dash_stroke_refresh(fig, src, glyphs=()):
    """Redraw *src*'s outline expressions when *fig* is resized,
    one of its ranges moves or the width of one of *glyphs* (the
    outlines, whose width the page scales with its drawn size) changes
    (``_DASH_STROKE_REFRESH_JS``), one callback per source and figure
    (WP-47 basic:PT-4).  The ranges are hooked by
    :func:`_dash_stroke_rehook`, again once the axis finish has made
    them."""
    from bokeh.models import CustomJS
    seen = getattr(fig, "_dash_stroke_refresh", None)
    if seen is None:
        seen = {}
        fig._dash_stroke_refresh = seen
    cb = seen.get(id(src))
    if cb is None:
        cb = CustomJS(args={"srcs": [src]}, code=_DASH_STROKE_REFRESH_JS)
        seen[id(src)] = cb
        for prop in ("inner_width", "inner_height"):
            fig.js_on_change(prop, cb)
    for gl in glyphs or ():
        if gl is not None and cb not in (
                gl.js_property_callbacks.get("change:line_width") or ()):
            gl.js_on_change("line_width", cb)
    _dash_stroke_rehook(fig)
    return cb


def _dash_stroke_spec(v):
    """``([field, value], transform)`` of one coordinate spec *v*, for the
    outline expressions: a field and its transform (or None), else its
    constant."""
    f = _dash_spec_field(v)
    if f:
        t = getattr(v, "transform", None)
        # A Field with no transform carries bokeh's ``_UnspecifiedType``.
        return [f, None], (None if t is None or
                           "Unspecified" in type(t).__name__ else t)
    val = _dash_spec_value(v)
    return ["", float(val) if isinstance(val, (int, float))
            and not isinstance(val, bool) else None], None


def _dash_stroke_polygon(fig, r, renderers=()):
    """Draw *r* -- an area's outline ring (``dash_area_outline``), a
    confidence band's (``dash_ci_outline``) or one of rarea's bound lines
    (``dash_rarea_outline``) -- where twoway's alignment puts it (WP-47
    basic:PT-4): its x and y become ``_DASH_STROKE_RING_JS`` expressions
    over its own source, the ring moved ``_dash_stroke_grow(align, w)`` px
    in screen space (a rarea bound away from the other bound, which is
    the layer's other ``dash_rarea_outline`` in *renderers*), kept exact
    on a resize and a range move (``_dash_stroke_refresh``).  Nothing
    moves under center, with no width or with no line drawn.  Returns
    True when the specs were replaced."""
    from bokeh.core.properties import expr
    from bokeh.models import CustomJSExpr
    g = getattr(r, "glyph", None)
    align = getattr(r, "_dash_stroke_align", None)
    if g is None or align is None or getattr(r, "_dash_stroke_ring", None):
        return False
    lw = _dash_spec_value(getattr(g, "line_width", None))
    la = _dash_spec_value(getattr(g, "line_alpha", 1.0))
    if not (isinstance(lw, (int, float)) and not isinstance(lw, bool)
            and math.isfinite(lw) and lw > 0) or \
            (isinstance(la, (int, float)) and la <= 0):
        return False
    grow = _dash_stroke_grow(align, lw)
    if grow == 0.0:
        return False
    tags = list(getattr(r, "tags", None) or ())
    mode = "bound" if "dash_rarea_outline" in tags else "ring"
    xs, tx = _dash_stroke_spec(g.x)
    ys, ty = _dash_stroke_spec(g.y)
    osrc, oth, toth, othx = None, None, None, False
    if mode == "bound":
        for o in renderers or ():
            if o is r or "dash_rarea_outline" not in (
                    getattr(o, "tags", None) or ()):
                continue
            og = o.glyph
            done = getattr(o, "_dash_stroke_ring", None)
            ox, otx = done["xs"] if done else _dash_stroke_spec(og.x)
            oy, oty = done["ys"] if done else _dash_stroke_spec(og.y)
            # The bounds differ in y upright, in x once turned.
            othx = oy[0] == ys[0] and ox[0] != xs[0]
            # D80 batch 6: an unsorted rarea's outlines read columns of
            # their own; the other bound's column names its axis.
            ob = getattr(o, "_dash_rarea_bound_field", None)
            if ob:
                othx = ox[0] == ob
            oth, toth = (ox, otx) if othx else (oy, oty)
            osrc = o.data_source
            break
    xname, xlog = _dash_stroke_axis(fig, r, "x")
    yname, ylog = _dash_stroke_axis(fig, r, "y")
    specs = {}
    for which in ("x", "y"):
        e = CustomJSExpr(args={
            "fig": fig, "xname": xname, "yname": yname, "g": float(grow),
            "gl": g,
            "which": which, "mode": mode, "xs": xs, "ys": ys, "tx": tx,
            "ty": ty, "xlog": bool(xlog), "ylog": bool(ylog),
            "osrc": osrc, "oth": oth, "toth": toth, "othx": bool(othx)},
            code=_DASH_STROKE_RING_JS)
        specs[which] = expr(e)
    for attr in ("glyph", "nonselection_glyph", "muted_glyph",
                 "hover_glyph", "selection_glyph"):
        c = getattr(r, attr, None)
        if c is not None and type(c) is type(g):
            c.x = specs["x"]
            c.y = specs["y"]
    r._dash_stroke_ring = {"xs": (xs, tx), "ys": (ys, ty), "mode": mode}
    _dash_stroke_refresh(fig, r.data_source, (g,))
    if osrc is not None and osrc is not r.data_source:
        # The other bound's rows move this one's sign: redraw on its change.
        osrc.js_on_change("data", _dash_stroke_refresh(fig, r.data_source))
    return True


def _dash_rarea_closing(fig, r1, r2, renderers=()):
    """Draw rarea's closing edges (S3 batch 6, marker_fidelity_truth.json
    E01, E02): a ``Segment`` renderer over the first bound's outline
    source *r1*, its four coordinates ``_DASH_CLOSING_EDGE_JS`` expressions
    over *r1*'s and *r2*'s specs (the inset ones' own columns), styled as
    *r2* with square caps, tagged ``dash_rarea_closing``, drawn right
    after *r2* and in its legend item, moved by 47-03's rule under the
    layer's alignment and kept on a resize, a range move and a filter
    move (``_dash_stroke_refresh``).  Run once the layer is turned.
    Returns the renderer, or None when one is drawn already."""
    from bokeh.core.properties import expr
    from bokeh.models import CustomJSExpr, Segment
    if getattr(r1, "_dash_closing", None) is not None:
        return None
    g2 = r2.glyph

    def specs(r):
        done = getattr(r, "_dash_stroke_ring", None)
        if done:
            return done["xs"], done["ys"]
        return _dash_stroke_spec(r.glyph.x), _dash_stroke_spec(r.glyph.y)
    (xs1, tx1), (ys1, ty1) = specs(r1)
    (xs2, tx2), (ys2, ty2) = specs(r2)
    lw = _dash_spec_value(getattr(g2, "line_width", None))
    align = getattr(r2, "_dash_stroke_align", None)
    grow = (_dash_stroke_grow(align, lw) if align is not None
            and isinstance(lw, (int, float)) else 0.0)
    xname, xlog = _dash_stroke_axis(fig, r1, "x")
    yname, ylog = _dash_stroke_axis(fig, r1, "y")
    exprs, coords = [], {}
    for which in ("x0", "y0", "x1", "y1"):
        e = CustomJSExpr(args={
            "fig": fig, "xname": xname, "yname": yname, "g": float(grow),
            "gl": None, "which": which, "xlog": bool(xlog),
            "ylog": bool(ylog), "xs1": xs1, "ys1": ys1, "tx1": tx1,
            "ty1": ty1, "osrc": r2.data_source, "xs2": xs2, "ys2": ys2,
            "tx2": tx2, "ty2": ty2}, code=_DASH_CLOSING_EDGE_JS)
        exprs.append(e)
        coords[which] = expr(e)
    line = {p: getattr(g2, p) for p in type(g2).properties()
            if p.startswith("line_") and p in Segment.properties()}
    line["line_cap"] = "square"
    seg = Segment(**coords, **line)
    for e in exprs:
        e.args = dict(e.args, gl=seg)
    out = fig.add_glyph(r1.data_source, seg)
    out.x_range_name = r1.x_range_name
    out.y_range_name = r1.y_range_name
    out.level = r2.level
    out.visible = r2.visible
    out.tags = list(out.tags or []) + ["dash_rarea_closing"]
    r1._dash_closing = out
    rs = list(fig.renderers)
    rs.remove(out)
    rs.insert(rs.index(r2) + 1, out)
    fig.renderers = rs
    for leg in list(getattr(fig, "legend", None) or ()):
        for it in list(getattr(leg, "items", None) or ()):
            rl = list(it.renderers or ())
            if r2 in rl and out not in rl:
                rl.insert(rl.index(r2) + 1, out)
                it.renderers = rl
    _dash_stroke_refresh(fig, r1.data_source, (seg,))
    if r2.data_source is not r1.data_source:
        r2.data_source.js_on_change(
            "data", _dash_stroke_refresh(fig, r1.data_source))
    return out


def _dash_stroke_outlines(fig, renderers):
    """Draw each bar, histogram bin and rbar outline of *renderers* where
    twoway's alignment puts it (WP-47 basic:PT-4, D-47-03.c, D-47-03.d).

    twoway strokes a bar's outline inside its edge by default (the
    scheme's ``alignstroke``), centred under lalign(center) and outside
    under lalign(outside): the outline rect's edges lie half a width in
    from, on, or out from the fill rect's, the same in px on a log axis
    (stroke_align_truth.json A01-A12, A22-A23); a bar narrower than its
    outline is drawn with the crossed edges, as twoway draws it (A24).
    Bokeh strokes centred, so a renderer the mappers marked with
    ``_dash_stroke_align`` (``GlyphMapper._apply_line_opts``) other than
    center keeps its fill with no stroke (``line_alpha`` 0) and gets an
    outline-only ``Quad`` over its own source and view, drawn right after
    it, whose four edges are ``_DASH_STROKE_EXPR_JS`` expressions: the
    fill's edges moved ``_dash_stroke_grow(align, w)`` px in screen
    space, kept exact on a resize and a range move
    (``_dash_stroke_refresh``).  It joins the fill's legend item, is
    tagged ``dash_outline`` and has no hover.  Run after the layer is
    turned and its date fields given their transforms, in both modes.
    Returns the outline renderers added."""
    from bokeh.core.properties import expr
    from bokeh.models import CustomJSExpr, Quad
    added = []
    rends = list(renderers or ())
    for r in rends:
        if type(getattr(r, "glyph", None)).__name__ in ("Line", "Patch") \
                and getattr(r, "_dash_stroke_align", None) is not None:
            _dash_stroke_polygon(fig, r, rends)
    # S3 batch 6: rarea's closing edges, each layer's two bound lines in
    # the order map_rarea drew them.
    _ra = [r for r in rends
           if "dash_rarea_outline" in (getattr(r, "tags", None) or ())]
    for _i in range(0, len(_ra) - 1, 2):
        _c = _dash_rarea_closing(fig, _ra[_i], _ra[_i + 1], rends)
        if _c is not None:
            added.append(_c)
    for r in rends:
        align = getattr(r, "_dash_stroke_align", None)
        g = getattr(r, "glyph", None)
        spec = _DASH_STROKE_RECT_SPECS.get(type(g).__name__)
        if align is None or spec is None or \
                getattr(r, "_dash_outline", None) is not None:
            continue
        lw = _dash_spec_value(getattr(g, "line_width", None))
        la = _dash_spec_value(getattr(g, "line_alpha", 1.0))
        lc = _dash_spec_value(getattr(g, "line_color", None))
        if not (isinstance(lw, (int, float)) and not isinstance(lw, bool)
                and math.isfinite(lw) and lw > 0) or lc is None or \
                (isinstance(la, (int, float)) and la <= 0):
            continue
        grow = _dash_stroke_grow(align, lw)
        if grow == 0.0:
            continue
        kind, names = spec
        sp, tf = {}, {}
        for nm in names:
            sp[nm], tf[nm] = _dash_stroke_spec(getattr(g, nm, None))
        xname, xlog = _dash_stroke_axis(fig, r, "x")
        yname, ylog = _dash_stroke_axis(fig, r, "y")
        wscr = str(getattr(g, "width_units", "data")) == "screen"
        hscr = str(getattr(g, "height_units", "data")) == "screen"
        exprs, edges = [], {}
        for which in ("left", "right", "bottom", "top"):
            e = CustomJSExpr(args={
                "fig": fig, "xname": xname, "yname": yname,
                "g": float(grow), "gl": None,
                "which": which, "kind": kind, "sp": sp, "tf": tf,
                "xlog": bool(xlog), "ylog": bool(ylog),
                "wscr": bool(wscr), "hscr": bool(hscr)},
                code=_DASH_STROKE_EXPR_JS)
            exprs.append(e)
            edges[which] = expr(e)
        line = {p: getattr(g, p) for p in type(g).properties()
                if p.startswith("line_")}
        quad = Quad(fill_color=None, fill_alpha=0.0, **edges, **line)
        # Each edge moves half the outline's width as drawn.
        for e in exprs:
            e.args = dict(e.args, gl=quad)
        kw = {"view": r.view} if getattr(r, "view", None) is not None \
            else {}
        out = fig.add_glyph(r.data_source, quad, **kw)
        out.x_range_name = r.x_range_name
        out.y_range_name = r.y_range_name
        out.level = r.level
        out.visible = r.visible
        out.tags = list(out.tags or []) + ["dash_outline"]
        out._dash_outline_of = r
        r._dash_outline = out
        rs = list(fig.renderers)
        rs.remove(out)
        rs.insert(rs.index(r) + 1, out)
        fig.renderers = rs
        g.line_alpha = 0.0
        for attr in ("nonselection_glyph", "muted_glyph", "hover_glyph",
                     "selection_glyph"):
            c = getattr(r, attr, None)
            if c is not None and not isinstance(c, str) and \
                    hasattr(c, "line_alpha"):
                c.line_alpha = 0.0
        for leg in list(getattr(fig, "legend", None) or ()):
            for it in list(getattr(leg, "items", None) or ()):
                rl = list(it.renderers or ())
                if r in rl and out not in rl:
                    # Right after its fill, as the figure draws them (the
                    # served legend is keyed in that order).
                    rl.insert(rl.index(r) + 1, out)
                    it.renderers = rl
        _dash_stroke_refresh(fig, r.data_source, (quad,))
        added.append(out)
    return added


def _dash_stamp_layer_rows(renderers, plot, source, view=None, static=False,
                           checked=False):
    """Stamp a layer's first renderer with the rows its axes read
    (WP-44 AX-19): ``_dash_rows_hull = {"source", "view", "x", "y",
    "peers", "static"}``, the variables of :func:`_dash_layer_rows_vars`
    that *source* holds, read through *view* by
    :func:`_dash_rows_hull_values` and by the saved page as a layer of the
    axis plan.  *peers* are the layer's renderers, whose glyph fields say a
    variable's date units.  *static* (a saved page with no filter, whose
    rows never move): the plan carries the values' ends as numbers, so the
    page does not embed *source* for them.  The first renderer that is no
    dot row (``dash_dots``, drawn from the scale) is stamped, and only when
    a row holds a variable of the layer and misses another
    (:func:`_dash_rows_partial`; *checked*: the caller found one).  A bar
    layer's ``_dash_bar_half`` (:meth:`GlyphMapper._bar_half`) is carried
    as ``"half"``, read by :func:`_dash_rows_hull_bar_ends` (D80 batch 2).
    Returns the stamped renderer or None.  Python attributes only."""
    want = _dash_layer_rows_vars(plot)
    data = getattr(source, "data", None)
    if data is None:
        return None
    want = {k: [v for v in vs if v in data] for k, vs in want.items()}
    if not (want["x"] or want["y"]):
        return None
    if not checked and not _dash_rows_partial(plot, data):
        # Every row holds all the layer's variables or none: the rows the
        # glyphs draw are the rows twoway reads, and no move adds a row.
        return None
    rs = [r for r in renderers or ()
          if getattr(r, "glyph", None) is not None
          and getattr(r, "data_source", None) is not None
          and not _dash_is_swatch(r)]
    own = [r for r in rs if "dash_dots" not in (getattr(r, "tags", None)
                                                or ())]
    if not own:
        return None
    own[0]._dash_rows_hull = {"source": source, "view": view,
                              "x": want["x"], "y": want["y"],
                              "peers": list(rs), "static": bool(static)}
    half = next((dict(p._dash_bar_half) for p in rs if isinstance(
        getattr(p, "_dash_bar_half", None), dict)), None)
    if half:
        own[0]._dash_rows_hull["half"] = half
    return own[0]


def _dash_rows_partial(plot, data):
    """True when some row of *data* holds a variable of layer *plot* and
    misses another (WP-44 AX-19): only then does twoway read rows the
    layer's glyphs do not draw.  *data* is a source's ``data`` or a
    frame."""
    names = []
    for k in _DASH_AXIS_VAR_KEYS["x"] + _DASH_AXIS_VAR_KEYS["y"]:
        v = plot.get(k) if isinstance(plot, dict) else None
        for name in (v if isinstance(v, (list, tuple))
                     else str(v or "").split()):
            if name and name in data and name not in names:
                names.append(name)
    if len(names) < 2:
        return False
    have = np.column_stack([np.isfinite(_dash_float_values(data[v],
                                                           coerce=True))
                            for v in names])
    return bool((have.any(axis=1) & ~have.all(axis=1)).any())


def _dash_keep_primary_ranges(fig):
    """Range the figure's own axes over the layers drawn on them only.

    A DataRange1d given no renderers ranges over every renderer on the
    figure, and BokehJS unites their bounds whatever range each draws on,
    so a yaxis(2) layer stretched the LEFT axis to its own data too:
    ``(line mpg weight) (line price weight, yaxis(2))`` drew the left axis
    from 0 to 11,000 and mpg flat along the bottom, in both modes (seen in
    a browser, 23sep2026).  When the figure has a second axis on a side,
    that side's own range is given exactly the renderers drawn on it -- the
    ones a range was already restricted to, where it was, else all of them
    -- and left alone when none is (a lone yaxis(2) layer).
    """
    from bokeh.models import DataRange1d
    for rng_attr, extra_attr, name_attr in (
            ("y_range", "extra_y_ranges", "y_range_name"),
            ("x_range", "extra_x_ranges", "x_range_name")):
        rng = getattr(fig, rng_attr)
        if not isinstance(rng, DataRange1d) or not getattr(fig, extra_attr):
            continue
        pool = list(rng.renderers) if rng.renderers not in ("auto", []) \
            else list(fig.renderers)
        own = [r for r in pool
               if getattr(r, name_attr, "default") == "default"
               and not _dash_is_swatch(r)]
        if own:
            rng.renderers = own


def _dash_limit_ranges_to_primary(fig, source):
    """Range the figure's remaining autoranged axes over every layer it
    draws -- the helper both modes run (WP-28 B2).

    WP-30 P1.3a: twoway's scale spans every drawn layer, so a fit, a CI
    band, scatteri and function stay in: each DataRange1d left (an axis
    with no finite value, which keeps Bokeh's autorange) is given every
    renderer but a colour key's swatches.  It used to be limited to the
    renderers drawn from the graph's own source *source*, which clipped a
    fit (``(scatter price mpg) (lfit price mpg)`` ran y from 2,660 where
    the fit reaches 1,458).  Nothing is done when no renderer draws from
    *source* (one ColumnDataSource or a list of them), as before.
    """
    from bokeh.models import DataRange1d
    srcs = list(source) if isinstance(source, (list, tuple)) else [source]
    if not any(hasattr(r, "data_source")
               and any(r.data_source is s for s in srcs)
               for r in fig.renderers):
        return
    every = [r for r in fig.renderers if not _dash_is_swatch(r)]
    for attr in ("x_range", "y_range"):
        rng = getattr(fig, attr)
        if isinstance(rng, DataRange1d):
            rng.renderers = every


def _dash_reset_value(widget):
    """*widget*'s opening value as plain JSON, for the saved reset script:
    a list for a multi or a range, a number (a date's milliseconds) or the
    sentinel text otherwise (WP-31 H2f)."""
    v = getattr(widget, "_dash_initial", widget.value)
    if isinstance(v, (list, tuple)):
        return [_dash_json_value(x) for x in v]
    return _dash_json_value(v)


# ---- The toolbar ---------------------------------------------------------------

#: Every figure's tools, in this order, in both render modes (WP-21).  A
#: string, not a list of tool objects: Bokeh's figure() builds new tools from
#: it on every call, so each figure owns its own.  The served app used to
#: hand ONE list of five tool objects to every figure it drew, so every
#: toolbar in the document held the same instances.
#:
#: The drag tool active when the page opens is still pan: Bokeh activates the
#: drag tool with the lowest ``default_order`` (pan 10, lasso 12, box zoom
#: 20, box select 30), not the first one listed.  Wheel zoom is still off
#: until its button is clicked -- a wheel tool with no modifier key is not
#: auto-activated -- so scrolling the page does not zoom a figure.  No
#: crosshair: in a grid's merged toolbar it draws its lines across every
#: figure at once, and the hover tool already reads values off a figure.
_DASH_FIGURE_TOOLS = ("pan,wheel_zoom,box_zoom,box_select,lasso_select,"
                      "undo,redo,reset,save")


def _dash_graph_options_of(graphs, name):
    """The graph_options of the graph the layout places under *name*.

    The key is ``_dash_layout_order``'s: the graph's name(), else its
    top-level name, else '' -- the one-line form's graph, which has no
    name.  Every grid used to match graph_options' own "name" alone, so
    the one-line graph's options were never found and its by(, cols(#))
    was ignored: `dash scatter mpg weight, by(foreign, cols(1))
    saving(f)' drew its panels side by side (WP-27).  The first graph with
    the key wins, as it did.  Malformed entries are skipped.
    """
    for g in graphs or ():
        if not isinstance(g, dict):
            continue
        go = g.get("graph_options")
        go = go if isinstance(go, dict) else {}
        if str(go.get("name") or g.get("name") or "") == str(name):
            return go
    return {}


def _dash_header_fragments(title_text, subtitle_text):
    """The dashboard header as two HTML fragments, either possibly empty.

    Escaped exactly once here: callers pass RAW text.  The classes are the
    ones the scheme's ``css_block()`` styles; the served app used to emit
    one classless Div with a hard-coded grey subtitle.
    """
    t = (f'<h2 class="db-title" style="margin-bottom:2px;">'
         f'{html.escape(title_text)}</h2>' if title_text else "")
    s = (f'<p class="db-subtitle" style="margin-top:0;margin-bottom:8px;">'
         f'{html.escape(subtitle_text)}</p>' if subtitle_text else "")
    return t, s


def _dash_header_models(title_text, subtitle_text, css=""):
    """The header as Bokeh Divs, for the plain grid and the served app.

    *css* is the scheme's ``css_block()``; a Bokeh 3 Div renders inside a
    shadow root, so the rules are attached to the Div itself rather than
    relied on from the page head.
    """
    from bokeh.models import Div, InlineStyleSheet
    sheets = [InlineStyleSheet(css=css)] if css else []
    # disable_math: a Div runs its text through MathJax unless told not to,
    # and the escaped title/subtitle is not maths.  Without this a title
    # holding a TeX pair (`$$\href{javascript:...}{x}$$') is rendered by
    # MathJax, whose `html' package turns \href into a live <a>.
    return [Div(text=frag, sizing_mode="stretch_width",
                disable_math=True, stylesheets=list(sheets))
            for frag in _dash_header_fragments(title_text, subtitle_text)
            if frag]


def _dash_clean_var_labels(raw):
    """``variableLabels`` as both renderers keep it: text keyed by name.

    A label that is ``""`` (an unlabelled variable, as Stata's exporter
    writes it) or not text becomes the name, so any ``.get(v, v)`` reads
    twoway's rule (:func:`_dash_var_label`); a mapping that is not a dict
    is ``{}``, and a key that is not non-empty text is dropped.  Every
    variable keeps its key, so membership still tells the dataset's
    variables from computed columns.  A malformed map used to abort the
    build (a list: ``'list' object has no attribute 'get'``; an int, dict
    or null label: a Bokeh validation error) -- WP-29 P0.3.
    """
    if not isinstance(raw, dict):
        return {}
    return {k: (v if isinstance(v, str) and v != "" else k)
            for k, v in raw.items() if isinstance(k, str) and k}


def _dash_attach_labels(mapper, variable_labels=None, value_labels=None,
                        value_label_names=None, date_vars=None,
                        numeric_formats=None, storage_types=None,
                        formats=None):
    """Give *mapper* the dataset's Stata metadata, in either render mode.

    ``_apply_colorvar`` reads value labels for the colour key and the
    variable label for its title; ``_apply_mlabel_opts`` reads date and
    numeric formats.  The served app built its mapper at module level and
    attached none of these, so a served colour key would have read "0"/"1"
    where the saved one reads "Domestic"/"Foreign".
    """
    mapper.variable_labels = (variable_labels if variable_labels is not None
                              else {})
    mapper.value_labels = value_labels if value_labels is not None else {}
    mapper.value_label_names = (value_label_names
                                if value_label_names is not None else {})
    mapper.date_vars = dict(date_vars or {})
    mapper.numeric_formats = dict(numeric_formats or {})
    mapper.storage_types = dict(storage_types or {})
    # Every display format, date pictures included (WP-28 S12): marker
    # labels and the colour key write a variable's own text.
    mapper.formats = dict(formats or {})
    return mapper

#: xline()/yline(): _gs_parse_and_log_lines.ado (1.1.6) :18-23, no ``*``.
_DASH_REFLINE_SUBOPT_TABLE = _dash_so_stage(1, False, (
    ("style", "st", "a"), ("noextend", "noex", "w"),
    ("extend", "ex", "w"), ("lstyle", "lst", "a"),
    ("lcolor", "lc", "a"), ("lwidth", "lw", "a"),
    ("lpattern", "lp", "a"), ("lalign", "la", "a"),
    ("axis", "ax", "a")))


def _dash_walked(models):
    """*models* walked once each, for hooks read back to back: one
    stand-in per root whose ``references()`` is the root's own, collected
    here, so ``_dash_by_stack_hooks`` and ``_dash_arrow_head_hooks`` (or
    ``_dash_tabs_keys_hook`` and ``_dash_slider_names_hook``) share one
    walk of the whole graph rather than making one each; one walk serves
    all four.  The models found are those of the walk: what the
    composites and the print layout add between the two pairs is a
    stylesheet or a callback, never a ``Tabs`` or a slider, the only
    models the second pair looks for."""
    from types import SimpleNamespace
    out = []
    for root in models or ():
        refs = _dash_refs(root) if hasattr(root, "references") else ()
        out.append(SimpleNamespace(references=(lambda r=refs: r)))
    return out


def _dash_error_hooks(err_div):
    """The window error hooks of a saved page (WP-31 H1): one ``CustomJS``
    for ``document_ready`` that sets ``window.onerror`` and listens for
    ``unhandledrejection``, each writing the failure into *err_div* (the
    filter row's error status Div) through ``dash_report_js_error``; the
    browser's benign "ResizeObserver loop" notice (a page whose height
    follows its width, WP-45 GW-6) is not a failure.  A
    Bokeh model, serialised with the document, so the page gains no
    inline script.  ``[]`` when *err_div* is None."""
    from bokeh.models import CustomJS
    if err_div is None:
        return []
    return [CustomJS(
        name="dash_error_hooks", args={"d": err_div},
        code=_DASH_JS_REPORT_JS
        + "\nwindow.onerror = function (msg, src, line, col, err) "
          "{ if (String(msg).indexOf('ResizeObserver loop') >= 0) "
          "{ return; } dash_report_js_error(err || msg, d); };\n"
          "window.addEventListener('unhandledrejection', function (ev) "
          "{ dash_report_js_error(ev && ev.reason ? ev.reason : ev, d); });"
          "\n")]


def _dash_arrow_head_hooks(models):
    """The arrowhead scripts (``CustomJS`` named ``dash_arrow_head``, WP-31
    C1) under *models*, for the document's ``document_ready`` hooks, beside
    ``_dash_by_stack_hooks``'.  Each is also put on ``start`` and ``end`` of
    every range its figure holds now, once: pan, zoom and reset keep the
    head's pixel size; and on the figure's ``inner_width`` and
    ``inner_height``, once: a layout that moves the frame inside the same
    canvas (the width scale's fonts and spacing, laid out after
    document_ready by the page's layout queue) changes no range and no
    canvas size.  Both modes call it on the finished layout.  D80 batch
    17: each script's ``lw0`` is its head glyph's stroke width on the
    finished page, the base the width scale (D66) draws it from, so the
    script reads the drawn scale from the glyph (set once)."""
    out, seen, cbs, fig_of = [], set(), [], {}
    for root in models or ():
        refs = root.references() if hasattr(root, "references") else ()
        for m in refs:
            # The figure each head renderer is drawn on: the script holds
            # the renderer, not the figure (WP-31 C1).  Asked of the class:
            # a model's own hasattr() of a name it lacks builds Bokeh's
            # did-you-mean list (difflib) on every miss, about a sixth of
            # a by() page's draw.  A model's properties are its class's.
            for r in (getattr(m, "renderers", None) or []) \
                    if hasattr(type(m), "x_range") else ():
                fig_of.setdefault(getattr(r, "id", None), m)
            if getattr(m, "name", "") != "dash_arrow_head" or \
                    type(m).__name__ != "CustomJS" or m.id in seen:
                continue
            seen.add(m.id)
            cbs.append(m)
    for m in cbs:
        out.append(m)
        hr = (m.args or {}).get("hr")
        _lw = getattr(getattr(hr, "glyph", None), "line_width", None)
        if "lw0" not in (m.args or {}) and isinstance(_lw, (int, float)) \
                and not isinstance(_lw, bool) and math.isfinite(_lw):
            m.args = dict(m.args, lw0=float(_lw))
        fig = fig_of.get(getattr(hr, "id", None))
        if fig is not None:
            rngs = [fig.x_range, fig.y_range]
            rngs += list((fig.extra_x_ranges or {}).values())
            rngs += list((fig.extra_y_ranges or {}).values())
            for rng in rngs:
                for ev in ("start", "end"):
                    have = rng.js_property_callbacks.get("change:" + ev, [])
                    if not any(c is m for c in have):
                        rng.js_on_change(ev, m)
            for ev in _DASH_SPAN_KEYS[:2]:
                have = fig.js_property_callbacks.get("change:" + ev, [])
                if not any(c is m for c in have):
                    fig.js_on_change(ev, m)
    return out


#: xline()/yline() sub-options dash honours (lstyle() and lalign(): WP-30
#: P1.21a; style(), noextend and extend: WP-30 P1.21b).
_DASH_REFLINE_SUBOPTS = frozenset({
    # BEGIN table _DASH_REFLINE_SUBOPTS (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "lcolor", "lpattern", "lwidth", "lstyle", "lalign", "style",
    # END table _DASH_REFLINE_SUBOPTS
})


def _dash_reference_lines(fig, graph_opts, seen=None, key="", scheme=None):
    """xline()/yline() as Spans, in both modes: a numlist of positions and
    lcolor()/lpattern()/lwidth(); every other sub-option named.

    With *scheme* given the line is the scheme's `xyline' style (`color
    xyline', `linepattern xyline', `linewidth xyline'), as twoway draws
    it: cranberry and solid under s2color, black and dashed under stcolor
    (measured 24sep2026 from twoway's SVG export).  Without one it is
    stcolor's, black and dashed.  An explicit sub-option still wins.  The
    generated app carried its own copy of this; one text now.
    """
    from bokeh.models import Span
    for opt, dim in (("xline", "height"), ("yline", "width")):
        raw = (graph_opts or {}).get(opt, "")
        bad = []
        # yline(#, axis(2)) -- dash's yline2() -- on the second axis's
        # range (WP-29 P0.5), only where the figure has one: an unused
        # second-axis option is named at build time
        # (_dash_unused_second_axis_notes).  A line never widens an axis.
        # Axes 3-9 alike, from the graph's axisn object (WP-31 C10c).
        letter = "y" if opt == "yline" else "x"
        extra = fig.extra_y_ranges if opt == "yline" else fig.extra_x_ranges
        for num in range(2, 10):
            raw2 = _dash_axisn_value(graph_opts, letter, num, "line")
            rname = f"{letter}{num}"
            if raw2.strip() and rname in extra:
                for values, style in _dash_refline_instances(raw2, bad):
                    _dash_refline_draw(fig, opt, dim, values, style, scheme,
                                       Span, range_name=rname)
        if not raw:
            # The legacy list form, xline_values/yline_values: positions
            # only, no sub-options.  dash.ado never writes it; the saved
            # renderer has always accepted it.
            values = []
            for v in (graph_opts or {}).get(opt + "_values", []) or []:
                values.extend(_dash_refline_positions(str(v), []))
            instances = [(values, {})] if values else []
        else:
            instances = _dash_refline_instances(raw, bad)
        _dash_report_suboptions(opt, bad, seen, key)
        # Positions times panels, over the render (WP-30 P1.21a): dash.ado
        # refuses past $dash_max_reflines; this is the ceiling for a spec
        # that came another way.
        total = _dash_refline_tally(
            seen, sum(len(v) for v, _ in instances))
        if total > _DASH_LIMITS["reflines"][1]:
            raise DashLimitError(
                "dash: this dashboard draws more than "
                f"{_DASH_LIMITS['reflines'][1]:,} reference lines "
                "(positions times by() panels), the most any dashboard "
                "draws.")
        for values, style in instances:
            _dash_refline_draw(fig, opt, dim, values, style, scheme, Span)


def _dash_refline_tally(seen, n, _slot=[None, 0]):
    """The running count of reference-line positions drawn in one render
    (WP-30 P1.21a): *n* added to the total kept for the render's *seen*
    set, which is held in the slot so its ``id`` cannot be reused while
    the slot keeps it.  A different set starts a new total; *seen* None
    counts this call alone.  ``make_document`` and ``render`` are
    synchronous, so one slot is enough.  Returns the running total."""
    if seen is None:
        return n
    if _slot[0] is not seen:
        _slot[0] = seen
        _slot[1] = 0
    _slot[1] += n
    return _slot[1]


def _dash_refline_positions(text, bad):
    """The positions of one copy's text as Stata's numlist reads them
    (WP-30 P1.21a): ``a(b)c``, ``a[b]c``, ``a/b``, ``x y to z``, ``x y:z``
    through :func:`_dash_expand_numlist`, at most 2,500, each value once,
    in order.  A token holding ``_`` or one that reads as a non-finite
    number is appended to *bad*, as is the whole text when it asks for
    more than 2,500 (then nothing is drawn); finite values only."""
    toks, keep = [], []
    for kind, tok in _dash_axis_tokens(str(text)):
        if kind != "bare":
            bad.append(tok)
            continue
        toks.append(tok)
    for tok in toks:
        if "_" in tok:
            bad.append(tok)
            continue
        try:
            if not math.isfinite(float(tok)):
                bad.append(tok)
                continue
        except ValueError:
            pass
        keep.append(tok)
    values, too_many, nbad = _dash_expand_numlist(keep, limit=2500)
    if too_many:
        bad.append(str(text).strip())
        return []
    bad.extend(nbad)
    out, done = [], set()
    for v in values:
        if math.isfinite(v) and v not in done:
            done.add(v)
            out.append(v)
    return out


def _dash_refline_instances(raw, bad):
    """``[(positions, {sub-option: value}), ...]``: the lines of one
    xline()/yline() value, each copy of the option its own entry.

    twoway draws each copy of a repeated yline() in its own style --
    yline(20, lcolor(red)) yline(30) is a red line at 20 and a default one
    at 30 (measured 24sep2026 from the SVG export; added_line_options.sthlp,
    "each is executed separately") -- and dash.ado joins the copies with a
    comma between them (_dash_rep_merge): ``20, lcolor(red), 30``.  The
    copies are :func:`_dash_refline_copies`' (any run of positions starts
    one, WP-30 P1.21a), each copy's positions
    :func:`_dash_refline_positions`'.  A copy whose positions are all bad
    draws nothing, and its style never reaches another copy.  Sub-options
    dash does not draw, and unreadable tokens, are appended to *bad*, as
    written.
    """
    instances = []
    for text, subs in _dash_refline_copies(raw):
        values = _dash_refline_positions(text, bad)
        style = {}
        for tok in _dash_by_tokens(" ".join(subs)):
            # twoway's spellings, lower case only (WP-30 P1.19): lc() is
            # lcolor(); a typed abbreviation is kept for the note.
            typed = tok.split("(", 1)[0].strip()
            name = (_dash_subopt_canon(typed, _DASH_REFLINE_SUBOPT_TABLE)
                    if "(" in tok else None)
            if "(" not in tok and _dash_subopt_canon(
                    typed, _DASH_REFLINE_SUBOPT_TABLE) in ("noextend",
                                                           "extend"):
                # The extent words (WP-30 P1.21b): drawn, never named.
                style[_dash_subopt_canon(
                    typed, _DASH_REFLINE_SUBOPT_TABLE)] = True
                continue
            if name in _DASH_REFLINE_SUBOPTS:
                style[name] = _dash_subopt_arg(tok)
                if typed != name:
                    style.setdefault("_typed", {})[name] = typed
                continue
            bad.append(tok)
        if values:
            instances.append((values, style))
    return instances


def _dash_refline_draw(fig, opt, dim, values, style, scheme, Span,
                       range_name="default"):
    """One copy of xline()/yline(): a Span at each position, in the
    scheme's `xyline' style unless its sub-options say otherwise, on the
    range *range_name* -- ``"y2"``/``"x2"`` for a yline(#, axis(2)) copy
    (WP-29 P0.5); a second axis of dates reads dates, as the first does
    (WP-30 P1.23a)."""
    kw_pt = None
    if style.get("lstyle"):
        # lstyle(): any line style name, through the scheme's chain (WP-30
        # P1.21a; S32/S36's style_bundle); an unknown name is foreground's
        # attributes with twoway's note.  lcolor() etc. win below.
        b = (scheme if scheme is not None
             else SchemeParser.fallback()).style_bundle(
                 "line", style["lstyle"]) or {}
        kw = {"line_color": b.get("line"),
              "line_dash": list(b.get("line_dash") or []),
              "line_width": b.get("line_width",
                                  OptionTranslator.translate_lwidth("medium"))}
    elif scheme is not None:
        kw = {"line_color": scheme.xyline_color,
              "line_dash": list(scheme.xyline_dash),
              "line_width": scheme.xyline_width}
        # WP-31 E6: *# multiplies xyline's unfloored width.
        kw_pt = scheme.linewidth_pt("xyline")
    else:
        kw = {"line_color": "#000000", "line_dash": "dashed",
              "line_width": OptionTranslator.translate_lwidth("medium")}
    # lalign(): twoway draws no difference; another value is noted in
    # twoway's words (class alignstroke) and drawn as without it.
    la = str(style.get("lalign") or "").strip()
    if la and la not in ("inside", "outside", "center"):
        _dash_warn_once(
            ("refline-lalign", _dash_display(la)),
            f"dash: named style {_dash_display(la)} not found in class "
            "alignstroke, default attributes used")
    # lcolor() in Stata's colour grammar with the scheme's bg/fg (WP-30
    # P1.13a): an unknown colour is black with the note, as twoway draws
    # yline(25, lcolor(bogus)); a malformed one keeps the default.
    if style.get("lcolor"):
        # A bare *#/%# takes the line's own colour and a %# is its
        # opacity (WP-30 P1.13b).
        _lb = kw.get("line_color")
        hx, _alpha = OptionTranslator.parse_color_alpha(
            str(style["lcolor"]),
            f"{opt}({style.get('_typed', {}).get('lcolor', 'lcolor')})",
            base=_lb if isinstance(_lb, str) else None,
            **OptionTranslator.scheme_colour_context(scheme))
        if hx is not None:
            kw["line_color"] = hx
        if _alpha is not None:
            kw["line_alpha"] = _alpha
    # An unknown style inside xline()/yline() is named through the one
    # helper, as a plot option's is: lpattern() and lwidth() were
    # dropped in silence.
    for sub, what, fn, attr in (
            ("lpattern", "line pattern", OptionTranslator.translate_lpattern,
             "line_dash"),):
        if style.get(sub):
            try:
                kw[attr] = fn(style[sub])
            except (ValueError, TypeError):
                _dash_style_note(
                    f"{opt}({style.get('_typed', {}).get(sub, sub)})",
                    style[sub], what, "the default")
    # lwidth() in Stata units; *# multiplies the xyline width (WP-30 P1.12b).
    if style.get("lwidth"):
        try:
            kw["line_width"] = OptionTranslator.translate_lwidth(
                style["lwidth"], kw["line_width"],
                OptionTranslator.size_ref_of(fig), default_pt=kw_pt)
        except (ValueError, TypeError):
            _dash_style_note(
                f"{opt}({style.get('_typed', {}).get('lwidth', 'lwidth')})",
                style["lwidth"], "line width", "the default")
    kind = _dash_axis_date_kind(
        fig, (("x" if opt == "xline" else "y") if range_name == "default"
              else range_name))
    if kind:
        # A number given for a date axis is a date in the variable's
        # unit, as twoway reads it: xline(14979) on a %td axis is
        # 04jan2001, where it was drawn at 1970-01-01 00:00:14.979.
        pos = _dash_axis_positions(values, kind)
        _dash_note_not_dates(
            opt, [_fmt_num(v) for v, p in zip(values, pos) if p is None],
            kind)
        values = [p for p in pos if p is not None]
    if range_name != "default":
        kw["y_range_name" if dim == "width" else "x_range_name"] = range_name
    # lstyle(none) with no lcolor(): no line (WP-30 P1.21a).
    if kw.get("line_color") is None or not values:
        return
    # Above the grid, below the glyphs, as twoway draws added lines; one
    # assignment for the copy (WP-30 P1.21a).
    low, high = _dash_refline_extent_flags(style, scheme)
    if low and high:
        spans = [Span(location=v, dimension=dim, level="underlay", **kw)
                 for v in values]
        fig.center = [*fig.center, *spans]
        return
    # An unextended end (WP-30 P1.21b, D-50a): a headless Arrow in data
    # units, its ends on the spanned axis written once every range is
    # final (_dash_refline_extents); the location is a finite placeholder.
    from bokeh.models import Arrow
    letter = "y" if dim == "height" else "x"
    arrows = []
    for v in values:
        ends = ({"x_start": v, "x_end": v, "y_start": v, "y_end": v})
        a = Arrow(start=None, end=None, level="underlay", **ends, **kw)
        arrows.append(a)
    if not hasattr(fig, "_dash_refline_arrows"):
        fig._dash_refline_arrows = []
    fig._dash_refline_arrows.extend((a, letter, low, high) for a in arrows)
    fig.center = [*fig.center, *arrows]


def _dash_refline_extent_flags(style, scheme):
    """``(low, high)``: whether one xline()/yline() copy reaches the frame
    at its low end (the bottom of an xline, the left of a yline, whatever
    the axis direction) and its high end (WP-30 P1.21b).

    twoway's edit order (_gs_parse_and_log_lines.ado 1.1.6): the scheme's
    ``yesno xyline_extend_low/high`` (gridlinestyle-default; yes when no
    scheme is given), then ``style()`` -- ``default`` or empty the scheme,
    ``extended`` both yes, ``unextended`` both no, any other name (case as
    typed) the default with twoway's note -- then ``noextend`` both no,
    then ``extend`` both yes, whatever order they were typed in."""
    low = bool(getattr(scheme, "xyline_extend_low", True))
    high = bool(getattr(scheme, "xyline_extend_high", True))
    if "style" in style:
        name = str(style.get("style") or "").strip()
        if name == "extended":
            low = high = True
        elif name == "unextended":
            low = high = False
        elif name not in ("", "default"):
            _dash_warn_once(
                ("refline-style", _dash_display(name)),
                f"dash: named style {_dash_display(name)} not found in "
                "class gridlinestyle, default attributes used")
    if style.get("noextend"):
        low = high = False
    if style.get("extend"):
        low = high = True
    return low, high


def _dash_empty_layers(plots, df, masks=None, graph=None):
    """The indices of *plots* twoway titles as emptied layers (WP-47 DG-7,
    D-47-02.f): an lfit, qfit, lfitci, qfitci or histogram with no row --
    the graph's and the plot's qualifiers applied (*graph*'s and the
    plot's ``qual_col`` through *masks*, else their if/in text), its y and
    x (a histogram's variable) finite and, where weighted, its weight above
    zero.  twoway leaves the variable it makes for such a fit unlabelled
    (varlabel_mlabel_truth.json empty.lfit keys "mpg"), titles a histogram
    "x" (empty.hist), and keeps kdensity's and lowess's texts
    (empty.kdensity, empty.lowess); fpfit, lpoly, mband and mspline it
    refuses.  *df* is the build's frame, before any filter move, so both
    modes judge the same rows.  Total: a frozenset; a plot that is not a
    dict, a column or mask that is missing, or a qualifier that cannot be
    read counts as rows; it never raises."""
    out = set()
    try:
        cols = set(df.columns)
    except Exception:
        return frozenset()

    def _rows(obj, frame):
        # The rows *obj*'s qualifier keeps of *frame*; None when it cannot
        # be read.
        try:
            q = _dash_qual_mask(obj, masks)
            if not isinstance(obj, dict):
                return frame
            go = obj.get("graph_options")
            go = go if isinstance(go, dict) else {}
            _if = str(go.get("if_expr") or obj.get("if_expr") or "").strip()
            _in = str(go.get("in_expr") or obj.get("in_expr") or "").strip()
            if q is None and not _if and not _in:
                return frame
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                return _dash_qualified_frame(frame, _if, _in, copy=False,
                                             qual=q)
        except Exception:
            return None

    base = _rows(graph, df)
    if base is None:
        return frozenset()
    for i, plot in enumerate(plots or ()):
        if not isinstance(plot, dict):
            continue
        ptype = str(plot.get("type", "") or "").strip().lower()
        if ptype not in ("lfit", "qfit", "lfitci", "qfitci", "histogram"):  # types: empty_no_row
            continue
        opts = plot.get("options")
        opts = opts if isinstance(opts, dict) else {}
        need = ([plot.get("var") or plot.get("yvar")] if ptype == "histogram"
                else [plot.get("yvar"), plot.get("xvar")])
        _wt, wexp = _dash_weight_spec(opts)
        if not all(isinstance(v, str) and v in cols for v in need) or (
                wexp and wexp not in cols):
            continue
        rows = _rows(plot, base)
        if rows is None:
            continue
        try:
            keep = np.ones(len(rows), dtype=bool)
            for v in need + ([wexp] if wexp else []):
                x = pd.to_numeric(rows[v], errors="coerce").to_numpy(
                    dtype=float, na_value=np.nan)
                keep &= np.isfinite(x) & ((x > 0) if v == wexp else True)
            if not keep.any():
                out.add(i)
        except Exception:
            continue
    return frozenset(out)


def _dash_mark_empty_layers(plots, df, masks=None, graph=None):
    """Mark each plot of *plots* that :func:`_dash_empty_layers` finds
    empty with ``"_dash_empty": True``, which :func:`_dash_layer_series`
    reads for its titles and keys (WP-47 DG-7), and take the mark off
    every other plot, so none survives from an earlier figure.  Both
    modes call it once per figure, before the titles are built.  Plots
    that are not dicts are left alone; it never raises."""
    empt = _dash_empty_layers(plots, df, masks, graph)
    for i, plot in enumerate(plots or ()):
        if not isinstance(plot, dict):
            continue
        if i in empt:
            plot["_dash_empty"] = True
        else:
            plot.pop("_dash_empty", None)


def _dash_hover_row(col, label, fmt="", kind="", storage="", cache=None,
                    text_col=None):
    """One tooltip row for column *col*, in its Stata display format.

    Args:
        fmt:      The variable's display format.
        kind:     Its date kind (the column holds epoch milliseconds).
        storage:  Its storage type (a float writes its float32 value).
        cache:    The document's formatter models
                  (:func:`_dash_fmt_hover`).
        text_col: When given (G16, WP-28 S14), the row reads this column
            instead, with no format -- a value-labelled variable's
            tooltip shows its label text, never a formatted number.

    Returns:
        ``(field, (formatter key, CustomJSHover) or None)``.  A variable
        with a writable format, or a date, is ``@{col}{custom}``, written
        by section 04's JavaScript writer with the format in the
        formatter's ``args`` (GAPS2 E3, G6); any other column is plain.
    """
    if text_col:
        return (label, f"@{{{text_col}}}"), None
    if kind:
        fmt = _dash_date_fmt(fmt, kind)
    elif not _dash_fmt_writes_number(fmt):
        return (label, f"@{{{col}}}"), None
    return ((label, f"@{{{col}}}{{custom}}"),
            (f"@{{{col}}}", _dash_fmt_hover(fmt, kind, storage, cache)))


def _dash_hover_layer_vars(plot):
    """The variables one layer plots, in the order its tooltip names them.

    An ordinary layer: its x, then its y (or a range's lower end), then a
    range's upper end.  A paired-coordinate layer: its two points, x1 y1
    x2 y2.  A layer that plots no variable -- an immediate list, a function
    -- names none.

    Args:
        plot: One plot spec.

    Returns:
        A list of variable names, possibly empty.
    """
    plot = plot or {}
    ptype = str(plot.get("type", "") or "").lower()
    if ptype in _DASH_PC_TYPES:
        keys = ("x1var", "y1var", "x2var", "y2var")
    elif ptype in _DASH_RANGEPT_TYPES:
        # WP-31 B1: the range's ends, then its marker (y3).
        keys = ("xvar", "yvar1", "yvar2", "yvar")
    elif ptype in _DASH_CONTOUR_TYPES:
        # WP-31 B4b: the plane, then the variable cut into levels.
        keys = ("xvar", "yvar", "zvar")
    else:
        keys = ("xvar", "yvar", "yvar1", "yvar2")
    out = []
    for k in keys:
        v = plot.get(k, "")
        if isinstance(v, str) and v and v not in out:
            out.append(v)
    return out


#: The longest accessible name dash writes (WP-31 K6, D-54a).
_DASH_ARIA_MAX = 120


def _dash_aria(model, text, **extra):
    """Give *model* the accessible name *text* (WP-31 K6): ``aria-label``
    in its host ``html_attributes``, merged into any it has, with *extra*
    attributes (``role="group"``; an underscore in a key is a hyphen).
    The name is its printable characters, at most 120 of them
    (``_dash_display``); BokehJS writes it with ``setAttribute``, so it is
    inert.  An empty *text* sets only *extra*.  Returns *model*."""
    attrs = dict(getattr(model, "html_attributes", None) or {})
    for k, v in extra.items():
        attrs[k.replace("_", "-")] = str(v)
    # Unprintable characters are dropped, not shown as "?": the word
    # joiner that breaks a slider title's TeX delimiters is no text.
    name = " ".join("".join(ch for ch in str(text or "")
                            if ch.isprintable() or ch.isspace()).split())
    if name:
        attrs["aria-label"] = _dash_display(name, _DASH_ARIA_MAX)
    model.html_attributes = attrs
    return model


def _dash_figure_name(graph_opts, plots):
    """A figure's accessible name (WP-31 K6, D-54a), derived, never
    invented: the graph's ``title()`` text when it has one, else the first
    layer described -- ``"scatter of mpg versus weight"`` (its y variables,
    then its x), ``"histogram of mpg"`` for a univariate layer,
    ``"pcspike of y1 x1 to y2 x2"`` for paired coordinates, the type alone
    for a layer that plots no variable -- and ``", <n> more layers"`` when
    the graph has more than one.  Variable labels are not used.  At most
    120 characters (``_dash_aria`` caps it)."""
    title = _parse_textbox_opt(
        str((graph_opts or {}).get("title", "") or ""))[0]
    title = " ".join(_dash_graph_text_plain(title).split())
    if title:
        return title
    plots = [p for p in (plots or []) if isinstance(p, dict)]
    if not plots:
        return "graph"
    p = plots[0]
    ptype = str(p.get("type", "") or "graph").lower()
    if ptype in _DASH_PC_TYPES:
        y1, x1, y2, x2 = (str(p.get(k, "") or "") for k in
                          ("y1var", "x1var", "y2var", "x2var"))
        name = f"{ptype} of {y1} {x1} to {y2} {x2}"
    elif isinstance(p.get("var"), str) and p.get("var"):
        name = f"{ptype} of {p['var']}"
    else:
        vs = _dash_hover_layer_vars(p)
        if len(vs) >= 2:
            name = f"{ptype} of {' '.join(vs[1:])} versus {vs[0]}"
        elif vs:
            name = f"{ptype} of {vs[0]}"
        else:
            name = ptype
    more = len(plots) - 1
    if more > 0:
        name += f", {more} more layer" + ("s" if more > 1 else "")
    return " ".join(name.split())


def _dash_name_figure(fig, graph_opts, plots):
    """Name *fig*'s host for assistive technology (WP-31 K6): the
    ``aria-label`` :func:`_dash_figure_name` derives, with ``role="group"``
    when the figure has a toolbar and ``role="img"`` when it has none.  A
    toolbar holds focusable controls (its Bokeh logo is a link) and an
    img's children are presentational, which axe reports as
    nested-interactive.  Both modes call it on the figure they have just
    built."""
    bare = (getattr(fig, "toolbar_location", None) is None
            or not list(getattr(fig, "tools", None) or []))
    return _dash_aria(fig, _dash_figure_name(graph_opts, plots),
                      role="img" if bare else "group")


def _dash_table_spec(graph_opts, limits=None):
    """A graph's ``table`` option (WP-31 H2t), or None when it has none.

    *graph_opts*' ``table`` is dash.ado's value: ``"on"`` for the bare
    word, else the text of ``table(rows(#) open)``.  Returns ``{"rows":
    cap, "open": bool}``: *cap* is ``rows(#)`` when given, else the
    ``table_rows`` limit of *limits* (``_dash_limits``), held to 1 ..
    the limit's ceiling; ``open`` draws the table unfolded.
    """
    raw = str((graph_opts or {}).get("table", "") or "").strip()
    if not raw:
        return None
    default, ceiling, _glob = _DASH_LIMITS["table_rows"]
    lim = limits if isinstance(limits, dict) else {}
    cap = lim.get("table_rows") or default
    m = re.search(r"(?:^|\s)rows\(\s*([0-9]{1,9})\s*\)", raw)
    if m:
        cap = int(m.group(1))
    cap = max(1, min(int(cap), ceiling))
    is_open = bool(re.search(r"(?:^|\s)open(?:\s|$)", raw))
    return {"rows": cap, "open": is_open}


def _dash_data_table(fig, columns, spec, source=None, mask=None,
                     fields=None):
    """Build a graph's folded data table (WP-31 H2t) and hang it on *fig*.

    *columns* is ``[(var, title)]`` (:func:`_dash_table_text_frame`),
    *spec* :func:`_dash_table_spec`'s.  The table is bound to the source
    the figure draws its rows from -- the first renderer whose source
    holds every text column, with that renderer's view mask
    (``GlyphMapper._view_mask``) -- or to *source* and *mask* when given
    (a by() graph's table over every panel's rows).  Its view is ONE
    ``IndexFilter`` of the first ``rows`` drawn positions (DECISIONS A29;
    S51 rewrites ``indices`` on a brush), the cap in its tags.  Under it a
    ``Div`` note, shown when more rows are drawn than listed, and over it
    a ``Toggle``.  Sets ``fig._dash_table = (toggle, table, note)`` and
    returns it; None (and nothing set) when no source carries the text.
    *fields*, when given, names the source's column of each entry of
    *columns* outright (a shape layer's table, ``_dash_shape_table``).
    """
    from bokeh.models import (CDSView, CustomJS, DataTable, Div,
                              IndexFilter, TableColumn, Toggle)
    if not spec or not columns:
        return None
    # WP-52 SE-3: a shape layer's table lists its shape source's own
    # columns (*fields*), not a variable's text column.
    fields = (list(fields) if fields is not None
              else [_DASH_TABLE_PREFIX + v for v, _t in columns])
    src = source
    if src is None:
        for r in getattr(fig, "renderers", []) or []:
            ds = getattr(r, "data_source", None)
            data = getattr(ds, "data", None)
            if data is None or not all(f in data for f in fields):
                continue
            src = ds
            mask = GlyphMapper._view_mask(getattr(r, "view", None),
                                          len(data[fields[0]]))
            break
    if src is None or fields[0] not in src.data:
        return None
    n = len(src.data[fields[0]])
    kept = (np.flatnonzero(np.asarray(mask, dtype=bool)) if mask is not None
            else np.arange(n))
    cap = int(spec["rows"])
    n_drawn = int(len(kept))
    capped = bool(n_drawn > cap)
    cols = [TableColumn(field=f, title=str(t), sortable=True)
            for f, (_v, t) in zip(fields, columns)]
    dt = DataTable(
        source=src,
        view=CDSView(filter=IndexFilter(
            indices=[int(i) for i in kept[:cap]])),
        columns=cols, index_position=None, sortable=True,
        height=min(400, 28 + 25 * min(n_drawn, cap)),
        sizing_mode="stretch_width", visible=bool(spec["open"]),
        tags=["dash_table", "dash_table_cap=%d" % cap])
    # WP-31 K6: the table is a region named after its figure.
    _dash_aria(dt, "Data table of " + str(
        (getattr(fig, "html_attributes", None) or {}).get("aria-label")
        or "the graph"), role="region")
    # The rows of a view narrower than its source (a layer's own if/in):
    # the saved renderer then lists a copy of them (DashRenderer.
    # _dash_table_copy), since its IndexFilter is not rebuilt by a move.
    dt._dash_view_rows = (None if mask is None or bool(np.all(mask))
                          else [int(i) for i in kept])
    note = Div(text=html.escape(_DASH_TABLE_CAP_NOTE.format(cap=cap)),
               visible=bool(spec["open"]) and capped,
               tags=["dash_table_note"], html_attributes={"role": "note"})
    toggle = Toggle(label="Data table", active=bool(spec["open"]),
                    button_type="light", tags=["dash_table_toggle"],
                    html_attributes={
                        "role": "group",
                        "aria-label": "Show or hide the data table"})
    toggle.js_on_change("active", CustomJS(
        args=dict(dt=dt, note=note, capped=capped),
        code=_DASH_TABLE_TOGGLE_JS))
    fig._dash_table = (toggle, dt, note)
    return fig._dash_table


def _dash_build_hover(fig, xvar, y1var, y2var, hover_extra,
                      var_labels=None, date_vars=None, numeric_formats=None,
                      univar="", layers=None, value_labels=None,
                      value_label_names=None, formats=None,
                      storage_types=None, fmt_cache=None):
    """Give *fig* its one comprehensive HoverTool, in either render mode.

    GAPS.md D2: ``HoverTool`` was imported into the generated app and never
    instantiated.  The only tooltips a served figure had were the ones
    ``map_scatter`` and ``map_line`` add for themselves, so bar, histogram,
    area, every range type and every fit had none at all, and ``hover()``
    was ignored -- while the saved dashboard built a comprehensive tool here
    and listed the extras.

    The saved renderer had its own defect at the same spot: it built the
    comprehensive tool but removed the mappers' tools only when ``hover()``
    was given, so a plain ``dash scatter mpg weight`` carried TWO HoverTools
    with identical tooltips.  Both are fixed by building the tool in one
    place and clearing what came before, unconditionally.

    Which rows appear is decided from the columns the figure's renderers
    actually carry, so the two modes agree without either of them having to
    know how the other builds its sources.  Renderers that carry every
    referenced column get the comprehensive tool; the rest get the generic
    x/y or bin tooltip they can actually answer, rather than a row of
    ``???``.

    Args:
        fig:              The Bokeh figure, with its renderers already added.
        xvar:             The graph's x variable, or "".
        y1var, y2var:     The graph's y variable(s); y2var is the upper
                          boundary of a range plot, or "".
        hover_extra:      Extra variables named by ``hover()``, as a list.
        var_labels:       ``{varname: label}`` for the tooltip's left column.
        date_vars:        ``{varname: "td"|"tc"|...}`` for date formatting.
        numeric_formats:  ``{varname: "%9.0fc"}`` Stata display formats.
        univar:           The single variable of a ``histogram`` or
                          ``kdensity``, whose bins the fallback tooltip
                          names.  Deliberately NOT folded into *y1var*: a
                          kdensity's y column is a density, and calling it
                          ``mpg`` would be wrong rather than merely vague.
        layers:           ``[(plot_spec, [renderer, ...]), ...]``, the
                          figure's layers in draw order.  Given, each
                          layer's renderers get a tooltip naming the
                          variables THAT layer plots
                          (``_dash_hover_layer_vars``) plus *hover_extra*;
                          layers naming the same variables share one tool.
                          Without it every renderer got the tooltip of
                          *xvar*/*y1var*/*y2var* -- the first layer's -- so
                          in ``scatter mpg weight || scatter price weight``
                          a point of price showed its mpg (BUGS.md,
                          24sep2026).  Renderers in no layer keep that.
        formats:          ``{varname: fmt}``, every display format (WP-28
                          S12); *numeric_formats* stands in when absent.
        storage_types:    ``{varname: type}``.
        fmt_cache:        The document's formatter models.
    """
    var_labels = var_labels or {}
    date_vars = date_vars or {}
    numeric_formats = numeric_formats or {}
    formats = numeric_formats if formats is None else formats
    storage_types = storage_types or {}

    # Whatever came before -- a mapper's own per-layer tool, or Bokeh's
    # default -- is replaced, not added to.
    fig.tools = [t for t in fig.tools if not isinstance(t, HoverTool)]

    # A ci band's outline is the band's polygon, drawn from a source of its
    # own (GlyphMapper._ci_band_glyphs): a tooltip on it would name the
    # polygon's vertices, so it answers for nothing; the band does.  A
    # connect(none) line is drawn hidden and answers for nothing either
    # (_dash_join_hide; WP-30 P1.8a).  An area's outline ring (WP-34
    # PIC-1) is its polygon too: like a ci band's outline, its vertices
    # answer for nothing; the fill does.  Its key swatch, one NaN row
    # drawn for the legend, answers for nothing either.
    _rends = [r for r in fig.renderers if getattr(r, "data_source", None)
              is not None
              and "dash_ci_outline" not in (getattr(r, "tags", None) or [])
              and "dash_area_outline" not in (getattr(r, "tags", None) or [])
              # S3 batch 6: nor rarea's closing edges; its fill does.
              and "dash_rarea_closing" not in (getattr(r, "tags", None) or [])
              and not getattr(r, "_dash_key_glyph", False)
              and "dash_join_none" not in (getattr(r, "tags", None) or [])
              # WP-31 B5b: dot's rows answer for nothing; the marker does.
              and "dash_dots" not in (getattr(r, "tags", None) or [])
              # WP-47 basic:PT-11: nor a back marker; its marker does.
              and "dash_backmarker" not in (getattr(r, "tags", None) or [])
              # WP-42 CV-7: a colorvar key's proxy draws nothing.
              and "dash_key_proxy" not in (getattr(r, "tags", None) or [])
              # WP-58: nor a shape or text of a picture read from
              # Stata's own (meta forestplot); its rows' band does.
              and not getattr(r, "_dash_no_hover", False)]
    # WP-52 SE-3: a graph family's shape layer answers with its own rows
    # (its groups, its statistic by name, its row count), never with the
    # data variables', which its source does not hold.
    # WP-59: a layer may ask for the pointer's x alone to choose its row
    # (``_dash_shape_hover_mode`` "vline": a stacked series' edge) and
    # bring the formatters of its rows (``_dash_shape_hover_formats``).
    for _r in _rends:
        if getattr(_r, "_dash_shape_hover", None):
            fig.add_tools(HoverTool(
                tooltips=list(_r._dash_shape_hover), renderers=[_r],
                mode=getattr(_r, "_dash_shape_hover_mode", "mouse"),
                formatters=dict(getattr(
                    _r, "_dash_shape_hover_formats", None) or {})))
    _rends = [r for r in _rends
              if not getattr(r, "_dash_shape_hover", None)]
    if not _rends:
        return

    def _cols_of(rend):
        try:
            return set(rend.data_source.data)
        except (AttributeError, TypeError):
            return set()

    _present = set()
    for _r in _rends:
        _present |= _cols_of(_r)

    # G16 (WP-28 S14): a hover() variable with value labels shows its
    # label text, through a derived column written on every renderer
    # source that carries the variable (never a date -- _dash_stata_date_text
    # is its own formatter, and a value-labelled date is not a case
    # measured).  Done before _fields_for reads _cols_of(), so a renderer
    # that just gained the column qualifies for the full tooltip.
    _text_cols = {}
    for _name in (hover_extra or []):
        if not _name or (date_vars or {}).get(_name):
            continue
        _vl = _dash_value_labels_for(_name, value_labels, value_label_names)
        # WP-31 G1: a variable holding .a-.z reads a text column too.
        _coded = (not _vl and any(_DASH_CODE_PREFIX + str(_name)
                                  in _cols_of(_r) for _r in _rends))
        if not _vl and not _coded:
            continue
        _col = None
        for _r in _rends:
            _src = getattr(_r, "data_source", None)
            if _src is None:
                continue
            _got = (_dash_add_hover_text(_src, _name, _vl) if _vl else
                    _dash_add_code_text(_src, _name, formats.get(_name, ""),
                                        storage_types.get(_name, ""),
                                        dp=_dash_cache_dp(fmt_cache)))
            _col = _col or _got
        if _col:
            _text_cols[_name] = _col

    def _fields_for(names, rends=()):
        """(tooltip rows, formatters, every name considered) for the
        variables *names*, then hover()'s, that some renderer carries.  A
        hover() variable a derived key shadows in *rends*' sources is read
        from its alias (WP-31 G3, ``GlyphMapper._user_field``)."""
        _wanted, _seen = [], set()
        _alias = {}
        _extra = set(hover_extra or [])
        for _r in rends:
            for _k in _cols_of(_r):
                if str(_k).startswith(_DASH_USER_ALIAS_PREFIX):
                    _base = str(_k)[len(_DASH_USER_ALIAS_PREFIX):]
                    if _base in _extra:
                        _alias[_base] = str(_k)
        for _c in list(names) + list(hover_extra or []):
            if not _c or _c in _seen or (
                    _c not in _present and _c not in _alias):
                continue
            # The column name is written into a tooltip FIELD as `@{name}',
            # which BokehJS parses as HTML (replace_placeholders_html, then
            # DOMParser).  A name that is not a plain identifier can carry
            # a `}' that closes the placeholder early -- `@{x}<img ...>' --
            # or a `{safe}' that turns escaping off, leaving markup in the
            # tooltip.  Stata cannot produce such a name; a hand-written
            # data file can, so it is refused by name rather than trusted
            # into a field.  _dash_is_stata_name (G5, WP-28) admits a
            # Unicode letter and nothing else that can break the field.
            if not _dash_is_stata_name(_c):
                _dash_warn_once(
                    ("hover", "unsafe-field", _c),
                    f"dash: variable {_dash_display(_c)!r} is not a plain "
                    f"name; leaving it out of the tooltip, because a "
                    f"tooltip field cannot carry it safely.",
                    stacklevel=4)
                _seen.add(_c)
                continue
            _wanted.append(_c)
            # The column a renderer must carry for the full tooltip: the
            # derived label column when hover() found one, else the
            # variable itself.
            _seen.add(_text_cols.get(_c, _alias.get(_c, _c)))
        _flds, _fmts = [], {}
        for _c in _wanted:
            _row, _fmt_pair = _dash_hover_row(
                _alias.get(_c, _c), _dash_var_label(var_labels, _c),
                formats.get(_c, ""),
                date_vars.get(_c, ""), storage_types.get(_c, ""),
                fmt_cache, text_col=_text_cols.get(_c))
            _flds.append(_row)
            if _fmt_pair:
                _fmts[_fmt_pair[0]] = _fmt_pair[1]
        return _flds, _fmts, _seen

    # Each layer's renderers with the variables that layer plots; the
    # renderers in no layer with the figure's (the first layer's).
    _groups = []
    _placed = set()
    for _lplot, _lrends in (layers or []):
        _mine = [r for r in (_lrends or []) if any(r is x for x in _rends)
                 and id(r) not in _placed]
        if _mine:
            _groups.append((_dash_hover_layer_vars(_lplot), _mine))
            _placed.update(id(r) for r in _mine)
    _left = [r for r in _rends if id(r) not in _placed]
    if _left:
        _groups.append(([xvar, y1var, y2var], _left))

    # One tool per distinct tooltip, in the order the layers draw: layers
    # plotting the same variables share it, as they always did.
    _tools = []
    _full, _rest = [], []
    for _names, _grends in _groups:
        _flds, _fmts, _seen = _fields_for(_names, _grends)
        _g_full = [r for r in _grends if _flds and _seen <= _cols_of(r)]
        _rest.extend(r for r in _grends if not any(r is x for x in _g_full))
        if not _g_full:
            continue
        _full.extend(_g_full)
        for _t in _tools:
            if _t[0] == _flds and _t[1] == _fmts:
                _t[2].extend(_g_full)
                break
        else:
            _tools.append((_flds, _fmts, list(_g_full)))
    for _flds, _fmts, _trends in _tools:
        fig.add_tools(HoverTool(tooltips=_flds, formatters=_fmts,
                                renderers=_trends))

    # No renderer carries these columns -- a histogram-only figure, a lone
    # fit line, a density curve -- so fall back to a tooltip built from the
    # generic columns those renderers DO carry ("x"/"y", or a bin's
    # "left"/"right"/"top").  Pointing the comprehensive tooltip at them
    # would print "???" on every row.
    #
    # Only when there is no comprehensive tool.  A figure that has one is
    # already answering for its data layers, and adding a second tool for
    # the fit line on top of it is a change to what the saved dashboard
    # draws, which is not this work package's business.
    #
    # dash.sthlp promises tooltips on every figure.  This fallback used to
    # read columns named exactly "x" and "y" (or a bin's) from the FIRST
    # renderer only, so seventeen plot types drawn alone had none, in
    # either mode (measured 23sep2026 at 4ede074): the fits and smooths
    # whose sources name their columns x_fit/y_fit, x_lw/y_lw, x_fp/y_fp,
    # x_lp/y_lp, x_sp/y_sp, x_mb/y_mb or x_fn/y_fn (fpfit fpfitci function
    # lfitci lowess lpoly lpolyci mband mspline qfitci), the paired-
    # coordinate types, whose segments are drawn from four columns (pcarrow
    # pcarrowi pcbarrow pccapsym pci pcspike), and rcapsym, a range drawn
    # from x, y1 and y2.  The tooltip is now built from the columns a glyph
    # actually draws, by shape: a histogram's bins, then a point or a line
    # (the glyph's x and y), then a range (x, y1, y2), then a segment (its
    # two ends, in twoway's y1 x1 y2 x2 order), then a band -- each shape
    # looked for over every renderer, so a fit's line answers ahead of the
    # band drawn under it (test_help_claims_1.py).
    if not _full and _rest:

        # WP-30 P1.9b: the renderers of the layers WP-30 P1.9a turned (a
        # horizontal layer's glyph of a mapped class; an unmapped class is
        # left upright there, and so here).  A renderer in no layer is
        # upright.
        from bokeh.models import GlyphRenderer as _GR
        _turned = {id(r) for _lp, _lr in (layers or [])
                   if _dash_is_horizontal(_lp) for r in (_lr or [])
                   if isinstance(r, _GR)
                   and type(r.glyph).__name__ in _DASH_TRANSPOSE}

        def _role_prop(rd, prop):
            """The property of *rd*'s glyph that draws the upright role
            *prop*: the role itself, or its mirror when WP-30 P1.9a turned
            the layer (a constant map; no name is read from data)."""
            if id(rd) not in _turned:
                return prop
            return {"x": "y", "y": "x", "x0": "y0", "y0": "x0",
                    "x1": "y1", "y1": "x1", "x2": "y2", "y2": "x2",
                    "left": "bottom", "bottom": "left", "right": "top",
                    "top": "right", "width": "height",
                    "height": "width"}.get(prop, prop)

        def _drawn_field(glyph, prop, data):
            """The column *glyph* draws *prop* from, when it names one that
            the source carries and a tooltip field can hold safely."""
            v = getattr(glyph, prop, None)
            v = v.get("field") if isinstance(v, dict) else getattr(v, "field", v)
            if (isinstance(v, str) and v in data
                    and _dash_is_stata_name(v)):
                return v
            return None

        # WP-30 P1.23b: the formatters of the shape being tried; cleared
        # before each attempt, so a shape that misses leaves none.
        _fb_fmts = {}

        def _layer_of(rd):
            """The plot spec of the layer whose renderers hold *rd*."""
            for _spec, _rends in (layers or []):
                if any(x is rd for x in (_rends or [])):
                    return _spec or {}
            return {}

        def _cell(label, col, data, var="", axis="x"):
            """A row writing *col*, in *var*'s display format when it has
            one (a date as a date; WP-30 P1.23b), else in the column's
            own precision."""
            _h = _dash_fallback_format(var, _dash_axis_date_kind(fig, axis),
                                       formats, date_vars, fmt_cache)
            if _h is not None:
                _fb_fmts[f"@{{{col}}}"] = _h
                return (label, f"@{{{col}}}{{custom}}")
            _p = _tooltip_precision(data.get(col, []))
            return (label, f"@{{{col}}}{{{_p}}}")

        def _var_of(col, fallback):
            """*col* when it is a variable with a format, else *fallback*."""
            return col if (col in formats or col in date_vars) else fallback

        def _named(col, fallback):
            """A column that is one of the dataset's variables is labelled
            as the variable; a computed one takes *fallback*.  A computed
            source's generic x/y/y1/y2 column is named after a dataset
            variable of that name only when the layer plots it: kdensity z
            or lfit y2 y1 used to name their rows after unrelated x and y
            (WP-29 P0.3)."""
            if col in var_labels and (col not in ("x", "y", "y1", "y2")
                                      or col in (xvar, y1var, y2var)):
                return _dash_var_label(var_labels, col)
            return fallback

        _x_label = _dash_var_label(var_labels, xvar, "x")
        _y_label = _dash_var_label(var_labels, y1var, "y")

        def _bins(rd, data):
            if not ("top" in data and "left" in data):
                return None
            # The bin edges ARE the variable's own values, so the row is
            # named after it.  It used to read "value" whenever the plot
            # carried its variable under the `var' key, which is the key
            # dash.ado writes for every histogram.
            _bin_var = _layer_of(rd).get("var") or y1var or univar
            _bin_label = _dash_var_label(var_labels, _bin_var, "value")
            # WP-30 P1.23b: the edges in the variable's display format,
            # the height named as the y axis is titled.
            _lft = _cell(_bin_label, "left", data, _bin_var, "x")[1]
            _rgt = _cell(_bin_label, "right", data, _bin_var, "x")[1]
            # Quad hit-testing wants the cursor exactly on the bar; vline
            # fires anywhere within the bin's x-range.  A turned
            # histogram's bins run along y; hline fires anywhere within a
            # bin's y-range (WP-30 P1.9b).
            return ([(_bin_label, f"{_lft} to {_rgt}"),
                     (_dash_hist_measure(rd), "@{top}")],
                    "hline" if id(rd) in _turned else "vline")

        def _point_or_line(rd, data):
            fx = _drawn_field(rd.glyph, _role_prop(rd, "x"), data)
            fy = _drawn_field(rd.glyph, _role_prop(rd, "y"), data)
            if not (fx and fy):
                if "x" in data and "y" in data:
                    fx, fy = "x", "y"
                else:
                    return None
            _ly = _layer_of(rd)
            if (_ly.get("type") == "kdensity"
                    or (not _ly and univar and not xvar)):
                # WP-30 P1.23b: a density's x is its variable, its y the
                # density.
                _dv = _ly.get("var") or univar
                return ([_cell(_dash_var_label(var_labels, _dv, "x"), fx,
                               data, _dv, "x"),
                         _cell("Density", fy, data)], "mouse")
            _xv = _var_of(fx, _ly.get("xvar") or xvar)
            _yv = _var_of(fy, _ly.get("yvar") or y1var)
            return ([_cell(_named(fx, _x_label), fx, data, _xv, "x"),
                     _cell(_named(fy, _y_label), fy, data, _yv, "y")],
                    "mouse")

        def _range(rd, data):
            if not all(c in data for c in ("x", "y1", "y2")):
                return None
            return ([_cell(_x_label, "x", data, xvar, "x"),
                     _cell(_dash_var_label(var_labels, y1var, "y1"), "y1",
                           data, y1var, "y"),
                     _cell(_dash_var_label(var_labels, y2var, "y2"), "y2",
                           data, y2var, "y")],
                    "mouse")

        def _segment(rd, data):
            ends = [(_drawn_field(rd.glyph, _role_prop(rd, p), data), role)
                    for p, role in
                    (("y0", "y1"), ("x0", "x1"), ("y1", "y2"), ("x1", "x2"))]
            if not all(col for col, _role in ends):
                return None
            return ([_cell(_named(col, role), col, data,
                           _var_of(col, ""), ax)
                     for (col, role), ax in zip(ends, ("y", "x", "y", "x"))],
                    "mouse")

        def _band(rd, data):
            fx = _drawn_field(rd.glyph, _role_prop(rd, "x"), data)
            f1 = _drawn_field(rd.glyph, _role_prop(rd, "y1"), data)
            f2 = _drawn_field(rd.glyph, _role_prop(rd, "y2"), data)
            if not (fx and f1 and f2):
                return None
            _ly = _layer_of(rd)
            _yv = _ly.get("yvar") or y1var
            return ([_cell(_named(fx, _x_label), fx, data,
                           _ly.get("xvar") or xvar, "x"),
                     _cell(_named(f1, "y1"), f1, data, _yv, "y"),
                     _cell(_named(f2, "y2"), f2, data, _yv, "y")], "mouse")

        for _shape in (_bins, _point_or_line, _range, _segment, _band):
            _hit = None
            for _rd in _rest:
                _data = getattr(_rd.data_source, "data", {}) or {}
                _fb_fmts.clear()
                _found = _shape(_rd, _data)
                if _found:
                    _hit = (_rd, _found)
                    break
            if _hit:
                _rd, (_fb_fields, _fb_mode) = _hit
                fig.add_tools(HoverTool(tooltips=_fb_fields,
                                        formatters=dict(_fb_fmts),
                                        renderers=[_rd], mode=_fb_mode))
                break
#: The prefix of the join-order columns dash.ado writes for sort(varlist):
#: one rank per distinct varlist, made by Stata's own sort (WP-29 P0.1).
_DASH_SORT_PREFIX = _DASH_RP + "s"


#: WP-32: the marker types twoway draws in sort order under sort and
#: sort(varlist) -- the same marks, the later on top (noted_option_truth.json
#: twoway_draws "order"; measured 19oct2026: scatter's circles in x order
#: under sort, price's under sort(price); a pc layer in x2's order).
_DASH_ORDER_TYPES = frozenset({
    # BEGIN table _DASH_ORDER_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "scatter", "bar", "spike", "dropline", "dot", "rbar", "rspike", "rcap",
    "rcapsym", "rscatter", "rpcap", "rpspike", "pcspike", "pccapsym", "pcarrow",
    "pcbarrow", "pcscatter",
    # END table _DASH_ORDER_TYPES
})


def _dash_sorted_copy(source, view, key):
    """A copy of *source*'s rows that *view* selects, in the order of
    *key* (one value per row of *source*), missing keys last, ties in the
    data's order; returned with no view (WP-32, ``_DASH_ORDER_TYPES``).
    Bokeh draws a layer's rows in its source's order, and a view keeps no
    order of its own, so a sorted layer draws from this copy: it carries
    every row's identity, and the saved page's filter keeps the rows a
    move keeps in the copy's order (``_collect_derived_sources``); the
    served redraw sorts its rows again.  *source* and *view* come back
    unchanged when the key cannot be read."""
    try:
        data = source.data
        n = len(next(iter(data.values()), []))
        k = np.asarray(_dash_float_values(key, coerce=True), dtype=float)
        if k.shape[0] != n:
            return source, view
        mask = GlyphMapper._view_mask(view, n)
        idx = np.arange(n) if mask is None else np.flatnonzero(mask)
        kk = k[idx]
        o = idx[np.argsort(np.where(np.isnan(kk), np.inf, kk), kind="stable")]
        out = {}
        for col, vals in data.items():
            if isinstance(vals, np.ndarray):
                out[col] = vals[o]
            else:
                lv = list(vals)
                out[col] = [lv[i] for i in o]
        return ColumnDataSource(out), None
    except Exception:  # noqa: BLE001 -- the data's order, as before
        return source, view


_DASH_JOIN_TYPES = frozenset({
    # BEGIN table _DASH_JOIN_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "line", "connected", "area", "rline", "rarea", "rconnected",
    # END table _DASH_JOIN_TYPES
})


def _dash_row_id(spec):
    """The row-identity column of a render of *spec* (WP-35 DT-19):
    ``<prefix>_row__``, ``__dash_row__`` under the default prefix."""
    return _dash_prefix_of(spec) + "_row__"


#: WP-33 33-07: the metadata maps a graph's frame view rewrites.
_DASH_FRAME_META_KEYS = ("variable_labels", "value_labels",
                         "value_label_names", "formats", "numeric_formats",
                         "date_vars", "storage_types")


def _dash_frame_view(df, meta, cols):
    """One graph's view of the data (WP-33 33-07, DECISIONS A-23).

    *cols* is ``{var: split column}``; *meta* holds the maps of
    ``_DASH_FRAME_META_KEYS`` (dicts keyed by column) and ``string_vars``
    (a set).  With *cols* empty, ``(df, meta)`` themselves.  Else a frame in
    which each var holds its split column's values, and copies of the maps
    in which each var takes its column's entries (none when the column has
    none) and is a string exactly when its column is.  The inputs are not
    changed; the split columns stay in the frame.
    """
    if not cols:
        return df, meta
    view_df = df.assign(**{v: df[c] for v, c in cols.items()})
    view = {}
    for k in _DASH_FRAME_META_KEYS:
        d = dict(meta.get(k) or {})
        for v, c in cols.items():
            if c in d:
                d[v] = d[c]
            else:
                d.pop(v, None)
        view[k] = d
    sv = set(meta.get("string_vars") or ())
    for v, c in cols.items():
        if c in sv:
            sv.add(v)
        else:
            sv.discard(v)
    view["string_vars"] = sv
    return view_df, view


def _dash_col_display(name, names=None):
    """The name a note gives column *name*: its entry in *names* (a
    time-series column's expression, ``D.close``; WP-30 P1.7), else the
    name itself."""
    if isinstance(names, dict) and name in names:
        return names[name]
    return name


# ---------------------------------------------------------------------------
# The join-order columns (WP-29 P0.1)
#
# twoway joins line, connected, area, rline, rarea and rconnected in the
# order sort(varlist) gives -- Stata's own sort, strings byte by byte and
# missing values . < .a < .b, which the data writer cannot carry (it writes
# every missing value as null).  dash.ado therefore makes the order in
# Stata: one rank column __dashs<k> per distinct varlist (_dash_sort_gen,
# `sort varlist obs'), named in build_options.sort_cols as
# {"<varlist>": "__dashs<k>"}, each plot naming its varlist in "sortvars".
# Both renderers take the columns out of the frame the moment the data are
# loaded, before the qualifier columns, so no source, tooltip, filter, CSV
# download or page holds one; the sort variables themselves are never
# exported.  Every value is validated, and a layer reads its key by row.
# ---------------------------------------------------------------------------

def _dash_sort_cols_named(spec):
    """build_options.sort_cols of *spec*, validated: ``{varlist: column}``.

    Each column is a name dash.ado writes (``__dashs<k>``), named once; each
    varlist is one to 120,000 Stata names, one blank apart; and every plot
    that names a varlist in "sortvars" names one of the map.

    Raises:
        ValueError: anything dash.ado would not have written.
    """
    bo = (spec or {}).get("build_options") if isinstance(spec, dict) else {}
    cols = (bo or {}).get("sort_cols", {}) if isinstance(bo, dict) else {}
    if cols in (None, ""):
        cols = {}
    if not isinstance(cols, dict):
        raise ValueError(
            "dash: the spec's sort_cols is not a map of sort() lists to the "
            "%s<k> columns dash writes." % _DASH_SORT_PREFIX)
    # WP-35 DT-19: <prefix>s<k> under the spec's prefix.
    _sre = _dash_col_name_re(spec, "s", 4)
    out = {}
    for key, col in cols.items():
        if (not isinstance(col, str) or not _sre.match(col)
                or col in out.values()):
            raise ValueError(
                "dash: the spec names %r as a join-order column; dash writes "
                "only %s<k>, one per sort() list." % (
                    str(col)[:40], _dash_prefix_of(spec) + "s"))
        toks = key.split(" ") if isinstance(key, str) else []
        if (not toks or len(toks) > 120000
                or not all(_dash_is_stata_name(t) for t in toks)):
            raise ValueError(
                "dash: the spec names %r as the sort() list of a %s<k> "
                "column; dash writes Stata names, one blank apart."
                % (str(key)[:40], _DASH_SORT_PREFIX))
        out[key] = col
    for g in ((spec or {}).get("graphs") or []):
        if not isinstance(g, dict):
            continue
        for p in (g.get("plots") or []):
            if not isinstance(p, dict):
                continue
            sv = p.get("sortvars", "")
            if sv in (None, ""):
                continue
            if not isinstance(sv, str) or sv not in out:
                raise ValueError(
                    "dash: a plot names the sort() list %r, which has no %s<k> "
                    "column in the spec." % (str(sv)[:40], _DASH_SORT_PREFIX))
    return out


def _dash_take_sort_columns(df, spec):
    """Take dash.ado's join-order columns out of *df*.

    Returns ``(frame, keys)``: *df* without the columns the spec names, and
    ``{column: float Series indexed like df}``.  Each column must be in the
    data and hold distinct whole numbers from 1 to 2**53 -- Stata's rank of
    each row; not necessarily 1..N, so a subset of the rows keeps its keys.
    Run before ``_dash_take_qual_columns``, which refuses any reserved
    column the spec does not name as a qualifier.

    Raises:
        ValueError: a name, a missing column or a value dash would not
            write.
    """
    names = _dash_sort_cols_named(spec)
    cols = [str(c) for c in df.columns]
    keys = {}
    for col in names.values():
        if col not in cols:
            raise ValueError(
                "dash: the spec names the join-order column %s, which is not "
                "in the data." % col)
        vals = pd.to_numeric(df[col], errors="coerce").to_numpy(
            dtype=float, na_value=np.nan)
        if (not bool(np.isfinite(vals).all())
                or bool((vals != np.floor(vals)).any())
                or bool((vals < 1).any()) or bool((vals > 2.0 ** 53).any())
                or len(np.unique(vals)) != len(vals)):
            raise ValueError(
                "dash: the join-order column %s holds a value that is not a "
                "distinct whole number from 1 to 2^53." % col)
        keys[col] = pd.Series(vals, index=df.index)
    if keys:
        df = df.drop(columns=list(keys))
    return df, keys


def _dash_sort_col_of(plot, spec):
    """The join-order column of *plot*'s "sortvars", or "" for none.

    Raises:
        ValueError: the plot names a list the spec maps to no column.
    """
    sv = plot.get("sortvars", "") if isinstance(plot, dict) else ""
    if sv in (None, ""):
        return ""
    names = _dash_sort_cols_named(spec)
    if not isinstance(sv, str) or sv not in names:
        raise ValueError(
            "dash: a plot names the sort() list %r, which has no %s<k> "
            "column in the spec." % (str(sv)[:40], _DASH_SORT_PREFIX))
    return names[sv]


def _dash_fn_panel_spec(g, idx):
    """The graph *g* as by() panel *idx* (from 0) draws its function layers.

    Under by(), dash.ado writes a function layer's points once per panel,
    as twoway evaluates it once per panel in panel order (WP-31 C12;
    ``function y = runiform(), by(foreign)`` draws different points in
    each): ``{"panels": {"<idx>": points}}``.  This is a copy of *g* whose
    function plots carry panel *idx*'s points (None when the panel has
    none, which draws the layer empty); *g* itself when no plot carries a
    ``panels`` map.  Both render modes call it; the served app copies it
    by source.

    WP-41 BY-27: a plot drawn here from its range() (kdensity) whose
    option ``range_panels`` holds each panel's "lo hi" of a
    range(varname) (dash.ado ``_dash_fold_range``, "|"-separated in panel
    order, Total last) gets panel *idx*'s pair as its ``range``: ". ."
    gives ``""``, which map_kdensity draws as the empty curve; an index
    past the pairs keeps the build's range.  *g* is never edited.
    """
    if not isinstance(g, dict):
        return g
    plots = g.get("plots") or []

    def _has(p):
        return (isinstance(p, dict) and isinstance(p.get("points"), dict)
                and "panels" in p["points"])

    def _rp(p):
        if not isinstance(p, dict) or _has(p):
            return None
        o = p.get("options")
        v = o.get("range_panels") if isinstance(o, dict) else None
        return v if isinstance(v, str) and v.strip() else None
    if not any(_has(p) or _rp(p) is not None for p in plots):
        return g
    out = dict(g)
    new = []
    for p in plots:
        if _has(p):
            p = dict(p)
            pan = p["points"].get("panels")
            p["points"] = (pan.get(str(int(idx)))
                           if isinstance(pan, dict) else None)
        elif _rp(p) is not None:
            pairs = _rp(p).split("|")
            try:
                k = int(idx)
            except (TypeError, ValueError):
                k = -1
            if 0 <= k < len(pairs):
                words = pairs[k].split()
                rng = None
                if words == [".", "."]:
                    rng = ""
                elif len(words) == 2:
                    try:
                        if all(math.isfinite(float(w)) for w in words):
                            rng = " ".join(words)
                    except ValueError:
                        rng = None
                if rng is not None:
                    p = dict(p)
                    p["options"] = dict(p["options"], range=rng)
        new.append(p)
    out["plots"] = new
    return out


def _dash_embed_values(series, need):
    """*series* with every row *need* does not flag blanked as Stata's
    missing value (WP-29 P0.11): ``NaT`` for a date, ``NaN`` for a number
    or a bool, ``""`` for a string.  *need* is reindexed to the series
    (False where absent; None blanks every row); the series itself comes
    back when every row is needed."""
    if need is None:
        keep = np.zeros(len(series), dtype=bool)
    else:
        keep = need.reindex(series.index, fill_value=False).to_numpy(
            dtype=bool)
    if bool(keep.all()):
        return series
    kind = series.dtype.kind
    if kind == "M":
        blank = pd.NaT
    elif kind in "biufc":
        blank = np.nan
    else:
        blank = ""
    return series.where(keep, blank)


def _dash_embed_frame(frame, plan, columns, rows=None):
    """The rows of *frame* that ``plan["rows"]`` (or *rows*) keeps, the
    *columns* *frame* holds (order kept, duplicates dropped), each blanked
    where the plan does not need it (WP-29 P0.11).  *frame*'s index is
    kept."""
    keep = plan["rows"] if rows is None else rows
    sub = frame[keep.reindex(frame.index, fill_value=False).to_numpy(
        dtype=bool)]
    cols = []
    for c in columns:
        if c in frame.columns and c not in cols:
            cols.append(c)
    data = {c: _dash_embed_values(sub[c], plan["need"].get(str(c)))
            for c in cols}
    return pd.DataFrame(data, index=sub.index, columns=cols)


def _dash_layer_drew_anything(renderers):
    """Did this plot layer put any data on the figure?

    A layer may add a renderer whose source is empty -- that is how a
    rejected ``function`` expression and an unsupported plot type both appear
    -- so the renderer count alone is not the question.

    Module-level because BOTH renderers ask it.  The saved dashboard has
    warned since WP-02 that a layer drew nothing; the served one said
    nothing at all, which is why every one of D2's divergences was silent.

    Args:
        renderers: The renderers this layer added, in order.

    Returns:
        True if any of them carries at least one value.
    """
    if not renderers:
        return False
    for _r in renderers:
        # An area's key swatch (WP-34 PIC-1) is one NaN row drawn for the
        # legend, no data.
        if getattr(_r, "_dash_key_glyph", False):
            continue
        _src = getattr(_r, "data_source", None)
        if _src is None:
            return True          # an annotation, not a data glyph
        try:
            if any(len(_v) for _v in _src.data.values()):
                return True
        except (AttributeError, TypeError):
            return True          # not inspectable: assume it drew
    return False


def _dash_report_empty_layer(gname, index, ptype, rows=None, why=""):
    """Warn that layer *index* of graph *gname* drew nothing from *rows* rows.

    One text, so the two modes cannot word it differently and a test cannot
    pass against one of them.  A graph with no name -- the one-line form's
    -- is named by the layer's place alone: the saved page called it '?'
    and the served app '' (measured 24sep2026).  *rows* None is a layer
    that does not draw from the observations, a function, and the count is
    left out.  *why*, when given, follows "drew nothing" after a colon: a
    function layer drawn empty for want of Stata's points says what it
    needs (WP-30 P1.22).
    """
    where = f"graph {gname!r} plot {index}" if gname else f"plot {index}"
    tail = f" from {rows:,} observations" if rows is not None else ""
    reason = f": {why}" if why else ""
    warnings.warn(
        f"dash: {where} ({ptype}) drew nothing{tail}{reason}.",
        UserWarning, stacklevel=2,
    )


#: The plot types that draw their observations as they are, one mark or
#: segment per row: a row missing any of the layer's variables draws
#: nothing in twoway (_dash_layer_all_missing).
_DASH_PLAIN_TYPES = frozenset((
    # BEGIN table _DASH_PLAIN_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "scatter", "line", "connected", "area", "bar", "spike", "dropline", "dot",
    "tsline", "tsrline", "rarea", "rbar", "rspike", "rcap", "rline",
    "rconnected", "rcapsym", "rscatter", "rpcap", "rpspike", "pcspike",
    "pccapsym", "pcarrow", "pcbarrow", "pcscatter",
    # END table _DASH_PLAIN_TYPES
))
_DASH_LAYER_VAR_KEYS = ("yvar", "xvar", "var", "yvar1", "yvar2", "y1var",
                        "x1var", "y2var", "x2var")


def _dash_layer_all_missing(plot, data):
    """True when no row of *data* holds every variable of a plain layer.

    twoway draws such a layer -- `twoway line m weight', `rarea m yl
    weight', `pcspike m weight yl turn' on an all-missing m, or a missing x
    -- as nothing, rc 0, and says nothing (measured 19oct2026, WP-32), so
    ``_dash_note_empty_layer`` gives it no "drew nothing".  A computed
    type, or a layer whose variables *data* does not hold, is never decided
    here (False).

    Args:
        plot: The layer's spec (its type and variable keys).
        data: A mapping of column name to values (a source's data or a
              DataFrame).
    """
    try:
        if str(plot.get("type", "") or "").lower() not in _DASH_PLAIN_TYPES:
            return False
        names = [str(plot.get(k) or "") for k in _DASH_LAYER_VAR_KEYS]
        names = [n for n in dict.fromkeys(names) if n]
        if not names or any(n not in data for n in names):
            return False
        cols = [pd.to_numeric(pd.Series(list(data[n])), errors="coerce")
                for n in names]
        ok = cols[0].notna()
        for c in cols[1:]:
            ok &= c.notna()
        return not bool(ok.any())
    except Exception:            # noqa: BLE001 -- a report, never a crash
        return False


def _dash_note_empty_layer(gname, index, ptype, rows, renderers,
                           layer_rows=None, all_missing=False):
    """Report layer *index* if it drew nothing -- the one rule both modes
    apply, after each layer is drawn.

    * scatteri, pci and pcarrowi draw from their own values, not from the
      observations: one drawn empty has every point missing, which twoway
      draws as nothing, in silence (measured 24sep2026).  Never reported --
      they were, "drew nothing from 1 observations", counting the
      placeholder row the one-line form exported.
    * function draws from its own grid too, and a value missing everywhere
      is drawn as missing (``map_function``): drawn empty, its expression
      was refused or could not be evaluated, which is reported whatever
      the data, with no count of observations it never read; drawn empty
      for want of Stata's points, it says why
      (``GlyphMapper._mark_needs_points``, WP-30 P1.22).
    * Any other layer is reported when the graph's own data has rows: an
      ``if`` qualifier that selects none is the user's doing, not a broken
      layer.

    Args:
        gname:     The graph's name, "" for none.
        index:     The layer's place in the graph, from 1.
        ptype:     The layer's plot type.
        rows:      The rows the graph's data has.
        renderers: The renderers the layer added.
        layer_rows: The rows of the figure the layer's own ``if``/``in``
                   keeps, or None when it has none; 0 is drawn in silence,
                   as twoway draws it (M6, WP-30 P1.26b).
        all_missing: True when no row holds every variable of a plain
                   layer (``_dash_layer_all_missing``): drawn in silence,
                   as twoway draws it (WP-32).
    """
    pt = str(ptype or "").lower()
    if pt in _DASH_LITERAL_TYPES and pt != "function":
        return
    if _dash_layer_drew_anything(renderers):
        return
    # A fit twoway draws empty with a note -- lfit, qfit, lfitci, qfitci
    # on no observations, qfit, qfitci, fpfit, fpfitci on one (measured
    # 24sep2026) -- is marked by its mapper (GlyphMapper._mark_unfit), and
    # given twoway's note, word for word, in place of "drew nothing",
    # whatever the rows: on no observations at all twoway still notes it.
    unfit = next((getattr(_r, "_dash_unfit", "") for _r in renderers or ()
                  if getattr(_r, "_dash_unfit", "")), "")
    if unfit in ("regress", "fracpoly"):
        where = f"graph {gname!r} plot {index}" if gname else f"plot {index}"
        warnings.warn(
            f"dash: {where} ({ptype}): (note:  {unfit} could not fit model)",
            UserWarning, stacklevel=2,
        )
        # lfit and lfitci on one observation in a by() panel: twoway
        # prints "insufficient observations" after the note, and draws on
        # (GlyphMapper._mark_insufficient).
        if any(getattr(_r, "_dash_insufficient", False) is True
               for _r in renderers or ()):
            warnings.warn(f"dash: {where} ({ptype}): insufficient "
                          f"observations", UserWarning, stacklevel=2)
        return
    # A layer twoway draws empty in silence -- a smoother on too few
    # observations, a by() panel another plot draws in -- is not reported
    # (GlyphMapper._mark_silent, measured 24sep2026).
    if any(getattr(_r, "_dash_silent", False) is True
           for _r in renderers or ()):
        return
    if pt == "function":
        why = ""
        for _r in renderers or ():
            _w = getattr(_r, "_dash_needs_points", "")
            if isinstance(_w, str) and 0 < len(_w) <= 1000:
                why = _w
                break
        _dash_report_empty_layer(gname, index, ptype, why=why)
    elif rows and layer_rows != 0 and not all_missing:
        _dash_report_empty_layer(gname, index, ptype, rows)


def _dash_note_hover_unreached(gname, plots, hover_extra):
    """Name each layer of a graph that ``hover()`` cannot reach.

    ``hover(varlist)`` shows the variables' values for the observation
    under the cursor, and every layer that draws one mark (or one pair of
    marks) per observation carries them (``GlyphMapper._carry_cols``).  A
    computed layer's points are not observations -- a fitted or smoothed
    curve, a density, a histogram's bins, a function's grid -- and an
    immediate layer's are typed in the command, so no variable has a value
    at one.  Such a layer used to leave hover() out without a word (BUGS.md
    "hover() is dropped by the mappers ...", measured 24sep2026 on 30 of
    the 40 types); this says so, once per layer per render, in both modes.

    The type tables are literals rather than module constants because the
    served app copies this function by source.  Only a type named in them
    is echoed, and the graph's name goes through ``repr()``, so a note is
    one line whatever the spec holds; none of hover()'s names is echoed.

    Args:
        gname:       The graph's name, "" for none.
        plots:       The graph's plot dicts, in order.
        hover_extra: The names hover() gives, as a list.
    """
    if not hover_extra:
        return
    computed = frozenset({
            # BEGIN table types.hover_computed (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
            "fpfit", "fpfitci", "function", "histogram", "kdensity", "lfit", "lfitci",
            "lowess", "lpoly", "lpolyci", "mband", "mspline", "qfit", "qfitci",
            "contour", "contourline",
            # END table types.hover_computed
            })
    literal = frozenset({"scatteri", "pci", "pcarrowi"})  # types: immediate
    for i, plot in enumerate(plots or []):
        pt = str((plot or {}).get("type", "") if isinstance(plot, dict)
                 else "").lower()
        if pt in literal:
            why = "typed in the command"
        elif pt in computed:
            why = "computed from the observations"
        else:
            continue
        where = (f"plot {i + 1} ({pt}) of graph {str(gname)!r}" if gname
                 else f"plot {i + 1} ({pt})")
        _dash_warn_once(
            ("hover-unreached", str(gname), i, pt),
            f"dash: hover() does not reach {where}: its points are {why}, "
            f"not observations, so its tooltip shows only what it draws.",
            stacklevel=3)


def _dash_note_hover_missing(gname, hover_extra, columns):
    """Name the hover() variables a graph names that the data does not
    hold, once per graph per render, in both modes (WP-29 P0.10).

    dash.ado exports every variable hover() names and refuses one that is
    not in memory, so from Stata this cannot fire; a spec handed to a
    renderer another way could name one, and both renderers used to drop
    it from the tooltip in silence.  At most three names are shown, each
    through ``_dash_display`` (printable, at most 80 characters), and the
    rest counted, so the note is one bounded line whatever the spec holds.

    The served app copies this function by source.

    Args:
        gname:       The graph's name, "" for none.
        hover_extra: The names hover() gives, as a list.
        columns:     The data's column names.
    """
    if not hover_extra:
        return
    have = set(columns or ())
    missing, seen = [], set()
    for n in hover_extra:
        if n in have or n in seen:
            continue
        seen.add(n)
        missing.append(n)
    if not missing:
        return
    where = (f"hover() of graph {_dash_display(gname)!r}" if gname
             else "hover()")
    shown = ", ".join(repr(_dash_display(n)) for n in missing[:3])
    if len(missing) > 3:
        shown += f" and {len(missing) - 3:,} more"
    _dash_warn_once(
        ("hover-missing", str(gname)),
        f"dash: {where} names variable(s) not in the data -- {shown}; "
        f"the tooltip leaves them out.",
        stacklevel=3)


def _dash_note_no_second_y(plot_type):
    """Say that a range layer names no second y variable, in both modes.

    twoway refuses a range plot that names too few variables; dash.ado
    always writes ``yvar2``, so only a hand-written spec reaches this, and
    at render time the layer can only be left undrawn.  The saved page said
    "no glyph mapper for plot type", and the served app nothing (BUGS.md,
    "A range layer with no second y variable is reported as a plot type
    with no glyph mapper").  The type is shown by ``repr()``, so a spec's
    text is quoted, never interpreted.
    """
    warnings.warn(
        "dash: a %r layer takes two y variables and an x variable, and this "
        "one names no second y variable; nothing was drawn for that layer."
        % (str(plot_type or ""),),
        UserWarning, stacklevel=3,
    )


def _dash_add_glyph(mapper, fig, source, plot_type, yvar, xvar, options,
                    y2var="", view=None, color_idx=0, order=None,
                    marker_view=None, y3var="", zvar=""):
    """Dispatch one plot layer to the GlyphMapper method that draws it.

    *order* is the layer's join key (``_dash_join_key``), one value per row
    of *source*; it reaches the mapper of a joining type only
    (``_DASH_JOIN_TYPES``).  tsline and tsrline join in time order and take
    none.  *marker_view* reaches connected alone: its markers' view
    (map_connected; WP-30 P1.8a).  *y3var* reaches the range-point types
    alone (``_DASH_RANGEPT_TYPES``): their marker variable (WP-31 B1).
    *zvar* reaches the contour types alone (``_DASH_CONTOUR_TYPES``): the
    variable cut into levels (WP-31 B4b).
    """
    _before = frozenset(id(r) for r in (getattr(fig, "renderers", None) or ()))
    try:
        dispatch, range_dispatch = _dash_glyph_dispatch(mapper)
        pt = (plot_type or "").lower()

        # Guard: skip the glyph if a required variable is missing from the CDS.
        if pt not in _DASH_PC_TYPES and pt != "pci":
            _vars_needed = [v for v in [yvar, xvar, y2var] if v]
            if pt in _DASH_RANGEPT_TYPES:
                # The marker variable too: a layer without it draws
                # nothing, with the note, as the other guards do.
                _vars_needed.append(y3var)
            if pt in _DASH_CONTOUR_TYPES:
                if not zvar:
                    # A hand-written spec without its z: nothing to cut
                    # (dash.ado always writes one, WP-31 B4b).
                    _dash_warn_once(
                        ("contour-noz", pt),
                        "dash: %s needs three variables, z y x; nothing "
                        "was drawn for that layer." % pt)
                    return None
                _vars_needed.append(zvar)
            if _vars_needed and not mapper._check_vars(source, *_vars_needed):
                return None

        # WP-32: a marker layer under sort or sort(varlist) draws from a
        # copy of its rows in that order (_dash_sorted_copy): sort(varlist)'s
        # rank (*order*), else x.
        if pt in _DASH_ORDER_TYPES and (
                order is not None
                or str((options or {}).get("sort", "") or "").strip()):
            _key = order if order is not None else source.data.get(xvar)
            if _key is not None:
                source, view = _dash_sorted_copy(source, view, _key)
        # Range plots take (fig, source, y1var, y2var, xvar, options).
        _jkw = ({"order": order}
                if pt in _DASH_JOIN_TYPES and order is not None else {})
        if pt == "connected" and marker_view is not None:
            _jkw["marker_view"] = marker_view
        if pt in _DASH_RANGEPT_TYPES:
            _jkw["y3var"] = y3var
        if pt in _DASH_CONTOUR_TYPES:
            _jkw["zvar"] = zvar
        rfn = range_dispatch.get(pt)
        if rfn is not None and not y2var:
            # A range type with no second y variable fell through to "no glyph
            # mapper for plot type", which is false: the mapper exists and the
            # variable is what is missing (BUGS.md, S3).
            _dash_note_no_second_y(plot_type)
            return None
        if rfn is not None:
            return rfn(fig, source, yvar, y2var, xvar, options,
                       view=view, color_idx=color_idx, **_jkw)

        fn = dispatch.get(pt)
        if fn is None:
            # The graph families' own table (dash_render_graph.py), read
            # only when twoway's hold no such type (WP-52 GW-1).
            fn = _dash_family_dispatch(mapper).get(pt)
        if fn is None:
            # The command forms' table (dash_render_cmd.py), read last
            # (WP-54 TR-54.5).
            fn = _dash_cmd_dispatch(mapper).get(pt)
        if fn is None:
            # The table of the types Stata does not have
            # (dash_render_extra.py), read after those (WP-59 TR-59.4).
            fn = _dash_extra_dispatch(mapper).get(pt)
        if fn is None:
            # Loud, because silence here is how 38 plot types came to be missing
            # from one render mode without anything noticing.
            warnings.warn(
                "dash: no glyph mapper for plot type %r; nothing was drawn for "
                "that layer." % (plot_type,),
                UserWarning,
                stacklevel=2,
            )
            return None

        # histogram and kdensity are univariate -- no xvar positional argument.
        if pt in _DASH_UNIVARIATE_TYPES:
            out = fn(fig, source, yvar, options, view=view,
                     color_idx=color_idx)
        else:
            out = fn(fig, source, yvar, xvar, options, view=view,
                     color_idx=color_idx, **_jkw)
        # WP-32: what the layer evaluates is on its scale, drawn or not.
        _dash_tag_eval_extent(mapper, fig, _before, pt, source, view,
                              options, yvar, xvar)
        _dash_bound_extent(fig, source, view, xvar, options)
        return out
    finally:
        # Bokeh made the layer's nonselection and muted copies when
        # each renderer was created, before the appliers ran; give
        # them the glyph's drawn values (WP-30 P1.12a, ratification
        # row 27, Evidence E10).
        GlyphMapper._sync_brushed_copies(fig, _before)


def _dash_add_pc_glyph(mapper, fig, source, plot_type, y1var, x1var, y2var,
                       x2var, options, view=None, color_idx=0, order=None):
    """Dispatch one paired-coordinate layer to its GlyphMapper method.

    *order* is sort(varlist)'s rank, one value per row (WP-32): the layer
    draws in that order, or in x2's under sort, as twoway draws a pc layer
    (``_dash_sorted_copy``)."""
    _before = frozenset(id(r) for r in (getattr(fig, "renderers", None) or ()))
    try:
        fn = _dash_pc_dispatch(mapper).get((plot_type or "").lower())
        if fn is None:
            warnings.warn(
                "dash: no glyph mapper for paired-coordinate plot type %r; "
                "nothing was drawn for that layer." % (plot_type,),
                UserWarning,
                stacklevel=2,
            )
            return None
        _pc_needed = [v for v in [y1var, x1var, y2var, x2var] if v]
        if _pc_needed and not mapper._check_vars(source, *_pc_needed):
            return None
        _pt = (plot_type or "").lower()
        if _pt in _DASH_ORDER_TYPES and (
                order is not None
                or str((options or {}).get("sort", "") or "").strip()):
            _key = order if order is not None else source.data.get(x2var)
            if _key is not None:
                source, view = _dash_sorted_copy(source, view, _key)
        return fn(fig, source, y1var, x1var, y2var, x2var, options,
                  view=view, color_idx=color_idx)
    finally:
        # Bokeh made the layer's nonselection and muted copies when
        # each renderer was created, before the appliers ran; give
        # them the glyph's drawn values (WP-30 P1.12a, ratification
        # row 27, Evidence E10).
        GlyphMapper._sync_brushed_copies(fig, _before)


def _dash_dim_nonselection(fig, alpha=_NONSELECTION_ALPHA) -> None:
    """Dim a linked figure's non-selected points to dash's own alpha.

    Bokeh attaches a nonselection glyph of its own at alpha 0.1, so
    brushing does dim -- but dash's chosen ``_NONSELECTION_ALPHA`` used to
    be applied only by a method on ``DashRenderer``, which the served app
    cannot copy (the copy lists copy module-level ``def``s by name, not
    bound methods), so a served brush always dimmed at Bokeh's 0.1 where
    the saved page dimmed at 0.15 (WP-28 E14).  A module function both
    renderers call fixes that with one body.

    A copy is never made more opaque than its glyph (WP-30 P1.12a,
    ratification row 27): where the renderer's glyph has the alpha as a
    plain number, the copy gets the smaller of *alpha* and the glyph's, so
    a hollow marker (fill alpha 0) stays hollow and ``malpha(5)`` stays at
    0.05.  Without a glyph, or with a field there, *alpha* is set as before.

    Args:
        fig:   A figure belonging to a link group.
        alpha: The alpha to dim to; ``_NONSELECTION_ALPHA`` unless a
            caller asks otherwise.
    """
    for renderer in fig.renderers:
        ns = getattr(renderer, "nonselection_glyph", None)
        if ns is None:
            continue
        glyph = getattr(renderer, "glyph", None)
        for _name in ("fill_alpha", "line_alpha"):
            if not hasattr(ns, _name):
                continue
            g = getattr(glyph, _name, None) if glyph is not None else None
            if (isinstance(g, (int, float)) and not isinstance(g, bool)
                    and math.isfinite(g)):
                setattr(ns, _name, min(alpha, g))
            else:
                setattr(ns, _name, alpha)


class DashRenderer:
    """Orchestrates the full Bokeh dashboard build from a master spec JSON.

    Workflow
    --------
    1.  Load the jsonio data JSON → ``pandas.DataFrame`` + metadata.
    2.  Build one ``ColumnDataSource`` per link group (or per figure if unlinked).
    3.  Build one Bokeh ``Figure`` per registered graph, adding glyphs via
        ``GlyphMapper``.
    4.  Build KPI ``Div`` widgets.
    5.  Build filter widgets via ``FilterBuilder`` and wire their CDSView
        references.
    6.  Assemble everything into a Bokeh layout.
    7.  Return the complete standalone HTML string.

    Args:
        master_spec_path: Path to the master specification JSON file written
                          by ``dash.ado`` containing all graph specs, KPI
                          definitions, and build options.
        data_json_path:   Path to the jsonio output JSON file containing the
                          full dataset with Stata metadata.
    """

    # Variable key names used in plot specs — shared by _collect_plot_vars and render()
    _VAR_KEYS: "tuple[str, ...]" = _DASH_PLOT_VAR_KEYS
    _OPT_VAR_KEYS: "tuple[str, ...]" = _DASH_OPT_VAR_KEYS

    @staticmethod
    def _collect_plot_vars(plots_list: list) -> list:
        """Return deduplicated list of all variable columns needed by plots."""
        seen: list[str] = []
        for plot in plots_list:
            for key in DashRenderer._VAR_KEYS:
                v = plot.get(key)
                if v and v not in seen:
                    seen.append(v)
            for v in _dash_option_columns(plot.get("options", {})):
                if v not in seen:
                    seen.append(v)
        return seen

    @staticmethod
    def _collect_graph_vars(df: "pd.DataFrame", g_spec: dict) -> list:
        """Return deduplicated list of variable columns for a graph,
        including hover tooltip variables from graph_options.hover."""
        seen = DashRenderer._collect_plot_vars(g_spec.get("plots", []))
        # A graph family's plot names every variable it reads under
        # "vars" (WP-52 EN-3, N-5); no twoway plot has the key.
        for plot in g_spec.get("plots", []):
            for pv in str(plot.get("vars", "") or "").split():
                if pv not in seen and pv in df.columns:
                    seen.append(pv)
        hover_str = g_spec.get("graph_options", {}).get("hover", "").strip()
        for hv in hover_str.split() + _dash_tool_click_var(
                g_spec.get("graph_options", {})):
            if hv and hv not in seen and hv in df.columns:
                seen.append(hv)
        if str(g_spec.get("graph_options", {}).get("table", "")
               or "").strip():
            # The data table's text columns (WP-31 H2t).
            seen += [c for c in (_DASH_TABLE_PREFIX + v for v in
                                 _dash_table_vars(g_spec))
                     if c in df.columns and c not in seen]
        return seen

    def __new__(cls, *args, **kwargs):
        # WP-35 DT-19: a spec whose working-column prefix is not this
        # module's is rendered by the module of that prefix.
        alt = _dash_class_for(
            cls, args[0] if args else kwargs.get("master_spec_path"))
        if alt is not None:
            obj = object.__new__(alt)
            obj.__init__(*args, **kwargs)
            return obj
        return object.__new__(cls)

    def __init__(
        self,
        master_spec_path: str,
        data_json_path: str,
        output_path: str = "",
    ) -> None:
        """Initialise the renderer by loading both JSON files.

        Args:
            master_spec_path: Absolute path to master spec JSON.
            data_json_path:   Absolute path to jsonio data JSON.
            output_path:      Optional path where HTML output will be written.

        Raises:
            FileNotFoundError: If either file does not exist.
            ValueError:        If the JSON structure is not as expected.
        """
        self.output_path = output_path

        for path in (master_spec_path, data_json_path):
            if not os.path.isfile(path):
                raise FileNotFoundError(
                    f"dash_render: required file not found: {path}"
                )

        with open(master_spec_path, encoding="utf-8") as f:
            self.master_spec: dict = json.loads(f.read())
        _dash_own_prefix(self.master_spec)

        with open(data_json_path, encoding="utf-8") as f:
            # Each number as Stata holds it (_dash_read_data_json).
            self.data_json: dict = _dash_read_data_json(f.read())

        # The resource limits (WP-19): the defaults, moved by any global the
        # user set, and the spec held to the graph and plot limits before
        # anything is built from it.
        # WP-54 TR-54.9a: a panel grid as the by() graph it is drawn as.
        # (The stored points of Stata's own commands' graphs go back on
        # their layers first: the panels are parted with them.)
        self.master_spec = _dash_panel_grid_route(
            _dash_ladder_panels(_dash_attach_stored_points(self.master_spec)))
        # Each function layer's stored points onto its plot (WP-29 P0.6),
        # before anything is capped or drawn.
        self.master_spec = _dash_attach_function_points(self.master_spec)
        # Image panels read, checked and drawn from data addresses (WP-33
        # 33-06); a spec without images gains no key.
        if "images" in self.master_spec:
            self.master_spec["images"] = _dash_resolve_images(
                self.master_spec.get("images"))
        self.limits: dict = _dash_limits(
            self.master_spec.get("build_options", {}))
        self.master_spec = _dash_cap_spec(self.master_spec, self.limits)
        # A graph whose every layer is on its second axis draws that axis
        # alone, as the first, as twoway does (BUGS.md, S3).
        # ytitle(, axis(2)) routed to ytitle2() first (WP-28 B3).
        self.master_spec = _dash_route_axis_titles(self.master_spec)
        # WP-31 D10c: econ, stata7 and rescale as the options they draw.
        self.master_spec = _dash_bystyle_route(self.master_spec)
        self.master_spec = _dash_route_axis_options(self.master_spec)
        self.master_spec = _dash_lone_second_axes(self.master_spec)

        self.translator = OptionTranslator()

        _build_opts: dict = self.master_spec.get("build_options", {})

        # Session confidence level, serialized from c(level) by dash.ado.  A
        # per-plot level() overrides it.  Absent (an older dash.ado against a
        # newer renderer) it falls back to Stata's factory default.
        self.default_level: float = _dash_session_level(_build_opts)

        # The ado-path a scheme dash does not ship is looked for along
        # (WP-30 P1.25b), read and then dropped from the spec, so no
        # directory name reaches the page.
        self._scheme_dirs: "tuple[str, ...]" = _dash_scheme_dirs_of(_build_opts)
        _build_opts.pop("scheme_dirs", None)
        # WP-31 E10 (A24): the style rows the registering machine read,
        # first in every parser; a compressed-archive install is named.
        self._style_rows_emb: dict = _dash_style_rows_of(_build_opts)
        _build_opts.pop("_style_rows", None)
        self._stata_props_emb: dict = _dash_stata_props_of(_build_opts)
        _build_opts.pop("_stata_props", None)
        _dash_style_archive_note(_build_opts)
        _scheme_name: str = _resolve_scheme_name(self.master_spec,
                                                 self._scheme_dirs)
        # Every scheme this build resolves, by the name it was asked for.
        # A graph's own scheme() is the build's scheme on the immediate
        # route (dash scatter ..., scheme(x)), so _make_figure used to
        # parse the same file a second time, and every warning the parse
        # raises -- Stata's "(note: scheme X not found, using s2color)"
        # for an #include that resolves nowhere -- printed twice where
        # twoway prints it once (S3 batch).  One parse per name per build.
        self._schemes: "dict[str, SchemeParser]" = {}
        self.scheme: SchemeParser = self._scheme_for(
            _scheme_name, "the dashboard",
        )

        self.mapper = GlyphMapper(scheme=self.scheme,
                                  default_level=self.default_level)
        # The soft caps a graph family's layer reads (WP-52 GB-3).
        self.mapper.build_options = self.master_spec.get("build_options")
        # WP-56 56-04: Stata's "scheme p#" colours (sts graph's bands)
        # as the page scheme's, before any pass reads the options.
        _dash_cmd_scheme_colours(self.master_spec, self.mapper)

        # Populated during _load_data()
        self.df: pd.DataFrame = pd.DataFrame()
        self.variable_labels: dict[str, str] = {}
        self.value_labels: dict[str, dict[str, str]] = {}
        self.value_label_names: dict[str, str] = {}
        self.string_vars: set[str] = set()

        # Populated during build phases
        self.sources: dict[str, ColumnDataSource] = {}   # name → CDS
        self.figures: dict[str, Any] = {}                # name → Figure
        self.kpi_divs: dict[str, Div] = {}               # name → Div
        self.image_divs: dict[str, Div] = {}             # name → Div
        self.filter_widgets: list = []
        # One entry a widget, in the same order: the page's one filter
        # callback (_dash_filter_callback), or an empty one for a widget
        # drawn greyed out.
        self.filter_callbacks: list = []
        # WP-31 H1: the error status Div, when the page has a filter.
        self.error_status_div = None
        # One Stata formatter model per (format, kind, storage), for this
        # document (WP-28 S12): sliders, axes and tooltips share them.
        self._fmt_models: dict = {}

        # Registry of aggregate sources (histogram bins, KDE curve) that must
        # be recomputed by the JS filter callback.
        # graph_name → [(agg_cds, config_dict), ...]
        # config_dict keys: type, varname, bin_edges (histogram) or x_grid (kdensity)
        self.agg_source_registry: dict = {}

        # The copies of rows the mappers draw from, which the filter
        # callback keeps the moved rows of: graph_name -> [cds, ...]
        # (_collect_derived_sources).
        self.derived_source_registry: dict = {}

        # Tracks KPI update mode ("filter" | "brush" | "both") by KPI name.
        self._kpi_update_modes: dict[str, str] = {}

        # Facet map: graph_name → [(facet_key, facet_label), ...]
        self._facet_map: dict[str, list[tuple[str, str]]] = {}
        # WP-41 BY-28: graph_name -> {plot index: the first panel's z
        # range} and {plot index: Stata's cuts}, for every panel's contour
        # cuts (_dash_by_zrange_spec).
        self._facet_zranges: dict = {}
        self._facet_zcuts: dict = {}

        # Facet masks for by()+link() graphs: graph_name → [(label, bool_mask), ...]
        self._facet_masks: dict = {}

        # The facet keys of by(, total) Total panels, drawn from their own
        # qualifier columns (_dash_total_spec).
        self._facet_total_keys: set = set()
        # Each by() panel's own by() values (WP-37 stat:PT-12), for the
        # fit layers Stata computed per panel (_dash_fit_panel_spec).
        self._facet_keys: dict = {}

        self._load_data()
        # A string plot variable is refused here too (GAPS2 G2): dash.ado
        # refuses it before export, and this is for a spec that reached
        # the renderer another way.
        _dash_refuse_string_plot_vars(self.master_spec, self.string_vars,
                                      "dashboard")
        # WP-31 H2t: every table graph's variables as display text, before
        # the page plan and any source is built (render() plans first).
        self._dash_add_table_text()
        # Stata's data in memory, for lowess adjust and lpoly's grid.
        self.mapper.dataset = self.df

        # Propagate Stata label metadata to the GlyphMapper so that
        # _apply_colorvar (and any future consumer) can render value labels
        # and human-readable display names in legends/labels.
        # Display-format context, so marker labels can render a date as a
        # date rather than as the underlying Stata value.
        _dash_attach_labels(self.mapper, self.variable_labels,
                            self.value_labels, self.value_label_names,
                            getattr(self, "date_vars", {}),
                            getattr(self, "numeric_formats", {}),
                            storage_types=getattr(self, "storage_types", {}),
                            formats=getattr(self, "formats", {}))

    def _dash_table_columns(self, g) -> list:
        """``[(var, title)]`` for graph *g*'s data table: its variables
        whose text column ``self.df`` holds (WP-31 H2t)."""
        return [(v, self.variable_labels.get(v) or v)
                for v in _dash_table_vars(g)
                if _DASH_TABLE_PREFIX + v in self.df.columns]

    def _dash_table_copy(self, g, frame):
        """A source of graph *g*'s data-table columns over *frame*'s rows
        the page holds, with their row identities (WP-31 H2t): the table of
        a linked graph that draws only some of the link group's rows."""
        return self._make_source(
            [_DASH_TABLE_PREFIX + v for v, _t in self._dash_table_columns(g)],
            df=frame)

    def _dash_add_table_text(self) -> None:
        """The text columns of every graph given ``table`` (WP-31 H2t),
        added to ``self.df`` once (:func:`_dash_table_text_frame`); a
        dashboard without a table adds none."""
        want = []
        for g in self.master_spec.get("graphs", []) or []:
            if isinstance(g, dict) and _dash_table_spec(
                    g.get("graph_options") or {}, self._limits):
                want += [v for v in _dash_table_vars(g) if v not in want]
        if want:
            _dash_table_text_frame(
                self.df, want, getattr(self, "formats", {}),
                getattr(self, "storage_types", {}), self.value_labels,
                self.value_label_names, self.variable_labels,
                getattr(self, "date_vars", {}),
                dp=_dash_build_dp(self.master_spec),
                bcal=(self.master_spec.get("build_options", {})
                      or {}).get("bcal"))
        # WP-33 33-07 (DECISIONS A-23): a table graph that reads a variable
        # from its frame's split column writes that frame's text on its
        # own rows (the graph's qualifier column), in its own formats.
        for g in self.master_spec.get("graphs", []) or []:
            if not isinstance(g, dict):
                continue
            gname = (g.get("graph_options") or {}).get("name", "")
            if gname not in (getattr(self, "frame_cols", None) or {}):
                continue
            if not _dash_table_spec(g.get("graph_options") or {},
                                    self._limits):
                continue
            gvars = [v for v in _dash_table_vars(g)
                     if v in self.frame_cols[gname]]
            rows = _dash_qual_mask(g, getattr(self, "qual_masks", None))
            if not gvars or rows is None:
                continue
            with self._dash_graph_frame(gname):
                vdf = self.df.copy()
                _dash_table_text_frame(
                    vdf, gvars, getattr(self, "formats", {}),
                    getattr(self, "storage_types", {}), self.value_labels,
                    self.value_label_names, self.variable_labels,
                    getattr(self, "date_vars", {}),
                    dp=_dash_build_dp(self.master_spec),
                    bcal=(self.master_spec.get("build_options", {})
                          or {}).get("bcal"))
            rows = rows.reindex(self.df.index, fill_value=False).to_numpy(
                dtype=bool)
            for v in gvars:
                c = _DASH_TABLE_PREFIX + v
                if c in vdf.columns and c in self.df.columns:
                    self.df.loc[rows, c] = vdf.loc[rows, c]

    @contextlib.contextmanager
    def _dash_graph_frame(self, name):
        """Graph *name*'s own frame (WP-33 33-07, DECISIONS A-23): while
        open, ``self.df`` and the metadata maps are ``_dash_frame_view``'s
        copies for the variables ``self.frame_cols`` maps for the graph,
        and the mapper reads them; everything is put back on leaving, an
        exception included.  A graph the map does not name changes
        nothing."""
        cols = {v: e["col"] for v, e in
                ((getattr(self, "frame_cols", None) or {}).get(name)
                 or {}).items()}
        if not cols:
            yield
            return
        names = _DASH_FRAME_META_KEYS + ("string_vars",)
        saved = {k: getattr(self, k, None) for k in ("df",) + names}
        saved_ds = getattr(self.mapper, "dataset", None)
        meta = {k: (getattr(self, k, None) or
                    (set() if k == "string_vars" else {})) for k in names}
        vdf, vmeta = _dash_frame_view(self.df, meta, cols)
        try:
            self.df = vdf
            for k in names:
                setattr(self, k, vmeta[k])
            self.mapper.dataset = vdf
            _dash_attach_labels(self.mapper, self.variable_labels,
                                self.value_labels, self.value_label_names,
                                self.date_vars, self.numeric_formats,
                                storage_types=self.storage_types,
                                formats=self.formats)
            yield
        finally:
            for k, v in saved.items():
                setattr(self, k, v)
            self.mapper.dataset = saved_ds
            _dash_attach_labels(self.mapper, self.variable_labels,
                                self.value_labels, self.value_label_names,
                                getattr(self, "date_vars", {}),
                                getattr(self, "numeric_formats", {}),
                                storage_types=getattr(self, "storage_types", {}),
                                formats=getattr(self, "formats", {}))

    # ------------------------------------------------------------------
    # Data loading
    # ------------------------------------------------------------------

    def _load_data(self) -> None:
        """Parse the jsonio data JSON into a DataFrame and extract metadata.

        Populates:
          - self.df                  — full dataset as a pandas DataFrame
          - self.variable_labels     — {varname: label}
          - self.value_labels        — {labelset_name: {raw_value: display}}
          - self.value_label_names   — {varname: labelset_name}
          - self.string_vars         — set of variable names that are strings
        """
        stata_json = self.data_json.get("StataJSON", self.data_json)

        # Records.  A dataset with no observations still has its variables:
        # a frame built from no records has no columns, and every layer said
        # its variables were "not found in data source" (BUGS.md, S3).
        records = stata_json.get("values", [])
        # The column layout (WP-32, G3b) is one frame column per variable.
        _cf = _dash_columns_frame(stata_json)
        if _cf is not None:
            self.df = _cf
        elif records:
            self.df = pd.DataFrame(records)
        else:
            _ts = dict(stata_json.get("variableTypeIsString", {}) or {})
            _ts.update(stata_json.get("variableIsString", {}) or {})
            self.df = _dash_empty_frame(stata_json.get("variableNames"),
                                        {k for k, v in _ts.items() if v})

        # Variable labels
        # Cleaned to text keyed by name: an unlabelled variable's "" label
        # becomes its name, as twoway draws it (WP-29 P0.3).
        self.variable_labels = _dash_clean_var_labels(
            stata_json.get("variableLabels", {}))

        # Value labels — stored as {labelset: {str(code): display_text}}
        self.value_labels = stata_json.get("valueLabels", {})

        # Which variable uses which label set
        self.value_label_names = stata_json.get("valueLabelNames", {})

        # String variable flags.
        # Real jsonio emits "variableIsString"; "variableTypeIsString" is what
        # StataAllToJSON's field list advertises and what dash read until now,
        # so string detection never actually ran in production -- every string
        # column was coerced to NaN.  Both keys are honoured.
        type_is_string = dict(stata_json.get("variableTypeIsString", {}) or {})
        type_is_string.update(stata_json.get("variableIsString", {}) or {})
        self.string_vars = {k for k, v in type_is_string.items() if v}

        # Stata display formats, carried in the spec because jsonio cannot
        # emit them.  Absent (an older dash.ado against a newer renderer) this
        # is empty and every column takes exactly the path it took before.
        formats = self.master_spec.get("build_options", {}).get("formats", {})
        if not isinstance(formats, dict):
            formats = {}
        self.formats: dict[str, str] = {str(k): str(v)
                                        for k, v in formats.items()}
        # One column reader for both render modes (_dash_load_columns): the
        # generated server app calls it too.
        # Notes name a time-series column by its expression (P1.7); the
        # map is read from the spec, as the take-out below reads it.
        self.date_vars, self.numeric_formats = _dash_load_columns(
            self.df, self.formats, self.string_vars,
            display_names={k: v["expr"] for k, v in
                           _dash_tsop_cols_named(self.master_spec).items()})
        _st = stata_json.get("storageTypes", {})
        self.storage_types: dict[str, str] = (
            {str(k): str(v) for k, v in _st.items()}
            if isinstance(_st, dict) else {})

        # The qualifier columns dash.ado exported, validated and taken out
        # of the frame as masks: no source, tooltip, filter or download ever
        # holds one (_dash_take_qual_columns).
        # The join-order columns first (_dash_take_sort_columns): the
        # qualifier take-out refuses any reserved column it does not name.
        # self.sort_keys is indexed like self.df; anything that later
        # changes self.df's rows must rebuild it.
        self.df, self.sort_keys = _dash_take_sort_columns(
            self.df, self.master_spec)
        # The time-series columns (WP-30 P1.7) stay: they are data, read
        # with twoway's text as their labels.
        self.df, self.tsop_cols = _dash_take_tsop_columns(
            self.df, self.master_spec)
        self.variable_labels = _dash_tsop_labels(self.variable_labels,
                                                 self.tsop_cols)
        # The split columns of a build of several frames (WP-33 33-07,
        # DECISIONS A-23) stay too: each graph the map names reads its own
        # frame's copy of a variable through _dash_graph_frame.
        self.frame_cols = _dash_frame_cols_named(self.master_spec)
        _fcs = []
        for _fm in self.frame_cols.values():
            for _fe in _fm.values():
                if _fe["col"] not in self.df.columns:
                    raise ValueError(
                        "dash: the spec names the frame column %s, which is "
                        "not in the data." % _fe["col"])
                if _fe["col"] not in _fcs:
                    _fcs.append(_fe["col"])
        self.df, self.qual_masks = _dash_take_qual_columns(
            self.df, self.master_spec,
            keep=tuple(self.tsop_cols) + tuple(_fcs))
        for _qc in list(self.qual_masks) + list(self.sort_keys):
            self.variable_labels.pop(_qc, None)
            self.value_label_names.pop(_qc, None)
            self.string_vars.discard(_qc)
            self.formats.pop(_qc, None)
            self.numeric_formats.pop(_qc, None)
            self.storage_types.pop(_qc, None)
        # WP-54 54-11: a ladder's transformations, as columns of the page.
        for _lc, (_lv, _ls) in _dash_ladder_columns(
                self.df, self.master_spec).items():
            self.variable_labels[_lc] = "%s: %s" % (
                _ls, self.variable_labels.get(_lv, _lv))
            self.formats[_lc] = "%9.0g"
            self.numeric_formats[_lc] = "%9.0g"
            self.storage_types[_lc] = "float"

    # ------------------------------------------------------------------
    # The resource limits.  A `_df' property stood here too, an alias of
    # self.df "settable for testing" that only the test-only
    # _compute_kpi_stat and two tests read; both deleted by WP-26
    # (24sep2026) -- the tests hand their frame to _compute_kpi_stat_on_df.
    # ------------------------------------------------------------------

    @property
    def _limits(self) -> dict:
        """The resource limits; the defaults for a renderer the tests built
        without ``__init__``."""
        lim = getattr(self, "limits", None)
        return lim if isinstance(lim, dict) else _dash_limits({})

    # ------------------------------------------------------------------
    # KPI statistic computation
    # ------------------------------------------------------------------

    # KPI statistics whose RESULT is itself a date when the variable is one.
    # count and dcount are counts; sd is a duration; sum is meaningless.
    # The module-level set, so the generated server app applies the same
    # rule.  Kept here because callers and tests name it on the class.
    _DATE_VALUED_STATS = _DASH_DATE_VALUED_STATS

    def _kpi_column(self, col: "pd.Series", stat: str, varname: str
                    ) -> "pd.Series":
        """Coerce a KPI column to something the statistic can be taken of.

        A datetime column becomes its Stata values, in the kind
        ``date_vars`` records (WP-29 P0.20), as ``summarize`` takes every
        statistic of it; :meth:`_format_kpi_value` writes a date-valued
        answer in the date's picture.

        Args:
            col:     The raw column.
            stat:    The requested statistic.
            varname: Column name, for the warning text.

        Returns:
            A numeric Series.
        """
        return _dash_kpi_column(
            col, stat, varname,
            (getattr(self, "date_vars", {}) or {}).get(varname))

    @staticmethod
    def _kpi_statistic(col: "pd.Series", stat: str, weights=None,
                       kind: str = "") -> float:
        """Compute one KPI statistic the way Stata computes it: the page's
        ``dash_kpi_of`` -- the values it keeps (``dash_kpi_kept``, the rule
        a move keeps them by) and ``dash_kpi_value`` over them.

        Stata's percentile is Hyndman-Fan type 2 (p75 of ``mpg`` in
        ``sysuse auto`` is 25, where pandas' default gives 24.75); variance
        and standard deviation use N-1; skewness and kurtosis are the
        biased m3/m2^1.5 and m4/m2^2.  WP-31 H2k: *weights* (aligned with
        *col* by index when a Series, else by position) and *kind* --
        ``aweight``, ``fweight`` or ``iweight`` -- give ``summarize
        [<kind>=w]``'s answer, measured in
        test/fixtures/kpi_weights_truth.json: a row with a missing or zero
        weight is dropped; the mean and the moments are weighted, an
        aweight scaled to sum to the observation count; ``count`` is r(N);
        ``sum`` is weight times value under the raw weights; ``semean`` is
        sd/sqrt(r(N)); percentiles take the weighted rule; ``dcount``
        ignores the weights.  Python reads the column: a string
        variable's missing value "" is no value, and the weights are lined
        up with the rows.

        Args:
            col:     The column, already reduced to non-missing values.
            stat:    The statistic name.
            weights: The weights, or None.
            kind:    The weight class when *weights* is given.

        Returns:
            The value.

        Raises:
            ValueError: for an unknown statistic.
        """
        s = str(stat).lower().strip()
        numeric = pd.api.types.is_numeric_dtype(col)
        if weights is None:
            w = None
        elif isinstance(weights, pd.Series):
            w = pd.to_numeric(weights.reindex(col.index),
                              errors="coerce").to_numpy(dtype=float)
        else:
            w = np.asarray(weights, dtype=float)
        if len(col) and s not in _DASH_KPI_RULE_STATS \
                and _dash_kpi_pctile(s) is None:
            raise ValueError(f"Unknown KPI statistic: '{stat}'")
        if numeric:
            vals = col.to_numpy(dtype=float)
        else:
            # A Stata string variable -- held as pandas' string dtype or
            # as objects -- whose missing value is "", which dropna()
            # keeps: the page's rule drops it, and every string for a
            # statistic but count and dcount (dash kpi refuses a string
            # variable for those).
            vals = [None if v is None or (isinstance(v, float)
                                          and math.isnan(v)) else v
                    for v in col]
        # The values kept and their weights, pair by pair, and the
        # statistic over them: the page's dash_kpi_of, in one call.
        return float(_dash_js("dash_kpi_of", vals, w, None, None, s, "",
                              str(kind or "") if weights is not None else ""))

    def _compute_kpi_stat_on_df(
        self, df: "pd.DataFrame", stat: str, varname: str,
        wexp: str = "", wkind: str = ""
    ) -> float:
        """Compute a KPI statistic on an arbitrary DataFrame.

        ``render()`` computes every card's initial value here, on the rows
        the card's own if/in qualifier keeps.  ``_compute_kpi_stat``, the
        same three lines over the whole frame (a missing variable a
        KeyError where this raises ValueError), stood beside it; only tests
        called it, and WP-26 deleted it (24sep2026) and pointed them here.

        Args:
            df:      DataFrame to compute the statistic on.
            stat:    One of: mean, sum, count, dcount, min, max, median,
                     sd, p25, p50, p75.
            varname: Column name in *df*.
            wexp:    The KPI's weight variable (WP-31 H2k), "" for none.
            wkind:   Its class: aweight, fweight or iweight.

        Returns:
            Computed statistic as a float.

        Raises:
            ValueError: If stat is unknown, or varname or wexp not in *df*.
        """
        if varname not in df.columns:
            raise ValueError(f"Variable '{varname}' not in DataFrame")
        if wexp and wexp not in df.columns:
            raise ValueError(f"Weight variable '{wexp}' not in DataFrame")
        col = df[varname].dropna()
        col = self._kpi_column(col, stat, varname)
        if wexp:
            return self._kpi_statistic(col, stat, weights=df[wexp],
                                       kind=wkind)
        return self._kpi_statistic(col, stat)

    def _effective_kpi_fmt(self, kpi: dict, varname: str) -> str:
        """The format a KPI is actually displayed with.

        The initial render fell back to the variable's Stata display format
        when ``fmt()`` was absent, and the filter callback fell back to
        ``%9.0f``, so a card that read 21.2973 became 21 the first time any
        filter moved.  Both paths resolve the format here.

        Args:
            kpi:     The KPI spec.
            varname: The variable the statistic is taken of.

        Returns:
            A Stata format string (WP-28, GAPS2 E1: the variable's own
            format for every writable kind, a date's own picture for a
            date-valued statistic, else %9.0g).
        """
        return _dash_effective_kpi_fmt(
            kpi, varname, getattr(self, "formats", {}),
            kpi.get("stat", ""), getattr(self, "date_vars", {}))

    def _format_kpi_value(self, value: float, fmt_str: str,
                          varname: str = "", stat: str = "") -> str:
        """Format a KPI value as Stata's ``display`` writes it.

        Every format the writer places (``_dash_fmt_text``); a statistic
        of a DATE variable whose result is itself a date is written in the
        effective ``%t`` picture -- ``dash kpi max(date)`` on sp500 used to
        read 15340.

        Args:
            value:   Numeric value to format.
            fmt_str: Stata format string, e.g. "%9.1f" or "%12.0fc".
            varname: The variable the statistic was taken of.
            stat:    The statistic, which decides whether a date variable
                     produces a date.

        Returns:
            Formatted string (stripped of leading/trailing whitespace).
        """
        return _dash_format_kpi_value(
            value, fmt_str, varname, stat,
            date_vars=getattr(self, "date_vars", {}),
            storage=getattr(self, "storage_types", {}).get(varname),
            dp=getattr(self, "dp", "period"),
        )

    # ------------------------------------------------------------------
    # ColumnDataSource management
    # ------------------------------------------------------------------

    def _make_source(
        self,
        varnames: list[str],
        df: "pd.DataFrame | None" = None,
        rows: "pd.Series | None" = None,
    ) -> ColumnDataSource:
        """Create a ``ColumnDataSource`` for the given variable names.

        Only includes columns that exist in ``df`` (defaults to ``self.df``).
        Missing columns are silently skipped to prevent KeyErrors for derived
        variables.

        With a page plan (``_ensure_embed``, WP-29 P0.11) the source holds
        only the rows the page holds -- and of those only *rows*, when
        given (a graph's or the link group's rows) -- and each column is
        blanked, as Stata's missing value, on every row no consumer reads it
        on (``_dash_embed_values``).  Without one (a renderer a test built
        no plan for) every row of the frame is kept, as before.

        Args:
            varnames: List of Stata variable names needed by one or more glyphs.
            df:       Optional DataFrame to use instead of ``self.df``.  Pass a
                      pre-filtered slice to implement per-graph if/in filtering.
            rows:     Optional boolean Series indexed like ``self.df``: the
                      rows this source may hold, within the plan's.

        Returns:
            A new ``ColumnDataSource`` populated with the requested columns.
        """
        frame = df if df is not None else self.df
        # A variable's extended missing codes travel beside it (WP-31 G1).
        varnames = _dash_with_codes(varnames, frame.columns)
        plan = getattr(self, "_embed", None)
        if plan is not None:
            keep = plan["rows"] if rows is None else (rows & plan["rows"])
            frame = frame[keep.reindex(frame.index, fill_value=False)
                          .to_numpy(dtype=bool)]
            need = plan["need"]
            frame = pd.DataFrame(
                {v: _dash_embed_values(frame[v], need.get(str(v)))
                 for v in varnames if v in frame.columns},
                index=frame.index)
        available = [v for v in varnames if v in frame.columns]
        # A date column stays an array.  tolist() made it Timestamps with a
        # NaT for each missing value, and Bokeh writes NaT in a list as a
        # float NaN, which JSON refuses: a saved page with a filter over a
        # date variable holding one missing value failed to render at all
        # (test_dates.py, found by WP-21).  An array of datetime64 goes out
        # as binary, NaT as NaN, which BokehJS reads as a missing value.
        data_dict = {v: (frame[v].to_numpy()
                         if pd.api.types.is_datetime64_any_dtype(frame[v])
                         else frame[v].tolist())
                     for v in available}
        # The row's position in the primary frame, so the filter callback can
        # mask this source by identity however short or reordered it is.
        data_dict[_ROW_ID_COLUMN] = self._row_ids_for(frame)
        return ColumnDataSource(data=data_dict)

    def _frozen_layer_tag(self, ptype, options, source, view, varnames,
                          kind=None):
        """The stale cue's tag for one frozen layer (WP-29 P0.17), or None.

        *kind* forces the cue's kind: "fit" for a layer drawn from the
        points Stata computed (WP-31 C4), whatever ``_dash_stale_kind``
        says of its type (lfit and qfit are refitted otherwise).

        ``{"type", "kind", "vars", "wvar", "wrule"}`` plus ``member_ids``
        when the layer is drawn from a strict subset of the rows (render()
        step 3b's rule, so ``[]`` is kept).  The sample is the one
        ``GlyphMapper._layer_weights`` fits from: ``wrule`` "positive"
        counts a row whose weight is finite and above zero; "any" (the
        build drew nothing because of a weight state) any finite weight.
        A layer whose columns cannot be read drew nothing to mark: None.
        """
        if kind is None:
            kind = _dash_stale_kind(ptype, options)
        if kind is None:
            return None
        try:
            wtype, wexp, why = GlyphMapper._layer_weight_column(
                source, options, ptype)
            if why is None:
                units = dict(getattr(self.mapper, "date_vars", None)
                             or {}) or None
                # One call into the page: the weight's state over the rows
                # the joint drop keeps (dash_kept_rows).
                cols = GlyphMapper._layer_read(source, view,
                                               (*varnames, wexp), units)
                state = GlyphMapper._layer_weight_values_state(
                    cols[-1], wtype, ptype, cols=cols[:-1])
                wvar, wrule = wexp, ("any" if state else "positive")
            else:
                # Read only, so a column that cannot be read is refused.
                GlyphMapper._layer_read(source, view, varnames)
                wvar = wrule = None
            rows = GlyphMapper._agg_member_ids(source, view)
        except (KeyError, TypeError, ValueError):
            return None
        tag = {"type": ptype, "kind": kind,
               "vars": [str(v) for v in varnames],
               "wvar": wvar, "wrule": wrule}
        if rows is not None and len(rows) < len(self.df):
            tag["member_ids"] = rows
        return tag

    def _collect_frozen_layers(self) -> dict:
        """``{fig_key: [(tag, [renderers])]}``: each figure's frozen layers,
        grouped by the identity of their tag, in renderer order (WP-29
        P0.17).  A figure with none is absent."""
        out: dict = {}
        for key, fig in self.figures.items():
            groups: list = []
            for r in fig.renderers:
                tag = getattr(r, "_dash_frozen", None)
                if tag is None:
                    continue
                # A contour renderer draws through its fill and line
                # children, which carry the glyphs the cue mutes (WP-31
                # B4b).
                kids = ([r.fill_renderer, r.line_renderer]
                        if hasattr(r, "fill_renderer") else [r])
                # A bar's outline and an area's closing edges are
                # renderers of their own (_dash_stroke_outlines,
                # _dash_rarea_closing): marked with their layer.
                # They follow it in the figure's renderers and join
                # its entry there.
                for _a in ("_dash_outline", "_dash_closing"):
                    _ol = getattr(r, _a, None)
                    if _ol is not None and getattr(_ol, "_dash_frozen",
                                                   None) is None:
                        _ol._dash_frozen = tag
                for g in groups:
                    if g[0] is tag:
                        g[1].extend(kids)
                        break
                else:
                    groups.append((tag, list(kids)))
            if groups:
                out[key] = groups
        return out

    def _collect_derived_sources(self) -> dict:
        """The sources a figure draws rows from that are no graph's source.

        A mapper that must reorder, drop or reshape its rows draws from a
        copy it builds: a line in its join order, an area, a bar or a spike, a
        range or paired-coordinate layer, a scatter without its missing
        values, a layer's own marker labels.  Each copy carries every row's
        identity (``__dash_row__``), and the saved page's filter callback
        keeps the rows of it that a move keeps; the brush script is wired to
        the ones that hold what a brushed card reads.  A source without
        row identities -- a histogram's bins, a fitted curve -- is not a
        copy of rows and is not listed: the callback recomputes the first
        (``agg_source_registry``) and the page does not redraw the second.

        Returns:
            ``{figure key: [ColumnDataSource, ...]}``, in drawing order,
            each source once.
        """
        graph_ids = {id(s) for s in self.sources.values()}
        out: dict = {}
        for gname, fig in self.figures.items():
            agg_ids = {id(a) for a, _cfg in
                       self.agg_source_registry.get(gname, [])}
            found: list = []
            models = list(getattr(fig, "renderers", []))
            for side in ("center", "above", "below", "left", "right"):
                models.extend(getattr(fig, side, []) or [])
            # A data table's own copy of a linked graph's rows (WP-31 H2t).
            _tbl = getattr(fig, "_dash_table", None)
            if _tbl:
                models.append(_tbl[1])
            for m in models:
                src = (getattr(m, "data_source", None)
                       if _dash_has(m, "data_source")
                       else _dash_prop(m, "source"))
                if not isinstance(src, ColumnDataSource):
                    continue
                if id(src) in graph_ids or id(src) in agg_ids:
                    continue
                if _ROW_ID_COLUMN not in src.data:
                    continue
                if any(src is f for f in found):
                    continue
                found.append(src)
            if found:
                out[gname] = found
        return out

    def _linked_scatter_view(self, source, yvar, xvar, options, view):
        """The view a linked scatter with a missing plotted value draws
        through, or *view* unchanged.

        map_scatter drops a row with a missing x or y by drawing from a
        copy of its source; for a graph in link() that copy is outside the
        shared source whose selection IS the link, so a selection made in
        another linked graph never showed on the scatter, nor one made on
        it in the others (BUGS.md, measured 24sep2026 under node).  Here
        such a scatter draws from the shared source through a BooleanFilter
        of the rows with both values -- intersected with the view it
        already has (a layer's own if/in, a by() panel) -- which is
        registered, so the saved page's filter callback rebuilds it after a
        move as it rebuilds every view over that source.  A jittered
        scatter draws through the same view, its points columns of its own
        on the shared source (GlyphMapper._linked_jitter_columns).

        Args:
            source:  The source the layer would draw from.
            yvar:    Its y variable.
            xvar:    Its x variable.
            options: The layer's options.
            view:    The view it already has, or None.

        Returns:
            A CDSView, or *view*.
        """
        # Any link group's source (WP-31 H2l: one per group).
        if not getattr(source, "_dash_link_source", False):
            return view
        data = source.data
        if (xvar not in data or yvar not in data
                or _ROW_ID_COLUMN not in data):
            return view
        n = len(data[_ROW_ID_COLUMN])
        present = ~(pd.isna(pd.Series(list(data[xvar])))
                    | pd.isna(pd.Series(list(data[yvar])))).to_numpy()
        if len(present) != n or present.all():
            return view
        prev = getattr(view, "filter", None) if view is not None else None
        if prev is not None:
            prev_bools = getattr(prev, "booleans", None)
            if prev_bools is None or len(prev_bools) != n:
                # A view this cannot read (none is built today): left as
                # it was, the copy map_scatter draws.
                return view
            present = present & np.asarray(list(prev_bools), dtype=bool)
        mask = [bool(b) for b in present]
        ids = list(data[_ROW_ID_COLUMN])
        flt = BooleanFilter(booleans=mask)
        self._register_view_filter(
            source, flt, [int(i) for i, keep in zip(ids, mask) if keep])
        return CDSView(filter=flt)

    def _register_view_filter(self, source, bool_filter, member_ids) -> None:
        """Remember a CDSView's BooleanFilter and the rows it selects.

        A linked by() graph draws its panels as views over ONE shared source,
        with booleans sized to the unfiltered frame.  The filter callback
        replaces that source's data with fewer rows and never touched the
        booleans, so after any filter move each panel masked the wrong rows.

        Args:
            source:      The ColumnDataSource the view is over.
            bool_filter: The view's BooleanFilter.
            member_ids:  Row identities belonging to this view.
        """
        if not hasattr(self, "_view_filters"):
            self._view_filters = []
        self._view_filters.append((source, bool_filter, list(member_ids)))

    def _view_filter_args(self, ordered_sources: list) -> list:
        """Build the callback's ``view_filters`` argument.

        Args:
            ordered_sources: The sources passed as ``all_graph_sources``; a
                view is indexed against this list so the JS can find the rows
                its source kept.

        Returns:
            A list of ``{"filter": BooleanFilter, "src_index": int,
            "member_ids": [...]}``.
        """
        out = []
        for source, bool_filter, member_ids in getattr(self, "_view_filters",
                                                        []):
            try:
                idx = ordered_sources.index(source)
            except ValueError:
                continue
            out.append({"filter": bool_filter, "src_index": idx,
                        "member_ids": member_ids})
        return out

    def _kpi_qualifier_row_ids(self, kpi_def: dict) -> "list[int] | None":
        """Row identities a KPI's own if/in qualifier selects.

        Returns ``None`` when the KPI carries no qualifier, so the caller can
        tell "no restriction" from "a restriction that happens to be empty" --
        an empty list must blank the card, not show every row.

        Args:
            kpi_def: The KPI specification, with optional ``if_expr`` /
                ``in_expr`` keys.

        Returns:
            One integer per qualifying row, or None if unqualified.
        """
        if not (str(kpi_def.get("if_expr", "") or "").strip()
                or str(kpi_def.get("in_expr", "") or "").strip()
                or kpi_def.get("qual_col")):
            return None
        try:
            return self._row_ids_kept(self._apply_graph_filter(kpi_def))
        except (ValueError, KeyError, TypeError):
            # _apply_graph_filter already warns; a qualifier that cannot be
            # applied must not silently become "every row" in the browser
            # while the initial render used the full frame too.
            return None

    def _set_embed(self, plan):
        """Record the page plan (WP-29 P0.11) and number the page's rows.

        The m rows *plan* keeps are ranked 0..m-1 in the data's order:
        ``_page_labels[rank]`` is the observation's label in ``self.df``
        and ``_row_pos`` the inverse, so no ``__dash_row__`` shows where an
        excluded observation was.  S02's join-order ranks are re-indexed to
        page ranks (``_page_sort_keys``), since ``_dash_join_key`` reads a
        row id as a position."""
        self._embed = plan
        pos = np.flatnonzero(plan["rows"].to_numpy(dtype=bool))
        self._page_labels = list(self.df.index[pos])
        self._row_pos = {label: rank
                         for rank, label in enumerate(self._page_labels)}
        keys = getattr(self, "sort_keys", None)
        if isinstance(keys, dict) and keys:
            self._page_sort_keys = {
                col: pd.Series(np.asarray(sr.to_numpy(dtype=float))[pos])
                for col, sr in keys.items()}
        else:
            self._page_sort_keys = {}

    def _ensure_embed(self, graphs, kpis, link_names, filters_cfg):
        """The page plan (``_dash_embed_plan``), computed once per render
        (WP-29 P0.11); ``render()`` resets it."""
        if getattr(self, "_embed", None) is None:
            spec = dict(getattr(self, "master_spec", None) or {},
                        graphs=graphs, kpis=kpis)
            self._set_embed(_dash_embed_plan(
                spec, self.df, getattr(self, "qual_masks", None),
                link_names, filters_cfg,
                _dash_csv_wanted(spec.get("build_options", {}) or {})))
        return self._embed

    def _dash_page_column(self, name, values):
        """Give the page a column that is no variable of the data (WP-56
        56-07: the series ac, pac and xcorr read, a time-series
        operator's values): *values*, one a row of ``self.df`` in its
        order, under *name*.  The page keeps every row of it
        (``_dash_embed_frame``), so a function the filter callback runs
        reads it as it reads a variable.  A name the data hold is left."""
        if name in self.df.columns or len(values) != len(self.df):
            return
        self.df[name] = np.asarray(values, dtype=float)
        plan = getattr(self, "_embed", None)
        if isinstance(plan, dict) and isinstance(plan.get("need"), dict):
            plan["need"][str(name)] = pd.Series(True, index=self.df.index)

    def _row_rank_map(self):
        """``{label: row id}``: the page ranks once a plan is set, else
        positions in ``self.df`` (a renderer a test built no plan for)."""
        pos = getattr(self, "_row_pos", None)
        if pos is None:
            pos = {idx: i for i, idx in enumerate(self.df.index)}
        return pos

    def _row_ids_for(self, frame: "pd.DataFrame") -> "list[int]":
        """Each row's id on the page, aligned with *frame* (WP-29 P0.11).

        The id is the row's rank among the rows the page holds
        (``_set_embed``); with no plan, its position in ``self.df``.
        Every frame a source is built from is a slice of ``self.df``
        restricted to the page's rows, so every label is ranked.  There is
        no fallback: a row the page does not hold reaching a source is a
        leak, and is refused.

        Raises:
            ValueError: a label of *frame* is not a row the page holds.
        """
        pos = self._row_rank_map()
        out = []
        for idx in frame.index:
            r = pos.get(idx)
            if r is None:
                raise ValueError(
                    "dash: a row the page does not hold reached a source")
            out.append(int(r))
        return out

    def _row_ids_kept(self, frame: "pd.DataFrame") -> "list[int]":
        """The page ids of the rows of *frame* the page holds, dropping the
        others (WP-29 P0.11): member ids, qualifier ids and a layer's
        wanted set, which may name rows the page leaves out."""
        pos = self._row_rank_map()
        return [int(pos[idx]) for idx in frame.index if idx in pos]

    def _apply_graph_filter(
        self,
        graph_spec: dict,
    ) -> "pd.DataFrame":
        """Return a filtered copy of ``self.df`` based on per-graph if/in qualifiers.

        Security: ``if_expr`` is translated to a pandas query using a restricted
        engine.  Only column names (validated against ``self.df.columns``),
        numeric/string literals, comparison operators, and boolean connectives
        are allowed.  Any expression that fails to parse or contains disallowed
        constructs raises a ``ValueError`` and leaves the DataFrame unfiltered.

        A spec dash.ado writes names a qualifier column instead
        (``"qual_col"``), which Stata filled; its rows are selected with it
        and no text is translated (``_dash_qualified_frame``).

        Args:
            graph_spec: A single graph specification dict containing optional
                        ``"if_expr"`` and ``"in_expr"`` keys, or
                        ``"qual_col"``.

        Returns:
            A (possibly smaller) DataFrame.
        """
        return _dash_qualified_frame(
            self.df, graph_spec.get("if_expr", ""),
            graph_spec.get("in_expr", ""),
            qual=_dash_qual_mask(graph_spec,
                                 getattr(self, "qual_masks", None)))

    @staticmethod
    def _parse_filter_raw(raw: str) -> "list[dict]":
        """Parse ``build_options["filter"]``; see ``_dash_parse_filter_raw``,
        the one parser both render modes run."""
        return _dash_parse_filter_raw(raw)

    def _expand_by_groups(
        self,
        graph_spec: dict,
        base_df: "pd.DataFrame | None" = None,
    ) -> "list[tuple[str, pd.DataFrame]]":
        """Return a list of ``(facet_label, filtered_df)`` for ``by()`` groups.

        If no ``by()`` option is present, returns ``[("", df)]`` — a single
        group with an empty label so that callers can iterate uniformly.

        Args:
            graph_spec: A single graph specification dict.
            base_df:    Optional pre-filtered DataFrame (e.g. after if/in).
                        Defaults to ``self.df``.

        Returns:
            List of ``(label, DataFrame)`` tuples, one per facet group.
        """
        import re as _re  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)

        df = base_df if base_df is not None else self.df
        graph_opts = graph_spec.get("graph_options", {})
        by_raw = (graph_opts.get("by") or "").strip()
        if not by_raw:
            return [("", df)]
        # WP-54 TR-54.9a: a panel grid's panels, each on the whole frame.
        _pans = _dash_panel_grid(graph_opts)
        if _pans is not None:
            return _dash_panel_groups(df, _pans, self._limits["by_groups"])

        # One parser for both render modes; it rejects injection patterns
        # by returning an empty varlist, and names the sub-options dash
        # does not implement.
        varlist, by_cols_parsed, by_total_parsed, by_missing_parsed, _ = \
            _dash_parse_by(by_raw)

        by_vars = varlist.split()
        # Validate that all by-variables exist in the DataFrame
        valid_vars = [v for v in by_vars if v in df.columns]
        if not valid_vars:
            return [("", df)]

        # Honour both the parsed suboptions and any separate graph_options keys
        # (separate keys take precedence for backwards compatibility with tests
        # that set by_total / by_missing directly).
        by_total = (
            by_total_parsed
            or graph_opts.get("by_total", "0") == "1"
        )
        by_missing = (
            by_missing_parsed
            or graph_opts.get("by_missing", "0") == "1"
        )

        work_df = df.copy()
        if not by_missing:
            work_df = _dash_by_nonmissing(work_df, valid_vars)

        _gname = (graph_opts.get("name") or graph_spec.get("name") or "")
        # A Total panel whose qualifiers are its own (_dash_total_spec) can
        # hold rows when no group does.
        _t_own = by_total and _dash_total_spec(graph_spec) is not graph_spec
        if work_df.empty and not _t_own:
            # All facet-key values are missing (by_missing=False) — return an
            # empty-DataFrame group so callers create a zero-row source rather
            # than falling back to the full original dataset.
            return [("", work_df.copy())]

        groups: list[tuple[str, pd.DataFrame]] = []
        # The by_groups limit is applied where the groups are made, in the
        # helper both render modes share.
        for key, group_df in (() if work_df.empty else _dash_by_groups(
                work_df, valid_vars, by_missing,
                self._limits["by_groups"], _gname)):
            # A panel twoway leaves out is left out (_dash_by_panel_dropped).
            if _dash_by_panel_dropped(group_df, self.df,
                                      graph_spec.get("plots", []),
                                      getattr(self, "qual_masks", None),
                                      _gname):
                continue
            label = self._facet_label(
                valid_vars, key, _dash_by_subtitle_format(
                    graph_opts.get("by", "")))
            _gcopy = group_df.copy()
            # A real group, even one whose label is "" (WP-31 D10, D-36.h:
            # a one-panel by() with an empty value label keeps its chrome),
            # never the no-faceting sentinel ("", df).
            _gcopy.attrs["_dash_by_group"] = True
            groups.append((label, _gcopy))

        # by(, total)'s Total panel -- the rows of every group, those whose
        # by() value is missing only under missing (bygraph_g.class runs it
        # with the groups' missvar) -- is one more panel, answered as the
        # groups are: measured 24sep2026, `lfit mpg weight if _n==1,
        # by(foreign, total)' leaves it out after regress's note and
        # "insufficient observations", and says "nothing to graph", r(198)
        # (test_parser.cscript P1A-84).  dash drew it whatever it held.
        # Its qualifiers are evaluated in the data's order, where the
        # groups' are evaluated sorted on the by() variables, as twoway
        # evaluates each (_dash_total_spec; QS-16..).
        if by_total:
            t_spec = _dash_total_spec(graph_spec)
            t_df = work_df
            if t_spec is not graph_spec:
                t_df = self._apply_graph_filter(t_spec)
                if not by_missing:
                    t_df = _dash_by_nonmissing(t_df, valid_vars)
            if not t_df.empty and not _dash_by_panel_dropped(
                    t_df, self.df, t_spec.get("plots", []),
                    getattr(self, "qual_masks", None), _gname):
                t_df = t_df.copy()
                t_df.attrs["_dash_total"] = True
                groups.append(("Total", t_df))
        if groups and any(
                isinstance(p, dict)
                and p.get("type") in ("contour", "contourline")
                for p in graph_spec.get("plots", []) or []):
            # WP-41 BY-28: twoway cuts every panel's contour at its first
            # panel's cuts; the first drawn panel is groups[0] (the Total
            # panel only when it is alone, with its own qualifiers).  A
            # graph with no contour layer has nothing to share; the
            # readers take {} for it.
            _p0 = groups[0][1]
            self._facet_zranges[_gname] = _dash_by_contour_zranges(
                _p0, self.df,
                (_dash_total_spec(graph_spec) if _p0.attrs.get("_dash_total")
                 else graph_spec).get("plots", []),
                getattr(self, "qual_masks", None),
                getattr(getattr(self, "mapper", None), "date_vars", None))
            self._facet_zcuts[_gname] = _dash_by_contour_gen_cuts(
                graph_spec.get("plots", []))
        if not groups:
            # Every panel left out: twoway says "nothing to graph", r(198),
            # which dash.ado gives when it registers the graph; a spec that
            # reaches here draws one empty panel and says so.
            warnings.warn(f"dash: graph {_gname!r}: nothing to graph.",
                          UserWarning, stacklevel=2)
            return [("", work_df.iloc[0:0].copy())]

        # Defensive fallback: if the groupby loop produced no groups (should
        # not happen given the dropna / by_missing logic above), return an
        # empty-row group rather than the original full dataset.
        return groups if groups else [("", work_df.copy())]

    def _facet_label(self, by_vars: list[str], key,
                     subtitle_format: str = "") -> str:
        """Build a human-readable label for one facet group key.

        Uses Stata value labels when available.

        Args:
            by_vars: List of by-variable names.
            key:     Group key — scalar for single var, tuple for multiple.

        Returns:
            A display string like ``"Domestic"`` or ``"Domestic, 3"``.
        """
        return _dash_facet_label(
            by_vars, key, self.value_label_names, self.value_labels,
            getattr(self, "date_vars", {}),
            getattr(self, "numeric_formats", {}),
            _dash_stata_date_text,
            formats=getattr(self, "formats", {}),
            dp=getattr(self, "dp", "period"),
            subtitle_format=subtitle_format)

    # ------------------------------------------------------------------
    # Figure construction helpers
    # ------------------------------------------------------------------

    # The module-level sets, so the generated server app keys its legend the
    # same way.  Kept as class attributes because callers and tests name
    # them here.
    _FIT_TYPES = _DASH_FIT_TYPES
    _CI_TYPES = _DASH_CI_TYPES

    def _rebuild_legend(self, fig, plot_renderers: list, graph_opts: dict
                        ) -> None:
        """Stata's legend keys, Stata's rule for drawing one, and every
        legend() sub-option -- through ``_dash_apply_legend``, which the
        generated server app runs as well."""
        _dash_apply_legend(
            fig, plot_renderers, graph_opts.get("legend", ""),
            getattr(self, "variable_labels", {}),
            getattr(self, "default_level", _DEFAULT_LEVEL),
            _dash_scheme_chrome(self.scheme),
            getattr(self, "_reported_subopts", None),
            graph_opts.get("name", ""), pcycle=_dash_pcycle(graph_opts))

    def _resolve_aspect_ratio(self, graph_opts: dict) -> "float | None":
        """Return Bokeh's width/height ratio for this figure.

        Stata expresses proportions three ways and dash honoured none of
        them.  Note the inversion: **Stata's aspectratio() is
        height/width**, and Bokeh's ``aspect_ratio`` is **width/height**.
        dash passed the value straight through, so every request came out
        upside down -- ``aspectratio(0.5)`` asks for a plot region half as
        tall as it is wide, and dash drew one twice as tall as it is wide.
        Measured on a 600x600 export: ``aspectratio(0.25)`` yields a plot
        region 542x152, i.e. h/w = 0.28.

        Args:
            graph_opts: The graph's options.

        Returns:
            A width/height ratio, or None to leave Bokeh's default.
        """
        # The options, through the helper the generated app runs as well.
        sx = getattr(self.scheme, "graphsize_x", None)
        sy = getattr(self.scheme, "graphsize_y", None)
        ar = _dash_figure_aspect(graph_opts, sx, sy)
        if ar is not None:
            return ar
        if sx and sy:
            return float(sx) / float(sy)
        return None

    def _figure_date_kind(
        self, plots: list, key: str, fallback: str, axis_no: int = 1,
    ) -> "str | None":
        """Return the date kind of the variable on one axis, or None.

        Every plot on the figure has to agree: a graph overlaying a date
        series and a numeric one cannot have a date axis, and silently
        picking the first plot's answer would misplace the other.

        Args:
            plots:    The figure's plot specs.
            key:      ``"xvar"`` or ``"yvar"``.
            fallback: The variable to use when a plot does not name one.

        Returns:
            The date kind, or ``None``.
        """
        return _dash_figure_date_kind(plots, key, fallback,
                                      getattr(self, "date_vars", None),
                                      axis_no)

    def _scheme_for(self, name: str, context: str) -> "SchemeParser":
        """The build's SchemeParser for *name*, parsed once per build.

        ``resolve_or_fallback`` on the first request for a name; the same
        object on every later one, so a scheme named by the build and by a
        graph (or by fifty graphs) is read once and its notes print once,
        as twoway prints them once.  The cache is the renderer's, so a
        second build says them again.  A parser is never mutated after it
        is built -- _make_figure swaps whole objects in and out -- so
        sharing one is safe.
        """
        key = str(name or "")
        cache = self.__dict__.setdefault("_schemes", {})
        sch = cache.get(key)
        if sch is None:
            sch = SchemeParser.resolve_or_fallback(
                key, context, ado_dirs=getattr(self, "_scheme_dirs", ()))
            emb = getattr(self, "_style_rows_emb", None)
            if emb:
                sch.__dict__["_embedded_style_rows"] = emb
            _dash_apply_stata_props(
                sch, (getattr(self, "_stata_props_emb", None) or {}).get(key))
            cache[key] = sch
        return sch

    def _make_figure(
        self,
        graph_spec: dict,
        source: ColumnDataSource,
        facet_view: "Optional[Any]" = None,  # noqa: F821  # a string annotation; the name is never evaluated (S60 baseline)
        rescale: frozenset = frozenset(),
    ) -> Any:
        """Build and return a fully-configured Bokeh Figure for one graph spec.

        Args:
            graph_spec: Parsed specification dict for one graph (output of
                        dash_parse.mata).  Contains "plots" and "graph_options".
            source:     The ColumnDataSource assigned to this figure.

        Returns:
            A Bokeh Figure with all glyphs and graph-level options applied.
        """
        graph_opts = graph_spec.get("graph_options", {})
        plots = graph_spec.get("plots", [])  # noqa: F841  # kept as written (S60 baseline: no behaviour change in a lint pass)

        # A graph-level scheme() was parsed, escaped into graph_options and
        # then never read, so `dash scatter ..., scheme(economist)' drew the
        # build's scheme and returned rc 0.  Swap it in for the duration of
        # this figure -- both here and on the mapper, which is what colours
        # the glyphs.
        _gscheme = str(graph_opts.get("scheme", "") or "").strip()
        _want = self.scheme
        if _gscheme:
            _want = self._scheme_for(
                _dash_scheme_choice(_gscheme, "graph",
                                    getattr(self, "_scheme_dirs", ())),
                f"graph {graph_opts.get('name', '') or '(unnamed)'}")
        # WP-31 E11 (D29): the figure's own size reference, min(xsize,
        # ysize), through a copy of the scheme drawn at it.
        _want = _dash_scheme_at_ref(
            _want, _dash_ref_in(graph_opts,
                                getattr(_want, "graphsize_x", None),
                                getattr(_want, "graphsize_y", None)),
            self.__dict__.setdefault("_ref_schemes", {}))
        if _want is not self.scheme:
            _saved_scheme, _saved_mapper = self.scheme, self.mapper.scheme
            self.scheme = _want
            self.mapper.scheme = self.scheme
            # D80 batch 18: the figure's notes in twoway's order.
            _dash_note_hold()
            try:
                return self._make_figure_body(graph_spec, source, facet_view,
                                              rescale)
            finally:
                _dash_note_release(graph_spec)
                self.scheme, self.mapper.scheme = _saved_scheme, _saved_mapper
                # WP-29 P0.16: no figure, render or exception inherits a
                # layer's colour rows.
                self.mapper.colorvar_domain = None
                self.mapper.colorvar_rows = None
        # D80 batch 18: the figure's notes in twoway's order.
        _dash_note_hold()
        try:
            return self._make_figure_body(graph_spec, source, facet_view,
                                          rescale)
        finally:
            _dash_note_release(graph_spec)
            self.mapper.colorvar_domain = None
            self.mapper.colorvar_rows = None

    def _make_figure_body(
        self,
        graph_spec: dict,
        source: ColumnDataSource,
        facet_view: "Optional[Any]" = None,  # noqa: F821  # a string annotation; the name is never evaluated (S60 baseline)
        rescale: frozenset = frozenset(),
    ) -> Any:
        """The body of :meth:`_make_figure`, run under the graph's scheme.
        *rescale*: the letters a by() panel draws on its own scale
        (``_dash_by_rescale``)."""
        graph_opts = graph_spec.get("graph_options", {})
        # WP-44 AX-14/AX-8: the axis options' style names, read once.
        graph_opts = _dash_axis_styles_expand(graph_opts, self.scheme)
        plots = graph_spec.get("plots", [])

        # Determine axis variables from the first plot layer
        xvar = plots[0].get("xvar", "") if plots else ""
        yvar = plots[0].get("yvar", "") if plots else ""
        # The variables the axes are drawn, named and formatted by: a
        # univariate first layer's variable is on x (WP-29 P0.8).
        _xa, _ya = _dash_axis_vars(plots)
        # WP-30 P1.23a: each second axis is decided by its own layers.
        _xa2, _ya2 = _dash_axis_vars(plots, axis_no=2)

        # xtitle()/ytitle() first, else Stata's own default, through the
        # helper the generated app runs as well.  Canvas text, NOT html:
        # Bokeh draws a figure title and axis labels as glyphs, so escaping
        # made title("R&D spend") display as "R&amp;D spend".
        _seen = getattr(self, "_reported_subopts", None)
        _gkey = graph_opts.get("name", "")
        # zlabel()/ztitle()/zscale() (GAPS2 X2): read once per figure, so
        # _apply_colorvar can draw them on this graph's colour key; reset
        # after the layer loop so they never leak onto the next figure's
        # key (self.mapper is shared across every figure of a render).
        self.mapper.z_options = {k: graph_opts.get(k, "")
                                 for k in ("zlabel", "ztitle", "zscale",
                                           "clegend", "plegend", "ztick",
                                           "zmlabel", "zmtick")}
        self.mapper.z_context = (_seen, _gkey)
        self.mapper._set_graph_n_obs(graph_spec)
        # WP-55 D118: each page row's place in the data, for a layer whose
        # stored points are one an observation (_dash_cmd_points_layer).
        if getattr(self, "_dash_row_places", None) is None:
            self._dash_row_places = (
                {r: i for i, r in self._row_rank_map().items()}, len(self.df))
        self.mapper._dash_row_places = self._dash_row_places
        self.mapper._dash_page_column = self._dash_page_column
        # WP-47 DG-7: the layers the build's rows leave empty are marked for
        # their titles and keys (and only they: no mark survives a figure).
        _dash_mark_empty_layers(plots, self.df, self.qual_masks, graph_spec)
        x_label, y_label = _dash_axis_labels(plots, graph_opts,
                                             self.variable_labels, _seen, _gkey)

        # The rows this figure draws, not the dataset's (WP-36 DG-14).
        n_rows = _dash_drawn_rows(source, facet_view,
                                  _dash_row_id(self.master_spec))
        backend = "webgl" if n_rows > _WEBGL_THRESHOLD else "canvas"

        # Figure proportions.  Precedence, documented in dash.sthlp:
        #   1. xsize()/ysize()  2. aspectratio()  3. the scheme's graphsize
        # Nothing set any of these before: every figure was emitted with
        # sizing_mode="stretch_width" and Bokeh's default height, so there was
        # no way at all -- option, scheme or data -- to influence proportions.
        aspect_ratio = self._resolve_aspect_ratio(graph_opts)

        # Log scale and reverse options.
        # Determine axis types BEFORE creating the figure so that we only ever
        # call bokeh_figure() once.  Previously, log scale caused a second
        # bokeh_figure() call that discarded all styling applied after the first
        # call (scheme, bgcolor, plotbgcolor, plotregion, graphregion).
        _xsc = _dash_scale_spec(graph_opts.get("xscale", ""), "xscale",
                                _seen, _gkey)
        _ysc = _dash_scale_spec(graph_opts.get("yscale", ""), "yscale",
                                _seen, _gkey)
        _xs_log, _xs_rev = _xsc["log"], _xsc["reverse"]
        _ys_log, _ys_rev = _ysc["log"], _ysc["reverse"]

        fig_kwargs = dict(
            title=_parse_textbox_opt(graph_opts.get("title", ""))[0],
            x_axis_label=x_label,
            y_axis_label=y_label,
            output_backend=backend,
            # WP-45 VF-4 (DECISIONS A-1): the width fills the cell at
            # twoway's shape, with no height band; xsize()/ysize() fix
            # the box after the build (_dash_apply_figure_size).
            sizing_mode="stretch_width",
            # The one tool list, which the generated app passes too.
            tools=_DASH_FIGURE_TOOLS,
            # WP-45 GW-6: no border of Bokeh's own (its 5 px minimum on
            # every side), so the scheme's graph margin round the figure
            # and each side's axis and title room are the whole border,
            # as twoway draws the plot region its margin in from the
            # graph's edge on a side with no axis text.
            min_border=0,
        )
        if aspect_ratio is not None:
            fig_kwargs["aspect_ratio"] = aspect_ratio
        # Axis type is decided ONCE, before the single bokeh_figure() call.
        # Commit c3941de fixed a bug caused by re-creating a figure to change
        # its axis type; do not reintroduce it.
        _x_date = self._figure_date_kind(plots, "xvar", _xa)
        _y_date = self._figure_date_kind(plots, "yvar", _ya)
        _x2_date = self._figure_date_kind(plots, "xvar", _xa2, axis_no=2)
        _y2_date = self._figure_date_kind(plots, "yvar", _ya2, axis_no=2)

        # WP-44 AX-18: a log date axis is a numeric log axis in the
        # variable's units, labelled with its dates.
        _x_date = _dash_log_date(_x_date, _xs_log)[0]
        _y_date = _dash_log_date(_y_date, _ys_log)[0]

        if _x_date:
            fig_kwargs["x_axis_type"] = "datetime"
        elif _xs_log:
            fig_kwargs["x_axis_type"] = "log"
        if _y_date:
            fig_kwargs["y_axis_type"] = "datetime"
        elif _ys_log:
            fig_kwargs["y_axis_type"] = "log"

        fig = bokeh_figure(**fig_kwargs)
        # WP-31 K6: the figure's host is named from its graph.
        _dash_name_figure(fig, graph_opts, plots)
        # WP-34 AX-3: the graph's Stata table, stamped before its layers so its colour keys read it (A-16).
        _t = getattr(self.mapper, "_dash_stata_ticks", None)
        if _DASH_STATA_ORACLE.get("on") and isinstance(_t, list):
            _t = self.__dict__.setdefault("_dash_stata_tables", {}) \
                .setdefault(_gkey or id(graph_spec), list(_t))
        fig._dash_stata_ticks = _t
        # WP-30 P1.3a: twoway's plot-region margin and the scheme's tick
        # counts, for the finisher (Python attributes, never serialised).
        # S3 batch 10: the legend's keys' texts from the page's variable
        # labels, carried with the options (ruled 21nov2026).
        _mlabels = getattr(self, "variable_labels", {})
        _mlevel = getattr(self, "default_level", _DEFAULT_LEVEL)
        fig._dash_margin = _dash_plot_margin(self.scheme, graph_opts,
                                             plots=plots,
                                             var_labels=_mlabels,
                                             level=_mlevel)
        fig._dash_margin_args = (self.scheme, graph_opts, plots, _mlabels,
                                 _mlevel)
        fig._dash_numticks = _dash_by_numticks(self.scheme, graph_opts,
                                               plots=plots)
        fig._dash_by_graph = bool(str((graph_opts or {}).get("by", "") or "").strip())
        # The axes' date kinds, for the axis options below: a number given
        # for a date axis is a Stata date in the variable's unit.
        _dash_mark_date_axes(fig, _x_date, _y_date, _x2_date, _y2_date)

        # Each tick in the axis variable's own date format, as twoway
        # labels it (%tm's 2001m1, GAPS2 E3).  An explicit xlabel()/
        # ylabel() tick list still wins -- it is applied later.
        for _axis, _kind, _avar in ((fig.xaxis, _x_date, _xa),
                                    (fig.yaxis, _y_date, _ya)):
            if _kind:
                _axis.formatter = _dash_date_axis_formatter(
                    _dash_date_fmt(getattr(self, "formats", {}).get(_avar),
                                   _kind),
                    "", getattr(self, "_fmt_models", None))

        # Apply scheme defaults (before explicit graph options so they take precedence)
        self.scheme.apply_to_figure(fig)
        # title(), xtitle()/ytitle() sub-options, after the scheme so the
        # user's size() and color() win; the rest named.
        _dash_figure_title(fig, graph_opts, _seen, _gkey)
        _dash_style_axis_titles(fig, graph_opts, _seen, _gkey)

        # plotregion(), graphregion(), bgcolor() and plotbgcolor(): one
        # reader for both modes (WP-30 P1.20a); bgcolor() is the canvas
        # under the graph region, as twoway paints it (IR-2).
        _dash_apply_regions(fig, graph_opts, self.scheme, _seen, _gkey)

        # Secondary axes (yaxis(2) / xaxis(2)), through the helper the
        # generated app runs as well -- it used to build no second axis.
        # From the ACTIVE view, not self.df: a graph-level if/in qualifier
        # already narrowed the source, so a right-hand axis computed from
        # the full frame spanned data the graph does not show.
        _has_y2, _has_x2 = _dash_add_secondary_axes(
            fig, plots, graph_opts, _source_frame(source, self.df),
            _seen, _gkey, self.variable_labels, self.scheme,
            date_axes={nm: (v, _dash_date_fmt(
                getattr(self, "formats", {}).get(v), k))
                for nm, v, k in (("y2", _ya2, _y2_date),
                                 ("x2", _xa2, _x2_date)) if k}
            # WP-31 C10e: axes 3-9 of dates too.
            | _dash_extra_date_axes(plots, getattr(self, "date_vars", None),
                                    getattr(self, "formats", {}), 3),
            fmt_cache=getattr(self, "_fmt_models", None))

        # xscale(range())/yscale(range()) and reverse, through the helper
        # the generated app runs as well: it read xrange/yrange keys
        # dash.ado never writes, so a served range() was dropped.
        _dash_apply_scale_ranges(fig, _xsc, _ysc, _source_frame(source, self.df),
                                 xvar, yvar, rescale=rescale,
                                 own_range=_dash_panel_own_range(graph_opts))

        # xline()/yline(), through the helper the generated app runs as well.
        _dash_reference_lines(fig, graph_opts, _seen, _gkey, self.scheme)

        # note(), caption(), subtitle(), through the helper the generated
        # app runs as well, at the scheme's text-box sizes and colours.
        _dash_text_annotations(fig, graph_opts, _seen, _gkey, self.scheme)
        # t1title() .. r2title() (WP-31 D2), the helper the generated app
        # runs as well.
        _dash_edge_titles(fig, graph_opts, _seen, _gkey, self.scheme)
        # text() and ttext() (WP-30 P1.10): data-unit Labels, after the
        # reference lines and the text boxes in both modes, counted over
        # the render against the added_text limit.
        _dash_added_text(fig, graph_opts, self.scheme, _seen, _gkey,
                         self.__dict__.setdefault("_dash_at_budget",
                                                  {"n": 0}),
                         getattr(self, "limits", None))

        # xlabel()/ylabel(), xtick()/ytick(): Stata's full grammar, through
        # the helper the generated app runs as well.  Its own parser read a
        # bare numlist and angle() and nothing else.
        _dash_apply_axis_options(fig, graph_opts, _xa, _ya,
                                 _source_frame(source, self.df),
                                 getattr(self, "numeric_formats", {}),
                                 _seen, _gkey,
                                 grid_color=self.scheme.grid_color,
                                 value_labels=self.value_labels,
                                 value_label_names=self.value_label_names,
                                 fmt_cache=getattr(self, "_fmt_models", None),
                                 plots=plots,
                                 date_vars=getattr(self, "date_vars", {}) or {},
                                 formats=getattr(self, "formats", {}) or {})

        # Plot categories that use non-standard JSON variable keys.  Defined
        # at module level so the generated server app shares them rather than
        # carrying its own copy, which is how the two drifted before.
        _RANGE_TYPES = _DASH_RANGE_TYPES
        _UNIVARIATE_TYPES = _DASH_UNIVARIATE_TYPES
        _PC_TYPES = _DASH_PC_TYPES

        # Add glyphs for each plot layer.  Each draws in the p# twoway
        # numbers it with, a ci fit counting as two plots
        # (_dash_plot_style_indices); pi stays the layer's own number.
        _pstyle_idx = _dash_plot_style_indices(plots,
                                               _dash_pcycle(graph_opts))
        if not plots:
            # A graph with no plot (bare dash, as bare twoway draws one):
            # an annotation drawing nothing keeps Bokeh's MISSING_RENDERERS
            # warning out of Stata's output -- twoway draws it in silence.
            from bokeh.models import BoxAnnotation
            fig.add_layout(BoxAnnotation(visible=False,
                                         name="dash_empty_graph"))
            # ... and no axis: twoway draws none (WP-35 plot:PT-4).
            _dash_hide_empty_axes(fig)
        # D80 batch 7: a twoway plot's notes are its own, once a plot; the
        # later y of a plot of several (dash.ado's seg_y) are that plot.
        _note_seg = 0
        for pi, plot in enumerate(plots):
            _note_seg += 0 if plot.get("seg_y") else 1
            # D80 batch 14: and the y within it, which a stylelist
            # option's notes are keyed by.
            _dash_note_place(plot=_note_seg, folds=_dash_note_folds(
                plot.get("options") or {}), y=plot.get("seg_y") or 1)
            ptype = plot.get("type", "scatter")
            pxvar = plot.get("xvar", xvar)
            popts = plot.get("options", {})

            # A qualifier written on THIS layer applies to THIS layer only.
            #   dash (scatter y x) (scatter y x if foreign)
            # Previously only the first layer's if_expr was read, and it was
            # promoted to the graph and applied to every layer -- so the
            # qualifier above either filtered both layers or neither.
            # tsline/tsrline need a time variable.  Without one the x column
            # name is "", which surfaced deep inside Bokeh as a bare KeyError
            # reported to the user as r(7102) with an empty message.
            if ptype.lower() in ("tsline", "tsrline") and not str(pxvar).strip():
                # dash.ado writes the tsset time variable as the x, as twoway
                # draws it; a spec without one did not come from dash.ado.
                raise ValueError(
                    "dash: %s needs a time variable but none was given and the "
                    "data are not tsset. tsset the data first, as twoway %s "
                    "requires." % (ptype, ptype)
                )

            _p_if = (plot.get("if_expr") or "").strip()
            _p_in = (plot.get("in_expr") or "").strip()
            _g_if = (graph_spec.get("if_expr") or "").strip()
            _g_in = (graph_spec.get("in_expr") or "").strip()
            # A spec dash.ado writes names the column Stata filled instead:
            # identical qualifiers share one, so the names compare as the
            # texts did.
            _p_qc = str(plot.get("qual_col") or "")
            _g_qc = str(graph_spec.get("qual_col") or "")
            source_for_plot = source
            _plot_view = facet_view
            _layer_rows = None
            # twoway draws every point of `scatteri 1 2 3 4 if foreign == 2'
            # and every point of a function whatever its if or in (measured
            # 24sep2026 from the serset each draws): the literal family
            # draws from its own values, which a qualifier does not reach.
            # Its layers take no view, and a dashboard with no data made
            # this say the qualifier "could not be applied".
            if ptype.lower() not in _DASH_LITERAL_TYPES and (
                    (_p_if and _p_if != _g_if) or (_p_in and _p_in != _g_in)
                    or (_p_qc and _p_qc != _g_qc)):
                try:
                    # _apply_graph_filter filters self.df, so restrict to the
                    # rows this source actually carries afterwards -- a faceted
                    # or already-qualified source is a subset of self.df.
                    _pdf = self._apply_graph_filter(
                        {"if_expr": _p_if, "in_expr": _p_in,
                         "qual_col": _p_qc}
                    )
                    # A CDSView over the source the graph already draws from,
                    # NOT a ColumnDataSource of its own.  A layer on a private
                    # source is outside link() -- measured on link(_all) with
                    # two graphs, the qualified layer had its own source while
                    # the other two shared one -- and outside the filter
                    # callback, which only ever touches the sources it was
                    # given.  Every source carries __dash_row__, the row's
                    # rank among the page's rows (WP-29 P0.11), so the mask
                    # is by identity and holds however short or reordered
                    # the source is.
                    _ids = list(source.data.get(_ROW_ID_COLUMN, []))
                    if not _ids:
                        raise ValueError("source carries no row identity")
                    _wanted = set(self._row_ids_kept(_pdf))
                    _mask = [bool(r in _wanted) for r in _ids]
                    # Intersect with a view already on this layer -- a facet
                    # panel, or a linked graph's own qualifier -- rather than
                    # replacing it and losing that restriction.
                    _prev = (getattr(facet_view, "filter", None)
                             if facet_view is not None else None)
                    _prev_bools = getattr(_prev, "booleans", None)
                    if _prev_bools is not None and len(_prev_bools) == len(_mask):
                        _mask = [bool(a and b)
                                 for a, b in zip(_prev_bools, _mask)]
                    _layer_rows = int(sum(_mask))
                    _pf = BooleanFilter(booleans=_mask)
                    _plot_view = CDSView(filter=_pf)
                    # WP-29 P0.15: register the source's row ids the mask
                    # keeps -- the layer's qualifier AND the panel's or
                    # linked graph's view -- never every row the layer's
                    # qualifier selects in the whole dataset, or the filter
                    # callback rebuilds the view with the other panel's rows.
                    self._register_view_filter(
                        source, _pf,
                        [int(r) for r, keep in zip(_ids, _mask) if keep])
                except Exception as _pexc:          # never lose the layer
                    warnings.warn(
                        f"dash: per-plot qualifier on layer {pi + 1} could not "
                        f"be applied ({_pexc}); the layer is drawn unfiltered.",
                        stacklevel=2,
                    )

            # WP-29 P0.16: the layer's colour rows -- the rows its view
            # selects (its own if/in AND its panel's or linked graph's),
            # read before map_scatter's missing x/y mask, since twoway
            # counts a row whose y or x is missing.  Set for every layer,
            # so none inherits another's; _make_figure resets it.
            _cv_mask = None
            if _plot_view is not None and str(
                    popts.get("colorvar") or "").strip():
                _cv_mask = self.mapper._view_mask(
                    _plot_view,
                    len(next(iter(source_for_plot.data.values()), [])))
            self.mapper.colorvar_domain = _dash_colorvar_domain(
                source_for_plot.data, popts, _cv_mask,
                where=f"graph {graph_opts.get('name', '') or '(unnamed)'} "
                      f"plot {pi + 1}")
            self.mapper.colorvar_rows = ({
                "ids": _dash_colorvar_domain_ids(source_for_plot.data,
                                                 _cv_mask),
                "graph": None} if str(popts.get("colorvar") or "").strip()
                else None)
            self.mapper.colorvar_type = str(ptype or "").lower()

            # Snapshot renderer list so new glyphs can be identified -- and
            # the annotations, so a yaxis(2) layer's labels and arrowheads
            # go on the second axis with it.
            _r_before = len(fig.renderers)
            _c_before = len(fig.center)
            if pi == 0:
                _plot_renderers: list = []
            # The variables a frozen layer is computed from (WP-29 P0.17).
            _frozen_vars = None

            # A joining layer's join key: sort(varlist)'s rank, read by row
            # (_dash_join_key); None draws in the data's order, or x's under
            # sort (GlyphMapper._join_order).
            # The ranks re-indexed to the page's rows (WP-29 P0.11): a row
            # id is a rank among them, which _dash_join_key reads as a
            # position.
            _jo = (_dash_join_key(source_for_plot,
                                  getattr(self, "_page_sort_keys", None) or {},
                                  _dash_sort_col_of(plot, self.master_spec))
                   if ptype.lower() in _DASH_JOIN_TYPES
                   or ptype.lower() in _DASH_ORDER_TYPES else None)

            if ptype.lower() == "scatteri":
                # An immediate list, one record per point -- [y, x] or
                # [y, x, "label", clock] -- no shared source variable needed.
                self.mapper.map_scatteri(fig, plot.get("values", []), popts, color_idx=_pstyle_idx[pi])
            elif ptype.lower() == "pci":
                # An immediate list too, one record per segment, as
                # pcarrowi's: `pci 20 3000 30 4000' is [[20,3000,30,4000]].
                # The map_pci this replaced (deleted by WP-26) delegated to
                # map_pcspike, which wants variable names, so nothing was
                # ever drawn.
                self.mapper.map_pci_literal(fig, plot.get("values", []),
                                            popts, color_idx=_pstyle_idx[pi])
            elif ptype.lower() == "pcarrowi":
                # pcarrow's immediate form (WP-22): one record per arrow,
                # [y1, x1, y2, x2] with an optional label and clock position.
                self.mapper.map_pcarrowi(fig, plot.get("values", []),
                                         popts, color_idx=_pstyle_idx[pi])
            elif ptype.lower() in _PC_TYPES:
                py1var = plot.get("y1var", "")
                px1var = plot.get("x1var", "")
                py2var = plot.get("y2var", "")
                px2var = plot.get("x2var", "")
                self._add_pc_glyph(fig, source_for_plot, ptype, py1var, px1var, py2var, px2var, popts,
                                   view=_plot_view, color_idx=_pstyle_idx[pi],
                                   order=_jo)
            elif ptype.lower() in _DASH_CONTOUR_TYPES:
                # WP-31 B4b: contour and contourline, z cut over the
                # (x, y) plane; frozen on the saved page (grid kind)
                # until its twin lands (section 29).
                pzvar = plot.get("zvar", "")
                _frozen_vars = [pzvar, plot.get("yvar", ""), pxvar]
                self._add_glyph(fig, source_for_plot, ptype,
                                plot.get("yvar", ""), pxvar, popts,
                                view=_plot_view, color_idx=_pstyle_idx[pi],
                                zvar=pzvar)
            elif ptype.lower() in _DASH_RANGEPT_TYPES:
                # WP-31 B1: rpcap and rpspike, a range with its marker
                # at yvar (y3); tested before _RANGE_TYPES, so yvar1 is
                # never read by the plain range branch for them.
                self._add_glyph(fig, source_for_plot, ptype,
                                plot.get("yvar1", ""), pxvar, popts,
                                y2var=plot.get("yvar2", ""), view=_plot_view,
                                color_idx=_pstyle_idx[pi],
                                y3var=plot.get("yvar", ""))
            elif ptype.lower() in _RANGE_TYPES:
                py1var = plot.get("yvar1", "")
                py2var = plot.get("yvar2", "")
                self._add_glyph(fig, source_for_plot, ptype, py1var, pxvar, popts,
                                y2var=py2var, view=_plot_view, color_idx=_pstyle_idx[pi],
                                order=_jo)
            elif ptype.lower() in _UNIVARIATE_TYPES:
                pyvar = (plot.get("yvar", "") or plot.get("var", "")
                         or yvar)
                _frozen_vars = [pyvar]
                self._add_glyph(fig, source_for_plot, ptype, pyvar, pxvar, popts,
                                view=_plot_view, color_idx=_pstyle_idx[pi])
            elif ptype.lower() == "function":
                pexpr = plot.get("expr", "")
                # Stata's documented defaults for twoway function:
                # range(0 1) when range() is absent, and n(300).
                # (twoway_function.sthlp: "If range() is not specified,
                # range(0 1) is assumed.")
                _fn_range, _fn_n = _dash_function_args(popts)
                # The points Stata computed, when the spec carries them
                # (WP-29 P0.6); the expression is then never evaluated.
                self.mapper.map_function(fig, pexpr, _fn_range, _fn_n, popts,
                                         color_idx=_pstyle_idx[pi],
                                         points=plot.get("points"))
            else:
                pyvar = plot.get("yvar", yvar)
                _frozen_vars = [pyvar, pxvar]
                _mk_view = None
                if ptype.lower() == "scatter":
                    _plot_view = self._linked_scatter_view(
                        source_for_plot, pyvar, pxvar, popts, _plot_view)
                elif ptype.lower() == "connected":
                    # A connected layer's markers take the linked view a
                    # scatter takes -- a scatter given connect() is one --
                    # and its line keeps the layer's view, so cmissing(n)
                    # rows still break it (WP-30 P1.8a).
                    _mk_view = self._linked_scatter_view(
                        source_for_plot, pyvar, pxvar, popts, _plot_view)
                    if _mk_view is _plot_view:
                        _mk_view = None
                self._add_glyph(fig, source_for_plot, ptype, pyvar, pxvar, popts,
                                view=_plot_view, color_idx=_pstyle_idx[pi],
                                order=_jo, marker_view=_mk_view)

            _layer_renderers = list(fig.renderers[_r_before:])
            _plot_renderers.append((plot, _layer_renderers))
            # colorlevels()/colorcuts(): the layer's relevel plan.
            _dash_cvar_bins_layer(_layer_renderers)
            # Each layer's role in the axis hull (WP-30 P1.3a, D-21g).
            _dash_tag_hull_roles(_layer_renderers, ptype, popts)
            # WP-44 AX-19: the rows each of its variables is read over.
            _dash_stamp_layer_rows(
                _layer_renderers, plot, source_for_plot, _plot_view,
                static=not getattr(self, "_dash_page_filtered", True))
            # A layer the saved page computes at build and does not refit
            # carries ONE tag on every renderer: its kind, variables,
            # weight rule and member rows (WP-29 P0.17).  Private to the
            # Python object; never serialised.
            if _frozen_vars and (ptype.lower() in _DASH_COMPUTED_ONLY_TYPES
                                 or ptype.lower() in _DASH_CONTOUR_TYPES):
                # A layer drawn from Stata's stored points is frozen with
                # the kind "fit" whatever its type (WP-31 C4, D3).
                _fkind = ("fit" if any(getattr(_fr, "_dash_points_frozen",
                                               False)
                                       for _fr in _layer_renderers)
                          else None)
                if ptype.lower() in _DASH_CONTOUR_TYPES:
                    # WP-31 B4c: the saved page refits a contour within
                    # the cap; one drawn above it keeps its build and is
                    # marked (decision D4).  WP-37 TR-13: one drawn from
                    # Stata's polygons keeps "fit" and is marked when a
                    # move leaves out one of its rows (D-37-03.g).
                    _fkind = ("grid" if any(
                        getattr(_fr, "_dash_contour_capped", False)
                        for _fr in _layer_renderers) else _fkind)
                _ftag = self._frozen_layer_tag(ptype.lower(), popts,
                                               source_for_plot, _plot_view,
                                               _frozen_vars, kind=_fkind)
                if _ftag is not None and _fkind is None and any(
                        (getattr(_fr, "_dash_agg_config", None) or {}).get(
                            "regrid") is True
                        or (getattr(_fr, "_dash_agg_config", None)
                            or {}).get("rebin") is True
                        for _fr in _layer_renderers):
                    # WP-31 H6: the page redraws this layer's grid over the
                    # kept rows, so nothing is left to mark.
                    _ftag = None
                if _ftag is None and GlyphMapper._rot_conditional(
                        _layer_renderers):
                    # WP-31 C11b: a refitted lpoly or lpolyci on the rule
                    # of thumb is marked only after a move whose rule of
                    # thumb is an exact global fit, where the page keeps
                    # its build: the tag's cond pairs it with the layer's
                    # refit configs (render() step 3b).
                    _ftag = self._frozen_layer_tag(ptype.lower(), popts,
                                                   source_for_plot,
                                                   _plot_view, _frozen_vars,
                                                   kind="fit")
                    if _ftag is not None:
                        self._n_cond_marks = getattr(self, "_n_cond_marks",
                                                     0) + 1
                        _ftag["cond"] = self._n_cond_marks - 1
                if _ftag is not None:
                    for _fr in _layer_renderers:
                        if not _dash_is_swatch(_fr):
                            _fr._dash_frozen = _ftag
            # WP-31 C9 (DECISIONS A23, M8): weighted markers are sized from
            # the drawn rows' smallest and largest weights; the saved page
            # rescales them after a move (WP-31 H1), with or without a
            # view.  Only a layer _weight_markers could not tag (a name
            # holding "|") sets _dash_wsized, and a move that removes a row
            # of it marks it with the stale cue -- any finite weight
            # counts, a zero one too, as it sets the scale.
            elif any(getattr(_fr, "_dash_points_model", False)
                     for _fr in _layer_renderers):
                # WP-55 TR-55.4, A-71: a layer drawn from the points
                # Stata's own command computed from a fitted model
                # (_dash_cmd_layer) is never counted again; a move that
                # leaves out any row marks it (no variables, no weight).
                _ftag = {"type": ptype.lower(), "kind": "model", "vars": [],
                         "wvar": "", "wrule": "any"}
                for _fr in _layer_renderers:
                    if not _dash_is_swatch(_fr):
                        _fr._dash_frozen = _ftag
            elif any(getattr(_fr, "_dash_shape_spec", None) is not None
                     for _fr in _layer_renderers):
                # WP-52 SE-5 (P4-3): a graph family's shapes are counted
                # again by the page with the build's categories kept; the
                # layer is marked "groups" only after a move that leaves a
                # fresh graph with other categories or another order,
                # which the recount reports through the tag's cond
                # (render() step 3b pairs it with the recount config).
                _ftag = self._frozen_layer_tag(ptype.lower(), popts,
                                               source_for_plot, _plot_view,
                                               [], kind="groups")
                if _ftag is not None:
                    self._n_cond_marks = getattr(self, "_n_cond_marks",
                                                 0) + 1
                    _ftag["cond"] = self._n_cond_marks - 1
                    for _fr in _layer_renderers:
                        if not _dash_is_swatch(_fr):
                            _fr._dash_frozen = _ftag
            elif any(getattr(_fr, "_dash_wsized", False)
                     for _fr in _layer_renderers):
                if ptype.lower() in _PC_TYPES:
                    _wvars = [plot.get(k, "") for k in
                              ("y1var", "x1var", "y2var", "x2var")]
                elif ptype.lower() in _RANGE_TYPES:
                    _wvars = [plot.get("yvar1", ""), plot.get("yvar2", ""),
                              pxvar]
                else:
                    _wvars = [plot.get("yvar", yvar), pxvar]
                _ftag = self._frozen_layer_tag(ptype.lower(), popts,
                                               source_for_plot, _plot_view,
                                               _wvars, kind="fit")
                if _ftag is not None:
                    _ftag["wrule"] = "any"
                    for _fr in _layer_renderers:
                        if not _dash_is_swatch(_fr):
                            _fr._dash_frozen = _ftag

            # A layer that drew nothing used to say nothing: `pci' and
            # `pcscatter' each produced a titled, axed, empty plot region
            # with rc 0, and the conformance corpus could not see it because
            # every probe in it appends name(), which registers the spec and
            # never renders one.
            #
            # Reported only when the graph's own data is non-empty: an `if'
            # qualifier that selects no rows is the user's doing, not a
            # broken layer, and the optional-package smoothers (lowess,
            # mspline) already name the package they are missing.  Which
            # layers are reported, and how a graph with no name is named,
            # is _dash_note_empty_layer's, the rule the served app runs.
            try:
                _rows_here = len(source_for_plot.data.get(
                    next(iter(source_for_plot.data), ""), []))
            except (AttributeError, TypeError, StopIteration):
                _rows_here = 0
            # D80 batch 1: twoway's notes for a style value it cannot read,
            # on every type (GlyphMapper._value_notes, as the served page).
            self.mapper._value_notes(popts)
            _dash_note_empty_layer(
                graph_opts.get("name", "") or graph_spec.get("name", ""),
                pi + 1, ptype, _rows_here, _layer_renderers,
                layer_rows=_layer_rows,
                all_missing=_dash_layer_all_missing(
                    plot, getattr(source_for_plot, "data", {}) or {}))

            # A horizontal layer, drawn upright, is turned once (WP-30
            # P1.9a); its yaxis(2)/xaxis(2) stay physical.
            if _dash_is_horizontal(plot):
                _dash_transpose_layer(fig, _layer_renderers,
                                      list(fig.center[_c_before:]), ptype)
            # A yaxis(2)/xaxis(2) layer draws on the secondary range, its
            # marker labels and arrowheads with it.
            _dash_assign_axis_ranges(fig, _layer_renderers, popts,
                                     list(fig.center[_c_before:]))
            # A raw date on an axis that is no date axis, in its Stata
            # units through the date transform (WP-30 P1.23a).
            _dash_layer_in_axis_units(
                fig, _layer_renderers, list(fig.center[_c_before:]), plot,
                getattr(self, "date_vars", {}) or {},
                getattr(self, "_fmt_models", None))
            # Outlines where twoway's alignment puts them (WP-47 basic:PT-4),
            # in the layer: its legend item draws the fill and the stroke.
            _layer_renderers.extend(
                _dash_stroke_outlines(fig, _layer_renderers))
        _dash_note_place(plot=None, y=None)

        # z options apply to this graph's colour key only (GAPS2 X2); reset
        # before the next figure builds so a titled key does not leak its
        # title onto an untitled one.
        self.mapper.z_options = {}
        self.mapper.z_context = (None, "")
        self.mapper.n_obs = None

        # The second axes, fitted to what their layers drew and labelled
        # through ylabel()'s grammar -- the helper the generated app runs.
        _dash_finish_secondary_axes(fig, graph_opts, _seen, _gkey,
                                    grid_color=self.scheme.grid_color,
                                    plots=plots,
                                    value_labels=self.value_labels,
                                    value_label_names=self.value_label_names,
                                    fmt_cache=getattr(self, "_fmt_models",
                                                      None),
                                    numeric_formats=getattr(
                                        self, "numeric_formats", {}) or {},
                                    date_vars=getattr(self, "date_vars",
                                                      {}) or {},
                                    formats=getattr(self, "formats", {})
                                    or {})
        # A date axis reaching past Stata's dates: natscale ticks over its
        # Stata numbers (WP-30 P1.23a, D-35k).
        _dash_finish_off_date_axes(fig)

        # ---- Legend: Stata's keys, and Stata's rule for showing one ----
        self._rebuild_legend(fig, locals().get("_plot_renderers", []),
                             graph_opts)

        # Restrict DataRange1d to primary-source renderers only -- the
        # helper the generated app runs as well (WP-28 B2).
        _dash_limit_ranges_to_primary(fig, source)
        # ... and, beside a yaxis(2)/xaxis(2) axis, over the layers drawn on
        # the figure's own axes only -- the helper the generated app runs.
        _dash_keep_primary_ranges(fig)
        # #N ticks where twoway puts them, over what the layers drew: Stata's
        # own for a range the export summarized (WP-31 D15).
        _dash_finish_count_ticks(fig)

        # ---- The figure's one HoverTool ----
        # Built by _dash_build_hover, which the generated server app runs
        # too.  This used to be a hundred lines here and NOTHING there --
        # HoverTool was imported into the app and never instantiated -- so
        # a served bar, histogram, area, range plot or fit had no tooltip
        # at all and hover() was ignored.  The saved dashboard had its own
        # defect at the same spot: it cleared the mappers' own tools only
        # when hover() was given, so a plain scatter carried two identical
        # HoverTools.
        _hover_extra_str = graph_opts.get("hover", "").strip()
        _p0 = plots[0] if plots else {}
        # WP-53 MG-2: a matrix's tooltip names every one of its
        # variables, whichever cell the marker is in.
        _gm_vars = (getattr(fig, "_dash_gm", None) or {}).get("vars") or []
        _dash_build_hover(
            fig, xvar,
            yvar or _p0.get("yvar1", ""),
            _p0.get("yvar2", ""),
            [v for v in _gm_vars if v not in (xvar, yvar)]
            + (_hover_extra_str.split() if _hover_extra_str else []),
            var_labels=getattr(self, "variable_labels", {}),
            date_vars=getattr(self, "date_vars", {}),
            numeric_formats=getattr(self, "numeric_formats", {}),
            univar=_p0.get("var", ""),
            # Each layer's tooltip names its own variables.
            layers=locals().get("_plot_renderers", []),
            value_labels=self.value_labels,
            value_label_names=self.value_label_names,
            formats=getattr(self, "formats", {}),
            storage_types=getattr(self, "storage_types", {}),
            fmt_cache=getattr(self, "_fmt_models", None),
        )
        # A layer hover() cannot reach says so -- the rule the generated
        # app runs, once per layer however many by() panels draw it.
        _dash_note_hover_unreached(
            graph_opts.get("name", "") or graph_spec.get("name", ""),
            plots, _hover_extra_str.split() if _hover_extra_str else [])
        # And a hover() name the data does not hold (WP-29 P0.10).
        _dash_note_hover_missing(
            graph_opts.get("name", "") or graph_spec.get("name", ""),
            _hover_extra_str.split() if _hover_extra_str else [],
            list(self.df.columns))

        # WP-56 56-05: sts graph's risk table, rows under the x axis.
        _dash_cmd_risk_table(fig, self.scheme)
        # WP-57 57-08: a control chart's limits axis and note follow its
        # counted columns.
        for _qc_src in getattr(fig, "_dash_cmd_qc_src", []):
            _dash_cmd_qc_follow(fig, _qc_src)
        # WP-31 D5: scale() over everything drawn, then the overhangs'
        # borders and the figure's box and plot region (WP-45 VF-4), last.
        _dash_title_standoffs(fig)
        _dash_outline_border(fig)
        # WP-53 MG-2: a matrix's own size factor first (its titles kept).
        _dash_gmatrix_scale(fig, _dash_scale_factor(graph_opts))
        _dash_apply_scale(fig, _dash_scale_factor(graph_opts))
        fig._dash_gsize = (getattr(self.scheme, "graphsize_x", None) or 5.5,
                           getattr(self.scheme, "graphsize_y", None) or 4.0)
        fig._dash_gmargin = _dash_graph_margin_pct(
            graph_opts, self.scheme, getattr(fig, "_dash_gmargin_rs", None))
        _dash_label_room(fig, self.scheme, graph_opts)
        _dash_overhangs(fig, graph_opts)
        # WP-36 DG-14: a dashed line keeps the figure on canvas.
        _dash_dashes_on_canvas(fig)
        # Not by facet_view: a linked graph's own if or in draws through a
        # row view too.  A by() panel is told by its by(), which
        # _dash_apply_figure_size leaves to _dash_layout_cell.
        _dash_apply_figure_size(
            fig, graph_opts, getattr(self.scheme, "graphsize_x", None),
            getattr(self.scheme, "graphsize_y", None))
        # WP-43: a legend wider than twoway's limit kept inside the graph.
        _dash_legend_fit(fig, graph_opts)
        # WP-56 56-05: the risk table's row titles and their room.
        _dash_cmd_risk_place(fig, graph_opts)
        # A legend beside the plot under a title wider than the plot.
        _dash_side_legend_fit(fig, graph_opts)
        # WP-60 60-07: the tools the graph asked for.
        _dash_tools_apply(fig, graph_opts, source)
        return fig

    def _add_glyph(
        self,
        fig: Any,
        source: ColumnDataSource,
        plot_type: str,
        yvar: str,
        xvar: str,
        options: dict,
        y2var: str = "",
        view=None,
        color_idx: int = 0,
        order=None,
        marker_view=None,
        y3var: str = "",
        zvar: str = "",
    ) -> None:
        """Dispatch a single plot layer to the correct GlyphMapper method.

        Args:
            fig:        Bokeh Figure to add the glyph to.
            source:     ColumnDataSource.
            plot_type:  Stata twoway plot type name.
            yvar:       y variable name (or y1var for range plots).
            xvar:       x variable name.
            options:    Plot-level options dict.
            y2var:      Second y variable for range plot types (empty for
                        non-range plots).
            color_idx:  Zero-based plot index for scheme color cycling.
            order:      The layer's join key (``_dash_join_key``), or None.
            marker_view: A connected layer's markers' view, or None
                        (``_dash_add_glyph``).
            y3var:      A range-point layer's marker variable (WP-31 B1).
            zvar:       A contour layer's z variable (WP-31 B4b).
        """
        _dash_add_glyph(self.mapper, fig, source, plot_type, yvar, xvar,
                        options, y2var=y2var, view=view, color_idx=color_idx,
                        order=order, marker_view=marker_view, y3var=y3var,
                        zvar=zvar)

    def _add_pc_glyph(
        self,
        fig: Any,
        source: ColumnDataSource,
        plot_type: str,
        y1var: str,
        x1var: str,
        y2var: str,
        x2var: str,
        options: dict,
        view=None,
        color_idx: int = 0,
        order=None,
    ) -> None:
        """Dispatch a paired-coordinate plot layer to the correct GlyphMapper method.

        Args:
            fig:        Bokeh Figure to add the glyph to.
            source:     ColumnDataSource.
            plot_type:  Paired-coordinate plot type name (pcspike, pcarrow, pcbarrow,
                        pci, pcscatter, pccapsym).
            y1var:      Start y variable name.
            x1var:      Start x variable name.
            y2var:      End y variable name.
            x2var:      End x variable name.
            options:    Plot-level options dict.
            color_idx:  Zero-based plot index for scheme color cycling.
        """
        _dash_add_pc_glyph(self.mapper, fig, source, plot_type, y1var, x1var,
                           y2var, x2var, options, view=view,
                           color_idx=color_idx, order=order)

    # ------------------------------------------------------------------
    # KPI card construction
    # ------------------------------------------------------------------

    def _make_kpi_div(self, kpi_def: dict) -> Div:
        """Build a styled KPI Div widget from a KPI definition dict.

        Args:
            kpi_def: Dict with keys: title, value, fmt, subtitle, color,
                     bgcolor, update.

        Returns:
            A Bokeh Div carrying the card (``_dash_kpi_card_html``, the
            builder the served app runs as well) and the scheme's CSS as
            an InlineStyleSheet, so the ``.db-kpi-card`` rule reaches the
            Div's shadow root.
        """
        html_content = _dash_kpi_card_html(
            kpi_def.get("title", ""), str(kpi_def.get("value", "")),
            kpi_def.get("subtitle", ""), kpi_def.get("color", ""),
            kpi_def.get("bgcolor", ""), kpi_def.get("name", "kpi"),
            self.scheme)
        # disable_math: the card is escaped HTML, not maths, and a Div runs
        # its text through MathJax otherwise -- where a title of
        # `$$\href{javascript:...}{x}$$' becomes a live link.  The served
        # KPI Div sets this too.
        # WP-31 K6: the card is a named group (its title, else its name).
        return _dash_aria(
            Div(text=html_content, sizing_mode="stretch_width",
                disable_math=True,
                stylesheets=[InlineStyleSheet(css=self.scheme.css_block())]),
            _dash_graph_text_plain(kpi_def.get("title", "") or "")
            or kpi_def.get("name", "kpi"), role="group")

    # ------------------------------------------------------------------
    # Bootstrap layout helpers.  The rows and spans are read by the
    # module-level _dash_is_bs_layout, _dash_auto_bs_layout and
    # _dash_parse_bs_layout, which both render modes call; the three
    # static methods that only delegated to them, and that only tests
    # called, were deleted by WP-26 (24sep2026).
    # ------------------------------------------------------------------

    @staticmethod
    def _head_of_file_html(page: str) -> str:
        """The contents of the ``<head>`` of a ``file_html`` page.

        This was ``re.search(r"(?s)<head>(.*?)</head>", page)``.  Bokeh
        3.9's inlined bokeh-widgets.min.js contains the literal string
        ``<head></head>`` (DOMPurify's parser setup), so the non-greedy
        match stopped 189,588 characters into a 378,283-character bundle:
        the widgets script was never closed, dash's own ``</head><body>
        <script>`` landed inside it, and every layout(bs) page whose
        document needs that bundle -- a KPI Div, a filter widget -- was a
        blank page with ``Uncaught SyntaxError`` in the console.  The
        checked-in sample pages were made with a bundle that lacked the
        string, so no test noticed.

        The real ``</head>`` is the LAST one before the page's ``<body``:
        ``file_html`` puts every bundle in the head and HTML-escapes the
        document JSON it writes into the body, so nothing after the real
        head can contain either tag.  When the page has no recognisable
        head at all, the full INLINE bundle is returned rather than an
        empty string, so the page can never come out without its scripts.

        Args:
            page: What ``file_html(..., INLINE)`` returned.

        Returns:
            The text between ``<head>`` and its closing tag.
        """
        start = page.find("<head>")
        body_at = page.rfind("<body")
        end = page.rfind("</head>", 0, body_at if body_at >= 0 else None)
        if start < 0 or end < 0 or end < start:
            return INLINE.render_css() + "\n" + INLINE.render_js()
        return page[start + len("<head>"):end]

    def _render_bootstrap_html(
        self,
        layout_opt: str,
        all_names: "list[str]",
        kpi_names: "list[str]",
        filter_row_widgets: list,
        title_text: str,
        subtitle_text: str,
        tabs_widget: "Any | None" = None,
        tabbed_names: "set[str] | None" = None,
        tabbed_keys: "set[str] | None" = None,
        filter_position: str = "top",
    ) -> str:
        """Build the final HTML document using a Bootstrap-compatible grid.

        Uses ``bokeh.embed.components()`` to obtain individual ``<div>``
        elements for each Bokeh model and arranges them in the
        :data:`_DASH_GRID_CSS` flexbox 12-column grid.

        Linked brushing and ``CustomJS`` filter callbacks continue to work
        because ``components()`` serialises the entire Bokeh model graph — all
        shared ``ColumnDataSource`` and ``CustomJS`` references — into one
        ``<script>`` block.

        Args:
            layout_opt:          Raw ``layout()`` option string (starts with
                                 ``bs``).
            all_names:           All dashboard element names in display order.
            kpi_names:           Subset that are KPI card names.
            filter_row_widgets:  Bokeh widget models for the filter area.
            title_text:          Dashboard title (may be empty).
            subtitle_text:       Dashboard subtitle (may be empty).
            tabs_widget:         Optional Bokeh ``Tabs`` model containing all
                                 tabbed figures.  When present, tabbed figures
                                 are not added individually to the grid.
            tabbed_keys:         Set of FIGURE KEYS already placed inside
                                 *tabs_widget*.  Differs from *tabbed_names*
                                 for a faceted graph, whose registered name
                                 is not any of its figure keys.
            tabbed_names:        Set of element names already placed inside
                                 *tabs_widget*.  These are excluded from the
                                 Bootstrap grid.
            filter_position:     ``"top"`` (horizontal filter bar above the
                                 content) or ``"left"`` (vertical sidebar).

        Returns:
            Complete HTML string.
        """
        import html as _html  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)

        if tabbed_names is None:
            tabbed_names = set()
        if tabbed_keys is None:
            # An older caller passing only names: the two spaces coincide for
            # every graph that is not faceted.
            tabbed_keys = set(tabbed_names)

        # Only names NOT assigned to a tab appear in the Bootstrap grid.
        grid_names = [n for n in all_names if n not in tabbed_names]

        # Parse Bootstrap layout for grid items (KPIs + non-tabbed graphs),
        # through the reader the served app runs as well (_dash_bs_grid).
        bs_rows = _dash_parse_bs_layout(
            layout_opt, grid_names, kpi_names, self.figures)

        # ---- Collect all Bokeh models ----
        # file_html() + components() must share the same document; both calls
        # discover all transitively-referenced models, so we only pass each
        # root model once.
        all_models: list[Any] = []
        model_keys: list[str] = []

        # 1. Bokeh Tabs widget (contains all tabbed figures recursively)
        if tabs_widget is not None:
            all_models.append(tabs_widget)
            model_keys.append("__tabs__")

        # 2. Grid items — KPIs and non-tabbed graphs
        _graphs = self.master_spec.get("graphs", [])

        def _gopts_of(name):
            # By the layout's key (_dash_graph_options_of).
            return _dash_graph_options_of(_graphs, name)

        _added: set[str] = set()
        # Figure keys, not registered names -- this is the set the
        # "no graph vanishes" guard is checked against.
        _placed_figs: set[str] = set(tabbed_keys)
        for row_spec in bs_rows:
            for name, _ in row_spec:
                if name in _added:
                    continue
                # One cell per name, through the resolver every other grid
                # uses in both modes, the served layout(bs) grid included: a
                # KPI's card or its column of per-facet cards, a graph's
                # figure, or a faceted graph's panels in a sub-grid that
                # honours by(, cols(#)), so the user's span arithmetic still
                # holds.  This path used to build a cell of its own, every
                # panel in one row whatever cols() said.  Each cell is
                # embedded on its own and keeps its own toolbar, so its save
                # button writes the one item it holds, named after it:
                # g1.png, not a dashboard.png per cell.
                cell = _dash_layout_cell(name, self.figures, self._facet_map,
                                         self.kpi_divs, _gopts_of,
                                         self.image_divs)
                if cell is None:
                    continue
                all_models.append(_dash_name_save(cell, name))
                model_keys.append(name)
                _added.add(name)
                _placed_figs.update(self._resolve_layout_names(name))

        # 3. Filter widgets
        for fw_idx, widget in enumerate(filter_row_widgets):
            if filter_position == "left":
                # In the sidebar each widget takes its column's width: a
                # slider kept BokehJS's 300 px and ran past a column two
                # twelfths of the page wide, under the first graph.  The
                # filter bar above the grid keeps each widget's own.
                widget.sizing_mode = "stretch_width"
            all_models.append(widget)
            model_keys.append(f"__fw_{fw_idx}__")

        if not all_models:
            # It runs nothing, so it carries default-src 'none' (WP-30
            # P1.29.8), under which a style= attribute would be refused.
            return (
                "<!DOCTYPE html><html><head>"
                + _dash_csp_meta(_DASH_CSP_NO_SCRIPTS)
                + "</head><body><p>No dashboard content.</p></body></html>"
            )

        # ---- Extract minimal Bokeh JS/CSS via file_html() ----
        # file_html() with INLINE selects only the resource bundles needed by
        # this specific model tree (~1.5 MB vs ~3.5 MB from render_js()).
        # Must be called BEFORE components() to avoid document-ownership errors.
        _dummy_col = column(*all_models, sizing_mode="stretch_width")
        _dummy_html = file_html(_dummy_col, INLINE, title=title_text or "dash")
        _extracted_head = self._head_of_file_html(_dummy_html)

        # The stacked view of every by() grid (WP-30 P1.15c): a document
        # callback, which components() serialises only when the models
        # are that document's roots.  A page with no by() grid is
        # serialised as before.
        _walk = _dash_walked(all_models)
        _by_hooks = (_dash_by_stack_hooks(_walk)
                     + _dash_arrow_head_hooks(_walk))
        # WP-31 H2x: each item's whole-dashboard export (the header is
        # this page's markup, so its text; a KPI card is an item of its
        # own, D-53f) and the print layout, whose container the
        # stylesheet fixes.
        _dash_add_composites(all_models, header=(title_text, subtitle_text),
                             kpis=False)
        # WP-31 H1: the window error hooks; S53/S54 append theirs here.
        _err_hooks = _dash_error_hooks(getattr(self, "error_status_div",
                                               None))
        _print_css, _print_hook = _dash_print_models(all_models, fixed=False)
        _hooks = [*_by_hooks, *_err_hooks]
        _hooks += [_print_hook]
        # WP-31 K6: the tab strips' keyboard and slider names scripts.
        _hooks += (_dash_tabs_keys_hook(_walk)
                   + _dash_slider_names_hook(_walk))
        # S3 batch 3 (D83): the legend title's PNG paint.
        _hooks += _dash_legend_title_png_hook(_walk)
        # S3 batch 15: a by() graph's PNG with every ink the page shows.
        _hooks += _dash_by_png_hook(_walk)
        # S3 batch 17: a right-hand y title read upward, twoway's place.
        _hooks += _dash_axis_title_up_hook(_walk)
        # A y axis's upright tick labels, centred on their ticks.
        _hooks += _dash_axis_label_mid_hook(_walk)
        if _hooks:
            from bokeh.document import Document as _HookDoc
            # file_html() left the models in _dummy_col's document.
            if _dummy_col.document is not None:
                _dummy_col.document.remove_root(_dummy_col)
            _dummy_col.children = []
            _hook_doc = _HookDoc()
            for _m in all_models:
                _hook_doc.add_root(_m)
            _hook_doc.js_on_event("document_ready", *_hooks)

        # ---- Get individual Bokeh component divs ----
        script_tag, div_list = components(all_models)
        name_to_div: dict[str, str] = dict(zip(model_keys, div_list))
        # The page's policy names Bokeh's scripts by hash, taken here,
        # before any HTML of dash's own is spliced in (WP-30 P1.29).
        hashes = (_dash_script_hashes(_extracted_head)
                  + _dash_script_hashes(script_tag)
                  + _dash_script_hashes(_DASH_TOOLBAR_RERENDER_SCRIPT))

        # No graph may vanish from a dashboard without an error.
        self._assert_every_graph_was_placed(_placed_figs)

        # WP-51 Q-5(a): the rows as the page lays them out -- (model, lg
        # span, is a KPI) per cell, the tabs first as a full row -- which a
        # notebook frame is sized from (_dash_nb_measure); the page has no
        # one layout root to measure.
        _cell_of = dict(zip(model_keys, all_models))
        self._last_bs_rows = (
            [[(tabs_widget, 12, False)]] if "__tabs__" in _cell_of else []
        ) + [r for r in ([(_cell_of[name], span, name in kpi_names)
                          for name, span in row_spec if name in _cell_of]
                         for row_spec in bs_rows) if r]

        # ---- Build common HTML sections ----
        _t_frag, _s_frag = _dash_header_fragments(title_text, subtitle_text)
        header_html = ((_t_frag + "\n") if _t_frag else "") + \
            ((_s_frag + "\n") if _s_frag else "")

        # Bootstrap grid for KPI cards and non-tabbed graphs
        grid_parts: list[str] = []
        for row_spec in bs_rows:
            row_items = [
                (span, name_to_div[name], name in kpi_names)
                for name, span in row_spec
                if name_to_div.get(name)
            ]
            if not row_items:
                continue
            grid_parts.append('<div class="db-row db-section">')
            for span, div_html, _is_kpi in row_items:
                grid_parts.append(
                    f'<div class="db-col-12 db-col-sm-12 '
                    f'db-col-md-{_md_span(span)} db-col-lg-{span}'
                    # A graph cell takes its height from the figure's own
                    # aspect ratio; forcing a min-height on it leaves dead
                    # space under a short wide panel.  A KPI card has no
                    # intrinsic height, so it still gets one.
                    f'{" db-cell-h-" + _cell_height_class(span) if _is_kpi else ""}">'
                    f"{div_html}"
                    "</div>"
                )
            grid_parts.append("</div>")
        grid_section_html = "\n".join(grid_parts)

        # Tabs widget section
        tabs_section_html = ""
        if "__tabs__" in name_to_div:
            tabs_section_html = (
                '<div class="db-row db-section">'
                '<div class="db-col-md-12">'
                + name_to_div["__tabs__"]
                + "</div></div>"
            )

        # Filter widget divs (order matches filter_row_widgets)
        fw_divs = [
            name_to_div.get(f"__fw_{i}__", "")
            for i in range(len(filter_row_widgets))
        ]

        # ---- Assemble page layout ----
        scheme_css_block = (self.scheme.css_block()
                            + _dash_sidebar_label_css(self.scheme))

        if filter_position == "left" and filter_row_widgets:
            # Vertical sidebar: filters in a narrow left column, content on
            # right.  filterposition(left) draws the header INSIDE the
            # content column, beside the sidebar, where the served app
            # draws it above row(sidebar, content) (:27435 area) -- the one
            # layout(bs) difference WP-28 E14 records rather than fixes
            # (dash.sthlp, "What still differs").
            sidebar_items_html = "\n".join(
                f'<div class="db-sidebar-item">{d}</div>'
                for d in fw_divs
                if d
            )
            # Tabs BEFORE the grid: dash.sthlp says an item that tabs()
            # does not name is "still drawn, below the tabs", which is what
            # the plain-grid and server layouts do.  Only this one drew the
            # unassigned items above them -- one sentence, two behaviours.
            page_body_html = (
                '<div class="db-row">\n'
                '  <div class="db-col-12 db-col-sm-12 db-col-md-2 db-sidebar-col">\n'
                '    <div class="db-sidebar-label">Filters</div>\n'
                f"    {sidebar_items_html}\n"
                "  </div>\n"
                '  <div class="db-col-12 db-col-sm-12 db-col-md-10">\n'
                f"    {header_html}"
                f"    {tabs_section_html}\n"
                f"    {grid_section_html}\n"
                "  </div>\n"
                "</div>\n"
            )
        else:
            # Horizontal filter bar below the header, above the content, as
            # the served app and every other layout do (WP-28 E14): it used
            # to sit above the title, where test_mode_parity.py's
            # layout(bs) ALLOWED entry used to record it as a standalone-
            # only difference.
            filter_bar_html = ""
            if any(fw_divs):
                items_html = "\n".join(
                    f'<div class="db-col-auto">{d}</div>'
                    for d in fw_divs
                    if d
                )
                filter_bar_html = (
                    '<div class="db-row db-filter-bar">\n'
                    + items_html
                    + "\n</div>\n"
                )
            page_body_html = (
                f"{header_html}"
                f"{filter_bar_html}"
                f"{tabs_section_html}\n"
                f"{grid_section_html}\n"
            )

        html_str = (
            "<!DOCTYPE html>\n"
            '<html lang="en">\n'
            "<head>\n"
            # First in <head>, as on the default page.  A <meta> policy
            # governs only what the page parses after it, and it used to
            # follow _extracted_head -- where BokehJS is inlined -- so
            # BokehJS itself ran outside the policy.  It names each of
            # Bokeh's scripts by hash, taken before dash's own HTML was
            # spliced in (WP-30 P1.29).
            f"  {_dash_saved_head(hashes)}\n"
            f"{_extracted_head}\n"
            "  <style>\n"
            f"{_DASH_GRID_CSS}\n"
            # WP-31 H2x: the print width of this page's own markup.
            f"{_print_css}\n"
            f"{scheme_css_block}\n"
            "  </style>\n"
            "</head>\n"
            "<body>\n"
            f"{script_tag}\n"
            f"{_DASH_TOOLBAR_RERENDER_SCRIPT}\n"
            '<div class="db-container">\n'
            f"{page_body_html}"
            "</div>\n"
            "</body>\n"
            "</html>"
        )
        return _dash_seal_saved_page(html_str, hashes)

    @staticmethod
    def _parse_tabs_option(
        tabs_str: str,
        all_names: "list[str]",
        limit: "int | None" = None,
    ) -> "list[tuple[str, list[str]]] | None":
        """Parse a ``tabs()`` option string; see ``_dash_parse_tabs``, the
        one parser both render modes run."""
        return _dash_parse_tabs(tabs_str, all_names, limit)

    def _resolve_layout_names(self, name: str) -> "list[str]":
        """Return the figure keys a registered graph name owns.

        A faceted graph is stored under generated keys ``name__by__0``,
        ``name__by__1``, ... so a layout that looks the name up directly in
        ``self.figures`` misses it and drops the graph from the dashboard
        with no error.  ``_build_tabs_widget`` consulted ``_facet_map`` and
        got this right; the Bootstrap grid did not.  Two implementations of
        one lookup is how they diverged, so there is now one.

        Args:
            name: A registered graph or KPI name.

        Returns:
            The figure keys, in panel order; empty if the name is unknown.
        """
        if name in getattr(self, "_facet_map", {}):
            return [fkey for fkey, _label in self._facet_map[name]
                    if fkey in self.figures]
        if name in self.figures:
            return [name]
        return []

    def _assert_every_graph_was_placed(self, placed_keys: "set[str]") -> None:
        """Raise if any built figure never reached the document.

        The faceted-graph defect was one instance of a class: a layout path
        that cannot resolve a name skips it silently.  This is the guard that
        catches the rest of the class -- it is worth more than the specific
        fix.

        Args:
            placed_keys: Figure keys the layout actually emitted.

        Raises:
            ValueError: naming every graph that was built and not placed.
        """
        missing = [k for k in self.figures if k not in placed_keys]
        if not missing:
            return
        # Report the user-facing registered name, not the generated facet key.
        facet_owner = {
            fkey: owner
            for owner, entries in getattr(self, "_facet_map", {}).items()
            for fkey, _ in entries
        }
        names = sorted({facet_owner.get(k, k) for k in missing})
        raise ValueError(
            "dash: the following graph(s) were built but never placed in the "
            "dashboard: " + ", ".join(names) + ". This is a layout defect in "
            "dash, not an error in your command; please report it with the "
            "layout() option you used."
        )

    def _build_tabs_widget(
        self,
        tabs_spec: "list[tuple[str, list[str]]]",
    ) -> "tuple[Any, set[str], set[str]]":
        """Build a Bokeh ``Tabs`` widget from a parsed tab specification.

        Through ``_dash_tab_panels`` and ``_dash_layout_cell``, which the
        generated app runs as well and which the plain grid uses for its
        cells -- so a faceted graph inside a tab is laid out exactly as it
        is in the grid, in a sub-grid that honours by(, cols(#)).  This
        used to flatten the panels into the tab's own grid, ignoring
        cols(), while the served app nested them.

        Returns:
            A ``(Tabs, placed_names, placed_keys)`` triple.  *placed_names*
            are the REGISTERED names consumed; *placed_keys* the FIGURE
            KEYS, which a faceted graph has several of.
        """
        _graphs = self.master_spec.get("graphs", [])

        def _gopts_of(name):
            # By the layout's key (_dash_graph_options_of).
            return _dash_graph_options_of(_graphs, name)

        def _cell_of(name):
            return _dash_layout_cell(name, self.figures, self._facet_map,
                                     self.kpi_divs, _gopts_of,
                                     self.image_divs)

        tabs_widget, placed = _dash_tab_panels(tabs_spec, _cell_of)
        placed_keys: set[str] = set()
        for name in placed:
            placed_keys.update(self._resolve_layout_names(name))
            placed_keys.update(_dash_kpi_keys(name, self.kpi_divs))
        return tabs_widget, placed, placed_keys

    # ------------------------------------------------------------------
    # Layout assembly helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _placement_map(layout_opt: str) -> "dict[str, tuple[int, int]]":
        """Parse Stata's ``layout(name:row,col ...)`` placement form.

        Validated in ``dash.ado`` and documented in ``dash.sthlp``, and never
        implemented: ``_compute_grid`` split on whitespace and called
        ``int(parts[0])`` on ``"s1:1,1"``, which raises, so every placement
        spec silently became the automatic grid.

        Both the 1-based form the help documents and the 0-based form
        ``dash.ado``'s regex actually admits are accepted, and normalised to
        0-based here.  A spec is treated as 1-based only when no index is 0,
        since the two are otherwise indistinguishable.

        Args:
            layout_opt: The raw ``layout()`` string.

        Returns:
            ``{name: (row, col)}``, zero-based; empty when the string is not
            a placement spec.
        """
        return _dash_placement_map(layout_opt)

    def _compute_grid(
        self,
        names_or_n: "int | list[str]",
        layout_opt: str,
    ) -> tuple[int, int]:
        """Return (rows, cols) for the dashboard grid.

        Args:
            names_or_n: Either an integer count or a list of graph/KPI names.
            layout_opt: The layout() option string from dash build, e.g.
                        "2 2", "auto", or "s1:1,1 s2:1,2".

        Returns:
            A (rows, cols) integer tuple.
        """
        n = names_or_n if isinstance(names_or_n, int) else len(names_or_n)
        if not layout_opt or layout_opt.strip().lower() == "auto":
            cols = self._default_grid_cols(n)
            rows = math.ceil(n / cols) if cols > 0 else 1
            return rows, cols

        # ASCII digits only, each clamped to 1 so a zero-column layout can
        # never divide by zero in _assemble_layout (_dash_grid_dims).
        dims = _dash_grid_dims(layout_opt)
        if dims is not None:
            return dims

        placement = self._placement_map(layout_opt)
        if placement:
            rows = max(r for r, _ in placement.values()) + 1
            cols = max(c for _, c in placement.values()) + 1
            # A graph the spec omits is appended, as the Bootstrap path does,
            # so it needs a row of its own.
            named = set(placement)
            extra = [nm for nm in (names_or_n
                                   if isinstance(names_or_n, list) else [])
                     if nm not in named]
            if extra:
                rows += math.ceil(len(extra) / max(1, cols))
            return max(1, rows), max(1, cols)

        # Fallback: auto
        cols = self._default_grid_cols(n)
        rows = math.ceil(n / cols) if cols > 0 else 1
        return rows, cols

    def _default_grid_cols(self, n: int) -> int:
        """Columns for an automatic grid of *n* figures: the rule both modes
        run, ``_dash_auto_grid_cols``, over this dashboard's figures.

        Args:
            n: Number of figures.

        Returns:
            The column count, at least 1.
        """
        return _dash_auto_grid_cols(n, self.figures)

    def _setup_sources(self) -> "dict[str, ColumnDataSource]":
        """Build the dashboard's ColumnDataSources.

        A thin wrapper over :meth:`_build_sources_and_figures`, which is the
        single implementation.  This used to be a second copy of render()'s
        phases; the two drifted, and since nothing outside the tests called
        this one, the behaviours it had and render() lacked never shipped.

        A test seam, kept on purpose (WP-26, 24sep2026): render() does not
        call it.  It hands the one implementation the arguments render()
        hands it -- the spec's graphs and KPIs, and link() and filter()
        read by :meth:`_parse_link_and_filters` -- so a test can build the
        sources and figures without assembling a page.  Three test files
        call it and twelve call :meth:`_build_figures` (counted 24sep2026);
        test/function_test_map.py lists both in TEST_ONLY.

        Returns:
            ``{graph name: ColumnDataSource}``.
        """
        spec = self.master_spec
        build = spec.get("build_options", {})
        graphs = spec.get("graphs", [])
        kpis = spec.get("kpis", [])
        link_names, filters_cfg = self._parse_link_and_filters(build)
        self._build_sources_and_figures(graphs, kpis, link_names, filters_cfg)
        return self.sources

    def _build_figures(self) -> "dict[str, Any]":
        """Build the dashboard's Bokeh figures.

        A thin wrapper over :meth:`_build_sources_and_figures`; see
        :meth:`_setup_sources` for why the wrappers exist.  A test seam,
        kept on purpose with it (WP-26): render() does not call it.

        Returns:
            ``{figure key: Figure}``.  A faceted graph contributes one entry
            per panel, keyed ``name__by__N``.
        """
        self._setup_sources()
        return self.figures

    def _to_serialisable(v: "Any") -> "Any":
        """Convert a single value to a JSON-safe Python scalar.

        A datetime becomes epoch MILLISECONDS, which is exactly how Bokeh
        transports a datetime column to the browser.  Without this,
        ``float(v)`` raises on a Timestamp and the fallback ``str(v)`` wrote
        "2001-01-02 00:00:00" into the snapshot -- so the filter callback
        compared a string against the slider's numeric bounds, dragging the
        slider filtered nothing, and every date KPI collapsed to 0.
        """
        return _dash_json_value(v)

    @staticmethod
    def _parse_link_and_filters(build: dict) -> "tuple[list, list]":
        """Read link() and filter() out of build_options.

        Shared so render() and the wrappers cannot disagree about what was
        asked for -- which is how link(_all) came to work in one and not the
        other.

        Args:
            build: The spec's build_options.

        Returns:
            ``(link_names, filters_cfg)``.
        """
        raw = build.get("link", [])
        if isinstance(raw, list):
            link_names = [str(x) for x in raw]
        else:
            link_names = raw.replace(";", " ").split()
        filters_cfg = build.get("filters", [])
        if not filters_cfg:
            raw_f = build.get("filter", "")
            if raw_f:
                filters_cfg = DashRenderer._parse_filter_raw(raw_f)
        filters_cfg = _dash_cap_filters(
            filters_cfg, _dash_limits(build)["filters"])
        return link_names, filters_cfg

    def _build_sources_and_figures(
        self,
        graphs: list,
        kpis: list,
        link_names: list,
        filters_cfg: list,
    ) -> None:
        """Build every ColumnDataSource and every Figure.

        THE single implementation of what used to exist twice.
        ``render()`` had its own copy of these phases and
        ``_setup_sources``/``_build_figures`` had another, and the two had
        already drifted: the helpers expanded ``link(_all)`` and applied
        dash's own non-selection alpha, and ``render()`` -- the path every
        user reaches -- did neither.  Nothing outside the tests called the
        helpers, so both behaviours looked implemented and neither
        shipped.

        The helpers are kept as thin wrappers rather than deleted: they
        are the only way a test can get at the Figure objects, ~90 call
        sites across eleven test files use them, and ``render()`` returns
        HTML.  What mattered was one implementation, not one entry point.

        Args:
            graphs:      The spec's graph list.
            kpis:        The spec's KPI list.
            link_names:  Graph names sharing one source; ``_all`` is
                         expanded here, once, for every caller.
            filters_cfg: Parsed filter specs.

        Writes: self.sources, self.figures, self._facet_map,
                self._facet_masks, self._facet_total_keys,
                self.agg_source_registry
        """
        # WP-44 AX-19: a page with no filter keeps each layer's rows hull
        # as numbers; with one, the page holds the graphs' sources anyway.
        self._dash_page_filtered = bool(filters_cfg)
        # A renderer a test made without __init__ has none yet.
        if not hasattr(self, "_facet_total_keys"):
            self._facet_total_keys = set()
        if not hasattr(self, "_facet_keys"):
            self._facet_keys = {}
        all_graph_names = [
            g.get("graph_options", {}).get("name", "") for g in graphs
        ]
        # link(_all) is documented and was expanded only in the two dead
        # helpers, so the shipped path produced an unlinked dashboard and
        # returned rc 0.  The served app reads it by the same rule.
        # WP-31 H2l: each link() copy is a group with a source of its own;
        # link_names stays the flat union every other reader takes.
        _link_given = list(link_names)
        self._link_groups = _dash_link_groups(_link_given, all_graph_names)
        link_names[:] = [n for g in self._link_groups for n in g]
        self._link_group_of = {n: k for k, g in enumerate(self._link_groups)
                               for n in g}
        # A selection's non-selected rows: dimmed, or hidden under
        # brush(filter).
        self._brush_mode = _dash_brush_mode(
            (getattr(self, "master_spec", None) or {}).get("build_options"))
        self._brush_alpha = (0.0 if self._brush_mode == "filter"
                             else _NONSELECTION_ALPHA)
        # None until a link group builds its source, below.
        self._dash_linked_source = None
        # WP-29 P0.11: the rows and cells the page holds, once.
        _plan = self._ensure_embed(graphs, kpis, _link_given, filters_cfg)
        _grows = _plan["graph_rows"]

        # ---- 2. Build ColumnDataSources ----
        # A brushed source must carry the column a brush KPI computes from:
        # the selection callback reads the KPI's variable out of the source
        # the user brushed, and skips a KPI whose column is not there.  Only
        # the link group's source took it, so a KPI on a variable no unlinked
        # graph plots never followed a brush on the saved page, while the
        # served app, which maps the selection back to its whole frame, did.
        # _make_source drops no rows, so the column costs a graph nothing.
        brush_kpi_vars: list[str] = []
        for kpi in kpis:
            if (self._brush_mode == "filter"
                    or kpi.get("update", "filter") in ("brush", "both")):
                for kvar in (kpi.get("var") or kpi.get("varname", ""),
                             kpi.get("wexp", "")):
                    if (kvar and kvar not in brush_kpi_vars
                            and kvar in self.df.columns):
                        brush_kpi_vars.append(kvar)
        if link_names:
            linked_vars: list[str] = []
            for g in graphs:
                gname = g.get("graph_options", {}).get("name", "")
                if gname in link_names:
                    for vname in DashRenderer._collect_graph_vars(self.df, g):
                        if vname not in linked_vars:
                            linked_vars.append(vname)
                    by_raw_lnk = (g.get("graph_options", {}).get("by") or "").strip()
                    if by_raw_lnk:
                        # Silent: _expand_by_groups reports the sub-options.
                        varlist_lnk = _dash_parse_by(by_raw_lnk, warn=False)[0]
                        for bv in varlist_lnk.split():
                            if bv and bv not in linked_vars:
                                linked_vars.append(bv)
            for fc in filters_cfg:
                v = fc.get("varname")
                if v and v not in linked_vars and v in self.df.columns:
                    linked_vars.append(v)
            for kpi in kpis:
                kupdate = kpi.get("update", "filter")
                # "brush" too: a brush KPI still needs its column on the
                # source it is brushing, or the recompute finds nothing.
                if kupdate in ("filter", "brush", "both"):
                    for kvar in (kpi.get("var") or kpi.get("varname", ""),
                                 kpi.get("wexp", "")):
                        if kvar and kvar not in linked_vars and kvar in self.df.columns:
                            linked_vars.append(kvar)
            _AGG_TYPES_RENDER = frozenset({"histogram", "kdensity"})
            for g in graphs:
                gname = g.get("graph_options", {}).get("name", "")
                if gname in link_names:
                    continue
                for plot in g.get("plots", []):
                    if plot.get("type", "") in _AGG_TYPES_RENDER:
                        vname = plot.get("var") or plot.get("yvar", "")
                        if vname and vname not in linked_vars and vname in self.df.columns:
                            linked_vars.append(vname)
            # Each link group's rows only (WP-29 P0.11): each graph's and
            # each layer's if/in together, never every row of the data;
            # one source per group (WP-31 H2l).
            _grp_rows = list(_plan.get("link_group_rows") or [])
            _src_of_name: dict = {}
            self._link_index_of: dict = {}
            for _k, _grp in enumerate(self._link_groups):
                _rows_k = (_grp_rows[_k] if _k < len(_grp_rows)
                           else _plan["link_rows"])
                _lidx = self.df.index[_rows_k.to_numpy(dtype=bool)]
                linked_source = self._make_source(linked_vars, rows=_rows_k)
                # A jittered scatter puts its points on it
                # (GlyphMapper._linked_jitter_columns), and a layer that
                # would draw from a copy of it draws from it through a view
                # instead (_linked_scatter_view).
                linked_source._dash_link_source = True
                linked_source._dash_link_group = _k
                if self._dash_linked_source is None:
                    self._dash_linked_source = linked_source
                    self._link_index = _lidx
                for _n in _grp:
                    _src_of_name[_n] = linked_source
                    self._link_index_of[_n] = _lidx
            # Per-graph qualifier views for linked graphs.  The shared source
            # supports brush selection across all linked graphs and cannot be
            # filtered per-graph.  CDSView with BooleanFilter applies each
            # graph's if_expr/in_expr mask without modifying the source data.
            _linked_graph_views: dict = {}

            for g in graphs:
                # WP-33 33-07: the graph's own frame view (A-23).
                with self._dash_graph_frame(g.get("graph_options", {}).get("name", "")):
                    name = g.get("graph_options", {}).get("name", "")
                    if name in link_names:
                        linked_source = _src_of_name[name]
                        _link_index = self._link_index_of[name]
                        self.sources[name] = linked_source
                        # Build a CDSView for linked graphs that have qualifiers.
                        _g_fdf = self._apply_graph_filter(g)
                        # The mask is over the link group's rows, the rows the
                        # source holds (WP-29 P0.11): sized to self.df it would
                        # misalign, and a facet or layer mask of the source's
                        # length would never intersect with it.
                        _df_idx_set = frozenset(_g_fdf.index)
                        _bool_mask = [
                            bool(i in _df_idx_set) for i in _link_index
                        ]
                        if not all(_bool_mask):
                            _qf = BooleanFilter(booleans=_bool_mask)
                            _linked_graph_views[name] = CDSView(filter=_qf)
                            self._register_view_filter(
                                linked_source, _qf,
                                [int(r) for r, keep in zip(
                                    linked_source.data[_ROW_ID_COLUMN],
                                    _bool_mask) if keep])
                        by_raw_lnk2 = (g.get("graph_options", {}).get("by") or "").strip()
                        if by_raw_lnk2:
                            # The QUALIFIED frame.  This was self.df, so a linked
                            # `if price > 4500, by(foreign)' faceted every row.
                            by_groups_lnk = self._expand_by_groups(
                                g, base_df=self._apply_graph_filter(g))
                            facet_entries_lnk = []
                            facet_masks_lnk   = []
                            for idx, (label, group_df) in enumerate(by_groups_lnk):
                                fkey = f"{name}__by__{idx}"
                                if group_df.attrs.get("_dash_total"):
                                    self._facet_total_keys.add(fkey)
                                self._facet_keys[fkey] = _dash_by_key_of(
                                    group_df, by_raw_lnk2)
                                _gidx = frozenset(group_df.index)
                                mask = [i in _gidx for i in _link_index]
                                facet_entries_lnk.append((fkey, label))
                                facet_masks_lnk.append((label, mask))
                            self._facet_map[name]   = facet_entries_lnk
                            self._facet_masks[name] = facet_masks_lnk
                    else:
                        g_vars      = DashRenderer._collect_graph_vars(self.df, g)
                        g_vars += [v for v in brush_kpi_vars if v not in g_vars]
                        filtered_df = self._apply_graph_filter(g)
                        self.sources[name] = self._make_source(
                            g_vars, df=filtered_df, rows=_grows.get(name))
        else:
            for g in graphs:
                # WP-33 33-07: the graph's own frame view (A-23).
                with self._dash_graph_frame(g.get("graph_options", {}).get("name", "")):
                    name   = g.get("graph_options", {}).get("name", "")
                    g_vars = DashRenderer._collect_graph_vars(self.df, g)
                    for fc in filters_cfg:
                        fv = fc.get("varname", "")
                        if fv and fv not in g_vars:
                            g_vars.append(fv)
                    g_vars += [v for v in brush_kpi_vars if v not in g_vars]
                    filtered_df = self._apply_graph_filter(g)
                    self.sources[name] = self._make_source(
                        g_vars, df=filtered_df, rows=_grows.get(name))

        # ---- 2b. Handle by() faceting on unlinked sources ----
        for g in graphs:
            # WP-33 33-07: the graph's own frame view (A-23).
            with self._dash_graph_frame(g.get("graph_options", {}).get("name", "")):
                name    = g.get("graph_options", {}).get("name", "")
                by_raw  = (g.get("graph_options", {}).get("by") or "").strip()
                if by_raw and name not in link_names:
                    base_src = self.sources.pop(name, None)
                    if base_src is None:
                        continue
                    # The QUALIFIED frame, not self.df.  Measured on ten rows:
                    # `if price > 4500, by(foreign)' faceted 5 + 4 observations
                    # when saved and the 2 + 3 that qualify when served.  The
                    # base source built in phase 2 was already qualified; the
                    # grouping simply did not start from it.
                    by_groups = self._expand_by_groups(
                        g, base_df=self._apply_graph_filter(g))
                    if len(by_groups) == 1 and by_groups[0][0] == "" and \
                            not by_groups[0][1].attrs.get("_dash_by_group"):
                        # No faceting (by() vars missing from df) OR all facet
                        # values are NaN (work_df became empty after dropna).
                        # In the all-missing case by_groups[0][1] is an empty
                        # DataFrame — build a zero-row source so the graph renders
                        # empty instead of falling back to the full original source.
                        if len(by_groups[0][1]) == 0:
                            self.sources[name] = self._make_source(
                                list(base_src.data.keys()), df=by_groups[0][1]
                            )
                        else:
                            self.sources[name] = base_src
                    else:
                        g_vars        = list(base_src.data.keys())
                        facet_entries = []
                        for idx, (label, group_df) in enumerate(by_groups):
                            fkey = f"{name}__by__{idx}"
                            if group_df.attrs.get("_dash_total"):
                                self._facet_total_keys.add(fkey)
                            self._facet_keys[fkey] = _dash_by_key_of(
                                group_df, by_raw)
                            # WP-54 TR-54.9a: a grid's panel holds its
                            # own plots' variables, not every panel's.
                            self.sources[fkey] = self._make_source(
                                _dash_panel_columns(
                                    g, idx, g_vars, self.df,
                                    [fc.get("varname", "")
                                     for fc in filters_cfg]
                                    + brush_kpi_vars),
                                df=group_df, rows=_grows.get(name))
                            facet_entries.append((fkey, label))
                        self._facet_map[name] = facet_entries
                        if _dash_table_spec(g.get("graph_options", {}),
                                            self._limits):
                            # WP-31 H2t (D6): the data table's own source,
                            # every panel's rows once (the Total panel's are
                            # theirs already), under the graph's name, so a
                            # filter move rewrites it as it rewrites a graph's.
                            _tb_idx = set()
                            for _lb, _gdf in by_groups:
                                if not _gdf.attrs.get("_dash_total"):
                                    _tb_idx.update(_gdf.index)
                            _qdf = self._apply_graph_filter(g)
                            self.sources[name] = self._make_source(
                                g_vars, df=_qdf[_qdf.index.isin(_tb_idx)],
                                rows=_grows.get(name))

        # ---- 3. Build figures ----
        for g in graphs:
            # WP-33 33-07: the graph's own frame view (A-23).
            with self._dash_graph_frame(g.get("graph_options", {}).get("name", "")):
                name = g.get("graph_options", {}).get("name", "")
                # The letters a by() graph's panels draw on their own scales
                # (WP-29 P0.2); empty for any other graph.
                _brs = _dash_by_rescale(
                    str(g.get("graph_options", {}).get("by", "") or ""))
                # Notes decided from the spec alone, raised here and, for the
                # served app, at build time (ServerAppBuilder._plan_graph_notes).
                for _nk, _nt in (_dash_unused_second_axis_notes(g)
                                 + _dash_by_range_notes(g)):
                    _dash_warn_once(_nk, _nt)
                if name in self._facet_map:
                    shared_src_render = self.sources.get(name)
                    masks_render      = self._facet_masks.get(name, [])
                    # WP-52 GB-6: a graph bar's panels keep every
                    # category of the whole graph (the Total panel's rows
                    # are the others' again).  WP-59: a counted type
                    # colours every panel on the whole graph's scale.
                    self.mapper._dash_by_whole = None
                    if any(str((_p or {}).get("type", "")).lower()
                           in ("gbar", "ghbar", "gdot", "gbox", "ghbox",
                               "gpie") + tuple(_DASH_EXTRA_TYPES)
                           for _p in g.get("plots") or ()
                           if isinstance(_p, dict)):
                        _shared = (shared_src_render is not None
                                   and name in link_names)
                        self.mapper._dash_by_whole = _dash_by_whole_rows([
                            ((shared_src_render.data,
                              masks_render[_i][1]
                              if _i < len(masks_render) else None)
                             if _shared else
                             (getattr(self.sources.get(_fk), "data", None),
                              None))
                            for _i, (_fk, _lb) in enumerate(
                                self._facet_map[name])
                            if _fk not in self._facet_total_keys])
                    for panel_idx_r, (fkey, label) in enumerate(self._facet_map[name]):
                        # D80 batch 7: twoway prints each note once a panel.
                        _dash_note_place(panel=panel_idx_r)
                        if shared_src_render is not None and name in link_names:
                            src = shared_src_render
                            if panel_idx_r < len(masks_render):
                                _, mask_r   = masks_render[panel_idx_r]
                                _pf = BooleanFilter(booleans=mask_r)
                                panel_view_r = CDSView(filter=_pf)
                                # The booleans are sized to the UNFILTERED frame;
                                # once the callback shortens the shared source
                                # they must be rebuilt, so record which rows
                                # belong to this panel.
                                _lids = list(
                                    shared_src_render.data[_ROW_ID_COLUMN])
                                self._register_view_filter(
                                    shared_src_render, _pf,
                                    [int(_lids[i]) for i, keep in enumerate(mask_r)
                                     if keep])
                            else:
                                panel_view_r = None
                        else:
                            src          = self.sources.get(fkey)
                            panel_view_r = None
                        if src is None:
                            continue
                        # D80 batch 8: the notes dash.ado printed for the
                        # first panel, again before a later panel's own.
                        _dash_by_notes(g, panel_idx_r)
                        try:
                            # The Total panel draws its own qualifiers' rows
                            # (_dash_total_spec).
                            g_panel = (_dash_total_spec(g)
                                       if fkey in self._facet_total_keys else g)
                            # WP-54 TR-54.9a: a panel grid's own plots.
                            g_panel = _dash_panel_spec(g_panel, panel_idx_r)
                            # WP-31 C12: the panel's own function points.
                            g_panel = _dash_fn_panel_spec(g_panel, panel_idx_r)
                            # WP-37 stat:PT-12: the panel's own fit points.
                            g_panel = _dash_fit_panel_spec(
                                g_panel, self._facet_keys.get(fkey),
                                fkey in self._facet_total_keys)
                            # WP-37 TR-13: the panel's own contour grid.
                            g_panel = _dash_contour_panel_spec(
                                g_panel, self._facet_keys.get(fkey),
                                fkey in self._facet_total_keys)
                            # WP-41 BY-28: cut at the first panel's cuts.
                            g_panel = _dash_by_zrange_spec(
                                g_panel, self._facet_zranges.get(name, {}),
                                panel_idx_r, name,
                                self._facet_zcuts.get(name, {}))
                            fig = self._make_figure(g_panel, src,
                                                    facet_view=panel_view_r,
                                                    rescale=_brs)
                            # The label is a row of its own under the graph's
                            # title(), merged with subtitle() (WP-30 P1.15a).
                            _dash_by_panel_label(
                                fig, label, g.get("graph_options", {}),
                                self.scheme,
                                getattr(self, "_reported_subopts", None), name)
                            if name in link_names:
                                _dash_dim_nonselection(fig, self._brush_alpha)
                                fig._dash_link_group = self._link_group_of[name]
                            self.figures[fkey] = fig
                        except Exception as exc:
                            raise RuntimeError(
                                f"dash_render: failed to build facet figure '{fkey}': {exc}"
                            ) from exc
                    self.mapper._dash_by_whole = None
                    _dash_note_place(panel=None)
                    # D80 batch 8: by()'s own sub-options' notes, once, last.
                    _dash_by_notes(g, after=True)
                    # twoway draws a by() graph's panels on one scale per axis,
                    # over all their data, unless rescaled; one range object is
                    # shared, then the panels are ticked on it
                    # (_dash_share_by_scales); the served app runs the same
                    # helper.
                    _dash_share_by_scales(
                        [self.figures[fk] for fk, _ in self._facet_map[name]
                         if fk in self.figures], _brs)
                    # by()'s overall text, once over the panels (WP-30
                    # P1.15a): carried by the first panel to _dash_layout_cell.
                    _first = next((self.figures[fk] for fk, _ in
                                   self._facet_map[name] if fk in self.figures),
                                  None)
                    if _first is not None:
                        _go = g.get("graph_options", {})
                        _bv = [v for v in _dash_parse_by(
                            str(_go.get("by", "") or ""), warn=False)[0].split()
                            if v in self.df.columns]
                        _first._dash_by_chrome = _dash_by_chrome(
                            _go, _bv, self.variable_labels,
                            # the graph's own scheme() where it has one
                            getattr(_first, "_dash_scheme", None)
                            or self.scheme,
                            getattr(self, "_reported_subopts", None), name)
                        # WP-31 H2t (D6): one data table under the grid.
                        _tspec = _dash_table_spec(_go, self._limits)
                        _tsrc = self.sources.get(name)
                        if _tspec and _tsrc is not None:
                            if name in link_names:
                                # A copy of the panels' rows of the link
                                # group's source, which the move keeps by row
                                # identity (_collect_derived_sources).
                                _lix = self._link_index_of[name]
                                _tmask = np.zeros(len(_lix), dtype=bool)
                                for (_fk, _lb), (_l2, _m) in zip(
                                        self._facet_map[name],
                                        self._facet_masks.get(name, [])):
                                    if _fk not in self._facet_total_keys:
                                        _tmask |= np.asarray(_m, dtype=bool)
                                _tsrc = self._dash_table_copy(
                                    g, self.df.loc[_lix[_tmask]])
                            _dash_data_table(
                                _first, self._dash_table_columns(g), _tspec,
                                source=_tsrc)
                else:
                    src = self.sources.get(name)
                    if src is None:
                        continue
                    # For linked graphs with if_expr/in_expr, apply a CDSView so
                    # the qualifier mask is honoured without filtering the shared source.
                    _qual_view = _linked_graph_views.get(name) \
                        if "_linked_graph_views" in dir() else None
                    try:
                        _fig = self._make_figure(g, src, facet_view=_qual_view,
                                                 rescale=_brs)
                        if name in link_names:
                            _dash_dim_nonselection(_fig, self._brush_alpha)
                            _fig._dash_link_group = self._link_group_of[name]
                        self.figures[name] = _fig
                        # WP-31 H2t: the graph's data table, under its figure.
                        _tspec = _dash_table_spec(g.get("graph_options", {}),
                                                  self._limits)
                        _shr = next(
                            (r for r in _fig.renderers
                             if getattr(r, "_dash_shape_table", None)),
                            None) if _tspec else None
                        if _shr is not None:
                            # WP-52 SE-3: an aggregated graph's table lists
                            # one row per drawn shape, from the shapes'
                            # own source, which a recount rewrites.
                            _sht = _shr._dash_shape_table
                            _shm = np.zeros(len(next(iter(
                                _shr.data_source.data.values()))), dtype=bool)
                            _shm[_sht["rows"]] = True
                            _dash_data_table(
                                _fig, list(zip(_sht["columns"],
                                               _sht["titles"])), _tspec,
                                source=_shr.data_source, mask=_shm,
                                fields=_sht["columns"])
                        elif _tspec and name in link_names:
                            # A linked graph draws the link group's source,
                            # through views a move rebuilds: the table lists a
                            # copy of the graph's own rows, which a move keeps
                            # by row identity (_collect_derived_sources).
                            _dash_data_table(
                                _fig, self._dash_table_columns(g), _tspec,
                                source=self._dash_table_copy(
                                    g, self._apply_graph_filter(g)))
                        elif _tspec:
                            _tb = _dash_data_table(
                                _fig, self._dash_table_columns(g), _tspec)
                            _vr = (getattr(_tb[1], "_dash_view_rows", None)
                                   if _tb else None)
                            if _vr is not None and \
                                    _ROW_ID_COLUMN in _tb[1].source.data:
                                # The first layer draws its own if/in through
                                # a view a move rebuilds; the table lists a
                                # copy of those rows, which a move keeps by
                                # row identity (_collect_derived_sources), as
                                # the served table keeps its layer's rows.
                                _ids = _tb[1].source.data[_ROW_ID_COLUMN]
                                _lab = {v: k for k, v in
                                        self._row_rank_map().items()}
                                _dash_data_table(
                                    _fig, self._dash_table_columns(g), _tspec,
                                    source=self._dash_table_copy(
                                        g, self.df.loc[[_lab[int(_ids[i])]
                                                        for i in _vr]]))
                    except Exception as exc:
                        raise RuntimeError(
                            f"dash_render: failed to build figure '{name}': {exc}"
                        ) from exc

        # ---- 3e. Every canvas text drawn as typed (WP-30 P1.11a) ----
        # Last: every figure, by() panel title and shared by() scale is
        # built, and _build_filter_widgets (_stale_cue_args) has not yet
        # copied the legend text the saved filter script writes back.
        _gtf = getattr(self.mapper, "_dash_gt_fonts", None)
        _dash_finish_graph_text(self.figures, _gtf)
        _dash_finish_graph_text(
            _dash_by_chrome_figures(self.figures, self._facet_map), _gtf)
        # A line of width zero is not painted (BUGS.md, 12dec2026).
        _dash_unpaint_zero_lines(self.figures)

        # ---- 3f. by()'s shared axes and keys (WP-30 P1.15c) ----
        # After the text pass, so the titles, keys and panel labels the
        # side cells and label boxes copy are final; carried by the first
        # panel to _dash_layout_cell.
        for g in graphs:
            _go = g.get("graph_options", {})
            _nm = _go.get("name", "")
            if _nm not in self._facet_map:
                continue
            _gs = str(_go.get("scheme", "") or "").strip()
            _sch = self.scheme if not _gs else self._scheme_for(
                _dash_scheme_choice(_gs, "graph",
                                    getattr(self, "_scheme_dirs", ())),
                f"graph {_nm or '(unnamed)'}")
            _dash_by_side(
                [self.figures[fk] for fk, _ in self._facet_map[_nm]
                 if fk in self.figures], _go, _sch,
                getattr(self, "_reported_subopts", None), _nm)


    def _build_kpi_html(self, kpis: list) -> None:
        """Phase 4 of render(): build KPI Div widgets and store in self.kpi_divs.

        One card per KPI, recomputing the display value from the loaded
        DataFrame so the ``fmt`` format string is applied correctly -- as
        the served app builds it.  A KPI's ``update`` names how the card
        follows the dashboard (filter, brush or both), never a graph: this
        read it as a by() graph's name and drew a card per panel when one
        matched, so a by() graph named ``filter`` split every default KPI on
        the saved page alone, into cards that never recomputed, and that
        showed a placeholder over a linked graph (measured 23sep2026).

        Reads:  self.df
        Writes: self.kpi_divs
        """
        for kpi in kpis:
            name = kpi.get("name", "kpi")
            kpi["name"] = name  # ensure name key present in def

            stat = kpi.get("stat", "")
            varname = kpi.get("var") or kpi.get("varname", "")

            kpi_copy = dict(kpi)
            # A hand-edited fmt() the page cannot write (dash kpi refuses
            # it): the card shows %9.0g, said once (WP-28, GAPS2 E1).
            _kfmt = str(kpi.get("fmt", "") or "").strip()
            if _kfmt and _dash_fmt_refusal(_kfmt) is not None:
                _dash_warn_once(
                    ("kpi-format", name),
                    f"dash: KPI '{_dash_display(name)}': "
                    f"fmt({_dash_display(_kfmt)}) cannot be written by the "
                    f"dashboard; shown in %9.0g.")
            if stat and varname and varname in self.df.columns:
                try:
                    # Honour the KPI's own if/in qualifier.  Stata computes
                    # the right value and stores it; this recompute used to
                    # run on the FULL frame and overwrite it, so `dash kpi
                    # mean(mpg) if foreign==1` displayed the unconditional
                    # 21.2973 where Stata's summarize reports 24.7727.
                    _kdf = self._apply_graph_filter(kpi)
                    raw_val = self._compute_kpi_stat_on_df(
                        _kdf, stat, varname, kpi.get("wexp", "") or "",
                        kpi.get("weight", "") or "")
                    kpi_copy["value"] = self._format_kpi_value(
                        raw_val, self._effective_kpi_fmt(kpi, varname),
                        varname, stat
                    )
                except (ValueError, KeyError, TypeError):
                    if not kpi_copy.get("value"):
                        kpi_copy["value"] = kpi.get("display", "")
            elif not kpi_copy.get("value"):
                kpi_copy["value"] = kpi.get("display", "")
            self.kpi_divs[name] = self._make_kpi_div(kpi_copy)

    def _kpi_callback_config(self, kname: str, kdef: dict) -> dict:
        """One KPI's payload for a JS recompute callback.

        Extracted so the filter path and the brush path cannot disagree.
        Every field has to match what the initial render did -- the format,
        the colour, the qualifier -- or the card changes the moment the user
        touches anything.

        Args:
            kname: The KPI's registered name.
            kdef:  Its specification dict.

        Returns:
            One entry of the JS side's ``kpi_config``.
        """
        kstat = kdef.get("stat", "mean")
        kvar = kdef.get("var") or kdef.get("varname", "")
        # The SAME resolution the initial render uses, or the card changes
        # shape on the first interaction.
        kfmt = self._effective_kpi_fmt(dict(kdef, stat=kstat), kvar)
        # A KPI carrying its own if/in must keep carrying it.  The callback
        # works on row identities, so the qualifier travels as the set of
        # rows it selects rather than as an expression -- no evaluator in the
        # browser, nothing to inject into.  Only a qualified KPI pays for it.
        qual_ids = self._kpi_qualifier_row_ids(kdef)
        _kpi_text_color = _sanitize_css_color(
            getattr(self.scheme, "text_color", "") or "#000000", "#000000")
        return {
            "name": kname,
            # The value div's id, as _dash_kpi_card_html escapes it, so the
            # JS rebuild can emit the same `id="kpi_val_<name>"'.
            "name_html": html.escape(kname or "kpi"),
            "stat": kstat,
            "varname": kvar,
            # The effective format and the storage type, for dash_fmt_text
            # (WP-28, GAPS2 E1).  Data only: JSON-encoded into
            # kpi_config_json, never into the callback's code or a style.
            "fmt": _dash_dp_fmt(kfmt or "%9.0g", getattr(self, "dp",
                                                         "period")),
            "storage": getattr(self, "storage_types", {}).get(kvar, "") or "",
            "has_qual": qual_ids is not None,
            "qual_ids": qual_ids if qual_ids is not None else [],
            # The KPI's weight (WP-31 H2k): its column and class, data
            # only; a name dash kpi proved a numeric variable.
            "wvar": str(kdef.get("wexp", "") or ""),
            "wkind": str(kdef.get("weight", "") or ""),
            # A statistic of a date variable whose result is itself a date
            # has to be re-rendered as a date, not as a number of ms.
            "datekind": (
                getattr(self, "date_vars", {}).get(kvar, "")
                if _dash_kpi_date_valued(kstat)
                else ""
            ),
            # The Stata date kind every value is converted to before the
            # statistic is taken, "" for a count or a non-date (WP-29
            # P0.20).  Data only: a kind from _STATA_DATE_KINDS, JSON
            # encoded, never interpolated into code.
            "unitkind": _dash_kpi_unit_kind(
                kstat, (getattr(self, "date_vars", {}) or {}).get(kvar, "")),
            # HTML-escaped to prevent DOM XSS when the callback rebuilds
            # kpi_div.text by string concatenation.
            "title": html.escape(kdef.get("title", "") or ""),
            "subtitle": html.escape(kdef.get("subtitle", "") or ""),
            # Sanitised, not merely escaped: these are interpolated into a
            # style attribute, where html.escape does not stop a CSS property
            # injection.  The SAME resolver and the SAME defaults as the
            # initial render (_dash_kpi_card_html): the value falls back to
            # the scheme's `color text', and an absent bgcolor() is '' so
            # the rebuild writes no background and the class rule applies.
            "text_color": _kpi_text_color,
            "color": _resolve_kpi_color(kdef.get("color", "") or "",
                                        _kpi_text_color, "color"),
            "bgcolor": _resolve_kpi_color(kdef.get("bgcolor", "") or "",
                                          "", "bgcolor"),
        }

    def _brush_filter_views(self):
        """brush(filter)'s views (WP-31 H2l): per link group, every
        renderer of its figures drawing rows (a source with the row
        identity) gets an ``IndexFilter`` -- ``indices`` None, every row --
        intersected with the view it already has, which a filter move
        keeps rebuilding; the brush script writes ``indices``.  Built here,
        in Python: the page loads no ``bokeh-api`` and has no model
        constructor.  Also each group figure's data table.

        Returns:
            ``({group: [[IndexFilter, source], ...]}, {group: [DataTable]})``.
        """
        from bokeh.models import AllIndices, IndexFilter, IntersectionFilter
        views: dict = {}
        tables: dict = {}
        for fig in self.figures.values():
            k = getattr(fig, "_dash_link_group", None)
            if k is None:
                continue
            for r in getattr(fig, "renderers", []) or []:
                ds = getattr(r, "data_source", None)
                view = getattr(r, "view", None)
                if (ds is None or view is None
                        or _ROW_ID_COLUMN not in getattr(ds, "data", {})):
                    continue
                flt = IndexFilter(indices=None, tags=["dash_brush_view"])
                old = view.filter
                view.filter = (flt if old is None or isinstance(old, AllIndices)
                               else IntersectionFilter(operands=[old, flt]))
                views.setdefault(k, []).append([flt, ds])
            tb = getattr(fig, "_dash_table", None)
            if tb and tb[1] is not None:
                tables.setdefault(k, []).append(tb[1])
        return views, tables

    def _wire_brush_callbacks(self, kpis: list) -> int:
        """Attach a selection callback for every ``update(brush|both)`` KPI.

        ``dash.sthlp`` documents the mode and its standalone-vs-server table
        claims it works in standalone HTML.  Nothing was attached to any
        source's ``selected`` property, and the mode also excluded the KPI
        from the filter callback, so such a card recomputed on nothing at
        all.  Server mode already implements the same rule.

        Args:
            kpis: The spec's KPI list.

        Returns:
            How many callbacks were attached.  Zero leaves the document
            byte-identical to a dashboard with no brush KPI.
        """
        defs = {k.get("name", ""): k for k in kpis}
        # Under brush(filter) every card follows a selection, and every
        # view of a link group hides the rows it leaves out (WP-31 H2l).
        _bf = getattr(self, "_brush_mode", "highlight") == "filter"
        cfg: list = []
        divs: list = []
        for kname, kdiv in self.kpi_divs.items():
            kdef = defs.get(kname, {})
            if not _bf and kdef.get("update", "filter") not in (
                    "brush", "both"):
                continue
            cfg.append(self._kpi_callback_config(kname, kdef))
            divs.append(kdiv)
        # Histogram bars whose rows a selection reaches (WP-31 H2l):
        # (bars' source, the layer's own source).
        _bin_layers: list = []
        for _f in self.figures.values():
            for _r in getattr(_f, "renderers", []) or []:
                _raw = getattr(_r, "_dash_bin_raw", None)
                if _raw is not None:
                    _bin_layers.append((_r.data_source, _raw))
        if not cfg and not _bf:
            # No card follows a brush: only bars over a link group's
            # source, whose selection the group's other graphs show.
            _bin_layers = [(b, raw) for b, raw in _bin_layers
                           if getattr(raw, "_dash_link_source", False)]
            if not _bin_layers:
                return 0

        # The helper lives in _FILTER_JS; concatenating puts it in scope
        # without giving the brush path its own copy of the arithmetic.
        _helpers = _FILTER_JS[
            _FILTER_JS.index("// ---- KPI recompute, shared by"):
            _FILTER_JS.index("dash_apply_kpis(new_data,")
        ]
        # And what that slice uses but does not hold: the parsed kpi_config,
        # which _FILTER_JS reads from kpi_config_json near its top, and
        # dash_pctl, which it declares further down.  Without them every
        # selection on a saved page threw "ReferenceError: kpi_config is not
        # defined" and no update(brush) or update(both) card ever followed a
        # brush; the test of it supplied kpi_config in its own harness
        # (measured 23sep2026, test_help_claims_4.py).
        _pctl = _FILTER_JS[
            _FILTER_JS.index("function dash_pctl("):
            _FILTER_JS.index("// Stata's kernels ([R] kdensity)")
        ]
        # WP-52 SE-4: which shapes hold a selected row, on a page that
        # wires a graph family's shapes; any other page keeps its script.
        _picks = (_DASH_SHAPE_PICKS_JS if any(
            _DASH_RP + "_members" in b.data for b, _raw in _bin_layers)
            else "")
        code = (
            'const ROW_ID = "%s";\n' % _ROW_ID_COLUMN
            + "const kpi_config = JSON.parse(kpi_config_json);\n"
            + _picks + _DASH_FMT_JS + _helpers + _pctl + _BRUSH_JS
        )

        # And every copy of rows a glyph draws from that holds what a card
        # reads -- its variable and the row identity.  A scatter with a
        # missing value draws from such a copy, and a brush on it reached
        # no script at all (BUGS.md, measured 24sep2026 on auto).
        _need = {c.get("varname") for c in cfg if c.get("varname")}
        _need |= {c.get("wvar") for c in cfg if c.get("wvar")}
        _need.add(_ROW_ID_COLUMN)
        _brushable = list(self.sources.values())
        for _der_list in getattr(self, "derived_source_registry",
                                 {}).values():
            _brushable.extend(s for s in _der_list
                              if _need <= set(s.data))
        # WP-31 H2l: one page-level state, a column per brushed source,
        # so concurrent selections intersect by row identity.
        _bstate = ColumnDataSource(data={}, name="dash_brush_state")
        _keys: dict = {}
        _peers: dict = {}
        for src in _brushable:
            if id(src) not in _keys and _ROW_ID_COLUMN in src.data:
                _keys[id(src)] = "s%d" % len(_keys)
                _peers[_keys[id(src)]] = src
        if not cfg and not _bf:
            # Only the bars are wired (above); the source each selects
            # is the group's, whose other graphs show the selection.
            _brushable = []
        _bin_raw = {id(b): raw for b, raw in _bin_layers}
        _brushable.extend(b for b, _raw in _bin_layers)
        _views_of, _tables_of = (self._brush_filter_views() if _bf
                                 else ({}, {}))
        n = 0
        seen: set = set()
        for src in _brushable:
            if id(src) in seen:
                continue
            seen.add(id(src))
            _grp = getattr(src, "_dash_link_group", None)
            try:
                src.selected.js_on_change("indices", CustomJS(
                    args={
                        "brush_source": src,
                        "kpi_config_json": json.dumps(cfg),
                        "kpi_divs": divs,
                        "raw_source": _bin_raw.get(id(src)),
                        "brush_state": _bstate,
                        "src_key": _keys.get(id(src), ""),
                        "brush_peers": _peers,
                        "brush_filter": bool(_bf),
                        "brush_views": _views_of.get(_grp, []),
                        "tables": _tables_of.get(_grp, []),
                    },
                    code=_dash_js_guarded(code),
                ))
                n += 1
            except (AttributeError, ValueError):
                continue
        # WP-31 H1: a brush script's failure is written into the page's
        # error line, the filter row's, when the page has one.
        _err = getattr(self, "error_status_div", None)
        if _err is not None:
            for src in _brushable:
                for _bcb in src.selected.js_property_callbacks.get(
                        "change:indices", []):
                    if "dash_report_js_error(e)" in (_bcb.code or ""):
                        _bcb.args["dash_error_status"] = _err
        return n

    def _build_filter_widgets(
        self,
        filters_cfg: list,
        link_names: list,
        kpis: list,
    ) -> list:
        """Phase 5 of render(): build filter widgets and wire multi-filter callbacks.

        For each filter spec, creates the appropriate Bokeh widget (Select,
        Slider, or RangeSlider) and a CustomJS callback that re-applies all
        active filter conditions on every widget change.  Each widget is
        judged from the rows its targets select (WP-29 P0.11: the graphs,
        link group and cards it applies to, the plan's ``filter_rows``),
        read from ``self.df``, never from a graph's source.

        Reads:  self.df, self.sources, self.kpi_divs, self.agg_source_registry
        Writes: self.filter_widgets, self.filter_callbacks

        Returns:
            Ordered list of Bokeh widget objects to place in the filter row.
        """
        filter_row_widgets: list = []
        # Track filter specs that actually produced a widget+callback, in the
        # same order as self.filter_callbacks.  Specs whose variable is missing
        # from the data are skipped and must NOT appear here, otherwise
        # zip(built_filter_specs, filter_callbacks) would pair the wrong spec
        # with the wrong callback and apply incorrect exclude() lists.
        built_filter_specs: list = []

        # The source each callback falls back to writing, _FILTER_JS's
        # `source': the link group's, else the first one registered.  It
        # carries the callback and decides nothing about the widget.  Whether
        # a filter gets a widget, and its type, options and range, are the
        # rows its targets select (WP-29 P0.11), read from self.df --
        # never from this source, which is one graph's rows: under
        # that graph's own if/in, or when it is a by() panel or the graph
        # after one, a subset, and it can be empty.  They were read from it:
        # measured 23sep2026, g1 `if price > 1000000' (no rows) and
        # filter(price, type(range)) or type(slider) gave the saved page no
        # widget ("requires numeric data": an empty column has no numeric
        # type), and a dashboard of KPIs alone, which has no such source,
        # refused every filter as "not in the data", while the served app,
        # which reads its whole frame, built each one
        # (test_filter_widget_data.py).
        if link_names and link_names[0] in self.sources:
            fsource = self.sources[link_names[0]]
        else:
            fsource = next(iter(self.sources.values()), None)

        # The rows each filter reaches, aligned with filters_cfg (the plan
        # was computed from this list; WP-29 P0.11).
        _frows = (getattr(self, "_embed", None) or {}).get("filter_rows", [])
        # The page's one filter callback (_dash_filter_callback), made by
        # the first widget that filters and hung by every other on its own
        # event; a greyed-out widget hangs none.
        _shared_cb = None
        for _fi, fc in enumerate(filters_cfg):
            fvar    = fc.get("varname", "")
            ftype   = fc.get("type", "dropdown")
            excludes = fc.get("exclude", [])

            if fvar not in self.df.columns:
                _dash_warn_filter_missing(fvar)
                continue
            if fsource is None:
                # No graph: the filter recomputes the KPI cards.  The script
                # writes its `source' when no graph owns it, so it gets one
                # that nothing draws rather than null.
                fsource = ColumnDataSource(data={})

            # Resolve value labels (standard Stata format or direct-by-varname)
            vlabels = _dash_value_labels_for(fvar, self.value_labels,
                                             self.value_label_names)

            # Resolve filter widget title:
            #   1. explicit label() option from the filter spec
            #   2. Stata variable label (e.g. "Repair record 1978")
            #   3. variable name (final fallback)
            flabel = _dash_filter_base_title(fc.get("label"),
                                             self.variable_labels, fvar)
            # A dropdown over the option limit on a numeric or date
            # variable is drawn as a range; the spec the page's script
            # filters by must say so too, or it would test a slider's
            # [lo, hi] as a category.
            # The rows its targets select: an observation every if/in
            # excludes adds no option or bound, and an empty reach draws the
            # shared builder's empty widget (the dtype is kept).
            # A graph that reads fvar from its frame's split column offers
            # that column's values (WP-33 33-07, DECISIONS A-27).
            _fcol = _dash_filter_frame_column(
                self.df, fvar, getattr(self, "frame_cols", None) or {},
                (getattr(self, "_embed", None) or {}).get("graph_rows", {}))
            if _fi < len(_frows):
                _fcol = _fcol[_frows[_fi].reindex(
                    self.df.index, fill_value=False).to_numpy(dtype=bool)]
            _eff = _dash_filter_effective_type(
                ftype, fvar, _fcol, self._limits["filter_options"])
            if _eff != ftype:
                ftype = _eff
                fc = dict(fc, type=_eff)
            if ftype in ("dropdown", "multi"):
                _bd = (FilterBuilder.build_dropdown if ftype == "dropdown"
                       else FilterBuilder.build_multi)
                widget, cb = _bd(
                    fvar, fsource, None, vlabels,
                    exclude_names=excludes,
                    label=flabel,
                    column=_fcol,
                    max_options=self._limits["filter_options"],
                    fmt=getattr(self, "formats", {}).get(fvar, ""),
                    storage=getattr(self, "storage_types", {}).get(fvar, ""),
                    fmt_cache=getattr(self, "_fmt_models", None),
                    date_kind=getattr(self, "date_vars", {}).get(fvar, ""),
                    callback=_shared_cb,
                )
            elif ftype in ("slider", "range"):
                # A range or slider needs a numeric or date variable: a
                # string one is skipped with this note, as the served app
                # skips it -- the variable's type in the data, by the test
                # the shared widget builder applies.
                if not _dash_filter_rangeable(_fcol):
                    warnings.warn(
                        f"dash: filter '{fvar}' type '{ftype}' requires numeric "
                        f"data; skipping widget (use type(dropdown) for string "
                        f"columns).",
                        stacklevel=2,
                    )
                    continue
                _build = (FilterBuilder.build_slider if ftype == "slider"
                          else FilterBuilder.build_range)
                widget, cb = _build(
                    fvar, fsource, None, exclude_names=excludes,
                    label=flabel,
                    date_kind=getattr(self, "date_vars", {}).get(fvar, ""),
                    column=_fcol,
                    fmt=getattr(self, "formats", {}).get(fvar, ""),
                    storage=getattr(self, "storage_types", {}).get(fvar, ""),
                    fmt_cache=getattr(self, "_fmt_models", None),
                    direction=fc.get("direction") or "ltr",
                    callback=_shared_cb,
                )
            else:
                _dash_warn_filter_type(fvar, ftype)
                continue
            if _shared_cb is None and cb.code == _FILTER_JS:
                _shared_cb = cb

            filter_row_widgets.append(widget)
            if ftype == "slider" and isinstance(fc.get("play"), dict):
                # WP-60 60-08: the slider's play button, beside it.
                filter_row_widgets.append(_dash_tool_play(widget, fc["play"]))
            self.filter_widgets.append(widget)
            self.filter_callbacks.append(cb)
            built_filter_specs.append(fc)  # record only successfully-built specs

        # Wire multi-filter state into every callback.
        # Each callback gets orig_source, all_widgets, filter_specs_json,
        # kpi_config_json, kpi_divs, agg_sources, agg_configs_json so it can
        # re-apply all active filter conditions on every widget change.
        # The unfiltered data every callback reads, held in ONE
        # ColumnDataSource rather than serialised into each callback's args.
        #
        # This used to be `json.dumps(_orig_data)' computed inside the
        # per-callback loop below, so Bokeh wrote a full copy of the dataset
        # into the document for every filter widget -- and because each
        # filter also adds a column to every copy, the growth was quadratic
        # in the filter count. Measured on 8,000 rows x 6 columns: 1.63 MB
        # with no filters, 11.47 MB with five. Bokeh serialises a model once
        # and refers to it by id, so a shared source appears once.
        _orig_data: dict = {}
        # Built when a callback will read it; a dashboard whose filters all
        # failed has none, and the CSV download below builds its own.
        if built_filter_specs:
            # The page's rows (WP-29 P0.11), not the first graph's source.
            # Under by() that source is one facet and under a graph-level
            # `if' it is the qualified rows, while the KPI recompute reads
            # this snapshot.  Measured: by(foreign) left it with five of ten
            # rows.  Every source is masked by row identity against it.  It
            # holds the rows the graphs, cards and filters select, each
            # column blanked where nothing reads it, and every column, so
            # its shape is the frame's.
            _snap = _dash_embed_frame(self.df, self._embed,
                                      list(self.df.columns))
            for _col in _snap.columns:
                _orig_data[str(_col)] = [DashRenderer._to_serialisable(v)
                                         for v in _snap[_col]]
            _orig_data[_ROW_ID_COLUMN] = list(self._row_ids_for(_snap))
        _orig_snapshot = ColumnDataSource(_orig_data)

        # One snapshot model per graph source, shared by every callback that
        # is not excluding that graph.
        _snapshot_of: "dict[int, ColumnDataSource]" = {}
        for _gsrc in self.sources.values():
            if id(_gsrc) in _snapshot_of:
                continue
            _snapshot_of[id(_gsrc)] = ColumnDataSource({
                _col: [DashRenderer._to_serialisable(v) for v in _arr]
                for _col, _arr in _gsrc.data.items()
            })

        # Build filter_specs from only the successfully-built specs so that
        # JS callbacks index all_widgets correctly (1:1 correspondence).
        # Include per-widget sentinel so _FILTER_JS can check the right
        # "no filter" value — the sentinel may differ from '__all__' when
        # real data contains that literal string.  GAPS2 X1: a dropdown
        # spec also carries "numeric" (compare as a number, not text) and,
        # on a numeric column, "groups" -- [[value, member, ...], ...],
        # each entry opening with the value the widget carries for it
        # (DISCOVERY Q26) -- as the served _dash_frame_filter_mask hands
        # the same dash_filter_mask its specs.
        _filter_specs: list = []
        for _fc, _w in zip(built_filter_specs, self.filter_widgets):
            _entry = {
                "varname":  _fc.get("varname", ""),
                "type":     _fc.get("type", "dropdown"),
                "sentinel": getattr(_w, "_dash_sentinel", "__all__"),
            }
            # WP-35 DT-19: the code columns' prefix when not the default
            # (dash_filter_mask reads it; absent, its own default).
            if _dash_filter_code_prefix() is not None:
                _entry["code_prefix"] = _dash_filter_code_prefix()
            if getattr(_w, "_dash_unit", ""):
                # A period slider's unit: both masks compare its period
                # numbers (WP-28 S12).
                _entry["unit"] = _w._dash_unit
            if getattr(_w, "_dash_missing", None) is not None:
                # The "(missing)" option's value (WP-31 H2f), read from
                # the widget, as the served mask reads it.
                _entry["missing_sentinel"] = _w._dash_missing
            if _entry["type"] == "multi":
                _entry["multi_values"] = dict(
                    getattr(_w, "_dash_multi_values", None) or {})
            if _entry["type"] in ("dropdown", "multi"):
                _entry["numeric"] = bool(getattr(_w, "_dash_numeric", False))
                _w_groups = getattr(_w, "_dash_groups", None)
                if _w_groups:
                    # Each entry opens with the value the widget carries
                    # for it (DISCOVERY Q26), then every other value that
                    # shares its display text (WP-28 S12).
                    _entry["groups"] = [list(_members)
                                       for _members in _w_groups.values()]
            _filter_specs.append(_entry)

        _kpi_defs_by_name: dict = {k.get("name", ""): k for k in kpis}
        # A by() graph's panels answer to its name in exclude(), as in the
        # served recompute (_dash_excluded).
        _owner_of: dict = {fkey: gname
                           for gname, entries in self._facet_map.items()
                           for fkey, _label in entries}

        # GAPS2 E2: every target's "use" -- the indices into built_filter_
        # specs (and _filter_specs/all_widgets, which line up with it) of
        # the filters whose exclude() does not remove the target -- is a
        # property of the target and the WHOLE filter set, not of which
        # widget moved.  It is computed ONCE here and every callback reads
        # the SAME lists: before this fix each callback wrote only the
        # rows its OWN trigger's exclude() list allowed, masked by every
        # widget regardless, so a graph excluded from one filter kept
        # whatever the last OTHER filter's move had written it.
        def _use_for(target, members=None):
            return [_fi for _fi, _fc in enumerate(built_filter_specs)
                   if _dash_filter_applies(
                       target, [str(x) for x in _fc.get("exclude", [])],
                       _owner_of, members)]

        # One entry per graph name sharing a source's identity (a link
        # group's members share ONE ColumnDataSource object).
        _members_of_id: "dict[int, list]" = {}
        for _gsrc_name, _gsrc in self.sources.items():
            _members_of_id.setdefault(id(_gsrc), []).append(_gsrc_name)

        _graph_srcs_all: list = []
        _graph_use_all: list = []
        _excluded_srcs_all: list = []
        _listed_ids: set = set()
        for _gsrc_name, _gsrc in self.sources.items():
            if id(_gsrc) in _listed_ids:
                continue
            _listed_ids.add(id(_gsrc))
            _use_i = _use_for(_gsrc_name, _members_of_id[id(_gsrc)])
            if _use_i:
                _graph_srcs_all.append(_gsrc)
                _graph_use_all.append(_use_i)
            else:
                # No filter applies (every one excludes it, or every
                # member of its link group does): the fallback to the
                # primary `source' must never touch it either.
                _excluded_srcs_all.append(_gsrc)

        # Each facet/qualifier CDSView, with the row identities that
        # belong to it, so the callback can rebuild its BooleanFilter
        # after the source it is over has been shortened.
        _view_filters_all = self._view_filter_args(_graph_srcs_all)

        # Build per-source original snapshots (indexed parallel to
        # all_graph_sources) so _FILTER_JS can rebuild filtered data for
        # each source using its own column schema.  Without this, assigning
        # a single new_data (built from the primary source) to all sources
        # drops columns that belong to secondary sources only — corrupting
        # unlinked graphs whose schemas differ from the primary source.
        _graph_srcs_orig_all = [_snapshot_of[id(_gsrc)]
                                for _gsrc in _graph_srcs_all]

        # A target every filter excludes is left exactly as it was drawn --
        # the same rule the graph-source loop above applies -- rather than
        # redrawn to the unconditional value: no filter ever touches it
        # (test_saved_filter_layers.py::TestTheCollectedCopies::
        # test_an_excluded_graphs_copies_are_not_written pins this for a
        # derived copy).
        _agg_srcs_all: list = []
        _agg_cfgs_all: list = []
        # WP-31 B4d: the contour colour keys the refit moves, each config
        # naming its own by position (``key``).
        _contour_keys_all: list = []
        _bars = getattr(self, "_contour_bars", {})
        # WP-42 LT-22: contourline's level legends, by position (``lkey``).
        _contour_legs_all: list = []
        _legs = getattr(self, "_contour_legends", {})

        # WP-31 H6: the CI outlines the refit redraws, each config naming
        # its own by position (``outline``).
        _outlines_all: list = []
        _outl = getattr(self, "_ci_outlines", {})
        # WP-32: the fits' evaluation extents, by position (``evalext``).
        _fext_all: list = []
        _fext = getattr(self, "_fit_extents", {})
        for _gname, _agg_list in self.agg_source_registry.items():
            _use_i = _use_for(_gname)
            if not _use_i:
                continue
            for _agg_cds, _agg_cfg in _agg_list:
                _agg_srcs_all.append(_agg_cds)
                # A copy: the SAME cfg dict may be read elsewhere for the
                # initial draw, and "use" is only meaningful to the filter
                # script.
                _agg_cfgs_all.append(dict(_agg_cfg, use=_use_i))
                if id(_agg_cds) in _bars:
                    _agg_cfgs_all[-1]["key"] = len(_contour_keys_all)
                    _contour_keys_all.append(_bars[id(_agg_cds)])
                if id(_agg_cds) in _legs:
                    _agg_cfgs_all[-1]["lkey"] = len(_contour_legs_all)
                    _contour_legs_all.append(_legs[id(_agg_cds)])

                if id(_agg_cds) in _outl:
                    _agg_cfgs_all[-1]["outline"] = len(_outlines_all)
                    _outlines_all.append(_outl[id(_agg_cds)])
                if id(_agg_cds) in _fext:
                    _agg_cfgs_all[-1]["evalext"] = len(_fext_all)
                    _fext_all.append(_fext[id(_agg_cds)])

        # The copies of rows a mapper built, each with its own snapshot,
        # and its own "use".
        _der_srcs_all: list = []
        _der_use_all: list = []
        for _gname, _der_list in getattr(
                self, "derived_source_registry", {}).items():
            _use_i = _use_for(_gname)
            if not _use_i:
                continue
            for _dsrc in _der_list:
                if any(_dsrc is _s for _s in _der_srcs_all):
                    continue
                _der_srcs_all.append(_dsrc)
                _der_use_all.append(_use_i)
        for _dsrc in _der_srcs_all:
            if id(_dsrc) not in _snapshot_of:
                _snapshot_of[id(_dsrc)] = ColumnDataSource({
                    _col: [DashRenderer._to_serialisable(v) for v in _arr]
                    for _col, _arr in _dsrc.data.items()
                })
        _der_srcs_orig_all = [_snapshot_of[id(_dsrc)]
                              for _dsrc in _der_srcs_all]
        # Each copy's connect()/cmissing() spec (_dash_join_glyph), for the
        # rebuild after a move (WP-30 P1.8a); passed only when one exists,
        # so a page that draws neither is unchanged.
        _der_join = [getattr(_dsrc, "_dash_join", None)
                     for _dsrc in _der_srcs_all]
        _der_join_json = (json.dumps(_der_join)
                          if any(_j is not None for _j in _der_join) else None)

        # Every filter-mode KPI whose "use" is non-empty -- one every
        # filter excludes is left at whatever the first render gave it, as
        # every other kind of target is.
        _kpi_config_all: list = []
        _kpi_divs_all: list = []
        for _kname, _kdiv in self.kpi_divs.items():
            _kdef = _kpi_defs_by_name.get(_kname, {})
            if _kdef.get("update", "filter") not in ("filter", "both"):
                continue
            _use_i = _use_for(_kname)
            if not _use_i:
                continue
            _cfg = dict(self._kpi_callback_config(_kname, _kdef), use=_use_i)
            _kpi_config_all.append(_cfg)
            _kpi_divs_all.append(_kdiv)

        # The saved page's stale cue (WP-29 P0.17): one set of models and
        # lists, shared by every callback; None when no frozen layer is
        # reached by a filter, and then nothing is added.
        # WP-31 H1: the page's error status line, hidden until a script
        # fails (dash_report_js_error); one per page, before the stale
        # status Div, read by every filter and brush callback.
        self.error_status_div = None
        if self.filter_callbacks:
            self.error_status_div = Div(
                text="", visible=False, tags=["dash_error_status"],
                css_classes=["dash-error-status"],
                sizing_mode="stretch_width", disable_math=True)
            filter_row_widgets.append(self.error_status_div)
        _stale_args = (self._stale_cue_args(_use_for, filter_row_widgets)
                       if self.filter_callbacks else None)

        # WP-31 D10 (D-36.i): each by() panel and its own sources, as
        # index pairs, so the script hides a panel a move empties; passed
        # only when a by() graph has panels to hide.
        _bp_figs, _bp_srcs, _bp_pairs = [], [], []
        for _bpg, _bpe in getattr(self, "_facet_map", {}).items():
            for _bpk, _bpl in _bpe:
                _bpf = self.figures.get(_bpk)
                if _bpf is None or _dash_panel_source_rows(_bpf) is None:
                    continue
                _idx = []
                for _bpr in _bpf.renderers:
                    _bps = getattr(_bpr, "data_source", None)
                    if _bps is None or _dash_is_swatch(_bpr):
                        continue
                    _j = next((i for i, x in enumerate(_bp_srcs)
                               if x is _bps), None)
                    if _j is None:
                        _bp_srcs.append(_bps)
                        _j = len(_bp_srcs) - 1
                    if _j not in _idx:
                        _idx.append(_j)
                _bp_pairs.append([len(_bp_figs), _idx])
                _bp_figs.append(_bpf)

        # Every callback gets the SAME target lists: "use" is a property of
        # the target and the whole filter set, never of which widget moved
        # (GAPS2 E2).
        _der_use_json_all = json.dumps(_der_use_all)
        # Each callback once: the widgets share the page's one.
        _filter_cbs = list({id(c): c for c in self.filter_callbacks}.values())
        for _cb in _filter_cbs:
            _cb.args["orig_source"]       = _orig_snapshot
            _cb.args["all_widgets"]       = list(self.filter_widgets)
            _cb.args["filter_specs_json"] = json.dumps(_filter_specs)
            _cb.args["kpi_config_json"]   = json.dumps(_kpi_config_all)
            _cb.args["kpi_divs"]          = _kpi_divs_all
            _cb.args["all_graph_sources"] = _graph_srcs_all
            _cb.args["graph_use_json"]    = json.dumps(_graph_use_all)
            _cb.args["excluded_sources"]  = _excluded_srcs_all
            _cb.args["view_filters"]      = _view_filters_all
            _cb.args["all_graph_sources_orig"] = _graph_srcs_orig_all
            _cb.args["agg_sources"]       = _agg_srcs_all
            _cb.args["agg_configs_json"]  = json.dumps(_agg_cfgs_all)
            if _contour_keys_all:
                _cb.args["contour_keys"] = _contour_keys_all
            if _contour_legs_all:
                _cb.args["contour_legends"] = _contour_legs_all

            if _outlines_all:
                _cb.args["ci_outlines"] = _outlines_all
            if _fext_all:
                _cb.args["fit_extents"] = _fext_all
            _cb.args["derived_sources"]   = _der_srcs_all
            _cb.args["derived_sources_orig"] = _der_srcs_orig_all
            _cb.args["derived_use_json"]  = _der_use_json_all
            if _der_join_json is not None:
                _cb.args["derived_join_json"] = _der_join_json
            if _stale_args:
                for _k, _v in _stale_args.items():
                    _cb.args[_k] = _v
            _cb.args["dash_error_status"] = self.error_status_div
            if _bp_pairs:
                _cb.args["by_panel_figs"] = _bp_figs
                _cb.args["by_panel_sources"] = _bp_srcs
                _cb.args["by_panels_json"] = json.dumps(_bp_pairs)

        # The CSV download (WP-21), when the build asked for it: the
        # snapshot the filter callbacks read, masked the way they mask it,
        # so the file holds the rows the dashboard shows.  A dashboard with
        # no filter has no snapshot yet; the download builds it.
        if _dash_csv_wanted(self.master_spec.get("build_options", {})):
            if not _orig_data:
                # Under csv the plan needs every cell (WP-29 P0.11).
                _snap = _dash_embed_frame(self.df, self._embed,
                                          list(self.df.columns))
                for _col in _snap.columns:
                    _orig_data[str(_col)] = [DashRenderer._to_serialisable(v)
                                             for v in _snap[_col]]
                _orig_data[_ROW_ID_COLUMN] = list(self._row_ids_for(_snap))
                _orig_snapshot = ColumnDataSource(_orig_data)
            filter_row_widgets.append(
                self._csv_button(_orig_snapshot, _filter_specs))

        # WP-31 H2f: the row ends in "Reset filters", which puts every
        # widget back to its opening value with the widgets' own callbacks
        # held, then runs one filter callback, which reads every widget.
        _reset = _dash_filter_reset_button(self.filter_widgets)
        if _reset is not None:
            # The one run: the first callback that filters (a disabled
            # widget's is empty).
            _run = next((c for c in self.filter_callbacks
                         if c.code == _FILTER_JS), None)
            _reset.js_on_click(CustomJS(
                args={"widgets": list(self.filter_widgets),
                      "callback": _run,
                      "initial_json": json.dumps(
                          [_dash_reset_value(_w)
                           for _w in self.filter_widgets])},
                code=_DASH_FILTER_RESET_JS))
            filter_row_widgets.append(_reset)

        return filter_row_widgets

    def _stale_cue_args(self, use_for, filter_row_widgets):
        """The saved page's stale-cue models and callback args (WP-29
        P0.17, decision M3), or None when no figure a filter reaches holds
        a frozen layer.

        Per marked figure, one hidden caption Title at index 0 of
        ``fig.above`` (nearest the frame); per frozen layer, its renderers'
        rebuilt muted glyph, its legend items, and its config; one shared
        ``ColumnDataSource({"id": ...})`` per distinct member set, so ids
        never travel in the per-callback JSON; one hidden status Div,
        appended to *filter_row_widgets* before the CSV button.  Labels
        travel as data; the caption and status are module constants.
        """
        legends = []
        for fig in self.figures.values():
            for side in (fig.center, fig.above, fig.below, fig.left,
                         fig.right):
                legends.extend(m for m in side
                               if isinstance(m, _BkLegend))
        configs, rend_lists, titles, items, members = [], [], [], [], []
        from_data = False
        item_index: dict = {}
        member_index: dict = {}
        for fig_key, entries in getattr(self, "frozen_layer_registry",
                                        {}).items():
            use = use_for(fig_key)
            if not use:
                continue  # an excluded graph gets nothing
            fig = self.figures[fig_key]
            cue = _dash_stale_cue_title()
            fig.above = [cue] + list(fig.above)
            titles.append(cue)
            t_idx = len(titles) - 1
            for tag, rends in entries:
                ids = {id(r) for r in rends}
                for r in rends:
                    r.muted_glyph = _dash_stale_glyph(r.glyph)
                    r.muted = False
                its = []
                for leg in legends:
                    for it in leg.items:
                        # WP-43 LT-21: a painted key holds its layer's
                        # proxy (_dash_key_painter).
                        if not any(id(getattr(x, "_dash_key_for", x)) in ids
                                   for x in it.renderers):
                            continue
                        lab = it.label
                        if isinstance(lab, dict):
                            text = lab.get("value")
                        else:
                            text = getattr(lab, "value", None)
                        if not isinstance(text, str):
                            continue  # a field label
                        if id(it) not in item_index:
                            items.append(it)
                            item_index[id(it)] = len(items) - 1
                        its.append([item_index[id(it)], text])
                m_idx = -1
                if "member_ids" in tag:
                    key = tuple(int(i) for i in tag["member_ids"])
                    if key not in member_index:
                        members.append(ColumnDataSource(
                            {"id": list(key)}, tags=["dash_stale_members"]))
                        member_index[key] = len(members) - 1
                    m_idx = member_index[key]
                configs.append({"use": use, "vars": tag["vars"],
                                "wvar": tag["wvar"], "wrule": tag["wrule"],
                                "members": m_idx, "title": t_idx,
                                "items": its,
                                "suffix": _DASH_STALE_SUFFIX.get(tag["kind"],
                                                              "")})
                if tag["kind"] == "model":
                    # WP-55 A-71: its own status line, and no suffix.
                    configs[-1]["model"] = 1
                    if tag["type"] in _DASH_CMD_DATA_KEYS:
                        from_data = True
                if "cond" in tag:
                    # WP-31 C11b: marked only when the refit kept the
                    # build (the agg configs' mark).
                    configs[-1]["cond"] = int(tag["cond"])
                rend_lists.append(list(rends))
        if not configs:
            return None
        # disable_math: the note is fixed HTML, never maths (test_label_sinks).
        status = Div(text="", visible=False, tags=["dash_stale_status"],
                     sizing_mode="stretch_width", disable_math=True)
        filter_row_widgets.append(status)
        return {"stale_configs_json": json.dumps(configs, allow_nan=False),
                "stale_members": members, "stale_renderers": rend_lists,
                "stale_titles": titles, "stale_legend_items": items,
                "stale_status": status,
                "stale_text_json": json.dumps(dict(
                    {"status_html": _DASH_STALE_STATUS_HTML},
                    **({"model_html": _DASH_STATA_STATUS_HTML if from_data
                        else _DASH_MODEL_STATUS_HTML}
                       if any(c.get("model") for c in configs) else {})))}

    def _csv_button(self, snapshot, filter_specs):
        """The saved page's Download CSV button (WP-21).

        Its CustomJS masks *snapshot* with the filter widgets' current values
        through ``dash_filter_mask`` -- the filter callbacks' own function --
        and writes the rows that pass through the one CSV formatter.  String
        columns travel once more, raw, in their own source (GAPS2 X1: the
        snapshot itself now keeps a string column as text too).
        """
        from bokeh.models import Button

        meta = _dash_csv_meta(
            self.df.columns, getattr(self, "formats", {}),
            {c: True for c in getattr(self, "string_vars", set())},
            getattr(self, "value_labels", {}),
            getattr(self, "value_label_names", {}),
            storage_types=getattr(self, "storage_types", {}),
            # A time-series column is headed by its expression (P1.7),
            # a split column by its variable and frame (WP-33 33-07).
            display_names=dict(
                {k: v["expr"] for k, v in
                 getattr(self, "tsop_cols", {}).items()},
                **{e["col"]: "%s [frame %s]" % (v, e["frame"])
                   for m in (getattr(self, "frame_cols", None) or {}).values()
                   for v, e in m.items()}))
        # The page's planned cells (WP-29 P0.11); under csv every cell is
        # planned, so this is every row, as the download needs.
        _plan = getattr(self, "_embed", None)
        _scols = [c for c in meta["strings"] if c in self.df.columns]
        _tf = (_dash_embed_frame(self.df, _plan, _scols)
               if _plan is not None else self.df)
        text = ColumnDataSource({
            c: [_dash_csv_text_value(v) for v in _tf[c]] for c in _scols})
        btn = Button(label="Download CSV", name="dash_csv_download",
                     width=_DASH_CSV_BUTTON_WIDTH)
        btn.js_on_event("button_click", CustomJS(
            args={"orig_source": snapshot, "text_source": text,
                  "all_widgets": list(self.filter_widgets),
                  "filter_specs_json": json.dumps(filter_specs),
                  "meta_json": json.dumps(meta)},
            code=_DASH_CSV_SAVED_JS))
        return btn

    def _assemble_layout(
        self,
        graphs: list,
        all_names: list,
        kpi_names: list,
        filter_row_widgets: list,
        build: dict,
        title_text: str,
        subtitle_text: str,
        page: bool = True,
    ) -> str:
        """Phase 6 of render(): assemble the Bokeh layout and return standalone HTML.

        With *page* False the layout is assembled and "" returned before
        the page is serialised (WP-34 AX-3).

        Handles both Bootstrap-grid and standard Bokeh-gridplot layouts, with
        optional title/subtitle header and tab groups (Bootstrap mode only).

        Reads:  self.figures, self.kpi_divs, self._facet_map, self.scheme
        Returns:
            Complete standalone HTML string for the dashboard.
        """
        layout_opt      = build.get("layout", "auto")
        # WP-60 60-07: crosshair(linked), one pair of lines for the page,
        # whatever its layout: before the tabs and the grid are made.
        if str((self.master_spec.get("build_options") or {}).get(
                "crosshair") or "").strip() == "linked":
            _dash_tool_crosshair_link(list(self.figures.values()))
        tabs_str        = build.get("tabs", "").strip()
        filter_position = build.get("filter_position", "top").strip().lower()
        if filter_position not in ("top", "left"):
            filter_position = "top"

        tabs_widget:  Any       = None
        tabbed_names: set[str]  = set()
        tabbed_keys:  set[str]  = set()
        # Every layout, not just Bootstrap.  tabs() used to be parsed,
        # validated against the registry, carried into Python and then
        # dropped unless layout(bs) -- with no warning and rc 0.  Measured:
        # under layout(auto), the DEFAULT, the rendered document was
        # byte-identical with and without the option.  The widget
        # _build_tabs_widget returns is an ordinary Bokeh Tabs; nothing
        # about it is Bootstrap-specific.
        if tabs_str:
            _tabs_spec = DashRenderer._parse_tabs_option(
                tabs_str, all_names, self._limits["tabs"])
            if _tabs_spec:
                (tabs_widget, tabbed_names,
                 tabbed_keys) = self._build_tabs_widget(_tabs_spec)

        if _dash_is_bs_layout(layout_opt):
            # A Bootstrap page embeds its components one by one; there is
            # no single Bokeh layout root, so the parity guard reads this
            # page's grid from its markup (test_mode_parity.py).
            self._last_layout_root = None
            if not page:
                # WP-34 AX-3: the figures are finished; no page is wanted.
                return ""
            return self._render_bootstrap_html(
                layout_opt=layout_opt,
                all_names=all_names,
                kpi_names=kpi_names,
                filter_row_widgets=filter_row_widgets,
                title_text=title_text,
                subtitle_text=subtitle_text,
                tabs_widget=tabs_widget,
                tabbed_names=tabbed_names,
                tabbed_keys=tabbed_keys,
                filter_position=filter_position,
            )

        # ---- Standard Bokeh gridplot layout ----
        rows_n, cols_n = self._compute_grid(all_names, layout_opt)
        n_items = len(all_names)
        if n_items > rows_n * cols_n:
            rows_n = math.ceil(n_items / cols_n)

        # A tabbed element is drawn inside the Tabs widget, so it must not
        # also take a grid cell.
        _grid_names = [n for n in all_names if n not in tabbed_names]
        if tabs_widget is not None:
            rows_n, cols_n = self._compute_grid(_grid_names, layout_opt)
            n_items = len(_grid_names)
            if n_items and n_items > rows_n * cols_n:
                rows_n = math.ceil(n_items / cols_n)

        def _gopts_of(name):
            # By the layout's key, so the one-line graph's '' finds its own
            # (_dash_graph_options_of).
            return _dash_graph_options_of(graphs, name)

        # One cell per registered name, through the resolver the tab
        # panels and the generated app use as well.
        cells: list[Any] = [
            _dash_layout_cell(name, self.figures, self._facet_map,
                              self.kpi_divs, _gopts_of, self.image_divs)
            for name in _grid_names
        ]

        # layout(name:row,col) decides WHERE each element goes, not merely how
        # big the grid is.  _placement_map was consulted by _compute_grid and
        # by nothing else, so the grid came out the right size and was then
        # filled in registration order: `layout(s1:1,1 s2:2,2)' put s2 beside
        # s1 instead of diagonally below it, and any spec whose order or gaps
        # differ from registration order was silently rearranged.  The served
        # document has placed correctly since the server layout was written;
        # this is the standalone half.
        _by_name = dict(zip(_grid_names, cells))
        _placed = {nm: rc
                   for nm, rc in self._placement_map(layout_opt).items()
                   if nm in _by_name}

        while len(cells) < rows_n * cols_n:
            cells.append(None)

        if _placed:
            _slots: "list[list[Any]]" = [[None] * cols_n
                                         for _ in range(rows_n)]
            for _nm, (_r, _c) in _placed.items():
                # The first name keeps a cell (WP-31 D14).
                if (0 <= _r < rows_n and 0 <= _c < cols_n
                        and _slots[_r][_c] is None):
                    _slots[_r][_c] = _by_name.get(_nm)
            # Anything the spec did not place fills the remaining cells in
            # registration order, which is what the Bootstrap path does.
            _free = [(r, c) for r in range(rows_n) for c in range(cols_n)
                     if _slots[r][c] is None]
            for _nm in [n for n in _grid_names if n not in _placed]:
                if not _free:
                    break
                _r, _c = _free.pop(0)
                _slots[_r][_c] = _by_name.get(_nm)
            grid_rows = _slots
        else:
            grid_rows = [
                cells[r * cols_n : (r + 1) * cols_n] for r in range(rows_n)
            ]
        # The grid's one save button writes the whole grid to dashboard.png.
        grid = _dash_one_toolbar(_dash_name_save(_dash_reflow(_dash_tool_order(gridplot(grid_rows, sizing_mode="stretch_width")))))

        # The tabs widget sits above the remaining grid.  An empty grid --
        # every element tabbed -- would otherwise contribute a stray blank
        # row.
        if tabs_widget is not None:
            _content = (column(tabs_widget, grid, sizing_mode="stretch_width")
                        if cells and any(c is not None for c in cells)
                        else tabs_widget)
        else:
            _content = grid

        if filter_row_widgets:
            # filterposition(left) was honoured only by the Bootstrap path;
            # under layout(auto) the document was identical for top and
            # left.  A Bokeh column beside the content is the plain-path
            # equivalent of the Bootstrap sidebar -- the db-sidebar-* markup
            # and its CSS exist only inside the Bootstrap document.
            if filter_position == "left":
                # A fixed width and the height of its widgets.  It was
                # sizing_mode="fixed" with no height, which Bokeh's
                # validator reported on every build (W-1005, BUGS.md);
                # the same box without the sizing mode that asks for one.
                _sidebar = column(*filter_row_widgets,
                                  width=_SIDEBAR_WIDTH_PX,
                                  width_policy="fixed", height_policy="auto")
                layout_root = _dash_reflow(row(_sidebar, _content,
                                               sizing_mode="stretch_width"))
            else:
                filter_bar = _dash_reflow(row(*filter_row_widgets,
                                              sizing_mode="stretch_width"),
                                          stack=False)
                layout_root = column(filter_bar, _content,
                                     sizing_mode="stretch_width")
        else:
            layout_root = _content

        if title_text or subtitle_text:
            # The same two classed Divs the generated app builds, with the
            # scheme's CSS attached to them: the served page has no head
            # to splice a stylesheet into, and a Bokeh 3 Div renders inside
            # a shadow root anyway.
            layout_root = column(
                *_dash_header_models(title_text, subtitle_text,
                                     self.scheme.css_block()),
                layout_root, sizing_mode="stretch_width")

        # Kept so tests can inspect the models the browser will build,
        # rather than the serialised document -- Bokeh escapes model text
        # again on its way into the embedded JSON, which is correct and
        # would otherwise read as a double escape.
        self._last_layout_root = layout_root
        self._last_bs_rows = None
        # The whole dashboard as one PNG or SVG (WP-31 H2x).
        _dash_add_composites([layout_root])
        # The stacked view of every by() grid (WP-30 P1.15c), as a
        # callback of the document file_html() serialises.
        _walk = _dash_walked([layout_root])
        _by_hooks = (_dash_by_stack_hooks(_walk)
                     + _dash_arrow_head_hooks(_walk))
        # WP-31 H1: the window error hooks; S53/S54 append theirs here.
        _err_hooks = _dash_error_hooks(getattr(self, "error_status_div",
                                               None))
        # WP-31 H2x: the print layout's stylesheet and hook.
        _print_css, _print_hook = _dash_print_models([layout_root])
        _hooks = [*_by_hooks, *_err_hooks]
        _hooks += [_print_hook]
        # WP-31 K6: the tab strips' keyboard and slider names scripts.
        _hooks += (_dash_tabs_keys_hook(_walk)
                   + _dash_slider_names_hook(_walk))
        # S3 batch 3 (D83): the legend title's PNG paint.
        _hooks += _dash_legend_title_png_hook(_walk)
        # S3 batch 15: a by() graph's PNG with every ink the page shows.
        _hooks += _dash_by_png_hook(_walk)
        # S3 batch 17: a right-hand y title read upward, twoway's place.
        _hooks += _dash_axis_title_up_hook(_walk)
        # A y axis's upright tick labels, centred on their ticks.
        _hooks += _dash_axis_label_mid_hook(_walk)
        if _hooks:
            from bokeh.document import Document as _HookDoc
            _hook_doc = _HookDoc()
            _hook_doc.add_root(layout_root)
            _hook_doc.js_on_event("document_ready", *_hooks)
        if not page:
            # WP-34 AX-3: every model is built; the page is not serialised.
            return ""
        html_str = file_html(layout_root, INLINE, title=title_text or "dash")
        # WP-51 A-3: dash's one script, the toolbar's re-render after a
        # hidden load, before Bokeh's template closes the body.
        _end = html_str.rfind("</body>")
        html_str = (html_str[:_end] + _DASH_TOOLBAR_RERENDER_SCRIPT + "\n"
                    + html_str[_end:]) if _end >= 0 else (
                        html_str + _DASH_TOOLBAR_RERENDER_SCRIPT)
        # Every script on this page is Bokeh's or that one, hashed here,
        # before the head below is spliced in (WP-30 P1.29).
        hashes = _dash_script_hashes(html_str)

        # A complete element here: this path splices into an existing <head>
        # that has no <style> of its own.  The Bootstrap path below is
        # already inside one, which is why css_block() no longer carries a
        # wrapper.
        _scheme_css = self.scheme.css_style_element()
        html_str = html_str.replace(
            "<head>",
            f"<head>\n    {_dash_saved_head(hashes)}\n{_scheme_css}",
            1,
        )
        return _dash_seal_saved_page(html_str, hashes)

    # ------------------------------------------------------------------
    # Main render method
    # ------------------------------------------------------------------

    def render(self, page: bool = True) -> str:
        """Build the complete dashboard and return standalone HTML.

        With *page* False every phase runs as it does for the page and the
        page itself is not serialised: "" is returned (the served pre-pass,
        WP-34 AX-3, needs the figures only).

        Orchestrates six phases in order:
          1. Collect all variable names referenced across graphs, KPIs, and filters.
          2. Build ColumnDataSources (shared linked source or per-graph sources).
          2b. Handle by() faceting on unlinked sources.
          3. Build Bokeh figures (and collect aggregate sources).
          4. Build KPI Div widgets  → ``_build_kpi_html``
          5. Build filter widgets and wire callbacks  → ``_build_filter_widgets``
          6. Assemble layout and render HTML  → ``_assemble_layout``

        Returns:
            A string containing the full standalone HTML page.
        """
        graphs = self.master_spec.get("graphs", [])
        kpis   = self.master_spec.get("kpis", [])
        build  = self.master_spec.get("build_options", {})

        # The notes of the previous build are forgotten before anything
        # here can raise one: parsing the filters notes a cap, and a served
        # build earlier in the same Stata session leaves its notes behind
        # (one note per (option, value) per render).
        _dash_reset_notes()
        # WP-45 ST-7: the leaf style files this build's readers look in.
        _DASH_LEAF_SOURCE[0] = self.scheme
        # ---- Parse build options ----
        # First (WP-29 P0.11): the page plan reads the parsed filters, and
        # the size note counts the rows the page holds.
        link_names, filters_cfg = self._parse_link_and_filters(build)
        self._embed = None
        self._ensure_embed(graphs, kpis, link_names, filters_cfg)
        # The note counts the rows and columns the page plan holds
        # (_dash_embed_plan); a dashboard has no size cap (P4-3).
        rows = int(self._embed["rows"].sum())
        cols = sum(1 for s in self._embed["need"].values() if bool(s.any()))
        _report_dataset_shape(rows, cols, "dashboard")
        # Sub-option reports already made this render, so a by() panel does
        # not repeat its graph's.
        self._reported_subopts = set()
        # The style notes were reset at the top: one per (option, value)
        # per render.
        self._fmt_models = {}
        # The page's set dp and graph set faces (WP-31 G2), on the mapper
        # and the formatter cache, as the generated app hands them.
        self.dp = _dash_page_settings(
            self.mapper, self._fmt_models,
            self.master_spec.get("build_options", {}) or {})

        # Carried RAW; every site that puts these into HTML escapes them
        # itself.  Escaping here as well was a double escape in the
        # Bootstrap path.
        title_text    = build.get("title", "")
        subtitle_text = build.get("subtitle", "") or ""

        # ---- 1. Collect all variable names (reference / future use) ----
        all_vars: list[str] = []
        for g in graphs:
            for vname in DashRenderer._collect_plot_vars(g.get("plots", [])):
                if vname not in all_vars:
                    all_vars.append(vname)
        for kpi in kpis:
            v = kpi.get("varname")
            if v and v not in all_vars:
                all_vars.append(v)
        for fc in filters_cfg:
            v = fc.get("varname")
            if v and v not in all_vars:
                all_vars.append(v)
        for g in graphs:
            by_raw = (g.get("graph_options", {}).get("by") or "").strip()
            if by_raw:
                # Silent: _expand_by_groups reports the sub-options.
                varlist = _dash_parse_by(by_raw, warn=False)[0]
                for bv in varlist.split():
                    if bv and bv not in all_vars:
                        all_vars.append(bv)

        self._build_sources_and_figures(
            graphs, kpis, link_names, filters_cfg)

        # ---- 3b. Collect aggregate sources for filter recomputation ----
        # A layer drawn from a subset of the rows -- a by() panel, a graph or
        # a plot with its own if/in -- carries the rows it counts, so the
        # recount keeps to them; one drawn from every row carries nothing.
        _n_rows = int(self._embed["rows"].sum())
        self._contour_bars = {}
        # WP-42 LT-22: contourline's level legends, by agg source.
        self._contour_legends = {}
        self._ci_outlines = {}
        self._fit_extents = {}
        for _gname, _fig in self.figures.items():
            # WP-31 H6: a CI band's outline Patch has a source of its own
            # (_ci_band_glyphs); the page's refit redraws it from the band
            # source it writes (dash_ci_outline_follow in _FILTER_JS).
            _outl = {}
            for _r in _fig.renderers:
                _o = getattr(_r, "_dash_ci_outline", None)
                _g = getattr(_r, "glyph", None)
                if _o is None or _g is None:
                    continue
                _f = [getattr(_g, _a, None) for _a in ("x", "y1", "y2")]
                if all(isinstance(_v, str) for _v in _f):
                    _outl[id(_r.data_source)] = (_o.data_source, _f)
            _agg_list = []
            for _r in _fig.renderers:
                if not (hasattr(_r, "_dash_agg_source")
                        and hasattr(_r, "_dash_agg_config")):
                    continue
                _cfg = dict(_r._dash_agg_config)
                # WP-31 C11b: the conditional mark the stale cue reads.
                _ft = getattr(_r, "_dash_frozen", None)
                if isinstance(_ft, dict) and "cond" in _ft:
                    _cfg["mark"] = int(_ft["cond"])
                _rows = getattr(_r, "_dash_agg_rows", None)
                if _rows is not None and len(_rows) < _n_rows:
                    _cfg["member_ids"] = _rows
                # WP-32: the fit's evaluation extent, which the page's
                # refit writes over the kept rows (dash_axis_compute reads
                # it through the axis plan).
                _ev = getattr(_r, "_dash_eval_extent", None)
                if isinstance(_ev, dict) and _ev.get("letter") == "x" \
                        and _cfg.get("type") in _DASH_EVAL_X_TYPES:
                    self._fit_extents[id(_r._dash_agg_source)] = _ev["source"]
                if id(_r._dash_agg_source) in _outl:
                    _osrc, _ocols = _outl[id(_r._dash_agg_source)]
                    _cfg["outline_cols"] = [str(c) for c in _ocols]
                    self._ci_outlines[id(_r._dash_agg_source)] = _osrc
                _agg_list.append((_r._dash_agg_source, _cfg))
                # WP-31 B4d: a contour's colour key, which the page's
                # refit moves with the bands.
                _bar = getattr(_r, "_dash_contour_bar", None)
                if _bar is not None:
                    self._contour_bars[id(_r._dash_agg_source)] = _bar
                # WP-42 LT-22: contourline's level legend, rekeyed by the
                # refit (dash_contourline_legend).
                _clv = getattr(_r, "_dash_clevels", None)
                if _clv:
                    self._contour_legends[id(_r._dash_agg_source)] = {
                        k: v for k, v in _clv.items() if k != "state"}

            if _agg_list:
                self.agg_source_registry[_gname] = _agg_list

        # ---- 3c. The copies of rows the mappers built ----
        self.derived_source_registry = self._collect_derived_sources()

        # ---- 3d. The layers a saved page does not refit (WP-29 P0.17) ----
        self.frozen_layer_registry = self._collect_frozen_layers()

        # ---- 4. Build KPI Divs ----
        self._build_kpi_html(kpis)
        # The image panels' Divs (WP-33 33-06), by the builder the served
        # app runs as well.
        images = list(self.master_spec.get("images") or [])
        self.image_divs = {im["name"]: _dash_image_div(im) for im in images}

        # ---- 5. Build filter widgets and wire callbacks ----
        filter_row_widgets = self._build_filter_widgets(filters_cfg, link_names, kpis)
        # 5b. WP-30 P1.3a: every filter callback re-finishes the planned
        # axes over the rows its move kept (_DASH_AXIS_FINISH_JS, the twin
        # of _dash_finish_count_ticks); a zoom re-ticks by natscale.
        _plan, _models = _dash_axis_plan(self.figures,
                                         getattr(self, "_facet_map", {}),
                                         zoom=True)
        # The colour layers of their own levels, levelled again after each
        # move (BUGS.md "A colordiscrete key and its colours keep the
        # build's levels after a filter move").
        _cvar_plans = _dash_cvar_plans(list(self.figures.values()))
        for _cb in list({id(c): c for c in self.filter_callbacks}.values()):
            _cb.args["axis_plans_json"] = _plan
            _cb.args["axis_models"] = _models
            if _cvar_plans:
                _cb.args["cvar_plans"] = _cvar_plans

        # A brush KPI recomputes on a SELECTION change, which is independent
        # of the filter widgets -- a dashboard with no filters at all can
        # still have one.  Returns 0 and attaches nothing when no KPI asks
        # for it, so an ordinary dashboard is unchanged.
        self._n_brush_callbacks = self._wire_brush_callbacks(kpis)

        # ---- 6. Assemble layout and render to HTML ----
        # The registry, as typed.  This put every KPI first whatever the
        # registry said -- a Bootstrap hero-row policy that had leaked into
        # every layout -- so the same spec placed a card above its graph
        # when saved and below it when served.
        all_names: list[str] = _dash_layout_order(
            build.get("registry", ""), graphs, kpis + images)
        kpi_names: list[str] = [n for n in all_names
                                if _dash_kpi_keys(n, self.kpi_divs)]

        # Every registered graph must have become a figure. A graph that is
        # dropped between the registry and the dashboard leaves no trace at
        # all -- the file is written, rc is 0, and the user counts the
        # panels to find out. This is the third of the three assertions
        # test_conformance.cscript makes across the corpus.
        _want = {str(_g.get("graph_options", {}).get("name", "")
                     or _g.get("name", "") or "")
                 for _g in graphs}
        _want.discard("")
        # A by() graph becomes one figure per facet panel, keyed by facet,
        # and _facet_map records the owner. Those are present, not dropped.
        _built = set(self.figures) | set(getattr(self, "_facet_map", {}))
        _missing = sorted(_want - _built)
        if _missing:
            warnings.warn(
                f"dash: {len(_missing)} registered graph(s) did not reach "
                f"the dashboard: {', '.join(_missing)}.",
                UserWarning, stacklevel=2,
            )

        return self._assemble_layout(
            graphs=graphs,
            all_names=all_names,
            kpi_names=kpi_names,
            filter_row_widgets=filter_row_widgets,
            build=build,
            title_text=title_text,
            subtitle_text=subtitle_text,
            page=page,
        )
