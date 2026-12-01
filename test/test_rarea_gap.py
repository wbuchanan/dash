"""rarea where a row misses one bound, drawn as twoway draws it (WP-47
PIC-17).

twoway's answers are test/fixtures/rarea_gap_truth.json, written by
scripts/extract_rarea_gap_truth.do on eight rows (x = 1..8, lo = x,
hi = 20 + 4*mod(x,2)), each probe with the rows it names missing.  Measured
there (StataNow 19.5, 11nov2026):

* under the default cmissing(y) twoway does NOT break the area at a row
  missing one bound: its one polygon runs forward along the first bound
  (y1) through every row that has it and back along the second (y2)
  through every row that has it (G01, G02, G05, G06; unsorted G08), the
  register's "twoway breaks the area there" was wrong for this case;
* the polygon spans the rows from the first to the last that has y1
  (G04, G13-G18, G20, G21): a y2 point outside them is left out (G04's
  hi1), and where y2 is missing at either end of them the polygon's
  closing edge runs from y1's end point to the nearest y2 point (G15:
  lo8 to hi6) -- dash left those end rows out, so it filled less;
* under cmissing(n) twoway breaks the area at every row missing either
  bound (N01-N05), as dash already did;
* connect(stairstep) and connect(stepstair) with one bound missing (G12,
  G19, S01-S14; D80 batch 6) step each bound through its own rows, y1
  over every row, y2 over y1's span, a stairstep corner towards a row
  past y2's last drawn too (S04, S12); dash draws them as one VArea over
  both chains grouped by the row whose x they stand at (the page's
  dash_rarea_stairs_columns, through _dash_rarea_stairs_columns; after a
  move _FILTER_JS's dash_rarea_stairs_kept).
* an unsorted layer's outline is drawn over each bound's own points
  (_DASH_RAREA_OUTLINE_COLS), so a filled vertex outside its neighbours'
  x strokes no spike (G08, G21, S09).

dash draws the fill as one VArea, whose vertex at each row needs both
bounds: a row missing one takes the point twoway's edge passes at its x,
the straight line between that bound's neighbours, with y1's end points
standing in for a y2 missing at the span's ends (_dash_rarea_one_bound).
The outline Lines are drawn over the same rows, so they follow the
polygon's edges, the closing edge at such an end included.  After a
filter move the saved page recomputes the filled bounds from the kept
rows (_FILTER_JS's dash_rarea_bound_kept over the copy's ``rarea``
record); the served app redraws through map_rarea.
"""
import json
import os
import re
import sys
import tempfile

import numpy as np
import pandas as pd
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import test_bar_range_geometry as bg  # noqa: E402
import test_mode_parity as tp  # noqa: E402
from conftest import stroke_field  # noqa: E402
from js_runner import fit_helpers_js, requires_node, run_js  # noqa: E402
from test_join_order import (_saved_figs, _saved_move, _served_figs,  # noqa: E402
                             _served_move)

with open(os.path.join(_HERE, "fixtures", "rarea_gap_truth.json"),
          encoding="utf-8") as _fh:
    _T = json.load(_fh)

_MODES = ("saved", "served")
#: The stairs probes (D80 batch 6): compared stroke by stroke
#: (TestTheStrokes), their outline chains' ends being twoway's own.
_STAIRS = tuple(sorted(k for k, v in _T.items()
                       if k != "_meta" and "connect(st" in v["cmd"]))
#: The probes drawn on a subset of the rows (twoway's if, dash's move).
_SUBSET = {"G11": 2.0, "G22": 5.0, "G23": 1.0, "S10": 5.0, "S11": 1.0}
#: Grid points within rounding of an edge may fall either side: twoway's
#: SVG coordinates are read back to data units by a fitted axis (1e-6).
_TOL = 12


# ===========================================================================
# Helpers
# ===========================================================================

def _frame(rec, drop=None):
    """The probe's eight rows as the extract script builds them."""
    x = np.arange(1, 9, dtype=float)
    if rec["shuffle"]:
        x = np.array([1, 3, 2, 5, 4, 7, 6, 8], dtype=float)
    df = pd.DataFrame({"x": x, "lo": x.copy(),
                       "hi": 20 + 4 * np.mod(x, 2)})
    for r in rec["lo_missing"]:
        df.loc[int(r) - 1, "lo"] = np.nan
    for r in rec["hi_missing"]:
        df.loc[int(r) - 1, "hi"] = np.nan
    # A filter move to Foreign keeps every row but *drop*'s x.
    df["foreign"] = (df["x"] != (drop if drop is not None else -1)) \
        .astype(float)
    return df


def _options(cmd):
    o = {}
    tail = cmd.split(",", 1)[1] if "," in cmd else ""
    if re.search(r"\bsort\b", tail):
        o["sort"] = "sort"
    if "horizontal" in tail:
        o["horizontal"] = "horizontal"
    m = re.search(r"connect\((\w+)\)", tail)
    if m:
        o["connect"] = m.group(1)
    m = re.search(r"cmissing\((\w+)\)", tail)
    if m:
        o["cmissing"] = m.group(1)
    m = re.search(r"lalign\((\w+)\)", tail)
    if m:
        o["lalign"] = m.group(1)
    return o


def _plot(cmd):
    words = cmd.split(",")[0].split()
    return {"type": "rarea", "yvar1": words[2], "yvar2": words[3],
            "xvar": "x", "options": _options(cmd)}


def _inside(poly, pts):
    """Even-odd membership of *pts* (n x 2) in the polygon *poly*."""
    poly = np.asarray(poly, dtype=float)
    x, y = pts[:, 0], pts[:, 1]
    res = np.zeros(len(pts), dtype=bool)
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if y1 == y2:
            continue
        res ^= (((y1 > y) != (y2 > y))
                & (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1))
    return res


