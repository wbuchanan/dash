"""WP-51 NB-3 and NB-4: a dash page shown inside a Jupyter kernel.

dash_render.py's ``_dash_nb_*`` helpers decide whether a kernel runs
Stata, size and title the sealed frame a page is shown in, queue the page
while Stata runs and show it once the cell is done
(.ultraplan/sections/section-51-04-inline-display.md, TR-51-04.1..8).
Fakes only: a ``types.ModuleType("IPython")`` with ``get_ipython``, a
recording ``IPython.display``, a fake shell and a fake ``pystata.config``,
each installed with ``monkeypatch.setitem(sys.modules, ...)``.  No
IPython is needed, so this runs in every tier (PD-51.9).
"""
import html
import os
import re
import sys
import types
import warnings

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402


# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------
class _Events:
    def __init__(self):
        self.registered = []

    def register(self, name, fn):
        self.registered.append((name, fn))


def _shell(kernel=True, events=True):
    sh = types.SimpleNamespace()
    if kernel:
        sh.kernel = object()
    if events:
        sh.events = _Events()
    return sh


def _no_ipython(monkeypatch):
    for k in [k for k in sys.modules if k == "IPython" or
              k.startswith("IPython.")]:
        monkeypatch.delitem(sys.modules, k)


def _ipython(monkeypatch, shell=None, raises=False, no_getter=False):
    """A fake IPython whose ``get_ipython`` returns *shell* (or raises)."""
    _no_ipython(monkeypatch)
    mod = types.ModuleType("IPython")
    if not no_getter:
        def get_ipython():
            if raises:
                raise RuntimeError("no shell")
            return shell
        mod.get_ipython = get_ipython
    shown = []
    disp = types.ModuleType("IPython.display")

    def display(obj, raw=False):
        shown.append((obj, raw))
    disp.display = display
    mod.display = disp
    monkeypatch.setitem(sys.modules, "IPython", mod)
    monkeypatch.setitem(sys.modules, "IPython.display", disp)
    return shown


@pytest.fixture
def state(monkeypatch):
    """A fresh queue and frame record for each test."""
    st = {"last": None, "queue": []}
    monkeypatch.setattr(dr, "_DASH_NB_STATE", st)
    return st


# ---------------------------------------------------------------------------
# TR-51-04.1, TR-51-04.2
# ---------------------------------------------------------------------------
class TestKernel:
    def test_detection(self, monkeypatch):
        rows = [
            ("no IPython", None, False),
            ("get_ipython() is None", {"shell": None}, False),
            ("a shell without kernel", {"shell": _shell(kernel=False)}, False),
            ("a shell with kernel", {"shell": _shell()}, True),
            ("get_ipython raises", {"shell": _shell(), "raises": True}, False),
            ("no get_ipython", {"no_getter": True}, False),
        ]
        for why, kw, want in rows:
            if kw is None:
                _no_ipython(monkeypatch)
            else:
                _ipython(monkeypatch, **kw)
            assert dr._dash_nb_kernel() is want, why

    def test_never_imports_ipython(self, monkeypatch):
        _no_ipython(monkeypatch)
        assert dr._dash_nb_kernel() is False
        assert "IPython" not in sys.modules


class TestGrshow:
    def test_rows(self, monkeypatch):
        monkeypatch.delitem(sys.modules, "pystata.config", raising=False)
        assert dr._dash_nb_grshow() is True
        cfg = types.ModuleType("pystata.config")
        monkeypatch.setitem(sys.modules, "pystata.config", cfg)
        for stconfig, want in (({}, True), ({"grshow": True}, True),
                               ({"grshow": False}, False), (None, True)):
            cfg.stconfig = stconfig
            assert dr._dash_nb_grshow() is want, stconfig


# ---------------------------------------------------------------------------
# TR-51-04.3
# ---------------------------------------------------------------------------
_FRAME = ('<div class="dash-nb" style="overflow-x:auto;max-width:100%">'
          '<div style="position:relative;{box}"><span style="position:'
          'absolute;top:0;left:0;padding:4px 0;color:#565656;font:13px/1.4 '
          'sans-serif">{line}</span><iframe title="{title}" sandbox="allow-'
          'scripts allow-downloads allow-popups" style="position:absolute;'
          'top:0;left:0;width:100%;height:100%;border:0;background:#fff" '
          'srcdoc="{page}"></iframe></div></div>')


