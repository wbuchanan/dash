"""graph_shapes_helpers.py -- what the shape engine's tests share (WP-52
SE-1..SE-5): Stata's measured answers
(``test/fixtures/gbar_stats_truth.json``, written by
``scripts/extract_gbar_stats_truth.do``, and
``graph_family_geometry_truth.json``), the data they were taken of, and
the specs that say each measured ``graph bar`` command in the engine's
terms.
"""
import json
import math
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))

import dash_render as dr  # noqa: E402

P = dr._DASH_RP + "_"
SEP = "\x1f"
ROW_ID = dr._ROW_ID_COLUMN


def truth(name="gbar_stats_truth.json"):
    """Stata's statistics, orders and filtered answers (or the fixture
    *name*)."""
    with open(os.path.join(_HERE, "fixtures", name),
              encoding="utf-8") as fh:
        return json.load(fh)


def geometry(scheme="s2color"):
    """Stata's bar places under *scheme*, by command id."""
    with open(os.path.join(_HERE, "fixtures",
                           "graph_family_geometry_truth.json"),
              encoding="utf-8") as fh:
        return {k: dict(v[scheme], cmd=v["cmd"])
                for k, v in json.load(fh)["commands"].items()}


def option_geometry():
    """Stata's picture of every option probe of graph bar and graph hbar
    under stcolor, by probe id (scripts/extract_graph_family_truth.do,
    part P): the plot region, every rectangle, line, text and text box."""
    with open(os.path.join(_HERE, "fixtures",
                           "gbar_option_geometry_truth.json"),
              encoding="utf-8") as fh:
        return json.load(fh)["probes"]


def option_cases(path, family="bar"):
    """Write graph bar's option cases to *path* for the cscript's block
    S06 GB-2 (or, with *family* ``"dot"``, graph dot's for block S07
    GD-1, every one under the id Q5207-3), one a line as
    ``<id> <rc> <Stata's line> @ <command>``, from
    ``gbar_options_truth.json`` or ``gdot_options_truth.json`` (never a
    typed list):

    Q5206-20  every option at its shortest and its full spelling, with
              the fixture's value where it takes one: rc 0;
    Q5206-21  one letter less than the shortest spelling, where no other
              option answers to it: r(198);
    Q5206-22  an option that needs a value given bare, and one that
              takes none given a value: Stata's code and line; every
              suboption of bar(), blabel(), ciline(), over(), its
              axis() and label(), and yvaroptions() at its shortest
              spelling: Stata's code; and every name Stata refuses
              there: r(198) with Stata's line for the first of each.

    For graph dot the lines end with every probe of ``gdot_truth.json``
    that Stata refused, or answered with the note of a linetype() it
    does not know: its code and its line.  (A size Stata does not know
    is noted when the graph is drawn, as every size is.)

    name(), saving() and by() are left to their own cases.  Returns the
    number of lines."""
    word = "g" + family
    with open(os.path.join(_HERE, "fixtures", word + "_options_truth.json"),
              encoding="utf-8") as fh:
        fam = json.load(fh)["families"][family]
    ids = ["Q5206-20", "Q5206-21", "Q5206-22"] if family == "bar" \
        else ["Q5207-3"] * 3
    base = word + " price mpg, over(rep78) %s name(q5206o, replace)"
    rows = [o for o in fam["options"]
            if o["name"] not in ("name", "saving", "by")]
    out = []

    def typed(o, spell):
        return spell + ("(%s)" % o["value"] if o["takes_value"] == "required"
                        else "")

    for o in rows:
        for spell in dict.fromkeys((o["min"], o["name"])):
            out.append(ids[0] + " 0 @ " + base % typed(o, spell))
        short = o["min"][:-1]
        if short and not any(q["name"].startswith(short)
                             and len(short) >= len(q["min"])
                             for q in fam["options"]):
            out.append(ids[1] + " 198 @ " + base % typed(o, short))
        if o["takes_value"] == "required":
            out.append("%s %d %s @ %s" % (
                ids[2], o["rc_bare"], o["line_bare"], base % o["name"]))
        else:
            out.append("%s %d %s @ %s" % (
                ids[2], o["rc_value"], o["line_bad"],
                base % (o["name"] + "(1)")))
    for key, refused in fam["subopts_refused"].items():
        cmd = refused["command"].replace("graph %s " % family, word + " ", 1) \
            + " name(q5206o, replace)"
        for o in fam["subopts"][key]:
            text = o["min"] + ("(%s)" % o["value"]
                               if o.get("value") is not None else "")
            out.append("%s %d @ %s" % (
                ids[2], o["rc_value"] if o.get("value") is not None
                else o["rc_bare"], cmd.replace("{S}", text)))
        for i, name in enumerate(refused["names"]):
            out.append("%s 198 %s @ %s" % (
                ids[2], refused["line"].replace("<name>", name) if i == 0 else "",
                cmd.replace("{S}", name)))
    if family == "dot":
        with open(os.path.join(_HERE, "fixtures", "gdot_truth.json"),
                  encoding="utf-8") as fh:
            probes = json.load(fh)["probes"]
        for row in probes.values():
            # A line with a double quote cannot be a macro's text here.
            if (row["rc"] or "dottypestyle" in (row.get("note") or "")) \
                    and '"' not in row["line"]:
                out.append("%s %d %s @ %s" % (
                    ids[2], row["rc"], row["line"],
                    row["cmd"].replace("graph dot", "gdot", 1)
                    + (" name(q5206o, replace)" if not row["rc"] else "")))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    return len(out)


