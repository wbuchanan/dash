"""Helpers of ``test/test_mode_parity.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_mode_parity`` takes
them back by name."""
import itertools
import json
import math
import os
import re
import sys
import tempfile
import warnings
from collections import Counter
from unittest import mock
import numpy as np
import pandas as pd
import pytest
from bokeh.document import Document
from bokeh.models import (Arrow, Band, BoxAnnotation, ColorBar,
                          ColumnDataSource, CustomJS, Div,
                          GridBox, GridPlot, HoverTool,
                          Label, LabelSet, Legend, Node, RangeSlider, Select,
                          Slider, Span, TabPanel, Tabs, Title, ToolProxy,
                          Widget)
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr
from conftest import make_data_json, load_app
from server_layer_defects_helpers import plot_for
_SEQ = itertools.count()
_TMP = tempfile.mkdtemp(prefix="dash_parity_")
#: Ten observations, five per group, with a second numeric variable, an
#: integer-valued one, and a %td date.  ``foreign`` carries value labels so a
#: dropdown, a facet title and a tooltip all have a label to show.
_DF = pd.DataFrame({
    "mpg": [22.0, 17.0, 25.0, 30.0, 21.0, 19.0, 14.0, 28.0, 16.0, 23.0],
    "weight": [2930.0, 3350.0, 2200.0, 1800.0, 3000.0, 3100.0, 4080.0,
               2010.0, 3600.0, 2650.0],
    "foreign": [0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0],
    "price": [4099.0, 4749.0, 3799.0, 4816.0, 5788.0, 4453.0, 5189.0,
              10372.0, 4082.0, 11385.0],
    "rep": [3.0, 4.0, 3.0, 5.0, 4.0, 3.0, 5.0, 4.0, 3.0, 4.0],
    "when": [15340.0, 15341.0, 15342.0, 15343.0, 15344.0, 15345.0, 15346.0,
             15347.0, 15348.0, 15349.0],
})
_VALUE_LABELS = {"origin": {"0": "Domestic", "1": "Foreign"}}
_LABEL_NAMES = {"foreign": "origin"}
# ---------------------------------------------------------------------------
# Differences that are CORRECT, with the reason. Anything not listed here is
# a failure.  Each key is consulted by name in the code below; the guard on
# the list checks that.
# ---------------------------------------------------------------------------
ALLOWED = {
    "aggregate layers recompute live": (
        "The server recomputes histogram bins, fitted lines and kernel "
        "densities from the filtered rows on every widget move; standalone "
        "precomputes them and rescales in JS. The INITIAL values must still "
        "agree, which is what this file checks: the profile carries every "
        "coordinate a glyph draws at build time."
    ),
    "linked graphs share one source": (
        "Standalone always builds one ColumnDataSource per dashboard and "
        "filters with CDSView; the server builds one per graph unless "
        "link() says otherwise. Source identity is therefore not compared; "
        "the rows a renderer draws through its view are."
    ),
    "layout(bs) is standalone markup": (
        "The saved layout(bs) page is HTML: each bs row a flex row of "
        "db-col-lg-N cells, each cell one separately embedded Bokeh "
        "component, so it has no Bokeh layout root to walk.  The served "
        "document draws the same rows and spans as a Bokeh GridBox of 12 "
        "columns (WP-21 TR-21.4).  For a layout(bs) entry the WHOLE page is "
        "therefore read from its markup, in page order -- title, subtitle, "
        "filter bar, tabs and grid alike (_bs_markup_page, WP-28 E14) -- "
        "each part spelled as _layout_tree spells its served twin, and the "
        "served document's nested Columns (built only for CSS sizing) are "
        "unwrapped to the same flat list (_unwrap_columns) before the two "
        "are compared.  The grid's cells are placed where a browser at "
        "992px or more places them (a bs row starts a line; a cell that "
        "would carry the line past 12 columns starts the next) and "
        "compared with the served GridBox's children: content, row, "
        "column and spans.  What the markup does below 992px, where it "
        "reflows, has no served counterpart and is not compared; "
        "dash.sthlp says the served grid keeps its spans down to a 768px "
        "window, then stacks, and takes the saved page's half rows and "
        "KPI cell heights between 768 and 991px (TR-27.2, WP-28 E14).  "
        "One difference remains outside this comparison and is not fixed: "
        "under filterposition(left) the saved page draws the title inside "
        "the content column beside the filter sidebar, where the served "
        "app draws it above sidebar and content -- a layout(bs) entry "
        "never sets filterposition(left)."
    ),
    "the move oracle draws no stale cue": (
        "After a move the served page marks a fit drawn from Stata's own "
        "points (estopts()/predopts()/estcmd()), which neither mode refits, "
        "with the saved page's cue: its legend keys gain ' (unfiltered)' "
        "(WP-32).  The move entries' oracle is the saved renderer over the "
        "kept rows, a build, which marks nothing; the saved page's cue is "
        "drawn by its own script.  The chrome comparison drops the served "
        "suffix, and TestTheRuntimeNotesAgree compares the cue of both "
        "pages after the move, the saved one through its own script."
    ),
    "a served session's recompute cue": (
        "A served SESSION -- the launched app a browser connects to, never "
        "a document built in process -- recomputes a move on its worker "
        "thread and shows a hidden 'Updating...' status Div (named "
        "dash_updating) in the filter row meanwhile (WP-30 P1.31b); the "
        "saved page recomputes in its own script, at once, and has none.  "
        "Hidden at rest, it draws nothing; the launched-process comparison "
        "drops it and compares the rest (WP-32)."
    ),
}
from conftest import render_models, trial_by_blocks  # noqa: E402
from conftest import is_key_proxy  # noqa: E402


def _allowed(key):
    """The reason for a tolerated difference, looked up where it is
    tolerated -- so the allowance list and the code that honours it cannot
    drift apart (``TestTheAllowanceListIsExplicit``)."""
    return ALLOWED[key]


def _build_options(bo=None):
    b = {"layout": "auto", "link": "", "filter": "", "theme": "",
         "scheme": "", "session_scheme": "", "title": "", "subtitle": "",
         "registry": "", "tabs": "", "filter_position": "top",
         "level": "95", "formats": {}}
    b.update(bo or {})
    return b


def _spec(plots=None, build_options=None, graph_options=None, graphs=None,
          kpis=None, if_expr="", in_expr="", images=None):
    """A master spec with one graph (``plots``) or several (``graphs``).

    ``graphs`` is a list of ``(name, plots, graph_options, extra)`` where
    ``extra`` holds graph-level keys such as ``if_expr``.  The registry is
    the graphs then the KPIs, in that order, unless ``build_options`` names
    one -- which is the order ``dash.ado`` records for a user who registers
    a graph and then a KPI.
    """
    if graphs is None:
        graphs = [("g1", plots, graph_options,
                   {"if_expr": if_expr, "in_expr": in_expr})]
    gs, names = [], []
    for entry in graphs:
        name, gplots, go, extra = (list(entry) + [None, None])[:4]
        go = dict(go or {})
        go.setdefault("name", name)
        gd = {"name": name, "graph_options": go, "options": dict(go),
              "plots": gplots}
        gd.update(extra or {})
        gs.append(gd)
        names.append(name)
    bo = _build_options(build_options)
    if not bo["registry"]:
        bo["registry"] = " ".join(
            names + [k.get("name", "") for k in (kpis or [])]
            + [i.get("name", "") for i in (images or [])])
    out = {"graphs": gs, "kpis": list(kpis or []), "build_options": bo}
    # Image panels (WP-33 33-06): the key only when there are any, as
    # dash.ado writes it.
    if images:
        out["images"] = [dict(i) for i in images]
    return out


def _kpi(name="k1", stat="mean", var="mpg", **kw):
    k = {"name": name, "stat": stat, "var": var, "fmt": "", "title": name,
         "subtitle": "", "color": "", "bgcolor": "", "update": "filter"}
    k.update(kw)
    return k


def _write(spec):
    tag = next(_SEQ)
    sp = os.path.join(_TMP, f"spec_{tag}.json")
    dp = os.path.join(_TMP, f"data_{tag}.json")
    # WP-34 TR-4: build_options' "_parity_frame" (never written to the
    # spec) names a variant of _DF: "missing_first_y", mpg missing in row 1.
    bo = dict(spec.get("build_options") or {})
    variant = bo.pop("_parity_frame", "")
    if variant:
        spec = dict(spec, build_options=bo)
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    # WP-33 33-07: a spec mapping a split column gets its frame's own
    # copy of `when', the %tm month of each %td day.
    df = _DF
    if variant == "missing_first_y":
        df = _DF.assign(mpg=[float("nan")] + list(_DF["mpg"][1:]))
    # WP-47 PIC-17: price missing in rows 2 and 10 (weights 3350 and
    # 2650), a rarea's second bound missing inside the series and, once a
    # move keeps Foreign, at its last row.
    if variant == "price_gaps":
        df = _DF.assign(price=[float("nan") if i in (1, 9) else v
                               for i, v in enumerate(_DF["price"])])
    if (spec.get("build_options") or {}).get("frame_cols"):
        day = pd.Timestamp("1960-01-01") + pd.to_timedelta(_DF["when"],
                                                           unit="D")
        df = _DF.assign(__dashm1=((day.dt.year - 1960) * 12
                                  + day.dt.month - 1).astype(float))
    with open(dp, "w") as fh:
        json.dump(make_data_json(df, _VALUE_LABELS, _LABEL_NAMES), fh)
    return tag, sp, dp


def _standalone_page(spec):
    """(renderer, warnings, page) from the saved-dashboard renderer."""
    _, sp, dp = _write(spec)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        page = r.render()
    return r, sorted(str(w.message) for w in caught), page


def _standalone(spec):
    """(renderer, warnings) from the saved-dashboard renderer.

    The page is dropped, so Bokeh's serialisation of it -- about two
    fifths of a render -- is skipped (``file_html``, after every model is
    built and finished: conftest.render_models); a test that reads
    the page calls ``_standalone_page``."""
    _, sp, dp = _write(spec)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = render_models(dr.DashRenderer(sp, dp))
    return r, sorted(str(w.message) for w in caught)


def _served(spec):
    """(document, warnings) from the generated server app.

    The import is outside the warning capture: a generated app calls
    ``make_document(curdoc())`` at import time, and counting its warnings
    twice would misreport them.  Build-time warnings are captured with the
    document's -- the saved renderer raises everything in one ``render()``,
    so the two lists are comparable only as a whole.
    """
    doc, got, _ = _served_build(spec, trial=False)
    return doc, got


def _served_build(spec, trial):
    """(document, warnings, trial notes) from the generated server app.

    With *trial* the app is built as ``dash build, server`` builds it, with
    its one trial drawing (``build(trial=True)``), and the third item is
    every note that build raised, sorted; the notes the trial re-raised
    (``_dash_trial_render``'s return) are taken back out of the warnings,
    which stay the build's own plus the document's draw.  One build serves
    both comparisons, where TestTheServedBuildNamesTheSavedNotes built
    every entry's app a second time (02nov2026).  Without *trial* the third
    item is None.
    """
    tag, sp, dp = _write(spec)
    ap = os.path.join(_TMP, f"app_{tag}.py")
    raised = []
    real = dr._dash_trial_render

    def _kept(source):
        notes = real(source)
        raised.extend(notes)
        return notes

    with warnings.catch_warnings(record=True) as built:
        warnings.simplefilter("always")
        if trial:
            with trial_by_blocks(dr), \
                    mock.patch.object(dr, "_dash_trial_render", _kept):
                dr.ServerAppBuilder(sp, dp).build(ap, trial=True)
        else:
            dr.ServerAppBuilder(sp, dp).build(ap)
    every = [str(w.message) for w in built]
    own = list((Counter(every) - Counter(raised)).elements())
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mod = load_app(ap, f"_parity_{tag}", draw=False)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = Document()
        mod.make_document(doc)
    return (doc, sorted(own + [str(w.message) for w in caught]),
            sorted(every) if trial else None)


def _num(x):
    """A float rounded to six significant digits; the two modes compute
    through the same helpers, so anything looser than this is drift."""
    if isinstance(x, float):
        if math.isnan(x):
            return "nan"
        return float(f"{x:.6g}")
    return x


def _spec_of(v):
    """A Bokeh dataspec as ``("field", name)`` or ``("value", v)``."""
    if isinstance(v, str):
        return ("field", v)
    if isinstance(v, dict):
        if "field" in v:
            return ("field", v["field"])
        if "value" in v:
            return ("value", _num(v["value"]))
    f = getattr(v, "field", None)
    if isinstance(f, str):
        return ("field", f)
    val = getattr(v, "value", None)
    if val is not None and not hasattr(val, "field"):
        return ("value", _num(val))
    if isinstance(v, (int, float)):
        return ("value", _num(v))
    # WP-47 basic:PT-4: an outline edge drawn by an expression is compared
    # on its code and its plain arguments (the edge, the move, the specs it
    # reads), never on the models' ids, which each mode numbers itself.
    e = getattr(v, "expr", None)
    if type(e).__name__ == "CustomJSExpr":
        import hashlib
        a = dict(e.args or {})
        a.pop("fig", None)
        plain = json.dumps(a, sort_keys=True,
                           default=lambda o: type(o).__name__)
        return ("expr", hashlib.sha256(e.code.encode()).hexdigest()[:12],
                plain)
    return ("other", str(v)[:40])


def _drawn(r):
    """``(data, row_indices)`` a renderer draws, honouring its CDSView.

    The source's identity is not part of the profile, only the rows seen
    through the view: ``_allowed("linked graphs share one source")``.

    A row the view names past the source's end is not drawn: BokehJS
    ignores such an index (it logs an out-of-bounds warning) and reads a
    BooleanFilter no further than the source's length.  A served view left
    counting the rows of an unfiltered source used to raise IndexError
    here instead of comparing unequal.
    """
    src = getattr(r, "data_source", None)
    if src is None:
        return None, None
    data = dict(src.data)
    first = next(iter(data), None)
    n = len(data[first]) if first else 0
    view = getattr(r, "view", None)
    filt = getattr(view, "filter", None) if view is not None else None
    idx = getattr(filt, "indices", None) if filt is not None else None
    if idx is None and filt is not None:
        bools = getattr(filt, "booleans", None)
        if bools is not None:
            idx = [i for i, b in enumerate(list(bools)[:n]) if b]
    if idx is None:
        return data, list(range(n))
    return data, [i for i in idx if 0 <= i < n]
_STYLE = ("marker", "size", "fill_color", "line_color", "line_width",
          "line_dash", "fill_alpha", "line_alpha", "angle")
_COORDS = ("x", "y", "left", "right", "top", "bottom", "x0", "x1", "y0",
           "y1", "xs", "ys", "base", "upper", "lower", "width", "height",
           # WP-30 P1.9a: an area's second edge, upright (VArea) or turned
           # (HArea).
           "x2", "y2",
           # WP-31 C9: a weighted marker's size column, compared by value.
           "size")


def _glyph_profile(fig):
    """Per glyph: its type, style, and the rows and coordinates it draws.

    This used to collect seven style properties and nothing else, so a
    served fit drawn from ten rows of the OLD line, a histogram binned over
    unqualified rows, or a pci layer that drew nothing at all, all compared
    equal to the saved dashboard as long as the colour matched.

    The coordinates are the ones drawn at build time; what a widget move
    does to them afterwards is ``_allowed("aggregate layers recompute
    live")`` and is compared by ``TestAFilterMoveAgrees`` against the saved
    renderer given the equivalent qualifier.
    """
    prof = []
    for r in fig.renderers:
        g = getattr(r, "glyph", None)
        if g is None:
            continue
        # WP-42 CV-7: legend-only proxies draw nothing
        if is_key_proxy(r):
            continue
        entry = {"type": type(g).__name__, "visible": r.visible}
        # WP-28 E14: a linked figure's nonselection alpha, and whether this
        # renderer draws the link group's own shared source -- a served
        # rspike/rconnected used to build a private source every time, so
        # a selection on the group never reached it, and a served brush
        # dimmed at Bokeh's 0.1 where the saved page dims at 0.15.  Neither
        # was part of the profile, so both drifted unseen.
        ns = getattr(r, "nonselection_glyph", None)
        entry["dim"] = (
            _num(float(ns.fill_alpha))
            if ns is not None and getattr(ns, "fill_alpha", None) is not None
            else None,
            _num(float(ns.line_alpha))
            if ns is not None and getattr(ns, "line_alpha", None) is not None
            else None,
        )
        entry["on_link_source"] = bool(
            getattr(getattr(r, "data_source", None), "_dash_link_source",
                   False))
        # WP-29 P0.17: a saved page mutes a frozen layer while it is
        # stale; the served app refits and never mutes one.
        entry["muted"] = bool(getattr(r, "muted", False))
        for attr in _STYLE:
            if not hasattr(g, attr):
                continue
            v = getattr(g, attr)
            if isinstance(v, (list, tuple)):
                v = list(v)
            if isinstance(v, (str, int, float, list)) or v is None:
                entry[attr] = v
            else:
                entry[attr] = _spec_of(v)
        data, idx = _drawn(r)
        entry["rows"] = len(idx) if idx is not None else None
        # WP-29 P0.16: a colour-mapped glyph is compared on its colours --
        # the mapper and the colour value of every drawn row -- not on the
        # name of the derived column it reads, which each mode numbers on
        # its own source (__dash_cvar<k>_<var>).
        _cs = _colour_of(g, data, idx)
        if _cs is not None:
            entry["colour"] = _cs
            for attr in ("fill_color", "line_color"):
                sp = entry.get(attr)
                if (isinstance(sp, tuple) and sp[0] == "field"
                        and (str(sp[1]).startswith(_CVAR_PREFIX)
                             or str(sp[1]).startswith("_cvar_"))):
                    entry[attr] = ("field", "<colour bins>")
        coords = {}
        if data is not None:
            for attr in _COORDS:
                if not hasattr(g, attr):
                    continue
                sp = _spec_of(getattr(g, attr))
                if sp[0] == "field" and sp[1] in data:
                    col = data[sp[1]]
                    vals = []
                    for i in idx:
                        v = col[i]
                        if hasattr(v, "__len__") and not isinstance(v, str):
                            vals.append(tuple(
                                _num(float(z)) if isinstance(z, (int, float))
                                else str(z) for z in v))
                        else:
                            try:
                                vals.append(_num(float(v)))
                            except (TypeError, ValueError):
                                vals.append(str(v))
                    coords[attr] = (sp[1], vals)
                else:
                    coords[attr] = sp
        entry["coords"] = coords
        prof.append(entry)
    return prof
#: The derived colour column's prefix (WP-29 P0.16); "_cvar_" before it.
_CVAR_PREFIX = getattr(dr, "_DASH_CVAR_PREFIX", "__dash_cvar")


def _colour_of(g, data, idx):
    """A glyph's colour mapping, as plain data: the mapper's type, factors,
    palette, range and nan_color, and the colour value of each drawn row
    (None kept as None).  None for a glyph with no colour mapper."""
    v = getattr(g, "fill_color", None)
    tr = v.get("transform") if isinstance(v, dict) else getattr(
        v, "transform", None)
    field = v.get("field") if isinstance(v, dict) else getattr(
        v, "field", None)
    if tr is None or not isinstance(field, str):
        return None
    col = list((data or {}).get(field, []))
    vals = []
    for i in (idx or []):
        x = col[i] if i < len(col) else None
        # A date column the served app holds as datetime64 and the saved
        # page's script writes back as epoch ms (WP-32): one form.
        if isinstance(x, np.datetime64):
            x = None if np.isnat(x) else int(
                x.astype("datetime64[ms]").astype("int64"))
        if isinstance(x, float):
            x = None if math.isnan(x) else _num(x)
        vals.append(x)
    factors = getattr(tr, "factors", None)
    return {"mapper": type(tr).__name__,
            "factors": list(factors) if factors is not None else None,
            "palette": list(getattr(tr, "palette", []) or []),
            "low": _num(getattr(tr, "low", None)),
            "high": _num(getattr(tr, "high", None)),
            "nan_color": str(getattr(tr, "nan_color", "")),
            "values": vals}


def _label_of(item):
    lab = item.label
    if isinstance(lab, dict):
        return lab.get("value", lab)
    return getattr(lab, "value", str(lab))


def _sides(fig):
    return (list(fig.center) + list(fig.above) + list(fig.below) +
            list(fig.left) + list(fig.right))


def _drawn_text(v):
    """The text a LabelSet draws for one value, as the browser writes it.

    The page interpolates the value into a string, so a float 22.0 is drawn
    "22" and the string "22" is drawn "22": two columns that draw the same
    text compare equal, and a formatted "22.0" does not.
    """
    if isinstance(v, float):
        if math.isnan(v):
            return "NaN"
        if v.is_integer() and abs(v) < 1e21:
            return str(int(v))
        return repr(float(v))
    return str(v)


def _mlabel_renderers(fig):
    """*fig*'s marker-label renderers (WP-47 MS-15): Text glyphs tagged
    ``dash_mlabel``, in renderer order."""
    return [r for r in fig.renderers
            if type(getattr(r, "glyph", None)).__name__ == "Text"
            and dr._DASH_MLABEL_TAG in (r.glyph.tags or [])]


def _annotations(fig):
    """The annotations a figure carries, as comparable dicts.

    Glyph properties were compared and annotations were not, so the served
    marker labels could use a second size table, a different default font and
    different offsets (measured: 14px at (5, 5) against the renderer's 15px at
    (4, 0)), and the served note and caption could sit on top of each other,
    without this file noticing.  The legend is an annotation too: its keys,
    size, visibility, placement, orientation and click policy all drifted.

    WP-16 added the legend's side panel, columns, rows and label colour: a
    scheme's ``clockdir legend_position`` moves the legend into a panel and
    ``numstyle legend_cols`` sets its columns, and neither was recorded, so
    a placement applied in one mode only would have compared equal.
    """
    out = []
    panel = {}
    for side in ("center", "above", "below", "left", "right"):
        for r in getattr(fig, side):
            panel.setdefault(id(r), side)
    # WP-47 MS-15: the marker labels are Text glyph renderers (tagged
    # dash_mlabel), profiled as the LabelSets they were: kind "MarkerLabel".
    for r in _sides(fig) + _mlabel_renderers(fig):
        if isinstance(r, LabelSet) or r in _mlabel_renderers(fig):
            _, idx = _drawn(r)
            _lr = not isinstance(r, LabelSet)
            # WP-22: the angle mlabangle() sets and the text each label
            # draws -- the texts mlabformat() formats.  The texts are taken
            # from the rows the model reads (a LabelSet's `source', a
            # renderer's `data_source'), as the browser draws them.
            _src = r.data_source if _lr else getattr(r, "source", None)
            r = r.glyph if _lr else r
            _tf = _spec_of(r.text)
            _col = (list(_src.data.get(_tf[1], []))
                    if _tf[0] == "field" and _src is not None else [])
            # WP-30 P1.24: mlabvposition() sets the offsets, align and
            # baseline per row, as fields; their values are recorded beside
            # the texts, so a per-row clock that drifts is seen.
            def _rows_of(v):
                _sv = _spec_of(v)
                if _sv[0] == "field" and _src is not None:
                    return [_num(x) if isinstance(x, (int, float))
                            else str(x)
                            for x in list(_src.data.get(_sv[1], []))]
                return None
            out.append({"kind": "MarkerLabel" if _lr else "LabelSet",
                        "text": _tf,
                        "font": r.text_font_size,
                        "color": _spec_of(r.text_color),
                        # WP-30 P1.4b: the scheme's label opacity.
                        "alpha": _spec_of(r.text_alpha),
                        "x_offset": r.x_offset, "y_offset": r.y_offset,
                        "per_row": [_rows_of(r.x_offset),
                                    _rows_of(r.y_offset),
                                    _rows_of(r.text_align),
                                    _rows_of(r.text_baseline)],
                        "angle": _spec_of(r.angle),
                        "angle_units": r.angle_units,
                        "texts": [_drawn_text(v) for v in _col],
                        "rows": len(idx or [])})
        elif isinstance(r, Label):
            # Position too: the served caption sat at y = -12, where the
            # saved renderer's own comment says a Label is clipped and
            # never drawn, and this profile did not look.  WP-30 P1.2a: a
            # Label pinned to the title by Node coordinates (economist's
            # in-band note) records its target, symbol and anchor.
            def _coord(v):
                if isinstance(v, Node):
                    return ("node", type(v.target).__name__, v.symbol,
                            v.offset)
                return _num(float(v))
            out.append({"kind": "Label", "text": r.text,
                        "font": r.text_font_size, "color": r.text_color,
                        "x": _coord(r.x), "y": _coord(r.y),
                        "x_units": r.x_units, "y_units": r.y_units,
                        "anchor": str(r.anchor),
                        "background": r.background_fill_color,
                        # WP-30 P1.10: added text's angle, justification,
                        # axis pair, box and tag.
                        "angle": _num(float(r.angle)),
                        "align": r.text_align,
                        "range_names": (r.x_range_name, r.y_range_name),
                        "border": (r.border_line_color,
                                   _num(float(r.border_line_width))),
                        "padding": str(r.padding),
                        "tags": list(r.tags or []),
                        "index": (fig.center.index(r)
                                  if r in fig.center else None)})
        elif isinstance(r, Title) and r is not fig.title \
                and "dash_stale_cue" not in (r.tags or []):
            # WP-30 P1.2a: subtitle(), note() and caption() are side-panel
            # Titles placed by the scheme's clock and justification.
            out.append({"kind": "Title", "text": r.text,
                        "font": r.text_font_size, "color": r.text_color,
                        "align": r.align, "font_style": r.text_font_style,
                        "side": panel.get(id(r)),
                        "background": r.background_fill_color,
                        # Ranked among the Titles compared here: the saved
                        # page's stale cue (put first in fig.above, never
                        # compared) shifted every above row by one, which
                        # showed once a by() panel label sat there (WP-30
                        # P1.15a).
                        "rank": [x for x in getattr(fig, panel.get(id(r)))
                                 if isinstance(x, Title) and
                                 "dash_stale_cue" not in (x.tags or [])
                                 ].index(r)})
        elif isinstance(r, Span):
            out.append({"kind": "Span", "dimension": r.dimension,
                        "location": _num(r.location), "color": r.line_color,
                        "width": r.line_width, "dash": list(r.line_dash or []),
                        # WP-29 P0.5: the range the line is drawn on.
                        "range_names": (r.x_range_name, r.y_range_name)})
        elif isinstance(r, Legend):
            out.append({"kind": "Legend",
                        "items": [(_label_of(i),
                                   [type(x.glyph).__name__
                                    for x in i.renderers])
                                  for i in r.items],
                        "font": r.label_text_font_size,
                        "label_color": r.label_text_color,
                        "visible": r.visible,
                        "side": panel.get(id(r)),
                        "location": str(r.location),
                        "orientation": r.orientation,
                        "ncols": r.ncols, "nrows": r.nrows,
                        "click_policy": r.click_policy,
                        "background": r.background_fill_color,
                        "border": r.border_line_color})
        elif isinstance(r, ColorBar):
            # WP-29 P0.16: the colour bar's title, mapper and range.
            m = r.color_mapper
            out.append({"kind": "ColorBar", "title": r.title,
                        "mapper": type(m).__name__,
                        "low": _num(getattr(m, "low", None)),
                        "high": _num(getattr(m, "high", None)),
                        "side": panel.get(id(r)),
                        # WP-30 P1.4b: the scheme's text and tick chrome.
                        "label_font": r.major_label_text_font_size,
                        "label_color": r.major_label_text_color,
                        "title_font": r.title_text_font_size,
                        "title_color": r.title_text_color,
                        "title_style": r.title_text_font_style,
                        "tick_color": r.major_tick_line_color,
                        "tick_in": r.major_tick_in,
                        "tick_out": r.major_tick_out,
                        "background_alpha": r.background_fill_alpha,
                        # WP-30 P1.15c: a by() panel label's box -- its
                        # fill, outline and text.
                        "name": r.name,
                        "box": ((list(getattr(m, "palette", []) or [])[:1],
                                 r.bar_line_color,
                                 sorted((str(k), str(v)) for k, v in
                                        (r.major_label_overrides or {})
                                        .items()))
                                if r.name == "dash_by_label_box" else None)})
        elif isinstance(r, BoxAnnotation):
            # WP-35 plot:PT-4: an edge left at Bokeh's default is a Node of
            # the frame, a model of its own in each document; it is
            # recorded by what it points at, as a Label's is.
            def _edge(v):
                if isinstance(v, Node):
                    return ("node", type(v.target).__name__
                            if not isinstance(v.target, str) else v.target,
                            v.symbol, v.offset)
                return _num(v)
            out.append({"kind": "BoxAnnotation",
                        "left": _edge(r.left), "right": _edge(r.right),
                        "top": _edge(r.top), "bottom": _edge(r.bottom),
                        "fill": r.fill_color, "alpha": r.fill_alpha})
        elif isinstance(r, Band):
            out.append({"kind": "Band"})
        elif isinstance(r, Arrow):
            out.append({"kind": "Arrow", **_arrow_heads(r)})
    # WP-31 C1: pcarrow's heads are a glyph the page's script fills from the
    # rows of the shaft's source; profiled as the arrows they head, with
    # the head's form and style.
    for m in fig.references():
        if isinstance(m, CustomJS) and m.name == "dash_arrow_head":
            out.append({"kind": "Arrow", **_script_heads(m)})
    return sorted(out, key=lambda d: json.dumps(d, sort_keys=True,
                                                default=str))