_GX, _GY = np.meshgrid(np.arange(0.513, 8.6, 0.0571),
                       np.arange(0.317, 25.6, 0.0913))
_GRID = np.column_stack([_GX.ravel(), _GY.ravel()])


def _rings(rec):
    """twoway's closed subpaths, upright (x, y): the polygons it fills."""
    out = []
    for p in rec["paths"]:
        if p["closed"]:
            pts = [(a, b) for a, b in p["pts"]]
            if "horizontal" in rec["cmd"]:
                pts = [(b, a) for a, b in pts]
            out.append(pts)
    return out


def _twoway_cover(rec):
    cov = np.zeros(len(_GRID), dtype=bool)
    for ring in _rings(rec):
        cov ^= _inside(ring, _GRID)
    return cov


def _area_rows(r):
    """A VArea's (or a turned HArea's) x, y1, y2, upright."""
    d = r.data_source.data
    g = r.glyph
    f = dr._dash_float_values
    if type(g).__name__ == "VArea":
        return f(d[g.x]), f(d[g.y1]), f(d[g.y2])
    return f(d[g.y]), f(d[g.x1]), f(d[g.x2])


def _dash_cover(fig):
    """The grid points dash fills: each VArea's runs of finite rows, as
    Bokeh draws them (forward along y1, back along y2)."""
    cov = np.zeros(len(_GRID), dtype=bool)
    for r in fig.renderers:
        if type(r.glyph).__name__ not in ("VArea", "HArea"):
            continue
        x, a, b = _area_rows(r)
        ok = np.isfinite(x) & np.isfinite(a) & np.isfinite(b)
        run = []
        for i in list(range(len(x))) + [None]:
            if i is not None and ok[i]:
                run.append(i)
                continue
            if run:
                ring = ([(x[j], a[j]) for j in run]
                        + [(x[j], b[j]) for j in run[::-1]])
                cov ^= _inside(ring, _GRID)
            run = []
    return cov


def _norm(pts):
    """A polyline without repeated vertices or vertices on the straight
    segment between their neighbours (they draw nothing of their own),
    to two decimals: twoway's SVG reads back within 1e-3 of the data."""
    out = []
    for p in pts:
        p = (round(float(p[0]), 2) + 0.0, round(float(p[1]), 2) + 0.0)
        if out and out[-1] == p:
            continue
        out.append(p)
    changed = True
    while changed and len(out) > 2:
        changed = False
        for i in range(1, len(out) - 1):
            (x0, y0), (x1, y1), (x2, y2) = out[i - 1], out[i], out[i + 1]
            # On the line and between its neighbours: a vertex past one
            # (a spike) draws a stroke of its own and stays.
            if (abs((x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)) < 0.05
                    and (x1 - x0) * (x2 - x1) + (y1 - y0) * (y2 - y1)
                    >= 0):
                del out[i]
                changed = True
                break
    return out


def _twoway_edges(rec):
    """Per twoway polygon (in x order): its first bound's chain and its
    second bound's chain read forward, the closing edge to y1's end point
    included where y2 has no point at that end -- what dash's two outline
    Lines draw.  lo < 15 < hi in every probe, so a vertex's bound is its
    y's side of 15."""
    lo_first = _plot(rec["cmd"])["yvar1"] == "lo"
    out = []
    for ring in sorted(_rings(rec), key=lambda q: min(p[0] for p in q)):
        body = ring[1:-1] if ring[0] == ring[1] else ring[:-1]
        one = [p for p in body if (p[1] < 15) == lo_first]
        two = [p for p in body if (p[1] < 15) != lo_first][::-1]
        if two and two[0][0] != one[0][0]:
            two = [one[0]] + two
        if two and two[-1][0] != one[-1][0]:
            two = two + [one[-1]]
        out.append((_norm(one), _norm(two)))
    return out


def _dash_edges(fig):
    """dash's two outline Lines (tag dash_rarea_outline), per run of
    finite vertices, normalised."""
    lines = [g for g in fig.renderers
             if "dash_rarea_outline" in (g.tags or [])]
    per = []
    for g in lines:
        d = g.data_source.data
        xs = dr._dash_float_values(d[stroke_field(g, "x")])
        ys = dr._dash_float_values(d[stroke_field(g, "y")])
        runs, cur = [], []
        for a, b in zip(list(xs) + [np.nan], list(ys) + [np.nan]):
            if np.isfinite(a) and np.isfinite(b):
                cur.append((a, b))
            elif cur:
                runs.append(_norm(cur))
                cur = []
        per.append(runs)
    return list(zip(*per)) if len(per) == 2 else per


def _figs(mode, rec, df):
    figs, _ = bg._figs(mode, tempfile.mkdtemp(),
                       bg._spec([_plot(rec["cmd"])]), df)
    return figs


def _probe_frame(pid):
    rec = _T[pid]
    df = _frame(rec)
    if pid in _SUBSET:
        df = df[df["x"] != _SUBSET[pid]].reset_index(drop=True)
    return rec, df


# Flipped (D80 batch 6): the stairs probes are drawn, and an unsorted
# probe's outline is each bound's own chain, so both are compared.
_FILL_IDS = sorted(k for k in _T if k != "_meta")
_EDGE_IDS = [k for k in _FILL_IDS
             if k not in _STAIRS and "horizontal" not in _T[k]["cmd"]]


def _segs(chains):
    """The segments of polylines *chains* (lists of (x, y))."""
    out = []
    for c in chains:
        out += [(c[i], c[i + 1]) for i in range(len(c) - 1)
                if c[i] != c[i + 1]]
    return out


def _samples(segs, k=24):
    pts = []
    for (a, b) in segs:
        for t in np.linspace(0.0, 1.0, k):
            pts.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    return np.asarray(pts, dtype=float).reshape(-1, 2)


