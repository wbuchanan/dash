"""Trial 4-T1 (.archplan/PLAN.md, ARCH-4 TR-4.2): can a rule be written once
in restricted Python and its JavaScript generated, with both languages
giving what today's two hand copies give, bit for bit?

    <python> -m scripts.arch.trial4t1.run [--out FILE]

For each pair four things are computed on the same inputs and compared in
the canonical form of test/js_twins.py:

    js-today    today's hand-written JavaScript (replayed from the script)
    js-gen      the JavaScript scripts/py2js.py writes from the source
    py-gen      the restricted source run as Python
    py-today    today's hand-written Python

The plan's test of success is js-gen == js-today and py-gen == py-today.
"""
import argparse
import json
import math
import os
import sys

from scripts import py2js
from scripts.arch import inputs, jsvec

HERE = os.path.dirname(os.path.abspath(__file__))
#: The fit pair's recorded vectors as the trial ran: fit_r mirrors that
#: JavaScript; the page's least squares has since taken the Python's rules
#: (BUGS.md, "The page's least squares kept every column of a nearly
#: collinear design"), so js-today no longer equals it.
FIT_RECORD = os.path.join(HERE, "fit_record.json")


class Lcg:
    """A fixed stream of numbers, the same in every run."""

    def __init__(self, seed):
        self.s = seed

    def next(self):
        self.s = (self.s * 6364136223846793005 + 1442695040888963407) % 2 ** 64
        return (self.s >> 11) / 2 ** 53

    def between(self, lo, hi):
        return lo + (hi - lo) * self.next()

    def whole(self, lo, hi):
        return lo + int(self.next() * (hi - lo + 1))


def generated(module, names):
    """LIB-filling JavaScript for one restricted module."""
    with open(os.path.join(HERE, module + ".py"), encoding="utf-8") as fh:
        js = py2js.translate(fh.read(), names)
    return (py2js.PRELUDE_JS + js
            + "".join("LIB[%s] = %s;\n" % (json.dumps(n), n)
                      for n in names.values())), js


def texts(args_list):
    return [json.dumps(a) for a in args_list]


def results(got):
    """Replay results as canonical values (an error or a miss stays as it
    is)."""
    import js_twins as T
    out = []
    for r in got:
        out.append(T.canon(T.decode(json.loads(r[0]))) if isinstance(r, list)
                   else ("failed", json.dumps(r)))
    return out


def tally(a, b, T):
    """(identical, differing, largest relative difference or None when two
    results differ in more than a number)."""
    same = diff = 0
    worst = 0.0
    for x, y in zip(a, b):
        if x == y:
            same += 1
            continue
        diff += 1
        d = T.distance(x, y)
        worst = None if d is None or worst is None else max(worst, d)
    return same, diff, worst


def fit_inputs(doc):
    rnd = Lcg(41)
    wls = [v["args"] for v in doc["dash_wls"]["vectors"]]
    from scripts.arch import jsdrive
    wls += [a for k, a in jsdrive.calls() if k == "dash_wls"]
    for case in range(300):
        n, k = rnd.whole(2, 30), rnd.whole(2, 3)
        scale = [1.0, 1e3, 1e6, 1.7e12][case % 4]
        X, y = [], []
        for _ in range(n):
            x = rnd.between(0, 10) * scale + (scale if case % 3 else 0)
            X.append([1, x] if k == 2 else [1, x, x * x])
            y.append(rnd.between(10, 40))
        w, wtype = None, None
        if case % 5:
            wtype = ["aw", "fw", "pw", "iw"][case % 4]
            w = [float(rnd.whole(1, 5)) if wtype == "fw" else rnd.between(0.1, 9)
                 for _ in range(n)]
        if case % 37 == 0:
            X = [[1, 2.0] for _ in range(n)]
        wls.append([X, y, w, wtype])
    solve = [v["args"] for v in doc["dash_solve"]["vectors"]]
    for case in range(200):
        k = rnd.whole(1, 4)
        A = [[rnd.between(-5, 5) for _ in range(k)] for _ in range(k)]
        if case % 17 == 0:
            A[k - 1] = list(A[0])
        solve.append([A, [rnd.between(-5, 5) for _ in range(k)]])
    norm = [v["args"] for v in doc["dash_weight_norm"]["vectors"]]
    norm += [[[0, 0, 0], "aw", 3], [[1.5, 2.5], "pw", 2], [None, "fw", 4]]
    return {"dash_wls": wls, "dash_solve": solve, "dash_weight_norm": norm}