def _script_heads(cb):
    """What one arrowhead script (WP-31 C1) draws, in _arrow_heads' form:
    ``start``/``end`` its head form at each end, the head glyph's colour
    and width, and the (x1, y1, x2, y2) of every row of the source it
    reads with four finite coordinates."""
    a = cb.args
    data = dict(a["src"].data)
    hr = a["hr"]
    form = (type(hr.glyph).__name__, _num(float(a["barb"])),
            _num(float(a["ang"])))

    def at(col, i):
        try:
            return _num(float(dr._dash_float_values(
                pd.Series([data[col][i]]))[0]))
        except (TypeError, ValueError):
            return str(data[col][i])

    cols = [a[k] for k in ("x1", "y1", "x2", "y2")]
    rows = []
    for i in range(len(data.get(cols[0], []))):
        row = tuple(at(c, i) for c in cols)
        if all(isinstance(v, float) and not math.isnan(v) for v in row):
            rows.append(row)
    def colour(v):
        # WP-31 C8a: a colorvar() head reads its shaft's colour column
        # through a mapper; recorded as the field, plain data (the mapper
        # is a model of its own document).
        return _spec_of(v) if getattr(v, "transform", None) is not None \
            else v
    return {"start": str(form) if int(a["ends"]) == 2 else None,
            "end": str(form), "color": colour(hr.glyph.line_color),
            "width": hr.glyph.line_width,
            "fill": colour(getattr(hr.glyph, "fill_color", None)),
            "head_px": sorted({_num(float(v)) for v in
                               data.get(a["hpx"], [])}),
            "arrows": sorted(rows)}


def _arrow_heads(a):
    """What one Arrow annotation draws: its heads, its style, and the
    (x_start, y_start, x_end, y_end) of every arrow it draws, read from
    its source where a coordinate is a field.

    Arrow annotations were not profiled, so pcarrow's heads could stay
    where they were drawn after a filter move while the shafts followed
    it, and every move comparison passed (BUGS.md, 24sep2026).  The rows
    are sorted: one annotation per row and one annotation over a source
    of rows draw the same arrows."""
    data = dict(a.source.data) if a.source is not None else {}
    specs = [_spec_of(getattr(a, k)) for k in ("x_start", "y_start",
                                              "x_end", "y_end")]
    n = max([len(data[s[1]]) for s in specs
             if s[0] == "field" and s[1] in data] or [1])

    def at(s, i):
        v = data[s[1]][i] if s[0] == "field" and s[1] in data else s[1]
        try:
            v = float(dr._dash_float_values(pd.Series([v]))[0])
        except (TypeError, ValueError):
            return str(v)
        return _num(v)

    rows = []
    for i in range(n):
        row = tuple(at(s, i) for s in specs)
        # BokehJS draws no arrow with a missing coordinate.
        if all(isinstance(v, float) and not math.isnan(v) for v in row):
            rows.append(row)
    return {"start": type(a.start).__name__ if a.start else None,
            "end": type(a.end).__name__ if a.end else None,
            "color": a.line_color, "width": a.line_width,
            "arrows": sorted(rows)}


def _arrows_of(annotations):
    """Every arrow the Arrow annotations of one figure profile draw, as
    one sorted list, with each annotation's style."""
    out = []
    for x in annotations:
        if x["kind"] == "Arrow":
            out.extend((x["start"], x["end"], x["color"], x["width"], a)
                       for a in x["arrows"])
    return sorted(out, key=lambda d: json.dumps(d, sort_keys=True,
                                                default=str))


def _tools(fig):
    """Tool types, and for a hover its tooltips, formatters and scope.

    GAPS.md D2's hover findings -- no tooltip at all on a served bar, a
    served ``hover(foreign)`` ignored -- were invisible because tools were
    not collected.

    The toolbar's tools are kept in the order the figure holds them (WP-21):
    sorted, two toolbars holding the same tools in a different order
    compared equal.  The hover tools follow them, sorted.
    """
    out, hovers = [], []
    for t in fig.tools:
        e = {"type": type(t).__name__}
        if isinstance(t, HoverTool):
            tt = t.tooltips
            e["tooltips"] = (list(tt) if isinstance(tt, (list, tuple))
                             else str(tt))
            # A CustomJSHover is its type and args (WP-28 S12): its id
            # differs per document, its format is what must agree.
            e["formatters"] = {
                k: (str(v) if isinstance(v, str)
                    else (type(v).__name__,
                          sorted((getattr(v, "args", None) or {}).items())))
                for k, v in (t.formatters or {}).items()}
            e["mode"] = t.mode
            rs = t.renderers
            e["renderers"] = (sorted(type(x.glyph).__name__ for x in rs)
                              if isinstance(rs, list) else str(rs))
            hovers.append(e)
        else:
            out.append(e)
            _svg_action(t, e)
    return out + sorted(hovers, key=lambda d: json.dumps(d, sort_keys=True,
                                                         default=str))


def _grid_toolbar(grid):
    """A grid's own toolbar: the side of the grid it sits on, and what it
    holds besides the proxies for its figures' tools -- the one save button
    ``gridplot()`` merges them into, with the file it writes (WP-21).
    BokehJS exports the whole grid through it.  The side is compared since
    a by() graph's cell on the saved layout(bs) page kept its toolbar on
    the right while the served cell's sat above."""
    return (grid.toolbar_location,
            [_svg_action(t, (type(t).__name__, getattr(t, "filename", None)))
             for t in grid.toolbar.tools if not isinstance(t, ToolProxy)])


def _svg_action(tool, entry):
    """*entry* with, for a ``CustomAction`` (WP-30 P1.28b: the Save as SVG
    action), its description, tags, callback arg names but the model, and
    the file name it writes, so a drift between modes is seen.  A dict
    *entry* gains them as keys; a tuple is returned extended."""
    if type(tool).__name__ != "CustomAction":
        return entry
    args = dict(getattr(tool.callback, "args", None) or {})
    extra = {"description": tool.description, "tags": list(tool.tags),
             "args": sorted(k for k in args if k != "grid"),
             "name": args.get("name")}
    if isinstance(entry, dict):
        entry.update(extra)
        return entry
    return entry + tuple(sorted(extra.items(), key=lambda kv: kv[0]))


def _plain_arg(v):
    """A formatter arg as plain data: a model (alternate's base formatter,
    WP-31 D6) as its type, its own args and its code."""
    from bokeh.model import Model
    if isinstance(v, Model):
        return (type(v).__name__,
                tuple(sorted((k, _plain_arg(x)) for k, x in
                             (getattr(v, "args", None) or {}).items())),
                getattr(v, "code", None))
    return v


def _axes(fig):
    def one(a):
        ori = a.major_label_orientation
        return {"type": type(a).__name__, "label": a.axis_label,
                "formatter": type(a.formatter).__name__,
                "formatter_args": sorted(
                    (k, _plain_arg(v)) for k, v in
                    (getattr(a.formatter, "args", None) or {}).items()),
                "ticker": type(a.ticker).__name__,
                "ticks": ([_num(float(t)) for t in a.ticker.ticks]
                          if hasattr(a.ticker, "ticks") else None),
                "visible": a.visible,
                # WP-29 P0.5: which range the axis reads, and the tick-only
                # positions ytick()/ytick(..., axis(2)) put on it.
                "range_names": (a.x_range_name, a.y_range_name),
                "tick_extra": (sorted(_num(float(v)) for v in
                                      (a.ticker.args or {}).get("extra", []))
                               if type(a.ticker).__name__ == "CustomJSTicker"
                               else None),
                "label_font": a.axis_label_text_font_size,
                "tick_font": a.major_label_text_font_size,
                "orientation": (ori if isinstance(ori, str)
                                else _num(float(ori))),
                # WP-30 P1.2a: the scheme's axis chrome and panel.
                "label_style": a.axis_label_text_font_style,
                "tick_in": a.major_tick_in, "tick_out": a.major_tick_out,
                "tick_color": a.major_tick_line_color,
                "tick_width": _num(float(a.major_tick_line_width)),
                "line_color": a.axis_line_color,
                "minor_tick_color": a.minor_tick_line_color,
                # WP-30 P1.18a: the axis look.
                "minor_tick_in": a.minor_tick_in,
                "minor_tick_out": a.minor_tick_out,
                "label_color": a.major_label_text_color,
                "label_alpha": _num(float(a.major_label_text_alpha)),
                "label_standoff": a.major_label_standoff,
                "axis_label_standoff": a.axis_label_standoff,
                "line_dash": (a.axis_line_dash if isinstance(
                    a.axis_line_dash, str) else list(a.axis_line_dash)),
                "line_width": _num(float(a.axis_line_width)),
                "panel": next((side for side in ("left", "right", "above",
                                                 "below")
                               if a in getattr(fig, side)), None)}

    def rng(r):
        e = {"type": type(r).__name__}
        for attr in ("start", "end"):
            v = getattr(r, attr, None)
            if isinstance(v, (int, float)):
                e[attr] = _num(float(v))
        if getattr(r, "flipped", None):
            e["flipped"] = True
        # WP-28 B2: which renderers an autorange spans (the saved page
        # limited it to the graph's own source and the served app did not)
        # and which way the axis runs, a Range1d having no flipped.
        rs = getattr(r, "renderers", None)
        e["renderers"] = len(rs) if isinstance(rs, list) else "auto"
        e["reversed"] = dr._dash_range_reversed(r)
        return e

    return {"x": [one(a) for a in fig.xaxis], "y": [one(a) for a in fig.yaxis],
            "x_range": rng(fig.x_range), "y_range": rng(fig.y_range),
            "extra_x": {k: rng(v) for k, v in fig.extra_x_ranges.items()},
            "extra_y": {k: rng(v) for k, v in fig.extra_y_ranges.items()},
            "x_scale": type(fig.x_scale).__name__,
            "y_scale": type(fig.y_scale).__name__}


def _chrome(fig):
    """The figure's frame: fills, grids, axis lines and text colours, title,
    proportions.

    WP-16 added the MINOR grid colour, the grid line width, the axis line
    and axis text colours and the title's font style.  The minor grid was
    the case in point: both modes drew one under every scheme, and a fix
    to one mode only would have been invisible here because only the major
    grid's colour was recorded.

    The adversarial review of WP-16 (22sep2026) mutated the standalone
    models after a render and found what this profile still could not see:
    the minor grid's WIDTH (only its colour was recorded), the figure's
    ``aspect_ratio`` / ``min_height`` / ``max_height`` (the served app
    takes the scheme's graphsize ratio through its own fallback), and the
    axis line's width (``linewidth axisline``, which the scheme now sets).
    """
    t = fig.title
    ad = fig.toolbar.active_drag

    def axis(a):
        return {"line_color": a.axis_line_color,
                "line_width": _num(float(a.axis_line_width)),
                "label_color": a.axis_label_text_color,
                "tick_color": a.major_label_text_color}

    ar = fig.aspect_ratio
    return {
        "background_fill_color": fig.background_fill_color,
        "border_fill_color": fig.border_fill_color,
        "outline_line_color": fig.outline_line_color,
        # WP-30 P1.20a: the rest of the region styling.
        "outline_line_alpha": _num(float(fig.outline_line_alpha)),
        "outline_line_width": _num(float(fig.outline_line_width)),
        "outline_line_dash": list(fig.outline_line_dash),
        "border_line_color": fig.border_line_color,
        "border_line_width": _num(float(fig.border_line_width)),
        "xgrid": [g.grid_line_color for g in fig.xgrid],
        "ygrid": [g.grid_line_color for g in fig.ygrid],
        "xgrid_minor": [g.minor_grid_line_color for g in fig.xgrid],
        "ygrid_minor": [g.minor_grid_line_color for g in fig.ygrid],
        "xgrid_width": [g.grid_line_width for g in fig.xgrid],
        "ygrid_width": [g.grid_line_width for g in fig.ygrid],
        "xgrid_minor_width": [g.minor_grid_line_width for g in fig.xgrid],
        "ygrid_minor_width": [g.minor_grid_line_width for g in fig.ygrid],
        "xaxis": [axis(a) for a in fig.xaxis],
        "yaxis": [axis(a) for a in fig.yaxis],
        "title": t.text if t else "",
        "title_font": t.text_font_size if t else "",
        "title_color": t.text_color if t else "",
        "title_style": t.text_font_style if t else "",
        # WP-30 P1.2a: the title's alignment and side, the grid patterns.
        "title_align": t.align if t else "",
        "title_location": fig.title_location,
        "xgrid_dash": [list(g.grid_line_dash) for g in fig.xgrid],
        "ygrid_dash": [list(g.grid_line_dash) for g in fig.ygrid],
        "width": fig.width, "height": fig.height,
        "aspect_ratio": (_num(float(ar)) if isinstance(ar, (int, float))
                         else ar),
        "min_height": fig.min_height, "max_height": fig.max_height,
        "sizing_mode": fig.sizing_mode,
        "toolbar_location": fig.toolbar_location,
        "active_drag": (type(ad).__name__ if ad not in (None, "auto")
                        else str(ad)),
        "output_backend": fig.output_backend,
    }


def _figure_profile(fig):
    return {"glyphs": _glyph_profile(fig), "annotations": _annotations(fig),
            "tools": _tools(fig), "axes": _axes(fig), "chrome": _chrome(fig)}
_CARD_OPEN = re.compile(r"<div\b([^>]*)>", re.S)


def _css_color_of(style):
    """The ``color:`` declaration of a style attribute's text, anchored at
    a declaration boundary so ``background-color`` never matches."""
    m = re.search(r"(?:^|[;\s])color\s*:\s*([^;\"]+)", style or "")
    return m.group(1).strip() if m else None


def _kpi_card(div):
    """``(name, shown value, class, inline background?, stylesheet css,
    value colour, title colour)`` from a KPI card Div, or None for any
    other Div (or text).

    This reduced a card to ``(name, value)``, so its styling was never
    compared.  WP-16 styles the card from the scheme -- the legend box's
    colours as a ``.db-kpi-card`` class rule on a stylesheet attached to
    the Div, and no inline background unless bgcolor() was given -- and a
    card styled that way in one mode only must fail here.

    The value's and the title's colours were still not recorded (the
    adversarial review of 22sep2026 turned the standalone value #212529
    and the title #6c757d without this file noticing), and they are the
    very defaults WP-16 moved to the scheme's ``color text``: the title
    and subtitle divs carry it, the value div carries color() or it.
    """
    text = div.text if isinstance(div, Div) else div
    if not isinstance(text, str) or "kpi_val_" not in text:
        return None
    rest = text[text.find("kpi_val_"):]
    rest = rest.replace("&gt;", ">").replace("&lt;", "<")
    name = rest[len("kpi_val_"):rest.find('"')]
    o = rest.find(">")
    c = rest.find("<", o)
    m = _CARD_OPEN.search(text)
    attrs = m.group(1) if m else ""
    cls = re.search(r'class="([^"]*)"', attrs)
    style = re.search(r'style="([^"]*)"', attrs)
    inline_bg = bool(style and re.search(
        r"(?:^|[;\s])background(?:-color)?\s*:", style.group(1)))
    sheets = getattr(div, "stylesheets", None) or []
    css = "".join(getattr(s, "css", "") or "" for s in sheets)
    mv = re.search(r'id="kpi_val_[^"]*"\s+style="([^"]*)"', text, re.S)
    value_color = _css_color_of(mv.group(1)) if mv else None
    # The title div is the first div INSIDE the card's outer div.
    inner = _CARD_OPEN.search(text, m.end()) if m else None
    title_style = (re.search(r'style="([^"]*)"', inner.group(1))
                   if inner else None)
    title_color = _css_color_of(title_style.group(1)) if title_style else None
    return (name, rest[o + 1:c].strip(), cls.group(1) if cls else None,
            inline_bg, css, value_color, title_color)


def _widget_profile(w):
    e = {"type": type(w).__name__, "title": getattr(w, "title", None)}
    for attr in ("start", "end", "step"):
        v = getattr(w, attr, None)
        if isinstance(v, (int, float)):
            e[attr] = _num(float(v))
    v = getattr(w, "value", None)
    if isinstance(v, (list, tuple)):
        e["value"] = [_num(float(x)) if isinstance(x, (int, float)) else x
                      for x in v]
    elif isinstance(v, (int, float)):
        e["value"] = _num(float(v))
    elif v is not None:
        e["value"] = v
    opts = getattr(w, "options", None)
    if opts is not None:
        e["options"] = [list(o) if isinstance(o, (list, tuple)) else o
                        for o in opts]
    e["disabled"] = getattr(w, "disabled", None)
    return e


def _is_stale_status(m):
    """The saved page's hidden note that it does not refit (WP-29 P0.17):
    the standalone half of the allowance below, never a served model."""
    if isinstance(m, Div) and "dash_stale_status" in (m.tags or []):
        _allowed("aggregate layers recompute live")
        return True
    return False


def _is_saved_status_chrome(m):
    """The saved page's hidden error line (WP-31 H1, a Div tagged
    dash_error_status): page chrome only a saved page has, because only a
    saved page runs the dashboard in the browser's script -- its failure is
    written there, where the served app's Python logs it server-side.  It
    draws nothing and holds no data, so it is no difference between the
    modes' dashboards and needs no ALLOWED entry; any other model is
    compared."""
    return isinstance(m, Div) and "dash_error_status" in (m.tags or [])


def _is_saved_only(m):
    """Either saved-only status line (:func:`_is_stale_status`,
    :func:`_is_saved_status_chrome`)."""
    return _is_saved_status_chrome(m) or _is_stale_status(m)


def _layout_tree(m, figures):
    """:func:`_layout_node`, with the model's host ``html_attributes``
    (WP-31 K6: role and accessible name) appended as ``("attrs", items)``
    when it has any, so both modes must carry the same."""
    node = _layout_node(m, figures)
    attrs = getattr(m, "html_attributes", None)
    if attrs and isinstance(node, tuple):
        node = node + (("attrs", sorted(attrs.items())),)
    return node


def _layout_node(m, figures):
    """The document as nested plain data.

    A figure becomes ``("figure", i)`` and its profile is appended to
    ``figures`` -- so the tree compares placement and the figures compare
    content, and a figure's position in the document pairs it with its twin
    in the other mode.
    """
    if (isinstance(m, tuple) and len(m) == 3
            and isinstance(m[1], int) and isinstance(m[2], int)):
        # A GridPlot child is (model, row, col).  The position is part of
        # the layout: three panels in one column and the same three in two
        # columns hold the same children, and compared equal until the
        # mutation that made the served app ignore by(, cols(#)) went
        # unnoticed here.
        return ("at", m[1], m[2], _layout_tree(m[0], figures))
    if (isinstance(m, tuple) and len(m) == 5
            and all(isinstance(x, int) for x in m[1:])):
        # A GridBox child with its spans, (model, row, col, row_span,
        # col_span): the served layout(bs) grid.  The spans are the layout
        # as much as the position is.
        return ("at", m[1], m[2], m[3], m[4], _layout_tree(m[0], figures))
    if isinstance(m, (list, tuple)):
        return [_layout_tree(x, figures) for x in m
                if not _is_saved_only(x)]
    if m is None:
        return None
    tn = type(m).__name__
    if tn == "figure":
        figures.append(_figure_profile(m))
        return ("figure", len(figures) - 1)
    if isinstance(m, Div):
        card = _kpi_card(m)
        return ("Div", ("kpi",) + card if card else ("text", m.text))
    if isinstance(m, TabPanel):
        return ("TabPanel", m.title, _layout_tree(m.child, figures))
    if isinstance(m, Tabs):
        return ("Tabs", [_layout_tree(t, figures) for t in m.tabs])
    if tn == "DataTable":
        # A graph's data table (WP-31 H2t): its column titles and fields,
        # whether it is shown, and its cap, compared in both modes.
        return ("DataTable", [(c.title, c.field) for c in m.columns],
                m.visible, list(m.tags or []))
    if tn == "Toggle" and "dash_table_toggle" in (m.tags or []):
        return ("Toggle", m.label, m.active)
    if isinstance(m, Widget):
        return ("Widget", _widget_profile(m))
    if isinstance(m, GridPlot):
        # With its own toolbar: a grid whose save button wrote a different
        # file in one mode compared equal while only its children were read.
        return (tn, _grid_toolbar(m), _layout_tree(m.children, figures))
    if tn == "Plot" and getattr(m, "name", None) in ("dash_by_head",
                                                     "dash_by_foot"):
        # A by() grid's chrome cell (WP-30 P1.15a): its texts, sizes,
        # colours and alignment, compared in both modes, never skipped.
        rows = [m.title] + list(m.above) + list(m.below) + list(m.center)
        return ("chrome", m.name, [
            (type(x).__name__, x.text, x.text_font_size, x.text_color,
             getattr(x, "align", None)) for x in rows
            if type(x).__name__ in ("Title", "Label")])
    if tn == "Plot" and str(getattr(m, "name", None) or "").startswith(
            "dash_by_"):
        # A by() grid's side cell (WP-30 P1.15c): the axis-title text, the
        # overall legend's labels and the colour key's mapper, both modes.
        side = [x for s in ("left", "right", "above", "below", "center")
                for x in getattr(m, s)]
        return ("side", m.name, [
            (type(x).__name__, getattr(x, "text", None),
             [str(i.label) for i in getattr(x, "items", None) or []],
             type(getattr(x, "color_mapper", None)).__name__)
            for x in side if type(x).__name__ in ("Title", "Legend",
                                                  "ColorBar")])
    kids = getattr(m, "children", None)
    return (tn, _layout_tree(kids, figures) if kids is not None else [])
_CACHE = {}
_BS_ROW = '<div class="db-row db-section">'
_BS_CELL = re.compile(r'db-col-lg-(\d+)[^"]*"><div id="[^"]*" '
                      r'data-root-id="([^"]+)"')


def _bs_markup_tree(r, page, figures, embedded=None):
    """The saved ``layout(bs)`` page's grid, read from the page itself.

    Each ``db-row`` is a Bootstrap row and each ``db-col-lg-N`` cell embeds
    one component by ``data-root-id``: a figure, a KPI card, a column of
    per-facet cards, or a by() graph's sub-grid.  *embedded* is every
    component the page embeds, by id, as the renderer handed them to
    ``components()``; the figures and cards alone could not name a sub-grid,
    which is how a corpus without a by() graph under layout(bs) came about.
    A cell is placed where a browser at 992px or more puts it: a row starts
    a new line, and a cell that would carry its line past 12 columns starts
    the next (flex-wrap).  The result is spelled as ``_layout_tree`` spells
    a GridBox, so it compares directly with the served grid.
    """
    models = {m.id: m for m in list(r.figures.values())
              + list(r.kpi_divs.values())}
    models.update(embedded or {})
    body = page[page.index('<div class="db-container">'):]
    cells, line = [], 0
    for chunk in body.split(_BS_ROW)[1:]:
        found = _BS_CELL.findall(chunk)
        used = 0
        for span, root in found:
            span = int(span)
            if used + span > 12:
                line, used = line + 1, 0
            assert root in models, (
                f"a layout(bs) cell embeds {root}, which the page was not "
                f"handed; this reader cannot name it")
            cells.append(("at", line, used, 1, span,
                          _layout_tree(models[root], figures)))
            used += span
        if found:
            line += 1
    return ("GridBox", cells)
#: The saved bs page's title/subtitle, filter bar and tabs cell markers
#: (WP-28 E14): _dash_header_fragments' own tags, and the two literal
#: chunks _render_bootstrap_html writes around the filter bar and the tabs
#: widget (dash_render.py:22712-22736 area).
_BS_TITLE_RE = re.compile(r'<h2 class="db-title"[^>]*>.*?</h2>', re.S)
_BS_SUBTITLE_RE = re.compile(r'<p class="db-subtitle"[^>]*>.*?</p>', re.S)
_BS_FILTER_BAR_START = '<div class="db-row db-filter-bar">'
_BS_TABS_CELL_START = '<div class="db-row db-section"><div class="db-col-md-12">'
_BS_SECTION_ROW = '<div class="db-row db-section">'
_ROOT_ID_RE = re.compile(r'data-root-id="([^"]+)"')


def _bs_markup_page(r, page, figures, embedded):
    """The saved ``layout(bs)`` page's title, subtitle, filter bar, tabs
    and grid, read from the page itself, in PAGE ORDER (WP-28 E14).

    Before this only ``_bs_markup_tree`` (the grid) existed, so a bs entry
    that also set filter(), tabs(), title() or subtitle() had nothing to
    compare those against and ``ALLOWED`` exempted the whole page outside
    the grid -- which is how the filter bar sitting above the title
    instead of below it went unseen here.  Each part is spelled exactly as
    ``_layout_tree`` spells its served twin (a title/subtitle ``<h2>``/
    ``<p>`` as ``("Div", ("text", fragment))``, the filter bar as
    ``("Row", [("Widget", ...), ...])``, the tabs widget and the grid
    through the existing readers), so ``_unwrap_columns(srv_tree)``
    compares directly against the list this returns.
    """
    body = page[page.index('<div class="db-container">'):]
    parts = []

    m = _BS_TITLE_RE.search(body)
    if m:
        parts.append((m.start(), ("Div", ("text", m.group(0)))))
    m = _BS_SUBTITLE_RE.search(body)
    if m:
        parts.append((m.start(), ("Div", ("text", m.group(0)))))

    at = body.find(_BS_FILTER_BAR_START)
    if at >= 0:
        nxt = body.find(_BS_SECTION_ROW, at)
        chunk = body[at:nxt if nxt >= 0 else len(body)]
        # Through _layout_tree, so each widget's html_attributes are
        # compared as the served row's are (WP-31 K6).
        widgets = [_layout_tree(embedded[rid], figures)
                   for rid in _ROOT_ID_RE.findall(chunk) if rid in embedded
                   and not _is_saved_only(embedded[rid])]
        parts.append((at, ("Row", widgets)))

    at = body.find(_BS_TABS_CELL_START)
    if at >= 0:
        idm = _ROOT_ID_RE.search(body, at + len(_BS_TABS_CELL_START))
        if idm and idm.group(1) in embedded:
            parts.append((at, _layout_tree(embedded[idm.group(1)], figures)))

    grid_at = None
    for gm in re.finditer(re.escape(_BS_SECTION_ROW), body):
        nxt = body.find(_BS_SECTION_ROW, gm.end())
        chunk = body[gm.start():nxt if nxt >= 0 else len(body)]
        if "db-col-lg-" in chunk:
            grid_at = gm.start()
            break
    parts.append((grid_at if grid_at is not None else len(body),
                 _bs_markup_tree(r, page, figures, embedded)))

    parts.sort(key=lambda p: p[0])
    return [p[1] for p in parts]


def _unwrap_columns(tree):
    """A ``("Column", kids)`` is replaced by its unwrapped kids; a list of
    roots by their concatenation; anything else is kept (WP-28 E14).

    The served bs document nests its title, subtitle, filter bar and
    content in ``Column``s purely for CSS sizing (``sizing_mode``); the
    saved page's markup has no such nesting, so the two are compared as
    flat, page-ordered lists of parts.  A ``Row`` or a ``Tabs``/``GridBox``
    is kept whole -- only a ``Column`` wrapper is removed.
    """
    if isinstance(tree, list):
        out = []
        for t in tree:
            u = _unwrap_columns(t)
            if isinstance(u, list):
                out.extend(u)
            else:
                out.append(u)
        return out
    if (isinstance(tree, tuple) and len(tree) == 2 and tree[0] == "Column"):
        return _unwrap_columns(tree[1])
    return tree


def _render_pair(name, spec):
    """``{"std": ..., "srv": ...}`` -- each ``{"tree", "figures", "warnings",
    "widgets", "kpis"}``, and ``"bs"`` on the saved side when the page is
    ``layout(bs)`` markup -- rendered once per corpus entry."""
    if name in _CACHE:
        return _CACHE[name]
    # A layout(bs) page embeds its components one by one; they are read
    # where the renderer hands them over, so its markup reader can name
    # each cell's component.  Every other page embeds one root and never
    # calls components().
    # Only a layout(bs) page (no layout root) is read from its markup, so
    # only it is serialised: every other entry's models are built and
    # finished without the page, about two fifths of a render (02nov2026).
    with mock.patch.object(dr, "components", wraps=dr.components) as handed:
        r, std_w = _standalone(spec)
        page = None
        if getattr(r, "_last_layout_root", None) is None:
            handed.reset_mock()
            r, std_w, page = _standalone_page(spec)
    embedded = {m.id: m for call in handed.call_args_list
                for m in call.args[0]}
    doc, srv_w, trial_w = _served_build(spec, trial=name in _TRIAL_NAMES)
    std_figs, srv_figs = [], []
    root = getattr(r, "_last_layout_root", None)
    std_cells, srv_cells = [], []
    if root is None:
        # No root to walk: the whole page -- title, subtitle, filter bar,
        # tabs and grid, in page order -- is read from its markup
        # (_bs_markup_page, WP-28 E14); the served document's nested
        # Columns (built only for CSS sizing) are unwrapped to the same
        # flat shape before the two are compared.
        _allowed("layout(bs) is standalone markup")
        std_tree = _bs_markup_page(r, page, std_figs, embedded)
        if len(std_tree) == 1:
            # The same single-root collapse the served side gets from
            # `if len(srv_tree) == 1: srv_tree = srv_tree[0]`: a bs page
            # with nothing above the grid compares bare tuple to bare
            # tuple, not a one-element list to a bare tuple.
            std_tree = std_tree[0]
        std_cells = _bs_grid_cell_classes_from_markup(page)
    else:
        std_tree = _layout_tree(root, std_figs)
    srv_tree = [_layout_tree(x, srv_figs) for x in doc.roots]
    if len(srv_tree) == 1:
        srv_tree = srv_tree[0]
    if root is None:
        srv_tree = _unwrap_columns(srv_tree)
        srv_cells = _bs_grid_cell_classes_from_doc(doc)

    def leaves(tree, kind):
        out = []

        def visit(t):
            if isinstance(t, tuple) and t and t[0] == kind:
                out.append(t[1])
            if isinstance(t, (list, tuple)):
                for x in t:
                    visit(x)
        visit(tree)
        return out

    def kpis_of(tree):
        return [d[1:] for d in leaves(tree, "Div") if d[0] == "kpi"]

    if root is None:
        # The Row _bs_markup_page places is read from the same widgets;
        # kept as a direct read rather than leaves(std_tree, "Widget") so
        # a reader bug in the Row part cannot also hide from this check.
        std_widgets = [_widget_profile(w) for w in r.filter_widgets]
        # WP-31 H2f: the row's Reset filters button, read from the page's
        # own models, as it is no filter widget of the renderer's.
        std_widgets += [_widget_profile(m) for m in embedded.values()
                        if "dash_filter_reset" in (getattr(m, "tags", None)
                                                   or [])]
    else:
        std_widgets = leaves(std_tree, "Widget")
    std_kpis = kpis_of(std_tree)
    pair = {
        "std": {"tree": std_tree, "figures": std_figs, "warnings": std_w,
                "widgets": std_widgets, "kpis": std_kpis,
                "bs": root is None, "cells": std_cells},
        "srv": {"tree": srv_tree, "figures": srv_figs, "warnings": srv_w,
                "trial_warnings": trial_w,
                "widgets": leaves(srv_tree, "Widget"),
                "kpis": kpis_of(srv_tree), "cells": srv_cells},
    }
    _CACHE[name] = pair
    return pair
