"""dash_render_legend.py -- a part of dash's renderer: the legend.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations
# Marks the Legend that a discrete colorvar() builds, so the plot-legend
# rebuild can leave it alone.  A colour key is not a series key: Stata
# suppresses it with clegend(), not legend().
_COLORVAR_LEGEND_NAME = "_dash_clegend"


def _dash_contourline_legend_follow(rec, cuts, colours, widths):
    """contourline's level legend (its record *rec*, made by
    ``GlyphMapper._contourline_key``) keyed for *cuts* (lowest first) in
    the lines' *colours* and *widths* (px): one key a cut, highest first,
    labelled by clabels() else the cut in the record's format, from the
    record's pool (WP-42 LT-22: after a filter move twoway keys the levels
    it draws over the kept rows).  The page's own
    ``dash_contourline_legend``, run on stand-ins for the legend and its
    items; Python copies back each item's label, line colour and width and
    the legend's items.  Never raises; a model is written only when its
    value changes."""
    try:
        pool = list(rec["pool"])
        lg = rec["legend"]
        items = [DashStandIn(
            i=float(i), label=getattr(it.label, "value", it.label
                                      if not isinstance(it.label, dict)
                                      else it.label.get("value")),
            renderers=[{"glyph": DashStandIn(
                line_color=it.renderers[0].glyph.line_color,
                line_width=float(it.renderers[0].glyph.line_width))}])
            for i, it in enumerate(pool)]
        _r, (after, *_rest) = _dash_js_after(
            "dash_contourline_legend",
            DashStandIn(legend=DashStandIn(items=[]), pool=items,
                        labs=list(rec.get("labs") or []),
                        fmt=rec.get("fmt") or "%9.0g",
                        dp=rec.get("dp") or "period"),
            [float(c) for c in cuts], list(colours or []),
            [float(w) for w in widths or []])
        for it, b in zip(pool, after["pool"]):
            if isinstance(b["label"], dict):
                it.label = {"value": b["label"]["value"]}
            g, gb = it.renderers[0].glyph, b["renderers"][0]["glyph"]
            if g.line_color != gb["line_color"]:
                g.line_color = gb["line_color"]
            if g.line_width != gb["line_width"]:
                g.line_width = gb["line_width"]
        new = [pool[int(x["i"])] for x in after["legend"]["items"]]
        if list(lg.items) != new:
            lg.items = new
    except (KeyError, AttributeError, TypeError, ValueError, IndexError):
        return
#: legend(bplacement(compass)): the box's place in its panel (WP-31 D4).
_DASH_BPLACEMENT_LOCATION = {
    "n": "top_center", "north": "top_center",
    "ne": "top_right", "neast": "top_right",
    "e": "center_right", "east": "center_right",
    "se": "bottom_right", "seast": "bottom_right",
    "s": "bottom_center", "south": "bottom_center",
    "sw": "bottom_left", "swest": "bottom_left",
    "w": "center_left", "west": "center_left",
    "nw": "top_left", "nwest": "top_left",
    "c": "center", "center": "center",
}


#: legend(top), legend(bottom), legend(left) and legend(right) are not
#: twoway's: it refuses each, "option top not allowed", r(198) (measured
#: 23sep2026), and so does dash.ado (_dash_check_legend).  They were read
#: here as placements INSIDE the plot -- top_center and so on -- where twoway
#: places nothing, and the word was found anywhere in the text, so
#: legend(label(1 "left")) moved the legend too.  A spec that carries one
#: anyway gets it named as a legend() sub-option dash does not implement.


def _dash_legend_parts(legend_opt):
    """``(words, calls)``: legend()'s bare words and its ``name(arg)``
    sub-options, read as sub-options and never out of quoted text.

    The tokens are named as twoway names them (WP-30 P1.19): one copy
    resolved with ``_DASH_LEGEND_SUBOPT_TABLE``, so ``c(2)`` is ``cols``,
    ``posi(6)`` ``position`` and a capitalised ``OFF`` nothing.  ``words``
    is the set of full names of the bare words; ``calls`` is the list of
    ``(full, argument, typed_name)`` triples in the order written.  A token
    with no name is left out (``_dash_legend_unsupported`` names it).
    _dash_apply_legend searched the raw text with regular expressions, so
    a label's own words were read as sub-options: legend(label(1 "Turned
    off")) hid the legend, label(1 "on") forced one onto a one-key graph,
    and label(1 "left"), label(2 "pos(3)") and label(1 "ring(0)") moved it.
    """
    words, calls = set(), []
    toks = _dash_by_tokens(str(legend_opt or "").strip())
    names, _ = _dash_subopt_resolve([toks], _DASH_LEGEND_SUBOPT_TABLE)
    for tok, name in zip(toks, names[0] if names else []):
        if name is None:
            continue
        if "(" in tok:
            arg = tok.split("(", 1)[1]
            arg = arg[:-1] if arg.endswith(")") else arg
            calls.append((name, arg, tok.split("(", 1)[0].strip()))
        else:
            words.add(name)
    return words, calls


def _dash_legend_arg(calls, names, pattern=None):
    """The argument of the FIRST sub-option in *calls* named one of
    *names* -- the one the old whole-text search found -- or None; with
    *pattern*, the match of an argument that matches it whole."""
    for name, arg, *_ in calls:
        if name in names:
            if pattern is None:
                return arg.strip()
            m = re.fullmatch(pattern, arg.strip())
            if m:
                return m
    return None


#: One word of legend(order()): a run up to the next blank or string.
_DASH_ORDER_WORD_RE = re.compile(r'(?:[^\s"`]|`(?!"))+')
_DASH_ORDER_BLANK_RE = re.compile(r"\s+")


def _dash_parse_legend_order(arg):
    """legend(order()) read as twoway's ``orderinfo``: ``{#|-} ["text"
    ["text" ...]]`` repeated (legend_options.sthlp:104-111, 216-275).

    Returns ``[(key, lines), ...]`` in the order written: *key* is the
    key number (an ``int`` of at most six digits, as
    ``_DASH_LEGEND_LABEL_RE`` bounds a label's) or ``"-"`` for a text-only
    row, and *lines* the strings that followed it, each a line (a compound
    string keeps what it holds).  An empty string ends that entry's lines,
    as it ends a textbox's, so ``- ""`` has none and draws nothing.  A
    longer number, or a negative one, starts nothing and closes the entry
    before it; ``+1`` is key 1; any other bare word voids the whole
    order(), returning ``[]``, as twoway ignores it.  One linear pass, no
    regex over the whole text.
    """
    text = str(arg or "")
    out, cur, closed = [], None, False
    i, n = 0, len(text)
    while i < n:
        m = _DASH_ORDER_BLANK_RE.match(text, i)
        if m:
            i = m.end()
            continue
        if text[i] == '"' or text.startswith('`"', i):
            start, end, i = _textbox_string_end(text, i)
            if cur is not None and not closed:
                if end == start:
                    closed = True
                else:
                    cur.append(text[start:end])
            continue
        m = _DASH_ORDER_WORD_RE.match(text, i)
        if m is None:  # a lone backtick: skipped
            i += 1
            continue
        word, i = m.group(), m.end()
        digits = word[1:] if word[:1] in "+-" else word
        is_num = bool(digits) and digits.isdigit() and digits.isascii()
        if word == "-" or (is_num and word[0] != "-" and len(digits) <= 6):
            cur, closed = [], False
            out.append(("-" if word == "-" else int(digits), cur))
        elif is_num:
            cur = None  # a key that never exists: -2, or 7+ digits
        else:
            # twoway: "x not an integer, option order() ignored" -- the
            # whole order() is ignored (WP-30 P1.19; Stata prints the note).
            return []
    return out


def _dash_move_legend(fig, legend, side, location="center", ring=3):
    """Move an attached Legend into one of the figure's side panels, as
    Stata's ring 3: nearest the plot, and centred.

    Bokeh lays a side panel out in list order, the first item nearest the
    plot (``above`` and ``left`` are reversed on the way, to the same
    effect).  ``add_layout`` appends, so the legend went OUTSIDE whatever
    was already there: under s2color ``fig.below`` was ``[axis, note,
    caption, legend]`` and the note and caption sat between the plot and
    the legend; under economist the legend sat between the title and the
    subtitle.  Stata's rings are the other way round -- legend 3, note 4,
    caption 5, subtitle 6, title 7 (scheme-s2color.scheme:1946-1951) --
    so the legend goes in after the panel's axes and before everything
    else.  After the axes, not at index 0: the axis is ring 1-2 and a
    legend between the frame and the tick labels is what no scheme asks
    for.

    A side-panel legend is positioned by its ``location`` within the
    panel, and Bokeh's default ``top_right`` drew it flush right under
    the plot where Stata centres a 6 o'clock legend (and centres a 3
    o'clock one vertically).  Both modes come through here, so they
    cannot disagree.  *location* is the box's place in the panel
    (``_DASH_CLOCK_PANEL_LOCATION``: a corner clock sits at that end of
    its side, WP-31 D4); *side* ``"center"`` puts it inside the plot.
    """
    from bokeh.models import Axis
    for container in (fig.center, fig.above, fig.below, fig.left, fig.right):
        try:
            if legend in container:
                container.remove(legend)
        except (TypeError, ValueError):
            pass
    if side == "center":
        fig.center = list(fig.center) + [legend]
        legend.location = location
        return
    panel = list(getattr(fig, side))
    # After the edge titles too (WP-31 D2): t1title() .. r2title() are
    # rings 1 and 2, inside the legend's ring 3.  And after every text box
    # tagged ``ring=<n>`` with n <= the legend's ring (WP-31 D4, DECISIONS
    # A31): a title placed at ring(1) or ring(2) sits inside a ring 3
    # legend, one at ring(4) outside it.

    def _inside(m):
        if isinstance(m, Axis):
            return True
        tags = [str(t) for t in (getattr(m, "tags", None) or [])]
        if "dash_edge_title" in tags:
            return True
        for t in tags:
            if t.startswith("ring="):
                r_ = _dash_ring_of_tag(t)
                return r_ is not None and r_ <= ring
        return False
    at = 1 + max((i for i, m in enumerate(panel) if _inside(m)), default=-1)
    panel.insert(at, legend)
    setattr(fig, side, panel)
    legend.location = location


def _dash_legend_text_box(scheme, box):
    """``(size, colour)`` of legend()'s *box* text box (title, subtitle,
    note or caption) in *scheme*, or ``(None, None)`` (WP-43 LT-1)."""
    styles = getattr(scheme, "legend_text_styles", None) or {}
    fn = getattr(scheme, "textbox_style", None)
    if not styles.get(box) or fn is None:
        return (None, None)
    return fn(styles[box]) or (None, None)


#: region()'s sub-options of legend() dash draws, and their twoway
#: minimum abbreviations (areastyle's options).
_DASH_LEGEND_REGION_NAMES = (("fcolor", "fc"), ("lcolor", "lc"),
                             ("lwidth", "lw"), ("lpattern", "lp"),
                             ("color", "color"), ("margin", "margin"),
                             # WP-43 LT-6: areastyle's style(), lstyle()
                             # and lalign().
                             ("style", "sty"), ("lstyle", "lst"),
                             ("lalign", "la"))


def _dash_legend_bmargin(fig, legend, arg, scheme=None):
    """legend(bmargin()) on the series *legend*, placed by step 4 (S3
    batch 3, D-43-03.e): every marginstyle form over the scheme's
    ``margin legend_boxmargin``, each side reserved as twoway reserves it
    (legend_box_truth.json bm_t20 .. pos0_bm: the plot region gives way
    by the sides across the legend's panel, and the box moves by the
    change of the sides it faces, half the difference when centred).
    BokehJS 3.8 and 3.9 give a side panel the box plus two ``margin``
    across it and put the box ``margin`` from an edge its location is
    anchored to, else centred; so across a side panel ``margin`` is the
    mean of the two sides (0 inside the plot region), and the rest, in
    4-inch px (dy down), is kept as ``legend._dash_bm_move``, which
    :func:`_dash_legend_layout` adds to the layout sheet's translate and
    :func:`_dash_apply_scale` multiplies.  Returns False for a value
    twoway would note."""
    T = OptionTranslator
    text = str(arg or "").strip()
    if not text or len(text) > 64:
        return False
    u = T.PT_PER_RS * T.PX_PER_PT
    start = None
    if scheme is not None:
        raw = str((getattr(scheme, "_props", None) or {}).get(
            "margin legend_boxmargin", "") or "").strip().strip(
            '"').lower()[:64]
        got = scheme.margin_sides(raw or "small")
        if got:
            start = [float(v[1]) / T.PT_PER_RS if isinstance(v, tuple)
                     else float(v) for v in got]
    if start is None:
        m0 = legend.margin if isinstance(legend.margin, (int, float)) \
            and not isinstance(legend.margin, bool) else 0
        start = [float(m0) / u] * 4
    sides, _noted = _dash_margin_px(text, start, scheme)
    if sides is None:
        return False
    l_, r_, b_, t_ = sides
    panel = next((sd for sd in ("below", "above", "left", "right")
                  if fig is not None
                  and legend in list(getattr(fig, sd, None) or ())), None)
    if panel in ("below", "above"):
        m = int(round((t_ + b_) / 2.0))
    elif panel in ("left", "right"):
        m = int(round((l_ + r_) / 2.0))
    else:
        m = 0
    loc = legend.location
    if isinstance(loc, str):
        loc = {"top": "top_center", "bottom": "bottom_center",
               "left": "center_left", "right": "center_right",
               "center": "center_center"}.get(loc, loc)
        vy, _sep, hx = loc.partition("_")
    else:
        vy = hx = ""
    dx = {"left": l_ - m, "right": m - r_,
          "center": (l_ - r_) / 2.0}.get(hx, l_)
    dy = {"top": t_ - m, "bottom": m - b_,
          "center": (t_ - b_) / 2.0}.get(vy, -b_)
    # Measured in headless Chrome (Bokeh 3.8 and 3.9 alike, both modes):
    # a side panel's box sits lower than the rule above by the margin's
    # change times 1 - its y anchor above or below the plot (top 1,
    # centre 0.5, bottom 0), and left of it by the change times its x
    # anchor beside the plot on the left (left 0, centre 0.5); beside it
    # on the right as the rule says.  The move takes it back.
    m0 = getattr(legend, "_dash_bm_m0", None)
    if m0 is None:
        m0 = legend.margin if isinstance(legend.margin, (int, float)) \
            and not isinstance(legend.margin, bool) else 0
        legend._dash_bm_m0 = m0
    dm = m - m0
    if panel in ("below", "above"):
        dy -= dm * {"top": 1.0, "center": 0.5}.get(vy, 0.0)
    elif panel == "left":
        dx += dm * {"center": 0.5, "right": 1.0}.get(hx, 0.0)
    legend.margin = max(0, min(5000, m))
    legend._dash_bm_move = (dx, dy)
    return True


def _dash_legend_box(legend, calls, words, *, chrome=None, fig=None,
                     seen=None, key=""):
    """legend()'s box and text sub-options on the series *legend* (WP-31
    D4): region() -> the border and fill, bmargin() ->
    Bokeh's ``margin``, region(margin()) -> ``padding``, color() -> the
    key text's colour, textwidth() -> ``label_width``, title() and
    subtitle() -> the legend's title in the scheme's leg_title and
    leg_subtitle text boxes, placed, framed and drawn in two styles by
    :func:`_dash_legend_title_block` (WP-43 LT-1, LT-15).  Colours through Stata's colour
    grammar, sizes through ``OptionTranslator.resolve_size``; text stays
    a DOM text node (test_label_sinks.py)."""
    T = OptionTranslator

    def _note(where, value, what, using="the scheme's default"):
        # _dash_style_note's wording, nested one level deeper:
        # legend(region(lwidth(bogus))).
        shown = _dash_display(value)
        head = ("legend(%s(%s)))" % (where[:-1], shown)
                if where.endswith(")") else "legend(%s(%s))" % (where, shown))
        _dash_warn_once(("dash", "legend", where, str(value), what),
                        f"dash: {head} is not a recognised {what}; "
                        f"using {using}.")

    def _colour(raw, option, times=1):
        r = str(raw or "").strip()
        if T._means_no_color(r.lower()):
            return "none"
        hx, _a = T.parse_color_alpha(r, option, times=times)
        return hx

    ch = chrome or {}
    scheme = getattr(fig, "_dash_scheme", None) if fig is not None else None
    head = tail = None
    lalign = None

    def _style(sub, box):
        # (size, colour) of legend(<box>()): the scheme's leg_<box> text
        # box, then tstyle(), then size() and color() (WP-43 LT-1).
        size = ch.get("legend_%s_size" % box) or legend.label_text_font_size
        colour = ch.get("legend_%s_color" % box) or legend.label_text_color
        if sub.get("tstyle"):
            sch = scheme if scheme is not None else \
                SchemeParser.resolve_or_fallback("s2color", "legend()")
            st = sch.textbox_style(str(sub["tstyle"]))
            if st is None:
                _dash_warn_once(
                    ("textboxstyle", str(sub["tstyle"])),
                    "dash: named style %s not found in class textboxstyle, "
                    "default attributes used"
                    % _dash_display(str(sub["tstyle"])))
                st = sch.textbox_style("body")
            if st is not None:
                size, colour = st
        if sub.get("color"):
            c = _colour(sub["color"], "legend(%s(color))" % box)
            if c and c != "none":
                colour = c
        if sub.get("size"):
            try:
                _base = float(str(size)[:-2])
            except (TypeError, ValueError):
                _base = 10.0
            try:
                _pt = T.resolve_size(str(sub["size"]), "text", _base)
                if not 0 < _pt <= 1000:
                    raise ValueError("not a size")
                size = f"{round(_pt, 3):g}pt"
            except (ValueError, TypeError):
                _note("%s(size)" % box, sub["size"], "size")
        return size, colour

    for name, arg, typed in calls:
        if name == "region":
            for tok in _dash_by_tokens(str(arg or "").strip()):
                if "(" not in tok:
                    _dash_report_suboptions("legend(region)", [tok])
                    continue
                nm, inner = tok.split("(", 1)
                inner = inner[:-1] if inner.endswith(")") else inner
                nm = nm.strip().lower()
                full = next((f for f, mn in _DASH_LEGEND_REGION_NAMES
                             if f.startswith(nm) and len(nm) >= len(mn)),
                            None)
                where = "region(%s)" % nm
                if full in ("lcolor", "fcolor", "color"):
                    # D80 batch 8: color() is the line's and the fill's,
                    # noted twice, as twoway prints it (note_class_truth
                    # .json graph legend(region(color(bogus)))|one: 2).
                    c = _colour(inner, "legend(%s)" % where,
                                2 if full == "color" else 1)
                    if c is None:
                        continue
                    if full in ("lcolor", "color"):
                        legend.border_line_color = None if c == "none" else c
                    if full in ("fcolor", "color"):
                        legend.background_fill_color = (None if c == "none"
                                                        else c)
                elif full == "lwidth":
                    try:
                        legend.border_line_width = T.line_px(T.resolve_size(
                            inner, "line", 0.0))
                    except (ValueError, TypeError):
                        _note(where, inner, "line width")
                elif full == "lpattern":
                    try:
                        legend.border_line_dash = T.translate_lpattern(inner)
                    except (ValueError, TypeError):
                        _note(where, inner, "line pattern")
                elif full == "margin":
                    # Each side kept, over the box's current margin (WP-43
                    # LT-10: region(margin(l=20)), region(margin(1 20 1
                    # 1)); legend_box_truth.json rm_l20, rm_1_20): Bokeh's
                    # 4-tuple padding, (left, right, top, bottom) in 3.8
                    # and 3.9; one number when the four are equal.
                    p0 = legend.padding if isinstance(legend.padding,
                                                      int) else 0
                    u = T.PT_PER_RS * T.PX_PER_PT
                    sides, _nt = _dash_margin_px(inner, [p0 / u] * 4,
                                                 scheme)
                    if sides is None or len(inner) > 64:
                        _note(where, inner, "margin")
                    else:
                        l_, r_, b_, t_ = (int(round(v)) for v in sides)
                        legend.padding = (l_ if l_ == r_ == b_ == t_
                                          else (l_, r_, t_, b_))
                elif full in ("style", "lstyle"):
                    # WP-43 LT-6: region(style(none)) draws no box,
                    # region(lstyle(p1)) lines it in linestyle p1
                    # (legend_box_truth.json reg_style_none,
                    # reg_lstyle_p1).
                    sch = scheme if scheme is not None else \
                        SchemeParser.resolve_or_fallback("s2color",
                                                         "legend()")
                    nm = inner.strip()
                    b = ({"fill": None, "line": None, "line_width": 0.0}
                         if nm == "none" else sch.style_bundle(
                             "area" if full == "style" else "line", nm))
                    if b is None:
                        _dash_style_note("legend(%s)" % where, nm,
                                         "areastyle" if full == "style"
                                         else "linestyle")
                        continue
                    legend.border_line_color = b.get("line")
                    if b.get("line_width"):
                        legend.border_line_width = b["line_width"]
                    if full == "style":
                        legend.background_fill_color = b.get("fill")
                elif full == "lalign":
                    # twoway draws the line inside the box, or outside it
                    # with outside: the box one line width larger a side
                    # (reg_thick_out, reg_thick_in).
                    al = inner.strip().lower()
                    if al not in ("inside", "outside", "center"):
                        _note(where, inner, "linealignment")
                    else:
                        lalign = al
                else:
                    _dash_report_suboptions("legend(region)", [tok])
        elif name == "bmargin":
            if not _dash_legend_bmargin(fig, legend, arg, scheme):
                _note(typed, arg, "margin")
        elif name == "color":
            c = _colour(arg, "legend(%s)" % typed)
            if c and c != "none":
                legend.label_text_color = c
        elif name == "textwidth":
            try:
                legend.label_width = max(0, min(2000, int(round(
                    T.resolve_size(arg, "gap", 0.0) * T.PX_PER_PT))))
            except (ValueError, TypeError):
                _note(typed, arg, "size")
        elif name == "title":
            text, _sub = _parse_textbox_opt(str(arg or ""))
            lines = _textbox_lines(text)
            legend.title = "\n".join(lines)[:2000]
            legend.title_location = "above"
            legend.title_text_font_style = "normal"
            # twoway's leg_title text box (WP-43 LT-1), then the title's
            # own tstyle(), color() and size(); a name it does not know is
            # noted and the default kept (WP-31 D16,
            # tabs_legend_edges_truth.json nested.title_*).
            _sz, _cl = _style(_sub, "title")
            legend.title_text_font_size = _sz
            legend.title_text_color = _cl
            head = (lines, _sub, _sz, _cl)
    # The legend's own subtitle(): twoway draws it centred above the keys,
    # under the title (WP-31 D4b, legend_remainder_truth.json lsubtitle,
    # lall), in the scheme's leg_subtitle text box (WP-43 LT-1).
    # Drawn as one text, "T" newline "S", in the subtitle's text box;
    # the legend's stylesheet draws the title's line in its own size and
    # colour (WP-43 LT-15, D69).
    for name, arg, typed in calls:
        if name != "subtitle":
            continue
        text, _sub = _parse_textbox_opt(str(arg or ""))
        lines = _textbox_lines(text)
        if not any(lines):
            continue
        _hd = str(legend.title or "")
        legend.title = ((_hd + "\n") if _hd else "") + "\n".join(lines)
        legend.title = legend.title[:2000]
        legend.title_location = "above"
        legend.title_text_font_style = "normal"
        _sz, _cl = _style(_sub, "subtitle")
        legend.title_text_font_size = _sz
        legend.title_text_color = _cl
        tail = (lines, _sub, _sz, _cl)
    if head is not None or tail is not None:
        _dash_legend_title_block(legend, head, tail, _colour, scheme,
                                 seen=seen, key=key, ref=(
                                     T.size_ref_of(fig) if fig is not None
                                     else None))
    if lalign in ("outside", "center") and legend.border_line_color \
            is not None and isinstance(legend.padding, int):
        legend.padding = legend.padding + int(round(
            float(legend.border_line_width or 0)
            / (1 if lalign == "outside" else 2)))
    # nobox and box are the key texts' textbox options (WP-43 LT-2):
    # twoway's legend(nobox) draws the default region box
    # (legend_box_truth.json nobox == ctl); only the scheme and region()
    # draw that box.  The key texts' own text box (WP-43 LT-3):
    _dash_legend_key_text(legend, calls, words, scheme, _colour,
                          ref=T.size_ref_of(fig) if fig is not None
                          else None)


#: legend(style()) -> the grid twoway's legendstyle file sets
#: (base/style/legendstyle-*.style): column is one column, default the
#: scheme's (WP-43 LT-6); zyx2 reads the scheme's zyx2 keys in place of
#: the legend_* keys, ``keys`` (S3 batch 7, D80: legendstyle-zyx2.style;
#: _dash_legendstyle_chrome).
_DASH_LEGENDSTYLES = {
    "default": {}, "column": {"cols": 1},
    "zyx2": {"keys": {"legend_rows": "zyx2rows", "legend_cols": "zyx2cols",
                      "legend_row_gap": "zyx2rowgap",
                      "legend_col_gap": "zyx2colgap",
                      "legend_key_gap": "zyx2legend_key_gap",
                      "legend_key_xsize": "zyx2legend_key_xsize",
                      "legend_key_ysize": "zyx2legend_key_ysize"}}}

#: The zyx2 keys at s2color's values (scheme-s2color.scheme: zyx2rows 0,
#: zyx2cols 1, zyx2rowgap zero, zyx2colgap large, zyx2legend_key_gap tiny,
#: zyx2legend_key_xsize vhuge, zyx2legend_key_ysize medium; relative
#: units), for a chrome dict or scheme without them.
_DASH_ZYX2_DEFAULTS = {"zyx2rows": 0, "zyx2cols": 1, "zyx2rowgap": 0.0,
                       "zyx2colgap": 4.8611, "zyx2legend_key_gap": 1.3888,
                       "zyx2legend_key_xsize": 9.7222,
                       "zyx2legend_key_ysize": 3.8194}


def _dash_legendstyle_chrome(chrome, calls):
    """The legend's *chrome* (``_dash_scheme_chrome``) as legend()'s last
    style() (*calls*, ``_dash_legend_parts``) reads it (S3 batch 7, D80):
    a legendstyle whose ``_DASH_LEGENDSTYLES`` row names ``keys`` reads
    each of the grid, gap and key-size keys from the scheme key it names
    -- style(zyx2) the scheme's zyx2 keys, s2color's where the dict has
    none (``_DASH_ZYX2_DEFAULTS``) -- so every step of
    :func:`_dash_apply_legend` draws them; rows(), cols() and the size
    options still win there.  Any other style(), or none, returns
    *chrome* itself (legend_box_truth.json style_zyx2, style_zyx2_st,
    style_zyx2_c2, style_zyx2_kg; legend_keyrow_truth.json l_zyx2)."""
    st = None
    for name, arg, _typed in calls or ():
        if name == "style":
            st = str(arg or "").strip()
    keys = (_DASH_LEGENDSTYLES.get(st) or {}).get("keys") if st else None
    if not keys:
        return chrome
    out = dict(chrome or {})
    for dest, src in keys.items():
        out[dest] = out.get(src, _DASH_ZYX2_DEFAULTS.get(src))
    return out


def _dash_legend_layout(fig, legend, calls, words, *, seen=None, key=""):
    """legend()'s layout sub-options on the series *legend* (WP-43 LT-6,
    ruling D69), after its grid (step 6) and box: style() (a legendstyle
    file's grid, zyx2's keys read already by _dash_legendstyle_chrome; an
    unknown name noted in twoway's words), showindex
    ("n:" before each key text), and width(), height(), xoffset() and
    yoffset() through the Legend's own stylesheet tagged
    ``dash_legend_layout`` on its root (``:host``): a least size of the
    size plus the box's padding, the keys centred in it, and a move
    (yoffset() upward), in px at dash's 4-inch reference times the width
    scale's factor (``--dash-k``, 1 without the scale).  Only numbers
    reach the CSS.  Returns the CSS ('' for none)."""
    from bokeh.models import InlineStyleSheet
    T = OptionTranslator
    given = {n for n, _a, _t in calls}
    st = None
    for name, arg, typed in calls:
        if name == "style":
            st = (str(arg or "").strip(), typed)
    if st is not None:
        if st[0] in _DASH_LEGENDSTYLES:
            # zyx2's keys were read by _dash_apply_legend's steps
            # (_dash_legendstyle_chrome).
            g = _DASH_LEGENDSTYLES[st[0]]
            n = len(legend.items)
            if g.get("cols") and not ({"cols", "rows"} & given) and n:
                legend.ncols = g["cols"]
                legend.nrows = 1 + (n - 1) // g["cols"]
        else:
            _dash_warn_once(
                ("legendstyle", st[0]),
                "dash: named style %s not found in class legendstyle, "
                "default attributes used" % _dash_display(st[0]))
    if "showindex" in words:
        i = 0
        for it in legend.items:
            if not list(it.renderers or ()):
                continue
            i += 1
            lab = it.label
            text = lab.get("value") if isinstance(lab, dict) else getattr(
                lab, "value", lab)
            if isinstance(text, str):
                it.label = {"value": "%d:%s" % (i, text)}
    pad = legend.padding
    if isinstance(pad, (tuple, list)) and len(pad) == 4:
        pw, ph = pad[0] + pad[1], pad[2] + pad[3]
    elif isinstance(pad, int):
        pw = ph = 2 * pad
    else:
        pw = ph = 0
    rules = []

    def px(arg, typed):
        try:
            v = T.resolve_size(str(arg), "gap", 0.0) * T.PX_PER_PT
        except (ValueError, TypeError):
            _dash_style_note("legend(%s)" % typed, arg, "size")
            return None
        return max(-5000.0, min(5000.0, v))

    def k(v):
        return "calc(%.4gpx * var(--dash-k, 1))" % v
    size = {}
    for name, arg, typed in calls:
        if name in ("width", "height", "xoffset", "yoffset"):
            v = px(arg, typed)
            if v is not None:
                size[name] = v
    if "width" in size or "height" in size:
        rules.append("box-sizing:border-box")
    if "width" in size:
        rules += ["min-width:" + k(max(0.0, size["width"]) + pw),
                  "justify-content:center"]
    if "height" in size:
        rules += ["min-height:" + k(max(0.0, size["height"]) + ph),
                  "align-content:center"]
    # bmargin()'s move (S3 batch 3, _dash_legend_bmargin) adds to the
    # offsets.
    mv = getattr(legend, "_dash_bm_move", None) or (0.0, 0.0)
    if "xoffset" in size or "yoffset" in size or any(mv):
        rules.append("translate:%s %s" % (
            k(size.get("xoffset", 0.0) + mv[0]),
            k(-size.get("yoffset", 0.0) + mv[1])))
    css = ":host{%s;}" % ";".join(rules) if rules else ""
    legend.stylesheets = [ss for ss in legend.stylesheets
                          if "dash_legend_layout" not in (
                              getattr(ss, "tags", None) or [])] + (
        [InlineStyleSheet(css=css, tags=["dash_legend_layout"])]
        if css else [])
    return css


def _dash_legend_bm_scale(legend, factor):
    """scale()'s *factor* on bmargin()'s move of the series *legend*
    (``legend._dash_bm_move``, S3 batch 3): the move times *factor*, and
    the layout sheet's translate (:func:`_dash_legend_layout`) moved by
    the difference.  Only numbers reach the CSS; nothing without a
    move."""
    mv = getattr(legend, "_dash_bm_move", None)
    if not mv or not any(mv) or factor is None or factor == 1.0:
        return
    try:
        f = float(factor)
    except (TypeError, ValueError):
        return
    if not math.isfinite(f):
        return
    legend._dash_bm_move = (mv[0] * f, mv[1] * f)
    pat = re.compile(r"translate:calc\((-?[0-9.eE+-]+)px \* var\(--dash-k, "
                     r"1\)\) calc\((-?[0-9.eE+-]+)px \* var\(--dash-k, 1\)\)")
    for ss in legend.stylesheets:
        if "dash_legend_layout" not in (getattr(ss, "tags", None) or []):
            continue
        hit = pat.search(str(getattr(ss, "css", "") or ""))
        if hit is None:
            continue
        x = float(hit.group(1)) + mv[0] * (f - 1.0)
        y = float(hit.group(2)) + mv[1] * (f - 1.0)
        ss.css = ss.css[:hit.start()] + (
            "translate:calc(%.4gpx * var(--dash-k, 1)) "
            "calc(%.4gpx * var(--dash-k, 1))" % (x, y)) + ss.css[hit.end():]


def _dash_legend_colgap(legend, px):
    """Give the series *legend* the column gap *px* (4-inch px, a number)
    as its grid's ``column-gap``, through its own stylesheet tagged
    ``dash_legend_colgap``; None removes it (WP-45 ST-17 follow-up: a
    grid of rows and columns, whose Bokeh ``spacing`` is the row gap).
    Returns the CSS ('' for none)."""
    from bokeh.models import InlineStyleSheet
    css = ""
    try:
        v = float(px) if px is not None else None
    except (TypeError, ValueError):
        v = None
    if v is not None and math.isfinite(v):
        v = max(0.0, min(5000.0, v))
        css = (":host .bk-grid{column-gap:calc(%.4gpx * var(--dash-k, 1));}"
               % v)
    legend.stylesheets = [ss for ss in legend.stylesheets
                          if "dash_legend_colgap" not in (
                              getattr(ss, "tags", None) or [])] + (
        [InlineStyleSheet(css=css, tags=["dash_legend_colgap"])]
        if css else [])
    return css


def _dash_legend_key_order(legend, words):
    """textfirst and stacked on the series *legend* (WP-43 LT-21, ruling
    D69), through the Legend's own stylesheet tagged
    ``dash_legend_keyorder`` (Bokeh 3.8 and 3.9 draw each key as a
    ``.bk-item`` flex row of its glyph canvas and its ``.bk-label``, the
    keygap its ``gap``): textfirst puts each text before its key, the
    texts right-aligned against the keys of their column; stacked puts
    the text under its key, both at the left of the column, and with
    textfirst too above it; a no-form undoes its word
    (legend_keys_truth.json textfirst, textfirst_cols1, stacked,
    textfirst_stacked).  Only fixed words reach the CSS.  Returns the CSS
    ('' for none)."""
    from bokeh.models import InlineStyleSheet
    first = "textfirst" in words and "notextfirst" not in words
    stacked = "stacked" in words and "nostacked" not in words
    if stacked:
        css = (".bk-grid .bk-item{flex-direction:%s;align-items:flex-start;}"
               % ("column-reverse" if first else "column"))
    elif first:
        css = ".bk-grid .bk-item{flex-direction:row-reverse;}"
    else:
        css = ""
    legend.stylesheets = [ss for ss in legend.stylesheets
                          if "dash_legend_keyorder" not in (
                              getattr(ss, "tags", None) or [])] + (
        [InlineStyleSheet(css=css, tags=["dash_legend_keyorder"])]
        if css else [])
    return css


def _dash_legend_grid_columns(legend, n):
    """The grid column (0-based) of each of *legend*'s first *n* items as
    BokehJS's LegendView lays them out (``_render_items``: row by row, or
    column by column when vertical, in ``ncols`` by ``nrows``, "auto"
    read as BokehJS reads it), or each in a track of its own under a
    one-row holes sheet (``_dash_hole_tracks``, WP-43 LT-17)."""
    ht = getattr(legend, "_dash_hole_tracks", None)
    if ht and len(ht[0]) == n:
        return ([max(0, int(t) - 1) for t in ht[0]] if ht[2] == "column"
                else [0] * n)
    nc, nr = legend.ncols, legend.nrows
    vertical = legend.orientation == "vertical"
    nc = nc if isinstance(nc, int) and nc > 0 else None
    nr = nr if isinstance(nr, int) and nr > 0 else None
    if nc is None and nr is None:
        nc, nr = (1, max(1, n)) if vertical else (max(1, n), 1)
    elif nc is None:
        nc = max(1, -(-n // nr))
    elif nr is None:
        nr = max(1, -(-n // nc))
    cols, row, col = [], 0, 0
    for _i in range(n):
        cols.append(col)
        if vertical:
            row += 1
            if row >= nr:
                row, col = 0, col + 1
        else:
            col += 1
            if col >= nc:
                col, row = 0, row + 1
    return cols


#: The glyphs whose key the canvas draws as a rectangle a tenth of the
#: key box in from each side.
_DASH_KEY_AREA_GLYPHS = frozenset((
    "Quad", "VBar", "HBar", "Block", "Rect", "Patch", "Patches",
    "MultiPolygons"))


def _dash_key_is_area(item):
    """True when a legend item's key is drawn from a bar or an area
    glyph (its first renderer's), which the canvas insets."""
    rends = list(getattr(item, "renderers", None) or ())
    glyph = getattr(rends[0], "glyph", None) if rends else None
    return type(glyph).__name__ in _DASH_KEY_AREA_GLYPHS


def _dash_legend_key_boxes(legend, words, infos=None, symx=None,
                           place=None, symy=None):
    """Each key in twoway's key column (WP-43 LT-21, ruling D69): twoway's
    key column is as wide as the widest key in it -- a marker key its
    marker's size (the outline's centre line; the outline overhangs), any
    other key symxsize() -- the key centred in it and the text one key gap
    after the column (legend_keys_truth.json cell_ctl, cols1).  BokehJS
    gives every key one canvas, glyph_width wide; the Legend's own
    stylesheet tagged ``dash_legend_keybox`` moves each canvas so its key
    sits at its column's centre (``translate``, in % of the canvas) and
    pulls the text back over the canvas's spare width (a negative margin
    on the canvas's side of the ``.bk-label``, in em of the key text), so
    scale() and the width scale, which multiply both, carry it.  A
    PIC-11 end marker is centred on the key's end (legend_keys_truth.json
    sh_rcapsym): its canvas is the key box plus the marker, the painter
    told the box's share (``kw``), and a canvas BokehJS draws across
    (a line, an area) is clipped to its box.  *infos* are the items' keys
    (``_dash_key_info``, by item), else the legend's own; *symx* the
    key box's width in px (symxsize()), else glyph_width.
    symplacement() (*place*, a full compass name, ``_dash_compass_dir``)
    places each key in its row and its column (legend_keys_truth.json
    symp_*, cols1_symp_*): a north value puts the key's top at the top of
    a box max(symysize() (*symy*, px), the key text's size) high centred
    on the text, a south value its bottom at the box's bottom -- a marker
    key is its size high, any other key twoway's 44.06 units
    (``_DASH_KEY_SYMBOL_HALF_RS``) -- moved in % of the canvas's height;
    west and east put a key narrower than its column at the column's left
    or right.  Only numbers reach the CSS.  Records the inputs for by()'s cell
    (``_dash_key_boxes``); returns the CSS ('' for none)."""
    from bokeh.models import InlineStyleSheet
    T = OptionTranslator
    items = list(getattr(legend, "items", None) or ())
    if infos is None:
        rec = getattr(legend, "_dash_key_info", None) or {}
        infos = [rec.get(id(it)) for it in items]
    infos = list(infos)[:len(items)] + [None] * (len(items) - len(infos))
    first = "textfirst" in words and "notextfirst" not in words
    stacked = "stacked" in words and "nostacked" not in words
    fs = (T.css_to_pt(legend.label_text_font_size) or 0.0) * T.PX_PER_PT
    gw = legend.glyph_width
    rules = []
    if symx is None and isinstance(gw, int):
        symx = float(gw)
    rec_symx = symx
    # Each item's key column width in px (None: the whole canvas), for
    # the legend's fit inside the graph (_dash_legend_fit).
    legend._dash_key_cols = [None] * len(items)
    scaled = set()
    if any(infos) and fs > 0 and isinstance(gw, int) and gw > 0 and symx:
        symx = float(symx)
        if all(f is None or f[0] == "marker" for f in infos):
            symx = 0.0
        boxes, need = [], [float(gw)]
        for f in infos:
            if f is None:
                boxes.append(None)
            elif f[0] == "marker":
                boxes.append(f[1])
                need.append(f[1] + f[2])
            else:
                boxes.append(symx)
                # An end marker centred on its end overhangs the box
                # (legend_keys_truth.json sh_rcapsym).
                if f[0] == "shape" and f[1] > 0:
                    need.append(symx + 2 * f[1])
        G = float(max(gw, int(round(max(need)))))
        cols = _dash_legend_grid_columns(legend, len(items))
        width = {}
        for c, b in zip(cols, boxes):
            if b is not None:
                width[c] = max(width.get(c, 0.0), b)
        pl = str(place or "")
        hx = (-1 if pl in ("west", "nwest", "swest")
              else 1 if pl in ("east", "neast", "seast") else 0)
        vy = (-1 if pl in ("north", "nwest", "neast")
              else 1 if pl in ("south", "swest", "seast") else 0)
        gh = legend.glyph_height
        gh = float(gh) if isinstance(gh, int) and gh > 0 else 0.0
        row = max(float(symy or 0.0), fs)
        half_sym = (_DASH_KEY_SYMBOL_HALF_RS * T.PT_PER_RS * T.PX_PER_PT)
        for i, (f, b, c) in enumerate(zip(infos, boxes, cols)):
            if f is None:
                continue
            wc = width.get(c, b)
            d = G - wc
            if d > 0.5 and not stacked:
                legend._dash_key_cols[i] = wc
            tx = (d / 2 if first and not stacked else -d / 2)
            tx += hx * (wc - b) / 2
            ty = 0.0
            if vy and gh > 0:
                half = b / 2 if f[0] == "marker" else half_sym
                ty = vy * max(0.0, row / 2 - half)
            glyph = []
            # Percentages of the canvas's own width and height.
            if abs(tx) > 0.05 or abs(ty) > 0.05:
                glyph.append("translate:%.4g%% %.4g%%" % (
                    max(-500.0, min(500.0, 100.0 * tx / G)),
                    max(-500.0, min(500.0, 100.0 * ty / gh)) if gh else 0))
            # S3 batch 11 (D80): a line or area key's row is symysize()'s
            # height, or its text's when that is larger, whatever the
            # markers beside it (legend_keyrow_truth.json m_cols1_msz5,
            # a_cols1_msz5, m_cols2_msz5_b, m_rows1_msz5): a canvas a
            # larger marker made taller adds nothing to its row (trimmed
            # as a marker's is, below) and is clipped to the row, so an
            # area is drawn no taller than symysize(), as twoway's.
            tall = (f[0] == "other" and not stacked and gh - row > 0.25)
            # (A bar's or an area's key is drawn a quarter larger,
            # below: what is cut is cut in the canvas's own measure.)
            ak = 1.25 if _dash_key_is_area(items[i]) else 1.0
            cx = (min(50.0, 100.0 * (G - b / ak) / 2 / G)
                  if f[0] == "other" and G - b > 0.5 else 0.0)
            if tall:
                glyph.append("clip-path:inset(%.4g%% %.4g%%)" % (
                    min(50.0, 100.0 * (gh - row / ak) / 2 / gh), cx))
            elif cx:
                glyph.append("clip-path:inset(0 %.4g%%)" % cx)
            # S3 batch 7 (D80): a marker's row is its text's height, or
            # its marker's size when that is larger, never its canvas's
            # (symysize(), a line key's, a larger marker's;
            # legend_keyrow_truth.json m_cols1_symy6, s_cols1_msz5): a
            # canvas taller than that adds nothing to its row (a negative
            # margin larger than any canvas; still centred on the text),
            # and a marker larger than the text gives its text a least
            # height of its size, in em of the key text, so scale() and
            # the width scale carry it.
            lab = []
            if (f[0] == "marker" and not stacked
                    and gh - max(fs, f[1]) > 0.25):
                glyph.append("margin-block:-5000px")
                if f[1] - fs > 0.25:
                    lab.append("min-height:%.4gem" % min(500.0, f[1] / fs))
            elif tall:
                glyph.append("margin-block:-5000px")
                if row - fs > 0.25:
                    lab.append("min-height:%.4gem" % min(500.0, row / fs))
            if ak > 1.0:
                glyph.append("scale:1.25")
                scaled.add(i)
            sel = ".bk-grid .bk-item:nth-child(%d) " % (i + 1)
            if glyph:
                rules.append(sel + ".bk-glyph{%s;}" % ";".join(glyph))
            if d > 0.5 and not stacked:
                lab.append("margin-%s:%.4gem" % (
                    "right" if first else "left", -min(500.0, d / fs)))
            if lab:
                rules.append(sel + ".bk-label{%s;}" % ";".join(lab))
        if G != gw:
            legend.glyph_width = int(G)
        for f in infos:
            if f is not None and f[0] == "shape":
                for cb in f[2]:
                    cb.args = dict(cb.args or {}, kw=float(
                        min(1.0, symx / G if G > 0 else 1.0)))
    # A bar's or an area's key fills its key box, as twoway's (pairs
    # lb-area-s2, lb-bar-mono: 50 by 14 px where the canvas's own was 42
    # by 12): the canvas draws such a key a tenth of the box in from
    # each side, so it is drawn a quarter larger about its centre.
    for i, it in enumerate(items):
        if i not in scaled and _dash_key_is_area(it):
            rules.append(".bk-grid .bk-item:nth-child(%d) .bk-glyph"
                         "{scale:1.25;}" % (i + 1))
    css = "".join(rules)
    legend.stylesheets = [ss for ss in legend.stylesheets
                          if "dash_legend_keybox" not in (
                              getattr(ss, "tags", None) or [])] + (
        [InlineStyleSheet(css=css, tags=["dash_legend_keybox"])]
        if css else [])
    legend._dash_key_boxes = (infos, sorted(set(words) & {
        "textfirst", "notextfirst", "stacked", "nostacked"}), rec_symx,
                              place, symy)
    return css

#: How far inside the graph region's margin twoway keeps the box of a
#: legend above or below the plot, in relative units times scale()
#: (legend_keys_truth.json econ_long: the box 4.7 units from each edge
#: under economist's 3.5-unit margin; econ_long_m0 1.2 under
#: graphregion(margin(zero)), econ_long_ml 9.2 under margin(large)'s 8;
#: econ_long_scale and s2_long_scale 5.3 under scale(1.5)).
_DASH_LEGEND_FIT_RS = 1.2


def _dash_legend_tracks(lg, fs, scale=1.0):
    """twoway's estimate of legend *lg*'s columns (WP-43 LT-21):
    ``(tracks, spacing, padding, border)`` in px, each track its column's
    key and key gap plus its widest text by ``_dash_tw_text_em`` at the
    key text's size *fs* px (a stacked column the wider of the two).  A
    key column's width (``_dash_key_cols``) is recorded before scale()
    and drawn times it (*scale*), as its CSS is in % and em (S3 batch 5).
    """
    items = list(lg.items or ())
    gw = lg.glyph_width
    keyc = list(getattr(lg, "_dash_key_cols", None) or ())
    keyc += [None] * (len(items) - len(keyc))
    rec = getattr(lg, "_dash_key_boxes", None)
    words = set(rec[1]) if rec else set()
    stacked = "stacked" in words and "nostacked" not in words
    gap = float(lg.label_standoff or 0.0)
    sp = float(lg.spacing or 0.0)
    cols = _dash_legend_grid_columns(lg, len(items))
    track = {}
    for it, c, k in zip(items, cols, keyc):
        lab = it.label
        text = lab.get("value") if isinstance(lab, dict) else \
            getattr(lab, "value", lab)
        tw = _dash_tw_text_em(text if isinstance(text, str) else "") * fs
        k = float(k) * float(scale or 1.0) if k is not None else float(gw)
        w = max(k, tw) if stacked else k + gap + tw
        track[c] = max(track.get(c, 0.0), w)
    nc = max(track) + 1 if track else 0
    tr = [track.get(c, 0.0) for c in range(nc)]
    pad = lg.padding if lg.border_line_color is not None else 0
    pw = (float(pad[0] + pad[1]) if isinstance(pad, (tuple, list))
          and len(pad) == 4 else 2.0 * float(pad or 0))
    bw = (2.0 * float(lg.border_line_width or 0.0)
          if lg.border_line_color is not None else 0.0)
    return tr, sp, pw, bw


def _dash_legend_fit(fig, graph_opts=None):
    """A legend above or below the plot kept inside the graph as twoway
    keeps it (WP-43, ruling D69): twoway lays a legend's columns out by
    its own estimate of each key text's width (``_dash_tw_text_em``), and
    when the legend would be wider than the graph less the graph region's
    margin and ``_DASH_LEGEND_FIT_RS`` on each side, it draws the box that
    wide and moves the columns together in proportion, each text drawn
    whole from its column's start, past the column (legend_keys_truth.json
    econ_long: the box 0.906 of the graph's width, the column starts
    0.813 of their spacing; econ_a10 fits, econ_a12 does not).  BokehJS
    lays the columns out at the texts' drawn widths, so the Legend's own
    stylesheet tagged ``dash_legend_fit`` sets the box's width (px times
    the width scale's factor ``--dash-k``) and each column's share of it
    (``fr``, from the estimate), only when twoway's estimate is over the
    width; only numbers reach the CSS.  A legend inside the plot, beside
    it, with holes, a width() or under by() is left as it is.  Run after
    the figure's box is known (``_dash_apply_figure_size``).  Returns the
    CSS ('' for none).

    S3 batch 5: a legend that is not spanned is in the plot's column,
    which needs the legend's estimate plus ``_DASH_LEGEND_FIT_RS`` a
    side; when that and the side columns are more than the graph less its
    region's margin, twoway draws every column the share
    ``_dash_column_share`` of its natural width and the legend the plot
    column less its margins (legend_box_truth.json sb_*,
    legend_column_truth.json).  The sides' panels are estimated
    (``_dash_side_room``) and narrowed (``_dash_side_shrink``); a side
    that holds anything but axes and titles leaves the graph's limit."""
    from bokeh.models import InlineStyleSheet, Legend
    T = OptionTranslator
    nom = getattr(fig, "_dash_nominal_px", None)
    legs = [lg for side in ("above", "below")
            for lg in list(getattr(fig, side, None) or ())
            if isinstance(lg, Legend)
            and str(lg.name or "") != "dash_colorvar_legend"]
    out = ""
    # S3 batch 5: the plot column's share, from the widest legend in it.
    share_of = _dash_column_fit(fig, legs, graph_opts) if nom else None
    for lg in legs:
        css = ""
        items = list(lg.items or ())
        fs = (T.css_to_pt(lg.label_text_font_size) or 0.0) * T.PX_PER_PT
        gw = lg.glyph_width
        sized = any("min-width" in str(getattr(ss, "css", "")) for ss in
                    lg.stylesheets if "dash_legend_layout" in (
                        getattr(ss, "tags", None) or []))
        if (nom and items and fs > 0 and isinstance(gw, int) and gw > 0
                and not getattr(lg, "_dash_hole_tracks", None)
                and not sized):
            unit = T.size_ref_of(fig) / 4.0
            scale = _dash_scale_factor(graph_opts or {}) or 1.0
            W, H = float(nom[0]), float(nom[1])
            # The graph region's margin, graphregion(margin()) included,
            # in relative units of min(W, H).
            sides = _dash_span_sides(fig)
            avail = (W - (float(sides[0]) + float(sides[1])
                          + 2.0 * _DASH_LEGEND_FIT_RS * scale)
                     * min(W, H) / 100.0) / unit
            if share_of is not None and not getattr(lg, "_dash_spans",
                                                    False):
                # The plot column less the legend's margins.
                f, need, bm = share_of
                avail = f * need - 2.0 * bm if f < 1.0 else float("inf")
            tr, sp, pw, bw = _dash_legend_tracks(lg, fs, scale)
            nc = len(tr)
            inner = sum(tr) + (nc - 1) * sp
            if (nc and avail > 0 and math.isfinite(avail)
                    and pw + bw + inner > avail + 0.5):
                css = _dash_legend_fit_css(tr, sp, pw, bw, avail, fs)
        lg.stylesheets = [ss for ss in lg.stylesheets
                          if "dash_legend_fit" not in (
                              getattr(ss, "tags", None) or [])] + (
            [InlineStyleSheet(css=css, tags=["dash_legend_fit"])]
            if css else [])
        out += css
    return out


def _dash_legend_fit_css(tr, sp, pw, bw, avail, fs):
    """The CSS that draws a legend's box *avail* px wide (times the width
    scale's factor ``--dash-k``) with its columns *tr* (px, *sp* between
    them, inside padding *pw* and border *bw*) moved together in
    proportion, each text whole from its column's start
    (:func:`_dash_legend_fit`, :func:`_dash_side_legend_fit`); *fs* is
    the key text's size in px.  Only numbers reach the CSS."""
    inner = sum(tr) + (len(tr) - 1) * sp
    s = max(0.0, avail - pw - bw) / inner if inner > 0 else 0.0
    share = [max(0.0, s * t + (s - 1.0) * sp) for t in tr[:-1]]
    share.append(s * tr[-1])
    return (":host{box-sizing:border-box;"
            "width:calc(%.4gpx * var(--dash-k, 1));}"
            ":host .bk-grid{width:auto;grid-template-columns:%s;}"
            % (min(avail, 1e5), " ".join(
                "minmax(0,%.4gfr)" % max(1e-4, v / fs) for v in share)))


def _dash_side_legend_fit(fig, graph_opts=None):
    """A legend beside the plot under a title wider than the plot, as
    twoway draws it (BUGS.md "A title wider than the plot does not narrow
    a legend beside it", 11dec2026; sts graph, by() ci): a title,
    subtitle, note or caption that is not spanned needs the plot's column
    its estimated width (``_dash_tw_text_em``) plus
    ``_DASH_LEGEND_FIT_RS`` times scale() a side, and when that, the side
    panels (``_dash_panel_room``) and the legend's estimate
    (``_dash_legend_tracks``, its margins with it) are more than the
    graph less its region's margin, twoway draws every column the share
    ``_dash_column_share`` of its natural width: the legend's box that
    share of its width with its columns moved together, each text whole
    from its column's start, its keys that share of their length, and the
    left side narrowed by its part (``_dash_side_shrink``).  Measured on
    twoway's pictures (test_legend_column.py
    TestASideLegendUnderAWideTitle).  The Legend's own stylesheet tagged
    ``dash_legend_sidefit`` holds the box; the keys' first length is kept
    (``_dash_gw0``), so a second call starts from it.  One legend beside
    the plot only; a legend with holes, a width() or key columns of its
    own, a by() graph and a side that holds anything but axes, titles and
    the legend are left as they are.  Run after the figure's box is
    known.  Returns the CSS ('' for none)."""
    from bokeh.models import InlineStyleSheet, Legend, Title
    T = OptionTranslator
    legs = [(side, lg) for side in ("left", "right")
            for lg in list(getattr(fig, side, None) or ())
            if isinstance(lg, Legend)
            and str(lg.name or "") != "dash_colorvar_legend"]
    for _side, lg in legs:
        lg.stylesheets = [ss for ss in lg.stylesheets
                          if "dash_legend_sidefit" not in (
                              getattr(ss, "tags", None) or [])]
        gw0 = getattr(lg, "_dash_gw0", None)
        if gw0 is not None:
            lg.glyph_width = gw0
    nom = getattr(fig, "_dash_nominal_px", None)
    if (not nom or len(legs) != 1 or getattr(fig, "_dash_by_graph", False)
            or str(getattr(fig, "name", "") or "").startswith("dash_by")):
        return ""
    lg = legs[0][1]
    fs = (T.css_to_pt(lg.label_text_font_size) or 0.0) * T.PX_PER_PT
    gw = lg.glyph_width
    if (not lg.visible or not lg.items or fs <= 0
            or not isinstance(gw, int) or gw <= 0
            or getattr(lg, "_dash_hole_tracks", None)
            or any(k is not None
                   for k in (getattr(lg, "_dash_key_cols", None) or ()))
            or any("min-width" in str(getattr(ss, "css", ""))
                   for ss in lg.stylesheets if "dash_legend_layout" in (
                       getattr(ss, "tags", None) or []))):
        return ""
    unit = T.size_ref_of(fig) / 4.0
    scale = _dash_scale_factor(graph_opts or {}) or 1.0
    W, H = float(nom[0]), float(nom[1])
    rs = min(W, H) / 100.0 / unit
    bm = _DASH_LEGEND_FIT_RS * scale * rs
    # The texts in the plot's column: those the span hook does not place.
    spanned = {id(it[0]) for c in fig.js_property_callbacks.get(
        "change:" + _DASH_SPAN_KEYS[0], [])
        if getattr(c, "code", None) == _DASH_SPAN_JS
        for it in c.args.get("items", [])}
    texts = [fig.title] + [m for side in ("above", "below")
                           for m in list(getattr(fig, side, None) or ())
                           if isinstance(m, Title)]
    need = 0.0
    for t in texts:
        text = str(getattr(t, "text", "") or "")
        if (t is None or not t.visible or not text.strip()
                or id(t) in spanned):
            continue
        ft = (T.css_to_pt(t.text_font_size) or 0.0) * T.PX_PER_PT
        # (As drawn: the text's tags take no room.)
        need = max(need, max(
            _dash_tw_text_em(_dash_graph_text_plain(ln))
            for ln in text.split("\n")) * ft + 2.0 * bm)
    if need <= 0:
        return ""
    room = {}
    for side in ("left", "right"):
        tot = 0.0
        for m in list(getattr(fig, side, None) or ()):
            px = 0.0 if m is lg else _dash_panel_room(m)
            if px is None:
                return ""
            tot += px
        room[side] = tot
    tr, sp, pw, bw = _dash_legend_tracks(lg, fs, scale)
    if not tr:
        return ""
    box = sum(tr) + (len(tr) - 1) * sp + pw + bw
    mg = lg.margin if isinstance(lg.margin, (int, float)) else 0
    sides = _dash_span_sides(fig)
    # A left border asked for (a risk table's row titles) is the left
    # column's width, inside the graph region's margin.
    room["left"] = max(room["left"], float(fig.min_border_left or 0)
                       - float(sides[0]) * rs)
    f = _dash_column_share(
        room["left"], room["right"] + box + 2.0 * float(mg), need,
        W / unit - (float(sides[0]) + float(sides[1])) * rs)
    if f >= 1.0:
        return ""
    css = _dash_legend_fit_css(tr, sp, pw, bw, f * box, fs)
    lg._dash_gw0 = gw
    lg.glyph_width = max(1, int(round(gw * f)))
    lg.stylesheets = list(lg.stylesheets) + [
        InlineStyleSheet(css=css, tags=["dash_legend_sidefit"])]
    _dash_side_shrink(fig, "left", room["left"] * (1.0 - f))
    return css


#: alignment() of the key texts -> how far twoway moves each text, in its
#: size, downward (legend_box_truth.json align_top, align_bottom: up
#: 15.09 of a 99.99 text; align_baseline down 14.97; middle is the
#: default).  With box the frame stays where it was (box_align_top).
_DASH_LEGEND_KEY_ALIGN = {"top": -0.151, "bottom": -0.151,
                          "baseline": 0.1497, "middle": 0.0}


def _dash_legend_key_text(legend, calls, words, scheme, colour, *,
                          ref=None):
    """legend()'s key-text textbox options on the series *legend* (WP-43
    LT-3, ruling D69): tstyle() natively (``label_text_font_size`` and
    ``label_text_color`` from the scheme's text box style, size() and
    color() winning), the rest through the Legend's own stylesheet tagged
    ``dash_legend_keytext`` (Bokeh 3.8 and 3.9 draw each key text as a
    ``.bk-label`` DOM element).  margin() pads each text (every
    marginstyle form, ``_dash_margin_sides``), alignment() moves it by
    twoway's measured share of its size, linegap() spreads its lines
    (between them only: a one-line text keeps its height);
    box frames it behind the text (``.bk-label::before``: the text's
    extent, one text size per line high, the line inside), in the
    scheme's text box fill and line or bcolor() (both), fcolor()/bfcolor()
    (fill), lcolor() and lwidth(); a dashed or dotted lpattern() draws no
    line, as twoway's.  Without box the colours draw nothing.
    justification() is taken: twoway's key text box is its text's width,
    so it moves nothing (just_right, just_center).  Every length is in em
    of the key text, so scale() and the width scale carry it; only
    numbers, fixed words and #rrggbb colours reach the CSS, never user
    text.  Returns the CSS ('' for none)."""
    from bokeh.models import InlineStyleSheet
    T = OptionTranslator
    o = {}
    for name, arg, typed in calls:
        if name in ("tstyle", "margin", "alignment", "linegap", "bcolor",
                    "fcolor", "bfcolor", "lcolor", "lwidth", "lpattern",
                    "justification"):
            o[name] = (str(arg or "").strip(), typed)
    sch = scheme if scheme is not None else \
        SchemeParser.resolve_or_fallback("s2color", "legend()")
    given = {n for n, _a, _t in calls}
    if "tstyle" in o:
        st = sch.textbox_style(o["tstyle"][0])
        if st is None:
            _dash_warn_once(
                ("textboxstyle", o["tstyle"][0]),
                "dash: named style %s not found in class textboxstyle, "
                "default attributes used" % _dash_display(o["tstyle"][0]))
        else:
            if "size" not in given:
                legend.label_text_font_size = st[0]
            if "color" not in given:
                legend.label_text_color = st[1]
    base_pt = T.css_to_pt(legend.label_text_font_size) or 0.0
    if base_pt <= 0:
        return ""

    def em(pt):
        return "%.4gem" % (max(-500.0, min(500.0, float(pt))) / base_pt)
    label, before = [], []
    if "margin" in o:
        sides, noted = _dash_margin_sides(o["margin"][0], [0.0] * 4, sch,
                                          ref or 4.0)
        if noted is not None:
            _dash_style_note("legend(%s)" % o["margin"][1], noted, "margin")
        if any(sides):
            # [left, right, bottom, top] -> CSS top right bottom left
            label.append("padding:%s %s %s %s" % tuple(
                em(max(0.0, sides[i]) * T.PT_PER_RS) for i in (3, 1, 2, 0)))
    if "linegap" in o:
        try:
            gap = max(0.0, min(500.0, T.resolve_size(
                o["linegap"][0], "gap", 0.0, ref)))
            label.append("line-height:%.4g" % (1.0 + gap / base_pt))
            # S3 batch 7 (D80): twoway adds the gap between a text's
            # lines only (legend_keyrow_truth.json lg5_cols1 pitch as
            # s_cols1's; lg5_two_cols1 the lines 5 units further apart):
            # the label takes back each line box's half-leading at its
            # first line's top and last line's bottom, so a one-line text
            # keeps its height and its place.
            if gap > 0:
                label.append("margin-block:%s" % em(-gap / 2))
        except (ValueError, TypeError):
            _dash_style_note("legend(%s)" % o["linegap"][1],
                             o["linegap"][0], "size")
    shift = 0.0
    if "alignment" in o:
        a = o["alignment"][0].lower()
        if a in _DASH_LEGEND_KEY_ALIGN:
            shift = _DASH_LEGEND_KEY_ALIGN[a]
        else:
            _dash_style_note("legend(%s)" % o["alignment"][1],
                             o["alignment"][0], "alignment")
    if shift:
        label.append("top:%.4gem" % shift)
    if "box" in words:
        def col(*names):
            for n in names:
                if n in o:
                    c = colour(o[n][0], "legend(%s)" % o[n][1])
                    if c == "none":
                        return "transparent"
                    if c and _DASH_HEX_RE.fullmatch(str(c)):
                        return str(c).lower()
            return None
        fill = col("fcolor", "bfcolor", "bcolor") or str(
            getattr(sch, "textbox_fill_color", "#d9e6eb")).lower()
        line = col("lcolor", "bcolor") or str(
            getattr(sch, "textbox_line_color", "#000000")).lower()
        if fill != "transparent" and not _DASH_HEX_RE.fullmatch(fill):
            fill = "transparent"
        if line != "transparent" and not _DASH_HEX_RE.fullmatch(line):
            line = "transparent"
        lw = float(getattr(sch, "textbox_line_width", 0.768))
        if "lwidth" in o:
            try:
                lw = T.translate_lwidth(o["lwidth"][0], None, ref or 4.0)
            except (ValueError, TypeError):
                _dash_style_note("legend(%s)" % o["lwidth"][1],
                                 o["lwidth"][0], "line width")
        solid = True
        if "lpattern" in o:
            try:
                pat = T.translate_lpattern(o["lpattern"][0])
                solid = not pat
            except (ValueError, TypeError):
                _dash_style_note("legend(%s)" % o["lpattern"][1],
                                 o["lpattern"][0], "line pattern")
        # The frame is the text's lines one text size high each: the
        # label's line boxes less their half-leading ((1lh - 1em) / 2 at
        # each end), and its padding (margin()); it stays where the text
        # was when alignment() moves the text.
        edge = "calc((1lh - 1em) / 2%s)"
        before += ['content:""', "position:absolute", "left:0", "right:0",
                   "top:" + edge % (" + %.4gem" % -shift if shift else ""),
                   "bottom:" + edge % (" + %.4gem" % shift if shift else ""),
                   "z-index:-1", "background-color:%s" % fill]
        if solid and line != "transparent" and lw > 0:
            w = em(lw / T.PX_PER_PT)
            before += ["outline:%s solid %s" % (w, line),
                       "outline-offset:-%s" % w]
        label += ["position:relative", "isolation:isolate"]
    css = ""
    if label:
        css += ".bk-grid .bk-item .bk-label{%s;}" % ";".join(label)
    if before:
        css += " .bk-grid .bk-item .bk-label::before{%s;}" % ";".join(before)
    css = css.strip()
    legend.stylesheets = [ss for ss in legend.stylesheets
                          if "dash_legend_keytext" not in (
                              getattr(ss, "tags", None) or [])] + (
        [InlineStyleSheet(css=css, tags=["dash_legend_keytext"])]
        if css else [])
    return css


#: legend(title()) and legend(subtitle()) sub-options dash draws (WP-43
#: LT-15): the text box's style, its place and its box.
_DASH_LEGEND_TITLE_DRAWN = frozenset({
    # BEGIN table _DASH_LEGEND_TITLE_DRAWN (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "size", "color", "tstyle", "justification", "position", "box", "nobox",
    "bcolor", "fcolor", "bfcolor", "lcolor", "lwidth", "lpattern", "margin",
    # END table _DASH_LEGEND_TITLE_DRAWN
})

#: legend(title()) sub-options taken in silence: twoway's SVG of
#: legend(title("T", <name>)) is byte for byte its SVG of
#: legend(title("T")) (legend_title_truth.json title_<name>
#: same_as_control, WP-43 LT-15).
_DASH_LEGEND_TITLE_SILENT = frozenset({
    # BEGIN table _DASH_LEGEND_TITLE_SILENT (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "width", "angle", "linegap", "bmargin", "bexpand", "span", "lstyle",
    "blcolor", "blwidth", "lalign", "prefix", "suffix",
    # END table _DASH_LEGEND_TITLE_SILENT
})

#: position() of the legend's title -> (title_location, where the title
#: block sits along it), as twoway draws it (legend_title_truth.json
#: title_pos_<k>): 12 above and centred, 6 below and centred, 5 below at
#: the right.  0, 3 and 9 put the title in the key row (3 right of the
#: keys, 9 left of them, 0 over them), which Bokeh's legend draws only
#: turned on its side: they are drawn above, at the right (2-4), at the
#: left (8-10) or centred (0), a documented difference.
_DASH_LEGEND_TITLE_CLOCK = {
    0: ("above", "center"), 12: ("above", "center"),
    11: ("above", "left"), 1: ("above", "right"),
    2: ("above", "right"), 3: ("above", "right"), 4: ("above", "right"),
    5: ("below", "right"), 6: ("below", "center"), 7: ("below", "left"),
    8: ("above", "left"), 9: ("above", "left"), 10: ("above", "left"),
}

_DASH_HEX_RE = re.compile(r"#[0-9a-fA-F]{6}")

#: twoway's gap between a boxed legend title's frame and the key rows, in
#: Stata units (S3 batch 7): the frame ends 8.71 SVG px (0.302 units)
#: above the rows' top (legend_title_truth.json title_box,
#: title_box_margin, title_box_mzero) and starts 8.51 (0.295) below their
#: bottom (title_box_pos6), whatever its margin().
_DASH_LEGEND_TITLE_GAP_RS = 0.3


def _dash_legend_title_gap(legend, pad, dflt, lw, base_px, side):
    """The CSS rules that keep a boxed legend title's frame twoway's gap
    (``_DASH_LEGEND_TITLE_GAP_RS``) short of the key rows on *side* of the
    title -- ``"bottom"`` when the title is above the keys, ``"top"``
    below them -- with the legend's height where
    ``_dash_legend_title_block`` puts it (S3 batch 7).

    Bokeh lays the title and the keys a fixed ``title_standoff`` (5 page
    px) apart, while the frame's reach past the title's space (its default
    margin *dflt* and its line *lw*) grows with the drawn text, so a graph
    drawn wide put the frame into the keys.  Where the frame would come
    closer than the gap, its own margin on that side gives way and the
    space goes back outside the frame; where that margin runs out, the
    frame and its text move away from the keys by the rest.  Otherwise the
    title's margins are ``_dash_legend_title_block``'s.  *pad* and *dflt*
    are ``[left, right, bottom, top]`` px at the reference, *lw* the
    line's px and *base_px* the title text's px: every length is in em of
    it, so scale() and the width scale carry it, and the standoff is in
    page px.  Only numbers reach the CSS.  Returns a list of rules (the
    near side's padding and both margins), ``[]`` for no text size."""
    if not base_px or base_px <= 0:
        return []
    T = OptionTranslator
    gap = _DASH_LEGEND_TITLE_GAP_RS * T.PT_PER_RS * T.PX_PER_PT
    try:
        stand = max(0, int(getattr(legend, "title_standoff", 5) or 0))
    except (TypeError, ValueError):
        stand = 5
    i = 2 if side == "bottom" else 3
    near, far = ("bottom", "top") if side == "bottom" else ("top", "bottom")
    p, d, other = float(pad[i]), float(dflt[i]), float(dflt[5 - i])

    def em(px):
        return "%.4gem" % (max(-500.0, min(500.0, float(px))) / base_px)
    return [
        "padding-%s:max(0px,min(%s,calc(%s + %dpx)))" % (
            near, em(max(0.0, p)), em(p - d - gap - lw), stand),
        "margin-%s:max(calc(%s - %dpx),%s)" % (
            near, em(gap), stand, em(-(d + lw))),
        "margin-%s:calc(%s - max(0px,calc(%s - %dpx)))" % (
            far, em(-(other + lw)), em(lw + d + gap - p), stand)]


#: The room twoway gives a legend's title on each side, in relative units
#: times scale(), when the title has no margin() of its own (BUGS.md
#: 12dec2026; measured on twoway's SVGs with and without the title, plain
#: and by() graphs: the legend's box 71.2 of 3240 units a side wider than
#: the title's text, 0 under title(, margin(zero)), 10 units under
#: margin(l=10 r=10), 1.5 times under scale(1.5), the same share at
#: 8 x 6 inches).
_DASH_LEGEND_TITLE_SIDE_RS = 2.2


def _dash_legend_title_block(legend, head, tail, colour, scheme, *,
                             seen=None, key="", ref=None):
    """Draw legend(title()) and legend(subtitle())'s place, box and the
    title's own style beside a subtitle (WP-43 LT-15, D69); returns the
    stylesheet's CSS ('' for none).

    *head* and *tail* are ``(lines, sub-options, size, colour)`` of the
    title and the subtitle, or None.  The legend's title is one text in
    the subtitle's text box when both are given; a Legend
    ``InlineStyleSheet`` sizes and colours its first line as the title
    (``.bk-title::first-line``, in em of the title text, so scale() and
    the width scale carry it) and places and frames the block
    (``.bk-title``: width fit-content, its side margins for the clock,
    text-align for justification(), border, background and padding in em
    for box).  Only numbers, fixed words and colours dash's colour parser
    returned as #rrggbb reach the CSS; the text stays a DOM text node.
    Sub-options not drawn are named once, those twoway draws as without
    them (``_DASH_LEGEND_TITLE_SILENT``) taken in silence."""
    from bokeh.models import InlineStyleSheet
    T = OptionTranslator
    main = head if head is not None else tail
    o = dict(main[1] or {})
    # Name what is not drawn: the subtitle's place and justification
    # beside a title follow the title's.
    for box, part in (("title", head), ("subtitle", tail)):
        if part is None:
            continue
        sub = part[1] or {}
        drawn = set(_DASH_LEGEND_TITLE_DRAWN)
        if box == "subtitle" and head is not None:
            drawn -= {"position", "justification"}
        bad = [k if v == k else "%s(%s)" % (k, v) for k, v in sub.items()
               if k not in drawn and k not in _DASH_LEGEND_TITLE_SILENT]
        _dash_report_suboptions("legend(%s)" % box, bad, seen, key)
    # A box given on the subtitle frames the block too (it frames both
    # lines, a documented difference).
    if tail is not None and head is not None:
        for k in ("box", "nobox", "bcolor", "fcolor", "bfcolor", "lcolor",
                  "lwidth", "lpattern", "margin"):
            if k in (tail[1] or {}) and k not in o:
                o[k] = tail[1][k]
    pos = str(o.get("position", "") or "").strip()
    loc, side = _DASH_LEGEND_TITLE_CLOCK.get(
        int(pos) if re.fullmatch(r"[0-9]|1[0-2]", pos) else 12,
        ("above", "center"))
    legend.title_location = loc
    just = o.get("justification")
    align = just if just in ("left", "center", "right") else "center"
    legend.title_text_align = align
    base_pt = T.css_to_pt(legend.title_text_font_size) or 0.0
    base_px = base_pt * T.PX_PER_PT

    def em(px):
        return "%.4gem" % (max(0.0, min(500.0, float(px))) / base_px)
    margins = {"center": ("auto", "auto"), "left": ("0", "auto"),
               "right": ("auto", "0")}[side]
    rules = ["width:fit-content", "margin-left:%s" % margins[0],
             "margin-right:%s" % margins[1], "text-align:%s" % align]
    boxed = "box" in o and "nobox" not in o and base_px > 0
    lw = 0.0
    if boxed:
        def col(*names):
            for n in names:
                if o.get(n):
                    c = colour(o[n], "legend(title(%s))" % n)
                    if c == "none":
                        return "transparent"
                    if c and _DASH_HEX_RE.fullmatch(str(c)):
                        return str(c).lower()
            return None
        fill = col("fcolor", "bfcolor", "bcolor") or str(
            getattr(scheme, "text_option_fill_color", "#d9e6eb"))
        line = col("lcolor", "bcolor") or str(
            getattr(scheme, "text_option_line_color", "#000000"))
        for c in (fill, line):
            if c != "transparent" and not _DASH_HEX_RE.fullmatch(c):
                fill = line = "transparent"
        lw = float(getattr(scheme, "text_option_line_width", 0.768))
        if o.get("lwidth"):
            try:
                lw = T.translate_lwidth(o["lwidth"], None, ref)
            except (ValueError, TypeError):
                _dash_style_note("legend(title(lwidth))", o["lwidth"],
                                 "line width")
        dash = "solid"
        if o.get("lpattern"):
            try:
                pat = T.translate_lpattern(o["lpattern"])
                dash = ("solid" if not pat else "dotted"
                        if len(pat) == 2 and pat[0] <= 1 else "dashed")
            except (ValueError, TypeError):
                _dash_style_note("legend(title(lpattern))", o["lpattern"],
                                 "line pattern")
    pad = None
    if o.get("margin") and base_px > 0:
        sides = SchemeParser.margin_sides(
            scheme if scheme is not None else SchemeParser, o["margin"])
        if sides is None:
            _dash_style_note("legend(title(margin))", o["margin"], "margin")
        else:
            pad = [float(v[1]) * T.PX_PER_PT if isinstance(v, tuple)
                   else float(v) * T.PT_PER_RS * T.PX_PER_PT for v in sides]
    dflt = (_dash_textbox_margin_px(scheme, o.get("tstyle"), "leg_title")
            if scheme is not None else None) or [0, 0, 0, 0]
    if boxed:
        pad = pad if pad is not None else dflt
        rules += ["border:%s %s %s" % (em(lw), dash, line),
                  "background-color:%s" % fill]
    if pad is not None:
        # [left, right, bottom, top] -> CSS top right bottom left
        rules.append("padding:%s %s %s %s" % (em(pad[3]), em(pad[1]),
                                              em(pad[2]), em(pad[0])))
        # twoway's title takes its text box's height, the default margin
        # included, with or without the frame (S3 batch 3:
        # legend_title_truth.json control, title_box, title_box_margin,
        # title_box_mzero, title_margin): the frame and the default
        # margin sit in the title's own space, and margin() moves the
        # legend by its difference from the default.  A frame also stops
        # twoway's gap short of the keys (S3 batch 7).
        if boxed:
            rules += _dash_legend_title_gap(
                legend, pad, dflt, lw, base_px,
                "bottom" if loc == "above" else "top")
        else:
            rules += ["margin-top:-%s" % em(dflt[3] + lw),
                      "margin-bottom:-%s" % em(dflt[2] + lw)]
    elif base_px > 0:
        # No margin() and no frame: twoway gives the title its side room
        # (_DASH_LEGEND_TITLE_SIDE_RS), so a title wider than the keys
        # makes the legend that much wider than its text and the plot
        # narrower (BUGS.md 12dec2026; in em of the title, so scale()
        # carries it, as twoway's does).
        _side = em(_DASH_LEGEND_TITLE_SIDE_RS * T.PT_PER_RS * T.PX_PER_PT)
        rules += ["padding-left:%s" % _side, "padding-right:%s" % _side]
    css = ".bk-title{%s;}" % ";".join(rules)
    # twoway gives a title wider than the keys its whole width and centres
    # the keys under it, wherever position() puts the title (pairs
    # t-legtitle, at 12, 6 and 11 o'clock; BUGS.md 11dec2026); under a
    # narrower title the keys' grid is the legend's width and the rule
    # moves nothing.
    css += " .bk-grid{justify-self:center;}"
    if head is not None and tail is not None:
        t_pt = T.css_to_pt(head[2]) or 0.0
        c = str(head[3] or "")
        first = []
        if base_pt > 0 and t_pt > 0:
            first.append("font-size:%.4gem" % (t_pt / base_pt))
        if _DASH_HEX_RE.fullmatch(c):
            first.append("color:%s" % c.lower())
        if first:
            css += " .bk-title::first-line{%s;}" % ";".join(first)
    legend.stylesheets = [ss for ss in legend.stylesheets
                          if "dash_legend_title" not in (
                              getattr(ss, "tags", None) or [])] + [
        InlineStyleSheet(css=css, tags=["dash_legend_title"])]
    return css


def _dash_legend_hole_sheet(legend, tracks, total, axis):
    """Place *legend*'s items in the tracks *tracks* (1-based, one per
    item, in item order) of a CSS grid of *total* tracks along *axis*
    (``"row"`` for one column, ``"column"`` for one row), with the
    Legend's own stylesheet tagged ``dash_legend_holes`` (WP-43 LT-17,
    ruling D69).  A track no item takes is empty: the grid lays its gap
    -- the legend's ``spacing`` -- once more there, which is twoway's
    hole.  Only integers reach the CSS.  Records the tracks on the
    legend (``_dash_hole_tracks``) for by()'s cell; returns the CSS."""
    from bokeh.models import InlineStyleSheet
    axis = "column" if axis == "column" else "row"
    total = max(1, int(total))
    css = ".bk-grid{grid-template-%ss:repeat(%d,max-content);}" % (
        axis, total) + "".join(
        ".bk-item:nth-child(%d){grid-%s:%d;}" % (i + 1, axis,
                                                  max(1, min(int(t), total)))
        for i, t in enumerate(tracks))
    legend.stylesheets = [ss for ss in legend.stylesheets
                          if "dash_legend_holes" not in (
                              getattr(ss, "tags", None) or [])] + [
        InlineStyleSheet(css=css, tags=["dash_legend_holes"])]
    legend._dash_hole_tracks = (list(tracks), total, axis)
    return css


def _dash_legend_holes(legend):
    """A hole in a one-column or one-row legend drawn as twoway draws it
    (WP-43 LT-17): one row gap (one column gap) at its place, not a key's
    row.  twoway's legend_g (PlaceKeyTextAdjRow) advances the row for a
    hole, so holes(k) cols(1) makes the box one legend_row_gap taller and
    holes(2) rows(1) one legend_col_gap wider, before the first key, between
    keys or after the last (legend_place_truth.json holes_1col_<k>,
    holes_1col_1key, holes_1row); in a grid of rows and columns the hole is
    a full cell and stays an empty item (holes_2col).  The hole items
    (tagged ``dash_legend_hole``) leave the legend and each key keeps its
    place in a grid of one track per place (_dash_legend_hole_sheet), so
    the keys stay the original LegendItems -- the stale cue and a click
    reach them -- and the gap is the legend's own spacing, which the width
    scale carries and scale() leaves, as twoway's does (holes_1col_scale).
    Returns True when it drew holes."""
    items = list(getattr(legend, "items", None) or ())
    holes = [i for i, it in enumerate(items)
             if "dash_legend_hole" in (getattr(it, "tags", None) or [])]
    if not holes:
        return False
    ncols = legend.ncols if isinstance(legend.ncols, int) else 0
    nrows = legend.nrows if isinstance(legend.nrows, int) else 0
    if ncols == 1:
        axis = "row"
    elif nrows == 1 and ncols > 1:
        axis = "column"
    else:
        return False
    keep = [i for i in range(len(items)) if i not in holes]
    legend.items = [items[i] for i in keep]
    _dash_legend_hole_sheet(legend, [i + 1 for i in keep], len(items), axis)
    return True


#: A series legend's key-row sheet (S3 batch 3, D80; tagged
#: ``dash_legend_keyrow``): each key text's line box one em, so a key row
#: is its text's lines one text size each, as twoway draws it.  Fixed CSS,
#: no user text.
_DASH_LEGEND_KEYROW_CSS = ".bk-grid .bk-item .bk-label{line-height:1;}"


def _dash_apply_legend(fig, plot_renderers, legend_opt, var_labels=None,
                       default_level=None, chrome=None, seen=None, key="",
                       pcycle=None):
    """Stata's keys, Stata's drawing rule, and every legend() sub-option.

    ``twoway`` draws a legend if and only if the graph has two or more keys;
    ``legend(on)`` forces one, ``legend(off)`` removes it, and position(),
    ring(0), order(), size(), label(), lastlabel(), cols() and rows() are
    all documented in dash.sthlp.  Keys are Stata's plot numbers; order()
    text and label() resolve by number before order() selects, and
    lastlabel() applies last by drawn position (steps 1-2).  The saved renderer honoured all of them; the generated
    app had its own block that knew off, four bare keywords, label()
    and cols()/rows(), hard-coded a clickable legend and escaped the keys
    as HTML.  Measured: position(6) was below and horizontal when saved,
    top-right and vertical when served; order(2 1) did nothing served;
    size(small) was 7px saved and 11pt served; a one-series legend(on) was
    visible saved and hidden served.

    click_policy is deliberately left at Bokeh's default: nothing in the
    help promises a clickable legend, and Stata's legend is static.

    Args:
        fig:            The figure, every glyph already added.
        plot_renderers: ``[(plot_spec, [renderer, ...]), ...]`` in draw order.
        legend_opt:     The graph's legend() text, '' when absent.
        var_labels:     ``{varname: label}`` for the series keys.
        default_level:  The dashboard's level(), for a band's key.
        chrome:         ``_dash_scheme_chrome(scheme)``: the box colours,
                        the key_label size and colour, and the scheme's
                        default placement (clock, cols, rows), which
                        applies only when the user gave no position()
                        or ring().
        pcycle:         The graph's pcycle() (``_dash_pcycle``), for the
                        p# each key merges by (WP-43 MS-10).
    """
    from bokeh.models import LegendItem
    legend_opt = str(legend_opt or "")
    chrome = chrome or {}
    if default_level is None:
        default_level = _DEFAULT_LEVEL
    # A layer's marker labels (WP-47 MS-15) are no part of its key, as
    # their LabelSet was not: a key click leaves them as it left it.
    plot_renderers = [
        (p, [r for r in (rs or ())
             if _DASH_MLABEL_TAG not in (getattr(r, "tags", None) or ())])
        for p, rs in (plot_renderers or ())]
    # Before the early return: a sub-option dash has no reading for is
    # dropped whether or not this figure has a legend to apply it to.
    _dash_report_suboptions("legend", _dash_legend_unsupported(legend_opt),
                            seen, key)
    if not fig.legend:
        # The mapper made none (a layer that drew nothing): there is
        # nothing to key.
        return

    # A discrete colorvar() builds its colour key as a Legend too.  It is
    # not a series key -- Stata suppresses it with clegend(), not legend()
    # -- so it is kept out of the rebuild and stays visible.
    cv_legends = [lg for lg in fig.legend
                  if str(getattr(lg, "name", "") or "") == _COLORVAR_LEGEND_NAME]
    plot_legends = [lg for lg in fig.legend if lg not in cv_legends]
    legend = plot_legends[0] if plot_legends else None

    # The sub-options, read as sub-options: never out of a quoted label.
    _words, _calls = _dash_legend_parts(legend_opt)
    # S3 batch 7 (D80): style(zyx2) reads the scheme's zyx2 grid, gaps and
    # key size in place of the legend_* keys, in every step below.
    chrome = _dash_legendstyle_chrome(chrome, _calls)

    # 1-2. The keys, rebuilt IN PLACE on the mapper's own legend, by
    #    Stata's plot number (a ci layer is two keys, band then line, and a
    #    layer that drew nothing still takes its number: _dash_legend_keys).
    #    Each key's text is resolved before anything is selected or moved
    #    (legend_options.sthlp:216-314): the default, then every
    #    label(# ...) by NUMBER (the last per number wins), then the text
    #    after a number in the LAST order().  order() then selects, repeats
    #    and orders the keys and inserts its `-' rows as LegendItems with no
    #    renderers; a repeated number shares one LegendItem.  lastlabel()
    #    is applied last, by the row's DRAWN position with a `-' row
    #    counting (text_truth.json l_lastlabel_pos, l_lastlabel_all and
    #    l_lastlabel_dash, measured 30sep2026), on a fresh LegendItem so a
    #    shared one is not renamed elsewhere.  A number that is no key is
    #    ignored, as twoway ignores it.  GAPS2 B5: order() was read as
    #    displayed positions with its text dropped, label() applied by
    #    position after the reorder, `-' rows dropped and lastlabel() only
    #    named.  Raw text: a LegendItem label is a DOM text node in
    #    BokehJS (test_label_sinks.py), never HTML.
    n_keys = None
    if legend is not None and plot_renderers:
        live = [(plot, [r for r in rends if r in fig.renderers])
                for plot, rends in plot_renderers]
        keys = _dash_legend_keys(live, var_labels or {}, default_level)
        # WP-31 C13: twoway's legend_g draws the keys of two plots
        # neither given a style option of its own as ONE key, the
        # first's, its text the plots' distinct texts joined by "/" --
        # and a graph of one key draws no legend.  WP-43 MS-10: two keys
        # are one when they are the same view type in the same pstyle
        # (_dash_key_style_id), not when they look alike: s1mono's p6 and
        # p14 lines are two keys (legend_keys_truth.json merge_s1mono14),
        # kdensity and line in pstyle(p1) one (merge_cross), and a 16th
        # line is the first's key (merge_s2color16).  Two
        # histograms are one "Density" key in the one histogram colour, so
        # they draw none; color(red) on one keeps two keys; scatters of mpg
        # and price with pstyle(p1) are one key "Mileage (mpg)/Price"; an
        # explicit mcolor(red) on both, or msize(medium) on one, keeps two,
        # while mlabel() does not (legend_geometry_truth.json hist_only,
        # hist_color, hist_scales, merge_pstyle, merge_text, merge_override,
        # merge_default_value, merge_mlabel); an lfitci band and a qfitci
        # or lpolyci band are one "95% CI" key (series_label_truth.json
        # L02, F31).  The folded number is no
        # key: label(2 "B") changes nothing and order(2) draws none
        # (merge_lab2_on, merge_order2).  The merged item holds both
        # renderer lists, its numbers in its tags ("dash_key_numbers", ...).
        _folded = {}
        # WP-43 LT-5: legend(all) keys every plot, merging none (twoway's
        # legend_g adds every view's key under .legend._all:
        # legend_place_truth.json all_p1 draws two keys for two pstyle(p1)
        # scatters).
        if keys and "all" not in _words:
            _plot_of, _pn = {}, 1
            # WP-43 MS-10: each key's plot, whether it is a ci band, and
            # its p# index, for twoway's merge id (_dash_key_style_id).
            _sidx = _dash_plot_style_indices([_pl for _pl, _r in live],
                                             pcycle)
            _band_of, _sidx_of = {}, {}
            for _i, (_pl, _r) in enumerate(live):
                _plot_of[_pn] = _pl
                _sidx_of[_pn] = _sidx[_i]
                _ptype = (str(_pl.get("type", "")).lower()
                          if isinstance(_pl, dict) else "")
                _band_of[_pn] = _ptype in _DASH_CI_TYPES
                # A nofit ci layer is one plot (WP-34 PIC-3).
                if _dash_ci_plot_count(_pl) == 2:
                    _plot_of[_pn + 1] = _pl
                    _sidx_of[_pn + 1] = _sidx[_i]
                    _band_of[_pn + 1] = False
                    _pn += 2
                elif _band_of[_pn]:
                    _pn += 1
                else:
                    # numkeys(#) (WP-47 basic:PT-11): the plot's # numbers.
                    _nk = _dash_numkeys(_pl)
                    for _j in range(1, _nk):
                        _plot_of[_pn + _j] = _pl
                        _sidx_of[_pn + _j] = _sidx[_i]
                        _band_of[_pn + _j] = False
                    _pn += _nk
            _first, _kept, _ktexts = {}, [], {}
            for _n, _t, _rends in keys:
                _pl = _plot_of.get(_n) or {}
                _o = _pl.get("options") if isinstance(_pl.get("options"),
                                                      dict) else {}
                # A plot's numkeys() keys are its own, never merged
                # (noted_drawn_truth.json NK01: three keys and the next);
                # so are a graph family's, one per series
                # (gbar_option_geometry_truth.json o_pcyc: five keys).
                if any(getattr(_r, "_dash_key_glyph", False)
                       for _r in _rends) or _dash_numkeys(_pl) != 1 or any(
                        str(_k).lower() in _DASH_KEY_STYLE_OPTS
                        and str(_v).strip() for _k, _v in _o.items()):
                    _kept.append((_n, _t, list(_rends)))
                    continue
                _sig = _dash_key_style_id(_pl, _band_of.get(_n, False),
                                          _sidx_of.get(_n, 0))
                if _sig in _first:
                    _k = _first[_sig]
                    _n0, _t0, _r0 = _kept[_k]
                    if _t not in _ktexts[_k]:
                        _ktexts[_k].append(_t)
                    _kept[_k] = (_n0, "/".join(_ktexts[_k]),
                                 list(_r0) + list(_rends))
                    _folded.setdefault(_n0, []).append(_n)
                    continue
                _first[_sig] = len(_kept)
                _ktexts[len(_kept)] = [_t]
                _kept.append((_n, _t, list(_rends)))
            keys = _kept
        if keys:
            n_keys = len(keys)
            texts = {n: [t] for n, t, _ in keys}
            for _name, _arg, *_ in _calls:
                if _name != "label":
                    continue
                lm = _DASH_LEGEND_LABEL_RE.fullmatch(_arg)
                if lm and int(lm.group(1)) in texts:
                    # label(1) with no text: twoway draws key 1's symbol
                    # with no text (WP-31 D4, legend_geometry_truth.json
                    # label_blank).
                    texts[int(lm.group(1))] = (
                        _textbox_lines(lm.group(2))
                        if lm.group(2) is not None else [""])
            _order = None
            for _name, _arg, *_ in _calls:
                if _name == "order":
                    _order = _arg
            entries = _dash_parse_legend_order(_order)
            for k, lines in entries:
                if k != "-" and k in texts and lines:
                    texts[k] = list(lines)
            items_by_n = {n: LegendItem(
                label={"value": "\n".join(texts[n])},
                renderers=_dash_key_empty_proxies(fig, rends))
                for n, _, rends in keys}
            for _n, _more in _folded.items():
                items_by_n[_n].tags = ["dash_key_numbers"] + [
                    str(x) for x in [_n] + _more]
            if not entries:
                seq = [items_by_n[n] for n, _, _ in keys]
            else:
                seq = []
                for k, lines in entries:
                    if k == "-":
                        if lines:
                            seq.append(LegendItem(
                                label={"value": "\n".join(lines)},
                                renderers=[]))
                    elif k in items_by_n:
                        seq.append(items_by_n[k])
            for _name, _arg, *_ in _calls:
                if _name != "lastlabel":
                    continue
                lm = _DASH_LEGEND_LABEL_RE.fullmatch(_arg)
                if not lm or lm.group(2) is None:
                    continue
                pos = int(lm.group(1)) - 1
                if 0 <= pos < len(seq):
                    seq[pos] = LegendItem(
                        label={"value": "\n".join(
                            _textbox_lines(lm.group(2)))},
                        renderers=list(seq[pos].renderers))
            # holes(numlist): a blank key at each 1-based position of the
            # final sequence, counted with the holes before it (twoway's
            # legend_g counts holes among the n keys); a position past the
            # end is ignored, as twoway ignores holes(9) on three keys
            # (WP-31 D4, legend_geometry_truth.json holes, holes_big).
            # Each hole is a LegendItem with no renderers (S39 reads them),
            # tagged ``dash_legend_hole``; in a one-column or one-row grid
            # step 6 makes it a gap (_dash_legend_holes, WP-43 LT-17).
            _holes = _dash_legend_arg(_calls, ("holes",))
            if _holes:
                try:
                    _hv, _hmany, _hbad = _dash_expand_numlist(
                        _holes.split(), limit=300)
                except (ValueError, TypeError, OverflowError):
                    _hv, _hmany, _hbad = [], True, True
                if not _hmany and not _hbad:
                    for _p in sorted({int(v) for v in _hv
                                      if math.isfinite(v) and v == int(v)
                                      and v > 0}):
                        if _p <= len(seq) + 1:
                            seq.insert(_p - 1, LegendItem(
                                label={"value": ""}, renderers=[],
                                tags=["dash_legend_hole"]))
            legend.items = seq

    # 3. The scheme's chrome on EVERY legend, before the user's options so
    #    an explicit size() still wins.
    for lg in fig.legend:
        # S3 batch 17: twoway draws the region's fill and line opaque
        # (legend_box_truth.json ctl, ctl_st: no opacity in their style);
        # Bokeh's own 0.95 fill and 0.5 line let the plot through and drew
        # the line half as dark (image pair legend-box-height).
        lg.background_fill_alpha = 1.0
        lg.border_line_alpha = 1.0
        if chrome.get("legend_bg_color"):
            lg.background_fill_color = chrome["legend_bg_color"]
        if "legend_border_color" in chrome:
            # None: the scheme draws no outline (meta, WP-32).
            lg.border_line_color = chrome["legend_border_color"]
        # The key_label textbox's size and colour ("text_font_size" is the
        # older name of the same slot, kept for a caller-built dict).
        _lsize = (chrome.get("label_text_font_size")
                  or chrome.get("text_font_size"))
        if _lsize:
            lg.label_text_font_size = _lsize
        if chrome.get("label_text_color"):
            lg.label_text_color = chrome["label_text_color"]

    # 3b. The key geometry (WP-31 D4): the scheme's legend_key_xsize,
    #     legend_key_ysize, legend_key_gap and legend_row_gap (Stata's
    #     relative units, 2.88 pt each, 4/3 px per pt) and its box margins,
    #     then symxsize(), symysize(), keygap() and rowgap() (an unknown
    #     size is twoway's medium, with its note: legend_geometry_truth.json
    #     symx_bogus).  Every key box is twoway's key size, symxsize() by
    #     symysize(), a marker key's too (D39 D-31.a: the box no longer
    #     grows to 2.5 times the marker; Bokeh draws a legend marker at 0.4
    #     of the box, twoway at the marker's own size), so forcesize and
    #     noforcesize draw the same box (legend_options.sthlp).
    _T = OptionTranslator
    _lref = _T.size_ref_of(fig)

    def _px_units(units):
        try:
            u = float(units)
        except (TypeError, ValueError):
            u = 0.0
        if not math.isfinite(u):
            u = 0.0
        return max(0, int(round(u * _T.PT_PER_RS * _T.PX_PER_PT)))

    _geom = {}
    for _gname, _ckey, _dflt in (("symxsize", "legend_key_xsize", 13.0),
                                 ("symysize", "legend_key_ysize", 3.4722),
                                 ("keygap", "legend_key_gap", 2.0833),
                                 ("rowgap", "legend_row_gap", 1.3888),
                                 ("colgap", "legend_col_gap", 4.8611)):
        _units = chrome.get(_ckey, _dflt)
        _given = _dash_legend_arg(_calls, (_gname,))
        if _given:
            _typed = next((t for n, _a, t in _calls if n == _gname), _gname)
            try:
                _pt = _T.resolve_size(_given, "gap",
                                      float(_units) * _T.PT_PER_RS, _lref)
                _geom[_gname] = max(0, int(round(_pt * _T.PX_PER_PT)))
            except (ValueError, TypeError):
                _dash_style_note("legend(%s)" % _typed, _given, "size",
                                 "medium")
                _geom[_gname] = _px_units(3.8194)
        else:
            _geom[_gname] = _px_units(_units)
    from bokeh.models import InlineStyleSheet
    for lg in plot_legends:
        _w, _h = _geom["symxsize"], _geom["symysize"]
        lg.glyph_width = max(1, _w)
        lg.glyph_height = max(1, _h)
        lg.label_standoff = _geom["keygap"]
        lg.spacing = _geom["rowgap"]
        # S3 batch 3 (D80): a key row is its text's lines, one text size
        # each, the rows the row gap apart (legend_box_truth.json cols1,
        # cols1_large, two_line), so each key text's line box is one em,
        # not the font's normal leading (1.13 to 1.19 of it in Chrome).
        # First of the Legend's sheets, so linegap()'s line-height
        # (dash_legend_keytext, the same selector) wins.
        lg.stylesheets = [InlineStyleSheet(
            css=_DASH_LEGEND_KEYROW_CSS, tags=["dash_legend_keyrow"])] + [
            ss for ss in lg.stylesheets
            if "dash_legend_keyrow" not in (getattr(ss, "tags", None) or [])]
        # S3 batch 3 (D80): a key text is its own width, as twoway's, so
        # box frames a text of a letter or two at its width and its key
        # is no wider (legend_box_truth.json box_short, short); Bokeh lays
        # a label at least 20 px wide.  textwidth() (_dash_legend_box,
        # later) still gives it a least width.
        lg.label_width = 0
        try:
            lg.padding = int(chrome.get("legend_margin", 5))
            lg.margin = int(chrome.get("legend_boxmargin", 5))
        except (TypeError, ValueError):
            pass
    # 3c. Marker keys at the marker's size and angle, a legend of markers
    #     only as wide as its widest (WP-43 LT-21, _dash_key_painter) --
    #     only on a legend step 8 draws: a key proxy on a legend twoway
    #     does not draw (one key, off, nodraw) is a renderer, a view and a
    #     painter in the page for a key nobody sees.  Step 8's rule, read
    #     here because the box geometry below needs the painted widths.
    forced_on = bool({"on", "draw"} & _words)
    turned_off = bool({"off", "nodraw"} & _words) and not forced_on
    if n_keys is None:
        n_keys = len(legend.items) if legend is not None else 0
    # A pie keys its one slice too (WP-53 PE-2; measured, graph pie price).
    one_ok = forced_on or bool(getattr(fig, "_dash_legend_always", False))
    show = not (turned_off or (n_keys < 2 and not one_ok))
    if legend is not None and show:
        _ptypes = {}
        for _pl, _rs in plot_renderers or ():
            _o = (_pl or {}).get("options") or {}
            _t = str(_o.get("recast") or (_pl or {}).get("type") or "")
            # A stored layer (a command's graph read from Stata) is keyed
            # by its own type, not its command's name.
            _cm = _o.get("cm")
            if isinstance(_cm, dict) and _cm.get("base") \
                    and isinstance(_cm.get("points"), dict):
                _t = str(_cm["base"])
            for _r in _rs or ():
                _ptypes[id(_r)] = _t
        _dash_key_painter(fig, legend, _ptypes)

    # 4. Placement (WP-31 D4): twoway's clock table and ring.  The clock is
    #    position(), else the scheme's `clockdir legend_position'; the ring
    #    ring(), else `gridringstyle legend_ring' (3).  position(0) is the
    #    centre of the plot region; ring(0) is inside the plot at the
    #    clock's inside location (s2color's 6: bottom_center); otherwise the
    #    legend goes to the clock's side panel, a corner clock at that end
    #    of the side (_DASH_CLOCK_PANEL_LOCATION), or where bplacement()
    #    puts it (legend_geometry_truth.json clock_0..clock_12,
    #    ring0_default, bplacement).  The bare words top, bottom, left and
    #    right are not placements: twoway refuses them, and so does
    #    dash.ado; one in a spec is named above, as a sub-option dash does
    #    not implement.  position() is read as twoway's clockdir reads it
    #    (WP-45 ST-3, _dash_style_word): 0..12 as written, or an
    #    abbreviation of center, top, bottom, left or right; any other
    #    value (13, 06, 3.0, 1e400) is noted where it is read and drawn at
    #    12, clockdir's default, as twoway draws it (S3 batch 17,
    #    _dash_legend_clock; big_values_truth.json legend_position).
    _pclock = _dash_legend_clock(_dash_legend_arg(_calls, ("position",)))
    m_pos = "" if _pclock is None else str(_pclock)
    # ring(): a real number, or an abbreviation of inside or outside
    # (WP-43 LT-9; gridringstyle's reading, WP-45 ST-4: _dash_legend_ring);
    # anything else the scheme's ring.
    _ring_arg = _dash_legend_arg(_calls, ("ring",))
    _ring_v = _dash_legend_ring(_ring_arg) if _ring_arg else None
    try:
        _sclock = int(chrome.get("legend_position"))
    except (TypeError, ValueError):
        _sclock = None
    clock = int(m_pos) if m_pos else (
        _sclock if _sclock is not None else 6)
    try:
        ring = (_ring_v if _ring_v is not None
                else int(chrome.get("legend_ring", 3)))
    except (TypeError, ValueError):
        ring = 3
    m_ring = _ring_v is not None
    # bplacement() is read as twoway's compass2dir reads it (WP-43 LT-4:
    # nor, NE, top, 3); a name it does not know is noted and drawn east,
    # compass2dir's default attributes (legend_place_truth.json
    # bp_out_*/bp_in_* NOR, 3.0, bogus).  Inside the plot region (ring(0)
    # or position(0)) the box sits at the region's compass point it names
    # (r0_bp_*, pos0_bp_nw, r0_pos1_bp_sw: bplacement() wins over the
    # clock).
    _bp = _dash_legend_arg(_calls, ("bplacement",))
    _bploc = None
    if _bp:
        _bploc = _DASH_BPLACEMENT_LOCATION.get(_dash_compass_dir(_bp) or "")
        if _bploc is None:
            _typed = next((t for n, _a, t in _calls if n == "bplacement"),
                          "bplacement")
            _dash_style_note("legend(%s)" % _typed, _bp, "compass direction",
                             "the default")
            _bploc = _DASH_BPLACEMENT_LOCATION["east"]
    colfirst = ("nocolfirst" not in _words
                and ("colfirst" in _words
                     or bool(chrome.get("legend_col_first"))))
    if legend is not None and (m_pos or m_ring or _sclock is not None):
        if m_pos and clock == 0:
            _dash_move_legend(fig, legend, "center", _bploc or "center")
        elif ring == 0:
            _dash_move_legend(fig, legend, "center", _bploc or
                              _DASH_CLOCK_INSIDE.get(clock, "bottom_center"))
        else:
            side = _DASH_CLOCK_SIDE.get(clock, "below")
            _dash_move_legend(
                fig, legend, side,
                _bploc or _DASH_CLOCK_PANEL_LOCATION.get(clock, "center"),
                ring)

    # 5. label(N "text") is applied by key number in step 1-2.  Raw: a
    #    LegendItem label is a DOM text node in BokehJS (legend.js:
    #    `div({class: label}, `${label}`)'), so escaping it only showed the
    #    entities (`R&amp;D'); the security of the whole legend rests on
    #    that text rendering, pinned in test_label_sinks.py.  The text after
    #    the key number is read with _textbox_lines: a compound string
    #    keeps the quotes it holds, each string is a line (the key's CSS is
    #    white-space: pre, so a newline breaks it), and bare words are one
    #    line (test_textbox_multiline.py TestALegendLabelIsReadAsStataReadsIt).

    # 6. The grid (WP-31 D4; legend_g.class:274-285): n keys (holes
    #    counted); rows() gives cols = 1 + int((n-1)/rows), cols() gives
    #    cols, neither the scheme's `numstyle legend_cols' (rows from
    #    `legend_rows' when only that is set, else 2 columns); then
    #    rows = 1 + int((n-1)/cols).  Both are set, as Bokeh takes them.
    #    rows() wins over cols() as twoway's does (WP-30 P1.19); each is a
    #    numlist of one positive integer (cols(2/2), cols(+2)).  The
    #    scheme's columns hold whatever the position (cols_with_pos: pos(3)
    #    keeps s2color's two columns).
    def _one_count(name):
        arg = _dash_legend_arg(_calls, (name,))
        if arg is None:
            return None
        try:
            vals, too_many, bad = _dash_expand_numlist(arg.split(), limit=2)
        except (ValueError, TypeError, OverflowError):
            return None  # twoway refuses it; dash.ado does (Stata side)
        if (not too_many and not bad and len(vals) == 1
                and math.isfinite(vals[0]) and float(vals[0]) == int(vals[0])
                and int(vals[0]) > 0):
            return int(vals[0])
        return None

    n_cols, n_rows = _one_count("cols"), _one_count("rows")
    try:
        _scols = int(chrome.get("legend_cols") or 0)
        _srows = int(chrome.get("legend_rows") or 0)
    except (TypeError, ValueError):
        _scols, _srows = 0, 0
    _n = len(legend.items) if legend is not None else 0
    if legend is not None and _n > 0 and (
            n_rows or n_cols or _scols or _srows or chrome):
        if n_rows:
            _gc = 1 + (_n - 1) // n_rows
        elif n_cols:
            _gc = n_cols
        elif _scols > 0:
            _gc = _scols
        elif _srows > 0:
            _gc = 1 + (_n - 1) // _srows
        else:
            _gc = 2
        _gc = max(1, min(_gc, 1000))
        legend.ncols = _gc
        legend.nrows = 1 + (_n - 1) // _gc
        # twoway fills its grid row by row, or column by column under
        # colfirst (legend_geometry_truth.json colfirst); Bokeh fills
        # row-first when horizontal and column-first when vertical, and a
        # one-column grid is the same either way.
        legend.orientation = ("vertical" if colfirst or _gc == 1
                              else "horizontal")
        # colgap() is the gap between columns (WP-31 D4b,
        # legend_remainder_truth.json colgap_zero): the keys of one row are
        # spaced by it.  A grid of rows and columns has one Bokeh spacing,
        # the row gap.
        if legend.nrows == 1 and _gc > 1 and _n > 1:
            legend.spacing = _geom["colgap"]
        # WP-45 ST-17 (follow-up): a grid of rows and columns keeps the
        # row gap as its spacing and gets the column gap -- colgap() or the
        # scheme's legend_col_gap -- as the CSS grid's column-gap, through
        # the Legend's own stylesheet tagged dash_legend_colgap (BokehJS
        # draws the keys in a .bk-grid whose `gap' is the spacing; px at
        # dash's 4-inch reference times the width scale's factor).
        # Measured: a 2 x 2 legend's columns sit colgap apart and its rows
        # do not move (style_leaf_truth.json D_grid_gap).  Only a number
        # reaches the CSS.
        _dash_legend_colgap(legend, _geom["colgap"]
                            if legend.nrows > 1 and _gc > 1 and _n > 1
                            else None)
        # A hole in one column (one row) is one row gap (column gap), as
        # twoway's legend_g lays it out (WP-43 LT-17).
        _dash_legend_holes(legend)
    elif legend is not None and colfirst:
        legend.orientation = "vertical"
    # WP-42 CV-5: rows() and cols() leave a colour key, which twoway
    # keeps in one column (M4: coloruseplegend's key under
    # legend(rows(1)); P12: the key cell).

    # 7. size() on the plot legend.  WP-42 CV-5: not on a colour key,
    #    which twoway draws at its own size (Q3: the coloruseplegend key's
    #    texts at 99.99 units beside the plot legend's 199.98 under
    #    legend(size(huge)); Q1: the key cell's).
    m_size = _dash_legend_arg(_calls, ("size",), r"([^)]+?)")
    _size_typed = next((t for n, _a, t in _calls if n == "size"), "size")
    if m_size:
        # Stata's text units per legend (WP-30 P1.12a): *# multiplies each
        # legend's own size; an unknown name draws medium on every legend,
        # with the note, as twoway does.
        T = OptionTranslator
        _lref = T.size_ref_of(fig)
        _bad = False
        for lg in plot_legends:
            try:
                lg.label_text_font_size = T.css_pt(T.resolve_size(
                    m_size.group(1), "text",
                    T.css_to_pt(lg.label_text_font_size)
                    or T.size_medium_pt("text"), _lref))
            except (ValueError, TypeError):
                _bad = True
                lg.label_text_font_size = T.css_pt(T.size_medium_pt("text"))
        if not _bad and not plot_legends:
            try:
                T.resolve_size(m_size.group(1), "text",
                               T.size_medium_pt("text"), _lref)
            except (ValueError, TypeError):
                _bad = True
        if _bad:
            # WP-49 LT-25: twoway's gsize note (lt25 R_lsz).
            _dash_style_note("legend(%s)" % _size_typed, m_size.group(1),
                             "size",
                             "medium", cls="gsize")

    # 7b. The box and its text (WP-31 D4): region(lcolor() fcolor()
    #     color() lwidth() lpattern() margin()), nobox/box, bmargin(),
    #     color(), textwidth() and title() on the series legend
    #     (legend_geometry_truth.json region, nobox, title).
    #     forcesize's partner noforcesize, bexpand and their no-forms are
    #     taken in silence.
    if legend is not None:
        _dash_legend_box(legend, _calls, _words, chrome=chrome, fig=fig,
                         seen=seen, key=key)
        # WP-43 LT-6: style(), showindex, width(), height(), xoffset()
        # and yoffset().
        _dash_legend_layout(fig, legend, _calls, _words, seen=seen,
                            key=key)
        # WP-43 LT-21: textfirst and stacked; each key in its column.
        _dash_legend_key_order(legend, _words)
        # symplacement() (WP-43 LT-21): a compass name twoway reads, else
        # its note and the default.
        _sp = _dash_legend_arg(_calls, ("symplacement",))
        _spl = _dash_compass_dir(_sp) if _sp else None
        if _sp and _spl is None:
            _dash_style_note(
                "legend(%s)" % next((t for n, _a, t in _calls
                                     if n == "symplacement"),
                                    "symplacement"), _sp,
                "compass direction", "the default")
        _dash_legend_key_boxes(legend, _words, place=_spl,
                               symy=_geom["symysize"])

    # 7c. span (WP-32): legend(span), else the scheme's `yesno
    #     legend_span' unless legend(nospan) undoes it; span beside
    #     nospan spans, in either order (measured 19oct2026).  A side-panel
    #     legend is placed along its side on the whole graph instead of
    #     the plot region (_DASH_SPAN_JS; measured 19oct2026: 6 and 12
    #     centred on the graph's width, 3 and 9 on its height, a corner at
    #     the graph's end); inside the plot (ring(0), position(0)) span
    #     changes nothing, as in twoway.  by() drops it (_dash_by_keys).
    if legend is not None:
        _side = next((s for s in ("below", "above", "left", "right")
                      if legend in list(getattr(fig, s))), None)
        _span = ("span" in _words
                 or ("nospan" not in _words
                     and bool(chrome.get("legend_span"))))
        if _span and _side is not None and isinstance(legend.location, str):
            _dash_span(fig, legend, "legend", _side, legend.location)
        else:
            _dash_span(fig, legend)
        # S3 batch 5: a spanned legend is not in the plot's column
        # (_dash_legend_fit).
        legend._dash_spans = bool(_span and _side is not None)

    # 8. Stata's rule governs the SERIES key; `off' is a bare word, so
    #    legend(pos(6) off) hides it and label(1 "Turned off") does not.
    #    A colour key stays visible.  The keys are counted before order():
    #    twoway draws legend(order(1)) on a two-key graph with its one row
    #    (axis_truth.json c_order1, text_truth.json l_order_beats_label)
    #    and no legend for order(1 - "Only") on a one-key graph (l_one_dash).
    #    draw is on and nodraw is off (WP-43 LT-5): twoway forces the
    #    legend off for either of nodraw and off and on for either of draw
    #    and on, applied after, so on and draw win in either order
    #    (_fr_legend_parse_and_log.ado; legend_place_truth.json draw_1,
    #    nodraw_2, on_nodraw, nodraw_on, off_draw, draw_off).
    #    (forced_on, turned_off and show are read at step 3c.)
    for lg in plot_legends:
        lg.visible = show
    for lg in cv_legends:
        lg.visible = True

#: twoway's room for a legend above or below the plot region less its
#: rows and the gaps between them, in relative units of the graph's
#: smaller side (S3 batch 5; margin_truth.json LG1, LG2, LG4, LG1C1,
#: LGP12 under s2color: 255.6 units of 2880 for one row, 139.96 more a
#: row, the scheme's legend_key_ysize and legend_row_gap).  S3 batch 10:
#: a legend beside the plot region takes the same less its columns (its
#: margin, 1.2 a side, and its box margin, 1.5 a side; LGP3, LGP3C1,
#: ST_LGL10).
_DASH_LEGEND_ROOM_RS = 5.40


def _dash_legend_clock(raw):
    """The clock a legend's position() *raw* places it at, as twoway's
    clockdir reads it (S3 batch 17), or None when no position() is given
    (None or blank text).  0 to 12 as typed, or an abbreviation of
    center, top, bottom, left or right (:func:`_dash_style_word`), is that
    clock; any other value is a named style clockdir does not have, which
    twoway notes ("named style 13 not found in class clockdir, default
    attributes used") and draws at 12, the class's default, not at the
    scheme's legend position (big_values_truth.json legend_position:
    1e400, -1e400, 1e308, -1e308, 1e300 and 13 each equal to 12;
    subopt_abbrev_truth.json l_pos13, l_pos06, l_pos30: the keys at the
    top under stcolor, whose legend is at 3).  The note is made where the
    option is read; this reads in silence."""
    if raw is None or not str(raw).strip():
        return None
    w = _dash_style_word("clockdir", str(raw)[:64])
    return int(w) if w else 12


def _dash_legend_room_rs(scheme, graph_opts, plots, var_labels=None,
                         level=None, short_in=4.0):
    """``(x, y)``: the room a lone graph's legend takes from its plot
    region across x and y, in relative units of the graph's smaller side,
    read from the spec's options and plots and the page's variable labels
    *var_labels* (the data's ``variableLabels``, ruled 21nov2026) alone
    (S3 batch 10; above and below, S3 batch 5).

    The keys are twoway's numbered plots (``_dash_legend_keys``' rule): a
    ci layer its band's and its line's (one under nofit), a numkeys()
    layer its # keys, contour none, any other layer one, each its text
    ``_dash_legend_key`` (``_dash_layer_series`` for a ci layer's two);
    then each label(#)'s text, the last order()'s texts, selection and
    ``-`` rows, and lastlabel().  Shown as twoway shows it: two keys or
    more, or ``on``, and not ``off``; outside the plot region (ring()
    above 0, else the scheme's).  At position 5, 6, 7, 11, 12 or 1 it
    takes :data:`_DASH_LEGEND_ROOM_RS` plus its rows' keys
    (``legend_key_ysize``) and the gaps between them across y; at 2, 3,
    4, 8, 9 or 10, beside the plot region, :data:`_DASH_LEGEND_ROOM_RS`
    plus its columns across x: each column its widest key (a marker key,
    :data:`_DASH_MARKER_KEY_TYPES`, its marker's size, msize() or the
    scheme's p#; any other symxsize()), the key gap (keygap()) and its
    widest text by twoway's estimate (:func:`_dash_tw_text_em`, at the
    key text's size, size() or the scheme's key_label; under stacked
    the wider of key and text), cols() columns (else rows()' share of the
    entries, else the scheme's legend_cols), filled row by row (column by
    column under colfirst), an empty one no width, and a column gap
    (colgap()) between each two (measured, margin_truth.json: LGP3,
    LGP3C1, LGP3R2, LGP9, LGP9C1, LGP4, LGP3K1 (one key, two columns),
    LGP3K5, LGP3K5C1, LGP3LONG, LGP3SHORT, LGP3ORD, LGP3LINE, LGP3SZ,
    ST_LGL10, ST_LGP9, ST_LGC2, ST_LGLONG, ST_LGK5 within 0.006; LGCI1's
    lfitci keys a legend below).  Not read: keys twoway merges (plots in
    one pstyle), holes(), a legend's title and style(), and a layer that
    draws nothing.  *level* is the dashboard's level(), for a ci band's
    key; *short_in* the graph's smaller side in inches, for a size in
    absolute units.  Silent: the legend's drawing names what it does not
    take."""
    go = graph_opts or {}
    sch = scheme if scheme is not None else SchemeParser.fallback()
    T = OptionTranslator
    vl = var_labels if isinstance(var_labels, dict) else {}
    lvl = _DEFAULT_LEVEL if level is None else level
    plots = list(plots or ())
    words, calls = _dash_legend_parts(go.get("legend"))
    nums = {}
    for name in ("rows", "cols"):
        v = _dash_legend_arg(calls, (name,))
        try:
            nums[name] = float(str(v).strip()) if v is not None else None
        except (TypeError, ValueError, OverflowError):
            nums[name] = None
        if nums[name] is not None and not math.isfinite(nums[name]):
            nums[name] = None
    # S3 batch 17: position() as twoway's clockdir reads it, a value it
    # cannot read at 12 (_dash_legend_clock).
    pos = _dash_legend_clock(_dash_legend_arg(calls, ("position",)))
    if pos is None:
        pos = getattr(sch, "legend_position", None) or 6
    ring_v = _dash_legend_arg(calls, ("ring",))
    ring = (_dash_legend_ring(ring_v) if ring_v is not None else None)
    if ring is None:
        ring = getattr(sch, "legend_ring", 3)
    pos = int(pos)
    side = pos in (2, 3, 4, 8, 9, 10)
    if "off" in words or ring <= 0 or not (
            side or pos in (5, 6, 7, 11, 12, 1)):
        return 0.0, 0.0

    def rs_of(text, kind, default_rs):
        """A legend option's size in relative units; medium when it is
        no size, as the legend draws it."""
        if text is None:
            return float(default_rs)
        try:
            return T.resolve_size(str(text), kind,
                                  float(default_rs) * T.PT_PER_RS,
                                  short_in) / T.PT_PER_RS
        except (ValueError, TypeError):
            return T.size_medium_pt(kind) / T.PT_PER_RS

    # The keys, by twoway's plot number: (number, lines, key width).
    try:
        gvl = _dash_graph_varlabels(plots)
    except Exception:  # noqa: BLE001 -- no shared labels read
        gvl = None
    try:
        sidx = _dash_plot_style_indices(plots, _dash_pcycle(go))
    except Exception:  # noqa: BLE001 -- the plots' own order
        sidx = list(range(len(plots)))
    symx = rs_of(_dash_legend_arg(calls, ("symxsize",)), "gap",
                 getattr(sch, "legend_key_xsize", 13.0))
    sizes = list(getattr(sch, "p_marker_sizes", None) or ()) or [5.8667]
    keys, n = [], 1
    for i, p in enumerate(plots):
        ptype = (str(p.get("type", "") or "").strip().lower()
                 if isinstance(p, dict) else "")
        if ptype in _DASH_CI_TYPES:
            ser = _dash_layer_series(p, vl, lvl, gvl)
            cnt = _dash_ci_plot_count(p)
            for j, s in enumerate(ser[:cnt]):
                keys.append((n + j, [s[0]], symx))
            n += cnt
            continue
        k = _dash_numkeys(p)
        if ptype in _DASH_CONTOUR_TYPES:
            n += k
            continue
        kw = symx
        if ptype in _DASH_MARKER_KEY_TYPES:
            o = p.get("options") if isinstance(p.get("options"), dict) \
                else {}
            j = sidx[i] if i < len(sidx) else i
            base = (float(sizes[min(max(0, int(j)), len(sizes) - 1)])
                    / (T.PT_PER_RS * T.PX_PER_PT))
            kw = rs_of(o.get("msize") or None, "marker", base)
        text = _dash_legend_key(p, vl, gvl)
        for j in range(k):
            keys.append((n + j, [text], kw))
        n += k
    if not ("on" in words or len(keys) >= 2):
        return 0.0, 0.0
    texts = {num: lines for num, lines, _kw in keys}
    for name, arg, *_ in calls:
        if name != "label":
            continue
        lm = _DASH_LEGEND_LABEL_RE.fullmatch(arg)
        if lm and int(lm.group(1)) in texts:
            texts[int(lm.group(1))] = (_textbox_lines(lm.group(2))
                                       if lm.group(2) is not None else [""])
    order = None
    for name, arg, *_ in calls:
        if name == "order":
            order = arg
    entries = _dash_parse_legend_order(order)
    for num, lines in entries:
        if num != "-" and num in texts and lines:
            texts[num] = list(lines)
    width = {num: kw for num, _lines, kw in keys}
    if entries:
        seq = [(list(lines), 0.0) if num == "-" else (texts[num], width[num])
               for num, lines in entries
               if (num == "-" and lines) or num in texts]
    else:
        seq = [(texts[num], kw) for num, _lines, kw in keys]
    for name, arg, *_ in calls:
        if name != "lastlabel":
            continue
        lm = _DASH_LEGEND_LABEL_RE.fullmatch(arg)
        if lm and lm.group(2) is not None \
                and 0 <= int(lm.group(1)) - 1 < len(seq):
            at = int(lm.group(1)) - 1
            seq[at] = (_textbox_lines(lm.group(2)), seq[at][1])
    if not seq:
        return 0.0, 0.0
    ncols = nums["cols"]
    if not side:
        nrows = nums["rows"]
        if nrows is None or nrows < 1:
            ncols = ncols or getattr(sch, "legend_cols", None) or 2
            nrows = math.ceil(len(seq) / max(1.0, ncols))
        nrows = int(min(nrows, 100))
        ky = float(getattr(sch, "legend_key_ysize", 3.4722) or 3.4722)
        gap = float(getattr(sch, "legend_row_gap", 1.3888) or 1.3888)
        return 0.0, _DASH_LEGEND_ROOM_RS + nrows * ky + (nrows - 1) * gap
    if ncols is None or ncols < 1:
        if nums["rows"] is not None and nums["rows"] >= 1:
            ncols = math.ceil(len(seq) / nums["rows"])
        else:
            ncols = getattr(sch, "legend_cols", None) or 2
    ncols = int(max(1, min(ncols, 100)))
    nrows = max(1, math.ceil(len(seq) / ncols))
    colfirst = (("colfirst" in words or bool(getattr(
        sch, "legend_col_first", False))) and "nocolfirst" not in words)
    stacked = "stacked" in words and "nostacked" not in words
    try:
        ts = (T.css_to_pt(sch.key_label_font_size) or 10.0) / T.PT_PER_RS
    except Exception:  # noqa: BLE001 -- s2color's medsmall
        ts = 3.4722
    ts = rs_of(_dash_legend_arg(calls, ("size",)), "text", ts)
    kgap = rs_of(_dash_legend_arg(calls, ("keygap",)), "gap",
                 getattr(sch, "legend_key_gap", 2.0833))
    cgap = rs_of(_dash_legend_arg(calls, ("colgap",)), "gap",
                 getattr(sch, "legend_col_gap", 4.8611))
    track = {}
    for at, (lines, kw) in enumerate(seq):
        c = at // nrows if colfirst else at % ncols
        tw = max([_dash_tw_text_em(t) for t in lines] or [0.0]) * ts
        kc, tc = track.get(c, (0.0, 0.0))
        track[c] = (max(kc, float(kw)), max(tc, tw))
    cols = sum(max(kc, tc) if stacked else kc + kgap + tc
               for kc, tc in track.values())
    return (_DASH_LEGEND_ROOM_RS + cols + (ncols - 1) * cgap), 0.0


#: clegend()'s sub-options dash places on the colour key (WP-31 C8b,
#: clegend_option.sthlp): full name -> shortest spelling, twoway's, as in
#: dash_parse.mata's _dash_so_rows("clegend") (BUGS.md, 27nov2026: region,
#: bmargin, bplacement, subtitle and caption were read in full only, where
#: twoway takes reg, bm, bplace, sub and cap).
_DASH_CLEGEND_SUBOPTS = {"position": "pos", "ring": "ring",
                         "width": "width", "height": "height",
                         "title": "ti", "off": "off", "on": "on",
                         # WP-42 CV-15: drawn on the key cell.
                         "altaxis": "altaxis", "region": "reg",
                         "bmargin": "bm", "bplacement": "bplace",
                         "subtitle": "sub", "note": "note",
                         "caption": "cap"}


def _dash_clegend_opts(text):
    """clegend()'s sub-options as a dict (WP-31 C8b): ``position`` and
    ``ring`` (int or None), ``width``/``height`` (the size text or None),
    ``title`` (the text, its quotes off, or None), ``off``/``on`` (bool)
    and ``other``: the typed names of every other sub-option, which the
    caller names once.  A sub-option is read at any spelling from its
    shortest to its full name, as twoway reads it."""
    out = {"position": None, "ring": None, "width": None, "height": None,
           "title": None, "off": False, "on": False, "altaxis": False,
           "region": None, "bmargin": None, "bplacement": None,
           "subtitle": None, "note": None, "caption": None, "other": []}
    for tok in _dash_by_tokens(str(text or "").strip()):
        nm, arg = tok, None
        if "(" in tok:
            nm, arg = tok.split("(", 1)
            arg = arg[:-1] if arg.endswith(")") else arg
        nm = nm.strip()
        full = next((f for f, m in _DASH_CLEGEND_SUBOPTS.items()
                     if f.startswith(nm) and nm.startswith(m)), None)
        if full is None or (arg is None) != (full in ("off", "on",
                                                      "altaxis")):
            out["other"].append(nm)
            continue
        if full in ("off", "on", "altaxis"):
            out[full] = True
        elif full in ("position", "ring"):
            try:
                out[full] = int(float(arg.strip()))
            except ValueError:
                out["other"].append(nm)
            # WP-49 LT-25: a number clockdir does not read (13, 4.5) gets
            # twoway's note, twice (lt25 C_pbog).
            if full == "position" and out[full] is not None and \
                    arg.strip() not in [str(c) for c in range(13)]:
                _dash_style_note("clegend(position)", arg.strip(),
                                 "clock position", cls="clockdir", times=2)
        elif full in ("title", "subtitle", "note", "caption"):
            out[full] = _dash_unquoted(arg.strip())
        else:
            out[full] = arg.strip()
    return out


#: legend(): _fr_legend_parse_and_log.ado (1.0.5) :20-23 (stage 1),
#: :136 region (2), ParseLogOpts :197-212 (3), _fr_tbstyle (4, :221), the
#: titles of graph_g.class:282-301 (5), LABel :350/:365 (6), LASTLABel
#: :374/:389 (7); every stage passes its rest on, FAKE (:159) names it.
_DASH_LEGEND_SUBOPT_TABLE = (
    _dash_so_stage(1, True, (
        ("position", "pos", "a"), ("ring", "ring", "a"),
        ("style", "sty", "a"), ("order", "order", "a"),
        ("showindex", "showindex", "w"), ("nospan", "nospan", "w"),
        ("span", "span", "w")))
    + _dash_so_stage(2, True, (("region", "reg", "r"),))
    + _dash_so_stage(3, True, (
        ("nodrawview", "nodrawv", "w"), ("drawview", "drawv", "w"),
        ("all", "all", "w"), ("styleonly", "styleonly", "w"),
        ("holes", "hol", "a", "NL"), ("textwidth", "textw", "a"),
        ("xoffset", "xoffset", "a", "R"), ("yoffset", "yoffset", "a", "R"),
        ("style", "sty", "a"), ("rows", "r", "a", "N1"),
        ("nocolfirst", "nocolf", "w"), ("colfirst", "colf", "w"),
        ("cols", "c", "a", "N1"), ("notextfirst", "notextf", "w"),
        ("textfirst", "textf", "w"), ("nostacked", "nostac", "w"),
        ("stacked", "stac", "w"), ("rowgap", "rowg", "a"),
        ("colgap", "colg", "a"), ("keygap", "keyg", "a"),
        ("symplacement", "symp", "a"), ("symxsize", "symx", "a"),
        ("symysize", "symy", "a"), ("noforcesize", "noforces", "w"),
        ("forcesize", "forces", "w"), ("bmargin", "bm", "a"),
        ("bplacement", "bplace", "a"), ("nobexpand", "nobex", "w"),
        ("bexpand", "bex", "w"), ("width", "width", "a"),
        ("height", "height", "a"), ("nodraw", "nodraw", "w"),
        ("draw", "draw", "w"), ("on", "on", "w"), ("off", "off", "w")))
    + _dash_so_stage(4, True, _DASH_TBSTYLE_ROWS)
    # The edge titles r1title() .. b2title() are not legend() options:
    # twoway refuses each, "option t1title() not allowed", r(198)
    # (measured, legend_title_truth.json edge_*; WP-43 LT-13), so they
    # are in no stage and the parser refuses them with twoway's words.
    + _dash_so_stage(5, True, (
        ("note", "note", "r"), ("caption", "cap", "r"),
        ("subtitle", "sub", "r"), ("title", "t", "r")))
    + _dash_so_stage(6, True, (("label", "lab", "r"),))
    + _dash_so_stage(7, True, (("lastlabel", "lastlab", "r"),)))


#: legend() sub-options _dash_apply_legend honours.  WP-31 D4 added the
#: key geometry, holes, colfirst, the box and its text; span, forcesize,
#: their no-forms and nobexpand are taken in silence (a side-panel legend
#: spans its side, a forced key is drawn at symxsize() x symysize()).
#: bexpand is named (WP-43 LT-7, ruling D72): twoway widens the legend
#: to the plot region, which is known only at layout (ruling D69).
#: textfirst, stacked, symplacement(), colgap(), and the legend's own
#: subtitle(), note() and caption() stay named: Bokeh's legend item is the
#: key then its text in one row, with no property to swap or stack them.
# WP-43 LT-5: drawn as twoway draws them.
# WP-43 LT-3: the key texts' textbox options (_dash_legend_key_text).
# WP-43 LT-6: the layout sub-options (_dash_legend_layout).
# WP-43 LT-21: textfirst and stacked (_dash_legend_key_order),
# symplacement() (_dash_legend_key_boxes).  The legend's own note()
# and caption() are named, not drawn (ruling D70).
_DASH_LEGEND_SUBOPTS = frozenset({
    # BEGIN table _DASH_LEGEND_SUBOPTS (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "on", "off", "position", "ring", "order", "label", "lastlabel", "cols",
    "rows", "size", "holes", "colfirst", "nocolfirst", "title", "region",
    "bplacement", "span", "nospan", "symxsize", "symysize", "keygap", "rowgap",
    "textwidth", "forcesize", "noforcesize", "nobox", "box", "color", "bmargin",
    "nobexpand", "colgap", "subtitle", "all", "draw", "nodraw", "justification",
    "alignment", "margin", "linegap", "tstyle", "bcolor", "fcolor", "bfcolor",
    "lcolor", "lwidth", "lpattern", "style", "width", "height", "xoffset",
    "yoffset", "showindex", "textfirst", "notextfirst", "stacked", "nostacked",
    "symplacement",
    # END table _DASH_LEGEND_SUBOPTS
})

#: legend(label(# text)): the key's number, then its text, read by
#: _textbox_lines.  The number is bounded so no label can make int() read
#: thousands of digits; the text is everything after the blank that follows
#: it, so bare words keep the blank twoway keeps (" Foreign cars").  A
#: number with no text (label(1)) matches with no text group: twoway draws
#: that key's symbol with no text (WP-31 D4).
_DASH_LEGEND_LABEL_RE = re.compile(r"\s*\+?(\d{1,6})(\s.*)?", re.S)


def _dash_legend_unsupported(legend_opt):
    """The legend() tokens dash has no reading for, as the user wrote them:
    those twoway's table gives no name (capitals, refused spellings) and
    those it names but dash does not draw."""
    toks = _dash_by_tokens(str(legend_opt or "").strip())
    names, _ = _dash_subopt_resolve([toks], _DASH_LEGEND_SUBOPT_TABLE)
    return [t for t, nm in zip(toks, names[0] if names else [])
            if nm is None or nm not in _DASH_LEGEND_SUBOPTS]


def _dash_legend_ring(text):
    """The ring ``legend(ring())`` names (WP-43 LT-9), or None (the
    scheme's ring, after twoway's notes).  twoway's legend reads a
    lowercase abbreviation of inside (0) or outside (1), at least one
    letter, any real, and draws a ring at or below 0 inside the plot
    region (title_box_truth.json leg_ring_w_<w>, leg_ring_neg); the word
    is read by gridringstyle's table (``_dash_ring_value(..., legend=True)``,
    WP-45 ST-4)."""
    v = _dash_ring_value(text, {}, legend=True)
    if v is None:
        return None
    return max(0.0, v)

def _dash_clegend_px(rs):
    """WP-42 sil:SD-4: a colour key's thickness in px from the scheme's
    ``gsize clegend_width`` in relative units: 2.88 pt a unit at the 4-inch
    reference, 4/3 px a pt, and 0.9 of it, as twoway draws the key's band
    (measured, colorvar_steps_truth.json: huge's 200 SVG units draw a key
    179.56 to 181.16 wide on a 5.5-inch graph, 23.9 px at 96 dpi; small's
    80 draw 70.78; stcolor's 225 draw 204.54).  At least 1."""
    try:
        v = float(rs) * OptionTranslator.PT_PER_RS * 4.0 / 3.0 * 0.9
    except (TypeError, ValueError):
        return 1
    if not math.isfinite(v):
        return 1
    return max(1, int(round(v)))


def _dash_clegend_size(bar, scheme):
    """Size a colour key's *bar* from *scheme*'s ``clegend_width`` (its
    thickness) and, when not zero, ``clegend_height`` (its length); a
    scheme object without them gives s2color's huge and zero.
    clegend(width()) and clegend(height()) are applied after this and win
    (``GlyphMapper._colorvar_key_place``)."""
    bar.width = _dash_clegend_px(getattr(scheme, "clegend_width_rs", 6.9444))
    h = getattr(scheme, "clegend_height_rs", 0.0) or 0.0
    if h > 0:
        bar.height = _dash_clegend_px(h)

#: Plot types that produce TWO keys from one layer: the band and the line.
#: Measured: ``twoway lfitci mpg weight`` has keys ["95% CI", "Fitted values"].
_DASH_CI_TYPES = frozenset({
    # BEGIN table _DASH_CI_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "lfitci", "qfitci", "lpolyci", "fpfitci",
    # END table _DASH_CI_TYPES
})


def _dash_plot_style_indices(plots, pcycle=None):
    """The zero-based p# index each layer of *plots* draws in, as twoway
    numbers them.

    twoway numbers pstyles by drawn plot, and a ci fit draws two: its band
    (pstyle ci) and then its line, which twoway_lfitci_parse.class gives
    ``seriesid(`seriesid'-1)`` -- a seriesid of 0 drawing as p1.  So a
    layer that is plot n draws in p((n-1) mod 15 + 1), and a ci layer whose
    line is plot n in that less one, p1 where it is 0 (measured 24sep2026:
    ``lfitci || lfitci || lfit`` draws p1, p3 and p5; 14 scatters then
    lfitci draw its line in p1; test/fixtures/ci_plot_index_truth.json).
    dash gave each layer its layer index.  Anything that is not a dict
    with a ci type counts as one plot, and the pass is linear.  A ci fit
    with nofit draws its band alone, one plot in its own place in the cycle
    (``_dash_ci_plot_count``; WP-34 PIC-3: ``(lfitci, nofit) (scatter)
    (lfit)`` draws the scatter p2 and the lfit p3).

    A layer whose ``p()``, else ``pstyle()``, is exactly ``p1``-``p15``
    (or ``p1arrow``-``p15arrow``) draws in that p# instead, and only it: the plots after it keep their
    numbers (WP-30 P1.14a; measured 03oct2026: ``(scatter, pstyle(p3))
    (scatter)`` draws p3 then p2).

    *pcycle* (pcycle(#), ``_dash_pcycle``) is the number of p styles
    before p1 recurs, 15 when None (WP-31 C8b; twowaygraph_g.class:474;
    ``scatter mpg trunk turn weight, pcycle(2)`` draws p1 p2 p1,
    colorvar_options_truth.json P01).
    """
    cyc = pcycle if isinstance(pcycle, int) and 1 <= pcycle <= 15 else 15
    if isinstance(pcycle, float) and math.isfinite(pcycle) and pcycle > 0 \
            and pcycle != int(pcycle):
        # WP-31 C8d: a fraction -- p(mod(serid - 1, #) + 1), whole for
        # every series once dash.ado has let it through; a p# past the
        # scheme's 15 is drawn as p1, as twoway draws its "pstyle p16 not
        # found" (pcycle_fraction_truth.json n16_15p5).
        cyc = pcycle

    def _p(k):
        i = int(round(k % cyc))
        return i if i < 15 else 0
    out = []
    n = 0                                   # plots drawn before this layer
    for plot in (plots or ()):
        is_ci = _dash_ci_plot_count(plot) == 2
        if is_ci:
            line_series = _p(n + 1) + 1     # the line is plot n + 2
            out.append(max(line_series - 1, 1) - 1)
            n += 2
        else:
            out.append(_p(n))
            n += 1
        _o = plot.get("options") if isinstance(plot, dict) else None
        if isinstance(_o, dict):
            for _k in ("p", "pstyle"):
                _v = str(_o.get(_k, "") or "").strip()
                if _v:
                    # (p#arrow, an arrow plot's own style name, is p#.)
                    _m = re.fullmatch(r"p([1-9]|1[0-5])(?:arrow)?", _v)
                    if _m is not None:
                        out[-1] = int(_m.group(1)) - 1
                    break
    return out


def _dash_varlabel_words(raw):
    """The strings of one yvarlabel()/xvarlabel() value as dash.ado writes
    it, quotes and all (``_dash_varlabel_tail``): a plain or compound
    quoted string is its content (``""`` an empty string), a bare word
    itself; blanks separate.  Anything that is not a string gives ``[]``
    (WP-47 MS-2: lifted out of :func:`_dash_layer_series` so
    :func:`_dash_graph_varlabels` reads the strings the same way)."""
    if not isinstance(raw, str):
        return []
    out, i, n = [], 0, len(raw)
    while i < n:
        if raw[i] in " \t":
            i += 1
        elif raw.startswith('`"', i):
            depth, j = 0, i
            while j < n:
                if raw.startswith('`"', j):
                    depth, j = depth + 1, j + 2
                elif raw.startswith('"\'', j):
                    depth, j = depth - 1, j + 2
                    if depth == 0:
                        break
                else:
                    j += 1
            out.append(raw[i + 2:j - 2] if depth == 0 else raw[i + 2:])
            i = j
        elif raw[i] == '"':
            j = raw.find('"', i + 1)
            j = n if j < 0 else j
            out.append(raw[i + 1:j])
            i = j + 1
        else:
            j = i
            while j < n and raw[j] not in " \t":
                j += 1
            out.append(raw[i:j])
            i = j
    return out


def _dash_varlabel_group(plot):
    """``(qualifier column, if, in)`` of *plot*: the rows it is drawn from,
    by which twoway shares a variable's yvarlabel()/xvarlabel() between
    plots (WP-47 MS-3).  Anything that is not a dict is ``("", "", "")``."""
    if not isinstance(plot, dict):
        return ("", "", "")
    return tuple(str(plot.get(k, "") or "").strip()
                 for k in ("qual_col", "if_expr", "in_expr"))


#: The plot types whose yvarlabel()/xvarlabel() relabel a variable in every
#: plot (WP-47 MS-3): those titled by their own variables.  A fit's,
#: kdensity's or histogram's y is a variable twoway makes, and an
#: immediate or function plot has none.
_DASH_VARLABEL_OWN_TYPES = frozenset({
    # BEGIN table _DASH_VARLABEL_OWN_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "scatteri", "pci", "pcarrowi", "function",
    # END table _DASH_VARLABEL_OWN_TYPES
})


def _dash_graph_varlabels(plots):
    """``{group: {"y": {var: text}, "x": {var: text}}}``: the label each
    variable carries in the plots drawn from the same rows (*group* is
    :func:`_dash_varlabel_group`'s), as twoway relabels a variable in
    every such plot -- the last yvarlabel()/xvarlabel() given for it wins
    (WP-47 MS-3, MS-4; varlabel_mlabel_truth.json varlabel.graph_last and
    graph_two key B, B; graph_ifin, plots of other if, keys
    "Mileage (mpg)", B).  Each plot's k-th yvarlabel() string labels its
    k-th y variable (a data layer's ``yvar``; a range layer's ``yvar1``,
    ``yvar2``; a pc layer's ``y1var``, ``y2var``; a rangept layer's three),
    its first xvarlabel() string its ``xvar`` (``x1var``).  Fits,
    kdensity, histogram, the immediates and function keep their own
    strings (graph_fit1 keys A, "Fitted values"; graph_fit2 Q,
    "Mileage (mpg)").  Total: anything that is not a dict, or whose
    options are not one, is skipped; it never raises."""
    out = {}
    for plot in plots or ():
        if not isinstance(plot, dict):
            continue
        opts = plot.get("options")
        if not isinstance(opts, dict):
            continue
        g = out.setdefault(_dash_varlabel_group(plot), {"y": {}, "x": {}})
        ptype = str(plot.get("type", "") or "").strip().lower()
        if (ptype in _DASH_UNIVARIATE_TYPES or ptype in _DASH_FIT_TYPES
                or ptype in _DASH_CI_TYPES
                or ptype in _DASH_VARLABEL_OWN_TYPES):
            continue
        if ptype in _DASH_RANGE_TYPES:
            ys, xk = ("yvar1", "yvar2"), "xvar"
        elif ptype in _DASH_RANGEPT_TYPES:
            ys, xk = ("yvar1", "yvar2", "yvar"), "xvar"
        elif ptype in _DASH_PC_TYPES:
            ys, xk = ("y1var", "y2var"), "x1var"
        else:
            ys, xk = ("yvar",), "xvar"
        yw = _dash_varlabel_words(opts.get("yvarlabel"))
        for k, key in enumerate(ys):
            v = plot.get(key)
            if k < len(yw) and isinstance(v, str) and v:
                g["y"][v] = yw[k]
        xw = _dash_varlabel_words(opts.get("xvarlabel"))
        v = plot.get(xk)
        if xw and isinstance(v, str) and v:
            g["x"][v] = xw[0]
    return out


def _dash_layer_series(plot, var_labels=None, default_level=None,
                       graph_vl=None):
    """``[(y_label, x_label), ...]``: one pair per series twoway draws for
    *plot* -- two for a ci fit, its band first, and its band alone under
    nofit -- in twoway's own text
    (WP-30 P1.16; test/fixtures/series_label_truth.json, measured by
    scripts/extract_series_label_truth.do).

    A data layer is ``(L(y), L(x))`` with ``L`` the variable's label, or its
    name when it has none (:func:`_dash_var_label`); a range layer joins its
    boundaries ``L(y1)/L(y2)`` (one label when they are the same) and a pc
    layer both its y and its x pairs; scatteri is ``("y", "x")``, pci and
    pcarrowi ``("y/yb", "x/xb")``; a function its Stata name before ``=``,
    else ``y``, over ``x`` -- each of these fixed texts replaced by the
    layer's yvarlabel()/xvarlabel() strings (WP-47 MS-2); lowess ``lowess <y name> <x name>``, fpfit
    ``Predicted <y name>``, lpoly ``lpoly smooth: L(y)`` over ``lpoly
    smoothing grid``, lfit and qfit ``Fitted values``, mband ``Median
    bands`` and mspline ``Median spline``; a ci band ``<level>% CI``;
    histogram its scale word and kdensity ``kdensity <name>`` over ``x``.

    *graph_vl* is :func:`_dash_graph_varlabels` of the figure's plots:
    a variable's label from the last plot of the same rows that gave one
    stands in for its own strings (WP-47 MS-3).

    The text is raw: never escaped or translated (the sink finishes it).
    Total: a plot that is not a dict gives ``[("", "")]``; options or
    labels that are not dicts count as empty.
    """
    if not isinstance(plot, dict):
        return [("", "")]
    vl = var_labels if isinstance(var_labels, dict) else {}
    opts = plot.get("options")
    opts = opts if isinstance(opts, dict) else {}
    ptype = str(plot.get("type", "") or "").strip().lower()
    if ptype in getattr(GlyphMapper, "_SHAPE_ROWS", ()):
        # WP-52 GB-3: a graph family's layer titles its value axis alone.
        return _dash_family_series(plot)
    # WP-46 RH-3: a range source drawn as a yx type (dash.ado's
    # options.recast_hi, its second bound) is titled and keyed as its
    # range type is, by both bounds (twoway's y2xview_g dimtitle;
    # recast_truth.json RB-01, RB-02: "y/y2").
    _rfrom = str(plot.get("recast_from", "") or "").strip().lower()
    _rhi = str(opts.get("recast_hi", "") or "").strip()
    if _rhi and _rfrom in _DASH_RANGE_TYPES and plot.get("yvar"):
        q = dict(plot, type=_rfrom, yvar1=plot.get("yvar"), yvar2=_rhi)
        q.pop("recast_from", None)
        return _dash_layer_series(q, var_labels, default_level, graph_vl)

    def L(name):
        return _dash_var_label(vl, name) if name not in (None, "") else ""

    # yvarlabel() and xvarlabel() (WP-31 D8; advanced_options.sthlp): the
    # strings twoway takes for the variables' labels.  The record carries
    # its strings as typed, from its own y on (dash.ado
    # _dash_varlabel_tail): the k-th is the plot's k-th y variable within
    # each series -- a range layer's two boundaries, a ci fit's band and
    # line both from the first (measured,
    # test/fixtures/varlabel_mlabel_truth.json varlabel.range_two
    # "Band/Top", varlabel.fitci "Q/95% CI" and "Q", varlabel.fit "Q").
    # WP-47 MS-3: a quoted "" is a string -- in yvarlabel() the variable's
    # name (varlabel.y_empty titles and keys "mpg"), in xvarlabel() an
    # empty label (varlabel.x_empty draws no x title) -- and a variable
    # takes the label the last plot of the same rows gave it
    # (_dash_graph_varlabels; varlabel.graph_two keys B, B).
    _yvl = _dash_varlabel_words(opts.get("yvarlabel"))
    _xvl = _dash_varlabel_words(opts.get("xvarlabel"))
    _gvl = ((graph_vl or {}).get(_dash_varlabel_group(plot))
            if isinstance(graph_vl, dict) else None)
    _gy = _gvl.get("y", {}) if isinstance(_gvl, dict) else {}
    _gx = _gvl.get("x", {}) if isinstance(_gvl, dict) else {}

    def Ly(name, k=0):
        has = name not in (None, "")
        v = _gy.get(name) if has else None
        if v is None and k < len(_yvl):
            v = _yvl[k]
        if v is None:
            return L(name)
        return v if v != "" else (str(name) if has else "")

    def Lx(name):
        v = _gx.get(name) if name not in (None, "") else None
        if v is None and _xvl:
            v = _xvl[0]
        return L(name) if v is None else v

    def name(key):
        v = plot.get(key, "")
        return "" if v in (None, "") else str(v)

    def pair(a, b, y=True):
        la, lb = ((Ly(plot.get(a), 0), Ly(plot.get(b), 1)) if y
                  else (Lx(plot.get(a)), L(plot.get(b))))
        if not lb or lb == la:
            return la
        if not la:
            return lb
        return la + "/" + lb

    # WP-47 MS-2 (with TR-6): the types with a fixed text take the
    # strings too -- the string replaces the whole text, histogram's y
    # joins it to its scale word and pci's x keeps "/xb" on a second line
    # (varlabel_mlabel_truth.json varlabel.scatteri, function,
    # function_key "y=x", kdensity "D"/"M", histogram "D/Density"/"M",
    # histfreq "D/Frequency", pci and pcarrowi "Q/R" over "S" "/xb").
    def Oy(default, k=0):
        return _yvl[k] if k < len(_yvl) else default

    def Ox(default):
        return _xvl[0] if _xvl else default

    if ptype in _DASH_UNIVARIATE_TYPES:
        var = plot.get("var", "") or plot.get("yvar", "")
        if ptype == "kdensity":
            return [(Oy(("kdensity %s" % var) if var else "kdensity"),
                     Ox("x"))]
        _scale = _DASH_HIST_YTITLES[_dash_histogram_ymode(opts)]
        # WP-47 DG-7: an emptied histogram's x is "x" unless an
        # xvarlabel() names it (varlabel_mlabel_truth.json empty.hist,
        # empty.hist_xvl "M").
        return [((_yvl[0] + "/" + _scale) if _yvl else _scale,
                 Ox("x") if plot.get("_dash_empty") else Lx(var))]
    if ptype in _DASH_RANGE_TYPES:
        return [(pair("yvar1", "yvar2"), Lx(plot.get("xvar")))]
    if ptype in _DASH_RANGEPT_TYPES:
        # WP-31 B1: twoway's y3xview_g.dimtitle -- L(y1), then L(y2) and
        # L(y3) joined with "/" unless all three are the same.
        l1, l2, l3 = (Ly(plot.get(k), i)
                      for i, k in enumerate(("yvar1", "yvar2", "yvar")))
        if l1 != l2 or l1 != l3:
            l1 = "/".join([l1] + [v for v in (l2, l3) if v])
        return [(l1, Lx(plot.get("xvar")))]
    if ptype in _DASH_PC_TYPES:
        return [(pair("y1var", "y2var"), pair("x1var", "x2var", False))]
    if ptype == "scatteri":
        return [(Oy("y"), Ox("x"))]
    if ptype in ("pci", "pcarrowi"):
        _a, _b = Oy("y", 0), Oy("yb", 1)
        _y = _a if _a == _b else "/".join(t for t in (_a, _b) if t)
        return [(_y, ("%s\n/xb" % _xvl[0]) if _xvl else "x/xb")]
    if ptype == "function":
        return [(Oy(_dash_function_yname(plot.get("yname"))), Ox("x"))]
    if ptype in _DASH_FIT_TYPES or ptype in _DASH_CI_TYPES:
        yv, xv = name("yvar"), name("xvar")
        if ptype == "lowess":
            line = " ".join(["lowess"] + [n for n in (yv, xv) if n])
        elif ptype in ("fpfit", "fpfitci"):
            line = ("Predicted " + yv) if yv else "Predicted"
        elif ptype in ("lpoly", "lpolyci"):
            ly = L(yv)
            line = ("lpoly smooth: " + ly) if ly else "lpoly smooth:"
        elif ptype in ("mband", "mspline") and str(
                opts.get("noback", "") or "").strip():
            # WP-47 basic:PT-11: noback keeps the y's own label, as twoway
            # titles mspline and mband under it (noted_drawn_truth.json
            # NB01, NB02: "Mileage (mpg)" for "Median spline").
            line = L(yv) or yv
        else:
            line = _DASH_FIT_KEYS.get(ptype, "Fitted values")
        if plot.get("_dash_empty") and ptype in (
                # BEGIN table types.linear_fit (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
                "lfit", "qfit", "lfitci", "qfitci",
                # END table types.linear_fit
                ):
            # WP-47 DG-7: twoway leaves the variable it makes for a fit
            # with no row unlabelled, so the line is the y's name
            # (varlabel_mlabel_truth.json empty.lfit "mpg"; a yvarlabel()
            # still names it, empty.lfit_vl "Q").
            line = yv
        x = ("lpoly smoothing grid" if ptype in ("lpoly", "lpolyci")
             else Lx(xv))
        band = None
        if ptype in _DASH_CI_TYPES:
            lvl = _resolve_level(opts, _DEFAULT_LEVEL if default_level is None
                                 else default_level, ptype)
            band = f"{lvl:g}% CI"
        if _yvl:
            # The fit's y is its first string; the band's lower boundary
            # too, joined to the upper's "<level>% CI" (varlabel.fitci).
            line = _yvl[0]
            if band is not None and _yvl[0] and _yvl[0] != band:
                band = _yvl[0] + "/" + band
        if band is not None and str(opts.get("nofit", "") or "").strip():
            # S3 batch 2: under nofit twoway draws the band alone, one
            # series, so the axis is titled by it, with rows or without
            # (varlabel_mlabel_truth.json nofit.*, empty.lfitci_nofit:
            # "95% CI", "Q/95% CI" under yvarlabel("Q")).
            return [(band, x)]
        if band is not None:
            return [(band, x), (line, x)]
        return [(line, x)]
    return [(Ly(plot.get("yvar")), Lx(plot.get("xvar")))]


def _dash_legend_key(plot, var_labels=None, graph_vl=None):
    """The legend key twoway writes for one plot layer: the y label of the
    last series it draws (:func:`_dash_layer_series`) -- twoway's per-type
    text, the line's for a ci fit.  A layer with no text (a hand-written
    spec with no variable) is keyed by its type.

    Args:
        plot:       One plot spec.
        var_labels: ``{varname: label}``.
        graph_vl:   :func:`_dash_graph_varlabels` of the figure's plots.

    Returns:
        The key text.
    """
    series = _dash_layer_series(plot, var_labels, graph_vl=graph_vl)
    text = series[-1][0] if series else ""
    ptype = (str(plot.get("type", "")).lower() if isinstance(plot, dict)
             else "")
    # WP-43 RH-13: a turned kdensity or function is keyed by its grid's
    # name, x, as twoway's parse classes swap the varlist under yxswitch;
    # a recast() one keeps its name (legend_keys_truth.json hz_kdensity,
    # hz_function: "x"; hz_kd_area, hz_kd_bar: "kdensity mpg").
    _o = (plot.get("options") if isinstance(plot, dict)
          and isinstance(plot.get("options"), dict) else {})
    if (ptype in ("kdensity", "function") and series
            and _dash_is_horizontal(plot)
            and not str(_o.get("recast", "") or "").strip()):
        text = series[-1][1] or text
    return text or ptype

def _dash_legend_keys(plot_renderers, var_labels=None, default_level=None):
    """``[(number, key_text, [renderer, ...]), ...]`` for one figure's
    layers, numbered as twoway numbers its plots.

    ``n`` starts at 1.  A ci layer (``_DASH_CI_TYPES``) is two plots, its
    band ``n`` ("``lvl``% CI") and its line ``n + 1`` (the fit's own text), as
    ``_dash_plot_style_indices`` numbers them, and one under nofit, its band
    ``n`` (``_dash_ci_plot_count``, WP-34 PIC-3); any other layer is plot
    ``n``.  A layer whose renderers are empty or all swatches has no key but
    still consumes its number, so ``order()`` names the same key twoway's
    does (GAPS2 B5).

    Args:
        plot_renderers: ``[(plot_spec, [renderer, ...]), ...]`` in draw order.
        var_labels:     ``{varname: label}``.
        default_level:  The dashboard's ``level()``, for a CI band's key.

    Returns:
        ``(number, text, renderers)`` triples, in number order.
    """
    out = []
    n = 1
    # WP-47 MS-3: a variable relabelled in one plot is relabelled in every
    # plot of the same rows.
    gvl = _dash_graph_varlabels([p for p, _ in plot_renderers])
    for plot, rends in plot_renderers:
        # WP-52 GB-3: a graph family's layer keys each of its series, by
        # the layer and the series' swatch (_dash_gbar_legend).
        _fam = next((r for r in rends
                     if getattr(r, "_dash_shape_keys", None)), None)
        if _fam is not None:
            for j, (text, swatch) in enumerate(_fam._dash_shape_keys):
                out.append((n + j, text, [swatch]))
            n += len(_fam._dash_shape_keys)
            continue
        # WP-34 PIC-1: a layer with key glyphs (an area's outlined swatch)
        # is keyed by them alone.
        keyed = [r for r in rends if getattr(r, "_dash_key_glyph", False)]
        # WP-31 B5b: twoway keys dot's marker, not its rows of dots.
        # WP-46 RH-3: nor a recast range layer's invisible second bound.
        rends = [r for r in rends if not _dash_is_swatch(r)
                 and "dash_dots" not in (getattr(r, "tags", None) or ())
                 and "dash_bound_extent" not in (getattr(r, "tags", None)
                                                 or ())]
        # WP-42 CV-7: a colorvar() renderer is keyed by its proxy, in the
        # series colour (GlyphMapper._colorvar_key_proxy).
        _kr = []
        for r in rends:
            r = getattr(r, "_dash_key_proxy", None) or r
            if not any(r is x for x in _kr):
                _kr.append(r)
        rends = _kr
        ptype = str(plot.get("type", "")).lower()
        if ptype in _DASH_CI_TYPES:
            if rends:
                # The band is added alongside the line; Stata keys them
                # separately, and the band's key carries the level.
                ser = _dash_layer_series(plot, var_labels, default_level,
                                         gvl)
                # A band drawn as another type by ciplot() is marked so;
                # a line hidden by nofit takes no key (WP-31 C4).
                # A fitplot(area) fit's fill carries its outline ring and
                # no _dash_ci_band: it is the fit, not the band (WP-34
                # PIC-1).
                band = [r for r in rends
                        if getattr(r, "_dash_ci_band", False)
                        or (type(getattr(r, "glyph", None)).__name__
                            in ("VArea", "Band", "Patch")
                            and getattr(r, "_dash_area_ring", None) is None)]
                # WP-47 basic:PT-4: a band drawn as bars keys its outline
                # (the bars' outline-only companion) with it.
                band += [r for r in rends if r not in band and any(
                    getattr(r, "_dash_outline_of", None) is b for b in band)]
                line = [r for r in rends if r not in band
                        and not getattr(r, "_dash_nofit", False)]
                bkey = [k for k in keyed if getattr(k, "_dash_ci_band", False)]
                lkey = [k for k in keyed
                        if not getattr(k, "_dash_ci_band", False)
                        and not getattr(k, "_dash_nofit", False)]
                if band:
                    out.append((n, ser[0][0], bkey or band))
                if line:
                    out.append((n + 1, ser[-1][0], lkey or line))
            # Under nofit the band is the layer's one plot (WP-34 PIC-3).
            n += _dash_ci_plot_count(plot)
            continue
        if keyed and rends:
            rends = keyed
        if ptype in _DASH_CONTOUR_TYPES:
            # WP-31 B4b: twoway gives contour no key (numkeys 0; its
            # colour key is the clegend) and contourline's level keys are
            # named, not drawn; either consumes its number.
            rends = []
        # numkeys(#) (WP-47 basic:PT-11): the plot gives the legend # keys,
        # each its key, numbered on from n, so later plots' numbers move
        # (noted_drawn_truth.json NK01-NK14: numkeys(3) keys a scatter
        # three times, order(1 2 3 4) names those three and the next plot,
        # numkeys(0) gives none).
        k = _dash_numkeys(plot)
        if rends:
            for j in range(k):
                out.append((n + j, _dash_legend_key(plot, var_labels, gvl),
                            rends))
        n += k
    return out


def _dash_numkeys(plot):
    """How many legend keys *plot* gives: its ``numkeys()`` (dash.ado
    writes a whole number at or above 0), else 1 (WP-47 basic:PT-11).
    Anything else reads as 1."""
    o = plot.get("options") if isinstance(plot, dict) else None
    raw = str((o or {}).get("numkeys", "") or "").strip() \
        if isinstance(o, dict) else ""
    if not raw:
        return 1
    try:
        k = int(float(raw))
    except (TypeError, ValueError, OverflowError):
        return 1
    return k if 0 <= k <= 1000 else 1


def _dash_legend_entries(plot_renderers, var_labels=None,
                         default_level=None):
    """``[(key_text, [renderer, ...]), ...]`` for one figure's layers: the
    pairs of ``_dash_legend_keys`` without their numbers.

    Written once because both renderers need Stata's keying rules, and the
    generated app had none of them: a ``lfitci`` band and its line were one
    key named after the y variable.
    """
    return [(t, r) for _, t, r in
            _dash_legend_keys(plot_renderers, var_labels, default_level)]


#: S3 batch 3 (D83): the toolbar's PNG of a legend's title as the page
#: draws it; S3 batch 7: Save as SVG's too.  BokehJS draws a Legend in
#: the page's DOM and, for an export (``view.export("png")``, which the
#: save button writes, and ``view.export("svg")``, which the Save as SVG
#: action writes), paints it on the export's context from its model:
#: ``LegendView._draw_title`` paints the title's whole text in the
#: title_text style at its box's corner, so the Legend's own stylesheet
#: (``_dash_legend_title_block``: the first line's size and colour, the
#: box's border, fill and padding, ruling D69) is not in the file.  This
#: document_ready script wraps that one paint method, once per page: for
#: a Legend carrying the ``dash_legend_title`` stylesheet, on a 2-D
#: canvas (a PNG) or BokehJS's SVG context (an SVG, told by its
#: ``get_serialized_svg``), it paints what the browser laid out -- the
#: title's box from its computed background and border, and each line of
#: its one text node where a DOM Range finds it, in that line's computed
#: font and colour (``::first-line`` for the first) -- and otherwise, or
#: on any error, Bokeh's own paint runs.  It reads computed styles and
#: geometry only: no user text is written anywhere but the export, no
#: overlay or layout callback is added, and the page's own drawing is
#: untouched.  S3 batch 7: it wraps ``LegendView._draw_legend_items`` too,
#: whose paint draws each key text at its label box's left edge and
#: middle in the label_text style, so the key texts' stylesheet
#: (``_dash_legend_key_text``: the frame behind each text, its margin and
#: move; LT-3) was not in the file either.  For a Legend carrying the
#: ``dash_legend_keytext`` stylesheet whose labels are each one text node,
#: on either context, it paints each label's frame from its ``::before``'s
#: computed box, background and outline and each line of its text where a
#: Range finds it in the label's computed font and colour, then runs
#: Bokeh's own pass for the glyphs and the inactive cover with its label
#: texts left out (``fillText`` and ``strokeText`` stilled for that call
#: only); otherwise, or on an error, Bokeh's pass runs whole.
_DASH_LEGEND_TITLE_PNG_JS = r"""
const L = (typeof Bokeh !== "undefined" && Bokeh.Models) ? Bokeh.Models.Legend : null;
const V = L != null && L.prototype ? L.prototype.default_view : null;
const P = V != null ? V.prototype : null;
if (P != null && typeof P._draw_title === "function" && P.dash_title_png !== true) {
  const own = P._draw_title;
  const own_items = P._draw_legend_items;
  const tagged = (m, tag) => (m.stylesheets || []).some((s) => s != null
    && typeof s === "object" && (s.tags || []).indexOf(tag) >= 0);
  const styled = (m) => tagged(m, "dash_legend_title");
  const opaque = (c) => !!c && c !== "transparent" && !/^rgba\(.*,\s*0\)$/.test(c);
  const font = (s) => [s.fontStyle, s.fontWeight, s.fontSize, s.fontFamily].join(" ");
  const scratch = document.createElement("canvas").getContext("2d");
  const two_d = (ctx) => ctx instanceof CanvasRenderingContext2D
    || (ctx != null && typeof ctx.get_serialized_svg === "function");
  // Each line of an element's one text node, where a DOM Range finds it,
  // in the computed style style_of(i) gives line i.
  const lines = (ctx, el, cb, style_of) => {
    const node = el.firstChild, text = el.textContent;
    const range = document.createRange();
    let at = 0;
    text.split("\n").forEach((part, i) => {
      const start = at;
      at += part.length + 1;
      if (!part) return;
      const s = style_of(i);
      range.setStart(node, start);
      range.setEnd(node, start + part.length);
      const lr = range.getBoundingClientRect();
      scratch.font = font(s);
      const tm = scratch.measureText(part);
      const a = tm.fontBoundingBoxAscent, d = tm.fontBoundingBoxDescent;
      ctx.font = font(s);
      ctx.fillStyle = s.color;
      ctx.textAlign = "left";
      ctx.textBaseline = "alphabetic";
      ctx.fillText(part, lr.left - cb.x, lr.top - cb.y + (lr.height - a - d) / 2 + a);
    });
  };
  const one_text = (el) => el != null && el.isConnected && !!el.textContent
    && el.childNodes.length === 1 && el.firstChild.nodeType === 3;
  const paint = (view, ctx, cb) => {
    const el = view.title_el, m = view.model;
    if (!one_text(el) || !styled(m) || !two_d(ctx)
        || (m.title_location !== "above" && m.title_location !== "below")) return false;
    const cs = getComputedStyle(el), fl = getComputedStyle(el, "::first-line");
    const bw = parseFloat(cs.borderTopWidth) || 0;
    const line = bw > 0 && cs.borderTopStyle !== "none" && cs.borderTopStyle !== "hidden";
    const pad = ["Top", "Right", "Bottom", "Left"].some((k) => parseFloat(cs["padding" + k]) > 0);
    if (!opaque(cs.backgroundColor) && !line && !pad
        && font(fl) === font(cs) && fl.color === cs.color) return false;
    const r = el.getBoundingClientRect();
    const x = r.left - cb.x, y = r.top - cb.y;
    ctx.save();
    if (opaque(cs.backgroundColor)) {
      ctx.beginPath();
      ctx.rect(x, y, r.width, r.height);
      ctx.fillStyle = cs.backgroundColor;
      ctx.fill();
    }
    if (line) {
      ctx.beginPath();
      ctx.rect(x + bw / 2, y + bw / 2, r.width - bw, r.height - bw);
      ctx.lineWidth = bw;
      ctx.strokeStyle = cs.borderTopColor;
      ctx.setLineDash(cs.borderTopStyle === "dashed" ? [3 * bw, 3 * bw]
                      : cs.borderTopStyle === "dotted" ? [bw, bw] : []);
      ctx.stroke();
      ctx.setLineDash([]);
    }
    lines(ctx, el, cb, (i) => i === 0 ? fl : cs);
    ctx.restore();
    return true;
  };
  // S3 batch 7: a key text's frame (its label's ::before: the computed
  // box, background and outline) and its text where the page lays it out.
  const paint_key = (ctx, lab, cb) => {
    const lr = lab.getBoundingClientRect();
    const cs = getComputedStyle(lab), bs = getComputedStyle(lab, "::before");
    if (bs.content !== "none" && bs.content !== "normal") {
      const x0 = lr.left + parseFloat(bs.left) - cb.x;
      const y0 = lr.top + parseFloat(bs.top) - cb.y;
      const x1 = lr.right - parseFloat(bs.right) - cb.x;
      const y1 = lr.bottom - parseFloat(bs.bottom) - cb.y;
      if ([x0, y0, x1, y1].every(isFinite) && x1 > x0 && y1 > y0) {
        if (opaque(bs.backgroundColor)) {
          ctx.beginPath();
          ctx.rect(x0, y0, x1 - x0, y1 - y0);
          ctx.fillStyle = bs.backgroundColor;
          ctx.fill();
        }
        const ow = parseFloat(bs.outlineWidth) || 0;
        if (ow > 0 && bs.outlineStyle === "solid" && opaque(bs.outlineColor)) {
          const k = -((parseFloat(bs.outlineOffset) || 0) + ow / 2);
          ctx.beginPath();
          ctx.rect(x0 + k, y0 + k, x1 - x0 - 2 * k, y1 - y0 - 2 * k);
          ctx.lineWidth = ow;
          ctx.strokeStyle = bs.outlineColor;
          ctx.setLineDash([]);
          ctx.stroke();
        }
      }
    }
    lines(ctx, lab, cb, () => cs);
  };
  if (typeof own_items === "function") {
    P._draw_legend_items = function (ctx, canvas_bbox) {
      const labs = (this.entries || []).map((e) => e.label_el);
      let done = false;
      if (tagged(this.model, "dash_legend_keytext") && two_d(ctx)
          && labs.length > 0 && labs.every(one_text)) {
        ctx.save();
        try {
          labs.forEach((lab) => paint_key(ctx, lab, canvas_bbox));
          done = true;
        } catch (e) {
          done = false;
        } finally {
          ctx.restore();
        }
      }
      if (!done) {
        own_items.call(this, ctx, canvas_bbox);
        return;
      }
      // Bokeh's own pass still draws the glyphs and the inactive cover;
      // its label texts, already painted, are left out.
      const had = ["fillText", "strokeText"].map((k) =>
        [k, Object.prototype.hasOwnProperty.call(ctx, k), ctx[k]]);
      ctx.fillText = () => {};
      ctx.strokeText = () => {};
      try {
        own_items.call(this, ctx, canvas_bbox);
      } finally {
        had.forEach(([k, own_prop, f]) => {
          if (own_prop) { ctx[k] = f; } else { delete ctx[k]; }
        });
      }
    };
  }
  P._draw_title = function (ctx, canvas_bbox) {
    let done = false;
    try {
      done = paint(this, ctx, canvas_bbox);
    } catch (e) {
      done = false;
    }
    if (!done) {
      own.call(this, ctx, canvas_bbox);
    }
  };
  P.dash_title_png = true;
}
"""


def _dash_legend_title_png_hook(models):
    """The legend's export paint (S3 batch 3, D83: the toolbar's PNG of
    its title; S3 batch 7: Save as SVG too, and the key texts' frames and
    margins) for the document's ``document_ready`` hooks: one
    ``CustomJS`` named ``dash_legend_title_png`` running the fixed
    ``_DASH_LEGEND_TITLE_PNG_JS`` when a Legend under *models* carries a
    stylesheet that the export's paint would miss -- a
    ``dash_legend_title`` one with a box's border or padding, or a first
    line of its own style, or a ``dash_legend_keytext`` one with a key
    text's frame (``::before``) or margin (padding); ``[]`` otherwise, so
    a page whose legends are plain is as before.  Both modes call it on
    the finished layout."""
    from bokeh.models import CustomJS, Legend
    need = (("dash_legend_title", r"border:|padding:|::first-line"),
            ("dash_legend_keytext", r"::before|padding:"))
    for root in models or ():
        refs = root.references() if hasattr(root, "references") else ()
        for m in refs:
            if isinstance(m, Legend) and any(
                    tag in (getattr(ss, "tags", None) or [])
                    and re.search(pat, str(getattr(ss, "css", "") or ""))
                    for ss in (m.stylesheets or ()) for tag, pat in need):
                return [CustomJS(name="dash_legend_title_png",
                                 code=_DASH_LEGEND_TITLE_PNG_JS)]
    return []
