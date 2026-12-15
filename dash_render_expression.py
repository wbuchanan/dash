"""dash_render_expression.py -- a part of dash's renderer: the expression evaluator: if, in, function plots, numlists, time-series operators.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations


def _dash_attach_stored_points(spec):
    """The spec with the points of each graph Stata's own command drew
    back on its layers (WP-57b 57b-05).

    Stata keeps a graph's text in one macro, which holds c(macrolen)
    characters, so the stored-points route files a layer's points off it
    and the spec carries them beside the graphs, as the top-level member
    ``"stored_points"``: ``{<graph name>: {<layer>: {"points": ..}}}``
    (dash.ado's _dash_fn_spec_tail).  A layer whose command member
    (``options.cm``; ``options.xtab`` on a type Stata does not have)
    holds ``"off"`` takes its entry: each member of the
    entry goes to ``cm``, a dict joining the member's of the same key (a
    graph matrix's ``mx``: its names in the text, its series in the
    table), and ``"off"`` is dropped.  A graph is named as
    :func:`_dash_attach_function_points` names it.  Called before the
    panels of a by() or combined graph are parted
    (``_dash_panel_grid_route``); a spec with no table comes back a
    copy without the member.  The input is never mutated."""
    if not isinstance(spec, dict):
        return spec
    out = dict(spec)
    sps = out.pop("stored_points", None)
    graphs = out.get("graphs")
    if not isinstance(sps, dict) or not sps or not isinstance(graphs, list):
        return out
    graphs = list(graphs)
    seen = set()
    for gi, g in enumerate(graphs):
        if not isinstance(g, dict):
            continue
        go = g.get("graph_options")
        name = str((go.get("name") if isinstance(go, dict) else None)
                   or g.get("name") or "")
        if name in seen:
            continue
        seen.add(name)
        stab = sps.get(name)
        plots = g.get("plots")
        if not isinstance(stab, dict) or not isinstance(plots, list):
            continue
        plots = list(plots)
        for k, p in enumerate(plots):
            o = p.get("options") if isinstance(p, dict) else None
            # (WP-60: "xtab" is the same member on a plot of a type Stata
            # does not have -- dash network's node and link tables.)
            for member in ("cm", "xtab"):
                cm = o.get(member) if isinstance(o, dict) else None
                if not isinstance(cm, dict) or not cm.get("off"):
                    continue
                ent = stab.get(str(cm.get("layer")))
                if not isinstance(ent, dict):
                    continue
                cm = {a: b for a, b in cm.items() if a != "off"}
                for a, b in ent.items():
                    cm[a] = dict(cm[a], **b) if isinstance(b, dict) \
                        and isinstance(cm.get(a), dict) else b
                o = dict(o, **{member: cm})
                plots[k] = dict(p, options=o)
        graphs[gi] = dict(g, plots=plots)
    out["graphs"] = graphs
    return out


def _dash_attach_function_points(spec):
    """The spec with each function layer's stored points on its plot.

    Stata writes a function layer's points beside the graphs, as the
    top-level member ``"function_points"``: ``{<graph name>: {<k>: points}}``
    with k the layer's place in the graph's plots, from 1 (WP-29 P0.6;
    dash.ado's _dash_fn_spec_tail).  Both renderers call this first, before
    the spec is capped or embedded, so a plot carries ``"points"`` and
    ``GlyphMapper.map_function`` draws them; the served app embeds plots
    that already hold them.

    A graph is named by ``graph_options.name``, else ``name``, else ""
    (the one-line form's graph); only the first graph of a name takes a
    table.  A fit layer drawn with estopts(), predopts() or estcmd()
    (``_DASH_FIT_POINT_TYPES``) takes its points in its options (WP-31
    C4).  A key that is not 1-4 ASCII digits, a place past the plots, a
    plot of another type, and a table that is not a dict are ignored.  The points themselves are checked where they are drawn
    (``_dash_function_points``).  The input is never mutated; the copy has
    no ``"function_points"``.

    WP-37 TR-13: the top-level member ``"contour_grids"`` (``{<graph
    name>: {<k>: object}}``, written after the points by
    _dash_fn_spec_tail) holds the polygons twoway__contour_gen made for a
    contour or contourline layer at export -- one object, or under by()
    ``{"panels": [..], "total": ..}`` -- and goes to that layer's options
    as ``"contour_gen"``, under the same key checks; the object itself is
    checked where it is drawn (``_dash_contour_gen_of``).  The copy has no
    ``"contour_grids"``.
    """
    if not isinstance(spec, dict):
        return spec
    out = _dash_attach_stored_points(spec)
    fp = out.pop("function_points", None)
    cgs = out.pop("contour_grids", None)
    graphs = out.get("graphs")
    if not isinstance(fp, dict):
        fp = {}
    if not isinstance(cgs, dict):
        cgs = {}
    if not (fp or cgs) or not isinstance(graphs, list):
        return out
    graphs = list(graphs)
    seen = set()
    for gi, g in enumerate(graphs):
        if not isinstance(g, dict):
            continue
        go = g.get("graph_options")
        name = str((go.get("name") if isinstance(go, dict) else None)
                   or g.get("name") or "")
        if name in seen:
            continue
        seen.add(name)
        table = fp.get(name)
        plots = g.get("plots")
        if not isinstance(plots, list):
            continue
        plots = list(plots)
        changed = False
        ctab = cgs.get(name)
        for key, val in (ctab.items() if isinstance(ctab, dict) else ()):
            if not isinstance(key, str) or not re.fullmatch(r"[0-9]{1,4}", key):
                continue
            k = int(key)
            if not 1 <= k <= len(plots) or not isinstance(plots[k - 1], dict):
                continue
            p = plots[k - 1]
            if str(p.get("type", "")).lower() not in _DASH_CONTOUR_TYPES:
                continue
            po = p.get("options")
            plots[k - 1] = dict(p, options=dict(
                po if isinstance(po, dict) else {}, contour_gen=val))
            changed = True
        for key, val in (table.items() if isinstance(table, dict) else ()):
            if not isinstance(key, str) or not re.fullmatch(r"[0-9]{1,4}", key):
                continue
            k = int(key)
            if not 1 <= k <= len(plots):
                continue
            p = plots[k - 1]
            if not isinstance(p, dict):
                continue
            pt = str(p.get("type", "")).lower()
            if pt == "function":
                plots[k - 1] = dict(p, points=val)
            elif pt in _DASH_FIT_POINT_TYPES:
                # A fit drawn with estopts(), predopts() or estcmd(): the
                # points go to its options, where the mapper reads them
                # (WP-31 C4, _dash_fit_points_of).
                po = p.get("options")
                plots[k - 1] = dict(p, options=dict(
                    po if isinstance(po, dict) else {}, points=val))
            else:
                continue
            changed = True
        if changed:
            graphs[gi] = dict(g, plots=plots)
    out["graphs"] = graphs
    return out


# The smallest bar width dash will pass to Bokeh.  Bokeh raises
# "Distances must be positive!" on anything at or below zero, and that
# exception is not confined to the bar -- it loses the whole dashboard.
# The longest function() expression the points-free fallback will parse
# (_stata_fn_parse).  A spec Stata wrote carries the layer's points and is
# never parsed; a spec written by hand with a longer expression draws the
# layer empty with a note.
_MAX_EXPR_CHARS = 5000

# The deepest nesting of parentheses (and calls) _stata_fn_parse takes:
# twoway draws 40 nested parentheses and refuses 50 (measured, WP-29
# section 04 E3), and the parser recurses only there, so the stack it can
# use is bounded whatever the expression.
_FN_EXPR_MAX_NEST = 40

_IF_EXPR_ALLOWED_NODES: "frozenset[type]" = frozenset({
    _ast.Expression,
    # Boolean combinators (and/or)
    _ast.BoolOp, _ast.And, _ast.Or,
    # Binary operators — pandas uses & / | / ~ as logical connectives
    # inside query strings; they parse as BinOp(BitAnd/BitOr) in Python AST.
    _ast.BinOp, _ast.BitAnd, _ast.BitOr,
    # Comparison
    _ast.Compare,
    _ast.Eq, _ast.NotEq,
    _ast.Lt, _ast.LtE, _ast.Gt, _ast.GtE,
    _ast.In, _ast.NotIn,
    # Unary (logical not and bitwise invert for ~ operator)
    _ast.UnaryOp, _ast.Not, _ast.Invert, _ast.USub,
    # Literals
    _ast.Constant,
    # Column name references (bare identifiers like `foreign`)
    _ast.Name,
    # Tuple/List used in `col in (1, 2, 3)` tests
    _ast.Tuple, _ast.List,
    # Load context (reading a value)
    _ast.Load,
})

# Safe bare Name values that are not column names
_IF_EXPR_SAFE_NAMES: "frozenset[str]" = frozenset(
    {"True", "False", "None", "nan", "NaN", "inf"}
)


def _mask_string_literals(expr: str) -> "tuple[str, list[tuple]]":
    """Replace every string literal with a placeholder the rewrites ignore.

    Returns ``(masked, literals)``.  The placeholder is ``\x01<i>\x01``:
    it carries no operator, no comma and no identifier, so none of the
    qualifier rewrites can match inside it, and ``inlist(x, <ph>, <ph>)``
    still splits on its commas exactly as before.  Each literal is
    ``(value, text)``: the string it stands for, and the text it was
    written as.

    The literals are read by STATA's rules, because the qualifier is
    Stata's: a plain literal in double quotes, or a compound one opened by
    a backtick and a double quote and closed by a double quote and an
    apostrophe, which nests; and neither has an escape character.  This
    read them by Python's -- a backslash escaped the next character and a
    compound quote was not a quote -- and put each one back as Python
    source, so (measured 24sep2026, both modes) ``make == "C:\\"`` was an
    unterminated Python string and the compound ``x"y`` ended at its inner
    quote, each drawing every row with a "filter skipped" warning, while
    ``make == "n\\n"`` and ``make == "a\\u0022b"`` were read as a newline
    and a quote and silently drew the rows of other makes.  A literal in
    single quotes is not Stata's, but a spec written by hand may carry
    one; it is read by the same rule, to the next apostrophe.

    An unterminated literal is masked to the end of the string, and its
    value is None: it goes back exactly as written, so it cannot parse and
    the qualifier is refused, as Stata refuses it.  Leaving it unmasked
    would mean the one case where the user most likely mistyped is also
    the one case the rewrites are free to alter; completing it would turn
    a qualifier Stata rejects into one that filters.
    """
    out: "list[str]" = []
    lits: "list[tuple]" = []
    n = len(expr)
    i = 0
    while i < n:
        ch = expr[i]
        if expr.startswith('`"', i):            # compound: nests
            depth, j = 1, i + 2
            while j < n and depth:
                if expr.startswith('`"', j):
                    depth, j = depth + 1, j + 2
                elif expr.startswith('"\'', j):
                    depth, j = depth - 1, j + 2
                else:
                    j += 1
            out.append(f"{_LITERAL_MARK}{len(lits)}{_LITERAL_MARK}")
            if depth:                           # unterminated
                lits.append((None, expr[i:]))
                break
            lits.append((expr[i + 2:j - 2], expr[i:j]))
            i = j
            continue
        if ch in ('"', "'"):
            j = expr.find(ch, i + 1)
            out.append(f"{_LITERAL_MARK}{len(lits)}{_LITERAL_MARK}")
            if j < 0:                           # unterminated
                lits.append((None, expr[i:]))
                break
            lits.append((expr[i + 1:j], expr[i:j + 1]))
            i = j + 1
            continue
        out.append(ch)
        i += 1
    return "".join(out), lits


def _stata_if_to_pandas(expr: str) -> str:
    """Rewrite Stata's qualifier idioms into plain comparison expressions.

    Only for a HAND-WRITTEN spec that carries a qualifier as text in
    ``if_expr`` and names no qualifier column.  A spec dash.ado writes never
    reaches this function: dash.ado evaluates every qualifier in Stata and
    ships the answer as a ``__dashq<k>`` column the spec names in
    ``qual_col``, with ``if_expr`` and ``in_expr`` empty
    (``_dash_take_qual_columns``, ``_dash_qualified_frame``).  This
    translation is not Stata's in every case -- a missing value in a
    comparison, subscripts, functions, dates (BUGS.md) -- and is kept only
    for the specs the Python tests and hand-written callers build.

    ``if !missing(rep78)``, ``if inlist(rep78,1,2)`` and ``if rep78 < .`` are
    the three most common qualifier forms in real Stata code, and all three
    failed validation, warned, and rendered the graph UNFILTERED.

    This is a TRANSLATION performed BEFORE validation, not a loosening of the
    whitelist.  Every rewrite produces only comparisons and boolean
    combinators -- the node types the validator already permits -- so the
    validator is unchanged and still sees the whole expression.  A hostile
    argument inside one of these functions does not survive: it either
    produces a Call node, which the whitelist rejects, or malformed output,
    which fails to parse.  Covered by the adversarial tests in
    test/test_axis_options.py.

    Quoted string literals are masked out before any rewrite and restored
    afterwards, each as a Python literal of the value Stata reads -- see
    :func:`_mask_string_literals` -- so a literal is data and not syntax.
    Without that,

        if make == "Wow!"

    became ``make == "Wow~"``, matched no rows and drew an empty graph
    without a word -- the rewritten expression is still valid, so nothing
    reported that the qualifier had been altered.  Masking rather than
    splitting, because ``inlist(make, "AMC", "BMW")`` is a legitimate
    qualifier whose arguments ARE literals: the rewrites must still see the
    call, just not the contents of its strings.

    Args:
        expr: A Stata if-qualifier expression.

    Returns:
        An equivalent expression in pandas-query syntax.
    """
    if not expr:
        return expr
    out, _literals = _mask_string_literals(str(expr))

    # A blank inside a two-character operator: Stata reads `x ! = 1',
    # `x ~ = 1', `m < = 20' and `m > = 20' as !=, ~=, <= and >= (52, 52,
    # 38 and 39 of auto's cars, measured 24sep2026 with the console
    # binary), where Python refuses them and the qualifier was skipped.
    # `x ! == 1' stays as written: Stata refuses it, r(198), and so does
    # the parser.  First, so that the idioms below see `x <= .'.
    out = re.sub(r"([!~<>])[ \t]+=(?!=)", r"\1=", out)

    # inlist(x, a, b, ...) -> ((x == a) | (x == b) | ...)
    def _inlist(m):
        parts = [p.strip() for p in m.group(1).split(",")]
        if len(parts) < 2 or not parts[0]:
            return m.group(0)
        var, vals = parts[0], [p for p in parts[1:] if p]
        if not vals:
            return m.group(0)
        return "(" + " | ".join(f"({var} == {v})" for v in vals) + ")"

    out = re.sub(r"\binlist\s*\(([^()]*)\)", _inlist, out)

    # inrange(x, a, b) -> ((x >= a) & (x <= b)).  A missing bound is no
    # bound, by Stata's own rules: inrange(x, ., b) is x <= b, inrange(x,
    # a, .) is x >= a, and inrange(x, ., .) is every non-missing x.  A
    # missing x is never in range, which a comparison with NaN already
    # says.  The bound used to be written through as `x >= .', which the
    # missing idioms below read as "x is missing", so inrange(x, ., 3)
    # selected no row at all where Stata selects x <= 3 (measured,
    # StataNow 19.5, 24sep2026; test_function_audit.py).
    def _inrange(m):
        parts = [p.strip() for p in m.group(1).split(",")]
        if len(parts) != 3 or not all(parts):
            return m.group(0)
        v, lo, hi = parts
        conds = [f"({v} {op} {b})" for op, b in ((">=", lo), ("<=", hi))
                 if not re.fullmatch(r"\.[a-z]?", b)]
        if not conds:
            return f"({v} == {v})"
        return "(" + " & ".join(conds) + ")"

    out = re.sub(r"\binrange\s*\(([^()]*)\)", _inrange, out)

    # missing(x) -> (x != x).  NaN is the only value not equal to itself.
    out = re.sub(r"\bmissing\s*\(([^()]*)\)",
                 lambda m: f"({m.group(1).strip()} != {m.group(1).strip()})",
                 out)

    # Stata's missing idioms against the sort-last dot.  A name is matched
    # from its first character only, (?<!\w): without that anchor each
    # pattern restarted at every character of a long name and gave the
    # rest back one character at a time -- quadratic, 3.2 s for a name of
    # 8,000 characters and hours for one of a million (measured 24sep2026,
    # test_qualifier_logic.py) -- and it rewrote the tail of a name: for a
    # variable named e-acute x, `x < .' became e-acute `(x == x)', a call.
    # A name is Stata's: a letter or underscore, Unicode included, then
    # letters, digits and underscores.
    _nm = r"(?<!\w)([^\W\d]\w*)"
    out = re.sub(_nm + r"\s*<\s*\.(?!\d)", r"(\1 == \1)", out)
    out = re.sub(_nm + r"\s*<=\s*\.(?!\d)", r"(\1 == \1)", out)
    out = re.sub(_nm + r"\s*!=\s*\.(?!\d)", r"(\1 == \1)", out)
    out = re.sub(_nm + r"\s*~=\s*\.(?!\d)", r"(\1 == \1)", out)
    out = re.sub(_nm + r"\s*==\s*\.(?!\d)", r"(\1 != \1)", out)
    out = re.sub(_nm + r"\s*>=\s*\.(?!\d)", r"(\1 != \1)", out)
    out = re.sub(_nm + r"\s*>\s*\.(?!\d)", r"(\1 != \1)", out)

    # Stata's ~= is !=, and its ! and ~ are a logical not, which
    # _stata_logic_to_pandas reads with the rest of the logic.
    out = out.replace("~=", "!=")
    out = _stata_logic_to_pandas(out)
    return _unmask_string_literals(out, _literals)


def _stata_logic_to_pandas(expr: str) -> str:
    """Stata's logical operators, precedence and truth, as a pandas query.

    *expr* is a qualifier after :func:`_stata_if_to_pandas`' other
    rewrites: its string literals masked, its functions and missing idioms
    written as comparisons, ``~=`` written ``!=``.  Three rules of Stata's
    are made explicit here, measured 24sep2026 with the console binary on
    auto (test_qualifier_logic.py holds each case to Stata's rows):

    * A number is true when it is not zero, and a missing value is not
      zero.  ``!x`` is true exactly where x == 0 and ``if foreign`` keeps
      the foreign cars.  pandas' ``~`` cannot invert a float, so ``if
      !foreign`` was skipped and drew 74 cars where Stata draws 52; a
      bare ``foreign`` was handed to ``DataFrame.query``, which indexed the
      frame BY ITS VALUES and drew observation 1 fifty-two times and
      observation 2 twenty-two times, without a word; ``foreign & rep78 ==
      3`` was skipped.  A number wherever a true/false value belongs --
      under ``!``, beside ``&`` or ``|``, or as the whole qualifier -- is
      written ``(x != 0)``: NaN != 0 is true, as Stata's missing is.
    * ``!`` binds tighter than anything, so ``!foreign == 1`` is
      ``(!foreign) == 1``; a sign right after it (``!-x``, ``~+x``) is
      Stata's r(198), "invalid syntax", and stays a ``!``, which no parser
      accepts, so the qualifier is refused aloud.
    * The relational operators are not one level, as Python's are, and
      they do not chain: from tightest to loosest they are ``!=``, ``>``,
      ``<``, ``<=``, ``>=``, ``==``, then ``&``, then ``|``, each left to
      right -- ``10 < mpg < 20`` is ``(10 < mpg) < 20``, true for every car,
      where Python chains it to ``10 < mpg and mpg < 20``.  Every
      comparison and every group of ``&`` or ``|`` is written inside its
      own parentheses, so pandas -- which reads ``&`` and ``|`` as ``and``
      and ``or`` -- sees Stata's grouping.

    The input is read by Stata's grammar for what the whitelist can pass:
    names, numbers, masked literals, parentheses, ``! ~ - +``, the six
    comparisons, ``&`` and ``|``.  Anything else -- a function call, an
    attribute, a subscript, a Python keyword, arithmetic, a character the
    grammar has not got -- is not Stata's qualifier as the renderer can
    evaluate it, and the text comes back as before, its nots spelled ``~``,
    for ``_validate_if_expr`` to refuse.  The output holds only the
    input's own tokens, parentheses, ``~`` and comparisons with 0, so it
    adds nothing to what the whitelist sees.  One pass over the tokens, no
    recursion; a tree deeper than ``_IF_EXPR_MAX_DEPTH`` -- the
    whitelist's own bound -- comes back behind a ``!`` so that it cannot
    parse, where a flat chain of comparisons, which Python reads as one
    node, would otherwise pass the bound.  Redundant parentheses are not
    part of the tree, so ``((((!g))))`` costs nothing.

    Args:
        expr: The masked, rewritten qualifier.

    Returns:
        The pandas query, or *expr* with its nots spelled ``~`` when it is
        not the grammar above.
    """
    import keyword as _keyword
    fallback = re.sub(r"!(?!=)", "~", expr)
    # Tokens.  A literal is its \x01<i>\x01 placeholder by now; a number is
    # written in ASCII digits, as Stata writes one.  No two quantifiers of
    # the number pattern can take the same digit, so a long run of digits
    # that fails it is given back once, not once per digit.
    token = re.compile(
        r"(?P<ws>[ \t]+)"
        r"|(?P<lit>\x01[0-9]+\x01)"
        r"|(?P<num>(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?"
        r"(?![\w.]))"
        r"|(?P<name>[^\W\d]\w*)"
        r"|(?P<op>==|!=|<=|>=|[<>&|!~()+\-])")
    toks = []
    i, n = 0, len(expr)
    while i < n:
        m = token.match(expr, i)
        if m is None:
            return fallback
        i = m.end()
        if m.lastgroup == "ws":
            continue
        if m.lastgroup == "name" and _keyword.iskeyword(m.group()):
            return fallback
        toks.append((m.lastgroup, m.group()))
    # Stata's precedence for the binary operators, loosest first.
    prec = {"|": 1, "&": 2, "==": 3, ">=": 4, "<=": 5, "<": 6, ">": 7,
            "!=": 8}
    # One shunting-yard pass.  A node is [kind, text, left, right]; its
    # children are created before it, so nodes are in post-order.
    nodes, depth = [], []
    out, ops = [], []
    expect_operand = True
    last = ""
    for pos in range(len(toks) + 1):
        kind, text = toks[pos] if pos < len(toks) else ("op", "")
        if expect_operand and pos < len(toks):
            if kind in ("name", "num", "lit"):
                nodes.append(["atom", text, -1, -1])
                depth.append(1)
                out.append(len(nodes) - 1)
                expect_operand = False
            elif text in ("!", "~"):
                ops.append(("u", "!"))
            elif text in ("-", "+"):
                if last in ("!", "~"):
                    # !-x: Stata's r(198).  Spelt !, nothing parses it.
                    return re.sub(r"~", "!", expr)
                ops.append(("u", text))
            elif text == "(":
                ops.append(("(", ""))
            else:
                return fallback
            last = text
            continue
        if pos < len(toks) and (kind != "op" or text in ("!", "~", "(",
                                                          "-", "+")):
            # Two operands in a row, a call, a postfix !, arithmetic.
            return fallback
        if expect_operand:
            return fallback                  # the text ends on an operator
        closing = text in (")", "")
        while ops and ops[-1][0] != "(":
            top = ops[-1]
            if not closing and top[0] == "b" and prec[top[1]] < prec[text]:
                break
            ops.pop()
            if top[0] == "u":
                a, b = out.pop(), -1
                d = depth[a] + 1
            else:
                if len(out) < 2:
                    return fallback
                b, a = out.pop(), out.pop()
                d = max(depth[a], depth[b]) + 1
            if d > _IF_EXPR_MAX_DEPTH:
                return "!" + fallback
            nodes.append([top[0], top[1], a, b])
            depth.append(d)
            out.append(len(nodes) - 1)
        if text == ")":
            if not ops:
                return fallback
            ops.pop()
        elif text == "":
            if ops or len(out) != 1:
                return fallback
        else:
            ops.append(("b", text))
            expect_operand = True
        last = text
    # Which nodes are true/false values already, children first.
    is_bool = []
    for kind, text, a, b in nodes:
        is_bool.append(kind == "b" or (kind == "u" and (
            text == "!" or (text == "+" and is_bool[a]))))
    # The query, written once from the root down with an explicit stack,
    # so its cost is the length of what it writes: "truth" asks for a
    # true/false value, "code" for the node as it is, "text" is written.
    # A chain of one of & or | is written flat, as it was typed: nesting
    # it would add a level of parentheses per term, and Python refuses
    # more than 200.
    pieces = []
    tasks = [("truth", out[0])]
    while tasks:
        what, k = tasks.pop()
        if what == "text":
            pieces.append(k)
            continue
        kind, text, a, b = nodes[k]
        if what == "truth" and not is_bool[k]:
            tasks += [("text", " != 0)"), ("code", k), ("text", "(")]
        elif kind == "atom":
            pieces.append(text)
        elif kind == "u":
            tasks += [("truth" if text == "!" else "code", a),
                      ("text", "~" if text == "!" else text)]
        elif text in ("&", "|"):
            terms = [b]
            while nodes[a][0] == "b" and nodes[a][1] == text:
                terms.append(nodes[a][3])
                a = nodes[a][2]
            terms.append(a)
            seq = [("text", ")")]
            for j, t in enumerate(terms):
                seq.append(("truth", t))
                seq.append(("text", " " + text + " " if j < len(terms) - 1
                            else "("))
            tasks += seq
        else:
            tasks += [("text", ")"), ("code", b), ("text", " " + text + " "),
                      ("code", a), ("text", "(")]
    return "".join(pieces)


#: The deepest ``if`` expression tree the whitelist passes on to pandas.
#: pandas' evaluator recurses once or twice per level and raised
#: RecursionError at about 490 levels (measured 23sep2026); Stata's own
#: ``inlist()`` takes at most 255 values, which become a chain about that
#: deep, so 300 admits every qualifier Stata can write.
_IF_EXPR_MAX_DEPTH = 300


def _validate_if_expr(expr: str, columns: "Iterable[str]") -> bool:  # noqa: F821  # a string annotation; the name is never evaluated (S60 baseline)
    """Return True only if *expr* is a safe comparison/boolean expression.

    Accepts only column references, numeric/string literals, comparison
    operators (==, !=, <, <=, >, >=, in, not in) and boolean combinators
    (& | ~ not and or).  All other Python constructs — function calls,
    attribute access, subscripts, lambdas, comprehensions, and ``@``
    variable references — are rejected.

    This is the first gate applied before ``df.query()`` to prevent code
    execution via the ``engine="python"`` evaluator.  It guards the
    translation path of a hand-written spec alone; a spec dash.ado writes
    selects its rows with a qualifier column and never reaches it (see
    ``_stata_if_to_pandas``).

    Args:
        expr:    The if_expr string from the graph specification.
        columns: Iterable of column names present in the DataFrame.

    Returns:
        True if the expression is safe to pass to ``df.query()``;
        False if any unsafe construct is detected.
    """
    # Hard-reject @ before parsing — catches @-variable references that
    # allow access to local Python objects via pandas query engine.
    if "@" in expr:
        return False
    # A pathological expression is refused here rather than raised out of
    # here: `!' repeated 600 times, or 50,000 `~', made the parser or pandas'
    # evaluator raise RecursionError or MemoryError, which nothing caught --
    # r(7102) and a traceback in both modes (measured 23sep2026, WP-20).
    try:
        tree = _ast.parse(expr, mode="eval")
    except (SyntaxError, RecursionError, MemoryError, ValueError):
        return False
    col_set = frozenset(str(c) for c in columns)
    stack = [(tree, 0)]
    while stack:
        node, depth = stack.pop()
        if depth > _IF_EXPR_MAX_DEPTH:
            return False
        if type(node) not in _IF_EXPR_ALLOWED_NODES:
            return False
        if isinstance(node, _ast.Name):
            if node.id not in col_set and node.id not in _IF_EXPR_SAFE_NAMES:
                return False
        stack.extend((child, depth + 1)
                     for child in _ast.iter_child_nodes(node))
    return True


#: WP-34 DG-3: numlist's relative tolerance, 100 DBL_EPSILON (measured
#: 20oct2026 and 24oct2026, test/fixtures/numlist_truth.json).
_DASH_NUMLIST_TOL = 100.0 * 2.220446049250313e-16


def _dash_numlist_value(v):
    """The double Stata's numlist writes for *v* (WP-34 DG-3): the value
    as %15.0g text, read back (measured, numlist_truth.json): the fixed
    form for a decimal exponent e of -5 to 13, with 13 decimals when
    e < 0 and 12 - e (none past 12) otherwise; else the exponent form,
    8 mantissa decimals, 7 when |e| >= 100.  A value that is no finite
    number is returned as it is; -0 is 0."""
    try:
        v = float(v)
    except (TypeError, ValueError, OverflowError):
        return v
    if not math.isfinite(v):
        return v
    if v == 0.0:
        return 0.0
    e = int(("%.16e" % abs(v)).split("e")[1])
    if -5 <= e <= 13:
        d = 13 if e < 0 else max(0, 12 - e)
        return float("%.*f" % (d, v)) or 0.0
    return float(("%.8e" if abs(e) < 100 else "%.7e") % v)


def _dash_numlist_step(start, step, k):
    """``start + k*step`` as numlist makes it (WP-34 DG-3): 0 when its
    magnitude is below ``_DASH_NUMLIST_TOL * |start|`` (measured:
    -1(.250000000000002)1 writes 0), then :func:`_dash_numlist_value`."""
    v = start + step * k
    if abs(v) < _DASH_NUMLIST_TOL * abs(start):
        v = 0.0
    return _dash_numlist_value(v)


def _dash_expand_numlist(tokens, limit=None):
    """Expand one run of bare axis-label tokens by Stata's numlist forms
    ([U] 11.1.8; TR-14.1, WP-28 S14): a plain number; ``a/b`` (step +-1
    toward b, inclusive); ``a(b)c``/``a[b]c`` (from a by b while <= c for
    b > 0, >= c for b < 0, ``a + i*b`` never accumulated, inclusive within
    100 DBL_EPSILON of the count, as numlist counts); ``x y to z``/``x y:z``
    (also ``x y : z`` and ``y:z`` split from one token): step = y - x from
    the two values immediately before the word.  Each value is the double
    Stata's numlist makes (:func:`_dash_numlist_step`,
    :func:`_dash_numlist_value`; WP-34 DG-3), so a rule crossing zero
    makes exactly 0.

    Every count is found before any value of that span is made, and the
    whole run stops with *too_many* set the moment the running total
    would pass *limit* -- so ``0(0.000001)1000000`` costs one arithmetic
    check, never ten billion floats.  A zero step, a non-finite endpoint,
    a ``to``/``:`` with fewer than two values before it, or any other
    token goes to *bad*.

    Args:
        tokens: The run's bare token texts, in order (no blanks or commas
            inside any one of them: :func:`_dash_axis_tokens` already cut
            those).
        limit: The most ticks the whole run may produce; defaults to
            :data:`_MAX_AXIS_TICKS`.

    Returns:
        ``(values, too_many, bad)``: *values* a flat list of floats (not
        deduplicated or sorted), *bad* the tokens this run could not read.
        When *too_many* is true, *values* is empty: the caller keeps the
        axis's default ticks.
    """
    if limit is None:
        limit = _MAX_AXIS_TICKS
    # "2000 (500) 4000": blanks around the step (measured 25sep2026, probe
    # a1_spaces_incr: twoway draws it as 2000(500)4000) -- rejoin the
    # three tokens the blank-splitting tokenizer made.
    tokens = list(tokens)
    _j = 1
    while _j < len(tokens) - 1:
        _t = tokens[_j]
        if (len(_t) >= 3 and _t[0] in "([" and _t[-1] in ")]"
                and _t[0] + _t[-1] in ("()", "[]")):
            tokens[_j - 1:_j + 2] = [tokens[_j - 1] + _t + tokens[_j + 1]]
        else:
            _j += 1
    values = []
    bad = []
    too_many = False
    i, n = 0, len(tokens)

    def _reserve(count):
        nonlocal too_many
        if too_many or count < 0 or not math.isfinite(count):
            return False
        if len(values) + count > limit:
            too_many = True
            return False
        return True

    while i < n and not too_many:
        tok = tokens[i]
        if tok in ("to", ":"):
            if i + 1 >= n or len(values) < 2:
                bad.append(tok)
                i += 1
                continue
            try:
                z = float(tokens[i + 1])
            except (TypeError, ValueError):
                bad.append(tok)
                i += 1
                continue
            if not math.isfinite(z):
                bad.append(tok)
                i += 1
                continue
            y = values.pop()
            x = values.pop()
            step = y - x
            if step == 0 or not math.isfinite(step):
                values.extend([x, y])
                bad.append(tok)
                i += 2
                continue
            span = (z - y) / step * (1.0 + _DASH_NUMLIST_TOL)
            if not math.isfinite(span):
                values.extend([x, y])
                bad.append(tok)
                i += 2
                continue
            n_steps = max(0, int(math.floor(span)))
            if not _reserve(n_steps):
                values.extend([x, y])
                i += 2
                continue
            values.append(_dash_numlist_value(x))
            values.append(_dash_numlist_value(y))
            values.extend(_dash_numlist_step(y, step, k)
                          for k in range(1, n_steps + 1))
            i += 2
            continue
        m = _DASH_AXIS_INCR_RE.match(tok)
        if m:
            try:
                a, b, c = (float(m.group(1)), float(m.group(2)),
                           float(m.group(3)))
            except ValueError:
                bad.append(tok)
                i += 1
                continue
            if b == 0 or not all(math.isfinite(v) for v in (a, b, c)):
                bad.append(tok)
                i += 1
                continue
            span = (c - a) / b * (1.0 + _DASH_NUMLIST_TOL)
            if not math.isfinite(span):
                bad.append(tok)
                i += 1
                continue
            n_steps = max(0, int(math.floor(span)))
            if not _reserve(n_steps + 1):
                i += 1
                continue
            values.extend(_dash_numlist_step(a, b, k)
                          for k in range(n_steps + 1))
            i += 1
            continue
        m = _DASH_AXIS_SLASH_RE.match(tok)
        if m:
            try:
                a, b = float(m.group(1)), float(m.group(2))
            except ValueError:
                bad.append(tok)
                i += 1
                continue
            if not (math.isfinite(a) and math.isfinite(b)):
                bad.append(tok)
                i += 1
                continue
            step = 1.0 if b >= a else -1.0
            n_steps = int(math.floor(abs(b - a) + 1e-9))
            if not _reserve(n_steps + 1):
                i += 1
                continue
            values.extend(_dash_numlist_step(a, step, k)
                          for k in range(n_steps + 1))
            i += 1
            continue
        m = _DASH_AXIS_COLON_RE.match(tok)
        if m and values:
            x = values[-1]
            y, z = float(m.group(1)), float(m.group(2))
            step = y - x
            if step == 0 or not math.isfinite(step):
                bad.append(tok)
                i += 1
                continue
            span = (z - y) / step * (1.0 + _DASH_NUMLIST_TOL)
            if not math.isfinite(span):
                bad.append(tok)
                i += 1
                continue
            n_steps = max(0, int(math.floor(span)))
            if not _reserve(n_steps + 1):
                i += 1
                continue
            values.extend(_dash_numlist_step(y, step, k)
                          for k in range(n_steps + 1))
            i += 1
            continue
        try:
            v = float(tok)
        except (TypeError, ValueError):
            bad.append(tok)
            i += 1
            continue
        if not math.isfinite(v):
            bad.append(tok)
            i += 1
            continue
        if not _reserve(1):
            i += 1
            continue
        values.append(_dash_numlist_value(v))
        i += 1

    if too_many:
        return [], True, bad
    return values, False, bad

#: WP-47 basic:PT-4: the body of the ``CustomJSExpr`` that draws one edge of
#: a bar's, histogram bin's or rbar's outline where twoway's alignment puts
#: it (``_dash_stroke_outlines``).  ``this`` is the fill renderer's source;
#: ``sp`` maps each spec name (x, width, top, bottom, y, height, left,
#: right) to ``[field, value]`` and ``tf`` to the spec's transform (a date
#: transform ``_dash_layer_in_axis_units`` gave the fill) or null; ``kind``
#: is the fill's glyph (vbar, hbar, quad, rect); ``wscr``/``hscr`` say a
#: width or height is in screen px.  Each edge pair is mapped to screen px
#: through its axis's range and scale (linear, or log: ``xlog``/``ylog``),
#: each edge moved ``g`` px away from the other (``g`` negative under
#: inside, so the outline moves in; crossing edges are kept, as twoway
#: draws them, stroke_align_truth.json A24) and mapped back; ``which`` is
#: returned.  A value that is not finite, or not positive on a log axis,
#: or a frame not laid out yet, keeps its edge.
_DASH_STROKE_EXPR_JS = r"""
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
const col = (nm) => {
  const s = sp[nm] || ["", NaN], t = tf[nm] || null;
  let a;
  if (s[0]) {
    const c = src.data[s[0]];
    a = c ? Array.from(c, (v) => (v === null || v === undefined) ? NaN : Number(v))
          : new Array(n).fill(NaN);
    if (t != null && t.v_compute) a = Array.from(t.v_compute(a), Number);
  } else {
    a = new Array(n).fill(s[1] === null || s[1] === undefined ? NaN : Number(s[1]));
  }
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
    ok: ok, inc: b > a,
    fwd: (v) => !Number.isFinite(v) || (lg && !(v > 0)) ? NaN
      : lg ? (Math.log(v) - la) * S / (lb - la) : (v - a) * S / (b - a),
    inv: (s) => lg ? Math.exp(la + s * (lb - la) / S) : a + s * (b - a) / S,
  };
};
const isx = (which === "left" || which === "right");
const A = axis(isx);
let lo, hi, mid = null, half = null, scr = false;
if (isx) {
  if (kind === "vbar" || kind === "rect") { mid = col("x"); half = col("width"); scr = wscr; }
  else { lo = col("left"); hi = col("right"); }
} else {
  if (kind === "hbar" || kind === "rect") { mid = col(kind === "rect" ? "y" : "y"); half = col("height"); scr = hscr; }
  else { lo = col("bottom"); hi = col("top"); }
}
const own = (which === "left" || which === "bottom") ? 0 : 1;
const out = new Float64Array(n);
for (let i = 0; i < n; i++) {
  let e0, e1, s0, s1;
  if (mid !== null) {
    const m = mid[i], h = half[i] / 2;
    if (scr) {
      const sm = A.fwd(m);
      s0 = sm - h; s1 = sm + h;
      e0 = A.ok && Number.isFinite(s0) ? A.inv(s0) : NaN;
      e1 = A.ok && Number.isFinite(s1) ? A.inv(s1) : NaN;
    } else {
      e0 = m - h; e1 = m + h; s0 = A.fwd(e0); s1 = A.fwd(e1);
    }
  } else {
    e0 = lo[i]; e1 = hi[i]; s0 = A.fwd(e0); s1 = A.fwd(e1);
  }
  const keep = own ? e1 : e0, so = own ? s1 : s0;
  if (!A.ok || !Number.isFinite(so)) { out[i] = keep; continue; }
  let up;
  if (Number.isFinite(s0) && Number.isFinite(s1)) up = s1 >= s0 ? 1 : -1;
  else if (Number.isFinite(e0) && Number.isFinite(e1)) up = ((e1 >= e0) === A.inc) ? 1 : -1;
  else { out[i] = keep; continue; }
  out[i] = A.inv(own ? so + up * G : so - up * G);
}
return out;
"""


def _dash_function_yname(name):
    """*name* when it is a Stata name twoway keys a function by (1-32
    characters, a letter or ``_`` first, then letters, digits or ``_``),
    else ``"y"`` -- twoway__function_gen's ``confirm name`` (WP-30 P1.16)."""
    if (isinstance(name, str) and 1 <= len(name) <= 32
            and (name[0] == "_" or name[0].isalpha())
            and all(c == "_" or c.isalnum() for c in name[1:])):
        return name
    return "y"


