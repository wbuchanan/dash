"""WP-51 NB-3 (A-3) and NB-4: a dash page in a sealed notebook frame, in
headless Chrome.

JupyterLab 4.4 showed a trusted frame's toolbar as a faint overflow
button alone (trial-run.md M5, A-3), and at G3 (20nov2026) a frame with no
toolbar in JupyterLab and Notebook 7.  Measured in Chrome: Bokeh draws a
toolbar whose frame is ``display:none`` at no width, and once the frame
is shown it keeps a 15 px toolbar, the overflow button alone, whether the
page loaded hidden or was hidden after it parsed; re-rendering the
Toolbar view restores the full row.  So every page dash saves renders a
Toolbar view again whenever its box changes while the page has a width
and its row shows no tool.  A page rendered in a kernel hides its toolbar
until the pointer is over it, as a browser page does (D67): shown always
(A-3 (b)), it covered the title in the page's top-right corner (G3
recheck, 20nov2026; index Q-12).

Chrome runs every sealed ``srcdoc`` frame out of process (trial M5, A-2):
the probe auto-attaches to each frame with ``waitForDebuggerOnStart``,
enables Runtime and Log there, and evaluates in the frame's session.
Pages come from files on disk; no server runs.  Without Chrome these
tests skip, as test_default_axes_chrome.py's do.
"""
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import types
import warnings

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import range_probe  # noqa: E402
import responsive_probe  # noqa: E402

if responsive_probe.find_chrome() is None:
    pytest.skip("headless Chrome is not installed (set DASH_CHROME)",
                allow_module_level=True)

pytestmark = pytest.mark.release

#: The module's scratch folder, made by the first page written (F-2): a
#: run that imports this file and runs none of its tests never reaches
#: teardown_module.
_TMP = []
_SEQ = iter(range(1, 10 ** 6))


def _tmp():
    if not _TMP:
        _TMP.append(tempfile.mkdtemp(prefix="dash_nb_chrome_"))
    return _TMP[0]

_AUTO = {"autoAttach": True, "waitForDebuggerOnStart": True,
         "flatten": True}

#: The sealed frame's sandbox (index M11).
_SANDBOX = "allow-scripts allow-downloads allow-popups"

#: Each Toolbar view's drawn width, found as the page's own script finds
#: them (test-only use of BokehJS view internals).
_TOOLBAR_JS = r"""
(() => {
  const out = [], seen = new Set();
  const walk = (v) => {
    if (!v || seen.has(v)) return;
    seen.add(v);
    if (v.model && v.model.type === "Toolbar")
      out.push(Math.round(v.el.getBoundingClientRect().width));
    if (v.toolbar_view) walk(v.toolbar_view);
    const kids = v.child_views;
    if (kids) for (const k of kids) walk(k);
  };
  for (const v of Bokeh.index) walk(v);
  return JSON.stringify(out);
})()
"""

#: Each drawn Toolbar view's [autohide, computed visibility], found as the
#: page's script finds them (Bokeh.index's root views' children(),
#: toolbar_view and child_views); only views whose element is in the page.
_SHOWN_TOOLBARS_JS = r"""
(function () {
  var out = [], done = new Set();
  var walk = function (v) {
    if (!v || done.has(v)) return;
    done.add(v);
    if (v.model && v.model.type === "Toolbar" && v.el && v.el.isConnected)
      out.push([v.model.autohide, getComputedStyle(v.el).visibility]);
    if (typeof v.children === "function") for (var c of v.children()) walk(c);
    if (v.toolbar_view) walk(v.toolbar_view);
    if (v.child_views) for (var k of v.child_views) walk(k);
  };
  if (window.Bokeh && Bokeh.index) for (var v of Bokeh.index) walk(v);
  return JSON.stringify(out);
})()
"""

_FRAME_READY_JS = ("document.readyState === 'complete' && !!window.Bokeh "
                   "&& Bokeh.documents.length > 0 && "
                   "Bokeh.index.roots.length > 0 && "
                   "JSON.parse(%s).length > 0" % _SHOWN_TOOLBARS_JS.strip())


