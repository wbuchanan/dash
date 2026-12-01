"""lfit's line, the histogram's grid, bar count and counts, the kernel
density, the eight kernels and the fit grids: one definition each, the
page's (ARCH-4 option B, task 5a).

The build drew these with numpy -- np.polyfit for lfit, its own grid and
np.bincount for the histogram, its own bandwidth, kernels and density loop
for kdensity, np.linspace for the grids -- while the saved page recomputed
them after a filter move with its own JavaScript.  Each is now the page's
function, which the build runs in the engine (dash_render's _dash_js), so
the first draw and the page after a move compute the same numbers.  These
tests hold each Python name to the page's function and the page's faster
loops (the density, the least squares) to the plain arithmetic they
replaced.
"""
import math
import os
import sys
import warnings

import numpy as np
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(_HERE, "..")))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
from bokeh.models import ColumnDataSource  # noqa: E402
from bokeh.plotting import figure  # noqa: E402

_KERNEL_NAMES = ("epanechnikov", "epan2", "biweight", "cosine", "gaussian",
                 "rectangle", "triangle", "parzen")


def _same(a, b):
    """Bit for bit, NaN equal to NaN."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    return a.shape == b.shape and np.array_equal(a, b, equal_nan=True) and \
        np.array_equal(np.signbit(a), np.signbit(b))


def _js(code):
    """Evaluate *code* in the build's engine, where the page's library is
    LIB; returns the engine's value (JSON text where the code makes it)."""
    return dr._dash_js_engine()["call"](code)


# ---------------------------------------------------------------------------
# lfit
# ---------------------------------------------------------------------------

class TestLfitLine:
    def test_the_wrapper_is_the_page_function(self):
        rng = np.random.default_rng(5)
        x = rng.normal(3000, 700, 200)
        y = 40 - 0.006 * x + rng.normal(0, 3, 200)
        w = rng.uniform(1, 9, 200)
        xg = np.linspace(x.min(), x.max(), 100)
        for ww, wt in ((None, None), (w, "aw"), (np.round(w), "fw"),
                       (w, "pw")):
            got = dr._dash_lfit_line(x, y, ww, wt, xg)
            want = dr._dash_js("dash_lfit_line", x, y, ww, wt, xg)
            assert _same(got, want), wt

    def test_no_spread_is_the_weighted_mean(self):
        x = np.full(5, 2.0)
        y = np.array([1.0, 2.0, 4.0, 8.0, 16.0])
        w = np.array([1.0, 1.0, 2.0, 1.0, 5.0])
        got = dr._dash_lfit_line(x, y, w, "aw", np.array([2.0, 2.0]))
        assert list(got) == [float(np.dot(w, y) / w.sum())] * 2 \
            or np.allclose(got, np.dot(w, y) / w.sum(), rtol=1e-15)

    def test_map_lfit_draws_the_page_line(self):
        rng = np.random.default_rng(11)
        x = np.round(rng.normal(3000, 700, 74))
        y = np.round(40 - 0.006 * x + rng.normal(0, 3, 74))
        src = ColumnDataSource({"mpg": list(y), "weight": list(x)})
        r = dr.GlyphMapper().map_lfit(figure(), src, "mpg", "weight", {})
        xg = np.asarray(r.data_source.data["x"], dtype=float)
        want = dr._dash_js("dash_lfit_line", x, y, None, None, xg)
        assert _same(r.data_source.data["y"], want)

    def test_the_line_is_polyfits_within_the_bound(self):
        """np.polyfit drew it before: the page's least squares differs
        only in the last digits (BR-B2, 1e-9 of the largest value)."""
        rng = np.random.default_rng(2)
        for _ in range(40):
            n = int(rng.integers(2, 500))
            x = rng.normal(rng.normal(0, 1e4), 10.0 ** rng.integers(-1, 4), n)
            y = 3.0 - 0.006 * x + rng.normal(0, 3, n)
            xg = np.linspace(x.min(), x.max(), 100)
            old = np.polyval(np.polyfit(x, y, 1), xg)
            got = dr._dash_lfit_line(x, y, None, None, xg)
            assert np.max(np.abs(got - old)) <= 1e-9 * np.max(np.abs(old))