class TestFrame:
    def test_exact_markup(self):
        rows = [
            ((592, 400, 0.0), "width:592px;height:400px"),
            ((None, 16, 0.0), "width:100%;height:16px"),
            # Flipped: was "width:100%;height:0;padding-bottom:calc(75.0000%
            # + 16px)"; the front-ends' sanitizer drops a calc() padding
            # from an untrusted output, which clipped the covered line.
            ((None, 16, 0.75),
             "width:100%;height:16px;padding-bottom:75.0000%;"
             "box-sizing:content-box"),
        ]
        for (w, h, pw), box in rows:
            got = dr._dash_nb_frame_html("<p>x</p>", w, h, "T", "L",
                                         per_width=pw)
            assert got == _FRAME.format(box=box, line="L", title="T",
                                        page="&lt;p&gt;x&lt;/p&gt;"), box
            assert "\n" not in got

    def test_a_bs_frame_is_never_narrower_than_lg(self):
        """F-3 (20nov2026): a layout(bs) page is sized at Bootstrap's lg
        breakpoint, so its box sits in a block at least *min_width* px
        wide, which a narrower column scrolls sideways; the padding is a
        share of that block's width.  A fixed page ignores min_width."""
        box = ("width:100%;height:11px;padding-bottom:30.0000%;"
               "box-sizing:content-box")
        got = dr._dash_nb_frame_html("<p>x</p>", None, 11, "T", "L",
                                     per_width=0.3, min_width=992)
        want = _FRAME.format(box=box, line="L", title="T",
                             page="&lt;p&gt;x&lt;/p&gt;").replace(
            'max-width:100%">', 'max-width:100%"><div style="min-width:'
            '992px">', 1) + "</div>"
        assert got == want
        fixed = dr._dash_nb_frame_html("<p>x</p>", 592, 400, "T", "L",
                                       min_width=992)
        assert "min-width" not in fixed

    def test_a_negative_band_without_calc(self):
        """Regression (F-3, 20nov2026): a bs page's band is negative when
        its rows are shorter than their share of the width (-17 px for one
        span-12 graph); height:-17px is invalid CSS, so the frame was 17
        px taller than its page.  Without calc(), which the sanitizer
        drops: the box's block is narrowed by c = 17 / 0.75 px, so 75% of
        it is 0.75 W - 17, and the box's negative margin widens it back."""
        got = dr._dash_nb_frame_html("<p>x</p>", None, -17, "T", "L",
                                     per_width=0.75)
        box = ("height:0;padding-bottom:75.0000%;margin-right:-22.67px;"
               "box-sizing:content-box")
        want = _FRAME.format(box=box, line="L", title="T",
                             page="&lt;p&gt;x&lt;/p&gt;").replace(
            'max-width:100%">', 'max-width:100%"><div style="padding-'
            'right:22.67px">', 1) + "</div>"
        assert got == want
        assert "calc(" not in got and "height:-" not in got

    def test_escaping(self):
        page = ('<!doctype html><p title="a">\'&amp;</p>'
                '<iframe></iframe></html>')
        got = dr._dash_nb_frame_html(page, None, 600, "t", "l")
        m = re.search(r'srcdoc="([^"]*)"', got)
        assert html.unescape(m.group(1)) == page
        assert got.count("<iframe") == 1 and got.count("</iframe>") == 1

    def test_sandbox(self):
        got = dr._dash_nb_frame_html("p", None, 600, "t", "l")
        assert re.findall(r'sandbox="([^"]*)"', got) == [
            "allow-scripts allow-downloads allow-popups"]
        assert "allow-same-origin" not in got

    def test_title(self):
        got = dr._dash_nb_frame_html("p", None, 600, 'a "b" <c>', "l<&")
        assert 'title="a &quot;b&quot; &lt;c&gt;"' in got
        assert ">l&lt;&amp;</span>" in got
        assert 'title="dash graph"' in dr._dash_nb_frame_html(
            "p", None, 600, "", "l")


# ---------------------------------------------------------------------------
# TR-51-04.4: size and title
# ---------------------------------------------------------------------------
def _fig(nominal=None, mode="stretch_width", gsize=None):
    from bokeh.plotting import figure
    f = figure(sizing_mode=mode, width=300, height=200)
    if nominal is not None:
        f._dash_nominal_px = nominal
    if gsize is not None:
        f._dash_gsize = gsize
    return f


def _renderer(root, graphs=None, build=None, kpis=None):
    spec = {"graphs": graphs if graphs is not None else [{}],
            "build_options": build or {}}
    if kpis:
        spec["kpis"] = kpis
    return types.SimpleNamespace(_last_layout_root=root, master_spec=spec)


