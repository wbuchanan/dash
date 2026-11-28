"""The page-script function layer of the output record (ARCH-4 task 1).

The saved page's script is JavaScript held in string constants of
dash_render.py (`_FILTER_JS' and the blocks it is built from).  This module
records, for each `function dash_<name>(' in them, inputs and the outputs
today's text gives, so that the text can be replaced (ARCH-4) and shown to
return the same values:

    capture   run the page's own filter script for the frozen move entries
              (scripts/arch/inputs.py) under node, each function wrapped so
              that its arguments, its result and its arguments afterwards
              are written down; keep a fixed few per function
    replay    call each function alone, from a library cut out of the
              script's text, on the recorded arguments
    check     replay the tree's functions and compare with the baseline
              (scripts/arch/baseline/jsvec.json), bit for bit
    add       record the functions the baseline does not hold (a generated
              function that replaced a hand-written one), leaving every
              record it holds as it is; refused while a held record does
              not replay

A value is written as JSON with tags for what JSON cannot hold: {"$n": "NaN"
| "Infinity" | "-Infinity" | "-0"}, {"$u": 1} (undefined), {"$t": [type,
values]} (a typed array) and {"$o": [[key, value], ...]} (an object, its
keys in order).  A call whose arguments hold anything else (a function, a
Bokeh model's stand-in) is not recorded: such a function is exercised by the
after-move record (L3) instead.

    python -m scripts.arch.jsvec record [--jobs N]
    python -m scripts.arch.jsvec add [--jobs N]
    python -m scripts.arch.jsvec check [--root DIR]
    python -m scripts.arch.jsvec show
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import warnings

from . import inputs

BASELINE = os.path.join(inputs.FIX, "jsvec.json")

#: Vectors kept per function, and the longest argument and result texts.
KEEP = 8
MAX_ARGS = 6000
MAX_RET = 20000

_HEADER = re.compile(r"function (dash_\w+)\s*\(([^)]*)\)\s*\{")
_LEAD = re.compile(r"^(\s*(//[^\n]*\n|/\*.*?\*/))*\s*", re.S)
#: A statement that ends at its closing brace, and what continues one.
_BLOCK = re.compile(r"(function\s+\w+|if\b|for\b|while\b|switch\b|do\b|try\b|\{)")
_JOIN = re.compile(r"\s*(else|catch|finally)\b")
_PRE = set("(,=:[!&|?{};+-*%<>~^\n")
_PRE_WORDS = ("return", "typeof", "case", "in", "of")


# ---------------------------------------------------------------------------
# Reading JavaScript text
# ---------------------------------------------------------------------------

def skip(src, i):
    """The index after the string, template, comment or regular expression
    that starts at *i*; *i* itself when none starts there."""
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
                j = match(src, j + 1)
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
        if prev in _PRE or (word and word.group(1) in _PRE_WORDS):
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


def match(src, i):
    """The index after the bracket that closes the one at *i*."""
    depth = 0
    while True:
        j = skip(src, i)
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


def bare(chunk):
    """*chunk* without the comments and blank space before it."""
    return _LEAD.sub("", chunk)


def top_level(src):
    """The statements of *src* at its own level, in order: a function
    declaration ends at its closing brace, anything else at its `;'."""
    out, i, start, n = [], 0, 0, len(src)
    while i < n:
        j = skip(src, i)
        if j != i:
            i = j
            continue
        c = src[i]
        if c in "({[":
            i = match(src, i)
            head = bare(src[start:i])
            if c == "{" and _BLOCK.match(head) and not _JOIN.match(src[i:]) \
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
    return [o for o in out if bare(o)]


def function_text(src, m):
    """The whole declaration whose header *m* (a _HEADER match) found."""
    return src[m.start():match(src, m.end() - 1)]


def key_of(name, text, shared):
    """A function's key: its name, with the digest of its text when the
    name is declared with more than one text (*shared*)."""
    if name not in shared:
        return name
    return "%s#%s" % (name, hashlib.sha1(text.encode()).hexdigest()[:8])


# ---------------------------------------------------------------------------
# The script's blocks, and a library cut from them
# ---------------------------------------------------------------------------

def blocks(dr):
    """{constant name: text} of the JavaScript blocks of *dr* that are not
    part of another block: the filter script whole, and the blocks no part
    of it holds."""
    every = {k: v for k, v in vars(dr).items()
             if k.startswith("_") and k.endswith("_JS") and isinstance(v, str)
             and _HEADER.search(v)}
    out = {}
    for k in sorted(every, key=lambda k: (-len(every[k]), k)):
        if not any(every[k] in v for v in out.values()):
            out[k] = every[k]
    return out


def declared(text):
    """{name: set of declaration texts} over every `function dash_x(' in
    *text*, nested ones too."""
    out = {}
    for m in _HEADER.finditer(text):
        out.setdefault(m.group(1), set()).add(function_text(text, m))
    return out


def shared_names(blks):
    """The names declared with more than one text across *blks*."""
    seen = {}
    for text in blks.values():
        for name, texts in declared(text).items():
            seen.setdefault(name, set()).update(texts)
    return {n for n, t in seen.items() if len(t) > 1}


_CONST = re.compile(r"(var|const|let)\s+([A-Za-z_]\w*)\s*=\s*(.)", re.S)


def _is_table(chunk):
    """Whether *chunk* declares a constant table: an upper-case name set to
    a literal."""
    m = _CONST.match(bare(chunk))
    return bool(m) and m.group(2) == m.group(2).upper() \
        and m.group(3) in "[{(/\"'-0123456789"


def _scope(text, shared, index):
    """JavaScript for one scope of the library: the scope's function
    declarations and constant tables, each function put in LIB under its
    key, a `try {' block's own declarations in a nested block."""
    lines, names = [], []
    for chunk in top_level(text):
        head = bare(chunk)
        if head.startswith("function"):
            m = _HEADER.match(head)
            if not m:
                continue
            key = key_of(m.group(1), function_text(head, m), shared)
            index[key] = [p.strip() for p in m.group(2).split(",") if p.strip()]
            lines.append(head)
            names.append((key, m.group(1)))
        elif _is_table(chunk):
            lines.append(head)
        elif re.match(r"try\s*\{", head):
            j = head.index("{")
            inner = head[j + 1:match(head, j) - 1]
            lines.append("{\n" + _scope(inner, shared, index) + "\n}")
    for key, name in names:
        lines.append("LIB[%s] = %s;" % (json.dumps(key), name))
    return "\n".join(lines)


def library(dr):
    """(JavaScript that fills `LIB' with every function that can be called
    alone, {key: parameter names})."""
    blks = blocks(dr)
    shared = shared_names(blks)
    index, parts = {}, []
    for name in sorted(blks):
        parts.append("// %s\n(function () {\n%s\n})();"
                     % (name, _scope(blks[name], shared, index)))
    return "\n".join(parts), index


def all_functions(dr):
    """{key: {"blocks": [constant names]}} for every declaration, nested
    ones included."""
    blks = blocks(dr)
    shared = shared_names(blks)
    out = {}
    for bname, text in blks.items():
        for name, texts in declared(text).items():
            for t in texts:
                out.setdefault(key_of(name, t, shared),
                               {"blocks": []})["blocks"].append(bname)
    for v in out.values():
        v["blocks"].sort()
    return out


# ---------------------------------------------------------------------------
# Values in and out of node
# ---------------------------------------------------------------------------

_CODEC = r"""
function __enc(v, st) {
  if (++st.n > 4000) throw new Error("too large");
  if (v === null || typeof v === "string" || typeof v === "boolean") return v;
  if (v === undefined) return {"$u": 1};
  if (typeof v === "number") {
    if (Number.isNaN(v)) return {"$n": "NaN"};
    if (v === Infinity) return {"$n": "Infinity"};
    if (v === -Infinity) return {"$n": "-Infinity"};
    if (Object.is(v, -0)) return {"$n": "-0"};
    return v;
  }
  if (Array.isArray(v)) {
    const out = new Array(v.length);
    for (let i = 0; i < v.length; i++) out[i] = __enc(v[i], st);
    return out;
  }
  if (ArrayBuffer.isView(v) && !(v instanceof DataView))
    return {"$t": [v.constructor.name, Array.from(v, (x) => __enc(x, st))]};
  if (typeof v === "object") {
    const p = Object.getPrototypeOf(v);
    if (p !== Object.prototype && p !== null) throw new Error("not plain");
    return {"$o": Object.keys(v).map((k) => [k, __enc(v[k], st)])};
  }
  throw new Error("not a value");
}
function __text(v) { return JSON.stringify(__enc(v, {n: 0})); }
function __dec(v) {
  if (v === null || typeof v !== "object") return v;
  if (Array.isArray(v)) return v.map(__dec);
  if ("$u" in v) return undefined;
  if ("$n" in v) return {"NaN": NaN, "Infinity": Infinity,
                         "-Infinity": -Infinity, "-0": -0}[v["$n"]];
  if ("$t" in v) return new globalThis[v["$t"][0]](v["$t"][1].map(__dec));
  const o = {};
  for (const [k, x] of v["$o"])
    Object.defineProperty(o, k, {value: __dec(x), writable: true,
                                 enumerable: true, configurable: true});
  return o;
}
"""

_RECORDER = _CODEC + r"""
const __REC = {};
function __rec(key, fn, self, args) {
  let slot = __REC[key];
  if (!slot) slot = __REC[key] = {n: 0, calls: 0, v: {}};
  slot.calls++;
  if (slot.n >= %(cap)d) return fn.apply(self, args);
  let a = null;
  try { a = __text(Array.from(args)); } catch (e) { a = null; }
  if (a !== null && (a.length > %(max_args)d || a in slot.v)) a = null;
  const r = fn.apply(self, args);
  if (a !== null) {
    try {
      const o = __text(r);
      if (o.length <= %(max_ret)d) {
        const b = __text(Array.from(args));
        slot.v[a] = b === a ? [o] : [o, b];
        slot.n++;
      }
    } catch (e) {}
  }
  return r;
}
process.on("exit", () => {
  const out = {};
  for (const k of Object.keys(__REC))
    out[k] = {calls: __REC[k].calls, v: __REC[k].v};
  process.mainModule.require("fs").writeFileSync(%(path)s, JSON.stringify(out));
});
"""


def instrument(code, shared, path, cap=400):
    """*code* with every `function dash_x(...) {' made a recorder around
    the function's own body, and the recorder's text in front.  The vectors
    are written to *path* when node exits."""
    out, last = [], 0
    for m in _HEADER.finditer(code):
        key = key_of(m.group(1), function_text(code, m), shared)
        out.append(code[last:m.start()])
        out.append("function %s() { return __rec(%s, %s__o, this, arguments); }\n"
                   "function %s__o(%s) {"
                   % (m.group(1), json.dumps(key), m.group(1), m.group(1),
                      m.group(2)))
        last = m.end()
    out.append(code[last:])
    head = _RECORDER % {"cap": cap, "max_args": MAX_ARGS, "max_ret": MAX_RET,
                        "path": json.dumps(path)}
    return head + "".join(out)


_REPLAY = _CODEC + r"""
const LIB = {};
%(library)s
const VEC = JSON.parse(require("fs").readFileSync(%(path)s, "utf8"));
const out = {};
for (const key of Object.keys(VEC)) {
  out[key] = VEC[key].map((a) => {
    if (!(key in LIB)) return {missing: 1};
    const args = __dec(JSON.parse(a));
    const was = __text(args);
    try {
      const r = __text(LIB[key].apply(undefined, args));
      const b = __text(args);
      return b === was ? [r] : [r, b];
    } catch (e) { return {error: String(e)}; }
  });
}
process.stdout.write(JSON.stringify(out));
"""


def node():
    path = os.environ.get("DASH_NODE") or __import__("shutil").which("node")
    if not path:
        raise RuntimeError("node was not found (set DASH_NODE)")
    return path


def replay(dr, vectors):
    """{key: [result per argument text]} of the tree's functions called
    alone on *vectors* ({key: [argument text, ...]}).  A result is [return
    text] or [return text, arguments afterwards], {"error": ...} when the
    call threw, {"missing": 1} when the library holds no such function."""
    return replay_source(library(dr)[0], vectors)


def replay_source(lib, vectors):
    """replay() over *lib*, JavaScript that fills `LIB' itself: the way a
    generated function is called on a recorded function's vectors."""
    d = tempfile.mkdtemp(prefix="dash_jsvec_")
    vp, sp = os.path.join(d, "vec.json"), os.path.join(d, "replay.cjs")
    with open(vp, "w", encoding="utf-8") as fh:
        json.dump(vectors, fh)
    with open(sp, "w", encoding="utf-8") as fh:
        fh.write('"use strict";\n' + _REPLAY % {"library": lib,
                                               "path": json.dumps(vp)})
    try:
        res = subprocess.run([node(), sp], capture_output=True, text=True,
                             timeout=600)
        if res.returncode != 0:
            raise RuntimeError(res.stderr[:3000])
        return json.loads(res.stdout)
    finally:
        for p in (vp, sp):
            os.unlink(p)
        os.rmdir(d)


