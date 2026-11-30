"""Write JavaScript from Python in a restricted form (ARCH-4, TR-4.2).

A rule the saved page recomputes after a move exists twice: Python draws
the page, JavaScript redraws after a move.  This translator lets such a
rule be written once, in Python, and its JavaScript be generated, so the
two cannot drift.  It is deliberately small.  It translates only a form in
which a statement means the same arithmetic, in the same order, in both
languages, and refuses everything else at build time with the line that
broke the rule (`Refused'): nothing is translated loosely.

The restricted form
-------------------
A module holds constant tables (NAME = a literal of numbers, strings,
lists and dicts with string keys) and functions with positional
parameters.  Inside a function:

  statements   assignment to a name, an item (x[i] = ...) or an augmented
               one (+= -= *=); if / elif / else; for i in range(...) with a
               literal step; for v in a list; while; break; continue;
               return; a call on its own line (x.append(v))
  values       numbers, strings, True, False, None, names, [..] lists,
               {"key": ..} dicts, x[i], d["key"], [c] * n for a constant c
  arithmetic   + - * and unary -, left to right as written.  Division is
               div(a, b): IEEE division, which Python's `/' is not (it
               raises on a zero divisor).  Floor division and remainder
               are fdiv(a, b) and pmod(a, b), defined alike in both
               languages; `/', `//', `%' and `**' are refused
  comparisons  < <= > >= == != between numbers or between strings;
               `is None', `is True', `is False' (and `is not'); and / or /
               not over comparisons.  A flag is tested as `flag is True':
               a bare value is no condition, since [] is false in Python
               and true in JavaScript
  calls        len, abs, min and max of two values, math.sqrt, math.floor,
               math.ceil, math.trunc, math.isfinite, math.isnan,
               x.append(v), x.copy(), and the module's own functions.
               math.inf and math.nan are the two constants
  text         a string is read like a list: len(s), s[i], s[a:b] and
               s[a:] (bounds that are not negative), s + t, comparison,
               s.startswith(t, i), s.find(t), s.lower() (plain letters
               only) and "c" * n for a string constant.  Text is built
               from text; the one number written as text is a whole
               number below 2**53, by itext(n), which both languages
               spell alike.  str(), format() and f-strings are refused:
               Python and JavaScript spell other numbers differently

Not in the form unless a module asks for them (libm=True): exp, log, log10,
log1p, sin and pow, whose last bits differ between Python's library and a browser's,
so a module that uses them agrees across the two languages to about 1e-15,
not bit for bit.  Not in the form at all, on purpose: sum()
and sorting (an order of operations the text does not show), negative
indices, strings built from numbers, and anything that touches a Bokeh
model.

`translate(source, names)' returns the JavaScript; `names' maps a Python
function to the name its JavaScript carries (wls -> dash_wls).  The helpers
div, fdiv and pmod are in `PRELUDE_PY' (imported by the Python source) and
`PRELUDE_JS'.
"""
import ast
import json
import math


class Refused(Exception):
    """The source leaves the restricted form; the message names the line."""


def div(a, b):
    """IEEE division: a / b, with a zero divisor giving an infinity or a
    NaN as JavaScript's `/' does."""
    try:
        return a / b
    except ZeroDivisionError:
        if a != a or a == 0:
            return math.nan
        return math.copysign(math.inf, a) * math.copysign(1.0, b)


def itext(n):
    """The whole number *n* (below 2**53 in size) as text: 12 is "12"."""
    return str(int(n))


def fdiv(a, b):
    """floor(a / b), the quotient of whole numbers below 2**53."""
    return math.floor(div(a, b))


def pmod(a, b):
    """The remainder of whole numbers that is never negative for b > 0."""
    return a - b * math.floor(div(a, b))


PRELUDE_JS = """\
function dash_r_fdiv(a, b) { return Math.floor(a / b); }
function dash_r_pmod(a, b) { return a - b * Math.floor(a / b); }
"""

