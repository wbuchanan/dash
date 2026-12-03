"""dash_render_engine.py -- a part of dash's renderer: the JavaScript engine that runs the page's own functions during a build.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations


# ---------------------------------------------------------------------------
# The page's library in the build (ARCH-4, option B; .archplan/PLAN.md)
# ---------------------------------------------------------------------------
# A saved page recomputes after a move, in its own JavaScript, what the
# build drew first.  Each such rule is written once, in that JavaScript, and
# the build computes the first draw with it through a JavaScript engine
# embedded in Python (mini-racer: V8, the engine of Chrome), so the first
# draw and every redraw come from one text.  The engine holds the page's
# functions, cut from the script blocks of this module by _dash_js_library;
# there is one engine a process, made at the first call and kept across
# dash commands in a Stata session.  A call crosses to the engine's own
# thread and costs about 0.1 ms whatever it computes (measured 01dec2026),
# so the build calls a rule per job (a layer, an axis, a column), and
# _dash_js_memo remembers calls made with numbers and texts only.

_DASH_JS_HEADER = re.compile(r"function (dash_\w+)\s*\(([^)]*)\)\s*\{")
_DASH_JS_LEAD = re.compile(r"^(\s*(//[^\n]*\n|/\*.*?\*/))*\s*", re.S)
#: A statement that ends at its closing brace, and what continues one.
_DASH_JS_BLOCK = re.compile(
    r"(function\s+\w+|if\b|for\b|while\b|switch\b|do\b|try\b|\{)")
_DASH_JS_JOIN = re.compile(r"\s*(else|catch|finally)\b")
_DASH_JS_PRE = frozenset("(,=:[!&|?{};+-*%<>~^\n")
_DASH_JS_PRE_WORDS = ("return", "typeof", "case", "in", "of")
_DASH_JS_CONST = re.compile(r"(var|const|let)\s+([A-Za-z_]\w*)\s*=\s*(.)", re.S)
#: A table parsed from a JSON string literal: JSON.parse('...').
_DASH_JS_JSON_TABLE = re.compile(r"JSON\.parse\(\s*'")


def _dash_js_skip(src, i):
    """The index after the string, template, comment or regular expression
    that starts at *i* of JavaScript text *src*; *i* itself when none
    starts there."""
    c = src[i]
    if c in "\"'":
        j = i + 1
        while src[j] != c:
            j += 2 if src[j] == "\\" else 1
        return j + 1
    if c == "`":
        j = i + 1
        while src[j] != "`":
            if src[j] == "\\":
                j += 2
            elif src.startswith("${", j):
                j = _dash_js_match(src, j + 1)
            else:
                j += 1
        return j + 1
    if src.startswith("//", i):
        j = src.find("\n", i)
        return len(src) if j < 0 else j
    if src.startswith("/*", i):
        return src.index("*/", i) + 2
    if c == "/":
        k = i - 1
        while k >= 0 and src[k] in " \t":
            k -= 1
        prev = src[k] if k >= 0 else "\n"
        word = re.search(r"(\w+)$", src[:k + 1][-12:])
        if prev in _DASH_JS_PRE or (word and word.group(1) in _DASH_JS_PRE_WORDS):
            j, cls = i + 1, False
            while True:
                ch = src[j]
                if ch == "\\":
                    j += 2
                    continue
                if ch == "\n":
                    return i
                if ch == "[":
                    cls = True
                elif ch == "]":
                    cls = False
                elif ch == "/" and not cls:
                    return j + 1
                j += 1
    return i


def _dash_js_match(src, i):
    """The index after the bracket that closes the one at *i*."""
    depth = 0
    while True:
        j = _dash_js_skip(src, i)
        if j != i:
            i = j
            continue
        c = src[i]
        if c in "({[":
            depth += 1
        elif c in ")}]":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1


def _dash_js_bare(chunk):
    """*chunk* without the comments and blank space before it."""
    return _DASH_JS_LEAD.sub("", chunk)


def _dash_js_top_level(src):
    """The statements of *src* at its own level, in order: a function
    declaration ends at its closing brace, anything else at its `;'."""
    out, i, start, n = [], 0, 0, len(src)
    while i < n:
        j = _dash_js_skip(src, i)
        if j != i:
            i = j
            continue
        c = src[i]
        if c in "({[":
            i = _dash_js_match(src, i)
            head = _dash_js_bare(src[start:i])
            if c == "{" and _DASH_JS_BLOCK.match(head) \
                    and not _DASH_JS_JOIN.match(src[i:]) \
                    and not (head.startswith("do") and
                             re.match(r"\s*while\b", src[i:])):
                out.append(src[start:i].strip())
                start = i
            continue
        if c == ";":
            out.append(src[start:i + 1].strip())
            start = i + 1
        i += 1
    tail = src[start:].strip()
    if tail:
        out.append(tail)
    return [o for o in out if _dash_js_bare(o)]


def _dash_js_function_text(src, m):
    """The whole declaration whose header *m* (a _DASH_JS_HEADER match)
    found in *src*."""
    return src[m.start():_dash_js_match(src, m.end() - 1)]


def _dash_js_key_of(name, text, shared):
    """A function's key in the library: its name, with the digest of its
    text when the name is declared with more than one text (*shared*)."""
    if name not in shared:
        return name
    return "%s#%s" % (name, hashlib.sha1(text.encode()).hexdigest()[:8])


def _dash_js_blocks(ns):
    """{constant name: text} of the JavaScript blocks of the module *ns*
    that are not part of another block: the filter script whole, and the
    blocks no part of it holds."""
    every = {k: v for k, v in vars(ns).items()
             if k.startswith("_") and k.endswith("_JS") and isinstance(v, str)
             and _DASH_JS_HEADER.search(v)}
    out = {}
    for k in sorted(every, key=lambda k: (-len(every[k]), k)):
        if not any(every[k] in v for v in out.values()):
            out[k] = every[k]
    return out


def _dash_js_declared(text):
    """{name: set of declaration texts} over every `function dash_x(' in
    *text*, nested ones too."""
    out = {}
    for m in _DASH_JS_HEADER.finditer(text):
        out.setdefault(m.group(1), set()).add(_dash_js_function_text(text, m))
    return out


def _dash_js_shared_names(blks):
    """The names declared with more than one text across *blks*."""
    seen = {}
    for text in blks.values():
        for name, texts in _dash_js_declared(text).items():
            seen.setdefault(name, set()).update(texts)
    return {n for n, t in seen.items() if len(t) > 1}


def _dash_js_is_table(chunk):
    """Whether *chunk* declares a constant table: an upper-case name set to
    a literal, or to ``JSON.parse`` of a string literal (a table the build
    splices in from Python, as lpoly's kernel supports and rule-of-thumb
    constants are)."""
    bare = _dash_js_bare(chunk)
    m = _DASH_JS_CONST.match(bare)
    if not (m and m.group(2) == m.group(2).upper()):
        return False
    return (m.group(3) in "[{(/\"'-0123456789"
            or bool(_DASH_JS_JSON_TABLE.match(bare, m.start(3))))


def _dash_js_scope(text, shared, index):
    """JavaScript for one scope of the library: the scope's function
    declarations and constant tables, each function put in LIB under its
    key, a `try {' block's own declarations in a nested block."""
    lines, names = [], []
    for chunk in _dash_js_top_level(text):
        head = _dash_js_bare(chunk)
        if head.startswith("function"):
            m = _DASH_JS_HEADER.match(head)
            if not m:
                continue
            key = _dash_js_key_of(m.group(1), _dash_js_function_text(head, m),
                                  shared)
            index[key] = [p.strip() for p in m.group(2).split(",")
                          if p.strip()]
            lines.append(head)
            names.append((key, m.group(1)))
        elif _dash_js_is_table(chunk):
            lines.append(head)
        elif re.match(r"try\s*\{", head):
            j = head.index("{")
            inner = head[j + 1:_dash_js_match(head, j) - 1]
            lines.append("{\n" + _dash_js_scope(inner, shared, index) + "\n}")
    for key, name in names:
        lines.append("LIB[%s] = %s;" % (json.dumps(key), name))
    return "\n".join(lines)


def _dash_js_library(ns):
    """(JavaScript that fills `LIB' with every function of the module *ns*'s
    page script that can be called alone, {key: parameter names}).  Each
    block is cut into its function declarations and constant tables, in
    the block's own order and scope, so a function sees the tables and the
    other functions its block gives it in the page."""
    blks = _dash_js_blocks(ns)
    shared = _dash_js_shared_names(blks)
    index, parts = {}, []
    for name in sorted(blks):
        parts.append("// %s\n(function () {\n%s\n})();"
                     % (name, _dash_js_scope(blks[name], shared, index)))
    return "\n".join(parts), index


#: The engine's own glue, loaded after the library and never put in a page:
#: the codec for what JSON cannot hold (NaN, the infinities, -0, undefined,
#: numeric arrays as base64 doubles -- a result's large ones as the
#: engine's own buffers --, objects as key-value lists, so that a key named
#: __proto__ stays a key) and the entries Python calls.
_DASH_JS_GLUE = r"""
const DASHJS_N = {"NaN": NaN, "Infinity": Infinity, "-Infinity": -Infinity,
                  "-0": -0};