def overlay_cases(path, families=("bar", "hbar")):
    """Write Stata's refusals of a graph family joined to another plot
    (``wp52_command_words_truth.json``, overlay) to *path* for the truth
    cscript, three lines a case: Stata's code, its line, the command as
    it is typed after ``dash``.
    Returns the number of cases."""
    with open(os.path.join(_HERE, "fixtures",
                           "wp52_command_words_truth.json"),
              encoding="utf-8") as fh:
        rows = [r for r in json.load(fh)["overlay"]
                if r["family"] in families]
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            # dash's word for graph hbar is hbar (dash graph hbar is
            # refused).
            cmd = r["cmd"]
            if cmd.startswith("graph hbar "):
                cmd = cmd[len("graph "):]
            fh.write("%d\n%s\n%s\n" % (r["rc"], r["line"], cmd))
    return len(rows)


def frame(which="auto", t=None):
    """The dataset's columns as the fixture holds them (NaN for a missing
    value) and row ids 1000, 1001, ... so that no id is its position."""
    data = (t or truth())["data"][which]
    out = {k: np.array([np.nan if v is None else v for v in vs], dtype=float)
           for k, vs in data.items()}
    out[ROW_ID] = list(range(1000, 1000 + len(next(iter(data.values())))))
    return out


def over(name, t, **opts):
    """One over() level with the value labels the measured graphs had."""
    labels = t["labels"].get(name)
    return [name, dict(opts, **({"labels": labels} if labels else {}))]


def spec(stats, overs=(), **more):
    """A bar spec: *stats* as (stat, var) pairs."""
    out = {"kind": "bar", "stats": [[s, v, ""] for s, v in stats],
           "over": list(overs), "flags": {}}
    out.update(more)
    return out


def key_of(values, y=0):
    """A shape's key for collapse's group values (None = missing)."""
    return SEP.join(["." if v is None else
                     str(int(v)) if float(v).is_integer() else repr(float(v))
                     for v in values] + [str(y)])


def by_key(shapes):
    """key -> row index."""
    return {k: i for i, k in enumerate(shapes[P + "key"])}