def _dash_if_unknown_name(expr, columns):
    """The name a refused qualifier asks for that the data lack, or None.

    Only a qualifier the whitelist refuses for that reason alone: one that
    parses, holds nothing but the node types ``_validate_if_expr`` permits
    and is no deeper than its bound.  Anything else is refused for its
    syntax, and says so.  The first unknown name in the text is the one
    named, as Stata names the first (``count if nosuch == 1 & other == 1``
    is "nosuch not found", r(111)); the name is echoed into a warning, so
    one longer than Stata's 32 characters is cut.

    Args:
        expr:    The translated qualifier the whitelist refused.
        columns: The frame's column names.

    Returns:
        The unknown name as it should be shown, or None.
    """
    if "@" in expr:
        return None
    try:
        tree = _ast.parse(expr, mode="eval")
    except (SyntaxError, RecursionError, MemoryError, ValueError):
        return None
    col_set = frozenset(str(c) for c in columns)
    first = None
    stack = [(tree, 0)]
    while stack:
        node, depth = stack.pop()
        if depth > _IF_EXPR_MAX_DEPTH or \
                type(node) not in _IF_EXPR_ALLOWED_NODES:
            return None
        if isinstance(node, _ast.Name) and node.id not in col_set \
                and node.id not in _IF_EXPR_SAFE_NAMES:
            key = (node.lineno, node.col_offset)
            if first is None or key < first[0]:
                first = (key, node.id)
        stack.extend((child, depth + 1)
                     for child in _ast.iter_child_nodes(node))
    if first is None:
        return None
    name = first[1]
    return name if len(name) <= 32 else name[:32] + "..."


