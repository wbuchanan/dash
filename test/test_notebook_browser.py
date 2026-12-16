"""An exported notebook's dash graphs, in headless Chrome (WP-51 TL-2,
WP-61).

The executed notebook_e2e.ipynb of test_notebook_e2e.py's run (one run
per process, ``executed_runs``) is exported with nbconvert's lab template
and opened from disk in headless Chrome.  Each graph -- drawn in the
notebook's page from the one library the notebook holds, or, for the
``notshared`` cell, in a sealed ``srcdoc`` frame -- must hold a drawn
Bokeh canvas and log no error, in the order the notebook shows them.
The covered line is hidden once a graph is drawn and shown alone where
no script runs (an untrusted notebook).  A ``layout(bs)`` page's box is
its page's own height (Q-5(a)).  A notebook without its library says
so; a library that comes after the graphs draws them.

Chrome runs every sealed frame out of process (trial M5, A-2): the probe
auto-attaches to each frame with ``waitForDebuggerOnStart``, enables
Runtime and Log in its session and resumes it, and reaches the frame
through that session; a frame Chrome keeps in process is reached through
its default execution context instead.  Errors count per frame: the top
page's own (the lab template's scripts, whose hosts this Chrome cannot
resolve, so nothing is fetched) do not.  No server runs and no test fires
a toolbar save.
"""
import asyncio
import json
import os
import re
import sys
import time

import pytest

pytestmark = pytest.mark.notebook_e2e

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import notebook_kernel as NK  # noqa: E402
import range_probe  # noqa: E402
import responsive_probe  # noqa: E402
from notebook_e2e_helpers import (
    _FRAME_TITLES,
    _SAVED_FRAMES,
    _covered,
    executed_runs)

_SANDBOX = "allow-scripts allow-downloads allow-popups"
from notebook_browser_helpers import (  # noqa: E402,F401
    _AUTO, _CANVASES_JS, _FRAME_READY_JS, _NotebookProbe, _TOP_FRAMES_JS)


#: Each dash graph of the page, in document order: kind, title, the
#: box's width and height, whether its block says it is drawn, its drawn
#: canvases (a shared graph's, through its shadow roots), and its line's
#: text and whether the line shows.
_GRAPHS_JS = r"""
JSON.stringify([...document.querySelectorAll('div.dash-nb')].map(d => {
  const f = d.querySelector('iframe[srcdoc]'), h = d.querySelector('.dash-nb-host');
  const s = d.querySelector('span'), box = s.parentElement;
  const c = [];
  const walk = (root) => { for (const el of root.querySelectorAll('*')) {
    if (el.shadowRoot) walk(el.shadowRoot);
    if (el.tagName === 'CANVAS') { const r = el.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) c.push(1); } } };
  if (h && h.shadowRoot) walk(h.shadowRoot);
  return {kind: f ? 'frame' : 'shared', title: f ? f.title : h.getAttribute('aria-label'),
          sandbox: f ? f.getAttribute('sandbox') : null,
          width: box.clientWidth, height: box.clientHeight,
          drawn: d.hasAttribute('data-dash-drawn'), error: d.getAttribute('data-dash-err'),
          canvases: c.length, line: s.textContent,
          shown: getComputedStyle(s).display !== 'none'}; }))
"""
#: For graph k: what sits at the centre of its line (after scrolling the
#: graph into view): the line itself, or the graph over it.
_UNDER_JS = r"""
((k) => {
  const d = document.querySelectorAll('div.dash-nb')[k];
  d.scrollIntoView({block: 'center'});
  const s = d.querySelector('span'), r = s.getBoundingClientRect();
  if (!r.width) return 'hidden';
  const e = document.elementFromPoint(r.left + Math.min(r.width, 40) / 2,
                                      r.top + r.height / 2);
  return !!e && (e === s || s.contains(e)) ? 'line' : 'graph';
})(%d)
"""
#: A library part's script in a cell's output.
_LIBRARY = re.compile(r'<script type="text/javascript">\(function\(\)\{'
                      r'var w=window,k=w\._dashnb_bk=.*?</script>', re.S)


from notebook_browser_helpers import _collapse  # noqa: E402,F401


@pytest.fixture(scope="module")
def exported(request, tmp_path_factory):
    """The executed notebook_e2e.ipynb exported with the lab template,
    and its run folder."""
    from nbconvert import HTMLExporter
    nb, work = executed_runs(request, tmp_path_factory)["notebook_e2e"]
    out = tmp_path_factory.mktemp("export")
    env = dict(NK.jupyter_env(out),
               JUPYTER_PATH=os.path.join(sys.base_prefix, "share", "jupyter"))
    saved = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        body, _res = HTMLExporter(template_name="lab").from_notebook_node(nb)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    path = os.path.join(str(out), "browser.html")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(body)
    keep = os.environ.get("DASH_NB_E2E_KEEP", "")
    if keep:
        os.makedirs(keep, exist_ok=True)
        with open(os.path.join(keep, "browser.html"), "w",
                  encoding="utf-8") as fh:
            fh.write(body)
    return path, work


def _graphs(p):
    return json.loads(p._eval(_GRAPHS_JS))


