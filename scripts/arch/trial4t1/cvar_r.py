"""Trial 4-T1, pair 3 (key re-levelling): the numeric core of
dash_cvar_relevel_bins in the restricted form of scripts/py2js.py: the
effective cuts over the kept values, and the bin a value falls in.  Today's
Python holds these as _dash_colorvar_cuts and _dash_colorvar_bins; today's
JavaScript has them inline in a 213-line function that also writes the
models, which stays outside the restricted form."""
import math

from scripts.py2js import div


def cuts(dom, given, nlevels, minmax, discrete):
    """The cut list over *dom* (NaN for a missing value): colorlevels(#)'s
    equally spaced cuts (*nlevels*), or colorcuts()'s (*given*) at or above
    the minimum, with the minimum and maximum under colorvarminmax; sorted,
    each value once, except over a single value."""
    lo = math.inf
    hi = -math.inf
    nfin = 0
    for v in dom:
        if not math.isnan(v):
            nfin += 1
            if v < lo:
                lo = v
            if v > hi:
                hi = v
    eff = []
    if nfin == 0:
        return eff
    cnt = 0
    if nlevels is not None:
        cnt = nlevels
        if discrete is True:
            cnt += 1
    if cnt != 0 and hi == lo:
        for i in range(1, cnt):
            eff.append(lo)
        if minmax is True:
            eff.append(lo)
            eff.append(hi)
        return eff
    if cnt != 0:
        step = div(hi - lo, cnt)
        for i in range(1, cnt):
            eff.append(i * step + lo)
    elif given is not None:
        for c in given:
            if c >= lo:
                seen = False
                for e in eff:
                    if e == c:
                        seen = True
                if seen is False:
                    eff.append(c)
        if len(eff) == 0:
            eff.append(lo)
    if minmax is True:
        eff.append(lo)
        eff.append(hi)
    out = []
    for c in eff:
        seen = False
        for e in out:
            if e == c:
                seen = True
        if seen is True:
            continue
        out.append(c)
        j = len(out) - 1
        while j > 0 and out[j - 1] > out[j]:
            t = out[j]
            out[j] = out[j - 1]
            out[j - 1] = t
            j -= 1
    return out


def bins(rows, dom, eff, discrete):
    """The bin of each of *rows* under the cuts *eff* over the domain
    *dom*: its index among the labels, -1 for a missing value, a value
    outside the domain's range and, under colordiscrete, a value equal to
    no cut."""
    lo = math.inf
    hi = -math.inf
    for v in dom:
        if not math.isnan(v):
            if v < lo:
                lo = v
            if v > hi:
                hi = v
    out = []
    for v in rows:
        b = -1
        if len(eff) > 0 and not math.isnan(v) and v >= lo and v <= hi:
            if discrete is True:
                i = 0
                for c in eff:
                    if b == -1 and v == c:
                        b = i
                    i += 1
            else:
                b = 0
                for c in eff:
                    if c < v:
                        b += 1
        out.append(b)
    return out