def _off(pts, segs, tol=0.01):
    """The points of *pts* farther than *tol* from every segment."""
    if not len(pts):
        return []
    if not segs:
        return [tuple(p) for p in pts]
    a = np.asarray([s[0] for s in segs], dtype=float)
    b = np.asarray([s[1] for s in segs], dtype=float)
    d = b - a
    L = np.maximum((d ** 2).sum(1), 1e-18)
    bad = []
    for p in pts:
        t = np.clip(((p - a) * d).sum(1) / L, 0.0, 1.0)
        q = a + t[:, None] * d
        if np.sqrt(((q - p) ** 2).sum(1)).min() > tol:
            bad.append((round(float(p[0]), 3), round(float(p[1]), 3)))
    return bad


def _spikes(pts):
    """The zero-area spikes of closed path *pts*: each segment (p, q) the
    path runs along out to q and straight back to p (D80 batch 12)."""
    ring = list(pts[:-1]) if pts[0] == pts[-1] else list(pts)
    n = len(ring)
    out = []
    for i in range(n):
        p, q, r = ring[i - 1], ring[i], ring[(i + 1) % n]
        if p == r and q != p:
            out.append((p, q))
    return out


def _twoway_segs(rec):
    """twoway's polygon edges, upright, split into the bounds' edges and
    the closing edges (one end each side of 15: lo < 15 < hi).

    Flipped (D80 batch 12): without a zero-area spike's two edges, which
    twoway's stroke, clipped to the polygon under the default inside
    alignment, leaves unseen (outline_path_truth.json R00, R01; S13)."""
    bound, closing = [], []
    for ring in _rings(rec):
        sp = _spikes(ring)
        for (p, q) in _segs([list(ring) + [ring[0]]]):
            if (p, q) in sp or (q, p) in sp:
                continue
            ((closing if (p[1] < 15) != (q[1] < 15) else bound)
             .append((p, q)))
    return bound, closing


def _dash_stroke_segs(fig, rec, tags=("dash_rarea_outline",)):
    """The segments dash strokes the layer's outline with (the renderers
    tagged *tags*, over the columns they read, not inset), upright."""
    turn = "horizontal" in rec["cmd"]
    out = []
    for g in fig.renderers:
        if not set(tags) & set(g.tags or []):
            continue
        d = g.data_source.data
        if type(g.glyph).__name__ == "Segment":
            cols = [dr._dash_float_values(d[stroke_field(g, k)])
                    for k in ("x0", "y0", "x1", "y1")]
            for x0, y0, x1, y1 in zip(*cols):
                if np.isfinite([x0, y0, x1, y1]).all():
                    out.append(((x0, y0), (x1, y1)))
            continue
        xs = dr._dash_float_values(d[stroke_field(g, "x")])
        ys = dr._dash_float_values(d[stroke_field(g, "y")])
        run = []
        for a, b in list(zip(xs, ys)) + [(np.nan, np.nan)]:
            if np.isfinite(a) and np.isfinite(b):
                run.append((float(a), float(b)))
            else:
                out += _segs([run])
                run = []
    if turn:
        out = [((p[1], p[0]), (q[1], q[0])) for p, q in out]
    return out


# ===========================================================================
# The fixture
# ===========================================================================

class TestTheFixture:

    def test_meta(self):
        m = _T["_meta"]
        for k in ("stata_version", "born_date", "dash_commit", "extracted",
                  "source"):
            assert m.get(k), k
        assert m["source"] == "scripts/extract_rarea_gap_truth.do"

    def test_every_probe_ran(self):
        assert all(r["rc"] == 0 for k, r in _T.items() if k != "_meta")

    def test_the_default_passes_over_a_missing_bound(self):
        """G01: one polygon, its upper edge straight from hi5 to hi3."""
        [ring] = _rings(_T["G01"])
        ring = [(round(a, 2), round(b, 2)) for a, b in ring]
        i = ring.index((5.0, 24.0))
        assert ring[i + 1] == (3.0, 24.0)

    def test_cmissing_n_breaks_there(self):
        spans = [[round(a, 2), round(b, 2)] for a, b in _T["N01"]["polys"]]
        assert spans == [[1.0, 3.0], [5.0, 8.0]]

    def test_the_span_is_the_first_bound_s(self):
        """G04: lo1 and hi8 missing; the polygon runs lo2..lo8 and back
        hi7..hi2 -- hi1 is left out, lo8 kept; G18 (the bounds swapped)
        keeps hi1 and leaves lo8 out."""
        def pts(pid):
            [ring] = _rings(_T[pid])
            return {(round(a, 2), round(b, 2)) for a, b in ring}
        assert (8.0, 8.0) in pts("G04") and (1.0, 24.0) not in pts("G04")
        assert (1.0, 24.0) in pts("G18") and (8.0, 8.0) not in pts("G18")


# ===========================================================================
# The fill and the outline, in both modes
# ===========================================================================

class TestTheFill:

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("pid", _FILL_IDS)
    def test_the_fill_is_twoway_s(self, pid, mode):
        rec, df = _probe_frame(pid)
        [fig] = _figs(mode, rec, df)[:1]
        off = int((_dash_cover(fig) != _twoway_cover(rec)).sum())
        assert off <= _TOL, (pid, rec["cmd"], off)


class TestTheOutline:

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("pid", _EDGE_IDS)
    def test_the_outline_follows_the_polygon(self, pid, mode):
        rec, df = _probe_frame(pid)
        [fig] = _figs(mode, rec, df)[:1]
        assert _dash_edges(fig) == _twoway_edges(rec), (pid, rec["cmd"])


