"""Canonical forms and digests for the output record (.archplan/PLAN.md 3.1).

Every function here is pure: text or plain data in, text or plain data out.
Nothing is masked beyond what each docstring names.
"""
import base64
import gzip
import hashlib
import json
import re

#: What a masked callback body is written as (ARCH-4's comparison).
CODE = "<code>"

_UUID_RE = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_JSON_SCRIPT_RE = re.compile(
    r'(<script type="application/json"[^>]*>)(.*?)(</script>)', re.S)
#: A layout(bs) page holds each document in a script's own string.
_JS_DOCS_RE = re.compile(r"(const docs_json = ')((?:[^'\\\n]|\\.)*)(';)")
_BOKEH_ID_RE = re.compile(r"\bp\d{4,}\b")
#: A Content-Security-Policy script hash: it is taken over a script that
#: holds the page's ids, so it differs whenever they do.
_CSP_HASH_RE = re.compile(r"'sha(?:256|384|512)-[A-Za-z0-9+/=]+'")


def gunzip(v):
    """A gzipped base64 array buffer as its raw bytes' hex; anything else
    unchanged.  The gzip header follows the zlib build, not the model."""
    if isinstance(v, str) and v.startswith("H4sI"):
        try:
            return gzip.decompress(base64.b64decode(v)).hex()
        except (OSError, ValueError):
            return v
    return v


#: (model type, attribute) whose list holds models in an order that follows
#: nothing the page shows: the order differs from one run to the next (it
#: follows the addresses Python gave the models).  Such a list is compared
#: as a bag.  Each entry was found by rendering the same input twice
#: (.archplan/arch0-report.md) and is listed there with its reason.
UNORDERED = {
    # One tool of each panel of a by() graph, gathered under one button.
    ("ToolProxy", "tools"),
    # The columns of a served link() group's shared source: which column
    # comes first differs from run to run (the names pass through a set).
    ("ColumnDataSource", "data"),
}

#: The width-scale callback (dash_render._DASH_WIDTH_SCALE_JS) is known by
#: its argument names; these three of its arguments are lists its script
#: only loops over, built from a set of models, so their order differs from
#: run to run too.
_WIDTH_SCALE_ARGS = {"anchor", "entries", "plots", "nominal", "unit"}
_WIDTH_SCALE_BAGS = ("entries", "plots", "follows")

_LABEL = 16
_ROUNDS = 12


def _h(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:_LABEL]