def drawn(shapes):
    """The rows of the shapes that are drawn, in drawn order."""
    rows = [i for i, v in enumerate(shapes[P + "value"])
            if not math.isnan(v)]
    return sorted(rows, key=lambda i: (shapes[P + "pos"][i],
                                       shapes[P + "series"][i]))


def close(a, b, rel=1e-9):
    """Whether two of Stata's numbers agree (None and NaN are missing)."""
    am = a is None or (isinstance(a, float) and math.isnan(a))
    bm = b is None or (isinstance(b, float) and math.isnan(b))
    if am or bm:
        return am and bm
    return abs(a - b) <= rel * max(1.0, abs(a), abs(b))


#: Each measured graph bar command (the fixture's ids) as a spec.
def measured_specs(t):
    r = lambda **o: over("rep78", t, **o)  # noqa: E731
    f = over("foreign", t)
    h = over("hr5", t)
    mean = [("mean", "price")]
    return {
        "pc1": spec([("percent", "")], [r()]),
        "pc2": spec([("count", "")], [r()]),
        "pc3": spec([("percent", "price2")], [r()]),
        "pc4": spec([("percent", "")], [f, r()]),
        "pc5": spec([("count", "")], [f, r()]),
        "pc6": spec([("percent", "")], [r()], flags={"missing": True}),
        "or1": spec(mean, [r(sort={"by": "var", "var": "mpg"})]),
        "or2": spec(mean, [r(sort={"by": "index", "k": 1})]),
        "or3": spec(mean, [r(sort={"by": "stat", "stat": "median",
                                   "var": "price"})]),
        "or4": spec(mean, [r(sort={"by": "index", "k": 1},
                             descending=True)]),
        "or5": spec(mean, [r(descending=True)]),
        "or6": spec(mean, [r()], flags={"missing": True}),
        "or7": spec(mean, [f, r()]),
        "or8": spec(mean, [f, r()], flags={"nofill": True}),
        "or9": spec(mean, [f, r()], flags={"allcategories": True}),
        "or10": spec([("mean", "price"), ("mean", "price2")], [f],
                     flags={"cw": True}),
        "or11": spec([("mean", "price"), ("mean", "price2")], [f]),
        "or12": spec(mean, [r(reverse=True)]),
        "or13": spec(mean, [f, r(sort={"by": "index", "k": 1})]),
        "or14": spec(mean, [f, r(), h]),
        "or15": spec(mean, [f, r(), h], flags={"nofill": True}),
        "or16": spec([("mean", "price"), ("mean", "weight")],
                     [r(sort={"by": "index", "k": 2})]),
        "sk1": spec([("mean", "price"), ("mean", "neg")], [f],
                    flags={"stack": True}),
    }


#: The geometry fixture's bar commands as specs (no value labels there).
def geometry_specs():
    r, f, h = ["rep78", {}], ["foreign", {}], ["hr5", {}]
    mean = [("mean", "price")]
    two = [("mean", "price"), ("mean", "mpg")]
    out = {
        "b1": spec(mean),
        "b10": spec([("percent", "")], [r]),
        "b2": spec(mean, [r]),
        "b3": spec(mean, [f, r]),
        "b4": spec(two, [r]),
        "b5": spec(mean, [f, r], flags={"asyvars": True}),
        "b6": spec([("mean", "price"), ("mean", "weight")], [r],
                   flags={"stack": True}),
        "b7": spec([("sum", "price"), ("sum", "weight")], [r],
                   flags={"stack": True, "percentages": True}),
        "b8": spec(mean, [f, r, h]),
    }
    for k, src in (("h1", "b1"), ("h2", "b2"), ("h3", "b3"), ("h4", "b4"),
                   ("h5", "b5")):
        out[k] = dict(out[src], orient="h")
    return out


#: The fixture's filtered subsets, by number, as row tests.
SUBSETS = {
    1: lambda d, i: d["foreign"][i] == 0,
    2: lambda d, i: d["foreign"][i] == 0 and d["price"][i] <= 6000,
    3: lambda d, i: d["foreign"][i] == 1,
}


