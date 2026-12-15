"""dash_render_options.py -- a part of dash's renderer: OptionTranslator and the option parsers (regions, styles, sub-options).

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations


def _dash_leaf_value(cls, name):
    """The value the style file ``<cls>-<name>.style`` sets, as the reader
    of *cls* reads a typed value (``"2"``, ``"4 1 1 1"``, ``"14pt"``,
    ``"200 30 40"``), or None: no source, no such file, or a value that is
    not plain numbers (WP-45 ST-7, ST-15).  Never raises."""
    sp = _DASH_LEAF_SOURCE[0]
    if sp is None:
        return None
    try:
        return sp.leaf_value(cls, name)
    except Exception:   # noqa: BLE001 -- a reader notes the name instead
        return None


def _dash_anglestyle_degrees(raw) -> "float | None":
    """Degrees, counter-clockwise, for a Stata anglestyle, or ``None``.

    An anglestyle is a name in :data:`_DASH_ANGLESTYLES`, an abbreviation
    anglestyle.class reads (``v``, ``rh``, ``rver``: :func:`_dash_style_word`,
    WP-45 ST-5) or a number of degrees from -360 to 360, twoway's own bounds (measured: mlabangle(400)
    is "textangle must be between -360.000 and 360.000", r(198), where the
    label is drawn).  Blanks around the value are dropped, as Stata drops
    them, and a number is read only in the plain decimal or exponent
    spelling Stata writes, in ASCII digits, so ``inf``, ``nan``, ``45deg``
    and a number in another script's digits (which Python's float() reads
    and Stata does not) are not angles.  Bokeh measures a text angle
    counter-clockwise, as Stata does.

    Args:
        raw: The option's value, as written.

    Returns:
        The angle in degrees, or ``None`` when *raw* is not an anglestyle.
    """
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    if text in _DASH_ANGLESTYLES:
        return _DASH_ANGLESTYLES[text]
    # anglestyle's abbreviations, h v rh rv and longer (WP-45 ST-5).
    word = _dash_style_word("anglestyle", text)
    if word:
        return float(word)
    if not re.fullmatch(r"[-+.0-9]", text[:1]):
        # WP-45 ST-7: an anglestyle-<name>.style file's degrees.
        alt = _dash_leaf_value("anglestyle", text)
        if alt is not None:
            text = alt
    if len(text) > 32 or not re.fullmatch(
            r"[-+]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][-+]?[0-9]+)?", text):
        return None
    try:
        deg = float(text)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(deg) or not -360.0 <= deg <= 360.0:
        return None
    return deg


def _dash_unquoted(text: str) -> str:
    """*text* without one pair of enclosing Stata quotes, plain or compound.

    An RGB triplet is written in quotes, ``color("255 0 0")``, because it
    holds blanks.  dash.ado declares plotregion() and graphregion() as
    ``string asis``, so the quotes reach the renderer with the colour, and
    the colour reader took ``"255 0 0"`` -- quotes and all -- for a colour
    name it did not know: the scheme's colour was drawn and the note called
    a valid colour unrecognised, in both modes.  ``bgcolor("255 0 0")`` never
    had the problem, because -syntax- strips the quotes from a plain
    ``string`` option.
    """
    t = str(text or "").strip()
    if len(t) >= 4 and t.startswith('`"') and t.endswith('"\''):
        return t[2:-2].strip()
    if len(t) >= 2 and t.startswith('"') and t.endswith('"'):
        return t[1:-1].strip()
    return t


def _dash_region_table():
    """twoway's region sub-options, as S10's six-column rows (WP-30 P1.20a).

    ``(full, minimum, 1, kind, False, "")`` in the declaration order of
    ``_fr_area_parse_and_log.ado:33-43`` (StataNow 19.5): one unstarred
    stage; *kind* ``"a"`` takes an argument, ``"w"`` is a word.  Names are
    read by ``_dash_subopt_canon(name, _dash_region_table())``: lower case
    only, from the minimum (the parser's capitals) to the full name.  A
    function, not a constant, so the served app copies it by name.
    """
    rows = (("style", "sty"), ("istyle", "isty"), ("lstyle", "ls"),
            ("ilstyle", "ils"), ("lcolor", "lc"), ("ilcolor", "ilc"),
            ("lwidth", "lw"), ("ilwidth", "ilw"), ("lpattern", "lp"),
            ("ilpattern", "ilp"), ("lalign", "la"), ("ilalign", "ila"),
            ("shadestyle", "shades"), ("ishadestyle", "ishades"),
            ("fcolor", "fc"), ("ifcolor", "ifc"), ("color", "c"),
            ("icolor", "ic"), ("intensity", "inten"),
            ("iintensity", "iinten"), ("margin", "m"))
    return tuple((f, m, 1, "a", False, "") for f, m in rows) + (
        ("marginonly", "marginonly", 1, "w", False, ""),)


def _dash_region_spec(raw, option, base, scheme=None, ref_in=4.0):
    """One (merged) copy of plotregion()/graphregion() read as twoway's
    region parser reads it (WP-30 P1.20a; ``_fr_area_parse_and_log.ado``).

    Returns ``(settings, named)``.  *settings* starts as a copy of *base*
    (``fill``, ``fill_alpha``, ``line``, ``line_alpha``, ``line_width``,
    ``line_dash``) and is edited in twoway's order, whatever the typed
    order (E3): ``style()`` (an area style, through ``style_bundle``),
    ``lstyle()`` (a line style), ``lcolor()``, ``lwidth()``,
    ``lpattern()``, then ``color()`` for the outline, then ``color()`` and
    ``fcolor()`` for the fill.  ``none`` as typed draws nothing (None);
    ``%NN`` is the alpha; an unknown colour is black with S30's note; a
    malformed one, or a bare ``*#``/``%#``, keeps the role's colour (S43
    passes the base colour at the one ``parse_color_alpha`` call below).
    WP-31 D11: the fill is edited as ``_fr_area_parse_and_log.ado``
    builds its shadestyle: ``style()``'s (colour and intensity), then
    ``shadestyle()`` (:meth:`SchemeParser.region_shade`; ``none`` is no
    fill), then ``color()``/``fcolor()``, then ``intensity()`` (a name of
    ``SchemeParser._INTENSITY``, a number over 100, ``*#`` of the current
    one; anything else full with twoway's note), and drawn as
    ``GlyphMapper._blend_intensity`` draws ``fintensity()``.  For
    ``graphregion`` the inner fill words ``ishadestyle() icolor()
    ifcolor() iintensity()`` are read the same way into ``ifill`` /
    ``ifill_alpha`` (None when none is given or the fill is none).
    ``marginonly`` keeps every box edit of the text off (measured: the
    region is drawn as without them; its margin() is read elsewhere).
    *named* lists, as typed through ``_dash_display``, the sub-options
    twoway accepts and dash does not draw (``lalign()``, ``ilalign()``;
    for ``graphregion`` also ``istyle() ilstyle() ilcolor() ilwidth()
    ilpattern()``, whose inner box Bokeh does not draw; for
    ``plotregion`` also ``iintensity()`` and ``ishadestyle()``, the inner
    box being drawn elsewhere since WP-30 P1.20b) and any word with no
    region name: ten, then ``(+n more)``.  ``margin()`` is drawn
    elsewhere (``_dash_plot_margin``, ``_dash_graph_margin``).  Text after
    a top-level comma is not read here (dash.ado refuses it).  Only
    ``#rrggbb``, None, numbers and dash lists reach *settings*.
    """
    T = OptionTranslator
    sch = scheme if scheme is not None else SchemeParser.fallback()
    ctx = T.scheme_colour_context(scheme)
    table = _dash_region_table()
    drawn = {"style", "lstyle", "lcolor", "lwidth", "lpattern", "color",
             "fcolor", "shadestyle", "intensity"}
    # WP-30 P1.20b: the plot region's margin and inner box are drawn
    # elsewhere (_dash_plot_margin, _dash_inner_box), so not named here.
    # WP-31 D11: the graph region's margin is _dash_graph_margin's and its
    # inner fill words fill the border (D-37.b); its inner outline stays
    # named.
    if option == "plotregion":
        # WP-45 ST-21 residual: lalign() is drawn (_dash_plot_line_align).
        elsewhere = {"margin", "istyle", "icolor", "ifcolor", "ilstyle",
                     "ilcolor", "ilwidth", "ilpattern", "lalign"}
    else:
        # WP-45 ST-21: the inner box's line and both alignments are drawn
        # (_dash_graph_inner_line, _dash_graph_outline).
        elsewhere = {"margin", "istyle", "ilstyle", "ilcolor", "ilwidth",
                     "ilpattern", "ilalign", "lalign"}
        drawn |= {"ishadestyle", "icolor", "ifcolor", "iintensity"}
    s = {k: base.get(k) for k in ("fill", "fill_alpha", "line",
                                  "line_alpha", "line_width", "line_dash")}
    s["ifill"], s["ifill_alpha"] = None, None
    vals, named, marginonly = {}, [], False
    text = _dash_by_tokens_commas(str(raw or ""))[0]
    for tok in _dash_by_tokens(text):
        if not tok.strip():
            continue
        paren = "(" in tok
        full = _dash_subopt_canon(tok.split("(", 1)[0].strip(), table)
        if full in drawn and paren:
            vals[full] = _dash_unquoted(_dash_subopt_arg(tok))
        elif full in elsewhere and paren:
            continue
        elif full == "marginonly" and not paren:
            marginonly = True
        else:
            named.append(_dash_display(tok))
    if len(named) > 10:
        named = named[:10] + ["(+%d more)" % (len(named) - 10)]
    if marginonly:
        # _fr_area_parse_and_log.ado posts no box edit under marginonly.
        return s, named
    inten = {"fill": 1.0, "ifill": 1.0}

    def _bundle(cls, keys, arg):
        b = sch.style_bundle(cls, arg)
        if b is None:
            return
        for k in keys:
            v = b.get(k)
            if k.endswith("_alpha"):
                v = 1.0 if v is None else v
            if k == "line_dash":
                v = list(v) if isinstance(v, (list, tuple)) else []
            s[k] = v
        if cls == "area":
            # The area style's shadestyle intensity (WP-31 D11).
            iv = b.get("intensity")
            inten["fill"] = 1.0 if iv is None else float(iv)

    def _read(arg, role, full):
        # The role's colour at this point of the edit order; S43 (P1.13b)
        # composes a bare *#/%# with it here.
        if arg.strip() == "none":
            s[role] = None
            return
        base_hex = s.get(role) or base.get(role)
        # D80 batch 8: twoway prints color()'s note twice, the line's and
        # the fill's, and lcolor()'s or fcolor()'s once
        # (note_class_truth.json graph plotregion(color(bogus))
        # graphregion(color(bogus)): 4; by: by(, graphregion(color())) 2).
        hx, al = T.parse_color_alpha(
            arg, f"{option}({full})", times=2 if full == "color" else 1,
            base=base_hex if isinstance(base_hex, str) else None, **ctx)
        if hx is None:
            return
        s[role] = hx
        s[role + "_alpha"] = 1.0 if al is None else al

    def _shade(arg, role):
        sh = sch.region_shade(arg) if hasattr(sch, "region_shade") else {}
        s[role] = sh.get("fill")
        s[role + "_alpha"] = sh.get("fill_alpha")
        inten[role] = sh.get("intensity", 1.0)

    def _intensity(arg, role, full):
        v = str(arg).strip()
        names = SchemeParser._INTENSITY
        if v in names:
            inten[role] = names[v]
            return
        n = T.stata_number(v[1:]) if v.startswith("*") else T.stata_number(v)
        if n is not None and math.isfinite(n):
            inten[role] = max(0.0, inten[role] * n if v.startswith("*")
                              else n / 100.0)
            return
        shown = _dash_display(v)
        _dash_warn_once(("region-intensity", option, full, shown),
                        f"dash: named style {shown} not found in class "
                        "intensity, default attributes used")
        inten[role] = 1.0

    if "style" in vals:
        _bundle("area", ("fill", "fill_alpha", "line", "line_alpha",
                         "line_width", "line_dash"), vals["style"])
    if "lstyle" in vals:
        _bundle("line", ("line", "line_alpha", "line_width", "line_dash"),
                vals["lstyle"])
    if "lcolor" in vals:
        _read(vals["lcolor"], "line", "lcolor")
    if "lwidth" in vals:
        try:
            s["line_width"] = T.translate_lwidth(
                vals["lwidth"], default_px=s["line_width"], ref_in=ref_in)
        except (ValueError, TypeError):
            _dash_style_note(f"{option}(lwidth)", vals["lwidth"],
                             "line width", "the default")
    if "lpattern" in vals:
        try:
            d = T.translate_lpattern(vals["lpattern"])
            s["line_dash"] = list(d) if isinstance(d, (list, tuple)) else []
        except (ValueError, TypeError):
            _dash_style_note(f"{option}(lpattern)", vals["lpattern"],
                             "line pattern", "the default")
    if "shadestyle" in vals:
        _shade(vals["shadestyle"], "fill")
    if "color" in vals:
        _read(vals["color"], "line", "color")
        _read(vals["color"], "fill", "color")
    if "fcolor" in vals:
        _read(vals["fcolor"], "fill", "fcolor")
    if "intensity" in vals:
        _intensity(vals["intensity"], "fill", "intensity")
    # The inner box's fill (graphregion): ishadestyle(), icolor(),
    # ifcolor(), iintensity(), from no fill (measured: ilcolor() alone
    # fills nothing).
    if "ishadestyle" in vals:
        _shade(vals["ishadestyle"], "ifill")
    if "icolor" in vals:
        _read(vals["icolor"], "ifill", "icolor")
    if "ifcolor" in vals:
        _read(vals["ifcolor"], "ifill", "ifcolor")
    if "iintensity" in vals:
        _intensity(vals["iintensity"], "ifill", "iintensity")
    nw = getattr(sch, "naturally_white", True)
    for role in ("fill", "ifill"):
        if isinstance(s.get(role), str) and inten[role] != 1.0:
            s[role] = GlyphMapper._blend_intensity(s[role], inten[role], nw)
    return s, named


def _dash_region_blend(top, alpha, under):
    """``#rrggbb`` of *top* drawn at *alpha* over *under* (WP-30 P1.20a).

    BokehJS paints the figure's border with a clip that leaves the frame
    out, so a translucent or absent fill would show the page, not what
    twoway shows beneath it; the region colours are composited here
    instead.  *alpha* None or at least 1 returns *top*.

    Raises:
        ValueError: *top* or *under* is not ``#rrggbb`` (every caller
            passes ``stata_colour`` output).
    """
    for c in (top, under):
        if not (isinstance(c, str) and len(c) == 7 and c[0] == "#"
                and all(ch in "0123456789abcdef" for ch in c[1:])):
            raise ValueError(f"not a #rrggbb colour: {c!r}")
    if alpha is None or alpha >= 1:
        return top
    a = max(0.0, float(alpha))
    out = "#"
    for i in (1, 3, 5):
        t, u = int(top[i:i + 2], 16), int(under[i:i + 2], 16)
        out += "%02x" % int(round(a * t + (1 - a) * u))
    return out


def _dash_apply_regions(fig, graph_opts, scheme, seen=None, key=""):
    """plotregion(), graphregion(), bgcolor() and plotbgcolor() on *fig*,
    as twoway draws them (WP-30 P1.20a), in both modes.

    bgcolor() is the canvas under the graph region (IR-2): it shows only
    where the graph region is none or translucent; ``bgcolor(none)`` is
    the colour none, black.  The graph region is drawn over the canvas
    (``border_fill_color``, its outline ``border_line_*`` when an outline
    sub-option is given), the plot region over the graph region
    (``background_fill_color``, ``outline_line_*``); ``plotbgcolor()``
    (dash's own) is the plot fill before plotregion().  Fills are
    composited to opaque colours (``_dash_region_blend``).  The
    sub-options dash does not draw are named once per region per graph.
    WP-31 D11: intensity(), shadestyle() and the graph region's inner
    fill words are drawn (``_dash_region_spec``), ``graphregion(margin())``
    is added to the borders (``_dash_graph_margin``), and a scheme's
    ``shadestyle plotregion none`` leaves the plot region unfilled (the
    graph region's colour), unless plotregion() or plotbgcolor() fill it.
    A graph with none of the four options is left untouched (the scheme's
    look, ``SchemeParser.apply_to_figure``).
    """
    go = graph_opts or {}
    if not any(str(go.get(k) or "").strip() for k in
               ("plotregion", "graphregion", "bgcolor", "plotbgcolor")):
        return
    T = OptionTranslator
    sch = scheme if scheme is not None else SchemeParser.fallback()
    ctx = T.scheme_colour_context(scheme)
    ref_in = T.size_ref_of(fig)
    canvas = sch.background_color
    raw_bg = _dash_unquoted(str(go.get("bgcolor") or ""))
    if raw_bg:
        hx, al = T.parse_color_alpha(raw_bg, "bgcolor", **ctx)
        if hx is not None:
            canvas = _dash_region_blend(hx, al, "#ffffff")
    raw_g = str(go.get("graphregion") or "")
    g, named_g = _dash_region_spec(raw_g, "graphregion", {
        "fill": sch.background_color, "fill_alpha": 1.0,
        "line": sch.background_color, "line_alpha": 1.0,
        "line_width": T.translate_lwidth("thin", ref_in=ref_in),
        "line_dash": []}, scheme, ref_in)
    gfill = (canvas if g["fill"] is None
             else _dash_region_blend(g["fill"], g["fill_alpha"], canvas))
    # WP-45 ST-21: the margin keeps the region's own fill; the inner box's
    # fill is the figure's border (inside the margin, under the plot).
    fig._dash_gfill_outer = gfill
    _dash_graph_inner_line(fig, raw_g, sch, scheme, ref_in)
    if g.get("ifill") is not None:
        # The inner box's fill (WP-31 D11, D-37.b): Bokeh paints the
        # margin and the inner box as one border, so both take it.
        gfill = _dash_region_blend(g["ifill"], g.get("ifill_alpha"), gfill)
    fig.border_fill_color = gfill
    fig.border_fill_alpha = 1.0
    # WP-45 GW-6: the graph region's line as graphregion() leaves it (the
    # scheme's, or None for style(none) and color(none), as twoway draws
    # them), for the outline its graph region box strokes.
    fig._dash_gline = (g["line"], g["line_alpha"], g["line_width"],
                       g["line_dash"])
    fig._dash_galign = _dash_region_align(raw_g, "lalign")
    _dash_graph_margin(fig, sch, go)
    table = _dash_region_table()
    outline = {"style", "lstyle", "lcolor", "lwidth", "lpattern", "color"}
    if any(_dash_subopt_canon(t.split("(", 1)[0].strip(), table) in outline
           for t in _dash_by_tokens(_dash_by_tokens_commas(raw_g)[0])):
        fig.border_line_color = g["line"]
        fig.border_line_alpha = g["line_alpha"] if g["line_alpha"] is not None else 1.0
        fig.border_line_width = g["line_width"]
        fig.border_line_dash = g["line_dash"]
    # WP-31 D11: a scheme whose `shadestyle plotregion' is none (s1color
    # and its family) leaves the plot region unfilled: the graph region
    # shows through, as under plotregion(fcolor(none)).
    pbase = {"fill": (None if getattr(sch, "plotregion_shade", "") == "none"
                      else sch.plotregion_color), "fill_alpha": 1.0,
             "line": sch.plotregion_line_color, "line_alpha": 1.0,
             "line_width": sch.plotregion_line_width, "line_dash": []}
    raw_pb = _dash_unquoted(str(go.get("plotbgcolor") or ""))
    if raw_pb:
        hx, al = T.parse_color_alpha(raw_pb, "plotbgcolor", **ctx)
        if hx is not None:
            pbase["fill"], pbase["fill_alpha"] = hx, (1.0 if al is None else al)
    p, named_p = _dash_region_spec(go.get("plotregion", ""), "plotregion",
                                   pbase, scheme, ref_in)
    fig.background_fill_color = (
        gfill if p["fill"] is None
        else _dash_region_blend(p["fill"], p["fill_alpha"], gfill))
    fig.background_fill_alpha = 1.0
    fig.outline_line_color = p["line"]
    fig.outline_line_alpha = p["line_alpha"] if p["line_alpha"] is not None else 1.0
    fig.outline_line_width = p["line_width"]
    fig.outline_line_dash = p["line_dash"]
    _dash_plot_line_align(fig, go.get("plotregion", ""))
    _dash_report_suboptions("graphregion", named_g, seen, key)
    _dash_report_suboptions("plotregion", named_p, seen, key)


# _extract_finite stood here: a source column's finite values, left a
# wrapper of _dash_finite_column once the filter widgets moved to that and
# the distribution layers to GlyphMapper's own masks (_masked,
# _layer_weights).  Nothing called it in either mode, though the served app
# carried a copy; deleted by WP-26 (24sep2026).


# ===========================================================================
# OptionTranslator
# ===========================================================================

class OptionTranslator:
    """Translates Stata graph option values to Bokeh property values.

    All translation methods are static — no instance state is required.
    Methods raise ``ValueError`` with a descriptive message for invalid input,
    so that the caller can wrap them in a user-facing error.

    The one exception is the colour readers of an instance built with
    ``scheme_of`` (WP-30 P1.13a, D-30b): ``translate_mcolor``,
    ``translate_lcolor`` and ``parse_color_alpha`` are then instance
    attributes that read ``bg``, ``fg`` and ``colour*#`` with that scheme.
    Everything else stays static.
    """

    # Stata's own colour table, extracted from
    # <ado>/base/style/color-<name>.style, each of which sets the colour
    # with a `set rgb "R G B"' line.  Those files are the authority: a
    # name's appearance in a Stata graph is whatever the file says.
    #
    # 52 of these 92 were wrong.  The whole gs0-gs16 ramp was -- gs10 was
    # #f0f0f0, a near-white, where Stata's is #a0a0a0, and gs14 and gs15
    # were both pure white -- so a scheme built on greys rendered as a
    # white page.  Twelve of the fifteen s2color p# colours were wrong
    # too, so the default palette of the default scheme was not Stata's.
    # The wrong values were plausible CSS colours (green was #00ff00, the
    # CSS keyword, where Stata's green is #008000), which is why they
    # never looked obviously broken.
    #
    # Regenerate with scripts/extract_color_truth.py; the fidelity check
    # is test/test_color_fidelity.py.
    _COLOR_MAP: dict[str, str] = {
        # Named colours
        "black":           "#000000",
        "blue":            "#0000ff",
        "bluishgray":      "#d9e6eb",
        "bluishgray8":     "#d2d7e4",
        "brown":           "#9c8847",
        "chocolate":       "#804000",
        "cranberry":       "#c10534",
        "cyan":            "#00ffff",
        "dimgray":         "#e8e8e8",
        "dkgreen":         "#006000",
        "dknavy":          "#1e2d53",
        "dkorange":        "#e37e00",
        "ebblue":          "#008bbc",
        "ebg":             "#c6d3df",
        "edkbg":           "#b2bfcb",
        "edkblue":         "#3e647d",
        "eggshell":        "#fffbf0",
        "eltblue":         "#82c0e9",
        "eltgreen":        "#97b6b0",
        "emerald":         "#2d6d66",
        "emidblue":        "#7b92a8",
        "erose":           "#bfa19c",
        "forest_green":    "#55752f",
        "gold":            "#ffd200",
        "gray":            "#808080",
        "green":           "#008000",
        "khaki":           "#cac27e",
        "lavender":        "#938dd2",
        "lime":            "#00ff00",
        "ltblue":          "#add8e6",
        "ltbluishgray":    "#eaf2f3",
        "ltbluishgray8":   "#e1e6f0",
        "ltkhaki":         "#e5daa5",
        "magenta":         "#ff00ff",
        "maroon":          "#90353b",
        "midblue":         "#0080ff",
        "midgreen":        "#00b000",
        "mint":            "#00ff80",
        "navy":            "#1a476f",
        "navy8":           "#273f6f",
        "none":            "#000000",
        "olive":           "#5c4717",
        "olive_teal":      "#c0dcc0",
        "orange":          "#ff7f00",
        "orange_red":      "#ff4500",
        "pink":            "#ff0080",
        "purple":          "#800080",
        "red":             "#ff0000",
        "sand":            "#d9c263",
        "sandb":           "#ffe474",
        "sienna":          "#a0522d",
        "stblue":          "#1a85ff",
        "stc1":            "#1a85ff",
        "stc10":           "#faa307",
        "stc11":           "#758bfd",
        "stc12":           "#fed9b7",
        "stc13":           "#08234c",
        "stc14":           "#f88dad",
        "stc15":           "#0f5156",
        "stc2":            "#d41159",
        "stc3":            "#00bf7f",
        "stc4":            "#ffd400",
        "stc5":            "#4f2c99",
        "stc6":            "#ff6333",
        "stc7":            "#4db7ff",
        "stc8":            "#7c0015",
        "stc9":            "#0fefaf",
        "stgreen":         "#00bf7f",
        "stone":           "#d7d29e",
        "stred":           "#d41159",
        "styellow":        "#ffd400",
        "sunflowerlime":   "#eaffaa",
        "teal":            "#6e8e84",
        "white":           "#ffffff",
        "yellow":          "#ffff00",

        # The gs0-gs16 grey ramp
        "gs0":             "#000000",
        "gs1":             "#101010",
        "gs2":             "#202020",
        "gs3":             "#303030",
        "gs4":             "#404040",
        "gs5":             "#505050",
        "gs6":             "#606060",
        "gs7":             "#707070",
        "gs8":             "#808080",
        "gs9":             "#909090",
        "gs10":            "#a0a0a0",
        "gs11":            "#b0b0b0",
        "gs12":            "#c0c0c0",
        "gs13":            "#d0d0d0",
        "gs14":            "#e0e0e0",
        "gs15":            "#f0f0f0",
        "gs16":            "#ffffff",

        # stcolor's own palette names, which the scheme file defines
        # rather than a color-*.style file.
    }

    # The British spellings are not Stata names: twoway notes
    # mcolor(grey) and draws it black (WP-30 P1.13a, IR-6).  Only the KPI
    # card's lenient lookup (_resolve_kpi_color) reads them.
    _BRITISH_SPELLINGS: dict[str, str] = {
        "grey": "gray", "dimgrey": "dimgray", "bluishgrey": "bluishgray",
        "ltbluishgrey": "ltbluishgray",
    }
    # Colour text longer than this is an unknown colour, unread (TR-30.14).
    _COLOUR_TEXT_MAX = 200
    # The one hex form twoway draws: six digits, either case (E3: #F00 and
    # #ff00 keep the default).  Anchored by fullmatch, no repetition nest.
    _HEX6_RE = re.compile(r"#[0-9A-Fa-f]{6}")
    # bg and fg without a scheme: s2color's, the fallback scheme's (E3).
    _FALLBACK_BG = "#eaf2f3"
    _FALLBACK_FG = "#000000"

    def __init__(self, scheme_of=None) -> None:
        """A translator; with *scheme_of* (a callable returning the scheme
        to read, or None) its three colour readers read that scheme's
        ``bg``/``fg`` and ``naturally_white`` at call time (D-30b).  They
        are lambdas set on the instance, so an explicit keyword still wins
        and the static methods stay unbound for every other caller."""
        self._scheme_of = scheme_of
        if callable(scheme_of):
            T = OptionTranslator
            self.translate_mcolor = lambda value, **kw: T.translate_mcolor(
                value, **{**self.colour_context(), **kw})
            self.translate_lcolor = lambda value, **kw: T.translate_lcolor(
                value, **{**self.colour_context(), **kw})
            self.parse_color_alpha = lambda value, option="", **kw: \
                T.parse_color_alpha(value, option,
                                    **{**self.colour_context(), **kw})

    def colour_context(self) -> dict:
        """The colour keywords of the scheme *scheme_of* returns now."""
        return OptionTranslator.scheme_colour_context(
            self._scheme_of() if callable(self._scheme_of) else None)

    @staticmethod
    def scheme_colour_context(scheme) -> dict:
        """``stata_colour``'s keywords for *scheme*: its ``bg``/``fg``
        lookups and ``naturally_white``; ``{}`` for None (s2color's)."""
        if scheme is None:
            return {}
        T = OptionTranslator
        return {"background": getattr(scheme, "bg_lookup", T._FALLBACK_BG),
                "foreground": getattr(scheme, "fg_lookup", T._FALLBACK_FG),
                "naturally_white": bool(getattr(scheme, "naturally_white",
                                                True))}

    # ------------------------------------------------------------------
    # Stata marker symbol → Bokeh marker string
    # ------------------------------------------------------------------
    # Stata marker names that mean "draw the outline only".  The symbol
    # itself is the solid shape; the fill is switched off when applied.
    # Stata's synonyms (symbolstyle.sthlp) are their own keys: Oh, Sh,
    # Dh and Th are the full hollow symbols, oh .. th the small ones.  v,
    # V and smv are an open chevron and arrow/a an open head on a shaft
    # (twoway's SVG writes them stroked, fill none; WP-31 E1,
    # test/fixtures/symbol_pattern_truth.json).
    _HOLLOW_SYMBOLS: frozenset = frozenset({
        "Oh", "Sh", "Dh", "Th", "oh", "sh", "dh", "th",
        "circle_hollow", "square_hollow",
        "diamond_hollow", "triangle_hollow",
        "smcircle_hollow", "smsquare_hollow", "smdiamond_hollow",
        "smtriangle_hollow", "v", "V", "smv", "arrow", "a",
    })
    # Stata marker names that mean "draw nothing".  msymbol(i) silently drew
    # a visible marker.  invisible is not a Stata symbol: twoway notes it
    # and draws the default symbol (WP-47 PIC-2,
    # marker_fidelity_truth.json S17), so it takes the unknown-name path.
    _INVISIBLE_SYMBOLS: frozenset = frozenset({"i", "none"})
    # The size factor of every Stata symbol (WP-31 E1, measured from
    # twoway's SVG, test/fixtures/symbol_pattern_truth.json): its height
    # over O's, over its Bokeh shape's height at size 1 (BokehJS draws a
    # triangle sqrt(3)/2 of its size tall and an x's arms at 45 degrees,
    # sqrt(1/2)), so each draws as tall against O as twoway draws it:
    # the diamonds are sqrt(2) of O (a square on its point), the triangles,
    # V and the arrows as tall as O, the small symbols 0.707 of their full
    # one (0.75 for the triangles and v), lgx 1.414 of X.  A name not here
    # is 1.0.  The WP-47 PIC-2 shapes (_DASH_MARKER_PATHS: the diamond,
    # chevron and arrows, and Bokeh's cross for +) are 2r tall at size 2r,
    # so V and the arrows are 1.0 and smv 0.75.  (WP-30 P1.4a measured the small symbols against their full
    # ones; those ratios hold.)  In msymbol() x and v are smx and smv
    # (_OPTION_SYMBOL_SYNONYMS); a scheme's x and v are the full symbols.
    _SMALL_SYMBOL_FACTOR: dict = {
        **dict.fromkeys((
            "smcircle", "smcircle_hollow", "o", "oh",
            "smsquare", "smsquare_hollow", "s", "sh", "smplus", "smx"),
            math.sqrt(0.5)),
        **dict.fromkeys(("diamond", "diamond_hollow", "D", "Dh"),
                        math.sqrt(2.0)),
        **dict.fromkeys(("smdiamond", "smdiamond_hollow", "d", "dh"), 1.0),
        **dict.fromkeys(("triangle", "triangle_hollow", "T", "Th"),
                        2.0 / math.sqrt(3.0)),
        **dict.fromkeys(("smtriangle", "smtriangle_hollow", "t", "th"),
                        1.5 / math.sqrt(3.0)),
        "smv": 0.75,
        "lgx": math.sqrt(2.0),
    }
    _OPTION_SYMBOL_SYNONYMS: dict = {"x": "smx", "v": "smv"}
    # pipe and | are a vertical bar: Bokeh's dash marker a quarter turn,
    # and msangle() turns it further, as twoway turns it (WP-31 E1).
    _SYMBOL_BASE_ANGLE: dict = {"pipe": math.pi / 2, "|": math.pi / 2}
    # point and p are a dot of fixed size with no outline, whatever
    # msize() says (twoway writes r = 1 SVG unit at medium and large);
    # dash draws the smallest dot a page shows, one pixel (WP-31 E1).
    _SYMBOL_FIXED_PX: dict = {"point": 1.0, "p": 1.0}

    # Every symbol-*.style file of Stata 19.5 and every synonym of
    # symbolstyle.sthlp, case as Stata spells it (names are case-sensitive:
    # twoway notes CIRCLE; WP-31 E1/E12).  star, asterisk, hexagon,
    # hexagon_hollow and dot are not Stata symbols: twoway notes them and
    # draws the scheme's symbol, so they are not here.
    _MARKER_MAP: dict[str, str] = {
        "i":               "circle",
        "none":            "circle",
        "circle":          "circle",
        "O":               "circle",
        "o":               "circle",
        # A HOLLOW Stata marker is the solid shape with no fill, not a
        # different glyph.  These mapped to Bokeh's *_dot markers, which draw
        # a filled shape with a dot in it -- so Oh, Sh and Dh all rendered
        # FILLED.  The shape is the solid one and _HOLLOW_SYMBOLS makes the
        # fill transparent.
        "circle_hollow":   "circle",
        "Oh":              "circle",
        "oh":              "circle",
        "square":          "square",
        "S":               "square",
        "s":               "square",
        "square_hollow":   "square",
        "Sh":              "square",
        "sh":              "square",
        "diamond":         "@dash_diamond",
        "D":               "@dash_diamond",
        "d":               "@dash_diamond",
        "diamond_hollow":  "@dash_diamond",
        "Dh":              "@dash_diamond",
        "dh":              "@dash_diamond",
        "triangle":        "triangle",
        "T":               "triangle",
        "t":               "triangle",
        "triangle_hollow": "triangle",
        "Th":              "triangle",
        "th":              "triangle",
        "plus":            "cross",
        "+":               "cross",
        "x":               "x",
        "X":               "x",
        "smcircle":        "circle",
        "smcircle_hollow": "circle",
        "smx":             "x",
        "smsquare":        "square",
        "p":               "circle",
        "point":           "circle",
        "pipe":            "dash",
        "|":               "dash",
        # arrow/a: an open head on a shaft; arrowf/A: a filled head on a
        # shaft, as tall as O (measured), drawn by _DASH_MARKER_DEFS
        # (WP-47 PIC-2; the head alone was a triangle).
        "arrow":           "@dash_arrow",
        "a":               "@dash_arrow",
        "arrowf":          "@dash_arrowf",
        "A":               "@dash_arrowf",
        # Remaining symbol-<name>.style entries from Stata's style library.
        # The mono schemes (s1mono, s2mono, sj, stmono1/2, stsj) cycle through
        # smdiamond and smtriangle, which previously raised out of SchemeParser
        # and made a faithful translation of those schemes unparseable.
        "smdiamond":          "@dash_diamond",
        "smdiamond_hollow":   "@dash_diamond",
        "smtriangle":         "triangle",
        "smtriangle_hollow":  "triangle",
        "smsquare_hollow":    "square",
        "smplus":             "cross",
        # V/v/smv: twoway's open chevron (WP-47 PIC-2; Bokeh's
        # inverted_triangle is closed and centred otherwise).
        "v":                  "@dash_chevron",
        "V":                  "@dash_chevron",
        "smv":                "@dash_chevron",
        "lgx":                "x",
    }

    # ------------------------------------------------------------------
    # Stata's size units (WP-30 P1.12a).  One unit for every class: a
    # Stata relative size (rs) is min(width, height)/100 of the graph, so
    # on the 4-inch reference graph 1 rs = 4 x 72 / 100 = 2.88 pt, which
    # dash draws as 3.84 CSS px.  A bare number in a scheme's `gsize'
    # directive is the same relative size (SchemeParser._gsize), so it
    # too is 2.88 pt per unit at the 4-inch reference (WP-31 E13: one
    # constant, the served header no longer carries the unread size map).
    # ------------------------------------------------------------------
    PT_PER_RS: float = 2.88
    PX_PER_PT: float = 4.0 / 3.0

    # symbolsize-*.style (c(sysdir_base)style), the relative ("set val"
    # with "set sztype relative") names, exactly as the style files write
    # them (Evidence E6).
    _SYMBOLSIZE_RS: dict[str, float] = {
        "zero": 0.0, "vtiny": 0.1, "tiny": 0.34722222, "vsmall": 0.520833,
        "small": 1.04166, "medsmall": 1.25, "medium": 1.52778,
        "medlarge": 1.94444, "large": 2.4306, "vlarge": 3.125,
        "huge": 4.8611, "vhuge": 5.555, "ehuge": 11.111,
    }
    # symbolsize-#-pt.style: the absolute names, in points.
    _SYMBOLSIZE_ABS_PT: dict[str, float] = {
        f"{_n}-pt": float(_n) for _n in (2, 3, 4, 6, 11, 12, 14, 16, 20, 24)
    }
    # gsize-*.style, the relative names (text and gaps).  Stata's gsize
    # class has no ehuge and no vtiny: twoway notes both on text (E4).
    _GSIZE_RS: dict[str, float] = {
        "zero": 0.0, "minuscule": 0.3472, "quarter_tiny": 0.34722,
        "third_tiny": 0.46296, "half_tiny": 0.6944, "tiny": 1.3888,
        "vsmall": 2.0833, "small": 2.777, "medsmall": 3.4722,
        "medium": 3.8194, "medlarge": 4.1667, "large": 4.8611,
        "vlarge": 5.5556, "huge": 6.9444, "vhuge": 9.7222,
        "default": 4.166, "tenth": 10.0, "quarter": 25.0,
        "third": 33.333333333333, "half": 50.0, "full": 100.0,
        "relative0p3": 0.3, "relative0p6": 0.6, "relative1p2": 1.2,
        "relative1p5": 1.5, "relative2p2": 2.2, "relative3": 3.0,
        "relative3p5": 3.5, "relative4": 4.0, "relative5": 5.0,
        "relative8": 8.0, "relative12": 12.0,
    }
    # gsize-#-pt.style: the absolute names, in points.
    _GSIZE_ABS_PT: dict[str, float] = {
        f"{_n}-pt": float(_n)
        for _n in (1, 2, 3, 4, 6, 8, 10, 11, 12, 14, 16, 20, 24, 32, 180)
    }
    _SIZE_UNIT_PT: dict[str, float] = {"pt": 1.0, "in": 72.0, "cm": 72.0 / 2.54}
    _SIZE_KINDS: tuple = ("marker", "text", "gap", "line")
    _SIZE_MAX_RS: float = 1000.0
    _SIZE_TEXT_MAX: int = 64
    # Stata's number spelling, ASCII digits only; d/D is Stata's exponent
    # (1d3 is 1000, E5).  Anchored by fullmatch, no nested quantifier.
    _STATA_NUMBER_RE = re.compile(
        r"[-+]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eEdD][-+]?[0-9]+)?"
    )
    _SIZE_UNIT_RE = re.compile(
        r"([-+]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eEdD][-+]?[0-9]+)?)"
        r"[ \t]*(pt|in|cm|rs)"
    )
    _CSS_SIZE_RE = re.compile(r"[ \t]*([-+]?(?:[0-9]+\.?[0-9]*|\.[0-9]+))(pt|px)[ \t]*")

    @staticmethod
    def stata_number(text: Any) -> "float | None":
        """Read Stata's spelling of a number, or None (never raises).

        ``.5``, ``-2``, ``1e2`` and ``1d3`` (Stata's ``d`` exponent, read
        as 1000 by twoway, Evidence E5) are numbers; anything longer than
        64 characters, non-ASCII digits or a non-finite value is not.
        """
        if not isinstance(text, str):
            return None
        t = text.strip()
        if not t or len(t) > OptionTranslator._SIZE_TEXT_MAX:
            return None
        if not OptionTranslator._STATA_NUMBER_RE.fullmatch(t):
            return None
        try:
            f = float(t.replace("d", "e").replace("D", "e"))
        except ValueError:
            return None
        return f if math.isfinite(f) else None

    #: Stata's largest double, c(maxdouble).
    _STATA_MAXDOUBLE: float = 8.98846567431158e307

    @staticmethod
    def stata_overflow(text: Any) -> bool:
        """True when *text* is Stata's spelling of a number past its double
        range, c(maxdouble), either sign (1e400, -1e400, 1e308, -1e308):
        twoway reads one as missing and draws a size, a gap or a line width
        of it as 0, in silence (D80 batch 14, test/fixtures/
        big_values_truth.json).  Never raises."""
        if not isinstance(text, str):
            return False
        t = text.strip()
        if not t or len(t) > OptionTranslator._SIZE_TEXT_MAX:
            return False
        if not OptionTranslator._STATA_NUMBER_RE.fullmatch(t):
            return False
        try:
            f = float(t.replace("d", "e").replace("D", "e"))
        except ValueError:
            return False
        return abs(f) > OptionTranslator._STATA_MAXDOUBLE

    @staticmethod
    def size_multiplier(text: Any) -> "float | None":
        """Read Stata's ``*#`` multiplier (``*2``, ``* .5``), or None."""
        if not isinstance(text, str):
            return None
        t = text.strip()
        if not t.startswith("*") or len(t) > OptionTranslator._SIZE_TEXT_MAX:
            return None
        return OptionTranslator.stata_number(t[1:])

    @staticmethod
    def resolve_size(value: Any, kind: str, default_pt: float,
                     ref_in: float = 4.0) -> float:
        """Return a Stata size in signed points at dash's 4-inch reference.

        The grammar is read in this order (Evidence E4-E6): (1) ``*#``
        multiplies *default_pt*, the size that would be drawn at the site;
        (2) a number is Stata's relative unit, 2.88 pt; (3) a number, optional
        blanks, then ``pt``, ``in`` or ``cm`` is absolute, converted at the
        graph's reference length *ref_in* (``rs`` is relative); (4) a name of
        the kind's relative ladder (symbolsize for markers, gsize for text
        and gaps); (5) a name of its points ladder.  Names and units are
        case-sensitive (twoway notes ``HUGE`` and ``4PT``).  A number past
        Stata's double range is 0, as twoway draws it (``stata_overflow``).
        Anything else,
        a value over 64 characters, a non-finite result or a magnitude
        above 1,000 units (10,000 for the line kind) raises ValueError.  It never floors: the label
        radius keeps its sign (E5), so callers floor.
        """
        T = OptionTranslator
        if kind not in T._SIZE_KINDS:
            raise ValueError(f"unknown size kind {kind!r}")
        if not isinstance(value, str):
            raise ValueError("a size is text")
        v = value.strip()
        if not v or len(v) > T._SIZE_TEXT_MAX:
            raise ValueError("not a size")
        try:
            ref = float(ref_in)
        except (TypeError, ValueError):
            ref = 4.0
        if not (math.isfinite(ref) and ref > 0):
            ref = 4.0
        pt = None
        # A number past Stata's double range is drawn as 0 (stata_overflow).
        if T.stata_overflow(v):
            return 0.0
        m = T.size_multiplier(v)
        if m is not None:
            pt = m * float(default_pt)
        if pt is None:
            n = T.stata_number(v)
            if n is not None:
                pt = n * T.PT_PER_RS
        if pt is None:
            mu = T._SIZE_UNIT_RE.fullmatch(v)
            if mu is not None:
                n = T.stata_number(mu.group(1))
                if n is not None:
                    u = mu.group(2)
                    if u == "rs":
                        pt = n * T.PT_PER_RS
                    else:
                        pt = n * T._SIZE_UNIT_PT[u] * 4.0 / ref
        if pt is None:
            if kind == "line":
                # Lines have Stata's linewidth ladder and no points ladder
                # (WP-30 P1.12b).
                rel, ab = T._LWIDTH_RS, {}
            else:
                rel = T._SYMBOLSIZE_RS if kind == "marker" else T._GSIZE_RS
                ab = (T._SYMBOLSIZE_ABS_PT if kind == "marker"
                      else T._GSIZE_ABS_PT)
            if v in rel:
                pt = rel[v] * T.PT_PER_RS
            elif v in ab:
                pt = ab[v] * 4.0 / ref
        if pt is None:
            # WP-45 ST-7: a symbolsize-, linewidth- or gsize-<name>.style
            # file's value (a number or #pt, so this reads it once).
            alt = _dash_leaf_value(
                {"marker": "symbolsize", "line": "linewidth"}.get(
                    kind, "gsize"), v)
            if alt is not None and alt != v:
                return T.resolve_size(alt, kind, default_pt, ref_in)
            raise ValueError(f"not a Stata {kind} size")
        _max = T._LWIDTH_MAX_RS if kind == "line" else T._SIZE_MAX_RS
        if not math.isfinite(pt) or abs(pt) > _max * T.PT_PER_RS:
            raise ValueError("size out of range")
        return pt

    @staticmethod
    def line_px(pt: Any) -> float:
        """The one pixel rule for a line width given in points: 0 draws
        nothing, a non-zero width is floored at 0.3 pt (twoway's SVG
        writer, WP-30 P1.12b, measured 03oct2026), then 4/3 px per pt.
        A negative or non-finite width raises ValueError."""
        T = OptionTranslator
        if isinstance(pt, bool):
            raise ValueError("a line width is a number")
        p = float(pt)
        if not math.isfinite(p) or p < 0:
            raise ValueError("a line width is a finite number >= 0")
        if p == 0:
            return 0.0
        if p < T._LWIDTH_FLOOR_PT:
            # A floored width remembers its own points, so lwidth(*#) over
            # it multiplies the unfloored width and floors after, as
            # twoway does (WP-31 E5, D-41d: under a scheme whose line is
            # vvthin, lwidth(*10) draws the 0.3 pt floor, test/fixtures/
            # colour_width_edges_truth.json lw.vvthin_x10).
            out = T._FlooredPx(T._LWIDTH_FLOOR_PT * T.PX_PER_PT)
            out.dash_pt = p
            return out
        return p * T.PX_PER_PT

    class _FlooredPx(float):
        """A pixel width floored at 0.3 pt; ``dash_pt`` holds the points
        it was asked for (``line_px``).  Its value is the floored width
        everywhere; only ``translate_lwidth``'s ``*#`` reads ``dash_pt``."""

    @staticmethod
    def size_medium_pt(kind: str) -> float:
        """The class's medium in points: marker 1.52778 rs, text and gap
        3.8194 rs (twoway's fallback for an unknown name, P1.12.2)."""
        if kind == "marker":
            return 1.52778 * OptionTranslator.PT_PER_RS
        if kind in ("text", "gap"):
            return 3.8194 * OptionTranslator.PT_PER_RS
        raise ValueError(f"unknown size kind {kind!r}")

    @staticmethod
    def css_pt(pt: float) -> str:
        """A CSS point size with at most two fixed decimals, floored at 0
        (``"14pt"``, ``"14.4pt"``, ``"8pt"`` for 7.99776); never an
        exponent, which Bokeh's FontSize validator rejects."""
        try:
            p = float(pt)
        except (TypeError, ValueError):
            p = 0.0
        if not math.isfinite(p) or p < 0:
            p = 0.0
        s = f"{p:.2f}".rstrip("0").rstrip(".")
        return (s if s not in ("", "-0") else "0") + "pt"

    @staticmethod
    def css_to_pt(css: Any) -> "float | None":
        """Read a ``"<number>pt"`` or ``"<number>px"`` CSS size in points
        (px x 0.75), else None."""
        if not isinstance(css, str) or len(css) > 64:
            return None
        m = OptionTranslator._CSS_SIZE_RE.fullmatch(css)
        if m is None:
            return None
        f = float(m.group(1))
        if not math.isfinite(f):
            return None
        return f if m.group(2) == "pt" else f * 0.75

    @staticmethod
    def size_ref_of(fig: Any) -> float:
        """The figure's reference length in inches, stamped by
        SchemeParser.apply_to_figure (a Python-only attribute); 4.0 when
        absent or not a finite number in (0, 100]."""
        v = getattr(fig, "_dash_size_ref_in", 4.0)
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return 4.0
        v = float(v)
        if math.isfinite(v) and 0 < v <= 100:
            return v
        return 4.0

    # ------------------------------------------------------------------
    # Stata linewidth keyword -> Stata units (style/linewidth-<name>.style, set val)
    # ------------------------------------------------------------------
    # Read from /Applications/StataNow/ado/base/style/linewidth-*.style and
    # measured in twoway's SVG 03oct2026 (WP-30 P1.12b): the ladder is linear
    # in Stata units, one unit 2.88 pt at the 4-inch reference.
    _LWIDTH_RS: dict = {
        "none": 0.0, "vvvthin": 0.000001, "vvthin": 0.01, "vthin": 0.15,
        "thin": 0.2, "medthin": 0.25, "medium": 0.3, "medthick": 0.45,
        "thick": 0.8, "vthick": 1.4, "vvthick": 2.6, "vvvthick": 4.2,
    }
    # twoway's gm_linewidth bound, in Stata units.
    _LWIDTH_MAX_RS: float = 10000.0
    # The SVG writer's floor for a non-zero stroke, in points (E4).
    _LWIDTH_FLOOR_PT: float = 0.3

    # ------------------------------------------------------------------
    # Stata line pattern → Bokeh dash specification (WP-31 E2)
    # The 17 linepattern-*.style files' numbers, in Stata relative units:
    # twoway draws a pattern number as 1 rs (min(width, height)/100 of the
    # graph), whatever the pen width (vvthin to vthick) and whatever the
    # graph's size (test/fixtures/symbol_pattern_truth.json pat.dash_w.*,
    # pat.dash_size.*, measured 16oct2026), so dash draws it as 1 rs,
    # 3.84 px, as every other relative size.  Names are case-sensitive
    # (twoway notes Dash, E12); "l" is solid and "b" blank.
    # ------------------------------------------------------------------
    _LPATTERN_MAP: dict[str, Any] = {
        "solid":              [],
        "l":                  [],
        "blank":              [0.0, 10.0],
        "b":                  [0.0, 10.0],
        "dash":               [2.0, 1.0],
        "dash_3dot":          [2.0, 0.9, 0.1, 0.9, 0.1, 0.9, 0.1, 0.9],
        "dash_dot":           [2.0, 0.9, 0.1, 0.9],
        "dash_dot_dot":       [2.0, 0.9, 0.1, 0.9, 0.1, 0.9],
        "dot":                [0.1, 0.7],
        "longdash":           [4.0, 1.0],
        "longdash_3dot":      [4.0, 1.0, 0.1, 1.0, 0.1, 1.0, 0.1, 1.0],
        "longdash_dot":       [4.0, 1.0, 0.1, 1.0],
        "longdash_dot_dot":   [4.0, 1.0, 0.1, 1.0, 0.1, 1.0],
        "longdash_shortdash": [4.0, 1.0, 0.8, 1.0, 0.8, 1.0, 0.8],
        "shortdash":          [0.8, 0.7],
        "shortdash_dot":      [0.8, 0.8, 0.1, 0.8],
        "shortdash_dot_dot":  [0.8, 0.8, 0.1, 0.8, 0.1, 0.8],
        "tight_dot":          [0.1, 0.4],
        "vshortdash":         [0.5, 0.7],
    }
    _LPATTERN_FORMULA_RE = re.compile(r"[l_\-.# ]{1,200}")

    @staticmethod
    def parse_color_alpha(
        value: str, option: str = "", times: int = 1, **ctx,
    ) -> "tuple[str | None, float | None]":
        """``(hex or None, opacity 0-1 or None)`` of a Stata colour option,
        read with Stata's colour grammar (``stata_colour``, WP-30 P1.13a).

        ``%#`` (0-100) is the opacity, beside ``*#`` in either order
        (``navy*.5%50`` and ``navy%50*.5`` are both ``#8da3b7`` at 0.5).  A
        bare ``*#`` or ``%#`` gives no colour of its own (``hex`` None; the
        site's base colour is section 43's).  Three answers, as twoway
        draws them: a colour; a malformed hex, multiplier or opacity gives
        ``(None, None)`` in silence, so the site keeps its default; an
        unknown or wrong-case colour is black, its own ``*#`` and ``%#``
        applied, and is noted in twoway's words, ``dash: named style <name>
        not found in class color, default attributes used``, when *option*
        is given.

        Args:
            value:  The option's text, e.g. ``"navy%80"``, ``"%50"``.
            option: The option the value came from; when given, an unknown
                    colour is reported through ``_dash_style_note``.
            times:  How many times twoway prints that note for *option*
                    (D80 batch 8, note_class_truth.json graph:
                    plotregion(color()), graphregion(color()),
                    legend(region(color())) and a box's bcolor() twice).
            ctx:    ``background``, ``foreground``, ``naturally_white`` for
                    ``stata_colour`` (a bound translator passes its scheme's).
        """
        st, hx, alpha = OptionTranslator.stata_colour(value, **ctx)
        if st == "keep":
            return None, None
        if st == "unknown" and option:
            _dash_style_note(option, OptionTranslator._colour_commas(
                OptionTranslator._colour_unquote(str(value))), "colour",
                "black", times=times)
        return hx, alpha

    @staticmethod
    def _colour_unquote(text: str) -> str:
        """An option's colour without one enclosing pair of quotes, plain
        ("...") or compound (`"..."'), as twoway reads it (measured
        18oct2026: title("T", color("1 2 3")) draws #010203, color("bogus")
        notes "named style bogus"); a quote with no partner is kept."""
        t = text.strip()
        if len(t) >= 2 and t[0] == '"' and t[-1] == '"' \
                and '"' not in t[1:-1]:
            return t[1:-1]
        if len(t) >= 4 and t.startswith('`"') and t.endswith('"\''):
            return t[2:-2]
        return text

    @staticmethod
    def _colour_commas(text: str) -> str:
        """An option's colour written with commas as twoway reads it: its
        first, third, fifth ... comma-separated parts joined by blanks
        (measured 18oct2026, StataNow 19.5: mcolor(255,,0,,0) is red,
        mcolor(,,red) red, mcolor(1,,2) "named style 1 2", black).  A form
        twoway refuses -- a second, fourth ... part not blank, or an even
        count of parts, the last before twoway's own editcopy -- is
        dash.ado's to refuse (_dash_colour_comma) and is kept as written,
        as is text without a comma."""
        if "," not in text:
            return text
        parts = text.split(",")
        if len(parts) % 2 == 0 or any(p.strip() for p in parts[1::2]):
            return text
        return " ".join(" ".join(parts[::2]).split())

    # Stata's colour token meaning "draw nothing".  Its own
    # color-none.style sets rgb "0 0 0" and then says `* values should not
    # matter' -- Stata never paints it.  dash mapped the name to white, which
    # was invisible on a white background and an opaque blob everywhere else;
    # taking the style file literally would paint it black.  Neither is what
    # Stata draws, so the token is handled rather than translated.
    _NO_COLOR: frozenset = frozenset({"none"})

    @staticmethod
    def _means_no_color(value) -> bool:
        """True when a colour option asks for nothing to be drawn."""
        return str(value).strip().lower() in OptionTranslator._NO_COLOR

    # ------------------------------------------------------------------
    # Stata's colour grammar (WP-30 P1.13a), measured against StataNow
    # 19.5's SVG export (plan section 30 Evidence E3; the fixture is
    # test/fixtures/colour_grammar_truth.json).
    # ------------------------------------------------------------------

    @staticmethod
    def _colour_parts(text: str) -> "tuple[str, str | None, str | None]":
        """``(base, multiplier, opacity)`` text of a colour, raw: the base
        runs to the first ``*`` or ``%``; the text between the two markers
        belongs to the first, the rest to the second, in either order
        (``navy*.5%50`` and ``navy%50*.5`` are both ``(navy, .5, 50)``;
        ``navy*.5*2`` is ``(navy, .5*2, None)``, which is malformed)."""
        cut = [k for k in (text.find("*"), text.find("%")) if k >= 0]
        if not cut:
            return text.strip(), None, None
        i = min(cut)
        base, rest = text[:i].strip(), text[i:]
        first = rest[0]
        other = "%" if first == "*" else "*"
        j = rest.find(other, 1)
        one = rest[1:j] if j >= 0 else rest[1:]
        two = rest[j + 1:] if j >= 0 else None
        mult, pct = (one, two) if first == "*" else (two, one)
        return base, mult, pct

    @staticmethod
    def _colour_cmyk(nums) -> "str | None":
        """``#rrggbb`` of CMYK *nums*, or None out of range (E3): when all
        four lie in [0, 1] they are proportions, each ``floor(v*255)``;
        otherwise each must be a whole number 0-255.  A channel is
        ``max(0, 255 - (C + K))`` (``"85 40 0 144"`` is ``#1a476f``)."""
        if len(nums) != 4:
            return None
        if all(0.0 <= x <= 1.0 for x in nums):
            v = [int(math.floor(x * 255 + 1e-9)) for x in nums]
        elif all(x == int(x) and 0 <= x <= 255 for x in nums):
            v = [int(x) for x in nums]
        else:
            return None
        c, m, y, k = v
        return "#%02x%02x%02x" % tuple(max(0, 255 - (q + k))
                                       for q in (c, m, y))

    @staticmethod
    def _colour_hsv(h: float, s: float, v: float) -> "str | None":
        """``#rrggbb`` of HSV, or None out of range (E3): the hue wraps mod
        360, S and V lie in [0, 1], each channel ``floor(x*255)``
        (``"hsv 209 .766 .435"`` is ``#19456e``, ``"hsv -30 1 1"``
        ``#ff007f``)."""
        if not (0.0 <= s <= 1.0 and 0.0 <= v <= 1.0):
            return None
        h = h % 360.0
        k = int(h / 60.0) % 6
        f = h / 60.0 - int(h / 60.0)
        p, q, t_ = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
        rgb = ((v, t_, p), (q, v, p), (p, v, t_),
               (p, q, v), (t_, p, v), (v, p, q))[k]
        return "#%02x%02x%02x" % tuple(int(math.floor(x * 255 + 1e-9))
                                       for x in rgb)

    @staticmethod
    def _colour_base(base: str, context: str, background, foreground
                     ) -> "tuple[str, str | None]":
        """``("ok", hex)``, ``("malformed", None)`` or ``("unknown", None)``
        for a colour without its ``*#``/``%#`` (TR-30.4), in this order: a
        Stata name (exact case); ``bg``/``background`` and
        ``fg``/``foreground`` (None there is unknown); ``#`` and six hex
        digits, anything else after ``#`` malformed; in a scheme file only,
        numbers separated by commas (3 RGB, 4 CMYK; out of range unknown,
        another count or a non-number malformed); ``hsv H S V`` (keyword in
        any case); three whole numbers 0-255 (RGB); four numbers (CMYK);
        anything else unknown.  Numbers are read by ``stata_number``."""
        T = OptionTranslator
        if base in T._COLOR_MAP:
            return "ok", T._COLOR_MAP[base]
        if base in ("bg", "background", "fg", "foreground"):
            hx = background if base[0] == "b" else foreground
            if hx is None or not T._HEX6_RE.fullmatch(str(hx)):
                return "unknown", None
            return "ok", str(hx).lower()
        if base.startswith("#"):
            if T._HEX6_RE.fullmatch(base):
                return "ok", base.lower()
            return "malformed", None
        if context == "scheme" and "," in base:
            nums = [T.stata_number(x) for x in base.split(",")]
            if len(nums) not in (3, 4) or any(x is None for x in nums):
                return "malformed", None
            if len(nums) == 3:
                if all(x == int(x) and 0 <= x <= 255 for x in nums):
                    return "ok", "#%02x%02x%02x" % tuple(int(x) for x in nums)
                return "unknown", None
            hx = T._colour_cmyk(nums)
            return ("ok", hx) if hx else ("unknown", None)
        toks = base.split()
        if toks and toks[0].lower() == "hsv":
            nums = [T.stata_number(x) for x in toks[1:]]
            if len(nums) == 3 and all(x is not None for x in nums):
                hx = T._colour_hsv(*nums)
                if hx:
                    return "ok", hx
            return "unknown", None
        nums = [T.stata_number(x) for x in toks]
        if len(nums) in (3, 4) and all(x is not None for x in nums):
            if len(nums) == 3:
                if all(x == int(x) and 0 <= x <= 255 for x in nums):
                    return "ok", "#%02x%02x%02x" % tuple(int(x) for x in nums)
                return "unknown", None
            hx = T._colour_cmyk(nums)
            return ("ok", hx) if hx else ("unknown", None)
        return "unknown", None

    @staticmethod
    def stata_colour(value: Any, *, context: str = "option",
                     background: "str | None" = "#eaf2f3",
                     foreground: "str | None" = "#000000",
                     naturally_white: Any = True,
                     base: Any = None,
                     ) -> "tuple[str, str | None, float | None]":
        """``(status, hex, opacity)`` of a colour as twoway reads it.

        *base* (WP-30 P1.13b) is the colour the site would draw without the
        option.  A value with no colour of its own (a bare ``*#``, ``%#`` or
        both) takes it when it fullmatches ``#rrggbb``; the multiplier and
        opacity then apply as to any colour (twoway: ``mcolor(*.5)`` on
        s2color's navy is ``#8da3b7``, ``*.5%50`` that at 0.5).  *base* is
        never parsed as text; without a usable one the answer is ``hex``
        None and the site keeps its colour.

        ``status`` is ``"ok"`` (``hex`` is the colour, None only for a bare
        ``*#``/``%#``, whose base colour is section 43's), ``"keep"`` (an
        option's malformed hex, multiplier or opacity: the site keeps its
        default, silently) or ``"unknown"`` (an unknown or wrong-case
        name, or a value out of range: black, with the value's own ``*#``
        and ``%#`` applied; the caller notes it).  In ``context="scheme"``
        (a scheme file) a malformed value is white, ``("ok", "#ffffff",
        None)``, and commas separate numbers.

        ``*#`` is ``GlyphMapper._blend_intensity`` (towards white below 1,
        divided above it, Stata's clamp, multiplied under *naturally_white*
        false): navy*.5 ``#8da3b7``, navy*1.5 ``#112f4a``, maroon*1.25
        ``#732a2f``, navy*52 ``#010304`` (WP-45 ST-22).  An empty ``*``
        or ``%`` is ignored; ``%#`` is 0-100.
        *background*/*foreground* are what ``bg``/``fg`` mean (None: they
        are unknown).  Never raises for a colour, never notes, never
        evaluates text; every hex fullmatches ``#[0-9a-f]{6}``.
        """
        T = OptionTranslator
        given = base
        if context not in ("option", "scheme"):
            raise ValueError(f"stata_colour: context {context!r}")
        scheme = context == "scheme"
        keep = ("ok", "#ffffff", None) if scheme else ("keep", None, None)
        text = str(value).strip()
        if len(text) > T._COLOUR_TEXT_MAX:
            return "unknown", "#000000", None
        if not scheme:
            text = T._colour_commas(T._colour_unquote(text).strip())
        if not text:
            return keep
        base, mult, pct = T._colour_parts(text)
        f = alpha = None
        if mult is not None and mult.strip():
            f = T.stata_number(mult)
            if f is None or f < 0:
                return keep
        if pct is not None and pct.strip():
            p = T.stata_number(pct)
            if p is None or not 0 <= p <= 100:
                return keep
            alpha = p / 100.0
        if not base:
            if (not scheme and isinstance(given, str)
                    and T._HEX6_RE.fullmatch(given)):
                hx = given.lower()
                if f is not None:
                    hx = GlyphMapper._blend_intensity(
                        hx, f, bool(naturally_white))
                return "ok", hx, alpha
            return "ok", ("#ffffff" if scheme else None), alpha
        st, hx = T._colour_base(base, context, background, foreground)
        if st == "unknown" and not scheme:
            # WP-45 ST-15: a color-<name>.style file's set rgb.
            alt = _dash_leaf_value("color", base.strip())
            if alt is not None:
                st, hx = T._colour_base(alt, context, background, foreground)
        if st == "malformed":
            return keep
        if st == "unknown":
            hx = "#000000"
        if f is not None:
            hx = GlyphMapper._blend_intensity(hx, f, bool(naturally_white))
        return st, hx, alpha

    @staticmethod
    def translate_mcolor(value: str, **ctx) -> str:
        """``#rrggbb`` of a Stata colour, read with Stata's colour grammar
        (``stata_colour``; WP-30 P1.13a).  A ``%#`` opacity is read and
        dropped (``parse_color_alpha`` keeps it).

        Raises:
            ValueError: for anything that is not a colour of its own: an
                unknown or wrong-case name, a malformed hex, multiplier or
                opacity, an empty value or a bare ``*#``/``%#``.
        """
        st, hx, _alpha = OptionTranslator.stata_colour(value, **ctx)
        if st == "ok" and hx is not None:
            return hx
        raise ValueError(
            f"Unknown Stata color: '{value}'. "
            "Use a Stata named color (e.g. 'navy'), an RGB triplet "
            "(e.g. '0 0 128'), or a hex code (e.g. '#1a476f')."
        )

    @staticmethod
    def translate_msymbol(value: str) -> str:
        """Return a Bokeh marker string for a Stata msymbol() value.

        Args:
            value: A Stata marker name (e.g. "circle", "Oh", "S").

        Returns:
            A Bokeh marker type string, e.g. "circle".

        Raises:
            ValueError: If the symbol is not recognised.
        """
        v = value.strip()
        # Case-sensitive, as Stata's style names are: twoway notes
        # msymbol(CIRCLE) and draws the scheme's symbol (WP-31 E12,
        # test/fixtures/symbol_pattern_truth.json sym.CIRCLE).
        result = OptionTranslator._MARKER_MAP.get(v)
        if result is None:
            raise ValueError(
                f"Unrecognised Stata marker symbol: '{value}'. "
                "Examples: circle, square, diamond, triangle, plus, x."
            )
        return result

    @staticmethod
    def symbol_traits(value: str, option: bool = False
                      ) -> "tuple[str, bool, float]":
        """``(marker, hollow, small-symbol factor)`` of a Stata symbol name.

        The marker is ``translate_msymbol``'s (which raises ``ValueError``
        for a name it does not know); hollow is ``_HOLLOW_SYMBOLS``; the
        factor is ``_SMALL_SYMBOL_FACTOR``'s, 1.0 for any other name.  The
        name is read as typed (Stata's names are case-sensitive, WP-31
        E12); twoway's drawing of each is in
        test/fixtures/symbol_pattern_truth.json.  *option* reads it as an
        msymbol() value, where x and v are smx and smv
        (``_OPTION_SYMBOL_SYNONYMS``); else as a scheme's or style file's.
        """
        marker = OptionTranslator.translate_msymbol(value)
        key = value.strip()
        if option:
            key = OptionTranslator._OPTION_SYMBOL_SYNONYMS.get(key, key)
        hollow = key in OptionTranslator._HOLLOW_SYMBOLS
        return (marker, hollow,
                OptionTranslator._SMALL_SYMBOL_FACTOR.get(key, 1.0))

    @staticmethod
    def translate_msize(value: str, default_px: "float | None" = None,
                        ref_in: float = 4.0) -> float:
        """Return the signed pixel size of a Stata msize() value.

        The value is read in Stata's units through resolve_size (marker
        kind): a number is a relative unit (3.84 px), a keyword is Stata's
        symbolsize ladder, ``*#`` multiplies *default_px* (the medium
        marker when None) and ``#pt``/``#in``/``#cm`` convert at *ref_in*.
        The result is signed; the callers floor it.

        Raises:
            ValueError: If the value is not a size.
        """
        T = OptionTranslator
        if default_px is None:
            default_px = T.size_medium_pt("marker") * T.PX_PER_PT
        return T.resolve_size(value, "marker", float(default_px) * 0.75,
                              ref_in) * T.PX_PER_PT

    @staticmethod
    def translate_lcolor(value: str, **ctx) -> str:
        """Return a CSS hex color string for a Stata lcolor() value."""
        return OptionTranslator.translate_mcolor(value, **ctx)

    @staticmethod
    def translate_lwidth(value: str, default_px: Any = None,
                         ref_in: float = 4.0,
                         default_pt: Any = None) -> float:
        """Return a pixel line width for a Stata lwidth() value.

        Line widths are Stata units on Stata's linewidth ladder (IR-1,
        P1.12.3; twoway measured 03oct2026, WP-30 P1.12b): a number and
        ``#rs`` are Stata units (2.88 pt each), ``#pt``/``#in``/``#cm`` are
        absolute at the graph's reference length *ref_in*, ``*#`` multiplies
        *default_pt* -- the site's unfloored width in points, which wins --
        else *default_px* (the width the site would draw; medium when
        absent), so the 0.3 pt floor applies once, after the multiply, as
        twoway applies it (WP-31 E6: xline(, lwidth(*2)) over a vvthin
        xyline draws the floor, test/fixtures/axis_look_truth.json),
        names are case-sensitive, and ``OptionTranslator.line_px`` turns
        the points into pixels with the 0.3 pt floor.

        Raises:
            ValueError: an unknown name, a negative width or one past
                10,000 Stata units.
        """
        T = OptionTranslator
        d = None
        if isinstance(default_px, (int, float)) and not isinstance(default_px, bool):
            d = float(default_px)
            if not (math.isfinite(d) and d >= 0):
                d = None
        dp = None
        if isinstance(default_pt, (int, float)) \
                and not isinstance(default_pt, bool):
            dp = float(default_pt)
            if not (math.isfinite(dp) and dp >= 0):
                dp = None
        if dp is None and d is not None:
            # A default the floor raised multiplies its own points (D-41d).
            _fp = getattr(default_px, "dash_pt", None)
            if isinstance(_fp, float) and math.isfinite(_fp) and _fp >= 0:
                dp = _fp
        default_pt = (dp if dp is not None else d * 0.75 if d is not None
                      else T._LWIDTH_RS["medium"] * T.PT_PER_RS)
        pt = T.resolve_size(value, "line", default_pt, ref_in)
        if pt < 0:
            raise ValueError(
                f"Line width '{value}' is negative; a width is 0 or more.")
        return T.line_px(pt)

    @staticmethod
    def lpattern_formula(text: str) -> "list[float] | None":
        """Stata's line-pattern formula decoded as linepattern.class
        _DecodePat decodes it (WP-31 E2): the numbers in Stata relative
        units, [] for solid (a text of l's, or of #'s alone), None for a
        character outside ``l _ - . #`` and space, or past 200 characters.

        ``l`` is a 4.6 line joined to a line before it; ``_`` a .45 space,
        a 3.70 dash and a .45 space; ``-`` .3, 1.4, .3; ``.`` .3, .1, .3;
        ``#`` a .45 space.  Adjacent spaces merge and a leading space is
        carried to the end of the period."""
        s = str(text).strip()
        if not s or OptionTranslator._LPATTERN_FORMULA_RE.fullmatch(s) is None:
            return None
        if s.replace("l", "").replace(" ", "") == "":
            return []
        arr: list = []
        tail = 0.0
        was_space = True
        for ch in s:
            if ch == " ":
                continue
            if ch == "l":
                if arr and not was_space:
                    arr[-1] += 4.6
                else:
                    arr.append(4.6)
                was_space = False
                continue
            if ch == "#":
                parts = ((0.45, True),)
            else:
                sp, ln = {"_": (0.45, 3.70), "-": (0.3, 1.4),
                          ".": (0.3, 0.1)}[ch]
                parts = ((sp, True), (ln, False), (sp, True))
            for v, is_space in parts:
                if is_space:
                    if not arr:
                        tail += v
                    elif was_space:
                        arr[-1] += v
                    else:
                        arr.append(v)
                    was_space = bool(arr) or was_space
                else:
                    arr.append(v)
                    was_space = False
        if arr and tail:
            if was_space:
                arr[-1] += tail
            else:
                arr.append(tail)
        return [round(v, 6) for v in arr]

    @staticmethod
    def translate_lpattern(value: str) -> Any:
        """Return a Bokeh dash list (pixels) for a Stata lpattern() value.

        A name of ``_LPATTERN_MAP`` (as typed: Stata's names are
        case-sensitive) or a formula (``lpattern_formula``) in Stata
        relative units, each drawn as 1 rs = 3.84 px (rounded to whole
        pixels, as Bokeh takes them) whatever the line's width, as twoway
        draws it (WP-31 E2,
        test/fixtures/symbol_pattern_truth.json).  An odd-length pattern
        gets a zero gap so its period ends as twoway's does
        (longdash_shortdash).  One level of double quotes is the text's.

        Returns:
            [] for solid, else on/off pixel lengths.

        Raises:
            ValueError: a name twoway does not know or a malformed formula
                (twoway notes it and draws solid).
        """
        T = OptionTranslator
        v = str(value).strip()
        if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
            v = v[1:-1].strip()
        nums = T._LPATTERN_MAP.get(v)
        if nums is None:
            nums = T.lpattern_formula(v)
        if nums is None:
            # WP-45 ST-7: a linepattern-<name>.style file's numbers.
            alt = _dash_leaf_value("linepattern", v)
            if alt is not None:
                nums = [float(t) for t in alt.split()]
        if nums is None:
            raise ValueError(
                f"Unrecognised Stata line pattern: '{value}'. "
                "Examples: solid, dash, dot, dash_dot, shortdash, longdash, "
                'or a formula such as "-.".'
            )
        # Bokeh's dash pattern takes whole pixels: each length is rounded,
        # and a dot or dash shorter than a pixel keeps one, so dot (.1 rs,
        # 0.38 px) still draws.
        unit = T.PT_PER_RS * T.PX_PER_PT
        out = [max(1, int(round(n * unit))) if n > 0 else 0 for n in nums]
        if len(out) % 2:
            out.append(0)
        return out


def _dash_graph_margin(fig, scheme, graph_opts):
    """graphregion(margin()) as additions to *fig*'s ``min_border_*``
    (WP-31 D11, D-37.a): every copy's margin() read over the scheme's
    ``margin graph`` sides (:attr:`SchemeParser.graph_margin_sides`,
    medium) through :func:`_dash_margin_sides`, in relative units of
    min(W, H); each side's change from the scheme's is added in px of
    min(``fig.width``, ``fig.height``) at build (measured: twoway's plot
    box moves by the change times min(W, H), whatever xsize()/ysize()).
    Bokeh has no outer margin but ``min_border``, and the axis labels sit
    inside it, as inside twoway's graph region margin.  Adds, never
    assigns (S32's sizing and S33's outergap() share the borders); a side
    never goes below 0.  A graph without margin(), and every side it
    leaves, keeps ``min_border_* is None`` -- Bokeh's inherit-from-
    ``min_border`` state (DECISIONS A18).  A by() graph is left alone:
    its graph region holds the array, not one panel.  An unknown text is
    noted once and drawn as zero, as twoway draws it."""
    go = graph_opts or {}
    raw = str(go.get("graphregion") or "")
    if "m" not in raw.lower() or str(go.get("by") or "").strip():
        return
    sch = scheme if scheme is not None else SchemeParser.fallback()
    start = [float(v) for v in sch.graph_margin_sides]
    sides = list(start)
    table = _dash_region_table()
    short_in = OptionTranslator.size_ref_of(fig)
    for tok in _dash_by_tokens(_dash_by_tokens_commas(raw)[0]):
        if "(" not in tok or _dash_subopt_canon(
                tok.split("(", 1)[0].strip(), table) != "margin":
            continue
        arg = _dash_unquoted(_dash_subopt_arg(tok))
        sides, noted = _dash_margin_sides(arg, sides, sch, short_in)
        _dash_span_sides(fig, sides)
        if noted is not None:
            shown = _dash_display(noted)
            _dash_warn_once(
                ("graph-margin", shown),
                f"dash: named style {shown} not found in class margin, "
                "default attributes used")
    if sides == start:
        return  # no margin() change: every min_border_* stays (A18)
    # WP-45 VF-4: the graph's box -- xsize()/ysize()'s, else the scheme's
    # graphsize -- at 96 px an inch; the follow redraws it at the size the
    # page draws.
    _gx = getattr(sch, "graphsize_x", None) or 5.5
    _gy = getattr(sch, "graphsize_y", None) or 4.0
    _box = _dash_graph_box_in(go, _gx, _gy) or (float(_gx), float(_gy))
    short = min(_box) * 96.0
    if not (short > 0):
        return
    follow = []
    # A side narrower than the scheme's comes off the graph region's own
    # margin, the box's padding (_dash_graph_region_box), and its border
    # stays: a border cannot go below what its axis takes, and the plot
    # stood short of twoway's (pairs mz-*, 15dec2026: 25 px, now 2).
    if any(sides[i] < start[i] for i in range(4)) \
            and getattr(fig, "_dash_gmargin_rs", None) is None:
        fig._dash_gmargin_rs = [max(0.0, min(sides[i], start[i]))
                                for i in range(4)]
        sides = [max(sides[i], start[i]) for i in range(4)]
    for name, i in (("min_border_left", 0), ("min_border_right", 1),
                    ("min_border_bottom", 2), ("min_border_top", 3)):
        rel = sides[i] - start[i]
        add = rel / 100.0 * short
        if not math.isfinite(add) or abs(add) < 1e-9:
            continue  # an untouched side keeps None (inherits min_border)
        cur = getattr(fig, name)
        if cur is None:
            cur = fig.min_border or 0  # None until set (Bokeh 3.8)
        new = max(0, int(round(cur + add)))
        setattr(fig, name, new)
        follow.append([name, float(rel), int(new - cur)])
    if follow:
        # D39 D-37.a: the side follows a resize of the page -- twoway's
        # margin is the change times min(W, H) at any size -- through the
        # figure's one size follow (WP-45 VF-4: its "sides" part).
        _dash_graph_follow(fig, "sides", follow)


def _dash_key_suboptions(fig, cell, mpx, band, gap, tpx, ring0=None):
    """clegend()'s sub-options on a key cell beside its figure (WP-42
    CV-15), in the 4-inch model's px (*mpx* the graph's smaller side,
    *band* the swatch band, *gap* the axis-to-title gap, *tpx* the
    title's size): altaxis -- the axis, its labels and title before the
    swatches (P_alt); region() -- the key's box (P_reg), painted by
    _DASH_KEY_CELL_JS, the figure's border then the box's inset and the
    rest the cell's; bmargin() -- the axis line's ends moved in and the
    axis and band across (P_bm); subtitle(), note() and caption() --
    Labels above and below the line (P_sub).  Sets the cell's near
    border (``_dash_key_near``, the swatches' side), its far border
    (``_dash_key_far``), the record's top and bottom insets (``inset``)
    and its texts (``texts``)."""
    spec = getattr(cell, "_dash_key_spec", None) or {}
    kc = cell._dash_keycell
    tl = getattr(cell, "_dash_key_title", None)
    alt = getattr(cell, "_dash_key_side", "right") == "left" and \
        getattr(cell, "_dash_key_place", "right") == "right"
    bm_rs = None
    if spec.get("bmargin"):
        bm_rs = _DASH_MARGIN_RS.get(str(spec["bmargin"]).strip().lower())
    dm = max(0.0, ((bm_rs if bm_rs is not None else _DASH_KEY_BOX_MARGIN_RS)
                   - _DASH_KEY_BOX_MARGIN_RS) / 100.0) * mpx
    shift = _DASH_KEY_BM_AXIS * dm
    border = getattr(fig, "min_border_right", 0) or 0
    plot_to_frame = float(border)
    if alt:
        # Plot region -> axis (the frame's left edge, the axis's side).
        to_axis = _DASH_KEY_ALT_PLOT_AXIS * mpx + shift
        tgap = gap - _DASH_KEY_GAP_TITLE * mpx + _DASH_KEY_ALT_AXIS_TITLE * mpx
        if tl is not None:
            tl.x = -tgap
        near_total = to_axis
        cell._dash_key_to_axis = near_total
        cell._dash_key_far = int(math.ceil(tgap + tpx / 2.0 + 2))
        cell._dash_key_near = 0
        # The band after the axis to the graph's inner edge.
        right = max(0, int(round(_DASH_KEY_ALT_END * mpx - band - shift)))
        cell._dash_key_alt_right = right
        plot_to_frame = to_axis
    elif shift:
        if not ring0:
            fig.min_border_right = int(round(border + shift))
        plot_to_frame = border + shift
        if tl is not None:
            tl.x = band + gap
        cell._dash_key_far = int(math.ceil(gap + max(
            tpx / 2.0 + 2, _DASH_KEY_GAP_END * mpx - shift)))
    if dm:
        # The swatches toward the axis (the band's end, its start under
        # altaxis) by the margin's share, across it at vlarge (P_bm_m,
        # P_bm, P_bm_v), drawn whole over the frame.
        kc["mid"] = band / 2.0 + _DASH_KEY_BM_BAND * dm \
            if not alt else band / 2.0 - _DASH_KEY_BM_BAND * dm
        cell._dash_key_bm = dm
        _d = dict(kc["src"].data)
        n = len(_d.get("y", []))
        if kc.get("vert", True):
            _d["x"] = [kc["mid"]] * n
        kc["src"].data = _d
        for r in cell.renderers:
            if getattr(r, "data_source", None) is kc["src"]:
                r.level = "overlay"
    reg = spec.get("region")
    if reg and not ring0:
        ins = _DASH_KEY_BOX_INSET * mpx
        pf = float(fig.min_border_right or 0)
        if pf > ins:
            # The figure's border is the box's inset; the rest is the
            # cell's, so the box is the cell's to paint.
            fig.min_border_right = int(round(ins))
            extra = int(round(pf - ins))
            if alt:
                cell._dash_key_far = int(cell._dash_key_far) + extra
            else:
                cell._dash_key_near = int(getattr(cell, "_dash_key_near", 0)
                                          or 0) + extra
        cell._dash_key_region = dict(reg, inset=ins, left=0.0)
    if alt:
        cell._dash_key_near = int(getattr(cell, "_dash_key_near", 0) or 0) \
            + int(getattr(cell, "_dash_key_alt_right", 0) or 0)
    # Above and below the line: bmargin()'s margin and the texts' room,
    # as shares of the frame (the plot region) at the nominal size.
    texts = list(getattr(cell, "_dash_key_texts", None) or [])
    if dm or texts:
        try:
            est = _dash_frame_borders(fig)
        except (AttributeError, TypeError, ValueError):
            est = {"above": 0, "below": 0}
        # The frame's height at the nominal size: the graph's less its
        # margin (a share of its width) and the figure's borders.
        nom = getattr(fig, "_dash_nominal_px", None) or (0, 0)
        unit = OptionTranslator.size_ref_of(fig) / 4.0 or 1.0
        gm = getattr(fig, "_dash_gmargin", None) or (0, 0, 0, 0)
        fh = (float(nom[1]) - (float(gm[2]) + float(gm[3])) / 100.0
              * float(nom[0])) / unit \
            - est.get("above", 0) - est.get("below", 0)
        if fh > 1:
            names = {getattr(t, "_dash_key_text", "") for t in texts}
            top = dm + (_DASH_KEY_SUB_TOP * mpx if "subtitle" in names else 0) \
                + (_DASH_KEY_TITLE_TOP * mpx if "title" in names else 0)
            bot = dm + (_DASH_KEY_NOTE_BOTTOM * mpx
                        if names & {"note", "caption"} else 0)
            it = _DASH_KEY_AXIS_INSET + top / fh
            ib = _DASH_KEY_AXIS_INSET + bot / fh
            kc["inset"] = [it, ib]
            lo, hi = cell._dash_key_axis.bounds
            rlo, rhi = _dash_key_range(lo, hi, [it, ib],
                                       log=bool(kc.get("log")))
            if kc.get("reverse"):
                rlo, rhi = rhi, rlo
            kc["range"].start, kc["range"].end = rlo, rhi
            box_c = _DASH_KEY_BOX_W * mpx / 2.0
            out, px = [], []
            below = 0
            for lab in texts:
                k = lab._dash_key_text
                if k == "title":
                    # clegend(title()) (LT-12, P_ti): its baseline above
                    # the line's top, centred on the key's box.
                    off = -_DASH_KEY_TITLE_BASE * mpx
                    frac = 1.0 - it - off / fh
                    x = box_c - plot_to_frame
                    px.append([lab.data_source, "top", off])
                elif k == "subtitle":
                    off = -_DASH_KEY_SUB_BASE * mpx
                    frac = 1.0 - it - off / fh
                    x = box_c - plot_to_frame
                    px.append([lab.data_source, "top", off])
                else:
                    off = (_DASH_KEY_NOTE_BASE
                           + below * _DASH_KEY_NOTE_STEP) * mpx
                    frac = ib - off / fh
                    below += 1
                    x = _DASH_KEY_NOTE_X * mpx - plot_to_frame
                    px.append([lab.data_source, "foot", off])
                lab.data_source.data = dict(lab.data_source.data, x=[x],
                                            y=[rlo + frac * (rhi - rlo)])
                out.append([lab.data_source, frac])
            kc["texts"] = out
            box = None
            tb = getattr(cell, "_dash_key_title_box", None)
            if tb is not None:
                # title(, box) (P_tbx): the title's band, from the line's
                # top before the title to its top, twoway's width about
                # the title (its text at 0.6 of its size a character).
                tt = _DASH_KEY_TITLE_TOP * mpx
                (tl,) = [t for t in texts if t._dash_key_text == "title"]
                tpt = OptionTranslator.css_to_pt(tl.glyph.text_font_size) \
                    or 11.0
                # The first paint's estimate (0.6 of the size a character);
                # _DASH_KEY_CELL_JS measures the drawn text.
                pad = _DASH_KEY_TITLE_PAD * mpx
                wmax = _DASH_KEY_TITLE_BOX_MAX * mpx
                w = min(wmax, 0.6 * tpt * 4.0 / 3.0 * len(
                    str(tl.data_source.data["text"][0])) + 2.0 * pad)
                cx = tl.data_source.data["x"][0]
                ft, fb = 1.0 - it + tt / fh, 1.0 - it
                tb.data_source.data = {
                    "left": [cx - w / 2.0], "right": [cx + w / 2.0],
                    "top": [rlo + ft * (rhi - rlo)],
                    "bottom": [rlo + fb * (rhi - rlo)]}
                tb.glyph.line_width = round(_DASH_KEY_TITLE_LINE * mpx, 3)
                box = [tb.data_source, tt, tl, pad, wmax, tpt]
            # The same in px of the drawn frame, which _DASH_KEY_CELL_JS
            # reads (this frame's height is _dash_frame_borders's estimate).
            cell._dash_key_px = {"top": top, "bot": bot,
                                 "ai": _DASH_KEY_AXIS_INSET,
                                 "log": bool(kc.get("log")),
                                 "reverse": bool(kc.get("reverse")),
                                 "axis": cell._dash_key_axis,
                                 "range": kc["range"], "texts": px,
                                 "box": box}


# ---- Sub-options: honour, or name ------------------------------------------
#
# dash.sthlp: "Nothing is ever dropped without being named."  It held for
# options (the ignoring note) and, since WP-11, for by()'s sub-options; it
# did not hold for the sub-options of legend(), xlabel()/ylabel(),
# xscale()/yscale(), the textbox options, xline()/yline() or filter().
# Measured 22sep2026, every one of those rendered with no warning in either
# mode.  One report, in by()'s words, from code both modes run.

def _dash_report_suboptions(option, tokens, seen=None, key=""):
    """Name the sub-options of *option* dash does not implement.

    Once per graph per render: the figure body runs once per by() panel,
    and *seen* -- a set the caller keeps for the render -- stops the same
    report repeating per panel.  *key* is the graph's name.
    """
    # WP-49 basic:PT-12: a sub-option twoway draws the same picture with
    # and prints no note for is taken in silence, as twoway takes it.
    toks = [t for t in tokens if t and not _dash_silent_subopt(option, t)]
    if not toks:
        return
    if seen is not None:
        mark = (key, option, tuple(toks))
        if mark in seen:
            return
        seen.add(mark)
    warnings.warn(
        "dash: %s() sub-option(s) not implemented and ignored: %s"
        % (option, " ".join(toks)), UserWarning, stacklevel=2)


def _dash_subopt_name(tok):
    """``holes(1)`` -> ``holes``; ``span`` -> ``span``."""
    return tok.split("(", 1)[0].strip().lower()


def _dash_silent_subopt(option, tok):
    """True when *tok*, a sub-option of *option* as typed, is one twoway
    takes, draws the same picture with and prints no note for: a row of
    _DASH_TW_SILENT_SUB (WP-49 basic:PT-12, generated from
    noted_option_truth.json's sub_probes).  The typed name is read as
    twoway abbreviates it through legend()'s, the axis scale's and the
    axis label's tables, else whole; the plot-type column is not compared
    (each row is a graph option measured on one base command).  A nested
    option (``legend(region)``) has no rows."""
    opt = str(option or "")
    if "(" in opt:
        return False
    name = _dash_subopt_name(str(tok or ""))
    table = {"legend": _DASH_LEGEND_SUBOPT_TABLE,
             "xscale": _DASH_AXSCALE_SUBOPT_TABLE,
             "yscale": _DASH_AXSCALE_SUBOPT_TABLE,
             "xlabel": _DASH_AXLABEL_SUBOPT_TABLE,
             "ylabel": _DASH_AXLABEL_SUBOPT_TABLE}.get(opt)
    full = (_dash_subopt_canon(name, table) if table else None) or name
    return any(r[0] == opt and r[1] == full for r in _DASH_TW_SILENT_SUB)

#: WP-49 basic:PT-12: the sub-options of graph options twoway takes and
#: draws nothing different with, printing no note -- (option, sub-option's
#: full name, the plot type of the base command measured), the rows of
#: dash_parse.mata's _dash_tw_silent_sub_tab(), generated from
#: noted_option_truth.json's sub_probes.  _dash_report_suboptions takes
#: each in silence.
# BEGIN tw_silent_sub (generated by scripts/gen_twoway_takes_table.py from test/fixtures/noted_option_truth.json; do not edit)
_DASH_TW_SILENT_SUB = (
    ("by", "spacers", "scatter"),
    ("legend", "angle", "scatter"),
    ("legend", "nodrawview", "scatter"),
    ("legend", "nostack", "scatter"),
    ("legend", "orientation", "scatter"),
    ("legend", "styleonly", "scatter"),
    ("subtitle", "width", "scatter"),
    ("text", "angle", "scatter"),
    ("title", "angle", "scatter"),
    ("title", "astextbox", "scatter"),
    ("xscale", "nolog", "scatter"),
    ("xscale", "noreverse", "scatter"),
    ("xscale", "ring", "scatter"),
    ("ylabel", "labelkeepleadingzero", "scatter"),
    ("yscale", "noreverse", "scatter"),
    ("yscale", "ring", "scatter"),
)
# END tw_silent_sub
_DASH_SUBOPT_INT_RE = re.compile(r"[+-]?\d+")


def _dash_subopt_canon(name, table):
    """The full name *name* abbreviates in *table*, or None.

    *name* is the typed name (the text before ``(``, stripped).  It matches
    in lower case only, from a row's minimum to its full name, the first
    row in table order winning -- the order twoway's parser stages try
    them, so ``c`` is ``cols`` in legend() and ``s`` is ``size``.
    """
    nm = str(name or "").strip()
    if not nm or nm != nm.lower():
        return None
    for row in table:
        if len(nm) >= len(row[1]) and row[0].startswith(nm):
            return row[0]
    return None


def _dash_subopt_arg(tok):
    """The argument of a ``name(arg)`` token: between the first ``(`` and
    a final ``)``, stripped."""
    arg = tok.split("(", 1)[1]
    arg = arg[:-1] if arg.endswith(")") else arg
    return arg.strip()


def _dash_subopt_resolve(copies, table):
    """twoway's reading of one option's sub-option tokens, copy by copy.

    *copies* is a list of token lists, one per copy in command order (a
    ``str`` or a flat token list is one copy).  Returns ``(names,
    problem)``: ``names[c][i]`` the full name of token *i* of copy *c* or
    None, and *problem* None or ``(c, i, 198, message)`` -- the message
    twoway prints (``option po() not allowed``, ``option labs incorrectly
    specified``).  Each stage, in order, names the still-unnamed tokens of
    every copy; a starred stage passes what it cannot take on, an unstarred
    one refuses it; what no stage named is refused.  Linear in tokens times
    rows.
    """
    if isinstance(copies, str):
        copies = [_dash_by_tokens(copies.strip())]
    elif copies and all(isinstance(t, str) for t in copies):
        copies = [list(copies)]
    copies = [list(c) for c in (copies or [])]
    names = [[None] * len(c) for c in copies]
    parts = [[(t.split("(", 1)[0].strip(), "(" in t) for t in c]
             for c in copies]

    def shown(c, i):
        nm, paren = parts[c][i]
        return nm + ("()" if paren else "")

    stages = {}
    for row in table:
        stages.setdefault(row[2], []).append(row)
    problem = None
    for stage in sorted(stages):
        rows = stages[stage]
        star = rows[0][4]
        index = {}
        for row in rows:
            index.setdefault(row[0], row)
        for c, toks in enumerate(copies):
            taken = set()
            for i, tok in enumerate(toks):
                if names[c][i] is not None:
                    continue
                nm, paren = parts[c][i]
                row = None
                if nm and nm == nm.lower():
                    for r in rows:
                        if len(nm) >= len(r[1]) and r[0].startswith(nm):
                            row = r
                            break
                bad = None
                if row is None:
                    bad = "none"
                else:
                    kind, check = row[3], row[5]
                    if (row[0], kind) in taken and (
                            kind == "a" or (star and kind == "w")):
                        bad = "taken"
                    elif (kind == "w") == paren:
                        bad = "form"
                    elif check in ("R", "I"):
                        rx = (_DASH_SUBOPT_REAL_RE if check == "R"
                              else _DASH_SUBOPT_INT_RE)
                        if not rx.fullmatch(_dash_subopt_arg(tok)):
                            bad = "form"
                if bad is None:
                    names[c][i] = row[0]
                    taken.add((row[0], row[3]))
                    continue
                if star:
                    continue
                if problem is None:
                    msg = "option %s %s" % (shown(c, i), (
                        "incorrectly specified" if bad == "form"
                        else "not allowed"))
                    problem = (c, i, 198, msg)
        if problem is not None:
            return names, problem
    for c, toks in enumerate(copies):
        for i in range(len(toks)):
            if names[c][i] is None:
                return names, (c, i, 198,
                               "option %s not allowed" % shown(c, i))
    return names, None


def _dash_by_region_options(by_raw):
    """by()'s own graphregion()/plotregion() copies (WP-31 D10, D-36.a):
    ``{"graphregion": str, "plotregion": str, "given": bool, "margin":
    [token, ...]}``, each the arguments of every copy joined by a space
    (one copy for ``_dash_region_spec``, which reads no text after a
    top-level comma; a later word wins, as a later copy does).

    Measured (by_remainder_truth.json ``regions_*``): twoway draws by()'s
    graphregion() as the whole graph's region, replacing an outer copy,
    and by()'s plotregion() as one region around the panel array; their
    margin() insets the array once.  dash draws the regions on every
    panel's border (the array) and chrome cell (:func:`_dash_by_side`);
    margin() is taken out here and named, as the array has no one inset
    of its own (*margin* lists the tokens, as typed)."""
    out = {"graphregion": "", "plotregion": "", "given": False,
           "margin": [], "outline": ""}
    try:
        text = by_raw if isinstance(by_raw, str) else str(by_raw or "")
    except Exception:  # noqa: BLE001
        return out
    _, comma, subs = text.partition(",")
    if not comma:
        return out
    parts = {"graphregion": [], "plotregion": []}
    table = _dash_region_table()
    for tok in _dash_by_tokens(subs.strip()):
        row, _typed, paren, arg = _dash_by_word(tok)
        if row not in parts or not paren:
            continue
        kept = []
        for sub in _dash_by_tokens(_dash_by_tokens_commas(arg)[0]):
            name = sub.split("(", 1)[0].strip()
            canon = _dash_subopt_canon(name, table)
            if canon == "margin":
                out["margin"].append("%s(%s)" % (row, sub))
            elif row == "plotregion" and canon in ("lcolor", "lwidth",
                                                   "lpattern", "lstyle"):
                # WP-31 D10b: by()'s plotregion() outline is drawn once
                # around the array (_dash_by_array_styles).
                out["outline"] = (out["outline"] + " " + sub).strip()
            else:
                kept.append(sub)
        if kept:
            parts[row].append(" ".join(kept))
    for k, v in parts.items():
        if v:
            out[k] = " ".join(v)
            out["given"] = True
    return out


def _dash_by_apply_regions(figs, cells, graph_opts, scheme, seen=None,
                           key=""):
    """by()'s own regions on the array (WP-31 D10, D-36.a): every panel's
    border takes by()'s graphregion() then plotregion() (twoway's array
    region sits over the graph region), each chrome cell's border and
    background by()'s graphregion(); a panel's frame keeps the graph's
    own plotregion().  margin() is named once
    (:func:`_dash_by_region_options`).  Nothing is drawn when by() gives
    neither region."""
    go = graph_opts or {}
    reg = _dash_by_region_options(go.get("by", ""))
    outer = str(go.get("graphregion") or "").strip()
    if not reg["given"] and not outer:
        return
    # An outer graphregion() under by() is each panel's own graph region,
    # which twoway draws invisible (measured: regions_outer_only keeps the
    # scheme's region); only by()'s copy colours the array.
    graph = reg["graphregion"]
    panel = " ".join(v for v in (graph, reg["plotregion"]) if v)
    if _dash_by_grid_options(go.get("by", "")).get("grid"):
        # A panel grid's panels are whole graphs: graph combine paints
        # its plot region round them (_dash_by_grid_band), not on them.
        panel = graph
        if not graph and not outer:
            return
    for fig in figs or ():
        if outer and not panel:
            # The scheme's graph region again, over the outer copy the
            # panel was built with: border fill and no border line.
            from bokeh.models import Plot
            fig.border_line_color = Plot().border_line_color
        _dash_apply_regions(fig, dict(go, graphregion=panel), scheme, seen,
                            key)
        if not panel:
            sch = scheme if scheme is not None else SchemeParser.fallback()
            fig.border_fill_color = sch.background_color
    for cell in cells or ():
        if cell is None or not graph:
            continue
        _dash_apply_regions(cell, {"graphregion": graph}, scheme, seen, key)
        cell.background_fill_color = cell.border_fill_color
        cell.outline_line_color = None
        if str(getattr(cell, "name", "") or "").startswith("dash_by_yaxis_"):
            # The outer y axis cell lies over its panel's left margin
            # and paints no fill (_dash_by_yaxis_cell).
            cell.border_fill_alpha = 0.0
            cell.background_fill_alpha = 0.0


def _dash_graph_region_box(item, pct, fill):
    """*item* (a figure or a by() grid) drawn inside its graph region
    (WP-45 GW-6): the scheme's graph margin *pct* (percentages of its
    width, CSS order top right bottom left) as the item's own CSS padding
    and the region's *fill* as its background, through its ``styles``
    (no inline style text; the model tree is unchanged).  Tags the item
    ``dash_graph_region``; returns it."""
    st = dict(item.styles or {})
    # What the item's own styles already inset or widen it by (a by()
    # grid's graphregion(margin()) change, WP-41 BY-18: padding, or a
    # negative margin with its width widened), in CSS order t r b l, joins
    # the scheme's margin: one padding, never below 0.
    tot = [pct[3], pct[1], pct[2], pct[0]]
    for key in ("padding", "margin"):
        vals = re.findall(r"-?[0-9.]+(?=%)", str(st.get(key, "") or ""))
        if len(vals) == 4:
            tot = [a + float(b) for a, b in zip(tot, vals)]
    for key in ("margin", "width", "max-width", "overflow"):
        st.pop(key, None)
    tot = [max(0.0, v) for v in tot]
    item._dash_gm_total = [tot[3], tot[1], tot[2], tot[0]]
    st["padding"] = " ".join("%.4g%%" % v for v in tot)
    st["box-sizing"] = "border-box"
    # BokehJS sizes its event and overlay layers to the box, not to what
    # the padding leaves: without this they overhang the cell by the
    # margin and the page scrolls sideways (measured: 778 px at 768).
    st["overflow"] = "hidden"
    if isinstance(fill, str) and fill and "background-color" not in st:
        st["background-color"] = fill
    item.styles = st
    if "dash_graph_region" not in (item.tags or []):
        item.tags = list(item.tags or []) + ["dash_graph_region"]
    return item


def _dash_region_align(raw, word):
    """The last ``lalign()`` or ``ilalign()`` (*word*) of a region option
    *raw*, as ``inside``, ``outside`` or ``center``, or None (WP-45
    ST-21)."""
    table = _dash_region_table()
    got = None
    for tok in _dash_by_tokens(_dash_by_tokens_commas(str(raw or ""))[0]):
        if "(" not in tok or _dash_subopt_canon(
                tok.split("(", 1)[0].strip(), table) != word:
            continue
        v = _dash_unquoted(_dash_subopt_arg(tok)).strip().lower()
        for full in ("inside", "outside", "center"):
            if v and full.startswith(v):
                got = full
    return got


def _dash_plot_line_align(fig, raw):
    """plotregion(lalign()) as twoway draws it (WP-45 ST-21 residual;
    figure_geometry_truth.json I_pli, I_plc, I_pla: a 25.92-unit line
    inside the plot region's edge 522.79 at inside, its centre 535.75; on
    the edge at center; outside it at outside, its centre 509.83).  Bokeh
    strokes the frame's outline centred on the frame's edge and clips the
    image level to the frame, so at inside the outline moves to a
    BoxAnnotation over the whole frame at the image level, twice the
    width: the frame's clip leaves its inner half, the width asked (D69:
    an annotation inside the frame), drawn under the layers as twoway
    draws it.  center and outside keep Bokeh's centred outline: outside
    the frame there is no canvas on a side without an axis (the graph
    region's margin is the page's, round the canvas), so an outside line
    would be cut there (measured in Chrome at 1400 px, before GW-6 set
    min_border 0: 5 of its 6.72 px drawn above the frame; now none);
    dash.sthlp documents it (Differences from twoway).  Only when lalign(inside) is given: the default line stays
    centred, half its width off twoway's.  The box is tagged
    ``dash_plot_line`` (the width scale draws it at the outline's scale,
    D66).  Returns the box, or None."""
    from bokeh.models import BoxAnnotation
    if _dash_region_align(raw, "lalign") != "inside" \
            or fig.outline_line_color is None:
        return None
    w = fig.outline_line_width
    if isinstance(w, bool) or not isinstance(w, (int, float)) or not w > 0:
        return None
    box = BoxAnnotation(
        level="image", fill_color=None, fill_alpha=0.0,
        line_color=fig.outline_line_color,
        line_alpha=fig.outline_line_alpha, line_width=2.0 * w,
        line_dash=fig.outline_line_dash, tags=["dash_plot_line"],
        propagate_hover=False, editable=False)
    fig.outline_line_color = None
    fig.center = [box] + list(fig.center)
    return box


def _dash_graph_inner_line(fig, raw, sch, scheme, ref_in):
    """graphregion()'s inner box line on *fig* (WP-45 ST-21, GW-19), as
    twoway draws it (figure_geometry_truth.json I_ilc, I_ifc, I_ila): any
    of istyle() ilstyle() ilcolor() ilwidth() ilpattern() icolor()
    ifcolor() draws a line round the inner box -- the graph region inside
    its margin, the figure itself -- in the scheme's background colour at
    ``thin`` unless the il* options say otherwise (ifcolor(red) alone
    outlines it white), aligned by ilalign() (inside by default).
    Recorded as ``fig._dash_giline = (line, alpha, width, dash, align)``
    for :func:`_dash_graph_outline`; nothing without an inner option."""
    table = _dash_region_table()
    inner = {"istyle": "style", "ilstyle": "lstyle", "ilcolor": "lcolor",
             "ilwidth": "lwidth", "ilpattern": "lpattern"}
    toks = _dash_by_tokens(_dash_by_tokens_commas(str(raw or ""))[0])
    if any("(" not in t and _dash_subopt_canon(t.strip(), table)
           == "marginonly" for t in toks):
        return
    mapped, any_inner = [], False
    for tok in toks:
        if "(" not in tok:
            continue
        full = _dash_subopt_canon(tok.split("(", 1)[0].strip(), table)
        if full in inner:
            any_inner = True
            if not (full == "istyle" and _dash_unquoted(
                    _dash_subopt_arg(tok)).strip() == "none"):
                mapped.append("%s(%s)" % (inner[full], _dash_subopt_arg(tok)))
        elif full in ("icolor", "ifcolor"):
            any_inner = True
    if not any_inner:
        return
    st, _named = _dash_region_spec(" ".join(mapped), "graphregion", {
        "fill": None, "fill_alpha": 1.0, "line": sch.background_color,
        "line_alpha": 1.0,
        "line_width": OptionTranslator.translate_lwidth("thin",
                                                        ref_in=ref_in),
        "line_dash": []}, scheme, ref_in)
    fig._dash_giline = (st["line"], st["line_alpha"], st["line_width"],
                        st["line_dash"],
                        _dash_region_align(raw, "ilalign") or "inside")