class TestMeasure:
    def test_rows(self, tmp_path):
        from bokeh.layouts import column, gridplot
        from bokeh.models import Div, TabPanel, Tabs
        out = str(tmp_path / "p.html")
        # The constants as fitted in headless Chrome (51-04-10).
        C, H, K, F = (dr._DASH_NB_CHROME_PX, dr._DASH_NB_HEADER_PX,
                      dr._DASH_NB_KPI_PX, dr._DASH_NB_FILTER_PX)
        g1 = [{"graph_options": {"title": '"One  graph"'}}]
        rows = [
            ("one fixed figure",
             _renderer(_fig((576, 384), "fixed"), g1),
             (576 + C, 384 + C, 0.0, "One graph")),
            ("one stretching figure",
             _renderer(_fig((528, 384)), g1),
             (None, C, 384 / 528, "One graph")),
            # A panel grid's title is the grid's (WP-54 54-12): as the
            # command stores it, and as the renderer has parted it.
            ("a ladder as stored",
             _renderer(_fig((528, 384)), [{"graph_options": {}, "plots": [
                 {"options": {"cm": {"pg_raw_title": '"A  ladder"'}}}]}]),
             (None, C, 384 / 528, "A ladder")),
            ("a ladder as parted",
             _renderer(_fig((528, 384)), [{"graph_options": {
                 "panel_grid": {"raw": {"title": '"A ladder"'}}}}]),
             (None, C, 384 / 528, "A ladder")),
            ("a 2x2 titled build",
             _renderer(gridplot([[_fig((528, 384)), _fig((528, 396))],
                                 [_fig((528, 384)), _fig((528, 384))]]),
                       [{}, {}, {}, {}],
                       {"layout": "2 2", "title": '"B"'}),
             (None, C + H, 2 * (396 / 528) / 2, "B")),
            ("a gridplot in a row",
             _renderer(gridplot([[_fig((528, 384)), _fig((528, 384))]]),
                       [{}, {}], {"layout": "1 2"}),
             (None, C, 384 / 528 / 2, "")),
            ("tabs",
             _renderer(Tabs(tabs=[TabPanel(child=_fig((528, 264)),
                                           title="a")]), [{}, {}]),
             (None, C, 0.5, "")),
            ("KPI only",
             _renderer(column(Div(text="k")), [], kpis=[{"name": "k"}]),
             (None, 600, 0.0, "")),
            ("titled build, subtitle, a KPI and a top filter",
             _renderer(column(Div(text="k"), _fig((528, 384))), [{}],
                       {"title": "T", "subtitle": "S",
                        "filters": [{"varname": "x"}],
                        "filterposition": "top"},
                       kpis=[{"name": "k"}]),
             (None, C + H + H + K + F, 384 / 528, "T")),
            ("a left filter adds no band",
             _renderer(_fig((528, 384)), [{}, {}],
                       {"filters": [{"varname": "x"}],
                        "filterposition": "left"}),
             (None, C, 384 / 528, "")),
            ("an untitled graph",
             _renderer(_fig((528, 384)), [{"graph_options": {}}]),
             (None, C, 384 / 528, "")),
            ("a by() graph",
             _renderer(gridplot([[_fig(gsize=(5.5, 4.0)),
                                  _fig(gsize=(5.5, 4.0))]]),
                       [{"graph_options": {"by": "foreign"}}]),
             (None, C, 4.0 / 5.5, "")),
            ("a by() graph with xsize() and ysize()",
             _renderer(gridplot([[_fig(gsize=(5.5, 4.0))]]),
                       [{"graph_options": {"by": "foreign", "xsize": "6",
                                           "ysize": "3"}}]),
             (None, C, 0.5, "")),
            ("a long title with a newline is folded and cut",
             _renderer(_fig((528, 384)),
                       [{"graph_options": {"title": '"' + "a\nb " * 100 +
                                           '"'}}]),
             (None, C, 384 / 528, ("a b " * 100).strip()[:200])),
        ]
        for why, ren, (w, h, pw, title) in rows:
            got = dr._dash_nb_measure(ren, out)
            assert got["path"] == os.path.realpath(out), why
            assert (got["width"], got["height"], got["title"]) == \
                (w, h, title), why
            assert got["per_width"] == pytest.approx(pw), why
            # F-3: only a layout(bs) page sets a least frame width.
            assert got["min_width"] == 0, why

    def test_a_bs_page(self, tmp_path):
        """WP-51 Q-5(a): a layout(bs) page has no layout root; its frame
        is sized from the rows the page lays out, at the lg breakpoint
        (a frame 992 px wide or more), not 600 px high.  A cell of span s
        is (W - row) * s / 12 - pad wide; rows are gap apart."""
        from bokeh.models import Div
        out = str(tmp_path / "p.html")
        R, P, G = (dr._DASH_NB_BS_ROW_PX, dr._DASH_NB_BS_CELL_PAD_PX,
                   dr._DASH_NB_BS_GAP_PX)
        T, S = dr._DASH_NB_BS_TITLE_PX, dr._DASH_NB_BS_SUBTITLE_PX
        r = 384 / 528

        def cut(s, q=r):
            return q * (R * s / 12 + P)

        def bs(rows, build=None):
            ren = _renderer(None, [{}, {}], dict({"layout": "bs"},
                                                 **(build or {})))
            ren._last_bs_rows = rows
            return ren

        f = _fig
        rows = [
            ("one figure, span 12", bs([[(f((528, 384)), 12, False)]]),
             (r, -cut(12))),
            ("two figures side by side, titled",
             bs([[(f((528, 384)), 6, False), (f((528, 384)), 6, False)]],
                {"title": '"B"'}),
             (r / 2, T - cut(6))),
            ("two rows, a subtitle",
             bs([[(f((528, 384)), 6, False), (f((528, 384)), 6, False)],
                 [(f((528, 384)), 6, False)]],
                {"title": '"B"', "subtitle": '"S"'}),
             (r, T + S + G - 2 * cut(6))),
            ("a KPI row over a figure",
             bs([[(Div(text="k"), 3, True)] * 4,
                 [(f((528, 384)), 12, False)]]),
             (r, dict(dr._DASH_KPI_CELL_MIN_PX)["sm"] + G - cut(12))),
            ("a fixed figure", bs([[(f((576, 384), "fixed"), 12, False)]]),
             (0.0, 384)),
            ("the taller of two cells sets the row",
             bs([[(f((528, 264)), 6, False), (f((528, 528)), 6, False)]]),
             (0.5, -cut(6, 1.0))),
        ]
        for why, ren, (pw, band) in rows:
            got = dr._dash_nb_measure(ren, out)
            assert got["width"] is None, why
            assert got["per_width"] == pytest.approx(pw), why
            assert got["height"] == round(band), why
            # F-3: the frame is never narrower than the lg breakpoint.
            assert got["min_width"] == dr._DASH_BS_LG_FROM_PX == 992, why

    def test_main_body_records_in_the_export_module(self, monkeypatch,
                                                    tmp_path):
        import default_axes_helpers as tda
        _tag, sp, dp = tda._write(tda._spec(tda._SC))
        for kernel in (True, False):
            fake = types.ModuleType("_dash_render_export")
            fake._DASH_NB_STATE = {"last": None, "queue": []}
            fake._dash_nb_kernel = (lambda k=kernel: k)
            monkeypatch.setitem(sys.modules, "_dash_render_export", fake)
            out = str(tmp_path / ("p%d.html" % kernel))
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dr._dash_main_body(sp, dp, out, "standalone", None, False,
                                   False)
            last = fake._DASH_NB_STATE["last"]
            if kernel:
                assert last["path"] == os.path.realpath(out)
                assert last["width"] is None and last["per_width"] > 0
            else:
                assert last is None