# The page's least squares before its row passes went into kernels
# (dash_svd_cols, dash_wls and dash_lfit_line at dcdfcdae, ARCH-4 option B
# task 5a), verbatim but for their names: the oracle the kernels are held
# to, bit for bit.  Each is a plain loop a pass, one function holding them
# all; the page's library supplies dash_weight_norm and dash_wmean.
_PLAIN_LS_JS = r"""
function plain_svd_cols(U, n) {
    const k = U.length;
    const V = [];
    for (let j = 0; j < k; j++) {
        const v = new Float64Array(k);
        v[j] = 1;
        V.push(v);
    }
    const eps = 2.220446049250313e-16;
    for (let sweep = 0; sweep < 100; sweep++) {
        let rotated = false;
        for (let p = 0; p < k - 1; p++) {
            for (let q = p + 1; q < k; q++) {
                const up = U[p], uq = U[q];
                let a = 0, b = 0, c = 0;
                for (let i = 0; i < n; i++) {
                    a += up[i] * up[i]; b += uq[i] * uq[i]; c += up[i] * uq[i];
                }
                if (!(a > 0) || !(b > 0) || Math.abs(c) <= eps * Math.sqrt(a * b)) continue;
                rotated = true;
                const zeta = (b - a) / (2 * c);
                const t = (zeta >= 0 ? 1 : -1) / (Math.abs(zeta) + Math.hypot(1, zeta));
                const cs = 1 / Math.sqrt(1 + t * t), sn = cs * t;
                for (let i = 0; i < n; i++) {
                    const x = up[i], y = uq[i];
                    up[i] = cs * x - sn * y; uq[i] = sn * x + cs * y;
                }
                const vp = V[p], vq = V[q];
                for (let i = 0; i < k; i++) {
                    const x = vp[i], y = vq[i];
                    vp[i] = cs * x - sn * y; vq[i] = sn * x + cs * y;
                }
            }
        }
        if (!rotated) break;
    }
    const S = U.map((c) => {
        let s = 0;
        for (let i = 0; i < c.length; i++) s += c[i] * c[i];
        return Math.sqrt(s);
    });
    const ord = S.map((_, j) => j).sort((a, b) => S[b] - S[a] || a - b);
    const unit = (c, d) => {
        const o = new c.constructor(c.length);
        for (let i = 0; i < c.length; i++) o[i] = c[i] / d;
        return o;
    };
    return {U: ord.map((j) => S[j] > 0 ? unit(U[j], S[j]) : U[j]),
            S: ord.map((j) => S[j]), V: ord.map((j) => V[j])};
}
function plain_wls(X, y, w, wtype) {
    const n = X.length;
    if (!n) return null;
    const k = X[0].length;
    const ww = LIB.dash_weight_norm(w, wtype, n);
    const sw = ww.map(Math.sqrt);
    const keep = [], Q = [];
    for (let j = 0; j < k; j++) {
        const v = new Float64Array(n);
        for (let i = 0; i < n; i++) v[i] = X[i][j] * sw[i];
        let nv0 = 0;
        for (let i = 0; i < n; i++) nv0 += v[i] * v[i];
        nv0 = Math.sqrt(nv0);
        if (!(nv0 > 0) || !isFinite(nv0)) continue;
        for (let pass = 0; pass < 2; pass++) {
            for (const q of Q) {
                let d = 0;
                for (let i = 0; i < n; i++) d += q[i] * v[i];
                for (let i = 0; i < n; i++) v[i] -= d * q[i];
            }
        }
        let nv = 0;
        for (let i = 0; i < n; i++) nv += v[i] * v[i];
        nv = Math.sqrt(nv);
        if (nv > 1e-12 * nv0) {
            keep.push(j);
            const q = new Float64Array(n);
            for (let i = 0; i < n; i++) q[i] = v[i] / nv;
            Q.push(q);
        }
    }
    if (!keep.length) return null;
    const kk = keep.length;
    const Xk = keep.map((j) => {
        const c = new Float64Array(n);
        for (let i = 0; i < n; i++) c[i] = X[i][j];
        return c;
    });
    const scaled = (C) => C.map((c) => {
        const s = new Float64Array(n);
        for (let i = 0; i < n; i++) s[i] = c[i] * sw[i];
        return s;
    });
    const raw = plain_svd_cols(scaled(Xk), n).S;
    const cut = 2.220446049250313e-16 * Math.max(n, kk) * raw[0];
    let rk = 0;
    for (const v of raw) if (v > cut) rk++;
    let W = 0;
    for (const v of ww) W += v;
    let T = null, Z = Xk;
    if (rk === kk) {
        T = [];
        for (let i = 0; i < kk; i++) { T.push(new Array(kk).fill(0)); T[i][i] = 1; }
        const consts = [];
        for (let j = 0; j < kk; j++) {
            let lo = Infinity, hi = -Infinity;
            const xj = Xk[j];
            for (let i = 0; i < n; i++) { if (xj[i] < lo) lo = xj[i]; if (xj[i] > hi) hi = xj[i]; }
            if (hi - lo === 0) consts.push(j);
        }
        for (let j = 0; j < kk; j++) {
            if (consts.indexOf(j) >= 0) continue;
            const xj = Xk[j];
            let mu = 0;
            if (consts.length) {
                for (let i = 0; i < n; i++) mu += ww[i] * xj[i];
                mu /= W;
            }
            let ss = 0;
            for (let i = 0; i < n; i++) ss += ww[i] * (xj[i] - mu) * (xj[i] - mu);
            const sd = Math.sqrt(ss / W) || 1;
            if (consts.length) T[consts[0]][j] = -mu / sd;
            T[j][j] = 1 / sd;
        }
        Z = [];
        for (let c = 0; c < kk; c++) Z.push(new Float64Array(n));
        for (let i = 0; i < n; i++) {
            for (let c = 0; c < kk; c++) {
                let z = 0;
                for (let m = 0; m < kk; m++) z += Xk[m][i] * T[m][c];
                Z[c][i] = z;
            }
        }
    }
    const sv = plain_svd_cols(scaled(Z), n);
    const U = sv.U.slice(0, rk), S = sv.S.slice(0, rk), V = sv.V.slice(0, rk);
    const bz = new Array(kk).fill(0);
    for (let a = 0; a < rk; a++) {
        let d = 0;
        for (let i = 0; i < n; i++) d += U[a][i] * y[i] * sw[i];
        const f = d / S[a];
        for (let c = 0; c < kk; c++) bz[c] += V[a][c] * f;
    }
    const beta = new Array(k).fill(0);
    for (let m = 0; m < kk; m++) {
        let v = 0;
        if (T === null) v = bz[m];
        else for (let c = 0; c < kk; c++) v += T[m][c] * bz[c];
        beta[keep[m]] = v;
    }
    const resid = new Array(n);
    let rss = 0;
    for (let i = 0; i < n; i++) {
        let p = 0;
        for (let c = 0; c < kk; c++) p += Z[c][i] * bz[c];
        resid[i] = y[i] - p;
        rss += ww[i] * resid[i] * resid[i];
    }
    const df = W - rk;
    const s2 = df > 0 ? rss / df : NaN;
    const basis = [];
    for (let c = 0; c < kk; c++) {
        const row = new Array(rk);
        for (let a = 0; a < rk; a++) row[a] = V[a][c] / S[a];
        basis.push(row);
    }
    let meat = null;
    if (wtype === "pw") {
        const fac = n / Math.max(n - rk, 1);
        meat = [];
        for (let a = 0; a < rk; a++) {
            const row = new Array(rk).fill(0);
            for (let b = 0; b < rk; b++) {
                let v = 0;
                for (let i = 0; i < n; i++) v += U[a][i] * ww[i] * resid[i] * resid[i] * U[b][i];
                row[b] = v * fac;
            }
            meat.push(row);
        }
    }
    return {beta: beta, keep: keep, T: T, basis: basis, meat: meat,
            resid: resid, rss: rss, N: W, df: df, s2: s2, rank: rk};
}
function plain_lfit_line(x, y, w, wtype, xg) {
    const n = x.length;
    let lo = Infinity, hi = -Infinity;
    for (const v of x) { if (v < lo) lo = v; if (v > hi) hi = v; }
    if (hi - lo === 0) {
        const m = LIB.dash_wmean(y, w || new Array(n).fill(1));
        return xg.map(() => m);
    }
    const mu = LIB.dash_wmean(x, LIB.dash_weight_norm(w, wtype, n));
    const fit = plain_wls(x.map(v => [1, v - mu]), y, w, wtype);
    if (fit === null) return null;
    return xg.map(v => fit.beta[0] + fit.beta[1] * (v - mu));
}
"""