def calendar_inputs():
    rnd = Lcg(7)
    from scripts.arch.trial4t1 import cal_r
    out = []
    for kind in ("c", "C", "d", "w", "m", "q", "h", "y", "x"):
        lo, hi = cal_r.RANGE.get(kind.lower(), [-1000, 1000])
        vals = [lo, lo - 1, lo + 1, hi, hi + 1, hi - 1, 0, 1, -1, 0.5, -0.5,
                59, 60, 365, 366, 14609, 14610, 1e300,
                {"$n": "NaN"}, {"$n": "Infinity"}, {"$n": "-Infinity"}]
        for _ in range(600):
            v = rnd.between(lo, hi)
            vals.append(math.floor(v) if rnd.next() < 0.8 else v)
        out += [[v, kind] for v in vals]
    return {"dash_fmt_calendar": out}


def cvar_cases():
    """[(dom, given cuts, nlevels, minmax, discrete)], a missing value None."""
    rnd = Lcg(1960)
    out = []
    for case in range(700):
        n = rnd.whole(0, 30)
        kind = case % 5
        dom = []
        for _ in range(n):
            if kind == 0:
                v = float(rnd.whole(1, 5))
            elif kind == 1:
                v = rnd.between(-50, 50)
            elif kind == 2:
                v = rnd.whole(0, 100) / 10
            elif kind == 3:
                v = 7.0
            else:
                v = rnd.between(1e9, 1e9 + 1)
            dom.append(None if rnd.next() < 0.12 else v)
        minmax, discrete = bool(case & 1), bool(case & 2)
        if case % 3:
            out.append((dom, None, rnd.whole(1, 9), minmax, discrete))
        else:
            pool = [x for x in dom if x is not None] or [1.0]
            given = [pool[rnd.whole(0, len(pool) - 1)] if rnd.next() < 0.5
                     else rnd.between(-60, 60) for _ in range(rnd.whole(1, 6))]
            if case % 4 == 0:
                given.append(given[0])
            out.append((dom, given, None, minmax, discrete))
    return out


_CVAR_TODAY = r"""
const CASES = JSON.parse(require("fs").readFileSync(%(path)s, "utf8"));
const pals = {};
for (let k = 0; k < 80; k++) pals[String(k)] = Array.from({length: k}, (_, i) => "c" + i);
const out = [];
for (const c of CASES) {
  const src = {data: {z: c.dom, zb: []}};
  const pl = {date: null, lines: [], dom: "source", renderer: {data_source: src},
              "var": "z", field: "zb", nlevels: c.nlevels, cuts: c.given,
              discrete: c.discrete, minmax: c.minmax, closed: false,
              fmt: "%%21x", dp: "period", vlabels: null, pals: pals,
              mapper: {factors: [], palette: []}, copies: []};
  let err = null;
  try { LIB["dash_cvar_relevel_bins"](pl, null); } catch (e) { err = String(e); }
  out.push({factors: pl.mapper.factors, binned: src.data.zb, error: err,
            hex: c.eff.map((v) => LIB["dash_fmt_text"](v, "%%21x", null, "period", null))});
}
process.stdout.write(JSON.stringify(out));
"""


