"""test_gdot_draw.py -- ``dash graph dot`` as drawn (WP-52, section
52-07).

Each graph is what the dash command stored
(``test/fixtures/gdot_spec_samples.json``,
``scripts/extract_gbar_spec_samples.do`` with GS_SET=dot), drawn on
pages of the module, and held to what Stata drew for the command of the
same id (``test/fixtures/gdot_truth.json``,
``scripts/extract_graph_family_truth.do`` part D, under stcolor).
"""
import json
import os

import pytest

import graph_shapes_helpers as gh
from conftest import mlabel_sets
from legend_box_helpers import SCHEMES

dr, P = gh.dr, gh.P
SCHEME = "stcolor"
#: D89's bound on a place is 2% of the graph; the marks are held to 1%
#: of Stata's picture, 5400 by 3240 units.
DX, DY = 54.0, 32.4
#: The probe whose picture is not this file's to compare mark for mark:
#: by() is test_by_panels'.  (Under stack a variable's marker stands at
#: the sum of its value and those before it on the line: d_stack.)
NOT_COMPARED = {"d_by"}
# The two probes of a negative and a positive y variable are ticked by
# Stata's own _natscale when Stata builds the page (-3,000 to 0); the
# page's model of it, which draws here, counts -4,000 too.
MODEL_SCALE = {"d_negpos", "d_noextneg"}


def _truth():
    with open(os.path.join(os.path.dirname(__file__), "fixtures",
                           "gdot_truth.json"), encoding="utf-8") as fh:
        return json.load(fh)["probes"]


@pytest.fixture(scope="module")
def stata():
    """Stata's picture of every probe dash stored a graph for."""
    samples = gh.family_samples("gdot_spec_samples.json")["samples"]
    return {pid: t for pid, t in _truth().items() if pid in samples}


@pytest.fixture(scope="module")
def drawn(stata):
    """``{id: (figure, notes)}`` of every probe, a page a graph so each
    graph's notes are its own."""
    samples = gh.family_samples("gdot_spec_samples.json")
    out = {}
    for pid in sorted(stata):
        notes = []
        page = gh.family_page([pid], scheme=SCHEME, samples=samples,
                              notes=notes)
        out[pid] = (page.figures.get(pid), notes, page)
    return out


def _layer(fig):
    return gh.shape_renderer(fig)


def _of_series(spec, layer):
    """A marker property of the layer by shape row: a plain value, or
    the series' own through the property's transform."""
    d = layer.data_source.data
    if hasattr(spec, "transform") and spec.transform is not None:
        vals = spec.transform.args["colors"]
        return [vals[int(s) % len(vals)] for s in d[P + "series"]]
    v = getattr(spec, "value", spec)
    return [v] * len(d[P + "series"])


def _stata_marks(t):
    """Stata's markers inside the plot region: ``[(x, y, row)]``; a
    guide's dots (a row of four or more of one look) and the legend's
    keys left out.  Stata writes a square as a rectangle, a plus as
    two lines and a polygon's fill and outline as two marks; the file
    read here does not hold an X's strokes."""
    pr = t["plotregion_px"]
    out = []
    for ln in t["lines"]:
        x = (ln["x1"] + ln["x2"]) / 2
        if ln["y1"] == ln["y2"] and 8 < abs(ln["x2"] - ln["x1"]) < 80 \
                and pr["x0"] - 1 <= x <= pr["x1"] + 1 \
                and pr["y0"] < ln["y1"] < pr["y1"] and any(
                    v["x1"] == v["x2"] and abs(v["x1"] - x) < 1
                    and abs((v["y1"] + v["y2"]) / 2 - ln["y1"]) < 1
                    for v in t["lines"]):
            out.append((x, ln["y1"], {
                "shape": "polygon", "r_line": None, "fill": None,
                "stroke": ln["stroke"], "stroke_width": ln["width"]}))
    for m in t["marks"]:
        if m["n"] >= 4 or m["r"] < 8:
            continue
        for x in m.get("xs") or [m["x0"]]:
            if pr["x0"] - 1 <= x <= pr["x1"] + 1:
                out.append((x, m["cy"], m))
    for q in t["rects"]:
        w, h = q["x1"] - q["x0"], q["y1"] - q["y0"]
        x = (q["x0"] + q["x1"]) / 2
        if 20 < w < 80 and abs(w - h) < 1 and pr["x0"] - 1 <= x <= pr["x1"] + 1:
            out.append((x, (q["y0"] + q["y1"]) / 2, {
                "shape": "polygon", "r_line": None,
                "fill": None if q["fill"] in (None, "none") else q["fill"],
                "stroke": q["stroke"], "stroke_width": q["stroke_width"]}))
    return out