def _dash_if_type_problem(expr, frame):
    """Why Stata would refuse a qualifier the whitelist passed, or None.

    Stata's expressions are typed: text beside a number -- compared with
    one, under ``!`` or ``-``, beside ``&`` or ``|`` -- is r(109), "type
    mismatch" (measured 24sep2026: ``!make``, ``make & foreign``, ``-make``,
    ``make == 1`` and ``foreign == "a"`` on auto).  pandas is not: it
    compares text with a number and answers False for every row, so the
    translation of ``!make``, ``~(make != 0)``, selected nothing without a
    word.  And a minus sign before a true/false value, which Stata reads as
    -1 or 0, pandas reads as a logical not: ``-(foreign == 1)`` would draw
    the domestic cars.  The whitelist admits no arithmetic to say it with,
    so that is refused too.

    The query is read with pandas' own precedence -- ``&`` and ``|`` are its
    ``and`` and ``or``, looser than a comparison -- and each column's type
    is the frame's: text when its dtype is a string dtype, or an object
    column whose first value that is not missing is text.

    Args:
        expr:  A translated qualifier that ``_validate_if_expr`` passed.
        frame: The DataFrame it is about to select from.

    Returns:
        The reason, or None when there is none.
    """
    import io as _io
    import tokenize as _tokenize
    try:
        toks = []
        for tok in _tokenize.generate_tokens(_io.StringIO(expr).readline):
            if tok.type == _tokenize.OP and tok.string in ("&", "|"):
                toks.append((_tokenize.NAME,
                             "and" if tok.string == "&" else "or"))
            else:
                toks.append((tok.type, tok.string))
        tree = _ast.parse(_tokenize.untokenize(toks).strip(), mode="eval")
    except (SyntaxError, ValueError, RecursionError, MemoryError,
            _tokenize.TokenError):
        return None
    # Children before parents, without recursion.
    order, stack = [], [(tree.body, False)]
    while stack:
        node, done = stack.pop()
        if done:
            order.append(node)
            continue
        stack.append((node, True))
        stack.extend((child, False) for child in _ast.iter_child_nodes(node))
    kinds = {}
    for node in order:
        kind = "num"
        if isinstance(node, _ast.Name) and node.id in frame.columns:
            col = frame[node.id]
            if isinstance(col, pd.DataFrame):
                col = col.iloc[:, 0]
            dt = col.dtype
            if (pd.api.types.is_numeric_dtype(dt)
                    or pd.api.types.is_bool_dtype(dt)
                    or pd.api.types.is_datetime64_any_dtype(dt)
                    or pd.api.types.is_timedelta64_dtype(dt)):
                kind = "num"
            elif dt == object:  # noqa: E721  # exact dtype comparison as written (S60 baseline)
                kind = "num"
                for v in col:
                    if v is None or (isinstance(v, float) and v != v):
                        continue
                    kind = "str" if isinstance(v, str) else "num"
                    break
            elif pd.api.types.is_string_dtype(dt):
                kind = "str"
        elif isinstance(node, _ast.Constant):
            kind = "str" if isinstance(node.value, (str, bytes)) else "num"
        elif isinstance(node, (_ast.Compare, _ast.BoolOp, _ast.BinOp)):
            parts = ([node.left] + list(node.comparators)
                     if isinstance(node, _ast.Compare)
                     else list(node.values) if isinstance(node, _ast.BoolOp)
                     else [node.left, node.right])
            if isinstance(node, _ast.Compare):
                # A true/false value is Stata's 0 or 1, a number.
                for left, op, right in zip(parts, node.ops, parts[1:]):
                    pair = (kinds.get(id(left)), kinds.get(id(right)))
                    if (not isinstance(op, (_ast.In, _ast.NotIn))
                            and set(pair) <= {"str", "num", "bool"}
                            and (pair[0] == "str") != (pair[1] == "str")):
                        return "type mismatch"
            elif any(kinds.get(id(p)) == "str" for p in parts):
                return "type mismatch"
            kind = "bool"
        elif isinstance(node, _ast.UnaryOp):
            inner = kinds.get(id(node.operand))
            if inner == "str":
                return "type mismatch"
            if isinstance(node.op, _ast.USub) and inner == "bool":
                return "a minus sign before a true/false value is not " \
                       "supported"
            kind = ("bool" if isinstance(node.op, (_ast.Invert, _ast.Not))
                    else inner if isinstance(node.op, _ast.UAdd) else "num")
        elif isinstance(node, (_ast.Tuple, _ast.List)):
            kind = "other"
        kinds[id(node)] = kind
    return None