class TestTheStrokes:
    """D80 batch 6: dash's outline strokes lie on twoway's polygon (no
    spike, no stair off it) and cover its edges along the bounds, on every
    probe, the stairs (G12, G19, S01-S14) and the unsorted (G08, G21, S09)
    included."""

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("pid", _FILL_IDS)
    def test_the_strokes_are_twoway_s(self, pid, mode):
        rec, df = _probe_frame(pid)
        [fig] = _figs(mode, rec, df)[:1]
        bound, closing = _twoway_segs(rec)
        mine = _dash_stroke_segs(fig, rec)
        assert not _off(_samples(mine), bound + closing), (pid, mode)
        assert not _off(_samples(bound), mine), (pid, mode)


def _closing(fig):
    """The layer's closing-edge Segment (tag dash_rarea_closing) and its
    two outline Lines."""
    segs = [g for g in fig.renderers
            if "dash_rarea_closing" in (g.tags or [])]
    lines = [g for g in fig.renderers
             if "dash_rarea_outline" in (g.tags or [])]
    return segs, lines


def _raw_closing(fig, rec):
    """The closing edges dash draws, unmoved (_rarea_closing_edges over
    the two outlines' columns), upright."""
    _segs_, (l1, l2) = _closing(fig)
    cols = []
    for g in (l1, l2):
        d = g.data_source.data
        cols += [d[stroke_field(g, "x")], d[stroke_field(g, "y")]]
    x0, y0, x1, y1 = dr._rarea_closing_edges(*cols)
    out = [((a, b), (c, e)) for a, b, c, e in zip(x0, y0, x1, y1)
           if np.isfinite([a, b, c, e]).all()]
    if "horizontal" in rec["cmd"]:
        out = [((p[1], p[0]), (q[1], q[0])) for p, q in out]
    return out


class TestTheClosingEdges:
    """S3 batch 6 (BUGS.md "rarea's short closing edges are not drawn
    ..."): twoway strokes rarea's polygon closed (marker_fidelity_truth.json
    E01: one closed path, E02 under cmissing(n): two), so the edges from
    the second bound's first point to the first's and from the first's
    last to the second's last are drawn, one pair per polygon, by a
    Segment over the first bound's outline (_DASH_CLOSING_EDGE_JS)."""

    def test_the_fixture_closes_each_polygon(self):
        with open(os.path.join(_HERE, "fixtures",
                               "marker_fidelity_truth.json"),
                  encoding="utf-8") as fh:
            mf = json.load(fh)
        for key, n in (("E01", 1), ("E02", 2)):
            outs = mf[key]["outline"]
            assert len(outs) == n, key
            for o in outs:
                pts = o["points"]
                # The path ends where it starts: the stroke closes it.
                assert pts[0] == pts[-1], key

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("pid", _FILL_IDS)
    def test_twoway_s_closing_edges_are_drawn(self, pid, mode):
        rec, df = _probe_frame(pid)
        [fig] = _figs(mode, rec, df)[:1]
        segs, lines = _closing(fig)
        assert len(segs) == 1 and len(lines) == 2, pid
        [sg] = segs
        assert sg.data_source is lines[0].data_source
        assert sg.glyph.line_cap == "square"
        for k in ("x0", "y0", "x1", "y1"):
            e = getattr(sg.glyph, k).expr
            assert e.code == dr._DASH_CLOSING_EDGE_JS
            assert e.args["which"] == k
            assert e.args["osrc"] is lines[1].data_source
        bound, closing = _twoway_segs(rec)
        mine = _dash_stroke_segs(fig, rec) + _raw_closing(fig, rec)
        assert not _off(_samples(mine), bound + closing), (pid, mode)
        assert not _off(_samples(bound + closing), mine), (pid, mode)
        # One pair per polygon, an edge of no length (a stand-in the
        # second bound's line draws) left out.
        assert len(_raw_closing(fig, rec)) <= 2 * len(_rings(rec)), pid

    def test_no_hover_answers_for_them(self):
        rec, df = _probe_frame("G00")
        [fig] = _figs("saved", rec, df)[:1]
        [sg], _l = _closing(fig)
        from bokeh.models import HoverTool
        for t in fig.tools:
            if isinstance(t, HoverTool) and isinstance(t.renderers, list):
                assert sg not in t.renderers

    @requires_node
    @pytest.mark.parametrize("align, grow", [("center", 0.0),
                                             ("inside", -1.5),
                                             ("outside", 1.5)])
    def test_the_javascript_moves_them(self, align, grow):
        """_DASH_CLOSING_EDGE_JS over two bounds on a 100 x 100 px frame
        of x 0..10, y 0..10: unmoved under center (the twin's edges);
        under inside each edge moves |g| px into the polygon and its ends
        |g| px in along it; outside the other way."""
        x = [2.0, 4.0, 6.0]
        lo = [2.0, 3.0, 2.0]
        hi = [8.0, 7.0, 8.0]
        want = dr._rarea_closing_edges(x, lo, x, hi)
        got = run_js("""
const mk = (d) => ({data: d, get_length: () => d.x.length});
const src = mk({x: %s, lo: %s}), osrc = mk({x: %s, hi: %s});
const fig = {inner_width: 100, inner_height: 100,
             x_range: {start: 0, end: 10}, y_range: {start: 0, end: 10}};
const f = new Function("fig", "xname", "yname", "g", "gl", "which",
    "xlog", "ylog", "xs1", "ys1", "tx1", "ty1", "osrc", "xs2", "ys2",
    "tx2", "ty2", %s);
const out = ["x0", "y0", "x1", "y1"].map(w => Array.from(f.call(src,
    fig, "default", "default", %s, null, w, false, false, ["x", null],
    ["lo", null], null, null, osrc, ["x", null], ["hi", null], null,
    null)).map(v => Number.isFinite(v) ? v : null));
process.stdout.write(JSON.stringify(out));
""" % (json.dumps(x), json.dumps(lo), json.dumps(x), json.dumps(hi),
       json.dumps(dr._DASH_CLOSING_EDGE_JS), json.dumps(grow)))
        d = grow / 10.0          # px -> data units (10 px a unit)
        # The start edge (x 2, from hi 8 down to lo 2) and the end edge
        # (x 6, from lo 2 up to hi 8): outward is -x at the start, +x at
        # the end; along the edge each end moves away from the other.
        exp = [[2 + (-d), None, 6 + d],
               [8 + d, None, 2 - d],
               [2 + (-d), None, 6 + d],
               [2 - d, None, 8 + d]]
        if align == "center":
            exp = [[None if v != v else v for v in c] for c in want]
        for g, e in zip(got, exp):
            assert g == pytest.approx(e), (align, got)


