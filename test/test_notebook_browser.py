"""An exported notebook's dash frames, in headless Chrome (WP-51 TL-2).

The executed notebook_e2e.ipynb of test_notebook_e2e.py's run (one run
per process, ``executed_runs``) is exported with nbconvert's lab template
and opened from disk in headless Chrome.  Each sealed ``srcdoc`` frame
must hold a drawn Bokeh canvas and log no error, in the order the
notebook shows them, and the covered line must sit under each frame:
hidden while the frame renders, shown once the frame is gone (an
untrusted notebook).  A ``layout(bs)`` page's frame is its page's own
height (Q-5(a)).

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


#: For frame k: its covered span's text, and what sits at the span's
#: centre (after scrolling the frame into view).
_UNDER_JS = r"""
((k) => {
  const f = document.querySelectorAll('iframe[srcdoc]')[k];
  f.scrollIntoView({block: 'center'});
  const s = f.parentElement.querySelector('span');
  const r = s.getBoundingClientRect();
  const x = r.left + Math.min(r.width, 40) / 2, y = r.top + r.height / 2;
  const e = document.elementFromPoint(x, y);
  return JSON.stringify([s.textContent, e === f,
                         !!e && (e === s || s.contains(e)), x, y]);
})(%d)
"""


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


@pytest.fixture(scope="module")
def probe(exported):
    if responsive_probe.find_chrome() is None:
        pytest.fail("headless Chrome is not installed (set DASH_CHROME)")
    with _NotebookProbe(exported[0], timeout=120) as p:
        p.wait_drawn(len(_FRAME_TITLES))
        yield p


class TestTheExport:

    def test_the_frames_in_order(self, probe):
        fr = probe.frames()
        assert [f["title"] for f in fr] == _FRAME_TITLES
        assert {f["sandbox"] for f in fr} == {_SANDBOX}
        # Chrome 157 runs each sealed frame out of process (trial M5).
        assert {f["route"] for f in fr} == {"out-of-process"}

    def test_each_frame_draws_a_canvas(self, probe):
        for k, f in enumerate(probe.frames()):
            assert probe.in_frame(k, _FRAME_READY_JS), f["title"]
            assert probe.in_frame(k, _CANVASES_JS) > 0, f["title"]

    def test_no_frame_logs_an_error(self, probe):
        time.sleep(1.0)
        probe._eval("0")
        for k, f in enumerate(probe.frames()):
            assert probe.errors_in_frame(k) == [], f["title"]

    def test_the_line_is_under_each_frame(self, probe, exported):
        work = exported[1]
        for k, f in enumerate(probe.frames()):
            text, covered, _shown, _x, _y = json.loads(
                probe._eval(_UNDER_JS % k))
            path = _SAVED_FRAMES.get(f["title"])
            want = _covered(f["title"],
                            os.path.join(work, path) if path else None)
            got = _collapse(text)
            if path:
                m = re.search(r", saved to (.*?)\. Trust", got)
                assert m and os.path.realpath(m.group(1)) == \
                    os.path.realpath(os.path.join(work, path)), got
                got = got.replace(m.group(1), os.path.join(work, path))
            assert got == _collapse(want), (f["title"], got)
            assert covered, f["title"]

    def test_the_bs_frame_is_its_page_s_height(self, probe, exported):
        (k,) = [k for k, f in enumerate(probe.frames())
                if f["title"] == "BS build"]
        f = probe.frames()[k]
        page = os.path.join(exported[1], _SAVED_FRAMES["BS build"])
        with range_probe.RangeProbe(page, timeout=120) as alone:
            alone._send("Emulation.setDeviceMetricsOverride",
                        {"width": f["width"], "height": 50,
                         "deviceScaleFactor": 1, "mobile": False})
            time.sleep(1.0)
            own = alone._eval("document.documentElement.scrollHeight")
        # The page's own probe unset the event loop; the notebook's needs it.
        asyncio.set_event_loop(probe._loop)
        assert abs(f["height"] - own) <= 4, (f["width"], f["height"], own)

    def test_the_line_shows_without_the_frame(self, probe):
        n = len(probe.frames())
        for k in range(n - 1, -1, -1):
            _t, covered, _s, x, y = json.loads(probe._eval(_UNDER_JS % k))
            assert covered, k
            shown = probe._eval(
                "((k, x, y) => { const f = document.querySelectorAll("
                "'iframe[srcdoc]')[k], s = f.parentElement.querySelector("
                "'span'); f.remove(); const e = document.elementFromPoint("
                "x, y); return !!e && (e === s || s.contains(e)); })"
                "(%d, %f, %f)" % (k, x, y))
            assert shown, k
