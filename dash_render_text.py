"""dash_render_text.py -- a part of dash's renderer: titles, notes, text boxes and added text.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations

#: The display-text column of a coded variable's tooltip (WP-31 G1).
_DASH_CODE_TEXT_PREFIX = _DASH_RP + "t_"


def _dash_code_text(code, vlabels=None):
    """What twoway writes for the extended missing value *code* (``"a"``):
    its value label when the variable's label set has one, else ``.a``."""
    k = _dash_label_key("." + str(code))
    if vlabels and k is not None and k in vlabels:
        return str(vlabels[k])
    return "." + str(code)
#: WP-29 P0.17 (M3): the caption a marked layer's graph shows.
_DASH_STALE_CUE_TEXT = "Marked layers were computed before the filter"


def _dash_stale_cue_title():
    """The hidden caption a marked layer's graph shows (WP-29 P0.17), one
    per figure at index 0 of ``fig.above``: the saved page's and, for a fit
    drawn from Stata's points, the served page's (WP-32)."""
    from bokeh.models import Title
    return Title(text=_DASH_STALE_CUE_TEXT, visible=False,
                 tags=["dash_stale_cue"], text_font_size="9pt",
                 text_font_style="normal", text_color="#3d2f00",
                 background_fill_color="#fff4ce",
                 border_line_color="#8a6d00", align="left")


#: Stata's textbox sub-option table (WP-28 B3, corrected WP-30 P1.19):
#: (full name, minimum abbreviation), the minimums the capitalised prefixes
#: of StataNow 19.5's parsers -- _fr_tbstyle_parse_and_log.ado :11-24,
#: _fr_sztextbox_parse_and_log.ado :10-11, _fr_title_parse_and_log.ado
#: :17-18 and _gs_parse_and_log_axtitle.ado :15 (``s`` is ``size``, ``a``
#: ``alignment``, ``lst`` ``lstyle``, ``b`` ``box``, ``nob`` ``nobox``).
#: ``colour`` and ``style`` are NOT in this table -- twoway refuses
#: ``title("T", colour(red))`` outright, r(198), and ``style()`` belongs to
#: ``legend()``/region options, not a textbox (the textbox word is
#: ``tstyle``) -- so a caller who types either is named, never honoured.
_TEXTBOX_SUBOPTS = (
    ("tstyle", "tsty"), ("bcolor", "bc"),
    ("orientation", "orient"), ("fcolor", "fc"),
    ("size", "s"), ("lstyle", "lst"),
    ("color", "c"), ("lpattern", "lp"),
    ("justification", "j"), ("lwidth", "lw"),
    ("alignment", "a"), ("lcolor", "lc"),
    ("margin", "m"), ("lalign", "la"),
    ("linegap", "linegap"), ("width", "width"), ("height", "height"),
    ("bmargin", "bm"),
    ("box", "b"), ("nobox", "nob"),
    ("bexpand", "bex"),
    ("placement", "place"), ("position", "pos"),
    ("ring", "ring"), ("span", "span"),
    ("prefix", "prefix"), ("suffix", "suffix"), ("axis", "ax"),
    ("angle", "angle"), ("bfcolor", "bfc"), ("blstyle", "blst"),
    ("blwidth", "blw"), ("blcolor", "blc"), ("blpattern", "blp"),
    ("blalign", "bla"), ("nobexpand", "nobex"), ("astextbox", "ast"),
    ("noastextbox", "noast"), ("nospan", "nospan"),
)


def _textbox_canon(name: str) -> "str | None":
    """The full spelling of a textbox sub-option name, from any legal
    abbreviation (Stata's own minimum, or anything longer) to its full
    name; ``None`` when *name* is not one of ``_TEXTBOX_SUBOPTS``' names
    at all -- ``colour``, ``style``, a misspelling, or too short to be any
    one of them unambiguously.
    """
    nm = str(name or "")
    if nm != nm.lower():  # twoway matches lower case only (WP-30 P1.19)
        return None
    for full, minimum in _TEXTBOX_SUBOPTS:
        if len(nm) >= len(minimum) and full.startswith(nm):
            return full
    return None


# A comma followed by a name start: twoway's own ``_parse comma``
# (_fr_title_parse_and_log.ado), the first top-level comma followed by
# anything that could be a Stata name.  This used to require the word
# after the comma to be one of a fixed keyword LIST, so
# ``title("T", bogus(1))`` kept its comma as text; twoway's own rule does
# not look the word up at all -- it just splits, and _textbox_canon is
# what decides afterwards whether the word means anything dash reads.
#
# WP-29 P0.4 (u04 A4): the first comma outside strings and parentheses that
# is followed, after blanks, by a name, another comma, or the end opens the
# sub-options; empty slots are ignored.  Measured in twoway (StataNow 19.5,
# text_truth.json): ytitle(A,,) draws A (r6), ytitle(A, ,) draws A (r10),
# ytitle(A, size(large),) draws A at large (r18), and ytitle(,) keeps the
# default title -- dash drew "A,,", "A, ," and a literal ",".  A comma
# followed by a digit or a quote stays text ('"a", 2 more', '"a", "b"').
# The lookahead is one character, so the scan stays linear.
_TEXTBOX_SUBOPT_RE = re.compile(r",\s*(?=[A-Za-z_,]|\Z)")


def _textbox_string_end(text: str, i: int) -> "tuple[int, int, int]":
    """``(start, end, after)`` of the Stata string that opens at ``text[i]``.

    ``text[start:end]`` is the string's text and *after* the index just past
    its closing quote.  A compound string opens with a backtick and a double
    quote and closes at the double quote and apostrophe that match it,
    nested pairs counted, so it holds double quotes, apostrophes and
    compound strings of its own; a plain string opens with a double quote
    and closes at the next one.  An unclosed string runs to the end, as
    gettoken reads one (measured 24sep2026: textbox.class's loop reads
    ``"a b`` and `` `"a b`` as the line ``a b``).  One pass, no recursion.

    Args:
        text: The text.
        i: The index of the string's opening quote.

    Returns:
        ``(start, end, after)``.
    """
    n = len(text)
    if text.startswith('`"', i):
        depth = 1
        for m in re.compile(r'`"|"\'').finditer(text, i + 2):
            if m.group() == '`"':
                depth += 1
                continue
            depth -= 1
            if depth == 0:
                return i + 2, m.start(), m.end()
        return i + 2, n, n
    j = text.find('"', i + 1)
    if j < 0:
        return i + 1, n, n
    return i + 1, j, j + 1


def _textbox_split_point(text: str) -> int:
    """Index of the comma that starts a textbox's sub-options, or ``-1``.

    Stata writes a textbox option as ``text[, suboptions]``, but the text is
    the user's and may contain commas of its own.  twoway splits it with
    ``_parse comma`` (_fr_title_parse_and_log.ado), at the first comma
    outside every string and every parenthesis, so this does too, and only
    at one followed by a sub-option name (``_TEXTBOX_SUBOPT_RE``).

    The scan used to toggle on each double quote, which is not how Stata
    reads a compound string: an odd number of double quotes inside one left
    its comma outside, and a comma in parentheses was outside too.
    Measured 24sep2026, ``title(`"a "b, color(red)"')`` drew ``a `` in red
    and ``title(x (a, color(red)) y)`` drew ``x (a`` in red, in both modes;
    twoway draws each whole, in the scheme's colour.

    Args:
        text: The raw option value, quotes included.

    Returns:
        The index of the separating comma, or ``-1`` when there is none.
    """
    depth = 0
    at = re.compile(r'`"|["(),]')
    i = 0
    while True:
        m = at.search(text, i)
        if m is None:
            return -1
        tok, i = m.group(), m.start()
        if tok in ('"', '`"'):
            i = _textbox_string_end(text, i)[2]
            continue
        if tok == "(":
            depth += 1
        elif tok == ")":
            # -syntax- refuses an unbalanced parenthesis, so only a spec
            # written by hand holds a stray one; it closes nothing.
            depth = max(depth - 1, 0)
        elif depth == 0 and _TEXTBOX_SUBOPT_RE.match(text, i):
            return i
        i += 1


def _textbox_lines(text: str) -> "list[str]":
    """The lines of a textbox's text, its sub-options already cut off.

    textbox.class (StataNow 19.5, lines 84-104) reads the text whole when
    it holds no double quote; otherwise each token ``gettoken`` returns is a
    line, until the first empty one.  A token is a string -- its quotes
    off, so a compound string keeps the double quotes it holds -- or a word
    running to the next blank, with any string inside it kept as written.
    Blanks separate tokens; a tab does not.  Measured 24sep2026 by twoway's
    drawing: ``title(`"a "b" c"')`` is one line, ``a "b" c``;
    ``title(a "b" c)`` three, ``a``, ``b`` and ``c``; ``title(a"b"c)`` one,
    ``a"b"c``; ``title("a" "" "b")`` the one line ``a``.

    Args:
        text: The text, as the spec carries it.

    Returns:
        The lines, possibly none.
    """
    if '"' not in text:
        return [text] if text else []
    lines: "list[str]" = []
    blanks = re.compile(r" *")
    word_stop = re.compile(r' |`"|"')
    i, n = 0, len(text)
    while True:
        i = blanks.match(text, i).end()
        if i >= n:
            return lines
        if text[i] == '"' or text.startswith('`"', i):
            start, end, i = _textbox_string_end(text, i)
            line = text[start:end]
        else:
            j = i
            while True:
                m = word_stop.search(text, j)
                if m is None:
                    j = n
                    break
                if m.group() == " ":
                    j = m.start()
                    break
                j = _textbox_string_end(text, m.start())[2]
            line, i = text[i:j], j
        if not line:
            return lines
        lines.append(line)


def _textbox_size(opts: dict, default: "Any" = None, ref_in: float = 4.0,
                  option: str = "size") -> "str | None":
    """Resolve a textbox size() sub-option to a CSS point string.

    None when ``size()`` is not given: the caller keeps the size already on
    the model.  Otherwise the size in Stata's units (WP-30 P1.12a): a number
    is a relative unit (2.88pt), a keyword is Stata's gsize ladder, ``*#``
    multiplies *default* (the model's current size, a CSS string), and
    ``#pt``/``#in``/``#cm`` convert at *ref_in*.  An unknown or wrong-case
    name is named (``option``) and drawn at medium, 11pt, as twoway draws it.
    """
    raw = opts.get("size", "")
    if not raw:
        return None
    T = OptionTranslator
    try:
        return T.css_pt(T.resolve_size(
            str(raw), "text",
            T.css_to_pt(default) or T.size_medium_pt("text"), ref_in))
    except (ValueError, TypeError):
        # WP-49 LT-25: twoway's gsize note (lt25 R_tsz).
        _dash_style_note(option, raw, "size", "medium", cls="gsize")
        return T.css_pt(T.size_medium_pt("text"))


def _textbox_color(opts: dict, default: "str | None", *, base=None,
                   colours=None, with_alpha=False, option="color"):
    """Resolve a textbox color() sub-option to CSS; *default* (None from
    every caller, which then keeps the scheme's colour) when it is not
    given or is refused.  ``color`` only (WP-28 B3): ``colour`` is not one
    of Stata's spellings and is named, never read, by ``_dash_textbox``.

    *base* is the colour the text would draw without the option: a bare
    ``*#``/``%#`` adjusts it (WP-30 P1.13b; twoway's title("T",
    color(*.5)) on s2color's heading #1e2d53 is #8f96a9).  *colours* are
    the figure's scheme keywords for ``stata_colour`` (``bg``/``fg``,
    ``naturally_white``).  With *with_alpha* the answer is ``(colour,
    opacity or None)``.  *option* keys the unknown colour's note: a
    title-family box's own (``title(color)``, ``subtitle(fcolor)`` ...;
    D80 batch 14, :func:`_dash_textbox_colour_notes`), so each text box
    prints its own."""
    raw = opts.get("color", "")
    if not raw:
        return (default, None) if with_alpha else default
    # Stata's colour grammar (WP-30 P1.13a): an unknown colour is black
    # with the note, as twoway draws title("T", color(bogus)); a malformed
    # one keeps the default in silence.
    hx, alpha = OptionTranslator.parse_color_alpha(
        str(raw), option, base=base, **(colours or {}))
    out = hx if hx is not None else default
    return (out, alpha) if with_alpha else out


#: D80 batch 14 (BUGS.md "A text box's colour outside box(), or one colour
#: named by two text boxes, is not noted as twoway notes it"): a text
#: box's colour sub-options and how many times twoway prints an unknown
#: one's note, box, nobox or neither, each text box its own
#: (test/fixtures/note_count_truth.json textbox: title(T, lcolor(bogus))
#: 1, subtitle(S, fcolor(bogus)) 1, subtitle(S, bcolor(bogus)) 2,
#: title(T, nobox bcolor(bogus)) 2, xtitle(X, color(bogus)) 1;
#: title(T, bcolor(bogus)) subtitle(S, bcolor(bogus)) 4; title(T,
#: color(bogus)) beside scatter's color(bogus) 6).
_DASH_TEXTBOX_COLOUR_NOTES = (("color", 1), ("fcolor", 1), ("lcolor", 1),
                              ("bcolor", 2))


def _dash_textbox_colour_notes(option, opts, colours=None):
    """Note text box *option*'s unknown colours as twoway notes them (D80
    batch 14, :data:`_DASH_TEXTBOX_COLOUR_NOTES`): each sub-option's note
    keyed ``<option>(<sub>)``, the key the box's readers use
    (:func:`_textbox_color` *option*), so a reader drawing the colour
    later adds none and another text box's is its own.  *colours* are the
    figure's scheme keywords for ``stata_colour``."""
    o = opts or {}
    for sub, times in _DASH_TEXTBOX_COLOUR_NOTES:
        v = o.get(sub)
        if v is None or not str(v).strip():
            continue
        OptionTranslator.parse_color_alpha(
            str(v), f"{option}({sub})", times=times, **(colours or {}))


def _parse_textbox_opt(raw: str) -> "tuple[str, dict]":
    """Split a title/subtitle/note/caption option into text and sub-options.

    The leak this fixes was a parsing defect made inconsistent by Stata's
    ``string`` vs ``string asis`` declarations: ``title()`` arrived without
    its quotes but WITH its sub-option text, so
    ``title("My Title", size(large) color(red))`` rendered the literal
    ``My Title , size(large) color(red)``; ``note()`` arrived with both, so
    ``note("n=74", span)`` rendered ``"n=74", span``, quotes and all.

    One parser handles both shapes, so they cannot diverge again.

    Args:
        raw: The raw option value.

    Returns:
        ``(text, suboptions)``.
    """
    if not raw:
        return "", {}
    text = str(raw)
    # Only a comma OUTSIDE the user's quoted text introduces sub-options.
    #
    # This used to be a bare _TEXTBOX_SUBOPT_RE.search() over the whole
    # value, so a comma inside the text itself was read as the sub-option
    # separator whenever an ordinary English word happened to follow it --
    # and the keyword list is ordinary English: size, color, just, width,
    # height, style, span, box, margin, position.  Measured,
    #     title("Sales, size matters")   rendered as   "Sales"
    #     title("Revenue, color coded")  rendered as   "Revenue"
    # with the rest of the user's text silently discarded.  twoway keeps it.
    split_at = _textbox_split_point(text)
    tail = ""
    if split_at >= 0:
        m = _TEXTBOX_SUBOPT_RE.match(text, split_at)
        tail = text[m.end():]
        text = text[:split_at]
    text = text.strip()
    # Stata's `asis` declarations keep the quotes the user typed, which is
    # what makes the multi-string form legible here: a text option may be
    # SEVERAL quoted strings, and Stata renders each as its own LINE --
    # title("line one" "line two") is stored as mtextq(`""line one" "line
    # two""') in a .gph and drawn on two lines.
    #
    # These used to be joined with a space, so every such value collapsed
    # onto one line.  BokehJS renders "\n" as a real line break in both Title
    # and Label -- verified visually against bokeh 3.9, not inferred from the
    # model accepting the character.
    #
    # The lines are the strings as Stata reads them (_textbox_lines).  Every
    # plain-quoted run used to be a line, so a compound string lost what it
    # holds: title(`"a "b" c"') drew "a " and " c" and not "b", in both
    # modes, where twoway draws a "b" c (measured 24sep2026).
    text = "\n".join(_textbox_lines(text))

    # A sub-option's argument runs to the first ")" after its "(", so no
    # match can end past the last ")".  The pattern was searched over the
    # whole tail, and each "name(" with no ")" after it scanned to the end
    # and failed: quadratic, 32.5 s for '"x", size(' and 50,000 "a(", and
    # 71.6 s for 40,000 "a( " (measured 24sep2026).  Cut there, every
    # attempt that reaches its "(" matches.
    opts: dict = {}
    scan = tail[:tail.rfind(")") + 1]
    for m2 in re.finditer(r"\b([A-Za-z_]+)\s*\(([^)]*)\)", scan):
        # Stored under the full name (WP-28 B3): c(red) is color(red).
        # A capitalised name is no name (WP-30 P1.19): kept as typed, so
        # SIZE(small) is never read as size().
        opts[_textbox_canon(m2.group(1)) or m2.group(1)] = \
            m2.group(2).strip()
    for tok in _dash_by_tokens(tail.strip()):
        if "(" not in tok:
            nm = _textbox_canon(tok)
            if nm in ("span", "nospan", "box", "nobox", "bexpand",
                      "nobexpand", "prefix", "suffix"):
                opts[nm] = nm
    return text, opts


def _textbox_has_text(raw) -> bool:
    """Whether a textbox option's TEXT part is given (WP-29 P0.4).

    The text is everything before the sub-option comma
    (:func:`_textbox_split_point`).  A typed ``""`` is given (it removes a
    title); ``', size(large)'``, ``','`` and ``',,'`` are not, so the
    default title is kept and only styled -- as twoway's
    ``_gs_parse_and_log_axtitle.ado`` replaces the text only when it is not
    empty.  dash used to test the whole raw value, sub-options included,
    so every sub-option-only title deleted the default.
    """
    s = str(raw or "")
    cut = _textbox_split_point(s)
    return bool((s[:cut] if cut >= 0 else s).strip())

#: compass2dir's canonical letters by their full names, as 43-02's
#: _dash_compass_dir answers them (D-45-02.d).
_DASH_COMPASS_FULL = {"n": "north", "ne": "neast", "e": "east",
                      "se": "seast", "s": "south", "sw": "swest",
                      "w": "west", "nw": "nwest", "c": "center"}


def _dash_stata_date_text(value, fmt):
    """One date as Stata's ``display`` writes it under the variable's full
    date format *fmt* (``%td``, ``%tm``, ``%tdCCYY-NN-DD``...), "." when
    it is missing, from either form a date reaches a caller in: a Stata
    number in the format's own unit, or a datetime (the loaders hold a
    date variable as one, in both modes).  GAPS2 E3 (WP-28 S12): it wrote
    one fixed picture per kind -- ``02 Jan 2001``, ``Jan 2000`` for a %tm
    -- where Stata writes ``02jan2001`` and ``2000m1``.  A bare kind
    (``"td"``) is read as its default format.
    """
    return _dash_stata_date_texts([value], fmt)[0]


def _dash_fmt_text(value, fmt, storage=None, dp="period", bcal=None):
    """:func:`_dash_fmt` with its padding stripped -- the page-facing form
    every card, label, tooltip and axis tick uses: the page's
    ``dash_fmt_text``.  ``"."`` for a missing value; *dp* the page's
    decimal mark."""
    args = ("dash_fmt_text", _dash_fmt_value(value), _dash_fmt_arg(fmt),
            storage, dp)
    if bcal is None:
        return _dash_js_memo(*args, None)
    return _dash_js(*args, bcal)

def _dash_compass_dir(text):
    """The compass direction twoway reads *text* as, by its full name
    (``north`` .. ``center``), or None (WP-43 LT-4): compass2dir.class
    ``_unabbrev`` as :func:`_dash_style_word` ports it (WP-45 ST-1,
    D-45-02.d) -- an abbreviation of a lower-case name (``nor``, ``nea``,
    ``t``, ``rig``; never lower-cased, so ``NOR`` is none); when no name
    matched and the text is two characters at most, the capitals N S E W
    NE NW SE SW and T B R L, else a clock number 0-12 (``3`` east, ``12``
    north; ``3.0`` is three characters, none).  twoway notes any other
    text and draws its default attributes, east (legend_place_truth.json
    bp_in_*, bp_out_*)."""
    return _DASH_COMPASS_FULL.get(_dash_style_word("compass2dir", text))