#: The prefix dash.ado reserves for its qualifier columns; it refuses data
#: that already hold a variable named with it (rc 110).
_DASH_QUAL_PREFIX = _DASH_RP + "q"
#: A qualifier column's whole name, as dash.ado writes it.
_DASH_QUAL_NAME_RE = re.compile(re.escape(_DASH_RP) + r"q[1-9][0-9]{0,4}\Z")
#: The prefix of the time-series columns dash.ado writes for an operated
#: plot variable (L.close): one per distinct expression, filled by Stata's
#: tsrevar at build (WP-30 P1.7, _dash_tsop_gen).
_DASH_TSOP_PREFIX = _DASH_RP + "t"
#: A time-series column's whole name, as dash.ado writes it.
_DASH_TSOP_NAME_RE = re.compile(re.escape(_DASH_RP) + r"t[1-9][0-9]{0,3}\Z")
#: An expression as dash.ado's _dash_tsop_canon admits it: operators L, F,
#: D and S, each alone or with 1 to 4 digits not led by 0, a dot, a base.
_DASH_TSOP_EXPR_RE = re.compile(
    r"(?:[LFDS][1-9][0-9]{0,3}|[LFDS])+\.(?P<base>\S{1,32})\Z")
#: The longest label a time-series column's spec entry may carry.
_DASH_TSOP_LABEL_MAX = 244