def subset_ids(fr, number):
    """The row ids of a filtered subset."""
    return [fr[ROW_ID][i] for i in range(len(fr[ROW_ID]))
            if SUBSETS[number](fr, i)]


# ---------------------------------------------------------------------------
# Whole pages: the test-only plot type `_t_shape' (D-52-05.l)
# ---------------------------------------------------------------------------

import tempfile  # noqa: E402
import warnings  # noqa: E402

import pandas as pd  # noqa: E402
import pytest  # noqa: E402

_TMP = tempfile.mkdtemp(prefix="dash_shapes_")
_SEQ = iter(range(10 ** 6))


@pytest.fixture
def shape_probe(monkeypatch):
    """For one test, the graph families' table also holds the type
    ``_t_shape``: a layer drawn by ``_dash_shape_layer`` from the spec in
    the plot's option ``shape_spec`` (and ``shape_look``).  No shipped
    file names the type."""
    real = dr._dash_family_dispatch

    def table(mapper):
        def draw(fig, source, yvar, xvar, options, view=None, color_idx=0):
            r = dr._dash_shape_layer(
                fig, source, options["shape_spec"],
                options.get("shape_look"), view=view, color_idx=color_idx)
            if options.get("shape_key"):
                # A key for the layer, as a family's row will draw one
                # (52-06): what the stale cue's suffix is written on.
                from bokeh.models import Legend, LegendItem
                fig.add_layout(Legend(items=[LegendItem(
                    label="shapes", renderers=[r])]))
            return r
        return dict(real(mapper), _t_shape=draw)

    monkeypatch.setattr(dr, "_dash_family_dispatch", table)


def auto_df(t=None):
    """auto as a data frame (the fixture's columns)."""
    data = (t or truth())["data"]["auto"]
    return pd.DataFrame({k: [np.nan if v is None else v for v in vs]
                         for k, vs in data.items()})


def shape_plot(sp, look=None, key=False):
    """A plot of the probe type for the spec *sp*.  It names no plot
    variable: a family's plot is its spec, and the variables reach the
    graph's source through page_spec."""
    opts = {"shape_spec": sp}
    if look:
        opts["shape_look"] = look
    if key:
        opts["shape_key"] = True
    return {"type": "_t_shape", "options": opts}


def page_spec(graphs, link="", filters="", build=None):
    """A master spec: *graphs* as ``(name, plots, graph_options)``."""
    gs = []
    for name, plots, go in graphs:
        go = dict(go or {}, name=name)
        # A graph's source holds the variables its plots and options
        # name: the probe's are named through hover(), which a shape
        # layer's own tooltip does not read.
        extra = [c for p in plots if p.get("type") == "_t_shape"
                 for c in dr._dash_shape_config(
                     p["options"]["shape_spec"], {}, {})["cols"]
                 if c != ROW_ID]
        if extra:
            go["hover"] = " ".join(dict.fromkeys(
                str(go.get("hover", "")).split() + extra))
        gs.append({"name": name, "graph_options": go, "options": dict(go),
                   "plots": plots, "if_expr": "", "in_expr": ""})
    bo = {"layout": "auto", "link": link, "filter": filters, "theme": "",
          "title": "", "scheme": "s2color",
          "registry": " ".join(g["name"] for g in gs)}
    bo.update(build or {})
    return {"graphs": gs, "kpis": [], "build_options": bo}