# ---------------------------------------------------------------------------
# Capture
# ---------------------------------------------------------------------------

def _import(root):
    sys.path.insert(0, os.path.join(root, "test"))
    sys.path.insert(0, root)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        import dash_render as dr
    return dr


def _capture_entry(args):
    """What one move entry's script run gives: {key: {"calls": n, "v":
    {argument text: [result, ...]}}}."""
    entry, root, fix = args
    from . import model
    st = model._setup(root)
    d, sp, dp = model._write(st, entry, fix)
    import js_runner
    kind, want = entry["move"]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r, _ = model._saved(st, sp, dp)
    pairs = [(w, cb) for w, cb in zip(r.filter_widgets, r.filter_callbacks)
             if type(w).__name__ == kind]
    if not pairs:
        return entry["id"], {}
    w, cb = pairs[0]
    shared = shared_names(blocks(st["dr"]))
    out = os.path.join(d, "vectors.json")
    session = js_runner.JsSession(r.filter_callbacks)
    value = model._raw_value(w, kind, want)
    session.set(w, list(value) if kind == "RangeSlider" else value)
    try:
        session.run_code(instrument(cb.code, shared, out), cb.args,
                         commit=False)
    except AssertionError:
        pass
    if not os.path.exists(out):
        return entry["id"], {}
    with open(out, encoding="utf-8") as fh:
        return entry["id"], json.load(fh)


