"""The number-format trial (ARCH-4): rules that build and read text.

    <python> -m scripts.arch.trial4t1.run_fmt

Part 1: four functions of the format writer's text layer, each run four
ways on the same inputs (today's JavaScript, the generated JavaScript, the
one source as Python, today's Python), as scripts/arch/trial4t1/run.py does
for trial 4-T1.

Part 2: the digits.  The exact decimal expansion of a double written in the
restricted form (digits_r.py), checked against decimal.Decimal and timed
against it.
"""
import decimal
import os
import sys
import time

from scripts.arch import inputs, jsvec
from scripts.arch.trial4t1 import digits_r, fmt_r
from scripts.arch.trial4t1.run import Lcg, generated, results, tally, texts

# The four were converted on 28nov2026 (formats.text): "today's" copies are
# now the product's one definition and its generated script, which this
# trial's own source and translation are still compared with.
NAMES = {"group_thousands": "dash_r_group_thousands",
         "swap_decimal_comma": "dash_r_swap_decimal_comma",
         "sci_decimals": "dash_r_sci_decimals",
         "tokenize_picture": "dash_r_tokenize_picture"}
TODAY_PY = {"dash_r_group_thousands": "_dash_r_group_thousands",
            "dash_r_swap_decimal_comma": "_dash_r_swap_decimal_comma",
            "dash_r_sci_decimals": "_dash_r_sci_decimals",
            "dash_r_tokenize_picture": "_dash_r_tokenize_picture"}


def text_inputs():
    rnd = Lcg(2811)
    digits = ["", "0", "12", "123", "1234", "123456", "1234567", "9" * 30]
    for _ in range(3000):
        digits.append("".join(str(rnd.whole(0, 9)) for _ in range(rnd.whole(0, 25))))
    swaps = ["", "1,234.5", "...", ",,,", "1.5e+10", "no marks", "-0,5"]
    for _ in range(3000):
        swaps.append("".join("0123456789.,-e+ "[rnd.whole(0, 15)]
                             for _ in range(rnd.whole(0, 20))))
    sci = [[w, e, d, s] for w in range(1, 25) for e in (2, 3)
           for d in range(0, 20) for s in (True, False)]
    pieces = fmt_r.CODES + ["!", "_", "+", " ", "-", "/", ":", ",", ".", "x",
                            "!q", "!h", "D", "d", "C", "Y", "N", "s", "S", "é"]
    pics = ["", "DDmonCCYY", "CCYY!mnn", "Dayname,_Month_dd,_CCYY", "!", "!!",
            "HH:MM:SS.sss", "hh:MM_am", "CCYY-NN-DD!THH:MM:SS", "+DD+", "a.m.A.M."]
    for _ in range(4000):
        pics.append("".join(pieces[rnd.whole(0, len(pieces) - 1)]
                            for _ in range(rnd.whole(0, 9))))
    return {"dash_r_group_thousands": [[d] for d in digits],
            "dash_r_swap_decimal_comma": [[s] for s in swaps],
            "dash_r_sci_decimals": sci,
            "dash_r_tokenize_picture": [[p] for p in pics]}


def text_layer(dr, T):
    lib, js = generated("fmt_r", NAMES)
    vec = text_inputs()
    today = jsvec.replay(dr, {k: texts(v) for k, v in vec.items()})
    gen = jsvec.replay_source(lib, {k: texts(v) for k, v in vec.items()})
    own = {NAMES[n]: getattr(fmt_r, n) for n in NAMES}
    rows = []
    for key, cases in vec.items():
        a, b = results(today[key]), results(gen[key])
        native = [T.canon(own[key](*c)) for c in cases]
        old = [T.canon(getattr(dr, TODAY_PY[key])(*c)) for c in cases]
        rows.append({"function": key, "inputs": len(cases),
                     "js-gen vs js-today": tally(b, a, T),
                     "py-gen vs js-gen": tally(native, b, T),
                     "py-gen vs py-today": tally(native, old, T)})
    return rows, len(js.splitlines())


def digit_values():
    rnd = Lcg(99)
    vals = [0.0, 0.5, 1.0, 0.1, 1234.5678, 16777217.0, 1e-7, 123456789012.0,
            4099.0, 22.5, 3.14159, 1e15, 5e-324, 2.5e-10]
    for i in range(2000):
        k = i % 4
        vals.append([rnd.between(0, 100), rnd.between(0, 1e6),
                     float(rnd.whole(0, 20000)), rnd.between(0, 1)][k])
    return vals


def digits(repeat=3):
    vals = digit_values()
    wrong = 0
    for a in vals:
        ip, fp = digits_r.exact_digits(a)
        got = "".join(map(str, ip)) + ("." + "".join(map(str, fp)) if fp else "")
        if decimal.Decimal(got) != decimal.Decimal(a):
            wrong += 1
    typical = [v for v in vals if v >= 1e-3]
    best_r = best_d = None
    for _ in range(repeat):
        t0 = time.perf_counter()
        for a in typical:
            digits_r.exact_digits(a)
        t1 = time.perf_counter()
        for a in typical:
            format(decimal.Decimal(a), "f")
        t2 = time.perf_counter()
        best_r = min(best_r or 9e9, t1 - t0)
        best_d = min(best_d or 9e9, t2 - t1)
    return {"values": len(vals), "wrong": wrong, "timed": len(typical),
            "restricted_us": 1e6 * best_r / len(typical),
            "decimal_us": 1e6 * best_d / len(typical)}


def main(argv=None):
    sys.path.insert(0, os.path.join(inputs.REPO, "test"))
    dr = jsvec._import(inputs.REPO)
    import js_twins as T
    rows, js_lines = text_layer(dr, T)
    print("Part 1: the text layer (%d lines of generated JavaScript)" % js_lines)
    for row in rows:
        print("  %-30s %5d inputs" % (row["function"], row["inputs"]))
        for k in ("js-gen vs js-today", "py-gen vs js-gen", "py-gen vs py-today"):
            same, diff, _ = row[k]
            print("      %-20s identical %5d, differing %d" % (k, same, diff))
    d = digits()
    print("Part 2: the digits")
    print("  exact expansion in the restricted form against Decimal: "
          "%d values, %d wrong" % (d["values"], d["wrong"]))
    print("  time per value over %d ordinary values: restricted form %.1f "
          "microseconds, Decimal %.2f (%.0f times slower)"
          % (d["timed"], d["restricted_us"], d["decimal_us"],
             d["restricted_us"] / d["decimal_us"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