_BIN = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
_CMP = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=",
        ast.Eq: "===", ast.NotEq: "!=="}
_MATH = {"sqrt": "Math.sqrt", "floor": "Math.floor", "ceil": "Math.ceil",
         "trunc": "Math.trunc", "isfinite": "Number.isFinite",
         "isnan": "Number.isNaN"}
#: Functions whose last bits a language's library decides.  A module that
#: asks for them (translate(..., libm=True)) gives up bit-for-bit agreement
#: between its Python and its JavaScript: the two then agree to about 1e-15.
_LIBM = {"exp": "Math.exp", "log": "Math.log", "log10": "Math.log10",
         "log1p": "Math.log1p", "sin": "Math.sin"}
_TESTS = (ast.Compare, ast.BoolOp)


def _refuse(node, why):
    raise Refused("line %d: %s" % (getattr(node, "lineno", 0), why))


def _bare(text):
    """*text* without one pair of brackets that wraps the whole of it."""
    if not (text.startswith("(") and text.endswith(")")):
        return text
    depth = 0
    for i, c in enumerate(text):
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0 and i < len(text) - 1:
                return text
    return text[1:-1]


class _Function:
    """One function's translation; names assigned in it are its locals."""

    def __init__(self, node, names, tables, helpers, extern, libm=False):
        self.node, self.names, self.tables = node, names, tables
        self.helpers, self.extern, self.libm = helpers, extern, libm
        a = node.args
        if a.vararg or a.kwarg or a.kwonlyargs or a.defaults or a.posonlyargs:
            _refuse(node, "parameters are positional, with no defaults")
        self.params = [p.arg for p in a.args]
        self.locals = []

    # -- expressions -------------------------------------------------------

    def expr(self, e):
        if isinstance(e, ast.Constant):
            return self.constant(e)
        if isinstance(e, ast.Name):
            return self.name(e)
        if isinstance(e, ast.BinOp):
            if isinstance(e.left, ast.List) or isinstance(e.right, ast.List):
                return self.list_times(e)
            if isinstance(e.op, ast.Mult) and isinstance(e.left, ast.Constant) \
                    and isinstance(e.left.value, str):
                # "c" * n: no copy for n below one, as in Python
                n = self.arith(e.right)
                return "%s.repeat(%s > 0 ? %s : 0)" % (
                    json.dumps(e.left.value), n, n)
            if type(e.op) not in _BIN:
                _refuse(e, "only + - * are arithmetic here; use div(), "
                           "fdiv() and pmod()")
            if not isinstance(e.op, ast.Add) and any(
                    isinstance(x, ast.Constant) and isinstance(x.value, str)
                    for x in (e.left, e.right)):
                _refuse(e, "text is repeated as \"c\" * n and joined by +; "
                           "no other arithmetic on text")
            return "(%s %s %s)" % (self.operand(e.left, e.op, False),
                                   _BIN[type(e.op)],
                                   self.operand(e.right, e.op, True))
        if isinstance(e, ast.UnaryOp):
            if isinstance(e.op, ast.USub):
                return "(-%s)" % self.expr(e.operand)
            if isinstance(e.op, ast.Not):
                return "(!%s)" % self.test(e.operand)
            _refuse(e, "only unary - and not")
        if isinstance(e, ast.BoolOp):
            op = " && " if isinstance(e.op, ast.And) else " || "
            return "(%s)" % op.join(self.test(v) for v in e.values)
        if isinstance(e, ast.Compare):
            return self.compare(e)
        if isinstance(e, ast.IfExp):
            return "(%s ? %s : %s)" % (self.test(e.test), self.expr(e.body),
                                       self.expr(e.orelse))
        if isinstance(e, ast.List):
            return "[%s]" % ", ".join(self.arith(v) for v in e.elts)
        if isinstance(e, ast.Dict):
            parts = []
            for k, v in zip(e.keys, e.values):
                if not (isinstance(k, ast.Constant) and isinstance(k.value, str)):
                    _refuse(e, "a dict's keys are string constants")
                parts.append("%s: %s" % (json.dumps(k.value), self.arith(v)))
            return "{%s}" % ", ".join(parts)
        if isinstance(e, ast.Subscript):
            return self.subscript(e)
        if isinstance(e, ast.Attribute):
            if isinstance(e.value, ast.Name) and e.value.id == "math":
                if e.attr == "inf":
                    return "Infinity"
                if e.attr == "nan":
                    return "NaN"
                if e.attr == "pi" and self.libm:
                    return "Math.PI"
            _refuse(e, "no attribute but math.inf and math.nan")
        if isinstance(e, ast.Call):
            return self.call(e)
        _refuse(e, "%s is not in the restricted form" % type(e).__name__)

    def level(self, e):
        """2 for a product or a quotient, 1 for a sum or a difference, 0
        for anything else."""
        if isinstance(e, ast.BinOp) and not isinstance(e.left, ast.List) \
                and not isinstance(e.right, ast.List):
            return 2 if isinstance(e.op, ast.Mult) else 1
        if isinstance(e, ast.Call) and isinstance(e.func, ast.Name) \
                and self.helpers.get(e.func.id) == "div":
            return 2
        return 0

    def operand(self, e, op, right):
        """An operand of the arithmetic *op*, without the brackets
        JavaScript's own grouping makes redundant: a product in a sum, and
        a left operand of the operator's own level (a - b + c is (a - b) +
        c).  A right operand of the same level keeps its brackets: the
        order of the arithmetic is the text's."""
        text = self.expr(e)
        mine, parent = self.level(e), 2 if isinstance(op, ast.Mult) else 1
        if mine > parent or (mine == parent and not right):
            return _bare(text)
        return text

    def arith(self, e):
        """An expression where a comma, a bracket or a comparison bounds
        it: sums and products need no brackets of their own there."""
        text = self.expr(e)
        return _bare(text) if self.level(e) else text

    def constant(self, e):
        v = e.value
        if v is None:
            return "null"
        if v is True:
            return "true"
        if v is False:
            return "false"
        if isinstance(v, str):
            return json.dumps(v)
        if isinstance(v, int):
            if abs(v) >= 2 ** 53:
                _refuse(e, "a whole number is below 2**53")
            return str(v)
        if isinstance(v, float) and math.isfinite(v):
            return repr(v)
        _refuse(e, "a constant is a number, a string, True, False or None")

    def name(self, e):
        if e.id in self.params or e.id in self.locals:
            return e.id
        if e.id in self.tables:
            return self.extern.get(e.id, e.id)
        _refuse(e, "%s is not a parameter, a local or a table" % e.id)

    def subscript(self, e):
        if isinstance(e.slice, ast.Slice):
            sl = e.slice
            if sl.step is not None or sl.lower is None:
                _refuse(e, "a slice is x[a:b] or x[a:]")
            for bound in (sl.lower, sl.upper):
                if isinstance(bound, ast.UnaryOp) or (
                        isinstance(bound, ast.Constant)
                        and isinstance(bound.value, (int, float))
                        and bound.value < 0):
                    _refuse(e, "no negative bound in a slice")
            if sl.upper is None:
                return "%s.slice(%s)" % (self.expr(e.value), self.arith(sl.lower))
            return "%s.slice(%s, %s)" % (self.expr(e.value), self.arith(sl.lower),
                                         self.arith(sl.upper))
        i = e.slice
        if isinstance(i, ast.UnaryOp) or (isinstance(i, ast.Constant)
                                          and isinstance(i.value, (int, float))
                                          and i.value < 0):
            _refuse(e, "no negative index")
        return "%s[%s]" % (self.expr(e.value), self.arith(i))

    def compare(self, e):
        parts, left = [], e.left
        for op, right in zip(e.ops, e.comparators):
            none = isinstance(right, ast.Constant) and right.value is None
            if isinstance(op, (ast.Is, ast.IsNot)):
                if not (isinstance(right, ast.Constant)
                        and (right.value is None
                             or isinstance(right.value, bool))):
                    _refuse(e, "`is' compares with None, True or False only")
                parts.append("(%s %s %s)" % (
                    self.expr(left), "===" if isinstance(op, ast.Is) else "!==",
                    self.expr(right)))
            elif type(op) in _CMP:
                if none:
                    _refuse(e, "compare with None by `is'")
                parts.append("(%s %s %s)" % (self.arith(left), _CMP[type(op)],
                                             self.arith(right)))
            else:
                _refuse(e, "only < <= > >= == != and is None")
            left = right
        return parts[0] if len(parts) == 1 else "(%s)" % " && ".join(parts)

    def test(self, e):
        """An expression used as a condition: a comparison, and/or/not over
        comparisons, a predicate call or a True/False constant.  A bare
        value is refused: [] and 0 are false in Python, [] is true in
        JavaScript."""
        if isinstance(e, _TESTS):
            return self.expr(e)
        if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.Not):
            return self.expr(e)
        if isinstance(e, ast.Constant) and isinstance(e.value, bool):
            return self.expr(e)
        if isinstance(e, ast.Call) and isinstance(e.func, ast.Attribute) \
                and e.func.attr in ("isfinite", "isnan", "startswith"):
            return self.expr(e)
        _refuse(e, "a condition is a comparison, not a bare value")

    def call(self, e):
        if e.keywords:
            _refuse(e, "no keyword arguments")
        args = [self.expr(a) for a in e.args]
        plain = [self.arith(a) for a in e.args]
        f = e.func
        if isinstance(f, ast.Attribute):
            if isinstance(f.value, ast.Name) and f.value.id == "math":
                if f.attr in _MATH and len(args) == 1:
                    return "%s(%s)" % (_MATH[f.attr], plain[0])
                if self.libm and f.attr in _LIBM and len(args) == 1:
                    return "%s(%s)" % (_LIBM[f.attr], plain[0])
                if self.libm and f.attr == "pow" and len(args) == 2:
                    return "Math.pow(%s, %s)" % (plain[0], plain[1])
                _refuse(e, "math.%s is not in the restricted form" % f.attr)
            if f.attr == "append" and len(args) == 1:
                return "%s.push(%s)" % (self.expr(f.value), plain[0])
            if f.attr == "copy" and not args:
                return "%s.slice()" % self.expr(f.value)
            if f.attr == "startswith" and len(args) == 2:
                return "%s.startsWith(%s, %s)" % (self.expr(f.value), plain[0],
                                                  plain[1])
            if f.attr == "find" and len(args) == 1:
                return "%s.indexOf(%s)" % (self.expr(f.value), plain[0])
            if f.attr == "lower" and not args:
                return "%s.toLowerCase()" % self.expr(f.value)
            _refuse(e, "no method but append, copy, startswith(t, i), "
                       "find(t) and lower()")
        if not isinstance(f, ast.Name):
            _refuse(e, "a call names its function")
        if f.id == "len" and len(args) == 1:
            return "%s.length" % args[0]
        if f.id == "abs" and len(args) == 1:
            return "Math.abs(%s)" % plain[0]
        if f.id in ("min", "max") and len(args) == 2:
            # Python's rule: the first unless the second is strictly beyond.
            # Sums, products and a negation bind tighter than the
            # comparison and the choice, so they stand bare.
            a, b = (_bare(t) if self.level(n) or (
                isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub)) else t
                for n, t in zip(e.args, args))
            return "(%s %s %s ? %s : %s)" % (b, "<" if f.id == "min" else ">",
                                             a, b, a)
        helper = self.helpers.get(f.id)
        if helper == "div" and len(args) == 2:
            return "(%s / %s)" % (self.operand(e.args[0], ast.Mult(), False),
                                  self.operand(e.args[1], ast.Mult(), True))
        if helper in ("fdiv", "pmod") and len(args) == 2:
            return "dash_r_%s(%s, %s)" % (helper, plain[0], plain[1])
        if helper == "itext" and len(args) == 1:
            return "String(%s)" % plain[0]
        if f.id in self.names:
            return "%s(%s)" % (self.names[f.id], ", ".join(plain))
        _refuse(e, "%s() is not in the restricted form" % f.id)

    # -- statements --------------------------------------------------------

    def declare(self, target):
        if target.id not in self.params and target.id not in self.locals:
            if target.id in self.tables:
                _refuse(target, "%s is a table; a function does not assign it"
                        % target.id)
            self.locals.append(target.id)

    def block(self, stmts, depth):
        out = []
        for s in stmts:
            out.extend(self.stmt(s, depth))
        return out

    def stmt(self, s, depth):
        pad = ""
        if isinstance(s, ast.Expr):
            if isinstance(s.value, ast.Constant) and isinstance(s.value.value, str):
                return []
            if isinstance(s.value, ast.Call):
                return [pad + self.expr(s.value) + ";"]
            _refuse(s, "a statement that is a value does nothing")
        if isinstance(s, ast.Assign):
            if len(s.targets) != 1:
                _refuse(s, "one target to an assignment")
            t = s.targets[0]
            if isinstance(t, ast.Name):
                value = _bare(self.expr(s.value))
                self.declare(t)
                return ["%s%s = %s;" % (pad, t.id, value)]
            if isinstance(t, ast.Subscript):
                return ["%s%s = %s;" % (pad, self.subscript(t),
                                        _bare(self.expr(s.value)))]
            _refuse(s, "assign to a name or to an item")
        if isinstance(s, ast.AugAssign):
            if type(s.op) not in _BIN:
                _refuse(s, "only += -= *=")
            t = s.target
            left = self.name(t) if isinstance(t, ast.Name) else (
                self.subscript(t) if isinstance(t, ast.Subscript)
                else _refuse(s, "assign to a name or to an item"))
            return ["%s%s %s= %s;" % (pad, left, _BIN[type(s.op)],
                                      _bare(self.expr(s.value)))]
        if isinstance(s, ast.If):
            out = ["%sif (%s) {" % (pad, _bare(self.test(s.test)))]
            out += self.block(s.body, depth + 1)
            if s.orelse:
                out.append(pad + "} else {")
                out += self.block(s.orelse, depth + 1)
            return out + [pad + "}"]
        if isinstance(s, ast.While):
            if s.orelse:
                _refuse(s, "no else on a loop")
            return (["%swhile (%s) {" % (pad, _bare(self.test(s.test)))]
                    + self.block(s.body, depth + 1) + [pad + "}"])
        if isinstance(s, ast.For):
            return self.loop(s, depth)
        if isinstance(s, ast.Return):
            return [pad + ("return %s;" % _bare(self.expr(s.value)) if s.value
                           else "return null;")]
        if isinstance(s, ast.Break):
            return [pad + "break;"]
        if isinstance(s, ast.Continue):
            return [pad + "continue;"]
        if isinstance(s, ast.Pass):
            return []
        _refuse(s, "%s is not in the restricted form" % type(s).__name__)

    def list_times(self, e):
        """`[c] * n' for a constant c: a list of n copies.  Any other
        arithmetic on a list literal is refused (in JavaScript it would
        give a number)."""
        if isinstance(e.op, ast.Mult) and isinstance(e.left, ast.List) \
                and len(e.left.elts) == 1:
            c = e.left.elts[0]
            if isinstance(c, ast.Constant) and not isinstance(c.value, str):
                return "new Array(%s).fill(%s)" % (self.expr(e.right),
                                                   self.expr(c))
        _refuse(e, "a list is repeated as [c] * n for a constant c; build "
                   "other lists in a loop")

    def loop(self, s, depth):
        pad = ""
        if s.orelse or not isinstance(s.target, ast.Name):
            _refuse(s, "a loop has one name and no else")
        v = s.target.id
        it = s.iter
        if isinstance(it, ast.Call) and isinstance(it.func, ast.Name) \
                and it.func.id == "range":
            a = [self.expr(x) for x in it.args]
            step = 1
            if len(it.args) == 3:
                c = it.args[2]
                neg = isinstance(c, ast.UnaryOp) and isinstance(c.op, ast.USub)
                c = c.operand if neg else c
                if not (isinstance(c, ast.Constant) and isinstance(c.value, int)
                        and c.value > 0):
                    _refuse(s, "range's step is a literal whole number")
                step = -c.value if neg else c.value
            lo, hi = ("0", a[0]) if len(a) == 1 else (a[0], a[1])
            self.declare(s.target)
            head = "%sfor (%s = %s; %s %s %s; %s += %d) {" % (
                pad, v, lo, v, "<" if step > 0 else ">", hi, v, step)
        else:
            self.declare(s.target)
            head = "%sfor (%s of %s) {" % (pad, v, self.expr(it))
        return [head] + self.block(s.body, depth + 1) + [pad + "}"]

    def text(self):
        body = self.block(self.node.body, 1)
        out = ["function %s(%s) {" % (self.names[self.node.name],
                                      ", ".join(self.params))]
        if self.locals:
            out.append("let %s;" % ", ".join(self.locals))
        return "\n".join(out + body + ["}"])