def render(spec, df, page=None, notes=None, **labels):
    """The renderer after a render of *spec* over *df*; with *page*, the
    saved page is written there too.  *labels* are make_data_json's
    (value_labels, value_label_names, variable_labels).  A list given
    as *notes* takes the render's notes, in order."""
    from conftest import make_data_json
    tag = next(_SEQ)
    sp = os.path.join(_TMP, "spec_%d.json" % tag)
    dp = os.path.join(_TMP, "data_%d.json" % tag)
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    with open(dp, "w") as fh:
        json.dump(make_data_json(df, **labels), fh)
    with warnings.catch_warnings(record=notes is not None) as seen:
        warnings.simplefilter("ignore" if notes is None else "always")
        r = dr.DashRenderer(sp, dp, page) if page else dr.DashRenderer(sp, dp)
        html = r.render()
    if notes is not None:
        notes.extend(str(w.message) for w in seen)
    if page:
        with open(page, "w", encoding="utf-8") as fh:
            fh.write(html)
    return r


# ---------------------------------------------------------------------------
# Pages of the graphs dash itself stored (52-06 on)
# ---------------------------------------------------------------------------

def family_samples(name="gbar_spec_samples.json"):
    """What dash stored for a family's sample commands, and their data
    (scripts/extract_gbar_spec_samples.do)."""
    with open(os.path.join(_HERE, "fixtures", name), encoding="utf-8") as fh:
        return json.load(fh)


def family_spec(case_ids, scheme="stcolor", filters="", samples=None,
                more=(), link=""):
    """``(spec, frame, labels)`` of a page of the sample graphs
    *case_ids*, one graph each, named by its id, under *scheme*: each
    graph is what the dash command of that id stored, over the fixture's
    rows with their formats and labels (*labels* are make_data_json's).
    *more* are further graphs beside them, as ``(name, plots)``, and
    *link* the graphs linked."""
    S = samples or family_samples()
    df = pd.DataFrame({k: [np.nan if v is None else v for v in vs]
                       for k, vs in S["data"].items()})
    gs, formats, vlabels = [], dict(S.get("formats") or {}), dict(
        S.get("varlabels") or {})
    for cid in case_ids:
        g = S["samples"][cid]["graph"]
        go = dict(g["graph_options"], name=cid)
        gs.append({"name": cid, "graph_options": go, "options": dict(go),
                   "plots": g["plots"], "if_expr": g["if_expr"],
                   "in_expr": g["in_expr"]})
        for p in g["plots"]:
            formats.update(p["options"].get("gb_formats") or {})
            vlabels.update({k: v for k, v in (
                p["options"].get("gb_labels") or {}).items() if v})
    for name, plots in more:
        go = {"name": name}
        gs.append({"name": name, "graph_options": go, "options": dict(go),
                   "plots": plots, "if_expr": "", "in_expr": ""})
    spec = {"graphs": gs, "kpis": [], "build_options": {
        "layout": "auto", "link": link, "filter": filters, "theme": "",
        "title": "", "scheme": scheme,
        "registry": " ".join(g["name"] for g in gs), "formats": formats}}
    return spec, df, dict(value_labels=S["labels"],
                          value_label_names={k: k for k in S["labels"]},
                          variable_labels=vlabels)


def family_page(case_ids, page=None, notes=None, **how):
    """The renderer after a render of ``family_spec(case_ids, **how)``, so
    a test types no spec.  With *page* the saved page is written
    there; a list given as *notes* takes the render's notes."""
    spec, df, labels = family_spec(case_ids, **how)
    return render(spec, df, page, notes, **labels)


def stata_px(fig, region, x=None, y=None):
    """Where the data place *x* or *y* of *fig* falls in Stata's picture
    whose plot region is *region* (``plotregion_px``: y runs down), given
    that the figure's finished ranges span that region."""
    if x is not None:
        r = fig.x_range
        return region["x0"] + (x - r.start) / (r.end - r.start) * (
            region["x1"] - region["x0"])
    r = fig.y_range
    return region["y1"] - (y - r.start) / (r.end - r.start) * (
        region["y1"] - region["y0"])


#: Stata's units a relative size unit: its SVG is 3240 units high.
UNIT = 32.4


def units(css):
    """A font size dash drew (pt or px) in Stata's SVG units."""
    T = dr.OptionTranslator
    v = float(str(css)[:-2])
    pt = v if str(css).endswith("pt") else v / T.PX_PER_PT
    return pt / T.PT_PER_RS * UNIT


