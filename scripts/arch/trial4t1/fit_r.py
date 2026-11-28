"""Trial 4-T1, pair 1 (a fit): weighted least squares in the restricted
form of scripts/py2js.py, written to do the arithmetic of today's
JavaScript dash_wls, dash_solve and dash_weight_norm in the same order."""
import math

from scripts.py2js import div


def weight_norm(w, wtype, n):
    if w is None:
        return [1] * n
    if wtype == "fw":
        return w.copy()
    s = 0
    for v in w:
        s += v
    out = []
    for v in w:
        out.append(v * div(len(w), s))
    return out


def solve(A, b):
    k = len(b)
    M = []
    for i in range(k):
        row = A[i].copy()
        row.append(b[i])
        M.append(row)
    for col in range(k):
        p = col
        for r in range(col + 1, k):
            if abs(M[r][col]) > abs(M[p][col]):
                p = r
        if not (abs(M[p][col]) > 0):
            return None
        if p != col:
            t = M[p]
            M[p] = M[col]
            M[col] = t
        for r in range(col + 1, k):
            f = div(M[r][col], M[col][col])
            if f == 0:
                continue
            for c in range(col, k + 1):
                M[r][c] -= f * M[col][c]
    x = [0] * k
    for r in range(k - 1, -1, -1):
        s = M[r][k]
        for c in range(r + 1, k):
            s -= M[r][c] * x[c]
        x[r] = div(s, M[r][r])
        if not math.isfinite(x[r]):
            return None
    return x


def wls(X, y, w, wtype):
    n = len(X)
    if n == 0:
        return None
    k = len(X[0])
    ww = weight_norm(w, wtype, n)
    sw = []
    for v in ww:
        sw.append(math.sqrt(v))
    keep = []
    Q = []
    for j in range(k):
        v = []
        for i in range(n):
            v.append(X[i][j] * sw[i])
        nv0 = 0
        for e in v:
            nv0 += e * e
        nv0 = math.sqrt(nv0)
        if not (nv0 > 0) or not math.isfinite(nv0):
            continue
        for rep in range(2):
            for q in Q:
                d = 0
                for i in range(n):
                    d += q[i] * v[i]
                for i in range(n):
                    v[i] -= d * q[i]
        nv = 0
        for e in v:
            nv += e * e
        nv = math.sqrt(nv)
        if nv > 1e-12 * nv0:
            keep.append(j)
            qn = []
            for e in v:
                qn.append(div(e, nv))
            Q.append(qn)
    kk = len(keep)
    if kk == 0:
        return None
    Xk = []
    for i in range(n):
        row = []
        for j in keep:
            row.append(X[i][j])
        Xk.append(row)
    W = 0
    for v in ww:
        W += v
    T = []
    for i in range(kk):
        T.append([0] * kk)
        T[i][i] = 1
    consts = []
    for j in range(kk):
        lo = math.inf
        hi = -math.inf
        for i in range(n):
            if Xk[i][j] < lo:
                lo = Xk[i][j]
            if Xk[i][j] > hi:
                hi = Xk[i][j]
        if hi - lo == 0:
            consts.append(j)
    nc = len(consts)
    for j in range(kk):
        is_const = False
        for c in consts:
            if c == j:
                is_const = True
        if is_const is True:
            continue
        mu = 0
        if nc > 0:
            for i in range(n):
                mu += ww[i] * Xk[i][j]
            mu = div(mu, W)
        ss = 0
        for i in range(n):
            ss += ww[i] * (Xk[i][j] - mu) * (Xk[i][j] - mu)
        sd = math.sqrt(div(ss, W))
        if sd == 0 or math.isnan(sd):
            sd = 1
        if nc > 0:
            T[consts[0]][j] = div(-mu, sd)
        T[j][j] = div(1, sd)
    Z = []
    for i in range(n):
        z = [0] * kk
        for c in range(kk):
            for m in range(kk):
                z[c] += Xk[i][m] * T[m][c]
        Z.append(z)
    A = []
    g = [0] * kk
    for a in range(kk):
        A.append([0] * kk)
    for i in range(n):
        zi = Z[i]
        wi = ww[i]
        for a in range(kk):
            g[a] += wi * zi[a] * y[i]
            for b in range(kk):
                A[a][b] += wi * zi[a] * zi[b]
    bz = solve(A, g)
    if bz is None:
        return None
    Ainv = []
    for c in range(kk):
        e1 = [0] * kk
        e1[c] = 1
        col = solve(A, e1)
        if col is None:
            return None
        Ainv.append(col)
    resid = [0] * n
    rss = 0
    for i in range(n):
        p = 0
        for a in range(kk):
            p += Z[i][a] * bz[a]
        resid[i] = y[i] - p
        rss += ww[i] * resid[i] * resid[i]
    beta = [0] * k
    for m in range(kk):
        s = 0
        for c in range(kk):
            s += T[m][c] * bz[c]
        beta[keep[m]] = s
    df = W - kk
    s2 = math.nan
    if df > 0:
        s2 = div(rss, df)
    meat = None
    if wtype == "pw":
        meat = []
        for a in range(kk):
            meat.append([0] * kk)
        fac = div(n, max(n - kk, 1))
        for i in range(n):
            u = ww[i] * ww[i] * resid[i] * resid[i] * fac
            for a in range(kk):
                for b in range(kk):
                    meat[a][b] += u * Z[i][a] * Z[i][b]
    return {"beta": beta, "keep": keep, "T": T, "Ainv": Ainv, "resid": resid,
            "rss": rss, "N": W, "df": df, "s2": s2, "rank": kk, "meat": meat}
