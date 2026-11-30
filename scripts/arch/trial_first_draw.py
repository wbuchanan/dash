"""Trial 4-T2 (ARCH-4): can the saved page's own script compute the page's
first draw?

Today Python computes every drawn value when it builds a page, and the
page's script computes them again after each filter move.  If the script
could also compute the first draw, the Python copies of those rules would
have no job left on a saved page.  This trial asks the script to do it:
for each frozen move entry (scripts/arch/inputs.py), it builds the saved
page's models, runs the page's own filter script with the filter left at
its starting value (all rows kept), and compares every model afterwards
with what Python drew, callback text aside.  What the script does not
write stays as Python drew it, so the trial shows that wherever the script
writes, it writes what Python drew (.archplan/arch4-trial-4T2.md).

    <python> -m scripts.arch.trial_first_draw [--jobs N] [--out FILE]
        [--only TEXT ...]

An entry is "identical" when every model is unchanged byte for byte;
"same values" when only the writing differs (a binary array against a
list of the same numbers, a missing number written None by Python and NaN
by the script, 3 against 3.0, a map's keys set in another order); "near"
when numbers also differ, each by at most 1e-9 of its size; else
"differs", with the model types and properties that changed.
"""
import argparse
import base64
import collections
import json
import sys

from . import inputs, model, normalise