def _wait(p, done, what, timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        g = _graphs(p)
        if g and done(g):
            return g
        time.sleep(0.3)
    raise RuntimeError(what + ": " + json.dumps(_graphs(p))[:600])


@pytest.fixture(scope="module")
def probe(exported):
    if responsive_probe.find_chrome() is None:
        pytest.fail("headless Chrome is not installed (set DASH_CHROME)")
    p = _NotebookProbe(exported[0], timeout=120).__enter__()
    try:
        _wait(p, lambda g: len(g) == len(_FRAME_TITLES) and all(
            x["kind"] == "frame" or (x["drawn"] and x["canvases"])
            for x in g), "the graphs did not draw")
        p.wait_drawn(1)
        yield p
    finally:
        # A later probe of this module unset the event loop.
        asyncio.set_event_loop(p._loop)
        p.__exit__(None, None, None)


def _variant(exported, name, change):
    """The exported page rewritten by *change*, beside it."""
    with open(exported[0], encoding="utf-8") as fh:
        page = fh.read()
    path = os.path.join(os.path.dirname(exported[0]), name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(change(page))
    return path


class TestTheExport:

    def test_the_graphs_in_order(self, probe):
        g = _graphs(probe)
        assert [x["title"] for x in g] == _FRAME_TITLES
        assert [x["title"] for x in g if x["kind"] == "frame"] == \
            ["Framed one"]
        (fr,) = probe.frames()
        assert fr["title"] == "Framed one" and fr["sandbox"] == _SANDBOX
        # Chrome 157 runs each sealed frame out of process (trial M5).
        assert fr["route"] == "out-of-process"

    def test_each_graph_draws_a_canvas(self, probe):
        for x in _graphs(probe):
            if x["kind"] == "shared":
                assert x["drawn"] and x["canvases"] > 0 and \
                    x["error"] is None, x["title"]
        assert probe.in_frame(0, _FRAME_READY_JS)
        assert probe.in_frame(0, _CANVASES_JS) > 0

    def test_no_graph_logs_an_error(self, probe):
        time.sleep(1.0)
        probe._eval("0")
        assert probe.errors_in_frame(0) == []
        # The shared graphs run in the top page: no exception and no
        # console error there.  (The lab template's own scripts, whose
        # hosts this Chrome cannot resolve, fail as log entries.)
        assert [(k, t) for sid, k, t in probe.events
                if sid is None and k in ("exception", "console")] == []

    def test_the_library_does_not_take_the_page_s_bokeh(self, probe):
        assert probe._eval("typeof window.Bokeh") == "undefined"
        assert probe._eval("Object.keys(window._dashnb_bk).length") >= 1

    def test_the_line_of_each_graph(self, probe, exported):
        work = exported[1]
        for k, x in enumerate(_graphs(probe)):
            path = _SAVED_FRAMES.get(x["title"])
            want = _covered(x["title"],
                            os.path.join(work, path) if path else None)
            got = _collapse(x["line"])
            if path:
                m = re.search(r", saved to (.*?)\. Trust", got)
                assert m and os.path.realpath(m.group(1)) == \
                    os.path.realpath(os.path.join(work, path)), got
                got = got.replace(m.group(1), os.path.join(work, path))
            assert got == _collapse(want), (x["title"], got)
            # Hidden once the graph is drawn; under the frame of a framed one.
            assert probe._eval(_UNDER_JS % k) == (
                "graph" if x["kind"] == "frame" else "hidden"), x["title"]

    def test_the_bs_box_is_its_page_s_height(self, probe, exported):
        (x,) = [x for x in _graphs(probe) if x["title"] == "BS build"]
        page = os.path.join(exported[1], _SAVED_FRAMES["BS build"])
        with range_probe.RangeProbe(page, timeout=120) as alone:
            alone._send("Emulation.setDeviceMetricsOverride",
                        {"width": x["width"], "height": 50,
                         "deviceScaleFactor": 1, "mobile": False})
            time.sleep(1.0)
            own = alone._eval("document.documentElement.scrollHeight")
        # The page's own probe unset the event loop; the notebook's needs it.
        asyncio.set_event_loop(probe._loop)
        assert abs(x["height"] - own) <= 4, (x["width"], x["height"], own)


class TestWithoutItsParts:
    """The page as a reader may meet it: no script run, the library gone,
    the library after the graphs."""

    def test_the_line_shows_where_no_script_runs(self, exported):
        strip = re.compile(r"<script\b.*?</script>", re.S)
        path = _variant(exported, "noscript.html",
                        lambda s: strip.sub("", s))
        with _NotebookProbe(path, timeout=120) as p:
            g = _graphs(p)
            assert len(g) == len(_FRAME_TITLES)
            for k, x in enumerate(g):
                if x["kind"] == "frame":
                    continue
                assert not x["drawn"] and x["shown"], x["title"]
                assert "Trust this notebook to see it" in x["line"]
                assert p._eval(_UNDER_JS % k) == "line", x["title"]

    def test_a_notebook_without_its_library_says_so(self, exported):
        path = _variant(exported, "nolibrary.html",
                        lambda s: _LIBRARY.sub("", s))
        with _NotebookProbe(path, timeout=120) as p:
            g = _wait(p, lambda g: all(
                "The plotting library is not in this notebook" in x["line"]
                for x in g if x["kind"] == "shared"),
                "no missing-library line", timeout=40)
            for x in g:
                if x["kind"] == "shared":
                    assert not x["drawn"] and x["shown"], x["title"]
                    assert x["line"].endswith(
                        "run %dash library in a cell, or run the notebook "
                        "again."), x["line"]

    def test_a_library_after_the_graphs_draws_them(self, exported):
        def late(s):
            libs = _LIBRARY.findall(s)
            assert libs
            return _LIBRARY.sub("", s).replace(
                "</body>", "".join(libs) + "</body>")
        path = _variant(exported, "latelibrary.html", late)
        with _NotebookProbe(path, timeout=120) as p:
            g = _wait(p, lambda g: all(x["drawn"] and x["canvases"]
                                       for x in g if x["kind"] == "shared"),
                      "the graphs did not draw from a later library")
            assert [x["title"] for x in g] == _FRAME_TITLES
            assert [(k, t) for sid, k, t in p.events
                    if sid is None and k in ("exception", "console")] == []
