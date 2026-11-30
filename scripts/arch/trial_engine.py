"""Trial 4-T3 (ARCH-4): the saved page's own function library run inside
Python by an embedded JavaScript engine (mini-racer: V8 as a Python
package), to decide option B of .archplan/arch4-trial-4T2.md.

    <python> -I scripts/arch/trial_engine.py SITE [--sizes N ...]
        [--fit-sizes N ...] [--parts load move wls fit]

SITE is a folder mini-racer was installed into (pip install --target); the
trial puts it on the path itself and changes no Python's own packages.
Inside Stata, call run() from a python: block.  It prints, and returns:

* load: the engine's first context, the library's size and load time;
* move: the time to move a column of n numbers into the engine (base64
  text, decoded by Uint8Array.fromBase64; and JSON) and back (the engine's
  own buffer; and JSON), and one call's own cost;
* wls: dash_wls and dash_fitci_se through the engine against _dash_wls and
  _dash_fitci_se on test_js_fit_refit's nine designs, and their times;
* fit: the lfit, lfitci, lowess and lpolyci branches of the page script
  through the engine, against node and against Python's draw;
* moves (asked for by name): every frozen move entry's whole filter script
  run under node and in the engine, through test/js_runner.py's JsSession
  with node's process call swapped for the engine.
"""
import argparse
import base64
import json
import os
import sys
import time
import warnings

import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(
    os.path.abspath(__file__)), "..", ".."))

#: Moves base64 text into the Float64Array global *name*; its length back.
PUT_JS = ("globalThis.__dash_put = function (name, text) {"
          " globalThis[name] = new Float64Array("
          "Uint8Array.fromBase64(text).buffer);"
          " return globalThis[name].length; };")


def setup(site, repo=REPO):
    """(MiniRacer, dash_render, jsvec), with *site*, *repo* and its tests'
    folder on the path."""
    for p in (os.path.join(repo, "test"), repo, site):
        if p not in sys.path:
            sys.path.insert(0, p)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        from py_mini_racer import MiniRacer
        import dash_render as dr
        from scripts.arch import jsvec
    return MiniRacer, dr, jsvec


def timed(fn, *args, **kw):
    """(fn's result, seconds it took)."""
    t0 = time.perf_counter()
    out = fn(*args, **kw)
    return out, time.perf_counter() - t0


def b64(values):
    """*values* as little-endian float64 bytes, in base64 text."""
    raw = np.ascontiguousarray(values, dtype="<f8").tobytes()
    return base64.b64encode(raw).decode("ascii")


def get(ctx, expr):
    """The numbers of the engine's array *expr*, through its own buffer."""
    buf = ctx.eval("Float64Array.from(%s).buffer" % expr)
    return np.frombuffer(bytes(buf), dtype="<f8")


def for_engine(harness):
    """A node harness of test/js_runner.py rewritten for the engine: its
    clock is Date.now(), its output goes to globalThis.__dash_out, and it
    runs in a function's scope, so it can run again in one context."""
    h = harness.replace("const _t0 = process.hrtime.bigint();",
                        "const _t0 = Date.now();")
    h = h.replace("const _ms = Number(process.hrtime.bigint() - _t0) / 1e6;",
                  "const _ms = Date.now() - _t0;")
    h = h.replace("process.stdout.write(", "globalThis.__dash_out = (")
    if "process." in h:
        raise ValueError("the harness uses node's process elsewhere")
    return "(function () {\n" + h + "\n})(); 0"


def rel_diff(a, b):
    """The largest difference between two lists of numbers relative to the
    larger size (absolute below 1e-300); 0 when both are missing at the
    same places; inf when the lengths differ or only one is missing."""
    a = np.asarray([np.nan if v is None else v for v in np.ravel(a)], float)
    b = np.asarray([np.nan if v is None else v for v in np.ravel(b)], float)
    if a.shape != b.shape:
        return float("inf")
    na, nb = np.isnan(a), np.isnan(b)
    if (na != nb).any():
        return float("inf")
    a, b = a[~na], b[~nb]
    if not a.size:
        return 0.0
    scale = np.maximum(np.maximum(np.abs(a), np.abs(b)), 1e-300)
    return float(np.max(np.abs(a - b) / scale))


def designs():
    """test_js_fit_refit's nine least-squares designs: (name, x, y, w, wt)."""
    mpg = [22.0, 17.0, 22.0, 20.0, 15.0, 18.0, 26.0, 20.0]
    w = [3.0, 3.0, 4.0, 2.0, 5.0, 3.0, 4.0, 1.0]
    one = np.arange(1.0, 9.0)
    return [
        ("unweighted", one, mpg, None, None),
        ("aw", one, mpg, w, "aw"),
        ("fw", one, mpg, w, "fw"),
        ("pw", one, mpg, w, "pw"),
        ("constant x", np.full(8, 2.0), mpg, None, None),
        ("two values 1 3", np.array([1.0, 3.0] * 4), mpg, None, None),
        ("two values -1 2", np.array([-1.0, 2.0] * 4), mpg, None, None),
        ("1e7 offset", 1e7 + one, mpg, None, None),
        ("5-minute tc", 1.3e12 + 300000.0 * np.arange(8.0), mpg, w, "aw"),
    ]


