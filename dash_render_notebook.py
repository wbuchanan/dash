"""dash_render_notebook.py -- a part of dash's renderer: the notebook route.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations


def _dash_nb_kernel():
    """True when an IPython kernel runs this Python, so Stata runs inside
    a notebook (TR-51-04.1): ``IPython`` is in ``sys.modules`` and its
    shell has a ``kernel``.  It never imports IPython, so a console or
    batch Stata pays nothing and an IPython terminal is not a kernel; any
    exception from ``get_ipython`` counts as no kernel."""
    import sys
    m = sys.modules.get("IPython")
    if m is None:
        return False
    try:
        ip = m.get_ipython()
    except Exception:
        return False
    return ip is not None and getattr(ip, "kernel", None) is not None


def _dash_nb_grshow():
    """pystata's graph switch, ``stconfig["grshow"]``: False under
    ``%%stata -nogr`` (TR-51-04.2); True when pystata is not loaded or
    keeps no such key."""
    import sys
    cfg = getattr(sys.modules.get("pystata.config"), "stconfig", None)
    if isinstance(cfg, dict) and "grshow" in cfg:
        return bool(cfg["grshow"])
    return True


def _dash_nb_frame_html(page, width, height, title, line, *, per_width=0.0,
                        min_width=0):
    """The ``text/html`` value a notebook shows *page* in (TR-51-04.3,
    PD-51.8): a sealed ``<iframe srcdoc>`` -- scripts, downloads and
    pop-ups only, never ``allow-same-origin`` -- laid over a covered
    *line*, which shows alone where a front-end strips the iframe (an
    untrusted notebook).  The box is *width* x *height* px for a fixed
    page; for a stretching page it is the column's width, and its height
    keeps *per_width* of that width plus *height* px: *height* px of
    content and a percentage padding below it (measured against the
    width), content-box sized.  No calc(): JupyterLab's and Notebook 7's
    sanitizer drops a padding given with one from an untrusted output, so
    the box kept no height and clipped its line (G3, 20nov2026).  A
    stretching box with *min_width* (a layout(bs) page, sized at
    Bootstrap's lg breakpoint) sits in a block at least that wide, which a
    narrower column scrolls sideways, and its padding is a share of that
    block's width (F-3, 20nov2026).  *page* is escaped whole and never
    parsed or re-spliced, so its CSP hashes still match; *title* (empty:
    ``dash graph``) and *line* are escaped.  Pure: nothing is printed."""
    least, narrow, box = _dash_nb_box(width, height, per_width, min_width)
    return ('<div class="dash-nb" style="overflow-x:auto;max-width:100%">'
            + least + narrow + '<div style="position:relative;' + box
            + '">'
            '<span style="position:absolute;top:0;left:0;padding:4px 0;'
            'color:#565656;font:13px/1.4 sans-serif">'
            + html.escape(str(line), quote=True)
            + '</span><iframe title="'
            + html.escape(str(title or "dash graph"), quote=True)
            + '" sandbox="allow-scripts allow-downloads allow-popups" '
            'style="position:absolute;top:0;left:0;width:100%;height:100%;'
            'border:0;background:#fff" srcdoc="'
            + html.escape(str(page), quote=True) + '"></iframe></div></div>'
            + "</div>" * (bool(least) + bool(narrow)))


def _dash_nb_box(width, height, per_width=0.0, min_width=0):
    """The box a notebook page is shown in, framed or shared, as
    ``(least, narrow, box)``: two opening ``<div>`` wrappers (each "" when
    not needed) and the box's own style rules; :func:`_dash_nb_frame_html`
    says what each is for.  Pure."""
    least = narrow = ""
    if isinstance(width, int) and not isinstance(width, bool):
        box = "width:%dpx;height:%dpx" % (width, int(height))
    elif per_width <= 0:
        box = "width:100%%;height:%dpx" % int(height)
    else:
        band = int(height)
        if band >= 0:
            box = ("width:100%%;height:%dpx;padding-bottom:%.4f%%;"
                   "box-sizing:content-box" % (band, per_width * 100))
        else:
            # A negative band (a bs page whose rows are shorter than
            # their share of the width): height:-n px is invalid CSS.  The
            # box's block is narrowed by c = n / per_width px, so the
            # padding, a share of that block, is per_width * W - n; the
            # box's negative margin widens it back to W.
            c = -band / per_width
            narrow = '<div style="padding-right:%.2fpx">' % c
            box = ("height:0;padding-bottom:%.4f%%;margin-right:-%.2fpx;"
                   "box-sizing:content-box" % (per_width * 100, c))
        if min_width > 0:
            least = '<div style="min-width:%dpx">' % int(min_width)
    return least, narrow, box


#: Models of a page that fetches map tiles.  Such a page keeps its frame in
#: shared mode: the frame's own policy is what names the tile host (D141).
_DASH_NB_TILE_MODELS = frozenset((
    "TileRenderer", "WMTSTileSource", "TMSTileSource", "QUADKEYTileSource",
    "BBoxTileSource"))
#: What stands in a shared graph's document for a ``code`` string the
#: notebook holds once: this mark, then the string's digest (WP-61-07).
_DASH_NB_CODE_MARK = "\u0001dashjs:"
#: A ``code`` string shorter than this stays in its document.
_DASH_NB_CODE_MIN = 200
#: The script of a shared graph's block.  @NAME@ marks are filled by
#: :func:`_dash_nb_shared_html`.  It finds its block from itself, never by
#: an id (JupyterLab keeps several notebooks in one page); waits for the
#: library parts and code strings it names; clears up the documents of
#: blocks that have left the page; draws into a shadow root; and says so
#: when the library is not in the notebook.
_DASH_NB_BLOCK_JS = r"""(function(){
var me=document.currentScript;if(!me)return;
var w=window,box=me.parentNode,top=box.closest(".dash-nb-shared")||box;
var need=@KEYS@,codes=@CODES@,items=@ITEMS@,n=0,M="\u0001dashjs:";
var line=box.querySelector("span"),host=box.querySelector(".dash-nb-host");
function ready(){var k=w._dashnb_bk||{},j=w._dashnb_js||{};
return need.every(function(x){return k[x]})&&codes.every(function(x){return typeof j[x]==="string"});}
function sweep(){w._dashnb_docs=(w._dashnb_docs||[]).filter(function(r){
if(r.top.isConnected)return true;
r.docs.forEach(function(d){
try{d.roots().forEach(function(x){var v=r.B.index.find_one(x);if(v)v.remove();});}catch(e){}
try{d.clear();}catch(e){}
var i=r.B.documents.indexOf(d);if(i>=0)r.B.documents.splice(i,1);});
return false;});}
function draw(){
if(host.shadowRoot)return;
var B=w._dashnb_bk[need[0]],j=w._dashnb_js||{};
sweep();
host.style.height="100%";
var sh=host.attachShadow({mode:"open"});
var st=document.createElement("style");st.textContent=@CSS@;sh.appendChild(st);
var body=document.createElement("div");body.className="dash-body";body.innerHTML=@BODY@;sh.appendChild(body);
var doc=JSON.parse(box.querySelector('script[type="application/json"]').textContent);
var bind="const Bokeh = window._dashnb_bk["+JSON.stringify(need[0])+"];\n";
(function f(o){if(o&&typeof o==="object"){for(var k in o){var v=o[k];
if(k==="code"&&typeof v==="string"){o[k]=bind+(v.indexOf(M)===0?j[v.slice(M.length)]:v);}else f(v);}}})(doc);
var its=items.map(function(it){var r={};for(var id in it.roots)r[id]=sh.getElementById(it.roots[id]);
return {docid:it.docid,roots:r,root_ids:it.root_ids};});
Promise.resolve(B.embed.embed_items(doc,its)).then(function(){
line.style.display="none";top.setAttribute("data-dash-drawn","1");
var ds=B.documents.filter(function(d){return d.roots().some(function(r){var v=null;
try{v=B.index.find_one(r)}catch(e){}return !!v&&v.el.getRootNode()===sh;});});
(w._dashnb_docs=w._dashnb_docs||[]).push({top:top,B:B,docs:ds});
@OWN@
},function(e){line.textContent=@FAILED@;top.setAttribute("data-dash-err",""+e);});
}
(function tick(){if(ready()){draw();return;}
if(++n===400)line.textContent=@MISSING@;
setTimeout(tick,n<400?25:500);})();
})();"""


def _dash_nb_digest(text, n=16):
    """The first *n* hex characters of *text*'s SHA-256: the name a library
    part or a code string is held under in the notebook's page.  Pure."""
    import hashlib
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:n]