# 240 designs, seeded: x of eight kinds (car weights, normal, hourly %tc,
# %td, no spread, two values, 1e-9 scale, integers), weights none, aw, fw,
# pw, iw and aw with zeros, designs [1, x - mean], [1, x/1e8, (x/1e8)^2]
# (the rank cut), [1, x, 2x], [1, x, x^2], [x], [0, x], [1, x, 1], one
# with a NaN, five columns; n from 2 to 300 and one of 20,000.  Each call
# is made on fresh arguments for each side, and the arguments after it
# (dash_svd_cols rotates its columns) are compared too.
_LS_CASES_JS = r"""
function same(a, b) {
    if (typeof a === "number" || typeof b === "number") return Object.is(a, b);
    if (a === null || b === null || a === undefined || b === undefined) return a === b;
    if (ArrayBuffer.isView(a) || ArrayBuffer.isView(b)) {
        if (!ArrayBuffer.isView(a) || !ArrayBuffer.isView(b)
                || a.constructor !== b.constructor || a.length !== b.length) return false;
        for (let i = 0; i < a.length; i++) if (!Object.is(a[i], b[i])) return false;
        return true;
    }
    if (Array.isArray(a) !== Array.isArray(b)) return false;
    if (Array.isArray(a)) {
        if (a.length !== b.length) return false;
        for (let i = 0; i < a.length; i++) if (!same(a[i], b[i])) return false;
        return true;
    }
    if (typeof a === "object") {
        const ka = Object.keys(a), kb = Object.keys(b);
        return ka.join() === kb.join() && ka.every((k) => same(a[k], b[k]));
    }
    return a === b;
}
let st = 20261201;
const rnd = () => {
    st = (st + 0x6D2B79F5) >>> 0;
    let t = st;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
const norm = () => Math.sqrt(-2 * Math.log(rnd() || 1e-12)) * Math.cos(2 * Math.PI * rnd());
const XS = [() => Math.round(1760 + 3080 * rnd()), () => norm(),
            () => 1.6e12 + 3600000 * Math.floor(rnd() * 72),
            () => 15000 + Math.floor(rnd() * 8000), () => 42.5,
            (i) => (i % 2 ? 5 : 7), () => 1e-9 * norm(),
            () => Math.floor(rnd() * 100) - 50];
const WS = [[null, null], ["aw", () => 3291 + Math.round(12000 * rnd())],
            ["fw", () => 1 + Math.floor(rnd() * 5)], ["pw", () => 0.01 + rnd()],
            ["iw", () => 0.01 + rnd()], ["aw", () => (rnd() < 0.3 ? 0 : 0.5 + rnd())]];
const DS = [(v, mu) => [1, v - mu], (v) => [1, v / 1e8, (v / 1e8) * (v / 1e8)],
            (v) => [1, v, 2 * v], (v) => [1, v, v * v], (v) => [v], (v) => [0, v],
            (v) => [1, v, 1], (v, mu, i) => [1, v, i === 0 ? NaN : Math.sin(v)],
            (v) => [1, v, Math.sin(v), Math.cos(3 * v), Math.abs(v)]];
const bad = [];
let calls = 0;
function check(name, f, g, args) {
    const a = args(), b = args();
    const ra = f.apply(null, a), rb = g.apply(null, b);
    calls++;
    if (!same(ra, rb) || !same(a, b)) bad.push(name + ", call " + calls);
}
for (let t = 0; t < 240; t++) {
    const n = t === 0 ? 20000 : (t < 8 ? 2 + t : 2 + Math.floor(rnd() * 300));
    const fx = XS[t % XS.length], wk = WS[Math.floor(t / 8) % WS.length];
    const x = [], y = [], w = wk[1] ? [] : null;
    for (let i = 0; i < n; i++) x.push(fx(i));
    for (let i = 0; i < n; i++) {
        y.push(3 + 0.002 * (x[i] % 1000) + norm());
        if (w) w.push(wk[1]());
    }
    let mu = 0;
    for (const v of x) mu += v;
    mu /= n;
    const des = DS[t % DS.length];
    const X = x.map((v, i) => des(v, mu, i));
    const xg = [x[0], (x[0] + x[n - 1]) / 2, x[n - 1]];
    check("dash_wls", LIB.dash_wls, plain_wls, () => [X, y, w, wk[0]]);
    check("dash_lfit_line", LIB.dash_lfit_line, plain_lfit_line,
          () => [x, y, w, wk[0], xg]);
    check("dash_svd_cols", LIB.dash_svd_cols, plain_svd_cols, () => {
        const C = [];
        for (let j = 0; j < X[0].length; j++) C.push(Float64Array.from(X, (r) => r[j]));
        return [C, n];
    });
}
return JSON.stringify({calls: calls, bad: bad.slice(0, 5)});
"""


