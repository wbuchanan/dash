"""The drawn-model and after-move layers of the output record (L2, L3).

For one frozen entry (scripts/arch/inputs.py) this renders the saved page's
models and the served app's document from the tree at *root*, and records
their digests, the warnings each raised and, for a move entry, the served
document after the move and the saved page's models after its own filter
script ran under node.

The tree at *root* supplies dash_render.py and three test helpers that follow
the product (test/conftest.py: render_models, load_app; test/js_runner.py).
Everything else is this module's own, so the record does not depend on the
mode-parity tests it was frozen from.
"""
import json
import os
import sys
import tempfile
import traceback
import warnings

from . import inputs, normalise

_STATE = {}


def _setup(root):
    """Import the product and its helpers from *root*, once per process."""
    if _STATE.get("root") == root:
        return _STATE
    if _STATE:
        raise RuntimeError("one tree per process: %s" % _STATE["root"])
    sys.path.insert(0, os.path.join(root, "test"))
    sys.path.insert(0, root)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        import dash_render as dr
        import conftest
    _STATE.update(root=root, dr=dr, conftest=conftest,
                  tmp=tempfile.mkdtemp(prefix="dash_arch_"), n=0)
    return _STATE


def _write(st, entry, fix):
    """(spec path, data path) of *entry* written under the process's folder."""
    st["n"] += 1
    d = os.path.join(st["tmp"], "e%d" % st["n"])
    os.makedirs(d)
    spec = inputs.from_placeholders(entry["spec"], repo=st["root"], fix=fix)
    sp, dp = os.path.join(d, "spec.json"), os.path.join(d, "data.json")
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump(spec, fh)
    with open(os.path.join(fix, "data", entry["data"] + ".json"), "rb") as src, \
            open(dp, "wb") as dst:
        dst.write(src.read())
    return d, sp, dp


def _notes(caught, hide):
    return sorted(normalise.hide_paths(str(w.message), hide) for w in caught)


def _saved(st, sp, dp):
    """(renderer, notes) of the saved build, its page serialisation skipped."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = st["conftest"].render_models(st["dr"].DashRenderer(sp, dp))
    return r, caught


def _saved_roots(r):
    from bokeh.embed import json_item
    root = getattr(r, "_last_layout_root", None)
    if root is None:
        return None
    return json_item(root)["doc"]["roots"]


def _served(st, d, sp, dp):
    """(document, notes) of the generated app, drawn into a new document."""
    from bokeh.document import Document
    ap = os.path.join(d, "app.py")
    with warnings.catch_warnings(record=True) as built:
        warnings.simplefilter("always")
        st["dr"].ServerAppBuilder(sp, dp).build(ap)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mod = st["conftest"].load_app(ap, "_arch_%d" % st["n"], draw=False)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = Document()
        mod.make_document(doc)
    return doc, list(built) + list(caught)


def _doc_roots(doc):
    return doc.to_json(deferred=False)["roots"]


def _widgets_of(doc_roots):
    """The filter widgets under *doc_roots*, in layout order."""
    from bokeh.models import Widget
    out, seen = [], set()

    def visit(m):
        if isinstance(m, (list, tuple)):
            for x in m:
                if x is not None and not isinstance(x, (int, float, str)):
                    visit(x)
            return
        if m is None or id(m) in seen:
            return
        seen.add(id(m))
        if isinstance(m, Widget) and hasattr(m, "_dash_var"):
            out.append(m)
        for attr in ("children", "tabs", "child"):
            k = getattr(m, attr, None)
            if k is not None:
                visit(k)

    for root in doc_roots:
        visit(root)
    return out


def _raw_value(w, kind, want):
    """The value a move sets on *w*: a Select's and a MultiChoice's options
    are picked by their labels."""
    if kind in ("Select", "MultiChoice"):
        opts = [o if isinstance(o, (list, tuple)) else (o, o) for o in w.options]
        wanted = [want] if kind == "Select" else list(want)
        raw = [v for v, lab in opts if lab in wanted]
        if len(raw) != len(wanted):
            raise LookupError("no option labelled %r: %r" % (want, w.options))
        return raw[0] if kind == "Select" else raw
    if kind == "RangeSlider":
        return tuple(want)
    return want


def _fire(widget, value):
    """Set the widget and run the app's own change callbacks, as Bokeh would
    after a browser event."""
    widget.value = value
    for key in ("value", "value_throttled"):
        for cb in list(widget._callbacks.get(key, [])):
            cb("value", None, value)


def _guard(fn, hide):
    """fn()'s result, or {"error": ...} naming the exception it raised."""
    try:
        return fn()
    except Exception as exc:  # the record of a failure is the failure
        if os.environ.get("DASH_ARCH_TRACE"):
            traceback.print_exc()
        return {"error": "%s: %s" % (type(exc).__name__,
                                     normalise.hide_paths(str(exc), hide))}