def _places(marks):
    """The places of Stata's markers, one a marker."""
    out = []
    for x, y, _m in marks:
        if not any(abs(x - a) < 0.05 and abs(y - b) < 12 for a, b in out):
            out.append((x, y))
    return sorted(out)


def _stata_guides(t):
    """Stata's guide rows of dots: the rows of small marks, of four or
    more marks of one look, or of small outlined squares."""
    rows = [m for m in t["marks"] if m["r"] < 8 or m["n"] >= 4]
    by_y = {}
    for q in t["rects"]:
        if q["fill"] == "none" and q["x1"] - q["x0"] < 20 \
                and abs((q["x1"] - q["x0"]) - (q["y1"] - q["y0"])) < 1:
            by_y.setdefault(round((q["y0"] + q["y1"]) / 2, 1), []).append(q)
    for y, qs in by_y.items():
        if len(qs) >= 4:
            xs = sorted((q["x0"] + q["x1"]) / 2 for q in qs)
            rows.append({"cy": y, "n": len(qs), "x0": xs[0], "x1": xs[-1],
                         "stroke": qs[0]["stroke"],
                         "stroke_width": qs[0]["stroke_width"]})
    return rows


class TestGdotMarkers:

    def test_markers_equal_stata(self, stata, drawn):
        """Every probe's markers stand where Stata's do: one marker a
        statistic on its line, the first category on top, the lines laid
        out by linegap(), bargap(), outergap() and the over() options,
        the value scale reaching 0 unless exclude0."""
        seen = 0
        for pid, t in sorted(stata.items()):
            if pid in NOT_COMPARED | MODEL_SCALE:
                continue
            fig = drawn[pid][0]
            layer = _layer(fig)
            assert layer._dash_shape_spec["kind"] == "dot", pid
            assert "dash_gdot" in layer.tags, pid
            d, pr = layer.data_source.data, t["plotregion_px"]
            got = sorted((gh.stata_px(fig, pr, x=float(x)),
                          gh.stata_px(fig, pr, y=float(y)))
                         for x, y in zip(d[P + "end"], d[P + "pos"])
                         if x == x)
            want = _places(_stata_marks(t))
            # markers Stata draws on one place are one place in its file
            assert len(got) >= len(want), (pid, len(got), len(want))
            for a, b in ((want, got),) if "msymbol(X)" in t["cmd"] else (
                    (want, got), (got, want)):
                for g in a:
                    near = min(b, key=lambda q: abs(q[0] - g[0]) / DX
                               + abs(q[1] - g[1]) / DY)
                    assert abs(near[0] - g[0]) <= DX and \
                        abs(near[1] - g[1]) <= DY, (pid, g, near)
            seen += len(got)
        assert seen > 800

    def test_markers_per_yvar_follow_the_scheme(self, stata, drawn):
        """A marker is the scheme's plot symbol at its plot size in the
        series' colour, outlined at linewidth p; marker(#, ...)
        changes series #'s symbol, colours, size and outline, a hollow
        symbol has no fill, and pcycle() cycles the looks (every probe
        whose markers Stata drew as circles or polygons)."""
        seen = set()
        for pid, t in sorted(stata.items()):
            if pid in NOT_COMPARED | MODEL_SCALE:
                continue
            fig = drawn[pid][0]
            layer = _layer(fig)
            g, d, pr = layer.glyph, layer.data_source.data, t["plotregion_px"]
            look = list(zip(*[_of_series(getattr(g, k), layer) for k in (
                "marker", "size", "fill_color", "fill_alpha", "line_color",
                "line_width")]))
            marks = _stata_marks(t)
            # a shape dash draws itself is defined on the layer
            assert {m for m, *_rest in look if str(m).startswith("@")} <= \
                set(g.defs or {}), pid
            for i, v in enumerate(d[P + "value"]):
                if v != v:
                    continue
                x = gh.stata_px(fig, pr, x=float(d[P + "end"][i]))
                y = gh.stata_px(fig, pr, y=float(d[P + "pos"][i]))
                marker, size, fill, falpha, line, lw = look[i]
                near = [m for mx, my, m in marks
                        if abs(mx - x) <= DX and abs(my - y) <= DY]
                if marker == "x":
                    continue
                assert near, (pid, i)
                hollow = falpha == 0
                # Stata draws a filled symbol as a fill and an outline,
                # and a polygon's two as marks of their own.
                fits = [m for m in near if
                        (m["shape"] == "circle") == (marker == "circle")
                        and (m["stroke"] or m["fill"]) == line
                        and (hollow or (m["fill"] or fill) == fill)
                        and not (hollow and m["fill"])]
                assert fits, (pid, i, look[i], near)
                m = fits[0]
                if m["stroke_width"] is not None:
                    assert gh.px_units(lw) == pytest.approx(
                        m["stroke_width"], abs=0.5), (pid, i)
                if m["shape"] == "circle" and m["r_line"] is not None:
                    assert gh.px_units(size) / 2 == pytest.approx(
                        m["r_line"], abs=1.0), (pid, i)
                seen.add((marker, hollow, fill))
        assert len(seen) > 15

    def test_legend_and_labels(self, stata, drawn):
        """One y variable has no legend; several have a key a series,
        the series' label beside its marker.  blabel() writes each
        marker's value beside it, the label gap from the marker's
        centre, and a (meanci) statistic's interval is drawn."""
        keyed = 0
        for pid, t in sorted(stata.items()):
            if pid in NOT_COMPARED:
                continue
            fig = drawn[pid][0]
            layer = _layer(fig)
            pr = t["plotregion_px"]
            labels = layer._dash_shape_axis["series"]["labels"]
            keys = layer._dash_shape_keys
            assert [k[0] for k in keys] == labels, pid
            marks = layer.glyph
            for i, (_text, sw) in enumerate(keys):
                for prop in ("marker", "fill_color", "line_color"):
                    spec = getattr(marks, prop)
                    want = (spec.transform.args["colors"][i]
                            if getattr(spec, "transform", None) is not None
                            else getattr(spec, "value", spec))
                    got = getattr(sw.glyph, prop)
                    assert getattr(got, "value", got) == want, (pid, i, prop)
            for lg in fig.legend if len(keys) > 1 else ():
                # Stata keys a series by its marker at the marker's own
                # width, not in a symxsize() box (pair gdot-yvars)
                kinds = {v[0] for v in (getattr(lg, "_dash_key_info", None)
                                        or {}).values()}
                assert kinds <= {"marker"}, (pid, kinds)
                keyed += bool(kinds)
            texts = [x for x in t["texts"] if x["role"] is None
                     and x["anchor"] is None and x["size"] < 100]
            sets = mlabel_sets(fig)
            if pid.startswith("d_blabel") and texts:
                assert sets, pid
                d = layer.data_source.data
                lab = sets[0]
                if pid in ("d_blabel", "d_blabelf", "d_blabelgap"):
                    # Outside: the text starts the gap right of the value.
                    for i, v in enumerate(d[P + "value"]):
                        x = gh.stata_px(fig, pr, x=float(v)) \
                            + gh.px_units(lab.glyph.x_offset)
                        y = gh.stata_px(fig, pr, y=float(d[P + "pos"][i]))
                        near = min(texts, key=lambda q: abs(q["y"] - y))
                        assert near["x"] == pytest.approx(x, abs=DX), pid
                    assert gh.units(lab.glyph.text_font_size) == \
                        pytest.approx(texts[0]["size"], rel=0.1), pid
            elif not pid.startswith("d_blabel"):
                assert not sets, pid
            caps = sorted(ln["x1"] for ln in t["lines"]
                          if ln["stroke"] == "#a0a0a0"
                          and ln["x1"] == ln["x2"])
            if pid.startswith("d_ci") and caps:
                d = layer.data_source.data
                ends = sorted(
                    gh.stata_px(fig, pr, x=float(v))
                    for c in ("ci_lo", "ci_hi") for v in d[P + c] if v == v)
                assert len(ends) == len(caps), pid
                for a, b in zip(ends, caps):
                    assert a == pytest.approx(b, abs=DX), pid
                assert layer._dash_shape_ci.line_color == "#a0a0a0", pid
        assert keyed > 5

    def test_hover_and_recount_come_from_the_engine(self, stata, drawn):
        """A dot's tooltip names its group, the statistic with its name
        and the rows behind it; the layer carries each dot's member rows
        for selection; and the page's recount for the rows kept by
        foreign == 1 gives the values of Stata's graph of those rows
        (d_if) on the build's five lines, in their order."""
        import numpy as np
        fig = drawn["d_base"][0]
        layer = _layer(fig)
        sp, axis = layer._dash_shape_spec, layer._dash_shape_axis
        assert dr._dash_shape_hover(axis, sp) == [
            ("Repair record 1978", "@{%sg1}" % P),
            ("mean of mpg", "@{%stext}" % P), ("rows", "@{%sn}" % P)]
        d = layer.data_source.data
        assert sorted(len(m) for m in d[P + "members"]) == [2, 8, 11, 18, 30]
        data = gh.family_samples("gdot_spec_samples.json")["data"]
        fr = {k: np.array([np.nan if v is None else v for v in vs],
                          dtype=float) for k, vs in data.items()
              if not any(isinstance(v, str) for v in vs)}
        n = len(fr["foreign"])
        fr[gh.ROW_ID] = list(range(1000, 1000 + n))
        shapes, ax = dr._dash_agg_shapes(fr, sp)
        keep = dr._dash_shapes_keep(shapes, ax, dr._DASH_RP)
        ids = [fr[gh.ROW_ID][i] for i in range(n) if fr["foreign"][i] == 1]
        got, gax = dr._dash_agg_shapes(fr, dict(sp, keep=keep, rows=ids))
        assert got[P + "pos"] == shapes[P + "pos"]
        assert gax["levels"] == ax["levels"]
        t = stata["d_if"]
        ticks = {x["text"]: x["x"] for x in t["texts"]
                 if x["role"] == "vtick" and x["text"].isdigit()}
        unit = (ticks["25"] - ticks["0"]) / 25.0
        want = sorted((m["x0"] - ticks["0"]) / unit
                      for _x, _y, m in _stata_marks(t))
        # Stata's fresh graph has three lines, top to bottom 3, 4, 5.
        vals = [v for _p, v in sorted(zip(got[P + "pos"], got[P + "value"]))]
        kept = [v for v in vals if v == v]
        assert len(kept) == 3 and len(vals) == 5
        assert sorted(kept) == pytest.approx(want, abs=0.02)


