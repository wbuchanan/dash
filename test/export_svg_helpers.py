"""Helpers of ``test/test_export_svg.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_export_svg`` takes
them back by name."""
import json
import os
import re
import sys
import tempfile
import warnings
from bokeh.document import Document
from bokeh.plotting import figure
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
import toolbar_helpers as tt  # noqa: E402
from adversarial_matrix_helpers import _page_blocks  # noqa: E402


def _fig():
    return figure(tools=dr._DASH_FIGURE_TOOLS)


def _saved_docs(tmp_path, spec):
    """The documents a saved page embeds, read back from the page."""
    _r, page = tt._saved(tmp_path, spec)
    out = []
    for block in _page_blocks(page):
        import html as _html
        for dj in json.loads(_html.unescape(block)).values():
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                out.append(Document.from_json(dj))
    return out


def _served_docs(tmp_path, spec):
    return [tt._served(tmp_path, spec)[0]]
#: Record each blob the page makes into a URL, and each download's name,
#: without letting the download leave the page; hooked once, emptied on
#: every call.
_CAPTURE_JS = r"""
(() => {
  window.__svg = []; window.__dl = []; window.__alerts = [];
  if (window.__hooked) return 0;
  window.__hooked = true;
  const make = URL.createObjectURL.bind(URL);
  URL.createObjectURL = (b) => {
    const e = {type: b.type, size: b.size, text: null};
    window.__svg.push(e);
    b.text().then(t => { e.text = t; });
    return make(b);
  };
  HTMLAnchorElement.prototype.click = function () {
    window.__dl.push(this.download); };
  window.alert = (m) => { window.__alerts.push(String(m)); };
  return 0;
})()
"""
#: Run the i-th Save as SVG action as its toolbar button does.
_CLICK_JS = ("__dash_models('CustomAction').filter(a => a.tags.includes("
             "'dash_svg_save'))[%d].do.emit(undefined);")
_N_ACTIONS_JS = ("JSON.stringify(__dash_models('CustomAction').filter(a => "
                 "a.tags.includes('dash_svg_save')).length)")
_DONE_JS = ("JSON.stringify(window.__svg.length > 0 && "
            "window.__svg.every(e => e.text !== null))")
_MARK = re.compile(r'<path\b[^>]*fill="(?:#123456|rgb\(18, ?52, ?86\))"')


def _write(html, name):
    path = os.path.join(tempfile.mkdtemp(prefix="dash_svg_"), name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html)
    return path