def cvar_today_js(dr, cases, effs):
    """Today's dash_cvar_relevel_bins on stand-in models: per case the
    labels it gave the mapper, the label of each row, and today's own
    %%21x text of each of *effs*' cuts (an exact spelling of a double)."""
    import subprocess
    import tempfile
    lib, _ = jsvec.library(dr)
    d = tempfile.mkdtemp(prefix="dash_trial_")
    cp, sp = os.path.join(d, "cases.json"), os.path.join(d, "run.cjs")
    with open(cp, "w", encoding="utf-8") as fh:
        json.dump([{"dom": c[0], "given": c[1], "nlevels": c[2],
                    "minmax": c[3], "discrete": c[4], "eff": e}
                   for c, e in zip(cases, effs)], fh)
    with open(sp, "w", encoding="utf-8") as fh:
        fh.write('"use strict";\nconst LIB = {};\n' + lib
                 + _CVAR_TODAY % {"path": json.dumps(cp)})
    res = subprocess.run([jsvec.node(), sp], capture_output=True, text=True,
                         timeout=300)
    if res.returncode != 0:
        raise RuntimeError(res.stderr[:3000])
    return json.loads(res.stdout)


def cvar_pair(dr, T):
    """The key re-levelling pair's rows of the report."""
    import numpy as np
    from scripts.arch.trial4t1 import cvar_r
    names = {"cuts": "dash_r_cvar_cuts", "bins": "dash_r_cvar_bins"}
    lib, js = generated("cvar_r", names)
    cases = cvar_cases()
    nan = {"$n": "NaN"}
    tag = lambda dom: [nan if v is None else v for v in dom]
    num = lambda dom: [math.nan if v is None else v for v in dom]
    cut_args = [[tag(c[0]), c[1], c[2], c[3], c[4]] for c in cases]
    py_eff = [cvar_r.cuts(num(c[0]), c[1], c[2], c[3], c[4]) for c in cases]
    bin_args = [[tag(c[0]), tag(c[0]), e, c[4]] for c, e in zip(cases, py_eff)]
    py_bins = [cvar_r.bins(num(c[0]), num(c[0]), e, c[4])
               for c, e in zip(cases, py_eff)]
    gen = jsvec.replay_source(lib, {"dash_r_cvar_cuts": texts(cut_args),
                                    "dash_r_cvar_bins": texts(bin_args)})
    js_eff, js_bins = results(gen["dash_r_cvar_cuts"]), results(gen["dash_r_cvar_bins"])
    today = cvar_today_js(dr, cases, py_eff)
    # today's Python
    old_eff, old_bins = [], []
    for c, e in zip(cases, py_eff):
        dom = np.array(num(c[0]), dtype=float)
        oe = dr._dash_colorvar_cuts(dom, c[1], c[2], c[3], discrete=c[4])
        old_eff.append(T.canon(oe))
        labels, binned, _ = dr._dash_colorvar_bins(
            dom, oe, c[4], lambda v: "L%r" % float(v),
            number_text=lambda v: "L%r" % float(v))
        uniq = len(set(labels)) == len(labels)
        old_bins.append(T.canon([-1 if b is None else labels.index(b)
                                 for b in binned]) if uniq else None)
    # today's JavaScript, read back from the labels it wrote
    js_today_cuts = js_today_bins = 0
    cut_diff = bin_diff = unreadable = 0
    for c, e, b, t in zip(cases, py_eff, py_bins, today):
        f = t["factors"]
        if t["error"] or len(set(f)) != len(f) or len(set(t["hex"])) != len(t["hex"]):
            unreadable += 1
            continue
        if c[4]:
            cut_text = list(f)
        elif not f:
            cut_text = []
        else:
            cut_text = [f[0][1:]] + [x.split("\u2013")[1] for x in f[1:-1]]
        if cut_text == t["hex"]:
            js_today_cuts += 1
        else:
            cut_diff += 1
        got = [-1 if x is None else f.index(x) for x in t["binned"]]
        if got == b:
            js_today_bins += 1
        else:
            bin_diff += 1
    return [
        {"pair": "key", "function": "cuts", "inputs": len(cases),
         "js_lines": len(js.splitlines()),
         "js-gen vs js-today": (js_today_cuts, cut_diff, None),
         "unreadable": unreadable,
         "py-gen vs js-gen": tally([T.canon(e) for e in py_eff], js_eff, T),
         "py-gen vs py-today": tally([T.canon(e) for e in py_eff], old_eff, T)},
        {"pair": "key", "function": "bins", "inputs": len(cases),
         "js_lines": len(js.splitlines()),
         "js-gen vs js-today": (js_today_bins, bin_diff, None),
         "unreadable": unreadable,
         "py-gen vs js-gen": tally([T.canon(b) for b in py_bins], js_bins, T),
         "py-gen vs py-today": tally(
             [T.canon(b) for b, o in zip(py_bins, old_bins) if o is not None],
             [o for o in old_bins if o is not None], T)}]