class TestGdotGuide:

    def test_guide_equals_stata(self, stata, drawn):
        """Every line of the graph has its guide under the markers, a
        category with no value included: ndots() + 1 dots across the
        plot (Stata leaves the last out of some pictures), a line, or a
        rectangle rwidth() tenths of a slot high; noextendline keeps
        it between the scale's margins; lowextension() and
        highextension() move its ends, as far as the plot's edge."""
        kinds = set()
        for pid, t in sorted(stata.items()):
            if pid in NOT_COMPARED:
                continue
            fig, notes = drawn[pid][0], drawn[pid][1]
            layer = _layer(fig)
            pr = t["plotregion_px"]
            width = pr["x1"] - pr["x0"]
            g = layer._dash_gdot_guide
            opts = layer_options(drawn[pid][2], pid)
            kind = opts.get("linetype") or "dot"
            ndots = int(opts.get("ndots", 100))
            lines = sorted({float(v) for v in
                            layer.data_source.data[P + "pos"] if v == v})
            ys = [gh.stata_px(fig, pr, y=y) for y in lines]
            if kind == "dot" and ndots < 1:
                assert g is None and not _stata_guides(t), pid
                continue
            assert g is not None and gh.dr._DASH_GDOT_GUIDE_TAG in g.tags, pid
            rends = list(fig.renderers)
            assert rends.index(g) < rends.index(layer), pid
            assert g.x_range_name == gh.dr._DASH_GDOT_GUIDE_RANGE, pid
            rng = fig.extra_x_ranges[g.x_range_name]
            assert (rng.start, rng.end) == (0.0, 1.0), pid
            d = g.data_source.data
            at = lambda f: pr["x0"] + float(f) * width  # noqa: E731
            beyond = any("lowextension() and highextension()" in n
                         for n in notes)
            if kind == "dot":
                rows = [m for m in _stata_guides(t)]
                assert len(rows) == len(lines), (pid, len(rows), len(lines))
                count = len(d["x"]) // len(lines)
                if not any(k in opts for k in ("lowextension",
                                               "highextension")):
                    assert count == ndots + 1, pid
                lo, hi = min(d["x"]), max(d["x"])
                for m, y in zip(sorted(rows, key=lambda m: m["cy"]),
                                sorted(ys)):
                    assert m["cy"] == pytest.approx(y, abs=DY), pid
                    assert gh.px_units(g.glyph.line_width) == pytest.approx(
                        m["stroke_width"], abs=0.5), pid
                    assert g.glyph.line_color == m["stroke"], pid
                    if beyond:
                        # Stata's dots go on past the plot's edge
                        assert m["n"] > ndots, (pid, m["n"])
                        continue
                    # lines a negative linegap() lays on one place are
                    # one row of Stata's file
                    k = max(1, round(m["n"] / count))
                    assert m["n"] in (k * (count - 1), k * count), (
                        pid, m["n"])
                    step = (at(hi) - at(lo)) / (count - 1)
                    assert m["x0"] == pytest.approx(at(lo), abs=DX), pid
                    assert m["x1"] == pytest.approx(
                        at(hi) - (step if m["n"] % count else 0),
                        abs=DX), pid
            elif kind == "line":
                # a dashed line is its dashes in Stata's file
                by_y = {}
                for ln in t["lines"]:
                    if ln["y1"] == ln["y2"] and pr["y0"] + 1 < ln["y1"] \
                            < pr["y1"] - 1:
                        q = by_y.setdefault(ln["y1"], dict(ln, parts=0))
                        q["parts"] += 1
                        ends = (q["x1"], q["x2"], ln["x1"], ln["x2"])
                        q["x1"], q["x2"] = min(ends), max(ends)
                rows = sorted((q for q in by_y.values()
                               if q["x2"] - q["x1"] > width / 4),
                              key=lambda ln: ln["y1"])
                assert len(rows) == len(lines), (pid, len(rows), len(lines))
                for ln, y, x0, x1 in zip(rows, sorted(ys), d["x0"],
                                         d["x1"]):
                    assert ln["y1"] == pytest.approx(y, abs=DY), pid
                    assert min(ln["x1"], ln["x2"]) == pytest.approx(
                        at(x0), abs=DX), pid
                    assert max(ln["x1"], ln["x2"]) == pytest.approx(
                        at(x1), abs=DX), pid
                    assert g.glyph.line_color == ln["stroke"], pid
                    assert gh.px_units(g.glyph.line_width) == pytest.approx(
                        ln["width"], rel=0.05), pid
                    assert bool(g.glyph.line_dash) == bool(
                        ln["dash"] or ln["parts"] > 1), pid
            else:
                rows = sorted((q for q in t["rects"] if q["fill"] not in (
                    None, "none") and pr["y0"] < q["y0"] and q["y1"]
                    < pr["y1"] and q["x1"] - q["x0"] > width / 4
                    and q["x1"] <= pr["x1"] + width),
                    key=lambda q: q["y0"])
                assert len(rows) == len(lines), (pid, len(rows), len(lines))
                for q, y0, y1, x0, x1 in zip(rows, d["y0"], d["y1"],
                                             d["x0"], d["x1"]):
                    top = gh.stata_px(fig, pr, y=y0)
                    bot = gh.stata_px(fig, pr, y=y1)
                    assert (q["y0"] + q["y1"]) / 2 == pytest.approx(
                        (top + bot) / 2, abs=DY), pid
                    assert abs(bot - top) == pytest.approx(
                        q["y1"] - q["y0"], abs=12), pid
                    assert q["x0"] == pytest.approx(at(x0), abs=DX), pid
                    assert q["x1"] == pytest.approx(at(x1), abs=DX), pid
                    assert g.glyph.fill_color == q["fill"], pid
            ends = [q[k] for q in rows for k in ("x0", "x1", "x2")
                    if k in q]
            assert beyond == (min(ends) < pr["x0"] - 1
                              or max(ends) > pr["x1"] + 1), pid
            kinds.add((kind, ndots if kind == "dot" else 0, beyond))
        assert {k[0] for k in kinds} == {"dot", "line", "rectangle"}
        assert len(kinds) > 8

    def test_by_panels(self, stata, drawn):
        """Under by() each panel has its guide and its markers, on every
        category of the whole graph."""
        figs = drawn["d_by"][2].figures
        panels = [figs["d_by__by__%d" % k] for k in range(2)]
        assert len(figs) == 2
        for f in panels:
            # Stata labels the lines of every panel (pair gdot-by)
            assert all(a.visible for a in f.yaxis), f.name
            layer = _layer(f)
            lines = {float(v) for v in layer.data_source.data[P + "pos"]}
            assert len(lines) == 5
            assert len(layer._dash_gdot_guide.data_source.data["x"]) == 505