# ===========================================================================
# After a filter move
# ===========================================================================

def _move_spec(pid):
    rec = _T[pid]
    drop = _SUBSET[pid]
    df = _frame(rec, drop)
    spec = tp._spec(graphs=[("g1", [_plot(rec["cmd"].replace(
        " if x != %g" % drop, ""))], {}, {})],
        build_options={"filter": "foreign, type(dropdown)"})
    return rec, spec, df


def _same_strokes(fig, rec, pid):
    if pid in _STAIRS:
        bound, closing = _twoway_segs(rec)
        mine = _dash_stroke_segs(fig, rec)
        assert not _off(_samples(mine), bound + closing), pid
        assert not _off(_samples(bound), mine), pid
    else:
        assert _dash_edges(fig) == _twoway_edges(rec), pid


class TestAfterAMove:
    """A dropdown move to Foreign leaves the rows of twoway's ``if``: the
    filled bounds are those of the kept rows' polygon (G22: hi4 between
    hi3 and hi6 once x 5 goes; G23: hi2 missing at the kept span's start
    once x 1 goes)."""

    @requires_node
    @pytest.mark.parametrize("pid", sorted(_SUBSET))
    def test_saved_page_under_node(self, pid):
        rec, spec, df = _move_spec(pid)
        [fig] = _saved_figs(_saved_move(spec, df, ("Select", "Foreign")))[:1]
        off = int((_dash_cover(fig) != _twoway_cover(rec)).sum())
        assert off <= _TOL, (pid, off)
        _same_strokes(fig, rec, pid)


# ===========================================================================
# The helpers and their JavaScript twin
# ===========================================================================

_NAN = float("nan")