def capture(root, entries, jobs=6, fix=inputs.FIX, progress=None):
    """({key: {argument text: [result, ...]}} over *entries*, every distinct
    recorded call; {key: number of calls})."""
    import multiprocessing as mp
    merged, calls = {}, {}
    todo = [(e, root, fix) for e in entries if e.get("move") and e.get("js")]
    ctx = mp.get_context("spawn")
    with ctx.Pool(jobs, maxtasksperchild=100) as pool:
        for n, (_, got) in enumerate(pool.imap_unordered(_capture_entry, todo,
                                                         chunksize=2), 1):
            for key, one in got.items():
                merged.setdefault(key, {}).update(one["v"])
                calls[key] = calls.get(key, 0) + one["calls"]
            if progress:
                progress(n, len(todo))
    return merged, calls


_DRIVE = r"""
const LIB = {};
%(library)s
for (const [key, a] of JSON.parse(require("fs").readFileSync(%(calls)s, "utf8"))) {
  try { LIB[key].apply(undefined, __dec(a)); } catch (e) {}
}
"""


def drive(dr, calls):
    """What the hand-written *calls* ([(key, [arguments])], see
    scripts/arch/jsdrive.py) record, each run through the recorder in a
    copy of the library: (vectors, call counts) as capture gives them."""
    lib, _ = library(dr)
    shared = shared_names(blocks(dr))
    d = tempfile.mkdtemp(prefix="dash_jsdrive_")
    cp, vp, sp = (os.path.join(d, n) for n in ("calls.json", "vec.json", "drive.cjs"))
    with open(cp, "w", encoding="utf-8") as fh:
        json.dump(calls, fh)
    body = _DRIVE % {"library": lib, "calls": json.dumps(cp)}
    with open(sp, "w", encoding="utf-8") as fh:
        fh.write('"use strict";\n' + instrument(body, shared, vp, cap=100000))
    try:
        res = subprocess.run([node(), sp], capture_output=True, text=True,
                             timeout=600)
        if res.returncode != 0:
            raise RuntimeError(res.stderr[:3000])
        with open(vp, encoding="utf-8") as fh:
            got = json.load(fh)
    finally:
        for p in (cp, vp, sp):
            if os.path.exists(p):
                os.unlink(p)
        os.rmdir(d)
    return ({k: v["v"] for k, v in got.items()},
            {k: v["calls"] for k, v in got.items()})


