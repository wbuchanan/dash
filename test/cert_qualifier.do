*! cert_qualifier.do
*! Helpers shared by the certification scripts that check which rows a
*! qualifier selects: test_qualifier_in_stata.cscript (the full set, in the
*! release tier since 28nov2026) and test_qualifier_basic.cscript (the
*! everyday checks).  Moved here from the first, unchanged.
*!
*! The Python functions read the rows each scatter draws -- from a saved
*! page's file (_qs_page) or from the models the renderer builds for an
*! exported spec (_qs_modes) -- and hand them back as globals.  The global
*! QS_RENDER names dash_render.py.  _qs_tw_pset reads each panel's rows of
*! plot 1 from the twoway graph in memory; _qs_by_case runs one twoway
*! command and the same dash command and compares the rows, panel by panel.

// Helpers: the saved page read back from its file, and the named route's
// two modes run on the exported spec and data.  Results come back as
// globals.  No backslash, backtick or dollar sign is written in the block.
python:
import base64 as _qs_b64
import html as _qs_html
import importlib.util as _qs_il
import json as _qs_json
import re as _qs_re
import sys as _qs_sys
import warnings as _qs_w
from sfi import Macro as _qs_M

def _qs_dr():
    name = "_qs_dash_render"
    if name not in _qs_sys.modules:
        spec = _qs_il.spec_from_file_location(name, _qs_M.getGlobal("QS_RENDER"))
        mod = _qs_il.module_from_spec(spec)
        _qs_sys.modules[name] = mod
        spec.loader.exec_module(mod)
    return _qs_sys.modules[name]

def _qs_view_rows(n, kind, values):
    if kind == "BooleanFilter":
        return [i for i, b in enumerate(list(values)[:n]) if b]
    if kind == "IndexFilter":
        return [int(i) for i in values if 0 <= int(i) < n]
    return list(range(n))

def _qs_join(v):
    return " ".join(str(int(x)) for x in sorted(v))

def _qs_models(roots):
    from bokeh.models import GlyphRenderer, Plot
    panels, carried, drawn, layers = 0, 0, [], []
    for root in roots:
        for fig in root.select({"type": Plot}):
            hit = False
            for r in fig.renderers:
                # WP-30 P1.15c: the by() legend cell's swatch clones (one NaN
                # row, named _clegend_by_*) are keys, not a layer.
                if str(r.name or "").startswith("_clegend_"):
                    continue
                # Flipped (WP-43 LT-21): nor a legend-only key proxy.
                if "dash_key_proxy" in (r.tags or []):
                    continue
                if isinstance(r, GlyphRenderer) and type(r.glyph).__name__ == "Scatter":
                    hit = True
                    xs = [float(v) for v in r.data_source.data["rowid"]]
                    f = getattr(r.view, "filter", None)
                    kind = type(f).__name__ if f is not None else ""
                    vals = []
                    if kind == "BooleanFilter":
                        vals = f.booleans
                    elif kind == "IndexFilter":
                        vals = f.indices
                    mine = [xs[i] for i in _qs_view_rows(len(xs), kind, vals)]
                    carried += len(xs)
                    drawn += mine
                    layers.append(_qs_join(mine))
            panels += 1 if hit else 0
    return panels, carried, _qs_join(drawn), layers

def _qs_kpi(roots):
    from bokeh.models import Div
    for root in roots:
        for d in root.select({"type": Div}):
            m = _qs_re.search('id="kpi_val_[^"]*"[^>]*>([^<]*)<', d.text or "")
            if m:
                return m.group(1).strip()
    return "none"