#: span (WP-32; BUGS.md "Five scheme keys are parsed and read by nothing"):
#: twoway places a spanned legend or title along its side on the whole
#: graph region (measured 19oct2026: centred on its width at 6 and 12, on
#: its height at 3 and 9, at a corner clock against its edge -- the
#: graph's margin in -- by the gap the box keeps from the plot region
#: without span; *sides* are the margin graph sides), where a
#: Bokeh side panel runs only the frame's length.  Where the frame sits in
#: the canvas only BokehJS knows once the axes are laid out, so this runs
#: on the figure's laid-out size (inner_width .. outer_height, which BokehJS
#: sets after every layout: load, a resize, a filter move that changes the
#: tick labels).  Each item is ``[model, kind, side, place, offset]``: a
#: Legend at its panel location *place* is given the numeric location that
#: puts its box at that place on the canvas along the side (BokehJS reads
#: a numeric location as px from the panel's left and bottom, anchored at
#: the box's bottom-left); a Title at its align *place* on a panel above or
#: below is given the align and offset that put it there on the canvas
#: (BokehJS offsets a left or right Title only, so a centred one is drawn
#: from its left edge).
_DASH_SPAN_JS = _dash_batched_js("""
let pv = null;
try { pv = Bokeh.index.find_one(fig); } catch (e) { pv = null; }
if (pv == null || pv.bbox == null) { return; }
const W = pv.bbox.width, H = pv.bbox.height;
if (!(W > 0) || !(H > 0)) { return; }
const sd = (typeof sides !== "undefined" && sides) ? sides : [0, 0, 0, 0];
// The graph: the figure's canvas, or for a by() chrome cell (an item's
// sixth entry "grid") the by() grid's own box, the nearest GridBox above
// the cell, in canvas px.  The graph region is the graph less the margin
// graph sides (l, r, b, t, relative units of min(width, height)), which
// a spanned box is placed against.
// "panels": the by() grid's panels plus their axes (the union of its
// children not named dash_by_*) within that graph region, where twoway
// places by()'s legend and boxes without span.
// "panel": a by() panel's graph, as twoway draws it: from just left of its
// y labels to the graph's right margin (of the by() grid's size) past its
// frame.
const graphBox = (b) => {
  for (let q = b; q != null; q = q.parent) {
    if (q.model != null && q.el != null
        && (q.model.tags || []).includes("dash_graph_region")) {
      return q.el;
    }
  }
  return b.el;
};
const region = (ref, labels) => {
  if (ref === "panel") {
    let b = pv.parent;
    while (b != null && !(b.model != null && b.model.type === "GridBox")) {
      b = b.parent;
    }
    let v = Math.min(W, H) / 100;
    if (b != null && b.el != null) {
      const q = graphBox(b).getBoundingClientRect();
      if (q.width > 0 && q.height > 0) {
        v = Math.min(q.width, q.height) / 100;
      }
    }
    const fb = (pv.frame != null && pv.frame.bbox != null)
      ? pv.frame.bbox : null;
    const fx = fb != null ? fb.x1 : W;
    // Its left: 1.5 units left of its visible left axes' outer edge (the
    // y labels; twoway measured 48.2 of 3240, 42.9 of 2880, whatever the
    // labels' width), or the frame's left on a panel with no y axis.
    let ax = null;
    for (const [am, av] of (pv.renderer_views || [])) {
      if (am == null || !am.visible
          || !(pv.model.left || []).includes(am)
          || !String(am.type || "").endsWith("Axis")) { continue; }
      const ab = av != null ? av.bbox : null;
      if (ab == null || !(ab.width > 0)) { continue; }
      ax = ax == null ? ab.x0 : Math.min(ax, ab.x0);
    }
    // WP-41 41-05: a label box (*labels*) on a row's first panel whose y
    // labels its outer y axis cell draws (VF-6) reaches over its canvas's
    // left margin towards those labels, as twoway's runs from left of
    // them (by_label_truth.json L06); never past the canvas.
    let outer = false;
    if (labels && ax == null && b != null && pv.canvas_view != null) {
      const me = pv.el.getBoundingClientRect();
      const cl = pv.canvas_view.el.getBoundingClientRect().left;
      for (const k of (b.child_views || [])) {
        const nm = (k.model != null && k.model.name) || "";
        if (!nm.startsWith("dash_by_yaxis_") || k.el == null
            || k.canvas_view == null) { continue; }
        const kr = k.el.getBoundingClientRect();
        if (kr.bottom <= me.top + 1 || kr.top >= me.bottom - 1
            || kr.left > me.left + 1 || kr.right < me.left - 1) {
          continue;
        }
        const kl = k.canvas_view.el.getBoundingClientRect().left;
        for (const [am, av] of (k.renderer_views || [])) {
          if (am == null || !am.visible
              || !String(am.type || "").endsWith("Axis")) { continue; }
          const ab = av != null ? av.bbox : null;
          if (ab == null || !(ab.width > 0)) { continue; }
          const x = kl + ab.x0 - cl;
          ax = ax == null ? x : Math.min(ax, x);
          outer = true;
        }
      }
    }
    const lx = ax != null ? ax - 1.5 * v : (fb != null ? fb.x0 : 0);
    // A first panel whose y labels sit at its canvas's edge has no room
    // for the box twoway starts 1.5 units left of them: the panel's left
    // border grows by what is missing (BUGS.md "A first panel's spanned
    // note started at its canvas's edge, not 1 unit left of its y
    // labels"), and the box is placed on the next layout.
    if (lx < -0.5 && fb != null && !outer) {
      const want = Math.ceil(fb.x0 - lx);
      const cur = pv.model.min_border_left != null
        ? pv.model.min_border_left : (pv.model.min_border || 0);
      if (want > cur) {
        pv.model.min_border_left = want;
        try { pv.invalidate_layout(); } catch (e) { /* next layout */ }
      }
    }
    return {L: lx, R: fx + (+sd[1] || 0) * v, T: 0, B: H, u: v};
  }
  let x0 = 0, y0 = 0, gw = W, gh = H, a = null, c = null;
  if (ref === "grid" || ref === "panels") {
    a = pv.parent;
    while (a != null && !(a.model != null && a.model.type === "GridBox")) {
      a = a.parent;
    }
    if (a == null || a.el == null || pv.canvas_view == null) { return null; }
    // WP-45 GW-6: a grid drawn inside its graph region's margin (a
    // dash_graph_region box's CSS padding) is placed against that whole
    // box, as twoway measures from the graph's edge.
    const ge = graphBox(a);
    const g = ge.getBoundingClientRect();
    c = pv.canvas_view.el.getBoundingClientRect();
    x0 = g.left - c.left; y0 = g.top - c.top; gw = g.width; gh = g.height;
    if (!(gw > 0) || !(gh > 0)) { return null; }
    // The graph's box can settle after this cell's own size has (the
    // width scale sizes the texts first), and the unit is the graph's
    // smaller side: placed again when the box's size changes (a note
    // sat 2 to 3 px off its margin at 700 px, measured 10dec2026).
    pv.dashSpanBox = [gw, gh];
    if (typeof ResizeObserver !== "undefined" && !pv.dashSpanRo) {
      pv.dashSpanRo = new ResizeObserver(() => {
        const q = ge.getBoundingClientRect(), b = pv.dashSpanBox;
        if (!(q.width > 0) || !(q.height > 0) || b == null) { return; }
        if (Math.abs(q.width - b[0]) > 0.5 || Math.abs(q.height - b[1]) > 0.5) {
          try { fig.properties.inner_width.change.emit(); } catch (e) { /* placed at the next size */ }
        }
      });
      pv.dashSpanRo.observe(ge);
    }
  } else if (pv.canvas_view != null) {
    // A figure inside its own graph region box (GW-6's margin round it,
    // no grid between): placed against that whole box, as above.
    for (let q = pv.parent; q != null; q = q.parent) {
      if (q.model != null && q.model.type === "GridBox") { break; }
      if (q.model != null && q.el != null
          && (q.model.tags || []).includes("dash_graph_region")) {
        const g = q.el.getBoundingClientRect();
        c = pv.canvas_view.el.getBoundingClientRect();
        if (g.width > 0 && g.height > 0) {
          x0 = g.left - c.left; y0 = g.top - c.top;
          gw = g.width; gh = g.height;
        }
        break;
      }
    }
  }
  const u = Math.min(gw, gh) / 100;
  const r = {L: x0 + (+sd[0] || 0) * u, R: x0 + gw - (+sd[1] || 0) * u,
             T: y0 + (+sd[3] || 0) * u, B: y0 + gh - (+sd[2] || 0) * u, u,
             gw, gh};
  if (ref !== "panels") { return r; }
  let p = null, yt = null;
  for (const k of (a.child_views || [])) {
    const nm = (k.model != null && k.model.name) || "";
    if (nm === "dash_by_ytitle" && k.el != null) { yt = k; continue; }
    // WP-41 VF-6: a row's outer y axis cell is the panels' own axis; the
    // stacking ruler (WP-45 GW-6) closes the panels' columns on the right.
    if ((nm.startsWith("dash_by_") && !nm.startsWith("dash_by_yaxis_")
         && nm !== "dash_by_ruler") || k.el == null) { continue; }
    const b = k.el.getBoundingClientRect();
    if (!(b.width > 0) || !(b.height > 0)) { continue; }
    // D80 batch 9: an outer y axis cell drawing a strip at 8-10 o'clock
    // reaches left over the y title's cell; the box starts at its column.
    let bl = b.left;
    if (nm.startsWith("dash_by_yaxis_")) {
      const ml = parseFloat(getComputedStyle(k.el).marginLeft);
      if (ml < 0) { bl -= ml; }
    }
    p = p == null ? {L: bl, R: b.right, T: b.top, B: b.bottom}
      : {L: Math.min(p.L, bl), R: Math.max(p.R, b.right),
         T: Math.min(p.T, b.top), B: Math.max(p.B, b.bottom)};
  }
  if (p == null) { return null; }
  if (yt != null) {
    // WP-45 GW-6: twoway's panels start one y-title size right of the
    // y title's cell (by_text_truth.json bp40: the title X at 245.4 of
    // 5400, the graph margin 113.4 plus the title's 112.56 plus the
    // box's 0.6 units), wherever dash's y labels start.
    const yb = yt.el.getBoundingClientRect();
    const tm = yt.model.left != null ? yt.model.left.find(
      (t) => t != null && t.type === "Title" && t.text) : null;
    const fs = tm != null ? String(tm.text_font_size || "") : "";
    const fn = parseFloat(fs);
    if (yb.width > 0 && fn > 0) {
      p.L = Math.min(p.L, yb.left + (/pt$/.test(fs) ? fn * 4 / 3 : fn));
    }
  }
  const q = {L: Math.max(r.L, p.L - c.left), R: Math.min(r.R, p.R - c.left),
             T: Math.max(r.T, p.T - c.top), B: Math.min(r.B, p.B - c.top), u,
             pT: p.T - c.top, pB: p.B - c.top};
  return (q.R > q.L && q.B > q.T) ? q : null;
};
const at = (key, lo, len, size, mg) =>
  (key === "left" || key === "top") ? lo + mg
  : (key === "right" || key === "bottom") ? lo + len - mg - size
  : lo + (len - size) / 2;
let retitled = false;
for (const it of items) {
  const m = it[0], kind = it[1], side = it[2], place = it[3];
  if (kind === "bylabel") {
    // WP-41 BY-10: a by() panel label's box (dash_by_label_box).  Its one
    // tick sits at 0 and the colour mapper's range moves it along the bar:
    // at the left or right end less the inset it[4] (px), else centred.
    // Mode "span": the bar runs over the panel's graph, from left of its y
    // labels to its right margin (region "panel").
    const fb = (pv.frame != null && pv.frame.bbox != null)
      ? pv.frame.bbox : null;
    if (fb == null || !(fb.width > 0) || m.color_mapper == null) {
      continue;
    }
    const mode = it[7] || "";
    const pad = +m.padding || 0;
    let L = fb.x0, R = fb.x1, moved = false;
    if (mode === "span") {
      const gp = region("panel", true);
      if (gp != null) { L = Math.min(L, gp.L); R = Math.max(R, gp.R); }
      // Never past the panel's canvas, where it would be cut off.
      L = Math.max(L, 0);
      R = Math.min(R, W);
      const w = Math.max(1, Math.round(R - L - 2 * pad));
      if (m.width !== w) { m.width = w; moved = true; }
      const loc = [Math.round(L - fb.x0), 0];
      const cur = m.location;
      if (!Array.isArray(cur) || cur[0] !== loc[0] || cur[1] !== loc[1]) {
        m.location = loc;
        moved = true;
      }
    }
    const len = R - L - 2 * pad;
    if (!(len > 0)) { continue; }
    // BokehJS centres a horizontal bar's label on its tick whatever its
    // align, so an end-placed text is centred half its widest line in.
    let tw = 0;
    if (place === "left" || place === "right") {
      const ov = m.major_label_overrides;
      const txt = String((ov instanceof Map ? [...ov.values()]
                          : Object.values(ov || {}))[0] || "");
      try {
        const cx = document.createElement("canvas").getContext("2d");
        cx.font = [m.major_label_text_font_style || "normal",
                   m.major_label_text_font_size || "13px",
                   m.major_label_text_font || "helvetica"].join(" ");
        for (const ln of txt.split("\\n")) {
          tw = Math.max(tw, cx.measureText(ln).width);
        }
      } catch (e) { tw = 0; }
    }
    const ins = Math.min(0.5, Math.max(0, ((+it[4] || 0) + tw / 2) / len));
    const f = place === "left" ? ins : place === "right" ? 1 - ins : 0.5;
    const cm = m.color_mapper;
    if (Math.abs((+cm.low) + f) > 1e-6 || Math.abs((+cm.high) - (1 - f)) > 1e-6) {
      cm.low = -f;
      cm.high = 1 - f;
    }
    if (moved) {
      try { pv.invalidate_layout(); } catch (e) { /* next layout */ }
    }
    continue;
  }
  const g = region(it[5] || "");
  if (g == null) { continue; }
  let v = null;
  try { v = Bokeh.index.find_one(m); } catch (e) { v = null; }
  const pb = (v != null && v.layout != null) ? v.layout.bbox : null;
  if (kind !== "key" && (pb == null || !(pb.width > 0) || !(pb.height > 0))) {
    continue;
  }
  if (kind === "key" && v == null) { continue; }
  const across = side === "above" || side === "below";
  if (kind === "legend") {
    if (!m.visible || v.bbox == null || !(v.bbox.width > 0)) { continue; }
    // The keyword's own place first: across the side the box stays
    // where BokehJS puts it without span.
    if (m.location !== place) { m.location = place; }
    const b0 = v.bbox, lw = b0.width, lh = b0.height, mg = m.margin || 0;
    const norm = {top: "top_center", bottom: "bottom_center",
                  left: "center_left", right: "center_right",
                  center: "center_center"}[place] || place;
    const vy = norm.split("_")[0], hx = norm.split("_")[1];
    const left = across ? at(hx, g.L, g.R - g.L, lw, mg) : b0.left;
    const top = across ? b0.top : at(vy, g.T, g.B - g.T, lh, mg);
    // A numeric location is px from the panel's left and bottom, at the
    // box's bottom-left; the browser's own offsets are read back from
    // the box once and taken out.
    let want = [Math.round(left - pb.left), Math.round(pb.bottom - top - lh)];
    m.location = want;
    const b1 = v.bbox;
    if (b1 != null && b1.width > 0) {
      want = [Math.round(want[0] + left - b1.left),
              Math.round(want[1] - (top - b1.top))];
      m.location = want;
    }
  } else if (kind === "key") {
    // by()'s colour key drawn upright (BUGS.md "by(, clegend(pos(6)))
    // drew the colour key across the graph, where twoway draws it
    // upright"; measured 19oct2026).  Its eighth entry: "row" (6 or 12
    // o'clock: as long as the share it[4] of the by() grid's width, half
    // the graph's height less 0.1662 of its smaller side) or "hole" (in
    // an at() hole: from 1.455 units above its row's plot regions to
    // 2.44 below them, at its place across the hole).
    const gg = region("grid");
    if (gg == null) { continue; }
    const un = Math.min(gg.gw, gg.gh) / 100;
    const mode = it[7] || "";
    const pxOf = (fs) => {
      const t = String(fs || ""), n = parseFloat(t);
      return !(n > 0) ? 0 : /pt$/.test(t) ? n * 4 / 3 : n;
    };
    let len = 0, top = 0;
    if (mode === "hole") {
      let fr = null, a = pv.parent;
      while (a != null && !(a.model != null && a.model.type === "GridBox")) {
        a = a.parent;
      }
      const ct = pv.el.getBoundingClientRect().top;
      for (const k of (a != null ? (a.child_views || []) : [])) {
        const nm = (k.model != null && k.model.name) || "";
        if (nm.startsWith("dash_by_") || k.frame == null || k.el == null) {
          continue;
        }
        if (Math.abs(k.el.getBoundingClientRect().top - ct) > 1.5) {
          continue;
        }
        fr = k.frame.bbox;
        break;
      }
      if (fr != null) {
        top = fr.y0 - 1.455 * un;
        len = fr.y1 + 2.44 * un - top;
      } else {
        // No panel beside it (the stacked view): its own cell's height.
        const lp = pxOf(m.major_label_text_font_size);
        top = (+m.padding || 0) + lp;
        len = H - 2 * top;
      }
    } else if (mode === "side") {
      // 3 or 9 o'clock beside the panels: their box less 0.094 of the
      // graph's smaller side, centred on it (BUGS.md "by()'s colour key
      // at 3 o'clock ran the panels' whole height"; measured 19oct2026:
      // 2467.3 of a 2771.9 box at 3240, 2741.4 of 3079.8 at 3600).
      const pp = region("panels");
      if (pp == null) { continue; }
      len = (pp.pB - pp.pT) - 9.4 * un;
    } else {
      len = (+it[4] || 0) * gg.gw;
    }
    len = Math.max(20, Math.round(len));
    if (Array.isArray(m.tags) && m.tags.indexOf("dash_key_cell") >= 0) {
      // WP-42 CV-3: by()'s key cell.  Its z axis's line is the key's
      // length: the frame is that over the share of the z range the line
      // spans; centred in the cell (beside the panels and below or above
      // them; a cell of its own height there), in a hole from its top.
      // Across, the swatches and axis sit at their place: 5 px in from
      // the cell's left or right, or centred.
      const ax0 = (m.right || [])[0] || (m.left || [])[0];
      const lp = pxOf(ax0 != null ? ax0.major_label_text_font_size : "");
      const yr = m.y_range, bd = ax0 != null ? ax0.bounds : null;
      // The frame: the line and half a label more each end (the range
      // below puts the line's ends exactly in it).
      const mg = Math.ceil(lp / 2) + 2;
      const F = Math.ceil(len) + 2 * mg;
      const need = F + 2 * Math.max(lp, 8);
      if (mode === "row") {
        if (m.height !== need) { m.height = need; }
      } else if (mode === "side" && m.min_height !== F) {
        // The cell holds the key, as the bar grew its cell (less than
        // the gap twoway leaves, so the panels keep their size).
        m.min_height = F;
      }
      const H0 = mode === "row" ? Math.round(+m.height || 0)
        : Math.round(+m.outer_height || 0);
      if (!(H0 > 0)) { continue; }
      let t0 = mode === "hole" ? Math.round(top - mg)
        : Math.round((H0 - F) / 2);
      t0 = Math.max(0, t0);
      const b0 = Math.max(0, H0 - F - t0);
      if (m.min_border_top !== t0) { m.min_border_top = t0; }
      if (m.min_border_bottom !== b0) { m.min_border_bottom = b0; }
      // The z range round the line's ends so the line is exactly len
      // px of the whole-pixel frame (a linear axis).
      const Fa = H0 - t0 - b0;
      if (yr != null && Array.isArray(bd) && Fa > len && bd[1] > bd[0]
          && !(m.y_scale != null && m.y_scale.type === "LogScale")) {
        // The line from (top + mg) of the frame for len px.
        const lo0 = mode === "hole" ? (top - t0) : (Fa - len) / 2;
        const gt = lo0 / Fa, gb = (Fa - lo0 - len) / Fa;
        const sp = (bd[1] - bd[0]) / (1 - gt - gb);
        const s0 = bd[0] - gb * sp, s1 = bd[1] + gt * sp;
        if (Math.abs(yr.start - s0) > 1e-9 * sp) { yr.start = s0; }
        if (Math.abs(yr.end - s1) > 1e-9 * sp) { yr.end = s1; }
      }
      // The axis's labels and the title beside them (a Label in its
      // panel).
      let aw = 0, lw = 0, tl = null;
      for (const [am, av] of (v.renderer_views || [])) {
        if (String(am.type || "").endsWith("Axis") && av.bbox != null) {
          aw = av.bbox.width;
        } else if (am.type === "Label" && av.bbox != null) {
          lw = av.bbox.width;
          tl = am;
        }
      }
      aw += lw;
      const band = (m.x_range != null && +m.x_range.end > 0) ? +m.x_range.end
        : 24;
      // The title's distance from the axis grows with the labels' size
      // (its tags: the build's distance and label px), so a page drawn
      // larger keeps the title clear of the labels.
      const tg = tl != null && Array.isArray(tl.tags) ? tl.tags : [];
      let reach = 0;
      if (tg[0] === "dash_key_title" && +tg[2] > 0 && lp > 0) {
        const gk = (+tg[1] || 0) * lp / +tg[2];
        const tx = tg[3] === "left" ? -gk : band + gk;
        if (Math.abs((+tl.x || 0) - tx) > 0.5) { tl.x = tx; }
        reach = gk + lw / 2 + 2;
      }
      if (mode === "side" && aw > 0) {
        // Beside the panels the cell is the key's width: its swatches,
        // its labels and its title, and 5 px each side.
        const wk = Math.ceil(band + Math.max(aw, reach) + 10);
        if (m.width !== wk) { m.width = wk; }
      }
      if (mode === "hole" && aw > 0) {
        // In a hole the cell is the key's own width and 5 px each side;
        // its place across the hole is its alignment (left, centre or
        // right of the hole, set with it).
        const wk = Math.ceil(band + aw + 10);
        if (m.width !== wk) { m.width = wk; }
      }
      const W0 = Math.round(mode === "hole" ? +m.width : +m.outer_width || 0);
      if (W0 > 0 && aw > 0) {
        // Beside the panels the cell was sized to the title's reach;
        // elsewhere the key is centred as it was, on its band, labels
        // and title.
        const slack = Math.max(0, W0 - band
                               - (mode === "side" ? Math.max(aw, reach) : aw));
        const l0 = Math.round(mode === "hole" ? 5
          : place === "left" ? Math.min(5, slack)
          : place === "right" ? Math.max(0, slack - 5) : slack / 2);
        const r0 = Math.max(0, W0 - l0 - Math.round(band));
        if (m.min_border_left !== l0) { m.min_border_left = l0; }
        if (m.min_border_right !== r0) { m.min_border_right = r0; }
      }
      continue;
    }
    if (m.type === "Legend") {
      // A discrete key (BUGS.md "by()'s discrete colour key was as long
      // as its keys, not twoway's key"): its box is the key's length, its
      // keys spread along it by their spacing, read back from the box.
      // One key: its padding takes the length up instead.
      const lb = v.bbox, n = (m.items || []).length;
      if (lb == null || !(lb.height > 0) || n < 1) { continue; }
      let changed = false;
      if (n > 1) {
        const sp0 = +m.spacing || 0;
        const sp = Math.max(0, Math.round(sp0 + (len - lb.height) / (n - 1)));
        if (sp !== sp0) { m.spacing = sp; changed = true; }
      } else {
        const pd0 = +m.padding || 0;
        const pd = Math.max(0, Math.round(pd0 + (len - lb.height) / 2));
        if (pd !== pd0) { m.padding = pd; changed = true; }
      }
      if (changed) {
        try { pv.invalidate_layout(); } catch (e) { /* next layout */ }
      }
      continue;
    }
    // BokehJS lays a colour bar out again only with its plot.
    let moved = false;
    if (m.height !== len) { m.height = len; moved = true; }
    // BokehJS gives a centre-panel colour bar no height of its own to
    // read back (its bbox is the panel's), so its box is its length,
    // padding, title and the half label each end reaches past the bar.
    const pad = +m.padding || 0;
    const extra = 2 * pad + pxOf(m.major_label_text_font_size)
      + (m.title ? 1.3 * pxOf(m.title_text_font_size)
         + (+m.title_standoff || 0) : 0);
    if (mode === "side") {
      if (moved) {
        try { pv.invalidate_layout(); } catch (e) { /* next time */ }
      }
      continue;
    }
    if (mode !== "hole") {
      // The cell's height (a fixed height lays the grid out again, where
      // a frame height does not).
      const fh = Math.ceil(len + extra);
      if (fig.height !== fh) { fig.height = fh; }
      continue;
    }
    const bb = v.bbox;
    if (bb == null || !(bb.width > 0)) { continue; }
    {
      const mg = 5;
      const x = place === "left" ? mg : place === "right"
        ? W - mg - bb.width : (W - bb.width) / 2;
      // Its strip's foot at top + len: read back from the strip once it
      // is laid out (the box's padding and label overhang are below it).
      let foot = pad;
      const fv = v._frame_view;
      const cur0 = m.location;
      if (fv != null && fv.bbox != null && fv.bbox.height > 0
          && Array.isArray(cur0)) {
        foot = H - cur0[1] - fv.bbox.bottom;
      }
      const want = [Math.round(x), Math.round(H - (top + len) - foot)];
      const cur = m.location;
      if (!Array.isArray(cur) || cur[0] !== want[0] || cur[1] !== want[1]) {
        m.location = want;
        moved = true;
      }
    }
    if (moved) {
      try { pv.invalidate_layout(); } catch (e) { /* laid out next time */ }
    }
  } else if (kind === "title" && across) {
    const off = it[4] || 0;
    // An item's seventh entry: its text box's margin (relative units of
    // the graph's smaller side), kept inside the end it is placed at.
    const mg = (+it[6] || 0) * g.u;
    let align = place, offset = off;
    if (place === "left") {
      // Never left of its canvas, where it would be cut off (a panel's
      // box starts left of its y labels, BUGS.md "A spanned note or
      // caption on a by() panel sat at the panel box's end without its
      // margin").
      offset = Math.max(off + g.L - pb.left + mg, -pb.left);
    } else if (place === "right") {
      offset = off + pb.right - g.R + mg;
    } else {
      // The text's box: a Title's own bbox is its whole panel.
      let tw = 0;
      try { tw = v._get_size().width; } catch (e) { tw = 0; }
      if (!(tw > 0)) { continue; }
      align = "left";
      offset = (g.L + g.R - tw) / 2 - pb.left;
    }
    offset = Math.round(offset);
    if (m.align !== align) { m.align = align; retitled = true; }
    if (m.offset !== offset) { m.offset = offset; retitled = true; }
  }
}
// S3 batch 17: a Title moved here is painted again on the next tick, past
// the throttle.  Set inside the plot's layout, its last paint could be the
// one before the move (measured in headless Chrome, saved and served, at
// 384, 600 and 1000 px, title(, span) beside a left y axis: the model's
// offset -33, -53 or -88, its text drawn where an earlier layout's offset
// put it, 3 to 66 px off, in 24 of 72 texts without this, 16 of 72 with
// request_paint() and none of 120 with repaint()).
if (retitled) {
  setTimeout(() => {
    try { pv.repaint(); } catch (e) { /* painted next time */ }
  }, 0);
}
""")


def _dash_span_move(fig, old, new):
    """Hand *old*'s span item, if it has one, to *new*: the model that
    replaces it in the figure (a title moved into its panel)."""
    cb = next((c for c in fig.js_property_callbacks.get(
        "change:" + _DASH_SPAN_KEYS[0], [])
        if getattr(c, "code", None) == _DASH_SPAN_JS), None)
    if cb is None:
        return
    items = [[new] + list(it[1:]) if it[0] is old else it
             for it in cb.args.get("items", [])]
    cb.args = dict(cb.args, items=items)


def _dash_textbox_span(fig, model, opts, side, clock=12, key=None,
                       scheme=None):
    """title(), subtitle(), note() and caption() with span (WP-32): a box
    above or below the plot is placed on the whole graph, as twoway places
    it, through :func:`_dash_span`; without span nothing.  span beside
    nospan spans, in either order (measured 19oct2026).
    A box twoway draws beside the plot (*clock* 2-4 or 8-10), which dash
    draws on the nearer horizontal side (:func:`_dash_textbox_place`),
    keeps its place: twoway's span moves it along the plot's height only
    (BUGS.md "A spanned title is placed on the plot region").

    S3 batch 17: without span or nospan, the *scheme*'s ``yesno
    <key>_span`` for box *key* (title, subtitle or caption;
    :attr:`SchemeParser.text_span`) is the default, as twoway draws it
    (economist_truth.json band: economist's three yes, B_yalt; no,
    B_keyoff; nospan, B_nospan).  by() graphs and their chrome cells,
    not measured, keep their place."""
    o = opts or {}
    span = "span" in o
    if not span and "nospan" not in o and key is not None:
        if scheme is None:
            scheme = getattr(fig, "_dash_scheme", None)
        span = (bool((getattr(scheme, "text_span", None) or {}).get(key))
                and not getattr(fig, "_dash_by_graph", False)
                and not str(getattr(fig, "name", "") or "").startswith(
                    "dash_by"))
    if (span and side in ("above", "below")
            and clock not in (2, 3, 4, 8, 9, 10)):
        _dash_span(fig, model, "title", side,
                   str(getattr(model, "align", "") or "left"),
                   getattr(model, "offset", 0.0) or 0.0)


#: twoway's estimate of a text's width, per character, in steps of
#: ``_DASH_TW_CHAR_STEP`` of the text's size (legend_keys_truth.json
#: tw_width: ten of each printable ASCII character, each step 0.0105 of
#: the size; a key text's column is as wide as this estimate, econ_*).
#: A character not listed (", `, \, anything past ASCII) counts 54
#: steps, a digit's.
_DASH_TW_CHAR_STEPS = {ch: n for n, chars in (
    (23, "Ii"), (24, "jl"), (28, "[]t"), (29, " ',./:;f"), (31, "|"),
    (33, "!()-r{}"), (38, "*"), (47, "x"), (48, "kz"), (49, "^cv"),
    (50, "Jsy"), (53, "abdeghn"), (54, "#$0123456789?L_opqu"),
    (57, "+<=>~"), (61, "FZ"), (63, "T"), (65, "&ABEKPSVXY"),
    (69, "NRU"), (71, "CDHw"), (77, "GOQ"), (80, "Mm"), (87, "%"),
    (95, "@W")) for ch in chars}
_DASH_TW_CHAR_STEP = 0.0105


def _dash_tw_text_em(text):
    """twoway's estimate of *text*'s width in its size: its widest line's
    characters' widths (``_DASH_TW_CHAR_STEPS``)."""
    return max([sum(_DASH_TW_CHAR_STEPS.get(ch, 54) for ch in line)
                for line in str(text or "").split("\n")] or [0]) \
        * _DASH_TW_CHAR_STEP


# ---- Axis titles, ticks and secondary axes -----------------------------------

#: Stata's y-axis title for each histogram scale, measured by exporting
#: `twoway histogram mpg[, percent|frequency|fraction]' to SVG.
_DASH_HIST_YTITLES = {"density": "Density", "fraction": "Fraction",
                      "frequency": "Frequency", "percent": "Percent"}


#: The axis-title properties alternate moves to the outer label row.
_DASH_ALT_TITLE_PROPS = (
    "axis_label", "axis_label_standoff", "axis_label_text_font_size",
    "axis_label_text_color", "axis_label_text_alpha",
    "axis_label_text_font", "axis_label_text_font_style",
    "axis_label_orientation")


def _rarea_closing_edges(x1, y1, x2, y2):
    """rarea's closing edges, unmoved, as :data:`_DASH_CLOSING_EDGE_JS`
    draws them over the first bound's outline (*x1*, *y1*) and the
    second's (*x2*, *y2*) (S3 batch 6): ``(x0, y0, x1, y1)`` float arrays
    as long as *x1*, the edge from the second bound's first point to the
    first's at each paired run's first vertex and from the first's last
    point to the second's last at its last, NaN elsewhere, a run of one
    vertex and an edge of no length left out.  Pure."""
    a = [_dash_float_values(v) for v in (x1, y1, x2, y2)]
    n = len(a[0])
    out = [np.full(n, np.nan) for _ in range(4)]

    def runs(X, Y):
        ok = np.isfinite(X) & np.isfinite(Y)
        r, i = [], 0
        while i < len(X):
            if not ok[i]:
                i += 1
                continue
            j = i
            while j + 1 < len(X) and ok[j + 1]:
                j += 1
            r.append((i, j))
            i = j + 1
        return r
    for (a1, b1), (a2, b2) in zip(runs(a[0], a[1]), runs(a[2], a[3])):
        if b1 <= a1:
            continue
        for at, e in ((a1, (a[2][a2], a[3][a2], a[0][a1], a[1][a1])),
                      (b1, (a[0][b1], a[1][b1], a[2][b2], a[3][b2]))):
            if e[0] == e[2] and e[1] == e[3]:
                continue
            for c, v in zip(out, e):
                c[at] = v
    return tuple(out)


