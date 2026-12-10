"""A command form after a filter move, read in headless Chrome (WP-54
TR-54.6, D113): the saved page counts the command's columns again over
the kept rows with the function the build ran, for every layer, and the
table follows.  Without Chrome these tests skip.
"""
import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import responsive_probe  # noqa: E402
import cmd_forms_helpers as cf  # noqa: E402
from range_probe import RangeProbe  # noqa: E402
from server_layer_defects_helpers import _DF, make_spec, standalone  # noqa: E402

if responsive_probe.find_chrome() is None:
    pytest.skip("headless Chrome is not installed (set DASH_CHROME); "
                "the browser check is skipped", allow_module_level=True)

# Headless Chrome: the release tier (WP-30 D), never the batch gate.
pytestmark = pytest.mark.release

_P = dr._DASH_RP + "_"

#: Each command layer's glyph, row count and reference column, and the
#: table's row count.
_READ = r"""
(() => { const all = [...Bokeh.documents[0]._all_models.values()];
 const f = all.filter(m => m.type === 'Plot' || m.type === 'Figure')[0];
 const rs = f.renderers.filter(r => r.data_source.data['%(P)sref'] !== undefined);
 return JSON.stringify({
   layers: rs.map(r => [r.glyph.type, r.data_source.get_length(),
                        Array.from(r.data_source.data['%(P)sref']),
                        Array.from(r.data_source.data['%(P)sq'])]),
   table: all.filter(m => m.type === 'DataTable').map(t => t.source.get_length())}); })()
""" % {"P": _P}

_MOVE = cf.MOVE_FILTER


_PL = ["Scatter", "Line"]


@pytest.mark.parametrize("key,plots,cols,glyphs", [
    ("c_quantile", cf.quantile_plots(), ("ref", "q"), _PL),
    ("c_qnorm", cf.prob_plots("qnorm"), ("x", "y"), _PL),
    ("c_pnorm", cf.prob_plots("pnorm"), ("x", "y"), _PL),
    ("c_qchi", cf.prob_plots("qchi", df="2"), ("x", "y"), _PL),
    ("c_pchi", cf.prob_plots("pchi", df="2"), ("x", "y"), _PL),
    ("c_qqplot", cf.pair_plots("c_qqplot", {
        "var": "mpg", "xvar": "weight", "also": "weight"}), ("x", "y"), _PL),
    ("c_symplot", cf.pair_plots("c_symplot", {"var": "mpg"}), ("x", "y"),
     _PL),
    # spikes are no rows of a table
    ("c_spikeplot", cf.spike_plots(round="5"), ("x", "y"), ["Segment"]),
    # the labelled points: the labels are counted again with them
    ("c_grmeanby", cf.grmeanby_plots(factors="foreign price")[1:],
     ("x", "y"), ["Scatter", "Text"]),
    # the dots and the mean's row are stacked again from the kept rows
    ("c_dotplot", cf.dotplot_plots(over="foreign", stat="mean"), ("x", "y"),
     ["Scatter", "Scatter"]),
])
def test_a_filter_move_counts_every_layer_again(tmp_path, key, plots, cols,
                                                glyphs):
    spec = make_spec(plots, build_options={"filter": "foreign"},
                     graph_options={"legend": "off", "table": "on"})
    _figs, html, _said = standalone(tmp_path, spec)
    page = tmp_path / "q.html"
    page.write_text(html, encoding="utf-8")
    read = _READ.replace(_P + "ref", _P + cols[0]).replace(
        _P + "q", _P + cols[1])

    def want(frame):
        got = dr._dash_cmd_data(
            key,
            dict({c: frame[c] for c in frame.columns},
                 **{dr._ROW_ID_COLUMN: range(len(frame))}),
            dict(plots[0]["options"]["cm"], rows=None))
        return got[_P + cols[0]], got[_P + cols[1]]

    with RangeProbe(str(page)) as p:
        p.wait_settled(3)
        before = json.loads(p._eval(read))
        p._eval(cf.MOVE_FILTER)
        p.wait_settled(3)
        after = json.loads(p._eval(read))
        errors = p.js_errors()
    assert not errors, errors
    assert [k for k, *_ in before["layers"]] == glyphs
    a, b = want(_DF)
    for _kind, n, got_a, got_b in before["layers"]:
        assert (n, got_a, got_b) == (len(b), a, b)
    kept = _DF[_DF["foreign"] == 1]
    a, b = want(kept)
    assert 0 < len(b) < len(_DF)
    for _kind, n, got_a, got_b in after["layers"]:
        assert (n, got_a, got_b) == (len(b), a, b)
    if "Scatter" in glyphs:
        assert after["table"] == [len(b)]


