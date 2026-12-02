"""WP-51 NB-10 (R1-23): the guide's executed example notebook, opened from
disk in headless Chrome.

docs/guide/examples/jupyter-notebook.html is nbconvert's lab export of the
notebook scripts/guide_notebook.py ran (make guide-notebook).  It holds two
dash frames, each a sealed ``srcdoc`` frame that Chrome runs out of
process (trial M5, A-2); the probe is test_notebook_frame_chrome.py's,
which reaches each frame through the session Chrome attaches it on.  No
server runs.  Release tier; without Chrome it skips, as the other Chrome
tests do.
"""
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import responsive_probe  # noqa: E402

if responsive_probe.find_chrome() is None:
    pytest.skip("headless Chrome is not installed (set DASH_CHROME)",
                allow_module_level=True)

import notebook_frame_chrome_helpers as nfc  # noqa: E402

pytestmark = pytest.mark.release

_PAGE = os.path.join(os.path.dirname(_HERE), "docs", "guide", "examples",
                     "jupyter-notebook.html")

#: Canvases drawn, counted through the shadow roots BokehJS draws in.
_CANVAS_JS = r"""
(() => {
  let n = 0;
  const walk = (root) => {
    n += root.querySelectorAll("canvas").length;
    for (const el of root.querySelectorAll("*"))
      if (el.shadowRoot) walk(el.shadowRoot);
  };
  walk(document);
  return n;
})()
"""


class TestTheNotebookPage:

    def test_two_live_frames(self):
        assert os.path.isfile(_PAGE), _PAGE
        with nfc.FrameProbe(_PAGE, timeout=120) as p:
            assert p._eval("document.querySelectorAll('div.dash-nb iframe')"
                           ".length") == 2
            sessions = p.wait_frames(2)
            for s in sessions:
                assert p.eval_in(s, _CANVAS_JS) > 0
            assert p.js_errors() == []