def _decode(o):
    """*o* with a binary array as the list of its numbers and the script's
    written-out NaN or Infinity as a float."""
    if isinstance(o, dict):
        arr = o.get("array")
        if o.get("type") == "ndarray" and isinstance(arr, dict) \
                and arr.get("type") == "bytes":
            import numpy as np
            dt = np.dtype(o.get("dtype", "float64")).newbyteorder(
                "<" if o.get("order", "little") == "little" else ">")
            # The record holds a gzipped buffer as its bytes' hex
            # (normalise.gunzip), any other as Bokeh's base64; hex is two
            # characters a byte, which base64 never is.
            data = arr["data"]
            count = 1
            for k in o.get("shape") or [len(data) // (2 * dt.itemsize)]:
                count *= int(k)
            raw = (bytes.fromhex(data) if len(data) == 2 * count * dt.itemsize
                   else base64.b64decode(data))
            return np.frombuffer(raw, dtype=dt).tolist()
        if o.get("type") == "number" and isinstance(o.get("value"), str):
            return float(o["value"])
        if o.get("type") == "map" and isinstance(o.get("entries"), list):
            # A map's entries in key order: the order they were set in
            # does not change what is drawn.
            return {"type": "map", "entries": sorted(
                ([_decode(k), _decode(v)] for k, v in o["entries"]),
                key=lambda kv: json.dumps(kv[0], sort_keys=True))}
        return {k: _decode(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_decode(v) for v in o]
    return o


def _missing(v):
    """A missing number: None (Python's) or NaN (the script's)."""
    return v is None or (isinstance(v, float) and v != v)


def _close(a, b, tol=1e-9):
    """True when *a* and *b* differ only in numbers, each within *tol* of
    its size (0: the same numbers), a missing number written either way."""
    if _missing(a) and _missing(b):
        return True
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if a == b:
            return True
        return abs(a - b) <= tol * max(abs(a), abs(b))
    if type(a) is not type(b):
        return False
    if isinstance(a, list):
        return len(a) == len(b) and all(_close(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, dict):
        return set(a) == set(b) and all(_close(a[k], b[k], tol) for k in a)
    return a == b


def _entry(args):
    """(entry id, result) of one move entry: the saved build's models
    against the same models after the page's own filter script has run
    with the filter at its starting value."""
    entry, root, fix = args
    st = model._setup(root)
    import js_runner
    d, sp, dp = model._write(st, entry, fix)
    kind, _want = entry["move"]
    try:
        r, _ = model._saved(st, sp, dp)
    except Exception as exc:  # noqa: BLE001 - a build that fails is a result
        return entry["id"], {"result": "build failed", "why": str(exc)[:200]}
    pairs = [(w, cb) for w, cb in zip(r.filter_widgets, r.filter_callbacks)
             if type(w).__name__ == kind]
    if not pairs:
        return entry["id"], {"result": "no widget"}
    w, cb = pairs[0]
    _, before = normalise.flatten(model._saved_roots(r), mask_code=True)
    before = {k: normalise.dumps(v) for k, v in before.items()}
    session = js_runner.JsSession(r.filter_callbacks)
    session.set(w, list(w.value) if kind == "RangeSlider" else w.value)
    try:
        session.run(cb)
    except AssertionError as exc:
        return entry["id"], {"result": "script failed", "why": str(exc)[:300]}
    _, after = normalise.flatten(model._saved_roots(r), mask_code=True)
    changed = []
    worst = 0  # 0 identical, 1 same values, 2 near, 3 differs
    for mid, text in before.items():
        new = normalise.dumps(after.get(mid))
        if new == text:
            continue
        a, b = json.loads(text), json.loads(new) if mid in after else None
        typ = a[0] if a else "?"
        attrs = a[1] if a else {}
        battrs = b[1] if b else {}
        for k in sorted(set(attrs) | set(battrs)):
            if normalise.dumps(attrs.get(k)) == normalise.dumps(battrs.get(k)):
                continue
            x, y = _decode(attrs.get(k)), _decode(battrs.get(k))
            how = 1 if _close(x, y, 0.0) else 2 if _close(x, y) else 3
            worst = max(worst, how)
            if how == 3:
                changed.append([typ, k, _where(x, y)])
    result = ["identical", "same values", "near", "differs"][worst]
    out = {"result": result}
    if changed:
        out["changed"] = changed
    return entry["id"], out


def _where(x, y):
    """Where two differing values part: the first differing column or key,
    and a short view of the two."""
    if isinstance(x, dict) and isinstance(y, dict):
        if x.get("type") == "map" and y.get("type") == "map":
            xa = dict((k, v) for k, v in x.get("entries", []))
            ya = dict((k, v) for k, v in y.get("entries", []))
            for k in sorted(set(xa) | set(ya), key=str):
                if not _close(xa.get(k), ya.get(k)):
                    return "column %s: %s" % (k, _pair(xa.get(k), ya.get(k)))
        for k in sorted(set(x) | set(y), key=str):
            if not _close(x.get(k), y.get(k)):
                return "%s: %s" % (k, _pair(x.get(k), y.get(k)))
    return _pair(x, y)


def _pair(x, y):
    """A short view of two values that differ."""
    def short(v):
        if isinstance(v, list):
            return "list of %d %s" % (len(v), json.dumps(v[:3])[:80])
        return json.dumps(v)[:80]
    return "python %s / script %s" % (short(x), short(y))


def run(root, jobs=4, fix=inputs.FIX, only=None):
    """{entry id: result} of every move entry that runs the page script
    (or those whose id holds a text of *only*), *jobs* processes at once;
    one job runs them in this process."""
    import multiprocessing as mp
    entries = [e for e in inputs.load() if e.get("move") and e.get("js")]
    if only:
        entries = [e for e in entries if any(o in e["id"] for o in only)]
    todo = [(e, root, fix) for e in entries]
    if jobs <= 1:
        return dict(_entry(a) for a in todo)
    out = {}
    ctx = mp.get_context("spawn")
    with ctx.Pool(jobs, maxtasksperchild=50) as pool:
        for i, res in pool.imap_unordered(_entry, todo, chunksize=2):
            out[i] = res
    return out


def summary(out):
    """(count of each result, count of entries per (model type, property)
    among those that differ)."""
    tally = collections.Counter(v["result"] for v in out.values())
    what = collections.Counter()
    for v in out.values():
        if v["result"] == "differs":
            for typ, attr in {(c[0], c[1]) for c in v["changed"]}:
                what[(typ, attr)] += 1
    return tally, what


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--out")
    ap.add_argument("--only", action="append")
    a = ap.parse_args(argv)
    out = run(inputs.REPO, a.jobs, only=a.only)
    tally, what = summary(out)
    print("entries: %d" % len(out))
    for k, n in tally.most_common():
        print("  %-14s %d" % (k, n))
    print("what changes where the script's first draw differs (entries):")
    for (typ, attr), n in what.most_common(25):
        print("  %4d  %s.%s" % (n, typ, attr))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