def _qs_modes():
    dr = _qs_dr()
    sp, dp, ap = (_qs_M.getGlobal(k) for k in ("QS_SPEC", "QS_DATA", "QS_APP"))
    msgs = []
    with _qs_w.catch_warnings(record=True) as caught:
        _qs_w.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        page = r.render()
    msgs += [str(x.message) for x in caught]
    modes = [("SAVED", [r._last_layout_root])]
    # The served application is suspended (25nov2026): the served half runs
    # only under DASH_SERVED_TESTS=1.
    if _qs_M.getGlobal("DASH_SERVED_TESTS") == "1":
        with _qs_w.catch_warnings(record=True) as caught:
            _qs_w.simplefilter("always")
            built = dr.ServerAppBuilder(sp, dp).build(ap)
        msgs += [str(x.message) for x in caught]
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        attach = "if __name__ != '__main__':" + chr(10) + "    make_document(curdoc())"
        assert attach in src, "the generated app's curdoc attach moved"
        ns = {"__name__": "_qs_app"}
        with _qs_w.catch_warnings():
            _qs_w.simplefilter("ignore")
            exec(compile(src.replace(attach, "pass"), "_qs_app.py", "exec"), ns)
        from bokeh.document import Document
        with _qs_w.catch_warnings(record=True) as caught:
            _qs_w.simplefilter("always")
            doc = Document()
            made = ns["make_document"](doc)
        msgs += [str(x.message) for x in caught]
        modes.append(("SERVED", doc.roots))
    for tag, roots in modes:
        p, c, d, layers = _qs_models(roots)
        _qs_M.setGlobal("QS_" + tag + "_PANELS", str(p))
        _qs_M.setGlobal("QS_" + tag + "_CARRIED", str(c))
        _qs_M.setGlobal("QS_" + tag + "_DRAWN", d)
        _qs_M.setGlobal("QS_" + tag + "_NLAYERS", str(len(layers)))
        _qs_M.setGlobal("QS_" + tag + "_PSET", "|".join(sorted(layers)))
        for k, rows in enumerate(layers):
            _qs_M.setGlobal("QS_" + tag + "_LAYER" + str(k + 1), rows)
        _qs_M.setGlobal("QS_" + tag + "_KPI", _qs_kpi(roots))
    _qs_M.setGlobal("QS_SKIPPED", str(sum(1 for m in msgs if "skipped" in m)))

def _qs_arr(v):
    if isinstance(v, list):
        return v
    if isinstance(v, dict) and v.get("type") == "ndarray":
        a = v.get("array")
        if isinstance(a, list):
            return a
        if isinstance(a, dict) and a.get("type") == "bytes":
            import gzip
            import numpy as np
            raw = _qs_b64.b64decode(a["data"])
            # Bokeh gzips a binary array that compresses well (measured on
            # a bar chart's "top", G1 UN case): the gzip magic (1f 8b)
            # decides, so an uncompressed array is read exactly as before.
            if raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
            return list(np.frombuffer(raw, dtype=v.get("dtype", "float64")))
    return []