#: The histogram command's page-computed columns and its kdensity
#: curve's area under the line.
_READ_H = r"""
(() => { const all = [...Bokeh.documents[0]._all_models.values()];
 const f = all.filter(m => m.type === 'Plot' || m.type === 'Figure')[0];
 const col = (k) => { const r = f.renderers.find(r => r.data_source.data[k] !== undefined);
   return r ? Array.from(r.data_source.data[k]) : null; };
 const kd = f.renderers.find(r => r.glyph.type === 'Line'
   && r.data_source.data.x !== undefined && r.data_source.data.y !== undefined);
 const x = Array.from(kd.data_source.data.x), y = Array.from(kd.data_source.data.y);
 let area = 0;
 for (let i = 1; i < x.length; i++) area += (x[i] - x[i - 1]) * (y[i] + y[i - 1]) / 2;
 return JSON.stringify({normal: col('%(P)snormal'), h: col('%(P)sh'),
                        bx: col('%(P)sbx'), area: area}); })()
""" % {"P": _P}


def test_a_histogram_commands_layers_follow_the_kept_rows(tmp_path):
    """dash histogram, frequency normal kdensity addlabels after a move:
    the normal curve and the labels are counted over the kept rows, and
    twoway's own kdensity curve keeps the area of the kept rows' bars."""
    # area(): the count times the bin width, as the command writes it.
    plots = cf.histogram_plots(
        area=repr(float(_DF["mpg"].notna().sum()) * 3.625))
    spec = make_spec(plots, build_options={"filter": "foreign"})
    _figs, html, _said = standalone(tmp_path, spec)
    page = tmp_path / "h.html"
    page.write_text(html, encoding="utf-8")

    def want(frame, k):
        cm = dict(plots[k]["options"]["cm"], rows=None)
        return dr._dash_cmd_data(
            "c_histogram",
            {"mpg": frame["mpg"], dr._ROW_ID_COLUMN: range(len(frame))}, cm)

    with RangeProbe(str(page)) as p:
        p.wait_settled(3)
        before = json.loads(p._eval(_READ_H))
        p._eval(_MOVE)
        p.wait_settled(3)
        after = json.loads(p._eval(_READ_H))
        errors = p.js_errors()
    assert not errors, errors
    kept = _DF[_DF["foreign"] == 1]
    for got, frame in ((before, _DF), (after, kept)):
        assert got["normal"] == pytest.approx(want(frame, 2)[_P + "normal"])
        assert got["h"] == want(frame, 3)[_P + "h"]
        assert got["bx"] == want(frame, 3)[_P + "bx"]
    n_all, n_kept = _DF["mpg"].notna().sum(), kept["mpg"].notna().sum()
    assert 0 < n_kept < n_all
    assert after["area"] / before["area"] == pytest.approx(
        n_kept / n_all, rel=0.2)


#: Every lpoly layer's glyph and the command columns its source holds.
_READ_L = r"""
(() => { const all = [...Bokeh.documents[0]._all_models.values()];
 const f = all.filter(m => m.type === 'Plot' || m.type === 'Figure')[0];
 const P = '%(P)s';
 return JSON.stringify(f.renderers
   .filter(r => r.data_source.data[P + 'gx'] !== undefined)
   .map(r => { const o = {kind: r.glyph.type};
     for (const c of ['gx', 'lo', 'hi', 's']) {
       const v = r.data_source.data[P + c];
       if (v !== undefined) o[c] = Array.from(v, t => Number.isFinite(t) ? t : null);
     } return o; })); })()
""" % {"P": _P}