def lfit_design(x, xg):
    """The lfit design and its grid's, centred as test_js_fit_refit's."""
    mu = float(np.mean(x))
    return (np.column_stack([np.ones_like(x), x - mu]),
            np.column_stack([np.ones_like(xg), xg - mu]))


_WLS_JS = ("(function (X, y, w, wt, Xg) { const f = LIB.dash_wls(X, y, w, wt);"
           " if (f === null) return null;"
           " return {beta: f.beta, df: f.df, s2: f.s2,"
           " stdp: LIB.dash_fitci_se(Xg, f, 'stdp'),"
           " stdf: LIB.dash_fitci_se(Xg, f, 'stdf')}; })")


def part_load(MiniRacer, dr, jsvec):
    """(context, library index, facts) with the page's library loaded."""
    ctx, t_ctx = timed(MiniRacer)
    lib, index = jsvec.library(dr)
    _, t_lib = timed(ctx.eval, "const LIB = {};\n" + lib + "\n" + PUT_JS)
    facts = {"v8": ctx.v8_version, "context_ms": 1e3 * t_ctx,
             "library_kb": len(lib.encode("utf-8")) / 1024.0,
             "library_ms": 1e3 * t_lib, "functions": len(index),
             "has_wls": "dash_wls" in index}
    print("load: V8 %(v8)s; context %(context_ms).1f ms; library %(library_kb).0f"
          " KB, %(functions)d functions, loaded in %(library_ms).1f ms" % facts)
    return ctx, index, facts


def part_move(ctx, sizes, rng):
    """Seconds to move n numbers in and out, each way, and one call's cost."""
    rows = []
    for n in sizes:
        col = rng.normal(3000.0, 700.0, n)
        text, t_enc = timed(b64, col)
        got_n, t_in = timed(ctx.call, "__dash_put", "__col", text)
        back, t_out = timed(get, ctx, "__col")
        jtext, t_jenc = timed(json.dumps, col.tolist())
        _, t_jin = timed(ctx.eval, "globalThis.__colj = " + jtext + "; 0")
        jback, t_jout = timed(ctx.execute, "Array.from(__colj)")
        row = {"n": n, "b64_in_s": t_enc + t_in, "buffer_out_s": t_out,
               "json_in_s": t_jenc + t_jin, "json_out_s": t_jout,
               "same": bool(got_n == n and np.array_equal(back, col)
                            and jback == col.tolist())}
        rows.append(row)
        print("move: %(n)9d numbers  in %(b64_in_s).4f s (base64) %(json_in_s).4f s"
              " (JSON)  out %(buffer_out_s).4f s (buffer) %(json_out_s).4f s (JSON)"
              "  unchanged: %(same)s" % row)
    k = 2000
    _, t_eval = timed(lambda: [ctx.eval("1") for _ in range(k)])
    _, t_call = timed(lambda: [ctx.call("LIB.dash_natscale", 0, 100, 5)
                               for _ in range(k)])
    calls = {"eval_us": 1e6 * t_eval / k, "call_us": 1e6 * t_call / k}
    print("move: one eval %(eval_us).1f us; one call of dash_natscale with"
          " JSON in and out %(call_us).1f us" % calls)
    return rows, calls