# ---------------------------------------------------------------------------
# TR-51-04.5: the queue
# ---------------------------------------------------------------------------
def _page_file(tmp_path, name="p.html", text="<html>page é</html>"):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return str(p), text


class TestQueue:
    def test_reads_bytes_now(self, state, monkeypatch, tmp_path):
        _no_ipython(monkeypatch)
        path, text = _page_file(tmp_path)
        n = dr._dash_nb_queue(path, "graph", "embed")
        os.unlink(path)
        assert n == len(text)
        (entry,) = state["queue"]
        assert entry["page"] == text and entry["mode"] == "embed"

    def test_bad_kind_or_mode(self, state, tmp_path):
        path, _ = _page_file(tmp_path)
        for kind, mode in (("graphs", "embed"), ("graph", "browser"),
                           ("graph", "notshared"), ("", "")):
            with pytest.raises(ValueError):
                dr._dash_nb_queue(path, kind, mode)
        assert state["queue"] == []

    def test_unreadable_page_turns_to_text(self, state, monkeypatch,
                                           tmp_path):
        _no_ipython(monkeypatch)
        assert dr._dash_nb_queue(str(tmp_path / "gone.html"), "graph",
                                 "embed") == 0
        (entry,) = state["queue"]
        assert entry["mode"] == "text" and entry["page"] is None

    def test_calls_the_hook(self, state, monkeypatch, tmp_path):
        calls = []
        monkeypatch.setattr(dr, "_dash_nb_hook", lambda: calls.append(1))
        path, _ = _page_file(tmp_path)
        assert dr._dash_nb_queue(path, "build", "text") == 0
        assert calls == [1]
        assert state["queue"][0]["page"] is None

    def test_saved_is_the_path_as_given(self, state, monkeypatch, tmp_path):
        _no_ipython(monkeypatch)
        monkeypatch.chdir(tmp_path)
        _page_file(tmp_path, "q.html")
        prev = tmp_path / dr._dash_root_name() / "previews"
        prev.mkdir(parents=True)
        pp, _ = _page_file(prev, "q1.html")
        rows = [("q.html", "graph", "q.html"),
                (pp, "graph", ""),
                (pp, "build", pp),
                ("q.html", "build", "q.html")]
        for path, kind, saved in rows:
            state["queue"] = []
            dr._dash_nb_queue(path, kind, "text")
            assert state["queue"][0]["saved"] == saved, (path, kind)

    def test_uses_the_measured_frame(self, state, monkeypatch, tmp_path):
        _no_ipython(monkeypatch)
        path, _ = _page_file(tmp_path)
        state["last"] = {"path": os.path.realpath(path), "width": 592,
                         "height": 400, "per_width": 0.0, "title": "T"}
        dr._dash_nb_queue(path, "graph", "embed")
        other, _ = _page_file(tmp_path, "o.html")
        dr._dash_nb_queue(other, "build", "embed")
        a, b = state["queue"][-2:]
        assert (a["width"], a["height"], a["title"]) == (592, 400, "T")
        assert (b["width"], b["height"], b["per_width"], b["title"]) == \
            (None, 600, 0.0, "")
        # F-3: a measured bs page's least width rides on its entry.
        assert b["min_width"] == 0
        bs, _ = _page_file(tmp_path, "bs.html")
        state["last"] = {"path": os.path.realpath(bs), "width": None,
                         "height": 11, "per_width": 0.3, "title": "B",
                         "min_width": 992}
        dr._dash_nb_queue(bs, "build", "embed")
        assert state["queue"][-1]["min_width"] == 992