function dashjs_doubles(b64) {
  return new Float64Array(Uint8Array.fromBase64(b64).buffer);
}
// A typed array's numbers as a plain array, in one pass (Array.from took
// seven times as long on a column of a million doubles, measured
// 01dec2026).
function dashjs_list(f) {
  const out = new Array(f.length);
  for (let i = 0; i < f.length; i++) out[i] = f[i];
  return out;
}
// A call's numeric arrays of DASHJS_BIG_MIN numbers or more cross in one
// buffer of the engine's that Python writes the doubles into (dashjs_in)
// before the call, not as base64 text: "$X" [offset, length] is an array
// of it, "$Y" [offset, rows, columns] a block of rows.  The call's
// arguments read, the buffer is let go.
let DASHJS_IN = null;
globalThis.dashjs_in = function (n) {
  DASHJS_IN = new ArrayBuffer(8 * n);
  return DASHJS_IN;
};
function dashjs_rows_of(a, r, c) {
  const out = new Array(r);
  for (let i = 0; i < r; i++) out[i] = dashjs_list(a.subarray(i * c, (i + 1) * c));
  return out;
}
function dashjs_dec(v) {
  if (v === null || typeof v !== "object") return v;
  if (Array.isArray(v)) {
    const out = new Array(v.length);
    for (let i = 0; i < v.length; i++) out[i] = dashjs_dec(v[i]);
    return out;
  }
  if ("$n" in v) return DASHJS_N[v.$n];
  if ("$b" in v) return dashjs_list(dashjs_doubles(v.$b));
  if ("$X" in v) return dashjs_list(new Float64Array(DASHJS_IN, v.$X[0] * 8, v.$X[1]));
  if ("$r" in v) return dashjs_rows_of(dashjs_doubles(v.$r[0]), v.$r[1], v.$r[2]);
  if ("$Y" in v)
    return dashjs_rows_of(new Float64Array(DASHJS_IN, v.$Y[0] * 8, v.$Y[1] * v.$Y[2]),
                          v.$Y[1], v.$Y[2]);
  if ("$o" in v) return Object.fromEntries(v.$o.map((kv) => [kv[0], dashjs_dec(kv[1])]));
  if ("$K" in v) return DASHJS_REFS[v.$K];
  if ("$s" in v) return dashjs_standin(v.$s, v.$k, v.$d);
  if ("$e" in v) return new Set(v.$e.map(dashjs_dec));
  if ("$f" in v && v.$f === "identity") return (x) => x;
  throw new Error("an argument the engine cannot read");
}
// The stand-ins one call passes, by their number k ($k where a stand-in
// is first met, $K where it is met again), and the ones its result has
// written (a stand-in comes back once in full, then by its number).
// A source's data ($d) has its columns known by where they came from, so
// a column the function passes on comes back as that column ($C).
let DASHJS_REFS = [], DASHJS_SREF = new WeakMap(), DASHJS_SEEN = new Set();
let DASHJS_COLS = new WeakMap();
// A result's numeric arrays of DASHJS_BIG_MIN numbers or more go to Python
// as the engine's own buffers, not base64 text: each is kept here ($B its
// index; $R a block of rows), Python copies each out after the call
// (dashjs_big) and then lets them go (dashjs_big_done).
const DASHJS_BIG_MIN = 4096;
let DASHJS_BIG = [];
function dashjs_keep(a) {
  DASHJS_BIG.push(a);
  return DASHJS_BIG.length - 1;
}
globalThis.dashjs_big = function (i) { return DASHJS_BIG[i].buffer; };
globalThis.dashjs_big_done = function () { DASHJS_BIG = []; return 0; };
function dashjs_args(text) {
  DASHJS_REFS = []; DASHJS_SREF = new WeakMap(); DASHJS_SEEN = new Set();
  DASHJS_COLS = new WeakMap(); DASHJS_BIG = [];
  // the arguments arrive as an array literal the engine has already read
  // (Python writes the JSON into the line), or as JSON text
  const args = dashjs_dec(typeof text === "string" ? JSON.parse(text) : text);
  DASHJS_IN = null;
  return args;
}
// A stand-in for one of the page's objects: its properties, set by the
// page's setv() or by assignment, and a change signal that does nothing
// (the build redraws nothing); neither method goes back to Python.
function dashjs_standin(kvs, k, cols) {
  const o = {};
  Object.defineProperty(o, "setv", {value: function (props) {
    Object.assign(this, props);
  }, enumerable: false});
  Object.defineProperty(o, "change", {value: {emit: function () {}},
                                      enumerable: false});
  if (k !== undefined) { DASHJS_REFS[k] = o; DASHJS_SREF.set(o, k); }
  for (const kv of kvs) {
    const val = dashjs_dec(kv[1]);
    Object.defineProperty(o, kv[0], {value: val, writable: true,
                                     enumerable: true, configurable: true});
    if (cols && k !== undefined && val !== null && typeof val === "object")
      DASHJS_COLS.set(val, [k, kv[0]]);
  }
  return o;
}
function dashjs_b64(a) {
  return new Uint8Array(Float64Array.from(a).buffer).toBase64();
}
// v's rows as one row-major block of doubles when v holds at least eight
// plain arrays of numbers of one length, none of them a column the call
// passes on (which keeps its own tag); else null.  Python decodes the
// block ($r) to what the rows one at a time gave.
function dashjs_block(v) {
  if (v.length < 8 || !Array.isArray(v[0])) return null;
  const c = v[0].length;
  if (c < 1) return null;
  for (let i = 0; i < v.length; i++) {
    const r = v[i];
    if (!Array.isArray(r) || r.length !== c || DASHJS_COLS.has(r)) return null;
    for (let j = 0; j < c; j++) if (typeof r[j] !== "number") return null;
  }
  const a = new Float64Array(v.length * c);
  for (let i = 0; i < v.length; i++) {
    const r = v[i];
    for (let j = 0; j < c; j++) a[i * c + j] = r[j];
  }
  if (a.length >= DASHJS_BIG_MIN) return {"$R": [dashjs_keep(a), v.length, c]};
  return {"$r": [new Uint8Array(a.buffer).toBase64(), v.length, c]};
}
function dashjs_enc(v) {
  if (v === null || typeof v === "string" || typeof v === "boolean") return v;
  if (v === undefined) return {"$u": 1};
  if (typeof v === "number") {
    if (Number.isNaN(v)) return {"$n": "NaN"};
    if (v === Infinity) return {"$n": "Infinity"};
    if (v === -Infinity) return {"$n": "-Infinity"};
    if (Object.is(v, -0)) return {"$n": "-0"};
    return v;
  }
  if (DASHJS_COLS.has(v)) return {"$C": DASHJS_COLS.get(v)};
  if (ArrayBuffer.isView(v) && !(v instanceof DataView)) {
    if (v.length >= DASHJS_BIG_MIN) return {"$B": dashjs_keep(Float64Array.from(v))};
    return {"$t": [v.constructor.name, dashjs_b64(v)]};
  }
  if (Array.isArray(v)) {
    let nums = v.length >= 8;
    for (let i = 0; nums && i < v.length; i++)
      if (typeof v[i] !== "number") nums = false;
    if (nums) {
      if (v.length >= DASHJS_BIG_MIN) return {"$B": dashjs_keep(Float64Array.from(v))};
      return {"$b": dashjs_b64(v)};
    }
    const blk = dashjs_block(v);
    if (blk !== null) return blk;
    // numbers with nulls among them (a column's missing values): their
    // doubles (NaN at a null) and the nulls' places, each as an array is
    // sent ("$z"), where one tag a value cost Python a call each
    if (v.length >= 8) {
      let holes = null, ok = true;
      for (let i = 0; ok && i < v.length; i++) {
        const x = v[i];
        if (x === null) (holes || (holes = [])).push(i);
        else if (typeof x !== "number") ok = false;
      }
      if (ok && holes !== null) {
        const d = new Float64Array(v.length);
        for (let i = 0; i < v.length; i++) d[i] = v[i] === null ? NaN : v[i];
        return {"$z": [dashjs_enc(d), dashjs_enc(holes)]};
      }
    }
    const out = new Array(v.length);
    for (let i = 0; i < v.length; i++) out[i] = dashjs_enc(v[i]);
    return out;
  }
  if (v instanceof Map)
    return {"$m": Array.from(v, (kv) => [dashjs_enc(kv[0]), dashjs_enc(kv[1])])};
  if (v instanceof Set) return {"$e": Array.from(v, (x) => dashjs_enc(x))};
  // a function handed in (the identity) comes back as nothing
  if (typeof v === "function") return {"$u": 1};
  if (typeof v === "object") {
    if (DASHJS_SREF.has(v)) {
      const k = DASHJS_SREF.get(v);
      if (DASHJS_SEEN.has(v)) return {"$S": [k, null]};
      DASHJS_SEEN.add(v);
      return {"$S": [k, Object.keys(v).map((n) => [n, dashjs_enc(v[n])])]};
    }
    const p = Object.getPrototypeOf(v);
    if (p !== Object.prototype && p !== null)
      throw new Error("a result the engine cannot return");
    return {"$o": Object.keys(v).map((k) => [k, dashjs_enc(v[k])])};
  }
  throw new Error("a result the engine cannot return");
}
function dashjs_fn(name) {
  const f = Object.prototype.hasOwnProperty.call(LIB, name) ? LIB[name] : undefined;
  if (typeof f !== "function")
    throw new Error("no function " + name + " in the page's library");
  return f;
}
globalThis.dashjs_call = function (name, text) {
  const f = dashjs_fn(name);
  return JSON.stringify(dashjs_enc(f.apply(null, dashjs_args(text))));
};
let dashjs_rows = null;
let dashjs_asked = [];
function dashjs_stata(lo, hi, n, unit) {
  // _dash_js_stata's call only: a row [lo, hi, n, unit, ticks] of Stata's
  // own answers picked by the page's own rule, else the range asked of
  // Python (which may ask Stata) and the model's answer meanwhile.
  if (dashjs_rows === null) return null;
  lo = Number(lo); hi = Number(hi); n = Math.trunc(Number(n));
  if (!isFinite(lo) || !isFinite(hi) || !isFinite(n)) return null;
  const rows = [];
  for (const r of dashjs_rows) if (r[2] === n) rows.push([r[0], r[1], r[3], r[4]]);
  const got = LIB.dash_r_stata_pick(rows, lo, hi, unit);
  if (got) return got;
  dashjs_asked.push([lo, hi, n, unit]);
  return null;
}
function dashjs_off_date(lo, hi, n, kind) {
  // _dash_js_stata's call only: the ticks the build gives a date axis
  // past Stata's dates, a row [lo, hi, n, "off:" + kind, ticks] Python
  // answered (_dash_off_date_answer), else the range asked of Python.
  if (dashjs_rows === null || typeof kind !== "string") return null;
  const u = "off:" + kind;
  n = Math.trunc(Number(n));
  for (const r of dashjs_rows)
    if (r[3] === u && r[2] === n && r[0] === lo && r[1] === hi)
      return r[4].length ? r[4].slice() : null;
  dashjs_asked.push([lo, hi, n, u]);
  return null;
}
globalThis.dashjs_call_stata = function (name, text, rows) {
  const f = dashjs_fn(name);
  dashjs_rows = typeof rows === "string" ? JSON.parse(rows) : rows;
  dashjs_asked = [];
  try {
    const out = f.apply(null, dashjs_args(text));
    return JSON.stringify({r: dashjs_enc(out), a: dashjs_asked});
  } finally {
    dashjs_rows = null;
  }
};
globalThis.dashjs_call_after = function (name, text) {
  const f = dashjs_fn(name);
  const a = dashjs_args(text);
  const out = f.apply(null, a);
  return JSON.stringify([dashjs_enc(out), dashjs_enc(a)]);
};
globalThis.dashjs_map = function (name, text) {
  const f = dashjs_fn(name);
  const a = dashjs_args(text);
  const col = a[0], rest = a.slice(1), out = new Array(col.length);
  for (let i = 0; i < col.length; i++) out[i] = f(col[i], ...rest);
  return JSON.stringify(dashjs_enc(out));
};
"""


class _DashJsRefs:
    """The stand-ins one :func:`_dash_js_after` call passes, numbered in
    the order the codec meets them: each goes to the engine in full once
    and by its number after that, and comes back as itself."""

    def __init__(self):
        self.items, self.at = [], {}

    def ref(self, s):
        """``(number, first)``: stand-in *s*'s number in the call, and
        whether this is the first time the call meets it."""
        n = self.at.get(id(s))
        if n is not None:
            return n, False
        n = self.at[id(s)] = len(self.items)
        self.items.append(s)
        return n, True


def _dash_js_shared():
    """``(state, lock)`` of the engine for this file, kept on the
    interpreter (``sys._dash_js_held``, by the real path, size and
    modification time of this file and of each of its parts:
    _dash_render_stamp), so that every run of the same file in a process
    shares one engine.  Stata runs each build in a new ``__main__``
    (dash.ado's _dash_run_renderer, so that nothing a run leaves at module
    level reaches the next), and an engine kept in each run's own
    namespace was started again for every dash command: 0.23 s, 0.19 s of
    it building the library (BUGS.md "Every dash command in Stata started
    the page's engine afresh").  A changed file has its own; a file with
    no path keeps its own state in its namespace, as before."""
    import sys
    state = {"ctx": None, "call": None, "pid": None, "exc": None,
             "memo": {}}
    lock = threading.RLock()
    try:
        stamp = _dash_render_stamp()
    except (NameError, OSError, TypeError, ValueError):
        return state, lock
    held = getattr(sys, "_dash_js_held", None)
    if not isinstance(held, dict):
        held = {}
        sys._dash_js_held = held
    return held.setdefault(stamp, (state, lock))


#: The process's engine: its context, the context's eval, the exception
#: class a script error raises, and the memo of small calls; and the lock
#: that serialises the engine's start and every call into it (the served
#: app computes a move on a worker thread while its loop may build a
#: session, and one engine context is entered by one thread at a time).
#: Both are the ones every run of this file shares (_dash_js_shared).
_DASH_JS, _DASH_JS_LOCK = _dash_js_shared()
#: Calls _dash_js_memo remembers before it starts afresh.
_DASH_JS_MEMO_MAX = 4096
#: The engine's heap ceiling (V8's old space, MB) and the limit at which a
#: call is stopped with an error dash reports (bytes).  V8's own ceiling,
#: about 1.5 GB by default, ends the whole process when a page function
#: outgrows it (measured 01dec2026: dot's rows over 7.5 million values);
#: the stop comes first, so a call too large for the engine fails as a
#: dash error, never as a crash.
_DASH_JS_HEAP_MB = 4096
_DASH_JS_HARD_LIMIT = 3584 * 2 ** 20


def _dash_js_library_text():
    """The library the engine loads: a generated server app's own copy
    (_DASH_JS_LIBRARY_Z, written into the app, which imports nothing from
    the package), else cut from this module's script blocks."""
    import sys
    z = globals().get("_DASH_JS_LIBRARY_Z")
    if z:
        return _dash_js_library_unz(z)
    return _dash_js_library(sys.modules[__name__])[0]


def _dash_js_library_unz(z):
    """The library's text from its compressed copy *z* (base64 of zlib), as
    a generated server app carries it (:func:`_dash_js_library_z`)."""
    import zlib
    return zlib.decompress(base64.b64decode(z)).decode("utf-8")


def _dash_js_library_z():
    """The library text compressed, as a generated server app carries it
    (base64 of zlib)."""
    import zlib
    return base64.b64encode(zlib.compress(
        _dash_js_library_text().encode("utf-8"), 9)).decode("ascii")


def _dash_js_engine():
    """The process's engine with the page's library loaded, made at the
    first call.  Without mini-racer it stops in one line naming dash_setup
    (_dash_dep_fail).  It is closed at exit (an atexit handler): left to
    the interpreter's last clean-up, its thread is frozen first and Python
    3.13 waits on it for ever (measured 01dec2026).  A process forked from
    one that started the engine has no engine thread, so it is refused."""
    import atexit
    st = _DASH_JS
    if st["ctx"] is not None:
        if st["pid"] != os.getpid():
            raise RuntimeError("dash: the JavaScript engine does not survive "
                               "a fork; start a new Python process")
        return st
    with _DASH_JS_LOCK:
        if st["ctx"] is not None:
            return _dash_js_engine()
        return _dash_js_start(st, atexit)


def _dash_js_start(st, atexit):
    """Start the engine into *st* (:data:`_DASH_JS`), under the engine's
    lock: mini-racer, the page's library, the glue, and the handler that
    closes it at exit (:func:`_dash_js_engine`)."""
    try:
        # mini-racer's ctypes structures raise a DeprecationWarning under
        # Python 3.14 when the package is first imported: not dash's, and
        # not to reach a build's notes.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            from py_mini_racer import (JSEvalException, MiniRacer,
                                       init_mini_racer)
    except Exception as e:
        _dash_dep_fail("mini-racer", e)
    try:
        # V8's flags are read once, before its first isolate: when another
        # caller started V8 first, its flags stand.
        init_mini_racer(flags=("--single-threaded", "--max-old-space-size=%d"
                               % _DASH_JS_HEAP_MB),
                        ignore_duplicate_init=True)
    except Exception:  # noqa: BLE001 -- V8 already started: its flags stand
        pass
    lib = _dash_js_library_text()
    ctx = MiniRacer()
    ctx.set_hard_memory_limit(_DASH_JS_HARD_LIMIT)
    try:
        ctx.eval("const LIB = {};\n" + lib + "\n" + _DASH_JS_GLUE)
    except Exception:
        ctx.close()
        raise
    st.update(ctx=ctx, call=ctx.eval, pid=os.getpid(), exc=JSEvalException)
    atexit.register(_dash_js_close)
    return st