def python_today_wls(dr, T, args):
    """Today's Python on a recorded call, cut down to what both return."""
    import numpy as np
    X, y, w, wtype = T.decode(args)
    try:
        got = dr._dash_wls(np.array(X, dtype=float).reshape(len(X), -1), y,
                           w, wtype)
    except Exception as exc:
        return ("raised", type(exc).__name__)
    return T.canon({k: got[k] for k in ("beta", "keep", "resid", "rss", "N",
                                        "df", "s2", "rank")})


def run():
    sys.path.insert(0, os.path.join(inputs.REPO, "test"))
    dr = jsvec._import(inputs.REPO)
    import js_twins as T
    from scripts.arch.trial4t1 import cal_r, fit_r
    doc = dict(jsvec.read()["functions"],
               **jsvec.read(FIT_RECORD)["functions"])
    report = []

    def pair(title, module, names, pyfuncs, vectors, py_today):
        lib, js = generated(module, names)
        today = jsvec.replay(dr, {k: texts(v) for k, v in vectors.items()})
        gen = jsvec.replay_source(lib, {k: texts(v) for k, v in vectors.items()})
        for key, args_list in vectors.items():
            a, b = results(today[key]), results(gen[key])
            native = []
            for args in args_list:
                try:
                    native.append(T.canon(pyfuncs[key](*T.decode(args))))
                except Exception as exc:
                    native.append(("raised", type(exc).__name__))
            row = {"pair": title, "function": key, "inputs": len(args_list),
                   "js_lines": len(js.splitlines()),
                   "js-gen vs js-today": tally(b, a, T),
                   "py-gen vs js-gen": tally(native, b, T)}
            if key in py_today:
                old = [py_today[key](args) for args in args_list]
                cut = native
                if key == "dash_wls":
                    cut = [({k: v[k] for k in ("beta", "keep", "resid", "rss",
                                               "N", "df", "s2", "rank")}
                            if isinstance(v, dict) else v) for v in native]
                row["py-gen vs py-today"] = tally(cut, old, T)
            report.append(row)

    def today_cal(args):
        v, kind = T.decode(args)
        return T.canon(dr._dash_fmt_calendar(v, kind))

    pair("fit", "fit_r",
         {"weight_norm": "dash_weight_norm", "solve": "dash_solve",
          "wls": "dash_wls"},
         {"dash_wls": fit_r.wls, "dash_solve": fit_r.solve,
          "dash_weight_norm": fit_r.weight_norm},
         fit_inputs(doc),
         {"dash_wls": lambda a: python_today_wls(dr, T, a)})
    pair("format", "cal_r",
         {"ymd": "dash_r_ymd", "first_weekday": "dash_r_first_weekday",
          "calendar": "dash_fmt_calendar"},
         {"dash_fmt_calendar": cal_r.calendar}, calendar_inputs(),
         {"dash_fmt_calendar": today_cal})
    report += cvar_pair(dr, T)
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    report = run()
    for row in report:
        print("%-7s %-18s %5d inputs" % (row["pair"], row["function"], row["inputs"]))
        for k in ("js-gen vs js-today", "py-gen vs js-gen", "py-gen vs py-today"):
            if k in row:
                same, diff, worst = row[k]
                print("    %-20s identical %5d, differing %4d%s" % (
                    k, same, diff, "" if not diff else
                    ", largest relative difference %s" % (
                        "not a number-only difference" if worst is None
                        else "%.2e" % worst)))
        if row.get("unreadable"):
            print("    (%d inputs where today's labels do not spell the cuts "
                  "out are left out of js-gen vs js-today)" % row["unreadable"])
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=1)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