def choose(calls, keep=KEEP):
    """The *keep* argument texts of *calls* with the smallest digests: a
    fixed choice that does not depend on the order the entries ran in."""
    return sorted(calls, key=lambda a: hashlib.sha1(a.encode()).hexdigest())[:keep]


def build(dr, captured, extra=None, calls=None):
    """The baseline document: for every function its blocks, parameters and
    kind, and for those that can be called alone the vectors that replay.

    kind: "vectors" (called alone, vectors kept); "state" (recorded in a
    run, but alone it does not give the run's results: it reads the
    callback's own variables); "models" (called in a run, never with plain
    values alone: its arguments hold models or functions, and the after-move
    record is its proof); "uncalled" (no move entry's run reaches it);
    "nested" (declared inside another function).  *extra* ({key: [argument text]}) adds hand-written inputs.
    """
    lib_index = library(dr)[1]
    funcs = all_functions(dr)
    asked = {}
    for key in funcs:
        texts = list((extra or {}).get(key, []))
        texts += [a for a in choose(captured.get(key, {}), keep=4 * KEEP)
                  if a not in texts]
        if texts and key in lib_index:
            asked[key] = texts
    got = replay(dr, asked) if asked else {}
    out = {}
    for key in sorted(funcs):
        rec = dict(funcs[key], params=lib_index.get(key))
        hand = set((extra or {}).get(key, []))
        vecs = []
        for a, r in zip(asked.get(key, []), got.get(key, [])):
            if not isinstance(r, list):
                continue
            was = captured.get(key, {}).get(a)
            if a in hand or was == r:
                vecs.append({"args": json.loads(a), "ret": json.loads(r[0]),
                             **({"after": json.loads(r[1])} if len(r) > 1 else {}),
                             **({"hand": True} if a in hand and was is None else {})})
        kept = [v for v in vecs if v.get("hand")]
        kept += [v for v in vecs if not v.get("hand")][:KEEP]
        if key not in lib_index:
            rec["kind"] = "nested"
        elif kept:
            rec["kind"] = "vectors"
            rec["vectors"] = kept
        elif captured.get(key):
            rec["kind"] = "state"
        elif (calls or {}).get(key):
            rec["kind"] = "models"
        else:
            rec["kind"] = "uncalled"
        out[key] = rec
    return {"functions": out}