#: A text colour that paints nothing but keeps its text laid out: BokehJS
#: measures an axis's labels and title only while their colour is set and
#: their alpha is not 0 (Text.doit), so an alpha of 0 would drop the space.
_DASH_CLEAR_TEXT = "#00000000"


#: Every canvas text sink the document pass finishes (WP-30 P1.11a), as
#: (Bokeh class, property, how the property holds its text).  twoway draws
#: graph text as typed.  BokehJS 3.8-3.9 typesets a TeX delimiter pair with
#: MathJax in a Title or Label (TextAnnotationView), an axis label or tick
#: override (AxisView), and the Title and axis a ColorBar draws itself.  A
#: Legend's entries and title are DOM text and a tick formatter's map comes
#: back as plain text; they are finished too, so all of a graph's text
#: follows one rule.
_DASH_GRAPH_TEXT_SINKS = (
    ("Title", "text", "text"),
    ("Label", "text", "text"),
    ("Axis", "axis_label", "text"),
    ("Axis", "major_label_overrides", "map"),
    ("ColorBar", "title", "text"),
    ("ColorBar", "major_label_overrides", "map"),
    ("Legend", "title", "text"),
    ("LegendItem", "label", "value"),
    ("CustomJSTickFormatter", "args", "labels"),
    # WP-30 P1.11b: a tooltip's row names are DOM text; they show the
    # characters of graph-text markup without its style.
    ("HoverTool", "tooltips", "tooltips"),
)

#: The attribute the pass sets on each sink model it has finished: a plain
#: Python attribute, never a Bokeh property, so it is not written into the
#: page and a page whose text holds no TeX pair is unchanged.
_DASH_GRAPH_TEXT_DONE = "_dash_graph_text"


def _dash_graph_text_models(fig):
    """The models of *fig* that can hold canvas text, in a fixed order.

    The figure's title, then, for each side list (``above``, ``below``,
    ``left``, ``right``, ``center``), every model in it, followed by its
    ``formatter`` when that is a model (an axis's; a ColorBar's default
    ``"auto"`` is a string) and, for a Legend, each of its items; then
    every ``HoverTool`` of the figure's tools (WP-30 P1.11b: tooltip row
    names).

    It reads only those lists and never calls ``references()``, which
    visits every value of every column: on a 100-panel by() graph of 20,000
    rows a ``references()`` walk took 7.08 s per pass, this one 0.067 s.
    """
    from bokeh.model import Model
    from bokeh.models import HoverTool, Legend

    out = []
    title = getattr(fig, "title", None)
    if isinstance(title, Model):
        out.append(title)
    for side in ("above", "below", "left", "right", "center"):
        for m in getattr(fig, side, None) or []:
            if not isinstance(m, Model):
                continue
            out.append(m)
            fmt = _dash_prop(m, "formatter")
            if isinstance(fmt, Model):
                out.append(fmt)
            if isinstance(m, Legend):
                for it in m.items:
                    if isinstance(it, Model):
                        out.append(it)
    # WP-47 MS-15: the marker labels' Text glyphs, which hold no user
    # text (it is a column) but take the page's plain font.
    for r in getattr(fig, "renderers", None) or []:
        for slot in ("glyph", "selection_glyph", "nonselection_glyph"):
            g = getattr(r, slot, None)
            if isinstance(g, Model) and _DASH_MLABEL_TAG in (
                    getattr(g, "tags", None) or ()):
                out.append(g)
    for tool in getattr(fig, "tools", None) or []:
        if isinstance(tool, HoverTool):
            out.append(tool)
    return out


def _dash_graph_text_props(model):
    """``(property, how)`` for each ``_DASH_GRAPH_TEXT_SINKS`` row *model*
    is an instance of, or ``()``.

    A ``CustomJSTickFormatter`` is a sink only when its ``args`` is exactly
    the tick-label map ``_dash_apply_axis_spec`` writes (one ``labels`` key
    holding a JSON string); the display-format formatter, whose ``args``
    carry ``fmt``, ``kind`` and ``storage``, holds no user text.  WP-30
    P1.5's labels-plus-format formatter (``labels`` beside ``fmt``,
    ``kind`` and ``storage``) is a sink too, for its ``labels``.  Class
    names come only from the constant table, never from the document.
    """
    import bokeh.models as _bm

    out = []
    for cls_name, prop, how in _DASH_GRAPH_TEXT_SINKS:
        cls = getattr(_bm, cls_name, None)
        if cls is None or not isinstance(model, cls):
            continue
        if how == "labels":
            args = getattr(model, prop, None) or {}
            if ("labels" not in args
                    or not set(args) - {"labels"} <= {"fmt", "kind",
                                                      "storage", "dp"}
                    or not isinstance(args["labels"], str)):
                continue
        out.append((prop, how))
    return tuple(out)


def _dash_finish_text_value(value, how):
    """``(new, changed)``: *value* translated as graph text by
    ``_dash_graph_text`` (WP-30 P1.11b), which breaks every TeX delimiter
    pair with ``_dash_inert_tex`` last, read as *how* says the property
    holds its text.

    * ``"text"``: a string; anything else is returned unchanged.
    * ``"map"``: a tick-override mapping; keys and non-string values kept.
    * ``"value"``: a LegendItem label's fixed text (a ``Value``, a dict
      without ``"field"``, or a string), returned as ``{"value": new}``; a
      field label names a column and is returned unchanged.
    * ``"labels"``: a ``CustomJSTickFormatter``'s ``args`` whose
      ``labels`` is the JSON tick-label map; a malformed map is left alone.

    *value* is never mutated, and ``changed`` is False whenever the text
    held no delimiter, so the caller writes nothing and a page without a
    TeX pair is byte-identical.
    """
    return _dash_finish_text_runs(value, how)[:2]


def _dash_plain_font(model, plain):
    """Set *plain* on each text-font property of *model* (``text_font``,
    ``*_text_font``) that is still Bokeh's default ``helvetica`` -- a text
    no font tag names (WP-45 GW-10).  A data-spec property (a LabelSet's)
    takes it as a ``value()``, never as a column name.  Returns the number
    of properties set."""
    from bokeh.core.properties import value as _bk_value

    n = 0
    for p in model.properties():
        if p != "text_font" and not p.endswith("_text_font"):
            continue
        cur = getattr(model, p, None)
        spec = hasattr(cur, "value") and not hasattr(cur, "field")
        if (cur.value if spec else cur) != "helvetica":
            continue
        setattr(model, p, _bk_value(plain) if spec else plain)
        n += 1
    return n


def _dash_finish_graph_text(figures, fonts=None):
    """Draw every canvas text as twoway draws it (WP-30 P1.11a, P1.11b).

    *figures* maps each graph's or by() panel's key to its figure (the
    saved renderer's ``self.figures``; the served ``figures``).  Every model
    of ``_dash_graph_text_models`` that is a ``_DASH_GRAPH_TEXT_SINKS`` sink
    has each of its text properties translated by ``_dash_graph_text`` --
    Stata's graph-text markup ({bf:}, {it:}, {sup:}, {&alpha}, {c 233} ...)
    drawn in Unicode, then every TeX delimiter pair broken by
    ``_dash_inert_tex`` -- and its whole style and font set where the markup
    covers all of a text (``_dash_graph_text_style``).  Each model is marked
    with ``_DASH_GRAPH_TEXT_DONE``, so a second call, or a model shared by
    two figures, is not visited again: the translation is not idempotent,
    and every sink takes raw text exactly once.  Returns the number of
    models whose text changed or whose style was set.

    twoway draws ``$$..$$``, ``\\(..\\)`` and ``\\[..\\]`` in a title,
    note, axis title, tick label, legend key or value label as typed;
    BokehJS would typeset them with MathJax.  The pass runs last in each
    mode: after every figure, by() panel title and shared by() scale is
    built, and, on a saved page, before ``_stale_cue_args`` copies the
    legend text its filter script writes back.  A sink created after the
    pass must be finished and marked by its creator, or carry constant
    text (the stale-cue caption).

    The key names the graph (``<name>`` or ``<name>__by__<i>``) a note
    names.  What one Bokeh text cannot draw (a style on part of a text, a
    raised run with no Unicode form) is noted once per graph and kind of
    text, naming no user text.  Tooltip row names are translated to plain
    characters; glyph renderer names, colour-mapper factors, sources,
    LabelSet, widgets and Divs are never touched.
    """
    from bokeh.models import CustomJSTickFormatter, Legend

    # WP-45 GW-10: graph set svg fontface's face (the "plain" key of
    # _dash_gt_fonts_of; absent under Stata's default Helvetica) draws
    # every text no tag names: each text-font property still at Bokeh's
    # default helvetica takes it, once per model, before the style pass
    # below sets a tagged text's own family.
    plain = (_dash_page_fonts(fonts) or {}).get("plain")
    seen = set()
    styled_fmt = set()
    pending = {}
    n = 0
    for key, fig in list(figures.items()):
        graph = str(key).split("__by__", 1)[0]
        for model in _dash_graph_text_models(fig):
            if id(model) in seen:
                continue
            seen.add(id(model))
            if plain:
                _dash_plain_font(model, plain)
            if getattr(model, _DASH_GRAPH_TEXT_DONE, False):
                continue
            props = _dash_graph_text_props(model)
            if not props:
                continue
            setattr(model, _DASH_GRAPH_TEXT_DONE, True)
            touched = False
            if isinstance(model, Legend):
                res = []
                for it in model.items:
                    if not getattr(it, _DASH_GRAPH_TEXT_DONE, False):
                        res.extend(_dash_finish_text_runs(it.label,
                                                          "value")[2])
                kind, flags, applied = _dash_graph_text_style(
                    model, "items", res, fig, fonts)
                touched = touched or applied
                if kind and flags:
                    pending.setdefault((graph, kind), set()).update(flags)
            for prop, how in props:
                new, diff, res = _dash_finish_text_runs(getattr(model, prop),
                                                        how)
                if diff:
                    setattr(model, prop, new)
                    touched = True
                kind, flags, applied = _dash_graph_text_style(
                    model, prop, res, fig, fonts)
                if applied:
                    touched = True
                    if prop == "major_label_overrides":
                        fmt = getattr(model, "formatter", None)
                        if fmt is not None:
                            styled_fmt.add(id(fmt))
                if (isinstance(model, CustomJSTickFormatter)
                        and id(model) in styled_fmt):
                    flags.discard("inline")
                if kind and flags:
                    pending.setdefault((graph, kind), set()).update(flags)
            if touched:
                n += 1
    for (graph, kind), flags in pending.items():
        _dash_graph_text_note(f"graph '{_dash_display(graph)}'", kind, flags)
    return n

# ---------------------------------------------------------------------------
# Stata's graph-text markup (WP-30 P1.11b).  twoway reads {bf:}, {it:},
# {sup:}/{sub:}, the font tags, {&name} symbols and {c ...} characters in
# every text it draws (graph_text.sthlp); dash draws them as twoway does.
# The three tables below are transcribed from twoway 19.5's own SVG
# (test/fixtures/graph_text_truth.json, scripts/extract_graph_text_truth.do);
# every non-ASCII character is written as an escape so look-alikes (Greek
# Alpha against Latin A) can be reviewed.
# ---------------------------------------------------------------------------
#: The 148 ``{&name}`` symbols of graph_text.sthlp.
_DASH_GT_SYMBOLS = {
    "Alpha": "\u0391", "Beta": "\u0392", "Chi": "\u03a7", "Delta": "\u0394",
    "Epsilon": "\u0395", "Eta": "\u0397", "Gamma": "\u0393",
    "Iota": "\u0399", "Kappa": "\u039a", "Lambda": "\u039b", "Mu": "\u039c",
    "Nu": "\u039d", "Omega": "\u03a9", "Omicron": "\u039f", "Phi": "\u03a6",
    "Pi": "\u03a0", "Prime": "\u2033", "Psi": "\u03a8", "Rho": "\u03a1",
    "Sigma": "\u03a3", "Tau": "\u03a4", "Theta": "\u0398",
    "Upsilon": "\u03a5", "Xi": "\u039e", "Zeta": "\u0396",
    "alefsym": "\u2135", "alpha": "\u03b1", "amp": "&", "and": "\u2227",
    "ang": "\u2220", "angle": "\u2220", "asymp": "\u2248", "beta": "\u03b2",
    "bull": "\u2022", "bullet": "\u2022", "cap": "\u2229", "chi": "\u03c7",
    "clubs": "\u2663", "cong": "\u2245", "copy": "\u00a9",
    "copyright": "\u00a9", "crarr": "\u21b5", "cup": "\u222a",
    "dArr": "\u21d3", "darr": "\u2193", "degree": "\u00b0",
    "delta": "\u03b4", "diamond": "\u25ca", "diamonds": "\u2666",
    "diams": "\u2666", "dot": "\u22c5", "element": "\u2208",
    "ellipsis": "\u2026", "empty": "\u2205", "epsilon": "\u03b5",
    "equiv": "\u2261", "eta": "\u03b7", "exist": "\u2203", "fnof": "\u0192",
    "forall": "\u2200", "frasl": "\u2044", "function": "\u0192",
    "gamma": "\u03b3", "ge": "\u2265", "gt": ">", "hArr": "\u21d4",
    "harr": "\u2194", "hearts": "\u2665", "hellip": "\u2026",
    "image": "\u2111", "imaginary": "\u2111", "infin": "\u221e",
    "infinity": "\u221e", "int": "\u222b", "integral": "\u222b",
    "intersect": "\u2229", "iota": "\u03b9", "isin": "\u2208",
    "kappa": "\u03ba", "lArr": "\u21d0", "lambda": "\u03bb",
    "larr": "\u2190", "le": "\u2264", "lowast": "\u2217", "loz": "\u25ca",
    "lozenge": "\u25ca", "lt": "<", "minus": "\u2212", "mu": "\u03bc",
    "nabla": "\u2207", "ne": "\u2260", "notin": "\u2209", "nsub": "\u2284",
    "nsubset": "\u2284", "nu": "\u03bd", "omega": "\u03c9",
    "omicron": "\u03bf", "oplus": "\u2295", "or": "\u2228",
    "orthog": "\u22a5", "otimes": "\u2297", "part": "\u2202",
    "perp": "\u22a5", "phi": "\u03c6", "pi": "\u03c0", "piv": "\u03d6",
    "plusminus": "\u00b1", "plusmn": "\u00b1", "prime": "\u2032",
    "prod": "\u220f", "prop": "\u221d", "psi": "\u03c8", "rArr": "\u21d2",
    "radic": "\u221a", "rarr": "\u2192", "real": "\u211c", "reg": "\u00ae",
    "rho": "\u03c1", "sdot": "\u22c5", "sigma": "\u03c3",
    "sigmaf": "\u03c2", "sim": "\u223c", "spades": "\u2660",
    "sqrt": "\u221a", "sub": "\u2282", "sube": "\u2286", "subset": "\u2282",
    "subsete": "\u2286", "sum": "\u2211", "sup": "\u2283", "supe": "\u2287",
    "superset": "\u2283", "supersete": "\u2287", "tau": "\u03c4",
    "there4": "\u2234", "therefore": "\u2234", "theta": "\u03b8",
    "thetasym": "\u03d1", "trade": "\u2122", "trademark": "\u2122",
    "uArr": "\u21d1", "uarr": "\u2191", "union": "\u222a",
    "upsih": "\u03d2", "upsilon": "\u03c5", "weierp": "\u2118",
    "xi": "\u03be", "zeta": "\u03b6",
}
#: The ``{c name}`` characters of smcl.sthlp, as twoway draws them.
_DASH_GT_CNAMES = {
    "'g": "`", ")-": "}", "+": "+", "-": "-", "-(": "{", "A'": "\u00c1",
    "A'g": "\u00c0", "A:": "\u00c4", "AE": "\u00c6", "A^": "\u00c2",
    "A~": "\u00c3", "BLC": "+", "BRC": "+", "BT": "-", "C,": "\u00c7",
    "E'": "\u00c9", "E'g": "\u00c8", "E:": "\u00cb", "E^": "\u00ca",
    "I'": "\u00cd", "I'g": "\u00cc", "I:": "\u00cf", "I^": "\u00ce",
    "L-": "\u00a3", "LT": "|", "N~": "\u00d1", "O'": "\u00d3",
    "O'g": "\u00d2", "O/": "\u00d8", "O:": "\u00d6", "O^": "\u00d4",
    "O~": "\u00d5", "RT": "|", "S|": "$", "TLC": "+", "TRC": "+", "TT": "-",
    "U'": "\u00da", "U'g": "\u00d9", "U:": "\u00dc", "U^": "\u00db",
    "Y'": "\u00dd", "Y=": "\u00a5", "a'": "\u00e1", "a'g": "\u00e0",
    "a:": "\u00e4", "a^": "\u00e2", "ae": "\u00e6", "a~": "\u00e3",
    "c,": "\u00e7", "e'": "\u00e9", "e'g": "\u00e8", "e:": "\u00eb",
    "e^": "\u00ea", "i'": "\u00ed", "i'g": "\u00ec", "i:": "\u00ef",
    "i^": "\u00ee", "n~": "\u00f1", "o'": "\u00f3", "o'g": "\u00f2",
    "o/": "\u00f8", "o:": "\u00f6", "o^": "\u00f4", "o~": "\u00f5",
    "r!": "\u00a1", "r?": "\u00bf", "ss": "\u00df", "u'": "\u00fa",
    "u'g": "\u00f9", "u:": "\u00fc", "u^": "\u00fb", "y'": "\u00fd",
    "y:": "\u00ff", "|": "|",
}
#: What ``{stSymbol:}`` draws for each printable ASCII character it
#: changes.
_DASH_GT_STSYMBOL = {
    "'": "\u220d", "*": "\u2217", "-": "\u2212", "@": "\u2245",
    "A": "\u0391", "B": "\u0392", "C": "\u03a7", "D": "\u0394",
    "E": "\u0395", "F": "\u03a6", "G": "\u0393", "H": "\u0397",
    "I": "\u0399", "J": "\u03d1", "K": "\u039a", "L": "\u039b",
    "M": "\u039c", "N": "\u039d", "O": "\u039f", "P": "\u03a0",
    "Q": "\u0398", "R": "\u03a1", "S": "\u03a3", "T": "\u03a4",
    "U": "\u03a5", "V": "\u03c2", "W": "\u03a9", "X": "\u039e",
    "Y": "\u03a8", "Z": "\u0396", "^": "\u22a5", "a": "\u03b1",
    "b": "\u03b2", "c": "\u03c7", "d": "\u03b4", "e": "\u03b5",
    "f": "\u03c6", "g": "\u03b3", "h": "\u03b7", "i": "\u03b9",
    "j": "\u03d5", "k": "\u03ba", "l": "\u03bb", "m": "\u03bc",
    "n": "\u03bd", "o": "\u03bf", "p": "\u03c0", "q": "\u03b8",
    "r": "\u03c1", "s": "\u03c3", "t": "\u03c4", "u": "\u03c5",
    "v": "\u03d6", "w": "\u03c9", "x": "\u03be", "y": "\u03c8",
    "z": "\u03b6", "~": "\u223c",
}

#: Unicode superscript and subscript forms: a raised or lowered run is drawn
#: with them when every one of its characters has one.
_DASH_GT_SUP = {
    "0": "⁰", "1": "¹", "2": "²", "3": "³",
    "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷",
    "8": "⁸", "9": "⁹", "+": "⁺", "-": "⁻",
    "−": "⁻", "=": "⁼", "(": "⁽", ")": "⁾",
    "n": "ⁿ", "i": "ⁱ",
}
_DASH_GT_SUB = {
    "0": "₀", "1": "₁", "2": "₂", "3": "₃",
    "4": "₄", "5": "₅", "6": "₆", "7": "₇",
    "8": "₈", "9": "₉", "+": "₊", "-": "₋",
    "−": "₋", "=": "₌", "(": "₍", ")": "₎",
    # The lowered Latin letters Unicode has (estat grangerplot's
    # {&beta}{subscript:t}, 13dec2026).
    "a": "\u2090", "e": "\u2091", "h": "\u2095", "i": "\u1d62",
    "j": "\u2c7c", "k": "\u2096", "l": "\u2097", "m": "\u2098",
    "n": "\u2099", "o": "\u2092", "p": "\u209a", "r": "\u1d63",
    "s": "\u209b", "t": "\u209c", "u": "\u1d64", "v": "\u1d65",
    "x": "\u2093",
}

#: The CSS families the three Stata font tags draw in (a ``graph set``
#: font is not read; P2.22).
_DASH_GT_FONTS = {
    "stSans": "Helvetica, Arial, sans-serif",
    "stSerif": "Times, Times New Roman, serif",
    "stMono": "Courier, Courier New, monospace",
}

def _dash_page_fonts(fonts=None):
    """*fonts* when given; else the families of the generated app's one
    page (its ``_DASH_MAPPER``, set by ``_dash_page_settings`` from the
    app's own spec); else ``_DASH_GT_FONTS``.  The saved renderer passes
    its page's (WP-31 G2)."""
    if fonts:
        return fonts
    return (getattr(globals().get("_DASH_MAPPER"), "_dash_gt_fonts", None)
            or _DASH_GT_FONTS)


def _dash_gt_fonts_of(build_options):
    """The CSS family each Stata font tag draws in for one page (WP-31
    G2): ``_DASH_GT_FONTS`` with the face ``graph set svg fontfacesans``,
    ``fontfaceserif`` and ``fontfacemono`` name (dash.ado reads them with
    ``translator query gph2svg`` into *build_options*) put first.  A face
    that is not plain text (letters, digits, blanks, ``-``, ``_``, ``.``;
    at most 64 characters) is not read.

    WP-45 GW-10: ``graph set svg fontface``, the face for text no tag
    names (svg_options.sthlp), read the same way, is the ``"plain"`` key
    -- the face, then the {stSans} family -- unless it is Helvetica,
    Stata's default, which Bokeh's own ``helvetica`` already draws; then
    there is no ``"plain"`` key and no text changes."""
    out = dict(_DASH_GT_FONTS)
    bo = build_options if isinstance(build_options, dict) else {}

    def _face(key):
        face = str(bo.get(key, "") or "").strip()
        if (not face or len(face) > 64
                or not re.fullmatch(r"[A-Za-z0-9 ._-]+", face)):
            return ""
        return face

    for tag, key in (("stSans", "fontfacesans"), ("stSerif", "fontfaceserif"),
                     ("stMono", "fontfacemono")):
        face = _face(key)
        if not face:
            continue
        rest = [f.strip() for f in out[tag].split(",")
                if f.strip().lower() != face.lower()]
        out[tag] = ", ".join([face] + rest)
    face = _face("fontface")
    if face and face.lower() != "helvetica":
        rest = [f.strip() for f in _DASH_GT_FONTS["stSans"].split(",")
                if f.strip().lower() != face.lower()]
        out["plain"] = ", ".join([face] + rest)
    return out


#: Each style tag: (dimension, value).  Bold and italic share one dimension
#: (twoway: the innermost wins), as do raised and lowered.
_DASH_GT_TAGS = {
    "bf": ("style", "bold"), "it": ("style", "italic"),
    "sup": ("level", 1), "superscript": ("level", 1),
    "sub": ("level", -1), "subscript": ("level", -1),
    "stSans": ("font", "Helvetica, Arial, sans-serif"),
    "stSerif": ("font", "Times, Times New Roman, serif"),
    "stMono": ("font", "Courier, Courier New, monospace"),
    "stSymbol": ("font", "symbol"),
}

#: The SMCL directives twoway's graph text reads beyond graph_text.sthlp's
#: (WP-31 E9, test/fixtures/smcl_text_truth.json): name -> (kind, the
#: largest count twoway reads; a larger count is drawn as typed).
_DASH_GT_SMCL = {
    "hline": ("hline", 255), "space": ("space", 255), "dup": ("dup", 999),
    "center": ("center", 255), "rcenter": ("rcenter", 255),
    "right": ("right", None), "col": ("col", 255),
    "cmd": ("pass", None), "hi": ("pass", None),
    # The Results window's colours and {bind:}, which Stata's own graphs
    # write (power, gsdesign: measured 12dec2026, the text is drawn).
    "txt": ("pass", None), "res": ("pass", None), "bind": ("pass", None),
    "browse": ("link", None), "help": ("link", None),
    "stata": ("link", None),
}

#: twoway reads a graph text's SMCL on a line of 254 columns and draws only
#: the last piece the line wraps into (continuations are "> " and 252
#: characters; smcl_text_truth.json plain300, dup500, dup999).
_DASH_GT_LINE_WIDTH = 254

#: The characters SMCL expansions may add to one line of text (WP-31 E9,
#: D-42b); past it the rest of an expansion is dropped and noted.
_DASH_GT_TEXT_BUDGET = 4000

#: Where the pass writes a whole text's style and font: (Bokeh class, text
#: property, style property, font property, the kind of text a note names).
_DASH_GT_STYLE_PROPS = (
    ("Title", "text", "text_font_style", "text_font",
     "title, subtitle, note or caption"),
    ("Label", "text", "text_font_style", "text_font",
     "title, subtitle, note or caption"),
    ("Axis", "axis_label", "axis_label_text_font_style",
     "axis_label_text_font", "axis title"),
    ("Axis", "major_label_overrides", "major_label_text_font_style",
     "major_label_text_font", "tick label"),
    ("ColorBar", "title", "title_text_font_style", "title_text_font",
     "colour key title"),
    ("ColorBar", "major_label_overrides", "major_label_text_font_style",
     "major_label_text_font", "tick label"),
    ("Legend", "title", "title_text_font_style", "title_text_font",
     "legend key or title"),
    ("Legend", "items", "label_text_font_style", "label_text_font",
     "legend key or title"),
    ("LegendItem", "label", None, None, "legend key or title"),
    ("CustomJSTickFormatter", "args", None, None, "tick label"),
)