class TestTheHelper:

    def test_the_span_is_the_first_bound_s(self):
        cols = {"x": np.array([1.0, 2, 3, 4]),
                "a": np.array([_NAN, 2, 3, 4]),
                "b": np.array([9.0, 8, 7, _NAN])}
        out, order = dr._dash_rarea_one_bound(cols, np.array([5, 6, 7, 8]),
                                              "x", "a", "b")
        # x 1 has no first bound: left out; b at x 4 is a's end point.
        assert list(order) == [6, 7, 8]
        assert list(out["b"]) == [8, 7, 4]

    def test_a_missing_second_bound_at_the_start(self):
        cols = {"x": np.array([1.0, 2, 3]), "a": np.array([1.0, 2, 3]),
                "b": np.array([_NAN, _NAN, 9])}
        out, _ = dr._dash_rarea_one_bound(cols, np.arange(3), "x", "a", "b")
        # the closing edge from a's first point (1, 1) to (3, 9)
        assert list(out["b"]) == [1, 5, 9]

    def test_no_second_bound(self):
        cols = {"x": np.array([1.0, 2, 3]), "a": np.array([1.0, 5, 3]),
                "b": np.array([_NAN, _NAN, _NAN])}
        out, _ = dr._dash_rarea_one_bound(cols, np.arange(3), "x", "a", "b")
        # twoway closes the first bound's chain on its chord
        assert list(out["b"]) == [1, 2, 3]

    @requires_node
    def test_the_javascript_twin(self):
        """_FILTER_JS's dash_rarea_bound_kept over every row equals
        _dash_rarea_one_bound, on rows with gaps inside and at both
        ends, sorted and not."""
        x = [1.0, 3, 2, 5, 4, 7, 6, 8]
        a = [_NAN, 3, 2, 5, _NAN, 7, 6, 8]
        b = [24.0, _NAN, 20, 24, 20, _NAN, 20, _NAN]
        ids = list(range(8))
        cols = {"x": np.array(x), "a": np.array(a), "b": np.array(b)}
        out, order = dr._dash_rarea_one_bound(cols, np.array(ids), "x",
                                              "a", "b")
        keep = [i for i in ids if np.isfinite(a[i]) or np.isfinite(b[i])]
        rec = {"kind": "rarea", "x": "x", "y1": "a", "y2": "b",
               "raw": [[i, None if not np.isfinite(a[i]) else a[i],
                        None if not np.isfinite(b[i]) else b[i]]
                       for i in ids]}
        rid = dr._ROW_ID_COLUMN
        data = {"x": [x[i] for i in keep], "a": [0.0] * len(keep),
                "b": [0.0] * len(keep), rid: keep}
        got = run_js(fit_helpers_js() + """
const f = (c) => c.map(v => (typeof v === 'number' && isNaN(v)) ? null : v);
const out = dash_rarea_bound_kept(%s, %s, %s);
process.stdout.write(JSON.stringify([out[%s], f(out.x), f(out.a), f(out.b)]));
""" % (json.dumps(data), json.dumps(rec), json.dumps(rid), json.dumps(rid)))
        assert got[0] == [int(i) for i in order]
        assert got[1] == pytest.approx(list(out["x"]))
        assert got[2] == pytest.approx(list(out["a"]))
        assert got[3] == pytest.approx(list(out["b"]))

    @requires_node
    def test_the_outline_columns_twin(self):
        """D80 batch 6: with spec.oc, dash_rarea_bound_kept writes each
        bound's outline over its own chain, as _dash_rarea_one_bound does."""
        x = [1.0, 3, 2, 5, 4, 7, 6, 8]
        a = [_NAN, 3, 2, 5, _NAN, 7, 6, 8]
        b = [24.0, _NAN, 20, 24, 20, _NAN, 20, _NAN]
        ids = list(range(8))
        oc = list(dr._DASH_RAREA_OUTLINE_COLS)
        cols = {"x": np.array(x), "a": np.array(a), "b": np.array(b)}
        out, _ = dr._dash_rarea_one_bound(cols, np.array(ids), "x", "a",
                                          "b")
        keep = [i for i in ids if np.isfinite(a[i]) or np.isfinite(b[i])]
        rec = {"kind": "rarea", "x": "x", "y1": "a", "y2": "b", "oc": oc,
               "raw": [[i, None if not np.isfinite(a[i]) else a[i],
                        None if not np.isfinite(b[i]) else b[i]]
                       for i in ids]}
        rid = dr._ROW_ID_COLUMN
        data = {"x": [x[i] for i in keep], "a": [0.0] * len(keep),
                "b": [0.0] * len(keep), rid: keep}
        data.update({c: [0.0] * len(keep) for c in oc})
        got = run_js(fit_helpers_js() + """
const f = (c) => c.map(v => (typeof v === 'number' && isNaN(v)) ? null : v);
const out = dash_rarea_bound_kept(%s, %s, %s);
process.stdout.write(JSON.stringify(%s.map(c => f(out[c]))));
""" % (json.dumps(data), json.dumps(rec), json.dumps(rid), json.dumps(oc)))
        for c, g in zip(oc, got):
            assert g == pytest.approx(list(out[c])), c
        # The second bound's outline: y1's first point (x 3) standing in,
        # then hi's own points, x 7's filled upper bound repeating hi at
        # x 4 (no spike), and y1's last point (x 8) standing in.
        assert list(out[oc[2]]) == [3.0, 2.0, 5.0, 4.0, 4.0, 6.0, 8.0]

    @requires_node
    @pytest.mark.parametrize("pid", _STAIRS)
    def test_the_stairs_twin(self, pid):
        """D80 batch 6: _FILTER_JS's dash_rarea_stairs under node over a
        probe's rows equals the engine's, which the build runs."""
        rec, df = _probe_frame(pid)
        if not rec["shuffle"] and "sort" in rec["cmd"]:
            df = df.sort_values("x", kind="stable")
        st = "stepstair" if "stepstair" in rec["cmd"] else "stairstep"
        cols = [df[c].tolist() for c in ("x", "lo", "hi")]
        want, owner = _stairs(cols, st)
        got = run_js(fit_helpers_js() + (
                "const f = (c) => c.map(v => (typeof v === 'number' && "
                "isNaN(v)) ? null : v);\n"
                "const N = (c) => c.map(v => v === null ? NaN : v);\n"
                "const r = dash_rarea_stairs(N(%s), N(%s), N(%s), %s);\n"
                "process.stdout.write(JSON.stringify([f(r.x), f(r.y1), "
                "f(r.y2), r.owner].concat(r.o.map(f))));\n") % (
                    json.dumps([None if v != v else v for v in cols[0]]),
                    json.dumps([None if v != v else v for v in cols[1]]),
                    json.dumps([None if v != v else v for v in cols[2]]),
                    json.dumps(st)))
        keys = ["x", "y1", "y2"]
        for k, g in zip(keys, got[:3]):
            assert g == pytest.approx(list(want[k])), (pid, k)
        assert got[3] == [int(v) for v in owner], pid
        for c, g in zip(dr._DASH_RAREA_OUTLINE_COLS, got[4:]):
            assert g == pytest.approx(list(want[c])), (pid, c)

    @pytest.mark.parametrize("pid", _STAIRS)
    def test_the_stairs_columns_are_the_page_s(self, pid):
        """_dash_rarea_stairs_columns: the page's dash_rarea_stairs_columns
        over every row (ARCH-4 5a) -- the columns are dash_rarea_stairs'
        merge, and each vertex's row is the source position of the row
        whose own vertex it is, where the build mapped dash_rarea_stairs'
        owners to positions itself, and the saved page finds the row by
        its identity (dash_rarea_stairs_kept)."""
        rec, df = _probe_frame(pid)
        st = "stepstair" if "stepstair" in rec["cmd"] else "stairstep"
        cols = {c: df[c].to_numpy(dtype=float) for c in ("x", "lo", "hi")}
        order = np.arange(len(df))[::-1] + 100
        oc = list(dr._DASH_RAREA_OUTLINE_COLS)
        got, rows = dr._dash_rarea_stairs_columns(cols, order, "x", "lo",
                                                  "hi", st, oc=oc)
        want, owner = _stairs([cols[c] for c in ("x", "lo", "hi")], st)
        assert list(got) == ["x", "lo", "hi"] + oc
        for k, w in (("x", "x"), ("lo", "y1"), ("hi", "y2")):
            assert np.array_equal(got[k], want[w], equal_nan=True), (pid, k)
        for c in oc:
            assert np.array_equal(got[c], want[c], equal_nan=True), (pid, c)
        assert list(rows) == [int(order[o]) if o >= 0 else -1
                              for o in owner], pid
        plain, _r = dr._dash_rarea_stairs_columns(cols, order, "x", "lo",
                                                  "hi", st)
        assert list(plain) == ["x", "lo", "hi"]

    def test_a_bound_that_is_the_x_variable_is_the_page_s(self):
        """Behaviour change (ARCH-4 5a), a degenerate layer: a rarea whose
        first bound is its x variable, under connect(stairstep), draws that
        one column first as the page writes it after a move -- each
        vertex's x, the x precedence of dash_rarea_stairs_columns -- where
        the first draw wrote the bound's stepped values.  twoway draws a
        corner at the next row's x and the bound's last value, which one
        column cannot hold either way."""
        from bokeh.plotting import figure
        rid = dr._ROW_ID_COLUMN
        src = dr.ColumnDataSource({"x": np.array([1.0, 2.0, 3.0, 4.0]),
                                   "hi": np.array([5.0, 7.0, 6.0, 8.0]),
                                   rid: np.array([0.0, 1.0, 2.0, 3.0])})
        rs = dr.GlyphMapper(dr.SchemeParser()).map_rarea(
            figure(), src, "x", "hi", "x", {"connect": "stairstep"})
        d = rs[0].data_source.data
        assert list(d["x"]) == [1.0, 2.0, 2.0, 3.0, 3.0, 4.0, 4.0]
        od = {k: [None if v is None or v != v else float(v) for v in d[k]]
              for k in d}
        page = dr._dash_js("dash_rarea_stairs_kept", od,
                           rs[0].data_source._dash_join, rid, {0, 1, 2, 3})
        assert list(page["x"]) == list(d["x"])