def record_entry(entry, root, fix=inputs.FIX, dump=None):
    """The record of one entry: a dict of digests and notes.  With *dump* (a
    directory) the canonical documents are written there too."""
    st = _setup(root)
    d, sp, dp = _write(st, entry, fix)
    hide = [(d, "<run>"), (st["tmp"], "<tmp>"), (fix, "<fix>"),
            (st["root"], "<repo>"), (tempfile.gettempdir(), "<tmpdir>")]
    out = {}
    docs = {}

    def keep(name, roots):
        if roots is None:
            return {"error": "no layout root"}
        docs[name] = roots
        return normalise.doc_digests(roots)

    def saved():
        r, caught = _saved(st, sp, dp)
        roots = _saved_roots(r)
        if roots is None:
            # A layout(bs) page is markup holding several embedded
            # documents and has no one layout root: its page is recorded.
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                page = st["dr"].DashRenderer(sp, dp).render()
            roots, shell = normalise.page_parts(page)
            got = keep("saved", roots)
            got["shell"] = normalise.digest(normalise.hide_paths(shell, hide))
        else:
            got = keep("saved", roots)
        got["notes"] = _notes(caught, hide)
        return got

    def served():
        doc, caught = _served(st, d, sp, dp)
        got = keep("served", _doc_roots(doc))
        got["notes"] = _notes(caught, hide)
        return got

    out["saved"] = _guard(saved, hide)
    out["served"] = _guard(served, hide)

    if entry.get("move"):
        kind, want = entry["move"]

        def served_after():
            doc, _ = _served(st, d, sp, dp)
            ws = [w for w in _widgets_of(doc.roots) if type(w).__name__ == kind]
            if not ws:
                raise LookupError("no %s widget in the served document" % kind)
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                _fire(ws[0], _raw_value(ws[0], kind, want))
            got = keep("served_after", _doc_roots(doc))
            got["notes"] = _notes(caught, hide)
            return got

        def saved_after():
            import js_runner
            r, _ = _saved(st, sp, dp)
            pairs = [(w, cb) for w, cb in zip(r.filter_widgets, r.filter_callbacks)
                     if type(w).__name__ == kind]
            if not pairs:
                raise LookupError("no %s widget on the saved page" % kind)
            w, cb = pairs[0]
            session = js_runner.JsSession(r.filter_callbacks)
            value = _raw_value(w, kind, want)
            session.set(w, list(value) if kind == "RangeSlider" else value)
            session.run(cb)
            return keep("saved_after", _saved_roots(r))

        out["served_after"] = _guard(served_after, hide)
        if entry.get("js"):
            out["saved_after"] = _guard(saved_after, hide)

    if dump:
        os.makedirs(dump, exist_ok=True)
        stem = entry["id"].replace("/", "__").replace(" ", "_")
        for name, roots in docs.items():
            with open(os.path.join(dump, "%s.%s.json" % (stem, name)), "w",
                      encoding="utf-8") as fh:
                fh.write(normalise.dumps(normalise.canon(roots)))
            if os.environ.get("DASH_ARCH_RAW"):
                with open(os.path.join(dump, "%s.%s.raw" % (stem, name)), "w",
                          encoding="utf-8") as fh:
                    fh.write(normalise.dumps(roots))
    return out


def _work(args):
    entry, root, fix, dump = args
    return entry["id"], record_entry(entry, root, fix, dump)


def record(entries, root, fix=inputs.FIX, jobs=4, dump=None, progress=None):
    """{entry id: record} for *entries*, rendered from the tree at *root* in
    *jobs* worker processes (each imports that tree once)."""
    import multiprocessing as mp
    out = {}
    todo = [(e, root, fix, dump) for e in entries]
    if jobs <= 1:
        for a in todo:
            i, r = _work(a)
            out[i] = r
            if progress:
                progress(len(out), len(todo))
        return out
    ctx = mp.get_context("spawn")
    with ctx.Pool(jobs, maxtasksperchild=200) as pool:
        for i, r in pool.imap_unordered(_work, todo, chunksize=4):
            out[i] = r
            if progress:
                progress(len(out), len(todo))
    return out