_BS_GRID_CELL_RE = re.compile(
    r'class="(db-col-12[^"]*)"><div id="[^"]*" data-root-id="([^"]+)"')


def _bs_grid_cell_classes_from_markup(page):
    """``[(lg_span, sorted(classes))]`` for a saved bs page's grid cells,
    in page order -- the class attribute alone, filtered to
    ``db-col-md-N``/``db-col-lg-N``/``db-cell-h-*`` (WP-28 E14)."""
    body = page[page.index('<div class="db-container">'):]
    out = []
    for cls, _root in _BS_GRID_CELL_RE.findall(body):
        lg = re.search(r"db-col-lg-(\d+)", cls)
        classes = sorted(c for c in cls.split()
                         if c.startswith(("db-col-md-", "db-col-lg-",
                                          "db-cell-h-")))
        out.append((int(lg.group(1)) if lg else None, classes))
    return out


def _bs_grid_cell_classes_from_doc(doc):
    """``[(col_span, sorted(css_classes))]`` for the served GridBox's
    children, in children order, filtered the same way (WP-28 E14)."""
    boxes = list(doc.select({"type": GridBox}))
    if not boxes:
        return []
    out = []
    for m, _r, _c, _rs, cs in boxes[0].children:
        classes = sorted(c for c in m.css_classes
                         if c.startswith(("db-col-md-", "db-col-lg-",
                                          "db-cell-h-")))
        out.append((cs, classes))
    return out


def _diff(a, b, path="", out=None):
    """``[(path, standalone, server), ...]`` where two profiles differ."""
    if out is None:
        out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append((f"{path}/{k}", a.get(k, "<absent>"),
                            b.get(k, "<absent>")))
            else:
                _diff(a[k], b[k], f"{path}/{k}", out)
    elif isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        if len(a) != len(b):
            out.append((f"{path}/len", len(a), len(b)))
        for i, (x, y) in enumerate(zip(a, b)):
            _diff(x, y, f"{path}[{i}]", out)
    elif a != b:
        out.append((path, a, b))
    return out


def _explain(name, what, diffs):
    lines = [f"{name}: {what} differ in {len(diffs)} place(s)"]
    for p, x, y in diffs[:15]:
        lines.append(f"  {p or '/'}\n    standalone {x!r}\n    server     {y!r}")
    if len(diffs) > 15:
        lines.append(f"  ... {len(diffs) - 15} more")
    return "\n".join(lines)


def _tr13_grid(n):
    """WP-37 TR-13: a contour_gen object of contour_gen_truth.json's
    40 x 40 rows, *n* the rows the layer has."""
    with open(os.path.join(_HERE, "fixtures", "contour_gen_truth.json"),
              encoding="utf-8") as fh:
        rows = json.load(fh)["grid40"]["rows"]
    return {"cuts": [-1.0, 0.0, 1.0], "line": 0, "n": n,
            "x": [r[0] for r in rows], "y": [r[1] for r in rows],
            "z": [r[2] for r in rows], "levels": [r[3] for r in rows]}


def _tr13_plot():
    return plot_for("contour", {"contour_gen": _tr13_grid(10)})


def _case(name, plots=None, bo=None, go=None, graphs=None, kpis=None,
          if_expr="", in_expr="", marks=(), images=None):
    spec = _spec(plots, bo, go, graphs, kpis, if_expr, in_expr, images)
    return pytest.param(name, spec, id=name, marks=list(marks))


def _sc(**o):
    return plot_for("scatter", o)