def flatten(roots, mask_code=False):
    """(roots, models): *roots* with every model replaced by {"@": id}, and
    {id: (type name, attributes)} of every model, its nested models
    replaced the same way; gzipped buffers unpacked and, with *mask_code*,
    callback bodies replaced by CODE."""
    models = {}
    ids = set()

    def collect(o):
        if isinstance(o, dict):
            if isinstance(o.get("id"), str):
                ids.add(o["id"])
            for v in o.values():
                collect(v)
        elif isinstance(o, (list, tuple)):
            for v in o:
                collect(v)
    collect(roots)

    def strip(o, key=None):
        if isinstance(o, dict):
            i = o.get("id")
            if isinstance(i, str) and o.get("type") == "object":
                if i not in models:
                    models[i] = None
                    models[i] = (o.get("name"), strip(o.get("attributes") or {}))
                return {"@": i}
            if isinstance(i, str) and len(o) == 1:
                return {"@": i}
            if o.get("type") == "set" and isinstance(o.get("entries"), list):
                return {"type": "set",
                        "entries": sorted((strip(v) for v in o["entries"]), key=dumps)}
            return {k: strip(v, k) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [strip(v) for v in o]
        if isinstance(o, str):
            if o in ids:
                return {"@": o}  # an id held as a plain value
            if mask_code and key == "code":
                return CODE
            return gunzip(o)
        return o
    return strip(roots), models


def _proxied_kind(ref, models):
    """The type of tool a ToolProxy reference gathers, or None."""
    m = models.get(ref.get("@")) if isinstance(ref, dict) else None
    if not m or m[0] != "ToolProxy":
        return None
    inner = (m[1].get("tools") or [None])[0]
    im = models.get(inner.get("@")) if isinstance(inner, dict) else None
    return im[0] if im else None


def _toolbar_tools(raw, labels, models):
    """A toolbar's tools as labels, in order, except that neighbouring
    proxies of one type of tool (a by() graph's two hover groups) are
    sorted among themselves: which of them comes first differs from run to
    run."""
    out, i = [], 0
    while i < len(raw):
        k = _proxied_kind(raw[i], models)
        j = i + 1
        while k is not None and j < len(raw) and _proxied_kind(raw[j], models) == k:
            j += 1
        run = [_sub(v, labels) for v in raw[i:j]]
        out += sorted(run, key=dumps) if k is not None else run
        i = j
    return out


def _sub(o, labels, kind=None, unordered=None, models=None):
    """*o* with every {"@": id} replaced by the model's label; a list named
    in *unordered* for a model of type *kind* is sorted."""
    if isinstance(o, dict):
        if len(o) == 1 and "@" in o:
            return "@" + labels.get(o["@"], "?")
        out = {}
        for k, v in o.items():
            if kind == "Toolbar" and k == "tools" and unordered and models \
                    and isinstance(v, list):
                out[k] = _toolbar_tools(v, labels, models)
                continue
            w = _sub(v, labels)
            if kind is not None and unordered and (kind, k) in unordered \
                    and isinstance(w, list):
                w = sorted(w, key=dumps)
            if kind == "CustomJS" and k == "args" and unordered:
                w = _width_scale_bags(w)
            if kind == "ColumnDataSource" and k == "data" and unordered \
                    and ("ColumnDataSource", "data") in unordered \
                    and isinstance(w, dict) and isinstance(w.get("entries"), list):
                w = dict(w, entries=sorted(w["entries"], key=dumps))
            out[k] = w
        return out
    if isinstance(o, list):
        return [_sub(v, labels) for v in o]
    return o


def _width_scale_bags(args):
    """A width-scale callback's arguments with its three loop-only lists
    sorted; any other callback's arguments unchanged."""
    if not (isinstance(args, dict) and isinstance(args.get("entries"), list)):
        return args
    pairs = [e for e in args["entries"] if isinstance(e, list) and len(e) == 2]
    if len(pairs) != len(args["entries"]) or \
            not _WIDTH_SCALE_ARGS <= {e[0] for e in pairs}:
        return args
    return dict(args, entries=[
        [k, sorted(v, key=dumps)] if k in _WIDTH_SCALE_BAGS and isinstance(v, list)
        else [k, v] for k, v in pairs])


def canon(roots, mask_code=False, unordered=None):
    """The canonical form of a Bokeh document's serialised roots:
    {"roots": [...], "models": [[label, type, attributes], ...]}.

    A model's label is a hash of its type and its attributes, a model it
    refers to counted by that model's label (refined until the labels stop
    separating models).  The label stands for the model wherever the
    document refers to it, and the models are listed in label order.  So
    the form does not depend on the ids Bokeh handed out, on which
    reference happened to carry a model's definition, or on the order of a
    list named in *unordered* (default UNORDERED).  Two documents have the
    same form exactly when they hold the same models, with the same
    properties, referring to each other the same way."""
    if unordered is None:
        unordered = UNORDERED
    stripped, models = flatten(roots, mask_code)
    labels = {i: _h(m[0] or "") for i, m in models.items()}
    distinct = len(set(labels.values()))
    for _ in range(_ROUNDS):
        labels = {i: _h((m[0] or "") + dumps(_sub(m[1], labels, m[0], unordered, models)))
                  for i, m in models.items()}
        n = len(set(labels.values()))
        if n == distinct:
            break
        distinct = n
    rows = sorted(([labels[i], m[0], _sub(m[1], labels, m[0], unordered, models)]
                   for i, m in models.items()), key=lambda r: (r[0], dumps(r[2])))
    return {"roots": _sub(stripped, labels), "models": rows}


def dumps(obj):
    """The one text form a digest is taken of."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, allow_nan=True)


def digest(obj):
    """sha256 of *obj*'s canonical text (*obj* a string is taken as is)."""
    text = obj if isinstance(obj, str) else dumps(obj)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def doc_digests(roots):
    """{"full": ..., "nocode": ...} for a document's serialised roots."""
    return {"full": digest(canon(roots)),
            "nocode": digest(canon(roots, mask_code=True))}


def page_parts(html):
    """(roots, shell) of a saved page: the roots of every Bokeh document the
    page embeds, in page order, and the page's remaining markup with each
    embedded document replaced by a marker, uuids replaced by <uuid>,
    Bokeh's model ids by <id> and each Content-Security-Policy script hash
    by a marker."""
    roots = []

    def take(m):
        try:
            docs = json.loads(m.group(2))
        except ValueError:
            return m.group(0)
        if not isinstance(docs, dict):
            return m.group(0)
        for d in docs.values():
            if isinstance(d, dict) and "roots" in d:
                roots.append(d["roots"])
        return m.group(1) + "<docs>" + m.group(3)

    def take_js(m):
        import ast
        try:
            docs = json.loads(ast.literal_eval("'" + m.group(2) + "'"))
        except (ValueError, SyntaxError):
            return m.group(0)
        if not isinstance(docs, dict):
            return m.group(0)
        for d in docs.values():
            if isinstance(d, dict) and "roots" in d:
                roots.append(d["roots"])
        return m.group(1) + "<docs>" + m.group(3)

    shell = _JSON_SCRIPT_RE.sub(take, html)
    shell = _JS_DOCS_RE.sub(take_js, shell)
    shell = _UUID_RE.sub("<uuid>", shell)
    shell = _BOKEH_ID_RE.sub("<id>", shell)
    shell = _CSP_HASH_RE.sub("'sha-<hash>'", shell)
    return roots, shell


def page_digests(html):
    """The digests of a saved page: its documents (full and with callback
    bodies masked) and its shell."""
    roots, shell = page_parts(html)
    out = doc_digests(roots)
    out["shell"] = digest(shell)
    return out


def hide_paths(text, pairs):
    """*text* with each (path, word) of *pairs* replaced, longest path
    first, so a record holds no machine path."""
    for path, word in sorted(pairs, key=lambda p: -len(p[0])):
        if path:
            text = text.replace(path, word)
    return text


def _is_label(v):
    return isinstance(v, str) and v.startswith("@") and len(v) == _LABEL + 1


def _value_diff(a, b, path, out, limit):
    if len(out) >= limit:
        return
    if _is_label(a) and _is_label(b):
        return  # a model referred to differs; that model is reported itself
    if type(a) is not type(b):
        out.append("%s: %s -> %s" % (path, _short(a), _short(b)))
    elif isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append("%s.%s: (absent) -> %s" % (path, k, _short(b[k])))
            elif k not in b:
                out.append("%s.%s: %s -> (absent)" % (path, k, _short(a[k])))
            else:
                _value_diff(a[k], b[k], "%s.%s" % (path, k), out, limit)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append("%s: %d items -> %d items" % (path, len(a), len(b)))
        elif sorted(map(dumps, a)) == sorted(map(dumps, b)) and a != b:
            out.append("%s: the same %d items in another order" % (path, len(a)))
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                _value_diff(x, y, "%s[%d]" % (path, i), out, limit)
    elif a != b and not (a != a and b != b):
        out.append("%s: %s -> %s" % (path, _short(a), _short(b)))


def diff(a, b, limit=40):
    """Up to *limit* lines naming where two canonical documents differ: the
    models only one holds, by type, and, pairing those of one type in
    order, the properties whose own values differ (a property that differs
    only in which model it refers to is left to that model's own line)."""
    from collections import Counter
    ca = Counter(r[0] for r in a["models"])
    cb = Counter(r[0] for r in b["models"])
    only_a, only_b = {}, {}
    for r in a["models"]:
        if ca[r[0]] > cb.get(r[0], 0):
            only_a.setdefault(r[1], []).append(r)
    for r in b["models"]:
        if cb[r[0]] > ca.get(r[0], 0):
            only_b.setdefault(r[1], []).append(r)
    out = []
    for kind in sorted(set(only_a) | set(only_b), key=str):
        xs, ys = only_a.get(kind, []), only_b.get(kind, [])
        if len(xs) != len(ys):
            out.append("%s: %d differing models -> %d" % (kind, len(xs), len(ys)))
        for x, y in zip(xs, ys):
            _value_diff(x[2], y[2], str(kind), out, limit)
        if len(out) >= limit:
            break
    if not out and a.get("roots") != b.get("roots"):
        out.append("roots: the same models under different roots")
    return out[:limit]


def _short(v, n=120):
    s = v if isinstance(v, str) else dumps(v)
    return s if len(s) <= n else s[:n] + "... (%d chars)" % len(s)