def px_units(px):
    """A length dash drew in pixels, in Stata's SVG units."""
    T = dr.OptionTranslator
    return float(px) / T.PX_PER_PT / T.PT_PER_RS * UNIT


def page_path():
    """A fresh path for a saved page."""
    return os.path.join(_TMP, "page_%d.html" % next(_SEQ))


def shape_renderer(fig):
    """The figure's shape layer."""
    return next(r for r in fig.renderers
                if getattr(r, "_dash_shape_spec", None) is not None)


# ---------------------------------------------------------------------------
# A page held open in Chrome
# ---------------------------------------------------------------------------

#: What the Chrome tests read and drive, as ``window.GS``.
PAGE_JS = r"""
window.GS = {
  all() { const o = []; for (const d of Bokeh.documents) for (const m of d.all_models) o.push(m); return o; },
  srcs(col) { return this.all().filter(m => m.constructor.__name__ === 'ColumnDataSource' && m.data[col] !== undefined); },
  src(col) { return this.srcs(col)[0]; },
  fig(col) { return this.all().find(m => m.constructor.__name__ === 'Figure' && m.renderers.some(r => r.data_source && r.data_source.data[col] !== undefined)); },
  one(name) { return this.all().find(m => m.constructor.__name__ === name); },
  at(col, x, y) {
    const pv = Bokeh.index.find_one(this.fig(col));
    const b = (pv.canvas_view || pv.canvas).el.getBoundingClientRect();
    return [b.left + pv.frame.x_scale.compute(x), b.top + pv.frame.y_scale.compute(y)];
  },
  drag_tool(col, name) {
    const f = this.fig(col);
    f.toolbar.active_drag = f.toolbar.tools.find(t => t.constructor.__name__ === name);
    return true;
  },
  num(a) { return Array.from(a).map(v => (typeof v === 'number' && !Number.isFinite(v)) ? null : v); },
  shapes(P) {
    return this.srcs(P + 'members').map(s => ({key: s.data[P + 'key'], value: this.num(s.data[P + 'value']),
      n: this.num(s.data[P + 'n']), stat: s.data[P + 'stat'], pos: this.num(s.data[P + 'pos']),
      text: s.data[P + 'text'], base: this.num(s.data[P + 'base']), selected: s.selected.indices}));
  },
  cue(P) {
    const f = this.fig(P + 'members');
    const r = f.renderers.find(r => r.data_source.data[P + 'members'] !== undefined);
    const keys = this.all().filter(m => m.constructor.__name__ === 'LegendItem' && m.renderers.includes(r))
      .map(i => (i.label && i.label.value !== undefined) ? i.label.value : i.label);
    const st = this.all().filter(m => m.constructor.__name__ === 'Div' && /unfiltered/.test(m.text || ''));
    return {muted: r.muted, keys: keys, status: st.filter(d => d.visible).map(d => d.text),
            ticks: f.below.concat(f.left).filter(a => a.ticker && a.ticker.ticks !== undefined && a.major_label_overrides && (a.major_label_overrides.size || Object.keys(a.major_label_overrides).length)).map(a => [Array.from(a.ticker.ticks), a.major_label_overrides instanceof Map
              ? Array.from(a.major_label_overrides.values()) : Object.values(a.major_label_overrides)])};
  },
  pick(value) { const s = this.one('Select'); s.value = value; return true; },
  slide(hi) { const s = this.one('RangeSlider'); const v = [s.start, hi === null ? s.end : hi]; s.value = v; s.value_throttled = v; return true; },
};
true
"""