def _table(node):
    """A constant table's JavaScript literal."""
    try:
        value = ast.literal_eval(node.value)
    except ValueError:
        _refuse(node, "a table is a literal")

    def check(v):
        if isinstance(v, dict):
            if not all(isinstance(k, str) for k in v):
                _refuse(node, "a table's keys are strings")
            for x in v.values():
                check(x)
        elif isinstance(v, (list, tuple)):
            for x in v:
                check(x)
        elif not (v is None or isinstance(v, (bool, str))
                  or (isinstance(v, (int, float)) and math.isfinite(v))):
            _refuse(node, "a table holds numbers, strings, lists and dicts")
    check(value)
    return json.dumps(value)


HELPERS = {"div": "div", "fdiv": "fdiv", "pmod": "pmod", "itext": "itext"}


def translate(source, names, extern=(), helpers=None, libm=False):
    """The JavaScript of the restricted-form module *source*.  *names* maps
    each of its functions to its JavaScript name; a function not in it is
    refused.  *extern* names tables and numbers the JavaScript around the
    result already declares: a function may read them, and no text is
    written for them.  It is a list of names (the same in both languages)
    or a dict from the Python name to the JavaScript one.  *helpers* maps the names the source
    calls div, fdiv and pmod by (default: those names).  With *libm* the
    source may call math.exp, math.log, math.log10, math.log1p, math.sin
    and math.pow and read math.pi: functions whose last bits each language's library decides,
    so the two languages then agree closely, not bit for bit."""
    tree = ast.parse(source)
    extern = dict(extern) if isinstance(extern, dict) \
        else {n: n for n in extern}
    tables, parts, funcs = {n: None for n in extern}, [], []
    helpers = HELPERS if helpers is None else helpers
    for node in tree.body:
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name != name.upper():
                _refuse(node, "a table's name is in capitals")
            tables[name] = _table(node)
            parts.append("const %s = %s;" % (name, tables[name]))
        elif isinstance(node, ast.FunctionDef):
            if node.name not in names:
                _refuse(node, "%s has no JavaScript name" % node.name)
            if node.decorator_list:
                _refuse(node, "no decorators")
            funcs.append(node)
        else:
            _refuse(node, "a module holds tables and functions")
    for node in funcs:
        parts.append(_Function(node, names, tables, helpers, extern,
                               libm).text())
    return "\n".join(parts) + "\n"