# WP-30 P1.23a (section 35): every name starts "P1.23a: ", so -k P1.23a
# selects them.  `when' is the %td date.
_P123A_W = {"formats": {"when": "%td"}}
#: WP-45 section 45-03: user style and scheme files on an ado-path of this
#: process's own (test/fixtures/style_leaf_truth.json's files).
_S03_DIR = os.path.join(_TMP, "ado45")
os.makedirs(_S03_DIR, exist_ok=True)
CORPUS = [
    # WP-45 ST-7: leaf style files on the ado-path, alike in both modes.
    _case("user lpattern file", [plot_for("line", {"lpattern": "zqpb",
                                                   "lwidth": "zqw"})],
          {"scheme": "s2color", "scheme_dirs": [_S03_DIR]},
          {"title": '"T", size(zqg)'}),
    # WP-45 ST-17: a user scheme's clockdir p, alike in both modes.
    _case("scheme clockdir p 9", [plot_for("scatter", {"mlabel": "mpg"})],
          {"scheme": "w45p", "scheme_dirs": [_S03_DIR]}),
    # WP-45 ST-17 follow-up: a scheme's note at 9 o'clock, beside the
    # plot, alike in both modes.
    _case("scheme note_position 9", [plot_for("scatter")],
          {"scheme": "w45n9", "scheme_dirs": [_S03_DIR]},
          {"note": '"N"'}),
    # WP-45 ST-17 follow-up: a 2 x 2 legend's column gap, alike in both
    # modes.
    _case("legend grid colgap(huge)",
          [plot_for("scatter", {}, yvar=v)
           for v in ("mpg", "price", "foreign", "rep")],
          go={"legend": "cols(2) colgap(huge)"}),
    # ---- every plot type, bare -------------------------------------------
    *[_case(t, [plot_for(t)]) for t in (
        "scatter", "line", "connected", "area", "bar", "spike", "lfit",
        "qfit", "lfitci", "qfitci", "lowess", "lpoly", "lpolyci", "fpfit",
        "fpfitci", "histogram", "kdensity", "rarea", "rbar", "rspike",
        "rcap", "rline", "rconnected", "dot", "dropline", "rcapsym",
        "scatteri", "pcspike", "pcarrow", "pcbarrow", "pci", "pcscatter",
        "tsline", "tsrline", "mspline", "mband", "rscatter", "function",
        "pccapsym", "pcarrowi", "rpcap", "rpspike", "contour",
        "contourline")],
    # WP-31 B4b: contour's cuts, rules and lines, turned.
    _case("contour ccuts", [plot_for("contour", {"ccuts": "4000 6000 8000"})]),
    _case("contour crule(linear)",
          [plot_for("contour", {"crule": "linear", "scolor": "navy",
                                "ecolor": "gold"})]),
    _case("contour horizontal",
          [plot_for("contour", {"horizontal": "horizontal"})]),
    _case("contourline colorlines",
          [plot_for("contourline", {"colorlines": "colorlines",
                                    "clwidths": "thin thick"})]),
    # WP-42 LT-22: contourline's level legend (colorvar_key_truth.json
    # CL_cl), one key a cut, highest first.
    _case("LT-22 CL_cl: contourline colorlines level legend",
          [plot_for("contourline", {"colorlines": "colorlines"})]),
    # WP-41 BY-28: every by() panel, Total too, cut at the first panel's
    # cuts (rep is _DF's repair record).
    _case("contour by() shared cuts", [plot_for("contour", {})],
          go={"by": "rep, total"}),
    # WP-31 B1: rpcap's caps and marker sized together, turned, weighted.
    _case("rpcap msize(large)", [plot_for("rpcap", {"msize": "large"})]),
    _case("rpcap horizontal",
          [plot_for("rpcap", {"horizontal": "horizontal"})]),
    _case("rpcap aweight",
          [plot_for("rpcap", {"weight": "aweight", "wexp": "price"})]),
    # WP-22: the two twoway types dash drew nowhere until then, with what
    # each honours beyond the bare glyphs -- pccapsym's marker labels (the
    # served pc source must carry the label column) and marker and line
    # options, pcarrowi's immediate labels and clock positions.
    # rep is none of plot_for's four coordinates, so the served source
    # carries the label column only through _dash_pc_source's label_var.
    _case("pccapsym with marker labels and styles",
          [plot_for("pccapsym", {"mlabel": "rep", "msymbol": "D",
                                 "mcolor": "red", "lcolor": "navy"})]),
    _case("pcarrowi with labels and clock positions",
          [plot_for("pcarrowi", {"lcolor": "maroon", "mlabcolor": "navy"},
                    values=[[20.0, 3000.0, 30.0, 4000.0, "A", 3],
                            [25.0, 2000.0, 22.0, 3500.0, "B", None],
                            [24.0, 2500.0, 26.0, 3200.0]])]),
    # scatteri and pci read their immediate values as twoway does
    # (test_immediate_values.py): a scatteri label at its own clock
    # position, at mlabposition()'s, at 12 o'clock for a clock position
    # that is not a whole number, and none for a point with a missing
    # coordinate, which is not drawn; pci draws no label at all.
    _case("scatteri with labels, clock positions and a missing point",
          [plot_for("scatteri", {"mlabcolor": "navy", "mlabposition": "6"},
                    values=[[20.0, 3000.0, "A", 9],
                            [30.0, 4000.0, "B", None],
                            [25.0, 3500.0, "C", 3.5],
                            [None, 2000.0, "D", 3],
                            [24.0, 2500.0]])]),
    _case("pci with labels, clock positions and a missing coordinate",
          [plot_for("pci", {"lcolor": "maroon"},
                    values=[[20.0, 3000.0, 30.0, 4000.0, "A", 3],
                            [25.0, 2000.0, 22.0, 3500.0],
                            [None, 2500.0, 26.0, 3200.0, "B", None]])]),
    # ---- schemes and style, the file's original beat ------------------------
    _case("scatter, s1mono", [_sc()], {"scheme": "s1mono"}),
    _case("scatter, economist", [_sc()], {"scheme": "economist"}),
    _case("scatter, session scheme only", [_sc()],
          {"session_scheme": "s1rcolor"}),
    _case("scatter, explicit msize(large)", [_sc(msize="large")]),
    _case("scatter, explicit mcolor", [_sc(mcolor="maroon")]),
    _case("scatter, explicit msymbol", [_sc(msymbol="triangle")]),
    _case("two scatters, scheme sequence",
          [_sc(), plot_for("scatter", yvar="weight", xvar="mpg")],
          {"scheme": "s2color"}),
    _case("line, economist", [plot_for("line")], {"scheme": "economist"}),
    _case("connected, s1mono", [plot_for("connected")], {"scheme": "s1mono"}),
    _case("scatter with a fit, economist", [_sc(), plot_for("lfit")],
          {"scheme": "economist"}),
    _case("mspline, economist", [plot_for("mspline")],
          {"scheme": "economist"}),
    _case("spike, economist", [plot_for("spike")], {"scheme": "economist"}),
    _case("dropline, economist", [plot_for("dropline")],
          {"scheme": "economist"}),
    # WP-16: what a scheme decides beyond the glyphs -- grids, text sizes
    # and colours, legend placement and columns, the KPI card's colours.
    _case("scheme s1color with a legend and a KPI",
          [_sc(), plot_for("lfit")], {"scheme": "s1color"}, kpis=[_kpi()]),
    _case("scheme economist with title, subtitle, note, caption and a legend",
          [_sc(), plot_for("line")], {"scheme": "economist"},
          {"title": "T", "subtitle": "S", "note": "N", "caption": "C"}),
    # WP-45 PIC-4: the in-band note, a Label row of the above panel.
    _case("economist note", [_sc()], {"scheme": "economist"},
          {"title": "T", "note": "N"}),
    # WP-45 PIC-7: rcap at pother, rarea's outline at parea.
    _case("economist rcap widths", [plot_for("rcap"), plot_for("rarea")],
          {"scheme": "economist"}),
    _case("scheme stcolor legend default placement",
          [_sc(), plot_for("lfit")], {"scheme": "stcolor"}),
    _case("kpi with explicit bgcolor under economist", [_sc()],
          {"scheme": "economist"}, kpis=[_kpi(bgcolor="#ecf0f1")]),
    # Review R4: a user rows() must not keep the scheme's ncols (s2color's
    # legend_cols is 2); one mode honouring rows(1) alone would show here.
    _case("legend(rows(1)) with three series under s2color",
          [_sc(), plot_for("line"), plot_for("lfit")], {"scheme": "s2color"},
          {"legend": "rows(1)"}),
    _case("line with an explicit line width", [plot_for("line",
                                                        {"lwidth": "thick"})]),
    _case("connected, marker and pattern options",
          [plot_for("connected", {"msymbol": "square", "msize": "large",
                                  "lpattern": "dash"})]),
    _case("bar, width and fill", [plot_for("bar", {"barwidth": "100",
                                                   "bfcolor": "red"})]),
    _case("rcap, line options", [plot_for("rcap", {"lwidth": "thick",
                                                   "lcolor": "navy"})]),
    # WP-22: twoway's connecting-line options.  They style the line in
    # place of lcolor()/lpattern()/lwidth() whatever the order, never the
    # markers, and on a CI type the fit line alone.
    _case("line, clcolor clpattern clwidth",
          [plot_for("line", {"clcolor": "maroon", "clpattern": "dash",
                             "clwidth": "thick"})]),
    _case("connected, lcolor beside clcolor",
          [plot_for("connected", {"lcolor": "navy", "clcolor": "maroon",
                                  "lwidth": "thin", "clwidth": "thick"})]),
    _case("lfitci, clcolor", [plot_for("lfitci", {"clcolor": "maroon"})]),
    _case("kdensity, clpattern", [plot_for("kdensity", {"clpattern": "dot"})]),
    _case("line, a colour clcolor() cannot name",
          [plot_for("line", {"clcolor": "notacolour", "lcolor": "navy"})]),
    _case("lpoly and lpolyci on the same data",
          [plot_for("lpoly"), plot_for("lpolyci")]),
    _case("lpoly, bwidth and degree",
          [plot_for("lpoly", {"bwidth": "400", "degree": "1"})]),
    _case("histogram, bin()", [plot_for("histogram", {"bin": "4"})]),
    _case("histogram, percent", [plot_for("histogram", {"percent": "percent"})]),
    _case("function, range and n",
          [plot_for("function", {"range": "0 5", "n": "7"})]),
    _case("lfitci at level(90)", [plot_for("lfitci")], {"level": "90"}),
    _case("qfitci at level(90)", [plot_for("qfitci")], {"level": "90"}),
    # WP-18: statistical sub-options and weights.  The served app copies
    # GlyphMapper, so a helper left out of _shared_stat_lines, or a weight
    # column the served layer source does not carry, shows up here first.
    _case("mspline, bands(5) n(4)",
          [plot_for("mspline", {"bands": "5", "n": "4"})]),
    _case("lowess, mean", [plot_for("lowess", {"mean": "mean"})]),
    _case("lowess, noweight logit adjust",
          [plot_for("lowess", {"noweight": "noweight", "logit": "logit",
                               "adjust": "adjust"},
                    yvar="foreign", xvar="weight")]),
    _case("lfitci, stdf", [plot_for("lfitci", {"stdf": "stdf"})]),
    _case("qfitci, stdr", [plot_for("qfitci", {"stdr": "stdr"})]),
    _case("histogram, discrete",
          [plot_for("histogram", {"discrete": "discrete"})]),
    _case("lfit [aw=price]",
          [plot_for("lfit", {"weight": "aweight", "wexp": "price"})]),
    _case("kdensity [fw=rep]",
          [plot_for("kdensity", {"weight": "fweight", "wexp": "rep"})]),
    _case("lpolyci at level(90)", [plot_for("lpolyci")], {"level": "90"}),
    _case("fpfitci at level(90)", [plot_for("fpfitci")], {"level": "90"}),
    _case("lfitci with a per-plot level",
          [plot_for("lfitci", {"level": "80"})]),
    _case("histogram, frequency",
          [plot_for("histogram", {"frequency": "frequency"})]),
    _case("histogram, fraction",
          [plot_for("histogram", {"fraction": "fraction"})]),
    _case("kdensity with an explicit ytitle", [plot_for("kdensity")], None,
          {"ytitle": "Density"}),
    # ---- marker labels and hover -------------------------------------------
    _case("scatter with marker labels", [_sc(mlabel="foreign")]),
    # WP-47 MS-15: labels at 9 o'clock that run past the plot region, by a
    # Text renderer and its in-frame filter, the same in both modes.
    _case("marker labels past the plot region (MS-15)",
          [_sc(mlabel="weight", mlabposition="9",
               mlabprefix="A long marker label ")]),
    _case("scatter with marker labels and a size",
          [_sc(mlabel="foreign", mlabsize="large")]),
    _case("line with marker labels", [plot_for("line", {"mlabel": "foreign"})]),
    _case("rarea with marker labels",
          [plot_for("rarea", {"mlabel": "foreign"})]),
    # WP-22: mlabangle() and mlabformat(), which landed in the note as
    # unknown options and were drawn as if never written.
    _case("scatter with marker labels at mlabangle(45)",
          [_sc(mlabel="foreign", mlabangle="45")]),
    _case("connected with marker labels at mlabangle(vertical)",
          [plot_for("connected", {"mlabel": "rep", "mlabangle": "vertical"})]),
    _case("scatter with numeric marker labels in mlabformat(%9.1fc)",
          [_sc(mlabel="price", mlabformat="%9.1fc")]),
    _case("two layers labelling one variable in two formats",
          [_sc(mlabel="mpg", mlabformat="%9.2f"),
           plot_for("connected", {"mlabel": "mpg", "mlabformat": "%9.0f"})]),
    _case("a format mlabformat() cannot reproduce",
          # %9.3g is honoured since WP-28 S12 (GAPS2 G6); %12s, a string
          # format, is still named.
          [_sc(mlabel="mpg", mlabformat="%12s")]),
    # Marker labels where twoway draws them (test_marker_label_parity.py):
    # both ends of rcapsym, rconnected and rscatter, the first point of the
    # paired-coordinate types, and the value labels of a labelled variable
    # (foreign carries `origin' here) -- each drawn one way in both modes.
    _case("rcapsym with marker labels at both ends",
          [plot_for("rcapsym", {"mlabel": "rep"})]),
    _case("rconnected with marker labels at both ends",
          [plot_for("rconnected", {"mlabel": "rep"})]),
    _case("rscatter with value-labelled marker labels at both ends",
          [plot_for("rscatter", {"mlabel": "foreign"})]),
    _case("pcscatter with marker labels at the first point",
          [plot_for("pcscatter", {"mlabel": "rep", "mlabangle": "45"})]),
    _case("pcarrow with value-labelled marker labels",
          [plot_for("pcarrow", {"mlabel": "foreign"})]),
    _case("pcbarrow with marker labels", [plot_for("pcbarrow",
                                                   {"mlabel": "rep"})]),
    _case("bar with value-labelled marker labels in mlabformat()",
          [plot_for("bar", {"mlabel": "foreign", "mlabformat": "%9.2f"})]),
    _case("spike, tsline and rcap with mlabel(), which draw no label",
          [plot_for("spike", {"mlabel": "rep"}),
           plot_for("tsline", {"mlabel": "rep"}),
           plot_for("rcap", {"mlabel": "rep"})]),
    # The line options style lines and never the markers.
    _case("scatter and dropline with lcolor() lwidth() lalpha()",
          [_sc(lcolor="red", lwidth="vthick", lalpha="30"),
           plot_for("dropline", {"lcolor": "red", "lwidth": "vthick"})]),
    _case("hover()", [_sc()], None, {"hover": "foreign price"}),
    _case("hover() on a bar", [plot_for("bar")], None, {"hover": "foreign"}),
    # G16 (WP-28 S14): valuelabel draws foreign's label set at the ticks.
    _case("xlabel(0/1, valuelabel)", [plot_for("scatter", xvar="foreign")],
          None, {"xlabel": "0/1, valuelabel"}),
    _case("hover() on a linked graph", bo={"link": "g1 g2"},
          graphs=[("g1", [_sc()], {"hover": "price"}),
                  ("g2", [plot_for("line")])]),
    _case("marker labels on a linked graph", bo={"link": "g1 g2"},
          graphs=[("g1", [_sc()]),
                  ("g2", [plot_for("line", {"mlabel": "rep"})])]),
    _case("colorvar()", [_sc(colorvar="foreign")]),
    _case("colorvar() colordiscrete",
          [_sc(colorvar="foreign", colordiscrete="colordiscrete")]),
    _case("colorvar() on a continuous variable", [_sc(colorvar="price")]),
    # WP-42 CV-8: every type binned at the key's ticks, not only a line.
    # WP-42 CV-3: twoway's axis-style colour key (colorvar_key_truth.json
    # K1, K3, K_cont), the same key cell in both modes.
    _case("CV-3 K1: colorvar(rep) colordiscrete key cell",
          [_sc(colorvar="rep", colordiscrete="colordiscrete")]),
    _case("CV-3 K3: colorvar(rep) colorlevels(3) key cell",
          [_sc(colorvar="rep", colorlevels="3")]),
    _case("CV-3 K_cont: colorvar(price) stepped key cell",
          [_sc(colorvar="price")]),
    # WP-42 CV-15: zlabel() and zscale() on the key cell (C24, C26).
    _case("CV-15 C24: colordiscrete zlabel(1 3 5)",
          [_sc(colorvar="rep", colordiscrete="colordiscrete")],
          go={"zlabel": "1 3 5"}),
    _case("CV-15 C26: colordiscrete zscale(reverse)",
          [_sc(colorvar="rep", colordiscrete="colordiscrete")],
          go={"zscale": "reverse"}),
    _case("CV-15 P_alt: colordiscrete clegend(altaxis)",
          [_sc(colorvar="rep", colordiscrete="colordiscrete")],
          go={"clegend": "altaxis"}),
    _case("colorvar() stepped on bar",
          [plot_for("bar", {"colorvar": "price"})]),
    _case("colorvar() with a palette",
          [_sc(colorvar="price", colpalette="magma", colornlevels="8")]),
    # WP-31 C8b: twoway's colorvar options and clegend()/pcycle().
    _case("colorvar colorrule(linear) colorstart(white) colorend(navy)",
          [_sc(colorvar="foreign", colordiscrete="colordiscrete",
               colorrule="linear", colorstart="white", colorend="navy")]),
    _case("colorvar colorlist",
          [_sc(colorvar="foreign", colordiscrete="colordiscrete",
               colorlist="red blue")]),
    _case("colorvar colorfillonly colorkeysrange",
          [_sc(colorvar="foreign", colordiscrete="colordiscrete",
               colorfillonly="colorfillonly",
               colorkeysrange="colorkeysrange")]),
    # WP-42 CV-1: colorfillonly keeps a spike's level colours.
    _case("colorvar colorfillonly on spike",
          [plot_for("spike", {"colorvar": "rep",
                              "colorfillonly": "colorfillonly"})]),
    # WP-42 CV-4: the coloruseplegend key, highest level first, untitled.
    _case("colorvar coloruseplegend",
          [_sc(colorvar="rep", colordiscrete="colordiscrete",
               coloruseplegend="coloruseplegend")]),
    # WP-42 CV-11: colorkeysreverse reverses the key's colours only.
    _case("colorvar colorkeysreverse",
          [_sc(colorvar="rep", colordiscrete="colordiscrete",
               colorkeysreverse="colorkeysreverse")]),
    # WP-42 CV-17: a colorlist() of quoted RGB colours, one colour each.
    _case("colorvar colorlist quoted rgb",
          [_sc(colorvar="price", colorlevels="3",
               colorlist='"68 1 84" "33 145 140" "253 231 37"')]),
    # WP-42 CV-6: two colorvar layers draw one key and a plot legend.
    _case("two colorvar layers",
          [_sc(colorvar="rep"),
           dict(_sc(colorvar="foreign",
                    colorallowmultiple="colorallowmultiple"),
                yvar="price")]),
    _case("colorvar clegend(position(6))", [_sc(colorvar="price")],
          go={"clegend": "position(6)"}),
    _case("pcycle(2) three series",
          [_sc(), dict(_sc(), yvar="price"), dict(_sc(), yvar="rep")],
          go={"pcycle": "2"}),
    _case("colorvar() on a linked graph", bo={"link": "g1 g2"},
          graphs=[("g1", [_sc(colorvar="foreign", colordiscrete="colordiscrete")]),
                  ("g2", [plot_for("line")])]),
    # WP-28 X2: colorvar()'s explicit forms and the colour key's own z
    # options -- the corpus proves the saved and served mapper draw the
    # same factors and the same key (BR-16.8).
    _case("colorvar() colordiscrete colorcuts(2 4)",
          [_sc(colorvar="rep", colordiscrete="colordiscrete",
               colorcuts="2 4")]),
    # WP-42 CV-2: colordiscrete colorlevels(k) cuts at range/(k+1).
    _case("colorvar() colordiscrete colorlevels(4)",
          [_sc(colorvar="price", colordiscrete="colordiscrete",
               colorlevels="4")]),
    _case("colorvar() colorcuts(0 2 4)",
          [_sc(colorvar="rep", colorcuts="0 2 4")]),
    _case("colorvar() colorlevels(4)", [_sc(colorvar="price",
                                            colorlevels="4")]),
    _case("colorvar() colorvarminmax",
          [_sc(colorvar="price", colorvarminmax="colorvarminmax")]),
    _case("colorvar() ztitle on the colour key", [_sc(colorvar="price")],
          None, {"ztitle": "Repair"}),
    _case("colorvar() zlabel, the a(b)c spelling", [_sc(colorvar="price")],
          None, {"zlabel": "1(1)5"}),
    _case("colorvar() zlabel, the normalised spelling",
          [_sc(colorvar="price")], None, {"zlabel": "1 2 3 4 5"}),
    _case("colorvar() zscale(log)", [_sc(colorvar="price")], None,
          {"zscale": "log"}),
    # WP-29 P0.16: the key is drawn from the layer's own rows -- its own
    # if, a linked graph's if and each linked by() panel -- in both modes.
    _case("colorvar() with a layer's own if",
          [plot_for("scatter", {"colorvar": "price"},
                    if_expr="foreign == 1"),
           plot_for("scatter", if_expr="foreign == 0")]),
    _case("colorvar() colordiscrete with a layer's own if",
          [plot_for("scatter", {"colorvar": "rep",
                                "colordiscrete": "colordiscrete"},
                    if_expr="foreign == 1"),
           plot_for("scatter", if_expr="foreign == 0")]),
    _case("colorvar() colorlevels(3) with a layer's own if",
          [plot_for("scatter", {"colorvar": "price", "colorlevels": "3"},
                    if_expr="foreign == 1"),
           plot_for("scatter", if_expr="foreign == 0")]),
    _case("colorvar() on a linked graph with its own if",
          bo={"link": "g1 g2"},
          graphs=[("g1", [_sc(colorvar="price")], None,
                   {"if_expr": "foreign == 1"}),
                  ("g2", [_sc()])]),
    _case("colorvar() under a linked by()", bo={"link": "g1 g2"},
          graphs=[("g1", [_sc(colorvar="price", colorlevels="3")],
                   {"by": "foreign"}),
                  ("g2", [_sc()])]),
    # WP-31 C8a: colorvar() on every type twoway colours, one key a layer;
    # jitter() on the range and pc marker types.
    _case("bar colorvar (WP-31 C8a)", [plot_for("bar", {"colorvar": "rep"})]),
    _case("rcap colorvar (WP-31 C8a)",
          [plot_for("rcap", {"colorvar": "rep"})]),
    _case("line colorvar (WP-31 C8a)",
          [plot_for("line", {"colorvar": "price"})]),
    _case("pcarrow colorvar colordiscrete (WP-31 C8a)",
          [plot_for("pcarrow", {"colorvar": "rep",
                                "colordiscrete": "colordiscrete"})]),
    _case("rscatter jitter (WP-31 C8a)",
          [plot_for("rscatter", {"jitter": "5", "jitterseed": "1"})]),
    _case("pccapsym jitter (WP-31 C8a)",
          [plot_for("pccapsym", {"jitter": "5", "jitterseed": "1"})]),
    # WP-28 E14: a served rspike or rconnected in a link group used to
    # draw a private source every time, so a selection on the group never
    # reached it; TestRangeLayersInALinkGroup reads on_link_source here.
    _case("rspike and rconnected in a link group", bo={"link": "g1 g2"},
          graphs=[("g1", [plot_for("rspike"), plot_for("rconnected")]),
                  ("g2", [_sc()])]),
    # ---- graph options -------------------------------------------------------
    _case("reference lines", [_sc()], None, {"xline": "3000", "yline": "20"}),
    _case("a styled reference line", [_sc()], None,
          {"xline": "3000, lcolor(red) lpattern(solid) lwidth(thick)"}),
    _case("note and caption", [_sc()], None, {"note": "N", "caption": "C"}),
    # Flipped (WP-31 D3): these two entries named span and box; that was
    # wrong because span and box are drawn now, so they carry the
    # sub-options a Title still cannot draw, orientation() and width().
    # Flipped (WP-43 LT-18): orientation() and width() are drawn on the
    # title-family boxes; astextbox is the word still named.
    _case("note, caption and subtitle with sub-options", [_sc()], None,
          {"note": "N, size(large)", "caption": "C, color(red)",
           "subtitle": "S, size(small) span astextbox"}),
    # Flipped (WP-49 basic:PT-12): astextbox is taken in silence on
    # title() (twoway draws the same picture with it and prints nothing (noted_option_truth.json sub_probes title("T", astextbox))); drawview is still named.
    _case("graph title with sub-options", [_sc()], None,
          {"title": "T, size(large) color(red) box drawview"}),
    _case("legend with an unimplemented sub-option",
          [_sc(), plot_for("lfit")], None,
          # Flipped (WP-31 D4): span and holes(1) are drawn (span taken
          # in silence); stacked and colgap() are the words still named.
          # Flipped: stacked is drawn (WP-43 LT-21); symplacement() is
          # the word still named.
          # Flipped (WP-43 LT-21): symplacement() is drawn
          # (test_legend_keys.py::TestSymplacement), so orientation() is
          # the word still named.
          # Flipped (WP-49 basic:PT-12): orientation(vertical) is taken in
          # silence (twoway draws the same picture with it and prints
          # nothing, noted_option_truth.json sub_probes
          # legend(orientation(vertical))); bexpand is the word still named.
          {"legend": "position(6) bexpand colgap(1)"}),
    _case("xscale(range()) and yscale with an unimplemented sub-option",
          [_sc()], None, {"xscale": "range(1500 4500)",
                          # Flipped (WP-31 D7): outergap() is drawn.
                          "yscale": "reverse logit"}),
    # Flipped (WP-30 P1.21a): lstyle(foreground) was the unimplemented
    # sub-option; that was wrong because twoway draws lstyle()
    # (refline_truth.json S probes).  Flipped (WP-30 P1.21b): noextend was
    # named; that was wrong because twoway draws it
    # (refline_extent_truth.json E02).
    _case("xline with lcolor and noextend", [_sc()], None,
          {"xline": "3000, lcolor(red) noextend"}),
    # Flipped (WP-31 D6): labgap() is drawn; a style name is named.
    _case("xlabel with an unimplemented sub-option", [_sc()], None,
          {"xlabel": "#5, labstyle(x)", "ytitle": "Miles, orientation(vertical)"}),
    _case("graph title", [_sc()], None, {"title": "G"}),
    _case("graph title and subtitle with an ampersand", [_sc()], None,
          {"title": "R&D", "subtitle": "a & b"}),
    _case("xtitle and ytitle", [_sc()], None,
          {"xtitle": "Weight", "ytitle": "Miles"}),
    _case("xtitle with an ampersand", [_sc()], None, {"xtitle": "R&D spend"}),
    _case("xlabel and ylabel numlists", [_sc()], None,
          {"xlabel": "2000(1000)4000", "ylabel": "10(10)30"}),
    _case("xlabel(#8, grid) and ylabel(none)", [_sc()], None,
          {"xlabel": "#8, grid", "ylabel": "none"}),
    _case("xlabel(minmax) and ylabel with a format", [_sc()], None,
          {"xlabel": "minmax", "ylabel": ", format(%9.0fc)"}),
    _case("xlabel with labelled ticks and an angle", [_sc()], None,
          {"xlabel": '2000 "two" 4000 "four", angle(45)'}),
    # No served test asserted a y-axis label angle (WP-24): the entry above
    # turns the x axis only, and test_help_claims_7.py compares the served
    # ylabel() axis with the served ylabel2() axis, so a served-only fault
    # common to both was invisible.  Measured 24sep2026 with every served
    # y axis reset to "horizontal" after it is labelled: the whole corpus,
    # test_help_claims_7.py and test_graph_options.py's TestAxisLabelAngle
    # stayed green, and this entry fails.  Parity alone passes when both
    # modes drop the angle, so TestTheYLabelAngleEntry pins the value.
    _case("ylabel(, angle(vertical))", [_sc()], None,
          {"ylabel": ", angle(vertical)"}),
    _case("xtick()", [_sc()], None, {"xtick": "2500 3500"}),
    _case("xscale(log)", [_sc()], None, {"xscale": "log"}),
    _case("legend(off)", [_sc(), plot_for("lfit")], None, {"legend": "off"}),
    _case("legend(position(6) rows(1))", [_sc(), plot_for("lfit")], None,
          {"legend": "position(6) rows(1)"}),
    _case("legend(position(3))", [_sc(), plot_for("lfit")], None,
          {"legend": "position(3)"}),
    _case("legend(position(6) ring(0))", [_sc(), plot_for("lfit")], None,
          {"legend": "position(6) ring(0)"}),
    _case("legend(order(2 1))", [_sc(), plot_for("lfit")], None,
          {"legend": "order(2 1)"}),
    # WP-28 B5: order() text, label() by number, a - row, lastlabel().
    _case('legend(order(1 "Group 2" 3 "Three"))',
          [_sc(), plot_for("lfit"), plot_for("qfit")], None,
          {"legend": 'order(1 "Group 2" 3 "Three")'}),
    _case('legend(order(2 1) label(1 "Data"))', [_sc(), plot_for("lfit")],
          None, {"legend": 'order(2 1) label(1 "Data")'}),
    _case('legend(order(1 - "Note" 2))', [_sc(), plot_for("lfit")], None,
          {"legend": 'order(1 - "Note" 2)'}),
    _case('legend(order(2 1) lastlabel(2 "L"))', [_sc(), plot_for("lfit")],
          None, {"legend": 'order(2 1) lastlabel(2 "L")'}),
    _case("legend(size(small))", [_sc(), plot_for("lfit")], None,
          {"legend": "size(small)"}),
    _case("legend(label(1 \"Cars\") cols(2))", [_sc(), plot_for("lfit")],
          None, {"legend": 'label(1 "Cars") cols(2)'}),
    _case("legend(on) for one series", [_sc()], None, {"legend": "on"}),
    _case("yaxis(2) on a second layer",
          [_sc(), plot_for("line", yvar="price", xvar="weight",
                           options={"yaxis": "2"})]),
    _case("yaxis(2) with ytitle2, ylabel2 and yscale2(log)",
          [_sc(), plot_for("line", yvar="price", xvar="weight",
                           options={"yaxis": "2"})], None,
          {"ytitle2": "Price", "ylabel2": "4000 8000", "yscale2": "log"}),
    # WP-28 B3: abbreviated sub-options and axis(2) routing, both modes.
    _case("title c() and xtitle si() abbreviations", [_sc()], None,
          {"title": '"T", c(red)', "xtitle": '"W", si(large)'}),
    _case("ytitle axis(2) routed to the second axis",
          [_sc(), plot_for("line", yvar="price", xvar="weight",
                           options={"yaxis": "2"})], None,
          {"ytitle": '"Volume", axis(2)'}),
    # WP-28 B6: empty text removes both axis titles, both modes.
    _case("xtitle and ytitle given empty", [_sc()], None,
          {"xtitle": '""', "ytitle": '""'}),
    _case("xaxis(2) on a second layer",
          [_sc(), plot_for("line", yvar="mpg", xvar="price",
                           options={"xaxis": "2"})]),
    _case("yaxis(2) under by()",
          [_sc(), plot_for("line", yvar="price", xvar="weight",
                           options={"yaxis": "2"})], None, {"by": "foreign"}),
    _case("xsize and ysize", [_sc()], None, {"xsize": "6", "ysize": "4"}),
    _case("aspectratio", [_sc()], None, {"aspectratio": "1"}),
    # ---- qualifiers (GAPS.md D3) ------------------------------------------
    _case("graph-level if", [_sc()], if_expr="price > 4500"),
    _case("graph-level in", [_sc()], in_expr="2/6"),
    # WP-40 plat:PT-7: the qualified shapes test_selected_rows.py renders
    # from the selected rows (a by() graph, a colour variable, a literal
    # by() graph beside a qualified one, lpoly's grid, lowess's adjust).
    _case("selected rows: if under by()", [_sc()], None, {"by": "rep"},
          if_expr="rep > 3"),
    _case("selected rows: colorvar() under an if",
          [_sc(colorvar="price")], if_expr="foreign == 1"),
    _case("selected rows: in 1/1 beside function under by()",
          graphs=[("g1", [_sc()], None, {"if_expr": "", "in_expr": "1/1"}),
                  ("g2", [plot_for("function")], {"by": "foreign"})]),
    _case("selected rows: lpoly under an if",
          [plot_for("lpoly", {"bwidth": "5000"})],
          if_expr="foreign == 1"),
    _case("selected rows: lowess adjust under an if",
          [plot_for("lowess", {"adjust": "adjust"})], if_expr="foreign == 1"),
    _case("per-plot if", [_sc(), plot_for("scatter", if_expr="foreign==1")]),
    _case("per-plot if on a histogram",
          [plot_for("histogram", if_expr="foreign==1")]),
    _case("graph-level if under a fit", [_sc(), plot_for("lfit")],
          if_expr="price > 4500"),
    _case("a layer that draws nothing",
          [_sc(), plot_for("scatter", if_expr="foreign==7")]),
    # ---- by() (GAPS.md D4) -------------------------------------------------
    _case("scatter under by()", [_sc()], None, {"by": "foreign"}),
    _case("lfitci under by()", [plot_for("lfitci")], None, {"by": "foreign"}),
    _case("rarea under by()", [plot_for("rarea")], None, {"by": "foreign"}),
    _case("histogram under by(, total)", [plot_for("histogram")], None,
          {"by": "foreign, total"}),
    _case("function under by()", [plot_for("function")], None,
          {"by": "foreign"}),
    _case("pcspike under by()", [plot_for("pcspike")], None,
          {"by": "foreign"}),
    _case("by(, total cols(1))", [_sc()], None, {"by": "foreign, total cols(1)"}),
    # WP-30 P1.15c: by()'s shared axes, one legend and one colour key.
    _case("WP-30 P1.15c: two layers under by()", [_sc(), plot_for("lfit")],
          None, {"by": "foreign"}),
    _case("WP-30 P1.15c: colorvar() under by(, clegend(on))",
          [_sc(colorvar="price")], None, {"by": "foreign, clegend(on)"}),
    _case("WP-30 P1.15c: a second axis under by()",
          [_sc(), plot_for("scatter", yvar="price", xvar="weight",
                           options={"yaxis": "2"})], None,
          {"by": "foreign", "ytitle2": '"Price"'}),
    _case("by() on two variables", [_sc()], None, {"by": "foreign rep"}),
    # Flipped (WP-30 P1.15b): rows(2) compact are drawn now.  Flipped
    # (WP-31 D10): subtitleformat() is drawn (an invalid format is ignored
    # in silence, as twoway ignores it), so overallshrink is the example.
    _case("by() with an unimplemented sub-option", [_sc()], None,
          # Flipped (WP-31 D10b): shrink is drawn; style(econ) and
          # bgcolor(red) are not.
          # Flipped (WP-41 BY-7): bgcolor() is taken in silence;
          # spacers(ring(2)) is not.
          # Flipped (WP-49 basic:PT-12): spacers(ring(2)) is taken in
          # silence (twoway draws the same picture with it and prints nothing (noted_option_truth.json sub_probes by(foreign, spacers(ring(2))))); style(econ) is
          # still named -- it is not: style(econ) is drawn, so the entry
          # gives style(foo), a bystyle twoway does not know, which dash
          # names.
          {"by": "foreign, style(foo) spacers(ring(2))"}),
    _case("by() with a graph-level if", [_sc()], None, {"by": "foreign"},
          if_expr="price > 4500"),
    _case("by() with marker labels and hover",
          [_sc(mlabel="rep")], None, {"by": "foreign", "hover": "price"}),
    # Review R10: the served panel title was html.escape(go["title"]) and
    # the saved one the PARSED text, so title("By") -- stored with its
    # quotes, as Stata's asis declaration keeps them -- served as
    # `&quot;By&quot; -- Domestic'.
    _case("by() with a graph title", [_sc()], None,
          {"by": "foreign", "title": '"By"'}),
    # ---- several graphs, link(), layout() -----------------------------------
    _case("two graphs", graphs=[("g1", [_sc()]), ("g2", [plot_for("line")])]),
    _case("two graphs, link()", bo={"link": "g1 g2"},
          graphs=[("g1", [_sc()]), ("g2", [plot_for("line")])]),
    _case("link(_all)", bo={"link": "_all"},
          graphs=[("g1", [_sc()]), ("g2", [plot_for("line")])]),
    _case("a linked faceted graph", bo={"link": "g1 g2"},
          graphs=[("g1", [_sc()], {"by": "foreign"}),
                  ("g2", [plot_for("line")])]),
    _case("layout(2 1)", bo={"layout": "2 1"},
          graphs=[("g1", [_sc()]), ("g2", [plot_for("line")])]),
    _case("layout() placement, 1-based", bo={"layout": "g2:1,1 g1:1,2"},
          graphs=[("g1", [_sc()]), ("g2", [plot_for("line")])]),
    _case("layout() placement, 0-based", bo={"layout": "g2:0,0 g1:0,1"},
          graphs=[("g1", [_sc()]), ("g2", [plot_for("line")])]),
    _case("layout(bs)", bo={"layout": "bs"},
          graphs=[("g1", [_sc()]), ("g2", [plot_for("line")])]),
    # Spans, KPI cards, an order that is not the registry's and a row that
    # wraps: the saved markup puts g1 on a line of its own under g2, and the
    # served GridBox must as well (WP-21).
    _case("layout(bs: ...) with KPI cards and a wrapped row",
          bo={"layout": "bs: k2=3 k1=3 / g2=8 g1=6"},
          graphs=[("g1", [_sc()]), ("g2", [plot_for("line")])],
          kpis=[_kpi(), _kpi(name="k2", stat="count")]),
    # A by() graph's cell: rep's three panels in the two columns cols(2)
    # asks for, with the cell's toolbar above them, in both modes.  The
    # saved page drew one row of three, its toolbar on the right.
    _case("layout(bs: ...) with a by(, cols(2)) graph",
          bo={"layout": "bs: g1=12 / g2=6"},
          graphs=[("g1", [_sc()], {"by": "rep, cols(2)"}),
                  ("g2", [plot_for("line")])]),
    # WP-28 E14: the whole page, not the grid alone -- title, subtitle,
    # filter bar and tabs -- read in page order (_bs_markup_page) and
    # compared with the served document flattened the same way
    # (_unwrap_columns); the saved bar now sits below the header.
    _case("layout(bs) with a title, filters and tabs",
          bo={"layout": "bs", "title": "Title", "subtitle": "Sub",
              "filter": "foreign, type(dropdown); price, type(range)",
              "tabs": "A: g2"},
          graphs=[("g1", [_sc()]), ("g2", [plot_for("line")])],
          kpis=[_kpi("k1")]),
    # ---- filter() -----------------------------------------------------------
    _case("filter(, type(dropdown))", [_sc()],
          {"filter": "foreign, type(dropdown)"}),
    _case("filter(, type(range))", [_sc()], {"filter": "price, type(range)"}),
    _case("filter(, type(slider))", [_sc()], {"filter": "price, type(slider)"}),
    # WP-31 H2f: a multi-select, and a right-to-left slider.
    _case("multi filter", [plot_for("scatter")],
          {"filter": "rep, type(multi)"}),
    _case("filter(, type(slider) direction(rtl))", [_sc()],
          {"filter": "price, type(slider) direction(rtl)"}),
    _case("filter(, label())", [_sc()],
          {"filter": 'rep, type(range) label("Repair record")'}),
    _case("filter() with a label the old gate refused", [_sc()],
          {"filter": 'price, type(range) label("R&D __ spend")'}),
    _case("filter() with an unknown type", [_sc()],
          {"filter": "price, type(bogus); foreign, type(dropdown)"}),
    _case("two filters, filterposition(left)", [_sc()],
          {"filter": "foreign, type(dropdown); price, type(range)",
           "filter_position": "left"}),
    _case("a filter on a linked pair",
          bo={"link": "g1 g2", "filter": "foreign, type(dropdown)"},
          graphs=[("g1", [_sc()]), ("g2", [plot_for("line")])]),
    _case("a filter on a faceted graph", [_sc()],
          {"filter": "price, type(range)"}, {"by": "foreign"}),
    # ---- tabs() --------------------------------------------------------------
    # Groups are separated by "/"; "A: g1; B: g2" was one tab holding g2.
    _case("tabs()", bo={"tabs": "A: g1 / B: g2"},
          graphs=[("g1", [_sc()]), ("g2", [plot_for("line")])]),
    _case("tabs() with an unassigned item", bo={"tabs": "A: g1"},
          graphs=[("g1", [_sc()]), ("g2", [plot_for("line")])]),
    # WP-31 H2x: each tab's grid carries the three export controls, the
    # composite's arg names read by _svg_action in both modes.
    _case("tabs with kpis composite",
          bo={"tabs": "A: g1 k1 / B: g2", "title": "T"},
          graphs=[("g1", [_sc()]), ("g2", [plot_for("line")])],
          kpis=[_kpi()]),
    _case("a faceted graph in a tab", bo={"tabs": "A: g1"},
          graphs=[("g1", [_sc()], {"by": "foreign"}),
                  ("g2", [plot_for("line")])]),
    # ---- KPI cards ------------------------------------------------------------
    _case("a KPI card", [_sc()], kpis=[_kpi()]),
    _case("a KPI with fmt(%12.0fc)", [_sc()],
          kpis=[_kpi(var="price", stat="sum", fmt="%12.0fc")]),
    _case("a KPI with no fmt()", [_sc()], kpis=[_kpi(var="price")]),
    _case("a KPI with its own if", [_sc()], kpis=[_kpi(if_expr="foreign==1")]),
    _case("a KPI with its own in", [_sc()], kpis=[_kpi(in_expr="1/3")]),
    _case("a KPI updated by brush", [_sc()],
          kpis=[_kpi(update="brush", update_graph="g1")]),
    _case("a percentile KPI", [_sc()], kpis=[_kpi(stat="p50")]),
    # WP-31 H2k: a weighted card, by a weight no graph plots.
    _case("weighted kpi", [plot_for("scatter")],
          kpis=[_kpi(stat="mean", var="mpg", weight="aweight",
                     wexp="weight")]),
    _case("a styled count KPI", [_sc()],
          kpis=[_kpi(stat="count", title="N", subtitle="obs", color="white",
                     bgcolor="#2c3e50")]),
    _case("a KPI on a faceted graph", [_sc()], None, {"by": "foreign"},
          kpis=[_kpi()]),
    # A by() graph named after the KPI's update() mode: the saved page read
    # the mode as the graph's name and drew a card per panel; the served
    # app drew one card.  One card in both modes (test_keyword_names.py).
    _case("a KPI beside a by() graph named filter",
          graphs=[("filter", [_sc()], {"by": "foreign"})], kpis=[_kpi()]),
    _case("a KPI in a tab", bo={"tabs": "A: g1 k1"},
          graphs=[("g1", [_sc()]), ("g2", [plot_for("line")])],
          kpis=[_kpi()]),
    _case("a KPI registered before its graph", bo={"registry": "k1 g1"},
          graphs=[("g1", [_sc()])], kpis=[_kpi()]),
    _case("a KPI registered between two graphs", bo={"registry": "g1 k1 g2"},
          graphs=[("g1", [_sc()]), ("g2", [plot_for("line")])],
          kpis=[_kpi()]),
    # ---- title, subtitle, header -----------------------------------------------
    _case("title and subtitle", [_sc()], {"title": "T", "subtitle": "S"}),
    _case("a title that needs escaping", [_sc()],
          {"title": "R&D <b>spend</b>", "subtitle": "a < b"}),
    # ---- the immediate path's own spec shape ------------------------------------
    # `dash scatter mpg weight, saving()' writes exactly this (dash.ado, the
    # immediate master_json): one graph with NO name key, graph_options
    # holding only saving(), no kpis, no registry, layout "1 1".  Every other
    # entry here is named, which is how an ordering helper that dropped the
    # empty name shipped a saved dashboard with no figure and rc 0 -- the
    # certification suite caught it, this file did not.
    pytest.param(
        "an unnamed immediate graph",
        {"graphs": [{"plots": [{"type": "scatter", "yvar": "mpg",
                                "xvar": "weight", "options": {},
                                "if_expr": "", "in_expr": ""}],
                     "graph_options": {"saving": "/tmp/x.html"},
                     "if_expr": "", "in_expr": ""}],
         "build_options": {"layout": "1 1", "theme": "",
                           "session_scheme": "stcolor", "level": "95",
                           "formats": {"mpg": "%8.0g", "weight": "%8.0gc"}}},
        id="an unnamed immediate graph"),
    # ---- everything at once ---------------------------------------------------
    _case("everything at once",
          bo={"link": "g1 g2",
              "filter": "foreign, type(dropdown); price, type(range)",
              "tabs": "A: g2", "title": "T", "subtitle": "S",
              "scheme": "economist"},
          graphs=[("g1", [_sc(), plot_for("lfit")],
                   {"by": "foreign", "hover": "price"}),
                  ("g2", [plot_for("line", {"mlabel": "rep"})],
                   {"title": "Two"})],
          kpis=[_kpi(fmt="%9.1f"),
                _kpi(name="k2", stat="count", update="brush",
                     update_graph="g2")]),
    # ---- WP-29 P0.4: title options that give only sub-options -------------
    _case("ytitle(, size(large)) keeps the default", [_sc()],
          go={"ytitle": ", size(large)"}),
    _case("xtitle(, color(red)) and ytitle(A,,)", [_sc()],
          go={"xtitle": ", color(red)", "ytitle": "A,,"}),
    _case("a second axis titled by default and by ytitle2(, size(large))",
          [_sc(), plot_for("line", {"yaxis": "2"}, yvar="price")],
          go={"ytitle2": ", size(large)"}),
    # WP-29 P0.1: the joining types under sort, both modes joining in x
    # order (bare, each joins in the data's order: the cases above).
    *[_case(f"{t}, sort", [plot_for(t, {"sort": "sort"})])
      for t in ("line", "connected", "area", "rline", "rarea", "rconnected")],
    # ---- function points Stata computed (WP-29 P0.6) -------------------------
    # The expression is twoway's 2^3^x, which a renderer evaluating it
    # would draw as 2 8 512; the stored points, 1 8 64, are drawn instead.
    _case("function with stored points",
          [plot_for("function", {"range": "0 2", "n": "3"},
                    expr="2^3^x",
                    points={"x0": 0, "dx": 1, "y": [1, 8, 64]})]),
    _case("function points under by()",
          [plot_for("function", {"range": "0 2", "n": "3"},
                    expr="2^3^x",
                    points={"x0": 0, "dx": 1, "y": [1, 8, 64]})],
          None, {"by": "foreign"}),
    # ---- axis(#) routed to the axis it names (WP-29 P0.5) ----------------
    _case("ylabel/yscale/yline/ytick axis(2) routed",
          [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price")],
          go={"ylabel": "5000 10000, axis(2)", "yscale": "log axis(2)",
              "yline": "6000, axis(2)", "ytick": "7500, axis(2)"}),
    _case("xlabel/xscale/xline/xtick axis(2) routed",
          [_sc(), plot_for("scatter", {"xaxis": "2"}, xvar="price")],
          go={"xlabel": "5000 10000, axis(2)", "xscale": "log axis(2)",
              "xline": "6000, axis(2)", "xtick": "7500, axis(2)"}),
    _case("axis(2) under by()",
          [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price")],
          go={"by": "foreign", "ylabel": "5000 10000, axis(2)",
              "yline": "6000, axis(2)", "ytick": "7500, axis(2)"}),
    _case("ylabel2 with no second-axis layer", [_sc()],
          go={"ylabel2": "5"}),
    # ---- by() shared scales and rescale (WP-29 P0.2) -----------------------
    _case("by(foreign, yrescale)", [_sc()], go={"by": "foreign, yrescale"}),
    _case("by(foreign) with yaxis(2)",
          [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price")],
          go={"by": "foreign"}),
    _case("by(foreign, rescale) ylabel(#5)", [_sc()],
          go={"by": "foreign, rescale", "ylabel": "#5"}),
    _case("by(foreign, yrescale) yscale(range(0))", [_sc()],
          go={"by": "foreign, yrescale", "yscale": "range(0)"}),
    _case("by(foreign, yrescale) yscale(range(0)) with every foreign missing",
          [_sc()], go={"by": "foreign, yrescale", "yscale": "range(0)"},
          if_expr="foreign > 5"),
    # WP-29 P0.7: the default bandwidth by Stata's rule (kernel, degree,
    # weights reach it) is the same in both modes.
    _case("lpoly, kernel(biweight) degree(2)",
          [plot_for("lpoly", {"kernel": "biweight", "degree": "2"})]),
    _case("lpolyci, kernel(gaussian) degree(3) aweight",
          [plot_for("lpolyci", {"kernel": "gaussian", "degree": "3",
                                "weight": "aweight", "wexp": "price"})]),
    # WP-29 P0.18: a layer whose own if keeps no row keeps its style in
    # both modes (twoway keys it in its p# style).  Under M6 (WP-30
    # P1.26b) both modes draw it in silence, so the entries the saved
    # page's "drew nothing" note kept out are restored: one per layer
    # family (bar, xy line, range, pc), and scatter, which draws through
    # its view.
    _case("rspike with its own if that keeps no row",
          [_sc(), plot_for("rspike", if_expr="price > 20000")]),
    *[_case(f"{t} with its own if that keeps no row",
            [_sc(), plot_for(t, if_expr="price > 20000")])
      for t in ("bar", "line", "rarea", "pcspike", "scatter")],
    # WP-29 P0.11: the page holds only the rows a consumer reads.
    _case("two layers with their own qualifiers, range filter (embed rows)",
          [plot_for("scatter", if_expr="price > 4500"),
           plot_for("scatter", in_expr="1/3")],
          bo={"filter": "price, type(range)"}),
    _case("a linked pair with graph qualifiers (embed rows)",
          bo={"link": "g1 g2", "filter": "price, type(range)"},
          graphs=[("g1", [_sc()], None, {"if_expr": "foreign == 1",
                                         "in_expr": ""}),
                  ("g2", [_sc()], None, {"if_expr": "price > 10000",
                                         "in_expr": ""})]),
    _case("a dropdown under a graph if (embed rows)", [_sc()],
          bo={"filter": "rep, type(dropdown)"}, if_expr="foreign == 1"),
    # WP-30 P1.25a: StataCorp's six internal schemes.  Every shipped scheme
    # reaches both modes through one lookup, so two stand for the six:
    # meta (s2color's chain, legend at 4 o'clock, a minor grid) and
    # stgcolor_mv (the deepest chain).
    *[_case(f"scatter with yline, {s}", [_sc()], {"scheme": s},
            {"yline": "20"})
      for s in ("meta", "stgcolor_mv")],
    _case("scatter, session scheme stcolor_meta", [_sc()],
          {"session_scheme": "stcolor_meta"}),
    # WP-30 S08 (P1.12a): sizes in Stata's units draw alike in both modes.
    _case("S08 msize(*2) mlabgap(1) mlabsize(*2)",
          [_sc(msize="*2", mlabel="foreign", mlabgap="1", mlabsize="*2")]),
    _case("S08 msize(4pt) under stcolor", [_sc(msize="4pt")],
          bo={"scheme": "stcolor"}),
    _case("S08 title size(*1.5) and labsize(10pt)", [_sc()],
          go={"title": "T, size(*1.5)", "ylabel": ", labsize(10pt)"}),
    _case("S08 legend size(5)", [_sc(), plot_for("lfit")],
          go={"legend": "size(5)"}),
    _case("S08 mlabposition(2) and bar labels",
          [_sc(mlabel="foreign", mlabposition="2"),
           plot_for("bar", {"mlabel": "foreign"})]),
    _case("S08 msize(HUGE) noted", [_sc(msize="HUGE")]),
    _case("TeX pairs in every canvas text (WP-30 P1.11a)",
          [_sc(), plot_for("lfit")],
          go={"title": '"\\(y\\)"', "subtitle": '"\\[z\\]"',
              "xtitle": '"$$x$$"', "xlabel": '3000 "\\(t\\)" 4000',
              "legend": 'label(2 "\\(f\\)")'}),
    # WP-30 P1.19: twoway's sub-option spellings, read alike in both modes.
    _case("legend abbreviations", [_sc(), plot_for("lfit")],
          go={"legend": 'c(1) lab(1 "XX") posi(9) s(large) lastlab(2 "ZZ")'}),
    _case("legend rows beat cols", [_sc(), plot_for("lfit")],
          go={"legend": "cols(3) rows(1)"}),
    _case("legend on beats off", [_sc()], go={"legend": "on off"}),
    _case("axis label abbreviations", [_sc()],
          go={"ylabel": ", labs(large) ang(45) for(%9.1f) nog"}),
    _case("quoted axis label text", [_sc()],
          go={"ylabel": '10 "labsize(large)" 20'}),
    _case("xline abbreviations", [_sc()],
          go={"xline": "3000, lc(red) lp(dash) lw(thick)"}),
    _case("title s() is size", [_sc()], go={"title": '"T", s(small)'}),
    # WP-30 P1.1a: one options object per expanded series
    _case("stylelist series, markers",
          [plot_for("scatter", {"mcolor": "red", "msymbol": "O"}, yvar="mpg"),
           plot_for("scatter", {"mcolor": "blue", "msymbol": "T"},
                    yvar="price")]),
    _case("stylelist series, lines",
          [plot_for("line", {"lcolor": "red", "lpattern": "solid"}, yvar="mpg"),
           plot_for("line", {"lcolor": "blue", "lpattern": "dash"},
                    yvar="price")]),
    # WP-30 P1.12b: Stata line widths
    _case("line widths in Stata units",
          [plot_for("line", {"lwidth": "*2"}),
           plot_for("scatter", {"mlwidth": "thick"})],
          go={"xline": "20, lwidth(1pt)", "plotregion": "lwidth(thick)"}),
    _case("vvvthin and none",
          [plot_for("line", {"lwidth": "vvvthin"}),
           plot_for("lfitci", {"alwidth": "none"})]),
    # WP-30 P1.17a: bar widths and range caps
    _case("rbar barwidth(.3)", [plot_for("rbar", {"barwidth": ".3"})]),
    _case("rcap msize(large)", [plot_for("rcap", {"msize": "large"})]),
    # (bare rcapsym is the plot-type entry at the top of the corpus)
    _case("bar on a %tm x", [plot_for("bar", xvar="when")],
          {"formats": {"when": "%tm"}}),
    # WP-30 P1.2a: scheme chrome -- economist's in-band note (placed at
    # fig.center[0], before the yline's Span in both modes), its right-hand
    # y axis and left-hand axis 2; stcolor's dashed grid; s1rcolor's ticks.
    _case("scheme chrome: economist titles, note and axis 2",
          [_sc(), plot_for("line", yvar="price", xvar="weight",
                           options={"yaxis": "2"})], {"scheme": "economist"},
          {"title": "T", "subtitle": "S", "note": "N", "caption": "C",
           "yline": "20", "ylabel2": "5000 10000"}),
    _case("scheme chrome: stcolor grid and xlabel grid", [_sc()],
          {"scheme": "stcolor"}, {"xlabel": ", grid"}),
    _case("scheme chrome: s1rcolor ticks", [_sc()], {"scheme": "s1rcolor"},
          {"title": "T", "note": "N"}),
    # WP-30 P1.2b: intensity drawn as an opaque blend, markers opaque.
    _case("bar, fintensity(150)", [plot_for("bar", {"fintensity": "150"})]),
    _case("area, s1rcolor, fintensity(50)",
          [plot_for("area", {"fcolor": "navy", "fintensity": "50"})],
          {"scheme": "s1rcolor"}),
    _case("rconnected, sttrans", [plot_for("rconnected")],
          {"scheme": "sttrans"}),
    _case("rbar and rarea, color(red)",
          [plot_for("rbar", {"color": "red"}),
           plot_for("rarea", {"color": "red"})]),
    _case("histogram, fcolor(navy) fintensity(50)",
          [plot_for("histogram", {"fcolor": "navy", "fintensity": "50"})]),
    _case("lfitci, fintensity(150)",
          [plot_for("lfitci", {"fintensity": "150"})]),
    # WP-30 P1.23b: colour-key text and computed tooltips
    _case("colorvar() colorcuts() keyed %8.0gc",
          [_sc(colorvar="price", colorcuts="5000 9000")]),
    _case("colorvar() zlabel(, format(%9.2f))", [_sc(colorvar="price")],
          go={"zlabel": ", format(%9.2f)"}),
    _case("histogram, frequency tooltip",
          [plot_for("histogram", {"frequency": "frequency"})]),
    # WP-30 P1.5: axis ticks in twoway's display formats
    # The primary axes' formats are drawn by the second-axis entry, and a
    # bare histogram's height axis by the plot-type entry.
    _case("S18 second axis fallback", [_sc(), _sc(yaxis="2")],
          {"formats": {"weight": "%8.0gc", "mpg": "%9.2f"}}),
    _case("S18 xvarformat and labels", [_sc(xvarformat="%9.2f")], None,
          {"xlabel": '2000 "two" 3000'}),
    _case("S18 date format() picture",
          [plot_for("line", yvar="mpg", xvar="when")], {"formats": {"when": "%td"}},
          {"xlabel": ", format(%tdDD/NN/CCYY)"}),
    _case("S18 unwritable format noted", [_sc()], None,
          {"ylabel": ", format(%12s)"}),
    _case("Fit, range, pc and scatteri keys (WP-30 P1.16)",
          [_sc(), plot_for("lowess"), plot_for("lpolyci"), plot_for("rcap"),
           plot_for("pcspike"), plot_for("scatteri")]),
    _case("First-equals-last titles and axis 2 (WP-30 P1.16)",
          [_sc(), plot_for("scatter", yvar="price"),
           plot_for("rcap", {"yaxis": "2"})]),
    # WP-30 P1.1b: per-series value lists
    _case("value lists, labels",
          [plot_for("scatter", {"mlabel": "rep"}, yvar="mpg"),
           plot_for("scatter", {"mlabel": "foreign"}, yvar="price")]),
    _case("value lists, bars",
          [plot_for("bar", {"base": "10", "barwidth": "0.4"}, yvar="mpg",
                    xvar="rep"),
           plot_for("bar", {"base": "20", "barwidth": "0.8"}, yvar="price",
                    xvar="rep")]),
    # WP-30 P1.3a: natscale ticks and twoway's margin
    _case("default axes take natscale and the margin",
          [plot_for("scatter"), plot_for("lfit")]),
    _case("second axis default ticks",
          [plot_for("scatter"), plot_for("scatter", {"yaxis": "2"},
                                         yvar="price")]),
    _case("bar default base stays out", [plot_for("bar")]),
    _case("by() fits in the shared scale",
          [plot_for("scatter", yvar="price"), plot_for("lfit", yvar="price")],
          None, {"by": "foreign"}),
    # WP-30 P1.4a: the scheme's opacity, histogram style and symbols reach
    # every layer, alike in both modes.
    _case("sttrans fits and ranges", [plot_for("lfit"), plot_for("rspike"),
                                      plot_for("pcarrow"),
                                      plot_for("scatteri")],
          {"scheme": "sttrans"}),
    _case("rarea, s2color", [plot_for("rarea")]),
    _case("two histograms, stcolor",
          [plot_for("histogram"), plot_for("histogram")],
          {"scheme": "stcolor"}),
    _case("s1mono symbol cycle",
          [plot_for("scatter")] * 11 + [plot_for("dropline"),
                                        plot_for("rcapsym")],
          {"scheme": "s1mono"}),
    _case("msymbol(smcircle) msize(large)",
          [plot_for("scatter", {"msymbol": "smcircle", "msize": "large"})]),
    # Flipped (WP-31 F2): normalden() is drawn by the fallback now; a
    # function it still refuses keeps the case an empty layer.
    _case("function without points needing Stata (WP-30 P1.22)",
          [_sc(), plot_for("function", {"range": "0 2", "n": "3"},
                           expr="invlogit(x)")]),
    # WP-30 P1.17b: twoway's default base
    _case("spike base(5)", [plot_for("spike", {"base": "5"})]),
    _case("area on a log y", [plot_for("area")], None, {"yscale": "log"}),
    _case("dropline on yaxis(2)",
          [_sc(), plot_for("dropline", {"yaxis": "2"}, yvar="price")]),
    # WP-30 P1.15a: by() panel labels and overall text
    _case("by() labels under a title and a prefixed subtitle (WP-30 P1.15a)",
          [_sc()], None, {"by": "foreign rep", "title": '"T"',
                          "subtitle": '"S", prefix'}),
    _case("by() overall title, subtitle, note and caption (WP-30 P1.15a)",
          [_sc()], None,
          {"by": 'foreign, total title("X") subtitle("S") note("N", suffix) '
                 'caption("C")'}),
    # WP-30 P1.11b: graph-text markup, drawn and noted alike.
    _case("SMCL graph text (WP-30 P1.11b)", [_sc(), plot_for("lfit")],
          go={"title": '"{bf:a}b {&alpha}"',
              "subtitle": '"{it:Whole italic}"',
              "xtitle": '"{&mu} R{sup:2}"',
              "xlabel": '3000 "{bf:a}" 4000 "{bf:b}"',
              "legend": 'label(1 "{&beta} key")'}),
    # WP-30 P1.13a: Stata's colour grammar, an unknown colour drawn black
    _case("scatter, the colour grammar",
          [_sc(mcolor="navy*.5", mfcolor="hsv 240 1 1", mlcolor="bg")]),
    _case("line, an unknown colour drawn black",
          [plot_for("line", {"lcolor": "bogus"})]),
    _case("DG-14: a dashed line", [plot_for("line", {"lpattern": "dash"})]),
    _case("bar, an unknown fill", [plot_for("bar", {"fcolor": "bogus"})]),
    _case("s1rcolor, fg", [_sc(mcolor="fg*.5")], {"scheme": "s1rcolor"}),
    # WP-30 P1.18a: the axis look sub-options
    _case("axis look: label sub-options", [_sc()], None,
          {"ylabel": ", nolabels noticks labcolor(red%50) tlength(3) "
                     "tposition(inside)",
           "xlabel": ", labcolor(blue) tposition(crossing)",
           "ytick": "25, tlength(5)"}),
    _case("axis look: scale sub-options", [_sc()], None,
          {"yscale": "noline alt titlegap(5)",
           "xscale": "lcolor(red) lwidth(thick) lpattern(dash) off"}),
    _case("axis look: anglestyle names", [_sc()], None,
          {"ylabel": ", angle(rvertical)", "xlabel": ", angle(Vertical)"}),
    _case("axis look: second axis alt and off",
          [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price")], None,
          {"yscale": "alt", "yscale2": "alt noline", "ylabel2": ", nolabels"}),
    _case("axis look: under by()", [_sc()], None,
          {"by": "foreign", "yscale": "off noline alt titlegap(10)",
           "ylabel": ", nolabels noticks labcolor(red) tlength(5)"}),
    # WP-30 P1.14a: the named styles p1-p15, p() and the plot index
    _case("named styles p1-p15",
          [_sc(pstyle="p3"), plot_for("line", {"lstyle": "p4"}),
           plot_for("bar", {"bstyle": "p5", "blcolor": "red"}),
           plot_for("spike", {"alstyle": "p6"}),
           plot_for("area", {"astyle": "p7"})], {"scheme": "stcolor"}),
    _case("p() and the plot index",
          [_sc(p="p3"), plot_for("scatteri", {"pstyle": "p4"}),
           plot_for("function", {"pstyle": "p5"}),
           plot_for("pci", {"pstyle": "p6"})], {"scheme": "stcolor"}),
    _case("named styles on a ci fit",
          [plot_for("lfitci", {"pstyle": "p3", "astyle": "p4",
                               "alstyle": "p5"})], {"scheme": "stcolor"}),
    # WP-30 P1.25b: scheme lookup and each graph's own scheme
    _case("two graphs, two schemes",
          graphs=[("g1", [_sc()], {"scheme": "s1mono"}),
                  ("g2", [_sc()], {"scheme": "s1rcolor"})]),
    _case("graph-level theme alias mono", [_sc()], go={"scheme": "mono"}),
    # WP-30 P1.14b: Stata's other style names, and a name twoway does not
    # know.
    _case("other named styles",
          [plot_for("line", {"lstyle": "refline"}), _sc(pstyle="ci"),
           plot_for("scatter", {"mstyle": "histogram"}, yvar="price")],
          {"scheme": "s2color"}),
    _case("an unknown named style",
          [plot_for("area", {"astyle": "bogus"})], {"scheme": "s2color"}),
    # WP-30 P1.24: each label at its row's clock, on a stacked-source type
    # and a derived-column type too.
    _case("Per-row label clocks (WP-30 P1.24)",
          [_sc(mlabel="rep", mlabvposition="rep"),
           plot_for("dropline", {"mlabel": "rep",
                                 "mlabvposition": "foreign"})]),
    _case("Per-row clocks on pc types (WP-30 P1.24)",
          [plot_for("pcscatter", {"mlabel": "rep", "mlabvposition": "rep"}),
           plot_for("pcarrow", {"mlabel": "rep", "mlabvposition": "rep"})]),
    _case("Label text styles, per y (WP-30 P1.24)",
          [_sc(mlabel="rep", mlabtextstyle="heading"),
           plot_for("dropline", {"mlabel": "rep", "mlabtextstyle": "p3"})],
          bo={"scheme": "stcolor"}),
    # WP-30 P1.20a: region styling, and regions none over the canvas.
    _case("Region styling (WP-30 P1.20a)", [_sc()], None,
          {"plotregion": "c(red) lc(navy) lp(dash)",
           "graphregion": "fc(gs14) lcolor(red)", "bgcolor": "blue"}),
    _case("Regions none over the canvas (WP-30 P1.20a)", [_sc()], None,
          {"bgcolor": "red", "graphregion": "color(none)",
           "plotregion": "fcolor(none)"}),
    # WP-30 P1.21a: reference-line numlists and lstyle().
    _case("Reference-line numlists and lstyle (WP-30 P1.21a)", [_sc()], None,
          {"xline": "2000(500)3000, lc(red) lstyle(foreground), 4000",
           "yline": "10/12, lstyle(grid)"}),
    # WP-30 P1.8a: connect() styles, and a scatter given connect().
    _case("connect() styles (WP-30 P1.8a)",
          [plot_for("line", {"connect": "stairstep"}),
           plot_for("line", yvar="price", options={"connect": "ascending"}),
           plot_for("line", yvar="rep", options={"connect": "none"}),
           plot_for("connected", {"connect": "direct"})]),
    _case("cmissing(n) and function (WP-30 P1.8a)",
          [plot_for("line", {"cmissing": "n", "connect": "stepstair"}),
           plot_for("rline", {"cmissing": "n"}),
           {"type": "function", "expr": "sqrt(x^2-1)",
            "options": {"range": "-2 2"}}]),
    # WP-30 P1.13b: a bare *# and %# at the colour sites.
    _case("Bare intensity at every site (WP-30 P1.13b)",
          [_sc(mcolor="*.5", mlabel="foreign", mlabcolor="red%50"),
           plot_for("bar", {"fcolor": "*.7"}),
           plot_for("line", {"lcolor": "%50"})],
          go={"title": "T, color(*.5)", "xline": "3000, lcolor(%50)"}),
    # WP-30 P1.8b: recast().
    _case("recast() (WP-30 P1.8b)",
          [dict(plot_for("line"), recast_from="scatter"),
           plot_for("lfit", {"recast": "scatter"}),
           plot_for("kdensity", {"recast": "area"})]),
    # WP-30 P1.20b: plot-region margin and inner box
    _case("Plot-region margin and inner box (WP-30 P1.20b)", [_sc()], None,
          {"plotregion": "margin(l+10) mar(t-1) ifcolor(red%50) ilc(blue)"}),
    # WP-30 S48 (P1.15b): by() grid and size.
    _case("by() grid and size (WP-30 P1.15b)", [_sc()], None,
          {"by": "rep, rows(2) holes(1) colfirst iscale(.7) imargin(small)"}),
    # WP-30 P1.9a: horizontal drawn.
    _case("horizontal bar, rcap, histogram and pcarrow (WP-30 P1.9a)",
          [plot_for("bar", {"horizontal": "horizontal", "mlabel": "mpg"}),
           plot_for("rcap", {"horizontal": "horizontal"}),
           plot_for("histogram", {"horizontal": "horizontal"}),
           plot_for("pcarrow", {"horizontal": "horizontal"})]),
    # WP-46 RH-1: a range layer drawn as a yx type under horizontal.
    _case("rarea recast(line) horizontal",
          [plot_for("line", {"horizontal": "horizontal"},
                    recast_from="rarea")]),
    _case("rspike recast(bar) horizontal",
          [plot_for("bar", {"horizontal": "horizontal"},
                    recast_from="rspike")]),
    # WP-46 RH-9: scatteri turned under a bar recast; recast(b)'s style.
    _case("scatteri recast(bar) horizontal",
          [plot_for("scatteri", {"horizontal": "horizontal",
                                 "recast": "bar"})]),
    _case("scatter recast(b) generic bar",
          [plot_for("bar", {"typesfx": "generic"}, recast_from="scatter")]),
    _case("horizontal area on a second y axis (WP-30 P1.9a)",
          [_sc(), plot_for("area", {"horizontal": "horizontal",
                                    "yaxis": "2"})]),
    # WP-30 P1.21b: xline/yline extent.
    _case("xline/yline noextend and style() (WP-30 P1.21b)", [_sc()], None,
          {"xline": "3000, noextend", "yline": "20, style(unextended)"}),
    # WP-30 P1.6: tlabel() ttitle() tline() as dash folds them on a %td x
    # (tlabel(01jan2002 04jan2002 07jan2002) ttitle("Day") tline(05jan2002)).
    _case("tsline time-axis options folded (WP-30 P1.6)",
          [plot_for("line", yvar="mpg", xvar="when")],
          {"formats": {"when": "%td"}},
          {"xlabel": "15341 15344 15347", "xtitle": '"Day"',
           "xline": "15345"}),
    # WP-30 P1.18b: add unions with the default ticks.
    _case("ylabel(25, add) (WP-30 P1.18b)", [_sc()], None,
          {"ylabel": "25, add"}),
    _case("ylabel2(6000, add) on a second axis (WP-30 P1.18b)",
          [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price")], None,
          {"ylabel2": "6000, add"}),
    # WP-30 P1.9b: turned layers' tooltips and geometry in both modes.
    _case("Turned layers (WP-30 P1.9b)",
          [plot_for("histogram", {"horizontal": "horizontal"}),
           plot_for("kdensity", {"horizontal": "horizontal"})]),
    _case("Turned ranges and areas (WP-30 P1.9b)",
          [plot_for("rcap", {"horizontal": "horizontal"}),
           plot_for("area", {"horizontal": "horizontal"})]),
    _case("Turned bar on axis 2 (WP-30 P1.9b)",
          [_sc(), plot_for("bar", {"horizontal": "horizontal",
                                   "yaxis": "2"})]),
    # WP-30 P1.10: text() records, plain, boxed to the north-east, and
    # vertical on the second y axis.
    _case("Added text (WP-30 P1.10)",
          [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price")], None,
          {"added_text_n": "3", "added_text": [
              {"at_kind": "text", "at_y": 30, "at_x": 3000, "at_yaxis": 1,
               "at_xaxis": 1, "at_lines": ["AAA"], "at_opts": ""},
              {"at_kind": "text", "at_y": 20, "at_x": 2500, "at_yaxis": 1,
               "at_xaxis": 1, "at_lines": ["B1", "B2"],
               "at_opts": "placement(ne) box fcolor(yellow) margin(small)"},
              {"at_kind": "text", "at_y": 8000, "at_x": 3500, "at_yaxis": 2,
               "at_xaxis": 1, "at_lines": ["V"],
               "at_opts": "orientation(vertical) color(red)"}]}),
    _case("text() box width() height() lpattern() (WP-43 LT-20)",
          [_sc()], None,
          {"added_text_n": "1", "added_text": [
              {"at_kind": "text", "at_y": 30, "at_x": 3000, "at_yaxis": 1,
               "at_xaxis": 1, "at_lines": ["Peak"],
               "at_opts": "box width(20) height(8) lpattern(dash) "
                          "lalign(outside)"}]}),
    # WP-31 C3: option applicability.  Accepted pairs render alike in both
    # modes; a refused pair never reaches the renderer.
    _case("lpoly kernel(gaussian) degree(1) (WP-31 C3)",
          [plot_for("lpoly", {"kernel": "gaussian", "degree": "1"})]),
    _case("mband bands(5) (WP-31 C3)",
          [plot_for("mband", {"bands": "5"})]),
    # WP-31 C1: arrowheads -- sized, coloured and filled from the marker
    # options, headlabel at the head, alike in both modes.
    _case("pcarrow msize(large) mcolor(red) (WP-31 C1)",
          [plot_for("pcarrow", {"msize": "large", "mcolor": "red"})]),
    _case("pcbarrow barbsize(medium) mfcolor(green) (WP-31 C1)",
          [plot_for("pcbarrow", {"barbsize": "medium", "mfcolor": "green"})]),
    _case("pcarrowi headlabel with labels (WP-31 C1)",
          [plot_for("pcarrowi", {"mlabcolor": "navy", "headlabel": "headlabel"},
                    values=[[20.0, 3000.0, 30.0, 4000.0, "A", 3],
                            [25.0, 2000.0, 22.0, 3500.0, "B", None]])]),
    # WP-31 C2/B5a
    _case("rbar mwidth msize(large)",
          [plot_for("rbar", {"mwidth": "mwidth", "msize": "large"})]),
    _case("dot base(50)", [plot_for("dot", {"base": "50"})]),
    # WP-31 B5b: dot's rows of dots and the d-options.
    _case("dot dotextend(no) ndots(20) dcolor(gray)",
          [plot_for("dot", {"dotextend": "no", "ndots": "20",
                            "dcolor": "gray"})]),
    _case("dot horizontal", [plot_for("dot", {"horizontal": "horizontal"})]),
    _case("dot colorvar", [plot_for("dot", {"colorvar": "rep",
                                            "colordiscrete": "colordiscrete"})]),
    # WP-31 C5
    _case("histogram gap(20) baroffset(.5)",
          [plot_for("histogram", {"gap": "20", "baroffset": ".5"})]),
    _case("kdensity area(74) boundary",
          [plot_for("kdensity", {"area": "74", "boundary": "boundary"})]),
    _case("function droplines",
          [plot_for("function", {"range": "-2 2", "droplines": "-1 1",
                                  "base": "1"})]),
    _case("area nodropbase",
          [plot_for("area", {"nodropbase": "nodropbase"})]),
    _case("bar baroffset(.5)", [plot_for("bar", {"baroffset": ".5"})]),
    # WP-32: rbar's bars moved as bar's.
    _case("rbar baroffset(.5)", [plot_for("rbar", {"baroffset": ".5"})]),
    # WP-32: histogram's bars a marker wide.
    _case("histogram mwidth", [plot_for("histogram", {"mwidth": "mwidth"})]),
    # WP-32: marker layers drawn in sort order.
    _case("scatter sort", [plot_for("scatter", {"sort": "sort"})]),
    # WP-32: contour's boundary lines.
    _case("contour outlines", [plot_for("contour", {"outlines": "outlines"})]),
    _case("contour alpattern(dash)", [plot_for("contour", {"alpattern": "dash"})]),
    _case("contour sort", [plot_for("contour", {"sort": "sort"})]),
    _case("rbar mwidth baroffset(1)", [plot_for(
        "rbar", {"mwidth": "mwidth", "baroffset": "1"})]),
    _case("rbar mwidth horizontal baroffset(1)", [plot_for(
        "rbar", {"mwidth": "mwidth", "baroffset": "1",
                 "horizontal": "horizontal"})]),
    _case("histogram horizontal mwidth", [plot_for(
        "histogram", {"mwidth": "mwidth", "horizontal": "horizontal"})]),
    _case("dropline sort", [plot_for("dropline", {"sort": "sort"})]),
    _case("pcspike sort", [plot_for("pcspike", {"sort": "sort"})]),
    # WP-31 C6: cmissing(n) on area and connect() on rarea, drawn alike.
    _case("area cmissing(n)", [plot_for("area", {"cmissing": "n"})]),
    _case("rarea connect(stairstep) cmissing(n)",
          [plot_for("rarea", {"connect": "stairstep", "cmissing": "n",
                              "sort": "sort"})]),
    # WP-31 C7: recast() to a range type and to a pc type, drawn alike.
    _case("histogram recast(rarea)",
          [plot_for("histogram", {"recast": "rarea"})]),
    _case("histogram recast(rbar) gap(50)",
          [plot_for("histogram", {"recast": "rbar", "gap": "50"})]),
    _case("pci recast(pcarrow)", [plot_for("pci", {"recast": "pcarrow"})]),
    # WP-31 C10a: the values twoway accepts, drawn alike in both modes.
    _case("lfit range(. 4000) (WP-31 C10a)",
          [plot_for("lfit", {"range": ". 4000"})]),
    _case("kdensity range(weight) (WP-31 C10a)",
          [plot_for("kdensity", {"range": "1800 4080",
                                 "range_var": "weight"})]),
    _case("lowess bwidth(5) (WP-31 C10a)",
          [plot_for("lowess", {"bwidth": "5"})]),
    _case("kdensity bwidth(0) (WP-31 C10a)",
          [plot_for("kdensity", {"bwidth": "0"})]),
    _case("lfit n(1) (WP-31 C10a)", [plot_for("lfit", {"n": "1"})]),
    # WP-31 C10b: degree 4-7, mlabel() patterns (one variable per y, as
    # dash.ado writes them) and a layer on both axes, alike in both modes.
    _case("lpoly degree(5) (WP-31 C10b)",
          [plot_for("lpoly", {"degree": "5", "bwidth": "800"})]),
    _case("scatter mpg price weight mlabel(p*) (WP-31 C10b)",
          [plot_for("scatter", {"mlabel": "price"}),
           plot_for("scatter", {"mlabel": "foreign"}, yvar="price")]),
    _case("line yaxis(1 2) (WP-31 C10b)",
          [plot_for("line", {"yaxis": "1 2"})]),
    _case("line yaxis(1 2) beside a yaxis(2) layer (WP-31 C10b)",
          [plot_for("line", {"yaxis": "1 2"}),
           plot_for("line", {"yaxis": "2"}, yvar="price")]),
    # WP-31 C18: scatteri 2/2 1, as dash.ado writes it.
    _case("scatteri 2/2 1 (WP-31 C18)",
          [plot_for("scatteri", values=[[1.0, 1.0]])]),
    # WP-31 S09 (C10c): axes three to nine, alike in both modes.
    _case("three y axes (WP-31 C10c)",
          [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price"),
           plot_for("line", {"yaxis": "3"}, yvar="foreign")]),
    _case("three y axes with axisn label and title (WP-31 C10c)",
          [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price"),
           plot_for("line", {"yaxis": "3"}, yvar="foreign")],
          go={"axisn": {"y3": {"label": "0 0.5 1", "title": '"Len"'}}}),
    _case("three x axes (WP-31 C10c)",
          [_sc(), plot_for("scatter", {"xaxis": "2"}, xvar="price"),
           plot_for("scatter", {"xaxis": "3"}, xvar="foreign")]),
    # WP-31 S11 (C4): the fit options, alike in both modes.
    _case("lfitci nofit (WP-31 C4)",
          [plot_for("lfitci", {"nofit": "nofit"})]),
    _case("lfitci fitplot(scatter) ciplot(rcap) (WP-31 C4)",
          [plot_for("lfitci", {"fitplot": "scatter", "ciplot": "rcap"})]),
    _case("lfit atobs (WP-31 C4)", [plot_for("lfit", {"atobs": "atobs"})]),
    # WP-31 C9: weighted markers
    _case("scatter aweight (WP-31 C9)",
          [plot_for("scatter", {"weight": "aweight", "wexp": "price"})]),
    _case("rscatter aweight (WP-31 C9)",
          [plot_for("rscatter", {"weight": "aweight", "wexp": "price"})]),
    _case("dot aweight (WP-31 C9)",
          [plot_for("dot", {"weight": "aweight", "wexp": "price"})]),
    # WP-31 D1 (section 24): minor ticks and labels
    _case("xmtick(##5) xmlabel(1500 2500) ymtick(20 30) (WP-31 D1)", [_sc()],
          go={"xmtick": "##5", "xmlabel": "1500 2500", "ymtick": "20 30"}),
    _case("ymtick(5000, axis(2)) on a yaxis(2) layer (WP-31 D1)",
          [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price")],
          go={"ymtick2": "5000", "ymlabel2": "10000"}),
    # WP-31 D2 (section 27): edge titles
    _case("t1title b1title l1title r1title (WP-31 D2)", [_sc()],
          go={"t1title": '"T1"', "b1title": '"B1"', "l1title": '"L1"',
              "r1title": '"R1"'}),
    _case("t2title with legend(pos(6)) and caption (WP-31 D2)",
          [_sc(), _sc(yvar="price")],
          go={"t2title": '"T2"', "b2title": '"B2"', "legend": "pos(6)",
              "caption": '"C"'}),
    # WP-31 D3/D13 (section 30): textbox placement
    _case("title position(6) subtitle ring(0) pos(1) caption box (WP-31 D3)",
          [_sc()],
          go={"title": '"T", position(6)',
              "subtitle": '"S", ring(0) pos(1)',
              "caption": '"C", box bcolor(gs14) lcolor(red)'}),
    _case("note tstyle(heading) margin(medium) (WP-31 D3)", [_sc()],
          go={"note": '"N", tstyle(heading) margin(medium)'}),
    # WP-43 (section 43-05): title boxes, rings, placement, edge titles
    _case('title("T", box) default fill (WP-43 LT-8)', [_sc()],
          go={"title": '"T", box', "note": '"N", box'}),
    _case('subtitle("S", ring(7.5)) (WP-43 LT-9)', [_sc()],
          go={"title": '"T"', "subtitle": '"S", ring(7.5)'}),
    _case('title("T", ring(0) placement(sw)) (WP-43 LT-16)', [_sc()],
          go={"title": '"T", ring(0) placement(sw)',
              "note": '"N", placement(e)'}),
    _case('title("T", position(3) box) (WP-43 LT-18)', [_sc()],
          go={"title": '"T", position(3) box',
              "subtitle": '"S", orientation(vertical) width(20) box',
              "note": '"N", lstyle(p1) lalign(outside) box'}),
    _case('t1title("E", box justification(left)) (WP-43 LT-19)', [_sc()],
          go={"t1title": '"E", box justification(left)',
              "b1title": '"B", margin(large) box'}),
    _case('r1title("E", box) reads upward (WP-43 LT-19)', [_sc()],
          go={"r1title": '"E", box', "r2title": '"F", tstyle(heading)'}),
    _case('by(foreign, r1title("R1") r2title("R2")) cells read upward '
          '(WP-43 LT-19)', [_sc()],
          go={"by": 'foreign, r1title("R1") r2title("R2")'}),

    # WP-31 D4/C13 (section 31): legend geometry
    _case("legend(pos(1) symxsize(5) keygap(1)) (WP-31 D4)",
          [_sc(), plot_for("scatter", yvar="price")],
          go={"legend": "pos(1) symxsize(5) keygap(1)"}),
    _case("legend(ring(0)) (WP-31 D4)",
          [_sc(), plot_for("scatter", yvar="price")],
          go={"legend": "ring(0)"}),
    _case("legend(holes(2) cols(2) colfirst) three series (WP-31 D4)",
          [_sc(), plot_for("scatter", yvar="price"),
           plot_for("scatter", yvar="rep")],
          go={"legend": "holes(2) cols(2) colfirst"}),
    # pcycle(1): both scatters draw in p1, so they look the same (a
    # pstyle() here would make this a named-style case).
    _case("two identical scatters merged (WP-31 C13)",
          [_sc(), _sc()], go={"legend": "on", "pcycle": "1"}),
    _case("histogram only, no legend (WP-31 C13)",
          [plot_for("histogram"), plot_for("histogram", var="price")]),

    # WP-43 LT-1/LT-15 (section 43-01): legend title block
    _case('legend(title("T") subtitle("S")) (WP-43 LT-1)',
          [_sc(), plot_for("scatter", yvar="price")],
          go={"legend": 'title("T") subtitle("S")'}),
    _case('legend(title("T", position(5) box)) (WP-43 LT-15)',
          [_sc(), plot_for("scatter", yvar="price")],
          go={"legend": 'title("T", position(5) box)'}),
    _case('legend(title("T", box) subtitle("S")) scale(1.5) (WP-43 LT-15)',
          [_sc(), plot_for("scatter", yvar="price")],
          go={"legend": 'title("T", box) subtitle("S")', "scale": "1.5"}),

    # WP-43 LT-4/LT-17/LT-5 (section 43-02): legend place, holes, all
    _case("legend(ring(0) bplacement(nw)) (WP-43 LT-4)",
          [_sc(), plot_for("scatter", yvar="price")],
          go={"legend": "ring(0) bplacement(nw)"}),
    _case("legend(holes(1) cols(1)) (WP-43 LT-17)",
          [_sc(), plot_for("scatter", yvar="price"),
           plot_for("scatter", yvar="rep")],
          go={"legend": "holes(1) cols(1)"}),
    _case("legend(holes(2) rows(1)) (WP-43 LT-17)",
          [_sc(), plot_for("scatter", yvar="price"),
           plot_for("scatter", yvar="rep")],
          go={"legend": "holes(2) rows(1)"}),
    _case("legend(all) two p1 scatters (WP-43 LT-5)",
          [plot_for("scatter", {"pstyle": "p1"}),
           plot_for("scatter", {"pstyle": "p1"}, yvar="price")],
          go={"legend": "all"}),

    # WP-43 LT-2/LT-3/LT-6/LT-7/LT-10 (section 43-03): legend box
    _case("legend(nobox) (WP-43 LT-2)",
          [_sc(), plot_for("scatter", yvar="price")],
          go={"legend": "nobox"}),
    _case("legend(box margin(small) bcolor(gs14) alignment(top)) "
          "(WP-43 LT-3)",
          [_sc(), plot_for("scatter", yvar="price")],
          go={"legend": "box margin(small) bcolor(gs14) alignment(top)"}),
    _case("legend(cols(1) width(60) xoffset(5) showindex "
          "region(lalign(outside))) (WP-43 LT-6)",
          [_sc(), plot_for("scatter", yvar="price")],
          go={"legend": "cols(1) width(60) xoffset(5) showindex "
                        "region(lalign(outside))"}),
    _case("legend(region(margin(1 20 1 1))) title(\"T\", box margin(l=20)) "
          "scale(1.5) (WP-43 LT-10)",
          [_sc(), plot_for("scatter", yvar="price")],
          go={"legend": "region(margin(1 20 1 1))",
              "title": '"T", box margin(l=20)', "scale": "1.5"}),
    _case("legend(textfirst stacked) (WP-43 LT-21)",
          [_sc(), plot_for("line", yvar="price")],
          go={"legend": "textfirst stacked"}),

    # WP-31 D5/E11 (section 32): sizing
    _case("scale(1.5) (WP-31 D5)", [plot_for("scatter")],
          go={"scale": "1.5"}),
    _case("aspectratio(1, placement(e)) xsize(8) ysize(4) (WP-31 D5)",
          [plot_for("scatter")],
          go={"aspectratio": "1", "aspectplacement": "e", "xsize": "8",
              "ysize": "4"}),
    _case("fysize(50) (WP-31 D5)", [plot_for("scatter")],
          go={"fysize": "50"}),

    # WP-31 D6/D7/E6 (section 33): the axis look and line-width edges.
    _case("ylabel alternate labgap", [_sc()],
          go={"ylabel": ", alternate labgap(large)"}),
    _case("ylabel glwidth nogmin", [_sc()],
          go={"ylabel": ", grid glwidth(thick) nogmin"}),
    _case("yscale noextend outergap", [_sc()],
          go={"yscale": "noextend outergap(5)"}),
    _case("xline lwidth(*2)", [_sc()], go={"xline": "3000, lwidth(*2)"}),
    # WP-31 D6b (section 35): alternate on the second and third axes.
    _case("ylabel2 alternate altgap (WP-31 D6b)",
          [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price")],
          go={"ylabel2": ", alternate altgap(large)"}),
    _case("ylabel axis(3) alternate (WP-31 D6b)",
          [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price"),
           plot_for("line", {"yaxis": "3"}, yvar="foreign")],
          go={"axisn": {"y3": {"label": ", alternate"}}}),

    # WP-31 S34: varlabels, label prefix and suffix, bar label default,
    # anglestyle names.
    _case("yvarlabel and xvarlabel (WP-31 D8)",
          [_sc(yvarlabel='"Miles"', xvarlabel='"Pounds"')]),
    _case("mlabel with prefix and suffix (WP-31 C17)",
          [_sc(mlabel="rep", mlabprefix='"["', mlabsuffix='"]"')]),
    _case("bar with mlabel, default 12 (WP-31 C15)",
          [plot_for("bar", {"mlabel": "rep"})]),
    _case("msangle(forty_five) (WP-31 E3)",
          [_sc(msymbol="T", msangle="forty_five")]),

    # WP-31 D10: the by() remainder
    _case("by graphregion plotregion", [_sc()], None,
          {"by": "foreign, graphregion(fcolor(red)) plotregion(fcolor(blue))"}),
    _case("by legend ring(0) hole", [_sc(), plot_for("line")], None,
          {"by": "rep, legend(ring(0) pos(5))"}),
    _case("by subtitleformat nobox", [_sc()], None,
          {"by": "rep, subtitleformat(%9.2f)", "subtitle": ", nobox"}),

    # WP-31 D11: the region remainder.
    _case("graphregion margin l+5 (WP-31 D11)", [_sc()],
          go={"graphregion": "margin(l+5)"}),
    _case("plotregion intensity inten50 shadestyle none (WP-31 D11)",
          [_sc()], go={"plotregion": "fcolor(navy) intensity(inten50)",
                       "graphregion": "shadestyle(none)"}),
    _case("s1color plot region (WP-31 D11)", [_sc()],
          go={"scheme": "s1color", "graphregion": "fcolor(red)"}),

    # WP-31 D12: reference lines beyond the frame
    _case("xline beyond the range (WP-31 D12)", [_sc()],
          go={"xline": "3000 10000"}),

    # WP-31 D14/D16
    _case("tabs per-tab layout", bo={"tabs": "A: g1 g2, layout(1 2) / B: g3"},
          graphs=[("g1", [_sc()]), ("g2", [plot_for("line")]),
                  ("g3", [_sc()])]),
    _case("legend label(1) blank", [_sc(), plot_for("line")],
          go={"legend": 'label(1) title("T", color(red) size(large))'}),
    # WP-31 D4b
    _case("legend colgap subtitle", [_sc(), plot_for("line")],
          go={"legend": 'colgap(0) title("T") subtitle("S")'}),

    # WP-31 E1: Stata's symbols, alike in both modes.
    _case("msymbol(arrow) (WP-31 E1)", [_sc(msymbol="arrow")]),
    _case("msymbol(pipe) msangle(30) (WP-31 E1)",
          [_sc(msymbol="pipe", msangle="30")]),
    _case("msymbol(p) (WP-31 E1)", [_sc(msymbol="p")]),

    # WP-31 D11b
    _case("graphregion margin l+1e400 (WP-31 D11b)", [_sc()],
          go={"graphregion": "margin(l+1e400)"}),
    # WP-31 D10b
    _case("by shrink margin outline", [_sc()], None,
          {"by": "foreign, shrink graphregion(margin(large)) "
                 "plotregion(lcolor(red))"}),
    # WP-31 E8: rarea's and rbar's outlines from the scheme.
    _case("rarea default outline (WP-31 E8)", [plot_for("rarea")]),
    _case("rbar default outline (WP-31 E8)", [plot_for("rbar")]),

    # WP-31 E9: the other SMCL directives, drawn alike in both modes.
    _case("title with {dup 3:ab} {hline 2} (WP-31 E9)", [_sc()],
          go={"title": '"{dup 3:ab} {hline 2} {cmd:x}"',
              "xlabel": '3000 "{center 6:c}" 4000 "{help twoway}"'}),
    # WP-31 E10: Stata's style files along BASE (scheme_dirs), a name
    # outside the table and a table name, alike in both modes.
    _case("pstyle(fpall) and lstyle(refline) from style files (WP-31 E10)",
          [plot_for("scatter", {"pstyle": "fpall"}),
           plot_for("line", {"lstyle": "refline"})],
          {"scheme": "s2color",
           "scheme_dirs": ["/Applications/StataNow/ado/base"]}),
    # WP-31 F2: a function spec without points, drawn by the shared
    # fallback with comparisons, cond() and normal(), alike in both modes.
    _case("function cond", [plot_for("function", {"range": "-3 3"},
                                     expr="cond(x > 1, normal(x), 0)")]),
    # WP-31 H2t: a graph's data table, and one under a by() grid.
    _case("scatter table", [plot_for("scatter")], go={"table": "on"}),
    _case("by table", [plot_for("scatter")],
          go={"table": "on", "by": "foreign"}),
    # WP-31 H2l: two link groups, and brush(filter)'s glyph alphas.
    _case("two link groups", bo={"link": "g1 g2 || g3 g4"},
          graphs=[("g1", [_sc()]), ("g2", [_sc()]), ("g3", [_sc()]),
                  ("g4", [plot_for("line")])]),
    _case("brush filter", bo={"link": "_all", "brush": "filter"},
          graphs=[("g1", [_sc()]), ("g2", [_sc()])]),
    # WP-33 33-06: an image panel beside a graph, and one in a tab, with
    # a caption and a link() page; both modes draw one _dash_image_div.
    _case("image_panel", [_sc()], bo={"layout": "1 2"},
          images=[{"name": "im1", "caption": "Twoway's <picture>",
                   "alt": "twoway", "link": "scatter.html",
                   "path": os.path.join(_HERE, "fixtures",
                                        "svg_truth_smoke.svg")}]),
    _case("image_panel in tabs", [_sc()], bo={"tabs": "A: g1 / B: im1"},
          images=[{"name": "im1", "caption": "", "alt": "", "link": "",
                   "path": os.path.join(_HERE, "fixtures",
                                        "svg_truth_smoke.svg")}]),
    # WP-33 33-07 (DECISIONS A-23): g2's frame holds `when' as a %tm
    # month, in the split column __dashm1 (_write adds it); both modes draw
    # g2 from it, in its own format.
    _case("frames: g2 reads its frame's own column",
          graphs=[("g1", [plot_for("scatter", yvar="mpg", xvar="when")],
                   None),
                  ("g2", [plot_for("scatter", yvar="mpg", xvar="when")],
                   None)],
          bo={"formats": {"when": "%td", "__dashm1": "%tm"},
              "frame_cols": {"g2": {"when": {"col": "__dashm1",
                                             "frame": "f2"}}}}),
    # WP-34 AX-4: the bin axis ticked over the bin midpoints.
    _case("histogram gap baroffset",
          [plot_for("histogram", {"gap": "50", "baroffset": "1"})]),
    _case("histogram horizontal ticks",
          [plot_for("histogram", {"horizontal": "horizontal"})]),
    # WP-34 VF-3: the fixed figure is the xsize()/ysize() box in both modes.
    _case("aspectratio 2 xsize 8 ysize 4", [_sc()],
          go={"aspectratio": "2", "xsize": "8", "ysize": "4"}),
    # WP-45 VF-4: twoway's shape, box and unit in both modes.
    _case("xsize(4) ysize(4)", [_sc()], go={"xsize": "4", "ysize": "4"}),
    _case("aspectratio(1) alone", [_sc()], go={"aspectratio": "1"}),
    _case("fxsize(50)", [_sc()], go={"fxsize": "50"}),
    _case("by() xsize(8) ysize(4)", [_sc()],
          go={"by": "foreign", "xsize": "8", "ysize": "4"}),
    # WP-45 VF-4: a by() array at fxsize()/fysize(), centred in the graph.
    _case("by() fxsize(50)", [_sc()], go={"by": "foreign", "fxsize": "50"}),
    _case("by() fysize(50)", [_sc()], go={"by": "foreign", "fysize": "50"}),
    # WP-34 PIC-1: an area's whole outline, one ring, and its key swatch.
    _case("area default outline", [plot_for("area")]),
    _case("area cmissing outline", [plot_for("area", {"cmissing": "n"})]),
    _case("area nodropbase outline",
          [plot_for("area", {"nodropbase": "nodropbase"})]),
    # WP-34 AX-1: range() widens a default axis, not its ticks.
    _case("yscale range 0 default ticks", [_sc()], go={"yscale": "range(0)"}),
    # WP-34 PIC-3: a nofit ci fit is one plot; the scatter after it is p2.
    _case("lfitci nofit then scatter",
          [plot_for("lfitci", {"nofit": "nofit"}), plot_for("scatter")]),
    # WP-34 DG-3: a rule crossing zero ticks exactly 0 in both modes.
    _case("ylabel crossing zero", [_sc()], go={"ylabel": "-.3(.1).3"}),
    # WP-34 TR-4: a missing first y counts for no axis; the table's range
    # is the drawn rows' (when 15341-15349), so both modes take its ticks.
    _case("line with a missing first y on a date axis",
          [plot_for("line", {}, yvar="mpg", xvar="when")],
          {"formats": {"when": "%td"}, "_parity_frame": "missing_first_y",
           "stata_ticks": [[15341.0, 15349.0, 5, "d",
                            [15341.0, 15343.0, 15345.0, 15347.0,
                             15349.0]]]},
          if_expr=""),
    # WP-34 AX-2: a by() panel's first x axis is ticked at #4 in both modes
    # (_DF has no length column; price is the x it holds).
    _case("by foreign x ticks", [plot_for("scatter", {}, yvar="mpg",
                                          xvar="price")],
          go={"by": "foreign"}),
    # WP-34 VF-2: the shared y title's cell fills its track in both modes.
    _case("by ytitle cell", [_sc()], go={"by": "foreign", "ytitle": "Price"}),
    # WP-34 AX-3: the rows the build-time oracle records for a by() graph
    # (here an answer of the range's ends, which no model gives), so both
    # modes draw the panels from one table; and the colour keys read the
    # drawing figure's table in both modes (DECISIONS A-16).  3799-11385 is
    # price's range in _DF, 14-30 mpg's.
    _case("by price stata ticks",
          [plot_for("scatter", {}, yvar="price", xvar="mpg")],
          bo={"stata_ticks": [[3799.0, 11385.0, 4, "", [3799.0, 11385.0]],
                              [14.0, 30.0, 4, "", [14.0, 30.0]]]},
          go={"by": "foreign"}),
    _case("colorvar key stata ticks", [_sc(colorvar="price")],
          bo={"stata_ticks": [[3799.0, 11385.0, 5, "", [3799.0, 11385.0]]]}),
    _case("contour key stata ticks", [plot_for("contour")],
          bo={"stata_ticks": [[3799.0, 11385.0, 5, "", [3799.0, 11385.0]]]}),
    # WP-37 DG-1: a contour over no rows draws its empty layer and key.
    _case("DG-1: contour over no rows", [plot_for("contour")],
          if_expr="price < 0"),
    # WP-37 DG-8: two observations, no surface, the key drawn alike.
    _case("DG-8: contour over two observations", [plot_for("contour")],
          in_expr="1/2"),
    # WP-37 TR-13: a contour drawn from Stata's polygons (the fixture's
    # 40 x 40 rows, n the 10 rows of _DF), flat and per by() panel.
    _case("TR-13: contour from Stata's polygons", [_tr13_plot()]),
    _case("TR-13: contour from Stata's polygons per by() panel",
          [plot_for("contour", {"contour_gen": {"panels": [
              {"key": [0], "grid": _tr13_grid(5)},
              {"key": [1], "grid": _tr13_grid(5)}]}})],
          go={"by": "foreign"}),
    # WP-37 TR-13a: outlines outlines the key, contourline draws as
    # without it -- from Stata's polygons and from dash's own fit.
    _case("TR-13a: contour outlines from Stata's polygons",
          [plot_for("contour", {"contour_gen": _tr13_grid(10),
                                "outlines": "outlines"})]),
    _case("TR-13a: contourline outlines",
          [plot_for("contourline", {"outlines": "outlines"})]),
    # WP-35 plot:PT-4: the graph with no plot draws no axis in either mode.
    _case("WP-35 plot:PT-4: empty graph", [], go={"title": "T"}),
    # WP-35 DT-19: a spec whose working-column prefix is not the default
    # (_case builds no top-level key, so the entry is written as _case
    # writes it).
    pytest.param("WP-35 DT-19: a spec whose working-column prefix is __dsh1_",
                 {**_spec([_sc()]), "_dash_prefix": "__dsh1_"},
                 id="WP-35 DT-19: a spec whose working-column prefix is __dsh1_"),
    # WP-37 stat:PT-12: lfit on a transformed x draws Stata's points, flat
    # and per by() panel (each panel the entry keyed by its own values).
    _case("stat:PT-12: lfit xlog with Stata's points",
          [plot_for("lfit", {"xlog": "xlog", "points": {
              "x": [1800.0, 3000.0, 4080.0], "y": [31.0, 24.0, 20.5],
              "nobs": 10}})]),
    _case("stat:PT-12: lfit xlog per by() panel",
          [plot_for("lfit", {"xlog": "xlog", "points": {"panels": [
              {"key": [1], "points": {"x": [1800.0, 3350.0],
                                      "y": [30.0, 19.0], "nobs": 5}},
              {"key": [0], "points": {"x": [2200.0, 4080.0],
                                      "y": [25.0, 14.0], "nobs": 5}}]}})],
          go={"by": "foreign"}),
    # WP-41 BY-2: by(, scale(#)) scales the whole by() graph in both modes.
    _case("by() scale(1.5)", [plot_for("scatter", {})],
          go={"by": "foreign, scale(1.5)"}),
    # WP-41 BY-27: kdensity range(varname) spans each by() panel's own
    # range (dash.ado's range_panels), alike in both modes.
    _case("by() kdensity range(var) per panel",
          [plot_for("kdensity", {"range": "12 41", "range_var": "mpg",
                                 "range_panels": "12 34|14 41"})],
          go={"by": "foreign"}),
    # WP-41 BY-10: the panel label's sub-options, drawn in both modes.
    _case("by() label justification(left) nobexpand", [_sc()],
          go={"by": "foreign",
              "subtitle": ", justification(left) nobexpand"}),
    _case("by() label justification(right) span lpattern(dash)", [_sc()],
          go={"by": "foreign",
              "subtitle": ", justification(right) span lpattern(dash)"}),
    # WP-41 BY-16: a date by() variable's panels read its number.
    _case("by() date panels", [_sc()], {"formats": {"when": "%td"}},
          go={"by": "when"}),
    # WP-41 BY-1: by()'s ring(0) note on the foot row, in both modes.
    _case("by() ring(0) note", [_sc()],
          go={"by": 'foreign, note("NNN", ring(0))'}),
    # WP-41 BY-12: by()'s edge titles, in both modes.
    _case("by() edge titles", [_sc()],
          go={"by": 'foreign, l1title("L") b1title("B") t1title("T") '
                    'r1title("R")'}),
    # WP-41 BY-3: an undrawn legend keeps its at() hole, in both modes.
    _case("by() legend(off at(1))",
          [_sc(), plot_for("lfit", {})],
          go={"by": "foreign, legend(off at(1))"}),
    # WP-41 BY-14: coloruseplegend's plot legend under by(), both modes.
    _case("by() coloruseplegend plegend(on)",
          [_sc(colorvar="rep78", colordiscrete="yes",
               coloruseplegend="coloruseplegend")],
          go={"by": "foreign, plegend(on)"}),
    # WP-41 BY-4: compact's outlines, in both modes.
    _case("by() compact outlines", [_sc()],
          go={"by": "foreign, compact"}),
    # WP-41 BY-18: aspectratio()'s plot regions, in both modes.
    _case("by() aspectratio(1)", [_sc()],
          go={"by": "foreign", "aspectratio": "1"}),
    # WP-41 VF-6: each row's outer y axis cell, in both modes.
    _case("by() equal panels", [_sc()],
          go={"by": "rep78", "ylabel": ", format(%15.2fc)"}),
    # WP-44 44-05 (MS-12): a lone second axis draws no gridline unless
    # asked (ylabel(, grid axis(2)) is dash's internal ylabel2), both modes.
    _case("44-05 lone yaxis(2) no grid", [_sc(yaxis="2")]),
    _case("44-05 lone yaxis(2) ylabel axis(2) grid", [_sc(yaxis="2")],
          go={"ylabel2": ", grid"}),
    _case("44-05 pci lone yaxis(2)", [plot_for("pci", {"yaxis": "2"})]),
    # WP-44 44-01: axis titles.
    _case("ytitle orientation horizontal (WP-44 44-01)", [_sc()],
          go={"ytitle": '"Y", orientation(horizontal)'}),
    _case("ytitle box (WP-44 44-01)", [_sc()],
          go={"ytitle": '"Y", box margin(l+5)'}),
    _case("ytitle box on axis 2 (WP-44 44-01)",
          [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price")],
          go={"ytitle2": '"Y", box'}),
    _case("yaxis(2) right title upward (WP-44 44-01)",
          [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price")]),
    _case("economist right title (WP-44 44-01)", [_sc()],
          {"scheme": "economist"}),
    _case("ytitle suffix two lines (WP-44 44-01)", [_sc()],
          go={"ytitle": '`"A"\' `"B"\''}),
    _case("two y groups x title dots (WP-44 44-01)",
          [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price",
                           xvar="length")]),
    # WP-44 44-02: label and tick sub-options.
    _case("ylabel add custom labcolor (WP-44 44-02)", [_sc()],
          go={"ylabel": '25 "x", add custom labcolor(red) grid '
                        'glcolor(red)'}),
    _case("xtick grid major style (WP-44 44-02)", [_sc()],
          go={"xtick": "2500 3500, grid", "xmtick": "3000, grid"}),
    _case("ylabel labelminlen noshowlabels (WP-44 44-02)", [_sc()],
          go={"ylabel": ", labelminlen(8) nopgmgrid",
              "xlabel": ", noshowlabels pgmgrid"}),
    # WP-44 AX-14: the style names, read from Stata's files on the
    # ado-path (as dash.ado passes it), and nogextend.
    _case("ylabel tstyle major_notick (WP-44 44-02)", [_sc()],
          bo={"scheme_dirs": ["/Applications/StataNow/ado/base"]},
          go={"ylabel": ", tstyle(major_notick) gstyle(dot) "
                        "labstyle(heading)",
              "xlabel": ", style(major_horiz_nolabel) tstyle(bogus)"}),
    _case("ylabel grid nogextend (WP-44 44-02)", [_sc()],
          go={"ylabel": ", grid nogextend", "xlabel": ", grid nogextend"}),
    # WP-45 ST-1: style words read as twoway's classes read them, by the
    # renderer's _dash_style_word in both modes (connect() is read by
    # dash.ado: cscript Q4502-2).
    _case("title position(bottom) (WP-45 ST-1)", [_sc()],
          go={"title": '"TT", position(bottom)'}),
    _case("legend ring(in) (WP-45 ST-1)",
          [_sc(), plot_for("scatter", yvar="price")],
          go={"legend": "ring(in) position(1)"}),
    _case("mlabposition(left) mlabangle(v) (WP-45 ST-1)",
          [_sc(mlabel="foreign", mlabposition="left", mlabangle="v")]),
    # WP-45 GW-10: graph set svg fontface, injected as dash.ado reads it.
    _case("graph set svg fontface (WP-45 45-05)",
          [_sc(mlabel="foreign")], {"fontface": "Courier"},
          go={"title": '"T"', "subtitle": '"{stSerif:S}"'}),
    # WP-46 RH-3: a range source drawn as a yx type keeps its second
    # bound; ciplot() drawn as a yx type keeps its upper limit.
    _case("rline recast(line) both bounds (WP-46 RH-3)",
          [{"type": "line", "recast_from": "rline", "yvar": "mpg",
            "xvar": "weight", "options": {"recast_hi": "price"}}]),
    _case("lfitci ciplot(bar) (WP-46 RH-3)",
          [plot_for("lfitci", {"ciplot": "bar"})]),
    # WP-46 RH-5: a recast histogram in its own style, a bin wide.
    _case("histogram recast(bar) gap(50) (WP-46 RH-5)",
          [plot_for("histogram", {"recast": "bar", "gap": "50"})]),
    # WP-47 basic:PT-1: headlabel labels the second point.
    _case("pcscatter mlabel headlabel (WP-47 basic:PT-1)",
          [plot_for("pcscatter", {"mlabel": "rep", "headlabel": "headlabel"})]),
    _case("pccapsym mlabel headlabel (WP-47 basic:PT-1)",
          [plot_for("pccapsym", {"mlabel": "rep", "headlabel": "headlabel"})]),
    # WP-47 MS-7: the immediate labels under recast().
    _case("pci labels recast(pccapsym) (WP-47 MS-7)",
          [plot_for("pci", {"recast": "pccapsym"},
                    values=[[20.0, 2000.0, 30.0, 4000.0, "A", None],
                            [25.0, 3000.0, 35.0, 4000.0, "B", 9]])]),
    _case("scatteri labels recast(connected) (WP-47 MS-7)",
          [plot_for("scatteri", {"recast": "connected"},
                    values=[[20.0, 3000.0, "A", None],
                            [25.0, 4000.0, "B", 3]])]),
    # WP-47 basic:PT-6: a marker sized by its outline's alignment.
    _case("scatter mlalign(outside)",
          [plot_for("scatter", {"mlalign": "outside",
                                "mlwidth": "vthick"})]),
    # WP-47 basic:PT-5: dots sized by dlalign().
    _case("dot dlalign(center)", [plot_for("dot", {"dlalign": "center"})]),
    # WP-47 basic:PT-4: outlines drawn where twoway's alignment puts them.
    _case("bar lwidth(vthick) lalign(outside)",
          [plot_for("bar", {"lwidth": "vthick", "lalign": "outside"})]),
    _case("histogram default outline inset", [plot_for("histogram")]),
    _case("rarea lalign(inside)", [plot_for("rarea", {"lalign": "inside"})]),
    # WP-47 MS-2: yvarlabel()/xvarlabel() on every plot type.
    _case("kdensity varlabels",
          [plot_for("kdensity", {"xvarlabel": '"M"', "yvarlabel": '"D"'})]),
    # WP-47 MS-3: yvarlabel("") is the name; a variable's last label wins.
    _case("yvarlabel empty and graph-wide",
          [plot_for("scatter", {"yvarlabel": '"A"'}),
           plot_for("scatter", {"yvarlabel": '"B"'}, xvar="price"),
           plot_for("scatter", {"yvarlabel": '""'}, yvar="price")]),
    # WP-47 MS-5: marker labels of the y variable in its yvarformat().
    _case("mlabel yvarformat",
          [plot_for("scatter", {"mlabel": "mpg", "yvarformat": "%9.2f"})]),
    # WP-47 basic:PT-3: mlabel(make t*) on two y's -- the pattern leaves
    # the second y unlabelled.
    _case("mlabel pattern t*",
          [plot_for("scatter", {"mlabel": "foreign"}),
           plot_for("scatter", {}, yvar="price")]),
    # WP-47 DG-7: an emptied fit is titled and keyed by its y's name.
    _case("lfit emptied by if",
          [_sc(), plot_for("lfit", if_expr="price < 0")]),
    # WP-47 PIC-2: twoway's marker shapes (Scatter defs and the cross).
    _case("msymbol D V + arrow (WP-47 PIC-2)",
          [plot_for("scatter", {"msymbol": "D"}),
           plot_for("scatter", {"msymbol": "V"}),
           plot_for("scatter", {"msymbol": "+"}),
           plot_for("scatter", {"msymbol": "arrowf"})]),
    # WP-47 DG-12: zero weights (foreign is 0 on half the rows) drawn as
    # twoway's minimal dot through the size transform.
    _case("weighted zero weights (WP-47 DG-12)",
          [plot_for("scatter", {"weight": "aweight", "wexp": "foreign"})]),
    # WP-47 basic:PT-15: mlabangle() out of range on pcarrow draws the
    # arrows without labels, with twoway's line.
    _case("pcarrow mlabangle out of range (WP-47 basic:PT-15)",
          [plot_for("pcarrow", {"mlabel": "rep", "mlabangle": "400"})]),
    _case("scatter mlabel date (WP-47 basic:PT-15)",
          [plot_for("scatter", {"mlabel": "when"})], bo=_P123A_W),
    # WP-47 PIC-9: an empty bin draws nothing (start(0) empties bin 0).
    _case("histogram discrete empty bins (WP-47 PIC-9)",
          [plot_for("histogram", {"bin": "30", "start": "0"})]),
    # WP-47 PIC-10: dotextend(yes) draws the row of a missing y (mpg
    # missing in row 1).
    _case("dot missing y rows (WP-47 PIC-10)", [plot_for("dot")],
          {"_parity_frame": "missing_first_y"}),
    # WP-47 basic:PT-10: what dash.ado writes for scatter symbol(Oh), bar
    # bcolor(red) blwidth(thick) and bar afcolor(navy) (the S04 block's
    # specs): the targets, drawn alike in both modes.
    _case("older spellings symbol bcolor afcolor (WP-47 basic:PT-10)",
          [plot_for("scatter", {"msymbol": "Oh"}),
           plot_for("bar", {"acolor": "red", "color": "red",
                            "lcolor": "red", "alwidth": "thick",
                            "lwidth": "thick"}),
           plot_for("bar", {"fcolor": "navy"}, yvar="price")]),
    # WP-47 basic:PT-11: the noted options twoway draws, drawn.
    _case("back markers (WP-47 basic:PT-11)",
          [plot_for("scatter", {"bmsymbol": "T", "bmsize": "large",
                                "bmcolor": "red", "bmlwidth": "thick"}),
           plot_for("dot", {"bmsymbol": "O"}, yvar="price")]),
    _case("label layout (WP-47 basic:PT-11)",
          [plot_for("scatter", {"mlabel": "foreign", "mlabalignment": "top",
                                "mlabjustification": "right"})]),
    _case("bartype numkeys below noback zvarlabel (WP-47 basic:PT-11)",
          [plot_for("bar", {"bartype": "spanning", "numkeys": "2"}),
           plot_for("lfitci", {"below": "below"}),
           plot_for("mspline", {"noback": "noback"})]),
    _case("contour zvarlabel (WP-47 basic:PT-11)",
          [plot_for("contour", {"zvarlabel": "Z"})]),
    _case("kdensity omitanymiss (WP-47 basic:PT-11)",
          [plot_for("kdensity", {"omit": "omitanymiss", "omit_n": "10"})]),
]
#: The entries TestTheServedBuildNamesTheSavedNotes reads: _render_pair
#: builds their served app with its trial drawing (_served_build).
_TRIAL_NAMES = frozenset(c.values[0] for c in CORPUS)


def _widgets_of(doc):
    out = []
    seen = set()

    def visit(m):
        if isinstance(m, (list, tuple)):
            for x in m:
                if x is not None and not isinstance(x, (int, float, str)):
                    visit(x)
            return
        if m is None or id(m) in seen:
            return
        seen.add(id(m))
        if isinstance(m, Widget) and hasattr(m, "_dash_var"):
            out.append(m)
        for attr in ("children", "tabs", "child"):
            k = getattr(m, attr, None)
            if k is not None:
                visit(k)

    for root in doc.roots:
        visit(root)
    return out


def _fire(widget, value):
    """Set the widget and run the app's own change callbacks, the way Bokeh
    would after a browser event.  A callback reads ``widget.value``, so the
    value is set first."""
    widget.value = value
    for key in ("value", "value_throttled"):
        for cb in list(widget._callbacks.get(key, [])):
            cb("value", None, value)


def _served_after_move(spec, move):
    """Figure profiles and KPI cards of the served document after one
    widget move.  ``move`` is ``(widget type, value)``; for a Select the
    value is the LABEL of the option to pick, so the test does not depend
    on how the option's raw value is spelled."""
    doc, _ = _served(spec)
    kind, want = move
    widgets = [w for w in _widgets_of(doc) if type(w).__name__ == kind]
    assert widgets, f"no {kind} widget in the served document"
    w = widgets[0]
    if isinstance(w, Select):
        raw = [v for v, lab in w.options if lab == want]
        assert raw, f"no option labelled {want!r}: {w.options}"
        _fire(w, raw[0])
    elif kind == "MultiChoice":
        # WP-31 H2f: the values whose options carry the wanted labels.
        raw = [v for v, lab in w.options if lab in want]
        assert len(raw) == len(want), f"labels {want!r}: {w.options}"
        _fire(w, raw)
    else:
        _fire(w, want)
    figs = []
    _layout_tree(doc.roots[0], figs)
    kpis = [_kpi_card(getattr(m, "text", None)) for m in _walk_models(doc)
            if isinstance(m, Div) and _kpi_card(getattr(m, "text", ""))]
    return figs, kpis


def _walk_models(doc):
    out, seen = [], set()

    def visit(m):
        if isinstance(m, (list, tuple)):
            for x in m:
                if x is not None and not isinstance(x, (int, float, str)):
                    visit(x)
            return
        if m is None or id(m) in seen:
            return
        seen.add(id(m))
        out.append(m)
        for attr in ("children", "tabs", "child"):
            k = getattr(m, attr, None)
            if k is not None:
                visit(k)

    for root in doc.roots:
        visit(root)
    return out


def _saved_with_qualifier(spec, if_expr):
    """The saved renderer's figures and cards for ``spec`` with ``if_expr``
    added to every graph and every KPI -- the rows the widget selects."""
    q = json.loads(json.dumps(spec))
    q["build_options"]["filter"] = ""
    _build_if = {}
    for g in q["graphs"]:
        own = (g.get("if_expr") or "").strip()
        _build_if[g.get("name")] = own
        g["if_expr"] = f"({own}) & ({if_expr})" if own else if_expr
    for k in q["kpis"]:
        own = (k.get("if_expr") or "").strip()
        k["if_expr"] = f"({own}) & ({if_expr})" if own else if_expr
    # WP-47 DG-7 (D-47-02.f): a move changes no title or key, so the
    # oracle judges an emptied layer on the build's rows -- the graph's
    # own qualifier, not the move's.
    _real_mark = dr._dash_mark_empty_layers

    def _mark_on_build_rows(plots, df, masks=None, graph=None):
        if isinstance(graph, dict) and graph.get("name") in _build_if:
            graph = dict(graph, if_expr=_build_if[graph.get("name")])
        return _real_mark(plots, df, masks, graph)

    dr._dash_mark_empty_layers = _mark_on_build_rows
    try:
        r, _ = _standalone(q)
    finally:
        dr._dash_mark_empty_layers = _real_mark
    figs = []
    _layout_tree(r._last_layout_root, figs)
    return figs, [_kpi_card(d.text) for d in r.kpi_divs.values()]


def _move_widget_value(w, kind, want):
    """The raw value a move sets on *w*: a Select's and a MultiChoice's
    options are picked by their labels, as ``_served_after_move`` does."""
    if kind == "Select":
        opts = [o if isinstance(o, (list, tuple)) else (o, o)
                for o in w.options]
        raw = [v for v, lab in opts if lab == want]
        assert raw, f"no option labelled {want!r}: {w.options}"
        return raw[0]
    if kind == "MultiChoice":
        opts = [o if isinstance(o, (list, tuple)) else (o, o)
                for o in w.options]
        raw = [v for v, lab in opts if lab in want]
        assert len(raw) == len(want), f"labels {want!r}: {w.options}"
        return raw
    if kind == "RangeSlider":
        return tuple(want)
    return want


def _saved_js_after_move(spec, move):
    """Glyph profiles of the SAVED page after one widget move made by the
    page's own filter script: the standalone renderer's models, the
    widget's CustomJS run under node through ``js_runner.JsSession``
    (which writes what the script leaves in each source and view back into
    the Python models), then ``_glyph_profile`` of every figure in layout
    order (WP-31 H6, S60 D-60f)."""
    import js_runner
    r, _ = _standalone(spec)
    kind, want = move
    pairs = [(w, cb) for w, cb in zip(r.filter_widgets, r.filter_callbacks)
             if type(w).__name__ == kind]
    assert pairs, f"no {kind} widget on the saved page"
    w, cb = pairs[0]
    session = js_runner.JsSession(r.filter_callbacks)
    value = _move_widget_value(w, kind, want)
    session.set(w, list(value) if kind == "RangeSlider" else value)
    session.run(cb)
    figs = []
    _layout_tree(r._last_layout_root, figs)
    return [f["glyphs"] for f in figs]
_MOVES = [
    ("dropdown to Foreign", "foreign, type(dropdown)", ("Select", "Foreign"),
     "foreign == 1"),
    ("range to 4500-11385", "price, type(range)",
     ("RangeSlider", (4500.0, 11385.0)), "price >= 4500 & price <= 11385"),
    ("slider to 4500", "price, type(slider)", ("Slider", 4500.0),
     "price >= 4500"),
]
# WP-30 P1.23a (section 35): a date beside a number, and a fit on a date
# second axis, after a range move.
_P123A_MOVE_SPECS = [
    ("P1.23a: a date beside a number after a range move",
     [plot_for("scatter", yvar="mpg", xvar="when"),
      plot_for("scatter", yvar="mpg", xvar="weight")], None),
    ("P1.23a: a date second axis with a fit after a range move",
     [plot_for("scatter", yvar="mpg", xvar="weight"),
      plot_for("line", {"yaxis": "2"}, yvar="when", xvar="weight"),
      plot_for("lfit", {"yaxis": "2"}, yvar="when", xvar="weight")], None),
]
_MOVED_LAYERS = ["scatter", "line", "lfit", "lfitci", "histogram", "kdensity",
                 "lpoly", "rarea", "pcspike", "function", "connected",
                 "pcarrow", "pcbarrow",
                 # WP-29 P0.9: lpolyci's analytic band refits after a move.
                 "lpolyci"]
# bar and rbar widths hold through a move (WP-30 P1.17a); the other eight
# agreed already and are guards.  lfit and qfit refit in both modes (WP-31
# F1a), lowess (F1c), lfitci and qfitci (F1b), lpoly (F1d); the others
# agree through the cue.
_MOVED_LAYERS += ["bar", "rbar", "lowess", "qfit", "fpfit", "mband",
                  "mspline", "lpolyci", "qfitci", "fpfitci"]
# WP-31 B1: rpcap and rpspike, the range and its marker, after a move.
_MOVED_LAYERS += ["rpcap", "rpspike"]
#: WP-31 H2f: a MultiChoice set to two values, chosen by their labels.
_MULTI_MOVE = ("multi to 3 4", "rep, type(multi)", ("MultiChoice", ["3", "4"]),
               "rep == 3 | rep == 4")
#: WP-29 P0.18: moves that leave 2 and 1 rows of _DF.
_EMPTYING_MOVES = [
    ("slider to 10000", "price, type(slider)", ("Slider", 10000.0),
     "price >= 10000"),
    ("slider to 11385", "price, type(slider)", ("Slider", 11385.0),
     "price >= 11385"),
]
#: WP-29 P0.18: every layer a move can leave with no drawable rows.
_EMPTIED_LAYERS = ["lowess", "lfit", "qfit", "fpfit", "lpoly", "kdensity",
                   "mband", "mspline", "histogram", "bar", "rbar", "rarea",
                   "rspike"]


def _move_case(name, move, plots=None, go=None, graphs=None, kpis=None,
               if_expr="", bo=None):
    _, filt, action, oracle = move
    bo = dict(bo or {}, filter=filt)
    spec = _spec(plots, bo, go, graphs, kpis, if_expr)
    return pytest.param(name, spec, action, oracle, id=name)
_P123A_MOVES = [_move_case(n, _MOVES[1], p, go, bo=_P123A_W)
                for n, p, go in _P123A_MOVE_SPECS]


def _own(name, move, plots, truth, go=None, graphs=None, if_expr="",
         labels=None, fit=None, parity=True):
    return {"name": name, "move": move, "plots": plots, "go": go,
            "graphs": graphs, "if_expr": if_expr, "truth": truth,
            "labels": labels, "fit": fit, "parity": parity}
#: A layer's OWN if()/in() in an UNLINKED graph, after a filter move.  The
#: served recompute wrote every row the move kept for the graph into each
#: layer's source, so the layer's qualifier was lost at the first move:
#: measured 24sep2026 on sysuse auto, `(scatter mpg weight in 40/60) (lfit
#: mpg weight in 40/60)' with the dropdown on Foreign drew all 22 foreign
#: cars where Stata's `count if foreign == 1 in 40/60' and the saved page
#: give 8 (the lfit, redrawn, was already right).  And a column the layer
#: derives -- the marker-label text -- was read at the row label as a
#: position, so under any qualifier the labels named other rows and the
#: column came out shorter than the rest.
#:
#: ``truth`` is ``{figure: {glyph: observations}}``: the observations Stata
#: selects, measured with the console binary on _DF's ten observations
#: (24sep2026, `count if ... in ...' and `list obs weight if ... in ...',
#: quoted per entry).  ``labels`` are the texts Stata writes at them (rep,
#: in data order); ``fit`` is ``(figure, glyph, x ends, y ends)`` from
#: `regress mpg weight' on those rows.  An entry with ``parity`` is also in
#: MOVE_CORPUS, compared whole with the saved renderer.
_OWN_QUALIFIER_MOVES = [
    # count if foreign == 1 in 3/8: 3, observations 4, 6 and 8; regress
    # mpg weight on them: 29.8918 at weight 1800, 18.9792 at 3100.
    _own("a scatter and an lfit, each with its own in, dropdown", _MOVES[0],
         [plot_for("scatter", in_expr="3/8"), plot_for("lfit", in_expr="3/8")],
         {0: {0: [4, 6, 8]}},
         fit=(0, 1, (1800.0, 3100.0), (29.8918, 18.9792))),
    # count if mpg > 18 & price >= 4500 & price <= 11385: 4 (4, 5, 8, 10).
    _own("a scatter with its own if, range", _MOVES[1],
         [plot_for("scatter", if_expr="mpg > 18")], {0: {0: [4, 5, 8, 10]}}),
    # count if mpg > 18 & price >= 4500 in 2/9: 3 (4, 5, 8).
    _own("a scatter with its own if and in, slider", _MOVES[2],
         [plot_for("scatter", if_expr="mpg > 18", in_expr="2/9")],
         {0: {0: [4, 5, 8]}}),
    # The graph's `if mpg > 18' and a range: count if mpg > 18 & price >=
    # 4500 & price <= 11385 in 3/8: 3 (4, 5, 8); without the in: 4.
    _own("a scatter with its own in beside a plain one, under the graph's "
         "if, range", _MOVES[1],
         [plot_for("scatter", in_expr="3/8"), plot_for("scatter")],
         {0: {0: [4, 5, 8], 1: [4, 5, 8, 10]}}, if_expr="mpg > 18"),
    # The graph's `in 2/9': count if foreign == 1 & mpg > 20 in 2/9: 2
    # (4, 8).
    _own("a scatter with its own if, under the graph's in, dropdown",
         _MOVES[0], None, {0: {0: [4, 8]}},
         graphs=[("g1", [plot_for("scatter", if_expr="mpg > 20")], None,
                  {"in_expr": "2/9"})]),
    # by(foreign): count if foreign == 0 & price >= 4500 & price <= 11385
    # in 3/8: 2 (5, 7); foreign == 1: 2 (4, 8).
    _own("a scatter with its own in, under by(), range", _MOVES[1],
         [plot_for("scatter", in_expr="3/8")],
         {0: {0: [5, 7]}, 1: {0: [4, 8]}}, go={"by": "foreign"}),
    # by(rep), every group kept by the move: count if foreign == 1 & mpg >
    # 18 & rep == 3: 1 (6); rep == 4: 2 (8, 10); rep == 5: 1 (4).
    _own("a scatter with its own if, under by(), dropdown", _MOVES[0],
         [plot_for("scatter", if_expr="mpg > 18")],
         {0: {0: [6]}, 1: {0: [8, 10]}, 2: {0: [4]}}, go={"by": "rep"}),
    # The graph's `if mpg > 18', labelled: list obs weight rep if mpg > 18
    # & price >= 4500 & price <= 11385 gives 4, 5, 8, 10 with rep 5, 4, 4,
    # 4.  The labels were read at the row label as a position: served
    # '4', '3' beside four markers, the column two long where the rest
    # are four.
    _own("a labelled scatter under the graph's if, range", _MOVES[1],
         [plot_for("scatter", {"mlabel": "rep"})], {0: {0: [4, 5, 8, 10]}},
         if_expr="mpg > 18", labels=["5", "4", "4", "4"]),
    # Its own if on a range layer: count if mpg > 18 & price >= 4500 &
    # price <= 11385: 4 (4, 5, 8, 10).
    _own("an rspike with its own if, range", _MOVES[1],
         [plot_for("rspike", if_expr="mpg > 18")], {0: {0: [4, 5, 8, 10]}}),
    # count if foreign == 1 in 3/8: 3 (4, 6, 8).
    # Its glyph 0 is its rows of dots, 1 its markers (WP-31 B5b).
    _own("a dot plot with its own in, dropdown", _MOVES[0],
         [plot_for("dot", in_expr="3/8")], {0: {1: [4, 6, 8]}}),
    # Labelled, with its own in: list obs weight rep if foreign == 1 in
    # 3/8 gives 4, 6, 8 with rep 5, 3, 4.  Compared whole with the saved
    # page since WP-27: its labels are drawn from the layer's own rows,
    # where they labelled every row of the graph's source -- ten labels
    # beside six markers before any move.
    _own("a labelled scatter with its own in, dropdown", _MOVES[0],
         [plot_for("scatter", {"mlabel": "rep"}, in_expr="3/8")],
         {0: {0: [4, 6, 8]}}, labels=["5", "3", "4"]),
    # The connected layers, in since WP-27: the saved page applied the
    # layer's view by position to a copy sorted by x, so `in 3/8' drew
    # the wrong observations (BUGS.md, 24sep2026).  count if foreign == 1
    # in 3/8: 3 (4, 6, 8); count if mpg > 18 & price >= 4500 & price <=
    # 11385: 4 (4, 5, 8, 10) -- the counts measured for the scatter
    # entries above, the same rows.
    _own("a line with its own in, dropdown", _MOVES[0],
         [plot_for("line", in_expr="3/8")], {0: {0: [4, 6, 8]}}),
    _own("a tsline with its own if, range", _MOVES[1],
         [plot_for("tsline", if_expr="mpg > 18")], {0: {0: [4, 5, 8, 10]}}),
    _own("a connected plot with its own in, dropdown", _MOVES[0],
         [plot_for("connected", in_expr="3/8")],
         {0: {0: [4, 6, 8], 1: [4, 6, 8]}}),
    _own("a labelled connected plot with its own if, range", _MOVES[1],
         [plot_for("connected", {"mlabel": "rep"}, if_expr="mpg > 18")],
         {0: {0: [4, 5, 8, 10], 1: [4, 5, 8, 10]}},
         labels=["5", "4", "4", "4"]),
    # rconnected's four glyphs: each end's line and its markers.
    _own("an rconnected with its own in, dropdown", _MOVES[0],
         [plot_for("rconnected", in_expr="3/8")],
         {0: {0: [4, 6, 8], 1: [4, 6, 8], 2: [4, 6, 8], 3: [4, 6, 8]}}),
]
MOVE_CORPUS = [
    # WP-30 P1.6: the folded time-axis keys after a range move.
    _move_case("tsline time-axis options folded, range (WP-30 P1.6)",
               _MOVES[1], [plot_for("line", yvar="mpg", xvar="when")],
               {"xlabel": "15341 15344 15347", "xline": "15345"},
               bo={"formats": {"when": "%td"}}),
    # Flipped (WP-29 P0.11): a literal layer reads no row, so its filter
    # reaches none unless a card it recomputes does; an unqualified
    # filter-mode card keeps the widget's reach every row.
    *[_move_case(f"{t}, {m[0]}", m, [plot_for(t)],
                 kpis=([_kpi()] if t in dr._DASH_LITERAL_TYPES else None))
      for t in _MOVED_LAYERS for m in _MOVES],
    # An arrow's heads follow its shafts, with the layer's own in (BUGS.md,
    # 24sep2026: the heads were one fixed annotation per row).
    *[_move_case(f"{t} with its own in, {_MOVES[0][0]}", _MOVES[0],
                 [plot_for(t, in_expr="3/8")]) for t in ("pcarrow", "pcbarrow")],
    # WP-31 C1: arrowheads -- the head size column follows the rows.
    _move_case("pcarrow msize(large), dropdown to Foreign (WP-31 C1)",
               _MOVES[0], [plot_for("pcarrow", {"msize": "large"})]),
    # WP-31 C8a: the colour column follows the rows a move keeps.
    _move_case("bar colorvar after a move (WP-31 C8a)", _MOVES[0],
               [plot_for("bar", {"colorvar": "rep"})]),
    _move_case("pcarrow colorvar after a move (WP-31 C8a)", _MOVES[0],
               [plot_for("pcarrow", {"colorvar": "rep",
                                     "colordiscrete": "colordiscrete"})]),
    _move_case("line with marker labels, dropdown", _MOVES[0],
               [plot_for("line", {"mlabel": "rep"})]),
    # twoway draws no marker label on a line (test_marker_label_parity.py),
    # so the entry above compares no label with no label; this one draws
    # them, and test_same_labels_after_the_move asks that it does.
    _move_case("scatter with marker labels, dropdown", _MOVES[0],
               [plot_for("scatter", {"mlabel": "rep"})]),
    # by(rep), not by(foreign): a panel whose group the move empties stays
    # on the served page as an empty panel, and the saved renderer given
    # the qualifier never builds it -- so the groups must all survive.
    _move_case("scatter under by(), dropdown", _MOVES[0], [_sc()],
               {"by": "rep"}),
    _move_case("lfit under by(), range", _MOVES[1], [plot_for("lfit")],
               {"by": "foreign"}),
    # WP-30 P1.15c: the shared chrome holds after a move.
    _move_case("WP-30 P1.15c: two layers under by(), range", _MOVES[1],
               [_sc(), plot_for("lfit")], {"by": "foreign"}),
    _move_case("a KPI, dropdown", _MOVES[0], [_sc()], kpis=[_kpi()]),
    _move_case("weighted kpi, dropdown to Foreign", _MOVES[0],
               [plot_for("scatter")],
               kpis=[_kpi(stat="sd", var="mpg", weight="fweight",
                          wexp="weight")]),
    _move_case("a KPI with its own if, range", _MOVES[1], [_sc()],
               kpis=[_kpi(if_expr="foreign == 0")]),
    # Linked: this entry named a linked pair and set no link(), so it
    # compared two unlinked graphs.
    _move_case("a linked pair, dropdown", _MOVES[0],
               graphs=[("g1", [_sc()]), ("g2", [plot_for("lfit")])],
               bo={"link": "g1 g2"}),
    _move_case("a graph with its own if, range", _MOVES[1], [_sc()],
               if_expr="foreign == 0"),
    # A linked graph drawn through a view -- a by() panel, or a graph with
    # its own if/in -- shows the rows it owns that the move keeps.  The
    # served recompute wrote each linked graph's rows into the ONE shared
    # source in turn, so the last one written decided what every linked
    # graph showed, and it never rebuilt a view (measured 23sep2026).
    # Each graph drawn through a view is the one the recompute reached last.
    _move_case("a linked by() graph beside a plain one, range", _MOVES[1],
               graphs=[("g1", [_sc()], {"by": "foreign"}), ("g2", [_sc()])],
               bo={"link": "g1 g2"}),
    _move_case("a linked graph with its own if, registered last, dropdown",
               _MOVES[0],
               graphs=[("g2", [_sc()]),
                       ("g1", [_sc()], None, {"if_expr": "price > 4500"})],
               bo={"link": "g1 g2"}),
    _move_case("a linked graph with its own in, registered last, slider",
               _MOVES[2],
               graphs=[("g2", [_sc()]),
                       ("g1", [_sc()], None, {"in_expr": "3/8"})],
               bo={"link": "g1 g2"}),
    _move_case("a linked qualified by() graph, range", _MOVES[1],
               graphs=[("g1", [_sc()], {"by": "foreign"},
                        {"if_expr": "price > 4500"}), ("g2", [_sc()])],
               bo={"link": "g1 g2"}),
    # A layer's OWN if()/in() in an unlinked graph, after a move: the entries
    # of _OWN_QUALIFIER_MOVES, where Stata's rows are written down.
    *[_move_case(e["name"], e["move"], e["plots"], e["go"],
                 graphs=e["graphs"], if_expr=e["if_expr"])
      for e in _OWN_QUALIFIER_MOVES if e["parity"]],
    # A function layer's stored points are fixed by Stata: a move leaves
    # them where they are, in both modes (WP-29 P0.6).
    _move_case("function with stored points, dropdown", _MOVES[0],
               [_sc(), plot_for("function", {"range": "0 2", "n": "3"},
                                expr="2^3^x",
                                points={"x0": 0, "dx": 1,
                                        "y": [1, 8, 64]})]),
    # WP-29 P0.15: a layer's own if inside a linked by() panel, or inside a
    # linked graph with its own if.  The served app recomputes each layer
    # from its own frame (guards; the saved page is
    # test_saved_filter_layers.py's).
    _move_case("a layer's own if under a linked by(), range", _MOVES[1],
               graphs=[("g1", [_sc(), plot_for("scatter",
                                               if_expr="price > 4500")],
                        {"by": "foreign"}), ("g2", [_sc()])],
               bo={"link": "g1 g2"}),
    _move_case("a layer's own if in a linked graph with its own if, range",
               _MOVES[1],
               graphs=[("g1", [_sc(), plot_for("scatter",
                                               if_expr="price > 4500")],
                        None, {"if_expr": "foreign == 1"}),
                       ("g2", [_sc()])],
               bo={"link": "g1 g2"}),
    # WP-29 P0.2: the panels keep one shared scale after a move.
    _move_case("by(foreign) shared scale, price slider", _MOVES[1], [_sc()],
               go={"by": "foreign"}),
    # WP-29 P0.5: the routed options stay on the second axis after a move.
    _move_case("yaxis(2) with axis(2) options, dropdown", _MOVES[0],
               [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price")],
               go={"ylabel": "5000 10000, axis(2)", "yscale": "log axis(2)",
                   "yline": "6000, axis(2)", "ytick": "7500, axis(2)"}),
    # WP-29 P0.7: the served recompute derives Stata's default bandwidth
    # from the rows the move keeps.
    _move_case("lpoly biweight degree 2, dropdown", _MOVES[0],
               [plot_for("lpoly", {"kernel": "biweight", "degree": "2"})]),
    # WP-29 P0.18: a served bar's width holds through a move (WP-30 P1.17a).
    _move_case("bar under by(rep), dropdown", _MOVES[0], [plot_for("bar")],
               {"by": "rep"}),
    _move_case("rbar under by(foreign), range", _MOVES[1],
               [plot_for("rbar")], {"by": "foreign"}),
    _move_case("a linked pair with a bar, dropdown", _MOVES[0],
               graphs=[("g1", [_sc()]), ("g2", [plot_for("bar")])],
               bo={"link": "g1 g2"}),
    # WP-29 P0.18: a layer a move leaves with 2, 1 or 0 rows keeps its style.
    *[_move_case(f"{t} emptied, {m[0]}", m, [plot_for(t)])
      for t in _EMPTIED_LAYERS for m in _EMPTYING_MOVES],
    # lpoly is left out: on _DF's five domestic rows it draws nothing
    # before the move as well, so the move changes nothing to compare.
    *[_move_case(f"{t} with its own if emptied, slider to 10000",
                 _EMPTYING_MOVES[0],
                 [plot_for(t, if_expr="foreign == 0")])
      for t in _EMPTIED_LAYERS if t != "lpoly"],
    # WP-29 P0.11: restricted pages after a move.
    _move_case("two layers with their own qualifiers (embed rows)", _MOVES[1],
               [plot_for("scatter", if_expr="price > 4500"),
                plot_for("scatter", in_expr="1/3")]),
    _move_case("a linked pair with graph qualifiers (embed rows)", _MOVES[1],
               bo={"link": "g1 g2"},
               graphs=[("g1", [_sc()], None, {"if_expr": "foreign == 1",
                                              "in_expr": ""}),
                       ("g2", [_sc()], None, {"if_expr": "price > 10000",
                                              "in_expr": ""})]),
    # WP-30 P1.25a: StataCorp's six internal schemes, one for the six
    _move_case("scatter with yline under stgcolor_mv, dropdown", _MOVES[0],
               [_sc()], {"yline": "20"}, bo={"scheme": "stgcolor_mv"}),
    # WP-30 P1.1a: one options object per expanded series
    _move_case("stylelist series, dropdown", _MOVES[0],
               [plot_for("scatter", {"mcolor": "red", "msymbol": "O"},
                         yvar="mpg"),
                plot_for("scatter", {"mcolor": "blue", "msymbol": "T"},
                         yvar="price")]),
    # WP-30 P1.12b: Stata line widths
    _move_case("line, lwidth(*2), dropdown", _MOVES[0],
               [plot_for("line", {"lwidth": "*2"})]),
    # WP-30 P1.17a: bar widths and range caps
    _move_case("rcap msize(large), dropdown", _MOVES[0],
               [plot_for("rcap", {"msize": "large"})]),
    _move_case("bar on a %tm x, range", _MOVES[1],
               [plot_for("bar", xvar="when")],
               bo={"formats": {"when": "%tm"}}),
    # WP-30 P1.2a: scheme chrome -- economist's chrome after a move.
    _move_case("scheme chrome: economist, dropdown", _MOVES[0], [_sc()],
               {"title": "T", "note": "N", "caption": "C"},
               bo={"scheme": "economist"}),
    # WP-30 P1.23b: colour-key text and computed tooltips
    # colorcuts(), not the manifest's colorlevels(): the standalone side
    # of a move is rebuilt on the moved rows, whose levels differ by
    # design (the served key keeps the build's levels, as before).
    _move_case("colorvar() colorcuts(), dropdown", _MOVES[0],
               [_sc(colorvar="price", colorcuts="5000 9000")]),
    # WP-30 P1.1b: per-series value lists
    _move_case("value lists, labels, dropdown", _MOVES[0],
               [plot_for("scatter", {"mlabel": "rep"}, yvar="mpg"),
                plot_for("scatter", {"mlabel": "foreign"}, yvar="price")]),
    _move_case("value lists, bars, range", _MOVES[1],
               [plot_for("bar", {"base": "10", "barwidth": "0.4"}, yvar="mpg",
                         xvar="rep"),
                plot_for("bar", {"base": "20", "barwidth": "0.8"}, yvar="price",
                         xvar="rep")]),
    # WP-30 P1.3a: natscale ticks and twoway's margin, after a move
    _move_case("default axes after a range move", _MOVES[1],
               [plot_for("scatter"), plot_for("lfit")]),
    _move_case("y2 after a dropdown move", _MOVES[0],
               [plot_for("scatter"), plot_for("scatter", {"yaxis": "2"},
                                              yvar="price")]),
    # WP-30 P1.17b: twoway's default base, after a move
    _move_case("bar with 0 below the data, dropdown", _MOVES[0],
               [plot_for("bar")]),
    _move_case("area under by(), range", _MOVES[1], [plot_for("area")],
               {"by": "foreign"}),
    # WP-30 P1.18a: the axis look holds after a move
    _move_case("axis look after a move, dropdown", _MOVES[0],
               [plot_for("scatter")],
               {"ylabel": ", noticks labcolor(red) angle(rvertical)",
                "yscale": "noline alt"}),
    # WP-30 P1.25b: scheme lookup and each graph's own scheme
    _move_case("two graphs, two schemes, dropdown", _MOVES[0],
               graphs=[("g1", [_sc()], {"scheme": "s1mono"}),
                       ("g2", [_sc()], {"scheme": "s1rcolor"})]),
    # WP-30 P1.13b: a bare *# and %# hold after a move.
    _move_case("bare intensity after a move, dropdown", _MOVES[0],
               [_sc(mcolor="*.5"), plot_for("bar", {"fcolor": "*.7"})],
               {"title": "T, color(*.5)", "xline": "3000, lcolor(%50)"}),
    # WP-30 P1.23a (section 35): date positions on every axis.
    *_P123A_MOVES,
    # WP-30 P1.8b: recast().
    _move_case("lfit recast scatter, dropdown (WP-30 P1.8b)", _MOVES[0],
               [plot_for("lfit", {"recast": "scatter"})]),
    # WP-30 P1.20b: plot-region margin and inner box
    _move_case("margin and box after a range move (WP-30 P1.20b)", _MOVES[1],
               [_sc()], {"plotregion": "margin(l+10) ifcolor(red)",
                         "by": "foreign"}),
    # WP-30 P1.21b: an unextended line follows the axis.
    _move_case("noextend after a dropdown move (WP-30 P1.21b)", _MOVES[0],
               [_sc()], {"xline": "3000, noextend"}),
    # WP-30 P1.18b: an added date holds after a move.
    _move_case("xlabel(15345, add) on a date axis, range (WP-30 P1.18b)",
               _MOVES[1], [plot_for("line", yvar="mpg", xvar="when")],
               {"xlabel": "15345, add"}, bo=_P123A_W),
    # WP-31 C2/B5a
    _move_case("rbar mwidth, dropdown to Foreign", _MOVES[0],
               [plot_for("rbar", {"mwidth": "mwidth"})]),
    # WP-31 C5
    _move_case("bar baroffset after a move", _MOVES[0],
               [plot_for("bar", {"baroffset": ".5"})]),
    # WP-32
    _move_case("rbar baroffset after a move", _MOVES[0],
               [plot_for("rbar", {"baroffset": ".5"})]),
    _move_case("histogram mwidth after a move", _MOVES[0],
               [plot_for("histogram", {"mwidth": "mwidth"})]),
    _move_case("scatter sort after a move", _MOVES[0],
               [plot_for("scatter", {"sort": "sort"})]),
    _move_case("contour outlines after a move", _MOVES[0],
               [plot_for("contour", {"outlines": "outlines"})]),
    _move_case("contour alpattern after a move", _MOVES[0],
               [plot_for("contour", {"alpattern": "dash"})]),
    _move_case("rbar mwidth baroffset after a move", _MOVES[0],
               [plot_for("rbar", {"mwidth": "mwidth", "baroffset": "1"})]),
    _move_case("histogram horizontal mwidth after a move", _MOVES[0],
               [plot_for("histogram", {"mwidth": "mwidth",
                                       "horizontal": "horizontal"})]),
    _move_case("rcap sort after a move", _MOVES[0],
               [plot_for("rcap", {"sort": "sort"})]),
    # WP-31 C10b: the tied axes follow the move together.
    _move_case("line yaxis(1 2), dropdown to Foreign (WP-31 C10b)",
               _MOVES[0], [plot_for("line", {"yaxis": "1 2"}),
                           plot_for("line", {"yaxis": "2"}, yvar="price")]),
    # WP-31 F1a: lfit and qfit refit on the saved page
    _move_case("lfit, dropdown", _MOVES[0], [_sc(), plot_for("lfit")]),
    _move_case("qfit, range", _MOVES[1], [_sc(), plot_for("qfit")]),
    _move_case("lfit [aw=weight], slider", _MOVES[2],
               [plot_for("lfit", {"weight": "aweight", "wexp": "weight"})]),
    _move_case("lfit on a date x, range", _MOVES[1],
               [plot_for("lfit", yvar="mpg", xvar="when")]),
    _move_case("qfit with range(1500 5500) n(7), dropdown", _MOVES[0],
               [plot_for("qfit", {"range": "1500 5500", "n": "7"})]),
    # WP-31 F1c: lowess re-smooths on the saved page
    _move_case("lowess, dropdown", _MOVES[0], [_sc(), plot_for("lowess")]),
    _move_case("lowess bwidth(.4) mean, range", _MOVES[1],
               [plot_for("lowess", {"bwidth": ".4", "mean": "mean"})]),
    _move_case("lowess noweight adjust, slider", _MOVES[2],
               [plot_for("lowess", {"noweight": "noweight",
                                    "adjust": "adjust"})]),
    _move_case("lowess logit on a 0/1 y, dropdown", _MOVES[0],
               [plot_for("lowess", {"logit": "logit"}, yvar="foreign",
                         xvar="weight")]),
    # WP-31 F1b: lfitci and qfitci refit on the saved page (the 5-minute
    # %tc case of D-13.c is test_js_fit_refit.py::TestCiBranch::
    # test_nearly_collinear_design: _DF has no %tc column).
    _move_case("lfitci, dropdown", _MOVES[0], [_sc(), plot_for("lfitci")]),
    _move_case("qfitci level(90), range", _MOVES[1],
               [_sc(), plot_for("qfitci", {"level": "90"})]),
    _move_case("lfitci stdf, slider", _MOVES[2],
               [plot_for("lfitci", {"stdf": "stdf"})]),
    _move_case("lfitci [fw=rep], dropdown", _MOVES[0],
               [plot_for("lfitci", {"weight": "fweight", "wexp": "rep"})]),

    # WP-31 F1d: lpoly refits on the saved page
    _move_case("lpoly, dropdown", _MOVES[0], [_sc(), plot_for("lpoly")]),
    _move_case("lpoly degree(1) bwidth(400) n(20), range", _MOVES[1],
               [plot_for("lpoly", {"degree": "1", "bwidth": "400",
                                   "n": "20"})]),
    _move_case("lpoly biweight degree(3) [aw=weight], slider", _MOVES[2],
               [plot_for("lpoly", {"kernel": "biweight", "degree": "3",
                                   "weight": "aweight", "wexp": "weight"})]),
    _move_case("lpoly gaussian [fw=rep], dropdown", _MOVES[0],
               [plot_for("lpoly", {"kernel": "gaussian", "weight": "fweight",
                                   "wexp": "rep"})]),
    # WP-31 F1e: lpolyci refits on the saved page
    _move_case("lpolyci, dropdown", _MOVES[0], [_sc(), plot_for("lpolyci")]),
    _move_case("lpolyci degree(1) bwidth(400) pwidth(600) level(90), range",
               _MOVES[1],
               [plot_for("lpolyci", {"degree": "1", "bwidth": "400",
                                     "pwidth": "600", "level": "90"})]),
    _move_case("lpolyci var(4) [aw=weight], slider", _MOVES[2],
               [plot_for("lpolyci", {"lpvar": "4", "weight": "aweight",
                                     "wexp": "weight"})]),
    _move_case("lpolyci cosine [fw=rep], dropdown", _MOVES[0],
               [plot_for("lpolyci", {"kernel": "cosine", "weight": "fweight",
                                     "wexp": "rep"})]),

    # WP-31 S09 (C10c): three y axes after a move (S35 extends the
    # profile to their ranges).
    _move_case("three y axes, dropdown to Foreign (WP-31 C10c)",
               _MOVES[0], [_sc(),
                           plot_for("scatter", {"yaxis": "2"}, yvar="price"),
                           plot_for("line", {"yaxis": "3"}, yvar="rep")]),
    # WP-31 S11 (C4): a layer drawn from Stata's points keeps them after a
    # move in both modes (D3).
    _move_case("lfit with points after a move (WP-31 C4)", _MOVES[0],
               [_sc(), plot_for("lfit", {"estopts": "noconstant", "points": {
                   "x": [2000.0, 3000.0, 4000.0], "y": [11.0, 21.0, 31.0],
                   "nobs": 10}})]),
    # WP-31 B5b: the served rows follow the re-finished axis.
    _move_case("dot rows after a move (WP-31 B5b)", _MOVES[0],
               [plot_for("dot")]),
    # WP-31 C9: weighted markers
    _move_case("scatter aweight after a move (WP-31 C9)", _MOVES[0],
               [plot_for("scatter", {"weight": "aweight", "wexp": "price"})]),
    _move_case("rscatter aweight after a move (WP-31 C9)", _MOVES[1],
               [plot_for("rscatter", {"weight": "aweight", "wexp": "price"})]),
    # WP-31 F1f: mband and mspline recompute on the saved page
    _move_case("mband, dropdown", _MOVES[0], [_sc(), plot_for("mband")]),
    _move_case("mspline bands(5) n(4), range", _MOVES[1],
               [plot_for("mspline", {"bands": "5", "n": "4"})]),
    _move_case("mband bands(20) [aw=weight] (inert), slider", _MOVES[2],
               [plot_for("mband", {"bands": "20", "weight": "aweight",
                                   "wexp": "weight"})]),
    _move_case("mspline on a date x, dropdown", _MOVES[0],
               [plot_for("mspline", yvar="mpg", xvar="when")]),
    # WP-31 F1g: fpfit and fpfitci refit on the saved page (_DF has no x
    # with values at or below 0: test_js_fit_refit.py::TestFpBranch::
    # test_shifted_x covers fracpoly's shift).
    _move_case("fpfit, dropdown", _MOVES[0], [_sc(), plot_for("fpfit")]),
    _move_case("fpfitci level(90), range", _MOVES[1],
               [_sc(), plot_for("fpfitci", {"level": "90"})]),
    _move_case("fpfit [aw=weight] (plot grid rule), slider", _MOVES[2],
               [plot_for("fpfit", {"weight": "aweight", "wexp": "weight"})]),
    _move_case("fpfitci [fw=rep], dropdown", _MOVES[0],
               [plot_for("fpfitci", {"weight": "fweight", "wexp": "rep"})]),

    # WP-31 D1 (section 24): minor ticks and labels
    _move_case("xmtick(##5) after a dropdown move (WP-31 D1)", _MOVES[0],
               [plot_for("scatter")],
               go={"xlabel": "0(1000)5000", "xmtick": "##5",
                   "xmlabel": "1500 2500"}),
    # WP-31 D2 (section 27): edge titles
    _move_case("t1title after a dropdown move (WP-31 D2)", _MOVES[0],
               [plot_for("scatter")],
               go={"t1title": '"T1"', "b2title": '"B2"'}),
    # WP-31 B4c: the served contour and contourline after a move are the
    # qualified build's (the saved page's refit is test_contour_js.py's).
    _move_case("contour, dropdown to Foreign", _MOVES[0],
               [plot_for("contour", {"ccuts": "4000 6000 8000"})]),
    _move_case("contourline, dropdown to Foreign", _MOVES[0],
               [plot_for("contourline", {"ccuts": "4000 6000 8000"})]),
    # WP-42 LT-22: contourline's level legend keyed for the kept rows (the
    # saved page's legend: test_contour_key_moves.py and its Chrome check).
    _move_case("LT-22 contourline colorlines, dropdown to Foreign", _MOVES[0],
               [plot_for("contourline", {"colorlines": "colorlines"})]),

    # WP-31 D3 (section 30): textbox placement
    _move_case("ring(0) note after a dropdown move (WP-31 D3)", _MOVES[0],
               [plot_for("scatter")], go={"note": '"N", ring(0) position(1)'}),

    # WP-31 D4/C13 (section 31): legend geometry
    _move_case("legend(ring(0) holes(2)) after a dropdown move (WP-31 D4)",
               _MOVES[0], [plot_for("scatter"), plot_for("line")],
               go={"legend": "ring(0) holes(2)"}),
    _move_case("legend(holes(1) cols(1)) with an lfit after a dropdown "
               "move (WP-43 LT-17)", _MOVES[0],
               [plot_for("scatter"), plot_for("lfit"),
                plot_for("scatter", yvar="price")],
               go={"legend": "holes(1) cols(1)"}),
    _move_case("legend(box margin(small)) with an lfit after a dropdown "
               "move (WP-43 LT-3)", _MOVES[0],
               [plot_for("scatter"), plot_for("lfit"),
                plot_for("scatter", yvar="price")],
               go={"legend": "box margin(small)"}),

    # WP-31 D5/E11 (section 32): sizing
    _move_case("scale(1.5) after a dropdown move (WP-31 D5)", _MOVES[0],
               [plot_for("scatter")], go={"scale": "1.5"}),

    # WP-31 D6 (section 33): the twin label axis survives a move.
    _move_case("ylabel2 alternate, dropdown (WP-31 D6b)", _MOVES[0],
               [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price")],
               go={"ylabel2": ", alternate"}),
    _move_case("ylabel alternate, dropdown (WP-31 D6)", _MOVES[0],
               [plot_for("scatter")], go={"ylabel": ", alternate"}),

    # WP-31 C15 (section 34): bar labels at 12 after a move
    _move_case("bar with mlabel, dropdown (WP-31 C15)", _MOVES[0],
               [plot_for("bar", {"mlabel": "rep"})]),

    # WP-31 D9 (section 35): the extra ranges after a move (H6).
    _move_case("yaxis(2) line, range (WP-31 D9)", _MOVES[1],
               [_sc(), plot_for("line", {"yaxis": "2"}, yvar="price")]),
    # A range move: the dropdown at Foreign empties a panel, S36's.
    _move_case("by(foreign) yaxis(2), range (WP-31 D9)", _MOVES[1],
               [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price")],
               go={"by": "foreign"}),
    _move_case("yaxis(2) and yaxis(3), dropdown (WP-31 D9)", _MOVES[0],
               [_sc(), plot_for("scatter", {"yaxis": "2"}, yvar="price"),
                plot_for("line", {"yaxis": "3"}, yvar="foreign")]),

    # WP-31 D12: reference lines beyond the frame (the zoom callback is
    # on the line's range in both documents after the move).
    _move_case("yline noextend, range move then zoom (WP-31 D12)",
               _MOVES[1], [_sc()], go={"yline": "25, noextend"}),

    # WP-31 E1: the vertical bar and the dot keep their turn and size
    # after a move.
    _move_case("msymbol(pipe) msangle(30), dropdown (WP-31 E1)", _MOVES[0],
               [_sc(msymbol="pipe", msangle="30"), _sc(msymbol="p")]),

    # WP-31 E8: rarea's outline Lines follow the move with the fill.
    _move_case("rarea, dropdown to Foreign (WP-31 E8)", _MOVES[0],
               [plot_for("rarea", {"sort": "1"})]),
    # WP-37 DG-5: under cmissing(n) each outline Line breaks where the
    # fill does, after the move too: mpg missing in row 1 (a Domestic
    # car), so the kept Domestic rows are a lone point and a run.
    _move_case("DG-5: rarea cmissing(n) outline, dropdown move",
               ("dropdown to Domestic", "foreign, type(dropdown)",
                ("Select", "Domestic"), "foreign == 0"),
               [plot_for("rarea", {"sort": "sort", "cmissing": "n"})],
               bo={"_parity_frame": "missing_first_y"}),
    # WP-31 C16: a recast histogram and kdensity are recounted.
    _move_case("histogram recast(line), dropdown to Foreign (WP-31 C16)",
               _MOVES[0], [plot_for("histogram", {"recast": "line"})]),
    _move_case("kdensity recast(area), range (WP-31 C16)", _MOVES[1],
               [plot_for("kdensity", {"recast": "area",
                                      "range": "10 45"})]),
    # WP-31 H2t: a table graph's figure follows the move alike.
    _move_case("scatter table, dropdown to Foreign", _MOVES[0],
               [plot_for("scatter")], go={"table": "rows(20)"}),
    # WP-31 H2f: a multi-select set to two values.  The "(missing)" move
    # has no case here: _DF holds no missing value, and the masks' missing
    # rule is held by test_filter_widgets_ext.py in node and pandas.
    _move_case("multi to 3 and 4 (WP-31 H2f)", _MULTI_MOVE,
               [plot_for("scatter")]),
    # WP-31 H2l: a move writes each link group's own source.
    _move_case("two link groups, dropdown to Foreign", _MOVES[0],
               graphs=[("g1", [_sc()]), ("g2", [_sc()]), ("g3", [_sc()]),
                       ("g4", [_sc()])],
               bo={"link": "g1 g2 || g3 g4"}),
    # WP-34 AX-4: the rebinned bars keep their midpoint ticks.
    _move_case("histogram mid ticks after a range move", _MOVES[1],
               [plot_for("histogram")]),
]
#: WP-31 H6 (S60 D-60f): a slider move with a layer on the second y axis,
#: so the second axis's range after the move is compared (GAPS3 D9 was
#: fixed by S35).  Kept out of _MOVES, which every layer type is crossed
#: with, so it adds one entry rather than one per type.
_SLIDER_Y2_MOVE = ("slider on yaxis(2) to 4500", "price, type(slider)",
                   ("Slider", 4500.0), "price >= 4500")
MOVE_CORPUS.append(_move_case(
    "line yaxis(2), slider to 4500", _SLIDER_Y2_MOVE,
    [plot_for("scatter"), plot_for("line", {"yaxis": "2"})]))
# BUGS.md "A colordiscrete key and its colours keep the build's levels
# after a filter move": twoway levels the rows it draws (measured
# 19oct2026: `if rep78==3' draws one level in the first colour, `if
# rep78>=4' the levels 4 and 5 in the first two), each by() panel its own,
# by()'s key the first panel's.  The oracle is the saved renderer over the
# kept rows; the served app and the saved page's script relevel.
_CVAR_MOVES = [
    _move_case("scatter colordiscrete, dropdown to Foreign", _MOVES[0],
               [plot_for("scatter", {"colorvar": "rep",
                                     "colordiscrete": "colordiscrete"})]),
    _move_case("scatter colordiscrete, range to 4500-11385", _MOVES[1],
               [plot_for("scatter", {"colorvar": "rep",
                                     "colordiscrete": "colordiscrete"})]),
    _move_case("by(foreign) colordiscrete clegend, range to 4500-11385",
               _MOVES[1],
               [plot_for("scatter", {"colorvar": "rep",
                                     "colordiscrete": "colordiscrete"})],
               {"by": "foreign, clegend(on)"}),
    # The continuous key's range and its line levels (D-15f) over the
    # rows kept: twoway draws the kept rows' range.
    _move_case("scatter colorvar continuous, dropdown to Foreign",
               _MOVES[0], [plot_for("scatter", {"colorvar": "mpg"})]),
    # A line's colour levels (D-15f) are cut at the key's ticks over the
    # rows kept (measured 19oct2026: twoway re-ticks the key 15(5)40 over
    # the foreign cars and draws their line in those levels).
    _move_case("line colorvar levels (D-15f), dropdown to Foreign",
               _MOVES[0], [plot_for("line", {"colorvar": "mpg"})]),
    # A move whose kept rows (mpg 16-25) tick the key otherwise.
    _move_case("scatter colorvar continuous, rep dropdown to 3",
               ("rep dropdown to 3", "rep, type(dropdown)", ("Select", "3"),
                "rep == 3"), [plot_for("scatter", {"colorvar": "mpg"})]),
    _move_case("line colorvar levels (D-15f), rep dropdown to 3",
               ("rep dropdown to 3", "rep, type(dropdown)", ("Select", "3"),
                "rep == 3"), [plot_for("line", {"colorvar": "mpg"})]),
    # zlabel(#N), a date key and a zscale(log) line, ticked and cut over
    # the rows kept too (measured 19oct2026: zlabel(#3) over mpg 12-24 is
    # 10(5)25; a %td key is natscale over the days kept, written as
    # numbers; a log line's levels are cut at the linear ticks).
    _move_case("scatter colorvar zlabel(#3), rep dropdown to 3",
               ("rep dropdown to 3", "rep, type(dropdown)", ("Select", "3"),
                "rep == 3"), [plot_for("scatter", {"colorvar": "mpg"})],
               {"zlabel": "#3"}),
    # WP-42 CV-8: a stepped (binned) price key cut again over the rows
    # kept, its glyph and bar mappers both rewritten.
    _move_case("scatter colorvar stepped price, rep dropdown to 3",
               ("rep dropdown to 3", "rep, type(dropdown)", ("Select", "3"),
                "rep == 3"), [plot_for("scatter", {"colorvar": "price"})]),
    _move_case("scatter colorvar date, rep dropdown to 3",
               ("rep dropdown to 3", "rep, type(dropdown)", ("Select", "3"),
                "rep == 3"), [plot_for("scatter", {"colorvar": "when"})],
               bo={"formats": {"when": "%td"}}),
    _move_case("line colorvar zscale(log), rep dropdown to 3",
               ("rep dropdown to 3", "rep, type(dropdown)", ("Select", "3"),
                "rep == 3"), [plot_for("line", {"colorvar": "mpg"})],
               {"zscale": "log"}),
    # colorlevels(#) cuts the kept rows' range again (measured 19oct2026:
    # colorlevels(4) over mpg 12-41 cuts at 19.25 26.5 33.75, over 12-24
    # at 15 18 21); colorcuts() keeps its cuts at or above the kept minimum.
    _move_case("scatter colorlevels(4), rep dropdown to 3",
               ("rep dropdown to 3", "rep, type(dropdown)", ("Select", "3"),
                "rep == 3"), [plot_for("scatter", {"colorvar": "mpg",
                                                    "colorlevels": "4"})]),
    _move_case("scatter colorlevels(4) colordiscrete, rep dropdown to 3",
               ("rep dropdown to 3", "rep, type(dropdown)", ("Select", "3"),
                "rep == 3"), [plot_for("scatter", {
                    "colorvar": "mpg", "colorlevels": "4",
                    "colordiscrete": "colordiscrete"})]),
    _move_case("scatter colorcuts(), rep dropdown to 3",
               ("rep dropdown to 3", "rep, type(dropdown)", ("Select", "3"),
                "rep == 3"), [plot_for("scatter", {"colorvar": "mpg",
                                                    "colorcuts": "15 18 21"})]),
    # Each by() panel is cut over its own kept rows, by()'s key the first
    # panel's (measured 19oct2026: `by(foreign, clegend(on))' colorlevels(4)
    # cuts the domestic cars at 17.5 23 28.5 and the foreign at 20.75 27.5
    # 34.25, and under `if rep78==3' at 16.25 20.5 24.75 and 22.25 23.5
    # 24.75, the key the domestic panel's).
    _move_case("by(foreign) colorlevels(4) clegend, range to 4500-11385",
               _MOVES[1],
               [plot_for("scatter", {"colorvar": "mpg",
                                     "colorlevels": "4"})],
               {"by": "foreign, clegend(on)"}),
    _move_case("by(foreign) colorcuts() clegend, rep dropdown to 3",
               ("rep dropdown to 3", "rep, type(dropdown)", ("Select", "3"),
                "rep == 3"),
               [plot_for("scatter", {"colorvar": "mpg",
                                     "colorcuts": "15 18 21"})],
               {"by": "foreign, clegend(on)"}),
    # A joined layer's lines are split again at the kept rows' bins,
    # rconnected's second end binned with its first, and a layer of
    # several glyphs over one source (bar, rcap's spine and caps) binned
    # once.
    *[_move_case(f"{t} colorlevels(4), rep dropdown to 3",
                 ("rep dropdown to 3", "rep, type(dropdown)",
                  ("Select", "3"), "rep == 3"),
                 [plot_for(t, {"colorvar": "mpg", "colorlevels": "4"})])
      for t in ("line", "connected", "rconnected", "bar", "rcap")],
    # Each panel and by()'s key keep the one level a move leaves.
    _move_case("by(foreign) colordiscrete clegend, rep dropdown to 3",
               ("rep dropdown to 3", "rep, type(dropdown)", ("Select", "3"),
                "rep == 3"),
               [plot_for("scatter", {"colorvar": "rep",
                                     "colordiscrete": "colordiscrete"})],
               {"by": "foreign, clegend(on)"}),
]
MOVE_CORPUS.extend(_CVAR_MOVES)
# WP-42 CV-7: a colorvar layer keyed through its proxy beside a plain
# layer, after a move.  (A move that empties the layer is pinned by
# test_colorvar_parts.py::TestTheProxySwatch::test_emptied_layer_has_no_key:
# against the oracle built empty, the served layer keeps its mapped
# colour spec over no rows, which this corpus would report.)
MOVE_CORPUS.append(_move_case(
    "colorvar beside a plain layer, dropdown to Foreign", _MOVES[0],
    [plot_for("scatter", {"colorvar": "rep"}),
     plot_for("scatter", yvar="price")]))
# WP-34 PIC-1: the outline ring follows the fill through a range move.
MOVE_CORPUS.append(_move_case("area outline after a range move", _MOVES[1],
                              [plot_for("area")]))
# WP-47 basic:PT-4: a bar's inset outline follows its fill's rows.
MOVE_CORPUS.append(_move_case("bar outline after a move", _MOVES[0],
                              [plot_for("bar", {"lwidth": "vthick"})]))
# WP-47 DG-7 (D-47-02.f): a move that leaves the fit no row changes no
# title or key -- emptiness is judged on the build rows, in both modes.
MOVE_CORPUS.append(_move_case(
    "a move that empties lfit keeps its title", _MOVES[0],
    [_sc(), plot_for("lfit", if_expr="foreign == 0")]))
# WP-34 AX-1: the default ticks stay over the kept data after a move.
MOVE_CORPUS.append(_move_case("yscale range 0 after a move", _MOVES[1],
                              [_sc()], go={"yscale": "range(0)"}))
# WP-44 AX-14: nogextend gridlines follow the x scale after a move.
MOVE_CORPUS.append(_move_case("ylabel grid nogextend, dropdown", _MOVES[0],
                              [_sc()], go={"ylabel": ", grid nogextend"}))
# WP-37 TR-13 (A-26): a contour drawn from Stata's polygons, moved: both
# modes draw dash's own fit of the kept rows and the same cue.
MOVE_CORPUS.append(_move_case(
    "TR-13: contour from Stata's polygons, dropdown to Foreign", _MOVES[0],
    [_tr13_plot()]))
# WP-37 TR-13a: an outlined contour key after a move, one key line per
# level in both modes.
MOVE_CORPUS.append(_move_case(
    "TR-13a: contour outlines, dropdown to Foreign", _MOVES[0],
    [plot_for("contour", {"outlines": "outlines"})]))
# WP-43 PIC-11: a layer keyed in twoway's shape beside a scatter (the
# legend's key proxies, their painter args and the keybox stylesheet),
# after a move.
MOVE_CORPUS.extend(
    _move_case("%s beside a scatter, its key in twoway's shape, %s"
               % (t, _MOVES[0][0]), _MOVES[0],
               [plot_for(t), plot_for("scatter")])
    for t in ("rcap", "rcapsym", "pccapsym", "dropline", "pcarrow",
              "pcbarrow", "rarea"))
# WP-44 44-04 (AX-18): a log date axis re-ticked after a move.
MOVE_CORPUS.append(_move_case(
    "xscale log on date, dropdown", _MOVES[0],
    [plot_for("line", yvar="mpg", xvar="when")], go={"xscale": "log"},
    bo={"formats": {"when": "%td"}}))
# WP-44 44-04 (DG-6): a %tC axis re-ticked in raw units after a move.
MOVE_CORPUS.append(_move_case(
    "tC ticks, dropdown", _MOVES[0],
    [plot_for("scatter", yvar="mpg", xvar="price")],
    bo={"formats": {"price": "%tC"}}))
# WP-47 PIC-10: a missing y's dot row follows a move in both modes.
MOVE_CORPUS.append(_move_case("dot rows after a move with a missing y",
                              _MOVES[0], [plot_for("dot")],
                              bo={"_parity_frame": "missing_first_y"}))
# WP-47 PIC-9: the bins a move empties draw nothing in both modes.
MOVE_CORPUS.append(_move_case("histogram empty bins after a move", _MOVES[0],
                              [plot_for("histogram", {"bin": "6"})]))
# WP-47 basic:PT-11: back markers share their markers' rows; spanning and
# obs bars are rebuilt from the kept rows (dash_bar_span); omitanymiss's
# kdensity keeps its grid's first points (keep_first).
MOVE_CORPUS.append(_move_case("back markers after a move", _MOVES[0],
                              [plot_for("scatter", {"bmsymbol": "O",
                                                    "bmsize": "large"})]))
MOVE_CORPUS.append(_move_case("bartype spanning after a move", _MOVES[0],
                              [plot_for("bar", {"bartype": "spanning"})]))
MOVE_CORPUS.append(_move_case("bartype obs after a move", _MOVES[1],
                              [plot_for("bar", {"bartype": "obs"})]))
MOVE_CORPUS.append(_move_case("omitanymiss kdensity after a move", _MOVES[0],
                              [plot_for("kdensity", {"omit": "omitanymiss",
                                                     "omit_n": "10"})]))
# WP-47 PIC-17: a rarea's one-bound rows recomputed from the kept rows.
MOVE_CORPUS.append(_move_case("rarea one bound missing after a move",
                              _MOVES[0], [plot_for("rarea", {"sort": "sort"})],
                              bo={"_parity_frame": "price_gaps"}))


def _assert_heads_on_shafts(name, fig):
    """Every arrow a figure's Arrow annotations draw heads a Segment it
    draws, and every Segment of a pcarrow/pcbarrow layer has its head."""
    # A headless Arrow is an unextended reference line (WP-30 P1.21b),
    # no head.
    heads = sorted(a for x in fig["annotations"] if x["kind"] == "Arrow"
                   and (x["start"] or x["end"]) for a in x["arrows"])
    if not heads:
        return
    shafts = []
    for g in fig["glyphs"]:
        if g["type"] != "Segment":
            continue
        cols = [g["coords"].get(k) for k in ("x0", "y0", "x1", "y1")]
        if not all(c and c[0] not in ("value", "other") for c in cols):
            continue
        shafts.extend(tuple(v) for v in zip(*[c[1] for c in cols]))
    assert heads == sorted(shafts), (f"{name}: the heads are not on the "
                                     f"shafts\n  heads  {heads}\n  shafts "
                                     f"{sorted(shafts)}")


def _ado_supported_types():
    """The list ``dash.ado`` prints for an unrecognised plot type: the
    package's promise to the user, read by the same parser
    test_every_plot_type_draws.py uses."""
    from every_plot_type_draws_helpers import _advertised_plot_types
    return set(_advertised_plot_types())


def _mata_expanded_types():
    """The full names the Mata abbreviation table expands to."""
    with open(os.path.join(_HERE, "..", "dash_parse.mata"),
              encoding="utf-8") as fh:
        src = fh.read()
    k = src.index("string scalar _dash_expand_plottype_str")
    # To the function's closing brace: the "nhits = 0" this stopped at went
    # with the unreachable ambiguity count (WP-26 TR-26.6, 24sep2026).
    block = src[k:src.index("\n}\n", k)]
    names = [full for full, _ in re.findall(r'\("([a-z]+)","([a-z]+)"\)',
                                              block)]
    assert len(names) >= 30, "the Mata plot-type table was not found"
    return set(names)


def _figures_in(mode, spec):
    """(figures, warnings) of *spec* in *mode*."""
    from bokeh.plotting import figure as _fig
    if mode == "saved":
        r, caught = _standalone(spec)
        return list(r.figures.values()), caught
    doc, caught = _served(spec)
    return [f for root in doc.roots for f in root.select({"type": _fig})], \
        caught
#: _DF with the weight of cars 4 (mpg 30, rep 5, foreign) and 7 (mpg 14,
#: rep 5, domestic) missing: each is the only kept row of its colour value
#: after the moves below, and neither is drawn.
_MISSING_X_DF = _DF.assign(weight=[2930.0, 3350.0, 2200.0, None, 3000.0,
                                   3100.0, None, 2010.0, 3600.0, 2650.0])