def _dash_qual_cols_named(spec):
    """Every qualifier column *spec* names, each once, in the order met.

    Read from each graph, each of its plots and each KPI -- the objects
    dash.ado writes a "qual_col" on.  A name that is not ``__dashq<k>`` is
    refused: the column is looked up in the data, and only a name dash.ado
    could have written may select rows.

    Raises:
        ValueError: A "qual_col" that is not a string, or not a name dash
            writes.
    """
    objs = []
    for g in (spec or {}).get("graphs", []) or []:
        if not isinstance(g, dict):
            continue
        objs.append(g)
        objs.extend(p for p in (g.get("plots") or []) if isinstance(p, dict))
    objs.extend(k for k in ((spec or {}).get("kpis") or [])
                if isinstance(k, dict))
    # WP-35 DT-19: the columns are <prefix>q<k> under the spec's prefix.
    _pfx = _dash_prefix_of(spec)
    _qre = _dash_col_name_re(spec, "q", 4)
    out = []
    for o in objs:
        # "qual_col_total": the column a by(, total) graph's Total panel
        # draws (_dash_total_spec), validated as "qual_col" is.
        for key in ("qual_col", "qual_col_total"):
            name = o.get(key, "")
            if name in ("", None):
                continue
            if not isinstance(name, str) or not _qre.match(name):
                raise ValueError(
                    "dash: the spec names %r as a qualifier column; dash "
                    "writes only %sq<k>." % (str(name)[:40], _pfx))
            if name not in out:
                out.append(name)
    return out


def _dash_tsop_cols_named(spec):
    """The time-series columns *spec* names: ``{name: {"expr", "label"}}``.

    dash.ado computes each operated plot variable (``L.close``) into a
    column ``__dasht<k>`` with tsrevar and writes, in
    ``build_options.ts_cols``, the expression and twoway's text for it
    ("Closing price, L", or the expression for an unlabelled base; WP-30
    P1.7).  The renderer cannot take ``L.close`` as a column (it is no Stata
    name), so it reads the column by its name and the text by this map.
    The map is user-reachable (the registry is globals), so each entry is
    validated before anything uses it: the name is one dash writes, the
    expression is canonical with a Stata-name base, the label is text of
    at most ``_DASH_TSOP_LABEL_MAX`` characters.  A weight expression's
    column ``__dashw<k>`` (WP-31 A5: ``[aw=price+1]``, made by Stata's
    generate at build) carries the expression as typed: at most 512 bytes,
    no backtick, dollar sign, double quote, semicolon, tab or line break.

    Raises:
        ValueError: An entry dash.ado would not write.
    """
    bo = (spec or {}).get("build_options") if isinstance(spec, dict) else None
    raw = bo.get("ts_cols") if isinstance(bo, dict) else None
    if raw in (None, {}):
        return {}
    bad = ValueError("dash: the spec's ts_cols entry is not one dash writes.")
    if not isinstance(raw, dict):
        raise bad
    # WP-35 DT-19: <prefix>t<k> and <prefix>w<k> under the spec's prefix.
    _tre = _dash_col_name_re(spec, "t", 3)
    _wre = _dash_col_name_re(spec, "w", 3)
    out = {}
    for name, ent in raw.items():
        # A weight expression's column __dashw<k> (WP-31 A5,
        # _dash_wexp_gen): Stata's generate evaluated the expression, which
        # is text of at most 512 bytes holding none of the characters
        # _dash_wexp_ok refuses.
        wcol = isinstance(name, str) and _wre.match(name) is not None
        if not wcol and (not isinstance(name, str)
                         or not _tre.match(name)):
            raise bad
        if not isinstance(ent, dict):
            raise bad
        expr, label = ent.get("expr"), ent.get("label")
        if not isinstance(expr, str) or not isinstance(label, str):
            raise bad
        if wcol:
            if (not expr or len(expr.encode("utf-8")) > 512
                    or any(c in expr for c in "`$\";\t\n\r")):
                raise bad
        else:
            m = _DASH_TSOP_EXPR_RE.match(expr)
            if m is None or not _dash_is_stata_name(m.group("base")):
                raise bad
        if len(label) > _DASH_TSOP_LABEL_MAX:
            raise bad
        out[name] = {"expr": expr, "label": label}
    return out


def _dash_take_tsop_columns(df, spec):
    """The time-series columns *spec* names, checked against *df*.

    Returns ``(df, map)``: *df* unchanged -- each column is data, drawn,
    filtered and downloaded like a variable -- and the validated map of
    ``_dash_tsop_cols_named``.  Each named column must be in *df* and
    numeric (or dates, for a base with a date format).

    Raises:
        ValueError: A map entry dash.ado would not write, or a column that
            is missing or not numeric.
    """
    tsmap = _dash_tsop_cols_named(spec)
    for name in tsmap:
        if name not in df.columns:
            raise ValueError(
                "dash: the spec names the time-series column %s, which is "
                "not in the data." % name)
        # A date-formatted base (D.date, %td) has been read as dates by
        # _dash_load_columns, as twoway draws it.
        if not (pd.api.types.is_numeric_dtype(df[name])
                or pd.api.types.is_datetime64_any_dtype(df[name])):
            raise ValueError(
                "dash: the time-series column %s is not numeric." % name)
    return df, tsmap

def _dash_tsop_labels(variable_labels, tsmap):
    """A copy of *variable_labels* with each time-series column labelled by
    twoway's text from *tsmap* (``_dash_tsop_cols_named``): titles, keys
    and tooltips then read "Closing price, D" (WP-30 P1.7)."""
    out = dict(variable_labels or {})
    for name, ent in (tsmap or {}).items():
        out[name] = ent["label"]
    return out


def _dash_take_qual_columns(df, spec, keep=()):
    """Take dash.ado's qualifier columns out of *df*, as masks.

    Returns ``(frame, masks)``: *df* without any column named with the
    reserved prefix, and ``{name: boolean Series indexed like df}`` for each
    column the spec names.  Each is validated before it is used: its name
    is one dash writes, it is in the data, and every value is 0 or 1.  A
    column with the reserved prefix (G1, WP-28: every column dash makes,
    not only the qualifier columns) that the spec does not name is refused
    as well -- dash.ado refuses data that hold one -- so a user's variable
    can never be read as a qualifier, overwritten by a column dash makes
    up, nor a qualifier shown as a variable.  The join-order columns
    ``__dashs<k>`` are taken out before this runs
    (``_dash_take_sort_columns``); one the spec does not name is refused
    here like any other reserved column.  The time-series columns
    ``__dasht<k>`` the spec maps (``_dash_take_tsop_columns``) are passed
    in *keep*: they are data, neither refused nor dropped.

    Raises:
        ValueError: A name, a missing column or a value dash would not
            write; the render stops, rather than draw rows no one chose.
    """
    names = _dash_qual_cols_named(spec)
    cols = [str(c) for c in df.columns]
    # An extended missing value's code column (WP-31 G1,
    # _dash_attach_missing_codes) is data beside its variable: kept when
    # its variable is in the data and it holds only "" and a-z.
    codes = tuple(c for c in cols if c.startswith(_DASH_CODE_PREFIX)
                  and c[len(_DASH_CODE_PREFIX):] in cols
                  and df[c].map(lambda x: x == "" or x in _DASH_CODE_LETTERS)
                  .all())
    # WP-35 DT-19: the prefix is the spec's, which dash.ado chose so that
    # no variable of the data starts with it; a column named __dash... is
    # then the user's data, as twoway reads it.
    _pfx = _dash_prefix_of(spec)
    reserved = [c for c in cols if c.startswith(_pfx)
                and c not in keep and c not in codes]
    for c in reserved:
        if c not in names:
            raise ValueError(
                "dash: the data hold a column named %r; names beginning "
                "with %s are reserved for the columns dash makes." %
                (c[:40], _pfx))
    masks = {}
    for name in names:
        if name not in cols:
            raise ValueError(
                "dash: the spec names the qualifier column %s, which is not "
                "in the data." % name)
        col = pd.to_numeric(df[name], errors="coerce")
        vals = col.to_numpy(dtype=float, na_value=np.nan)
        if bool(np.isnan(vals).any()) or bool(
                ((vals != 0.0) & (vals != 1.0)).any()):
            raise ValueError(
                "dash: the qualifier column %s holds a value other than 0 "
                "and 1." % name)
        masks[name] = pd.Series(vals == 1.0, index=df.index)
    if reserved:
        df = df.drop(columns=reserved)
    return df, masks