def _qs_page():
    with open(_qs_M.getGlobal("QS_PAGE"), encoding="utf-8") as fh:
        page = fh.read()
    m = _qs_re.search('<script type="application/json"[^>]*>(.*?)</script>', page, _qs_re.S)
    docs = _qs_json.loads(_qs_html.unescape(m.group(1)))
    objs, stack = {}, [docs]
    while stack:
        v = stack.pop()
        if isinstance(v, dict):
            if v.get("type") == "object" and "id" in v and "name" in v:
                objs[v["id"]] = v
            stack.extend(v.values())
        elif isinstance(v, list):
            stack.extend(v)
    def ref(v):
        return objs.get(v["id"], v) if isinstance(v, dict) and "id" in v else v
    panels, carried, drawn, layers = 0, 0, [], []
    for o in objs.values():
        if o["name"] not in ("Figure", "Plot"):
            continue
        hit = False
        for rr in o.get("attributes", {}).get("renderers", []):
            g = ref(rr)
            a = g.get("attributes", {})
            if g.get("name") != "GlyphRenderer" or ref(a.get("glyph", {})).get("name") != "Scatter":
                continue
            # WP-30 P1.15c: the by() legend cell's swatch clones (one NaN
            # row, named _clegend_by_*) are keys, not a layer.
            if str(a.get("name") or "").startswith("_clegend_"):
                continue
            # Flipped (WP-43 LT-21): nor a legend-only key proxy (tag
            # dash_key_proxy), which paints a marker key and no row.
            if "dash_key_proxy" in (a.get("tags") or []):
                continue
            hit = True
            data = dict((k, v) for k, v in ref(a.get("data_source", {})).get("attributes", {}).get("data", {}).get("entries", []))
            xs = [float(x) for x in _qs_arr(data.get("rowid"))]
            view = ref(a.get("view", {}))
            f = ref(view.get("attributes", {}).get("filter", {})) if isinstance(view, dict) else {}
            kind = f.get("name", "") if isinstance(f, dict) else ""
            fa = f.get("attributes", {}) if isinstance(f, dict) else {}
            vals = _qs_arr(fa.get("booleans" if kind == "BooleanFilter" else "indices", []))
            mine = [xs[i] for i in _qs_view_rows(len(xs), kind, vals)]
            carried += len(xs)
            drawn += mine
            layers.append((o["id"], _qs_join(mine)))
        panels += 1 if hit else 0
    _qs_M.setGlobal("QS_PAGE_PANELS", str(panels))
    _qs_M.setGlobal("QS_PAGE_CARRIED", str(carried))
    _qs_M.setGlobal("QS_PAGE_DRAWN", _qs_join(drawn))
    _qs_M.setGlobal("QS_PAGE_NLAYERS", str(len(layers)))
    _qs_M.setGlobal("QS_PAGE_PSET", "|".join(sorted(rows for _, rows in layers)))
    for k, (fid, rows) in enumerate(layers):
        _qs_M.setGlobal("QS_PAGE_LAYER" + str(k + 1), rows)
    _qs_M.setGlobal("QS_PAGE_HASQ", "1" if "__dashq" in page else "0")

def _qs_col(name):
    # G1 (WP-28): the page's own column, by name, in the data's own row
    # order -- whichever glyph renderer (Scatter or VBar) carries it --
    # joined the way _qs_join joins a set of row ids, but unsorted: the
    # caller compares it with a Stata-built list in the same order.
    with open(_qs_M.getGlobal("QS_PAGE"), encoding="utf-8") as fh:
        page = fh.read()
    m = _qs_re.search('<script type="application/json"[^>]*>(.*?)</script>', page, _qs_re.S)
    docs = _qs_json.loads(_qs_html.unescape(m.group(1)))
    objs, stack = {}, [docs]
    while stack:
        v = stack.pop()
        if isinstance(v, dict):
            if v.get("type") == "object" and "id" in v and "name" in v:
                objs[v["id"]] = v
            stack.extend(v.values())
        elif isinstance(v, list):
            stack.extend(v)
    def ref(v):
        return objs.get(v["id"], v) if isinstance(v, dict) and "id" in v else v
    for o in objs.values():
        if o.get("name") != "GlyphRenderer":
            continue
        a = o.get("attributes", {})
        ds = ref(a.get("data_source", {}))
        data = dict(ref(ds).get("attributes", {}).get("data", {}).get("entries", []))
        if name in data:
            return " ".join(str(int(round(x))) for x in _qs_arr(data[name]))
    return ""

def _qs_tw_join():
    n = int(_qs_M.getGlobal("QS_TW_NP") or "0")
    rows = [_qs_M.getGlobal("QS_TWP" + str(k)) or "" for k in range(1, n + 1)]
    _qs_M.setGlobal("QS_TW_PSET", "|".join(sorted(rows)))