# ---------------------------------------------------------------------------
# TR-51-04.6, TR-51-04.7
# ---------------------------------------------------------------------------
class TestFlush:
    def test_order_and_empties(self, state, monkeypatch, tmp_path):
        shown = _ipython(monkeypatch, _shell(events=False))
        pages = []
        for i, kind in enumerate(("graph", "build", "build")):
            path, text = _page_file(tmp_path, "p%d.html" % i,
                                    "<p>page %d</p>" % i)
            pages.append(text)
            dr._dash_nb_queue(path, kind, "embed")
        assert dr._dash_nb_flush() == 3
        assert state["queue"] == []
        assert [raw for _b, raw in shown] == [True] * 3
        for (bundle, _raw), text in zip(shown, pages):
            assert set(bundle) == {"text/html", "text/plain"}
            assert html.escape(text, quote=True) in bundle["text/html"]
        assert dr._dash_nb_flush() == 0

    def test_empty_is_a_no_op(self, state, monkeypatch):
        _no_ipython(monkeypatch)
        assert dr._dash_nb_flush() == 0
        assert "IPython" not in sys.modules


class TestHook:
    def test_registered_once(self, monkeypatch):
        sh = _shell()
        _ipython(monkeypatch, sh)
        dr._dash_nb_hook()
        dr._dash_nb_hook()
        assert [n for n, _fn in sh.events.registered] == ["post_execute"]
        assert sh._dash_nb_hooked is True

    def test_resolves_the_live_module(self, monkeypatch):
        sh = _shell()
        _ipython(monkeypatch, sh)
        dr._dash_nb_hook()
        (_n, cb), = sh.events.registered
        calls = []
        fake = types.ModuleType("_dash_render_export")
        fake._dash_nb_flush = lambda: calls.append("fake")
        monkeypatch.setitem(sys.modules, "_dash_render_export", fake)
        cb()
        assert calls == ["fake"]
        monkeypatch.delitem(sys.modules, "_dash_render_export")
        cb()                      # no module: nothing, no error
        assert calls == ["fake"]

    def test_no_shell(self, monkeypatch):
        _no_ipython(monkeypatch)
        assert dr._dash_nb_hook() is None
        _ipython(monkeypatch, None)
        assert dr._dash_nb_hook() is None
        sh = _shell(events=False)
        _ipython(monkeypatch, sh)
        dr._dash_nb_hook()
        assert not hasattr(sh, "_dash_nb_hooked")


# ---------------------------------------------------------------------------
# A-3 (b): the toolbar of a page rendered in a kernel is always shown
# ---------------------------------------------------------------------------
def _sfi(monkeypatch, value):
    sfi = types.ModuleType("sfi")
    sfi.Macro = types.SimpleNamespace(
        getGlobal=lambda name: value if name == "dash_nbdisplay" else "")
    monkeypatch.setitem(sys.modules, "sfi", sfi)


def _grid_toolbars(renderer):
    from bokeh.models import GridPlot
    return [m.toolbar.autohide
            for m, inside in dr._dash_layout_walk(renderer._last_layout_root)
            if isinstance(m, GridPlot) and not inside]


class TestKernelToolbar:
    def test_autohide_on_in_a_kernel(self, monkeypatch):
        # Flipped: was test_autohide_off_in_a_kernel, which wanted [False]
        # for a kernel's embed and text pages (A-3 (b)).  The always-shown
        # toolbar covered the title in a page's top-right corner in a
        # notebook frame (G3 recheck, 20nov2026), so a kernel's page hides
        # it until the pointer is over it, as a browser page does (D67;
        # index Q-12).  test_the_rows' rows, which read the removed
        # _dash_nb_autohide, are folded in here.
        import default_axes_helpers as tda
        rows = [("no kernel", None, None),
                ("a kernel, no global", _shell(), None),
                ("a kernel, embed", _shell(), ""),
                ("a kernel, text", _shell(), "text"),
                ("a kernel, browser", _shell(), "browser"),
                ("a shell with no kernel", _shell(kernel=False), "")]
        for why, sh, mode in rows:
            if sh is None:
                _no_ipython(monkeypatch)
            else:
                _ipython(monkeypatch, sh)
            if mode is None:
                monkeypatch.delitem(sys.modules, "sfi", raising=False)
            else:
                _sfi(monkeypatch, mode)
            r = tda._saved(tda._spec(tda._SC))
            assert _grid_toolbars(r) == [True], why