def part_wls(ctx, dr, sizes, rng):
    """dash_wls and dash_fitci_se through the engine against the Python on
    the nine designs (lfit and qfit each), then their times on n rows."""
    cases = []
    for name, x, y, w, wt in designs():
        x = np.asarray(x, dtype=float)
        xg = np.linspace(x.min(), x.max(), 7)
        for kind in ("lfit", "qfit"):
            X, Xg = (lfit_design(x, xg) if kind == "lfit"
                     else dr._qfit_design(x, xg))
            fit = dr._dash_wls(X, np.asarray(y), None if w is None
                               else np.asarray(w), wt)
            got = ctx.call(_WLS_JS, X.tolist(), list(y), w, wt, Xg.tolist())
            want = {"beta": fit["beta"], "s2": fit["s2"],
                    "stdp": dr._dash_fitci_se(Xg, fit, "stdp"),
                    "stdf": dr._dash_fitci_se(Xg, fit, "stdf")}
            worst = max(rel_diff(got[k], want[k]) for k in want)
            cases.append({"case": "%s %s" % (name, kind), "rel": worst,
                          "df_same": got["df"] == fit["df"]})
    worst = max(c["rel"] for c in cases)
    print("wls: %d designs; largest relative difference %.2g; df the same in"
          " all: %s" % (len(cases), worst, all(c["df_same"] for c in cases)))
    times = []
    for n in sizes:
        x = rng.normal(3000.0, 700.0, n)
        y = 40.0 - 0.006 * x + rng.normal(0.0, 3.0, n)
        X, _ = lfit_design(x, x[:2])
        fit, t_py = timed(dr._dash_wls, X, y, None, None)

        def engine():
            ctx.call("__dash_put", "__x", b64(x))
            ctx.call("__dash_put", "__y", b64(y))
            return ctx.execute(
                "(function () { let mu = 0; for (const v of __x) mu += v;"
                " mu /= __x.length;"
                " const X = Array.from(__x, (v) => [1, v - mu]);"
                " const f = LIB.dash_wls(X, Array.from(__y), null, null);"
                " return f.beta; })()")
        beta, t_js = timed(engine)
        row = {"n": n, "python_s": t_py, "engine_s": t_js,
               "rel": rel_diff(beta, fit["beta"])}
        times.append(row)
        print("wls: %(n)9d rows  Python %(python_s).4f s  engine %(engine_s).4f s"
              " (moving the columns in included)  beta relative difference"
              " %(rel).2g" % row)
    return cases, times


def part_fit(ctx, sizes, rng, with_node=True):
    """Four fit branches of the page script through the engine, against
    node (the same script; with *with_node*) and against Python's draw."""
    import pandas as pd
    import js_runner
    import test_js_fit_refit as t
    rows = []
    for n in sizes:
        x = np.sort(rng.normal(3000.0, 700.0, n))
        y = 30.0 - 0.004 * x + rng.normal(0.0, 3.0, n)
        df = pd.DataFrame({"x": x, "y": y})
        for ptype in ("lfit", "lfitci", "lowess", "lpolyci"):
            if ptype == "lowess" and n > 10000:
                continue
            r, t_py = timed(t._map, ptype, df, {})
            rr = r[0] if isinstance(r, (list, tuple)) else r
            ac = rr._dash_agg_config
            xs, ys, ws = t._rows(df, {})
            roles = ptype == "lpolyci"
            harness = (js_runner._fit_harness(ac, xs, ys, ws) if not roles
                       else _roles_harness(js_runner, ac, xs, ys, ws))
            _, t_js = timed(ctx.eval, for_engine(harness))
            got = json.loads(ctx.eval("globalThis.__dash_out"))
            node = (None if not with_node
                    else js_runner.run_fit_js_block(ac, xs, ys, ws)
                    if not roles
                    else js_runner.run_fit_js_block_roles(ac, xs, ys, ws))
            line = got["line"] if roles else got
            py = rr.data_source.data
            cols = [c for c in line if c in py]
            rel = max(rel_diff(line[c], list(py[c])) for c in cols)
            row = {"type": ptype, "n": n, "python_s": t_py, "engine_s": t_js,
                   "same_as_node": got == node if with_node else "not run",
                   "columns": len(cols),
                   "rel_python": rel}
            rows.append(row)
            print("fit: %(type)-8s %(n)7d rows  Python %(python_s).3f s  engine"
                  " %(engine_s).3f s  same as node: %(same_as_node)s  against"
                  " Python's draw (%(columns)d columns): %(rel_python).2g" % row)
    return rows


def _roles_harness(js_runner, ac, xs, ys, ws):
    """run_fit_js_block_roles' harness text: the function writes it and
    runs node at once, so its text is taken by running it with run_js
    swapped for a recorder."""
    seen = {}
    real = js_runner.run_js
    js_runner.run_js = lambda text, *a, **k: seen.setdefault("t", text) and {}
    try:
        js_runner.run_fit_js_block_roles(ac, xs, ys, ws)
    finally:
        js_runner.run_js = real
    return seen["t"]


class _Ran:
    """What subprocess.run returns, for the engine's run of a node file."""

    def __init__(self, returncode, stdout, stderr):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


#: node's `process' as the move harness (test/js_runner.py, RUNNER) uses it.
_PROCESS_JS = ("const process = {exitCode: 0,"
               " stdout: {write: (s) => { globalThis.__dash_out = s; }},"
               " stderr: {write: (s) => { globalThis.__dash_err = s; }}};\n")


def engine_run(ctx):
    """A stand-in for subprocess.run that runs the move harness's node file
    in the engine's context *ctx*: its output, error text and exit code
    as node would give them."""
    def run(argv, **_kw):
        with open(argv[-1], encoding="utf-8") as fh:
            src = fh.read()
        ctx.eval("globalThis.__dash_out = ''; globalThis.__dash_err = '';"
                 " globalThis.__dash_rc = 0; 0")
        try:
            ctx.eval("(function () {\n" + _PROCESS_JS + src
                     + "\nglobalThis.__dash_rc = process.exitCode;\n})(); 0")
        except Exception as exc:  # noqa: BLE001 - node would exit 1
            return _Ran(1, "", str(exc))
        return _Ran(ctx.eval("globalThis.__dash_rc"),
                    ctx.eval("globalThis.__dash_out"),
                    ctx.eval("globalThis.__dash_err"))
    return run