def vectors_of(doc):
    """{key: [argument text]} of a baseline document."""
    return {k: [json.dumps(v["args"]) for v in f["vectors"]]
            for k, f in doc["functions"].items() if f.get("vectors")}


def compare(doc, dr):
    """The differences between the baseline *doc* and the tree's functions:
    a list of lines, empty when every vector gives the recorded result."""
    asked = vectors_of(doc)
    got = replay(dr, asked)
    out = []
    for key in sorted(asked):
        for v, r in zip(doc["functions"][key]["vectors"], got.get(key, [])):
            if not isinstance(r, list):
                out.append("%s: %s" % (key, json.dumps(r)))
                continue
            want = [json.dumps(v["ret"])] + \
                ([json.dumps(v["after"])] if "after" in v else [])
            have = [json.dumps(json.loads(x)) for x in r]
            if want != have:
                out.append("%s(%s): recorded %s, now %s"
                           % (key, json.dumps(v["args"])[:120], want[0][:160],
                              have[0][:160]))
    now = set(all_functions(dr))
    for key in sorted(set(doc["functions"]) - now):
        out.append("%s: recorded, no longer in the script" % key)
    for key in sorted(now - set(doc["functions"])):
        out.append("%s: in the script, not recorded" % key)
    return out


def merge(old, new, diff):
    """The baseline *old* with the functions only *new* holds added, the
    ones the script no longer has taken out, and a function *old* holds
    without vectors given the vectors *new* has for it.  *diff* is compare(old, tree):
    any line that is not an added or a removed function means a held
    record no longer replays, and nothing is merged (ValueError)."""
    gone = {d.split(": ")[0] for d in diff
            if d.endswith("recorded, no longer in the script")}
    bad = [d for d in diff if not d.endswith("in the script, not recorded")
           and not d.endswith("recorded, no longer in the script")
           and not (d.endswith(': {"missing": 1}')
                    and d[:-len(': {"missing": 1}')] in gone)]
    if bad:
        raise ValueError("held records do not replay: %s" % "; ".join(bad[:5]))
    out = {k: f for k, f in old["functions"].items() if k in new["functions"]}
    for k, f in new["functions"].items():
        # a function held without vectors takes the vectors a new run gives
        if k not in out or (f.get("vectors") and not out[k].get("vectors")):
            out[k] = f
    return {"functions": out}