def _dash_nb_js(value):
    """*value* as a JavaScript (JSON) literal that cannot close the
    ``<script>`` it is written in: ``<``, ``>`` and ``&`` go out as
    ``\\u`` escapes.  Pure."""
    import json
    return (json.dumps(value, separators=(",", ":"))
            .replace("<", "\\u003c").replace(">", "\\u003e")
            .replace("&", "\\u0026"))


def _dash_nb_parts(page):
    """The saved page *page* taken apart for shared mode (WP-61-02), or
    None when it is not a page this can share (no inline library, no
    document, or a form it does not know): ``{"libs", "doc", "items",
    "own", "styles", "body"}`` -- the inline library parts in order (the
    core first); the Bokeh documents as parsed JSON; the render items;
    the page's own scripts; the head's style sheets; the body's HTML less
    its scripts.  It reads both forms dash writes: the one-root page
    (document in a JSON script) and the grid page (document in a
    JavaScript string).  The saved file is never changed.  Pure."""
    import html as _html
    import json
    import re
    script = re.compile(r"<script([^>]*)>(.*?)</script>", re.S)
    libs, own, doc, items = [], [], None, None
    try:
        cut = page.rindex("<body")
        for m in script.finditer(page):
            attrs, text = m.group(1), m.group(2)
            if "application/json" in attrs:
                doc = json.loads(text.replace("&lt;", "<")
                                 .replace("&gt;", ">").replace("&amp;", "&"))
            elif "BEGIN bokeh" in text[:60]:
                libs.append(text)
            elif "embed_items" in text:
                items = json.loads(re.search(
                    r"const render_items = (\[.*?\]);\n", text).group(1))
                m2 = re.search(
                    r"const docs_json = '(.*)';\n\s*const render_items",
                    text, re.S)
                if m2:
                    doc = json.loads(_html.unescape(
                        m2.group(1).replace("\\\\", "\\")))
            elif "set_log_level" not in text:
                own.append(text)
    except (ValueError, AttributeError):
        return None
    if not libs or not items or not isinstance(doc, dict):
        return None
    body = script.sub("", page[cut:]).strip()
    body = re.sub(r"^<body[^>]*>|</body>\s*</html>\s*$", "", body)
    return {"libs": libs, "doc": doc, "items": items, "own": own,
            "styles": re.findall(r"<style[^>]*>(.*?)</style>", page[:cut],
                                 re.S),
            "body": body}