def _stairs(cols, style, clip=False):
    """The page's dash_rarea_stairs over rows *cols* (x, y1, y2 in join
    order): ``({"x", "y1", "y2", outline columns: float arrays}, owner)``,
    owner per vertex the row whose own vertex it is, or -1."""
    r = dr._dash_js("dash_rarea_stairs",
                    *[np.asarray(c, dtype=float) for c in cols], style,
                    bool(clip), arrays="numpy")
    out = {k: np.asarray(r[k], dtype=float) for k in ("x", "y1", "y2")}
    for k, v in zip(dr._DASH_RAREA_OUTLINE_COLS, r["o"]):
        out[k] = np.asarray(v, dtype=float)
    return out, np.asarray(r["owner"], dtype=np.int64)


# ===========================================================================
# The zero-area spike (D80 batch 12)
# ===========================================================================

with open(os.path.join(_HERE, "fixtures", "outline_path_truth.json"),
          encoding="utf-8") as _fh:
    _OP = json.load(_fh)

#: The rarea probes of outline_path_truth.json (R00-R06): connect(stepstair)
#: with lo missing in rows 1 and 2, under each alignment, unsorted, turned
#: stairstep and on a subset.
_OP_R = sorted(k for k in _OP if k.startswith("R"))
_OP_CLIPPED = [k for k in _OP_R
               if "lalign(center)" not in _OP[k]["cmd"]
               and "lalign(outside)" not in _OP[k]["cmd"]]


def _op_path(pid):
    """twoway's stroked path of outline_path_truth.json probe *pid*, in
    data units and upright, and the <use> that strokes it."""
    rec = _OP[pid]
    (u,) = [u for u in rec["uses"] if u["stroke"] == "#1a85ff"]
    (sub,) = u["subpaths"]
    fx, fy = rec["fit"]["x"], rec["fit"]["y"]
    pts = [(round(fx[0] + fx[1] * a, 3) + 0.0,
            round(fy[0] + fy[1] * b, 3) + 0.0) for a, b in sub["pts"]]
    if "horizontal" in rec["cmd"]:
        pts = [(b, a) for a, b in pts]
    return pts, u


def _op_frame(pid):
    rec = _OP[pid]
    x = np.arange(1, 9, dtype=float)
    if rec["data"] == "rs":
        x = np.array([1, 3, 2, 5, 4, 7, 6, 8], dtype=float)
    df = pd.DataFrame({"x": x, "lo": x.copy(),
                       "hi": 20 + 4 * np.mod(x, 2)})
    df.loc[[0, 1], "lo"] = np.nan
    m = re.search(r"if x != (\d+)", rec["cmd"])
    if m:
        df = df[df["x"] != float(m.group(1))].reset_index(drop=True)
    return rec, df


def _near(pts, seg, tol=0.01):
    """The points of *pts* within *tol* of segment *seg* and farther than
    *tol* from its first end."""
    a, b = (np.asarray(v, dtype=float) for v in seg)
    d = b - a
    t = np.clip(((pts - a) * d).sum(1) / max((d ** 2).sum(), 1e-18), 0, 1)
    on = np.sqrt(((a + t[:, None] * d - pts) ** 2).sum(1)) <= tol
    far = np.sqrt(((pts - a) ** 2).sum(1)) > tol
    return [tuple(np.round(p, 3)) for p in pts[on & far]]