def carry(old, new, dr):
    """*new* with the held vectors of a function whose key changed.  A name
    declared with more than one text is keyed by its text's digest, so
    editing one of the texts gives it a new key.  Where exactly one key of
    a name left the script and exactly one arrived, the held vectors are
    replayed under the new key and, when every one gives its recorded
    result, kept there; otherwise *new* is returned as it is for that
    name.  ({functions}, [(old key, new key)] carried)."""
    of, nf = old["functions"], dict(new["functions"])
    moved = []
    names = {k.split("#")[0] for k in of if "#" in k}
    for name in sorted(names):
        left = [k for k in of if k.split("#")[0] == name and k not in nf]
        came = [k for k in nf if k.split("#")[0] == name and k not in of]
        if len(left) != 1 or len(came) != 1 or not of[left[0]].get("vectors"):
            continue
        held = of[left[0]]["vectors"]
        got = replay(dr, {came[0]: [json.dumps(v["args"]) for v in held]})[came[0]]
        same = all(isinstance(r, list) and json.loads(r[0]) == v["ret"]
                   and (json.loads(r[1]) if len(r) > 1 else None) == v.get("after")
                   for r, v in zip(got, held))
        if same:
            nf[came[0]] = dict(nf[came[0]], kind="vectors", vectors=held)
            moved.append((left[0], came[0]))
    return {"functions": nf}, moved


def read(path=BASELINE):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def write(doc, path=BASELINE):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=0, sort_keys=True, ensure_ascii=True)
        fh.write("\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("record", "add", "check", "show"))
    ap.add_argument("--root", default=inputs.REPO)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--extra", help="a JSON file of hand-written inputs")
    a = ap.parse_args(argv)
    if a.what == "show":
        doc = read()
        kinds = {}
        for k, f in doc["functions"].items():
            kinds.setdefault(f["kind"], []).append(k)
        for kind in sorted(kinds):
            print("%-9s %d" % (kind, len(kinds[kind])))
        print("vectors   %d" % sum(len(f.get("vectors", []))
                                   for f in doc["functions"].values()))
        return 0
    dr = _import(a.root)
    if a.what == "check":
        diff = compare(read(), dr)
        for line in diff[:60]:
            print(line)
        print("jsvec: %s" % ("identical" if not diff
                             else "%d differences" % len(diff)))
        return 1 if diff else 0
    with open(inputs.INPUTS, encoding="utf-8") as fh:
        entries = json.load(fh)["entries"]
    extra = None
    if a.extra:
        with open(a.extra, encoding="utf-8") as fh:
            extra = {k: [json.dumps(x) for x in v]
                     for k, v in json.load(fh).items()}

    def progress(n, total):
        if n % 25 == 0 or n == total:
            print("  %d/%d entries" % (n, total), flush=True)

    captured, calls = capture(a.root, entries, a.jobs, progress=progress)
    from . import jsdrive
    driven, dcalls = drive(dr, jsdrive.calls())
    for key, one in driven.items():
        captured.setdefault(key, {}).update(one)
        calls[key] = calls.get(key, 0) + dcalls[key]
    doc = build(dr, captured, extra, calls)
    if a.what == "add":
        old = read()
        doc, moved = carry(old, doc, dr)
        for was, now in moved:
            print("held vectors of %s kept under %s" % (was, now))
        doc = merge(old, doc, compare(old, dr))
    write(doc)
    return main(["show"])


if __name__ == "__main__":
    sys.exit(main())