class TestTheLeastSquaresColumns:
    def test_dash_wls_on_columns_is_the_rows_arithmetic(self):
        """dash_wls hands dash_svd_cols its weighted columns where it made
        a row of each observation for dash_svd: the same products, so the
        same SVD, bit for bit."""
        rng = np.random.default_rng(8)
        X = np.column_stack([np.ones(300), rng.normal(5, 2, 300),
                             rng.normal(0, 1e3, 300)])
        sw = np.sqrt(rng.uniform(0.5, 3, 300))
        rows = dr._dash_js("dash_svd", X * sw[:, None])
        cols = dr._dash_js("dash_svd_cols",
                           [np.ascontiguousarray(c) for c in (X * sw[:, None]).T],
                           300)
        assert _same(rows["S"], cols["S"])
        for k in ("U", "V"):
            assert len(rows[k]) == len(cols[k]) == 3
            for a, b in zip(rows[k], cols[k]):
                assert _same(a, b), k

    def test_the_kernels_are_the_plain_loops(self):
        """dash_wls, dash_lfit_line and dash_svd_cols run their passes over
        the rows in small kernels (dash_wls_cols, dash_svd_rot, dash_ls_*,
        dash_svd_*): a Jacobi pair's sums taken in the pass that rotates,
        the norms from the sweep that rotates nothing, each projection
        taken off in the pass that takes the next dot product, the line's
        fit asked for beta alone.  Every value they return, and the columns
        dash_svd_cols leaves rotated, are the plain loops' (_PLAIN_LS_JS,
        the code before), bit for bit, on _LS_CASES_JS's 240 designs."""
        import json
        got = json.loads(_js("(() => {" + _PLAIN_LS_JS + _LS_CASES_JS + "})()"))
        assert got["calls"] == 720 and got["bad"] == [], got

    def test_the_line_asks_the_fit_for_beta_alone(self):
        """dash_lfit_line asks dash_wls_cols for beta alone (full false):
        no resid, rss, basis or meat is computed, and beta is the one the
        whole fit gives."""
        import json
        got = json.loads(_js(r"""(() => {
            const n = 500, x = new Float64Array(n), y = [], w = [];
            for (let i = 0; i < n; i++) {
                x[i] = 1760 + (i * 7919) % 3080;
                y.push(40 - 0.006 * x[i] + ((i * 31) % 7) - 3);
                w.push(1 + (i % 5));
            }
            const one = new Float64Array(n).fill(1), out = [];
            for (const wt of [null, "aw", "pw"]) {
                const ww = LIB.dash_weight_norm(wt ? w : null, wt, n);
                const a = LIB.dash_wls_cols([one, x], n, y, ww, wt, false);
                const b = LIB.dash_wls_cols([one, x], n, y, ww, wt, true);
                out.push([Object.keys(a), Object.keys(b),
                          Object.is(a.beta[0], b.beta[0])
                          && Object.is(a.beta[1], b.beta[1])]);
            }
            return JSON.stringify(out);
        })()"""))
        assert len(got) == 3
        for keys, whole, same_beta in got:
            assert keys == ["beta"] and same_beta
            assert whole == ["beta", "keep", "T", "basis", "meat", "resid",
                             "rss", "N", "df", "s2", "rank"]