def _dash_nb_needs_frame(parts):
    """True when a page keeps its sealed frame in shared mode (WP-61
    5.3): *parts* is None (:func:`_dash_nb_parts` could not take the page
    apart), or its document holds a map-tile model.  Decided from the
    document alone; the page is never opened (D141).  Pure."""
    if parts is None:
        return True
    todo = [parts["doc"]]
    while todo:
        o = todo.pop()
        if isinstance(o, dict):
            if o.get("type") == "object" and \
                    o.get("name") in _DASH_NB_TILE_MODELS:
                return True
            todo.extend(o.values())
        elif isinstance(o, list):
            todo.extend(o)
    return False


def _dash_nb_strip_codes(doc):
    """Replace each long ``code`` string in the document *doc* (changed in
    place) by the mark and its digest, and return ``{digest: string}``
    (WP-61-07): dash's JavaScript is the same from graph to graph, so the
    notebook holds each distinct string once.  Pure but for *doc*."""
    found, todo = {}, [doc]
    while todo:
        o = todo.pop()
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "code" and isinstance(v, str) and \
                        len(v) >= _DASH_NB_CODE_MIN and \
                        not v.startswith(_DASH_NB_CODE_MARK):
                    d = _dash_nb_digest(v)
                    found[d] = v
                    o[k] = _DASH_NB_CODE_MARK + d
                elif isinstance(v, (dict, list)):
                    todo.append(v)
        elif isinstance(o, list):
            todo.extend(v for v in o if isinstance(v, (dict, list)))
    return found