def _dash_qual_mask(obj, masks):
    """The mask of the qualifier column *obj* names, or None for none.

    Raises:
        ValueError: *obj* names a column *masks* does not hold.
    """
    name = obj.get("qual_col", "") if isinstance(obj, dict) else ""
    if not name:
        return None
    m = (masks or {}).get(name)
    if m is None:
        raise ValueError("dash: the qualifier column %s is not in the data."
                         % str(name)[:40])
    return m


def _dash_qualified_frame(frame, if_expr, in_expr, where="", copy=True,
                          qual=None):
    """Return the rows of *frame* that an ``if``/``in`` qualifier selects.

    The one place either renderer turns a qualifier into rows.  There used
    to be five: ``_apply_graph_filter`` here, and four hand-written copies
    inside the generated server app (graph, facet, filter callback, and
    none at all for a plot or a KPI, which is how a per-plot ``if`` came to
    be discarded when served).

    *qual* is the path of every spec dash.ado writes: the mask of the
    qualifier's column, which Stata filled (``_dash_take_qual_columns``).
    The rows whose mask is true are kept, by index, and ``if_expr`` and
    ``in_expr`` are not read at all -- nothing is translated.

    Without *qual* -- a hand-written spec that carries a qualifier as text,
    which dash.ado never writes -- ``if_expr`` is translated out of Stata's
    grammar and then validated against ``_validate_if_expr``'s AST
    whitelist before it reaches ``DataFrame.query``.  An expression that
    fails the whitelist, or that ``query`` cannot run, warns and leaves the
    frame unfiltered: a qualifier that cannot be applied must never
    silently draw the wrong rows, and must never lose the layer either.
    That translation is not Stata's in every case (BUGS.md), which is why
    dash.ado no longer relies on it.

    Args:
        frame:    The DataFrame to restrict.
        if_expr:  Stata ``if`` expression, or "".
        in_expr:  Stata ``in`` range as ``"N/M"``, or "".
        where:    Short phrase naming the caller, for the warning text.
        copy:     Copy even when no qualifier applies.  The saved renderer
                  has always copied; a per-layer caller does not need to.
        qual:     The qualifier column's mask, a boolean Series indexed like
                  the dataset *frame* is a slice of; or None.

    Returns:
        A (possibly smaller) DataFrame.
    """
    if qual is not None:
        keep = qual.reindex(frame.index, fill_value=False).to_numpy(
            dtype=bool)
        out = frame[keep]
        return out.copy() if copy else out
    _if = (if_expr or "").strip()
    _in = (in_expr or "").strip()
    if not _if and not _in:
        return frame.copy() if copy else frame

    out = frame
    if _in:
        # Stata's `in N/M' is 1-based and inclusive at both ends.
        _m = re.match(r"^(\d+)/(\d+)$", _in)
        if _m:
            # A bound too long for int() (Python refuses a string of more
            # than 4,300 digits) is past any dataset's end, so it reads as
            # such rather than raising.
            def _bound(digits):
                return int(digits) if len(digits) <= 18 else 10 ** 18
            _lo = max(0, _bound(_m.group(1)) - 1)
            _hi = _bound(_m.group(2))
            out = out.iloc[_lo:_hi]

    if _if:
        # Stata's qualifier idioms -- missing(), inlist(), inrange() and the
        # "< ." missing test -- become plain comparisons BEFORE validation,
        # so the whitelist sees the whole expression.  ~= is among them, and
        # is rewritten there, outside the literals: rewriting it here first,
        # over the whole text, turned make == "a~=b" into a match for the
        # make "a!=b" (measured 24sep2026).
        pandas_expr = _stata_if_to_pandas(_if)
        _label = (" " + where) if where else ""
        # The reason a qualifier is not applied, in Stata's words where
        # Stata has them: a name the data lack is "variable X not found"
        # (it was "invalid syntax (<unknown>, line 1)", Python's words for
        # a parse error), and text where Stata wants a number is "type
        # mismatch" -- where pandas would compare the text with 0 and
        # select no row without a word (24sep2026).  The whitelist alone
        # decides; the two readers only name its reason, or find the type
        # error it does not look for.  Stata's own values -- `if _n <= 10'
        # is ten cars in Stata (measured 24sep2026) -- are not variables,
        # and are named as what they are.
        if not _validate_if_expr(pandas_expr, out.columns):
            _unknown = _dash_if_unknown_name(pandas_expr, out.columns)
            _why = ("invalid syntax (<unknown>, line 1)" if not _unknown
                    else f"{_unknown} is not supported in a qualifier"
                    if _unknown in ("_n", "_N", "_pi", "_rc", "_b", "_se",
                                    "_cons", "_coef")
                    else f"variable {_unknown} not found")
        else:
            _why = _dash_if_type_problem(pandas_expr, out)
        if _why:
            warnings.warn(
                f"dash:{_label} if_expr filter skipped -- {_why}",
                stacklevel=2,
            )
        else:
            try:
                out = out.query(pandas_expr, engine="python")
            except (ValueError, SyntaxError, KeyError, TypeError,
                    NameError, RecursionError, MemoryError) as _qexc:
                # NameError (pandas UndefinedVariableError) is raised when a
                # column the qualifier names was never serialised by Stata.
                warnings.warn(
                    f"dash:{_label} if_expr filter skipped -- {_qexc}",
                    stacklevel=2,
                )

    return out.copy() if (copy and out is frame) else out


def _dash_function_args(options):
    """``range()`` and ``n()`` for a twoway function layer.

    Stata's documented defaults: ``range(0 1)`` when ``range()`` is absent,
    and ``n(300)`` -- twoway_function.sthlp, "If range() is not specified,
    range(0 1) is assumed."  The point count is capped so ``n(1e9)`` cannot
    be used to exhaust memory.

    Returns ``((x_lo, x_hi), n_points)``.
    """
    x_lo, x_hi = 0.0, 1.0
    n_pts = 300
    if "range" in options:
        parts = str(options["range"]).split()
        if len(parts) >= 2:
            try:
                x_lo, x_hi = float(parts[0]), float(parts[1])
            except ValueError:
                pass
    if "n" in options:
        try:
            n_pts = max(2, min(int(options["n"]), 10000))
        except (ValueError, OverflowError, TypeError):
            # "n": Infinity is legal to Python's JSON reader and int(inf)
            # raises OverflowError; None raises TypeError (WP-20).
            pass
    return (x_lo, x_hi), n_pts


def _dash_function_points(points, n_cap=10000):
    """``(x, y)`` arrays of a stored function points object, or None.

    *points* is what Stata wrote for a function layer (WP-29 P0.6):
    ``{"x0": <r(min)>, "dx": <r(delta)>, "y": [<y1>, ..., <yn>]}``, each y
    a number or null (missing).  x is rebuilt as the generator built it,
    ``x0 + dx*(i-1)`` -- bit for bit twoway's (measured on ten ranges, n
    from 3 to 10000; ``np.linspace`` is not twoway's rule).

    The object is checked before anything is converted, so a spec written
    by hand cannot make this allocate or loop without bound: a dict; x0 and
    dx real numbers, not booleans; y a list of 1..*n_cap* entries (counted
    first), each None or a real number, not a boolean.  The conversion is
    guarded, and a non-finite x0, dx, x or y -- NaN, Infinity, ``1e400``,
    an integer such as ``10**400`` -- refuses the whole object: Stata never
    writes one (a missing value is null).

    Returns:
        ``(x, y)`` float arrays, y NaN where Stata had a missing value; or
        None when *points* is not such an object.
    """
    if not isinstance(points, dict):
        return None
    x0, dx, y = points.get("x0"), points.get("dx"), points.get("y")

    def _real(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool)

    if not (_real(x0) and _real(dx)):
        return None
    if not isinstance(y, list) or not 1 <= len(y) <= n_cap:
        return None
    for v in y:
        if v is not None and not _real(v):
            return None
    try:
        fx0 = float(x0)
        fdx = float(dx)
        vals = []
        for v in y:
            if v is None:
                vals.append(np.nan)
                continue
            f = float(v)
            if not math.isfinite(f):
                return None
            vals.append(f)
    except (OverflowError, TypeError, ValueError):
        return None
    if not (math.isfinite(fx0) and math.isfinite(fdx)):
        return None
    with np.errstate(all="ignore"):
        x = fx0 + fdx * np.arange(len(vals), dtype=float)
    if not np.isfinite(x).all():
        return None
    return x, np.array(vals, dtype=float)


def _dash_numlist_floats(text, cap=10000):
    """The numbers of a numlist option's text, as a sorted float list.

    *text* is what dash.ado wrote for ``droplines()`` (the expanded,
    blank-separated numlist) or a hand-written spec's value: split on
    blanks and commas, each word read with ``float()``; a word that is not
    a finite number is left out.  At most *cap* words are read.  Returns
    ``[]`` for no text or anything that is not text.  Never raises
    (WP-31 C5)."""
    if not isinstance(text, (str, int, float)) or isinstance(text, bool):
        return []
    out = []
    for word in str(text).replace(",", " ").split()[:cap]:
        try:
            v = float(word)
        except (TypeError, ValueError, OverflowError):
            continue
        if math.isfinite(v):
            out.append(v)
    return sorted(out)


def _dash_function_drops(points, n_cap=10000):
    """``(x, y)`` arrays of a stored function points object's droplines,
    or None (WP-31 C5).

    dash.ado passes ``droplines()`` to twoway__function_gen and stores its
    ``r(dropxy)`` pairs as ``points["drops"] = [[x, y], ...]``: x the drop
    as twoway holds it (a float), y the expression there, null when
    missing.  Checked before anything is converted, as
    ``_dash_function_points`` checks the curve: a list of 1..*n_cap*
    two-element lists of real numbers (y may be None), x finite.  None
    when *points* has no such member."""
    if not isinstance(points, dict):
        return None
    drops = points.get("drops")
    if not isinstance(drops, list) or not 1 <= len(drops) <= n_cap:
        return None

    def _real(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool)

    xs, ys = [], []
    for pair in drops:
        if not isinstance(pair, list) or len(pair) != 2:
            return None
        x, y = pair
        if not _real(x) or not (y is None or _real(y)):
            return None
        try:
            fx = float(x)
            fy = np.nan if y is None else float(y)
        except (OverflowError, TypeError, ValueError):
            return None
        if not math.isfinite(fx) or (y is not None and not math.isfinite(fy)):
            return None
        xs.append(fx)
        ys.append(fy)
    return np.array(xs, dtype=float), np.array(ys, dtype=float)