def _dash_gt_char(code):
    """The character ``{c code}`` draws (1-255), as twoway 19.5 writes it.

    1-127 and 160-255 are that code point (the C0 controls and DEL are kept,
    as twoway writes them raw: register A34, ratified 06oct2026 "Mirror
    twoway"); 128-159 follow cp1252, and the five codes cp1252 leaves
    undefined (129, 141, 143, 144, 157) stay the C1 code point.  0 gives
    None: ``{c 0}`` cuts the text off (``_dash_graph_text_runs``).
    """
    if code <= 0:
        return None
    if 128 <= code <= 159:
        try:
            return bytes([code]).decode("cp1252")
        except UnicodeDecodeError:
            return chr(code)
    return chr(code)


def _dash_gt_head(head, term):
    """The meaning of one ``{head<term>`` directive (*term* ``":"`` or
    ``"}"``), as twoway reads it:

    * ``("open", dim, value)`` / ``("set", dim, value)``: a style, level or
      font tag (``{bf:`` wraps text to its brace; ``{bf}`` holds to the end
      of the line).  ``{fontface "name"}`` keeps only ``[A-Za-z0-9 _-]``,
      at most 64 characters, so nothing but a name reaches the CSS.
    * ``("emit", text)``: a ``{&name}`` symbol or a ``{c #}``, ``{c 0x#}``,
      ``{char #}`` or ``{c name}`` character.
    * ``("cut",)``: ``{c 0}`` (also ``{c 00}``, ``{char 0}``; ``{c 0x0}``
      is drawn as typed, measured).
    * ``("unit",)``: an unknown ``{...}``, drawn as typed.
    * ``("frame",)``: an unknown ``{...:``, drawn as typed with its text
      still read.
    * The SMCL directives of ``_DASH_GT_SMCL`` (``_dash_gt_smcl_head``).

    Names are case-sensitive; blanks around the head are ignored.  The
    digit caps keep int parsing linear (a 5,000-digit code is literal).
    """
    h = head.strip(" \t")
    tag = _DASH_GT_TAGS.get(h)
    if tag is not None:
        # The three font tags travel by name (WP-31 E9, DECISIONS A27);
        # _dash_graph_text_style maps the name to its CSS family.
        val = h if h in _DASH_GT_FONTS else tag[1]
        return ("open" if term == ":" else "set", tag[0], val)
    smcl = _dash_gt_smcl_head(h, term)
    if smcl is not None:
        return smcl
    m = re.fullmatch(r'fontface[ \t]+(?:"([^"]*)"|([^\s"]+))', h)
    if m:
        name = m.group(1) if m.group(1) is not None else m.group(2)
        name = re.sub(r"[^A-Za-z0-9 _-]", "", name)[:64].strip()
        return ("open" if term == ":" else "set", "font", name or None)
    if term != "}":
        return ("frame",)
    m = re.fullmatch(r"&([A-Za-z0-9]+)", h)
    if m:
        sym = _DASH_GT_SYMBOLS.get(m.group(1))
        return ("emit", sym) if sym is not None else ("unit",)
    m = re.fullmatch(r"(?:c|char)[ \t]+(\S+)", h)
    if m:
        arg = m.group(1)
        code = None
        if re.fullmatch(r"[0-9]{1,6}", arg):
            code = int(arg)
            if code == 0:
                return ("cut",)
        elif re.fullmatch(r"0x[0-9a-fA-F]{1,6}", arg):
            code = int(arg[2:], 16)
            if code == 0:
                return ("unit",)
        if code is not None:
            return ("emit", _dash_gt_char(code)) if code <= 255 else ("unit",)
        ch = _DASH_GT_CNAMES.get(arg)
        if ch is not None:
            return ("emit", ch)
    return ("unit",)


def _dash_gt_smcl_head(h, term):
    """The meaning of an SMCL head of ``_DASH_GT_SMCL`` (*h* stripped), as
    twoway 19.5 draws it (WP-31 E9, test/fixtures/smcl_text_truth.json),
    or None when *h* names none:

    * ``{hline #}``: ``("grow", "-" * #)``; ``{hline}`` ``("fill", "-")``
      (hyphens to column 254); ``{space #}`` ``("grow", " " * #)``.
    * ``{dup #:`` ``("dup", #)``; ``{center:`` / ``{center #:``
      ``("center", None | #, "c")``, ``{rcenter:`` / ``{rcenter #:``
      the same with ``"r"`` (the odd blank on the left), ``{right:``
      ``("center", None, "right")`` (the text ends at column 254;
      ``{right #:`` is drawn as typed); ``{col #}`` ``("col", #)``, blanks
      to column # (never back); ``{col #:`` ``("colfill", #)``, the text
      repeated whole until the next column is # or past it, none when it
      already is (S3 batch 6, D80: marker_fidelity_truth.json X01-X15).
    * ``{cmd:`` ``{hi:`` and a link's ``{browse u:`` ``{help x:``
      ``{stata c:`` ``("pass",)``: the text in the enclosing style;
      ``{cmd}`` ``{hi}`` ``("drop",)``: nothing.
    * ``{browse u}`` ``{help x}`` ``{stata c}``: ``("emit", argument)``,
      one pair of enclosing double quotes removed.

    A count past the directive's bound (255, ``{dup}`` 999; ``{col}``'s 255
    is assumed from the others: ``{col 255}`` was measured), a count on a
    directive that takes none, a missing one (``{space}``, ``{dup:``) or
    the wrong terminator is drawn as typed: ``("unit",)`` or
    ``("frame",)``.  Digits are capped at 6 so int parsing stays linear.
    """
    m = re.fullmatch(r"([a-z]+)(?:[ \t]+(.*))?", h, re.S)
    if m is None or m.group(1) not in _DASH_GT_SMCL:
        return None
    kind, top = _DASH_GT_SMCL[m.group(1)]
    arg = (m.group(2) or "").strip(" \t")
    typed = ("frame",) if term == ":" else ("unit",)
    if kind == "pass":
        if arg:
            return typed
        return ("pass",) if term == ":" else ("drop",)
    if kind == "link":
        if not arg:
            return typed
        if term == ":":
            return ("pass",)
        if len(arg) >= 2 and arg[0] == '"' and arg[-1] == '"':
            arg = arg[1:-1]
        return ("emit", arg)
    count = None
    if kind == "right" and arg:
        return typed
    if arg:
        if not re.fullmatch(r"[0-9]{1,6}", arg):
            return typed
        count = int(arg)
        if count > top:
            return typed
    if kind == "hline":
        if term != "}":
            return typed
        return ("fill", "-") if count is None else ("grow", "-" * count)
    if kind == "space":
        if term != "}" or count is None:
            return typed
        return ("grow", " " * count)
    if kind == "dup":
        if term != ":" or count is None:
            return typed
        return ("dup", count)
    if kind == "col":
        if count is None:
            return typed
        return ("col", count) if term == "}" else ("colfill", count)
    if term != ":":
        return typed
    return ("center", count, {"center": "c", "rcenter": "r"}.get(kind, kind))


def _dash_gt_column(total):
    """The column a line of *total* characters ends at once twoway's
    254-column line has wrapped it ("> " opens each continuation)."""
    w = _DASH_GT_LINE_WIDTH
    if total <= w:
        return total
    return 2 + (total - w - 1) % (w - 2) + 1