def _dash_nb_library_html(key, text, core=""):
    """The ``<script>`` that puts one library part in the notebook's page
    once, under *key* in ``window._dashnb_bk`` (WP-61-02): a second copy
    with the same key does nothing.  The core (*core* empty) is dash's
    own instance: ``window.Bokeh`` is put back as it was, so a notebook's
    own Bokeh output and dash's graphs never share a library.  Another
    part (*core* the core's key) waits for the core, then runs with
    ``window.Bokeh`` set to it for that moment only.  Pure."""
    k = _dash_nb_js(key)
    back = ('if(had)w.Bokeh=prev;else{try{delete w.Bokeh}catch(e){}'
            'if("Bokeh" in w)w.Bokeh=undefined;}')
    if not core:
        return ('<script type="text/javascript">(function(){var w=window,'
                'k=w._dashnb_bk=w._dashnb_bk||{};if(k[' + k + '])return;'
                'var had=("Bokeh" in w),prev=w.Bokeh;'
                'try{delete w.Bokeh}catch(e){}'
                'if("Bokeh" in w)w.Bokeh=undefined;try{\n' + text
                + '\nk[' + k + ']=w.Bokeh;}finally{' + back + '}})();'
                '</script>')
    return ('<script type="text/javascript">(function(){var w=window,'
            'k=w._dashnb_bk=w._dashnb_bk||{},p=w._dashnb_wait=w._dashnb_wait||{};'
            'if(k[' + k + ']||p[' + k + '])return;p[' + k + ']=1;'
            'var run=function(){\n' + text + '\n};'
            '(function go(){var c=k[' + _dash_nb_js(core) + '];'
            'if(!c){setTimeout(go,25);return;}'
            'var had=("Bokeh" in w),prev=w.Bokeh;w.Bokeh=c;'
            'try{run.call(w);k[' + k + ']=c;}finally{' + back + '}})();'
            '})();</script>')


def _dash_nb_codes_html(codes):
    """The ``<script>`` that puts the code strings *codes* (``{digest:
    string}``) in the notebook's page, in ``window._dashnb_js``; "" for
    none (WP-61-07).  Pure."""
    if not codes:
        return ""
    return ('<script type="text/javascript">(function(){var j=window.'
            '_dashnb_js=window._dashnb_js||{},n=' + _dash_nb_js(codes)
            + ';for(var k in n)j[k]=n[k];})();</script>')


def _dash_nb_shared_css(styles):
    """The page's style sheets *styles* rewritten for a shadow root: the
    page's ``html, body`` and ``body`` rules name the root's host and its
    one ``.dash-body`` child; ``rem`` sizes are px at 16 px (a notebook's
    root font is not a page's); a width media query asks the graph's box,
    not the window.  ``.dash-body`` starts from initial values: colour
    and font inherit through a shadow root, and a notebook's rule on the
    host beats ``:host``.  Pure."""
    import re
    css = "\n".join(styles)
    css = re.sub(r"\bhtml\s*,\s*body\b", ":host, .dash-body", css)
    css = re.sub(r"(^|[}\s])body\b", r"\1.dash-body", css)
    css = re.sub(r"(\d*\.?\d+)rem\b",
                 lambda m: "%gpx" % (float(m.group(1)) * 16), css)
    css = re.sub(r"@media\s*\(", "@container dashnb (", css)
    return (":host{display:block;height:100%;background:#fff;"
            "container-type:inline-size;container-name:dashnb}\n"
            ".dash-body{all:initial;display:flow-root;box-sizing:"
            "border-box;height:100%;margin:0;padding:0}\n" + css)


def _dash_nb_shared_html(parts, width, height, title, line, missing, *,
                         per_width=0.0, min_width=0):
    """The ``text/html`` value of one graph in shared mode (WP-61-02):
    the frame's box (:func:`_dash_nb_box`) and covered *line*, then a
    host the script gives a shadow root, the graph's document as JSON,
    and the script (``_DASH_NB_BLOCK_JS``).  The shadow root stands where
    the frame's page did: the page's style sheets and body go inside it,
    so they and the notebook's never meet.  The library and the long code
    strings are not here: the block names them by digest
    (``parts["libs"]``; the marks :func:`_dash_nb_strip_codes` left in
    ``parts["doc"]``) and waits for them, showing *missing* in place of
    *line* after ten seconds without them.  An untrusted notebook runs no
    script and shows *line* alone: the host has no height until the
    script draws in it, so it covers nothing.  Nothing in the value can close a
    script early: every string goes out through :func:`_dash_nb_js`.
    Pure."""
    keys = [_dash_nb_digest(t) for t in parts["libs"]]
    codes, todo = set(), [parts["doc"]]
    while todo:
        o = todo.pop()
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "code" and isinstance(v, str) and \
                        v.startswith(_DASH_NB_CODE_MARK):
                    codes.add(v[len(_DASH_NB_CODE_MARK):])
                elif isinstance(v, (dict, list)):
                    todo.append(v)
        elif isinstance(o, list):
            todo.extend(v for v in o if isinstance(v, (dict, list)))
    own = "\n".join(
        "try{(function(Bokeh){%s\n})(B);}catch(e){console.error(e);}"
        % o.replace("window.Bokeh", "Bokeh") for o in parts["own"])
    name = str(title or "dash graph")
    js = _DASH_NB_BLOCK_JS
    for mark, value in (
            ("@KEYS@", _dash_nb_js(keys)),
            ("@CODES@", _dash_nb_js(sorted(codes))),
            ("@ITEMS@", _dash_nb_js(parts["items"])),
            ("@CSS@", _dash_nb_js(_dash_nb_shared_css(parts["styles"]))),
            ("@BODY@", _dash_nb_js(parts["body"])),
            ("@FAILED@", _dash_nb_js(
                "dash: this graph could not be drawn in the notebook's "
                "page.  To draw each graph in its own frame, type: global "
                "dash_nbdisplay notshared")),
            ("@MISSING@", _dash_nb_js(str(missing))),
            ("@OWN@", own)):
        js = js.replace(mark, value, 1)
    least, narrow, box = _dash_nb_box(width, height, per_width, min_width)
    return ('<div class="dash-nb dash-nb-shared" style="overflow-x:auto;'
            'max-width:100%">' + least + narrow
            + '<div style="position:relative;' + box + '">'
            '<span style="position:absolute;top:0;left:0;padding:4px 0;'
            'color:#565656;font:13px/1.4 sans-serif">'
            + html.escape(str(line), quote=True)
            + '</span><div class="dash-nb-host" role="group" aria-label="'
            + html.escape(name, quote=True)
            + '" style="position:absolute;top:0;left:0;width:100%;'
            'height:0;overflow:auto"></div>'
            '<script type="application/json">' + _dash_nb_js(parts["doc"])
            + '</script><script type="text/javascript">' + js
            + '</script></div></div>'
            + "</div>" * (bool(least) + bool(narrow)))


