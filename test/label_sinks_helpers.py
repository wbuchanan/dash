"""Helpers of ``test/test_label_sinks.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_label_sinks`` takes
them back by name."""
from __future__ import annotations
import html
import itertools
import json
import os
import re
import sys
import warnings
from dataclasses import dataclass, field
import numpy as np
import pandas as pd
from bokeh.document import Document
from bokeh.model import Model
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from conftest import make_data_json, load_app  # noqa: E402
#: The bokeh minors the behaviour described above was verified on: the
#: verified window's (dash_render._DASH_BOKEH_VERIFIED, WP-30 P1.30).  A
#: patch release inherits its minor's verification (A104).  See
#: TestBokehVersion for what "verified" means and how to extend this set.
VERIFIED_BOKEH = {"%d.%d" % p for p in dr._DASH_BOKEH_VERIFIED}
SCRIPT = "<script>alert(1)</script>"
IMG = "<img src=x onerror=alert(1)>"
QUOTES = "\"dq\" 'sq'"
FIELD = "@x{safe} $index"
SAFE = "{safe}"
#: BokehJS reads each of these as TeX: \( \) inline, $$ $$ and \[ \] display.
TEX_INLINE = "\\(x\\)" + IMG
TEX_DISPLAY = "$$\\href{javascript:alert(1)}{x}$$"
TEX_BRACKET = "\\[\\style{background:url(//evil.example/x)}{x}\\]"
PAYLOADS = {
    "script": SCRIPT,
    "img": IMG,
    "quotes": QUOTES,
    "field": FIELD,
    "safe": SAFE,
    "tex_inline": TEX_INLINE,
    "tex_display": TEX_DISPLAY,
    "tex_bracket": TEX_BRACKET,
    "all": SCRIPT + IMG + QUOTES + " " + FIELD + " " + SAFE,
}
#: Every TeX delimiter BokehJS or Bokeh looks for, open or close.
_TEX_DELIM_RE = re.compile(r"\$\$|\\[()\[\]]")
_TAG_RE = re.compile(r"QZ([a-z0-9]+)ZQ")


def tag(sid):
    """The marker an input carries, so its carriers can be found."""
    return f"QZ{sid}ZQ"


def _without(chars, s):
    return "".join(c for c in s if c not in chars)
_N = 12
_DATE0 = 14977.0  # 02jan2001, as a Stata %td
_COLS = ("mpg", "weight", "price", "foreign", "rep", "make", "d", "d2")