def _dash_js_close():
    """Close the process's engine (at exit, and in tests); the next call
    makes a new one."""
    st = _DASH_JS
    with _DASH_JS_LOCK:
        ctx = st["ctx"]
        st.update(ctx=None, call=None, pid=None, exc=None)
        st["memo"].clear()
        if ctx is not None:
            ctx.close()


def _dash_js_number_text(f):
    """The text JavaScript writes for the double *f* (String(f)): the
    shortest digits that give *f* back, which Python's repr also finds,
    placed by Number.prototype.toString's rules."""
    if f != f:
        return "NaN"
    if f in (math.inf, -math.inf):
        return "Infinity" if f > 0 else "-Infinity"
    if f == 0:
        return "0"
    sign = "-" if f < 0 else ""
    t = Decimal(repr(abs(f))).as_tuple()
    n = len(t.digits) + t.exponent
    digits = "".join(map(str, t.digits)).rstrip("0") or "0"
    k = len(digits)
    if k <= n <= 21:
        return sign + digits + "0" * (n - k)
    if 0 < n <= 21:
        return sign + digits[:n] + "." + digits[n:]
    if -6 < n <= 0:
        return sign + "0." + "0" * (-n) + digits
    e = n - 1
    return (sign + digits[0] + ("." + digits[1:] if k > 1 else "") + "e"
            + ("+" if e >= 0 else "-") + str(abs(e)))