class TestRerenderScript:
    def test_every_saved_page_carries_it_by_hash(self):
        import default_axes_helpers as tda
        _tag, sp, dp = tda._write(tda._spec(tda._SC))
        bs = tda._spec(tda._SC)
        bs["build_options"]["layout"] = "bs"
        _tag2, sp2, dp2 = tda._write(bs)
        for s, d in ((sp, dp), (sp2, dp2)):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                page = dr.DashRenderer(s, d).render()
            assert page.count(dr._DASH_TOOLBAR_RERENDER_SCRIPT) == 1
            (h,) = dr._dash_script_hashes(dr._DASH_TOOLBAR_RERENDER_SCRIPT)
            assert "'sha256-%s'" % h in page.split("</head>", 1)[0]


# ---------------------------------------------------------------------------
# NB-4: the end-of-cell rule, the lines, text mode (TR-51-04.5, .6, .8)
# ---------------------------------------------------------------------------
_TRUST = ("  Trust this notebook to see it: in Notebook 7, File > Trust "
          "Notebook; in JupyterLab, Trust Notebook in the command palette.")


class TestRule:
    def test_last_graph_then_builds(self, state, monkeypatch, tmp_path):
        shown = _ipython(monkeypatch, _shell(events=False))
        for name, kind in (("A", "graph"), ("B", "build"), ("C", "graph"),
                           ("D", "build")):
            path, _ = _page_file(tmp_path, name + ".html", "<p>%s</p>" % name)
            dr._dash_nb_queue(path, kind, "embed")
        assert [e["kind"] for e in state["queue"]] == ["build", "graph",
                                                       "build"]
        assert dr._dash_nb_flush() == 3
        got = [re.search(r"&lt;p&gt;(\w)&lt;/p&gt;", b["text/html"]).group(1)
               for b, _raw in shown]
        assert got == ["C", "B", "D"]
        assert state["queue"] == []

    def test_lines(self):
        rows = [
            ("a titled preview", "T", "", 'dash graph "T"', False),
            ("an untitled preview", "", "", "dash graph", False),
            ("a relative saving() page", "", "q.html",
             "dash graph, saved to q.html", True),
            ("a build", "B", "/x/b.html", 'dash graph "B", saved to /x/b.html',
             True),
        ]
        for why, title, saved, base, named in rows:
            got = dr._dash_nb_lines(title, saved)
            assert got["covered"] == base + "." + _TRUST, why
            assert got["plain"] == base + (
                ".  Open the notebook in Jupyter, or the saved page in a "
                "browser, to see it." if named else
                ".  Open the notebook in Jupyter to see it."), why
            assert got["text"] == base + (
                "." if named else
                " (not kept: give saving() to keep the page)."), why
            assert got["missing"] == base + (
                ".  The plotting library is not in this notebook: run "
                "%dash library in a cell, or run the notebook again."), why

    def test_embed_bundle_carries_the_lines(self, state, monkeypatch,
                                            tmp_path):
        shown = _ipython(monkeypatch, _shell(events=False))
        monkeypatch.chdir(tmp_path)
        _page_file(tmp_path, "q.html")
        state["last"] = {"path": os.path.realpath("q.html"), "width": None,
                         "height": 16, "per_width": 0.5, "title": "T"}
        dr._dash_nb_queue("q.html", "graph", "embed")
        dr._dash_nb_flush()
        ((bundle, raw),) = shown
        lines = dr._dash_nb_lines("T", "q.html")
        assert raw is True and bundle["text/plain"] == lines["plain"]
        assert ">" + html.escape(lines["covered"], quote=True) + "</span>" \
            in bundle["text/html"]
        assert 'title="T"' in bundle["text/html"]
        assert "min-width" not in bundle["text/html"]

    def test_a_bs_bundle_keeps_its_least_width(self, state, monkeypatch,
                                               tmp_path):
        # F-3 (20nov2026): the flush hands the entry's min_width on.
        shown = _ipython(monkeypatch, _shell(events=False))
        monkeypatch.chdir(tmp_path)
        _page_file(tmp_path, "b.html")
        state["last"] = {"path": os.path.realpath("b.html"), "width": None,
                         "height": 11, "per_width": 0.3, "title": "B",
                         "min_width": 992}
        dr._dash_nb_queue("b.html", "build", "embed")
        dr._dash_nb_flush()
        ((bundle, _raw),) = shown
        assert '<div style="min-width:992px"><div style="position:' \
            'relative;' in bundle["text/html"]

    def test_text_mode(self, state, monkeypatch, tmp_path):
        shown = _ipython(monkeypatch, _shell(events=False))
        gone = str(tmp_path / "never.html")
        state["last"] = {"path": os.path.realpath(gone), "width": None,
                         "height": 600, "per_width": 0.0,
                         "title": '<b>&"'}
        assert dr._dash_nb_queue(gone, "graph", "text") == 0
        assert state["queue"][0]["page"] is None
        assert dr._dash_nb_flush() == 1
        text = dr._dash_nb_lines('<b>&"', gone)["text"]
        assert shown == [({"text/plain": text,
                           "text/html": '<div class="dash-nb-text">'
                           + html.escape(text, quote=True) + "</div>"},
                          True)]
        assert '<b>&"' in text and "&lt;b&gt;&amp;&quot;" in \
            shown[0][0]["text/html"]

    def test_raising_display_never_repeats(self, state, monkeypatch,
                                           tmp_path):
        _ipython(monkeypatch, _shell(events=False))

        def boom(obj, raw=False):
            raise RuntimeError("display failed")
        monkeypatch.setattr(sys.modules["IPython.display"], "display", boom)
        path, _ = _page_file(tmp_path)
        dr._dash_nb_queue(path, "graph", "embed")
        with pytest.raises(RuntimeError):
            dr._dash_nb_flush()
        assert state["queue"] == []
        assert dr._dash_nb_flush() == 0