class ShapePage:
    """A saved page open in headless Chrome, read and driven through
    ``window.GS`` (range_probe's launcher; the page is opened from disk)."""

    def __init__(self, path):
        import range_probe
        self._probe = range_probe.RangeProbe(path, timeout=120)

    def __enter__(self):
        self.p = self._probe.__enter__()
        self.p._eval(PAGE_JS)
        return self

    def __exit__(self, *exc):
        return self._probe.__exit__(*exc)

    def read(self, expression):
        """A JavaScript value of the page."""
        return json.loads(self.p._eval("JSON.stringify(%s)" % expression))

    def settle(self, expression, was, timeout=5.0):
        """The value of *expression* once it differs from *was* (or the
        last reading at *timeout*)."""
        import time
        end = time.time() + timeout
        while True:
            now = self.read(expression)
            if now != was or time.time() >= end:
                return now
            time.sleep(0.1)

    def _mouse(self, kind, x, y, **more):
        self.p._send("Input.dispatchMouseEvent", dict(
            {"type": kind, "x": x, "y": y, "button": "left",
             "clickCount": 1}, **more))

    def click(self, col, x, y):
        """A click at the data place (x, y) of the figure drawing *col*."""
        import time
        px, py = self.read("GS.at(%s, %r, %r)" % (json.dumps(col), x, y))
        # Apart from the gesture before it, and with the pointer moved
        # there first, as a hand's click is.
        time.sleep(0.4)
        self._mouse("mouseMoved", px, py)
        self._mouse("mousePressed", px, py)
        self._mouse("mouseReleased", px, py)

    def drag(self, col, tool, places):
        """A drag with the figure's *tool* through the data *places*."""
        import time
        self.read("GS.drag_tool(%s, %s)" % (json.dumps(col),
                                            json.dumps(tool)))
        pts = [self.read("GS.at(%s, %r, %r)" % (json.dumps(col), x, y))
               for x, y in places]
        self._mouse("mousePressed", *pts[0])
        for px, py in pts[1:]:
            self._mouse("mouseMoved", px, py, buttons=1)
            time.sleep(0.03)
        self._mouse("mouseReleased", *pts[-1])

    def errors(self):
        return self.p.js_errors()


# ---------------------------------------------------------------------------
# Against the session's Stata (test_wp52_truth.cscript, block S05)
# ---------------------------------------------------------------------------

def against_stata(spec_local, matrix, out_local):
    """The shapes of the JSON spec in the Stata local *spec_local*, over
    the data in memory, against the Stata matrix *matrix*: one row per
    drawn shape in drawn order, the innermost over()'s value (or -1 for
    "not compared") and the value.  Sets the local *out_local* to "ok" or
    to what differs."""
    import sfi
    import dash_render as dr
    sp = json.loads(sfi.Macro.getLocal(spec_local))
    names = {v for _s, v, _f in sp["stats"] if v} | {o[0] for o in sp["over"]}
    names |= {o[1]["sort"]["var"] for o in sp["over"]
              if (o[1].get("sort") or {}).get("var")}
    if sp.get("weights"):
        names.add(sp["weights"]["var"])
    names = sorted(names)
    rows = sfi.Data.get(" ".join(names), missingval=float("nan"))
    fr = {n: [r[i] for r in rows] for i, n in enumerate(names)}
    fr[ROW_ID] = list(range(len(rows)))
    shapes, _axis = dr._dash_agg_shapes(fr, sp)
    sfi.Macro.setLocal(out_local, _differs(shapes, sfi.Matrix.get(matrix)))


def _differs(shapes, want):
    """"ok", or how the drawn shapes of *shapes* differ from Stata's rows
    *want* (the innermost over()'s value, or -1 for "not compared", and
    the value), in drawn order."""
    got = drawn(shapes)
    if len(got) != len(want):
        return "%d shapes drawn, Stata has %d" % (len(got), len(want))
    for i, (k, v) in zip(got, want):
        key = shapes[P + "key"][i].split(SEP)[0]
        if k != -1 and key != str(int(k)):
            return "category %s where Stata has %d" % (key, k)
        if not close(shapes[P + "value"][i], v):
            return "%s: %r, Stata %r" % (key, shapes[P + "value"][i], v)
    return "ok"