def _dash_graph_text_runs(line, flags=None, wrap=True):
    """The styled runs twoway draws for one line of graph text: a list of
    ``(text, style, level, font)``, *style* ``"normal"``, ``"bold"`` or
    ``"italic"``, *level* -1, 0 or 1, *font* None, a CSS family or
    ``"symbol"``.

    The grammar, measured on twoway 19.5 (test/fixtures/graph_text_truth.
    json): a directive is ``{``, optional blanks, a case-sensitive name,
    optional blanks, then ``:`` (it wraps text up to its matching ``}``) or
    ``}`` (a tag then holds to the end of the line, inside the tag that
    encloses it).  An unknown ``{name}`` is literal text; an unknown
    ``{name:`` is a literal frame whose text is still read and whose ``}``
    is printed; an unclosed tag is literal; bold and italic exclude each
    other and the innermost tag wins in each of style, level and font.
    ``{c -(}`` and ``{c )-}`` draw braces that are never read again.  The
    C0/C1 control codes ``{c #}`` names are kept as those characters
    (register A34, ratified 06oct2026 "Mirror twoway").  ``{c 0}`` cuts off
    the rest of its own styled run: what follows it is dropped until the
    next tag opens, closes or is set (measured 08oct2026: ``a{c 0}b{bf:c}d``
    draws ``a``, bold ``c``, ``d``).  The SMCL directives of
    ``_DASH_GT_SMCL`` are expanded as twoway draws them (WP-31 E9,
    ``_dash_gt_smcl_head``): ``{dup #:t}`` repeats t's runs, ``{col #:t}``
    repeats them up to column #, ``{center:t}``
    and ``{rcenter:t}`` pad t to the middle of what is left of the
    254-column line, ``{right:t}`` to its end, ``{col #}`` to column #, a link's
    quoted argument may hold ``:``.  The expansions of one line add at most
    ``_DASH_GT_TEXT_BUDGET`` characters; past it the rest is dropped and
    ``"cut"`` is added to *flags* (a set, when given).  With *wrap*, a line
    longer than 254 characters keeps only the last piece twoway's line
    wraps it into, after ``"> "``; without it (dash's own DOM text) the
    whole line is kept.  ``{ccl name}`` is expanded by dash.ado before
    the text gets here.  One documented difference: a symbol inside
    ``{stSymbol:}`` is drawn as itself.

    Two passes over the positions of ``{``, ``}`` and ``:`` only, no
    recursion, pieces joined once: linear in the text's length (100,000
    ``{`` in about 0.03 s).  Not idempotent: never call it on its output.
    """
    from bisect import bisect_right as _bisect_right

    s = str(line)
    sp = [m.start() for m in re.finditer(r"[{}:]", s)]
    n = len(sp)
    quotes = None
    # Pass 1: pair each directive with its terminator and each ':' frame
    # with the '}' that closes it.
    acts = {}
    closed = set()
    stack = []
    k = 0
    while k < n:
        p = sp[k]
        c = s[p]
        if c == "{" and k + 1 < n and s[sp[k + 1]] in ":}":
            q = sp[k + 1]
            if (s[q] == ":" and k + 2 < n and sp[k + 2] == q + 1
                    and s[q + 1] == "}"):
                # A character name ending in ':' ({c a:}, {c u:}).
                a2 = _dash_gt_head(s[p + 1:q + 1], "}")
                if a2[0] == "emit":
                    acts[p] = (a2, q + 1, 3)
                    k += 3
                    continue
            j = k + 1
            if (s[q] == ":" and s.count('"', p + 1, q) % 2
                    and re.match(r"[ \t]*(?:browse|help|stata)[ \t]",
                                 s[p + 1:q])):
                # A link's quoted argument holds ':' ({browse "https:..."}):
                # the directive ends at the first ':' or '}' after its
                # closing quote (WP-31 E9).
                if quotes is None:
                    quotes = [m.start() for m in re.finditer('"', s)]
                e = _bisect_right(quotes, q)
                if e < len(quotes):
                    j = _bisect_right(sp, quotes[e], k + 1)
                    if j < n and s[sp[j]] in ":}":
                        q = sp[j]
                    else:
                        j = k + 1
            acts[p] = (_dash_gt_head(s[p + 1:q], s[q]), q, j - k + 1)
            if s[q] == ":":
                stack.append(p)
            k = j + 1
            continue
        if c == "}" and stack:
            closed.add(stack.pop())
        k += 1
    # Pass 2: emit text in the current state.  *tot* counts the characters
    # emitted, *grown* those the SMCL expansions added (the budget).
    budget = _DASH_GT_TEXT_BUDGET
    sym = None
    state = ("normal", 0, None)
    frames = []
    out = []
    cut = False
    over = False
    tot = 0
    grown = 0
    pos = 0
    k = 0
    while k <= n:
        p = sp[k] if k < n else len(s)
        if p > pos and not cut:
            t = s[pos:p]
            if state[2] == "symbol":
                if sym is None:
                    sym = str.maketrans(_DASH_GT_STSYMBOL)
                t = t.translate(sym)
            out.append((state, t))
            tot += len(t)
        if k == n:
            break
        c = s[p]
        lit = None
        step = 1
        nxt = p + 1
        if c == "{" and p in acts:
            act, q, step = acts[p]
            nxt = q + 1
            kind = act[0]
            if kind in ("grow", "fill", "col"):
                # An expansion ({hline #}, {hline}, {space #}, {col #}):
                # counted.
                if kind == "fill":
                    want = max(0, _DASH_GT_LINE_WIDTH - _dash_gt_column(tot))
                elif kind == "col":
                    want = max(0, act[1] - 1 - _dash_gt_column(tot))
                    act = (kind, " ")
                else:
                    want = len(act[1])
                room = max(0, budget - grown)
                if want > room:
                    want = room
                    over = True
                lit = act[1][:1] * want
                grown += want
            elif s[q] == ":":
                extra = None
                if kind == "dup" and p in closed:
                    extra = ("dup", len(out), tot, act[1])
                elif kind == "colfill" and p in closed:
                    # How many copies are known once the text's length is.
                    extra = ("colfill", len(out), tot, act[1])
                elif kind == "center" and p in closed:
                    extra = ("center", len(out), tot, act[1], act[2])
                    out.append((state, ""))
                if p in closed and kind in ("open", "pass", "dup",
                                            "colfill", "center"):
                    frames.append((state, False, extra))
                    cut = False
                elif p in closed:
                    lit = s[p:q + 1]
                    frames.append((state, True, None))
                else:
                    lit = s[p:q + 1]
            elif kind in ("set", "drop"):
                cut = False
            elif kind == "emit":
                lit = act[1]
            elif kind == "cut":
                cut = True
            else:
                lit = s[p:q + 1]
            if kind in ("open", "set") and (kind == "set" or p in closed):
                if act[1] == "style":
                    state = (act[2], state[1], state[2])
                elif act[1] == "level":
                    state = (state[0], act[2], state[2])
                else:
                    state = (state[0], state[1], act[2])
        elif c == "}" and frames:
            saved, literal, extra = frames.pop()
            if literal:
                lit = "}"
            else:
                cut = False
            if extra is not None and extra[0] == "colfill":
                # {col #:t}: t whole, until the next column, past what is
                # already written, is # or beyond (none when it is).
                _, i0, t0, want = extra
                size = tot - t0
                need = want - 1 - _dash_gt_column(t0)
                times = -(-need // size) if size and need > 0 else 0
                extra = ("dup", i0, t0, times)
            if extra is not None and extra[0] == "dup":
                _, i0, t0, times = extra
                seg = out[i0:]
                size = tot - t0
                if times == 0:
                    del out[i0:]
                    tot = t0
                elif size and times > 1:
                    room = max(0, budget - grown)
                    copies = times - 1
                    if size * copies > room:
                        copies = room // size
                        over = True
                    out.extend(seg * copies)
                    tot += size * copies
                    grown += size * copies
            elif extra is not None:
                _, i0, t0, width, how = extra
                size = tot - t0
                odd = 1 if how == "r" else 0
                if how == "right":
                    left = max(0, _DASH_GT_LINE_WIDTH
                               - _dash_gt_column(t0) - size)
                    right = 0
                elif width is None:
                    left = max(0, (_DASH_GT_LINE_WIDTH - _dash_gt_column(t0)
                                   - size + odd) // 2)
                    right = 0
                else:
                    left = max(0, (width - size + odd) // 2)
                    right = max(0, width - size - left)
                room = max(0, budget - grown)
                if left + right > room:
                    left = min(left, room)
                    right = min(right, room - left)
                    over = True
                grown += left + right
                out[i0] = (out[i0][0], " " * left)
                tot += left
                if right:
                    out.append((saved, " " * right))
                    tot += right
            state = saved
        else:
            lit = c
        if lit and not cut:
            out.append((state, lit))
            tot += len(lit)
        pos = nxt
        k += step
    if over and flags is not None:
        flags.add("cut")
    if wrap and tot > _DASH_GT_LINE_WIDTH:
        # Only the last piece of twoway's wrapped line is drawn.
        keep = _dash_gt_column(tot) - 2
        tail = []
        for st, t in reversed(out):
            if not t:
                continue
            if len(t) >= keep:
                tail.append((st, t[len(t) - keep:]))
                break
            tail.append((st, t))
            keep -= len(t)
        tail.reverse()
        out = [(tail[0][0], "> ")] + tail
    runs = []
    for st, t in out:
        if not t:
            continue
        if runs and runs[-1][0] == st:
            runs[-1][1].append(t)
        else:
            runs.append((st, [t]))
    return [("".join(pieces), st[0], st[1], st[2]) for st, pieces in runs]


def _dash_graph_text_parts(text, wrap=True):
    """``(plain, style, font, flags)``: graph text as one Bokeh text draws
    it.

    Each line is read by ``_dash_graph_text_runs``.  A raised or lowered run
    is written in Unicode superscript or subscript characters when every
    character has one, else kept on the line and flagged ``"level"``.  Over
    the runs that hold a non-blank character, one style gives *style*
    (None for normal) and one font gives *font*; several give None and the
    flag ``"inline"`` (one text model has one style and font: register
    A31).  An expansion cut at ``_DASH_GT_TEXT_BUDGET`` adds ``"cut"``.
    *wrap* keeps each line's last piece of twoway's 254-column line
    (``_dash_graph_text_runs``).  *flags* is a sorted tuple.
    """
    s = str(text)
    if "{" not in s and (not wrap or len(s) <= _DASH_GT_LINE_WIDTH or all(
            len(x) <= _DASH_GT_LINE_WIDTH for x in s.split("\n"))):
        return s, None, None, ()
    styles = set()
    fonts = set()
    flags = set()
    lines = []
    for line in s.split("\n"):
        pieces = []
        for t, st, lv, ft in _dash_graph_text_runs(line, flags, wrap):
            if lv:
                table = _DASH_GT_SUP if lv > 0 else _DASH_GT_SUB
                if all(ch in table or ch.isspace() for ch in t):
                    t = "".join(table.get(ch, ch) for ch in t)
                else:
                    flags.add("level")
            pieces.append(t)
            if t.strip():
                styles.add(st)
                fonts.add(None if ft == "symbol" else ft)
        lines.append("".join(pieces))
    style = None
    font = None
    if len(styles) == 1:
        style = next(iter(styles))
        style = None if style == "normal" else style
    elif len(styles) > 1:
        flags.add("inline")
    if len(fonts) == 1:
        font = next(iter(fonts))
    elif len(fonts) > 1:
        flags.add("inline")
    return "\n".join(lines), style, font, tuple(sorted(flags))


def _dash_graph_text(text):
    """``(text, style, font, flags)`` for a canvas sink: the translation of
    ``_dash_graph_text_parts`` with ``_dash_inert_tex`` applied last, so
    translated characters (``{c S|}{c S|}``) cannot assemble a TeX pair."""
    plain, style, font, flags = _dash_graph_text_parts(text)
    return _dash_inert_tex(plain), style, font, flags


def _dash_graph_text_plain(text):
    """The characters of graph text without its style and font (a filter
    title, a dropdown option, a tooltip row name).  Text holding no ``{`` is
    returned unchanged.  dash's own DOM text is not cut to twoway's
    254-column line (WP-31 E9)."""
    s = str(text)
    if "{" not in s:
        return s
    return _dash_graph_text_parts(s, wrap=False)[0]


def _dash_finish_text_runs(value, how):
    """``(new, changed, results)``: *value* translated as graph text, read
    as *how* says the property holds its text (``_dash_finish_text_value``'s
    four kinds, plus ``"tooltips"``), and the ``_dash_graph_text`` tuple of
    every text it translated.

    * ``"text"``: a string.  ``"map"``: a tick-override mapping (keys and
      non-string values kept).  ``"value"``: a LegendItem's fixed label,
      returned as ``{"value": new}``; a field label is left alone.
      ``"labels"``: a ``CustomJSTickFormatter``'s ``args`` holding the JSON
      tick-label map.  ``"tooltips"``: a HoverTool's ``(label, field)``
      list, each label as plain characters (DOM text), fields untouched; a
      template string is left alone.

    *value* is never mutated; ``changed`` is False when nothing changed.
    """
    if how == "text":
        if isinstance(value, str):
            r = _dash_graph_text(value)
            return r[0], r[0] != value, [r]
        return value, False, []
    if how == "map":
        if not value:
            return value, False, []
        old = dict(value)
        new = {}
        res = []
        for k, v in old.items():
            if isinstance(v, str):
                r = _dash_graph_text(v)
                res.append(r)
                new[k] = r[0]
            else:
                new[k] = v
        return new, new != old, res
    if how == "value":
        text = None
        if isinstance(value, str):
            text = value
        elif isinstance(value, dict):
            if "field" not in value and isinstance(value.get("value"), str):
                text = value["value"]
        elif isinstance(getattr(value, "value", None), str):
            text = value.value
        if text is None:
            return value, False, []
        r = _dash_graph_text(text)
        if r[0] == text:
            return value, False, [r]
        return {"value": r[0]}, True, [r]
    if how == "labels":
        if not value:
            return value, False, []
        args = dict(value)
        raw = args.get("labels")
        if not isinstance(raw, str):
            return value, False, []
        try:
            labels = json.loads(raw)
        except (TypeError, ValueError):
            return value, False, []
        if not isinstance(labels, dict):
            return value, False, []
        for v in labels.values():
            if not isinstance(v, str):
                return value, False, []
        new_map = {}
        res = []
        changed = False
        for k, v in labels.items():
            r = _dash_graph_text(v)
            res.append(r)
            new_map[k] = r[0]
            if r[0] != v:
                changed = True
        if not changed:
            return value, False, res
        args["labels"] = json.dumps(new_map)
        return args, True, res
    if how == "tooltips":
        if not isinstance(value, (list, tuple)):
            return value, False, []
        new = []
        changed = False
        for row in value:
            if (isinstance(row, (list, tuple)) and len(row) == 2
                    and isinstance(row[0], str)):
                lab = _dash_graph_text_plain(row[0])
                if lab != row[0]:
                    changed = True
                new.append((lab, row[1]))
            else:
                new.append(row)
        return (new if changed else value), changed, []
    return value, False, []


def _dash_graph_text_style(model, prop, results, fig, fonts=None):
    """``(kind, flags, applied)``: write the whole text's style and font
    the markup asks for onto *model*'s style properties for *prop*.

    *results* are ``_dash_graph_text`` tuples of the property's texts.

    | Row | Applied when | Otherwise |
    | Title, Label, axis title, ColorBar and Legend title | the text has a
      style or font: each that is not None | nothing |
    | Axis / ColorBar tick overrides | every label shares one (style, font)
      with one set, a FixedTicker's every tick is overridden and the axis
      is not counted | "inline" when any label is styled |
    | Legend items | every fixed label shares one (style, font) with one
      set | "inline" when any is styled |
    | LegendItem | never (its Legend decides) | -- |
    | CustomJSTickFormatter | never (its axis decides) | "inline" when
      styled |

    ``normal`` is never written: each model keeps its own default (Bokeh's
    Title is bold, its axis titles italic; S15 resets some).
    """
    import bokeh.models as _bm

    row = None
    for cls_name, p, sprop, fprop, kind in _DASH_GT_STYLE_PROPS:
        cls = getattr(_bm, cls_name, None)
        if p == prop and cls is not None and isinstance(model, cls):
            row = (cls_name, sprop, fprop, kind)
            break
    if row is None:
        return None, set(), False
    cls_name, sprop, fprop, kind = row
    # An added text() is a Label too; its note names it as one.
    if cls_name == "Label" and "dash_added_text" in (
            getattr(model, "tags", None) or ()):
        kind = "added text"
    flags = set()
    for r in results:
        flags.update(r[3])
    styled = [r for r in results if r[1] is not None or r[2] is not None]
    if cls_name == "LegendItem":
        return kind, flags, False
    if cls_name == "CustomJSTickFormatter":
        if styled:
            flags.add("inline")
        return kind, flags, False
    ok = False
    if prop in ("major_label_overrides", "items"):
        pairs = {(r[1], r[2]) for r in results}
        ok = bool(styled) and len(pairs) == 1
        if ok and prop == "major_label_overrides":
            ticker = getattr(model, "ticker", None)
            ticks = list(getattr(ticker, "ticks", None) or ())
            keys = set()
            for key in (getattr(model, prop, None) or {}):
                try:
                    keys.add(float(key))
                except (TypeError, ValueError):
                    pass
            counted = {id(e.get("ax")) for e in
                       (getattr(fig, "_dash_count_entries", None) or ())
                       if isinstance(e, dict)}
            ok = (isinstance(ticker, _bm.FixedTicker) and bool(ticks)
                  and all(float(t) in keys for t in ticks)
                  and id(model) not in counted)
        if not ok and styled:
            flags.add("inline")
    else:
        ok = bool(results) and bool(styled) and results[0] is styled[0]
    if not ok:
        return kind, flags, False
    if styled[0][1] is not None:
        setattr(model, sprop, styled[0][1])
    if styled[0][2] is not None:
        setattr(model, fprop, _dash_page_fonts(fonts).get(styled[0][2],
                                                          styled[0][2]))
    return kind, flags, True


def _dash_graph_text_note(where, kind, flags):
    """Say once per render, *where* and *kind*, what one Bokeh text could
    not draw as twoway does; the user's text is never echoed."""
    parts = []
    a = "an" if str(kind)[:1] in "aeiou" else "a"
    if "inline" in flags:
        parts.append(f"{{bf:}}, {{it:}} or a font tag on part of {a} {kind} "
                     f"is drawn in that text's own style and font")
    if "level" in flags:
        parts.append(f"{{sup:}} or {{sub:}} around a character with no "
                     f"raised or lowered form in {a} {kind} is drawn on the "
                     f"line")
    if "cut" in flags:
        parts.append(f"an SMCL expansion past 4,000 characters in {a} {kind} "
                     f"was cut there")
    if not parts:
        return
    _dash_warn_once(("graph_text", where, kind),
                    f"dash: {where}: " + "; ".join(parts)
                    + " (help dash, Text in graphs).", stacklevel=3)


# ==== twoway's sub-option tables (WP-30 P1.19) ===========================
# Each row is (full, minimum, stage, kind, star, check): *stage* the parse
# order, *kind* "w" a word, "a" an argument taken once per stage, "r" a
# repeatable argument; *star* whether that stage's syntax has ``*`` (passes
# what it does not take on); *check* "" or "N1"/"NL" (a numlist) or "R"/"I"
# (a real/integer literal).  The minimum is the capitalised prefix in
# StataNow 19.5's ado/base parsers; a name matches in lower case only.

#: _fr_tbstyle_parse_and_log.ado (1.0.2) :11-24, declaration order:
#: (full, minimum, kind, check).
_DASH_TBSTYLE_ROWS = (
    ("tstyle", "tsty", "a", ""), ("angle", "angle", "a", ""),
    ("size", "s", "a", ""), ("color", "c", "a", ""),
    ("justification", "j", "a", ""), ("alignment", "a", "a", ""),
    ("margin", "m", "a", ""), ("linegap", "linegap", "a", ""),
    ("nobox", "nob", "w", ""), ("box", "b", "w", ""),
    ("bmargin", "bm", "a", ""), ("placement", "place", "a", ""),
    ("bfcolor", "bfc", "a", ""), ("fcolor", "fc", "a", ""),
    ("bcolor", "bc", "a", ""), ("blstyle", "blst", "a", ""),
    ("blwidth", "blw", "a", ""), ("blcolor", "blc", "a", ""),
    ("blpattern", "blp", "a", ""), ("blalign", "bla", "a", ""),
    ("lstyle", "lst", "a", ""), ("lwidth", "lw", "a", ""),
    ("lcolor", "lc", "a", ""), ("lpattern", "lp", "a", ""),
    ("lalign", "la", "a", ""), ("orientation", "orient", "a", ""),
)

#: _fr_sztextbox_parse_and_log.ado (1.1.0) :10-11.
_DASH_SZTEXTBOX_ROWS = (
    ("width", "width", "a"), ("height", "height", "a"),
    ("noastextbox", "noast", "w"), ("nobexpand", "nobex", "w"),
    ("astextbox", "ast", "w"), ("bexpand", "bex", "w"))

#: title(), subtitle(), note(), caption(), t1title()..r2title():
#: _fr_title_parse_and_log.ado (1.0.6) :17-18, then sztextbox, tbstyle and
#: FAKE (:166-172).  Read by Stata's refusals only (TR-10.6a).
_DASH_TITLE_SUBOPT_TABLE = (
    _dash_so_stage(1, True, (
        ("nospan", "nospan", "w"), ("span", "span", "w"),
        ("prefix", "prefix", "w"), ("suffix", "suffix", "w"),
        ("position", "pos", "a"), ("ring", "ring", "a"),
        ("style", "sty", "a")))
    + _dash_so_stage(2, True, _DASH_SZTEXTBOX_ROWS)
    + _dash_so_stage(3, True, _DASH_TBSTYLE_ROWS))

#: xtitle(), ytitle(), their 2 forms, ztitle():
#: _gs_parse_and_log_axtitle.ado :15, then sztextbox, tbstyle, FAKE (:31-33).
_DASH_AXTITLE_SUBOPT_TABLE = (
    _dash_so_stage(1, True, (
        ("prefix", "prefix", "w"), ("suffix", "suffix", "w"),
        ("axis", "ax", "a")))
    + _dash_so_stage(2, True, _DASH_SZTEXTBOX_ROWS)
    + _dash_so_stage(3, True, _DASH_TBSTYLE_ROWS))


#: Textbox sub-options the figure title, the axis titles, the subtitle, the
#: note and the caption honour.
_DASH_TEXTBOX_HONOURED = frozenset({
    # BEGIN table _DASH_TEXTBOX_HONOURED (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "size", "color", "prefix", "suffix", "axis",
    # END table _DASH_TEXTBOX_HONOURED
})

#: The further sub-options title(), subtitle(), note() and caption() draw
#: (WP-31 D3; :func:`_dash_textbox_position`, :func:`_dash_textbox_style`).
#: span places a box above or below the plot on the whole graph
#: (:func:`_dash_textbox_span`, WP-32); bexpand is named (WP-43 LT-7,
#: ruling D72: twoway widens the box to the plot region, known only at
#: layout), nobexpand taken; box colours
#: without box draw nothing, as in twoway.  WP-43 LT-18: orientation(),
#: width() and height() (a Label in the box's panel,
#: :func:`_dash_textbox_label`), lstyle()/blstyle(), the bl* family,
#: lalign()/blalign() and style() (tstyle()) are drawn; angle() is taken
#: (twoway draws nothing different without box; with box, see
#: :func:`_dash_textbox_style`).
_DASH_TEXTBOX_BOX_HONOURED = frozenset({
    # BEGIN table _DASH_TEXTBOX_BOX_HONOURED (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "position", "ring", "span", "nospan", "justification", "alignment",
    "margin", "linegap", "box", "nobox", "bcolor", "bfcolor", "fcolor",
    "lcolor", "lwidth", "lpattern", "bmargin", "nobexpand", "tstyle",
    "placement", "orientation", "width", "height", "angle", "lstyle", "blstyle",
    "blcolor", "blwidth", "blpattern", "blalign", "lalign", "style",
    # END table _DASH_TEXTBOX_BOX_HONOURED
})

#: WP-44 AX-13: the sub-options an axis title draws -- xtitle(), ytitle()
#: and the axis-2..9 forms -- beside size(), color(), prefix, suffix and
#: axis() (:func:`_dash_axis_title_look`; axis_title_truth.json ax13_*).
#: bexpand stays named (ruling D72), as on title().
_DASH_AXTITLE_HONOURED = _DASH_TEXTBOX_HONOURED | frozenset({
    "orientation", "justification", "alignment", "placement", "margin",
    "bmargin", "linegap", "tstyle", "box", "nobox", "bcolor", "bfcolor",
    "fcolor", "lcolor", "lwidth", "lpattern", "nobexpand", "width",
    "height"})

#: WP-44 AX-13: the axis-title sub-options drawn by a side-panel Label in
#: place of the axis's own title (:func:`_dash_axis_title_label`): the
#: box words (box colours without box draw nothing, as on title()) and
#: the two sizes; margin() takes the same route.
_DASH_AXTITLE_BOX_WORDS = frozenset({
    # BEGIN table _DASH_AXTITLE_BOX_WORDS (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "box", "bcolor", "bfcolor", "fcolor", "lcolor", "lwidth", "lpattern",
    "width", "height",
    # END table _DASH_AXTITLE_BOX_WORDS
})


def _dash_textbox(raw, option, seen=None, key="", placed=True, extra=()):
    """``(text, sub-options)`` of a textbox option, the rest named.

    On title(), subtitle(), note() and caption() the placement, box and
    style sub-options (``_DASH_TEXTBOX_BOX_HONOURED``) are drawn (WP-31
    D3) unless *placed* is false: a by() panel's label row, which keeps
    the scheme's place, names them.

    Only a comma followed by a sub-option name Stata's textbox grammar
    WP-31 D10: *extra* names (full names) the caller draws itself --
    a by() panel label's box words -- and so are not named here.

    Only a comma followed by a sub-option name Stata's textbox grammar
    knows starts the sub-options (``_textbox_split_point``), so
    ``title("Sales, size matters")`` keeps its comma; a name in that
    grammar that dash does not honour -- ``orientation()``,
    ``justification()``, ``span`` -- is named here rather than dropped.
    """
    text, opts = _parse_textbox_opt(raw or "")
    raw_s = str(raw or "")
    cut = _textbox_split_point(raw_s)
    if cut >= 0:
        tail = raw_s[cut + 1:]
        # Compared under the full name (WP-28 B3), named as written.
        # axis(#) is honoured only as axis(1)/axis(2) on an axis title.
        bad = []
        for t in _dash_by_tokens(tail.strip()):
            # An empty slot -- ytitle(A,,), ytitle(A, ,) -- is ignored, as
            # twoway ignores it, and never named (WP-29 P0.4; it also kept
            # a comma-only value from echoing itself back at its own length).
            if not t.strip(", "):
                continue
            nm = _textbox_canon(t.split("(", 1)[0].strip())
            # style() is tstyle() on a title-family box (WP-43 LT-18;
            # title_box_truth.json t_style draws as t_tstyle), in full.
            if nm is None and t.split("(", 1)[0].strip() == "style":
                nm = "style"
            if nm == "axis":
                arg = t[t.find("(") + 1:t.rfind(")")].strip() \
                    if "(" in t else ""
                if (option in ("xtitle", "ytitle", "xtitle2", "ytitle2")
                        and arg in ("1", "2")):
                    continue
            elif nm in _DASH_TEXTBOX_HONOURED or nm in extra:
                continue
            elif nm in _DASH_AXTITLE_HONOURED and \
                    _dash_is_axis_title_option(option):
                # WP-44 AX-13: drawn by _dash_axis_title_look.
                continue
            elif placed and nm in _DASH_TEXTBOX_BOX_HONOURED and option in (
                    "title", "subtitle", "note", "caption"):
                continue
            elif nm == "orientation" and not _dash_style_word(
                    "tb_orientstyle",
                    t[t.find("(") + 1:t.rfind(")")] if "(" in t else "") \
                    and (option in ("title", "subtitle", "note", "caption")
                         or re.fullmatch(r"[tblr][12]title", str(option))):
                # D80 batch 14: a word tb_orientstyle does not read is
                # twoway's to note, in its own words (dash.ado prints
                # them), and is drawn as the default, as dash draws it --
                # on an edge title and a by() panel label too
                # (note_title_truth.json orient).
                continue
            elif nm in _DASH_TEXTBOX_BOX_HONOURED and nm not in (
                    "span", "nospan", "orientation", "width", "height",
                    "angle") and re.fullmatch(
                    r"[tblr][12]title", str(option)):
                # An edge title's clock and ring (WP-31 D2b) and its box,
                # justification(), margin(), tstyle() and the rest as on
                # title() (WP-43 LT-19); span is refused before here, and
                # orientation(), width(), height() and angle(), which
                # twoway was not measured drawing on an edge title, stay
                # named.
                continue
            bad.append(t)
        _dash_report_suboptions(option, bad, seen, key)
    return text, opts


def _dash_textbox_or_default(raw, option, default, seen=None, key="",
                             placed=True, extra=()):
    """``(text, sub-options)`` of a title option that has a DEFAULT text.

    twoway keeps the default title when the option gives no text and only
    styles it (``_gs_parse_and_log_axtitle.ado:25-31``): ``ytitle(,
    size(large))`` is the default at large, ``ytitle(,)`` the default, and
    only a typed ``""`` removes the title.  ``suffix``/``prefix`` add the
    text after/before the default, and ``ytitle("", suffix)`` keeps it
    (r5).  dash used to take "given" over the whole raw value, so every
    sub-option-only title deleted the default in both modes (WP-29 P0.4).

    The text is canvas text or a DOM text node exactly as before; the
    default is the label already drawn.  No new sink.
    """
    text, opts = _dash_textbox(raw, option, seen, key, placed, extra)
    if "suffix" in opts:
        return "\n".join(p for p in (default, text) if p), opts
    if "prefix" in opts:
        return "\n".join(p for p in (text, default) if p), opts
    return (text if _textbox_has_text(raw) else default), opts


def _dash_figure_title(fig, graph_opts, seen=None, key="", scheme=None):
    """title() sub-options on the Title model, the rest named.  The text
    itself went in when the figure was made.  The served app applied none
    of them; measured, title("T", size(large) color(red)) was 15px red
    saved and 13px grey served.

    WP-31 D3: the textbox sub-options too (:func:`_dash_textbox_style`).
    With position() or ring() the title leaves Bokeh's own title slot --
    which BokehJS always draws outermost, above or below -- for a
    ``dash_textbox`` Title placed by the clock and inserted by ring, or a
    Label on the plot region at ring(0)/position(0)
    (:func:`_dash_textbox_draw`), and ``fig.title`` becomes None.
    *scheme* defaults to the one ``SchemeParser.apply_to_figure`` applied.
    """
    raw = (graph_opts or {}).get("title", "")
    if not raw or fig.title is None:
        return
    _t_text, _t_opts = _dash_textbox(raw, "title", seen, key)
    if scheme is None:
        scheme = getattr(fig, "_dash_scheme", None)
    # WP-45 ST-17: a scheme's `clockdir title_position' 2-4 or 8-10 puts
    # the title beside the plot, as title(, position()) does (measured:
    # clockdir title_position 3 draws as position(3), style_leaf_truth.json
    # D_title_position).
    _t_side = scheme is not None and getattr(
        scheme, "text_clock", {}).get("title") in (2, 3, 4, 8, 9, 10)
    if not _t_text or not (_t_opts or _t_side):
        if _t_text:
            # S3 batch 17: the scheme's `yesno title_span' still places it.
            _dash_textbox_span(fig, fig.title, _t_opts,
                               getattr(fig, "title_location", None)
                               or "above", key="title", scheme=scheme)
        return
    t = fig.title
    # A turned or fixed box leaves Bokeh's title slot too (WP-43 LT-18).
    if "position" in _t_opts or "ring" in _t_opts or _t_side or \
            _dash_textbox_needs_label(_t_opts):
        place = _dash_textbox_position(
            _t_opts, scheme.text_clock["title"] if scheme is not None else 12,
            scheme.text_ring["title"] if scheme is not None else 7,
            scheme.text_just["heading"] if scheme is not None else "center",
            "title")
        _dash_textbox_draw(fig, "title", t.text, _t_opts, scheme, place,
                           base_size=t.text_font_size,
                           base_color=t.text_color,
                           fill=t.background_fill_color)
        fig.title = None
        return
    # None from either size/colour helper means "not given, or refused
    # (and named)": the scheme's heading, set before this runs, stays.
    _dash_textbox_style(t, _t_opts, fig, scheme, "title",
                        base_size=t.text_font_size, base_color=t.text_color)
    # placement() moves the box along its band (WP-43 LT-16).
    t.align = _dash_textbox_place_align(_t_opts, t.align)
    _dash_textbox_span(fig, t, _t_opts,
                       getattr(fig, "title_location", None) or "above",
                       key="title", scheme=scheme)


#: placement() of an axis title: the compass letters that move it along
#: its axis, as Bokeh's ``axis_label_align`` (WP-44 AX-13; measured,
#: axis_title_truth.json ax13_place_*, ax13_xplace_*: on a y title n and
#: ne put its top end at the plot region's top, s and sw its bottom end
#: at the bottom, e and w leave it; on an x title e and w move it to the
#: right and left ends, n leaves it).
_DASH_AXTITLE_PLACE = {
    "y": {"n": "end", "ne": "end", "nw": "end", "s": "start",
          "se": "start", "sw": "start"},
    "x": {"e": "end", "ne": "end", "se": "end", "w": "start",
          "nw": "start", "sw": "start"},
}


#: The title an axis keeps under a side-panel Label (D80 batch 10): a
#: zero-width space in a font of next to no size, drawn transparent, so
#: BokehJS lays out the title's room (AxisView._axis_label_extent: the
#: standoff, the title and 3 px, after the labels' 3 px) with no text in
#: it.  The size is kept above the width scale's 0.01 pt rounding.
_DASH_AXTITLE_BLANK = ("\u200b", "0.05pt")


#: Where the note, the caption and the subtitle sit, and their defaults.
def _dash_textbox_place(clock, just) -> "tuple[str, str]":
    """(side, align) of a text box at Stata clock position *clock* with
    justification *just* (WP-30 P1.2a).

    =========  ==================
    clock      (side, align)
    =========  ==================
    11, 10     ("above", "left")
    12, 0      ("above", J)
    1, 2       ("above", "right")
    3, 4, 5    ("below", "right")
    6          ("below", J)
    7, 8, 9    ("below", "left")
    =========  ==================

    J is *just* when it is ``"left"``, ``"center"`` or ``"right"``, else
    ``"center"``.  A clock that is not an ``int`` (a ``bool`` included) or
    lies outside 0..12 is ``("above", "center")``.  The side is never
    ``"left"`` or ``"right"``: BokehJS draws a Title in a left or right
    panel turned on its side (TitleView._get_position), so a box twoway
    draws beside the plot (clocks 2-4 and 8-10, which only a user scheme
    asks for) is drawn on the nearer horizontal side.  title(, position())
    (P2.4) may reuse this table.
    """
    j = just if just in ("left", "center", "right") else "center"
    if isinstance(clock, bool) or not isinstance(clock, int) \
            or not 0 <= clock <= 12:
        return ("above", "center")
    table = {
        11: ("above", "left"), 10: ("above", "left"),
        12: ("above", j), 0: ("above", j),
        1: ("above", "right"), 2: ("above", "right"),
        3: ("below", "right"), 4: ("below", "right"), 5: ("below", "right"),
        6: ("below", j),
        7: ("below", "left"), 8: ("below", "left"), 9: ("below", "left"),
    }
    return table[clock]


#: The ring words title(), subtitle(), note() and caption() draw (WP-43
#: LT-9; title_box_truth.json ring_w_<w>): inside and outside as typed.
#: Every other word -- an abbreviation (in, o, outs) or another case
#: (Inside) -- twoway refuses there, r(198); dash.ado's _dash_ring_ok
#: holds the same two words.
_DASH_RING_WORDS = {"inside": 0.0, "outside": 1.0}

_DASH_RING_NUMBER_RE = re.compile(
    r"\s*([-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?)\s*")


def _dash_ring_value(text, words=None, legend=False):
    """The ring a textbox's ``ring()`` names (WP-43 LT-9), or None.

    A real number as written (twoway draws ``ring(7.5)`` between the
    subtitle's 6 and the title's 7, and ``ring(-1)`` and ``ring(101)``
    with no note: title_box_truth.json ring_75, ring_neg, ring_101), or a
    word of *words* (default ``_DASH_RING_WORDS``: inside 0, outside 1).
    None for anything else, which twoway refuses on a title.  With
    *legend* the text is first read as gridringstyle reads it
    (:func:`_dash_style_word`: ``in``, ``i`` and ``ins`` are 0, ``o`` and
    ``out`` 1; WP-45 ST-4, D-45-02.c), as legend() reads its ring; a
    title's ring keeps the full words only."""
    t = str(text if text is not None else "").strip()
    if legend:
        t = _dash_style_word("gridringstyle", t) or t
    w = _DASH_RING_WORDS if words is None else words
    if t in w:
        return float(w[t])
    m = _DASH_RING_NUMBER_RE.fullmatch(t)
    if m is None:
        return None
    try:
        v = float(m.group(1))
    except ValueError:
        return None
    return v if math.isfinite(v) else None


def _dash_ring_tag(ring):
    """The ``ring=<r>`` tag of a side-panel model: the ring in Python's
    shortest form (7, 7.5)."""
    return "ring=%s" % format(float(ring), "g")


#: placement() of a title-family box (WP-43 LT-16; title_box_truth.json
#: pl_<x>): inside the plot region the box sits at the compass point of
#: the plot region it names -- (frame x symbol, frame y symbol, Label
#: anchor) -- in place of the clock's; outside it, its horizontal part
#: moves the box along its band (pl_side_w, pl_side_e).
_DASH_TEXTBOX_PLACEMENT = {
    "north": ("center", "top", "top_center"),
    "neast": ("right", "top", "top_right"),
    "east": ("right", "center", "center_right"),
    "seast": ("right", "bottom", "bottom_right"),
    "south": ("center", "bottom", "bottom_center"),
    "swest": ("left", "bottom", "bottom_left"),
    "west": ("left", "center", "center_left"),
    "nwest": ("left", "top", "top_left"),
    "center": ("center", "center", "center"),
}


def _dash_textbox_position(opts, default_clock, default_ring, just,
                           option="title", note=True,
                           placement=True) -> dict:
    """Where a textbox goes (WP-31 D3): ``{"mode", "side", "align", "sx",
    "sy", "anchor", "ring", "clock"}``.

    ``position(#)`` is the clock when it is 0-12 as typed or a clockdir
    name twoway reads (``bottom``, ``b``, ``top``: WP-45 ST-3; twoway
    draws the default for 13, 06 or 3.0), else *default_clock*; ``ring(#)`` a
    non-negative integer, ``inside`` 0 or ``outside`` 1, else
    *default_ring*.  At clock 0 or ring 0 twoway draws the box on the
    plot region (``_fr_title_parse_and_log.ado``: ``pos on``): *mode*
    ``"inside"``, *side* ``"center"`` and the compass point's frame
    symbols and Label anchor; span there prints twoway's "option span
    ignored for position(0)" once (*note*).  Otherwise *mode* ``"side"``
    and ``(side, align)`` from :func:`_dash_textbox_place`: a user clock
    centres a 12 or 6 o'clock box, as twoway sets the box's horizontal
    from the clock; the scheme's clock keeps *just*, the scheme's own
    horizontal.
    """
    o = opts or {}
    # clockdir's reading (WP-45 ST-3): 0-12 as typed, or an abbreviation
    # of center, top, bottom, left or right (bottom is 6).
    pos = _dash_style_word("clockdir", o.get("position", ""))
    user = pos != ""
    clock = int(pos) if user else default_clock
    # A real ring (WP-43 LT-9): ring(7.5) between the subtitle and the
    # title, ring(100) outermost; a word twoway refuses is the default
    # here (dash.ado refuses it first, LT-14).
    ring = _dash_ring_value(o.get("ring", ""))
    if ring is None:
        ring = default_ring
    if clock == 0 or ring == 0:
        if note and "span" in o:
            _dash_warn_once(("textbox_span0", option),
                            "dash: option span ignored for position(0)")
        sx, sy, anchor = {
            12: ("center", "top", "top_center"),
            1: ("right", "top", "top_right"), 2: ("right", "top", "top_right"),
            3: ("right", "center", "center_right"),
            4: ("right", "bottom", "bottom_right"),
            5: ("right", "bottom", "bottom_right"),
            6: ("center", "bottom", "bottom_center"),
            7: ("left", "bottom", "bottom_left"),
            8: ("left", "bottom", "bottom_left"),
            9: ("left", "center", "center_left"),
            10: ("left", "top", "top_left"), 11: ("left", "top", "top_left"),
        }.get(clock, ("center", "center", "center"))
        # placement() names the plot region's compass point (WP-43 LT-16),
        # read in every spelling twoway reads (_dash_compass_dir).
        _pd = _dash_compass_dir(o.get("placement")) \
            if placement and o.get("placement") else None
        if _pd in _DASH_TEXTBOX_PLACEMENT:
            sx, sy, anchor = _DASH_TEXTBOX_PLACEMENT[_pd]
        return {"mode": "inside", "side": "center", "align": sx, "sx": sx,
                "sy": sy, "anchor": anchor, "ring": ring, "clock": clock}
    side, align = _dash_textbox_place(clock, "center" if user else just)
    if placement:
        align = _dash_textbox_place_align(o, align)
    return {"mode": "side", "side": side, "align": align, "sx": None,
            "sy": None, "anchor": None, "ring": ring, "clock": clock}


#: The step between the lines of a title, subtitle, note or caption, as a
#: share of the font's own line (measured, pairs t2-*; BUGS.md 11dec2026).
_DASH_TITLE_LINE_STEP = 0.875


def _dash_textbox_place_align(opts, align):
    """The align of a box outside the plot region under placement()
    (WP-43 LT-16): west, northwest and southwest put it at the left of its
    band, east and its corners at the right, as twoway draws
    title("TT", placement(w)) at the plot region's left
    (title_box_truth.json pl_side_w, pl_side_e); north, south, center and
    a name twoway does not read leave *align*."""
    p = (opts or {}).get("placement")
    d = _dash_compass_dir(p) if p else None
    if d in ("west", "nwest", "swest"):
        return "left"
    if d in ("east", "neast", "seast"):
        return "right"
    return align


def _dash_textbox_margin_px(scheme, tstyle, option):
    """The margin a framed textbox of *option* (title, subtitle, note,
    caption) draws by default, ``[left, right, bottom, top]`` in whole px,
    or None (D39 D-30.c).  The text box style is *tstyle* when given, else
    the scheme's ``textboxstyle <option>``; its margin is the scheme's
    ``margin <style's size key>`` (Stata's textboxstyle files read ``set
    margin scheme <name>`` with the size's name), read through the
    scheme's margin ladder at dash's 4-inch reference.  None for a style
    or margin name the scheme does not table."""
    props = getattr(scheme, "_props", None) or {}
    name = str(tstyle or props.get("textboxstyle %s" % option, "")
               or "").strip().strip('"')
    row = SchemeParser._TEXTBOX_STYLES.get(name)
    if row is None:
        return None
    mname = str(props.get("margin %s" % row[0], "") or "").strip()
    sides = scheme.margin_sides(mname) if mname else None
    if not sides:
        return None
    T = OptionTranslator
    return [int(round(float(s[1]) * T.PX_PER_PT if isinstance(s, tuple)
                      else float(s) * T.PT_PER_RS * T.PX_PER_PT))
            for s in sides]


def _dash_textbox_margin_rel(scheme, option):
    """The margin of *option*'s text box (title, subtitle, note, caption)
    in the scheme's relative units, ``[left, right, bottom, top]``, or
    None: the scheme's ``textboxstyle <option>`` and ``margin <size>``,
    as :func:`_dash_textbox_margin_px` reads them, kept relative (twoway's
    unit is 1% of the graph's smaller side).  None for no scheme, a style
    or margin the scheme does not table, or a side given in points."""
    if scheme is None:
        return None
    props = getattr(scheme, "_props", None) or {}
    name = str(props.get("textboxstyle %s" % option, "") or "").strip() \
        .strip('"')
    row = SchemeParser._TEXTBOX_STYLES.get(name)
    if row is None:
        return None
    mname = str(props.get("margin %s" % row[0], "") or "").strip()
    sides = scheme.margin_sides(mname) if mname else None
    if not sides or any(isinstance(v, tuple) for v in sides):
        return None
    try:
        return [float(v) for v in sides]
    except (TypeError, ValueError):
        return None


#: Bokeh's one-line text box over its font's size, less one: the font's
#: ascent plus descent (WP-45 VF-4 residual, measured 08nov2026 in Chrome
#: at 528 px: title("T") at 18.67 px drew a 21 px line box under BokehJS
#: 3.9 and 23 under 3.8, D55), where twoway's line box is the size.
_DASH_TITLE_LINE_EXCESS = 0.15

#: The text boxes whose room :func:`_dash_title_standoffs` sets.
_DASH_TITLE_ROOM_KEYS = (
    # BEGIN table _DASH_TITLE_ROOM_KEYS (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "title", "subtitle", "note", "caption",
    # END table _DASH_TITLE_ROOM_KEYS
)


def _dash_title_standoffs(fig):
    """twoway's room for each title, subtitle, note and caption box outside
    *fig*'s plot region (WP-45 VF-4 residual): the text's size plus its
    text box style's top and bottom margin (scale_frame_truth.json: each
    box adds its size plus 34.6 SVG units, s2color's 0.6 + 0.6 units, at
    every scale()).  Bokeh's Title takes its line box (the size times 1 +
    :data:`_DASH_TITLE_LINE_EXCESS`), its padding and its standoff, so the
    standoff is the margin less the padding and the line box's excess, in
    whole px at the 4-inch reference (scale() and the width scale grow it
    with the text).  A standoff already set (bmargin()) stays, and so does
    every box when the scheme does not table its margin.  Before: Bokeh's
    default 10 px, so the room grew 32.31 px per unit of scale() where
    twoway's grows 23.28.  Run once, before scale()."""
    from bokeh.models import Title
    sch = getattr(fig, "_dash_scheme", None)
    if fig is None or sch is None:
        return
    T = OptionTranslator
    cands = [(fig.title, "title")]
    for side in ("above", "below", "left", "right"):
        for m in getattr(fig, side, None) or ():
            tags = [str(t) for t in (getattr(m, "tags", None) or ())]
            if "dash_textbox" in tags:
                key = [t for t in tags if t in _DASH_TITLE_ROOM_KEYS]
                if key:
                    cands.append((m, key[0]))
    for m, key in cands:
        # A boxed bmargin()'s sides (S3 batch 3, _dash_textbox_style) add
        # to the room; any other standoff already set stays.
        extra = getattr(m, "_dash_bm_extra", None)
        if not isinstance(m, Title) or not m.visible \
                or not str(m.text or "").strip() \
                or str(m.name or "").startswith("dash_by") \
                or (extra is None and "standoff" in m.properties_with_values(
                    include_defaults=False)):
            continue
        rel = _dash_textbox_margin_rel(sch, key)
        pt = T.css_to_pt(m.text_font_size)
        if rel is None or pt is None:
            continue
        # A padding of its own (margin(), box) holds the margin already.
        own = "padding" in m.properties_with_values(include_defaults=False)
        pad = m.padding if isinstance(m.padding, dict) else dict.fromkeys(
            ("top", "bottom"), m.padding or 0)
        want = ((rel[2] + rel[3]) * T.PT_PER_RS * T.PX_PER_PT
                - float(pad.get("top", 0) or 0)
                - float(pad.get("bottom", 0) or 0)
                - _DASH_TITLE_LINE_EXCESS * pt * T.PX_PER_PT)
        m.standoff = max(0, int(round(want + float(extra or 0))))
        if own or extra is not None or getattr(fig, "_dash_by_graph", False):
            continue
        _dash_title_rows(m, rel, pt, want)
        _dash_title_inset(fig, m, rel)
    _dash_band_note_room(fig)


def _dash_title_rows(m, rel, pt, want):
    """Put a title-family Title's text where its text box's top and bottom
    margins put it in its row (S3 batch 15).

    twoway's box is the text's size plus its margin above and its margin
    below, the text between them (economist_truth.json N_sub_pr:
    economist's subheading box has none above and 4.0 units below, so the
    subtitle's text starts at its row's top, its baseline 42.32 of 1584
    down; N_title_sub_pr, B_wide, B_tall under the title).  BokehJS starts
    a Title's text its padding's top and half its standoff into its row,
    so the standoff *want* (the margins less the line box's excess,
    :func:`_dash_title_standoffs`) alone centres it.  Where the margins
    differ the text starts the top margin less half the excess down (0 at
    least, as :func:`_dash_note_box_room` splits it): a standoff of twice
    that and the rest as the padding's bottom, or, with more room above
    than below, the rest as the padding's top; the row stays *want* plus
    the line box.  A box whose margins are equal keeps the standoff alone.
    Before: economist's subtitle sat 6.5 px down its row at 384 px, its
    baseline 20.0 px down against twoway's 10.3."""
    T = OptionTranslator
    if abs(float(rel[3]) - float(rel[2])) < 1e-9 or not want > 0:
        return
    ex = _DASH_TITLE_LINE_EXCESS * pt * T.PX_PER_PT
    top = min(max(0.0, float(rel[3]) * T.PT_PER_RS * T.PX_PER_PT - ex / 2.0),
              want)
    room = int(round(want))
    if 2.0 * top <= want:
        so = min(room, int(round(2.0 * top)))
        ptop, pbot = 0, room - so
    else:
        so = min(room, int(round(2.0 * (want - top))))
        ptop, pbot = room - so, 0
    m.standoff = so
    m.padding = {"left": 0, "right": 0, "top": ptop, "bottom": pbot}


def _dash_title_inset(fig, m, rel):
    """Start a left-placed title-family Title its text box's left margin
    in from its end, and end a right-placed one its right margin in (S3
    batch 15).

    twoway places the text inside its box's margin (economist_truth.json:
    economist's heading, subheading and body boxes have 2.2 units a side,
    so title("T"), subtitle("S") and caption("C") start 2.2 units of the
    graph's smaller side in from the plot region's left edge, B_all,
    B_wide, B_tall, B_nospan; s2color's 0.6 units at either end, B_s2,
    B_s2alt).  BokehJS starts a left Title at its panel's left plus its
    offset and ends a right one at its right less it (a centred one reads
    no offset: twoway's margins there are equal), so the offset is the
    margin, in px at the 4-inch reference, which scale() and the width
    scale grow with the text.  A spanned Title is placed by
    ``_DASH_SPAN_JS``, which sets its offset: the margin goes on its item
    instead, as by()'s chrome gives it (:func:`_dash_by_chrome`).  An
    offset already set stays.  Before: each started at the frame's edge,
    8.45 px from twoway's at 384 px under economist."""
    T = OptionTranslator
    align = str(getattr(m, "align", "") or "")
    if align not in ("left", "right"):
        return
    side = float(rel[0 if align == "left" else 1])
    cb = next((c for c in fig.js_property_callbacks.get(
        "change:" + _DASH_SPAN_KEYS[0], [])
        if getattr(c, "code", None) == _DASH_SPAN_JS), None)
    items = list(cb.args.get("items", [])) if cb is not None else []
    for i, it in enumerate(items):
        if it[0] is m and len(it) > 3 and it[1] == "title":
            it = list(it) + [0.0] * (7 - len(it))
            if it[3] in ("left", "right"):
                it[6] = float(rel[0 if it[3] == "left" else 1])
            items[i] = it
            cb.args = dict(cb.args, items=items)
            return
    if "offset" in m.properties_with_values(include_defaults=False):
        return
    m.offset = round(side * T.PT_PER_RS * T.PX_PER_PT, 2)


#: twoway's margin round a note drawn in its scheme's box, a side, in
#: relative units, by the note's text box style, where the scheme tables
#: no ``margin <style>`` (S3 batch 10, economist_truth.json
#: N_note_only_pr, N_note2_pr: economist's reverse_big box is the note's
#: lines plus 9.5 of 1584 above, below and right of them, 0.6 units).
_DASH_NOTE_BOX_MARGIN_RS = {"reverse_big": 0.6}


def _dash_note_box_room(model, opts, scheme):
    """Give a note drawn in its scheme's box twoway's margin and room (S3
    batch 10).

    twoway draws the note's box as its lines plus its text box style's
    margin, the margin inside the box, and the box alone is its row:
    under economist with no title the plot region starts at the box's
    foot (economist_truth.json N_note_only_pr: 140.48 = 55.49 + 84.99,
    N_note2_pr) and a subtitle's row starts there (N_sub_note_pr: 264.33
    = N_sub_pr's 179.34 + 84.99).  BokehJS draws a Title's or Label's box
    round its text and padding, a Title's standoff outside it, so the
    padding is the margin -- the scheme's ``margin <style>``
    (:func:`_dash_textbox_margin_rel`), else
    :data:`_DASH_NOTE_BOX_MARGIN_RS` -- a side, top and bottom less half
    the excess of BokehJS's line boxes over twoway's lines (the size a
    line, :data:`_DASH_TITLE_LINE_EXCESS`), in whole px at the 4-inch
    reference; a Title's standoff is 0.  Before: no padding and Bokeh's
    default 10 px standoff, the box 18 px tall where twoway's is 20.6 at
    384 px and the frame 28 px down.  A box with no fill, margin(),
    tstyle() or bmargin(), and a box a script fits keep what
    :func:`_dash_textbox_style` drew; the in-band Label's row, padding
    and all, is given back by :func:`_dash_band_note_room`."""
    from bokeh.models import Title
    o = opts or {}
    if scheme is None or model is None \
            or model.background_fill_color is None \
            or getattr(model, "_dash_box_fit", False) \
            or any(o.get(k) for k in ("margin", "tstyle", "style",
                                      "bmargin")):
        return
    T = OptionTranslator
    rel = _dash_textbox_margin_rel(scheme, "note")
    if rel is None:
        side = _DASH_NOTE_BOX_MARGIN_RS.get(
            getattr(scheme, "note_textbox", None))
        if side is None:
            return
        rel = [side] * 4
    pt = T.css_to_pt(model.text_font_size)
    if pt is None:
        return
    left, right, bottom, top = (float(v) * T.PT_PER_RS * T.PX_PER_PT
                                for v in rel)
    s = pt * T.PX_PER_PT
    n = str(model.text or "").count("\n") + 1
    lh = float(model.text_line_height or 1.0)
    half = (s * (1.0 + _DASH_TITLE_LINE_EXCESS) * (n + (lh - 1.0) * (n - 1))
            - s * n) / 2.0
    model.padding = {"left": int(round(left)), "right": int(round(right)),
                     "top": max(0, int(round(top - half))),
                     "bottom": max(0, int(round(bottom - half)))}
    if isinstance(model, Title):
        model.standoff = 0


def _dash_textbox_style(model, opts, fig, scheme, option, *, base_size=None,
                        base_color=None):
    """Draw a textbox's sub-options on its ``Title`` or ``Label`` (WP-31
    D3); returns *model*.

    In order: ``tstyle()`` replaces *base_size*/*base_color* with the
    scheme's text box style (an unknown name draws the body box with
    twoway's note "named style <x> not found in class textboxstyle,
    default attributes used"); ``size()``/``color()`` as before, so they
    still win; ``justification()`` the text's alignment inside its box
    (the box stays at its clock: twoway moved the text, not the box);
    ``alignment()`` a Title's ``vertical_align`` or the vertical part of a
    Label's anchor, after ``placement()`` (a Label's anchor, as on
    text()); ``box`` the frame -- ``fcolor()``/``bfcolor()``/``bcolor()``
    the fill, ``lcolor()``/``bcolor()`` the line, ``lwidth()``,
    ``lpattern()`` -- and ``nobox`` none (twoway draws the colours only
    with box); ``margin()`` the padding (the margin ladder);
    ``linegap()`` the line step, measured as the font size plus the gap
    (textbox_truth.json linegap_3); ``bmargin()`` a Title's standoff.
    """
    T = OptionTranslator
    o = opts or {}
    ref = T.size_ref_of(fig)
    colours = getattr(fig, "_dash_scheme_colours", None)
    # D80 batch 14: the box's colours are noted box or not, each on this
    # box's own key (note_count_truth.json textbox).
    _dash_textbox_colour_notes(option, o, colours)
    # style() is tstyle() when tstyle() is absent (WP-43 LT-18).
    name = o.get("tstyle") or o.get("style")
    if name:
        st = (scheme.textbox_style(str(name)) if scheme is not None
              else None)
        if st is None:
            _dash_warn_once(
                ("textboxstyle", str(name)),
                "dash: named style %s not found in class textboxstyle, "
                "default attributes used" % _dash_display(str(name)))
            st = scheme.textbox_style("body") if scheme is not None else None
        if st is not None:
            base_size, base_color = st
    # D80 batch 18: a title's size() note is printed in twoway's second
    # round of title notes, after its position() (note_repeat_truth.json
    # order one|all; dash_parse.mata _dash_title_rank's ranks).
    _rank = {"note": 9, "caption": 10, "subtitle": 11,
             "title": 12}.get(option)
    _prev = getattr(_DASH_NOTE_PLACE, "order", None)
    if _rank is not None:
        _DASH_NOTE_PLACE.order = (3.0, 0.0, 2.0, float(_rank), 3.0)
    try:
        px = _textbox_size(o, base_size, ref, f"{option}(size)")
    finally:
        _DASH_NOTE_PLACE.order = _prev
    colour, alpha = _textbox_color(o, None, base=base_color,
                                   colours=colours, with_alpha=True,
                                   option=f"{option}(color)")
    model.text_font_size = px if px is not None else base_size
    model.text_color = colour if colour is not None else base_color
    if alpha is not None:
        model.text_alpha = alpha
    if getattr(model, "align", None) in ("left", "center", "right"):
        # With no justification() each line of the text stands where its
        # box does: twoway centres the lines of a centred title and sets
        # them left at 11 o'clock, right at 5 (pairs t2-*, BUGS.md
        # 11dec2026).
        model.text_align = model.align
        # ...and steps its lines 21 px apart at a title's 20.5 px, where
        # Bokeh's own step drew them 24 apart (two lines 37 of 432 px
        # tall in twoway, 38 here; pairs t2-*).  linegap() sets its own
        # step below; a text of one line is not moved by it.
        model.text_line_height = _DASH_TITLE_LINE_STEP
    if o.get("justification") in ("left", "center", "right"):
        model.text_align = o["justification"]
    elif str(o.get("justification") or "").strip() not in ("", "default"):
        # class horizontal takes its style names only, as typed (WP-45
        # ST-11; style_words_truth.json horizontal rows: l, le, r, c and
        # zzz are noted and the text keeps its alignment).
        _jw = str(o["justification"]).strip()
        _dash_warn_once(
            ("horizontal", _jw),
            "dash: named style %s not found in class horizontal, "
            "default attributes used" % _dash_display(_jw))
    is_label = type(model).__name__ == "Label"
    # placement() is a compass point of the plot region, set where the
    # box is placed (_dash_textbox_position, WP-43 LT-16), not text()'s
    # anchor from its point: placement(n) lifted the box out of the plot.
    v = {"top": "top", "middle": "middle", "baseline": "bottom",
         "bottom": "bottom"}.get(str(o.get("alignment", "")))
    if v is not None:
        if is_label:
            a = str(model.anchor)
            parts = a.split("_", 1)
            # S3 batch 15: a side-panel Label is styled before it is
            # placed, its anchor still "auto" (_dash_axis_title_label,
            # _dash_textbox_label), and its placer and the box fit read
            # alignment(); splitting "auto" failed the build.
            if a == "center" or len(parts) == 2:
                h = "center" if a == "center" else parts[1]
                v = "center" if v == "middle" else v
                model.anchor = "center" if (v, h) == ("center", "center") \
                    else f"{v}_{h}"
        else:
            model.vertical_align = v
    if "nobox" in o:
        model.background_fill_color = None
        model.border_line_color = None
    elif "box" in o:
        def col(*names):
            for n in names:
                if o.get(n):
                    return _textbox_color({"color": o[n]}, None,
                                          colours=colours,
                                          option=f"{option}({n})")
            return None
        # bcolor() is the fill's and the line's colour; its two notes
        # (D80 batch 8, note_class_truth.json graph
        # title(T,boxbcolor(bogus))|one: 2) are _dash_textbox_colour_notes's
        # above, on the key col() reads it under (D80 batch 14).
        fill = col("fcolor", "bfcolor", "bcolor")
        line = col("lcolor", "blcolor", "bcolor")
        # WP-43 LT-8: the box's own text box style's fill and line
        # (textboxstyle-heading.style and kin: `set fillcolor scheme
        # textbox', `set linestyle scheme textbox'); the subtitle's style
        # names its own fill (by_label_fill; stcolor's subheading_gs is
        # bylabel_outline).  text() keeps text_option_* (_dash_text_box).
        if scheme is None:
            dfill, dline, lw = None, "#000000", 1.0
        else:
            dfill = (scheme.by_label_fill if option == "subtitle"
                     else scheme.textbox_fill_color)
            dline = scheme.textbox_line_color
            lw = scheme.textbox_line_width
        # WP-43 LT-18: lstyle()/blstyle() is the frame's base line
        # (linestyle p1: #1A476F at medium, t_lstyle, t_blstyle); lcolor(),
        # lwidth() and their bl* twins win (t_lstyle_lcolor).
        lsty = o.get("lstyle") or o.get("blstyle")
        bundle = (scheme.style_bundle("line", str(lsty))
                  if lsty and scheme is not None else None) or {}
        model.background_fill_color = fill or model.background_fill_color \
            or dfill
        model.border_line_color = line or bundle.get("line") or dline
        if bundle.get("line_width") is not None:
            lw = bundle["line_width"]
        wname = "lwidth" if o.get("lwidth") else "blwidth"
        if o.get(wname):
            try:
                lw = T.translate_lwidth(o[wname], None, ref)
            except ValueError:
                _dash_style_note(f"{option}({wname})", o[wname],
                                 "line width")
        model.border_line_width = lw
        # A dashed or dotted frame is drawn with no stroke at all
        # (t_blpattern, t_blpattern_dot, t_lpattern: stroke-opacity 0);
        # a solid one is drawn (t_blpattern_solid).
        pname = "lpattern" if o.get("lpattern") else "blpattern"
        if o.get(pname):
            try:
                dash = T.translate_lpattern(o[pname])
            except ValueError:
                dash = None
                _dash_style_note(f"{option}({pname})", o[pname],
                                 "line pattern")
            if dash:
                model.border_line_alpha = 0.0
        elif bundle.get("line_dash"):
            model.border_line_alpha = 0.0

    def sides_px(sub):
        # Every marginstyle form, over the box's default sides (WP-43
        # LT-10: margin(l=20) sets the left side, the rest the text box
        # style's; legend_box_truth.json t_margin_l20, t_margin_4,
        # t_margin_lplus).
        start = ((_dash_textbox_margin_rel(scheme, option)
                  if scheme is not None and sub == "margin" else None)
                 or [0.0] * 4)
        sides, _noted = _dash_margin_px(o[sub], start, scheme, ref)
        if sides is None:
            _dash_style_note(f"{option}({sub})", o[sub], "margin")
            return None
        return [int(round(v)) for v in sides]
    if o.get("margin"):
        p = sides_px("margin")
        if p is not None:
            model.padding = {"left": p[0], "right": p[1], "bottom": p[2],
                             "top": p[3]}
    elif "box" in o and "nobox" not in o and scheme is not None:
        # D39 D-30.c: a box is its text plus the text box style's margin
        # (s2color's heading, subheading, body and small_body: vsmall, 0.6
        # units, measured from twoway's SVG); Bokeh draws a Title's box
        # round its text and padding, so the box is twoway's size.
        p = _dash_textbox_margin_px(scheme, name, option)
        if p is not None:
            model.padding = {"left": p[0], "right": p[1], "bottom": p[2],
                             "top": p[3]}
    # lalign()/blalign() outside moves the frame out by half its width
    # (t_lalign, t_blalign); inside is the default (t_lalign_in).  BokehJS
    # strokes the frame on the box's edge, so the padding grows by it.
    if "box" in o and "nobox" not in o and "outside" in (
            o.get("lalign"), o.get("blalign")):
        model.padding = _dash_added_text_edge(
            model.padding, round(float(model.border_line_width or 0) / 2))
    if o.get("bmargin") and not is_label:
        # bmargin() is the box's outer margin, drawn only with box (S3
        # batch 3, legend_box_truth.json: without box t_bm_t20, t_bm_l40,
        # c_bm_t20 and l1_bm_r20 draw as without it); with box twoway
        # reserves both sides across the box's panel -- t and b above or
        # below the plot, l and r beside it (t_box_bm_tb: 30 units for
        # t=20 b=10, l1_box_bm) -- as the Title's standoff, which
        # _dash_title_standoffs adds to the box's room.  Bokeh centres the
        # box in its standoff (BUGS.md "A boxed title's bmargin() is
        # centred across its panel ...").
        p = sides_px("bmargin")
        if p is not None and "box" in o and "nobox" not in o:
            try:
                clk = int(float(str(o.get("position") or "").strip()))
            except (TypeError, ValueError, OverflowError):
                clk = None
            beside = (str(option)[:1] in ("l", "r") and str(option)[1:2]
                      in ("1", "2")) or clk in (2, 3, 4, 8, 9, 10)
            across = p[0] + p[1] if beside else p[2] + p[3]
            base = model.standoff if isinstance(model.standoff, int) else 0
            model.standoff = max(0, int(base + across))
            model._dash_bm_extra = across
    if o.get("linegap"):
        try:
            gap = T.resolve_size(str(o["linegap"]), "line", 0.0, ref)
        except (ValueError, TypeError):
            gap = None
            _dash_style_note(f"{option}(linegap)", o["linegap"], "size")
        size_pt = T.css_to_pt(model.text_font_size)
        if gap is not None and size_pt:
            model.text_line_height = 1.0 + max(0.0, gap) / size_pt
    return model


def _dash_textbox_insert(fig, side, model, ring, tag=True):
    """Insert a side-panel *model* at ring *ring* (WP-31 D3).

    The model is tagged ``ring=<ring>`` (unless *tag* is false: an edge
    title at its own digit's ring, WP-31 D2b).  BokehJS lays a panel out from
    the frame outward in list order, so a larger ring goes further out:
    the model goes after the panel's axes and after every model whose
    ring is not larger -- an edge title its digit (1, 2), a Legend 3, a
    textbox its tag, anything else 0 -- as twoway orders its rings
    (title 7, subtitle 6, caption 5, note 4, legend 3; textbox_truth.json
    order, user_ring).
    """
    from bokeh.models import Axis, Legend, Title
    tags = list(getattr(model, "tags", None) or [])
    if tag and not any(str(t).startswith("ring=") for t in tags):
        model.tags = tags + [_dash_ring_tag(ring)]
    # Bokeh's own title slot is drawn outside the whole panel; a box of a
    # larger ring on the title's side (t1title("E", ring(8)), WP-31 D2b)
    # goes outside the title, so the title moves into the panel first, at
    # its own ring -- unless a Label is pinned to it (economist's band).
    t = getattr(fig, "title", None)
    sch = getattr(fig, "_dash_scheme", None)
    t_ring = sch.text_ring["title"] if sch is not None else 7
    if (t is not None and str(getattr(t, "text", "") or "").strip()
            and side == (getattr(fig, "title_location", None) or "above")
            and ring > t_ring
            and not any(getattr(getattr(m, a, None), "target", None) is t
                        for m in fig.center for a in ("x", "y"))):
        props = t.properties_with_values(include_defaults=False)
        props["tags"] = ["dash_textbox", "title", _dash_ring_tag(t_ring)]
        fig.title = None
        moved = Title(**props)
        _dash_span_move(fig, t, moved)
        _dash_textbox_insert(fig, side, moved, t_ring)

    def ring_of(m):
        tg = [str(t) for t in (getattr(m, "tags", None) or [])]
        for t in tg:
            if _dash_ring_of_tag(t) is not None:
                return _dash_ring_of_tag(t)
        if "dash_edge_title" in tg:
            k = next((t for t in tg if re.fullmatch(r"[tblr][12]title", t)),
                     "x1")
            return int(k[1])
        return 3 if isinstance(m, Legend) else 0
    panel = list(getattr(fig, side))
    # At one ring an edge title is the inner (a ring(2) subtitle shares
    # t2title's ring; twoway draws both in it, textbox_truth.json
    # user_ring).
    edge = "dash_edge_title" in list(getattr(model, "tags", None) or [])
    at = 0
    for i, m in enumerate(panel):
        r = ring_of(m)
        if isinstance(m, Axis) or r < ring or (r == ring and (
                not edge or "dash_edge_title" in list(
                    getattr(m, "tags", None) or []))):
            at = i + 1
    panel.insert(at, model)
    setattr(fig, side, panel)


#: A title-family box at 2, 3 or 4 o'clock is drawn right of the plot
#: region and one at 8, 9 or 10 left of it, level, its top, centre or
#: bottom on the plot region's (WP-43 LT-18; title_box_truth.json
#: t_pos<k>): clock -> (panel, frame symbol).
_DASH_TEXTBOX_SIDE_CLOCK = {2: ("right", "top"), 3: ("right", "center"),
                            4: ("right", "bottom"), 8: ("left", "bottom"),
                            9: ("left", "center"), 10: ("left", "top")}


def _dash_textbox_angle(opts):
    """The counter-clockwise angle (radians) orientation() turns a
    title-family box by (WP-43 LT-18): vertical reads upward, as twoway's
    rotate(-90) (t_or_vertical), rvertical downward, rhorizontal upside
    down; 0.0 for horizontal, none or a word twoway does not read.  The
    word is read as tb_orientstyle reads it (:func:`_dash_style_word`,
    WP-45 ST-2: ``hor``, ``vertic``, ``rhori``)."""
    v = _dash_style_word("tb_orientstyle",
                         (opts or {}).get("orientation") or "")
    return float(_DASH_ADDED_TEXT_ORIENT.get(v, 0.0) or 0.0)


def _dash_textbox_turned_anchor(angle, v, h):
    """The Label anchor that puts the (*v*, *h*) point of a box turned by
    *angle* (a multiple of a right angle) on the Label's point: the turned
    box's bottom centre is the unturned box's left centre at 90 degrees
    (WP-43 LT-18).  *v* is top, center or bottom, *h* left, center or
    right."""
    dx = {"left": -1, "center": 0, "right": 1}.get(h, 0)
    dy = {"bottom": -1, "center": 0, "top": 1}.get(v, 0)
    c, s = int(round(math.cos(angle))), int(round(math.sin(angle)))
    ux, uy = c * dx + s * dy, -s * dx + c * dy
    hh = {-1: "left", 0: "center", 1: "right"}[ux]
    vv = {-1: "bottom", 0: "center", 1: "top"}[uy]
    return "center" if (vv, hh) == ("center", "center") else f"{vv}_{hh}"


def _dash_textbox_label(fig, key, text, opts, scheme, place, *,
                        base_size=None, base_color=None, fill=None):
    """Draw a title-family box twoway turns, fixes or puts beside the plot
    as a ``Label`` in its side panel (WP-43 LT-18); returns the Label.

    A Label in a side panel gets that panel's slot: BokehJS sizes the slot
    to the Label's box turned by its angle and draws it unclipped
    (measured in Chrome under Bokeh 3.8 and 3.9, 04nov2026), so
    orientation() turns the text and its box together, as twoway does
    (t_or_vertical: the box 174 x 127 where t_box's is 127 x 174).  Above
    or below the plot the Label sits at the frame's left, centre or right
    (the box's align), its turned box's bottom on the slot's floor
    (screen y 0 is the slot's bottom); right or left of it (clocks 2-4,
    8-10, :data:`_DASH_TEXTBOX_SIDE_CLOCK`) at the slot's inner edge,
    level with the frame's top, centre or bottom.  width() and height()
    fix the box through :func:`_dash_text_box_fit` -- the size plus the
    box's margins, as twoway draws width(50) (t_width, t_height).
    Inserted by ring (:func:`_dash_textbox_insert`); tagged as
    :func:`_dash_textbox_draw` tags its models.  The text is raw: the
    canvas-text pass finishes it.
    """
    from bokeh.models import Label, Node
    T = OptionTranslator
    o = opts or {}
    angle = _dash_textbox_angle(o)
    side_clock = None if place.get("edge_row") else \
        _DASH_TEXTBOX_SIDE_CLOCK.get(place.get("clock"))
    if side_clock is not None:
        side, v = side_clock
        h = "left"
        x, y = 0, Node(target="frame", symbol=v)
    else:
        side, v = place["side"], "bottom"
        h = place["align"] if place["align"] in ("left", "center",
                                                  "right") else "center"
        x, y = Node(target="frame", symbol=h), 0
    m = Label(x=x, y=y, x_units="screen", y_units="screen", text=text,
              angle=angle, background_fill_color=fill,
              tags=["dash_textbox", key, _dash_ring_tag(place["ring"])])
    _dash_textbox_style(m, o, fig, scheme, key, base_size=base_size,
                        base_color=base_color)
    m.anchor = _dash_textbox_turned_anchor(angle, v, h)
    ref = T.size_ref_of(fig)
    fixed = {}
    for name in ("width", "height"):
        if o.get(name):
            try:
                fixed[name] = float(T.resolve_size(
                    str(o[name]), "gap", 0.0, ref)) * T.PX_PER_PT
            except (ValueError, TypeError):
                _dash_style_note(f"{key}({name})", o[name], "size")
    if fixed:
        pad = m.padding if isinstance(m.padding, dict) else dict.fromkeys(
            ("left", "right", "top", "bottom"), int(m.padding or 0))
        w = fixed.get("width")
        hgt = fixed.get("height")
        valign = {"top": "top", "bottom": "bottom", "baseline": "bottom"
                  }.get(str(o.get("alignment", "")), "middle")
        # S3 batch 17: with no alignment() twoway keeps a level
        # title-family box's text as far above the box's foot as in a
        # box of no height(), above, below and beside the plot
        # (title_box_truth.json t_height, t_height_scn, t_height_pos3),
        # as alignment(bottom) does.
        if not str(o.get("alignment", "") or "").strip() and not angle \
                and key in ("title", "subtitle", "caption", "note"):
            valign = "bottom"
        _dash_text_box_fit(
            fig, m,
            None if w is None else w + pad.get("left", 0)
            + pad.get("right", 0),
            None if hgt is None else hgt + pad.get("top", 0)
            + pad.get("bottom", 0), valign)
    _dash_textbox_insert(fig, side, m, place["ring"])
    return m


def _dash_textbox_needs_label(opts, place=None):
    """True when a title-family box outside the plot region is drawn as a
    side-panel Label (:func:`_dash_textbox_label`, WP-43 LT-18): it is
    turned (orientation()), fixed (width(), height()) or at a side clock
    (2-4, 8-10) -- but not a by() chrome cell's ring(0) box, a row of the
    edge side at its clock's horizontal (``edge_row``, WP-41 BY-1)."""
    o = opts or {}
    return bool(_dash_textbox_angle(o) or o.get("width") or o.get("height")
                or (place is not None and place.get("mode") == "side"
                    and not place.get("edge_row")
                    and place.get("clock") in _DASH_TEXTBOX_SIDE_CLOCK))


def _dash_textbox_draw(fig, key, text, opts, scheme, place, *,
                       base_size=None, base_color=None, fill=None):
    """Build, style and place one textbox (WP-31 D3); returns the model.

    *place* is :func:`_dash_textbox_position`'s answer.  Inside the plot
    region the box is a ``Label`` pinned by ``Node`` coordinates to the
    frame's compass point and put first in ``fig.center`` (the reference
    lines' Spans are added before the text boxes when saved and after them
    when served); otherwise a ``Title`` inserted by ring
    (:func:`_dash_textbox_insert`).  Tagged ``["dash_textbox", key,
    "ring=<n>"]``.  The text is raw: the canvas-text pass finishes it.
    """
    from bokeh.models import Label, Node, Title
    tags = ["dash_textbox", key, _dash_ring_tag(place["ring"])]
    if place["mode"] == "inside":
        m = Label(x=Node(target="frame", symbol=place["sx"]),
                  y=Node(target="frame", symbol=place["sy"]),
                  anchor=place["anchor"], text=text,
                  background_fill_color=fill, tags=tags)
        _dash_textbox_style(m, opts, fig, scheme, key, base_size=base_size,
                            base_color=base_color)
        fig.center = [m] + list(fig.center)
    elif _dash_textbox_needs_label(opts, place):
        # Turned, fixed or beside the plot (WP-43 LT-18).
        m = _dash_textbox_label(fig, key, text, opts, scheme, place,
                                base_size=base_size, base_color=base_color,
                                fill=fill)
    else:
        m = Title(text=text, align=place["align"], text_font_style="normal",
                  background_fill_color=fill, tags=tags)
        _dash_textbox_style(m, opts, fig, scheme, key, base_size=base_size,
                            base_color=base_color)
        _dash_textbox_insert(fig, place["side"], m, place["ring"])
        _dash_textbox_span(fig, m, opts, place["side"],
                           place.get("clock", 12), key=key, scheme=scheme)
    return m


#: Defaults for a caller with no scheme: s2color's clocks (subtitle 12, note
#: and caption 7) and centred justification.  Measured in Stata: the note is
#: ring(4) and the caption ring(5), so the caption sits BELOW the note, and
#: the note is the smaller of the two.
_DASH_TEXTBOX_DEFAULTS = {
    "note":     {"size": 11.0, "color": "#555555", "clock": 7,
                 "just": "center"},
    "caption":  {"size": 12.0, "color": "#555555", "clock": 7,
                 "just": "center"},
    "subtitle": {"size": 13.0, "color": "#444444", "clock": 12,
                 "just": "center"},
}

#: text() and ttext() (WP-30 P1.10): twoway's compass direction -> the
#: Label anchor that puts the text there from its point, the point being
#: that corner or edge of the text (twoway's place(ne) puts the box's
#: lower-left corner on the point; test/fixtures/added_text_truth.json).
#: dash.ado writes the canonical name (_dash_at_place).
_DASH_ADDED_TEXT_PLACE = {
    "n": "bottom_center", "ne": "bottom_left", "e": "center_left",
    "se": "top_left", "s": "top_center", "sw": "top_right",
    "w": "center_right", "nw": "bottom_right", "c": "center",
}

#: orientation() as twoway draws it -> a Bokeh angle (radians,
#: counter-clockwise): every spelling twoway took (_meta.orient; vertical
#: is twoway's rotate(-90), rvertical rotate(-270), rhorizontal
#: rotate(-180)).
_DASH_ADDED_TEXT_ORIENT = {
    "horizontal": 0.0, "horiz": 0.0,
    "vertical": math.pi / 2, "vert": math.pi / 2,
    "rvertical": -math.pi / 2, "rvert": -math.pi / 2,
    "rhorizontal": math.pi, "rhoriz": math.pi,
}

#: The sub-options an added_text record's at_opts may hold: the ones dash
#: draws (dash.ado's _dash_at_canon writes them in full).  Any other name
#: (a hand-written spec) is named once and not drawn.
_DASH_ADDED_TEXT_HONOURED = frozenset({
    # BEGIN table _DASH_ADDED_TEXT_HONOURED (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "size", "color", "justification", "orientation", "box", "nobox", "fcolor",
    "lcolor", "lwidth", "margin", "placement", "tstyle", "alignment", "width",
    "height", "linegap", "lstyle", "lpattern", "lalign",
    # END table _DASH_ADDED_TEXT_HONOURED
})

#: text()'s vertical alignment as a shift from middle's place, up, in
#: units of the text's size (WP-32, measured 18oct2026, s2color SVG of
#: ``text(30 3000 "TXT", alignment())`` at the default size and huge): the
#: baseline is below the point by 0.35 of the size at middle, 0.20 at top
#: and bottom alike and 0.50 at baseline; lines shift together.
_DASH_ADDED_TEXT_VSHIFT = {"middle": 0.0, "top": 0.15, "bottom": 0.15,
                           "baseline": -0.15}

#: text()'s fixed box (WP-43 LT-20; added_text_box_truth.json x_w, x_h,
#: x_wj_*, x_h_*): width(#) and height(#) fix the box, centred where the
#: text's own box is, the text placed in it by justification() and
#: alignment().  BokehJS draws a Label's box round its text and padding,
#: so the padding is set from the text's laid-out size: one callback per
#: figure, on its laid-out size and once the fonts are ready, holding
#: ``[label, {"w", "h", "pad", "edge", "valign"}]`` per Label, every
#: length in em of the Label's font, so a scale() or by() panel that
#: scales the font scales the box with it.  ``pad`` is the padding the
#: margin gives ([left, right, top, bottom]), ``edge`` the lalign() shift
#: added to every side after the fit; ``w``/``h`` null when not given.
#: The text is measured on an offscreen canvas in the Label's font; a text
#: wider than the box keeps its padding (twoway draws a box narrower than
#: its text, x_w_small, which a Label cannot).  Padding is written only
#: when it changes.
#:
#: S3 batch 15: BokehJS sizes a side-panel Label's slot from its turned
#: text plus its padding as given (TextAnnotationView._get_size: the
#: width plus left and right, the height plus top and bottom, bokeh.js
#: 3.8 and 3.9) but draws the padding in the Label's turned frame, so a
#: quarter-turned axis title's width() -- along the text, along the axis
#: -- widened its slot across the axis and moved the plot 154 px at
#: 1200 px, and its height() drew the box across the axis's labels and
#: moved nothing, where twoway moves the plot region by height()'s box
#: less the plain title and not by width() (axis_title_truth.json
#: ax13_w20, ax13_h10, ax13_box_wh and the x and right-hand rows).  An
#: item with ``turn`` (a quarter-turned axis title) has its Label's slot
#: sized from its padding's sides as drawn: one patch of
#: ``_get_size`` for the page, for the Labels the fits name only, and a
#: layout asked for when a Label is first named.
_DASH_TEXT_BOX_JS = """
const its = (typeof items !== "undefined" && Array.isArray(items)) ? items : [];
const turned = globalThis.dashTurnedSlots
  || (globalThis.dashTurnedSlots = (() => {
    const set = new WeakSet();
    try {
      const V = Bokeh.require("models/annotations/text_annotation")
        .TextAnnotationView;
      const own = V != null ? V.prototype._get_size : null;
      if (typeof own === "function" && !V.prototype.dashTurned) {
        V.prototype._get_size = function () {
          const s = own.call(this);
          const p = set.has(this.model) ? this.padding : null;
          if (p == null || s == null) { return s; }
          return {width: s.width - p.left - p.right + p.top + p.bottom,
                  height: s.height - p.top - p.bottom + p.left + p.right};
        };
        V.prototype.dashTurned = true;
      }
    } catch (e) { /* the slot BokehJS gives */ }
    return set;
  })());
const run = () => {
  let ctx = null;
  try { ctx = document.createElement("canvas").getContext("2d"); }
  catch (e) { ctx = null; }
  if (ctx == null) { return; }
  const n = Math.min(its.length, 100000);
  for (let i = 0; i < n; i++) {
    const it = its[i];
    if (!Array.isArray(it) || it[0] == null) { continue; }
    const lab = it[0], o = it[1] || {};
    let fresh = false;
    if (o.turn === true && !turned.has(lab)) {
      turned.add(lab);
      fresh = true;
    }
    const m = /^([0-9.]+)(pt|px)$/.exec(String(lab.text_font_size || ""));
    if (m == null) { continue; }
    const k = parseFloat(m[1]) * (m[2] === "pt" ? 96 / 72 : 1);
    if (!(k > 0)) { continue; }
    ctx.font = String(lab.text_font_style || "normal") + " " + k + "px " +
      String(lab.text_font || "helvetica");
    const lines = String(lab.text == null ? "" : lab.text).split("\\n");
    let tw = 0;
    const nl = Math.min(lines.length, 100000);
    for (let j = 0; j < nl; j++) {
      tw = Math.max(tw, ctx.measureText(lines[j]).width);
    }
    const lh = lab.text_line_height > 0 ? lab.text_line_height : 1.2;
    const th = nl * k * lh;
    const pd = Array.isArray(o.pad) ? o.pad : [0, 0, 0, 0];
    let L = pd[0] * k, R = pd[1] * k, T = pd[2] * k, B = pd[3] * k;
    if (typeof o.w === "number" && o.w > 0) {
      const ex = Math.max(0, o.w * k - tw - L - R);
      const f = {left: 0, center: 0.5, right: 1}[lab.text_align];
      const a = Math.round(ex * (f == null ? 0.5 : f));
      L = L + a; R = R + ex - a;
    }
    if (typeof o.h === "number" && o.h > 0) {
      const ex = Math.max(0, o.h * k - th - T - B);
      const g = {top: 0, middle: 0.5, bottom: 1, baseline: 1}[o.valign];
      const a = Math.round(ex * (g == null ? 0.5 : g));
      T = T + a; B = B + ex - a;
    }
    const e = (typeof o.edge === "number") ? o.edge * k : 0;
    const nd = {left: Math.max(0, Math.round(L + e)),
                right: Math.max(0, Math.round(R + e)),
                top: Math.max(0, Math.round(T + e)),
                bottom: Math.max(0, Math.round(B + e))};
    const cur = lab.padding;
    if (cur == null || typeof cur !== "object" || cur.left !== nd.left ||
        cur.right !== nd.right || cur.top !== nd.top ||
        cur.bottom !== nd.bottom) {
      lab.padding = nd;
    } else if (fresh && typeof Bokeh !== "undefined" && Bokeh.index != null) {
      // Its padding unchanged, the slot is laid out again for the patch.
      try {
        const v = Bokeh.index.find_one(lab);
        if (v != null && typeof v.request_layout === "function") {
          v.request_layout();
        }
      } catch (e) { /* the next layout */ }
    }
  }
};
run();
if (typeof document !== "undefined" && document.fonts &&
    document.fonts.ready) {
  document.fonts.ready.then(run);
}
"""


def _dash_text_box_fit(fig, label, w_px=None, h_px=None, valign=None,
                       edge_px=0.0, turn=False):
    """Register *label* on *fig*'s one ``_DASH_TEXT_BOX_JS`` callback
    (WP-43 LT-20): its box *w_px* wide and *h_px* tall (None: as its text
    and padding make it), the text placed by its justification and
    *valign*, *edge_px* (lalign()) added to every side after the fit.
    Every length is stored in em of the Label's font at build, with the
    padding it has now; a later call for the same Label replaces its
    item.  *turn* (a quarter-turned side-panel Label, S3 batch 15) sizes
    its slot from its padding's sides as drawn, written ``"turn": true``
    in its item only then."""
    from bokeh.models import CustomJS
    try:
        f = float(OptionTranslator.css_to_pt(label.text_font_size)) \
            * OptionTranslator.PX_PER_PT
    except (TypeError, ValueError):
        return
    if not f > 0:
        return
    p = label.padding
    if isinstance(p, dict):
        pad = [p.get("left", 0), p.get("right", 0), p.get("top", 0),
               p.get("bottom", 0)]
    else:
        pad = [int(p or 0)] * 4
    item = [label, {"w": None if w_px is None else round(w_px / f, 6),
                    "h": None if h_px is None else round(h_px / f, 6),
                    "pad": [round(float(v) / f, 6) for v in pad],
                    "edge": round(float(edge_px or 0.0) / f, 6),
                    "valign": valign or "middle"}]
    if turn:
        item[1]["turn"] = True
    # The fit writes this Label's padding from its font, so the width
    # scale leaves its four sides alone (S3 batch 2).
    label._dash_box_fit = True
    key0 = "change:" + _DASH_SPAN_KEYS[0]
    cb = next((c for c in fig.js_property_callbacks.get(key0, [])
               if getattr(c, "code", None) == _DASH_TEXT_BOX_JS), None)
    if cb is None:
        cb = CustomJS(args={"items": [item]}, code=_DASH_TEXT_BOX_JS)
        for k in _DASH_SPAN_KEYS[:2]:
            fig.js_on_change(k, cb)
        return
    cb.args = dict(cb.args, items=[it for it in cb.args.get("items", [])
                                   if it[0] is not label] + [item])


def _dash_text_annotations(fig, graph_opts, seen=None, key="", scheme=None,
                           *, defaults=None, sides=None, ring0=False):
    """note(), caption() and subtitle() as side-panel Titles, in both modes.

    The generated app carried its own copy of this loop, with its own
    size and colour helpers; one text now, with the unimplemented
    sub-options named.

    With *scheme* given, the defaults are Stata's text boxes: subtitle()
    is the subheading box (``gsize subheading``, ``color subheading``),
    caption() the body box, and note() the scheme's ``textboxstyle note``
    box -- small_body in most schemes, economist's reverse_big (white on
    an emidblue fill) -- in its own size, colour and fill (``gsize note``
    exists in every scheme and Stata's note reads nothing from it).  The
    sizes reach Bokeh as the scheme's own pt
    strings.  ``_DASH_TEXTBOX_DEFAULTS`` were literal px and #555555 under
    every scheme; they remain the defaults for a caller with no scheme.
    An explicit size() or color() sub-option still wins.

    Placement (WP-30 P1.2a): each box goes where the scheme's ``clockdir
    <box>_position`` and its text box's ``horizontal`` put it
    (:func:`_dash_textbox_place`), as a Title row of that side panel.  The
    loop order (note, caption, subtitle) keeps the note nearer the plot
    than the caption, as twoway's rings do.  A box at 1 or 11 o'clock whose
    title sits in the opposite corner is drawn in the title's band, as
    twoway draws economist's note (register P1.2.6): a Label pinned by
    Node coordinates to the title's top corner.  That Label goes to
    ``fig.center[0]``, because the reference lines' Spans are added before
    the text boxes when saved and after them when served.

    by() (WP-30 P1.15a): on a by() graph's panels the graph's subtitle()
    is not drawn as a row of its own: twoway gives each panel its label as
    the panel's subtitle(), so subtitle() replaces, leads or follows the
    label (probe r01; :func:`_dash_by_panel_label`), while note() and
    caption() stay on every panel (probe a01).  *sides* (a tuple of
    ``"above"``/``"below"``) draws only the boxes placed on those sides;
    *defaults* (``{box: text}``) gives a box a default text, kept when the
    option gives none (``_dash_textbox_or_default``) -- the chrome cells'
    ``Graphs by`` note (:func:`_dash_by_chrome`).  With *ring0* (the
    chrome cells, WP-41 BY-1) a box at ring(0) or position(0) is a row
    of the head side (``above``, clocks 10, 11, 12, 1 and 2) or the foot
    side (``below``, every other clock) at its clock's horizontal, as
    twoway draws by()'s ring(0) boxes on the array's edge; without it
    such a box is drawn inside the plot region.  At clocks 4-8 such a box
    is in neither: it is the ``"inner"`` side (the chrome's ring(0) row,
    between the panels and the x title, S3 batch 4), drawn below that
    row's frame.
    """
    from bokeh.models import Label, Node, Title
    # twoway's rings (scheme-s2color.scheme:1947-1950), for a caller with
    # no scheme.
    _rings = {"note": 4, "caption": 5, "subtitle": 6}
    _by = str((graph_opts or {}).get("by") or "").strip()
    _by_panels = bool(_by) and bool(_dash_parse_by(_by, warn=False)[0])
    for ann_key in ("note", "caption", "subtitle"):
        if ann_key == "subtitle" and _by_panels:
            continue
        raw = (graph_opts or {}).get(ann_key, "")
        has_default = bool(defaults) and ann_key in defaults
        if not raw and not has_default:
            continue
        d = _DASH_TEXTBOX_DEFAULTS[ann_key]
        if scheme is not None:
            size_default, color_default = {
                "subtitle": (scheme.subtitle_font_size,
                             scheme.subtitle_color),
                "caption": (scheme.caption_font_size, scheme.caption_color),
                "note": (scheme.note_text_font_size, scheme.note_text_color),
            }[ann_key]
            clock = scheme.text_clock.get(ann_key, d["clock"])
            just = scheme.text_just.get(
                {"subtitle": "subheading", "note": "small_body",
                 "caption": "body"}[ann_key], d["just"])
        else:
            size_default, color_default = f"{d['size']:g}px", d["color"]
            clock, just = d["clock"], d["just"]
        ring_default = (scheme.text_ring.get(ann_key, _rings[ann_key])
                        if scheme is not None else _rings[ann_key])
        # Placement first, from the raw sub-options, so a box on the other
        # side of a chrome cell (*sides*) is neither drawn nor named here.
        place = _dash_textbox_position(_parse_textbox_opt(raw)[1] if raw
                                       else {}, clock, ring_default, just,
                                       ann_key, note=False)
        side, align = place["side"], place["align"]
        if ring0 and place["mode"] == "inside":
            side = "above" if place["clock"] in (10, 11, 12, 1, 2) \
                else "below"
            align = place["sx"]
        slot = side
        if ring0 and place["mode"] == "inside" and \
                place["clock"] in (4, 5, 6, 7, 8):
            # S3 batch 4: at clocks 4-8 twoway draws by()'s ring(0) box
            # over the array's foot, above the shared x title
            # (by_text_truth.json bp68: NNN at y 2967.6 of 3240, the x
            # title at 3092.8): the ring(0) row's, not the foot's.
            slot = "inner"
        if sides is not None and slot not in sides:
            continue
        if has_default:
            text, opts = _dash_textbox_or_default(raw, ann_key,
                                                  defaults[ann_key], seen, key)
        else:
            text, opts = _dash_textbox(raw, ann_key, seen, key)
        if not text:
            continue
        place = _dash_textbox_position(opts, clock, ring_default, just,
                                       ann_key)
        if ring0 and place["mode"] == "inside":
            # WP-41 BY-1: a row of the edge side, nearest the panels.
            place = dict(place, mode="side", side=side, align=align,
                         ring=1, edge_row=True)
        # note()'s box is filled where the scheme's `textboxstyle note'
        # draws one (economist's reverse_big: emidblue).
        fill = (scheme.note_box_fill_color
                if scheme is not None and ann_key == "note" else None)
        title = getattr(fig, "title", None)
        in_band = (side == "above" and place["clock"] in (1, 11)
                   and title is not None
                   and str(getattr(title, "text", "") or "").strip()
                   and getattr(fig, "title_location", "above") == "above"
                   and getattr(title, "align", None)
                   == ("left" if place["clock"] == 1 else "right"))
        if in_band:
            # WP-45 PIC-4: a row of the above panel, not fig.center --
            # BokehJS clips every centre annotation to the frame
            # (AnnotationView.needs_clip is `layout == null'), so the
            # Label on the Title's Nodes there was never painted.  Its
            # Nodes put the box where twoway's is (test/fixtures/
            # economist_truth.json N_note_pr): the top at the graph
            # margin, which is the canvas's top (S3 batch 5: the graph
            # region's CSS padding is the margin, measured in headless
            # Chrome; an offset of one margin drew the box a margin
            # low), the right (left at clock 11) edge at the plot
            # region's, which is the frame's.  Its row is given back by
            # the row outside it (tag dash_band_note,
            # :func:`_dash_band_note_room`), as twoway's band holds the
            # title and the note side by side.  Its box has twoway's
            # margin (S3 batch 10, :func:`_dash_note_box_room`).
            band = Label(x=Node(target="frame", symbol=align),
                         y=Node(target="canvas", symbol="top"),
                         anchor="top_" + align, text=text,
                         background_fill_color=fill,
                         tags=["dash_textbox", ann_key,
                               _dash_ring_tag(place["ring"]),
                               "dash_band_note"])
            _dash_textbox_style(band, opts, fig, scheme, ann_key,
                                base_size=size_default,
                                base_color=color_default)
            if not ring0 and not getattr(fig, "_dash_by_graph", False):
                _dash_note_box_room(band, opts, scheme)
            fig.above = [band] + list(fig.above)
        else:
            drawn = _dash_textbox_draw(fig, ann_key, text, opts, scheme,
                                       place, base_size=size_default,
                                       base_color=color_default, fill=fill)
            if fill is not None and not ring0 \
                    and not getattr(fig, "_dash_by_graph", False) \
                    and isinstance(drawn, Title):
                # S3 batch 10: a side-panel note's box has twoway's
                # margin and is its row alone (economist_truth.json
                # N_note_only_pr, N_sub_note_pr); by()'s band is not
                # measured.
                _dash_note_box_room(drawn, opts, scheme)


#: The eight edge titles in twoway's order on each side: (option, side,
#: ring).  Ring 1 is nearest the plot region (WP-31 D2).
_DASH_EDGE_TITLES = (
    ("t1title", "above", 1), ("t2title", "above", 2),
    ("b1title", "below", 1), ("b2title", "below", 2),
    ("l1title", "left", 1), ("l2title", "left", 2),
    ("r1title", "right", 1), ("r2title", "right", 2),
)


def _dash_edge_titles(fig, graph_opts, seen=None, key="", scheme=None):
    """t1title() .. r2title() as side-panel Titles, in both modes (WP-31
    D2).

    twoway inserts each edge title beside the plot region in the ring its
    digit names (``_fr_title_parse_and_log.ado``: ring 1 or 2, position
    from the letter -- t above, b below, l left of, r right of -- l and r
    turned vertical), so the ``1`` title is nearest the plot, the ``2``
    title next, and the legend (ring 3), note, caption, subtitle and title
    outside both; every axis on that side is inside them (measured,
    test/fixtures/edge_title_truth.json).  Each is a ``Title`` tagged
    ``["dash_edge_title", <option>]``, inserted after the panel's leading
    axes and before everything else, ring 1 first: BokehJS lays a panel
    out from the frame outward and draws a Title in a left or right panel
    turned on its side, as twoway draws l and r.

    The text box is the scheme's ``textboxstyle <option>``
    (:attr:`SchemeParser.edge_title_styles`: subheading for the ``1``
    titles and body for the ``2`` titles in s2color, but subheading for
    b2title, which twoway builds with b1title's box); ``size()``,
    ``color()``, ``prefix`` and ``suffix`` as on title(), the other
    sub-options named once (:func:`_dash_textbox`).  The text is a
    canvas ``Title.text``, the sink note() already uses.
    """
    from bokeh.models import Axis, Title  # noqa: F401  # kept: a lint pass removes no import (S60 baseline)
    go = graph_opts or {}
    made = {}
    for k, side, ring in _DASH_EDGE_TITLES:
        raw = go.get(k, "")
        if not raw:
            continue
        text, opts = _dash_textbox(raw, k, seen, key)
        if not text:
            continue
        default_style = "subheading" if ring == 1 else "body"
        style = (scheme.edge_title_styles.get(k, default_style)
                 if scheme is not None else default_style)
        if scheme is not None:
            size_default, color_default = (
                scheme.textbox_style(style)
                or (scheme.subheading_font_size, scheme.subheading_color))
            align = scheme.text_just.get(style, "center")
        else:
            d = _DASH_TEXTBOX_DEFAULTS[
                "subtitle" if style == "subheading" else "caption"]
            size_default, color_default = f"{d['size']:g}px", d["color"]
            align = "center"
        px = _textbox_size(opts, size_default,
                           OptionTranslator.size_ref_of(fig), f"{k}(size)")
        colour, alpha = _textbox_color(
            opts, None, base=color_default,
            colours=getattr(fig, "_dash_scheme_colours", None),
            with_alpha=True, option=f"{k}(color)")
        # position() and ring() (WP-31 D2b): twoway's numbered title
        # takes the clock's side, level (no vertical turn), and orders by
        # ring on that side; ring(0) is not the plot region for it
        # (_fr_title_parse_and_log.ado; textbox_truth.json e_*).
        # clockdir's reading of position() (WP-45 ST-3).
        pos = _dash_style_word("clockdir", opts.get("position", ""))
        rr = str(opts.get("ring", "") or "").strip()
        user_pos = pos != ""
        # A real ring, ordered by value (WP-43 LT-9).
        user_ring = _dash_ring_value(rr) is not None
        if user_pos or user_ring:
            ring_k = _dash_ring_value(rr) if user_ring else ring
            if user_pos and pos == "0":
                place = _dash_textbox_position({"position": "0"}, 0, ring_k,
                                               "center", k)
            else:
                side_k, align_k = (_dash_textbox_place(int(pos), "center")
                                   if user_pos else (side, align))
                place = {"mode": "side", "side": side_k, "align": align_k,
                         "ring": ring_k}
            # The box sub-options too (WP-43 LT-19); size() and color()
            # are in the base already.
            o2 = {n: v for n, v in opts.items()
                  if n not in ("size", "color", "position", "ring")}
            m = _dash_textbox_draw(fig, k, text, o2, scheme, place,
                                   base_size=px if px is not None
                                   else size_default,
                                   base_color=colour if colour is not None
                                   else color_default)
            m.tags = ["dash_edge_title"] + list(m.tags)
            m.tags = [t for t in m.tags if t != "dash_textbox"]
            if alpha is not None:
                m.text_alpha = alpha
            continue
        # WP-43 LT-19: the box, justification(), margin(), tstyle() and
        # the rest on the Title (_dash_textbox_style), placement() along
        # its band; r1title() and r2title() read upward, as twoway draws
        # them rotate(-90) (_dash_edge_title_up).
        t = Title(text=text, align=align, text_font_style="normal",
                  tags=["dash_edge_title", k])
        _dash_textbox_style(t, opts, fig, scheme, k, base_size=size_default,
                            base_color=color_default)
        t.align = _dash_textbox_place_align(opts, t.align)
        made.setdefault(side, []).append(
            _dash_edge_title_up(t) if k in ("r1title", "r2title") else t)
    # Each at its digit's ring, after the axes and every model of a ring
    # not larger (WP-31 D2b: a user ring() among them).
    for side, titles in made.items():
        for t in titles:
            _dash_textbox_insert(fig, side, t, int(t.tags[1][1]), tag=False)


def _dash_edge_title_up(title):
    """A right edge title's ``Title`` as a ``Label`` reading upward (WP-43
    LT-19): twoway draws r1title() and r2title() rotate(-90), bottom to
    top (title_box_truth.json e_r1_dir, e_r2_dir; by()'s own, e_by_r_dir),
    where BokehJS turns a right-panel Title to read downward.  The Label
    takes the Title's text, font, size, colour, alignment, box and tags
    (and its canvas-text mark), and is turned a right angle
    counter-clockwise in the right panel's slot -- which BokehJS sizes to
    the turned box and does not clip (measured in Chrome, Bokeh 3.8 and
    3.9) -- its turned box's left edge on the slot's inner edge and level
    with the frame's centre, where the Title was centred.  No overlay
    (D69)."""
    from bokeh.models import Label, Node
    kw = {}
    for p in ("text", "text_font", "text_font_size", "text_font_style",
              "text_color", "text_alpha", "text_align", "text_line_height",
              "background_fill_color", "background_fill_alpha",
              "border_line_color", "border_line_alpha", "border_line_width",
              "border_line_dash", "padding", "tags", "name"):
        if p in title.properties_with_values(include_defaults=False):
            kw[p] = getattr(title, p)
    lab = Label(x=0, y=Node(target="frame", symbol="center"),
                x_units="screen", y_units="screen", angle=math.pi / 2,
                anchor=_dash_textbox_turned_anchor(math.pi / 2, "center",
                                                   "left"), **kw)
    if getattr(title, _DASH_GRAPH_TEXT_DONE, False):
        setattr(lab, _DASH_GRAPH_TEXT_DONE, True)
    return lab


def _dash_added_text_opts(opts, seen=None, key="", scheme=None,
                          ref_in=4.0, base_pt=None, base_color=None):
    """One added_text record's sub-options read for drawing (WP-30 P1.10).

    *opts* is the record's ``at_opts`` (dash.ado's canonical names,
    ``_dash_at_canon``).  Returns ``{"anchor", "angle", "align", "px",
    "color", "box", "fill", "line", "lwidth", "padding"}``, None for a
    sub-option not given: the anchor of placement()
    (``_DASH_ADDED_TEXT_PLACE``; a name it lacks is east, as twoway draws
    an unknown one), the angle of orientation(), justification()'s
    alignment, size() as a CSS pt string (S08's units, ``*#`` of
    *base_pt*), color(), fcolor() and lcolor() through the colour grammar
    (S30, S43; a bare ``*#`` adjusts *base_color*), box (True) or nobox
    (False), lwidth() in pixels and margin() as ``{"left", "right",
    "top", "bottom"}`` pixels (the scheme's margin ladder).  A name outside
    ``_DASH_ADDED_TEXT_HONOURED`` is named once (*seen*, *key*) and not
    drawn.
    """
    T = OptionTranslator
    _text, o = _parse_textbox_opt('"", ' + str(opts or ""))
    out = dict.fromkeys(("anchor", "angle", "align", "px", "color", "box",
                         "fill", "line", "lwidth", "padding", "valign",
                         "width_px", "height_px", "gap_pt", "lstyle",
                         "dash", "lalign"))
    bad = [k if v == k else f"{k}({v})" for k, v in o.items()
           if k not in _DASH_ADDED_TEXT_HONOURED]
    _dash_report_suboptions("text", bad, seen, key)
    # tstyle() (WP-31 D13): the base size and colour, before size() and
    # color(), as on the four main boxes (_dash_textbox_style); twoway
    # draws text(30 2000 "P", tstyle(heading)) at heading's 14pt.
    styled = None
    if o.get("tstyle"):
        sch = scheme if scheme is not None else \
            SchemeParser.resolve_or_fallback("s2color", "text()")
        styled = sch.textbox_style(str(o["tstyle"]))
        if styled is None:
            _dash_warn_once(
                ("textboxstyle", str(o["tstyle"])),
                "dash: named style %s not found in class textboxstyle, "
                "default attributes used" % _dash_display(str(o["tstyle"])))
            styled = sch.textbox_style("body")
        if styled is not None:
            base_pt, base_color = styled
    if o.get("placement"):
        out["anchor"] = _DASH_ADDED_TEXT_PLACE.get(
            o["placement"], _DASH_ADDED_TEXT_PLACE["e"])
    if o.get("orientation"):
        out["angle"] = _DASH_ADDED_TEXT_ORIENT.get(o["orientation"])
    if o.get("justification") in ("left", "center", "right"):
        out["align"] = o["justification"]
    if o.get("alignment") in _DASH_ADDED_TEXT_VSHIFT:
        out["valign"] = o["alignment"]
    elif o.get("alignment"):
        # twoway names any other value, an abbreviation too, and draws it
        # where bottom is drawn (added_text_box_truth.json al_t .. al_base;
        # WP-43 LT-11).
        _dash_warn_once(
            ("vertical_text", str(o["alignment"])),
            "dash: named style %s not found in class vertical_text, "
            "default attributes used" % _dash_display(str(o["alignment"])))
        out["valign"] = "bottom"
    out["px"] = _textbox_size(o, base_pt, ref_in, "text(size)")
    out["color"] = _textbox_color(o, None, base=base_color)
    if styled is not None:
        out["px"] = out["px"] or base_pt
        out["color"] = out["color"] or base_color
    if "box" in o:
        out["box"] = True
    elif "nobox" in o:
        out["box"] = False
    for name, slot in (("fcolor", "fill"), ("lcolor", "line")):
        if o.get(name):
            out[slot] = _textbox_color({"color": o[name]}, None)
    if o.get("lwidth"):
        try:
            out["lwidth"] = T.translate_lwidth(o["lwidth"], None, ref_in)
        except ValueError:
            _dash_style_note("text(lwidth)", o["lwidth"], "line width")
    # WP-43 LT-20: width() and height() (sizes, px), linegap() (pt),
    # lstyle() (the line style's bundle, its colour, width and pattern the
    # frame's base), lpattern() and lalign().
    for name, slot in (("width", "width_px"), ("height", "height_px")):
        if o.get(name):
            try:
                out[slot] = int(round(T.resolve_size(
                    str(o[name]), "gap", 0.0, ref_in) * T.PX_PER_PT))
            except (ValueError, TypeError):
                _dash_style_note(f"text({name})", o[name], "size")
    if o.get("linegap"):
        try:
            out["gap_pt"] = max(0.0, float(T.resolve_size(
                str(o["linegap"]), "line", 0.0, ref_in)))
        except (ValueError, TypeError):
            _dash_style_note("text(linegap)", o["linegap"], "size")
    if o.get("lstyle"):
        sch = scheme if scheme is not None else \
            SchemeParser.resolve_or_fallback("s2color", "text()")
        out["lstyle"] = sch.style_bundle("line", str(o["lstyle"]))
    if o.get("lpattern"):
        try:
            out["dash"] = T.translate_lpattern(str(o["lpattern"]))
        except (ValueError, TypeError):
            _dash_style_note("text(lpattern)", o["lpattern"],
                             "line pattern")
    if o.get("lalign") in ("inside", "outside", "center"):
        out["lalign"] = o["lalign"]
    elif o.get("lalign"):
        _dash_style_note("text(lalign)", o["lalign"], "line alignment")
    if o.get("margin"):
        # Every marginstyle form (WP-43 LT-10, x_box_ml10).
        px, _noted = _dash_margin_px(o["margin"], [0.0] * 4, scheme)
        if px is None:
            _dash_style_note("text(margin)", o["margin"], "margin")
        else:
            out["padding"] = {"left": int(round(px[0])),
                              "right": int(round(px[1])),
                              "bottom": int(round(px[2])),
                              "top": int(round(px[3]))}
    return out


def _dash_added_text_edge(pad, edge):
    """*pad* (an int or a {left, right, top, bottom} dict of ints) with
    *edge* px added to every side, each floored at 0 (lalign(); WP-43
    LT-20)."""
    if not isinstance(pad, dict):
        pad = dict.fromkeys(("left", "right", "top", "bottom"), int(pad or 0))
    return {k: max(0, int(round(float(pad.get(k, 0)) + edge)))
            for k in ("left", "right", "top", "bottom")}


def _dash_added_text(fig, graph_opts, scheme=None, seen=None, key="",
                     budget=None, limits=None):
    """text() and ttext(): each added_text record a data-unit Label (WP-30
    P1.10), in both modes.

    dash.ado writes one record per point (``_dash_added_text``):
    ``at_y``/``at_x`` in Stata units of the axis pair ``at_yaxis``/
    ``at_xaxis``, ``at_lines`` and ``at_opts``.  Each is drawn at its
    point through S35's per-axis date kinds (``_dash_axis_positions``), on
    the y2/x2 range when its axis is 2 (skipped, and named once, on a
    figure without that range), with the scheme's ``text_option`` box
    (size, colour, placement, justification, box, fill, outline, line
    width, margin) where its sub-options say nothing
    (:func:`_dash_added_text_opts`).  The Label goes to ``fig.center``,
    never a renderer, so the axis hull never reads it and twoway's rule
    holds: a text never widens an axis.  Its size is the unpaneled one;
    a by() panel's multiplier is applied once, later, by
    ``_dash_by_scale_panel``.  The text is raw: the canvas-text pass
    (``_dash_finish_graph_text``) finishes it, in both modes.

    A record that is not as dash.ado writes it -- non-finite numbers, an
    axis outside 1-2, a line that is no string, or at_opts over 4,096
    characters -- is not drawn and named once.  Its lines have no count or
    length bound: twoway draws a typed text() of any length (measured to
    100,000 characters and 300 lines).  *budget* (``{"n": ...}``,
    one per render) counts the Labels over every figure; past the
    ``added_text`` limit of *limits* a DashLimitError is raised, the
    renderer's own bound for a spec dash.ado did not write.
    """
    from bokeh.models import Label
    recs = (graph_opts or {}).get("added_text")
    if not recs:
        return
    if scheme is None:
        scheme = SchemeParser.resolve_or_fallback("s2color", "text()")
    limit = (limits or {}).get("added_text") or _DASH_LIMITS["added_text"][0]
    ref_in = OptionTranslator.size_ref_of(fig)
    base_pt = scheme.text_option_font_size
    base_color = scheme.text_option_color

    bad = 0
    for rec in (recs if isinstance(recs, list) else [None]):
        lines = rec.get("at_lines") if isinstance(rec, dict) else None
        ok = (isinstance(rec, dict)
              and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                      and math.isfinite(float(v))
                      for v in (rec.get("at_y"), rec.get("at_x")))
              and rec.get("at_yaxis", 1) in (1, 2)
              and rec.get("at_xaxis", 1) in (1, 2)
              and not isinstance(rec.get("at_yaxis", 1), bool)
              and not isinstance(rec.get("at_xaxis", 1), bool)
              and isinstance(lines, list)
              and all(isinstance(s, str) for s in lines)
              and isinstance(rec.get("at_opts", ""), str)
              and len(rec.get("at_opts", "")) <= 4096)
        if not ok:
            bad += 1
            continue
        names = {}
        for ax, which in (("x", rec.get("at_xaxis", 1)),
                          ("y", rec.get("at_yaxis", 1))):
            rname = ax + "2" if which == 2 else None
            if rname is not None and rname not in (
                    fig.extra_x_ranges if ax == "x" else fig.extra_y_ranges):
                names = None
                break
            names[ax] = rname
        if names is None:
            bad += 1
            continue
        pos = {}
        for ax in ("x", "y"):
            kind = _dash_axis_date_kind(fig, names[ax] or ax)
            pos[ax] = _dash_axis_positions([rec["at_" + ax]], kind)[0]
        if pos["x"] is None or pos["y"] is None:
            bad += 1
            continue
        if budget is not None:
            budget["n"] = budget.get("n", 0) + 1
            if budget["n"] > limit:
                raise DashLimitError(
                    f"dash: this dashboard draws more than {limit:,} added "
                    "texts (text() and ttext() points times by() panels).  "
                    + _dash_limit_hint("added_text", "draw more", start=True)
                    + ".")
        o = _dash_added_text_opts(rec.get("at_opts", ""), seen, key, scheme,
                                  ref_in, base_pt, base_color)
        boxed = o["box"] if o["box"] is not None else scheme.text_option_box
        pad = o["padding"]
        if pad is None:
            pad = _dash_added_text_opts(
                f"margin({scheme.text_option_margin})", None, "", scheme,
                ref_in)["padding"] or 0
        kw = {}
        if names["x"]:
            kw["x_range_name"] = names["x"]
        if names["y"]:
            kw["y_range_name"] = names["y"]
        # alignment(), else the scheme's `vertical_text text_option'
        # (WP-32): a shift from middle's place along the text's own up.
        font = o["px"] or base_pt
        angle = o["angle"] or 0.0
        try:
            _shift = _DASH_ADDED_TEXT_VSHIFT.get(
                o["valign"] or scheme.text_option_vertical, 0.0) \
                * float(OptionTranslator.css_to_pt(font)) \
                * OptionTranslator.PX_PER_PT
        except (TypeError, ValueError):
            _shift = 0.0
        # A fixed height (WP-43 LT-20, x_h_*): the box stays centred on
        # its place and alignment() places the text inside it.
        if o["height_px"] is not None:
            _shift = 0.0
        kw["x_offset"] = round(-math.sin(angle) * _shift, 4) + 0.0
        kw["y_offset"] = round(math.cos(angle) * _shift, 4) + 0.0
        # The frame (WP-43 LT-20; added_text_box_truth.json x_lst .. x_la_*,
        # drawn only with box): lstyle()'s colour, width and pattern, then
        # lcolor(), lwidth() and lpattern() over them in either order (x_lst_lc,
        # x_lc_lst); lalign(outside) moves the box's edge out by half the
        # line, inside in by half (Bokeh strokes the box centred on it);
        # with no lalign() twoway strokes the frame inside (x_box, x_lw:
        # the stroke clipped to the box), as lalign(inside).
        bundle = o["lstyle"] or {}
        lcol = o["line"] or bundle.get("line") or \
            scheme.text_option_line_color
        lw = o["lwidth"] if o["lwidth"] is not None else \
            bundle.get("line_width", scheme.text_option_line_width)
        ldash = o["dash"] if o["dash"] is not None else \
            (bundle.get("line_dash") or [])
        edge = 0.0
        lal = o["lalign"] or "inside"
        if boxed and lal in ("outside", "inside"):
            edge = (0.5 if lal == "outside" else -0.5) * float(lw or 0.0)
            if o["width_px"] is None and o["height_px"] is None:
                pad = _dash_added_text_edge(pad, edge)
        # The line step is the size, plus linegap()'s gap (x_ctl, x_lg).
        kw["text_line_height"] = 1.0
        if o["gap_pt"] is not None:
            try:
                kw["text_line_height"] = round(1.0 + o["gap_pt"] / float(
                    OptionTranslator.css_to_pt(font)), 6)
            except (TypeError, ValueError, ZeroDivisionError):
                pass
        # C0 controls and DEL are not drawn (A34): a char(30) a line holds
        # is its own, never the copies' separator.
        label = Label(
            x=pos["x"], y=pos["y"], x_units="data", y_units="data",
            text="\n".join(re.sub(r"[\x00-\x1f\x7f]", "", s)
                           for s in lines),
            anchor=o["anchor"] or _DASH_ADDED_TEXT_PLACE.get(
                scheme.text_option_placement, "center"),
            angle=angle,
            text_align=o["align"] or scheme.text_option_justification,
            text_font_size=font,
            text_color=o["color"] or base_color,
            background_fill_color=(o["fill"] or scheme.text_option_fill_color)
            if boxed else None,
            border_line_color=lcol if boxed else None,
            border_line_width=lw,
            border_line_dash=ldash if boxed else [],
            padding=pad, tags=["dash_added_text"], **kw)
        fig.add_layout(label, "center")
        if o["width_px"] is not None or o["height_px"] is not None:
            _dash_text_box_fit(fig, label, o["width_px"], o["height_px"],
                               o["valign"] or scheme.text_option_vertical,
                               edge)
    if bad:
        _dash_warn_once(
            ("added_text", key, bad),
            f"dash: graph '{_dash_display(str(key))}': {bad} added_text "
            "entr" + ("y was" if bad == 1 else "ies were") + " not drawn "
            "(a hand-written added_text entry, or one on an axis the graph "
            "does not draw).")


def _dash_hover_text_column(var):
    """The derived hover-label column for *var* (TR-14.9, G16, WP-28 S14):
    the ``__dash`` prefix Section 07 reserves, so a user column of that
    name is refused before it could be silently overwritten (G1)."""
    return f"{_DASH_RP}_hover_{var}"


def _dash_add_hover_text(source, var, vlabels):
    """Write *var*'s value-label text into its hover column on *source*
    when it is absent (TR-14.9, G16, WP-28 S14) -- a derived column like
    any other, so it survives a saved snapshot rebuild
    (``_snapshot_of``/``_FILTER_JS``) and a served redraw the same way
    ``__dash_mlabel_*`` does.

    Args:
        source: A Bokeh ``ColumnDataSource`` (or anything with a ``.data``
            mapping), already carrying *var*'s own column.
        var: The variable's name.
        vlabels: ``{code: text}`` (:func:`_dash_value_labels_for`).

    Returns:
        The column's name, or ``None`` when *source* carries no *var*
        column to derive it from (nothing is written); an existing
        column of that name is never overwritten.
    """
    col = _dash_hover_text_column(var)
    data = getattr(source, "data", None)
    if data is None:
        return None
    # A shadowed user variable is read from its alias (WP-31 G3).
    src_col = GlyphMapper._user_field(var, data)
    if src_col not in data:
        return None
    if col in data:
        return col
    vals = data[src_col]
    try:
        n = len(vals)  # noqa: F841  # kept as written (S60 baseline: no behaviour change in a lint pass)
    except TypeError:
        return None
    out = [GlyphMapper._mlabel_value_text(v, vlabels) for v in vals]
    # An extended missing value shows its value label, else .a (WP-31 G1).
    codes = data.get(_DASH_CODE_PREFIX + str(var))
    if codes is not None and len(codes) == len(out):
        out = [_dash_code_text(c, vlabels) if isinstance(c, str) and c
               else t for t, c in zip(out, codes)]
    data[col] = out
    return col


def _dash_add_code_text(source, var, fmt="", storage="", vlabels=None,
                        dp="period"):
    """Write the tooltip text of a variable holding extended missing values
    into ``__dasht_<var>`` on *source* (WP-31 G1): each row's value in the
    variable's display format (``%9.0g`` when it has none a page writes),
    ``.`` for ``.``, and a coded row's value label or ``.a``.  The tooltip
    reads the column with no formatter, so the formatter models stay one
    per display format.  Returns the column's name, or None when *source*
    carries no *var* or no code column; an existing column is kept.
    """
    data = getattr(source, "data", None)
    codes_col = _DASH_CODE_PREFIX + str(var)
    if data is None or codes_col not in data:
        return None
    src_col = GlyphMapper._user_field(var, data)
    if src_col not in data:
        return None
    col = _DASH_CODE_TEXT_PREFIX + str(var)
    if col in data:
        return col
    fmt = fmt if _dash_fmt_kind(fmt) in ("f", "g", "e") else "%9.0g"
    out = []
    texts = _dash_fmt_texts(list(data[src_col]), fmt, storage or None, dp=dp)
    for v, c, t in zip(data[src_col], data[codes_col], texts):
        if isinstance(c, str) and c:
            out.append(_dash_code_text(c, vlabels))
        elif GlyphMapper._mlabel_missing(v):
            out.append(".")
        else:
            out.append(t)
    data[col] = out
    return col


def _dash_table_text_frame(df, variables, formats, storage_types,
                           value_labels, value_label_names, variable_labels,
                           date_vars, dp="period", bcal=None):
    """Add each listed variable's display text to *df* as the string column
    ``__dash_tbl_<var>`` (WP-31 H2t); return ``[(var, title)]``.

    A number is ``_dash_fmt_text`` under the variable's format (a value
    label when one applies), a date its date text under its own format, a
    missing value ``.`` (an extended code its letter or its label), a
    string variable its value.  Each DISTINCT value is written once and
    mapped onto the rows, so 100,000 rows of six variables cost six small
    formatting passes, not 600,000 calls.  *title* is the variable's label,
    else its name.  A variable *df* lacks is skipped.
    """
    formats = formats if isinstance(formats, dict) else {}
    storage_types = storage_types if isinstance(storage_types, dict) else {}
    variable_labels = (variable_labels if isinstance(variable_labels, dict)
                       else {})
    date_vars = date_vars if isinstance(date_vars, dict) else {}
    out = []
    for var in variables or []:
        if var not in df.columns:
            continue
        col = df[var]
        fmt = str(formats.get(var, "") or "")
        vmap = _dash_value_labels_for(var, value_labels, value_label_names)
        is_dt = bool(pd.api.types.is_datetime64_any_dtype(col))
        if is_dt:
            num = pd.Series(np.nan, index=col.index)
            ok = col.notna().to_numpy()
            num[ok] = (col[ok].astype("datetime64[ms]").astype("int64")
                       .astype(float).to_numpy())
        elif pd.api.types.is_numeric_dtype(col):
            num = col.astype(float)
        else:
            df[_DASH_TABLE_PREFIX + var] = (
                col.astype(object).where(col.notna(), "").map(str))
            out.append((var, variable_labels.get(var) or var))
            continue
        kind = str(date_vars.get(var) or "") or "td"
        tmap = {}
        uniq = [float(v) for v in pd.unique(num.dropna().to_numpy())]
        if is_dt:
            svs = _dash_stata_values_of(uniq, kind)
            for v, sv, t in zip(uniq, svs, _dash_fmt_texts(
                    svs, _dash_date_fmt(fmt, kind), dp=dp, bcal=bcal)):
                tmap[v] = "." if sv is None else t
        else:
            for v, t in zip(uniq, _dash_fmt_texts(
                    uniq, fmt or "%9.0g", storage_types.get(var) or None,
                    dp=dp, bcal=bcal)):
                lab = (vmap.get(str(int(v))) if (vmap and v.is_integer())
                       else None)
                if lab is None and vmap:
                    lab = vmap.get(str(v))
                tmap[v] = (_dash_graph_text_plain(lab) if lab is not None
                           else t)
        text = num.map(tmap).astype(object)
        miss = text.isna()
        text[miss] = "."
        codes = _DASH_CODE_PREFIX + var
        if bool(miss.any()) and codes in df.columns:
            for i, c in df.loc[miss, codes].items():
                if isinstance(c, str) and c in _DASH_CODE_LETTERS:
                    text[i] = _dash_graph_text_plain(_dash_code_text(c, vmap))
        df[_DASH_TABLE_PREFIX + var] = text
        out.append((var, variable_labels.get(var) or var))
    return out


def _dash_literal_text(val):
    """``repr(val)`` when it reads back through ``ast.literal_eval`` as a
    value equal to *val*, else None: the test ``ServerAppBuilder`` makes of
    each module constant it writes into an app.  Each value's answer is
    kept while that same object is the value, so a build checks a constant
    once per process rather than once per build (02nov2026)."""
    import ast as _ast
    text = repr(val)
    hit = _DASH_LITERAL_ROUND_TRIP.get(text)
    if hit is None or hit[0] is not val:
        try:
            good = _ast.literal_eval(text) == val
        except (ValueError, SyntaxError, TypeError):
            good = False
        hit = (val, good)
        _DASH_LITERAL_ROUND_TRIP[text] = hit
    return text if hit[1] else None
#: ``_supply_missing_constants``: a value's repr -> whether it round-trips
#: through ``ast.literal_eval`` (02nov2026: checked anew every build).
_DASH_LITERAL_ROUND_TRIP: dict = {}