_ENGINE = {}


def _move_entry(args):
    """(entry id, result): one move entry's filter script run under node
    and in the engine on the same models, their outputs compared."""
    entry, site, repo, fix = args
    MiniRacer, _dr, _jsvec = setup(site, repo)
    from scripts.arch import model
    st = model._setup(repo)
    import js_runner
    _d, sp, dp = model._write(st, entry, fix)
    kind, want = entry["move"]
    try:
        r, _ = model._saved(st, sp, dp)
    except Exception as exc:  # noqa: BLE001 - a build that fails is a result
        return entry["id"], {"result": "build failed", "why": str(exc)[:200]}
    pairs = [(w, cb) for w, cb in zip(r.filter_widgets, r.filter_callbacks)
             if type(w).__name__ == kind]
    if not pairs:
        return entry["id"], {"result": "no widget"}
    w, cb = pairs[0]
    value = model._raw_value(w, kind, want)
    session = js_runner.JsSession(r.filter_callbacks)
    session.set(w, list(value) if kind == "RangeSlider" else value)
    node_out, t_node = timed(session.run, cb, commit=False)
    ctx = _ENGINE.get("ctx") or _ENGINE.setdefault("ctx", MiniRacer())
    real = js_runner.subprocess.run
    js_runner.subprocess.run = engine_run(ctx)
    try:
        eng_out, t_eng = timed(session.run, cb, commit=False)
    except AssertionError as exc:
        return entry["id"], {"result": "engine failed", "why": str(exc)[:300]}
    finally:
        js_runner.subprocess.run = real
    return entry["id"], {"result": "same" if eng_out == node_out else "differs",
                         "node_s": t_node, "engine_s": t_eng}


def part_moves(site, repo=REPO, jobs=4, only=None):
    """Every frozen move entry's filter script (the record's move, not the
    starting value) run under node and in the engine: how many give the
    same output, and the two times."""
    import multiprocessing as mp
    sys.path.insert(0, repo)
    from scripts.arch import inputs
    entries = [e for e in inputs.load() if e.get("move") and e.get("js")]
    if only:
        entries = [e for e in entries if any(o in e["id"] for o in only)]
    todo = [(e, site, repo, inputs.FIX) for e in entries]
    if jobs <= 1:
        out = dict(_move_entry(a) for a in todo)
    else:
        out = {}
        with mp.get_context("spawn").Pool(jobs, maxtasksperchild=50) as pool:
            for i, res in pool.imap_unordered(_move_entry, todo, chunksize=2):
                out[i] = res
    tally = {}
    for v in out.values():
        tally[v["result"]] = tally.get(v["result"], 0) + 1
    ran = [v for v in out.values() if "engine_s" in v]
    if ran:
        node_s = sorted(v["node_s"] for v in ran)
        eng_s = sorted(v["engine_s"] for v in ran)
        print("moves: %d entries %s; median run node %.3f s, engine %.3f s;"
              " slowest node %.3f s, engine %.3f s"
              % (len(out), tally, node_s[len(node_s) // 2],
                 eng_s[len(eng_s) // 2], node_s[-1], eng_s[-1]))
    return out


def run(site, repo=REPO, sizes=(10000, 100000, 1000000),
        fit_sizes=(10000, 100000), parts=("load", "move", "wls", "fit"),
        seed=11, with_node=True, jobs=4):
    """Every part asked for, in order; {part: its results}."""
    MiniRacer, dr, jsvec = setup(site, repo)
    rng = np.random.default_rng(seed)
    out = {}
    ctx, _index, out["load"] = part_load(MiniRacer, dr, jsvec)
    if "move" in parts:
        out["move"] = part_move(ctx, sizes, rng)
    if "wls" in parts:
        out["wls"] = part_wls(ctx, dr, sizes, rng)
    if "fit" in parts:
        out["fit"] = part_fit(ctx, fit_sizes, rng, with_node)
    if "moves" in parts:
        out["moves"] = part_moves(site, repo, jobs)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("site")
    ap.add_argument("--sizes", type=int, nargs="+",
                    default=[10000, 100000, 1000000])
    ap.add_argument("--fit-sizes", type=int, nargs="+", default=[10000, 100000])
    ap.add_argument("--parts", nargs="+", default=["load", "move", "wls", "fit"])
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    run(a.site, REPO, a.sizes, a.fit_sizes, a.parts, jobs=a.jobs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