def _dash_js_key(k):
    """A dict key as JavaScript holds an object's key: text, a number
    written as String(number) writes it."""
    if isinstance(k, str):
        return k
    if isinstance(k, (bool, np.bool_)):
        return "true" if k else "false"
    if isinstance(k, (int, np.integer)):
        return str(int(k))
    if isinstance(k, (float, np.floating)):
        return _dash_js_number_text(float(k))
    raise TypeError("dash: a %s key cannot be passed to the page's library"
                    % type(k).__name__)


#: A call's numeric arrays of this many numbers or more cross to the engine
#: in one buffer of the engine's that Python writes the doubles into
#: (:class:`_DashJsIn`), not as base64 text in the call's line: a column of
#: 100,000 doubles crossed in 0.5 ms where its text took 5 ms (measured
#: 01dec2026).  The glue's DASHJS_BIG_MIN, the same bound the other way.
_DASH_JS_IN_MIN = 4096


class _DashJsIn:
    """The large numeric arrays of one call (:func:`_dash_js_enc`), each at
    its offset, in doubles, in the one engine buffer they cross in."""

    def __init__(self):
        self.parts, self.n = [], 0

    def put(self, a):
        """Keep *a* (as little-endian doubles) for the buffer; its offset."""
        a = np.ascontiguousarray(a, dtype="<f8").reshape(-1)
        off = self.n
        self.parts.append((off, a))
        self.n += int(a.size)
        return off

    def write(self, st):
        """Have the engine make the buffer (the glue's dashjs_in) and copy
        each array into it; the call that follows reads them ("$X", "$Y")
        and lets the buffer go.  Under the engine's lock: Python's view of
        the buffer is released before the call."""
        mv = st["call"]("dashjs_in(%d)" % self.n)
        try:
            buf = np.frombuffer(mv, dtype="<f8")
            for off, a in self.parts:
                buf[off:off + a.size] = a
            del buf
        finally:
            mv.release()


