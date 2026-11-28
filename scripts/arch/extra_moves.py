"""Move entries added to the frozen inputs for ARCH-4 (weights).

ARCH-0's seeded-change trial found one hole (.archplan/arch0-report.md,
"The one gap"): no frozen move entry carries weights, so when callback text
is allowed to differ a change on the page script's weighted path goes
unseen.  ARCH-4 is the package that allows callback text to differ; these
entries close the hole before any JavaScript is replaced.

    <python> -m scripts.arch.extra_moves        add them to inputs.json

The first case is built for seeded change 7: under the move the kept rows'
frequency weights sum to 24, where the histogram's bar count is
trunc(sqrt(24)) = 4, and 5 if the sum is rounded up by one.
"""
import os
import sys

from . import inputs


def cases(parity):
    """[(name, spec, move)] from test_mode_parity's own builders."""
    pf, mv = parity.plot_for, parity._MOVES
    drop, rng, sld = (m[2] for m in mv)
    aw = {"weight": "aweight", "wexp": "price"}
    fw = {"weight": "fweight", "wexp": "rep"}

    def one(name, move, filt, plots=None, **kw):
        spec = parity._spec(plots, {"filter": filt}, kw.get("go"), None,
                            kw.get("kpis"), "")
        return ("arch4 weights: " + name, spec, move)

    f_drop, f_rng, f_sld = (m[1] for m in mv)
    out = [
        one("histogram [fw=rep], range to 4099-5788",
            ("RangeSlider", (4099.0, 5788.0)), f_rng, [pf("histogram", fw)]),
        one("histogram [fw=rep] frequency, dropdown", drop, f_drop,
            [pf("histogram", dict(fw, frequency="frequency"))]),
        one("histogram [fw=rep] discrete, slider", sld, f_sld,
            [pf("histogram", dict(fw, discrete="discrete"))]),
        one("kdensity [fw=rep], dropdown", drop, f_drop, [pf("kdensity", fw)]),
        one("kdensity [aw=price], range", rng, f_rng, [pf("kdensity", aw)]),
        one("lfit [aw=price], dropdown", drop, f_drop, [pf("lfit", aw)]),
        one("lfitci [fw=rep], range", rng, f_rng, [pf("lfitci", fw)]),
        one("qfitci [aw=price], range", rng, f_rng, [pf("qfitci", aw)]),
        one("fpfit [aw=price], slider", sld, f_sld, [pf("fpfit", aw)]),
        one("lpolyci gaussian degree(3) [aw=price], dropdown", drop, f_drop,
            [pf("lpolyci", dict(aw, kernel="gaussian", degree="3"))]),
        one("lowess, range", rng, f_rng, [pf("lowess")]),
        one("scatter [aw=price], dropdown", drop, f_drop, [pf("scatter", aw)]),
        one("weighted cards, range", rng, f_rng, [pf("scatter")],
            kpis=[parity._kpi(stat="mean", var="mpg", weight="aweight",
                              wexp="weight"),
                  parity._kpi(name="k2", stat="median", var="mpg",
                              weight="aweight", wexp="weight"),
                  parity._kpi(name="k3", stat="sd", var="mpg",
                              weight="fweight", wexp="rep")]),
    ]
    return out


def main():
    sys.path.insert(0, os.path.join(inputs.REPO, "test"))
    sys.path.insert(0, inputs.REPO)
    import test_mode_parity
    added = inputs.append_moves(test_mode_parity, cases(test_mode_parity))
    for i in added:
        print("added: %s" % i)
    print("%d entries added" % len(added))
    return 0


if __name__ == "__main__":
    sys.exit(main())
