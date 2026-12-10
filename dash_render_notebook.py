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
    and GitHub show; ``text``, the one line of ``$dash_nbdisplay`` text.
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
    }


def _dash_nb_queue(path, kind, mode):
    """Queue the page at *path* for the end of the cell (TR-51-04.5):
    *kind* ``"graph"`` (the one-line form) or ``"build"``, *mode*
    ``"embed"`` or ``"text"``.  The page is read now, because a later
    preview may prune it; an unreadable page is queued as text.  Its size
    and title come from the last render when that drew *path*.  ``saved``
    is *path* exactly as dash.ado holds it for a build or a page saving()
    named, else "".  A cell shows its last graph only (NB-4): a graph
    replaces any graph queued before it, and builds are kept in order.
    Returns the characters read (0 in text mode); prints nothing, and
    registers the end-of-cell callback (:func:`_dash_nb_hook`)."""
    if kind not in ("graph", "build") or mode not in ("embed", "text"):
        raise ValueError("dash: a notebook page is a graph or a build, "
                         "shown embedded or as text")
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
    if mode == "embed":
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
    an empty queue returns 0 without importing anything.  An embedded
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
    for e in q:
        lines = _dash_nb_lines(e["title"], e["saved"])
        if e["mode"] == "embed":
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