def _dash_nb_cell():
    """``(cell id, run id)`` of the cell the kernel is running: the id
    the front-end gave the cell (JupyterLab and Notebook 7 send one; None
    where none is sent) and the request's message id, which differs at
    each run.  ``(None, None)`` outside a kernel."""
    import sys
    try:
        parent = sys.modules["IPython"].get_ipython().get_parent()
        return ((parent.get("metadata") or {}).get("cellId") or None,
                (parent.get("header") or {}).get("msg_id") or None)
    except Exception:
        return None, None


def _dash_nb_carry(libs, codes, cell=None, run=None, *, everything=False):
    """The library parts and code strings a cell's output must hold now,
    as HTML ("" for none), and the record of which cell holds what
    (WP-61-03).  *libs* is ``[(key, text, core key or "")]``, the core
    first; *codes* ``{digest: string}``.  The kernel session remembers
    every part and string it has written (``_DASH_NB_STATE["shared"]``).
    One is written when the session has not written it yet; and again,
    with everything else that cell held, when the cell that holds it runs
    again -- its old output, and the copy in it, is replaced by the new
    one -- but not twice in one run.  Without a cell id (a front-end that
    sends none) each is written once a session.  *everything* writes all
    of them (``%dash library``)."""
    st = _DASH_NB_STATE.setdefault("shared",
                                   {"libs": {}, "codes": {}, "at": {}})
    for key, text, core in libs:
        st["libs"].setdefault(key, (text, core))
    for d, text in codes.items():
        st["codes"].setdefault(d, text)

    def due(k):
        at = st["at"].get(k)
        if at is None:
            return True
        if at[1] is not None and at[1] == run:
            return False
        return everything or (cell is not None and at[0] == cell)
    out = []
    for key, (text, core) in st["libs"].items():
        if due(("lib", key)):
            out.append(_dash_nb_library_html(key, text, core))
            st["at"][("lib", key)] = (cell, run)
    new = {d: t for d, t in st["codes"].items() if due(("js", d))}
    for d in new:
        st["at"][("js", d)] = (cell, run)
    return "".join(out) + _dash_nb_codes_html(new)


def _dash_nb_library():
    """``%dash library``: write every library part and code string this
    kernel session has drawn with into the cell's output again, for a
    notebook whose cell that held them was cleared or deleted; returns
    how many there were (0: no graph drawn yet, nothing shown)."""
    st = _DASH_NB_STATE.get("shared") or {}
    n = len(st.get("libs") or {}) + len(st.get("codes") or {})
    if not n:
        return 0
    from IPython.display import display
    cell, run = _dash_nb_cell()
    display({"text/html": _dash_nb_carry([], {}, cell, run,
                                         everything=True),
             "text/plain": "dash: the plotting library dash's graphs in "
                           "this notebook share."}, raw=True)
    return n