class FrameProbe(range_probe.RangeProbe):
    """A top page holding sealed frames, each reached through the session
    Chrome attaches it on (A-2)."""

    def __init__(self, path, timeout=60):
        super().__init__(path, timeout=timeout)
        self.sessions = []

    def __enter__(self):
        port = range_probe._free_port()
        self._profile = tempfile.mkdtemp(prefix="dash_nb_probe_")
        self._proc = subprocess.Popen(
            responsive_probe.chrome_argv(self.chrome) + [
                "--headless=new", "--no-first-run",
                "--no-default-browser-check", *self.CHROME_GPU_FLAGS,
                "--user-data-dir=" + self._profile,
                "--remote-debugging-port=%d" % port,
                "--window-size=1200,900", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            import asyncio
            url = self._page_ws(port)
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._ws = self._run(self._connect(url))
            self._send("Runtime.enable")
            self._send("Page.enable")
            self._send("Target.setAutoAttach", _AUTO)
            self._send("Page.navigate", {"url": "file://" + self.path})
            self._wait_for("document.readyState === 'complete'")
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    async def _call(self, method, params, session=None):
        self._seq += 1
        mid = self._seq
        msg = {"id": mid, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        await self._ws.write_message(json.dumps(msg))
        while True:
            raw = await self._ws.read_message()
            if raw is None:
                raise RuntimeError("Chrome closed the DevTools connection")
            m = json.loads(raw)
            if m.get("method") == "Target.attachedToTarget":
                sid = m["params"]["sessionId"]
                self.sessions.append(sid)
                for meth, p in (("Runtime.enable", {}), ("Log.enable", {}),
                                ("Target.setAutoAttach", _AUTO),
                                ("Runtime.runIfWaitingForDebugger", {})):
                    self._seq += 1
                    await self._ws.write_message(json.dumps(
                        {"id": self._seq, "method": meth, "params": p,
                         "sessionId": sid}))
            elif m.get("method") == "Runtime.exceptionThrown":
                d = m.get("params", {}).get("exceptionDetails", {})
                self._errors.append(
                    (d.get("exception") or {}).get("description")
                    or d.get("text") or "exception")
            if m.get("id") == mid:
                return m

    def eval_in(self, session, expression):
        msg = self._run(self._call("Runtime.evaluate", {
            "expression": expression, "returnByValue": True}, session))
        res = msg.get("result", {})
        if "exceptionDetails" in res:
            d = res["exceptionDetails"]
            raise RuntimeError((d.get("exception") or {}).get("description")
                               or d.get("text") or "evaluation failed")
        return res.get("result", {}).get("value")

    def wait_frames(self, n=1):
        """The sessions of the first *n* frames, once each has drawn."""
        end = time.time() + self.timeout
        while time.time() < end:
            self._eval("0")       # reads the attach events
            if len(self.sessions) >= n and all(
                    self.eval_in(s, _FRAME_READY_JS)
                    for s in self.sessions[:n]):
                return self.sessions[:n]
            time.sleep(0.2)
        raise RuntimeError("the frames did not draw")


def _render(spec):
    import test_default_axes as tda
    _tag, sp, dp = tda._write(spec)
    out = os.path.join(_tmp(), "page_%d.html" % next(_SEQ))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        page = dr.DashRenderer(sp, dp).render()
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)
    return out, page


def _top(body):
    out = os.path.join(_tmp(), "top_%d.html" % next(_SEQ))
    with open(out, "w", encoding="utf-8") as fh:
        # The charset first: a file page without one is read as
        # windows-1252, and BokehJS's one non-ASCII character in the
        # srcdoc would then miss its CSP hash.
        fh.write("<!doctype html><html><head><meta charset=\"utf-8\">"
                 "</head><body style=\"margin:0\">" + body
                 + "</body></html>")
    return out


def _sealed(page, style):
    return ('<iframe id="f" sandbox="%s" style="%s" srcdoc="%s"></iframe>'
            % (_SANDBOX, style, html.escape(page, quote=True)))


class TestTheToolbarAfterAHiddenLoad:
    """A-3 (a): a page shown after loading at zero width gets its whole
    toolbar back."""

    def test_full_width_once_shown(self):
        import test_default_axes as tda
        _out, page = _render(tda._spec(tda._SC))
        box = "width:700px;height:520px;border:0"
        widths = {}
        for how in ("visible", "hidden"):
            style = box + (";display:none" if how == "hidden" else "")
            with FrameProbe(_top(_sealed(page, style)), timeout=120) as p:
                (s,) = p.wait_frames(1)
                if how == "hidden":
                    assert json.loads(p.eval_in(s, _TOOLBAR_JS)) == [0]
                    p._eval("document.getElementById('f').style.display "
                            "= 'block', 1")
                    time.sleep(1.5)
                widths[how] = json.loads(p.eval_in(s, _TOOLBAR_JS))
                assert p.js_errors() == []
        assert widths["visible"][0] > 100, widths
        # At the base the hidden load kept 15 px, the overflow button alone.
        assert widths["hidden"] == widths["visible"], widths


#: Each Toolbar view drawn again where it is, as Bokeh draws it (test-only
#: use of BokehJS view internals); returns how many.
_REDRAW_JS = r"""
(() => {
  const out = [], seen = new Set();
  const walk = (v) => {
    if (!v || seen.has(v)) return;
    seen.add(v);
    if (v.model && v.model.type === "Toolbar") out.push(v);
    if (v.toolbar_view) walk(v.toolbar_view);
    const kids = v.child_views;
    if (kids) for (const k of kids) walk(k);
  };
  for (const v of Bokeh.index) walk(v);
  for (const t of out) { t.render(); t.r_after_render(); }
  return out.length;
})()
"""


class TestTheToolbarDrawnWhileHidden:
    """NB-3 (TL-3, G3): JupyterLab 4.4 and Notebook 7.4 hide a cell's
    frames (``display:none``) while the cell is out of view, and a frame
    may be hidden after its page has parsed and before Bokeh draws it.
    Bokeh then lays the toolbar out at no width, every tool in the
    overflow menu, and once the frame is shown it measures the row
    against the toolbar's own box -- on dash's overlay as wide as the
    overflow button alone, 15 px -- so the row stayed cut down: the
    maintainer's "no toolbar" (JupyterLab, cell [5]'s first frame) and
    Notebook 7's missing toolbar.  A-3's re-render ran only for a page
    that parsed at no width.  Here the page parses visible, its frame is
    hidden, Bokeh draws the toolbar again there, and the frame is shown:
    the whole toolbar comes back."""

    def test_full_width_once_shown(self):
        import test_default_axes as tda
        _out, page = _render(tda._spec(tda._SC))
        box = "width:700px;height:520px;border:0"
        style = "document.getElementById('f').setAttribute('style', %s), 1"
        with FrameProbe(_top(_sealed(page, box)), timeout=120) as p:
            (s,) = p.wait_frames(1)
            time.sleep(0.5)
            whole = json.loads(p.eval_in(s, _TOOLBAR_JS))
            p._eval(style % json.dumps(box + ";display:none"))
            time.sleep(0.5)
            assert p.eval_in(s, _REDRAW_JS) == 1
            hidden = json.loads(p.eval_in(s, _TOOLBAR_JS))
            p._eval(style % json.dumps(box))
            time.sleep(1.5)
            back = json.loads(p.eval_in(s, _TOOLBAR_JS))
            assert p.js_errors() == []
        assert whole[0] > 100 and hidden == [0], (whole, hidden)
        # At the base the shown toolbar kept the overflow button alone.
        assert back == whole, (whole, back)


class TestTheKernelToolbar:
    """Q-12 (20nov2026): a page rendered in a kernel hides its toolbar
    until the pointer is over it, as a browser page does (D67)."""

    def test_autohide_in_the_page(self, monkeypatch):
        # Flipped: the kernel's page had autohide off (A-3 (b)) and wanted
        # [False]; shown always, the toolbar covered the title in the
        # page's top-right corner ("Named two", G3 recheck, 20nov2026).
        # Both page paths: the plain layout and layout(bs).  At the base
        # the kernel's plain page read [[False, "visible"]].
        import test_default_axes as tda
        got = {}
        for how in ("console", "kernel"):
            if how == "kernel":
                mod = types.ModuleType("IPython")
                mod.get_ipython = lambda: types.SimpleNamespace(
                    kernel=object())
                monkeypatch.setitem(sys.modules, "IPython", mod)
            else:
                monkeypatch.delitem(sys.modules, "IPython", raising=False)
            monkeypatch.delitem(sys.modules, "sfi", raising=False)
            for layout in ("plain", "bs"):
                spec = tda._spec(tda._SC)
                if layout == "bs":
                    spec["build_options"]["layout"] = "bs"
                out, _page = _render(spec)
                with range_probe.RangeProbe(out, timeout=120) as p:
                    p._wait_for("JSON.parse(%s).length > 0"
                                % _SHOWN_TOOLBARS_JS.strip())
                    time.sleep(1.0)
                    got[how, layout] = json.loads(
                        p._eval(_SHOWN_TOOLBARS_JS))
                    assert p.js_errors() == []
        # As in a browser: the plain layout's one toolbar, laid over the
        # page, hides; layout(bs) keeps each graph's toolbar beside it,
        # shown, covering nothing.
        assert got["kernel", "plain"] == [[True, "hidden"]], got
        for layout in ("plain", "bs"):
            assert got["kernel", layout] == got["console", layout], got


def teardown_module(_module):
    for d in _TMP:
        shutil.rmtree(d, True)


class TestTheModule:
    def test_importing_it_makes_no_folder(self, tmp_path):
        """F-2 (20nov2026): a run that collects this file but runs none of
        its tests (another tier's) never reaches teardown_module, so a
        folder made at import was left behind, empty.  The folder is made
        by the first page written."""
        env = dict(os.environ, TMPDIR=str(tmp_path) + os.sep)
        code = ("import sys; sys.path.insert(0, %r); "
                "import test_notebook_frame_chrome" % _HERE)
        r = subprocess.run([sys.executable, "-c", code], env=env,
                           cwd=str(tmp_path), capture_output=True,
                           text=True, timeout=120)
        assert r.returncode == 0, r.stderr[-2000:]
        assert sorted(os.listdir(tmp_path)) == [], os.listdir(tmp_path)


# ---------------------------------------------------------------------------
# NB-4 (AC-51-04.3): the frame is the page's own size at any column width
# ---------------------------------------------------------------------------
_WIDTHS = (600, 900, 1200)


def _metrics(p, w, h=900):
    """Viewport *w* x *h*.  A page alone is read at a viewport lower than
    the page, so its scrollHeight is its own height, not the window's."""
    params = {"width": w, "height": h, "deviceScaleFactor": 1,
              "mobile": False}
    p._send("Emulation.setDeviceMetricsOverride", params)
    time.sleep(1.0)


def _measured_page(spec):
    """The saved page and its frame facts, as _dash_main_body records
    them in a kernel."""
    import test_default_axes as tda
    _tag, sp, dp = tda._write(spec)
    out = os.path.join(_tmp(), "page_%d.html" % next(_SEQ))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = dr.DashRenderer(sp, dp)
        page = r.render()
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)
    return out, page, dr._dash_nb_measure(r, out)


class TestTheFrameFitsThePage:
    def _check(self, spec):
        out, page, m = _measured_page(spec)
        least = m["min_width"]
        alone = {}
        with range_probe.RangeProbe(out, timeout=120) as p:
            for w in _WIDTHS:
                # F-3: a bs frame is never narrower than its least width.
                _metrics(p, max(w, least) if m["width"] is None
                         else m["width"], 50)
                alone[w] = p._eval("document.documentElement.scrollHeight")
        top = _top(dr._dash_nb_frame_html(page, m["width"], m["height"],
                                          m["title"], "covered line",
                                          per_width=m["per_width"],
                                          min_width=least))
        got = {}
        with FrameProbe(top, timeout=120) as p:
            (s,) = p.wait_frames(1)
            for w in _WIDTHS:
                _metrics(p, w)
                box = p._eval(
                    "(() => { const f = document.querySelector('iframe'),"
                    " r = f.getBoundingClientRect(),"
                    " c = document.querySelector('.dash-nb span')"
                    ".getBoundingClientRect(),"
                    " e = document.elementFromPoint(c.x + c.width / 2,"
                    " c.y + c.height / 2),"
                    " d = document.querySelector('.dash-nb');"
                    " return [r.height, e === f, r.width,"
                    " d.scrollWidth > d.clientWidth]; })()")
                inner = p.eval_in(s, "[document.documentElement.scrollWidth,"
                                  " document.documentElement.clientWidth]")
                got[w] = (box[0], box[1], inner, box[2], box[3])
            assert p.js_errors() == []
        for w in _WIDTHS:
            height, covered, (sw, cw), fw, sideways = got[w]
            assert abs(height - alone[w]) <= 4, (w, height, alone[w], m)
            assert covered, w
            assert sw <= cw, (w, sw, cw)
            if least:
                assert fw >= least and sideways is (w < least), \
                    (w, fw, sideways)

    def test_a_bs_page(self):
        # F-3 (20nov2026): below the lg breakpoint (992 px) a bs page was
        # taller than its frame and the page scrolled inside it; its frame
        # now keeps 992 px and the column scrolls sideways.
        import test_default_axes as tda
        spec = tda._spec(tda._SC)
        spec["build_options"]["layout"] = "bs"
        self._check(spec)

    def test_a_fixed_page(self):
        import test_default_axes as tda
        self._check(tda._spec(tda._SC, {"xsize": "6", "ysize": "4"}))

    def test_a_stretching_page(self):
        import test_default_axes as tda
        self._check(tda._spec(tda._SC))

    def test_a_by_page(self):
        import test_default_axes as tda
        self._check(tda._spec(tda._SC, {"by": "foreign"}))