class TestTheZeroAreaSpike:
    """D80 batch 12 (BUGS.md "rarea under connect(stepstair) with the
    first bound missing at the start strokes a sliver ..."): twoway's
    polygon runs from the first bound's first point out to the previous
    row's x and straight back (outline_path_truth.json R00-R06; S13 of
    rarea_gap_truth.json), a spike of no area.  Its stroke is clipped to
    the polygon under the default inside alignment (R00, R01: 19.44 units
    clipped to the shape), so none of it shows; under lalign(center) (R02:
    9.72 units, unclipped) and lalign(outside) (R03: 19.44 clipped to the
    shape's outside, evenodd) it is drawn whole."""

    def test_the_fixture(self):
        base, _u = _op_path("R00")
        for pid, clip, width in (("R00", "shape", 19.44),
                                 ("R01", "shape", 19.44),
                                 ("R02", "none", 9.72),
                                 ("R03", "evenodd", 19.44)):
            pts, u = _op_path(pid)
            assert pts == base, pid
            assert (u["clip"], u["stroke_width"]) == (clip, width), pid
        for pid in _OP_R:
            assert _OP[pid]["rc"] == 0 and _OP[pid]["lines"] == [], pid
            (sp,) = _spikes(_op_path(pid)[0])
            # One x step long, at the first bound's first point.
            assert abs(sp[0][0] - sp[1][0]) == pytest.approx(1.0), pid

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("pid", _OP_CLIPPED)
    def test_inside_strokes_none_of_it(self, pid, mode):
        rec, df = _op_frame(pid)
        [fig] = _figs(mode, rec, df)[:1]
        self._check_inside(fig, rec, pid, mode)

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("pid", ["R02", "R03"])
    def test_center_and_outside_draw_it(self, pid, mode):
        rec, df = _op_frame(pid)
        [fig] = _figs(mode, rec, df)[:1]
        pts, _u = _op_path(pid)
        mine = _dash_stroke_segs(fig, rec) + _raw_closing(fig, rec)
        assert not _off(_samples(mine), _segs([pts])), (pid, mode)
        assert not _off(_samples(_segs([pts])), mine), (pid, mode)

    def _check_inside(self, fig, rec, pid, mode):
        pts, _u = _op_path(pid)
        spikes = _spikes(pts)
        ring = _segs([pts])
        seen = [q for q in ring if q not in spikes
                and (q[1], q[0]) not in spikes]
        mine = _dash_stroke_segs(fig, rec) + _raw_closing(fig, rec)
        smp = _samples(mine)
        for sp in spikes:
            assert not _near(smp, sp), (pid, mode, sp)
        assert not _off(smp, ring), (pid, mode)
        assert not _off(_samples(seen), mine), (pid, mode)

    @staticmethod
    def _corner_move_spec():
        """lo missing in row 2 alone: no corner before lo's first row is
        built (row 1 has lo); a move to Foreign leaves out x 1, the rows
        of R06 (`if x != 1'), whose corner stands at x 2."""
        rec = _OP["R06"]
        x = np.arange(1, 9, dtype=float)
        df = pd.DataFrame({"x": x, "lo": x.copy(),
                           "hi": 20 + 4 * np.mod(x, 2)})
        df.loc[1, "lo"] = np.nan
        df["foreign"] = (df["x"] != 1.0).astype(float)
        spec = tp._spec(graphs=[("g1", [_plot(rec["cmd"].replace(
            " if x != 1", ""))], {}, {})],
            build_options={"filter": "foreign, type(dropdown)"})
        return rec, spec, df

    @requires_node
    def test_a_move_that_makes_the_corner_saved(self):
        """The saved page's dash_rarea_stairs_kept leaves the corner a
        move makes out of the outline."""
        rec, spec, df = self._corner_move_spec()
        [fig] = _saved_figs(_saved_move(spec, df, ("Select", "Foreign")))[:1]
        self._check_inside(fig, rec, "R06", "saved")


class TestTheClipTwin:

    @requires_node
    @pytest.mark.parametrize("pid", _OP_R)
    def test_the_stairs_twin_clips(self, pid):
        """D80 batch 12: _FILTER_JS's dash_rarea_stairs with clip under
        node equals the engine's, which the build runs, and clip moves only
        the first bound's outline at the corner before y1's first row."""
        rec, df = _op_frame(pid)
        if rec["data"] != "rs":
            df = df.sort_values("x", kind="stable")
        st = "stepstair" if "stepstair" in rec["cmd"] else "stairstep"
        if "horizontal" in rec["cmd"]:
            st = {"stairstep": "stepstair", "stepstair": "stairstep"}[st]
        cols = [df[c].tolist() for c in ("x", "lo", "hi")]
        want, owner = _stairs(cols, st, clip=True)
        plain, _o = _stairs(cols, st)
        oc = dr._DASH_RAREA_OUTLINE_COLS
        for k in ("x", "y1", "y2") + oc[2:]:
            assert np.array_equal(want[k], plain[k], equal_nan=True), k
        moved = np.flatnonzero((want[oc[0]] != plain[oc[0]])
                               | (want[oc[1]] != plain[oc[1]]))
        assert len(moved) == 1, (pid, moved)
        got = run_js(fit_helpers_js() + (
                "const f = (c) => c.map(v => (typeof v === 'number' && "
                "isNaN(v)) ? null : v);\n"
                "const N = (c) => c.map(v => v === null ? NaN : v);\n"
                "const r = dash_rarea_stairs(N(%s), N(%s), N(%s), %s, "
                "true);\n"
                "process.stdout.write(JSON.stringify([f(r.x), f(r.y1), "
                "f(r.y2), r.owner].concat(r.o.map(f))));\n") % (
                    json.dumps([None if v != v else v for v in cols[0]]),
                    json.dumps([None if v != v else v for v in cols[1]]),
                    json.dumps([None if v != v else v for v in cols[2]]),
                    json.dumps(st)))
        for k, g in zip(("x", "y1", "y2"), got[:3]):
            assert g == pytest.approx(list(want[k])), (pid, k)
        assert got[3] == [int(v) for v in owner], pid
        for c, g in zip(oc, got[4:]):
            assert g == pytest.approx(list(want[c])), (pid, c)

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("la, clip", [("", True), ("inside", True),
                                          ("center", False),
                                          ("outside", False)])
    def test_the_layer_clips_inside_only(self, mode, la, clip):
        """map_rarea asks for the clip under stepstair when the outline is
        aligned inside (the scheme's default or lalign(inside)), records
        it for the saved page's rebuild, and reads the outline columns."""
        rec, df = _op_frame("R00")
        o = _options(rec["cmd"])
        if la:
            o["lalign"] = la
        figs, _ = bg._figs(mode, tempfile.mkdtemp(), bg._spec(
            [{"type": "rarea", "yvar1": "lo", "yvar2": "hi", "xvar": "x",
              "options": o}]), df)
        lines = [g for g in figs[0].renderers
                 if "dash_rarea_outline" in (g.tags or [])]
        assert len(lines) == 2
        oc = dr._DASH_RAREA_OUTLINE_COLS
        reads = stroke_field(lines[0], "x")
        assert (reads == oc[0]) is clip, (la, reads)
        jn = getattr(lines[0].data_source, "_dash_join", None)
        if mode == "saved":
            assert jn["kind"] == "rarea_stairs" and jn["clip"] is clip