def hostile_inputs(payload):
    """``(spec, data, expected)`` for one payload.

    ``expected[sid]`` is the text the input tagged *sid* resolves to once
    dash's own option grammar has read it.  A text sink must carry exactly
    that, and an HTML sink must carry it escaped once.  Where a character of
    the payload is the grammar's own syntax, the payload goes in without it,
    as a Stata user would have to write it: a double quote inside a
    textbox, legend label() or tick label (Stata reads it as the end of the
    string), and a ``/`` or ``:`` in a tabs() title (they separate tabs).
    """
    p = payload
    exp = {}

    def free(sid):
        exp[sid] = tag(sid) + p
        return exp[sid]

    def quoted(sid):
        exp[sid] = tag(sid) + _without('"', p)
        return exp[sid]

    def tab(sid):
        exp[sid] = (tag(sid) + _without("/:", p)).strip()
        return exp[sid]

    df = pd.DataFrame({
        "mpg": np.linspace(12.0, 41.0, _N),
        "weight": np.linspace(1760.0, 4840.0, _N),
        "price": np.linspace(3291.0, 15906.0, _N),
        "foreign": [0.0, 1.0] * (_N // 2),
        "rep": [1.0, 2.0, 3.0] * (_N // 3),
        "make": [free(f"sv{i}") for i in range(_N)],
        "d": [_DATE0 + 30.0 * i for i in range(_N)],
        "d2": [_DATE0 + 30.0 * i for i in range(_N)],
    })
    value_labels = {
        "origin": {"0": free("vlo0"), "1": free("vlo1")},
        "replab": {"1": free("vlr1"), "2": free("vlr2"), "3": free("vlr3")},
    }
    data = make_data_json(df, value_labels,
                          {"foreign": "origin", "rep": "replab"})
    sj = data["StataJSON"]
    sj["variableLabels"] = {c: free("vl" + c) for c in _COLS}
    sj["variableIsString"]["make"] = True
    sj["variableTypeIsString"]["make"] = True

    def textbox(sid):
        return '"%s"' % quoted(sid)

    filters = " || ".join([
        'foreign, type(dropdown) label("%s")' % (tag("fdd") + p),
        "make, type(dropdown)",
        "weight, type(range)",
        'price, type(slider) label("%s")' % (tag("fsl") + p),
        "rep, type(slider)",
        "d, type(range)",
        "d2, type(slider)",
    ])
    # The label() text is whatever dash's own filter grammar makes of it.
    for f in dr.DashRenderer._parse_filter_raw(filters):
        if f.get("label"):
            m = _TAG_RE.search(f["label"])
            if m:
                exp[m.group(1)] = f["label"]

    def graph(name, plots, **go):
        opts = {"name": name}
        opts.update(go)
        return {"name": name, "graph_options": opts, "options": {},
                "plots": plots, "if_expr": "", "in_expr": ""}

    graphs = [
        graph("g1", [
            {"type": "scatter", "yvar": "mpg", "xvar": "weight",
             "options": {"mlabel": "make"}},
            {"type": "line", "yvar": "price", "xvar": "weight",
             "options": {}},
        ],
            title=textbox("gtitle"), subtitle=textbox("gsub"),
            note=textbox("gnote"), caption=textbox("gcap"),
            hover="make price",
            xlabel='2000 "%s" 3000' % quoted("tick1"),
            # WP-31 D1: a minor label's text, a LabelSet's column.
            xmlabel='2500 "%s"' % quoted("mtick1"),
            # WP-31 D4: legend(title()) is the Legend's own title.
            legend='label(2 "%s") title("%s")' % (quoted("leglab"),
                                                  quoted("legtitle")),
            # WP-30 P1.10: a text() record, as dash.ado writes it.
            added_text=[{"at_kind": "text", "at_y": 30, "at_x": 3000,
                         "at_yaxis": 1, "at_xaxis": 1,
                         "at_lines": [quoted("atext")], "at_opts": ""}],
            added_text_n="1"),
        graph("g2", [
            {"type": "scatter", "yvar": "mpg", "xvar": "weight",
             "options": {}},
        ],
            # WP-30 P1.15a: by()'s own text, drawn once over the panels.
            by='foreign, title("%s") subtitle("%s") note("%s") caption("%s")'
            % (quoted("btitle"), quoted("bsub"), quoted("bnote"),
               quoted("bcap")),
            xtitle=textbox("xtitle"), ytitle=textbox("ytitle")),
        graph("g3", [
            {"type": "scatter", "yvar": "mpg", "xvar": "weight",
             "options": {"colorvar": "rep", "colordiscrete": "yes"}},
        ],
            # WP-30 P1.15c: g2's by() panels draw their axis titles once,
            # in the grid's title cells; a plain graph still carries them
            # on its axes.
            # Flipped (WP-42 CV-3): twoway's discrete key writes the levels
            # (K1) and their value labels under zlabel(, valuelabel) (K7);
            # the Legend wrote the value labels unasked.
            xtitle=textbox("xtitle"), ytitle=textbox("ytitle"),
            zlabel=", valuelabel"),
        graph("g4", [
            {"type": "scatter", "yvar": "mpg", "xvar": "weight",
             "options": {"colorvar": "price"}},
        ]),
        graph("g5", [
            {"type": "histogram", "var": "mpg", "options": {}},
        ]),
        graph("g6", [
            {"type": "scatter", "yvar": "mpg", "xvar": "weight",
             "options": {}},
            {"type": "scatter", "yvar": "price", "xvar": "weight",
             "options": {"yaxis": "2"}},
        ],
            # GAPS2 B7: ytitle2() is read as a textbox, as ytitle() is, so
            # its text reaches the second axis without quotes or sub-options.
            ytitle2=textbox("ytitle2"),
            ylabel2='5000 "%s" 10000' % quoted("tick2")),
        # WP-28 X2: ztitle() titles the colour key too -- a second source
        # beside the variable label g3/g4 already carry, so two new
        # graphs prove it without disturbing the vlprice/vlrep sinks.
        graph("g7", [
            {"type": "scatter", "yvar": "mpg", "xvar": "weight",
             "options": {"colorvar": "price"}},
        ], ztitle=textbox("zt")),
        graph("g8", [
            {"type": "scatter", "yvar": "mpg", "xvar": "weight",
             "options": {"colorvar": "rep", "colordiscrete": "yes"}},
        ], ztitle=textbox("zt")),
        # WP-30 P1.15a: twoway's default note, "Graphs by <rep's label>".
        graph("g9", [
            {"type": "scatter", "yvar": "mpg", "xvar": "weight",
             "options": {}},
        ], by="rep"),
    ]
    kpis = [
        {"name": "k1", "stat": "mean", "var": "mpg", "fmt": "%9.1f",
         "title": free("ktitle"), "subtitle": free("ksub")},
        # update() naming a by() graph: the saved page used to draw a card
        # per panel, titled "<title> (<value label>)"; one card now, in
        # both modes (test_keyword_names.py).
        {"name": "k2", "stat": "mean", "var": "mpg", "fmt": "%9.1f",
         "update": "g2", "title": free("kftitle")},
        # No statistic: the card shows the value Stata sent.
        {"name": "k3", "title": "k3", "display": free("kval")},
    ]
    spec = {
        "graphs": graphs,
        "kpis": kpis,
        "build_options": {
            "layout": "auto", "link": "", "theme": "", "scheme": "",
            "session_scheme": "",
            "title": free("dtitle"), "subtitle": free("dsub"),
            "registry": "g1 g2 g3 g4 g5 g6 g7 g8 g9 k1 k2 k3",
            "tabs": "%s: g1 g2 g3 k1 / %s: g4 g5 g6 g7 g8 k2 k3"
                    % (tab("tab1"), tab("tab2")),
            "filter": filters,
            "filter_position": "top", "level": "95",
            "formats": {"d": "%td", "d2": "%td"},
        },
    }
    return spec, data, exp


@dataclass(frozen=True)
class Carrier:
    """One string holding user text, and where it sits."""
    model: Model
    kind: str   # the model's class name
    prop: str   # the property; "tooltips.label" / "options.value" split out
    text: str


def _strings(value):
    """Every string inside one property value (models are walked apart)."""
    if isinstance(value, str):
        yield value
    elif value is None or isinstance(value, Model):
        return
    elif isinstance(value, dict):
        for k, v in value.items():
            if isinstance(k, str):
                yield k
            yield from _strings(v)
    elif isinstance(value, (list, tuple, set, frozenset)):
        for v in value:
            yield from _strings(v)
    elif isinstance(value, np.ndarray):
        if value.dtype == object or value.dtype.kind in "US":
            for v in value.ravel().tolist():
                yield from _strings(v)
    else:
        # A Value spec carries its text; a Field spec names a column.
        for attr in ("value", "field"):
            inner = getattr(value, attr, None)
            if isinstance(inner, str):
                yield inner


def carriers(models):
    """Every string in *models* that holds a tag."""
    out = []
    for m in models:
        kind = type(m).__name__
        for p in sorted(m.properties()):
            try:
                v = getattr(m, p)
            except Exception:  # noqa: BLE001 -- a property with no value
                continue
            if kind == "HoverTool" and p == "tooltips":
                if isinstance(v, str):
                    rows, template = [], [v]
                else:
                    rows, template = list(v or []), []
                for s in template:
                    if _TAG_RE.search(s):
                        out.append(Carrier(m, kind, "tooltips.template", s))
                for row in rows:
                    label, fld = row
                    if _TAG_RE.search(label):
                        out.append(Carrier(m, kind, "tooltips.label", label))
                    if _TAG_RE.search(fld):
                        out.append(Carrier(m, kind, "tooltips.field", fld))
                continue
            if kind == "Select" and p == "options":
                for o in v or []:
                    pair = (o, o) if isinstance(o, str) else tuple(o)
                    for sub, s in zip(("options.value", "options.label"),
                                      pair):
                        if isinstance(s, str) and _TAG_RE.search(s):
                            out.append(Carrier(m, kind, sub, s))
                continue
            for s in _strings(v):
                if _TAG_RE.search(s):
                    out.append(Carrier(m, kind, p, s))
    return out


@dataclass
class Built:
    mode: str
    pid: str
    expected: dict
    models: list
    carriers: list
    html: str = ""
    doc: object = None
    source: str = ""
    warnings: list = field(default_factory=list)
_SEQ = itertools.count()


def _build(root, mode, pid, layout="auto", inputs=None):
    spec, data, expected = inputs or hostile_inputs(PAYLOADS[pid])
    spec["build_options"]["layout"] = layout
    n = next(_SEQ)
    sp = root / f"spec_{n}.json"
    dp = root / f"data_{n}.json"
    sp.write_text(json.dumps(spec))
    dp.write_text(json.dumps(data))
    if mode == "standalone":
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            r = dr.DashRenderer(str(sp), str(dp))
            page = r.render()
        layout_root = getattr(r, "_last_layout_root", None)
        models = ([] if layout_root is None or layout.startswith("bs")
                  else list(layout_root.references()))
        return Built(mode, pid, expected, models, carriers(models), html=page,
                     warnings=[str(w.message) for w in caught])
    ap = root / f"app_{n}.py"
    # As test_server_facets.served(): the import runs make_document(curdoc())
    # once, outside the capture, so no warning is counted twice.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(str(sp), str(dp)).build(str(ap))
        mod = load_app(str(ap), f"_label_sinks_app_{n}", draw=False)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = Document()
        mod.make_document(doc)
    seen = {}
    for r in doc.roots:
        for m in r.references():
            seen[m.id] = m
    models = list(seen.values())
    return Built(mode, pid, expected, models, carriers(models), doc=doc,
                 source=ap.read_text(),
                 warnings=[str(w.message) for w in caught])