# ---------------------------------------------------------------------------
# histogram
# ---------------------------------------------------------------------------

_HIST_CASES = [
    ({}, None), ({"bin": "7"}, None), ({"width": "2.5"}, None),
    ({"width": "2.5", "start": "9"}, None), ({"discrete": "1"}, None),
    ({"discrete": "1", "width": "0.5"}, None), ({}, "w"),
    ({"bin": "99999999"}, None), ({"width": "1e-6"}, None),
]


class TestHistogramGrid:
    @pytest.mark.parametrize("opts,weighted", _HIST_CASES,
                             ids=[repr(c) for c in _HIST_CASES])
    def test_the_grid_is_the_page_rule(self, opts, weighted):
        rng = np.random.default_rng(4)
        arr = np.round(rng.normal(21, 6, 300))
        w = rng.integers(1, 6, 300).astype(float) if weighted else None
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            edges, _ = dr.GlyphMapper._histogram_grid(arr, opts, w)
        disc = bool(opts.get("discrete"))
        width = float(opts["width"]) if "width" in opts else None
        start = float(opts["start"]) if "start" in opts and not disc else None
        nbin = float(opts["bin"]) if "bin" in opts and width is None \
            and not disc else None
        g = dr._dash_js("dash_hist_grid", arr, w, disc, width, start, nbin)
        assert _same(edges, g["edges"])
        assert len(edges) - 1 <= 1000

    def test_the_notes_stay_in_python(self):
        arr = np.arange(1.0, 51.0)
        with pytest.warns(UserWarning, match="exceeds the 1000 limit"):
            dr.GlyphMapper._histogram_grid(arr, {"bin": "5000"})
        with pytest.warns(UserWarning, match="would need more than 1000"):
            dr.GlyphMapper._histogram_grid(arr, {"width": "0.001"})
        with pytest.warns(UserWarning, match="discrete needs 2000 bins"):
            dr.GlyphMapper._histogram_grid(np.arange(0.0, 2000.0),
                                           {"discrete": "1", "width": "1"})

    def test_the_bar_count_is_statas_rule(self):
        """trunc(min(sqrt N, 10 log10 N)), 1 below N = 1: the page's
        function on N = 1 .. 20000 and at the powers of ten, against the
        rule written out here (auto/mpg's 74 gives 8, nlsw88's 2246 33)."""
        ns = np.concatenate([np.arange(1.0, 20001.0),
                             10.0 ** np.arange(5, 16)])
        got = np.asarray(dr._dash_js_map("dash_hist_bin_count", ns))
        want = [max(1, int(min(math.sqrt(n), 10.0 * math.log(n)
                                / math.log(10.0)))) for n in ns]
        assert list(got) == want
        assert dr._dash_js("dash_hist_bin_count", 0) == 1
        assert dr._dash_js("dash_hist_bin_count", 74) == 8
        assert dr._dash_js("dash_hist_bin_count", 2246) == 33