def _stata_fn_parse(text):
    """Parse a twoway function expression by Stata's grammar, for a spec
    without stored points (WP-29 P0.6, WP-31 F2).

    The grammar is the one measured in twoway (section 04 E1, and WP-31
    F2's ``fallback_grammar`` probes in function_expr_truth.json):

        or   := and ('|' and)*          and  := cmp ('&' cmp)*
        cmp  := sum (CMPOP sum)*        CMPOP: == != ~= > < >= <=
        sum  := diff ('+' diff)*        diff := prod ('-' prod)*
        prod := quot ('*' quot)*        quot := neg ('/' neg)*
        neg  := '-'* not                not  := ('!' | '~')* pow
        pow  := atom ('^' expo)*        expo := ('-' | '+')* ('!' | '~')* atom
        atom := NUMBER | MISSING | 'x' | '_pi' | 'c(pi)'
              | FUNC '(' or (',' or)* ')' | '(' or ')'

    so ``2^3^x`` is ``(2^3)^x``, ``2^-1^2`` is ``(2^-1)^2``, ``-x^2`` is
    ``-(x^2)``, ``0.1*3/0.3`` is ``0.1*(3/0.3)``, ``1e16+1-2`` is
    ``1e16+(1-2)``, ``2 < x < 4`` is ``(2 < x) < 4`` and ``1 | 0 & 0`` is
    ``1 | (0 & 0)``.  Measured, and not as [U] 13.2.1's table reads: ``!``
    binds looser than ``^`` (``!x^-1`` is 0 at x = 0, so it is
    ``!(x^-1)``), ``-!x`` is ``-(!x)`` and ``!-x`` is refused.  Tokens are
    ASCII only; blanks and tabs separate them.  A NUMBER is
    ``digits[.digits][e[+-]digits]``, ``.digits[...]``, ``digits.`` or
    a hexadecimal literal ``1.hhh X[+-]hhh`` (1-13 and 1-3 hex digits,
    exponent at most 3ff; +3ff is missing, below the least normal double
    0);
    MISSING is ``.`` or ``.a``-``.z``; the bare names are ``x`` and
    ``_pi``; ``c(pi)`` is ``c`` written directly before ``(``, then
    ``pi`` and ``)``, blanks allowed inside (twoway takes ``c( pi )`` and
    refuses ``c (pi)``); FUNC is a name of ``funcs`` written directly
    before its ``(``, with the number of arguments ``funcs`` gives.
    Everything else is refused, as twoway refuses ``pi``, ``e``, ``**``,
    ``%``, ``//``, ``+x``, ``x^``, ``2x``, ``sin (x)``, ``sin(x,1)``,
    ``min(x)``, ``x = 1``, ``x <> 1``, ``x && 1`` and ``!-x`` -- and as
    this fallback refuses what it does not know.

    Chains are folded in loops, into n-ary nodes, runs of ``-`` and ``!``
    are collapsed, an argument list is read in a loop, and the parser
    recurses only into a parenthesis or a call, at most
    ``_FN_EXPR_MAX_NEST`` deep, so no expression can exhaust the stack.
    Self-contained: the served app copies it verbatim.

    Returns:
        A tree of tuples: ``("c", value)`` (a number), ``("c", nan, code)``
        (a missing value, code ``"."`` or ``".a"``-``".z"``), ``("x",)``,
        ``("neg", node)``, ``("not", node)``, ``("fold", op, [nodes])``
        (op ``+ - * / & |``), ``("cmp", [ops], [nodes])`` (``~=`` read as
        ``!=``), ``("pow", base, [(odd, node), ...])`` (odd: the exponent's
        sign is minus) and ``("call", name, [nodes])``.

    Raises:
        ValueError: the text is not an expression this grammar takes.  A
            refusal at a name the fallback does not know carries it as
            ``exc.dash_refused``, ``("function" | "name", <name>)``, for
            the empty layer's note (WP-30 P1.22); a known function with
            the wrong number of arguments carries none.
    """
    # name -> (least, most) arguments; None: no most.  Measured: min() and
    # max() take two or more, cond() three or four, round() one or two,
    # normalden() one to three.  The order is the note's.
    funcs = {"sin": (1, 1), "cos": (1, 1), "tan": (1, 1), "exp": (1, 1),
             "log": (1, 1), "log10": (1, 1), "sqrt": (1, 1), "abs": (1, 1),
             "floor": (1, 1), "ceil": (1, 1), "ln": (1, 1), "int": (1, 1),
             "trunc": (1, 1), "round": (1, 2), "min": (2, None),
             "max": (2, None), "cond": (3, 4), "normal": (1, 1),
             "normalden": (1, 3), "invnormal": (1, 1)}
    if not isinstance(text, str) or not text.isascii():
        raise ValueError("function expressions are ASCII")
    toks = []
    i, n = 0, len(text)
    namech = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789"
    while i < n:
        ch = text[i]
        if ch in " \t":
            i += 1
            continue
        if ch == "1" and text[i + 1:i + 2] == ".":
            # A hexadecimal literal, measured (WP-31 F2).
            hexch = "0123456789abcdefABCDEF"
            j = i + 2
            while j < n and text[j] in hexch:
                j += 1
            if 3 <= j - i <= 15 and j < n and text[j] in "xX":
                k = j + 1
                if not (k < n and text[k] in "+-"):
                    raise ValueError("malformed number")
                e0 = k + 1
                k = e0
                while k < n and text[k] in hexch:
                    k += 1
                if not 1 <= k - e0 <= 3 or (k < n and (
                        text[k] in namech or text[k] == ".")):
                    raise ValueError("malformed number")
                ex = int(text[e0:k], 16)
                if ex > 1023:
                    raise ValueError("malformed number")
                if text[j + 1] == "-":
                    ex = -ex
                if ex == 1023:
                    toks.append(("c", float("nan"), "."))
                else:
                    mant = 1.0 + int(text[i + 2:j], 16) / 16.0 ** (j - i - 2)
                    v = math.ldexp(mant, ex)
                    toks.append(("c", 0.0 if v < 2.2250738585072014e-308
                                 else v))
                i = k
                continue
        if ch.isdigit() or (ch == "." and i + 1 < n and text[i + 1].isdigit()):
            j = i
            while j < n and text[j].isdigit():
                j += 1
            if j < n and text[j] == ".":
                j += 1
                while j < n and text[j].isdigit():
                    j += 1
            if j < n and text[j] in "eE":
                k = j + 1
                if k < n and text[k] in "+-":
                    k += 1
                if not (k < n and text[k].isdigit()):
                    raise ValueError("malformed number")
                while k < n and text[k].isdigit():
                    k += 1
                j = k
            if j < n and (text[j] in namech or text[j] == "."):
                raise ValueError("malformed number")
            toks.append(("c", float(text[i:j])))
            i = j
            continue
        if ch == ".":
            j = i + 1
            if j < n and text[j] in "abcdefghijklmnopqrstuvwxyz":
                j += 1
            if j < n and (text[j] in namech or text[j] == "."):
                raise ValueError("malformed missing value")
            toks.append(("c", float("nan"), text[i:j]))
            i = j
            continue
        if ch in namech:
            j = i
            while j < n and text[j] in namech:
                j += 1
            name = text[i:j]
            if j < n and text[j] == "(":
                if name == "c":
                    k = j + 1
                    while k < n and text[k] in " \t":
                        k += 1
                    if text[k:k + 2] == "pi":
                        k += 2
                        while k < n and text[k] in " \t":
                            k += 1
                        if k < n and text[k] == ")":
                            toks.append(("c", math.pi))
                            i = k + 1
                            continue
                if name not in funcs:
                    exc = ValueError("unknown function")
                    exc.dash_refused = ("function", name)
                    raise exc
                toks.append(("f", name))
                i = j + 1
                continue
            if name == "x":
                toks.append(("x",))
            elif name == "_pi":
                toks.append(("c", math.pi))
            else:
                exc = ValueError("unknown name")
                exc.dash_refused = ("name", name)
                raise exc
            i = j
            continue
        if text[i:i + 2] in ("==", "!=", "~=", ">=", "<="):
            toks.append(("o", text[i:i + 2]))
            i += 2
            continue
        if ch in "+-*/^()><&|,!~":
            toks.append(("o", ch))
            i += 1
            continue
        raise ValueError("character not in the grammar")

    pos = [0]
    depth = [0]
    cmpops = ("==", "!=", "~=", ">", "<", ">=", "<=")

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def is_op(t, c):
        return t is not None and t[0] == "o" and t[1] == c

    def is_not(t):
        return is_op(t, "!") or is_op(t, "~")

    def fold(op, nodes):
        return nodes[0] if len(nodes) == 1 else ("fold", op, nodes)

    def nots(count, node):
        # !!x is 1 where x is nonzero, so a run keeps one or two.
        if count == 0:
            return node
        node = ("not", node)
        return ("not", node) if count % 2 == 0 else node

    def args():
        nodes = [level_or()]
        while is_op(peek(), ","):
            pos[0] += 1
            nodes.append(level_or())
        return nodes

    def atom():
        t = peek()
        if t is None:
            raise ValueError("expression ends early")
        if t[0] in ("c", "x"):
            pos[0] += 1
            return t
        if t[0] == "f" or is_op(t, "("):
            depth[0] += 1
            if depth[0] > _FN_EXPR_MAX_NEST:
                raise ValueError("nested too deeply")
            pos[0] += 1
            if t[0] == "f":
                if is_op(peek(), ")"):
                    raise ValueError("wrong number of arguments")
                nodes = args()
                least, most = funcs[t[1]]
                if len(nodes) < least or (most is not None
                                          and len(nodes) > most):
                    raise ValueError("wrong number of arguments")
            else:
                nodes = [level_or()]
            if not is_op(peek(), ")"):
                raise ValueError("unbalanced parenthesis")
            pos[0] += 1
            depth[0] -= 1
            return ("call", t[1], nodes) if t[0] == "f" else nodes[0]
        raise ValueError("operand expected")

    def level_pow():
        base = atom()
        exps = []
        while is_op(peek(), "^"):
            pos[0] += 1
            odd = False
            while is_op(peek(), "-") or is_op(peek(), "+"):
                if is_op(peek(), "-"):
                    odd = not odd
                pos[0] += 1
            count = 0
            while is_not(peek()):
                count += 1
                pos[0] += 1
            exps.append((odd, nots(count, atom())))
        return ("pow", base, exps) if exps else base

    def level_not():
        count = 0
        while is_not(peek()):
            count += 1
            pos[0] += 1
        return nots(count, level_pow())

    def level_neg():
        odd = False
        while is_op(peek(), "-"):
            odd = not odd
            pos[0] += 1
        node = level_not()
        return ("neg", node) if odd else node

    def chain(op, lower):
        nodes = [lower()]
        while is_op(peek(), op):
            pos[0] += 1
            nodes.append(lower())
        return fold(op, nodes)

    def level_quot():
        return chain("/", level_neg)

    def level_prod():
        return chain("*", level_quot)

    def level_diff():
        return chain("-", level_prod)

    def level_sum():
        return chain("+", level_diff)

    def level_cmp():
        nodes = [level_sum()]
        ops = []
        while (peek() is not None and peek()[0] == "o"
               and peek()[1] in cmpops):
            op = peek()[1]
            pos[0] += 1
            ops.append("!=" if op == "~=" else op)
            nodes.append(level_sum())
        return ("cmp", ops, nodes) if ops else nodes[0]

    def level_and():
        return chain("&", level_cmp)

    def level_or():
        return chain("|", level_and)

    if not toks:
        raise ValueError("expression required")
    tree = level_or()
    if pos[0] != len(toks):
        raise ValueError("unexpected text after the expression")
    return tree