def _qs_spec_facts():
    with open(_qs_M.getGlobal("QS_SPEC"), encoding="utf-8") as fh:
        spec = _qs_json.load(fh)
    with open(_qs_M.getGlobal("QS_DATA"), encoding="utf-8") as fh:
        data = _qs_json.load(fh)
    data = data.get("StataJSON", data)
    # The column layout (WP-32, G3b): one entry a variable.
    cols = sorted(data.get("columns", {})) if data.get("numberOfRecords") else []
    texts, quals = [], []
    for g in spec.get("graphs", []):
        for o in [g] + list(g.get("plots", [])):
            texts += [o.get("if_expr", ""), o.get("in_expr", "")]
            quals.append(o.get("qual_col", ""))
    for k in spec.get("kpis", []):
        texts += [k.get("if_expr", ""), k.get("in_expr", "")]
        quals.append(k.get("qual_col", ""))
    _qs_M.setGlobal("QS_COLS", " ".join(cols))
    _qs_M.setGlobal("QS_TEXTS", str(sum(1 for t in texts if t)))
    _qs_M.setGlobal("QS_QUALS", " ".join(sorted(set(q for q in quals if q))))
end

// Each panel's rows of plot 1, from twoway's sersets: $QS_TW_PSET.
capture program drop _qs_tw_pset
program define _qs_tw_pset
    version 16.0
    local ng = 0`.Graph.graphs.arrnels'
    forvalues k = 1/`ng' {
        local id "`.Graph.graphs[`k'].plotregion1.plot1.serset.id'"
        local r ""
        if "`id'" != "" {
            serset set `id'
            preserve
            serset use, clear
            quietly count
            if r(N) quietly levelsof rowid, local(r)
            restore
        }
        local r : list retokenize r
        global QS_TWP`k' "`r'"
    }
    global QS_TW_NP `ng'
    python: import __main__ as _qs_mn; _qs_mn._qs_tw_join()
end

// One case: the twoway command and the dash command (no saving/name).
// Returns r(ok) 1 when every route drew twoway's rows, r(rc) twoway's rc.
capture program drop _qs_by_case
program define _qs_by_case, rclass
    version 16.0
    args label twcmd dashcmd
    capture `twcmd' nodraw
    local twrc = _rc
    local want ""
    if !`twrc' {
        _qs_tw_pset
        local want "$QS_TW_PSET"
    }
    // The immediate route.
    tempfile p
    // Stata reuses tempfile names across scripts in one session, and an
    // earlier script's leftover <name>.html would refuse saving() below.
    capture erase "`p'.html"
    global QS_PAGE "`p'.html"
    capture dash clear
    capture noisily `dashcmd' saving("`p'.html")
    local drc = _rc
    local got ""
    if !`drc' {
        python: import __main__ as _qs_mn; _qs_mn._qs_page()
        local got "$QS_PAGE_PSET"
    }
    capture erase "`p'.html"
    local ok = (`drc' == `twrc') & (`"`got'"' == `"`want'"')
    if !`ok' {
        display as error "  `label' immediate: twoway rc `twrc' [`want']"
        display as error "  `label' immediate: dash   rc `drc' [`got']"
    }
    // The named route, both modes.
    capture dash clear
    capture noisily `dashcmd' name(qsby)
    local nrc = _rc
    local ok = `ok' & (`nrc' == `twrc')
    if !`nrc' {
        tempfile s d a
        _dash_prepare_spec, specpath("`s'") datapath("`d'")
        global QS_SPEC "`s'"
        global QS_DATA "`d'"
        global QS_APP  "`a'"
        python: import __main__ as _qs_mn; _qs_mn._qs_modes()
        foreach m in SAVED SERVED {
            // The served application is suspended (25nov2026): the served mode is read only under DASH_SERVED_TESTS=1.
            if "`m'" == "SERVED" & "$DASH_SERVED_TESTS" != "1" continue
            if `"${QS_`m'_PSET}"' != `"`want'"' {
                display as error "  `label' `m': dash [${QS_`m'_PSET}]"
                display as error "  `label' `m': twoway [`want']"
                local ok 0
            }
        }
    }
    capture dash clear
    return scalar ok = `ok'
    return scalar rc = `twrc'
    return local want `"`want'"'
end