def _dash_nb_title(spec):
    """The frame's title (D-51-04.c): the build's title, else the one
    graph's (a panel grid's is the grid's), as plain characters, whitespace folded, at most 200
    characters; "" when there is none."""
    spec = spec or {}
    graphs = spec.get("graphs", []) or []
    raw = (spec.get("build_options", {}) or {}).get("title") or ""
    if not raw and len(graphs) == 1:
        g = graphs[0] or {}
        go = g.get("graph_options", {}) or {}
        raw = go.get("title") or ""
        if not raw:
            # A panel grid (gladder, qladder) keeps its title with the
            # grid: parted by the renderer, or still with the first plot.
            raw = ((go.get("panel_grid") or {}).get("raw") or {}).get(
                "title") or ""
        if not raw:
            first = ((g.get("plots") or [{}])[0] or {}).get("options") or {}
            raw = (first.get("cm") or {}).get("pg_raw_title") or ""
    if not raw:
        return ""
    text = _dash_graph_text_plain(_parse_textbox_opt(str(raw))[0])
    return " ".join(str(text).split())[:200]


def _dash_nb_measure(renderer, output_path):
    """The frame facts of the page *renderer* just drew to *output_path*
    (D-51-04.b, D-51-04.c): ``{"path", "width", "height", "per_width",
    "min_width", "title"}``.  A page of one fixed figure (an xsize()/ysize() box) with
    no KPI, filter or build title is shown at its own size; any other page
    stretches to the column at its graphs' ratio (a by() graph at its
    graph's ratio), with fixed rows for the title, subtitle, KPIs and a
    top filter bar; a layout(bs) page, which has no one layout root, is
    sized from the rows it lays out (:func:`_dash_nb_bs_size`, Q-5(a)); a
    page with no figure at all is 600 px high."""
    from bokeh.models import Plot
    spec = getattr(renderer, "master_spec", None) or {}
    graphs = spec.get("graphs", []) or []
    build = spec.get("build_options", {}) or {}
    kpis = spec.get("kpis", []) or []
    filters = build.get("filters") or []
    root = getattr(renderer, "_last_layout_root", None)
    models = [m for m, _i in _dash_layout_walk(root)]
    sized = [m for m in models if getattr(m, "_dash_nominal_px", None)]
    titled = bool(build.get("title"))
    out = {"path": os.path.realpath(output_path), "width": None,
           "height": 600, "per_width": 0.0, "min_width": 0,
           "title": _dash_nb_title(spec)}
    bs_rows = getattr(renderer, "_last_bs_rows", None)
    if root is None and bs_rows:
        per, band = _dash_nb_bs_size(bs_rows)
        band += (_DASH_NB_BS_TITLE_PX * titled
                 + _DASH_NB_BS_SUBTITLE_PX * bool(build.get("subtitle")))
        # F-3: sized at the lg breakpoint, so never laid out narrower.
        out.update(height=int(round(band)), per_width=per,
                   min_width=_DASH_BS_LG_FROM_PX)
        return out
    if len(sized) == 1 and sized[0].sizing_mode == "fixed" and \
            not kpis and not filters and not titled:
        w, h = sized[0]._dash_nominal_px
        out.update(width=int(w) + _DASH_NB_CHROME_PX,
                   height=int(h) + _DASH_NB_CHROME_PX)
        return out
    try:
        rows, cols = (int(v) for v in
                      str(build.get("layout") or "1 1").split()[:2])
        if rows < 1 or cols < 1:
            raise ValueError
    except ValueError:
        rows, cols = 1, 1
    band = (_DASH_NB_CHROME_PX + _DASH_NB_HEADER_PX * titled
            + _DASH_NB_HEADER_PX * bool(build.get("subtitle"))
            + _DASH_NB_KPI_PX * bool(kpis)
            + _DASH_NB_FILTER_PX * bool(
                filters and str(build.get("filterposition") or "")
                not in ("left", "right")))
    ratios = [float(m._dash_nominal_px[1]) / float(m._dash_nominal_px[0])
              for m in sized if m._dash_nominal_px[0]]
    if ratios:
        out.update(height=band, per_width=rows * max(ratios) / cols)
        return out
    by = [g for g in graphs if str(((g or {}).get("graph_options", {})
                                    or {}).get("by") or "").strip()]
    gs = next((m._dash_gsize for m in models if isinstance(m, Plot)
               and getattr(m, "_dash_gsize", None)), None)
    if by and gs is not None:
        gx, gy = gs
        box = _dash_graph_box_in(by[0].get("graph_options", {}) or {},
                                 gx, gy) or (gx, gy)
        out.update(height=band, per_width=float(box[1]) / float(box[0]))
    return out