def test_an_lpoly_commands_band_and_smooth_follow_the_kept_rows(tmp_path):
    """dash lpoly mpg weight [aw=price], ci after a move: the band's fill
    and both its outlines, and the smooth, hold the function's columns
    over the kept rows, counted with their weights."""
    plots = cf.lpoly_plots()
    spec = make_spec(plots, build_options={"filter": "foreign"})
    _figs, html, _said = standalone(tmp_path, spec)
    page = tmp_path / "l.html"
    page.write_text(html, encoding="utf-8")
    with RangeProbe(str(page)) as p:
        p.wait_settled(3)
        p._eval(_MOVE)
        p.wait_settled(3)
        after = json.loads(p._eval(_READ_L))
        errors = p.js_errors()
    assert not errors, errors
    kept = _DF[_DF["foreign"] == 1]
    frame = {c: kept[c].to_numpy(float) for c in ("mpg", "weight", "price")}
    frame[dr._ROW_ID_COLUMN] = range(len(kept))
    want = {k: dr._dash_cmd_data("c_lpoly", dict(frame), dict(
        plots[k]["options"]["cm"], rows=None)) for k in (0, 2)}
    assert any(v is not None for v in want[0][_P + "lo"])
    kinds = [r["kind"] for r in after]
    assert kinds.count("VArea") == 1 and kinds.count("Line") == 3
    for r in after:
        band = any(v is not None for c in ("lo", "hi") for v in r.get(c, ()))
        for c in ("gx", "lo", "hi") if band else ("gx", "s"):
            if c in r:
                assert r[c] == pytest.approx(want[0 if band else 2][_P + c]), \
                    (r["kind"], c)


#: Every panel's page-counted columns: the points' values and the normal
#: curve's heights, in the figures' order.
_READ_LADDER = r"""
(() => { const all = [...Bokeh.documents[0]._all_models.values()];
 const fs = all.filter(m => m.type === 'Plot' || m.type === 'Figure');
 const col = (f, k) => { const r = f.renderers.find(r => r.data_source.data[k] !== undefined);
   return r ? Array.from(r.data_source.data[k]) : null; };
 return JSON.stringify(fs.map(f => [col(f, '%(P)sy'), col(f, '%(P)snormal')])
   .filter(p => p[0] !== null || p[1] !== null)); })()
""" % {"P": _P}


@pytest.mark.parametrize("command,col", [("qladder", "y"),
                                         ("gladder", "normal")])
def test_a_ladders_panels_are_counted_again(tmp_path, command, col):
    """dash gladder, dash qladder (WP-54 54-11): after a filter move each
    transformation's panel is counted again from the kept rows of its own
    column -- the points' values, the normal curve's heights."""
    codes = ("cubic", "log", "inverse")
    plots = cf.ladder_plots(command, "mpg", _DF["mpg"], bins=3, codes=codes)
    spec = make_spec(plots, build_options={"filter": "foreign"},
                     graph_options={"xtitle": '""', "ytitle": '""'})
    _figs, html, _said = standalone(tmp_path, spec)
    page = tmp_path / "l.html"
    page.write_text(html, encoding="utf-8")

    def want(frame):
        out = []
        for code in codes:
            name = dr._dash_ladder_name("mpg", code)
            cm = [p for p in plots
                  if p["options"]["cm"]["lad"] == code][-2 if col == "y"
                                                       else -1]
            got = dr._dash_cmd_data(
                "c_qnorm" if col == "y" else "c_histogram",
                {name: dr._dash_ladder_values(frame["mpg"], code),
                 dr._ROW_ID_COLUMN: range(len(frame))},
                dict(cm["options"]["cm"], var=name, rows=None))
            out.append(got[_P + col])
        return out

    with RangeProbe(str(page)) as p:
        p.wait_settled(3)
        before = json.loads(p._eval(_READ_LADDER))
        p._eval(cf.MOVE_FILTER)
        p.wait_settled(3)
        after = json.loads(p._eval(_READ_LADDER))
        errors = p.js_errors()
    assert not errors, errors
    at = 0 if col == "y" else 1
    kept = _DF[_DF["foreign"] == 1]
    assert 0 < len(kept) < len(_DF)
    for read, frame in ((before, _DF), (after, kept)):
        assert len(read) == len(codes)
        for got, exp in zip(read, want(frame)):
            assert got[at] == pytest.approx(list(exp), rel=1e-12)