def _dash_js_enc(v, refs=None, ins=None):
    """*v* as the engine's JSON: a number JSON cannot hold as a tag; a 1-D
    numeric array as base64 little-endian doubles (the script receives a
    plain array), a 2-D one as one block of them (the script receives an
    array of row arrays) -- with *ins* (:class:`_DashJsIn`) one of
    :data:`_DASH_JS_IN_MIN` numbers or more as its place in the call's
    buffer; a dict as its key and value pairs.  With *refs*
    (:class:`_DashJsRefs`) a stand-in met again goes by its number."""
    if v is None or isinstance(v, str):
        return v
    if isinstance(v, (bool, np.bool_)):
        return bool(v)
    if isinstance(v, (int, np.integer)):
        v = int(v)
        return v if -2 ** 53 <= v <= 2 ** 53 else _dash_js_enc(float(v))
    if isinstance(v, (float, np.floating)):
        f = float(v)
        if f != f:
            return {"$n": "NaN"}
        if f in (math.inf, -math.inf):
            return {"$n": "Infinity" if f > 0 else "-Infinity"}
        if f == 0.0 and math.copysign(1.0, f) < 0:
            return {"$n": "-0"}
        return f
    if isinstance(v, np.ndarray):
        if v.ndim == 1 and v.dtype.kind in "fiub":
            if ins is not None and v.size >= _DASH_JS_IN_MIN:
                return {"$X": [ins.put(v), int(v.size)]}
            return {"$b": base64.b64encode(np.ascontiguousarray(
                v, dtype="<f8").tobytes()).decode("ascii")}
        if v.ndim == 2 and v.dtype.kind in "fiub":
            # a matrix as its rows (a design): one block of doubles
            if ins is not None and v.size >= _DASH_JS_IN_MIN:
                return {"$Y": [ins.put(v), int(v.shape[0]),
                               int(v.shape[1])]}
            return {"$r": [base64.b64encode(np.ascontiguousarray(
                v, dtype="<f8").tobytes()).decode("ascii"),
                int(v.shape[0]), int(v.shape[1])]}
        return [_dash_js_enc(x, refs, ins) for x in v.tolist()]
    if isinstance(v, (list, tuple)):
        return [_dash_js_enc(x, refs, ins) for x in v]
    if v is DASH_JS_IDENTITY:
        return {"$f": "identity"}
    if isinstance(v, (set, frozenset)):
        return {"$e": [_dash_js_enc(x, refs, ins)
                       for x in sorted(v, key=repr)]}
    if isinstance(v, DashStandIn):
        if refs is None:
            return {"$s": [[_dash_js_key(k), _dash_js_enc(x, None, ins)]
                           for k, x in v.items()]}
        n, first = refs.ref(v)
        if not first:
            return {"$K": n}
        out = {"$s": [[_dash_js_key(k), _dash_js_enc(x, refs, ins)]
                      for k, x in v.items()], "$k": n}
        if getattr(v, "columns", False):
            out["$d"] = 1   # a source's data: its columns come back by name
        return out
    if isinstance(v, dict):
        return {"$o": [[_dash_js_key(k), _dash_js_enc(x, refs, ins)]
                       for k, x in v.items()]}
    raise TypeError("dash: a %s cannot be passed to the page's library"
                    % type(v).__name__)


def _dash_js_rows(raw, arrays):
    """Rows of one length that came as one block (*raw*, an r x c array),
    each as it would have come alone: a list of floats, or under *arrays*
    "numpy" an array when it has eight values or more (each such row went
    as "$b")."""
    if arrays == "numpy" and raw.shape[1] >= 8:
        return [row.copy() for row in raw]
    return raw.tolist()


def _dash_js_dec(v, arrays="list", refs=None, bufs=()):
    """The engine's JSON as Python: a number as a float (JavaScript has no
    integers), undefined as None, an object as a dict, a Map as a dict, a
    numeric array as a list of floats, or with *arrays* "numpy" as a numpy
    array; numeric rows of one length (one block) as a list of rows; a
    stand-in of *refs* (:class:`_DashJsRefs`) as itself, holding the
    properties the call left in it.  *bufs*: the large arrays the result
    sent apart (:class:`_DashJsText`), which "$B" and "$R" name."""
    if isinstance(v, list):
        return [_dash_js_dec(x, arrays, refs, bufs) for x in v]
    if isinstance(v, dict):
        if "$C" in v:
            # a column of a source's data, passed on unchanged: the very
            # object that was sent
            n, name = v["$C"]
            return refs.items[int(n)].sent[name]
        if "$S" in v:
            n, kvs = v["$S"]
            st = refs.items[int(n)]
            if kvs is not None:
                new = {k: _dash_js_dec(x, arrays, refs, bufs)
                       for k, x in kvs}
                st.clear()
                st.update(new)
            return st
        if "$n" in v:
            return {"NaN": math.nan, "Infinity": math.inf,
                    "-Infinity": -math.inf, "-0": -0.0}[v["$n"]]
        if "$u" in v:
            return None
        if "$b" in v or "$t" in v:
            raw = np.frombuffer(base64.b64decode(v["$b"] if "$b" in v
                                                 else v["$t"][1]), dtype="<f8")
            return raw.copy() if arrays == "numpy" else raw.tolist()
        if "$B" in v:
            a = bufs[int(v["$B"])]
            return a.copy() if arrays == "numpy" else a.tolist()
        if "$z" in v:
            # numbers with nulls among them: a list, None at each null, as
            # the values one at a time gave it
            out = np.asarray(_dash_js_dec(v["$z"][0], "numpy", refs, bufs),
                             dtype=float).tolist()
            for i in np.asarray(_dash_js_dec(v["$z"][1], "numpy", refs,
                                             bufs), dtype=float).tolist():
                out[int(i)] = None
            return out
        if "$r" in v:
            b64, r, c = v["$r"]
            return _dash_js_rows(np.frombuffer(
                base64.b64decode(b64), dtype="<f8").reshape(int(r), int(c)),
                arrays)
        if "$R" in v:
            i, r, c = v["$R"]
            return _dash_js_rows(bufs[int(i)].reshape(int(r), int(c)),
                                 arrays)
        if "$o" in v:
            return {k: _dash_js_dec(x, arrays, refs, bufs)
                    for k, x in v["$o"]}
        if "$m" in v:
            return {_dash_js_dec(k, arrays, refs, bufs):
                    _dash_js_dec(x, arrays, refs, bufs) for k, x in v["$m"]}
        if "$e" in v:
            items = [_dash_js_dec(x, arrays, refs, bufs) for x in v["$e"]]
            try:
                return set(items)
            except TypeError:
                return items
    return v