def _dash_nb_bs_size(rows):
    """A layout(bs) page's grid height at a frame W px wide, as
    ``(per_width, px)``: ``per_width * W + px`` (WP-51 Q-5(a)).  *rows* is
    the page's ``_last_bs_rows``: per row, ``(model, span, is a KPI)``
    cells at the lg breakpoint (W of 992 px or more).  A cell of span s
    holds content ``(W - row) * s / 12 - pad`` wide: a stretching figure
    is that times its height-to-width ratio, a fixed one its own height, a
    by() grid its graph's ratio, a KPI card its cell's minimum height.  A
    row is as tall as its tallest cell at 1000 px; rows are a gap apart.
    Pure."""
    from bokeh.models import Plot
    per = band = 0.0
    for row in rows:
        best = None
        for model, span, kpi in row:
            cut = _DASH_NB_BS_ROW_PX * span / 12.0 + _DASH_NB_BS_CELL_PAD_PX
            models = [m for m, _i in _dash_layout_walk(model)]
            sized = [m for m in models
                     if getattr(m, "_dash_nominal_px", None)]
            gs = next((m._dash_gsize for m in models if isinstance(m, Plot)
                       and getattr(m, "_dash_gsize", None)), None)
            if kpi:
                cell = (0.0, float(dict(_DASH_KPI_CELL_MIN_PX)[
                    _cell_height_class(span)]))
            elif len(sized) == 1 and sized[0].sizing_mode == "fixed":
                cell = (0.0, float(sized[0]._dash_nominal_px[1]))
            elif sized:
                q = max(float(m._dash_nominal_px[1]) / m._dash_nominal_px[0]
                        for m in sized if m._dash_nominal_px[0])
                cell = (q * span / 12.0, -q * cut)
            elif gs is not None and gs[0]:
                q = float(gs[1]) / float(gs[0])
                cell = (q * span / 12.0, -q * cut)
            else:
                continue
            if best is None or cell[0] * 1000 + cell[1] > \
                    best[0] * 1000 + best[1]:
                best = cell
        if best is not None:
            per += best[0]
            band += best[1]
    n = sum(1 for row in rows if row)
    return per, band + _DASH_NB_BS_GAP_PX * max(n - 1, 0)


def _dash_nb_lines(title, saved):
    """The three lines a notebook page carries (TR-51-04.8, D-51-04.d):
    ``covered``, under the frame, shown alone where the frame is stripped
    (an untrusted notebook); ``plain``, the ``text/plain`` value exports
    and GitHub show; ``text``, the one line of ``$dash_nbdisplay`` text;
    ``missing``, what a shared graph shows in place of ``covered`` when
    the notebook's scripts run but the library is not in it.
    *saved* is the path saving() or dash build named, as dash.ado holds
    it, or "".  Pure."""
    base = 'dash graph "%s"' % title if title else "dash graph"
    if saved:
        base += ", saved to " + saved
    return {
        "covered": base + ".  Trust this notebook to see it: in Notebook 7, "
                   "File > Trust Notebook; in JupyterLab, Trust Notebook in "
                   "the command palette.",
        "plain": base + (".  Open the notebook in Jupyter, or the saved page "
                         "in a browser, to see it." if saved else
                         ".  Open the notebook in Jupyter to see it."),
        "text": base + ("." if saved else
                        " (not kept: give saving() to keep the page)."),
        "missing": base + ".  The plotting library is not in this notebook: "
                   "run %dash library in a cell, or run the notebook again.",
    }