class TestHistogramCounts:
    def test_the_counts_are_the_page_rule(self):
        rng = np.random.default_rng(6)
        arr = rng.normal(0, 5, 1000)
        w = rng.integers(1, 9, 1000).astype(float)
        for ww in (None, w):
            got = dr.GlyphMapper._histogram_counts(arr, ww, -12.0, 2.0, 12)
            want = dr._dash_js("dash_hist_counts", arr, ww, -12.0, 2.0, 12)
            assert _same(got, want)
            # every value is in one bar: those below start in the first,
            # those past the last edge in the last
            assert got.sum() == (len(arr) if ww is None else ww.sum())

    def test_a_width_not_above_zero_counts_nothing(self):
        got = dr._dash_js("dash_hist_counts", [1.0, 2.0], None, 0.0, 0.0, 3)
        assert got == [0.0, 0.0, 0.0]

    @pytest.mark.parametrize("width,start", [(0.05, 0.1), (0.01, 0.25),
                                             (0.01, 1.0), (0.1, 0.0)])
    def test_the_first_draw_counts_with_the_grids_own_width(self, width,
                                                            start):
        """twoway counts floor((v - start)/h) with h width() as given
        (twoway__histogram_gen.ado:200-203), and the page after a move
        re-grids with the rule's own width (dash_hist_grid).  The first
        draw counted with a width taken back from the drawn edges, (last
        edge - start)/bars, an ulp off on some grids, which moved a value
        lying on an edge into the next bar at the first filter move: under
        width(0.05) start(0.1) the bars read 1 1 1 1 2 at first and
        1 1 2 0 2 after a move."""
        x = start + width * np.arange(0, 38)
        opts = {"width": repr(width), "start": repr(start)}
        r = dr.GlyphMapper().map_histogram(
            figure(), ColumnDataSource({"v": x}), "v",
            dict(opts, frequency="1"))
        g = dr._dash_js("dash_hist_grid", x, None, False, width, start, None)
        want = dr._dash_js("dash_hist_counts", x, None, g["start"],
                           g["width"], g["bin"])
        assert list(r.data_source.data["top"]) == want
        stata = np.clip(np.floor((x - start) / width), 0, len(want) - 1)
        assert want == [float((stata == k).sum()) for k in range(len(want))]


class TestAggRows:
    """dash_agg_rows: the kept values of a histogram or kdensity layer
    after a move (the callback's row loop, moved into a function)."""

    def test_weighted_pairs(self):
        got = dr._dash_js("dash_agg_rows", {"wvar": "w"},
                          [1.0, None, 3.0, 4.0, 5.0],
                          [2.0, 1.0, float("nan"), 0.0, 3.0])
        assert got == {"vals": [1.0, 5.0], "wts": [2.0, 3.0]}

    def test_unweighted(self):
        got = dr._dash_js("dash_agg_rows", {}, [1.0, None, float("nan"), 4.0],
                          None)
        assert got == {"vals": [1.0, 4.0], "wts": None}


# ---------------------------------------------------------------------------
# kernel density
# ---------------------------------------------------------------------------

class TestKernels:
    @pytest.mark.parametrize("kernel", _KERNEL_NAMES)
    def test_kernels_entries_are_the_page_kernel(self, kernel):
        z = np.linspace(-4.0, 4.0, 801)
        sup, kfn = dr._KERNELS[kernel]
        want = _js("JSON.stringify([%s].map(LIB.dash_kernel(%r)))"
                   % (",".join(repr(float(v)) for v in z), kernel))
        import json
        assert _same(kfn(z), json.loads(want))
        assert _same(dr._dash_kernel(kernel, z), kfn(z))
        # _dash_kernel reads the kernel through dash_lpoly_kw at x0 0, h 1
        assert _same(kfn(z), dr._dash_js("dash_lpoly_kw", z, 0.0, 1.0,
                                          kernel))
        if math.isfinite(sup):
            assert not np.any(kfn(z)[np.abs(z) >= sup])

    def test_a_scalar_keeps_its_shape(self):
        assert dr._dash_kernel("gaussian", 0.0).shape == ()
        assert float(dr._dash_kernel("gaussian", 0.0)) == \
            pytest.approx(1 / math.sqrt(2 * math.pi), rel=1e-15)