# ---------------------------------------------------------------------------
# WP-61: shared mode -- the graph drawn in the notebook's page, the library
# and each of dash's code strings held once
# ---------------------------------------------------------------------------
_CODE = "/* dash */ " + "cb_obj.change.emit(); " * 12


def _bokeh_page(tiles=False, code=_CODE):
    """A saved page of one figure with two callbacks sharing *code*, as
    Bokeh writes it (the one-root form); *tiles* adds a map-tile layer."""
    from bokeh.embed import file_html
    from bokeh.models import CustomJS, WMTSTileSource
    from bokeh.plotting import figure
    from bokeh.resources import INLINE
    p = figure(width=300, height=200, title="T")
    p.scatter([1, 2, 3], [3, 1, 2])
    p.x_range.js_on_change("start", CustomJS(code=code))
    p.y_range.js_on_change("start", CustomJS(code=code))
    p.js_on_event("tap", CustomJS(code="console.log('</script>&<b>')"))
    if tiles:
        p.add_tile(WMTSTileSource(url="https://tiles.invalid/{Z}/{X}/{Y}"))
    return file_html(p, INLINE)


def _grid_page(page):
    """*page* rewritten to the grid form: the document as a JavaScript
    string, as dash's own template writes a dash build page."""
    import json
    doc = re.search(r'<script type="application/json"[^>]*>(.*?)</script>',
                    page, re.S)
    text = html.escape(json.dumps(json.loads(html.unescape(doc.group(1)))),
                       quote=True).replace("\\", "\\\\")
    out = page.replace(doc.group(0), "")
    return re.sub(r"const docs_json = .*?;\n(\s*const render_items)",
                  lambda m: "const docs_json = '%s';\n%s" % (text, m.group(1)),
                  out, count=1, flags=re.S)


@pytest.fixture(scope="module")
def pages():
    plain = _bokeh_page()
    return {"plain": plain, "grid": _grid_page(plain),
            "tiles": _bokeh_page(tiles=True)}


def _cell_shell(cell, run):
    sh = _shell(events=False)
    sh.get_parent = lambda: {"metadata": {"cellId": cell},
                             "header": {"msg_id": run}}
    return sh