def layer_options(page, pid):
    """The gb_opts of graph *pid*'s plot, as dash stored them."""
    S = gh.family_samples("gdot_spec_samples.json")
    return S["samples"][pid]["graph"]["plots"][0]["options"].get(
        "gb_opts") or {}


class TestGdotOptions:

    def test_axes_equal_stata(self, stata, drawn):
        """The category labels stand beside their lines and the value
        axis is ticked as Stata ticks it, with no grid unless
        ylabel(, grid) asks for one."""
        for pid, t in sorted(stata.items()):
            if pid in NOT_COMPARED | MODEL_SCALE:
                continue
            fig = drawn[pid][0]
            layer = _layer(fig)
            pr = t["plotregion_px"]
            # a probe with minor ticks came without its texts' roles
            vt = [x for x in t["texts"] if x["role"] == "vtick"] or [
                x for x in t["texts"] if x["anchor"] == "middle"
                and x["text"].lstrip("-").isdigit()]
            ticks = [x for x in vt if x["y"] == min(q["y"] for q in vt)]
            assert not [ln for ln in t["lines"] if ln["x1"] == ln["x2"]
                        and pr["x0"] + 1 < ln["x1"] < pr["x1"] - 1
                        and abs(ln["y2"] - ln["y1"]) > 1000], pid
            assert all(g.grid_line_color is None and g.visible
                       and g.minor_grid_line_color is None
                       for g in fig.xgrid) or not any(
                           g.visible for g in fig.xgrid), pid
            axis = fig.below[0] if fig.below else fig.above[0]
            ticker = axis.ticker
            if not hasattr(ticker, "ticks"):
                ticker = ticker.args["base"]
            got = [gh.stata_px(fig, pr, x=float(v)) for v in ticker.ticks
                   ] if axis.visible else []
            want = sorted(x["x"] for x in ticks)
            assert len(got) == len(want), (pid, got, want)
            for a, b in zip(sorted(got), want):
                assert a == pytest.approx(b, abs=DX), (pid, got, want)

    def test_notes(self, drawn):
        """What dash cannot draw is said: the part of a guide beyond
        the plot's edge, and a size Stata does not know in Stata's
        words."""
        assert any("lowextension() and highextension()" in n
                   for n in drawn["d_low"][1])
        assert not any("lowextension() and highextension()" in n
                       for n in drawn["d_lowneg"][1])
        assert any("named style abc not found in class gsize" in n
                   for n in drawn["d_rwbad"][1])

    def test_size_note_counts_the_guide(self):
        """Over the soft cap dash notes the markers and the guide's
        dots together, and draws them."""
        samples = gh.family_samples("gdot_spec_samples.json")
        spec, df, labels = gh.family_spec(["d_base"], scheme=SCHEME,
                                          samples=samples)
        spec["build_options"]["limits"] = {"bar_shapes": 100}
        notes = []
        page = gh.render(spec, df, notes=notes, **labels)
        layer = _layer(page.figures["d_base"])
        assert any(n == "dash: 505 dots may be slow in the browser "
                   "(over 100)" for n in notes), notes
        assert len(layer._dash_gdot_guide.data_source.data["x"]) == 505

    def test_scheme_entries(self):
        """Every shipped scheme's file carries graph dot's keys (WP-53
        SC-1) and the parser reads them."""
        for name in ("stcolor", "s2color", "economist"):
            want = SCHEMES[name]["dot"]
            assert want["written"]
            page = gh.family_page(["d_base"], scheme=name,
                                  samples=gh.family_samples(
                                      "gdot_spec_samples.json"))
            sp = page.scheme
            assert sp.dot_gap == want["gap"] == -100
            assert sp.dot_group_gap == want["group_gap"]
            assert sp.dot_supgroup_gap == want["supgroup_gap"]
            assert sp.dot_outer_gap == want["outer_gap"]
            assert sp.dot_num_dots == int(
                want["keys"]["numstyle dot_num_dots"])
            assert sp.dot_area_color == want["keys"]["color dot_area"]
            assert sp.dot_rectangle_rs == pytest.approx(0.46296, abs=1e-4)
            # The categories stand on the left under every scheme; the
            # value axis is above under `yesno swap_dot_scaleaxis yes'
            # and has a grid under `axisstyle dot_scale_horiz
            # horizontal_withgrid' (economist: pair sch-economist-dot).
            fig = page.figures["d_base"]
            swap = want["keys"]["yesno swap_dot_scaleaxis"] == "yes"
            grid = want["keys"]["axisstyle dot_scale_horiz"].endswith(
                "withgrid")
            assert (name == "economist") == swap == grid
            kind = want["keys"]["dottypestyle dot"]
            assert sp.dot_type == kind == (
                "rectangle" if name == "economist" else "dot")
            guide = type(gh.shape_renderer(fig)._dash_gdot_guide.glyph)
            assert (guide.__name__ == "Quad") == (kind == "rectangle")
            cats = gh.shape_renderer(fig)._dash_shape_axes
            assert all(a in fig.left for a in cats)
            assert (fig.xaxis[0] in fig.above) == swap
            assert (fig.xaxis[0] in fig.below) != swap
            assert (fig.xgrid[0].grid_line_color is not None) == grid
            # economist's with-grid value axis has no line and no tick;
            # the categories' axis has its line under every scheme.
            assert (fig.xaxis[0].axis_line_color is None) == swap
            assert cats[0].axis_line_color == sp.axis_line_color