class TestTheBandwidthIsStatas:
    """kdensity's default bandwidth as Stata 19 computes it, on 120 small
    datasets (test/fixtures/kdensity_bandwidth_truth.json: unweighted,
    aweighted and fweighted, among them every value equal; summarize x
    [w], detail and kdensity's r(bwidth), measured 01dec2026): the sd is
    summarize's (every sum in its quad accumulator, rounded once), the
    width passes through kdensity.ado's local macros (the %18.0g text a
    local keeps) and N^.2 is exp(.2 * log(N)).  The page's Math.exp and
    Math.log are V8's, not the system's that Stata calls, and differ in
    the last digit for a few N."""

    @pytest.fixture(scope="class")
    def cases(self):
        import json
        with open(os.path.join(_HERE, "fixtures",
                               "kdensity_bandwidth_truth.json")) as fh:
            doc = json.load(fh)
        out = []
        for c in doc["cases"]:
            x = np.array([float.fromhex(v) for v in c["x"]])
            w = None if c["w"] is None else np.array(
                [float.fromhex(v) for v in c["w"]])
            wt = {"u": None, "a": "aw", "f": "fw"}[c["type"]]
            out.append((c, x, w, wt))
        return out

    def test_the_sd_is_summarizes(self, cases):
        bad = []
        for c, x, w, wt in cases:
            st = dr._dash_js("dash_stata_detail", x, w, wt)
            if (st["sd"], st["N"]) != (float.fromhex(c["sd"]),
                                       float.fromhex(c["N"])):
                bad.append((c["k"], c["type"], st["sd"], c["sd"]))
        assert not bad, bad

    def test_the_bandwidth_is_statas(self, cases):
        bad, exact = [], 0
        for c, x, w, wt in cases:
            got = dr._stata_kde_bandwidth(x, w, wt)
            want = float.fromhex(c["bwidth"])
            exact += got == want
            if not (got == want or abs(got - want) <= 5e-15 * abs(want)):
                bad.append((c["k"], c["type"], got, want))
        assert not bad, bad
        # V8's exp and log differ from the system's for a few N only
        assert exact >= 0.9 * len(cases)

    def test_g18_is_the_text_a_local_keeps(self):
        # string(v, "%18.0g"): fixed form, 16 significant digits and 16
        # decimals at most, for a decimal exponent from -5 to 15, else 12
        # significant digits in exponent form; rounded half up from the
        # value's 19 correctly rounded digits (values checked against
        # Stata's own text, measured 01dec2026)
        g = lambda v: dr._dash_js("dash_g18", v)  # noqa: E731
        assert g(0.0) == 0.0
        assert g(1.9746142001234567) == 1.974614200123457
        assert g(1 / 3) == 0.3333333333333333
        assert g(2.0 / 3e-17) == float("6.66666666667e+16")
        assert g(1.7e-17) == 1.7e-17
        assert g(-0.000123456789012345678) == -0.0001234567890123


class TestKdeBandwidth:
    def test_the_wrapper_is_the_page_function(self):
        rng = np.random.default_rng(9)
        x = np.round(rng.normal(21, 6, 500), 1)
        w = rng.integers(1, 6, 500).astype(float)
        for ww, wt in ((None, None), (w, "fw"), (w * 1.5, "aw")):
            got = dr._stata_kde_bandwidth(x, ww, wt)
            want = dr._dash_js("dash_kde_bandwidth", x, ww, wt)
            assert got == want

    def test_every_value_equal_is_statas_round_off(self):
        """On a variable whose values are all equal the sd is round-off,
        and Stata's own (summarize's quad sums) decides between a spike and
        twoway's flat 0.  Flipped: the page's sequential sums gave 0 for
        4 x 22 [aw] and 1.1e-17 for 4 x 0.1 [aw]; Stata 19 gives (measured
        01dec2026, kdensity's r(bwidth)) 2.8e-15 and 0, and 1.2e-17 for
        3 x 0.1 unweighted (BUGS.md "kdensity's bandwidth was not Stata's
        on a constant variable")."""
        x22 = np.full(4, 22.0)
        w22 = np.array([2.68, 2.81, 1.14, 1.76])
        assert dr._stata_kde_bandwidth(x22, w22, "aw") == \
            float.fromhex("0x1.933eec00f52b1p-49")
        x01 = np.full(4, 0.1)
        w01 = np.array([1.21, 2.99, 2.94, 2.09])
        assert dr._stata_kde_bandwidth(x01, w01, "aw") == 0.0
        assert dr._stata_kde_bandwidth(np.full(3, 0.1)) == \
            float.fromhex("0x1.c50984e1bf7d4p-57")

    def test_fewer_than_two_and_no_spread_give_zero(self):
        assert dr._stata_kde_bandwidth(np.array([3.0])) == 0.0
        assert dr._stata_kde_bandwidth(np.array([3.0, 3.0, 3.0])) == 0.0

    def test_the_typed_sort_gives_the_comparator_sorts_bandwidth(self):
        """The unweighted percentiles sort a typed array, faster than the
        comparator sort the callback used: the same bandwidth."""
        rng = np.random.default_rng(10)
        for _ in range(20):
            x = np.round(rng.normal(0, 4, int(rng.integers(2, 3000))))
            x[::7] = -0.0
            h = dr._dash_js("dash_kde_bandwidth", x, None, None)
            ref = _js("""(function (vals) {
                const st = LIB.dash_stata_detail(vals, null, null);
                const sorted = vals.slice().sort((a, b) => a - b);
                const iqr = LIB.dash_pctl(sorted, 75) - LIB.dash_pctl(sorted, 25);
                let s = LIB.dash_g18(Math.min(st.sd, iqr / 1.349));
                if (!(s > 0)) s = LIB.dash_g18(st.sd);
                return LIB.dash_g18(0.9 * (s / Math.exp(0.2 * Math.log(st.N))));
            })([%s])""" % ",".join(repr(float(v)) for v in x))
            assert h == ref