def _dash_nb_queue(path, kind, mode):
    """Queue the page at *path* for the end of the cell (TR-51-04.5):
    *kind* ``"graph"`` (the one-line form) or ``"build"``, *mode*
    ``"shared"`` (drawn in the notebook's page, the library held once),
    ``"embed"`` (a sealed frame with its own library) or ``"text"``.  The page is read now, because a later
    preview may prune it; an unreadable page is queued as text.  Its size
    and title come from the last render when that drew *path*.  ``saved``
    is *path* exactly as dash.ado holds it for a build or a page saving()
    named, else "".  A cell shows its last graph only (NB-4): a graph
    replaces any graph queued before it, and builds are kept in order.
    Returns the characters read (0 in text mode); prints nothing, and
    registers the end-of-cell callback (:func:`_dash_nb_hook`)."""
    if kind not in ("graph", "build") or \
            mode not in ("shared", "embed", "text"):
        raise ValueError("dash: a notebook page is a graph or a build, "
                         "shown shared, embedded or as text")
    last = _DASH_NB_STATE.get("last") or {}
    if last.get("path") != os.path.realpath(path):
        last = {}
    entry = {"kind": kind, "mode": mode,
             "title": last.get("title", ""),
             "width": last.get("width"),
             "height": last.get("height", 600),
             "per_width": last.get("per_width", 0.0),
             "min_width": last.get("min_width", 0),
             "saved": path if (kind == "build"
                               or not _dash_chosen_path(path)) else "",
             "page": None}
    if mode in ("shared", "embed"):
        try:
            with open(path, encoding="utf-8") as fh:
                entry["page"] = fh.read()
        except OSError:
            entry["mode"] = "text"
    if kind == "graph":
        _DASH_NB_STATE["queue"] = [e for e in _DASH_NB_STATE["queue"]
                                   if e["kind"] != "graph"]
    _DASH_NB_STATE["queue"].append(entry)
    _dash_nb_hook()
    return len(entry["page"] or "")


def _dash_nb_flush():
    """Show the queued pages in the cell's output and empty the queue
    (TR-51-04.6, NB-4); returns how many were shown: the cell's last
    graph, then every build page in order (M9).  The queue is taken before
    the first display, so a display that raises never shows a page twice;
    an empty queue returns 0 without importing anything.  A shared page
    is a block in the notebook's page (:func:`_dash_nb_shared_html`),
    after the library parts and code strings its cell must hold
    (:func:`_dash_nb_carry`); one that cannot be shared (a map-tile page)
    is embedded.  An embedded
    page carries its covered line and its ``text/plain`` line; text mode
    shows the one line, as text and as an escaped ``<div>``.  Each goes
    out as a display bundle (counted by no output rate limit), never
    printed."""
    q, _DASH_NB_STATE["queue"] = _DASH_NB_STATE["queue"], []
    if not q:
        return 0
    from IPython.display import display
    q = ([e for e in q if e["kind"] == "graph"]
         + [e for e in q if e["kind"] != "graph"])
    cell, run = _dash_nb_cell()
    for e in q:
        lines = _dash_nb_lines(e["title"], e["saved"])
        parts = _dash_nb_parts(e["page"]) if e["mode"] == "shared" else None
        if e["mode"] == "shared" and not _dash_nb_needs_frame(parts):
            codes = _dash_nb_strip_codes(parts["doc"])
            keys = [_dash_nb_digest(t) for t in parts["libs"]]
            pre = _dash_nb_carry(
                [(k, t, keys[0] if i else "")
                 for i, (k, t) in enumerate(zip(keys, parts["libs"]))],
                codes, cell, run)
            bundle = {"text/html": pre + _dash_nb_shared_html(
                          parts, e["width"], e["height"], e["title"],
                          lines["covered"], lines["missing"],
                          per_width=e["per_width"],
                          min_width=e.get("min_width", 0)),
                      "text/plain": lines["plain"]}
        elif e["mode"] in ("shared", "embed"):
            bundle = {"text/html": _dash_nb_frame_html(
                          e["page"], e["width"], e["height"], e["title"],
                          lines["covered"], per_width=e["per_width"],
                          min_width=e.get("min_width", 0)),
                      "text/plain": lines["plain"]}
        else:
            bundle = {"text/plain": lines["text"],
                      "text/html": '<div class="dash-nb-text">'
                      + html.escape(lines["text"], quote=True) + "</div>"}
        display(bundle, raw=True)
    return len(q)


def _dash_nb_hook():
    """Register the end-of-cell flush on the kernel's shell once
    (TR-51-04.7; ``_dash_nb_hooked`` marks the shell).  The callback names
    no module global: it finds ``_dash_nb_flush`` in
    ``sys.modules["_dash_render_export"]`` when it fires, because dash.ado
    replaces that module when the file changes and a process-wide hook
    must not keep the old one (f8f6c54)."""
    import sys
    m = sys.modules.get("IPython")
    if m is None:
        return None
    try:
        ip = m.get_ipython()
    except Exception:
        return None
    if ip is None or getattr(ip, "events", None) is None or \
            getattr(ip, "_dash_nb_hooked", False):
        return None

    def _cb():
        import sys
        fn = getattr(sys.modules.get("_dash_render_export"), "_dash_nb_flush",
                     None)
        if fn is not None:
            fn()
    ip.events.register("post_execute", _cb)
    ip._dash_nb_hooked = True
    return None