def _models(node, name, out):
    """Every model called *name* in a saved document's JSON."""
    if isinstance(node, dict):
        if node.get("name") == name and "attributes" in node:
            out.append(node)
        for v in node.values():
            _models(v, name, out)
    elif isinstance(node, list):
        for v in node:
            _models(v, name, out)
    return out


def _column(value):
    """A source column of a saved document as a list (a missing number
    is NaN)."""
    if isinstance(value, dict) and value.get("type") == "ndarray":
        import base64
        raw = value["array"]
        raw = base64.b64decode(raw["data"]) if isinstance(raw, dict) else raw
        return np.frombuffer(raw, dtype=value["dtype"]).tolist()
    return [float(v["value"]) if isinstance(v, dict)
            and v.get("type") == "number" else v for v in value]


def page_shapes(path):
    """``(figures, shapes)`` of the saved page at *path*: how many
    figures it holds and the columns of each shape layer's source, in
    document order."""
    from embedded_rows_helpers import _page_docs
    with open(path, encoding="utf-8") as fh:
        docs = _page_docs(fh.read())
    figures, shapes = 0, []
    for doc in docs:
        figures += len(_models(doc, "Figure", []))
        for src in _models(doc, "ColumnDataSource", []):
            data = src["attributes"].get("data") or {}
            cols = (dict(data["entries"]) if data.get("type") == "map"
                    else data)
            if P + "value" in cols and P + "key" in cols:
                shapes.append({k: _column(v) for k, v in cols.items()
                               if k != P + "members"})
    return figures, shapes


def page_layers(path_local, out_local):
    """Sets the Stata local *out_local* to "<figures> <shape layers>
    <dot guides>" of the page whose path is in the local *path_local*."""
    import sfi
    from embedded_rows_helpers import _page_docs
    path = sfi.Macro.getLocal(path_local)
    figures, shapes = page_shapes(path)
    with open(path, encoding="utf-8") as fh:
        docs = _page_docs(fh.read())
    guides = sum(dr._DASH_GDOT_GUIDE_TAG in (r["attributes"].get("tags")
                                             or [])
                 for doc in docs for r in _models(doc, "GlyphRenderer", []))
    sfi.Macro.setLocal(out_local, "%d %d %d" % (figures, len(shapes),
                                                guides))


def page_tables(path_local, out_local):
    """Sets the Stata local *out_local* to "<data tables> <rows listed>
    <columns>" of the page whose path is in the local *path_local*: the
    rows are those the tables' views list, the columns their titles
    joined by "|"."""
    import sfi
    from embedded_rows_helpers import _page_docs
    with open(sfi.Macro.getLocal(path_local), encoding="utf-8") as fh:
        docs = _page_docs(fh.read())
    tables = [t["attributes"] for doc in docs
              for t in _models(doc, "DataTable", [])]
    rows = sum(len(t["view"]["attributes"]["filter"]["attributes"]["indices"])
               for t in tables)
    titles = "|".join(c["attributes"]["title"] for t in tables
                      for c in t["columns"])
    sfi.Macro.setLocal(out_local, "%d %d %s" % (len(tables), rows, titles))


def page_against_stata(path_local, matrix, out_local):
    """The shapes of the page whose path is in the Stata local
    *path_local* -- a page dash wrote with one graph family's layer --
    against the Stata matrix *matrix*, as :func:`against_stata` compares
    them.  Sets the local *out_local* to "ok" or to what differs."""
    import sfi
    figures, shapes = page_shapes(sfi.Macro.getLocal(path_local))
    if figures != 1 or len(shapes) != 1:
        said = "%d figures and %d shape layers on the page" % (
            figures, len(shapes))
    else:
        said = _differs(shapes[0], sfi.Matrix.get(matrix))
    sfi.Macro.setLocal(out_local, said)