def _dash_js_run(entry, name, args, rows=None, refs=None):
    """The engine's JSON text for one call of the page's *name* through
    the glue's *entry* ("dashjs_call", "dashjs_map", or "dashjs_call_stata"
    with Stata's answers *rows*; *refs* numbers the stand-ins of a
    "dashjs_call_after"); a :class:`_DashJsText` holding them when the
    result sent large arrays apart; a JavaScript exception is raised as
    DashJsError.  The call is one eval of a line
    that holds the arguments as text: one crossing to the engine (about 90
    µs), where calling a function object costs several (measured
    01dec2026)."""
    st = _dash_js_engine()
    # The arguments' JSON is written into the line as an array literal: the
    # engine reads it once (JSON is a JavaScript expression; the codec's
    # objects are key-value lists, so no literal key is __proto__), where
    # a JSON string of it was read twice (TR-B5, measured 01dec2026: a
    # column of 7.5 million doubles crossed in 0.94 s, now in less).
    ins = _DashJsIn()
    text = json.dumps([_dash_js_enc(a, refs, ins) for a in args],
                      separators=(",", ":"), allow_nan=False)
    line = "%s(%s,%s%s)" % (
        entry, json.dumps(name), text,
        "" if rows is None else "," + json.dumps(
            rows, separators=(",", ":"), allow_nan=False))
    try:
        with _DASH_JS_LOCK:
            if ins.n:
                ins.write(st)
            out = st["call"](line)
            if '"$B"' in out or '"$R"' in out:
                out = _DashJsText(out)
                out.bufs = _dash_js_big(st)
    except st["exc"] as e:
        if type(e).__name__ == "JSOOMException":
            # the engine stopped the call at its memory limit: a new one
            # for the next call, and a message that says why
            _dash_js_close()
            raise DashJsError(
                "dash: the page's %s needed more memory than the engine "
                "allows (%d MB): the data are too large for it"
                % (name, _DASH_JS_HARD_LIMIT // 2 ** 20)) from None
        msg = " ".join(str(e).split())[:500]
        raise DashJsError("dash: the page's %s failed in the engine: %s"
                          % (name, msg)) from None
    return out


class _DashJsText(str):
    """The engine's JSON text for a call whose result sent large numeric
    arrays apart: ``bufs`` holds them, copied out of the engine, in the
    order its "$B" and "$R" tags name them."""
    bufs = ()


def _dash_js_big(st):
    """The large arrays the last call's result sent apart, each copied out
    of the engine while it still holds them (Python's view of an engine
    buffer reads whatever the engine puts there once it lets it go), then
    let go in the engine; a tuple of float arrays."""
    try:
        n = int(st["call"]("DASHJS_BIG.length"))
        return tuple(np.frombuffer(st["call"]("dashjs_big(%d)" % i),
                                   dtype="<f8").copy() for i in range(n))
    finally:
        st["call"]("dashjs_big_done()")


def _dash_js_after(name, *args, arrays="list"):
    """Call the page's function *name* in the engine with *args* -- among
    them :class:`DashStandIn` objects for the page objects it sets -- and
    return ``(result, args)``: its result and its arguments as it left
    them.  A stand-in is one object to the function however often it is
    passed, and comes back as itself, holding the properties the function
    left in it."""
    refs = _DashJsRefs()
    text = _dash_js_run("dashjs_call_after", name, args, None, refs)
    out, after = _dash_js_dec(json.loads(text, parse_int=float), arrays,
                              refs, getattr(text, "bufs", ()))
    return out, after


#: The properties of a Bokeh model :func:`_dash_js_on_models` hands a page
#: function (each where the model has it): what the page's functions that
#: run on the build's models read and set -- a renderer's glyph and source,
#: a source's data, a glyph's colours, a legend's and an item's entries, a
#: figure's renderers, a colour mapper's levels, a bar's or an axis's
#: ticks, labels and bounds, a range's ends.  A Label's ``y`` goes too.
_DASH_STANDIN_PROPS = ("data_source", "glyph", "data", "line_color",
                       "fill_color", "items", "renderers", "label",
                       "factors", "palette", "low", "high", "ticker",
                       "major_label_overrides", "ticks", "bounds", "start",
                       "end")


def _dash_standin_of(v, made, deep=True):
    """*v* with each Bokeh model in it (in dicts, lists and the models'
    own properties) a :class:`DashStandIn` of its
    :data:`_DASH_STANDIN_PROPS`, one for each model however often it is
    met (*made*: ``{id(model): stand-in}``; the stand-in's ``model`` is
    its model, ``sent`` what it held when made).  A figure's renderers go
    as bare stand-ins (*deep* False: the page orders them), unless met
    elsewhere.  A source's data is a stand-in too, so the call can tell a
    replaced one; a date column goes as epoch milliseconds; a value spec
    as ``{"value"}`` or ``{"field"}``; anything else the engine cannot
    hold as a bare stand-in that comes back as itself."""
    from bokeh.model import Model
    from bokeh.models import LegendItem
    from bokeh.core.property.vectorization import Field, Value
    if isinstance(v, Model):
        st = made.get(id(v))
        if st is None:
            st = made[id(v)] = DashStandIn()
            st.model, st.deep, st.sent = v, False, {}
        if deep and not st.deep:
            st.deep = True
            props = v.properties()
            for p in _DASH_STANDIN_PROPS:
                if p not in props:
                    continue
                if p == "data":
                    d = DashStandIn((c, _dash_standin_of(col, made))
                                    for c, col in dict(v.data).items())
                    d.model, d.sent, d.columns = None, dict(d), True
                    st[p] = d
                    continue
                try:
                    val = getattr(v, p)
                except ValueError:
                    continue        # a property with no value set
                st[p] = _dash_standin_of(
                    val, made,
                    deep=p != "renderers" or isinstance(v, LegendItem))
            y = getattr(v, "y", None) if "y" in props else None
            if isinstance(y, (int, float)) and not isinstance(y, bool):
                st["y"] = float(y)
            st.sent = dict(st)
        return st
    if isinstance(v, DashStandIn):
        return v
    if isinstance(v, dict):
        return {k: _dash_standin_of(x, made, deep) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_dash_standin_of(x, made, deep) for x in v]
    if isinstance(v, (set, frozenset)):
        return set(v)
    if isinstance(v, np.ndarray):
        if v.dtype.kind in "Mm":
            return _dash_float_values(v, coerce=True)
        return v
    if isinstance(v, Value):
        return {"value": _dash_standin_of(v.value, made)}
    if isinstance(v, Field):
        return {"field": v.field}
    if v is None or isinstance(v, (str, bool, int, float, np.bool_,
                                   np.integer, np.floating)):
        return v
    if isinstance(v, np.datetime64) or (hasattr(v, "year")
                                        and hasattr(v, "month")):
        # a date or a time: epoch milliseconds, as a date column goes
        return float(_dash_float_values([v], coerce=True)[0])
    bare = DashStandIn()
    bare.model, bare.deep, bare.sent = None, False, {}
    return bare


def _dash_standin_same(a, b):
    """Whether two values of a stand-in's property hold the same thing: a
    stand-in only itself; arrays and lists element by element (NaN and
    None each matching itself); dicts by key; numbers by value."""
    if a is b:
        return True
    if isinstance(a, DashStandIn) or isinstance(b, DashStandIn):
        return False
    seq = (list, tuple, np.ndarray)
    if isinstance(a, seq) and isinstance(b, seq):
        if len(a) != len(b):
            return False
        try:
            fa = np.asarray(a, dtype=float)
            fb = np.asarray(b, dtype=float)
            if (np.asarray(a).dtype.kind in "fiub"
                    and np.asarray(b).dtype.kind in "fiub"):
                return bool(np.array_equal(fa, fb, equal_nan=True))
        except (TypeError, ValueError):
            pass
        return all(_dash_standin_same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(
            _dash_standin_same(a[k], b[k]) for k in a)
    num = (int, float, np.integer, np.floating)
    if isinstance(a, num) and isinstance(b, num) \
            and not isinstance(a, (bool, np.bool_)) \
            and not isinstance(b, (bool, np.bool_)):
        return float(a) == float(b) or (a != a and b != b)
    try:
        return bool(a == b)
    except (TypeError, ValueError):
        return False


def _dash_standin_models(v):
    """A value a page function returned or set, its stand-ins back as their
    models (a stand-in of no model as a dict) and its arrays as lists."""
    if isinstance(v, DashStandIn):
        m = getattr(v, "model", None)
        return m if m is not None else {
            k: _dash_standin_models(x) for k, x in v.items()}
    if isinstance(v, dict):
        return {k: _dash_standin_models(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_dash_standin_models(x) for x in v]
    if isinstance(v, np.ndarray):
        return v.tolist()
    return v


def _dash_standin_back(st, ints=()):
    """Set on stand-in *st*'s model what the page's function set on *st*:
    each property whose value it changed, when the model's value differs
    (a model is written only when its value changes).  Stand-ins go back
    as their models; a label of numbers keeps the key the model held for
    it, else takes the number, the labels in their positions' order;
    bounds go as a pair, a label text as a value; data the page wrote anew
    goes whole and a column it changed in place alone, as lists, whole
    numbers staying whole in a column of *ints* or one that held them."""
    from bokeh.core.property.vectorization import value as _bkv
    m = getattr(st, "model", None)
    if m is None or not st.deep:
        return
    for p, sent in st.sent.items():
        new = st.get(p)
        if p == "data":
            cur, new, own = m.data, new or {}, sent.sent
            if new is sent:
                # the page changed the data in place: what it changed
                changed = {c: v for c, v in new.items()
                           if v is not own.get(c) and (
                               c not in own
                               or not _dash_standin_same(v, own[c]))}
                if not changed and set(new) == set(own):
                    continue
            else:
                # the page wrote new data: the model takes it whole, a
                # column it passed on unchanged staying the model's own
                changed = {c: v for c, v in new.items()
                           if v is not own.get(c)}
            cols = {}
            for c, v in changed.items():
                vals = _dash_standin_models(v)
                was = cur.get(c)
                if isinstance(was, np.ndarray):
                    whole = c in ints or was.dtype.kind in "iu"
                else:
                    whole = c in ints or (bool(was) and all(
                        isinstance(x, (int, np.integer))
                        and not isinstance(x, (bool, np.bool_))
                        for x in was if x is not None))
                if whole:
                    vals = [int(x) if isinstance(x, float) and x.is_integer()
                            else x for x in vals]
                cols[c] = vals
            # the whole data at once, so no column is ever of another
            # length than the rest
            m.data = {c: cols[c] if c in cols else cur[c] for c in new}
            continue
        if _dash_standin_same(new, sent):
            continue
        val = _dash_standin_models(new)
        cur = getattr(m, p)
        if p == "major_label_overrides" and isinstance(val, dict):
            keys = {_dash_js_key(k): k for k in dict(cur or {})}
            out = {}
            for k, t in val.items():
                if k in keys:
                    out[keys[k]] = t
                    continue
                try:
                    out[float(k)] = t
                except ValueError:
                    out[k] = t
            if all(isinstance(k, (int, float)) and not isinstance(k, bool)
                   for k in out):
                # positions in order (a page object puts whole numbers
                # first)
                out = dict(sorted(out.items()))
            val = out
        elif p == "bounds" and isinstance(val, list):
            val = tuple(val)
        elif p == "label" and isinstance(val, dict) and "value" in val:
            if str(getattr(cur, "value", cur)) == str(val["value"]):
                continue
            val = _bkv(val["value"])
        if p in ("items", "renderers"):
            if [id(x) for x in cur or ()] != [id(x) for x in val]:
                setattr(m, p, val)
        elif not _dash_standin_same(cur, val):
            setattr(m, p, val)


def _dash_js_on_models(name, *args):
    """Call the page's function *name* on *args*, in which the build's
    Bokeh models stand (in dicts and lists, at any depth): each model goes
    as a stand-in (:func:`_dash_standin_of`), and what the function set on
    it is set on the model (:func:`_dash_standin_back`; a model is written
    only when its value changes).  So a Python name runs the page's own
    rule on the build's objects (ARCH-4 option B).  Returns the function's
    result, its stand-ins as their models."""
    made = {}
    conv = [_dash_standin_of(a, made) for a in args]
    ints = set()
    for st in made.values():
        d = st.get("data") if isinstance(st.get("data"), DashStandIn) else {}
        for c, col in (d or {}).items():
            if isinstance(col, np.ndarray):
                if col.dtype.kind in "iu" and col.size:
                    ints.add(c)
            elif isinstance(col, list) and col and all(
                    isinstance(x, (int, np.integer))
                    and not isinstance(x, (bool, np.bool_))
                    for x in col if x is not None):
                ints.add(c)
    out, _after = _dash_js_after(name, *conv, arrays="numpy")
    for st in list(made.values()):
        _dash_standin_back(st, ints)
    return _dash_standin_models(out)


def _dash_js_map(name, column, *args, arrays="list"):
    """The page's per-value function *name* applied to each value of
    *column* (with *args* after it), in one crossing: [name(v, *args) for v
    in column]."""
    text = _dash_js_run("dashjs_map", name, (column,) + args)
    return _dash_js_dec(json.loads(text, parse_int=float), arrays,
                        bufs=getattr(text, "bufs", ()))


#: How many times _dash_js_stata runs a rule with the answers Stata gave
#: for the ranges the run before asked about.
_DASH_JS_STATA_RUNS = 4


def _dash_js_stata(table, name, *args, arrays="list", also=()):
    """_dash_js for a rule that ticks an axis, with Stata's own answers:
    while it runs, the page's natscale and tsnatscale take Stata's ticks
    for a range the build holds -- a row of *table*
    (:func:`_dash_stata_tick_table`'s ``(lo, hi, n, unit, ticks)``) or the
    answer Stata gives when asked as the page is built
    (:func:`_dash_stata_oracle_kept`, which keeps it in *table* when that
    is a list) -- and their model for any other, as Python's tick funnel
    took them (WP-31 D15, WP-34 AX-3).  A range no row held is asked of
    Stata after the run, and the rule run again with the answers, until
    none is new.  A page holds no such rows: its natscale is the model.
    A date axis past Stata's dates is ticked as the build ticks it
    (:func:`_dash_off_date_answer`), asked of Python as Stata is.  An
    answer Stata gives is kept in each list of *also* too (the tables of
    a by() graph's other panels, whose common step this is)."""
    rows = []
    for r in table or ():
        try:
            rows.append([float(r[0]), float(r[1]), int(r[2]), str(r[3]),
                         [float(t) for t in r[4]]])
        except (TypeError, ValueError, IndexError, OverflowError):
            continue
    for _ in range(_DASH_JS_STATA_RUNS):
        text = _dash_js_run("dashjs_call_stata", name, args, rows)
        res = json.loads(text, parse_int=float)
        new = []
        for lo, hi, n, unit in res["a"]:
            if unit.startswith("off:"):
                # a date axis past Stata's dates: the build's own ticks
                got = _dash_off_date_answer(lo, hi, int(n), unit[4:], table)
                new.append([float(lo), float(hi), int(n), unit,
                            [float(t) for t in got or ()]])
                continue
            got = _dash_stata_oracle_kept(table, lo, hi, int(n), unit)
            for t in also or ():
                _dash_stata_oracle_kept(t, lo, hi, int(n), unit)
            if got:
                new.append([float(lo), float(hi), int(n), unit,
                            [float(t) for t in got]])
        if not new:
            break
        rows += new
    return _dash_js_dec(res["r"], arrays, bufs=getattr(text, "bufs", ()))


def _dash_js_memo(name, *args):
    """_dash_js, remembered for the process when every argument is None, a
    bool, a number, a text or a list or tuple of at most four of those (a
    pair of margins: an axis asks for the same one many times a build;
    never a column) -- the result is kept as the engine's text and read
    afresh on each use, so a caller that changes it changes nothing here;
    otherwise a plain call."""
    small = (type(None), bool, int, float, str, np.bool_, np.integer,
             np.floating)
    if not all(isinstance(a, small) or (
            isinstance(a, (list, tuple)) and len(a) <= 4
            and all(isinstance(v, small) for v in a)) for a in args):
        return _dash_js(name, *args)
    key = (name,) + tuple(
        (type(a).__name__, repr(a)) if isinstance(a, small) else
        (type(a).__name__,) + tuple((type(v).__name__, repr(v)) for v in a)
        for a in args)
    memo = _DASH_JS["memo"]
    text = memo.get(key)
    if text is None:
        text = _dash_js_run("dashjs_call", name, args)
        if len(memo) >= _DASH_JS_MEMO_MAX:
            memo.clear()
        memo[key] = text
    return _dash_js_dec(json.loads(text, parse_int=float),
                        bufs=getattr(text, "bufs", ()))

#: The largest |epoch ms| a JavaScript Date holds (``new Date(8.64e15 + 1)``
#: is an Invalid Date): years -271821 to 275760.  Below 2**53, so every
#: whole millisecond within it is exact in a double (WP-30 P1.23a).
_DASH_JS_MS_LIMIT = 8_640_000_000_000_000
# The computed types the saved page refits in JavaScript (WP-31 F1).
# The eleven estimators twoway draws (M16 complete); contour/contourline join in WP-31 B4c.
_DASH_JS_REFIT_TYPES = frozenset({
    # BEGIN table _DASH_JS_REFIT_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "lfit", "qfit", "lowess", "lfitci", "qfitci", "lpoly", "lpolyci", "mband",
    "mspline", "fpfit", "fpfitci",
    # END table _DASH_JS_REFIT_TYPES
})
#: WP-31 H1: the filter area's error line, written by the saved page's
#: dash_report_js_error when a script fails; %s is the failure's message,
#: escaped and at most 300 characters.  #5c0011 on #fde7e9 is about 10.5:1.
_DASH_JS_ERROR_HTML = (
    '<p role="status" aria-live="polite" aria-atomic="true" '
    'style="margin:0;padding:2px 6px;background:#fde7e9;color:#5c0011;'
    'font-size:12px">The filter script of this page stopped with an '
    'error: %s. Reload the page; if it recurs, rebuild the dashboard.</p>')


# WP-31 H1: a saved-page script's failure, written into the page's error
# status Div (built in Python; *d*, else the callback's own
# ``dash_error_status`` arg) as escaped text, at most 300 characters of the
# message; the caller rethrows, so the console still has it.  The HTML is a
# JS string literal (json.dumps), never JSON.parse'd.  It reads
# dash_html_escape, so it follows _DASH_FMT_JS in every script that holds
# it: _FILTER_JS (through _DASH_FILTER_MASK_JS), the brush wiring
# (_dash_js_guarded) and the window hooks (_dash_error_hooks).
_DASH_JS_ERROR_JS = """
function dash_report_js_error(e, d) {
    const _DASH_JS_ERROR_HTML = @@DASH_JS_ERROR_HTML@@;
    const div = d || ((typeof dash_error_status !== "undefined") ? dash_error_status : null);
    if (!div) return;
    let msg = "";
    try { msg = String((e && e.message) ? e.message : e); } catch (_x) { msg = "error"; }
    if (msg.length > 300) msg = msg.slice(0, 297) + "...";
    div.text = _DASH_JS_ERROR_HTML.replace("%s", function () { return dash_html_escape(msg); });
    div.visible = true;
}
""".replace("@@DASH_JS_ERROR_HTML@@", json.dumps(_DASH_JS_ERROR_HTML))


def _dash_js_guarded(body):
    """*body* inside ``try { ... } catch (e) { dash_report_js_error(e);
    throw e; }`` (WP-31 H1), after the reporter's own declarations, so a
    failure reaches the page's error status line and still the console.
    The brush wiring's scripts; _FILTER_JS is wrapped at its assembly."""
    return (_DASH_JS_REPORT_JS + "try {\n" + body
            + "\n} catch (e) { dash_report_js_error(e); throw e; }")