class TestKdeDensity:
    def test_the_wrapper_is_the_page_function(self):
        rng = np.random.default_rng(12)
        x = rng.normal(0, 1, 300)
        grid = np.linspace(-3, 3, 50)
        for k in _KERNEL_NAMES:
            assert _same(dr._kde_curve(x, grid, 0.4, k),
                         dr._dash_js("dash_kde_density", x, grid, 0.4, k, None))

    @pytest.mark.parametrize("kernel", _KERNEL_NAMES)
    def test_the_fast_loop_is_the_plain_sums_arithmetic(self, kernel):
        """dash_kde_density works each distinct value's term out once a
        point and skips the kernel past its support; the sums are the
        plain loop's (the callback's before), bit for bit: ties, a 0 and a
        -0, weights, values far outside the support."""
        rng = np.random.default_rng(13)
        # values that repeat (the distinct values' terms once a point) and
        # values nearly all distinct (each row's term in turn)
        repeat = np.concatenate([np.round(rng.normal(20, 5, 400)),
                                 rng.normal(20, 5, 200),
                                 [0.0, -0.0, 0.0, 300.0]])
        distinct = np.concatenate([rng.normal(20, 5, 500),
                                   [0.0, -0.0, 0.0, 300.0]])
        grid = np.concatenate([np.linspace(-5, 45, 60), [0.0, -0.0]])
        for x, ww in [(x, w) for x in (repeat, distinct)
                      for w in (None, rng.integers(1, 7, len(x)).astype(float))]:
            got = dr._dash_js("dash_kde_density", x, grid, 1.7, kernel, ww)
            ref = _js("""JSON.stringify((function (vals, grid, h, kernel, w) {
                const n = vals.length;
                const wsum = w ? w.reduce((a, b) => a + b, 0) : n;
                const kfn = LIB.dash_kernel(kernel);
                return grid.map(x => {
                    let s = 0;
                    if (w) {
                        for (let i = 0; i < n; i++) s += w[i] * kfn((x - vals[i]) / h);
                        return s / (wsum * h);
                    }
                    for (const xi of vals) s += kfn((x - xi) / h);
                    return s / (n * h);
                });
            })([%s], [%s], 1.7, %r, %s))""" % (
                ",".join(repr(float(v)) for v in x),
                ",".join(repr(float(v)) for v in grid), kernel,
                "null" if ww is None else "[%s]" % ",".join(
                    repr(float(v)) for v in ww)))
            import json
            assert _same(got, json.loads(ref)), kernel

    def test_no_bandwidth_is_zero_everywhere(self):
        got = dr._kde_curve(np.array([2.0, 2.0, 2.0]), np.array([1.0, 2.0]),
                            0.0, "epanechnikov")
        assert list(got) == [0.0, 0.0]


# ---------------------------------------------------------------------------
# the grids
# ---------------------------------------------------------------------------

class TestGrids:
    def test_linspace_is_numpys(self):
        """dash_linspace places numpy's points (arange(n) * step + start,
        the last at stop), bit for bit, on these ranges."""
        rng = np.random.default_rng(14)
        for i in range(300):
            lo = float(rng.normal(0, 10.0 ** rng.integers(-3, 9)))
            hi = lo + (0.0 if i % 9 == 0 else
                       float(abs(rng.normal(0, 10.0 ** rng.integers(-6, 9)))))
            n = int(rng.integers(1, 400))
            assert _same(dr._dash_linspace(lo, hi, n), np.linspace(lo, hi, n))

    def test_mspline_grid_is_numpys(self):
        rng = np.random.default_rng(15)
        for _ in range(100):
            kx = np.unique(rng.normal(0, 100, int(rng.integers(3, 25))))
            nb = int(rng.integers(1, 301))
            want = np.concatenate(
                [np.linspace(kx[i], kx[i + 1], nb + 2)[:-1]
                 for i in range(len(kx) - 1)] + [kx[-1:]])
            assert _same(dr._dash_mspline_grid(kx, nb), want)
            assert _same(dr._dash_mspline_grid(kx, nb),
                         dr._dash_js("dash_mspline_grid", kx, nb))

    def test_kdensity_draws_on_the_page_grid(self):
        rng = np.random.default_rng(16)
        vals = np.round(rng.normal(20, 5, 120))
        r = dr.GlyphMapper().map_kdensity(
            figure(), ColumnDataSource({"mpg": list(vals)}), "mpg", {})
        xs = np.asarray(r.data_source.data["x"], dtype=float)
        assert _same(xs, dr._dash_js("dash_linspace", vals.min(), vals.max(),
                                     300))