class TestShared:
    def test_parts_of_both_forms_hold_the_same_document(self, pages):
        a, b = dr._dash_nb_parts(pages["plain"]), \
            dr._dash_nb_parts(pages["grid"])
        assert a["doc"] == b["doc"] and a["items"] == b["items"]
        assert a["libs"] == b["libs"] and "BEGIN bokeh" in a["libs"][0][:60]
        (docid,) = a["doc"]
        assert a["items"][0]["docid"] == docid
        # Every root's element is in the body the block will hold.
        for el in a["items"][0]["roots"].values():
            assert 'id="%s"' % el in a["body"]
        assert "<script" not in a["body"]
        assert dr._dash_nb_parts("<html>no page</html>") is None
        assert dr._dash_nb_parts("<html><body>none</body></html>") is None

    def test_a_tile_page_and_an_unknown_page_keep_their_frame(self, pages):
        rows = [(dr._dash_nb_parts(pages["plain"]), False),
                (dr._dash_nb_parts(pages["tiles"]), True), (None, True)]
        for parts, want in rows:
            assert dr._dash_nb_needs_frame(parts) is want

    def test_a_long_code_string_is_held_once(self, pages):
        parts = dr._dash_nb_parts(pages["plain"])
        codes = dr._dash_nb_strip_codes(parts["doc"])
        d = dr._dash_nb_digest(_CODE)
        assert codes == {d: _CODE}
        text = dr._dash_nb_js(parts["doc"])
        assert text.count(dr._dash_nb_js(dr._DASH_NB_CODE_MARK + d)) == 2
        assert _CODE not in text
        # A short string stays where it is; nothing is taken twice.
        assert "console.log" in text
        assert dr._dash_nb_strip_codes(parts["doc"]) == {}

    def test_a_library_part_is_guarded_by_its_key(self):
        core = dr._dash_nb_library_html("k1", "CORE();")
        assert "if(k[\"k1\"])return;" in core and "\nCORE();\n" in core
        assert core.count("<script") == core.count("</script>") == 1
        # window.Bokeh is put back as it was after the core has loaded.
        assert core.index("CORE();") < core.index('k["k1"]=w.Bokeh') \
            < core.index("w.Bokeh=prev")
        more = dr._dash_nb_library_html("k2", "MORE();", "k1")
        assert 'var c=k["k1"];if(!c){setTimeout(go,25);return;}' in more
        assert more.index("w.Bokeh=c;") < more.index("run.call(w)") \
            < more.index("w.Bokeh=prev")

    def test_the_block_has_the_frame_s_box(self, pages):
        parts = dr._dash_nb_parts(pages["plain"])
        box = re.compile(r'^<div class="dash-nb[^"]*" style="[^"]*">(.*?)'
                         r'<span style=', re.S)
        for width, height, per, least in (
                (400, 300, 0.0, 0), (None, 600, 0.0, 0), (None, 16, 0.5, 0),
                (None, 11, 0.3, 992), (None, -40, 0.25, 992)):
            frame = dr._dash_nb_frame_html("p", width, height, "T", "L",
                                           per_width=per, min_width=least)
            block = dr._dash_nb_shared_html(parts, width, height, "T", "L",
                                            "M", per_width=per,
                                            min_width=least)
            assert box.match(block).group(1) == box.match(frame).group(1)
            assert block.count("<div") == block.count("</div>")

    def test_nothing_in_the_block_closes_a_script_early(self, pages):
        parts = dr._dash_nb_parts(pages["plain"])
        dr._dash_nb_strip_codes(parts["doc"])
        block = dr._dash_nb_shared_html(parts, None, 600, 'a"<b>', "L<&",
                                        "M</script>")
        assert block.count("<script") == block.count("</script>") == 2
        assert 'aria-label="a&quot;&lt;b&gt;"' in block
        assert ">L&lt;&amp;</span>" in block
        assert "M\\u003c/script\\u003e" in block
        # The block names the library and the code string it waits for.
        assert dr._dash_nb_js([dr._dash_nb_digest(t)
                               for t in parts["libs"]]) in block
        assert dr._dash_nb_js([dr._dash_nb_digest(_CODE)]) in block
        assert "BEGIN bokeh" not in block and _CODE not in block

    def test_the_style_sheet_is_fitted_to_a_shadow_root(self):
        css = dr._dash_nb_shared_css([
            "html, body{margin:0}\nbody{font-size:1.5rem}",
            "@media (min-width:992px){.c{width:.5rem}}"])
        assert ":host, .dash-body{margin:0}" in css
        assert "\n.dash-body{font-size:24px}" in css
        assert "@container dashnb (min-width:992px){.c{width:8px}}" in css

    def test_what_each_cell_holds(self, state, monkeypatch, pages,
                                  tmp_path):
        """The library and the code go out with the first graph of a
        session, never twice in one run, and again when the cell that
        holds them runs again; ``%dash library`` writes them all."""
        path, _ = _page_file(tmp_path, "g.html", pages["plain"])
        got = []

        def run(cell, msg, n=1):
            shown = _ipython(monkeypatch, _cell_shell(cell, msg))
            for _k in range(n):
                dr._dash_nb_queue(path, "graph", "shared")
                dr._dash_nb_flush()
            got.append(["BEGIN bokeh" in b["text/html"]
                        for b, _raw in shown])
            for b, _raw in shown:
                h = b["text/html"]
                assert 'class="dash-nb dash-nb-shared"' in h
                assert "<iframe" not in h
                assert ("BEGIN bokeh" in h) == \
                    (dr._dash_nb_js({dr._dash_nb_digest(_CODE): _CODE})
                     in h)
        run("c1", "m1", 2)      # the session's first graph, then another
        run("c2", "m2")         # a later cell
        run("c1", "m3")         # the holding cell again
        run("c2", "m4")
        run(None, "m5")         # a front-end that sends no cell id
        assert got == [[True, False], [False], [True], [False], [False]]
        shown = _ipython(monkeypatch, _cell_shell("c9", "m6"))
        assert dr._dash_nb_library() == 2
        ((bundle, raw),) = shown
        assert raw is True and "BEGIN bokeh" in bundle["text/html"]
        run("c9", "m7")
        assert got[-1] == [True]

    def test_no_library_before_a_graph(self, state, monkeypatch):
        shown = _ipython(monkeypatch, _shell(events=False))
        assert dr._dash_nb_library() == 0 and shown == []

    def test_a_page_that_cannot_be_shared_is_framed(self, state, monkeypatch,
                                                    pages, tmp_path):
        shown = _ipython(monkeypatch, _shell(events=False))
        for name in ("tiles", "plain"):
            path, _ = _page_file(tmp_path, name + ".html", pages[name])
            dr._dash_nb_queue(path, "build", "shared")
        dr._dash_nb_flush()
        framed, shared = (b["text/html"] for b, _raw in shown)
        assert framed == dr._dash_nb_frame_html(
            pages["tiles"], None, 600, "", dr._dash_nb_lines("", path.replace(
                "plain", "tiles"))["covered"])
        assert "dash-nb-shared" in shared and "<iframe" not in shared