def _stata_fn_eval(tree, x):
    """Evaluate a ``_stata_fn_parse`` tree over the grid *x* with Stata's
    missing-value rules (WP-29 P0.6, WP-31 F2).

    Each node gives two arrays: ``v`` (float, NaN where missing) and ``m``
    (the missing code: 0 none, 1 ``.``, 2-27 ``.a``-``.z``).  Stata has no
    infinity: any arithmetic result it cannot hold is ``.``, and a missing
    operand gives ``.`` (``.a + 1`` is ``.``).  numpy heals some of them --
    ``1/inf`` is 0, ``exp(-inf)`` is 0, ``inf**0`` and ``1**nan`` are 1 --
    so every intermediate value that is not finite is made ``.``, and
    ``^`` with a missing side is ``.``: ``x^.``, ``(0^-1)^0+x``,
    ``1/(1/0)+x`` and ``exp(-exp(1000))+x`` are missing at every x, as in
    twoway (section 04 E5).  ``^`` is folded left to right, each
    exponent's sign applied to it alone.

    Measured (function_expr_truth.json ``fallback_grammar``): comparisons
    give 0 or 1, never missing, ordering on the pair (m, v), so every
    number is below ``.``, ``. < .a < ... < .z`` and ``.a == .`` is 0;
    ``!v`` is 1 only where v is 0 (a missing is nonzero); ``&``/``|``
    read a missing as true; ``cond(c, a, b[, d])`` is a where c is
    nonzero, b where c is 0 and d (else a) where c is missing, keeping
    the chosen value's code; ``min()``/``max()`` skip missing arguments
    and are ``.`` when all are; ``round(x)`` is ``floor(x + .5)``
    (``round(-2.5)`` is -2), ``round(x, u)`` is ``u * floor(x/u + .5)``,
    ``x`` when u is 0, ``.`` when u is missing; ``int()`` and ``trunc()``
    drop the fraction; ``ln()`` is ``log()``; ``normal(z)`` is
    ``erfc(-z/sqrt(2))/2``, 0 below the least normal double (normal(-38)
    is 0, normal(-37.5) 4.6e-308); ``normalden(z[, s])`` and
    ``normalden(x, m, s)`` are ``.`` when s <= 0; ``invnormal(p)`` is
    ``.`` outside (0, 1).

    Self-contained (numpy and math only): the served app copies it
    verbatim.

    Returns:
        A float array the shape of *x*, NaN where Stata has a missing value.
    """
    xs = np.asarray(x, dtype=float)
    codes = {".": 1}
    for k, ch in enumerate("abcdefghijklmnopqrstuvwxyz"):
        codes["." + ch] = k + 2
    tiny = 2.2250738585072014e-308
    erfc = np.vectorize(math.erfc, otypes=[float])
    ops = {"+": np.add, "-": np.subtract, "*": np.multiply,
           "/": np.divide}

    def miss(v, m=None):
        bad = ~np.isfinite(v)
        if m is not None:
            bad = bad | (m != 0)
        return (np.where(bad, np.nan, v),
                np.where(bad, 1, 0).astype(np.int8))

    def anym(pairs):
        bad = np.zeros(xs.shape, dtype=bool)
        for _v, m in pairs:
            bad = bad | (m != 0)
        return bad

    def true(p):
        return (p[1] != 0) | (p[0] != 0)

    def flag(b):
        return (np.where(b, 1.0, 0.0), np.zeros(xs.shape, dtype=np.int8))

    def compare(op, a, b):
        va, ma, vb, mb = a[0], a[1], b[0], b[1]
        gt = (ma > mb) | ((ma == mb) & (va > vb))
        lt = (ma < mb) | ((ma == mb) & (va < vb))
        eq = (ma == mb) & ((ma != 0) | (va == vb))
        return {"==": eq, "!=": ~eq, ">": gt, "<": lt, ">=": gt | eq,
                "<=": lt | eq}[op]

    def normal(z):
        r = 0.5 * erfc(-z / math.sqrt(2.0))
        return np.where(r < tiny, 0.0, r)

    def phi(z):
        return np.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi)

    def invnormal(p):
        # Acklam's rational approximation on the lower tail, then two
        # Halley steps on normal(); the upper half is -invnormal(1 - p),
        # exact for p >= .5.
        a = (-3.969683028665376e+01, 2.209460984245205e+02,
             -2.759285104469687e+02, 1.383577518672690e+02,
             -3.066479806614716e+01, 2.506628277459239e+00)
        b = (-5.447609879822406e+01, 1.615858368580409e+02,
             -1.556989798598866e+02, 6.680131188771972e+01,
             -1.328068155288572e+01)
        c = (-7.784894002430293e-03, -3.223964580411365e-01,
             -2.400758277161838e+00, -2.549732539343734e+00,
             4.374664141464968e+00, 2.938163982698783e+00)
        d = (7.784695709041462e-03, 3.224671290700398e-01,
             2.445134137142996e+00, 3.754408661907416e+00)
        ok = (p > 0) & (p < 1)
        pp = np.where(ok, p, 0.5)
        upper = pp > 0.5
        q = np.where(upper, 1.0 - pp, pp)
        t = np.sqrt(-2.0 * np.log(q))
        tail = ((((((c[0] * t + c[1]) * t + c[2]) * t + c[3]) * t + c[4])
                 * t + c[5]) / ((((d[0] * t + d[1]) * t + d[2]) * t + d[3])
                                * t + 1.0))
        r = q - 0.5
        s = r * r
        mid = ((((((a[0] * s + a[1]) * s + a[2]) * s + a[3]) * s + a[4])
                * s + a[5]) * r / (((((b[0] * s + b[1]) * s + b[2]) * s
                                     + b[3]) * s + b[4]) * s + 1.0))
        z = np.where(q < 0.02425, tail, mid)
        for _ in range(2):
            e = 0.5 * erfc(-z / math.sqrt(2.0)) - q
            u = e / phi(z)
            z = z - u / (1.0 + z * u / 2.0)
        return np.where(ok, np.where(upper, -z, z), np.nan)

    def f_round(pairs):
        v = pairs[0][0]
        if len(pairs) == 1:
            return miss(np.floor(v + 0.5), anym(pairs).astype(np.int8))
        u = pairs[1][0]
        safe = np.where(u == 0, 1.0, u)
        r = np.where(u == 0, v, safe * np.floor(v / safe + 0.5))
        return miss(r, anym(pairs).astype(np.int8))

    def f_extreme(pairs, pick):
        acc = np.full(xs.shape, np.nan)
        for v, m in pairs:
            use = m == 0
            acc = np.where(use & np.isnan(acc), v,
                           np.where(use, pick(acc, v), acc))
        return miss(acc)

    def f_cond(pairs):
        c, a, b = pairs[0], pairs[1], pairs[2]
        d = pairs[3] if len(pairs) == 4 else a
        isna = c[1] != 0
        yes = c[0] != 0
        v = np.where(isna, d[0], np.where(yes, a[0], b[0]))
        m = np.where(isna, d[1], np.where(yes, a[1], b[1])).astype(np.int8)
        return v, m

    def f_normalden(pairs):
        z = pairs[0][0]
        sd = pairs[-1][0] if len(pairs) > 1 else np.ones(xs.shape)
        mean = pairs[1][0] if len(pairs) == 3 else np.zeros(xs.shape)
        good = sd > 0
        s = np.where(good, sd, 1.0)
        r = np.where(good, phi((z - mean) / s) / s, np.nan)
        return miss(r, anym(pairs).astype(np.int8))

    def unary(f):
        return lambda pairs: miss(f(pairs[0][0]), pairs[0][1])

    table = {"sin": unary(np.sin), "cos": unary(np.cos),
             "tan": unary(np.tan), "exp": unary(np.exp),
             "log": unary(np.log), "log10": unary(np.log10),
             "sqrt": unary(np.sqrt), "abs": unary(np.abs),
             "floor": unary(np.floor), "ceil": unary(np.ceil),
             "ln": unary(np.log), "int": unary(np.trunc),
             "trunc": unary(np.trunc), "round": f_round,
             "min": lambda pairs: f_extreme(pairs, np.minimum),
             "max": lambda pairs: f_extreme(pairs, np.maximum),
             "cond": f_cond, "normal": unary(normal),
             "normalden": f_normalden, "invnormal": unary(invnormal)}

    def ev(node):
        kind = node[0]
        if kind == "c":
            if len(node) == 3:
                return (np.full(xs.shape, np.nan),
                        np.full(xs.shape, codes[node[2]], dtype=np.int8))
            return miss(np.full(xs.shape, node[1], dtype=float))
        if kind == "x":
            return miss(xs.copy())
        if kind == "neg":
            v, m = ev(node[1])
            return miss(-v, m)
        if kind == "not":
            v, m = ev(node[1])
            return flag((m == 0) & (v == 0))
        if kind == "fold":
            op = node[1]
            acc = ev(node[2][0])
            if op in ("&", "|"):
                hit = true(acc)
                for sub in node[2][1:]:
                    t = true(ev(sub))
                    hit = (hit & t) if op == "&" else (hit | t)
                return flag(hit)
            f = ops[op]
            for sub in node[2][1:]:
                b = ev(sub)
                acc = miss(f(acc[0], b[0]), acc[1] | b[1])
            return acc
        if kind == "cmp":
            acc = ev(node[2][0])
            for op, sub in zip(node[1], node[2][1:]):
                acc = flag(compare(op, acc, ev(sub)))
            return acc
        if kind == "pow":
            a = ev(node[1])
            for odd, sub in node[2]:
                b = ev(sub)
                bv = -b[0] if odd else b[0]
                a = miss(np.power(a[0], bv), a[1] | b[1])
            return a
        if kind == "call":
            return table[node[1]]([ev(sub) for sub in node[2]])
        raise ValueError("not a function expression tree")

    with np.errstate(all="ignore"):
        return ev(tree)[0]
